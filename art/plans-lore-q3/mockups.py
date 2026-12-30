"""Title-screen concept A mockup for docs/plans/lore-q3.md ("the window leaks").

Not production art. Input: a 4x screenshot of today's title screen (1920x1080), made with
  godot --path . -- --screenshot=title.png --show-title --frames=240
Output: docs/images/lore-q3/title-concept-a.png, two frames at 2x (960x540) one above the other:
  1. the title as it is, with a violet rift in the night sky behind the logo and city lights
     pulled towards it;
  2. the same moment during the 9-second power cut: the room dark, the rift the only light,
     and for 0.4 s the silhouette of a tall figure holding a mask on a stick.
Drawn on the 480x270 game grid in the palette's ink, violet and void tones; ordered dithering
only (style guide section 10). Deterministic: no random draws.
Run: uv run --quiet --with numpy --with pillow python art/plans-lore-q3/mockups.py title.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/images/lore-q3/title-concept-a.png"
FONT = ROOT / "themes/b_helpdesk/fonts/Silkscreen-Regular.ttf"

INK = (20, 18, 28)
VIOLET_CORE = (244, 232, 255)
VIOLET = (181, 123, 255)
VIOLET_DEEP = (107, 63, 160)
VOID = (46, 28, 74)
WINDOW = (64, 18, 352, 74)  # x, y, w, h on the 480x270 grid (game/title_menu.gd WINDOW)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def rift_columns():
    """The rift's centre x per row of the window: a jagged vertical crack, fixed shape."""
    x0, y0, w, h = WINDOW
    cx = x0 + 300
    offs = [0, 1, 1, 2, 1, 0, -1, -1, 0, 1, 2, 2, 1, 0, -1, -2, -1, 0, 1, 1]
    return {y: cx + offs[(y - y0) // 4 % len(offs)] for y in range(y0 + 2, y0 + h - 2)}


def width_at(y):
    x0, y0, w, h = WINDOW
    t = (y - y0) / h
    return 1 + int(3 * (1 - abs(t - 0.45) * 2.0) + 0.5)


def paint_rift(px, strength=1.0):
    x0, y0, w, h = WINDOW
    cols = rift_columns()
    for y, cx in cols.items():
        hw = width_at(y)
        for x in range(x0 + 1, x0 + w - 1):
            d = abs(x - cx)
            if d <= hw - 1:
                px[y, x] = VIOLET_CORE
            elif d <= hw:
                px[y, x] = VIOLET
            else:
                glow = max(0.0, 1.0 - (d - hw) / (14.0 * strength)) * strength
                if glow > BAYER[y % 4, x % 4]:
                    px[y, x] = VIOLET_DEEP if glow > 0.55 else VOID


def pull_lights(px):
    """City lights near the rift: the lit windows lean towards it and take its colour."""
    x0, y0, w, h = WINDOW
    cols = rift_columns()
    src = px.copy()
    for y in range(y0 + 2, y0 + h - 2):
        cx = cols[y]
        for x in range(cx - 40, cx + 40):
            r, g, b = src[y, x]
            if r > 150 and g > 120 and b < 140:  # a warm lit window
                step = 1 if x < cx else -1
                nx = x + step * (2 if abs(x - cx) < 20 else 1)
                px[y, x] = src[y, x - step * 3] if abs(x - cx) > 3 else px[y, x]
                px[y, nx] = VIOLET if abs(x - cx) < 24 else (214, 170, 255)


def darken(px, keep_window_glow=True):
    out = (px.astype(np.float32) * 0.28 + np.array(INK) * 0.72).astype(np.uint8)
    return out


def silhouette(px):
    """A tall figure against the rift, holding a mask on a stick beside its head."""
    x0, y0, w, h = WINDOW
    cx = x0 + 296
    img = Image.fromarray(px)
    d = ImageDraw.Draw(img)
    # widened light behind the figure
    arr = np.array(img)
    for y in range(y0 + 1, y0 + h - 1):
        for x in range(cx - 34, cx + 34):
            glow = 1.0 - abs(x - cx) / 34.0
            if glow > BAYER[y % 4, x % 4] * 1.1:
                arr[y, x] = VIOLET_DEEP if glow > 0.5 else VOID
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    base = y0 + h - 1
    d.polygon([(cx - 22, base), (cx - 15, base - 26), (cx - 6, base - 31), (cx + 6, base - 31),
               (cx + 15, base - 26), (cx + 22, base)], fill=INK)  # shoulders in a suit
    d.polygon([(cx - 3, base - 31), (cx, base - 22), (cx + 3, base - 31)], fill=VIOLET_DEEP)  # tie notch
    d.ellipse([cx - 9, base - 52, cx + 9, base - 30], fill=INK)  # head, no face
    d.line([(cx + 17, base - 2), (cx + 17, base - 40)], fill=INK, width=2)  # the stick
    d.ellipse([cx + 10, base - 58, cx + 26, base - 40], fill=INK)  # the mask
    d.rectangle([cx + 13, base - 52, cx + 15, base - 51], fill=VIOLET_CORE)  # eye holes lit
    d.rectangle([cx + 20, base - 52, cx + 22, base - 51], fill=VIOLET_CORE)
    d.line([(cx + 14, base - 45), (cx + 22, base - 45)], fill=VIOLET, width=1)  # a smile
    return np.array(img)


def violet_eyes(px, src):
    """The possessed colleagues' eyes: teal in the light, violet in the power cut."""
    teal = (src[:, :, 0] < 120) & (src[:, :, 1] > 180) & (src[:, :, 2] > 170)
    teal[: WINDOW[1] + WINDOW[3] + 30, :] = False  # not the tagline or the logo's power symbol
    px[teal] = VIOLET
    return px


def label(img, text):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(str(FONT), 16)
    d.rectangle([0, 0, 8 + int(d.textlength(text, font=f)) + 8, 26], fill=INK)
    d.text((8, 4), text, font=f, fill=(240, 226, 196))
    return img


def main():
    shot = Image.open(sys.argv[1]).convert("RGB")
    grid = np.array(shot.resize((480, 270), Image.NEAREST))
    a = grid.copy()
    pull_lights(a)
    paint_rift(a, 1.0)
    # keep the logo in front of the rift: restore every logo pixel (cream and its extrusion)
    logo = (grid[:, :, 0] > 200) & (grid[:, :, 1] > 190) & (grid[:, :, 2] < 200)
    shade = (grid[:, :, 0] > 120) & (grid[:, :, 0] < 200) & (grid[:, :, 2] < 90)
    keep = logo | shade
    keep[WINDOW[1] + WINDOW[3]:, :] = False
    a[keep] = grid[keep]
    b = darken(a)
    paint_rift(b, 1.6)
    b = silhouette(b)
    b = violet_eyes(b, grid)
    fa = label(Image.fromarray(a).resize((960, 540), Image.NEAREST), "A1 - the rift behind the logo")
    fb = label(Image.fromarray(b).resize((960, 540), Image.NEAREST), "A2 - the power cut, 0.4 s")
    sheet = Image.new("RGB", (960, 1084), INK)
    sheet.paste(fa, (0, 0))
    sheet.paste(fb, (0, 544))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT, optimize=True)
    print(OUT)


if __name__ == "__main__":
    main()
