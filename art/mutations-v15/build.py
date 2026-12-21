#!/usr/bin/env python3
"""v0.15f mutations, redrawn (preview forms-1, Mark's answer of 18 Dec 2026: "Mutations need to be
more clear ... some just result in a colourful mess. I don't mind the frame of the character
growing, but everything cramped together is not an option.").

What forms-1 showed (and agy's critique of it): all eight mutations shared one teal/violet glitch
fringe, sat on the same head-and-torso spot, covered faces, hair, Hank's beard and Vera's glasses,
and with all eight the four characters looked alike. This pass:

* **Behind the body.** Every mutation is drawn behind the character (theme.json `wear_behind`; the
  game sets `show_behind_parent`), so nothing ever covers a face, hair, glasses, a beard, a headset
  or a Super Senior form: the body hides whatever lies behind it, and only what grows out past the
  silhouette shows. The four characters stay themselves with all eight.
* **Its own place and shape.** The frame grows (84 x 92 instead of 37 x 61, eight rows of it below
  the feet: theme.json `wear_below`), and each mutation owns a zone round the figure, so they never
  pile up:

      above the head:  the eye (high, floating) and the halo (a ring just over the hair)
      head height:     the gills, three feathery stalks out of each side of the head
      torso, sides:    the wings, bat-like, a bone frame with a membrane
      left hip:        the crystals, three angular shards
      right hip:       the eyes, three eyes on stalks
      floor, left:     the second shadow, lying flat with two eyes
      floor, right:    the tentacle, lying on the floor and curling up at the tip (until v0.15l;
                       since v0.15m out of the upper back, over the right shoulder)

* **A muted, organic palette** that fights none of the characters' colours (Mike's orange and gold,
  Jonathan's cyan, Hank's green, Vera's yellow and blue): dusky mauve skin and membrane, bone,
  lilac grey, pewter, deep plum. No teal, no violet glow, no neon; the eyes are bone white with an
  oxblood iris. Ink outline #14121C round every part, light from the top left, 2-3 shades.
* **Onboarding complete** (`m-full`, the three-mutation transformation) is no longer a glitch
  outline round the body but pale spores drifting up round the figure, behind it.
* Moving parts move one pixel per frame (wings flap, gills sway, the tentacle's tip curls, the halo
  and the eye bob, the spores rise); eyes have a blink and a wide look (theme.json `blink`).

Drawn by code on the pixel grid (numpy + Pillow), no image model, no reference images. build.py checks the palette and that no two zones overlap (the halo and the eye
excepted: the game lifts the halo when both are worn) and writes the preview sheet over the four
characters' walk strips; tests/unit/test_v15f.gd checks the files in the game.

Run: uv run --quiet --with numpy --with pillow python art/mutations-v15/build.py
Writes: themes/b_helpdesk/wear/m-*.png (and the -blink / -wide looks), docs/images/v0.15/mutations.png.
"""
import importlib.util
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
THEME = REPO / "themes" / "b_helpdesk"
WEAR = THEME / "wear"
CHAR = THEME / "characters"
DOCS = REPO / "docs" / "images" / "v0.15"

_spec = importlib.util.spec_from_file_location("senior_v15", REPO / "art" / "characters-v15" / "senior.py")
senior = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(senior)
Layer, over, INK = senior.Layer, senior.over, senior.INK

W, H = 84, 92           # one frame of a mutation strip
BELOW = 8               # rows under the feet (theme.json wear_below)
FY = H - 1 - BELOW      # the feet's row: the characters' bottom row lands here
CX = 41.5               # the figure's centre column (bottom-centred like the player)
FRAMES = 4
BOB = [0, 0, -1, 0]     # the upper body in walk frame 2 (the characters' strips)

# The muted organic palette (light, mid, dark).
MAUVE = [(170, 132, 146), (126, 94, 112), (84, 60, 78)]       # skin, membrane, stalks
BONE = [(236, 228, 210), (196, 184, 164), (140, 128, 116)]
LILAC = [(236, 196, 204), (184, 128, 146), (118, 76, 98)]      # gills: dusty rose frills, pale tips
PEWTER = [(236, 224, 194), (190, 174, 142), (124, 110, 92)]    # the halo: dull champagne
PLUM = [(164, 124, 150), (116, 84, 112), (72, 50, 76)]         # the tentacle
QUARTZ = [(214, 206, 232), (166, 154, 196), (124, 112, 160)]   # the crystals' lit facet: amethyst slate
CRYSTAL_DARK = [(104, 94, 138), (80, 70, 112), (58, 50, 86)]  # and the shaded facet
SHADE = (38, 28, 46)                                            # the second shadow
SCLERA = (232, 222, 196)
IRIS = (128, 44, 52)                                            # oxblood
SPORE = [(226, 218, 200), (176, 160, 168)]

# What no mutation may use: the characters' signature colours and the old AI glow.
FORBIDDEN = {(45, 226, 196), (107, 63, 216), (255, 159, 28), (255, 46, 136)}


def X(xc):
    """Column of a point xc pixels right of the figure's centre."""
    return int(math.floor(CX + xc + 0.5))


def Y(yb):
    """Row of a point yb rows below the feet (negative: above them)."""
    return FY + int(round(yb))


def mirror(a: np.ndarray) -> np.ndarray:
    return a[:, ::-1].copy()


def fill(lay: Layer, pts, ramp, light_dir=(-1, -1)):
    """A filled polygon in a three-shade ramp: light on its top-left edge, dark on its bottom-right."""
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(X(x), Y(y)) for x, y in pts], fill=255)
    mask = np.asarray(m) > 0
    shade_mask(lay, mask, ramp)


def shade_mask(lay: Layer, mask, ramp):
    up = np.zeros_like(mask)
    up[1:] = mask[:-1]
    left = np.zeros_like(mask)
    left[:, 1:] = mask[:, :-1]
    down = np.zeros_like(mask)
    down[:-1] = mask[1:]
    right = np.zeros_like(mask)
    right[:, :-1] = mask[:, 1:]
    lit = mask & (~up | ~left)
    dark = mask & (~down | ~right) & ~lit
    for sel, c in ((mask, ramp[1]), (lit, ramp[0]), (dark, ramp[2])):
        lay.a[sel] = (*c, 255)


def disc(lay: Layer, x, y, r, c):
    for dy in range(-int(r) - 1, int(r) + 2):
        for dx in range(-int(r) - 1, int(r) + 2):
            if dx * dx + dy * dy <= r * r + 0.3:
                lay.put(x + dx, y + dy, c)


def bezier(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]


# ------------------------------------------------------------------ the eight mutations
def wings(k):
    """Bat-like wings out of both shoulder blades: a bone leading edge to the wrist, three finger
    bones to the tips, a mauve membrane with a scalloped trailing edge. They flap a pixel."""
    f = [0, -1, 0, 1][k]
    b = BOB[k]
    lay = Layer(W, H)
    wrist = (-20, -33 + f + b)
    tips = [(-31, -29 + f + b), (-29, -23 + f + b), (-21, -20 + b)]
    mem = [(-5, -30 + b), wrist, tips[0], (-27, -26 + f + b), tips[1], (-24, -22 + b), tips[2], (-6, -23 + b)]
    fill(lay, mem, MAUVE)
    lay.line(X(-5), Y(-30 + b), X(wrist[0]), Y(wrist[1]), BONE[0])
    for t in tips:
        lay.line(X(wrist[0]), Y(wrist[1]), X(t[0]), Y(t[1]), BONE[1])
    lay.put(X(wrist[0]), Y(wrist[1]) - 1, BONE[0])  # the wrist claw
    lay.outline()
    return np.maximum(lay.a, mirror(lay.a))


def gills(k):
    """Gills as feathery stalks out of each side of the head (three per side, like a salamander's
    frills): a two-pixel stalk with a fringe of filaments on both sides; the tips sway a pixel."""
    b = BOB[k]
    s = [0, 1, 0, -1][k]
    lay = Layer(W, H)
    root = (-9, -42 + b)
    for i, (tx, ty) in enumerate(((-20, -50), (-25, -45), (-21, -41))):
        sw = s if i != 1 else -s
        pts = bezier(root, ((root[0] + tx) / 2, root[1] - 1 + (i - 1) * 1), (tx, ty + b + sw), 10)
        lay.path([(X(x), Y(y)) for x, y in pts], LILAC[1])
        lay.path([(X(x), Y(y) + 1) for x, y in pts[2:]], LILAC[2])
        for j, (x, y) in enumerate(pts[3:], 3):
            lay.put(X(x), Y(y) - 1, LILAC[0])
            if j % 2 == 0:
                lay.put(X(x), Y(y) - 2, LILAC[1])
            lay.put(X(x), Y(y) + 2, LILAC[2])
        disc(lay, X(tx), Y(ty + b + sw), 1, LILAC[0])
    lay.outline()
    return np.maximum(lay.a, mirror(lay.a))


def halo(k):
    """A dull champagne ring hovering just over the hair, tilted towards the viewer; three pale
    specks run round it, a step per frame. With the third eye worn too, the game lifts it over the
    eye (theme.json wear_lift), so the ring crowns the eye."""
    b = [0, -1, -1, 0][k]
    lay = Layer(W, H)
    cx, cy, rx, ry = CX, Y(-63 + b), 10.5, 2.6
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), a))
    for x, y, a in pts:
        lay.put(math.floor(x + 0.5), math.floor(y + 0.5), PEWTER[0] if math.sin(a) < -0.2 else (PEWTER[2] if math.sin(a) > 0.5 else PEWTER[1]))
    lay.outline()
    # a dim glow at the ring's two ends, dithered, so it reads as a halo, not a wire
    for side in (-1, 1):
        for dy in (-1, 1):
            lay.put(math.floor(cx + side * (rx + 2) + 0.5), cy + dy, PEWTER[2], 140)
        lay.put(math.floor(cx + side * (rx + 3) + 0.5), cy, PEWTER[2], 110)
    for i in range(3):
        a = 2 * math.pi * (i / 3 + k / 12)
        lay.put(math.floor(cx + rx * math.cos(a) + 0.5), math.floor(cy + ry * math.sin(a) + 0.5), BONE[0])
    return lay.a


EYE_BIG = {
    "open": """
....kkkkk....
..kkmmmmmkk..
kkmwwwwwwwmkk
.kwwwrrrwwwk.
kkmwwrkrwwmkk
..kkmmmmmkk..
....kkkkk....""",
    "blink": """
.............
..kkkkkkkkk..
kkmmmmmmmmmkk
.kkkkkkkkkkk.
kkmmmmmmmmmkk
..kkkkkkkkk..
.............""",
    "wide": """
....kkkkk....
..kkwwwwwkk..
kkwwwwrwwwwkk
.kwwwrkrwwwk.
kkwwwwrwwwwkk
..kkwwwwwkk..
....kkkkk....""",
}
EYE_SMALL = {
    "open": """
.kkk.
kwwwk
kwrkk
kwwwk
.kkk.""",
    "blink": """
.kkk.
kmmmk
kkkkk
kmmmk
.kkk.""",
    "wide": """
.kkk.
kwwwk
kwkwk
kwwwk
.kkk.""",
}
EYE_MID = {
    "open": """
.kkkkk.
kmwwwmk
kwwrrwk
kwwrkwk
kmwwwmk
.kkkkk.""",
    "blink": """
.kkkkk.
kmmmmmk
kmmmmmk
kkkkkkk
kmmmmmk
.kkkkk.""",
    "wide": """
.kkkkk.
kwwwwwk
kwwwwwk
kwwrkwk
kwwwwwk
.kkkkk.""",
}
EYE_PAL = {"k": INK, "m": MAUVE[1], "w": SCLERA, "r": IRIS}


def eye3(k, look="open"):
    """The third eye: a wide almond eye with pointed lids, open just over the crown (the halo
    crowns it when both are worn), bobbing a pixel; it has its blink and its wide look."""
    b = [0, 0, 1, 1][k]
    lay = Layer(W, H)
    lay.stamp(EYE_BIG[look], X(-6.5), Y(-66 + b), EYE_PAL)
    # a dim mauve brow at each corner, so it sits on the head and does not float like an icon
    x0 = X(-6.5)
    for bx, fx in ((x0 - 1, x0 - 2), (x0 + 13, x0 + 14)):
        lay.put(bx, Y(-64 + b), MAUVE[2], 200)
        lay.put(fx, Y(-63 + b), MAUVE[2], 140)
    return lay.a


def eyes(k, look="open"):
    """Three eyes on mauve stalks growing out of the right hip (the viewer's right), looking
    about: the pupils move between frames."""
    b = BOB[k]
    lay = Layer(W, H)
    root = (8, -12 + b)
    spots = [(16, -15 + b), (24, -10 + b), (18, -6 + b)]
    for i, (ex, ey) in enumerate(spots):
        pts = bezier(root, ((root[0] + ex) / 2, (root[1] + ey) / 2 + (1 if i == 0 else -1)), (ex, ey), 8)
        # dusty rose like the gills, so the stalks read on the darkest floors too
        lay.path([(X(x), Y(y)) for x, y in pts], LILAC[1])
        lay.path([(X(x), Y(y) + 1) for x, y in pts[:-2]], LILAC[2])
        lay.path([(X(x), Y(y) - 1) for x, y in pts[1:-3]], LILAC[0])
    lay.outline()
    for i, (ex, ey) in enumerate(spots):
        art = EYE_MID[look]
        if look == "open" and (k + i) % 2 == 1:
            art = art.replace("kwwrrwk\nkwwrkwk", "kwrrwwk\nkwkrwwk")  # looking the other way
        lay.stamp(art, X(ex) - 3, Y(ey) - 3, EYE_PAL)
    return lay.a


def crystals(k):
    """Three quartz crystals out of the left hip (the viewer's left), each its own prism with an
    ink outline: a pointed end, a lit facet and a shaded facet in amethyst slate, a pale ridge
    between them; a glint runs up the middle one."""
    b = BOB[k]
    out = Layer(W, H)
    # (root centre, tip, half width), back to front
    shards = [((-8, -12), (-15, -18), 2.0), ((-9, -7), (-26, -8), 2.6), ((-8, -9), (-23, -14), 2.6)]
    for (rx, ry), (tx, ty), hw in shards:
        lay = Layer(W, H)
        ry, ty = ry + b, ty + b
        dx, dy = tx - rx, ty - ry
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        sx, sy = rx + dx * 0.7, ry + dy * 0.7
        up = (nx, ny) if ny < 0 else (-nx, -ny)
        dn = (-up[0], -up[1])
        fill(lay, [(rx + up[0] * hw, ry + up[1] * hw), (sx + up[0] * hw, sy + up[1] * hw), (tx, ty), (sx, sy), (rx, ry)], QUARTZ)
        fill(lay, [(rx, ry), (sx, sy), (tx, ty), (sx + dn[0] * hw, sy + dn[1] * hw), (rx + dn[0] * hw, ry + dn[1] * hw)], CRYSTAL_DARK)
        lay.line(X(rx), Y(ry), X(sx), Y(sy), QUARTZ[0])
        lay.outline()
        over(out.a, lay.a)
    (rx, ry), (tx, ty), _ = shards[2]
    t = [0.3, 0.45, 0.6, 0.45][k]
    out.put(X(rx + (tx - rx) * t), Y(ry + (ty - ry) * t + b), (255, 255, 255))
    return out.a


# v0.15m (Mark, 21 Dec 2026, on polish-3: "Tentakel is super cool, misschien vanuit rug laten
# groeien, ipv op de grond?"): the tentacle grows out of the upper back, behind the torso, rises
# past the right shoulder beside the head and curls out at the top. game/tentacle_view.gd draws the
# same curve (theme.json tentacle.root and .rest) when it rises at a colleague or lashes.
TENTACLE_ROOT = (1, -22)
TENTACLE_REST = [(12, -27), (14, -40), (15, -56), (22, -53)]


def tentacle(k, look="open"):
    """A plum tentacle out of the upper back: hidden at its root behind the torso, it rises past
    the right shoulder beside the head and curls out at the tip; pale suckers on its outer side,
    one eye near the top (blink, wide). Its tip curls a pixel per frame."""
    lay = Layer(W, H)
    curl = [0, 1, 0, -1][k]
    b = BOB[k]
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = TENTACLE_REST
    path = bezier(TENTACLE_ROOT, (ax, ay), (bx, by), 12) + bezier((bx, by), (cx + curl, cy), (dx, dy + curl), 8)[1:]
    path = [(x, y + b) for x, y in path]
    n = len(path)
    for i, (x, y) in enumerate(path):
        r = 3.2 * (1 - i / n) + 0.8
        disc(lay, X(x), Y(y), r, PLUM[1])
    mask = lay.a[..., 3] > 0
    shade_mask(lay, mask, PLUM)
    for i, (x, y) in enumerate(path):
        if 3 <= i < n - 4 and i % 2 == 0:
            r = 3.2 * (1 - i / n) + 0.8
            lay.put(X(x + r - 0.6), Y(y), BONE[0])
            lay.put(X(x + r - 0.6), Y(y) + 1, BONE[1])
    lay.outline()
    # its eye near the top (Mark, v0.13: the tentacle blinks)
    ex, ey = path[n - 7]
    lay.stamp(EYE_SMALL[look], X(ex) - 2, Y(ey) - 2, EYE_PAL)
    return lay.a


def shadow(k, look="open"):
    """The second shadow: a figure cast flat on the floor out to the viewer's left, heels at the
    feet, broad shoulders, a pinched neck and a round head furthest out, darker than any floor,
    a mauve rim (brighter on the head and shoulders) so it reads on the dark floors too, two bone
    eyes in its head (blink, wide); its arms creep a pixel."""
    lay = Layer(W, H)
    c = [0, 1, 1, 0][k]
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(X(-3), Y(1)), (X(-3), Y(4)), (X(-12), Y(5)), (X(-20), Y(7)), (X(-23), Y(6)), (X(-24), Y(3)),
               (X(-23), Y(-1)), (X(-20), Y(-2)), (X(-12), Y(0))], fill=255)       # heels to shoulders
    d.rectangle([X(-26), Y(1), X(-24), Y(4)], fill=255)                          # the neck
    d.ellipse([X(-34), Y(-2), X(-26), Y(6)], fill=255)                           # the head
    d.line([X(-14), Y(-1), X(-19 - c), Y(-2)], fill=255, width=2)                # an arm along the side
    d.line([X(-14), Y(6), X(-19 - c), Y(7)], fill=255, width=2)
    mask = np.asarray(m) > 0
    lay.a[mask] = (*SHADE, 230)
    lay.outline(MAUVE[1], 210)
    ring = (lay.a[..., 3] == 210)
    cols = np.arange(W)[None, :] <= X(-19)
    lay.a[ring & cols] = (*MAUVE[0], 230)
    ex, ey = X(-32), Y(2)
    if look == "blink":
        lay.line(ex, ey, ex + 4, ey, BONE[2])
    else:
        for dx in (0, 3):
            lay.put(ex + dx, ey, SCLERA)
            lay.put(ex + dx + 1, ey, SCLERA)
            if look == "wide":
                lay.put(ex + dx, ey - 1, SCLERA)
                lay.put(ex + dx + 1, ey - 1, SCLERA)
    return lay.a


def spores(k):
    """Onboarding complete (the three-mutation transformation): pale spores drifting up round the
    figure, behind it; each rises a pixel per frame."""
    lay = Layer(W, H)
    for i, (x, y) in enumerate(((-15, -46), (15, -40), (-17, -26), (17, -20), (-12, -8), (13, -52), (-19, -36), (19, -30))):
        yy = y - ((k + i) % FRAMES)
        lay.put(X(x), Y(yy), SPORE[i % 2])
        if i % 3 == 0:
            lay.put(X(x), Y(yy) + 1, SPORE[1])
    return lay.a


MUTATIONS = {
    "m-wings": wings, "m-gills": gills, "m-halo": halo, "m-eye3": eye3, "m-eyes": eyes,
    "m-crystals": crystals, "m-tentacle": tentacle, "m-shadow": shadow, "m-full": spores,
}
WITH_EYES = ("m-eye3", "m-eyes", "m-tentacle", "m-shadow")
LIFTED = {"m-halo", "m-eye3"}
# v0.15m: the tentacle grows from the back over the right shoulder, so it crosses the right wing's
# root and the right gills (it is drawn behind them, as in the game: ORDER and theme.json wear order). Every other
# pair keeps to its own zone.
SHOULDER = [{"m-tentacle", "m-wings"}, {"m-tentacle", "m-gills"}]
LIFT = 8  # theme.json wear_lift: the halo rises this far when the third eye is worn too
ORDER = ["m-full", "m-shadow", "m-tentacle", "m-wings", "m-crystals", "m-eyes", "m-gills", "m-halo", "m-eye3"]


def strip(fn, look=None):
    frames = [fn(k, look) if look else fn(k) for k in range(FRAMES)]
    return np.concatenate(frames, axis=1)


# ------------------------------------------------------------------ checks against the characters
def char_frames(path):
    a = np.asarray(Image.open(path).convert("RGBA"))
    fw = a.shape[1] // FRAMES
    return [a[:, k * fw:(k + 1) * fw] for k in range(FRAMES)]


def place(canvas_w, canvas_h, foot_row, fr):
    """A character frame on a mutation-sized canvas the way the game stands both: bottom-centred."""
    out = np.zeros((canvas_h, canvas_w, 4), np.uint8)
    h, w = fr.shape[:2]
    x0 = int(math.floor(-w / 2.0) - math.floor(-canvas_w / 2.0))  # as game/main.gd stands both
    out[foot_row - h + 1:foot_row + 1, x0:x0 + w] = fr
    return out


def check(wear):
    """Every mutation stays out of the frame's colours we forbid, and no two zones overlap."""
    bad = []
    occ = {}
    for name, st in wear.items():
        rgb = {tuple(int(v) for v in px[:3]) for px in st.reshape(-1, 4) if px[3] > 0}
        if rgb & FORBIDDEN:
            bad.append(f"{name}: forbidden colour")
        occ[name] = st[..., 3] > 0
    names = [n for n in occ if n != "m-full"]
    for i, a in enumerate(names):
        for b_ in names[i + 1:]:
            both = (occ[a] & occ[b_]).sum()
            if {a, b_} == LIFTED:  # the game lifts the halo over the eye when both are worn
                continue
            if {a, b_} in SHOULDER:  # v0.15m: the tentacle rises over the shoulder, past these
                continue
            if both > 6:
                bad.append(f"{a} and {b_} overlap ({both} px)")
    return bad


def lifted(wear, n):
    """Frame 0 of a strip as the game draws it with all eight worn (the halo lifted)."""
    f = wear[n][:, :W]
    if n == "m-halo":
        g = np.zeros_like(f)
        g[:-LIFT] = f[LIFT:]
        return g
    return f


def compose(fr_char, layers, foot_row):
    """The game's draw order: the mutations behind the character."""
    c = np.zeros((H, W, 4), np.uint8)
    for lay in layers:
        over(c, lay)
    over(c, place(W, H, foot_row, fr_char))
    return c


def preview(wear):
    """docs/images/v0.15/mutations.png: per character (rows) the base, each mutation alone, all
    eight with the transformation, and all of them over the Super Senior's tier 5."""
    rows = [("speler", "eerstelijns"), ("speler-snel", "hotdesker"), ("speler-zwaar", "sysadmin"), ("speler-vera", "vera")]
    cols = ["base"] + ORDER[1:] + ["all", "tier5+all"]
    S = 3
    cw, ch = W, H
    sheet = Image.new("RGBA", (cw * len(cols) * S, ch * len(rows) * S), (44, 52, 74, 255))
    for r, (src, cid) in enumerate(rows):
        base = char_frames(CHAR / f"{src}.png")[0]
        t5 = char_frames(CHAR / "senior" / f"{cid}-5.png")[0]
        for c, col in enumerate(cols):
            if col == "base":
                img = compose(base, [], FY)
            elif col == "all":
                img = compose(base, [lifted(wear, n) for n in ORDER], FY)
            elif col == "tier5+all":
                img = compose(t5, [lifted(wear, n) for n in ORDER], FY)
            else:
                img = compose(base, [wear[col][:, :W]], FY)
            im = Image.fromarray(img, "RGBA").resize((cw * S, ch * S), Image.NEAREST)
            sheet.alpha_composite(im, (c * cw * S, r * ch * S))
    DOCS.mkdir(parents=True, exist_ok=True)
    sheet.save(DOCS / "mutations.png", optimize=True)
    print("wrote", DOCS / "mutations.png", sheet.size)


def main():
    wear = {}
    for name, fn in MUTATIONS.items():
        st = strip(fn, "open") if name in WITH_EYES else strip(fn)
        wear[name] = st
        Image.fromarray(st, "RGBA").save(WEAR / f"{name}.png", optimize=True)
        if name in WITH_EYES:
            for look in ("blink", "wide"):
                Image.fromarray(strip(fn, look), "RGBA").save(WEAR / f"{name}-{look}.png", optimize=True)
    problems = check(wear)
    for p in problems:
        print("CHECK:", p)
    preview(wear)
    print("wrote", len(wear), "mutation strips", wear["m-wings"].shape[1::-1])
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
