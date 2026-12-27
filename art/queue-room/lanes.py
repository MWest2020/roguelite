#!/usr/bin/env python3
"""The Hold Queue's lane runners (floor 16, art pass of 28 Dec 2026, docs/plans/lore-q3.md section 25):
one flat floor decal per queue room template, a grey-blue carpet runner with a navy binding that winds between the belt rows
from the lane's mouth up to the service counter, so the three (or two) separate belt rows read as
one connected switchback with a destination.

  - room/queue-lane-slinger.png: for rooms.json `wachtrij_slinger` (three belt rows, four runs);
  - room/queue-lane-balie.png: for `wachtkamer_balie` (two belt rows, three runs).

Each runner is 14 px wide, in the belt's own blue family (the belts and the runner are one system),
flat on the floor: a soft dark edge instead of the props' ink outline, a navy binding line inside
it, a two-tone weave light enough for a colleague to stand out on, a walked-pale middle, small navy
chevrons that point the way every 18 px, a hatched threshold at the mouth and, at the counter, the only warm thing on the
floor: an amber "wait here" line with a dithered pool of the counter lamp's light past it. No letters
or digits; nothing rotated. The game draws a decal with its top left at the template's `floor` entry
(`at`, world units = 2 x the pixels printed here) and mirrors it with the room.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/lanes.py [check dir]

With a check dir it writes lane-check-slinger.png and lane-check-balie.png (the base at 2x with the
runner, the belts, the counter, the dispenser and the chairs where rooms.json puts them, three party
colleagues in their tints and pink 8 px enemy dots).

Drawn by Claude (claude-fable-5-2), 28 Dec 2026, as code; no image model, no reference images.
No random draws: a second run gives the same bytes.
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

_spec = importlib.util.spec_from_file_location("queue_build", Path(__file__).with_name("build.py"))
qb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(qb)

THEME = qb.THEME
BAYER = qb.BAYER
HALF = 7                               # the runner is 2 * HALF = 14 px wide
OFFSET_Y = 6                           # the game draws the room 6 px lower (GameView.OFFSET)

# Value rule (section 25): the colleagues are dark figures on a light floor, so the runner's field
# stays light enough for them to stand out on it (luma ~0.49, the floor ~0.59, a colleague's mean
# ~0.3); the lane is carried by its dark edge and binding and by the chevrons, not by a dark field.
EDGE = (30, 32, 62)                    # the soft dark edge (no ink outline: it lies flat)
BIND = (52, 62, 120)                   # the navy binding just inside the edge (the belts' blue)
RUN_A = (124, 130, 164)                # the weave's two tones
RUN_B = (116, 122, 156)
WALKED = (140, 146, 178)               # the walked-pale middle
CHEV = (52, 62, 120)                   # the chevrons, the binding's navy
AMBER = (240, 172, 70)                 # the "wait here" line: the counter lamp's colour
AMBER_SH = (168, 106, 48)
MOUTH = (52, 62, 120)                  # the threshold hatching at the lane's mouth

# The centre lines, in half world units of the unmirrored room (rooms.json's obstacles halved; the
# game adds GameView.OFFSET, 6 px down, to everything alike): from
# the mouth to the counter. Every run lies in the free floor between two belt rows' obstacles.
PATHS = {
    "slinger": [(204, 190), (34, 190), (34, 155), (206, 155), (206, 120), (34, 120), (34, 87), (110, 87)],
    "balie": [(268, 160), (418, 160), (418, 125), (286, 125), (286, 87), (398, 87)],
}


def build(name):
    """Returns (rgba array, (x, y) of its top left in the room)."""
    pts = PATHS[name]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    pad = HALF + 14                    # room for the lamp's pool past the end
    x0, y0 = min(xs) - pad, min(ys) - pad
    w, h = max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad
    Y, X = np.mgrid[0:h, 0:w]
    gx, gy = X + x0, Y + y0            # room coordinates
    inside = np.zeros((h, w), bool)
    mid = np.zeros((h, w), bool)       # the walked middle, 4 px
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        lo_x, hi_x, lo_y, hi_y = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
        inside |= (gx >= lo_x - HALF) & (gx < hi_x + HALF) & (gy >= lo_y - HALF) & (gy < hi_y + HALF)
        mid |= (gx >= lo_x - 2) & (gx < hi_x + 2) & (gy >= lo_y - 2) & (gy < hi_y + 2)
    # (the two ends are cut square at the end points, not a half width past them)
    for (ex, ey), (px_, py_) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        if ey == py_:
            cut = (gx >= ex) if ex > px_ else (gx < ex)
            inside &= ~(cut & (np.abs(gy - ey) <= HALF))
            mid &= ~(cut & (np.abs(gy - ey) <= HALF))
    a = np.zeros((h, w, 4), np.uint8)
    edge = inside & ~(qb.shift(inside, 1, 0) & qb.shift(inside, -1, 0) & qb.shift(inside, 0, 1) & qb.shift(inside, 0, -1))
    in1 = inside & ~edge
    bind = in1 & ~(qb.shift(in1, 1, 0) & qb.shift(in1, -1, 0) & qb.shift(in1, 0, 1) & qb.shift(in1, 0, -1))
    weave = ((gx + gy) % 2 == 0)
    col = np.where(weave[..., None], np.array(RUN_A), np.array(RUN_B)).astype(float)
    # the walked middle: a paler, dithered strip
    walked = mid & (BAYER[gy % 4, gx % 4] < 0.5)
    col[walked] = WALKED
    col[bind] = BIND
    col[edge] = EDGE
    # chevrons along every run, pointing the way, every 18 px, none within 12 px of a corner
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        length = abs(bx - ax) + abs(by - ay)
        dx = (bx > ax) - (bx < ax)
        dy = (by > ay) - (by < ay)
        s = 14
        while s <= length - 12:
            cx, cy = ax + dx * s, ay + dy * s
            for k in range(-3, 4):
                # the tip leads; the arms trail back
                tx = cx - dx * abs(k) + (k if dy != 0 else 0)
                ty = cy - dy * abs(k) + (k if dx != 0 else 0)
                for t in (0, 1):
                    qx, qy = tx - dx * t - x0, ty - dy * t - y0
                    if 0 <= qy < h and 0 <= qx < w and in1[qy, qx] and not bind[qy, qx]:
                        col[qy, qx] = CHEV
            s += 18
    a[inside, :3] = np.clip(col[inside], 0, 255).astype(np.uint8)
    a[inside, 3] = 255
    # the mouth: a hatched threshold, three diagonal ticks across the first 4 px
    (mx, my), (nx, ny) = pts[0], pts[1]
    mdx = (nx > mx) - (nx < mx)
    for t in range(1, 5):
        for k in range(-HALF + 2, HALF - 2):
            qx, qy = mx + mdx * t - x0 - (1 if mdx < 0 else 0), my + k - y0
            if in1[qy, qx] and (k + t) % 4 < 2:
                a[qy, qx, :3] = MOUTH
    # the counter end: the amber "wait here" line across the runner, 5 px before its end, and the
    # counter lamp's pool on the last stretch and a little past it (dithered amber over what is there)
    (ex, ey), (px_, py_) = pts[-1], pts[-2]
    edx = (ex > px_) - (ex < px_)
    # (review of #149: "the lane does not arrive": the last 20 px are a serving mat, the amber line
    # two px wide at its near end and one along each side)
    for k in range(-HALF + 2, HALF - 2):
        for t in range(1, 21):
            qx, qy = ex - edx * t - x0 - (1 if edx > 0 else 0), ey + k - y0
            edge_k = k in (-HALF + 2, HALF - 3)
            if t >= 19 or edge_k:
                a[qy, qx, :3] = AMBER if t != 19 or edge_k else AMBER_SH
    for k in ():
        for t, c in ((6, AMBER), (5, AMBER_SH)):
            qx, qy = ex - edx * t - x0 - (1 if edx > 0 else 0), ey + k - y0
            a[qy, qx, :3] = c
    pool_c = (ex - edx * 10, ey - 3)
    d = np.sqrt(((gx - pool_c[0]) / 26.0) ** 2 + ((gy - pool_c[1]) / 13.0) ** 2)
    glow = np.clip(1.0 - d, 0, 1) * 1.1
    lit = glow > BAYER[gy % 4, gx % 4]
    on = lit & inside & ~edge
    a[on, :3] = (a[on, :3] * 0.45 + np.array(AMBER) * 0.55).astype(np.uint8)
    off = lit & ~inside & (glow > 0.2)
    a[off, :3] = AMBER
    a[off, 3] = 96                     # past the runner: a faint warm wash on the vinyl
    return a, (x0, y0)


def check(outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    rooms = json.loads((THEME / "rooms.json").read_text())["templates"]
    kit = json.loads((THEME / "theme.json").read_text())["room"]
    chars = [("de-developer", (127, 227, 255)), ("de-klant", (255, 176, 74)), ("de-onderzoeker", (217, 162, 255))]
    for name, tid, base in (("slinger", "wachtrij_slinger", "base.png"), ("balie", "wachtkamer_balie", "base-2.png")):
        im = Image.open(qb.OUT / base).convert("RGBA")
        lane, (x0, y0) = build(name)
        im.alpha_composite(Image.fromarray(lane, "RGBA"), (x0, y0 + OFFSET_Y))
        t = next(t for t in rooms if t["id"] == tid)
        for p in sorted(t["props"], key=lambda p: p["foot"][1]):
            s = Image.open(THEME / kit[p["sprite"]]).convert("RGBA")
            im.alpha_composite(s, (p["foot"][0] // 2 - s.width // 2, p["foot"][1] // 2 - s.height + OFFSET_Y))
        for k, (c, tint) in enumerate(chars):
            f = THEME / "characters" / f"{c}.png"
            if not f.exists():
                continue
            cim = Image.open(f).convert("RGBA")
            fw = cim.width // 4 if cim.width >= cim.height * 2 else cim.width
            cell = np.asarray(cim.crop((0, 0, fw, cim.height))).astype(float)
            cell[..., :3] *= np.array(tint) / 255.0
            cim = Image.fromarray(cell.astype(np.uint8), "RGBA")
            im.alpha_composite(cim, (210 + k * 40, 196 - k * 22))
            im.alpha_composite(cim, (60 + k * 150, 210))
        arr = np.asarray(im).copy()
        for k in range(9):
            x, y = 70 + k * 44, 110 + (k * 37) % 120
            arr[y:y + 8, x:x + 8, :3] = (255, 62, 150)
            arr[y + 2:y + 6, x + 2:x + 6, :3] = (255, 236, 244)
        Image.fromarray(arr, "RGBA").resize((qb.W * 2, qb.H * 2), Image.NEAREST).save(outdir / f"lane-check-{name}.png")
    print(outdir)


def main():
    for name in PATHS:
        a, (x0, y0) = build(name)
        out = THEME / "room" / f"queue-lane-{name}.png"
        Image.fromarray(a, "RGBA").save(out)
        print(out, a.shape[1], "x", a.shape[0], "at screen", (x0, y0), "world", (x0 * 2, y0 * 2))
    if len(sys.argv) > 1:
        check(sys.argv[1])


if __name__ == "__main__":
    main()
