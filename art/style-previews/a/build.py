#!/usr/bin/env python3
"""Style preview A, "crisp, more contrast": every asset of art/style-previews/CONTRACT.md.

Today's grid and chibi figures, on a dark calm carpet, saturation up about 30 %, a 1 px ink
outline round every character and prop, furniture a little greyer so the colleagues stand out.

Method (no image model, no reference images): the heads of the four characters, the room shell,
the props and the stress ball come from this repository's own sprites (themes/b_helpdesk) and
are recoloured and re-outlined; the bodies, limbs, held things and every pose are drawn here
from primitives by a small part rig (legs and arms by two-bone IK, a sheared torso, the head on
top), so the frames truly differ. No text, letter or digit is drawn anywhere. Deterministic
(the only random draw, the carpet grain, uses a fixed seed).

Run: cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/build.py
Writes: preview/styles/a/*  and  art/style-previews/a/check.png
"""
import colorsys
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
THEME = REPO / "themes" / "b_helpdesk"
OUT = REPO / "preview" / "styles" / "a"

CW, CH = 44, 64          # one character cell
M = 24                   # working margin round a cell while a frame is composed
GROUND = CH - 2          # lowest filled row of a standing figure (row CH-1 is its ink outline)

INK = (20, 18, 28)
PAPER = (244, 241, 232)
TEAL = (79, 227, 208)
VIOLET = (154, 107, 255)
MAGENTA = (255, 46, 136)
SHOT_RIM = (168, 240, 255)
RED = (232, 62, 70)
AMBER = (252, 196, 56)
OVERWORKED = (104, 92, 150)
TELL = (255, 232, 84)        # the 1 px contour on a held wind-up frame
MIKE_RIM = (136, 204, 240)   # Mike's own light contour (his ball carries the same family)
SKIN = (246, 178, 128)
SKIN_SH = (204, 122, 92)


# ------------------------------------------------------------------ pixel helpers
def edge(alpha, eight=False):
    m = alpha > 0
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    if eight:
        n[1:, 1:] |= m[:-1, :-1]; n[:-1, :-1] |= m[1:, 1:]
        n[1:, :-1] |= m[:-1, 1:]; n[:-1, 1:] |= m[1:, :-1]
    return n & ~m


def outline(a, col=INK, eight=False):
    a = a.copy()
    a[edge(a[..., 3], eight)] = (*col, 255)
    return a


def pad(a, p=1):
    return np.pad(a, ((p, p), (p, p), (0, 0)))


def saturate(a, s, v=1.0):
    rgb = a[..., :3].astype(float)
    g = rgb @ np.array([0.299, 0.587, 0.114])
    rgb = (g[..., None] + (rgb - g[..., None]) * s) * v
    out = a.copy()
    out[..., :3] = np.clip(rgb, 0, 255)
    return out


def over(dst, src, ox=0, oy=0):
    """Composite src on dst (hard alpha) with its top-left at (ox, oy); clips."""
    h, w = src.shape[:2]
    x0, y0 = max(ox, 0), max(oy, 0)
    x1, y1 = min(ox + w, dst.shape[1]), min(oy + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return dst
    s = src[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    m = s[..., 3] > 0
    dst[y0:y1, x0:x1][m] = s[m]
    return dst


def blank():
    return np.zeros((CH + 2 * M, CW + 2 * M, 4), np.uint8)


def rect(a, x0, y0, x1, y1, col):
    """Filled rectangle, inclusive, in cell coordinates."""
    x0, x1 = sorted((int(x0), int(x1))); y0, y1 = sorted((int(y0), int(y1)))
    a[max(y0 + M, 0):y1 + M + 1, max(x0 + M, 0):x1 + M + 1] = (*col, 255)


def px(a, x, y, col, only_on=False):
    x, y = int(x) + M, int(y) + M
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and (not only_on or a[y, x, 3] > 0):
        a[y, x] = (*col, 255)


def thick(a, p0, p1, w, col):
    """A line of square stamps, w pixels wide."""
    (x0, y0), (x1, y1) = p0, p1
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    lo, hi = (w - 1) // 2, w // 2
    for i in range(n + 1):
        t = i / n
        x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
        rect(a, x - lo, y - lo, x + hi, y + hi, col)


def shear_rows(a, y_top, y_pivot, amount):
    """Shift rows sideways: `amount` px at y_top, nothing at y_pivot and below (cell coords)."""
    if not amount or y_pivot <= y_top:
        return a
    out = a.copy()
    for y in range(-M, CH + M):
        t = (y_pivot - y) / (y_pivot - y_top)
        dx = int(round(amount * max(t, 0.0)))
        if dx:
            out[y + M] = np.roll(a[y + M], dx, axis=0)
    return out


def two_bone(p0, p1, seg, bend):
    """The middle joint of a two-segment limb from p0 to p1; `bend` is the side it bulges to."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if d >= 2 * seg or d < 0.01:
        return (mx, my)
    h = math.sqrt(seg * seg - (d / 2) ** 2)
    nx, ny = -dy / d, dx / d
    bx, by = bend
    if nx * bx + ny * by < 0:
        nx, ny = -nx, -ny
    return (mx + nx * h, my + ny * h)


def lift(col, f):
    return tuple(int(max(0, min(255, c * f))) for c in col)


# ------------------------------------------------------------------ heads (from the repo sprites)
def is_teal(f):
    return (f[..., 3] > 0) & (f[..., 1] > 180) & (f[..., 2] > 150) & (f[..., 0] < 140)


def is_mint(f):
    return (f[..., 3] > 0) & (f[..., 0] > 170) & (f[..., 1] > 220) & (f[..., 2] > 200)


def load_frame(name, n, i=0):
    im = Image.open(THEME / "characters" / f"{name}.png").convert("RGBA")
    w = im.width // n
    a = np.asarray(im.crop((i * w, 0, (i + 1) * w, im.height))).copy()
    a[a[..., 3] < 255] = 0          # drop the baked soft shadow; the code draws its own
    return a


def cut_head(frame, top, neck_rows, max_x=None):
    """Keep the head: every row from `top` down, the last rows limited to a column range."""
    h = np.zeros_like(frame)
    last = max(neck_rows)
    h[top:last + 1] = frame[top:last + 1]
    for y, (x0, x1) in neck_rows.items():
        h[y, :x0] = 0
        h[y, x1 + 1:] = 0
    if max_x is not None:
        h[:, max_x + 1:] = 0
    return h[:last + 1]


class Head:
    """A head image with an anchor (bottom centre of the neck) and eye / ear regions."""

    def __init__(self, img, anchor, eyes, ear, pupils, ear_col, lens=False, mouth_at=None):
        self.img, self.anchor, self.eyes, self.ear = img, anchor, eyes, ear
        self.pupils, self.ear_col, self.lens, self.mouth_at = pupils, ear_col, lens, mouth_at

    def variant(self, eyes="glow", mouth=None, img=None):
        a = (self.img if img is None else img).copy()
        glow = is_teal(a) | is_mint(a)
        teal = is_teal(a)
        for (x0, y0, x1, y1) in self.eyes:
            reg = np.zeros(a.shape[:2], bool)
            reg[y0:y1 + 1, x0:x1 + 1] = True
            g = glow & reg
            if eyes == "glow":
                # the whole eye burns: a white-hot core, a teal ring on the face round it and
                # a small flame licking up from the outer corner
                solid = a[..., 3] > 0
                ring = np.zeros(a.shape[:2], bool)
                ring[y0 - 1:y1 + 2, x0 - 1:x1 + 2] = True
                a[ring & solid & ~reg] = (*TEAL, 255)
                a[reg & solid] = (214, 255, 248, 255)
                a[y0, x0:x1 + 1][solid[y0, x0:x1 + 1]] = (150, 248, 230, 255)
                for (fx, fy) in ((x1, y0 - 2), (x1, y0 - 3), (x1 + 1, y0 - 4), (x0, y0 - 2)):
                    if 0 <= fy and fx < a.shape[1] and solid[fy, fx]:
                        a[fy, fx] = (*TEAL, 255)
            elif eyes == "plain":
                a[g] = (246, 246, 240, 255)
            else:                                    # shut
                a[g] = ((200, 208, 210, 255) if self.lens else (*SKIN_SH, 255))
                ym = (y0 + y1 + 1) // 2
                row = np.zeros(a.shape[:2], bool)
                row[ym, x0:x1 + 1] = True
                a[row & g] = (*INK, 255)
        ex0, ey0, ex1, ey1 = self.ear
        reg = np.zeros(a.shape[:2], bool)
        reg[ey0:ey1 + 1, ex0:ex1 + 1] = True
        if eyes == "plain":
            a[glow & reg] = (*self.ear_col, 255)
            for (x, y) in self.pupils:
                a[y, x] = (46, 34, 44, 255)
        else:
            a[glow & reg & ~teal] = (190, 255, 242, 255)
            a[teal & reg] = (*TEAL, 255)
        if mouth and self.mouth_at:
            mx, my = self.mouth_at
            if mouth == "open":
                a[my, mx:mx + 2] = (112, 44, 44, 255)
                a[my + 1, mx:mx + 2] = (*INK, 255)
            elif mouth == "puff":                    # cheeks out, a small round mouth
                a[my, mx + 1] = (112, 44, 44, 255)
                a[my - 1:my + 1, mx - 3:mx - 1] = (255, 140, 120, 255)
                a[my - 1:my + 1, mx + 3:mx + 5] = (255, 140, 120, 255)
        a = saturate(a, 1.3, 1.03)
        return a


def make_heads():
    heads = {}
    # the Customer: grey hair, glasses (the glow sits in the lenses), a grumbling mouth
    k = load_frame("de-klant", 4, 0)
    ky = load_frame("de-klant-yell", 1, 0)
    neck = {26: (9, 26), 27: (10, 26), 28: (13, 23)}
    kh = Head(cut_head(k, 3, neck, 29), (19, 28), [(16, 19, 20, 21), (25, 19, 28, 21)],
              (9, 19, 11, 22), [(19, 20), (27, 20)], (172, 162, 140), lens=True)
    kh.yell = kh.img.copy()                       # only the open mouth comes from the yell frame
    kh.yell[21:26, 19:25] = ky[21:26, 19:25]
    heads["klant"] = kh
    # the Intern: brown hair; a cap is added on top
    s = load_frame("de-stagiair", 4, 0)
    sh = Head(cut_head(s, 4, {26: (11, 27), 27: (13, 26)}), (20, 27),
              [(17, 18, 20, 22), (26, 19, 27, 22)], (10, 19, 13, 24),
              [(19, 20), (20, 20), (19, 21), (20, 21), (27, 20), (27, 21)], (241, 170, 120),
              mouth_at=(21, 24))
    heads["stagiair"] = sh
    # the Project Manager: a bun, blank glowing eyes
    p = load_frame("de-projectmanager", 4, 0)
    ph = Head(cut_head(p, 3, {29: (12, 33), 30: (15, 29)}), (22, 30),
              [(20, 22, 22, 25), (28, 22, 30, 25)], (12, 23, 15, 26),
              [(22, 23), (22, 24), (21, 23), (21, 24), (30, 23), (30, 24), (29, 23), (29, 24)],
              (186, 117, 94), mouth_at=(24, 28))
    heads["pm"] = ph
    return heads


CAP = (52, 196, 104)
CAP_SH = (30, 136, 84)
CAP_HI = (150, 240, 170)


def cap_layer(w, h, dx=0, dy=0, tilt=0):
    """The Intern's cap in head-frame coordinates (crown over the hair, the peak to the right)."""
    a = np.zeros((h + 12, w + 12, 4), np.uint8)
    ox, oy = 6 + dx, 6 + dy
    rows = {5: (12, 24), 6: (9, 27), 7: (7, 28), 8: (6, 29), 9: (6, 29), 10: (5, 30), 11: (5, 30)}
    for y, (x0, x1) in rows.items():
        sx = int(round(tilt * (11 - y) / 8))
        a[oy + y, ox + x0 + sx:ox + x1 + 1 + sx] = (*CAP, 255)
        a[oy + y, ox + x0 + sx:ox + x0 + 3 + sx] = (*CAP_SH, 255)
    a[oy + 11, ox + 5:ox + 31] = (*CAP_SH, 255)
    a[oy + 7, ox + 13:ox + 19] = (*CAP_HI, 255)
    a[oy + 6, ox + 15:ox + 20] = (*CAP_HI, 255)
    for y in range(6, 11):                                       # a panel seam
        a[oy + y, ox + 22 + int(round(tilt * (11 - y) / 8))] = (*CAP_SH, 255)
    a[oy + 4, ox + 17 + int(round(tilt)):ox + 20 + int(round(tilt))] = (*CAP_SH, 255)   # button
    a[oy + 11:oy + 13, ox + 23:ox + 35] = (*CAP, 255)            # the peak
    a[oy + 12, ox + 23:ox + 35] = (*CAP_SH, 255)
    return outline(a), 6, 6


def with_cap(head_img):
    a = head_img.copy()
    cap, ox, oy = cap_layer(a.shape[1], a.shape[0])
    big = np.zeros((a.shape[0] + 12, a.shape[1] + 12, 4), np.uint8)
    a[:7] = 0                                         # the hair that would stick out above it
    over(big, a, 6, 6)
    over(big, cap)
    return big, 6, 6


# ------------------------------------------------------------------ held things
def lay(fn):
    a = blank()
    fn(a)
    return outline(a)


def tray(x, y, cups=2, tilt=0, jig=0):
    """A cardboard cup carrier, centre of the board at (x, y); cups stand on it."""
    def draw(a):
        for i in range(-5, 7):
            yy = y + int(round(tilt * i / 6))
            rect(a, x + i, yy, x + i, yy + 1, (206, 150, 84))
            px(a, x + i, yy + 1, (156, 104, 58))
        for n, cx_ in enumerate((-4, 2)[:cups]):
            yy = y + int(round(tilt * (cx_ + 1) / 6)) - (jig if n == 1 else 0)
            rect(a, x + cx_, yy - 4, x + cx_ + 2, yy - 1, (244, 244, 238))
            rect(a, x + cx_, yy - 5, x + cx_ + 2, yy - 5, (128, 80, 48))
            rect(a, x + cx_, yy - 2, x + cx_ + 2, yy - 2, (232, 122, 60))
    return lay(draw)


def tray_side(x, y, h=9):
    """The empty carrier held on edge (top at y)."""
    def draw(a):
        rect(a, x, y, x + 1, y + h, (206, 150, 84))
        rect(a, x, y, x, y + h, (156, 104, 58))
    return lay(draw)


def cup(x, y, lying=0):
    def draw(a):
        if lying:
            rect(a, x, y, x + 3, y + 2, (244, 244, 238))
            rect(a, x + (4 if lying > 0 else -1), y, x + (4 if lying > 0 else -1), y + 2, (128, 80, 48))
            rect(a, x + 1, y, x + 1, y + 2, (232, 122, 60))
        else:
            rect(a, x, y, x + 2, y + 3, (244, 244, 238))
            rect(a, x, y - 1, x + 2, y - 1, (128, 80, 48))
            rect(a, x, y + 2, x + 2, y + 2, (232, 122, 60))
    return lay(draw)


def blob(x, y, s=2):
    """A coffee drop."""
    def draw(a):
        rect(a, x, y, x + s - 1, y + s - 1, (150, 86, 44))
        px(a, x, y, (222, 160, 96))
    return lay(draw)


def clipboard(x, y, tilt=0, thumb=True):
    """A clipboard, centre near (x, y): 7 wide, 9 tall. Lines, not writing."""
    def draw(a):
        for j in range(-5, 4):
            sx = int(round(tilt * (-j) / 5))
            rect(a, x - 3 + sx, y + j, x + 3 + sx, y + j, (150, 100, 60))
            if -4 <= j <= 2:
                rect(a, x - 2 + sx, y + j, x + 2 + sx, y + j, (240, 236, 218))
            if j in (-2, 0):
                rect(a, x - 1 + sx, y + j, x + 1 + sx, y + j, (150, 156, 170))
            if j == -5:
                rect(a, x - 1 + sx, y + j, x + 1 + sx, y + j, (172, 180, 198))
        if thumb:
            rect(a, x - 3, y + 2, x - 2, y + 3, SKIN)
    return lay(draw)


def ticket(x, y, big=False):
    """The ticket slip in the hand, the same magenta as the shot (6x4, or 9x6 held high)."""
    def draw(a):
        if big:
            rect(a, x - 4, y - 3, x + 4, y + 2, MAGENTA)
            rect(a, x - 3, y - 2, x + 3, y + 1, PAPER)
            rect(a, x - 2, y - 1, x + 2, y - 1, (255, 150, 196))
            rect(a, x - 2, y + 1, x + 1, y + 1, (255, 150, 196))
        else:
            rect(a, x - 2, y - 2, x + 3, y + 1, MAGENTA)
            rect(a, x - 1, y - 1, x + 2, y - 1, (255, 214, 232))
            px(a, x + 3, y - 2, (255, 150, 196))
    return lay(draw)


def bare(fn):
    """A layer without an outline (puffs, steam, sparks)."""
    a = blank()
    fn(a)
    return a


def puffs(pts, col=(226, 232, 244)):
    def draw(a):
        for (x, y, s) in pts:
            rect(a, x, y, x + s - 1, y + s - 1, col)
    return bare(draw)


# ------------------------------------------------------------------ the part rig
class Char:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def draw_leg(ch, hip, foot_x, lift_, shoe, shade, cx):
    a = blank()
    sh = ch.shoe_h
    ay = GROUND - sh + 1 - lift_              # top row of the shoe
    ankle = (cx + foot_x, ay - 1)
    seg = ch.leg / 2 + 0.6
    knee = two_bone(hip, ankle, seg, (1, -0.2))
    col = ch.pants_sh if shade else ch.pants
    w = ch.leg_w
    thick(a, hip, knee, w, col)
    thick(a, knee, ankle, w, col)
    ax = cx + foot_x
    sc = ch.shoe_sh if shade else ch.shoe
    lo = (w - 1) // 2
    if shoe == "down":                         # toe hanging: the foot kicked up behind
        bot = min(ay + sh + 1, GROUND)
        rect(a, ax - lo, ay, ax - lo + 2, bot, sc)
        px(a, ax - lo, bot, ch.sole)
    else:
        x0, x1 = ax - lo, ax - lo + ch.shoe_len - 1
        rect(a, x0, ay, x1, ay + sh - 1, sc)
        rect(a, x0, ay + sh - 1, x1, ay + sh - 1, ch.sole)
        px(a, x1 - 1, ay, ch.shoe_hi)
        if shoe == "up":                       # heel dug in, the toes off the floor
            a[ay + M - 1:ay + M + sh - 1, x1 - 1 + M:x1 + M + 1] = a[ay + M:ay + M + sh, x1 - 1 + M:x1 + M + 1]
            a[ay + M + sh - 1, x1 - 1 + M:x1 + M + 1] = 0
    return outline(a)


def draw_arm(ch, shoulder, hand, bend, back, kind):
    a = blank()
    el = two_bone(shoulder, hand, ch.arm / 2, bend)
    col = ch.top_sh if back else ch.sleeve
    if ch.short_sleeve:
        thick(a, shoulder, el, 3, col)
        thick(a, el, hand, 3, SKIN)
    else:
        thick(a, shoulder, el, 3, col)
        thick(a, el, hand, 3, col)
        if ch.cuff:
            pass
    hx, hy = int(round(hand[0])), int(round(hand[1]))
    if kind != "none":
        rect(a, hx - 1, hy - 1, hx + 1, hy + 1, SKIN)
        px(a, hx - 1, hy + 1, SKIN_SH)
        if kind == "point":
            rect(a, hx + 2, hy, hx + 3, hy, SKIN)
        elif kind == "point_l":
            rect(a, hx - 3, hy, hx - 2, hy, SKIN)
        elif kind == "open":
            px(a, hx + 2, hy - 1, SKIN); px(a, hx + 2, hy + 1, SKIN); px(a, hx, hy - 2, SKIN)
        elif kind == "open_l":
            px(a, hx - 2, hy - 1, SKIN); px(a, hx - 2, hy + 1, SKIN); px(a, hx, hy - 2, SKIN)
    return outline(a)


BENDS = {"down": (0, 1), "up": (0, -1), "back": (-1, 0.3), "fwd": (1, 0.3)}


def render(ch, heads, **p):
    """One frame. Offsets of hands and things are relative to (tx, y0): the top centre of the
    shoulders, after the lean."""
    g = lambda k, d: p.get(k, d)
    cx = CW // 2 + g("hipx", 0)
    bob, drop, lean, puff = g("bob", 0), g("drop", 0), g("lean", 0), g("puff", 0)
    hop = g("hop", 0)
    hip_y = ch.hip + bob - hop
    y0 = ch.neck + bob + drop - hop
    y1 = hip_y + ch.skirt
    tx = cx + lean
    layers = []                                         # (z, layer)

    legs = g("legs", {})
    la = legs.get("a", (-4, 0, "flat"))
    lb = legs.get("b", (3, 0, "flat"))
    la = tuple(la) + ("flat",) * (3 - len(la))
    lb = tuple(lb) + ("flat",) * (3 - len(lb))
    layers.append((20, draw_leg(ch, (cx + 2, hip_y), lb[0], lb[1] + hop, lb[2], True, cx)))
    layers.append((30, draw_leg(ch, (cx - 2, hip_y), la[0], la[1] + hop, la[2], False, cx)))

    # torso, drawn upright and then leaned
    t = blank()
    ws, wh = ch.ws, ch.wh
    for y in range(y0, y1 + 1):
        f = (y - y0) / max(y1 - y0, 1)
        half = ws + (wh - ws) * f + puff * math.sin(math.pi * min(f * 1.25, 1.0)) * 0.5 + (puff * 0.25)
        x0, x1 = int(round(cx - half)), int(round(cx + half)) - 1
        if y == y0:
            x0 += 1; x1 -= 1
        rect(t, x0, y, x1, y, ch.top)
        rect(t, x0, y, x0 + 1, y, ch.top_sh)
        px(t, x1, y, ch.top_hi)
    ch.detail(t, cx, y0, y1, hip_y, p)
    t = shear_rows(t, y0, hip_y, lean)
    layers.append((40, outline(t)))

    # arms
    arms = g("arms", {})
    wsp = ws + (puff + 1) // 2
    for key, sx in (("b", wsp - 1), ("a", -wsp + 1)):
        spec = dict(ch.arms[key]); spec.update(arms.get(key, {}))
        S = (tx + sx, y0 + 2)
        H = (tx + spec["h"][0], y0 + spec["h"][1])
        z = spec.get("z", 70 if key == "a" else 69)
        layers.append((z, draw_arm(ch, S, H, BENDS[spec.get("el", "down")], z < 40,
                                   spec.get("hand", "fist"))))

    # head
    hd = heads[ch.name]
    hx_, hy_ = g("head", (0, 0))
    img = hd.variant(g("eyes", "glow"), g("mouth", None),
                     img=getattr(hd, "yell", None) if g("mouth", None) == "yell" else None)
    ox, oy = 0, 0
    if ch.name == "stagiair" and g("cap", True):
        img, ox, oy = with_cap(img)
    tilt = g("tilt", 0)
    H_ = blank()
    ax, ay = hd.anchor
    over(H_, img, M + tx + hx_ - ax - ox, M + y0 + 1 + hy_ - ay - oy)
    if tilt:
        H_ = shear_rows(H_, y0 + 1 + hy_ - ay, y0 + 1 + hy_, tilt)
    layers.append((60, H_))

    for (z, kind, x, y, kw) in g("things", []):
        layers.append((z, THINGS[kind](tx + x, y0 + y, **kw)))
    for (z, kind, x, y, kw) in g("floor", []):            # relative to the feet centre
        layers.append((z, THINGS[kind](cx + x, GROUND + y, **kw)))

    out = blank()
    for z, lyr in sorted(layers, key=lambda q: q[0]):
        over(out, lyr)
    spill = out.copy()
    if g("tell", False):
        out[edge(out[..., 3], eight=True)] = (*TELL, 255)
    cell = out[M:M + CH, M:M + CW].copy()
    spill[M:M + CH, M:M + CW] = 0
    if spill[..., 3].any():
        ys, xs = np.nonzero(spill[..., 3])
        print(f"  ! {ch.name} {p.get('_tag', '?')}: {len(xs)} px outside the cell "
              f"(x {xs.min() - M}..{xs.max() - M}, y {ys.min() - M}..{ys.max() - M})")
    return cell


def cap_thing(x, y, tilt=0):
    a = blank()
    c, ox, oy = cap_layer(40, 28, tilt=tilt)
    over(a, c, M + x - 20 - ox, M + y - 27 - oy)
    return a


THINGS = dict(
    tray=tray, tray_side=tray_side, cup=cup, blob=blob, clipboard=clipboard, ticket=ticket,
    puffs=lambda x, y, pts=(), col=(226, 232, 244): puffs([(x + a, y + b, s) for a, b, s in pts], col),
    cap=cap_thing,
    watch=lambda x, y: bare(lambda a: (rect(a, x, y, x + 1, y + 1, (255, 208, 70)), px(a, x, y, (255, 250, 200)))),
    spark=lambda x, y: bare(lambda a: (px(a, x, y, PAPER), px(a, x - 2, y - 2, PAPER), px(a, x + 2, y - 2, PAPER),
                                       px(a, x, y - 3, PAPER))),
)


# ------------------------------------------------------------------ the three colleagues
def klant_detail(t, cx, y0, y1, hip, p):
    coat_sh = K.top_sh
    for y in range(y0, min(y0 + 9, y1)):
        rect(t, cx + 1, y, cx + 3, y, (236, 240, 232))
        px(t, cx, y, coat_sh, True); px(t, cx + 4, y, coat_sh, True)
    for y in range(y0 + 1, min(y0 + 8, y1)):
        px(t, cx + 2, y, (176, 48, 60))                     # the tie
    by = y0 + 10
    if by < y1 - 1:
        for x in range(cx - 9, cx + 9):
            px(t, x, by, coat_sh, True)
        px(t, cx + 2, by, (255, 220, 120), True)
        for y in range(by + 1, y1 + 1):
            px(t, cx + 2, y, coat_sh, True)
    for x in range(cx - 10, cx + 10):
        px(t, x, y1, coat_sh, True)
    n = p.get("tails", 0)                                   # coat tails flying behind
    for i in range(n):
        x = cx - K.wh - 1 - i
        top = y1 - 5 + (i * 2) // 3 - (1 if i > 2 else 0)
        rect(t, x, top - i // 2, x, y1 - 1 - i, K.top if i % 3 else coat_sh)


def stagiair_detail(t, cx, y0, y1, hip, p):
    sh = S.top_sh
    for x in range(cx - 10, cx + 10):
        px(t, x, y0, sh, True)
        px(t, x, y1, sh, True)
    for y in range(y0, min(y0 + 9, y1)):                    # the rucksack straps
        px(t, cx - 4, y, (64, 70, 108), True)
        px(t, cx + 5, y, (64, 70, 108), True)
    for i in range(3):                                      # a green lanyard and a badge
        px(t, cx - 1 + i, y0 + 1 + i, (52, 206, 120), True)
        px(t, cx + 4 - i, y0 + 1 + i, (52, 206, 120), True)
    rect(t, cx + 1, y0 + 4, cx + 2, y0 + 6, (250, 250, 246))
    px(t, cx + 1, y0 + 4, (52, 206, 120)); px(t, cx + 2, y0 + 4, (52, 206, 120))
    if y1 - y0 > 11:
        for x in range(cx - 2, cx + 4):
            px(t, x, y0 + 10, sh, True)


def pm_detail(t, cx, y0, y1, hip, p):
    white = (246, 246, 250)
    vee = [(cx - 1, cx + 4), (cx, cx + 3), (cx, cx + 3), (cx + 1, cx + 2), (cx + 1, cx + 2)]
    for i, (x0, x1) in enumerate(vee):
        if y0 + i < y1:
            rect(t, x0, y0 + i, x1, y0 + i, white)
            px(t, x0 - 1, y0 + i, PM.top_hi, True); px(t, x1 + 1, y0 + i, PM.top_hi, True)
    coral = (255, 104, 96)
    for i in range(1, 5):
        px(t, cx + 1, y0 + i, coral); px(t, cx + 2, y0 + i, coral)
    rect(t, cx + 1, y0 + 5, cx + 2, y0 + 7, (250, 250, 246))
    px(t, cx + 1, y0 + 5, coral); px(t, cx + 2, y0 + 5, coral)
    px(t, cx + 2, y0 + 10, PM.top_hi, True)
    for x in range(cx - 9, cx + 9):
        px(t, x, y1, PM.top_sh, True)


K = Char(name="klant", neck=34, hip=48, skirt=6, ws=7, wh=8, leg=12, leg_w=4, arm=10,
         top=(214, 174, 104), top_sh=(160, 118, 66), top_hi=(238, 204, 140), sleeve=(214, 174, 104),
         pants=(104, 84, 60), pants_sh=(76, 60, 46), shoe=(150, 76, 40), shoe_sh=(112, 56, 34),
         shoe_hi=(206, 120, 70), sole=(70, 40, 30), shoe_h=3, shoe_len=6, short_sleeve=False, cuff=False,
         detail=klant_detail,
         arms=dict(a=dict(h=(-2, 7), el="back"), b=dict(h=(7, 12))))
S = Char(name="stagiair", neck=36, hip=49, skirt=1, ws=7, wh=7, leg=11, leg_w=4, arm=10,
         top=(210, 216, 230), top_sh=(150, 160, 186), top_hi=(240, 244, 250), sleeve=(210, 216, 230),
         pants=(64, 76, 128), pants_sh=(46, 54, 94), shoe=(240, 244, 248), shoe_sh=(184, 192, 208),
         shoe_hi=(255, 255, 255), sole=(120, 130, 156), shoe_h=3, shoe_len=6, short_sleeve=False, cuff=False,
         detail=stagiair_detail,
         arms=dict(a=dict(h=(5, 10), z=70), b=dict(h=(10, 10), z=50)))
PM = Char(name="pm", neck=33, hip=47, skirt=1, ws=6, wh=6, leg=13, leg_w=3, arm=10,
          top=(58, 78, 150), top_sh=(40, 52, 106), top_hi=(96, 122, 200), sleeve=(58, 78, 150),
          pants=(48, 56, 104), pants_sh=(36, 40, 76), shoe=(196, 52, 80), shoe_sh=(140, 38, 62),
          shoe_hi=(255, 130, 150), sole=(90, 24, 44), shoe_h=2, shoe_len=5, short_sleeve=False, cuff=False,
          detail=pm_detail,
          arms=dict(a=dict(h=(-3, 10), el="back", z=50), b=dict(h=(1, 6), z=69)))

TRAY = lambda x=9, y=9, **kw: (55, "tray", x, y, kw)
CLIP = lambda x=-3, y=8, z=68, **kw: (z, "clipboard", x, y, kw)
BREATH = lambda x, y: (80, "puffs", x, y, dict(pts=((0, 0, 2), (3, -2, 2), (6, 0, 1), (4, 2, 1))))


def klant_rows():
    w = dict
    idle = [
        w(),
        w(bob=1, head=(1, 1), arms=w(a=w(h=(0, 4), el="down")), things=[(72, "watch", -2, 5, {})]),
        w(bob=1, head=(1, 1), arms=w(a=w(h=(0, 4), el="down"), b=w(h=(4, 4), hand="point_l")),
          things=[(66, "watch", -2, 5, {})]),
        w(head=(1, 0), tilt=-1, arms=w(a=w(h=(0, 4), el="down"), b=w(h=(5, 1), hand="point_l")),
          things=[(72, "watch", -2, 5, {}), (80, "spark", -1, 1, {})]),
    ]
    walk = [
        w(lean=2, bob=1, legs=w(a=(-7, 0), b=(6, 0, "up")), arms=w(a=w(h=(-1, 8)), b=w(h=(4, 12)))),
        w(lean=2, bob=-1, legs=w(a=(-2, 0), b=(2, 6)), arms=w(a=w(h=(-5, 10)), b=w(h=(7, 11)))),
        w(lean=2, bob=1, legs=w(a=(6, 0, "up"), b=(-7, 0)), arms=w(a=w(h=(-9, 9)), b=w(h=(11, 9)))),
        w(lean=2, bob=-1, legs=w(a=(2, 6), b=(-2, 0)), arms=w(a=w(h=(-5, 10)), b=w(h=(8, 11)))),
    ]
    windup = [
        w(lean=-3, bob=1, head=(-1, 0), legs=w(a=(-6, 0), b=(6, 0, "up")),
          arms=w(a=w(h=(-10, 9), el="back", z=10), b=w(h=(4, 8), el="back"))),
        w(tell=True, lean=-7, bob=5, hipx=4, head=(-2, 1), tilt=-2, mouth="yell",
          legs=w(a=(-8, 0), b=(9, 0, "up")),
          arms=w(a=w(h=(-11, 6), el="up", z=10), b=w(h=(10, -8), el="fwd", z=72)),
          floor=[(80, "puffs", 0, 0, dict(pts=((14, -2, 2), (12, -5, 2), (15, -6, 1), (-13, -1, 2), (-14, -4, 1)),
                                          col=(176, 182, 204)))]),
    ]
    strike = [
        w(lean=8, drop=2, bob=1, hipx=-4, head=(2, 2), mouth="yell", tails=4,
          legs=w(a=(-10, 0, "down"), b=(7, 5)),
          arms=w(a=w(h=(-13, 5), el="up", z=10), b=w(h=(13, 3), el="down"))),
        w(lean=8, drop=2, bob=0, hipx=-4, head=(2, 2), mouth="yell", tails=5,
          legs=w(a=(6, 4), b=(-9, 1, "down")),
          arms=w(a=w(h=(-12, 3), el="up", z=10), b=w(h=(13, 5), el="down"))),
    ]
    recover = [
        w(lean=6, drop=4, bob=3, hipx=-3, head=(2, 6), mouth="yell", legs=w(a=(-7, 0), b=(6, 0)),
          arms=w(a=w(h=(-6, 12), hand="open"), b=w(h=(7, 12), hand="open")),
          things=[BREATH(11, 0)]),
    ]
    hit = [
        w(lean=-5, hipx=3, head=(-3, -1), tilt=-3, eyes="shut", mouth="yell", legs=w(a=(-5, 0), b=(6, 3)),
          arms=w(a=w(h=(-14, -1), z=10, hand="open_l"), b=w(h=(14, -2), hand="open"))),
    ]
    fr = lambda **k: w(eyes="plain", **k)
    freed = [
        fr(legs=w(a=(-5, 0), b=(4, 0)), arms=w(a=w(h=(-9, -5), el="back"), b=w(h=(7, 12)))),
        fr(bob=-1, tilt=1, legs=w(a=(-2, 0), b=(1, 3)), arms=w(a=w(h=(-9, -7), el="back"), b=w(h=(6, 12)))),
        fr(legs=w(a=(4, 0), b=(-5, 0)), arms=w(a=w(h=(-9, -5), el="back"), b=w(h=(5, 12)))),
        fr(bob=-1, tilt=-1, legs=w(a=(1, 3), b=(-2, 0)), arms=w(a=w(h=(-9, -7), el="back"), b=w(h=(6, 12)))),
    ]
    return [idle, walk, windup, strike, recover, hit, freed]


def stagiair_rows():
    w = dict
    idle = [
        w(things=[TRAY()]),
        w(bob=1, things=[TRAY(9, 9)]),
        w(hop=2, things=[TRAY(9, 8, jig=1)], arms=w(a=w(h=(5, 9)), b=w(h=(10, 9)))),
        w(bob=1, eyes="shut", things=[TRAY(9, 10)], arms=w(a=w(h=(5, 11)), b=w(h=(10, 11)))),
    ]
    walk = [
        w(lean=3, legs=w(a=(-7, 4, "down"), b=(4, 0)), things=[TRAY(10, 9)]),
        w(lean=3, bob=1, legs=w(a=(-1, 1), b=(1, 0)), things=[TRAY(10, 10, jig=1)],
          arms=w(a=w(h=(5, 11)), b=w(h=(10, 11)))),
        w(lean=3, legs=w(a=(4, 0), b=(-7, 4, "down")), things=[TRAY(10, 9)]),
        w(lean=3, bob=1, legs=w(a=(1, 0), b=(-1, 1)), things=[TRAY(10, 10, jig=1)],
          arms=w(a=w(h=(5, 11)), b=w(h=(10, 11)))),
    ]
    windup = [
        w(bob=3, lean=-1, head=(0, 1), legs=w(a=(-6, 0), b=(5, 0)), things=[TRAY(6, 9)],
          arms=w(a=w(h=(3, 10)), b=w(h=(8, 10)))),
        w(tell=True, lean=-3, bob=-3, hipx=3, puff=8, head=(-2, -3), tilt=-2, mouth="puff",
          legs=w(a=(-8, 0), b=(7, 0)),
          things=[(75, "tray", 4, 10, dict(jig=1)),
                  (80, "puffs", 10, 1, dict(pts=((0, 2, 2), (1, -1, 2), (-1, -4, 2), (3, -6, 2), (2, -10, 2),
                                                (5, -13, 2), (4, -17, 1), (6, -20, 2), (-5, 1, 1), (6, -2, 1)))),
                  (80, "puffs", -2, 11, dict(pts=((0, 0, 2),), col=SKIN)),
                  (80, "puffs", 10, 11, dict(pts=((0, 0, 2),), col=SKIN))],
          arms=w(a=w(h=(-2, 11), el="back", z=70), b=w(h=(11, 11), el="fwd", z=71))),
    ]
    strike = [
        w(bob=-1, lean=1, mouth="open", legs=w(a=(-5, 0), b=(4, 0)),
          things=[(75, "tray", 12, -5, dict(tilt=-3, jig=2)), (76, "blob", 16, -14, {}), (76, "blob", 7, -13, {})],
          arms=w(a=w(h=(6, 3), z=70, hand="open"), b=w(h=(13, 1), z=69, hand="open"))),
        w(hop=2, mouth="open", legs=w(a=(-6, 0), b=(5, 0)),
          things=[(75, "tray", 3, -29, dict(cups=0, tilt=2)), (76, "cup", -13, -22, dict(lying=-1)),
                  (76, "cup", 13, -24, dict(lying=1)), (76, "blob", -17, -10, {}), (76, "blob", 17, -12, {}),
                  (76, "blob", -7, -29, {}), (76, "blob", 12, -31, {}), (76, "blob", 18, 2, {}),
                  (76, "blob", -18, 3, {})],
          arms=w(a=w(h=(-14, -3), z=10, hand="open_l"), b=w(h=(14, -4), z=69, hand="open"))),
    ]
    recover = [
        w(lean=5, drop=3, bob=3, hipx=-1, head=(2, 5), mouth="open", legs=w(a=(-6, 0), b=(5, 0)),
          arms=w(a=w(h=(-6, 12), hand="open", z=70), b=w(h=(7, 11), z=69)),
          things=[BREATH(11, 1)], floor=[(15, "tray", -12, -3, dict(cups=0, tilt=1))]),
    ]
    hit = [
        w(lean=-4, hipx=2, head=(-2, -1), tilt=-2, eyes="shut", mouth="open", cap=False, legs=w(a=(-5, 0), b=(6, 3)),
          things=[(75, "tray", 13, 8, dict(cups=1, tilt=3)), (76, "cup", 14, -1, dict(lying=1)),
                  (78, "cap", 0, -7, dict(tilt=-3)), (76, "blob", 17, 4, {})],
          arms=w(a=w(h=(-14, 0), z=10, hand="open_l"), b=w(h=(13, -1), z=69, hand="open"))),
    ]
    fr = lambda **k: w(eyes="plain", **k)
    side = lambda y=4: (72, "tray_side", 9, y, {})
    freed = [
        fr(legs=w(a=(-5, 0), b=(4, 0)), things=[side()], arms=w(a=w(h=(-9, -5), el="back"), b=w(h=(8, 11), z=74))),
        fr(bob=-1, tilt=1, legs=w(a=(-2, 0), b=(1, 3)), things=[side()],
           arms=w(a=w(h=(-9, -7), el="back"), b=w(h=(8, 11), z=74))),
        fr(legs=w(a=(4, 0), b=(-5, 0)), things=[side()], arms=w(a=w(h=(-9, -5), el="back"), b=w(h=(8, 11), z=74))),
        fr(bob=-1, tilt=-1, legs=w(a=(1, 3), b=(-2, 0)), things=[side()],
           arms=w(a=w(h=(-9, -7), el="back"), b=w(h=(8, 11), z=74))),
    ]
    return [idle, walk, windup, strike, recover, hit, freed]


def pm_rows():
    w = dict
    idle = [
        w(things=[CLIP()]),
        w(bob=1, head=(0, 1), things=[CLIP(-1, 4)], arms=w(a=w(h=(-2, 7)), b=w(h=(4, 8)))),
        w(bob=1, head=(0, 1), things=[CLIP(-1, 4)], arms=w(a=w(h=(-2, 7)), b=w(h=(4, 4), hand="point_l", z=72))),
        w(eyes="shut", things=[CLIP(-1, 5)], arms=w(a=w(h=(-2, 8)), b=w(h=(5, 7)))),
    ]
    walk = [
        w(lean=1, legs=w(a=(-6, 0, "down"), b=(6, 0, "up")), things=[CLIP()], arms=w(b=w(h=(2, 11)))),
        w(lean=1, bob=-1, legs=w(a=(-1, 3), b=(1, 0)), things=[CLIP()], arms=w(b=w(h=(6, 11)))),
        w(lean=1, legs=w(a=(6, 0, "up"), b=(-6, 0, "down")), things=[CLIP()], arms=w(b=w(h=(10, 9)))),
        w(lean=1, bob=-1, legs=w(a=(1, 0), b=(-1, 3)), things=[CLIP()], arms=w(b=w(h=(6, 11)))),
    ]
    windup = [
        w(lean=-1, things=[CLIP(2, 7, thumb=False), (75, "ticket", -11, 0, {})],
          arms=w(a=w(h=(-10, 3), z=70), b=w(h=(3, 9), z=50))),
        w(tell=True, lean=-4, bob=1, hipx=5, head=(0, 0), tilt=-1, legs=w(a=(-8, 0), b=(8, 0, "up")),
          things=[CLIP(-2, 9, z=45, thumb=False), (75, "ticket", -8, -16, dict(big=True))],
          arms=w(a=w(h=(-9, -8), z=70), b=w(h=(13, 1), hand="point", z=69))),
    ]
    strike = [
        w(lean=4, hipx=0, legs=w(a=(-7, 1, "down"), b=(6, 0)),
          things=[CLIP(7, 9, thumb=False), (75, "ticket", 13, 2, {})],
          arms=w(a=w(h=(8, 3), z=70, hand="open"), b=w(h=(8, 11), z=50))),
        w(lean=6, drop=1, hipx=1, head=(1, 1), legs=w(a=(-8, 3, "down"), b=(6, 0)),
          things=[CLIP(5, 10, thumb=False)],
          arms=w(a=w(h=(9, 9), z=70, hand="open"), b=w(h=(6, 12), z=50))),
    ]
    recover = [
        w(lean=5, drop=3, bob=1, head=(1, 3), mouth="open", legs=w(a=(-5, 0), b=(5, 0)),
          things=[CLIP(5, 15, z=72, tilt=1, thumb=False), BREATH(10, 0)],
          arms=w(a=w(h=(-5, 12), z=70, hand="open"), b=w(h=(5, 12), z=69))),
    ]
    hit = [
        w(lean=-3, hipx=5, head=(-1, -1), tilt=-1, eyes="shut", mouth="open", legs=w(a=(-5, 0), b=(6, 3)),
          things=[(75, "clipboard", 11, -13, dict(tilt=-3, thumb=False))],
          arms=w(a=w(h=(-13, 0), z=10, hand="open_l"), b=w(h=(10, -1), z=69, hand="open"))),
    ]
    fr = lambda **k: w(eyes="plain", **k)
    dang = lambda y=15: CLIP(-5, y, z=72, thumb=False)
    freed = [
        fr(legs=w(a=(-5, 0), b=(4, 0)), things=[dang()], arms=w(a=w(h=(-5, 12), z=70), b=w(h=(8, -5), z=73))),
        fr(bob=-1, tilt=1, legs=w(a=(-2, 0), b=(1, 3)), things=[dang()],
           arms=w(a=w(h=(-5, 12), z=70), b=w(h=(8, -6), z=73))),
        fr(legs=w(a=(4, 0), b=(-5, 0)), things=[dang()], arms=w(a=w(h=(-5, 12), z=70), b=w(h=(8, -5), z=73))),
        fr(bob=-1, tilt=-1, legs=w(a=(1, 3), b=(-2, 0)), things=[dang()],
           arms=w(a=w(h=(-5, 12), z=70), b=w(h=(8, -6), z=73))),
    ]
    return [idle, walk, windup, strike, recover, hit, freed]


def sheet(rows, cols=4):
    a = np.zeros((len(rows) * CH, cols * CW, 4), np.uint8)
    for r, frames in enumerate(rows):
        for c, f in enumerate(frames):
            a[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = f
    return a


def enemy_sheet(ch, heads, rows):
    names = ["idle", "walk", "windup", "strike", "recover", "hit", "freed"]
    out = []
    for name, frames in zip(names, rows):
        out.append([render(ch, heads, _tag=f"{name}{i}", **f) for i, f in enumerate(frames)])
    return sheet(out)


# ------------------------------------------------------------------ Mike (pixel edits on the repo frames)
def to_blue(a):
    """The polo from teal to a clear blue; everything else keeps its hue."""
    out = a.copy()
    for col in {tuple(c) for c in a.reshape(-1, 4) if c[3]}:
        h, s, v = colorsys.rgb_to_hsv(col[0] / 255, col[1] / 255, col[2] / 255)
        if 0.46 < h < 0.58 and s > 0.35:
            r, g, b = colorsys.hsv_to_rgb(h + 0.07, min(1.0, s * 0.8), min(1.0, v * 1.42))
            out[(a == col).all(-1)] = (int(r * 255), int(g * 255), int(b * 255), 255)
    return out


def mike_cell(frame, dx=0):
    """A 40-wide repo frame in a cell: feet on the bottom row, centred."""
    ys = np.nonzero(frame[..., 3])[0]
    f = frame[:ys.max() + 1]
    c = np.zeros((CH, CW, 4), np.uint8)
    over(c, f, (CW - f.shape[1]) // 2 + dx, CH - f.shape[0])
    return c


def mike_finish(c):
    """Blue polo, saturation up, and a light 1 px contour outside the ink so he reads at a glance."""
    return outline(saturate(to_blue(c), 1.3, 1.02), MIKE_RIM)


def mike_grow(f):
    """Mike four pixels taller (two rows of polo, two of trouser), so he is not lost in a crowd."""
    polo = (f[..., 0] == 36) & (f[..., 1] == 140) & (f[..., 2] == 162) & (f[..., 3] > 0)
    rt = int(np.nonzero(polo.any(1))[0].max())
    last = int(np.nonzero(f[..., 3].any(1))[0].max())
    rl = last - 4
    rows = list(range(0, rt + 1)) + [rt, rt] + list(range(rt + 1, rl + 1)) + [rl, rl] + list(range(rl + 1, last + 1))
    return f[rows]


def mike_rows():
    idle_src = Image.open(THEME / "characters" / "speler-idle.png").convert("RGBA")
    n = idle_src.width // 40
    idle_f = [load_frame("speler-idle", n, i) for i in range(n)]
    walk_f = [load_frame("speler", 4, i) for i in range(4)]
    is_open = lambda f: int(f[32, 17, :3].sum()) < 120 and int(f[31, 17, :3].sum()) < 120
    eyes_open = [f for f in idle_f if is_open(f)]
    eyes_shut = [f for f in idle_f if not is_open(f)]
    a, b = eyes_open[0], eyes_open[1] if len(eyes_open) > 1 else eyes_open[0]
    blink = eyes_shut[0] if eyes_shut else a
    idle = [mike_finish(mike_cell(mike_grow(f))) for f in (a, b, a, blink)]
    walk = [mike_finish(mike_cell(mike_grow(f))) for f in walk_f]

    sleeve, sleeve_hi = (36, 140, 162), (96, 200, 214)

    def base(frame):
        f = frame.copy()
        f[42:48, 9:13] = 0                     # the two arm stubs go; the torso edge stays
        f[42:48, 29:34] = 0
        return mike_grow(f)

    def arm(c, shoulder, hand, ball=False, open_=False):
        lyr = np.zeros((CH + 2 * M, CW + 2 * M, 4), np.uint8)
        sx, sy = shoulder
        hx, hy = hand
        mx, my = (sx + hx) / 2, (sy + hy) / 2
        thick(lyr, (sx, sy), (mx, my), 3, sleeve)
        thick(lyr, (mx, my), (hx, hy), 3, SKIN)
        px(lyr, sx, sy - 1, sleeve_hi)
        rect(lyr, hx - 1, hy - 1, hx + 1, hy + 1, (255, 214, 178))
        if open_:
            px(lyr, hx + 2, hy - 1, (255, 214, 178)); px(lyr, hx + 2, hy + 1, (255, 214, 178))
        lyr = outline(lyr)
        over(c, lyr[M:M + CH, M:M + CW])
        if ball:
            bl = stress_ball()
            over(c, bl, max(hx - bl.shape[1] // 2 - 3, 1), hy - bl.shape[0] + 1)

    def lean_cell(c, amount, y_top, y_pivot):
        big = np.zeros((CH + 2 * M, CW + 2 * M, 4), np.uint8)
        big[M:M + CH, M:M + CW] = c
        return shear_rows(big, y_top, y_pivot, amount)[M:M + CH, M:M + CW]

    oy = CH - 61                                # frame row -> cell row (above the added rows)
    ox = (CW - 40) // 2
    # arm back: the ball held high behind, the body rocked back, the other arm out front
    c0 = lean_cell(mike_cell(base(walk_f[0]), dx=4), -3, 17 + oy, 54 + oy)
    arm(c0, (30 + ox + 2, 45 + oy), (36 + ox + 2, 42 + oy), open_=True)
    arm(c0, (11 + ox + 2, 44 + oy), (6 + ox + 1, 38 + oy), ball=True)
    # arm forward, releasing: the body thrown over the front foot, an open hand at full reach
    c1 = lean_cell(mike_cell(base(walk_f[1]), dx=-1), 4, 17 + oy, 54 + oy)
    arm(c1, (12 + ox + 1, 45 + oy), (6 + ox, 49 + oy))
    arm(c1, (30 + ox + 2, 44 + oy), (38 + ox, 41 + oy), open_=True)
    c0, c1 = mike_finish(c0), mike_finish(c1)
    hx, hy = 38 + ox, 41 + oy                   # a short swoosh behind the throwing hand
    for (dx_, dy_) in ((-3, -6), (-1, -6), (1, -5), (-6, -5), (-8, -3)):
        if c1[hy + dy_, hx + dx_, 3] == 0:
            c1[hy + dy_, hx + dx_] = (*PAPER, 255)
    throw = [c0, c1]
    return [idle, walk, throw]


# ------------------------------------------------------------------ small things
def stress_ball():
    b = np.asarray(Image.open(THEME / "projectiles" / "stressball.png").convert("RGBA")).copy()
    b[b[..., 3] < 128] = 0
    b[..., 3][b[..., 3] > 0] = 255
    ys, xs = np.nonzero(b[..., 3])
    b = b[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return saturate(b, 1.3, 1.03)


def disc(n, r):
    ys, xs = np.mgrid[0:n, 0:n]
    c = (n - 1) / 2
    return (xs - c) ** 2 + (ys - c) ** 2 <= r * r


def shot_coffee():
    """One splash of the ring: a round drop with a crown of three small drops (9x9)."""
    a = np.zeros((9, 9, 4), np.uint8)
    a[disc(9, 4.3)] = (*INK, 255)                 # a dark rim
    a[disc(9, 3.4)] = (255, 84, 150, 255)         # the enemy's hot ring
    a[disc(9, 2.4)] = (255, 222, 160, 255)        # a bright latte core
    a[4:6, 4:6] = (214, 128, 60, 255)
    a[3, 3] = (255, 255, 255, 255)
    return a


def shot_ticket():
    """The ticket, pointing right (13x9): a paper slip with a notched tail and an arrow nose."""
    a = np.zeros((9, 13, 4), np.uint8)
    body = np.zeros((9, 13), bool)
    for y in range(1, 8):
        x1 = 9 + (3 - abs(y - 4))             # the nose
        body[y, 1:min(x1, 12)] = True
    body[4, 1] = False; body[3, 1] = body[5, 1] = True; body[4, 2] = False      # the notch
    a[body] = (*PAPER, 255)
    rim = body & ~(np.pad(body, 1)[2:, 1:-1] & np.pad(body, 1)[:-2, 1:-1]
                   & np.pad(body, 1)[1:-1, 2:] & np.pad(body, 1)[1:-1, :-2])
    a[rim] = (*MAGENTA, 255)
    a[3, 4:8] = (255, 150, 196, 255)
    a[5, 4:7] = (255, 150, 196, 255)
    a = outline(a, (120, 10, 70))
    return a


HEART = ["..###.###..",
         ".#########.",
         "###########",
         "###########",
         "###########",
         ".#########.",
         "..#######..",
         "...#####...",
         "....###....",
         ".....#....."]
HW, HH, HX, HY = 15, 16, 2, 4
CRACK = [(5, 1), (5, 2), (6, 3), (5, 4), (4, 5), (5, 6), (6, 7), (5, 8), (5, 9)]
BOLT = [(6, 2), (5, 3), (4, 4), (5, 4), (6, 4), (5, 5), (4, 6)]


def heart(kind, fill="full"):
    """kind: red, backup, overworked; fill: full, half (left half filled), empty.

    Shape carries the meaning: red is a plain heart, backup has two plug pins on top and a bolt,
    overworked is cracked with its right half dropped one pixel.
    """
    a = np.zeros((HH, HW, 4), np.uint8)
    m = np.zeros((HH, HW), bool)
    for y, row in enumerate(HEART):
        for x, ch in enumerate(row):
            if ch == "#":
                m[HY + y + (1 if kind == "overworked" and x >= 6 else 0), HX + x] = True
    pm_ = np.pad(m, 1)
    ring = m & ~(pm_[2:, 1:-1] & pm_[:-2, 1:-1] & pm_[1:-1, 2:] & pm_[1:-1, :-2])
    ys, xs = np.mgrid[0:HH, 0:HW]
    pal = dict(red=(RED, (255, 156, 146), (172, 34, 62), (104, 110, 136)),
               backup=(AMBER, (255, 244, 176), (218, 136, 30), (150, 120, 70)),
               overworked=(OVERWORKED, (150, 138, 196), (70, 62, 108), (92, 84, 128)))[kind]
    base, hi, lo, ringc = pal
    hollow = (36, 38, 54)
    a[m] = (*base, 255)
    a[m & (xs + ys >= HX + HY + 11)] = (*lo, 255)
    a[HY + 1, HX + 2] = a[HY + 2, HX + 1] = a[HY + 1, HX + 3] = (*hi, 255)
    if fill != "full":
        gone = m & (xs >= HX + 6) if fill == "half" else m
        a[gone] = (*hollow, 255)
        a[gone & ring] = (*ringc, 255)
        if fill == "half":
            a[m & (xs == HX + 5)] = (*INK, 255)
    if kind == "backup":
        for x, y in BOLT:
            if fill == "full" or (fill == "half" and x <= 4) or fill == "empty":
                a[HY + y, HX + x] = ((116, 58, 10, 255) if fill != "empty" else (*ringc, 255))
            elif fill == "half":
                a[HY + y, HX + x] = (*ringc, 255)
        for x in (3, 7):
            a[HY - 2:HY, HX + x] = (232, 232, 220, 255)
    if kind == "overworked":
        for x, y in CRACK:
            if m[HY + y, HX + x]:
                a[HY + y, HX + x] = (*INK, 255)
        a[HY, HX + 5] = 0
    return outline(a, INK, eight=True)


def hearts_strip():
    order = [("red", "full"), ("red", "half"), ("red", "empty"), ("backup", "full"), ("backup", "half"),
             ("overworked", "full"), ("overworked", "half"), ("overworked", "empty")]
    a = np.zeros((HH, HW * 8, 4), np.uint8)
    for i, (k, f) in enumerate(order):
        a[:, i * HW:(i + 1) * HW] = heart(k, f)
    return a


def pickup(kind):
    """A heart to pick up: the HUD shape on a 15x16 tile with a light rim and a glint."""
    h = heart(kind)
    ys, xs = np.nonzero(h[..., 3])
    h = h[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a = outline(pad(h, 1), PAPER if kind == "red" else (255, 244, 176))
    a[3, a.shape[1] - 4] = (255, 255, 255, 255) if a[3, a.shape[1] - 4, 3] else a[3, a.shape[1] - 4]
    return a


# ------------------------------------------------------------------ room and props
def calm_prop(path, s=0.72, v=0.9, tint=(0.97, 0.99, 1.06)):
    a = np.asarray(Image.open(THEME / path).convert("RGBA")).copy()
    a[a[..., 3] < 255] = 0
    ys, xs = np.nonzero(a[..., 3])
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a = saturate(a, s, v)
    rgb = a[..., :3].astype(float) * np.array(tint)
    a[..., :3] = np.clip(rgb, 0, 255)
    return outline(pad(a, 1))


def room():
    rng = np.random.default_rng(17)
    a = np.asarray(Image.open(THEME / "room" / "base.png").convert("RGBA")).copy()
    a[:57] = saturate(a[:57], 0.8, 0.78)
    a[:, :17] = saturate(a[:, :17], 0.8, 0.78)
    a[:, 464:] = saturate(a[:, 464:], 0.8, 0.78)
    a[264:] = saturate(a[264:], 0.8, 0.78)
    ys, xs = np.mgrid[57:264, 17:464]
    tile = ((xs - 17) // 24 + (ys - 57) // 24) % 2
    fl = np.where(tile[..., None] == 0, (36, 41, 58), (39, 45, 63)).astype(float)
    fl += rng.integers(-1, 2, fl.shape[:2])[..., None] * 1.2          # carpet grain
    seam = ((xs - 17) % 24 == 0) | ((ys - 57) % 24 == 0)
    fl[seam] = (29, 33, 47)
    dx = np.abs(xs - 240) / 223
    dy = np.abs(ys - 160) / 103
    far = np.maximum(dx, dy)
    fl *= np.where(far > 0.94, 0.84, np.where(far > 0.82, 0.92, 1.0))[..., None]
    fl[(ys - 57) < 3] *= 0.8                                          # the wall's contact shadow
    a[57:264, 17:464, :3] = np.clip(fl, 0, 255)
    a[57:264, 17:464, 3] = 255
    dress_floor(a)
    a[56, 17:464, :3] = INK                                           # a crisp skirting line
    a[57:264, 16, :3] = INK
    a[57:264, 464, :3] = INK
    a[264, 16:465, :3] = INK

    # the door in the back wall (centre top)
    door = np.asarray(Image.open(THEME / "room" / "door-locked.png").convert("RGBA")).copy()
    door = outline(pad(saturate(door, 0.9, 0.95), 1))
    over(a, door, 240 - door.shape[1] // 2, 57 - door.shape[0] + 1)
    rect_abs(a, 226, 57, 254, 58, (58, 64, 86))                       # its threshold
    # the two doorways the colleagues use (left and right, at floor level)
    for side in (0, 1):
        x0 = 3 if side == 0 else 465
        y0, y1 = 126, 166
        rect_abs(a, x0, y0, x0 + 11, y1, (8, 8, 14))
        rect_abs(a, x0, y0 - 2, x0 + 11, y0 - 1, (86, 96, 122))       # the frame
        rect_abs(a, x0, y1 + 1, x0 + 11, y1 + 2, (86, 96, 122))
        for y in range(y0, y1 + 1):                                   # a little light spilling out
            for i in range(4):
                xx = (x0 + 11 - i) if side == 0 else (x0 + i)
                if (xx + y) % 2 == 0 and i < 3:
                    a[y, xx, :3] = (20 + 5 * (3 - i), 24 + 6 * (3 - i), 40 + 8 * (3 - i))
        mx0 = 17 if side == 0 else 456                                # a mat on the floor
        rect_abs(a, mx0, y0 + 2, mx0 + 6, y1 - 2, (52, 60, 84))
        rect_abs(a, mx0 + (5 if side == 0 else 0), y0 + 2, mx0 + (6 if side == 0 else 1), y1 - 2, (66, 76, 104))
    return a


def dress_floor(a):
    """A little more office, all flat on the floor or the wall (nothing to walk into)."""
    # a rug in the middle: a muted plum, so blue Mike and the blue-grey colleagues lift off it
    x0, y0, x1, y1 = 150, 132, 330, 206
    rect_abs(a, x0, y0, x1, y1, (30, 26, 44))
    rect_abs(a, x0 + 1, y0 + 1, x1 - 1, y1 - 1, (58, 46, 74))
    rect_abs(a, x0 + 4, y0 + 4, x1 - 4, y1 - 4, (92, 70, 110))
    rect_abs(a, x0 + 5, y0 + 5, x1 - 5, y1 - 5, (52, 42, 68))
    for (cx_, cy_) in ((x0 + 12, y0 + 12), (x1 - 12, y0 + 12), (x0 + 12, y1 - 12), (x1 - 12, y1 - 12)):
        rect_abs(a, cx_ - 2, cy_ - 2, cx_ + 2, cy_ + 2, (92, 70, 110))
        rect_abs(a, cx_ - 1, cy_ - 1, cx_ + 1, cy_ + 1, (52, 42, 68))
    for (cx_, cy_) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):       # nipped corners
        a[cy_, cx_, :3] = (36, 41, 58)
    for y in range(y0 + 2, y1 - 1, 2):                                # a fringe on the short ends
        a[y, x0 - 1, :3] = (112, 96, 138); a[y, x1 + 1, :3] = (112, 96, 138)
    # cable covers from the two desks to the nearest wall, each ending in a floor box
    for (cx_, ya, yb) in ((150, 58, 116), (366, 240, 263)):
        rect_abs(a, cx_ - 2, ya, cx_ + 2, yb, (24, 26, 38))
        rect_abs(a, cx_ - 1, ya, cx_ + 1, yb, (74, 82, 106))
        rect_abs(a, cx_, ya, cx_, yb, (100, 110, 138))
        for y in range(ya + 3, yb, 6):
            rect_abs(a, cx_ - 1, y, cx_ + 1, y, (52, 58, 78))
    rect_abs(a, 146, 112, 154, 119, (24, 26, 38)); rect_abs(a, 147, 113, 153, 118, (92, 100, 126))
    rect_abs(a, 149, 115, 151, 116, (30, 32, 46))
    # the back wall: an air grille, a shelf of binders, a green lamp over the door, a socket
    rect_abs(a, 34, 27, 64, 41, (22, 24, 32)); rect_abs(a, 35, 28, 63, 40, (92, 104, 106))
    for y in range(30, 40, 2):
        rect_abs(a, 37, y, 61, y, (40, 46, 52))
    bx = 288
    rect_abs(a, bx - 2, 45, bx + 38, 47, (22, 24, 32)); rect_abs(a, bx - 1, 45, bx + 37, 46, (120, 126, 128))
    for i, (col, h, wd) in enumerate((((150, 78, 76), 13, 4), ((72, 112, 150), 12, 4), ((168, 150, 86), 13, 5),
                                      ((84, 140, 116), 11, 4), ((150, 78, 76), 13, 4), ((126, 130, 140), 9, 6))):
        rect_abs(a, bx, 45 - h - 1, bx + wd, 44, (22, 24, 32))
        rect_abs(a, bx + 1, 45 - h, bx + wd - 1, 44, col)
        rect_abs(a, bx + 1, 45 - h + 2, bx + wd - 1, 45 - h + 3, (226, 226, 214))
        bx += wd + (3 if i == 3 else 1)
    rect_abs(a, 233, 18, 247, 21, (22, 24, 32)); rect_abs(a, 234, 19, 246, 20, (70, 226, 140))
    rect_abs(a, 238, 19, 242, 20, (200, 255, 220))
    rect_abs(a, 147, 47, 153, 53, (22, 24, 32)); rect_abs(a, 148, 48, 152, 52, (150, 158, 160))
    a[50, 149, :3] = (40, 44, 52); a[50, 151, :3] = (40, 44, 52)


def rect_abs(a, x0, y0, x1, y1, col):
    a[y0:y1 + 1, x0:x1 + 1, :3] = col
    a[y0:y1 + 1, x0:x1 + 1, 3] = 255


# ------------------------------------------------------------------ output
STYLE = {
    "name": "A",
    "cell": [CW, CH],
    "heart": [HW, HH],
    "hud": {"color": "#14121c", "line": "#3c445a", "slot": "#3b4558"},
    "clear": "#14121c",
    "shadow": "#06060c8c",
    "walk": [24, 64, 456, 258],
    "spawn_doors": [[20, 150], [460, 150]],
    "props": [
        {"file": "prop-desk.png", "pos": [132, 124], "solid": [38, 10]},
        {"file": "prop-desk.png", "pos": [348, 236], "solid": [38, 10]},
        {"file": "prop-plant.png", "pos": [436, 92], "solid": [12, 6]},
        {"file": "prop-cooler.png", "pos": [58, 94], "solid": [16, 6]},
    ],
    "player_start": [240, 200],
    "pickups": [[110, 210], [370, 190]],
    "glitch": ["#4fe3d0", "#9a6bff"],
}


def save(a, name, where=OUT):
    Image.fromarray(a).save(where / name, optimize=True)
    return a


def paste(dst, a, cx, feet):
    over(dst, a, int(cx - a.shape[1] // 2), int(feet - a.shape[0]))


def shadow(dst, cx, feet, rx, ry=3):
    ys, xs = np.mgrid[0:dst.shape[0], 0:dst.shape[1]]
    m = ((xs - cx) / rx) ** 2 + ((ys - feet) / ry) ** 2 <= 1
    dst[m, :3] = (dst[m, :3] * 0.45 + np.array((6, 6, 12)) * 0.55).astype(np.uint8)


def check(room_a, sheets, props, small, hearts):
    """The whole set at 2x: the room in use on top, every sheet below on the carpet colour."""
    scene = room_a.copy()
    scene[:18, :, :3] = (20, 18, 28); scene[:18, :, 3] = 255
    scene[17, :, :3] = (60, 68, 90)
    for i in range(8):
        over(scene, hearts[:, i * HW:(i + 1) * HW], 5 + i * 15 + (5 if i >= 3 else 0) + (5 if i >= 5 else 0), 1)
    cell = lambda sh, r, c: sh[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]
    things = []
    for pr in STYLE["props"]:
        things.append((pr["pos"][1], props[pr["file"]], pr["pos"][0], 9))
    things += [
        (200, cell(sheets["player"], 2, 1), 240, 12),
        (158, cell(sheets["klant"], 2, 1), 78, 12),
        (128, cell(sheets["stagiair"], 3, 1), 300, 12),
        (176, cell(sheets["pm"], 2, 1)[:, ::-1], 404, 12),
        (244, cell(sheets["klant"], 6, 0), 160, 12),
        (246, cell(sheets["stagiair"], 2, 1), 282, 12),
        (236, cell(sheets["pm"], 1, 0)[:, ::-1], 430, 12),
        (112, cell(sheets["klant"], 3, 0), 214, 12),
        (232, cell(sheets["stagiair"], 6, 1), 52, 12),
    ]
    for (y, a, x, rx) in sorted(things, key=lambda q: q[0]):
        shadow(scene, x, y - 1, rx if rx != 9 else a.shape[1] // 2 - 2, 3 if rx != 9 else 2)
        paste(scene, a, x, y)
    for (x, y) in ((276, 178), (300, 176), (324, 174)):
        paste(scene, small["ball"], x, y)
    for (x, y) in ((334, 100), (322, 76), (280, 74), (268, 104), (330, 128), (274, 130)):
        paste(scene, small["shot-stagiair"], x, y)
    for (x, y) in ((362, 152), (330, 158)):
        paste(scene, small["shot-pm"][:, ::-1], x, y)
    paste(scene, small["pickup-heart"], 110, 210)
    paste(scene, small["pickup-backup"], 370, 190)

    carpet = (36, 41, 58, 255)
    gap = 8
    sw = 4 * CW
    W = max(480, 4 * sw + 5 * gap)
    Hs = 7 * CH
    board = np.zeros((270 + gap + Hs + gap, W, 4), np.uint8)
    board[:] = carpet
    over(board, scene, (W - 480) // 2, 0)
    y0 = 270 + gap
    for i, k in enumerate(("player", "klant", "stagiair", "pm")):
        x0 = gap + i * (sw + gap)
        sh = sheets[k]
        # faint cell guides so empty frames and the anchor are visible
        for r in range(sh.shape[0] // CH):
            for c in range(4):
                board[y0 + r * CH:y0 + (r + 1) * CH, x0 + c * CW:x0 + (c + 1) * CW, :3] = \
                    (39, 45, 63) if (r + c) % 2 else (33, 37, 53)
        over(board, sh, x0, y0)
    # the small things under Mike's sheet, and the props
    x = gap
    yb = y0 + 3 * CH + 12
    for k in ("ball", "shot-stagiair", "shot-pm", "pickup-heart", "pickup-backup"):
        over(board, small[k], x, yb)
        x += small[k].shape[1] + 6
    over(board, hearts, gap, yb + 24)
    x = gap
    for k in ("prop-desk.png", "prop-plant.png", "prop-cooler.png"):
        over(board, props[k], x, yb + 50)
        x += props[k].shape[1] + 8
    # the same small things at 4x would not fit; the heads of the tells do: wind-up frames again, bigger
    big = Image.fromarray(board).resize((board.shape[1] * 2, board.shape[0] * 2), Image.NEAREST)
    return np.asarray(big)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    heads = make_heads()
    sheets = {
        "player": sheet(mike_rows()),
        "klant": enemy_sheet(K, heads, klant_rows()),
        "stagiair": enemy_sheet(S, heads, stagiair_rows()),
        "pm": enemy_sheet(PM, heads, pm_rows()),
    }
    save(sheets["player"], "player.png")
    save(sheets["klant"], "enemy-klant.png")
    save(sheets["stagiair"], "enemy-stagiair.png")
    save(sheets["pm"], "enemy-pm.png")

    small = {
        "ball": outline(pad(stress_ball(), 1), SHOT_RIM) if stress_ball().shape[0] <= 10 else stress_ball(),
        "shot-stagiair": shot_coffee(),
        "shot-pm": shot_ticket(),
        "pickup-heart": pickup("red"),
        "pickup-backup": pickup("backup"),
    }
    for k, a in small.items():
        save(a, f"{k}.png")
    hearts = save(hearts_strip(), "hearts.png")

    props = {
        "prop-desk.png": calm_prop("room/desk.png"),
        "prop-plant.png": calm_prop("room/plant.png", s=0.85, v=0.92),
        "prop-cooler.png": calm_prop("room/cooler.png", s=0.8, v=0.9),
    }
    for k, a in props.items():
        save(a, k)
    room_a = save(room(), "room.png")
    (OUT / "style.json").write_text(json.dumps(STYLE, indent=2) + "\n")
    save(check(room_a, sheets, props, small, hearts), "check.png", HERE)
    for f in sorted(OUT.iterdir()):
        if f.suffix == ".png":
            im = Image.open(f)
            print(f"{f.name:22s} {im.width}x{im.height}  {f.stat().st_size} B")


if __name__ == "__main__":
    main()
