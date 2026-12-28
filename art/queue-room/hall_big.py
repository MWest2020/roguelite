#!/usr/bin/env python3
"""Azathoth's big hall, room/queue/hall-big.png (720 x 334: the arena of 1440 x 668 world units,
lore round 3, Mark 27 Dec 2026: "Misschien de kamer groter").

Made from room/queue/hall.png (art/queue-room/hall.py) by inserting copies of floor bands, each a
whole number of 16 px floor tiles so the tile grid runs on: 128 px of columns at x 144 and 112 px
at x 448 (after the first), 64 px of rows at y 96 (wide more than deep, so the god at the back
stays in view while the camera follows the player). The corners (the HUD band, the back wall, the
four piper spots, the front edge over the void) stay as they were; the piper spots land at screen
(60, 75), (660, 75), (60, 284), (660, 284), world (120, 150), (1320, 150), (120, 568), (1320, 568)
(enemies.json boss_azathoth arena guards).

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/hall_big.py

Made by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images.
"""
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve()
QUEUE = HERE.parents[2] / "themes" / "b_helpdesk" / "room" / "queue"


def insert_cols(a, at, n):
    return np.concatenate([a[:, :at + n], a[:, at:]], axis=1)


def insert_rows(a, at, n):
    return np.concatenate([a[:at + n], a[at:]], axis=0)


def main():
    a = np.array(Image.open(QUEUE / "hall.png").convert("RGBA"))
    a = insert_cols(a, 144, 128)
    a = insert_cols(a, 448, 112)
    a = insert_rows(a, 96, 64)
    assert a.shape[:2] == (334, 720), a.shape
    Image.fromarray(a).save(QUEUE / "hall-big.png")
    print(QUEUE / "hall-big.png")


if __name__ == "__main__":
    main()
