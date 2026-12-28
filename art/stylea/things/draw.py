#!/usr/bin/env python3
"""Style A's small sprites, drawn new in code at their style A size (docs/reference/style-a.md
§3-§5): hearts, pickups, chests, the pedestal, the way up, shots, bursts, dust. The game's own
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
PAL = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((HERE.parent / "palette.json").read_text())["colors"]]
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


# ------------------------------------------------------------------ shots

def _shot(w: int, h: int, mask: np.ndarray, ramp: list = None, rim: tuple = None) -> Art:
    art = Art(w, h)
    art.shape(mask, ramp or [PINK[1], PINK[2], PINK[3]], rim or PINK[4])
    return art


def _card(w: int = 20, h: int = 12, notch: bool = False) -> np.ndarray:
    m = np.zeros((h, w), bool)
    m[1:h - 1, 1:w - 1] = True
    for y, x in ((1, 1), (1, w - 2), (h - 2, 1), (h - 2, w - 2)):
        m[y, x] = False
    if notch:
        m[h // 2 - 1:h // 2 + 1, 1] = False
        m[h // 2 - 1:h // 2 + 1, w - 2] = False
    return m


def shots() -> None:
    # The player's default shot: a ticket page, paper with a cyan edge (the player's colour).
    art = Art(24, 16)
    art.shape(_card(24, 16)[...] & True, [WHITE, PAPER, C("#DCE6EC")], CYAN[2])
    m = np.zeros((16, 24), bool)
    m[2:14, 2:22] = True
    art.put(m & ~np.pad(m, 1)[2:, 2:][:16, :24] if False else np.zeros_like(m), WHITE)
    art.rect(2, 2, 20, 1, CYAN[0])
    art.rect(2, 2, 1, 12, CYAN[0])
    art.rect(5, 6, 9, 1, STEEL[1])
    art.rect(5, 9, 7, 1, STEEL[1])
    art.rect(17, 3, 4, 10, STEEL[3])
    art.rect(17, 3, 1, 10, STEEL[1])
    art.save("projectiles/default.png")
    # Its trail: a short curl of cable.
    art = Art(24, 12)
    for x in range(2, 22):
        y = 6 + int(round(2.0 * np.sin((x - 2) / 19.0 * 2 * np.pi)))
        art.px(x, y, CYAN[0])
        art.px(x, y + 1, CYAN[1])
    art.rim(CYAN[3])
    art.save("projectiles/trail-cable.png")
    # The card family (frame A's pink tickets): a bright pink face, a darker pink rim.
    art = _shot(20, 12, _card(20, 12, True))
    for y in range(2, 10, 2):
        art.px(6, y, PINK[0])
    art.rect(9, 5, 6, 2, PINK[0])
    art.save("projectiles/e-ticket.png")
    art = _shot(20, 12, _card(20, 12))               # the Customer's complaint: a card with a scowl
    for x, y in ((5, 3), (6, 4), (7, 5), (14, 3), (13, 4), (12, 5)):
        art.px(x, y, PINK[4])
    art.rect(6, 6, 2, 1, WHITE)
    art.rect(12, 6, 2, 1, WHITE)
    art.rect(7, 8, 6, 1, PINK[4])
    art.save("projectiles/e-complaint.png")
    art = _shot(20, 12, _card(20, 12))               # the Postman's parcel: a box with tape across
    art.rect(9, 2, 2, 8, PINK[0])
    art.rect(2, 5, 16, 2, PINK[0])
    art.rect(9, 5, 2, 2, WHITE)
    art.save("projectiles/e-parcel.png")
    art = _shot(20, 12, _card(20, 12))               # a keycap: a raised top with a legend
    art.rect(4, 3, 12, 5, PINK[1])
    art.rect(4, 3, 12, 1, PINK[0])
    art.rect(8, 5, 4, 1, WHITE)
    art.save("projectiles/e-keycap.png")
    # The circle family.
    art = _shot(16, 16, disc(16, 16, 7.5, 7.5, 6.2))
    art.put(disc(16, 16, 7.5, 7.5, 3.2), PINK[3])
    art.put(disc(16, 16, 7.5, 7.5, 1.6), WHITE)
    art.save("projectiles/e-circle.png")
    m = disc(16, 16, 7.5, 6.5, 6.2, 5.0)             # the Manager's chat bubble: a tail, three dots
    m[11:13, 3:6] = True
    m[13, 3:5] = True
    art = _shot(16, 16, m)
    for x in (5, 8, 11):
        art.px(x, 6, WHITE)
        art.px(x, 7, WHITE)
    art.save("projectiles/e-chat.png")
    art = _shot(16, 16, disc(16, 16, 7.0, 7.5, 5.6) | (np.abs(grid(16, 16)[0] - 13) <= 1) & (np.abs(grid(16, 16)[1] - 7.5) <= 2.5))
    art.put(disc(16, 16, 7.0, 7.5, 3.4), PINK[0])     # a cup seen from above: the rim, the coffee
    art.put(disc(16, 16, 7.0, 7.5, 2.4), PINK[4])
    art.px(6, 6, PINK[3])
    art.save("projectiles/e-coffee.png")
    # The diamond family.
    x, y = grid(20, 20)
    dia = np.abs(x - 9.5) + np.abs(y - 9.5) <= 8.0
    art = _shot(20, 20, dia)
    art.put(np.abs(x - 9.5) + np.abs(y - 9.5) <= 3.0, WHITE)
    art.save("projectiles/e-diamond.png")
    art = _shot(20, 20, dia)                          # a memo: a white page in it, a corner folded
    art.rect(6, 6, 8, 8, WHITE)
    art.rect(11, 6, 3, 3, PINK[1])
    art.rect(8, 10, 4, 1, PINK[3])
    art.rect(8, 12, 4, 1, PINK[3])
    art.save("projectiles/e-memo.png")
    art = _shot(20, 20, dia)                          # a form: ruled lines and a box to tick
    for yy in (7, 10, 13):
        art.rect(6, yy, 8, 1, WHITE)
    art.rect(9, 4, 2, 2, WHITE)
    art.save("projectiles/e-form.png")
    # The arrow family: a dart that points where it flies (to the right here).
    m = poly(20, 12, [(18, 5.5), (9, 1), (11, 4), (1, 3), (4, 5.5), (1, 8), (11, 7), (9, 10)])
    art = _shot(20, 12, m)
    art.rect(12, 5, 4, 2, WHITE)
    art.save("projectiles/e-fish.png")
    # The star family: a crescent, its back leading.
    m = disc(20, 20, 9.5, 9.5, 8.0) & ~disc(20, 20, 14.0, 9.5, 6.6)
    art = _shot(20, 20, m)
    art.save("projectiles/e-crescent.png")


# ------------------------------------------------------------------ bursts and dust

def _blob(n: int, lobes: list) -> np.ndarray:
    m = np.zeros((n, n), bool)
    for cx, cy, r in lobes:
        m |= disc(n, n, cx, cy, r)
    return m


def _rings(art: Art, mask: np.ndarray, colours: list, steps: list) -> None:
    """A glow in flat bands: `mask` in colours[0], then each band `steps[k]` pixels further in."""
    cur = mask
    for k, col in enumerate(colours):
        art.put(cur, col)
        if k < len(steps):
            cur = ndi.binary_erosion(cur, iterations=steps[k])


def bursts() -> None:
    n = 64
    x, y = grid(n, n)
    # 0: the flash: a small white star.
    art = Art(n, n)
    m = disc(n, n, 31.5, 31.5, 5.5)
    _rings(art, m, [CREAM, WHITE], [2])
    for d in range(7, 13):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            art.px(31 + dx * d + (dx > 0), 31 + dy * d + (dy > 0), CYAN[0] if d < 10 else C("#00E5FF"))
    for d in range(5, 8):
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            art.px(31 + dx * d + (dx > 0), 31 + dy * d + (dy > 0), C("#00E5FF"))
    art.save("fx/boom-0.png")
    # 1: the ball grows, arcs jump from it.
    art = Art(n, n)
    # (six arcs: each a zigzag of short straight runs away from the ball)
    for sx, sy in ((1, -1), (-1, -1), (1, 1), (-1, 1), (1, 0), (-1, 0)):
        px_, py_ = 31 + sx * 9, 31 + sy * 7
        for k in range(15):
            art.px(px_, py_, C("#00E5FF"))
            run = (k // 3) % 2 == 0
            if sy == 0:
                px_ += sx
                py_ += (1 if run else -1) if k % 3 == 2 else 0
            else:
                px_ += sx if run or k % 3 == 0 else 0
                py_ += sy if not run or k % 3 == 0 else 0
    m = _blob(n, [(31.5, 31.5, 12.0), (25, 27, 6.0), (38, 36, 6.5), (37, 25, 5.0)])
    _rings(art, m, [CYAN[0], CREAM, WHITE], [3, 3])
    art.put(ndi.binary_dilation(m) & ~m, C("#00E5FF"))
    art.save("fx/boom-1.png")
    # 2: the burst at its largest: white, cream, pale cyan, cyan, a violet rim.
    art = Art(n, n)
    m = _blob(n, [(31.5, 31.5, 22.0), (18, 22, 9.0), (46, 20, 8.0), (48, 42, 10.0), (20, 46, 9.0), (32, 12, 7.0), (33, 52, 7.0)])
    _rings(art, m, [VIOLET[2], C("#00E5FF"), CYAN[0], CREAM, WHITE], [3, 3, 4, 4])
    for sx_, sy_ in ((6, 20), (57, 30), (12, 54), (50, 56), (44, 6), (8, 38)):
        art.rect(sx_, sy_, 2, 2, BOX[1])
    art.save("fx/boom-2.png")
    # 3: it breaks into a ring: smoke with the last light in it.
    art = Art(n, n)
    ring = (_blob(n, [(31.5, 31.5, 23.0), (16, 20, 8.0), (48, 22, 8.0), (46, 46, 9.0), (18, 44, 8.0)]) & ~_blob(n, [(31.5, 31.5, 9.0), (36, 28, 5.0)]))
    _rings(art, ring, [VIOLET[2], SMOKE[2]], [2])
    for cx, cy, r, col in ((20, 22, 5.5, CYAN[0]), (44, 21, 5.0, CREAM), (21, 43, 5.0, CREAM), (45, 43, 5.5, CYAN[0])):
        art.put(disc(n, n, cx, cy, r) & ring, col)
    for sx_, sy_ in ((5, 12), (58, 14), (6, 50), (56, 54), (31, 3), (31, 60)):
        art.px(sx_, sy_, C("#00E5FF"))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            art.px(sx_ + dx, sy_ + dy, C("#00E5FF"))
    art.save("fx/boom-3.png")
    # 4, 5: four puffs of smoke drifting apart, then small.
    for k, (r, d) in enumerate(((8.5, 15), (5.0, 19))):
        art = Art(n, n)
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            cx, cy = 31.5 + sx * d, 31.5 + sy * d
            puff = _blob(n, [(cx, cy, r), (cx + sx * r * 0.6, cy - r * 0.3, r * 0.7), (cx - sx * r * 0.5, cy + r * 0.5, r * 0.65)])
            art.shape(puff, [SMOKE[0], SMOKE[1], SMOKE[2]], GLOOM[2])
        if k == 0:
            for sx_, sy_ in ((4, 6), (59, 8), (5, 57), (58, 58)):
                art.rect(sx_, sy_, 2, 2, CYAN[0])
        art.save(f"fx/boom-{4 + k}.png")
    # A spark: a small plus.
    art = Art(4, 4)
    art.rect(1, 0, 2, 4, CYAN[0])
    art.rect(0, 1, 4, 2, CYAN[0])
    art.rect(1, 1, 2, 2, WHITE)
    art.save("fx/spark.png")
    # Dust of a computer that bursts: a puff, a larger one with chips, a thin ring.
    dust = [WHITE, PAPER, C("#C4C8CC")]
    art = Art(32, 32)
    art.shape(_blob(32, [(15.5, 16, 5.0), (19, 14, 3.5), (12, 18, 3.0)]), dust, STEEL[1])
    art.save("props/dust-0.png")
    art = Art(32, 32)
    art.shape(_blob(32, [(15.5, 15.5, 8.0), (22, 12, 4.5), (9, 12, 4.0), (10, 21, 4.5), (22, 21, 4.0)]), dust, STEEL[1])
    for sx_, sy_, c in ((3, 6, RED[1]), (27, 5, CYAN[1]), (4, 26, CYAN[1]), (28, 25, RED[1]), (16, 2, PAPER)):
        art.px(sx_, sy_, c)
    art.save("props/dust-1.png")
    art = Art(32, 32)
    ring = _blob(32, [(15.5, 15.5, 12.0), (8, 9, 4.0), (24, 22, 4.0)]) & ~disc(32, 32, 15.5, 15.5, 8.5)
    art.shape(ring, [PAPER, C("#C4C8CC"), STEEL[0]], STEEL[1])
    art.save("props/dust-2.png")


def main() -> None:
    hearts()
    pickups()
    objects()
    shots()
    bursts()


if __name__ == "__main__":
    main()
