"""A hero's sheet without what it has drawn in a hand: shown while a piece is held there
(wear.json `without`; wear.gd puts the picture on the hero's sprite for that frame).

Jonathan's sheet draws a paper coffee cup in his left hand in the side and front rows. A piece
laid over the cup (phase 1b) never covered all of it. No cup-less drawing of him exists in the
figures' sources (art/stylea/figures: every prompt asks for the cup), so the cup is painted out
here, from his sheet, frame by frame: MADE FROM THE SHEET, RUN build.py AGAIN WHEN IT CHANGES and
look at `build.py --check <folder> --wear mug --hero hotdesker`.

Side row: the cup stands out before the fist, so a box before the hand's point is cleared and
a closed fist is drawn on the point. Front row: the cup lies on the hip; in its box the cup's colours
take the shirt's and the fist is drawn on it. From behind no cup shows.
"""
import numpy as np

from lib import INK, RGB

SKIN = ("2", "3", "4")           # light, base, shade: the steps the heroes' hands share
# The box that is cleared, relative to the hand's point (hands.py): x0, y0, x1, y1 (inclusive).
SIDE_BOX = (-1, -6, 8, 4)
FRONT_BOX = (-4, -6, 4, 4)
# Frames where the box must differ (looked at one by one), and frames without a cup to clear.
SIDE = {}
FRONT = {}
SKIP = {"s": [15], "d": [15]}
# The cup's own colours in his sheet (card, sleeve, coffee) and the fingers round it.
CUP = {tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in (
    "86523A", "7A4A3A", "AE7450", "8D6036", "6F4B32", "5C3626", "3A2218", "4B3F3A", "6C5949", "302A2F", "937A5D",
    "C8B48E", "B8765A", "E0A07A", "F6C8A0", "B88466")}


def _fist(cell: np.ndarray, x: int, y: int) -> None:
    """A closed fist, 3 x 3, its middle on (x, y), an ink line round it where nothing is."""
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            letter = SKIN[0] if dy < 0 and dx < 1 else (SKIN[2] if dy > 0 or dx > 0 else SKIN[1])
            cell[y + dy, x + dx] = (*RGB[letter], 255)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if max(abs(dx), abs(dy)) == 2 and abs(dx) != abs(dy) and cell[y + dy, x + dx, 3] == 0:
                cell[y + dy, x + dx] = (*INK, 255)


def _no_cup(hero: str, fig: dict, src: np.ndarray, hands: dict) -> np.ndarray:
    out = src.copy()
    cw, ch = fig["cell"]
    for r, row in enumerate(fig["facings"]):
        if row == "u":
            continue
        for c in range(fig["cols"]):
            if c in SKIP.get(row, []):
                continue
            cell = out[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            hx, hy = hands["left_hand"][row][c][:2]
            box = (SIDE if row == "s" else FRONT).get(c, SIDE_BOX if row == "s" else FRONT_BOX)
            if box is None:
                continue
            x0, y0, x1, y1 = hx + box[0], hy + box[1], hx + box[2], hy + box[3]
            x0, y0, x1, y1 = max(x0, 1), max(y0, 1), min(x1, cw - 2), min(y1, ch - 2)
            if row == "s":
                cell[y0:y1 + 1, x0:x1 + 1] = 0
                # (the forearm that was cut open gets its ink edge back)
                for y in range(y0, y1 + 1):
                    if cell[y, x0 - 1, 3] > 0 and tuple(cell[y, x0 - 1, :3]) != INK:
                        cell[y, x0] = (*INK, 255)
                _fist(cell, hx, hy)
            else:
                # The cup lies on the shirt: its browns and its card take the shirt's colours
                # (the lit cloth above, the shaded cloth below and at the far side), the ink
                # lines inside the body go, and a fist is drawn on the point.
                solid = cell[..., 3] > 0
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        if not solid[y, x]:
                            continue
                        rgb = tuple(int(v) for v in cell[y, x, :3])
                        inside = solid[y - 1, x] and solid[y + 1, x] and solid[y, x - 1] and solid[y, x + 1]
                        if rgb in CUP or (rgb == INK and inside):
                            cell[y, x] = (*RGB["S" if y > hy or x > hx + 1 else "w"], 255)
                _fist(cell, hx, hy)
    return out


WITHOUT = {"hotdesker": {"left_hand": _no_cup}}
