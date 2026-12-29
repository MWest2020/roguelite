#!/usr/bin/env python3
"""Builds style A's worn items: themes/b_helpdesk/stylea/wear/pieces/<key>.png and stylea/wear.json
(game/stylea/wear.gd reads them; docs/reference/style-a.md §6).

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/wear/build.py
    ... build.py --check <folder> [--wear key,key] [--hero id]   also writes check sheets (not in git)

A piece is one small picture per facing (cells s, d, u side by side; a second and third row of
cells for the poses a piece has in the strike's columns), drawn by hand in pieces_*.py and laid
on the figure's anchor by the game. What recolours the figure itself (shoes, a shirt) is a
`sheet` piece: one picture per hero, made here from the hero's own sheet, so RUN THIS BUILD AGAIN
WHEN A HERO'S SHEET CHANGES (check.py fails when a sheet piece no longer fits its figure).
"""
import argparse
import importlib
import json
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import lib  # noqa: E402

OUT = lib.STYLE / "wear" / "pieces"
FACINGS = ["s", "d", "u"]
MODULES = ["pieces_start", "pieces_head", "pieces_body", "pieces_hands", "pieces_sheet", "pieces_mutations"]
HEROES = ["eerstelijns", "hotdesker", "sysadmin", "vera"]


def collect() -> dict:
    out = {}
    for name in MODULES:
        try:
            mod = importlib.import_module(name)
        except ModuleNotFoundError:
            continue
        for p in mod.PIECES:
            assert p["key"] not in out, p["key"]
            out[p["key"]] = p
    return out


def _resolve(row: dict) -> dict:
    cells = {}
    for f in FACINGS:
        c = row.get(f)
        if isinstance(c, str):
            src = row[c[1:]]
            c = src.mirrored() if c[0] == "~" else src
        cells[f] = c.finished() if c is not None else None
    return cells


def build_piece(p: dict) -> tuple:
    """The picture and the piece's entry of wear.json."""
    rows = [_resolve(r) for r in p["rows"]]
    # (a hero's own drawing of the piece, <key>-<hero>.png: the same cells and origin)
    own = {hero: [_resolve(r) for r in rs] for hero, rs in (p.get("rows_for") or {}).items()}
    cells = [c for rr in [rows] + list(own.values()) for r in rr for c in r.values() if c is not None]
    left = max(c.anchor[0] for c in cells)
    up = max(c.anchor[1] for c in cells)
    right = max(c.a.shape[1] - c.anchor[0] for c in cells)
    down = max(c.a.shape[0] - c.anchor[1] for c in cells)
    cw = -(-(left + right) // 4) * 4
    ch = -(-(up + down) // 4) * 4
    def paint(rows_):
        img = np.zeros((ch * len(rows_), cw * 3, 4), np.uint8)
        for ri, r in enumerate(rows_):
            for fi, f in enumerate(FACINGS):
                c = r[f]
                if c is None:
                    continue
                x0 = fi * cw + left - c.anchor[0]
                y0 = ri * ch + up - c.anchor[1]
                img[y0:y0 + c.a.shape[0], x0:x0 + c.a.shape[1]] = c.a
        return img
    img = paint(rows)
    p["_own"] = {hero: paint(rs) for hero, rs in own.items()}
    hide = sorted(set(p.get("hide", [])) | {f for f in FACINGS if rows[0][f] is None}, key=FACINGS.index)
    assert all(rows[0][f] is not None for f in FACINGS if f not in p.get("hide", [])) or True
    d = {"zone": p["zone"]}
    if p.get("anchor") is not None:
        d["anchor"] = p["anchor"]
    d["cell"] = [int(cw), int(ch)]
    d["origin"] = [int(left), int(up)]
    d["behind"] = list(p.get("behind", []))
    if hide:
        d["hide"] = hide
    if p.get("at"):
        at = {int(k): v for k, v in p["at"].items()}
        # (1c round 3: a throw column has the upper body of column 10, 11 or 20, art/stylea/figures/throw.py: what
        # differs in that column, a keyboard in both hands, a cable the sheet draws, differs in the throw too)
        for c, u in THROW.items():
            if u in at and c not in at:
                at[c] = at[u]
        d["at"] = {str(k): v for k, v in sorted(at.items())}
    if p.get("also"):
        # (a facing an `also` row has no cell for is not drawn)
        d["also"] = [{**e, "hide": e.get("hide", [f for f in FACINGS if rows[e["row"]][f] is None])} for e in p["also"]]
    if p.get("nudge"):
        d["nudge"] = p["nudge"]
    if p.get("baked"):
        d["baked"] = p["baked"]
    for k in ("slot", "rank", "sheet_for"):
        if p.get(k) is not None:
            d[k] = p[k]
    return img, d


def save(img: np.ndarray, path) -> None:
    """Writes a picture only when it changed (an untouched file needs no new import)."""
    import io
    buf = io.BytesIO()
    Image.fromarray(img, "RGBA").save(buf, "PNG", optimize=True)
    if not path.exists() or path.read_bytes() != buf.getvalue():
        path.write_bytes(buf.getvalue())


def figures() -> dict:
    return json.loads((lib.STYLE / "figures.json").read_text())["figures"]


# The heroes' throw columns and the column whose upper body each has (art/stylea/figures/throw.py).
THROW = {25 + 3 * w + j: u for w in range(8) for j, u in enumerate((10, 11, 20))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", default="")
    ap.add_argument("--wear", default="")
    ap.add_argument("--hero", default="")
    ap.add_argument("--strip", default="", help="large frames instead of whole sheets: row+column pairs like s0,s2,d8,u8,S0 (S: mirrored)")
    args = ap.parse_args()
    theme = json.loads((lib.REPO / "themes" / "b_helpdesk" / "theme.json").read_text())
    zones = theme["wear_zones"]
    order = [k for k in theme["wear"] if not k.startswith("_")]
    pieces = collect()
    figs = figures()
    OUT.mkdir(parents=True, exist_ok=True)
    table = {}
    for key in sorted(pieces, key=lambda k: order.index(k) if k in order else 999):
        p = pieces[key]
        assert key in order, f"{key}: not a wear key of theme.json"
        p["zone"] = zones.get(key, "")
        if p.get("sheet") is not None:
            for hero in HEROES:
                m = figs[hero]
                src = np.asarray(Image.open(lib.STYLE / m["sheet"]).convert("RGBA")).copy()
                over = p["sheet"](hero, m, src)
                save(over, OUT / f"{key}-{hero}.png")
            table[key] = {"zone": p["zone"], "sheet": True, "behind": [], **({"hide": p["hide"]} if p.get("hide") else {})}
            continue
        img, d = build_piece(p)
        save(img, OUT / f"{key}.png")
        for hero, own in p["_own"].items():
            save(own, OUT / f"{key}-{hero}.png")
        table[key] = d
        # (for some heroes the piece is their own sheet recoloured: dark glasses on glasses)
        for hero, make in (p.get("sheet_of") or {}).items():
            m = figs[hero]
            src = np.asarray(Image.open(lib.STYLE / m["sheet"]).convert("RGBA")).copy()
            save(make(hero, m, src), OUT / f"{key}-{hero}.png")
        if p.get("sheet_of"):
            d["sheet_for"] = sorted(p["sheet_of"])
    # The hands, frame by frame (hands.py), and the sheets without what a hand has drawn in.
    import hands
    import without
    wo = {}
    for hero, zones in without.WITHOUT.items():
        m = figs[hero]
        src = np.asarray(Image.open(lib.STYLE / m["sheet"]).convert("RGBA")).copy()
        for zone, make in zones.items():
            name = f"{hero}-without-{zone}.png"
            save(make(hero, m, src, hands.table(figs)[hero]), OUT / name)
            wo.setdefault(hero, {})[zone] = "wear/pieces/" + name
    doc = ("Style A's worn items (art/stylea/wear/build.py writes this file; game/stylea/wear.gd reads it; "
           "docs/reference/style-a.md §6). Per wear key of theme.json, in drawing order: zone (theme.json wear_zones), "
           "anchor (the figure's anchor of figures.json it sits on when that is not the zone; two names: their middle), "
           "cell [w, h] and origin [x, y] (the point of a cell on the anchor) of wear/pieces/<key>.png (cells s, d, u side by "
           "side; more rows: other poses), behind (facings drawn behind the figure), hide (facings not drawn), "
           "at (column of the figure's sheet -> what differs there: row, anchor, behind, hide), also (more rows of cells drawn with the piece: row, anchor, behind, hide), sheet (true: one picture "
           "per hero, wear/pieces/<key>-<figure id>.png, laid out as the figure's sheet), nudge (figure id -> facing -> [dx, dy]), baked (figures whose own sheet draws this piece: not drawn again). "
           "slot and rank: the cap across zones (of the pieces and also-rows of one slot, chest or back, only the lowest rank is drawn in a frame); sheet_for: figures for which the piece is a sheet picture. "
           "bare_columns: columns of a figure's sheet in which nothing is worn (the hero lies on the floor). "
           "hands: figure id -> hand -> row -> a point per column (art/stylea/wear/hands.py). "
           "without: figure id -> zone -> the figure's sheet without what it has drawn in that hand, shown while a piece is held there.")
    (lib.STYLE / "wear.json").write_text(json.dumps({"_doc": doc, "bare_columns": [15], "pieces": table, "without": wo, "hands": hands.table(figs)}, indent=1) + "\n")
    print(f"{len(table)} pieces -> {OUT}")
    if args.check:
        import preview
        heroes = [h for h in args.hero.split(",") if h] or HEROES
        worn = [k for k in args.wear.split(",") if k]
        if args.strip:
            for h in heroes:
                shots = [(h, t[0].lower(), int(t[1:]), t[0].isupper()) for t in args.strip.split(",")]
                preview.strip(args.check, f"strip-{h}", worn or list(table), shots)
            return
        preview.sheets(args.check, [k for k in args.wear.split(",") if k], [h for h in args.hero.split(",") if h] or HEROES)


if __name__ == "__main__":
    main()
