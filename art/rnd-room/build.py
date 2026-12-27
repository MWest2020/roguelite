#!/usr/bin/env python3
"""Room look "lab" for the R&D floor (floor 15, docs/plans/lore-q3.md section 4), drawn straight in
the finished v0.17 style A with the dark floor (art/v017/CONTRACT.md section 3).

The shell is the server look's (themes/b_helpdesk/room/server/, already style-passed), so sizes and
geometry are exactly those of every other look: 480 x 270, the back wall 18-56, the side walls,
the door gaps. On it:
  - everything turned to the lab's violet family at the same luma (the floor a dark violet-slate
    tile, the walls a step lighter; the dark floor's luma kept, never lifted more than a few %);
  - cable trays along the top of the back wall with cables sagging between their hangers;
  - one rack block per base swapped for a whiteboard of scribbled formulas (lines, no letters or
    digits) or, on base-2, a Gantt chart whose bars bend into a circle;
  - base-2: a yellow-and-black containment stripe ring painted on the floor, dull as paint on a
    dark floor (it never outshines a colleague's outline);
  - the portal's violet glow leaking from under the four doors onto the floor, in dithered bands.
style_pass.py never touches these files (they are not in its source commit).

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/rnd-room/build.py

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images.
"""
import colorsys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "themes" / "b_helpdesk" / "room" / "server"
OUT = REPO / "themes" / "b_helpdesk" / "room" / "lab"
W, H = 480, 270
HUD, WALL_BOTTOM, SIDE, SLANT, FLOOR_BOTTOM = 18, 56, 12, 8, 264
INK = (20, 18, 28)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=float) / 16.0
HUE = 0.73                          # the lab's violet


def side_w(y):
    return SIDE + round(SLANT * (FLOOR_BOTTOM - y) / (FLOOR_BOTTOM - HUD))


def floor_mask():
    m = np.zeros((H, W), bool)
    for y in range(WALL_BOTTOM + 1, FLOOR_BOTTOM):
        s = side_w(y)
        m[y, s:W - s] = True
    return m


def luma(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def to_violet(a, floor):
    """Each colour to the violet family at its own luma; saturated accents (LEDs) keep their hue."""
    out = a.copy()
    cols = {tuple(int(v) for v in c) for c in a[..., :3].reshape(-1, 3)}
    for c in cols:
        r, g, b = (v / 255 for v in c)
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        if s > 0.55 and l > 0.25:                       # an LED, a light: keep it
            continue
        target = luma(c) / 255
        s2 = min(0.42, s * 0.9 + 0.12)
        best = None
        lo, hi = 0.0, 1.0
        for _ in range(18):                             # the lightness that gives the same luma at the new hue
            mid = (lo + hi) / 2
            rr, gg, bb = colorsys.hls_to_rgb(HUE, mid, s2)
            if luma((rr, gg, bb)) < target:
                lo = mid
            else:
                hi = mid
            best = (rr, gg, bb)
        n = tuple(int(round(v * 255)) for v in best)
        m = (a[..., :3] == c).all(-1)
        out[m, :3] = n
    return out


def rect(a, x0, y0, x1, y1, col):
    a[y0:y1 + 1, x0:x1 + 1, :3] = col
    a[y0:y1 + 1, x0:x1 + 1, 3] = 255


def box(a, x0, y0, x1, y1, fill, hi=None, sh=None, line=INK):
    rect(a, x0, y0, x1, y1, line)
    rect(a, x0 + 1, y0 + 1, x1 - 1, y1 - 1, fill)
    if hi:
        rect(a, x0 + 1, y0 + 1, x1 - 1, y0 + 1, hi)
    if sh:
        rect(a, x0 + 1, y1 - 1, x1 - 1, y1 - 1, sh)


def cable_tray(a, x0, x1, y=20, seed=0):
    """A wire tray along the wall: a dark rail with rungs, hangers up to the ceiling, cables sagging
    under it between the hangers in three colours."""
    rail, rung = (58, 52, 82), (92, 84, 124)
    rect(a, x0, y, x1, y + 2, rail)
    for x in range(x0, x1 + 1, 4):
        a[y + 1, x, :3] = rung
    rect(a, x0, y + 3, x1, y + 3, INK)
    hang = list(range(x0 + 6, x1, 38))
    for x in hang:
        rect(a, x, HUD, x, y - 1, (70, 64, 98))
    cols = [(150, 110, 230), (96, 160, 200), (196, 120, 92)]
    lit = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) > 150      # the light panels: no cable over them
    for k, c in enumerate(cols):
        for i in range(len(hang) - 1):
            xa, xb = hang[i], hang[i + 1]
            sag = 1 + (k + i + seed) % 2
            for x in range(xa, xb + 1):
                t = (x - xa) / (xb - xa)
                yy = y + 4 + k + int(round(sag * 4 * t * (1 - t)))
                if yy < WALL_BOTTOM - 1 and not lit[yy, x]:
                    a[yy, x, :3] = c
                    a[yy, x, 3] = 255


def whiteboard(a, x0, x1, y0=24, y1=52, gantt=False):
    """A whiteboard: a frame, a dim board (the wall's light, not paper-white: the dark room), and
    marker scribbles: formula-like strokes (no letters or digits), or the Gantt chart whose bars
    curl into a circle."""
    frame, board = (112, 108, 134), (132, 128, 154)
    box(a, x0, y0, x1, y1, board, hi=(150, 146, 172), sh=(112, 108, 134), line=INK)
    rect(a, x0 + 1, y1 - 2, x1 - 1, y1 - 2, frame)                   # the marker ledge
    a[y1 - 3, x0 + 5:x0 + 8, :3] = (200, 60, 70); a[y1 - 3, x0 + 10:x0 + 13, :3] = (60, 90, 200)
    ink_c = [(52, 60, 140), (150, 40, 60), (40, 110, 80)]
    if not gantt:
        rng = np.random.default_rng(7 + x0)
        for row in range(4):
            yy = y0 + 4 + row * 5
            x = x0 + 4
            c = ink_c[row % 3]
            while x < x1 - 6:
                n = int(rng.integers(3, 7))
                for i in range(n):                                     # a squiggle: a stroke that wobbles a pixel
                    a[yy + (1 if (i + x) % 3 == 0 else 0), x + i, :3] = c
                x += n + int(rng.integers(2, 4))
                if rng.random() < 0.3 and x < x1 - 8:                  # a fraction bar over two strokes
                    a[yy + 2, x - 6:x - 1, :3] = c
        return
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2 - 1
    for k in range(5):                                                 # the bars, in rows, bending round the middle
        yy = y0 + 4 + k * 4
        xa = x0 + 4 + k * 3
        for x in range(xa, xa + 10 + (k % 2) * 4):
            dy = int(round((x - cx) ** 2 / 70.0)) if k in (0, 4) else 0
            y_ = yy + (dy if k == 0 else -dy if k == 4 else 0)
            if y0 + 2 <= y_ <= y1 - 4 and x < x1 - 2:
                a[y_, x, :3] = ink_c[k % 3]
                a[y_ + 1, x, :3] = ink_c[k % 3]
    r = 8
    for t in range(0, 360, 6):                                         # and the circle they make, with its marks
        x = int(round(cx + 6 + r * np.cos(np.radians(t))))
        y = int(round(cy + r * 0.8 * np.sin(np.radians(t))))
        a[y, x, :3] = (150, 40, 60)
    for t in range(0, 360, 72):
        x = int(round(cx + 6 + (r - 3) * np.cos(np.radians(t + 18))))
        y = int(round(cy + (r - 3) * 0.8 * np.sin(np.radians(t + 18))))
        a[y, x, :3] = (52, 60, 140)


def containment_ring(a, fm, cx=240, cy=166, rx=118, ry=60, wd=5):
    """The painted ring: yellow and black stripes slanting across a band, worn a little (paint on a
    dark floor: a dull yellow, darker than any colleague's mid-tones)."""
    Y, X = np.mgrid[0:H, 0:W]
    d_out = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
    d_in = ((X - cx) / (rx - wd * 1.6)) ** 2 + ((Y - cy) / (ry - wd)) ** 2
    band = (d_out <= 1.0) & (d_in > 1.0) & fm
    yellow, black, wear = (136, 116, 44), (30, 26, 38), (98, 86, 52)
    stripe = ((X + Y) // 4) % 2 == 0
    worn = (((X * 13 + Y * 7) % 23) == 0)
    a[band & stripe, :3] = yellow
    a[band & ~stripe, :3] = black
    a[band & stripe & worn, :3] = wear
    edge = band & ~np.roll(band, 1, 0) | band & ~np.roll(band, -1, 0)
    a[edge & stripe, :3] = (112, 96, 40)


def portal_glow(a, fm):
    """Violet light leaking from under the four doors, in dithered bands that fade into the floor."""
    glow = np.zeros((H, W))
    Y, X = np.mgrid[0:H, 0:W]
    for (gx, gy, sx, sy) in ((240, WALL_BOTTOM + 1, 26, 12), (12, 152, 14, 24), (W - 13, 152, 14, 24), (240, FLOOR_BOTTOM, 26, 12)):
        glow = np.maximum(glow, np.exp(-(((X - gx) / sx) ** 2 + ((Y - gy) / sy) ** 2)))
    v = np.array([150, 96, 255], float)
    levels = (glow * 4).astype(int) / 4.0 + ((glow * 4) % 1 > BAYER[Y % 4, X % 4]) / 4.0
    k = 0.22 * np.clip(levels, 0, 1)
    m = fm & (k > 0.01)
    a[m, :3] = np.clip(a[m, :3] * (1 - k[m, None]) + v * k[m, None], 0, 255).astype(np.uint8)


def front_wall():
    fw = np.asarray(Image.open(SRC / "front-wall.png").convert("RGBA")).copy()
    return to_violet(fw, None)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fm = floor_mask()
    for i, name in enumerate(("base.png", "base-1.png", "base-2.png")):
        a = np.asarray(Image.open(SRC / name).convert("RGBA")).copy()
        a = to_violet(a, fm)
        cable_tray(a, 26, 454, 19, seed=i)
        # one rack block per base becomes a whiteboard (the racks are open server racks in a lab now)
        if i == 0:
            whiteboard(a, 304, 334)
        elif i == 1:
            whiteboard(a, 152, 222)
        else:
            whiteboard(a, 152, 222, gantt=True)
            containment_ring(a, fm)
        portal_glow(a, fm)
        Image.fromarray(a, "RGBA").save(OUT / name)
        print(OUT / name)
    Image.fromarray(front_wall(), "RGBA").save(OUT / "front-wall.png")
    print(OUT / "front-wall.png")


if __name__ == "__main__":
    main()
