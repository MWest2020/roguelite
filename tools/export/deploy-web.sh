#!/bin/bash
# Deploys the Web build of an `export` workflow run to the Cloudflare Pages project
# roguelite-playtest, which Cloudflare Access protects (docs/how-to/playtest.md). Runs on the agent
# host with the local token (~/.config/cloudflare/worldofnines.env), so no Cloudflare token lives in
# GitHub. Usage: tools/export/deploy-web.sh [run-id]   (default: the latest successful run)
set -euo pipefail
repo=MWest2020/roguelite
project=roguelite-playtest
run=${1:-$(gh run list -R "$repo" --workflow export.yml --status success --limit 1 --json databaseId -q '.[0].databaseId')}
[ -n "$run" ] || { echo "no successful export run" >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
gh run download "$run" -R "$repo" -n roguelite-web -D "$tmp/web"
test -s "$tmp/web/index.html" && test -s "$tmp/web/index.wasm.gz"
# Pages refuses files above 25 MiB.
if find "$tmp/web" -type f -size +25M | grep -q .; then echo "a file is above 25 MiB" >&2; exit 1; fi
set -a; . ~/.config/cloudflare/worldofnines.env; set +a
# The site must stay behind Access: refuse to deploy when the Access app is gone.
apps=$(curl -fsS -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/access/apps" \
  | jq -r '.result[].self_hosted_domains[]?')
grep -qx "$project.pages.dev" <<<"$apps" && grep -qx "\*.$project.pages.dev" <<<"$apps" \
  || { echo "no Cloudflare Access app covers $project.pages.dev; not deploying" >&2; exit 1; }
npx -y wrangler@4.86.0 pages deploy "$tmp/web" --project-name "$project" --branch main \
  --commit-message "export run $run ($(cat "$tmp/web/version.txt" 2>/dev/null || echo '?'))"
code=$(curl -s -o /dev/null -w '%{http_code}' "https://$project.pages.dev/")
[ "$code" = 302 ] || { echo "WARNING: https://$project.pages.dev/ answered $code, expected 302 to the Access login" >&2; exit 1; }
echo "deployed run $run; https://$project.pages.dev/ redirects to the Access login"
