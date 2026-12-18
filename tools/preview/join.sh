#!/bin/bash
# Joins capture.sh clips into one preview clip, each with a label in the top left corner (the
# number Mark answers with), e.g.:
#   tools/preview/join.sh out.mp4 "1 Mike: 8 mutations" a.mp4 "2 Mike: Senior 5" b.mp4
# Labels use the theme's pixel font (Silkscreen, OFL); ffmpeg from the imageio-ffmpeg wheel.
set -euo pipefail
out=${1:?out.mp4}
shift
cd "$(dirname "$0")/../.."
font=$PWD/themes/b_helpdesk/fonts/Silkscreen-Regular.ttf
ffmpeg=$(uv run --quiet --with imageio-ffmpeg==0.8.2 python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
inputs=()
filter=""
n=0
while [ $# -ge 2 ]; do
  label=${1//:/\\:}
  label=${label//\'/}
  inputs+=(-i "$2")
  filter+="[$n:v]drawtext=fontfile=$font:text='$label':x=24:y=h-60:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.7:boxborderw=10[v$n];"
  n=$((n + 1))
  shift 2
done
for k in $(seq 0 $((n - 1))); do filter+="[v$k][$k:a]"; done
filter+="concat=n=$n:v=1:a=1[v][a]"
"$ffmpeg" -loglevel error -y "${inputs[@]}" -filter_complex "$filter" -map "[v]" -map "[a]" \
  -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$out"
echo "wrote $out ($(du -h "$out" | cut -f1))"
