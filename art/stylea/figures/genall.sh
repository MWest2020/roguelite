#!/bin/bash
# Every picture that is not there yet, one after the other (walk first: the action sheet is made after it).
here=$(cd "$(dirname "$0")" && pwd)
for id in "$@"; do
  for kind in walk act; do
    ls "$here/src/$id-$kind".* >/dev/null 2>&1 && continue
    "$here/genr.sh" "$id-$kind" || echo "FAILED $id-$kind"
  done
done
