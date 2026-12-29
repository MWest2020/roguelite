"""The check pictures of light.py, and the game's light pass in numpy: game/stylea/glow_view.gd
works a room's light out per pixel in a shader; this file does the same sums (levels per hue,
steps with a narrow dithered seam, the dark first and the light over it), so the remap table can
be looked at without the game, and so a still picture (the title: title.py) is lit as the game is.
The numbers both use (how wide a seam is, a beam's falloff, the size and strength of every kind
of light, the dark along the walls) are light.json's `geo`, written by light.py GEO."""
import json
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent.parent.parent / "themes" / "b_helpdesk" / "stylea"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float64)
W, H = 640, 360
FLOOR_Y = 76
TILE = (32, 28)


def bayer(shape):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return (BAYER[yy % 4, xx % 4] + 0.5) / 16.0


def steps(level, thresholds, seam):
    """The step (0..n) of a level per pixel, for the dark: round every threshold, over `seam` of
    the way down to the threshold before on both sides, the ordered pattern picks between the
    two steps."""
    b = bayer(level.shape)
    k = np.zeros(level.shape, np.int32)
    prev = 0.0
    for t in thresholds:
        w = (t - prev) * seam
        k += ((level - (t - w)) / (2 * w) > b).astype(np.int32)
        prev = t
    return k


def light_steps(level, seams):
    """The step (0..n) of a light's level per pixel: step k shows from seams[k][0] and is whole
    from seams[k][1]; between the two the ordered pattern picks (light.py SEAMS)."""
    b = bayer(level.shape)
    k = np.zeros(level.shape, np.int32)
    for lo, hi in seams:
        k += ((level - lo) / (hi - lo) > b).astype(np.int32)
    return k


def tile_hash(xx, yy, x0):
    """A number 0-1 per floor tile (the base's tiles: 32 x 28 from the room's left wall and the
    back wall's foot), the same in the shader: whole numbers only."""
    tx = np.floor((xx - x0) / TILE[0]).astype(np.int64)
    ty = np.floor((yy - FLOOR_Y) / TILE[1]).astype(np.int64)
    return (((tx * tx * 31 + ty * ty * 17 + tx * ty * 7 + tx * 5 + ty * 3) % 16) + 0.5) / 16.0, tx, ty


def ellipse(xx, yy, cx, cy, rx, ry, peak, power=1.5):
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return peak * np.clip(1 - d, 0, 1) ** power


def falloff(u, points):
    """A level along `points` [[where, level]]: straight between them, the first level before
    the first point, nothing after the last."""
    out = np.where(u < points[0][0], points[0][1], 0.0)
    for (t0, v0), (t1, v1) in zip(points[:-1], points[1:]):
        m = (u >= t0) & (u <= t1)
        out = np.where(m, v0 + (v1 - v0) * (u - t0) / max(t1 - t0, 0.0001), out)
    return out


def beam(xx, yy, cx, cy, half, length, peak, points, geo, direction=0, slope=0.5):
    """direction 0 down (from the back wall), 1 left (from the right wall), 2 up, 3 right.
    The level is the lesser of the beam's falloff along its length and of its edge's across."""
    u, v = [(yy - cy, xx - cx), (cx - xx, yy - cy), (cy - yy, xx - cx), (xx - cx, yy - cy)][direction]
    wide = half + u * slope
    off = np.clip(np.abs(v) / np.maximum(wide, 1.0), 0, 1)
    t = u / length * (1.0 + 0.28 * off * off)
    s = np.clip(u / length, 0, 1)
    near = geo["edge_near"]
    scale = near + (1.0 - near) * s * s * (3 - 2 * s)
    e = np.where(wide - np.abs(v) > 0, falloff_edge((wide - np.abs(v)) / scale, geo["edge"]), 0.0)
    return np.where((u >= 0) & (t <= 1), peak * np.minimum(falloff(t * length, points), e), 0.0)


def falloff_edge(x, points):
    """The edge's level `x` pixels inside the outline: as falloff, but whole after the last point."""
    out = np.where(x >= points[-1][0], points[-1][1], points[0][1])
    for (t0, v0), (t1, v1) in zip(points[:-1], points[1:]):
        m = (x >= t0) & (x < t1)
        out = np.where(m, v0 + (v1 - v0) * (x - t0) / max(t1 - t0, 0.0001), out)
    return out


def box(xx, yy, cx, cy, hx, hy, reach, peak):
    dx, dy = np.maximum(np.abs(xx - cx) - hx, 0), np.maximum(np.abs(yy - cy) - hy, 0)
    return peak * np.clip(1 - np.sqrt(dx * dx + dy * dy) / reach, 0, 1) ** 1.5


def floor_dark(xx, yy, rect, geo):
    """The floor's dark: a band along the walls, darker towards the wall and more so in a
    corner, its edge a little further in or out per tile (no straight rectangle). The wall takes
    none (its shading is in its picture)."""
    x0, _, x1, y1 = rect
    rx, ry, peak, jitter = geo["dark"]
    a = np.clip(1 - np.minimum(xx - x0, x1 - xx) / rx, 0, 1)
    b = np.clip(1 - np.minimum(yy - FLOOR_Y, y1 - yy) / ry, 0, 1)
    d = np.minimum(np.sqrt(a * a + b * b), 1.0) * peak
    h, _, _ = tile_hash(xx, yy, x0)
    d = np.where(d > 0.02, d + (h - 0.5) * jitter, d)
    return np.where(yy < FLOOR_Y, 0.0, d)


def lift_level(xx, yy, rect, geo):
    """The middle of an open floor: a very soft pool of the tile's own lighter tone, one flat
    step whose rim is the first cyan seam spread over `band` pixels (two tones a hair apart)."""
    band, top, share = geo["lift"]
    x0, _, x1, y1 = rect
    rx, ry = (x1 - x0) * share, (y1 - FLOOR_Y) * share
    d = np.sqrt(((xx - (x0 + x1) / 2) / rx) ** 2 + ((yy - (FLOOR_Y + y1) / 2) / ry) ** 2)
    v = np.minimum((1 - d) * min(rx, ry) / band * top, top)
    return np.where((yy >= FLOOR_Y) & (d < 1.0), v, 0.0)


def light(img_idx, table, data, lights, shades, rect=(16, 4, 624, 352), lift=True):
    """`img_idx`: palette index per pixel. lights: (hue, level array). shades: (x0, y0, x1, y1)
    a box under furniture, or with x0 > x1 an oval (under a chair). `lift`: the middle of the
    floor a touch lighter (a room without inner walls)."""
    geo = data["geo"]
    h, w = img_idx.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    xx += 0.5
    yy += 0.5
    b = bayer(img_idx.shape)
    floor = yy >= FLOOR_Y
    kd = steps(floor_dark(xx, yy, rect, geo), data["dark_steps"], geo["dark_seam"])
    flat = np.where(floor & (yy < FLOOR_Y + 3), 3, np.where(floor & (yy < FLOOR_Y + 6), 2, 0))
    side = np.minimum(np.minimum(xx - rect[0], rect[2] - xx), rect[3] - yy)
    flat = np.where(floor & (side < 3.0), np.maximum(flat, 2), flat)
    kd = np.maximum(kd, flat)
    for x0, y0, x1, y1 in shades:
        if x0 > x1:
            e = np.sqrt(((xx - (x0 + x1) / 2) / ((x0 - x1) / 2)) ** 2 + ((yy - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 2)
            cover = np.clip((1 - e) * 3.0, 0, 1)
        else:
            dx = np.maximum(np.maximum(x0 + 2 - xx, xx - (x1 - 2)), 0)
            dy = np.maximum(yy - (y1 - 2), 0)
            cover = np.where(yy >= y0, np.clip(1 - np.sqrt(dx * dx + dy * dy) / 3.0, 0, 1), 0)
        kd = np.where(floor & (cover > b), 4, kd)
    inside = (xx >= rect[0]) & (xx < rect[2]) & (yy >= rect[1]) & (yy < rect[3])
    out = img_idx.copy()
    hues = data["hues"]
    lv = np.zeros((len(hues), h, w))
    for hue, level in lights:
        lv[hues.index(hue)] += level
    lv = np.clip(lv, 0, 1)
    # (one light wins per pixel: the strongest hue; lights of one hue add up)
    top = lv.argmax(0)
    best = lv.max(0)
    kl = np.zeros(best.shape, np.int32)
    for hi, name in enumerate(hues):
        k = np.where(floor, light_steps(best, geo["seams"][name]), light_steps(best, geo["wall_seams"][name]))
        kl = np.where(top == hi, k, kl)
    if lift:
        # (the middle's soft pool only where no light falls: it never eats a beam's far end)
        ci = hues.index("cyan")
        k = light_steps(lift_level(xx, yy, rect, geo), geo["seams"]["cyan"])
        top = np.where(kl == 0, ci, top)
        kl = np.where(kl == 0, k, kl)
    # (light takes the dark away step for step: a beam is not dimmed by the wall's shadow)
    kd = np.maximum(kd - kl, 0)
    rows = np.array(table["dark"])
    m = inside & (kd > 0)
    out[m] = rows[kd[m] - 1, out[m]]
    for hi, name in enumerate(hues):
        rows = np.array(table[name])
        m = inside & (kl > 0) & (top == hi)
        out[m] = rows[kl[m] - 1, out[m]]
    return out


class Scene:
    """A room's lights and shadows as the game collects them (glow_view.gd `_collect`)."""

    def __init__(self, data, w=W, h=H):
        self.data = data
        self.geo = data["geo"]
        self.w, self.h = w, h
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
        self.xx, self.yy = xx + 0.5, yy + 0.5
        self.wall, self.floor = self.yy < FLOOR_Y, self.yy >= FLOOR_Y
        self.lights, self.shades, self.sprites, self.doors = [], [], [], []

    def add(self, hue, level, where):
        self.lights.append((hue, np.where(where, level, 0)))

    def door(self, d, at):
        xx, yy = self.xx, self.yy
        self.doors.append((d, at))
        if d == 0:
            half, length, peak, slope = self.geo["beam_back"]
            self.add("violet", beam(xx, yy, at, FLOOR_Y, half, length, peak, self.geo["falloff"], self.geo, 0, slope), self.floor)
            hx, hy, reach, peak = self.geo["door_halo"]
            self.add("violet", box(xx, yy, at, FLOOR_Y - 24, hx, hy, reach, peak), self.wall)
            return
        half, length, peak, slope = self.geo["beam_side"]
        cx, cy = [(self.w - 16, at), (at, self.h - 8), (16, at)][d - 1]
        self.add("violet", beam(xx, yy, cx, cy, half, length, peak, self.geo["falloff_side"], self.geo, d, slope), self.floor)

    def piece(self, rel, fx, fy, flip=False):
        e = self.data["pieces"][rel]
        w, h = e["size"]
        x, y = fx - w // 2, fy - h
        self.sprites.append((rel, x, y, flip))
        f = e["foot"]
        x0, x1 = (x + w - f[1], x + w - f[0]) if flip else (x + f[0], x + f[1])
        foot = fy - f[2]
        if "chair" in rel:
            self.shades.append((x1 + 1, foot - 3, x0 - 1, foot + 3))
        else:
            self.shades.append((x0 - 1, foot - 1, x1 + 1, foot + 3))
        xx, yy = self.xx, self.yy
        for sx, sy, hue, s in e.get("screens", []):
            cx, cy = x + (w - sx if flip else sx), y + sy
            # (a light whose screen is off the picture gives none)
            if not (16 <= cx < self.w - 16 and 4 <= cy < self.h - 8):
                continue
            rx, ry, peak, power = self.geo["pool"][hue]
            # The pool begins at the foot of the furniture: half an ellipse from the foot's line
            # down, its middle under the screen but inside the foot, no wider than the foot.
            past = self.geo["pool_past"]
            rx = min(rx, (x1 - x0) / 2 + past)
            px = min(max(cx, x0 + rx - past), x1 - rx + past)
            below = self.floor & (yy >= foot)
            self.add(hue, ellipse(xx, yy, px, foot, rx, ry, peak * s, power), below)
            if cy < FLOOR_Y:
                # Against the back wall: a wide flat halo on the wall behind the monitor too.
                hrx, hry, hpeak, hpower = self.geo["wall_halo"]
                self.add(hue, ellipse(xx, yy, cx, cy + 2, hrx, hry, hpeak * s, hpower), self.wall)
            elif rel.startswith("props/"):
                # A prop on its own (a computer, the terminal, the counter): a halo on the floor too.
                hrx, hry, hpeak, hpower = self.geo["prop_halo"][hue]
                self.add(hue, ellipse(xx, yy, cx, cy + 4, hrx, hry, hpeak * s, hpower), self.floor)

    def render(self, idx, table, pal, door_at=None, lift=True):
        out = pal[light(idx, table, self.data, self.lights, self.shades, rect=(16, 4, self.w - 16, self.h - 8), lift=lift)]
        img = Image.fromarray(out).convert("RGBA")
        for d, at in self.doors:
            if d == 0:
                img.alpha_composite(Image.open(OUT / "room" / "door-open.png").convert("RGBA"), (at - 24, FLOOR_Y - 49))
            elif d == 2:
                img.alpha_composite(Image.open(OUT / "room" / "front-door-open.png").convert("RGBA"), (at - 24, self.h - 8))
            else:
                s = Image.open(OUT / "room" / "side-door-open.png").convert("RGBA")
                img.alpha_composite(s.transpose(Image.FLIP_LEFT_RIGHT) if d == 1 else s, (self.w - 16 if d == 1 else 0, at - 22))
        for rel, x, y, flip in self.sprites:
            s = Image.open(OUT / rel).convert("RGBA")
            img.alpha_composite(s.transpose(Image.FLIP_LEFT_RIGHT) if flip else s, (x, y))
        return img


def palette():
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in json.loads((HERE.parent / "palette.json").read_text())["colors"]], np.uint8)


def indexed(path, pal):
    lookup = {tuple(int(v) for v in c): i for i, c in enumerate(pal)}
    a = np.asarray(Image.open(path).convert("RGB"))
    return np.array([[lookup[tuple(int(v) for v in px)] for px in row] for row in a], np.int32)


def run(table, data, check):
    pal = palette()
    # Swatches: per row kind, the room's materials down the side, the steps across.
    mats = ["#284350", "#2D4A54", "#213845", "#1B2E38", "#15242D", "#677072", "#5B6D74", "#53595E", "#415161", "#828C91", "#2B3140"]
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
    # A room: the first base, the open doors, a few pieces of the kit and their lights.
    sc = Scene(data)
    sc.door(0, 320)
    sc.door(1, 203)
    sc.door(2, 320)
    for rel, fx, fy in (("room/desk-b.png", 188, 78), ("room/chair-back.png", 178, 96), ("room/copier.png", 98, 78), ("room/desk.png", 540, 78), ("room/cabinet.png", 590, 78),
                        ("room/workstation.png", 156, 140), ("props/screen-pane.png", 180, 187), ("props/screen-sus.png", 211, 272), ("props/crt.png", 420, 230),
                        ("room/desk-back.png", 500, 350), ("props/terminal-c.png", 40, 78)):
        sc.piece(rel, fx, fy)
    img = sc.render(indexed(OUT / "room" / "base.png", pal), table, pal)
    img.resize((W * 3, H * 3), Image.NEAREST).save(check / "light-room.png")
    # (phase 2: the same room in each department, with its own table and base)
    for look, lt in data.get("looks", {}).items():
        if (OUT / "room" / look / "base.png").exists():
            # (with the department's own numbers, light.json look_geo)
            geo = dict(data["geo"], **data.get("look_geo", {}).get(look, {}))
            sc.data, sc.geo = dict(data, geo=geo), geo
            li = sc.render(indexed(OUT / "room" / look / "base.png", pal), lt, pal)
            sc.data, sc.geo = data, data["geo"]
            li.resize((W * 2, H * 2), Image.NEAREST).save(check / f"light-room-{look}.png")
    img.crop((200, 20, 440, 200)).resize((240 * 6, 180 * 6), Image.NEAREST).save(check / "light-beam.png")
    img.crop((20, 20, 300, 180)).resize((280 * 5, 160 * 5), Image.NEAREST).save(check / "light-screens.png")
