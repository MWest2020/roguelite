"""The check pictures of light.py: the remap table as swatches, and a room lit by the rules of
the game's light pass (game/stylea/glow_view.gd), worked out here in numpy the same way: levels
per hue, steps with a dithered seam about two pixels wide, the dark first and the light over it."""
import json
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent.parent.parent / "themes" / "b_helpdesk" / "stylea"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float64)
W, H = 640, 360
FLOOR_Y = 76


def steps(level, thresholds, seam=2.0):
    """The step (0..n) of a level per pixel; within `seam` pixels of a threshold the ordered
    pattern picks one of the two steps."""
    gy, gx = np.gradient(level)
    fw = np.abs(gx) + np.abs(gy) + 1e-6
    yy, xx = np.mgrid[0:level.shape[0], 0:level.shape[1]]
    b = (BAYER[yy % 4, xx % 4] + 0.5) / 16.0
    k = np.zeros(level.shape, np.int32)
    for t in thresholds:
        w = np.minimum(fw * seam, t * 0.5)
        k += ((level - (t - w)) / (2 * w) > b).astype(np.int32)
    return k


def ellipse(xx, yy, cx, cy, rx, ry, peak, power=1.5):
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return peak * np.clip(1 - d, 0, 1) ** power


def beam(xx, yy, cx, cy, half, length, peak, direction=0, slope=0.733):
    """direction 0 down (from the back wall), 1 left (from the right wall), 2 up, 3 right.
    The strength falls with the distance from the threshold, a little faster off the axis, so
    the steps are tongues one inside the other and not bars across the beam."""
    u, v = [(yy - cy, xx - cx), (cx - xx, yy - cy), (cy - yy, xx - cx), (xx - cx, yy - cy)][direction]
    wide = half + u * slope
    off = np.clip(np.abs(v) / np.maximum(wide, 1.0), 0, 1)
    t = u / length * (1.0 + 0.28 * off * off)
    rel = np.where(t < 0.25, 1 - 1.6 * t, np.where(t < 0.5, 0.6 - (t - 0.25) * 1.332, 0.267 * (1 - (t - 0.5) / 0.5)))
    s = np.clip((u / length - 0.33) / 0.67, 0, 1)
    soft = 2.5 + 3.5 * s * s * (3 - 2 * s)
    e = np.clip((wide - np.abs(v)) / soft, 0, 1)
    return np.where((u >= 0) & (t <= 1), peak * rel * e, 0.0)


def box(xx, yy, cx, cy, hx, hy, reach, peak):
    dx, dy = np.maximum(np.abs(xx - cx) - hx, 0), np.maximum(np.abs(yy - cy) - hy, 0)
    return peak * np.clip(1 - np.sqrt(dx * dx + dy * dy) / reach, 0, 1) ** 1.5


def vignette(xx, yy, rect):
    """The floor's dark, one value per tile (32 x 28 from the floor's corner), so no edge of it
    crosses a tile: a rounded rectangle that hugs the walls, a little uneven from tile to tile.
    The wall takes none (its worn corners are in the picture)."""
    x0, y0, x1, y1 = rect
    tx = np.floor((xx - x0) / 32.0)
    ty = np.floor((yy - FLOOR_Y) / 28.0)
    cx, cy = x0 + (tx + 0.5) * 32.0, FLOOR_Y + (ty + 0.5) * 28.0
    ex = np.abs(cx - (x0 + x1) / 2) / ((x1 - x0) / 2)
    ey = np.abs(cy - (FLOOR_Y + y1) / 2) / ((y1 - FLOOR_Y) / 2)
    jit = np.modf(np.abs(np.sin(tx * 12.9898 + ty * 78.233) * 43758.5453))[0] - 0.5
    lvl = ((ex ** 4 + ey ** 4) ** 0.25 - 0.62) / 0.65 + jit * 0.12
    return np.where(yy < FLOOR_Y, 0.0, np.clip(lvl, 0, 0.85))


def light(img_idx, table, data, lights, shades, rect=(16, 4, 624, 352)):
    """`img_idx`: palette index per pixel. lights: (hue, level array). shades: rects (x0, y0, x1, y1)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    xx += 0.5
    yy += 0.5
    dark = vignette(xx, yy, rect)
    strip = np.where((yy >= FLOOR_Y) & (yy < FLOOR_Y + 3), 0.75, np.where((yy >= FLOOR_Y + 3) & (yy < FLOOR_Y + 6), 0.5, 0.0))
    dark = np.maximum(dark, strip)
    side = np.minimum(np.minimum(xx - rect[0], rect[2] - xx), rect[3] - yy)
    dark = np.where((yy >= FLOOR_Y) & (side < 3.0), np.maximum(dark, 0.5), dark)
    for x0, y0, x1, y1 in shades:
        dark = np.where((xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1), 0.95, dark)
    inside = (xx >= rect[0]) & (xx < rect[2]) & (yy >= rect[1]) & (yy < rect[3])
    out = img_idx.copy()
    kd = sum((dark >= t).astype(np.int32) for t in data["dark_steps"])
    rows = np.array(table["dark"])
    m = inside & (kd > 0)
    out[m] = rows[kd[m] - 1, out[m]]
    hues = data["hues"]
    lv = np.zeros((len(hues), H, W))
    for hue, level in lights:
        lv[hues.index(hue)] += level
    lv = np.clip(lv, 0, 1)
    top = lv.argmax(0)
    best = lv.max(0)
    kl = steps(best, data["light_steps"])
    for h, name in enumerate(hues):
        rows = np.array(table[name])
        m = inside & (kl > 0) & (top == h)
        out[m] = rows[kl[m] - 1, out[m]]
    return out


def run(table, data, check):
    pal = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in json.loads((HERE.parent / "palette.json").read_text())["colors"]], np.uint8)
    # Swatches: per row kind, the room's materials down the side, the steps across.
    mats = ["#284350", "#2D4A54", "#213845", "#15242D", "#6A7182", "#677072", "#828C91", "#56607A", "#3A3F4E", "#2B3140"]
    hexes = ["#%02X%02X%02X" % tuple(c) for c in pal]
    cell = 18
    sw = Image.new("RGB", (cell * 8 * len(table) + 8 * len(table), cell * len(mats)))
    for a, (name, rows) in enumerate(table.items()):
        for b, mat in enumerate(mats):
            i = hexes.index(mat)
            for k in range(len(rows) + 1):
                c = pal[i] if k == 0 else pal[rows[k - 1][i]]
                sw.paste(tuple(int(v) for v in c), (a * (cell * 8 + 8) + k * cell, b * cell, a * (cell * 8 + 8) + (k + 1) * cell, (b + 1) * cell))
    sw.resize((sw.width * 2, sw.height * 2), Image.NEAREST).save(check / "light-swatches.png")
    # A room: the first base, the open door, a few pieces of the kit and their lights.
    lookup = {tuple(int(v) for v in c): i for i, c in enumerate(pal)}
    base = np.asarray(Image.open(OUT / "room" / "base.png").convert("RGB"))
    idx = np.array([[lookup[tuple(int(v) for v in px)] for px in row] for row in base], np.int32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    xx += 0.5
    yy += 0.5
    wall = yy < FLOOR_Y
    floor = ~wall
    lights, shades, sprites = [], [], []

    def piece(rel, fx, fy):
        e = data["pieces"][rel]
        w, h = e["size"]
        x, y = fx - w // 2, fy - h
        sprites.append((rel, x, y))
        f = e["foot"]
        shades.append((x + f[0] - 1, fy - f[2] - 1, x + f[1] + 1, fy - f[2] + 3))
        for sx, sy, hue, s in e.get("screens", []):
            cx, cy = x + sx, y + sy
            if cy < FLOOR_Y:
                lights.append((hue, np.where(wall, ellipse(xx, yy, cx, cy, 36, 32, 0.6 * s), 0)))
                lights.append((hue, np.where(floor, ellipse(xx, yy, cx, fy + 4, 34, 15, 0.26 * s), 0)))
            else:
                lights.append((hue, np.where(floor, ellipse(xx, yy, cx, cy + 4, 46, 36, 0.62 * s), 0)))
                lights.append((hue, np.where(floor, ellipse(xx, yy, x + w / 2, fy + 4, 36, 15, 0.3 * s), 0)))

    lights.append(("violet", np.where(floor, beam(xx, yy, 320, FLOOR_Y, 18.5, 128, 0.85), 0)))
    lights.append(("violet", np.where(wall, box(xx, yy, 320, 56, 9, 10, 36, 0.46), 0)))
    lights.append(("violet", np.where(floor, ellipse(xx, yy, 626, 203, 40, 34, 0.5), 0)))
    lights.append(("violet", np.where(floor, ellipse(xx, yy, 320, 354, 38, 36, 0.5), 0)))
    piece("room/desk-b.png", 188, 78)
    piece("room/copier.png", 98, 78)
    piece("room/desk.png", 540, 78)
    piece("room/cabinet.png", 590, 78)
    piece("room/workstation.png", 156, 140)
    piece("props/screen-pane.png", 180, 187)
    piece("props/screen-sus.png", 211, 272)
    piece("props/crt.png", 420, 230)
    piece("room/desk-back.png", 500, 350)
    piece("props/terminal-b.png", 36, 78)
    out = pal[light(idx, table, data, lights, shades)]
    img = Image.fromarray(out).convert("RGBA")
    door = Image.open(OUT / "room" / "door-open.png").convert("RGBA")
    img.alpha_composite(door, (296, 27))
    for rel, x, y in sprites:
        img.alpha_composite(Image.open(OUT / rel).convert("RGBA"), (x, y))
    img.resize((W * 3, H * 3), Image.NEAREST).save(check / "light-room.png")
    img.crop((200, 20, 440, 200)).resize((240 * 6, 180 * 6), Image.NEAREST).save(check / "light-beam.png")
    img.crop((20, 20, 300, 180)).resize((280 * 5, 160 * 5), Image.NEAREST).save(check / "light-screens.png")
