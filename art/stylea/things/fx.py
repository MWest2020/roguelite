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
HUES = {"pink": PINK, "cyan": CYAN}
# The enemy's pink after the fourth gate ("flat and hot"): a thinning ring of the dark pink
# round the glow, and a trail whose body is frame A's rose with the hot pink only at its tail.
HALO = {"pink": PINK[4]}
TRAIL_HUES = {"pink": [PINK[0], PINK[0], PINK[1], PINK[2], PINK[3]], "cyan": CYAN}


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


TABLE = {"shots": {}, "trails": {}}
CHECK = {}


def shot(name: str, scene: Scene, hue: str, turn: bool = True, trail: bool = True, rim=None, glow=None, long_: bool = True) -> None:
    """Writes a shot's pictures and its line in the table."""
    ramp = HUES[hue]
    fr = frames_of(scene, rim or ramp[2], glow or ramp[3], turn, halo=HALO.get(hue))
    s = fr[0].shape[0]
    save(strip(fr), f"projectiles/a16/{name}.png")
    save(cropped(fr[0]), f"projectiles/{name}.png")
    # (where the trail starts)
    # (it lies under the shot, so it may begin under the rim: no gap at any angle)
    # (a shot that never turns: inside its narrowest half, so no side shows a gap)
    back = scene.back() if turn else max(2, int(min(scene.size()) / 2) - 2)
    back += back % 2
    entry = {"atlas": f"projectiles/a16/{name}.png", "frame": s, "cols": len(fr)}
    if trail:
        # Frame A's proportions: the streak leaves the shot at two thirds of its height (with
        # its rim) and runs 1.35 of its length; a shot that spins or tumbles has a shorter one.
        length, height = scene.size()
        h = max(3, int(round((height + 2) * 0.66)))
        n = int(round((length + 2) * (1.35 if long_ else 0.9)))
        entry["trail"] = _trail(hue, back, h, min(n, 30))
        # (how far the long trail reaches behind the shot's middle: the game shows it only
        # once the shot has flown that far, so a trail never runs back through who threw it)
        entry["reach"] = back + min(n, 30)
    TABLE["shots"][f"projectiles/{name}.png"] = entry
    CHECK[name] = fr


# ------------------------------------------------------------------ trails

_TRAILS = {}


def _trail_scene(ramp: list, back: int, h: int, n: int, phase: int) -> Scene:
    """Frame A's streak behind a ticket: a wedge that leaves the shot `h` pixels high and
    tapers to a point over `n` pixels in three tones (a light core by the shot, the hot hue,
    the deep hue in its last third), then loose streak pixels beside it and beyond its point.
    The second phase has the core a little shorter and the loose pixels two further back:
    alternated, the streak seems to stream."""
    sc = Scene(upright=False)
    x = -float(back) + 1.0
    p = phase * 2
    half = h / 2.0
    sc.poly([(x, -half), (x - n * 0.45, -half * 0.55), (x - n, -0.5), (x - n, 0.5), (x - n * 0.45, half * 0.55), (x, half)], ramp[2])
    # the last third in the deep hue (stepped: a slanted cut)
    sc.poly([(x - n * 0.62 - p, -half), (x - n - 1, -half), (x - n - 1, half), (x - n * 0.74 - p, half)], ramp[3], thr=0.5)
    # the light core
    sc.poly([(x, -half * 0.5), (x - n * 0.42 + p, -0.5), (x - n * 0.42 + p, 0.5), (x, half * 0.5)], ramp[1])
    # loose streaks: one above, one below, two pixels beyond the point
    up = half + 1.5
    sc.line(x - n * 0.30 - p, -up, x - n * 0.30 - 3 - p, -up, ramp[2])
    sc.line(x - n * 0.62 - p, up - 1, x - n * 0.62 - 3 - p, up - 1, ramp[3])
    sc.line(x - n - 2.5 - p, 0.5, x - n - 3.5 - p, 0.5, ramp[4])
    sc.dot(x - n * 0.85 - p, -up + 1, ramp[4])
    return sc


def _wedge_only(sc: Scene, s: int, k: int) -> np.ndarray:
    """The trail scene in direction k: the deep tone only where the wedge is."""
    items = sc.items
    wedge = Scene(upright=False)
    wedge.items = items[:1]
    base, _ = wedge.render(s, k * math.tau / FRAMES)
    full, _ = sc.render(s, k * math.tau / FRAMES)
    deep = Scene(upright=False)
    deep.items = items[1:2]
    dm, _ = deep.render(s, k * math.tau / FRAMES)
    # (what the deep polygon paints outside the wedge is taken away again)
    out = full.copy()
    stray = (dm[..., 3] > 0) & (base[..., 3] == 0)
    rest = Scene(upright=False)
    rest.items = items[2:]
    rm, _ = rest.render(s, k * math.tau / FRAMES)
    out[stray & (rm[..., 3] == 0)] = 0
    return out


def _trail(hue: str, back: int, h: int, n: int) -> str:
    rel = f"projectiles/a16/trail-{hue}-{back}-{h}-{n}.png"
    if rel in _TRAILS:
        return rel
    s = (back + n + 6) * 2
    s += -s % 4
    rows = []
    for short, phase in ((True, 0), (True, 1), (False, 0), (False, 1)):
        sc = _trail_scene(TRAIL_HUES[hue], back, h if not short else max(3, h - 1), n if not short else int(round(n * 0.55)), phase)
        rows.append(strip([_wedge_only(sc, s, k) for k in range(FRAMES)]))
    a = np.concatenate(rows, axis=0)
    save(a, rel)
    _TRAILS[rel] = a
    TABLE["trails"][rel] = {"frame": s, "rows": 4}
    return rel


# ------------------------------------------------------------------ the enemy's shots (pink)

def _face(hue: list) -> tuple:
    return (WHITE, hue[0], hue[1])


def _card(w: float = 8.0, h: float = 4.0) -> Scene:
    """Frame A's ticket: an oblong of 16 x 8, pale, lit from the top left."""
    return Scene().rect(-w, -h, w, h, ramp=_face(PINK))


def enemy_shots() -> None:
    hot, deep, dark = PINK[2], PINK[3], PINK[4]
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
    # The Postman's parcel: a boxier card, tape across both ways.
    sc = _card(6.0, 5.0)
    sc.rect(-1, -5, 1, 5, hot).rect(-6, -1, 6, 1, hot)
    shot("e-parcel", sc, "pink")
    # A keycap: cut corners, a raised top.
    sc = Scene().poly([(-7, -2), (-5, -4), (5, -4), (7, -2), (7, 2), (5, 4), (-5, 4), (-7, 2)], ramp=_face(PINK))
    sc.rect(-3, -2, 3, 2, hot).rect(-2, -1, 2, 1, PINK[0])
    shot("e-keycap", sc, "pink")
    # The circle family (never turned): a white heart in a pale disc.
    sc = Scene().disc(0, 0, 5.6, ramp=_face(PINK)).disc(-0.5, -0.5, 2.6, colour=WHITE)
    shot("e-circle", sc, "pink", turn=False)
    # The Manager's chat bubble: a tail at the lower left, three dots.
    sc = Scene().disc(0, -1, 6.4, 4.8, ramp=_face(PINK)).poly([(-5, 1), (-2, 3), (-5.5, 6)], ramp=_face(PINK))
    for x in (-3, 0, 3):
        sc.rect(x - 1, -2, x + 1, 0, hot)
    shot("e-chat", sc, "pink", turn=False)
    # A cup of cold coffee seen from above: the rim, the coffee, an ear.
    sc = Scene().disc(-0.5, 0, 5.6, ramp=_face(PINK)).rect(4, -2, 7.4, 2, ramp=_face(PINK))
    sc.disc(-0.5, 0, 3.4, colour=dark).rect(-2.5, -2, -0.5, -1, PINK[1])
    shot("e-coffee", sc, "pink", turn=False)
    # The diamond family (never turned).
    def dia(r: float) -> list:
        return [(-r, 0), (0, -r), (r, 0), (0, r)]
    sc = Scene().poly(dia(7.5), ramp=_face(PINK)).poly(dia(3.0), colour=WHITE).poly(dia(4.6), colour=PINK[0], thr=2.0)
    shot("e-diamond", sc, "pink", turn=False)
    # A memo: a page in it with a folded corner and two lines.
    sc = Scene().poly(dia(7.5), ramp=_face(PINK))
    sc.rect(-3, -4, 3, 4, WHITE).poly([(1, -4), (3, -4), (3, -2)], PINK[1], thr=0.3)
    sc.line(-1.5, -0.5, 1.5, -0.5, hot).line(-1.5, 1.5, 0.5, 1.5, hot)
    shot("e-memo", sc, "pink", turn=False)
    # A form: three ruled lines and a box to tick.
    sc = Scene().poly(dia(7.5), ramp=_face(PINK))
    sc.rect(-1, -5, 1, -3, hot)
    for y in (-1.5, 0.5, 2.5):
        sc.line(-3.5 + abs(y) * 0.6, y, 3.5 - abs(y) * 0.6, y, hot)
    shot("e-form", sc, "pink", turn=False)
    # The arrow family: a dart with a white heart, its fins behind.
    sc = Scene(upright=False)
    sc.poly([(8, 0), (1, -4.5), (2, -1.5), (-4, -1.5), (-7, -4), (-5.5, 0), (-7, 4), (-4, 1.5), (2, 1.5), (1, 4.5)], ramp=_face(PINK))
    sc.rect(-2, -0.5, 4, 0.5, hot)
    shot("e-fish", sc, "pink")
    # The star family: a crescent, its back leading.
    sc = Scene(upright=False).disc(0, 0, 7.4, ramp=_face(PINK)).disc(-4.6, 0, 6.4, cut=True)
    shot("e-crescent", sc, "pink")


# ------------------------------------------------------------------ the player's shots (cyan-white)

def player_shots() -> None:
    face = (WHITE, WHITE, CYAN[1])
    # The page: white paper, a folded corner, two lines, a stub.
    sc = Scene().rect(-7, -4, 7, 4, ramp=face)
    sc.poly([(4, -4), (7, -4), (7, -1)], CYAN[1], thr=0.3)
    sc.line(-4.5, -1.5, 1.5, -1.5, CYAN[3]).line(-4.5, 0.5, 3.5, 0.5, CYAN[3]).line(-4.5, 2.5, 0.5, 2.5, CYAN[2])
    shot("default", sc, "cyan")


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


def item_shots() -> None:
    """The skins of the items a run can pick up or start with (themes/b_helpdesk/items/*.json
    `visual.projectileSprite`): each the thing itself in its own colours and three steps, with
    the player's cyan rim and glow, so whatever flies, cyan round it is the player's."""
    # The stress ball (the helpdesk tech starts with it): a yellow ball with a flat face; it spins.
    sc = Scene(upright=False).disc(0, 0, 5.6, ramp=GOLDR)
    sc.rect(-3, -2, -1, 0, DEEP).rect(1, -2, 3, 0, DEEP).line(-1.5, 2.5, 1.5, 2.5, GOLDR[2])
    shot("stressball", sc, "cyan", long_=False)
    # The keyboard (the sysadmin's): a beige slab, three rows of dark keys, a space bar.
    sc = Scene().rect(-12, -5, 12, 5, ramp=BOXR)
    for y in (-3, -1, 1):
        for x in range(-10, 10, 3):
            sc.rect(x, y, x + 2, y + 1, DARKR[1])
    sc.rect(-5, 3, 5, 4, DARKR[0])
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
    # The beams (stretched by the game along their length): a white core, cyan round it.
    for name, core in (("beam", WHITE), ("label-strip", PAPERR[1])):
        a = np.zeros((8, 32, 4), np.uint8)
        for y, col in enumerate((CYAN[3], CYAN[2], CYAN[1], core, core, CYAN[1], CYAN[2], CYAN[3])):
            a[y, :] = (*col, 255)
        a[[0, 7], 0:2] = 0
        a[[0, 7], 3:8:2] = 0
        a[3:5, 0:6] = (*WHITE, 255)
        if name == "label-strip":
            a[3:5, 10:32:6] = (*DEEP, 255)
            a[3, 13:32:6] = (*LINE, 255)
        save(a, f"projectiles/{name}.png")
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


def booms() -> None:
    """A computer bursts, six pictures of 64 x 64: a white flash, it swells in the screen's
    cyan with violet at its edge, breaks open into smoke, and the smoke lifts in ragged pieces."""
    n, c = 64, 32.0
    outer = _spots(11, 9)
    inner = _spots(12, 5)
    sparks = _spots(13, 10)
    box = C("#C8B48E")
    # 0: the flash.
    p = Cloud(n, n)
    p.mass(_lobes(c, inner, 5, 3.6, core=6.0), FLASH)
    for a, d, z in sparks[:6]:
        p.sq(c + math.cos(a) * (11 + 3 * d), c + math.sin(a) * (11 + 3 * d), 2, WHITE)
    save(p.done(), "fx/boom-0.png")
    # 1: it swells: the screen's cyan, hot in the middle.
    p = Cloud(n, n)
    p.mass(_lobes(c, outer, 10.5, 5.4, core=9.5), GLITCH)
    p.mass(_lobes(c - 1, inner, 4.5, 3.8, core=5.5), FLASH[:3] + [None])
    for i, (a, d, z) in enumerate(sparks):
        r = 18 + 4 * d
        p.sq(c + math.cos(a) * r, c + math.sin(a) * r, 2, WHITE)
        p.sq(c + math.cos(a) * (r - 3), c + math.sin(a) * (r - 3), 1, GLITCH[1])
    save(p.done(), "fx/boom-1.png")
    # 2: at its largest: violet at the edge, cyan, a pale heart; chips of the case thrown out.
    p = Cloud(n, n)
    p.mass(_lobes(c, outer, 16.5, 6.2, core=13.5), VOID)
    p.mass(_lobes(c - 1, _spots(14, 7), 9.5, 5.2, core=9.0), GLITCH[:3] + [None])
    p.mass(_lobes(c - 2, inner, 3.5, 3.2, core=4.6), FLASH[:3] + [None])
    for i, (a, d, z) in enumerate(sparks):
        r = 26 + 4 * d
        p.sq(c + math.cos(a + 0.2) * r, c + math.sin(a + 0.2) * r, 2, WHITE if i % 2 else VOID[0])
    for i, (a, d, z) in enumerate(_spots(15, 6)):
        p.sq(c + math.cos(a) * 27 * d, c + math.sin(a) * 27 * d, 2, box if i % 2 else SMOKE[0])
    save(p.done(), "fx/boom-2.png")
    # 3: it breaks open: a torn ring of smoke, the last light in it.
    p = Cloud(n, n)
    gaps = [(c + math.cos(a) * 19, c + math.sin(a) * 19, 4.2) for a in (0.9, 3.0, 5.1)]
    p.mass(_lobes(c, outer, 19.5, 6.4, dy=-1), SMOKE, bites=[(c + 1, c + 1, 10.5)] + gaps)
    for i, (a, d, z) in enumerate(_spots(16, 4)):
        _chunk(p, c + math.cos(a) * 9 * d, c + math.sin(a) * 9 * d - 1, 2.6, GLITCH[:3] + [None], 50 + i)
    for i, (a, d, z) in enumerate(sparks[::2]):
        p.sq(c + math.cos(a + 0.4) * (29 + d), c + math.sin(a + 0.4) * (29 + d), 1, GLITCH[0])
    for i, (a, d, z) in enumerate(_spots(15, 6)):
        p.sq(c + math.cos(a) * 30 * d, c + math.sin(a) * 30 * d + 1, 2, box if i % 2 else SMOKE[0])
    save(p.done(), "fx/boom-3.png")
    # 4, 5: ragged pieces of smoke lift and thin to crumbs.
    for k, (dist, size, keep, lift) in enumerate(((22, 5.0, 5, 3), (25, 3.0, 3, 6))):
        p = Cloud(n, n)
        for i, (a, d, z) in enumerate(outer[::2][:keep]):
            _chunk(p, c + math.cos(a) * dist * d, min(c + math.sin(a) * dist * d - lift, n - 8), size * z, SMOKE if (i + k) % 3 else SOOT, 60 + 10 * k + i)
        for i, (a, d, z) in enumerate(_spots(17 + k, 6)):
            p.sq(c + math.cos(a) * (13 + 5 * k) * d, c + math.sin(a) * (13 + 5 * k) * d - lift, 2 - k, SMOKE[0] if i % 2 else SOOT[0])
        save(p.done(), f"fx/boom-{4 + k}.png")
    # A spark that flies off: a square of light with a cyan corner.
    a = np.zeros((4, 4, 4), np.uint8)
    a[0:3, 0:3] = (*GLITCH[1], 255)
    a[0:2, 0:2] = (*WHITE, 255)
    save(a, "fx/spark.png")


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
    # The throw: a four-pointed flash for one frame, then three pixels.
    a = np.zeros((16, 16, 4), np.uint8)
    for x0, y0, x1, y1, col in ((6, 3, 10, 13, SHOTHIT[2]), (3, 6, 13, 10, SHOTHIT[2]), (5, 5, 11, 11, SHOTHIT[1]), (7, 4, 9, 12, SHOTHIT[1]), (4, 7, 12, 9, SHOTHIT[1]), (6, 6, 10, 10, WHITE), (7, 5, 9, 11, WHITE), (5, 7, 11, 9, WHITE)):
        a[y0:y1, x0:x1] = (*col, 255)
    b = np.zeros((16, 16, 4), np.uint8)
    for x, y, col in ((5, 5, SHOTHIT[1]), (10, 9, SHOTHIT[1]), (9, 4, SHOTHIT[2])):
        b[y, x] = (*col, 255)
    save(strip([a, b]), "fx/muzzle.png")
    # What possessed a colleague leaves it: a round pop, the same from every side: a white
    # heart, the screen's cyan, an even rim of violet; it opens into a ring of even pieces and
    # goes out as square pixels.
    c = 20.0
    even = [(i * math.tau / 8, 1.0, 1.0) for i in range(8)]
    frames = []
    for r in (5.0, 7.5):
        p = Cloud(40, 40)
        p.mass(_lobes(c, even, r * 0.75, r * 0.5, core=r), VOID)
        p.mass(_lobes(c, even, r * 0.4, r * 0.4, core=r * 0.68), GLITCH[:3] + [None], band=1)
        p.mass([(c - 0.5, c - 0.5, r * 0.36)], [WHITE, WHITE, FLASH[2], None], band=1)
        frames.append(p.done())
    p = Cloud(40, 40)
    for i, (a_, d, z) in enumerate(even):
        p.mass([(c + math.cos(a_) * 10.5, c + math.sin(a_) * 10.5, 2.4)], VOID if i % 2 else GLITCH, band=1)
    frames.append(p.done())
    p = Cloud(40, 40)
    for i, (a_, d, z) in enumerate(even):
        p.sq(c + math.cos(a_) * 13.5 - 1, c + math.sin(a_) * 13.5 - 1, 2, VOID[1] if i % 2 else GLITCH[1])
    frames.append(p.done())
    p = Cloud(40, 40)
    for i, (a_, d, z) in enumerate(even[::2]):
        p.sq(c + math.cos(a_) * 16, c + math.sin(a_) * 16, 1, GLITCH[0])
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
    # A small oval on the floor: a solid middle row, the rows above and below it every other
    # pixel and shorter (the room's ordered pattern; it never moves with the bob).
    a[h - 2, x0 + 1:x0 + width - 1] = (*SHADOW, 255)
    for x in range(x0 + 2, x0 + width - 2):
        if x % 2 == 0:
            a[h - 1, x] = (*SHADOW, 255)
        else:
            a[h - 3, x] = (*SHADOW, 255)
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


def check(folder: pathlib.Path) -> None:
    """Every shot in every direction with its trail behind it, on the floor's colours, 5x."""
    folder.mkdir(parents=True, exist_ok=True)
    k = 5
    names = list(CHECK)
    cell = 64
    sheet = np.zeros((len(names) * cell, FRAMES * cell, 3), np.uint8)
    for yy in range(sheet.shape[0]):
        for xx in range(sheet.shape[1]):
            sheet[yy, xx] = FLOOR[((xx // 32) + (yy // 28)) % 2]
    img = Image.fromarray(sheet, "RGB").convert("RGBA")
    for r, name in enumerate(names):
        e = TABLE["shots"][f"projectiles/{name}.png"]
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
        img.crop((0, part * cell * k, img.width, min(part + 6, len(names)) * cell * k)).save(folder / f"shots-{part // 6}.png")
    # The player's own: the page and three item skins in all sixteen directions.
    mine = [n for n in ("default", "stressball", "keyboard", "paper-plane", "pencil", "mug") if n in names]
    rows_ = [img.crop((0, names.index(n) * cell * k, img.width, (names.index(n) + 1) * cell * k)) for n in mine]
    out = Image.new("RGBA", (img.width, len(rows_) * cell * k))
    for i, r_ in enumerate(rows_):
        out.paste(r_, (0, i * cell * k))
    out.save(folder / "cyan-directions.png")
    # The bursts, the dust and the small effects, 6x on the floor.
    rels = [f"fx/boom-{i}.png" for i in range(6)] + [f"props/dust-{i}.png" for i in range(3)] + ["fx/hit.png", "fx/muzzle.png", "fx/puff.png", "fx/spark.png"]
    pics = [Image.open(OUT / r).convert("RGBA") for r in rels]
    w = sum(p.width for p in pics[:6]) + 7 * 4
    h = 64 + 4 + 40 + 4 + 32 + 12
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
    img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(folder / "bursts.png")


def main(check_folder: pathlib.Path = None) -> None:
    enemy_shots()
    player_shots()
    item_shots()
    booms()
    dust()
    small_fx()
    familiars()
    (OUT / "shots.json").write_text(json.dumps({"_doc": "Style A's shots (art/stylea/things/fx.py writes this file; game/stylea/shots.gd reads it): per shot picture its 16 directions and its trail.", **TABLE}, indent=1) + "\n")
    if check_folder is not None:
        check(check_folder)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[sys.argv.index("--check") + 1]) if "--check" in sys.argv else None)
