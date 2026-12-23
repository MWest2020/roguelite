#!/usr/bin/env python3
"""v0.16 wear looks per zone (docs/plans/v0.16.md section 4, approved by Mark on 23 Dec 2026).

62 new worn and held pieces on the chibi figures, in the rules of art/chibi-v15q (flat colour maps,
light from the top left, a 1 px ink outline #14121C): this script reuses that renderer and its
anchors. Every piece sits in ONE zone (ZONES below, theme.json `wear_zones`); the game shows one
look per zone.

  * A strip is 4 frames of 40x61, bottom-centred on the feet like the walk strip. Worn pieces follow
    the step's bob, a held piece its hand (right hand: anchor "hand", left: "hand_l"), feet pieces
    the foot that lifts.
  * One drawing, four characters: the four figures share the frame, so one strip fits all. The
    exceptions are poured into a mask taken from each character's own figure, one strip per
    character (theme.json `wear_variants`): the torso pieces (the shirt's pixels, so the lanyard,
    the badge and the outlines stay) and `static` (the spikes take the hair colour).
  * Back pieces are drawn BEHIND the figure (theme.json `wear_behind`), on a 48 px frame like the
    mutations' grown frame: only what reaches past the silhouette shows (beside the torso, beside
    or over the head).

Writes themes/b_helpdesk/wear/<key>.png (+ <key>-<character id>.png for the variants) and the sheets
docs/images/v0.16/wear-v16.png and skins-mockups.png.

    uv run --quiet --with numpy --with pillow python art/wear-v16/build.py [--sheets-only]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "art" / "chibi-v15q"))
import build as B  # noqa: E402
import figures as F  # noqa: E402
import senior as SN  # noqa: E402

THEME = REPO / "themes" / "b_helpdesk"
WEAR = THEME / "wear"
DOCS = REPO / "docs" / "images" / "v0.16"
FW, FH = B.FW, B.FH
FWB = 48                      # the back pieces' frame (4 px more on each side)
PADB = (FWB - FW) // 2
DYS, SWING = SN.DYS, SN.SWING
INK = B.INK
CHARS = list(F.CHARACTERS)    # eerstelijns (Mike), hotdesker (Jonathan), sysadmin (Hank), vera

# ---------------------------------------------------------------- palette (dark, base, light)
# Style guide B: office colours, never the enemy magenta range (hue 300-360 and 0-20), never the
# player's orange #FF9F1C, no possessed teal, no void violet.
PAL = {
    "g": ((104, 110, 130), (158, 165, 184), (214, 219, 230)),   # grey plastic
    "c": ((58, 62, 78), (92, 98, 120), (150, 158, 180)),        # charcoal (light enough to read)
    "a": ((40, 42, 56), (66, 70, 90), (112, 118, 142)),         # near black
    "e": ((120, 130, 150), (190, 200, 216), (236, 242, 250)),   # steel
    "l": ((150, 156, 170), (212, 216, 224), (240, 242, 246)),   # pale grey (the dust mask)
    "p": F.RAMPS["p"],                                          # paper
    "u": F.RAMPS["u"],                                          # white
    "b": ((30, 70, 150), (56, 124, 226), (150, 196, 255)),      # blue
    "n": ((24, 34, 84), (44, 62, 132), (86, 108, 180)),         # navy
    "t": ((70, 120, 170), (120, 170, 214), (190, 220, 244)),    # sky
    "i": ((120, 160, 200), (176, 208, 236), (226, 240, 252)),   # pale blue
    "f": ((30, 100, 60), (58, 150, 86), (120, 200, 130)),       # green
    "v": ((120, 200, 80), (155, 229, 100), (210, 250, 170)),    # the little light (uptime green)
    "y": ((190, 140, 30), (244, 206, 72), (255, 236, 150)),     # yellow
    "z": ((206, 176, 70), (255, 232, 120), (255, 246, 184)),    # sticky-note yellow
    "j": ((150, 110, 30), (214, 170, 56), (250, 222, 130)),     # brass
    "o": ((150, 100, 24), (204, 140, 36), (236, 186, 90)),      # ochre (a beak; not the lanyard orange)
    "r": ((110, 70, 40), (160, 104, 62), (206, 150, 104)),      # terracotta brown
    "d": ((84, 52, 30), (128, 84, 50), (172, 124, 80)),         # wood, leather
    "x": ((78, 48, 30), (120, 76, 44), (168, 116, 72)),         # tea, coffee, sponge layer
    "q": ((150, 130, 96), (206, 188, 150), (236, 224, 196)),    # beige plastic
    "m": ((140, 152, 204), (192, 202, 236), (236, 240, 252)),   # fluffy lilac-blue
    "s": F.RAMPS["s"],                                          # skin
}


def piece(art, pal: dict | None = None) -> np.ndarray:
    """A map (string or rows) to RGBA with the form light and the ink outline (1 px margin)."""
    rows = B.parse(art) if isinstance(art, str) else art
    pal = {**PAL, **(pal or {})}
    saved = dict(F.RAMPS)
    F.RAMPS.update(pal)
    B.OVERRIDE.clear()
    B.OVERRIDE.update(pal)
    try:
        return B.render(rows)
    finally:
        B.OVERRIDE.clear()
        F.RAMPS.clear()
        F.RAMPS.update(saved)


def raw(pixels: dict) -> np.ndarray:
    """Loose pixels without an outline ({(x, y): rgb}), as an array with the same 1 px margin."""
    w = max(x for x, _ in pixels) + 1
    h = max(y for _, y in pixels) + 1
    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    for (x, y), c in pixels.items():
        out[y + 1, x + 1] = (*c, 255)
    return out


def dy_of(anchor: str, k: int) -> int:
    return {"head": DYS[k], "body": DYS[k], "hand": DYS[k] + max(-SWING[k], 0),
            "hand_l": DYS[k] + max(SWING[k], 0), "feet": 0}[anchor]


def strip(parts, anchor: str, fw: int = FW) -> Image.Image:
    """parts: [(array, x, y)] in frame coordinates (x on the 40 px frame, also for a wider strip),
    at rest: a hand piece is given with its hand on rows 44-46."""
    pad = (fw - FW) // 2
    frames = []
    for k in range(4):
        f = np.zeros((FH, fw, 4), np.uint8)
        for arr, x, y in parts:
            B.paste(f, arr, x + pad, y + dy_of(anchor, k))
        frames.append(f)
    return Image.fromarray(np.concatenate(frames, 1), "RGBA")


def feet(left, right, y: int, lx: int = 13, rx: int = 22) -> Image.Image:
    """A piece per shoe (None: nothing), its map's top row on `y` for a planted foot; the lifted foot
    (frame 0 the left, frame 2 the right) is a row higher."""
    frames = []
    for k in range(4):
        f = np.zeros((FH, FW, 4), np.uint8)
        for side, (arr, x) in enumerate(((left, lx), (right, rx))):
            if arr is not None:
                B.paste(f, arr, x, y - (1 if (k, side) in ((0, 0), (2, 1)) else 0))
        frames.append(f)
    return Image.fromarray(np.concatenate(frames, 1), "RGBA")


def figure_frames(cid: str) -> list[np.ndarray]:
    return [B.figure(cid, F.LEGS[k], up=1 if k in (1, 3) else 0, swing=SWING[k], shadow_on=False) for k in range(4)]


# ================================================================ right hand (the held melee weapon)
# The right hand (the viewer's right): columns 28-30, rows 44-46.
def held(art, x, y, pal=None):
    return strip([(piece(art, pal), x, y)], "hand")


def stapler():
    return held("""
ccc.......
cccccc....
ccccccccc.
Ccccccccce
Ckkkkkkkkk
gggggggggg
GGGGGGGGGG
""", 28, 38)


def holepunch():
    return held("""
.......bbb
.....bbbbb
...bbbbb..
.bbbbb....
eeeeeeeeee
ekeeeeekee
EEEEEEEEEE
""", 28, 38)


def ruler():
    return held("""
....eee
....eee
....eea
...eee.
...eee.
...eea.
...eee.
..eee..
..eea..
..eee..
..eee..
.eea...
.eee...
.eee...
.eea...
.eee...
""", 28, 31)


def monitorarm():
    return held("""
....eeeeee
....eaaaae
....eaaaae
....eeeeee
......ccc.
.....ccc..
....ccc...
...ccc....
..ggg.....
..ggg.....
...ccc....
...ccc....
...ccc....
..ggggg...
""", 27, 32)


def splitkeys():
    return held("""
.ggggggg
gagagagg
gggggggg
gagagag.
ggggggg.
gagagg..
gggggg..
gagag...
ggggg...
""", 29, 36)


def numpad():
    return held("""
ccccccc
cucucuc
ccccccc
cucucuc
ccccccc
cucucuc
ccccccc
cucucbc
ccccccc
""", 29, 36)


def golfbrolly():
    return held("""
..e..
..e..
.bub.
.bub.
bbuub
bbuub
bbuub
bbuub
bbuub
bbuub
bbuub
.buu.
.buu.
..d..
..d..
..d.d
..ddd
""", 28, 30)


def tray():
    return held("""
.ffffff.
ffFFFFff
fFFFFFFf
fFFFFFFf
fFFFFFFf
fFFFFFFf
fFFFFFFf
fFFFFFFf
ffFFFFff
.ffffff.
""", 29, 35, {"f": ((62, 104, 84), (104, 156, 128), (164, 206, 180))})


def handset():
    return held("""
.qqqq
qqqqq
qqq..
qq...
qq...
qq...
qqq..
qqqqq
.qqqq
..g..
..c..
..g..
..c..
..g..
""", 29, 34)


def badgereel():
    return held("""
.ggg.
ggugg
.ggg.
..a..
..a..
ppppp
pbbbp
ppppp
pGGGp
ppppp
""", 28, 42)


def charger():
    return held("""
.....a.a.
....uuuuu
....uuuuu
....uuuuu
....uuuuu
.....g...
....g....
...g.....
..g......
.g.......
.g.......
.g.......
""", 28, 33)


def travelmug():
    return held("""
.aaa.
aaaaa
eeeee
eeeee
aaaaa
aaaaa
eeeee
eeeee
.eee.
""", 29, 37)


def plant():
    return held("""
..f..f.
.ff.ff.
fffffff
.fffff.
ffffff.
..fff..
rrrrrrr
.rrrrr.
.rrrrr.
..rrr..
""", 28, 35)


def binder():
    return held("""
bbbbbb
bbbbbb
buuubb
buuubb
buuubb
bbbbbb
bbbbbb
bbkkbb
bbkkbb
bbbbbb
bbbbbb
""", 30, 35)


def clipboard():
    return held("""
..eee..
ddeeedd
dpppppd
dpGGGpd
dpppppd
dpGGGpd
dpppppd
dpGGppd
dpppppd
ddddddd
""", 29, 35)


def tapedispenser():
    return held("""
..zzz....
.zzzzz...
.zzazz...
czzzzzc..
cczzzccce
ccccccccc
CCCCCCCCC
""", 28, 38)


def swivelchair():
    return held("""
.bbbbb...
.bbbbb...
.bbbbb...
.bbbbb...
..cc.....
..cc.....
bbbbbbbb.
BBBBBBBB.
...cc....
...cc....
.ccccccc.
.c..c..c.
""", 29, 34)


def flipchart():
    return held("""
..e..
uuuuu
uuuuu
uuuuu
uuuuu
uuuuu
uuuuu
uuuuu
.e.e.
.e.e.
.e.e.
.e.e.
.e.e.
.e.e.
e...e
e...e
""", 30, 30)


def lasso():
    return held("""
...bbbbbb.
..b......b
..b......b
..b......b
..b......b
...bbbbbb.
....b.....
...b......
..b.......
.b........
.b........
.b........
""", 27, 33)


def laptop():
    return held("""
.eeeeee.
eeeeeeeC
eeeeeeeC
eeeeeeeC
eeegeeeC
eeeeeeeC
eeeeeeeC
eeeeeeeC
eeeeeeeC
.CCCCCC.
""", 29, 35)


def cutter():
    return held("""
.......aaa
......aaa.
.....eea..
....eee...
....eee...
...eeee...
...eee....
..eeee....
..eee.....
.eeee.....
.eee......
eeee......
ee........
gg........
""", 27, 31)


def umbrella():
    return held("""
..e..
..e..
.fff.
.fff.
ffFff
ffFff
ffFff
ffFff
ffFff
ffFff
.fFf.
.fff.
..d..
..d..
..d.d
..ddd
""", 28, 31, {"f": ((52, 92, 84), (92, 142, 128), (156, 200, 184))})


def patchcable():
    return held("""
..yyyy..
.yyyyyy.
yyy..yyy
yy....yy
yy....yy
yyy..yyy
.yyyyyy.
..yyyy..
...y....
...y....
..iii...
..iii...
""", 28, 37)


# ================================================================ left hand (a small held thing)
# The left hand (the viewer's left): columns 9-11, rows 44-46 at rest.
def held_l(art, x, y, pal=None):
    return strip([(piece(art, pal), x, y)], "hand_l")


def paperplane():
    return held_l("""
uu.......
.uuuu....
..uuuuuu.
...uuUuuu
....uU...
.....u...
""", 2, 39)


def labelprinter():
    return held_l("""
..uuu.
..uuu.
tttttt
tuuuut
tttttt
tatatt
tttttt
.tttt.
""", 5, 38)


def teacup():
    return held_l("""
..uxxxu
uuuuuuu
u.uuuuu
.uuuuuu
...uuu.
bbbbbbbb
""", 3, 40)


def calendar():
    return held_l("""
.a..a.
bbbbbb
bbbbbb
uuuuuu
uuaauu
uuaauu
uuuuuu
""", 5, 39)


def stressball():
    return held_l("""
.fff.
fuuff
fufff
fffff
.fff.
""", 7, 43)


def lunchbox():
    return held_l("""
..ggg...
.g...g..
tttttttt
uuuuuuuu
tttyyttt
tttttttt
tttttttt
""", 4, 44)


def cakeplate():
    return held_l("""
....v...
..uuuuu.
..yyyyy.
..xxxxx.
..yyyyy.
pppppppp
""", 3, 40, {"v": PAL["b"]})


def taperoll():
    return held_l("""
.qqq.
qqqqq
qqDqq
qqqqq
.qqq.
""", 8, 42, {"d": PAL["d"]})


def duck():
    return held_l("""
.yyy....
yayyy...
oyyyy...
.yyyyyy.
yyyyyyyy
yyyyyyyy
.yyyyyy.
""", 3, 39)


def mug():
    return held_l("""
..xxxxx
uuuuuuu
u.bbbbb
u.bbbbb
uuuuuuu
..uuuuu
""", 4, 40)


def rubberbands():
    return held_l("""
bbbbb
yyyyy
fffff
bbbbb
""", 8, 41)


def staplegun():
    return held_l("""
.yyyyyyy
yy....yy
cccccccc
cccccccc
ec......
ec......
""", 3, 41)


def foamfinger():
    return held_l("""
..bbb...
..bbb...
..bbb...
..bbb...
..bbb...
..bbb...
bbbbbbb.
bbbbbbbb
bbbbbbbb
bbbbbbbb
bbbbbbbb
.bbbbbb.
..bbbb..
""", 3, 33)


# ================================================================ head top
HT = SN.HEAD_TOP   # 18: the first row of the head map (Mike's hair spikes; the others start on 19)


def webcam():
    return strip([(piece("""
ccccccccc
cccaaaccc
ccaiuacvc
cccaaaccc
ccccccccc
..ggggg..
...ggg...
"""), 15, 13)], "head")


def stickynote():
    return strip([(piece("""
zzzzzzz
zzzzzzz
zGGGGzz
zzzzzzz
zGGGzzz
zzzzzZZ
zzzzzZ.
""", {"g": ((150, 140, 96),) * 3}), 9, 21)], "head")


def headband():
    band = "\n".join(["n" * 26, "u" * 26, "n" * 26])
    pen = """
y.
yy
.y
.yy
..y
..yy
...a
"""
    return strip([(piece(band), 7, 25), (piece(pen), 31, 23)], "head")


def crown():
    return strip([(piece("""
y...y...y...y...y
yy.yyy.yyy.yyy.yy
yyyyyyyyyyyyyyyyy
yyyyyyyyyyyyyyyyy
yybyyybyyybyyybyy
YYYYYYYYYYYYYYYYY
"""), 11, 15)], "head")


def ticket():
    big = """
.ppppppppp.
ppppppppppp
.pGGGGGGpp.
ppppppppppp
ppGGGGppppp
.ppppppppp.
"""
    small = """
.iiiii.
iiiiiii
.iBBBi.
iiiiiii
"""
    return strip([(piece(big), 15, 17), (piece(small), 21, 21)], "head")


SPIKES = """
....h.......h.......h....
....h...h...h...h...h....
...hh...h...hh..h...hh...
...hh..hh...hh..hh..hh...
.h.hh..hh..hhh..hh..hh.h.
.h.hhh.hhh.hhh.hhh.hhh.h.
hh.hhh.hhh.hhh.hhh.hhh.hh
hh.hhh.hhh.hhh.hhh.hhh.hh
"""
SPARK = """
.z.
zuz
.z.
"""
HAIR = {"eerstelijns": "h", "hotdesker": "j", "sysadmin": "b", "vera": "r"}
STATIC_NEUTRAL = ((150, 156, 176), (206, 212, 228), (244, 246, 252))


def static(cid: str | None = None):
    """Hair standing up, two sparks. The spikes rise out of the character's own hair: their roots
    are cut off where the head begins (no ink line across the hair), so each character has a strip;
    the plain one is Mike's shape in a pale static colour."""
    ramp = F.RAMPS[HAIR[cid]] if cid else STATIC_NEUTRAL
    sp = piece(SPIKES, {"h": ramp})
    spark = piece(SPARK)
    figs = figure_frames(cid or "eerstelijns")
    frames = []
    for k in range(4):
        f = np.zeros((FH, FW, 4), np.uint8)
        B.paste(f, sp, 8, 12 + DYS[k])
        # Only what stands clear of the figure, plus the spikes' own colour over the hair's top rows.
        fig = figs[k][..., 3] > 0
        ink = np.all(f[..., :3] == np.array(INK[:3]), axis=-1) & (f[..., 3] > 0)
        f[fig & ink] = 0
        B.paste(f, spark, 3, 14 + DYS[k])
        B.paste(f, spark, 34, 11 + DYS[k])
        frames.append(f)
    return Image.fromarray(np.concatenate(frames, 1), "RGBA")


# ================================================================ eyes, mouth
RING = ((98, 96, 138), (140, 126, 150))


def tiredeyes():
    """Dark rings under the eyes: loose pixels on the skin, no outline (a ring is a shadow)."""
    px = {}
    for x0 in F.EYE_COLS:
        x = 7 + x0
        for dx in range(-1, 4):
            px[(x + dx, HT + F.EYE_ROW + 4)] = RING[0]
        for dx in range(0, 3):
            px[(x + dx, HT + F.EYE_ROW + 5)] = RING[1]
    return strip([(raw(px), 0, 0)], "head")


def dustmask():
    mask = """
.llllllllll.
lgggllllgggl
lgAgllllgAgl
lgggllllgggl
.llllllllll.
"""
    straps = {(x, 37): PAL["g"][1] for x in list(range(9, 13)) + list(range(27, 31))}
    return strip([(raw(straps), 0, 0), (piece(mask), 14, 37)], "head")


# ================================================================ neck (on the chest, under the chin)
def receipt():
    return strip([(piece("""
uuuuuuuuuuuuuu
uuuuuuuuuuuuuu
.uuuu.........
.uGGu.........
.uuuu.........
.uGuu.........
.uuuu.........
.uGGu.........
.u.u..........
"""), 13, 42)], "body")


def badges():
    return strip([(piece("""
...n......n...
....n....n....
bbbb.nnnn.ffff
uuuu.yyyy.uuuu
uGuu.uuuu.uGuu
uuuu.uGuu.uuuu
.....uuuu.....
"""), 13, 42)], "body")


def padlock():
    return strip([(piece("""
e.........e
.e.......e.
..e.eee.e..
...e...e...
...e...e...
..jjjjjjj..
..jjjajjj..
..jjjajjj..
..jjjjjjj..
"""), 14, 42)], "body")


def spaghetti():
    return strip([(piece("""
.yyybbbyyfffbbb.
bbyyyfffbbyyyfff
ffbbbyyyfffbbyyy
.yfff.bbb.yyff..
..y....b....f...
..y....bb...f...
.......b........
"""), 12, 42)], "body")


def neckphones():
    return strip([(piece("""
cccc..........cccc
ccccCCCCCCCCCCcccc
cggc..........cggc
cggc..........cggc
cccc..........cccc
"""), 11, 42)], "body")


# ================================================================ torso (a strip per character)
SHIRT = {"eerstelijns": "t", "hotdesker": "l", "sysadmin": "f", "vera": "yu"}
PJ_LIGHT = ((176, 186, 206), (226, 232, 242), (250, 252, 255))
PJ_BLUE = ((60, 84, 140), (98, 128, 186), (150, 176, 220))
LOUD = ((196, 146, 36), (244, 206, 72), (255, 234, 140))
LEAF = ((30, 100, 60), (52, 142, 80), (104, 190, 120))
LEAVES = set()
for _x, _y, _rows in ((13, 43, [".###", "####", "###."]), (23, 42, ["###.", "####", ".###"]),
                      (13, 47, ["###.", "####"]), (23, 46, [".###", "####", "###."]),
                      (9, 42, ["##", "##"]), (29, 42, ["##", "##"])):
    for _j, _r in enumerate(_rows):
        for _i, _c in enumerate(_r):
            if _c == "#":
                LEAVES.add((_x + _i, _y + _j))


def pyjama_pattern(x, y):
    return PJ_BLUE if x % 3 == 0 else PJ_LIGHT


def loud_pattern(x, y):
    return LEAF if (x, y) in LEAVES else LOUD


def shirt(cid: str, pattern) -> Image.Image:
    """The pattern poured into the character's shirt: every pixel of the figure's own shirt colours
    (torso and sleeves, from its maps as build.py renders them) takes the pattern's ramp at the same
    tone, so the form light, the outlines, the lanyard, the badge and the hands stay."""
    tone = {}
    for letter in SHIRT[cid]:
        for i, c in enumerate(F.RAMPS[letter]):
            tone[tuple(c)] = i
    frames = []
    for k, fig in enumerate(figure_frames(cid)):
        f = np.zeros((FH, FW, 4), np.uint8)
        for y in range(40 + DYS[k], FH):
            for x in range(FW):
                c = tuple(int(v) for v in fig[y, x, :3])
                if fig[y, x, 3] and c in tone:
                    f[y, x] = (*pattern(x, y - DYS[k])[tone[c]], 255)
        frames.append(f)
    return Image.fromarray(np.concatenate(frames, 1), "RGBA")


# ================================================================ feet
# Shoes: rows 55-56, columns 13-17 and 22-26.
def slippers():
    s = piece("""
.u.u.u.
uuuuuuu
mmmmmmm
mmmmmmm
""")
    return feet(s, s, 53, 12, 21)


def sneakers():
    left = piece("""
uuuuu.
ubbuuu
gggggg
""")
    right = piece("""
.uuuuu
uuubbu
gggggg
""")
    return feet(left, right, 54, 12, 22)


def castors():
    c = piece("""
e...e
cc.cc
cc.cc
""")
    return feet(c, c, 57)


def wobblewheel():
    return feet(None, piece("""
.ee.
.e..
cccc
cccc
"""), 56, rx=23)


# ================================================================ back (behind the figure, 48 px frame)
def band(x0, y0, x1, y1, half, fill) -> list[str]:
    """A slanted bar as a map on the back frame (x from -PADB): fill(along, across) gives the
    letter for a pixel `along` the bar from (x0, y0) and `across` its width, or '.'."""
    L = float(np.hypot(x1 - x0, y1 - y0))
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    rows = []
    for y in range(FH):
        r = ""
        for xx in range(FWB):
            x = xx - PADB
            al = (x - x0) * ux + (y - y0) * uy
            ac = -(x - x0) * uy + (y - y0) * ux
            r += fill(al, ac, L) if 0 <= al <= L and abs(ac) <= half(al, L) else "."
        rows.append(r)
    return rows


def back(parts) -> Image.Image:
    return strip(parts, "body", FWB)


def on_back(rows):
    """A full back-frame map as a part (its x counted from the frame's own left edge)."""
    return (piece(rows), -PADB, 0)


def printerpack():
    body = """
eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee
eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee
evveeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee
eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee
gggggggggggggggggggggggggggggggggggggggg
gggggggggggggggggggggggggggggggggggggggg
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
gggggggggggggggggggggggggggggggggggggggg
gggggggggggggggggggggggggggggggggggggggg
gggggggggggggggggggggggggggggggggggggggg
"""
    top = """
....uuuuuuuuuuuu....
....uGGGGGGGGuuu....
....uuuuuuuuuuuu....
....uGGGGGGuuuuu....
....uuuuuuuuuuuu....
....uGGGGGGGGGuu....
eeeeeeeeeeeeeeeeeeee
eeeeaaaaaaaaaaaaeeee
eeeeeeeeeeeeeeeeeeee
gggggggggggggggggggg
"""
    return back([(piece([r[:34] for r in B.parse(body)]), 3, 42), (piece(top), 10, 9)])


def podbandolier():
    def fill(al, ac, L):
        # The pods, shoulder to hip: little cups in three colours, a gap of ink between them.
        return "." if int(al) % 5 == 4 else "jfb"[int(al // 5) % 3]

    def half(al, L):
        return 2.8
    return back([on_back(band(2, 53, 38, 36, half, fill))])


def towel():
    rows = []
    for j in range(17):
        ch = "yyuubbuu"[j % 8]
        rows.append("." * 2 + ch * 7 if j < 2 else ch * 9)
    rows.append("u.u.u.u.u")
    return back([(piece(rows), 30, 38)])


def containerpack():
    def box(ch, w, h):
        return [(ch + ch.upper()) * (w // 2) for _ in range(h)]
    top = [".." + r[:-4] + ".." for r in box("b", 22, 5)] + box("f", 22, 6)
    base = box("r", 32, 11)
    return back([(piece(base), 4, 41), (piece(top), 9, 7)])


def _keys(dark: bool, flip: bool):
    def half(al, L):
        return 4.2

    def fill(al, ac, L):
        if al < 1.5 or al > L - 1.5 or abs(ac) > 3.0:
            return "c" if dark else "q"
        a, c = int(al), int(round(ac))
        if dark:
            if a % 4 in (0, 1) and c in (-2, -1, 1, 2):
                return "uby"[(a // 4 + (0 if c < 0 else 1)) % 3]
            return "C"
        return "Q" if (a % 2 == 0 and c in (-2, 0, 2)) else "q"
    if flip:
        return band(40, 32, -1, 53, half, fill)
    return band(-1, 32, 40, 53, half, fill)


def beigekeys():
    return back([on_back(_keys(False, False))])


def mechkeys():
    return back([on_back(_keys(True, True))])


def blunderbuss():
    def half(al, L):
        if al < 9:                      # the flared mouth
            return 6.5 - al * 0.45
        if al > L - 12:                 # the stock
            return 3.5
        return 2.4

    def fill(al, ac, L):
        if al < 2:
            return "a"
        if al < 9:
            return "j" if al < 3.5 else "e"
        if al > L - 12:
            return "d"
        return "e"
    gun = band(-2, 28, 40, 54, half, fill)
    strips = """
u..u..u
u..u..u
.u.u.u.
.u.u.u.
.u.u.u.
"""
    return back([(piece(strips), -3, 18), on_back(gun)])


# ================================================================ the table
ZONES_NEW = {
    "right_hand": ["stapler", "holepunch", "ruler", "monitorarm", "splitkeys", "numpad", "golfbrolly", "tray",
                   "handset", "badgereel", "charger", "travelmug", "plant", "binder", "clipboard", "tapedispenser",
                   "swivelchair", "flipchart", "lasso", "laptop", "cutter", "umbrella", "patchcable"],
    "left_hand": ["paperplane", "labelprinter", "teacup", "calendar", "stressball", "lunchbox", "cakeplate",
                  "taperoll", "duck", "mug", "rubberbands", "staplegun", "foamfinger"],
    "head_top": ["webcam", "stickynote", "headband", "crown", "ticket", "static"],
    "eyes": ["tiredeyes"],
    "mouth": ["dustmask"],
    "neck": ["receipt", "badges", "padlock", "spaghetti", "neckphones"],
    "torso": ["loudshirt", "pyjama"],
    "feet": ["slippers", "sneakers", "castors", "wobblewheel"],
    "back": ["printerpack", "podbandolier", "towel", "containerpack", "beigekeys", "mechkeys", "blunderbuss"],
}
# The pieces that were there before v0.16 (art/chibi-v15q/wear.py), by zone. The m_* mutations have
# no zone: they grow behind the figure in their own places (v0.15f).
ZONES_OLD = {"board": "feet", "skates": "feet", "cape": "back", "stain": "torso", "tie": "neck", "cable": "neck",
             "medal": "neck", "badge": "neck", "shades": "eyes", "partyhat": "head_top", "hat": "head_top",
             "headset": "ears", "keyboard": "right_hand", "pointer": "right_hand"}
PATTERNS = {"loudshirt": loud_pattern, "pyjama": pyjama_pattern}
# Per-character strips (theme.json `wear_variants`): the plain <key>.png is the fallback.
VARIANTS = {"loudshirt": lambda cid: shirt(cid, loud_pattern), "pyjama": lambda cid: shirt(cid, pyjama_pattern),
            "static": static}


def build() -> None:
    g = globals()
    for zone, keys in ZONES_NEW.items():
        for key in keys:
            if key in PATTERNS:
                im = shirt("eerstelijns", PATTERNS[key])      # the fallback is Mike's
            else:
                im = g[key]()
            im.save(WEAR / f"{key}.png", optimize=True)
            if key in VARIANTS:
                for cid in CHARS:
                    VARIANTS[key](cid).save(WEAR / f"{key}-{cid}.png", optimize=True)
    print("wrote", sum(len(v) for v in ZONES_NEW.values()), "strips and", len(VARIANTS) * len(CHARS), "variants")


# ================================================================ sheets
BG = (86, 96, 122, 255)       # the carpet (style guide B), to judge the pieces where they are seen
BG2 = (59, 69, 88, 255)
NAMES = {"eerstelijns": "Mike", "hotdesker": "Jonathan", "sysadmin": "Hank", "vera": "Vera"}


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def dressed(cid: str, keys: list[str], theme: dict, frame: int = 0) -> Image.Image:
    """The character's walk frame with the worn keys, composed as the game does: the wear_behind
    pieces under the figure, the rest over it in theme.json `wear` order, bottom-centred."""
    order = [k for k in theme["wear"] if not k.startswith("_")]
    behind = set(theme.get("wear_behind", []))
    below = theme.get("wear_below", {})
    variants = theme.get("wear_variants", {})
    W, H = 56, 66
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base = Image.open(THEME / "characters" / f"{F.CHARACTERS[cid][0]}.png").convert("RGBA")
    base = base.crop((frame * FW, 0, (frame + 1) * FW, FH))

    def lay(key):
        rel = variants.get(key, {}).get(cid, theme["wear"][key])
        w = Image.open(THEME / rel).convert("RGBA")
        fw = w.width // 4
        f = w.crop((frame * fw, 0, (frame + 1) * fw, w.height))
        c.alpha_composite(f, ((W - fw) // 2, H - 4 - w.height + int(below.get(key, 0))))
    worn = [k for k in order if k in keys]
    for k in worn:
        if k in behind:
            lay(k)
    c.alpha_composite(base, ((W - FW) // 2, H - 4 - FH))
    for k in worn:
        if k not in behind:
            lay(k)
    return c


def sheet_all(theme: dict) -> None:
    S = 4
    cw, ch = 56 * S, 66 * S
    bw, bh = cw * 4 + 12, ch + 30
    keys = [(z, k) for z, ks in ZONES_NEW.items() for k in ks]
    cols = 3
    rows = (len(keys) + cols - 1) // cols
    im = Image.new("RGBA", (bw * cols + 12, bh * rows + 12), BG2)
    d = ImageDraw.Draw(im)
    ft = font(18)
    for i, (zone, key) in enumerate(keys):
        x0, y0 = 12 + (i % cols) * bw, 12 + (i // cols) * bh
        d.rectangle((x0, y0, x0 + bw - 12, y0 + bh - 12), fill=BG)
        d.text((x0 + 8, y0 + 3), f"{key}   ({zone})", font=ft, fill=(244, 241, 232))
        for j, cid in enumerate(CHARS):
            cell = dressed(cid, [key], theme).resize((cw, ch), Image.NEAREST)
            im.alpha_composite(cell, (x0 + j * cw, y0 + 22))
    DOCS.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(DOCS / "wear-v16.png", optimize=True)
    print("wrote", DOCS / "wear-v16.png", im.size)


MOCKUPS = [("eerstelijns", "pyjama", "1 Pyjama Top (torso)"), ("eerstelijns", "dustmask", "2 Dust Mask (mouth)"),
           ("hotdesker", "loudshirt", "3 Loud Shirt (torso)"), ("hotdesker", "stapler", "4 Desk Stapler (right hand)"),
           ("sysadmin", "headband", "5 Deadline Headband (head top)"), ("sysadmin", "slippers", "6 Slippers (feet)"),
           ("vera", "crown", "7 Paper Crown (head top)"), ("vera", "badges", "8 Lanyard of Badges (neck)")]
# One piece in every zone (head_top, ears, eyes, mouth, neck, torso, right_hand, left_hand, feet, back).
FULL = {
    "eerstelijns": ["crown", "headset", "shades", "dustmask", "padlock", "pyjama", "stapler", "duck", "slippers", "containerpack"],
    "hotdesker": ["webcam", "headset", "tiredeyes", "dustmask", "neckphones", "loudshirt", "golfbrolly", "teacup", "sneakers", "towel"],
    "sysadmin": ["headband", "headset", "shades", "dustmask", "badges", "pyjama", "swivelchair", "foamfinger", "castors", "mechkeys"],
    "vera": ["static", "headset", "tiredeyes", "dustmask", "receipt", "loudshirt", "plant", "cakeplate", "wobblewheel", "printerpack"],
}


def sheet_mockups(theme: dict) -> None:
    S = 6
    cw, ch = 56 * S, 66 * S
    pad = 16
    W = pad + 4 * (cw * 2 + pad)
    H = pad + (ch + 34) * 3 + 60
    im = Image.new("RGBA", (W, H), BG2)
    d = ImageDraw.Draw(im)
    ft, small = font(20), font(15)
    for i, (cid, key, label) in enumerate(MOCKUPS):
        x0, y0 = pad + (i % 4) * (cw * 2 + pad), pad + (i // 4) * (ch + 34)
        d.rectangle((x0, y0, x0 + cw * 2, y0 + ch + 28), fill=BG)
        d.text((x0 + 8, y0 + 4), f"{label}: {NAMES[cid]}", font=ft, fill=(244, 241, 232))
        im.alpha_composite(dressed(cid, [], theme).resize((cw, ch), Image.NEAREST), (x0, y0 + 28))
        im.alpha_composite(dressed(cid, [key], theme).resize((cw, ch), Image.NEAREST), (x0 + cw, y0 + 28))
    y0 = pad + 2 * (ch + 34)
    for i, cid in enumerate(CHARS):
        x0 = pad + i * (cw * 2 + pad)
        d.rectangle((x0, y0, x0 + cw * 2, y0 + ch + 28 + 56), fill=BG)
        d.text((x0 + 8, y0 + 4), f"Full build: {NAMES[cid]} (one look per zone)", font=ft, fill=(244, 241, 232))
        im.alpha_composite(dressed(cid, FULL[cid], theme).resize((cw, ch), Image.NEAREST), (x0, y0 + 28))
        im.alpha_composite(dressed(cid, FULL[cid], theme, 1).resize((cw, ch), Image.NEAREST), (x0 + cw, y0 + 28))
        words = ", ".join(FULL[cid])
        half = words.rfind(", ", 0, len(words) // 2 + 8) + 2
        d.text((x0 + 8, y0 + ch + 30), words[:half], font=small, fill=(244, 241, 232))
        d.text((x0 + 8, y0 + ch + 50), words[half:], font=small, fill=(244, 241, 232))
    im.convert("RGB").save(DOCS / "skins-mockups.png", optimize=True)
    print("wrote", DOCS / "skins-mockups.png", im.size)


if __name__ == "__main__":
    if "--sheets-only" not in sys.argv:
        build()
    theme = json.loads((THEME / "theme.json").read_text())
    # Before theme.json knows the new keys (the first run), the sheets use the build's own table.
    for zone, keys in ZONES_NEW.items():
        for key in keys:
            theme["wear"].setdefault(key, f"wear/{key}.png")
            if zone == "back" and key not in theme.setdefault("wear_behind", []):
                theme["wear_behind"].append(key)
    for key in VARIANTS:
        theme.setdefault("wear_variants", {}).setdefault(key, {c: f"wear/{key}-{c}.png" for c in CHARS})
    sheet_all(theme)
    sheet_mockups(theme)
