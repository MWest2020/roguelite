"""The canteen host's eldritch stages in style A, drawn by rule over her style A strip.

v0.10 (Mark, 14 Dec 2026: "Canteen lady ... may show Eldritch characteristics later on"): from
floor 5 a tentacle shows under her apron (e1), from floor 9 two extra eyes and a curling finger
(e2), from floor 13 two more tentacles, glowing eyes and a starry patch of the void on the apron
(e3) (game/object_layer.gd `kantine_stage`, theme.json `npcs.host_e1..host_e3`). The game's own
stages are drawn the same way over her old strip (art/corruption-v10/build.py); without these the
style A look fell back to the old pictures from floor 5 on (mechanics audit, 30 Dec 2026).

Reads `themes/b_helpdesk/stylea/characters/npc-kantine.png` (built by build.py `canteen`) and
writes `npc-kantine-e1/e2/e3.png` next to it: the same four-frame idle strip (rest, rest,
breath, breath; the breath has the head and chest one pixel lower), palette colours only, alpha 0
or 255, the ink outline round what is added (docs/reference/style-a.md sections 2, 3 and 7).
No image model: every pixel is placed here.

    cd /tmp && uv run --quiet --with pillow --with numpy python <wt>/art/stylea/room/host_stages.py [--check=<dir>]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
CHARS = ROOT / "themes/b_helpdesk/stylea/characters"
# (code review M3: a figure keeps to the palette's first 96 colours; the tones after them are the room
# light's alone, figures/build.py FIGURE_COLOURS)
FIGURE_COLOURS = 96
PALETTE = {c.upper() for c in json.loads((ROOT / "art/stylea/palette.json").read_text())["colors"][:FIGURE_COLOURS]}
FRAMES = 4
CELL = 56
# The breath moves the rows above this one down a pixel (build.py npc_strip: 45 % of a 50 high figure).
BREATH_ROW = 28


def rgb(h: str) -> tuple:
    assert h.upper() in PALETTE, h
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


INK = rgb("#14121C")
# A tentacle: light, base, shade, and its suckers (the void's violet, greyed; e3's deep one brighter).
# Figure tones only (code review M3: #9558C0 and #624C8C are the way on's beam on the floor).
GREY = (rgb("#B14DFF"), rgb("#75617F"), rgb("#483B58"), rgb("#D9B0FF"))
DEEP = (rgb("#B14DFF"), rgb("#6B3FD8"), rgb("#483B58"), rgb("#D9B0FF"))
# Her own skin ramp (the style A strip's), for the finger that curls.
SKIN = (rgb("#F6C8A0"), rgb("#E0A07A"), rgb("#B8765A"), None)
EYE_WHITE, EYE_DARK = rgb("#F4F1E8"), rgb("#3A2218")
GLOW_HI, GLOW = rgb("#A8F0FF"), rgb("#2DE2C4")
VOID, VOID_MID, VOID_HI, STAR = rgb("#24163F"), rgb("#3F2578"), rgb("#6B3FD8"), rgb("#D9B0FF")
SWAY = (0, 0, 1, 1)   # the tip's sway per frame (rest, rest, breath, breath): one pixel with the breath


def tentacle(h: int, w: int, pts: list, widths: list, ramp: tuple) -> np.ndarray:
    """A tentacle along the points (x, y), its width per point (pixels across), shaded from the top
    left in three flat steps, suckers on its lower edge. RGBA, no outline yet."""
    layer = np.zeros((h, w, 4), np.uint8)
    mask = np.zeros((h, w), bool)
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(abs(x1 - x0), abs(y1 - y0)) * 4 + 1
        for t in np.linspace(0.0, 1.0, n):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            r = (widths[i] + (widths[i + 1] - widths[i]) * t) / 2.0
            for yy in range(int(np.floor(y - r)), int(np.ceil(y + r)) + 1):
                for xx in range(int(np.floor(x - r)), int(np.ceil(x + r)) + 1):
                    if 0 <= yy < h and 0 <= xx < w and (xx + 0.5 - x - 0.5) ** 2 + (yy + 0.5 - y - 0.5) ** 2 <= max(r, 0.5) ** 2 + 0.25:
                        mask[yy, xx] = True
    hi, base, shade, sucker = ramp
    for y, x in zip(*np.nonzero(mask)):
        up = y == 0 or not mask[y - 1, x]
        left = x == 0 or not mask[y, x - 1]
        down = y == h - 1 or not mask[y + 1, x]
        right = x == w - 1 or not mask[y, x + 1]
        c = hi if (up or left) and not (down and right) else (shade if down or right else base)
        layer[y, x, :3] = c
        layer[y, x, 3] = 255
    if sucker is not None:
        # every second pixel of the lower edge, away from the root, a sucker
        edge = [(y, x) for y, x in zip(*np.nonzero(mask)) if y + 1 < h and not mask[y + 1, x]]
        edge.sort(key=lambda p: (p[1], p[0]))
        for k, (y, x) in enumerate(edge[2:]):
            if k % 2 == 0 and mask[y - 1, x]:
                layer[y - 1, x, :3] = sucker
    return layer


def under(base: np.ndarray, layer: np.ndarray) -> np.ndarray:
    """The layer behind the figure (only where the figure is not), with the ink outline round the
    layer's own pixels where nothing else is: it comes out from under the hem."""
    out = base.copy()
    free = base[..., 3] == 0
    put = (layer[..., 3] > 0) & free
    out[put] = layer[put]
    ring = np.zeros_like(put)
    ring[1:] |= put[:-1]
    ring[:-1] |= put[1:]
    ring[:, 1:] |= put[:, :-1]
    ring[:, :-1] |= put[:, 1:]
    ring &= out[..., 3] == 0
    out[ring, :3] = INK
    out[ring, 3] = 255
    return out


def over(base: np.ndarray, layer: np.ndarray, outline: bool = True) -> np.ndarray:
    """The layer in front of the figure, outlined in ink where it borders anything but itself."""
    out = base.copy()
    put = layer[..., 3] > 0
    if outline:
        ring = np.zeros_like(put)
        ring[1:] |= put[:-1]
        ring[:-1] |= put[1:]
        ring[:, 1:] |= put[:, :-1]
        ring[:, :-1] |= put[:, 1:]
        ring &= ~put
        out[ring, :3] = INK
        out[ring, 3] = 255
    out[put] = layer[put]
    return out


def px(img: np.ndarray, x: int, y: int, c: tuple) -> None:
    img[y, x, :3] = c
    img[y, x, 3] = 255


def stage(frame: np.ndarray, st: int, k: int) -> np.ndarray:
    """Frame k of the strip at stage st (1-3)."""
    h, w = frame.shape[:2]
    lift = 1 if k >= 2 else 0          # the breath: head and chest a pixel lower
    s = SWAY[k]
    out = frame.copy()
    # e1+: a tentacle curls out from under the hem on her right (the viewer's left) and rises past
    # her elbow: the canteen's counter hides her from about row 40 down, so it must reach higher.
    out = under(out, tentacle(h, w, [(15, 46), (10, 45), (7, 41), (6, 36), (7, 32), (9 + s, 30)],
                              [3.8, 3.8, 3.4, 2.8, 2.0, 1.0], GREY if st < 3 else DEEP))
    if st >= 3:
        # e3: two more, on her left (the viewer's right) curling up under the tray, and a short one
        # between her shoes.
        out = under(out, tentacle(h, w, [(29, 47), (34, 47), (39, 46), (43, 43), (45, 39), (44 - s, 36)],
                                  [3.8, 3.8, 3.4, 2.8, 2.0, 1.0], DEEP))
        out = under(out, tentacle(h, w, [(23, 49), (23, 52), (24 + s, 54)], [2.6, 2.0, 1.0], GREY))
    if st >= 2:
        # e2+: a finger of the tray hand curls down under the tray, longer than a finger is.
        out = over(out, tentacle(h, w, [(37, 36), (38, 38), (37 + s, 40)], [1.6, 1.4, 1.0],
                                 SKIN if st < 3 else GREY))
        # Two extra eyes like her own: on the forehead under the hairnet, and on her cheek.
        glow = st >= 3
        for (x, y) in ((24, 16), (18, 23)):
            for i in range(3):
                px(out, x + i, y + lift, INK)
                px(out, x + i, y + 1 + lift, (VOID_HI if glow else EYE_DARK) if i == 1 else (GLOW_HI if glow else EYE_WHITE))
    if st >= 3:
        # e3: her own eyes glow, and a small starry patch of the void opens on the apron.
        for x in (23, 28):
            px(out, x, 19 + lift, GLOW_HI)
            px(out, x, 20 + lift, GLOW)
        patch = {(23, 40): VOID_MID, (24, 40): VOID_MID, (22, 41): VOID_MID, (23, 41): VOID, (24, 41): VOID,
                 (25, 41): VOID_MID, (23, 42): VOID_MID, (24, 42): VOID, (25, 42): VOID_MID, (24, 43): VOID_MID}
        for (x, y), c in patch.items():
            px(out, x, y, c)
        px(out, 24 if k % 2 == 0 else 23, 41 if k % 2 == 0 else 42, STAR)
    return out


def check(img: np.ndarray, name: str) -> None:
    a = img[..., 3]
    assert set(np.unique(a)) <= {0, 255}, name
    for c in {tuple(p) for p in img[a > 0][:, :3]}:
        assert "#%02X%02X%02X" % c in PALETTE, (name, c)


def main() -> None:
    src = np.array(Image.open(CHARS / "npc-kantine.png").convert("RGBA"))
    assert src.shape[1] == CELL * FRAMES and src.shape[0] == CELL, src.shape
    check_dir = next((Path(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--check=")), None)
    sheets = []
    for st in (1, 2, 3):
        strip = np.concatenate([stage(src[:, k * CELL:(k + 1) * CELL], st, k) for k in range(FRAMES)], axis=1)
        check(strip, f"npc-kantine-e{st}")
        Image.fromarray(strip, "RGBA").save(CHARS / f"npc-kantine-e{st}.png", optimize=True)
        print("wrote", f"stylea/characters/npc-kantine-e{st}.png", strip.shape[1], "x", strip.shape[0])
        sheets.append(strip)
    if check_dir is not None:
        check_dir.mkdir(parents=True, exist_ok=True)
        rows = [src] + sheets
        sheet = np.zeros((CELL * len(rows), CELL * FRAMES, 4), np.uint8)
        sheet[..., :3] = (40, 44, 60)
        sheet[..., 3] = 255
        for i, r in enumerate(rows):
            m = r[..., 3] > 0
            sheet[i * CELL:(i + 1) * CELL][m] = r[m]
        Image.fromarray(sheet, "RGBA").resize((sheet.shape[1] * 6, sheet.shape[0] * 6), Image.NEAREST).save(check_dir / "host-stages.png")
        print("check", check_dir / "host-stages.png")


if __name__ == "__main__":
    main()
