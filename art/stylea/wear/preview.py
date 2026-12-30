#!/usr/bin/env python3
"""Check sheets for the worn items: every frame of a hero's sheet with pieces on, composed the
way game/stylea/wear.gd does it (so a mistake in a picture shows before the game runs).
Called by build.py --check; not part of the game."""
import json
import pathlib

import numpy as np
from PIL import Image

import lib

FACINGS = ["s", "d", "u"]


def _point(anchors, name, row, col, foot=(0, 0), swap=False):
    if name == "foot":
        return tuple(foot)
    if isinstance(name, list):
        pts = [_point(anchors, n, row, col, foot, swap) for n in name]
        return (int(np.floor(sum(p[0] for p in pts) / len(pts))), int(np.floor(sum(p[1] for p in pts) / len(pts))))
    if swap and name.endswith("_hand"):
        name = "right_hand" if name == "left_hand" else "left_hand"
    return tuple(anchors[name][row][col])


def _round(v: float) -> int:
    """Godot's roundf: halves away from zero."""
    return int(np.floor(abs(v) + 0.5) * (1 if v >= 0 else -1))


def fixed_anchors(fig: dict, hands: dict) -> dict:
    """wear.gd `_anchors_of`: the figure's anchors, the hands from wear.json `hands`."""
    out = dict(fig["anchors"])
    out.update(hands)
    return out


def layers_of(d: dict, col: int) -> list:
    over = d.get("at", {}).get(str(col), {})
    return [over] + ([] if "row" in over else d.get("also", []))


def slot_of(d: dict, layer: dict, i: int) -> str:
    return layer.get("slot", d.get("slot", "") if i == 0 else "")


def is_sheet(d: dict, hero: str) -> bool:
    return bool(d.get("sheet")) or hero in d.get("sheet_for", [])


def lost(best: dict, d: dict, layers: list, key: str) -> bool:
    slot = slot_of(d, layers[0], 0)
    return bool(slot) and slot in best and best[slot][1] != key


def shown(wear: dict, hero: str, row: str, col: int, worn: list) -> dict:
    """wear.gd `shown`: the cap across zones."""
    best = {}
    for pass_no in (0, 1):
        for key, d in wear["pieces"].items():
            if key not in worn or hero in d.get("baked", []) or is_sheet(d, hero):
                continue
            layers = layers_of(d, col)
            if pass_no == 0 and layers[0].get("hands") and row not in layers[0].get("hide", d.get("hide", [])):
                best["hands"] = (0, key, 0)
            if pass_no == 1 and lost(best, d, layers, key):
                continue
            for i, layer in enumerate(layers):
                if (i == 0) != (pass_no == 0) or row in layer.get("hide", d.get("hide", [])):
                    continue
                slot = slot_of(d, layer, i)
                if not slot:
                    continue
                rank = layer.get("rank", d.get("rank", 9))
                if slot not in best or rank < best[slot][0]:
                    best[slot] = (rank, key, i)
    return best


def compose(fig: dict, sheet: Image.Image, hero: str, wear: dict, textures: dict, worn: list, row: str, col: int, left: bool, pad: int = 16) -> Image.Image:
    cw, ch = fig["cell"]
    ri = FACINGS.index(row)
    fx, fy = fig["foot"]
    W, H = cw + 2 * pad, ch + 2 * pad
    back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox, oy = pad + fx, pad + fy          # the foot point on the canvas
    anchors = fig.get("_fixed") or fig.setdefault("_fixed", fixed_anchors(fig, wear.get("hands", {}).get(hero, {})))
    steady = left and row != "s"
    held = set()
    if col not in wear.get("bare_columns", []):
        best = shown(wear, hero, row, col, worn)
        both = best["hands"][1] if "hands" in best else ""
        for key, d in wear["pieces"].items():
            if key not in worn or hero in d.get("baked", []):
                continue
            if is_sheet(d, hero):
                if row in d.get("hide", []):
                    continue
                t = textures[f"{key}-{hero}"]
                c = t.crop((col * cw, ri * ch, (col + 1) * cw, (ri + 1) * ch))
                if left:
                    c = c.transpose(Image.FLIP_LEFT_RIGHT)
                front.alpha_composite(c, (ox - (cw - fx) if left else ox - fx, oy - fy))
                continue
            w, h = d["cell"]
            n = d.get("nudge", {}).get(hero, {}).get(row, [0, 0])
            t = textures.get(f"{key}-{hero}", textures[key])
            if lost(best, d, layers_of(d, col), key):
                continue
            for i, layer in enumerate(layers_of(d, col)):
                if row in layer.get("hide", d.get("hide", [])):
                    continue
                slot = slot_of(d, layer, i)
                if slot and slot in best and best[slot][1:] != (key, i):
                    continue
                name = layer.get("anchor", d.get("anchor", d["zone"]))
                in_hand = isinstance(name, str) and name.endswith("_hand")
                if in_hand and both and both != key:
                    continue
                if in_hand or layer.get("hands"):
                    held.add(d["zone"])
                target = back if row in layer.get("behind", d.get("behind", [])) else front
                px, py = _point(anchors, name, row, col, (fx, fy), steady)
                x = px - fx + n[0] - d["origin"][0]
                y = py - fy + n[1] - d["origin"][1]
                c = t.crop((ri * w, layer.get("row", 0) * h, (ri + 1) * w, (layer.get("row", 0) + 1) * h))
                if steady:
                    x = fx - 1 - px - n[0] - d["origin"][0]
                elif left:
                    c = c.transpose(Image.FLIP_LEFT_RIGHT)
                    x = -x - w
                target.alpha_composite(c, (ox + x, oy + y))
    # (the figure's sheet without what a full hand held)
    for zone, rel in wear.get("without", {}).get(hero, {}).items():
        if zone in held:
            sheet = textures[pathlib.Path(rel).stem]
    cell = sheet.crop((col * cw, ri * ch, (col + 1) * cw, (ri + 1) * ch))
    if left:
        cell = cell.transpose(Image.FLIP_LEFT_RIGHT)
        body.alpha_composite(cell, (ox - (cw - fx), oy - fy))
    else:
        body.alpha_composite(cell, (ox - fx, oy - fy))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(back)
    out.alpha_composite(body)
    out.alpha_composite(front)
    return out


def sheets(folder: str, worn: list, heroes: list, scale: int = 3) -> None:
    out = pathlib.Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    wear = json.loads((lib.STYLE / "wear.json").read_text())
    figs = json.loads((lib.STYLE / "figures.json").read_text())["figures"]
    worn = worn or list(wear["pieces"])
    textures = {p.stem: Image.open(p).convert("RGBA") for p in (lib.STYLE / "wear" / "pieces").glob("*.png")}
    for hero in heroes:
        fig = figs[hero]
        sheet = Image.open(lib.STYLE / fig["sheet"]).convert("RGBA")
        pad = 16
        W, H = fig["cell"][0] + 2 * pad, fig["cell"][1] + 2 * pad
        for part, cols in (("walk", list(range(8))), ("rest", list(range(8, 16)))):
            img = Image.new("RGBA", (W * len(cols), H * 4), (52, 62, 74, 255))
            for i, col in enumerate(cols):
                for j, (row, left) in enumerate((("s", False), ("s", True), ("d", False), ("u", False))):
                    img.alpha_composite(compose(fig, sheet, hero, wear, textures, worn, row, col, left, pad), (i * W, j * H))
            name = f"{hero}-{part}-{'+'.join(worn) if len(worn) <= 4 else 'all'}.png"
            img.resize((img.width * scale, img.height * scale), Image.NEAREST).save(out / name)
            print(out / name)


def strip(folder: str, name: str, worn: list, shots: list, scale: int = 5, pad: int = 12) -> None:
    """One row of chosen frames, large: shots = [(hero, row, col, left)]."""
    out = pathlib.Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    wear = json.loads((lib.STYLE / "wear.json").read_text())
    figs = json.loads((lib.STYLE / "figures.json").read_text())["figures"]
    textures = {p.stem: Image.open(p).convert("RGBA") for p in (lib.STYLE / "wear" / "pieces").glob("*.png")}
    cells = []
    for hero, row, col, left in shots:
        fig = figs[hero]
        sheet = Image.open(lib.STYLE / fig["sheet"]).convert("RGBA")
        cells.append(compose(fig, sheet, hero, wear, textures, worn, row, col, left, pad))
    W = sum(c.width for c in cells)
    H = max(c.height for c in cells)
    img = Image.new("RGBA", (W, H), (52, 62, 74, 255))
    x = 0
    for c in cells:
        img.alpha_composite(c, (x, 0))
        x += c.width
    img.resize((W * scale, H * scale), Image.NEAREST).save(out / (name + ".png"))
    print(out / (name + ".png"))
