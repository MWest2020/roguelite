#!/usr/bin/env python3
"""Pixel-by-pixel sprite generator for v07 office roguelite item icons and wall props."""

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
FIREWALL = hx(PAL_HEX["firewall"])        # #4DA3FF
ALERT = hx(PAL_HEX["alert"])              # #E5484D
POSSESSED = hx(PAL_HEX["possessed"])      # #2DE2C4
VOID = hx(PAL_HEX["void"])                # #6B3FD8
CYAN = hx(PAL_HEX["glitch-cyan"])         # #00E5FF
COFFEE = hx(PAL_HEX["coffee"])            # #7A4E2D
WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)

# --- Consistent 2-3 shade ramps (matching props-v05 / props-v03) ---

# Steel / brushed silver ramp
STEEL_HI = hx("#E4EAF2")
STEEL_LT = hx("#BCC6D4")
STEEL_MD = WALL                           # #8C93A3
STEEL_DK = hx("#636D7E")
STEEL_DP = SLATE                          # #3B4558

# Dark grey fabric & glossy black ramp
DG_HI = hx("#7A8394")
DG_LT = hx("#586070")
DG_MD = hx("#3E4554")
DG_DK = hx("#292E3A")
DG_DP = NIGHT                             # #1E2230

# Corporate flat paint grey (drab, deliberately dull & matte for paint-over)
CORP_HI = hx("#959CA8")
CORP_MD = hx("#7D8594")
CORP_DK = hx("#646C7A")

# Wood / maple skateboard deck & paint roller handle (well away from #FF9F1C)
BRN_HI = hx("#C7A072")
BRN_LT = hx("#AD8150")
BRN_MD = hx("#8C6239")
BRN_DK = hx("#694424")
BRN_DP = hx("#472C16")

# Red ramp
RED_HI = hx("#F2797E")
RED_MD = ALERT                            # #E5484D
RED_DK = hx("#B32830")
RED_DP = hx("#7A1920")

# Gold / yellow ramp (safe distance from #FF9F1C orange!)
YEL_HI = hx("#FFF6A8")
YEL_LT = hx("#FCE86A")
YEL_MD = hx("#EBCA42")
YEL_DK = hx("#BD9420")
YEL_DP = hx("#876312")

# Electric blue ramp (energy drink can)
EBLU_HI = hx("#7CE8FF")
EBLU_LT = hx("#38B6FF")
EBLU_MD = hx("#1E7CE8")
EBLU_DK = hx("#154CA8")
EBLU_DP = hx("#0F3170")

# Teal ramp (rollerblade boot)
TEAL_HI = hx("#8FFCE8")
TEAL_MD = POSSESSED                       # #2DE2C4
TEAL_DK = hx("#1A9B88")
TEAL_DP = hx("#12695E")

# Cool paper / white shading
PAP_HI = WHITE
PAP_LT = PAPER                            # #F4F1E8
PAP_MD = hx("#D4D8DF")
PAP_DK = hx("#9BA4B5")

# Poster sky & mountain ramp
SKY_HI = hx("#D8F2FF")
SKY_MD = SHOT                             # #A8F0FF
SKY_DK = hx("#7CC6E8")
MTN_HI = hx("#8FA5BD")
MTN_MD = hx("#586C85")
MTN_DK = hx("#364559")

# Rainbow 5-stripe palette (explicitly NO orange and NO magenta/pink!)
RB_RED_HI = hx("#ED5E58")
RB_RED = hx("#D9413A")
RB_RED_DK = hx("#A82B25")

RB_YEL_HI = hx("#FFF080")
RB_YEL = hx("#F2D64B")
RB_YEL_DK = hx("#C9AC2B")

RB_GRN_HI = hx("#7CD994")
RB_GRN = hx("#4FB86A")
RB_GRN_DK = hx("#348A4C")

RB_BLU_HI = hx("#70A8F5")
RB_BLU = hx("#3F7FD9")
RB_BLU_DK = hx("#2B5BA8")

RB_VIO_HI = hx("#9E77E8")
RB_VIO = hx("#7A4FC8")
RB_VIO_DK = hx("#57339C")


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

    def outer_outline(self, col=INK, alpha_thresh: int = 200):
        """Add a 1px outline ONLY on exterior transparent pixels (preserves interior holes like wire mesh)."""
        src = self.buf.copy()
        # Flood-fill transparent pixels from the canvas border to find exterior space
        ext = np.zeros((self.h, self.w), dtype=bool)
        stack = []
        for x in range(self.w):
            for y in (0, self.h - 1):
                if src[y, x, 3] == 0 and not ext[y, x]:
                    ext[y, x] = True
                    stack.append((x, y))
        for y in range(self.h):
            for x in (0, self.w - 1):
                if src[y, x, 3] == 0 and not ext[y, x]:
                    ext[y, x] = True
                    stack.append((x, y))
        while stack:
            cx, cy = stack.pop()
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < self.w and 0 <= ny < self.h and not ext[ny, nx] and src[ny, nx, 3] == 0:
                    ext[ny, nx] = True
                    stack.append((nx, ny))
        for y in range(self.h):
            for x in range(self.w):
                if ext[y, x]:
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.w and 0 <= ny < self.h and src[ny, nx, 3] >= alpha_thresh:
                            self.buf[y, x] = col
                            break

    def to_image(self) -> Image.Image:
        return Image.fromarray(self.buf, mode="RGBA")


def add_halo(img: Image.Image, halo_color=FLUOR_HALO) -> Image.Image:
    """Return a copy of img with a 1px pale fluorescent halo around opaque pixels (matches whiteboard-lit.png)."""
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
# 1. ICON-ROLLERBLADES (14 x 12)
#    One inline skate seen from the side: chunky teal/white boot + row of 4 wheels
# ============================================================================

def make_icon_rollerblades() -> Image.Image:
    c = Canvas(14, 12)
    grid = [
        "..............",  # y=0 outline
        "..WWWW........",  # y=1 padded white ankle cuff top
        "..HTTTD.......",  # y=2 chunky teal high cuff
        "..WWPWW.......",  # y=3 white ankle buckle strap
        "..HTTTMW......",  # y=4 ankle curve + white tongue
        "..HTTTMMW.....",  # y=5 instep + white laces
        "..HTTMMMMWW...",  # y=6 chunky teal boot + white toe highlight
        "..TMMMMMMWWm..",  # y=7 lower boot shell + rounded toe cap
        "..sddddddddg..",  # y=8 dark metallic chassis rail (separates boot from wheels!)
        ".kWskWskWskWs.",  # y=9 row of 4 distinct small wheels (separated by ink k)
        ".kSgkSgkSgkSg.",  # y=10 wheel bottom curves
        "..............",  # y=11 outline
    ]
    cmap = {
        "W": PAP_HI,      # crisp white cuff/strap/toe/wheel glint
        "P": PAP_LT,      # shaded white strap center
        "m": PAP_MD,      # toe underside shade
        "H": TEAL_HI,     # top-left teal highlight
        "T": TEAL_MD,     # primary teal boot
        "M": TEAL_DK,     # shaded teal lower/right
        "D": TEAL_DP,     # deep teal shade
        "s": STEEL_HI,    # bright wheel/frame aluminum highlight
        "S": STEEL_LT,    # mid steel wheel
        "d": STEEL_DP,    # dark slate-steel chassis rail so 4 wheels pop cleanly
        "g": STEEL_DK,    # shaded wheel bottom / rail end
        "k": INK,         # crisp 1px dark separator between the 4 wheels
    }
    c.draw_grid(grid, cmap)
    c.p(3, 8, STEEL_DK)   # subtle metallic highlight along dark rail
    c.p(6, 8, STEEL_DK)
    c.p(9, 8, STEEL_DK)
    c.outline(INK, diag=False)
    return c.to_image()


# ============================================================================
# 2. ICON-BUREAUSTOEL (14 x 13)
#    Dark-grey office chair seat & backrest bolted onto a skateboard deck w/ 2 wheels
# ============================================================================

def make_icon_bureaustoel() -> Image.Image:
    c = Canvas(14, 13)
    grid = [
        "..............",  # y=0 outline
        "..HHG.........",  # y=1 top of curved dark-grey fabric backrest
        "..HGGD........",  # y=2 backrest upper cushion
        "..HGGD........",  # y=3 backrest mid cushion
        "..GGGD........",  # y=4 backrest lower cushion
        "...GD.........",  # y=5 curved chair spine stem
        "...HHGGGGD....",  # y=6 thick padded dark-grey office seat
        "...GGDDDDK....",  # y=7 shaded seat underside
        ".b....sS....L.",  # y=8 upturned maple tail/nose + steel bolted mounting stem!
        "..bbbLLLLBBd..",  # y=9 warm maple wooden skateboard deck
        "...WY....WY...",  # y=10 two visible skateboard wheels (top-left lit)
        "...YM....YM...",  # y=11 wheel shaded bottoms
        "..............",  # y=12 outline
    ]
    cmap = {
        "H": DG_HI,       # top-left fabric highlight
        "G": DG_LT,       # dark-grey office fabric mid
        "D": DG_MD,       # shaded fabric
        "K": DG_DK,       # deep shadow under seat
        "s": STEEL_HI,    # bright steel bolt bracket
        "S": STEEL_DK,    # shaded steel bracket
        "b": BRN_HI,      # sunlit maple wood deck top-left
        "L": BRN_LT,      # warm maple deck mid-light
        "B": BRN_MD,      # maple skateboard deck
        "d": BRN_DK,      # shaded maple right nose
        "W": YEL_HI,      # bright urethane wheel highlight
        "Y": YEL_MD,      # urethane skateboard wheel body
        "M": YEL_DK,      # wheel underside shade
    }
    c.draw_grid(grid, cmap)
    # Visible steel bolt heads right where the chair stem bolts onto the deck
    c.p(6, 9, STEEL_HI)
    c.p(7, 9, STEEL_DK)
    c.outline(INK, diag=False)
    return c.to_image()


# ============================================================================
# 3. ICON-HOVERBOARD (14 x 11)
#    Sleek 2-wheel self-balancing hoverboard in 3/4 diagonal view:
#    glossy black body, two distinct side wheels with gold rims, gold trim & tiny gold light strip
# ============================================================================

def make_icon_hoverboard() -> Image.Image:
    c = Canvas(14, 11)
    # Isometric 3/4 view (board angles smoothly from back-right wheel down to front-left wheel):
    # - Back-right wheel (x=9..12, y=1..5) bulging cleanly above & behind the sleek pinched waist
    # - Sleek pinched glossy-black deck bridging center (x=4..9, y=3..7) with gold trim
    # - Front-left wheel facing 3/4 viewer (x=1..5, y=5..9): crisp round tire + gleaming gold hubcap!
    # - Tiny glowing gold LED light strip along the front-right lower bevel!

    # 1. Back-right wheel & curved glossy fender (x=9..12, y=1..5)
    c.hline(9, 11, 1, DG_HI)        # prominent curved rear wheel arch top
    c.p(10, 1, STEEL_LT)
    c.p(8, 2, DG_HI)
    c.p(9, 2, WHITE)                # specular gloss on rear fender
    c.p(10, 2, YEL_HI)              # crisp gold trim curve on rear wheel arch
    c.p(11, 2, YEL_MD)
    c.p(12, 2, DG_DK)               # rear tire outer edge
    c.p(11, 3, DG_DK)
    c.p(12, 3, NIGHT)
    c.p(10, 3, YEL_MD)              # gold wheel rim hint on rear wheel
    c.p(11, 4, YEL_DK)
    c.p(12, 4, NIGHT)
    c.p(11, 5, NIGHT)               # rear wheel bottom contact
    c.p(10, 5, NIGHT)

    # 2. Pinched sleek glossy-black center deck (x=5..10, y=3..6)
    c.p(6, 3, DG_HI)                # top bevel of pinched center waist
    c.p(7, 3, STEEL_LT)
    c.p(8, 3, DG_MD)
    c.p(9, 3, DG_DK)
    c.p(5, 4, WHITE)                # glossy black specular streak on left footpad
    c.p(6, 4, DG_MD)
    c.p(7, 4, YEL_HI)               # executive gold center self-balancing hinge stripe
    c.p(8, 4, DG_DK)
    c.p(9, 4, DG_DK)
    c.p(10, 4, NIGHT)
    c.p(5, 5, DG_DK)
    c.p(6, 5, DG_DK)
    c.p(7, 5, DG_MD)
    c.p(8, 5, DG_DK)
    c.p(9, 5, NIGHT)

    # Tiny glowing gold LED light strip along front-facing lower bevel (x=6..9, y=6)
    c.p(6, 6, YEL_HI)
    c.p(7, 6, WHITE)                # bright gold-white LED core!
    c.p(8, 6, YEL_HI)
    c.p(9, 6, YEL_MD)
    # Crisp dark bevel under the light strip
    c.p(6, 7, NIGHT)
    c.p(7, 7, NIGHT)
    c.p(8, 7, NIGHT)

    # 3. Front-left rubber wheel & curved glossy fender (x=1..5, y=4..9)
    c.p(3, 4, DG_HI)                # front fender top curve
    c.p(4, 4, STEEL_LT)
    c.p(2, 5, DG_HI)
    c.p(3, 5, STEEL_LT)
    c.p(4, 5, YEL_HI)               # gold trim along front fender edge
    c.p(1, 6, DG_LT)                # tire upper-left tread
    c.p(2, 6, DG_DK)
    c.p(3, 6, YEL_HI)               # round gold hubcap top
    c.p(4, 6, YEL_MD)
    c.p(5, 6, DG_DK)
    c.p(1, 7, DG_MD)                # tire left tread
    c.p(2, 7, YEL_HI)               # gold hubcap left
    c.p(3, 7, WHITE)                # tiny hubcap gleam
    c.p(4, 7, YEL_DK)               # gold hubcap right
    c.p(5, 7, NIGHT)                # tire right edge
    c.p(1, 8, NIGHT)                # tire lower-left tread
    c.p(2, 8, DG_DK)
    c.p(3, 8, YEL_DK)               # lower gold rim
    c.p(4, 8, NIGHT)
    c.p(5, 8, NIGHT)
    c.p(2, 9, NIGHT)                # tire bottom contact patch
    c.p(3, 9, DG_DK)
    c.p(4, 9, NIGHT)

    c.outline(INK, diag=False)
    return c.to_image()


# ============================================================================
# 4. ICON-DEPLOYSAP (11 x 13)
#    Tall slim energy-drink can: electric blue & silver, white lightning zigzag, pull tab
# ============================================================================

def make_icon_deploysap() -> Image.Image:
    c = Canvas(11, 13)
    # Crisp flat-topped slim aluminum cylinder (x=2..8, 7px wide) with distinct popped pull-tab!
    grid = [
        "...........",  # y=0 outline
        ".....sSk...",  # y=1 offset silver pull-tab popped slightly up on top-right!
        "..WSSSSgg..",  # y=2 crisp flat aluminum lid rim
        "..WsSSMMg..",  # y=3 silver top band / shoulder
        "..hBMMWDD..",  # y=4 electric blue body + lightning top tip
        "..hBMWMDD..",  # y=5 lightning upper slash
        "..hBWWWDD..",  # y=6 crisp lightning horizontal jog!
        "..hBMMWDD..",  # y=7 lightning lower slash
        "..hBMWDDD..",  # y=8 lightning bottom point
        "..hBMMDDD..",  # y=9 lower electric blue body
        "..WSSssgg..",  # y=10 metallic silver lower stripe
        "...SSSgd...",  # y=11 slightly tapered flat aluminum base rim
        "...........",  # y=12 outline
    ]
    cmap = {
        "W": WHITE,       # pure white lightning-zigzag + bright aluminum glint
        "s": STEEL_HI,    # bright silver
        "S": STEEL_LT,    # brushed silver
        "g": STEEL_MD,    # shaded silver
        "d": STEEL_DK,    # deep silver base shade
        "k": DG_MD,       # pull-tab ring edge
        "h": EBLU_HI,     # bright electric-cyan left specular stripe on blue can
        "B": EBLU_LT,     # electric blue sunlit side
        "M": EBLU_MD,     # deep electric blue body (high contrast behind white bolt!)
        "D": EBLU_DK,     # deep cobalt right cylinder shade
    }
    c.draw_grid(grid, cmap)
    # Make top silver lid crisp & unmistakable (y=2..3)
    c.p(2, 2, STEEL_HI)
    c.p(3, 2, WHITE)
    c.p(4, 2, STEEL_HI)
    c.p(5, 2, STEEL_LT)
    c.p(6, 2, STEEL_MD)
    c.p(7, 2, STEEL_DK)
    c.p(8, 2, STEEL_DP)
    # Darken right cylinder edge (x=8) for crisp metallic cylindrical roundness
    for y in range(4, 10):
        c.p(8, y, EBLU_DP)
    # Razor-sharp white lightning-zigzag bolt (zero blurry cyan neighbors!)
    # (6,4) -> (5,5) -> (4,6),(5,6),(6,6) -> (5,7) -> (4,8) -> (3,9)
    for y in range(4, 10):
        for x in range(3, 8):
            c.p(x, y, EBLU_LT if x == 3 else (EBLU_MD if x <= 6 else EBLU_DK))
    for lx, ly in ((6, 4), (5, 5), (4, 6), (5, 6), (6, 6), (5, 7), (4, 8), (3, 9)):
        c.p(lx, ly, WHITE)
    # Subtle silver diagonal accent on lower-right to reinforce blue & silver energy can look
    c.p(7, 9, STEEL_LT)
    c.p(8, 9, STEEL_DK)
    c.outline(INK, diag=False)
    return c.to_image()


# ============================================================================
# 5. ICON-WINKELWAGEN (14 x 13)
#    Small steel shopping cart (3/4 view): wire basket, handle, 2 wheels, front wheel crooked!
# ============================================================================

def make_icon_winkelwagen() -> Image.Image:
    c = Canvas(14, 13)
    # Red supermarket handle grip at upper-left (x=1..2, y=1) + angled steel push-bar (x=2..3, y=2)
    c.p(1, 1, RED_HI)
    c.p(2, 1, RED_MD)
    c.p(2, 2, WHITE)
    c.p(3, 2, STEEL_HI)

    # Wire basket (x=3..12, y=3..7), gently tapered toward front-bottom
    # Bright chrome top rim wire (y=3, x=3..12)
    c.hline(3, 12, 3, STEEL_HI)
    c.p(3, 3, WHITE)
    c.p(4, 3, WHITE)
    c.p(12, 3, STEEL_LT)

    # Middle horizontal wire (y=5, x=4..11)
    c.hline(4, 11, 5, STEEL_LT)
    c.p(4, 5, WHITE)
    c.p(5, 5, STEEL_HI)
    c.p(11, 5, STEEL_MD)

    # Bottom basket wire frame (y=7, x=4..11)
    c.hline(4, 11, 7, STEEL_MD)
    c.p(4, 7, STEEL_HI)
    c.p(5, 7, STEEL_LT)
    c.p(11, 7, STEEL_DK)

    # Vertical/sloped steel wire struts
    c.p(3, 4, WHITE)
    c.p(4, 4, STEEL_HI)
    c.p(4, 6, STEEL_HI)
    c.p(6, 4, STEEL_HI)
    c.p(6, 6, STEEL_LT)
    c.p(8, 4, STEEL_LT)
    c.p(8, 6, STEEL_MD)
    c.p(10, 4, STEEL_LT)
    c.p(10, 6, STEEL_DK)
    c.p(12, 4, STEEL_MD)
    c.p(11, 5, STEEL_MD)
    c.p(11, 6, STEEL_DK)

    # Dark recessed basket interior gaps so chrome wire grid pops on BOTH carpet & dark violet
    for gx, gy in ((5, 4), (7, 4), (9, 4), (11, 4), (5, 6), (7, 6), (9, 6)):
        c.p(gx, gy, NIGHT)

    # Rear angled leg & bottom steel chassis rail (y=8..9)
    c.p(4, 8, STEEL_HI)
    c.p(5, 8, STEEL_DK)
    c.hline(4, 10, 9, STEEL_LT)
    c.p(4, 9, WHITE)
    c.p(9, 9, STEEL_MD)
    c.p(10, 9, STEEL_DK)

    # Rear caster wheel (neat, straight, grounded at x=4..5, y=10..11)
    c.p(4, 10, STEEL_HI)
    c.p(5, 10, DG_LT)
    c.p(4, 11, DG_MD)
    c.p(5, 11, NIGHT)

    # Front caster wheel (VISIBLY CROOKED! Bent caster stem angled right at (10,10),
    # wheel cocked outward & slightly tilted up at x=11..12, y=9..10 -> wonky shopping-cart wheel!)
    c.p(10, 10, STEEL_HI)  # bent fork
    c.p(11, 10, DG_LT)     # wheel splayed diagonally outward
    c.p(12, 9, DG_HI)      # wheel top edge kicked up/out!
    c.p(12, 10, DG_MD)     # cocked wheel outer rim
    c.p(11, 11, NIGHT)     # askew tire touchpoint

    c.outline(INK, diag=False)
    return c.to_image()


# ============================================================================
# 6. POSTER & POSTER-LIT (18 x 22)
#    Framed motivational office poster: thin dark frame, pale background,
#    mountain peak + tiny flag, 3 grey caption bars (NO text/letters/digits)
# ============================================================================

def make_poster(lit: bool = False) -> Image.Image:
    c = Canvas(18, 22)

    # Leave 1px transparent border (x=0,17; y=0,21) for -lit halo; ink at x=1..16, y=1..20
    # Thin 1px dark frame at x=2..15, y=2..19
    frame_hi = STEEL_LT if lit else DG_LT
    frame_md = DG_LT if lit else DG_MD
    frame_dk = DG_MD if lit else DG_DK
    c.rect(2, 2, 15, 19, frame_md)
    c.hline(2, 15, 2, frame_hi)
    c.vline(2, 2, 19, frame_hi)
    c.hline(2, 15, 19, frame_dk)
    c.vline(15, 2, 19, frame_dk)
    c.p(2, 2, WHITE if lit else DG_HI)
    c.p(15, 19, NIGHT)

    # Pale paper poster mat inside frame (x=3..14, y=3..18 -> 12x16)
    bg_hi = WHITE
    bg_md = WHITE if lit else PAP_LT
    bg_sh = PAP_LT if lit else PAP_MD
    c.rect(3, 3, 14, 18, bg_md)
    c.hline(3, 14, 3, bg_hi)
    c.vline(3, 3, 18, bg_hi)
    c.hline(3, 14, 18, bg_sh)
    c.vline(14, 3, 18, bg_sh)

    # --- Motivational artwork box (x=4..13, y=4..12 -> 10x9) ---
    sky_top = SKY_HI
    sky_mid = SKY_HI if lit else SKY_MD
    sky_bot = SKY_MD if lit else SKY_DK
    c.rect(4, 4, 13, 12, sky_mid)
    c.hline(4, 13, 4, sky_top)
    c.hline(4, 13, 5, sky_top)
    c.hline(4, 13, 12, sky_bot)

    # Crisp 2x2 warm yellow sun disc in upper-left sky (stays readable in both normal & lit!)
    c.rect(5, 5, 6, 6, YEL_MD if lit else YEL_LT)
    c.p(5, 5, YEL_HI)

    # Secondary small left ridge (x=4..7, y=9..12)
    c.p(5, 9, MTN_HI)
    c.hline(4, 6, 10, MTN_HI)
    c.p(6, 10, MTN_MD)
    c.hline(4, 7, 11, MTN_MD)
    c.p(4, 11, MTN_HI)
    c.hline(4, 7, 12, MTN_DK)

    # Main bold motivational mountain peak (summit at x=9, y=6; base x=5..13, y=12)
    mtn_l = STEEL_LT if lit else MTN_HI
    mtn_m = MTN_HI if lit else MTN_MD
    mtn_r = MTN_MD if lit else MTN_DK
    # Crisp snowcap at summit (y=6..7)
    c.p(9, 6, WHITE)
    c.p(8, 7, WHITE)
    c.p(9, 7, PAP_HI if lit else PAP_LT)
    c.p(10, 7, PAP_MD)
    # Lit left slope & shaded right slope (y=8..12)
    for dy, (xl, xr) in enumerate([(7, 11), (7, 11), (6, 12), (6, 13), (5, 13)], start=8):
        for x in range(xl, xr + 1):
            if x < 9:
                c.p(x, dy, mtn_l)
            elif x == 9:
                c.p(x, dy, mtn_m)
            else:
                c.p(x, dy, mtn_r)
    c.p(8, 8, WHITE if lit else PAP_LT)

    # Tiny bright red motivational flag planted on the summit (pole x=9, y=4..5; pennant x=10..11, y=4)
    c.vline(9, 4, 5, DG_DK)
    c.p(10, 4, RED_HI if lit else RED_MD)
    c.p(11, 4, RED_MD if lit else RED_DK)

    # --- Three neat grey caption bars below the picture (NO text, NO letters, NO digits!) ---
    bar_dk = SLATE if lit else DG_MD
    bar_md = STEEL_DK if lit else STEEL_MD
    bar_lt = STEEL_MD if lit else PAP_DK
    c.hline(5, 12, 14, bar_dk)   # main title bar
    c.hline(4, 13, 16, bar_md)   # subtitle line 1
    c.hline(6, 11, 17, bar_lt)   # shorter centered subtitle line 2

    c.outline(INK, diag=False)
    img = c.to_image()
    if lit:
        img = add_halo(img, FLUOR_HALO)
    return img


# ============================================================================
# 7. RAINBOW & RAINBOW-LIT (22 x 22)
#    Rounded square corporate plaque (~20x18) with 5-stripe rainbow arc logo
#    (red, yellow, green, blue, violet — NO orange/magenta), right half crudely
#    painted over in flat corporate grey with visible jagged brush edge, and a
#    tiny paint roller leaning against the bottom of the plaque!
# ============================================================================

def make_rainbow(lit: bool = False) -> Image.Image:
    c = Canvas(22, 22)

    # Rounded square plaque: x=2..19 (18px interior -> 20px w/ ink), y=2..17 (16px interior -> 18px w/ ink!)
    plaque_hi = WHITE
    plaque_bg = WHITE if lit else PAP_LT
    plaque_sh = PAP_LT if lit else PAP_MD

    for y in range(2, 18):
        for x in range(2, 20):
            if (x in (2, 19)) and (y in (2, 17)):
                continue
            c.p(x, y, plaque_bg)

    # Subtle top-left bevel highlight & bottom-right edge shadow on plaque
    c.hline(3, 18, 2, plaque_hi)
    c.vline(2, 3, 16, plaque_hi)
    c.hline(3, 18, 17, plaque_sh)
    c.vline(19, 3, 16, plaque_sh)

    # --- Five-stripe rainbow arc centered on the plaque (cx=10.5, cy=13.5) ---
    # 5 distinct stripes: Red (#D9413A), Yellow (#F2D64B), Green (#4FB86A), Blue (#3F7FD9), Violet (#7A4FC8)
    cx, cy = 10.5, 13.5
    stripes = [
        (5.6, 6.8, RB_RED_HI if lit else RB_RED, RB_RED if lit else RB_RED_DK),
        (4.6, 5.6, RB_YEL_HI if lit else RB_YEL, RB_YEL if lit else RB_YEL_DK),
        (3.6, 4.6, RB_GRN_HI if lit else RB_GRN, RB_GRN if lit else RB_GRN_DK),
        (2.6, 3.6, RB_BLU_HI if lit else RB_BLU, RB_BLU if lit else RB_BLU_DK),
        (1.6, 2.6, RB_VIO_HI if lit else RB_VIO, RB_VIO if lit else RB_VIO_DK),
    ]
    for y in range(5, 15):
        for x in range(3, 19):
            dy = (y - cy) if y <= 13 else 0.0
            dx = x - cx
            r = math.sqrt(dx * dx + dy * dy)
            for r0, r1, col_hi, col_dk in stripes:
                if r0 < r <= r1:
                    col = col_hi if (dx + dy) < 1.5 else col_dk
                    c.p(x, y, col)
                    break

    # --- Crude flat corporate-grey paint-over on the RIGHT HALF with jagged brush edge! ---
    brush_edge_x = {
        2: 12,
        3: 11,
        4: 10,
        5: 11,
        6: 12,   # tiny red/yellow arc peeking slightly past center before grey cuts across!
        7: 11,
        8: 10,
        9: 11,
        10: 10,
        11: 11,
        12: 12,
        13: 11,
        14: 10,
        15: 11,
        16: 12,
        17: 12,
    }
    paint_md = CORP_HI if lit else CORP_MD
    paint_dk = CORP_MD if lit else CORP_DK
    paint_hi = STEEL_LT if lit else CORP_HI

    for y, x_start in brush_edge_x.items():
        x_max = 18 if y in (2, 17) else 19
        for x in range(x_start, x_max + 1):
            if x == x_start:
                # Visible uneven wet brush/roller edge
                c.p(x, y, paint_dk if y % 2 == 0 else paint_hi)
            elif x == x_max or y == 17:
                c.p(x, y, paint_dk)
            else:
                c.p(x, y, paint_md)

    # Extra rough roller streak & tiny wet grey paint drip near bottom-center
    c.p(10, 6, paint_md)
    c.p(11, 16, paint_dk)
    c.p(11, 17, paint_dk)

    # --- Tiny paint roller leaning against the bottom-right of the plaque (x=12..18, y=15..20) ---
    # Dark ink separation directly behind/around the roller cylinder so it pops off the grey paint!
    c.hline(13, 17, 14, INK)
    c.p(12, 15, INK)
    c.p(12, 16, INK)
    c.p(18, 15, INK)
    c.p(18, 16, INK)
    c.hline(13, 16, 17, INK)

    # Wet grey-paint-coated fuzzy roller drum (x=13..17, y=15..16)
    c.hline(13, 17, 15, WHITE if lit else STEEL_HI)   # wet top sheen on roller cylinder
    c.hline(13, 17, 16, CORP_HI if lit else CORP_MD)  # paint-soaked cylindrical roller barrel
    c.p(17, 15, STEEL_LT)
    c.p(17, 16, CORP_DK)                              # shaded right roller endcap

    # Bent metal wire frame curving from right cap of roller down-left to handle
    c.p(18, 16, STEEL_HI)
    c.p(18, 17, STEEL_MD)
    c.p(17, 17, STEEL_HI)
    c.p(16, 18, STEEL_LT)

    # Short warm brown wooden handle leaning diagonally against the bottom of the plaque
    c.p(15, 18, BRN_HI)
    c.p(14, 19, BRN_HI)
    c.p(15, 19, BRN_MD)
    c.p(13, 20, BRN_MD)
    c.p(14, 20, BRN_DK)

    c.outline(INK, diag=False)
    img = c.to_image()
    if lit:
        img = add_halo(img, FLUOR_HALO)
    return img


# ============================================================================
# VERIFICATION & PREVIEW SHEET
# ============================================================================

def rgb_dist(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def verify_sprite(name: str, img: Image.Image, allow_halo: bool = False):
    px = img.load()
    w, h = img.size
    unique_rgb = set()
    alphas = set()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            alphas.add(a)
            if a > 0:
                if (r, g, b) in FORBIDDEN_RGB:
                    raise AssertionError(f"Forbidden color #{r:02X}{g:02X}{b:02X} in {name} at ({x},{y})")
                if rgb_dist((r, g, b), (0xFF, 0x9F, 0x1C)) < 60:
                    raise AssertionError(f"Too close to player orange #FF9F1C: #{r:02X}{g:02X}{b:02X} in {name} at ({x},{y})")
                if rgb_dist((r, g, b), (0xFF, 0x2E, 0x88)) < 60:
                    raise AssertionError(f"Too close to enemy magenta #FF2E88: #{r:02X}{g:02X}{b:02X} in {name} at ({x},{y})")
                unique_rgb.add((r, g, b))
    allowed_alphas = {0, 220, 255} if allow_halo else {0, 255}
    assert alphas.issubset(allowed_alphas), f"{name} unexpected alpha values {alphas} (possible AA)"
    for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        assert px[cx, cy][3] == 0, f"{name} corner ({cx},{cy}) not transparent"
    print(f"Verified {name:24s}: {w:2d}x{h:2d}, {len(unique_rgb):2d} RGB colors, alphas={sorted(alphas)}")


def make_preview(sprites: dict[str, Image.Image]) -> Image.Image:
    """Create out/preview.png: every sprite at 1x and 4x on Helpdesk carpet, dark violet #241638,
    plus wall props on the Helpdesk back wall."""
    rows_names = [
        ["icon-rollerblades.png", "icon-bureaustoel.png", "icon-hoverboard.png", "icon-deploysap.png", "icon-winkelwagen.png"],
        ["poster.png", "poster-lit.png", "rainbow.png", "rainbow-lit.png"],
    ]

    pad_x = 10
    pad_y = 8
    gap_x = 12
    gap_y = 10

    row_dims = []
    for rnames in rows_names:
        rw = sum(sprites[n].width for n in rnames) + gap_x * (len(rnames) - 1)
        rh = max(sprites[n].height for n in rnames)
        row_dims.append((rw, rh))

    panel_w = max(rw for rw, _ in row_dims) + pad_x * 2
    panel_h = sum(rh for _, rh in row_dims) + gap_y * (len(row_dims) - 1) + pad_y * 2

    def build_panel(bg_img: Image.Image, r_list=rows_names, dims=row_dims) -> Image.Image:
        p = bg_img.copy()
        cy = pad_y
        for rnames, (rw, rh) in zip(r_list, dims):
            cx = pad_x
            for name in rnames:
                sp = sprites[name]
                p.alpha_composite(sp, (cx, cy + rh - sp.height))
                cx += sp.width + gap_x
            cy += rh + gap_y
        return p

    room = Image.open(BASE_ROOM).convert("RGBA")

    # Block 1: Helpdesk carpet crop from base.png
    carpet_bg = room.crop((100, 90, 100 + panel_w, 90 + panel_h))
    carpet_1x = build_panel(carpet_bg)
    carpet_4x = carpet_1x.resize((panel_w * 4, panel_h * 4), Image.NEAREST)

    # Block 2: Dark violet floor (#241638)
    violet_bg = Image.new("RGBA", (panel_w, panel_h), hx("#241638"))
    violet_1x = build_panel(violet_bg)
    violet_4x = violet_1x.resize((panel_w * 4, panel_h * 4), Image.NEAREST)

    # Block 3: Wall props hung on a clean Helpdesk back-wall strip cropped from base.png (y=18..54)
    wall_row = [["poster.png", "poster-lit.png", "rainbow.png", "rainbow-lit.png"]]
    wall_h = 36
    wall_dims = [(row_dims[1][0], row_dims[1][1])]
    # Clean bare wall tile from base.png (x=24..86, y=18..54 -> no lights/clock/board)
    wall_tile = room.crop((24, 18, 86, 18 + wall_h))
    wall_crop = Image.new("RGBA", (panel_w, wall_h))
    for wx in range(0, panel_w, wall_tile.width):
        wall_crop.paste(wall_tile, (wx, 0))
    wall_1x = build_panel(wall_crop, r_list=wall_row, dims=wall_dims)
    wall_4x = wall_1x.resize((panel_w * 4, wall_h * 4), Image.NEAREST)

    margin = 12
    mid_gap = 12
    total_w = margin * 2 + panel_w + mid_gap + panel_w * 4
    total_h = margin * 2 + panel_h * 4 + mid_gap + panel_h * 4 + mid_gap + wall_h * 4
    sheet = Image.new("RGBA", (total_w, total_h), INK)

    y = margin
    sheet.paste(carpet_1x, (margin, y + (panel_h * 4 - panel_h) // 2))
    sheet.paste(carpet_4x, (margin + panel_w + mid_gap, y))

    y += panel_h * 4 + mid_gap
    sheet.paste(violet_1x, (margin, y + (panel_h * 4 - panel_h) // 2))
    sheet.paste(violet_4x, (margin + panel_w + mid_gap, y))

    y += panel_h * 4 + mid_gap
    sheet.paste(wall_1x, (margin, y + (wall_h * 4 - wall_h) // 2))
    sheet.paste(wall_4x, (margin + panel_w + mid_gap, y))

    return sheet


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sprites = {
        "icon-rollerblades.png": (make_icon_rollerblades(), False),
        "icon-bureaustoel.png": (make_icon_bureaustoel(), False),
        "icon-hoverboard.png": (make_icon_hoverboard(), False),
        "icon-deploysap.png": (make_icon_deploysap(), False),
        "icon-winkelwagen.png": (make_icon_winkelwagen(), False),
        "poster.png": (make_poster(lit=False), False),
        "poster-lit.png": (make_poster(lit=True), True),
        "rainbow.png": (make_rainbow(lit=False), False),
        "rainbow-lit.png": (make_rainbow(lit=True), True),
    }

    images = {}
    for name, (img, allow_halo) in sprites.items():
        verify_sprite(name, img, allow_halo=allow_halo)
        img.save(OUT_DIR / name)
        images[name] = img

    preview = make_preview(images)
    preview.save(OUT_DIR / "preview.png")
    print(f"Wrote {len(images)} sprites + preview.png ({preview.size[0]}x{preview.size[1]}) to {OUT_DIR}")


if __name__ == "__main__":
    main()
