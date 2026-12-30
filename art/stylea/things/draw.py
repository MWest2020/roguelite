#!/usr/bin/env python3
"""Style A's small sprites, drawn new in code at their style A size (docs/reference/style-a.md
§3-§5): hearts, pickups, chests, the pedestal, the way up (shots, bursts and dust: fx.py). The game's own
sprite of the same path is the design that is followed (what it is, its shape family, its
colour role); no pixel of it is used. Rules: palette colours only, alpha 0 or 255, lit from the
top left in three flat steps (light edge, base, shade edge), an ink outline on objects and
pickups, a dark rim of its own hue on shots and effects.

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/things/draw.py

Called by build.py. Sizes: 4/3 of the game's frame, up to the next multiple of 4; the hearts are
laid out so `game/hud.gd` slices them with its own constant (see `hearts`).
"""
import json
import pathlib

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent.parent.parent / "themes" / "b_helpdesk" / "stylea"
# (the first 103: the two pink floor tones appended for issue #170 are the room light's, never a thing's)
PAL = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((HERE.parent / "palette.json").read_text())["colors"][:103]]
_PAL = np.array(PAL, np.float64)


def _lab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


_PAL_LAB = _lab(_PAL)


def C(hexcode: str) -> tuple:
    """A colour by hex, sent to the palette (so every colour named here is a palette colour)."""
    rgb = np.array([int(hexcode[i:i + 2], 16) for i in (1, 3, 5)], np.float64)
    return PAL[int(((_PAL_LAB - _lab(rgb)) ** 2).sum(-1).argmin())]


INK = C("#14121C")
WHITE = C("#FFFFFF")
PAPER = C("#F4F1E8")
RED = [C("#FF8A7A"), C("#E5484D"), C("#9E2A36"), C("#5A1A26")]
AMBER = [C("#FFC56B"), C("#FF9F1C"), C("#D9621A"), C("#8A3A0C")]
GOLD = [C("#FFF2A8"), C("#FFD84A"), C("#D9A51E"), C("#8A6A10")]
PINK = [C("#FFD0E4"), C("#FF8CC0"), C("#FF2E88"), C("#C22670"), C("#7A1848")]
CYAN = [C("#A8F0FF"), C("#2DE2C4"), C("#12A5B0"), C("#0C5F6B")]
BLUE = [C("#A8D8FF"), C("#4DA3FF"), C("#2458A6"), C("#18305C")]
VIOLET = [C("#D9B0FF"), C("#B14DFF"), C("#6B3FD8"), C("#3F2578"), C("#24163F")]
GLOOM = [C("#7E6F9C"), C("#5B4A84"), C("#483B58"), C("#24163F")]
STEEL = [C("#99AFBA"), C("#6A7182"), C("#56607A"), C("#2B3140")]
BOX = [C("#E0CBA3"), C("#C8B48E"), C("#937A5D"), C("#6F4B32")]
SMOKE = [C("#828C91"), C("#6A7182"), C("#56607A")]
CREAM = C("#E8F5C8")


class Art:
    def __init__(self, w: int, h: int):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.w, self.h = w, h

    def put(self, mask: np.ndarray, colour: tuple) -> None:
        self.a[mask] = (*colour, 255)

    def px(self, x: int, y: int, colour: tuple) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = (*colour, 255)

    def rect(self, x: int, y: int, w: int, h: int, colour: tuple) -> None:
        self.a[max(y, 0):y + h, max(x, 0):x + w] = (*colour, 255)

    def solid(self) -> np.ndarray:
        return self.a[..., 3] > 0

    def shape(self, mask: np.ndarray, ramp: list, rim: tuple) -> None:
        """A flat shape in three steps lit from the top left, with a one-pixel rim outside it."""
        light, base, shade = ramp[0], ramp[1], ramp[2]
        up = np.zeros_like(mask)
        up[1:, 1:] = mask[:-1, :-1]
        dn = np.zeros_like(mask)
        dn[:-1, :-1] = mask[1:, 1:]
        # (the edge that faces the light, the edge that faces away)
        top = np.zeros_like(mask)
        top[1:] = mask[:-1]
        left = np.zeros_like(mask)
        left[:, 1:] = mask[:, :-1]
        bot = np.zeros_like(mask)
        bot[:-1] = mask[1:]
        right = np.zeros_like(mask)
        right[:, :-1] = mask[:, 1:]
        self.put(ndi.binary_dilation(mask, structure=np.ones((3, 3), bool) if False else ndi.generate_binary_structure(2, 1)) & ~mask, rim)
        self.put(mask, base)
        self.put(mask & (~bot | ~right), shade)
        self.put(mask & (~top | ~left) & ~(mask & ~bot & ~left) & ~(mask & ~right & ~top), light)

    def rim(self, colour: tuple) -> None:
        s = self.solid()
        self.put(ndi.binary_dilation(s, structure=ndi.generate_binary_structure(2, 1)) & ~s, colour)

    def save(self, rel: str) -> None:
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(self.a, "RGBA").save(p, optimize=True)


def grid(w: int, h: int):
    return np.mgrid[0:h, 0:w][::-1]          # x, y


def disc(w: int, h: int, cx: float, cy: float, r: float, ry: float = 0.0) -> np.ndarray:
    x, y = grid(w, h)
    return ((x - cx) / r) ** 2 + ((y - cy) / (ry or r)) ** 2 <= 1.0


def poly(w: int, h: int, pts: list) -> np.ndarray:
    from PIL import ImageDraw
    img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(img).polygon(pts, fill=255)
    return np.asarray(img) > 0


def rows(text: str) -> list:
    return [r for r in text.strip("\n").split("\n")]


def stamp(art: Art, text: str, legend: dict, ox: int = 0, oy: int = 0) -> None:
    for y, row in enumerate(rows(text)):
        for x, ch in enumerate(row):
            if ch in legend:
                art.px(ox + x, oy + y, legend[ch])


# ------------------------------------------------------------------ hearts

HEART = """
..KKK...KKK..
.KhhbK.KbbbK.
KhwhbbKbbbbdK
KhwbbbbbbbbdK
KhbbbbbbbbbdK
KbbbbbbbbbddK
.KbbbbbbbbdK.
..KbbbbbbdK..
...KbbbbdK...
....KbbdK....
.....KdK.....
......K......
"""


def _heart(art: Art, ox: int, oy: int, left: list, right: list, only_left: bool = False) -> None:
    """`left`, `right`: [highlight, light, base, shade] for each half (a half heart has two)."""
    for y, row in enumerate(rows(HEART)):
        for x, ch in enumerate(row):
            if ch == "." or (only_left and x > 6):
                continue
            r = left if x <= 6 else right
            col = INK if ch == "K" else {"w": r[0], "h": r[1], "b": r[2], "d": r[3]}[ch]
            art.px(ox + x, oy + y, col)
    if only_left:
        # (the cut edge of a half container is closed with ink)
        for y, row in enumerate(rows(HEART)):
            if row[6] != "." and row[6] != "K":
                art.px(ox + 6, oy + y, INK)


def hearts() -> None:
    """hud/hearts.png: 12 frames, hud/backup-break.png: 3. The HUD slices by HEART = 11 x 10
    layout units, 14 2/3 x 13 1/3 pixels, which is no whole number: so the strip is 12 x 14 2/3 =
    176 pixels wide and 16 high (layout 132 x 12), and every heart is 13 x 13 pixels drawn inside
    its slot with a clear pixel on each side. The game's own slicing then shows each heart whole
    and pixel for pixel; no constant changes."""
    red = [RED[0], RED[0], RED[1], RED[2]]
    red_empty = [RED[3], RED[3], C("#3A2218"), C("#3A2218")]
    amber = [WHITE, AMBER[0], AMBER[1], AMBER[2]]
    amber_empty = [AMBER[3], AMBER[3], C("#3A2218"), C("#3A2218")]
    gloom = [GLOOM[0], GLOOM[0], GLOOM[1], GLOOM[2]]
    gloom_empty = [GLOOM[2], GLOOM[2], GLOOM[3], GLOOM[3]]
    frames = [(red, red), (red, red_empty), (red_empty, red_empty), (amber, amber), (amber, amber_empty),
              (gloom, gloom), (gloom, gloom_empty), (gloom_empty, gloom_empty),
              (red, None), (red_empty, None), (gloom, None), (gloom_empty, None)]
    art = Art(176, 16)
    for k, (l, r) in enumerate(frames):
        ox = int(np.floor(k * 44 / 3)) + 1
        _heart(art, ox, 1, l, r or l, r is None)
        if 3 <= k <= 4:
            # A backup heart is a battery: two terminals on top, a bolt in it.
            art.rect(ox + 2, 0, 3, 1, STEEL[0])
            art.rect(ox + 8, 0, 3, 1, STEEL[0])
            for x, y in ((7, 3), (6, 4), (5, 5), (6, 5), (7, 5), (6, 6), (5, 7)):
                art.px(ox + x, 1 + y, WHITE if k == 3 or x <= 6 else AMBER[3])
        if 5 <= k <= 7 or k >= 10:
            # A gloom heart is cracked: a notch at the top, a crack down.
            for x, y in ((6, 2), (6, 3), (5, 4), (6, 5), (6, 6), (7, 7)):
                if k < 10 or x <= 6:
                    art.px(ox + x, 1 + y, INK)
    art.save("hud/hearts.png")
    # A spent backup heart breaks: cracked, apart, in pieces.
    art = Art(44, 16)
    for k in range(3):
        ox = int(np.floor(k * 44 / 3)) + 1
        tmp = Art(13, 13)
        _heart(tmp, 0, 1, amber, amber)
        if k == 0:
            for x, y in ((6, 1), (7, 2), (6, 3), (5, 4), (6, 5), (7, 6), (6, 7), (6, 8), (6, 9)):
                tmp.px(x, 1 + y, WHITE)
            art.a[0:13, ox:ox + 13] = tmp.a
        elif k == 1:
            art.a[1:13, ox:ox + 6] = tmp.a[1:13, 0:6]
            art.a[2:14, ox + 7:ox + 13] = tmp.a[1:13, 7:13]
            for y in (3, 6, 9):
                art.px(ox + 6, y, WHITE)
        else:
            for x, y, c in ((1, 3, AMBER[1]), (2, 3, AMBER[1]), (2, 4, AMBER[2]), (10, 2, AMBER[0]), (11, 3, AMBER[1]), (4, 9, AMBER[2]),
                            (5, 10, AMBER[2]), (9, 8, AMBER[1]), (9, 9, AMBER[2]), (6, 5, WHITE), (3, 12, AMBER[3]), (10, 12, AMBER[3]), (7, 1, STEEL[0])):
                art.px(ox + x, y, c)
    art.save("hud/backup-break.png")


# ------------------------------------------------------------------ pickups and room objects

def pickups() -> None:
    # Uptime: a red heart on a white card (it lies on a dark floor and must read from afar).
    art = Art(20, 20)
    _heart(art, 3, 4, [WHITE, RED[0], RED[1], RED[2]], [WHITE, RED[0], RED[1], RED[2]])
    s = art.solid()
    art.put(ndi.binary_dilation(s, structure=ndi.generate_binary_structure(2, 1)) & ~s, WHITE)
    art.rim(INK)
    art.save("props/uptime.png")
    # Firewall: a shield heart in amber with a bolt, the same white edge.
    art = Art(20, 20)
    _heart(art, 3, 4, [WHITE, AMBER[0], AMBER[1], AMBER[2]], [WHITE, AMBER[0], AMBER[1], AMBER[2]])
    for x, y in ((7, 3), (6, 4), (5, 5), (6, 5), (7, 5), (6, 6), (5, 7)):
        art.px(3 + x, 4 + y, WHITE)
    art.rect(5, 3, 3, 1, STEEL[0])
    art.rect(11, 3, 3, 1, STEEL[0])
    s = art.solid()
    art.put(ndi.binary_dilation(s, structure=ndi.generate_binary_structure(2, 1)) & ~s, WHITE)
    art.rim(INK)
    art.save("props/firewall.png")
    # A coin.
    art = Art(12, 12)
    art.shape(disc(12, 12, 5.5, 5.5, 4.6), GOLD, INK)
    art.rect(5, 4, 2, 4, GOLD[2])
    art.px(5, 4, GOLD[0])
    art.save("props/coin.png")


PARCEL = """
........................
........................
....KKKKKKKKKKKKKKKK....
...KlllllllttlllllllK...
..KlbbbbbbbttbbbbbbbbK..
..KKKKKKKKKKKKKKKKKKKK..
..KlbbbbbbbttbbbbbbbdK..
..KlbbbbbbbttbbbbbbbdK..
..KlbbbbbbbttbbbbbbbdK..
..KlbbbwwwbttbbbbbbbdK..
..KlbbbwwwbttbbbbbbbdK..
..KlbbbbbbbttbbbbbbbdK..
..KlbbbbbbbttbbbbbbbdK..
..KlbbbbbbbttbbbbbbbdK..
..KbdddddddttdddddddDK..
..KKKKKKKKKKKKKKKKKKKK..
........................
........................
........................
........................
"""
PARCEL_OPEN = """
........................
.KKKKK............KKKKK.
.KlbbbK..........KbbbdK.
..KlbbbK........KbbbdK..
...KlbbKKKKKKKKKKbbdK...
..KKKKKDDDDDDDDDDKKKKK..
..KlbbKDDDDDDDDDDKbbdK..
..KlbbbKKKKKKKKKKbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KlbbbwwwbbbbbbbbbbdK..
..KlbbbwwwbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KbddddddddddddddddDK..
..KKKKKKKKKKKKKKKKKKKK..
........................
........................
........................
........................
"""
LUNCH = """
........................
........................
....KKKKKKKKKKKKKKKK....
...KrrrrrrrrrrrrrrrrK...
..KrhhhhhhhhhhhhhhhrrK..
..KrrrrrrrrrrrrrrrrrdK..
..KKKKKKKKKssKKKKKKKKK..
..KlbbbbbbKssKbbbbbbdK..
..KlbbbbbbbKKbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KbddddddddddddddddDK..
..KKKKKKKKKKKKKKKKKKKK..
........................
........................
........................
"""
LUNCH_OPEN = """
...KKKKKKKKKKKKKKKKKK...
..KrhhhhhhhhhhhhhhhhrK..
..KrrrrrrrrrrrrrrrrrdK..
..KrDDDDDDDDDDDDDDDDdK..
..KrDDDDDDDDDDDDDDDDdK..
..KKKKKKKKKKKKKKKKKKKK..
..KDDDDDDDDDDDDDDDDDDK..
..KlbbbbbbbssbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbdK..
..KbddddddddddddddddDK..
..KKKKKKKKKKKKKKKKKKKK..
........................
........................
........................
"""
PEDESTAL = """
................................
................................
................................
................................
..KKKKKKKKKKKKKKKKKKKKKKKKKKKK..
.KhhhhhhhhhhhhhhhhhhhhhhhhhhhhK.
.KhllllllllllllllllllllllllllbK.
.KlbbbbbbbbbbbbbbbbbbbbbbbbbbdK.
.KKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.
..KlbbbbbbbbbbbbbbbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbbbbbbbbbdK..
..KlbbbbbKKKKKKKKKKKKbbbbbbbdK..
..KlbbbbbKccccccccccKbbbbbbbdK..
..KlbbbbbKKKKKKKKKKKKbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbbbbbbbbbdK..
..KlbbbbbbbbbbbbbbbbbbbbbbbbdK..
..KbddddddddddddddddddddddddDK..
..KKKKKKKKKKKKKKKKKKKKKKKKKKKK..
................................
................................
................................
................................
................................
................................
"""


def objects() -> None:
    box = {"K": INK, "l": BOX[0], "b": BOX[1], "d": BOX[2], "D": BOX[3], "t": PAPER, "w": WHITE}
    for name, text in (("parcel", PARCEL), ("parcel-open", PARCEL_OPEN)):
        art = Art(24, 20)
        stamp(art, text, box, 0, 4)
        art.a[:] = np.roll(art.a, 0, 0)
        art.save(f"props/{name}.png")
    tin = {"K": INK, "r": RED[1], "h": RED[0], "d": RED[2], "D": C("#3A2218"), "l": STEEL[0], "b": STEEL[1], "s": GOLD[1]}
    tin["d"] = STEEL[2]
    for name, text in (("lunchbox", LUNCH), ("lunchbox-open", LUNCH_OPEN)):
        art = Art(24, 16)
        stamp(art, text, tin, 0, 3)
        art.save(f"props/{name}.png")
    art = Art(32, 24)
    stamp(art, PEDESTAL, {"K": INK, "h": STEEL[0], "l": STEEL[1], "b": STEEL[2], "d": STEEL[3], "D": STEEL[3], "c": CYAN[1]}, 0, 6)
    art.save("props/pedestal.png")
    # The way up: four steps going up to the right of a small green sign with an arrow.
    art = Art(48, 36)
    for k in range(4):
        x0, y0 = 3 + k * 3, 29 - k * 7
        w = 28 - k * 3
        art.rect(x0, y0 - 6, w, 7, INK)
        art.rect(x0 + 1, y0 - 5, w - 2, 2, STEEL[0])
        art.rect(x0 + 1, y0 - 3, w - 2, 3, STEEL[1] if k % 2 == 0 else STEEL[2])
        art.rect(x0 + 1, y0 - 5, 1, 5, STEEL[0])
    art.rect(2, 30, 31, 1, INK)
    # The sign.
    art.rect(38, 8, 8, 9, INK)
    art.rect(39, 9, 6, 7, C("#3C9A48"))
    art.rect(39, 9, 6, 1, C("#9BE564"))
    for x, y in ((42, 10), (41, 11), (42, 11), (43, 11), (40, 12), (41, 12), (42, 12), (43, 12), (44, 12), (42, 13), (42, 14)):
        art.px(x, y, WHITE)
    art.rect(41, 17, 2, 13, INK)
    art.rect(39, 30, 6, 1, INK)
    art.save("props/lift.png")
    envelope()


def envelope() -> None:
    """The performance review's envelope (the make-or-break room, game/object_layer.gd `envelope`):
    a sealed envelope propped up on a small side table with a drawer; opened, the flap stands up and
    the letter shows; lit (the player at it), the ink outline turns light, as a note's does.
    40 x 32: the game's 30 x 22 at 4/3, up to a multiple of 4 (mechanics audit, 30 Dec 2026: the
    look fell back to the game's picture)."""
    wood = {"K": INK, "h": BOX[0], "b": BOX[1], "d": BOX[2], "D": BOX[3], "s": STEEL[1]}
    paper = [PAPER, C("#E0CBA3"), C("#C8B48E")]
    for name, opened in (("envelope", False), ("envelope-open", True)):
        art = Art(40, 32)
        # The table: its top (a light front edge), its front with a drawer on the right, two legs.
        art.rect(2, 15, 36, 1, INK)
        art.rect(1, 16, 38, 4, INK)
        art.rect(2, 16, 36, 1, wood["h"])
        art.rect(2, 17, 36, 2, wood["b"])
        art.rect(2, 19, 36, 1, wood["d"])
        art.rect(3, 20, 34, 6, INK)
        art.rect(4, 20, 32, 5, wood["b"])
        art.rect(4, 20, 1, 5, wood["h"])
        art.rect(35, 20, 1, 5, wood["d"])
        art.rect(4, 24, 32, 1, wood["d"])
        art.rect(23, 21, 11, 3, INK)
        art.rect(24, 22, 9, 1, wood["d"])
        art.rect(27, 22, 3, 1, wood["s"])
        for x in (4, 32):
            art.rect(x, 26, 4, 5, INK)
            art.rect(x + 1, 26, 2, 4, wood["d"])
            art.px(x + 1, 26, wood["b"])
        # The envelope, propped up on the table top: paper in three steps, the flap's V a step
        # darker, a red seal in the middle.
        ex, ey, ew, eh = 11, 5, 18, 11
        if opened:
            # the letter sticking up out of it, and the flap folded up behind
            art.rect(ex + 2, ey - 5, ew - 4, 8, INK)
            art.rect(ex + 3, ey - 4, ew - 6, 7, WHITE)
            for k in range(3):
                art.rect(ex + 5, ey - 3 + 2 * k, ew - 10 - 2 * (k % 2), 1, C("#828C91"))
        art.rect(ex, ey, ew, eh, INK)
        art.rect(ex + 1, ey + 1, ew - 2, eh - 2, paper[1])
        art.rect(ex + 1, ey + 1, ew - 2, 1, paper[0])
        art.rect(ex + 1, ey + 1, 1, eh - 2, paper[0])
        art.rect(ex + 1, ey + eh - 2, ew - 2, 1, paper[2])
        art.rect(ex + ew - 2, ey + 1, 1, eh - 2, paper[2])
        half = (ew - 2) // 2
        for k in range(half):
            y = ey + 1 + (k * (eh - 4)) // half if not opened else ey + eh - 3 - (k * (eh - 5)) // half
            art.px(ex + 1 + k, y, paper[2])
            art.px(ex + ew - 2 - k, y, paper[2])
        if not opened:
            cx, cy = ex + ew // 2 - 1, ey + eh // 2
            art.rect(cx - 1, cy - 1, 4, 3, RED[2])
            art.rect(cx, cy - 1, 2, 2, RED[1])
            art.px(cx, cy - 1, RED[0])
        art.save(f"props/{name}.png")
        if not opened:
            lit = art.a.copy()
            s = art.a
            a = s[..., 3] > 0
            m = a & (s[..., :3] == INK).all(-1)
            pad = np.pad(a, 1)
            inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
            lit[m & ~inner, :3] = C("#C4C8CC")
            art.a = lit
            art.save("props/envelope-lit.png")


# ------------------------------------------------------------------ shots, bursts, dust

# Drawn by fx.py (a shot once per direction with its trail, bursts as clustered pixel puffs).


def main() -> None:
    hearts()
    pickups()
    objects()
    import importlib.util
    spec = importlib.util.spec_from_file_location("things_fx", HERE / "fx.py")
    fx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fx)
    fx.main()


if __name__ == "__main__":
    main()
