#!/usr/bin/env python3
"""v0.15n crisp pass on the four playable characters (Mark, 21 Dec 2026, on polish-4: "Characters in
terms of clarity: die zijn crisp", next to a reference sheet; docs/reference/item-icons.md §Characters).

Concepts only: crisper silhouettes and cleaner areas at game size. No shape, pose or frame changes,
so the worn pieces, the Super Senior strips and the hitbox stay aligned. Per walk strip:

  1. stray specks: a pixel that differs from 3 or 4 of its 4 neighbours, which agree on one colour,
     takes that colour (the reduction from the model sheets left single-pixel grain in hair, shirts
     and trousers). Kept: the ink, highlights (near white), and a darker pixel on skin (eyes, mouth,
     nose); one pass, so a 2-pixel detail stays;
  2. loose bits: an opaque island of at most 4 pixels that does not touch the body (a hair strand
     cut off by the reduction) goes, with its outline;
  3. a closed outline: every opaque pixel next to empty space is ink (the floor shadow excepted).

One pass by design (agy's review of #106: a second pass would find a few new 3-of-4 majorities and
flatten more; one pass keeps 2-pixel details).

    uv run --quiet --with numpy --with pillow python art/crisp-v15n/build.py [--dry-run]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
CHAR = REPO / "themes" / "b_helpdesk" / "characters"
# The walk strips only: the Super Senior forms keep their designed sparks and glow edges (v0.15b/f).
STRIPS = ["speler.png", "speler-snel.png", "speler-zwaar.png", "speler-vera.png"]
INK = (20, 18, 28)


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def skin(c):
    r, g, b = (int(v) for v in c)
    return r > 170 and r > g + 25 and g > b + 5 and g > 90


def despeckle(a):
    out = a.copy()
    H, W, _ = a.shape
    n = 0
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            p = tuple(a[y, x])
            if p[3] != 255 or p[:3] == INK or lum(p) > 228:
                continue
            nb = [tuple(a[y + dy, x + dx]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if any(q[3] != 255 for q in nb):
                continue
            cols = [q[:3] for q in nb]
            best = max(set(cols), key=cols.count)
            if cols.count(best) < 3 or best == p[:3] or best == INK:
                continue
            if skin(best) and lum(p) < lum(best):
                continue  # a feature on the face
            out[y, x, :3] = best
            n += 1
    return out, n


def islands(a):
    solid = a[..., 3] == 255
    H, W = solid.shape
    seen = np.zeros_like(solid)
    comps = []
    for y in range(H):
        for x in range(W):
            if solid[y, x] and not seen[y, x]:
                stack, comp = [(y, x)], []
                seen[y, x] = True
                while stack:
                    cy, cx = stack.pop()
                    comp.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < H and 0 <= nx < W and solid[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                stack.append((ny, nx))
                comps.append(comp)
    return comps


def loose(a):
    out = a.copy()
    n = 0
    for comp in islands(a):
        if len(comp) > 4:
            continue
        # an island inside one frame, away from the body: drop it
        for y, x in comp:
            out[y, x] = 0
        n += len(comp)
    return out, n


def outline(a):
    out = a.copy()
    H, W, _ = a.shape
    n = 0
    for y in range(H):
        for x in range(W):
            if a[y, x, 3] != 255 or tuple(a[y, x, :3]) == INK:
                continue
            edge = any(not (0 <= y + dy < H and 0 <= x + dx < W) or a[y + dy, x + dx, 3] != 255
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge:
                out[y, x, :3] = INK
                n += 1
    return out, n


def crisp(path: Path, dry: bool):
    a = np.array(Image.open(path).convert("RGBA"))
    a1, n1 = despeckle(a)
    a2, n2 = loose(a1)
    a3, n3 = outline(a2)
    if not dry and (n1 or n2 or n3):
        Image.fromarray(a3, "RGBA").save(path, optimize=True)
    return n1, n2, n3


def main():
    dry = "--dry-run" in sys.argv
    for s in STRIPS:
        p = CHAR / s
        if not p.exists():
            print(f"{s}: missing")
            continue
        n1, n2, n3 = crisp(p, dry)
        print(f"{s:28s} specks {n1:4d}  loose px {n2:3d}  outline px {n3:3d}")


if __name__ == "__main__":
    main()
