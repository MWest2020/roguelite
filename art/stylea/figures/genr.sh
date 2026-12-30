#!/bin/bash
# gen.sh with up to four tries (the service is often at capacity).
here=$(cd "$(dirname "$0")" && pwd)
for n in 1 2 3 4; do "$here/gen.sh" "$1" 2>/dev/null && exit 0; sleep 8; done
echo "no image for $1" >&2; exit 1
