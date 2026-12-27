#!/usr/bin/env python3
"""The Town Hall, art round 5: the audience's reactions, Nyarlathotep's mantle, the stage light and the curtain
(docs/plans/lore-q3.md 6.2; the hall of art/nyarl-props/build.py, the audience of art/v017/nyarl_extras.py).

  audience-react.png (224 x 108)  the three colleagues of props/audience.png (same rows, same 32 x 36 cells, the
                                  chair drawn exactly as there, so a cell swaps cleanly with audience.png), 7
                                  columns: 0-1 a hand up, waving (B lower and out), 2-3 panic (both hands at the
                                  head, hair standing up, a white sweat drop; in B the body jolts up 1 px and the
                                  hair springs higher), 4-5 cheer (A both arms up in a V, B clapping over the
                                  head), 6 the empty seat (the chair, the desk behind it with the laptop left
                                  open, a fallen sheet of paper).
  nyarl-mantle.png (416 x 72)     4 frames of 104 x 72, drawn behind his unmasked sprite, centred on him, the
                                  frame's bottom row at his feet: a torn cloak of night sky from his shoulders out
                                  to both sides and down to the floor, a high ragged collar behind his head,
                                  tendrils reaching out; only the tendril and hem tips move between frames.
  stage-light.png (80 x 28)       a pool of light on the floor: pure white, alpha in four ordered-dither (Bayer
                                  4 x 4) steps 0.45 / 0.30 / 0.15 / 0 from the middle out. The game tints it.
  hall-curtain.png (32 x 42)      the back wall's stage curtain, tileable left to right: plum velvet folds, a
                                  darker valance band with a thin gold trim on top, a soft shadow on the last 2 rows.

No text, letters or digits anywhere; no random draws outside a fixed seed.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/nyarl-props/hall.py [check dir]

With a check dir it also writes art5-check-*.png there (3x, on the hall's purple floor).

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images; deterministic.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "themes" / "b_helpdesk"
PROPS = THEME / "props"
sys.path.insert(0, str(REPO / "art" / "v017"))
import nyarl_extras as NE  # noqa: E402  (the audience's colleagues, chair and colours)

INK = NE.INK
SKIN, SKIN_SH = NE.SKIN, NE.SKIN_SH
TEAL, MINT = NE.TEAL, NE.MINT
CHAIR, CHAIR_HI, CHAIR_SH = NE.CHAIR, NE.CHAIR_HI, NE.CHAIR_SH
SWEAT, SWEAT_SH = (242, 244, 250), (170, 196, 230)


def put(a, x, y, col):
    x, y = int(round(x)), int(round(y))
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*col, 255)


def fill(a, x0, y0, x1, y1, col):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            put(a, x, y, col)


def ring(m):
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    return n & ~m


def outline(a, col=INK):
    """A 1 px ink line round everything opaque (no wrap-round at the cell's edges)."""
    a[ring(a[..., 3] > 0)] = (*col, 255)
    return a


# ------------------------------------------------------------------ 1. the audience's reactions
def chair(a):
    """The office chair from behind, exactly as nyarl_extras.audience_cell draws it."""
    cx = 16
    fill(a, cx - 8, 19, cx + 8, 29, CHAIR)
    fill(a, cx - 8, 19, cx + 8, 19, CHAIR_HI); fill(a, cx - 8, 19, cx - 8, 29, CHAIR_HI)
    fill(a, cx + 7, 19, cx + 8, 29, CHAIR_SH)
    for y in range(20, 28, 2):
        for x in range(cx - 6, cx + 6, 2):
            put(a, x + (y // 2) % 2, y, CHAIR_SH)
    fill(a, cx - 9, 29, cx + 9, 30, CHAIR_SH)
    fill(a, cx - 1, 31, cx + 1, 32, (150, 156, 180))
    fill(a, cx - 8, 33, cx + 8, 33, CHAIR_SH)
    fill(a, cx - 9, 34, cx - 7, 34, (40, 40, 56)); fill(a, cx + 7, 34, cx + 9, 34, (40, 40, 56))


def stroke(a, pts, w, col):
    """A limb: a polyline stamped with a w x w square (w 2 or 3)."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            y = y0 + (y1 - y0) * k / n
            xi, yi = int(round(x)), int(round(y))
            fill(a, xi - (w - 1) // 2, yi - (w - 1) // 2, xi + w // 2, yi + w // 2, col)


def arm(layer, pts, sp, hand, shade=False, open_hand=False):
    """A raised sleeve along `pts` (3 px, the top's colour; its shade on the outer edge when `shade`) and a hand at
    `hand`: a 3 x 3 fist, or with `open_hand` an open palm with its fingers spread above it."""
    stroke(layer, pts, 3, sp["top"])
    if shade:
        stroke(layer, [(x + 1, y) for (x, y) in pts], 1, sp["top_sh"])
    hx, hy = hand
    fill(layer, hx - 1, hy - 1, hx + 1, hy + 1, SKIN)
    put(layer, hx + 1, hy + 1, SKIN_SH); put(layer, hx, hy + 1, SKIN_SH)
    if open_hand:
        put(layer, hx - 1, hy - 2, SKIN); put(layer, hx + 1, hy - 2, SKIN)    # the fingers, spread
        put(layer, hx - 2, hy, SKIN)                                         # the thumb


def person(c, pose, k):
    """The colleague of row c without the chair: shoulders, head from behind (looking ahead), hair, and the arms
    of `pose` ('hand', 'panic', 'cheer'), frame k 0/1. Returns (body, arms) layers, unoutlined."""
    W, H = 32, 36
    a = np.zeros((H, W, 4), np.uint8)
    arms = np.zeros((H, W, 4), np.uint8)
    cx = hx = 16
    sp = NE.COLLEAGUES[c]
    side = 1 if c != 1 else -1                               # which hand goes up (the bald one uses his left)
    fill(a, cx - 11, 19, cx + 11, 25, sp["top"])             # the shoulders
    fill(a, cx + 7, 19, cx + 11, 25, sp["top_sh"])
    rest_l = not (pose in ("panic", "cheer") or (pose == "hand" and side < 0))
    rest_r = not (pose in ("panic", "cheer") or (pose == "hand" and side > 0))
    if rest_l:
        fill(a, cx - 12, 22, cx - 9, 27, sp["top_sh"])
    if rest_r:
        fill(a, cx + 9, 22, cx + 12, 27, sp["top_sh"])
    for y in range(4, 19):                                   # the head
        hw = int(round(6.2 * math.sqrt(max(0.0, 1 - ((y - 11.5) / 7.8) ** 2))))
        fill(a, hx - hw, y, hx + hw, y, SKIN)
    fill(a, hx - 2, 16, hx + 2, 19, SKIN_SH)
    for y in range(3, 17):                                   # the hair from behind
        hw = int(round(6.6 * math.sqrt(max(0.0, 1 - ((y - 10) / 7.6) ** 2))))
        if sp["style"] == "bald":
            if y < 9:
                continue
            for x in range(hx - hw, hx + hw + 1):
                if abs(x - hx) >= hw - 2:
                    put(a, x, y, sp["hair"])
            continue
        fill(a, hx - hw, y, hx + hw, y, sp["hair"])
        put(a, hx - hw + 1, y, sp["hair_hi"]); put(a, hx + hw, y, sp["hair_sh"])
    if sp["style"] == "bun":
        fill(a, hx - 2, 0, hx + 2, 3, sp["hair"]); put(a, hx - 1, 1, sp["hair_hi"])
    if sp["style"] == "curls":
        for (dx, dy) in ((-7, 8), (7, 8), (-7, 12), (7, 12), (-6, 15), (6, 15), (-3, 2), (3, 2)):
            fill(a, hx + dx, dy, hx + dx + 1, dy + 1, sp["hair"])
            put(a, hx + dx, dy, sp["hair_hi"])
    if sp["style"] == "bald":
        put(a, hx - 3, 6, (190, 222, 210)); put(a, hx - 2, 5, (190, 222, 210))
    put(a, hx - 7, 11, TEAL); put(a, hx + 7, 11, TEAL)       # the glowing earpieces, as in the centre column

    if pose == "panic":                                      # hair standing up: spikes over the crown
        up = k                                               # in B it springs a pixel higher
        if sp["style"] == "bun":                             # strands sprung loose: fly-aways off the crown and temples
            for (x, y) in ((hx - 7, 6), (hx - 8, 5), (hx + 7, 6), (hx + 8, 5), (hx - 4, 3), (hx - 5, 2), (hx + 4, 3), (hx + 5, 2)):
                put(a, x, y, sp["hair"])
            if up:
                put(a, hx - 9, 4, sp["hair"]); put(a, hx + 9, 4, sp["hair"]); put(a, hx - 6, 1, sp["hair"]); put(a, hx + 6, 1, sp["hair"])
            put(a, hx - 8, 5, sp["hair_hi"])
        elif sp["style"] == "bald":                          # the fringe flares out sideways and up
            for sgn in (-1, 1):                              # the fringe bristles out under the hands
                put(a, hx + sgn * 7, 12, sp["hair"]); put(a, hx + sgn * 8, 12 - up, sp["hair"])
                put(a, hx + sgn * 7, 14, sp["hair"]); put(a, hx + sgn * 8, 15 - up, sp["hair"])
            put(a, hx, 3, sp["hair"]); put(a, hx + 1, 2, sp["hair"]); put(a, hx + 1, 1 - up, sp["hair_hi"])  # the one strand on top, up
        else:                                                # the curls fly up
            for (dx, dy) in ((-5, 1), (-1, 0), (3, 0), (6, 2)):
                fill(a, hx + dx, dy - up, hx + dx + 1, dy + 2 - up, sp["hair"])
                put(a, hx + dx, dy - up, sp["hair_hi"])
        # both arms: elbows out wide, the hands clutching the sides of the head
        arm(arms, [(cx - 9, 20), (cx - 13, 14), (cx - 8, 9)], sp, (cx - 8, 9))
        arm(arms, [(cx + 9, 20), (cx + 13, 14), (cx + 8, 9)], sp, (cx + 8, 9), shade=True)
    elif pose == "hand":
        s = side
        if k == 0:                                           # high, straight up
            arm(arms, [(cx + s * 9, 20), (cx + s * 12, 13), (cx + s * 12, 4)], sp, (cx + s * 12, 3), shade=s > 0, open_hand=True)
        else:                                                # the wave: the hand lower and out
            arm(arms, [(cx + s * 9, 20), (cx + s * 12, 14), (cx + s * 13, 7)], sp, (cx + s * 13, 6), shade=s > 0, open_hand=True)
    elif pose == "cheer":
        if k == 0:                                           # a V: both arms high and wide
            arm(arms, [(cx - 9, 20), (cx - 12, 12), (cx - 13, 6)], sp, (cx - 13, 4), open_hand=True)
            arm(arms, [(cx + 9, 20), (cx + 12, 12), (cx + 13, 6)], sp, (cx + 13, 4), shade=True, open_hand=True)
        else:                                                # clapping: the arms lower, hands meeting over the head
            arm(arms, [(cx - 9, 20), (cx - 11, 11), (cx - 3, 4)], sp, (cx - 2, 3))
            arm(arms, [(cx + 9, 20), (cx + 11, 11), (cx + 3, 4)], sp, (cx + 2, 3), shade=True)
            put(arms, cx - 5, 1, SWEAT); put(arms, cx + 5, 1, SWEAT)            # two clap ticks
    return a, arms


def compose(body, arms, lift, sweat=None):
    """Arms over the body with an ink seam where a sleeve crosses hair or face; the person lifted `lift` px."""
    m = arms[..., 3] > 0
    seam = ring(m) & (body[..., 3] > 0)
    seam[19:, :] = False                                     # no seam where the sleeve leaves the shoulder
    out = body.copy()
    out[seam] = (*INK, 255)
    out[m] = arms[m]
    if lift:
        out = np.concatenate([out[lift:], np.zeros((lift, out.shape[1], 4), np.uint8)], axis=0)
    if sweat:
        x, y = sweat
        put(out, x, y, SWEAT)                                # a drop: the point, then two rows 2 wide
        fill(out, x, y + 1, x + 1, y + 2, SWEAT); put(out, x + 1, y + 2, SWEAT_SH)
    return out


def react_cell(c, col):
    W, H = 32, 36
    if col == 6:
        return empty_seat()
    pose, k = (("hand", 0), ("hand", 1), ("panic", 0), ("panic", 1), ("cheer", 0), ("cheer", 1))[col]
    body, arms = person(c, pose, k)
    lift = 1 if (pose == "panic" and k == 1) else 0
    sweat = None
    if pose == "panic":                                      # the drop beside the temple, flicked up in B
        sweat = (25, 4) if k == 0 else (26, 2)
        if c == 1:
            sweat = (5, 4) if k == 0 else (4, 2)
    p = compose(body, arms, lift, sweat)
    a = np.zeros((H, W, 4), np.uint8)
    a[p[..., 3] > 0] = p[p[..., 3] > 0]
    chair(a)
    return outline(a)


DESK, DESK_HI, DESK_FACE, DESK_D = (97, 95, 87), (118, 116, 106), (80, 76, 68), (60, 58, 56)   # room/desk-back.png's
LID, LID_HI, LID_SH = (54, 58, 76), (88, 94, 118), (38, 40, 56)
GLOW_DESK = (98, 132, 126)
PAPER, PAPER_SH = (214, 216, 228), (160, 164, 186)


def empty_seat():
    """Nobody: the desk they sat at behind the empty chair (room/desk-back.png's colours), the laptop left open on
    it (its lid's back toward us, the screen's teal light spilling on the desk at its sides), a mug, and a sheet
    of paper fallen on the floor beside the chair."""
    W, H = 32, 36
    a = np.zeros((H, W, 4), np.uint8)
    fill(a, 1, 13, 30, 16, DESK)                             # the desk top, the full seat wide
    fill(a, 1, 13, 30, 13, DESK_HI)
    fill(a, 1, 17, 30, 18, DESK_FACE)                        # its near edge
    fill(a, 1, 18, 30, 18, DESK_D)
    fill(a, 10, 5, 21, 13, LID)                              # the lid's back
    fill(a, 10, 5, 21, 5, LID_HI); fill(a, 10, 5, 10, 13, LID_HI)
    fill(a, 20, 6, 21, 13, LID_SH)
    put(a, 15, 8, LID_HI); put(a, 16, 8, LID_HI); put(a, 15, 9, LID_HI); put(a, 16, 9, LID_SH)      # a plain round sticker
    fill(a, 8, 14, 9, 15, GLOW_DESK); fill(a, 22, 14, 23, 15, GLOW_DESK)    # the screen's light on the desk
    fill(a, 10, 14, 21, 14, LID_SH)                          # the lid's shadow on the desk
    fill(a, 25, 10, 27, 13, (196, 200, 214)); put(a, 28, 11, (196, 200, 214)); fill(a, 25, 10, 27, 10, (110, 84, 70))  # a mug, coffee left in it
    a = outline(a)
    for (x, y) in ((9, 6), (9, 8), (22, 7), (22, 9)):        # the light leaking past the lid's edges
        put(a, x, y, TEAL)
    b = np.zeros((H, W, 4), np.uint8)
    chair(b)
    fill(b, 23, 30, 28, 32, PAPER)                           # the fallen sheet, one corner folded
    fill(b, 23, 32, 28, 32, PAPER_SH); put(b, 28, 30, PAPER_SH)
    fill(b, 24, 31, 26, 31, (186, 190, 206))                 # a few lines of (unreadable) print
    b = outline(b)
    m = b[..., 3] > 0
    a[m] = b[m]
    return a


def audience_react():
    # audience.png's bun row carries 5 ink pixels on its bottom row (nyarl_extras' outline wraps round the cell:
    # the bun touches the top); they read as a shadow under the chair's base, so every cell of that row keeps
    # them and the chair swaps pixel for pixel
    old = np.asarray(Image.open(PROPS / "audience.png").convert("RGBA"))
    rows = []
    for c in range(3):
        cells = [react_cell(c, col) for col in range(7)]
        ref = old[c * 36 + 35, 32:64]
        for cell in cells:
            keep = ref[:, 3] > 0
            cell[35, keep] = ref[keep]
        rows.append(np.concatenate(cells, axis=1))
    return np.concatenate(rows, axis=0)


# ------------------------------------------------------------------ 2. the mantle
V_INK = INK
V_DEEP, V_DARK, V_MID, V_LIGHT, V_RIM = (24, 16, 54), (36, 26, 86), (58, 40, 124), (84, 58, 168), (134, 110, 214)
STAR_DIM, STAR, STAR_HI = (150, 132, 226), (196, 184, 250), (242, 244, 250)
MW, MH, MCX = 104, 72, 52


def disc_mask(m, x, y, r):
    H, W = m.shape
    r2 = r * r + r * 0.4
    for yy in range(int(y - r - 1), int(y + r + 2)):
        for xx in range(int(x - r - 1), int(x + r + 2)):
            if 0 <= yy < H and 0 <= xx < W and (xx - x) ** 2 + (yy - y) ** 2 <= r2:
                m[yy, xx] = True


def tendril(m, pts, w0, w1=1.0, steps=60):
    """A tapering stroke along a Catmull-Rom curve through `pts` (width w0 at the root, w1 at the tip)."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    segs = len(pts) - 1
    for i in range(steps + 1):
        u = i / steps * segs
        j = min(int(u), segs - 1)
        t = u - j
        p0, p1, p2, p3 = P[j], P[j + 1], P[j + 2], P[j + 3]
        xy = [0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                     + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)]
        disc_mask(m, xy[0], xy[1], (w0 + (w1 - w0) * (i / steps) ** 0.8) / 2)


# the right half's tendrils (x outward from his middle, y down from the frame's top), mirrored for the left half
# with their own sway: control points root to tip, root width, and the tip's sway (dx, dy) over the four frames
TENDRILS = [
    ([(9, 23), (12, 14), (15, 8), (18, 3)], 7, (1, 1)),               # the ragged collar, beside his head
    ([(15, 25), (22, 18), (28, 14), (31, 10)], 6, (1, 1)),            # its second point, flaring out
    ([(42, 27), (47, 21), (50, 14), (48, 9)], 5, (1, 1)),             # the wing's tip reaching up and curling in
    ([(16, 44), (18, 56), (18, 64), (17, 71)], 9, (1, 0)),            # hanging to the floor beside him
    ([(28, 42), (31, 54), (33, 63), (31, 70)], 8, (2, 1)),            # the second, its tip curling in on the floor
    ([(38, 40), (43, 50), (46, 58), (44, 64)], 7, (2, 1)),            # the third, shorter, curling in
    ([(46, 36), (50, 43), (50, 51), (47, 55)], 5, (1, 2)),            # the wing's outer edge, a short claw
]


def mantle_mask(k):
    m = np.zeros((MH, MW), bool)
    ph = k * math.pi / 2
    for x in range(MW):                                      # the spread cloak: out from his shoulders like torn wings
        d = abs(x + 0.5 - MCX)
        if d > 45:
            continue                                         # the outer edge is the tendrils' own
        top = 19 + 8 * (d / 50) ** 1.6 - (1 if int(d) % 5 == 2 else 0)
        bot = 49 - 9 * (d / 50) + (2 if int(d + (k % 2)) % 6 < 2 else 0)
        m[int(round(top)):int(bot) + 1, x] = True
        for y in range(int(bot) + 1, MH):                    # behind him it hangs to the floor, narrowing to his feet
            t = (y - 44) / (MH - 1 - 44)
            if d <= 11 - 4 * t and not (y > MH - 4 and int(d) == 2 + (k % 2)):
                m[y, x] = True
    for side in (1, -1):
        for i, (pts, w, (sx, sy)) in enumerate(TENDRILS):
            a_ = ph + i * 1.7 + (0 if side > 0 else 2.3)
            dx, dy = sx * math.sin(a_), sy * math.cos(a_)
            pp = [list(p) for p in pts]
            pp[-1][0] += dx; pp[-1][1] += dy
            pp[-2][0] += dx * 0.4; pp[-2][1] += dy * 0.4
            pp[-1][1] = min(pp[-1][1], MH - 1)
            tendril(m, [(MCX - 0.5 + side * (min(p[0], 48.5) + 0.5), p[1]) for p in pp], w)
    for (cxh, cyh, r) in ((23, 35, 1.8), (82, 37, 1.8), (32, 43, 1.3), (71, 45, 1.3), (12, 33, 1.2), (93, 31, 1.2)):
        hole = np.zeros_like(m)                              # tears through the cloak, the floor showing through
        disc_mask(hole, cxh + (k % 2) * (1 if cxh > MCX else -1), cyh, r)
        m &= ~hole
    m[:, :2] = False; m[:, -2:] = False; m[0, :] = False         # a free column on each side for the ink
    return m


def mantle_frame(k, rng_stars):
    m = mantle_mask(k)
    a = np.zeros((MH, MW, 4), np.uint8)
    yy, xx = np.mgrid[0:MH, 0:MW]
    # the night sky inside: indigo, a violet nebula sweeping out from his shoulders, ordered dither between bands
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    neb = (np.sin(xx * 0.11 + yy * 0.05) * 0.5 + 0.5) * 0.55 + (np.sin(xx * 0.31 - yy * 0.23 + 1.0) * 0.5 + 0.5) * 0.25
    neb += np.clip(1.0 - np.abs(yy - (28 + np.abs(xx - MCX) * 0.45)) / 9.0, 0, 1) * 0.45   # the band along the arms
    lv = np.clip(neb * 2.2, 0, 2.999) + bayer[yy % 4, xx % 4] - 0.5
    lv = np.clip(np.floor(lv), 0, 2).astype(int)
    pal = np.array([V_DEEP, V_DARK, V_MID])
    a[..., :3] = pal[lv]
    a[..., 3] = 255
    a[~m] = 0
    # the middle, where his body stands: kept dark
    dm = np.abs(xx - MCX + 0.5)
    mid = ((dm <= 6) | ((dm <= 9) & (bayer[yy % 4, xx % 4] < (9 - dm) / 3))) & m & (yy > 20)
    a[mid, :3] = V_DEEP
    # a lit rim on the upper edges, a light line inside the ink (reads as cloth catching violet light)
    up = m & ~np.roll(m, 1, 0)
    a[up & (yy > 1), :3] = V_LIGHT
    left = m & ~np.roll(m, 1, 1)
    right = m & ~np.roll(m, -1, 1)
    a[(left & (xx < MCX) | right & (xx > MCX)) & ~up & (yy < MH - 8), :3] = V_MID
    # the stars: fixed in the sky (so they do not crawl), a few twinkle per frame
    for (x, y, b) in rng_stars:
        if m[y, x] and not mid[y, x] and not up[y, x]:
            if b == 2:
                a[y, x, :3] = STAR_HI
                for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if m[y + dy, x + dx]:
                        a[y + dy, x + dx, :3] = STAR_DIM if (k + x) % 4 else STAR
            else:
                tw = (x * 7 + y * 3 + k) % 5 == 0
                a[y, x, :3] = STAR_HI if tw else (STAR if b else STAR_DIM)
    return outline(a, V_INK)


def stars():
    rng = np.random.default_rng(1515)
    out = []
    for _ in range(150):
        x, y = int(rng.integers(2, MW - 2)), int(rng.integers(2, MH - 2))
        out.append((x, y, 1 if rng.random() < 0.4 else 0))
    for (x, y) in ((22, 40), (84, 34), (38, 58), (68, 56), (12, 54), (95, 27), (70, 8), (34, 9)):
        out.append((x, y, 2))
    return out


def mantle():
    st = stars()
    return np.concatenate([mantle_frame(k, st) for k in range(4)], axis=1)


# ------------------------------------------------------------------ 3. the stage light
def stage_light():
    W, H = 80, 28
    a = np.zeros((H, W, 4), np.uint8)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
    levels = [0.0, 0.15, 0.30, 0.45]
    for y in range(H):
        for x in range(W):
            r = math.hypot((x + 0.5 - W / 2) / (W / 2), (y + 0.5 - H / 2) / (H / 2))
            if r >= 1.0:
                continue
            # flat plateaus with short dithered ramps between them: 3 at r < .40, 2 to .62, 1 to .84, out by 1.0
            knots = [(0.0, 3), (0.36, 3), (0.48, 2), (0.60, 2), (0.72, 1), (0.82, 1), (0.98, 0), (1.0, 0)]
            for (r0, l0), (r1, l1) in zip(knots, knots[1:]):
                if r0 <= r <= r1:
                    f = l0 + (l1 - l0) * (r - r0) / (r1 - r0)
                    break
            lo = int(math.floor(f))
            lvl = lo + (1 if (f - lo) > bayer[y % 4, x % 4] else 0)
            lvl = min(lvl, 3)
            if lvl:
                a[y, x] = (255, 255, 255, int(round(levels[lvl] * 255)))
    return a


# ------------------------------------------------------------------ 4. the curtain
VEL = [(22, 10, 30), (40, 18, 50), (62, 28, 76), (88, 42, 104), (120, 66, 138)]
VAL, VAL_HI, VAL_SH = (44, 20, 54), (66, 32, 78), (30, 12, 38)
GOLD, GOLD_HI, GOLD_SH = (196, 150, 62), (240, 206, 112), (124, 86, 34)


FOLDS = [[0, 1, 2, 3, 4, 3, 2, 1, 1], [0, 1, 3, 4, 2, 1, 1], [0, 1, 2, 3, 4, 4, 3, 2, 1, 1], [0, 2, 3, 4, 2, 1]]   # 32 px


def curtain():
    """32 x 42, tileable: four velvet folds of 9, 7, 10 and 6 px (flat bands, a trough, the ridge lit from the left,
    a sheen on the ridge only part of the way down, staggered per fold), the valance over them (rows 4-12: two
    swags per tile with a lit lower fold and their shadow on the velvet, a small gold tassel where they meet), the
    gold trim on top (row 0 ink, 1-3 the gold bar, 5 a row of studs) and a soft shadow on rows 40-41."""
    W, H = 32, 42
    a = np.zeros((H, W, 4), np.uint8)
    a[..., 3] = 255
    prof, fold_of = [], []
    for i, f in enumerate(FOLDS):
        prof += f; fold_of += [i] * len(f)
    assert len(prof) == W
    sheen = [(15, 30), (19, 36), (13, 26), (21, 33)]           # where each fold's ridge catches the light
    for y in range(H):
        for x in range(W):
            lv = prof[x]
            s0, s1 = sheen[fold_of[x]]
            if lv == 4 and not (s0 <= y <= s1):
                lv = 3
            a[y, x, :3] = VEL[lv]
    for x in range(W):                                        # the valance: two swags per tile
        u = (x % 16 + 0.5) / 16
        bot = 9 + int(round(3 * math.sin(math.pi * u)))       # dipping from row 9 to row 12
        a[4:bot + 1, x, :3] = VAL
        a[bot, x, :3] = VAL_HI                                # the swag's lit lower fold
        if bot - 2 >= 6:
            a[bot - 2, x, :3] = VAL_SH                        # a drape line following it
        a[bot + 1, x, :3] = VAL_SH                            # its shadow on the velvet
        if bot + 2 < H and 3 < x % 16 < 12:
            a[bot + 2, x, :3] = VEL[max(0, prof[x] - 1)]
    for xl in (31, 15):                                       # where two swags meet: a small gold tassel, 2 px wide
        xr = (xl + 1) % W
        for y in range(9, 13):
            a[y, xl, :3] = GOLD_HI if y < 11 else GOLD
            a[y, xr, :3] = GOLD if y < 11 else GOLD_SH
        a[13, xl, :3] = GOLD_SH; a[13, xr, :3] = GOLD_SH
    for x in range(W):                                        # the gold trim along the top 6 px
        a[0, x, :3] = INK
        a[1, x, :3] = GOLD_HI
        a[2, x, :3] = GOLD
        a[3, x, :3] = GOLD_SH
        a[4, x, :3] = VAL_SH
        a[5, x, :3] = GOLD_HI if x % 4 == 1 else VAL_SH        # a row of small gold studs under it
    a[40, :, :3] = (a[40, :, :3] * 0.62).astype(np.uint8)     # a soft shadow on the last two rows
    a[41, :, :3] = (a[41, :, :3] * 0.40).astype(np.uint8)
    return a


# ------------------------------------------------------------------ saving and the checks
def save(a, name):
    p = PROPS / name
    Image.fromarray(a, "RGBA").save(p, optimize=True)
    im = Image.open(p)
    print(f"themes/b_helpdesk/props/{name}  {im.width}x{im.height}")
    return p


FLOOR = (40, 32, 58)


def on(a, bg=FLOOR, scale=3):
    im = Image.fromarray(a, "RGBA")
    base = Image.new("RGBA", im.size, (*bg, 255))
    base.alpha_composite(im)
    return base.resize((im.width * scale, im.height * scale), Image.NEAREST)


def checks(out, react, mant, light, curt):
    out.mkdir(parents=True, exist_ok=True)
    aud = np.asarray(Image.open(PROPS / "audience.png").convert("RGBA"))
    # the sheet beside the old one, with a column of the old centre cells for the swap
    sheet = np.zeros((108, 96 + 8 + 224, 4), np.uint8)
    sheet[:, :96] = aud; sheet[:, 104:] = react
    on(sheet).save(out / "art5-check-audience.png")
    # the bottom strip: 13 seats along the wall, the states in turn (one row per moment)
    lip = np.asarray(Image.open(PROPS / "stage-lip.png").convert("RGBA"))
    states = [("idle", None), ("hand A", 0), ("hand B", 1), ("panic A", 2), ("panic B", 3), ("cheer A", 4),
              ("cheer B", 5), ("fled", 6), ("mixed", "mix")]
    W, rowh = 480, 36 + 14
    strip = np.zeros((rowh * len(states), W, 4), np.uint8)
    strip[..., :3] = FLOOR; strip[..., 3] = 255
    x0 = (W - 13 * 32) // 2
    for si, (_, col) in enumerate(states):
        y = si * rowh
        for t in range(W // 32 + 1):
            seg = lip[:, :min(32, W - t * 32)]
            sub = strip[y:y + 12, t * 32:t * 32 + seg.shape[1]]
            al = seg[..., 3:4] / 255.0
            sub[..., :3] = (seg[..., :3] * al + sub[..., :3] * (1 - al)).astype(np.uint8)
        for kk in range(13):
            row = (kk * 7 + 1) % 3
            if col is None:
                cell = aud[row * 36:(row + 1) * 36, 32:64]
            else:
                cc = col if col != "mix" else (1, 6, 0, 3, 6, 5, 2, 6, 4, 1, 6, 3, 0)[kk]
                cell = react[row * 36:(row + 1) * 36, cc * 32:(cc + 1) * 32]
            sub = strip[y + 13:y + 49, x0 + kk * 32:x0 + kk * 32 + 32]
            al = cell[..., 3:4] / 255.0
            sub[..., :3] = (cell[..., :3] * al + sub[..., :3] * (1 - al)).astype(np.uint8)
    on(strip).save(out / "art5-check-strip.png")
    # the mantle alone, and behind his unmasked frames with the light under him
    un = np.asarray(Image.open(THEME / "anim" / "boss-nyarl-unmasked.png").convert("RGBA"))
    pane = np.zeros((72 * 2 + 24 + 8, 104 * 4 + 12, 4), np.uint8)
    pane[..., :3] = FLOOR; pane[..., 3] = 255
    pim = Image.fromarray(pane, "RGBA")
    for k in range(4):
        fr = Image.fromarray(np.ascontiguousarray(mant[:, k * 104:(k + 1) * 104]), "RGBA")
        pim.alpha_composite(fr, (k * 107, 0))
        lt = light.copy().astype(np.float64)
        tint = (0.78, 0.62, 1.0)
        lt[..., :3] *= tint
        pim.alpha_composite(Image.fromarray(lt.astype(np.uint8), "RGBA"), (k * 107 + 12, 72 + 8 + 72 - 14 + 8 - 6))
        pim.alpha_composite(fr, (k * 107, 80))
        cell = un[0:80, (k % 6) * 56:(k % 6) * 56 + 56] if k < 2 else un[80:160, (k - 2) * 2 * 56:(k - 2) * 2 * 56 + 56]
        pim.alpha_composite(Image.fromarray(np.ascontiguousarray(cell), "RGBA"), (k * 107 + 52 - 28, 80 + 72 - 80))
    pim.resize((pim.width * 3, pim.height * 3), Image.NEAREST).save(out / "art5-check-mantle.png")
    # the light: raw on black and dark floor, tinted per phase
    tints = [(255, 255, 255), (150, 230, 160), (250, 210, 110), (240, 140, 110), (120, 220, 230), (180, 140, 255)]
    lp = np.zeros((28 * 2 + 4, (80 + 4) * len(tints), 4), np.uint8)
    lim = Image.fromarray(lp, "RGBA")
    for i, tc in enumerate(tints):
        for j, bg in enumerate(((0, 0, 0), FLOOR)):
            box = Image.new("RGBA", (80, 28), (*bg, 255))
            t = light.astype(np.float64)
            t[..., :3] = t[..., :3] * np.array(tc) / 255.0
            box.alpha_composite(Image.fromarray(t.astype(np.uint8), "RGBA"))
            lim.paste(box, (i * 84, j * 30))
    lim.resize((lim.width * 3, lim.height * 3), Image.NEAREST).save(out / "art5-check-light.png")
    # the curtain tiled five across (seams), then at 1x along a 480 px wall
    tiled = np.concatenate([curt] * 5, axis=1)
    on(tiled).save(out / "art5-check-curtain.png")
    # the hall at 2x: curtain along the back wall, the projector, his mantle and light, the lip, the audience
    hall = Image.new("RGBA", (480, 270), (*FLOOR, 255))
    wall = np.concatenate([curt] * 15, axis=1)
    hall.alpha_composite(Image.fromarray(np.ascontiguousarray(wall), "RGBA"), (0, 10))
    proj = Image.open(PROPS / "projector-4.png").convert("RGBA")
    hall.alpha_composite(proj, (240 - 48, 8))
    for xr in (110, 348):
        hall.alpha_composite(Image.open(PROPS / "av-rack.png").convert("RGBA"), (xr, 100))
    lt = light.astype(np.float64); lt[..., :3] *= np.array((180, 140, 255)) / 255.0
    hall.alpha_composite(Image.fromarray(lt.astype(np.uint8), "RGBA"), (240 - 40, 150 - 14))
    hall.alpha_composite(Image.fromarray(np.ascontiguousarray(mant[:, 0:104]), "RGBA"), (240 - 52, 150 - 72 + 4))
    hall.alpha_composite(Image.fromarray(np.ascontiguousarray(un[0:80, 0:56]), "RGBA"), (240 - 28, 150 - 80 + 4))
    for t in range(15):
        hall.alpha_composite(Image.fromarray(lip, "RGBA"), (t * 32, 208))
    for kk in range(13):
        row = (kk * 7 + 1) % 3
        cc = (1, 6, 0, 3, 6, 5, 2, 6, 4, 1, 6, 3, 0)[kk]
        cell = react[row * 36:(row + 1) * 36, cc * 32:(cc + 1) * 32]
        hall.alpha_composite(Image.fromarray(np.ascontiguousarray(cell), "RGBA"), (32 + kk * 32, 222))
    hall.resize((960, 540), Image.NEAREST).save(out / "art5-check-hall.png")


def main():
    react = audience_react()
    mant = mantle()
    light = stage_light()
    curt = curtain()
    save(react, "audience-react.png")
    save(mant, "nyarl-mantle.png")
    save(light, "stage-light.png")
    save(curt, "hall-curtain.png")
    if len(sys.argv) > 1:
        checks(Path(sys.argv[1]), react, mant, light, curt)


if __name__ == "__main__":
    main()
