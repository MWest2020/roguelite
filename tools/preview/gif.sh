#!/bin/bash
# v0.17 a short GIF of play for a review or a mail (the bot plays a seeded room): Godot's movie
# maker writes every frame (a slow software renderer still gives a smooth clip), ffmpeg (from the
# imageio-ffmpeg wheel) makes a GIF at 2x (960x540, 20 fps) and a 3x still of second `STILL`.
# Usage: tools/preview/gif.sh <out.gif> <seconds> [game flags, e.g. --seed=KANTRFGH --types=de_klant --room=normal]
# Needs a display: Xvfb, memory-capped and niced like every Godot run on the shared host.
set -euo pipefail
[ $# -ge 2 ] || { echo "usage: $0 <out.gif> <seconds> [game flags]" >&2; exit 1; }
out=$(realpath -m "$1")
secs=$2
shift 2
fps=30
repo=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rc=0
timeout $((secs * 25 + 180)) nice -n 10 systemd-run --user --scope -q -p MemoryMax=3000M -p MemorySwapMax=0 \
  xvfb-run -a -s "-screen 0 960x540x24" godot --path "$repo" --rendering-driver opengl3 \
  --write-movie "$tmp/f.png" --fixed-fps "$fps" --quit-after $((secs * fps)) \
  -- --bot --locale=nl "$@" > "$tmp/godot.log" 2>&1 || rc=$?
if [ "$rc" -ne 0 ]; then tail -20 "$tmp/godot.log" >&2; echo "the capture ended with code $rc" >&2; exit 1; fi
if grep -E "SCRIPT ERROR" "$tmp/godot.log"; then echo "the run had script errors" >&2; exit 1; fi
ffmpeg=$(cd /tmp && uv run --quiet --with imageio-ffmpeg==0.8.2 python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
mkdir -p "$(dirname "$out")"
"$ffmpeg" -loglevel error -y -framerate $fps -i "$tmp/f%08d.png" -an -vf \
  "fps=20,scale=960:540:flags=neighbor,split[a][b];[a]palettegen=max_colors=160:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" \
  "$out"
still=${STILL:-$((secs / 2))}
"$ffmpeg" -loglevel error -y -framerate $fps -start_number $((still * fps)) -i "$tmp/f%08d.png" -frames:v 1 \
  -vf "scale=1440:810:flags=neighbor" "${out%.gif}-still.png"
if [ -n "${KEEP:-}" ]; then mkdir -p "$KEEP"; cp "$tmp"/f*.png "$KEEP"/; fi
echo "wrote $out ($(du -h "$out" | cut -f1), ${secs} s)"
