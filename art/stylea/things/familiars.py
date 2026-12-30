#!/usr/bin/env python3
"""Style A's four familiars: characters/fan.png, duck.png, snorkast.png, snort.png.

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/things/familiars.py [--check]

Each is a strip of four equal frames (the game's own strip of the same path is the design that
is followed: what the thing is, its colours, its pose; no pixel of it is used), 4/3 as many
pixels as the game's. `game/main.gd` draws a frame bottom-centred on the familiar's position, so
in every frame the figure stands on the frame's bottom rows, centred on the frame's middle.

One base frame per familiar; the other three are derived from it in code (whole-pixel shifts and
a small moving part drawn again), so the body is the same pixel in every frame:

- fan       4 x 28x32  drawn in code: the cage, hub, face and foot once; the blades in four
                       positions (30 degrees on per frame: three blades, so the loop closes).
- duck      4 x 24x24  generated; every other frame one pixel up, the tail flicked in two.
- snorkast  4 x 44x40  generated; the cable cut off and drawn again short; the waddle: the whole
                       cabinet one pixel up but for the foot it stands on.
- snort     4 x 24x36  generated; its face and lights painted again by code; the box rides one
                       pixel up on its neck in two frames, the lights change over in two.

A generated one (gen.sh familiar-<name>, src/familiar-<name>.*, one object on flat magenta) is
read on its own pixel grid, brought to size by dropping whole rows and columns (build.py's `fit`),
sent to the palette and outlined (`finish`), then each material is brought to one ramp of three
or four steps and lone pixels are removed, so a face is flat. The row and column numbers in the
builders below belong to the pictures in src/: a picture made again needs them looked at again.

A flat two-pixel shadow of the darkest floor colour lies under each (style-a.md §4); it is the
same in all four frames. `--check` writes 8x sheets and GIFs to the scratch folder CHECK_DIR (or
art/stylea/things/check/). PROVENANCE-familiars.md says how each was made.
"""
import importlib.util
import os
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent


def _load(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build = _load("things_build", HERE / "build.py")
draw = build.draw
C = draw.C
OUT = build.OUT / "characters"
INK = C("#14121C")
SHADOW = C("#0E1B23")
FLOOR = (30, 58, 68)

SIZES = {"fan": (28, 32), "duck": (24, 24), "snorkast": (44, 40), "snort": (24, 36)}


# ------------------------------------------------------------------ helpers

def canvas(w: int, h: int) -> np.ndarray:
    return np.zeros((h, w, 4), np.uint8)


def stamp(a: np.ndarray, text: str, legend: dict, ox: int, oy: int) -> None:
    for y, row in enumerate(text.strip("\n").split("\n")):
        for x, ch in enumerate(row):
            if ch in legend and 0 <= oy + y < a.shape[0] and 0 <= ox + x < a.shape[1]:
                a[oy + y, ox + x] = (*legend[ch], 255)


def map_size(text: str) -> tuple:
    r = text.strip("\n").split("\n")
    assert len({len(x) for x in r}) == 1, [len(x) for x in r]
    return len(r[0]), len(r)


def over(base: np.ndarray, top: np.ndarray, dx: int = 0, dy: int = 0) -> None:
    """`top` on `base`, moved by whole pixels."""
    h, w = base.shape[:2]
    ys, xs = np.where(top[..., 3] > 0)
    for y, x in zip(ys, xs):
        if 0 <= y + dy < h and 0 <= x + dx < w:
            base[y + dy, x + dx] = top[y, x]


def shadow(a: np.ndarray, cx: float, half: float) -> None:
    """The flat shadow on the last two rows, under whatever is drawn after it."""
    h, w = a.shape[:2]
    for y, k in ((h - 2, half), (h - 1, half - 1.5)):
        for x in range(w):
            if abs(x + 0.5 - cx) <= k:
                a[y, x] = (*SHADOW, 255)


def strip(frames: list) -> np.ndarray:
    return np.concatenate(frames, axis=1)


# ------------------------------------------------------------------ reading a generated familiar

def magenta_matte(rgb: np.ndarray) -> np.ndarray:
    v = rgb.astype(np.int32)
    return ~((v[..., 0] - v[..., 1] > 70) & (v[..., 2] - v[..., 1] > 70))


def read_one(name: str, lo: float = 2.4, hi: float = 7.0) -> np.ndarray:
    """The one object of a generated picture on flat magenta, read on its own pixel grid."""
    rgb = build.source(name)
    solid = ndi.binary_opening(magenta_matte(rgb), iterations=1)
    lab, n = ndi.label(solid)
    area = ndi.sum(solid, lab, range(1, n + 1))
    big = int(np.argmax(area))
    m = lab == big + 1
    box = ndi.find_objects(lab)[big]
    for i, sl in enumerate(ndi.find_objects(lab)):       # loose bits close by belong to it
        if i != big and area[i] >= 6:
            gx = max(sl[1].start - box[1].stop, box[1].start - sl[1].stop, 0)
            gy = max(sl[0].start - box[0].stop, box[0].start - sl[0].stop, 0)
            if np.hypot(gx, gy) < 16:
                m |= lab == i + 1
    pitch, ox, oy = build.pitch_of(rgb, m, lo, hi)
    ys, xs = np.where(m)
    c0, c1 = int(np.floor((xs.min() - ox) / pitch)), int(np.ceil((xs.max() + 1 - ox) / pitch))
    r0, r1 = int(np.floor((ys.min() - oy) / pitch)), int(np.ceil((ys.max() + 1 - oy) / pitch))
    cell = np.zeros((r1 - r0, c1 - c0, 4), np.uint8)
    q = max(int(pitch // 3), 1)
    for j in range(r0, r1):
        for k in range(c0, c1):
            px, py = int(ox + (k + 0.5) * pitch), int(oy + (j + 0.5) * pitch)
            if not (q <= px < rgb.shape[1] - q and q <= py < rgb.shape[0] - q):
                continue
            wm = m[py - q:py + q + 1, px - q:px + q + 1]
            if wm.sum() * 2 < wm.size + 1:
                continue
            cell[j - r0, k - c0, :3] = np.median(rgb[py - q:py + q + 1, px - q:px + q + 1][wm], axis=0)
            cell[j - r0, k - c0, 3] = 255
    rws, cls = np.where(cell[..., 3].any(1))[0], np.where(cell[..., 3].any(0))[0]
    cell = cell[rws.min():rws.max() + 1, cls.min():cls.max() + 1]
    print(f"  {name}: pitch {pitch:.2f}, read {cell.shape[1]}x{cell.shape[0]}")
    return cell


def to_ramp(a: np.ndarray, mask: np.ndarray, colours: list) -> None:
    """The pixels of `mask` to the nearest of a few palette colours (Lab): one material, one ramp,
    so the whole palette's in-between colours do not speckle a flat face."""
    sub = np.array([C(c) for c in colours], np.uint8)
    lab = draw._lab(sub.astype(np.float64))
    px = draw._lab(a[mask][:, :3].astype(np.float64))
    a[mask, :3] = sub[((px[:, None, :] - lab[None]) ** 2).sum(-1).argmin(1)]


def despeckle(a: np.ndarray, mask: np.ndarray, rounds: int = 2) -> None:
    """A lone pixel inside `mask` (at most one of its eight neighbours has its colour) takes the
    colour most of its neighbours have."""
    h, w = a.shape[:2]
    for _ in range(rounds):
        src = a.copy()
        for y, x in zip(*np.where(mask)):
            near = [tuple(src[j, i, :3]) for j in range(max(y - 1, 0), min(y + 2, h)) for i in range(max(x - 1, 0), min(x + 2, w))
                    if (j, i) != (y, x) and mask[j, i]]
            me = tuple(src[y, x, :3])
            if len(near) >= 5 and near.count(me) <= 1:
                best = max(set(near), key=near.count)
                if near.count(best) >= 4:
                    a[y, x, :3] = best


def is_ink(a: np.ndarray) -> np.ndarray:
    return (a[..., 3] > 0) & (a[..., :3] == np.array(INK)).all(-1)


def generated(name: str, tw: int, th: int, lo: float = 2.4, hi: float = 9.0) -> np.ndarray:
    """A generated familiar at tw x th: read on its grid, whole rows and columns dropped where it
    changes least, the palette, the ink outline (build.py's own steps)."""
    cell = read_one("familiar-" + name, lo, hi)
    if abs(cell.shape[1] - tw) > cell.shape[1] * 0.21 or abs(cell.shape[0] - th) > cell.shape[0] * 0.21:
        raise SystemExit(f"{name}: read {cell.shape[1]}x{cell.shape[0]}, more than a fifth off {tw}x{th}: make it again")
    return build.finish(build.fit(cell, tw, th))


def place(w: int, h: int, fig: np.ndarray, dy: int = 0) -> np.ndarray:
    """A frame with the figure's bottom on row h - 2 (over the shadow's first row), centred."""
    a = canvas(w, h)
    over(a, np.pad(fig, ((h - 1 - fig.shape[0], 1), ((w - fig.shape[1]) // 2, w - fig.shape[1] - (w - fig.shape[1]) // 2), (0, 0))), 0, dy)
    return a


# ------------------------------------------------------------------ the duck

DUCK_SIZE = (22, 21)
# The tail flicked up and back one pixel, stamped on the figure's top-left tail (rows 6 to 9).
DUCK_TAIL_UP = """
.K...
KhK..
KyhK.
KyhhK
"""
DUCK_TAIL_BOX = (0, 6, 5, 4)      # x, y, w, h of what the flick replaces


def duck() -> np.ndarray:
    w, h = SIZES["duck"]
    fig = generated("duck", *DUCK_SIZE)
    inside = (fig[..., 3] > 0) & ~is_ink(fig)
    yy, xx = np.mgrid[0:fig.shape[0], 0:fig.shape[1]]
    v = fig[..., :3].astype(int)
    orange = v[..., 0] - v[..., 1] > 80
    bill = inside & orange & (yy <= 7) & (xx >= 15)
    eye = inside & (v.sum(-1) < 260)
    body = inside & ~bill & ~eye
    # Three steps of yellow; the wing's line (the model drew it orange) is the shade step.
    to_ramp(fig, body, ["#FFF2A8", "#FFD84A", "#D9A51E"])
    fig[body & orange, :3] = C("#D9A51E")
    # The bill: flat orange, its underside a step darker.
    fig[bill, :3] = C("#FF9F1C")
    under = np.zeros_like(bill)
    under[:-1] = bill[:-1] & ~bill[1:]
    fig[under, :3] = C("#D9621A")
    fig[eye, :3] = INK
    despeckle(fig, body)
    lg = {"K": INK, "h": C("#FFF2A8"), "y": C("#FFD84A")}
    flick = fig.copy()
    x0, y0, bw, bh = DUCK_TAIL_BOX
    flick[y0:y0 + bh, x0:x0 + bw] = 0
    stamp(flick, DUCK_TAIL_UP, lg, x0, y0)
    frames = []
    for i in range(4):
        a = canvas(w, h)
        shadow(a, w / 2, 8.5)
        over(a, place(w, h, flick if i in (1, 2) else fig, -(i % 2)))
        frames.append(a)
    return strip(frames)


# ------------------------------------------------------------------ the fan

FAN_FOOT = """
....KKKK....
....KlsK....
....KlsK....
..KKKlsKKK..
.KllllssssK.
KllKKKKKKssK
KlsK....KsdK
.KK......KK.
"""


def fan() -> np.ndarray:
    w, h = SIZES["fan"]
    steel = [C("#C4C8CC"), C("#99AFBA"), C("#6A7182"), C("#56607A")]
    blade = [C("#A8D8FF"), C("#4DA3FF"), C("#2458A6")]
    well = C("#1E2230")
    hub = C("#2B3140")
    lg = {"K": INK, "l": steel[1], "s": steel[2], "d": steel[3]}
    cx, cy, R = w / 2, 11.5, 11.0          # the cage: 22 pixels across
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    r = np.hypot(dx, dy)
    ang = np.degrees(np.arctan2(dy, dx)) % 360.0
    frames = []
    for i in range(4):
        a = canvas(w, h)
        shadow(a, cx, 8.5)
        fw, fh = map_size(FAN_FOOT)
        stamp(a, FAN_FOOT, lg, (w - fw) // 2, h - 1 - fh)
        # The cage: an ink rim, a steel ring lit from the top left, the dark well inside it.
        a[r <= R] = (*INK, 255)
        ring = (r <= R - 1) & (r > R - 2.6)
        a[ring] = (*steel[1], 255)
        a[ring & (dx + dy < -7)] = (*steel[0], 255)
        a[ring & (dx + dy > 7)] = (*steel[2], 255)
        inside = r <= R - 2.6
        a[inside] = (*well, 255)
        # Three blades, 30 degrees on per frame (a third of a turn in four frames): a light
        # leading edge, a dark trailing one.
        rel = (ang - i * 30.0) % 120.0
        bl = inside & (r <= R - 3.4) & (rel < 70.0)
        a[bl] = (*blade[1], 255)
        a[bl & (rel < 22.0)] = (*blade[0], 255)
        a[bl & (rel > 54.0)] = (*blade[2], 255)
        # The cage's wires in front of the blades (a cross), the same in every frame.
        ix, iy = int(cx), int(cy)
        wire = inside & (((xx == ix) | (xx == ix - 1)) & (np.abs(dy) > 4) & (xx == ix - (dy > 0)) | ((yy == iy) | (yy == iy - 1)) & (np.abs(dx) > 4) & (yy == iy - (dx < 0)))
        a[wire] = (*steel[3], 255)
        # The hub and its face: the same pixels in every frame.
        a[r <= 4.7] = (*INK, 255)
        a[r <= 3.7] = (*hub, 255)
        for ex in (ix - 2, ix + 1):
            a[iy - 2:iy, ex] = (*C("#FFFFFF"), 255)
        a[iy + 1, ix - 1:ix + 1] = (*C("#FFFFFF"), 255)
        a[iy, ix - 2] = a[iy, ix + 1] = (*C("#FFFFFF"), 255)
        frames.append(a)
    return strip(frames)


# ------------------------------------------------------------------ the grumpy little router

SNORT_SIZE = (22, 33)
SNORT_FACE = """
.KK.......KK.
..KKK...KKK..
..wKK...KKw..
..wK.....Kw..
.............
....KKKKK....
...K.....K...
"""


def snort() -> np.ndarray:
    w, h = SIZES["snort"]
    fig = generated("snort", *SNORT_SIZE)
    fh, fw = fig.shape[:2]
    solid = fig[..., 3] > 0
    wide = np.where(solid.sum(1) >= fw - 2)[0]
    top = int(wide.min())                                   # the box: its first and last wide rows
    bottom = int(max(r for r in wide if r - top == np.sum(wide <= r) - 1)) + 1   # its bottom outline
    inside = solid & ~is_ink(fig)
    yy, xx = np.mgrid[0:fh, 0:fw]
    v = fig[..., :3].astype(int)
    red = inside & (v[..., 0] - v[..., 2] > 90)
    blue = inside & (v[..., 2] - v[..., 0] > 90)
    box = inside & (yy >= top) & (yy <= bottom) & ~red & ~blue
    # The box: a pale front, a lit top-left edge, a darker side; nothing in between.
    front = box & (xx <= 17)
    to_ramp(fig, front, ["#DCE6EC", "#C4C8CC"])
    fig[front & (xx == 17) & (yy > top + 1), :3] = C("#C4C8CC")
    side = box & (xx > 17)
    fig[side, :3] = C("#828C91")
    fig[box & (yy == top + 1) & (xx > 17), :3] = C("#99AFBA")
    fig[box & (yy == bottom - 1), :3] = C("#828C91")
    to_ramp(fig, inside & (yy < top), ["#6A7182", "#56607A"])
    to_ramp(fig, inside & (yy > bottom), ["#56607A", "#415161", "#3A3F4E"])
    despeckle(fig, inside & (yy > bottom))
    # Its face, painted on the flat front (the model's was a smudge at this size): slanted
    # brows, eyes with a glint, a flat sour mouth.
    face = front & (yy >= top + 4) & (yy <= bottom - 6) & (xx >= 2)
    fig[face, :3] = C("#C4C8CC")
    stamp(fig, SNORT_FACE, {"K": C("#2B3140"), "w": C("#FFFFFF")}, 3, top + 7)
    # Its two lights, two pixels each so they read: red on its right cheek, blue on its left.
    for led in (red, blue):
        ys, xs = np.where(led)
        fig[led, :3] = C("#C4C8CC")
        x = int(xs.min()) if xs.min() < fw // 2 else int(xs.max()) - 1
        fig[int(ys.min()), x:x + 2, :3] = C("#E5484D") if led is red else C("#4DA3FF")
    # The body rides up one pixel on its neck (the neck's top row is drawn twice).
    neck = bottom + 1
    up_fig = np.concatenate([fig[:neck], fig[neck:neck + 1], fig[neck:]], 0)
    frames = []
    for i in range(4):
        f = (up_fig if i in (1, 2) else fig).copy()
        if i >= 2:                           # the lights change over: red dims, blue brightens
            f[(f[..., :3] == np.array(C("#E5484D"))).all(-1) & (f[..., 3] > 0), :3] = C("#9E2A36")
            f[(f[..., :3] == np.array(C("#4DA3FF"))).all(-1) & (f[..., 3] > 0), :3] = C("#A8D8FF")
        a = canvas(w, h)
        shadow(a, w / 2, 9.0)
        over(a, place(w, h, f))
        frames.append(a)
    return strip(frames)


# ------------------------------------------------------------------ the moustached cabinet

SNORKAST_BODY = (39, 37)
SNORKAST_CABLE = """
..KK
.KsK
KscK
sccK
cKK.
K...
"""


def snorkast() -> np.ndarray:
    w, h = SIZES["snorkast"]
    cell = read_one("familiar-snorkast", 2.4, 9.0)
    # The cable at its back is cut off where the case ends (it is drawn again, short, below):
    # the case is as wide as its tall columns reach.
    tall = np.where((cell[..., 3] > 0).sum(0) >= 12)[0]
    cell = cell[:, :tall.max() + 1]
    cell[..., 3] = np.where(ndi.binary_opening(cell[..., 3] > 0, structure=np.ones((2, 2), bool)), 255, 0)
    rws = np.where(cell[..., 3].any(1))[0]
    cell = cell[rws.min():rws.max() + 1]
    print(f"  snorkast: the case {cell.shape[1]}x{cell.shape[0]} -> {SNORKAST_BODY[0]}x{SNORKAST_BODY[1]}")
    fig = build.finish(build.fit(cell, *SNORKAST_BODY))
    fh, fw = fig.shape[:2]
    yy, xx = np.mgrid[0:fh, 0:fw]
    inside = (fig[..., 3] > 0) & ~is_ink(fig)
    v = fig[..., :3].astype(int)
    lum = v.sum(-1)
    # One ramp per material (the whole palette's in-betweens speckle a face this small). What is
    # what, by colour and by where it lies on this picture: the dark panel, the moustache (brown,
    # under the panel), the green light, and the beige case for the rest.
    green = inside & (v[..., 1] - v[..., 0] > 20) & (v[..., 1] > 180)
    panel = inside & (v[..., 2] >= v[..., 0] - 6) & (lum < 430) & (yy >= 9) & (yy <= 19) & (xx <= 24) & ~green
    tache = inside & (v[..., 0] - v[..., 2] > 24) & (lum < 480) & (yy >= 15) & (yy <= 27) & (xx <= 25) & ~panel & ((xx >= 6) | (yy >= 19))
    tache = ndi.binary_closing(tache | (inside & (lum < 250) & (yy >= 15) & (yy <= 27) & (xx <= 25) & ~panel), iterations=1) & inside & ~panel
    case = inside & ~panel & ~tache & ~green
    feet_top = SNORKAST_FEET_TOP
    to_ramp(fig, panel, ["#828C91", "#53595E", "#3A3F4E", "#2B3140"])
    to_ramp(fig, tache, ["#AE7450", "#7A4A3A", "#5C3626", "#3A2218"])
    to_ramp(fig, case, ["#FFE4C8", "#E0CBA3", "#C8B48E", "#937A5D"])
    fig[green, :3] = C("#9BE564")
    # The side face: flat, a step darker than the front, with three short vent slots (the model's
    # grille was a scatter of dots at this size).
    side = case & (xx >= SNORKAST_SIDE_X) & (yy >= 6) & (yy < feet_top)
    fig[side & (v[..., 0] > 0), :3] = C("#C8B48E")
    fig[side & (xx == SNORKAST_SIDE_X), :3] = C("#937A5D")
    for vy in (17, 19, 21):
        fig[side & (yy == vy) & (xx >= 32) & (xx <= 35), :3] = C("#937A5D")
    fig[case & (yy >= feet_top), :3] = snap_feet(fig, case & (yy >= feet_top))
    despeckle(fig, case & ~side)
    despeckle(fig, tache)
    despeckle(fig, panel)
    # The cable at its back: a short tail, the same in every frame.
    full = canvas(fw + 3, fh + 1)                       # (a spare row on top for the step up)
    full[1:, :fw] = fig
    stamp(full, SNORKAST_CABLE, {"K": INK, "c": C("#56607A"), "s": C("#6A7182")}, fw - 1, 18)
    # The waddle: the whole cabinet a pixel up, but for the foot it stands on, which stays where
    # it is (its leg a row longer).
    frames = []
    for i in range(4):
        f = full.copy()
        if i in (1, 3):
            f[:-1] = full[1:]
            f[-1] = 0
            x0, x1, r0 = SNORKAST_FEET[0 if i == 1 else 1]
            f[r0 + 1:, x0:x1] = full[r0 + 1:, x0:x1]
        a = canvas(w, h)
        shadow(a, w / 2 - 1, 17.0)
        over(a, place(w, h, f))
        frames.append(a)
    return strip(frames)


SNORKAST_SIDE_X = 27               # where the front face ends and the side face begins
SNORKAST_FEET_TOP = 30
SNORKAST_FEET = [(8, 17, 32), (23, 32, 33)]      # per foot: its columns, and the first row that stays planted


def snap_feet(fig: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """The feet: the case's beige, a darker step where the case shades them."""
    tmp = fig.copy()
    to_ramp(tmp, mask, ["#E0CBA3", "#C8B48E", "#937A5D", "#6F4B32"])
    return tmp[mask][:, :3]
# ------------------------------------------------------------------ check and main

def verify(name: str, a: np.ndarray) -> list:
    w, h = SIZES[name]
    pal = {tuple(int(v) for v in c) for c in draw.PAL}
    why = []
    if a.shape[:2] != (h, w * 4):
        why.append(f"size {a.shape[1]}x{a.shape[0]}, wanted {w * 4}x{h}")
    if a.shape[0] % 4 or a.shape[1] % 4:
        why.append("size not a multiple of 4")
    if not np.isin(a[..., 3], (0, 255)).all():
        why.append("alpha")
    cols = {tuple(int(v) for v in c) for c in np.unique(a[a[..., 3] > 0][:, :3], axis=0)}
    if cols - pal:
        why.append(f"{len(cols - pal)} colours off the palette")
    if (a[a[..., 3] == 0] != 0).any():
        why.append("colour under alpha 0")
    for i in range(4):
        f = a[:, i * w:(i + 1) * w]
        if f[..., 3][:, 0].any() or f[..., 3][:, -1].any():
            why.append(f"frame {i} touches its side")
        if not f[..., 3][-2:].any():
            why.append(f"frame {i} does not stand on its bottom rows")
    return why


def check_sheets(name: str, a: np.ndarray, folder: pathlib.Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    w, h = SIZES[name]
    k = 8
    im = Image.fromarray(a, "RGBA")
    bg = Image.new("RGBA", (a.shape[1] * k + 16, a.shape[0] * k + 16), (*FLOOR, 255))
    bg.alpha_composite(im.resize((a.shape[1] * k, a.shape[0] * k), Image.NEAREST), (8, 8))
    bg.convert("RGB").save(folder / f"{name}-8x.png")
    frames = []
    for i in range(4):
        f = Image.new("RGBA", (w * k, h * k), (*FLOOR, 255))
        f.alpha_composite(im.crop((i * w, 0, (i + 1) * w, h)).resize((w * k, h * k), Image.NEAREST))
        frames.append(f.convert("RGB"))
    frames[0].save(folder / f"{name}.gif", save_all=True, append_images=frames[1:], duration=133, loop=0)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    only = [x for x in sys.argv[1:] if not x.startswith("--")]
    bad = 0
    folder = pathlib.Path(os.environ.get("CHECK_DIR", HERE / "check"))
    for name, make in (("fan", fan), ("duck", duck), ("snorkast", snorkast), ("snort", snort)):
        if only and name not in only:
            continue
        a = make()
        why = verify(name, a)
        if why:
            bad += 1
            print(f"  NOT OK characters/{name}.png: " + ", ".join(why))
        Image.fromarray(a, "RGBA").save(OUT / f"{name}.png", optimize=True)
        if "--check" in sys.argv:
            check_sheets(name, a, folder)
        print(f"  characters/{name}.png {a.shape[1]}x{a.shape[0]}")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
