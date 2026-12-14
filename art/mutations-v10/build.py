#!/usr/bin/env python3
"""v0.10 mutation wearables and item icons for Theme B, drawn pixel by pixel in code (no image model).

Mark (v0.10): "Some pickups need to (drastically) alter the character. mutations, eldritch
characteristics". Each mutation is a wear overlay like wear/cape.png: a 96x44 strip of four 24x44
frames laid over characters/speler.png frame by frame (the game draws it with the player's hframes
and offset, game/main.gd). The upper body rises 1 px in walk frame 2 (art/characters/build.py
walk_frames: rows above the knee, row 29), so every part on the upper body follows PLAYER_DY.

Rules (AGENTS.md, style guide B): ink outline #14121C around every added part, light from the top
left, 2-3 shades, no anti-aliasing, no gradients, no text; void violet #6B3FD8 / #3A2466, possessed
teal #2DE2C4, a pale sea-green; never the enemy magenta #FF2E88 or the player orange #FF9F1C (the
player's own lanyard stays visible: no overlay covers it). No gore. Moving parts move one pixel per
frame. The overlays are designed to stack: each owns its own place on the figure (tentacle on the
character's right shoulder = the viewer's left, wings out to both sides, crystals on the shoulder
tops, gills on the cheek and a fin on the crown, eyes on arms and torso, the third eye on the
hairline, the halo round the crown, the wrong shadow on the floor), m-full goes on top of the rest.

Recommended draw order (theme.json "wear" order, back to front): m-shadow, m-wings, m-crystals,
m-tentacle, m-gills, m-eyes, m-eye3, m-halo, m-full.

Run: python3 art/mutations-v10/build.py   (Pillow, numpy)
Writes: themes/b_helpdesk/wear/m-*.png, themes/b_helpdesk/props/icon-*.png (the ten v0.10 icons),
docs/images/v0.10/mutations.png and docs/images/v0.10/icons.png.
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
THEME = REPO / "themes" / "b_helpdesk"
DOCS = REPO / "docs" / "images" / "v0.10"

# Reuse the corruption pass's drawing kit (shaded blobs with top-left light, tapered tentacles
# that wriggle a pixel per frame, ink outline on render).
_spec = importlib.util.spec_from_file_location("corruption_v04", REPO / "art" / "corruption" / "build.py")
corr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(corr)
PixelLayer = corr.PixelLayer

FW, FH, FRAMES = 24, 44, 4
PLAYER_DY = [0, 0, -1, 0]  # upper body (rows above the knee) in walk frame 2
KNEE = 29

INK = (20, 18, 28)
TEAL_LO = (24, 152, 138)
TEAL = (45, 226, 196)           # possessed #2DE2C4
TEAL_HI = (190, 255, 240)
VOID_DEEP = (30, 18, 58)
VOID_MID = (58, 36, 102)        # #3A2466
VOID = (107, 63, 216)           # #6B3FD8
VOID_LT = (150, 116, 232)
STAR = (244, 248, 255)
SEA_HI = (184, 232, 208)
SEA = (122, 190, 164)
SEA_DK = (64, 126, 116)
SEA_DP = (38, 84, 84)
SUCKER = (196, 230, 216)

TENT = (VOID_LT, VOID, VOID_MID)              # violet tentacle ramp (hi, mid, dark)
FIN = (SEA_HI, SEA, SEA_DK)
CRYSTAL = (TEAL_HI, TEAL, TEAL_LO)
WING = (SEA, SEA_DK, SEA_DP)

FORBIDDEN = {(255, 46, 136), (255, 159, 28)}


def player_frames():
    im = np.asarray(Image.open(THEME / "characters" / "speler.png").convert("RGBA"))
    return [im[:, k * FW:(k + 1) * FW].copy() for k in range(FRAMES)]


PF = player_frames()


def is_orange(rgb):
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    return (r > 200) & (g > 90) & (g < 190) & (b < 90)


def put(arr, x, y, c, a=255):
    if 0 <= x < FW and 0 <= y < FH:
        arr[y, x, :3] = c
        arr[y, x, 3] = a


def layer():
    return PixelLayer(FH, FW)


def behind(arr, f):
    """Hides the overlay where the player is opaque: the part sits behind the body."""
    out = arr.copy()
    out[PF[f][..., 3] == 255] = 0
    return out


def keep_lanyard(arr, f):
    """Never cover the player's orange lanyard (the player's signal colour)."""
    out = arr.copy()
    lan = (PF[f][..., 3] == 255) & is_orange(PF[f][..., :3])
    # the hair and the hands are orange too; only the lanyard (collar to chest) is protected
    box = np.zeros_like(lan)
    box[15:24, 8:18] = True
    lan &= box
    out[lan] = 0
    return out


# ---------------------------------------------------------------------------------------------
# The mutations. Each draw(f, dy) returns a 44x24 RGBA frame.
# ---------------------------------------------------------------------------------------------

def m_tentacle(f, dy):
    """A violet tentacle from the character's right shoulder (the viewer's left), rising beside
    the back of the head and curling outward; suckers on its inner side, the tip wriggles."""
    L = layer()
    sway = (0, 1, 0, -1)[f]
    pts = [(6, 19 + dy), (1, 19 + dy), (0, 13 + dy), (2 + sway, 10 + dy)]
    L.draw_tentacle(pts, [1.5, 1.2, 0.9, 0.55], TENT, frame=0, wiggle=(0.0, 0.0), add_suckers=False)
    # the curl: the tip hooks back outward
    tip = [(2 + sway, 10 + dy), (3 + sway, 8 + dy), (2 + sway, 7 + dy), (1 + sway, 8 + dy)]
    for i, (x, y) in enumerate(tip):
        L.set_px(x, y, TENT[0] if i < 2 else TENT[1])
    arr = L.render()
    # suckers: pale dots along the inner (right) side
    for x, y in ((3, 17 + dy), (2, 15 + dy), (2, 12 + dy)):
        if arr[y, x, 3] and tuple(arr[y, x, :3]) != INK:
            put(arr, x, y, SUCKER)
    return keep_lanyard(arr, f)


def m_eye3(f, dy):
    """A third eye on the forehead, at the hairline: ink lids, a pale rim, a teal iris that looks
    around (one pixel per frame) and blinks half shut in frame 3."""
    arr = np.zeros((FH, FW, 4), np.uint8)
    y0 = 5 + dy
    for x in range(12, 16):
        put(arr, x, y0, INK)
        put(arr, x, y0 + 3, INK)
    for y in (y0 + 1, y0 + 2):
        put(arr, 11, y, INK)
        put(arr, 16, y, INK)
    look = (0, 1, 0, 0)[f]
    for x in range(12, 16):
        put(arr, x, y0 + 1, (226, 240, 234))
        put(arr, x, y0 + 2, (176, 200, 196))
    put(arr, 13 + look, y0 + 1, TEAL_HI)
    put(arr, 14 + look, y0 + 1, TEAL)
    put(arr, 13 + look, y0 + 2, TEAL)
    put(arr, 14 + look, y0 + 2, TEAL_LO)
    if f == 3:  # the lid drops halfway
        for x in range(12, 16):
            put(arr, x, y0 + 1, VOID_MID)
    return arr


def m_gills(f, dy):
    """Three gill slits on the cheek and jaw (they open and close a pixel per frame) and a small
    fin crest on the crown, ribbed, rippling at its back edge."""
    L = layer()
    ripple = (0, 1, 0, 1)[f]
    fin = set()
    # crest along the top of the head, sweeping back (to the viewer's left)
    rows = {
        1: (8, 9),
        2: range(6, 11),
        3: range(1 - ripple, 4) if False else list(range(2, 4)) + list(range(5, 11)),
        4: range(1 - ripple, 6),
        5: range(0, 5),
        6: range(1 - ripple, 5),
        7: range(2, 5),
    }
    for y, xs in rows.items():
        for x in xs:
            if x >= 0:
                fin.add((x, y + dy))
    L.draw_shaded_blob(fin, FIN)
    # violet fin rays fanning out from the back of the head, and two along the crown
    for x, y in ((3, 4), (2, 5), (3, 6), (1, 5), (7, 2), (9, 2)):
        if (x, y + dy) in fin:
            L.set_px(x, y + dy, VOID if x > 1 else VOID_MID)
    arr = L.render()
    # gill slits on the cheek: pale lip over a dark slit, the slits widen in frames 1 and 3
    open_ = f in (1, 3)
    for i, (x, y) in enumerate(((9, 12), (9, 14), (10, 16))):
        y += dy
        put(arr, x, y, SEA_HI)
        put(arr, x + 1, y, SEA)
        put(arr, x, y + 1, SEA_DP)
        put(arr, x + 1, y + 1, VOID_MID if open_ else SEA_DK)
    return arr


def m_eyes(f, dy):
    """Five small teal eyes opened on the arms and the torso; one of them blinks in each frame."""
    arr = np.zeros((FH, FW, 4), np.uint8)
    eyes = [(3, 25, dy), (5, 20, dy), (16, 22, dy), (13, 27, dy), (8, 33, 0)]
    # the left thigh is below the knee: in frames 1 (left leg lifted) it rises 3 px
    for k, (x, y, d) in enumerate(eyes):
        if k == 4:
            d = -3 if f == 1 else 0
        y += d
        shut = k == f or (f == 0 and k == 4)
        # an almond: ink corners, a pale white either side of a teal iris, ink lids
        put(arr, x - 1, y, INK)
        put(arr, x + 3, y, INK)
        for dx in range(3):
            put(arr, x + dx, y - 1, INK)
            put(arr, x + dx, y + 1, VOID_MID)
        if shut:
            for dx in range(3):
                put(arr, x + dx, y, INK)
        else:
            put(arr, x, y, (226, 240, 234))
            put(arr, x + 1, y, TEAL)
            put(arr, x + 2, y, (176, 200, 196))
    return keep_lanyard(arr, f)


def m_halo(f, dy):
    """A dark void ring with star pixels, tilted round the crown and bobbing a pixel on its own;
    the back of the ring passes behind the head, the stars twinkle along it."""
    float_up = (0, 0, 1, 1)[f]
    cx, cy, rx, ry = 11.5, 3.2 + dy - float_up, 10.6, 2.6
    ring = set()
    for y in range(-2, 9):
        for x in range(FW):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            d_in = ((x - cx) / (rx - 2.2)) ** 2 + ((y - cy) / (ry - 1.3)) ** 2
            if d <= 1.0 and d_in > 1.0:
                ring.add((x, y))
    front = layer()
    back = layer()
    for x, y in ring:
        if not (0 <= y < FH):
            continue
        tgt = front if y >= cy else back
        tl = (x - 1, y) not in ring or (x, y - 1) not in ring
        br = (x + 1, y) not in ring or (x, y + 1) not in ring
        col = VOID if (tl and not br) else (VOID_DEEP if br and not tl else VOID_MID)
        tgt.set_px(x, y, col)
    b = behind(back.render(), f)
    arr = front.render()
    m = (arr[..., 3] == 0) & (b[..., 3] > 0)
    arr[m] = b[m]
    stars = sorted((x, y) for x, y in ring if y >= cy and 0 <= y < FH)
    for i in range(f, len(stars), 5):
        x, y = stars[i]
        put(arr, x, y, STAR)
    for x, y in ((1, 0 - float_up + dy + 1), (22, 1 - float_up + dy + 1)):
        if (f + x) % 2 == 0:
            put(arr, x, max(0, y), STAR)
    return arr


def shard(L, base, tip, width):
    """A crystal shard from base to tip: left facet light, right facet dark, ink outline."""
    (bx, by), (tx, ty) = base, tip
    n = max(abs(tx - bx), abs(ty - by)) * 3 + 1
    pix = {}
    for i in range(n + 1):
        u = i / n
        cx, cy = bx + (tx - bx) * u, by + (ty - by) * u
        w = width * (1 - u) + 0.4 * u
        for dx in range(-2, 3):
            if abs(dx) <= w:
                x, y = int(round(cx + dx)), int(round(cy))
                pix[(x, y)] = dx
    for (x, y), dx in pix.items():
        col = CRYSTAL[0] if dx < 0 else (CRYSTAL[2] if dx > 0 else CRYSTAL[1])
        L.set_px(x, y, col)


def m_crystals(f, dy):
    """Teal crystals grown out of both shoulders, a glint running up the biggest shard."""
    L = layer()
    shard(L, (5, 19 + dy), (2, 12 + dy), 1.2)
    shard(L, (7, 19 + dy), (7, 14 + dy), 0.8)
    shard(L, (18, 19 + dy), (19, 13 + dy), 1.1)
    shard(L, (20, 20 + dy), (22, 16 + dy), 0.8)
    arr = L.render()
    gl = [(3, 15), (4, 17), (3, 14), (2, 13)][f]
    put(arr, gl[0], gl[1] + dy, STAR)
    gl2 = [(19, 15), (19, 14), (19, 17), (18, 16)][f]
    if arr[gl2[1] + dy, gl2[0], 3]:
        put(arr, gl2[0], gl2[1] + dy, STAR)
    return keep_lanyard(arr, f)


def m_shadow(f, dy):
    """A second, wrong shadow on the floor, stretching away to the viewer's left from under the
    feet, a head-like bump at its far end with two small teal eyes; its edge creeps a pixel."""
    arr = np.zeros((FH, FW, 4), np.uint8)
    reach = (0, 1, 0, 1)[f]
    rows = {38: range(1, 4), 39: range(0, 5), 40: range(0, 8), 41: range(0, 18), 42: range(0, 19),
            43: range(2, 16)}
    body = {(x, y) for y, xs in rows.items() for x in xs}
    # two thin arms reaching out from its shoulders, creeping a pixel
    for x, y in ((5, 39), (6, 39 - reach), (7, 39 - reach)):
        body.add((x, y))
    for x, y in body:
        edge = any((x + dx, y + dy_) not in body for dx, dy_ in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        put(arr, x, y, VOID_MID if edge else VOID_DEEP, 225 if edge else 240)
    blink = f == 2
    for x in (1, 3):
        put(arr, x, 40, VOID_MID if blink else TEAL_HI, 255)
    arr[(PF[f][..., 3] == 255)] = 0  # under the feet
    return arr


def m_wings(f, dy):
    """Small leathery membrane wings, sea-green with violet bones, sticking out sideways behind
    both shoulders; they flap one pixel per frame."""
    flap = (0, -1, 0, 1)[f]
    L = layer()
    # the viewer's left wing: a bone from the shoulder blade up and out, membrane scallops below
    memb = set()
    # the viewer's left wing: membrane from the tip (x 0, row 9) down to a scalloped lower edge
    for y in range(9, 22):
        for x in range(0, 6):
            if y < 9 + (x * 3) // 2:   # the leading edge slopes down to the shoulder
                continue
            if y > 21 - (2 if x in (0, 3) else 0):
                continue
            memb.add((x, y + dy + (flap if x < 2 else 0)))
    L.draw_shaded_blob(memb, WING)
    # the bone along the leading edge and two finger bones
    for x, y in ((5, 17), (4, 15), (3, 13), (2, 12), (1, 11), (0, 10)):
        L.set_px(x, y + dy + (flap if x < 2 else 0), VOID)
    for x, y in ((2, 14), (1, 16), (3, 16), (2, 18)):
        L.set_px(x, y + dy + (flap if x < 2 else 0), VOID_MID)
    left = behind(L.render(), f)
    R = layer()
    memb = set()
    for y in range(9, 21):
        for x in range(19, 24):
            if y < 9 + ((23 - x) * 3) // 2:
                continue
            if y > 20 - (2 if x == 22 else 0):
                continue
            memb.add((x, y + dy + (flap if x > 21 else 0)))
    R.draw_shaded_blob(memb, WING)
    for x, y in ((19, 16), (20, 14), (21, 12), (22, 11), (23, 10)):
        R.set_px(x, y + dy + (flap if x > 21 else 0), VOID)
    for x, y in ((22, 14), (22, 16), (21, 17)):
        R.set_px(x, y + dy + (flap if x > 21 else 0), VOID_MID)
    right = behind(R.render(), f)
    m = right[..., 3] > 0
    left[m] = right[m]
    return left


def m_full(f, dy):
    """'Onboarding Voltooid': the whole outline turns into glowing teal seams (a pulse runs round
    it, one step per frame), teal veins over face, arms and torso, and a faint violet aura rim one
    pixel outside the silhouette (dithered, half transparent). The lanyard stays visible."""
    p = PF[f]
    a = p[..., 3] == 255
    ink = a & (np.abs(p[..., :3].astype(int) - np.array(INK)).sum(2) < 40)
    edge = np.zeros_like(a)
    for ddy, ddx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        sh = np.zeros_like(a)
        ys = slice(max(0, ddy), FH + min(0, ddy))
        xs = slice(max(0, ddx), FW + min(0, ddx))
        sy = slice(max(0, -ddy), FH + min(0, -ddy))
        sx = slice(max(0, -ddx), FW + min(0, -ddx))
        sh[ys, xs] = ~a[sy, sx]
        edge |= sh
    seam = ink & edge
    seam[41:] = False
    arr = np.zeros((FH, FW, 4), np.uint8)
    ys, xs = np.where(seam)
    for y, x in zip(ys, xs):
        k = (x + y * 2 + f * 3) % 6
        if k in (0, 1):
            put(arr, x, y, TEAL_HI if k == 0 else TEAL)
        elif k == 3:
            put(arr, x, y, TEAL_LO)
    # aura: transparent pixels next to the silhouette, dithered, shifting each frame
    aura = edge & ~a
    aura &= np.roll(a, 1, 0) | np.roll(a, -1, 0) | np.roll(a, 1, 1) | np.roll(a, -1, 1)
    aura[40:] = False
    ys, xs = np.where(aura)
    for y, x in zip(ys, xs):
        if (x + y + f) % 2 == 0:
            put(arr, x, y, VOID, 150)
        else:
            put(arr, x, y, VOID_MID, 110)
    # veins: short teal lines on skin and shirt (upper body follows the bob)
    veins = [
        [(11, 13), (12, 14), (12, 15)],           # cheek
        [(16, 9), (17, 10)],                      # temple
        [(4, 25), (5, 26), (5, 27), (4, 28)],     # left forearm
        [(6, 21), (7, 22), (8, 22), (9, 23)],     # chest
        [(17, 22), (17, 23), (16, 24)],           # right side
        [(19, 26), (19, 27)],                     # right arm
    ]
    for vi, v in enumerate(veins):
        for i, (x, y) in enumerate(v):
            col = TEAL_HI if (i + f + vi) % 3 == 0 else TEAL
            put(arr, x, y + dy, col)
    # the legs: two seams down the trousers (below the knee they follow the lifted leg)
    for x, y in ((9, 32), (9, 33), (10, 34), (15, 31), (15, 32), (16, 33)):
        lift = 0
        if y >= KNEE and ((f == 1 and x < 12) or (f == 3 and x >= 12)):
            lift = -3
        if p[y + lift, x, 3] == 255:
            put(arr, x, y + lift, TEAL if (x + f) % 2 else TEAL_LO)
    return keep_lanyard(arr, f)


MUTATIONS = [
    ("m-shadow", m_shadow),
    ("m-wings", m_wings),
    ("m-crystals", m_crystals),
    ("m-tentacle", m_tentacle),
    ("m-gills", m_gills),
    ("m-eyes", m_eyes),
    ("m-eye3", m_eye3),
    ("m-halo", m_halo),
    ("m-full", m_full),
]


def strip_of(fn):
    s = np.zeros((FH, FW * FRAMES, 4), np.uint8)
    for f in range(FRAMES):
        fr = fn(f, PLAYER_DY[f])
        assert fr.shape == (FH, FW, 4)
        s[:, f * FW:(f + 1) * FW] = fr
    return Image.fromarray(s, "RGBA")


# ---------------------------------------------------------------------------------------------
# Item icons, 12x13 (like props/icon-agenda.png): ink outline, light from the top left.
# ---------------------------------------------------------------------------------------------

PAL = {
    ".": None,
    "k": INK,
    "v": VOID, "m": VOID_MID, "d": VOID_DEEP, "l": VOID_LT,
    "t": TEAL, "T": TEAL_HI, "q": TEAL_LO,
    "g": SEA, "G": SEA_HI, "e": SEA_DK, "E": SEA_DP,
    "s": STAR, "o": SUCKER,
    "w": (0x8C, 0x93, 0xA3), "W": (0xC6, 0xCF, 0xD9), "p": (0xF4, 0xF1, 0xE8),
    "b": (0x4D, 0xA3, 0xFF), "B": (0x2B, 0x6C, 0xB0),
    "y": (0xF2, 0xD2, 0x4B), "Y": (0xFF, 0xEE, 0x66), "h": (0xFF, 0xF6, 0xA8), "u": (0xD4, 0xA7, 0x2C),
    "U": (0x9E, 0x73, 0x1A),
    "r": (0xF2, 0x6B, 0x3A), "R": (0xC2, 0x4A, 0x22),  # duck beak: red-orange, not the player's
}

ICONS = {
    # three violet tentacles waving up out of a small void pool, pale suckers
    "icon-tentakel.png": [
        "......k.....",
        ".k...klk....",
        "klk..kvk..k.",
        "kvk..kvmkklk",
        "kvmk.kvmkkvk",
        ".kvk.kvokvmk",
        ".kvokkvokvmk",
        ".kvvkkvvkvok",
        "..kvvkvokvmk",
        "..kvokvvkvmk",
        "kkkvvvvvvvmk",
        "kddmmmmmmmdk",
        ".kkkkkkkkkk.",
    ],
    # an upright third eye: ink lids, pale rim, teal iris with a highlight
    "icon-derde-oog.png": [
        "............",
        ".....kk.....",
        "...kkWWkk...",
        "..kWWTtWWk..",
        ".kWWTttqWWk.",
        ".kWTtkktqWk.",
        ".kWWttkqWWk.",
        "..kWWqqWWk..",
        "...kkWWkk...",
        ".....kk.....",
        "............",
        "............",
        "............",
    ],
    # a sea-green fin fan with violet rays over a strip of three dark gill slits
    "icon-kieuwen.png": [
        "kk..........",
        "kGkk........",
        "kGvGkk......",
        "kGgvGGkk....",
        "kGggvgGGkk..",
        "kGvggvggGGk.",
        "kGgvggvgggek",
        "kGggvggvgeek",
        "kgggggvgeeek",
        ".kgggggeeek.",
        "kGgEgEgEgek.",
        "kgeEeEeEeek.",
        ".kkkkkkkkk..",
    ],
    # a cluster of small teal eyes on a violet patch
    "icon-oogjes.png": [
        "...kkkk.....",
        "..kmmmmkkk..",
        ".kmkkmmmmmk.",
        ".kmTtmkkmmk.",
        "kmmkkmTtmmk.",
        "kmmmmmkkmmmk",
        "kmkkmmmmkkmk",
        "kmTtmkkmTtmk",
        ".kkkmTtmkkmk",
        ".kmmmkkmmmk.",
        "..kmmmmmmk..",
        "...kkkkkk...",
        "............",
    ],
    # a dark void ring with star pixels, seen tilted
    "icon-halo.png": [
        "............",
        "............",
        "...kkkkkk...",
        ".kkvvvvvmkk.",
        "kvvkkkkkkmdk",
        "kvk......kdk",
        "kmk......kdk",
        "kmdkkkkkkddk",
        ".kkdsddsdkk.",
        "...kkkkkk...",
        "....s.......",
        "..........s.",
        "............",
    ],
    # three teal crystal shards out of a rock
    "icon-kristal.png": [
        "......k.....",
        ".....kTk....",
        ".k...kTqk...",
        "kTk.kTtqk...",
        "kTqkkTtqk.k.",
        "kTtqkTtqkkTk",
        ".kTqkTtqkTqk",
        ".kTtqTtqTtqk",
        "..kTqTtqTqk.",
        ".kwwwwwwwwk.",
        "kWwwwwwwwwBk",
        "kwwwwwwwwBBk",
        ".kkkkkkkkkk.",
    ],
    # a dark shadow puddle with two teal eyes
    "icon-schaduw.png": [
        "............",
        "............",
        "............",
        "....kkkk....",
        "..kkddddkk..",
        ".kddddddddk.",
        "kddtddtddddk",
        "kddddddddddk",
        ".kddmdddddk.",
        "..kkdddmdk..",
        "....kkkkkk..",
        "............",
        "............",
    ],
    # a small leathery wing spread wide: violet bones fanning from the joint, sea-green membrane, scalloped edge
    "icon-vleugels.png": [
        "............",
        "............",
        "kk..........",
        "kvkk........",
        "kGvvkkk.....",
        "kGgvvvvkkk..",
        "kGgvgggvvvkk",
        "kGgvggvgggvk",
        "kgvggvggvgek",
        "kgvgevgevgek",
        ".kekkekkekk.",
        "..k..k..k...",
        "............",
    ],
    # a blank badge on its lanyard dissolving into tentacles below
    "icon-onboarding.png": [
        "..kk....kk..",
        "..kbk..kBk..",
        "...kbkkBk...",
        "...kkbBkk...",
        "..kppppppk..",
        "..kpwwwwpk..",
        "..kpppppWk..",
        "..kvpvWvvk..",
        "..kvkvkvmk..",
        ".kvkkvkkvk..",
        ".kvk.kvk.kvk",
        "..kv.kmk..k.",
        "...k..k.....",
    ],
    # a classic yellow rubber bath duck, side view, red-orange beak
    "icon-badeend.png": [
        "............",
        "....kkkk....",
        "...khYYyk...",
        "...kYkYyk...",
        "...kYYyrrk..",
        ".k..kyyRRk..",
        "kYk.kYyk....",
        "kYYkhYYYyk..",
        "kYYYYYYyyyk.",
        ".kYyyyyyyuk.",
        ".kuyyyyyuuk.",
        "..kuuuuuUk..",
        "...kkkkkk...",
    ],
}


def icon_image(rows):
    h, w = len(rows), len(rows[0])
    arr = np.zeros((h, w, 4), np.uint8)
    for y, r in enumerate(rows):
        assert len(r) == w, (r, w)
        for x, ch in enumerate(r):
            c = PAL[ch]
            if c:
                arr[y, x, :3] = c
                arr[y, x, 3] = 255
    return Image.fromarray(arr, "RGBA")


def check_colours(im, name):
    px = np.asarray(im)
    for c in FORBIDDEN:
        hit = ((px[..., :3] == c).all(2) & (px[..., 3] > 0)).sum()
        assert hit == 0, f"{name} uses a reserved colour {c}"


def preview_mutations(strips):
    """speler.png frame 0 at 4x: bare, with 1, 2, 4 and all mutations, and all + m-full."""
    order = [n for n, _ in MUTATIONS]
    sets = [
        [],
        ["m-tentacle"],
        ["m-tentacle", "m-eye3"],
        ["m-wings", "m-tentacle", "m-gills", "m-eye3"],
        [n for n in order if n != "m-full"],
        order,
    ]
    singles = [[n] for n in order]
    pf0 = Image.fromarray(PF[0], "RGBA")

    def fig(names, frame=0):
        im = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        pf = Image.fromarray(PF[frame], "RGBA")
        for n in order:
            if n in names and n in ("m-shadow", "m-wings"):
                im.alpha_composite(strips[n].crop((frame * FW, 0, (frame + 1) * FW, FH)))
        im.alpha_composite(pf)
        for n in order:
            if n in names and n not in ("m-shadow", "m-wings"):
                im.alpha_composite(strips[n].crop((frame * FW, 0, (frame + 1) * FW, FH)))
        return im

    pad = 6
    rows = [sets, singles]
    W = max(len(r) for r in rows) * (FW + pad) + pad
    H = len(rows) * (FH + pad) + pad + (FH + pad)
    can = Image.new("RGBA", (W, H), (59, 69, 88, 255))
    for ri, r in enumerate(rows):
        for ci, names in enumerate(r):
            can.alpha_composite(fig(names), (pad + ci * (FW + pad), pad + ri * (FH + pad)))
    # last row: all mutations + m-full, the four walk frames
    for k in range(FRAMES):
        can.alpha_composite(fig(order, k), (pad + k * (FW + pad), pad + 2 * (FH + pad)))
    del pf0
    can = can.resize((W * 4, H * 4), Image.Resampling.NEAREST)
    DOCS.mkdir(parents=True, exist_ok=True)
    can.save(DOCS / "mutations.png", optimize=True)
    print("wrote", DOCS / "mutations.png", can.size)


def preview_icons(icons):
    pad = 3
    W = len(icons) * (13 + pad) + pad
    can = Image.new("RGBA", (W, 13 + 2 * pad), (59, 69, 88, 255))
    for i, im in enumerate(icons):
        can.alpha_composite(im, (pad + i * (13 + pad), pad))
    can = can.resize((can.width * 6, can.height * 6), Image.Resampling.NEAREST)
    can.save(DOCS / "icons.png", optimize=True)
    print("wrote", DOCS / "icons.png", can.size)


def main():
    strips = {}
    for name, fn in MUTATIONS:
        s = strip_of(fn)
        check_colours(s, name)
        s.save(THEME / "wear" / f"{name}.png", optimize=True)
        strips[name] = s
        print("wrote", f"wear/{name}.png", s.size)
    icons = []
    for name, rows in ICONS.items():
        im = icon_image(rows)
        check_colours(im, name)
        im.save(THEME / "props" / name, optimize=True)
        icons.append(im)
        print("wrote", f"props/{name}", im.size)
    preview_mutations(strips)
    preview_icons(icons)


if __name__ == "__main__":
    main()
