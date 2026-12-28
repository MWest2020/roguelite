#!/bin/bash
# Deploys the Web build of an `export` workflow run to the Cloudflare Pages project
# roguelite-playtest. Public without a login since Mark's go of 4 Dec 2026, but kept out of
# search engines (noindex header; docs/how-to/playtest.md). Runs on the agent
# host with the local token (~/.config/cloudflare/worldofnines.env), so no Cloudflare token lives in
# GitHub. Usage: tools/export/deploy-web.sh [run-id]
# Default run: the latest successful export run of a playtest-* tag (a push: the push trigger
# fires only for tags) or a manual run on main; never a pull request or a manual run on another
# branch (an unreviewed branch must not reach the site).
# v0.15c previews (docs/how-to/polish-previews.md): tools/export/deploy-web.sh --preview=<topic>
# [run-id] deploys a manual export run of the branch preview/<topic> to the Pages branch
# preview-<topic>, i.e. https://preview-<topic>.roguelite-playtest.pages.dev/, never to the main
# site; the same noindex header.
set -euo pipefail
repo=MWest2020/roguelite
project=roguelite-playtest
topic=
if [[ ${1:-} == --preview=* ]]; then
  topic=${1#--preview=}
  shift
  [[ $topic =~ ^[a-z0-9]([a-z0-9-]{0,29}[a-z0-9])?$ ]] \
    || { echo "a preview topic is lowercase letters, digits and inner dashes" >&2; exit 1; }
fi
# Anything else that looks like a flag, or a second argument, is a mistake (agy's review of #92:
# "<run-id> --preview=x" must never fall through to the main site).
[ $# -le 1 ] && [[ ${1:-} != -* ]] || { echo "usage: $0 [--preview=<topic>] [run-id]" >&2; exit 1; }
[ -z "${1:-}" ] || [[ $1 =~ ^[0-9]+$ ]] || { echo "a run id is a number" >&2; exit 1; }
if [ -n "$topic" ]; then
  want="select(.event == \"workflow_dispatch\" and .headBranch == \"preview/$topic\")"
  pages_branch=preview-$topic
  host=$pages_branch.$project.pages.dev
else
  want='select((.event == "push" and (.headBranch | startswith("playtest-"))) or (.event == "workflow_dispatch" and .headBranch == "main"))'
  pages_branch=main
  host=$project.pages.dev
fi
if [ -n "${1:-}" ]; then
  # An explicit run must be one this target takes, too (a preview run never reaches main).
  run=$(gh run view "$1" -R "$repo" --json databaseId,event,headBranch,conclusion \
    -q "select(.conclusion == \"success\") | $want | .databaseId")
  [ -n "$run" ] || { echo "run $1 is not a successful export run for $host" >&2; exit 1; }
else
  run=$(gh run list -R "$repo" --workflow export.yml --status success --limit 30 --json databaseId,event,headBranch \
    -q "[.[] | $want][0].databaseId // empty")
fi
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
# A preview build (the export writes preview.txt when the branch carries res://preview.cfg: it
# starts on a later floor and saves nothing) never goes to the main site.
if [ -z "$topic" ] && [ -e "$tmp/web/preview.txt" ]; then
  echo "run $run is a preview build (preview.txt): it does not go to the main site" >&2; exit 1
fi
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
(cd "$tmp" && npx -y wrangler@4.86.0 pages deploy "$tmp/web" --project-name "$project" --branch "$pages_branch" \
  --commit-message "export run $run ($(cat "$tmp/web/version.txt" 2>/dev/null || echo '?'))")
code=$(curl -sS -o /dev/null -w '%{http_code}' "https://$host/")
[ "$code" = 200 ] || { echo "WARNING: https://$host/ answered $code, expected 200" >&2; exit 1; }
hdrs=$(curl -sS -o /dev/null -D - "https://$host/" | tr -d '\r')
grep -qi '^x-robots-tag:[[:space:]]*noindex' <<< "$hdrs" \
  || { echo "WARNING: https://$host/ has no X-Robots-Tag noindex header" >&2; exit 1; }
echo "deployed run $run; https://$host/ is public (200) with noindex"
