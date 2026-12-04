#!/usr/bin/env python3
"""Pixel-by-pixel sprite builder for Theme B office props, pickups, projectile & VFX."""

import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# v0.2: drawn by agy (Antigravity CLI, Gemini, Mark's Ultra sign-in) on 2026-12-04 as code, from
# the brief in art/props/README.md; integrated by the coding session. Run with Pillow + numpy.
OUT_DIR = HERE.parent.parent / "themes" / "b_helpdesk" / "props"
PROJ_DIR = HERE.parent.parent / "themes" / "b_helpdesk" / "projectiles"
PALETTE_PATH = HERE.parent.parent / "themes" / "b_helpdesk" / "theme.json"

with open(PALETTE_PATH, "r", encoding="utf-8") as f:
    PAL_HEX = json.load(f)["palette"]


def hex_rgba(h: str, a: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# Forbidden colors (must never appear in any output pixel)
FORBIDDEN_RGB = {
    (0xFF, 0x2E, 0x88),  # enemy-shot magenta
    (0xFF, 0x9F, 0x1C),  # player orange
}

# Core palette tokens
INK = hex_rgba(PAL_HEX["ink"])                  # #14121C
NIGHT = hex_rgba(PAL_HEX["night"])              # #1E2230
SLATE = hex_rgba(PAL_HEX["slate"])              # #3B4558
CARPET = hex_rgba(PAL_HEX["carpet"])            # #56607A
WALL = hex_rgba(PAL_HEX["wall"])                # #8C93A3
DESK = hex_rgba(PAL_HEX["desk"])                # #C8B48E
PAPER = hex_rgba(PAL_HEX["paper"])              # #F4F1E8
FLUOR = hex_rgba(PAL_HEX["fluorescent"])        # #E8F5C8
PLAYER_SHOT = hex_rgba(PAL_HEX["player-shot"])  # #A8F0FF
UPTIME_ON = hex_rgba(PAL_HEX["uptime-on"])      # #9BE564
UPTIME_OFF = hex_rgba(PAL_HEX["uptime-off"])    # #3A3F4E
FIREWALL = hex_rgba(PAL_HEX["firewall"])        # #4DA3FF
ALERT = hex_rgba(PAL_HEX["alert"])              # #E5484D
POSSESSED = hex_rgba(PAL_HEX["possessed"])      # #2DE2C4
GLITCH_CYAN = hex_rgba(PAL_HEX["glitch-cyan"])  # #00E5FF
COFFEE = hex_rgba(PAL_HEX["coffee"])            # #7A4E2D

SHADOW = (0x14, 0x12, 0x1C, 165)
TRANSPARENT = (0, 0, 0, 0)


class Canvas:
    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h
        self.buf = np.zeros((h, w, 4), dtype=np.uint8)

    def px(self, x: int, y: int, col: tuple[int, int, int, int]):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.buf[y, x] = col

    def get(self, x: int, y: int) -> tuple[int, int, int, int]:
        if 0 <= x < self.w and 0 <= y < self.h:
            return tuple(int(v) for v in self.buf[y, x])
        return TRANSPARENT

    def rect(self, x: int, y: int, w: int, h: int, col: tuple[int, int, int, int]):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, col)

    def hline(self, x0: int, x1: int, y: int, col: tuple[int, int, int, int]):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.px(x, y, col)

    def vline(self, x: int, y0: int, y1: int, col: tuple[int, int, int, int]):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.px(x, y, col)

    def draw_grid(self, rows: list[str], cmap: dict[str, tuple[int, int, int, int]], ox: int = 0, oy: int = 0):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in cmap:
                    self.px(ox + dx, oy + dy, cmap[ch])

    def outline(self, col: tuple[int, int, int, int], diag: bool = False, alpha_thresh: int = 200):
        """Add a 1-pixel outline around opaque pixels without overwriting existing pixels."""
        src = self.buf.copy()
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diag:
            dirs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        for y in range(self.h):
            for x in range(self.w):
                if src[y, x, 3] == 0:
                    for dx, dy in dirs:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.w and 0 <= ny < self.h and src[ny, nx, 3] >= alpha_thresh:
                            self.buf[y, x] = col
                            break

    def floor_shadow(self, x0: int, x1: int, y_top: int, rows: int = 2):
        """1-2 row dithered dark floor shadow matching speler.png (clean core, soft dithered ends)."""
        for r in range(rows):
            y = y_top + r
            if not (0 <= y < self.h):
                continue
            if r == 0:
                for x in range(x0, x1 + 1):
                    if not (0 <= x < self.w) or self.buf[y, x, 3] > 0:
                        continue
                    dist = min(x - x0, x1 - x)
                    if dist == 0:
                        if (x + y) % 2 == 0:
                            self.buf[y, x] = SHADOW
                    else:
                        self.buf[y, x] = SHADOW
            else:
                lx, rx = x0 + 1, x1 - 1
                for x in range(lx, rx + 1):
                    if not (0 <= x < self.w) or self.buf[y, x, 3] > 0:
                        continue
                    dist = min(x - lx, rx - x)
                    # Solid center band, single dithered pixel on each end (no orphan corner dots)
                    if dist == 0:
                        continue
                    elif dist == 1:
                        if (x + y) % 2 == 0:
                            self.buf[y, x] = SHADOW
                    else:
                        self.buf[y, x] = SHADOW

    def to_image(self) -> Image.Image:
        return Image.fromarray(self.buf, mode="RGBA")


# ---------------------------------------------------------------------------
# 1. terminal.png & terminal-lit.png (28x30)
# ---------------------------------------------------------------------------
def build_terminal(lit: bool = False) -> Image.Image:
    c = Canvas(28, 30)

    # Beige CRT palette (matches desk.png)
    beige_hi = PAPER                      # #F4F1E8
    beige_lt = hex_rgba("#DDD5BA")
    beige_mid = DESK                      # #C8B48E
    beige_sh = hex_rgba("#8A755E")
    beige_dk = hex_rgba("#5C4B3C")

    # Grey metal side table palette (matches cabinet.png & printer.png)
    met_hi = hex_rgba("#B6BDC9")
    met_lt = WALL                         # #8C93A3
    met_mid = hex_rgba("#6E747C")
    met_dk = SLATE                        # #3B4558

    # Screen palette
    if not lit:
        scr_bg = hex_rgba("#163325")
        scr_bg_hi = hex_rgba("#1D4230")
        scr_bar = hex_rgba("#6EC978")
        scr_bar_hi = UPTIME_ON            # #9BE564
        bezel_glow = hex_rgba("#92B088")
        led_col = UPTIME_ON
    else:
        scr_bg = hex_rgba("#246440")
        scr_bg_hi = hex_rgba("#308252")
        scr_bar = UPTIME_ON               # #9BE564
        scr_bar_hi = FLUOR                # #E8F5C8
        bezel_glow = hex_rgba("#98D48C")
        led_col = FLUOR

    # --- Metal side table ---
    # Tabletop (3/4 top-down view) x=4..23, y=15..20
    c.rect(4, 15, 20, 6, met_lt)
    c.hline(4, 22, 15, met_hi)            # top-left highlight edge
    c.vline(4, 15, 20, met_hi)
    c.vline(23, 15, 20, met_mid)
    # Table front lip (y=21..22)
    c.hline(4, 23, 21, met_mid)
    c.hline(4, 23, 22, met_dk)
    c.px(4, 21, met_lt)

    # Side table legs (left x=4..5, right x=22..23, y=23..27)
    c.rect(4, 23, 2, 5, met_mid)
    c.vline(4, 23, 27, met_lt)
    c.vline(5, 23, 27, met_dk)
    c.rect(22, 23, 2, 5, met_mid)
    c.vline(22, 23, 27, met_lt)
    c.vline(23, 23, 27, met_dk)

    # Lower metal shelf / brace between legs (y=24..25)
    c.hline(6, 21, 24, met_lt)
    c.px(21, 24, met_mid)
    c.hline(6, 21, 25, met_dk)
    # Shadow under tabletop
    c.hline(6, 21, 23, INK)

    # --- CRT Monitor ---
    # Monitor neck / swivel base on tabletop (x=11..16, y=14..15)
    c.rect(11, 14, 6, 2, beige_sh)
    c.hline(11, 15, 14, beige_dk)
    c.px(11, 15, beige_mid)

    # CRT main housing (x=7..20, y=2..13)
    # Tapered top hood (y=2..3)
    c.hline(9, 18, 2, beige_hi)
    c.hline(8, 19, 3, beige_lt)
    c.px(8, 3, beige_hi)
    c.px(19, 3, beige_mid)

    # Front casing (x=7..20, y=4..13)
    c.rect(7, 4, 14, 10, beige_mid)
    c.hline(7, 19, 4, beige_lt)
    c.vline(7, 4, 12, beige_lt)
    c.px(7, 4, beige_hi)
    c.vline(20, 4, 13, beige_sh)
    c.hline(7, 20, 13, beige_sh)
    c.px(20, 13, beige_dk)

    # Subtle side vents
    c.px(19, 5, beige_sh)
    c.px(19, 7, beige_sh)

    # Recessed dark screen frame (x=8..19, y=5..11)
    c.rect(8, 5, 12, 7, INK)
    # Screen glass (x=9..18, y=5..10 -> 10x6 screen)
    c.rect(9, 5, 10, 6, scr_bg)
    c.hline(9, 17, 5, scr_bg_hi)
    c.vline(9, 5, 9, scr_bg_hi)
    # Inner bottom bezel lip (y=11)
    c.hline(9, 18, 11, hex_rgba("#3D8054") if lit else hex_rgba("#2B4838"))

    # Three horizontal light-green "text" bars (just bars, no letters)
    c.hline(10, 15, 6, scr_bar)
    c.px(10, 6, scr_bar_hi)
    c.hline(10, 17, 8, scr_bar)
    c.px(10, 8, scr_bar_hi)
    c.hline(10, 13, 10, scr_bar_hi)

    # Soft green glow pixel(s) around screen on bezel
    c.px(8, 6, bezel_glow)
    c.px(8, 8, bezel_glow)
    c.px(19, 8, bezel_glow)
    c.px(12, 12, bezel_glow)
    if lit:
        # Brighter green glow bouncing onto inner bezel + keyboard top
        for gx in range(9, 19):
            c.px(gx, 4, bezel_glow)
            c.px(gx, 12, bezel_glow)
        for gy in range(5, 11):
            c.px(8, gy, UPTIME_ON)
            c.px(19, gy, hex_rgba("#62C46E"))
        c.px(7, 6, bezel_glow)
        c.px(7, 8, bezel_glow)
        c.px(20, 6, hex_rgba("#76B87A"))
        c.px(20, 8, hex_rgba("#76B87A"))

    # Power LED on bottom-right bezel
    c.px(18, 12, led_col)

    # --- Chunky keyboard on tabletop (x=7..20, y=16..19) ---
    c.rect(7, 16, 14, 4, beige_mid)
    c.hline(7, 19, 16, hex_rgba("#D8F0C4") if lit else beige_hi)
    c.vline(7, 16, 19, beige_lt)
    c.hline(7, 20, 19, beige_sh)
    c.vline(20, 16, 19, beige_sh)
    # Chunky key rows
    for kx in range(8, 19, 2):
        c.px(kx, 17, beige_hi)
        c.px(kx + 1, 17, met_mid)
    for kx in range(8, 19, 2):
        c.px(kx, 18, beige_lt)
        c.px(kx + 1, 18, met_dk)
    c.hline(11, 15, 18, beige_hi)
    c.hline(7, 20, 20, met_dk)

    # Ink outline around the whole object
    c.outline(INK, diag=False)

    # Lit mode: soft 1-pixel green glow halo around the CRT monitor
    if lit:
        halo_hi = (0xE8, 0xF5, 0xC8, 145)
        halo_mid = (0x9B, 0xE5, 0x64, 155)
        halo_soft = (0x9B, 0xE5, 0x64, 110)
        src = c.buf.copy()
        for y in range(0, 14):
            for x in range(5, 23):
                if src[y, x, 3] == 0:
                    adj = any(
                        0 <= x + dx < c.w and 0 <= y + dy < c.h and src[y + dy, x + dx, 3] >= 200
                        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]
                    )
                    if adj:
                        # Taper gently at top/bottom corners for an organic screen-glow halo
                        if y == 13 or (y == 1 and x in (7, 20)):
                            c.px(x, y, halo_soft)
                        elif y <= 3:
                            c.px(x, y, halo_hi)
                        else:
                            c.px(x, y, halo_mid)

    # Floor shadow under table legs and subtle span beneath
    c.floor_shadow(3, 24, 28, rows=2)
    return c.to_image()


# ---------------------------------------------------------------------------
# 2. screen.png (20x26) & screen-broken.png (20x16)
# ---------------------------------------------------------------------------
def build_screen() -> Image.Image:
    c = Canvas(20, 26)

    bez_hi = CARPET                       # #56607A
    bez_mid = UPTIME_OFF                  # #3A3F4E
    bez_dk = NIGHT                        # #1E2230
    scr_dk = hex_rgba("#2D425C")
    scr_mid = hex_rgba("#415D7D")
    scr_lt = hex_rgba("#527496")
    refl_a = hex_rgba("#82AED0")
    refl_b = PLAYER_SHOT                  # #A8F0FF

    met_hi = hex_rgba("#B6BDC9")
    met_lt = WALL                         # #8C93A3
    met_mid = hex_rgba("#6E747C")
    met_dk = SLATE                        # #3B4558

    # --- Flat office monitor (x=2..17, y=2..11) ---
    c.rect(2, 2, 16, 10, bez_mid)
    c.hline(2, 16, 2, bez_hi)
    c.vline(2, 2, 10, bez_hi)
    c.vline(17, 2, 11, bez_dk)
    c.hline(2, 17, 11, bez_dk)

    # Screen interior (x=4..15, y=3..9 -> 12x7)
    c.rect(4, 3, 12, 7, scr_mid)
    c.hline(4, 14, 3, scr_lt)
    c.vline(4, 3, 8, scr_lt)
    c.hline(4, 15, 9, scr_dk)
    c.vline(15, 3, 9, scr_dk)

    # Crisp diagonal light reflection across screen
    for i in range(6):
        c.px(6 + i, 3 + i, refl_a)
        c.px(7 + i, 3 + i, refl_b if i < 4 else refl_a)
    for i in range(4):
        c.px(10 + i, 3 + i, refl_a)

    # Status LED bottom-right bezel
    c.px(15, 10, FIREWALL)

    # --- Monitor neck & base (x=7..12, y=12..14) ---
    c.rect(9, 12, 2, 3, met_dk)
    c.vline(9, 12, 14, met_mid)
    c.hline(7, 12, 14, bez_mid)
    c.hline(7, 11, 14, bez_hi)

    # --- Grey AV trolley (x=4..15, y=15..21) ---
    c.rect(4, 15, 12, 2, met_lt)
    c.hline(4, 14, 15, met_hi)
    c.hline(4, 15, 16, met_mid)
    c.hline(4, 15, 17, met_dk)

    # Open cavity between shelves (y=18..19)
    c.rect(5, 18, 10, 2, NIGHT)
    c.vline(4, 18, 21, met_lt)
    c.vline(5, 18, 21, met_mid)
    c.vline(14, 18, 21, met_mid)
    c.vline(15, 18, 21, met_dk)

    # Lower shelf (y=20..21)
    c.hline(4, 15, 20, met_lt)
    c.px(4, 20, met_hi)
    c.hline(4, 15, 21, met_dk)

    # Two wheels (left x=5..6, right x=13..14, y=22..23)
    for wx in (5, 13):
        c.rect(wx, 22, 2, 2, bez_dk)
        c.px(wx, 22, met_hi)

    c.outline(INK, diag=False)
    c.floor_shadow(3, 16, 24, rows=2)
    return c.to_image()


def build_screen_broken() -> Image.Image:
    c = Canvas(20, 16)

    bez_hi = WALL                         # #8C93A3 crisp top-left bezel edge for clarity
    bez_mid = CARPET                      # #56607A
    bez_dk = NIGHT                        # #1E2230
    scr_dead = hex_rgba("#273246")        # readable dark dead-glass blue-grey
    scr_dk = hex_rgba("#19202E")
    crack_lt = PLAYER_SHOT                # #A8F0FF crisp glass crack highlight
    crack_dk = INK
    met_hi = hex_rgba("#B6BDC9")
    met_lt = WALL                         # #8C93A3
    met_mid = hex_rgba("#6E747C")
    met_dk = SLATE                        # #3B4558

    # --- AV Trolley (y=7..13) ---
    c.rect(4, 7, 12, 2, met_lt)
    c.hline(4, 14, 7, met_hi)
    c.hline(4, 15, 8, met_mid)
    c.hline(4, 15, 9, met_dk)
    c.hline(5, 14, 10, NIGHT)
    c.vline(4, 9, 11, met_lt)
    c.vline(15, 9, 11, met_dk)
    c.hline(4, 15, 11, met_mid)
    c.px(4, 11, met_lt)
    # Two wheels (y=12..13)
    for wx in (5, 13):
        c.rect(wx, 12, 2, 2, bez_dk)
        c.px(wx, 12, met_hi)

    # --- Tipped-over cracked monitor lying skewed across trolley (y=1..7) ---
    # Crisp rectangular bezel tilted downward to the right with jagged glass crack
    mon_rows = [
        ".hhhhhhhhhh.......",  # y=1 top-left bezel bar
        ".hssssskssmmm.....",  # y=2 dead screen + bezel right slope
        ".hssssckssssmm....",  # y=3 jagged crack highlight
        "..msskkcsssssmmd..",  # y=4 crack branching
        "..mmsskssssskkmd..",  # y=5 lower crack
        "...mmdddddddddd...",  # y=6 bottom bezel resting on trolley
        ".....dddddddddd...",  # y=7 shadow onto trolley top
    ]
    cmap = {
        "h": bez_hi,
        "m": bez_mid,
        "d": bez_dk,
        "s": scr_dead,
        "k": crack_dk,
        "c": crack_lt,
    }
    c.draw_grid(mon_rows, cmap, ox=1, oy=1)
    # Deeper dark pocket in lower-right dead screen
    c.px(11, 5, scr_dk)
    c.px(12, 5, scr_dk)

    # Ink outline around trolley + tipped monitor
    c.outline(INK, diag=False)

    # --- Glass shards scattered on trolley & floor ---
    # Left floor shard
    c.px(1, 13, PLAYER_SHOT)
    c.px(2, 13, PAPER)
    c.px(2, 14, hex_rgba("#7EA4C4"))
    # Right floor shard
    c.px(17, 12, PAPER)
    c.px(18, 13, PLAYER_SHOT)
    # Shard on trolley lip
    c.px(8, 8, PAPER)
    c.px(9, 8, PLAYER_SHOT)

    # --- Two crisp cyan sparks (glitch-cyan #00E5FF + white core) ---
    # Spark 1 (upper right popping off fallen monitor corner)
    c.px(16, 2, GLITCH_CYAN)
    c.px(15, 3, GLITCH_CYAN)
    c.px(16, 3, PAPER)
    c.px(17, 3, GLITCH_CYAN)
    c.px(16, 4, GLITCH_CYAN)
    # Spark 2 (small crisp spark popping off left crack edge)
    c.px(5, 4, GLITCH_CYAN)
    c.px(4, 5, GLITCH_CYAN)
    c.px(5, 5, PAPER)
    c.px(6, 5, GLITCH_CYAN)
    c.px(5, 6, GLITCH_CYAN)

    c.floor_shadow(3, 16, 14, rows=2)
    return c.to_image()


# ---------------------------------------------------------------------------
# 3. parcel.png & parcel-open.png (16x14)
# ---------------------------------------------------------------------------
def build_parcel(opened: bool = False) -> Image.Image:
    c = Canvas(16, 14)

    # Cardboard palette (matches boxes.png with strong 3D top/front value split)
    cb_hi = hex_rgba("#DFCFA9")
    cb_lt = DESK                          # #C8B48E (top face)
    cb_mid = hex_rgba("#A68258")          # front face
    cb_sh = hex_rgba("#7E6245")           # front shade / crease
    cb_dk = hex_rgba("#463437")
    cb_in = hex_rgba("#1A151E")           # deep empty dark interior
    tape_hi = hex_rgba("#F2EBD4")
    tape = hex_rgba("#DFD4B4")
    tape_sh = hex_rgba("#B5A584")
    lbl = PAPER                           # #F4F1E8
    lbl_sh = hex_rgba("#C8C2B4")

    if not opened:
        # Top face (y=3..5, x=3..12)
        c.rect(3, 3, 10, 3, cb_lt)
        c.hline(3, 11, 3, cb_hi)
        c.vline(3, 3, 5, cb_hi)
        c.vline(12, 3, 5, cb_mid)

        # Front face (y=6..11, x=3..12) with clear 3D fold edge at y=6
        c.rect(3, 6, 10, 6, cb_mid)
        c.hline(3, 12, 6, cb_sh)          # distinct fold crease separating top & front
        c.vline(3, 7, 10, cb_lt)          # left edge light
        c.vline(12, 6, 11, cb_sh)
        c.hline(3, 12, 11, cb_sh)

        # Beige packing tape strip across top (x=7..8, y=3..5) & folded onto front (y=6..8)
        c.rect(7, 3, 2, 3, tape)
        c.vline(7, 3, 5, tape_hi)
        c.rect(7, 6, 2, 3, tape_sh)
        c.vline(7, 6, 7, tape)

        # Blank white shipping label on front-left (x=4..6, y=8..10)
        c.rect(4, 8, 3, 3, lbl)
        c.px(6, 10, lbl_sh)
        # Subtle contrast edge to right of label
        c.vline(7, 9, 10, cb_sh)

        c.outline(INK, diag=False)
        c.floor_shadow(2, 13, 12, rows=2)
    else:
        # Back upright flap (x=4..11, y=2..3)
        c.rect(4, 2, 8, 2, cb_lt)
        c.hline(4, 10, 2, cb_hi)

        # Empty dark interior (x=4..11, y=4..6)
        c.rect(4, 4, 8, 3, cb_in)
        c.hline(4, 11, 4, cb_dk)

        # Left flared flap (x=1..3, y=4..6)
        c.rect(1, 4, 3, 3, cb_lt)
        c.hline(2, 3, 4, cb_hi)
        c.hline(1, 3, 6, cb_sh)
        c.px(1, 4, TRANSPARENT)

        # Right flared flap (x=12..14, y=4..6)
        c.rect(12, 4, 3, 3, cb_mid)
        c.hline(12, 13, 4, cb_lt)
        c.hline(12, 14, 6, cb_sh)
        c.px(14, 4, TRANSPARENT)

        # Front face (x=3..12, y=7..11)
        c.rect(3, 7, 10, 5, cb_mid)
        c.hline(3, 12, 7, cb_hi)          # bright front rim catchlight
        c.vline(3, 8, 10, cb_lt)
        c.vline(12, 7, 11, cb_sh)
        c.hline(3, 12, 11, cb_sh)

        # Torn tape tab on front top center
        c.px(7, 7, tape)
        c.px(8, 7, tape_sh)
        c.px(7, 8, tape_sh)

        # Same blank white shipping label (x=4..6, y=8..10)
        c.rect(4, 8, 3, 3, lbl)
        c.px(6, 10, lbl_sh)

        c.outline(INK, diag=False)
        c.floor_shadow(2, 13, 12, rows=2)

    return c.to_image()


# ---------------------------------------------------------------------------
# 4. lunchbox.png & lunchbox-open.png (16x12)
# ---------------------------------------------------------------------------
def build_lunchbox(opened: bool = False) -> Image.Image:
    c = Canvas(16, 12)

    red_hi = hex_rgba("#F27A80")
    red_mid = ALERT                       # #E5484D
    red_sh = hex_rgba("#AD262E")
    red_dk = hex_rgba("#761820")

    crm_hi = PAPER                        # #F4F1E8
    crm_mid = hex_rgba("#DED4B8")
    crm_sh = hex_rgba("#AFA388")
    crm_in = hex_rgba("#524A40")

    clip_hi = PAPER
    clip_mid = hex_rgba("#D6D2C8")
    clip_edge = hex_rgba("#7D7466")

    if not opened:
        # Rectangular rounded plastic lunchbox (x=2..13, y=2..9)
        # Red lid (y=2..5)
        c.rect(2, 2, 12, 4, red_mid)
        c.px(2, 2, TRANSPARENT)
        c.px(13, 2, TRANSPARENT)
        c.hline(3, 12, 2, red_hi)         # top lid rim
        c.vline(2, 3, 4, red_hi)
        c.hline(2, 13, 5, red_sh)         # bottom lip of lid
        c.vline(13, 3, 5, red_sh)
        # Subtle molded lid top ridge (shows 3/4 top face, clearly a box not a ball!)
        c.hline(4, 11, 3, red_hi)

        # Cream base (x=2..13, y=6..9)
        c.rect(2, 6, 12, 4, crm_mid)
        c.hline(2, 13, 6, crm_sh)         # slight shadow cast by overhanging red lid
        c.vline(2, 6, 8, crm_hi)
        c.hline(2, 13, 9, crm_sh)
        c.vline(13, 6, 9, crm_sh)

        # Lighter plastic clip/latch on front center (x=7..8, y=5..7)
        # Framed with dark edge pixels so it reads unmistakably as a raised clasp
        c.px(6, 5, red_dk)
        c.px(9, 5, red_dk)
        c.px(6, 6, clip_edge)
        c.px(9, 6, clip_edge)
        c.px(6, 7, clip_edge)
        c.px(9, 7, clip_edge)
        c.rect(7, 5, 2, 3, clip_hi)
        c.hline(7, 8, 7, clip_mid)
        c.hline(7, 8, 8, clip_edge)

        c.outline(INK, diag=False)
        c.floor_shadow(2, 13, 10, rows=2)
    else:
        # Red lid flipped open behind box (x=3..12, y=1..3)
        c.rect(3, 1, 10, 3, red_sh)
        c.hline(3, 12, 1, red_hi)         # top outer lip of open lid
        c.rect(4, 2, 8, 2, red_dk)        # inner underside of red lid
        c.vline(3, 2, 3, red_mid)

        # Cream base front wall (x=2..13, y=7..9) & open rim/cavity (y=4..6)
        c.rect(2, 4, 12, 6, crm_mid)
        c.rect(3, 4, 10, 3, crm_in)       # deep open cavity
        c.hline(2, 13, 7, crm_hi)         # crisp cream front rim
        c.vline(2, 4, 8, crm_hi)
        c.hline(2, 13, 9, crm_sh)
        c.vline(13, 4, 9, crm_sh)

        # Apple core inside left side (x=4..6, y=3..6)
        c.px(5, 3, COFFEE)                # brown stem sticking up slightly
        c.hline(4, 6, 4, red_mid)         # red top apple cap
        c.px(4, 4, red_hi)
        c.px(5, 5, crm_hi)                # narrow pale cream bitten center!
        c.hline(4, 6, 6, red_mid)         # red bottom apple cap
        c.px(6, 6, red_sh)

        # Crumpled white napkin inside right side (x=8..11, y=3..6)
        c.px(9, 3, PAPER)                 # crisp crinkled corner peeking up
        c.px(10, 4, PAPER)
        c.px(9, 4, hex_rgba("#D0D2CA"))   # napkin fold crease
        c.px(8, 5, PAPER)
        c.px(9, 5, PAPER)
        c.px(10, 5, hex_rgba("#B8BCC4"))  # deep napkin crease
        c.px(11, 5, PAPER)
        c.px(9, 6, hex_rgba("#D0D2CA"))
        c.px(10, 6, PAPER)

        # Latch nub on front rim
        c.hline(7, 8, 7, clip_hi)
        c.hline(7, 8, 8, clip_edge)

        c.outline(INK, diag=False)
        c.floor_shadow(2, 13, 10, rows=2)

    return c.to_image()


# ---------------------------------------------------------------------------
# 5. uptime.png (11x13) - Health pickup / HUD icon (no floor shadow)
# ---------------------------------------------------------------------------
def build_uptime() -> Image.Image:
    c = Canvas(11, 13)

    cap_hi = CARPET                       # #56607A
    cap_dk = NIGHT                        # #1E2230
    grn_hi = FLUOR                        # #E8F5C8
    grn_lt = hex_rgba("#BFF08E")
    grn_mid = UPTIME_ON                   # #9BE564
    grn_sh = hex_rgba("#5AA63A")
    grn_dk = hex_rgba("#3D7A28")

    # Black battery terminal cap (x=4..6, y=1..2)
    c.rect(4, 1, 3, 2, cap_dk)
    c.px(4, 1, cap_hi)

    # Green battery cell body (x=2..8, y=3..10 -> 7x8 interior)
    c.rect(2, 3, 7, 8, grn_mid)
    c.hline(2, 7, 3, grn_hi)              # bright light top edge
    c.vline(2, 4, 9, grn_lt)              # top-left highlight
    c.vline(8, 3, 10, grn_sh)             # right shade
    c.hline(2, 8, 10, grn_sh)             # bottom shade
    c.px(8, 10, grn_dk)

    # Crisp centered white plus symbol (5x5 cross centered at x=5, y=7)
    c.vline(5, 5, 9, PAPER)
    c.hline(3, 7, 7, PAPER)

    # Crisp 1px ink outline
    c.outline(INK, diag=False)

    # Subtle green glow around the green cell body only (y >= 3, not on black cap)
    glow = (0x9B, 0xE5, 0x64, 115)
    src = c.buf.copy()
    for y in range(3, c.h):
        for x in range(c.w):
            if src[y, x, 3] == 0:
                if any(
                    0 <= x + dx < c.w and 0 <= y + dy < c.h and src[y + dy, x + dx, 3] >= 200
                    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]
                ):
                    c.px(x, y, glow)

    return c.to_image()


# ---------------------------------------------------------------------------
# 6. firewall.png (11x12) - Shield pickup / HUD icon (no floor shadow)
# ---------------------------------------------------------------------------
def build_firewall() -> Image.Image:
    c = Canvas(11, 12)

    b_hi = hex_rgba("#B4E0FF")            # bright top-left highlight brick
    b_lt = hex_rgba("#76BCFF")            # light blue brick
    b_mid = FIREWALL                      # #4DA3FF
    b_sh = hex_rgba("#3278CC")            # bottom-right shaded brick
    mortar = hex_rgba("#1E4C8A")          # 1px darker mortar lines

    grid = [
        "...........",  # y=0 (outline)
        ".HHHLmBBBs.",  # y=1
        ".HHLLmBBBs.",  # y=2
        ".mmmmmmmmm.",  # y=3 mortar
        ".LLmBBBmss.",  # y=4
        ".LLmBBBmss.",  # y=5
        ".mmmmmmmmm.",  # y=6 mortar
        "..LBBmsss..",  # y=7 smooth 9->7->5->3->1 heater shield taper
        "...BBmss...",  # y=8
        "....mmm....",  # y=9 mortar
        ".....s.....",  # y=10 sharp shield point (outline tip at y=11)
        "...........",  # y=11 (outline)
    ]
    cmap = {
        "H": b_hi,
        "L": b_lt,
        "B": b_mid,
        "s": b_sh,
        "m": mortar,
    }
    c.draw_grid(grid, cmap)
    c.outline(INK, diag=False)
    return c.to_image()


# ---------------------------------------------------------------------------
# 7. pedestal.png (22x16)
# ---------------------------------------------------------------------------
def build_pedestal() -> Image.Image:
    c = Canvas(22, 16)

    top_hi = hex_rgba("#DCE2EC")
    top_lt = hex_rgba("#B4BCC8")
    top_mid = WALL                        # #8C93A3
    cab_lt = WALL                         # #8C93A3
    cab_mid = hex_rgba("#6E747C")
    cab_dk = SLATE                        # #3B4558
    cab_vdk = NIGHT                       # #1E2230
    strip_c = PLAYER_SHOT                 # #A8F0FF
    strip_hi = PAPER                      # #F4F1E8
    strip_cy = GLITCH_CYAN                # #00E5FF

    # Lighter top plate (3/4 view, x=2..19, y=2..5)
    c.rect(2, 2, 18, 4, top_lt)
    c.hline(2, 18, 2, top_hi)
    c.vline(2, 2, 4, top_hi)
    c.vline(19, 2, 4, top_mid)

    # Thin cyan-white light strip on its top edge (y=5)
    c.hline(2, 19, 5, strip_c)
    c.hline(5, 16, 5, strip_hi)
    c.px(2, 5, strip_cy)
    c.px(19, 5, strip_cy)

    # Short grey filing-cabinet block front (x=2..19, y=6..12)
    c.rect(2, 6, 18, 7, cab_mid)
    c.hline(2, 19, 6, cab_dk)
    c.vline(2, 6, 12, cab_lt)
    c.vline(19, 6, 12, cab_dk)
    c.hline(2, 19, 12, cab_dk)

    # Cabinet drawer recess (x=4..17, y=7..11)
    c.rect(4, 7, 14, 5, cab_mid)
    c.hline(4, 17, 7, cab_dk)
    c.vline(4, 7, 11, cab_dk)
    c.hline(4, 17, 11, cab_lt)
    c.vline(17, 7, 11, cab_lt)
    c.rect(5, 8, 12, 3, hex_rgba("#7A828C"))
    # Handle
    c.hline(9, 12, 9, cab_vdk)
    c.hline(9, 12, 8, top_lt)

    c.outline(INK, diag=False)
    c.floor_shadow(1, 20, 14, rows=2)
    return c.to_image()


# ---------------------------------------------------------------------------
# 8. lift.png (34x26) - Four light-grey steps going up & away + rails + exit sign
# ---------------------------------------------------------------------------
def build_lift() -> Image.Image:
    c = Canvas(34, 26)

    # Step light greys (four steps going up and away)
    st_hi = hex_rgba("#DDE2EC")           # bright tread front nose / top-left
    st_tread = hex_rgba("#B8C0CC")        # light-grey tread
    st_tread_sh = hex_rgba("#9AA2B2")     # cast shadow from left rail on tread
    st_riser_top = SLATE                  # #3B4558 shadow under step nose
    st_riser = hex_rgba("#6E7686")        # vertical riser face
    st_riser_dk = hex_rgba("#525B6E")     # right side riser shade

    # Dark-grey side rails / balustrade walls
    rail_hi = hex_rgba("#9CA4B4")         # handrail top highlight
    rail_mid = CARPET                     # #56607A rail side
    rail_dk = UPTIME_OFF                  # #3A3F4E dark rail body
    rail_vdk = NIGHT                      # #1E2230 rail inner/bottom shade

    # Sign greens
    sgn_hi = hex_rgba("#388A58")
    sgn_mid = hex_rgba("#246842")
    sgn_dk = hex_rgba("#18482E")
    arr_hi = FLUOR                        # #E8F5C8
    arr_mid = UPTIME_ON                   # #9BE564

    # --- Subtle perspective taper: 4 steps going up & away! ---
    # Each step is 5px tall (3px tread + 2px riser) except top step has a 3px open top tread.
    # Step 4 (top, y=3..7), Step 3 (y=8..12), Step 2 (y=13..17), Step 1 (bottom, y=18..22)
    # Tapered width: narrower at top (going away), wider at bottom (closest to viewer)!
    steps = [
        # (y_start, x_left, x_right, is_top)
        (3,  6, 18, True),   # Step 4 (farthest / highest)
        (8,  5, 19, False),  # Step 3
        (13, 4, 20, False),  # Step 2
        (18, 3, 21, False),  # Step 1 (closest / lowest)
    ]

    for idx, (sy, xl, xr, is_top) in enumerate(steps):
        # Tread: 3 rows (sy, sy+1, sy+2)
        c.hline(xl, xr, sy, st_hi if idx <= 1 else hex_rgba("#CED4E0"))
        c.hline(xl, xr, sy + 1, st_tread)
        c.hline(xl, xr, sy + 2, st_hi)    # bright step-nose edge catches overhead light!
        # Subtle shadow cast by left rail onto left 2px of tread
        c.px(xl, sy, st_tread_sh)
        c.px(xl, sy + 1, st_tread_sh)
        c.px(xl + 1, sy + 1, st_tread_sh)
        # Right edge subtle shade
        c.px(xr, sy + 1, st_tread_sh)
        c.px(xr, sy + 2, st_tread)

        # Riser: 2 rows (sy+3, sy+4)
        c.hline(xl, xr, sy + 3, st_riser_top)   # crisp shadow under step nose
        c.hline(xl, xr, sy + 4, st_riser)
        c.px(xl, sy + 4, st_tread_sh)
        c.px(xr, sy + 4, st_riser_dk)
        c.px(xr - 1, sy + 4, st_riser_dk)

    # --- Dark-grey side rails following the staircase slope ---
    # Each step's flanking rail segment steps outward with the stairs, creating unmistakable 3D depth!
    rail_segs = [
        # (y0, y1, left_x, right_x)
        (2,  7,  4, 19),
        (7,  12, 3, 20),
        (12, 17, 2, 21),
        (17, 22, 1, 22),
    ]
    for idx, (y0, y1, lx, rx) in enumerate(rail_segs):
        # Left rail (2px wide: lx..lx+1)
        c.rect(lx, y0, 2, y1 - y0 + 1, rail_dk)
        c.vline(lx, y0, y1, rail_hi)      # top-left handrail highlight
        c.vline(lx + 1, y0, y1, rail_mid)
        c.px(lx, y0, st_hi)               # post cap highlight
        c.hline(lx, lx + 1, y1, rail_vdk)

        # Right rail (2px wide: rx..rx+1)
        c.rect(rx, y0, 2, y1 - y0 + 1, rail_dk)
        c.vline(rx, y0, y1, rail_mid)
        c.vline(rx + 1, y0, y1, rail_vdk)
        c.px(rx, y0, rail_hi)             # post cap
        c.hline(rx, rx + 1, y1, rail_vdk)

    # Top open entrance accent bar on top step (hints at next floor above)
    c.hline(6, 18, 2, rail_mid)
    c.hline(7, 17, 2, st_hi)

    # --- Small green exit-arrow sign on a pole beside the stairs (x=25..32) ---
    # Metal pole (x=28..29, y=13..21) + floor baseplate (x=27..30, y=21..22)
    c.vline(28, 13, 21, rail_hi)
    c.vline(29, 13, 21, rail_dk)
    c.hline(27, 30, 21, rail_mid)
    c.px(27, 21, rail_hi)
    c.hline(27, 30, 22, rail_vdk)

    # Green exit sign panel (x=25..32, y=5..12 -> 8x8 panel)
    c.rect(25, 5, 8, 8, sgn_mid)
    c.hline(25, 31, 5, sgn_hi)
    c.vline(25, 5, 11, sgn_hi)
    c.hline(25, 32, 12, sgn_dk)
    c.vline(32, 5, 12, sgn_dk)

    # Crisp upward exit arrow ONLY (arrow shape, no text)
    c.hline(28, 29, 6, arr_hi)
    c.hline(27, 30, 7, arr_hi)
    c.hline(26, 31, 8, arr_mid)
    c.px(26, 8, arr_hi)
    c.hline(28, 29, 9, arr_mid)
    c.hline(28, 29, 10, arr_mid)
    c.px(28, 9, arr_hi)
    c.px(28, 10, arr_hi)

    c.outline(INK, diag=False)
    c.floor_shadow(1, 23, 23, rows=2)
    c.floor_shadow(26, 31, 23, rows=2)
    return c.to_image()


# ---------------------------------------------------------------------------
# 9. eraser.png (14x8) - Projectile pointing RIGHT, #A8F0FF rim, NO ink outline
# ---------------------------------------------------------------------------
def build_eraser() -> Image.Image:
    c = Canvas(14, 8)

    # Grey-blue plastic handle
    h_hi = hex_rgba("#A2BACF")
    h_mid = hex_rgba("#607A96")
    h_sh = hex_rgba("#3D526B")
    h_dk = hex_rgba("#293648")

    # Dusty off-white felt pad + faded blue & red marker smudges
    f_hi = PAPER                          # #F4F1E8
    f_mid = hex_rgba("#DED9CC")
    f_sh = hex_rgba("#BEB8AA")
    sm_b = hex_rgba("#76A4CC")            # faded blue marker smudge
    sm_b2 = hex_rgba("#5280AC")
    sm_r = hex_rgba("#CC727C")            # faded red marker smudge
    sm_r2 = hex_rgba("#AA545E")

    # Pointing RIGHT: aerodynamic tapered nose on right side (x=10..12)
    grid = [
        "..............",  # y=0 (cyan rim)
        "..HHHHHHHH....",  # y=1 top of plastic handle (angled forward right)
        ".HMMssssMMSS..",  # y=2 sculpted handle with subtle grip recess
        ".DDDDDDDDDDDD.",  # y=3 dark groove between handle & felt
        ".WWWWbbWWWrWW.",  # y=4 dusty felt top
        ".WFFbBWFrrRFF.",  # y=5 marker smudges
        ".SSSSbSSSSrSS.",  # y=6 dusty felt underside
        "..............",  # y=7 (cyan rim)
    ]
    cmap = {
        "H": h_hi,
        "M": h_mid,
        "s": h_sh,
        "S": f_sh,
        "D": h_dk,
        "W": f_hi,
        "F": f_mid,
        "b": sm_b,
        "B": sm_b2,
        "r": sm_r,
        "R": sm_r2,
    }
    c.draw_grid(grid, cmap)
    # Row 2 right slope uses handle shadow
    c.px(10, 2, h_sh)
    c.px(11, 2, h_sh)

    # 1-pixel light rim in #A8F0FF (NO ink outline!)
    c.outline(PLAYER_SHOT, diag=False)
    return c.to_image()


# ---------------------------------------------------------------------------
# 10. dust-0.png, dust-1.png, dust-2.png (24x24 each) - Chalk burst, NO outline
# ---------------------------------------------------------------------------
def build_dust(frame: int) -> Image.Image:
    c = Canvas(24, 24)

    w_hi = PAPER                          # #F4F1E8 bright chalk
    w_mid = hex_rgba("#DCDCE0")           # off-white dust
    g_lt = hex_rgba("#B4BAC6")            # light grey dust
    g_mid = WALL                          # #8C93A3 shaded dust
    blue_m = hex_rgba("#6C9EC8")          # faded blue marker speck
    red_m = hex_rgba("#C96C76")           # faded red marker speck
    w_fade = (0xDC, 0xDC, 0xE0, 160)
    g_fade = (0xB4, 0xBA, 0xC6, 135)

    def blob(cx: float, cy: float, r: float, col_hi, col_mid, col_sh, dither: bool = False):
        r2 = r * r
        for y in range(24):
            for x in range(24):
                dx = x + 0.5 - cx
                dy = y + 0.5 - cy
                d2 = dx * dx + dy * dy
                if d2 <= r2:
                    if dither and d2 > (r - 1.2) ** 2 and ((x + y) % 2 == 1):
                        continue
                    if dx + dy < -r * 0.35:
                        c.px(x, y, col_hi)
                    elif dx + dy > r * 0.45:
                        c.px(x, y, col_sh)
                    else:
                        c.px(x, y, col_mid)

    if frame == 0:
        # Small, dense burst puff in center
        blob(11.5, 11.5, 4.8, w_hi, w_mid, g_lt)
        blob(9.5, 10.5, 3.0, w_hi, w_hi, w_mid)
        blob(14.0, 12.5, 3.0, w_mid, g_lt, g_mid)
        blob(11.5, 14.0, 2.5, w_mid, g_lt, g_mid)
        blob(13.0, 9.5, 2.4, w_hi, w_mid, g_lt)
        c.rect(10, 10, 3, 2, w_hi)
        # Faded blue & red marker residue specks
        c.px(9, 12, blue_m)
        c.px(14, 10, red_m)
        c.px(13, 14, blue_m)
        c.px(11, 8, red_m)
        c.px(6, 11, g_lt)
        c.px(17, 13, g_lt)

    elif frame == 1:
        # Bigger billowing cloud bursting outward
        lobes = [
            (12.0, 12.0, 6.2),
            (8.0, 9.5, 4.2),
            (16.0, 10.0, 4.0),
            (8.5, 15.0, 3.8),
            (15.5, 15.0, 4.0),
            (12.0, 7.5, 3.6),
            (12.0, 16.5, 3.4),
        ]
        for cx, cy, r in lobes:
            blob(cx, cy, r, w_mid, g_lt, g_mid, dither=True)
        for cx, cy, r in [(10.5, 10.5, 4.0), (13.5, 11.0, 3.2), (10.0, 13.5, 2.8), (13.5, 14.0, 2.5)]:
            blob(cx, cy, r, w_hi, w_hi, w_mid, dither=False)

        c.px(12, 12, g_lt)
        c.px(12, 13, g_mid)

        for x, y in [(7, 9), (15, 14), (10, 16), (17, 9)]:
            c.px(x, y, blue_m)
        for x, y in [(14, 8), (8, 14), (16, 12), (11, 6)]:
            c.px(x, y, red_m)

        for x, y in [(4, 8), (19, 7), (5, 17), (19, 17), (12, 3), (13, 20)]:
            c.px(x, y, w_mid)

    else:
        # Frame 2: Big, organic, thin/dithered, fading chalk wisps (no uniform bead ring!)
        # Irregular overlapping arcs & drifting tendrils of varied sizes
        wisps = [
            (7.5, 6.5, 4.4),
            (16.5, 7.0, 3.2),
            (12.0, 5.0, 2.8),
            (4.8, 12.5, 3.6),
            (18.5, 12.0, 4.2),
            (9.5, 18.2, 4.0),
            (16.2, 17.5, 3.0),
            (13.5, 19.2, 2.5),
            (6.5, 16.0, 2.6),
        ]
        for cx, cy, r in wisps:
            r2 = r * r
            for y in range(24):
                for x in range(24):
                    dx = x + 0.5 - cx
                    dy = y + 0.5 - cy
                    d2 = dx * dx + dy * dy
                    if d2 <= r2:
                        # Organic hollow center around (12, 12)
                        cd2 = (x + 0.5 - 12.0) ** 2 + (y + 0.5 - 12.0) ** 2
                        if cd2 < 14.0:
                            continue
                        # Ordered checkerboard dither, thinner near outer edges
                        if d2 <= (r * 0.48) ** 2:
                            if (x + y) % 2 == 0:
                                c.px(x, y, w_mid if dx + dy < 0 else g_lt)
                            elif (x % 2 == 0):
                                c.px(x, y, w_fade)
                        elif (x + y) % 2 == 0:
                            c.px(x, y, w_fade if dx + dy < 0 else g_fade)

        # Subtle drifting inner mist pixels
        for x, y in [(9, 10), (14, 11), (11, 14), (13, 9), (10, 12)]:
            c.px(x, y, g_fade)

        # Stray faded blue & red marker dust specks drifting outward
        for x, y in [(5, 7), (19, 11), (8, 19), (16, 6), (11, 17)]:
            c.px(x, y, blue_m)
        for x, y in [(18, 16), (4, 14), (12, 4), (15, 19), (7, 9)]:
            c.px(x, y, red_m)

        # Sparse outer fading chalk flecks
        for x, y in [(2, 9), (21, 10), (3, 17), (20, 18), (10, 2), (14, 21), (19, 5), (6, 20)]:
            c.px(x, y, g_fade)

    return c.to_image()


# ---------------------------------------------------------------------------
# 11. card.png (10x13) - Onboarding card HUD icon / pickup (no floor shadow)
# ---------------------------------------------------------------------------
def build_card() -> Image.Image:
    c = Canvas(10, 13)

    teal_hi = hex_rgba("#6CF4DC")
    teal_mid = POSSESSED                  # #2DE2C4
    teal_sh = hex_rgba("#1EA38E")
    card_hi = PAPER                       # #F4F1E8
    card_sh = hex_rgba("#D2CFC4")
    hg_frame = NIGHT                      # #1E2230
    hg_glass = SLATE                      # #3B4558
    sand = DESK                           # #C8B48E
    sand_hi = hex_rgba("#DFC99A")

    # Inner card body x=1..8, y=1..11 (8x11 inside 1px ink outline)
    # Teal header stripe (y=1..3)
    c.rect(1, 1, 8, 3, teal_mid)
    c.hline(1, 7, 1, teal_hi)
    c.vline(1, 1, 3, teal_hi)
    c.vline(8, 1, 3, teal_sh)
    c.hline(1, 8, 3, teal_sh)

    # White card body (y=4..11)
    c.rect(1, 4, 8, 8, card_hi)
    c.vline(8, 4, 11, card_sh)
    c.hline(1, 8, 11, card_sh)

    # Crisp 6x6 hourglass centered in white body (x=2..7, y=5..10)
    # Wide caps (6px), angled glass bulbs (4px), narrow 2px pinched waist!
    c.hline(2, 7, 5, hg_frame)            # top cap bar
    c.px(3, 6, hg_glass)                  # upper glass bulb left
    c.px(4, 6, sand_hi)                   # sand in upper bulb
    c.px(5, 6, sand)
    c.px(6, 6, hg_glass)                  # upper glass bulb right
    c.px(4, 7, hg_frame)                  # pinched waist
    c.px(5, 7, hg_frame)
    c.px(3, 8, hg_glass)                  # lower glass bulb left
    c.px(4, 8, card_hi)                   # empty glass top of lower bulb
    c.px(5, 8, sand)                      # trickling sand grain
    c.px(6, 8, hg_glass)                  # lower glass bulb right
    c.px(3, 9, hg_glass)
    c.px(4, 9, sand)                      # sand pile at bottom
    c.px(5, 9, sand_hi)
    c.px(6, 9, hg_glass)
    c.hline(2, 7, 10, hg_frame)           # bottom cap bar

    # Crisp 1px ink outline around card
    c.outline(INK, diag=False)

    # Punched lanyard clip slot at top center (x=4..5, y=2) — crisp dark slot
    c.px(4, 2, INK)
    c.px(5, 2, INK)

    return c.to_image()


# ---------------------------------------------------------------------------
# Verification & Preview Sheet
# ---------------------------------------------------------------------------
SPRITE_SPECS = [
    ("terminal.png", (28, 30), lambda: build_terminal(lit=False)),
    ("terminal-lit.png", (28, 30), lambda: build_terminal(lit=True)),
    ("screen.png", (20, 26), build_screen),
    ("screen-broken.png", (20, 16), build_screen_broken),
    ("parcel.png", (16, 14), lambda: build_parcel(opened=False)),
    ("parcel-open.png", (16, 14), lambda: build_parcel(opened=True)),
    ("lunchbox.png", (16, 12), lambda: build_lunchbox(opened=False)),
    ("lunchbox-open.png", (16, 12), lambda: build_lunchbox(opened=True)),
    ("uptime.png", (11, 13), build_uptime),
    ("firewall.png", (11, 12), build_firewall),
    ("pedestal.png", (22, 16), build_pedestal),
    ("lift.png", (34, 26), build_lift),
    ("eraser.png", (14, 8), build_eraser),
    ("dust-0.png", (24, 24), lambda: build_dust(0)),
    ("dust-1.png", (24, 24), lambda: build_dust(1)),
    ("dust-2.png", (24, 24), lambda: build_dust(2)),
    ("card.png", (10, 13), build_card),
]


def verify_sprite(name: str, im: Image.Image, expected_size: tuple[int, int]):
    assert im.mode == "RGBA", f"{name}: expected RGBA, got {im.mode}"
    assert im.size == expected_size, f"{name}: expected {expected_size}, got {im.size}"
    arr = np.array(im)
    opaque = arr[arr[:, :, 3] > 0][:, :3]
    for r, g, b in FORBIDDEN_RGB:
        hits = np.all(opaque == np.array([r, g, b]), axis=1)
        assert not np.any(hits), f"{name}: contains forbidden color #{r:02X}{g:02X}{b:02X}"


def build_preview(sprites: list[tuple[str, Image.Image]], scale: int = 8, gap: int = 4) -> Image.Image:
    """Place all sprites side by side on #3B4558 at 8x nearest-neighbour scale, with 4 game-px gaps."""
    pad = gap
    total_w = pad * 2 + sum(im.width for _, im in sprites) + gap * (len(sprites) - 1)
    max_h = max(im.height for _, im in sprites)
    total_h = pad * 2 + max_h

    sheet_1x = Image.new("RGBA", (total_w, total_h), SLATE)
    x = pad
    for _, im in sprites:
        y = pad + (max_h - im.height)
        sheet_1x.alpha_composite(im, (x, y))
        x += im.width + gap

    return sheet_1x.resize((total_w * scale, total_h * scale), Image.NEAREST)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rendered = []
    for name, size, fn in SPRITE_SPECS:
        im = fn()
        verify_sprite(name, im, size)
        im.save((PROJ_DIR if name == "eraser.png" else OUT_DIR) / name)
        rendered.append((name, im))
        print(f"OK  {name:20s} {im.width:2d}x{im.height:2d}")

    preview = build_preview(rendered, scale=8, gap=4)
    preview.save(HERE / "preview.png")
    print(f"OK  preview.png          {preview.width}x{preview.height}")


if __name__ == "__main__":
    main()
