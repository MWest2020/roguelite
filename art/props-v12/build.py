#!/usr/bin/env python3
"""v0.12 room kit and computers for Theme B: fewer, larger, cleaner furniture (code only).

Mark, 15 Dec 2026, on v0.11: "larger obstacles, fewer, more quality. A computer you can blow up
shouldn't be a small, almost indistinguishable thing. It should be outlines." Everything here is
drawn by code in our own palette (theme.json `palette`), chunky and flat: a solid 1-pixel ink
outline round every piece, two or three flat tones per material, no dithering or speckle. No other
game's furniture, sprites or palette were used or referenced.

Three groups:

* Room-template furniture (rooms.json props): big pieces that are cover, one sprite per piece:
  a double workstation (front and back view), a meeting table, a copier station and a planter.
  The footprint (the Core's obstacle) is noted next to each; the sprite's bottom centre stands on
  the footprint's bottom edge.
* The wall furniture (desks, copier, printer, cabinet, cooler) at their old footprints, redrawn
  in the same style; the cardboard boxes, loose papers and lone chairs are gone (clutter).
* The breakable computers (theme.json props screen/crt/tower/sus): large, on a squat cart with
  hazard stripes and a glowing screen, so a player sees at once "this one bursts". Each has two
  damaged stages (_hit1, _hit2: cracks, a flickering screen) that the game swaps in as its hit
  points drop, and a wreck (_broken) drawn flat on the floor.

Run: uv run --quiet --with numpy --with pillow python art/props-v12/build.py
Writes: themes/b_helpdesk/room/*.png (the kit), themes/b_helpdesk/props/{screen,crt,tower,
screen-sus,screen-hidden}{,-hit1,-hit2}.png and the wrecks, docs/images/v0.12/props-before-after.png
"""
from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
THEME = REPO / "themes" / "b_helpdesk"
ROOM = THEME / "room"
PROPS = THEME / "props"
DOCS = REPO / "docs" / "images" / "v0.12"
BASE_REV = "2d10cbc"

PAL = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in
       json.loads((THEME / "theme.json").read_text())["palette"].items()}
INK = PAL["ink"] + (255,)


def c(rgb, f=1.0):
    """A colour (palette key or rgb) scaled by f (<1 darker, >1 lighter), opaque."""
    if isinstance(rgb, str):
        rgb = PAL[rgb]
    if f >= 1.0:
        return tuple(int(v + (255 - v) * (f - 1.0)) for v in rgb) + (255,)
    return tuple(int(v * f) for v in rgb) + (255,)


WOOD = c((200, 180, 142))
WOOD_TOP = c((222, 204, 166))
WOOD_DARK = c((150, 128, 96))
METAL = c((150, 158, 176))
METAL_LIGHT = c((190, 198, 214))
METAL_DARK = c((98, 106, 126))
BEIGE = c((214, 206, 184))
BEIGE_DARK = c((166, 156, 132))
SCREEN_OFF = c((44, 52, 70))
SCREEN_OFF_HI = c((70, 82, 104))
HAZARD = c((242, 201, 76))
GLOW = c("possessed")
GLOW_HI = c((170, 255, 236))
GLOW_DIM = c((22, 120, 110))
LEAF = c((74, 140, 84))
LEAF_HI = c((120, 186, 108))
LEAF_DARK = c((44, 92, 60))
POT = c((168, 96, 64))
POT_DARK = c((120, 66, 44))
RED = c("alert")
DESKTOP = c((72, 120, 200))


class Sprite:
    def __init__(self, w: int, h: int):
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def box(self, x0, y0, x1, y1, fill, line=None):
        """Filled rectangle, inclusive corners; `line`: a 1-px border in that colour."""
        self.d.rectangle((x0, y0, x1, y1), fill=fill, outline=line)

    def hline(self, x0, x1, y, col):
        self.d.line((x0, y, x1, y), fill=col)

    def vline(self, x, y0, y1, col):
        self.d.line((x, y0, x, y1), fill=col)

    def px(self, x, y, col):
        self.d.point((x, y), fill=col)

    def done(self) -> Image.Image:
        """Adds the outer 1-px ink outline (8-neighbour) inside the canvas."""
        a = np.asarray(self.img).copy()
        solid = a[..., 3] > 0
        H, W = solid.shape
        grow = np.zeros_like(solid)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                sh = np.zeros_like(solid)
                sh[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = solid[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
                grow |= sh
        a[grow & ~solid] = INK
        return Image.fromarray(a, "RGBA")


def padded(w, h):
    """A sprite with a 1-px margin for the outline: draw in 1..w, 1..h."""
    return Sprite(w + 2, h + 2)


# --- pieces ---------------------------------------------------------------------------------------

def desk_body(s: Sprite, x0, x1, top_y, top_h, front_h, leg_h, drawers=True):
    """A desk seen from the front, a little from above: top surface, front edge, legs."""
    s.box(x0, top_y, x1, top_y + top_h - 1, WOOD_TOP)
    s.hline(x0, x1, top_y + top_h - 1, WOOD)
    fy = top_y + top_h
    s.box(x0, fy, x1, fy + front_h - 1, WOOD)
    s.hline(x0, x1, fy, INK)
    s.hline(x0, x1, fy + front_h - 1, WOOD_DARK)
    ly = fy + front_h
    for lx in (x0 + 1, x1 - 3):
        s.box(lx, ly, lx + 2, ly + leg_h - 1, WOOD_DARK)
    if drawers:
        dx = x1 - 14
        s.box(dx, fy + 1, x1 - 2, ly + leg_h - 2, WOOD, line=INK)
        s.hline(dx + 4, dx + 7, fy + 4, INK)
        s.hline(dx + 4, dx + 7, fy + 10, INK) if front_h + leg_h > 12 else None


def monitor_front(s: Sprite, cx, base_y, w=16, h=11, on=False):
    """A desk monitor (off: the colleague is away) on a stand, bottom of the stand at base_y."""
    x0 = cx - w // 2
    y0 = base_y - 3 - h
    s.box(cx - 1, base_y - 3, cx + 1, base_y - 1, METAL_DARK)
    s.box(cx - 4, base_y - 1, cx + 4, base_y, METAL_DARK)
    s.box(x0, y0, x0 + w - 1, y0 + h - 1, METAL_DARK, line=INK)
    s.box(x0 + 2, y0 + 2, x0 + w - 3, y0 + h - 3, SCREEN_OFF)
    s.hline(x0 + 3, x0 + 5, y0 + 3, SCREEN_OFF_HI)
    s.px(x0 + 3, y0 + 4, SCREEN_OFF_HI)


def monitor_back(s: Sprite, cx, base_y, w=16, h=11):
    x0 = cx - w // 2
    y0 = base_y - 3 - h
    s.box(cx - 1, base_y - 3, cx + 1, base_y - 1, METAL_DARK)
    s.box(x0, y0, x0 + w - 1, y0 + h - 1, BEIGE, line=INK)
    s.box(x0 + 3, y0 + 3, x0 + w - 4, y0 + h - 4, BEIGE_DARK)
    s.hline(x0 + 1, x0 + w - 2, y0 + 1, c((236, 230, 212)))


def keyboard(s: Sprite, cx, y, w=12):
    s.box(cx - w // 2, y, cx + w // 2 - 1, y + 1, METAL_LIGHT)
    s.hline(cx - w // 2, cx + w // 2 - 1, y + 2, METAL_DARK)


def mug(s: Sprite, x, y):
    s.box(x, y, x + 2, y + 3, c("paper"))
    s.px(x + 3, y + 1, c("paper"))
    s.hline(x, x + 2, y, c("coffee"))


def papers(s: Sprite, x, y):
    s.box(x, y, x + 6, y + 2, c("paper"))
    s.hline(x + 1, x + 5, y + 1, c((200, 200, 196)))


# --- room-template furniture ----------------------------------------------------------------------

def workstation_front() -> Image.Image:
    """Two desks side by side with their monitors, seen from the front. Footprint 168x28 units."""
    W, H = 86, 40
    s = padded(W, H)
    desk_body(s, 1, W, 20, 10, 6, 6)
    s.vline(W // 2 + 1, 30, 35, INK)
    for cx in (W // 4 + 1, 3 * W // 4 + 1):
        monitor_front(s, cx, 24, w=20, h=13)
        keyboard(s, cx, 25, w=14)
    mug(s, 6, 22)
    papers(s, W - 12, 24)
    return s.done()


def workstation_back() -> Image.Image:
    """The same double desk seen from behind: monitor backs, a cable bundle. 168x28 units."""
    W, H = 86, 40
    s = padded(W, H)
    desk_body(s, 1, W, 20, 10, 6, 6, drawers=False)
    s.vline(W // 2 + 1, 30, 35, INK)
    for cx in (W // 4 + 1, 3 * W // 4 + 1):
        monitor_back(s, cx, 26, w=20, h=13)
    # the modesty panel with a cable tray
    s.box(4, 30, W - 3, 34, WOOD_DARK)
    s.hline(6, W - 5, 32, c((60, 58, 70)))
    return s.done()


def meeting_table() -> Image.Image:
    """A long meeting table with chairs along the back and a laptop and papers on it. 180x40 units."""
    W, H = 92, 38
    s = padded(W, H)
    # chair backs behind the table
    for cx in (16, 38, 60, 82):
        s.d.rounded_rectangle((cx - 6, 3, cx + 6, 17), radius=3, fill=c((70, 78, 104)), outline=INK)
        s.hline(cx - 4, cx + 4, 5, c((100, 110, 140)))
        s.vline(cx, 7, 14, c((56, 62, 84)))
    s.d.rounded_rectangle((1, 14, W, 28), radius=4, fill=WOOD_TOP)
    s.d.rounded_rectangle((1, 14, W, 28), radius=4, outline=INK)
    s.box(3, 29, W - 2, 32, WOOD)
    s.hline(3, W - 2, 32, WOOD_DARK)
    for lx in (8, W - 10):
        s.box(lx, 33, lx + 3, 38, WOOD_DARK)
    # laptop, papers, mugs
    s.box(40, 16, 52, 22, METAL_DARK, line=INK)
    s.box(41, 23, 53, 24, METAL_LIGHT)
    papers(s, 14, 19)
    papers(s, 66, 21)
    mug(s, 28, 18)
    mug(s, 78, 17)
    return s.done()


def copier_station() -> Image.Image:
    """A big copier between a filing cabinet and a desk printer on a low unit. 150x26 units."""
    W, H = 78, 42
    s = padded(W, H)
    # filing cabinet (left)
    s.box(1, 12, 20, 42, METAL, line=INK)
    for y in (14, 24, 34):
        s.box(3, y, 18, y + 7, METAL_LIGHT, line=INK)
        s.hline(8, 13, y + 3, INK)
    # copier (middle, the big one)
    s.box(22, 8, 55, 42, BEIGE, line=INK)
    s.box(22, 4, 55, 9, c((190, 196, 206)), line=INK)  # the lid
    s.box(25, 12, 52, 16, BEIGE_DARK)
    s.box(42, 11, 50, 14, c((80, 150, 120)))  # its little panel
    s.px(44, 12, GLOW_HI)
    s.box(25, 19, 52, 23, c("paper"), line=INK)  # paper tray
    s.box(25, 27, 52, 39, BEIGE_DARK, line=INK)
    s.hline(33, 44, 31, INK)
    # low unit with a printer (right)
    s.box(57, 24, 77, 42, WOOD, line=INK)
    s.hline(62, 72, 32, INK)
    s.box(59, 14, 75, 24, c((70, 76, 92)), line=INK)
    s.box(62, 11, 72, 14, c("paper"), line=INK)
    s.hline(61, 73, 19, c((40, 44, 56)))
    return s.done()


def planter() -> Image.Image:
    """A long planter box with leafy plants: blocks walking, shots pass. 64x24 units."""
    W, H = 36, 40
    s = padded(W, H)
    leaves = [(6, 6, 14, 26), (14, 1, 22, 24), (22, 5, 31, 26), (2, 14, 12, 28), (25, 13, 35, 28), (10, 10, 26, 30)]
    for x0, y0, x1, y1 in leaves:
        s.d.ellipse((x0, y0, x1, y1), fill=LEAF, outline=INK)
    for x0, y0, x1, y1 in leaves:
        s.d.line((x0 + 2, y0 + 3, (x0 + x1) // 2, y1 - 3), fill=LEAF_HI)
    s.box(2, 27, W - 1, 40, POT, line=INK)
    s.hline(3, W - 2, 28, c((196, 124, 86)))
    s.hline(3, W - 2, 33, POT_DARK)
    return s.done()


# --- the wall furniture (old footprints) ----------------------------------------------------------

def wall_desk(variant: int) -> Image.Image:
    W, H = 38, 36
    s = padded(W, H)
    desk_body(s, 1, W, 18, 7, 7, 6)
    monitor_front(s, 14 if variant == 0 else 22, 21, w=16, h=11)
    keyboard(s, 14 if variant == 0 else 22, 22, w=10)
    if variant == 0:
        mug(s, 28, 19)
    else:
        papers(s, 4, 20)
    return s.done()


def wall_desk_back() -> Image.Image:
    W, H = 38, 36
    s = padded(W, H)
    desk_body(s, 1, W, 18, 7, 7, 6, drawers=False)
    monitor_back(s, 19, 21, w=16, h=11)
    s.box(4, 26, W - 3, 30, WOOD_DARK)
    return s.done()


def wall_copier() -> Image.Image:
    W, H = 26, 32
    s = padded(W, H)
    s.box(1, 6, W, H, BEIGE, line=INK)
    s.box(1, 2, W, 7, c((190, 196, 206)), line=INK)
    s.box(4, 10, W - 3, 13, BEIGE_DARK)
    s.box(4, 16, W - 3, 19, c("paper"), line=INK)
    s.box(4, 22, W - 3, H - 2, BEIGE_DARK, line=INK)
    s.hline(9, W - 8, 25, INK)
    return s.done()


def wall_printer() -> Image.Image:
    W, H = 24, 26
    s = padded(W, H)
    s.box(1, 12, W, H, WOOD, line=INK)
    s.hline(7, W - 6, 19, INK)
    s.box(3, 3, W - 2, 12, c((70, 76, 92)), line=INK)
    s.box(6, 1, W - 5, 3, c("paper"), line=INK)
    s.hline(5, W - 4, 8, c((40, 44, 56)))
    return s.done()


def wall_cabinet() -> Image.Image:
    W, H = 22, 28
    s = padded(W, H)
    s.box(1, 1, W, H, METAL, line=INK)
    for y in (3, 12, 21):
        s.box(3, y, W - 2, y + 6, METAL_LIGHT, line=INK)
        s.hline(9, W - 8, y + 3, INK)
    return s.done()


def wall_cooler() -> Image.Image:
    W, H = 20, 32
    s = padded(W, H)
    s.d.rounded_rectangle((4, 1, W - 3, 11), radius=3, fill=c((140, 196, 236)), outline=INK)
    s.hline(6, 8, 3, c((210, 236, 252)))
    s.box(2, 11, W - 1, H, c("paper"), line=INK)
    s.box(6, 15, 9, 17, c((60, 120, 220)))
    s.box(11, 15, 14, 17, RED)
    s.box(5, 21, W - 4, H - 2, c((214, 214, 206)), line=INK)
    return s.done()


def big_plant() -> Image.Image:
    W, H = 20, 32
    s = padded(W, H)
    for x0, y0, x1, y1 in [(2, 6, 10, 20), (8, 1, 15, 18), (12, 6, 20, 20), (5, 10, 16, 22)]:
        s.d.ellipse((x0, y0, x1, y1), fill=LEAF, outline=INK)
    s.d.line((6, 9, 9, 18), fill=LEAF_HI)
    s.d.line((15, 9, 13, 18), fill=LEAF_HI)
    s.box(4, 21, W - 3, H, POT, line=INK)
    s.hline(5, W - 4, 22, c((196, 124, 86)))
    return s.done()


def small_plant() -> Image.Image:
    W, H = 12, 18
    s = padded(W, H)
    for x0, y0, x1, y1 in [(1, 2, 7, 11), (5, 1, 11, 10), (3, 5, 9, 12)]:
        s.d.ellipse((x0, y0, x1, y1), fill=LEAF, outline=INK)
    s.box(2, 11, W - 1, H, POT, line=INK)
    return s.done()


# --- the breakable computers ----------------------------------------------------------------------

CW, CH = 40, 46  # the computer sprites (a 72x28-unit footprint: 36 px wide)


def stripes(s: Sprite, x0, y0, x1, y1):
    """Diagonal hazard stripes, 3 px ink, 3 px yellow, inside the rect."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            s.px(x, y, INK if ((x + y) // 3) % 2 == 0 else HAZARD)


def cart(s: Sprite, top: int):
    """The squat cart every breakable computer stands on: a hazard-striped front and wheels."""
    x0, x1 = 3, CW - 2
    s.box(x0, top, x1, top + 2, METAL_LIGHT, line=INK)
    s.box(x0 + 1, top + 3, x1 - 1, CH - 4, HAZARD, line=INK)
    stripes(s, x0 + 2, top + 4, x1 - 2, CH - 5)
    # wheels
    for wx in (x0 + 3, x1 - 6):
        s.box(wx, CH - 3, wx + 3, CH, c((40, 42, 52)), line=INK)


def glow_screen(s: Sprite, x0, y0, x1, y1, kind="screen"):
    """The screen face of a possessed computer: glowing, with the AI's grin; `sus` shows a
    browser in alert red, `hidden` a minimised desktop."""
    if kind == "sus":
        s.box(x0, y0, x1, y1, c("paper"))
        s.box(x0, y0, x1, y0 + 2, RED)
        for y in range(y0 + 5, y1 - 1, 3):
            s.hline(x0 + 2, x1 - 4 - (y % 7), y, c((150, 150, 160)))
        s.box(x1 - 8, y0 + 5, x1 - 2, y0 + 9, RED)
        return
    if kind == "hidden":
        s.box(x0, y0, x1, y1, DESKTOP)
        s.box(x0, y1 - 2, x1, y1, c((40, 60, 120)))
        s.box(x0 + 2, y0 + 2, x0 + 4, y0 + 4, c("paper"))
        s.box(x0 + 2, y0 + 6, x0 + 4, y0 + 8, c("paper"))
        return
    s.box(x0, y0, x1, y1, GLOW_DIM)
    s.box(x0 + 1, y0 + 1, x1 - 1, y1 - 1, GLOW)
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    # two eyes and a grin, in ink, on the glow
    s.box(cx - 6, cy - 3, cx - 4, cy - 1, INK)
    s.box(cx + 4, cy - 3, cx + 6, cy - 1, INK)
    s.hline(cx - 6, cx + 6, cy + 3, INK)
    s.px(cx - 7, cy + 2, INK)
    s.px(cx + 7, cy + 2, INK)
    s.hline(x0 + 2, x0 + 4, y0 + 2, GLOW_HI)
    s.px(x0 + 2, y0 + 3, GLOW_HI)


def computer(kind: str) -> tuple[Image.Image, tuple]:
    """A breakable computer; returns the sprite and its screen rect (for the damage stages)."""
    s = Sprite(CW + 2, CH + 2)
    if kind == "crt":
        cart(s, 28)
        s.box(4, 3, CW - 3, 28, BEIGE, line=INK)  # the big tube's casing
        s.box(8, 0, CW - 7, 4, BEIGE_DARK, line=INK)
        rect = (8, 7, CW - 8, 22)
        s.box(rect[0] - 1, rect[1] - 1, rect[2] + 1, rect[3] + 1, INK)
        glow_screen(s, *rect)
        s.box(CW - 11, 24, CW - 7, 25, c((90, 200, 120)))
    elif kind == "tower":
        cart(s, 28)
        s.box(3, 6, 13, 28, BEIGE, line=INK)  # the tower
        s.hline(5, 11, 10, INK)
        s.hline(5, 11, 13, INK)
        s.box(6, 22, 8, 23, c((90, 200, 120)))
        s.box(14, 4, CW - 2, 25, METAL_DARK, line=INK)  # its monitor
        rect = (17, 7, CW - 5, 21)
        glow_screen(s, *rect)
        s.box(22, 25, CW - 9, 28, METAL_DARK, line=INK)
    else:
        cart(s, 28)
        sk = {"sus": "sus", "hidden": "hidden"}.get(kind, "screen")
        s.box(2, 2, CW - 1, 25, c((52, 58, 74)), line=INK)  # a wide flat monitor
        s.hline(3, CW - 2, 3, c((90, 98, 120)))
        rect = (5, 5, CW - 4, 22)
        glow_screen(s, *rect, kind=sk)
        s.box(CW // 2 - 3, 25, CW // 2 + 3, 28, c((52, 58, 74)), line=INK)
    return s.done(), rect


def damaged(img: Image.Image, rect, stage: int) -> Image.Image:
    """Cracks over the screen (stage 1: one, stage 2: three and a dark flicker band)."""
    s = Sprite(img.width, img.height)
    s.img = img.copy()
    s.d = ImageDraw.Draw(s.img)
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    crack = c((250, 252, 255))
    s.d.line((x0 + w * 0.62, y0, x0 + w * 0.5, y0 + h * 0.45, x0 + w * 0.68, y0 + h * 0.7, x0 + w * 0.6, y1), fill=crack)
    if stage >= 2:
        s.d.line((x0, y0 + h * 0.3, x0 + w * 0.3, y0 + h * 0.4, x0 + w * 0.5, y0 + h * 0.45), fill=crack)
        s.d.line((x0 + w * 0.5, y0 + h * 0.45, x1, y0 + h * 0.2), fill=crack)
        s.box(x0, int(y0 + h * 0.62), x1, int(y0 + h * 0.62) + 1, c((20, 60, 60)))
        # a spark on the casing
        s.px(x1 + 1, y0 - 1, HAZARD)
        s.px(x1 + 2, y0 - 2, c("paper"))
    return s.img


def wreck(kind: str) -> Image.Image:
    """What a burst computer leaves on the floor: the cart, a smashed casing, smoke-dark glass."""
    W, H = CW, 20
    s = padded(W, H)
    s.box(3, 9, W - 2, 18, HAZARD, line=INK)
    stripes(s, 4, 10, W - 3, 17)
    body = BEIGE_DARK if kind in ("crt", "tower") else c((52, 58, 74))
    s.d.polygon([(6, 10), (12, 2), (22, 5), (30, 1), (W - 4, 9)], fill=body, outline=INK)
    s.d.line((12, 6, 18, 9), fill=INK)
    s.d.line((22, 5, 26, 9), fill=INK)
    s.box(14, 6, 20, 8, c((30, 40, 44)))
    s.px(10, 1, HAZARD)
    s.px(31, 0, c("paper"))
    s.box(5, 19, 8, 20, c((40, 42, 52)), line=INK)
    s.box(W - 7, 19, W - 4, 20, c((40, 42, 52)), line=INK)
    return s.done()


# --- output --------------------------------------------------------------------------------------

def old(rel: str) -> Image.Image | None:
    try:
        data = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE_REV}:themes/b_helpdesk/{rel}"],
                              check=True, capture_output=True).stdout
    except subprocess.CalledProcessError:
        return None
    return Image.open(io.BytesIO(data)).convert("RGBA")


def main() -> None:
    kit = {
        "workstation.png": workstation_front(),
        "workstation-back.png": workstation_back(),
        "meeting-table.png": meeting_table(),
        "copier-station.png": copier_station(),
        "planter.png": planter(),
        "desk.png": wall_desk(0),
        "desk-b.png": wall_desk(1),
        "desk-back.png": wall_desk_back(),
        "copier.png": wall_copier(),
        "printer.png": wall_printer(),
        "cabinet.png": wall_cabinet(),
        "cooler.png": wall_cooler(),
        "plant.png": big_plant(),
        "plant-small.png": small_plant(),
    }
    for name, img in kit.items():
        img.save(ROOM / name)
    comps = {}
    for kind, base in (("screen", "screen"), ("crt", "crt"), ("tower", "tower"), ("sus", "screen-sus"), ("hidden", "screen-hidden")):
        img, rect = computer(kind)
        img.save(PROPS / f"{base}.png")
        damaged(img, rect, 1).save(PROPS / f"{base}-hit1.png")
        damaged(img, rect, 2).save(PROPS / f"{base}-hit2.png")
        comps[base] = img
    for kind, base in (("screen", "screen"), ("crt", "crt"), ("tower", "tower")):
        wreck(kind).save(PROPS / f"{base}-broken.png")
    # the sheet: old kit and computers, then the new ones
    DOCS.mkdir(parents=True, exist_ok=True)
    before = [old(f"room/{n}.png") for n in ("desk", "desk-back", "copier", "printer", "cabinet", "cooler", "boxes", "plant", "chair")]
    before += [old(f"props/{n}.png") for n in ("screen", "crt", "tower", "screen-sus", "screen-broken")]
    after = [kit[n] for n in ("workstation.png", "workstation-back.png", "meeting-table.png", "copier-station.png", "planter.png",
                              "desk.png", "desk-back.png", "copier.png", "cabinet.png", "cooler.png", "plant.png")]
    after += [comps["screen"], Image.open(PROPS / "screen-hit1.png"), Image.open(PROPS / "screen-hit2.png"),
              comps["crt"], comps["tower"], comps["screen-sus"], Image.open(PROPS / "screen-broken.png")]
    z = 4
    rows = [[b for b in before if b is not None], after]
    W = max(sum(i.width + 6 for i in r) for r in rows) + 6
    H = sum(max(i.height for i in r) + 12 for r in rows) + 6
    sheet = Image.new("RGBA", (W, H), c("carpet"))
    y = 6
    for r in rows:
        rh = max(i.height for i in r)
        x = 6
        for i in r:
            sheet.alpha_composite(i, (x, y + rh - i.height))
            x += i.width + 6
        y += rh + 12
    sheet.resize((W * z, H * z), Image.NEAREST).save(DOCS / "props-before-after.png")
    print("props written")


if __name__ == "__main__":
    main()
