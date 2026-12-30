#!/bin/bash
# Generates one source picture for style A's room kit with agy's generate_image (Google's image
# model through the Antigravity CLI, Mark's Ultra login), with the reference pictures refs.json
# names for it. Usage: art/stylea/room/gen.sh <name>   (reads prompts/<name>.txt, writes src/<name>.<ext>).
# The prompt file and refs.json are the provenance: PROVENANCE.md lists both per sheet.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
name=$1
prompt=$(cat "$here/prompts/$name.txt")
refs=$(cd "$here" && python3 - "$name" <<'PY'
import json, os, sys
here = os.getcwd()
frames = os.path.join(here, "..", "..", "..", "docs", "images", "art-overhaul")
slices = os.path.join(here, "..", "..", "slices")
out = []
for r in json.load(open("refs.json")).get(sys.argv[1], []):
    kind, rest = r.split("/", 1)
    base = {"frames": frames, "slices": slices}.get(kind, os.path.join(here, kind))
    out.append(os.path.realpath(os.path.join(base, rest)))
print(" ".join(out))
PY
)
refline=""
[ -n "$refs" ] && refline="Pass these image files to the tool as the input/reference images (ImagePaths), in this order: $refs."
full="Use your built-in generate_image tool exactly once, without asking questions and without writing code or files. $refline
Instruction for the image: $prompt

After the tool returns, end your reply with a single line in this exact format:
IMAGE_PATH: <absolute filesystem path to the saved image>"
out=$(cd /tmp && timeout 600 agy -p "$full" 2>&1) || true
src=$(printf '%s' "$out" | sed -n 's/^[[:space:]]*IMAGE_PATH:[[:space:]]*//p' | tail -n1 | tr -d '`')
if [ -z "$src" ] || [ ! -f "$src" ]; then
  src=$(printf '%s' "$out" | grep -oE '/[^[:space:])]+\.(png|jpg|jpeg|webp)' | head -n1 || true)
fi
[ -n "$src" ] && [ -f "$src" ] || { echo "no image for $name: $out" >&2; exit 1; }
ext=${src##*.}
rm -f "$here/src/$name".*
cp "$src" "$here/src/$name.$ext"
echo "$here/src/$name.$ext"
