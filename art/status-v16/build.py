#!/usr/bin/env python3
"""v0.16 status icons: one 8x8 icon per status, the eight old ones and the nine new ones
(docs/plans/v0.16.md section 5.4).

They are drawn above a colleague's head and next to the hearts, so they must read at 1x: every
status has a shape of its own first and a colour second (AGENTS.md rule 8), a 1 px ink outline
(#14121C, 8-neighbour like the item icons), no letters and no digits (rule 9). The shape sits in the
6x6 inside the outline. The nine new shapes are the plan's (mocked up at 16x16 in
art/plans-v16/sheet.py); the old eight take the colour of theme.json `statusColors`.

Checks: the 8x8 grid, a closed ink outline, no two icons with the same silhouette, and no two that
are close in greyscale (the sheet's grey row shows it), never the enemy magenta or the player orange.

    uv run --quiet --with numpy --with pillow python art/status-v16/build.py

Writes themes/b_helpdesk/status/<id>.png and docs/images/v0.16/status-icons.png (8x, 1x and a
greyscale row; the labels are doc text). Our own drawings; no other game's icons.
"""
import colorsys
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "themes" / "b_helpdesk"
OUT = THEME / "status"
SHEET = REPO / "docs" / "images" / "v0.16" / "status-icons.png"
GRID = 8
INK = (20, 18, 28, 255)

# id: (the map, its colours). `.` is empty; the build adds the ink outline.
ICONS = {
    # ---- the old eight (colours: theme.json statusColors) -------------------------------------
    "slow": ("""
ssssss
wwwwdd
wwwwdd
SSSSSS""", {"s": "#8C93A3", "S": "#6A7184", "w": "#F4F1E8", "d": "#3B4558"}),           # Lag: a loading bar, stuck
    "freeze": ("""
iiiiii
iwiiiI
i.iI.I
i.iI.I
..iI.I
..I...""", {"i": "#A8F0FF", "I": "#6FC3DE", "w": "#FFFFFF"}),                            # ice: three icicles under an edge
    "burn": ("""
..ww..
..tt..
..tt..
.tttt.
.tTTt.
..tt..""", {"t": "#C8B48E", "T": "#9E8C6A", "w": "#F4F1E8"}),                                             # an overheated thermometer
    "wet": ("""
..cc..
.clcc.
.clcc.
clcccc
ccccCC
.cCCC.""", {"c": "#7A4E2D", "C": "#643E24", "l": "#B98A5E"}),                             # a drop of coffee
    "shock": ("""
...sss
..sss.
.sssss
...ss.
..ss..
..s...""", {"s": "#E8F5C8"}),                                                             # a bolt
    "charm": ("""
.hhh..
h..h..
h.hhhh
hhh..h
..h..h
..hhh.""", {"h": "#2DE2C4"}),                                                             # two chain links: social engineered
    "fear": ("""
f.ff.f
.ffff.
ffggff
ffggff
.ffff.
f.ff.f""", {"f": "#F4F1E8", "g": "#A8ACB8"}),                                             # a jagged burst: kernel panic
    "corrupt": ("""
.vvvvv
.vvvgv
vvvvv.
vvgvv.
.vvvvv
.vvvvv""", {"v": "#6B3FD8", "g": "#00E5FF"}),                                             # a square sheared out of place
    # ---- the nine new ones (docs/plans/v0.16.md 5.2, 5.4) -------------------------------------
    "monday": ("""
m....m
mm..mm
mmmmmm
.mmmm.
..mm..""", {"m": "#869CC6"}),                                                             # a downward chevron
    "weekend": ("""
l.ll.l
......
..yy..
.yyyy.
yyyyyy
yy..yy""", {"y": "#FACA48", "l": "#FFECA0"}),                                             # an upward chevron with rays
    "toxic": ("""
..tt..
..tt..
.tddt.
.tttt.
tdttdt
tttttt""", {"t": "#ACB640", "d": "#2E3214"}),                                             # a triangle with three dots
    "deadline": ("""
ffffff
.ssss.
..ss..
..ss..
.ssss.
ffffff""", {"f": "#966E46", "s": "#DEB678"}),                                             # an hourglass
    "meeting": ("""
.p..p.
hphhph
hhhhhh
bbbbbb
bbbbbb
bbbbbb""", {"p": "#787C88", "h": "#6280BA", "b": "#CED6E8"}),                             # a square with two pins: a calendar
    "cc": ("""
.cccc.
c....c
c.cc.c
c.cc.c
c....c
.cccc.""", {"c": "#60CCDE"}),                                                             # a ring with a dot
    "ooo": ("""
.oo...
ooo...
oo....
ooo..o
.ooooo
..ooo.""", {"o": "#E8E6AA"}),                                                             # a crescent
    "cake": ("""
..f...
..b...
.cccc.
rrrrrr
dddddd""", {"f": "#FFDC6E", "b": "#78AAE6", "c": "#FAEEE2", "r": "#D9828C", "d": "#A0704A"}),  # v0.16 release: a whole cake with one candle in the middle (the cut-cake side view read as a raised fist at 1x)
    "jam": ("""
ppppp.
.ppppp
ppggp.
.ppppp
ppppp.""", {"p": "#ECE8DC", "g": "#A09C92"}),                                             # a paper strip with zigzag ends
}
ORDER = ["slow", "freeze", "burn", "wet", "shock", "charm", "fear", "corrupt",
         "monday", "weekend", "toxic", "deadline", "meeting", "cc", "ooo", "cake", "jam"]


def rgb(hexa: str):
    return tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5))


def render(art: str, colours: dict) -> Image.Image:
    rows = art.strip("\n").split("\n")
    h, w = len(rows), max(len(r) for r in rows)
    assert w <= GRID - 2 and h <= GRID - 2, f"map {w}x{h} is over {GRID - 2}x{GRID - 2}"
    im = Image.new("RGBA", (GRID, GRID), (0, 0, 0, 0))
    ox, oy = (GRID - w) // 2, (GRID - h) // 2
    solid = set()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((ox + x, oy + y), rgb(colours[ch]) + (255,))
                solid.add((ox + x, oy + y))
    for y in range(GRID):
        for x in range(GRID):
            if (x, y) not in solid and any((x + dx, y + dy) in solid for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                im.putpixel((x, y), INK)
    return im


def grey(im: Image.Image) -> Image.Image:
    g = im.convert("LA").convert("RGBA")
    g.putalpha(im.getchannel("A"))
    return g


def shape(im: Image.Image) -> frozenset:
    """The lit pixels: what the eye takes as the shape (ink and near-ink marks are not part of it)."""
    def lit(p):
        return p[3] and 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] >= 64
    return frozenset((x, y) for y in range(GRID) for x in range(GRID) if lit(im.getpixel((x, y))))


def check(name: str, im: Image.Image) -> list[str]:
    errs = []
    if im.size != (GRID, GRID):
        errs.append(f"size {im.size}")
    for y in range(GRID):
        for x in range(GRID):
            p = im.getpixel((x, y))
            if p[3] == 0:
                continue
            edge = any(not (0 <= x + dx < GRID and 0 <= y + dy < GRID) or im.getpixel((x + dx, y + dy))[3] == 0
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge and p != INK:
                errs.append(f"open outline at {x},{y}")
            if p != INK:
                hue, sat, _val = colorsys.rgb_to_hsv(*(c / 255 for c in p[:3]))
                deg = hue * 360
                if sat > 0.45 and (deg >= 300 or deg < 20):
                    errs.append(f"enemy magenta range at {x},{y}")
                if p[:3] == (255, 159, 28):
                    errs.append(f"the player orange at {x},{y}")
    return errs


def sheet(entries, path: Path):
    """Per status: 8x on the floor, 1x on a light and a dark floor, and the 8x in greyscale."""
    font = ImageFont.truetype(str(THEME / "fonts" / "VT323-Regular.ttf"), 20)
    big, pad, cw = 8, 12, 96
    w = pad + len(entries) * cw
    rows = [("8x", 30), ("1x", 30 + 64 + 14), ("grey 8x", 30 + 64 + 14 + 28), ("grey 1x", 30 + 64 + 14 + 28 + 64 + 14)]
    h = rows[-1][1] + 28
    sh = Image.new("RGBA", (w + 70, h), (45, 52, 70, 255))
    d = ImageDraw.Draw(sh)
    for label, y in rows:
        d.text((6, y + 2), label, font=font, fill=(170, 176, 196))
    for i, (name, im) in enumerate(entries):
        x = 70 + pad + i * cw
        d.text((x + 32, 14), name, font=font, fill=(236, 232, 222), anchor="mm")
        sh.alpha_composite(im.resize((GRID * big, GRID * big), Image.NEAREST), (x, rows[0][1]))
        for k, floor in enumerate(((86, 96, 122), (30, 34, 48), (200, 180, 142))):  # carpet, night, desk
            d.rectangle((x + k * 22, rows[1][1], x + k * 22 + 15, rows[1][1] + 15), fill=floor)
            sh.alpha_composite(im, (x + k * 22 + 4, rows[1][1] + 4))
        g = grey(im)
        sh.alpha_composite(g.resize((GRID * big, GRID * big), Image.NEAREST), (x, rows[2][1]))
        d.rectangle((x, rows[3][1], x + 15, rows[3][1] + 15), fill=(96, 96, 96))
        sh.alpha_composite(g, (x + 4, rows[3][1] + 4))
    path.parent.mkdir(parents=True, exist_ok=True)
    sh.convert("RGB").save(path, optimize=True)


def main() -> int:
    errs, entries = [], []
    for name in ORDER:
        art, colours = ICONS[name]
        try:
            im = render(art, colours)
        except AssertionError as e:
            errs.append(f"{name}: {e}")
            continue
        errs += [f"{name}: {e}" for e in check(name, im)]
        entries.append((name, im))
    errs += [f"{k}: not in ORDER" for k in ICONS if k not in ORDER]
    # Shape first: no two silhouettes alike, and none that differs from another in under 8 of 64 pixels.
    for i, (a, ia) in enumerate(entries):
        for b, ib in entries[i + 1:]:
            diff = len(shape(ia) ^ shape(ib))
            if diff < 8:
                errs.append(f"{a} and {b}: the shapes differ in only {diff} pixels")
    if not errs:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, im in entries:
            im.save(OUT / f"{name}.png")
    sheet(entries, SHEET)
    for e in errs:
        print(e)
    print(f"{len(entries)} status icons, {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
