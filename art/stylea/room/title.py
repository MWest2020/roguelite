#!/usr/bin/env python3
"""Style A's title picture, themes/b_helpdesk/stylea/title/title.png: the office after hours.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/room/title.py

Built from the room kit, so the title is the game's own room: the bare room base (floor, wall,
skirting: build.py), the open way on, the kit's desks with their chairs and partition posts, a
copier, a cabinet, a water cooler and two plants, lit by the game's own rules (light_check.py:
the violet beam, a halo and a pool for every screen, the floor's dark edges, the shadows).
The picture is the room 24 rows lower under a dark band (the title's wall is not behind a HUD
bar); the game draws its name and its menu over it (game/title_menu.gd). No model, no new
picture: everything on it is a picture of the kit (PROVENANCE.md).
(Until 29 Dec 2026 art/stylea/things/build.py made this file from a generated scene; the gate's
round 4: "checkerboard floor and oval halos differ from the game", "dirty remnants".)
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import light_check as lc  # noqa: E402

BAND = 24
BAND_COLOUR = (0x1E, 0x22, 0x30)
FOOT = 78
# [picture, x of its foot's middle, y of its foot] on the room's own grid.
PIECES = [
    ("room/plant.png", 40, FOOT), ("room/copier.png", 84, FOOT),
    ("room/desk.png", 150, FOOT), ("room/chair-back.png", 139, FOOT + 17), ("room/post.png", 184, FOOT),
    ("room/desk-b.png", 222, FOOT), ("room/chair-back.png", 211, FOOT + 17), ("room/cabinet.png", 268, FOOT),
    ("room/desk.png", 404, FOOT), ("room/chair-back.png", 393, FOOT + 17), ("room/post.png", 438, FOOT),
    ("room/desk-b.png", 476, FOOT), ("room/chair-back.png", 465, FOOT + 17), ("room/cooler.png", 528, FOOT),
    ("room/printer.png", 572, FOOT), ("room/plant.png", 604, FOOT),
]


def main() -> None:
    data = json.loads((lc.OUT / "room" / "light.json").read_text())
    pal = lc.palette()
    sc = lc.Scene(data)
    sc.door(0, 320)
    for rel, x, y in PIECES:
        sc.piece(rel, x, y)
    room = np.asarray(sc.render(lc.indexed(lc.OUT / "room" / "base-bare.png", pal), data["rows"], pal, 320).convert("RGB"))
    out = np.zeros((lc.H, lc.W, 3), np.uint8)
    out[:BAND] = BAND_COLOUR
    out[BAND:] = room[:lc.H - BAND]
    colours = {tuple(int(v) for v in c) for c in pal}
    assert {tuple(int(v) for v in c) for c in np.unique(out.reshape(-1, 3), axis=0)} <= colours
    (lc.OUT / "title").mkdir(exist_ok=True)
    Image.fromarray(out).save(lc.OUT / "title" / "title.png", optimize=True)
    print("title.png")


if __name__ == "__main__":
    main()
