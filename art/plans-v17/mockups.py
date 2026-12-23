#!/usr/bin/env python3
"""Art-direction mockups for the v0.17 plan (design only, for Mark to choose from).

One office room, the same scene three times:
  A "crisp, more contrast"  (today's grid and sprites, darker calm floor, ink outlines)
  B "late-shift noir"       (limited palette, light and shadow, silhouettes with rim light)
  C "bright cartoon"        (drawn at 240x135 and doubled, 2 px outlines, flat colours)
plus the new plain-hearts health design in every HUD and on its own sheet.

Mockups, not production art. No image model and no reference images: A and B recolour sprites
that are already in this repository, C is drawn from primitives. No text is baked in (rule 9);
the only letters are the A/B/C labels on the comparison strip, which is a document image.

Run: uv run --quiet --with numpy --with pillow python art/plans-v17/mockups.py
Writes: docs/images/v0.17/art-A-crisp.png, art-B-noir.png, art-C-cartoon.png,
        art-options.png, hearts-v17.png
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "themes" / "b_helpdesk"
OUT = REPO / "docs" / "images" / "v0.17"
W, H = 480, 270

INK = (20, 18, 28)
NIGHT = (30, 34, 48)
SLATE = (59, 69, 88)
PAPER = (244, 241, 232)
TEAL = (45, 226, 196)
VIOLET = (107, 63, 216)
MAGENTA = (255, 46, 136)
SHOT_RIM = (168, 240, 255)
RED = (229, 72, 77)
AMBER = (250, 200, 70)
OVERWORKED = (92, 84, 130)


# ---------------------------------------------------------------- helpers
def frame(name, n, i=0):
    im = Image.open(THEME / "characters" / f"{name}.png").convert("RGBA")
    w = im.width // n
    return np.asarray(im.crop((i * w, 0, (i + 1) * w, im.height))).copy()


def prop(path):
    return np.asarray(Image.open(THEME / path).convert("RGBA")).copy()


def pad(a, p=2):
    return np.pad(a, ((p, p), (p, p), (0, 0)))


def edge(alpha, eight=False):
    """Transparent pixels that touch an opaque one."""
    m = alpha > 0
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    if eight:
        n[1:, 1:] |= m[:-1, :-1]; n[:-1, :-1] |= m[1:, 1:]
        n[1:, :-1] |= m[:-1, 1:]; n[:-1, 1:] |= m[1:, :-1]
    return n & ~m


def outline(a, col, eight=False):
    a = a.copy()
    e = edge(a[..., 3], eight)
    a[e] = (*col, 255)
    return a


def saturate(a, s, v=1.0):
    rgb = a[..., :3].astype(float)
    g = rgb @ np.array([0.299, 0.587, 0.114])
    rgb = (g[..., None] + (rgb - g[..., None]) * s) * v
    out = a.copy()
    out[..., :3] = np.clip(rgb, 0, 255)
    return out


def teal_mask(a):
    return (a[..., 3] > 0) & (a[..., 1] > 180) & (a[..., 2] > 150) & (a[..., 0] < 140)


def unpossess(a):
    a = a.copy()
    a[teal_mask(a)] = (58, 44, 52, 255)
    return a


def rotate(a, deg):
    return np.asarray(Image.fromarray(a).rotate(deg, Image.NEAREST, expand=True))


def squash(a, sx, sy):
    im = Image.fromarray(a)
    return np.asarray(im.resize((round(im.width * sx), round(im.height * sy)), Image.NEAREST))


def put(dst, a, cx, feet, alpha=1.0):
    """Paste array a on image dst, centred on cx with its bottom at feet."""
    im = Image.fromarray(a)
    if alpha < 1:
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    dst.alpha_composite(im, (int(cx - a.shape[1] // 2), int(feet - a.shape[0])))


def shadow(dst, cx, feet, rx, ry=3, col=(8, 8, 16, 120)):
    lay = Image.new("RGBA", dst.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((cx - rx, feet - ry, cx + rx, feet + ry), fill=col)
    dst.alpha_composite(lay)


def glitch(src, rng, keep=0.45):
    """A possessed sprite breaking up: teal and violet slices pushed sideways, pixels dropped."""
    h, w = src.shape[:2]
    out = np.zeros((h, w + 24, 4), np.uint8)
    for y0 in range(0, h, 3):
        dx = int(rng.integers(-9, 10))
        col = TEAL if (y0 // 3) % 3 else VIOLET
        row = src[y0:y0 + 3]
        m = (row[..., 3] > 0) & (rng.random(row.shape[:2]) < keep)
        seg = np.zeros_like(row)
        seg[m] = (*col, 255)
        seg[m & (rng.random(row.shape[:2]) < 0.12)] = (255, 255, 255, 255)
        out[y0:y0 + 3, 12 + dx:12 + dx + w] = np.maximum(out[y0:y0 + 3, 12 + dx:12 + dx + w], seg)
    return out


def glitch_bits(d, rng, cx, cy, n=46, unit=1, spread=(34, 30)):
    for _ in range(n):
        x = cx + int(rng.normal(0, spread[0] / 2.2))
        y = cy + int(rng.normal(0, spread[1] / 2.2))
        s = unit * int(rng.integers(1, 3))
        col = (TEAL, TEAL, VIOLET, VIOLET, (0, 229, 255), PAPER)[int(rng.integers(0, 6))]
        d.rectangle((x, y, x + s - 1, y + s - 1), fill=col)


def confused(d, x, y, col, ink, unit=1):
    """A small question pictogram over a freed colleague (a symbol, not a string)."""
    pts = [(1, 0), (2, 0), (3, 0), (0, 1), (4, 1), (4, 2), (3, 3), (2, 4), (2, 6)]
    for dx, dy in pts:
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            d.rectangle(((x + (dx + ox) * unit), y + (dy + oy) * unit,
                         x + (dx + ox + 1) * unit - 1, y + (dy + oy + 1) * unit - 1), fill=ink)
    for dx, dy in pts:
        d.rectangle((x + dx * unit, y + dy * unit, x + (dx + 1) * unit - 1, y + (dy + 1) * unit - 1), fill=col)


def star(d, cx, cy, r, fill, ink=None):
    pts = []
    for i in range(16):
        ang = np.pi * i / 8
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * np.cos(ang), cy + rr * np.sin(ang)))
    d.polygon(pts, fill=fill, outline=ink)


def zone(dst, cx, cy, rx, ry, edge_col=MAGENTA):
    """Floor telegraph: danger-zone magenta at 35 % with a crisp edge and a timer ring."""
    lay = Image.new("RGBA", dst.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(*MAGENTA, 90), outline=(*edge_col, 255))
    d.ellipse((cx - rx * 0.55, cy - ry * 0.55, cx + rx * 0.55, cy + ry * 0.55), outline=(*edge_col, 200))
    dst.alpha_composite(lay)


# ---------------------------------------------------------------- hearts
HEART = ["..###.###..",
         ".#########.",
         "###########",
         "###########",
         "###########",
         ".#########.",
         "..#######..",
         "...#####...",
         "....###....",
         ".....#....."]
CELL_W, CELL_H, HX, HY = 15, 16, 2, 4
CRACK = [(5, 1), (5, 2), (6, 3), (5, 4), (4, 5), (5, 6), (6, 7), (5, 8), (5, 9), (5, 10)]
BOLT = [(6, 2), (5, 3), (4, 4), (5, 4), (6, 4), (5, 5), (4, 6)]


def heart(kind, pal=None):
    """One heart on a 15x16 cell. kind: full, half, empty, backup, overworked.

    Shape carries the meaning as well as colour: an empty heart is a hollow ring, a backup
    heart has two plug pins on top and a bolt inside, an overworked heart is cracked and its
    right half has dropped one pixel.
    """
    p = dict(ink=INK, red=RED, red_hi=(255, 150, 140), red_lo=(170, 40, 62), ring=(96, 104, 128),
             hollow=(38, 42, 58), amber=AMBER, amber_hi=(255, 240, 170), amber_lo=(214, 140, 40),
             bolt=(110, 58, 14), pin=(226, 226, 214), over=OVERWORKED, over_lo=(64, 58, 96))
    p.update(pal or {})
    a = np.zeros((CELL_H, CELL_W, 4), np.uint8)
    m = np.zeros((CELL_H, CELL_W), bool)
    for y, row in enumerate(HEART):
        for x, ch in enumerate(row):
            if ch == "#":
                yy = y + (1 if kind == "overworked" and x >= 6 else 0)
                m[HY + yy, HX + x] = True
    ring = m & ~np.pad(m, 1)[2:, 1:-1] | m & ~np.pad(m, 1)[:-2, 1:-1] \
        | m & ~np.pad(m, 1)[1:-1, 2:] | m & ~np.pad(m, 1)[1:-1, :-2]
    xs = np.arange(CELL_W)[None, :].repeat(CELL_H, 0)
    ys = np.arange(CELL_H)[:, None].repeat(CELL_W, 1)

    def fill(mask, col):
        a[mask] = (*col, 255)

    if kind in ("full", "half"):
        fill(m, p["red"])
        fill(m & (xs + ys >= HX + HY + 11), p["red_lo"])
        a[HY + 1, HX + 2] = a[HY + 2, HX + 1] = a[HY + 1, HX + 3] = (*p["red_hi"], 255)
        if kind == "half":
            right = m & (xs >= HX + 6)
            fill(right, p["hollow"])
            fill(right & ring, p["ring"])
            fill(m & (xs == HX + 5), p["ink"])
    elif kind == "empty":
        fill(m, p["hollow"])
        fill(ring, p["ring"])
    elif kind == "backup":
        fill(m, p["amber"])
        fill(m & (xs + ys >= HX + HY + 11), p["amber_lo"])
        a[HY + 1, HX + 2] = a[HY + 2, HX + 1] = (*p["amber_hi"], 255)
        for x, y in BOLT:
            a[HY + y, HX + x] = (*p["bolt"], 255)
        for x in (3, 7):  # the two plug pins
            a[HY - 2:HY, HX + x] = (*p["pin"], 255)
    elif kind == "overworked":
        fill(m, p["over"])
        fill(m & (xs + ys >= HX + HY + 11), p["over_lo"])
        for x, y in CRACK:
            if m[HY + y, HX + x]:
                a[HY + y, HX + x] = (*p["ink"], 255)
        a[HY, HX + 5] = (0, 0, 0, 0)
    return outline(a, p["ink"], eight=True)


HUD_ROW = ["full", "full", "half", "backup", "backup", "overworked"]


def hud(dst, band, band_h=20, pal=None, edge_col=None, unit=1, slots=(SLATE, (86, 96, 122))):
    d = ImageDraw.Draw(dst)
    d.rectangle((0, 0, dst.width, band_h - 1), fill=band)
    if edge_col:
        d.line((0, band_h - 1, dst.width, band_h - 1), fill=edge_col)
    x = 5
    for i, k in enumerate(HUD_ROW):
        put(dst, heart(k, pal), x + CELL_W // 2, band_h - (band_h - CELL_H) // 2)
        x += 13 + (4 if i in (2, 4) else 0)
    # wordless stand-ins for the rest of the HUD (text is rendered by Godot, never baked in)
    wd = dst.width
    for i in range(3):
        x0 = wd - 20 - i * 16
        d.rectangle((x0, 3, x0 + 12, band_h - 5), fill=slots[0], outline=slots[1])
    for i, (mx, my) in enumerate(((0, 1), (1, 1), (1, 0), (2, 1))):
        x0, y0 = wd // 2 - 9 + mx * 6, 4 + my * 6
        d.rectangle((x0, y0, x0 + 4, y0 + 4), fill=(255, 159, 28) if i == 1 else slots[1])


def hearts_sheet():
    kinds = ["full", "half", "empty", "backup", "overworked"]
    s = 8
    gap = 10
    wd = 16 + len(kinds) * (CELL_W * s + gap) + 110
    ht = 16 + 2 * (CELL_H * s + gap) + 6
    im = Image.new("RGBA", (wd, ht), NIGHT)
    d = ImageDraw.Draw(im)
    for r, grey in enumerate((False, True)):
        y0 = 12 + r * (CELL_H * s + gap)
        # 8x
        for i, k in enumerate(kinds):
            h = Image.fromarray(heart(k))
            if grey:
                al = h.getchannel("A")
                h = h.convert("L").convert("RGBA")
                h.putalpha(al)
            big = h.resize((CELL_W * s, CELL_H * s), Image.NEAREST)
            im.alpha_composite(big, (12 + i * (CELL_W * s + gap), y0))
        # 1x: the HUD row as it sits in the game, on the HUD colour and on carpet
        x0 = 12 + len(kinds) * (CELL_W * s + gap) + 6
        for j, bg in enumerate((NIGHT, INK, (48, 55, 75))):
            strip = Image.new("RGBA", (96, 20), bg)
            xx = 3
            for i, k in enumerate(kinds + ["backup"]):
                put(strip, heart(k), xx + CELL_W // 2, 18)
                xx += 15
            if grey:
                strip = strip.convert("L").convert("RGBA")
            ImageDraw.Draw(strip).rectangle((0, 0, 95, 19), outline=(70, 78, 100) if not grey else (90, 90, 90))
            im.alpha_composite(strip, (x0, y0 + 8 + j * 28))
    d.line((8, 12 + CELL_H * s + gap // 2, wd - 8, 12 + CELL_H * s + gap // 2), fill=SLATE)
    return im


# ---------------------------------------------------------------- the scene (game pixels)
P = dict(player=(132, 172), balls=((176, 140), (214, 137), (252, 134)), hit=(304, 168),
         walker=(402, 122), windup=(226, 244), freed=(352, 226), colleague=(428, 236),
         desk1=(52, 186), desk2=(248, 102), plant=(446, 96))


def sprites():
    s = dict(
        player=frame("speler", 4, 1), walker=frame("de-stagiair", 4, 2),
        windup=frame("de-klant-yell", 1), hit=frame("de-projectmanager", 4, 0),
        freed=frame("de-scrum-master", 4, 0), colleague=unpossess(frame("de-scrum-master", 4, 1)),
        ball=prop("projectiles/stressball.png"), desk1=prop("room/desk.png"),
        desk2=prop("room/workstation.png"), plant=prop("room/plant.png"))
    # the throw: a short arm reaching out to the right of the player's shoulder
    p = np.pad(s["player"], ((0, 0), (0, 8), (0, 0)))
    skin = (236, 178, 138, 255)
    p[36:39, 34:41] = skin
    p[35:40, 41:44] = skin
    s["player"] = p
    return s


def ball_with_rim(b, rim=SHOT_RIM, alpha=1.0):
    b = outline(pad(b, 1), rim)
    return b


def trail(d, x, y, col, n=3, step=5):
    for i in range(1, n + 1):
        d.rectangle((x - 8 - i * step, y - 6 + (i % 2), x - 8 - i * step + 2, y - 6 + (i % 2)), fill=col)


# ---------------------------------------------------------------- A: crisp, more contrast
def floor_a():
    im = Image.open(THEME / "room" / "base.png").convert("RGBA")
    a = np.asarray(im).copy()
    a[:57] = saturate(a[:57], 0.8, 0.8)
    a[:, :17] = saturate(a[:, :17], 0.8, 0.8)
    a[:, 464:] = saturate(a[:, 464:], 0.8, 0.8)
    ys, xs = np.mgrid[57:264, 17:464]
    tile = ((xs - 17) // 24 + (ys - 57) // 24) % 2
    fl = np.where(tile[..., None] == 0, (38, 43, 60), (42, 48, 67)).astype(float)
    seam = ((xs - 17) % 24 == 0) | ((ys - 57) % 24 == 0)
    fl[seam] = (31, 35, 50)
    # a quiet two-step vignette instead of big light cones
    dx = np.abs(xs - 240) / 223
    dy = np.abs(ys - 160) / 103
    far = np.maximum(dx, dy)
    fl *= np.where(far > 0.93, 0.8, np.where(far > 0.8, 0.9, 1.0))[..., None]
    # small pools right under the two panels
    for lx in (120, 360):
        pool = (((xs - lx) / 46.0) ** 2 + ((ys - 60) / 20.0) ** 2) < 1
        fl[pool] = fl[pool] * 1.12 + 3
    a[57:264, 17:464, :3] = np.clip(fl, 0, 255)
    return Image.fromarray(a)


def render_a():
    rng = np.random.default_rng(17)
    s = sprites()
    im = floor_a()
    d = ImageDraw.Draw(im)
    zone(im, P["windup"][0] - 40, P["windup"][1] - 16, 34, 13)
    calm = lambda a: saturate(a, 0.8, 0.88)
    pop = lambda a: outline(pad(saturate(a, 1.3, 1.04)), INK)
    for k in ("desk2", "plant", "desk1"):
        shadow(im, P[k][0], P[k][1] - 1, s[k].shape[1] // 2 - 1, 2)
        put(im, outline(pad(calm(s[k]), 1), INK), *P[k])
    # player shots: the object with a light rim, set back
    for bx, by in P["balls"]:
        trail(d, bx, by, SHOT_RIM)
        put(im, ball_with_rim(s["ball"]), bx, by)
    order = sorted(("player", "walker", "windup", "hit", "colleague"), key=lambda k: P[k][1])
    put(im, glitch(s["freed"], rng), *P["freed"])
    glitch_bits(d, rng, P["freed"][0], P["freed"][1] - 30)
    for k in order:
        x, y = P[k]
        a = pop(s[k])
        shadow(im, x, y - 1, 13)
        if k == "windup":
            a = outline(pad(squash(pop(s[k]), 1.1, 0.92), 1), PAPER)  # squash + a white flash rim: the tell
            for i in (-9, 0, 9):
                d.line((x + i + 6, y - 64, x + i + 6 + (i // 4), y - 70), fill=PAPER)
        if k == "hit":
            a = rotate(a, -13)
            fl = a.copy()
            fl[a[..., 3] > 0, :3] = (fl[a[..., 3] > 0, :3] * 0.72 + 255 * 0.28).astype(np.uint8)
            a = outline(pad(fl, 1), INK)
            x += 4
        put(im, a, x, y)
        if k == "hit":
            star(d, x - 16, y - 34, 8, PAPER, INK)
            put(im, ball_with_rim(s["ball"]), x - 22, y - 44)
        if k == "colleague":
            confused(d, x + 6, y - 78, PAPER, INK)
    hud(im, INK, edge_col=(60, 68, 90))
    return im


# ---------------------------------------------------------------- B: late-shift noir
COOL = np.array([(7, 9, 18), (11, 16, 30), (17, 27, 45), (25, 43, 62), (38, 70, 84),
                 (66, 120, 116), (124, 190, 160), (206, 246, 208)], float)
WARM = np.array([(7, 9, 18), (26, 15, 20), (58, 30, 22), (104, 56, 24), (166, 96, 32),
                 (226, 150, 54), (250, 200, 96), (255, 236, 170)], float)
RIM_COOL = (150, 240, 200)
RIM_WARM = (255, 190, 90)
LAMPS = ((P["desk1"][0] + 12, P["desk1"][1] - 30), (P["desk2"][0] - 24, P["desk2"][1] - 34))
TUBE = (360, 30)


def noir_sprite(a, light_dx, rim, keep=0.3):
    """A silhouette with a one-pixel rim on the lit side; orange and teal stay as signals."""
    a = pad(a, 2)
    al = a[..., 3] > 0
    rgb = a[..., :3].astype(float)
    out = np.clip(np.array((12, 15, 28)) + rgb * keep, 0, 255)
    orange = al & (rgb[..., 0] > 190) & (rgb[..., 1] > 80) & (rgb[..., 1] < 190) & (rgb[..., 2] < 90)
    out[orange] = rgb[orange] * 0.85
    t = teal_mask(a)
    out[t] = rgb[t]
    side = np.roll(al, -light_dx, axis=1)
    up = np.roll(al, 1, axis=0)
    lit = al & (~side | ~up) & ~t
    out[lit] = rim
    res = a.copy()
    res[..., :3] = out
    return res


def render_b():
    rng = np.random.default_rng(17)
    s = sprites()
    # albedo: the room with the furniture, then relit in two ramps
    alb = Image.open(THEME / "room" / "base.png").convert("RGBA")
    for k in ("desk2", "plant", "desk1"):
        put(alb, s[k], *P[k])
    lum = np.asarray(alb.convert("L")).astype(float) / 255
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    # one working tube (a cone on the floor), one dead one that only glows
    spread = 34 + 0.52 * np.clip(ys - TUBE[1], 0, None)
    cone = np.exp(-((xs - TUBE[0]) / spread) ** 2) * np.clip(1.15 - (ys - TUBE[1]) / 330, 0, 1)
    dead = 0.16 * np.exp(-(((xs - 120) / 50) ** 2 + ((ys - 34) / 34) ** 2))
    cool = cone + dead
    warm = np.zeros_like(cool)
    for lx, ly in LAMPS:
        dist = np.hypot(xs - lx, (ys - ly) * 1.5)
        warm = np.maximum(warm, np.clip(1 - dist / 96, 0, 1) ** 1.4)
    # cast shadows, away from the light that reaches each figure
    sh = Image.new("L", (W, H), 0)
    casts = dict(player=(1, 0.55), hit=(-0.5, 0.5), walker=(0.45, 0.45), windup=(-0.9, 0.4), colleague=(0.6, 0.5))
    for k, (shear, flat) in casts.items():
        a = s[k]
        m = Image.fromarray(((a[..., 3] > 0) * 255).astype(np.uint8)).transpose(Image.FLIP_TOP_BOTTOM)
        hh = int(a.shape[0] * flat)
        m = m.resize((a.shape[1], hh), Image.NEAREST)
        ww = a.shape[1] + int(abs(shear) * hh) + 2
        off = 0 if shear > 0 else abs(shear) * hh
        m = m.transform((ww, hh), Image.AFFINE, (1, -shear, -off, 0, 1, 0), Image.NEAREST)
        sh.paste(255, (int(P[k][0] - a.shape[1] // 2 - off), P[k][1] - 2), m)
    shade = 1 - 0.62 * (np.asarray(sh).astype(float) / 255)
    bright = np.clip((lum * 1.5 + 0.1) * (0.2 + 1.5 * cool + 1.7 * warm) * shade, 0, 1)
    idx = np.clip((bright ** 0.8 * 7.999).astype(int), 0, 7)
    img = np.where((warm * 1.15 > cool)[..., None], WARM[idx], COOL[idx])
    # the tubes themselves and the lamp heads
    im = Image.fromarray(np.dstack([img, np.full((H, W), 255)]).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle((TUBE[0] - 22, 22, TUBE[0] + 22, 26), fill=(206, 246, 208))
    d.rectangle((120 - 22, 22, 120 + 22, 26), fill=(38, 70, 84))
    d.rectangle((120 + 6, 22, 120 + 12, 26), fill=(124, 190, 160))  # the flicker
    for lx, ly in LAMPS:
        d.line((lx + 7, ly + 14, lx + 7, ly + 4, lx + 2, ly), fill=(7, 9, 18))
        d.polygon(((lx - 4, ly + 3), (lx + 4, ly + 3), (lx + 2, ly - 2), (lx - 2, ly - 2)), fill=(58, 30, 22))
        d.line((lx - 3, ly + 4, lx + 3, ly + 4), fill=(255, 236, 170))
    zone(im, P["windup"][0] - 40, P["windup"][1] - 16, 34, 13)
    for bx, by in P["balls"]:
        trail(d, bx, by, SHOT_RIM, n=4)
        put(im, outline(pad(saturate(s["ball"], 0.9, 0.95), 1), SHOT_RIM), bx, by)
    put(im, glitch(s["freed"], rng, keep=0.55), *P["freed"])
    glitch_bits(d, rng, P["freed"][0], P["freed"][1] - 30, n=60)
    look = dict(player=(-1, RIM_WARM), walker=(-1, RIM_COOL), windup=(1, RIM_COOL),
                hit=(1, RIM_COOL), colleague=(-1, RIM_COOL))
    for k in sorted(look, key=lambda k: P[k][1]):
        x, y = P[k]
        a = noir_sprite(s[k], *look[k], keep=0.6 if k == "player" else 0.3)
        if k == "windup":
            a = outline(pad(squash(a, 1.1, 0.92), 1), MAGENTA)
            for i in (-9, 0, 9):
                d.line((x + i + 6, y - 64, x + i + 6 + (i // 4), y - 70), fill=MAGENTA)
        if k == "hit":
            a = rotate(a, -13)
            a = outline(pad(a, 1), PAPER)  # the hit flash: a full white rim for one frame
            x += 4
        put(im, a, x, y)
        if k == "hit":
            star(d, x - 16, y - 34, 8, PAPER, (7, 9, 18))
            put(im, outline(pad(s["ball"], 1), SHOT_RIM), x - 22, y - 44)
        if k == "colleague":
            confused(d, x + 6, y - 78, PAPER, (7, 9, 18))
    # the possessed glow: teal eyes and earpieces bleed one pixel into the dark
    arr = np.asarray(im).astype(float)
    t = (np.abs(arr[..., :3] - np.array(TEAL)).sum(-1) < 12).astype(float)
    t[:20] = 0
    halo = np.zeros_like(t)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if abs(dx) + abs(dy) <= 2:
                halo = np.maximum(halo, np.roll(np.roll(t, dy, 0), dx, 1) * (0.5 if abs(dx) + abs(dy) == 1 else 0.25))
    halo[t > 0] = 0
    arr[..., :3] = arr[..., :3] * (1 - halo[..., None]) + np.array(TEAL) * halo[..., None]
    im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    hud(im, (7, 9, 18), edge_col=(25, 43, 62), slots=((17, 27, 45), (38, 70, 84)))
    return im


# ---------------------------------------------------------------- C: bright cartoon (240x135, doubled)
C_INK = (58, 40, 52)
SKIN = (250, 206, 168)


def toon(kind, pose, possessed=True):
    """A chunky colleague from primitives on a 48x52 canvas, feet at (24, 48)."""
    im = Image.new("RGBA", (48, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, fy = 24, 48
    look = dict(mike=((255, 140, 32), (58, 132, 196), (52, 62, 96)),
                klant=((196, 196, 200), (214, 188, 140), (120, 86, 60)),
                pm=((92, 56, 44), (64, 62, 84), (44, 44, 62)),
                stagiair=((140, 88, 52), (200, 204, 214), (60, 66, 92)),
                scrum=((122, 76, 46), (72, 160, 84), (84, 110, 150)))[kind]
    hair, shirt, pants = look
    shoe = (70, 52, 60)
    # legs
    lift = 3 if pose == "walk" else 0
    d.rectangle((cx - 6, fy - 8, cx - 2, fy - 1), fill=pants)
    d.rectangle((cx + 1, fy - 8 - lift, cx + 5, fy - 1 - lift), fill=pants)
    d.rectangle((cx - 7, fy - 2, cx - 2, fy - 1), fill=shoe)
    d.rectangle((cx + 1, fy - 2 - lift, cx + 6, fy - 1 - lift), fill=shoe)
    # body
    d.rounded_rectangle((cx - 8, fy - 21, cx + 7, fy - 7), radius=3, fill=shirt)
    if kind == "mike":
        d.line((cx - 3, fy - 20, cx - 1, fy - 14, cx + 2, fy - 20), fill=(255, 159, 28))
        d.rectangle((cx - 2, fy - 14, cx + 1, fy - 11), fill=PAPER)
    if kind == "klant":
        d.line((cx, fy - 20, cx, fy - 8), fill=(160, 134, 96))
    if kind == "pm":
        d.rectangle((cx - 2, fy - 20, cx + 1, fy - 15), fill=PAPER)

    def arm(pts, hand=3, col=shirt):
        d.line(pts, fill=col, width=4)
        hx, hy = pts[-2:]
        d.ellipse((hx - hand + 1, hy - hand + 1, hx + hand - 1, hy + hand - 1), fill=SKIN)

    if pose == "throw":
        arm((cx - 7, fy - 18, cx - 12, fy - 13))
        arm((cx + 6, fy - 18, cx + 15, fy - 21))
    elif pose == "walk":
        arm((cx - 7, fy - 18, cx - 11, fy - 12))
        arm((cx + 6, fy - 18, cx + 11, fy - 14))
        d.rectangle((cx + 10, fy - 19, cx + 14, fy - 14), fill=PAPER)  # the coffee cup
        d.rectangle((cx + 10, fy - 17, cx + 14, fy - 16), fill=(160, 110, 70))
    elif pose == "windup":
        arm((cx - 7, fy - 18, cx - 13, fy - 15))
        arm((cx + 6, fy - 18, cx + 12, fy - 27, cx + 11, fy - 37), hand=4)
    elif pose == "flinch":
        arm((cx - 7, fy - 18, cx - 14, fy - 24))
        arm((cx + 6, fy - 18, cx + 13, fy - 24))
    elif pose == "confused":
        arm((cx - 7, fy - 18, cx - 10, fy - 11))
        arm((cx + 6, fy - 18, cx + 12, fy - 22, cx + 9, fy - 30))
    # head
    hb = (cx - 11, fy - 42, cx + 10, fy - 20)
    d.ellipse(hb, fill=SKIN)
    if kind == "mike":
        d.chord(hb, 185, 355, fill=hair)
        for i, x in enumerate(range(cx - 10, cx + 8, 4)):
            d.polygon(((x, fy - 38), (x + 2, fy - 46 + (i % 2)), (x + 5, fy - 38)), fill=hair)
        d.arc((cx - 13, fy - 44, cx + 12, fy - 22), 180, 360, fill=(40, 44, 60), width=2)
        d.rectangle((cx - 14, fy - 34, cx - 11, fy - 28), fill=(40, 44, 60))
        d.line((cx - 12, fy - 28, cx - 9, fy - 24, cx - 5, fy - 24), fill=(40, 44, 60))
    elif kind == "klant":
        d.rectangle((cx - 12, fy - 35, cx - 10, fy - 29), fill=hair)
        d.rectangle((cx + 9, fy - 35, cx + 11, fy - 29), fill=hair)
    elif kind == "pm":
        d.chord(hb, 180, 360, fill=hair)
        d.ellipse((cx - 5, fy - 49, cx + 4, fy - 40), fill=hair)
    elif kind == "stagiair":
        d.chord(hb, 180, 360, fill=hair)
        for x in range(cx - 11, cx + 8, 5):
            d.ellipse((x, fy - 45, x + 6, fy - 38), fill=hair)
    elif kind == "scrum":
        d.chord(hb, 185, 355, fill=hair)
        d.chord(hb, 20, 160, fill=hair)
    # face
    ey = fy - 32
    eye = TEAL if possessed else C_INK
    if pose == "flinch":
        d.line((cx - 7, ey - 1, cx - 4, ey + 1, cx - 7, ey + 3), fill=C_INK)
        d.line((cx + 5, ey - 1, cx + 2, ey + 1, cx + 5, ey + 3), fill=C_INK)
        d.ellipse((cx - 2, ey + 5, cx + 1, ey + 8), fill=C_INK)
    else:
        for x in (cx - 6, cx + 2):
            if possessed:
                d.rectangle((x - 1, ey - 1, x + 3, ey + 3), fill=PAPER)
            d.rectangle((x, ey, x + 2, ey + 2), fill=eye)
        if kind == "klant":
            d.rectangle((cx - 8, ey - 2, cx - 2, ey + 4), outline=C_INK)
            d.rectangle((cx, ey - 2, cx + 6, ey + 4), outline=C_INK)
        if pose == "windup":
            d.rectangle((cx - 3, ey + 6, cx + 2, ey + 9), fill=C_INK)
            d.line((cx - 8, ey - 5, cx - 3, ey - 3), fill=C_INK)
            d.line((cx + 7, ey - 5, cx + 2, ey - 3), fill=C_INK)
        elif pose == "confused":
            d.line((cx - 3, ey + 7, cx - 1, ey + 6, cx + 1, ey + 7, cx + 3, ey + 6), fill=C_INK)
        elif kind != "scrum":
            d.line((cx - 2, ey + 7, cx + 1, ey + 7), fill=C_INK)
    return np.asarray(im).copy()


def render_c():
    rng = np.random.default_rng(17)
    w, h, band = W // 2, H // 2, 20
    im = Image.new("RGBA", (w, h), (236, 222, 194, 255))
    d = ImageDraw.Draw(im)
    top = band + 20
    # floor: two warm tones, big tiles
    for ty in range(top, h, 16):
        for tx in range(0, w, 16):
            if ((tx // 16) + (ty - top) // 16) % 2:
                d.rectangle((tx, ty, tx + 15, ty + 15), fill=(228, 211, 180))
    # wall, skirting, two windows, a clock
    d.rectangle((0, band, w, top), fill=(190, 226, 214))
    d.rectangle((0, top - 3, w, top), fill=(240, 236, 224))
    d.line((0, top, w, top), fill=C_INK)
    for wx in (40, 160):
        d.rectangle((wx, band + 3, wx + 34, top - 6), fill=(170, 220, 246), outline=C_INK)
        d.polygon(((wx + 5, top - 7), (wx + 13, band + 4), (wx + 19, band + 4), (wx + 11, top - 7)), fill=(226, 244, 252))
        d.line((wx + 17, band + 3, wx + 17, top - 6), fill=C_INK)
    d.ellipse((112, band + 3, 122, band + 13), fill=PAPER, outline=C_INK)
    d.line((117, band + 8, 117, band + 5), fill=C_INK)
    d.line((117, band + 8, 119, band + 8), fill=C_INK)

    q = lambda k: (P[k][0] // 2, P[k][1] // 2 + (14 if k == "walker" else 6))

    def blob(x, y, rx, ry=2):
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse((x - rx, y - ry, x + rx, y + ry), fill=(120, 90, 70, 70))
        im.alpha_composite(lay)

    def desk(x, y, wd):
        blob(x, y, wd // 2 + 1, 2)
        d.rectangle((x - wd // 2 + 2, y - 8, x - wd // 2 + 4, y), fill=(176, 120, 70), outline=C_INK)
        d.rectangle((x + wd // 2 - 4, y - 8, x + wd // 2 - 2, y), fill=(176, 120, 70), outline=C_INK)
        d.rounded_rectangle((x - wd // 2, y - 13, x + wd // 2, y - 6), radius=2, fill=(232, 178, 112), outline=C_INK)
        d.line((x - wd // 2 + 2, y - 11, x + wd // 2 - 2, y - 11), fill=(250, 208, 150))
        for mx in ((x,) if wd < 30 else (x - 10, x + 10)):
            d.rectangle((mx - 1, y - 16, mx + 1, y - 13), fill=(110, 116, 140), outline=C_INK)
            d.rounded_rectangle((mx - 7, y - 26, mx + 7, y - 15), radius=1, fill=(88, 96, 124), outline=C_INK)
            d.rectangle((mx - 5, y - 24, mx + 5, y - 18), fill=(150, 214, 240))
            d.line((mx - 4, y - 19, mx, y - 23), fill=(220, 242, 250))

    desk(*q("desk2"), 44)
    desk(*q("desk1"), 22)
    px, py = q("plant")
    blob(px, py, 6)
    d.polygon(((px - 5, py - 8), (px + 5, py - 8), (px + 3, py), (px - 3, py)), fill=(214, 120, 84), outline=C_INK)
    for ox, oy in ((-4, -13), (3, -14), (0, -18)):
        d.ellipse((px + ox - 4, py + oy - 4, px + ox + 4, py + oy + 4), fill=(96, 190, 110), outline=C_INK)
    d.ellipse((px - 3, py - 16, px + 3, py - 10), fill=(96, 190, 110))

    wx, wy = q("windup")
    zone(im, wx - 20, wy - 7, 18, 7)

    def ballc(x, y):
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 214, 64), outline=C_INK)
        d.point((x - 1, y - 1), fill=PAPER)

    for bx, by in P["balls"]:
        x, y = bx // 2, by // 2 + 3
        d.line((x - 11, y - 1, x - 6, y - 1), fill=PAPER)
        d.line((x - 9, y + 2, x - 6, y + 2), fill=PAPER)
        ballc(x, y)

    fx, fy = q("freed")
    put(im, glitch(toon("scrum", "flinch")[4:], rng, keep=0.6), fx, fy)
    glitch_bits(d, rng, fx, fy - 20, n=26, unit=1, spread=(22, 22))

    cast = dict(player=("mike", "throw", False), walker=("stagiair", "walk", True),
                windup=("klant", "windup", True), hit=("pm", "flinch", True),
                colleague=("scrum", "confused", False))
    for k in sorted(cast, key=lambda k: P[k][1]):
        x, y = q(k)
        a = toon(*cast[k])
        blob(x, y - 1, 9)
        if k == "hit":
            a = rotate(a, -14)
            x += 3
        a = outline(pad(a, 1), C_INK, eight=True)
        if k == "windup":
            a = outline(pad(a, 1), MAGENTA)
        put(im, a, x, y + (6 if k == "hit" else 4))
        if k == "windup":
            for i in (-6, 0, 6):
                d.line((x + i + 8, y - 44, x + i + 8 + i // 3, y - 48), fill=MAGENTA)
        if k == "hit":
            star(d, x - 11, y - 22, 6, (255, 240, 150), C_INK)
            ballc(x - 14, y - 30)
        if k == "colleague":
            confused(d, x + 6, y - 50, PAPER, C_INK)
    cpal = dict(ink=C_INK, red=(240, 78, 84), ring=(170, 150, 150), hollow=(250, 240, 222),
                amber=(255, 208, 64), over=(140, 130, 176), over_lo=(108, 98, 150))
    hud(im, (252, 244, 228), band_h=band, pal=cpal, edge_col=C_INK,
        slots=((236, 222, 194), C_INK))
    return im.resize((W, H), Image.NEAREST)


# ---------------------------------------------------------------- output
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    shots = dict(A=("art-A-crisp.png", render_a()), B=("art-B-noir.png", render_b()),
                 C=("art-C-cartoon.png", render_c()))
    for name, im in shots.values():
        im.convert("RGB").resize((W * 3, H * 3), Image.NEAREST).save(OUT / name, optimize=True)
    # the comparison strip: the three at 2x, labelled A/B/C only
    font = ImageFont.truetype(str(THEME / "fonts" / "Silkscreen-Regular.ttf"), 32)
    s, gap, lab = 2, 12, 44
    strip = Image.new("RGB", (3 * W * s + 4 * gap, H * s + lab + gap), INK)
    d = ImageDraw.Draw(strip)
    for i, (letter, (_, im)) in enumerate(shots.items()):
        x = gap + i * (W * s + gap)
        d.text((x + 2, 2), letter, font=font, fill=PAPER)
        strip.paste(im.convert("RGB").resize((W * s, H * s), Image.NEAREST), (x, lab))
    strip.save(OUT / "art-options.png", optimize=True)
    hearts_sheet().convert("RGB").save(OUT / "hearts-v17.png", optimize=True)
    for f in sorted(OUT.glob("*.png")):
        print(f.relative_to(REPO), Image.open(f).size)


if __name__ == "__main__":
    main()
