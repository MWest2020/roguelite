#!/usr/bin/env python3
"""Source pictures for three of floor 4's figures that are no person, drawn here in code (phase 2, 29 Dec 2026):
the Ring Light (de-ringlamp), the Notification (de-melding) and the Fungus (de-zwam).

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/figures/things.py

Why in code: the image model's quota was used up for the day when these were due, and all three are simple shapes
(a ring on a tripod, a round badge, three mushroom caps on a plug) that style A draws by rule anyway when they are
small (docs/reference/style-a.md §8: "small things are drawn new in code"). Each picture is written in exactly the
layout an agy sheet has (src/<id>-walk.png and src/<id>-act.png: three rows, side, front, back, of eight sprites on
a flat green ground, every pixel three picture pixels wide), so build.py reads it like any other source picture and
does the rest (palette, outline, the walk by rule, the glow, the skins, figures.json). The pictures are written from
this file alone: run it again and nothing changes.

Lit from the top left in three steps per material (light, base, shade), a one-pixel ink outline, palette colours only;
the possessed glow is the cyan eye(s) with a white core, the tentacles the violet of the other colleagues."""
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "src"
PITCH = 3
W_PIC, H_PIC = 1344, 756
KEY = (0, 255, 0)


def c(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


INK = c("#14121C")
WHITE = c("#FFFFFF")
CY = c("#2DE2C4")
CY_D = c("#12A5B0")
TENT = [c("#6B3FD8"), c("#75617F"), c("#483B58")]          # light, base, shade (the tentacles as floor 2-3 have them)
CREAM = [c("#F4F1E8"), c("#E0CBA3"), c("#C8B48E")]
GREY = [c("#C4C8CC"), c("#828C91"), c("#677072")]
DARK = [c("#3A3F4E"), c("#2B3140"), c("#1E2230")]
DIM = [c("#99AFBA"), c("#828C91"), c("#53595E")]
RED = [c("#FF8A7A"), c("#E5484D"), c("#9E2A36")]
RED_D = c("#5A1A26")
MINT = [c("#D6F5A0"), c("#9BE564"), c("#3C9A48")]
MINT_D = c("#22603A")
BEIGE = [c("#E0CBA3"), c("#C8B48E"), c("#937A5D")]
GILL = [c("#6B3FD8"), c("#3F2578"), c("#24163F")]
WARM = [c("#FFF2A8"), c("#FFE4C8"), c("#E0CBA3")]


class Pic:
    """One sprite, drawn pixel by pixel: y grows down, the soles on the last row."""

    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.w, self.h = w, h

    def put(self, x, y, col):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = (*col, 255)

    def mask_fill(self, m, ramp, light=True):
        """Fills a mask lit from the top left: the base, the light along the top and left edge, the shade along the
        bottom and right edge."""
        p = np.pad(m, 1)
        up, left, down, right = p[:-2, 1:-1], p[1:-1, :-2], p[2:, 1:-1], p[1:-1, 2:]
        self.a[m] = (*ramp[1], 255)
        self.a[m & (~down | ~right)] = (*ramp[2], 255)
        if light:
            self.a[m & (~up | ~left) & down & right] = (*ramp[0], 255)

    def ellipse(self, cx, cy, rx, ry, ramp=None, col=None, cut=None, light=True):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        m = ((xx + 0.5 - cx) / max(rx, 0.1)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.1)) ** 2 <= 1.0
        if cut is not None:
            m &= cut(xx, yy)
        if ramp is not None:
            self.mask_fill(m, ramp, light)
        else:
            self.a[m] = (*col, 255)
        return m

    def rect(self, x0, y0, x1, y1, ramp=None, col=None):
        m = np.zeros((self.h, self.w), bool)
        m[max(int(y0), 0):max(int(y1), 0), max(int(x0), 0):max(int(x1), 0)] = True
        if ramp is not None:
            self.mask_fill(m, ramp)
        else:
            self.a[m] = (*col, 255)
        return m

    def line(self, x0, y0, x1, y1, col, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n):
            t = i / max(n - 1, 1)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for dx in range(w):
                self.put(x + dx, y, col)

    def outline(self):
        """One pixel of ink round everything drawn (closed, along the bottom too)."""
        m = self.a[..., 3] > 0
        p = np.pad(m, 1)
        grow = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        edge = grow & ~m
        out = np.zeros((self.h + 2, self.w + 2, 4), np.uint8)
        out[1:-1, 1:-1] = self.a
        p2 = np.pad(edge, 1)
        out[p2] = (*INK, 255)
        # (the outline of the outside: the padding ring too)
        mm = np.pad(m, 1)
        pp = np.pad(mm, 1)
        ring = (pp[:-2, 1:-1] | pp[2:, 1:-1] | pp[1:-1, :-2] | pp[1:-1, 2:]) & ~mm
        out[ring] = (*INK, 255)
        self.a = out
        self.h, self.w = out.shape[:2]
        return self


def eye(p, x, y, size=2, shut=False, narrow=False):
    """A possessed eye: a cyan block with a white core at its top left (shut: an ink line)."""
    if shut:
        p.line(x, y + size // 2, x + size, y + size // 2, INK)
        return
    if narrow:
        for i in range(size + 1):
            p.put(x + i, y + size - 1, CY)
        p.put(x, y + size - 1, WHITE)
        return
    for j in range(size):
        for i in range(size):
            p.put(x + i, y + j, CY)
    p.put(x, y, WHITE)


def tentacle(p, x, y, side, up=6, ramp=TENT):
    """A small curl: up from (x, y), bending out to `side` (-1 left, 1 right) and back in at the tip."""
    pts = [(0, 0), (0, -1), (side * 1, -2), (side * 1, -3), (side * 2, -4), (side * 2, -5), (side * 1, -6), (0, -6)][:up + 2]
    for i, (dx, dy) in enumerate(pts):
        col = ramp[0] if i >= len(pts) - 2 else (ramp[1] if i % 2 == 0 else ramp[2])
        p.put(x + dx, y + dy, col)
        p.put(x + dx + (1 if side < 0 else -1), y + dy, ramp[2] if i < len(pts) - 2 else ramp[1])


# ------------------------------------------------------------------ the Ring Light (about 50 high)

# Its walk (gate f4-r2: the waddle of thin legs did not read): per frame [lift of the viewer's left foot, of the right,
# the head's shift sideways (over the foot that stands), the body's drop]. One leg lifts and swings, the head sways over
# the other, both down with the head a pixel lower, then the other side.
RING_WALK = [(0, 0, 0, 0), (3, 0, 1, 0), (1, 0, 1, 0), (0, 0, 0, 1), (0, 0, 0, 0), (0, 3, -1, 0), (0, 1, -1, 0), (0, 0, 0, 1)]


def ringlamp(view, pose, step=None):
    """view: s, d, u. pose: stand, wind, flash, follow, hit, dazed, calm; step: a walk frame (RING_WALK). Gate f4-r1: the
    ring is lit in the possessed white-to-cyan ramp (build.py puts the cyan in the glow sheet, so it lights), white-hot
    in the windup and the flash, the dark ring when spent (the follow-through) or hit; the head dips in the windup,
    rises in the flash and recoils a pixel after it. Gate f4-r2: the side view is three-quarter (a wide ellipse with
    the phone holder at its front), so a turn from the front does not blink; the walk is drawn here."""
    p = Pic(30, 52)
    cx = 15
    lift_l, lift_r, sway, drop = RING_WALK[step] if step is not None else (0, 0, 0, 0)
    tilt = ({"wind": -2, "flash": 1, "follow": -1, "hit": -2, "dazed": -1}.get(pose, 0) if view == "s" else {"hit": -1}.get(pose, 0)) + sway
    dy = {"wind": 1, "flash": -1, "hit": 1}.get(pose, 0) + drop
    hot = [WHITE, WHITE, c("#A8F0FF")]
    ring_col = {"wind": hot, "flash": hot, "follow": DIM, "dazed": DIM, "calm": WARM, "hit": DIM}.get(pose, [c("#A8F0FF"), CY, CY_D])
    # the tripod: three thin legs from the clamp (x hx, y 38) to the floor (y 51); a lifted foot is higher and, from the
    # side, a pixel forward
    foot_y = 51
    hx = cx + sway
    fwd = 1 if view == "s" else 0
    legs = [(cx - 7 + (fwd if lift_l else 0), foot_y - lift_l, DARK[1]), (cx + 7 + (fwd if lift_r else 0), foot_y - lift_r, DARK[2]),
            (cx + (1 if view != "s" else -2), foot_y, DARK[1])]
    for fx_, fy_, col in legs:
        p.line(hx, 38 + dy, fx_, fy_, col)
        p.put(fx_, fy_, DARK[2])
        p.put(fx_ + 1, fy_, DARK[2])
    # the pole and the clamp where the legs meet
    p.rect(hx - 1, 22 + dy, hx + 1, 40 + dy, ramp=DARK)
    p.rect(hx - 2, 37 + dy, hx + 2, 40 + dy, ramp=DARK)
    rcx, rcy = cx + tilt, 12 + dy
    if view == "s":
        # three-quarter: the ring a wide upright ellipse, the phone holder at its front (the right) with the eye
        p.ellipse(rcx, rcy, 8.5, 12, ramp=DARK)
        p.ellipse(rcx, rcy, 7.5, 11, ramp=ring_col)
        p.ellipse(rcx + 0.5, rcy, 4, 7, col=DARK[2])
        p.ellipse(rcx + 0.5, rcy, 3, 6, col=c("#0E1B23"))
        p.rect(rcx, rcy - 5, rcx + 4, rcy + 5, ramp=DARK)
        if pose in ("dazed", "calm"):
            p.rect(rcx + 1, rcy - 4, rcx + 3, rcy + 4, col=c("#15242D"))
        else:
            p.rect(rcx + 1, rcy - 4, rcx + 3, rcy + 4, col=c("#0B0E14"))
            if pose == "hit":
                eye(p, rcx + 1, rcy - 1, 2, shut=True)
            else:
                eye(p, rcx + 1, rcy - 2, 2 if pose != "flash" else 3, narrow=(pose == "wind"))
    else:
        # face on: the ring, its dark housing, the phone in the middle (from behind: the phone's back)
        p.ellipse(rcx, rcy, 12, 12, ramp=DARK)
        p.ellipse(rcx, rcy, 11, 11, ramp=ring_col)
        p.ellipse(rcx, rcy, 7, 7, col=DARK[2])
        p.ellipse(rcx, rcy, 6, 6, col=c("#0E1B23"))
        p.rect(rcx - 3, rcy - 5, rcx + 3, rcy + 5, ramp=DARK)
        if view == "d":
            if pose in ("dazed", "calm"):
                p.rect(rcx - 2, rcy - 4, rcx + 2, rcy + 4, col=c("#15242D"))
                if pose == "calm":
                    p.put(rcx, rcy, c("#5F828D"))
            else:
                p.rect(rcx - 2, rcy - 4, rcx + 2, rcy + 4, col=c("#0B0E14"))
                if pose == "hit":
                    eye(p, rcx - 2, rcy - 1, 3, shut=True)
                else:
                    big = 4 if pose == "flash" else 3
                    eye(p, rcx - 2 if big == 4 else rcx - 1, rcy - 2, big, narrow=(pose == "wind"))
        else:
            p.rect(rcx - 2, rcy - 4, rcx + 2, rcy + 4, ramp=GREY)
    if pose == "flash":
        # the blaze: a broken pale halo just outside the ring, joined to it
        rxh = 9.5 if view == "s" else 13
        for a in range(0, 360, 30):
            x = rcx + rxh * np.cos(np.radians(a))
            y = rcy + 13 * np.sin(np.radians(a))
            if y < 23 + dy:
                p.put(x, y, c("#A8F0FF"))
    # the tentacles curl from behind the ring (not when freed)
    if pose not in ("dazed", "calm"):
        if view == "s":
            tentacle(p, rcx - 8, rcy - 6, -1)
            tentacle(p, rcx - 8, rcy + 4, -1, up=4)
        else:
            tentacle(p, rcx - 11, rcy - 7, -1)
            tentacle(p, rcx + 11, rcy - 7, 1)
    return p.outline().a


# ------------------------------------------------------------------ the Notification (about 22 high, floats)

def melding(view, pose):
    """Gate f4-r1: no squash as motion. The windup leans back (the top behind the bottom, the horns laid down), the dash
    leans hard forward with the tail streaming out behind and the horns swept back; from the front and from behind it
    keeps its round shape and the tail streams up (it comes at the viewer or goes away). Freed it is no enemy any more:
    a plain grey badge without horns, face or tentacle (the engine lets it leave by flicker)."""
    p = Pic(30, 24)
    cx, rx, ry = 14, 8, 8
    side = view == "s"
    if side:
        rx = 6.5
    freed = pose in ("dazed", "calm")
    ramp = RED if not freed else GREY
    shear = {"wind": -0.35, "flash": 0.55, "follow": 0.15}.get(pose, 0.0) if side else 0.0
    drop = {"wind": 1}.get(pose, 0)
    cy = 23 - ry - 3 + drop
    tilt = 1 if pose == "hit" else 0
    yy, xx = np.mgrid[0:p.h, 0:p.w]
    body = ((xx + 0.5 - cx - tilt - shear * (cy - (yy + 0.5))) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0
    # the tail: a point down and back; in the dash it streams out behind (left in the side view, up from the front and
    # from behind)
    if pose == "flash" and side:
        for k in range(6):
            for i in range(max(3 - k // 2, 1)):
                p.put(cx - rx - k + 1, cy + 3 + i - k // 3, ramp[1] if i else ramp[2])
    elif pose == "flash":
        tx = cx - 4 if view == "d" else cx + 3
        for k in range(5):
            for i in range(max(3 - k // 2, 1)):
                p.put(tx + i, cy - ry - k, ramp[1] if i else ramp[2])
    else:
        tx = cx - 3 if view != "u" else cx + 3
        for k in range(4):
            for i in range(4 - k):
                p.put(tx + i + (k if view == "u" else 0) - (0 if view == "u" else k), cy + ry - 1 + k, ramp[1] if i else ramp[2])
    p.mask_fill(body, ramp)
    if pose == "flash" and side:
        # speed lines behind it, joined to the tail (one sprite)
        for y_ in (cy - 3, cy):
            p.line(cx - rx - 6, y_, cx - rx - 1, y_, c("#F4F1E8"))
    if not freed:
        # the horns: up, laid back in the windup, swept back in the dash
        top = int(np.where(body.any(1))[0].min())
        xs_top = np.where(body[top])[0]
        mid = (xs_top.min() + xs_top.max()) / 2.0
        horns = [(mid - 3, -1), (mid + 3, 1)] if not side else [(mid + 1, 1)]
        for hx, s_ in horns:
            hx = int(round(hx))
            if pose == "flash":
                p.put(hx, top, c("#C4C8CC"))
                p.put(hx - 1, top - 1, c("#F4F1E8"))
                p.put(hx - 2, top - 1, c("#F4F1E8"))
            elif pose == "wind":
                p.put(hx, top, c("#C4C8CC"))
                p.put(hx + s_, top, c("#F4F1E8"))
            else:
                p.put(hx, top, c("#C4C8CC"))
                p.put(hx + s_, top - 1, c("#F4F1E8"))
                p.put(hx + s_, top - 2, c("#F4F1E8"))
                p.put(hx, top - 1, c("#C4C8CC"))
        tentacle(p, cx - int(rx) + 1 + (int(shear * 3) if side else 0), cy + 2, -1, up=4)
    # the face (none from behind; none when freed)
    if view != "u" and not freed:
        fx_ = int(round(cx + tilt + shear * 3))
        ex = fx_ - 4 if view == "d" else fx_ + 1
        shut = pose == "hit"
        narrow = pose == "wind"
        eye(p, ex, cy - 3, 2, shut=shut, narrow=narrow)
        if view == "d":
            eye(p, ex + 6, cy - 3, 2, shut=shut, narrow=narrow)
            p.line(fx_ - 2, cy + 2, fx_ + 2, cy + 2, RED_D)
            p.put(fx_ - 3, cy + 1, RED_D)
            p.put(fx_ + 3, cy + 1, RED_D)
        else:
            p.line(ex + 1, cy + 2, ex + 4, cy + 2, RED_D)
    elif freed and view != "u" and pose == "calm":
        p.put(cx, cy, GREY[2])
    return p.outline().a


# ------------------------------------------------------------------ the Fungus (about 28 high, never walks)

def zwam(view, pose, breath=0, wide=0):
    p = Pic(34, 28)
    cx = 16
    swell = {"wind": 1, "flash": 1, "follow": -1, "hit": 0, "dazed": -1, "calm": -1}.get(pose, 0) + breath
    # (gate f4-r1: the hit keeps the idle's outline, the caps a pixel lower on their stems: a recoil, not a squash)
    squash = False
    recoil = 1 if pose == "hit" else 0
    caps = MINT if pose not in ("dazed", "calm") else BEIGE
    # the plug it grows from: a grey brick on the floor, a short cable
    p.rect(cx - 7, 22, cx + 7, 27, ramp=GREY)
    p.rect(cx - 5, 24, cx - 3, 26, col=GREY[2])
    p.line(cx + 7, 25, cx + 12, 26, DARK[1])
    p.line(cx + 12, 26, cx + 15, 26, DARK[1])
    # the stems
    for sx, top in ((cx - 6, 15), (cx, 10), (cx + 6, 16)):
        p.rect(sx - 1, top, sx + 1 + (1 if sx == cx else 0), 23, ramp=CREAM)
    # the side caps, then the big one over them
    ry_s = 3 if squash else 4
    for sx, sy, rx in ((cx - 7, 15, 5), (cx + 7, 16, 4.5)):
        sy += recoil
        p.ellipse(sx, sy, rx + swell * 0.5 + wide * 0.5, ry_s + swell * 0.5, ramp=caps, cut=lambda xx, yy, sy=sy: yy + 0.5 <= sy + 1)
        p.line(sx - rx + 1, sy + 1, sx + rx - 1, sy + 1, GILL[1] if caps is MINT else BEIGE[2])
    by = 10 + recoil - max(swell, 0)
    p.ellipse(cx + (1 if squash else 0), by, 9 + swell + wide, (5 if squash else 7) + swell * 0.5, ramp=caps, cut=lambda xx, yy: yy + 0.5 <= by + 2)
    p.line(cx - 7 - swell - wide, by + 2, cx + 8 + swell + wide, by + 2, GILL[1] if caps is MINT else BEIGE[2])
    p.line(cx - 5, by + 3, cx + 6, by + 3, GILL[2] if caps is MINT else BEIGE[2])
    # spots on the big cap
    if caps is MINT:
        for (x, y) in ((cx - 1, by - 5), (cx + 6, by - 3), (cx - 7, by - 2)):
            p.put(x, y, MINT[0])
    # the face: two eyes on the front of the big cap (not from behind, not when freed; in the upper half of the drawing,
    # where build.py keeps what glows)
    if view != "u" and pose not in ("dazed", "calm"):
        ex = cx - 4 if view == "d" else cx + 2
        eye(p, ex, by - 2, 2, shut=(pose == "hit"), narrow=(pose in ("wind", "pulse")))
        if view == "d":
            eye(p, ex + 6, by - 2, 2, shut=(pose == "hit"), narrow=(pose in ("wind", "pulse")))
    # spores: pale specks over the caps, touching them (one sprite), more in the burst
    n = {"flash": 4, "wind": 2, "follow": 3}.get(pose, 2) if pose not in ("dazed", "calm") else 0
    for k in range(n):
        x = cx - 8 + (k * 5) % 18
        y = by - 7 - swell - (k % 3)
        p.put(x, y, c("#E8F5C8"))
        p.put(x, y + 1, MINT[0])
    if wide:
        # (the pulse of a held windup: spores puffing out beside the caps, touching them)
        for k in range(wide):
            for sx_, sgn in ((cx - 10 - wide - k, -1), (cx + 11 + wide + k, 1)):
                p.put(sx_, by - 1 - (k % 2), c("#E8F5C8"))
                p.put(sx_ - sgn, by - (k % 2), MINT[0])
    if pose not in ("dazed", "calm"):
        tentacle(p, cx - 10 - wide, 13, -1, up=4)
    return p.outline().a


# ------------------------------------------------------------------ the pictures

POSES = ["stand", "wind", "flash", "follow", "hit", "dazed", "calm", "stand"]


def picture(sprites, name):
    """3 rows of 8 sprites on the green ground, each picture pixel PITCH wide, the soles on a ground line per row."""
    img = np.zeros((H_PIC, W_PIC, 3), np.uint8)
    img[...] = KEY
    for r, row in enumerate(sprites):
        ground = int(H_PIC / 3 * (r + 1) - 34)
        for k, s in enumerate(row):
            big = np.repeat(np.repeat(s, PITCH, 0), PITCH, 1)
            h, w = big.shape[:2]
            x0 = int(W_PIC / 8 * (k + 0.5) - w / 2)
            x0 -= x0 % PITCH
            y0 = ground - h
            y0 -= y0 % PITCH
            m = big[..., 3] > 0
            reg = img[y0:y0 + h, x0:x0 + w]
            reg[m] = big[..., :3][m]
    Image.fromarray(img, "RGB").save(SRC / f"{name}.png")
    print("wrote", SRC / f"{name}.png")


def main():
    for fid, fn in (("de-ringlamp", ringlamp), ("de-melding", melding), ("de-zwam", zwam)):
        if fid == "de-zwam":
            # (it never walks: walk columns 0-3 hold its idle pulse, 4-7 the pulse of its held windup, both made
            # wider, never taller, so the picture's standing height stays its rest; figures.json clips name them)
            walk = [[fn(v, "stand", 0, w) for w in (0, 1, 2, 1)] + [fn(v, "pulse", 0, w) for w in (1, 2, 3, 2)] for v in "sdu"]
        elif fid == "de-ringlamp":
            walk = [[fn(v, "stand", k) for k in range(8)] for v in "sdu"]
        else:
            walk = [[fn(v, "stand") for _ in range(8)] for v in "sdu"]
        picture(walk, f"{fid}-walk")
        picture([[fn(v, pz) for pz in POSES] for v in "sdu"], f"{fid}-act")


if __name__ == "__main__":
    main()
