#!/bin/bash
# A preview clip for Mark (docs/how-to/polish-previews.md): the bot plays a seeded run for N
# seconds with the music and sound effects on (--audio), Godot's movie maker writes every frame
# and the mixed audio (no real-time capture, so a slow software renderer still gives a smooth
# 30 fps clip), and ffmpeg (from the imageio-ffmpeg wheel; no system ffmpeg needed) turns it into
# an H.264/AAC mp4 that plays in any mail client and phone.
#
# Usage: tools/preview/capture.sh <out.mp4> <seconds> [game flags, e.g. --seed=KANTRFGH --floor=3 --god]
# Needs a display: runs under Xvfb at 960x540, memory-capped like every Godot run on the shared host.
set -euo pipefail
[ $# -ge 2 ] || { echo "usage: $0 <out.mp4> <seconds> [game flags]" >&2; exit 1; }
out=$(realpath -m "$1")
secs=$2
shift 2
[[ $secs =~ ^[1-9][0-9]{0,3}$ ]] || { echo "seconds: a whole number from 1" >&2; exit 1; }
fps=30
repo=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rc=0
timeout $((secs * 20 + 180)) systemd-run --user --scope -q -p MemoryMax=2G -p MemorySwapMax=0 \
  xvfb-run -a -s "-screen 0 960x540x24" godot --path "$repo" --rendering-driver opengl3 \
  --write-movie "$tmp/clip.avi" --fixed-fps "$fps" --quit-after $((secs * fps)) \
  -- --bot --audio --locale=en "$@" > "$tmp/godot.log" 2>&1 || rc=$?
# A timeout, the memory cap or a crash leaves a truncated movie: never encode that as a preview.
if [ "$rc" -ne 0 ]; then tail -20 "$tmp/godot.log" >&2; echo "the capture ended with code $rc" >&2; exit 1; fi
if grep -E "SCRIPT ERROR" "$tmp/godot.log"; then echo "the run had script errors" >&2; exit 1; fi
test -s "$tmp/clip.avi" || { tail -20 "$tmp/godot.log" >&2; echo "no movie written" >&2; exit 1; }
ffmpeg=$(cd /tmp && uv run --quiet --with imageio-ffmpeg==0.8.2 python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
mkdir -p "$(dirname "$out")"
# The movie maker writes the 480x270 game grid; 3x with hard pixel edges (1440x810) so the small
# text reads on a phone. The audio is brought up to a normal listening level as a whole (the game's
# defaults are quiet on purpose); the balance between music and sound effects stays as in the game.
# v0.15g (Mark, 19 Dec 2026, on music-2: "het volume wisselt soms"): one fixed gain for the whole
# clip (measured first, ebur128), under a peak limiter that only catches peaks. v0.15c-f used
# one-pass loudnorm, which turns the gain up and down while the clip plays: the clip itself made
# the volume change.
meas=$("$ffmpeg" -nostats -i "$tmp/clip.avi" -vn -af ebur128 -f null - 2>&1 | awk '/Summary:/{s=1} s && $1 == "I:" {print $2; exit}')
gain=$(awk -v m="$meas" 'BEGIN { if (m == "" || m + 0 < -70) print 0; else printf "%.2f", -20 - m }')
"$ffmpeg" -loglevel error -y -i "$tmp/clip.avi" -vf "scale=1440:810:flags=neighbor" \
  -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p \
  -af "volume=${gain}dB,alimiter=limit=0.84:attack=5:release=60:level=0" -ar 48000 -c:a aac -b:a 128k -movflags +faststart "$out"
echo "wrote $out ($(du -h "$out" | cut -f1), ${secs} s)"
