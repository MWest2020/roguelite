#!/usr/bin/env python3
"""Pixel-by-pixel sprite generator for v05 office roguelite props, pickups, and item icons."""

import json
import math
from pathlib import Path
import numpy as np
from PIL import Image

WORK = Path(__file__).resolve().parent
OUT_DIR = WORK / "out"
ROGUELITE = Path("/home/agent/roguelite/themes/b_helpdesk")
BASE_ROOM = ROGUELITE / "room" / "base.png"

with open(ROGUELITE / "theme.json", "r", encoding="utf-8") as f:
    PAL_HEX = json.load(f)["palette"]


def hx(s: str, a: int = 255) -> tuple[int, int, int, int]:
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


# Forbidden colors (never use anywhere in generated output)
FORBIDDEN_RGB = {
    (0xFF, 0x2E, 0x88),  # enemy-shot magenta
    (0xFF, 0x9F, 0x1C),  # player orange
}

# Core palette tokens from theme.json
INK = hx(PAL_HEX["ink"])                  # #14121C
SHADOW = hx(PAL_HEX["ink"], 165)          # dithered floor shadow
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

# --- Consistent 2-3 shade ramps ---

# Beige / office desk ramp (matches desk.png & terminal.png)
BEIGE_HI = PAPER                          # #F4F1E8
BEIGE_LT = hx("#DDD5BA")
BEIGE_MD = DESK                           # #C8B48E
BEIGE_DK = hx("#9C8768")
BEIGE_DP = hx("#6B5842")

# Steel / brushed stainless ramp
STEEL_HI = hx("#E4EAF2")
STEEL_LT = hx("#BCC6D4")
STEEL_MD = WALL                           # #8C93A3
STEEL_DK = hx("#636D7E")
STEEL_DP = SLATE                          # #3B4558

# Vending snack cabinet: cool slate-blue metal
VEND_HI = hx("#839BB8")
VEND_LT = hx("#5E7594")
VEND_MD = hx("#445773")
VEND_DK = hx("#2E3B52")
VEND_DP = NIGHT                           # #1E2230

# Coffee machine cabinet: tall dark-grey industrial metal
DG_HI = hx("#7A8394")
DG_LT = hx("#586070")
DG_MD = hx("#3E4554")
DG_DK = hx("#292E3A")
DG_DP = NIGHT                             # #1E2230

# Glass ramp
GLASS_GL = hx("#94C4E0")
GLASS_LT = hx("#5B7FA3")
GLASS_MD = hx("#3D5775")
GLASS_DK = hx("#28394F")
GLASS_DP = hx("#1C2738")

# Kraft / brown envelope & wood ramp (well away from #FF9F1C)
BRN_HI = hx("#C7A072")
BRN_LT = hx("#AD8150")
BRN_MD = hx("#8C6239")
BRN_DK = hx("#694424")
BRN_DP = hx("#472C16")

# Coffee liquid & dark wood
COF_LT = hx("#9B6842")
COF_MD = COFFEE                           # #7A4E2D
COF_DK = hx("#54331C")
COF_DP = hx("#382010")

# Red ramp (wax seal, alarm, noodstop, snacks)
RED_HI = hx("#F2797E")
RED_MD = ALERT                            # #E5484D
RED_DK = hx("#B32830")
RED_DP = hx("#7A1920")

# Yellow / gold ramp (safe from #FF9F1C orange!)
YEL_HI = hx("#FFF6A8")
YEL_LT = hx("#FCE86A")
YEL_MD = hx("#EBCA42")
YEL_DK = hx("#BD9420")
YEL_DP = hx("#876312")

# Green / foliage ramp
GRN_HI = UPTIME                           # #9BE564
GRN_LT = hx("#62C46E")
GRN_MD = hx("#388C52")
GRN_DK = hx("#235E38")

# Blue ramp
BLU_HI = SHOT                             # #A8F0FF
BLU_MD = FIREWALL                         # #4DA3FF
BLU_DK = hx("#2B6CB0")

# Teal ramp
TEAL_HI = hx("#8FFCE8")
TEAL_MD = POSSESSED                       # #2DE2C4
TEAL_DK = hx("#1A9B88")

# Violet snack / accent
VIO_HI = hx("#A684F0")
VIO_MD = VOID                             # #6B3FD8

# Cool paper / white shading
PAP_HI = WHITE
PAP_LT = PAPER                            # #F4F1E8
PAP_MD = hx("#D4D8DF")
PAP_DK = hx("#9BA4B5")


class Canvas:
    """Crisp pixel-grid RGBA drawing surface (no anti-aliasing, no gradients)."""

    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h
        self.buf = np.zeros((h, w, 4), dtype=np.uint8)

    def p(self, x: int, y: int, c: tuple[int, int, int, int]):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.buf[y, x] = c

    def get(self, x: int, y: int) -> tuple[int, int, int, int]:
        if 0 <= x < self.w and 0 <= y < self.h:
            return tuple(int(v) for v in self.buf[y, x])
        return CLEAR

    def rect(self, x0: int, y0: int, x1: int, y1: int, c: tuple[int, int, int, int]):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1):
                self.p(x, y, c)

    def hline(self, x0: int, x1: int, y: int, c: tuple[int, int, int, int]):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.p(x, y, c)

    def vline(self, x: int, y0: int, y1: int, c: tuple[int, int, int, int]):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.p(x, y, c)

    def draw_grid(self, rows: list[str], cmap: dict[str, tuple[int, int, int, int]], ox: int = 0, oy: int = 0):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in cmap:
                    self.p(ox + dx, oy + dy, cmap[ch])

    def outline(self, col=INK, diag: bool = False, alpha_thresh: int = 200):
        """Add a 1px outline around solid pixels into transparent neighbors."""
        src = self.buf.copy()
        nbrs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diag:
            nbrs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        for y in range(self.h):
            for x in range(self.w):
                if src[y, x, 3] == 0:
                    for dx, dy in nbrs:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.w and 0 <= ny < self.h and src[ny, nx, 3] >= alpha_thresh:
                            self.buf[y, x] = col
                            break

    def floor_shadow(self, x0: int, x1: int, y0: int, rows: int = 2, col=SHADOW):
        """Draw a 1-2 row dithered dark floor shadow underneath a prop."""
        for r in range(rows):
            y = y0 + r
            if not (0 <= y < self.h):
                continue
            inset = r
            for x in range(x0 + inset, x1 - inset + 1):
                if not (0 <= x < self.w) or self.buf[y, x, 3] > 0:
                    continue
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

    def to_image(self) -> Image.Image:
        return Image.fromarray(self.buf, mode="RGBA")


def add_halo(img: Image.Image, halo_color=FLUOR_HALO, max_y: int | None = None) -> Image.Image:
    """Return a copy of img with a 1px pale halo around opaque pixels (kept above floor shadow)."""
    w, h = img.size
    out = img.copy()
    src = img.load()
    dst = out.load()
    y_lim = h if max_y is None else min(h, max_y + 1)
    for y in range(y_lim):
        for x in range(w):
            if src[x, y][3] == 0:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] == 255:
                        dst[x, y] = halo_color
                        break
    return out


# ============================================================================
# 1 & 3. VENDING-SNACK, VENDING-SNACK-LIT, VENDING-EMPTY (22 x 38)
# ============================================================================

def make_vending_snack(mode: str = "normal") -> Image.Image:
    """mode: 'normal', 'lit', or 'empty'."""
    lit = mode == "lit"
    empty = mode == "empty"
    c = Canvas(22, 38)

    # Top 3/4 lid surface (x=3..18, y=2..4)
    c.rect(3, 2, 18, 4, VEND_LT)
    c.hline(3, 17, 2, VEND_HI)
    c.vline(3, 2, 4, VEND_HI)
    c.vline(18, 2, 4, VEND_MD)
    c.hline(3, 18, 4, VEND_MD)

    # Front cabinet body (x=3..16, y=5..33)
    c.rect(3, 5, 16, 33, VEND_MD)
    c.vline(3, 5, 32, VEND_LT)          # top-left bevel highlight
    c.p(3, 5, VEND_HI)
    c.hline(3, 16, 33, VEND_DK)

    # Shaded right side panel (x=17..18, y=5..33)
    c.rect(17, 5, 18, 33, VEND_DK)
    c.vline(18, 5, 33, VEND_DP)
    c.hline(17, 18, 33, VEND_DP)

    # Top header canopy bar (x=4..16, y=5..6) - subtle accent trim, no logos
    c.hline(4, 16, 5, RED_MD if not empty else VEND_DK)
    c.p(4, 5, RED_HI if not empty else VEND_MD)
    c.p(16, 5, RED_DK if not empty else VEND_DP)
    c.hline(4, 16, 6, VEND_DP)

    # --- Glass Display Window (x=4..12, y=7..24) ---
    # 1px recessed inner frame around glass
    if lit:
        glass_bg = GLASS_LT
        glass_top = FLUOR
        shelf_c = STEEL_LT
        glint_a = WHITE
        glint_b = FLUOR
    elif empty:
        glass_bg = NIGHT
        glass_top = GLASS_DP
        shelf_c = DG_MD
        glint_a = GLASS_MD
        glint_b = GLASS_DK
    else:
        glass_bg = GLASS_DP
        glass_top = GLASS_DK
        shelf_c = STEEL_DK
        glint_a = SHOT
        glint_b = GLASS_GL

    c.rect(4, 7, 12, 23, glass_bg)
    c.hline(4, 12, 7, glass_top)        # inner fluorescent hood light at top of glass
    if lit:
        c.hline(4, 12, 8, SHOT)
    # Dark vertical edges inside glass
    c.vline(4, 8, 23, GLASS_MD if lit else NIGHT)
    c.vline(12, 8, 23, GLASS_MD if lit else NIGHT)

    # 4 horizontal shelves (at y=11, 15, 19, 23)
    shelf_ys = (11, 15, 19, 23)
    for sy in shelf_ys:
        c.hline(4, 12, sy, shelf_c)
        # Tiny coil/price-lip notches on shelf edge
        for cx in (5, 8, 11):
            c.p(cx, sy, STEEL_HI if lit else (STEEL_MD if not empty else DG_LT))

    if not empty:
        # 4 rows x 3 tiny colourful snack packs (2x3 px each at x=4..5, 7..8, 10..11)
        # Wait: keep x=4 inside glass: packs at x=5..6, 8..9, 11 (2, 2, 2 -> x=4..5, 7..8, 10..11, leaving x=12 inner edge)
        snack_rows = [
            [(RED_HI, RED_MD, RED_DK), (YEL_HI, YEL_MD, YEL_DK), (BLU_HI, BLU_MD, BLU_DK)],
            [(GRN_HI, GRN_LT, GRN_MD), (VIO_HI, VIO_MD, VEND_DP), (RED_HI, RED_MD, RED_DK)],
            [(YEL_HI, YEL_MD, YEL_DK), (TEAL_HI, TEAL_MD, TEAL_DK), (GRN_HI, GRN_LT, GRN_MD)],
            [(BLU_HI, BLU_MD, BLU_DK), (PAP_HI, BEIGE_LT, BRN_MD), (YEL_HI, YEL_MD, YEL_DK)],
        ]
        slot_xs = (4, 7, 10)
        for row_i, sy in enumerate(shelf_ys):
            y_top = sy - 3
            for col_i, sx in enumerate(slot_xs):
                hi, md, dk = snack_rows[row_i][col_i]
                if lit:
                    # Brighten snack highlights under stronger glass lamp
                    c.p(sx, y_top, WHITE if (row_i + col_i) % 2 == 0 else hi)
                    c.p(sx + 1, y_top, hi)
                    c.p(sx, y_top + 1, hi)
                    c.p(sx + 1, y_top + 1, md)
                    c.p(sx, y_top + 2, md)
                    c.p(sx + 1, y_top + 2, dk)
                else:
                    c.p(sx, y_top, hi)
                    c.p(sx + 1, y_top, md)
                    c.p(sx, y_top + 1, md)
                    c.p(sx + 1, y_top + 1, md)
                    c.p(sx, y_top + 2, md)
                    c.p(sx + 1, y_top + 2, dk)
    else:
        # Empty machine: subtle dark wire coils sitting on empty shelves
        for sy in shelf_ys:
            for sx in (5, 8, 11):
                c.p(sx, sy - 1, DG_DK)

    # Diagonal glass reflection streak across upper-left & mid-right
    c.p(5, 8, glint_a)
    c.p(6, 9, glint_b)
    c.p(7, 10, glint_b)
    c.p(9, 16, glint_b)
    c.p(10, 17, glint_a)

    # Metallic frame separating glass from coin panel (x=13)
    c.vline(13, 7, 23, STEEL_LT if lit else STEEL_MD)
    c.p(13, 7, STEEL_HI)
    c.p(13, 23, STEEL_DK)

    # --- Right Coin Slot & Keypad Strip (x=14..16, y=7..23) ---
    c.rect(14, 7, 16, 23, DG_DK)
    c.vline(14, 7, 23, DG_MD)

    # Status LED (y=8): green on normal, bright fluorescent on lit, dim red on empty
    if lit:
        c.hline(14, 15, 8, FLUOR)
        c.p(15, 8, WHITE)
    elif empty:
        c.p(15, 8, RED_DK)
    else:
        c.p(15, 8, UPTIME)

    # Coin slot plate (x=14..15, y=10..13)
    if lit:
        c.rect(14, 10, 15, 13, YEL_HI)
        c.p(14, 10, WHITE)
        c.vline(15, 11, 12, INK)        # crisp vertical coin slit glowing in bright bezel
        c.p(16, 11, FLUOR)              # coin-slot glow spill
    else:
        c.rect(14, 10, 15, 13, STEEL_LT if not empty else DG_LT)
        c.vline(15, 11, 12, INK)        # vertical coin slit
        c.p(14, 10, STEEL_HI if not empty else DG_HI)

    # Tiny selection buttons (y=15..18)
    for by in (15, 17):
        c.p(14, by, SHOT if lit else (STEEL_LT if not empty else DG_LT))
        c.p(15, by, WHITE if lit else (STEEL_MD if not empty else DG_MD))

    # Coin return pocket (y=20..22)
    c.rect(14, 20, 15, 22, INK)
    c.hline(14, 15, 20, STEEL_DK)

    # Horizontal divider strip below glass (y=24)
    c.hline(4, 16, 24, VEND_HI if lit else VEND_LT)

    # --- Dark Drop Tray / Push Flap (x=4..14, y=26..31) ---
    c.rect(4, 26, 14, 31, NIGHT)
    c.rect(5, 27, 13, 30, INK)
    # Brushed steel top lip of push-flap
    c.hline(5, 13, 27, STEEL_MD if not empty else DG_MD)
    c.p(5, 27, STEEL_LT if not empty else DG_LT)
    # Bottom tray rim catching top-left light
    c.hline(4, 14, 31, STEEL_DK)
    c.hline(5, 12, 31, STEEL_MD)

    # Machine feet (y=34)
    c.rect(4, 34, 6, 34, NIGHT)
    c.rect(14, 34, 16, 34, NIGHT)

    c.outline(INK, diag=False)

    if lit:
        img = add_halo(c.to_image(), FLUOR_HALO, max_y=35)
        c2 = Canvas(22, 38)
        c2.buf = np.array(img, dtype=np.uint8)
        c2.floor_shadow(3, 18, 36, rows=2)
        return c2.to_image()

    c.floor_shadow(3, 18, 36, rows=2)
    return c.to_image()


# ============================================================================
# 2. VENDING-COFFEE & VENDING-COFFEE-LIT (20 x 38)
# ============================================================================

def make_vending_coffee(lit: bool = False) -> Image.Image:
    c = Canvas(20, 38)

    # Top 3/4 lid surface (x=3..16, y=2..4)
    c.rect(3, 2, 16, 4, DG_LT)
    c.hline(3, 15, 2, DG_HI)
    c.vline(3, 2, 4, DG_HI)
    c.vline(16, 2, 4, DG_MD)
    c.hline(3, 16, 4, DG_MD)

    # Front tall dark-grey cabinet (x=3..14, y=5..33)
    c.rect(3, 5, 14, 33, DG_MD)
    c.vline(3, 5, 32, DG_LT)
    c.p(3, 5, DG_HI)
    c.hline(3, 14, 33, DG_DK)

    # Shaded right side panel (x=15..16, y=5..33)
    c.rect(15, 5, 16, 33, DG_DK)
    c.vline(16, 5, 33, DG_DP)
    c.hline(15, 16, 33, DG_DP)

    # Warm coffee-brown accent header strip (x=4..14, y=5..7)
    c.rect(4, 5, 14, 7, COF_MD)
    c.hline(4, 13, 5, COF_LT)
    c.hline(4, 14, 7, COF_DK)
    # Tiny glowing power indicator dot on header right
    c.p(13, 6, FLUOR if lit else UPTIME)

    # --- Upper Control Panel (x=4..14, y=8..17) ---
    c.rect(4, 8, 14, 17, DG_DK)
    c.vline(4, 8, 17, DG_MD)

    # Small blank backlit display (x=5..11, y=9..11, NO text or digits!)
    c.rect(5, 9, 11, 11, INK)
    if lit:
        c.rect(5, 9, 11, 11, SHOT)
        c.hline(5, 10, 9, WHITE)
        c.hline(5, 11, 11, TEAL_HI)
    else:
        c.rect(5, 9, 11, 11, TEAL_DK)
        c.hline(5, 10, 9, TEAL_MD)
        c.p(5, 9, TEAL_HI)

    # Coin slot to right of display (x=13, y=9..12)
    c.rect(13, 9, 13, 12, YEL_HI if lit else STEEL_LT)
    c.p(13, 10, INK)
    c.p(13, 11, INK)

    # Selection buttons (two neat rows at y=13 and y=15, x=5..12)
    btn_row1 = [
        (5, PAP_HI if lit else PAP_LT),
        (7, COF_LT if lit else COF_MD),
        (9, YEL_HI if lit else YEL_MD),
        (11, BLU_HI if lit else BLU_MD),
    ]
    btn_row2 = [
        (5, GRN_HI if lit else GRN_LT),
        (7, RED_HI if lit else RED_MD),
        (9, TEAL_HI if lit else TEAL_MD),
        (11, WHITE if lit else STEEL_LT),
    ]
    for bx, col in btn_row1:
        c.p(bx, 13, col)
        c.p(bx, 14, DG_DP)
    for bx, col in btn_row2:
        c.p(bx, 15, col)
        c.p(bx, 16, DG_DP)

    # Brushed steel trim bar above cup nook (y=17)
    c.hline(4, 14, 17, STEEL_HI if lit else STEEL_LT)

    # --- Cup Nook with Paper Cup (x=5..12, y=18..26) ---
    c.rect(5, 18, 12, 26, INK)
    if lit:
        # Warm nook illumination on recessed back wall
        c.rect(6, 19, 11, 24, DG_MD)
        c.hline(6, 11, 18, FLUOR)       # nook overhead light
    else:
        c.rect(6, 19, 11, 24, NIGHT)

    # Coffee dispensing nozzle at top-center of nook (x=8..9, y=18..19)
    c.hline(8, 9, 18, STEEL_LT)
    c.hline(8, 9, 19, STEEL_DK)
    if lit:
        # Tiny warm steam wisps rising softly inside lit nook
        c.p(7, 20, FLUOR)
        c.p(10, 20, PAP_LT)

    # Paper cup sitting in the nook (x=7..10, y=21..24)
    cup_hi = WHITE if lit else PAP_LT
    cup_md = PAP_LT if lit else PAP_MD
    cup_dk = PAP_MD if lit else PAP_DK
    c.hline(7, 10, 21, cup_hi)          # rolled white cup rim
    c.p(8, 21, COF_DK)                  # dark coffee visible at top rim
    c.p(9, 21, COF_MD)
    # Cup body with brown cardboard sleeve band
    c.hline(7, 10, 22, COF_LT if lit else COF_MD)
    c.p(7, 22, BRN_HI if lit else COF_LT)
    c.p(10, 22, COF_DK)
    c.hline(7, 10, 23, cup_md)
    c.p(7, 23, cup_hi)
    c.p(10, 23, cup_dk)
    c.hline(8, 9, 24, cup_md)           # slight cup taper at bottom
    c.p(8, 24, cup_hi)
    c.p(9, 24, cup_dk)

    # Stainless steel drip grate under cup (x=5..12, y=25..26)
    for gx in range(5, 13):
        c.p(gx, 25, STEEL_HI if gx % 2 == 0 else NIGHT)
    c.hline(5, 12, 26, STEEL_MD)
    c.hline(5, 11, 26, STEEL_LT)

    # --- Lower Cabinet Door Panel (x=4..14, y=27..33) ---
    c.rect(4, 28, 13, 32, DG_DK)
    c.hline(4, 13, 28, DG_DP)
    c.vline(4, 28, 32, DG_DP)
    c.hline(4, 13, 32, DG_LT)
    c.vline(13, 28, 32, DG_LT)
    c.rect(5, 29, 12, 31, DG_MD)
    # Small metallic service lock dot
    c.p(11, 30, STEEL_LT)

    # Feet (y=34)
    c.rect(4, 34, 6, 34, NIGHT)
    c.rect(12, 34, 14, 34, NIGHT)

    c.outline(INK, diag=False)

    if lit:
        img = add_halo(c.to_image(), FLUOR_HALO, max_y=35)
        c2 = Canvas(20, 38)
        c2.buf = np.array(img, dtype=np.uint8)
        c2.floor_shadow(3, 16, 36, rows=2)
        return c2.to_image()

    c.floor_shadow(3, 16, 36, rows=2)
    return c.to_image()


# ============================================================================
# 4. COUNTER (72 x 26)
# ============================================================================

def make_counter() -> Image.Image:
    """Long canteen counter (72x26): steel top, blank cash register, sandwich tray, coffee urn, potted plant.
    Leaves center-top open so the host stands cleanly behind it."""
    c = Canvas(72, 26)

    # --- Main Counter Structure (x=2..69, y=8..22) ---
    # Brushed stainless steel top (3/4 depth, y=8..13)
    c.rect(2, 8, 69, 13, STEEL_LT)
    c.hline(2, 68, 8, STEEL_HI)         # bright top back rim
    c.vline(2, 8, 13, STEEL_HI)
    c.vline(69, 8, 13, STEEL_MD)
    # Subtle brushed-steel sheen bands across top
    for sx in (18, 36, 37, 43, 58):
        c.p(sx, 9, STEEL_HI)
        c.p(sx + 1, 10, STEEL_HI)
        c.p(sx + 2, 11, STEEL_HI)
    # Crisp rolled steel front overhang lip (y=13..14)
    c.hline(2, 69, 13, STEEL_HI)
    c.p(69, 13, STEEL_MD)
    c.hline(2, 69, 14, STEEL_DK)
    c.p(2, 14, STEEL_MD)

    # Counter front wall (x=2..69, y=15..22): warm beige office paneling with vertical panels & steel tray rail
    c.rect(2, 15, 69, 21, BEIGE_MD)
    c.hline(2, 69, 15, BEIGE_DK)        # shadow right beneath overhanging steel lip
    c.vline(2, 15, 21, BEIGE_LT)        # left lit corner
    c.vline(69, 15, 21, BEIGE_DP)       # right shaded edge

    # Recessed front panel segments (5 crisp bays across the counter)
    for bx0, bx1 in ((4, 15), (17, 28), (30, 41), (43, 54), (56, 67)):
        c.rect(bx0, 16, bx1, 20, BEIGE_LT)
        c.hline(bx0, bx1, 16, BEIGE_DK)
        c.vline(bx0, 16, 20, BEIGE_DK)
        c.hline(bx0, bx1, 20, BEIGE_HI)
        c.vline(bx1, 16, 20, BEIGE_HI)
        c.rect(bx0 + 1, 17, bx1 - 1, 19, BEIGE_MD)

    # Horizontal stainless-steel cafeteria tray-slide rail across front (y=18)
    c.hline(3, 68, 18, STEEL_HI)
    c.hline(3, 68, 19, STEEL_DK)
    for rx in (10, 23, 36, 49, 62):
        c.p(rx, 18, STEEL_LT)
        c.p(rx, 19, NIGHT)              # rail bracket rivets

    # Dark recessed stainless kickplate at base (y=22)
    c.hline(2, 69, 22, DG_DK)
    c.hline(3, 68, 22, STEEL_DP)
    c.p(2, 22, DG_MD)

    # --- Prop 1 (Left end): Cash Register (x=5..16, y=3..12, blank, NO digits) ---
    # Subtle drop shadow on steel top
    c.hline(6, 17, 12, STEEL_DK)
    c.vline(17, 7, 12, STEEL_DK)
    # Raised blank display turret on back-left (x=6..12, y=3..6)
    c.rect(6, 3, 12, 6, DG_MD)
    c.hline(6, 11, 3, DG_HI)
    c.vline(6, 3, 6, DG_LT)
    c.vline(12, 3, 6, DG_DK)
    # Blank dark-teal LCD screen (x=7..11, y=4..5, no digits!)
    c.rect(7, 4, 11, 5, TEAL_DK)
    c.hline(7, 10, 4, TEAL_MD)
    c.p(7, 4, TEAL_HI)
    # Sloped keypad body (x=5..16, y=6..10)
    c.rect(5, 7, 16, 10, DG_LT)
    c.hline(5, 15, 7, DG_HI)
    c.vline(5, 7, 10, DG_HI)
    c.vline(16, 7, 10, DG_DK)
    # Tiny blank keys (alternating light/dark pixels)
    for ky in (8, 9):
        for kx in (7, 9, 11, 13):
            c.p(kx, ky, PAP_LT if (kx + ky) % 2 == 0 else STEEL_MD)
    c.p(15, 9, GRN_HI)                  # big green enter key
    # Cash drawer base (x=5..16, y=10..11)
    c.hline(5, 16, 10, DG_DP)
    c.hline(5, 16, 11, DG_MD)
    c.p(5, 11, DG_LT)
    c.hline(9, 12, 11, STEEL_HI)        # drawer handle & keyhole

    # --- Prop 2 (Left-of-center, low profile): Tray of Sandwiches (x=20..33, y=8..12) ---
    # Rectangular dark-slate tray sitting flat on the steel top
    c.rect(20, 9, 33, 12, SLATE)
    c.hline(20, 32, 9, CARPET)
    c.hline(20, 33, 12, NIGHT)
    c.rect(21, 10, 32, 11, STEEL_MD)
    # Three neat triangular sandwich halves resting in a row (x=21..24, 25..28, 29..32)
    for sx in (21, 25, 29):
        # Pale toasted bread triangle peak at y=8..9
        c.hline(sx + 1, sx + 2, 8, BEIGE_HI)
        c.p(sx, 9, BEIGE_HI)
        c.hline(sx + 1, sx + 2, 9, BEIGE_LT)
        c.p(sx + 3, 9, BEIGE_DK)
        # Filling stripe at y=10 (green lettuce, red tomato, yellow cheese)
        c.p(sx, 10, GRN_HI)
        c.p(sx + 1, 10, RED_MD)
        c.p(sx + 2, 10, YEL_MD)
        c.p(sx + 3, 10, GRN_MD)
        # Bottom bread crust at y=11
        c.hline(sx, sx + 2, 11, BRN_HI)
        c.p(sx + 3, 11, BRN_MD)

    # Note: x=34..45, y=0..7 stays completely OPEN above the steel top for the host!

    # --- Prop 3 (Right-of-center): Stainless Coffee Urn (x=47..56, y=2..12) ---
    # Shadow on steel top
    c.hline(48, 57, 12, STEEL_DK)
    # Black lid knob at top center (x=51..52, y=2)
    c.hline(51, 52, 2, NIGHT)
    c.p(51, 2, DG_LT)
    # Domed brushed-steel lid (x=49..54, y=3..4)
    c.hline(49, 54, 3, STEEL_HI)
    c.p(54, 3, STEEL_MD)
    c.hline(48, 55, 4, STEEL_LT)
    c.p(48, 4, STEEL_HI)
    c.p(55, 4, STEEL_DK)
    # Cylindrical stainless urn body (x=48..55, y=5..10)
    c.rect(48, 5, 55, 10, STEEL_LT)
    c.vline(48, 5, 10, STEEL_HI)
    c.vline(49, 5, 10, WHITE)           # bright cylindrical vertical specular highlight
    c.vline(54, 5, 10, STEEL_MD)
    c.vline(55, 5, 10, STEEL_DK)
    # Dark side handles (x=47 and x=56, y=5..7)
    c.vline(47, 5, 7, NIGHT)
    c.p(47, 5, DG_LT)
    c.vline(56, 5, 7, NIGHT)
    # Glass coffee-level sight gauge down center-front (x=51..52, y=6..9)
    c.vline(51, 6, 9, COF_DK)
    c.p(51, 6, SHOT)                    # empty glass top of gauge
    c.p(52, 7, COF_MD)
    c.p(52, 8, COF_DK)
    # Dark pedestal base & front pouring spigot tap (y=11..12)
    c.hline(49, 54, 11, DG_DK)
    c.p(49, 11, DG_LT)
    c.hline(51, 52, 10, NIGHT)          # spigot tap body
    c.p(51, 11, RED_MD)                 # tiny red spigot lever
    c.p(52, 11, STEEL_HI)

    # --- Prop 4 (Far right end): Little Potted Plant (x=60..67, y=3..12) ---
    # Shadow on steel top
    c.hline(62, 67, 12, STEEL_DK)
    # Warm brown/clay pot (x=61..66, y=9..12 — well away from #FF9F1C)
    c.hline(61, 66, 9, BRN_HI)          # pot rim
    c.p(66, 9, BRN_DK)
    c.rect(62, 10, 65, 11, BRN_MD)
    c.vline(62, 10, 11, BRN_LT)
    c.vline(65, 10, 11, BRN_DK)
    c.hline(62, 65, 12, BRN_DP)
    # Soil visible inside rim
    c.hline(62, 65, 9, COF_DP)
    # Lush crisp green leaves sprouting (x=60..67, y=3..8)
    leaves = [
        (63, 3, GRN_HI), (64, 3, GRN_LT),
        (61, 4, GRN_HI), (62, 4, GRN_LT), (63, 4, GRN_MD), (64, 4, GRN_HI), (65, 4, GRN_LT),
        (60, 5, GRN_HI), (61, 5, GRN_LT), (62, 5, GRN_MD), (63, 5, GRN_HI), (64, 5, GRN_MD), (65, 5, GRN_LT), (66, 5, GRN_MD),
        (61, 6, GRN_MD), (62, 6, GRN_HI), (63, 6, GRN_MD), (64, 6, GRN_DK), (65, 6, GRN_HI), (66, 6, GRN_LT), (67, 6, GRN_MD),
        (62, 7, GRN_DK), (63, 7, GRN_MD), (64, 7, GRN_LT), (65, 7, GRN_DK), (66, 7, GRN_MD),
        (63, 8, GRN_DK), (64, 8, GRN_MD),
    ]
    for lx, ly, col in leaves:
        c.p(lx, ly, col)

    c.outline(INK, diag=False)
    c.floor_shadow(2, 69, 24, rows=2)
    return c.to_image()


# ============================================================================
# 5. ENVELOPE, ENVELOPE-LIT, ENVELOPE-OPEN (30 x 22)
# ============================================================================

def make_envelope(mode: str = "normal") -> Image.Image:
    """Small desk (30x22) with empty office chair behind it + big sealed brown envelope with red wax seal.
    mode: 'normal', 'lit', or 'open'."""
    lit = mode == "lit"
    opened = mode == "open"
    c = Canvas(30, 22)

    # --- 1. Empty Office Chair Behind the Desk (x=10..19, y=1..6 + wheel base under kneehole y=16..18) ---
    # Curved dark-slate cushioned chair backrest peeking behind desktop
    c.hline(12, 17, 1, CARPET)          # rounded top highlight
    c.p(12, 1, WALL)
    c.rect(11, 2, 18, 5, SLATE)
    c.vline(11, 2, 5, CARPET)
    c.vline(18, 2, 5, NIGHT)
    c.rect(12, 3, 17, 4, DG_MD)         # padded center cushion
    c.hline(12, 16, 2, CARPET)
    # Little armrests peeking behind left & right of backrest
    c.hline(9, 10, 4, DG_LT)
    c.hline(9, 10, 5, NIGHT)
    c.hline(19, 20, 4, DG_MD)
    c.hline(19, 20, 5, NIGHT)
    # Crisp dark separation line between chair & desk back edge
    c.hline(9, 20, 5, INK)

    # Chair pedestal & casters visible underneath desk kneehole (x=11..18, y=15..18)
    c.vline(14, 15, 17, NIGHT)
    c.vline(15, 15, 17, DG_MD)
    c.hline(11, 18, 17, DG_DK)
    c.p(11, 18, NIGHT)
    c.p(14, 18, NIGHT)
    c.p(18, 18, NIGHT)

    # --- 2. Small Wooden/Beige Office Desk (x=2..27, y=6..19) ---
    # Desktop surface (3/4 view, x=2..27, y=6..13)
    c.rect(2, 6, 27, 13, BEIGE_MD)
    c.hline(2, 26, 6, BEIGE_HI)         # crisp top-left desk bevel
    c.vline(2, 6, 13, BEIGE_LT)
    c.p(2, 6, BEIGE_HI)
    c.vline(27, 6, 13, BEIGE_DK)
    # Front thick desk lip (y=14)
    c.hline(2, 27, 14, BEIGE_DK)
    c.p(2, 14, BEIGE_MD)
    c.p(27, 14, BEIGE_DP)

    # Desk left leg (x=3..4, y=15..19)
    c.rect(3, 15, 4, 19, BEIGE_DK)
    c.vline(3, 15, 18, BEIGE_MD)
    c.p(4, 19, BEIGE_DP)

    # Under-desk shadow apron (x=5..20, y=15)
    c.hline(5, 20, 15, BEIGE_DP)

    # Desk right drawer pedestal (x=21..26, y=15..19)
    c.rect(21, 15, 26, 19, BEIGE_DK)
    c.vline(21, 15, 19, BEIGE_MD)
    c.vline(26, 15, 19, BEIGE_DP)
    # Two little drawer fronts + dark handles
    c.hline(22, 25, 15, BEIGE_DP)
    c.hline(22, 25, 16, BEIGE_LT)
    c.hline(23, 24, 16, NIGHT)          # top drawer handle
    c.hline(22, 25, 17, BEIGE_DP)
    c.hline(22, 25, 18, BEIGE_MD)
    c.hline(23, 24, 18, NIGHT)          # bottom drawer handle
    c.hline(21, 26, 19, BEIGE_DP)

    # --- 3. Envelope on the Desk ---
    if not opened:
        # Big sealed brown envelope centered on desktop (x=8..21, y=7..13)
        if lit:
            # 1px bright fluorescent/golden glow aura hugging the envelope on the desktop
            c.rect(7, 6, 22, 14, FLUOR)
            c.hline(8, 21, 6, WHITE)
            c.vline(7, 7, 13, YEL_HI)
            c.vline(22, 7, 13, FLUOR)
            c.hline(8, 21, 14, FLUOR)
            env_hi = YEL_HI
            env_lt = BRN_HI
            env_md = BRN_LT
            env_dk = BRN_MD
            flap_ln = BRN_DK
        else:
            # Subtle 1px drop shadow beneath envelope on desktop
            c.hline(9, 22, 14, BEIGE_DP)
            c.vline(22, 8, 13, BEIGE_DK)
            env_hi = BRN_HI
            env_lt = BRN_LT
            env_md = BRN_MD
            env_dk = BRN_DK
            flap_ln = BRN_DP

        # Envelope body (x=8..21, y=7..13 -> 14x7 px!)
        c.rect(8, 7, 21, 13, env_md)
        c.hline(8, 21, 7, env_hi)
        c.vline(8, 7, 13, env_lt)
        c.vline(21, 7, 13, env_dk)
        c.hline(8, 21, 13, env_dk)

        # Crisp folded triangular V-flap crease lines meeting at center (14..15, 10..11)
        # Lighter top flap fill
        c.hline(9, 20, 8, env_lt)
        c.hline(11, 18, 9, env_lt)
        c.hline(13, 16, 10, env_lt)
        # Diagonal flap shadow creases
        for i in range(5):
            c.p(9 + i, 8 + i // 2 if i < 2 else 7 + i - 1, flap_ln)
        # Explicit crisp symmetric V-flap crease
        v_left = [(9, 8), (10, 8), (11, 9), (12, 9), (13, 10)]
        v_right = [(20, 8), (19, 8), (18, 9), (17, 9), (16, 10)]
        for vx, vy in v_left + v_right:
            c.p(vx, vy, flap_ln)
        # Subtle bottom diagonal fold creases
        c.p(9, 12, env_dk)
        c.p(10, 11, env_dk)
        c.p(20, 12, env_dk)
        c.p(19, 11, env_dk)

        # Red wax-like seal right at the V-flap point (x=14..15, y=9..11, 2x3/3x3 chunky seal)
        c.rect(14, 9, 15, 11, RED_MD)
        c.p(13, 10, RED_MD)
        c.p(16, 10, RED_DK)
        c.p(14, 9, WHITE if lit else RED_HI)   # wax specular gleam!
        c.p(15, 9, RED_HI if lit else RED_MD)
        c.p(14, 11, RED_DK)
        c.p(15, 11, RED_DP)
    else:
        # envelope-open.png: torn-open brown envelope on left + empty white sheet pulled out on right!
        # Torn brown envelope (x=4..14, y=7..13)
        c.hline(5, 14, 14, BEIGE_DP)    # shadow on desk
        # Open top flap flipped back / torn jaggedly (y=6..7)
        c.hline(5, 13, 6, BRN_DK)
        c.p(6, 6, BRN_MD)
        c.p(9, 6, BRN_LT)
        c.p(11, 6, BRN_MD)
        # Dark open slit inside torn top (y=7)
        c.hline(5, 13, 7, BRN_DP)
        c.p(4, 7, BRN_LT)
        c.p(14, 7, BRN_DK)
        # Jagged torn front edge & brown envelope body (x=4..14, y=8..13)
        c.rect(4, 8, 14, 13, BRN_MD)
        c.p(5, 8, BRN_HI)
        c.p(6, 8, BRN_DP)               # jagged tear notch!
        c.p(7, 8, BRN_HI)
        c.p(8, 8, BRN_LT)
        c.p(9, 8, BRN_DP)               # second tear notch!
        c.p(10, 8, BRN_HI)
        c.p(11, 8, BRN_LT)
        c.p(12, 8, BRN_DP)
        c.p(13, 8, BRN_LT)
        c.vline(4, 8, 13, BRN_LT)
        c.vline(14, 8, 13, BRN_DK)
        c.hline(4, 14, 13, BRN_DK)
        # Broken red wax seal halves on front of torn envelope
        c.p(8, 10, RED_HI)
        c.p(9, 10, RED_MD)
        c.p(8, 11, RED_DK)
        c.p(10, 11, RED_MD)
        c.p(10, 12, RED_DP)

        # Empty white/cream sheet lying beside it on right half of desk (x=16..25, y=7..13)
        # Shadow on desk
        c.hline(17, 26, 13, BEIGE_DK)
        c.vline(26, 8, 13, BEIGE_DK)
        # Crisp blank sheet (NO text, NO lines — truly an empty sheet!)
        c.rect(16, 7, 25, 12, PAP_LT)
        c.hline(16, 24, 7, PAP_HI)
        c.vline(16, 7, 12, PAP_HI)
        c.hline(16, 25, 12, PAP_MD)
        c.vline(25, 7, 12, PAP_MD)
        # Gently curled bottom-right corner on empty sheet
        c.p(25, 12, BEIGE_MD)
        c.p(24, 12, PAP_DK)
        c.p(25, 11, PAP_DK)
        c.p(24, 11, PAP_HI)

    c.outline(INK, diag=False)
    c.floor_shadow(2, 27, 20, rows=2)
    return c.to_image()


# ============================================================================
# 6. COIN (9 x 9) - Money pickup, no floor shadow
# ============================================================================

def make_coin() -> Image.Image:
    """Shiny gold euro-like coin (9x9) seen at a slight angle, darker rim, 1px highlight, embossed center star/dot."""
    c = Canvas(9, 9)
    # 7x7 slightly-angled coin disc inside 9x9 canvas (x=1..7, y=1..7)
    # Slight angle: 1px darker metallic 3D edge on the right side (x=7)
    grid = [
        ".........",  # y=0 (outline)
        "..HHHHd..",  # y=1 top rim
        ".HWMMLDr.",  # y=2 W = 1px white specular highlight!
        ".HMLHMLr.",  # y=3 embossed center diamond/star glint
        ".HLHWLDr.",  # y=4 bright embossed center star
        ".HMLHMLr.",  # y=5
        ".DMLDDrr.",  # y=6 darker lower-right rim
        "..DDrrr..",  # y=7
        ".........",  # y=8 (outline)
    ]
    cmap = {
        "W": WHITE,      # crisp 1px specular highlight
        "H": YEL_HI,     # bright pale gold
        "L": YEL_LT,     # sunlit gold face
        "M": YEL_MD,     # primary rich gold
        "D": YEL_DK,     # darker inner rim / shadow
        "d": YEL_DK,
        "r": YEL_DP,     # dark outer rim & slight-angle 3D right thickness
    }
    c.draw_grid(grid, cmap)
    # Wait: keep ONLY ONE pure white 1-pixel highlight at (2, 2); make center star YEL_HI!
    c.p(4, 4, YEL_HI)
    c.p(4, 3, YEL_HI)
    c.p(4, 5, YEL_DK)
    c.p(3, 4, YEL_HI)
    c.p(5, 4, YEL_DK)
    c.outline(INK, diag=False)
    return c.to_image()


# ============================================================================
# 7. SIX ITEM ICONS (10-13 px each, like card.png, NO floor shadow)
# ============================================================================

def make_icon_brandalarm() -> Image.Image:
    """12x12: red fire-alarm bell with bright highlight, silver center bolt, and metal clapper at bottom."""
    c = Canvas(12, 12)
    grid = [
        "............",  # y=0 outline
        "....HHHH....",  # y=1 top of red dome bell
        "..HHWMMMRR..",  # y=2 W = 1px shine on upper-left dome
        ".HHMMMMMMRR.",  # y=3
        ".HMMMsSMMRD.",  # y=4 metallic center bolt (s/S)
        ".HMMMSSMMRD.",  # y=5
        ".HRMMMMMMRD.",  # y=6
        "..RRMMMMDD..",  # y=7 lower bell curve
        "...DDRRDD...",  # y=8 dark underside lip
        ".....gS.....",  # y=9 metal striker rod
        ".....SS.....",  # y=10 metal clapper hammer ball
        "............",  # y=11 outline
    ]
    cmap = {
        "W": WHITE,
        "H": RED_HI,
        "M": RED_MD,
        "R": RED_DK,
        "D": RED_DP,
        "s": STEEL_HI,
        "S": STEEL_LT,
        "g": STEEL_DK,
    }
    c.draw_grid(grid, cmap)
    c.outline(INK, diag=False)
    return c.to_image()


def make_icon_noodstop() -> Image.Image:
    """12x13: big red emergency-stop mushroom button on a yellow base."""
    c = Canvas(12, 13)
    grid = [
        "............",  # y=0 outline
        "...HHHHHH...",  # y=1 top of big red mushroom cap
        "..HWWMMMMR..",  # y=2 bright specular highlight
        ".HHMMMMMMRR.",  # y=3 wide chunky mushroom dome
        ".HRRRRRRRDD.",  # y=4 shaded mushroom underside rim
        "...DDddDD...",  # y=5 dark button neck / collar
        "..YYYYYYYY..",  # y=6 top surface of yellow switch box
        ".YYyyyyyyKK.",  # y=7 yellow box top bevel + dark corners
        ".YyYYYYYYyK.",  # y=8 yellow base front face
        ".YyYYYYYYyK.",  # y=9
        ".YKKKKKKKKK.",  # y=10 yellow box shaded bottom face
        "..KKKKKKKK..",  # y=11
        "............",  # y=12 outline
    ]
    cmap = {
        "W": WHITE,
        "H": RED_HI,
        "M": RED_MD,
        "R": RED_DK,
        "D": RED_DP,
        "d": DG_DK,
        "Y": YEL_MD,
        "y": YEL_HI,
        "K": YEL_DK,
    }
    c.draw_grid(grid, cmap)
    # Tiny dark corner mounting screws on the yellow base
    c.p(2, 7, DG_DP)
    c.p(9, 7, DG_DP)
    c.p(2, 10, YEL_DP)
    c.p(9, 10, YEL_DP)
    c.outline(INK, diag=False)
    return c.to_image()


def make_icon_koffiepot() -> Image.Image:
    """12x13: glass coffee pot with dark coffee and a black handle."""
    c = Canvas(12, 13)
    grid = [
        "............",  # y=0 outline
        "...gggggg...",  # y=1 black hinged lid top
        "..gDDDDDDg..",  # y=2 lid & left pouring spout lip
        "...SWGGGGkk.",  # y=3 clear glass upper + black handle top
        "..SWGGGGG.k.",  # y=4 clear glass upper + open handle loop
        "..SWGGGGG.k.",  # y=5
        ".SWccccccgk.",  # y=6 coffee surface line inside glass
        ".SWCCcCCcgk.",  # y=7 dark coffee belly + glass reflection
        ".SWCCCCCcgk.",  # y=8
        ".SSCCcCCCkk.",  # y=9 handle attaches back to carafe
        "..SCCCCCcc..",  # y=10 rounded bottom belly
        "...gDDDDg...",  # y=11 dark warming base ring
        "............",  # y=12 outline
    ]
    cmap = {
        "g": DG_LT,      # highlight edge on black plastic lid/handle
        "D": DG_DK,      # dark plastic lid & base
        "k": NIGHT,      # black handle
        "W": WHITE,      # crisp glass reflection
        "S": SHOT,       # pale glass rim highlight
        "G": GLASS_GL,   # clear upper glass
        "c": COF_LT,     # warm coffee surface highlight
        "C": COF_DK,     # rich dark coffee
    }
    c.draw_grid(grid, cmap)
    # Deepen right side of dark coffee for 3D cylindrical curve
    c.p(7, 8, COF_DP)
    c.p(8, 8, COF_DP)
    c.p(7, 9, COF_DP)
    c.p(8, 9, COF_DP)
    c.p(7, 10, COF_DP)
    # Crisp handle highlight so black handle reads clearly next to ink outline
    c.p(10, 4, DG_MD)
    c.p(10, 5, DG_MD)
    c.p(10, 6, DG_MD)
    c.p(10, 7, DG_MD)
    c.outline(INK, diag=False)
    return c.to_image()


def make_icon_teamuitje() -> Image.Image:
    """13x13: festive voucher ticket with a tiny red balloon."""
    c = Canvas(13, 13)
    grid = [
        ".............",  # y=0 outline
        ".......HHH...",  # y=1 tiny festive red balloon top
        "......HWMMR..",  # y=2 balloon shine
        "......HMMMR..",  # y=3 balloon belly
        ".......RDR...",  # y=4 balloon knot
        "........s....",  # y=5 balloon string
        ".YYYYYYYsYY..",  # y=6 notched voucher ticket top
        ".YPPPPPPpPY..",  # y=7 cream voucher interior + perforation dot
        "..PTTTTPpP...",  # y=8 semicircular ticket side notches + festive teal stripe
        ".YPPPPPPpPY..",  # y=9
        ".YKKKKKKpKK..",  # y=10 shaded voucher bottom rim
        ".............",  # y=11 outline
        ".............",  # y=12
    ]
    cmap = {
        "W": WHITE,
        "H": RED_HI,
        "M": RED_MD,
        "R": RED_DK,
        "D": RED_DP,
        "s": STEEL_LT,   # balloon string
        "Y": YEL_HI,     # gold ticket rim top
        "K": YEL_DK,     # gold ticket rim bottom
        "P": PAP_LT,     # festive cream voucher face
        "p": YEL_MD,     # tear-off stub perforation line
        "T": TEAL_MD,    # festive decorative ribbon bar (no text!)
    }
    c.draw_grid(grid, cmap)
    c.p(3, 8, TEAL_HI)
    c.p(6, 8, TEAL_DK)
    c.outline(INK, diag=False)
    return c.to_image()


def make_icon_afwezig() -> Image.Image:
    """13x13: small palm tree on an envelope (out-of-office reply)."""
    c = Canvas(13, 13)
    grid = [
        ".............",  # y=0 outline
        "...GG..GG....",  # y=1 arching palm fronds top
        ".GGLLGGLLGG..",  # y=2 lush palm crown fanning left & right
        ".GM..bb..MG..",  # y=3 drooping frond tips + brown trunk top
        ".....bB......",  # y=4 curved brown palm trunk
        "......bB.....",  # y=5 trunk meets envelope
        ".WWWWbBWWWW..",  # y=6 white envelope top edge
        ".WPdPbbPdPW..",  # y=7 V-flap diagonals
        ".WPPdPPdPPm..",  # y=8
        ".WPPPddPPPm..",  # y=9 V-flap center point
        ".WPPPPPPPPm..",  # y=10
        ".mmmmmmmmmm..",  # y=11 shaded envelope bottom
        ".............",  # y=12 outline
    ]
    cmap = {
        "G": GRN_HI,     # sunlit palm frond tips
        "L": GRN_LT,     # bright palm leaves
        "M": GRN_MD,     # shaded drooping tips
        "b": BRN_LT,     # warm brown palm trunk
        "B": BRN_DK,     # trunk shade
        "W": PAP_HI,     # crisp white envelope top-left
        "P": PAP_LT,     # envelope paper body
        "m": PAP_MD,     # envelope right/bottom shade
        "d": PAP_DK,     # envelope V-flap crease lines
    }
    c.draw_grid(grid, cmap)
    c.outline(INK, diag=False)
    return c.to_image()


def make_icon_staking() -> Image.Image:
    """12x13: small protest sign on a stick, blank sign."""
    c = Canvas(12, 13)
    grid = [
        "............",  # y=0 outline
        ".WWWWWWWWWW.",  # y=1 top edge of blank placard board
        ".WPPPPPPPPP.",  # y=2 crisp blank sign surface (NO text!)
        ".WPPPPPPPPP.",  # y=3
        ".WPPPPPPPPm.",  # y=4
        ".WPPPPPPPPm.",  # y=5
        ".WmmmmmmmmK.",  # y=6 bottom cardboard thickness edge
        ".....bB.....",  # y=7 sturdy wooden picket stick
        ".....bB.....",  # y=8
        ".....bB.....",  # y=9
        ".....bB.....",  # y=10
        ".....bD.....",  # y=11 stick foot
        "............",  # y=12 outline
    ]
    cmap = {
        "W": PAP_HI,     # top-left bright cardboard highlight
        "P": BEIGE_HI,   # warm blank sign board
        "m": BEIGE_MD,   # subtle board shade
        "K": BEIGE_DK,   # bottom-right corner shade
        "b": BRN_HI,     # sunlit left edge of wooden stick
        "B": BRN_MD,     # shaded wooden stick
        "D": BRN_DK,     # stick base
    }
    c.draw_grid(grid, cmap)
    # Subtle mounting staple/nail pixels where stick attaches to placard bottom
    c.p(5, 6, BRN_DK)
    c.p(6, 6, BRN_DP)
    c.outline(INK, diag=False)
    return c.to_image()


# ============================================================================
# VERIFICATION & PREVIEW SHEET
# ============================================================================

def rgb_dist(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def verify_sprite(name: str, img: Image.Image, grounded: bool = True):
    px = img.load()
    w, h = img.size
    unique_rgb = set()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 0:
                if (r, g, b) in FORBIDDEN_RGB:
                    raise AssertionError(f"Forbidden color #{r:02X}{g:02X}{b:02X} in {name} at ({x},{y})")
                # Also guard against orange-ish tones near player orange #FF9F1C and enemy magenta #FF2E88
                if rgb_dist((r, g, b), (0xFF, 0x9F, 0x1C)) < 60:
                    raise AssertionError(f"Too close to player orange #FF9F1C: #{r:02X}{g:02X}{b:02X} in {name} at ({x},{y})")
                if rgb_dist((r, g, b), (0xFF, 0x2E, 0x88)) < 60:
                    raise AssertionError(f"Too close to enemy magenta #FF2E88: #{r:02X}{g:02X}{b:02X} in {name} at ({x},{y})")
                unique_rgb.add((r, g, b))
    for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        assert px[cx, cy][3] == 0, f"{name} corner ({cx},{cy}) not transparent"
    if grounded:
        has_bottom = any(px[x, h - 1][3] > 0 for x in range(w))
        assert has_bottom, f"{name} does not reach bottom row"
    print(f"Verified {name:24s}: {w:2d}x{h:2d}, {len(unique_rgb):2d} RGB colors")


def make_preview(sprites: dict[str, Image.Image]) -> Image.Image:
    """Create out/preview.png: every sprite at 1x and 4x on Helpdesk carpet and dark violet #241638."""
    # Group sprites into 3 tidy rows so everything fits cleanly side-by-side at 1x and 4x
    rows_names = [
        ["vending-snack.png", "vending-snack-lit.png", "vending-empty.png", "vending-coffee.png", "vending-coffee-lit.png"],
        ["counter.png", "envelope.png", "envelope-lit.png", "envelope-open.png"],
        ["coin.png", "icon-brandalarm.png", "icon-noodstop.png", "icon-koffiepot.png", "icon-teamuitje.png", "icon-afwezig.png", "icon-staking.png"],
    ]

    pad_x = 10
    pad_y = 8
    gap_x = 10
    gap_y = 10

    row_dims = []
    for rnames in rows_names:
        rw = sum(sprites[n].width for n in rnames) + gap_x * (len(rnames) - 1)
        rh = max(sprites[n].height for n in rnames)
        row_dims.append((rw, rh))

    panel_w = max(rw for rw, _ in row_dims) + pad_x * 2
    panel_h = sum(rh for _, rh in row_dims) + gap_y * (len(row_dims) - 1) + pad_y * 2

    def build_panel(bg_img: Image.Image) -> Image.Image:
        p = bg_img.copy()
        cy = pad_y
        for rnames, (rw, rh) in zip(rows_names, row_dims):
            cx = pad_x
            for name in rnames:
                sp = sprites[name]
                # Bottom-align each sprite within its row
                p.alpha_composite(sp, (cx, cy + rh - sp.height))
                cx += sp.width + gap_x
            cy += rh + gap_y
        return p

    # Background 1: Helpdesk carpet crop from base.png
    room = Image.open(BASE_ROOM).convert("RGBA")
    carpet_bg = room.crop((100, 80, 100 + panel_w, 80 + panel_h))
    carpet_1x = build_panel(carpet_bg)
    carpet_4x = carpet_1x.resize((panel_w * 4, panel_h * 4), Image.NEAREST)

    # Background 2: Dark violet floor (#241638)
    violet_bg = Image.new("RGBA", (panel_w, panel_h), hx("#241638"))
    violet_1x = build_panel(violet_bg)
    violet_4x = violet_1x.resize((panel_w * 4, panel_h * 4), Image.NEAREST)

    margin = 12
    mid_gap = 12
    total_w = margin * 2 + panel_w + mid_gap + panel_w * 4
    total_h = margin * 2 + (panel_h * 4) * 2 + mid_gap
    sheet = Image.new("RGBA", (total_w, total_h), INK)

    # Top block: Helpdesk carpet (1x on left, 4x on right)
    r1_y = margin
    sheet.paste(carpet_1x, (margin, r1_y + (panel_h * 4 - panel_h) // 2))
    sheet.paste(carpet_4x, (margin + panel_w + mid_gap, r1_y))

    # Bottom block: Dark violet floor #241638 (1x on left, 4x on right)
    r2_y = margin + panel_h * 4 + mid_gap
    sheet.paste(violet_1x, (margin, r2_y + (panel_h * 4 - panel_h) // 2))
    sheet.paste(violet_4x, (margin + panel_w + mid_gap, r2_y))

    return sheet


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sprites = {
        "vending-snack.png": (make_vending_snack("normal"), True),
        "vending-snack-lit.png": (make_vending_snack("lit"), True),
        "vending-empty.png": (make_vending_snack("empty"), True),
        "vending-coffee.png": (make_vending_coffee(False), True),
        "vending-coffee-lit.png": (make_vending_coffee(True), True),
        "counter.png": (make_counter(), True),
        "envelope.png": (make_envelope("normal"), True),
        "envelope-lit.png": (make_envelope("lit"), True),
        "envelope-open.png": (make_envelope("open"), True),
        "coin.png": (make_coin(), False),
        "icon-brandalarm.png": (make_icon_brandalarm(), False),
        "icon-noodstop.png": (make_icon_noodstop(), False),
        "icon-koffiepot.png": (make_icon_koffiepot(), False),
        "icon-teamuitje.png": (make_icon_teamuitje(), False),
        "icon-afwezig.png": (make_icon_afwezig(), False),
        "icon-staking.png": (make_icon_staking(), False),
    }

    images = {}
    for name, (img, grounded) in sprites.items():
        verify_sprite(name, img, grounded=grounded)
        img.save(OUT_DIR / name)
        images[name] = img

    preview = make_preview(images)
    preview.save(OUT_DIR / "preview.png")
    print(f"Wrote {len(images)} sprites + preview.png ({preview.size[0]}x{preview.size[1]}) to {OUT_DIR}")


if __name__ == "__main__":
    main()
