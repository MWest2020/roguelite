#!/usr/bin/env python3
"""Style A's shots, trails, bursts, smoke and dust (docs/reference/style-a.md §3-§5), drawn new
in code after style frame A's pink tickets: a pale glowing face, a rim of the shot's hue, one
pixel of glow round it, and a long broken streak behind it.

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/things/fx.py [--check <folder>]

What is different from draw.py's small sprites: a shot is not one picture that the engine turns
(a turned sprite turns its light and breaks its rim) but a small scene of shapes that is drawn
once per direction, sixteen times, on the pixel grid: the rim is closed and the light comes from
the top left in every one of them, and what has an up and a down (a face, a keyboard) is mirrored
when it flies to the left so it is never upside down. `game/stylea/shots.gd` draws them; the
table it reads is `stylea/shots.json`, written here.

Per shot:  projectiles/<name>.png        the shot pointing right (the path the game knows)
           projectiles/a16/<name>.png    its 16 directions (or 1 for a shot that never turns)
Trails:    projectiles/a16/trail-<hue>-<back>.png   16 directions x 4 rows (short and long, each
           in two phases the game alternates), starting `back` pixels behind the shot's middle.
Called by draw.py's main (so build.py builds and checks all of it).
"""
import importlib.util
import json
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent


def _load(name: str, path: pathlib.Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


draw = _load("things_draw", HERE / "draw.py")
C, OUT = draw.C, draw.OUT
WHITE, PAPER, INK = draw.WHITE, draw.PAPER, draw.INK
FRAMES = 16
SS = 6
CROSS = ndi.generate_binary_structure(2, 1)

# The hues. Each: [pale, light, hot, deep, dark]: a face is pale with a white light edge and a
# `light` shade edge, its marks and its rim are `hot`, its glow is `deep`; a trail runs
# light -> hot -> deep -> dark as it thins.
PINK = [C("#FFD0E4"), C("#FF8CC0"), C("#FF2E88"), C("#C22670"), C("#7A1848")]
CYAN = [C("#DCE6EC"), C("#A8F0FF"), C("#2DE2C4"), C("#12A5B0"), C("#0C5F6B")]
AMBER = [C("#FFF2A8"), C("#FFC56B"), C("#FF9F1C"), C("#D9621A"), C("#8A3A0C")]
HUES = {"pink": PINK, "cyan": CYAN, "amber": AMBER}
# The enemy's pink after the fourth gate ("flat and hot"): a thinning ring of the dark pink
# round the glow, and a trail whose body is frame A's rose with the hot pink only at its tail.
HALO = {"pink": PINK[4], "amber": AMBER[4]}
TRAIL_HUES = {"pink": [PINK[0], PINK[0], PINK[1], PINK[2], PINK[3]], "cyan": CYAN,
              "amber": [AMBER[0], AMBER[0], AMBER[1], AMBER[2], AMBER[3]]}
# Who throws what (phase 1c, for the reviewers to decide): the game's rule is the player
# cyan-white and the enemy pink; style frame A has the hero throwing pink tickets. Every shot is
# built a second time with the sides swapped (the player pink with a pale core, the enemy amber
# with a white core), under projectiles/a16/swap/, and `sides` in shots.json says which set the
# game shows: "game" (as it is) or "frame-a". Data only: game/stylea/shots.gd reads the switch.
SWAP = {"pink": "amber", "cyan": "pink"}
SIDES = "game"


# ------------------------------------------------------------------ a scene of shapes, per direction

class Scene:
    """Shapes in the shot's own space: the middle is (0, 0), +x is where it flies, y is down.
    Units are pixels. Painted in order; `ramp` (light, base, shade) lights a shape from the top
    left after it is turned; a plain `colour` is flat."""

    def __init__(self, upright: bool = True):
        self.items = []
        self.upright = upright

    def poly(self, pts, colour=None, ramp=None, thr=0.5, cut=False):
        self.items.append(("poly", [tuple(map(float, p)) for p in pts], colour, ramp, thr, cut))
        return self

    def rect(self, x0, y0, x1, y1, colour=None, ramp=None, thr=0.5, cut=False):
        return self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], colour, ramp, thr, cut)

    def disc(self, cx, cy, rx, ry=None, colour=None, ramp=None, thr=0.5, cut=False):
        ry = ry or rx
        pts = [(cx + math.cos(t * math.tau / 40) * rx, cy + math.sin(t * math.tau / 40) * ry) for t in range(40)]
        return self.poly(pts, colour, ramp, thr, cut)

    def line(self, x0, y0, x1, y1, colour):
        """A one-pixel line (stepped, never thicker), from pixel middle to pixel middle."""
        self.items.append(("line", [(float(x0), float(y0)), (float(x1), float(y1))], colour, None, 0.0, False))
        return self

    def dot(self, x, y, colour):
        return self.line(x, y, x, y, colour)

    def mirrored(self) -> "Scene":
        """The scene looking the other way (x mirrored)."""
        out = Scene(self.upright)
        out.items = [(kind, [(-x, y) for x, y in pts], colour, ramp, thr, cut) for kind, pts, colour, ramp, thr, cut in self.items]
        return out

    def radius(self) -> float:
        return max(math.hypot(x, y) for it in self.items for x, y in it[1])

    def back(self) -> int:
        """How far behind its middle the shot reaches (whole pixels), pointing right."""
        return int(math.ceil(-min(x for it in self.items if not it[5] and it[0] == "poly" for x, _ in it[1])))

    def size(self) -> tuple:
        """(length, height) of the lit body pointing right, without rim and glow."""
        xs = [x for it in self.items if it[0] == "poly" and not it[5] and it[3] is not None for x, _ in it[1]]
        ys = [y for it in self.items if it[0] == "poly" and not it[5] and it[3] is not None for _, y in it[1]]
        if not xs:
            xs = [x for it in self.items for x, _ in it[1]]
            ys = [y for it in self.items for _, y in it[1]]
        return max(xs) - min(xs), max(ys) - min(ys)

    def render(self, s: int, angle: float) -> tuple:
        """The scene turned by `angle` in an s x s frame whose middle is a pixel corner:
        (RGBA array, the mask of everything solid)."""
        angle = clean(angle)
        ca, sa = math.cos(angle), math.sin(angle)
        flip = self.upright and ca < -1e-6
        out = np.zeros((s, s, 4), np.uint8)
        masks = []

        def turn(p):
            x, y = p[0], (-p[1] if flip else p[1])
            return (x * ca - y * sa + s / 2.0, x * sa + y * ca + s / 2.0)

        for kind, pts, colour, ramp, thr, cut in self.items:
            if kind == "line":
                img = Image.new("L", (s, s), 0)
                a, b = turn(pts[0]), turn(pts[1])
                ImageDraw.Draw(img).line([(math.floor(a[0]), math.floor(a[1])), (math.floor(b[0]), math.floor(b[1]))], fill=255)
                m = np.asarray(img) > 0
            else:
                img = Image.new("L", (s * SS, s * SS), 0)
                ImageDraw.Draw(img).polygon([(x * SS - 0.5, y * SS - 0.5) for x, y in map(turn, pts)], fill=255)
                cov = np.asarray(img, np.float64).reshape(s, SS, s, SS).mean((1, 3)) / 255.0
                m = cov >= thr
            masks.append((m, colour, ramp, cut, kind))
        body = np.zeros((s, s), bool)
        for m, colour, ramp, cut, kind in masks:
            if cut:
                body &= ~m
            elif kind == "poly" and (ramp is not None):
                body |= m
        # (a flat shape or a line only shows where the lit shapes are, or stands alone when the
        # scene has no lit shape at all)
        has_body = body.any()
        solid = np.zeros((s, s), bool)
        pad = np.pad(body, 1)
        top, left, bot, right = pad[:-2, 1:-1], pad[1:-1, :-2], pad[2:, 1:-1], pad[1:-1, 2:]
        for m, colour, ramp, cut, kind in masks:
            if cut:
                out[m] = 0
                solid &= ~m
                continue
            if has_body and ramp is None:
                m = m & body
            if has_body and ramp is not None:
                m = m & body
            if ramp is not None:
                light, base, shade = ramp
                out[m] = (*base, 255)
                out[m & (~bot | ~right)] = (*shade, 255)
                lit = m & (~top | ~left) & ~(~bot & ~left & m) & ~(~right & ~top & m)
                out[lit] = (*light, 255)
            else:
                out[m] = (*colour, 255)
            solid |= m
        return out, solid


def clean(angle: float) -> float:
    """A direction between the eight main ones is drawn on the pixel-art slope of one in two
    (26.6 degrees, not 22.5), so a straight edge is a regular stair of two-pixel steps and not
    a ragged one. Four degrees off, which the eye does not see on a shot of 16 pixels."""
    k = int(round(angle / (math.tau / FRAMES))) % FRAMES
    if k % 2 == 0:
        return k * math.tau / FRAMES
    quarter, odd = divmod(k, 4)
    return quarter * math.pi / 2 + (math.atan(0.5) if odd == 1 else math.atan(2.0))


def ring(a: np.ndarray, solid: np.ndarray, colour: tuple, round_: bool = False) -> np.ndarray:
    """One pixel of `colour` round everything solid; returns the new solid mask."""
    grown = ndi.binary_dilation(solid, structure=CROSS)
    edge = grown & ~solid
    a[edge] = (*colour, 255)
    return grown


def frames_of(scene: Scene, rim: tuple, glow: tuple, turn: bool = True, s: int = 0, halo: tuple = None) -> list:
    """The scene in every direction, each with its rim and its glow; `halo`: one more pixel
    round the glow in that colour, every other pixel (the glow thinning out, frame A's soft
    edge; the pattern is the picture's own, a shot moves in whole pixels)."""
    if s == 0:
        s = int(math.ceil((scene.radius() + 3.5) * 2))
        s += -s % 4
    out = []
    for k in range(FRAMES if turn else 1):
        a, solid = scene.render(s, k * math.tau / FRAMES)
        if rim is not None:
            solid = ring(a, solid, rim)
        if glow is not None:
            solid2 = ring(a, solid, glow)
            if halo is not None:
                edge = ndi.binary_dilation(solid2, structure=CROSS) & ~solid2
                yy, xx = np.mgrid[0:s, 0:s]
                a[edge & ((xx + yy) % 2 == 0)] = (*halo, 255)
        out.append(a)
    return out


def strip(frames: list) -> np.ndarray:
    return np.concatenate(frames, axis=1)


def save(a: np.ndarray, rel: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(a, "RGBA").save(p, optimize=True)


def cropped(a: np.ndarray) -> np.ndarray:
    """A frame cut to what is in it, grown to multiples of 4 round its middle."""
    ys, xs = np.where(a[..., 3] > 0)
    h, w = a.shape[:2]
    hx = max(w / 2 - xs.min(), xs.max() + 1 - w / 2)
    hy = max(h / 2 - ys.min(), ys.max() + 1 - h / 2)
    hx, hy = int(math.ceil(hx / 2.0)) * 2, int(math.ceil(hy / 2.0)) * 2
    return a[h // 2 - hy:h // 2 + hy, w // 2 - hx:w // 2 + hx]


TABLE = {"shots": {}, "trails": {}, "swap": {}, "beams": {}}
CHECK = {}
CHECK_SWAP = {}


def shot(name: str, scene: Scene, hue: str, turn: bool = True, trail: bool = True, rim=None, glow=None, long_: bool = True, swap: bool = False, face: str = "") -> None:
    """Writes a shot's pictures and its line in the table. `swap`: the same shot of the other
    set (its scene built in the swapped hue by the caller). `face`: "mirror" for a shot that
    never turns but looks where it flies (two pictures: flying right, flying left)."""
    ramp = HUES[hue]
    fr = frames_of(scene, rim or ramp[2], glow or ramp[3], turn, halo=HALO.get(hue))
    if face == "mirror":
        # (lit from the top left in both: the mirrored one is rendered, not flipped)
        fr = fr[:1] + [None]
        fr[1] = frames_of(scene.mirrored(), rim or ramp[2], glow or ramp[3], False, halo=HALO.get(hue))[0]
    s = fr[0].shape[0]
    sub = "a16/swap" if swap else "a16"
    save(strip(fr), f"projectiles/{sub}/{name}.png")
    if not swap:
        save(cropped(fr[0]), f"projectiles/{name}.png")
    # (where the trail starts)
    # (it lies under the shot, so it may begin under the rim: no gap at any angle)
    # (a shot that never turns: inside its narrowest half, so no side shows a gap)
    back = scene.back() if turn else max(2, int(min(scene.size()) / 2) - 2)
    back += back % 2
    entry = {"atlas": f"projectiles/{sub}/{name}.png", "frame": s, "cols": len(fr)}
    if face:
        entry["face"] = face
    if trail:
        # Frame A's proportions: the streaks leave the shot inside its height and the longest
        # runs 1.2 of its length; a shot that spins or tumbles has shorter ones.
        length, height = scene.size()
        h = max(3, int(round((height + 2) * 0.66)))
        n = int(round((length + 2) * (1.2 if long_ else 0.85)))
        entry["trail"] = _trail(hue, back, h, min(n, 26))
        # (how far the long trail reaches behind the shot's middle: the game shows it only
        # once the shot has flown that far, so a trail never runs back through who threw it)
        entry["reach"] = back + min(n, 26)
    (TABLE["swap"] if swap else TABLE["shots"])[f"projectiles/{name}.png"] = entry
    (CHECK_SWAP if swap else CHECK)[name] = fr


# ------------------------------------------------------------------ trails

_TRAILS = {}


def _streak(sc: Scene, x0: float, row: float, n: int, ramp: list, solid: float, shift: int, thick: int = 0) -> None:
    """One streak behind a shot, drawn back from x0 along pixel row `row` over n pixels: whole
    for its first `solid` part (the first `thick` pixels of it two rows high), then dashes that
    grow shorter with gaps that grow longer; light by the shot, the hot hue, the deep hue and
    the dark one at its end. `shift` moves the breaks back (the second phase: it streams)."""
    whole = int(round(n * solid))
    pattern = [0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    run = None

    def tone(i):
        f = i / max(n, 1)
        return ramp[1] if f < 0.3 else ramp[2] if f < 0.62 else ramp[3] if f < 0.86 else ramp[4]

    def flush():
        nonlocal run
        if run is not None:
            a, b, col = run
            sc.line(x0 - a - 0.5, row + 0.5, x0 - b - 0.5, row + 0.5, col)
            run = None

    for i in range(n + 4):
        j = i - whole - shift
        on = j < 0 or (j < len(pattern) and bool(pattern[j]))
        if not on:
            flush()
            continue
        col = tone(min(i, n - 1))
        if run is not None and run[2] == col:
            run = (run[0], i, col)
        else:
            flush()
            run = (i, i, col)
    flush()
    if thick > 0:
        sc.line(x0 - 0.5, row + 1.5, x0 - thick - 0.5, row + 1.5, ramp[1])


def _trail_scene(ramp: list, back: int, h: int, n: int, phase: int) -> Scene:
    """Frame A's streaks behind a ticket: not one solid tail but three thin lines of light that
    leave the shot at different heights and lengths (the middle one the longest and two pixels
    high by the shot, one near its upper edge, a shorter one near its lower edge), each breaking
    into dashes, and two loose sparks beyond them. The second phase has every break two pixels
    further back: alternated, the streaks seem to stream."""
    sc = Scene(upright=False)
    x = -float(back) + 1.0
    p = phase * 2
    side = max(2, int(round(h / 2.0)) - 1)
    _streak(sc, x, -1, n, ramp, 0.58, p, thick=max(3, int(n * 0.4)))
    _streak(sc, x - 1, -1 - side, int(round(n * 0.62)), ramp, 0.4, p)
    _streak(sc, x - 3, side, int(round(n * 0.45)), ramp, 0.35, p)
    # two sparks: one above the far end, one below the middle
    sc.dot(x - n * 0.9 - p + 0.5, -side - 1.5, ramp[3])
    sc.dot(x - n * 0.7 - p + 0.5, side + 2.5, ramp[4])
    return sc


def _trail(hue: str, back: int, h: int, n: int) -> str:
    rel = f"projectiles/a16/trail-{hue}-{back}-{h}-{n}.png"
    if rel in _TRAILS:
        return rel
    s = (back + n + 8) * 2
    s += -s % 4
    rows = []
    for short, phase in ((True, 0), (True, 1), (False, 0), (False, 1)):
        sc = _trail_scene(TRAIL_HUES[hue], back, h if not short else max(3, h - 1), n if not short else int(round(n * 0.55)), phase)
        rows.append(strip([sc.render(s, k * math.tau / FRAMES)[0] for k in range(FRAMES)]))
    a = np.concatenate(rows, axis=0)
    save(a, rel)
    _TRAILS[rel] = a
    TABLE["trails"][rel] = {"frame": s, "rows": 4}
    return rel


# ------------------------------------------------------------------ the enemy's shots (pink)

def _face(hue: list) -> tuple:
    return (WHITE, hue[0], hue[1])


def _card(w: float = 8.0, h: float = 4.0, hue: list = PINK) -> Scene:
    """Frame A's ticket: an oblong of 16 x 8, pale, lit from the top left."""
    return Scene().rect(-w, -h, w, h, ramp=_face(hue))


def enemy_shots(hue: str = "pink", swap: bool = False) -> None:
    H = HUES[hue]
    hot, deep, dark = H[2], H[3], H[4]

    def _card(w: float = 8.0, h: float = 4.0) -> Scene:
        return Scene().rect(-w, -h, w, h, ramp=_face(H))

    def shot(name, sc, _hue, **kw):
        globals()["shot"](name, sc, hue, swap=swap, **kw)

    # The card family. Each has its own outline and ONE bold mark, so they stay apart when
    # turned and at the size of the game.
    # The ticket of the frame: a notch two pixels deep in both ends, one bold bar.
    sc = _card()
    sc.rect(-8.5, -2, -6, 2, cut=True).rect(6, -2, 8.5, 2, cut=True)
    sc.rect(-2, -2, 2, 2, hot)
    shot("e-ticket", sc, "pink")
    # The Customer's complaint: a card with a torn corner and two angry eyes.
    sc = _card()
    sc.poly([(8.5, -4.5), (4, -4.5), (8.5, 0)], cut=True)
    sc.rect(-5, -2, -2, 1, dark).rect(1, -2, 4, 1, dark)
    shot("e-complaint", sc, "pink")
    # The Postman's parcel: a boxier card, tape across both ways. (Phase 1c: 10 x 8, it was
    # 12 x 10 and two side by side hid a face; its trail is the short kind.)
    sc = _card(5.0, 4.0)
    sc.rect(-1, -4, 1, 4, hot).rect(-5, -1, 5, 1, hot)
    shot("e-parcel", sc, "pink", long_=False)
    # A keycap: cut corners, a raised top.
    sc = Scene().poly([(-7, -2), (-5, -4), (5, -4), (7, -2), (7, 2), (5, 4), (-5, 4), (-7, 2)], ramp=_face(H))
    # (phase 1c: the top is a solid block with a light upper edge; the thin frame it had broke
    # into loose pixels on the slanted directions)
    sc.rect(-3, -2, 3, 2, ramp=(H[1], hot, deep))
    shot("e-keycap", sc, "pink")
    # The circle family (never turned): a white heart in a pale disc.
    sc = Scene().disc(0, 0, 5.6, ramp=_face(H)).disc(-0.5, -0.5, 2.6, colour=WHITE)
    shot("e-circle", sc, "pink", turn=False)
    # The Manager's chat bubble: a tail at the lower left, three dots.
    sc = Scene().disc(0, -1, 6.4, 4.8, ramp=_face(H)).poly([(-5, 1), (-2, 3), (-5.5, 6)], ramp=_face(H))
    for x in (-3, 0, 3):
        sc.rect(x - 1, -2, x + 1, 0, hot)
    shot("e-chat", sc, "pink", turn=False)
    # A cup of cold coffee seen from above: the rim, the coffee, an ear.
    sc = Scene().disc(-0.5, 0, 5.6, ramp=_face(H)).rect(4, -2, 7.4, 2, ramp=_face(H))
    sc.disc(-0.5, 0, 3.4, colour=dark).rect(-2.5, -2, -0.5, -1, H[1])
    shot("e-coffee", sc, "pink", turn=False)
    # The diamond family (never turned).
    def dia(r: float) -> list:
        return [(-r, 0), (0, -r), (r, 0), (0, r)]
    sc = Scene().poly(dia(7.5), ramp=_face(H)).poly(dia(3.0), colour=WHITE).poly(dia(4.6), colour=H[0], thr=2.0)
    shot("e-diamond", sc, "pink", turn=False)
    # A memo: a page in it with a folded corner and two lines.
    sc = Scene().poly(dia(7.5), ramp=_face(H))
    sc.rect(-3, -4, 3, 4, WHITE).poly([(1, -4), (3, -4), (3, -2)], H[1], thr=0.3)
    sc.line(-1.5, -0.5, 1.5, -0.5, hot).line(-1.5, 1.5, 0.5, 1.5, hot)
    shot("e-memo", sc, "pink", turn=False)
    # A form: three ruled lines and a box to tick.
    sc = Scene().poly(dia(7.5), ramp=_face(H))
    sc.rect(-1, -5, 1, -3, hot)
    for y in (-1.5, 0.5, 2.5):
        sc.line(-3.5 + abs(y) * 0.6, y, 3.5 - abs(y) * 0.6, y, hot)
    shot("e-form", sc, "pink", turn=False)
    # The arrow family: a dart with a white heart, its fins behind.
    sc = Scene(upright=False)
    sc.poly([(8, 0), (1, -4.5), (2, -1.5), (-4, -1.5), (-7, -4), (-5.5, 0), (-7, 4), (-4, 1.5), (2, 1.5), (1, 4.5)], ramp=_face(H))
    sc.rect(-2, -0.5, 4, 0.5, hot)
    shot("e-fish", sc, "pink")
    # The star family: a crescent, its back leading.
    sc = Scene(upright=False).disc(0, 0, 7.4, ramp=_face(H)).disc(-4.6, 0, 6.4, cut=True)
    shot("e-crescent", sc, "pink")

    # Phase 2 (floors 2-4): what the open plan, HR and Marketing throw. Each keeps its family's
    # outline (theme.json enemyShots: the card family turns, the circle and diamond families do
    # not) and carries one bold mark of its own.
    # The Developer's code: a card with angle brackets, a slash between them.
    # (phase 3, floor 7's gate round 1: "three bosses, one shot shape": the CTO's ring of these flew
    # beside the CFO's banknotes, both pink oblongs; the outline itself is now the tag, a long
    # hexagon pointed at both ends, a code chip, the slash bold in it; AGENTS.md rule 8)
    sc = Scene().poly([(-9.5, 0), (-5.5, -4), (5.5, -4), (9.5, 0), (5.5, 4), (-5.5, 4)], ramp=_face(H))
    sc.line(-5.5, 0, -4, -1.5, hot).line(-5.5, 0, -4, 1.5, hot).line(5.5, 0, 4, -1.5, hot).line(5.5, 0, 4, 1.5, hot)
    sc.rect(-0.5, -2.5, 1.5, -0.5, dark).rect(-1.5, 0.5, 0.5, 2.5, dark)
    shot("e-code", sc, "pink")
    # The Printer's page: a taller card, a folded corner and three printed lines.
    sc = Scene().rect(-6, -5, 6, 5, ramp=_face(H)).poly([(6.5, -5.5), (3, -5.5), (6.5, -2)], cut=True)
    sc.poly([(3, -5), (3, -2), (6, -2)], H[1], thr=0.3)
    for y, x1 in ((-2, 1), (0.5, 3.5), (3, 2)):
        sc.line(-3.5, y, x1, y, hot)
    shot("e-paper", sc, "pink")
    # Phase 3 (floors 5-7): the CFO's budget cut: a banknote, the card family's outline a little wider, a pale oval seal
    # in its middle with a dark bar through it, a hot pip in each end.
    # (floor 7's gate round 1: the banknote was the CTO's tag and the tickets' oblong with another
    # glyph; now the outline is coins: three overlapping discs in a row, the scalloped edge reads at
    # play speed, a dark crescent where one coin lies on the next, a hot pip in each; still a card
    # in the Core and it still turns along its flight)
    sc = Scene()
    for x in (-7.0, 0.0, 7.0):
        sc.disc(x, 0, 4.4, ramp=_face(H))
        if x > -7.0:
            sc.rect(x - 4.2, -2, x - 3.2, 2, dark)
        sc.rect(x - 1, -1, x + 1, 1, hot)
    shot("e-budget", sc, "pink")
    # Doom scrolling (the Engagement Farmer, Purpose): a phone held sideways, its screen a dark
    # band with a pink bar scrolling up it.
    sc = Scene().rect(-8, -4.5, 8, 4.5, ramp=_face(H))
    sc.rect(-5.5, -2.5, 5.5, 2.5, dark).rect(-4, -1.5, 2, -0.5, hot).rect(-4, 0.5, 4, 1.5, H[1])
    shot("e-doom", sc, "pink")
    # Toner: a round blot of toner with a pale shine and two drips off its lower edge.
    sc = Scene().disc(0, -0.5, 5.6, ramp=_face(H)).disc(0, -0.5, 3.8, colour=dark)
    sc.rect(-2, 3, -1, 5.5, dark).rect(1.5, 3, 2.5, 4.5, dark).rect(-2, -3, -0.5, -2, H[1])
    shot("e-toner", sc, "pink", turn=False)
    # A like: a heart (phase 3, f4 gate: it was a heart in the circle family's disc and read as the Ring
    # Light's flash and the spore, AGENTS.md rule 8; now the outline itself is the heart), a white shine
    # in its upper left lobe.
    heart = [(16 * math.sin(t) ** 3 * 0.4, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * 0.4 - 0.4)
             for t in (i * math.tau / 48 for i in range(48))]
    sc = Scene().poly(heart, ramp=_face(H))
    sc.rect(-4, -3, -2, -1, WHITE).rect(1, -1, 3, 1, hot)
    shot("e-like", sc, "pink", turn=False)
    # The Ring Light's flash: a hollow ring (its own lamp in small) with four short flare points, a white
    # inner edge (phase 3: it was a star in a disc, the same round outline as the like and the spore).
    flare = []
    for i in range(64):
        t = i * math.tau / 64
        spike = max(0.0, math.cos(4 * t)) ** 40
        r = 5.0 + 3.0 * spike
        flare.append((math.cos(t) * r, math.sin(t) * r))
    sc = Scene().poly(flare, ramp=_face(H)).disc(0, 0, 3.0, cut=True)
    for t in range(0, 40, 5):
        a = t * math.tau / 40
        sc.dot(round(math.cos(a) * 3.8), round(math.sin(a) * 3.8), WHITE)
    shot("e-flash", sc, "pink", turn=False)
    # A KPI: the diamond with a rising bar chart in it.
    sc = Scene().poly(dia(7.5), ramp=_face(H))
    sc.rect(-4, 1, -2, 3, hot).rect(-1, -1, 1, 3, hot).rect(2, -2, 4, 3, hot)
    shot("e-kpi", sc, "pink", turn=False)
    # An objection: the diamond with a bold exclamation mark.
    sc = Scene().poly(dia(7.5), ramp=_face(H))
    sc.rect(-1, -4.5, 1, 1, hot).rect(-1, 2.2, 1, 4, hot)
    shot("e-objection", sc, "pink", turn=False)
    # The Fungus's spore (floor 4's spawner): an irregular puff, lumpy all round, three dark seeds in it
    # (phase 3, f4 gate: it was a round pod, the like's and the flash's outline).
    puff = []
    for i in range(48):
        t = i * math.tau / 48
        r = 5.2 + 1.3 * math.sin(3 * t + 0.6) + 0.6 * math.sin(5 * t + 1.9)
        puff.append((math.cos(t) * r, math.sin(t) * r * 0.9))
    sc = Scene().poly(puff, ramp=_face(H))
    sc.rect(-3, -2, -1, 0, dark).rect(1, -3, 3, -1, dark).rect(-1, 1, 1, 3, dark)
    shot("e-spore", sc, "pink", turn=False)

    # Phase 3 (floors 5-7). The Consultant's invoice (also the Printer's and the CFO's): the diamond with a bold
    # price tag in it, its point to the left, a dark hole for the string.
    sc = Scene().poly(dia(7.5), ramp=_face(H))
    sc.poly([(-5.5, 0), (-2, -3.6), (4.5, -3.6), (4.5, 3.6), (-2, 3.6)], hot)
    sc.disc(-2, 0, 1.3, colour=dark).rect(1, -1.5, 3, 1.5, H[1])
    shot("e-invoice", sc, "pink", turn=False)
    # The Plumber's fitting: the diamond with a bold pipe elbow in it, a dark collar at each end.
    sc = Scene().poly(dia(7.5), ramp=_face(H))
    sc.rect(-5, 0, 2, 3, hot).rect(-1, -5, 2, 3, hot)
    sc.rect(-5.5, -0.5, -4, 3.5, dark).rect(-1.5, -5.5, 2.5, -4, dark)
    shot("e-fitting", sc, "pink", turn=False)

    # Phase 4: the three Greats of quarter 2 (floors 9-14), each its own outlines (AGENTS.md rule 8), none a floor 1-8 boss's.
    # The Endless Meeting's agenda point (its rings): the speakerphone's three-cornered outline, a dark grille in its middle,
    # a hot light in each corner.
    sc = Scene().poly([(0, -7.5), (7.2, 5), (-7.2, 5)], ramp=_face(H)).disc(0, 1.2, 2.2, colour=dark)
    for x, y in ((-0.75, -4.5), (3.2, 2.5), (-4.7, 2.5)):
        sc.rect(x, y, x + 1.5, y + 1.5, hot)
    shot("e-agenda", sc, "pink", turn=False)
    # Its minutes (the fan): two pages, one laid over the other askew, the front one ruled.
    sc = Scene().rect(-7, -7.5, 3, 4, ramp=_face(H)).rect(-3.5, -4, 7, 7.5, ramp=_face(H))
    sc.line(-3.5, -4, 6.5, -4, deep).line(-3.5, -4, -3.5, 7, deep)
    for y, x1 in ((-1.5, 4.5), (1, 4.5), (3.5, 2.5)):
        sc.line(-1.5, y, x1, y, hot)
    shot("e-minutes", sc, "pink", turn=False)
    # The Deadline's deadlines (the fan): an hourglass, the sand run down into its lower bulb.
    sc = Scene().poly([(-6, -7.5), (6, -7.5), (1.4, 0), (6, 7.5), (-6, 7.5), (-1.4, 0)], ramp=_face(H))
    sc.poly([(-4.2, 6.2), (4.2, 6.2), (0, 2.2)], hot).poly([(-2.5, -6.2), (2.5, -6.2), (0, -3.8)], H[1])
    shot("e-hourglass", sc, "pink", turn=False)
    # Its ticks (the ring of cards): a calendar page torn off, two binder lugs on top, a hot header, the day a dark block,
    # its lower edge torn.
    sc = Scene().rect(-6.5, -5, 6.5, 5.5, ramp=_face(H)).rect(-4.5, -7, -3, -4, ramp=_face(H)).rect(3, -7, 4.5, -4, ramp=_face(H))
    sc.rect(-6.5, -4, 6.5, -2, hot).rect(-2, -0.5, 2, 3, dark)
    for x in (-6.5, -2.5, 1.5):
        sc.poly([(x, 6), (x + 2, 4), (x + 4, 6)], cut=True)
    shot("e-calpage", sc, "pink")
    # Its overtime storm (the dense ring): an alarm clock, two bells on top and two feet, a white face with its hands.
    sc = Scene().disc(0, 1, 5.4, ramp=_face(H)).disc(-4.4, -4.2, 2.3, ramp=_face(H)).disc(4.4, -4.2, 2.3, ramp=_face(H))
    sc.rect(-4.5, 5, -3, 7.5, ramp=_face(H)).rect(3, 5, 4.5, 7.5, ramp=_face(H))
    sc.disc(0, 1, 3.5, colour=WHITE).line(0, 1, 0, -1.5, dark).line(0, 1, 2, 1, dark)
    shot("e-alarm", sc, "pink", turn=False)
    # The Deep-Sea Director's glint (its lure's fan and its pressure ring): the lure's bulb, a drop pointing up, a hot core
    # and a white shine.
    sc = Scene().disc(0, 1.5, 5.2, ramp=_face(H)).poly([(0, -8), (3.7, -1.5), (-3.7, -1.5)], ramp=_face(H))
    sc.disc(0.5, 2, 2.4, colour=hot).rect(-3, -1, -1.5, 0.5, WHITE)
    shot("e-lure", sc, "pink", turn=False)


# ------------------------------------------------------------------ the player's shots (cyan-white)

def player_shots(hue: str = "cyan", swap: bool = False) -> None:
    H = HUES[hue]
    # (the swapped set: frame A's pink with a pale core)
    face = (WHITE, WHITE, H[1]) if hue == "cyan" else (WHITE, H[0], H[1])
    # The page: white paper, a folded corner, two lines, a stub.
    sc = Scene().rect(-7, -4, 7, 4, ramp=face)
    sc.poly([(4, -4), (7, -4), (7, -1)], H[1], thr=0.3)
    sc.line(-4.5, -1.5, 1.5, -1.5, H[3]).line(-4.5, 0.5, 3.5, 0.5, H[3]).line(-4.5, 2.5, 0.5, 2.5, H[2])
    shot("default", sc, hue, swap=swap)


# ------------------------------------------------------------------ what the player's items throw

BOXR = (C("#E0CBA3"), C("#C8B48E"), C("#937A5D"))
STEELR = (C("#99AFBA"), C("#6A7182"), C("#56607A"))
DARKR = (C("#56607A"), C("#3A3F4E"), C("#2B3140"))
PAPERR = (WHITE, C("#F4F1E8"), C("#DCE6EC"))
GOLDR = (C("#FFF2A8"), C("#FFD84A"), C("#D9A51E"))
BLUER = (C("#A8D8FF"), C("#4DA3FF"), C("#2458A6"))
REDR = (C("#FF8A7A"), C("#E5484D"), C("#9E2A36"))
AMBERR = (C("#FFC56B"), C("#FF9F1C"), C("#D9621A"))
BROWNR = (C("#B8765A"), C("#7A4E2D"), C("#5A3A22"))
CREAMR = (WHITE, C("#FFE4C8"), C("#F6C8A0"))
LINE = C("#6A7182")
DEEP = C("#2B3140")


# Phase 1d (the gate: "Mike throws yellow smileys, Hank beige keyboards, each with only a cyan
# rim"): the style lock says the player's shots are cyan-white, face too. An item's shot keeps its
# shape and its details but is drawn in the cyan-white ramp: a light thing white, a dark thing
# the pale cyan, small dark parts (keys, eyes, lines) in the deep cyan, so it reads by its shape.
CW_LIGHT = (WHITE, C("#DCE6EC"), C("#A8F0FF"))
CW_DARK = (C("#DCE6EC"), C("#A8F0FF"), C("#12A5B0"))


def _lum(c) -> float:
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def _cw_one(c):
    """A flat colour of a player's item shot in the cyan-white family, by its value."""
    v = _lum(c)
    return C("#0C5F6B") if v < 110 else C("#12A5B0") if v < 175 else C("#A8F0FF") if v < 232 else C("#DCE6EC")


def cyan_white(sc: "Scene") -> "Scene":
    """The same scene in the player's cyan-white (see CW_LIGHT): ramps by their base's value,
    flat colours by their own."""
    out = Scene(upright=sc.upright)
    for kind, pts, colour, ramp, thr, cut in sc.items:
        if ramp is not None:
            ramp = CW_LIGHT if _lum(ramp[1]) >= 150 else CW_DARK
        if colour is not None:
            colour = _cw_one(colour)
        out.items.append((kind, pts, colour, ramp, thr, cut))
    return out


def item_shots(hue: str = "cyan", swap: bool = False) -> None:
    """The skins of the items a run can pick up or start with (themes/b_helpdesk/items/*.json
    `visual.projectileSprite`): each the thing itself, its shape and details, with the player's
    cyan rim and glow. In the game's set (not `swap`) the thing is drawn in cyan-white too
    (cyan_white): whatever flies cyan-white is the player's."""
    def shot(name, sc, _hue, **kw):
        globals()["shot"](name, sc if swap else cyan_white(sc), hue, swap=swap, **kw)


    # The stress ball (the helpdesk tech starts with it): a yellow ball with a flat face; it spins.
    # (Phase 1c: its face stays upright in every direction, it was drawn turned and flew upside
    # down; it looks where it flies: two pictures, right and left. Only its streaks turn.)
    sc = Scene().disc(0, 0, 5.6, ramp=GOLDR)
    sc.rect(-2, -2, 0, 0, DEEP).rect(2, -2, 4, 0, DEEP).line(-0.5, 2.5, 3.5, 2.5, GOLDR[2])
    shot("stressball", sc, "cyan", turn=False, long_=False, face="mirror")
    # The keyboard (the sysadmin's): a beige slab, three rows of dark keys, a space bar.
    sc = Scene().rect(-12, -5, 12, 5, ramp=BOXR)
    # (phase 1c: two rows of keys, each in three long blocks, and a space bar; three rows of
    # keys of 2 x 1 turned to noise on the slanted directions)
    for y, cuts in ((-3, (-10, -5, -4, 2, 3, 10)), (0, (-10, -2, -1, 5, 6, 10))):
        for x0, x1 in zip(cuts[::2], cuts[1::2]):
            sc.rect(x0, y, x1, y + 2, DARKR[1])
    sc.rect(-4, 3, 4, 4, DARKR[0])
    shot("keyboard", sc, "cyan")
    # The office phone: a dark slab, a pale screen, a key.
    sc = Scene().rect(-9, -5, 9, 5, ramp=DARKR)
    sc.rect(-7, -3, 4, 3, BLUER[0]).rect(-7, 1, 4, 3, BLUER[1]).rect(-7, -3, -5, -1, WHITE).rect(6, -1, 8, 1, STEELR[0])
    shot("phone", sc, "cyan")
    # The boomerang mug: seen from the side, a red band, an ear; it spins.
    sc = Scene(upright=False).rect(-5, -4, 4, 4, ramp=PAPERR).rect(4, -2, 7, 2, ramp=PAPERR)
    sc.rect(-5, -1, 4, 1, REDR[1]).rect(5, -1, 6, 1, DEEP)
    shot("mug", sc, "cyan", long_=False)
    # The roll of receipts: a long strip with printed lines (a wave).
    sc = Scene().rect(-14, -3, 14, 3, ramp=PAPERR)
    for x in (-11, -6, -1, 4, 9):
        sc.line(x + 0.5, -0.5, x + 2.5, -0.5, LINE).line(x + 0.5, 1.5, x + 1.5, 1.5, STEELR[0])
    shot("receipt", sc, "cyan")
    # Rubber bands: a loop of tan rubber.
    sc = Scene(upright=False).disc(0, 0, 7, 3.6, ramp=AMBERR).disc(0, 0, 4.4, 1.2, cut=True)
    shot("rubberband", sc, "cyan", long_=False)
    # The calendar invite: a page with a blue head, rings, days, one of them marked.
    sc = Scene().rect(-8, -6, 8, 6, ramp=PAPERR).rect(-8, -6, 8, -3, BLUER[1])
    sc.rect(-5, -7, -3, -5, DEEP).rect(3, -7, 5, -5, DEEP)
    for x in (-6, -2, 2):
        sc.rect(x, -1, x + 2, 1, STEELR[0]).rect(x, 3, x + 2, 5, STEELR[0])
    sc.rect(2, 3, 4, 5, GOLDR[1])
    shot("invite", sc, "cyan")
    # Coffee pods: a small cup, foil on top; it spins.
    sc = Scene(upright=False).poly([(-5, -4), (5, -4), (3.5, 5), (-3.5, 5)], ramp=BROWNR).rect(-6, -5, 6, -3, ramp=STEELR)
    shot("coffee-pod", sc, "cyan", long_=False)
    # The lunch box: a blue box, a lighter lid, a clasp; it spins.
    sc = Scene(upright=False).rect(-9, -5, 9, 5, ramp=BLUER).rect(-9, -5, 9, -2, BLUER[0]).rect(-1, -3, 1, 0, GOLDR[1])
    shot("lunchbox", sc, "cyan", long_=False)
    # The Monday mail: an envelope, its flap, a stamp.
    sc = Scene().rect(-9, -5, 9, 5, ramp=PAPERR)
    sc.line(-8.5, -4.5, -0.5, 0.5, STEELR[0]).line(8.5, -4.5, 0.5, 0.5, STEELR[0]).rect(5, 1, 8, 4, BLUER[1])
    shot("monday-mail", sc, "cyan")
    # The pencil: a rubber, a band of metal, yellow wood, a point.
    sc = Scene(upright=False).rect(-14, -2, 8, 2, ramp=GOLDR).poly([(8, -2), (14, 0), (8, 2)], ramp=BOXR)
    sc.rect(-14, -2, -11, 2, C("#FF8A7A")).rect(-11, -2, -9, 2, STEELR[0]).poly([(11.5, -1), (14, 0), (11.5, 1)], DEEP, thr=0.3)
    shot("pencil", sc, "cyan")
    # The staple: a bent wire, open to the back.
    sc = Scene(upright=False).rect(-6, -3, 6, 3, ramp=STEELR).rect(-6, -1, 4, 3.5, cut=True)
    shot("staple", sc, "cyan")
    # The paper plane: a white dart, its fold.
    sc = Scene().poly([(11, 0), (-9, -6), (-5, 0), (-9, 6)], ramp=PAPERR).poly([(11, 0), (-5, 0), (-9, 6)], C("#DCE6EC"))
    sc.line(-4.5, 0.5, 8.5, 0.5, STEELR[0])
    shot("paper-plane", sc, "cyan")
    # The tape roll: a ring of tape round its core; it spins.
    sc = Scene(upright=False).disc(0, 0, 6, ramp=CREAMR).disc(0, 0, 3.2, colour=BOXR[2]).disc(0, 0, 2.0, cut=True).rect(4, -1, 6, 1, BOXR[1])
    shot("tape-roll", sc, "cyan", long_=False)
    # Sticky notes: a yellow square, a curled corner, two lines.
    sc = Scene().rect(-6, -6, 6, 6, ramp=GOLDR).poly([(2, 6), (6, 6), (6, 2)], GOLDR[2], thr=0.3)
    sc.line(-3.5, -2.5, 3.5, -2.5, GOLDR[2]).line(-3.5, 0.5, 1.5, 0.5, GOLDR[2])
    shot("sticky-note", sc, "cyan", long_=False)
    # The printer queue's page: a sheet with lines and a dog-ear.
    sc = Scene().rect(-8, -6, 8, 6, ramp=PAPERR).poly([(4, -6), (8, -6), (8, -2)], C("#DCE6EC"), thr=0.3)
    for y in (-2.5, 0.5, 3.5):
        sc.line(-5.5, y, 4.5 if y > -2 else 1.5, y, LINE)
    shot("page", sc, "cyan")
    # The gossip: a speech bubble with a curl in it (a wave).
    sc = Scene().disc(0, -1, 8.6, 5.4, ramp=PAPERR).poly([(-6, 2), (-2, 4), (-7, 7)], ramp=PAPERR)
    sc.line(-2.5, -2.5, 2.5, -2.5, LINE).line(2.5, -2.5, 2.5, 0.5, LINE).line(2.5, 0.5, -0.5, 0.5, LINE).dot(-0.5, -0.5, LINE)
    shot("gossip", sc, "cyan")
    # The mouse: a grey mouse, its buttons, its cable behind it.
    sc = Scene().disc(1, 0, 9.4, 6.4, ramp=STEELR)
    sc.line(4.5, -5.5, 4.5, 5.5, DARKR[1]).line(4.5, -0.5, 9.5, -0.5, DARKR[1]).rect(6, -1, 8, 1, C("#2DE2C4"))
    sc.rect(-12, -1, -8, 1, ramp=DARKR)
    shot("mouse", sc, "cyan")
    # The filthy eraser: a felt block with a blue back; it spins.
    sc = Scene(upright=False).rect(-9, -5, 9, 5, ramp=BLUER).rect(-9, 1, 9, 5, DARKR[0]).rect(-9, 3, 9, 5, DARKR[1])
    shot("eraser", sc, "cyan", long_=False)
    # The birthday cake: sponge, icing, a candle (lobbed, never turned).
    sc = Scene().rect(-7, -2, 7, 6, ramp=CREAMR).rect(-7, -2, 7, 0, C("#FF8A7A")).rect(-7, 2, 7, 3, BROWNR[0])
    sc.rect(-1, -6, 1, -2, ramp=PAPERR).rect(-1, -8, 1, -6, ramp=AMBERR)
    shot("cake", sc, "cyan", turn=False, long_=False)
    # Shredder confetti: loose snippets in four colours.
    sc = Scene(upright=False)
    for x, y, col in ((-7, -3, GOLDR), (-2, 1, BLUER), (3, -4, PAPERR), (5, 2, AMBERR), (-5, 3, PAPERR), (0, -3, REDR), (7, -1, GOLDR)):
        sc.rect(x - 1, y - 1, x + 1, y + 1, ramp=col)
    shot("confetti", sc, "cyan", long_=False)
    if swap:
        return
    # The beams. The game lays one along its length in sixteen directions; in style A
    # game/stylea/shots.gd draws those sixteen itself from the bands written to shots.json
    # (`beams`): a pale core, the light cyan, the cyan rim and one row of glow, a rounded head
    # and a tail that tapers and breaks into dashes like the other shots' streaks. The picture
    # here is the same beam pointing right (the path the game knows, and what a menu shows).
    # (the plain beam has a mark too since gate 1 of phase 1c: a short bolt of it shows the mark
    # as a line down its core, shots.gd BOLT; a long beam of it stays unmarked: `every` 0)
    for name, core, mark, every in (("beam", WHITE, C("#0C5F6B"), 0), ("label-strip", PAPERR[1], DEEP, 7)):
        bands = [core, CYAN[1], CYAN[2], CYAN[3]]
        TABLE["beams"][f"projectiles/{name}.png"] = {
            "bands": ["#%02X%02X%02X" % b for b in bands], "edge": "#%02X%02X%02X" % CYAN[0],
            "tail": 30, "head": 5, **({"mark": "#%02X%02X%02X" % mark, "every": every} if mark else {})}
        save(_beam_picture(64, bands, CYAN[0], 30, 5, mark, every), f"projectiles/{name}.png")
    # The cable trail of the game's own table (no item asks for it now): a curl of cable.
    art = draw.Art(24, 12)
    for x in range(2, 22):
        y = 6 + int(round(2.0 * np.sin((x - 2) / 19.0 * 2 * np.pi)))
        art.px(x, y, CYAN[1])
        art.px(x, y + 1, CYAN[2])
    art.rim(CYAN[4])
    art.save("projectiles/trail-cable.png")
    # The scorch under a computer that burst: a flat dark mark on the floor (no rim: it is the
    # floor's), crumbs round it.
    w, h = 44, 24
    y, x = np.mgrid[0:h, 0:w]
    a = np.zeros((h, w, 4), np.uint8)
    e = ((x + 0.5 - 22) / 19.0) ** 2 + ((y + 0.5 - 12) / 8.5) ** 2
    wob = np.sin(x * 1.3) * 0.08 + np.cos(y * 1.7 + x * 0.6) * 0.08
    a[e + wob <= 1.0] = (*C("#1E2230"), 255)
    a[e + wob <= 0.45] = (*C("#14121C"), 255)
    for cx, cy in ((3, 9), (40, 15), (9, 20), (33, 3), (37, 21), (6, 4)):
        a[cy:cy + 1, cx:cx + 2] = (*C("#1E2230"), 255)
    save(a, "fx/scorch.png")


def _beam_picture(length: int, bands: list, edge: tuple, tail: int, head: int, mark, every: int) -> np.ndarray:
    """A beam pointing right, `length` x 8: the same rule as StyleShots.beam_strip (shots.gd)."""
    a = np.zeros((8, length, 4), np.uint8)
    for x in range(length):
        for y in range(8):
            t = length - 0.5 - x          # from the head
            d = abs(y + 0.5 - 4.0)
            col = beam_colour(t, d, float(length), bands, edge, tail, head, mark, every)
            if col is not None:
                a[y, x] = (*col, 255)
    return a


BOLT = 48.0


def beam_colour(t: float, d: float, length: float, bands: list, edge: tuple, tail: int, head: int, mark, every: int, low: bool = False):
    """The colour of a beam at `t` pixels behind its head and `d` pixels off its middle line
    (None: nothing). Half width 4: core 1, light 2, rim 3, glow 4; the head is rounded; over
    the last `tail` pixels it narrows to its core and breaks into dashes."""
    half = 4.0
    back = length - t                      # from the tail's end
    if t < head:
        # (the head: the same bands, drawn closer together)
        half = 4.0 * math.sqrt(max(0.0, 1.0 - ((head - t) / head) ** 2)) + 0.4
        if d >= half:
            return None
        band = min(3, int(d / half * 4.0))
        return (255, 255, 255) if band == 0 else bands[band]
    if back < tail:
        # (the tail: narrower and a tone darker in three steps, then dashes with growing gaps)
        f = back / tail
        half = 1.0 + 3.0 * f
        k = int(back)
        if f < 0.6 and (k % 7) >= (2 + int(f * 7.0)):
            return None
        if d >= half:
            return None
        if length < BOLT and low and d < 1.0 and f >= 0.3 and mark is not None:
            return mark
        band = min(3, int(d / half * 4.0) + (2 if f < 0.3 else 1 if f < 0.65 else 0))
        return bands[band]
    if d >= half:
        return None
    band = min(3, int(d))
    if length < BOLT:
        # (a short bolt: the mark as a one-pixel line down one side of its core)
        if band == 0 and low and mark is not None and t >= head + 1:
            return mark
    elif band == 0 and mark is not None and every > 0 and t >= head + 4 and back >= tail + 3 and int(t) % every == 0:
        return mark
    if band == 0 and t < head + 3:
        return (255, 255, 255)
    return bands[band]


# ------------------------------------------------------------------ bursts, smoke, dust

# Ramps for what bursts: [light, base, shade, rim]. Smoke and dust have no rim at all; what
# glows has a rim of its own dark hue, never ink (style-a.md §3).
FLASH = [WHITE, C("#E8F5C8"), C("#A8F0FF"), C("#2DE2C4")]
GLITCH = [C("#A8F0FF"), C("#2DE2C4"), C("#12A5B0"), C("#0C5F6B")]
VOID = [C("#D9B0FF"), C("#B14DFF"), C("#6B3FD8"), C("#3F2578")]
SMOKE = [C("#99AFBA"), C("#6A7182"), C("#56607A"), None]
SOOT = [C("#6A7182"), C("#56607A"), C("#3A3F4E"), None]
PLASTER = [WHITE, C("#DCE6EC"), C("#99AFBA"), None]
SHOTHIT = [WHITE, C("#A8F0FF"), C("#2DE2C4"), C("#12A5B0")]


class Cloud:
    """A picture of puffs as frame A's hand would draw them: a mass is ONE irregular outline
    (round lobes run together, bites taken out of it) in three flat tones with one light for
    the whole mass: a band of light along its upper left, a band of shade along its lower
    right. No ball has a highlight of its own. Sparks are square pixels."""

    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)
        self.rims = []
        y, x = np.mgrid[0:h, 0:w]
        self.x, self.y = x + 0.5, y + 0.5

    def _disc(self, cx, cy, r):
        return (self.x - cx) ** 2 + (self.y - cy) ** 2 <= r * r

    @staticmethod
    def _shift(m: np.ndarray, d: int) -> np.ndarray:
        """m moved d pixels down and right (d < 0: up and left)."""
        out = np.zeros_like(m)
        if d > 0:
            out[d:, d:] = m[:-d, :-d]
        else:
            out[:d, :d] = m[-d:, -d:]
        return out

    def mass(self, lobes: list, ramp: list, bites: list = (), band: int = 2) -> None:
        m = np.zeros((self.h, self.w), bool)
        for cx, cy, r in lobes:
            m |= self._disc(cx, cy, r)
        for cx, cy, r in bites:
            m &= ~self._disc(cx, cy, r)
        # (no loose pixel hangs off the outline)
        m = ndi.binary_opening(m, structure=np.ones((2, 2), bool))
        if not m.any():
            return
        light = m & ~self._shift(m, band)
        shade = m & ~self._shift(m, -band)
        self.a[m] = (*ramp[1], 255)
        self.a[shade & ~light] = (*ramp[2], 255)
        self.a[light & ~shade] = (*ramp[0], 255)
        if ramp[3] is not None:
            self.rims.append((m, ramp[3]))

    def sq(self, x: float, y: float, size: int, colour: tuple) -> None:
        xi, yi = int(math.floor(x)), int(math.floor(y))
        self.a[max(yi, 0):max(yi + size, 0), max(xi, 0):max(xi + size, 0)] = (*colour, 255)

    def done(self) -> np.ndarray:
        solid = self.a[..., 3] > 0
        out = self.a.copy()
        for m, rim in self.rims:
            edge = ndi.binary_dilation(m, structure=CROSS) & ~solid
            edge[[0, -1], :] = False
            edge[:, [0, -1]] = False
            out[edge] = (*rim, 255)
        return out


def _spots(seed: int, n: int) -> list:
    """n spots round a middle: (angle, distance 0-1, size 0-1), spread evenly with a wobble."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        out.append((i * math.tau / n + rng.uniform(-0.35, 0.35), rng.uniform(0.6, 1.0), rng.uniform(0.65, 1.0)))
    return out


def _lobes(c: float, spots: list, dist: float, r: float, dy: float = 0.0, core: float = 0.0) -> list:
    out = [(c + math.cos(a) * dist * d, c + math.sin(a) * dist * d + dy, r * z) for a, d, z in spots]
    if core > 0.0:
        out.append((c, c + dy, core))
    return out


def _chunk(cl: Cloud, x: float, y: float, r: float, ramp: list, seed: int) -> None:
    """A ragged piece: two or three lobes run together, a bite out of its lower right."""
    rng = np.random.default_rng(seed)
    lobes = [(x, y, r)]
    for _ in range(2):
        a = rng.uniform(0, math.tau)
        lobes.append((x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.6, r * rng.uniform(0.55, 0.8)))
    a = rng.uniform(0.2, 1.2)
    cl.mass(lobes, ramp, bites=[(x + math.cos(a) * r * 1.3, y + math.sin(a) * r * 1.3, r * 0.7)], band=1 if r < 4 else 2)


BOXR3 = [C("#E0CBA3"), C("#C8B48E"), C("#937A5D"), None]


def _shard(p: Cloud, x: float, y: float, kind: int, ramp: list) -> None:
    """A piece of the case thrown out: a few pixels with a light upper left and a dark lower
    right (kind 0: 3 x 2, 1: 2 x 3, 2: 2 x 2, 3: a pixel pair)."""
    w, h = ((3, 2), (2, 3), (2, 2), (2, 1))[kind % 4]
    xi, yi = int(math.floor(x)), int(math.floor(y))
    p.a[yi:yi + h, xi:xi + w] = (*ramp[1], 255)
    p.a[yi, xi] = (*ramp[0], 255)
    if w * h > 2:
        p.a[yi + h - 1, xi + w - 1] = (*ramp[2], 255)


def _arc(p: Cloud, x: float, y: float, angle: float, n: int, seed: int, colours: tuple) -> None:
    """A crackle of light: a one-pixel line that runs `n` pixels from (x, y) and jumps a pixel
    to the side every two or three; its first two thirds `colours[0]`, its end `colours[1]`."""
    rng = np.random.default_rng(seed)
    ca, sa = math.cos(angle), math.sin(angle)
    side = 0.0
    for i in range(n):
        if i and i % (2 + i % 2) == 0:
            side += rng.choice((-1.0, 1.0))
            side = max(-2.0, min(2.0, side))
        px = x + ca * i - sa * side
        py = y + sa * i + ca * side
        xi, yi = int(math.floor(px)), int(math.floor(py))
        if 0 <= xi < p.w and 0 <= yi < p.h:
            p.a[yi, xi] = (*(colours[0] if i < n * 0.66 else colours[1]), 255)


def booms() -> None:
    """A computer bursts, six pictures of 64 x 64. ONE mass that grows out of the wreck (its
    foot stays where the screen was, 7 pixels under the picture's middle, and it grows up and
    out from there): a white knot with crackles of light; it swells in the screen's cyan; smoke
    in the wreck's grey closes round the light while pieces of the beige case and the grey
    frame fly out; the light dies inside the smoke; the smoke lifts off in ragged pieces. No
    violet and no second burst beside it (phase 1c: "two stickers")."""
    n, c = 64, 32.0
    fx_, fy = c, c + 7.0              # the foot: the wreck's screen
    up = _spots(11, 8)                # lobes of the mass (the same wobble in every picture)
    inner = _spots(12, 5)
    debris = [(a, d, i) for i, (a, d, z) in enumerate(_spots(15, 9))]

    def lobes(dist, r, lift, spots=up, core=0.0, wide=1.0):
        out = [(fx_ + math.cos(a) * dist * d * wide, fy - lift + math.sin(a) * dist * d * 0.8, r * z) for a, d, z in spots]
        if core > 0.0:
            out.append((fx_, fy - lift, core))
        return out

    def throw(p, t, far):
        # (pieces fly out and fall: out along their angle, down by t squared)
        for a, d, i in debris[:far]:
            r = (11 + 19 * d) * t
            x = fx_ + math.cos(a) * r
            y = fy - 4 + math.sin(a) * r * 0.75 - 10 * t + 9 * t * t
            _shard(p, min(max(x, 1), n - 4), min(max(y, 1), n - 4), i, BOXR3 if i % 3 else SMOKE)

    # 0: a white knot on the screen, three crackles out of it.
    p = Cloud(n, n)
    for k, (ang, ln) in enumerate(((-2.2, 15), (-0.7, 13), (0.5, 10), (2.9, 9))):
        _arc(p, fx_, fy - 2, ang, ln, 40 + k, (WHITE, GLITCH[0]))
    p.mass(lobes(4.4, 3.2, 3, inner, core=6.0), FLASH)
    save(p.done(), "fx/boom-0.png")
    # 1: it swells in the screen's cyan, a pale heart low in it; the first pieces leave.
    p = Cloud(n, n)
    for k, (ang, ln) in enumerate(((-2.5, 22), (-1.2, 20), (-0.3, 18), (0.8, 14))):
        _arc(p, fx_, fy - 4, ang, ln, 44 + k, (GLITCH[0], GLITCH[1]))
    p.mass(lobes(9.5, 5.6, 7, core=10.5), GLITCH)
    p.mass(lobes(4.2, 3.4, 5, inner, core=6.2), FLASH[:3] + [None])
    throw(p, 0.35, 5)
    save(p.done(), "fx/boom-1.png")
    # 2: at its largest: smoke has closed round the light, which shows low and to the left;
    # the pieces of the case at their furthest.
    p = Cloud(n, n)
    p.mass(lobes(16.5, 7.6, 13, core=15.0, wide=1.12), SMOKE, bites=[(fx_ + 19, fy + 5, 6.0)])
    p.mass(lobes(8.6, 5.0, 8, _spots(14, 6), core=9.5), GLITCH[:3] + [None], bites=[(fx_ + 10, fy - 18, 5.5)])
    p.mass(lobes(3.4, 3.0, 6, inner, core=4.8), FLASH[:3] + [None])
    # (smoke already rolling over the light's upper right)
    _chunk(p, fx_ + 9, fy - 19, 5.4, SMOKE, 71)
    _chunk(p, fx_ - 11, fy - 24, 4.2, SOOT, 72)
    throw(p, 0.7, 9)
    for k, (ang, ln) in enumerate(((-2.8, 6), (-0.2, 5))):
        _arc(p, fx_ + math.cos(ang) * 22, fy - 10 + math.sin(ang) * 14, ang, ln, 48 + k, (GLITCH[0], GLITCH[1]))
    save(p.done(), "fx/boom-2.png")
    # 3: the light dies in it: the smoke taller and torn, darker underneath, three embers.
    p = Cloud(n, n)
    p.mass(lobes(17.5, 7.6, 17, core=14.0, wide=1.08), SMOKE, bites=[(fx_ + 12, fy + 3, 6.5), (fx_ - 21, fy - 8, 4.6), (fx_ + 15, fy - 31, 4.2)])
    p.mass(lobes(8.0, 4.5, 11, _spots(14, 6), core=6.5), SOOT, bites=[(fx_ + 9, fy - 3, 4.5)])
    for k, (dx, dy, r) in enumerate(((-5, -11, 2.8), (5, -16, 2.2), (-1, -22, 1.7))):
        _chunk(p, fx_ + dx, fy + dy, r, GLITCH[:3] + [None], 50 + k)
    throw(p, 1.0, 9)
    save(p.done(), "fx/boom-3.png")
    # 4, 5: the smoke lifts off in ragged pieces and thins to crumbs; the pieces lie where they fell.
    for k, (dist, size, keep, lift) in enumerate(((19.0, 5.4, 6, 22), (21.0, 3.4, 4, 28))):
        p = Cloud(n, n)
        for i, (a, d, z) in enumerate(up[:keep]):
            y = fy - lift + math.sin(a) * dist * d * 0.7
            _chunk(p, fx_ + math.cos(a) * dist * d, min(max(y, 6), n - 8), size * z, SMOKE if (i + k) % 3 else SOOT, 60 + 10 * k + i)
        for i, (a, d, z) in enumerate(_spots(17 + k, 5)):
            p.sq(fx_ + math.cos(a) * (9 + 4 * k) * d, fy - lift + 6 + math.sin(a) * (8 + 4 * k) * d, 2 - k, SMOKE[0] if i % 2 else SOOT[0])
        if k == 0:
            throw(p, 1.25, 6)
        save(p.done(), f"fx/boom-{4 + k}.png")
    # A spark that flies off: a square of light with a cyan corner.
    a = np.zeros((4, 4, 4), np.uint8)
    a[0:3, 0:3] = (*GLITCH[1], 255)
    a[0:2, 0:2] = (*WHITE, 255)
    save(a, "fx/spark.png")
    # The light the burst throws on the floor round the wreck (game/stylea/fx.gd floor_light,
    # under the figures): three pictures of 96 x 48, a flat step of the floor's own teal towards the screen's cyan, with a stepped edge,
    # that shrinks and is gone within the burst's first third. No pattern, no alpha.
    frames = []
    yy, xx = np.mgrid[0:48, 0:96]
    for rx, ry, tones in ((40.0, 16.0, (C("#315E70"), C("#3B6379"))), (32.0, 12.0, (C("#315E70"), None)), (20.0, 7.0, (C("#315E70"), None))):
        a = np.zeros((48, 96, 4), np.uint8)
        # (a stepped edge: the ellipse on a grid of 2 x 2)
        ex = ((np.floor(xx / 2) * 2 + 1 - 48) / rx) ** 2 + ((np.floor(yy / 2) * 2 + 1 - 24) / ry) ** 2
        a[ex <= 1.0] = (*tones[0], 255)
        if tones[1] is not None:
            a[ex <= 0.3] = (*tones[1], 255)
        frames.append(a)
    save(strip(frames), "fx/boom-floor.png")


def dust() -> None:
    """Plaster dust, three pictures of 32 x 32: a clod, it swells and tears open, crumbs."""
    c = 16.0
    p = Cloud(32, 32)
    p.mass(_lobes(c, _spots(21, 5), 3.6, 3.4, core=4.6), PLASTER)
    save(p.done(), "props/dust-0.png")
    p = Cloud(32, 32)
    p.mass(_lobes(c, _spots(22, 7), 8.0, 4.4, core=6.0), PLASTER, bites=[(c + 1.5, c + 1.5, 3.6), (c + 9, c - 6, 2.6)])
    save(p.done(), "props/dust-1.png")
    p = Cloud(32, 32)
    for i, (a, d, z) in enumerate(_spots(22, 5)):
        _chunk(p, c + math.cos(a) * 11.5 * d, c + math.sin(a) * 11.5 * d - 1, 2.6 * z, PLASTER, 80 + i)
    for i, (a, d, z) in enumerate(_spots(24, 6)):
        p.sq(c + math.cos(a) * 7 * d, c + math.sin(a) * 7 * d - 1, 1 + i % 2, PLASTER[1])
    save(p.done(), "props/dust-2.png")


def _hit(seed: int, ramp: list) -> list:
    """A shot lands, three pictures of 24 x 24: one bright knot with square sparks, then only
    the sparks further out, then four pixels: after the first picture almost nothing is
    covered (a hit must not hide the face it lands by)."""
    c = 12.0
    sp = [(seed * 0.9 + i * math.tau / 3, 1.0, 1.0) for i in range(3)]
    out = []
    p = Cloud(24, 24)
    p.mass(_lobes(c, _spots(seed, 4), 2.0, 1.6, core=2.4), ramp, band=1)
    out.append(p.done())
    # (after the knot three sparks of 2 x 2, each frame further out: by the third they are
    # 11 pixels from the hit, off any face)
    for dist, col in ((7.0, WHITE), (10.5, ramp[1])):
        p = Cloud(24, 24)
        for a, d, z in sp:
            p.sq(c + math.cos(a) * dist - 1, c + math.sin(a) * dist - 1, 2, col)
        out.append(p.done())
    return out


def small_fx() -> None:
    """Pictures style A's effects use (game/stylea/fx.gd): a shot landing (two variants of
    three frames), the flash at the hand when the player throws (two frames), what leaves a
    freed colleague (five frames)."""
    save(strip(_hit(31, SHOTHIT) + _hit(32, SHOTHIT)), "fx/hit.png")
    _muzzle(SHOTHIT, "fx/muzzle.png")
    # (the same two for the swapped sides, where the player's shots are pink)
    swap_hit = [WHITE, PINK[0], PINK[1], PINK[2]]
    save(strip(_hit(31, swap_hit) + _hit(32, swap_hit)), "fx/hit-swap.png")
    _muzzle(swap_hit, "fx/muzzle-swap.png")
    _puff()


def _muzzle(SHOTHIT: list, rel: str) -> None:
    # The throw: a four-pointed flash for one frame, then three pixels.
    a = np.zeros((16, 16, 4), np.uint8)
    for x0, y0, x1, y1, col in ((6, 3, 10, 13, SHOTHIT[2]), (3, 6, 13, 10, SHOTHIT[2]), (5, 5, 11, 11, SHOTHIT[1]), (7, 4, 9, 12, SHOTHIT[1]), (4, 7, 12, 9, SHOTHIT[1]), (6, 6, 10, 10, WHITE), (7, 5, 9, 11, WHITE), (5, 7, 11, 9, WHITE)):
        a[y0:y1, x0:x1] = (*col, 255)
    b = np.zeros((16, 16, 4), np.uint8)
    for x, y, col in ((5, 5, SHOTHIT[1]), (10, 9, SHOTHIT[1]), (9, 4, SHOTHIT[2])):
        b[y, x] = (*col, 255)
    save(strip([a, b]), rel)


def _puff() -> None:
    # What possessed a colleague leaves it (five pictures of 40 x 40, phase 1c: it was a round
    # pop that opened into eight even beads, "a geometric octagon"): a small knot of violet with
    # the screen's cyan in it; it tears open upwards into a wisp that leans to one side; the
    # wisp breaks into three uneven pieces that drift up and apart; they thin to a few pixels.
    c = 20.0
    frames = []
    p = Cloud(40, 40)
    p.mass([(c, c + 3, 4.6), (c - 3, c + 1, 3.0), (c + 3.5, c + 4, 2.6)], VOID)
    p.mass([(c - 0.5, c + 2.5, 2.6)], GLITCH[:3] + [None], band=1)
    p.sq(c - 1, c + 1, 2, WHITE)
    frames.append(p.done())
    p = Cloud(40, 40)
    p.mass([(c, c + 3, 5.4), (c - 4, c - 1, 4.0), (c + 3, c - 4, 3.6), (c + 5.5, c - 9, 2.4), (c + 5, c + 5, 2.6)], VOID,
           bites=[(c + 0.5, c - 9, 2.6), (c - 7, c + 6, 2.4)])
    p.mass([(c - 1, c + 2, 3.2), (c - 3, c - 1, 2.0), (c + 2.5, c - 3.5, 1.8)], GLITCH[:3] + [None], band=1)
    p.sq(c - 2, c + 1, 2, WHITE)
    p.sq(c + 9, c - 13, 1, VOID[0])
    p.sq(c - 8, c - 6, 1, GLITCH[0])
    frames.append(p.done())
    p = Cloud(40, 40)
    _chunk(p, c - 5, c - 2, 3.6, VOID, 91)
    _chunk(p, c + 4.5, c - 8, 2.8, VOID, 92)
    _chunk(p, c + 1, c + 5, 2.2, GLITCH, 93)
    p.sq(c - 6, c - 3, 2, GLITCH[0])
    p.sq(c + 9, c - 14, 2, VOID[0])
    p.sq(c - 10, c - 9, 1, VOID[1])
    p.sq(c + 7, c + 2, 1, GLITCH[1])
    frames.append(p.done())
    p = Cloud(40, 40)
    _chunk(p, c - 7, c - 7, 2.0, VOID[:3] + [None], 94)
    _chunk(p, c + 6, c - 13, 1.6, VOID[:3] + [None], 95)
    for x, y, sz, col in ((c + 2, c + 2, 2, GLITCH[1]), (c - 11, c - 13, 1, VOID[0]), (c + 11, c - 17, 1, VOID[1]), (c - 2, c - 12, 1, GLITCH[0])):
        p.sq(x, y, sz, col)
    frames.append(p.done())
    p = Cloud(40, 40)
    for x, y, sz, col in ((c - 8, c - 11, 2, VOID[1]), (c + 7, c - 17, 1, VOID[0]), (c - 12, c - 16, 1, VOID[2]), (c + 3, c - 3, 1, GLITCH[2])):
        p.sq(x, y, sz, col)
    frames.append(p.done())
    save(strip(frames), "fx/puff.png")


# ------------------------------------------------------------------ familiars

# After the third gate ("as large as his head or larger, no ground shadow, the fan has an extra
# pale ring"): a familiar is a small thing at the hero's side, at most two thirds of a head
# (13-14 pixels), drawn here as pixel maps in the figures' hand: one closed ink outline, three
# flat steps from the top left, a small oval shadow under it. Four frames each in a 16 x 20 cell;
# the body is the same pixels in every frame and only the moving part differs.
# (familiars.py and its generated sources were the larger strips of the round before.)

DUCK = """
.......KKKK.....
......KlyyyK....
.....KlyKyyKoo..
.....KyyyyyoooK.
.K...KyyyyyKKK..
KlK.KKyyyyK.....
KlyKlyyyyyyK....
KyyyyyyyddyK....
KyyyyyydyydK....
.KyyyyyyyydK....
..KddddddddK....
...KKKKKKKK.....
"""
FAN = """
....KKKKKK......
..KKssssssKK....
.KssDDDDDDsdK...
.KsDDDDDDDDdK...
KsDDDDDDDDDDdK..
KsDDDDhhDDDDdK..
KsDDDDhhDDDDdK..
KsDDDDDDDDDDdK..
.KsDDDDDDDDdK...
.KsdDDDDDDddK...
..KKddddddKK....
....KKsdKK......
...KKKsdKKK.....
..KssssssddK....
..KKKKKKKKKK....
"""
FAN_BLADES = (((3, 3), (4, 3), (3, 4), (8, 3), (9, 3), (9, 4), (3, 8), (3, 9), (4, 9), (9, 8), (8, 9), (9, 9)),
              ((6, 2), (7, 2), (6, 3), (7, 3), (2, 6), (3, 6), (2, 7), (3, 7), (10, 6), (11, 6), (10, 7), (11, 7), (6, 9), (7, 9), (6, 10), (7, 10)))
SNORT = """
.K..........K...
.K..........K...
..K........K....
..KKKKKKKKKK....
.KllllllllllK...
.KlggggggggdK...
.KlKKggggKKdK...
.KlgKKggKKgdK...
.KlggggggggdK...
.KlgrgKKgbgdK...
.KddddddddddK...
..KKKKKKKKKK....
.....KssK.......
...KKssssKK.....
...KKKKKKKK.....
"""
SNORKAST = """
.KKKKKKKKKKKK...
KllllllllllldK..
KlbbbbbbbbbbdK..
KlKKKKKKKKbbdK..
KlKsssssgKbbdK..
KlKKKKKKKKbbdK..
KlbbbbbbbbbbdK..
KlmmmmbbmmmmdK..
KmmmmmmmmmmmmK..
KmMbbbbbbbbMmK..
KddddddddddddK..
.KKKKKKKKKKKK...
..KbK....KbK....
..KKK....KKK....
"""
SHADOW = C("#0E1B23")


def _fam(text: str, legend: dict, w: int = 16, h: int = 20, up: int = 0, short_foot: str = "") -> np.ndarray:
    """One frame: the map standing on the cell's last row but one, `up` pixels higher, on its
    flat shadow."""
    rws = draw.rows(text)
    a = np.zeros((h, w, 4), np.uint8)
    width = max(len(r.rstrip(".")) for r in rws)
    x0 = (w - width) // 2
    # The figures' shadow at its size: a solid oval on the floor, three rows (phase 1c: the
    # rows above and below the middle one were every other pixel, "a comb"). It never moves
    # with the bob.
    a[h - 2, x0:x0 + width] = (*SHADOW, 255)
    a[h - 1, x0 + 2:x0 + width - 2] = (*SHADOW, 255)
    a[h - 3, x0 + 2:x0 + width - 2] = (*SHADOW, 255)
    y0 = h - 2 - len(rws) - up
    for y, row in enumerate(rws):
        for x, ch in enumerate(row):
            if ch in legend and 0 <= y0 + y < h and x0 + x < w:
                a[y0 + y, x0 + x] = (*legend[ch], 255)
    return a


def familiars() -> None:
    K = INK
    # The debug duck: bobs a pixel.
    leg = {"K": K, "y": C("#FFD84A"), "l": C("#FFF2A8"), "d": C("#D9A51E"), "o": C("#FF9F1C")}
    save(strip([_fam(DUCK, leg, up=u) for u in (0, 1, 0, 1)]), "characters/duck.png")
    # The desk fan: a light steel cage that reads on the dark floor, blue blades in two places by turns.
    leg = {"K": K, "s": C("#99AFBA"), "d": C("#6A7182"), "D": C("#2B3140"), "h": C("#DCE6EC")}
    frames = []
    for k in range(4):
        text = [list(r) for r in draw.rows(FAN)]
        f = _fam(FAN, leg)
        y0 = 20 - 2 - len(text)
        for i, (x, y) in enumerate(FAN_BLADES[k % 2]):
            f[y0 + y, x + 1] = (*(C("#A8D8FF") if (i + k // 2) % 3 == 0 else C("#4DA3FF")), 255)
        frames.append(f)
    save(strip(frames), "characters/fan.png")
    # Snort, the grumpy router: bobs, its lights by turns.
    frames = []
    for k in range(4):
        leg = {"K": K, "l": C("#DCE6EC"), "g": C("#99AFBA"), "d": C("#6A7182"), "s": C("#56607A"),
               "r": C("#E5484D") if k < 2 else C("#9E2A36"), "b": C("#2458A6") if k < 2 else C("#4DA3FF")}
        frames.append(_fam(SNORT, leg, up=1 if k in (1, 2) else 0))
    save(strip(frames), "characters/snort.png")
    # The moustached cabinet: waddles a pixel.
    leg = {"K": K, "l": C("#E0CBA3"), "b": C("#C8B48E"), "d": C("#937A5D"), "m": C("#7A4E2D"), "M": C("#5A3A22"), "s": C("#2B3140"), "g": C("#9BE564")}
    save(strip([_fam(SNORKAST, leg, up=u) for u in (0, 1, 0, 1)]), "characters/snorkast.png")


# ------------------------------------------------------------------ the check sheet

FLOOR = [C("#1E3A44"), C("#24444E")]


def check(folder: pathlib.Path, CHECK: dict = None, table: dict = None, tag: str = "") -> None:
    """Every shot in every direction with its trail behind it, on the floor's colours, 5x."""
    folder.mkdir(parents=True, exist_ok=True)
    if CHECK is None:
        check(folder, CHECK_SWAP, TABLE["swap"], "swap-")
        CHECK, table = globals()["CHECK"], TABLE["shots"]
    k = 5
    names = list(CHECK)
    cell = 64
    sheet = np.zeros((len(names) * cell, FRAMES * cell, 3), np.uint8)
    for yy in range(sheet.shape[0]):
        for xx in range(sheet.shape[1]):
            sheet[yy, xx] = FLOOR[((xx // 32) + (yy // 28)) % 2]
    img = Image.fromarray(sheet, "RGB").convert("RGBA")
    for r, name in enumerate(names):
        e = table[f"projectiles/{name}.png"]
        fr = CHECK[name]
        tr = _TRAILS.get(e.get("trail", ""))
        for c in range(FRAMES):
            cx, cy = c * cell + cell // 2, r * cell + cell // 2
            if tr is not None:
                ts = TABLE["trails"][e["trail"]]["frame"]
                row = (2 if e.get("long", True) else 0) + (c % 2)
                t = tr[row * ts:(row + 1) * ts, c * ts:(c + 1) * ts]
                img.alpha_composite(Image.fromarray(t, "RGBA"), (cx - ts // 2, cy - ts // 2))
            f = fr[c % len(fr)]
            s = f.shape[0]
            img.alpha_composite(Image.fromarray(f, "RGBA"), (cx - s // 2, cy - s // 2))
    img = img.resize((img.width * k, img.height * k), Image.NEAREST)
    # (in parts of at most 8 shots, so a part can be looked at)
    for part in range(0, len(names), 6):
        img.crop((0, part * cell * k, img.width, min(part + 6, len(names)) * cell * k)).save(folder / f"{tag}shots-{part // 6}.png")
    # The player's own: the page and three item skins in all sixteen directions.
    mine = [n for n in ("default", "stressball", "keyboard", "paper-plane", "pencil", "mug") if n in names]
    rows_ = [img.crop((0, names.index(n) * cell * k, img.width, (names.index(n) + 1) * cell * k)) for n in mine]
    out = Image.new("RGBA", (img.width, len(rows_) * cell * k))
    for i, r_ in enumerate(rows_):
        out.paste(r_, (0, i * cell * k))
    out.save(folder / f"{tag}player-directions.png")
    if tag:
        return
    # The bursts, the dust and the small effects, 6x on the floor.
    rels = [f"fx/boom-{i}.png" for i in range(6)] + [f"props/dust-{i}.png" for i in range(3)] + ["fx/hit.png", "fx/muzzle.png", "fx/puff.png", "fx/spark.png"]
    fam = [Image.open(OUT / f"characters/{n}.png").convert("RGBA") for n in ("duck", "fan", "snort", "snorkast")]
    floor_l = Image.open(OUT / "fx/boom-floor.png").convert("RGBA")
    beams = [Image.open(OUT / f"projectiles/{n}.png").convert("RGBA") for n in ("beam", "label-strip")]
    pics = [Image.open(OUT / r).convert("RGBA") for r in rels]
    w = sum(p.width for p in pics[:6]) + 7 * 4
    h = 64 + 4 + 40 + 4 + 32 + 12 + 24 + 52 + 24
    bg = np.zeros((h, w, 3), np.uint8)
    for yy in range(h):
        for xx in range(w):
            bg[yy, xx] = FLOOR[((xx // 32) + (yy // 28)) % 2]
    img = Image.fromarray(bg, "RGB").convert("RGBA")
    x = 4
    for p in pics[:6]:
        img.alpha_composite(p, (x, 4))
        x += p.width + 4
    x = 4
    for p in pics[6:9] + [pics[11]]:
        img.alpha_composite(p, (x, 72))
        x += p.width + 4
    x = 4
    for p in (pics[9], pics[10], pics[12]):
        img.alpha_composite(p, (x, 116))
        x += p.width + 4
    x = 4
    for p in fam:
        img.alpha_composite(p, (x, 152))
        x += p.width + 6
    img.alpha_composite(floor_l, (4, 176))
    img.alpha_composite(beams[0], (4, 230))
    img.alpha_composite(beams[1], (60, 230))
    img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(folder / "bursts.png")


# Phase 3: shots only style A draws (game/main.gd `_enemy_shot_specs`, `_enemy_shot_looks`): the game's own look keeps
# the theme's mapping (the Plumber throws the plain diamond there).
LOOK_ONLY = {
    "_doc_looks": "Shot pictures and who throws them, in style A only (theme.json enemyShots / enemyShotLooks stay the game's own).",
    "enemy_shots": {"fitting": {"sprite": "projectiles/e-fitting.png", "orient": "fixed"},
                    # (phase 4: the Greats' own)
                    "agenda": {"sprite": "projectiles/e-agenda.png", "orient": "fixed"},
                    "minutes": {"sprite": "projectiles/e-minutes.png", "orient": "fixed"},
                    "hourglass": {"sprite": "projectiles/e-hourglass.png", "orient": "fixed"},
                    "calpage": {"sprite": "projectiles/e-calpage.png", "orient": "velocity4"},
                    "alarm": {"sprite": "projectiles/e-alarm.png", "orient": "fixed"},
                    "lure": {"sprite": "projectiles/e-lure.png", "orient": "fixed"}},
    "looks": {"de_loodgieter": {"diamond": "fitting"},
              "great_meeting": {"circle": "agenda", "diamond": "minutes"},
              "great_deadline": {"diamond": "hourglass", "card": "calpage", "circle": "alarm"},
              "great_deepsea": {"circle": "lure"}},
}


def main(check_folder: pathlib.Path = None) -> None:
    enemy_shots()
    player_shots()
    item_shots()
    # The other set (who throws what, see SWAP): the enemy's in amber, the player's in pink.
    enemy_shots(SWAP["pink"], swap=True)
    player_shots(SWAP["cyan"], swap=True)
    item_shots(SWAP["cyan"], swap=True)
    booms()
    dust()
    small_fx()
    familiars()
    (OUT / "shots.json").write_text(json.dumps({"_doc": "Style A's shots (art/stylea/things/fx.py writes this file; game/stylea/shots.gd reads it): per shot picture its 16 directions and its trail.", "sides": SIDES, "_doc_sides": "Who throws what: \"game\" (the player cyan-white, the enemy pink: the game's rule) or \"frame-a\" (the player pink, the enemy amber: `swap` replaces `shots`). art/stylea/things/fx.py SIDES.", **TABLE, **LOOK_ONLY}, indent=1) + "\n")
    # (a trail sheet no shot asks for any more goes, with Godot's import note)
    for f in sorted((OUT / "projectiles" / "a16").glob("trail-*.png")):
        if f"projectiles/a16/{f.name}" not in TABLE["trails"]:
            f.unlink()
            pathlib.Path(str(f) + ".import").unlink(missing_ok=True)
    if check_folder is not None:
        check(check_folder)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[sys.argv.index("--check") + 1]) if "--check" in sys.argv else None)
