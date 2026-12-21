#!/usr/bin/env python3
"""v0.15q chibi characters: the four playable characters with bigger heads and smaller bodies, in the
item icons' clarity rules (docs/reference/item-icons.md): flat areas, light from the top left, a 1 px
ink outline per part (8-neighbour), few colours, big simple eyes.

Writes per character (themes/b_helpdesk/characters/):
  <strip>.png        the walk, 4 frames of 40x61 (bottom-centred on the feet like before)
  <strip>-idle.png   standing still, 8 frames: 0-3 breathing (rest, in, in, rest), 4-7 the same
                     with the eyes shut (game/main.gd blinks with them)
and the before/after sheet docs/images/v0.15q/characters-before-after.png.

    uv run --quiet --with numpy --with pillow python art/chibi-v15q/build.py [--sheet-only]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CHAR = REPO / "themes" / "b_helpdesk" / "characters"
DOCS = REPO / "docs" / "images" / "v0.15q"
sys.path.insert(0, str(HERE))
import figures as F  # noqa: E402

FW, FH = 40, 61
FEET = 57          # the outline's bottom row (the shoes' last row is FEET - 1)
SHADOW = (10, 12, 20, 175)
INK = (*F.INK, 255)
WHITE = (255, 255, 255, 255)


def parse(art: str) -> list[str]:
    rows = [r for r in art.strip("\n").split("\n")]
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".") for r in rows]


def parse_rows(art):
    return parse(art)


## Ramp overrides for one render (the Super Senior forms recolour a part: Mike's headset, Hank's
## beard and lenses, Vera's lenses), {letter: (dark, base, light)}.
OVERRIDE: dict = {}


def ramps(k: str):
    return OVERRIDE.get(k) or F.RAMPS[k]


def ramp_key(ch: str):
    k = ch.lower()
    return k if k in F.RAMPS and F.RAMPS[k] else None


def render(rows: list[str], subst: dict | None = None) -> np.ndarray:
    """A part's map to RGBA with form light (top-left) and, round its silhouette, a 1 px ink outline.
    The array has a 1 px margin on every side for the outline."""
    subst = subst or {}
    rows = ["".join(subst.get(c, c) for c in r) for r in rows]
    h, w = len(rows), len(rows[0])

    def at(x, y):
        return rows[y][x] if 0 <= x < w and 0 <= y < h else "."

    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            ch = rows[y][x]
            if ch == ".":
                continue
            if ch == "k":
                out[y + 1, x + 1] = INK
                continue
            if ch in "wW":
                out[y + 1, x + 1] = WHITE
                continue
            r = ramp_key(ch)
            assert r, f"unknown colour {ch!r}"
            dark, base, light = ramps(r)
            if ch.isupper():
                out[y + 1, x + 1] = (*dark, 255)
                continue

            def same(dx, dy):
                return ramp_key(at(x + dx, y + dy)) == r
            tone = base
            if (not same(0, 1) and same(0, -1)) or (not same(1, 0) and same(-1, 0)):
                tone = dark
            elif not same(0, -1) and same(0, 1):
                tone = light
            out[y + 1, x + 1] = (*tone, 255)
    m = out[..., 3] > 0
    ring = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(m, dy, 0), dx, 1)
    ring &= ~m
    out[ring] = INK
    return out


def paste(dst: np.ndarray, src: np.ndarray, x: int, y: int) -> None:
    """src (with its 1 px outline margin) so that its map's (0, 0) lands on (x, y)."""
    h, w = src.shape[:2]
    for yy in range(h):
        for xx in range(w):
            if src[yy, xx, 3]:
                X, Y = x - 1 + xx, y - 1 + yy
                if 0 <= X < dst.shape[1] and 0 <= Y < dst.shape[0]:
                    dst[Y, X] = src[yy, xx]


def stamp(rows: list[str], pat: list[str], x0: int, y0: int) -> list[str]:
    out = [list(r) for r in rows]
    for dy, line in enumerate(pat):
        for dx, ch in enumerate(line):
            if ch != ".":
                out[y0 + dy][x0 + dx] = ch
    return ["".join(r) for r in out]


def face(head: list[str], eyes_shut: bool, glasses: bool, brow: str = "") -> list[str]:
    """The eyes, brows (and Hank's glasses) stamped on the head map."""
    y = F.EYE_ROW
    for x in F.EYE_COLS:
        if brow:
            head = stamp(head, [brow * 3], x, F.BROW_ROW)
        if glasses:
            frame = ["kkkkkk", "kiiiik", "kiiiik", "kiiiik", "kkkkkk"]
            head = stamp(head, frame, x - 1, y - 1)
            if eyes_shut:
                head = stamp(head, ["....", ".kk.", "...."], x, y)
            else:
                head = stamp(head, ["kk", "kk"], x + 1, y + 1)
                head = stamp(head, ["w"], x, y)
        else:
            head = stamp(head, [r.replace(".", "s") for r in (F.EYE_SHUT if eyes_shut else F.EYE)], x, y)
    if glasses:
        head = stamp(head, ["kk"], F.EYE_COLS[0] + 5, y)
    return head


def shadow(dst: np.ndarray) -> None:
    for y, half in ((FEET, 12), (FEET + 1, 11), (FEET + 2, 8)):
        for x in range(20 - half, 20 + half):
            if dst[y, x, 3] == 0:
                dst[y, x] = SHADOW


def arm(spec: str) -> list[str]:
    return spec.split(" ")


def figure(cid: str, legs: list[str], up: int = 0, eyes_shut: bool = False, swing: int = 0,
           head_edit=None, glasses=None, shadow_on: bool = True) -> np.ndarray:
    """One frame: legs, torso, arms, head, back to front, each with its own outline. `up` lifts the
    body and head (the passing frames of the walk, the in-breath), `swing` moves the arms a row
    (+1: the left arm down, the right up)."""
    strip, head, body, arm_spec, trousers, shoes, own_glasses = F.CHARACTERS[cid]
    glasses = own_glasses if glasses is None else glasses
    f = np.zeros((FH, FW, 4), np.uint8)
    if shadow_on:
        shadow(f)
    lrows = list(legs)
    if up:
        lrows = [lrows[0]] * up + lrows
    lh = len(lrows)
    paste(f, render(lrows, {"T": trousers, "X": shoes}), 13, FEET - lh)
    brows = parse(body)
    bt = FEET - lh - len(brows)
    paste(f, render(brows), 12, bt)
    a = render(arm(arm_spec))
    paste(f, a, 9, bt + 1 + max(swing, 0))
    paste(f, a, 28, bt + 1 + max(-swing, 0))
    if cid == "hotdesker":
        paste(f, render(parse(F.CUP)), 29, bt + 3 + max(-swing, 0))
    hrows = parse(head)
    if head_edit:
        hrows = head_edit(hrows)
    hrows = face(hrows, eyes_shut, glasses, F.BROWS[cid])
    # The chin covers the collar row.
    paste(f, render(hrows), 7, bt + 1 - len(hrows))
    return f


def build() -> dict:
    sheets = {}
    for cid, (strip, *_rest) in F.CHARACTERS.items():
        walk = [figure(cid, F.LEGS[k], up=1 if k in (1, 3) else 0, swing=[1, 0, -1, 0][k]) for k in range(4)]
        breath = [0, 1, 1, 0]
        idle = [figure(cid, F.STAND, up=u) for u in breath] + [figure(cid, F.STAND, up=u, eyes_shut=True) for u in breath]
        Image.fromarray(np.concatenate(walk, 1), "RGBA").save(CHAR / f"{strip}.png", optimize=True)
        Image.fromarray(np.concatenate(idle, 1), "RGBA").save(CHAR / f"{strip}-idle.png", optimize=True)
        sheets[cid] = (walk, idle)
        print("wrote", strip, "walk 4 + idle 8")
    return sheets


def sheet(sheets: dict, before: dict, path: Path) -> None:
    S = 6
    pad = 8
    cols = []
    for cid, (walk, idle) in sheets.items():
        b = before[cid]
        cols.append((b, walk[0], idle[4]))
    cw = FW + pad
    W = len(cols) * (cw * 3 + pad) * S
    H = (FH + 14) * S
    im = Image.new("RGBA", (W, H), (44, 50, 66, 255))
    d = ImageDraw.Draw(im)
    x = pad * S
    for (b, a, blink) in cols:
        for k, fr in enumerate((b, a, blink)):
            img = Image.fromarray(fr, "RGBA")
            img = img.resize((img.width * S, img.height * S), Image.NEAREST)
            im.alpha_composite(img, (x + k * cw * S + (FW - fr.shape[1]) * S // 2, 6 * S + (FH - fr.shape[0]) * S))
        x += (cw * 3 + pad) * S
    DOCS.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)
    print("wrote", path)


def load_before() -> dict:
    """The walk strips as they were before this pass (v0.15o, commit d3e4e8c), from git."""
    import io
    import subprocess
    out = {}
    for cid, (strip, *_r) in F.CHARACTERS.items():
        raw = subprocess.run(["git", "-C", str(REPO), "show", f"d3e4e8c:themes/b_helpdesk/characters/{strip}.png"],
                             capture_output=True, check=True).stdout
        a = np.asarray(Image.open(io.BytesIO(raw)).convert("RGBA"))
        fw = a.shape[1] // 4
        out[cid] = a[:, :fw].copy()
    return out


if __name__ == "__main__":
    before = load_before()
    sheets = build()
    sheet(sheets, before, DOCS / "characters-before-after.png")
