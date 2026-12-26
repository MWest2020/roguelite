"""Title concept A (docs/plans/lore-q3.md section 7): the figure that stands against the rift in
the title's power cut. A tall figure in a suit, seen from the chest up behind the window, holding
a mask on a stick beside where its face should be; backlit by the rift, so it is ink with a
1-pixel violet rim, and the mask's eye holes let the rift's light through.

Drawn pixel by pixel from primitives on the theme palette (ink, void, paper); no image model, no
reference images. Deterministic.
Run: uv run --quiet --with pillow python art/title-lore/build.py
Writes: themes/b_helpdesk/title/rift-figure.png (36x58, transparent)
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "themes/b_helpdesk/title/rift-figure.png"

INK = (20, 18, 28, 255)
RIM = (167, 128, 255, 255)      # the palette's void (#6B3FD8) lifted towards paper: the backlight
RIM_DIM = (107, 63, 216, 255)   # void itself
HOLE = (238, 228, 255, 255)     # the rift seen through the eye holes
W, H = 36, 58


def body_mask():
    m = [[False] * W for _ in range(H)]

    def fill(x0, y0, x1, y1):
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                m[y][x] = True

    # head: a narrow oval (no face; the mask is held beside it)
    cx, cy = 13, 12
    for y in range(H):
        for x in range(W):
            if ((x - cx) / 6.2) ** 2 + ((y - cy) / 8.0) ** 2 <= 1.0:
                m[y][x] = True
    fill(11, 19, 15, 23)                       # neck
    # shoulders sloping out into a suit, chest down to the sill
    for y in range(22, H):
        t = min(1.0, (y - 22) / 9.0)
        half = 5 + int(10 * t)
        fill(13 - half, y, 13 + half, y)
    # the arm that holds the stick: up from the right shoulder, the hand at the stick
    for y in range(24, 40):
        fill(26, y, 29, y)
    fill(27, 22, 30, 25)                       # the hand
    # the stick: a 1-pixel rod from the hand up to the mask
    for y in range(9, 23):
        m[y][29] = True
    # the mask: a rounder oval, above and right of the hand, beside the head
    mx, my = 28, 7
    for y in range(H):
        for x in range(W):
            if ((x - mx) / 6.0) ** 2 + ((y - my) / 6.0) ** 2 <= 1.0:
                m[y][x] = True
    return m


def main():
    m = body_mask()
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(H):
        for x in range(W):
            if not m[y][x]:
                continue
            edge = any(not (0 <= x + dx < W and 0 <= y + dy < H and m[y + dy][x + dx])
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            # the bottom rows run behind the sill: no rim there
            px[x, y] = (RIM if y < 30 else RIM_DIM) if edge and y < H - 2 else INK
    # lapels: a V down from the collar with a violet tie knot, the suit reads as a suit
    for k in range(6):
        px[10 + k // 2, 24 + k] = RIM_DIM
        px[16 - k // 2, 24 + k] = RIM_DIM
    px[13, 27] = RIM_DIM
    # the mask's eye holes and a thin smile, lit by the rift behind it
    for x, y in ((25, 5), (26, 5), (30, 5), (31, 5)):
        px[x, y] = HOLE
    for x in range(26, 31):
        px[x, 10] = RIM
    px[25, 9] = RIM
    px[31, 9] = RIM
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
