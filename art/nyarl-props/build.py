#!/usr/bin/env python3
"""The Town Hall's furniture: Nyarlathotep's boss room on floor 15 (docs/plans/lore-q3.md 6.2), drawn like the
v0.17 room furniture: drawn in plain colours with an ink line, then put through the style pass's own furniture
rule (art/v017/style_pass.py `furniture`, slate line: greyer, cooler, darker, nothing brighter than a
colleague's face), with only the small lights and the projected slide added after it.

  av-rack.png (22 x 52)       a tall AV rack pillar on a plinth: a patch panel with short patch leads, a switch
                              and a server with rows of status lights (green, amber, a blue link), an amplifier
                              with two knobs and a level meter, a vent grille, a loose cable loop. The game draws
                              it twice, mid-left and mid-right, as cover.
  projector.png (96 x 40)     a pull-down projector screen on the back wall: the housing bar with its end caps,
                              the fabric in a black border, the weighted bottom bar with a pull tab; lit, empty.
  projector-0..4.png          the same screen, one slide per phase, each showing that mask's emblem: 0 Lean, a
                              big green up-arrow over three rising bars; 1 Self-Managing Teams, a gold pie in six
                              wedges; 2 Radical Candour, a cracked terracotta keyhole; 3 Digital Transformation, a
                              chrome visor with its teal and violet band on scan lines; 4 Unmasked, the starfield.
  stage-lip.png (32 x 12)     the front edge of the raised stage, tileable left to right: the stage's top edge
                              with a lit nosing strip, the front face in panels with a seam every 16 px and an
                              amber step light every 32, its shadow on the carpet. The game tiles it between the
                              arena and the seated audience along the bottom wall.

No text, letters or digits anywhere.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/nyarl-props/build.py

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images; deterministic.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
PROPS = REPO / "themes" / "b_helpdesk" / "props"
sys.path.insert(0, str(REPO / "art" / "v017"))
import style_pass as SP  # noqa: E402  (the furniture rule and the slate line)

INK = (20, 18, 28)


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def rect(a, x0, y0, x1, y1, c):
    x0, x1 = sorted((int(x0), int(x1))); y0, y1 = sorted((int(y0), int(y1)))
    if y1 < 0 or x1 < 0:
        return
    a[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = (*c, 255)


def px(a, x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*c, 255)


def disc(a, cx, cy, r, c):
    for y in range(-int(r) - 1, int(r) + 2):
        for x in range(-int(r) - 1, int(r) + 2):
            if x * x + y * y <= r * r + r * 0.5:
                px(a, cx + x, cy + y, c)


def outline(a, col=INK):
    m = a[..., 3] > 0
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    out = a.copy()
    out[n & ~m] = (*col, 255)
    return out


def furnish(a):
    """The style pass's furniture rule with the slate line (art/v017/style_pass.py), on 8-bit RGBA."""
    f = SP.furniture(a.astype(np.float64) / 255.0, outline=True, slate=True)
    return np.clip(np.rint(f * 255.0), 0, 255).astype(np.uint8)


def pre(c):
    """A colour drawn before the furniture rule so that it comes out near `c` (the rule darkens by ~0.68)."""
    return tuple(min(255, int(round(v / 0.68))) for v in c)


# ------------------------------------------------------------------ the AV rack
STEEL, STEEL_HI, STEEL_SH, STEEL_D = pre((74, 76, 96)), pre((112, 116, 140)), pre((52, 52, 70)), pre((34, 34, 48))
UNIT, UNIT_HI, FACE_D = pre((60, 62, 80)), pre((92, 96, 118)), pre((28, 28, 40))


def av_rack():
    """22 x 52: the pillar seen from the front and a little from above (the top lit), on a plinth."""
    W, H = 22, 52
    a = canvas(W, H)
    rect(a, 1, 1, 20, 46, STEEL)                         # the cabinet
    rect(a, 1, 1, 20, 3, STEEL_HI)                       # its top, lit
    rect(a, 1, 4, 20, 4, STEEL_SH)
    rect(a, 1, 5, 2, 46, STEEL_HI)                       # the near post lit, the far post in shade
    rect(a, 19, 5, 20, 46, STEEL_SH)
    for y in range(6, 45, 3):                            # the rail holes
        px(a, 2, y, STEEL_SH); px(a, 19, y, STEEL_D)
    # the units, top to bottom
    rect(a, 3, 6, 18, 9, UNIT)                           # a patch panel: two rows of ports
    rect(a, 3, 6, 18, 6, UNIT_HI)
    for x in range(4, 18, 2):
        px(a, x, 7, FACE_D); px(a, x + 1, 8, FACE_D)
    rect(a, 3, 11, 18, 14, UNIT)                         # a switch
    rect(a, 3, 11, 18, 11, UNIT_HI)
    rect(a, 4, 12, 17, 13, FACE_D)
    rect(a, 3, 16, 18, 22, UNIT)                         # a server, two drive bays
    rect(a, 3, 16, 18, 16, UNIT_HI)
    for x0 in (4, 11):
        rect(a, x0, 18, x0 + 5, 21, FACE_D)
        rect(a, x0 + 1, 19, x0 + 4, 19, UNIT_HI)
    rect(a, 3, 24, 18, 30, UNIT)                         # an amplifier: two knobs and a meter window
    rect(a, 3, 24, 18, 24, UNIT_HI)
    disc(a, 6, 27, 1.6, FACE_D); px(a, 5, 26, UNIT_HI)
    disc(a, 15, 27, 1.6, FACE_D); px(a, 14, 26, UNIT_HI)
    rect(a, 9, 26, 12, 28, FACE_D)
    for y in range(32, 45, 2):                           # the vent grille
        rect(a, 4, y, 17, y, FACE_D)
        rect(a, 4, y + 1, 17, y + 1, UNIT)
    rect(a, 0, 47, 21, 49, STEEL_SH)                     # the plinth, its feet
    rect(a, 0, 47, 21, 47, STEEL)
    rect(a, 1, 50, 3, 50, STEEL_D); rect(a, 18, 50, 20, 50, STEEL_D)
    out = outline(a)
    out = furnish(out)
    # after the rule: the cables and lights keep a little colour (they are what reads as "AV")
    leads = [((5, 9), (5, 12), (120, 96, 200)), ((8, 9), (9, 11), (196, 168, 70)), ((12, 9), (13, 12), (70, 110, 196)),
             ((16, 9), (16, 11), (182, 70, 74))]
    for (x0, y0), (x1, y1), col in leads:               # short patch leads from the panel down over the switch
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):
            px(out, x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, col)
    for i, x in enumerate(range(5, 17, 2)):              # the switch's port lights: green, one amber, a blinking gap
        px(out, x, 12, (110, 220, 120) if i % 3 != 1 else (236, 184, 72))
        if i % 2 == 0:
            px(out, x, 13, (60, 120, 70))
    px(out, 10, 20, (110, 220, 120)); px(out, 17, 20, (236, 184, 72))      # the drive lights
    px(out, 4, 20, (110, 220, 120))
    px(out, 17, 17, (120, 170, 255))                     # a blue link light
    for k, col in enumerate(((110, 220, 120), (110, 220, 120), (236, 184, 72))):      # the level meter
        px(out, 10 + k % 2, 28 - k, col)
    px(out, 17, 25, (232, 80, 80))                       # the amplifier's red power light
    # a loose cable loop hanging out of the grille on the near side
    for (x, y) in ((4, 36), (4, 37), (5, 38), (5, 39), (6, 40), (7, 40), (8, 39), (8, 38)):
        px(out, x, y, (120, 96, 200))
    return out


# ------------------------------------------------------------------ the projector screen
HOUSE, HOUSE_HI, HOUSE_SH = pre((66, 66, 86)), pre((108, 110, 134)), pre((40, 40, 56))
BORDER = (30, 28, 42)
FABRIC, FABRIC_SH = (150, 146, 176), (128, 124, 156)         # lit, but darker than a colleague's face


def screen_frame():
    """96 x 40: the housing bar (rows 0-4), the fabric with its black border (rows 5-35), the bottom bar and its
    pull tab. Returns the furnished frame and the slide's box (x0, y0, x1, y1) inside the border."""
    W, H = 96, 40
    a = canvas(W, H)
    rect(a, 1, 1, 94, 4, HOUSE)                          # the housing
    rect(a, 1, 1, 94, 1, HOUSE_HI)
    rect(a, 1, 4, 94, 4, HOUSE_SH)
    rect(a, 1, 1, 3, 4, HOUSE_SH); rect(a, 92, 1, 94, 4, HOUSE_SH)        # the end caps
    rect(a, 2, 2, 2, 3, HOUSE_HI)
    rect(a, 4, 5, 91, 34, pre(BORDER))                   # the fabric's black border
    rect(a, 3, 35, 92, 36, HOUSE)                        # the weighted bottom bar
    rect(a, 3, 35, 92, 35, HOUSE_HI)
    rect(a, 46, 37, 49, 38, HOUSE_SH)                    # the pull tab
    out = furnish(outline(a))
    return out, (6, 6, 89, 33)


def slide_base(out, box, col=FABRIC, sh=FABRIC_SH):
    x0, y0, x1, y1 = box
    rect(out, x0, y0, x1, y1, col)
    rect(out, x0, y1 - 1, x1, y1, sh)                    # the fabric's lower hem a shade darker
    for x in range(x0, x1 + 1, 2):                       # a faint hotspot falling off at the sides
        if x < x0 + 6 or x > x1 - 6:
            rect(out, x, y0, x, y1, sh)


def em_outline(a, box, col):
    """A 1 px dark line round what was drawn into the slide since `a` was a plain slide (marked by alpha 254)."""
    m = a[..., 3] == 254
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    x0, y0, x1, y1 = box
    inside = np.zeros_like(m); inside[y0:y1 + 1, x0:x1 + 1] = True
    a[n & ~m & inside] = (*col, 255)
    a[m, 3] = 255


def mark(a, x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*c, 254)


def mrect(a, x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            mark(a, x, y, c)


SLIDE_LINE = (40, 34, 58)


def projector(k=None):
    out, box = screen_frame()
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    if k == 4:                                           # Unmasked: the starfield fills the screen
        slide_base(out, box, (40, 28, 92), (30, 22, 72))
        for y in range(y0, y1 + 1):                      # a nebula band across it
            for x in range(x0, x1 + 1):
                d = abs((y - cy) - (x - cx) * 0.25)
                if d < 4 + 2 * math.sin(x * 0.3):
                    px(out, x, y, (78, 52, 160) if d > 2 else (104, 72, 196))
        rng = np.random.default_rng(15)
        for _ in range(34):
            x, y = int(rng.integers(x0, x1 + 1)), int(rng.integers(y0, y1 + 1))
            px(out, x, y, (170, 156, 236) if rng.random() < 0.6 else (236, 234, 250))
        for (sx, sy) in ((cx - 26, cy - 6), (cx + 18, cy + 5), (cx - 4, cy - 9)):      # three bright stars with rays
            px(out, sx, sy, (246, 246, 255))
            for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px(out, sx + dx, sy + dy, (170, 156, 236))
        for (ex, ey) in ((cx + 3, cy - 1), (cx + 9, cy - 1)):                            # and two teal points, looking out
            px(out, ex, ey, (96, 214, 200)); px(out, ex, ey + 1, (96, 214, 200))
        return out
    if k == 3:                                           # Digital: a dark blue slide with scan lines
        slide_base(out, box, (46, 54, 92), (38, 44, 78))
        for y in range(y0, y1 + 1, 2):
            rect(out, x0, y, x1, y, (40, 46, 82))
    else:
        slide_base(out, box)
    if k == 0:                                           # Lean: three rising bars and a big green up-arrow
        for i, h in enumerate((5, 9, 13)):
            mrect(out, cx - 30 + i * 6, y1 - 3 - h, cx - 27 + i * 6, y1 - 3, (112, 106, 140))
        for r in range(9):                               # the arrow head
            mrect(out, cx + 2 - r, y0 + 3 + r, cx + 2 + r, y0 + 3 + r, (64, 196, 92))
        mrect(out, cx - 2, y0 + 12, cx + 6, y1 - 3, (64, 196, 92))
        mrect(out, cx + 4, y0 + 12, cx + 6, y1 - 3, (34, 136, 62))
        for r in range(9):
            mark(out, cx + 2 + r, y0 + 3 + r, (34, 136, 62))
        em_outline(out, box, SLIDE_LINE)
    elif k == 1:                                         # Teams: a gold pie in six wedges
        R = 11.4
        for y in range(-12, 13):
            for x in range(-12, 13):
                r = math.hypot(x, y)
                if r > R:
                    continue
                ang = (math.degrees(math.atan2(-y, x)) + 360) % 360
                off = (ang - 30) % 60
                off = min(off, 60 - off)
                wedge = int(((ang - 30) % 360) // 60)
                col = (246, 210, 102) if wedge % 2 else (222, 164, 46)
                if r > 1.5 and r * math.sin(math.radians(off)) < 0.62:
                    col = (110, 72, 26)
                elif r > R - 1.3 and x + y > 3:
                    col = (170, 116, 30)
                mark(out, cx + x, cy + y, col)
        em_outline(out, box, SLIDE_LINE)
    elif k == 2:                                         # Candour: the angular terracotta shield, a keyhole cut through it, cracked
        T, TS, TL, HOLE, CR = (200, 100, 64), (146, 64, 46), (232, 142, 100), (34, 24, 40), (78, 40, 32)
        for y in range(-12, 13):                         # flat top, straight sides, then a pointed chin
            hw = 10 if y < 3 else 10 - (y - 2)
            if y == -12:
                hw = 8
            mrect(out, cx - hw, cy + y, cx + hw, cy + y, T)
            mark(out, cx - hw, cy + y, TL)
            mark(out, cx + hw, cy + y, TS); mark(out, cx + hw - 1, cy + y, TS)
        mrect(out, cx - 8, cy - 12, cx + 8, cy - 12, TL)
        for y in range(-6, 1):                           # the keyhole: a round hole and a flared slot under it
            for x in range(-4, 5):
                if x * x + (y + 3) ** 2 <= 12:
                    mark(out, cx + x, cy + y - 1, HOLE)
        for y in range(0, 9):
            hw = 1 + y // 3
            mrect(out, cx - hw, cy + y, cx + hw, cy + y, HOLE)
        for (dx, dy) in ((3, -12), (3, -11), (2, -10), (2, -9), (3, -8), (4, -7)):      # the crack: brow to the hole
            mark(out, cx + dx, cy + dy, CR)
        for (dx, dy) in ((-2, 9), (-3, 10), (-3, 11), (-4, 12)):                       # and on through the chin
            mark(out, cx + dx, cy + dy, CR)
        for (dx, dy) in ((5, -6), (6, -5), (7, -5), (8, -4)):                          # a branch to the cheek
            mark(out, cx + dx, cy + dy, CR)
        em_outline(out, box, SLIDE_LINE)
    elif k == 3:                                         # Digital: the chrome visor and its band
        vx0, vx1, vy0 = cx - 22, cx + 22, cy - 7
        for y in range(14):
            inset = (3, 2, 1, 0, 0, 0, 0, 0, 0, 0, 1, 2, 4, 6)[y]
            mrect(out, vx0 + inset, vy0 + y, vx1 - inset, vy0 + y, (196, 202, 220) if y < 10 else (146, 154, 178))
        mrect(out, vx0 + 4, vy0, vx1 - 4, vy0, (236, 240, 250))
        mrect(out, vx0, vy0 + 4, vx1, vy0 + 4, (78, 82, 104))
        mrect(out, vx0, vy0 + 8, vx1, vy0 + 8, (78, 82, 104))
        mrect(out, vx0 + 1, vy0 + 5, cx, vy0 + 7, (88, 214, 200))
        mrect(out, cx + 1, vy0 + 5, vx1 - 1, vy0 + 7, (170, 110, 250))
        mrect(out, cx - 9, vy0 + 5, cx - 8, vy0 + 7, (196, 250, 236))       # the scan
        em_outline(out, box, SLIDE_LINE)
    return out


# ------------------------------------------------------------------ the stage lip
def stage_lip():
    """32 x 12, tileable: row 0 the ink line, 1-3 the stage's top edge (a lit lilac nosing on row 1), 4 the
    nosing's shade, 5-9 the front face in two panels with a seam at x 0 and 16, an amber step light at x 23,
    10 the ink line at its foot, 11 its shadow on the carpet (half see-through)."""
    W, H = 32, 12
    a = canvas(W, H)
    rect(a, 0, 0, W - 1, 0, INK)
    rect(a, 0, 1, W - 1, 1, pre((150, 138, 196)))        # the nosing strip
    rect(a, 0, 2, W - 1, 3, pre((88, 80, 116)))          # the stage's top edge
    rect(a, 0, 4, W - 1, 4, pre((44, 38, 62)))
    rect(a, 0, 5, W - 1, 9, pre((62, 54, 84)))           # the front face
    rect(a, 0, 5, W - 1, 5, pre((80, 72, 106)))
    for sx in (0, 16):                                   # the panel seams, a lit edge after each
        rect(a, sx, 5, sx, 9, pre((38, 32, 54)))
        rect(a, sx + 1, 6, sx + 1, 9, pre((74, 66, 98)))
    rect(a, 0, 10, W - 1, 10, INK)
    out = furnish(a)
    for (x, y, c) in ((22, 7, (236, 184, 72)), (23, 7, (255, 214, 120)), (22, 8, (176, 120, 46)), (23, 8, (176, 120, 46))):
        out[y, x] = (*c, 255)                            # the amber step light
    for x in range(W):                                   # its shadow on the carpet
        out[11, x] = (14, 10, 22, 150)
    return out


def save(a, name):
    p = PROPS / name
    Image.fromarray(a, "RGBA").save(p, optimize=True)
    im = Image.open(p)
    print(f"themes/b_helpdesk/props/{name}  {im.width}x{im.height}")


def main():
    save(av_rack(), "av-rack.png")
    save(projector(None), "projector.png")
    for k in range(5):
        save(projector(k), f"projector-{k}.png")
    save(stage_lip(), "stage-lip.png")


if __name__ == "__main__":
    main()
