#!/usr/bin/env python3
"""Style A's things: room objects, pickups, shots, effects, the hearts, the title picture.

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/things/build.py [--check]

Three ways a picture is made (docs/reference/style-a.md §6, §9; PROVENANCE.md says which per file):

1. **Generated props** (`gen.sh`, `src/`): the breakable computers, the lore terminals, the
   vending machines. A sheet on flat green, made with style frame A as reference, is read on its
   own pixel grid (one colour per cell: the model's own pixel art), each piece brought to its
   footprint by dropping or doubling a few whole rows and columns where it changes least, then
   the master palette and the ink outline. The model leaves every screen flat magenta; the
   screens' faces, the cracks of the hit stages and the lit looks are painted on the cut sprite
   by code, so everything but the change is the same pixel in every variant.
2. **Drawn in code** (`draw.py`): hearts, pickups, chests, the pedestal, the way up, shots,
   bursts, dust.
3. **The title picture**: generated, brought to the 640 x 360 grid and the palette.

Writes themes/b_helpdesk/stylea/<the path of the picture it replaces> and sizes.json. `--check`
also writes contact sheets to art/stylea/things/check/ (not in git).
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
THEME = ROOT / "themes" / "b_helpdesk"
OUT = THEME / "stylea"
CHECK = HERE / "check"
SRC = HERE / "src"


def _load(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


draw = _load("things_draw", HERE / "draw.py")
C = draw.C
INK = np.array(draw.INK)
PAL = np.array(draw.PAL, np.uint8)
PAL_LAB = draw._lab(PAL.astype(np.float64))


def snap(rgb: np.ndarray, dither: float = 0.0) -> np.ndarray:
    """Every pixel to its nearest palette colour (Lab); `dither`: an ordered 4 x 4 pattern of this
    many lightness steps first (a room's light only)."""
    L = draw._lab(rgb.astype(np.float64))
    if dither > 0.0:
        bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float64) / 16.0 - 0.47
        h, w = rgb.shape[:2]
        L[..., 0] += np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither
    flat = L.reshape(-1, 3)
    out = np.empty(len(flat), np.int32)
    for s in range(0, len(flat), 32768):
        out[s:s + 32768] = ((flat[s:s + 32768, None, :] - PAL_LAB[None]) ** 2).sum(-1).argmin(1)
    return PAL[out].reshape(rgb.shape)


# ------------------------------------------------------------------ reading a generated sheet

PITCH = {"computers": (2.8, 3.4)}

def source(name: str) -> np.ndarray:
    for ext in ("jpg", "png", "jpeg", "webp"):
        if (SRC / f"{name}.{ext}").exists():
            return np.asarray(Image.open(SRC / f"{name}.{ext}").convert("RGB"))
    raise SystemExit(f"missing art/stylea/things/src/{name}.*")


def matte(rgb: np.ndarray) -> np.ndarray:
    """Solid where the picture is not the flat green ground."""
    a = rgb.astype(np.float32)
    spill = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    return spill < 60.0


def pitch_of(rgb: np.ndarray, solid: np.ndarray, lo: float = 2.4, hi: float = 7.0) -> tuple:
    """The sheet's own pixel grid: the pitch and phase on whose lines the colour steps fall, more
    than chance would have it (so neither a half nor a double pitch wins)."""
    g = rgb.astype(np.int32)
    near = ndi.binary_dilation(solid, iterations=2)
    ex = ((np.abs(np.diff(g, axis=1)).sum(2) > 70) & near[:, 1:]).sum(0).astype(float)
    ey = ((np.abs(np.diff(g, axis=0)).sum(2) > 70) & near[1:, :]).sum(1).astype(float)
    best = (-1.0, 3.0, 0.0, 0.0)
    for p in np.arange(lo, hi, 0.01):
        score, phase = 0.0, []
        for e in (ex, ey):
            idx = np.arange(len(e)) + 1.0
            cand = np.arange(0.0, p, 0.25)
            d = np.abs(((idx[None, :] - cand[:, None]) + p / 2) % p - p / 2)
            frac = (e[None, :] * (d <= 0.5)).sum(1) / max(e.sum(), 1.0)
            k = int(frac.argmax())
            score += frac[k] - 1.0 / p
            phase.append(cand[k])
        if score > best[0]:
            best = (score, float(p), phase[0], phase[1])
    return best[1], best[2], best[3]


def cut(name: str, want: int) -> list:
    """The pieces of a sheet, left to right, each read on the sheet's grid: RGBA, alpha 0 or 255."""
    rgb = source(name)
    solid = ndi.binary_opening(matte(rgb), iterations=1)
    lab, n = ndi.label(solid)
    area = ndi.sum(solid, lab, range(1, n + 1))
    boxes = ndi.find_objects(lab)
    order = [int(i) for i in np.argsort(-area)[:want]]
    if len(order) != want:
        raise SystemExit(f"{name}: {len(order)} pieces, {want} wanted")
    masks = {i: lab == i + 1 for i in order}
    for i in range(n):
        if i in masks or area[i] < 6:
            continue
        # A loose bit (a cable end, a shard) goes to the piece it lies nearest.
        def gap(a, b):
            dx = max(a[1].start - b[1].stop, b[1].start - a[1].stop, 0)
            dy = max(a[0].start - b[0].stop, b[0].start - a[0].stop, 0)
            return float(np.hypot(dx, dy))
        best = min(order, key=lambda m: gap(boxes[i], boxes[m]))
        if gap(boxes[i], boxes[best]) < 24:
            masks[best] |= lab == i + 1
    # (the model draws its pixels about three picture pixels wide; PITCH narrows the search where
    # a sheet's soft edges mislead it)
    lo, hi = PITCH.get(name, (2.4, 7.0))
    pitch, ox, oy = pitch_of(rgb, solid, lo, hi)
    out = []
    for i in sorted(order, key=lambda m: boxes[m][1].start):
        m = masks[i]
        ys, xs = np.where(m)
        c0, c1 = int(np.floor((xs.min() - ox) / pitch)), int(np.ceil((xs.max() + 1 - ox) / pitch))
        r0, r1 = int(np.floor((ys.min() - oy) / pitch)), int(np.ceil((ys.max() + 1 - oy) / pitch))
        cell = np.zeros((r1 - r0, c1 - c0, 4), np.uint8)
        for j in range(r0, r1):
            for k in range(c0, c1):
                cx, cy = int(ox + (k + 0.5) * pitch), int(oy + (j + 0.5) * pitch)
                if not (1 <= cx < rgb.shape[1] - 1 and 1 <= cy < rgb.shape[0] - 1):
                    continue
                win_m = m[cy - 1:cy + 2, cx - 1:cx + 2]
                if win_m.sum() < 5:
                    continue
                cell[j - r0, k - c0, :3] = np.median(rgb[cy - 1:cy + 2, cx - 1:cx + 2][win_m], axis=0)
                cell[j - r0, k - c0, 3] = 255
        keep = np.where(cell[..., 3].any(1))[0]
        cols = np.where(cell[..., 3].any(0))[0]
        out.append(cell[keep.min():keep.max() + 1, cols.min():cols.max() + 1])
    print(f"  {name}: pitch {pitch:.2f}, pieces " + ", ".join(f"{p.shape[1]}x{p.shape[0]}" for p in out))
    return out


def _key(a: np.ndarray) -> np.ndarray:
    v = a.astype(np.int64)
    return np.where(v[..., 3] > 0, ((v[..., 0] >> 3) << 10 | (v[..., 1] >> 3) << 5 | (v[..., 2] >> 3)) + 1, 0)


def _cost(a: np.ndarray, axis: int) -> np.ndarray:
    """Per column (axis 1) or row (axis 0): how much of it is a one-pixel line, which doubling
    would thicken and dropping would break; a little for any edge at all."""
    k = _key(a)
    if axis == 0:
        k = k.T
    pad = np.pad(k, ((0, 0), (1, 1)), constant_values=-1)
    thin = (pad[:, 1:-1] != pad[:, :-2]) & (pad[:, 1:-1] != pad[:, 2:]) & (k != 0)
    edge = (pad[:, 1:-1] != pad[:, :-2]) | (pad[:, 1:-1] != pad[:, 2:])
    return thin.sum(0) + 0.05 * edge.sum(0)


def fit(a: np.ndarray, tw: int, th: int) -> np.ndarray:
    """`a` at tw x th by dropping or doubling whole columns and rows: the ones where the sprite
    changes least (no one-pixel line in them). Never resampled."""
    for axis, target in ((1, tw), (0, th)) * 3:
        # (a second and third pass where one could not reach the size: no two lines that touch
        # go in one pass, so a piece read at more than twice its size needs another; phase 3)
        n = a.shape[axis]
        d = target - n
        if d == 0:
            continue
        cost = _cost(a, axis)
        # The cheapest lines first, anywhere (a flat stretch gives more than a detailed one),
        # but never two that touch, and the outermost lines stay.
        picks = []
        for k in sorted(range(1, n - 1), key=lambda q: (cost[q], abs(q - n / 2))):
            if len(picks) == abs(d):
                break
            if all(abs(k - q) > 1 for q in picks):
                picks.append(k)
        picks.sort()
        if d > 0:
            a = np.insert(a, picks, np.take(a, picks, axis=axis), axis=axis)
        else:
            a = np.delete(a, picks, axis=axis)
    return a


def is_screen(a: np.ndarray) -> np.ndarray:
    v = a.astype(int)
    # (also the screen's soft edge: anything clearly magenta)
    return (a[..., 3] > 0) & (v[..., 0] - v[..., 1] > 55) & (v[..., 2] - v[..., 1] > 55)


def finish(a: np.ndarray) -> np.ndarray:
    """The palette, alpha 0 or 255, and the one-pixel ink outline (every solid pixel that touches
    the outside is ink)."""
    a = a.copy()
    solid = a[..., 3] > 127
    solid = ndi.binary_opening(solid, structure=np.ones((2, 2), bool)) | (solid & ndi.binary_dilation(ndi.binary_opening(solid, structure=np.ones((2, 2), bool))))
    rgb = snap(a[..., :3])
    pad = np.pad(solid, 1)
    inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
    rgb[solid & ~inner] = INK
    a[..., :3] = rgb
    a[..., 3] = np.where(solid, 255, 0)
    a[~solid] = 0
    return a


def piece(a: np.ndarray, tw: int, th: int, pad_to: tuple = None) -> tuple:
    """A cut piece as a finished sprite of tw x th (bottom centre kept), and its screen's mask."""
    scr = is_screen(a)
    a = a.copy()
    # (the screen keeps one flat marker colour through the fitting, so its edge stays where it is)
    a[scr, :3] = (255, 0, 255)
    b = fit(a, tw, th)
    scr = is_screen(b)
    # The screen as the largest magenta field, without stray pixels.
    lab, n = ndi.label(scr)
    if n:
        scr = lab == (1 + int(np.argmax(ndi.sum(scr, lab, range(1, n + 1)))))
    out = finish(b)
    return out, scr


def save(a: np.ndarray, rel: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(a, "RGBA").save(p, optimize=True)


# ------------------------------------------------------------------ what a screen shows

def _paint(a: np.ndarray, scr: np.ndarray, face) -> np.ndarray:
    """`face(x, y, w, h)` -> colour or None per screen pixel, in the screen's own box."""
    out = a.copy()
    ys, xs = np.where(scr)
    if len(ys) == 0:
        return out
    x0, y0, w, h = xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    for y, x in zip(ys, xs):
        out[y, x, :3] = face(x - x0, y - y0, w, h)
        out[y, x, 3] = 255
    return out


def face_grin(x, y, w, h):
    """The AI's face: a teal glow, two eyes, a smile."""
    cx = w // 2
    ey = h * 3 // 10
    if y in (ey, ey + 1) and x in (cx - w // 4 - 1, cx - w // 4, cx + w // 4 - 1, cx + w // 4):
        return C("#0E1B23")
    my = h * 6 // 10
    if (y == my + 1 and abs(x - cx + 0.5) < w * 0.22) or (y == my and w * 0.22 <= abs(x - cx + 0.5) < w * 0.22 + 1.5):
        return C("#0E1B23")
    return C("#A8F0FF") if y == 0 or x == 0 else (C("#12A5B0") if y >= h - 2 or x >= w - 1 else C("#2DE2C4"))


def face_pane(x, y, w, h):
    """A four-paned window on a blue boot screen."""
    cx, cy = w // 2, h // 2
    pw, ph = max(w // 4, 3), max(h // 4, 3)
    if abs(x - cx) <= pw and abs(y - cy) <= ph:
        if x == cx or y == cy:
            return C("#2458A6")
        return C("#DCE6EC") if (x < cx) == (y < cy) else C("#A8D8FF")
    if y == h - 3 and abs(x - cx) <= 2 and x % 2 == cx % 2:
        return C("#A8D8FF")
    return C("#4DA3FF") if y == 0 or x == 0 else C("#2458A6")


def face_fruit(x, y, w, h):
    """A pear under a menu strip, on pale grey."""
    if y <= 1:
        return C("#DCE6EC") if (x // 3) % 2 == 0 or y == 1 else C("#6A7182")
    cx, cy = w / 2.0, h * 0.62
    if ((x - cx) / (w * 0.14)) ** 2 + ((y - cy) / (h * 0.2)) ** 2 <= 1 or ((x - cx) / (w * 0.09)) ** 2 + ((y - cy + h * 0.2) / (h * 0.14)) ** 2 <= 1:
        return C("#A8B34A") if x <= cx else C("#4A5220")
    if abs(x - cx) < 1 and h * 0.2 <= y < h * 0.3:
        return C("#7A4E2D")
    return C("#C4C8CC")


def face_penguin(x, y, w, h):
    """A text console with a round bird."""
    bx, by = w * 0.74, h * 0.62
    if ((x - bx) / (w * 0.13)) ** 2 + ((y - by) / (h * 0.26)) ** 2 <= 1:
        if ((x - bx) / (w * 0.07)) ** 2 + ((y - by - h * 0.05) / (h * 0.17)) ** 2 <= 1:
            return C("#F4F1E8")
        return C("#2B3140")
    if y % 3 == 1 and 2 <= x < 2 + (w * (5 + (y * 7) % 4)) // 12 and y < h - 2:
        return C("#3C9A48") if (y // 3) % 3 else C("#9BE564")
    return C("#0E1B23")


def face_sus(x, y, w, h):
    """The suspicious monitor's browser: a red bar, a pale page, something pink on it."""
    if y <= 2:
        return C("#E5484D") if not (y == 1 and x >= w - 4) else C("#FF8A7A")
    if h * 0.35 <= y <= h * 0.75 and w * 0.55 <= x <= w * 0.9:
        return C("#FF8CC0")
    if y % 3 == 2 and 2 <= x < w * 0.5:
        return C("#6A7182")
    return C("#F4F1E8")


def face_hidden(x, y, w, h):
    """The same monitor a moment later: an innocent blue spreadsheet."""
    if y <= 1:
        return C("#2458A6")
    if x % 6 == 5 or y % 4 == 1:
        return C("#A8D8FF")
    return C("#DCE6EC") if not (x < 5) else C("#4DA3FF")


def face_off(x, y, w, h):
    return C("#15242D") if (x + y) < min(w, h) * 0.6 else C("#0E1B23")


def _lines(lit: bool, tint: str):
    """A terminal's text: dim rows when nobody is near, bright ones (and a cursor) when lit."""
    def face(x, y, w, h):
        row = y % 3 == 1 and 1 <= x < 1 + (w * (6 + (y * 5) % 5)) // 12 and y < h - 1
        if tint == "green":
            if row:
                return C("#9BE564") if lit else C("#22603A")
            return C("#16382B") if lit else C("#0E1B23")
        if row:
            return C("#FFFFFF") if lit else C("#2458A6")
        return C("#4DA3FF") if lit else C("#18305C")
    return face


def cracks(a: np.ndarray, scr: np.ndarray, stage: int) -> np.ndarray:
    """A hit stage: one crack (1), then three and a dead band across the screen (2)."""
    out = a.copy()
    ys, xs = np.where(scr)
    if len(ys) == 0 or stage == 0:
        return out
    x0, y0, w, h = xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    ink, lite = C("#14121C"), C("#FFFFFF")

    def line(pts):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = int(max(abs(bx - ax), abs(by - ay)) * max(w, h)) + 1
            for t in np.linspace(0, 1, n * 2):
                x, y = int(round(x0 + (ax + (bx - ax) * t) * (w - 1))), int(round(y0 + (ay + (by - ay) * t) * (h - 1)))
                if scr[y, x]:
                    out[y, x, :3] = ink
                    if x + 1 < out.shape[1] and scr[y, x + 1] and (x + y) % 3 == 0:
                        out[y, x + 1, :3] = lite
    line([(0.62, 0.0), (0.55, 0.28), (0.66, 0.45), (0.58, 0.7), (0.63, 1.0)])
    if stage >= 2:
        line([(0.0, 0.3), (0.2, 0.42), (0.38, 0.36), (0.55, 0.28)])
        line([(0.66, 0.45), (0.82, 0.5), (1.0, 0.72)])
        band = scr & (np.abs(np.arange(out.shape[0])[:, None] - (y0 + h * 0.52)) <= max(h * 0.08, 1.0))
        out[band, :3] = C("#0E1B23")
    return out


# ------------------------------------------------------------------ the generated props

# The game's frame (layout) -> style A's frame: 4/3, up to a multiple of 4.
COMPUTER = (56, 64)
BROKEN = (56, 32)
TERMINALS = {"terminal": (36, 72, "green"), "terminal-b": (32, 72, "blue"), "terminal-c": (40, 56, "green")}
VENDING = {"vending-snack": (48, 84), "vending-coffee": (44, 84), "vending-empty": (48, 84)}


def computers(sizes: dict) -> None:
    pcs = cut("computers", 4)
    faces = {"": face_grin, "-pane": face_pane, "-fruit": face_fruit, "-penguin": face_penguin}
    for kind, src in (("screen", pcs[0]), ("crt", pcs[1]), ("tower", pcs[2])):
        base, scr = piece(src, *COMPUTER)
        sizes[f"props/{kind}.png"] = [list(src.shape[1::-1]), list(COMPUTER)]
        variants = dict(faces)
        if kind == "screen":
            variants.update({"-sus": face_sus, "-hidden": face_hidden})
        for suffix, face in variants.items():
            shown = _paint(base, scr, face)
            for stage, tail in enumerate(("", "-hit1", "-hit2")):
                save(cracks(shown, scr, stage), f"props/{kind}{suffix}{tail}.png")
    heap, _ = piece(pcs[3], *BROKEN)
    sizes["props/screen-broken.png"] = [list(pcs[3].shape[1::-1]), list(BROKEN)]
    for kind in ("screen", "crt", "tower"):
        save(heap, f"props/{kind}-broken.png")


# Phase 3: a department's own computers and lore terminal (floors 5-7), one sheet each
# (src/computers-<look>.jpg: three computers and the broken heap on the department's own stand,
# and its low terminal), under props/<look>/ with the Helpdesk's names, sizes, faces, cracks and
# lit look (game/object_layer.gd looks there first on that department's floors). Style A shows
# only the low terminal (terminal-c), so that is the one a department has. Where each screen's
# middle lies goes to screens-looks.json for the room's light (art/stylea/room/light.py).
# (the departments are the sheets there are: src/computers-<look>.*; a terminal's text is blue
# unless named here)
LOOK_TINT = {"server": "green"}
BROKEN_LOOK = (56, 48)


def _one_screen(a: np.ndarray) -> np.ndarray:
    """A department's computer with a second, smaller screen (Marketing's tablet beside its monitor):
    the face goes on the largest; any other magenta field is a dark glass, not a violet glow."""
    scr = is_screen(a)
    lab, n = ndi.label(scr)
    if n < 2:
        return a
    big = 1 + int(np.argmax(ndi.sum(scr, lab, range(1, n + 1))))
    out = a.copy()
    out[scr & (lab != big), :3] = (30, 34, 48)
    return out


def _screen_mid(scr: np.ndarray) -> list:
    ys, xs = np.where(scr)
    return [int(xs.mean()), int(ys.mean())] if len(xs) else [28, 14]


def _plain_chin(a: np.ndarray, scr: np.ndarray) -> np.ndarray:
    """The departments' all-in-ones come with a maker's mark on the chin under the screen (AGENTS.md: no
    logos): the chin's darker pixels inside its outline take the chin's own colour."""
    out = a.copy()
    ys, xs = np.where(scr)
    if len(ys) == 0:
        return out
    y0, x0, x1 = ys.max() + 2, xs.min() + 2, xs.max() - 1
    band = out[y0:y0 + 6, x0:x1]
    solid = band[..., 3] > 0
    lum = band[..., :3].astype(int).sum(-1)
    if not solid.any():
        return out
    chin = np.median(band[solid][:, :3], axis=0).astype(np.uint8)
    dark = solid & (lum < int(chin.astype(int).sum()) - 90)
    # (only a mark inside the chin: light two pixels left and right of it; an outline running
    # along the chin's edge has its own dark beside it and stays)
    light = solid & ~dark
    side = np.zeros_like(dark)
    side[:, 2:-2] = light[:, :-4] & light[:, 4:]
    band[dark & side, :3] = chin
    return out


def computers_look(sizes: dict) -> None:
    faces = {"": face_grin, "-pane": face_pane, "-fruit": face_fruit, "-penguin": face_penguin}
    strength = {"": ("cyan", 1.0), "-pane": ("cyan", 1.0), "-fruit": ("cyan", 0.8), "-penguin": ("cyan", 0.7),
                # (floor 4's gate round 2: the white-and-red browser face threw an amber pool,
                # olive on a teal floor; a department's pools are cool)
                "-sus": ("cyan", 0.6), "-hidden": ("cyan", 1.0)}
    screens = {}
    for look in sorted({p.stem.split("-", 1)[1] for p in SRC.glob("computers-*.*")}):
        try:
            pcs = cut(f"computers-{look}", 5)
        except SystemExit as e:
            print(f"  skipped computers-{look}: {e}")
            continue
        # (left to right: the three computers, the broken heap, the terminal)
        for kind, src in (("screen", pcs[0]), ("crt", pcs[1]), ("tower", pcs[2])):
            src = _one_screen(src)
            base, scr = piece(src, *COMPUTER)
            if kind == "crt":
                base = _plain_chin(base, scr)
            sizes[f"props/{look}/{kind}.png"] = [list(src.shape[1::-1]), list(COMPUTER)]
            variants = dict(faces)
            if kind == "screen":
                variants.update({"-sus": face_sus, "-hidden": face_hidden})
            mid = _screen_mid(scr)
            for suffix, face in variants.items():
                shown = _paint(base, scr, face)
                for stage, tail in enumerate(("", "-hit1", "-hit2")):
                    save(cracks(shown, scr, stage), f"props/{look}/{kind}{suffix}{tail}.png")
                hue, k = strength[suffix]
                screens[f"props/{look}/{kind}{suffix}.png"] = [mid + [hue, k]]
        # (a department's heap stays on its whole stand: taller than the Helpdesk's cart top)
        heap, _ = piece(pcs[3], *BROKEN_LOOK)
        for kind in ("screen", "crt", "tower"):
            save(heap, f"props/{look}/{kind}-broken.png")
        tw, th, _ = TERMINALS["terminal-c"]
        base, scr = piece(pcs[4], tw, th)
        sizes[f"props/{look}/terminal-c.png"] = [list(pcs[4].shape[1::-1]), [tw, th]]
        save(_paint(base, scr, _lines(False, LOOK_TINT.get(look, "blue"))), f"props/{look}/terminal-c.png")
        save(_paint(base, scr, _lines(True, LOOK_TINT.get(look, "blue"))), f"props/{look}/terminal-c-lit.png")
        screens[f"props/{look}/terminal-c.png"] = [_screen_mid(scr) + ["cyan", 0.7]]
    if screens:
        (HERE / "screens-looks.json").write_text(json.dumps(screens, indent=0) + "\n")


def terminals(sizes: dict) -> None:
    pcs = cut("terminals", 3)
    for (name, (tw, th, tint)), src in zip(TERMINALS.items(), pcs):
        base, scr = piece(src, tw, th)
        sizes[f"props/{name}.png"] = [list(src.shape[1::-1]), [tw, th]]
        save(_paint(base, scr, _lines(False, tint)), f"props/{name}.png")
        save(_paint(base, scr, _lines(True, tint)), f"props/{name}-lit.png")


def vending(sizes: dict) -> None:
    pcs = cut("vending", 3)
    for (name, (tw, th)), src in zip(VENDING.items(), pcs):
        lit, _ = piece(src, tw, th)
        sizes[f"props/{name}.png"] = [list(src.shape[1::-1]), [tw, th]]
        if name == "vending-empty":
            save(lit, f"props/{name}.png")
            continue
        # Lit is the machine as drawn; unlit, everything inside the outline is a step dimmer.
        dim = lit.copy()
        inside = (lit[..., 3] > 0) & ~((np.abs(lit[..., :3].astype(int) - INK).sum(-1)) < 12)
        dim[inside, :3] = snap((lit[..., :3].astype(np.float64) * 0.72).astype(np.uint8))[inside]
        save(lit, f"props/{name}-lit.png")
        save(dim, f"props/{name}.png")


# The title picture's layout on the 640 x 360 grid, measured on src/title.jpg.
T_FOOT = 100                       # where the wall meets the floor
T_DOOR = (293, 38, 347, 100)       # the doorway: left, top, right, bottom (inside the frame)
T_TILE = (32, 28)
T_SMOOTH = 34                      # colour step (summed over r, g, b) under which two pixels are one surface
T_BEAM = 212                       # how far down the floor the door's light reaches
T_SCREENS = [(113, 80, "cyan"), (190, 80, "amber"), (405, 80, "cyan"), (510, 80, "amber")]
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float64) / 16.0


def title() -> None:
    """The title scene: the furniture as generated (src/title.jpg on the 640 x 360 grid and the
    palette); the wall, the floor, the doorway, its beam and the screens' light painted in code
    in flat steps, so nothing is speckled, banded or stained."""
    rgb = np.asarray(Image.fromarray(source("title")).filter(ImageFilter.MedianFilter(3)))
    k = 640 / rgb.shape[1]
    xs = np.clip(((np.arange(640) + 0.5) / k).astype(int), 0, rgb.shape[1] - 1)
    ys = np.clip(((np.arange(360) + 0.5) / k).astype(int), 0, rgb.shape[0] - 1)
    src = rgb[ys][:, xs].astype(np.int32)
    # What is furniture: what the room's air cannot reach. On the picture as delivered, the air
    # is everything smooth (wall, glow, floor tile, the stain under a lamp) and the tiles' teal
    # joints; it is flooded in from the picture's edge. What stays dry is a thing: its edges stop
    # the air, and its own flat faces lie inside them.
    full = rgb.astype(np.int32)
    r, g, b = full[..., 0], full[..., 1], full[..., 2]
    lum = (r * 3 + g * 6 + b) // 10
    step = np.zeros(lum.shape, np.int32)
    for ax in (0, 1):
        d = np.abs(np.diff(full, axis=ax)).sum(-1)
        pad = [(0, 0), (0, 0)]
        pad[ax] = (0, 1)
        step = np.maximum(step, np.pad(d, pad))
        pad[ax] = (1, 0)
        step = np.maximum(step, np.pad(d, pad))
    joint = (b - r > 12) & (lum < 62)
    barrier = ~((step < T_SMOOTH) | joint)
    barrier = ndi.binary_dilation(barrier, iterations=1) & ~joint
    lab, _ = ndi.label(~barrier)
    wet = np.zeros(lab.max() + 1, bool)
    for edge in (lab[0], lab[-1], lab[:, 0], lab[:, -1]):
        wet[np.unique(edge)] = True
    wet[0] = False
    dry = ~wet[lab]
    dry = ndi.binary_closing(dry, iterations=3)
    fy = int(T_FOOT / k)
    # Only in the band where the furniture stands; a tile closed in by chair legs is no thing.
    dry[: int(40 / k)] = False
    dry[int(150 / k):] = False
    pieces, n = ndi.label(dry)
    area = ndi.sum(dry, pieces, range(1, n + 1))
    for i, sl in enumerate(ndi.find_objects(pieces)):
        if area[i] < 500 or sl[0].start > fy + int(34 / k):
            dry[pieces == i + 1] = False
    fur = ndi.binary_fill_holes(dry)[ys][:, xs]
    # (the doorway is painted: nothing of it is furniture)
    fur[T_DOOR[1] - 8:T_DOOR[3] + 3, T_DOOR[0] - 8:T_DOOR[2] + 8] = False
    yy, xx = np.mgrid[0:360, 0:640]
    # (nor is the beam, and nor the warm stain a lamp left on the floor under a chair)
    mid = (T_DOOR[0] + T_DOOR[2]) / 2
    fur &= ~((yy >= T_FOOT - 2) & (np.abs(xx + 0.5 - mid) < (T_DOOR[2] - T_DOOR[0]) / 2 + 8 + (yy - T_FOOT) * 78.0 / (T_BEAM - T_FOOT)))
    sr, sg, sb = src[..., 0], src[..., 1], src[..., 2]
    slum = (sr * 3 + sg * 6 + sb) // 10
    fur &= ~((yy >= T_FOOT + 22) & (sr - sb > 1) & (slum > 28) & (slum < 116))
    fur = ndi.binary_opening(fur, structure=np.ones((2, 2), bool))

    out = np.zeros((360, 640, 3), np.uint8)
    # The wall: three flat bands and a skirting.
    for y0, y1, col in ((0, 26, "#1E2230"), (26, 90, "#3A3F4E"), (90, T_FOOT - 3, "#2B3140"), (T_FOOT - 3, T_FOOT, "#14121C")):
        out[y0:y1] = C(col)
    # The floor: the room kit's tile (a flat tile, a light top-left edge, a dark joint), every other one a step darker.
    for y in range(T_FOOT, 360):
        for x in range(640):
            tx, ty = x // T_TILE[0], (y - T_FOOT) // T_TILE[1]
            ix, iy = x % T_TILE[0], (y - T_FOOT) % T_TILE[1]
            dark = (tx + ty) % 2 == 1
            if ix == T_TILE[0] - 1 or iy == T_TILE[1] - 1:
                c = "#15242D"
            elif (ix == 0 or iy == 0) and not dark:
                c = "#2D4A54"
            else:
                c = "#213845" if dark else "#284350"
            out[y, x] = C(c)
    # The screens' light: on the wall behind a lit monitor and on the floor under its desk, two steps.
    glow = {"cyan": ("#2D4A54", "#315E70"), "amber": ("#5F564C", "#6C5949")}
    for cx, cy, hue in T_SCREENS:
        for rx, ry, col in ((26, 20, glow[hue][0]), (16, 12, glow[hue][1])):
            m = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0) & (yy < T_FOOT - 4)
            out[m] = C(col)
        if hue == "cyan":
            m = (((xx - cx) / 24.0) ** 2 + ((yy - 118) / 7.0) ** 2 <= 1.0) & (out == np.array(C("#284350"))).all(-1)
            out[m] = C("#2D4A54")
    # The doorway: a slate frame, the server room behind it in four violet steps, a few lights.
    x0, y0, x1, y1 = T_DOOR
    out[y0 - 4:y1, x0 - 4:x1 + 4] = C("#14121C")
    out[y0 - 3:y1, x0 - 3:x1 + 3] = C("#56607A")
    out[y0 - 3:y0 - 2, x0 - 3:x1 + 3] = C("#6A7182")
    out[y0 - 1:y1, x0 - 1:x1 + 1] = C("#14121C")
    h = y1 - y0
    for f0, f1, col in ((0.0, 0.42, "#24163F"), (0.42, 0.66, "#3F2578"), (0.66, 0.86, "#6B3FD8"), (0.86, 1.0, "#B14DFF")):
        out[y0 + int(h * f0):y0 + int(h * f1), x0:x1] = C(col)
    for rx in (x0 + 4, x0 + 30):
        for ry in range(y0 + 4, y0 + 24, 7):
            out[ry:ry + 5, rx:rx + 20] = C("#3F2578")
            out[ry + 1, rx + 2] = C("#2DE2C4")
            out[ry + 3, rx + 5] = C("#B14DFF")
    out[y0:y0 + int(h * 0.66), (x0 + x1) // 2] = C("#14121C")
    # Its beam on the floor: a trapezoid in three violet steps; the tiles' joints show through
    # darker; an ordered dither only along its edges and where it ends.
    steps = ("#6B3FD8", "#3F2578", "#24163F")
    for y in range(T_FOOT, T_BEAM):
        t = (y - T_FOOT) / (T_BEAM - T_FOOT)
        half = (x1 - x0) / 2 + 2 + t * 78
        mid = (x0 + x1) / 2
        for x in range(int(mid - half) - 1, int(mid + half) + 2):
            edge = half - abs(x + 0.5 - mid)
            if edge < 0:
                continue
            thr = BAYER[y % 4, x % 4]
            if edge < 4 and thr > edge / 4.0:
                continue
            if t > 0.86 and thr < (t - 0.86) / 0.14:
                continue
            level = 0 if t < 0.3 else (1 if t < 0.64 else 2)
            # (between two steps: four rows of the ordered pattern)
            for cut, lv in ((0.3, 0), (0.64, 1)):
                if cut - 0.035 < t < cut + 0.035:
                    level = lv if thr > (t - cut + 0.035) / 0.07 else lv + 1
            joint = (x % T_TILE[0] == T_TILE[0] - 1) or ((y - T_FOOT) % T_TILE[1] == T_TILE[1] - 1)
            out[y, x] = C(steps[min(level + (1 if joint else 0), 2)])
    # The furniture, as generated.
    gen = snap(np.clip(src * 0.82, 0, 255).astype(np.uint8))
    # (what the palette turned warm and dull under a chair is the lamp's stain, not the chair)
    gi = gen.astype(np.int32)
    fur &= ~((yy >= T_FOOT + 22) & (gi[..., 0] - gi[..., 2] > 10) & (gi.sum(-1) < 330))
    fur = ndi.binary_opening(fur, structure=np.ones((2, 2), bool))
    out[fur] = gen[fur]
    (OUT / "title").mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(OUT / "title" / "title.png", optimize=True)
    if "--check" in sys.argv:
        CHECK.mkdir(exist_ok=True)
        Image.fromarray(np.where(fur[..., None], gen, 0).astype(np.uint8)).save(CHECK / "title-furniture.png")


def verify() -> int:
    """Every picture of ours: width and height multiples of 4, alpha 0 or 255, palette colours only."""
    pal = {tuple(int(v) for v in c) for c in PAL}
    bad = 0
    n = 0
    for d in ("props", "projectiles", "fx", "hud", "title"):
        # (phase 3: and a department's own props, props/<look>/)
        for p in sorted((OUT / d).glob("*.png")) + sorted((OUT / d).glob("*/*.png")):
            n += 1
            a = np.asarray(Image.open(p).convert("RGBA"))
            why = []
            if a.shape[0] % 4 or a.shape[1] % 4:
                why.append(f"size {a.shape[1]}x{a.shape[0]}")
            if not np.isin(a[..., 3], (0, 255)).all():
                why.append("alpha")
            cols = {tuple(int(v) for v in c) for c in np.unique(a[a[..., 3] > 0][:, :3], axis=0)}
            if cols - pal:
                why.append(f"{len(cols - pal)} colours off the palette")
            if why:
                bad += 1
                print(f"  NOT OK {p.relative_to(OUT)}: " + ", ".join(why))
    print(f"verify: {n} pictures, {bad} not ok")
    return bad


def main() -> None:
    sizes = {}
    draw.main()
    for step in (computers, terminals, vending, computers_look):
        try:
            step(sizes)
        except SystemExit as e:
            print(f"  skipped {step.__name__}: {e}")
    # (the title picture is built from the room kit now: art/stylea/room/title.py)
    (HERE / "sizes.json").write_text(json.dumps({
        "_doc": "Written by build.py: per generated prop the piece as read on the sheet's grid (w, h) and the footprint it was brought to by dropping or doubling whole rows and columns.",
        "fitted": sizes}, indent=1) + "\n")
    if "--check" in sys.argv:
        CHECK.mkdir(exist_ok=True)
        (CHECK / ".gdignore").touch()
        for d in ("props", "projectiles", "fx", "hud"):
            ims = [Image.open(p).convert("RGBA") for p in sorted((OUT / d).glob("*.png"))]
            W, x, y, rowh = 1800, 4, 4, 0
            bg = Image.new("RGBA", (W, 9000), (33, 56, 69, 255))
            for im in ims:
                im = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
                if x + im.width > W:
                    x, y, rowh = 4, y + rowh + 6, 0
                bg.alpha_composite(im, (x, y))
                x += im.width + 6
                rowh = max(rowh, im.height)
            bg.crop((0, 0, W, y + rowh + 4)).save(CHECK / f"{d}.png")
    if verify():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
