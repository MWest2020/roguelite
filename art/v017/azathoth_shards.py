#!/usr/bin/env python3
"""Lore round 3 (Mark, 27 Dec 2026: Azathoth "half scherm grootte"): anim/boss-azathoth-shards.png
(and -c3), the burst Rack 0 for phases 2 and 3 when the god himself is drawn at his own size by
game/god.gdshader: anim/boss-azathoth-awake(-c3).png with the god's mass taken out, so only the
shards of the cabinet stay (the plinth with its broken teeth, the reel, the lamp, the corner
shards), floating in front of his body. Same cells and rows, so the moves' poses still play.

A pixel is the mass when it is violet and dark (blue above green by more than 12, blue at least
red, luma under 0.5) or the mass's ink, or the yellow, white, red or pale lilac flash outline some rows
draw round the old, small mass; the ink outline stays only where it borders a kept pixel.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/azathoth_shards.py

Made by Claude (claude-opus-5-5), 27 Dec 2026, as code from our own sheets; no image model.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ANIM = Path(__file__).resolve().parents[2] / "themes" / "b_helpdesk" / "anim"


def shards(src: Path, dst: Path) -> None:
    a = np.array(Image.open(src).convert("RGBA")).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    luma = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    violet = (b - g > 12) & (b >= r) & (luma < 0.5)
    dark = luma < 0.13
    # (and the yellow flash outline some rows draw round the old, small mass: not a shard)
    yellow = (r > 190) & (g > 170) & (b < 150) & (np.abs(r - g) < 60)
    # (and the white or pale lilac flash outline the hit rows draw round the old mass)
    flash = ((r > 250) & (g > 250) & (b > 250)) | ((b >= 250) & (b > r + 8)) | ((r > 170) & (g < 110) & (b < 120))
    keep = (al > 0) & ~violet & ~dark & ~yellow & ~flash
    # ink and dark pixels stay where they border a kept pixel (the shards' own outline)
    k = keep.copy()
    near = np.zeros_like(k)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(k, dy, 0), dx, 1)
    keep = keep | ((al > 0) & dark & ~violet & near)
    out = a.copy()
    out[~keep] = 0
    Image.fromarray(out.astype(np.uint8)).save(dst)
    print(dst)


def main():
    shards(ANIM / "boss-azathoth-awake.png", ANIM / "boss-azathoth-shards.png")
    shards(ANIM / "boss-azathoth-awake-c3.png", ANIM / "boss-azathoth-shards-c3.png")


if __name__ == "__main__":
    main()
