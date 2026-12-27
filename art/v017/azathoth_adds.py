"""Azathoth's room (docs/plans/lore-q3.md 6.3): the adds, props and shots. See azathoth.py for the boss.

  de-piper       a hold-music piper: a beige loudspeaker on a tall chrome pole with a tripod foot, a faint face
                 on its grille (two small possessed eyes, the cone its mouth). Stationary: walk = idle, the cone
                 pulsing. A (its music-note shot): the cone swells, then a puff comes out. Death: the AI pushed out,
                 the speaker sags 2 px on its pole, the face goes dark, a small spark. Cell 32 x 56.
  de-autopiper   B.U.D.D.Y. 2.0's auto-piper: a small teal hovering drone with two rotors, a little screen face and a
                 gold chime bell under it. It floats: walk = a bob. A (the chime): the bell swings and rings, rings
                 of sound drawn as pixel arcs round the bell, inside the cell. Death: it drops to the floor, dark.
                 Cell 32 x 32.
  de-caller      "a caller on hold": a pale, translucent colleague (alpha 0.6, the ink line 0.9, the possessed eyes
                 whole) with a phone receiver at its ear, slow and weary. A full colleague sheet on the v0.17 rig
                 (build.py render): a slow shuffling walk, A = lunges the receiver forward (a translation and the
                 arm; nothing leans). Cell 44 x 64 like every colleague.
  props/kpi-tile.png      4 frames of 24 x 18: a dark dashboard tile, a bright border, an up-trend sparkline that climbs.
  props/power-switch.png  2 frames of 32 x 28: a big beige rocker switch in a panel, ON (lit) and OFF (dark).
  props/icon-power-button.png  16 x 16, the item icon (the same rocker, a power pictogram, no letters).
  props/azathoth-mass.png      (lore §22) 4 frames of 320 x 180: the god himself behind his shattered vessel, a heap of
                 near-black violet lumps far too big for the room; the outer lumps writhe and the pseudopods curl and
                 reach frame to frame, a few dim stars, dim bubbles, no pale bulges; the edge falls off through a 4x4
                 ordered dither. Frame pixel (160, 150) sits on the rack's feet (MASS_FOOT).
  props/azathoth-dancers.png   4 frames of 26 x 26: a mindless amorphous dancer, a shape of void with a dim violet rim
                 (slumped, stretched up, flopped over, splatted). No face, no eyes, no dots; the body stays inside x 3-22,
                 y 4-21 (a 20 x 18 collider).
  props/azathoth-drain.png     4 frames of 320 x 180, the mass's frame and anchor: the ending, the mass drawn in round the
                 rack's feet on a spiral, smaller each frame, until only a small puddle is left.
  props/azathoth-husk.png      96 x 112, the boss cell: Rack 0 standing again for the ending, scarred (a sealed crack with
                 teal staples, scorch marks, a dented lower door, dark violet residue in the seams, the reels back).
  props/azathoth-burst.png     3 frames of 140 x 140, flashed at the phase change: the rack cracks; splits with a puff of
                 starry void and bits of panel; the puff thins over the burst rack. The rack's feet at (70, 119).
  projectiles/e-note, e-packet, e-bigdiamond, e-eqbar, e-static: enemy shots in the v13 palette (ink, signal pink,
                 white core, light pink), each its own shape.
  characters/de-piper(-c3), de-autopiper(-c3), de-caller(-c3): plain 4-frame strips (idle, or the walk) for `sprite`.

Every sheet has the v0.17 grid (6 columns, 13 rows; rows without a move stay empty) and a -c3 variant.
No text, letter or digit in any image; nothing sheared or turned. Deterministic.
Run: cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/azathoth_adds.py
Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code: no image model, no reference images.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402
globals().update({k: v for k, v in vars(B).items() if not k.startswith("__")})
import heads as HD  # noqa: E402
import rnd as R  # noqa: E402
import azathoth as AZ  # noqa: E402

part = blank
PT, LN, PUFF = AZ.PT, AZ.LN, AZ.PUFF
mix, disc, ring = AZ.mix, AZ.disc, AZ.ring
NROWS = 13
BEIGE, BEIGE_HI, BEIGE_SH, BEIGE_SH2 = (218, 204, 168), (242, 232, 204), (176, 160, 126), (136, 120, 94)
CHROME, CHROME_SH = (190, 194, 208), (120, 124, 142)
LEG, LEG_HI = (72, 74, 92), (118, 120, 140)
GRILLE, GRILLE_D = (96, 84, 82), (70, 60, 62)
CONE, CONE_HI, CAP = (150, 134, 126), (186, 172, 160), (58, 50, 54)


def body_out(layers, things, cx, tell, tag, core_min=14):
    out = blank()
    core = np.zeros(out.shape[:2], bool)
    for z, lyr in sorted(layers, key=lambda q: q[0]):
        over(out, lyr)
        if z >= core_min:
            core |= lyr[..., 3] > 0
    for th in things:
        over(out, THINGS[th["kind"]](cx + th["x"], Cell.GROUND + th["y"], **th["kw"]))
    contour(out, core, tell)
    return fit(out, tag)


# ================================================================== the piper
def piper_frame(m, stage=0, **p):
    g = p.get
    CW, G = Cell.W, Cell.GROUND
    front = g("front", False)
    dx, hop = g("dx", 0), g("hop", 0)
    cx = CW // 2 + dx
    base = G - hop
    sag = g("sag", 0)
    eyes = g("eyes", "glow")
    layers = []
    # the tripod foot and the pole
    tri = part()
    hub = (cx, base - 8)
    for (fx, wd, col) in ((cx - 9, 2, LEG_HI), (cx + 9, 2, LEG), (cx + 1, 2, LEG)):
        thick(tri, hub, (fx, base if fx != cx + 1 else base - 2), wd, col)
    rect(tri, cx - 1, base - 10, cx + 1, base - 7, LEG)
    layers.append((10, outline(tri)))
    top = base - 29 + sag                              # the pole's top (the box sits on it)
    pole = part()
    rect(pole, cx - 1, top, cx, base - 9, CHROME)
    rect(pole, cx, top, cx, base - 9, CHROME_SH)
    rect(pole, cx - 2, top + 9, cx + 1, top + 10, LEG)  # the clamp half way
    layers.append((12, outline(pole)))
    # the speaker box
    swell = g("swell", 0)
    BW, SD = 16, (0 if front else 3)
    BH = 18
    bx0 = cx - BW // 2 + 1 + (0 if front else 1)
    by1 = top - 1
    by0 = by1 - BH + 1
    box = part()
    if SD:
        rect(box, bx0 - SD, by0 + 1, bx0 - 1, by1, BEIGE_SH)
        rect(box, bx0 - SD, by0 + 1, bx0 - SD, by1, BEIGE_SH2)
    rect(box, bx0 - swell, by0, bx0 + BW - 1 + swell, by1, BEIGE)
    rect(box, bx0 - swell, by0, bx0 + BW - 1 + swell, by0, BEIGE_HI)
    rect(box, bx0 - swell, by0, bx0 - swell, by1, BEIGE_HI)
    rect(box, bx0 + BW - 1 + swell, by0 + 1, bx0 + BW - 1 + swell, by1, BEIGE_SH)
    rect(box, bx0 - swell, by1, bx0 + BW - 1 + swell, by1, BEIGE_SH)
    gx0, gx1, gy0, gy1 = bx0 + 2 - swell, bx0 + BW - 3 + swell, by0 + 2, by1 - 2
    rect(box, gx0, gy0, gx1, gy1, GRILLE)
    for yy in range(gy0, gy1 + 1):                     # the grille cloth's weave
        for xx in range(gx0 + (yy % 2), gx1 + 1, 2):
            px(box, xx, yy, GRILLE_D)
    fcx = (gx0 + gx1) // 2 + (0 if (gx1 - gx0) % 2 == 0 else 1)
    r = g("cone", 4)
    ccy = gy1 - 5
    disc(box, fcx, ccy, r, CONE)
    ring(box, fcx, ccy, r, CONE_HI if r < 6 else (220, 206, 190), step=8)
    disc(box, fcx, ccy, max(1, r // 3), CAP)
    if r >= 6:
        px(box, fcx - 1, ccy - 1, (255, 250, 236))
    # the faint face: two small eyes above the cone (the possessed teal), dark once freed
    ey = gy0 + 2
    for ex in (fcx - 4, fcx + 3):
        if eyes == "dark":
            px(box, ex, ey + 1, (60, 54, 58)); px(box, ex + 1, ey + 1, (60, 54, 58))
        elif eyes == "shut":
            rect(box, ex, ey + 1, ex + 1, ey + 1, (40, 120, 116))
        elif eyes in ("wide", "flare"):
            rect(box, ex, ey - (1 if eyes == "flare" else 0), ex + 1, ey + 1, TEAL)
            px(box, ex, ey, (255, 255, 255) if eyes == "flare" else (226, 255, 250))
        else:
            rect(box, ex, ey, ex + 1, ey, TEAL)
            px(box, ex, ey, (226, 255, 250))
    if stage == 3 and eyes != "dark":                  # (c3) a third eye, a crack of violet down the cloth
        rect(box, fcx - 1, gy0, fcx, gy0, TEAL)
        for k in range(4):
            px(box, gx0 + 1 + (k % 2), gy0 + 3 + k * 2, (154, 107, 255))
        px(box, gx1, gy0 + 5, (154, 107, 255))
    px(box, bx0 + BW - 3 + swell, by0 + 1, (255, 176, 60) if eyes not in ("dark",) else (60, 54, 58))   # a pilot dot
    layers.append((20, outline(box)))
    LAST["head_bottom"] = by1
    LAST["grip"] = (bx0 + BW, ccy)
    LAST["hands"] = {"a": LAST["grip"], "b": LAST["grip"]}
    return body_out(layers, g("things", []), cx, g("tell", None), f"piper-c{stage} {g('_tag', '?')}")


def t_notepuff(x, y, s=1, col=(255, 200, 226)):
    """The breathy puff out of the cone (an effect): three soft blobs, bigger with `s`."""
    def draw(a):
        for (dx, dy, r_) in ((0, 0, 2 + s), (4 + s, -2, 1 + s), (3 + 2 * s, 3, 1)):
            disc(a, x + dx, y + dy, r_, col)
            px(a, x + dx - 1, y + dy - 1, (255, 255, 255))
    return lay(draw)


def piper_rows():
    tick = lambda k=0: LN(((12, -36 + k, 2, False), (12, -40, 2, False), (12, -32 - k, 2, False)), col=(255, 220, 236))
    idle = [w(cone=4), w(cone=5, things=[tick()]), w(cone=4), w(cone=5, things=[tick(1)])]
    rows = dict(
        idle=idle,
        walk=[dict(idle[i % 4]) for i in range(6)],
        windup=[w(cone=5, swell=0), w(cone=6, swell=1, eyes="wide"), w(tell="shot", cone=7, swell=1, eyes="wide")],
        attack=[w(cone=4, things=[PT("notepuff", 8, -36, s=1)]), w(cone=4, things=[PT("notepuff", 10, -37, s=0, col=(236, 210, 226))]),
                w(cone=3, sag=1, eyes="shut")],
        hit=[w(dx=-2, cone=3, eyes="shut", things=[LN(((11, -42, 3, False), (12, -38, 3, False), (11, -34, 2, False)), col=(255, 255, 255))]),
             w(dx=-1, cone=4, eyes="shut")],
        surprised=[w(hop=2, dx=-1, cone=5, eyes="wide", things=[LN(((-10, -50, 2, True), (10, -50, 2, True)))]),
                   w(dx=-1, cone=4, eyes="wide"), w(cone=3, sag=1, eyes="shut", things=[PT("swirl", 1, -45)]),
                   w(cone=6, swell=1, eyes="wide"), w(cone=7, swell=1, eyes="flare", things=[LN(((-14, -40, 3, False), (12, -40, 3, False), (-12, -46, 2, True), (11, -46, 2, True), (0, -54, 2, True)), col=(255, 255, 255))])],
        turn=[w(front=True, cone=4)],
    )
    rows["death_poses"] = [w(hop=1, cone=6, eyes="flare"), w(cone=5, sag=1), w(cone=3, sag=2, eyes="shut"),
                           w(cone=3, sag=2, eyes="dark", things=[PT("stars", 9, -30, pts=((0, 0),), col=(255, 226, 110))]),
                           w(cone=3, sag=2, eyes="dark", things=[PT("stars", -8, -27, pts=((0, 0),), col=(255, 226, 110))]),
                           w(cone=3, sag=2, eyes="dark", things=[PUFF(((-2, -50, 1), (0, -52, 1)), col=(176, 170, 180))])]
    rows["tells"] = dict(windup="shot")
    rows["aim"] = dict(A=("grip", None))
    return rows


# ================================================================== the auto-piper
DR, DR_HI, DR_SH = AZ.BR, AZ.BR_HI, AZ.BR_SH
BELL, BELL_SH, BELL_HI = (255, 208, 70), (204, 150, 40), (255, 244, 180)


def drone_frame(m, stage=0, **p):
    g = p.get
    CW, G = Cell.W, Cell.GROUND
    front = g("front", False)
    cx = CW // 2 + g("dx", 0)
    y = G - 15 - g("bob", 0) + g("fall", 0)              # the body's centre row
    eyes = g("eyes", "glow")
    layers = []
    # rotors
    rot = part()
    blur = g("blur", 0)
    for sx in (-6, 6):
        rect(rot, cx + sx, y - 7, cx + sx, y - 4, LEG)
        if g("stopped", False):
            rect(rot, cx + sx - 2, y - 8, cx + sx + 2, y - 8, (170, 174, 190))
        elif blur:
            rect(rot, cx + sx - 4, y - 8, cx + sx + 4, y - 8, (150, 156, 176))
            px(rot, cx + sx - 4, y - 8, (110, 114, 134)); px(rot, cx + sx + 4, y - 8, (110, 114, 134))
        else:
            rect(rot, cx + sx - 3, y - 8, cx + sx + 3, y - 8, (206, 210, 224))
            px(rot, cx + sx, y - 9, (206, 210, 224))
    layers.append((14, outline(rot)))
    # the body: a rounded pod
    pod = part()
    for yy in range(-4, 4):
        hw = 8 - max(0, abs(yy + 0.5) - 2.5) * 1.6
        rect(pod, cx - hw, y + yy, cx + hw, y + yy, DR)
    rect(pod, cx - 6, y - 4, cx + 3, y - 4, DR_HI)
    rect(pod, cx - 7, y - 3, cx - 6, y, DR_HI)
    rect(pod, cx - 5, y + 3, cx + 5, y + 3, DR_SH)
    # the little screen face
    sx0 = cx - 2 if front else cx
    rect(pod, sx0 - 1, y - 2, sx0 + 5, y + 1, (30, 34, 48))
    for k, ex in enumerate((sx0, sx0 + 3)):
        if eyes == "dark":
            px(pod, ex, y, (70, 76, 96))
        elif eyes == "shut":
            rect(pod, ex, y, ex + 1, y, (40, 120, 116))
        elif eyes == "flare":
            rect(pod, ex, y - 2, ex + 1, y + 1, TEAL); px(pod, ex, y - 1, (255, 255, 255))
        else:
            rect(pod, ex, y - 1, ex + 1, y, TEAL); px(pod, ex, y - 1, (226, 255, 250))
    if stage == 3 and eyes != "dark":
        px(pod, sx0 + 2, y - 2, TEAL)
        rect(pod, cx - 7, y + 1, cx - 5, y + 1, (154, 107, 255))
    layers.append((20, outline(pod)))
    # the chime bell on a short stem
    bell = part()
    bs = g("swing", 0)
    by = y + 5
    rect(bell, cx, y + 4, cx, by, LEG)
    bx = cx + bs
    rect(bell, bx - 1, by + 1, bx + 1, by + 1, BELL)
    rect(bell, bx - 2, by + 2, bx + 2, by + 4, BELL)
    rect(bell, bx - 3, by + 5, bx + 3, by + 5, BELL)
    rect(bell, bx + 1, by + 2, bx + 2, by + 5, BELL_SH)
    px(bell, bx - 1, by + 2, BELL_HI)
    px(bell, bx - bs, by + 6, BELL_SH)                 # the clapper, swinging the other way
    layers.append((22, outline(bell)))
    LAST["head_bottom"] = y - 3
    LAST["grip"] = (cx, by + 3)
    LAST["hands"] = {"a": LAST["grip"], "b": LAST["grip"]}
    return body_out(layers, g("things", []), cx, g("tell", None), f"drone-c{stage} {g('_tag', '?')}")


def t_chime(x, y, rs=(5,), col=(255, 244, 170)):
    """Rings of sound round the bell (an effect): arcs either side, broken at top and bottom."""
    def draw(a):
        for i, r_ in enumerate(rs):
            c = (255, 255, 255) if i == len(rs) - 1 else col
            for t in range(0, 360, 4):
                tt = t % 180
                if 40 < tt < 140:                     # only the sides: ")" and "("
                    continue
                xx = x + int(round(r_ * math.cos(math.radians(t))))
                yy = y + int(round(r_ * 0.8 * math.sin(math.radians(t))))
                if 0 <= xx < Cell.W and 0 <= yy < Cell.H:
                    px(a, xx, yy, c)
    return bare(draw)


def drone_rows():
    by = -11                                           # the bell's middle, from the floor (at bob 0)
    idle = [w(bob=0, blur=0), w(bob=1, blur=1), w(bob=1, blur=0), w(bob=0, blur=1)]
    rows = dict(
        idle=idle,
        walk=[w(bob=b, blur=i % 2) for i, b in enumerate((0, 1, 2, 2, 1, 0))],
        windup=[w(bob=1, swing=-1, blur=1), w(bob=2, swing=1, blur=0, things=[PT("chime", 0, by - 2, rs=(5,))]),
                w(tell="soft", bob=2, swing=-1, blur=1, eyes="wide", things=[PT("chime", 0, by - 2, rs=(5, 8))])],
        attack=[w(bob=2, swing=1, blur=0, eyes="flare", things=[PT("chime", 0, by - 2, rs=(6, 10, 14))]),
                w(bob=1, swing=-1, blur=1, things=[PT("chime", 0, by - 1, rs=(12, 15), col=(214, 210, 190))]),
                w(bob=0, swing=0, blur=0, eyes="shut")],
        hit=[w(dx=-2, bob=0, swing=2, eyes="shut", things=[LN(((10, -18, 3, False), (11, -14, 2, False)), col=(255, 255, 255))]),
             w(dx=-1, bob=1, swing=1, eyes="shut", blur=1)],
        surprised=[w(bob=4, dx=-1, eyes="wide", swing=-2, things=[LN(((-9, -28, 2, True), (9, -28, 2, True)))]),
                   w(bob=2, dx=-1, eyes="wide", blur=1), w(bob=0, eyes="shut", stopped=True, things=[PT("swirl", 1, -21)]),
                   w(bob=2, eyes="wide", blur=1), w(bob=3, eyes="flare", swing=2, things=[PT("chime", 0, by - 3, rs=(7, 10))])],
        turn=[w(front=True, bob=1, blur=1)],
    )
    rows["death_poses"] = [w(bob=3, eyes="flare", blur=1), w(bob=2, blur=0, swing=1), w(bob=0, fall=3, eyes="shut", stopped=True),
                           w(fall=4, eyes="dark", stopped=True, things=[PT("stars", 8, -10, pts=((0, 0),), col=(255, 226, 110))]),
                           w(fall=4, eyes="dark", stopped=True, swing=0),
                           w(fall=4, eyes="dark", stopped=True, things=[PUFF(((-3, -20, 1), (-1, -22, 1)), col=(176, 170, 180))])]
    rows["tells"] = dict(windup="soft")
    rows["aim"] = dict(A=("grip", None))
    return rows


# ================================================================== the caller on hold
CALLER = """
.....hHHHHHHHh.....
...hHHLLHHHHHHHh...
..hHHLHHHHHHHHHHh..
.hHHHHHHHHHHHHHHHh.
.hHHHhHHHhSShHHhHh.
hHHHhSSSSSSSSSShSs.
hHHSSSSDDDSSSDDDSs.
hHnSSSSSEEESSSEESS.
.hnnSSSSEEESSSEEST.
..nsSSSSssSSSSssSs.
..ssSSSSSSSSSSSSs..
..sSSSSSSSmmmmSSs..
...sSSSSSSSSSSSs...
....nssSSSSSssn....
......nnsssnn......
"""
CALLER_T = """
....hHHHHHHHHh....
..hHHLLHHHHHHHHh..
.hHHLHHHHHHHHHHHh.
.hHHHHHHHHHHHHHHh.
hHHhHSSSSSSSShHHHh
hHhSSSSSSSSSSSShHh
hHSSDDDSSSSDDDSSHh
hnSSEEESSSSEEESSnh
.nSSEEESSSSEEESSn.
.sSSssSSSSSSssSSs.
.sSSSSSSSSSSSSSSs.
..sSSSSmmmmSSSSs..
..ssSSSSSSSSSSss..
...nssSSSSSSssn...
.....nnssssnn.....
"""
C_PAL = dict(H=(110, 98, 92), h=(74, 66, 66), L=(150, 138, 128), D=(84, 70, 66), m=(140, 72, 76))
SHIRT, SHIRT_SH, SHIRT_HI = (176, 196, 226), (124, 144, 182), (220, 232, 248)
TIE, TIE_SH = (120, 84, 150), (86, 58, 112)
C_SOLE = (52, 44, 58)
RECEIVER_COLS = ((58, 40, 86), (96, 70, 140), (150, 124, 200))     # a violet handset: it stays solid on the pale ghost


def install_heads():
    HD.HEADS["caller"] = dict(map=CALLER, neck=(9, 14), near=(8, 7, 10, 8), far=(14, 7, 15, 8), mouth=(10, 11), ear_x=3,
                              eye="narrow", pal=C_PAL, tent_n=3, tent_len=(3, 3))
    HD.HEADS["caller_turn"] = dict(map=CALLER_T, neck=(9, 14), near=(4, 7, 6, 8), far=(11, 7, 13, 8), mouth=(7, 11), ear_x=1,
                                   eye="narrow", pal=C_PAL, tent_n=3, tent_len=(3, 3))


def caller_detail(t, cx, y0, y1, hip, p, ch):
    """A pale shirt with a loosened tie, the collar open, a pocket with a pen."""
    for i in range(8):
        px(t, cx + 1, y0 + 2 + i, TIE if i % 3 else TIE_SH, True)
        if i in (2, 3):
            px(t, cx + 2, y0 + 2 + i, TIE, True)
    px(t, cx, y0 + 1, SHIRT_HI, True); px(t, cx + 2, y0 + 1, SHIRT_HI, True)
    rect(t, cx - 5, y0 + 4, cx - 3, y0 + 4, SHIRT_SH)
    px(t, cx - 4, y0 + 3, (64, 96, 200))


def t_receiver(x, y, fwd=False, cord=4):
    """The phone handset: two thick ends on a grip, the earpiece at the top-left (held at the ear) or pointing
    forward (`fwd`, the lunge), its curly cord hanging from the mouthpiece."""
    dark, mid, hi = RECEIVER_COLS

    def draw(a):
        if fwd:
            rect(a, x - 3, y - 1, x + 6, y, mid)
            rect(a, x + 5, y - 2, x + 8, y + 1, dark); rect(a, x - 5, y - 2, x - 2, y + 1, dark)
            rect(a, x - 3, y - 1, x + 4, y - 1, hi)
            cy0 = y + 2
            for i in range(cord):
                px(a, x - 4 + (i % 2), cy0 + i, mid)
        else:
            for i in range(6):
                rect(a, x - 2 + i // 2, y - 4 + i, x - 1 + i // 2, y - 4 + i, mid)
            rect(a, x - 4, y - 7, x - 1, y - 4, dark)          # the earpiece
            rect(a, x + 1, y + 1, x + 4, y + 3, dark)           # the mouthpiece
            px(a, x - 3, y - 7, hi)
            for i in range(cord):
                px(a, x + 2 + (i % 2), y + 4 + i, mid)
    return lay(draw)


def caller_rows(CH_):
    rec = lambda **k: T("receiver", "a", 0, 0, 76, **k)
    EAR = w(a=w(h=(-1, -2), el="down", z=74))         # the hand at the ear, the elbow hanging
    hang = lambda p_: w(b=w(h=(5 + int(round(2 * p_)), 10), el="fwd", z=69))
    idle = [
        w(hunch=2, head=(1, 1), arms=mrg(w(), arms=EAR)["arms"] | {"b": w(h=(5, 10), el="fwd", z=69)}, things=[rec()]),
        w(hunch=2, head=(1, 1), bob=1, arms=EAR | {"b": w(h=(5, 10), el="fwd", z=69)}, things=[rec()]),
        # it sighs: shoulders drop, the head sinks, the receiver still pressed to its ear
        w(hunch=3, head=(1, 2), bob=1, drop=1, arms=EAR | {"b": w(h=(4, 11), el="fwd", z=69)}, things=[rec()]),
        # a tired shift of weight, the free hand rubbing its eye
        w(hunch=2, head=(1, 1), arms=EAR | {"b": w(h=(5, 2), el="fwd", z=72, hand="open")}, legs=w(b=(4, 0, "up")), things=[rec()]),
    ]
    walk = gait(stride=5, step=3, lift=2, dip=1, up=0, nod=1, cloth=0,
                arms=lambda p_, i: EAR | hang(p_), things=lambda p_, i: [rec()],
                extra=lambda p_, i: w(hunch=3, head=(2, 2)))
    run = sprint(reach=6, step=12, kick=4, knee=3, air=1, dip=1, hunch=4, shift=2, head=(3, 2), far=False,
                 fwd=(0, 3), mid=(10, 2), rear=(-10, 4),
                 things=lambda i: [rec()] + ([SPEED(-15, 2)] if i % 2 else []),
                 extra=lambda i: w(arms=EAR))
    thrust = lambda **k: T("receiver", "a", 1, 0, 76, fwd=True, **k)
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the lunge: it takes the receiver from its ear and draws it back past the hip, sinking on its back foot,
        # then lunges, the receiver thrust out in front (a step and the arm; the body stays upright)
        windup=[w(hipx=-1, hunch=2, head=(1, 1), legs=w(a=(-6, 0), b=(5, 0)), arms=w(a=w(h=(-4, 4), el="down", z=74), b=w(h=(6, 8), el="fwd")),
                  things=[thrust(cord=3)]),
                w(hipx=-2, bob=1, hunch=2, head=(0, 1), legs=w(a=(-7, 0), b=(7, 0)), eyes="angry",
                  arms=w(a=w(h=(-10, 4), el="back", z=74), b=w(h=(8, 4), el="fwd", hand="open")), things=[thrust(cord=2)]),
                w(tell="body", hipx=-3, bob=2, hunch=2, head=(0, 1), legs=w(a=(-8, 0), b=(8, 0, "up")), eyes="angry", mouth="open",
                  arms=w(a=w(h=(-12, 3), el="back", z=74), b=w(h=(10, 2), el="fwd", hand="open")), things=[thrust(cord=2)])],
        attack=[w(dx=1, hipx=2, bob=1, hunch=1, head=(2, 1), legs=w(a=(-11, 1, "down"), b=(8, 0)), eyes="angry", mouth="open",
                  arms=w(a=w(h=(9, -1), el="down", z=76, smear=(-8, 6)), b=w(h=(-8, 6), el="back", z=10, hand="open_l")),
                  things=[thrust(cord=5)]),
                w(dx=2, hipx=3, bob=3, drop=1, hunch=3, head=(3, 3), legs=w(a=(-9, 3, "down"), b=(8, 0)), mouth="open",
                  arms=w(a=w(h=(7, 4), el="down", z=76), b=w(h=(-8, 4), el="back", z=10, hand="open_l")), things=[thrust(cord=6)]),
                mrg(RECOVER, dx=2, things=[T("receiver", "a", 0, 2, 76, fwd=True, cord=6), SWEAT(-10, -8)])],
    )
    hold = w(arms=EAR, add=[rec()])
    rows.update(common(dict(
        hold=hold, hit1=w(add=[T("receiver", "a", 0, -3, 76)]),
        fly=w(add=[T("receiver", "s", 13, -12, 76, fwd=True, cord=3)]),
        dangle=w(add=[T("receiver", "b", 0, 4, 72, fwd=True, cord=5)]),
    )))
    rows["turn"] = turned(CH_, arms=w(a=w(h=(-4, -3), el="down", z=74)), things=[T("receiver", "a", 0, 0, 76)])
    rows["tells"] = dict(windup="body")
    rows["aim"] = dict(A=("a", None))
    return rows


def ghost(sheet):
    """The caller's look: pale and translucent. Body colours lifted toward a cold white, alpha 0.6; the ink
    line at 0.9; the possessed eyes, the tell contour and the death glitch whole."""
    out = sheet.copy()
    solid = out[..., 3] > 0
    rgb = out[..., :3].astype(float)
    ink = solid & (out[..., :3] == np.array(INK)).all(-1)
    keep = is_glow(out) | is_mint(out)
    for tc in TELLS.values():
        keep |= solid & (out[..., :3] == np.array(tc)).all(-1)
    keep |= solid & (out[..., :3] == np.array(VIOLET)).all(-1)
    phone = np.zeros_like(solid)
    for pc in RECEIVER_COLS:                             # the receiver stays a dark solid thing, so it reads
        phone |= solid & (out[..., :3] == np.array(pc)).all(-1)
    keep |= phone
    lum_ = rgb @ np.array([0.299, 0.587, 0.114])
    pale = np.array([236, 244, 255], float)
    grey = lum_[..., None] * np.array([0.92, 0.98, 1.08])
    body = solid & ~ink & ~keep
    new = rgb.copy()
    new[body] = grey[body] * 0.35 + pale * 0.65
    new = np.clip(np.rint(new), 0, 255).astype(np.uint8)
    out[body, :3] = new[body]
    out[body, 3] = 153
    out[ink, 3] = 230
    out[phone, 3] = 235
    flip = is_glow(out) != is_glow(sheet)
    out[flip & body, 2] = np.minimum(out[flip & body, 2], 120)
    return out


def stride_of(im, cell, sole):
    """art/v017/stride.py's measure, on an array (the sheet before the ghost pass changes the sole colour)."""
    import stride as ST
    CW, CH = cell
    fr = lambda r, c: im[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]
    is_sole = lambda f: (f[..., 3] > 0) & (f[..., :3] == np.array(sole)).all(-1)
    L = max(x1 - x0 + 1 for c in range(6) for y in range(CH) for x0, x1 in ST.runs(is_sole(fr(1, c))[y]))

    def feet(f, toe_up=False):
        m = is_sole(f)
        flat = [(y, x0, x1) for y in range(CH) for x0, x1 in ST.runs(m[y]) if x1 - x0 >= 2]
        y = max(q[0] for q in flat)
        _, x0, x1 = max((q for q in flat if q[0] == y), key=lambda q: q[1])
        return (x0 if toe_up else x1 - L + 1), int(np.nonzero(m[y])[0].min())
    stand, back = zip(*[feet(fr(1, c), c % 3 == 0) for c in range(6)])
    steps = [stand[c] - back[(c + 1) % 6] if c % 3 == 2 else stand[c] - stand[(c + 1) % 6] for c in range(6)]
    run = []
    for c in (0, 2):
        land = feet(fr(12, c))[0]
        ys, xs = np.nonzero(is_sole(fr(12, c + 1)))
        run.append(int(land - xs.min()))
    return steps, run


class Mach:
    def __init__(self, name, fn):
        self.name, self.fn = name, fn

    def frame(self, stage=0, **p):
        return self.fn(self, stage, **p)


# ================================================================== props
def kpi_tiles():
    W_, H_ = 24, 18
    out = np.zeros((H_, W_ * 4, 4), np.uint8)
    PANEL, PANEL_HI, BORDER, BORDER_HI = (30, 38, 60), (44, 54, 82), (176, 214, 255), (236, 246, 255)
    LINE, LINE_HI, BAR = (120, 236, 130), (210, 255, 200), (70, 90, 130)
    base_pts = [10, 11, 9, 10, 8, 8, 6, 7, 5, 4, 4, 3]
    for f in range(4):
        a = np.zeros((H_, W_, 4), np.uint8)
        a[1:H_ - 1, 1:W_ - 1] = (*INK, 255)
        a[2:H_ - 2, 2:W_ - 2] = (*BORDER, 255)
        a[2, 2:W_ - 2] = (*BORDER_HI, 255)
        a[2:H_ - 2, 2] = (*BORDER_HI, 255)
        a[3:H_ - 3, 3:W_ - 3] = (*PANEL, 255)
        a[3, 3:W_ - 3] = (*PANEL_HI, 255)
        for k in range(4):                            # small bars along the foot, growing
            hgt = 1 + (k + f) % 3 if k < 3 else 1 + f % 2
            a[H_ - 4 - hgt + 1:H_ - 3, 5 + k * 3] = (*BAR, 255)
        # a scrolling chart whose numbers only go up: each frame the line moves a step left and a new, higher
        # point comes in at the right; the scale stays, so the whole line climbs from frame to frame
        vals = [0, 1, 0.6, 1.6, 1.3, 2.4, 2.1, 3.2, 3.0, 4.1, 3.9, 5.0, 4.8, 5.9, 5.7]
        pts = [(4 + i * 1.5, 13 - vals[i + f] * 1.45) for i in range(11)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = 6
            for t in range(n + 1):
                xx = int(round(x0 + (x1 - x0) * t / n))
                yy = int(round(y0 + (y1 - y0) * t / n))
                a[yy, xx] = (*LINE, 255)
                if yy + 1 < H_ - 3:
                    a[yy + 1, xx] = (*mix(LINE, PANEL, 0.6), 255)
        hx, hy = int(round(pts[-1][0])), int(round(pts[-1][1]))
        a[hy - 1:hy + 2, hx - 1:hx + 2] = (*LINE, 255)          # the head of the line, bright
        a[hy, hx] = (*LINE_HI, 255)
        out[:, f * W_:(f + 1) * W_] = a
    return out


def rocker_panel(on, W_=32, H_=28):
    a = np.zeros((H_, W_, 4), np.uint8)

    def r_(x0, y0, x1, y1, c):
        a[y0:y1 + 1, x0:x1 + 1] = (*c, 255)
    r_(1, 1, W_ - 2, H_ - 2, INK)
    r_(2, 2, W_ - 3, H_ - 3, AZ.BEIGE if hasattr(AZ, "BEIGE") else BEIGE)
    r_(2, 2, W_ - 3, 2, BEIGE_HI); r_(2, 2, 2, H_ - 3, BEIGE_HI)
    r_(W_ - 3, 3, W_ - 3, H_ - 3, BEIGE_SH); r_(3, H_ - 3, W_ - 3, H_ - 3, BEIGE_SH)
    for (u, v) in ((4, 4), (W_ - 5, 4), (4, H_ - 5), (W_ - 5, H_ - 5)):      # four screws
        a[v, u] = (*BEIGE_SH2, 255)
    r_(8, 5, 23, 23, (40, 34, 38))                                       # the recess
    r_(8, 5, 23, 5, (24, 20, 26))
    S, SH, SHI, SD = AZ.SWITCH, AZ.SWITCH_SH, AZ.SWITCH_HI, AZ.SWITCH_D
    if on:                                                                # the top half pressed out
        r_(10, 6, 21, 13, SHI); r_(10, 6, 21, 6, (255, 252, 236))
        r_(10, 14, 21, 21, SH); r_(10, 21, 21, 21, SD); r_(21, 7, 21, 21, SD)
        sy = 9
    else:                                                                 # the bottom half pressed out
        r_(10, 7, 21, 13, SH); r_(10, 7, 21, 7, SD)
        r_(10, 14, 21, 21, SHI); r_(10, 14, 21, 14, (255, 252, 236)); r_(21, 15, 21, 21, SD)
        sy = 17
    cx_ = 15                                                              # the power pictogram, in shape only
    for t in range(0, 360, 12):
        if 300 < t or t < 60:
            pass
        ang = math.radians(t - 90)
        if -40 < (t if t <= 180 else t - 360) < 40:
            continue
        a[sy + int(round(2.6 * math.sin(ang))), cx_ + int(round(2.6 * math.cos(ang)))] = (*SD, 255)
    a[sy - 3:sy + 1, cx_] = (*SD, 255)
    lit = (255, 176, 60) if on else (60, 52, 50)
    r_(14, 24, 17, 25, lit)                                               # the pilot light under it
    if on:
        a[24, 15] = (255, 236, 170, 255)
        for (u, v) in ((13, 24), (18, 24), (13, 25), (18, 25)):
            a[v, u] = (*mix(lit, BEIGE, 0.5), 255)
    return a


def power_switch():
    return np.concatenate([rocker_panel(True), rocker_panel(False)], axis=1)


def icon():
    """The item icon: the rocker in its plate, the top half pressed out, a power pictogram (shape only), the
    amber pilot light lit; 16 x 16, ink outline, like the other icon-*.png."""
    a = np.zeros((16, 16, 4), np.uint8)
    r_ = lambda x0, y0, x1, y1, c: a.__setitem__((slice(y0, y1 + 1), slice(x0, x1 + 1)), (*c, 255))
    r_(1, 1, 14, 14, INK)
    r_(2, 2, 13, 13, BEIGE); r_(2, 2, 13, 2, BEIGE_HI); r_(2, 2, 2, 13, BEIGE_HI)
    r_(13, 3, 13, 13, BEIGE_SH); r_(3, 13, 13, 13, BEIGE_SH)
    r_(3, 3, 12, 12, INK)                                     # the recess
    r_(4, 3, 11, 10, AZ.SWITCH_HI); r_(4, 3, 11, 3, (255, 252, 236))      # the top half pressed out, up to the rim
    r_(4, 11, 11, 11, AZ.SWITCH_SH); r_(11, 4, 11, 11, AZ.SWITCH_SH)
    glyph = ["...d...", "d..d..d", "d..d..d", "d.....d", "d.....d", ".d...d.", "..ddd.."]
    for j, row in enumerate(glyph):
        for i, c in enumerate(row):
            if c == "d":
                a[4 + j, 4 + i] = (*AZ.SWITCH_D, 255)
    r_(12, 13, 13, 13, (255, 176, 60)); a[13, 12] = (255, 236, 170, 255)     # the pilot light, lit
    return a


# ================================================================== the god himself (lore §22)
# Concept from Lovecraft's public-domain texts only: "the blind idiot god Azathoth, Lord of All Things, encircled by
# his flopping horde of mindless and amorphous dancers" (The Haunter of the Dark); "that last amorphous blight of
# nethermost confusion which blasphemes and bubbles at the centre of all infinity" (The Dream-Quest of Unknown
# Kadath). A formless, bubbling, blind mass; no eyes, no teeth, nothing staring.
MASS_W, MASS_H = 320, 180
MASS_FOOT = (160, 150)             # the frame's pixel that sits on the rack's feet (game/object_layer.gd MASS_FOOT)
BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
M_TONES = [(7, 4, 13), (12, 8, 22), (19, 12, 33), (28, 19, 47), (40, 28, 66)]   # near-black violet (2nd pass, darker)
M_STAR, M_STAR_HI = (76, 66, 116), (120, 110, 166)
M_BUB, M_BUB_HI = (52, 38, 86), (92, 78, 138)


def bayer(H, W):
    return np.tile(BAYER4, (H // 4 + 1, W // 4 + 1))[:H, :W]


def value_noise(W, H, cell, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((H // cell + 3, W // cell + 3))
    yy, xx = np.mgrid[0:H, 0:W] / cell
    x0, y0 = xx.astype(int), yy.astype(int)
    fx, fy = xx - x0, yy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x0 + 1] * fx * (1 - fy)
            + g[y0 + 1, x0] * (1 - fx) * fy + g[y0 + 1, x0 + 1] * fx * fy)


def qbez(p0, p1, p2, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t * t * np.array(p2)


# bubbles: (x, y, r); each frame they rise 3 px and the one marked pops in that frame
M_BUBBLES = [(58, 112, 5), (96, 84, 6), (204, 58, 5), (240, 92, 6), (146, 30, 4), (282, 70, 4), (40, 140, 3)]


def mass_frame(f, bulbs=None, centre=(156, 104), scale=1.0, bubbles=True):
    """One frame of props/azathoth-mass.png: the god behind his burst vessel, a heaving heap of lumps far too big for
    the room. Near-black violet; each lump only faintly lit on its upper left and creased where it meets the next, a
    few dim stars. The edges fall off in a 4x4 ordered dither. The outer lumps writhe (each shifts and swells on its
    own beat), the pseudopods reach and draw back, the bubbles rise and burst. No pale bulges: blind is no eyes.
    (`bulbs`, `centre`, `scale`: the drain prop's shrinking frames reuse it.)"""
    W, H = MASS_W, MASS_H
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    best = np.zeros((H, W)); second = np.zeros((H, W)); F = np.zeros((H, W))
    lx = np.zeros((H, W)); ly = np.zeros((H, W))
    for (bx, by, rx, ry) in (m_bulbs(f) if bulbs is None else bulbs):
        R = 1.5
        d2 = ((xx - bx) / (rx * R)) ** 2 + ((yy - by) / (ry * R)) ** 2
        c = np.clip(1 - d2, 0, 1) ** 1.6
        F += c
        top = c > best
        second = np.where(top, best, np.maximum(second, c))
        lx = np.where(top, (xx - bx) / (rx * R), lx)
        ly = np.where(top, (yy - by) / (ry * R), ly)
        best = np.where(top, c, best)
    n2 = value_noise(W, H, 7, 12)
    F = F * (0.85 + 0.3 * n2)
    F *= np.clip(np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]) / 10.0, 0, 1)    # nothing at the frame's edge
    hi = 0.42
    th = bayer(H, W)
    core = F >= hi
    # the falloff: a halo 9 px deep round the solid heap, thinning out through the ordered dither
    dist = np.full((H, W), 99)
    ring_ = core.copy()
    depth = max(3, int(round(9 * scale)))
    for k in range(1, depth + 1):
        nxt = AZ.grow(ring_, k % 2 == 0)
        dist[nxt & ~ring_] = k
        ring_ = nxt
    fade = np.clip(1 - dist / (depth + 0.5), 0, 1) * (0.85 + 0.3 * n2)
    solid = core | (th < fade * 0.8)
    a = np.zeros((H, W, 4), np.uint8)
    d = np.sqrt(((xx - centre[0]) / (62 * scale)) ** 2 + ((yy - centre[1]) / (52 * scale)) ** 2)
    t = 2.7 - (1.2 - np.clip(d, 0, 1.2)) * 2.0                  # darker towards the rack, ~0.3 in the middle
    light = -(lx + ly) / 1.414                                  # each lump's dome: lighter up and left, near its rim
    rr = np.sqrt(lx ** 2 + ly ** 2)
    t += np.clip(light * 1.5 - 0.2, 0, 1.1) * np.clip(rr * 1.8 - 0.3, 0, 1) * (d > 0.6)
    crease = (second > best * 0.8) & (best > 0.08) & (d > 0.8) & (d < 1.5)   # creases between the lumps of its rim
    t = np.where(crease, t - 1.3, t)
    wisp = np.clip((value_noise(W, H, 14, 13) - 0.6) * 5, 0, 1)
    t += wisp * (d > 0.7) * 0.3
    t = np.where(~core, np.minimum(t, 2.0), t)                  # the dithered edge in a middle tone
    ti = np.clip(np.floor(t + th - 0.5), 0, len(M_TONES) - 1).astype(int)
    for k, c in enumerate(M_TONES):
        a[solid & (ti == k)] = (*c, 255)
    # stars, fixed (they do not twinkle: only the bubbling and the pseudopods move)
    h = AZ.hsh_np(xx.astype(int), yy.astype(int), 5)
    a[core & (h % 557 == 0) & (d > 0.35)] = (*M_STAR, 255)
    big = core & (h % 5003 == 7) & (d > 0.5)
    for y_, x_ in zip(*np.nonzero(big)):
        a[y_, x_] = (*M_STAR_HI, 255)
        for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= y_ + v < H and 0 <= x_ + u < W and core[y_ + v, x_ + u]:
                a[y_ + v, x_ + u] = (*M_STAR, 255)
    # bubbles: rising 3 px a frame, one bursting each frame
    for i, (bx, by, r) in enumerate(M_BUBBLES if bubbles else []):
        by_ = by - 3 * f
        r_ = r + (1 if (f + i) % 3 == 2 else 0)
        if not (0 <= by_ < H and core[int(by_), int(bx)]):
            continue
        dd = np.sqrt((xx - bx) ** 2 + (yy - by_) ** 2)
        if i % 4 == f:                                            # this one bursts: a broken ring and short rays
            for tt in range(0, 360, 45):
                for rr in (r_ + 1, r_ + 2):
                    x_, y_ = int(round(bx + rr * math.cos(math.radians(tt)))), int(round(by_ + rr * math.sin(math.radians(tt))))
                    if 0 <= x_ < W and 0 <= y_ < H and solid[y_, x_]:
                        a[y_, x_] = (*(M_BUB_HI if rr == r_ + 1 else M_BUB), 255)
            continue
        inner = (dd < r_ - 0.5) & core
        a[inner & ((xx + yy) % 2 == 0)] = (*M_TONES[3], 255)
        a[(np.abs(dd - r_) < 0.6) & solid] = (*M_BUB, 255)
        a[(np.abs(dd - r_ - 1) < 0.6) & solid] = (*INK, 255)
        hx, hy = int(round(bx - r_ * 0.45)), int(round(by_ - r_ * 0.45))
        a[hy, hx] = (*M_BUB_HI, 255)
    return a


def m_bulbs(f):
    """The lumps of the mass for frame f: (x, y, rx, ry). The core stays; the outer lumps writhe (each shifts a few px
    and swells or shrinks on its own beat, 4 frames to a loop) and the pseudopods (chains of ever smaller lumps) reach,
    draw back and curl one way then the other, each in its own time, so the outline changes every frame."""
    t = f * math.pi / 2
    wr = lambda i, ax=5.0, ay=4.0, ar=3.0: (ax * math.cos(t + i * 1.7), ay * math.sin(t * (1 + i % 2) + i * 2.3),
                                           ar * math.sin(t + i * 0.9))
    B = [(160, 104, 52, 46), (110, 94, 38, 34), (212, 92, 40, 36), (150, 60, 34, 30), (196, 56, 30, 27),
         (118, 58, 28, 25), (160, 152, 112, 17), (88, 150, 48, 13), (234, 151, 50, 13)]
    for i, (x, y, rx, ry) in enumerate([(74, 112, 26, 24), (246, 114, 28, 25), (64, 84, 18, 17), (258, 80, 20, 18)]):
        u, v, q = wr(i + 20)
        B.append((x + u, y + v, rx + q, ry + q))
    for i, tt in enumerate(range(200, 350, 22)):                 # a rim of middling lumps over its top, writhing
        r = 17 + (hsh_(i, 1) % 7)
        u, v, q = wr(i, 6.0, 5.0, 3.5)
        B.append((160 + 112 * math.cos(math.radians(tt)) + (hsh_(i, 2) % 9) - 4 + u,
                  96 + 66 * math.sin(math.radians(tt)) + (hsh_(i, 3) % 7) - 3 + v, r + q, r - 2 + q))
    pods = [(180, 4, 0), (206, 4, 2), (238, 3, 1), (270, 3, 3), (302, 3, 0), (334, 4, 2), (0, 4, 1), (162, 3, 3), (18, 3, 2)]
    for i, (ang, n, ph) in enumerate(pods):
        reach = (0, 3, 5, 2)[(f + ph) % 4]
        a0 = math.radians(ang)
        x = 160 + 104 * math.cos(a0)
        y = 98 + 62 * math.sin(a0)
        if ang in (162, 18):                                      # the two low ones creep out along the floor
            y = 146
        r = 15.0
        curl = (1 if i % 2 else -1) * (4 + 12 * math.sin(t + ph * 1.6))
        for j in range(n):
            step = r * 0.8 + reach * (0.6 + 0.4 * j)
            x += step * math.cos(a0)
            y += step * math.sin(a0) * (0.55 if ang in (162, 18) else 1.0)
            r *= 0.8
            a0 += math.radians(curl)
            off = (2 if (i + j) % 2 else -2)                      # lumpy, not a tapered horn
            B.append((x - off * math.sin(a0), y + off * math.cos(a0), r + 1, r))
        B.append((x + r * 0.5 * math.cos(a0), y + r * 0.5 * math.sin(a0), r + 1.5, r + 1))   # a blunt knob at its end
    return B


def hsh_(x, y):
    return AZ.hsh(x, y, 9)


def azathoth_mass():
    return np.concatenate([mass_frame(f) for f in range(4)], axis=1)


def mass_stats(sheet):
    m = sheet[..., 3] > 0
    rgb = sheet[..., :3][m].astype(float)
    lum_ = rgb @ np.array([0.299, 0.587, 0.114])
    mx, mn = rgb.max(1), rgb.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    return dict(mean_luma=round(float(lum_.mean()), 1), max_luma=round(float(lum_.max()), 1),
                mean_saturation=round(float(sat.mean()), 2), opaque_share=round(float(m.mean()), 2))


# ------------------------------------------------------------------ his mindless amorphous dancers
# per frame: the soft blobs of the shape (x, y, rx, ry: visual radii, on the 26 x 26 frame), and its floor shadow
DANCE = [
    dict(e=[(13, 16, 8, 5), (9, 12, 4, 4), (16, 11, 4, 3), (19, 15, 2.5, 3)], sh=None),                     # slumped
    dict(e=[(13, 15, 4.5, 6), (12, 9, 3.5, 4), (15, 6, 2.5, 2.5), (13, 19, 6, 2), (9, 15, 2, 2)], sh=(13, 22, 5, 1)),  # stretched up
    dict(e=[(11, 11, 6, 4), (17, 13, 3, 4), (19, 17, 2.5, 2.5), (7, 14, 3, 2), (12, 7, 2, 2)], sh=(13, 22, 4, 1)),  # flopped over
    dict(e=[(13, 18, 8.5, 3), (9, 15, 3.5, 2.5), (17, 15, 4, 3), (5, 19, 2, 1.5), (20, 18, 1.8, 1.5)], sh=None),  # splat
]
D_BODY, D_BODY_D = (30, 20, 52), (20, 13, 36)       # void, a step lighter than the mass so it reads in front of it
D_RIM, D_RIM_HI = (74, 54, 128), (118, 90, 190)      # a dim violet rim, lighter on the lit top-left (never white)
DANCER_BOX = (3, 4, 22, 21)                         # the body stays inside these columns and rows: a 20 x 18 collider


def dancer(f):
    """One frame of props/azathoth-dancers.png (26 x 26): a mindless amorphous shape of void flopping about (slumped,
    stretched up off the floor, flopped over to one side, splatted wide), its outline changing every frame. No face, no
    eyes, no dots: dark violet with a dim violet rim and an ink edge."""
    W = H = 26
    a = np.zeros((H, W, 4), np.uint8)
    spec = DANCE[f]
    yy, xx = np.mgrid[0:H, 0:W]
    if spec["sh"]:
        x, y, rx, ry = spec["sh"]
        e = ((xx - x) / (rx + 0.5)) ** 2 + ((yy - y) / (ry + 0.5)) ** 2 <= 1
        a[e & ((xx + yy) % 2 == 0)] = (12, 10, 20, 255)
    m, _ = AZ.metaball((H, W), spec["e"], M=0)
    body = np.zeros_like(a)
    body[m] = (*D_BODY, 255)
    cy_ = (np.nonzero(m)[0].min() + np.nonzero(m)[0].max()) / 2
    body[m & (yy > cy_) & ((xx + yy) % 2 == 0)] = (*D_BODY_D, 255)
    body[m & (yy > cy_ + 2)] = (*D_BODY_D, 255)
    edge_in = m & AZ.grow(~m, False)
    body[edge_in] = (*D_RIM, 255)
    top = np.zeros_like(m); top[1:] = ~m[:-1]
    left = np.zeros_like(m); left[:, 1:] = ~m[:, :-1]
    body[edge_in & (top | left)] = (*D_RIM_HI, 255)
    body = outline(body)
    over(a, body, 0, 0)
    return a


def azathoth_dancers():
    return np.concatenate([dancer(f) for f in range(4)], axis=1)


def dancer_bounds():
    """Per frame, the body's columns and rows without the ink line (x0, y0, x1, y1), for the 20 x 18 collider check."""
    out = []
    for f in range(4):
        m, _ = AZ.metaball((26, 26), DANCE[f]["e"], M=0)
        ys, xs = np.nonzero(m)
        out.append([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
    return out


# ------------------------------------------------------------------ the drain: the ending, the god seeping back
DRAIN_S = (0.70, 0.44, 0.22, 0.06)             # per frame: how much of him is left
DRAIN_TURN = (30, 70, 120, 170)                # per frame: how far round his lumps have been drawn (degrees)
DRAIN_TO = (160, 146)                          # where he drains to: the rack's feet (just above MASS_FOOT)


def drain_frame(j):
    """One frame of props/azathoth-drain.png (320 x 180, the mass's frame and anchor): the mass's lumps (frame j of its
    writhe) drawn in towards the rack's feet and round them on a spiral, the outer ones further round than the inner,
    plus two thin spiral arms trailing in; each frame is a new drawing (nothing is turned): a smaller, darker heap,
    until in the last only a small puddle at the feet is left."""
    s, turn = DRAIN_S[j], math.radians(DRAIN_TURN[j])
    fx, fy = DRAIN_TO
    asp = 1.6                                   # (the heap is wider than tall: the spiral runs on that ellipse)
    out = []
    for (bx, by, rx, ry) in m_bulbs(j):
        u, v = bx - fx, (by - fy) * asp
        r, ang = math.hypot(u, v), math.atan2(v, u)
        ang += turn * (0.6 + 0.4 * min(1.0, r / 160))
        r *= s
        out.append((fx + r * math.cos(ang), fy + r * math.sin(ang) / asp, rx * s ** 0.85, ry * s ** 0.85))
    R = 150 * s + 12
    for arm in (0, math.pi):                    # two arms trailing in along the spiral
        for i in range(26):
            q = i / 25
            ang = arm + turn + 4.4 * q - 1.0
            r = R * (1.2 - q)
            sz = max(2.0, (7 - 4 * q) * (0.6 + s))
            out.append((fx + r * math.cos(ang), fy + r * math.sin(ang) / asp, sz + 1, sz))
    if j == len(DRAIN_S) - 1:                   # the last: a puddle at the feet and a few last drops
        out = [(fx, fy + 2, 12, 3), (fx - 10, fy + 3, 4, 2), (fx + 11, fy + 2, 3, 1.5), (fx - 22, fy - 1, 2, 1.5),
               (fx + 19, fy - 4, 1.5, 1.5)]
    return mass_frame(j, bulbs=out, centre=(fx, fy - 30 * s), scale=max(s, 0.12), bubbles=False)


def azathoth_drain():
    return np.concatenate([drain_frame(j) for j in range(4)], axis=1)


# ------------------------------------------------------------------ the husk: the scarred rack, for the ending
HUSK = (96, 112)                               # one frame, the boss sheet's cell: bottom centre on the same feet
SCAR, SCAR_HI = (72, 58, 50), (250, 244, 224)
SCORCH = (52, 42, 40)
RESIDUE, RESIDUE_HI = (58, 34, 92), (86, 54, 132)


def azathoth_husk():
    """props/azathoth-husk.png: Rack 0 standing again for the ending, scarred. The dozing cabinet (the lamp dim, the
    tape reels back behind the glass, the cables at its foot), with a sealed crack down the front where it split
    (a dark seam with a light filler ridge, three teal staples), scorch marks, a dented middle door, and dark violet
    residue left in the panel seams. Same cell and feet as boss-azathoth: the game draws it bottom-centred."""
    set_cell(*HUSK)
    P = AZ.pal(0)
    a = AZ.cabinet_frame(AZ.Cab("doze"), 0, shell=True, lamp="dim", leds="doze", ledk=1, spin=10, streak=0, _tag="husk")
    CW, G = Cell.W, Cell.GROUND
    xl, SD, FW = 10, 8, 54
    fx0, fx1 = xl + SD, xl + SD + FW - 1
    fc = (fx0 + fx1) // 2
    yb = G - 7
    y0 = yb - 82
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    solid = a[..., 3] > 0
    ink = solid & (a[..., :3] == np.array(INK)).all(-1)
    th = bayer(H, W)

    def paint(m, col):
        m = m & solid & ~ink
        a[m] = (*col, 255)
    # scorch marks: dithered soot round the window's corner, on the side, by the middle door, on the cap
    for (x, y, r) in ((fx1 - 6, y0 + 33, 11), (fx0 + 6, y0 + 58, 8), (xl + 4, y0 + 40, 8), (fc + 13, y0 + 4, 7)):
        d = np.hypot(xx - x, (yy - y) * 1.3) / r
        paint((d < 1) & (th < (1 - d) * 1.4), mix(P["body"], SCORCH, 0.3))
        paint((d < 0.7) & (th < (0.7 - d) * 1.5), mix(P["body"], SCORCH, 0.6))
    # a dent in the lower door: a dish, its upper-left wall in shadow, its lower-right wall catching the light,
    # and the door's lower right corner bent in
    dx_, dy_, rx, ry = fc + 11, y0 + 78, 8, 5
    e = ((xx - dx_) / rx) ** 2 + ((yy - dy_) / ry) ** 2
    inner = e <= 1
    paint(inner, mix(P["body"], P["sh"], 0.45))
    rimm = inner & (e > 0.35)
    paint(rimm & ((xx - dx_) / rx + (yy - dy_) / ry < -0.1), P["sh2"])
    paint(rimm & ((xx - dx_) / rx + (yy - dy_) / ry > 0.4), P["hi"])
    for i in range(5):
        paint((yy == yb - 2 - i) & (xx >= fx1 - 3 - (4 - i)) & (xx <= fx1 - 4), P["sh"])
        paint((yy == yb - 2 - i) & (xx == fx1 - 4 - (4 - i)), P["sh2"])
    # residue: dark violet in the panel seams, beading out below now and then
    for ys in (y0 + 24, y0 + 50, y0 + 66):
        for x in range(fx0 + 1, fx1):
            if a[ys, x, 3] and not ink[ys, x] and (x * 7 + ys) % 5 != 0:
                a[ys, x] = (*RESIDUE, 255)
                if AZ.hsh(x, ys, 31) % 9 == 0 and a[ys + 1, x, 3]:
                    a[ys + 1, x] = (*RESIDUE_HI, 255)
    for y in range(y0 + 2, yb):                 # and down the seam between the side and the front
        if a[y, fx0 - 1, 3] and not ink[y, fx0 - 1] and y % 3:
            a[y, fx0 - 1] = (*RESIDUE, 255)
    # the sealed crack: a zig-zag down the front from the cap to the lower door, the lamp left whole
    zig = (0, 1, 2, 3, 2, 1, 0, -1, -2, -1)
    lx, ly = fc, y0 + 12
    stp = []
    for y in range(y0 - 3, y0 + 68):
        x = fc - 1 + zig[(y - y0 + 40) // 2 % 10]
        if (x - lx) ** 2 + (y - ly) ** 2 <= 11 ** 2 or not a[y, x, 3] or ink[y, x]:
            continue
        glass = abs(int(a[y, x, 0]) - int(a[y, x, 2])) < 20 and a[y, x, 0] < 120
        a[y, x] = (*((120, 112, 122) if glass else SCAR), 255)
        if not glass and a[y, x + 1, 3] and not ink[y, x + 1]:
            a[y, x + 1] = (*SCAR_HI, 255)
        if not glass and a[y, x + 2, 3] and not ink[y, x + 2] and y % 4 == 0:
            a[y, x - 1] = (*RESIDUE, 255)
        if y in (y0 + 27, y0 + 52, y0 + 63):
            stp.append((x, y))
    for (x, y) in stp:                          # teal staples across it (B.U.D.D.Y.'s repair)
        a[y, x - 2:x + 4] = (*AZ.BR, 255)
        a[y - 1, x - 2:x + 4] = (*AZ.BR_HI, 255)
        a[y - 1:y + 1, x - 3] = (*INK, 255)
        a[y - 1:y + 1, x + 4] = (*INK, 255)
    return a
# ------------------------------------------------------------------ the burst: three stills for the phase change
BURST = 140
BURST_FOOT = (70, 119)             # the rack's feet in the frame (object_layer.gd draws it at 0.85 of its height)


def puff(a, blobs, ox, oy, fade=0.0, seed=4):
    """A puff of starry void on a canvas (no margin): the ellipses filled like the mass, ink edged; `fade` > 0
    thins it with the ordered dither (it is clearing)."""
    m, fld = AZ.metaball(a.shape, blobs, M=0)            # (2nd pass: the mass's own near-black violet, not starry goo)
    lyr = np.zeros_like(a)
    AZ.god_paint(lyr, m, fld, a.shape[0] + 60, seed=seed, ox=ox, oy=oy, rim=not fade)
    if fade:                                                    # thinned after the fill, so it stays the void's colours
        lyr[bayer(*m.shape) < fade] = 0
    else:
        lyr = outline(lyr)
    over(a, lyr, 0, 0)
    return m


def debris(a, pieces, P):
    """Bits of the blown front panel, drawn square (nothing turned)."""
    lyr = np.zeros_like(a)
    for (x, y, w_, h_) in pieces:
        lyr[y:y + h_, x:x + w_] = (*P["body"], 255)
        lyr[y, x:x + w_] = (*P["hi"], 255)
        lyr[y + h_ - 1, x:x + w_] = (*P["sh"], 255)
    over(a, outline(lyr), 0, 0)


def rays(a, cx, cy, r0, r1, step=30, col=(236, 226, 255)):
    for t in range(0, 360, step):
        for rr in range(r0, r1):
            x, y = int(round(cx + rr * math.cos(math.radians(t)))), int(round(cy + rr * math.sin(math.radians(t))))
            if 0 <= x < a.shape[1] and 0 <= y < a.shape[0]:
                a[y, x] = (*((255, 255, 255) if rr < r0 + 2 else col), 255)


def crack(a, pts, glow=(154, 107, 255), core=(240, 232, 255)):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0)) + 1
        for i in range(n + 1):
            x, y = int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))
            a[y, x] = (*core, 255)
            for u, v in ((1, 0), (0, 1)):
                if a[y + v, x + u, :3].tolist() != list(core):
                    a[y + v, x + u] = (*glow, 255)


def azathoth_burst():
    """props/azathoth-burst.png: 3 frames of 140 x 140 flashed at the phase change, over the rack. 1: the dozing rack
    cracks, violet light out of the cracks and seams; 2: it splits, the front blows out, a puff of starry void bursts
    from it with bits of the panel; 3: the puff spreads and thins over the burst rack, the bits falling."""
    set_cell(96, 112)
    P = AZ.pal(0)
    cab = AZ.cabinet_frame(AZ.Cab("doze"), 0, shell=True, lamp="flare", leds="all", vents=2, dx=1, spin=40, streak=2,
                           no_whip=True, _tag="burst1")
    split = AZ.burst_frame(AZ.Burst("awake"), 0, split=10, swell=3, ph=2, pops=["top", "left", "right", "belly"],
                           _tag="burst2")
    after = AZ.burst_frame(AZ.Burst("awake"), 0, ph=4, swell=1, _tag="burst3")
    ox, oy = BURST_FOOT[0] - 48, BURST_FOOT[1] - 112       # the cell's bottom-centre on the rack's feet
    fc, y0 = ox + 44, oy + 21                              # (the cabinet's front middle and its top row, in the frame)
    M0 = Cell.M
    frames = []
    try:
        Cell.M = 0
        # 1: it cracks
        a = np.zeros((BURST, BURST, 4), np.uint8)
        over(a, cab, ox + 1, oy)
        crack(a, [(fc + 1, y0 + 30), (fc - 3, y0 + 36), (fc + 2, y0 + 42), (fc - 4, y0 + 50), (fc + 1, y0 + 57), (fc - 2, y0 + 64)])
        crack(a, [(fc - 3, y0 + 36), (fc - 12, y0 + 40), (fc - 18, y0 + 38)])
        crack(a, [(fc + 2, y0 + 42), (fc + 12, y0 + 46), (fc + 20, y0 + 44)])
        crack(a, [(fc + 1, y0 + 29), (fc + 4, y0 + 26), (fc + 12, y0 + 25)])
        for (x, y, n) in ((fc - 30, y0 + 25, 4), (fc + 31, y0 + 25, 4), (fc - 30, y0 + 50, 3), (fc + 31, y0 + 66, 3),
                          (fc + 2, y0 - 6, 4)):
            for i in range(n):                                  # light leaking out of the seams
                xx_ = x - i if x < fc - 10 else (x + i if x > fc + 10 else x)
                yy_ = y if abs(x - fc) > 10 else y - i
                a[yy_, xx_] = (*((240, 232, 255) if i == 0 else (154, 107, 255)), 255)
        puff(a, [(fc + 2, y0 - 9, 4, 3), (fc + 6, y0 - 12, 2, 2)], fc, y0)
        frames.append(a)
        # 2: it splits; a puff of starry void bursts out of the front
        a = np.zeros((BURST, BURST, 4), np.uint8)
        over(a, split, ox, oy)
        cx, cy = fc + 5, y0 + 44
        blobs = [(cx, cy, 30, 24), (cx - 30, cy - 6, 14, 12), (cx + 32, cy - 4, 15, 12), (cx - 14, cy - 28, 16, 12),
                 (cx + 16, cy - 30, 15, 12), (cx + 1, cy - 44, 12, 9), (cx - 40, cy + 14, 9, 8), (cx + 42, cy + 16, 10, 8),
                 (cx - 26, cy + 26, 12, 9), (cx + 26, cy + 28, 12, 9)]
        rays(a, cx, cy, 52, 60, step=30)
        m = puff(a, blobs, cx, cy)
        lyr = np.zeros_like(a)
        for (bx, by, r) in ((cx - 12, cy - 6, 4), (cx + 14, cy + 6, 5), (cx + 2, cy - 26, 3), (cx - 26, cy + 18, 3),
                            (cx + 30, cy - 10, 3), (cx - 4, cy + 14, 2)):
            AZ.bubble(lyr, bx, by, r, col=AZ.G_BUB, hi=AZ.G_BUB_HI)
        over(a, lyr, 0, 0)
        debris(a, [(cx - 56, cy - 26, 7, 4), (cx + 50, cy - 30, 6, 5), (cx - 50, cy + 24, 5, 3), (cx + 48, cy + 20, 8, 4),
                   (cx - 8, cy - 62, 6, 3), (cx + 22, cy - 56, 4, 4)], P)
        frames.append(a)
        # 3: the puff spreads and thins; the bits fall; the god's mass stands in the burst rack
        a = np.zeros((BURST, BURST, 4), np.uint8)
        over(a, after, ox, oy)
        ring_ = [(cx + int(round(54 * math.cos(math.radians(t)))), cy - 4 + int(round(42 * math.sin(math.radians(t)))),
                  11 - (t % 90 == 0) * 2, 8) for t in range(0, 360, 30) if not 225 < t < 315]   # (none on the crack)
        puff(a, ring_, cx, cy, fade=0.45)
        puff(a, [(x, y, 6, 4) for (x, y, _, _) in ring_[1::3]], cx, cy)
        debris(a, [(cx - 62, cy - 4, 7, 4), (cx + 56, cy - 10, 6, 5), (cx - 56, cy + 42, 5, 3), (cx + 54, cy + 46, 8, 4),
                   (cx - 10, cy - 50, 6, 3), (cx + 26, cy - 40, 4, 4)], P)
        for (x, y) in ((cx - 44, cy - 34), (cx + 46, cy - 32), (cx - 2, cy - 60), (cx + 58, cy + 30), (cx - 60, cy + 22)):
            a[y, x] = (*M_STAR_HI, 255)
            for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a[y + v, x + u] = (*M_STAR, 255)
        frames.append(a)
    finally:
        Cell.M = M0
    for fr in frames:                                           # nothing may touch the frame's edge
        fr[0] = 0; fr[-1] = 0; fr[:, 0] = 0; fr[:, -1] = 0
    return np.concatenate(frames, axis=1)


# ================================================================== projectiles (v13's palette and drawer)
SHOTS = {
    "note": """
....kkk..
....kpwk.
....kpkwk
....kpk.k
..kkkpk..
.kpwwpk..
kpwwppk..
kppppk...
.kkkk....""",
    "packet": """
kkkkkkkk
kppppplk
kpwwwwpk
kpwkkwpk
kpwkkwpk
kpwwwwpk
klpppppk
kkkkkkkk""",
    "bigdiamond": """
......k......
.....kpk.....
....kpppk....
...kplkppk...
..kplkwkppk..
.kplkwwwkppk.
kplkwwwwwkppk
.kppkwwwkppk.
..kppkwkppk..
...kppkppk...
....kpppk....
.....kpk.....
......k......""",
    "eqbar": """
.kkkk.
kwwwwk
kppppk
kkkkkk
kppppk
kllllk
kkkkkk
kppppk
kllllk
kkkkkk
kppppk
kllllk
kppppk
.kkkk.""",
    "static": """
...k.....
..kpk..k.
..kpwkkpk
.kkpwwpk.
kppwwwk..
.kkwwwpkk
.kpkwppk.
kpk.kpk..
.k...k...""",
}


def shots():
    spec = importlib.util.spec_from_file_location("p13", B.REPO / "art" / "projectiles-v13" / "build.py")
    P13 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P13)
    out = {}
    for name, art in SHOTS.items():
        im = P13.draw(art)
        out[name] = im
        im.save(B.THEME / "projectiles" / f"e-{name}.png")
    return out


# ================================================================== main
SHEETS = [("de-piper", (32, 56), "piper"), ("de-autopiper", (32, 32), "drone"), ("de-caller", (44, 64), "caller")]


def main():
    AZ.install()
    install_heads()
    B.THINGS.update(notepuff=t_notepuff, chime=t_chime, receiver=t_receiver)
    B.FX.update({"notepuff", "chime"})
    CALLER_CH = Char(name="caller", neck=34, hip=48, skirt=1, ws=6, ww=6, wh=7, leg=12, leg_w=3, arm=11,
                     top=SHIRT, top_sh=SHIRT_SH, top_hi=SHIRT_HI, sleeve=SHIRT, cuff=SHIRT_HI,
                     pants=(92, 92, 110), pants_sh=(66, 66, 82), shoe=(74, 62, 72), shoe_sh=(58, 48, 58),
                     shoe_hi=(120, 104, 116), sole=C_SOLE, shoe_h=3, shoe_len=5, detail=caller_detail,
                     arms=w(a=w(h=(-1, -2), el="down", z=74), b=w(h=(5, 10), el="fwd", z=69)))
    meta = {}
    for base, cell, kind in SHEETS:
        set_cell(*cell)
        if kind == "piper":
            ch, rows = Mach("piper", piper_frame), piper_rows()
        elif kind == "drone":
            ch, rows = Mach("drone", drone_frame), drone_rows()
        else:
            ch, rows = CALLER_CH, caller_rows(CALLER_CH)
        for st in (0, 3):
            anchors = {}
            sh = make_sheet(base, cell, NROWS, st, ch, rows, anchors)
            info = dict(size=[sh.shape[1], sh.shape[0]], cell=list(cell), aim=anchors)
            if kind == "caller":
                steps, run = stride_of(sh, cell, C_SOLE)
                info["stride_measured"] = dict(walk=steps, run=run)
                sh = R.finish(sh, st, cell)
                sh = ghost(sh)
            elif st == 3:
                sh = R.finish(sh, st, cell)
            sh = AZ.clear_edges(sh, cell)
            name = base + ("-c3" if st else "")
            B.save(sh, B.THEME / "anim" / f"{name}.png")
            CW, CH = cell
            strip_row = 1 if kind == "caller" else 0           # the plain strip: the caller's walk, the others' idle
            strip = sh[strip_row * CH:(strip_row + 1) * CH, 0:4 * CW]
            B.save(strip, B.THEME / "characters" / f"{name}.png")
            info["glow_px"] = int(is_glow(sh).sum())
            meta[name] = info
    B.save(kpi_tiles(), B.THEME / "props" / "kpi-tile.png")
    B.save(power_switch(), B.THEME / "props" / "power-switch.png")
    B.save(icon(), B.THEME / "props" / "icon-power-button.png")
    ms = azathoth_mass()                                    # (lore §22) the god himself, his dancers, the burst
    B.save(ms, B.THEME / "props" / "azathoth-mass.png")
    B.save(azathoth_dancers(), B.THEME / "props" / "azathoth-dancers.png")
    B.save(azathoth_burst(), B.THEME / "props" / "azathoth-burst.png")
    dr = azathoth_drain()
    B.save(dr, B.THEME / "props" / "azathoth-drain.png")
    hk = azathoth_husk()
    B.save(hk, B.THEME / "props" / "azathoth-husk.png")
    meta["azathoth_mass"] = dict(size=[ms.shape[1], ms.shape[0]], frames=4, frame=[MASS_W, MASS_H], foot=list(MASS_FOOT),
                                 **mass_stats(ms))
    meta["azathoth_dancers"] = dict(frames=4, frame=[26, 26], body_bounds=dancer_bounds(), box=list(DANCER_BOX))
    meta["azathoth_drain"] = dict(size=[dr.shape[1], dr.shape[0]], frames=4, frame=[MASS_W, MASS_H], foot=list(MASS_FOOT),
                                  opaque_px=[int((dr[:, f * MASS_W:(f + 1) * MASS_W, 3] > 0).sum()) for f in range(4)])
    meta["azathoth_husk"] = dict(size=[hk.shape[1], hk.shape[0]], foot=[HUSK[0] // 2, HUSK[1] - 2],
                                 note="bottom-centre anchored like boss-azathoth's cells (feet 2 px above the bottom)")
    meta["azathoth_burst"] = dict(frames=3, frame=[BURST, BURST], foot=list(BURST_FOOT))
    sh_ = shots()
    meta["projectiles"] = {f"e-{k}": list(v.size) for k, v in sh_.items()}
    for wn in WARN:
        print("  !", wn)
    print(json.dumps(meta, indent=1))
    if len(sys.argv) > 1:                            # (a path: the run's numbers for azathoth_check.py)
        Path(sys.argv[1]).write_text(json.dumps(meta, indent=1) + "\n")
    return meta


if __name__ == "__main__":
    main()
