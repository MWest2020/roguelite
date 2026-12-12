#!/bin/bash
# Deploys the Web build of an `export` workflow run to the Cloudflare Pages project
# roguelite-playtest. Public without a login since Mark's go of 4 Dec 2026, but kept out of
# search engines (noindex header; docs/how-to/playtest.md). Runs on the agent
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
# v0.7: when the run has no web artifact (the artifact storage was full), take the web zip the same
# run published to its playtest release (tag runs only, so still a reviewed build).
if ! gh run download "$run" -R "$repo" -n roguelite-web -D "$tmp/web"; then
  tag=$(gh run view "$run" -R "$repo" --json headBranch,event -q 'select(.event == "push") | .headBranch')
  case "$tag" in playtest-*) ;; *) echo "run $run has no web artifact and is no playtest tag" >&2; exit 1;; esac
  gh release download "$tag" -R "$repo" -p "roguelite-$tag-web.zip" -D "$tmp"
  mkdir -p "$tmp/web" && unzip -q "$tmp/roguelite-$tag-web.zip" -d "$tmp/web"
fi
test -s "$tmp/web/index.html"
test -s "$tmp/web/index.wasm.gz"
test -s "$tmp/web/404.html"
# Pages refuses files above 25 MiB.
if find "$tmp/web" -type f -size +25M | grep -q .; then echo "a file is above 25 MiB" >&2; exit 1; fi
set -a; . ~/.config/cloudflare/worldofnines.env; set +a
# Public, but never indexed: every response carries X-Robots-Tag noindex. Deliberately no
# robots.txt "Disallow: /": a crawler that may not fetch a page never sees its noindex header and
# could still list the bare URL. The export has no _headers of its own; fail if one ever appears,
# so nothing is silently overwritten.
[ ! -e "$tmp/web/_headers" ] || { echo "the export now ships its own _headers; merge the noindex rule by hand" >&2; exit 1; }
printf '/*\n  X-Robots-Tag: noindex, nofollow\n' > "$tmp/web/_headers"
# From the temp dir, so wrangler's local cache (.wrangler/) never lands in the repository.
(cd "$tmp" && npx -y wrangler@4.86.0 pages deploy "$tmp/web" --project-name "$project" --branch main \
  --commit-message "export run $run ($(cat "$tmp/web/version.txt" 2>/dev/null || echo '?'))")
code=$(curl -sS -o /dev/null -w '%{http_code}' "https://$project.pages.dev/")
[ "$code" = 200 ] || { echo "WARNING: https://$project.pages.dev/ answered $code, expected 200" >&2; exit 1; }
hdrs=$(curl -sS -o /dev/null -D - "https://$project.pages.dev/" | tr -d '\r')
grep -qi '^x-robots-tag:[[:space:]]*noindex' <<< "$hdrs" \
  || { echo "WARNING: https://$project.pages.dev/ has no X-Robots-Tag noindex header" >&2; exit 1; }
echo "deployed run $run; https://$project.pages.dev/ is public (200) with noindex"
