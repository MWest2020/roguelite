#!/usr/bin/env python3
"""Drawing tools for style A's worn items (art/stylea/wear/build.py; docs/reference/style-a.md
§3, §4): a piece is drawn by hand as a small grid of letters, one letter a palette colour, lit
from the top left in three flat steps; the build adds the one-pixel ink outline.

A grid:
    . or space   nothing (the build puts the ink outline here where it touches the piece)
    _            nothing, and no outline either (where a piece joins the body: a tie's knot)
    #            ink
    a letter     a colour of LEGEND
    <  at the end of a row: this row lies on the anchor
    a row with only ^: the column that lies on the anchor
Without marks the anchor is the middle of the bottom row.
"""
import json
import pathlib

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
STYLE = REPO / "themes" / "b_helpdesk" / "stylea"
# (the first 103: the two pink floor tones appended for issue #170 are the room light's, never a thing's)
PAL = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((HERE.parent / "palette.json").read_text())["colors"][:103]]
INK = (0x14, 0x12, 0x1C)

LEGEND = {
    "#": "#14121C",
    # white and paper
    "W": "#FFFFFF", "w": "#DCE6EC", "P": "#F4F1E8",
    # steel and slate, light to dark
    "S": "#C4C8CC", "s": "#99AFBA", "t": "#6A7182", "T": "#56607A", "5": "#3A3F4E", "d": "#2B3140", "D": "#1E2230",
    # beige (the old keyboard, cardboard, paper bags)
    "B": "#E0CBA3", "b": "#C8B48E", "e": "#937A5D", "E": "#6F4B32",
    # red
    "R": "#FF8A7A", "r": "#E5484D", "q": "#9E2A36", "Q": "#5A1A26",
    # orange
    "O": "#FFC56B", "o": "#FF9F1C", "n": "#D9621A", "N": "#8A3A0C",
    # yellow and gold
    "Y": "#FFF2A8", "y": "#FFD84A", "g": "#D9A51E", "G": "#8A6A10",
    # green
    "L": "#D6F5A0", "l": "#9BE564", "m": "#3C9A48", "M": "#22603A", "j": "#16382B",
    # blue
    "A": "#A8D8FF", "a": "#4DA3FF", "u": "#2458A6", "U": "#18305C",
    # cyan
    "C": "#A8F0FF", "c": "#2DE2C4", "k": "#12A5B0", "K": "#0C5F6B",
    # pink
    "I": "#FFD0E4", "i": "#FF8CC0", "p": "#FF2E88", "h": "#C22670", "H": "#7A1848",
    # violet
    "V": "#D9B0FF", "v": "#B14DFF", "x": "#6B3FD8", "X": "#3F2578", "z": "#24163F",
    # brown, light to dark
    "F": "#AE7450", "f": "#86523A", "6": "#7A4E2D", "7": "#5C3626", "8": "#3A2218",
    # skin
    "1": "#FFE4C8", "2": "#F6C8A0", "3": "#E0A07A", "4": "#B8765A",
    # mauve (what grows on a mutated colleague)
    "$": "#75617F", "%": "#483B58",
    # olive
    "0": "#A8B34A", "9": "#4A5220",
}
RGB = {}
for _k, _v in LEGEND.items():
    _c = tuple(int(_v[i:i + 2], 16) for i in (1, 3, 5))
    assert _c in PAL, (_k, _v)
    RGB[_k] = _c


def col(hexcode: str) -> tuple:
    c = tuple(int(hexcode[i:i + 2], 16) for i in (1, 3, 5))
    assert c in PAL, hexcode
    return c


class Cell:
    """One drawing: RGBA pixels, where no outline may come, and the anchor point in it."""

    def __init__(self, a: np.ndarray, anchor: tuple, bare: np.ndarray = None, outline: bool = True):
        self.a = a
        self.anchor = anchor
        self.bare = bare if bare is not None else np.zeros(a.shape[:2], bool)
        self.outline = outline

    def mirrored(self) -> "Cell":
        w = self.a.shape[1]
        return Cell(self.a[:, ::-1].copy(), (w - 1 - self.anchor[0], self.anchor[1]), self.bare[:, ::-1].copy(), self.outline)

    def finished(self) -> "Cell":
        """With the ink outline: one pixel round what is solid (not where the grid says `_`)."""
        a = np.pad(self.a, ((1, 1), (1, 1), (0, 0)))
        bare = np.pad(self.bare, 1)
        if self.outline:
            solid = a[..., 3] > 0
            rim = ndi.binary_dilation(solid, structure=ndi.generate_binary_structure(2, 1)) & ~solid & ~bare
            a[rim] = (*INK, 255)
        return Cell(a, (self.anchor[0] + 1, self.anchor[1] + 1), bare, False)


def G(text: str, outline: bool = True, legend: dict = None) -> Cell:
    """A cell from a grid of letters."""
    lines = [l for l in text.split("\n") if l.strip() != ""]
    ax = None
    if lines and set(lines[-1].strip()) == {"^"}:
        ax = lines[-1].index("^")
        lines = lines[:-1]
    # (the grid's common indent goes)
    ind = min(len(l) - len(l.lstrip(" ")) for l in lines)
    lines = [l[ind:] for l in lines]
    if ax is not None:
        ax -= ind
    ay = None
    for i, l in enumerate(lines):
        if l.rstrip().endswith("<"):
            ay = i
            lines[i] = l.rstrip()[:-1]
    w = max(len(l) for l in lines)
    h = len(lines)
    a = np.zeros((h, w, 4), np.uint8)
    bare = np.zeros((h, w), bool)
    rgb = dict(RGB)
    for k, v in (legend or {}).items():
        rgb[k] = col(v)
    for y, l in enumerate(lines):
        for x, ch in enumerate(l):
            if ch in ". ":
                continue
            if ch == "_":
                bare[y, x] = True
                continue
            a[y, x] = (*rgb[ch], 255)
    c = Cell(a, (w // 2 if ax is None else ax, h - 1 if ay is None else ay), bare, outline)
    c.src = (lines, legend)
    return c


def regrip(c: "Cell", fill: str, gx: int, gy: int) -> "Cell":
    """A held drawing with its grip elsewhere: the two rows of fingers (`33` over `34`, at the
    anchor's row) are painted over with `fill` (one letter, or four: the upper two, the lower
    two) and drawn again with their left pixel on (gx, gy); the anchor goes with them. For the
    front and back views, where the fist is seen from before and the thing held lies ON it,
    not beside it."""
    lines, legend = c.src
    rows = [list(l.ljust(max(len(x) for x in lines), ".")) for l in lines]
    x = y = -1
    for i in range(len(rows) - 1):
        k = "".join(rows[i]).find("33")
        if k >= 0 and "".join(rows[i + 1])[k:k + 2] == "34":
            x, y = k, i
            break
    assert x >= 0, "no fingers in the drawing"
    f = fill * 4 if len(fill) == 1 else fill
    rows[y][x:x + 2] = f[0:2]
    rows[y + 1][x:x + 2] = f[2:4]
    rows[gy][gx:gx + 2] = "33"
    rows[gy + 1][gx:gx + 2] = "34"
    text = "\n".join("".join(r) + ("<" if i == gy else "") for i, r in enumerate(rows))
    text += "\n" + " " * gx + "^"
    out = G(text, c.outline, legend)
    return out


def canvas(w: int, h: int) -> np.ndarray:
    return np.zeros((h, w, 4), np.uint8)


def poly(w: int, h: int, pts: list) -> np.ndarray:
    img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(img).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    return np.asarray(img) > 0


def lit(a: np.ndarray, mask: np.ndarray, ramp: str) -> None:
    """A flat shape in three steps, lit from the top left: `ramp` is three letters (light, base,
    shade); the edge towards the light gets the first, the edge away from it the last."""
    light, base, shade = (RGB[c] for c in ramp)
    top = np.zeros_like(mask)
    top[1:] = mask[:-1]
    left = np.zeros_like(mask)
    left[:, 1:] = mask[:, :-1]
    bot = np.zeros_like(mask)
    bot[:-1] = mask[1:]
    right = np.zeros_like(mask)
    right[:, :-1] = mask[:, 1:]
    a[mask] = (*base, 255)
    a[mask & (~bot | ~right)] = (*shade, 255)
    a[mask & (~top | ~left) & (bot | left) & (right | top)] = (*light, 255)


def put(a: np.ndarray, mask: np.ndarray, letter: str) -> None:
    a[mask] = (*RGB[letter], 255)


def px(a: np.ndarray, x: int, y: int, letter: str) -> None:
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*RGB[letter], 255)


def line(a: np.ndarray, p0: tuple, p1: tuple, letter: str) -> None:
    """A one-pixel line (Bresenham: whole pixels, no blur)."""
    img = Image.new("L", (a.shape[1], a.shape[0]), 0)
    ImageDraw.Draw(img).line([p0, p1], fill=255, width=1)
    a[np.asarray(img) > 0] = (*RGB[letter], 255)


def turned(c: "Cell", degrees: float) -> "Cell":
    """A drawing turned about its anchor, read pixel by pixel from the upright one (no blending:
    every pixel keeps one of the drawing's own colours). For long flat things carried askew."""
    import math
    h, w = c.a.shape[:2]
    r = int(math.ceil(math.hypot(w, h))) + 2
    out = np.zeros((2 * r + 1, 2 * r + 1, 4), np.uint8)
    co, si = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    for y in range(2 * r + 1):
        for x in range(2 * r + 1):
            dx, dy = x - r, y - r
            sx = co * dx + si * dy + c.anchor[0]
            sy = -si * dx + co * dy + c.anchor[1]
            ix, iy = int(round(sx)), int(round(sy))
            if 0 <= ix < w and 0 <= iy < h:
                out[y, x] = c.a[iy, ix]
    ys, xs = np.where(out[..., 3] > 0)
    x0, y0 = xs.min(), ys.min()
    return Cell(out[y0:ys.max() + 1, x0:xs.max() + 1].copy(), (r - x0, r - y0), None, c.outline)


def moved(c: "Cell", dx: int, dy: int) -> "Cell":
    """The same drawing with its anchor elsewhere: the drawing lands (dx, dy) further."""
    return Cell(c.a, (c.anchor[0] - dx, c.anchor[1] - dy), c.bare, c.outline)


def quarter(c: "Cell", turns: int = 1) -> "Cell":
    """A drawing turned by quarter turns (counter-clockwise), pixel for pixel."""
    a = c.a
    x, y = c.anchor
    for _ in range(turns % 4):
        h, w = a.shape[:2]
        a = np.rot90(a)
        x, y = y, w - 1 - x
    return Cell(a.copy(), (x, y), None, c.outline)


def over(base: "Cell", top: "Cell") -> "Cell":
    """Two drawings as one: `top` laid over `base`, anchor on anchor."""
    left = max(base.anchor[0], top.anchor[0])
    up = max(base.anchor[1], top.anchor[1])
    w = left + max(base.a.shape[1] - base.anchor[0], top.a.shape[1] - top.anchor[0])
    h = up + max(base.a.shape[0] - base.anchor[1], top.a.shape[0] - top.anchor[1])
    a = np.zeros((h, w, 4), np.uint8)
    bare = np.zeros((h, w), bool)
    for c in (base, top):
        x0, y0 = left - c.anchor[0], up - c.anchor[1]
        m = c.a[..., 3] > 0
        a[y0:y0 + c.a.shape[0], x0:x0 + c.a.shape[1]][m] = c.a[m]
        bare[y0:y0 + c.a.shape[0], x0:x0 + c.a.shape[1]] |= c.bare
    return Cell(a, (left, up), bare, base.outline)


def lean(c: "Cell", every: int, to: int = 1) -> "Cell":
    """A tall drawing leaning: one pixel further (`to`: +1 right, -1 left) for every `every`
    rows above its lowest row. The ends stay flat, every row keeps its own pixels."""
    h, w = c.a.shape[:2]
    steps = (h - 1) // every
    a = np.zeros((h, w + steps, 4), np.uint8)
    ax = c.anchor[0]
    for y in range(h):
        k = (h - 1 - y) // every
        x0 = k if to > 0 else steps - k
        a[y, x0:x0 + w] = c.a[y]
        if y == c.anchor[1]:
            ax = c.anchor[0] + x0
    return Cell(a, (ax, c.anchor[1]), None, c.outline)


def stroke(w: int, h: int, pts: list, letters: str, anchor: tuple, outline: bool = True) -> "Cell":
    """A band along a line of points, one pixel per letter wide (a strap: "67")."""
    a = canvas(w, h)
    for i, letter in enumerate(letters):
        img = Image.new("L", (w, h), 0)
        ImageDraw.Draw(img).line([(x, y + i) for x, y in pts], fill=255, width=1)
        a[np.asarray(img) > 0] = (*RGB[letter], 255)
    return Cell(a, anchor, None, outline)
