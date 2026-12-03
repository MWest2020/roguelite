"""Compose the Theme B style frames: post effects, HUD, labels, death screens, contact sheet.

All player-facing text is drawn here (never by the image model), so the Dutch is exact.
Inputs: the generated images in raw/ (see provenance.yml) and the OFL fonts VT323, Fredoka,
Space Grotesk and IBM Plex Mono from github.com/google/fonts in $FONTS (default ./fonts).
Run from anywhere: FONTS=<dir> python3 art/style-frames/compose.py <repo root>  (needs Pillow)
"""
import os
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

S = Path(__file__).resolve().parent
GEN = S / "raw"
FONTS = Path(os.environ.get("FONTS", S / "fonts"))
REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else S.parent.parent
OUT = REPO / "art" / "style-frames"

# Palette (docs/explanation/style-guide-b.md)
INK = (20, 18, 28)
NIGHT = (30, 34, 48)
SLATE = (59, 69, 88)
PAPER = (244, 241, 232)
TL = (232, 245, 200)
ORANGE = (255, 159, 28)
SHOT = (168, 240, 255)
MAGENTA = (255, 46, 136)
TEAL = (45, 226, 196)
VIOLET = (107, 63, 216)
VOID = (26, 16, 51)
UP_ON = (155, 229, 100)
UP_OFF = (58, 63, 78)
FIREWALL = (77, 163, 255)
RED = (229, 72, 77)
GLITCH_C = (0, 229, 255)
GLITCH_R = (255, 59, 92)

HUD_H = 60
# player centres in the generated gameplay frames (checked by eye)
PLAYER = {"a": (688, 470), "b": (690, 458), "c": (688, 548)}


def font(name, size, wght=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if wght is not None:
        axes = f.get_variation_axes()
        f.set_variation_by_axes([wght if a["name"] == b"Weight" else a["default"] for a in axes])
    return f


def F(direction, role, size):
    if direction == "a":
        # a terminal pixel face: clean euro sign, exact letters, fits the helpdesk
        return font("VT323-Regular.ttf", round(size * 1.35))
    if role == "mono":  # the tabular face for numbers and codes (B and C)
        return font("IBMPlexMono-Bold.ttf", size)
    if direction == "b":
        return font("Fredoka%5Bwdth,wght%5D.ttf", size, 650 if role == "bold" else 500)
    if role == "mono":
        return font("IBMPlexMono-Bold.ttf", size)
    return font("SpaceGrotesk%5Bwght%5D.ttf", size, 600 if role == "bold" else 450)


# ---------------------------------------------------------------- post effects

def pixel_snap(im, factor=4, colors=64):
    """Direction A: put the frame on a real pixel grid with a limited palette."""
    w, h = im.size
    small = im.resize((w // factor, h // factor), Image.Resampling.BOX)
    small = small.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")
    return small.resize((w // factor * factor, h // factor * factor), Image.Resampling.NEAREST)


def crt(im, seed=7, slices=5, top=0, avoid=(), ranges=None, keep=()):
    """Direction C: scanlines, chromatic offset, a few displaced glitch slices.

    In the game this is a shader with an accessibility switch (spec section 11)."""
    rnd = random.Random(seed)
    im = im.convert("RGB")
    orig = im.copy()
    r, g, b = im.split()
    r = ImageChops.offset(r, 2, 0)
    b = ImageChops.offset(b, -2, 0)
    im = Image.merge("RGB", (r, g, b))
    # keep: boxes without colour split (HUD, the player and hitbox); in the engine the whole
    # CRT/glitch pass runs on the world layer only, so bullets stay clean as well
    for box in keep:
        im.paste(orig.crop(box), box[:2])
    w, h = im.size
    for _ in range(slices):
        sh = rnd.randint(3, 12)
        for _try in range(50):
            lo, hi = rnd.choice(ranges) if ranges else (top + 20, h - 30)
            y = rnd.randint(lo, hi)
            if all(y + sh < a - 70 or y > a + 70 for a in avoid):
                break
        else:
            continue
        dx = rnd.choice([-1, 1]) * rnd.randint(8, 28)
        band = im.crop((0, y, w, y + sh))
        im.paste(ImageChops.offset(band, dx, 0), (0, y))
    lines = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(lines)
    for y in range(0, h, 3):
        d.line([(0, y), (w, y)], fill=38)
    dark = Image.new("RGB", im.size, (0, 0, 0))
    im = Image.composite(dark, im, lines)
    # vignette
    vig = Image.new("L", im.size, 0)
    dv = ImageDraw.Draw(vig)
    dv.rectangle([0, 0, w, h], outline=90, width=18)
    vig = vig.filter(ImageFilter.GaussianBlur(40))
    return Image.composite(dark, im, vig)


# ---------------------------------------------------------------- HUD pieces

def power_symbol(d, cx, cy, r, color, width):
    d.arc([cx - r, cy - r, cx + r, cy + r], start=-60, end=240, fill=color, width=width)
    d.line([(cx, cy - r - width // 2), (cx, cy - width // 3)], fill=color, width=width)


def shield(d, x, y, w, h, fill, outline, ow):
    pts = [(x, y), (x + w, y), (x + w, y + h * 0.55), (x + w / 2, y + h), (x, y + h * 0.55)]
    d.polygon(pts, fill=fill, outline=outline, width=ow)
    # brick line: a firewall is a wall
    d.line([(x + 3, y + h * 0.33), (x + w - 3, y + h * 0.33)], fill=outline, width=max(1, ow // 2))
    d.line([(x + w / 2, y + 2), (x + w / 2, y + h * 0.33)], fill=outline, width=max(1, ow // 2))


def bean(d, x, y, s, fill, outline, ow):
    d.ellipse([x, y, x + s, y + s * 1.3], fill=fill, outline=outline, width=ow)
    d.arc([x + s * 0.25, y + s * 0.1, x + s * 0.75, y + s * 1.2], start=250, end=110, fill=outline, width=ow)


def postit(d, x, y, s, fill, outline, ow):
    d.polygon([(x, y), (x + s, y), (x + s, y + s * 0.7), (x + s * 0.7, y + s), (x, y + s)], fill=fill, outline=outline, width=ow)


def floppy(d, x, y, s, fill, outline, ow):
    d.rectangle([x, y, x + s, y + s], fill=fill, outline=outline, width=ow)
    d.rectangle([x + s * 0.22, y, x + s * 0.78, y + s * 0.35], fill=(200, 205, 215), outline=outline, width=max(1, ow // 2))
    d.rectangle([x + s * 0.18, y + s * 0.55, x + s * 0.82, y + s], fill=PAPER, outline=outline, width=max(1, ow // 2))


def text(d, xy, s, f, fill, stroke=0, stroke_fill=INK, anchor="la"):
    d.text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor=anchor)


def draw_hud(direction, im):
    """HUD in the top band. Values are mock values; the strings are the real Dutch UI strings.

    Direction A draws its shapes at half resolution (on a 2x pixel grid) and its text afterwards
    at full resolution in a pixel typeface, so the letters stay crisp and exact."""
    w = im.size[0]
    sc = 2 if direction == "a" else 1
    k = 1.0 / sc
    H = HUD_H // sc
    bgcol = {"a": INK, "b": NIGHT, "c": (16, 18, 30)}[direction]
    hud = Image.new("RGB", (w // sc, H), bgcol)
    d = ImageDraw.Draw(hud)
    if direction == "a":
        d.rectangle([0, H - 2, w // sc, H - 1], fill=SLATE)
        ow = 1
    elif direction == "b":
        d.rectangle([0, HUD_H - 4, w, HUD_H], fill=INK)
        ow = 3
    else:
        d.line([(0, HUD_H - 1), (w, HUD_H - 1)], fill=GLITCH_C, width=1)
        ow = 2
    deferred = []
    stroke = 3 if direction == "b" else 0

    def T(xy, s, role, size, fill, anchor="la", st=None):
        st = stroke if st is None else st
        if direction == "a":
            deferred.append(((xy[0] * sc, xy[1] * sc), s, role, size, fill, anchor))
        else:
            text(d, xy, s, F(direction, role, size), fill, stroke=st, anchor=anchor)

    def P(v):
        return int(v * k)

    x = P(18)
    # uptime: 6 segments, 4 up; empty segments are hollow/dark so state reads without colour
    T((x, P(4)), "UPTIME", "bold", 14, PAPER, st=2 if direction == "b" else 0)
    seg_w, seg_h, gap = P(16), P(22), P(5)
    for i in range(6):
        x0 = x + i * (seg_w + gap)
        box = [x0, P(28), x0 + seg_w, P(28) + seg_h]
        on = i < 4
        if direction == "b":
            d.rounded_rectangle(box, radius=4, fill=UP_ON if on else UP_OFF, outline=INK, width=ow)
        elif direction == "c":
            d.rectangle(box, fill=UP_ON if on else None, outline=UP_ON if on else (120, 130, 150), width=ow)
        else:
            d.rectangle(box, fill=UP_ON if on else UP_OFF, outline=PAPER if on else (110, 118, 134), width=1)
    x = x + 6 * (seg_w + gap) + P(16)
    # firewall: 2 shields
    T((x, P(4)), "FIREWALL", "bold", 14, PAPER, st=2 if direction == "b" else 0)
    for i in range(2):
        shield(d, x + i * P(28), P(28), P(22), P(26), FIREWALL, INK if direction != "c" else (200, 230, 255), ow)
    x += P(104)
    # active item: power button with 6 charges (4 charged)
    slot, y0 = P(46), P(7)
    if direction == "b":
        d.rounded_rectangle([x, y0, x + slot, y0 + slot], radius=8, fill=SLATE, outline=INK, width=ow)
    elif direction == "a":
        d.rectangle([x, y0, x + slot, y0 + slot], fill=SLATE, outline=PAPER, width=1)
    else:
        d.rectangle([x, y0, x + slot, y0 + slot], outline=GLITCH_C, width=2)
    power_symbol(d, x + slot // 2, y0 + slot // 2 + P(1), P(13), SHOT, max(2, P(4)) if direction != "a" else 2)
    px = x + slot + P(8)
    for i in range(6):
        cy = y0 + i * P(8)
        box = [px, cy, px + P(12), cy + P(5)]
        if direction == "b":
            d.rounded_rectangle(box, radius=2, fill=SHOT if i >= 2 else UP_OFF, outline=INK, width=2)
        elif direction == "a":
            d.rectangle(box, fill=SHOT if i >= 2 else UP_OFF)
        else:
            d.rectangle(box, fill=SHOT if i >= 2 else None, outline=SHOT, width=1)
    x = px + P(40)
    # pickups: coffee vouchers (beans), password post-its (keys), rm -rf floppies (bombs)
    icons = [(bean, (120, 78, 48), "12"), (postit, (255, 214, 64), "3"), (floppy, (70, 80, 110), "2")]
    for fn, col, n in icons:
        fn(d, x, P(17), P(22), col, INK if direction != "c" else PAPER, max(1, ow - 1))
        T((x + P(32), P(15)), n, "mono" if direction == "c" else "bold", 24, PAPER)
        x += P(84)
    # cloud invoice, top right
    label, amount = "Verbruik deze maand:", "€ 0,00"
    fl = F(direction, "regular" if direction != "b" else "bold", 15 if direction != "a" else 16)
    fa = F(direction, "mono" if direction == "c" else "bold", 24)
    pw = int((max(d.textlength(label, font=fl), d.textlength(amount, font=fa)) + 30) * k)
    x1 = w // sc - P(14)
    x0 = x1 - pw
    y1 = H - P(5)
    if direction == "c":
        d.rectangle([x0, P(4), x1, y1], outline=PAPER, width=1)
        d.rectangle([x0, P(4), x0 + 4, y1], fill=GLITCH_C)
        ink, amt = PAPER, (255, 230, 120)
    else:
        pts = [(x0, P(3)), (x1, P(3)), (x1, y1)]
        step = P(8) if direction == "b" else 3
        xx, up = x1, True
        while xx > x0:
            xx = max(x0, xx - step)
            pts.append((xx, y1 - (P(4) if up else 0)))
            up = not up
        d.polygon(pts, fill=PAPER, outline=INK if direction == "b" else None, width=ow if direction == "b" else 1)
        ink = amt = INK
    T((x0 + P(14), P(6)), label, "regular" if direction != "b" else "bold", 15 if direction != "a" else 16, ink, st=0)
    T((x1 - P(14), P(24)), amount, "mono" if direction == "c" else "bold", 24, amt, anchor="ra", st=0)
    if sc != 1:
        hud = hud.resize((w, HUD_H), Image.Resampling.NEAREST)
        d = ImageDraw.Draw(hud)
        d.fontmode = "1"
        for xy, s, role, size, fill, anchor in deferred:
            text(d, xy, s, F("a", role, size), fill, anchor=anchor)
    im.paste(hud, (0, 0))
    return im


def hitbox(im, cx, cy, direction):
    """The engine always draws the player's hitbox: a white core with a dark ring."""
    d = ImageDraw.Draw(im)
    if direction == "a":
        # a 4x4 game-pixel white core, a 1 game-pixel ink ring and an orange ring, on the grid
        cx, cy = cx // 4 * 4, cy // 4 * 4
        d.rectangle([cx - 20, cy - 20, cx + 19, cy + 19], outline=ORANGE, width=4)
        d.rectangle([cx - 12, cy - 12, cx + 11, cy + 11], fill=INK)
        d.rectangle([cx - 8, cy - 8, cx + 7, cy + 7], fill=(255, 255, 255))
        return
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=INK)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 255, 255))
    d.ellipse([cx - 17, cy - 17, cx + 17, cy + 17], outline=ORANGE, width=2)


def gameplay(direction, src="gameplay", player=None):
    im = Image.open(GEN / f"{direction}-{src}.jpg").convert("RGB")
    if direction == "a":
        im = pixel_snap(im)
    im = draw_hud(direction, im)
    hitbox(im, *(player or PLAYER[direction]), direction)
    if direction == "c":
        # glitch slices stay on the walls: they must never cut through the player or enemy
        # projectiles (in the engine the glitch pass skips the bullet and player layers)
        px_, py_ = PLAYER["c"]
        im = crt(im, seed=11, top=HUD_H, avoid=(py_,), slices=4, ranges=[(80, 215), (730, 755)],
                 keep=((0, 0, im.size[0], HUD_H), (px_ - 40, py_ - 40, px_ + 40, py_ + 40)))
        hitbox(im, *(player or PLAYER[direction]), direction)  # the hitbox sits above every effect
    return im


# ---------------------------------------------------------------- sheets with labels

def blobs_x(im, n, thresh=34):
    """Find n horizontal blobs (icons/characters) against a flat background."""
    g = im.convert("RGB")
    w, h = g.size
    bg = g.getpixel((8, 8))
    small = g.resize((w // 4, h // 4))
    sw, sh = small.size
    px = small.load()
    cols = []
    ys = {}
    for x in range(sw):
        hit = [y for y in range(sh) if sum(abs(a - b) for a, b in zip(px[x, y], bg)) > thresh]
        cols.append(len(hit) > 1)
        ys[x] = hit
    runs, start = [], None
    for x, c in enumerate(cols + [False]):
        if c and start is None:
            start = x
        elif not c and start is not None:
            runs.append((start, x))
            start = None
    runs = [r for r in runs if r[1] - r[0] > 3]
    while len(runs) < n:  # split the widest run (two figures touching)
        i = max(range(len(runs)), key=lambda j: runs[j][1] - runs[j][0])
        a, b = runs[i]
        m = (a + b) // 2
        runs[i:i + 1] = [(a, m), (m, b)]
    while len(runs) > n:  # merge the closest pair
        gaps = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
        i = gaps.index(min(gaps))
        runs[i:i + 2] = [(runs[i][0], runs[i + 1][1])]
    out = []
    for a, b in runs:
        yy = [y for x in range(a, b) for y in ys[x]]
        out.append((a * 4, min(yy) * 4, b * 4, max(yy) * 4 + 4))
    return out


ITEMS = ["Aan/uit-knop", "Recursief Ticket", "Gemorste Koffie", "Rubber Duck", "Necronomicon.pdf", "Ctrl+Z"]
ENEMIES = ["De Klant", "De Projectmanager", "De Scrum Master", "De Stagiair"]
DEPTH = ["Verdieping 1–2", "Verdieping 3–4", "Verdieping 5"]


def label_strip(direction, im, names, n, boxes=None):
    boxes = boxes or blobs_x(im, n)
    w, h = im.size
    strip_h = 64
    out = Image.new("RGB", (w, h + strip_h), NIGHT if direction != "c" else (16, 18, 30))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    f = F(direction, "bold", 26 if direction != "a" else 24)
    if direction == "a":
        d.fontmode = "1"
    for (x0, y0, x1, y1), name in zip(boxes, names):
        cx = (x0 + x1) // 2
        text(d, (cx, h + 16), name, f, PAPER, stroke=3 if direction == "b" else 0, anchor="ma")
        if direction == "c":
            tw = d.textlength(name, font=f)
            d.line([(cx - tw / 2, h + 50), (cx + tw / 2, h + 50)], fill=GLITCH_C, width=2)
    return out, boxes


def items_sheet(direction):
    src = "a-items-v2" if direction == "a" else f"{direction}-items"
    im = Image.open(GEN / f"{src}.jpg").convert("RGB")
    boxes = blobs_x(im, 6)
    # crop the band with the icons and lay them out in equal slots
    top = max(0, min(b[1] for b in boxes) - 30)
    bot = min(im.size[1], max(b[3] for b in boxes) + 30)
    band_h = bot - top
    w = im.size[0]
    slot = w // 6
    bg = im.getpixel((8, 8))
    out = Image.new("RGB", (w, band_h), bg)
    new_boxes = []
    icons = []
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        icon = im.crop((x0 - 6, top, x1 + 6, bot))
        icons.append(im.crop((x0 - 4, y0 - 4, x1 + 4, y1 + 4)))
        ox = i * slot + (slot - icon.size[0]) // 2
        out.paste(icon, (ox, 0))
        new_boxes.append((i * slot, 0, (i + 1) * slot, band_h))
    if direction == "a":
        out = pixel_snap(out)
    sheet, _ = label_strip(direction, out, ITEMS, 6, boxes=new_boxes)
    if direction == "c":
        sheet = crt(sheet, seed=3, slices=2)
    return sheet, icons


# generated text that slipped through (rule: no text in generated art): clone sleeve over it
RETOUCH = {"b-lineup": [((640, 262, 664, 278), (0, 16))]}


def lineup_sheet(direction, kind="lineup", names=ENEMIES, n=4):
    im = Image.open(GEN / f"{direction}-{kind}.jpg").convert("RGB")
    for (x0, y0, x1, y1), (dx, dy) in RETOUCH.get(f"{direction}-{kind}", []):
        im.paste(im.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy)), (x0, y0))
    boxes = blobs_x(im, n)
    if direction == "a":
        im = pixel_snap(im)
    sheet, _ = label_strip(direction, im, names, n, boxes=boxes)
    if direction == "c":
        sheet = crt(sheet, seed=5, slices=2)
    return sheet


# ---------------------------------------------------------------- death screen

def death_screen(direction, game, icons):
    w, h = game.size
    bg = game.filter(ImageFilter.GaussianBlur(6))
    bg = Image.blend(bg, Image.new("RGB", (w, h), VOID if direction != "a" else NIGHT), 0.55)
    if direction == "a":
        bg = pixel_snap(bg, colors=24)
    d = ImageDraw.Draw(bg)
    if direction == "a":
        d.fontmode = "1"
    dw, dh = 860, 520
    x0, y0 = (w - dw) // 2, (h - dh) // 2
    x1, y1 = x0 + dw, y0 + dh
    title_h = 52
    if direction == "a":
        # continuous printer paper with tractor-feed holes: the Helpdesk's printers report the death
        d.rectangle([x0 + 8, y0 + 8, x1 + 8, y1 + 8], fill=INK)
        d.rectangle([x0, y0, x1, y1], fill=PAPER, outline=INK, width=4)
        for yy in range(y0 + title_h + 20, y1 - 10, 28):
            for xx in (x0 + 10, x1 - 22):
                d.rectangle([xx, yy, xx + 11, yy + 11], fill=NIGHT)
        d.line([(x0 + 32, y0 + title_h), (x0 + 32, y1)], fill=(200, 196, 184), width=4)
        d.line([(x1 - 32, y0 + title_h), (x1 - 32, y1)], fill=(200, 196, 184), width=4)
        d.rectangle([x0 + 4, y0 + 4, x1 - 4, y0 + title_h], fill=INK)
        tcol, body = ORANGE, INK
    elif direction == "b":
        d.rounded_rectangle([x0 + 10, y0 + 12, x1 + 10, y1 + 12], radius=22, fill=INK)
        d.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=PAPER, outline=INK, width=6)
        d.rounded_rectangle([x0, y0, x1, y0 + title_h + 10], radius=22, fill=RED, outline=INK, width=6)
        d.rectangle([x0 + 6, y0 + title_h - 8, x1 - 6, y0 + title_h + 4], fill=RED)
        d.line([(x0, y0 + title_h + 6), (x1, y0 + title_h + 6)], fill=INK, width=6)
        tcol, body = PAPER, INK
    else:
        d.rectangle([x0, y0, x1, y1], fill=(16, 18, 30), outline=GLITCH_C, width=2)
        d.rectangle([x0, y0, x1, y0 + title_h], fill=None, outline=GLITCH_C, width=2)
        d.rectangle([x0, y0, x0 + 8, y1], fill=GLITCH_R)
        tcol, body = PAPER, PAPER
    ft = F(direction, "bold", 26 if direction != "a" else 24)
    fb = F(direction, "mono" if direction != "a" else "bold", 30 if direction != "a" else 28)
    fr = F(direction, "regular", 22 if direction != "a" else 20)
    fm = F(direction, "mono" if direction != "a" else "regular", 22 if direction != "a" else 20)
    text(d, (x0 + 26, y0 + 13), "C.T.H.U.L.H.U. — Systeemfout", ft, tcol,
         stroke=2 if direction == "b" else 0)
    # close button
    bx = x1 - 50
    d.rectangle([bx, y0 + 12, bx + 30, y0 + 40], fill=None, outline=tcol, width=2)
    d.line([(bx + 8, y0 + 20), (bx + 22, y0 + 32)], fill=tcol, width=3)
    d.line([(bx + 22, y0 + 20), (bx + 8, y0 + 32)], fill=tcol, width=3)
    # warning icon: a triangle with a bar and a dot (no letters)
    ix, iy = x0 + 40, y0 + title_h + 34
    d.polygon([(ix + 36, iy), (ix + 72, iy + 64), (ix, iy + 64)], fill=(255, 200, 40), outline=INK, width=3)
    d.rectangle([ix + 32, iy + 20, ix + 40, iy + 44], fill=INK)
    d.rectangle([ix + 32, iy + 50, ix + 40, iy + 57], fill=INK)
    tx = ix + 100
    y = iy - 4
    text(d, (tx, y), "Fatal exception 0xDEADC0DE:", fb, body)
    y += 40
    text(d, (tx, y), "medewerker niet langer beschikbaar.", fr, body)
    y += 52
    rows = [("Doodsoorzaak:", "De Projectmanager (deadline-zone)"),
            ("Seed:", "K7Q2XM9P"),
            ("Collega's bevrijd:", "14"),
            ("Verbruik deze maand:", "€ 38,12")]
    for k_, v in rows:
        text(d, (tx, y), k_, fr, body)
        text(d, (tx + 250, y), v, fm, body)
        y += 34
    # items carried
    y += 10
    text(d, (tx, y + 16), "Items:", fr, body)
    ix2 = tx + 250
    for ic in icons:
        t = ic.copy()
        t.thumbnail((48, 48), Image.Resampling.NEAREST if direction == "a" else Image.Resampling.LANCZOS)
        bg.paste(t, (ix2, y + (48 - t.size[1]) // 2))
        ix2 += 58
    # buttons
    by = y1 - 72
    btns = ["Opnieuw opstarten", "Melden bij de helpdesk"]
    bx = x1 - 30
    for i, b in enumerate(reversed(btns)):
        tw = d.textlength(b, font=fr)
        bw = int(tw + 44)
        bx0 = bx - bw
        if direction == "b":
            d.rounded_rectangle([bx0, by, bx, by + 48], radius=12, fill=UP_ON if i == 1 else (220, 214, 200), outline=INK, width=4)
        elif direction == "a":
            d.rectangle([bx0, by, bx, by + 48], fill=ORANGE if i == 1 else PAPER, outline=INK, width=4)
        else:
            d.rectangle([bx0, by, bx, by + 48], fill=None, outline=GLITCH_C if i == 1 else (120, 130, 150), width=2)
        text(d, ((bx0 + bx) // 2, by + 11), b, fr, INK if direction != "c" else PAPER, anchor="ma")
        bx = bx0 - 16
    if direction == "c":
        # glitch only outside the dialog: text must stay exact and readable
        bg = crt(bg, seed=21, slices=3, ranges=[(10, y0 - 20), (y1 + 10, h - 20)])
    return bg


# ---------------------------------------------------------------- contact sheet

def contact_sheet(frames):
    """frames: {dir: [gameplay, lineup, items, depth, death]} -> ~2400 px wide sheet."""
    names = {"a": "A  Pixel art", "b": "B  Handgeschilderd 2D", "c": "C  Flat vector + CRT/glitch"}
    col_w, gap, margin = 768, 24, 36
    W = margin * 2 + col_w * 3 + gap * 2
    head = 120
    cols = {}
    for k, fs in frames.items():
        scaled = []
        for f in fs:
            r = col_w / f.size[0]
            scaled.append(f.resize((col_w, round(f.size[1] * r)), Image.Resampling.LANCZOS))
        cols[k] = scaled
    rows = len(next(iter(cols.values())))
    row_h = [max(cols[k][i].size[1] for k in cols) for i in range(rows)]
    H = head + sum(row_h) + gap * rows + margin
    sheet = Image.new("RGB", (W, H), (14, 14, 22))
    d = ImageDraw.Draw(sheet)
    ft = font("SpaceGrotesk%5Bwght%5D.ttf", 30, 650)
    fs_ = font("SpaceGrotesk%5Bwght%5D.ttf", 18, 450)
    text(d, (margin, 22), "Theme B — Have You Tried Turning It Off And On Again — style frames, De Helpdesk", ft, PAPER)
    text(d, (margin, 62), "Rijen: gameplay-mock · vijanden · items · overname per verdieping · doodsscherm. Alle tekst is achteraf gezet, niet gegenereerd.", fs_, (170, 176, 196))
    fl = font("SpaceGrotesk%5Bwght%5D.ttf", 26, 700)
    for ci, k in enumerate(["a", "b", "c"]):
        x = margin + ci * (col_w + gap)
        d.rectangle([x, head - 34, x + col_w, head - 4], fill=(36, 38, 56))
        text(d, (x + 12, head - 32), names[k], fl, ORANGE)
        y = head
        for i, f in enumerate(cols[k]):
            sheet.paste(f, (x, y))
            y += row_h[i] + gap
    return sheet


def checks(im, name):
    """Greyscale and deuteranopia/protanopia renders for the readability check (quality bar line 1)."""
    g = im.convert("L").convert("RGB")
    # Machado et al. 2009, severity 1.0, applied in sRGB as an approximation
    deu = (0.367, 0.861, -0.228, 0, 0.280, 0.673, 0.047, 0, -0.012, 0.043, 0.969, 0)
    pro = (0.152, 1.053, -0.205, 0, 0.115, 0.786, 0.099, 0, -0.004, -0.048, 1.052, 0)
    out = []
    for m in (deu, pro):
        out.append(im.convert("RGB", m))
    w, h = im.size
    tw = w // 2
    th = h // 2
    sheet = Image.new("RGB", (tw * 3 + 20, th + 40), (14, 14, 22))
    d = ImageDraw.Draw(sheet)
    f = font("SpaceGrotesk%5Bwght%5D.ttf", 18, 600)
    for i, (lab, x) in enumerate(zip(["grijswaarden", "deuteranopie (sim.)", "protanopie (sim.)"], [g] + out)):
        sheet.paste(x.resize((tw, th), Image.Resampling.LANCZOS), (i * (tw + 10), 40))
        text(d, (i * (tw + 10) + 6, 10), lab, f, PAPER)
    return sheet


def save(im, path, quality=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".jpg":
        im.convert("RGB").save(path, quality=quality or 92, optimize=True, progressive=True)
    else:
        im.save(path, optimize=True)
    print("wrote", path, path.stat().st_size // 1024, "KiB")


def main():
    frames = {}
    for k in "abc":
        g = gameplay(k)
        items, icons = items_sheet(k)
        lineup = lineup_sheet(k)
        depth = lineup_sheet(k, "depth", DEPTH, 3)
        death = death_screen(k, Image.open(GEN / f"{k}-gameplay.jpg").convert("RGB"), icons)
        ext = ".png" if k == "a" else ".jpg"  # A is pixel art (PNG stays small); B/C sources are JPEG
        save(g, OUT / k / f"gameplay{ext}")
        save(lineup, OUT / k / f"enemies{ext}")
        save(items, OUT / k / f"items{ext}")
        save(depth, OUT / k / f"depth{ext}")
        save(death, OUT / k / f"death-screen{ext}")
        save(checks(g, k), OUT / k / "checks-gameplay.jpg", 85)
        frames[k] = [g, lineup, items, depth, death]
    # stress test for direction B: about 100 enemy shots and an overpowered player
    stress = gameplay("b", "stress", (690, 412))
    save(stress, OUT / "b" / "stress-test.jpg")
    save(checks(stress, "b"), OUT / "b" / "checks-stress-test.jpg", 85)
    save(contact_sheet(frames), OUT / "contact-sheet.png")


if __name__ == "__main__":
    main()
