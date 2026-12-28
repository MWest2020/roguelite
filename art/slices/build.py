#!/usr/bin/env python3
"""Builds the art of the two style slices from the pictures in src/ (README.md, PROVENANCE.md).

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/slices/build.py [a|b] [--check]

Style A (pixel art): the room of style frame A without its figures, brought to a 640x360 grid and
a fixed palette; every figure from one generated pixel sheet (three facings, seven poses), read
on the sheet's own pixel grid, snapped to the palette.
Style B (illustrated): the room of style frame B without its figures, as painted; the parts of it
that stand in front of the floor as an overlay; every figure from four generated sheets (walk and
actions, seen from the front and from the back), drawn frame by frame.
Both rooms: where one can walk is a polygon on the picture; the Core's obstacles are made from it.
`--check` also writes contact sheets and room overlays to themes/b_helpdesk/slice/check/ (not in git).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SRC = HERE / "src"
OUT = ROOT / "themes" / "b_helpdesk" / "slice"
CHECK = OUT / "check"
# RoomLayout.INNER: the room inside the walls, world units.
INNER = (24, 68, 912, 448)
CELL = 16
FIGURES = ["hero", "klant", "stagiair", "pm"]


# ---------------------------------------------------------------- shared

def load(name: str) -> np.ndarray:
    for ext in ("jpg", "png", "jpeg", "webp"):
        p = SRC / f"{name}.{ext}"
        if p.exists():
            return np.asarray(Image.open(p).convert("RGB"))
    raise SystemExit(f"missing art/slices/src/{name}.*")


def matte(rgb: np.ndarray) -> np.ndarray:
    """The flat green ground of a sheet keyed out: RGBA float (0-1), green spill taken off."""
    a = rgb.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    spill = g - np.maximum(r, b)
    alpha = 1.0 - np.clip((spill - 30.0) / 60.0, 0.0, 1.0)
    near = ndi.binary_dilation(alpha < 0.5, iterations=3)
    g2 = np.where(near & (spill > 0), np.maximum(r, b), g)
    return np.dstack([r, g2, b, alpha * 255.0]) / 255.0


def pieces(alpha: np.ndarray, want: int, rows: int = 1, cuts: list | None = None) -> list[np.ndarray]:
    """The figures of a sheet as masks, in reading order. Loose bits (a tentacle tip, a ticket in
    the air) go to the nearest figure. `cuts`: lines [x0, y0, x1, y1] that part two figures that
    touch."""
    solid = alpha > 0.5
    if cuts:
        img = Image.fromarray((solid * 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        for c in cuts:
            d.line(c, fill=0, width=3)
        solid = np.asarray(img) > 0
    lab, n = ndi.label(solid)
    if n == 0:
        raise SystemExit("an empty sheet")
    area = ndi.sum(solid, lab, range(1, n + 1))
    boxes = ndi.find_objects(lab)
    order = np.argsort(-area)
    mains = [int(i) for i in order[:want] if area[i] > 0.12 * area[order[0]]]
    if len(mains) != want:
        raise SystemExit(f"{len(mains)} figures found, {want} wanted (give cuts)")
    masks = {i: lab == i + 1 for i in mains}
    centre = {i: ((boxes[i][1].start + boxes[i][1].stop) / 2, (boxes[i][0].start + boxes[i][0].stop) / 2) for i in mains}
    for i in order[want:]:
        i = int(i)
        if area[i] < 6:
            continue
        cx = (boxes[i][1].start + boxes[i][1].stop) / 2
        cy = (boxes[i][0].start + boxes[i][0].stop) / 2
        best = min(mains, key=lambda m: _gap(boxes[i], boxes[m]))
        if _gap(boxes[i], boxes[best]) < 28:
            masks[best] |= lab == i + 1
    h = alpha.shape[0]

    def key(i: int) -> tuple:
        return (int(centre[i][1] * rows / h), centre[i][0])
    return [masks[i] for i in sorted(mains, key=key)]


def _gap(a: tuple, b: tuple) -> float:
    dx = max(a[1].start - b[1].stop, b[1].start - a[1].stop, 0)
    dy = max(a[0].start - b[0].stop, b[0].start - a[0].stop, 0)
    return float(np.hypot(dx, dy))


def bbox(mask: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.where(mask)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def in_polygon(poly: list, size: tuple[int, int]) -> np.ndarray:
    img = Image.new("L", size, 0)
    ImageDraw.Draw(img).polygon([tuple(p) for p in poly], fill=255)
    return np.asarray(img) > 0


def obstacles(walk: np.ndarray, origin: tuple, u: tuple, v: tuple) -> list[dict]:
    """The Core's obstacles for a painted room: every CELL x CELL cell of the room whose centre does
    not fall on the walkable part of the picture, joined into rectangles. `origin`, `u`, `v`: where
    the room's corner lies on the picture and what one world unit right and down is there."""
    nx, ny = INNER[2] // CELL, INNER[3] // CELL
    blocked = np.zeros((ny, nx), bool)
    for j in range(ny):
        for i in range(nx):
            wx, wy = (i + 0.5) * CELL, (j + 0.5) * CELL
            x = origin[0] + wx * u[0] + wy * v[0]
            y = origin[1] + wx * u[1] + wy * v[1]
            xi, yi = int(round(x)), int(round(y))
            blocked[j, i] = not (0 <= xi < walk.shape[1] and 0 <= yi < walk.shape[0] and walk[yi, xi])
    rects = []
    done = np.zeros_like(blocked)
    for j in range(ny):
        for i in range(nx):
            if not blocked[j, i] or done[j, i]:
                continue
            w = 1
            while i + w < nx and blocked[j, i + w] and not done[j, i + w]:
                w += 1
            h = 1
            while j + h < ny and blocked[j + h, i:i + w].all() and not done[j + h, i:i + w].any():
                h += 1
            done[j:j + h, i:i + w] = True
            rects.append({"rect": [INNER[0] + i * CELL, INNER[1] + j * CELL, w * CELL, h * CELL], "blocksShots": True})
    return rects


def to_world(p: tuple, origin: tuple, u: tuple, v: tuple) -> list[int]:
    m = np.array([[u[0], v[0]], [u[1], v[1]]], float)
    w = np.linalg.solve(m, np.array([p[0] - origin[0], p[1] - origin[1]], float))
    return [int(round(INNER[0] + w[0])), int(round(INNER[1] + w[1]))]


def room_check(name: str, rgb: np.ndarray, walk: np.ndarray, rects: list, origin: tuple, u: tuple, v: tuple) -> None:
    CHECK.mkdir(parents=True, exist_ok=True)
    (CHECK / ".gdignore").touch()
    img = Image.fromarray(rgb).convert("RGBA")
    tint = np.zeros((*walk.shape, 4), np.uint8)
    tint[walk] = (80, 255, 120, 70)
    img.alpha_composite(Image.fromarray(tint))
    d = ImageDraw.Draw(img)

    def p(wx: float, wy: float) -> tuple:
        wx -= INNER[0]
        wy -= INNER[1]
        return (origin[0] + wx * u[0] + wy * v[0], origin[1] + wx * u[1] + wy * v[1])
    for r in rects:
        x, y, w, h = r["rect"]
        d.polygon([p(x, y), p(x + w, y), p(x + w, y + h), p(x, y + h)], outline=(255, 60, 60, 255))
    x, y, w, h = INNER
    d.polygon([p(x, y), p(x + w, y), p(x + w, y + h), p(x, y + h)], outline=(255, 255, 0, 255))
    c = p(480, 292)
    d.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=(255, 255, 255, 255))
    img.save(CHECK / f"{name}.png")


def light_map(rgb: np.ndarray) -> Image.Image:
    """What the painted light does to someone who stands there: the room blurred, small, against
    its own average (128 is 'as painted', brighter and warmer above it)."""
    small = Image.fromarray(rgb).resize((96, 54), Image.BOX).filter(ImageFilter.GaussianBlur(2.5))
    a = np.asarray(small).astype(np.float32)
    lum = a.mean()
    t = np.clip(a / lum, 0.45, 1.9)
    return Image.fromarray(np.clip(t * 128.0, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- style B

B_SIZE = (960, 540)
# The room picture is 1344 x 756; these are measured on it. One world unit right is `B_U` there,
# one unit down `B_V` (the floor tiles' two directions); B_ORIGIN is the room's far corner.
B_ORIGIN = (319.0, 14.3)
B_U = (1.4025, 0.607)
B_V = (-1.4025, 0.607)
# Where feet can stand: the floor one sees, and up to 30 px behind the cubicles in front.
B_WALK = [(135, 172), (312, 192), (356, 198), (382, 198), (432, 176), (498, 170), (525, 224), (560, 254), (615, 266),
          (662, 286), (750, 284), (800, 298), (905, 324), (960, 328), (1020, 334), (1101, 374), (1300, 454), (1300, 520),
          (975, 385), (842, 455), (815, 470), (815, 650), (770, 655), (690, 698), (600, 660), (596, 675), (480, 622),
          (475, 600), (475, 440), (440, 430), (283, 360), (250, 340), (185, 305), (185, 240), (135, 232)]
# What stands between the floor and the camera (drawn over the figures): the cubicles left, right
# and at the bottom, and the lamp top left.
B_FRONT = [
    [(282, 324), (444, 396), (449, 524), (449, 756), (0, 756), (0, 458), (127, 400)],
    [(836, 420), (975, 349), (1344, 503), (1344, 756), (838, 756)],
    [(594, 616), (690, 659), (771, 614), (771, 756), (594, 756)],
    [(122, 64), (150, 36), (274, 26), (280, 54), (152, 102), (124, 96)],
]
B_EXIT = (852, 318)
B_ENTRY = (640, 430)
# A figure's standing height on the 960 x 540 screen, and how much finer its texture is.
B_HEIGHT = {"hero": 142, "klant": 132, "stagiair": 144, "pm": 150}
B_TEX = 1.5
# Sheets: six walk frames and six action frames per facing (f: seen from the front, walking to the
# lower right; b: seen from the back, walking to the upper right). CUTS part figures that touch.
B_CUTS: dict[str, list] = {
    # The hero's fifth action frame (not used) touches the fourth and the sixth.
    "b-hero-act-f": [[900, 100, 900, 385, 952, 478, 935, 495, 878, 518, 878, 560, 905, 600, 905, 700],
                     [1074, 100, 1074, 250, 1086, 300, 1092, 400, 1098, 560, 1090, 640]],
}
B_CLIPS = {
    "hero": {"idle": [6], "walk": [0, 1, 2, 3, 4, 5], "wind": [7], "strike": [7, 8, 9, 9], "hit": [11], "freed": [11]},
    "enemy": {"idle": [6], "walk": [0, 1, 2, 3, 4, 5], "wind": [7], "strike": [8, 9], "hit": [10], "freed": [11]},
}


def b_frames(name: str, want: int = 6) -> list[Image.Image]:
    rgba = matte(load(name))
    out = []
    try:
        masks = pieces(rgba[..., 3], want, 1, B_CUTS.get(name))
    except SystemExit as e:
        raise SystemExit(f"{name}: {e}")
    for m in masks:
        x0, y0, x1, y1 = bbox(m)
        cut = rgba[y0:y1, x0:x1].copy()
        cut[..., 3] *= ndi.binary_dilation(m[y0:y1, x0:x1], iterations=1)
        out.append(Image.fromarray((np.clip(cut, 0, 1) * 255).astype(np.uint8), "RGBA"))
    return out


def b_anchor(img: Image.Image, walk: bool) -> float:
    """Where the figure's weight is, across: above the hips for a walk (the legs move under a body
    that stays), between the feet otherwise."""
    a = np.asarray(img)[..., 3] > 128
    h = a.shape[0]
    part = a[: int(h * 0.45)] if walk else a[int(h * 0.9):]
    xs = np.where(part.any(0))[0] if not walk else None
    if walk:
        cols = part.sum(0).astype(float)
        return float((cols * np.arange(len(cols))).sum() / max(cols.sum(), 1.0))
    return float((xs.min() + xs.max() + 1) / 2.0) if len(xs) else a.shape[1] / 2.0


def build_b(check: bool) -> None:
    out = OUT / "b"
    out.mkdir(parents=True, exist_ok=True)
    room = load("room-b")
    Image.fromarray(room).save(out / "room.jpg", quality=90)
    size = (room.shape[1], room.shape[0])
    walk = in_polygon(B_WALK, size)
    # The overlay: the picture itself where a cubicle stands in front. Along a polygon's edge only
    # what is lighter than the carpet (the partition's top), so no floor is drawn over a shoe.
    lum = room.astype(np.float32).mean(2)
    front = np.zeros(size[::-1], bool)
    for poly in B_FRONT:
        m = in_polygon(poly, size)
        deep = ndi.binary_erosion(m, iterations=9)
        front |= deep | (m & (lum > 92))
    front = ndi.binary_opening(front, iterations=1)
    soft = ndi.gaussian_filter(front.astype(np.float32), 0.7)
    # (a mask only: the slice draws the room's own picture through it)
    Image.fromarray((np.clip(soft * 1.6, 0, 1) * 255).astype(np.uint8), "L").save(out / "front.png", optimize=True)
    light_map(room).save(out / "light.png")
    rects = obstacles(walk, B_ORIGIN, B_U, B_V)
    k = B_SIZE[0] / size[0]
    look = {
        "_doc": "Style B (art/slices/build.py writes this file). `origin`, `u`, `v`: a world point (x, y) lies at origin + (x - 24) * u + (y - 68) * v on the 960 x 540 screen. `exit`: the door that leads on once the room is clear (world point, radius). `figures`: per figure the sheet's cell, the foot point in it, the frames per row, the facings and the frames of every clip.",
        "size": list(B_SIZE), "room": "room.jpg", "front": "front.png", "light": "light.png",
        "origin": [round(B_ORIGIN[0] * k, 3), round(B_ORIGIN[1] * k, 3)],
        "u": [round(B_U[0] * k, 5), round(B_U[1] * k, 5)], "v": [round(B_V[0] * k, 5), round(B_V[1] * k, 5)],
        "exit": to_world(B_EXIT, B_ORIGIN, B_U, B_V) + [52], "entry": to_world(B_ENTRY, B_ORIGIN, B_U, B_V),
        "template": {"id": "slice_office_b", "fixed": True, "obstacles": rects},
        "figures": {},
    }
    if check:
        room_check("room-b", room, walk, rects, B_ORIGIN, B_U, B_V)
    for fig in FIGURES:
        look["figures"][fig] = b_figure(fig, out, check)
    (out / "look.json").write_text(json.dumps(look, indent=1) + "\n")
    print(f"style B: {len(rects)} obstacles")


def b_figure(fig: str, out: pathlib.Path, check: bool) -> dict:
    target = B_HEIGHT[fig] * B_TEX
    sets = {}
    for facing in ("f", "b"):
        frames = []
        for kind in ("walk", "act"):
            try:
                got = b_frames(f"b-{fig}-{kind}-{facing}")
            except SystemExit as e:
                if facing == "b":
                    print(f"  b-{fig}-{kind}-{facing}: {e}")
                    frames = []
                    break
                raise
            # One scale per sheet: a walk by its middle frame's height, the actions by the idle's.
            hs = sorted(f.height for f in got)
            ref = hs[len(hs) // 2] if kind == "walk" else got[0].height
            s = target / ref
            for f in got:
                img = f.resize((max(1, round(f.width * s)), max(1, round(f.height * s))), Image.LANCZOS)
                frames.append((img, b_anchor(img, kind == "walk")))
        if frames:
            sets[facing] = frames
    left = max(max(a for _, a in fr) for fr in sets.values())
    right = max(max(i.width - a for i, a in fr) for fr in sets.values())
    half = int(np.ceil(max(left, right))) + 4
    top = max(max(i.height for i, _ in fr) for fr in sets.values()) + 6
    cell = (half * 2, top + 6)
    foot = (half, top)
    glow_any = False
    for facing, frames in sets.items():
        sheet = Image.new("RGBA", (cell[0] * 6, cell[1] * 2), (0, 0, 0, 0))
        for n, (img, ax) in enumerate(frames):
            at = ((n % 6) * cell[0] + foot[0] - round(ax), (n // 6) * cell[1] + foot[1] - img.height)
            sheet.alpha_composite(img, at)
        sheet.save(out / f"{fig}_{facing}.png", optimize=True)
        if fig != "hero":
            # What glows (the eyes, the glitch): the same sheet, only the bright cyan, a little blurred.
            a = np.asarray(sheet).astype(np.float32)
            r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
            m = ((b > 185) & (g > 170) & (b - r > 55) & (al > 128)).astype(np.float32)
            # (not the freed frame: nobody glows there)
            m[cell[1]:, cell[0] * 5:] = 0.0
            m = np.clip(ndi.gaussian_filter(m, 3.0) * 2.2, 0, 1)
            glow = np.zeros_like(a)
            glow[..., 0], glow[..., 1], glow[..., 2], glow[..., 3] = 120, 245, 255, m * 255
            Image.fromarray(glow.astype(np.uint8), "RGBA").save(out / f"{fig}_{facing}_glow.png", optimize=True)
            glow_any = True
        if check:
            CHECK.mkdir(parents=True, exist_ok=True)
            bg = Image.new("RGBA", sheet.size, (52, 66, 78, 255))
            d = ImageDraw.Draw(bg)
            for n in range(12):
                d.rectangle([(n % 6) * cell[0], (n // 6) * cell[1], (n % 6 + 1) * cell[0] - 1, (n // 6 + 1) * cell[1] - 1], outline=(90, 110, 120, 255))
                d.line([(n % 6) * cell[0], (n // 6) * cell[1] + foot[1], (n % 6 + 1) * cell[0], (n // 6) * cell[1] + foot[1]], fill=(120, 60, 60, 255))
            bg.alpha_composite(sheet)
            bg.save(CHECK / f"b-{fig}-{facing}.png")
    meta = {"cell": list(cell), "foot": list(foot), "cols": 6, "scale": round(1.0 / B_TEX, 4), "height": B_HEIGHT[fig],
            "facings": sorted(sets, reverse=True), "glow": glow_any, "clips": B_CLIPS["hero" if fig == "hero" else "enemy"]}
    if fig == "hero":
        # Seen from the back, the sheet's second action frame turned to the viewer: the windup is the third.
        meta["clips_b"] = dict(meta["clips"], wind=[8], strike=[8, 9, 9])
    return meta


# ---------------------------------------------------------------- style A

A_SIZE = (640, 360)
# Measured on the 1344 x 756 room picture: the room's far left corner and one world unit right/down.
A_ORIGIN = (68.0, 222.0)
A_U = (1210.0 / 912.0, 0.0)
A_V = (0.0, 454.0 / 448.0)
A_WALK = [(205, 300), (505, 300), (505, 258), (562, 258), (562, 222), (765, 222), (765, 250), (805, 250), (805, 305),
          (1140, 305), (1140, 585), (850, 585), (850, 640), (795, 640), (795, 676), (740, 676), (740, 700), (606, 700),
          (606, 676), (505, 676), (505, 592), (205, 592)]
A_ROOM = 56
A_FIGS = 40
A_DITHER = 5.0
# The sheets' own pixel is this many picture pixels (measured: the model draws one pitch).
A_PITCH = 3.0
A_CLIPS = {"idle": [0], "walk": [1, 2, 3, 4], "wind": [5], "strike": [5, 6, 6, 6], "hit": [0], "freed": [0]}
A_CUTS: dict[str, list] = {}


def _lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float64) / 16.0 - 0.47


def snap(rgb: np.ndarray, palette: np.ndarray, dither: float = 0.0) -> np.ndarray:
    """Every pixel to the nearest palette colour (in Lab). `dither`: an ordered 4 x 4 pattern of
    this many lightness steps is laid over the picture first, so a soft glow becomes a pattern of
    two colours and not one hard-edged blob."""
    lab = _lab(rgb)
    if dither > 0.0:
        h, w = rgb.shape[:2]
        lab[..., 0] += np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither
    flat = lab.reshape(-1, 3)
    pal = _lab(palette)
    out = np.empty(len(flat), np.int32)
    for s in range(0, len(flat), 65536):
        d = ((flat[s:s + 65536, None, :] - pal[None]) ** 2).sum(-1)
        out[s:s + 65536] = d.argmin(1)
    return palette[out].reshape(rgb.shape)


def make_palette(samples: np.ndarray, n: int) -> np.ndarray:
    """`n` colours for these pixels: k-means in Lab from a median-cut start (fixed, no RNG)."""
    img = Image.fromarray(samples.reshape(1, -1, 3))
    q = img.quantize(n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette()[: n * 3], np.float64).reshape(-1, 3)
    lab = _lab(samples.reshape(-1, 3))
    step = max(1, len(lab) // 60000)
    lab_s, rgb_s = lab[::step], samples.reshape(-1, 3)[::step].astype(np.float64)
    for _ in range(12):
        d = ((lab_s[:, None, :] - _lab(pal)[None]) ** 2).sum(-1)
        idx = d.argmin(1)
        for k in range(n):
            if (idx == k).any():
                pal[k] = rgb_s[idx == k].mean(0)
    pal = np.unique(np.clip(np.round(pal), 0, 255).astype(np.uint8), axis=0)
    return pal


def despeckle(img: np.ndarray) -> np.ndarray:
    """A lone pixel (no neighbour of its colour among the four) takes its neighbours' commonest."""
    out = img.copy()
    h, w = img.shape[:2]
    key = img[..., 0].astype(np.int32) << 16 | img[..., 1].astype(np.int32) << 8 | img[..., 2]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            nb = [key[y - 1, x], key[y + 1, x], key[y, x - 1], key[y, x + 1]]
            if key[y, x] not in nb:
                best = max(set(nb), key=nb.count)
                if nb.count(best) >= 2:
                    out[y, x] = [(best >> 16) & 255, (best >> 8) & 255, best & 255]
    return out


def a_grid(alpha: np.ndarray, rgb: np.ndarray) -> tuple[float, float, float]:
    """The sheet's own pixel grid: its pitch (near A_PITCH) and where it starts, found as the grid
    on whose lines most of the colour steps fall."""
    g = rgb.astype(np.int32)
    ex = (np.abs(np.diff(g, axis=1)).sum(2) > 80).sum(0).astype(float)
    ey = (np.abs(np.diff(g, axis=0)).sum(2) > 80).sum(1).astype(float)
    best = (0.0, A_PITCH, 0.0, 0.0)
    for p in np.arange(A_PITCH - 0.25, A_PITCH + 0.2501, 0.005):
        sc = []
        for e in (ex, ey):
            idx = np.arange(len(e)) + 1.0
            ph = (idx % p) / p
            hist = np.zeros(12)
            np.add.at(hist, (ph * 12).astype(int) % 12, e)
            hist = hist + np.roll(hist, 1)
            sc.append((hist.max() / max(hist.sum(), 1.0), (hist.argmax() - 0.5 + 0.5) / 12 * p))
        score = sc[0][0] + sc[1][0]
        if score > best[0]:
            best = (score, float(p), sc[0][1], sc[1][1])
    return best[1], best[2], best[3]


def build_a(check: bool) -> None:
    out = OUT / "a"
    out.mkdir(parents=True, exist_ok=True)
    room = load("room-a")
    size = (room.shape[1], room.shape[0])
    k = A_SIZE[0] / size[0]
    # The room on the grid: the middle pixel of every cell (the picture's own pixels are about two
    # wide, so that is one of them), then the palette, then lone pixels folded away.
    xs = np.clip(((np.arange(A_SIZE[0]) + 0.5) / k).astype(int), 0, size[0] - 1)
    ys = np.clip(((np.arange(A_SIZE[1]) + 0.5) / k).astype(int), 0, size[1] - 1)
    soft = np.asarray(Image.fromarray(room).filter(ImageFilter.MedianFilter(3)))
    small = soft[ys][:, xs]
    figs = {fig: a_sprites(fig) for fig in FIGURES}
    # The palette: A_ROOM colours for the room and A_FIGS for the figures, each found on its own
    # pixels (a room of slate and teal would leave the figures three skin tones short).
    fig_px = np.concatenate([f[..., :3][f[..., 3] > 0] for fr in figs.values() for row in fr for f in row])
    palette = np.unique(np.concatenate([make_palette(small.reshape(-1, 3), A_ROOM), make_palette(fig_px, A_FIGS)]), axis=0)
    (HERE / "palette-a.json").write_text(json.dumps({"colors": ["#%02X%02X%02X" % tuple(c) for c in palette]}, indent=1) + "\n")
    # The hero's keycap shot (drawn by hand for the first slices) on this palette.
    key = np.asarray(Image.open(out / "fx" / "key.png").convert("RGBA")).copy()
    key[..., :3] = snap(key[..., :3], palette)
    key[..., 3] = np.where(key[..., 3] > 127, 255, 0)
    Image.fromarray(key, "RGBA").save(out / "fx" / "key.png")
    room_px = snap(small, palette, A_DITHER)
    Image.fromarray(room_px).save(out / "room.png", optimize=True)
    walk = in_polygon(A_WALK, size)
    rects = obstacles(walk, A_ORIGIN, A_U, A_V)
    look = {
        "_doc": "Style A (art/slices/build.py writes this file). `origin`, `u`, `v`: a world point (x, y) lies at origin + (x - 24) * u + (y - 68) * v on the 640 x 360 grid. `figures`: per figure the sheet's cell, the foot point in it, the frames per row, the facings (one row each) and the frames of every clip.",
        "size": list(A_SIZE), "room": "room.png",
        "origin": [round(A_ORIGIN[0] * k, 3), round(A_ORIGIN[1] * k, 3)],
        "u": [round(A_U[0] * k, 5), 0.0], "v": [0.0, round(A_V[1] * k, 5)],
        "template": {"id": "slice_office_a", "fixed": True, "obstacles": rects},
        "figures": {},
    }
    if check:
        room_check("room-a", room, walk, rects, A_ORIGIN, A_U, A_V)
    for fig, rows in figs.items():
        look["figures"][fig] = a_figure(fig, rows, palette, out, check)
    (out / "look.json").write_text(json.dumps(look, indent=1) + "\n")
    print(f"style A: {len(palette)} colours, {len(rects)} obstacles")


def a_sprites(fig: str) -> list[list[np.ndarray]]:
    """A figure's sheet read on its own pixel grid: three rows (side, front, back) of seven
    sprites, each RGBA with alpha 0 or 255."""
    rgb = load(f"a-{fig}")
    rgba = matte(rgb)
    masks = pieces(rgba[..., 3], 21, 3, A_CUTS.get(fig))
    pitch, ox, oy = a_grid(rgba[..., 3], rgb)
    rows: list[list[np.ndarray]] = [[], [], []]
    for n, m in enumerate(masks):
        x0, y0, x1, y1 = bbox(m)
        # Cells of the sheet's grid that the sprite covers; a cell's colour is its middle 3 x 3's median.
        c0, c1 = int(np.floor((x0 - ox) / pitch)), int(np.ceil((x1 - ox) / pitch))
        r0, r1 = int(np.floor((y0 - oy) / pitch)), int(np.ceil((y1 - oy) / pitch))
        cell = np.zeros((r1 - r0, c1 - c0, 4), np.uint8)
        for j in range(r0, r1):
            for i in range(c0, c1):
                cx, cy = int(ox + (i + 0.5) * pitch), int(oy + (j + 0.5) * pitch)
                if not (1 <= cx < rgb.shape[1] - 1 and 1 <= cy < rgb.shape[0] - 1):
                    continue
                win_m = m[cy - 1:cy + 2, cx - 1:cx + 2]
                if win_m.sum() < 5:
                    continue
                win = (rgba[cy - 1:cy + 2, cx - 1:cx + 2, :3] * 255.0)[win_m]
                cell[j - r0, i - c0, :3] = np.median(win, axis=0)
                cell[j - r0, i - c0, 3] = 255
        keep = np.where(cell[..., 3].any(1))[0]
        cols = np.where(cell[..., 3].any(0))[0]
        rows[n // 7].append(cell[keep.min():keep.max() + 1, cols.min():cols.max() + 1])
    return rows


def a_figure(fig: str, rows: list, palette: np.ndarray, out: pathlib.Path, check: bool) -> dict:
    # Dark outline colour: the palette's darkest.
    ink = palette[np.argmin(palette.astype(int).sum(1))]
    done = []
    for row in rows:
        line = []
        for spr in row:
            rgb = snap(spr[..., :3], palette)
            a = spr[..., 3] > 0
            # The outline: every solid pixel that touches the outside is ink.
            pad = np.pad(a, 1)
            inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
            edge = a & ~inner
            dark = rgb.astype(int).sum(2) < 150
            rgb[edge & ~dark] = (rgb[edge & ~dark].astype(int) * 0.45).astype(np.uint8)
            rgb = snap(rgb, palette)
            line.append(np.dstack([rgb, a.astype(np.uint8) * 255]))
        done.append(line)
    # One cell for all: the feet (bottom middle of the lowest tenth) on the foot point.
    def foot_x(s: np.ndarray) -> float:
        a = s[..., 3] > 0
        xs = np.where(a[int(a.shape[0] * 0.88):].any(0))[0]
        return (xs.min() + xs.max() + 1) / 2.0
    left = max(foot_x(s) for r in done for s in r)
    right = max(s.shape[1] - foot_x(s) for r in done for s in r)
    half = int(np.ceil(max(left, right))) + 1
    top = max(s.shape[0] for r in done for s in r) + 1
    cell = (half * 2, top + 1)
    foot = (half, top)
    sheet = Image.new("RGBA", (cell[0] * 7, cell[1] * 3), (0, 0, 0, 0))
    for j, row in enumerate(done):
        for i, s in enumerate(row):
            sheet.alpha_composite(Image.fromarray(s, "RGBA"), (i * cell[0] + foot[0] - int(round(foot_x(s))), j * cell[1] + foot[1] - s.shape[0]))
    sheet.save(out / f"{fig}.png", optimize=True)
    if check:
        CHECK.mkdir(parents=True, exist_ok=True)
        bg = Image.new("RGBA", sheet.size, (38, 52, 66, 255))
        bg.alpha_composite(sheet)
        bg.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(CHECK / f"a-{fig}.png")
    stand = int(np.median([s.shape[0] for s in done[0][:5]]))
    return {"cell": list(cell), "foot": list(foot), "cols": 7, "scale": 1.0, "height": stand,
            "facings": ["s", "d", "u"], "glow": False, "clips": A_CLIPS}


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    if not args or "b" in args:
        build_b(check)
    if not args or "a" in args:
        build_a(check)


if __name__ == "__main__":
    main()
