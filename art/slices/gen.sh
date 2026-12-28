#!/bin/bash
# Generates one source image for the style slices with agy's generate_image (Google's image model
# through the Antigravity CLI). Usage: art/slices/gen.sh <name>   (reads prompts/<name>.txt, writes
# src/<name>.<ext>). The prompt file is the provenance: PROVENANCE.md is built from prompts/.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
name=$1
prompt=$(cat "$here/prompts/$name.txt")
full="Use your built-in generate_image tool to create the following image, once, without asking questions. Description: $prompt

After the tool returns, end your reply with a single line in this exact format:
IMAGE_PATH: <absolute filesystem path to the saved image>"
out=$(cd /tmp && agy -p "$full" 2>&1) || true
src=$(printf '%s' "$out" | sed -n 's/^[[:space:]]*IMAGE_PATH:[[:space:]]*//p' | tail -n1)
if [ -z "$src" ] || [ ! -f "$src" ]; then
  src=$(printf '%s' "$out" | grep -oE '/[^[:space:]]+\.(png|jpg|jpeg|webp)' | head -n1 || true)
fi
[ -n "$src" ] && [ -f "$src" ] || { echo "no image for $name: $out" >&2; exit 1; }
ext=${src##*.}
rm -f "$here/src/$name".*
cp "$src" "$here/src/$name.$ext"
echo "$here/src/$name.$ext"
