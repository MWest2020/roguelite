"""Nyarlathotep, "Interim Chief Transformation Officer": the floor 15 boss (docs/plans/lore-q3.md 6.2).

Drawn by the v0.17 part rig (build.py `render`), like the Manager and HR: two-bone limbs from planted
feet, an upright torso carried by the hips (a tailored suit by `torso_cut`), the head from a colour map,
every part outlined in ink. Nothing is ever sheared, leaned, tilted or turned (Mark: "cursief trekken
slaat nergens op"): poses come from the hips, bent knees, a drawn torso, squash and stretch, the arms; his
spin is drawn as facing frames (side, front, back), never as a rotation.

Tall and slim (a small head, about three heads tall, taller than the Manager), an immaculate dark suit
with a violet pocket square, a headset microphone, white presenter's gloves and a visitor badge on a
lanyard (a pictogram, no text). Where a face should be: a starfield, with two teal points for eyes (the
game's possessed glow). In front of it, a mask on a stick, one per phase; the stick (2 px of brass) runs from the
mask to the far hand wherever that hand goes. Art round 4: the mask never leaves the face before the unmasked phase
(under a mask the head has no starfield at all, `nyarl_m`), the suit is a value step lighter with a cool lilac rim
(`rim_pass`), and every mask is 15-21 px with a silhouette of its own.

  boss-nyarl-lean       a white oval mask with a big green up-arrow; a telescopic pointer.
                        A = sweeps the pointer sideways (a gap wall of Gantt bars), B = a sprinter's crouch
                        and a briefcase snap (a dash).
  boss-nyarl-team       a round gold mask cut into six pie wedges; a talking stick.
                        A = claps twice overhead (calls two volunteers), B = the rally: the talking stick raised high,
                        the far hand out in front, palm forward, then the stick pumped with a burst of gold.
  boss-nyarl-candour    an angular terracotta mask, cracked, with a keyhole mouth; a microphone stand (2 px chrome).
                        A = lifts the mic stand in both hands (a hop slam), B = plants it and spins on one
                        heel (a double spiral): side, front, back, side.
  boss-nyarl-digital    a wide chrome visor-mask with a teal and violet band (a scan runs along it); the pointer.
                        A = sights along the pointer (an aimed 3-burst; aim cell
                        `ldiamond3`), B = the coat flares open on its violet lining (a 3-wall bounce charge).
  boss-nyarl-unmasked   no mask: the empty suit, a starfield face, violet static floating round him.
                        A = rises out of the floor (the eruption slam), B = a wide crescent spiral.
  Every sheet: C (rows 9-10) = the mask swap and sink: a keynote bow, the sleeve drawn across the face,
  then he sinks into his own shadow (the third frame almost gone into the floor). Death: the mask and
  the lanyard fly, the AI is pushed out, then the empty suit sags, folds and lies folded; the lanyard
  and a signed resignation letter are the dropped prop (row 11, frame 6).

Also here: `props/nyarl-bulge.png` (the crawl under the carpet), `props/audience.png` (the possessed
audience seen from behind), the item icon `props/icon-duizendste-masker.png` and the walk strips
(nyarl_extras.py writes them). No text, letter or digit anywhere. No image model, no reference images.
Deterministic: the only random draws (the death glitch) use build.py's fixed seeds.
"""
import math

import numpy as np

import build as B
globals().update({k: v for k, v in vars(B).items() if not k.startswith("__")})      # the rig, the poses, the helpers
import heads as HD  # noqa: E402
import rnd as R  # noqa: E402

# ------------------------------------------------------------------ palette
# (art round 4: the suit a value step up, so it parts from the lab's dark violet carpet at 1x; a cool lilac rim, `rim_pass`)
SUIT, SUIT_SH, SUIT_HI = (84, 84, 130), (56, 56, 90), (142, 144, 198)       # midnight blue, lit planes for the dark floor
RIM_HI, RIM_LO = (196, 184, 250), (134, 124, 196)                           # the lilac rim: top-left edges, the other outer edges
SHIRT, SHIRT_SH = (242, 244, 250), (196, 202, 222)
TIE, TIE_SH = (52, 36, 92), (34, 24, 64)                                    # a near-black violet silk tie
POCKET, POCKET_SH = (176, 120, 255), (124, 76, 214)                         # the violet pocket square
GLOVE, GLOVE_SH = (238, 238, 244), (178, 180, 200)
SHOE, SHOE_SH, SHOE_HI, SOLE = (34, 30, 46), (24, 20, 34), (120, 120, 156), (64, 22, 70)    # (the sole: a colour no one else has, for stride.py)
VOID, VOID_D, NEB = (58, 40, 124), (36, 26, 86), (104, 72, 196)
STAR, STAR_D = (250, 250, 255), (170, 156, 236)
LANYARD = (154, 107, 255)

# ------------------------------------------------------------------ the head: slicked hair, a headset, a starfield for a face
# letters: H hair, h its shade, L its sheen, B the headset (b its light), M the mic boom, o the foam, V the void,
# v its deep, N a nebula, * a star, + a dim star, E the possessed eyes (two teal points; build.py's E is TEAL)
NYARL = """
.......HHHHHH......
.....HHLLLLLLHH....
....HLLLHHHLLLHH...
...HLLHHHHHHHLLHH..
..HHLHHHHHHHHHHHHh.
..HHHHHHHLLLHHHHHh.
.hHHHHHHLLHHhhhhhh.
.hHHHHHHHHhhVVVVVVh
.hHHHHBBHhVVVV+VVVV
.hHHHBbbBVVNNVVVV*V
.hHHHBbbBVVNNNVEEVV
.hHHHHBBVVVVNNVEEVE
..hHHHHMVV+VVVVVVVE
..hhHHVMMVVVVVVVVVV
...hhVVVVMMVVV*VVVv
...hvVVVVVVMMMVVVv.
....vVV*VVVVVVoVVv.
....vvVVVVVVVVVVv..
.....vvVVVV+VVvv...
......vvvVVVVvv....
........vvvvv......
"""
NYARL_T = """
.......HHHHHHH.......
.....HHLLLLLHHHH.....
....HLLHHHHHHHHHH....
...HLHHHHHHHHHHHHH...
..HHHHHHHHHHHHHHHHH..
.BBHHHHHHHHHHHHHHHBB.
.BHHHhhhhhhhhhhhhHHB.
.BHHhVVVVVVVVVVVVhHB.
BbBhVVV+VVVVVVVV*VhBb
BbBVVVNNVVVVVVVVVVVBb
BbBVVNNNVEEVVVEEVVVBb
BbBVVVNNVEEVVVEEVVVBb
.BMVVVVVVVVVVVVVVV+V.
..hMMVVV*VVVVVVVVVVh.
...hVMMMVVVVVVV*VVh..
...hvVVVMMoVVVVVVVv..
....vVVVVVVVVV+VVv...
....vvVVVVVVVVVVvv...
.....vvVVV*VVVVvv....
.......vvvVVVvv......
.........vvvv........
"""
NYARL_BACK = """
.......HHHHHHH.......
.....HHLLLLLHHHH.....
....HLLHHHHHHHHHH....
...HLHHHHHLHHHHHHH...
..HHHHHHHLHHHHHHHHH..
.BBHHHHHLHHHHHHHHHBB.
.BHHHHHLHHHHHHHHHHHB.
.BHHHHHLHHHHHHHHHHHB.
BbBHHHHLHHHHHHHHHHHBb
BbBHHHHHHHHHHHHHHHHBb
BbBHHHHHHHHHHHHHHHHBb
BbBhHHHHHHHHHHHHHHhBb
.BhhHHHHHHHHHHHHHHhB.
..hhHHHHHHHHHHHHHhh..
...hhhHHHHHHHHHhhh...
....hhhHHHHHHHhhh....
.....hhhhhhhhhhh.....
"""
HEAD_PAL = dict(H=(44, 40, 62), h=(26, 22, 40), L=(124, 120, 160), B=(118, 124, 152), b=(186, 192, 216), M=(150, 156, 184),
                o=(30, 30, 40), V=VOID, v=VOID_D, N=NEB, **{"*": STAR, "+": STAR_D})
HD.HEADS.update(
    nyarl=dict(map=NYARL, neck=(9, 20), near=(15, 10, 16, 11), far=(18, 11, 18, 12), mouth=(13, 16), ear_x=4, eye="round",
               pal=HEAD_PAL, face_letters="", tent_n=0, big=True),
    nyarl_turn=dict(map=NYARL_T, neck=(10, 20), near=(9, 10, 10, 11), far=(14, 10, 15, 11), mouth=(10, 16), ear_x=2,
                    eye="round", pal=HEAD_PAL, face_letters="", tent_n=0, big=True),
    nyarl_back=dict(map=NYARL_BACK, neck=(10, 16), near=(9, 10, 10, 11), far=(14, 10, 15, 11), mouth=(10, 14), ear_x=2,
                    eye="round", pal=HEAD_PAL, face_letters="", tent_n=0, big=True),
)
# Art round 4 (the in-game review: "premature starfield reveal"): while he wears a mask the head under it has no
# starfield at all: the face is a shadow under the hair (Q, q), so nothing of the void shows round a mask's edge, in
# a hit or in any tell. Only the unmasked phase (and the death's jolt, when the mask flies) shows the stars.
_HIDE = str.maketrans({"V": "Q", "N": "Q", "*": "Q", "+": "Q", "E": "Q", "v": "q"})
for _n in ("nyarl", "nyarl_turn"):
    _sp = dict(HD.HEADS[_n])
    _sp.update(map=_sp["map"].translate(_HIDE), pal=dict(_sp["pal"], Q=(48, 42, 74), q=(36, 31, 58)))
    HD.HEADS[_n.replace("nyarl", "nyarl_m")] = _sp
FACE = {"nyarl": (7, -7), "nyarl_turn": (1, -7)}        # the face's middle from the neck anchor (where the mask goes)


class NyHead(B.Head):
    """His head is the same on every stage: the starfield is what he is. The eyes are two teal points
    that the game lights; shut they go dark, wide or flaring they grow white; plain (the death's last
    look) they are two dim stars. No mouth to open: the starfield does not move."""

    def __init__(self, name, stage):
        super().__init__(name, 0)
        self.stage = stage
        self.boxes = []

    def variant(self, eyes="glow", mouth=None):
        a = self.img.copy()
        gm = is_glow(a) | is_mint(a)
        if eyes == "shut":
            a[gm] = (*VOID_D, 255)
        elif eyes == "plain":
            a[gm] = (*STAR_D, 255)
        elif eyes in ("wide", "flare"):
            ring = grow(gm, eyes == "flare") & (a[..., 3] > 0) & ~gm
            fc = (a[..., :3] == np.array(VOID)).all(-1) | (a[..., :3] == np.array(VOID_D)).all(-1) | (a[..., :3] == np.array(NEB)).all(-1)
            a[ring & fc] = (*TEAL, 255)
            a[gm] = (255, 255, 255, 255) if eyes == "flare" else (226, 255, 250, 255)
        elif eyes == "angry":                              # a hard look: the eyes a pixel brighter at their tops
            ys, xs = np.nonzero(gm)
            for y, x in zip(ys, xs):
                if not gm[y - 1, x]:
                    a[y, x] = (226, 255, 250, 255)
        return a


def install_heads():
    for name in ("nyarl", "nyarl_turn", "nyarl_back", "nyarl_m", "nyarl_m_turn"):
        for st in (0, 1, 2, 3):
            B._HEADS[(name, st)] = NyHead(name, st)


# ------------------------------------------------------------------ the suit
def nyarl_detail(t, cx, y0, y1, hip, p, ch):
    """An immaculate dark suit: a white shirt front in a narrow V, a near-black violet tie, peaked lapels
    (the near one lit with a roll line, the far one in shade), one button at the waist, a violet pocket
    square, a visitor badge on a violet lanyard (a white card with a pictogram, an eye in a doorway: no
    text), sharp creases. `back`: seen from behind, a centre seam and a vent instead."""
    M_ = Cell.M
    sh, hi, deep = ch.top_sh, ch.top_hi, tone(ch.top_sh, -0.8)
    cols = lambda y: np.nonzero(t[y + M_, :, 3])[0] - M_
    if p.get("back"):
        for y in range(y0 + 2, y1 + 1):
            px(t, cx, y, sh, True)
        for k in range(4):
            px(t, cx, y1 - k, deep, True)
        for y in range(y0 + 1, y0 + 4):                      # the collar of the jacket at the back of the neck
            xs = cols(y)
            if len(xs):
                rect(t, cx - 3, y, cx + 3, y, hi if y == y0 + 1 else ch.top)
        return
    turn = p.get("turn", False)
    c0 = cx + (0 if turn else 2)
    V = 11
    for i in range(V):
        hw = max(0, 3 - (i * 3) // (V - 1))
        rect(t, c0 - hw, y0 + i, c0 + hw, y0 + i, SHIRT if i > 0 else SHIRT_SH)
        px(t, c0 + hw, y0 + i, SHIRT_SH, True)
        for k in range(3):                                  # the lapels
            px(t, c0 - hw - 1 - k, y0 + i, (hi, hi, sh)[k], True)
            px(t, c0 + hw + 1 + k, y0 + i, (ch.top, sh, deep)[k], True)
    for k in range(2):                                      # the peaks of the lapels, pointing up and out
        px(t, c0 - 6 - k, y0 + 3 - k, hi, True)
        px(t, c0 + 6 + k, y0 + 3 - k, sh, True)
    rect(t, c0 - 1, y0, c0, y0 + 1, TIE_SH)                 # the tie: a knot, a blade to the button
    for i in range(2, V + 1):
        rect(t, c0 - (1 if i < V - 2 else 0), y0 + i, c0, y0 + i, TIE)
        px(t, c0, y0 + i, TIE_SH)
    for y in range(y0 + V + 1, y1):                         # the front edge, one button
        px(t, c0 + 1, y, sh, True)
    px(t, c0, y0 + V + 2, hi, True)
    if not turn:
        rect(t, cx - 8, y0 + 6, cx - 6, y0 + 6, POCKET)     # the violet pocket square: three points up out of the pocket
        px(t, cx - 8, y0 + 5, POCKET); px(t, cx - 6, y0 + 5, POCKET_SH)
        rect(t, cx - 9, y0 + 7, cx - 5, y0 + 7, sh)
        lan = c0 + 4                                        # the lanyard down the far lapel to the badge
        for i in range(1, 9):
            px(t, lan + (1 if i < 4 else 0), y0 + i, LANYARD, True)
        bx, by = lan - 1, y0 + 9
        rect(t, bx, by, bx + 4, by + 5, (250, 250, 246))
        rect(t, bx, by, bx + 4, by, LANYARD)
        px(t, bx + 1, by + 2, (40, 30, 70)); px(t, bx + 2, by + 2, TEAL if False else (90, 60, 190)); px(t, bx + 3, by + 2, (40, 30, 70))
        rect(t, bx + 1, by + 3, bx + 3, by + 4, (90, 60, 190))
        px(t, bx + 2, by + 3, (250, 250, 246))
    else:
        rect(t, cx - 6, y0 + 6, cx - 4, y0 + 6, POCKET)
        px(t, cx - 6, y0 + 5, POCKET)
    xs = cols(y1)
    if not len(xs):
        return
    for x in range(xs.min(), xs.max() + 1):                 # the hem: a crisp dark line, the fronts cut away under the button
        px(t, x, y1, deep, True)
    lo, hi_x = int(xs.min()), int(xs.max())
    t[y1 + M_, lo + M_] = 0; t[y1 + M_, hi_x + M_] = 0
    if not turn:
        for (dx_, dy_) in ((1, 0), (2, 0), (2, -1)):
            t[y1 + dy_ + M_, c0 + dx_ + M_] = 0
    for y in range(y0 + 14, y1 - 1):                        # a crease down the near front
        if tuple(t[y + M_, cx - 5 + M_, :3]) == ch.top:
            px(t, cx - 5, y, hi if y % 3 else ch.top)


NY = Char(name="nyarl", s=1.4, arm_w=4, neck=27, hip=50, skirt=6, ws=10, ww=7, wh=8, leg=25, leg_w=5, arm=21,
          cut="suit", sh_drop=0,
          # (height 0-1, half-width at the back, at the front): padded square shoulders, a waist taken in, a slim hem
          profile=[(0, 5, 5), (0.06, 9, 9), (0.13, 11, 11), (0.3, 10, 10), (0.55, 8, 8), (0.72, 8, 8), (0.9, 9, 9), (1, 9, 9)],
          top=SUIT, top_sh=SUIT_SH, top_hi=SUIT_HI, sleeve=SUIT, cuff=SHIRT,
          pants=(78, 78, 120), pants_sh=(54, 54, 86), shoe=SHOE, shoe_sh=SHOE_SH, shoe_hi=SHOE_HI, sole=SOLE,
          shoe_h=3, shoe_len=8, detail=nyarl_detail, hand_skin=(GLOVE, GLOVE_SH),
          arms=w(a=w(h=(-6, 14), el="back"), b=w(h=(4, 5), el="fwd", z=72)))      # (the far hand: the mask stick at the chest)
sc = lambda v: int(round(v * NY.s))


# ------------------------------------------------------------------ the masks (art round 4: 15-21 px, a silhouette and a colour block each)
# The in-game review: "tiny masks that fail to differentiate phases". Each mask now covers the whole starfield face
# and reads at 1x by its outline alone: Lean a white oval with a big green up-arrow, Team a round gold pie cut in
# wedges, Candour an angular terracotta shield, cracked, with a keyhole mouth, Digital a wide chrome visor-mask with
# a teal and violet band. Facing right; the eyeholes show the possessed teal (build.GLOW_THINGS).
# letters: w face, s shade, G green, J green shade, k eyehole (the void behind), E a possessed eye; T terracotta,
# L its light, S its shade, c a crack, y the keyhole; m chrome, l its sheen, n shade, N deep, t teal, p violet, g grille
MASK_PAL = {"w": (246, 246, 240), "s": (188, 192, 210), "G": (64, 210, 92), "J": (28, 132, 58),
            "k": (30, 22, 54), "E": TEAL,
            "T": (208, 104, 66), "L": (240, 150, 104), "S": (150, 66, 46), "c": (66, 34, 30), "y": (22, 16, 26),
            "m": (214, 220, 234), "l": (250, 252, 255), "n": (150, 158, 180), "N": (78, 82, 104), "t": TEAL,
            "p": (176, 112, 255), "g": (44, 46, 62),
            "q": (255, 226, 120), "o": (236, 178, 50), "h": (178, 122, 30), "j": (96, 60, 18)}
MASKS = {
    "lean": """
.....wwwww.....
...wwwwwwwwws..
..wwwwwGwwwwss.
.wwwwwGGGwwwwss
.wwwwGGGGGwwwss
wwwwGGGGGGGwwss
wwwGGGGGGGGGwss
wwwwwwGGJwwwwss
wwwwwwGGJwwwwss
wkkkwwGGJwkkkss
wwkEwwGGJwwEkss
wwwwwwGGJwwwwss
.wwwwwGGJwwwss.
.wwkwwwwwwwkss.
..wwkkkkkkkss..
...wwwwwwwss...
.....wwwss.....""",
    "candour": """
..LLLLLLLLLLL..
.LTTTTTcTTTTTS.
LTTTTTTcTTTTTSS
LTTTTTcTTTTTTSS
LTTTTTcTTTTTTSS
LkkkkTTcTkkkkSS
LTkEkTTcTTkEkSS
LTTTTTTTcTTTTSS
LTTTTTTTcTTTTSS
.LTTTTTyTTcTTS.
.LTTTTyyyTTcTS.
..TTTTyyyTTTS..
..TTTTTyTTTTS..
...TTTyyyTTS...
....TTyyyTS....
.....TTTTS.....
......TTS......""",
    "digital": """
....lllllllllllll....
..mmmmmmmmmmmmmmmmn..
.mmmmmmmmmmmmmmmmmnn.
mmmmmmmmmmmmmmmmmmmnn
NNNNNNNNNNNNNNNNNNNNN
NtttttttttpppppppppNN
NtttttttttpppppppppNN
NNNNNNNNNNNNNNNNNNNNN
mmmmmmmmmmmmmmmmmmmnn
.mmmmmmmmmmmmmmmmmnn.
..mmmmmgngngngmmmmn..
...mmmmgngngngmmnn...
....mmmmmmmmmmmnn....
......nnnnnnnnn......""",
}
MASK_EYES = {"lean": [(3, 10), (11, 10)], "candour": [(3, 6), (11, 6)], "team": [(5, 5), (10, 5)]}


def team_map():
    """Self-Managing Teams: a round gold disc of 16 px cut into six pie wedges (dark seams from a hub), the
    wedges in two golds, a lit upper-left rim and a shaded lower-right one, two slit eyes."""
    D, c = 16, 7.5
    a = np.zeros((D, D, 4), np.uint8)
    for y in range(D):
        for x in range(D):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            if r > 7.9:
                continue
            ang = (math.degrees(math.atan2(-dy, dx)) + 360) % 360
            wedge = int(((ang - 30) % 360) // 60)
            col = MASK_PAL["q" if wedge % 2 else "o"]
            off = min(abs(((ang - 30) % 60)), 60 - abs(((ang - 30) % 60)))
            if r > 1.2 and r * math.sin(math.radians(off)) < 0.62:        # a seam: within half a pixel of a ray
                col = MASK_PAL["j"]
            elif r > 6.6:
                col = MASK_PAL["q"] if dx + dy < -2 else MASK_PAL["h"] if dx + dy > 2 else col
            a[y, x] = (*col, 255)
    a[7:9, 7:9] = (*MASK_PAL["j"], 255)                                    # the hub
    for (ex, ey) in MASK_EYES["team"]:                                     # the slits: a dark socket, a teal point
        a[ey, ex - 1:ex + 2] = (*MASK_PAL["k"], 255)
        a[ey, ex] = (*TEAL, 255)
    return a


def mask_art(kind, eyes="glow", flick=0):
    if kind == "team":
        a = team_map()
    else:
        rows = MASKS[kind].strip("\n").split("\n")
        a = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
        for y, r in enumerate(rows):
            for x, ch_ in enumerate(r):
                if ch_ != ".":
                    a[y, x] = (*MASK_PAL[ch_], 255)
    if kind == "digital":                     # the band's scan: a bright column runs along it, frame by frame
        bx = 1 + (flick * 3) % 18
        for y in (5, 6):
            a[y, bx, :3] = (186, 255, 238) if bx < 10 else (226, 200, 255)
    for (x, y) in MASK_EYES.get(kind, []):
        if eyes == "shut":
            a[y, x, :3] = MASK_PAL["k"]
        elif eyes in ("wide", "flare"):
            a[y, x, :3] = (255, 255, 255) if eyes == "flare" else (226, 255, 250)
    return a


STICK, STICK_SH = (236, 200, 116), (160, 112, 52)          # a brass mask stick, 2 px: light on the dark suit and floor


def rod(a, p0, p1, light, shade):
    """A 2 px rod from p0 to p1: the lit pixel and, beside it (right of a steep rod, under a flat one), the shaded."""
    (x0, y0), (x1, y1) = p0, p1
    n = max(int(round(max(abs(x1 - x0), abs(y1 - y0)))), 1)
    steep = abs(y1 - y0) >= abs(x1 - x0)
    for k in range(n + 1):
        X, Y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
        px(a, X, Y, light)
        px(a, X + (1 if steep else 0), Y + (0 if steep else 1), shade)


def t_nmask(x, y, mk="lean", to=(0, -14), eyes="glow", stick=True, flick=0):
    """A mask on a stick: (x, y) the hand, `to` the middle of the mask from the hand. The stick (a 2 px brass
    rod) runs from the hand to the mask's middle, under the mask; `stick` False: no stick."""
    art = mask_art(mk, eyes, flick)
    mh, mw = art.shape[:2]
    mx, my = x + to[0], y + to[1]

    def draw(a):
        if stick:
            rod(a, (x, y), (mx, my), STICK, STICK_SH)
        over(a, art, Cell.M + mx - mw // 2, Cell.M + my - mh // 2)
    return lay(draw)


def t_visor(x, y, down=False, flick=0):
    """(not used since art round 4: the Digital mask is the visor)"""
    return bare(lambda a: None)


def t_pointer(x, y, ln=14, ang=0, tip=True):
    """A telescopic pointer: silver, 2 px, a dark grip and a red tip; `ang` in degrees from pointing right
    (a straight line: the pointer is a thing in the hand, drawn along its own line, nothing is rotated)."""
    def draw(a):
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        rod(a, (x, y), (x + dx * (ln - 1), y + dy * (ln - 1)), (226, 232, 246), (138, 146, 172))
        rod(a, (x, y), (x + dx * 3, y + dy * 3), (70, 72, 92), (44, 46, 60))          # the grip
        if tip:
            rod(a, (x + dx * ln, y + dy * ln), (x + dx * (ln + 1), y + dy * (ln + 1)), (255, 76, 80), (196, 40, 52))
    return lay(draw)


def t_talkstick(x, y, up=10, down=8):
    """The talking stick: a carved staff held upright, 2 px of light wood, bands of colour, a tuft of feathers."""
    def draw(a):
        rect(a, x, y - up, x + 1, y + down, (222, 166, 98))
        rect(a, x + 1, y - up, x + 1, y + down, (156, 104, 58))
        for k, col in enumerate(((242, 66, 76), (255, 222, 80), (80, 200, 140))):
            rect(a, x, y - up + 2 + k * 3, x + 1, y - up + 2 + k * 3, col)
        for (dx, dy, col) in ((-1, -up - 2, (250, 250, 244)), (0, -up - 3, (255, 140, 70)), (1, -up - 3, (250, 250, 244)),
                              (2, -up - 2, (255, 140, 70)), (-1, -up - 1, (255, 140, 70)), (0, -up - 1, (250, 250, 244)),
                              (1, -up - 1, (250, 250, 244)), (2, -up - 1, (250, 250, 244))):
            px(a, x + dx, y + dy, col)
    return lay(draw)


MIC_POLE, MIC_POLE_SH = (226, 232, 246), (128, 136, 162)


def t_micstand(x, y, up=16, down=12, level=True):
    """A microphone stand: a 2 px chrome pole, a weighted round foot and a black mic in its clip on top. Held
    upright (by the hand at (x, y)), or `level` False: carried flat over the head in both hands."""
    def draw(a):
        if level:
            rect(a, x, y - up, x + 1, y + down, MIC_POLE)
            rect(a, x + 1, y - up, x + 1, y + down, MIC_POLE_SH)
            rect(a, x - 4, y + down, x + 5, y + down + 1, (96, 100, 126))       # the round foot
            rect(a, x - 4, y + down + 1, x + 5, y + down + 1, (60, 62, 82))
            rect(a, x - 1, y - up - 5, x + 2, y - up - 1, (30, 30, 40))          # the mic
            rect(a, x - 1, y - up - 5, x, y - up - 4, (130, 134, 160))
        else:
            rect(a, x - up, y, x + down, y + 1, MIC_POLE)
            rect(a, x - up, y + 1, x + down, y + 1, MIC_POLE_SH)
            rect(a, x + down, y - 4, x + down + 1, y + 5, (96, 100, 126))
            rect(a, x - up - 5, y - 1, x - up - 1, y + 2, (30, 30, 40))
            rect(a, x - up - 5, y - 1, x - up - 4, y, (130, 134, 160))
    return lay(draw)


def t_briefcase(x, y, snap=0):
    """A slim black briefcase with brass clasps: `snap` 0 shut, 1 the lid flapping open, 2 snapped shut
    with a click (two short lines)."""
    def draw(a):
        body, edge = (62, 56, 78), (132, 126, 156)
        if snap == 1:
            rect(a, x - 6, y - 1, x + 5, y + 5, body)
            rect(a, x - 6, y - 7, x - 5, y - 1, edge)                         # the lid swung up
            rect(a, x - 5, y - 1, x + 4, y - 1, (176, 120, 255))              # violet lining
        else:
            rect(a, x - 6, y - 1, x + 5, y + 6, body)
            rect(a, x - 6, y - 1, x + 5, y - 1, edge)
            rect(a, x - 6, y + 2, x + 5, y + 2, (44, 40, 56))                 # the seam of the lid
        rect(a, x - 2, y - 3, x + 1, y - 2, edge)                             # the handle
        px(a, x - 4, y, (230, 190, 90)); px(a, x + 3, y, (230, 190, 90))      # the brass clasps
    return lay(draw)


def t_coatflare(x, y, k=1):
    """The coat flaring violet (Digital Transformation's B): the jacket's tails thrown open behind the hips,
    their violet lining out, wider with `k` (1-3)."""
    def draw(a):
        for i in range(6 + k * 2):
            wdt = 3 + k + i // 2
            rect(a, x - 6 - wdt, y + i - 4, x - 6, y + i - 4, (150, 92, 240) if i % 3 else (120, 70, 210))
            rect(a, x + 6, y + i - 4, x + 6 + wdt - 2, y + i - 4, (150, 92, 240) if i % 3 else (120, 70, 210))
        rect(a, x - 6 - 3 - k - (5 + k * 2) // 2, y + 2 + k * 2, x - 6, y + 2 + k * 2, SUIT_SH)
        rect(a, x + 6, y + 2 + k * 2, x + 6 + 1 + k + (5 + k * 2) // 2, y + 2 + k * 2, SUIT_SH)
    return lay(draw)


def t_vstatic(x, y, pts=(), seed=0):
    """Floating violet static round the unmasked suit: short dashes and specks (an effect, no outline)."""
    def draw(a):
        for i, (dx, dy) in enumerate(pts):
            col = ((190, 140, 255), (140, 96, 240), (236, 222, 255))[(i + seed) % 3]
            if (i + seed) % 3 == 0:
                rect(a, x + dx, y + dy, x + dx + 2, y + dy, col)
            elif (i + seed) % 3 == 1:
                rect(a, x + dx, y + dy, x + dx, y + dy + 1, col)
            else:
                px(a, x + dx, y + dy, col)
    return bare(draw)


def t_shadowpool(x, y, r=12, deep=1):
    """His own shadow on the floor as a pool he sinks into: a flat dark violet ellipse with a lighter rim
    and a ripple of lifted carpet tiles round it (an effect: drawn under him)."""
    def draw(a):
        for yy in range(-3, 4):
            hw = int(round(r * math.sqrt(max(0.0, 1 - (yy / 3.5) ** 2))))
            rect(a, x - hw, y + yy, x + hw, y + yy, (30, 18, 58) if abs(yy) < 3 else (70, 44, 130))
        for k in range(-r - 4, r + 5, 4):
            if abs(k) > r - 1:
                rect(a, x + k, y - 1 - deep, x + k + 2, y - 1, (96, 84, 120))
    return bare(draw)


def t_sleeve(x, y, ln=12):
    """(not used)"""
    return bare(lambda a: None)


def t_lanyard(x, y, flat=True):
    """The empty lanyard and the signed resignation letter, left on the floor (the dropped prop): a loop of
    violet cord with the badge on it, a folded letter beside it with a scrawled signature line (no text).
    `flat` False: only the lanyard, flying off him (the death's jolt): a loop of cord and the badge."""
    if not flat:
        def fly(a):
            for t in range(200, 520, 30):
                px(a, x + int(round(3 * math.cos(math.radians(t)))), y - 3 + int(round(3 * math.sin(math.radians(t)))), LANYARD)
            rect(a, x - 1, y, x + 2, y + 3, (250, 250, 246))
            px(a, x, y + 1, (90, 60, 190))
        return lay(fly)

    def draw(a):
        for t in range(0, 360, 20):                          # the loop of cord, lying flat
            px(a, x - 8 + int(round(5 * math.cos(math.radians(t)))), y - 1 + int(round(1.6 * math.sin(math.radians(t)))), LANYARD)
        rect(a, x - 5, y - 1, x - 1, y + 1, (250, 250, 246))                  # the badge
        px(a, x - 3, y, (90, 60, 190))
        rect(a, x + 1, y - 3, x + 10, y + 1, PAPER)                           # the letter, folded once
        rect(a, x + 1, y - 1, x + 10, y - 1, (204, 200, 186))
        for k in range(6):                                                    # the signature: a scrawl
            px(a, x + 3 + k, y - 2 - (k % 2), (60, 70, 150))
    return lay(draw)


def t_floorhole(x, y, r=13):
    """Where he rises out of the floor: lifted carpet tiles round a dark violet tear (an effect)."""
    def draw(a):
        for yy in range(-2, 3):
            hw = int(round(r * math.sqrt(max(0.0, 1 - (yy / 2.6) ** 2))))
            rect(a, x - hw, y + yy, x + hw, y + yy, (30, 18, 58))
        for k, (dx, h) in enumerate(((-r - 3, 3), (-r + 2, 4), (r - 3, 4), (r + 1, 3))):
            rect(a, x + dx, y - h, x + dx + 2, y - 1, (104, 92, 128) if k % 2 else (84, 74, 108))
            rect(a, x + dx, y - h, x + dx + 2, y - h, (140, 128, 164))
    return lay(draw)


# ------------------------------------------------------------------ sinking and rising (a frame hook: the floor line clips him)
GL = 77                          # the row of the floor under him in a sink: the pool's middle


def frame_hook(cell, p, stage):
    """`sink` k: the drawn figure set k px down into the floor and cut at the floor line, his shadow pool
    (or, `hole`, the torn carpet he rises out of) on the floor round the cut, its near rim over him."""
    k = p.get("sink", 0)
    if not k:
        return cell
    CH, CW = cell.shape[:2]
    out = np.zeros_like(cell)
    out[k:] = cell[:CH - k]
    out[GL + 1:] = 0
    cx = CW // 2 + p.get("dx", 0)
    pool = (t_floorhole if p.get("hole") else t_shadowpool)(cx, GL, r=p.get("pool_r", 14))
    pool = pool[Cell.M:Cell.M + CH, Cell.M:Cell.M + CW]
    base = pool.copy()
    over(base, out)
    front = pool.copy()
    front[:GL] = 0                                            # the near rim of the pool over the cut
    over(base, front)
    solid = base[..., 3] > 0
    edge_ = solid & ~np.roll(solid, 1, 0)
    return base


NY.frame_hook = frame_hook


# ------------------------------------------------------------------ the mask pass
def with_mask(f, kind):
    """Put the phase's mask on the frame: at the face (the head's middle, worked out from the pose the way
    render() places the head and the far hand), on a stick to the far hand wherever that hand goes: over the
    head in a clap, out in front in a rally, down by the hip in the bow. Art round 4 (the in-game review:
    "premature starfield reveal"): the mask never leaves the face before the unmasked phase, in every frame
    and every tell. `mask`: "face" (default), "fly" (knocked off, in the air: the death's jolt), False (none:
    the back view)."""
    mode = f.get("mask", "face")
    if mode is False or kind is None or f.get("back"):
        return f
    if mode == "fly":
        f["things"] = list(f.get("things", [])) + [T("nmask", "s", 10, -5, 84, mk=kind, to=(0, 0), stick=True)]
        return f
    spec = dict(NY.arms["b"]); spec.update(f.get("arms", {}).get("b", {}))
    hb, lag = spec["h"], f.get("lag", 0)
    hx, hy = f.get("head", (0, 0))
    fx, fy = FACE["nyarl_turn" if f.get("turn") else "nyarl"]
    to = (sc(hx) + fx - sc(hb[0]) + f.get("mdx", 0), 1 + sc(hy) + fy - sc(hb[1]) - lag + f.get("mdy", 0))
    f["things"] = list(f.get("things", [])) + [T("nmask", "b", 0, 0, f.get("mz", 76), mk=kind, to=to,
                                                 eyes=f.get("eyes", "glow"), flick=f.get("flick", 0))]
    return f


def rim_pass(sheet, st, cell):
    """Art round 4 (the in-game review: "dark-indigo suit melting into dark-purple carpet"): a 1 px cool lilac
    rim inside the outer ink line wherever it runs along the suit (jacket, sleeves, trousers, the hair and
    headset): bright on the top and left edges, a dimmer lilac on the right edges, as the player has. Stage 3
    gets rnd.finish first (its warm lift), then the same rim. Ink, tell contours, the possessed teal, the masks,
    the shirt, the gloves and the soles are left alone; no pixel may cross the game's glow rule."""
    if st == 3:
        sheet = R.finish(sheet, st, cell)
    CW, CH = cell
    out = sheet.copy()
    tells = [np.array(c) for c in TELLS.values()]
    skip = {tuple(c) for c in MASK_PAL.values()} | {STICK, STICK_SH, SOLE, MIC_POLE, MIC_POLE_SH}
    for r in range(sheet.shape[0] // CH):
        for c in range(sheet.shape[1] // CW):
            a = sheet[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]
            if not a[..., 3].any():
                continue
            solid = a[..., 3] > 0
            rgb = a[..., :3].astype(int)
            ink = solid & (rgb == np.array(INK)).all(-1)
            tell = np.zeros_like(ink)
            for tc in tells:
                tell |= solid & (rgb == tc).all(-1)
            empty = ~solid | tell
            nb = lambda m, dy, dx: np.roll(np.roll(m, dy, 0), dx, 1)
            outer = ink & (nb(empty, 1, 0) | nb(empty, -1, 0) | nb(empty, 0, 1) | nb(empty, 0, -1))
            lum_ = rgb @ np.array([0.299, 0.587, 0.114])
            suit = solid & ~ink & ~tell & (np.abs(rgb[..., 0] - rgb[..., 1]) <= 14) & (rgb[..., 2] - rgb[..., 0] >= 12) \
                & (lum_ < 150) & ~is_glow(a) & ~is_mint(a)
            for col in skip:
                suit &= ~(rgb == np.array(col)).all(-1)
            hi = suit & (nb(outer, 1, 0) | nb(outer, 0, 1))            # an outer line above it or to its left
            lo = suit & ~hi & nb(outer, 0, -1)                         # an outer line to its right
            b = a.copy()
            b[hi, :3] = RIM_HI
            b[lo, :3] = RIM_LO
            flip = is_glow(b) != is_glow(a)
            b[flip] = a[flip]
            out[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = b
    return out


# ------------------------------------------------------------------ the poses
# Units are the rig's (x 1.4 = sheet pixels). The shoulders sit 6.4 units out from the neck, the hip 16 units
# down; the arm reaches 15. The far hand holds the mask stick at the chest, the near hand the phase's thing.
REST = w(a=w(h=(-6, 14), el="back"), b=w(h=(4, 5), el="fwd", z=72))
_SPTS = ((-17, -14), (15, -18), (-20, 6), (19, 2), (-14, 22), (16, 20), (-5, -20), (9, -19), (-19, -4), (20, 10), (-11, 30), (13, 28))
STATICV = lambda i=0: T("vstatic", "s", 0, 0, 84, pts=tuple((x + ((i * 3 + k) % 3) - 1, y - (i + k) % 4) for k, (x, y) in enumerate(_SPTS)), seed=i)


def death_poses(kind, near):
    """The freed boss: the mask and the lanyard fly (the jolt), he buckles twice as the AI is pushed out
    (glitched by make_sheet), then the empty suit stands slumped with a last wisp of stars leaving its
    collar, folds down over its knees, and lies folded on the floor."""
    jolt = mrg(JOLT, legs=w(a=(-3, 0), b=(3, 0)), mask="fly",
               add=[T("lanyard", "s", -14, -6, 85, flat=False)] + ([near(fly=True)] if near else []))
    def sag(k):
        arms_ = {kk: dict(vv, h=(int(round(vv["h"][0] * (0.85 if k == 1 else 0.6))), vv["h"][1] + 4 * k), el="down")
                 for kk, vv in jolt["arms"].items()}
        return mrg(jolt, bob=2 * k, drop=k, hunch=(0, 1, 3)[k], head=(k - 1, 2 * k), arms=arms_, things=[], mask=False)
    wisp = lambda dy: T("puffs", "s", 0, dy, 84, pts=((1, -2, 2), (-1, -6, 2), (2, -10, 1), (0, -14, 1)), col=(176, 120, 255))
    empty1 = w(nohead=True, eyes="plain", bob=3, drop=1, hunch=2, legs=w(a=(-4, 0), b=(4, 0)), mask=False,
               arms=w(a=w(h=(-4, 15), el="down"), b=w(h=(4, 15), el="down")),
               things=[wisp(-2), T("stars", "s", 0, -12, 84, pts=((-3, 0), (3, -5)), col=STAR)])
    empty2 = w(nohead=True, eyes="plain", bob=9, drop=4, hunch=6, legs=w(a=(-7, 0), b=(6, 0)), mask=False,
               arms=w(a=w(h=(-6, 16), el="down", hand="none"), b=w(h=(6, 16), el="down", hand="none")),
               things=[T("puffs", "s", 0, -4, 84, pts=((0, -2, 1), (2, -6, 1)), col=(176, 120, 255))])
    return [jolt, sag(1), sag(2), empty1, empty2, folded]


def folded():
    """The last death frame: the suit lies folded on the floor, as if handed in: the jacket folded in
    three with the lapels on top and the violet square, the trousers under it, the shoes side by side."""
    a = blank()
    cx, G = Cell.W // 2, Cell.GROUND
    rect(a, cx - 11, G - 3, cx + 9, G, NY.pants)                                # the trousers, folded flat
    rect(a, cx - 11, G, cx + 9, G, NY.pants_sh)
    rect(a, cx - 9, G - 7, cx + 7, G - 3, SUIT)                                 # the jacket on top
    rect(a, cx - 9, G - 7, cx + 7, G - 7, SUIT_HI)
    rect(a, cx + 5, G - 6, cx + 7, G - 3, SUIT_SH)
    for k in range(4):                                                          # the lapels in a V, the shirt
        px(a, cx - 2 - k, G - 7 + k, SUIT_HI); px(a, cx + 1 + k, G - 7 + k, SUIT_SH)
    rect(a, cx - 1, G - 7, cx, G - 5, SHIRT)
    rect(a, cx - 7, G - 6, cx - 5, G - 6, POCKET)
    rect(a, cx + 11, G - 2, cx + 16, G, SHOE); rect(a, cx + 11, G, cx + 16, G, SOLE)        # the shoes
    rect(a, cx + 12, G - 4, cx + 17, G - 2, SHOE_SH)
    px(a, cx + 15, G - 4, SHOE_HI)
    out = outline(a)
    over(out, t_vstatic(cx, G - 10, pts=((-6, -3), (4, -6), (0, -10)), seed=1))
    return fit(out, "nyarl folded")


def prop():
    """The dropped prop (row 11, frame 6): the empty lanyard and the signed resignation letter."""
    return fit(t_lanyard(Cell.W // 2 + 10, Cell.GROUND - 1), "nyarl prop")


def base_rows(kind, near, near_up=None, visor=False, unmasked=False):
    """Idle, walk, run, hit, surprised, turn, the death and the mask swap (C) of a phase. `near(**kw)`: the
    thing in the near hand (None: empty); `visor`: Digital Transformation's visor worn on the brow."""
    NEAR = (lambda **kw: [near(**kw)]) if near else (lambda **kw: [])
    VIS = (lambda i=0, down=False: [T("visor", "h", 0, 0, 77, down=down, flick=i)]) if visor else (lambda i=0, down=False: [])
    ST = (lambda i=0: [STATICV(i)]) if unmasked else (lambda i=0: [])
    idle = [
        w(arms=REST, things=NEAR() + VIS(0) + ST(0)),
        w(bob=1, arms=REST, things=NEAR() + VIS(0) + ST(1)),
        # a presenter's beat: the near hand lifts its thing, the head cocks, the far hand steady
        w(head=(1, -1), arms=w(a=w(h=(3, 8), el="down", z=73), b=w(h=(4, 5), el="fwd", z=72)),
          things=NEAR(up=True) + VIS(1) + ST(2)),
        w(bob=1, head=(-1, 0), legs=w(b=(5, 0, "up")), arms=REST, things=NEAR() + VIS(1) + ST(3)),
    ]
    # a tall smooth stride: long legs, the body gliding (one pixel of dip), the mask held still before the face
    walk = gait(stride=12, step=8, px=True, lift=5, dip=1, up=0, nod=0, cloth=1,
                arms=lambda p, i: w(a=w(h=(-6 + int(round(3 * p)), 13 - int(round(abs(p)))), el="back"), b=w(h=(4, 5), el="fwd", z=72)),
                things=lambda p, i: NEAR() + VIS(i) + ST(i))
    run = sprint(reach=9, step=19, px=True, dx=-3, kick=6, knee=5, air=2, dip=2, hunch=4, shift=2, head=(2, 2), near=False, far=False,
                 things=lambda i: NEAR(tuck=True) + VIS(i) + ST(i) + ([DUST((-12, -1, 2), (-15, -3, 2))] if i % 2 == 0 else [SPEED(-16, 0)]),
                 extra=lambda i: w(arms=w(a=w(h=((-9, 9), (-10, 7), (-9, 9), (-10, 7))[i], el="back"), b=w(h=(5, 4), el="fwd", z=72))))
    hit = build(HIT, w(add=NEAR() + VIS() + ST(), mdx=-1, mdy=1), w(add=NEAR() + VIS() + ST()))
    sur = build(SURPRISED, w(add=NEAR() + VIS() + ST()), w(add=NEAR() + VIS() + ST()), w(add=NEAR() + VIS() + ST()),
                w(add=NEAR() + VIS() + ST()), w(add=NEAR() + VIS() + ST()))
    turn = turned(NY, arms=w(a=w(h=(-9, 13), el="back"), b=w(h=(3, 5), el="fwd", z=72)), things=NEAR() + VIS() + ST())
    # C: the keynote bow, the near sleeve drawn across the face; then down into his own shadow
    sleeve = lambda x, y: w(a=w(h=(x, y), el="fwd", z=82))
    cw = [
        w(bob=1, hunch=2, head=(1, 1), legs=w(a=(-6, 0), b=(5, 0)), arms=mm(dict(arms=sleeve(5, 2)), dict(arms=w(b=w(h=(6, 7), el="fwd", z=72))))["arms"],
          mask="face", things=NEAR(tuck=True) + VIS() + ST(), eyes="shut"),
        w(bob=3, drop=1, hunch=5, head=(3, 4), legs=w(a=(-7, 0), b=(6, 0)), arms=mm(dict(arms=sleeve(8, 3)), dict(arms=w(b=w(h=(7, 9), el="fwd", z=72))))["arms"],
          things=NEAR(tuck=True) + VIS() + ST(), eyes="shut"),
        w(tell="body", bob=4, drop=2, hunch=8, head=(4, 7), legs=w(a=(-8, 0), b=(7, 0)),
          arms=mm(dict(arms=sleeve(9, 5)), dict(arms=w(b=w(h=(12, 12), el="down", hand="open", z=72))))["arms"],
          things=NEAR(tuck=True) + VIS() + ST(), eyes="shut"),
    ]
    ca = [
        mrg(cw[2], tell=None, sink=16, bob=5, things=NEAR(tuck=True) + ST()),
        mrg(cw[2], tell=None, sink=38, bob=6, things=ST(1)),
        mrg(cw[2], tell=None, sink=64, bob=6, things=[], pool_r=10),
    ]
    rows = dict(idle=idle, walk=walk, run=run, hit=hit, surprised=sur, turn=turn, windup_c=cw, attack_c=ca)
    rows["death_poses"] = death_poses(kind, near)
    rows["prop_pose"] = prop
    rows["jolt"] = rows["death_poses"][0]
    return rows


def finish_rows(rows, kind):
    for k, v in rows.items():
        if k in ("tells", "aim", "death_poses", "prop_pose", "jolt"):
            continue
        for f in v:
            if isinstance(f, dict):
                if kind is not None and not f.get("back") and not f.get("head_name"):
                    f["head_name"] = "nyarl_m_turn" if f.get("turn") else "nyarl_m"
                with_mask(f, kind)
    rows["death_poses"] = [with_mask(f, kind) if isinstance(f, dict) and i == 0 else f for i, f in enumerate(rows["death_poses"])]
    return rows


# ------------------------------------------------------------------ what the near hand carries, per phase
def pointer(up=False, tuck=False, fly=False, ang=None, ln=13, z=73):
    if fly:
        return T("pointer", "s", -14, -8, 84, ln=9, ang=-60)
    if tuck:
        return T("pointer", "a", 0, 0, z, ln=9, ang=160)
    return T("pointer", "a", 0, 0, z, ln=ln, ang=(-55 if up else 75) if ang is None else ang)


def talkstick(up=False, tuck=False, fly=False, z=73):
    if fly:
        return T("talkstick", "s", -15, -3, 84, up=8, down=6)
    if tuck:
        return T("talkstick", "s", -12, 9, 66, up=12, down=8)
    return T("talkstick", "a", 0, 0, z, up=14 if up else 11, down=6 if up else 9)


def micstand(up=False, tuck=False, fly=False, z=73):
    if fly:
        return T("micstand", "f", 18, -4, 84, up=14, down=6, level=False)
    if tuck:
        return T("micstand", "a", 0, 0, 66, up=12, down=10)
    return T("micstand", "a", 0, 0, z, up=16 if up else 10, down=24 if up else 30)


# ------------------------------------------------------------------ the five phases
def lean_rows():
    rows = base_rows("lean", pointer)
    P = lambda ang, ln=13, z=73: T("pointer", "a", 0, 0, z, ln=ln, ang=ang)
    rows.update(
        # A: the pointer swept sideways along the stage: wound far back at shoulder height, the weight on the back
        # foot; then whipped through flat and pointing forward (where it stops is the gap in the Gantt wall)
        windup=[
            w(hipx=-1, legs=w(a=(-6, 0), b=(5, 0)), arms=w(a=w(h=(-8, 6), el="back", z=73)), things=[P(205, 9)]),
            w(hipx=-2, bob=1, legs=w(a=(-7, 0), b=(7, 0)), head=(-1, 0), arms=w(a=w(h=(-9, 3), el="back", z=73)), things=[P(195, 9)]),
            w(tell="shot", hipx=-2, bob=2, head=(-1, 0), eyes="angry", legs=w(a=(-8, 0), b=(8, 0, "up")),
              arms=w(a=w(h=(-10, 1), el="back", hand="fist", z=73)), things=[P(188, 9)]),
        ],
        attack=[
            w(hipx=3, bob=1, head=(2, 1), eyes="angry", legs=w(a=(-10, 1, "down"), b=(8, 0)),
              arms=w(a=w(h=(9, 2), el="down", z=80, smear=(-12, 0))), things=[P(0, 9, 80), T("lines", "s", 0, 0, 82, pts=((-14, 3, 12, False), (-12, 6, 10, False), (-9, 0, 6, False)),
                                                                       col=(214, 218, 236))]),
            w(hipx=3, bob=2, drop=1, hunch=2, head=(3, 2), legs=w(a=(-9, 3, "down"), b=(8, 0)),
              arms=w(a=w(h=(9, 5), el="down", z=80)), things=[P(20, 9, 80)]),
            mrg(RECOVER, things=[P(110, 11), SWEAT(10, -8)]),
        ],
        # B: the pivot: the briefcase snapped open and shut with a click, then a sprinter's crouch, and off
        windup_b=[
            w(bob=1, head=(1, 1), legs=w(a=(-5, 0), b=(5, 0)), arms=w(a=w(h=(3, 10), el="down", z=74)),
              things=[T("briefcase", "a", 0, 2, 75, snap=1)]),
            w(hipx=-1, bob=3, hunch=2, head=(1, 2), legs=w(a=(-7, 0), b=(7, 0)), arms=w(a=w(h=(2, 11), el="down", z=74)),
              things=[T("briefcase", "a", 0, 2, 75, snap=2),
                      T("lines", "a", 0, 0, 82, pts=((-8, -2, 2, False), (6, -2, 2, False), (-1, -6, 2, True)), col=(255, 244, 170))]),
            w(tell="body", hipx=-4, bob=7, drop=2, hunch=6, head=(3, 6), eyes="angry", legs=w(a=(-11, 0), b=(9, 0, "up")),
              arms=w(a=w(h=(-11, 10), el="back", z=10), b=w(h=(8, 9), el="fwd", z=72)),
              things=[T("briefcase", "a", 0, 2, 12, snap=0), FEET()]),
        ],
        attack_b=[
            w(hipx=4, bob=3, hunch=4, head=(4, 4), eyes="angry", legs=w(a=(-13, 1, "down"), b=(10, 0)),
              arms=w(a=w(h=(-12, 4), el="up", z=10), b=w(h=(11, 6), el="down", z=72)),
              things=[T("briefcase", "a", 0, 2, 12), SPEED(-18, 0), SPEED(-16, 10)]),
            w(hipx=4, bob=4, drop=2, hunch=5, head=(4, 6), legs=w(a=(-11, 3, "down"), b=(9, 0)),
              arms=w(a=w(h=(-10, 8), el="back", z=10), b=w(h=(9, 10), el="down", z=72)), things=[T("briefcase", "a", 0, 2, 12)]),
            mrg(RECOVER, things=[T("briefcase", "a", 0, 2, 75), SWEAT(10, -8)]),
        ],
    )
    rows["tells"] = dict(windup="shot", windup_b="body", windup_c="body")
    rows["aim"] = {}
    return finish_rows(rows, "lean")


def team_rows():
    rows = base_rows("team", talkstick)
    tuck = lambda: talkstick(tuck=True)
    stick = lambda up, down: T("talkstick", "a", 0, 0, 75, up=up, down=down)
    gleam = lambda i: T("stars", "a", 1, -10, 84, pts=((0, 0), (-4, 3), (4, 2))[:2 + i % 2], col=(255, 232, 110))
    burst = lambda: T("lines", "a", 1, -10, 83, pts=((-8, -2, 3, False), (6, -2, 3, False), (-7, 3, 2, False), (6, 3, 2, False)),
                      col=(255, 226, 96))
    clap = lambda: T("lines", "b", 0, 0, 83, pts=((-5, -6, 3, True), (3, -6, 3, True), (-8, -1, 3, False), (5, -1, 3, False)),
                     col=(255, 244, 170))
    rows.update(
        # A: claps twice over the head (two volunteers from the audience): hands up, a clap, apart, a clap; then
        # the arms open to both wings of the stage
        windup=[
            w(bob=1, legs=w(a=(-5, 0), b=(5, 0)), arms=w(a=w(h=(1, 4), el="down", hand="open", z=74), b=w(h=(5, 3), el="fwd", z=72)),
              things=[tuck()]),
            w(toes=1, head=(0, -1), legs=w(a=(-5, 0), b=(5, 0)), arms=w(a=w(h=(-3, -9), el="up", hand="open_l", z=74), b=w(h=(7, -10), el="up", hand="open", z=74)),
              things=[tuck(), clap()]),
            w(tell="soft", toes=2, head=(0, -2), legs=w(a=(-5, 0), b=(5, 0)), arms=w(a=w(h=(1, -13), el="up", hand="open", z=74), b=w(h=(3, -13), el="up", hand="open", z=74)),
              things=[tuck(), clap()]),
        ],
        attack=[
            w(hop=2, head=(0, -2), legs=w(a=(-5, 1), b=(5, 1)), arms=w(a=w(h=(1, -13), el="up", hand="open", z=74), b=w(h=(3, -13), el="up", hand="open", z=74)),
              things=[tuck(), clap(), T("lines", "s", 0, -17, 83, pts=((-11, 0, 3, False), (9, 0, 3, False), (-13, 5, 2, False), (11, 5, 2, False)), col=(255, 255, 255))]),
            w(bob=2, legs=w(a=(-7, 0), b=(7, 0)), arms=w(a=w(h=(-14, 1), el="down", hand="open_l", z=74), b=w(h=(14, 1), el="down", hand="open", z=74)),
              things=[tuck()]),
            w(bob=1, head=(1, 1), legs=w(a=(-6, 0), b=(5, 0)), arms=w(a=w(h=(-7, 10), el="back"), b=w(h=(6, 5), el="fwd", z=72)),
              things=[tuck(), SWEAT(10, -8)]),
        ],
        # B: the rally (art round 4: while the volunteers stand he only facilitates and gives them Weekend): the
        # talking stick raised high in the near hand, the far hand (the mask's) out in front, palm forward, the mask
        # kept before the face on its stick; then the stick pumped twice with a burst of gold, and down
        windup_b=[
            w(bob=1, legs=w(a=(-5, 0), b=(5, 0)), arms=w(a=w(h=(-6, 3), el="back", z=74), b=w(h=(7, 4), el="fwd", hand="open", z=72)),
              things=[stick(10, 8)]),
            w(toes=1, head=(0, -1), legs=w(a=(-6, 0), b=(6, 0)), arms=w(a=w(h=(-9, -3), el="up", z=74), b=w(h=(10, 3), el="fwd", hand="open", z=72)),
              things=[stick(11, 7)]),
            w(tell="soft", toes=2, puff=1, head=(1, -2), legs=w(a=(-6, 0), b=(6, 0)),
              arms=w(a=w(h=(-11, -8), el="up", z=74), b=w(h=(13, 1), el="fwd", hand="open", z=72)),
              things=[stick(11, 6), gleam(0)]),
        ],
        attack_b=[
            w(hop=2, puff=1, head=(1, -2), legs=w(a=(-6, 1), b=(6, 1)),
              arms=w(a=w(h=(-11, -9), el="up", z=74), b=w(h=(13, 0), el="fwd", hand="open", z=72)),
              things=[stick(7, 9), burst(), gleam(1)]),
            w(bob=1, head=(1, -1), legs=w(a=(-6, 0), b=(6, 0)),
              arms=w(a=w(h=(-10, -6), el="up", z=74), b=w(h=(12, 2), el="fwd", hand="open", z=72)),
              things=[stick(11, 7), gleam(2)]),
            mrg(RECOVER, things=[tuck(), SWEAT(10, -8)]),
        ],
    )
    rows["tells"] = dict(windup="soft", windup_b="soft", windup_c="body")
    rows["aim"] = {}
    return finish_rows(rows, "team")


def candour_rows():
    rows = base_rows("candour", micstand)
    flat = lambda z=74: T("micstand", "a", 6, 0, z, up=14, down=10, level=False)
    rows.update(
        # A: both hands take the mic stand and lift it flat over the head, up on the toes; then the hop and the slam
        windup=[
            w(bob=2, legs=w(a=(-6, 0), b=(5, 0)), arms=w(a=w(h=(1, 8), el="down", z=74), b=w(h=(6, 8), el="fwd", z=72)), things=[flat()]),
            w(bob=-1, legs=w(a=(-5, 0), b=(4, 0)), arms=w(a=w(h=(0, -2), el="back", z=74), b=w(h=(6, -2), el="fwd", z=74)), things=[flat()]),
            w(tell="body", toes=3, head=(-1, -1), eyes="angry", legs=w(a=(-4, 0), b=(3, 0)),
              arms=w(a=w(h=(0, -13), el="back", z=74), b=w(h=(6, -13), el="fwd", z=74)), things=[flat()]),
        ],
        attack=[
            w(bob=3, hunch=2, head=(1, 2), eyes="angry", legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(6, 7), el="down", z=74, smear=(2, -14)), b=w(h=(10, 7), el="fwd", z=74)),
              things=[T("micstand", "a", 2, 0, 74, up=12, down=22), FEET(),
                      T("lines", "f", 0, 0, 83, pts=((-19, -2, 4, False), (16, -2, 4, False), (-17, -6, 3, False), (14, -6, 3, False)), col=(200, 255, 130))]),
            w(bob=6, drop=3, hunch=5, head=(3, 6), eyes="shut", legs=w(a=(-9, 0), b=(8, 0)),
              arms=w(a=w(h=(6, 11), el="down", z=74), b=w(h=(9, 11), el="fwd", z=74)), things=[T("micstand", "a", 2, 0, 74, up=12, down=17)]),
            mrg(RECOVER, things=[micstand(), SWEAT(10, -8)]),
        ],
        # B: the stand planted, a turn on one heel: side, front, back (the held tell), then round again as the
        # spiral leaves him, front, and side, dizzy
        windup_b=[
            w(bob=1, legs=w(a=(-5, 0), b=(6, 0)), arms=w(a=w(h=(9, 8), el="down", z=74)), things=[T("micstand", "f", 14, -30, 73, up=14, down=29)]),
            mrg(turned(NY)[0], legs=w(a=(-3, 0, "front"), b=(4, 3, "front")), arms=w(a=w(h=(-12, 4), el="back", hand="open_l"), b=w(h=(10, 4), el="fwd", hand="open")),
                things=[T("micstand", "f", 17, -30, 73, up=14, down=29), T("lines", "s", 0, 6, 5, pts=((-20, 0, 3, False), (17, 0, 3, False)), col=(226, 232, 246))]),
            w(tell="shot", back=True, head_name="nyarl_back", turn=True, mask=False, legs=w(a=(-3, 0, "front"), b=(3, 3, "front")),
              arms=w(a=w(h=(-13, 3), el="back", hand="open_l", z=10), b=w(h=(13, 2), el="fwd", hand="open", z=10)),
              things=[T("micstand", "f", -16, -30, 8, up=14, down=29), T("lines", "s", 0, 4, 83, pts=((-21, 0, 4, False), (18, 0, 4, False), (-19, 8, 3, False)), col=(226, 232, 246))]),
        ],
        attack_b=[
            w(hipx=1, head=(1, 0), eyes="wide", legs=w(a=(-5, 0), b=(4, 3, "up")), arms=w(a=w(h=(13, 3), el="down", hand="open", z=74, smear=(-13, 3)), b=w(h=(8, 6), el="fwd", z=72)),
              things=[T("micstand", "f", -15, -30, 8, up=14, down=29),
                      T("lines", "s", 0, 6, 5, pts=((-22, 0, 4, False), (-20, 7, 3, False), (14, -4, 4, False), (15, 4, 3, False)), col=(226, 232, 246))]),
            mrg(turned(NY)[0], legs=w(a=(-3, 0, "front"), b=(4, 0, "front")), arms=w(a=w(h=(-12, 6), el="back", hand="open_l"), b=w(h=(11, 6), el="fwd", hand="open")),
                things=[T("micstand", "f", -15, -30, 8, up=14, down=29)]),
            mrg(RECOVER, things=[T("micstand", "f", -14, -30, 8, up=14, down=29), DIZZY(0, -3)]),
        ],
    )
    rows["tells"] = dict(windup="body", windup_b="shot", windup_c="body")
    rows["aim"] = {}
    return finish_rows(rows, "candour")


def digital_rows():
    # (the visor is a chrome mask on its stick like the others: a full chrome face with a visor slit that flickers
    # teal and violet, frame by frame; held raised on the brow, it is lowered to sight)
    rows = base_rows("digital", pointer)
    P = lambda ang, ln=10, z=80: T("pointer", "a", 0, 0, z, ln=ln, ang=ang)
    flare = lambda k: T("coatflare", "s", 0, 17, 15, k=k)
    rows.update(
        # A: the visor pulled down over the eyes (a modem chirp), the pointer raised and sighted along, the far hand
        # (the mask's) under the near elbow
        windup=[
            w(head=(0, -1), flick=0, arms=w(a=w(h=(4, -3), el="fwd", z=80, hand="open"), b=w(h=(4, 3), el="fwd", z=72)),
              things=[P(75, 10, 73)]),
            w(hipx=-1, bob=1, head=(1, 0), flick=1, legs=w(a=(-6, 0), b=(6, 0)), arms=w(a=w(h=(6, 2), el="down", z=80), b=w(h=(5, 5), el="fwd", z=72)),
              things=[P(-20, 10)]),
            w(tell="shot", hipx=-1, bob=2, head=(2, 1), eyes="angry", flick=2, legs=w(a=(-8, 0), b=(7, 0)),
              arms=w(a=w(h=(9, -1), el="down", z=80), b=w(h=(6, 3), el="fwd", z=72)), things=[P(0, 9)]),
        ],
        attack=[
            w(hipx=-2, bob=2, head=(1, 1), eyes="wide", flick=3, legs=w(a=(-8, 0), b=(7, 0)),
              arms=w(a=w(h=(8, -3), el="down", z=80), b=w(h=(6, 3), el="fwd", z=72)),
              things=[P(-12, 9), T("stars", "a", 12, -5, 84, pts=((0, 0), (3, -3)), col=(255, 255, 255))]),
            w(hipx=-1, bob=1, head=(2, 1), flick=4, legs=w(a=(-8, 0), b=(7, 0)), arms=w(a=w(h=(9, -1), el="down", z=80), b=w(h=(6, 4), el="fwd", z=72)),
              things=[P(-4, 9)]),
            mrg(RECOVER, flick=5, things=[P(110, 10), SWEAT(10, -8)]),
        ],
        # B: the coat flares open on its violet lining (a projector fan's whine), he crouches, then charges
        windup_b=[
            w(bob=2, puff=1, flick=0, legs=w(a=(-6, 0), b=(6, 0)), arms=w(a=w(h=(-9, 9), el="back", hand="open_l")),
              things=[flare(1), P(160, 8, 12)]),
            w(bob=4, puff=2, hunch=2, head=(1, 2), flick=1, legs=w(a=(-8, 0), b=(8, 0)), arms=w(a=w(h=(-11, 8), el="back", hand="open_l")),
              things=[flare(2), P(160, 8, 12)]),
            w(tell="body", hipx=-3, bob=6, drop=2, hunch=5, head=(3, 5), eyes="angry", flick=2, legs=w(a=(-10, 0), b=(9, 0, "up")),
              arms=w(a=w(h=(-11, 7), el="back", hand="open_l", z=10)), things=[flare(3), P(150, 7, 9), FEET()]),
        ],
        attack_b=[
            w(hipx=4, bob=3, hunch=4, head=(4, 4), eyes="angry", flick=3, mdx=-3, legs=w(a=(-13, 1, "down"), b=(10, 0)),
              arms=w(a=w(h=(-12, 4), el="up", z=10)),
              things=[flare(2), SPEED(-18, 0), SPEED(-16, 10), T("puffs", "s", -18, 14, 84, pts=((0, 0, 2), (-4, 3, 2), (-7, -2, 1)), col=(176, 120, 255))]),
            w(hipx=4, bob=4, drop=2, hunch=5, head=(4, 6), flick=4, mdx=-3, legs=w(a=(-11, 3, "down"), b=(9, 0)),
              arms=w(a=w(h=(-10, 8), el="back", z=10)), things=[flare(1)]),
            mrg(RECOVER, flick=5, things=[P(110, 10), SWEAT(10, -8)]),
        ],
    )
    for k in ("idle", "walk", "run"):                        # the visor flickers in every frame
        for i, f in enumerate(rows[k]):
            f["flick"] = i
    rows["tells"] = dict(windup="shot", windup_b="body", windup_c="body")
    rows["aim"] = dict(A=("a", "ldiamond3"))
    return finish_rows(rows, "digital")


def unmasked_rows():
    rows = base_rows(None, None, unmasked=True)
    S = lambda i=0: STATICV(i)
    rows.update(
        # A: up out of the floor (the tell is the bulge swelling, props/nyarl-bulge.png): the hands and the starfield
        # first, then the shoulders, then all of him on his toes with the arms high; then the slam
        windup=[
            w(hole=True, sink=44, toes=1, head=(0, -1), eyes="wide", arms=w(a=w(h=(-4, -13), el="up", hand="open_l", z=74), b=w(h=(6, -13), el="up", hand="open", z=74)),
              things=[S(0)]),
            w(hole=True, sink=22, toes=2, head=(0, -1), eyes="wide", arms=w(a=w(h=(-7, -13), el="up", hand="open_l", z=74), b=w(h=(9, -13), el="up", hand="open", z=74)),
              things=[S(1)]),
            w(tell="body", toes=3, head=(0, -2), eyes="flare", legs=w(a=(-4, 0), b=(3, 0)),
              arms=w(a=w(h=(-5, -16), el="up", hand="open_l", z=74), b=w(h=(7, -16), el="up", hand="open", z=74)),
              things=[S(2), T("floorhole", "f", 0, -1, 4, r=13)]),
        ],
        attack=[
            w(bob=4, hunch=3, head=(2, 3), eyes="flare", legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(4, 11), el="down", hand="open", z=74, smear=(-4, -16)), b=w(h=(9, 11), el="fwd", hand="open", z=74)),
              things=[S(0), T("floorhole", "f", 0, -1, 4, r=15), FEET(),
                      T("lines", "f", 0, 0, 83, pts=((-21, -3, 4, False), (18, -3, 4, False), (-19, -8, 3, False), (16, -8, 3, False)), col=(200, 170, 255))]),
            w(bob=7, drop=3, hunch=6, head=(3, 7), eyes="shut", legs=w(a=(-9, 0), b=(8, 0)),
              arms=w(a=w(h=(5, 14), el="down", hand="open", z=74), b=w(h=(9, 14), el="fwd", hand="open", z=74)), things=[S(1), T("floorhole", "f", 0, -1, 4, r=14)]),
            mrg(RECOVER, things=[S(2)]),
        ],
        # B: the crescents: one arm sweeps up and over, the other down and back, the chest swells; then a
        # wide spiral leaves him as the arms come round
        windup_b=[
            w(puff=1, legs=w(a=(-6, 0), b=(6, 0)), arms=w(a=w(h=(-9, 2), el="up", hand="open_l"), b=w(h=(9, 10), el="down", hand="open", z=72)), things=[S(0)]),
            w(puff=2, head=(0, -1), legs=w(a=(-7, 0), b=(7, 0)), arms=w(a=w(h=(-11, -6), el="up", hand="open_l"), b=w(h=(12, 10), el="down", hand="open", z=72)),
              things=[S(1)]),
            w(tell="shot", puff=3, toes=1, hunch=-2, head=(-1, -2), eyes="wide", legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(-9, -14), el="up", hand="open_l", z=72), b=w(h=(14, 9), el="down", hand="open", z=72)),
              things=[S(2), ARC(0, 0, 17, -170, -60)]),
        ],
        attack_b=[
            w(bob=2, hunch=1, head=(1, 1), eyes="angry", legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(12, 6), el="down", hand="open", z=74, smear=(-8, -14)), b=w(h=(-10, 4), el="back", hand="open_l", z=10)),
              things=[S(0), ARC(0, 4, 19, -100, 60), ARC(0, 4, 13, 120, 250)]),
            w(bob=3, drop=1, hunch=2, head=(2, 2), legs=w(a=(-7, 0), b=(7, 0)), arms=w(a=w(h=(9, 9), el="down", hand="open", z=74), b=w(h=(-8, 8), el="back", hand="open_l", z=10)),
              things=[S(1)]),
            mrg(RECOVER, things=[S(2)]),
        ],
    )
    rows["tells"] = dict(windup="body", windup_b="shot", windup_c="body")
    rows["aim"] = {}
    for k in ("idle", "walk", "run", "hit", "surprised", "turn", "windup_c", "attack_c"):
        for f in rows[k]:
            f["mask"] = False
    return finish_rows(rows, None)


# ------------------------------------------------------------------ the aimed object: three long diamonds (Digital A)
AIM_LDIAMOND3 = """
..kkkkk.........
.kmmmmmkk.......
..kkkkkkkk......
................
...kkkkkkk......
..kmmwwmmmkkk...
.kmwwwwwwmmmmk..
..kmmwwmmmkkk...
...kkkkkkk......
................
..kkkkk.........
.kmmmmmkk.......
..kkkkkkkk......
................
................
................
"""


def aim_ldiamond3():
    rows = AIM_LDIAMOND3.strip("\n").split("\n")
    pal = {"k": (20, 18, 28), "m": (255, 46, 136), "w": (255, 255, 255)}
    a = np.zeros((16, 16, 4), np.uint8)
    for y, r in enumerate(rows[:16]):
        for x, c in enumerate(r[:16]):
            if c != ".":
                a[y, x] = (*pal[c], 255)
    return a


NYARL_TYPES = [
    ("boss-nyarl-lean", (56, 80), 13, (0, 3), NY, lean_rows),
    ("boss-nyarl-team", (56, 80), 13, (0, 3), NY, team_rows),
    ("boss-nyarl-candour", (56, 80), 13, (0, 3), NY, candour_rows),
    ("boss-nyarl-digital", (56, 80), 13, (0, 3), NY, digital_rows),
    ("boss-nyarl-unmasked", (56, 80), 13, (0, 3), NY, unmasked_rows),
]
NY.post = rim_pass


def register(build):
    install_heads()
    build.THINGS.update(nmask=t_nmask, visor=t_visor, pointer=t_pointer, talkstick=t_talkstick, micstand=t_micstand,
                        briefcase=t_briefcase, coatflare=t_coatflare, vstatic=t_vstatic, lanyard=t_lanyard, floorhole=t_floorhole)
    build.FX.update({"vstatic", "coatflare", "floorhole"})
    build.GLOW_THINGS.update({"nmask", "visor"})
    build.AIM_EXTRA.update(ldiamond3=aim_ldiamond3)
    build.TYPES.extend(NYARL_TYPES)
