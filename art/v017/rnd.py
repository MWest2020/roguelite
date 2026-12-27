"""The R&D floor (floor 15, "R&D", basement -1): five new types for the v0.17 rig (build.py).

Read docs/plans/lore-q3.md sections 4 and 6.1 for who they are. Drawn the way build.py draws the
first eight: the humans by the part rig (`render`: two-bone limbs from planted feet, an upright
torso carried by the hips, the head from a letter map in heads.py, each part outlined in ink),
the two machines by drawing functions of their own in the printer's manner (a body that stays a
body: parts posed, never sheared). Nothing is slid, no text, letter or digit is drawn, no gore.

  de-onderzoeker      The Researcher: lab coat over a violet shirt, goggles pushed up, a violet
                      lanyard, a clipboard of results. A = aimed flask, B = fan of pages.
  de-synergie         The Synergy: one colleague of two merged departments, split down the middle
                      (sea-green and violet), two lanyards, two shoes, red tape from one wrist.
                      A = fan of memos, B = aimed slide.
  de-ethicus          The Ethics Board: a man in a cardigan with a rubber stamp the size of his
                      head. A = rally (stamps the air), B = fan of envelopes.
  de-prototype        The Prototype ("MVP"): a waist-high robot on an office-chair base, a monitor
                      head with a pictogram sticker, duct tape, clamp arms. A = dash, B = slam.
  boss-buddy          B.U.D.D.Y. 2.0, the mid-boss: a rolling kiosk with a clip-art face, a paper
                      slot and a blank sticky note. A = fan of prompt cards, B = summon (prints),
                      C = rush. `boss-buddy-cracked` is the same machine below half health.

build.py imports this module and calls `register(build)`: the types join build.TYPES (after
CHECK_TYPES, so check.png keeps showing the first eight) and render with build.main(). This
module's own check images: `python rnd_check.py`.
No image model, no reference images. Deterministic.
"""
import math

import numpy as np

import build as B
globals().update({k: v for k, v in vars(B).items() if not k.startswith("__")})      # the rig, the poses, the helpers


def register(build):
    """Take build.py's names into this module (the rig, the poses, the helpers), then add the types."""
    _define()
    build.THINGS.update(fglow=t_fglow, flask=t_flask, stamp=t_stamp, envelopes=t_envelopes, tape=t_tape, tick=t_tick,
                        prompts=t_prompts, receipt_bot=t_receipt_bot, rings=t_rings, cross=t_cross,
                        dispenser=t_dispenser)
    build.FX.update({"tick", "fglow"})
    build.AIM_EXTRA.update(memos4=lambda: aim_art(AIM_MEMOS4), flask=lambda: aim_art(AIM_FLASK), pages3=lambda: aim_art(AIM_PAGES),
                           slide=lambda: aim_art(AIM_SLIDE), envelopes3=lambda: aim_art(AIM_ENVELOPES),
                           prompts5=lambda: aim_art(AIM_PROMPTS))
    build.TYPES.extend(RND_TYPES)
    import nyarl                                             # (floor 15's boss, Nyarlathotep: art/v017/nyarl.py)
    nyarl.register(build)


# ------------------------------------------------------------------ colour helpers
def rgb2hsv(c):
    r, g, b = (v / 255.0 for v in c)
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    h = 0.0
    if d > 1e-9:
        if mx == r:
            h = ((g - b) / d) % 6
        elif mx == g:
            h = (b - r) / d + 2
        else:
            h = (r - g) / d + 4
        h /= 6.0
    return h, (d / mx if mx > 0 else 0.0), mx


def hsv2rgb(h, s, v):
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def violet_to_green(c):
    """A violet of the Synergy's outfit as the same value in its sea-green half (hue 0.43); a
    tone that would fall under the game's glow rule keeps its red up."""
    h, s, v = rgb2hsv(c)
    if not (0.62 <= h <= 0.85 and s > 0.15):
        return c
    out = hsv2rgb(0.435, min(s * 0.95, 0.62), v * 0.93)
    r, g, b = out
    if g / 255 > 0.59 and b / 255 > 0.51 and g - r > 0.22 * 255:
        r = g - int(0.22 * 255)
    return (r, g, b)


def remap(a, fn, mask=None):
    """Every solid pixel (inside `mask`) through fn, colour by colour."""
    solid = a[..., 3] > 0
    if mask is not None:
        solid &= mask
    cols = {tuple(int(v) for v in c) for c in a[solid][:, :3]}
    for c in cols:
        n = fn(c)
        if n != c:
            m = solid & (a[..., :3] == c).all(-1)
            a[m, :3] = n
            SHADES.add(n)
    return a


# ------------------------------------------------------------------ held things
FLASK_GLASS = (214, 230, 242)
FLASK_LIQ = (118, 226, 44)                  # (art fix round 2) acid green, toxic: it stands out on the violet floor and her coat
FLASK_LIQ_HI = (226, 255, 168)              # its light core
FLASK_LIQ_SH = (64, 160, 40)
CORK = (176, 120, 70)


def t_flask(x, y, tilt=0):
    """A round-bottomed flask, its neck up, centre of the bulb at (x, y + 1): violet inside, a cork.
    `tilt` 1: tipped toward the front (thrown). Drawn, not turned."""
    def draw(a):
        for dy in range(-3, 4):
            hw = int(round(math.sqrt(max(0.0, 12.5 - dy * dy))))
            rect(a, x - hw, y + 1 + dy, x + hw, y + 1 + dy, FLASK_GLASS if dy < 0 else FLASK_LIQ_SH if dy == 3 else FLASK_LIQ)
        rect(a, x - 1, y + 1, x + 1, y + 2, FLASK_LIQ_HI)              # the light core of the brew
        px(a, x - 2, y - 1, (255, 255, 255)); px(a, x - 1, y - 2, (255, 255, 255))
        nx = x + tilt
        rect(a, nx - 1, y - 5, nx, y - 3, FLASK_GLASS)
        rect(a, nx - 1, y - 7, nx, y - 6, CORK)
    return lay(draw)


ENV, ENV_SH, ENV_FLAP = (246, 236, 210), (204, 190, 160), (226, 180, 96)


def t_envelopes(x, y, pts=((0, 0),)):
    """Envelopes, 7 x 5, a V of the flap and a seal (the Ethics Board's approvals)."""
    def draw(a):
        for dx, dy in pts:
            X, Y = x + dx, y + dy
            rect(a, X, Y, X + 6, Y + 4, ENV)
            rect(a, X, Y + 4, X + 6, Y + 4, ENV_SH)
            for k in range(4):
                px(a, X + k, Y + k // 2 + (1 if k else 0), ENV_SH)
                px(a, X + 6 - k, Y + k // 2 + (1 if k else 0), ENV_SH)
            px(a, X + 3, Y + 2, (214, 60, 70))
    return lay(draw)


STAMP_WOOD, STAMP_WOOD_HI, STAMP_WOOD_SH = (206, 136, 76), (246, 190, 126), (142, 88, 52)      # (fix round: brighter)
STAMP_RED, STAMP_RED_SH = (226, 56, 66), (158, 34, 50)


def t_stamp(x, y, low=False, big=True):
    """The rubber stamp, as big as his head: a round knob, a turned stem and a wide block with a
    red rubber pad under it. (x, y) is where the hand grips the stem; `low` grips it at the knob."""
    def draw(a):
        sy = y - (4 if low else 0)
        rect(a, x - 2, sy - 7, x + 2, sy - 4, STAMP_WOOD)            # the knob
        rect(a, x - 3, sy - 6, x + 3, sy - 5, STAMP_WOOD)
        px(a, x - 1, sy - 6, STAMP_WOOD_HI); px(a, x - 2, sy - 5, STAMP_WOOD_HI)
        rect(a, x + 2, sy - 5, x + 3, sy - 5, STAMP_WOOD_SH)
        rect(a, x - 1, sy - 3, x + 1, sy + 3, STAMP_WOOD)            # the stem
        px(a, x + 1, sy - 3, STAMP_WOOD_SH); rect(a, x + 1, sy - 2, x + 1, sy + 3, STAMP_WOOD_SH)
        rect(a, x - 2, sy, x + 2, sy, STAMP_WOOD_SH)                 # a turned ring
        hw = 7 if big else 5
        rect(a, x - hw, sy + 4, x + hw, sy + 7, STAMP_WOOD)          # the block
        rect(a, x - hw, sy + 4, x + hw, sy + 4, STAMP_WOOD_HI)
        rect(a, x + hw - 2, sy + 5, x + hw, sy + 7, STAMP_WOOD_SH)
        rect(a, x - hw + 1, sy + 8, x + hw - 1, sy + 9, STAMP_RED)   # the rubber
        rect(a, x - hw + 1, sy + 9, x + hw - 1, sy + 9, STAMP_RED_SH)
    return lay(draw)


def t_fglow(x, y):
    """The flask's glow: a few acid-green specks round it (an effect: no outline, never teal)."""
    def draw(a):
        for (dx, dy) in ((-5, -1), (4, -2), (-4, 3), (5, 2), (0, -9), (-2, 5), (3, 5)):
            px(a, x + dx, y + dy, (200, 255, 130))
        for (dx, dy) in ((-4, 0), (4, 0), (0, 5)):
            px(a, x + dx, y + dy, (110, 214, 50))
    return bare(draw)


def t_tick(x, y, s=1):
    """The 'approved' mark struck in the air: a fat green tick in a burst of short rays (a
    pictogram, no letter)."""
    G1, G2 = (120, 230, 110), (232, 255, 200)

    def draw(a):
        pts = [(-4, 0), (-3, 1), (-2, 2), (-1, 3), (0, 2), (1, 1), (2, 0), (3, -1), (4, -2), (5, -3)]
        for (dx, dy) in pts:
            rect(a, x + dx * s, y + dy * s, x + dx * s + s, y + dy * s + s, G1)
            px(a, x + dx * s, y + dy * s, G2)
        for (dx, dy, vert) in ((-8, -5, True), (0, -8, True), (8, -7, True), (-9, 3, False), (9, 3, False)):
            if vert:
                rect(a, x + dx, y + dy, x + dx, y + dy + 1, (255, 255, 230))
            else:
                rect(a, x + dx, y + dy, x + dx + 1, y + dy, (255, 255, 230))
    return lay(draw)


TAPE, TAPE_HI, TAPE_SH = (222, 52, 62), (255, 120, 120), (150, 30, 44)


def t_tape(x, y, pts=((-2, 2), (-4, 4), (-6, 5), (-7, 5))):
    """The red tape trailing from the Synergy's wrist (the tether the game draws to its partner):
    a strip two pixels wide along `pts` from the wrist at (x, y)."""
    def draw(a):
        prev = (x, y)
        for i, (dx, dy) in enumerate(pts):
            cur = (max(x + dx, 2), y + dy)              # (never closer than 2 px to the cell's side: the strips' rim rule)
            n = max(abs(cur[0] - prev[0]), abs(cur[1] - prev[1]), 1)
            for k in range(n + 1):
                X = prev[0] + (cur[0] - prev[0]) * k / n
                Y = prev[1] + (cur[1] - prev[1]) * k / n
                rect(a, X, Y, X + 1, Y, TAPE)
                px(a, X, Y, TAPE_HI if (i + k) % 3 else TAPE_SH)
            prev = cur
    return lay(draw)


DISP_PAL = {"r": (222, 46, 56), "H": (255, 132, 124), "R": (178, 30, 46), "S": (122, 20, 38), "b": (64, 40, 54),
            "T": (236, 228, 206), "t": (190, 176, 150), "k": (90, 70, 66), "g": (196, 204, 222), "G": (130, 138, 160)}
DISPENSER = """
...TTTTT......
..TtttttT.....
.rTtkkktTr....
rHTtkkktTHrr..
rHTtttttTrrrgg
rRHTTTTTRRRRRg
SSSSSSSSSSSSSS
.bbbbbbbbbbbb.
"""


def t_dispenser(x, y, trail=((-2, 2), (-4, 4), (-6, 5), (-8, 5)), lying=False):
    """(art fix round 2) The Synergy's unmistakable prop: a chunky red tape dispenser, the heavy kind with
    a weighted base, seen from the side: the shell high at the back over the roll of tape (a light
    roll with its dark core), sloping to a chrome cutter at the nose. Held in both hands, (x, y) the
    grip at its middle; the red tape runs off the back of the roll and trails behind (`trail`, from
    the shell's back edge; never closer than 2 px to the cell's side). `lying`: dropped on its side."""
    rows = DISPENSER.strip("\n").split("\n")

    def draw(a):
        x0, y0 = x - 6, y - 4
        for v, r in enumerate(rows):
            for u, ch_ in enumerate(r):
                if ch_ != ".":
                    px(a, x0 + u, y0 + v + (1 if lying and u > 6 else 0), DISP_PAL[ch_])
        prev = (x0, y0 + 3)
        for i, (dx, dy) in enumerate(trail):
            cur = (max(x0 + dx, 2), y0 + 3 + dy)
            n = max(abs(cur[0] - prev[0]), abs(cur[1] - prev[1]), 1)
            for k in range(n + 1):
                X = prev[0] + (cur[0] - prev[0]) * k / n
                Y = prev[1] + (cur[1] - prev[1]) * k / n
                rect(a, X, Y, X + 1, Y, TAPE)
                px(a, X, Y, TAPE_HI if (i + k) % 3 else TAPE_SH)
            prev = cur
    return lay(draw)


def t_prompts(x, y, pts=((0, 0),)):
    """B.U.D.D.Y.'s prompt cards: square cards with a speech-bubble pictogram."""
    def draw(a):
        for dx, dy in pts:
            X, Y = x + dx, y + dy
            rect(a, X, Y, X + 5, Y + 5, PAPER)
            rect(a, X + 1, Y + 1, X + 4, Y + 3, (150, 196, 255))
            px(a, X + 1, Y + 4, (150, 196, 255))
            rect(a, X, Y + 5, X + 5, Y + 5, (196, 200, 214))
    return lay(draw)


def t_receipt_bot(x, y, f=0):
    """A little receipt bot, as B.U.D.D.Y. prints it: a curl of till roll on two stubby feet."""
    def draw(a):
        rect(a, x - 3, y - 6, x + 3, y, PAPER)
        rect(a, x - 3, y - 6, x + 3, y - 6, (214, 214, 226))
        rect(a, x - 1, y - 4, x - 1, y - 4, INK); rect(a, x + 2, y - 4, x + 2, y - 4, INK)
        rect(a, x - 2, y - 1, x + 2, y - 1, (255, 150, 196))
        px(a, x - 2 + f, y + 1, (120, 126, 150)); px(a, x + 2 - f, y + 1, (120, 126, 150))
    return lay(draw)


# ------------------------------------------------------------------ aimed objects (16 x 16, pointing right, grip at 3, 8)
AIM_PAL = {"k": (20, 18, 28), "g": FLASK_GLASS, "v": FLASK_LIQ, "V": FLASK_LIQ_HI, "n": FLASK_LIQ_SH, "c": CORK, "w": (255, 255, 255),
           "p": PAPER, "l": (164, 170, 190), "r": (214, 60, 70), "e": ENV, "E": ENV_SH, "f": ENV_FLAP,
           "b": (150, 196, 255), "s": (196, 200, 214), "m": (122, 92, 200), "M": (78, 160, 128)}
AIM_FLASK = """
................
................
................
.......ggg......
......gwggg.....
.....gwggggg....
....gvvvvvvgcc..
...vvvVVVvvvgcc.
...vvVVwVvvvgcc.
....vvVVVvvgcc..
.....nvvvvn.....
.......nnn......
................
................
................
................
"""
AIM_PAGES = """
................
..pppppp........
..plllllpp......
..pppppppp......
..pllllp........
................
....pppppppp....
...pllllllllpp..
...ppppppppppppr
...pllllllllpp..
....pppppppp....
................
..pllllp........
..pppppppp......
..plllllpp......
..pppppp........
"""
AIM_MEMOS4 = """
..pppppp........
..plllpr........
..pppppp........
................
....pppppppp....
....pllllpprr...
....pppppppp....
................
....pppppppp....
....pllllpprr...
....pppppppp....
................
..pppppp........
..plllpr........
..pppppp........
................
"""
AIM_SLIDE = """
................
................
................
................
...ppppppppp....
...pmmmmmMMMpp..
...pmmmmMMMMppp.
...pppppppppppr.
...pMMMmmmmmppp.
...pMMMMmmmmpp..
...ppppppppp....
................
................
................
................
................
"""
AIM_ENVELOPES = """
..eeeeeee.......
..eEeeeEeE......
..eeEErEEe......
..EEEEEEEE......
................
.....eeeeeeeee..
.....eEeeeeeEeee
.....eeEEErEEeee
.....eeeEEEEeee.
.....EEEEEEEEE..
................
..eeeeeee.......
..eEeeeEeE......
..eeEErEEe......
..EEEEEEEE......
................
"""
AIM_PROMPTS = """
..pppp..........
..pbbp...pppp...
..pppp...pbbpp..
.........ppppp..
...ppppp........
...pbbbpp.......
...pbbbppp......
...pppppppp.....
...ppppppp......
.........ppppp..
..pppp...pbbpp..
..pbbp...pppp...
..pppp..........
................
................
................
"""


def aim_art(txt):
    rows = txt.strip("\n").split("\n")
    a = np.zeros((16, 16, 4), np.uint8)
    for y, r in enumerate(rows[:16]):
        for x, ch_ in enumerate(r[:16]):
            if ch_ != ".":
                a[y, x] = (*AIM_PAL[ch_], 255)
    return outline(np.pad(a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]


# ------------------------------------------------------------------ the three humans
COAT, COAT_SH, COAT_HI = (232, 236, 242), (176, 184, 206), (255, 255, 255)
SHIRT_V, SHIRT_V_SH = (128, 84, 204), (92, 58, 156)


def onderzoeker_detail(t, cx, y0, y1, hip, p, ch):
    """A lab coat over a violet shirt: the shirt in the open front, two lapels, a violet lanyard
    to a white badge, a breast pocket with two pens, the coat's front edge down to a split hem."""
    M_ = Cell.M
    for i in range(9):                                       # the violet shirt in the coat's V
        hw = max(0, 2 - i // 3)
        rect(t, cx + 1 - hw, y0 + i, cx + 2 + hw, y0 + i, SHIRT_V)
        px(t, cx + 2 + hw, y0 + i, SHIRT_V_SH, True)
        px(t, cx - hw, y0 + i, COAT_HI, True); px(t, cx + 3 + hw, y0 + i, COAT_SH, True)
    for i in range(1, 6):                                    # the lanyard and its badge
        px(t, cx - 1 + (i + 1) // 3, y0 + i, (154, 107, 255)); px(t, cx + 4 - (i + 1) // 3, y0 + i, (154, 107, 255))
    rect(t, cx + 1, y0 + 6, cx + 3, y0 + 8, (250, 250, 246))
    px(t, cx + 2, y0 + 7, (154, 107, 255))
    for y in range(y0 + 9, y1 + 1):                          # the front edge of the coat
        px(t, cx + 2, y, COAT_SH, True)
    rect(t, cx - 5, y0 + 5, cx - 3, y0 + 5, COAT_SH)          # the breast pocket and two pens
    px(t, cx - 5, y0 + 4, (64, 96, 200)); px(t, cx - 3, y0 + 3, (226, 56, 66)); px(t, cx - 3, y0 + 4, (226, 56, 66))
    py = hip - 1
    for x in range(cx - 6, cx - 2):                          # a hip pocket
        px(t, x, py, COAT_SH, True)
    xs = np.nonzero(t[y1 + M_, :, 3])[0] - M_
    if len(xs):                                              # the hem: a darker line, split at the front, the corners off
        for x in range(xs.min(), xs.max() + 1):
            px(t, x, y1, COAT_SH, True)
        t[y1 + M_, cx + 2 + M_] = 0; t[y1 + M_, cx + 3 + M_] = 0
        t[y1 + M_, xs.min() + M_] = 0; t[y1 + M_, xs.max() + M_] = 0


SG, SG_SH, SG_HI = (78, 160, 128), (50, 114, 96), (160, 216, 186)          # the Greats' sea-green
LAV_K = 0.45                    # (art fix round 2) the violet half lifted to a light lavender: it reads on the violet lab floor


def lift(c, k=LAV_K):
    return tuple(int(round(v + (255 - v) * k)) for v in c)


def unlift(c, k=LAV_K):
    return tuple(min(255, max(0, int(round((v - 255 * k) / (1 - k))))) for v in c)


def lavender_to_green(c):
    """A lavender of the Synergy's light half as the sea-green of its other half: back to the violet it
    was lifted from, then through violet_to_green, so the green half stays the green it always was."""
    h, s, v = rgb2hsv(c)
    if not (0.62 <= h <= 0.85 and s > 0.1):
        return c
    return violet_to_green(unlift(c))


SV, SV_SH, SV_HI = lift((124, 94, 204)), lift((86, 62, 152)), lift((172, 148, 238))     # the Outer Ones' violet, as lavender


def synergie_detail(t, cx, y0, y1, hip, p, ch):
    """One jacket of two departments: the near half sea-green, the far half violet, a seam of
    shade down the middle, two lanyards (one of each colour) to two badges, a belt."""
    M_ = Cell.M
    split = cx
    mask = np.zeros(t.shape[:2], bool)
    mask[:, :split + M_] = True
    remap(t, lavender_to_green, mask)
    for y in range(y0 + 1, y1 + 1):                          # the seam where the two halves meet
        px(t, split, y, (40, 34, 60), True)
    for i in range(5):                                       # the shirt collar: white, small
        hw = max(0, 1 - i // 2)
        rect(t, split - hw, y0 + i, split + hw, y0 + i, (244, 244, 240))
    px(t, split, y0 + 1, (40, 34, 60))
    for i in range(1, 7):                                    # two lanyards
        px(t, split - 1 - i // 2, y0 + i, (120, 230, 170), True)
        px(t, split + 1 + i // 2, y0 + i, (104, 64, 196), True)
    rect(t, split - 5, y0 + 7, split - 3, y0 + 9, (250, 250, 246)); px(t, split - 4, y0 + 8, SG)
    rect(t, split + 3, y0 + 7, split + 5, y0 + 9, (250, 250, 246)); px(t, split + 4, y0 + 8, SV)
    by = hip - 1
    xs = np.nonzero(t[by + M_, :, 3])[0] - M_
    if len(xs):
        for x in range(xs.min(), xs.max() + 1):
            px(t, x, by, (52, 44, 62), True)
        px(t, split + 1, by, (226, 200, 120), True)


def _swap_arm(key, a):
    if key == "a":                                           # the near sleeve is the sea-green half
        remap(a, lavender_to_green)
    return a


SNEAKER = dict(shoe=(240, 244, 248), shoe_sh=(184, 192, 208), shoe_hi=(255, 255, 255))
LOAFER = dict(shoe=(132, 76, 52), shoe_sh=(96, 54, 42), shoe_hi=(196, 128, 90))


def _swap_leg(key, a):
    if key != "a":
        return a
    remap(a, lavender_to_green)                              # the near trouser leg: sea-green
    pairs = {}
    for k in ("shoe", "shoe_sh", "shoe_hi"):                 # and a white sneaker on that foot (the sole stays: stride.py)
        pairs[LOAFER[k]] = SNEAKER[k]
        pairs[tone(LOAFER[k], 1)] = tone(SNEAKER[k], 1)
        pairs[tone(LOAFER[k], -1)] = tone(SNEAKER[k], -1)
    return remap(a, lambda c: pairs.get(c, c))


CARD_BROWN = (150, 62, 72)


def ethicus_detail(t, cx, y0, y1, hip, p, ch):
    """A buttoned cardigan in three values over a cream shirt and a green knitted tie; the ribbed
    hem, two big buttons, a pocket on the near side."""
    M_ = Cell.M
    cream, cream_sh = (250, 240, 214), (220, 204, 176)
    tie, tie_sh = (60, 130, 96), (40, 92, 70)
    for i in range(7):
        hw = max(0, 2 - i // 3)
        rect(t, cx + 1 - hw, y0 + i, cx + 2 + hw, y0 + i, cream)
        px(t, cx + 2 + hw, y0 + i, cream_sh, True)
        px(t, cx - hw, y0 + i, ch.top_hi, True); px(t, cx + 3 + hw, y0 + i, ch.top_sh, True)
    for i in range(1, 8):
        px(t, cx + 1, y0 + i, tie); px(t, cx + 2, y0 + i, tie_sh if i > 1 else tie)
    for y in range(y0 + 7, y1):                              # the buttoned front
        px(t, cx + 2, y, ch.top_sh, True)
    for by in (y0 + 8, y0 + 11):
        px(t, cx + 1, by, (236, 210, 150), True)
    rect(t, cx - 6, hip - 4, cx - 3, hip - 4, ch.top_sh)      # the pocket
    xs = np.nonzero(t[y1 + M_, :, 3])[0] - M_
    if len(xs):                                              # the ribbed hem: two rows, ribs of shade
        for x in range(xs.min(), xs.max() + 1):
            px(t, x, y1, ch.top_sh if x % 2 else tone(ch.top_sh, -0.5), True)
            px(t, x, y1 - 1, ch.top_sh, True)


R_SHOE = dict(shoe=(92, 96, 126), shoe_sh=(64, 66, 92), shoe_hi=(150, 156, 190), sole=(40, 36, 52))


RIM_K = 0.42                    # how far a top-left edge pixel goes toward the light
LIFT_K = 0.20                   # how far a dark midtone is lifted on stage 3
LIGHT = np.array([255, 250, 238], float)


def finish(sheet, st, cell):
    """Stage 3 on the R&D floor's dark violet floor (agy's review of the in-game screenshots): the
    darker midtones lifted a step and a 1 px light rim on the top-left edges, as the player has, so
    the maroon cardigan, the violet half of the Synergy and the machines' casters do not melt into
    the floor. Per cell; the ink outline, the tell contours, the possessed teal and the death glitch
    colours are left alone, and no pixel may cross the game's glow rule by it. Stage 0 is untouched."""
    if st != 3:
        return sheet
    CW, CH = cell
    out = sheet.copy()
    tells = {tuple(c) for c in TELLS.values()}
    for r in range(sheet.shape[0] // CH):
        for c in range(sheet.shape[1] // CW):
            a = sheet[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]
            if not a[..., 3].any():
                continue
            solid = a[..., 3] > 0
            rgb = a[..., :3].astype(int)
            ink = solid & (rgb == np.array(INK)).all(-1)
            for tc in tells:
                ink |= solid & (rgb == np.array(tc)).all(-1)
            keep = ink | is_glow(a) | is_mint(a) | tentish(a)
            empty = ~solid
            outer = ink & (np.roll(empty, 1, 0) | np.roll(empty, -1, 0) | np.roll(empty, 1, 1) | np.roll(empty, -1, 1))
            left = np.zeros_like(outer); left[:, 1:] = outer[:, :-1]
            up = np.zeros_like(outer); up[1:] = outer[:-1]
            rimm = solid & ~keep & (left | up)
            lum_ = rgb @ np.array([0.299, 0.587, 0.114])
            lift = solid & ~keep & (lum_ > 24) & (lum_ < 150)
            b = a.copy().astype(float)
            b[lift, :3] += (LIGHT - b[lift, :3]) * LIFT_K * ((150 - lum_[lift]) / 126.0)[:, None]
            b[rimm, :3] += (LIGHT - b[rimm, :3]) * RIM_K
            b = np.clip(np.rint(b), 0, 255).astype(np.uint8)
            flip = is_glow(b) != is_glow(a)
            b[flip] = a[flip]
            out[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = b
    return out


def _define():
    global ON, SY, ET, HOOFD
    ON = Char(name="onderzoeker", neck=34, hip=48, skirt=7, ws=5, ww=5, wh=7, leg=12, leg_w=3, arm=11,
              top=COAT, top_sh=COAT_SH, top_hi=COAT_HI, sleeve=COAT, cuff=SHIRT_V,
              pants=(76, 74, 108), pants_sh=(54, 52, 80), shoe_h=3, shoe_len=5, detail=onderzoeker_detail,
              arms=w(a=w(h=(-6, 10), el="back"), b=w(h=(4, 6), z=71)), **R_SHOE)
    SY = Char(name="synergie", neck=36, hip=50, skirt=1, ws=8, ww=7, wh=7, leg=10, leg_w=4, arm=11,
              top=SV, top_sh=SV_SH, top_hi=SV_HI, sleeve=SV, cuff=(244, 244, 240),
              pants=lift((84, 70, 130)), pants_sh=lift((60, 50, 100)), sole=(40, 30, 38), shoe_h=3, shoe_len=6,
              detail=synergie_detail, arm_hook=_swap_arm, leg_hook=_swap_leg,
              arms=w(a=w(h=(-8, 10), el="back"), b=w(h=(6, 8), el="fwd")), **LOAFER)
    ET = Char(name="ethicus", neck=37, hip=51, skirt=2, ws=9, ww=9, wh=10, belly=1, leg=9, leg_w=4, arm=10, arm_w=4,
              top=CARD_BROWN, top_sh=(106, 40, 54), top_hi=(196, 104, 110), sleeve=CARD_BROWN, cuff=(250, 240, 214),
              pants=(96, 96, 112), pants_sh=(70, 70, 86), shoe=(84, 56, 44), shoe_sh=(60, 40, 34), shoe_hi=(150, 104, 80),
              sole=(34, 26, 30), shoe_h=3, shoe_len=6, detail=ethicus_detail,
              arms=w(a=w(h=(-9, 9), el="back"), b=w(h=(9, 9), el="fwd", z=72)))
    # the Head of R&D (canteen host, an NPC strip of 43 x 61 cells; never possessed): the lab coat over a turtleneck
    # (a head a size up, as the old NPC strips have their bigger heads: hair, cheek and jaw rows doubled)
    HD.HEADS["hoofd_big"] = HD.grown(HD.HEADS["hoofd"], cols=(5, 12, 13), rows=(2, 10, 12))
    HOOFD = Char(name="hoofd_big", neck=29, hip=44, skirt=7, ws=8, ww=8, wh=10, belly=1, leg=14, leg_w=4, arm=11, arm_w=4,
                 top=COAT, top_sh=COAT_SH, top_hi=COAT_HI, sleeve=COAT, cuff=(60, 62, 92),
                 pants=(84, 80, 96), pants_sh=(60, 58, 72), shoe_h=3, shoe_len=6, detail=hoofd_detail,
                 arms=w(a=w(h=(-7, 10), el="back"), b=w(h=(6, 6), z=71)), **R_SHOE)
    for t_ in (ON, SY, ET, PROTO, BUDDY, BUDDY_CRACKED):
        t_.post = finish
    globals()["RND_TYPES"] = [
        ("de-onderzoeker", (44, 64), 13, (0, 3), ON, onderzoeker_rows),
        ("de-synergie", (44, 64), 13, (0, 3), SY, synergie_rows),
        ("de-ethicus", (44, 64), 13, (0, 3), ET, ethicus_rows),
        ("de-prototype", (44, 64), 13, (0, 3), PROTO, prototype_rows),
        ("boss-buddy", (56, 80), 17, (0, 3), BUDDY, buddy_rows),                 # (rows 13-16: sets D and E)
        ("boss-buddy-cracked", (56, 80), 17, (0, 3), BUDDY_CRACKED, buddy_rows),
    ]


def hoofd_detail(t, cx, y0, y1, hip, p, ch):
    """The lab coat open over a dark turtleneck, a pen in the pocket, the coat's edge and hem."""
    M_ = Cell.M
    neck, neck_sh = (60, 62, 92), (42, 44, 68)
    for i in range(10):
        hw = max(1, 3 - i // 3)
        rect(t, cx + 1 - hw, y0 + i, cx + 2 + hw, y0 + i, neck)
        px(t, cx + 2 + hw, y0 + i, neck_sh, True)
        px(t, cx - hw, y0 + i, COAT_HI, True)
    rect(t, cx - 1, y0, cx + 4, y0 + 1, neck)                 # the roll of the collar
    for y in range(y0 + 10, y1 + 1):
        px(t, cx + 2, y, COAT_SH, True)
    rect(t, cx - 5, y0 + 5, cx - 3, y0 + 5, COAT_SH)
    px(t, cx - 4, y0 + 4, (64, 96, 200))
    xs = np.nonzero(t[y1 + M_, :, 3])[0] - M_
    if len(xs):
        for x in range(xs.min(), xs.max() + 1):
            px(t, x, y1, COAT_SH, True)
        t[y1 + M_, xs.min() + M_] = 0; t[y1 + M_, xs.max() + M_] = 0


def onderzoeker_rows():
    CLIP = lambda at="b", x=1, y=0, z=73, **kw: T("clipboard", at, x, y, z, **kw)
    flask = lambda x=0, y=-4, **k: T("flask", "a", x, y, 75, **k)
    # (fix round, agy: she must read as the flask thrower; art fix round 2: acid green) a glowing flask in the near hand in idle, walk and run
    lit = lambda x=0, y=-4, **k: [T("flask", "a", x, y, 77, **k), T("fglow", "a", x, y + 1, 78)]
    idle = [
        w(arms=w(a=w(h=(-7, 9), el="back")), things=[CLIP()] + lit()),
        w(bob=1, head=(1, 1), arms=w(a=w(h=(-7, 9), el="back")), things=[CLIP()] + lit()),
        # holds the flask up to the light, peering at it over her goggles
        w(head=(1, -1), arms=w(a=w(h=(6, -6), el="down", z=76), b=w(h=(7, 3), z=71)), things=[CLIP(x=1, y=-1)] + lit(0, -4)),
        # gives it a swirl at her chest, a foot tapping
        w(bob=1, head=(1, 2), arms=w(a=w(h=(3, 5), el="down", z=76), b=w(h=(7, 3), z=71)),
          legs=w(b=(4, 0, "up")), things=[CLIP(x=1, y=-1)] + lit(0, -4, tilt=1)),
    ]
    # a quick, slightly hunched lab walk: short brisk steps, the clipboard held up to read, the coat swinging
    walk = gait(stride=7, step=5, lift=4, dip=1, up=0, nod=0, cloth=1,
                arms=lambda p, i: w(a=w(h=(int(round(7 * p)) - 3, 10 - int(round(2 * abs(p)))), el="back" if p <= 0 else "down"),
                                    b=w(h=(6, 4), el="fwd", z=71)),
                things=lambda p, i: [CLIP(x=1, y=-1)] + lit(), extra=lambda p, i: w(hunch=1, head=(1, 1)))
    run = sprint(reach=7, step=14, kick=5, knee=4, air=2, dip=1, hunch=3, shift=2, head=(3, 1), far=False,
                 fwd=(0, 3), mid=(12, 2), rear=(-11, 4),
                 things=lambda i: [T("clipboard", "b", 0, -2, 75)] + lit() + ([SPEED(-15, 2)] if i % 2 else []),
                 extra=lambda i: w(arms=w(b=w(h=(6, 6), el="fwd", z=74))))
    pages = lambda pts: T("sheets", "a", 0, 0, 75, pts=pts, w=5, h=6, band=(154, 107, 255))
    tuck = lambda: T("clipboard", "b", 0, 1, 72)
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the flask: taken from the coat, the cap given a twist, held up high behind the head; a look over the goggles
        windup=build(AIMED, w(arms=w(a=w(h=(-4, 6), el="down", z=76)), add=[flask(0, -3), tuck()]),
                     w(bob=1, head=(1, 1), arms=w(a=w(h=(-11, 6), el="back", z=70)),
                       add=[flask(0, -4, tilt=1), tuck(), T("puffs", "a", 3, -10, 80, pts=((0, 0, 1), (2, -2, 1)), col=(200, 255, 130))]),
                     # (the held tell: an underarm lob, not an overhead throw: the flask hand swung low behind the hip,
                     # a crouch, the other hand pointing; it reads apart from the fan's high flat wind-up)
                     w(bob=3, hunch=1, head=(0, 1), arms=w(a=w(h=(-13, 10), el="back", hand="open_l", z=10)), add=[tuck()])),
        attack=build(AIMED[3:], w(arms=w(a=w(h=(13, -7), el="down", hand="open", z=72, smear=(-10, 12))), add=[tuck()]),
                     w(add=[tuck()]),
                     w(add=[T("clipboard", "f", 12, -5, 15, flat=False)])),
        # the results: a spread of pages wound far back
        windup_b=build(FAN, w(add=[pages(((-3, -4),)), tuck()]), w(add=[pages(((-5, -6), (-1, -5))), tuck()]),
                       w(add=[tuck()])),
        attack_b=build(FAN[3:], w(add=[tuck()]), w(add=[tuck()]), None),
    )
    rows.update(common(dict(
        hold=w(arms=w(b=w(h=(4, 5), el="fwd", z=74)), add=[T("clipboard", "s", 3, 7, 73)]),
        hit1=w(add=[T("clipboard", "b", 1, -6, 75)]),
        fly=w(add=[T("clipboard", "s", 12, -12, 75, flat=False)]),
        dangle=w(add=[T("clipboard", "b", 0, 6, 72)]),
        rage=w(arms=w(b=w(h=(9, 4), el="fwd"))),
    )))
    rows["turn"] = turned(ON, arms=w(b=w(h=(3, 6), el="fwd", z=74)), things=[T("clipboard", "s", 0, 7, 73)])
    rows["tells"] = dict(windup="shot", windup_b="shot")
    rows["aim"] = dict(A=("a", "flask"), B=("a", "pages3"))
    return rows


def _with_tape(rows, keys):
    """The red tape from the Synergy's near wrist in every listed row (snapped short once freed)."""
    for k in keys:
        for f in rows.get(k, []):
            if isinstance(f, dict):
                hand = "a"
                # (CI, test_v14_art: a frame may not touch its cell's sides) a tape 7 px long, never 10
                pts = ((-2, 2), (-4, 4), (-6, 5), (-7, 5)) if f.get("hop", 0) == 0 else ((-2, 1), (-4, 1), (-6, 0), (-7, -1))
                f["things"] = list(f.get("things", [])) + [T("tape", hand, 0, 1, 76, pts=pts)]


def synergie_rows():
    # (art fix round 2) the tape dispenser held in both hands in front of the belly: the far hand under it (the
    # grip), the near hand on its back over the roll; the red tape trailing off the back. In the two moves the far
    # hand keeps it (spread wide in A, held at the chest in B) and the near hand does the throwing.
    D = lambda x=0, y=0, z=77, **kw: T("dispenser", "b", x, y, z, **kw)
    BOTH = w(a=w(h=(2, 9), el="down", hand="open", z=78), b=w(h=(8, 9), el="fwd", z=72))
    flat = ((-2, 1), (-4, 1), (-6, 0), (-7, -1))
    idle = [
        w(arms=BOTH, things=[D()]),
        w(bob=1, head=(1, 1), arms=BOTH, things=[D()]),
        # tugs a length of tape off the roll with the near hand, a big grin: more alignment
        w(bob=1, head=(1, 1), mouth="open", arms=w(a=w(h=(-5, 4), el="back", hand="open_l", z=78), b=w(h=(8, 8), el="fwd", z=72)),
          things=[D(trail=((-3, -2), (-5, -4), (-8, -5)))]),
        # holds it up proudly in both hands, at the chest, a foot tapping
        w(head=(1, -1), arms=w(a=w(h=(3, 4), el="down", hand="open", z=78), b=w(h=(9, 4), el="fwd", z=72)),
          legs=w(b=(4, 0, "up")), things=[D()]),
    ]
    walk = gait(stride=7, step=5, lift=4, dip=2, up=-1, nod=0,           # a bouncy, overeager step, the dispenser carried before it
                arms=lambda p, i: w(a=w(h=(2, 9 - int(round(abs(p)))), el="down", hand="open", z=78),
                                    b=w(h=(8, 9 - int(round(abs(p)))), el="fwd", z=72)),
                things=lambda p, i: [D()])
    run = sprint(reach=7, step=15, kick=5, knee=4, air=2, dip=1, hunch=3, shift=2, head=(3, 1), near=False, far=False,
                 fwd=(0, 3), mid=(13, 1), rear=(-13, 4),
                 things=lambda i: [D(trail=flat if i % 2 else ((-2, 2), (-4, 3), (-7, 3)))] + ([SPEED(-15, 2)] if i % 2 else []),
                 extra=lambda i: w(arms=w(a=w(h=(4, 5), el="down", hand="open", z=78), b=w(h=(10, 5), el="fwd", z=72))))
    memos = lambda pts: T("sheets", "a", 0, 0, 75, pts=pts, w=5, h=6)
    rows = dict(
        idle=idle, walk=walk, run=run,
        # A: the memo fan opens WIDE: both arms spread out to the sides, two memos in the near hand, the dispenser
        # swung out in the far one, the chest thrown out; then the near arm sweeps in, flinging four
        windup=[
            w(bob=2, puff=1, legs=w(a=(-6, 0), b=(6, 0)), arms=w(a=w(h=(-9, 4), el="back", z=72), b=w(h=(9, 3), el="fwd", z=72)),
              things=[memos(((-3, -4),)), D(trail=((-2, 2), (-4, 3), (-6, 3)))]),
            w(bob=1, puff=2, hunch=-1, legs=w(a=(-8, 0), b=(8, 0)), mouth="open",
              arms=w(a=w(h=(-13, -1), el="up", z=72), b=w(h=(12, 4), el="down", z=72)),
              things=[memos(((-5, -6), (-2, -4))), D(0, 0, trail=((-2, 3), (-3, 6), (-5, 8)))]),
            w(tell="shot", toes=1, puff=3, hunch=-2, head=(0, -1), mouth="huge", eyes="angry", legs=w(a=(-9, 0), b=(9, 0)),
              arms=w(a=w(h=(-15, -6), el="up", hand="open_l", z=72), b=w(h=(14, 5), el="down", z=72)),
              things=[D(-1, 0, trail=((-2, 3), (-3, 6), (-4, 9)))]),
        ],
        attack=[
            w(hipx=2, bob=2, hunch=2, head=(2, 2), mouth="yell", eyes="angry", legs=w(a=(-9, 1, "down"), b=(8, 0)),
              arms=w(a=w(h=(12, 2), el="down", hand="open", z=72, smear=(-12, -8)), b=w(h=(10, 6), el="down", z=73)),
              things=[ARC(0, 2, 15, -80, 12), D(trail=flat)]),
            mrg(build(FAN[3:], None)[1], arms=w(b=w(h=(-6, 8), el="back", z=10)), add=[T("dispenser", "b", 0, 0, 9, trail=flat)]),
            mrg(RECOVER, add=[T("dispenser", "b", 0, 0, 77, trail=((-2, -2), (-4, -3), (-7, -3)))]),
        ],
        # B: one quick aimed slide, a tight silhouette: the slide held at the chest beside the dispenser, then flicked
        # off a straight near arm while the far hand hugs the dispenser to the chest
        windup_b=[
            w(hipx=-1, legs=w(a=(-5, 0), b=(5, 0)), arms=w(a=w(h=(2, 6), el="down", z=78), b=w(h=(8, 7), el="fwd", z=72)),
              things=[T("card", "a", 0, -2, 79), D()]),
            w(hipx=-1, bob=1, legs=w(a=(-6, 0), b=(6, 0)), eyes="angry",
              arms=w(a=w(h=(-3, 2), el="back", z=78), b=w(h=(8, 6), el="fwd", z=72)), things=[T("card", "a", 0, -2, 79), D()]),
            w(tell="shot", hipx=-1, bob=1, head=(1, 0), eyes="angry", legs=w(a=(-6, 0), b=(6, 0)),
              arms=w(a=w(h=(-8, 0), el="back", hand="open_l", z=78), b=w(h=(9, 5), el="fwd", z=72)), things=[D()]),
        ],
        attack_b=[
            w(hipx=2, bob=1, head=(2, 1), mouth="open", eyes="angry", legs=w(a=(-8, 1, "down"), b=(7, 0)),
              arms=w(a=w(h=(15, -1), el="down", hand="open", z=78, smear=(-6, 2)), b=w(h=(8, 6), el="fwd", z=72)), things=[D(trail=flat)]),
            w(hipx=2, bob=2, drop=1, hunch=2, head=(2, 2), legs=w(a=(-8, 2, "down"), b=(7, 0)),
              arms=w(a=w(h=(10, 6), el="down", hand="open", z=78), b=w(h=(6, 8), el="fwd", z=72)), things=[D(z=74)]),
            mrg(RECOVER, add=[T("dispenser", "b", 0, 0, 77, trail=((-2, -2), (-4, -3), (-7, -3)))]),
        ],
    )
    rows.update(common(dict(
        hold=w(add=[D()]),
        hit1=w(add=[D(0, -2, trail=flat)]),
        fly=w(add=[T("dispenser", "s", 12, -12, 75, trail=((-2, 1), (-4, 3), (-6, 6), (-7, 9)))]),
        dangle=w(add=[D(0, 3, trail=((-2, 1), (-4, 2), (-6, 2)))]),
    )))
    for f in rows["surprised"][4:]:                          # (the roar's far hand flung wide: the dispenser hangs from it, in the cell)
        f["things"] = [dict(t_, x=-3, y=6) if t_["kind"] == "dispenser" else t_ for t_ in f["things"]]
    rows["turn"] = turned(SY, arms=w(a=w(h=(-3, 9), el="down", hand="open", z=78), b=w(h=(3, 9), el="fwd", z=72)),
                          things=[T("dispenser", "b", -1, 0, 77)])
    rows["tells"] = dict(windup="shot", windup_b="shot")
    rows["aim"] = dict(A=("a", "memos4"), B=("a", "slide"))
    return rows


def ethicus_rows():
    ST = lambda x=0, y=0, z=75, **kw: T("stamp", "b", x, y, z, **kw)
    idle = [
        w(things=[ST()]),
        w(bob=1, head=(1, 1), things=[ST()]),
        # breathes on the stamp: held up to his mouth, a puff
        w(head=(1, 0), mouth="o", arms=w(b=w(h=(10, 1), el="fwd", z=72)),
          things=[ST(), T("puffs", "b", -4, -3, 80, pts=((0, 0, 2), (-2, -2, 1)), col=(226, 232, 244))]),
        # pats the rubber with his palm, satisfied
        w(bob=1, head=(1, 1), arms=w(a=w(h=(6, 10), el="down", hand="open", z=76), b=w(h=(9, 7), el="fwd", z=72)),
          legs=w(b=(4, 0, "up")), things=[ST()]),
    ]
    # an unhurried committee walk: short steps, the stamp carried before him like a mace
    walk = gait(stride=6, step=4, lift=3, dip=1, up=0, nod=1,
                arms=lambda p, i: w(a=w(h=(-9 + int(round(4 * p)), 9), el="back"), b=w(h=(9, 9), el="fwd", z=72)),
                things=lambda p, i: [ST()], extra=lambda p, i: w(hunch=-1))
    run = sprint(reach=6, step=13, kick=4, knee=3, air=2, dip=1, hunch=3, shift=2, head=(3, 2), far=False,
                 fwd=(0, 3), mid=(12, 2), rear=(-12, 4),
                 things=lambda i: [ST(0, 1)] + ([SPEED(-15, 3)] if i % 2 else [DUST((-9, -1, 2), (-12, -3, 1))]),
                 extra=lambda i: w(arms=w(b=w(h=(9, 8), el="fwd", z=72)), mouth="open"))
    env = lambda pts: T("envelopes", "a", 0, 0, 75, pts=pts)
    low = lambda: T("stamp", "b", 0, 0, 72, big=True)
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the approval: he breathes on the stamp, raises it in both hands, then holds it high over his head
        windup=[
            w(bob=2, head=(1, 0), mouth="o", legs=w(a=(-6, 0), b=(5, 0)),
              arms=w(a=w(h=(6, 5), el="down", hand="open", z=76), b=w(h=(10, 1), el="fwd", z=72)),
              things=[ST(), T("puffs", "b", -4, -3, 80, pts=((0, 0, 2), (-2, -2, 1), (-1, -4, 1)), col=(226, 232, 244))]),
            w(bob=-1, legs=w(a=(-5, 0), b=(4, 0)), head=(0, -1),
              arms=w(a=w(h=(-10, 1), el="back", hand="open_l", z=72), b=w(h=(13, -7), el="fwd", z=72)), things=[ST(0, 0)]),
            w(tell="soft", toes=2, head=(-1, -1), mouth="open", legs=w(a=(-5, 0), b=(4, 0)),
              arms=w(a=w(h=(-12, -6), el="up", hand="open_l", z=72), b=w(h=(12, -18), el="fwd", z=72)), things=[ST(0, 0)]),
        ],
        # down it comes on the air in front of him: a thump, the green tick of approval
        attack=[
            w(hipx=2, bob=3, hunch=2, head=(2, 2), mouth="yell", legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(8, 0), el="down", z=72), b=w(h=(12, 0), el="down", z=73, smear=(5, -18))),
              things=[ST(), T("tick", "b", 0, -12, 84), T("lines", "b", 0, 12, 82,
                                                         pts=((-9, 0, 3, False), (7, 0, 3, False), (-6, 3, 2, False), (5, 3, 2, False)),
                                                         col=(255, 244, 170))]),
            w(hipx=3, bob=3, drop=1, hunch=3, head=(3, 3), mouth="open", legs=w(a=(-9, 1, "down"), b=(8, 0)),
              arms=w(a=w(h=(7, 6), el="down", z=72), b=w(h=(11, 5), el="down", z=73)),
              things=[ST(), T("tick", "b", 0, -18, 84)]),
            mrg(RECOVER, add=[T("stamp", "f", 12, -10, 15, big=True)]),
        ],
        # the envelopes: a spread of approvals wound far back, the stamp lowered at his side
        windup_b=build(FAN, w(add=[env(((-3, -4),)), low()]), w(add=[env(((-6, -6), (-2, -5))), low()]),
                       w(arms=w(b=w(h=(10, -2), hand="fist")), add=[low()])),
        attack_b=build(FAN[3:], w(arms=w(b=w(h=(-10, 5), z=10, hand="fist")), add=[T("stamp", "b", 0, 0, 9)]),
                       w(add=[T("stamp", "b", 0, 0, 9)]), None),
    )
    rows.update(common(dict(
        hold=w(arms=w(b=w(h=(7, 8), el="fwd", z=74)), add=[ST()]),
        hit1=w(add=[T("stamp", "b", 0, -4, 75)]),
        fly=w(add=[T("stamp", "s", 13, -16, 75)]),
        dangle=w(add=[T("stamp", "b", 0, 2, 72)]),
        rage=w(add=[ST(0, -2)]),
    )))
    rows["turn"] = turned(ET, arms=w(b=w(h=(6, 9), el="fwd", z=74)), things=[T("stamp", "b", 0, 0, 75)])
    rows["tells"] = dict(windup="soft", windup_b="shot")
    rows["aim"] = dict(B=("a", "envelopes3"))
    return rows


def hoofd_frames():
    """The Head of R&D's four idle frames (an NPC strip): a coffee mug held to the chest, a sip,
    a guilty glance away, a shrug."""
    MUG = lambda x=3, y=-3, **kw: T("mug", "b", x, y, 75, **kw)
    return [
        w(eyes="plain", things=[MUG()]),
        w(eyes="plain", bob=1, head=(0, 1), things=[MUG()]),
        w(eyes="plain", head=(1, 0), arms=w(b=w(h=(8, -3), el="fwd", z=72)), things=[MUG(2, -2)]),
        w(eyes="plain", head=(-1, 1), mouth="o", arms=w(a=w(h=(-10, 4), el="back", hand="open_l"), b=w(h=(9, 4), el="fwd")),
          things=[MUG(3, -3)]),
    ]


# machines: see rnd_machines.py (imported below so the module stays readable)
from rnd_machines import *  # noqa: E402,F401,F403
