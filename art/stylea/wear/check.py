#!/usr/bin/env python3
"""Checks style A's worn items (themes/b_helpdesk/stylea/wear/pieces/, stylea/wear.json) against the
style lock (docs/reference/style-a.md) and against the figures they are worn on.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/wear/check.py

Fails (exit 1) when: a picture has a colour that is not on the palette, an alpha that is not 0
or 255, or a size that is no multiple of 4; a key of wear.json has no picture (or a picture no
key); a picture's size does not fit its cell and rows; a key is no wear key of theme.json or its
zone differs from theme.json's; a piece's anchor (in any column) is one the heroes have no
anchors for; a sheet piece does not fit its hero's sheet (the sheet changed: run build.py
again); a facing that is shown has an empty cell. Lists as warnings: hand anchors that lie on a
foot (figures.json; the game holds such a piece at the hip), and the wear keys of theme.json
that have no style A piece yet.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
STYLE = REPO / "themes" / "b_helpdesk" / "stylea"
HEROES = ["eerstelijns", "hotdesker", "sysadmin", "vera"]
FACINGS = ["s", "d", "u"]


def main() -> int:
    pal = {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((HERE.parent / "palette.json").read_text())["colors"]}
    theme = json.loads((REPO / "themes" / "b_helpdesk" / "theme.json").read_text())
    wear = json.loads((STYLE / "wear.json").read_text())
    figs = json.loads((STYLE / "figures.json").read_text())["figures"]
    keys = [k for k in theme["wear"] if not k.startswith("_")]
    errors, warnings = [], []
    used = set()

    def picture(name: str):
        p = STYLE / "wear" / "pieces" / name
        if not p.exists():
            errors.append(f"{name}: missing")
            return None
        used.add(name)
        if not (p.parent / (name + ".import")).exists():
            warnings.append(f"{name}: not imported yet (run the Godot import and commit the .import file)")
        a = np.asarray(Image.open(p).convert("RGBA"))
        if a.shape[0] % 4 or a.shape[1] % 4:
            errors.append(f"{name}: size {a.shape[1]}x{a.shape[0]} is no multiple of 4")
        if not np.isin(a[..., 3], (0, 255)).all():
            errors.append(f"{name}: alpha other than 0 or 255")
        off = {tuple(c) for c in a[a[..., 3] > 0][:, :3]} - pal
        if off:
            errors.append(f"{name}: {len(off)} colours not on the palette, e.g. {sorted(off)[0]}")
        return a

    for key, d in wear["pieces"].items():
        if key not in keys:
            errors.append(f"{key}: not a wear key of theme.json")
        if d.get("zone", "") != theme["wear_zones"].get(key, ""):
            errors.append(f"{key}: zone {d.get('zone')!r} is not theme.json's {theme['wear_zones'].get(key, '')!r}")
        for f in d.get("behind", []) + d.get("hide", []):
            if f not in FACINGS:
                errors.append(f"{key}: unknown facing {f!r}")
        if d.get("sheet"):
            for hero in HEROES:
                a = picture(f"{key}-{hero}.png")
                if a is None:
                    continue
                src = np.asarray(Image.open(STYLE / figs[hero]["sheet"]).convert("RGBA"))
                if a.shape != src.shape:
                    errors.append(f"{key}-{hero}.png: {a.shape[1]}x{a.shape[0]}, the figure's sheet is {src.shape[1]}x{src.shape[0]}: run build.py again")
                    continue
                if not (a[..., 3] > 0).any():
                    errors.append(f"{key}-{hero}.png: empty")
                # what recolours the figure lies on the figure; only the floor row under the soles may be new
                ch, foot = figs[hero]["cell"][1], figs[hero]["foot"][1]
                ys = np.arange(a.shape[0]) % ch
                beside = (a[..., 3] > 0) & (src[..., 3] == 0) & (ys != foot)[:, None]
                if beside.any():
                    errors.append(f"{key}-{hero}.png: {int(beside.sum())} pixels beside the figure: the sheet changed, run build.py again")
            continue
        a = picture(f"{key}.png")
        cw, ch = d["cell"]
        rows = 1 + max([int(o.get("row", 0)) for o in list(d.get("at", {}).values()) + d.get("also", [])] + [0])
        if a is not None:
            if a.shape[1] != cw * 3 or a.shape[0] != ch * rows:
                errors.append(f"{key}.png: {a.shape[1]}x{a.shape[0]}, wear.json says 3 x {rows} cells of {cw}x{ch}")
            else:
                for fi, f in enumerate(FACINGS):
                    if f not in d.get("hide", []) and not (a[:ch, fi * cw:(fi + 1) * cw, 3] > 0).any():
                        errors.append(f"{key}.png: facing {f} is shown but its cell is empty")
        # (the origin may lie outside the cell: a piece that hangs beside its anchor; not far)
        if not (-48 <= d["origin"][0] <= cw + 48 and -48 <= d["origin"][1] <= ch + 48):
            errors.append(f"{key}: origin {d['origin']} far outside its cell")
        names = [d.get("anchor", d.get("zone", ""))] + [o["anchor"] for o in list(d.get("at", {}).values()) + d.get("also", []) if "anchor" in o]
        for name in names:
            for n in (name if isinstance(name, list) else [name]):
                if n == "foot":
                    continue
                for hero in HEROES:
                    an = figs[hero].get("anchors", {}).get(n)
                    if an is None or any(len(an.get(f, [])) != figs[hero]["cols"] for f in FACINGS):
                        errors.append(f"{key}: anchor {n!r}: {hero} has no such anchors (figures.json)")
        for hero in d.get("baked", []) + list(d.get("nudge", {})):
            if hero not in figs:
                errors.append(f"{key}: unknown figure {hero!r}")
    for p in sorted((STYLE / "wear" / "pieces").glob("*.png")):
        if p.name not in used:
            errors.append(f"{p.name}: no piece of wear.json uses it")
    for hero in HEROES:
        an = figs[hero].get("anchors", {})
        for hand in ("left_hand", "right_hand"):
            for f in FACINGS:
                low = [c for c, (p, t) in enumerate(zip(an[hand][f], an["torso"][f])) if p[1] - t[1] > 14 and c < 14]
                if low:
                    warnings.append(f"figures.json: {hero} {hand} {f}: the anchor lies on a foot in columns {low}")
    left = [k for k in keys if k not in wear["pieces"]]
    for w in warnings:
        print("warning:", w)
    print(f"{len(wear['pieces'])} pieces, {len(used)} pictures; no style A piece yet for {len(left)} wear keys: {', '.join(left) or '-'}")
    for e in errors:
        print("ERROR:", e)
    print("FAIL" if errors else "ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
