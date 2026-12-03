#!/bin/bash
# Deploys the Web build of an `export` workflow run to the Cloudflare Pages project
# roguelite-playtest, which Cloudflare Access protects (docs/how-to/playtest.md). Runs on the agent
# host with the local token (~/.config/cloudflare/worldofnines.env), so no Cloudflare token lives in
# GitHub. Usage: tools/export/deploy-web.sh [run-id]
# Default run: the latest successful export run of a playtest-* tag (a push: the push trigger
# fires only for tags) or a manual run on main; never a pull request or a manual run on another
# branch (an unreviewed branch must not reach the site).
set -euo pipefail
repo=MWest2020/roguelite
project=roguelite-playtest
run=${1:-$(gh run list -R "$repo" --workflow export.yml --status success --limit 30 --json databaseId,event,headBranch \
  -q '[.[] | select((.event == "push" and (.headBranch | startswith("playtest-"))) or (.event == "workflow_dispatch" and .headBranch == "main"))][0].databaseId // empty')}
[ -n "$run" ] || { echo "no successful export run" >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
gh run download "$run" -R "$repo" -n roguelite-web -D "$tmp/web"
test -s "$tmp/web/index.html"
test -s "$tmp/web/index.wasm.gz"
test -s "$tmp/web/404.html"
# Pages refuses files above 25 MiB.
if find "$tmp/web" -type f -size +25M | grep -q .; then echo "a file is above 25 MiB" >&2; exit 1; fi
set -a; . ~/.config/cloudflare/worldofnines.env; set +a
# The site must stay behind Access: refuse to deploy unless one Access app covers both hostnames
# and every policy on it is an allow for the two addresses only (no Everyone, Bypass or service
# tokens).
allowed='["mark@westerweel.work","markwesterweel@gmail.com"]'
ok=$(curl -fsS -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/access/apps" \
  | jq --arg d "$project.pages.dev" --argjson allowed "$allowed" '[.result[]
      | select((.self_hosted_domains // []) as $h | ($h | index($d)) and ($h | index("*." + $d)))
      | select((.policies | length) > 0 and all(.policies[];
          .decision == "allow" and (.include | length) > 0
          and all(.include[]; (.email.email // "") as $e | ($allowed | index($e)) != null)))] | length')
[ "$ok" -ge 1 ] || { echo "no Access app with an email-only allow policy covers $project.pages.dev; not deploying" >&2; exit 1; }
# From the temp dir, so wrangler's local cache (.wrangler/) never lands in the repository.
(cd "$tmp" && npx -y wrangler@4.86.0 pages deploy "$tmp/web" --project-name "$project" --branch main \
  --commit-message "export run $run ($(cat "$tmp/web/version.txt" 2>/dev/null || echo '?'))")
got=$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "https://$project.pages.dev/")
[[ "$got" =~ ^302\ https://[^/]*\.cloudflareaccess\.com/ ]] \
  || { echo "WARNING: https://$project.pages.dev/ answered '$got', expected a 302 to the Access login" >&2; exit 1; }
echo "deployed run $run; https://$project.pages.dev/ redirects to the Access login"
