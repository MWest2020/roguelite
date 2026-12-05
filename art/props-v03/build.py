#!/usr/bin/env python3
"""Pixel-by-pixel sprite generator for v03 office roguelite props, FX, familiars, and wearables."""

import json
import math
import os
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
# v0.3: drawn by agy (Antigravity CLI, Gemini, Mark's Ultra sign-in) on 2026-12-05 as code from
# brief.md; integrated by the coding session. Writes props/, fx/, characters/ and wear/ straight
# into the theme. Run: python3 art/props-v03/build.py (Pillow, numpy).
ROGUELITE = HERE.parent.parent / "themes" / "b_helpdesk"
OUT_DIR = ROGUELITE

with open(ROGUELITE / "theme.json", "r", encoding="utf-8") as f:
    PAL_HEX = json.load(f)["palette"]


def hx(s, a=255):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


# Forbidden colors (never use anywhere in generated output)
FORBIDDEN_RGB = {(0xFF, 0x2E, 0x88), (0xFF, 0x9F, 0x1C)}

# Palette tokens & consistent game ramps
INK = hx(PAL_HEX["ink"])                  # #14121C
SHADOW = hx(PAL_HEX["ink"], 165)          # floor shadow matching existing props
SHADOW_LIGHT = hx(PAL_HEX["ink"], 110)
NIGHT = hx(PAL_HEX["night"])              # #1E2230
SLATE = hx(PAL_HEX["slate"])              # #3B4558
CARPET = hx(PAL_HEX["carpet"])            # #56607A
WALL = hx(PAL_HEX["wall"])                # #8C93A3
DESK = hx(PAL_HEX["desk"])                # #C8B48E
PAPER = hx(PAL_HEX["paper"])              # #F4F1E8
FLUOR = hx(PAL_HEX["fluorescent"])        # #E8F5C8
FLUOR_HALO = hx(PAL_HEX["fluorescent"], 220)
SHOT = hx(PAL_HEX["player-shot"])         # #A8F0FF
UPTIME = hx(PAL_HEX["uptime-on"])         # #9BE564
UPTIME_OFF = hx(PAL_HEX["uptime-off"])    # #3A3F4E
FIREWALL = hx(PAL_HEX["firewall"])        # #4DA3FF
ALERT = hx(PAL_HEX["alert"])              # #E5484D
POSSESSED = hx(PAL_HEX["possessed"])      # #2DE2C4
VOID = hx(PAL_HEX["void"])                # #6B3FD8
CYAN = hx(PAL_HEX["glitch-cyan"])         # #00E5FF
COFFEE = hx(PAL_HEX["coffee"])            # #7A4E2D
WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)

# Hardware beige ramp (matches terminal.png & desk.png)
BEIGE_HI = PAPER                          # #F4F1E8
BEIGE_LT = hx("#DDD5BA")
BEIGE_MD = DESK                           # #C8B48E
BEIGE_DK = hx("#8A755E")
BEIGE_DP = hx("#5C4B3C")

# Metal / trolley grey ramp (matches screen.png)
MET_HI = hx("#D8DFE8")
MET_LT = hx("#B6BDC9")
MET_MD = WALL                             # #8C93A3
MET_DK = hx("#6E747C")
MET_SH = CARPET                           # #56607A
MET_DP = SLATE                            # #3B4558

# CRT glass ramp (matches screen.png)
GLASS_DP = hx("#273246")
GLASS_DK = hx("#2D425C")
GLASS_MD = hx("#415D7D")
GLASS_LT = hx("#527496")
GLASS_GL = hx("#82AED0")

# Cool white / fridge ramp
FR_HI = WHITE
FR_LT = hx("#E6ECF2")
FR_MD = hx("#C6CFD9")
FR_DK = hx("#99A4B3")
FR_SH = hx("#6E7A8C")

# Yellow (post-it, duck, medal, hat)
YEL_HI = hx("#FFF6A8")
YEL_BRIGHT = hx("#FFEE66")
YEL_MD = hx("#F2D24B")
YEL_DK = hx("#D4A72C")
YEL_DP = hx("#9E731A")

# Duck beak (explicitly #F2B233, NOT #FF9F1C)
BEAK_LT = hx("#FFCC55")
BEAK_MD = hx("#F2B233")
BEAK_DK = hx("#C7891E")

# PCB green
PCB_LT = hx("#62C46E")
PCB_MD = hx("#308252")
PCB_DK = hx("#246440")

# Red tie & hearts
TIE_HI = hx("#E05245")
TIE_MD = hx("#C0392B")
TIE_DK = hx("#8E251B")

# Soft pink (screen-sus, safe from #FF2E88)
PINK_HI = hx("#FFD4DF")
PINK_MD = hx("#F6B8C8")
PINK_DK = hx("#DF93A8")

# Coffee stain ramp
COF_LT = hx("#9E6840")
COF_MD = COFFEE                           # #7A4E2D
COF_DK = hx("#57351D")
COF_DP = hx("#3E2413")

# Blue lanyard / plug / fan
BLUE_HI = SHOT                            # #A8F0FF
BLUE_MD = FIREWALL                        # #4DA3FF
BLUE_DK = hx("#2B6CB0")
BLUE_DP = hx("#1E4B7A")

# Teal hat
TEAL_HI = hx("#7CF5DF")
TEAL_MD = POSSESSED                       # #2DE2C4
TEAL_DK = hx("#1CA390")


class Canvas:
    """Crisp pixel-grid RGBA drawing surface."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.img = Image.new("RGBA", (w, h), CLEAR)
        self.px = self.img.load()

    def p(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[x, y]
        return CLEAR

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p(x, y, c)

    def hline(self, x0, x1, y, c):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.p(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.p(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.p(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def outline(self, col=INK, diag=False, ignore_alpha_below=200):
        """Add a 1px outline around all solid pixels into transparent neighbors."""
        coords = []
        nbrs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diag:
            nbrs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        for y in range(self.h):
            for x in range(self.w):
                if self.px[x, y][3] < ignore_alpha_below:
                    for dx, dy in nbrs:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.w and 0 <= ny < self.h:
                            if self.px[nx, ny][3] >= ignore_alpha_below:
                                coords.append((x, y))
                                break
        for x, y in coords:
            if self.px[x, y][3] == 0:
                self.px[x, y] = col

    def floor_shadow(self, x0, x1, y0, rows=2, col=SHADOW):
        """Draw a 1-2 row dithered dark floor shadow underneath an object."""
        for r in range(rows):
            y = y0 + r
            inset = r
            for x in range(x0 + inset, x1 - inset + 1):
                if self.get(x, y)[3] == 0:
                    # Dither outer ends and bottom row edges
                    if r == 0 and (x == x0 or x == x1):
                        if (x + y) % 2 == 0:
                            self.p(x, y, col)
                    elif r == rows - 1 and rows > 1:
                        if x in (x0 + inset, x1 - inset):
                            if (x + y) % 2 == 0:
                                self.p(x, y, col)
                        else:
                            self.p(x, y, col)
                    else:
                        self.p(x, y, col)

    def copy(self):
        c = Canvas(self.w, self.h)
        c.img = self.img.copy()
        c.px = c.img.load()
        return c

    def paste_over(self, other, ox=0, oy=0):
        for y in range(other.h):
            for x in range(other.w):
                col = other.px[x, y]
                if col[3] > 0:
                    self.p(ox + x, oy + y, col)


def add_halo(img, halo_color=FLUOR_HALO):
    """Return a copy of img with a 1px pale halo around solid opaque pixels."""
    w, h = img.size
    out = img.copy()
    src = img.load()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] == 255:
                        dst[x, y] = halo_color
                        break
    return out


# ============================================================================
# A. EXPLODING COMPUTERS & FX
# ============================================================================

def make_crt():
    """1a. props/crt.png 22x26: chunky beige CRT monitor on a small grey AV trolley."""
    c = Canvas(22, 26)
    # Chunky deep CRT top hood (trapezoidal depth, y=1..2)
    c.hline(4, 17, 1, BEIGE_HI)
    c.hline(3, 18, 2, BEIGE_LT)
    c.p(3, 2, BEIGE_HI)
    c.p(18, 2, BEIGE_MD)
    # Subtle top cooling vents on right half
    for x in (13, 15):
        c.p(x, 2, BEIGE_DK)

    # Front CRT chunky bezel (x=2..19, y=3..13)
    c.rect(2, 3, 19, 13, BEIGE_MD)
    c.hline(2, 18, 3, BEIGE_HI)
    c.vline(2, 3, 12, BEIGE_LT)
    c.vline(19, 4, 13, BEIGE_DK)
    c.hline(3, 19, 13, BEIGE_DK)
    c.p(19, 13, BEIGE_DP)
    # Inner recessed frame around glass (y=4..11)
    c.hline(4, 17, 4, BEIGE_DP)
    c.vline(4, 4, 11, BEIGE_DK)
    c.hline(4, 17, 11, BEIGE_HI)
    c.vline(17, 4, 11, BEIGE_LT)

    # Dark grey-blue CRT glass screen (x=5..16, y=5..10 — 12x6 chunky curved screen)
    c.rect(5, 5, 16, 10, GLASS_MD)
    c.hline(5, 16, 5, GLASS_DK)
    c.vline(5, 5, 10, GLASS_DK)
    c.hline(5, 16, 10, GLASS_DP)
    c.vline(16, 5, 10, GLASS_DP)
    # Curved CRT inner corner darkening
    for gx, gy in ((5, 5), (16, 5), (5, 10), (16, 10)):
        c.p(gx, gy, NIGHT)
    # Crisp diagonal glass reflection
    for i in range(4):
        c.p(7 + i, 5 + i, GLASS_GL)
        c.p(8 + i, 5 + i, SHOT if i < 2 else GLASS_GL)
    c.p(12, 6, GLASS_GL)
    c.p(13, 7, GLASS_LT)

    # Lower bezel details: tiny dial + green power LED
    c.p(14, 12, BEIGE_DP)
    c.p(16, 12, UPTIME)
    c.p(5, 12, BEIGE_DK)
    c.p(6, 12, BEIGE_DK)

    # Swivel neck stand
    c.rect(8, 14, 13, 14, BEIGE_DK)
    c.p(8, 14, BEIGE_MD)
    c.p(13, 14, BEIGE_DP)

    # Small grey AV trolley (x=4..17, y=15..23)
    c.hline(4, 17, 15, MET_LT)
    c.p(4, 15, MET_HI)
    c.p(17, 15, MET_MD)
    c.hline(4, 17, 16, MET_DK)
    c.hline(4, 17, 17, MET_DP)
    # Open trolley middle cavity
    c.rect(5, 18, 16, 19, NIGHT)
    c.vline(4, 18, 19, MET_MD)
    c.vline(5, 18, 19, MET_DK)
    c.vline(16, 18, 19, MET_DK)
    c.vline(17, 18, 19, MET_DP)
    # Lower trolley shelf
    c.hline(4, 17, 20, MET_MD)
    c.p(4, 20, MET_LT)
    c.hline(4, 17, 21, MET_DP)
    # Two caster wheels (left x=5..6, right x=15..16)
    c.rect(5, 22, 6, 23, NIGHT)
    c.p(5, 22, MET_LT)
    c.rect(15, 22, 16, 23, NIGHT)
    c.p(15, 22, MET_LT)

    c.outline(INK)
    c.hline(7, 14, 22, INK)
    c.floor_shadow(4, 17, 24, rows=2)
    return c.img


def make_crt_broken():
    """1b. props/crt-broken.png 22x16: trolley with cracked tipped CRT, glass shards, smoke, 2 cyan sparks."""
    c = Canvas(22, 16)

    # Trolley base at bottom (y=7..14)
    c.hline(4, 17, 7, MET_LT)
    c.hline(4, 17, 8, MET_DK)
    c.hline(4, 17, 9, MET_DP)
    c.rect(5, 10, 16, 10, NIGHT)
    c.p(4, 10, MET_MD)
    c.p(17, 10, MET_DP)
    c.hline(4, 17, 11, MET_MD)
    # Two wheels
    c.rect(5, 12, 6, 13, NIGHT)
    c.p(5, 12, MET_LT)
    c.rect(15, 12, 16, 13, NIGHT)
    c.p(15, 12, MET_LT)

    # Tipped, cracked beige CRT slumped sideways across the trolley (y=1..7)
    # Tilted beige outer casing (taller on left, slumped right)
    c.rect(2, 2, 11, 7, BEIGE_MD)
    c.hline(3, 10, 1, BEIGE_HI)
    c.hline(2, 11, 2, BEIGE_LT)
    c.vline(2, 2, 6, BEIGE_HI)
    c.hline(3, 15, 7, BEIGE_DK)
    # Cracked dark imploded tube interior
    c.rect(4, 3, 12, 6, NIGHT)
    c.rect(5, 3, 10, 5, GLASS_DP)
    # Jagged cracked bezel pieces tipping right
    c.p(11, 2, BEIGE_LT)
    c.p(12, 3, BEIGE_MD)
    c.p(13, 3, BEIGE_HI)
    c.p(14, 4, BEIGE_MD)
    c.p(15, 5, BEIGE_DK)
    c.p(16, 6, BEIGE_DP)
    c.p(13, 6, BEIGE_DK)
    # Glass shards sticking out of cracked screen
    c.p(5, 4, GLASS_GL)
    c.p(6, 3, SHOT)
    c.p(8, 5, GLASS_GL)
    c.p(11, 4, SHOT)

    c.outline(INK)
    c.hline(7, 14, 12, INK)

    # Curled grey smoke wisp rising from cracked tube (y=0..4)
    c.p(9, 3, MET_DK)
    c.p(10, 2, MET_MD)
    c.p(11, 1, MET_LT)
    c.p(12, 1, MET_MD)
    c.p(13, 0, MET_LT)
    c.p(14, 0, hx("#8C93A3", 170))

    # Two bright cyan sparks (crisp + shapes)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        c.p(18 + dx, 4 + dy, CYAN)
    c.p(18, 4, WHITE)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        c.p(7 + dx, 5 + dy, CYAN)
    c.p(7, 5, WHITE)

    # Scattered glass shards on floor near wheels
    c.p(1, 13, SHOT)
    c.p(2, 13, PAPER)
    c.p(2, 14, GLASS_GL)
    c.p(19, 12, PAPER)
    c.p(20, 13, SHOT)
    c.p(10, 8, SHOT)
    c.p(11, 8, PAPER)

    c.floor_shadow(4, 17, 14, rows=2)
    return c.img


def make_tower():
    """2a. props/tower.png 18x28: beige 90s desktop tower PC with floppy slot, green LED, leaning keyboard."""
    c = Canvas(18, 28)

    # Top face (3/4 perspective depth, x=4..15, y=2..4)
    c.rect(5, 2, 15, 3, BEIGE_HI)
    c.hline(4, 15, 4, BEIGE_LT)
    c.p(15, 3, BEIGE_LT)
    c.p(15, 4, BEIGE_MD)

    # Front beige face (x=4..12, y=5..24)
    c.rect(4, 5, 12, 24, BEIGE_LT)
    c.vline(4, 5, 24, BEIGE_HI)
    c.vline(12, 5, 24, BEIGE_MD)
    c.hline(4, 12, 24, BEIGE_DK)

    # Right shaded side panel (x=13..15, y=4..24)
    c.rect(13, 5, 15, 24, BEIGE_MD)
    c.vline(15, 4, 24, BEIGE_DK)
    c.hline(13, 15, 24, BEIGE_DP)
    # Side ventilation slots
    for y in (8, 10, 12):
        c.p(14, y, BEIGE_DK)

    # 5.25" drive bay seam
    c.hline(5, 11, 6, BEIGE_MD)
    c.hline(5, 11, 8, BEIGE_DK)
    c.p(10, 7, BEIGE_DK)  # tiny eject button

    # 3.5" floppy slot (dark horizontal slit + eject button)
    c.hline(5, 11, 10, BEIGE_MD)
    c.hline(6, 10, 11, NIGHT)
    c.p(8, 12, NIGHT)  # floppy notch
    c.p(10, 12, BEIGE_DK)

    # Power button & bright green power LED
    c.rect(5, 14, 6, 15, BEIGE_MD)
    c.p(5, 14, BEIGE_HI)
    c.p(6, 15, BEIGE_DP)
    c.p(10, 14, UPTIME)
    c.p(11, 14, PCB_DK)
    c.p(8, 14, BEIGE_DK)  # reset dot

    # Lower front intake grille louvers (y=17..22)
    for y in (17, 19, 21):
        c.hline(6, 11, y, BEIGE_DK)
        c.hline(6, 11, y + 1, BEIGE_MD)

    # Tower rubber feet
    c.rect(5, 25, 6, 25, NIGHT)
    c.rect(11, 25, 12, 25, NIGHT)
    c.p(14, 25, NIGHT)

    # Small keyboard leaning against the lower-left side of tower (x=1..6, y=18..25)
    # Outline it cleanly against the tower too
    c.rect(1, 19, 5, 25, BEIGE_MD)
    c.vline(1, 19, 24, BEIGE_HI)
    c.hline(1, 5, 19, BEIGE_HI)
    c.vline(5, 19, 25, BEIGE_DP)
    c.hline(2, 5, 25, BEIGE_DK)
    # Tiny pixel keycaps on leaning keyboard
    for ky in (20, 22, 24):
        c.p(2, ky, BEIGE_HI)
        c.p(3, ky, MET_DK)
        c.p(4, ky, BEIGE_HI)
    for ky in (21, 23):
        c.p(2, ky, MET_DK)
        c.p(3, ky, BEIGE_HI)
        c.p(4, ky, MET_DK)
    # Crisp dark separation edge between leaning keyboard and tower front
    c.vline(6, 19, 25, INK)
    c.hline(1, 5, 18, INK)

    c.outline(INK)
    c.floor_shadow(1, 16, 26, rows=2)
    return c.img


def make_tower_broken():
    """2b. props/tower-broken.png 18x14: split open tower, bent green PCB with gold dots, sparks, smoke."""
    c = Canvas(18, 14)

    # Split-open beige tower halves buckled open on the floor (y=5..11)
    # Left half casing
    c.rect(2, 5, 6, 11, BEIGE_LT)
    c.hline(2, 6, 5, BEIGE_HI)
    c.vline(2, 5, 11, BEIGE_HI)
    c.hline(2, 6, 11, BEIGE_DK)
    c.hline(3, 5, 7, NIGHT)  # broken floppy slit
    c.p(5, 9, UPTIME_OFF)
    # Dark interior split cavity
    c.rect(7, 5, 12, 11, NIGHT)
    c.rect(8, 7, 11, 10, GLASS_DP)
    # Right half casing splayed open
    c.rect(12, 6, 16, 11, BEIGE_MD)
    c.hline(12, 16, 6, BEIGE_LT)
    c.vline(16, 6, 11, BEIGE_DK)
    c.hline(12, 16, 11, BEIGE_DP)

    # Bent green circuit board sticking diagonally out of the split (x=8..15, y=2..8)
    for step in range(6):
        bx = 8 + step // 2
        by = 8 - step
        c.p(bx, by, PCB_MD)
        c.p(bx + 1, by, PCB_LT if step % 2 == 0 else PCB_MD)
        c.p(bx + 2, by, PCB_DK)
    # Bent upper flap of PCB angling right
    c.rect(11, 2, 14, 5, PCB_MD)
    c.hline(11, 14, 2, PCB_LT)
    c.vline(14, 2, 5, PCB_DK)
    # Bright gold contact dots on the green PCB
    c.p(12, 3, YEL_HI)
    c.p(13, 4, YEL_MD)
    c.p(10, 6, YEL_HI)
    c.p(11, 7, YEL_MD)
    c.p(9, 8, YEL_MD)
    # Tiny dark IC chip on PCB
    c.p(13, 3, NIGHT)

    c.outline(INK)

    # Smoke wisp rising on the left (y=0..4)
    c.p(6, 4, MET_DK)
    c.p(5, 3, MET_MD)
    c.p(6, 2, MET_LT)
    c.p(5, 1, MET_MD)
    c.p(6, 0, MET_LT)
    c.p(7, 0, hx("#8C93A3", 170))

    # Bright cyan sparks
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        c.p(15 + dx, 2 + dy, CYAN)
    c.p(15, 2, WHITE)
    c.p(8, 3, CYAN)
    c.p(7, 3, WHITE)
    c.p(2, 4, CYAN)

    c.floor_shadow(2, 16, 12, rows=2)
    return c.img


def make_screens():
    """3. props/screen-sus.png & props/screen-hidden.png (20x26), exact trolley/bezel from screen.png."""
    ref = Image.open(ROGUELITE / "props/screen.png").convert("RGBA")

    # 3a. screen-sus.png: soft pink wallpaper, three small red hearts, solid black horizontal censor bar
    sus = ref.copy()
    px = sus.load()
    # Screen interior is exactly x=4..15 (12px), y=3..9 (7px)
    for y in range(3, 10):
        for x in range(4, 16):
            if y == 3:
                px[x, y] = PINK_HI
            elif y == 9:
                px[x, y] = PINK_DK
            else:
                px[x, y] = PINK_MD

    # Three crisp small 3x3 red hearts across upper area (y=3..5) with high contrast against pastel pink
    def draw_heart(ox, oy):
        pts = [(0, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2)]
        for dx, dy in pts:
            col = ALERT if dy == 0 else TIE_MD
            px[ox + dx, oy + dy] = col

    draw_heart(4, 3)
    draw_heart(8, 3)
    draw_heart(12, 3)

    # Solid black horizontal "censor" bar floating across the middle (y=6..7, x=5..14, leaving pink margin on all sides!)
    for y in (6, 7):
        for x in range(5, 15):
            px[x, y] = INK

    # 3b. screen-hidden.png: innocent spreadsheet (white, light-grey grid, a few green cells)
    hid = ref.copy()
    hpx = hid.load()
    for y in range(3, 10):
        for x in range(4, 16):
            hpx[x, y] = PAPER
    # Header row background (y=3)
    for x in range(4, 16):
        hpx[x, 3] = MET_HI
    # Crisp light-grey gridlines
    for y in (4, 6, 8):
        for x in range(4, 16):
            hpx[x, y] = MET_LT
    for x in (7, 11):
        for y in range(3, 10):
            hpx[x, y] = MET_LT
    # A few green cells (spreadsheet KPIs)
    green_cells = [
        (4, 5, 6, 5, UPTIME),
        (8, 5, 10, 5, PCB_LT),
        (12, 7, 15, 7, UPTIME),
        (8, 9, 10, 9, PCB_LT),
        (12, 9, 15, 9, UPTIME),
    ]
    for x0, y0, x1, y1, col in green_cells:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                hpx[x, y] = col

    return sus, hid


def make_boom_frames():
    """4. fx/boom-0.png .. fx/boom-5.png (48x48 each), hard pixel edges, no outline."""
    frames = []
    cx, cy = 24, 24

    def fill_blob(c, x0, y0, r, col, dither=False, dither_mod=2, phase=0):
        r2 = r * r
        for y in range(max(0, int(y0 - r - 1)), min(c.h, int(y0 + r + 2))):
            for x in range(max(0, int(x0 - r - 1)), min(c.w, int(x0 + r + 2))):
                if (x - x0) ** 2 + (y - y0) ** 2 <= r2:
                    if not dither or ((x + y + phase) % dither_mod == 0):
                        c.p(x, y, col)

    # Frame 0: small white-hot flash core
    c0 = Canvas(48, 48)
    fill_blob(c0, cx, cy, 5.2, FLUOR)
    fill_blob(c0, cx, cy, 3.6, WHITE)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(5, 10):
            c0.p(cx + dx * k, cy + dy * k, FLUOR if k < 8 else CYAN)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        for k in range(4, 7):
            c0.p(cx + dx * k, cy + dy * k, SHOT if k < 6 else CYAN)
    c0.p(cx, cy, WHITE)
    frames.append(c0.img)

    # Frame 1: bright burst with yellow-white center (#E8F5C8, #FFFFFF), cyan (#00E5FF) electric arcs
    c1 = Canvas(48, 48)
    for ang, dist, rad in [(15, 7, 5.2), (88, 6, 4.8), (160, 7, 5.4), (230, 6, 5.0), (300, 7, 5.2)]:
        ax = cx + math.cos(math.radians(ang)) * dist
        ay = cy + math.sin(math.radians(ang)) * dist
        fill_blob(c1, ax, ay, rad, CYAN)
    fill_blob(c1, cx, cy, 10.2, SHOT)
    fill_blob(c1, cx, cy, 8.0, FLUOR)
    fill_blob(c1, cx, cy, 5.2, WHITE)
    arc_paths = [
        [(24, 14), (22, 10), (25, 7), (23, 3)],
        [(33, 20), (37, 17), (40, 19), (44, 15)],
        [(32, 31), (36, 34), (35, 38), (39, 42)],
        [(16, 32), (12, 35), (13, 39), (9, 42)],
        [(14, 21), (9, 19), (7, 22), (3, 19)],
        [(29, 14), (33, 10), (38, 8)],
    ]
    for pts in arc_paths:
        for i in range(len(pts) - 1):
            c1.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], CYAN)
        c1.p(pts[1][0], pts[1][1], WHITE)
    frames.append(c1.img)

    # Frame 2: biggest burst — asymmetric punchy hard pixel bands (white, pale yellow, light cyan, violet #6B3FD8)
    # plus flying keyboard keys and screen shards
    c2 = Canvas(48, 48)
    puffs = [
        (0, 0, 15.0),
        (-10, -7, 9.5), (11, -8, 8.2), (12, 5, 10.2),
        (-11, 8, 8.6), (2, -12, 7.8), (-3, 12, 9.0),
        (-13, -1, 7.2), (13, -3, 6.8), (6, 11, 6.5),
    ]
    for dx, dy, r in puffs:
        fill_blob(c2, cx + dx, cy + dy, r + 1.8, VOID)
    # Jagged violet burst tips
    for tx, ty in [(8, 8), (39, 9), (41, 33), (8, 38), (25, 4), (19, 42)]:
        fill_blob(c2, tx, ty, 3.0, VOID)
    for dx, dy, r in puffs:
        fill_blob(c2, cx + dx * 0.84, cy + dy * 0.84, r - 0.6, CYAN)
    for dx, dy, r in puffs:
        fill_blob(c2, cx + dx * 0.68, cy + dy * 0.68, r - 2.4, SHOT)
    for dx, dy, r in puffs:
        fill_blob(c2, cx + dx * 0.48, cy + dy * 0.48, r - 4.0, FLUOR)
    fill_blob(c2, cx - 1, cy - 1, 8.2, WHITE)
    fill_blob(c2, cx - 5, cy - 4, 4.8, WHITE)
    fill_blob(c2, cx + 5, cy + 2, 4.5, WHITE)

    # Flying keyboard keys (2x2 beige squares with dark corner) & screen shards
    keys = [(4, 6), (40, 7), (42, 35), (5, 40), (21, 2), (35, 43), (2, 23)]
    for kx, ky in keys:
        c2.rect(kx, ky, kx + 1, ky + 1, BEIGE_HI)
        c2.p(kx + 1, ky + 1, BEIGE_DK)
    shards = [(11, 3), (36, 13), (44, 21), (3, 29), (14, 43), (30, 41)]
    for sx, sy in shards:
        c2.p(sx, sy, WHITE)
        c2.p(sx + 1, sy, SHOT)
        c2.p(sx, sy + 1, CYAN)
    frames.append(c2.img)

    # Frame 3: organic asymmetric breakup into billowing clouds + flying sparks & keys
    c3 = Canvas(48, 48)
    clouds3 = [
        # Top-left big cloud cluster
        (-10, -8, 8.2), (-5, -12, 6.2), (-14, -3, 5.5),
        # Top-right cloud cluster
        (10, -10, 7.6), (14, -4, 6.0), (5, -14, 4.8),
        # Bottom-right big cloud cluster
        (11, 8, 8.4), (5, 13, 6.2), (15, 3, 5.4),
        # Bottom-left cloud cluster
        (-9, 10, 7.8), (-14, 5, 5.6), (-3, 14, 5.0),
    ]
    for dx, dy, r in clouds3:
        fill_blob(c3, cx + dx, cy + dy, r, VOID)
    for dx, dy, r in clouds3:
        fill_blob(c3, cx + dx * 0.94 - 0.6, cy + dy * 0.94 - 0.6, r - 1.6, CARPET)
    # Hot bright pockets inside inner edges of clouds
    hot3 = [
        (-8, -7, 4.6, SHOT), (8, -8, 4.2, FLUOR),
        (9, 7, 4.8, SHOT), (-8, 8, 4.2, FLUOR),
        (12, 2, 3.2, SHOT), (-11, 2, 3.0, FLUOR),
    ]
    for dx, dy, r, col in hot3:
        fill_blob(c3, cx + dx, cy + dy, r, col)
    # Flying sparks & keys near edges
    for sx, sy in [(4, 4), (43, 5), (44, 29), (39, 43), (5, 42), (2, 17), (26, 2), (18, 45)]:
        c3.p(sx, sy, WHITE)
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c3.p(sx + ox, sy + oy, CYAN)
    for kx, ky in [(3, 11), (42, 15), (33, 44), (11, 44)]:
        c3.rect(kx, ky, kx + 1, ky + 1, BEIGE_LT)
        c3.p(kx + 1, ky + 1, BEIGE_DK)
    frames.append(c3.img)

    # Frame 4: irregular billowing grey-violet smoke clouds drifting outward + few sparks
    c4 = Canvas(48, 48)
    smoke_vio = hx("#4A3E6B")
    smoke_mid = CARPET
    smoke_lt = WALL
    clouds4 = [
        # Asymmetric billowing clusters (varied sizes, overlapping organically)
        (-12, -9, 7.8), (-7, -14, 5.5), (-16, -4, 4.8),
        (11, -11, 7.2), (16, -5, 5.2),
        (13, 9, 8.0), (7, 14, 5.8), (17, 4, 4.6),
        (-11, 11, 7.2), (-16, 6, 4.8), (-4, 15, 4.4),
    ]
    for dx, dy, r in clouds4:
        fill_blob(c4, cx + dx, cy + dy, r, smoke_vio)
    for dx, dy, r in clouds4:
        fill_blob(c4, cx + dx - 1, cy + dy - 1, r - 1.5, smoke_mid)
    for dx, dy, r in clouds4:
        fill_blob(c4, cx + dx - 2, cy + dy - 2, r - 3.0, smoke_lt, dither=True)
    # Lingering sparks
    for sx, sy in [(5, 5), (41, 9), (40, 39), (7, 38), (24, 4)]:
        c4.p(sx, sy, WHITE)
        c4.p(sx + 1, sy, CYAN)
        c4.p(sx, sy + 1, FLUOR)
    frames.append(c4.img)

    # Frame 5: thin dithered wispy smoke almost gone
    c5 = Canvas(48, 48)
    smoke_faint = hx("#56607A", 185)
    smoke_hi = hx("#8C93A3", 155)
    clouds5 = [
        (-13, -11, 6.2), (-8, -16, 4.2),
        (12, -13, 5.6), (17, -7, 3.8),
        (14, 11, 6.0), (8, 16, 4.0),
        (-12, 13, 5.5), (-17, 7, 3.6),
    ]
    for i, (dx, dy, r) in enumerate(clouds5):
        fill_blob(c5, cx + dx, cy + dy, r, smoke_faint, dither=True, dither_mod=2, phase=i % 2)
        fill_blob(c5, cx + dx - 1, cy + dy - 1, r - 2.0, smoke_hi, dither=True, dither_mod=3, phase=i)
    frames.append(c5.img)

    return frames


def make_scorch():
    """5. fx/scorch.png 32x16: dark scorch mark on carpet (dithered ink oval ~60% alpha, darker cracks)."""
    c = Canvas(32, 16)
    cx, cy = 15.5, 7.5
    scorch_main = hx(PAL_HEX["ink"], 153)   # 60% alpha
    scorch_edge = hx(PAL_HEX["ink"], 115)
    scorch_crack = hx(PAL_HEX["ink"], 220)

    for y in range(16):
        for x in range(32):
            nx = (x - cx) / 14.5
            ny = (y - cy) / 6.8
            d = math.sqrt(nx * nx + ny * ny)
            # Slight deterministic organic bumpiness
            ang = math.atan2(ny, nx)
            bump = 0.08 * math.sin(ang * 5.0) + 0.05 * math.cos(ang * 3.0)
            r = d + bump
            if r <= 0.72:
                c.p(x, y, scorch_main)
            elif r <= 0.96:
                if (x + y) % 2 == 0:
                    c.p(x, y, scorch_main)
                elif r <= 0.84:
                    c.p(x, y, scorch_edge)
            elif r <= 1.08:
                if (x % 2 == 0) and (y % 2 == 0):
                    c.p(x, y, scorch_edge)

    # Darker radial cracks/char streaks from center
    cracks = [
        [(15, 7), (12, 6), (8, 5), (5, 6)],
        [(16, 7), (20, 6), (24, 5), (27, 6)],
        [(15, 8), (12, 9), (9, 11)],
        [(16, 8), (20, 9), (23, 11)],
        [(16, 7), (17, 4), (19, 3)],
        [(15, 8), (14, 11), (13, 12)],
    ]
    for pts in cracks:
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], scorch_crack)
    c.rect(14, 7, 17, 8, scorch_crack)
    return c.img


def make_spark():
    """6. fx/spark.png 3x3: single bright spark (white centre, cyan edge)."""
    c = Canvas(3, 3)
    c.p(1, 0, CYAN)
    c.p(0, 1, CYAN)
    c.p(2, 1, CYAN)
    c.p(1, 2, CYAN)
    c.p(1, 1, WHITE)
    return c.img


# ============================================================================
# B. NOTES AND WHITEBOARDS
# ============================================================================

def make_whiteboards():
    """7. props/whiteboard.png & whiteboard-lit.png (34x22)."""
    c = Canvas(34, 22)

    # Aluminium frame (x=2..31, y=2..17) — leaves 1px for ink (1..32, 1..18) and 1px for lit halo (0..33, 0..21)
    c.rect(2, 2, 31, 17, MET_MD)
    c.hline(2, 31, 2, MET_HI)
    c.vline(2, 2, 17, MET_LT)
    c.hline(2, 31, 17, MET_DK)
    c.vline(31, 2, 17, MET_DK)
    # Corner rivets/joints
    for cx, cy in ((2, 2), (31, 2), (2, 17), (31, 17)):
        c.p(cx, cy, MET_DK)

    # Off-white board surface (x=3..30, y=3..16)
    c.rect(3, 3, 30, 16, PAPER)
    # Subtle top-left inner frame shadow
    c.hline(3, 30, 3, FR_LT)
    c.vline(3, 3, 16, FR_LT)

    # Faded marker scribble LINES (blue, red, black wavy lines + little box diagram, NO letters!)
    blue_faded = hx("#6CA8E0")
    red_faded = hx("#DC767A")
    blk_faded = hx("#6E747C")

    # Left side wavy scribble lines
    # Blue wavy line
    for i, dy in enumerate([0, 0, -1, 0, 1, 0, 0, -1, 0, 1, 0]):
        c.p(5 + i, 5 + dy, blue_faded)
    # Black wavy line
    for i, dy in enumerate([0, 1, 0, 0, -1, 0, 0, 1, 0]):
        c.p(5 + i, 8 + dy, blk_faded)
    # Red wavy scribble + underline
    for i, dy in enumerate([0, -1, 0, 1, 0, -1, 0, 0]):
        c.p(6 + i, 11 + dy, red_faded)
    c.hline(5, 13, 14, blk_faded)

    # Right side: little box diagram (two boxes connected by line/arrow + scribble under)
    # Box 1 (x=18..21, y=5..8)
    c.hline(18, 21, 5, blue_faded)
    c.hline(18, 21, 8, blue_faded)
    c.vline(18, 5, 8, blue_faded)
    c.vline(21, 5, 8, blue_faded)
    # Connector line (x=22..24, y=7)
    c.hline(22, 24, 7, red_faded)
    # Box 2 (x=25..28, y=6..9)
    c.hline(25, 28, 6, blk_faded)
    c.hline(25, 28, 9, blk_faded)
    c.vline(25, 6, 9, blk_faded)
    c.vline(28, 6, 9, blk_faded)
    # Connector down to lower scribble
    c.vline(20, 9, 11, red_faded)
    c.hline(20, 26, 12, blue_faded)
    c.hline(18, 25, 14, blk_faded)

    # Marker tray at bottom (x=7..26, y=18..19)
    c.hline(7, 26, 18, MET_LT)
    c.hline(7, 26, 19, MET_DK)
    c.p(7, 18, MET_HI)
    c.p(26, 19, MET_DP)
    # Two markers sitting on tray: blue marker & red marker + dark eraser
    c.hline(9, 11, 18, WHITE)
    c.p(12, 18, FIREWALL)
    c.hline(15, 17, 18, WHITE)
    c.p(18, 18, ALERT)
    c.hline(22, 24, 18, SLATE)

    c.outline(INK)
    # Keep tray cleanly separated from board frame
    c.hline(7, 26, 17, MET_DK)

    wb = c.img
    wb_lit = add_halo(wb, FLUOR_HALO)
    return wb, wb_lit


def make_fridges():
    """8. props/fridge.png & fridge-lit.png (22x36)."""
    def build_fridge(lit=False):
        c = Canvas(22, 36)

        # Top surface (3/4 depth, x=4..17, y=2..4)
        c.rect(4, 2, 17, 3, FR_HI)
        c.hline(4, 17, 4, FR_LT)
        c.p(17, 2, FR_LT)
        c.p(17, 3, FR_MD)
        c.p(17, 4, FR_DK)

        # Front door body (x=4..15, y=5..31)
        c.rect(4, 5, 15, 31, FR_LT)
        c.vline(4, 5, 31, FR_HI)
        c.hline(4, 15, 5, FR_HI)
        c.vline(15, 5, 31, FR_MD)
        c.hline(4, 15, 31, FR_DK)

        # Shaded right side panel (x=16..17, y=5..31)
        c.rect(16, 5, 17, 31, FR_DK)
        c.vline(17, 5, 31, FR_SH)
        c.hline(16, 17, 31, MET_DP)

        # Door split seam between upper freezer (y=5..14) and lower fridge (y=16..31)
        c.hline(4, 15, 14, FR_MD)
        c.hline(4, 17, 15, MET_DP)
        c.hline(4, 15, 16, FR_HI)

        # Chrome handles on left side (upper y=8..12, lower y=18..25)
        for hy0, hy1 in ((8, 12), (18, 25)):
            c.vline(5, hy0, hy1, WHITE)
            c.p(5, hy1, MET_LT)
            c.vline(6, hy0 + 1, hy1, FR_SH)  # subtle handle shadow

        # Colourful magnets on upper & lower door (red, blue, teal, green)
        # Upper door: tiny white slip held by red magnet + teal & blue magnets
        c.rect(9, 7, 11, 10, PAPER)
        c.p(10, 7, ALERT)
        c.p(13, 8, FIREWALL)
        c.p(13, 11, POSSESSED)
        # Lower door: green magnet
        c.p(13, 27, UPTIME)
        c.p(8, 28, ALERT)

        # Yellow sticky note stuck on the lower door (x=8..13, y=18..24) — 6x7 so 3 grey lines are crisp!
        if lit:
            # 1-pixel pale fluorescent halo directly around the sticky note on the fridge door
            c.rect(7, 17, 14, 25, FLUOR)
            c.hline(7, 14, 17, YEL_HI)
            c.vline(7, 17, 25, YEL_HI)
            note_top = WHITE
            note_bg = YEL_BRIGHT
            note_sh = YEL_MD
            line_col = MET_DK
        else:
            # Subtle 1px drop shadow beneath sticky note on fridge door
            c.hline(9, 14, 25, FR_DK)
            c.vline(14, 19, 25, FR_DK)
            note_top = YEL_HI
            note_bg = YEL_MD
            note_sh = YEL_DK
            line_col = MET_SH

        c.rect(8, 18, 13, 24, note_bg)
        c.hline(8, 13, 18, note_top)
        # Slightly curled bottom-right corner
        c.p(13, 24, FR_MD if not lit else FLUOR)
        c.p(12, 24, note_sh)
        c.p(13, 23, note_sh)
        # Three thin grey scribble lines (no letters!)
        c.hline(9, 12, 19, line_col)
        c.hline(9, 12, 21, line_col)
        c.hline(9, 11, 23, line_col)

        # Fridge base kickplate & feet (y=32..33)
        c.rect(4, 32, 17, 32, MET_DP)
        c.rect(5, 33, 6, 33, NIGHT)
        c.rect(14, 33, 16, 33, NIGHT)

        c.outline(INK)
        c.floor_shadow(4, 17, 34, rows=2)
        return c.img

    return build_fridge(False), build_fridge(True)


def make_postits():
    """9. props/postit.png & postit-lit.png (8x8): yellow sticky note on floor, curled corner, 3 grey lines."""
    # Unlit: 6x6 yellow note (x=1..6, y=1..6) with 1px ink outline (x=0..7, y=0..7)
    # Lit: brighter yellow note (x=1..6, y=1..6) with 1px pale halo around it (x=0..7, y=0..7)
    def build_postit(lit=False):
        c = Canvas(8, 8)
        top_c = WHITE if lit else YEL_HI
        bg_c = YEL_BRIGHT if lit else YEL_MD
        sh_c = YEL_MD if lit else YEL_DK
        ln_c = MET_DK if lit else MET_SH

        c.rect(1, 1, 6, 6, bg_c)
        c.hline(1, 6, 1, top_c)
        c.vline(1, 1, 6, top_c)
        # Three separated thin grey lines (y=2, 4, 6)
        c.hline(2, 5, 2, ln_c)
        c.hline(2, 5, 4, ln_c)
        c.hline(2, 3, 6, ln_c)
        # Curled bottom-right corner
        c.p(6, 6, CLEAR)
        c.p(5, 6, sh_c)
        c.p(6, 5, sh_c)
        c.p(5, 5, YEL_HI if lit else YEL_HI)  # underside curl highlight

        if lit:
            c.outline(FLUOR_HALO)
            c.p(6, 6, FLUOR_HALO)
        else:
            c.outline(INK)
            c.p(6, 6, INK)
            # Keep corners slightly rounded
            for cx, cy in ((0, 0), (7, 0), (0, 7), (7, 7)):
                c.p(cx, cy, CLEAR)
        if lit:
            for cx, cy in ((0, 0), (7, 0), (0, 7), (7, 7)):
                c.p(cx, cy, CLEAR)
        return c.img

    return build_postit(False), build_postit(True)


# ============================================================================
# C. FAMILIARS (4-frame horizontal strips)
# ============================================================================

def make_fan():
    """10. characters/fan.png: 4 frames of 20x24 (80x24), hovering desk fan buddy with spinning blade."""
    strip = Image.new("RGBA", (80, 24), CLEAR)
    bobs = [0, -1, 0, -1]
    angles_deg = [0, 22.5, 45, 67.5]

    for f in range(4):
        c = Canvas(20, 24)
        bob = bobs[f]
        cx, cy = 10, 9 + bob

        # Round grey fan cage (radius ~6.4)
        for y in range(2, 17):
            for x in range(3, 18):
                dx = x - cx
                dy = y - cy
                d = math.sqrt(dx * dx + dy * dy)
                if d <= 6.4:
                    if d >= 5.2:
                        # Metallic outer ring, lit top-left
                        if dx + dy < -2:
                            c.p(x, y, MET_HI)
                        elif dx + dy < 3:
                            c.p(x, y, MET_MD)
                        else:
                            c.p(x, y, MET_SH)
                    else:
                        # Dark fan cavity inside cage
                        c.p(x, y, GLASS_DP if dx + dy < 2 else NIGHT)

        # Spinning light-blue 4-blade propeller (rotates cleanly across all 4 frames)
        base_ang = angles_deg[f]
        for b in range(4):
            ang = math.radians(base_ang + b * 90)
            # Trail/motion blur pixel slightly behind blade
            tang = math.radians(base_ang + b * 90 - 18)
            for r in (3.0, 4.2):
                tx = int(round(cx + math.cos(tang) * r))
                ty = int(round(cy + math.sin(tang) * r))
                c.p(tx, ty, BLUE_DK)
            # Crisp main light-blue blade
            for r in (2.5, 3.5, 4.5, 4.9):
                bx = int(round(cx + math.cos(ang) * r))
                by = int(round(cy + math.sin(ang) * r))
                c.p(bx, by, BLUE_HI if r > 3.2 else BLUE_MD)
                # Slightly wider paddle tip
                px_off = int(round(cx + math.cos(ang + 0.25) * r))
                py_off = int(round(cy + math.sin(ang + 0.25) * r))
                if r >= 3.5:
                    c.p(px_off, py_off, BLUE_MD)

        # Subtle front wire grille spokes on outer rim
        c.p(cx, cy - 5, MET_LT)
        c.p(cx, cy + 5, MET_DK)
        c.p(cx - 5, cy, MET_LT)
        c.p(cx + 5, cy, MET_DK)

        # Center hub with crisp dark border and two small determined eyes
        c.rect(cx - 3, cy - 2, cx + 3, cy + 2, INK)
        c.rect(cx - 2, cy - 1, cx + 2, cy + 1, PAPER)
        c.hline(cx - 2, cx + 2, cy - 1, WHITE)
        c.hline(cx - 2, cx + 2, cy + 1, MET_LT)
        # Determined angled brows + crisp dark eyes on clean hub face
        c.p(cx - 2, cy - 1, MET_SH)
        c.p(cx + 2, cy - 1, MET_SH)
        c.p(cx - 1, cy - 1, INK)
        c.p(cx + 1, cy - 1, INK)
        c.p(cx - 1, cy, INK)
        c.p(cx + 1, cy, INK)
        c.p(cx, cy, PAPER)

        # Short stand neck + two distinct tiny feet (with gap between them!)
        sy = 16 + bob
        c.rect(9, sy, 11, sy + 1, MET_MD)
        c.p(9, sy, MET_LT)
        c.p(11, sy + 1, MET_SH)
        # Narrow base bar connecting to two separate tiny feet
        c.hline(7, 13, sy + 2, MET_LT)
        f_off_l = 1 if f == 1 else 0
        f_off_r = 1 if f == 3 else 0
        # Left foot (x=6..8)
        c.rect(6, sy + 3 - f_off_l, 8, sy + 4 - f_off_l, MET_MD)
        c.p(6, sy + 3 - f_off_l, MET_HI)
        c.p(8, sy + 4 - f_off_l, MET_SH)
        # Right foot (x=12..14) — leaves a clean gap at x=9..11!
        c.rect(12, sy + 3 - f_off_r, 14, sy + 4 - f_off_r, MET_MD)
        c.p(12, sy + 3 - f_off_r, MET_LT)
        c.p(14, sy + 4 - f_off_r, MET_SH)

        c.outline(INK)
        # Fixed floor shadow at y=22..23 (slightly narrower when bobbing up)
        sx0 = 6 if bob < 0 else 5
        sx1 = 14 if bob < 0 else 15
        c.floor_shadow(sx0, sx1, 22, rows=2)

        strip.paste(c.img, (f * 20, 0))
    return strip


def make_duck():
    """11. characters/duck.png: 4 frames of 16x18 (64x18), yellow rubber debugging duck."""
    strip = Image.new("RGBA", (64, 18), CLEAR)
    bobs = [0, -1, 0, -1]
    wing_dy = [0, -1, 0, 1]

    for f in range(4):
        c = Canvas(16, 18)
        bob = bobs[f]

        # Rounded head (3/4 front-right view, x=6..11, y=3..7 + bob)
        c.rect(6, 3 + bob, 11, 7 + bob, YEL_MD)
        c.hline(7, 10, 2 + bob, YEL_HI)
        c.hline(6, 9, 3 + bob, YEL_HI)
        c.p(11, 3 + bob, YEL_MD)
        c.vline(11, 4 + bob, 7 + bob, YEL_DK)

        # Plump duck body (x=3..11, y=8..13 + bob)
        c.rect(3, 9 + bob, 11, 13 + bob, YEL_MD)
        c.hline(4, 10, 8 + bob, YEL_MD)
        c.hline(4, 10, 14 + bob, YEL_DK)
        c.hline(3, 11, 13 + bob, YEL_DK)
        # Cute upturned tail on left
        c.p(2, 8 + bob, YEL_HI)
        c.p(3, 8 + bob, YEL_HI)
        c.p(2, 9 + bob, YEL_MD)
        # Top-left body highlight
        c.hline(4, 6, 9 + bob, YEL_HI)
        c.p(4, 10 + bob, YEL_HI)
        # Wing ridge (flutters gently across frames)
        wy = 11 + bob + (1 if wing_dy[f] > 0 else 0)
        wy = min(13 + bob, max(10 + bob, wy))
        c.hline(5, 8, wy - 1, YEL_HI)
        c.hline(5, 8, wy, YEL_DK)
        c.p(9, wy - 1, YEL_DK)

        # Tiny black eyes (both visible in 3/4 view!) + shiny rubber specular dot
        c.p(7, 5 + bob, INK)
        c.p(10, 5 + bob, INK)
        c.p(7, 3 + bob, WHITE)

        # Beak in #F2B233 (NOT player orange #FF9F1C!)
        c.rect(9, 6 + bob, 13, 7 + bob, BEAK_MD)
        c.hline(10, 12, 6 + bob, BEAK_LT)
        c.hline(10, 13, 7 + bob, BEAK_DK)
        c.p(9, 6 + bob, BEAK_MD)

        c.outline(INK)
        # Small grey floor shadow at y=16..17
        sx0 = 4 if bob < 0 else 3
        sx1 = 11 if bob < 0 else 12
        c.floor_shadow(sx0, sx1, 16, rows=2, col=hx("#1E2230", 165))

        strip.paste(c.img, (f * 16, 0))
    return strip


# ============================================================================
# D. WEARABLES (all 96x44 = four 24x44 frames aligned to speler.png)
# ============================================================================

def load_player_frames():
    im = Image.open(ROGUELITE / "characters/speler.png").convert("RGBA")
    return im, [im.crop((f * 24, 0, (f + 1) * 24, 44)) for f in range(4)]


# Frame vertical shift for upper body of speler.png:
# Frame 0: dy=0, Frame 1: dy=0, Frame 2: dy=-1, Frame 3: dy=0
PLAYER_DY = [0, 0, -1, 0]


def make_wear_strip(draw_frame_fn):
    strip = Image.new("RGBA", (96, 44), CLEAR)
    for f in range(4):
        c = Canvas(24, 44)
        draw_frame_fn(c, f, PLAYER_DY[f])
        strip.paste(c.img, (f * 24, 0))
    return strip


def make_tie():
    """12. wear/tie.png: red office tie (#C0392B with darker knot) hanging from collar down shirt."""
    def draw(c, f, dy):
        # Darker collar knot right at throat/collar (x=12..13, y=18..19 + dy)
        c.rect(12, 18 + dy, 13, 19 + dy, TIE_DK)
        c.p(12, 18 + dy, TIE_MD)
        # Slim upper necktie shaft (y=20..22)
        for y in (20, 21, 22):
            c.p(12, y + dy, TIE_HI)
            c.p(13, y + dy, TIE_MD)
        # Classic tapered lower tie blade (3px wide: x=11..13 at y=23..25)
        for y in (23, 24, 25):
            c.p(11, y + dy, TIE_HI if y < 25 else TIE_MD)
            c.p(12, y + dy, TIE_MD)
            c.p(13, y + dy, TIE_DK)
        # Crisp pointed tip at y=26
        c.p(12, 26 + dy, TIE_DK)
        c.outline(INK)
    return make_wear_strip(draw)


def make_stain():
    """13. wear/stain.png: brown coffee stain splotch on shirt front (2-3 shades of #7A4E2D) + drips."""
    def draw(c, f, dy):
        # Organic coffee puddle squarely on shirt front (x=9..15, y=20..26 + dy)
        shape = [
            (10, 20, COF_DK), (11, 20, COF_MD), (12, 20, COF_DK),
            (9, 21, COF_DK), (10, 21, COF_LT), (11, 21, COF_MD), (12, 21, COF_MD), (13, 21, COF_DK),
            (9, 22, COF_MD), (10, 22, COF_LT), (11, 22, COF_MD), (12, 22, COF_MD), (13, 22, COF_DK), (14, 22, COF_DP),
            (9, 23, COF_DP), (10, 23, COF_MD), (11, 23, COF_MD), (12, 23, COF_DK), (13, 23, COF_DP),
            (10, 24, COF_DK), (11, 24, COF_MD), (12, 24, COF_DP),
            (10, 25, COF_DP), (11, 25, COF_DK),
            # Coffee drip dots below & to the side
            (9, 26, COF_MD), (9, 27, COF_DP),
            (12, 26, COF_DK),
            (14, 24, COF_MD),
            (11, 27, COF_MD),
        ]
        for x, y, col in shape:
            c.p(x, y + dy, col)
    return make_wear_strip(draw)


def make_shades():
    """14. wear/shades.png: black sunglasses over the eyes with a 1-pixel light glint."""
    def draw(c, f, dy):
        # Eyes in speler.png frame 0: left x=10..11 y=10..12, right x=16..17 y=10..12
        c.hline(8, 18, 10 + dy, INK)
        # Left lens (x=9..12, y=10..12)
        c.rect(9, 10 + dy, 12, 12 + dy, INK)
        c.rect(10, 11 + dy, 11, 11 + dy, NIGHT)
        c.p(10, 11 + dy, WHITE)  # crisp 1px light glint
        # Bridge across nose (x=13..14, y=10)
        c.hline(13, 14, 10 + dy, INK)
        # Right lens (x=15..18, y=10..12)
        c.rect(15, 10 + dy, 18, 12 + dy, INK)
        c.rect(16, 11 + dy, 17, 11 + dy, NIGHT)
        c.p(16, 11 + dy, WHITE)  # matching 1px light glint
        c.p(9, 10 + dy, MET_DP)
        c.p(15, 10 + dy, MET_DP)
    return make_wear_strip(draw)


def make_partyhat():
    """15. wear/partyhat.png: small striped cone party hat (teal & yellow stripes, pompom), slightly tilted."""
    def draw(c, f, dy):
        # Sits right on top of the head crown, tilted slightly right!
        # In frame 0 (dy=0): y=0..6; in frame 2 (dy=-1): shifted up 1px cleanly with pompom at y=0
        y0 = 1 + dy
        # Fluffy pompom at top-right (clamped cleanly to y>=0 in frame 2)
        c.p(15, max(0, y0), WHITE)
        c.p(16, max(0, y0), YEL_HI)
        # Row 1: teal tip
        c.p(14, y0 + 1, TEAL_HI)
        c.p(15, y0 + 1, TEAL_MD)
        c.p(16, y0 + 1, TEAL_DK)
        # Row 2: yellow stripe
        c.p(13, y0 + 2, YEL_HI)
        c.p(14, y0 + 2, YEL_MD)
        c.p(15, y0 + 2, YEL_MD)
        c.p(16, y0 + 2, YEL_DK)
        # Row 3: teal stripe
        c.p(12, y0 + 3, TEAL_HI)
        c.p(13, y0 + 3, TEAL_MD)
        c.p(14, y0 + 3, TEAL_MD)
        c.p(15, y0 + 3, TEAL_MD)
        c.p(16, y0 + 3, TEAL_DK)
        c.p(17, y0 + 3, TEAL_DK)
        # Row 4: yellow brim sitting on top of the orange hair crown
        c.p(11, y0 + 4, YEL_HI)
        c.p(12, y0 + 4, YEL_MD)
        c.p(13, y0 + 4, YEL_MD)
        c.p(14, y0 + 4, YEL_MD)
        c.p(15, y0 + 4, YEL_DK)
        c.p(16, y0 + 4, YEL_DK)
        c.p(17, y0 + 4, YEL_DK)

        c.outline(INK)
    return make_wear_strip(draw)


def make_cable():
    """16. wear/cable.png: coiled grey network cable over one shoulder like a bandolier, with blue plug end."""
    def draw(c, f, dy):
        # Coiled multi-strand grey Ethernet cable draped over left shoulder across chest:
        # Three distinct looped coils with dark crevices so it reads unmistakably as COILED cable!
        # Strand A (upper-left loop over shoulder)
        strand_a = [(6, 19), (7, 18), (8, 19), (9, 20), (10, 21), (11, 22), (12, 23), (13, 24), (15, 25)]
        # Strand B (parallel lower loop creating thick braided coil silhouette)
        strand_b = [(6, 20), (7, 21), (8, 22), (9, 23), (11, 24), (12, 25), (14, 26), (15, 26)]
        for x, y in strand_b:
            c.p(x, y + dy, MET_MD)
        for i, (x, y) in enumerate(strand_a):
            c.p(x, y + dy, MET_HI if i % 2 == 0 else MET_LT)
        # Dark coil-wrap divider pixels between strands so loops pop visually
        for x, y in [(7, 20), (9, 22), (11, 23), (13, 25)]:
            c.p(x, y + dy, MET_DP)
        # Extra coiled loop bulging slightly at shoulder & mid-chest
        c.p(8, 18 + dy, MET_LT)
        c.p(10, 20 + dy, MET_HI)
        c.p(12, 22 + dy, MET_LT)
        c.p(14, 24 + dy, MET_HI)

        # Small blue RJ45 Ethernet plug dangling at right hip (x=16..18, y=25..28 + dy)
        c.rect(16, 25 + dy, 18, 28 + dy, BLUE_MD)
        c.p(16, 25 + dy, BLUE_HI)
        c.p(16, 26 + dy, BLUE_HI)
        c.p(18, 26 + dy, BLUE_DK)
        c.p(18, 27 + dy, BLUE_DP)
        c.p(18, 28 + dy, BLUE_DP)
        # Tiny gold RJ45 contact pins at tip
        c.p(16, 28 + dy, YEL_HI)
        c.p(17, 28 + dy, YEL_MD)

        c.outline(INK)
    return make_wear_strip(draw)


def make_cape(player_frames):
    """17. wear/cape.png: short beige tablecloth cape hanging behind shoulders (visible at sides & below arms)."""
    def draw(c, f, dy):
        # Gentle vertical hem wave per walk frame (keeps both sides billowing cleanly in all 4 frames!)
        hem_y = [35, 36, 35, 34][f]

        for y in range(18 + dy, hem_y + 1):
            t = (y - (18 + dy)) / max(1.0, float(hem_y - (18 + dy)))
            # Billows cleanly outside BOTH arms and below arms/behind legs
            left_x = max(1, int(round(3 - 2.0 * t)))
            right_x = min(22, int(round(20 + 2.2 * t)))
            for x in range(left_x, right_x + 1):
                if x <= left_x + 1:
                    col = BEIGE_HI if y < 30 else BEIGE_LT
                elif x >= right_x - 1:
                    col = BEIGE_DK
                elif (x - left_x) % 4 == 0:
                    col = BEIGE_DK
                elif (x - left_x) % 4 == 1:
                    col = BEIGE_LT
                else:
                    col = BEIGE_MD
                # Subtle woven tablecloth hem trim at bottom
                if y == hem_y - 1:
                    col = BEIGE_HI if (x + f) % 2 == 0 else BEIGE_LT
                elif y == hem_y:
                    col = BEIGE_DK
                c.p(x, y, col)

        c.outline(INK)

        # Mask out pixels covered by player sprite so the cape naturally hangs BEHIND shoulders/arms/legs!
        pf = player_frames[f].load()
        for y in range(44):
            for x in range(24):
                if pf[x, y][3] >= 200:
                    c.p(x, y, CLEAR)

        # Draped tablecloth corners over the top of both shoulders so it visibly fastens there
        c.p(6, 18 + dy, BEIGE_HI)
        c.p(7, 18 + dy, BEIGE_LT)
        c.p(6, 19 + dy, BEIGE_MD)
        c.p(7, 19 + dy, BEIGE_DK)
        c.p(17, 18 + dy, BEIGE_LT)
        c.p(18, 18 + dy, BEIGE_MD)
        c.p(17, 19 + dy, BEIGE_DK)
        c.p(18, 19 + dy, BEIGE_DP)
    return make_wear_strip(draw)


def make_medal():
    """18. wear/medal.png: round gold 'employee of the month' medal with star on short ribbon on chest."""
    def draw(c, f, dy):
        # Placed cleanly on viewer's left chest (x=7..11, y=19..25 + dy), right over the heart!
        # Short red ribbon (x=8..10, y=19..20 + dy)
        c.hline(8, 10, 19 + dy, ALERT)
        c.p(8, 19 + dy, TIE_HI)
        c.p(10, 19 + dy, TIE_DK)
        c.hline(8, 10, 20 + dy, TIE_MD)
        c.p(10, 20 + dy, TIE_DK)

        # Round gold medal disc (5x5 inside outline: x=7..11, y=21..25 + dy)
        for y in range(21, 26):
            for x in range(7, 12):
                if (x in (7, 11)) and (y in (21, 25)):
                    continue
                if x == 7 or y == 21:
                    c.p(x, y + dy, YEL_MD)
                elif x == 11 or y == 25:
                    c.p(x, y + dy, YEL_DP)
                else:
                    c.p(x, y + dy, YEL_DK)

        # Crisp bright gold star shape in the center (9, 23 + dy)
        c.p(9, 23 + dy, WHITE)
        c.p(9, 22 + dy, YEL_HI)
        c.p(9, 24 + dy, YEL_HI)
        c.p(8, 23 + dy, YEL_HI)
        c.p(10, 23 + dy, YEL_HI)

        c.outline(INK)
    return make_wear_strip(draw)


def make_badge():
    """19. wear/badge.png: extra second visitor badge on blue lanyard next to player's orange lanyard."""
    def draw(c, f, dy):
        # Blue lanyard V-straps coming down from collar (y=17..21 + dy), ZERO overlap with #FF9F1C!
        c.p(8, 17 + dy, BLUE_HI)
        c.p(8, 18 + dy, BLUE_HI)
        c.p(8, 19 + dy, BLUE_MD)
        c.p(8, 20 + dy, BLUE_MD)
        c.p(9, 21 + dy, BLUE_MD)
        c.p(10, 19 + dy, BLUE_HI)
        c.p(10, 20 + dy, BLUE_MD)
        c.p(10, 21 + dy, BLUE_DK)
        # Silver clip joining lanyard to card (y=22 + dy)
        c.p(9, 22 + dy, MET_HI)
        c.p(10, 22 + dy, MET_MD)

        # Blank white visitor card (x=8..10, y=23..26 + dy) with blue top header bar
        c.rect(8, 23 + dy, 10, 26 + dy, WHITE)
        c.hline(8, 10, 23 + dy, BLUE_MD)
        c.p(8, 23 + dy, BLUE_HI)
        c.hline(8, 10, 26 + dy, FR_MD)
        c.vline(10, 24 + dy, 26 + dy, FR_LT)

        # Crisp dark border around card (keeping x=7, y=24 free so arm shading is untouched)
        c.hline(8, 10, 27 + dy, INK)
        for y in (23, 25, 26):
            c.p(7, y + dy, INK)
        for y in range(23, 27):
            c.p(11, y + dy, INK)
    return make_wear_strip(draw)


# ============================================================================
# VERIFICATION & PREVIEW SHEET
# ============================================================================

def verify_sprites(outputs, player_img):
    # 1. Check no forbidden colors anywhere
    for rel, img in outputs.items():
        px = img.load()
        w, h = img.size
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a > 0 and (r, g, b) in FORBIDDEN_RGB:
                    raise AssertionError(f"Forbidden color #{r:02X}{g:02X}{b:02X} in {rel} at ({x},{y})")

    # 2. Check screen-sus and screen-hidden match screen.png outside (4..15, 3..9)
    ref = Image.open(ROGUELITE / "props/screen.png").convert("RGBA")
    rpx = ref.load()
    for name in ("props/screen-sus.png", "props/screen-hidden.png"):
        im = outputs[name]
        assert im.size == (20, 26), f"{name} wrong size {im.size}"
        px = im.load()
        for y in range(26):
            for x in range(20):
                if not (4 <= x <= 15 and 3 <= y <= 9):
                    if px[x, y] != rpx[x, y]:
                        raise AssertionError(f"{name} differs from screen.png at ({x},{y})")

    # 3. Check wear/badge.png never covers player orange (#FF9F1C)
    ppx = player_img.load()
    bpx = outputs["wear/badge.png"].load()
    for y in range(44):
        for x in range(96):
            if bpx[x, y][3] > 0 and ppx[x, y][:3] == (0xFF, 0x9F, 0x1C):
                raise AssertionError(f"wear/badge.png covers orange lanyard at ({x},{y})")

    # 4. Check exact expected sizes
    expected_sizes = {
        "props/crt.png": (22, 26),
        "props/crt-broken.png": (22, 16),
        "props/tower.png": (18, 28),
        "props/tower-broken.png": (18, 14),
        "props/screen-sus.png": (20, 26),
        "props/screen-hidden.png": (20, 26),
        "fx/boom-0.png": (48, 48),
        "fx/boom-1.png": (48, 48),
        "fx/boom-2.png": (48, 48),
        "fx/boom-3.png": (48, 48),
        "fx/boom-4.png": (48, 48),
        "fx/boom-5.png": (48, 48),
        "fx/scorch.png": (32, 16),
        "fx/spark.png": (3, 3),
        "props/whiteboard.png": (34, 22),
        "props/whiteboard-lit.png": (34, 22),
        "props/fridge.png": (22, 36),
        "props/fridge-lit.png": (22, 36),
        "props/postit.png": (8, 8),
        "props/postit-lit.png": (8, 8),
        "characters/fan.png": (80, 24),
        "characters/duck.png": (64, 18),
        "wear/tie.png": (96, 44),
        "wear/stain.png": (96, 44),
        "wear/shades.png": (96, 44),
        "wear/partyhat.png": (96, 44),
        "wear/cable.png": (96, 44),
        "wear/cape.png": (96, 44),
        "wear/medal.png": (96, 44),
        "wear/badge.png": (96, 44),
    }
    assert set(outputs.keys()) == set(expected_sizes.keys()), "Output file set mismatch"
    for k, sz in expected_sizes.items():
        assert outputs[k].size == sz, f"{k}: got {outputs[k].size}, expected {sz}"
    print(f"All {len(outputs)} sprites passed automated checks!")


def make_preview(outputs, player_img):
    """Build ./out/preview.png at 6x nearest-neighbour on carpet #3B4558, including composited wearables."""
    scale = 6
    gap = 18

    def comp_wear(name):
        base = player_img.copy()
        base.alpha_composite(outputs[name])
        return base

    rows = [
        # Row 1: Exploding computers & notes
        [
            outputs["props/crt.png"],
            outputs["props/crt-broken.png"],
            outputs["props/tower.png"],
            outputs["props/tower-broken.png"],
            outputs["props/screen-sus.png"],
            outputs["props/screen-hidden.png"],
            outputs["props/whiteboard.png"],
            outputs["props/whiteboard-lit.png"],
            outputs["props/fridge.png"],
            outputs["props/fridge-lit.png"],
            outputs["props/postit.png"],
            outputs["props/postit-lit.png"],
        ],
        # Row 2: Explosion FX + scorch + spark
        [
            outputs["fx/boom-0.png"],
            outputs["fx/boom-1.png"],
            outputs["fx/boom-2.png"],
            outputs["fx/boom-3.png"],
            outputs["fx/boom-4.png"],
            outputs["fx/boom-5.png"],
            outputs["fx/scorch.png"],
            outputs["fx/spark.png"],
        ],
        # Row 3: Familiars
        [
            outputs["characters/fan.png"],
            outputs["characters/duck.png"],
        ],
        # Row 4: Wearables standalone (first 4)
        [
            outputs["wear/tie.png"],
            outputs["wear/stain.png"],
            outputs["wear/shades.png"],
            outputs["wear/partyhat.png"],
        ],
        # Row 5: Wearables composited on player (first 4)
        [
            comp_wear("wear/tie.png"),
            comp_wear("wear/stain.png"),
            comp_wear("wear/shades.png"),
            comp_wear("wear/partyhat.png"),
        ],
        # Row 6: Wearables standalone (last 4)
        [
            outputs["wear/cable.png"],
            outputs["wear/cape.png"],
            outputs["wear/medal.png"],
            outputs["wear/badge.png"],
        ],
        # Row 7: Wearables composited on player (last 4)
        [
            comp_wear("wear/cable.png"),
            comp_wear("wear/cape.png"),
            comp_wear("wear/medal.png"),
            comp_wear("wear/badge.png"),
        ],
    ]

    row_widths = [sum(im.width * scale for im in r) + gap * (len(r) + 1) for r in rows]
    row_heights = [max(im.height * scale for im in r) for r in rows]
    W = max(row_widths)
    H = sum(row_heights) + gap * (len(rows) + 1)

    preview = Image.new("RGBA", (W, H), SLATE)
    y = gap
    for r, rh in zip(rows, row_heights):
        x = gap
        for im in r:
            up = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
            # Align bottom of sprites within each row for props, center vertically otherwise
            dy = rh - up.height
            preview.alpha_composite(up, (x, y + dy))
            x += up.width + gap
        y += rh + gap

    preview.save(HERE / "preview.png")
    print(f"Saved preview.png: {preview.size}")


def main():
    player_img, player_frames = load_player_frames()

    sus, hid = make_screens()
    boom_frames = make_boom_frames()
    wb, wb_lit = make_whiteboards()
    fridge, fridge_lit = make_fridges()
    postit, postit_lit = make_postits()

    outputs = {
        "props/crt.png": make_crt(),
        "props/crt-broken.png": make_crt_broken(),
        "props/tower.png": make_tower(),
        "props/tower-broken.png": make_tower_broken(),
        "props/screen-sus.png": sus,
        "props/screen-hidden.png": hid,
        "fx/boom-0.png": boom_frames[0],
        "fx/boom-1.png": boom_frames[1],
        "fx/boom-2.png": boom_frames[2],
        "fx/boom-3.png": boom_frames[3],
        "fx/boom-4.png": boom_frames[4],
        "fx/boom-5.png": boom_frames[5],
        "fx/scorch.png": make_scorch(),
        "fx/spark.png": make_spark(),
        "props/whiteboard.png": wb,
        "props/whiteboard-lit.png": wb_lit,
        "props/fridge.png": fridge,
        "props/fridge-lit.png": fridge_lit,
        "props/postit.png": postit,
        "props/postit-lit.png": postit_lit,
        "characters/fan.png": make_fan(),
        "characters/duck.png": make_duck(),
        "wear/tie.png": make_tie(),
        "wear/stain.png": make_stain(),
        "wear/shades.png": make_shades(),
        "wear/partyhat.png": make_partyhat(),
        "wear/cable.png": make_cable(),
        "wear/cape.png": make_cape(player_frames),
        "wear/medal.png": make_medal(),
        "wear/badge.png": make_badge(),
    }

    verify_sprites(outputs, player_img)

    for rel, img in outputs.items():
        path = OUT_DIR / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)

    make_preview(outputs, player_img)
    print(f"Wrote {len(outputs)} sprites to {OUT_DIR}")


if __name__ == "__main__":
    main()
