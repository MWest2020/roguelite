#!/usr/bin/env python3
"""Style preview C, "bright cartoon": every asset of art/style-previews/CONTRACT.md.

Run:  cd /tmp && uv run --quiet --with pillow --with numpy python <this file>

Everything is drawn from primitives at half resolution (a 30x42 character cell, a 240x135 room)
and doubled with nearest neighbour, so one drawn pixel is a 2x2 block and the 1 px ink outline
becomes the 2 px outline of the direction. No randomness: the same run gives the same bytes.
Writes preview/styles/c/* and art/style-previews/c/check.png. No text in any image.
"""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / "preview" / "styles" / "c"

# ------------------------------------------------------------------ palette
INK = (58, 40, 52)
PAPER = (252, 246, 232)
TEAL, TEAL_HI, TEAL_LO, GLOW = (45, 226, 196), (214, 255, 246), (20, 150, 142), (170, 246, 232)
PINK = (255, 64, 136)
FLOOR, FLOOR2, FLOOR_SUN = (220, 206, 190), (208, 193, 177), (236, 224, 200)
DUSK = ((140, 132, 208), (206, 150, 196), (250, 166, 150), (255, 204, 124))
HUD_BG, HUD_SLOT = (104, 158, 150), (190, 226, 214)
TELL = (255, 72, 140)
WALL, WALL_LO, WALL_TOP = (190, 226, 214), (168, 210, 198), (150, 196, 184)
CREAM = (244, 238, 222)
WOOD, WOOD_HI, WOOD_LO = (232, 178, 112), (250, 208, 150), (190, 134, 82)
SKY, SKY_HI = (170, 220, 246), (226, 244, 252)
RED, RED_HI = (240, 78, 84), (255, 170, 160)
AMBER, AMBER_HI, BOLT = (255, 200, 60), (255, 238, 160), (120, 62, 16)
OVER, OVER_HI = (132, 120, 172), (176, 166, 206)
HOLLOW = (232, 216, 190)
COFFEE, COFFEE_HI = (124, 68, 38), (250, 222, 180)
BALL, BALL_HI = (255, 196, 30), (255, 240, 150)
BLUSH = (255, 150, 140)
TONGUE = (240, 110, 120)
SWEAT = (140, 210, 244)
METAL = (150, 156, 176)

CW, CH = 30, 42              # the drawn cell; the game cell is 60x84
S, OX, OY = 80, 40, 62       # scratch canvas and the feet origin on it
YY, XX = np.mgrid[0:S, 0:S]
WARN = []


def rgba(c, a=255):
    return (*c, a)


def outline(im, col=INK):
    """A 1 px (4-neighbour) ink line round everything opaque."""
    a = np.array(im)
    m = a[..., 3] > 0
    nb = np.zeros_like(m)
    nb[1:] |= m[:-1]
    nb[:-1] |= m[1:]
    nb[:, 1:] |= m[:, :-1]
    nb[:, :-1] |= m[:, 1:]
    a[nb & ~m] = rgba(col)
    return Image.fromarray(a)


def x2(im):
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


class Lay:
    """A transparent layer in puppet coordinates: (0, 0) is the ground between the feet,
    y grows downward, so everything above the ground is negative."""

    def __init__(self):
        self.im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def rect(self, x0, y0, x1, y1, col):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        self.d.rectangle((OX + x0, OY + y0, OX + x1, OY + y1), fill=col)

    def px(self, x, y, col):
        self.d.point((OX + x, OY + y), fill=col)

    def pts(self, pts, col):
        for x, y in pts:
            self.px(x, y, col)

    def line(self, pts, col, w=1):
        self.d.line([(OX + x, OY + y) for x, y in pts], fill=col, width=w)

    def ell(self, x0, y0, x1, y1, col):
        self.d.ellipse((OX + x0, OY + y0, OX + x1, OY + y1), fill=col)

    def poly(self, pts, col):
        self.d.polygon([(OX + x, OY + y) for x, y in pts], fill=col)

    def limb(self, pts, col):
        """A 3 px thick limb through the points (square joints, so it stays chunky)."""
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(abs(xb - xa), abs(yb - ya), 1)
            for i in range(n + 1):
                x = round(xa + (xb - xa) * i / n)
                y = round(ya + (yb - ya) * i / n)
                self.rect(x - 1, y - 1, x + 1, y + 1, col)


# ------------------------------------------------------------------ the cast
CAST = dict(
    mike=dict(skin=(250, 206, 168), skin_lo=(228, 170, 136), hair=(255, 140, 32), shirt=(58, 132, 196),
              shirt_hi=(120, 184, 236), sleeve="short", pants=(52, 62, 96), shoe=(244, 241, 232),
              possessed=False, blush=True),
    klant=dict(skin=(246, 196, 166), skin_lo=(222, 160, 136), hair=(206, 206, 214), shirt=(210, 178, 116),
               shirt_hi=(234, 208, 158), shirt_lo=(168, 134, 84), pants=(120, 86, 60), shoe=(84, 60, 56),
               coat=2, mouth_dy=1, glasses=True),
    stagiair=dict(skin=(196, 136, 96), skin_lo=(166, 106, 74), hair=(70, 48, 44), shirt=(252, 208, 84),
                  shirt_hi=(255, 232, 150), shirt_lo=(226, 172, 56), pants=(84, 116, 168), shoe=(244, 241, 232),
                  cap=(238, 96, 80), cap_lo=(196, 62, 62), blush=True),
    pm=dict(skin=(240, 190, 156), skin_lo=(214, 156, 128), hair=(96, 56, 48), hair_hi=(138, 86, 66),
            shirt=(96, 86, 156), shirt_hi=(134, 124, 196), shirt_lo=(70, 62, 122), pants=(60, 54, 96),
            shoe=(70, 52, 60), lips=(214, 84, 96)),
)

HANG_B, HANG_F = [(-1, 4), (-1, 7)], [(1, 4), (1, 7)]
DEFAULT = dict(bob=0, lean=0, hipx=0, th=9, tw=5, head=(0, 0), feet=((-3, 0), (3, 0)),
               arm_b=HANG_B, arm_f=HANG_F, b_front=False, f_behind=False, hand_b="fist", hand_f="fist",
               eyes="open", brows=None, mouth="smile", gaze=0, puff=False, possessed=None,
               ball=None, watch=False, tray=None, clip=None, clip_back=False, ticket=None,
               cap_off=False, askew=False, fx=())


# ------------------------------------------------------------------ small things (also used as effects)
def fx_layer(kind, x, y, arg=0):
    """One effect or loose object as an outlined layer (or None when it has no outline)."""
    L = Lay()
    ol = True
    if kind == "sweat":
        L.rect(x, y, x + 1, y + 1, SWEAT)
        L.px(x + arg, y - 1, SWEAT)
    elif kind == "dust":
        L.ell(x - 2, y - 2, x + 2, y + 1, PAPER)
        L.ell(x + 1, y - 1, x + 3, y + 1, PAPER)
    elif kind == "puff":
        L.ell(x - 1, y - 1, x + 2, y + 1, PAPER)
    elif kind == "star":
        L.rect(x - 1, y, x + 1, y, BALL)
        L.rect(x, y - 1, x, y + 1, BALL)
        L.px(x, y, BALL_HI)
    elif kind == "drop":
        L.rect(x, y, x + 1, y + 1, COFFEE)
        L.px(x, y, COFFEE_HI)
    elif kind == "bigdrop":
        L.rect(x, y, x + 2, y + 1, COFFEE)
        L.rect(x + 1, y - 1, x + 1, y + 2, COFFEE)
        L.px(x, y, COFFEE_HI)
    elif kind == "cup":
        cup(L, x, y, arg)
    elif kind == "cap":
        L.ell(x - 4, y - 3, x + 3, y + 3, CAST["stagiair"]["cap"])
        L.rect(x - 5, y + 1, x + 5, y + 6, (0, 0, 0, 0))
        L.rect(x + 2, y, x + 7, y + 1, CAST["stagiair"]["cap_lo"])
        L.px(x - 1, y - 3, PAPER)
    elif kind == "paper":
        L.rect(x, y, x + 3, y + 4, PAPER)
        L.rect(x + 1, y + 1, x + 2, y + 1, METAL)
        L.rect(x + 1, y + 3, x + 2, y + 3, METAL)
    elif kind == "clipboard":
        clipboard(L, x, y)
    elif kind == "ticket":
        ticket(L, x, y)
    elif kind == "squig":   # a wobbling "huh" line over a confused head, never a glyph
        ol = False
        pass
    elif kind == "huh":     # two thought bubbles drifting up from a confused head
        L.px(x, y, PAPER)
        L.rect(x + 1, y - 4 - arg % 2, x + 2, y - 3 - arg % 2, PAPER)
    elif kind == "ticks":   # short strain marks
        ol = False
        for dx, dy, ex, ey in ((-11, -3, -13, -4), (11, -3, 13, -4), (-10, -8, -12, -10), (10, -8, 12, -10)):
            L.line([(x + dx, y + dy), (x + ex, y + ey)], INK)
    elif kind == "whoosh":  # motion lines behind a fast move
        ol = False
        for i, (dy, n) in enumerate(((0, 4), (4, 2), (8, 3))):
            L.rect(x - n, y + dy, x, y + dy, PAPER)
    elif kind == "spark":
        ol = False
        L.rect(x - 2, y, x + 2, y, PAPER)
        L.rect(x, y - 2, x, y + 2, PAPER)
    elif kind == "strand":  # a loose lock of hair
        ol = False
        L.line([(x, y), (x + 1, y + 2), (x + 1, y + 4)], CAST["pm"]["hair"])
    return outline(L.im) if ol else L.im


def cup(L, x, y, tip=0):
    """A paper coffee cup, 3x4, bottom-left at (x, y); tip 1 lies on its side."""
    if tip:
        L.rect(x, y - 2, x + 3, y, PAPER)
        L.rect(x + 3, y - 2, x + 3, y, COFFEE)
        L.rect(x + 1, y - 2, x + 1, y, (226, 160, 96))
    else:
        L.rect(x, y - 3, x + 2, y, PAPER)
        L.rect(x, y - 3, x + 2, y - 3, COFFEE)
        L.rect(x, y - 1, x + 2, y - 1, (226, 160, 96))


def clipboard(L, x, y):
    """7x9 around (x, y): a wooden board, a sheet, a metal clip."""
    L.rect(x - 3, y - 4, x + 3, y + 4, WOOD_LO)
    L.rect(x - 2, y - 3, x + 2, y + 3, PAPER)
    L.rect(x - 1, y - 1, x + 1, y - 1, METAL)
    L.rect(x - 1, y + 1, x + 1, y + 1, METAL)
    L.rect(x - 1, y - 5, x + 1, y - 4, METAL)


def ticket(L, x, y):
    L.rect(x - 2, y - 1, x + 2, y + 1, PINK)
    L.rect(x - 1, y, x + 1, y, PAPER)


def tray(L, x, y, kind):
    """The intern's cardboard carrier, centred on (x, y) = the top of the board."""
    card, card_lo = (204, 156, 104), (170, 122, 78)
    if kind == "vert":      # empty, hanging from one hand
        L.rect(x - 1, y, x + 1, y + 6, card)
        L.px(x, y + 2, card_lo)
        L.px(x, y + 4, card_lo)
        return
    if kind in ("tilt", "tiltfull"):
        for i in range(11):
            L.rect(x - 5 + i, y + 2 - i // 2, x - 5 + i, y + 3 - i // 2, card if i % 4 else card_lo)
        if kind == "tiltfull":
            cup(L, x - 4, y + 1)
            cup(L, x + 1, y - 2)
        return
    L.rect(x - 5, y, x + 5, y + 1, card)
    L.rect(x - 5, y + 1, x + 5, y + 1, card_lo)
    if kind == "full":
        for cx in (-5, -1, 3):
            cup(L, x + cx, y - 1)
    elif kind == "hop":
        for cx, dy in ((-5, -2), (-1, -3), (3, -2)):
            cup(L, x + cx, y + dy)


# ------------------------------------------------------------------ the face
def face(L, c, P, hx, hy):
    possessed = c.get("possessed", True) if P["possessed"] is None else P["possessed"]
    eyes, brows, mouth, g = P["eyes"], P["brows"], P["mouth"], P["gaze"]
    skin, lo = c["skin"], c["skin_lo"]
    glasses = c.get("glasses")
    y0 = hy - 1
    if c.get("blush") or P["puff"]:
        L.rect(hx - 6, hy + 3, hx - 5, hy + 3 + P["puff"], BLUSH)
        L.rect(hx + 7 - P["puff"], hy + 3, hx + 7, hy + 3 + P["puff"], BLUSH)
    if not glasses:
        L.px(hx + 1, hy + 3, lo)
    for k, x0 in enumerate((hx - 3, hx + 3)):
        ay = 1 if (P["askew"] and k == 1) else 0
        if glasses:
            L.rect(x0 - 1, y0 - 1 + ay, x0 + 3, y0 + 4 + ay, INK)
            lens = TEAL if possessed else (226, 240, 248)
            L.rect(x0, y0 + ay, x0 + 2, y0 + 3 + ay, lens)
        elif possessed and eyes in ("open", "down", "tired"):
            L.rect(x0 - 1, y0, x0 + 3, y0 + 3, GLOW)
            L.rect(x0, y0 - 1, x0 + 2, y0 + 4, GLOW)
        yy = y0 + ay
        if eyes == "open":
            if possessed:
                L.rect(x0, yy, x0 + 2, yy + 3, TEAL)
                L.px(x0, yy, TEAL_HI)
                L.px(x0 + 1, yy, TEAL_HI)
                L.px(x0 + 2, yy + 3, TEAL_LO)
            elif glasses:
                L.rect(x0 + 1 + g, yy + 1, x0 + 1 + g, yy + 2, INK)
            else:
                L.rect(x0, yy, x0 + 2, yy + 3, INK)
                L.px(x0, yy, PAPER)
        elif eyes == "dot":      # the freed colleague: wide white eyes, small pupils
            if not glasses:
                L.rect(x0, yy, x0 + 2, yy + 3, PAPER)
            L.rect(x0 + 1 + g, yy + 1, x0 + 1 + g, yy + 2, INK)
        elif eyes == "down":
            if possessed:
                L.rect(x0, yy + 1, x0 + 2, yy + 3, TEAL)
                L.px(x0, yy + 1, TEAL_HI)
                L.rect(x0, yy, x0 + 2, yy, lo if not glasses else TEAL_LO)
            else:
                L.rect(x0, yy + 2, x0 + 2, yy + 3, INK)
        elif eyes == "tired":
            L.rect(x0, yy, x0 + 2, yy + 1, lo if not glasses else (226, 240, 248))
            L.rect(x0, yy + 1, x0 + 2, yy + 1, INK)
            L.rect(x0, yy + 2, x0 + 2, yy + 3, TEAL if possessed else INK)
        elif eyes == "blink":
            if glasses:
                L.rect(x0, yy, x0 + 2, yy + 3, (226, 240, 248) if not possessed else TEAL_LO)
            elif possessed:
                L.rect(x0 - 1, yy + 1, x0 + 3, yy + 3, GLOW)
            L.rect(x0, yy + 2, x0 + 2, yy + 2, INK)
        elif eyes == "happy":
            L.pts([(x0, yy + 2), (x0 + 1, yy + 1), (x0 + 2, yy + 2)], INK)
            if possessed:
                L.pts([(x0, yy + 1), (x0 + 1, yy), (x0 + 2, yy + 1)], TEAL)
        elif eyes == "squint":
            if glasses:
                L.rect(x0, yy, x0 + 2, yy + 3, (226, 240, 248))
            L.pts([(x0, yy), (x0 + 2, yy), (x0 + 1, yy + 1), (x0, yy + 2), (x0 + 2, yy + 2)], INK)
    if glasses:
        L.px(hx, y0 + 1, INK)
        L.px(hx + 1, y0 + 1, INK)
        L.rect(hx - 8, y0, hx - 5, y0, INK)
    by = hy - 4 - (1 if glasses else 0)
    lx, rx = hx - 3, hx + 3
    if brows == "angry":
        L.pts([(lx - 1, by), (lx, by), (lx + 1, by + 1), (lx + 2, by + 1)], INK)
        L.pts([(rx, by + 1), (rx + 1, by + 1), (rx + 2, by), (rx + 3, by)], INK)
    elif brows == "worry":
        L.pts([(lx - 1, by + 1), (lx, by + 1), (lx + 1, by), (lx + 2, by)], INK)
        L.pts([(rx, by), (rx + 1, by), (rx + 2, by + 1), (rx + 3, by + 1)], INK)
    elif brows == "up":
        L.rect(lx, by, lx + 2, by, INK)
        L.rect(rx, by, rx + 2, by, INK)
    elif brows == "uneven":
        L.rect(lx, by + 1, lx + 2, by + 1, INK)
        L.pts([(rx, by), (rx + 1, by - 1), (rx + 2, by - 1)], INK)
    my = hy + 5 + c.get("mouth_dy", 0)
    lips = c.get("lips", INK)
    if mouth == "smile":
        L.pts([(hx - 1, my - 1), (hx, my), (hx + 1, my), (hx + 2, my), (hx + 3, my - 1)], lips)
    elif mouth == "flat":
        L.rect(hx, my, hx + 2, my, lips)
    elif mouth == "frown":
        L.pts([(hx - 1, my + 1), (hx, my), (hx + 1, my), (hx + 2, my), (hx + 3, my + 1)], lips)
    elif mouth == "wavy":
        L.pts([(hx - 1, my), (hx, my - 1), (hx + 1, my), (hx + 2, my - 1), (hx + 3, my)], lips)
    elif mouth == "o":
        L.rect(hx, my - 1, hx + 1, my, INK)
    elif mouth == "grin":
        L.rect(hx - 1, my - 1, hx + 3, my, INK)
        L.rect(hx, my - 1, hx + 2, my - 1, PAPER)
        L.px(hx - 2, my - 2, INK)
        L.px(hx + 4, my - 2, INK)
    elif mouth == "shout":
        L.rect(hx - 1, my - 2, hx + 3, my + 1, INK)
        L.rect(hx, my - 2 + c.get('mouth_dy', 0), hx + 2, my - 2 + c.get('mouth_dy', 0), PAPER)
        L.rect(hx, my + 1, hx + 2, my + 1, TONGUE)
    elif mouth == "grit":
        L.rect(hx - 2, my - 2, hx + 4, my + 1, INK)
        L.rect(hx - 1, my - 1, hx + 3, my, PAPER)
        L.px(hx + 1, my - 1, INK)
        L.px(hx + 1, my, INK)
    elif mouth == "pant":
        L.rect(hx, my - 1, hx + 2, my, INK)
        L.rect(hx + 1, my, hx + 2, my + 1, TONGUE)
    elif mouth == "puff":
        L.px(hx + 1, my, INK)
        L.px(hx + 2, my, INK)
    elif mouth == "skew":
        L.pts([(hx, my), (hx + 1, my), (hx + 2, my - 1)], lips)
    if c.get("mouth_dy"):   # the Customer's moustache, over the mouth
        L.rect(hx - 2, my - 2, hx + 4, my - 2, c["hair"])
        L.rect(hx - 3, my - 1, hx - 1, my - 1, c["hair"])
        L.rect(hx + 3, my - 1, hx + 5, my - 1, c["hair"])


def head_layer(name, c, P, hx, hy):
    L = Lay()
    L.ell(hx - 9, hy - 8, hx + 8, hy + 7, c["skin"])
    if P["puff"]:
        L.ell(hx - 10, hy - 2, hx + 9, hy + 7, c["skin"])
    a = np.array(L.im)
    m = a[..., 3] > 0
    X, Y = XX - OX - hx, YY - OY - hy

    def paint(cond, col):
        a[m & cond] = rgba(col)

    if name == "mike":
        paint((Y <= -4) | ((X <= -6) & (Y <= 1)) | ((X >= 7) & (Y <= -1)), c["hair"])
        paint((Y == -3) & (X >= -4) & (X % 3 == 0), c["hair"])
    elif name == "klant":
        paint((X <= -6) & (Y >= -3) & (Y <= 3), c["hair"])
        paint((X >= 7) & (Y >= -2) & (Y <= 2), c["hair"])
        paint((Y <= -7) & (X >= -3) & (X <= 1), (255, 226, 204))   # the shine on a bald head
    elif name == "stagiair":
        paint((X <= -6) & (Y <= 3), c["hair"])
        paint((X <= -8) & (Y <= 5), c["hair"])
        if P["cap_off"]:
            paint(Y <= -4, c["hair"])
        else:
            paint(Y <= -3, c["cap"])
    elif name == "pm":
        paint((Y <= -5) | ((X <= -1) & (Y <= -3)) | ((X <= -6) & (Y <= 6)) | ((X >= 7) & (Y <= 1)), c["hair"])
        paint((Y == -6) & (X >= -4) & (X <= 0), c["hair_hi"])
    L.im = Image.fromarray(a)
    L.d = ImageDraw.Draw(L.im)
    if name == "mike":
        for i, sx in enumerate((-8, -4, 0, 4)):
            L.poly([(hx + sx, hy - 7), (hx + sx + 2 + (i == 3), hy - 11 + (i % 2)), (hx + sx + 4, hy - 7)], c["hair"])
        band = (52, 56, 76)
        L.d.arc((OX + hx - 10, OY + hy - 9, OX + hx + 6, OY + hy + 8), 182, 290, fill=band, width=1)
        L.rect(hx - 10, hy - 2, hx - 8, hy + 3, band)
        L.px(hx - 9, hy, METAL)
        L.px(hx - 9, hy + 1, METAL)
        L.line([(hx - 9, hy + 4), (hx - 7, hy + 6), (hx - 4, hy + 6)], band)
        L.rect(hx - 4, hy + 5, hx - 3, hy + 6, band)
    elif name == "klant":
        L.rect(hx - 10, hy - 2, hx - 10, hy + 1, c["hair"])
        L.px(hx - 10, hy + 3, c["hair"])
        L.pts([(hx - 2, hy - 9), (hx - 3, hy - 10)], c["hair"])
    elif name == "stagiair" and not P["cap_off"]:
        L.ell(hx - 8, hy - 11, hx + 7, hy - 1, c["cap"])
        L.rect(hx - 9, hy - 3, hx + 8, hy + 2, (0, 0, 0, 0))
        a = np.array(L.im)
        a[(~(a[..., 3] > 0)) & m & (Y >= -3) & (Y <= 2)] = rgba(c["skin"])
        a[m & (X <= -6) & (Y >= -3) & (Y <= 3)] = rgba(c["hair"])
        L.im = Image.fromarray(a)
        L.d = ImageDraw.Draw(L.im)
        L.rect(hx - 8, hy - 4, hx + 7, hy - 4, c["cap_lo"])
        L.rect(hx + 3, hy - 4, hx + 11, hy - 3, c["cap_lo"])
        L.rect(hx - 1, hy - 12, hx, hy - 12, PAPER)
    elif name == "stagiair":
        for sx in (-6, -2, 2):
            L.ell(hx + sx - 2, hy - 11, hx + sx + 3, hy - 6, c["hair"])
    elif name == "pm":
        L.ell(hx - 9, hy - 13, hx - 2, hy - 6, c["hair"])
        L.px(hx - 7, hy - 11, c["hair_hi"])
        L.px(hx - 9, hy + 2, AMBER)   # an earring
    face(L, c, P, hx, hy)
    return outline(L.im)


def torso_layer(name, c, P, shx, shy, hipx, hipy):
    L = Lay()
    tw, th, ext = P["tw"], P["th"], c.get("coat", 0)
    flare = 1 if ext else 0
    L.poly([(shx - tw + 1, shy), (shx + tw - 1, shy), (shx + tw, shy + 1), (hipx + tw + flare, hipy + ext),
            (hipx - tw - flare, hipy + ext), (shx - tw, shy + 1)], c["shirt"])

    def tp(u, v):
        return (round(shx + (hipx - shx) * v / th) + u, shy + v)

    if name == "mike":
        L.pts([tp(-2, 0), tp(-2, 1), tp(-1, 2), tp(3, 0), tp(3, 1), tp(2, 2)], c["shirt_hi"])
        L.pts([tp(-1, 3), tp(0, 4), tp(1, 4), tp(2, 3), tp(0, 5), tp(1, 5)], AMBER)
        x, y = tp(0, 6)
        L.rect(x, y, x + 1, y + 1, PAPER)
        L.px(x, y, c["shirt_hi"])
        for u in range(-tw + 1, tw):
            L.px(*tp(u, th - 1), c["pants"])
    elif name == "klant":
        for v in range(2, th + ext + 1):
            L.px(*tp(1, v), c["shirt_lo"])
        for u in range(-tw, tw + 1):
            L.px(*tp(u, th - 3), c["shirt_lo"])
        x, y = tp(1, th - 3)
        L.rect(x, y, x + 1, y, AMBER)
        L.pts([tp(-1, 0), tp(0, 1), tp(2, 1), tp(3, 0), tp(-2, 0), tp(4, 0)], c["shirt_hi"])
        L.pts([tp(1, 0), tp(1, 1)], (196, 70, 70))
        L.px(*tp(3, 5), c["shirt_lo"])
        L.px(*tp(3, 8), c["shirt_lo"])
    elif name == "stagiair":
        L.pts([tp(0, 1), tp(0, 2), tp(0, 3), tp(2, 1), tp(2, 2)], PAPER)
        for u in range(-2, 4):
            L.px(*tp(u, th - 4), c["shirt_lo"])
        for u in range(-tw + 1, tw):
            L.px(*tp(u, th - 1), c["shirt_lo"])
    elif name == "pm":
        for v in range(0, 6):
            for u in range(-1 + v // 2, 3 - v // 2 + 1):
                L.px(*tp(u, v), PAPER)
        L.pts([tp(-1, 0), tp(0, 2), tp(0, 3), tp(3, 0), tp(2, 2)], (226, 70, 80))
        x, y = tp(1, 4)
        L.rect(x, y, x + 1, y + 1, AMBER)
        L.px(*tp(1, 8), c["shirt_hi"])
        L.px(*tp(-3, 6), c["shirt_hi"])
    return outline(L.im)


def arm_layer(c, pts, shoulder, hand="fist", extra=None):
    L = Lay()
    sx, sy = shoulder
    p = [(sx, sy)] + [(sx + x, sy + y) for x, y in pts]
    if c.get("sleeve") == "short":
        L.limb(p[1:], c["skin"])
        L.limb(p[:2], c["shirt"])
    else:
        L.limb(p, c["shirt"])
    hx, hy = p[-1]
    L.rect(hx - 1, hy - 1, hx + 1, hy + 1, c["skin"])
    if hand == "point":
        L.rect(hx + 2, hy, hx + 3, hy, c["skin"])
    elif hand == "open":
        L.rect(hx + 2, hy - 1, hx + 2, hy + 1, c["skin"])
    elif hand == "tap":
        L.rect(hx - 1, hy + 2, hx - 1, hy + 2, c["skin"])
    if extra:
        extra(L, hx, hy)
    return outline(L.im)


def puppet(name, pose, tag=""):
    """One 30x42 frame of a character in a pose (see DEFAULT for the knobs)."""
    c = CAST[name]
    P = dict(DEFAULT)
    P.update(pose)
    tw, th = P["tw"], P["th"]
    hipx, hipy = P["hipx"], -7 + P["bob"]
    shx, shy = hipx + P["lean"], hipy - th
    hx, hy = shx + P["head"][0], shy - 6 + P["head"][1]
    sb, sf = (shx - tw + 1, shy + 2), (shx + tw - 1, shy + 2)
    layers = []

    def watch(L, x, y):   # on the wrist of the back arm: a white face on a dark strap
        L.rect(x - 3, y - 1, x - 2, y + 1, INK)
        L.rect(x - 3, y, x - 2, y, PAPER)

    back = arm_layer(c, P["arm_b"], sb, P["hand_b"], watch if P["watch"] else None)
    front = arm_layer(c, P["arm_f"], sf, P["hand_f"])
    hb = (sb[0] + P["arm_b"][-1][0], sb[1] + P["arm_b"][-1][1])
    hf = (sf[0] + P["arm_f"][-1][0], sf[1] + P["arm_f"][-1][1])

    def clip_layer():
        L = Lay()
        clipboard(L, shx + P["clip"][0], shy + P["clip"][1])
        return outline(L.im)

    if not P["b_front"]:
        layers.append(back)
    if P["clip"] and P["clip_back"]:
        layers.append(clip_layer())
    legs = Lay()
    for side, (fx, lift) in zip((-1, 1), P["feet"]):
        legs.limb([(hipx + side * 2, hipy - 1), (fx, -4 - lift)], c["pants"])
    shoes = Lay()
    for fx, lift in P["feet"]:
        shoes.rect(fx - 2, -2 - lift, fx + 2, -1 - lift, c["shoe"])
        shoes.rect(fx - 2, -1 - lift, fx + 2, -1 - lift, INK if c["shoe"][0] > 200 else c["shoe"])
    layers += [outline(legs.im), outline(shoes.im), torso_layer(name, c, P, shx, shy, hipx, hipy)]
    if P["f_behind"]:
        layers.append(front)
    if P["b_front"] == "behind_head":
        layers.append(back)
    layers.append(head_layer(name, c, P, hx, hy))
    if P["clip"] and not P["clip_back"]:
        layers.append(clip_layer())
    if P["b_front"] is True:
        layers.append(back)
    if not P["f_behind"]:
        layers.append(front)
    if P["tray"]:
        L = Lay()
        tray(L, shx + P["tray"][0], shy + P["tray"][1], P["tray"][2])
        layers.append(outline(L.im))
    if P["ball"]:
        layers.append(ball_layer(hb[0] + P["ball"][0], hb[1] + P["ball"][1]))
    if P["ticket"]:
        L = Lay()
        ticket(L, hf[0] + P["ticket"][0], hf[1] + P["ticket"][1])
        layers.append(outline(L.im))
    for f in P["fx"]:
        kind, fx_, fy_ = f[:3]
        if f[-1] == "head":     # placed relative to the head centre
            layers.append(fx_layer(kind, hx + fx_, hy + fy_, f[3] if len(f) > 4 else 0))
        else:
            layers.append(fx_layer(kind, fx_, fy_, f[3] if len(f) > 3 else 0))
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for lay in layers:
        im.alpha_composite(lay)
    if P.get("tell"):       # the held wind-up frame: a bright contour outside the ink line
        im = outline(im, TELL)
        im.paste((0, 0, 0, 0), (0, OY + 1, S, S))   # never below the feet
    box = (OX - CW // 2, OY - CH + 1, OX + CW // 2, OY + 1)
    cell = im.crop(box)
    full = np.array(im)[..., 3] > 0
    if full.sum() != (np.array(cell)[..., 3] > 0).sum():
        ys, xs = np.nonzero(full)
        WARN.append(f"{name} {tag}: clipped (x {xs.min() - OX}..{xs.max() - OX}, y {ys.min() - OY}..{ys.max() - OY})")
    return cell


def ball_layer(x, y):
    L = Lay()
    L.rect(x, y, x + 3, y + 3, BALL)
    L.px(x, y, BALL_HI)
    return outline(L.im)


# ------------------------------------------------------------------ poses
def gait(i, s=3, lift=2, bob=1):
    return [dict(feet=((-s, 0), (s, 0)), bob=bob), dict(feet=((1, lift), (-1, 0)), bob=0),
            dict(feet=((s, 0), (-s, 0)), bob=bob), dict(feet=((-1, 0), (1, lift)), bob=0)][i]


SWING = [dict(arm_b=[(1, 4), (3, 7)], arm_f=[(0, 4), (-2, 7)]), {},
         dict(arm_b=[(-2, 4), (-4, 7)], arm_f=[(2, 4), (4, 7)]), {}]


def mike_rows():
    idle = [dict(), dict(bob=1), dict(), dict(eyes="blink")]
    walk = [dict(gait(i), **SWING[i]) for i in range(4)]
    throw = [dict(hipx=2, lean=-2, feet=((-3, 0), (5, 0)), arm_b=[(-4, 0), (-8, -2)], ball=(-2, -4),
                  arm_f=[(3, 2), (6, 1)], hand_f="open", mouth="grin", brows="up"),
             dict(lean=2, hipx=-1, bob=1, feet=((-5, 1), (4, 0)), b_front=True, arm_b=[(6, 0), (11, -2)],
                  hand_b="open", arm_f=[(-1, 4), (-4, 6)], mouth="shout",
                  fx=(("whoosh", -6, -20),))]
    return [idle, walk, throw]


RECOVER = dict(hipx=-2, lean=5, bob=1, head=(0, 4), feet=((-5, 0), (0, 0)), arm_b=[(0, 4), (0, 8)],
               arm_f=[(0, 4), (0, 8)], f_behind=True, eyes="tired", brows="worry", mouth="pant")
FREED = [dict(gait(i, 3, 2, 1), possessed=False, eyes="dot", gaze=(1, 1, -1, -1)[i], mouth="skew",
              fx=(("huh", 8, -9, i, "head"),)) for i in range(4)]


def klant_rows():
    mad = dict(brows="angry", mouth="frown", watch=True, b_front=True, arm_b=[(1, 4), (4, 4)])
    tap_dn = dict(arm_f=[(1, 2), (-6, 1)], hand_f="tap")
    tap_up = dict(arm_f=[(1, 1), (-5, -1)], hand_f="tap")
    idle = [dict(mad, **tap_dn, eyes="down", head=(0, 1)),
            dict(mad, **tap_up, eyes="blink", head=(0, 1), bob=1),
            dict(mad, **tap_dn, eyes="down", head=(0, 1)),
            dict(mad, **tap_up, arm_b=[(1, 3), (5, 2)], mouth="shout", feet=((-3, 0), (4, 1)),
                 fx=(("puff", -8, -9, "head"),))]
    fists = [dict(arm_b=[(1, 3), (3, 5)], arm_f=[(-1, 3), (-1, 6)]), dict(arm_b=[(-1, 3), (0, 6)], arm_f=[(1, 3), (2, 6)]),
             dict(arm_b=[(-2, 3), (-2, 6)], arm_f=[(2, 3), (4, 5)]), dict(arm_b=[(-1, 3), (0, 6)], arm_f=[(1, 3), (2, 6)])]
    walk = [dict(gait(i, 4, 4, 2), **fists[i], lean=1, brows="angry",
                 mouth="shout" if i % 2 == 0 else "frown",
                 fx=((("dust", 8, -2),) if i == 0 else (("dust", -8, -2),) if i == 2 else ()))
            for i in range(4)]
    windup = [dict(lean=-2, feet=((-3, 0), (5, 0)), arm_b=[(-3, 2), (-4, 5)], arm_f=[(-1, 3), (-3, 5)],
                   brows="angry", mouth="grit"),
              dict(lean=-3, bob=2, th=8, feet=((-5, 0), (6, 0)), arm_b=[(-3, 1), (-5, 3)],
                   arm_f=[(-2, 3), (0, 5)], brows="angry", mouth="grit", head=(0, -1),
                   fx=(("dust", -10, -2), ("puff", 8, -7, "head"), ("puff", 10, -3, "head")))]
    strike = [dict(hipx=-2, lean=6, bob=2, head=(1, 2), feet=((-8, 2), (3, 0)), arm_b=[(-3, 1), (-6, 0)],
                   arm_f=[(-2, 3), (-5, 3)], brows="angry", mouth="shout", fx=(("whoosh", -9, -16),)),
              dict(hipx=-2, lean=7, bob=3, head=(0, 3), feet=((-8, 4), (4, 1)), arm_b=[(-3, 0), (-7, -1)],
                   arm_f=[(-2, 2), (-6, 2)], brows="angry", mouth="shout",
                   fx=(("whoosh", -9, -14), ("dust", -11, -2)))]
    recover = [dict(RECOVER, fx=(("sweat", -9, -9, 0, "head"), ("sweat", 9, -8, 1, "head")))]
    hit = [dict(lean=-3, head=(-1, -1), feet=((-4, 0), (4, 2)), arm_b=[(-3, -2), (-5, -5)],
                arm_f=[(3, -2), (6, -5)], hand_b="open", hand_f="open", eyes="squint", askew=True, mouth="o",
                brows="worry", fx=(("star", 9, -11, "head"), ("star", 11, -4, "head")))]
    free = [dict(FREED[i], brows="uneven", b_front=True, arm_b=[(-3, -2), (-3, -8 - i % 2)],
                 arm_f=SWING[i].get("arm_f", HANG_F)) for i in range(4)]
    return [idle, walk, windup, strike, recover, hit, free]


def stagiair_rows():
    hold = dict(b_front=True, arm_b=[(2, 4), (4, 6)], arm_f=[(2, 3), (3, 6)])
    grin = dict(mouth="grin")
    idle = [dict(hold, **grin, tray=(3, 7, "full")),
            dict(hold, **grin, tray=(3, 7, "full"), bob=2, th=8),
            dict(hold, **grin, tray=(3, 7, "hop"), bob=-2, feet=((-4, 2), (4, 2)), brows="up"),
            dict(hold, **grin, tray=(3, 7, "full"), bob=1, eyes="happy")]
    walk = [dict(gait(i, 3, 2, 1), **hold, **grin, lean=2, tray=(3, 7 - i % 2, "full" if i % 2 == 0 else "hop"))
            for i in range(4)]
    hug = dict(b_front=True, arm_b=[(1, 4), (6, 6)], arm_f=[(1, 4), (-3, 7)])
    windup = [dict(hug, tray=(0, 5, "full"), bob=1, mouth="puff", brows="angry"),
              dict(hug, tray=(0, 4, "full"), bob=2, th=11, tw=6, puff=1, mouth="puff", brows="angry",
                   feet=((-4, 0), (4, 0)), fx=(("ticks", 0, 0, "head"),))]
    strike = [dict(arm_b=[(-3, -3), (-5, -8)], arm_f=[(3, -3), (5, -8)], hand_b="open", hand_f="open", bob=3, th=7,
                   feet=((-4, 0), (4, 0)), mouth="shout", brows="up", tray=(0, -22, "tiltfull"),
                   fx=(("drop", -11, -27), ("drop", 10, -24))),
              dict(arm_b=[(-4, -1), (-7, -4)], arm_f=[(4, -1), (7, -4)], hand_b="open", hand_f="open",
                   feet=((-5, 0), (5, 0)), mouth="shout", brows="up",
                   fx=(("bigdrop", -14, -25), ("bigdrop", 11, -26), ("drop", -13, -12), ("drop", 12, -13),
                       ("drop", -6, -38), ("drop", 3, -38), ("cup", 8, -36, 1), ("cup", -13, -34, 1),
                       ("drop", -12, -4), ("drop", 11, -4)))]
    recover = [dict(RECOVER, hipx=-3, tray=(6, 8, "vert"), fx=(("sweat", -9, -9, 0, "head"), ("cup", -12, -1, 1)))]
    hit = [dict(lean=-3, bob=2, head=(-1, 0), cap_off=True, feet=((-4, 0), (5, 2)), arm_b=[(-3, -2), (-5, -5)],
                arm_f=[(3, -1), (6, -3)], hand_b="open", hand_f="open", eyes="squint", mouth="o", brows="worry",
                tray=(9, 3, "tilt"),
                fx=(("cap", 2, -14, "head"), ("star", 10, -8, "head"), ("cup", 10, -3, 1)))]
    free = [dict(FREED[i], brows="worry", arm_f=[(1, 4), (2, 6)], tray=(6, 8, "vert"), b_front=True,
                 arm_b=[(-3, -2), (-3, -8 - i % 2)]) for i in range(4)]
    return [idle, walk, windup, strike, recover, hit, free]


def pm_rows():
    stern = dict(mouth="flat", brows="angry")
    held = dict(clip=(-2, 5), b_front=True, arm_b=[(0, 4), (1, 6)])
    read = dict(clip=(-1, 3), b_front=True, arm_b=[(0, 3), (2, 5)], eyes="down", head=(0, 1), hand_f="point")
    idle = [dict(held, mouth="flat", arm_f=[(2, 3), (1, 5)]),
            dict(read, mouth="flat", arm_f=[(1, 3), (-2, 1)]),
            dict(read, mouth="flat", bob=1, arm_f=[(1, 4), (-2, 4)]),
            dict(held, mouth="flat", eyes="blink", brows="up", arm_f=[(2, 3), (1, 5)])]
    tucked = dict(clip=(-5, 6), clip_back=True, arm_b=[(-1, 4), (-1, 7)])
    sw = [[(-1, 4), (-4, 6)], [(1, 4), (1, 8)], [(3, 3), (6, 4)], [(1, 4), (1, 8)]]
    walk = [dict(gait(i, 5, 1, 1), **tucked, **stern, arm_f=sw[i], head=(1, 0)) for i in range(4)]
    windup = [dict(tucked, **stern, lean=-1, arm_f=[(3, -1), (4, -5)], ticket=(2, -2)),
              dict(tucked, mouth="shout", brows="angry", lean=-2, feet=((-4, 0), (4, 0)), arm_f=[(3, -4), (5, -10)],
                   ticket=(1, -3), b_front=True, arm_b=[(5, 1), (10, 1)], hand_b="point", clip=(-6, 7),
                   fx=(("spark", 9, -29),))]
    strike = [dict(tucked, mouth="shout", brows="angry", hipx=-4, lean=3, feet=((-7, 0), (1, 0)), arm_f=[(4, -3), (6, -5)],
                   ticket=(2, -1)),
              dict(tucked, mouth="shout", brows="angry", hipx=-5, lean=5, bob=1, head=(0, 1), feet=((-10, 2), (0, 0)),
                   arm_f=[(4, 0), (7, 1)], hand_f="open", arm_b=[(-3, 2), (-5, 1)], clip=(-8, 4))]
    recover = [dict(RECOVER, clip=(-5, 10), fx=(("sweat", 9, -8, 1, "head"), ("strand", 5, -4, "head")))]
    hit = [dict(lean=-3, head=(-1, 0), feet=((-4, 0), (4, 2)), arm_b=[(-3, -2), (-5, -5)], arm_f=[(3, -2), (6, -4)],
                hand_b="open", hand_f="open", eyes="squint", mouth="o", brows="worry",
                fx=(("clipboard", 10, -28), ("paper", -13, -34), ("star", 10, -3, "head")))]
    free = [dict(FREED[i], brows="worry", clip=(-2, 5), b_front=True, arm_b=[(0, 4), (1, 6)],
                 arm_f=[(3, 2), (6, -1 - i % 2)], hand_f="open") for i in range(4)]
    return [idle, walk, windup, strike, recover, hit, free]


def sheet(name, rows, cols=4):
    im = Image.new("RGBA", (CW * cols, CH * len(rows)), (0, 0, 0, 0))
    for r, row in enumerate(rows):
        for i, pose in enumerate(row):
            if name != "mike" and r == 2 and i == 1:
                pose = dict(pose, tell=True)
            im.alpha_composite(puppet(name, pose, f"row {r} frame {i}"), (i * CW, r * CH))
    return x2(im)


# ------------------------------------------------------------------ small sprites from pixel maps
def pix(rows, pal):
    h, w = len(rows), len(rows[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        assert len(row) == w, (rows, y)
        for x, ch in enumerate(row):
            if ch in pal:
                im.putpixel((x, y), rgba(pal[ch]))
    return im


H_RED = ["...........", "..XX...XX..", ".XXXX.XXXX.", ".XXXXXXXXX.", "..XXXXXXX..", "...XXXXX...", "....XXX....",
         "..........."]
H_BACKUP = ["...P...P...", "...P...P...", "...........", ".XXXX.XXXX.", ".XXXXXXXXX.", "..XXXXXXX..", "....XXX....",
            "..........."]
H_OVER = ["...........", "..XX...XX..", ".XXX...XXX.", ".XXXX.XXXX.", "..XXXXXXX..", "...XXXXX...", "....XXX....",
          "..........."]
HW, HH = 12, 8


def heart(kind, fill):
    """One HUD heart, 11x8 drawn. kind red / backup / over; fill 2 full, 1 half (left), 0 empty."""
    rows = dict(red=H_RED, backup=H_BACKUP, over=H_OVER)[kind]
    col, hi = dict(red=(RED, RED_HI), backup=(AMBER, AMBER_HI), over=(OVER, OVER_HI))[kind]
    im = Image.new("RGBA", (HW, HH), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "X":
                on = fill == 2 or (fill == 1 and x <= 5)
                im.putpixel((x, y), rgba(col if on else HOLLOW))
    im = outline(im)
    top = 3 if kind == "backup" else 1
    if fill:
        im.putpixel((2, top + (kind != "backup")), rgba(hi))
    if kind == "backup":
        for x in (3, 7):
            im.putpixel((x, 0), rgba(INK))
            im.putpixel((x, 1), rgba(INK))
        for x, y in ((6, 3), (5, 4), (6, 5), (5, 6)):
            im.putpixel((x, y), rgba(BOLT if fill == 2 or (fill == 1 and x <= 5) else INK))
    if kind == "over":
        for x, y in ((5, 4), (6, 5), (5, 6)):
            im.putpixel((x, y), rgba(INK))
    if fill == 1:
        for y in range(HH):
            if im.getpixel((6, y))[3] and im.getpixel((6, y))[:3] == HOLLOW and kind != "over":
                im.putpixel((6, y), rgba(INK))
    return im


def hearts_sheet():
    order = [("red", 2), ("red", 1), ("red", 0), ("backup", 2), ("backup", 1), ("over", 2), ("over", 1), ("over", 0)]
    im = Image.new("RGBA", (HW * 8, HH), (0, 0, 0, 0))
    for i, (k, f) in enumerate(order):
        im.alpha_composite(heart(k, f), (i * HW, 0))
    return x2(im)


def small_sprites():
    out = {}
    out["ball.png"] = outline(pix(["........", "..hXXX..", ".hXXXXX.", ".XkXXkX.", ".XXXXXX.", ".XXkkXX.", "..XXXX..",
                                   "........"], dict(X=BALL, h=BALL_HI, k=INK)))
    out["shot-stagiair.png"] = outline(pix([".......", "..XXX..", ".XhhXX.", ".XhXXX.", ".XXXXd.", "..Xdd..",
                                            "......."], dict(X=COFFEE, h=COFFEE_HI, d=(84, 44, 30))))
    out["shot-pm.png"] = outline(pix(["........", ".XXXXX..", ".XwwwXX.", ".XXXXXX.", ".XXXXX..",
                                      "........"], dict(X=PINK, w=PAPER)))
    out["pickup-heart.png"] = outline(pix(["...........", "..XX...XX..", ".XhhX.XXXX.", ".XhXXXXXXX.", ".XXXXXXXXX.",
                                           "..XXXXXXd..", "...XXXXd...", "....XXd....", ".....d.....",
                                           "..........."], dict(X=RED, h=RED_HI, d=(196, 48, 70))))
    out["pickup-backup.png"] = outline(pix(["...........", "...P...P...", "...P...P...", "...........", ".XXXX.XXXX.",
                                            ".XhXXXbXXX.", ".XXXXbXXXX.", "..XXXXbXd..", "...XXbXd...", "....XXd....",
                                            "..........."],
                                           dict(X=AMBER, h=AMBER_HI, d=(226, 150, 40), b=BOLT, P=METAL)))
    def rim(im):   # a pale rim outside the ink line, so it reads on any floor
        big = Image.new("RGBA", (im.width + 2, im.height + 2), (0, 0, 0, 0))
        big.alpha_composite(im, (1, 1))
        return outline(big, PAPER)

    for k in ("ball.png", "shot-stagiair.png", "shot-pm.png"):
        out[k] = rim(out[k])
    return {k: x2(v) for k, v in out.items()}


# ------------------------------------------------------------------ props
def part(im, fn):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(lay))
    im.alpha_composite(outline(lay))


def prop_desk():
    im = Image.new("RGBA", (42, 33), (0, 0, 0, 0))

    def body(d):
        d.rectangle((3, 19, 38, 31), fill=WOOD_LO)
        d.rectangle((7, 21, 23, 31), fill=(150, 104, 70))
        d.rectangle((27, 21, 36, 24), fill=WOOD)
        d.rectangle((27, 26, 36, 29), fill=WOOD)
        d.rectangle((31, 22, 32, 22), fill=INK)
        d.rectangle((31, 27, 32, 27), fill=INK)

    def top(d):
        d.rectangle((1, 15, 40, 18), fill=WOOD)
        d.rectangle((2, 15, 39, 15), fill=WOOD_HI)

    def stand(d):
        d.rectangle((17, 12, 20, 14), fill=METAL)
        d.rectangle((14, 14, 23, 14), fill=METAL)

    def monitor(d):
        d.rectangle((9, 1, 28, 11), fill=(92, 100, 132))
        d.rectangle((11, 3, 26, 9), fill=SKY)
        d.line((12, 8, 16, 4), fill=SKY_HI)
        for x, h, col in ((19, 2, AMBER), (21, 4, RED), (23, 3, PAPER)):
            d.rectangle((x, 9 - h, x, 8), fill=col)

    def mug(d):
        d.rectangle((33, 11, 35, 14), fill=PAPER)
        d.rectangle((33, 12, 35, 12), fill=RED)
        d.point((36, 12), fill=PAPER)

    def papers(d):
        d.rectangle((3, 13, 8, 14), fill=PAPER)
        d.rectangle((4, 12, 9, 12), fill=AMBER_HI)

    for fn in (body, top, stand, monitor, mug, papers):
        part(im, fn)
    return x2(im)


def prop_plant():
    im = Image.new("RGBA", (18, 27), (0, 0, 0, 0))
    g, g2, g3 = (96, 190, 110), (64, 160, 92), (150, 220, 140)

    def pot(d):
        d.polygon(((4, 18), (13, 18), (11, 25), (6, 25)), fill=(214, 120, 84))
        d.rectangle((3, 16, 14, 18), fill=(236, 150, 104))

    def leaves(d):
        for box, col in (((1, 6, 8, 14), g2), ((9, 5, 16, 13), g2), ((4, 1, 13, 10), g), ((2, 9, 9, 16), g),
                         ((8, 9, 15, 16), g)):
            d.ellipse(box, fill=col)
        d.rectangle((6, 3, 7, 4), fill=g3)
        d.point((4, 11), fill=g3)
        d.point((11, 11), fill=g3)
        d.line((8, 8, 8, 15), fill=g2)

    part(im, leaves)
    part(im, pot)
    return x2(im)


def prop_cooler():
    im = Image.new("RGBA", (16, 31), (0, 0, 0, 0))

    def bottle(d):
        d.rounded_rectangle((4, 1, 11, 11), radius=2, fill=SKY)
        d.rectangle((4, 4, 11, 4), fill=SKY_HI)
        d.rectangle((5, 2, 5, 9), fill=SKY_HI)
        d.rectangle((6, 11, 9, 12), fill=(120, 190, 230))

    def body(d):
        d.rectangle((2, 13, 13, 29), fill=PAPER)
        d.rectangle((2, 13, 13, 14), fill=(214, 220, 232))
        d.rectangle((4, 17, 11, 21), fill=(200, 206, 222))
        d.rectangle((5, 17, 6, 18), fill=RED)
        d.rectangle((9, 17, 10, 18), fill=(70, 130, 220))
        d.rectangle((4, 21, 11, 21), fill=METAL)
        d.rectangle((5, 24, 10, 27), fill=(226, 230, 238))

    part(im, bottle)
    part(im, body)
    return x2(im)


# ------------------------------------------------------------------ the room (240x135, doubled)
RW, RH = 240, 135
WALL_Y0, WALL_Y1 = 9, 35      # the back wall, under the HUD band
SIDE = 11                     # the side walls' thickness
DOOR_Y0, DOOR_Y1 = 61, 89     # the side doorways (game y 122..178)


def room():
    im = Image.new("RGBA", (RW, RH), rgba(FLOOR))
    d = ImageDraw.Draw(im)
    for ty in range(WALL_Y1, RH, 16):
        for tx in range(-8, RW, 16):
            if ((tx + 8) // 16 + (ty - WALL_Y1) // 16) % 2:
                d.rectangle((tx, ty, tx + 15, ty + 15), fill=FLOOR2)
    # sunlight from the windows, a soft rug in the middle
    for wx in (26, 170):
        d.ellipse((wx - 6, WALL_Y1 + 4, wx + 52, WALL_Y1 + 30), fill=FLOOR_SUN)   # a pool of lamp light
    d.ellipse((76, 72, 163, 112), fill=(240, 200, 176))
    d.ellipse((79, 74, 160, 110), fill=(246, 214, 190))
    d.ellipse((92, 80, 147, 104), fill=(240, 200, 176))
    d.ellipse((94, 81, 145, 103), fill=(246, 214, 190))
    # the back wall
    d.rectangle((0, 0, RW, WALL_Y0 - 1), fill=HUD_BG)
    d.rectangle((0, WALL_Y0, RW, WALL_Y1 - 1), fill=WALL)
    d.rectangle((0, WALL_Y0, RW, WALL_Y0 + 1), fill=WALL_LO)
    d.rectangle((0, WALL_Y1 - 4, RW, WALL_Y1 - 1), fill=CREAM)
    d.line((0, WALL_Y1 - 4, RW, WALL_Y1 - 4), fill=WALL_LO)
    d.line((0, WALL_Y1, RW, WALL_Y1), fill=INK)
    for wx in (24, 168):          # windows with a little cloud
        d.rectangle((wx, 13, wx + 46, 28), fill=CREAM, outline=INK)
        for i, col in enumerate(DUSK):      # early evening: a dusk sky in flat bands, a low sun
            d.rectangle((wx + 2, 15 + i * 3, wx + 44, 17 + i * 3), fill=col)
        sx = wx + (32 if wx < 100 else 12)
        d.pieslice((sx - 4, 22, sx + 4, 31), 180, 360, fill=(255, 240, 180))
        d.rectangle((wx + 8, 19, wx + 15, 19), fill=(255, 200, 190))
        d.rectangle((wx + 10, 18, wx + 13, 18), fill=(255, 200, 190))
        d.point((wx + (9 if wx < 100 else 36), 16), fill=PAPER)
        # a ceiling lamp above, with its glow on the wall
        d.rectangle((wx + 14, 9, wx + 32, 12), fill=(214, 240, 226))
        d.polygon(((wx + 20, 9), (wx + 26, 9), (wx + 28, 12), (wx + 18, 12)), fill=AMBER, outline=INK)
        d.rectangle((wx + 21, 12, wx + 25, 12), fill=AMBER_HI)
        d.rectangle((wx + 2, 15, wx + 44, 26), outline=INK)
        d.line((wx + 23, 15, wx + 23, 26), fill=INK)
        d.rectangle((wx - 1, 28, wx + 47, 29), fill=CREAM, outline=INK)
    # the door in the back wall, centre
    d.rectangle((101, 11, 138, WALL_Y1), fill=CREAM, outline=INK)
    for x0 in (103, 121):
        d.rectangle((x0, 13, x0 + 15, WALL_Y1), fill=(244, 170, 92), outline=INK)
        d.rectangle((x0 + 3, 16, x0 + 12, 23), fill=(255, 226, 150), outline=INK)
        d.line((x0 + 5, 22, x0 + 8, 17), fill=AMBER_HI)
        d.rectangle((x0 + 3, 27, x0 + 12, 32), fill=(232, 150, 78))
    d.rectangle((117, 26, 118, 27), fill=INK)
    d.rectangle((122, 26, 123, 27), fill=INK)
    # a pinboard with notes (no writing), a clock without digits, a framed sunrise
    d.rectangle((76, 14, 95, 27), fill=(204, 156, 104), outline=INK)
    for x, y, col in ((78, 16, AMBER_HI), (84, 17, PINK), (89, 16, PAPER), (79, 21, (150, 220, 190)),
                      (85, 22, PAPER), (90, 21, AMBER)):
        d.rectangle((x, y, x + 3, y + 3), fill=col)
    d.ellipse((145, 13, 157, 25), fill=PAPER, outline=INK)
    d.line((151, 19, 151, 15), fill=INK)
    d.line((151, 19, 154, 20), fill=INK)
    for x, y in ((151, 14), (156, 19), (151, 24), (146, 19)):
        d.point((x, y), fill=METAL)
    d.rectangle((219, 14, 226, 26), fill=PAPER, outline=INK)
    for x, h, col in ((221, 3, RED), (223, 6, AMBER), (225, 4, (96, 190, 110))):
        d.rectangle((x, 25 - h, x, 25), fill=col)
    # side walls (seen from above) with a doorway each, the front wall
    for x0, x1, edge in ((0, SIDE, SIDE), (RW - 1 - SIDE, RW - 1, RW - 1 - SIDE)):
        d.rectangle((x0, WALL_Y1 + 1, x1, RH), fill=WALL_TOP)
        d.rectangle((min(edge, x0 + 3) if edge == SIDE else x0, WALL_Y1 + 1,
                     x1 if edge == SIDE else max(edge, x1 - 3), RH), fill=WALL_LO)
        d.line((edge, WALL_Y1, edge, RH), fill=INK)
        d.rectangle((x0, DOOR_Y0, x1, DOOR_Y1), fill=FLOOR2)
        d.rectangle((x0 if edge == SIDE else x1 - 3, DOOR_Y0, x0 + 3 if edge == SIDE else x1, DOOR_Y1),
                    fill=(206, 186, 152))
        d.line((edge, DOOR_Y0 + 1, edge, DOOR_Y1 - 1), fill=(206, 186, 152))
        for y in (DOOR_Y0 - 2, DOOR_Y1):
            d.rectangle((x0 - 1, y, x1 + 1, y + 2) if edge == SIDE else (x0 - 1, y, x1 + 1, y + 2),
                        fill=CREAM, outline=INK)
        mx = x0 + 5 if edge == SIDE else x0
        d.rectangle((mx, DOOR_Y0 + 7, mx + 6, DOOR_Y1 - 6), fill=(240, 150, 110))
        d.rectangle((mx + 1, DOOR_Y0 + 8, mx + 5, DOOR_Y1 - 7), fill=(250, 180, 136))
    d.rectangle((0, RH - 6, RW, RH), fill=WALL_TOP)
    d.rectangle((0, RH - 3, RW, RH), fill=WALL_LO)
    d.line((0, RH - 6, RW, RH - 6), fill=INK)
    return x2(im.convert("RGBA"))


# ------------------------------------------------------------------ style.json and the check still
STYLE = {
    "name": "C",
    "cell": [CW * 2, CH * 2],
    "heart": [HW * 2, HH * 2],
    "hud": {"color": "#689e96", "line": "#3a2834", "slot": "#bee2d6"},
    "clear": "#96c4b8",
    "shadow": "#785a4655",
    "walk": [28, 78, 452, 256],
    "spawn_doors": [[14, 152], [466, 152]],
    "props": [
        {"file": "prop-desk.png", "pos": [128, 126], "solid": [76, 14]},
        {"file": "prop-plant.png", "pos": [426, 100], "solid": [20, 8]},
        {"file": "prop-cooler.png", "pos": [60, 246], "solid": [24, 8]},
    ],
    "player_start": [240, 204],
    "pickups": [[150, 222], [352, 222]],
    "glitch": ["#2de2c4", "#8a5cf0"],
}


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in range(1, len(s), 2))


def frame(sh, col, row):
    w, h = STYLE["cell"]
    return sh.crop((col * w, row * h, col * w + w, row * h + h))


def check(files):
    w, h = STYLE["cell"]
    W, H = 20 + 480 + 20 + 4 * w + 20, 20 + 7 * h + 24 + 7 * h + 20
    im = Image.new("RGBA", (max(W, 3 * (4 * w + 20) + 20), 20 + 270 + 20 + 7 * h + 20), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    # the room, in play
    scene = files["room.png"].copy()
    sd = ImageDraw.Draw(scene)
    things = []
    for p in STYLE["props"]:
        things.append((p["pos"][1], files[p["file"]], p["pos"]))
    cast = [("player.png", 1, 2, (240, 204), False), ("enemy-klant.png", 0, 2, (352, 150), True),
            ("enemy-stagiair.png", 0, 1, (120, 196), False), ("enemy-pm.png", 1, 2, (392, 226), True),
            ("enemy-klant.png", 1, 6, (200, 120), False), ("enemy-stagiair.png", 1, 3, (300, 104), True)]
    for f, col, row, pos, flip in cast:
        fr = frame(files[f], col, row)
        things.append((pos[1], fr.transpose(Image.FLIP_LEFT_RIGHT) if flip else fr, pos))
    for y, spr, (px, py) in sorted(things, key=lambda t: t[0]):
        sh = Image.new("RGBA", scene.size, (0, 0, 0, 0))
        rx = min(spr.width // 2 - 2, 18) if spr.height > 70 or spr.width < 50 else spr.width // 2
        ImageDraw.Draw(sh).ellipse((px - rx, py - 4, px + rx, py + 4), fill=hexc(STYLE["shadow"]))
        scene.alpha_composite(sh)
        scene.alpha_composite(spr, (px - spr.width // 2, py - spr.height))
    for f, (x, y) in (("pickup-heart.png", STYLE["pickups"][0]), ("pickup-backup.png", STYLE["pickups"][1]),
                      ("ball.png", (290, 168)), ("ball.png", (318, 164)), ("shot-pm.png", (340, 200)),
                      ("shot-stagiair.png", (262, 70)), ("shot-stagiair.png", (336, 78)),
                      ("shot-stagiair.png", (318, 118))):
        s = files[f]
        scene.alpha_composite(s, (x - s.width // 2, y - s.height // 2))
    sd.rectangle((0, 0, 480, 17), fill=hexc(STYLE["hud"]["color"]))
    sd.line((0, 17, 480, 17), fill=hexc(STYLE["hud"]["line"]))
    hw, hh = STYLE["heart"]
    for i in range(8):
        scene.alpha_composite(files["hearts.png"].crop((i * hw, 0, i * hw + hw, hh)), (6 + i * (hw + 2), 1))
    for i in range(3):
        sd.rectangle((420 + i * 18, 2, 420 + i * 18 + 13, 15), fill=hexc(STYLE["hud"]["slot"]),
                     outline=hexc(STYLE["hud"]["line"]))
    im.alpha_composite(scene, (20, 20))
    # the sheets on the floor colour
    def lay(f, x, y, rows):
        d.rectangle((x - 2, y - 2, x + 4 * w + 1, y + rows * h + 1), fill=FLOOR)
        for r in range(rows):
            if r % 2:
                d.rectangle((x - 2, y + r * h, x + 4 * w + 1, y + r * h + h - 1), fill=FLOOR2)
        im.alpha_composite(files[f], (x, y))

    lay("player.png", 520, 20, 3)
    for i, f in enumerate(("enemy-klant.png", "enemy-stagiair.png", "enemy-pm.png")):
        lay(f, 20 + i * (4 * w + 20), 310, 7)
    return x2(im).convert("RGB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "room.png": room(),
        "player.png": sheet("mike", mike_rows()),
        "enemy-klant.png": sheet("klant", klant_rows()),
        "enemy-stagiair.png": sheet("stagiair", stagiair_rows()),
        "enemy-pm.png": sheet("pm", pm_rows()),
        "hearts.png": hearts_sheet(),
        "prop-desk.png": prop_desk(),
        "prop-plant.png": prop_plant(),
        "prop-cooler.png": prop_cooler(),
    }
    files.update(small_sprites())
    for name, im in files.items():
        im.save(OUT / name, optimize=True)
    (OUT / "style.json").write_text(json.dumps(STYLE, indent=2) + "\n")
    check(files).save(HERE / "check.png", optimize=True)
    for name, im in sorted(files.items()):
        print(f"{name:22s} {im.width}x{im.height}")
    for wmsg in WARN:
        print("WARNING", wmsg)


if __name__ == "__main__":
    main()
