"""The R&D floor's two machines (art/v017/rnd.py): the Prototype and B.U.D.D.Y. 2.0.

Drawn the printer's way (build.py `printer_frame`): parts posed, never sheared. A machine's pose is
a set of numbers (how high it hops, how far its column leans, how much its gas lift is pressed,
where its arms reach, how its screen tilts), and each part is drawn from them as a shape of its
own with its own ink outline. Possessed eyes: the game's teal, on the screen only.
"""
import math

import numpy as np
from PIL import Image

import build as B
globals().update({k: v for k, v in vars(B).items() if not k.startswith("__")})


class Machine:
    def __init__(self, name, fn, **kw):
        self.name, self.fn = name, fn
        self.__dict__.update(kw)

    def frame(self, stage=0, **p):
        return self.fn(self, stage, **p)


def part():
    return blank()


def line(a, p0, p1, wd, col):
    thick(a, p0, p1, wd, col)


def screen_eyes(a, x0, y0, sw, sh, eyes, stage, ew=3, gap=None, mouth_col=(214, 222, 236), crooked=0, ring=False, keep=False):
    """A face of light on a dark screen whose top-left is (x0, y0): two eyes (or a void with many
    on stage 3) and a short mouth. Eyes: glow, angry, wide, shut, flare, dark (off: freed)."""
    teal, mint, off = TEAL, (226, 255, 250), (84, 92, 116)
    gap = gap if gap is not None else max(2, sw - 2 * ew - 4)
    ex = [x0 + (sw - (2 * ew + gap)) // 2, x0 + (sw - (2 * ew + gap)) // 2 + ew + gap]
    ey = y0 + max(1, sh // 3 - 1)
    if stage == 3 and eyes != "dark" and keep:
        # (R&D floor) the face kept on stage 3: its own expressive eyes and mouth on a violet void, a third eye
        rect(a, x0, y0, x0 + sw - 1, y0 + sh - 1, (52, 36, 110))
        for k in range(sw * sh // 9):
            px(a, x0 + (k * 7 + 3) % sw, y0 + (k * 5 + 1) % sh, (34, 24, 72))
        screen_eyes(a, x0, y0, sw, sh, eyes, 0, ew, gap, mouth_col, crooked, ring)
        for q in range(sw):                                  # (the face's dark cut-outs take the void's colour)
            for v in range(sh):
                if tuple(a[y0 + v + Cell.M, x0 + q + Cell.M, :3]) == PR_SCREEN:
                    a[y0 + v + Cell.M, x0 + q + Cell.M, :3] = (52, 36, 110)
        u, v = x0 + sw // 2 - 1, y0
        if eyes == "shut":
            rect(a, u, v + 1, u + 1, v + 1, (90, 70, 140))
        else:
            rect(a, u, v, u + 1, v + 1, TEAL); px(a, u, v, (226, 255, 250))
        return
    if stage == 3 and eyes != "dark":
        rect(a, x0, y0, x0 + sw - 1, y0 + sh - 1, (52, 36, 110))
        for k in range(sw * sh // 9):
            u, v = (k * 7 + 3) % sw, (k * 5 + 1) % sh
            px(a, x0 + u, y0 + v, (34, 24, 72))
        pts = [(ex[0], ey), (ex[1], ey), (x0 + sw // 2 - 1, ey + 3)] + ([(x0 + 1, y0 + sh - 3), (x0 + sw - 3, y0 + sh - 3)] if sw > 10 else [])
        for i, (u, v) in enumerate(pts):
            if eyes == "shut":
                rect(a, u, v + 1, u + 1, v + 1, (52, 40, 86))
            elif eyes in ("flare", "wide"):
                rect(a, u - 1, v - 1, u + 2, v + 2, teal); rect(a, u, v, u + 1, v + 1, (255, 255, 255) if eyes == "flare" else mint)
            else:
                rect(a, u, v, u + 1, v + 1, teal); px(a, u, v, mint)
        return
    for i, u in enumerate(ex):
        v = ey + (crooked if i == 1 else 0)
        if eyes == "dark":
            rect(a, u + 1, v + 1, u + ew - 2 if ew > 2 else u + 1, v + 1, off)
        elif eyes == "shut":
            rect(a, u, v + 1, u + ew - 1, v + 1, off)
        elif eyes == "flare":
            rect(a, u - 1, v - 1, u + ew, v + ew, teal); rect(a, u, v, u + ew - 1, v + ew - 1, (255, 255, 255))
        elif eyes == "wide":
            rect(a, u, v - 1, u + ew - 1, v + ew - 1, teal); px(a, u + 1, v, mint)
        elif ring and i == 1:                                  # (B.U.D.D.Y. cracked) a loading ring in place of one eye
            for k, (du, dv) in enumerate(((1, -1), (2, -1), (3, 0), (3, 1), (2, 2), (1, 2), (0, 1), (0, 0))):
                px(a, u + du, v + dv, teal if k < 5 else (64, 70, 110))
            px(a, u + 1, v - 1, mint)
        else:
            rect(a, u, v, u + ew - 1, v + ew - 1, teal); px(a, u + ew - 2, v + 1, mint)
            if eyes == "angry":                                # a scowl: the inner top corner cut
                cu = u + ew - 1 if i == 0 else u
                px(a, cu, v, PR_SCREEN if stage < 3 else (52, 36, 110))
    if stage < 3:
        my = ey + ew + 1
        mc = mouth_col if eyes != "dark" else off
        mw = max(3, sw // 3)
        mx = x0 + (sw - mw) // 2
        for k in range(mw):
            dv = 1 if 0 < k < mw - 1 else 0
            if crooked:
                dv += (k * crooked) // mw
            px(a, mx + k, my + dv, mc)
        if eyes in ("wide", "flare"):
            rect(a, mx + 1, my, mx + mw - 2, my + 1, PR_DARK)


# ================================================================== the Prototype
P_LEG, P_LEG_HI = (56, 58, 78), (96, 100, 126)
P_COL, P_COL_HI, P_COL_SH = (190, 198, 216), (240, 244, 250), (120, 128, 150)
P_SLEEVE = (40, 40, 56)
P_SEAT, P_SEAT_HI, P_SEAT_SH = (64, 86, 150), (104, 128, 196), (44, 58, 108)
P_BEZEL, P_BEZEL_HI, P_BEZEL_SH = (200, 196, 182), (236, 232, 220), (146, 140, 128)
P_TAPE, P_TAPE_SH = (178, 184, 198), (128, 134, 152)
P_CLAMP, P_CLAMP_SH = (226, 84, 70), (160, 50, 48)
P_STICKER = (255, 212, 72)


def caster(a, X, yb, roll, dark, blur=False):
    """A caster seen from the side, its bottom on row yb: a wheel 4 x 3 with a hub glint that moves
    round as it rolls (`roll` quarter turns); `blur`: spinning in place, a smear of grey."""
    base = (74, 78, 102) if dark else (110, 116, 146)
    rect(a, X - 2, yb - 2, X + 1, yb, base)
    rect(a, X - 1, yb - 3, X, yb - 3, base)
    if blur:
        rect(a, X - 2, yb - 1, X + 1, yb - 1, (190, 196, 214))
        return
    hx, hy = ((-1, -2), (0, -2), (0, 0), (-1, 0))[roll % 4]
    px(a, X + hx, yb + hy, (236, 240, 250))


def proto_frame(m, stage=0, **p):
    g = p.get
    CW, G = Cell.W, Cell.GROUND
    eyes = g("eyes", "glow")
    if eyes == "plain":
        eyes = "dark"
    st = 0 if eyes == "dark" else stage
    front = g("front", False)
    cx = CW // 2 - 1 + g("dx", 0)
    hop = g("hop", 0)
    squash = g("squash", 0) + g("drop", 0) * -1             # (make_sheet's in-breath: drop -1 lifts the top a pixel)
    lean = g("lean", 0)
    roll = g("roll", 0)
    lift = g("lift", ())                                     # casters off the floor ("l", "r": the back or the front ones)
    layers = []

    # the five-star base: four legs seen, a hub, casters (the fifth leg behind the hub)
    hub = (cx, G - 6 - hop)
    base = part()
    offs = (-11, -5, 5, 11) if not front else (-10, -4, 4, 10)
    cast = part()
    for i, o in enumerate(offs):
        up = hop + (2 if ("l" in lift and o < 0) or ("r" in lift and o > 0) else 0)
        X = cx + o
        line(base, hub, (X, G - 4 - up), 2, P_LEG if abs(o) > 6 else P_LEG_HI)
        caster(cast, X, G - up, roll + i, abs(o) < 6, g("spin", False))
    rect(base, hub[0] - 2, hub[1] - 1, hub[0] + 2, hub[1] + 1, P_LEG)
    layers += [(10, outline(cast)), (12, outline(base))]

    # the gas-lift column: a black sleeve and a chrome rod with a band of duct tape; it leans by
    # where its top is (drawn from the hub to there, two straight bars)
    colh = 12 - squash
    top = (hub[0] + lean, hub[1] - colh)
    col = part()
    sl = (hub[0] + lean * 0.35, hub[1] - 5)
    line(col, (hub[0], hub[1] - 1), sl, 4, P_SLEEVE)
    line(col, sl, top, 3, P_COL)
    line(col, (sl[0] - 1, sl[1] - 1), (top[0] - 1, top[1]), 1, P_COL_HI)
    tb = (sl[0] + (top[0] - sl[0]) * 0.5, sl[1] + (top[1] - sl[1]) * 0.5)
    rect(col, tb[0] - 2, tb[1] - 1, tb[0] + 2, tb[1], P_TAPE)
    px(col, tb[0] + 2, tb[1], P_TAPE_SH)
    layers.append((20, outline(col)))

    # the seat pan: the body, a cushion of fabric on a shell
    sx, sy = int(round(top[0])), int(round(top[1]))
    seat = part()
    hw = 10 if not front else 8
    rect(seat, sx - hw, sy - 4, sx + hw, sy, P_SEAT)
    rect(seat, sx - hw + 1, sy - 5, sx + hw - 1, sy - 5, P_SEAT)
    rect(seat, sx - hw, sy - 4, sx + hw - 4, sy - 4, P_SEAT_HI)
    rect(seat, sx - hw, sy, sx + hw, sy, P_SEAT_SH)
    rect(seat, sx + hw - 2, sy - 3, sx + hw, sy - 1, P_SEAT_SH)
    for k in range(-hw + 3, hw - 2, 5):                     # stitched seams
        px(seat, sx + k, sy - 2, P_SEAT_SH)
    rect(seat, sx - 3, sy - 4, sx - 2, sy, P_TAPE)            # a strip of duct tape over a tear
    px(seat, sx - 2, sy, P_TAPE_SH)
    layers.append((30, outline(seat)))

    # the monitor, on a short post from the back of the seat; `jolt` knocks it off true by a pixel or two
    jx, jy = g("jolt", (0, 0))
    mw, mh = (19, 15) if not front else (17, 15)
    mx0 = sx - mw // 2 - (1 if not front else 0) + jx
    my1 = sy - 7 + jy
    my0 = my1 - mh + 1
    post = part()
    rect(post, sx - 4 + jx // 2, my1, sx - 2 + jx // 2, sy - 5, P_LEG)
    layers.append((28, outline(post)))
    mon = part()
    side = 0 if front else 3
    rect(mon, mx0, my0, mx0 + mw - 1, my1, P_BEZEL)
    rect(mon, mx0, my0, mx0 + mw - 1 - side, my0, P_BEZEL_HI)
    rect(mon, mx0, my0, mx0, my1, P_BEZEL_HI)
    if side:
        rect(mon, mx0 + mw - side, my0 + 1, mx0 + mw - 1, my1, P_BEZEL_SH)       # its depth: the side of the case
        rect(mon, mx0 + mw - side, my0, mx0 + mw - 2, my0, P_BEZEL)
    rect(mon, mx0, my1, mx0 + mw - 1, my1, P_BEZEL_SH)
    sw_, sh_ = mw - side - 4, mh - 5
    scx, scy = mx0 + 2, my0 + 2
    rect(mon, scx, scy, scx + sw_ - 1, scy + sh_ - 1, PR_SCREEN)
    screen_eyes(mon, scx, scy, sw_, sh_, eyes, st, ew=3, keep=True)
    if eyes != "dark":
        px(mon, mx0 + mw - side - 3, my1 - 1, (120, 244, 110) if g("led", "on") == "on" else (255, 84, 84))
    # the sticker (a pictogram: a small rocket on a yellow square, no letters) and a strip of tape over a corner
    stx, sty = mx0 + 1, my1 - 3
    rect(mon, stx, sty - 2, stx + 3, sty + 1, P_STICKER)
    px(mon, stx + 2, sty - 1, (226, 56, 66)); px(mon, stx + 1, sty, (226, 56, 66)); px(mon, stx + 2, sty, (64, 96, 200))
    for k in range(4):
        px(mon, mx0 + mw - side - 1 - k, my0 + k, P_TAPE)
        px(mon, mx0 + mw - side - 2 - k, my0 + k, P_TAPE_SH if k % 2 else P_TAPE)
    if st >= 2:                                              # cables hanging out from under the seat
        for k, u in enumerate((-7, -3, 2, 6)):
            ln = 5 + (k * 3) % 4
            cc = ((60, 160, 150), TEAL) if k % 2 == 0 else ((104, 72, 204), VIOLET)
            for i in range(ln):
                uu = sx + u + int(round(math.sin(i * 0.8 + k) * 1.2))
                px(seat, uu, sy + 1 + i, cc[1] if i == ln - 1 else cc[0])
        layers[-1] = (30, outline(seat))
    layers.append((40, outline(mon)))
    LAST["head_bottom"] = my1

    # the clamp arms: two short bars from the seat's sides, each ending in a C-clamp
    hands = {}
    arms = g("arms", {})
    defaults = dict(a=(-9, 2), b=(9, 1))
    for key, shx, z in (("a", -hw + 2, 45), ("b", hw - 3, 25)):
        hx, hy = arms.get(key, defaults[key])
        S = (sx + shx, sy - 3)
        H = (sx + hx, sy + hy)
        el = two_bone(S, H, 4.2, (0, 1) if key == "a" else (0, 1))
        arm = part()
        line(arm, S, el, 2, P_LEG_HI if key == "a" else P_LEG)
        line(arm, el, H, 2, P_LEG_HI if key == "a" else P_LEG)
        X, Y = int(round(H[0])), int(round(H[1]))
        open_ = g("open", False)
        rect(arm, X - 1, Y - 2, X + 1, Y - 2, P_CLAMP)
        rect(arm, X - 1, Y + 1 + open_, X + 1, Y + 1 + open_, P_CLAMP)
        rect(arm, X + (1 if hx >= 0 else -1), Y - 2, X + (1 if hx >= 0 else -1), Y + 1 + open_, P_CLAMP_SH)
        layers.append((z, outline(arm)))
        hands[key] = (X, Y)
    LAST["hands"] = hands
    LAST["grip"] = hands["b"]

    out = blank()
    core = np.zeros(out.shape[:2], bool)
    for z, lyr in sorted(layers, key=lambda q: q[0]):
        over(out, lyr)
        if z != 10:
            core |= lyr[..., 3] > 0
    for th in g("things", []):
        lyr = THINGS[th["kind"]](cx + th["x"], G + th["y"], **th["kw"])
        over(out, lyr)
    contour(out, core, g("tell", None))
    return fit(out, f"prototype-c{stage} {p.get('_tag', '?')}")


M_ = Cell.M
PT = lambda kind, x=0, y=0, z=80, **kw: dict(kind=kind, x=x, y=y, z=z, kw=kw)
DUSTP = lambda *pts: PT("puffs", 0, 0, pts=pts, col=(176, 182, 204))
LINESP = lambda pts, col=(226, 232, 246): PT("lines", 0, 0, pts=pts, col=col)


def prototype_rows():
    spin = lambda k=0: LINESP(((-15 - k, -3, 3, False), (-3, -6, 2, False), (8, -6, 2, False), (14 + k, -3, 3, False)),
                              col=(255, 244, 170))
    skid = lambda k=0: DUSTP((-16 - k, -2, 2), (-19 - k, -4, 1), (-13 - k, -5, 1), (15 + k, -2, 1))
    speed = lambda y=-30: LINESP(((-21, y, 4, False), (-19, y + 8, 5, False), (-21, y + 16, 3, False)))
    rows = dict(
        # idle: it hums on its spring, the screen blinks, a clamp snaps open and shut
        idle=[w(), w(squash=-1), w(eyes="shut", arms=w(a=(-11, -2)), open=True), w(jolt=(1, 0), arms=w(b=(10, -3)), led="off")],
        # it rolls: the casters a quarter turn a frame, the column swaying over them, the screen a beat behind
        walk=[w(roll=0, lean=1, jolt=(0, 1), arms=w(a=(-10, 3), b=(8, 0))),
              w(roll=1, lean=1, hop=1, arms=w(a=(-9, 2), b=(9, 1))),
              w(roll=2, lean=2, squash=1, jolt=(0, 1), arms=w(a=(-8, 1), b=(10, 2)), things=[DUSTP((-12, -1, 1), (-14, -3, 1))]),
              w(roll=3, lean=1, jolt=(0, 1), arms=w(a=(-8, 1), b=(10, 2))),
              w(roll=0, lean=1, hop=1, arms=w(a=(-9, 2), b=(9, 1))),
              w(roll=1, lean=2, squash=1, jolt=(0, 1), arms=w(a=(-10, 3), b=(8, 0)), things=[DUSTP((-12, -1, 1), (-14, -3, 1))])],
        # the dash: the wheels spin in place with a squeal, it sits back, then leans hard into it
        windup=[w(spin=True, lean=-1, squash=1, arms=w(a=(-11, 0), b=(7, -2)), things=[spin(), skid()]),
                w(spin=True, lean=-2, squash=2, eyes="angry", arms=w(a=(-12, -2), b=(6, -4)), things=[spin(1), skid(1)]),
                w(tell="body", spin=True, lean=4, squash=2, jolt=(2, 1), eyes="angry", lift="l",
                  arms=w(a=(-12, 3), b=(12, 3)), things=[spin(2), skid(2), DUSTP((-20, -6, 2), (-22, -2, 2))])],
        attack=[w(lean=6, dx=4, squash=1, jolt=(3, 1), eyes="angry", lift="l", roll=2,
                  arms=w(a=(-12, 0), b=(-6, -3)), things=[speed(), speed(-14)]),
                w(lean=5, dx=4, squash=2, jolt=(4, 2), eyes="wide", lift="l", roll=3, arms=w(a=(-12, 4), b=(12, 5)),
                  things=[PT("stars", 20, -30, pts=((0, 0),), col=(255, 255, 255))]),
                w(lean=3, dx=2, squash=3, jolt=(2, 3), eyes="shut", led="red", arms=w(a=(-9, 6), b=(9, 6)),
                  things=[PT("swirl", 2, -46)])],
        hit=[w(lean=-3, dx=-3, jolt=(-2, 0), eyes="shut", led="red", lift="r", arms=w(a=(-12, -4), b=(12, -3)),
               things=[LINESP(((13, -30, 4, False), (15, -25, 5, False), (13, -20, 3, False)))]),
             w(lean=-1, dx=-1, jolt=(-1, 0), eyes="shut", arms=w(a=(-10, 0), b=(10, 0)))],
        surprised=[w(hop=3, dx=-2, squash=-2, eyes="wide", arms=w(a=(-11, -6), b=(11, -6)), open=True,
                     things=[LINESP(((-14, -46, 2, True), (13, -48, 2, True)), col=(255, 244, 170))]),
                   w(lean=-2, dx=-2, squash=1, eyes="wide", arms=w(a=(-11, -1), b=(10, -1))),
                   w(squash=3, jolt=(1, 2), eyes="shut", led="off", arms=w(a=(-8, 7), b=(8, 7)), things=[PT("swirl", 0, -46)]),
                   w(squash=-3, eyes="wide", arms=w(a=(-11, 0), b=(11, 0))),
                   w(squash=-2, hop=1, eyes="flare", led="red", arms=w(a=(-13, -6), b=(13, -6)), open=True,
                     things=[PT("zaps", 0, -28), LINESP(((-18, -36, 3, False), (16, -38, 3, False), (0, -52, 3, True)), col=(255, 255, 255))])],
        # the slam: it squats on its gas lift, springs up, casters dangling, and lands with its screen jolting
        windup_b=[w(squash=3, arms=w(a=(-10, -3), b=(9, -4))),
                  w(squash=-3, hop=2, arms=w(a=(-10, -6), b=(10, -7)), eyes="angry"),
                  w(tell="body", squash=-4, hop=6, arms=w(a=(-11, -9), b=(11, -9)), eyes="angry", open=True,
                    things=[DUSTP((-13, -2, 2), (-16, -4, 1), (12, -2, 2), (15, -4, 1))])],
        attack_b=[w(squash=5, jolt=(0, 3), eyes="wide", arms=w(a=(-12, 5), b=(12, 5)),
                    things=[LINESP(((-20, -1, 4, False), (16, -1, 4, False), (-18, -5, 3, False), (15, -6, 3, False),
                                    (-6, -40, 3, True), (5, -41, 3, True))),
                            DUSTP((-15, -3, 2), (-18, -5, 2), (13, -3, 2), (17, -6, 1), (-11, -6, 1))]),
                  w(squash=-1, hop=1, jolt=(1, -2), eyes="shut", arms=w(a=(-11, -3), b=(10, -4))),
                  w(squash=4, jolt=(-1, 2), eyes="shut", led="red", arms=w(a=(-8, 7), b=(8, 7)), things=[PT("swirl", 0, -44)])],
        run=[w(lean=5, dx=3, squash=1, roll=0, jolt=(2, 1), eyes="angry", lift="l", arms=w(a=(-12, 1), b=(-7, -2)),
               things=[speed(-32), DUSTP((-16, -1, 2), (-19, -3, 1))]),
             w(lean=5, dx=4, squash=0, hop=1, roll=2, jolt=(2, 0), eyes="angry", arms=w(a=(-12, -1), b=(-7, -4)), things=[speed(-29)]),
             w(lean=5, dx=3, squash=1, roll=0, jolt=(2, 1), eyes="angry", lift="l", arms=w(a=(-12, 1), b=(-7, -2)),
               things=[speed(-31), DUSTP((-16, -1, 2), (-19, -3, 1))]),
             w(lean=5, dx=4, squash=0, hop=1, roll=2, jolt=(2, 0), eyes="angry", arms=w(a=(-12, -1), b=(-7, -4)), things=[speed(-30)])],
        turn=[w(front=True, hop=1, lift="r", arms=w(a=(-11, 2), b=(10, 2)))],
    )
    rows["jolt"] = w(squash=-2, hop=1, eyes="flare", led="red", arms=w(a=(-12, -4), b=(12, -4)), open=True)
    rows["sag"] = [w(squash=2, jolt=(0, 1), eyes="flare", arms=w(a=(-10, 3), b=(10, 3))),
                   w(squash=4, jolt=(1, 2), eyes="shut", arms=w(a=(-9, 7), b=(9, 7)))]
    rows["freed"] = [w(eyes="dark", hop=2, squash=-1, arms=w(a=(-10, -2), b=(10, -2)), things=[PT("swirl", 0, -46)]),
                     w(eyes="dark", squash=1, dx=-2, roll=1, arms=w(a=(-9, 4), b=(9, 4))),
                     w(eyes="dark", dx=-3, roll=2, hop=1, arms=w(a=(-9, 3), b=(9, 3)))]
    rows["tells"] = dict(windup="body", windup_b="body")
    rows["aim"] = {}
    return rows


# ================================================================== B.U.D.D.Y. 2.0
K_BODY, K_BODY_HI, K_BODY_SH, K_BODY_SH2 = (222, 226, 236), (248, 250, 254), (164, 170, 190), (124, 130, 156)
K_ACCENT, K_ACCENT_SH = (84, 132, 232), (56, 92, 176)
K_SCREEN_BG = (84, 132, 214)
K_FACE, K_FACE_SH = (255, 214, 80), (214, 160, 40)
K_NOTE = (255, 230, 96)


K_WARN, K_WARN_SH = (246, 132, 60), (190, 78, 46)          # the phase-2 face: amber going red
K_WARN_BG, K_WARN_SCAN = (112, 30, 48), (134, 42, 60)
SPARK = (255, 226, 110)


def buddy_frame(m, stage=0, **p):
    g = p.get
    CW, G = Cell.W, Cell.GROUND
    eyes = g("eyes", "glow")
    if eyes == "plain":
        eyes = "dark"
    st = 0 if eyes == "dark" else stage
    cracked = m.cracked
    front = g("front", False)
    cx = CW // 2 - 2 + g("dx", 0)
    hop = g("hop", 0)
    tall = g("tall", 0) - g("drop", 0)                      # (make_sheet's in-breath: drop -1 = a row taller)
    squat = g("squat", 0)                                    # the box sunk onto its casters (the stems give), 0-2
    push = g("push", 0)                                      # the screen pushed forward out of its housing, px
    tilt = g("tilt", 0)                                      # the screen tipped forward on its hinge, 0-4
    phase = (g("smoke", 0) + g("roll", 0) + tall + 3) % 3    # what flickers (sparks, smoke) from frame to frame
    BW = (38 if not front else 40) + g("swell", 0)          # (swell: a pixel or two wider, the squash and stretch of a print)
    side = 0 if front else 5
    BH = 50 + tall
    bot = G - 5 - hop + squat
    x0 = cx - (BW + side) // 2
    y0 = bot - BH
    layers = []
    # The kiosk stays upright and level, as the printer does (Mark, round 8: nothing leans or slants):
    # its poses come from a squat onto its casters, a swell, a hop and the screen pushed forward.
    us = (3, BW - 4, BW + side - 3) if not front else (3, BW // 2, BW - 4)
    turn = lambda x, y: (x, y)
    yb = lambda u: bot

    cast = part()
    for i, u in enumerate(us):
        X, Y = turn(x0 + u, bot)
        X, Y = int(round(X)), int(round(Y))
        up = hop + (bot - Y)
        rect(cast, X, Y + 1, X, G - 4 - up + 1, (120, 126, 150))
        caster(cast, X + 1, G - up, g("roll", 0) + i, i == 2 and not front, g("spin", False))
        if g("lock", False):
            rect(cast, X + 2, G - 4 - up, X + 3, G - 3 - up, (226, 56, 66))
    layers.append((10, outline(cast)))

    body = part()
    for u in range(BW + side):
        col = K_BODY if u < BW else (K_BODY_SH if u < BW + side - 1 else K_BODY_SH2)
        rect(body, x0 + u, y0 + (2 if u >= BW else 0), x0 + u, yb(u), col)
        b_ = yb(u)                                            # the accent stripe along the foot, following the floor line
        px(body, x0 + u, b_ - 4, K_ACCENT if u < BW else K_ACCENT_SH)
        px(body, x0 + u, b_ - 3, K_ACCENT if u < BW else K_ACCENT_SH)
        if u < BW:
            px(body, x0 + u, b_ - 2, K_BODY_SH)
    rect(body, x0, y0, x0 + 1, yb(0) - 5, K_BODY_HI)
    rect(body, x0 - 1, y0 - 4, x0 + BW, y0, K_ACCENT)        # the header, its stripe and status light
    rect(body, x0, y0 - 5, x0 + BW - 1, y0 - 5, K_ACCENT)
    rect(body, x0 - 1, y0 - 4, x0 + BW - 6, y0 - 4, (140, 178, 250))
    if side:
        rect(body, x0 + BW + 1, y0 - 3, x0 + BW + side - 1, y0 + 1, K_ACCENT_SH)
    led = g("led", "on" if not cracked else "red")
    if eyes != "dark":
        rect(body, x0 + BW - 5, y0 - 3, x0 + BW - 4, y0 - 2, {"on": (120, 244, 110), "red": (255, 84, 84), "off": (70, 78, 96)}[led])
    # the paper slot; printing, it flashes and the receipt rolls out, down the front and along the floor
    sy = y0 + 32
    flash = g("flash", 0)
    rect(body, x0 + 5, sy, x0 + BW - 6, sy + 2, K_BODY_SH2)
    rect(body, x0 + 6, sy + 1, x0 + BW - 7, sy + 1, PR_DARK if not flash else (255, 250, 200))
    if flash:
        rect(body, x0 + 4, sy - 1, x0 + BW - 5, sy - 1, (255, 236, 130))
        rect(body, x0 + 4, sy + 3, x0 + BW - 5, sy + 3, (255, 236, 130))
    for gy in range(sy + 6, sy + 12, 2):                      # the speaker grille
        for gx in range(x0 + 5, x0 + 16, 2):
            px(body, gx, gy, K_BODY_SH)
    layers.append((20, outline(body)))
    paper = g("paper", 1)
    if paper:
        pl = part()
        xx = x0 + BW // 2 - 6
        floor_y = G - 2
        for k in range(paper):
            yy = sy + 2 + k
            if yy < floor_y:
                rect(pl, xx, yy, xx + 9, yy, PAPER)
                if k % 2 == 1:
                    rect(pl, xx + 2, yy, xx + 6 - (k % 4 == 1), yy, (164, 170, 190))
            else:                                             # on the floor it runs out in front, curling at its end
                j = yy - floor_y
                rect(pl, xx + 10 + j * 2, floor_y - 1, xx + 11 + j * 2, floor_y, PAPER)
                if j % 2:
                    px(pl, xx + 10 + j * 2, floor_y, (164, 170, 190))
        layers.append((25, outline(pl)))

    # the screen, hinged at its foot: tipped forward it grows shorter and its top edge shows
    scr = part()
    sw, sh0 = BW - 4, 27
    sh = sh0 - tilt * 2
    if push:                                                  # the empty housing behind a screen pushed forward
        rect(scr, x0 + 1, y0 + 29 - sh0, x0 + 1 + push, y0 + 30, (36, 38, 58))
    sx0, sy1 = x0 + 2 + push, y0 + 29
    sy0 = sy1 - sh + 1
    rect(scr, sx0 - 1, sy0 - 1, sx0 + sw, sy1 + 1, (58, 62, 88))
    if tilt:
        rect(scr, sx0 - 1, sy0 - 1 - tilt, sx0 + sw, sy0 - 2, (196, 202, 220))
        rect(scr, sx0 - 1, sy0 - 1 - tilt, sx0 + sw, sy0 - 1 - tilt, (236, 240, 250))
    void = st == 3 and eyes != "dark" and not cracked
    bg, scan = ((52, 36, 110), (40, 28, 88)) if void else (K_WARN_BG, K_WARN_SCAN) if cracked else (K_SCREEN_BG, (76, 122, 204))
    rect(scr, sx0, sy0, sx0 + sw - 1, sy1, bg if eyes != "dark" else PR_SCREEN)
    if eyes != "dark":
        for k in range(sh // 3):
            rect(scr, sx0, sy0 + k * 3 + 1, sx0 + sw - 1, sy0 + k * 3 + 1, scan)
    fcx, fcy = sx0 + sw // 2, sy0 + sh // 2
    r = min(sw, sh) // 2 - 1
    face, face_sh = (K_WARN, K_WARN_SH) if cracked else (K_FACE, K_FACE_SH)
    spin_ = g("ring", None)                                  # (set D) the loading spinner: one big ring fills the screen
    docs_ = g("docs", None)                                  # (set E) the citations: source documents scrolling up the screen
    if eyes != "dark" and spin_ is not None:
        spinner_screen(scr, fcx, fcy, min(sw, sh) // 2 - 1, spin_, cracked, void, eyes)
    elif eyes != "dark" and docs_ is not None:
        docs_screen(scr, sx0, sy0, sw, sh, docs_, cracked, void)
    elif eyes != "dark":
        # the clip-art face (kept on stage 3 so the boss reads as itself: a void behind it, a third eye)
        for yy in range(-r, r + 1):
            hw = int(round(math.sqrt(max(0.0, r * r - yy * yy))))
            rect(scr, fcx - hw, fcy + yy, fcx + hw, fcy + yy, face)
            px(scr, fcx + hw, fcy + yy, face_sh)
        px(scr, fcx - r + 2, fcy - r + 2, (255, 250, 210))
        ey = fcy - max(2, r // 3) - 1
        exs = (fcx - r // 2 - 1, fcx + r // 2 - 1)
        if st == 3:
            for (u, v) in [(fcx - 2, fcy - r + 2), (sx0 + 2, sy1 - 3), (sx0 + 2, sy0 + 2)]:
                if eyes == "shut":
                    rect(scr, u, v + 1, u + 2, v + 1, (52, 40, 86))
                else:
                    big = eyes in ("wide", "flare")
                    rect(scr, u - big, v - big, u + 2 + big, v + 2 + big, TEAL)
                    px(scr, u + 1, v + 1, (255, 255, 255) if eyes == "flare" else (226, 255, 250))
        for i, u in enumerate(exs):
            v = ey + (1 if cracked and i == 1 else 0)
            if eyes == "shut":
                rect(scr, u, v + 2, u + 2, v + 2, (110, 70, 40))
            elif cracked and i == 1 and eyes != "flare":        # phase 2: a big loading ring for an eye
                ring_ = ((1, -1), (2, -1), (3, 0), (4, 1), (4, 2), (3, 3), (2, 4), (1, 4), (0, 3), (-1, 2), (-1, 1), (0, 0))
                for k, (du, dv) in enumerate(ring_):
                    px(scr, u + du, v + dv, TEAL if (k + phase * 4) % 12 < 8 else (90, 40, 60))
                px(scr, u + 2, v - 1, (226, 255, 250))
            elif eyes == "flare":
                rect(scr, u - 1, v - 1, u + 3, v + 4, TEAL); rect(scr, u, v, u + 2, v + 3, (255, 255, 255))
            elif eyes == "wide":
                rect(scr, u, v - 1, u + 2, v + 3, TEAL); px(scr, u + 1, v, (226, 255, 250))
            else:
                rect(scr, u, v, u + 2, v + 4, TEAL); px(scr, u + 1, v + 1, (226, 255, 250))
                if eyes == "angry" or cracked:                 # a scowl (phase 2 always): the inner top corner cut
                    px(scr, u + (2 if i == 0 else 0), v, face)
        my = fcy + max(2, r // 3)
        mw = r + 2
        for k in range(-mw // 2, mw // 2 + 1):
            e_ = mw // 2 - abs(k)
            dv = 0 if e_ > 2 else -1 if e_ > 0 else -2        # a clip-art smile: a U with its ends turned up
            if cracked:                                       # phase 2: a frown, lopsided
                dv = -dv + (1 if k > 2 else 0)
            mc = (110, 70, 40) if not cracked else (90, 20, 30)
            if eyes in ("wide", "flare"):
                rect(scr, fcx + k - 1, my - 1, fcx + k - 1, my + 1, (110, 44, 44))
            elif eyes == "shut" and not cracked:
                px(scr, fcx + k - 1, my + 1, mc)
            else:
                rect(scr, fcx + k - 1, my + dv, fcx + k - 1, my + dv + (1 if e_ > 0 else 0), mc)
    else:
        px(scr, fcx, fcy, (84, 92, 116))
    if cracked:
        # the fracture: a burst from an impact near the top right corner, every crack a light line with
        # a dark one beside it (so it reads at 1x), a ring round the impact, a shard knocked darker
        ix, iy = sx0 + sw - 8, sy0 + 5
        ends = [(sx0, sy0 + 2), (sx0, fcy + 2), (sx0 + 4, sy1), (fcx, sy1), (sx0 + sw - 1, sy1 - 3), (sx0 + sw - 1, sy0),
                (sx0 + sw - 14, sy0)]
        for (ex_, ey_) in ends:
            n = max(abs(ex_ - ix), abs(ey_ - iy), 1)
            for k in range(n + 1):
                X = ix + (ex_ - ix) * k // n + (1 if (k // 4) % 2 and k > 3 else 0)
                Y = min(max(iy + (ey_ - iy) * k // n, sy0), sy1)
                px(scr, X, Y, (240, 246, 255))
                px(scr, X + 1, min(Y + 1, sy1), (34, 30, 48))
        for t in range(0, 360, 30):
            px(scr, ix + int(round(3 * math.cos(math.radians(t)))), iy + int(round(3 * math.sin(math.radians(t)))), (220, 230, 250))
        for yy in range(sy0, iy):                             # a shard knocked out of true: darker
            for xx in range(ix + 1, min(ix + 1 + (iy - yy), sx0 + sw)):
                q = scr[yy + Cell.M, xx + Cell.M]
                if q[3] and tuple(q[:3]) not in ((240, 246, 255), (34, 30, 48)):
                    scr[yy + Cell.M, xx + Cell.M, :3] = (q[:3] * 0.55).astype(np.uint8)
    if cracked and eyes != "dark" and spin_ is not None:      # (set D) the ring shines through the cracked glass
        spinner_screen(scr, fcx, fcy, min(sw, sh) // 2 - 1, spin_, cracked, void, eyes)
    layers.append((30, outline(scr)))
    side_out = g("sidebar", 0)
    if side_out and eyes != "dark":                          # (set E) a sidebar of citations slides out of the screen's front edge
        layers.append((33, outline(sidebar(sx0 + sw, sy0, sh, side_out, g("cites", 4)))))
    LAST["head_bottom"] = int(round(turn(sx0, sy1)[1]))
    gxy = turn(sx0 + sw, sy0 + sh // 2)
    LAST["grip"] = (int(round(gxy[0])), int(round(gxy[1])))
    LAST["hands"] = {"a": LAST["grip"], "b": LAST["grip"]}

    note = part()                                             # the sticky note: a blank yellow square (half off once cracked)
    nx, ny = (x0 + BW - 6 + push, y0 + 1 - g("note", 0)) if not front else (x0 + BW - 7, y0 + 1)
    if cracked:
        nx, ny = nx + 2, ny + 4
    rect(note, nx, ny, nx + 5, ny + 5, K_NOTE)
    rect(note, nx, ny + 5, nx + 5, ny + 5, (214, 180, 60))
    px(note, nx + 5, ny, (255, 250, 210))
    layers.append((35, outline(note)))

    fx = []
    if cracked and side and eyes != "dark":
        # the side panel hanging open: the guts inside (wires in three colours), the door swung out, sparks
        guts = part()
        gx0, gy0, gy1 = x0 + BW, y0 + 7, y0 + 30
        rect(guts, gx0, gy0, gx0 + side - 1, gy1, (36, 32, 52))
        for k, yy in enumerate(range(gy0 + 2, gy1 - 1, 3)):
            col = ((226, 56, 66), (255, 214, 72), (90, 140, 240))[k % 3]
            for xx in range(gx0, gx0 + side):
                px(guts, xx, yy + ((xx + k) % 2), col)
        rect(guts, gx0 + side + 1, gy0 + 2, gx0 + side + 2, gy1 + 2, (184, 190, 208))      # the door, swung out
        rect(guts, gx0 + side + 1, gy0 + 2, gx0 + side + 1, gy1 + 2, (226, 230, 240))
        layers.append((40, outline(guts)))
        sp_ = (((0, 4), (2, 0), (-1, 10)), ((1, 6), (-2, 13), (3, 2)), ((2, 3), (0, 11), (-2, 16)))[phase]
        fx.append(THINGS["stars"](gx0 + side + 1, gy0, pts=sp_, col=SPARK))
        sm = part()                                           # the smoke: a thick wisp rising from the top
        for i, (du, dv, s) in enumerate(((0, -2, 3), (1, -5, 3), (0, -8, 2), (2, -10, 3), (1, -13, 2), (3, -15, 2))):
            du += (1 if (i + phase) % 2 else 0)
            rect(sm, x0 + BW - 12 + du, y0 - 5 + dv, x0 + BW - 12 + du + s - 1, y0 - 5 + dv + s - 1,
                 (200, 200, 214) if i < 3 else (160, 160, 178))
        fx.append(sm)
    if st >= 2:                                               # cables hanging out of the paper slot
        cab = part()
        for k, u in enumerate((6, 10, 15, 19, 22)):
            ln = 6 + (k * 5) % 6
            cc = ((60, 160, 150), TEAL) if k % 2 == 0 else ((104, 72, 204), VIOLET)
            for i in range(ln):
                uu = x0 + u + int(round(math.sin(i * 0.7 + k) * 1.3))
                px(cab, uu, sy + 2 + i, cc[1] if i == ln - 1 else cc[0])
        fx.append(cab)

    box_ = blank()                                            # the box and all that is fixed to it, turned as one piece
    for z, lyr in sorted(layers, key=lambda q: q[0]):
        if z != 10:
            over(box_, lyr)
    fx_ = blank()
    for lyr in fx:
        over(fx_, lyr)
    out = blank()
    over(out, layers[0][1])                                   # the casters
    over(out, box_)
    over(out, fx_)
    core = box_[..., 3] > 0
    for th_ in g("things", []):
        over(out, THINGS[th_["kind"]](cx + th_["x"], G + th_["y"], **th_["kw"]))
    contour(out, core, g("tell", None))
    return fit(out, f"buddy{'-cracked' if cracked else ''}-c{stage} {p.get('_tag', '?')}")


RING_LIT = [(255, 255, 255), (214, 232, 255), (164, 196, 246), (120, 152, 222)]
RING_LIT_WARN = [(255, 255, 240), (255, 226, 150), (246, 170, 90), (196, 110, 70)]
RING_LIT_VOID = [(255, 255, 255), (226, 210, 255), (186, 160, 250), (140, 112, 222)]


def spinner_screen(scr, cx, cy, r, phase, cracked, void, eyes):
    """The loading spinner (B.U.D.D.Y.'s set D): the face gives way to one big ring of twelve dashes
    round the screen's middle, a bright head of four dashes running round it (`phase`, 0-11: where the
    head is), the rest dim; in its hub the possessed eye, a teal dot. Drawn, not turned: each dash
    is a short thick stroke along its own radius."""
    lit = RING_LIT_WARN if cracked else RING_LIT_VOID if void else RING_LIT
    dim = (206, 110, 110) if cracked else (104, 84, 180) if void else (40, 66, 140)
    big = eyes in ("wide", "flare")
    if cracked:                                                # on the cracked glass a dark disc behind it, so it reads
        for yy in range(-r - 1, r + 2):
            hw = int(math.sqrt(max(0.0, (r + 1.5) ** 2 - yy * yy)))
            rect(scr, cx - hw, cy + yy, cx + hw, cy + yy, (58, 14, 28))
    for k in range(12):
        ang = math.radians(k * 30 - 90)
        age = (phase - k) % 12                                 # 0: the head, 1-3 its fading tail
        col = lit[age] if age < 4 else dim
        r0, r1 = r - 5 - big, r - (0 if age < 4 else 1)
        for t in np.linspace(r0, r1, 8):
            for dw in ((-1.1, 0.0, 1.1) if age < 4 else (-0.6, 0.6)):
                xx = cx + t * math.cos(ang) - dw * math.sin(ang)
                yy = cy + t * math.sin(ang) + dw * math.cos(ang)
                px(scr, int(round(xx)), int(round(yy)), col)
    rect(scr, cx - 1, cy - 1, cx, cy, TEAL)
    px(scr, cx - 1, cy - 1, (255, 255, 255) if eyes == "flare" else (226, 255, 250))


DOC, DOC_SH, DOC_LINE, DOC_TAG = (246, 246, 240), (196, 200, 214), (150, 156, 178), (255, 214, 72)


def docs_screen(scr, x0, y0, sw, sh, scroll, cracked, void):
    """The citations (set E): the screen a column of source documents scrolling up past a scroll
    bar: pages of grey lines, each with a coloured tab; `scroll` how far they have run (px). Two
    small teal eyes stay in the screen's corner, reading."""
    bg = (60, 22, 36) if cracked else (40, 30, 86) if void else (56, 92, 170)
    rect(scr, x0, y0, x0 + sw - 1, y0 + sh - 1, bg)
    pitch = 13
    for k in range(-1, 4):
        top = y0 + 2 + k * pitch - (scroll % pitch)
        for yy in range(top, top + 11):
            if y0 <= yy < y0 + sh:
                rect(scr, x0 + 4, yy, x0 + sw - 9, yy, DOC)
                px(scr, x0 + sw - 9, yy, DOC_SH)
                q = yy - top
                if 2 <= q <= 8 and q % 2 == 0:
                    rect(scr, x0 + 6, yy, x0 + sw - 12 - (6 if q == 8 else (q * 3) % 5), yy, DOC_LINE)
                if q in (1, 2):
                    rect(scr, x0 + sw - 14, yy, x0 + sw - 12, yy, ((226, 56, 66), DOC_TAG, (90, 140, 240))[(k + 7) % 3])
    rect(scr, x0 + sw - 4, y0 + 1, x0 + sw - 3, y0 + sh - 2, (30, 24, 44))      # the scroll bar and its thumb
    th = y0 + 2 + (scroll * 2) % max(sh - 9, 1)
    rect(scr, x0 + sw - 4, th, x0 + sw - 3, th + 5, (226, 232, 246))
    rect(scr, x0 + 1, y0 + 1, x0 + 2, y0 + 2, TEAL)           # a reading eye, small, top left
    px(scr, x0 + 1, y0 + 1, (226, 255, 250))


def sidebar(x, y, h, out, n):
    """The sidebar of citations popping out of the screen's front edge: a panel `out` px wide with up
    to `n` little reference cards on it (a paper card, a coloured tag, two grey lines)."""
    a = part()
    rect(a, x, y + 1, x + out, y + h - 2, (58, 62, 88))
    rect(a, x + 1, y + 2, x + out, y + h - 3, (226, 230, 242))
    if out >= 5:
        for k in range(n):
            cy = y + 3 + k * 6
            if cy + 4 > y + h - 3:
                break
            rect(a, x + 2, cy, x + out - 1, cy + 4, DOC)
            rect(a, x + 2, cy, x + 3, cy + 1, ((226, 56, 66), DOC_TAG, (90, 140, 240), (120, 200, 120))[k % 4])
            if out >= 7:
                rect(a, x + 4, cy + 2, x + out - 2, cy + 2, DOC_LINE)
            rect(a, x + 2, cy + 4, x + out - 1, cy + 4, DOC_SH)
    return a


def t_cross(x, y, pts=((0, 0),), col=(255, 255, 255)):
    """Small citation crosses leaving the sidebar (an effect: the citations spiral)."""
    def draw(a):
        for dx, dy in pts:
            rect(a, x + dx - 2, y + dy, x + dx + 2, y + dy, col)
            rect(a, x + dx, y + dy - 2, x + dx, y + dy + 2, col)
            px(a, x + dx, y + dy, (255, 120, 170))
    return lay(draw)


def t_rings(x, y, pts=((0, 0, 3),), col=(214, 232, 255)):
    """Hollow loading rings flung out of the screen (an effect: the spinner burst)."""
    def draw(a):
        for dx, dy, r in pts:
            for t in range(0, 360, 15):
                px(a, x + dx + int(round(r * math.cos(math.radians(t)))), y + dy + int(round(r * math.sin(math.radians(t)))), col)
    return lay(draw)


def buddy_rows():
    speed = lambda y=-40: LINESP(((-27, y, 4, False), (-25, y + 10, 5, False), (-27, y + 20, 4, False), (-25, y + 30, 3, False)))
    chime = lambda: LINESP(((18, -66, 2, True), (21, -62, 2, False), (17, -70, 2, False)), col=(255, 244, 170))
    cards = lambda pts: PT("prompts", 0, 0, pts=pts)
    squeal = lambda: LINESP(((-20, -3, 2, False), (17, -3, 2, False), (-22, -7, 2, True), (19, -7, 2, True)), col=(255, 244, 170))
    sparks = lambda x: PT("stars", x, -2, pts=((0, 0), (-3, -3)), col=SPARK)
    burst = lambda: LINESP(((-24, -26, 4, False), (19, -26, 4, False), (-22, -32, 3, False), (18, -32, 3, False),
                            (-22, -20, 3, False), (18, -20, 3, False)), col=(255, 244, 170))
    rows = dict(
        idle=[w(), w(tall=1), w(led="off", note=1, smoke=1), w(eyes="shut", smoke=1)],
        walk=[w(roll=0, hop=1, smoke=0), w(roll=1, tall=-1, smoke=1), w(roll=2, smoke=0, note=1),
              w(roll=3, hop=1, smoke=1), w(roll=0, tall=-1, smoke=0), w(roll=1, smoke=1, note=1)],
        # the prompt fan: a polite chime; it squats on its casters and pushes its screen out at you, the cards come out of it
        windup=[w(tilt=1, push=1, squat=1, things=[chime()]), w(tilt=2, push=2, squat=2, smoke=1, things=[chime()]),
                w(tell="shot", tilt=3, push=4, squat=2, tall=-1, eyes="wide", note=2, things=[chime()])],
        attack=[w(tilt=2, push=4, tall=1, hop=1, eyes="angry",
                  things=[cards(((21, -60), (23, -50))), LINESP(((19, -54, 2, False), (19, -44, 2, False)))]),
                w(tilt=1, push=2, tall=-1, smoke=1, things=[cards(((22, -58),))]),
                w(tall=-3, squat=1, eyes="shut", led="red", things=[PT("puffs", 6, -76, pts=((0, 0, 2), (3, -2, 1)), col=(206, 226, 255))])],
        # the print: it swells, the slot flashes, the receipt pours out and runs along the floor; two bots hop off it
        windup_b=[w(flash=1, paper=6, tall=1, swell=1), w(flash=1, paper=14, tall=2, swell=2, eyes="wide", smoke=1),
                  w(tell="soft", flash=1, paper=22, tall=2, swell=2, hop=1, eyes="wide", led="red", things=[burst()])],
        attack_b=[w(paper=26, tall=-3, swell=1, squat=1, things=[PT("receipt_bot", 22, -1), PT("receipt_bot", -21, -1, f=1), DUSTP((16, -2, 1), (-15, -2, 1))]),
                  w(paper=10, tall=-1, smoke=1, things=[PT("receipt_bot", 24, -2, f=1), PT("receipt_bot", -21, -1)]),
                  w(paper=2, eyes="shut", tall=-2, things=[PT("puffs", 6, -76, pts=((0, 0, 2), (3, -2, 1)), col=(206, 226, 255))])],
        # the rush: the wheels lock with a squeak and sparks, the box drops and squats on them; then it shoves off forward
        windup_c=[w(lock=True, squat=1, eyes="angry", things=[squeal(), sparks(-17)]),
                  w(lock=True, squat=2, tall=-1, dx=-1, eyes="angry", smoke=1, things=[squeal(), sparks(-17), sparks(13)]),
                  w(tell="body", lock=True, squat=2, tall=-2, dx=-2, eyes="angry", led="red",
                    things=[squeal(), sparks(-18), sparks(14), DUSTP((-22, -2, 2), (-25, -4, 2), (18, -2, 2))])],
        attack_c=[w(tall=1, tilt=2, push=2, dx=4, roll=2, eyes="angry",
                    things=[speed(), sparks(-14), DUSTP((-22, -1, 2), (-25, -3, 2), (-19, -4, 1), (-28, -2, 1))]),
                  w(tilt=1, dx=3, tall=-3, squat=1, eyes="wide", smoke=1, things=[PT("stars", 20, -50, pts=((0, 0), (3, 10)), col=(255, 255, 255))]),
                  w(tall=-4, dx=1, eyes="shut", led="red", things=[PT("swirl", 0, -64)])],
        hit=[w(dx=-3, tall=-3, tilt=2, eyes="shut", led="red", note=2,
               things=[LINESP(((22, -50, 4, False), (24, -42, 5, False), (22, -34, 3, False)))]),
             w(dx=-1, tall=-1, tilt=1, eyes="shut", smoke=1)],
        surprised=[w(hop=3, dx=-2, tall=2, eyes="wide", note=3,
                     things=[LINESP(((-22, -70, 2, True), (19, -72, 2, True)), col=(255, 244, 170))]),
                   w(dx=-2, tall=-2, squat=1, eyes="wide", smoke=1),
                   w(tall=-3, tilt=2, eyes="shut", led="off", things=[PT("swirl", 0, -64)]),
                   w(tall=3, eyes="wide", flash=1, paper=4),
                   w(tall=1, hop=1, eyes="flare", led="red", flash=1, paper=8, smoke=2,
                     things=[PT("zaps", 0, -40), LINESP(((-26, -60, 3, False), (22, -62, 3, False), (0, -80, 3, True)), col=(255, 255, 255))])],
        run=[w(push=2, squat=1, tilt=2, dx=3, roll=0, things=[speed(-44), DUSTP((-22, -1, 2), (-25, -3, 1))]),
             w(push=2, squat=1, tilt=2, dx=4, roll=2, hop=1, smoke=1, things=[speed(-42)]),
             w(push=2, squat=1, tilt=2, dx=3, roll=0, smoke=2, things=[speed(-45), DUSTP((-22, -1, 2), (-25, -3, 1))]),
             w(push=2, squat=1, tilt=2, dx=4, roll=2, hop=1, things=[speed(-43)])],
        turn=[w(front=True, hop=1)],
    )
    # (set D) the loading spinner: the face gives way to one big ring that runs round the screen; the kiosk
    # hums, upright: it gathers on its casters, then stretches tall and buzzes; then rings fly off the screen
    hum = lambda k=0: LINESP(((-23, -52 + k, 3, True), (-23, -36 - k, 4, True), (24, -54 + k, 3, True), (24, -38 - k, 4, True),
                              (-24, -44, 2, True), (25, -46, 2, True)), col=(200, 220, 255))
    clampx = lambda v: max(-20, min(v, 21))                  # (the rings stay inside the cell)
    flung = lambda r: PT("rings", -2, -39, pts=tuple((clampx(int(round(r * 1.1 * math.cos(math.radians(a_))))),
                                                      int(round(r * math.sin(math.radians(a_)))), 3 + (i % 2))
                                                     for i, a_ in enumerate((-150, -105, -60, -15, 25, 160))))
    rows.update(
        windup_d=[w(ring=0, squat=1, tall=-1, things=[hum()]),
                  w(ring=4, tall=2, swell=1, smoke=1, things=[hum(1)]),
                  w(tell="shot", ring=8, tall=3, swell=1, eyes="wide", led="red", things=[hum(2)])],
        attack_d=[w(ring=11, tall=-1, swell=2, squat=1, eyes="flare", things=[flung(20), hum(1)]),
                  w(ring=2, tall=-2, swell=1, smoke=1, things=[flung(26)]),
                  w(tall=-3, squat=1, eyes="shut", led="red", things=[PT("swirl", -2, -66)])],
        # (set E) the citations: the screen scrolls a stack of source documents, a sidebar of references
        # slides out of its front edge and the kiosk swells; then the references fly off as crosses
        windup_e=[w(docs=0, swell=1, things=[]),
                  w(docs=5, sidebar=5, swell=1, tall=1, smoke=1),
                  w(tell="shot", docs=10, sidebar=9, swell=2, tall=1, eyes="wide", note=1)],
        attack_e=[w(docs=16, sidebar=9, cites=2, swell=2, hop=1,
                    things=[PT("cross", 23, -60, pts=((0, 0), (3, 9), (-3, -8))),
                            LINESP(((21, -48, 3, False), (21, -38, 3, False)), col=(255, 244, 170))]),
                  w(docs=21, sidebar=4, swell=1, smoke=1, things=[PT("cross", 27, -50, pts=((0, -12), (-1, 6)))]),
                  w(tall=-3, squat=1, eyes="shut", things=[PT("puffs", 6, -76, pts=((0, 0, 2), (3, -2, 1)), col=(206, 226, 255))])],
    )
    rows["jolt"] = w(tall=2, hop=1, eyes="flare", led="red", flash=1)
    rows["sag"] = [w(tall=0, tilt=1, eyes="flare", led="red"), w(tall=-3, tilt=3, eyes="shut", led="off", paper=4)]
    rows["freed"] = [w(eyes="dark", hop=2, paper=6), w(eyes="dark", tall=-2, tilt=2, dx=-2, paper=8),
                     w(eyes="dark", tilt=3, dx=-3, paper=9)]
    rows["tells"] = dict(windup="shot", windup_b="soft", windup_c="body", windup_d="shot", windup_e="shot")
    rows["aim"] = dict(A=("grip", "prompts5"))
    return rows


PROTO = Machine("prototype", proto_frame)
BUDDY = Machine("buddy", buddy_frame, cracked=False)
BUDDY_CRACKED = Machine("buddy-cracked", buddy_frame, cracked=True)
