"""v0.17 players: the four playable characters redrawn in style A, on the colleagues' part rig.

The v0.15q chibi figures (front view, a square 26 px head, flat fills) stood next to the 3/4-view
colleagues of art/v017/build.py like guests from another drawing. This script draws Mike,
Jonathan, Hank and Vera in the colleagues' proportion family (a 3/4 view facing right, a head of
about 23 x 20 px, about 46-48 rows tall, two-bone limbs, a 1 px ink outline on the outer
silhouette, inner seams as a dark local hue, a 3-step ramp lit from the top left) and writes

  themes/b_helpdesk/characters/<strip>.png        the walk, 6 frames of 40 x 61 (4 until anim pass round 5)
  themes/b_helpdesk/characters/<strip>-idle.png   8 frames: 0-3 the breath, 4-7 the same, eyes shut
  art/v017/players-anchors.json                   where head, eyes, mouth, hands, shirt and feet are
  docs/images/v0.17/players-before-after.png      the comparison sheet

The heads are colour maps (one letter a colour, `.` empty), the bodies come from the rig of
build.py (draw_leg, two_bone, thick, outline, sel_out, fit), which this script imports and does
not change. Deterministic: no random numbers. Run as
  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/players.py

Since anim pass round 5 the worn pieces carry the idle's two breath poses as frames 6-7 of their
own (art/v017/wear_remap.py, game/main.gd IDLE_WEAR), so the walk's hands are free to swing.

Our own art: concepts only (a friendly helpdesk worker with a lanyard); no shape, character or
colour scheme taken from anywhere. No text, letters or digits in the images.
"""
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402  (the v0.17 rig)

REPO = HERE.parents[1]
CHARS = REPO / "themes" / "b_helpdesk" / "characters"
ANIM = REPO / "themes" / "b_helpdesk" / "anim"
SHEET = REPO / "docs" / "images" / "v0.17" / "players-before-after.png"
ANCHORS = HERE / "players-anchors.json"

FW, FH, FEET = 40, 61, 57            # the cell; FEET is the outline's bottom row (soles on 56)
B.Cell.W, B.Cell.H, B.Cell.GROUND = FW, FH, FEET - 1
M = B.Cell.M
INK = B.INK
SHADOW = (21, 24, 34, 175)           # the soft floor shadow of the old strips
ORANGE = (255, 159, 28)              # the lanyard: the one gameplay colour on the figure
ORANGE_D = (206, 112, 18)
PAPER = (246, 242, 230)
PAPER_D = (190, 184, 164)

# ramps: dark, base, light
SKIN = ((204, 122, 92), (246, 178, 128), (255, 212, 170))
EYE = (30, 24, 40)
WHITE = (255, 255, 255)


def ramp_far(r):
    """The far limb's ramp: a step down, so the near side comes forward."""
    d, b, l = r
    mix = lambda p, q, t: tuple(int(round(p[i] + (q[i] - p[i]) * t)) for i in range(3))
    return (mix(d, INK, 0.25), mix(b, d, 0.6), mix(l, b, 0.7))


def rim(a, ramps):
    """Form light from the top left on a flat part: a base pixel with nothing (or ink) on its left
    or above goes light, one with nothing on its right or below goes dark."""
    out = a.copy()
    solid = (a[..., 3] > 0) & ~(a[..., :3] == INK).all(-1)
    e = ~solid
    left = np.zeros_like(e); left[:, 1:] = e[:, :-1]
    up = np.zeros_like(e); up[1:] = e[:-1]
    right = np.zeros_like(e); right[:, :-1] = e[:, 1:]
    down = np.zeros_like(e); down[:-1] = e[1:]
    for d, b, l in ramps:
        m = solid & (a[..., :3] == b).all(-1)
        out[m & (right | down)] = (*d, 255)
        out[m & (left | up) & ~(right & down)] = (*l, 255)
    return out


# ------------------------------------------------------------------ the heads (colour maps)
# 3/4 view facing right: the hair's mass at the back (left), the near ear under it, the face on the
# right two thirds, the near eye three wide and the far eye two, the nose a pixel past the cheek.
# S skin, s its shade, T its light, c a blush, D the brow, k eye, w eye white, m mouth.
# H hair, h its shade, L its light. The other letters are per head (see PAL).

MIKE = """
......H....H....H.....
.....LHH..LHH..LHH.H..
....LLHHHLLHHHLLHHHHH.
...LLHHHjjHHHHHHHHHHH.
..LHHHHjgHHHHHHHHHHHHh
..LHHHjgHHHHHHHHHHHHHh
.LHHHHjgHHHhHHHhHHHhHh
.HHHHHjgHhHsShHSsHSshh
.HHHHHjghsSSTTSSSSSSs.
.HHHHjjjgSSDDDDSSSDDS.
.hHHgjjjgSSSwkkSSSwkS.
.hHHgjjGgSSSwkkSSSwkST
.hhHgjGGgSSSwkkSSSwkSs
..hhgGGGgScSSSSSSSmSs.
..hhhgggSSSSSSmmmmSSs.
...hhsSggSSSSSSSSSSs..
.....ssSSgjJSSSSSss...
.......sssssssssss....
"""

JONATHAN = """
..............HHHH....
..........HHLHLLHHH...
.......HHLLHLLHHHLHHH.
.....HHLLHHLHHHHHHLHHH
....HHLHHHHHHHHHHHHHHH
...HHLHHHHHHHHHHHHHhhh
..hHHHHHHHHHHhHHhsHhs.
..hhHHHHHhHhsSsSSsSSS.
.hhhhHHhhhsSDDDSSSDDS.
.hhhhhhhhSSSwkkSSSwkS.
.hhhhhhhSSSSwkkSSSwkST
..hhhSshSSSSwkkSSSwkSs
..hhhSsSScSSSSSSSSSSs.
...hhsSSSSSSSSSSSSmSs.
....hsSSSSSSSSmmmmSSs.
.....sSSSSSSSSSSSSSs..
......ssSSSSSSSSSss...
........sssssssss.....
"""

HANK = """
.......HHHHHHHHHH......
.....HHLLLLHHHHHHHH....
...HHLLLHHHHLLHHHHHH...
..HHLLHHHhHHHHHHLHHHH..
..HLHHHhHHHHHhHHHHHHh..
.HHHHhHHHHhhhhhhhhhhh..
.HHHHHHhhsSSTTTSSSSsh..
.hHHHHhsSSSSSSSSSSSSS..
.hHHHhSSSFFFFFFSFFFFF..
.hHHhFFFFFiiwkFFFiwkF..
.hHhSsSSSFiiwkFSFiwkFT.
.hBhSsSSSFFFFFFSFFFFFSs
.hBBBSSScSSSSSSSSSSSBs.
..bBBBeBSSSBBBBBBBBBB..
..bBBBBBBeBBBmmmBBeBb..
...bBBeBBBBBBBBBBBBb...
....bBBBBBBeBBBBBBb....
.....bbBBBBBBBBBbb.....
.......bbbbbbbbb.......
"""

VERA = """
.......RRRRRRRRR.......
.....RRLLLRRRRRRRR.....
....RLLvvvvvvRvvvvvR...
...RLLvxxXxxvRvxxXvRR..
..RRLRvxXxxxvvvxXxvRRr.
..RLRRRvvvvvRRRvvvRRRr.
.RRLRRRRRRRRLLRRRRRRRr.
.RRLRRRRRRRLLRRRrsSrRr.
.RRLRRRRRRLLRrsSSSSSsr.
.rRRLRRRrsSSDDDDSSSDDS.
.rRRLRRrSSSSkwkkSSSwkS.
.rRRLRrSsSSSSwkkSSSwkST
.rRrRLrSsSSSSwkkSSSwkSs
.rRrRLrsSScSSSSSSSSSSs.
.rRRrRLrsSSSSSSSSSSmSs.
..rRRRRr.sSSSSSmmmmSs..
...rrRr...ssSSSSSSss...
............ssssss.....
"""

HEADS = dict(
    mike=dict(map=MIKE, neck=(11, 17), near=(12, 10, 3, 3), far=(18, 10, 2, 3), mouth=(16, 14),
              pal=dict(H=(240, 120, 28), h=(188, 74, 20), L=(255, 172, 72), D=(150, 62, 22),
                       g=(50, 56, 78), j=(104, 116, 146), G=(74, 84, 110), J=(206, 214, 232))),
    jonathan=dict(map=JONATHAN, neck=(11, 17), near=(12, 9, 3, 3), far=(18, 9, 2, 3), mouth=(16, 14),
                  pal=dict(H=(54, 58, 88), h=(36, 36, 60), L=(104, 116, 158), D=(36, 36, 60))),
    hank=dict(map=HANK, neck=(11, 18), near=(12, 9, 2, 2), far=(18, 9, 2, 2), mouth=(14, 14),
              pal=dict(H=(122, 78, 44), h=(82, 50, 30), L=(166, 114, 68), D=(82, 50, 30),
                       B=(122, 78, 44), b=(82, 50, 30), e=(160, 108, 64),
                       F=(44, 44, 64), i=(206, 232, 244))),
    vera=dict(map=VERA, neck=(12, 17), near=(13, 10, 3, 3), far=(19, 10, 2, 3), mouth=(17, 15),
              pal=dict(R=(134, 52, 96), r=(92, 32, 68), L=(182, 88, 136), D=(92, 32, 68),
                       v=(150, 158, 176), x=(196, 228, 242), X=(244, 252, 255))),
)
FACE = dict(S=SKIN[1], s=SKIN[0], T=SKIN[2], c=(240, 138, 112), k=EYE, w=WHITE, m=(152, 62, 66))


def head_image(name, shut=False):
    """The head as an outlined RGBA image with a 1 px margin, and its landmarks in that image."""
    sp = HEADS[name]
    rows = [r for r in sp["map"].strip("\n").split("\n")]
    w = max(len(r) for r in rows)
    pal = dict(FACE); pal.update(sp["pal"])
    a = np.zeros((len(rows) + 2, w + 2, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".":
                a[y + 1, x + 1] = (*pal[ch], 255)
    if shut:                                # the blink: the lid down, a lash line on the lower row
        for (x, y, ew, eh) in (sp["near"], sp["far"]):
            lid = pal["i"] if name == "hank" else pal["S"]
            for yy in range(y, y + eh):
                for xx in range(x, x + ew):
                    a[yy + 1, xx + 1] = (*(EYE if yy == y + eh - 1 - (eh > 2) else lid), 255)
    a = B.outline(a)
    c = lambda b: (b[0] + (b[2] - 1) / 2 + 1, b[1] + (b[3] - 1) / 2 + 1)
    marks = dict(neck=(sp["neck"][0] + 1, sp["neck"][1] + 1), eye_near=c(sp["near"]), eye_far=c(sp["far"]),
                 mouth=(sp["mouth"][0] + 1, sp["mouth"][1] + 1))
    return a, marks


# ------------------------------------------------------------------ the bodies
class P(B.Char):
    pass


def torso_base(c, t, cx, y0, y1, puff=0):
    """The shirt: shoulders to hem, a light edge on the left, two columns of shade on the right."""
    d, b, l = c.top_r
    for y in range(y0, y1 + 1):
        f = (y - y0) / max(y1 - y0, 1)
        half = c.ws + (c.wh - c.ws) * f + (c.belly + puff) * np.sin(np.pi * min(f * 1.2, 1.0)) * 0.5
        x0, x1 = int(round(cx - half)), int(round(cx + half)) - 1
        if y == y0:
            x0 += 1; x1 -= 1
        B.rect(t, x0, y, x1, y, b)
        B.rect(t, x0, y, x0, y, l)
        if y <= y0 + 1:
            B.rect(t, x0, y, x0 + 3, y, l)
        B.rect(t, x1 - 1 - (c.ws > 8), y, x1, y, d)
        if y == y0 + 2:                                  # the chin's cast shadow
            B.rect(t, cx - 1, y, cx + 4, y, d)
        if y == y1:
            B.rect(t, x0 + 1, y, x1, y, d)


def lanyard(t, cx, y0, long=0, card=PAPER, card_d=PAPER_D):
    """The orange lanyard and the paper badge on the chest (cx is the chest's centre line)."""
    for i in range(3 + long):
        B.px(t, cx - 3 + i, y0 + i, ORANGE, True)
        B.px(t, cx + 3 - i, y0 + i, ORANGE if i else ORANGE_D, True)
    by = y0 + 3 + long
    B.px(t, cx, by, ORANGE, True)
    B.rect(t, cx - 1, by + 1, cx + 1, by + 3, card)
    B.px(t, cx + 1, by + 3, card_d); B.px(t, cx, by + 3, card_d); B.px(t, cx + 1, by + 2, card_d)
    B.px(t, cx, by + 1, ORANGE_D)


def mike_detail(c, t, cx, y0, y1, p):
    d, b, l = c.top_r
    m = cx + 1
    for i in range(2):                                   # the polo's collar, open
        B.rect(t, m - 4 + i, y0 + i, m - 2 + i, y0 + i, l)
        B.rect(t, m + 2 - i, y0 + i, m + 4 - i, y0 + i, l)
    B.px(t, m - 1, y0, SKIN[0]); B.px(t, m, y0, SKIN[0]); B.px(t, m + 1, y0, SKIN[0])
    B.px(t, m, y0 + 1, SKIN[0])
    for y in range(y0 + 2, y0 + 5):                      # the placket
        B.px(t, m, y, d, True)
    lanyard(t, m, y0)
    for i in range(3):                                   # folds: from the near armpit, at the waist
        B.px(t, cx - 5 + i, y0 + 7 + i, d, True)
        B.px(t, cx + 1 + i, y1 - 4 + i, d, True)
    B.px(t, cx - 3, y1 - 2, l, True); B.px(t, cx - 2, y1 - 1, l, True)


def jonathan_detail(c, t, cx, y0, y1, p):
    d, b, l = c.top_r
    m = cx + 1
    for i in range(2):                                   # a shirt collar
        B.rect(t, m - 3 + i, y0 + i, m - 2 + i, y0 + i, WHITE)
        B.rect(t, m + 2 - i, y0 + i, m + 3 - i, y0 + i, WHITE)
    B.px(t, m - 1, y0, SKIN[0]); B.px(t, m, y0, SKIN[0]); B.px(t, m + 1, y0, SKIN[0])
    for y in range(y0 + 2, y1):                          # the button line
        B.px(t, m, y, d if (y - y0) % 3 else (120, 126, 146), True)
    lanyard(t, m, y0)
    for i in range(3):                                   # creases pulling to the button line
        B.px(t, cx - 4 + i, y0 + 9 + i, d, True)
        B.px(t, cx + 4 - i, y1 - 4 + i, d, True)


def neckphones(cx, y0):
    """Jonathan's headphones round the neck: a cup on each collarbone, the band behind the neck."""
    a = B.blank()
    m = cx + 1
    hp_d, hp, hp_l = (44, 48, 68), (84, 94, 124), (172, 182, 210)
    for sx in (-7, 4):
        x = m + sx
        B.rect(a, x, y0 + 1, x + 2, y0 + 4, hp)
        B.rect(a, x, y0 + 1, x, y0 + 3, hp_l); B.px(a, x + 1, y0 + 1, hp_l)
        B.rect(a, x + 2, y0 + 2, x + 2, y0 + 4, hp_d); B.px(a, x + 1, y0 + 4, hp_d)
    return B.outline(a)


def hank_detail(c, t, cx, y0, y1, p):
    d, b, l = c.top_r
    m = cx + 1
    for x in range(m - 5, m + 6):                        # the hood's rim round the neck
        B.px(t, x, y0, d if abs(x - m) > 1 else SKIN[0], True)
        if abs(x - m) > 2:
            B.px(t, x, y0 + 1, d, True)
    lanyard(t, m, y0, long=1)
    for i in range(2, 6):                                # two drawstrings
        B.px(t, m - 3, y0 + i, (232, 236, 224), True)
        B.px(t, m + 4, y0 + i - (1 if i > 4 else 0), (232, 236, 224), True)
    py = y0 + 10                                         # the pouch
    for x in range(m - 5, m + 6):
        B.px(t, x, py, d, True)
    B.px(t, m - 6, py + 1, d, True); B.px(t, m + 6, py + 1, d, True)
    B.px(t, m - 7, py + 2, d, True); B.px(t, m + 7, py + 2, d, True)
    for x in range(cx - 20, cx + 20):                    # the waistband
        B.px(t, x, y1 - 1, d, True)
    for i in range(3):                                   # the sleeve seam's fold, a light roll on the belly
        B.px(t, cx - 7 + i, y0 + 5 + i, d, True)
        B.px(t, cx - 4 + i, y1 - 3, l, True)


def vera_detail(c, t, cx, y0, y1, p):
    d, b, l = c.top_r
    m = cx + 1
    white, white_d = (250, 250, 246), (204, 208, 216)
    for y in range(y0, y1 + 1):                          # the white top between the cardigan's fronts
        hw = 3 if y - y0 < 3 else 2
        for x in range(m - hw, m + hw + 1):
            B.px(t, x, y, white, True)
        B.px(t, m + hw, y, white_d, True)
        B.px(t, m - hw - 1, y, l, True)                  # the near front's lit edge
        B.px(t, m + hw + 1, y, d, True)
    B.px(t, m - 1, y0, SKIN[0]); B.px(t, m, y0, SKIN[0]); B.px(t, m + 1, y0, SKIN[0]); B.px(t, m, y0 + 1, SKIN[0])
    lanyard(t, m, y0, card=(206, 220, 240), card_d=(150, 170, 206))    # a blue card: paper would vanish on the white top
    for y in (y0 + 8, y0 + 11):                          # buttons on the near front
        B.px(t, m - 4, y, l, True)
    for i in range(2):                                   # the cardigan hangs: a fold on each front
        B.px(t, m - 5 - i, y0 + 5 + i, d, True)
        B.px(t, m + 4, y1 - 3 + i, c.top_r[1], True)
    for x in range(cx - 20, cx + 20):
        B.px(t, x, y1, d, True)


def draw_arm(c, S, H, bend, far, cup=False):
    a = B.blank()
    el = B.two_bone(S, H, c.arm / 2, B.BENDS[bend])
    sl = c.sleeve_far[1] if far else c.sleeve_r[1]
    sk = c.skin_far if far else SKIN
    w = c.arm_w
    if c.short:                                          # a short sleeve: the forearm bare
        B.thick(a, el, H, w - 1 if w > 3 else w, sk[1])
        B.thick(a, S, el, w, sl)
    else:
        B.thick(a, S, el, w, sl)
        B.thick(a, el, H, w, sl)
    hx, hy = int(round(H[0])), int(round(H[1]))
    r = 1 if w <= 3 else 2
    if not c.short:                                      # the cuff: a dark band above the hand
        dx, dy = el[0] - H[0], el[1] - H[1]
        n = max((dx * dx + dy * dy) ** 0.5, 0.01)
        wx, wy = int(round(H[0] + dx / n * 2)), int(round(H[1] + dy / n * 2))
        B.rect(a, wx - (w - 1) // 2, wy - (w - 1) // 2, wx + w // 2, wy + w // 2, (c.sleeve_far if far else c.sleeve_r)[0])
    B.rect(a, hx - 1, hy - 1, hx + r, hy + r, sk[1])
    a = rim(a, [c.sleeve_far if far else c.sleeve_r, sk])
    return B.outline(a)


def draw_leg(c, hip, foot_x, lift, shoe, far, cx, toes=0):
    a = B.draw_leg(c, hip, foot_x, lift, shoe, far, cx, toes)
    ramps = [c.pants_far, c.shoe_far] if far else [c.pants_r, c.shoe_r]
    return rim(a, ramps)


def cup_layer(hx, hy):
    """Jonathan's coffee: a white paper cup with a lid and a brown sleeve, in the forward hand."""
    a = B.blank()
    x, y = hx - 1, hy - 5
    B.rect(a, x, y, x + 4, y, (255, 255, 255))                    # the lid
    B.rect(a, x, y + 1, x + 4, y + 5, (244, 244, 246))
    B.rect(a, x + 3, y + 1, x + 4, y + 5, (200, 204, 216))
    B.rect(a, x, y + 2, x + 4, y + 3, (170, 104, 62))             # the sleeve
    B.rect(a, x + 3, y + 2, x + 4, y + 3, (128, 74, 46))
    a[M + y + 5, M + x] = 0; a[M + y + 5, M + x + 4] = 0           # the cup tapers
    return B.outline(a)


def render(c, shut=False, **p):
    """One frame. Returns the cell (without the floor shadow) and the frame's anchors."""
    g = lambda k, d: p.get(k, d)
    cx = FW // 2 + g("hipx", 0)
    up = g("up", 0)                      # the whole body a row up (the passing step)
    breath = g("breath", 0)              # only chest and head a row up (the in-breath)
    toes, chest = g("toes", 0), g("chest", c.chest)   # chest: the torso block a pixel forward of the hips
    hip_y = c.hip - up - toes
    y0 = c.neck - up - breath - toes
    y1 = hip_y + c.skirt
    ref = FW // 2 + c.chest              # head and hands hang from here, whatever the hips do
    tx = cx + chest
    layers = []

    legs = g("legs", {})
    la = tuple(legs.get("a", (-3, 0))) + ("flat",)
    lb = tuple(legs.get("b", (3, 0))) + ("flat",)
    hw = max(2, c.leg_w // 2)
    leg_b = draw_leg(c, (cx + hw, hip_y), lb[0], lb[1], lb[2], True, cx, toes)
    leg_a = draw_leg(c, (cx - hw, hip_y), la[0], la[1], la[2], False, cx, toes)
    order = g("leg_order", "ab")         # which leg is in front
    layers.append((20 if order == "ab" else 31, leg_b))
    layers.append((30, leg_a))

    t = B.blank()
    # The torso is two upright blocks, each drawn whole: the waist on the hips and the chest on
    # top of it. For the eager two (Mike, Jonathan) the chest block stands one pixel forward of
    # the waist, a fixed part of how they are built, the same in every frame. No row slides with
    # a pose: there is no lean in the players' poses at all (build.py's shear is gone).
    torso_base(c, t, cx, y0, y1, g("puff", 0))
    c.detail(c, t, cx, y0, y1, p)
    if tx != cx:
        up_ = B.blank()
        torso_base(c, up_, tx, y0, y1, g("puff", 0))
        c.detail(c, up_, tx, y0, y1, p)
        split = M + (y0 + hip_y + 1) // 2                  # the chest block ends above the middle row
        t[:split] = up_[:split]
    torso = B.outline(t)
    layers.append((40, torso))
    if c.name == "jonathan":
        layers.append((72, neckphones(tx, y0)))

    arms = g("arms", {})
    hands = {}
    for key, sx in (("b", c.ws - 2), ("a", -c.ws + 1)):
        spec = dict(c.arms[key]); spec.update(arms.get(key, {}))
        S = (tx + sx, y0 + 2)
        H = (ref + spec["h"][0], c.neck - up - breath + spec["h"][1])
        hands[key] = (int(round(H[0])), int(round(H[1])))
        z = spec.get("z", 70 if key == "a" else 69)
        layers.append((z, draw_arm(c, S, H, spec.get("el", "down"), key == "b")))
        if key == "b" and c.name == "jonathan":
            layers.append((z + 0.5, cup_layer(*hands[key])))
            fing = B.blank()               # the fingers round the cup
            B.rect(fing, hands[key][0], hands[key][1] - 1, hands[key][0] + 1, hands[key][1] + 1, c.skin_far[1])
            B.px(fing, hands[key][0] + 1, hands[key][1] + 1, c.skin_far[0])
            layers.append((z + 0.7, fing))

    himg, marks = head_image(c.name, shut)
    hx_, hy_ = g("head", (0, 0))
    nx, ny = marks["neck"]
    ox = ref + c.head_x + hx_ - nx
    oy = c.neck - up - breath + 1 + hy_ - ny
    H_ = B.blank()
    B.over(H_, himg, M + ox, M + oy)
    layers.append((60, H_))

    out = B.blank()
    from_head = np.zeros(out.shape[:2], bool)
    top_of = np.zeros(out.shape[:2], int)
    for z, lyr in sorted(layers, key=lambda q: q[0]):
        B.over(out, lyr)
        m = lyr[..., 3] > 0
        from_head[m] = (lyr is H_)
        top_of[m] = 1 if lyr is torso else (2 if lyr is leg_a else (3 if lyr is leg_b else 0))
    B.sel_out(out, from_head)
    cell = B.fit(out, f"{c.name} {g('_tag', '?')}")

    # ---- the anchors, in cell coordinates
    crop = lambda m: m[M:M + FH, M:M + FW]
    hm = crop(H_[..., 3] > 0)
    ys, xs = np.nonzero(hm)
    A = dict(
        head=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
        eyes=[[marks["eye_near"][0] + ox, marks["eye_near"][1] + oy], [marks["eye_far"][0] + ox, marks["eye_far"][1] + oy]],
        mouth=[marks["mouth"][0] + ox, marks["mouth"][1] + oy],
        hand_r=list(hands["a"]),         # the character's right hand: the near one, on the image's left
        hand_l=list(hands["b"]),         # the character's left hand: the far one, forward (image right)
    )
    fill = (torso[..., 3] > 0) & ~(torso[..., :3] == INK).all(-1)
    tm = crop((top_of == 1) & fill)
    ys, xs = np.nonzero(crop(fill))
    A["torso"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    ys, xs = np.nonzero(tm)
    A["torso_visible"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    feet = {}
    for key, lyr, r in (("near", leg_a, c.shoe_r), ("far", leg_b, c.shoe_far)):
        cols = [r[0], r[1], r[2], c.sole, c.shoe_hi, c.shoe_sh, c.shoe]
        sm = np.zeros(lyr.shape[:2], bool)
        for col in cols:
            sm |= (lyr[..., :3] == col).all(-1) & (lyr[..., 3] > 0)
        ys, xs = np.nonzero(crop(sm))
        bot = int(ys.max())
        feet[key] = dict(heel=[int(xs.min()), bot], toe=[int(xs.max()), int(ys[xs == xs.max()].max())],
                         box=[int(xs.min()), int(ys.min()), int(xs.max()), bot])
    A["feet"] = feet
    return cell, A


def with_shadow(cell):
    f = np.zeros((FH, FW, 4), np.uint8)
    for y, half in ((FEET, 12), (FEET + 1, 11), (FEET + 2, 8)):
        f[y, FW // 2 - half:FW // 2 + half] = SHADOW
    m = cell[..., 3] > 0
    f[m] = cell[m]
    return f


# ------------------------------------------------------------------ the four
w = dict


def ramps(c):
    c.pants_far, c.shoe_far, c.sleeve_far = ramp_far(c.pants_r), ramp_far(c.shoe_r), ramp_far(c.sleeve_r)
    c.skin_far = (SKIN[0], (232, 160, 116), SKIN[1])
    c.pants, c.pants_sh = c.pants_r[1], c.pants_far[1]
    c.shoe, c.shoe_sh, c.shoe_hi = c.shoe_r[1], c.shoe_far[1], c.shoe_r[2]
    return c


MIKE_C = ramps(P(name="mike", strip="speler", id="eerstelijns", neck=28, hip=43, skirt=0, ws=7, wh=6, chest=1, head_x=1,
                 leg=9, leg_w=4, arm=9, arm_w=3, short=True, cuff=False,
                 top_r=((18, 98, 120), (32, 150, 168), (104, 206, 212)), sleeve_r=((18, 98, 120), (32, 150, 168), (104, 206, 212)),
                 pants_r=((44, 50, 78), (70, 80, 118), (108, 120, 160)),
                 shoe_r=((44, 40, 52), (74, 68, 84), (120, 114, 132)), sole=(226, 228, 236), shoe_h=3, shoe_len=6,
                 detail=mike_detail, arms=w(a=w(h=(-7, 11)), b=w(h=(8, 11)))))
JON_C = ramps(P(name="jonathan", strip="speler-snel", id="hotdesker", neck=27, hip=42, skirt=0, ws=6, wh=5, chest=1, head_x=1,
                leg=10, leg_w=3, arm=9, arm_w=3, short=False, cuff=True,
                top_r=((150, 158, 182), (212, 218, 232), (246, 248, 255)), sleeve_r=((150, 158, 182), (212, 218, 232), (246, 248, 255)),
                pants_r=((46, 50, 74), (72, 80, 112), (106, 116, 150)),
                shoe_r=((104, 56, 32), (156, 92, 52), (208, 140, 88)), sole=(66, 38, 28), shoe_h=3, shoe_len=6,
                detail=jonathan_detail, arms=w(a=w(h=(-6, 11)), b=w(h=(9, 7), el="down", z=71))))
HANK_C = ramps(P(name="hank", strip="speler-zwaar", id="sysadmin", neck=28, hip=44, skirt=0, ws=9, wh=9, belly=2, chest=0, head_x=1,
                 leg=7, leg_w=5, arm=10, arm_w=4, short=False, cuff=True,
                 top_r=((34, 104, 60), (56, 152, 84), (118, 204, 124)), sleeve_r=((34, 104, 60), (56, 152, 84), (118, 204, 124)),
                 pants_r=((150, 124, 84), (202, 176, 124), (234, 214, 168)),
                 shoe_r=((62, 68, 44), (98, 106, 70), (146, 154, 108)), sole=(44, 44, 34), shoe_h=4, shoe_len=8,
                 detail=hank_detail, arms=w(a=w(h=(-10, 12)), b=w(h=(10, 12)))))
VERA_C = ramps(P(name="vera", strip="speler-vera", id="vera", neck=28, hip=42, skirt=1, ws=6, wh=6, chest=0, head_x=1,
                 leg=8, leg_w=4, arm=9, arm_w=3, short=False, cuff=True,
                 top_r=((172, 112, 30), (228, 168, 48), (255, 214, 104)), sleeve_r=((172, 112, 30), (228, 168, 48), (255, 214, 104)),
                 pants_r=((48, 66, 112), (76, 100, 156), (118, 144, 196)),
                 shoe_r=((92, 36, 50), (138, 58, 70), (190, 100, 108)), sole=(52, 26, 36), shoe_h=5, shoe_len=6,
                 detail=vera_detail, arms=w(a=w(h=(-7, 11)), b=w(h=(8, 11)))))
ALL = [MIKE_C, JON_C, HANK_C, VERA_C]


# Anim pass round 5: the walk is six frames (contact, down, passing, twice), like the colleagues'.
# The standing foot goes back STEP[name] px every frame (the game's stride per character, theme.json
# characters `stride`), the free foot comes through low, lifted most at the passing; the body is a
# row down on the down frame (the weight lands, a pixel wider) and a row up on the passing, so the
# head travels 2 px. The arms swing as a pendulum, widest at the contacts, past the body at the
# passings, the near one in front of the torso while it is forward and the far one behind it while
# it is back. The worn pieces have the six walk frames and two idle frames of their own (6-7, the
# breath's two poses), so the walk no longer has to keep the idle's hands in a frame.
STEP = dict(mike=4, jonathan=5, hank=3, vera=3)
PHASE = [1, 0.5, -0.5, -1, -0.5, 0.5]          # the near arm's swing: 1 = back, -1 = forward


def swing_arms(k, near, far, y_ext, y_mid, far_fixed=None):
    """The arms of walk frame k. near / far: (back x, forward x) of the hand; y_ext the hand's row at
    the ends of the swing, y_mid at the bottom of the arc."""
    # (the near arm hangs from the back of the torso in this rig: forward it stays at the hip, it
    # never lies across the chest as a bar; the far arm carries the swing in front)
    p = PHASE[k]
    y = int(round(y_mid - (y_mid - y_ext) * abs(p)))
    nb, nf = near
    nx = int(round((nb + nf) / 2 - (nf - nb) / 2 * p))
    a = w(h=(nx, y), el="back") if nx <= 0 else w(h=(nx, y), el="down", z=72)
    if far_fixed is not None:
        return w(a=a, b=far_fixed)
    fb, ff = far
    fx = int(round((fb + ff) / 2 + (ff - fb) / 2 * p))
    b = w(h=(fx, y), el="fwd") if fx >= 0 else w(h=(fx, y + 1), el="back", z=10)
    return w(a=a, b=b)


def frames_of(c):
    """The walk (6: contact, down, passing, contact, down, passing) and the breath (4) of a
    character, as pose dicts."""
    n = c.name

    def gait(s, lift, arms):
        d = STEP[n]
        back = s - 3 * d
        stand = [(s, 0, "up"), (s - d, 0), (s - 2 * d, 0)]
        free = [(back, 0, "down"), (back + d, max(1, lift // 2), "down"), (back + 2 * d, lift)]
        out = []
        for i in range(6):
            k = i % 3
            legs = w(a=stand[k], b=free[k]) if i < 3 else w(a=free[k], b=stand[k])
            f = w(legs=legs, arms=arms(i))
            if k == 1:
                f["up"], f["puff"] = -1, 1
            elif k == 2:
                f["up"] = 1
            out.append(f)
        return out

    if n == "mike":          # eager: a springy step leaning in, fists up a little; idle bouncing
        A0 = w(a=w(h=(-9, 9), el="back"), b=w(h=(9, 8), el="fwd"))
        A1 = w(a=w(h=(-7, 10), el="back"), b=w(h=(8, 10), el="fwd"))
        walk = gait(6, 3, lambda i: swing_arms(i, (-9, 3), (-9, 9), 9, 11))
        idle = [w(legs=w(a=(-3, 0), b=(3, 0)), arms=A0),
                w(up=1, legs=w(a=(-3, 0), b=(3, 0)), arms=A1)]
    elif n == "jonathan":    # quick and light: a long stride, the coffee held level
        cup = w(h=(9, 7), el="down", z=71)
        A0 = w(a=w(h=(-8, 9), el="back"), b=cup)
        A1 = w(a=w(h=(-6, 10), el="back"), b=cup)
        walk = gait(7, 4, lambda i: swing_arms(i, (-8, 3), None, 9, 11, far_fixed=cup))
        idle = [w(hipx=-1, legs=w(a=(-3, 0), b=(4, 0, "down")), arms=A0, leg_order="ba"),
                w(hipx=-1, breath=1, legs=w(a=(-3, 0), b=(4, 0, "down")), arms=A1, leg_order="ba")]
    elif n == "hank":        # heavy and planted: a short wide step, the arms hanging out
        A0 = w(a=w(h=(-11, 11), el="back"), b=w(h=(11, 11), el="fwd"))
        A1 = w(a=w(h=(-10, 12), el="back"), b=w(h=(10, 12), el="fwd"))
        # (round 5, agy: his near fist across the belly read as a green bar: it stops short, lower)
        walk = gait(4, 2, lambda i: swing_arms(i, (-11, 1), (-10, 11), 11, 13))
        idle = [w(legs=w(a=(-5, 0), b=(4, 0)), arms=A0),
                w(breath=1, puff=2, legs=w(a=(-5, 0), b=(4, 0)), arms=A1)]
    else:                    # Vera, confident: upright, a measured stride, weight on one hip in idle
        A0 = w(a=w(h=(-8, 10), el="back"), b=w(h=(8, 9), el="fwd"))
        A1 = w(a=w(h=(-7, 10), el="back"), b=w(h=(7, 10), el="fwd"))
        walk = gait(5, 3, lambda i: swing_arms(i, (-8, 3), (-9, 8), 9, 11))
        idle = [w(hipx=-1, legs=w(a=(-2, 0), b=(4, 0)), arms=A0),
                w(hipx=-1, breath=1, legs=w(a=(-2, 0), b=(4, 0)), arms=A1)]
    return walk, [idle[0], idle[1], idle[1], idle[0]]


def build_char(c):
    walk_p, idle_p = frames_of(c)
    walk, wa = zip(*[render(c, _tag=f"walk{i}", **p) for i, p in enumerate(walk_p)])
    idle, ia = zip(*[render(c, shut=(i >= 4), _tag=f"idle{i}", **idle_p[i % 4]) for i in range(8)])
    # (round 5: the worn pieces have idle frames of their own, 6-7 = breath poses 0 and 1, so the
    # idle need not share hands and head with a walk frame; the breath's own frames do agree)
    for i, j in ((3, 0), (2, 1)):
        for k in ("head", "hand_r", "hand_l", "eyes", "mouth"):
            assert ia[i][k] == ia[j][k], (c.name, i, k)
    return list(walk), list(idle), list(wa), list(ia)


def strip(frames):
    return np.concatenate([with_shadow(f) for f in frames], axis=1)


def head_git(path):
    raw = subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{path}"], capture_output=True, check=True).stdout
    return np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))


def on_floor(sprites, scale, pad=4, gap=2):
    wd = sum(s.shape[1] for s in sprites) + gap * (len(sprites) - 1) + 2 * pad
    ht = max(s.shape[0] for s in sprites) + 2 * pad
    im = Image.new("RGBA", (wd, ht), (*B.FLOOR, 255))
    x = pad
    for s in sprites:
        si = Image.fromarray(s)
        im.alpha_composite(si, (x, ht - pad - s.shape[0]))
        x += s.shape[1] + gap
    return im.resize((wd * scale, ht * scale), Image.NEAREST)


def comparison(built):
    """Before (git HEAD) and after, at 1x and 5x on the dark floor, next to colleagues' idle frames;
    below it every new frame at 3x. Rows are marked by a coloured bar, not by text."""
    col = []
    for base in ("de-klant", "de-stagiair", "de-projectmanager", "de-recruiter"):
        a = np.array(Image.open(ANIM / f"{base}.png").convert("RGBA"))
        col.append(a[0:64, 0:44])
    before = [head_git(f"themes/b_helpdesk/characters/{c.strip}.png")[:, :FW] for c in ALL]
    after = [with_shadow(built[c.name][1][0]) for c in ALL]
    rows = []
    for scale in (1, 5):
        rows.append(((255, 120, 90), on_floor(before + col, scale)))
        rows.append(((120, 230, 140), on_floor(after + col, scale)))
    for c in ALL:
        wk, idl = built[c.name][0], built[c.name][1]
        rows.append(((120, 200, 255), on_floor([with_shadow(f) for f in wk] + [with_shadow(f) for f in idl], 3, gap=0)))
    W = max(r.width for _, r in rows) + 14
    Hh = sum(r.height for _, r in rows) + 6 * (len(rows) + 1)
    sheet = Image.new("RGBA", (W, Hh), (*B.FLOOR, 255))
    y = 6
    for bar, r in rows:
        sheet.paste(Image.new("RGBA", (6, r.height), (*bar, 255)), (2, y))
        sheet.paste(r, (12, y))
        y += r.height + 6
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(SHEET)


def main():
    built, anchors = {}, {}
    for c in ALL:
        walk, idle, wa, ia = build_char(c)
        built[c.name] = (walk, idle)
        Image.fromarray(strip(walk)).save(CHARS / f"{c.strip}.png")
        Image.fromarray(strip(idle)).save(CHARS / f"{c.strip}-idle.png")
        fill = lambda r: ["#%02x%02x%02x" % t for t in r]
        anchors[c.id] = dict(strip=c.strip, name=c.name, shirt=dict(dark=fill(c.top_r)[0], base=fill(c.top_r)[1], light=fill(c.top_r)[2]),
                             walk=wa, idle=ia)
    doc = dict(
        _about="Anchors of the v0.17 player strips (art/v017/players.py). Cell 40x61, frames face right; x, y in pixels "
               "inside a frame, origin top left. head and torso boxes are [x0, y0, x1, y1] inclusive (head: with its ink "
               "outline and everything on it; torso: the shirt's fill without ink, before arms cover it; torso_visible: "
               "what the arms leave uncovered). eyes: [near, far] centres (the near eye is on the image's left). "
               "hand_r: the character's right hand (the near arm, image left); hand_l: the left hand (forward, image "
               "right; Jonathan's holds the cup). feet: near/far leg; heel = the shoe's rearmost column on its lowest row, toe = its front column (a row higher on a heel strike), box = the shoe without ink. "
               "idle 0-3 = the breath, 4-7 = the same with the eyes shut.",
        cell=[FW, FH], feet_row=FEET, characters=anchors)
    ANCHORS.write_text(json.dumps(doc, indent=1) + "\n")
    comparison(built)
    if len(sys.argv) > 1:                   # a working sheet at 6x: players.py <out.png> [name]
        fr = []
        for c in ALL if len(sys.argv) < 3 else [x for x in ALL if x.name == sys.argv[2]]:
            fr += [with_shadow(f) for f in built[c.name][0] + built[c.name][1][:2] + built[c.name][1][4:5]]
        on_floor(fr, 6, gap=0).convert("RGB").save(sys.argv[1])
    for wn in B.WARN:
        print("WARN", wn)
    print("ok")


if __name__ == "__main__":
    main()
