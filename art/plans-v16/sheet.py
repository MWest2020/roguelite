#!/usr/bin/env python3
"""The v0.16 plan's one-page sheet (docs/plans/v0.16.md, design only, for Mark).

Draws the eight skin-alteration mockups as pixel overlays on frame 0 of the four real character
strips (no image model, no reference images), the nine new status icons (one shape each), and the
weapon and passive counts on the way to 100+.

Run: uv run --quiet --with numpy --with pillow python art/plans-v16/sheet.py
Writes: docs/images/v0.16/v0.16-sheet.png
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
CHAR = REPO / "themes" / "b_helpdesk" / "characters"
FONTS = REPO / "themes" / "b_helpdesk" / "fonts"
OUT = REPO / "docs" / "images" / "v0.16" / "v0.16-sheet.png"

INK = (20, 18, 28)
BG = (34, 38, 54)
PANEL = (46, 52, 72)
TEXT = (236, 232, 222)
DIM = (170, 176, 196)
ACCENT = (244, 206, 72)


def frame(name):
    a = np.asarray(Image.open(CHAR / f"{name}.png").convert("RGBA")).copy()
    return a[:, : a.shape[1] // 4].copy()


class Px:
    def __init__(self, a):
        self.a = a

    def put(self, x, y, c, a=255):
        h, w = self.a.shape[:2]
        if 0 <= x < w and 0 <= y < h:
            self.a[y, x] = (*c, a)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.put(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)

    def outline(self, mask):
        """Ink round a newly drawn shape (mask: bool array of the shape's pixels)."""
        h, w = mask.shape
        for y in range(h):
            for x in range(w):
                if mask[y, x]:
                    continue
                if any(0 <= y + dy < h and 0 <= x + dx < w and mask[y + dy, x + dx]
                       for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    self.put(x, y, INK)


def drawn(fn, a):
    """Runs fn on a blank layer the size of a, outlines it, lays it over a."""
    lay = Px(np.zeros_like(a))
    fn(lay)
    m = lay.a[..., 3] > 0
    lay.outline(m)
    m2 = lay.a[..., 3] > 0
    a[m2] = lay.a[m2]
    return a


def recolor(a, rows, mapping, pattern=None):
    """Recolours the shirt: colours in `mapping` within `rows`; pattern(x, y, base) may override."""
    for y in range(rows[0], rows[1] + 1):
        for x in range(a.shape[1]):
            c = tuple(int(v) for v in a[y, x, :3])
            if a[y, x, 3] > 0 and c in mapping:
                new = mapping[c]
                if pattern:
                    new = pattern(x, y, new) or new
                a[y, x, :3] = new
    return a


# ------------------------------------------------------------------ the eight mockups
def pyjama(a):
    light, dark = (226, 232, 242), (98, 128, 186)
    recolor(a, (31, 44), {(55, 144, 161): light, (31, 110, 127): (176, 186, 206)},
            lambda x, y, c: dark if y % 2 == 0 else None)

    return a


def dust_mask(a):
    def m(p):
        p.rect(15, 24, 26, 28, (214, 216, 222))
        p.rect(15, 28, 26, 28, (172, 176, 186))
        p.line(12, 23, 15, 25, (150, 150, 160))
        p.line(26, 25, 28, 23, (150, 150, 160))
        for cx in (17, 24):
            p.rect(cx - 1, 25, cx + 1, 27, (120, 124, 136))
            p.put(cx, 26, (84, 88, 100))
    return drawn(m, a)


def loud_shirt(a):
    base = {(180, 196, 203): (244, 206, 72), (162, 159, 158): (214, 168, 52), (108, 117, 124): (168, 120, 40)}

    def leaf(x, y, c):
        k = (x * 3 + y * 5) % 11
        if k == 0:
            return (62, 148, 88)
        if k == 1:
            return (40, 108, 68)
        if k == 6:
            return (236, 236, 226)
        return None
    return recolor(a, (31, 45), base, leaf)


def stapler(a):
    """A desk stapler held at the back, nose forward: a grey base, a dark top arm that is thick at
    the hinge and thin at the nose, a bright staple at the nose (not a gun: short, tall, rounded)."""
    def s(p):
        p.rect(27, 39, 35, 40, (150, 154, 166))           # the base plate
        p.rect(27, 40, 35, 40, (104, 108, 120))
        for x in range(27, 35):                            # the top arm, a wedge
            top = 34 + (x - 27) * 3 // 8
            p.rect(x, top, x, 38, (58, 62, 74))
            p.put(x, top, (124, 130, 146))
        p.rect(26, 35, 26, 39, (40, 42, 52))               # the hinge, rounded
        p.put(35, 38, (220, 224, 232))                     # the staple at the nose
        p.rect(28, 41, 31, 42, (237, 190, 150))            # the hand under it
    return drawn(s, a)


def headband(a):
    def h(p):
        for x in range(9, 28):
            p.put(x, 10, (52, 72, 150))
            p.put(x, 11, (236, 236, 242))
            p.put(x, 12, (52, 72, 150))
        p.line(27, 8, 30, 14, (232, 200, 64))   # a pen behind the ear
        p.put(30, 15, INK)
    return drawn(h, a)


def slippers(a):
    def s(p):
        for cx in (12, 24):
            for y in range(51, 57):
                for x in range(cx - 5, cx + 6):
                    if ((x - cx) / 5.5) ** 2 + ((y - 54) / 3.0) ** 2 <= 1:
                        p.put(x, y, (170, 190, 222) if y > 52 else (216, 226, 242))
            for x in range(cx - 4, cx + 5, 2):
                p.put(x, 51, (246, 248, 252))
    return drawn(s, a)


def crown(a):
    def c(p):
        p.rect(13, 6, 29, 8, (240, 214, 90))
        p.rect(13, 8, 29, 8, (204, 172, 62))
        for i, x in enumerate(range(13, 30, 4)):
            for k in range(3):
                p.put(x + 1, 5 - k, (240, 214, 90))
                if k < 2:
                    p.put(x, 5 - k + 1, (240, 214, 90))
                    p.put(x + 2, 5 - k + 1, (240, 214, 90))
        for x in (17, 21, 25):
            p.put(x, 7, (98, 128, 186))
    return drawn(c, a)


def badges(a):
    def b(p):
        p.line(16, 30, 20, 36, (60, 92, 176))
        p.line(27, 30, 23, 36, (60, 92, 176))
        for (x, y) in ((17, 37), (22, 38), (19, 41)):
            p.rect(x, y, x + 4, y + 4, (244, 244, 238))
            p.rect(x, y, x + 4, y, (60, 92, 176))
            p.put(x + 1, y + 2, (120, 96, 80))
            p.put(x + 3, y + 2, (160, 160, 170))
    return drawn(b, a)


MOCKUPS = [
    ("speler", pyjama, "1 Pyjama Top", "torso", "Monday Morning"),
    ("speler", dust_mask, "2 Dust Mask", "mouth", "Toxic"),
    ("speler-snel", loud_shirt, "3 Loud Shirt", "torso", "Weekend"),
    ("speler-snel", stapler, "4 Desk Stapler", "right hand", "Stuck in a Meeting"),
    ("speler-zwaar", headband, "5 Deadline Headband", "head-top", "Deadline Panic"),
    ("speler-zwaar", slippers, "6 Slippers", "feet", "Out of Office"),
    ("speler-vera", crown, "7 Paper Crown", "head-top", "Cake in the Canteen"),
    ("speler-vera", badges, "8 Lanyard of Badges", "neck", "CC'd"),
]


# ------------------------------------------------------------------ the status icons (16 x 16)
def icon(kind):
    a = np.zeros((16, 16, 4), np.uint8)
    p = Px(a)
    if kind == "monday":
        c = (134, 156, 198)
        for i in range(6):
            p.rect(2 + i, 4 + i, 3 + i, 6 + i, c)
            p.rect(12 - i, 4 + i, 13 - i, 6 + i, c)
    elif kind == "weekend":
        c = (250, 202, 72)
        for i in range(6):
            p.rect(2 + i, 12 - i, 3 + i, 13 - i, c)
            p.rect(12 - i, 12 - i, 13 - i, 13 - i, c)
        for x, y in ((7, 1), (8, 1), (2, 3), (13, 3)):
            p.put(x, y, (255, 236, 160))
    elif kind == "toxic":
        c = (172, 182, 64)
        for y in range(2, 14):
            half = (y - 2) * 6 // 12
            p.rect(7 - half, y, 8 + half, y, c)
        for x, y in ((7, 7), (5, 11), (10, 11)):
            p.rect(x, y, x + 1, y + 1, (70, 74, 30))
    elif kind == "deadline":
        c = (222, 182, 120)
        p.rect(3, 1, 12, 2, (150, 110, 70))
        p.rect(3, 13, 12, 14, (150, 110, 70))
        for i in range(5):
            p.rect(4 + i, 3 + i, 11 - i, 3 + i, c)
            p.rect(4 + i, 12 - i, 11 - i, 12 - i, c)
    elif kind == "meeting":
        p.rect(2, 4, 13, 13, (206, 214, 232))
        p.rect(2, 4, 13, 6, (98, 128, 186))
        p.rect(4, 2, 5, 5, (120, 124, 136))
        p.rect(10, 2, 11, 5, (120, 124, 136))
    elif kind == "cc":
        for y in range(16):
            for x in range(16):
                d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
                if 4.5 <= d <= 6.8 or d <= 1.8:
                    p.put(x, y, (96, 204, 222))
    elif kind == "ooo":
        for y in range(16):
            for x in range(16):
                if ((x - 7.5) ** 2 + (y - 7.5) ** 2) <= 42 and ((x - 10.5) ** 2 + (y - 5.5) ** 2) > 26:
                    p.put(x, y, (232, 230, 170))
    elif kind == "cake":
        for y in range(16):
            for x in range(16):
                dx, dy = x - 7.5, y - 7.5
                if dx * dx + dy * dy <= 42 and not (dx > 0 and dy < 0 and dy > -dx * 1.6):
                    p.put(x, y, (240, 192, 150) if dy > 1 else (250, 238, 226))
        p.rect(4, 0, 4, 2, (120, 170, 230))     # a candle
        p.put(4, 0, (255, 220, 110))
    elif kind == "jam":
        # a crumpled paper strip with zigzag ends
        p.rect(4, 5, 11, 10, (236, 232, 220))
        for y in range(5, 11):
            p.put(3 - (y % 2), y, (236, 232, 220))
            p.put(12 + (y % 2), y, (236, 232, 220))
        p.line(5, 7, 10, 7, (160, 156, 146))
        p.line(6, 9, 9, 8, (160, 156, 146))
    m = a[..., 3] > 0
    p.outline(m)
    return a


STATUSES = [
    ("monday", "Monday Morning", "slow, slower tells. 4-8 s"),
    ("weekend", "Weekend (hyped)", "you fast, but more hurt. 5 s"),
    ("toxic", "Toxic Environment", "poison x5; leaves a cloud"),
    ("deadline", "Deadline Panic", "fast but wild aim. 3-4 s"),
    ("meeting", "Stuck in a Meeting", "rooted, no attacks. 1.2 s"),
    ("cc", "CC'd", "+20% damage, hits jump once"),
    ("ooo", "Out of Office", "wanders, ignores you. 2 s"),
    ("cake", "Cake in the Canteen", "walks to the cake. 3 s"),
    ("jam", "Paper Jam", "next attack fails 60%. 5 s"),
]

BARS = [  # (label, now, batch 1, batch 2)
    ("Melee", 9, 18, 18),
    ("Ranged", 28, 8, 8),
    ("Thrown", 0, 6, 10),
    ("Passives", 27, 8, 25),
]


def main():
    W = 1400
    head = ImageFont.truetype(str(FONTS / "Silkscreen-Regular.ttf"), 30)
    big = ImageFont.truetype(str(FONTS / "Silkscreen-Regular.ttf"), 44)
    body = ImageFont.truetype(str(FONTS / "VT323-Regular.ttf"), 34)
    small = ImageFont.truetype(str(FONTS / "VT323-Regular.ttf"), 28)
    S = 5
    card_w, card_h = 330, 61 * S + 130
    H = 150 + 60 + 2 * (card_h + 20) + 60 + 3 * 120 + 70 + 4 * 74 + 130
    sheet = Image.new("RGBA", (W, H), (*BG, 255))
    d = ImageDraw.Draw(sheet)
    d.text((40, 30), "v0.16 PLAN - DESIGN ONLY", font=big, fill=ACCENT)
    d.text((40, 92), "100+ weapons  /  every status item shows on you  /  9 new statuses", font=body, fill=TEXT)
    y = 150
    d.text((40, y), "A  SKIN ALTERATIONS (mockups on the real characters)", font=head, fill=ACCENT)
    y += 60
    for i, (char, fn, name, zone, status) in enumerate(MOCKUPS):
        cx = 40 + (i % 4) * (card_w + 10)
        cy = y + (i // 4) * (card_h + 20)
        d.rounded_rectangle((cx, cy, cx + card_w, cy + card_h), 10, fill=PANEL)
        base = frame(char)
        alt = fn(base.copy())
        small_base = Image.fromarray(base, "RGBA").resize((base.shape[1] * 2, base.shape[0] * 2), Image.NEAREST)
        big_alt = Image.fromarray(alt, "RGBA").resize((alt.shape[1] * S, alt.shape[0] * S), Image.NEAREST)
        sheet.alpha_composite(small_base, (cx + 12, cy + card_h - 126 - small_base.height))
        sheet.alpha_composite(big_alt, (cx + card_w - big_alt.width - 12, cy + 8))
        d.text((cx + 14, cy + 14), "before", font=small, fill=DIM)
        d.text((cx + 14, cy + card_h - 112), name, font=body, fill=TEXT)
        d.text((cx + 14, cy + card_h - 76), "zone: " + zone, font=small, fill=DIM)
        d.text((cx + 14, cy + card_h - 46), "status: " + status, font=small, fill=DIM)
    y += 2 * (card_h + 20) + 10
    d.text((40, y), "B  NEW STATUSES (a shape each, rule 8)", font=head, fill=ACCENT)
    y += 60
    for i, (k, name, line) in enumerate(STATUSES):
        cx = 40 + (i % 3) * 445
        cy = y + (i // 3) * 120
        d.rounded_rectangle((cx, cy, cx + 430, cy + 108), 10, fill=PANEL)
        ic = Image.fromarray(icon(k), "RGBA").resize((80, 80), Image.NEAREST)
        sheet.alpha_composite(ic, (cx + 14, cy + 14))
        d.text((cx + 108, cy + 16), name, font=body, fill=TEXT)
        d.text((cx + 108, cy + 56), line, font=small, fill=DIM)
    y += 3 * 120 + 10
    d.text((40, y), "C  ON THE WAY TO 105 WEAPONS AND 60 PASSIVES", font=head, fill=ACCENT)
    y += 60
    scale = 13
    cols = [(150, 156, 176), (244, 206, 72), (96, 204, 222)]
    for i, (label, now, b1, b2) in enumerate(BARS):
        by = y + i * 74
        d.text((40, by + 8), label, font=body, fill=TEXT)
        x = 220
        for v, c in zip((now, b1, b2), cols):
            if v:
                d.rectangle((x, by + 6, x + v * scale, by + 50), fill=c)
                x += v * scale
        d.text((x + 14, by + 8), f"{now} > {now + b1} > {now + b1 + b2}", font=body, fill=TEXT)
    ly = y + 4 * 74 + 10
    for j, (t, c) in enumerate(zip(("now", "batch 1 (the 40 of the plan)", "batch 2 (v0.16e)"), cols)):
        lx = 40 + j * 450
        d.rectangle((lx, ly + 8, lx + 26, ly + 34), fill=c)
        d.text((lx + 36, ly + 2), t, font=small, fill=DIM)
    d.text((40, ly + 46), "Mark decides 8 points: docs/plans/v0.16.md section 8 (defaults there).", font=small, fill=DIM)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
