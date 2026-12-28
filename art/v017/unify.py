#!/usr/bin/env python3
"""v0.17 enemy unify pass (docs/plans/enemy-art-audit.md): what a mechanical pass can do for the
older walk strips: one shadow convention and dark clothes that stand off the floor. It does not
make them match the v0.17 sheets; that takes a redraw.

Reads every strip from git commit REV (`git show REV:<path>`: the strips as art/v017/style_pass.py
left them) and writes the processed file in place, so a second run gives the same bytes. No random
draws. Run it after style_pass.py if that one is ever run again.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/unify.py [check dir]

Which strips: every type of enemies.json WITHOUT an animated v0.17 sheet (`anim.sheet`): its
`sprite`, its corruption `variants`, its pose frames (<base>-<pose>.png) and its `phase_sprite`.
Cell sizes and frame counts stay and no opaque pixel moves, so the figure, the anchors and
everything laid over a strip line up as before. The only alpha that changes is the baked shadow's.

Per frame:
  1. the baked contact shadow goes. The strips carry one (art/chibi-v12 and art/detail-v14
     `shadow_pad`): the pixels that are neither clear nor opaque, navy (21, 24, 34) at alpha 175
     in the bottom rows (ink at alpha 110 under De Zwam). The script refuses a strip with any
     other partly transparent pixel. They become fully transparent, because the game now draws
     the contact shadow itself, the same ellipse as under a sheet (game/main.gd `_strip_shadow`),
     and two shadows would lie on top of each other;
  2. where a cleared shadow pixel touches the figure (under a shoe, where the shadow stood in for
     the line) it becomes opaque ink #14121c, so the outline stays closed. These two are the only
     alpha changes: shadow pixels go to 0 or to 255, nothing else moves;
  3. the dark NEUTRAL ramp (slate hair, suits, trousers: luma 0.11-0.50 and saturation under 0.30,
     fading out to nothing at 0.45) is lifted off the floor's tone, so a dark suit is a suit and
     not a hole in the room; hue kept. Saturated darks (navy, brown, red, purple) stay: their hue
     already parts them from the floor;
  4. the possessed teal (the glow rule of game/main.gd `_glow_texture`) is never touched: a pixel
     is teal after the pass exactly when it was before.
The outer line itself needed nothing: on the opaque pixels it was ink already.

Provenance: art/v017/README.md, section "Enemy unify pass".
"""
from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TH = "themes/b_helpdesk/"
REV = "89291a4"                  # the strips after the v0.17 style pass
INK = (0x14, 0x12, 0x1C)
INK_L = 0.11                     # luma at or under this is line, not material
LIFT = 0.085                     # the most the dark ramp rises (at luma LIFT_AT)
LIFT_AT = 0.19
LIFT_END = 0.50


def git_png(rel: str) -> Image.Image:
    data = subprocess.run(["git", "-C", str(ROOT), "show", f"{REV}:{rel}"], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert("RGBA")


def luma(rgb: np.ndarray) -> np.ndarray:
    return (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]) / 255.0


def is_glow(a: np.ndarray) -> np.ndarray:
    r, g, b = (a[..., i].astype(float) / 255.0 for i in range(3))
    return (a[..., 3] > 0) & (g > 0.59) & (b > 0.51) & (r < 0.59) & (g - r > 0.23)


def nb4(m: np.ndarray) -> list:
    p = np.pad(m, 1)
    return [p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]


def lift(l: np.ndarray) -> np.ndarray:
    """The dark ramp's new luma: a tent that peaks at LIFT_AT and is back to nothing at INK_L and LIFT_END."""
    up = np.clip((l - INK_L) / (LIFT_AT - INK_L), 0, 1)
    down = np.clip((LIFT_END - l) / (LIFT_END - LIFT_AT), 0, 1)
    return l + LIFT * np.minimum(up, down)


SHADOWS = {((21, 24, 34), 175), ((0x14, 0x12, 0x1C), 110)}       # the baked contact shadows (colour, alpha)
SAT_FULL = 0.30                  # the lift is whole under this saturation ((max - min) / max) ...
SAT_NONE = 0.45                  # ... and nothing above this one


def frame(a: np.ndarray) -> np.ndarray:
    out = a.copy()
    al = a[..., 3]
    solid = al == 255
    shadow = (al > 0) & ~solid
    if not solid.any():
        return out
    # 1. the baked shadow, and only that
    kinds = {(tuple(int(v) for v in px[:3]), int(px[3])) for px in a[shadow]}
    assert kinds <= SHADOWS, f"a partly transparent pixel that is not the baked shadow: {kinds - SHADOWS}"
    out[shadow] = 0
    glow = is_glow(a) & solid
    rgb = a[..., :3].astype(float)
    l = luma(rgb)
    line = solid & (l <= INK_L) & ~glow
    mat = solid & ~line & ~glow
    # 2. the line under the feet, where the shadow stood in for it
    n4 = nb4(mat)
    close = shadow & (n4[0] | n4[1] | n4[2] | n4[3])
    out[close, :3] = INK
    out[close, 3] = 255
    # 3. the dark neutral ramp, lifted (material only; lines inside the figure stay as they are)
    mx = rgb.max(-1)
    sat = (mx - rgb.min(-1)) / np.maximum(mx, 1.0)
    wgt = np.clip((SAT_NONE - sat) / (SAT_NONE - SAT_FULL), 0, 1)
    nl = l + (lift(l) - l) * wgt
    k = np.where(l > 0, nl / np.maximum(l, 1e-6), 1.0)
    lifted = np.clip(np.rint(rgb * k[..., None]), 0, 255).astype(np.uint8)
    out[mat, :3] = lifted[mat]
    # 4. the glow rule holds: a pixel the lift would carry into the rule keeps its old colour
    stray = is_glow(out) & ~glow & solid
    out[stray] = a[stray]
    assert (is_glow(out) == glow).all()
    assert (out[..., 3][solid] == 255).all() and set(np.unique(out[..., 3])) <= {0, 255}
    return out


def strip(im: Image.Image, n: int) -> Image.Image:
    a = np.asarray(im).copy()
    cw = a.shape[1] // n
    for i in range(n):
        a[:, i * cw:(i + 1) * cw] = frame(a[:, i * cw:(i + 1) * cw])
    return Image.fromarray(a)


def targets() -> list:
    """(path under the theme, frames, enemy id) of every strip the pass owns."""
    out = []
    files = set(subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", REV, TH + "characters/"],
                               capture_output=True, text=True, check=True).stdout.split())
    for e in json.loads((ROOT / TH / "enemies.json").read_text())["enemies"]:
        if isinstance(e.get("anim"), dict) and e["anim"].get("sheet"):
            continue
        n = int(e.get("frames", 4))
        rels = [e["sprite"]] + [v for _, v in sorted((e.get("variants") or {}).items())]
        ph = (e.get("phase_sprite") or {}).get("sprite")
        if ph:
            rels.append(ph)
        for rel in rels:
            out.append((rel, n, e["id"]))
        base = e["sprite"][:-4] + "-"
        for f in sorted(files):
            rel = f[len(TH):]
            if rel.endswith(".png") and rel.startswith(base) and rel not in rels and not rel[len(base):-4].lstrip("c").isdigit():
                out.append((rel, 1, e["id"]))                   # a pose frame (<base>-<pose>.png)
    return out


def main() -> None:
    done = []
    for rel, n, eid in targets():
        src = git_png(TH + rel)
        res = strip(src, n)
        res.save(ROOT / TH / rel, optimize=True)
        done.append((rel, n, eid, src, res))
    print(f"unify: {len(done)} strips of {len({d[2] for d in done})} types written from {REV}")
    if len(sys.argv) > 1:
        check(done, Path(sys.argv[1]))


def check(done: list, outdir: Path) -> None:
    """Before / after sheets: frame 0 of every base strip at 4x (before above after) and at 1x."""
    outdir.mkdir(parents=True, exist_ok=True)
    floor = (27, 31, 46)
    base = [d for d in done if d[0].count("-c") == 0 or not d[0][:-4].rsplit("-c", 1)[-1].isdigit()]
    base = [d for d in base if d[1] > 1]
    per = 10
    for part in range(0, len(base), per):
        rows = base[part:part + per]
        w = sum(d[3].width // d[1] + 6 for d in rows) + 6
        h = max(d[3].height for d in rows) + 8
        sheet = Image.new("RGB", (w, h * 2), floor)
        x = 6
        for rel, n, eid, src, res in rows:
            cw = src.width // n
            for j, im in enumerate((src, res)):
                f = im.crop((0, 0, cw, im.height))
                sheet.paste(f, (x, j * h + h - 4 - im.height), f)
            x += cw + 6
        big = sheet.resize((w * 4, h * 8), Image.NEAREST)
        both = Image.new("RGB", (big.width, big.height + h * 2 + 8), (0x14, 0x12, 0x1C))
        both.paste(big, (0, 0))
        both.paste(sheet, (0, big.height + 8))
        both.save(outdir / f"unify-before-after-{part // per + 1}.png")


if __name__ == "__main__":
    main()
