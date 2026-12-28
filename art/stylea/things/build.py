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
    for axis, target in ((1, tw), (0, th)):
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


def title() -> None:
    rgb = np.asarray(Image.fromarray(source("title")).filter(ImageFilter.MedianFilter(3)))
    k = 640 / rgb.shape[1]
    xs = np.clip(((np.arange(640) + 0.5) / k).astype(int), 0, rgb.shape[1] - 1)
    ys = np.clip(((np.arange(360) + 0.5) / k).astype(int), 0, rgb.shape[0] - 1)
    # A night scene behind a logo and a menu: a quarter darker than delivered, then the palette.
    # Only a light ordered dither (1.5 steps): at 4 the flat wall and every tile came out speckled.
    small = snap(np.clip(rgb[ys][:, xs].astype(np.float64) * 0.75, 0, 255).astype(np.uint8), 1.5)
    (OUT / "title").mkdir(parents=True, exist_ok=True)
    Image.fromarray(small).save(OUT / "title" / "title.png", optimize=True)


def verify() -> int:
    """Every picture of ours: width and height multiples of 4, alpha 0 or 255, palette colours only."""
    pal = {tuple(int(v) for v in c) for c in PAL}
    bad = 0
    n = 0
    for d in ("props", "projectiles", "fx", "hud", "title"):
        for p in sorted((OUT / d).glob("*.png")):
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
    for step in (computers, terminals, vending):
        try:
            step(sizes)
        except SystemExit as e:
            print(f"  skipped {step.__name__}: {e}")
    title()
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
