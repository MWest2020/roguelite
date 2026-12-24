#!/usr/bin/env python3
"""Style preview B, "late-shift noir": every file of preview/styles/b/ plus check.png.

Run (deterministic, no random draws at all):
    cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/build.py

Method: the repository's own Theme B sprites are the base (characters/speler.png,
speler-idle.png, de-klant.png, de-stagiair.png, de-projectmanager.png, room/base.png, desk.png,
plant.png, cooler.png, door-open.png, side-door-open.png, projectiles/stressball.png). Each
character is cut into head / torso / legs, re-posed (bands moved, sheared, scaled; new arms,
legs and hand props drawn as pixel limbs), and only then turned into a noir silhouette: a dark
blue-black body, a one-pixel rim light on the top and the facing side, a dim back edge so the
shape never melts into the floor, and the signal colours (possessed teal eyes, Mike's orange
hair, what a hand holds) left bright. The room is relit in two ramps (blue-black to fluorescent
cyan-green, blue-black to desk-lamp amber).

The engine draws room -> props/characters -> light.png (multiply) -> glow.png (add) -> HUD.
room.png is stored "pre-divided": room = (target - glow) / light, so the room on screen is
exactly the two-ramp target while light.png and glow.png stay free to tint the characters
(mildly: the darkest light.png value is about 0.74, so a rim light survives the dark).
"""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
THEME = REPO / "themes" / "b_helpdesk"
OUT = REPO / "preview" / "styles" / "b"
W, H = 480, 270
CELL = (48, 68)
HEART = (15, 16)

# ---------------------------------------------------------------- palette
INK = (20, 18, 28)
PAPER = (244, 241, 232)
TEAL = (45, 226, 196)
TEAL_HI = (190, 255, 240)
VIOLET = (107, 63, 216)
MAGENTA = (255, 46, 136)
SHOT_RIM = (168, 240, 255)
RED = (229, 72, 77)
AMBER = (250, 200, 70)
OVERWORKED = (92, 84, 130)
COOL = np.array([(7, 9, 18), (11, 16, 30), (17, 27, 45), (25, 43, 62), (38, 70, 84),
                 (66, 120, 116), (124, 190, 160), (206, 246, 208)], float)
WARM = np.array([(7, 9, 18), (26, 15, 20), (58, 30, 22), (104, 56, 24), (166, 96, 32),
                 (226, 150, 54), (250, 200, 96), (255, 236, 170)], float)
RIM_COOL = (150, 240, 200)
RIM_HOT = (226, 255, 240)
RIM_SOFT = (104, 170, 150)
RIM_WARM = (255, 190, 90)
RIM_MIKE = (255, 226, 150)
BACK_COOL = (38, 70, 84)
BACK_WARM = (120, 66, 36)
DARK0 = np.array((10, 13, 26), float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16

# ---------------------------------------------------------------- room layout
TUBE = (360, 30)        # the working tube (back wall, right)
DEAD = (120, 30)        # the dead tube (back wall, left): only glow-flicker.png lights it
DESK_LAMP = (10, -37)   # the bulb, relative to prop-desk.png's bottom-centre
PROPS = [
    {"file": "prop-desk.png", "pos": [128, 106], "solid": [40, 10]},
    {"file": "prop-desk.png", "pos": [118, 236], "solid": [40, 10]},
    {"file": "prop-plant.png", "pos": [412, 94], "solid": [14, 6]},
    {"file": "prop-cooler.png", "pos": [62, 84], "solid": [16, 6]},
]
LAMPS = [(p["pos"][0] + DESK_LAMP[0], p["pos"][1] + DESK_LAMP[1]) for p in PROPS[:2]]
PLAYER_START = [240, 196]
PICKUPS = [[92, 176], [384, 196]]
SHADOW_ANCHOR = [33, 5]

# ---------------------------------------------------------------- layers (RGBA + a flag)
# A work layer is (WK, WK, 5): RGBA and a flag (0 body, 1 bright hand prop, 2 half-bright).
WK, FX, FY = 128, 64, 108   # the feet stand on row FY, centred on column FX


def new():
    return np.zeros((WK, WK, 5), np.uint8)


def over(dst, *srcs):
    for s in srcs:
        m = s[..., 3] > 0
        dst[m] = s[m]
    return dst


def stack(*ls):
    return over(new(), *ls)


def shift(a, dx, dy):
    out = new()
    h, w = a.shape[:2]
    ys0, ys1 = max(0, dy), min(h, h + dy)
    xs0, xs1 = max(0, dx), min(w, w + dx)
    out[ys0:ys1, xs0:xs1] = a[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def rows(a, y0, y1):
    out = new()
    out[max(0, y0):y1 + 1] = a[max(0, y0):y1 + 1]
    return out


def shear(a, k, pivot=FY):
    """Lean: every row slides sideways by k pixels per row above the pivot."""
    out = new()
    for y in range(WK):
        out[y] = np.roll(a[y], int(round(k * (pivot - y))), axis=0)
    return out


def scale(a, sx, sy, ax=FX, ay=FY):
    ys, xs = np.mgrid[0:WK, 0:WK]
    sxs = np.round(ax + (xs - ax) / sx).astype(int)
    sys_ = np.round(ay + (ys - ay) / sy).astype(int)
    ok = (sxs >= 0) & (sxs < WK) & (sys_ >= 0) & (sys_ < WK)
    out = new()
    out[ok] = a[sys_[ok], sxs[ok]]
    return out


def paint(layer, fn, flag=0):
    im = Image.new("RGBA", (WK, WK), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im))
    arr = np.asarray(im)
    m = arr[..., 3] > 0
    layer[m, :4] = arr[m]
    layer[m, 3] = 255
    layer[m, 4] = flag
    return layer


def limb(layer, pts, w, col, end=None, endr=2.2, flag=0):
    """A pixel limb: a thick polyline with an ink outline and, at its end, a hand or a shoe."""
    r = w / 2

    def fn(d):
        d.line(pts, fill=INK, width=w + 2, joint="curve")
        for x, y in pts:
            d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), fill=INK)
        x, y = pts[-1]
        if end:
            d.ellipse((x - endr - 1, y - endr - 1, x + endr + 1, y + endr + 1), fill=INK)
        d.line(pts, fill=col, width=w, joint="curve")
        for px, py in pts:
            d.ellipse((px - r, py - r, px + r, py + r), fill=col)
        if end:
            d.ellipse((x - endr, y - endr, x + endr, y + endr), fill=end)
    return paint(layer, fn, flag)


def sticker(layer, small, cx, cy, tilt=0, flag=1):
    """Paste a small RGBA drawing (a tray, a clipboard, a cap), rotated, centred on (cx, cy)."""
    im = Image.fromarray(small)
    if tilt:
        im = im.rotate(tilt, Image.NEAREST, expand=True)
    arr = np.asarray(im)
    x0, y0 = int(round(cx - arr.shape[1] / 2)), int(round(cy - arr.shape[0] / 2))
    m = arr[..., 3] > 0
    sub = layer[y0:y0 + arr.shape[0], x0:x0 + arr.shape[1]]
    sub[m, :4] = arr[m]
    sub[m, 4] = flag
    return layer


def small(w, h, fn):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im))
    return np.asarray(im).copy()


class Char:
    """A base sprite strip on work layers, with its ground shadow stripped."""

    def __init__(self, file, n, cx, feet, neck, hip, glow_rows=None):
        im = np.asarray(Image.open(THEME / "characters" / file).convert("RGBA"))
        w = im.shape[1] // n
        self.ox, self.oy = FX - cx, FY - feet
        self.neck, self.hip = neck + self.oy, hip + self.oy
        self.frames = []
        for i in range(n):
            f = im[:, i * w:(i + 1) * w].copy()
            f[(f[..., :3] == (10, 12, 20)).all(-1)] = 0
            f[f[..., 3] < 128] = 0
            if glow_rows:   # lenses that should carry the possessed glow
                y0, y1, col = glow_rows
                band = f[y0:y1 + 1]
                band[(band[..., :3] == col).all(-1)] = (*TEAL_HI, 255)
            lay = new()
            lay[self.oy:self.oy + f.shape[0], self.ox:self.ox + w, :4] = f
            lay[FY + 1:] = 0   # stray shadow-edge pixels below the feet row
            self.frames.append(lay)

    def P(self, *pts):
        return [(x + self.ox, y + self.oy) for x, y in pts]

    def parts(self, i):
        f = self.frames[i]
        return rows(f, 0, self.neck), rows(f, self.neck + 1, self.hip), rows(f, self.hip + 1, WK - 1)

    def erase(self, lay, x0, x1, y0, y1, ink_x=None):
        """Remove a limb that sticks out (base coordinates) and close the edge with ink."""
        lay = lay.copy()
        lay[y0 + self.oy:y1 + self.oy + 1, x0 + self.ox:x1 + self.ox + 1] = 0
        if ink_x is not None:
            col = lay[y0 + self.oy:y1 + self.oy + 1, ink_x + self.ox]
            col[col[:, 3] > 0] = (*INK, 255, 0)
        return lay


# ---------------------------------------------------------------- the noir treatment
def noir(lay, rim, back, keep, possessed=True, hot=0, eye=1.0, halo=1, sat=0.62, base=DARK0, accent=0.66):
    """Silhouette + rim light. hot=1: the rim runs round the whole shape; hot=2: and a danger
    contour outside it (the held wind-up frame)."""
    al = lay[..., 3] > 0
    flag = lay[..., 4]
    rgb = lay[..., :3].astype(float)
    tm = al & (rgb[..., 1] > 180) & (rgb[..., 2] > 150) & (rgb[..., 0] < 140)
    cm = al & (np.abs(rgb - np.array(TEAL_HI)).sum(-1) < 6)
    if not possessed:
        rgb[tm] = (58, 44, 52)
        rgb[cm] = (226, 222, 210)
        tm = np.zeros_like(tm)
        cm = np.zeros_like(cm)
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    out = np.array(base, float) + (sat * rgb + (1 - sat) * lum[..., None] * np.array((0.8, 0.98, 1.2))) * keep
    f1, f2 = flag == 1, flag == 2
    out[f1] = rgb[f1] * 0.96
    out[f2] = DARK0 * 0.5 + rgb[f2] * accent
    up = al & ~np.roll(al, 1, 0)
    right = al & ~np.roll(al, -1, 1)
    left = al & ~np.roll(al, 1, 1)
    down = al & ~np.roll(al, -1, 0)
    lit = up | right
    if hot:
        lit |= left
    dark = (left | down) & ~lit
    inner = al & ~lit & (np.roll(lit, 1, 0) | np.roll(lit, -1, 1))
    rimc = np.array(RIM_HOT if hot and rim == RIM_COOL else rim, float)
    out[inner & ~f1] = out[inner & ~f1] * 0.72 + rimc * 0.28
    out[dark & ~f1] = back
    out[lit & ~f1] = rimc
    out[tm] = np.array(TEAL) * eye + DARK0 * (1 - eye)
    out[cm] = np.array(TEAL_HI) * eye + DARK0 * (1 - eye)
    res = np.zeros((WK, WK, 4), np.uint8)
    res[..., :3] = np.clip(out, 0, 255)
    res[al, 3] = 255
    if possessed and halo:   # the glow bleeds one pixel (two when hot) into the dark
        g = (tm | cm).astype(float)
        h = np.zeros_like(g)
        rad = 2 if hot == 2 else 1
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                dist = abs(dx) + abs(dy)
                if 0 < dist <= rad:
                    h = np.maximum(h, np.roll(np.roll(g, dy, 0), dx, 1) * (0.5 if dist == 1 else 0.28))
        h[tm | cm] = 0
        h *= eye
        inside = al & (h > 0)
        res[inside, :3] = (res[inside, :3] * (1 - h[inside, None]) + np.array(TEAL) * h[inside, None]).astype(np.uint8)
        outside = ~al & (h > 0)
        res[outside, :3] = TEAL
        res[outside, 3] = (h[outside] * 200).astype(np.uint8)
    if hot == 2:
        solid = res[..., 3] == 255
        ring = ~solid & (np.roll(solid, 1, 0) | np.roll(solid, -1, 0) | np.roll(solid, 1, 1) | np.roll(solid, -1, 1))
        ring[FY + 1:] = False
        res[ring] = (*MAGENTA, 255)
    return res


def to_cell(res, name):
    """Crop a work canvas to the cell (bottom-centre anchored); nudge sideways if a lunge is wider."""
    ys, xs = np.where(res[..., 3] > 0)
    x0, x1 = FX - CELL[0] // 2, FX + CELL[0] // 2 - 1
    dx = 0
    if xs.max() > x1:
        dx = x1 - xs.max()
    if xs.min() + dx < x0:
        dx = x0 - xs.min() if xs.max() + (x0 - xs.min()) <= x1 else dx
    if dx:
        res = np.roll(res, dx, axis=1)
        xs = xs + dx
    if xs.min() < x0 or xs.max() > x1 or ys.min() < FY - CELL[1] + 1 or ys.max() > FY:
        print(f"WARNING {name}: clipped (x {xs.min() - x0}..{xs.max() - x0}, y {ys.min() - (FY - CELL[1] + 1)}..{ys.max() - (FY - CELL[1] + 1)})")
    return res[FY - CELL[1] + 1:FY + 1, x0:x1 + 1]


def fx_layer(fn):
    im = Image.new("RGBA", (WK, WK), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im))
    return np.asarray(im)


def comp(a, b):
    """b over a (RGBA uint8 arrays, straight alpha)."""
    ia, ib = Image.fromarray(a), Image.fromarray(b)
    ia.alpha_composite(ib)
    return np.asarray(ia).copy()


# ================================================================ the Customer (dash)
K = Char("de-klant.png", 4, cx=18, feet=57, neck=27, hip=47, glow_rows=(17, 22, (213, 227, 214)))
COAT, SKIN_K, TROU_K, SHOE_K = (172, 162, 140), (242, 173, 123), (69, 65, 52), (88, 52, 38)


def klant(row, i):
    P = K.P
    fx = None
    if row == "idle":          # a breath, then he taps his watch
        h, t, l = K.parts(0)
        dy = (0, 1, 0, 0)[i]
        body = stack(l, shift(t, 0, dy), shift(h, 0, dy + (1 if i >= 2 else 0)))
        if i >= 2:
            tap = 0 if i == 2 else -3
            limb(body, P((22, 33), (24, 40), (15, 38)), 4, COAT, end=SKIN_K)          # the watch arm
            paint(body, lambda d: d.rectangle((*P((17, 36))[0], *P((18, 38))[0]), fill=(236, 240, 236)), 1)
            limb(body, P((10, 33), (8, 30 + tap), (15, 33 + tap)), 4, COAT, end=SKIN_K)  # the tapping hand
    elif row == "walk":        # the stomp: the contact frames sink a pixel
        body = K.frames[i]
        if i in (1, 3):
            h, t, l = K.parts(i)
            body = stack(l, shift(t, 0, 1), shift(h, 0, 1))
    elif row == "windup":
        h, t, l = K.parts(0)
        if i == 0:             # rocks back
            up = shear(stack(shift(t, -1, 1), shift(h, -1, 1)), -0.09)
            back = limb(new(), P((9, 34), (3, 38), (7, 43)), 4, COAT, end=SKIN_K)
            body = stack(back, l, up)
        else:                  # leans back and digs in: rear knee bent, front leg braced far forward
            legs = new()
            limb(legs, P((15, 47), (10, 51), (8, 54)), 5, TROU_K, end=SHOE_K)
            limb(legs, P((19, 47), (25, 51), (30, 54)), 5, TROU_K, end=SHOE_K)
            up = shear(stack(shift(t, -1, 3), shift(h, 0, 3)), -0.15)
            back = limb(new(), P((7, 37), (0, 40), (5, 45)), 4, COAT, end=SKIN_K)
            front = limb(new(), P((15, 38), (20, 43), (15, 45)), 4, COAT, end=SKIN_K)
            body = stack(back, legs, up, front)
    elif row == "strike":
        h, t, l = K.parts(0)
        legs = new()
        if i == 0:             # the lunge: head down and forward, fist out
            limb(legs, P((15, 47), (8, 51), (3, 54)), 5, TROU_K, end=SHOE_K)
            limb(legs, P((21, 47), (27, 50), (27, 54)), 5, TROU_K, end=SHOE_K)
            up = shear(stack(shift(t, 3, 1), shift(h, 4, 2)), 0.16)
            back = limb(new(), P((17, 37), (10, 40)), 4, COAT, end=SKIN_K)
            front = limb(new(), P((28, 36), (39, 34)), 4, COAT, end=SKIN_K)
        else:                  # flat out, both feet off the floor
            limb(legs, P((16, 47), (10, 49), (5, 51)), 5, TROU_K, end=SHOE_K)
            limb(legs, P((22, 47), (29, 50), (33, 53)), 5, TROU_K, end=SHOE_K)
            up = shear(stack(shift(t, 3, 2), shift(h, 5, 3)), 0.2)
            back = limb(new(), P((19, 39), (11, 42)), 4, COAT, end=SKIN_K)
            front = limb(new(), P((31, 38), (39, 36)), 4, COAT, end=SKIN_K)

            def fx(d):
                for x0, y, n in ((0, 20, 6), (-2, 31, 7), (1, 40, 5)):
                    (ax, ay), = P((x0, y))
                    d.line((ax, ay, ax + n, ay), fill=(*RIM_COOL, 255))
                    d.point((ax - 2, ay), fill=(*RIM_SOFT, 255))
        body = stack(back, legs, up, front)
    elif row == "recover":     # bent double, hands on his knees, out of breath
        h, t, l = K.parts(0)
        up = stack(shift(t, 1, 3), shift(h, 4, 8))
        body = stack(l, up)
        limb(body, P((12, 39), (10, 45), (13, 50)), 4, COAT, end=SKIN_K)
        limb(body, P((21, 40), (24, 46), (22, 50)), 4, COAT, end=SKIN_K)

        def fx(d):
            for x, y, c in ((35, 36, RIM_SOFT), (37, 33, RIM_SOFT), (36, 30, BACK_COOL)):
                d.point(P((x, y))[0], fill=(*c, 255))
    elif row == "hit":         # snapped back, arms flung out
        h, t, l = K.parts(1)
        up = shear(stack(shift(t, -1, 0), shift(h, -2, -1)), -0.13)
        back = limb(new(), P((6, 35), (-1, 30), (-4, 21)), 4, COAT, end=SKIN_K)
        body = stack(back, l, up)
        limb(body, P((19, 36), (27, 31), (31, 22)), 4, COAT, end=SKIN_K)
    else:                      # freed: plain eyes, a slow walk, a hand scratching the back of his head
        h, t, l = K.parts(i)
        body = stack(l, t, shift(h, 1, 1))
        limb(body, P((11, 33), (3, 28), (7, 15 + i % 2)), 4, COAT, end=SKIN_K)
    return body, fx


# ================================================================ the Intern (ring)
S = Char("de-stagiair.png", 4, cx=19, feet=55, neck=27, hip=41)
HOOD, SKIN_S, CAP, CAP_D, CAP_HI = (179, 182, 181), (241, 170, 120), (206, 74, 64), (140, 46, 52), (244, 130, 104)


def cap_small():
    def fn(d):
        d.polygon(((1, 9), (1, 5), (5, 1), (19, 1), (23, 5), (23, 9)), fill=CAP, outline=INK)
        d.line((3, 5, 5, 3, 17, 3), fill=CAP_HI)
        d.line((2, 8, 22, 8), fill=CAP_D)
        d.polygon(((21, 7), (33, 8), (33, 10), (21, 10)), fill=CAP_D, outline=INK)
    return small(35, 12, fn)


def tray_small(cups=3, spill=False):
    def fn(d):
        d.rectangle((1, 9, 24, 12), fill=(196, 152, 100), outline=INK)
        d.line((2, 10, 23, 10), fill=(232, 196, 140))
        for k in range(cups):
            x = 4 + k * 7
            d.rectangle((x - 1, 2, x + 4, 9), fill=INK)
            d.rectangle((x, 3, x + 3, 8), fill=(238, 242, 238))
            d.line((x, 3, x + 3, 3), fill=(120, 76, 50))
            d.line((x, 6, x + 3, 6), fill=(196, 140, 96))
    return small(26, 14, fn)


def stagiair(row, i):
    P = S.P
    fx = None
    cap = cap_small()

    def parts(f, armless=False, with_cap=True, cap_dx=0):
        h, t, l = S.parts(f)
        if armless:
            t = S.erase(t, 26, 39, 29, 41, ink_x=25)
        if with_cap:
            bob = 1 if f == 2 else 0
            sticker(h, cap, P((17 + cap_dx, 0))[0][0] + 0.5, P((0, 6 - bob))[0][1] + 0.5, flag=2)
        return h, t, l

    def tray(lay, cx, cy, tilt=0, cups=3):
        (x, y), = P((cx, cy))
        return sticker(lay, tray_small(cups), x, y - 3, tilt)

    if row == "idle":          # eager: bounces on his toes, the cups rattle
        h, t, l = parts(0)
        body = tray(stack(l, t, h), 28, 38)
        body = (body, shift(body, 0, -2), body, scale(body, 1.05, 0.95))[i]
    elif row == "walk":        # the scurry
        h, t, l = parts(i)
        body = tray(stack(l, t, h), 28, 38 - (0, 1, 0, 1)[i])
    elif row == "windup":
        h, t, l = parts(0, armless=True)
        if i == 0:             # pulls the tray in against his chest and ducks behind it
            up = stack(shift(t, 0, 1), shift(h, 0, 3))
            tray(up, 21, 38)
            limb(up, P((25, 33), (31, 37), (25, 41)), 4, HOOD, end=SKIN_S)
            body = shear(stack(l, up), -0.04)
        else:                  # hugs it and puffs right up: chest and cheeks swell
            up = stack(t, h)
            tray(up, 21, 36)
            limb(up, P((25, 31), (31, 35), (25, 40)), 4, HOOD, end=SKIN_S)
            up = scale(up, 1.17, 1.07, ay=S.hip)
            body = shear(stack(l, shift(up, 0, -1)), -0.05)

            def fx(d):          # steam off the cups
                for x, y in ((17, 25), (18, 23), (22, 24), (23, 21), (26, 25)):
                    d.point(P((x, y + 3))[0], fill=(*RIM_HOT, 255))
    elif row == "strike":
        h, t, l = parts(0, armless=True)
        if i == 0:             # flings the tray up over his head, arms in a Y
            body = scale(stack(l, t, h), 1.0, 1.05)
            limb(body, P((10, 30), (4, 24), (2, 15)), 4, HOOD, end=SKIN_S)
            limb(body, P((24, 30), (31, 24), (34, 15)), 4, HOOD, end=SKIN_S)
            tray(body, 18, -2, tilt=-8)
        else:                  # the tray tumbles, the cups are gone, coffee flies in a ring
            body = scale(stack(l, t, h), 1.05, 0.96)
            limb(body, P((9, 33), (3, 29), (0, 23)), 4, HOOD, end=SKIN_S)
            limb(body, P((26, 33), (32, 29), (35, 23)), 4, HOOD, end=SKIN_S)
            tray(body, 19, 0, tilt=24, cups=0)

            def fx(d):
                for x, y in ((-2, 8), (3, -4), (35, -3), (38, 9), (-2, 36), (38, 34), (30, -7), (10, -8)):
                    (ax, ay), = P((x, y))
                    d.rectangle((ax - 1, ay - 1, ax + 1, ay + 1), fill=(*MAGENTA, 255))
                    d.point((ax, ay), fill=(255, 224, 190, 255))
    elif row == "recover":     # spent: arms limp, head down, the empty tray on the floor
        h, t, l = parts(0, armless=True, cap_dx=-1)
        body = stack(l, shift(t, 0, 2), shift(h, 2, 5))
        limb(body, P((10, 35), (8, 41), (8, 47)), 4, HOOD, end=SKIN_S)
        limb(body, P((24, 35), (27, 41), (27, 47)), 4, HOOD, end=SKIN_S)
        tray(body, 36, 46, tilt=72, cups=0)
    elif row == "hit":         # knocked back, the cap jumps off, the tray tips
        h, t, l = parts(1, armless=True, with_cap=False)
        up = shear(stack(shift(t, -1, 0), shift(h, -2, 0)), -0.11)
        back = limb(new(), P((6, 32), (0, 29), (-3, 24)), 4, HOOD, end=SKIN_S)
        body = stack(back, l, up)
        limb(body, P((21, 33), (29, 30), (33, 25)), 4, HOOD, end=SKIN_S)
        (x, y), = P((16, -3))
        sticker(body, cap, x, y, tilt=18, flag=2)
        tray(body, 33, 42, tilt=-38, cups=2)
    else:                      # freed: no glow, no tray, a hand up under the cap
        h, t, l = parts(i)
        body = stack(l, t, shift(h, 1, 1))
        limb(body, P((10, 32), (2, 27), (5, 14 + i % 2)), 4, HOOD, end=SKIN_S)
    return body, fx


# ================================================================ the Project Manager (aimed shot)
PM = Char("de-projectmanager.png", 4, cx=19, feet=61, neck=30, hip=48)
SUIT, SKIN_P = (58, 57, 80), (238, 166, 117)


def clip_small():
    def fn(d):
        d.rectangle((0, 1, 8, 11), fill=(150, 108, 70), outline=INK)
        d.rectangle((2, 3, 6, 9), fill=(232, 232, 216))
        d.line((3, 1, 5, 1), fill=(120, 126, 140))
    return small(9, 12, fn)


def ticket_small():
    def fn(d):
        d.rectangle((0, 0, 7, 5), fill=PAPER, outline=MAGENTA)
    return small(8, 6, fn)


def pm(row, i):
    P = PM.P
    fx = None
    clip = clip_small()

    def board(lay, x, y, tilt=0):
        (ax, ay), = P((x, y))
        return sticker(lay, clip, ax, ay, tilt)

    def ticket(lay, x, y, tilt=0):
        (ax, ay), = P((x, y))
        return sticker(lay, ticket_small(), ax, ay, tilt)

    def parts(f, armless=False):
        h, t, l = PM.parts(f)
        if armless:
            t = PM.erase(t, 27, 39, 34, 42, ink_x=26)
        return h, t, l

    if row == "idle":          # a breath, then she checks her clipboard
        h, t, l = parts(0)
        if i < 2:
            body = board(stack(l, shift(t, 0, i), shift(h, 0, i)), 26, 39 + i)
        else:
            body = board(stack(l, t, shift(h, 1, 2)), 27, 35)
            limb(body, P((30, 40), (31, 36 - (i - 2) * 3)), 2, SUIT, end=SKIN_P, endr=1.5)
    elif row == "walk":        # the brisk step
        body = board(stack(*reversed(parts(i))), 26, 39 - (0, 1, 0, 1)[i])
    elif row == "windup":
        h, t, l = parts(0, armless=True)
        if i == 0:             # draws the ticket: the arm goes out and back, the other starts to point
            back = limb(new(), P((9, 35), (2, 32), (-1, 24)), 4, SUIT, end=SKIN_P)
            ticket(back, -1, 19)
            body = stack(back, l, t, h)
            limb(body, P((23, 36), (29, 41), (34, 39)), 4, SUIT, end=SKIN_P)
            body = shear(body, -0.03)
        else:                  # sinks into the stance: ticket arm high above her head, the other points at you
            legs = scale(l, 1.0, 0.72)
            back = limb(new(), P((8, 38), (0, 29), (2, 11)), 4, SUIT, end=SKIN_P)
            limb(back, P((2, 11), (4, 3)), 3, SKIN_P, end=SKIN_P)
            ticket(back, 6, -1, tilt=0)
            body = stack(back, legs, shift(t, 0, 3), shift(h, 2, 4))
            limb(body, P((23, 40), (31, 40), (38, 40)), 4, SUIT, end=SKIN_P)
            paint(body, lambda d: d.rectangle((*P((40, 39))[0], *P((42, 41))[0]), fill=INK))
            paint(body, lambda d: d.line((*P((40, 40))[0], *P((41, 40))[0]), fill=SKIN_P))
    elif row == "strike":
        h, t, l = parts(0, armless=True)
        if i == 0:             # the arm whips over the top, the ticket leaves the hand
            back = limb(new(), P((9, 36), (4, 41), (3, 46)), 4, SUIT, end=SKIN_P)
            body = shear(stack(back, l, shift(t, 1, 0), shift(h, 1, 1)), 0.07)
            limb(body, P((25, 35), (33, 27), (39, 21)), 4, SUIT, end=SKIN_P)
            ticket(body, 41, 16, tilt=40)
        else:                  # follow-through: the arm low and straight out, weight on the front foot
            back = limb(new(), P((9, 36), (2, 33), (-2, 29)), 4, SUIT, end=SKIN_P)
            body = shear(stack(back, l, shift(t, 1, 1), shift(h, 2, 2)), 0.12)
            limb(body, P((27, 38), (35, 42), (42, 45)), 4, SUIT, end=SKIN_P)
    elif row == "recover":     # slumped: head hangs, the throwing arm dangles
        h, t, l = parts(0, armless=True)
        body = stack(l, shift(t, 1, 2), shift(h, 3, 6))
        limb(body, P((24, 40), (28, 46), (28, 52)), 4, SUIT, end=SKIN_P)
        board(body, 11, 50, tilt=20)
    elif row == "hit":         # reels back, the clipboard flies
        h, t, l = parts(1, armless=True)
        up = shear(stack(shift(t, -1, 0), shift(h, -2, 0)), -0.11)
        back = limb(new(), P((6, 36), (1, 33), (-1, 28)), 4, SUIT, end=SKIN_P)
        body = stack(back, l, up)
        limb(body, P((21, 37), (29, 34), (34, 30)), 4, SUIT, end=SKIN_P)
        board(body, 33, 20, tilt=-30)

        def fx(d):
            for x, y in ((30, 9), (36, 33)):
                (ax, ay), = P((x, y))
                d.rectangle((ax, ay, ax + 3, ay + 2), fill=(196, 200, 190, 255))
    else:                      # freed: no glow, hugs the clipboard, a hand at her chin, looking about
        h, t, l = parts(i)
        body = board(stack(l, t, shift(h, (0, 1, 0, -1)[i], 1)), 22, 41)
        limb(body, P((24, 38), (30, 35), (27, 29 + i % 2)), 4, SUIT, end=SKIN_P)
    return body, fx


# ================================================================ Mike (the player)
M = Char("speler.png", 4, cx=19, feet=57, neck=41, hip=51)
MI = Char("speler-idle.png", 8, cx=19, feet=57, neck=41, hip=51)
SKIN_M = (245, 184, 138)


def mike(row, i):
    P = M.P
    if row == "idle":          # the repository's own idle: a breath (frames 0-1, 3) and a blink (6)
        return MI.frames[(0, 1, 6, 3)[i]], None
    if row == "walk":
        return M.frames[i], None
    h, t, l = M.parts(0)
    if i == 0:                 # wound up: leans back, the ball arm cocked behind his head
        t = M.erase(t, 5, 12, 42, 48)
        up = shear(stack(t, h), -0.07)
        body = stack(l, up)
        limb(body, P((12, 44), (6, 43), (2, 37)), 4, SKIN_M, end=SKIN_M)
        (x, y), = P((1, 33))
        paint(body, lambda d: (d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=SHOT_RIM),
                               d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=AMBER),
                               d.point((x - 1, y - 1), fill=(255, 240, 170))), 1)
        limb(body, P((27, 45), (32, 47)), 4, SKIN_M, end=SKIN_M)
    else:                      # released: weight forward, the arm straight out, the hand open
        _, _, l = M.parts(1)
        t = M.erase(t, 29, 34, 42, 48)
        up = shear(stack(shift(t, 1, 0), shift(h, 2, 1)), 0.06)
        back = limb(new(), P((13, 45), (8, 48)), 4, SKIN_M, end=SKIN_M)
        body = stack(back, l, up)
        limb(body, P((30, 44), (36, 43), (40, 42)), 4, SKIN_M, end=SKIN_M)
        (x, y), = P((43, 42))
        paint(body, lambda d: d.line((x - 1, y - 2, x, y - 2), fill=INK))
        paint(body, lambda d: d.line((x - 1, y + 2, x, y + 2), fill=INK))
    return body, None


# ---------------------------------------------------------------- sheets
ENEMY_ROWS = [("idle", 4), ("walk", 4), ("windup", 2), ("strike", 2), ("recover", 1), ("hit", 1), ("freed", 4)]


# each colleague its own value in the dark: the Customer's coat pale and warm-grey, the Intern
# mid with a bright cap, the PM the darkest with a bright clipboard
LOOK = {"klant": dict(keep=0.58, sat=0.8), "stagiair": dict(keep=0.46, sat=0.7), "pm": dict(keep=0.36, sat=0.62)}
RIM_FREED = (246, 208, 160)


def enemy_sheet(fn, name):
    sheet = np.zeros((CELL[1] * 7, CELL[0] * 4, 4), np.uint8)
    for r, (row, n) in enumerate(ENEMY_ROWS):
        for i in range(n):
            body, fx = fn(row, i)
            kw = dict(rim=RIM_COOL, back=BACK_COOL, accent=0.9, **LOOK[name])
            if row == "windup":
                kw.update(hot=i + 1)
            elif row == "strike":
                kw.update(hot=1)
            elif row == "recover":
                kw.update(rim=RIM_SOFT, eye=0.75)
            elif row == "hit":
                kw.update(eye=0.55)
            elif row == "freed":
                kw.update(rim=RIM_FREED, back=BACK_WARM, possessed=False, keep=0.8, sat=0.95, base=(24, 17, 20))
            res = noir(body, **kw)
            if fx:
                res = comp(res, fx_layer(fx))
            sheet[r * CELL[1]:(r + 1) * CELL[1], i * CELL[0]:(i + 1) * CELL[0]] = to_cell(res, f"{name} {row} {i}")
    return sheet


def player_sheet():
    sheet = np.zeros((CELL[1] * 3, CELL[0] * 4, 4), np.uint8)
    for r, (row, n) in enumerate((("idle", 4), ("walk", 4), ("throw", 2))):
        for i in range(n):
            body, _ = mike(row, i)
            res = noir(body, rim=RIM_MIKE, back=RIM_WARM, keep=0.94, possessed=False, sat=1.0, base=(16, 14, 22))
            sheet[r * CELL[1]:(r + 1) * CELL[1], i * CELL[0]:(i + 1) * CELL[0]] = to_cell(res, f"player {row} {i}")
    return sheet


# ---------------------------------------------------------------- small sprites
def edge(alpha, eight=False):
    m = np.pad(alpha > 0, 1)
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    if eight:
        n[1:, 1:] |= m[:-1, :-1]; n[:-1, :-1] |= m[1:, 1:]
        n[1:, :-1] |= m[:-1, 1:]; n[:-1, 1:] |= m[1:, :-1]
    return (n & ~m)[1:-1, 1:-1]


def outline(a, col, eight=False):
    a = a.copy()
    a[edge(a[..., 3], eight)] = (*col, 255)
    return a


def pad(a, p=1):
    return np.pad(a, ((p, p), (p, p), (0, 0)))


GLYPH = ["..###.###..", ".#########.", "###########", "###########", "###########",
         ".#########.", "..#######..", "...#####...", "....###....", ".....#....."]
HXO, HYO = 2, 4
CRACK = [(5, 1), (5, 2), (6, 3), (5, 4), (4, 5), (5, 6), (6, 7), (5, 8), (5, 9), (5, 10)]
BOLT = [(6, 2), (5, 3), (4, 4), (5, 4), (6, 4), (5, 5), (4, 6)]
HEART_KINDS = ["full", "half", "empty", "backup", "backup_half", "over", "over_half", "over_empty"]


def heart(kind):
    """One heart on a 15x16 cell. Shape carries the meaning: red is a plain heart; backup has two
    plug pins on top and a bolt; overworked is cracked, its right half dropped a pixel. A half is
    the left half filled and the right half a hollow ring; empty is the hollow ring alone."""
    ink, hollow, ring_c = (7, 9, 18), (17, 27, 45), (66, 86, 110)
    fam = "over" if kind.startswith("over") else "backup" if kind.startswith("backup") else "red"
    state = "half" if kind.endswith("half") else "empty" if kind.endswith("empty") else "full"
    base, lo, hi = {"red": (RED, (170, 40, 62), (255, 150, 140)),
                    "backup": (AMBER, (214, 140, 40), (255, 240, 170)),
                    "over": (OVERWORKED, (64, 58, 96), (132, 124, 170))}[fam]
    a = np.zeros((HEART[1], HEART[0], 4), np.uint8)
    m = np.zeros((HEART[1], HEART[0]), bool)
    for y, row in enumerate(GLYPH):
        for x, ch in enumerate(row):
            if ch == "#":
                m[HYO + y + (1 if fam == "over" and x >= 6 else 0), HXO + x] = True
    p = np.pad(m, 1)
    ring = m & ~(p[2:, 1:-1] & p[:-2, 1:-1] & p[1:-1, 2:] & p[1:-1, :-2])
    xs = np.arange(HEART[0])[None, :].repeat(HEART[1], 0)
    ys = np.arange(HEART[1])[:, None].repeat(HEART[0], 1)

    def fill(mask, col):
        a[mask] = (*col, 255)

    fill(m, base)
    fill(m & (xs + ys >= HXO + HYO + 11), lo)
    a[HYO + 1, HXO + 2] = a[HYO + 2, HXO + 1] = (*hi, 255)
    if fam == "red":
        a[HYO + 1, HXO + 3] = (*hi, 255)
    if fam == "backup":
        for x, y in BOLT:
            a[HYO + y, HXO + x] = (110, 58, 14, 255)
    if state != "full":
        gone = m & (xs >= HXO + 6) if state == "half" else m
        fill(gone, hollow)
        fill(gone & ring, ring_c if fam != "backup" else (150, 110, 50))
        if state == "half":
            fill(m & (xs == HXO + 5), ink)
    if fam == "backup":   # the two plug pins
        for x in (3, 7):
            a[HYO - 2:HYO, HXO + x] = (226, 226, 214, 255)
    if fam == "over":
        for x, y in CRACK:
            if m[HYO + y, HXO + x]:
                a[HYO + y, HXO + x] = (*ink, 255)
        a[HYO, HXO + 5] = 0
    return outline(a, ink, eight=True)


def hearts_sheet():
    return np.concatenate([heart(k) for k in HEART_KINDS], axis=1)


def pickup(kind, rim):
    a = heart(kind)
    a[(a[..., :3] == (7, 9, 18)).all(-1) & edge(np.where((a[..., :3] == (7, 9, 18)).all(-1), 0, a[..., 3]), True)] = (*rim, 255)
    return a


def ball_sprite():
    b = np.asarray(Image.open(THEME / "projectiles" / "stressball.png").convert("RGBA")).copy()
    lightish = (b[..., 3] > 0) & (b[..., 2] > 200) & (b[..., 0] < 200)   # its old light-blue rim
    b[lightish] = (*SHOT_RIM, 255)
    return b


def coffee_shot():
    """Round: a solid near-white cream core in a danger ring (9x9)."""
    a = np.zeros((9, 9, 4), np.uint8)
    for y in range(9):
        for x in range(9):
            d = np.hypot(x - 4, y - 4)
            if d <= 4.3:
                a[y, x] = (*MAGENTA, 255)
            if d <= 3.3:
                a[y, x] = (255, 236, 204, 255)
            if d <= 2.1:
                a[y, x] = (255, 252, 240, 255)
    a[5, 5] = a[6, 4] = (236, 170, 120, 255)
    return a


def ticket_shot():
    """A paper ticket flying point first (13x9): a notched tail on the left, a wedge on the right."""
    rows_ = ["#########....",
             "#ooooooooo#..",
             ".#ooooooooo#.",
             "..#ooooooooo#",
             ".#oooooooooo#",
             "..#ooooooooo#",
             ".#ooooooooo#.",
             "#ooooooooo#..",
             "#########...."]
    a = np.zeros((9, 13, 4), np.uint8)
    for y, r in enumerate(rows_):
        for x, ch in enumerate(r):
            if ch == "#":
                a[y, x] = (*MAGENTA, 255)
            elif ch == "o":
                a[y, x] = (*PAPER, 255)
    for x in (4, 6, 8):          # the perforation: three dots, no writing
        a[4, x] = (255, 150, 190, 255)
    return a


def shadow_sprite():
    """A long soft shadow falling towards the viewer and to the left (away from the back-wall
    tube); the feet stand on SHADOW_ANCHOR."""
    w, h, s = 46, 30, 4
    ys, xs = np.mgrid[0:h * s, 0:w * s].astype(float) / s
    al = np.zeros_like(xs)
    for t in np.linspace(0, 1, 40):
        cx, cy = SHADOW_ANCHOR[0] - 24 * t, SHADOW_ANCHOR[1] + 19 * t
        rx, ry = 10 - 4 * t, 3.6 - 1.2 * t
        d = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
        al = np.maximum(al, np.clip(1.25 - d, 0, 1) * (150 * (1 - t) ** 1.3 + 8))
    al = al.reshape(h, s, w, s).mean((1, 3))
    a = np.zeros((h, w, 4), np.uint8)
    a[..., :3] = (4, 6, 14)
    a[..., 3] = np.clip(al, 0, 255)
    return a


# ---------------------------------------------------------------- props
def ramp_img(rgba, bright, ramp):
    idx = np.clip((np.clip(bright, 0, 1) ** 0.8 * 7.999).astype(int), 0, 7)
    out = rgba.copy()
    out[..., :3] = ramp[idx]
    out[rgba[..., 3] == 0] = 0
    return out


def prop_desk():
    """The desk with its monitor off and an amber desk lamp: lit by its own lamp, in the warm ramp."""
    desk = np.asarray(Image.open(THEME / "room" / "desk.png").convert("RGBA"))
    a = np.zeros((48, 46, 4), np.uint8)
    a[10:48, 3:43] = desk
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    # the lamp: a foot on the desk top, a two-part arm, a shade
    d.rectangle((30, 25, 37, 27), fill=INK)
    d.rectangle((31, 25, 36, 26), fill=(120, 110, 100))
    d.line((34, 25, 37, 15), fill=INK, width=2)
    d.line((37, 15, 32, 8), fill=INK, width=2)
    d.polygon(((27, 11), (30, 5), (36, 5), (38, 11)), fill=(150, 140, 120), outline=INK)
    a = np.asarray(im).copy()
    bx, by = 23 + DESK_LAMP[0], 48 + DESK_LAMP[1]
    ys, xs = np.mgrid[0:48, 0:46].astype(float)
    lum = (a[..., :3].astype(float) @ np.array([0.299, 0.587, 0.114])) / 255
    fall = np.clip(1 - np.hypot(xs - bx, (ys - by) * 0.8) / 44, 0, 1)
    bright = (lum * 1.15 + 0.06) * (0.36 + 0.82 * fall)
    out = ramp_img(a, bright, WARM)
    screen = (a[..., 3] > 0) & (a[..., 2] > a[..., 0] + 8) & (lum < 0.3) & (ys < 28)   # the dark monitor glass
    out[screen, :3] = COOL[2]
    out[13, 13:16, :3] = COOL[4]
    out[14, 13, :3] = COOL[4]
    out[12, 28:38] = (*WARM[7].astype(int), 255)      # the bulb under the shade
    out[12, 27] = out[12, 38] = (*WARM[6].astype(int), 255)
    out[13, 29:37] = (*WARM[6].astype(int), 255)
    return out


def prop_cool(file, keep, tint=None):
    src = np.asarray(Image.open(THEME / "room" / file).convert("RGBA"))
    lay = new()
    lay[FY - src.shape[0] + 1:FY + 1, FX - src.shape[1] // 2:FX - src.shape[1] // 2 + src.shape[1], :4] = src
    if tint is not None:
        lay[tint(lay), 4] = 2
    res = noir(lay, rim=RIM_COOL, back=BACK_COOL, keep=keep, possessed=False)
    ys, xs = np.where(res[..., 3] > 0)
    return res[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---------------------------------------------------------------- the room and its light
def fields():
    ys, xs = np.mgrid[0:H, 0:W].astype(float)

    def cone(tube, reach):
        spread = 30 + 0.42 * np.clip(ys - tube[1], 0, None)
        c = np.exp(-((xs - tube[0]) / spread) ** 2) * np.clip(1.12 - (ys - tube[1]) / reach, 0, 1)
        c[ys < tube[1] - 9] = 0
        return c

    warm = np.zeros((H, W))
    for lx, ly in LAMPS:
        dist = np.hypot(xs - lx, (ys - (ly + 30)) * 1.5)
        warm = np.maximum(warm, np.clip(1 - dist / 92, 0, 1) ** 1.4)
    return xs, ys, cone(TUBE, 300), cone(DEAD, 210), warm


def albedo():
    alb = Image.open(THEME / "room" / "base.png").convert("RGBA")
    clean = alb.crop((20, 30, 90, 52))            # plain wall, to wipe the baked glow under both tubes
    alb.paste(clean, (85, 30))
    alb.paste(clean, (325, 30))
    door = Image.open(THEME / "room" / "door-open.png").convert("RGBA")
    alb.alpha_composite(door, (W // 2 - door.width // 2, 56 - door.height))
    side = Image.open(THEME / "room" / "side-door-open.png").convert("RGBA")
    alb.alpha_composite(side, (5, 152 - side.height))
    alb.alpha_composite(side.transpose(Image.FLIP_LEFT_RIGHT), (W - 5 - side.width, 152 - side.height))
    return alb


def room_set():
    xs, ys, cool, dead, warm = fields()
    alb = albedo()
    lum = np.asarray(alb.convert("L")).astype(float) / 255
    # soft contact shade under the props, baked into the floor
    shade = np.ones((H, W))
    for p in PROPS:
        px, py = p["pos"]
        rx = p["solid"][0] / 2 + 6
        d = ((xs - (px - 3)) / rx) ** 2 + ((ys - (py + 2)) / 6) ** 2
        shade = np.minimum(shade, 1 - 0.55 * np.clip(1.3 - d, 0, 1))
    wall = (ys < 56) | (xs < 18) | (xs > W - 19) | (ys > 262)
    floor_mean = lum[~wall].mean()
    lum = np.where(wall, lum, floor_mean + (lum - floor_mean) * 0.5)   # a calmer checker under the beam
    amb = np.where(wall, 0.34, 0.2)                                    # walls a step up, so the doors read
    bright = np.clip((lum * 1.5 + 0.1) * (amb + 1.3 * cool + 1.7 * warm) * shade, 0, 1)
    dither = (np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W] - 0.5) * 0.5
    idx = np.clip(np.floor(bright ** 0.8 * 7.999 + dither).astype(int), 0, 7)
    target = np.where((warm * 1.15 > cool)[..., None], WARM[idx], COOL[idx])
    im = Image.fromarray(target.astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im)
    for (tx, ty), lit in ((TUBE, True), (DEAD, False)):
        d.rectangle((tx - 21, ty - 8, tx + 21, ty - 3), fill=tuple(COOL[7].astype(int)) if lit else tuple(COOL[3].astype(int)))
        if lit:
            d.line((tx - 21, ty - 3, tx + 21, ty - 3), fill=tuple(COOL[6].astype(int)))
        else:   # the dying end still glows a little
            d.rectangle((tx + 13, ty - 8, tx + 18, ty - 3), fill=tuple(COOL[5].astype(int)))
            d.rectangle((tx - 21, ty - 8, tx - 19, ty - 3), fill=tuple(COOL[4].astype(int)))
    # the three ways in and out: black openings with a frame that still catches a little light
    frame = tuple(COOL[5].astype(int))
    d.rectangle((W // 2 - 17, 20, W // 2 + 16, 55), fill=tuple(COOL[0].astype(int)), outline=frame)
    d.line((W // 2 - 16, 55, W // 2 + 15, 55), fill=tuple(COOL[2].astype(int)))
    for x0 in (5, W - 17):
        d.rectangle((x0, 118, x0 + 11, 152), fill=tuple(COOL[0].astype(int)), outline=frame)
    d.rectangle((0, 0, W, 17), fill=tuple(COOL[0].astype(int)))
    target = np.asarray(im).astype(float)

    # light.png (multiply): a blue dusk everywhere, clear under the tube and the lamps
    l_dark, l_cool, l_warm = np.array((186, 194, 226.0)), np.array((218, 255, 238.0)), np.array((255, 232, 190.0))
    kc = np.clip(cool * 1.4, 0, 1)[..., None]
    kw = np.clip(warm * 1.5, 0, 1)[..., None]
    light = l_dark + (l_cool - l_dark) * kc
    light = light + (l_warm - light) * kw
    light = np.clip(np.round(light), 0, 255)
    # glow.png (add): the tube's cone and the lamp pools, plus a halo at the tube itself
    halo = np.exp(-(((xs - TUBE[0]) / 34) ** 2 + ((ys - (TUBE[1] - 4)) / 11) ** 2))
    glow = cool[..., None] * np.array((12, 34, 28.0)) + warm[..., None] ** 1.2 * np.array((54, 30, 8.0)) \
        + halo[..., None] * np.array((26, 44, 36.0))
    glow[:18] = 0
    glow = np.clip(np.round(glow), 0, 255)
    # room.png: pre-divided, so room * light + glow gives the target back
    room = np.clip(np.round((target - glow) / (light / 255)), 0, 255)
    # glow-flicker.png (add, flickered by the engine): the dead tube coming on for a moment
    tex = 0.4 + 0.6 * np.clip(lum * 2.6, 0, 1)
    dhalo = np.exp(-(((xs - DEAD[0]) / 34) ** 2 + ((ys - (DEAD[1] - 4)) / 11) ** 2))
    flick = (dead * tex)[..., None] * np.array((46, 108, 88.0)) + dhalo[..., None] * np.array((26, 44, 36.0))
    tube = (np.abs(xs - DEAD[0]) <= 21) & (ys >= DEAD[1] - 8) & (ys <= DEAD[1] - 3)
    flick[tube] = np.array((150, 190, 140.0))
    flick[:18] = 0
    flick = np.clip(np.round(flick), 0, 255)

    def rgba(x):
        return np.dstack([x, np.full((H, W), 255)]).astype(np.uint8)
    return dict(room=rgba(room), light=rgba(light), glow=rgba(glow), flicker=rgba(flick), target=rgba(target))


# ---------------------------------------------------------------- the check still
def put(dst, a, cx, feet):
    dst.alpha_composite(Image.fromarray(a), (int(cx - a.shape[1] // 2), int(feet - a.shape[0] + 1)))


def cell(sheet, r, i):
    return sheet[r * CELL[1]:(r + 1) * CELL[1], i * CELL[0]:(i + 1) * CELL[0]]


def scene(R, S_, flicker):
    """What the engine composes: room -> shadows -> props and characters (y-sorted) -> light.png
    (multiply) -> glow.png (add) -> the HUD band."""
    im = Image.fromarray(R["room"])
    actors = [   # (sprite, x, feet y)
        (cell(S_["player"], 2, 0), 222, 204),            # Mike, about to throw, in the dark middle
        (cell(S_["player"], 1, 1), 172, 132),            # Mike again, by the lamp (to compare)
        (cell(S_["klant"], 2, 1), 300, 236),             # the Customer's held wind-up, in the dark
        (cell(S_["klant"], 3, 1), 196, 246),             # his dash, at the edge of the lower lamp
        (cell(S_["klant"], 1, 0), 352, 138),             # walking, under the tube
        (cell(S_["stagiair"], 2, 1), 60, 196),           # the Intern's held wind-up, in the dark
        (cell(S_["stagiair"], 3, 1), 404, 222),          # his ring, in the cone
        (cell(S_["stagiair"], 0, 0), 84, 124),           # idle, by the upper lamp
        (cell(S_["pm"], 2, 1), 262, 112),                # the PM's held wind-up, in the dark
        (cell(S_["pm"], 3, 0), 318, 196),                # her throw, at the edge of the cone
        (cell(S_["pm"], 6, 1), 438, 158),                # a freed colleague leaving by the right door
        (cell(S_["klant"], 4, 0), 150, 180),             # recovering, in the dark
    ]
    for _, x, y in actors:
        im.alpha_composite(Image.fromarray(S_["shadow"]), (x - SHADOW_ANCHOR[0], y - SHADOW_ANCHOR[1]))
    things = [(S_[p["file"]], *p["pos"]) for p in PROPS] + actors
    things += [(S_["pickup-heart.png"], PICKUPS[0][0], PICKUPS[0][1]), (S_["pickup-backup.png"], PICKUPS[1][0], PICKUPS[1][1])]
    for a, x, y in sorted(things, key=lambda t: t[2]):
        put(im, a, x, y)
    for x, y in ((250, 178), (276, 170), (302, 163)):                 # Mike's balls
        put(im, S_["ball.png"], x, y)
    for k in range(8):                                                # the Intern's ring
        ang = k * np.pi / 4 + 0.2
        put(im, S_["shot-stagiair.png"], 404 + 34 * np.cos(ang), 190 + 26 * np.sin(ang))
    for x, y in ((296, 92), (228, 150)):                              # the PM's tickets
        put(im, S_["shot-pm.png"], x, y)
    arr = np.asarray(im).astype(float)
    arr[..., :3] = arr[..., :3] * (R["light"][..., :3] / 255.0) + R["glow"][..., :3]
    if flicker:
        arr[..., :3] += R["flicker"][..., :3]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 17), fill=(7, 9, 18))
    d.line((0, 17, W, 17), fill=(25, 43, 62))
    for k in range(8):
        im.alpha_composite(Image.fromarray(cell_heart(S_["hearts.png"], k)), (5 + k * 17, 1))
    return im


def cell_heart(sheet, k):
    return sheet[:, k * HEART[0]:(k + 1) * HEART[0]]


def check(R, S_):
    gap = 4
    sheet_w = CELL[0] * 4
    wd = 2 * W
    ht = H + gap + CELL[1] * 7 + gap
    im = Image.new("RGBA", (wd, ht), (4, 5, 10, 255))
    im.alpha_composite(scene(R, S_, False), (0, 0))
    im.alpha_composite(scene(R, S_, True), (W, 0))
    y0 = H + gap

    def panel(x, w, h, col):
        d = ImageDraw.Draw(im)
        d.rectangle((x, y0, x + w - 1, y0 + h - 1), fill=col)
        for cx in range(0, w, CELL[0]):
            for cy in range(0, h, CELL[1]):
                d.rectangle((x + cx, y0 + cy, x + cx + CELL[0] - 1, y0 + cy + CELL[1] - 1), outline=tuple(min(255, c + 9) for c in col))

    floor_dark = (11, 16, 30)
    x = gap
    panel(x, sheet_w, CELL[1] * 3, floor_dark)
    im.alpha_composite(Image.fromarray(S_["player"]), (x, y0))
    # under the player sheet: the small things, at 1x and at 2x (4x in the still)
    yy = y0 + CELL[1] * 3 + gap
    d = ImageDraw.Draw(im)
    d.rectangle((x, yy, x + sheet_w - 1, ht - gap - 1), fill=floor_dark)
    d.rectangle((x, yy, x + sheet_w - 1, yy + 19), fill=(7, 9, 18))
    for k in range(8):
        im.alpha_composite(Image.fromarray(cell_heart(S_["hearts.png"], k)), (x + 4 + k * 17, yy + 2))
    hs = Image.fromarray(S_["hearts.png"]).resize((HEART[0] * 16, HEART[1] * 2), Image.NEAREST)
    im.alpha_composite(hs.crop((0, 0, HEART[0] * 8, HEART[1] * 2)), (x + 4, yy + 22))
    im.alpha_composite(hs.crop((HEART[0] * 8, 0, HEART[0] * 16, HEART[1] * 2)), (x + 4, yy + 56))
    xx = x + 8
    for name in ("pickup-heart.png", "pickup-backup.png", "ball.png", "shot-stagiair.png", "shot-pm.png"):
        a = S_[name]
        im.alpha_composite(Image.fromarray(a), (xx + 6, yy + 94))
        im.alpha_composite(Image.fromarray(a).resize((a.shape[1] * 2, a.shape[0] * 2), Image.NEAREST), (xx, yy + 114))
        xx += 36
    xx = x + 6
    for name in ("prop-desk.png", "prop-plant.png", "prop-cooler.png"):
        a = S_[name]
        im.alpha_composite(Image.fromarray(a), (xx, yy + 200 - a.shape[0]))
        xx += a.shape[1] + 10
    d.rectangle((x + 128, yy + 156, x + sheet_w - 5, yy + 200), fill=tuple(COOL[4].astype(int)))
    im.alpha_composite(Image.fromarray(S_["shadow"]), (x + 136, yy + 162))
    # the enemy sheets
    for k, key in enumerate(("klant", "stagiair", "pm")):
        ex = gap + (sheet_w + gap) * (k + 1)
        panel(ex, sheet_w, CELL[1] * 7, floor_dark)
        im.alpha_composite(Image.fromarray(S_[key]), (ex, y0))
    # the layers as files, small: room.png, light.png / glow.png, glow-flicker.png
    tx = gap + (sheet_w + gap) * 4
    tw = (wd - tx - gap - gap) // 2
    th = tw * H // W
    for k, key in enumerate(("room", "light", "glow", "flicker")):
        thumb = Image.fromarray(R[key]).resize((tw, th), Image.BILINEAR)
        im.alpha_composite(thumb, (tx + (k % 2) * (tw + gap), y0 + (k // 2) * (th + gap)))
    # Mike (idle), the Customer (held wind-up), the PM (walk) and a freed Intern as light.png and
    # glow.png leave them, on the room's own colour there: the dark middle, under the tube, by a lamp
    L, G = R["light"][..., :3].astype(float), R["glow"][..., :3].astype(float)
    spots = [(240, 160), (TUBE[0], 120), (LAMPS[0][0] + 30, LAMPS[0][1] + 44)]
    ty = y0 + 2 * (th + gap) + gap
    for k, (sx, sy) in enumerate(spots):
        for j, (key, r, i) in enumerate((("player", 0, 0), ("klant", 2, 1), ("pm", 1, 0), ("stagiair", 6, 0))):
            a = cell(S_[key], r, i).astype(float)
            bg = R["target"][sy, sx, :3].astype(float)
            rgb = a[..., :3] * (L[sy, sx] / 255) + G[sy, sx]
            al = a[..., 3:4] / 255
            out = np.clip(bg * (1 - al) + rgb * al, 0, 255)
            tile = Image.fromarray(np.dstack([out, np.full(out.shape[:2], 255)]).astype(np.uint8), "RGBA")
            im.alpha_composite(tile, (tx + k * (CELL[0] + 4), ty + j * (CELL[1] + 4)))
    return im.resize((wd * 2, ht * 2), Image.NEAREST)


# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    R = room_set()
    S_ = {
        "player": player_sheet(),
        "klant": enemy_sheet(klant, "klant"),
        "stagiair": enemy_sheet(stagiair, "stagiair"),
        "pm": enemy_sheet(pm, "pm"),
        "ball.png": ball_sprite(),
        "shot-stagiair.png": coffee_shot(),
        "shot-pm.png": ticket_shot(),
        "pickup-heart.png": pickup("full", (255, 196, 186)),
        "pickup-backup.png": pickup("backup", (255, 244, 190)),
        "hearts.png": hearts_sheet(),
        "prop-desk.png": prop_desk(),
        "prop-plant.png": prop_cool("plant.png", 0.55),
        "prop-cooler.png": prop_cool("cooler.png", 0.5),
        "shadow": shadow_sprite(),
    }
    files = {"room.png": R["room"], "light.png": R["light"], "glow.png": R["glow"], "glow-flicker.png": R["flicker"],
             "player.png": S_["player"], "enemy-klant.png": S_["klant"], "enemy-stagiair.png": S_["stagiair"],
             "enemy-pm.png": S_["pm"], "shadow.png": S_["shadow"]}
    files.update({k: v for k, v in S_.items() if k.endswith(".png")})
    for name, arr in files.items():
        Image.fromarray(arr, "RGBA").save(OUT / name, optimize=True)
    style = {
        "name": "B",
        "cell": list(CELL),
        "heart": list(HEART),
        "hud": {"color": "#070912", "line": "#192b3e", "slot": "#111b2d"},
        "clear": "#070912",
        "shadow": "#04060e88",
        "walk": [24, 60, 456, 258],
        "spawn_doors": [[16, 150], [464, 150]],
        "props": PROPS,
        "player_start": PLAYER_START,
        "pickups": PICKUPS,
        "glitch": ["#2de2c4", "#6b3fd8"],
        "light": "light.png",
        "glow": "glow.png",
        "flicker": False,
        "glow_flicker": "glow-flicker.png",
        "flicker_pattern": [[2.6, 0.0], [0.06, 1.0], [0.08, 0.0], [0.05, 0.7], [0.5, 0.0], [0.04, 1.0], [0.04, 0.25],
                            [0.3, 1.0], [0.05, 0.0], [0.07, 0.6], [3.4, 0.0], [0.05, 0.9], [0.12, 0.0], [0.9, 1.0],
                            [0.06, 0.3], [0.06, 1.0], [1.5, 0.0]],
        "shadow_file": "shadow.png",
        "shadow_anchor": SHADOW_ANCHOR,
        "lights": {"tube": list(TUBE), "dead_tube": list(DEAD), "lamps": [list(p) for p in LAMPS]},
        "rim": {"player": "#ffbe5a", "enemy": "#96f0c8", "windup": "#ff2e88"},
        "_notes": {
            "flicker": "false: glow.png is the steady light (the working tube's cone, the two lamp pools) and must not flicker.",
            "glow_flicker": "optional additive layer, same size and place as glow.png: the dead tube coming on. Draw it after glow.png with its alpha driven by flicker_pattern.",
            "flicker_pattern": "a loop of [seconds, alpha] steps for glow-flicker.png (hold each alpha for that many seconds); any irregular flicker will do.",
            "shadow_file": "shadow.png is a long shadow that falls down-left of the feet, so it is NOT bottom-centre anchored: put pixel shadow_anchor of the image on the feet point, do not mirror it. Without support for shadow_anchor, ignore the file and draw the ellipse in 'shadow'.",
            "room": "room.png is pre-divided (room = (look - glow) / light): it is meant to be seen through light.png and glow.png, where it shows the two-ramp relit room exactly.",
            "sprites": "characters carry their own rim light (cool for colleagues, warm for Mike) and a dim back edge; the held wind-up frame (row 2, frame 2) also carries a magenta contour.",
            "lights/rim": "informational only (where the light sources are, the rim colours); the engine needs neither."
        },
    }
    (OUT / "style.json").write_text(json.dumps(style, indent=2) + "\n")
    check(R, S_).save(HERE / "check.png", optimize=True)
    for name in sorted(list(files) + ["style.json"]):
        print(f"{name:22s} {(OUT / name).stat().st_size:7d} bytes")
    print("check.png", (HERE / "check.png").stat().st_size)


if __name__ == "__main__":
    main()
