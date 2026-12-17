#!/bin/bash
# Pushes a playtest release to the public itch.io page
# https://mwest2020.itch.io/have-you-tried-turning-it-on-and-off-again with itch.io's butler:
# the release's Windows, Linux and Web zips go to the channels windows, linux and html5 (html5 is
# played in the browser on itch). Runs on the agent host, like deploy-web.sh, so no itch.io key
# lives in GitHub (an itch.io API key opens the whole account, not just this page).
# Usage: tools/export/deploy-itch.sh [--force] [playtest-tag]
# Default tag: the newest playtest-* release. Only releases are pushed, never a branch or pull
# request run: a release comes from a tag, so from a reviewed build.
# Pushes a tag once: the last pushed tag is kept in ~/.local/state/roguelite/itch-pushed, and a
# second call for the same tag does nothing (--force pushes again). So a cron line on the agent
# host can run it every few minutes (docs/how-to/playtest.md, "itch.io").
# The key: BUTLER_API_KEY from ~/.config/itch/butler.env (chmod 600), else butler's own login
# (`butler login`). The script never prints it.
set -euo pipefail
repo=MWest2020/roguelite
target=mwest2020/have-you-tried-turning-it-on-and-off-again
state=${XDG_STATE_HOME:-$HOME/.local/state}/roguelite/itch-pushed
force=0
if [ "${1:-}" = --force ]; then force=1; shift; fi
tag=${1:-$(gh release list -R "$repo" --limit 30 --json tagName,isDraft,createdAt \
  -q '[.[] | select((.isDraft | not) and (.tagName | startswith("playtest-")))] | sort_by(.createdAt) | last | .tagName // empty')}
[ -n "$tag" ] || { echo "no playtest release" >&2; exit 1; }
case "$tag" in playtest-*) ;; *) echo "$tag is no playtest tag" >&2; exit 1;; esac
if [ "$force" = 0 ] && [ -f "$state" ] && [ "$(cat "$state")" = "$tag" ]; then
  echo "$tag is already on itch.io (--force pushes it again)"; exit 0
fi
command -v butler >/dev/null || { echo "butler is not on PATH; install it (docs/how-to/playtest.md, itch.io)" >&2; exit 1; }
# shellcheck disable=SC1090
if [ -f ~/.config/itch/butler.env ]; then set -a; . ~/.config/itch/butler.env; set +a; fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for p in windows-x86_64 linux-x86_64 web; do
  gh release download "$tag" -R "$repo" -p "roguelite-$tag-$p.zip" -D "$tmp"
  mkdir -p "$tmp/$p" && unzip -q "$tmp/roguelite-$tag-$p.zip" -d "$tmp/$p"
done
test -s "$tmp/windows-x86_64/roguelite.exe"
test -x "$tmp/linux-x86_64/roguelite.x86_64"
# itch.io plays the html5 channel from the index.html at the root of the upload. The engine file
# stays gzipped: the page's head shim unpacks index.wasm.gz itself, also when the server already
# sends it gzip-encoded (export_presets.cfg).
test -s "$tmp/web/index.html"
test -s "$tmp/web/index.wasm.gz"
# itch.io's own limits for a browser game: 1000 files, 500 MB unpacked, 200 MB a file.
[ "$(find "$tmp/web" -type f | wc -l)" -le 1000 ] || { echo "the web build has over 1000 files" >&2; exit 1; }
if find "$tmp/web" -type f -size +200M | grep -q .; then echo "a web file is above 200 MB" >&2; exit 1; fi
butler push "$tmp/windows-x86_64" "$target:windows" --userversion "$tag"
butler push "$tmp/linux-x86_64" "$target:linux" --userversion "$tag"
butler push "$tmp/web" "$target:html5" --userversion "$tag"
mkdir -p "$(dirname "$state")" && echo "$tag" > "$state"
butler status "$target"
echo "pushed $tag to https://mwest2020.itch.io/have-you-tried-turning-it-on-and-off-again"
