#!/usr/bin/env python3
"""Cuts a generated sheet (pieces on flat magenta) into separate RGBA pieces.

The image model draws a puppet's parts, or a row of props, on one flat magenta ground
(art/slices/prompts/). This script keys the ground out (only magenta that is connected to the
image border, so a pink tie or ticket inside a piece stays), removes the magenta spill on the
edge pixels, finds the pieces as connected components and writes each one cropped, in reading
order (rows top to bottom, left to right within a row).

build.py imports this; by hand: cut.py <src image> <out dir> <name,name,...> [--rows=N]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


def key(rgb: np.ndarray, ground: str = "magenta") -> np.ndarray:
    """How much of the ground colour a pixel is, 0..1 (1 = the ground). Magenta for most sheets;
    green for a sheet whose pieces are pink."""
    r, g, b = [rgb[..., k].astype(np.float32) for k in range(3)]
    if ground == "green":
        return np.clip((g - np.maximum(r, b)) / 255.0, 0.0, 1.0)
    return np.clip((np.minimum(r, b) - g) / 255.0, 0.0, 1.0)


def matte(img: Image.Image, ground: str = "magenta") -> Image.Image:
    rgb = np.asarray(img.convert("RGB"))
    k = key(rgb, ground)
    # The ground: strongly keyed and connected to the border.
    strong = k > 0.55
    lab, _ = ndimage.label(strong)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    # Also magenta islands enclosed by a piece (the gap between a headset wire and a neck). A pink
    # tie or ticket keys at about 0.2, far under `strong`, so it is never taken for ground.
    sizes = ndimage.sum(strong, lab, range(lab.max() + 1))
    bg = np.isin(lab, list(border)) | np.isin(lab, [i for i, s in enumerate(sizes) if s > 24 and i])
    # Edge pixels next to the ground are part ground colour (the JPEG and the anti-aliasing): alpha from the key.
    near = ndimage.binary_dilation(bg, iterations=2)
    alpha = np.where(bg, 0.0, 1.0)
    edge = near & ~bg
    alpha[edge] = np.clip(1.0 - (k[edge] - 0.12) / 0.43, 0.0, 1.0)
    # Despill: on the edge, pull red and blue down to green plus what a dark outline would have.
    out = rgb.astype(np.float32)
    spill = ndimage.binary_dilation(bg, iterations=4) & ~bg & (k > 0.08)
    if ground == "green":
        lim = np.maximum(out[..., 0], out[..., 2]) + 14.0
        ch = out[..., 1]
        ch[spill] = np.minimum(ch[spill], lim[spill])
    else:
        lim = out[..., 1] + 14.0
        for c in (0, 2):
            ch = out[..., c]
            ch[spill] = np.minimum(ch[spill], lim[spill])
    rgba = np.dstack([np.clip(out, 0, 255), alpha * 255.0]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def pieces(rgba: Image.Image, rows: int, join: int = 5) -> list[Image.Image]:
    a = np.asarray(rgba)[..., 3] > 40
    # Close small gaps so a headset wire or a tentacle tip stays with its piece.
    lab, n = ndimage.label(ndimage.binary_dilation(a, iterations=join))
    boxes = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        area = int((lab[sl] == i).sum())
        if area < 1500:
            continue
        boxes.append((sl, i))
    h = a.shape[0]
    # Reading order: by row band (the centre's row), then by x.
    def order(b):
        sl, _ = b
        cy = (sl[0].start + sl[0].stop) / 2
        return (int(cy * rows / h), sl[1].start)
    boxes.sort(key=order)
    out = []
    arr = np.asarray(rgba).copy()
    for sl, i in boxes:
        part = arr[sl].copy()
        part[..., 3] = np.where(lab[sl] == i, part[..., 3], 0)
        img = Image.fromarray(part, "RGBA")
        out.append(img.crop(img.getbbox()))
    return out


def main() -> None:
    src, out_dir, names = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].split(",")
    rows = 1
    for a in sys.argv[4:]:
        if a.startswith("--rows="):
            rows = int(a[7:])
    out_dir.mkdir(parents=True, exist_ok=True)
    got = pieces(matte(Image.open(src)), rows)
    if len(got) != len(names):
        # Keep the largest ones when the model drew a stray speck or an extra piece.
        print(f"{src.name}: {len(got)} pieces, {len(names)} names", file=sys.stderr)
        if len(got) < len(names):
            sys.exit(1)
        keep = sorted(sorted(range(len(got)), key=lambda i: -got[i].width * got[i].height)[: len(names)])
        got = [got[i] for i in keep]
    for name, img in zip(names, got):
        if name == "-":
            continue
        img.save(out_dir / f"{name}.png")
        print(f"{out_dir.name}/{name}.png {img.width}x{img.height}")


if __name__ == "__main__":
    main()
