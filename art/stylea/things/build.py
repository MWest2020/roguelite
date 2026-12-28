#!/usr/bin/env python3
"""Style A's things: room objects, pickups, shots, effects, HUD icons, the title picture.

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/things/build.py [--check]

Two ways a picture is made (docs/reference/style-a.md §6, §9; PROVENANCE.md says which per file):

1. **Redrawn by code from the game's own sprite** (`redraw`): the sprite is brought to 4/3 of its
   size by doubling whole rows and columns, one in every three or so, each time the one where the
   sprite changes least (a column that is no one-pixel line: an outline stays one pixel), the same
   rows and columns for every frame of a strip; then every pixel to the master palette, alpha to
   0 or 255. Dithered smoke becomes flat (no dither on an effect), an enemy shot's ink outline
   becomes the dark step of its own hue.
2. **Generated** (`gen.sh`, `src/`): the title picture, brought to the 640 x 360 grid and the
   palette with the ordered dither of the room's light.

Writes themes/b_helpdesk/stylea/<the same path>. `--check` also writes contact sheets to
art/stylea/things/check/ (not in git).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
THEME = ROOT / "themes" / "b_helpdesk"
OUT = THEME / "stylea"
CHECK = HERE / "check"
PAL = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in json.loads((HERE.parent / "palette.json").read_text())["colors"]], np.uint8)
INK = np.array([0x14, 0x12, 0x1C])

# Frames per strip (every other picture is one frame).
FRAMES = {"hud/hearts.png": 12, "hud/backup-break.png": 3, "props/kpi-tile.png": 4}
# Not floor 1's and not redrawn yet: the arenas of later floors.
SKIP_PROPS = ("audience", "av-rack", "azathoth", "hall-curtain", "nyarl", "power-switch", "projector", "stage-", "journal", "lectern", "testrig", "vent")
# Dithered smoke and shadow: made flat.
FLAT = ("fx/boom-4.png", "fx/boom-5.png", "fx/scorch.png", "props/dust-0.png", "props/dust-1.png", "props/dust-2.png")


def lab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PAL_LAB = lab(PAL)


def snap(rgb: np.ndarray, dither: float = 0.0) -> np.ndarray:
    """Every pixel to its nearest palette colour (Lab); `dither`: an ordered 4 x 4 pattern of this
    many lightness steps first (rooms' light only)."""
    L = lab(rgb)
    if dither > 0.0:
        bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float64) / 16.0 - 0.47
        h, w = rgb.shape[:2]
        L[..., 0] += np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither
    flat = L.reshape(-1, 3)
    out = np.empty(len(flat), np.int32)
    for s in range(0, len(flat), 32768):
        out[s:s + 32768] = ((flat[s:s + 32768, None, :] - PAL_LAB[None]) ** 2).sum(-1).argmin(1)
    return PAL[out].reshape(rgb.shape)


def size_up(n: int) -> int:
    """4/3 of `n`, up to the next multiple of 4."""
    return -(-(-(-n * 4 // 3)) // 4) * 4


def _key(a: np.ndarray) -> np.ndarray:
    """One number per pixel (colour and whether it is there)."""
    v = a.astype(np.int64)
    return np.where(v[..., 3] > 0, (v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2]) + 1, 0)


def _picks(frames: list, axis: int, add: int) -> list:
    """Which columns (axis 1) or rows (axis 0) to double: `add` of them, one in each of `add`
    equal stretches, each the one that is least a one-pixel line in any frame."""
    n = frames[0].shape[axis]
    cost = np.zeros(n)
    for f in frames:
        k = _key(f)
        if axis == 0:
            k = k.T
        pad = np.pad(k, ((0, 0), (1, 1)), constant_values=-1)
        thin = (pad[:, 1:-1] != pad[:, :-2]) & (pad[:, 1:-1] != pad[:, 2:]) & (k != 0)
        # (a one-pixel line of ink, the outline, counts three times)
        ink = (np.abs(f[..., :3].astype(int) - INK).sum(-1) < 40)
        if axis == 0:
            ink = ink.T
        cost += (thin * (1 + 2 * ink)).sum(0)
        # An edge next to this line: doubling it there is less visible than in a line, more than in a flat.
        cost += 0.05 * ((pad[:, 1:-1] != pad[:, :-2]) | (pad[:, 1:-1] != pad[:, 2:])).sum(0)
    out = []
    edges = np.linspace(0, n, add + 1)
    for i in range(add):
        a, b = int(round(edges[i])), max(int(round(edges[i + 1])), int(round(edges[i])) + 1)
        seg = cost[a:b]
        # (ties: the middle of the stretch)
        best = min(range(len(seg)), key=lambda j: (seg[j], abs(j - (len(seg) - 1) / 2)))
        out.append(a + best)
    return out


def grow(frames: list) -> list:
    """Frames (RGBA arrays of one size) at 4/3, by doubling rows and columns (never resampled)."""
    h, w = frames[0].shape[:2]
    cols = _picks(frames, 1, size_up(w) - w)
    out = [np.insert(f, cols, f[:, cols], axis=1) for f in frames]
    rows = _picks(out, 0, size_up(h) - h)
    return [np.insert(f, rows, f[rows], axis=0) for f in out]


def flatten(a: np.ndarray) -> np.ndarray:
    """Dithered smoke as flat shapes: a hole with opaque pixels on three sides is filled with
    their colour, a loose pixel with none goes."""
    a = a.copy()
    for _ in range(2):
        solid = a[..., 3] > 127
        pad = np.pad(solid, 1)
        n = pad[:-2, 1:-1].astype(int) + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
        fill = ~solid & (n >= 3)
        ys, xs = np.where(fill)
        for y, x in zip(ys, xs):
            nb = [a[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                  if 0 <= yy < a.shape[0] and 0 <= xx < a.shape[1] and a[yy, xx, 3] > 127]
            a[y, x] = max(nb, key=lambda c: sum((c == o).all() for o in nb))
        a[solid & (n == 0)] = 0
    # A checker of two colours becomes the one that surrounds it.
    for _ in range(2):
        k = _key(a)
        pad = np.pad(k, 1, constant_values=-1)
        nb = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]])
        lone = (k != 0) & (nb != k[None]).all(0)
        for y, x in zip(*np.where(lone)):
            vals = [int(v) for v in nb[:, y, x] if v > 0]
            if vals:
                best = max(set(vals), key=vals.count)
                if vals.count(best) >= 3:
                    v = best - 1
                    a[y, x, :3] = ((v >> 16) & 255, (v >> 8) & 255, v & 255)
    solid = a[..., 3] > 127
    lab_, k = ndi.label(solid)
    if k:
        area = ndi.sum(solid, lab_, range(1, k + 1))
        for i, ar in enumerate(area):
            if ar < 3:
                a[lab_ == i + 1] = 0
    return a


def finish(a: np.ndarray, rel: str) -> np.ndarray:
    a = a.copy()
    solid = a[..., 3] > 127
    rgb = snap(a[..., :3])
    if rel.startswith("projectiles/e-"):
        # An enemy shot's rim is the dark step of its own hue, not ink (style-a.md §3).
        ink = (np.abs(a[..., :3].astype(int) - INK).sum(-1) < 40) & solid
        pad = np.pad(solid, 1)
        edge = ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        rgb[ink & edge] = (0x7A, 0x18, 0x48)
    if rel == "fx/scorch.png":
        # A burn on the floor: the floor ramp's darkest, not ink (it must not read as a hole).
        rgb[solid] = (0x0E, 0x1B, 0x23)
    a[..., :3] = rgb
    a[..., 3] = np.where(solid, 255, 0)
    a[~solid] = 0
    return a


def redraw(rel: str) -> tuple:
    src = np.asarray(Image.open(THEME / rel).convert("RGBA"))
    n = FRAMES.get(rel, 1)
    fw = src.shape[1] // n
    frames = [src[:, i * fw:(i + 1) * fw] for i in range(n)]
    if rel in FLAT:
        frames = [flatten(f) for f in frames]
    else:
        # (a soft edge counts as there from half)
        frames = [np.where((f[..., 3:] > 127), f, 0).astype(np.uint8) for f in frames]
    out = np.concatenate([finish(f, rel) for f in grow(frames)], axis=1)
    dst = OUT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out, "RGBA").save(dst, optimize=True)
    return (fw, src.shape[0]), (out.shape[1] // n, out.shape[0]), n


def redraw_list() -> list:
    out = []
    for d in ("props", "projectiles", "fx", "hud", "status"):
        for p in sorted((THEME / d).glob("*.png")):
            if d == "props" and p.name.startswith(SKIP_PROPS):
                continue
            out.append(f"{d}/{p.name}")
    return out


def title() -> None:
    src = None
    for ext in ("jpg", "png", "jpeg", "webp"):
        if (HERE / "src" / f"title.{ext}").exists():
            src = Image.open(HERE / "src" / f"title.{ext}").convert("RGB")
    if src is None:
        print("no src/title.*: the title picture is not built")
        return
    rgb = np.asarray(src.filter(__import__("PIL.ImageFilter", fromlist=["x"]).MedianFilter(3)))
    k = 640 / rgb.shape[1]
    xs = np.clip(((np.arange(640) + 0.5) / k).astype(int), 0, rgb.shape[1] - 1)
    ys = np.clip(((np.arange(360) + 0.5) / k).astype(int), 0, rgb.shape[0] - 1)
    # A night scene behind a logo and a menu: a fifth darker than delivered, then the palette with
    # the room light's ordered dither.
    small = snap(np.clip(rgb[ys][:, xs].astype(np.float64) * 0.8, 0, 255).astype(np.uint8), 4.0)
    (OUT / "title").mkdir(parents=True, exist_ok=True)
    Image.fromarray(small).save(OUT / "title" / "title.png", optimize=True)


def main() -> None:
    sizes = {}
    for rel in redraw_list():
        sizes[rel] = redraw(rel)
    title()
    odd = {r: s for r, s in sizes.items() if s[0][0] * 4 != s[1][0] * 3 or s[0][1] * 4 != s[1][1] * 3}
    (HERE / "sizes.json").write_text(json.dumps({
        "_doc": "Written by build.py: per redrawn picture the game's frame size, style A's frame size and the frames in the strip. `not_four_thirds`: where style A's frame is not exactly 4/3 (the size went up to a multiple of 4).",
        "sizes": {r: [list(s[0]), list(s[1]), s[2]] for r, s in sizes.items()},
        "not_four_thirds": sorted(odd)}, indent=1) + "\n")
    print(f"{len(sizes)} pictures redrawn, {len(odd)} not exactly 4/3")
    if "--check" in sys.argv:
        CHECK.mkdir(exist_ok=True)
        (CHECK / ".gdignore").touch()
        for d in ("props", "projectiles", "fx", "hud", "status"):
            ims = [Image.open(OUT / r) for r in sizes if r.startswith(d + "/")]
            scale = 4 if d == "props" else 6
            W = 1800
            bg = Image.new("RGBA", (W, 6000), (40, 56, 70, 255))
            x = y = 4
            rowh = 0
            for im in ims:
                im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
                if x + im.width > W:
                    x, y, rowh = 4, y + rowh + 6, 0
                bg.alpha_composite(im.convert("RGBA"), (x, y))
                x += im.width + 6
                rowh = max(rowh, im.height)
            bg.crop((0, 0, W, y + rowh + 4)).save(CHECK / f"{d}.png")


if __name__ == "__main__":
    main()
