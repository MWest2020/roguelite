#!/usr/bin/env python3
"""Pose guides for the image model (ref/pose-*.png): grey mannequins drawn here, one per pose, so a
sheet is asked for with the poses shown, not only told. `pose-strike.png`: two rows of four (front
view, back view): standing, windup, strike (to the viewer / away), follow-through.
    cd /tmp && uv run --quiet --with pillow python <repo>/art/stylea/figures/poseguide.py"""
import pathlib
from PIL import Image, ImageChops, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
G, D, L = (150, 150, 160), (90, 90, 100), (200, 200, 210)


def limb(d, pts, w, fill=G):
    d.line(pts, fill=fill, width=w, joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)


def mannequin(d, ox, oy, pose, back):
    """A figure 200 px tall with its soles on (ox, oy). The character's right arm is the one that
    strikes: on the picture's left seen from the front, on the right seen from behind."""
    side = 1 if back else -1                       # where the striking arm is
    dip = {"stand": 0, "wind": -2, "strike": 10, "follow": 14}[pose]
    hy = oy - 172 + dip
    # legs
    for s in (-1, 1):
        limb(d, [(ox + s * 12, oy - 92 + dip), (ox + s * (15 if pose == "stand" else 22), oy - 8)], 20, D if s == 1 else G)
        d.ellipse([ox + s * (15 if pose == "stand" else 22) - 13, oy - 14, ox + s * (15 if pose == "stand" else 22) + 13, oy], fill=D)
    # the arm away from the strike hangs
    limb(d, [(ox - side * 32, hy + 44), (ox - side * 38, hy + 100)], 15)
    d.rounded_rectangle([ox - 30, hy + 30, ox + 30, oy - 84 + dip], 12, fill=L)
    sx, sy = ox + side * 32, hy + 44
    if pose == "stand":
        limb(d, [(sx, sy), (sx + side * 6, sy + 56)], 15)
    elif pose == "wind":
        limb(d, [(sx, sy), (sx + side * 26, sy - 14), (sx + side * 20, sy - 58)], 15)
        d.ellipse([sx + side * 20 - 13, sy - 76, sx + side * 20 + 13, sy - 50], fill=D)
    elif pose == "follow":
        limb(d, [(sx, sy), (sx + side * 4, sy + 36), (ox - side * 14, sy + 62)], 15, D if not back else G)
        if back:
            d.rounded_rectangle([ox - 30, hy + 30, ox + 30, oy - 84 + dip], 12, fill=L)
            limb(d, [(sx, sy), (sx + side * 8, sy + 30)], 15)
    head = [ox - 24, hy - 22, ox + 24, hy + 28]
    if pose == "strike" and back:
        # away from the viewer: the arm reaches up the screen past the head, the hand small and far
        limb(d, [(sx, sy), (sx + side * 8, sy - 40), (sx + side * 4, sy - 78)], 13)
        d.ellipse([sx + side * 4 - 9, sy - 92, sx + side * 4 + 9, sy - 74], fill=D)
    d.ellipse(head, fill=G)
    if not back:
        d.ellipse([ox - 12, hy, ox - 6, hy + 6], fill=D)
        d.ellipse([ox + 6, hy, ox + 12, hy + 6], fill=D)
    if pose == "strike" and not back:
        # to the viewer: foreshortened, the fist big in front of the chest
        limb(d, [(sx, sy), (sx - side * 8, sy + 22)], 17)
        d.ellipse([sx - side * 12 - 22, sy + 12, sx - side * 12 + 22, sy + 56], fill=D)
        d.ellipse([sx - side * 12 - 14, sy + 20, sx - side * 12 + 14, sy + 48], fill=G)


# ---------------------------------------------------------------- phase 1b, second pass
# `pose-blow-<kind>.png`: three rows of six (side, front, back): the ready stance, the pull-back,
# the contact, just after it, the recovery, the way back up; per kind of blow (throw, slam, lunge).
# `pose-hurt.png`: three rows of four: the ready stance, the recoil, the stagger, the way back up.
# A pose is its joints, in a space where the figure stands 200 tall with its soles on (0, 0).

def _prop(d, x, y, r):
    d.rectangle([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=(70, 70, 80), outline=(30, 30, 40), width=3)


def side_fig(d, ox, oy, hip, sh, head, near, far, legn, legf, hand=12, prop=0):
    """Facing right. hip, sh(oulder), head: points; near/far: the arms' elbow and hand; legn/legf: knee and foot."""
    P = lambda p: (ox + p[0], oy + p[1])
    limb(d, [P(hip), P(legf[0]), P(legf[1])], 18, D)
    d.ellipse([ox + legf[1][0] - 6, oy + legf[1][1] - 8, ox + legf[1][0] + 20, oy + legf[1][1] + 6], fill=D)
    limb(d, [P(sh), P(far[0]), P(far[1])], 13, D)
    limb(d, [P(hip), P(sh)], 44, L)
    limb(d, [P(hip), P(legn[0]), P(legn[1])], 20, G)
    d.ellipse([ox + legn[1][0] - 6, oy + legn[1][1] - 8, ox + legn[1][0] + 20, oy + legn[1][1] + 6], fill=D)
    hx, hy = P(head)
    d.ellipse([hx - 24, hy - 25, hx + 24, hy + 25], fill=G)
    d.ellipse([hx + 12, hy - 4, hx + 18, hy + 2], fill=D)
    limb(d, [P(sh), P(near[0]), P(near[1])], 15, G)
    x, y = P(near[1])
    if prop:
        _prop(d, x + 4, y - 2, prop)
    d.ellipse([x - hand, y - hand, x + hand, y + hand], fill=D)


def fb_fig(d, ox, oy, back, dip=0, wide=16, R=((6, 28), (6, 56)), Lh=((6, 28), (6, 56)), rh=13, lh=12, turn=0, prop=0, rfront=None, lift=0, ring=False):
    """Front (back=False) or back view. R, Lh: the right and left arm's elbow and hand, as (outward, down) from the
    shoulder. rh, lh: the hands' size (near the viewer: large). turn: the torso turned three-quarter (pixels narrower).
    rfront: the right arm is drawn over the body (default: in the front view)."""
    side = 1 if back else -1                       # where the character's right arm is in the picture
    rfront = (not back) if rfront is None else rfront
    hy = oy - 172 + dip - lift
    for s in (-1, 1):
        hipp = (ox + s * 12, oy - 92 + dip - lift)
        knee = (ox + s * (wide + (5 if dip > 4 else 0)), oy - 50 + dip * 0.4 - lift)
        foot = (ox + s * wide, oy - 8 - lift)
        limb(d, [hipp, knee, foot], 20, D if s == 1 else G)
        d.ellipse([foot[0] - 13, foot[1] - 6, foot[0] + 13, foot[1] + 8], fill=D)
    x0, x1 = ox - 30 + (turn if side == -1 else 0), ox + 30 - (turn if side == 1 else 0)
    def arm(sgn, pts, hand, big):
        sx, sy = (x1 if sgn == 1 else x0) + sgn * 2, hy + 44
        q = [(sx, sy)] + [(sx + sgn * p[0], sy + p[1]) for p in pts]
        limb(d, q, 15 if hand <= 14 else 17, G)
        x, y = q[-1]
        if prop and big:
            _prop(d, x, y - 2, prop)
        d.ellipse([x - hand, y - hand, x + hand, y + hand], fill=D)
        if ring and big:
            d.ellipse([x - hand + 7, y - hand + 7, x + hand - 7, y + hand - 7], fill=G)
    def torso():
        d.rounded_rectangle([x0, hy + 30, x1, oy - 84 + dip - lift], 12, fill=L)
    def head_():
        d.ellipse([ox - 24 + turn * side * -0.3, hy - 22, ox + 24 + turn * side * -0.3, hy + 28], fill=G)
        if not back:
            d.ellipse([ox - 12, hy, ox - 6, hy + 6], fill=D)
            d.ellipse([ox + 6, hy, ox + 12, hy + 6], fill=D)
    if not rfront:
        arm(side, R, rh, True)
    arm(-side, Lh, lh, False)
    torso()
    head_()
    if rfront:
        arm(side, R, rh, True)


READY = dict(dip=8, wide=26, R=((12, 26), (10, 50)), Lh=((12, 26), (10, 50)))
RISE = dict(dip=9, wide=24, R=((10, 28), (2, 52)), Lh=((10, 28), (8, 52)))
SIDE_READY = dict(hip=(-2, -86), sh=(4, -132), head=(10, -162), near=((10, -108), (24, -98)), far=((-4, -108), (8, -94)), legn=((16, -46), (16, -6)), legf=((-10, -46), (-24, -6)))
SIDE_RISE = dict(hip=(0, -84), sh=(12, -128), head=(20, -158), near=((20, -102), (28, -84)), far=((2, -104), (10, -88)), legn=((18, -44), (18, -6)), legf=((-10, -44), (-24, -6)))
BLOWS = {
    "throw": dict(
        side=[SIDE_READY,
              dict(hip=(-4, -88), sh=(-12, -134), head=(-8, -166), near=((-36, -122), (-52, -100)), far=((14, -122), (30, -116)), legn=((12, -46), (20, -6)), legf=((-14, -46), (-30, -6))),
              dict(hip=(4, -80), sh=(26, -122), head=(38, -150), near=((54, -124), (84, -126)), far=((6, -104), (-10, -98)), legn=((32, -44), (36, -6)), legf=((-16, -44), (-42, -6)), hand=14),
              dict(hip=(4, -80), sh=(27, -121), head=(39, -148), near=((52, -108), (72, -84)), far=((8, -102), (-6, -92)), legn=((32, -44), (36, -6)), legf=((-16, -44), (-42, -6))),
              dict(hip=(4, -80), sh=(24, -118), head=(36, -144), near=((36, -94), (18, -74)), far=((10, -98), (0, -84)), legn=((30, -44), (34, -6)), legf=((-14, -44), (-36, -6))),
              SIDE_RISE],
        front=[READY,
               dict(dip=4, wide=26, R=((20, 20), (26, 44)), Lh=((8, 24), (-6, 36)), rh=15, turn=8),
               dict(dip=14, wide=28, R=((8, 28), (10, 58)), Lh=((14, 24), (18, 46)), rh=25, ring=True),
               dict(dip=15, wide=28, R=((4, 34), (-10, 70)), Lh=((14, 24), (18, 46)), rh=19, ring=True),
               dict(dip=16, wide=28, R=((-4, 36), (-40, 58)), Lh=((14, 26), (16, 50)), rh=14),
               RISE],
        back=[READY,
              dict(dip=4, wide=26, R=((20, 22), (26, 46)), Lh=((8, 24), (-4, 34)), rh=17, turn=8, rfront=True),
              dict(dip=8, wide=28, R=((16, -38), (26, -80)), Lh=((14, 26), (20, 44)), rh=9, turn=14),
              dict(dip=10, wide=28, R=((24, -10), (36, -34)), Lh=((14, 26), (18, 46)), rh=10, turn=10),
              dict(dip=15, wide=28, R=((10, 30), (-6, 44)), Lh=((12, 28), (10, 50)), rh=10, rfront=False),
              RISE]),
    "slam": dict(
        side=[SIDE_READY,
              dict(hip=(-4, -88), sh=(-10, -134), head=(-4, -166), near=((-20, -168), (-36, -192)), far=((-14, -166), (-30, -188)), legn=((12, -46), (20, -6)), legf=((-14, -46), (-30, -6)), prop=16),
              dict(hip=(2, -78), sh=(28, -116), head=(42, -142), near=((54, -112), (80, -92)), far=((50, -108), (74, -88)), legn=((30, -42), (34, -6)), legf=((-16, -42), (-38, -6)), prop=16),
              dict(hip=(2, -76), sh=(28, -112), head=(42, -136), near=((48, -92), (64, -62)), far=((44, -90), (60, -58)), legn=((30, -42), (34, -6)), legf=((-16, -42), (-38, -6)), prop=16),
              dict(hip=(0, -72), sh=(26, -106), head=(40, -128), near=((36, -80), (42, -50)), far=((32, -78), (38, -48)), legn=((28, -40), (30, -6)), legf=((-14, -40), (-34, -6)), prop=16),
              SIDE_RISE],
        front=[READY,
               dict(dip=-2, wide=24, R=((18, -26), (4, -62)), Lh=((18, -26), (4, -62)), rh=13, lh=13, prop=20),
               dict(dip=16, wide=30, R=((6, 30), (-18, 62)), Lh=((6, 30), (-18, 62)), rh=20, lh=20, prop=34, rfront=True),
               dict(dip=18, wide=30, R=((6, 34), (-18, 76)), Lh=((6, 34), (-18, 76)), rh=17, lh=17, prop=28, rfront=True),
               dict(dip=20, wide=30, R=((6, 38), (-16, 84)), Lh=((6, 38), (-16, 84)), rh=14, lh=14, prop=22, rfront=True),
               RISE],
        back=[READY,
              dict(dip=2, wide=26, R=((22, -8), (4, 8)), Lh=((22, -8), (-30, 4)), rh=15, lh=13, prop=26, rfront=True),
              dict(dip=10, wide=28, R=((14, -36), (10, -78)), Lh=((10, -34), (-22, -70)), rh=9, lh=9, prop=13, turn=14),
              dict(dip=14, wide=28, R=((24, -6), (20, -30)), Lh=((22, -6), (4, -28)), rh=9, lh=9, prop=0, turn=8),
              dict(dip=20, wide=30, R=((12, 26), (-2, 40)), Lh=((12, 26), (-2, 40)), rh=9, lh=9, rfront=False),
              RISE]),
    "lunge": dict(
        side=[SIDE_READY,
              dict(hip=(-8, -58), sh=(14, -94), head=(28, -120), near=((-6, -84), (-22, -96)), far=((-2, -80), (-16, -90)), legn=((18, -38), (6, -6)), legf=((0, -36), (-18, -6))),
              dict(hip=(-10, -74), sh=(34, -96), head=(52, -116), near=((60, -100), (88, -96)), far=((56, -94), (82, -88)), legn=((-34, -58), (-60, -46)), legf=((-30, -50), (-54, -30)), hand=14),
              dict(hip=(0, -62), sh=(36, -74), head=(52, -94), near=((48, -44), (58, -12)), far=((44, -42), (52, -10)), legn=((-18, -36), (-42, -8)), legf=((-12, -30), (-30, -6))),
              dict(hip=(-6, -48), sh=(30, -56), head=(46, -76), near=((40, -30), (44, -8)), far=((36, -30), (38, -8)), legn=((10, -26), (-16, -6)), legf=((14, -22), (-4, -6))),
              dict(hip=(-2, -74), sh=(14, -114), head=(24, -142), near=((22, -90), (30, -72)), far=((4, -92), (12, -76)), legn=((18, -40), (14, -6)), legf=((-8, -40), (-22, -6)))],
        front=[READY,
               dict(dip=30, wide=30, R=((22, 14), (30, 34)), Lh=((22, 14), (30, 34)), rh=13, lh=13),
               dict(dip=8, wide=30, R=((14, 22), (12, 52)), Lh=((14, 22), (12, 52)), rh=23, lh=23, lift=12, ring=True),
               dict(dip=22, wide=32, R=((14, 28), (10, 60)), Lh=((14, 28), (10, 60)), rh=18, lh=18),
               dict(dip=40, wide=34, R=((16, 30), (12, 62)), Lh=((16, 30), (12, 62)), rh=14, lh=14),
               dict(dip=16, wide=26, R=((12, 26), (8, 50)), Lh=((12, 26), (8, 50)))],
        back=[READY,
              dict(dip=30, wide=30, R=((22, 14), (30, 34)), Lh=((22, 14), (30, 34)), rh=14, lh=14, rfront=True),
              dict(dip=2, wide=24, R=((14, -36), (10, -78)), Lh=((14, -36), (10, -78)), rh=9, lh=9, lift=16),
              dict(dip=20, wide=30, R=((20, -8), (20, -32)), Lh=((20, -8), (20, -32)), rh=9, lh=9),
              dict(dip=40, wide=34, R=((14, 26), (10, 52)), Lh=((14, 26), (10, 52)), rh=10, lh=10, rfront=False),
              dict(dip=16, wide=26, R=((12, 26), (8, 50)), Lh=((12, 26), (8, 50)))]),
}
HURT = dict(
    side=[SIDE_READY,
          dict(hip=(-6, -88), sh=(-18, -132), head=(-30, -160), near=((4, -126), (26, -138)), far=((0, -120), (20, -128)), legn=((10, -46), (14, -6)), legf=((-14, -46), (-30, -6))),
          dict(hip=(-16, -80), sh=(-28, -122), head=(-34, -152), near=((-8, -104), (10, -112)), far=((-14, -100), (2, -104)), legn=((4, -44), (16, -6)), legf=((-28, -42), (-48, -6))),
          dict(hip=(-10, -82), sh=(-8, -126), head=(-2, -156), near=((4, -102), (16, -92)), far=((-6, -102), (4, -90)), legn=((8, -44), (14, -6)), legf=((-20, -44), (-38, -6)))],
    front=[READY,
           dict(dip=-4, wide=22, R=((26, -4), (40, -26)), Lh=((26, -4), (40, -26)), rh=11, lh=11, rfront=False),
           dict(dip=12, wide=30, R=((20, 14), (8, 2)), Lh=((20, 14), (8, 2)), rh=13, lh=13),
           dict(dip=14, wide=28, R=((14, 24), (12, 46)), Lh=((14, 24), (12, 46)))],
    back=[READY,
          dict(dip=-4, wide=22, R=((26, -4), (40, -26)), Lh=((26, -4), (40, -26)), rh=13, lh=13, rfront=True),
          dict(dip=12, wide=30, R=((22, 14), (30, 30)), Lh=((22, 14), (30, 30)), rh=13, lh=13, rfront=True),
          dict(dip=14, wide=28, R=((14, 24), (12, 46)), Lh=((14, 24), (12, 46)))])


def sheet(rows, name, per):
    W, Hh = 1344, 756
    img = Image.new("RGB", (W, Hh), (255, 255, 255))
    cw, ch = W // per, Hh // 3
    for r, key in enumerate(("side", "front", "back")):
        for c, pose in enumerate(rows[key]):
            tile = Image.new("RGB", (330, 330), (255, 255, 255))
            dd = ImageDraw.Draw(tile)
            if key == "side":
                side_fig(dd, 150, 310, **pose)
            else:
                fb_fig(dd, 165, 310, key == "back", **pose)
            s = 0.84
            t = tile.resize((int(330 * s), int(330 * s)), Image.LANCZOS)
            lay = Image.new("RGB", (W, Hh), (255, 255, 255))
            lay.paste(t, (c * cw + (cw - t.width) // 2, r * ch + ch - t.height + 4))
            img = ImageChops.darker(img, lay)
    img.save(HERE / "ref" / name)


def side_fig34(d, ox, oy, hip, sh, head, near, far, legn, legf, hand=12, prop=0):
    """The side view as the walk sheets have it: facing right but turned a little to the viewer (a broad chest, a
    large head with both eyes)."""
    P = lambda p: (ox + p[0], oy + p[1])
    limb(d, [P(hip), P(legf[0]), P(legf[1])], 20, D)
    d.ellipse([ox + legf[1][0] - 8, oy + legf[1][1] - 8, ox + legf[1][0] + 22, oy + legf[1][1] + 6], fill=D)
    limb(d, [P((sh[0] + 14, sh[1])), P((far[0][0] + 12, far[0][1])), P((far[1][0] + 10, far[1][1]))], 14, D)
    limb(d, [P(hip), P(sh)], 58, L)
    limb(d, [P(hip), P(legn[0]), P(legn[1])], 22, G)
    d.ellipse([ox + legn[1][0] - 8, oy + legn[1][1] - 8, ox + legn[1][0] + 22, oy + legn[1][1] + 6], fill=D)
    hx, hy = P(head)
    d.ellipse([hx - 29, hy - 30, hx + 29, hy + 28], fill=G)
    d.ellipse([hx + 2, hy - 4, hx + 9, hy + 3], fill=D)
    d.ellipse([hx + 16, hy - 4, hx + 22, hy + 3], fill=D)
    limb(d, [P((sh[0] - 12, sh[1])), P((near[0][0] - 8, near[0][1])), P(near[1])], 16, G)
    x, y = P(near[1])
    if prop:
        _prop(d, x + 4, y - 2, prop)
    d.ellipse([x - hand, y - hand, x + hand, y + hand], fill=D)


def _mix(a, b, t=0.5):
    out = {}
    for k in ("hip", "sh", "head"):
        out[k] = tuple(a[k][i] * (1 - t) + b[k][i] * t for i in (0, 1))
    for k in ("near", "far", "legn", "legf"):
        out[k] = tuple(tuple(a[k][j][i] * (1 - t) + b[k][j][i] * t for i in (0, 1)) for j in (0, 1))
    out["prop"] = b.get("prop", 0)
    return out


def side_sheet(kind):
    """`pose-side-<kind>.png`: two rows of four, all in the side view: the ready stance, the way into the pull-back,
    the pull-back, the contact; just after, the recovery, the way back up, the ready stance."""
    sd = BLOWS[kind]["side"]
    poses = [sd[0], _mix(sd[0], sd[1]), sd[1], sd[2], sd[3], sd[4], sd[5], sd[0]]
    W, Hh = 1344, 756
    img = Image.new("RGB", (W, Hh), (255, 255, 255))
    for n, pose in enumerate(poses):
        tile = Image.new("RGB", (330, 330), (255, 255, 255))
        side_fig34(ImageDraw.Draw(tile), 140, 310, **pose)
        t = tile.resize((int(330 * 0.84), int(330 * 0.84)), Image.LANCZOS)
        lay = Image.new("RGB", (W, Hh), (255, 255, 255))
        lay.paste(t, ((n % 4) * 336 + (336 - t.width) // 2, 60 + (n // 4) * 330))
        img = ImageChops.darker(img, lay)
    img.save(HERE / "ref" / f"pose-side-{kind}.png")


def main2():
    for kind in BLOWS:
        side_sheet(kind)
    for kind, rows in BLOWS.items():
        sheet(rows, f"pose-blow-{kind}.png", 6)
    sheet(HURT, "pose-hurt.png", 4)


def main():
    img = Image.new("RGB", (1040, 560), (255, 255, 255))
    d = ImageDraw.Draw(img)
    for r, back in enumerate((False, True)):
        for c, pose in enumerate(("stand", "wind", "strike", "follow")):
            mannequin(d, 130 + c * 260, 250 + r * 270, pose, back)
    img.save(HERE / "ref" / "pose-strike.png")
    main2()


if __name__ == "__main__":
    main()
