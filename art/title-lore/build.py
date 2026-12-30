"""Title concept A (docs/plans/lore-q3.md section 7): the figure that stands against the rift in
the title's power cut. A tall figure in a suit, seen from the chest up behind the window, holding
a mask on a stick beside where its face should be; backlit by the rift, so it is ink with a
1-pixel violet rim, and the mask's eye holes let the rift's light through.

Drawn pixel by pixel from primitives on the theme palette (ink, void, paper); no image model, no
reference images. Deterministic.
Run: uv run --quiet --with pillow python art/title-lore/build.py
Writes: themes/b_helpdesk/title/rift-figure.png (36x66, transparent)
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "themes/b_helpdesk/title/rift-figure.png"

INK = (20, 18, 28, 255)
RIM = (167, 128, 255, 255)      # the palette's void (#6B3FD8) lifted towards paper: the backlight
RIM_DIM = (107, 63, 216, 255)   # void itself
MASK = (226, 216, 246, 255)     # paper with a little void: the pale mask, lit from behind
MASK_SHADE = (176, 160, 214, 255)
W, H = 36, 66
# The head, row by row (width, centred on HEAD_X): a smooth narrow oval, no face.
HEAD_X, HEAD_TOP = 12, 11
HEAD_ROWS = [4, 8, 10, 12, 12, 12, 12, 12, 12, 12, 10, 10, 8, 6]
# The mask: a pale oval above the hand, clear of the window's middle bar (which crosses at
# sprite row 18 when the sprite stands on the window's foot).
MASK_X, MASK_Y, MASK_RX, MASK_RY = 28, 9, 5, 7


def silhouette():
    m = [[False] * W for _ in range(H)]

    def fill(x0, y0, x1, y1):
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                m[y][x] = True

    for k, wd in enumerate(HEAD_ROWS):
        fill(HEAD_X - wd // 2, HEAD_TOP + k, HEAD_X - wd // 2 + wd - 1, HEAD_TOP + k)
    fill(10, 25, 14, 30)                       # neck
    for y in range(29, H):                     # shoulders sloping into a suit, down to the sill
        t = min(1.0, (y - 29) / 9.0)
        half = 5 + int(10 * t)
        fill(12 - half, y, 12 + half, y)
    for y in range(31, 46):                    # the arm up from the right shoulder
        fill(25, y, 28, y)
    fill(26, 27, 29, 31)                       # the hand
    for y in range(14, 28):                    # the stick
        m[y][28] = True
    return m


def main():
    m = silhouette()
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()

    def empty(x, y):
        return not (0 <= x < W and 0 <= y < H and m[y][x])

    for y in range(H):
        for x in range(W):
            if not m[y][x]:
                continue
            # Backlit from the right (the rift): a rim on the edges that face it and on the top.
            lit = empty(x + 1, y) or (empty(x, y - 1) and x >= HEAD_X)
            px[x, y] = (RIM if y < 40 else RIM_DIM) if lit and y < H - 2 else INK
    # Lapels: a V down from the collar to a violet tie knot.
    for k in range(6):
        px[9 + k // 2, 31 + k] = RIM_DIM
        px[15 - k // 2, 31 + k] = RIM_DIM
    px[12, 37] = RIM_DIM
    px[12, 38] = RIM_DIM
    # The mask: pale, an ink outline on its dark side, hollow eyes, a thin fixed smile.
    for y in range(H):
        for x in range(W):
            # A jaw that tapers: narrower below the middle.
            rx = MASK_RX * max(0.3, 1.0 - 0.35 * max(0.0, (y - MASK_Y) / MASK_RY))
            d = (((x - MASK_X) / rx) ** 2 + ((y - MASK_Y) / MASK_RY) ** 2) ** 0.5
            if d <= 0.86:
                px[x, y] = MASK if x >= MASK_X - 1 else MASK_SHADE
            elif d <= 1.12:
                px[x, y] = RIM if x > MASK_X else INK
    for x, y in ((25, 7), (26, 7), (27, 7), (29, 7), (30, 7), (31, 7)):
        px[x, y] = INK                         # two narrow horizontal slits; no mouth, no expression
    for x, y in ((25, 6), (26, 6), (27, 6), (29, 6), (30, 6), (31, 6), (26, 8), (30, 8)):
        if px[x, y] == MASK:
            px[x, y] = MASK_SHADE              # shadowed sockets above and under the slits
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
