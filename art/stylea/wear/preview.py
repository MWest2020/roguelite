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


def fixed_anchors(fig: dict) -> dict:
    """wear.gd `_anchors_of`: hands off the shoes, and the side walk's hands on a smooth swing."""
    import copy
    import math
    src = fig["anchors"]
    out = copy.deepcopy(src)
    still = {}
    for hand in ("left_hand", "right_hand"):
        for row in FACINGS:
            pts, chest = out[hand][row], src["torso"][row]
            for c in range(len(pts)):
                if pts[c][1] - chest[c][1] > 14:
                    pts[c] = [pts[c][0], chest[c][1] + 8]
        side, chest = out[hand]["s"], src["torso"]["s"]
        walk = fig.get("clips_s", fig["clips"]).get("walk", [])
        n = len(walk)
        if n < 4:
            continue
        rel = [(side[c][0] - chest[c][0], side[c][1] - chest[c][1]) for c in walk]
        fit = []
        for d in (0, 1):
            mean = sum(r[d] for r in rel) / n
            a = sum(r[d] * math.cos(math.tau * k / n) for k, r in enumerate(rel)) * 2 / n
            b = sum(r[d] * math.sin(math.tau * k / n) for k, r in enumerate(rel)) * 2 / n
            fit.append([mean + a * math.cos(math.tau * k / n) + b * math.sin(math.tau * k / n) for k in range(n)])
        miss = sum((r[0] - fit[0][k]) ** 2 + (r[1] - fit[1][k]) ** 2 for k, r in enumerate(rel)) / n
        if miss > 2.5 ** 2:              # (wear.gd SWING_MISS: held at the mean)
            fit = [[sum(r[d] for r in rel) / n] * n for d in (0, 1)]
            still[hand] = fit[0][0]
        for k, c in enumerate(walk):
            side[c] = [_round(chest[c][0] + fit[0][k]), _round(chest[c][1] + fit[1][k])]
    if len(still) == 2 and abs(still["left_hand"] - still["right_hand"]) < 6:     # (wear.gd HAND_APART)
        for c in fig.get("clips_s", fig["clips"]).get("walk", []):
            out["left_hand"]["s"][c][0] += 3
            out["right_hand"]["s"][c][0] -= 3
    return out


def compose(fig: dict, sheet: Image.Image, hero: str, wear: dict, textures: dict, worn: list, row: str, col: int, left: bool, pad: int = 16) -> Image.Image:
    cw, ch = fig["cell"]
    ri = FACINGS.index(row)
    fx, fy = fig["foot"]
    W, H = cw + 2 * pad, ch + 2 * pad
    back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cell = sheet.crop((col * cw, ri * ch, (col + 1) * cw, (ri + 1) * ch))
    ox, oy = pad + fx, pad + fy          # the foot point on the canvas
    if left:
        cell = cell.transpose(Image.FLIP_LEFT_RIGHT)
        body.alpha_composite(cell, (ox - (cw - fx), oy - fy))
    else:
        body.alpha_composite(cell, (ox - fx, oy - fy))
    anchors = fig.get("_fixed") or fig.setdefault("_fixed", fixed_anchors(fig))
    steady = left and row != "s"
    if col not in wear.get("bare_columns", []):
        for key, d in wear["pieces"].items():
            if key not in worn or hero in d.get("baked", []):
                continue
            over = d.get("at", {}).get(str(col), {})
            if d.get("sheet"):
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
            layers = [over] + ([] if "row" in over else d.get("also", []))
            for layer in layers:
                if row in layer.get("hide", d.get("hide", [])):
                    continue
                target = back if row in layer.get("behind", d.get("behind", [])) else front
                px, py = _point(anchors, layer.get("anchor", d.get("anchor", d["zone"])), row, col, (fx, fy), steady)
                x = px - fx + n[0] - d["origin"][0]
                y = py - fy + n[1] - d["origin"][1]
                c = t.crop((ri * w, layer.get("row", 0) * h, (ri + 1) * w, (layer.get("row", 0) + 1) * h))
                if steady:
                    x = fx - 1 - px - n[0] - d["origin"][0]
                elif left:
                    c = c.transpose(Image.FLIP_LEFT_RIGHT)
                    x = -x - w
                target.alpha_composite(c, (ox + x, oy + y))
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
