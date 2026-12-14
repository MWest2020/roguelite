#!/usr/bin/env python3
"""v0.9 (#66): writes the developer text panel's patch into a theme's text.json.

The panel (F10 in a debug build, game/dev_text_panel.gd) exports user://text_patch.json:
{"theme_text": "themes/b_helpdesk/text.json", "changes": [{key, locale, old, new}]}. This script
replaces each line's old text by the new one in the text file, touching nothing else, so
`git diff` shows exactly the changed lines. Keys follow the string tables: KEY, KEY_n (the n-th
line of list KEY) and KEY_Rn (its reply, "antwoord").

usage: python3 tools/text/apply_overrides.py PATCH.json [--text themes/b_helpdesk/text.json] [--dry-run]
Godot's user:// on Linux: ~/.local/share/godot/app_userdata/Roguelite/text_patch.json
"""
import argparse
import json
import re
import sys


def find(data, key):
    """The line dict for `key` (a string-table key) in the grouped text file, or None."""
    m = re.match(r"^(.*)_(R?)(\d+)$", key)
    stack = [data]
    while stack:
        g = stack.pop()
        for k, v in g.items():
            if k.startswith("_"):
                continue
            if k == key and isinstance(v, dict) and ("nl" in v or "en" in v):
                return v
            if m and k == m.group(1) and isinstance(v, list):
                i = int(m.group(3))
                if i < len(v):
                    line = v[i]
                    return line.get("antwoord") if m.group(2) else line
            if isinstance(v, dict) and not ("nl" in v or "en" in v):
                stack.append(v)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("patch")
    ap.add_argument("--text")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    patch = json.load(open(a.patch, encoding="utf-8"))
    path = a.text or patch.get("theme_text", "themes/b_helpdesk/text.json")
    src = open(path, encoding="utf-8").read()
    data = json.loads(src)
    bad = 0
    for c in patch.get("changes", []):
        line = find(data, c["key"])
        if line is None or line.get(c["locale"]) != c["old"]:
            print(f"skip {c['key']} ({c['locale']}): the file no longer has the old text", file=sys.stderr)
            bad += 1
            continue
        old = json.dumps(c["locale"]) + ": " + json.dumps(c["old"], ensure_ascii=False)
        new = json.dumps(c["locale"]) + ": " + json.dumps(c["new"], ensure_ascii=False)
        n = src.count(old)
        if n != 1:
            why = "is not written the same way in the file" if n == 0 else "is not unique in the file"
            print(f"skip {c['key']} ({c['locale']}): the old text {why}; edit by hand", file=sys.stderr)
            bad += 1
            continue
        src = src.replace(old, new)
        line[c["locale"]] = c["new"]
        print(f"{c['key']} ({c['locale']}): {c['old']!r} -> {c['new']!r}")
    json.loads(src)
    if not a.dry_run:
        open(path, "w", encoding="utf-8").write(src)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
