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


def _point(anchors, name, row, col, foot=(0, 0)):
    if name == "foot":
        return tuple(foot)
    if isinstance(name, list):
        pts = [_point(anchors, n, row, col, foot) for n in name]
        return (int(np.floor(sum(p[0] for p in pts) / len(pts))), int(np.floor(sum(p[1] for p in pts) / len(pts))))
    x, y = anchors[name][row][col]
    if name.endswith("_hand") and y - anchors["torso"][row][col][1] > 14:
        y = anchors["torso"][row][col][1] + 8      # (wear.gd HAND_LOW, HAND_REST)
    return (x, y)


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
    if col not in wear.get("bare_columns", []):
        for key, d in wear["pieces"].items():
            if key not in worn or hero in d.get("baked", []):
                continue
            over = d.get("at", {}).get(str(col), {})
            if row in over.get("hide", d.get("hide", [])):
                continue
            layer = back if row in over.get("behind", d.get("behind", [])) else front
            if d.get("sheet"):
                t = textures[f"{key}-{hero}"]
                c = t.crop((col * cw, ri * ch, (col + 1) * cw, (ri + 1) * ch))
                if left:
                    c = c.transpose(Image.FLIP_LEFT_RIGHT)
                layer.alpha_composite(c, (ox - (cw - fx) if left else ox - fx, oy - fy))
                continue
            px, py = _point(fig["anchors"], over.get("anchor", d.get("anchor", d["zone"])), row, col, (fx, fy))
            w, h = d["cell"]
            n = d.get("nudge", {}).get(hero, {}).get(row, [0, 0])
            x = px - fx + n[0] - d["origin"][0]
            y = py - fy + n[1] - d["origin"][1]
            t = textures.get(f"{key}-{hero}", textures[key])
            c = t.crop((ri * w, over.get("row", 0) * h, (ri + 1) * w, (over.get("row", 0) + 1) * h))
            if left:
                c = c.transpose(Image.FLIP_LEFT_RIGHT)
                x = -x - w
            layer.alpha_composite(c, (ox + x, oy + y))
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
