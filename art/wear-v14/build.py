#!/usr/bin/env python3
"""v0.14 wearables and the Super Senior tiers, drawn by code on speler's frame (no image model).

Mark, 17 Dec 2026, on v0.13: "Headhunter's Hat item: no hat appears on the character - missed
chance. Items that are wearables should show on the character." And: "We need a ... power-up and
a super senior (and super senior 2, 3, super senior god, super senior god super)".

Every strip is 4 frames of speler's frame width (37 px; 148 px in all), bottom-aligned on
speler's feet like the other wear/*.png (game/main.gd _align_wear draws a strip bottom-centred, so
a strip may be taller than the character: a hat or rising hair gets rows on top). The pieces
follow speler's own walk cycle (art/characters/build.py walk_frames): the body above the knee
rises 1 px in frame 2, the left lower leg lifts 3 px in frame 1, the right in frame 3.

  wear/hat.png        Headhunter's Hat / THE HEADHUNTER: a brown fedora with a red band
  wear/headset.png    Fresh Headset Cushions: big fresh white cushions and a mint band
  wear/skates.png     Rollerblades: inline skates over the shoes, wheels below
  wear/board.png      Hoverboard: a board under the feet with a glow strip
  wear/keyboard.png   Five-Kilo Keyboard: carried upright in the right hand like a club
  wear/pointer.png    Telescopic Pointer: drawn out from the right hand, a red tip
  wear/senior-1..5.png  Super Senior tiers (our own look: hair rises like static off the office
                      carpet, a rim glow, then sparks, long hair, the eldritch calm, white-hot
                      with orbiting sticky notes)

    uv run --quiet --with numpy --with pillow python art/wear-v14/build.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "themes" / "b_helpdesk"
WEAR = THEME / "wear"
FRAMES = 4
INK = (20, 18, 28)


def speler_frames() -> list[np.ndarray]:
    a = np.asarray(Image.open(THEME / "characters" / "speler.png").convert("RGBA"))
    fw = a.shape[1] // FRAMES
    return [a[:, k * fw:(k + 1) * fw] for k in range(FRAMES)]


class Canvas:
    """One frame of an overlay, `top` extra rows above speler's frame."""

    def __init__(self, w: int, h: int, top: int):
        self.a = np.zeros((h + top, w, 4), np.uint8)
        self.top = top

    def put(self, x, y, c, alpha=255):
        y += self.top
        if 0 <= x < self.a.shape[1] and 0 <= y < self.a.shape[0]:
            self.a[y, x] = tuple(c[:3]) + (alpha,)

    def rect(self, x0, y0, x1, y1, c, alpha=255):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c, alpha)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.put(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n)), c)

    def outline(self, only_where: np.ndarray | None = None):
        """A 1-px ink outline (4-neighbour) round every opaque pixel, into empty pixels."""
        a = self.a[..., 3] == 255
        p = np.pad(a, 1)
        ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~a & (self.a[..., 3] == 0)
        if only_where is not None:
            ring &= only_where
        self.a[ring] = INK + (255,)


def geometry(f: np.ndarray) -> dict:
    # the two floor-shadow rows below the feet do not count (frame 2 has ink there), as in walk_frames
    solid = np.zeros(f.shape[:2], bool)
    solid[:-2] = f[:-2, :, 3] == 255
    ys, xs = np.where(solid)
    top, bottom = ys.min(), ys.max()
    mid = (xs.min() + xs.max() + 1) // 2
    knee = top + int((bottom - top) * 0.74)
    feet = {}
    for side, cols in (("l", slice(0, mid)), ("r", slice(mid, f.shape[1]))):
        m = solid[knee:, cols]
        yy, xx = np.where(m)
        x0 = xx.min() + (0 if side == "l" else mid)
        x1 = xx.max() + (0 if side == "l" else mid)
        feet[side] = (x0, x1, yy.max() + knee)
    return {"top": top, "bottom": bottom, "mid": mid, "feet": feet, "solid": solid, "x0": xs.min(), "x1": xs.max(),
            "rgba": f}


def strip(frames: list[np.ndarray]) -> Image.Image:
    h, w = frames[0].shape[:2]
    out = Image.new("RGBA", (w * FRAMES, h))
    for k, f in enumerate(frames):
        out.alpha_composite(Image.fromarray(f, "RGBA"), (k * w, 0))
    return out


# --- colours -------------------------------------------------------------------------------------
HAT, HAT_DK, HAT_HI, BAND = (150, 100, 60), (100, 64, 40), (184, 132, 84), (200, 50, 56)
CUSH, CUSH_DK, MINT = (246, 246, 240), (196, 204, 206), (120, 220, 180)
BOOT, BOOT_DK, WHEEL, WHEEL_HI, BUCKLE = (230, 236, 244), (150, 160, 184), (60, 60, 76), (250, 200, 80), (229, 72, 77)
BOARD, BOARD_DK, GLOW = (232, 236, 244), (120, 140, 176), (120, 240, 255)
KEY, KEY_DK, KEY_HI = (214, 200, 160), (150, 136, 100), (240, 232, 206)
STEEL, STEEL_DK, TIP = (196, 204, 220), (120, 128, 148), (229, 72, 77)


def hat(g, k):
    c = Canvas(37, 61, 5)
    # geometry() is per frame, so frame 2's bob is already in g["top"]
    up = 1 if k == 2 else 0
    t = g["top"]
    cx = 19
    # crown: rows t-4 .. t+3, with a pinch on top; band; brim t+4..t+5
    for y in range(t - 4, t + 3):
        half = 6 if y > t - 3 else 5
        for x in range(cx - half, cx + half + 1):
            c.put(x, y, HAT_HI if x < cx - 2 and y < t else HAT)
    for x in range(cx - 1, cx + 2):
        c.put(x, t - 4, HAT_DK)  # the pinch
    c.rect(cx - 6, t + 2, cx + 6, t + 3, BAND)
    c.rect(cx - 11, t + 4, cx + 11, t + 4, HAT)
    c.rect(cx - 12, t + 5, cx + 12, t + 5, HAT_DK)
    c.outline()
    return c.a


def headset(g, k):
    c = Canvas(37, 61, 0)
    # geometry() is per frame, so frame 2's bob is already in g["top"]
    up = 1 if k == 2 else 0
    t = g["top"]
    # the band over the hair, mint
    for x in range(9, 30):
        y = t + 1 + (abs(x - 19) // 4)
        c.put(x, y, MINT)
    # big cushions over both ears
    for (x0, x1) in ((3, 8), (29, 34)):
        c.rect(x0, t + 12, x1, t + 21, CUSH)
        c.rect(x0, t + 19, x1, t + 21, CUSH_DK)
        c.rect(x0 + 1, t + 13, x0 + 2, t + 14, (255, 255, 255))
    c.line(31, t + 21, 26, t + 26, (60, 60, 76))  # the boom mic
    c.put(25, t + 26, MINT)
    c.outline()
    return c.a


def skates(g, k):
    c = Canvas(37, 61, 0)
    for side in ("l", "r"):
        x0, x1, fy = g["feet"][side]
        x0, x1 = max(x0, 0), min(x1, 36)
        c.rect(x0 + 1, fy - 4, x1 - 1, fy - 1, BOOT)
        c.rect(x0 + 1, fy - 1, x1 - 1, fy - 1, BOOT_DK)
        c.rect(x0 + 2, fy - 3, x0 + 3, fy - 3, BUCKLE)
        for x in range(x0 + 1, x1, 3):
            c.put(x, fy + 1, WHEEL)
            c.put(x + 1, fy + 1, WHEEL_HI)
        c.rect(x0 + 1, fy, x1 - 1, fy, BOOT_DK)
    c.outline()
    return c.a


def board(g, k):
    c = Canvas(37, 61, 0)
    fy = max(g["feet"]["l"][2], g["feet"]["r"][2])
    hover = 1 if k in (1, 2) else 0
    y = 59 - hover
    c.rect(5, y - 1, 31, y, BOARD)
    c.rect(5, y, 31, y, BOARD_DK)
    c.rect(4, y - 1, 4, y - 1, BOARD)
    c.rect(32, y - 1, 32, y - 1, BOARD)
    c.rect(8, y + 1, 28, y + 1, GLOW, 200)
    c.outline()
    return c.a


def hand_r(g, k):
    """The right hand (viewer's right): the rightmost body pixel low on the arm."""
    solid = g["solid"]
    rows = range(g["top"] + int((g["bottom"] - g["top"]) * 0.6), g["top"] + int((g["bottom"] - g["top"]) * 0.75))
    best = None
    for y in rows:
        xs = np.where(solid[y])[0]
        if len(xs) and (best is None or xs.max() > best[0]):
            best = (xs.max(), y)
    return best


def keyboard(g, k):
    c = Canvas(37, 61, 4)
    hx, hy = hand_r(g, k)
    x0 = min(hx - 1, 30)
    # upright, from the hand up to about the shoulder
    c.rect(x0, hy - 17, x0 + 5, hy + 1, KEY)
    c.rect(x0 + 5, hy - 17, x0 + 5, hy + 1, KEY_DK)
    c.rect(x0, hy - 17, x0, hy + 1, KEY_HI)
    for y in range(hy - 15, hy, 2):
        for x in range(x0 + 1, x0 + 5, 2):
            c.put(x, y, KEY_DK)
    c.rect(x0 + 1, hy - 1, x0 + 4, hy - 1, KEY_HI)  # space bar
    c.outline()
    return c.a


def pointer(g, k):
    c = Canvas(37, 61, 6)
    hx, hy = hand_r(g, k)
    c.line(hx, hy, hx + 5, hy - 22, STEEL)
    c.line(hx + 1, hy, hx + 6, hy - 22, STEEL_DK)
    c.rect(hx + 5, hy - 24, hx + 6, hy - 23, TIP)
    c.rect(hx - 1, hy - 1, hx + 1, hy + 1, (100, 64, 40))  # the grip
    c.outline()
    return c.a


# --- Super Senior --------------------------------------------------------------------------------
TIERS = {
    1: {"hair": ((255, 196, 64), (255, 236, 150), (200, 130, 30)), "glow": (255, 200, 80), "spikes": 7},
    2: {"hair": ((255, 200, 70), (255, 240, 160), (204, 134, 34)), "glow": (255, 210, 90), "spikes": 8, "sparks": (110, 200, 255)},
    3: {"hair": ((255, 204, 80), (255, 242, 170), (206, 138, 40)), "glow": (255, 214, 100), "spikes": 8, "sparks": (110, 200, 255), "long": True},
    4: {"hair": ((64, 196, 178), (150, 236, 220), (90, 70, 160)), "glow": (150, 110, 226), "spikes": 4},
    5: {"hair": ((255, 252, 240), (255, 255, 255), (190, 226, 255)), "glow": (200, 240, 255), "spikes": 8, "notes": True},
}
NOTE = (250, 224, 90)


def senior(g, k, tier):
    spec = TIERS[tier]
    top_pad = 9
    c = Canvas(37, 61, top_pad)
    # geometry() is per frame, so frame 2's bob is already in g["top"]
    up = 1 if k == 2 else 0
    t = g["top"]
    mid, light, dark = spec["hair"]
    solid = np.zeros_like(c.a[..., 3], bool)
    solid[top_pad:top_pad + 61] = g["solid"]
    # rim glow: two soft rings outside the silhouette
    p = np.pad(solid, 2)
    near = np.zeros_like(solid)
    far = np.zeros_like(solid)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            sh = p[2 + dy:2 + dy + solid.shape[0], 2 + dx:2 + dx + solid.shape[1]]
            if abs(dy) + abs(dx) <= 1:
                near |= sh
            far |= sh
    near &= ~solid
    far &= ~solid & ~near
    flick = (k % 2)
    c.a[near] = spec["glow"] + (190,)
    pat = (np.indices(far.shape).sum(0) + flick) % 2 == 0
    c.a[far & pat] = spec["glow"] + (110,)
    # the hair: speler's own hair takes the tier's colour (by its brightness), and spikes rise
    # off it like static: triangles from the head's top arc, taller in the middle, leaning out
    hair = Canvas(37, 61, top_pad)
    f = g["rgba"]
    for y in range(0, 61):
        for x in range(37):
            r, gg, b, al = (int(v) for v in f[y, x])
            if al == 255 and y < g["top"] + 16 and r > 190 and 110 < gg < 215 and b < 110:
                lum = (r + gg + b) / 3
                hair.put(x, y, light if lum > 150 else (mid if lum > 118 else dark))
    heights = [5, 8, 11, 13, 12, 9, 6] if tier != 4 else [3, 5, 6, 6, 5, 3]
    n = len(heights)
    x_lo, x_hi = 8, 31
    for i, hgt in enumerate(heights):
        bx0 = x_lo + (x_hi - x_lo) * i / n
        bx1 = x_lo + (x_hi - x_lo) * (i + 1) / n + 1
        bc = (bx0 + bx1) / 2
        lean = (bc - 19.5) / 3.2
        tx, ty = bc + lean + ((k + i) % 2) * (0.5 if tier != 4 else 0), t + 3 - hgt - ((i + k) % 2 if tier in (1, 2, 3, 5) else 0)
        yb = t + 5
        for y in range(int(ty), yb + 1):
            fr = (y - ty) / max(yb - ty, 1)
            l = tx + (bx0 - tx) * fr
            r_ = tx + (bx1 - tx) * fr
            for x in range(int(round(l)), int(round(r_)) + 1):
                col = light if x <= l + 1 else (dark if x >= r_ - 0.5 else mid)
                hair.put(x, y, col)
    if spec.get("long"):
        # long hair down the back: strands beside the body, only where the body is not
        base = t + 9
        for y in range(base, t + 44):
            for x in list(range(3, 9)) + list(range(29, 35)):
                if not (0 <= y + top_pad < solid.shape[0]) or solid[y + top_pad, x]:
                    continue
                if abs(x - (5.5 if x < 19 else 31.5)) <= 2.6 - (y - base) / 30:
                    hair.put(x, y, mid if (x + y) % 4 else dark)
    hair.outline(only_where=~solid)
    m = hair.a[..., 3] > 0
    c.a[m] = hair.a[m]
    if "sparks" in spec:
        s = spec["sparks"]
        pts = [(2, 20), (33, 30), (4, 38), (32, 14)] if k % 2 == 0 else [(3, 28), (34, 22), (31, 40), (2, 12)]
        for (x, y) in pts:
            y = y - up
            c.put(x, y, s)
            c.put(x + 1, y + 1, s)
            c.put(x, y + 2, s)
            c.put(x + 1, y + 3, (255, 255, 255))
    if spec.get("notes"):
        # four sticky notes orbiting the waist, a quarter turn per frame
        import math
        for i in range(4):
            ang = (i / 4.0 + k / 16.0) * 2 * math.pi
            x = int(round(18 + 17 * math.cos(ang)))
            y = int(round(34 + 5 * math.sin(ang))) - up
            c.rect(x - 1, y - 1, x + 1, y + 1, NOTE)
            c.put(x - 1, y - 1, (255, 246, 170))
            c.put(x + 1, y + 1, (214, 180, 50))
    return c.a


PIECES = {"hat": hat, "headset": headset, "skates": skates, "board": board, "keyboard": keyboard, "pointer": pointer}


def main() -> None:
    frames = speler_frames()
    geos = [geometry(f) for f in frames]
    made = []
    for name, fn in PIECES.items():
        s = strip([fn(g, k) for k, g in enumerate(geos)])
        s.save(WEAR / f"{name}.png", optimize=True)
        made.append(s)
    for tier in TIERS:
        # v0.15b: the hair overlays are retired (art/characters-v15/senior.py draws one form per
        # character); kept in the preview only, no longer written to the theme.
        s = strip([senior(g, k, tier) for k, g in enumerate(geos)])
        made.append(s)
    # a preview: every piece over speler, frame 0 and frame 1
    sp = Image.open(THEME / "characters" / "speler.png").convert("RGBA")
    cells = []
    for s in made:
        for k in (0, 1, 2):
            fw = s.width // FRAMES
            cell = Image.new("RGBA", (fw, s.height), (59, 69, 88, 255))
            cell.alpha_composite(sp.crop((k * fw, 0, (k + 1) * fw, sp.height)), (0, s.height - sp.height))
            cell.alpha_composite(s.crop((k * fw, 0, (k + 1) * fw, s.height)))
            cells.append(cell)
    H = max(c.height for c in cells)
    out = Image.new("RGBA", (sum(c.width + 2 for c in cells), H), (59, 69, 88, 255))
    x = 0
    for cell in cells:
        out.alpha_composite(cell, (x, H - cell.height))
        x += cell.width + 2
    out.resize((out.width * 4, out.height * 4), Image.NEAREST).save(Path(__file__).parent / "sheet.png")


if __name__ == "__main__":
    main()
