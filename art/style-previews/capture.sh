#!/bin/bash
# PREVIEW ONLY. A clip of one style preview (preview/style_preview.tscn, the bot plays): an mp4 at
# 3x (1440x810, H.264), a GIF at 2x (960x540, 15 fps) and a still (PNG, 3x) for the contact sheet.
# Usage: art/style-previews/capture.sh <a|b|c> <outdir> [seconds=14] [still-second=8]
# Memory-capped and niced like every Godot run on the shared host; Xvfb; the movie maker writes
# every frame, so a slow software renderer still gives a smooth 30 fps clip.
set -euo pipefail
style=${1:?style}
out=$(realpath -m "${2:?outdir}")
secs=${3:-14}
still=${4:-8}
fps=30
repo=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out"
timeout $((secs * 20 + 180)) nice -n 10 systemd-run --user --scope -q -p MemoryMax=3000M -p MemorySwapMax=0 \
  xvfb-run -a -s "-screen 0 960x540x24" godot --path "$repo" --rendering-driver opengl3 \
  --write-movie "$tmp/f.png" --fixed-fps "$fps" --quit-after $((secs * fps)) \
  res://preview/style_preview.tscn -- --style="$style" --demo > "$tmp/godot.log" 2>&1 \
  || { tail -20 "$tmp/godot.log" >&2; echo "capture failed" >&2; exit 1; }
if grep -E "SCRIPT ERROR" "$tmp/godot.log"; then echo "the run had script errors" >&2; exit 1; fi
ffmpeg=$(cd /tmp && uv run --quiet --with imageio-ffmpeg==0.8.2 python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
"$ffmpeg" -loglevel error -y -framerate $fps -i "$tmp/f%08d.png" -an -vf "scale=1440:810:flags=neighbor" \
  -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -movflags +faststart "$out/roguelite-style-$style.mp4"
"$ffmpeg" -loglevel error -y -framerate $fps -i "$tmp/f%08d.png" -an -vf \
  "fps=15,scale=960:540:flags=neighbor,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" \
  "$out/roguelite-style-$style.gif"
"$ffmpeg" -loglevel error -y -framerate $fps -start_number $((still * fps)) -i "$tmp/f%08d.png" -frames:v 1 -vf "scale=1440:810:flags=neighbor" "$out/roguelite-style-$style-still.png"
if [ -n "${KEEP:-}" ]; then mkdir -p "$KEEP"; cp "$tmp"/f*.png "$KEEP"/; fi
ls -la "$out"/roguelite-style-"$style"*
