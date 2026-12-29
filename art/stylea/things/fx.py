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

    def render(self, s: int, angle: float) -> tuple:
        """The scene turned by `angle` in an s x s frame whose middle is a pixel corner:
        (RGBA array, the mask of everything solid)."""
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


def ring(a: np.ndarray, solid: np.ndarray, colour: tuple, round_: bool = False) -> np.ndarray:
    """One pixel of `colour` round everything solid; returns the new solid mask."""
    grown = ndi.binary_dilation(solid, structure=CROSS)
    edge = grown & ~solid
    a[edge] = (*colour, 255)
    return grown


def frames_of(scene: Scene, rim: tuple, glow: tuple, turn: bool = True, s: int = 0) -> list:
    """The scene in every direction, each with its rim and its glow."""
    if s == 0:
        s = int(math.ceil((scene.radius() + 2.5) * 2))
        s += -s % 4
    out = []
    for k in range(FRAMES if turn else 1):
        a, solid = scene.render(s, k * math.tau / FRAMES)
        if rim is not None:
            solid = ring(a, solid, rim)
        if glow is not None:
            ring(a, solid, glow)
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
    fr = frames_of(scene, rim or ramp[2], glow or ramp[3], turn)
    s = fr[0].shape[0]
    save(strip(fr), f"projectiles/a16/{name}.png")
    save(cropped(fr[0]), f"projectiles/{name}.png")
    # (where the trail starts)
    # (it lies under the shot, so it may begin under the rim: no gap at any angle)
    back = scene.back() if turn else int(math.ceil(scene.radius())) - 1
    back += back % 2
    entry = {"atlas": f"projectiles/a16/{name}.png", "frame": s, "cols": len(fr)}
    if trail:
        entry["trail"] = _trail(hue, back)
        entry["long"] = long_
    TABLE["shots"][f"projectiles/{name}.png"] = entry
    CHECK[name] = fr


# ------------------------------------------------------------------ trails

TRAIL_LEN = 22
_TRAILS = {}


def _trail_scene(ramp: list, back: int, long_: bool, phase: int) -> Scene:
    """Frame A's streak: a wedge that thins in steps and breaks up, loose dashes beside it.
    The second phase has its gaps and dashes two pixels further back: alternated, the streak
    seems to stream."""
    sc = Scene(upright=False)
    x = -float(back)
    p = phase * 2
    if long_:
        # the wedge: as high as the shot's heart where it leaves it, thinning in steps, with a
        # lighter core; then single pixels with gaps, darker as it goes
        sc.poly([(x + 1, -2.5), (x - 3 - p, -1.5), (x - 9 - p, -1.0), (x - 9 - p, 1.0), (x - 3 - p, 1.5), (x + 1, 2.5)], ramp[2])
        sc.poly([(x + 1, -1.5), (x - 4 - p, -0.5), (x - 4 - p, 0.5), (x + 1, 1.5)], ramp[1])
        sc.line(x - 14.5 - p, -0.5, x - 10.5 - p, -0.5, ramp[3])
        sc.line(x - 19.5, 0.5, x - 16.5 - p, 0.5, ramp[4])
        # loose dashes above and below
        sc.line(x - 7.5 - p, -3.5, x - 3.5 - p, -3.5, ramp[2])
        sc.line(x - 13.5 - p, 2.5, x - 8.5 - p, 2.5, ramp[3])
        sc.line(x - 13.5 - p, -2.5, x - 11.5 - p, -2.5, ramp[4])
        sc.dot(x - 17.5 + p, 2.5, ramp[4])
    else:
        sc.poly([(x + 1, -2.5), (x - 2 - p, -1.5), (x - 5 - p, -1.0), (x - 5 - p, 1.0), (x - 2 - p, 1.5), (x + 1, 2.5)], ramp[2])
        sc.poly([(x + 1, -1.5), (x - 2 - p, -0.5), (x - 2 - p, 0.5), (x + 1, 1.5)], ramp[1])
        sc.line(x - 9.5 - p, -0.5, x - 6.5 - p, -0.5, ramp[3])
        sc.line(x - 5.5 - p, -3.5, x - 2.5 - p, -3.5, ramp[3])
        sc.dot(x - 7.5 - p, 2.5, ramp[4])
    return sc


def _trail(hue: str, back: int) -> str:
    rel = f"projectiles/a16/trail-{hue}-{back}.png"
    if rel in _TRAILS:
        return rel
    s = (back + TRAIL_LEN + 2) * 2
    s += -s % 4
    rows = []
    for long_, phase in ((False, 0), (False, 1), (True, 0), (True, 1)):
        sc = _trail_scene(HUES[hue], back, long_, phase)
        rows.append(strip([sc.render(s, k * math.tau / FRAMES)[0] for k in range(FRAMES)]))
    a = np.concatenate(rows, axis=0)
    save(a, rel)
    _TRAILS[rel] = a
    TABLE["trails"][rel] = {"frame": s, "rows": 4}
    return rel


# ------------------------------------------------------------------ the enemy's shots (pink)

def _face(hue: list) -> tuple:
    return (WHITE, hue[0], hue[1])


def _card(notch: bool = False, w: float = 7.0, h: float = 4.0) -> Scene:
    """Frame A's ticket: an oblong of 14 x 8, pale, lit from the top left."""
    sc = Scene().rect(-w, -h, w, h, ramp=_face(PINK))
    if notch:
        sc.disc(-w, 0, 1.6, cut=True).disc(w, 0, 1.6, cut=True)
    return sc


def enemy_shots() -> None:
    hot, deep, dark = PINK[2], PINK[3], PINK[4]
    # The card family: the ticket of the frame. A stub line and the frame's box with its bar.
    sc = _card(True)
    sc.line(-3.5, -2.5, -3.5, 2.5, hot)
    sc.rect(-1, -2, 5, 2, hot).rect(0, -1, 4, 1, PINK[0]).rect(1.5, -2, 2.5, 2, hot)
    shot("e-ticket", sc, "pink")
    # The Customer's complaint: a scowl.
    sc = _card()
    sc.rect(-4, -1, -2, 1, dark).rect(2, -1, 4, 1, dark)
    sc.line(-4.5, -2.5, -2.5, -1.5, hot).line(4.5, -2.5, 2.5, -1.5, hot)
    sc.line(-2.5, 2.5, 2.5, 2.5, deep)
    shot("e-complaint", sc, "pink")
    # The Postman's parcel: tape across both ways, a knot.
    sc = _card()
    sc.rect(-4, -4, -2, 4, PINK[1]).line(-6.5, 0.5, 6.5, 0.5, PINK[1]).rect(-4, 0, -2, 1, hot)
    sc.rect(1, -2, 5, -1, hot).line(1.5, 2.5, 3.5, 2.5, deep)
    shot("e-parcel", sc, "pink")
    # A keycap: a raised top, a legend.
    sc = _card()
    sc.rect(-5, -3, 5, 1, WHITE).rect(-5, 1, 5, 2, PINK[1]).rect(-2, -2, 2, 0, hot)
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


# ------------------------------------------------------------------ puffs and sparks

# Ramps for what bursts: [light, base, shade, rim]. The rim is a dark step of the same hue,
# never ink (style-a.md §3).
FLASH = [WHITE, C("#E8F5C8"), C("#A8F0FF"), C("#2DE2C4")]
GLITCH = [C("#A8F0FF"), C("#2DE2C4"), C("#12A5B0"), C("#0C5F6B")]
VOID = [C("#D9B0FF"), C("#B14DFF"), C("#6B3FD8"), C("#3F2578")]
SMOKE = [C("#99AFBA"), C("#6A7182"), C("#56607A"), C("#2B3140")]
SOOT = [C("#6A7182"), C("#56607A"), C("#3A3F4E"), C("#1E2230")]
PLASTER = [WHITE, C("#DCE6EC"), C("#99AFBA"), C("#56607A")]
SHOTHIT = [WHITE, C("#A8F0FF"), C("#2DE2C4"), C("#12A5B0")]


class Puffs:
    """A picture of clustered puffs: each a small round mass in three flat steps lit from the
    top left, the cluster closed by a one-pixel rim of its own dark hue; sparks are stepped
    dashes with a white head. Nothing is blended, nothing is a polygon star."""

    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)
        self.rims = []
        y, x = np.mgrid[0:h, 0:w]
        self.x, self.y = x + 0.5, y + 0.5

    def _disc(self, cx, cy, r):
        return (self.x - cx) ** 2 + (self.y - cy) ** 2 <= r * r

    def puff(self, cx: float, cy: float, r: float, ramp: list) -> None:
        if r < 0.9:
            self.px(cx, cy, ramp[1])
            return
        m = self._disc(cx, cy, r)
        if r < 1.7:
            # (a 2 x 2 crumb: light, base, base, shade)
            x0, y0 = int(math.floor(cx - 0.5)), int(math.floor(cy - 0.5))
            for dx, dy, c in ((0, 0, ramp[0]), (1, 0, ramp[1]), (0, 1, ramp[1]), (1, 1, ramp[2])):
                self.px(x0 + dx + 0.5, y0 + dy + 0.5, c, rim=ramp[3])
            return
        self.rims.append((m, ramp[3]))
        self.a[m] = (*ramp[1], 255)
        self.a[m & ~self._disc(cx - r * 0.22, cy - r * 0.22, r * 0.98)] = (*ramp[2], 255)
        self.a[m & self._disc(cx - r * 0.34, cy - r * 0.34, r * 0.52)] = (*ramp[0], 255)

    def px(self, x: float, y: float, colour: tuple, rim: tuple = None) -> None:
        xi, yi = int(math.floor(x)), int(math.floor(y))
        if 0 <= xi < self.w and 0 <= yi < self.h:
            self.a[yi, xi] = (*colour, 255)
            if rim is not None:
                m = np.zeros((self.h, self.w), bool)
                m[yi, xi] = True
                self.rims.append((m, rim))

    def spark(self, cx: float, cy: float, ang: float, dist: float, length: int, ramp: list) -> None:
        """A dash flying out from (cx, cy): a white head, then the ramp, stepped on the grid."""
        for k in range(length):
            d = dist - k
            col = WHITE if k == 0 else ramp[min(k, 2)]
            self.px(cx + math.cos(ang) * d, cy + math.sin(ang) * d, col)

    def chip(self, x: float, y: float, ramp: list) -> None:
        """A 2 x 2 chip of something solid: lit corner, shaded corner."""
        xi, yi = int(math.floor(x)), int(math.floor(y))
        for dx, dy, c in ((0, 0, ramp[0]), (1, 0, ramp[1]), (0, 1, ramp[1]), (1, 1, ramp[2])):
            self.px(xi + dx + 0.5, yi + dy + 0.5, c)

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
        out.append((i * math.tau / n + rng.uniform(-0.35, 0.35), rng.uniform(0.55, 1.0), rng.uniform(0.6, 1.0)))
    return out


def booms() -> None:
    """A computer bursts, six pictures of 64 x 64: a white flash of puffs, it swells in the
    screen's cyan with violet in it, breaks open into smoke, and the smoke drifts up and thins."""
    n, c = 64, 32.0
    outer = _spots(11, 9)
    inner = _spots(12, 6)
    sparks = _spots(13, 10)
    box = [C("#E0CBA3"), C("#C8B48E"), C("#937A5D")]
    steel = [C("#99AFBA"), C("#6A7182"), C("#56607A")]
    # 0: the flash.
    p = Puffs(n, n)
    for a, d, z in inner[:5]:
        p.puff(c + math.cos(a) * 6 * d, c + math.sin(a) * 6 * d, 3.2 * z, GLITCH)
    p.puff(c, c, 6.2, FLASH)
    p.puff(c - 1.5, c - 1.5, 3.0, [WHITE, WHITE, FLASH[1], FLASH[2]])
    for a, d, z in sparks[:6]:
        p.spark(c, c, a, 9 + 4 * d, 3, GLITCH)
    save(p.done(), "fx/boom-0.png")
    # 1: it swells: hot in the middle, the screen's cyan round it.
    p = Puffs(n, n)
    for a, d, z in outer:
        p.puff(c + math.cos(a) * 11 * d, c + math.sin(a) * 11 * d, 5.2 * z, GLITCH)
    for a, d, z in inner:
        p.puff(c + math.cos(a) * 5 * d, c + math.sin(a) * 5 * d, 5.4 * z, FLASH)
    p.puff(c - 1, c - 1, 4.2, [WHITE, WHITE, FLASH[1], FLASH[2]])
    for a, d, z in sparks:
        p.spark(c, c, a, 16 + 5 * d, 4, GLITCH)
    save(p.done(), "fx/boom-1.png")
    # 2: at its largest: violet at the edge, cyan, a pale heart; chips of the case thrown out.
    p = Puffs(n, n)
    for i, (a, d, z) in enumerate(outer):
        p.puff(c + math.cos(a) * 17 * d, c + math.sin(a) * 17 * d, 6.4 * z, VOID if i % 3 == 0 else GLITCH)
    for a, d, z in _spots(14, 7):
        p.puff(c + math.cos(a) * 9 * d, c + math.sin(a) * 9 * d, 5.6 * z, GLITCH)
    for a, d, z in inner[:4]:
        p.puff(c + math.cos(a) * 4 * d - 1, c + math.sin(a) * 4 * d - 1, 4.4 * z, FLASH)
    for i, (a, d, z) in enumerate(sparks):
        p.spark(c, c, a + 0.2, 24 + 5 * d, 3, VOID if i % 2 else GLITCH)
    for i, (a, d, z) in enumerate(_spots(15, 6)):
        p.chip(c + math.cos(a) * 26 * d, c + math.sin(a) * 26 * d, box if i % 2 else steel)
    save(p.done(), "fx/boom-2.png")
    # 3: it breaks open: the middle is gone, smoke with the last light in it.
    p = Puffs(n, n)
    for i, (a, d, z) in enumerate(outer):
        x, y = c + math.cos(a) * 20 * d, c + math.sin(a) * 20 * d - 1
        p.puff(x, y, 6.0 * z, SMOKE)
        if i % 2 == 0:
            p.puff(x - 1.5, y - 1.5, 2.6 * z, GLITCH)
    for a, d, z in _spots(16, 5):
        p.puff(c + math.cos(a) * 9 * d, c + math.sin(a) * 9 * d - 1, 3.4 * z, SOOT)
    for i, (a, d, z) in enumerate(sparks[::2]):
        p.spark(c, c, a + 0.4, 28 + 3 * d, 2, GLITCH)
    for i, (a, d, z) in enumerate(_spots(15, 6)):
        p.chip(c + math.cos(a) * 30 * d, c + math.sin(a) * 30 * d + 1, box if i % 2 else steel)
    save(p.done(), "fx/boom-3.png")
    # 4, 5: the smoke drifts up and apart, and thins to crumbs.
    for k, (dist, size, keep, lift) in enumerate(((23, 4.2, 7, 3), (25, 2.4, 5, 6))):
        p = Puffs(n, n)
        for i, (a, d, z) in enumerate(outer[:keep]):
            x, y = c + math.cos(a) * dist * d, c + math.sin(a) * dist * d - lift
            p.puff(x, min(y, n - 6), size * z, SMOKE if (i + k) % 3 else SOOT)
        for i, (a, d, z) in enumerate(_spots(17 + k, 6)):
            p.puff(c + math.cos(a) * (12 + 4 * k) * d, c + math.sin(a) * (12 + 4 * k) * d - lift, 1.3 - 0.5 * k, SOOT if i % 2 else SMOKE)
        save(p.done(), f"fx/boom-{4 + k}.png")
    # A spark that flies off: a plus of light.
    a = np.zeros((4, 4, 4), np.uint8)
    for x, y, col in ((1, 0, GLITCH[0]), (0, 1, GLITCH[0]), (1, 1, WHITE), (2, 1, GLITCH[1]), (1, 2, GLITCH[1])):
        a[y, x] = (*col, 255)
    save(a, "fx/spark.png")


def dust() -> None:
    """Plaster dust, three pictures of 32 x 32: a tight clod of puffs, it swells and opens,
    crumbs."""
    c = 16.0
    p = Puffs(32, 32)
    for a, d, z in _spots(21, 5):
        p.puff(c + math.cos(a) * 3.5 * d, c + math.sin(a) * 3.5 * d, 3.6 * z, PLASTER)
    p.puff(c - 1, c - 1, 3.4, PLASTER)
    save(p.done(), "props/dust-0.png")
    p = Puffs(32, 32)
    for a, d, z in _spots(22, 8):
        p.puff(c + math.cos(a) * 8.5 * d, c + math.sin(a) * 8.5 * d, 4.0 * z, PLASTER)
    for a, d, z in _spots(23, 3):
        p.puff(c + math.cos(a) * 3 * d, c + math.sin(a) * 3 * d, 2.6 * z, [PLASTER[1], PLASTER[2], SMOKE[1], SMOKE[2]])
    save(p.done(), "props/dust-1.png")
    p = Puffs(32, 32)
    for i, (a, d, z) in enumerate(_spots(22, 8)):
        if i % 4 != 3:
            p.puff(c + math.cos(a) * 12 * d, c + math.sin(a) * 12 * d - 1, 2.2 * z, PLASTER if i % 2 else [PLASTER[1], PLASTER[2], SMOKE[1], SMOKE[2]])
    for a, d, z in _spots(24, 6):
        p.puff(c + math.cos(a) * 7 * d, c + math.sin(a) * 7 * d - 1, 0.8, PLASTER)
    save(p.done(), "props/dust-2.png")


def _hit(seed: int, ramp: list) -> list:
    """A shot lands: three pictures of 24 x 24: a bright knot with sparks, a broken ring of
    small puffs with the sparks further out, crumbs."""
    c = 12.0
    sp = _spots(seed, 5)
    out = []
    p = Puffs(24, 24)
    for a, d, z in sp[:4]:
        p.puff(c + math.cos(a) * 3.6, c + math.sin(a) * 3.6, 2.2 * z, ramp)
    p.puff(c, c, 3.0, [WHITE, WHITE, ramp[1], ramp[2]])
    for a, d, z in sp:
        p.spark(c, c, a + 0.6, 6 + 2 * d, 2, ramp)
    out.append(p.done())
    p = Puffs(24, 24)
    for a, d, z in sp:
        p.puff(c + math.cos(a) * 5.2 * d, c + math.sin(a) * 5.2 * d, 2.1 * z, ramp)
    for a, d, z in sp:
        p.spark(c, c, a + 0.6, 9 + 2 * d, 3, ramp)
    out.append(p.done())
    p = Puffs(24, 24)
    for i, (a, d, z) in enumerate(sp):
        if i % 2 == 0:
            p.puff(c + math.cos(a) * 7.5 * d, c + math.sin(a) * 7.5 * d, 1.2, ramp)
        p.px(c + math.cos(a + 0.6) * (10 + d), c + math.sin(a + 0.6) * (10 + d), ramp[2])
    out.append(p.done())
    return out


def small_fx() -> None:
    """New pictures style A's effects use (game/stylea/fx.gd): a shot landing (two variants of
    three frames), the puff at the hand when the player throws (two frames), a freed colleague's
    puff of what possessed it (five frames)."""
    save(strip(_hit(31, SHOTHIT) + _hit(32, SHOTHIT)), "fx/hit.png")
    # The throw: a knot of light, then crumbs.
    p = Puffs(16, 16)
    p.puff(8, 8, 2.6, [WHITE, WHITE, SHOTHIT[1], SHOTHIT[2]])
    p.puff(10.5, 6, 1.2, SHOTHIT)
    p.spark(8, 8, -0.9, 6, 2, SHOTHIT)
    p.spark(8, 8, 1.1, 6, 2, SHOTHIT)
    q = Puffs(16, 16)
    q.puff(6, 6, 1.2, SHOTHIT)
    q.puff(10.5, 9.5, 1.2, SHOTHIT)
    q.px(11, 4, SHOTHIT[2])
    q.px(4, 11, SHOTHIT[2])
    save(strip([p.done(), q.done()]), "fx/muzzle.png")
    # What possessed a colleague leaves it: cyan with violet in it, rising as it thins.
    c = 20.0
    sp = _spots(41, 8)
    frames = []
    for k, (dist, size, lift) in enumerate(((3.5, 4.2, 0), (7.5, 4.6, 1), (11, 3.8, 3), (13.5, 2.4, 5), (15, 1.3, 8))):
        p = Puffs(40, 40)
        for i, (a, d, z) in enumerate(sp):
            if k >= 3 and i % 3 == 0:
                continue
            x, y = c + math.cos(a) * dist * d, c + math.sin(a) * dist * d * 0.8 - lift
            p.puff(x, y, size * z, VOID if i % 3 == 1 else GLITCH)
        if k < 2:
            p.puff(c - 1, c - 1 - lift, 4.4 - k, [WHITE, FLASH[2], GLITCH[1], GLITCH[2]])
        if k >= 1:
            for i, (a, d, z) in enumerate(_spots(42, 6)):
                p.px(c + math.cos(a) * (dist + 3) * d, c + math.sin(a) * (dist + 3) * d - lift - 2, GLITCH[0] if i % 2 else VOID[0])
        frames.append(p.done())
    save(strip(frames), "fx/puff.png")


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
    (OUT / "shots.json").write_text(json.dumps({"_doc": "Style A's shots (art/stylea/things/fx.py writes this file; game/stylea/shots.gd reads it): per shot picture its 16 directions and its trail.", **TABLE}, indent=1) + "\n")
    if check_folder is not None:
        check(check_folder)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[sys.argv.index("--check") + 1]) if "--check" in sys.argv else None)
