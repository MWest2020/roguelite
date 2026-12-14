"""Issue #16 previews (v0.9): the characters redrawn in frame A's proportions, seen with a closer
camera. PREVIEWS ONLY: nothing here touches a game sprite.

Inputs (agy, provenance in docs/images/v0.9/redraw/provenance.yml), in art/redraw-v09/raw/:
  room.jpg          an empty helpdesk room with a tall back wall
  heroes.jpg        the three playable characters in ~2.5-head proportions (flat background)
  enemies.jpg       De Klant and De Projectmanager in the same proportions (flat background)
  showcase.jpg      the three playable characters in a room, drawn by agy as one scene

The camera grid is 384x216 game pixels (the closer camera of issue #16: 80% of today's 480x270
in each direction, and 5x = exactly 1920x1080). The line-up characters are reduced to game size by
art/characters/build.py's own pipeline (palette-mode reduction, ink outline, rim light, dithered
shadow), at the same 40 px (+ outline) as today's sprites: what changes is the proportions and the
camera, not the hitbox scale.

Writes docs/images/v0.9/redraw/:
  frame-1-room.png          the player and two enemies, redrawn, in the room at game scale
  frame-2-heroes.png        agy's showcase scene of the three heroes, snapped to the grid
  frame-3-before-after.png  left today's sprites as a 1080p screen shows them (480x270 at 4x),
                            right the redraws as the closer camera would (384x216 at 5x)
Run: uv run --with pillow --with numpy python art/redraw-v09/build.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

S = Path(__file__).resolve().parent
REPO = S.parent.parent
sys.path.insert(0, str(REPO / "art" / "characters"))
import build as chars  # noqa: E402  (also puts art/style-frames on the path for blobs_x)

RAW = S / "raw"
OUT = REPO / "docs" / "images" / "v0.9" / "redraw"
SPRITES = REPO / "themes" / "b_helpdesk" / "characters"
GW, GH = 384, 216
SCALE = 5
INK = (20, 18, 28)
MAGENTA = (255, 46, 136)
MAGENTA_HI = (255, 170, 210)
ROOM_CROP = (134, 40, 134 + 1075, 40 + 605)


def snap(path, colors=48, crop=None):
    """A generated 16:9 image onto the 384x216 grid with a limited palette (direction A). `crop`
    (a box in the source) brings the camera closer."""
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    w, h = im.size
    th = round(w * GH / GW)
    if th < h:
        im = im.crop((0, (h - th) // 2, w, (h - th) // 2 + th))
    small = im.resize((GW, GH), Image.Resampling.BOX)
    return small.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA")


def lineup(path, n, keep, height=40, order=None):
    """The n characters of a flat-background line-up, each reduced to a game sprite (one frame)."""
    im = Image.open(path).convert("RGB")
    bg = im.getpixel((8, 8))
    out = []
    for x0, y0, x1, y1 in chars.blobs_x(im, n):
        view = im.crop((max(0, x0 - 8), max(0, y0 - 8), min(im.size[0], x1 + 8), min(im.size[1], y1 + 8)))
        sp = chars.clean(chars.reduce(view, bg, height, keep), keep)
        if "teal" in keep:
            sp = chars.lift_darks(sp)
        out.append(chars.shadow_pad(chars.outline_and_rim(sp)))
    return out


def shot(d, x, y, kind):
    """A small enemy projectile in the frame-A shapes (diamond, ring), ink outline."""
    if kind == "diamond":
        d.polygon([(x, y - 4), (x + 4, y), (x, y + 4), (x - 4, y)], fill=INK)
        d.polygon([(x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)], fill=MAGENTA)
        d.point([(x, y)], fill=MAGENTA_HI)
    else:
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=INK)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=MAGENTA)
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=INK)


def place(canvas, sp, cx, feet):
    canvas.alpha_composite(sp, (int(cx - sp.width / 2), int(feet - sp.height)))


def up(im, k=SCALE):
    return im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def first_frame(name):
    s = Image.open(SPRITES / f"{name}.png").convert("RGBA")
    return s.crop((0, 0, s.width // chars.FRAMES, s.height))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    heroes = lineup(RAW / "heroes.jpg", 3, ["orange"])
    enemies = lineup(RAW / "enemies.jpg", 2, ["teal"])

    # Frame 1: the player and two enemies in the room, at game scale.
    # agy drew the whole room; the closer camera is a crop of 80% in each direction (the view of
    # 384x216 out of today's 480x270), from the top of the back wall, which then takes ~28% of the
    # frame instead of ~23%
    room = snap(RAW / "room.jpg", crop=ROOM_CROP)
    d = ImageDraw.Draw(room)
    for x, y, k in ((150, 128, "diamond"), (232, 118, "ring"), (170, 168, "ring"), (250, 150, "diamond")):
        shot(d, x, y, k)
    place(room, enemies[0], 118, 160)
    place(room, enemies[1], 286, 156)
    place(room, heroes[0], 200, 182)
    up(room.convert("RGB")).save(OUT / "frame-1-room.png", optimize=True)

    # Frame 2: agy's showcase scene, snapped to the same grid.
    up(snap(RAW / "showcase.jpg", colors=64).convert("RGB")).save(OUT / "frame-2-heroes.png", optimize=True)

    # Frame 3: before and after at their real 1080p screen sizes.
    W, H = 1920, 1080
    canvas = Image.new("RGBA", (W, H), (46, 54, 74, 255))
    cd = ImageDraw.Draw(canvas)
    for y in range(0, H, 40):  # a quiet carpet checker, the same in both halves
        for x in range(0, W, 40):
            if (x // 40 + y // 40) % 2:
                cd.rectangle((x, y, x + 39, y + 39), fill=(52, 61, 82, 255))
    cd.rectangle((W // 2 - 3, 0, W // 2 + 2, H), fill=INK + (255,))
    before = [first_frame(n) for n in ("speler", "speler-snel", "speler-zwaar")]
    before_e = [first_frame(n) for n in ("de-klant", "de-projectmanager")]
    for row, group, k, half in ((0, before, 4, 0), (1, before_e, 4, 0), (0, heroes, 5, 1), (1, enemies, 5, 1)):
        gw = (W // 2) // k
        gap = (gw - sum(s.width for s in group)) / (len(group) + 1)
        feet = (H // k) * (0.42 if row == 0 else 0.86)
        x = gap
        layer = Image.new("RGBA", (gw, H // k), (0, 0, 0, 0))
        for s in group:
            place(layer, s, x + s.width / 2, feet)
            x += s.width + gap
        canvas.alpha_composite(up(layer, k), (half * W // 2, 0))
    canvas.convert("RGB").save(OUT / "frame-3-before-after.png", optimize=True)
    for f in sorted(OUT.glob("*.png")):
        print("wrote", f, Image.open(f).size)


if __name__ == "__main__":
    main()
