#!/bin/bash
# Joins capture.sh clips into one preview clip, each with a label in the bottom left corner (the
# number Mark answers with), e.g.:
#   tools/preview/join.sh out.mp4 "1 Mike: 8 mutations" a.mp4 "2 Mike: Senior 5" b.mp4
# Labels use the theme's pixel font (Silkscreen, OFL) and are read from files, verbatim (no
# filter escaping, no text expansion); ffmpeg from the imageio-ffmpeg wheel.
set -euo pipefail
[ $# -ge 3 ] && [ $(( ($# - 1) % 2 )) -eq 0 ] || { echo "usage: $0 <out.mp4> <label> <clip.mp4> [<label> <clip.mp4> ...]" >&2; exit 1; }
out=$(realpath -m "$1")
shift
repo=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ln -s "$repo/themes/b_helpdesk/fonts/Silkscreen-Regular.ttf" "$tmp/font.ttf"
ffmpeg=$(cd /tmp && uv run --quiet --with imageio-ffmpeg==0.8.2 python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
inputs=()
filter=""
n=0
while [ $# -ge 2 ]; do
  printf '%s' "$1" > "$tmp/label$n.txt"
  test -s "$2" || { echo "no clip $2" >&2; exit 1; }
  inputs+=(-i "$(realpath "$2")")
  filter+="[$n:v]drawtext=fontfile=$tmp/font.ttf:textfile=$tmp/label$n.txt:expansion=none:x=24:y=h-60:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.7:boxborderw=10[v$n];"
  n=$((n + 1))
  shift 2
done
for k in $(seq 0 $((n - 1))); do filter+="[v$k][$k:a]"; done
filter+="concat=n=$n:v=1:a=1[v][a]"
mkdir -p "$(dirname "$out")"
"$ffmpeg" -loglevel error -y "${inputs[@]}" -filter_complex "$filter" -map "[v]" -map "[a]" \
  -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$out"
echo "wrote $out ($(du -h "$out" | cut -f1))"
