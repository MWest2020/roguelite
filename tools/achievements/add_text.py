#!/usr/bin/env python3
"""Adds or replaces string pairs in themes/b_helpdesk/text.json without reformatting the file
(Mark edits it by hand): `rows` [(key, nl, en)] go after the line holding `anchor_key` (a key
in the same section). A key that already exists is replaced in place."""
import json, re

PATH = "themes/b_helpdesk/text.json"


def line(key, nl, en, indent):
    return f'{indent}"{key}": {json.dumps({"nl": nl, "en": en}, ensure_ascii=False).replace(chr(34)+"nl"+chr(34)+": ", chr(34)+"nl"+chr(34)+": ")}'


def add(anchor_key, rows, path=PATH):
    lines = open(path, encoding="utf-8").read().split("\n")
    idx = {}
    for i, l in enumerate(lines):
        m = re.match(r'\s*"([A-Z0-9_]+)": \{"nl"', l)
        if m:
            idx[m.group(1)] = i
    at = idx[anchor_key]
    indent = re.match(r"\s*", lines[at]).group(0)
    new = []
    for key, nl, en in rows:
        if key in idx:
            i = idx[key]
            comma = "," if lines[i].rstrip().endswith(",") else ""
            lines[i] = line(key, nl, en, indent) + comma
        else:
            new.append(line(key, nl, en, indent))
    if new:
        tail_comma = lines[at].rstrip().endswith(",")
        if not tail_comma:
            lines[at] = lines[at].rstrip() + ","
        block = [l + "," for l in new[:-1]] + [new[-1] + ("," if tail_comma else "")]
        lines[at + 1:at + 1] = block
    text = "\n".join(lines)
    json.loads(text)
    open(path, "w", encoding="utf-8").write(text)
