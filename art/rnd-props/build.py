#!/usr/bin/env python3
"""Props of the R&D floor (floor 15, docs/plans/lore-q3.md section 4), drawn like the v0.17 props:
the muted, slightly cool furniture palette of the style pass, a 1 px ink outline on what the player
can break or use, hit and broken looks next to the whole one.

  testrig.png, testrig_hit1.png, testrig_hit2.png (42 x 48), testrig_broken.png (42 x 22),
  testrig_charge.png (42 x 48): a tesla-style coil on the breakable computers' hazard cart (the
      cart is cut from props/tower.png, our own art, so the rig sits in the same family), its ball
      glowing; the charge look: the ball white-hot violet, arcs crackling (the 1 s tell).
  vent.png, vent_on.png (30 x 30): a perforated raised-floor tile with a painted arrow pointing up
      (the game turns it); on: the louvres open, the arrow lit, air streaming out.
  journal.png, journal_lit.png (21 x 26, the size of lectern.png): a lab notebook open on a lab
      stand, a violet ribbon; lit: the lectern's pale rim.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/rnd-props/build.py

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
PROPS = REPO / "themes" / "b_helpdesk" / "props"
INK = (20, 18, 28)
COP, COP_HI, COP_SH = (132, 92, 64), (172, 128, 90), (88, 60, 46)
STEEL, STEEL_HI, STEEL_SH = (104, 108, 124), (150, 154, 170), (66, 68, 84)
DARK, DARK_HI = (44, 42, 58), (70, 68, 88)
GLOW, GLOW_HI = (150, 112, 220), (206, 180, 255)


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def rect(a, x0, y0, x1, y1, c):
    if y1 < 0 or x1 < 0:
        return
    a[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = (*c, 255)


def px(a, x, y, c):
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*c, 255)


def disc(a, cx, cy, r, c):
    for y in range(-r, r + 1):
        hw = int(round(math.sqrt(max(0.0, r * r - y * y + r * 0.6))))
        rect(a, cx - hw, cy + y, cx + hw, cy + y, c)


def outline(a, col=INK):
    m = a[..., 3] > 0
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    out = a.copy()
    out[n & ~m] = (*col, 255)
    return out


def over(dst, src, ox=0, oy=0):
    h, w = src.shape[:2]
    m = src[..., 3] > 0
    sub = dst[oy:oy + h, ox:ox + w]
    sub[m[:sub.shape[0], :sub.shape[1]]] = src[:sub.shape[0], :sub.shape[1]][m[:sub.shape[0], :sub.shape[1]]]


def cart():
    """The hazard cart of the breakable computers, rows 30-47 of props/tower.png."""
    t = np.asarray(Image.open(PROPS / "tower.png").convert("RGBA"))
    return t[30:48].copy()


def coil(stage="whole"):
    """The coil itself (no cart), 42 x 32, its foot on row 31: an insulating foot, a copper winding
    on a steel core, a steel ball on top that glows; a control box with a dial on the side."""
    a = canvas(42, 32)
    rect(a, 14, 27, 27, 31, DARK)                                   # the foot
    rect(a, 14, 27, 27, 27, DARK_HI)
    rect(a, 16, 25, 25, 26, STEEL_SH)
    bend = 1 if stage == "hit2" else 0
    for y in range(12, 25):                                         # the winding: copper bands on the core
        dx = bend if y < 17 else 0
        rect(a, 17 + dx, y, 24 + dx, y, COP if y % 2 else COP_SH)
        px(a, 17 + dx, y, COP_HI if y % 2 else COP)
        px(a, 24 + dx, y, COP_SH)
    rect(a, 19 + bend, 10, 22 + bend, 11, STEEL)                    # the neck
    bx, by = 21 + bend, 6
    disc(a, bx, by, 5, STEEL)                                       # the ball
    disc(a, bx - 1, by - 1, 3, STEEL_HI)
    if stage == "charge":
        disc(a, bx, by, 5, GLOW)
        disc(a, bx - 1, by - 1, 3, GLOW_HI)
        disc(a, bx - 1, by - 1, 1, (255, 255, 255))
    elif stage in ("whole", "hit1"):
        disc(a, bx, by, 5, (112, 100, 150))                             # the ball glowing softly from inside
        disc(a, bx - 1, by - 1, 3, (150, 132, 204))
        px(a, bx - 2, by - 2, (226, 214, 255))
        px(a, bx + 2, by + 2, GLOW); px(a, bx + 3, by + 1, GLOW); px(a, bx + 1, by + 3, GLOW)
        px(a, bx - 2, by - 2, GLOW_HI)
    else:                                                          # hit2: the ball cracked, the glow guttering
        px(a, bx + 2, by + 2, GLOW)
        for (dx, dy) in ((-1, -4), (0, -3), (0, -2), (1, -1), (1, 0), (2, 1)):
            px(a, bx + dx, by + dy, INK)
    # the control box on the cart, a cable to the foot
    rect(a, 4, 22, 11, 31, STEEL_SH)
    rect(a, 5, 23, 10, 30, STEEL)
    rect(a, 5, 23, 10, 23, STEEL_HI)
    disc(a, 7, 26, 1, DARK)
    px(a, 7, 25, (220, 210, 140))
    px(a, 9, 29, (120, 190, 110) if stage != "hit2" else (200, 70, 70)); px(a, 6, 29, (200, 70, 70))
    for x in range(12, 14):
        px(a, x, 29, DARK)
    if stage in ("hit1", "hit2"):                                    # a dent, a scorch, the dial knocked round
        rect(a, 21, 17, 23, 20, (52, 40, 40))
        px(a, 22, 18, COP_SH)
        px(a, 9, 24, INK); px(a, 10, 25, INK)
        px(a, 7, 25, STEEL); px(a, 8, 26, (220, 210, 140))
    if stage == "hit2":
        for (x, y) in ((25, 14), (26, 13), (26, 15)):               # a loose turn of wire
            px(a, x + bend, y, COP_HI)
    return a


def arcs(a, cx, cy, n, seed):
    """Crackling arcs from the ball: short zig-zags of white and violet (not outlined)."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        ang = -math.pi / 2 + (k - (n - 1) / 2) * 0.9 + rng.normal(0, 0.15)
        x, y = cx + 5 * math.cos(ang), cy + 5 * math.sin(ang)
        for i in range(6):
            x += 1.4 * math.cos(ang) + rng.integers(-1, 2) * 0.8
            y += 1.4 * math.sin(ang) + rng.integers(-1, 2) * 0.8
            px(a, int(round(x)), int(round(y)), (255, 255, 255) if i % 2 == 0 else GLOW_HI)


def testrig(stage):
    a = canvas(42, 48)
    over(a, cart(), 0, 30)
    c = outline(coil(stage))
    over(a, c, 0, 0)
    if stage == "charge":
        arcs(a, 21, 6, 4, 3)
    if stage == "hit1":
        for (x, y) in ((27, 9), (28, 8)):
            px(a, x, y, (255, 244, 170))
    if stage == "hit2":
        for (x, y) in ((28, 4), (30, 3), (29, 6)):
            px(a, x, y, (255, 244, 170))
    return a


def testrig_broken():
    """The wreck, 42 x 22: the cart, the coil fallen over on it, the ball rolled off, smoke."""
    a = canvas(42, 22)
    over(a, cart(), 0, 4)
    w = canvas(42, 22)
    for x in range(8, 30):                                          # the winding lying across the cart
        rect(w, x, 1, x, 4, COP if x % 2 else COP_SH)
    rect(w, 4, 0, 8, 5, DARK)
    rect(w, 30, 2, 31, 3, STEEL)
    disc(w, 35, 2, 2, (96, 88, 128))
    px(w, 34, 1, STEEL_HI)
    for (x, y) in ((14, 2), (15, 3), (22, 2), (23, 1)):
        px(w, x, y, INK)
    over(a, outline(w), 0, 0)
    return a


def vent(on):
    """A raised-floor tile, 30 x 30: a metal frame, a field of holes, a painted arrow pointing up."""
    a = canvas(30, 30)
    rect(a, 1, 1, 28, 28, (58, 56, 74))
    rect(a, 1, 1, 28, 1, (82, 80, 100)); rect(a, 1, 1, 1, 28, (82, 80, 100))
    rect(a, 28, 2, 28, 28, (40, 38, 54)); rect(a, 2, 28, 28, 28, (40, 38, 54))
    hole = (24, 22, 34) if not on else (150, 122, 220)
    for y in range(4, 27, 3):
        for x in range(4, 27, 3):
            px(a, x, y, hole)
            if on:
                px(a, x, y - 1, (206, 186, 255))
    paint = (150, 132, 56) if not on else (236, 210, 96)
    shade = (110, 96, 46) if not on else (190, 160, 60)
    for k in range(7):                                              # the arrow head
        rect(a, 15 - k, 6 + k, 14 + k, 6 + k, paint)
    rect(a, 12, 13, 17, 23, paint)                                  # its shaft
    rect(a, 17, 13, 17, 23, shade)
    for (x, y) in ((13, 16), (16, 20), (14, 22)):                   # worn paint
        px(a, x, y, (128, 112, 52) if not on else (214, 186, 80))
    out = outline(a)
    if on:                                                          # the gust: streaks of air off the top edge
        for (x, y, n) in ((6, 0, 3), (14, 0, 4), (22, 0, 3)):
            for i in range(n):
                px(out, x + (i % 2), y + i * 0, (226, 214, 255))
        out[0, 5:25:4] = (226, 214, 255, 255)
        out[29, 3:27:6] = (110, 90, 170, 255)                       # the tile lifted a hair: a shadow line
    return out


def journal(lit):
    """A lab notebook open on a lab stand, 21 x 26 (lectern.png's size)."""
    a = canvas(21, 26)
    rect(a, 9, 12, 11, 22, STEEL)                                   # the stand's column
    rect(a, 9, 12, 9, 22, STEEL_HI)
    rect(a, 4, 22, 16, 23, STEEL_SH)                                # its feet
    rect(a, 3, 24, 6, 24, STEEL_SH); rect(a, 14, 24, 17, 24, STEEL_SH)
    rect(a, 2, 9, 18, 12, DARK)                                     # the tray it rests on
    rect(a, 2, 9, 18, 9, DARK_HI)
    page, page_sh, ruled = (204, 198, 176), (168, 160, 140), (130, 136, 160)
    if lit:
        page, page_sh = (232, 226, 204), (190, 182, 160)
    rect(a, 2, 3, 9, 9, page)                                       # the left page
    rect(a, 11, 3, 18, 9, page)                                     # the right page
    rect(a, 10, 4, 10, 9, page_sh)                                  # the gutter
    rect(a, 2, 3, 9, 3, page_sh)
    for y in (5, 7):
        rect(a, 3, y, 8, y, ruled); rect(a, 12, y, 17 - (y == 7) * 2, y, ruled)
    rect(a, 13, 8, 15, 8, (90, 80, 150))                            # a little sketch (a circle of dots)
    rect(a, 10, 9, 10, 13, (130, 92, 210))                          # the ribbon
    out = outline(a)
    if lit:                                                         # the lectern's pale rim
        m = out[..., 3] > 0
        n = np.zeros_like(m)
        n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
        out[n & ~m] = (92, 106, 107, 255)
    return out


def main():
    files = {
        "testrig.png": testrig("whole"), "testrig_hit1.png": testrig("hit1"), "testrig_hit2.png": testrig("hit2"),
        "testrig_charge.png": testrig("charge"), "testrig_broken.png": testrig_broken(),
        "vent.png": vent(False), "vent_on.png": vent(True),
        "journal.png": journal(False), "journal_lit.png": journal(True),
    }
    for name, arr in files.items():
        Image.fromarray(arr, "RGBA").save(PROPS / name)
        print(PROPS / name, arr.shape[1], "x", arr.shape[0])


if __name__ == "__main__":
    main()
