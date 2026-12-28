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


def _tail(art: Art, x: int, cy: int, ramp: list) -> None:
    """A short streak behind a shot that flies to the right: three stepped runs ending at `x`
    (the first column of the shot's rim), brightest next to the shot. No rim: it is light, not a thing."""
    for dy, n, col in ((0, 4, ramp[1]), (-1, 2, ramp[0]), (1, 3, ramp[2]), (2, 1, ramp[2]), (-2, 1, ramp[1])):
        for k in range(n):
            art.px(x - 1 - k, cy + dy, col if k < n - 1 or n == 1 else ramp[2])


def _card_body(w: int, h: int, bw: int, bh: int, notch: bool = False) -> tuple:
    """A card of bw x bh (without its rim) in the middle of a w x h picture: the mask, its left, top."""
    x0, y0 = (w - bw) // 2, (h - bh) // 2
    m = np.zeros((h, w), bool)
    m[y0:y0 + bh, x0:x0 + bw] = True
    if notch:
        m[y0 + bh // 2 - 1:y0 + bh // 2 + 1, x0] = False
        m[y0 + bh // 2 - 1:y0 + bh // 2 + 1, x0 + bw - 1] = False
    return m, x0, y0


def shots() -> None:
    """Every shot: a bright core, a face of its hue, a darker rim of that hue. A shot that turns
    with its flight (the card family, the dart, the player's page) has a short stepped streak
    baked in behind it; the picture points right and the game turns it. A shot the game never
    turns (circle and diamond families) has none: a streak would point the wrong way."""
    pink_tail = [PINK[1], PINK[2], PINK[3]]
    # The player's page: paper with a cyan edge and a cyan streak.
    m, x0, y0 = _card_body(24, 16, 12, 8)
    art = Art(24, 16)
    art.shape(m, [WHITE, PAPER, C("#DCE6EC")], CYAN[2])
    art.rect(x0, y0, 12, 1, CYAN[0])
    art.rect(x0, y0, 1, 8, CYAN[0])
    art.rect(x0 + 2, y0 + 2, 5, 1, STEEL[1])
    art.rect(x0 + 2, y0 + 4, 4, 1, STEEL[1])
    art.rect(x0 + 9, y0 + 1, 2, 6, STEEL[3])
    art.rect(x0 + 4, y0 + 6, 3, 1, WHITE)
    _tail(art, x0 - 1, 8, [CYAN[0], CYAN[1], CYAN[2]])
    art.save("projectiles/default.png")
    # Its trail: a short curl of cable.
    art = Art(24, 12)
    for x in range(2, 22):
        y = 6 + int(round(2.0 * np.sin((x - 2) / 19.0 * 2 * np.pi)))
        art.px(x, y, CYAN[0])
        art.px(x, y + 1, CYAN[1])
    art.rim(CYAN[3])
    art.save("projectiles/trail-cable.png")

    # The card family (frame A's pink tickets with their streaks): 10 x 6 inside a 20 x 12 picture.
    def card(notch: bool = False) -> tuple:
        m, x0, y0 = _card_body(20, 12, 10, 6, notch)
        art = _shot(20, 12, m)
        _tail(art, x0 - 1, 6, pink_tail)
        return art, x0, y0
    art, x0, y0 = card(True)                          # the plain ticket: a stub line, a bright strip
    art.rect(x0 + 2, y0 + 1, 1, 4, PINK[0])
    art.rect(x0 + 4, y0 + 2, 4, 2, WHITE)
    art.save("projectiles/e-ticket.png")
    art, x0, y0 = card()                              # the Customer's complaint: a scowl
    for x, y in ((2, 1), (3, 2), (7, 1), (6, 2)):
        art.px(x0 + x, y0 + y, PINK[4])
    art.px(x0 + 3, y0 + 3, WHITE)
    art.px(x0 + 6, y0 + 3, WHITE)
    art.rect(x0 + 3, y0 + 4, 4, 1, PINK[4])
    art.save("projectiles/e-complaint.png")
    art, x0, y0 = card()                              # the Postman's parcel: tape across
    art.rect(x0 + 4, y0, 2, 6, PINK[0])
    art.rect(x0, y0 + 2, 10, 2, PINK[0])
    art.rect(x0 + 4, y0 + 2, 2, 2, WHITE)
    art.save("projectiles/e-parcel.png")
    art, x0, y0 = card()                              # a keycap: a raised top with a legend
    art.rect(x0 + 2, y0 + 1, 6, 3, PINK[1])
    art.rect(x0 + 2, y0 + 1, 6, 1, PINK[0])
    art.rect(x0 + 4, y0 + 2, 2, 1, WHITE)
    art.save("projectiles/e-keycap.png")
    # The circle family: never turned, so no streak; a white core in a pale ring.
    art = _shot(16, 16, disc(16, 16, 7.5, 7.5, 6.2))
    art.put(disc(16, 16, 7.5, 7.5, 3.6), PINK[0])
    art.put(disc(16, 16, 7.5, 7.5, 2.0), WHITE)
    art.save("projectiles/e-circle.png")
    m = disc(16, 16, 7.5, 6.5, 6.2, 5.0)             # the Manager's chat bubble: a tail, three dots
    m[11:13, 3:6] = True
    m[13, 3:5] = True
    art = _shot(16, 16, m)
    art.put(disc(16, 16, 7.5, 6.5, 4.4, 2.6), PINK[1])
    for x in (5, 8, 11):
        art.px(x, 6, WHITE)
        art.px(x, 7, WHITE)
    art.save("projectiles/e-chat.png")
    art = _shot(16, 16, disc(16, 16, 7.0, 7.5, 5.6) | (np.abs(grid(16, 16)[0] - 13) <= 1) & (np.abs(grid(16, 16)[1] - 7.5) <= 2.5))
    art.put(disc(16, 16, 7.0, 7.5, 3.6), WHITE)       # a cup seen from above: a white rim, the coffee
    art.put(disc(16, 16, 7.0, 7.5, 2.4), PINK[4])
    art.px(6, 6, PINK[1])
    art.save("projectiles/e-coffee.png")
    # The diamond family: never turned either.
    x, y = grid(20, 20)
    dia = np.abs(x - 9.5) + np.abs(y - 9.5) <= 8.0
    art = _shot(20, 20, dia)
    art.put(np.abs(x - 9.5) + np.abs(y - 9.5) <= 4.5, PINK[0])
    art.put(np.abs(x - 9.5) + np.abs(y - 9.5) <= 2.5, WHITE)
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
    # The arrow family: a dart that points where it flies, a white core, a streak.
    m = poly(20, 12, [(18, 5.5), (11, 1.5), (12, 4), (6, 4), (8, 5.5), (6, 7), (12, 7), (11, 9.5)])
    art = _shot(20, 12, m)
    art.rect(12, 5, 4, 2, WHITE)
    _tail(art, 5, 6, pink_tail)
    art.save("projectiles/e-fish.png")
    # The star family: a crescent, its back leading, a pale inner edge.
    m = disc(20, 20, 9.5, 9.5, 8.0) & ~disc(20, 20, 14.0, 9.5, 6.6)
    art = _shot(20, 20, m)
    art.put(m & disc(20, 20, 13.2, 9.5, 8.0) & ~disc(20, 20, 13.4, 9.5, 7.0), PINK[0])
    art.save("projectiles/e-crescent.png")


# ------------------------------------------------------------------ bursts and dust

def _jag(n: int, cx: float, cy: float, radii: list, k: float = 1.0, turn: float = 0.0) -> np.ndarray:
    """A hard-cornered star: one corner per radius, the radii times `k`."""
    pts = []
    for i, r in enumerate(radii):
        a = turn + i * 2 * np.pi / len(radii)
        pts.append((cx + np.cos(a) * r * k, cy + np.sin(a) * r * k))
    return poly(n, n, pts)


def _shard(n: int, cx: float, cy: float, ang: float, dist: float, length: float, width: float) -> np.ndarray:
    """A splinter flying out from the middle: a thin triangle, its point away."""
    ca, sa = np.cos(ang), np.sin(ang)
    bx, by = cx + ca * dist, cy + sa * dist
    return poly(n, n, [(bx - sa * width, by + ca * width), (bx + sa * width, by - ca * width), (bx + ca * length, by + sa * length)])


def _chips(art: Art, cx: float, cy: float, spots: list) -> None:
    """Square chips: (angle in sixteenths of a turn, distance, size, colour)."""
    for a16, d, size, col in spots:
        a = a16 * np.pi / 8
        x, y = int(round(cx + np.cos(a) * d)), int(round(cy + np.sin(a) * d))
        art.rect(x, y, size, size, col)


STAR = [14, 7, 12, 6, 15, 8, 11, 6, 14, 7, 13, 6]
BURST = [22, 12, 19, 10, 24, 13, 18, 11, 23, 12, 20, 10, 25, 13, 19, 11]


def bursts() -> None:
    """A computer bursts: a hard flash, a splintering star, chunks of smoke and chips thrown out.
    Hard corners and flat steps only; nothing round, nothing soft."""
    n = 64
    c = 31.5
    glitch = C("#00E5FF")
    # 0: the flash: a white square on its point, four splinters.
    art = Art(n, n)
    art.put(_jag(n, c, c, [9, 4, 9, 4, 9, 4, 9, 4], 1.0, np.pi / 4), glitch)
    art.put(_jag(n, c, c, [9, 4, 9, 4, 9, 4, 9, 4], 0.7, np.pi / 4), CREAM)
    art.put(_jag(n, c, c, [5, 5, 5, 5], 1.0), WHITE)
    for k in range(4):
        art.put(_shard(n, c, c, k * np.pi / 2, 9, 9, 1.2), CYAN[0])
    art.save("fx/boom-0.png")
    # 1: a splintered star, shards leaving it.
    art = Art(n, n)
    for k_, col in ((1.25, glitch), (1.0, CYAN[0]), (0.72, CREAM), (0.42, WHITE)):
        art.put(_jag(n, c, c, STAR, k_, 0.3), col)
    for i in range(6):
        art.put(_shard(n, c, c, 0.3 + i * np.pi / 3 + 0.5, 17, 8, 1.6), glitch)
    _chips(art, c, c, [(1, 24, 2, CYAN[0]), (5, 23, 2, CREAM), (9, 25, 2, CYAN[0]), (13, 24, 2, CREAM)])
    art.save("fx/boom-1.png")
    # 2: at its largest: a violet edge, cyan, pale, cream, a white heart; splinters and chips.
    art = Art(n, n)
    for k_, col in ((1.12, VIOLET[2]), (1.0, glitch), (0.8, CYAN[0]), (0.6, CREAM), (0.36, WHITE)):
        art.put(_jag(n, c, c, BURST, k_, 0.2), col)
    for i in range(8):
        art.put(_shard(n, c, c, 0.2 + i * np.pi / 4 + 0.39, 23, 7, 1.8), VIOLET[1] if i % 2 else glitch)
    _chips(art, c, c, [(0.5, 29, 3, BOX[1]), (3.5, 28, 2, STEEL[0]), (6.5, 29, 3, BOX[1]), (9.5, 28, 2, STEEL[0]), (12.5, 29, 3, BOX[1]), (14.5, 27, 2, CREAM)])
    art.save("fx/boom-2.png")
    # 3: it breaks up: six chunks of smoke with the last light in them, splinters further out.
    art = Art(n, n)
    for i in range(6):
        a = 0.4 + i * np.pi / 3
        cx, cy = c + np.cos(a) * 15, c + np.sin(a) * 15
        chunk = _jag(n, cx, cy, [9, 6, 8, 5, 9, 6], 1.0, a)
        art.shape(chunk, [SMOKE[0], SMOKE[1], SMOKE[2]], VIOLET[2])
        art.put(_jag(n, cx, cy, [4, 3, 4, 3], 1.0, a) , CYAN[0] if i % 2 else CREAM)
    for i in range(6):
        art.put(_shard(n, c, c, 0.4 + i * np.pi / 3 + 0.52, 25, 6, 1.4), glitch)
    _chips(art, c, c, [(2, 30, 2, BOX[1]), (7, 29, 2, STEEL[0]), (11, 30, 2, BOX[1]), (15, 29, 2, STEEL[0])])
    art.save("fx/boom-3.png")
    # 4, 5: the chunks drift apart and shrink; chips keep flying.
    for k, (d, size) in enumerate(((21, 1.0), (25, 0.6))):
        art = Art(n, n)
        for i in range(5 if k == 0 else 4):
            a = 0.9 + i * 2 * np.pi / (5 if k == 0 else 4)
            cx, cy = c + np.cos(a) * d, c + np.sin(a) * d
            art.shape(_jag(n, cx, cy, [8, 5, 7, 5, 8, 4], size, a + 0.5), [SMOKE[0], SMOKE[1], SMOKE[2]], GLOOM[2])
        _chips(art, c, c, [(1, 12 + 6 * k, 2, SMOKE[0]), (6, 14 + 6 * k, 2, STEEL[0]), (10, 11 + 6 * k, 2, SMOKE[0]), (14, 13 + 6 * k, 2, CYAN[0])])
        art.save(f"fx/boom-{4 + k}.png")
    # A spark: a small plus.
    art = Art(4, 4)
    art.rect(1, 0, 2, 4, CYAN[0])
    art.rect(0, 1, 4, 2, CYAN[0])
    art.rect(1, 1, 2, 2, WHITE)
    art.save("fx/spark.png")
    # Dust of a computer that bursts: plaster in chunks. A clod, a larger broken one with chips, chips only.
    dust = [WHITE, PAPER, C("#C4C8CC")]
    art = Art(32, 32)
    art.shape(_jag(32, 15.5, 16, [6, 4, 6, 3, 5, 4], 1.0, 0.4), dust, STEEL[1])
    _chips(art, 15.5, 16, [(3, 9, 2, PAPER), (11, 9, 2, dust[2])])
    art.save("props/dust-0.png")
    art = Art(32, 32)
    art.shape(_jag(32, 15.5, 15.5, [10, 6, 9, 5, 10, 6, 8, 5], 1.0, 0.2), dust, STEEL[1])
    for i in range(4):
        art.put(_shard(32, 15.5, 15.5, 0.6 + i * np.pi / 2, 10, 4, 1.2), PAPER)
    _chips(art, 15.5, 15.5, [(1, 14, 2, dust[2]), (5, 13, 2, RED[1]), (9, 14, 2, dust[2]), (13, 13, 2, CYAN[1])])
    art.save("props/dust-1.png")
    art = Art(32, 32)
    for i in range(6):
        a = 0.3 + i * np.pi / 3
        art.shape(_jag(32, 15.5 + np.cos(a) * 10.5, 15.5 + np.sin(a) * 10.5, [3, 2, 3, 2], 1.0, a), [PAPER, dust[2], STEEL[0]], STEEL[1])
    _chips(art, 15.5, 15.5, [(2, 14, 1, PAPER), (8, 14, 1, PAPER), (12, 5, 2, dust[2])])
    art.save("props/dust-2.png")


def main() -> None:
    hearts()
    pickups()
    objects()
    shots()
    bursts()


if __name__ == "__main__":
    main()
