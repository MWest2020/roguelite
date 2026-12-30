#!/usr/bin/env python3
"""Room look "queue" for floor 16, the Hold Queue (docs/plans/lore-q3.md section 5), and its props
and canteen host, drawn straight in the finished v0.17 style A (art/v017/CONTRACT.md section 3),
except that this floor is light: a waiting room, not a cave.

Past the portal there is no building: a dark violet void. The shell (the HUD band at the top, the
two side walls, the dark rows under the floor) is room/lab/base.png's, so the playable rectangle,
the door gaps and the back wall's foot (y 59) are exactly those of every other look. On it:
  - the back wall band (rows 18-56) is a dark nebula wall: dithered violet and magenta clouds,
    small stars, a faint dotted grid and one flat "held line" with a small blip now and then;
  - the floor is institutional waiting-room vinyl, wall to wall over the whole walkable rectangle
    (no void and no gaps inside the walls: the void shows only in the back wall band and beyond the
    walls): large 24 px tiles in a checker of two cool lilac greys (field luma ~0.59, the carpet
    was ~0.165; until the art pass of 28 Dec 2026 a cream and a grey-blue, see VINYL_A) with fine chips, a one pixel seam and each tile a hair lighter or darker, a slate
    border band 8 px wide along every wall (a darker cove against the wall, a light inlay stripe),
    heel scuffs and worn paths between the doors where the wax is walked off (duller, lower
    contrast, solid inside and dithered at the edge). Pink 8 px enemy dots stay clear on it by
    hue and saturation (pink luma ~0.46);
  - fragments of earlier floors float in front of the nebula wall, out of reach, each on a broken
    slab of its own floor: the helpdesk desk with its monitor (grey-blue carpet tile), HR's potted
    plant (warm wood), a boardroom chair (dark parquet), the roof's satellite dish (gravel), and a
    little drifting paper and mugs;
  - per base: other fragments in other places, and more wear (base: two faint paths and a few
    scuffs; base-1: two worn paths, more scuffs, two dried cup rings, one chipped tile corner;
    base-2: three paths (the third from the front door to the right side door), the most scuffs,
    two rings, two chipped corners and one replaced tile in a newer, greyer tone).
The props and the host:
  - props/queue-sign.png (72 x 22): a hanging queue display, a dark LCD in a thin beige frame on
    two short chains. The LCD's clear area, one flat colour for the game's own pixel text, is
    x 4-67, y 7-18 (64 x 12).
  - props/queue-magazines.png (20 x 10): an old stack of four magazines, the top one dog-eared.
  - props/queue-plant.png (16 x 22): a dying office plant, two leaves fallen.
  - characters/npc-piper.png (172 x 61, 4 frames of 43 x 61, the layout of npc-hoofd-rnd.png): a
    hold-music piper on his break: a speaker box on a tripod with a face on its grille, a paper
    coffee cup on a gooseneck arm, a set of panpipes hung on the pole, his own plug pulled out and
    lying on the floor. Frames: idle (half-lidded), a sideways look with steam, a sip (eyes shut),
    a hum (a small note pictogram over him).
No letters or digits in any of it; nothing rotated (the legs and the dish are drawn as they are).

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/build.py [check dir]

With a check dir it also writes floor-check-base{0,1,2}.png (each bare base at 2x),
q16-check-base{0,1,2}.png (each base at 2x with doors, the front wall, two back-wall props and the
R&D head standing on the floor), q16-check-sign.png and
q16-check-host.png (the piper beside npc-hoofd-rnd.png, 4x).

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images.
The vinyl floor replaced the carpet the same day, after review ("reads like a cave rather than a
waiting room"). The floor's colours were re-graded by Claude (claude-fable-5-2), 28 Dec 2026 (the
art pass, docs/plans/lore-q3.md section 25): cool lilac greys instead of cream and grey-blue; the
lane runners are art/queue-room/lanes.py. Every random draw uses a fixed seed, so a second run
gives the same bytes.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "themes" / "b_helpdesk"
SHELL = THEME / "room" / "lab"
OUT = THEME / "room" / "queue"
W, H = 480, 270
HUD, WALL_BOTTOM, SIDE, SLANT, FLOOR_BOTTOM = 18, 56, 12, 8, 264
INK = (20, 18, 28)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=float) / 16.0
TOP_DOOR = (221, 259)                # the back door's 34 px plus a margin: no fragment behind it
SIDE_DOOR_Y, DOOR_X = 152, 240

VOID = np.array([13, 9, 24], float)
NEB_V = np.array([38, 20, 64], float)
NEB_M = np.array([58, 22, 70], float)
NEB_B = np.array([20, 24, 62], float)



# ---------------------------------------------------------------------------------------- helpers

def side_w(y):
    return SIDE + round(SLANT * (FLOOR_BOTTOM - y) / (FLOOR_BOTTOM - HUD))


def floor_mask():
    m = np.zeros((H, W), bool)
    for y in range(WALL_BOTTOM + 1, FLOOR_BOTTOM):
        s = side_w(y)
        m[y, s:W - s] = True
    return m


def wall_mask():
    m = np.zeros((H, W), bool)
    for y in range(HUD + 1, WALL_BOTTOM + 1):
        s = side_w(y)
        m[y, s + 1:W - s - 1] = True
    return m


def hashf(x, y, seed):
    """A per-pixel hash in [0, 1)."""
    x = np.asarray(x, np.int64)
    y = np.asarray(y, np.int64)
    h = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65536.0


def noise2(seed, cell, w=W, h=H):
    rng = np.random.default_rng(seed)
    g = rng.random((h // cell + 3, w // cell + 3)).astype(np.float32)
    im = Image.fromarray(g, "F").resize(((w // cell + 3) * cell, (h // cell + 3) * cell), Image.BICUBIC)
    return np.asarray(im)[cell:cell + h, cell:cell + w]


def noise1(seed, n, cell):
    rng = np.random.default_rng(seed)
    g = rng.random(n // cell + 3)
    xs = np.arange(n) / cell
    i = xs.astype(int)
    t = xs - i
    t = t * t * (3 - 2 * t)
    return g[i] * (1 - t) + g[i + 1] * t


def luma(c):
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def shift(m, dy, dx):
    """m moved by (dy, dx), the edges filled with False."""
    out = np.zeros_like(m)
    ys = slice(max(dy, 0), m.shape[0] + min(dy, 0))
    yd = slice(max(-dy, 0), m.shape[0] + min(-dy, 0))
    xs = slice(max(dx, 0), m.shape[1] + min(dx, 0))
    xd = slice(max(-dx, 0), m.shape[1] + min(-dx, 0))
    out[ys, xs] = m[yd, xd]
    return out


def erode(m, n):
    for _ in range(n):
        m = m & shift(m, 1, 0) & shift(m, -1, 0) & shift(m, 0, 1) & shift(m, 0, -1)
    return m


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def px(a, x, y, c):
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*c, 255)


def rect(a, x0, y0, x1, y1, c):
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, a.shape[1] - 1), min(y1, a.shape[0] - 1)
    if x1 < x0 or y1 < y0:
        return
    a[y0:y1 + 1, x0:x1 + 1] = (*c, 255)


def hline(a, x0, x1, y, c):
    rect(a, x0, y, x1, y, c)


def vline(a, x, y0, y1, c):
    rect(a, x, y0, x, y1, c)


def ellipse(a, cx, cy, rx, ry, c):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        d = 1 - ((y - cy) / ry) ** 2 if ry > 0 else 0
        if d < 0:
            continue
        hw = rx * math.sqrt(d)
        rect(a, int(round(cx - hw)), y, int(round(cx + hw)), y, c)


def line(a, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        x = int(round(x0 + (x1 - x0) * i / n))
        y = int(round(y0 + (y1 - y0) * i / n))
        rect(a, x, y, x + w - 1, y, c)


def outline(a, col=INK):
    m = a[..., 3] > 0
    n = shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
    out = a.copy()
    out[n & ~m] = (*col, 255)
    return out


def paste(dst, src, x, y):
    """Alpha-over a sprite (alpha 0 or 255) onto an opaque RGBA array at its top left (x, y)."""
    h, w = src.shape[:2]
    m = src[..., 3] > 0
    region = dst[y:y + h, x:x + w]
    region[m] = src[m]


# --------------------------------------------------------------------------------- the back wall

def nebula_wall(a, seed):
    """The back wall band: void with dithered nebula clouds, stars, a faint grid, the held line."""
    wm = wall_mask()
    Y, X = np.mgrid[0:H, 0:W]
    n1 = noise2(seed * 11 + 1, 26)
    n2 = noise2(seed * 11 + 2, 9)
    n3 = noise2(seed * 11 + 3, 40)
    v = np.clip((n1 * 0.7 + n2 * 0.3 - 0.35) * 1.9, 0, 1)
    lev = np.floor(v * 3 + BAYER[Y % 4, X % 4]) / 3.0          # four dithered levels
    lev = np.clip(lev, 0, 1)
    tint = np.where((n3 > 0.55)[..., None], NEB_M, np.where((n3 < 0.35)[..., None], NEB_B, NEB_V))
    col = VOID * (1 - lev[..., None]) + tint * lev[..., None]
    # the faint grid: dotted lines every 16 px, a step lighter
    grid = (((X - 4) % 16 == 0) & (Y % 2 == 0)) | (((Y - 21) % 12 == 0) & (X % 2 == 0))
    col = np.where(grid[..., None], col * 0.7 + np.array([84, 66, 130]) * 0.3, col)
    # the held line: flat, with a small blip every 64 px
    held = np.zeros((H, W), bool)
    held[37, :] = True
    for bx in range(30 + seed * 9, W - 6, 64):
        held[37, bx:bx + 3] = False
        held[36, bx] = held[36, bx + 2] = True
        held[35, bx + 1] = True
        held[38, bx + 3] = True
    col = np.where(held[..., None], col * 0.55 + np.array([120, 96, 176]) * 0.45, col)
    # stars
    h = hashf(X, Y, 40 + seed)
    col = np.where((h < 0.010)[..., None], np.array([96, 84, 140.0]), col)
    col = np.where((h < 0.0022)[..., None], np.array([176, 166, 214.0]), col)
    a[wm, :3] = col[wm].astype(np.uint8)
    # a bright star or two with a cross
    rng = np.random.default_rng(90 + seed)
    for _ in range(3):
        sx, sy = int(rng.integers(30, W - 30)), int(rng.integers(23, 50))
        if TOP_DOOR[0] - 4 <= sx <= TOP_DOOR[1] + 4:
            continue
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            a[sy + dy, sx + dx, :3] = (210, 200, 240) if (dx, dy) == (0, 0) else (120, 108, 170)
    # its edges: an ink line under the HUD band and at both ends, a dim rim and the foot
    for y in range(HUD, WALL_BOTTOM + 1):
        s = side_w(y)
        a[y, s, :3] = INK
        a[y, W - s - 1, :3] = INK
    a[HUD, side_w(HUD):W - side_w(HUD), :3] = INK
    a[WALL_BOTTOM - 1, side_w(55) + 1:W - side_w(55) - 1, :3] = (52, 36, 84)
    a[WALL_BOTTOM, side_w(56):W - side_w(56), :3] = INK


# ------------------------------------------------------------------------------------- fragments

def slab(w, kind, seed):
    """A broken chunk of an earlier floor: a 3 px top surface, a side face, a jagged underside."""
    tops = {
        "helpdesk": ((70, 76, 92), (60, 66, 80)),     # grey-blue carpet tile
        "hr": ((116, 84, 58), (96, 68, 48)),          # warm wood
        "board": ((74, 48, 38), (58, 38, 32)),        # dark parquet
        "roof": ((88, 88, 94), (66, 66, 74)),         # gravel
    }
    t1, t2 = tops[kind]
    side = (44, 38, 52)
    rng = np.random.default_rng(seed)
    a = canvas(w + 2, 9)
    for x in range(1, w + 1):
        depth = 2 + int(rng.integers(0, 3))
        if x in (1, w):
            depth = 1
        for y in range(1, 4):
            if kind == "helpdesk":
                c = t1 if ((x // 4 + y // 2) % 2 == 0) else t2
            elif kind == "hr":
                c = t2 if (x % 7 == 0) else t1
            elif kind == "board":
                c = t1 if ((x // 3 + y) % 2 == 0) else t2
            else:
                c = t2 if hashf(x, y, seed) < 0.4 else t1
            px(a, x, y, c)
        for y in range(4, 4 + depth):
            px(a, x, y, side)
    px(a, 1, 1, (0, 0, 0)); a[1, 1, 3] = 0                     # a chipped corner
    a[1, w, 3] = 0
    return outline(a)


def frag_desk():
    """The helpdesk desk with its monitor, keyboard and a mug: 32 x 24 with the outline."""
    a = canvas(32, 24)
    top, top_hi, face, face_sh = (146, 134, 108), (166, 154, 126), (112, 102, 84), (92, 84, 70)
    # the monitor
    rect(a, 7, 1, 19, 10, (116, 114, 110))
    rect(a, 8, 2, 18, 8, (32, 42, 58))
    hline(a, 9, 14, 3, (58, 74, 100))
    hline(a, 9, 12, 5, (48, 62, 86))
    hline(a, 8, 18, 9, (96, 94, 92))
    rect(a, 12, 11, 14, 12, (92, 90, 88))
    # keyboard and mug on the top
    rect(a, 4, 13, 2 + 14, 13, (70, 70, 76))
    rect(a, 23, 10, 25, 12, (176, 72, 64))
    px(a, 26, 11, (176, 72, 64))
    # the desk top and front
    rect(a, 1, 13, 30, 15, top)
    hline(a, 1, 30, 13, top_hi)
    rect(a, 4, 13, 15, 13, (70, 70, 76))                       # the keyboard sits on the top edge
    rect(a, 1, 16, 30, 22, face)
    hline(a, 1, 30, 16, face_sh)
    rect(a, 20, 17, 28, 21, (124, 114, 94))                    # the drawer block
    hline(a, 20, 28, 19, face_sh)
    hline(a, 23, 25, 18, INK)
    hline(a, 23, 25, 20, INK)
    rect(a, 3, 17, 18, 22, (78, 70, 60))                       # the knee space
    a = outline(a)
    return a


def frag_plant():
    """HR's potted plant: 16 x 24."""
    a = canvas(16, 24)
    g1, g2, g3 = (60, 108, 64), (84, 138, 78), (44, 82, 52)
    for (cx, cy, rx, ry, c) in ((8, 6, 3, 4, g2), (4, 9, 3, 3, g1), (12, 9, 3, 3, g1), (6, 12, 3, 2, g3),
                                (10, 12, 3, 2, g3), (8, 9, 2, 3, g1)):
        ellipse(a, cx, cy, rx, ry, c)
    px(a, 7, 4, (120, 170, 104)); px(a, 3, 8, (104, 154, 92)); px(a, 12, 8, (104, 154, 92))
    vline(a, 8, 11, 15, (70, 96, 56))
    pot, pot_hi, pot_sh = (150, 82, 58), (178, 104, 74), (112, 60, 46)
    rect(a, 3, 15, 12, 16, pot_hi)
    rect(a, 4, 17, 11, 22, pot)
    vline(a, 10, 17, 22, pot_sh)
    hline(a, 4, 11, 17, pot_sh)
    return outline(a)


def frag_chair():
    """A boardroom chair: a tall tufted leather back, arms, a gas lift and a five-star base, 18 x 28."""
    a = canvas(18, 28)
    lea, lea_hi, lea_sh = (92, 46, 48), (120, 64, 64), (66, 32, 38)
    rect(a, 4, 1, 13, 15, lea)
    vline(a, 4, 2, 14, lea_hi)
    hline(a, 5, 12, 1, lea_hi)
    for (x, y) in ((7, 4), (10, 4), (7, 8), (10, 8), (7, 12), (10, 12)):
        px(a, x, y, lea_sh)
    rect(a, 3, 15, 14, 18, lea)                                 # the seat
    hline(a, 3, 14, 15, lea_hi)
    hline(a, 3, 14, 18, lea_sh)
    rect(a, 1, 12, 2, 17, (60, 58, 66)); rect(a, 15, 12, 16, 17, (60, 58, 66))   # the arms
    hline(a, 1, 3, 12, (84, 82, 92)); hline(a, 14, 16, 12, (84, 82, 92))
    rect(a, 8, 19, 9, 22, (110, 112, 122))                      # the gas lift
    vline(a, 9, 19, 22, (80, 82, 92))
    hline(a, 2, 15, 23, (70, 72, 80))                           # the base
    hline(a, 5, 12, 24, (70, 72, 80))
    for x in (2, 8, 15):
        rect(a, x, 25, x + 1 if x == 8 else x, 26, (40, 38, 46))
    return outline(a)


def frag_dish():
    """The roof's satellite dish on its mount, 24 x 26: a frontal bowl, the feed arm and its LNB."""
    a = canvas(24, 26)
    d, d_hi, d_sh = (128, 128, 138), (152, 152, 162), (96, 96, 108)
    ellipse(a, 11.5, 9, 10, 8, d)
    ellipse(a, 11.5, 8, 8, 6, d_hi)
    ellipse(a, 11.5, 9.5, 6, 4.5, d)
    ellipse(a, 12, 11, 4, 2.5, d_sh)
    vline(a, 11, 10, 20, (96, 96, 106))                         # the feed arm from below
    vline(a, 12, 10, 20, (70, 70, 80))
    rect(a, 10, 7, 13, 10, (64, 64, 72))                        # the LNB
    hline(a, 11, 12, 7, (110, 110, 120))
    rect(a, 9, 20, 14, 21, (96, 96, 106))                       # the mount
    rect(a, 7, 22, 16, 23, (80, 80, 90))
    hline(a, 7, 16, 22, (110, 110, 120))
    return outline(a)


def frag_debris(kind):
    if kind == "paper":
        a = canvas(7, 6)
        rect(a, 1, 1, 5, 4, (150, 146, 156))
        hline(a, 2, 4, 2, (110, 106, 120))
        return outline(a)
    a = canvas(6, 6)                                            # a mug
    rect(a, 1, 1, 3, 4, (170, 92, 72) if kind == "mug" else (90, 120, 150))
    px(a, 4, 2, a[2, 1, :3].tolist())
    px(a, 4, 3, a[2, 1, :3].tolist())
    a[2, 4] = (*a[2, 1, :3], 255)
    hline(a, 1, 3, 1, (200, 190, 180))
    return outline(a)


FRAGS = {
    "desk": (frag_desk, "helpdesk"),
    "plant": (frag_plant, "hr"),
    "chair": (frag_chair, "board"),
    "dish": (frag_dish, "roof"),
}

# per base: (fragment, centre x, slab top y); small debris: (kind, x, y)
LAYOUT = [
    {"frags": [("desk", 74, 44), ("plant", 166, 42), ("dish", 384, 43)],
     "debris": [("paper", 300, 27), ("mug", 118, 24), ("paper", 440, 31)]},
    {"frags": [("chair", 110, 45), ("desk", 320, 42), ("plant", 424, 43)],
     "debris": [("mug", 186, 30), ("paper", 52, 26), ("paper", 276, 23)]},
    {"frags": [("dish", 92, 43), ("chair", 186, 45), ("desk", 352, 44), ("plant", 440, 41)],
     "debris": [("paper", 290, 26), ("mug2", 136, 25)]},
]


def halo(a, cx, cy, rx, ry):
    """A soft violet glow behind a fragment, in two dithered steps, so it reads on the nebula."""
    wm = wall_mask()
    Y, X = np.mgrid[0:H, 0:W]
    d = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
    k = np.clip(1.0 - d, 0, 1)
    lev = np.floor(k * 2 + BAYER[Y % 4, X % 4]) / 2.0
    m = wm & (lev > 0)
    glow = np.array([70, 50, 112], float)
    a[m, :3] = (a[m, :3] * (1 - 0.35 * lev[m, None]) + glow * 0.35 * lev[m, None]).astype(np.uint8)


def place_fragments(a, i):
    lay = LAYOUT[i]
    for kind, x, y in lay["debris"]:
        s = frag_debris(kind)
        paste(a, s, x, y)
    for name, cx, top in lay["frags"]:
        fn, floor = FRAGS[name]
        s = fn()
        sw = s.shape[1]
        sl = slab(sw - 2, floor, seed=cx + top * 7 + i)
        oy = top - s.shape[0] + 2                               # the object's feet on the slab's top
        ox = cx - sw // 2
        halo(a, cx, top - s.shape[0] // 2, sw * 0.85, s.shape[0] * 0.75)
        paste(a, sl, cx - sl.shape[1] // 2, top)
        paste(a, s, ox, oy)
        assert not (TOP_DOOR[0] <= ox + sw and ox <= TOP_DOOR[1]), (name, i)
        assert oy >= HUD + 1 and top + 8 <= WALL_BOTTOM - 3, (name, i, oy, top)


# ------------------------------------------------------------------------------------- the void

def draw_void(a, region, seed):
    Y, X = np.mgrid[0:H, 0:W]
    n = noise2(800 + seed, 18)
    lev = np.clip(np.floor(np.clip((n - 0.45) * 2.2, 0, 1) * 2 + BAYER[Y % 4, X % 4]) / 2.0, 0, 1)
    col = VOID * (1 - lev[..., None] * 0.6) + NEB_V * lev[..., None] * 0.6
    h = hashf(X, Y, 900 + seed)
    col = np.where((h < 0.016)[..., None], np.array([92, 82, 136.0]), col)
    col = np.where((h < 0.004)[..., None], np.array([180, 170, 218.0]), col)
    a[region, :3] = col[region].astype(np.uint8)


# ------------------------------------------------------------------------------- the vinyl floor

TILE = 24                            # large square vinyl tiles
BAND = 8                             # the darker border band along every wall (its seam is row 8)
TILE_X0, TILE_Y0 = DOOR_X, WALL_BOTTOM + 1 + BAND     # a seam on the centre line; rows start at the band's seam

# Art pass, 28 Dec 2026 (docs/plans/lore-q3.md section 25): the checker keeps its value (the floor
# is the light ground the dark, ink-edged colleagues stand out against: mean luma ~0.60, as before)
# but loses its cream: both tiles are cool lilac greys now and a little closer together, so nothing
# on the floor is warm and the amber party is the only warm thing in the room (measured in section
# 25: the amber colleagues' colour distance to the floor went up by about a third, their luminance
# contrast stayed).
VINYL_A = np.array([158, 162, 182], float)       # pale lilac grey, luma ~0.64
VINYL_B = np.array([132, 142, 168], float)       # cool slate lilac, luma ~0.56
VINYL_SEAM = np.array([108, 114, 134], float)
VINYL_BAND = np.array([72, 78, 108], float)      # the border band, a slate blue, luma ~0.31
VINYL_COVE = np.array([54, 58, 84], float)       # the band's first two rows against the wall
VINYL_PIN = np.array([184, 188, 208], float)     # a light inlay stripe inside the band
GRIME = np.array([118, 120, 134], float)         # what a worn path turns the tiles towards
PATCH = np.array([174, 172, 174], float)         # base-2's replaced tile: a newer, greyer tile

# per base: worn paths [(polyline, width)], how worn, scuff count, faint rings, the patch, chips
_H_PATH = ([(14, SIDE_DOOR_Y), (W - 14, SIDE_DOOR_Y)], 10)            # between the side doors
_V_PATH = ([(DOOR_X, WALL_BOTTOM), (DOOR_X, FLOOR_BOTTOM)], 9)        # between the back and front doors
_C_PATH = ([(DOOR_X + 6, FLOOR_BOTTOM), (300, 222), (372, 184), (430, 160), (W - 14, SIDE_DOOR_Y)], 8)
WEAR = [
    {"paths": [_H_PATH, _V_PATH], "wear": 0.22, "scuffs": 22, "rings": [], "patch": None, "chips": []},
    {"paths": [_H_PATH, _V_PATH], "wear": 0.32, "scuffs": 34, "rings": [(150, 104), (318, 214)],
     "patch": None, "chips": [(360, 113)]},
    {"paths": [_H_PATH, _V_PATH, _C_PATH], "wear": 0.42, "scuffs": 46, "rings": [(98, 196), (282, 110)],
     "patch": (168, 209), "chips": [(120, 89), (384, 233)]},
]


def edge_distance(fm):
    """Per floor pixel: how far it is from the nearest wall (side walls measured along the row, the
    back wall's foot and the front edge along the column)."""
    Y, X = np.mgrid[0:H, 0:W]
    sw = np.array([side_w(y) for y in range(H)])[:, None]
    d = np.minimum.reduce([X - sw, W - sw - 1 - X, Y - (WALL_BOTTOM + 1), FLOOR_BOTTOM - 1 - Y])
    return np.where(fm, d, -1)


def polyline_distance(pts):
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    d = np.full((H, W), 1e9)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * vx + (Y - y0) * vy) / float(vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(X - x0 - t * vx, Y - y0 - t * vy))
    return d


def draw_vinyl(a, i, fm):
    """Institutional waiting-room vinyl over the whole walkable rectangle, wall to wall: 24 px tiles
    in a cream and grey-blue checker with fine chips, a thin seam, a slate border band with a light
    inlay stripe along every wall, heel scuffs, worn (duller, lower-contrast) paths between the
    doors; no void and no gaps inside the walls."""
    wear = WEAR[i]
    Y, X = np.mgrid[0:H, 0:W]
    d = edge_distance(fm)
    tx, ty = (X - TILE_X0) // TILE, (Y - TILE_Y0) // TILE
    checker = (tx + ty) % 2
    col = np.where((checker == 0)[..., None], VINYL_A, VINYL_B)
    # each tile a hair lighter or darker than its neighbours (laid from different boxes)
    tone = 1.0 + (hashf(tx, ty, 50 + i) - 0.5) * 0.05
    col = col * tone[..., None]
    # base-2: one replaced tile in a newer, yellower cream
    if wear["patch"]:
        px0, py0 = wear["patch"]
        ptx, pty = (px0 - TILE_X0) // TILE, (py0 - TILE_Y0) // TILE
        col[(tx == ptx) & (ty == pty)] = PATCH
    # the chips in the vinyl: a few darker and lighter flecks per tile
    h = hashf(X, Y, 1000 + i)
    col = np.where((h < 0.035)[..., None], col * 0.9, col)
    col = np.where((h > 0.982)[..., None], np.minimum(col * 1.07, 255), col)
    # the seams: one pixel on each tile's top and left edge
    seam = ((X - TILE_X0) % TILE == 0) | ((Y - TILE_Y0) % TILE == 0)
    col[seam] = col[seam] * 0.55 + VINYL_SEAM * 0.45
    # worn paths: the wax walked off, the checker duller and a step darker, dithered at the edge
    k = np.zeros((H, W))
    for n, (pts, pw) in enumerate(wear["paths"]):
        jit = (noise2(1100 + 10 * i + n, 9) - 0.5) * 6
        dp = polyline_distance(pts) + jit
        k = np.maximum(k, np.clip((pw - dp) / 6.0, 0, 1))
    lev = np.clip(np.floor(k * 2 + BAYER[Y % 4, X % 4]) / 2.0, 0, 1)     # solid inside, dithered edge
    walked = lev > 0
    f = (lev * wear["wear"])[..., None]
    col = col * (1 - f) + GRIME * f
    # heel scuffs: short dark strokes, more of them on the paths
    rng = np.random.default_rng(1200 + i)
    py, pxs = np.nonzero(walked & (d > BAND + 2))
    placed = 0
    while placed < wear["scuffs"]:
        if placed % 2 == 0 and len(py):
            j = int(rng.integers(len(py)))
            sx, sy = int(pxs[j]), int(py[j])
        else:
            sx, sy = int(rng.integers(30, W - 30)), int(rng.integers(WALL_BOTTOM + 14, FLOOR_BOTTOM - 12))
        if d[sy, sx] <= BAND + 2:
            continue
        ln = int(rng.integers(2, 6))
        dy = int(rng.choice([0, 0, 1, -1]))
        for s in range(ln):
            xx, yy = sx + s, sy + (s * dy) // 3
            if d[yy, xx] > BAND:
                col[yy, xx] = col[yy, xx] * (0.72 if s not in (0, ln - 1) else 0.84)
        placed += 1
    # faint dried rings where a cup stood
    for (rx, ry) in wear["rings"]:
        dr = np.sqrt((X - rx) ** 2 + ((Y - ry) / 0.8) ** 2)
        ring = (dr > 2.6) & (dr < 3.8) & ~((X - rx > 1) & (Y - ry < -1))
        col[ring] = col[ring] * 0.6 + np.array([78, 70, 76]) * 0.4
    # chipped tile corners: a small triangle of dark adhesive (the floor is still there)
    for (cx, cy) in wear["chips"]:
        gx = cx - (cx - TILE_X0) % TILE
        gy = cy - (cy - TILE_Y0) % TILE
        for yy in range(3):
            for xx in range(3 - yy):
                col[gy + 1 + yy, gx + 1 + xx] = (52, 48, 56)
        col[gy + 1, gx + 4] = col[gy + 1, gx + 4] * 0.8
        col[gy + 4, gx + 1] = col[gy + 4, gx + 1] * 0.8
    # the border band: a darker cove against the wall, the slate band with its own chips, a light
    # inlay stripe one pixel inside its seam, then the seam
    band = (d >= 0) & (d < BAND)
    bcol = np.where((h < 0.05)[..., None], VINYL_BAND * 0.9, VINYL_BAND)
    col[band] = bcol[band]
    col[(d >= 0) & (d < 2)] = VINYL_COVE
    col[d == BAND - 2] = VINYL_PIN * 0.66 + VINYL_BAND * 0.34
    col[d == BAND] = col[d == BAND] * 0.55 + VINYL_SEAM * 0.45
    # the shadow of the back wall on the first rows
    for dy, f in ((1, 0.62), (2, 0.74), (3, 0.86)):
        row = WALL_BOTTOM + dy
        col[row] = col[row] * f
    a[fm, :3] = np.clip(col[fm], 0, 255).astype(np.uint8)
    return fm


def front_wall_strip():
    """room/lab/front-wall.png's layout (480 x 6: a dark top line, a rim, the wall's top face) in the
    void's colours, with a few stars."""
    src = np.asarray(Image.open(SHELL / "front-wall.png").convert("RGBA")).copy()
    a = src.copy()
    inner = slice(1, W - 1)
    a[0, inner, :3] = INK
    a[1, inner, :3] = (60, 42, 94)
    a[2, inner, :3] = (34, 24, 54)
    a[3:6, inner, :3] = (18, 12, 32)
    for x in range(1, W - 1):
        for y in range(3, 6):
            hv = float(hashf(x, y, 1400))
            if hv < 0.02:
                a[y, x, :3] = (110, 100, 150)
            elif hv < 0.025:
                a[y, x, :3] = (180, 170, 218)
    return a


def build_bases():
    OUT.mkdir(parents=True, exist_ok=True)
    fm = floor_mask()
    names = ("base.png", "base-1.png", "base-2.png")
    # the shell: the three lab bases' per-pixel median, so the side walls lose the floor cables that
    # ran into them (each cable is on one base only); the floor and the back wall are redrawn anyway
    shell = np.median(np.stack([np.asarray(Image.open(SHELL / n).convert("RGBA")) for n in names]), axis=0)
    shell = shell.astype(np.uint8)
    for i, name in enumerate(names):
        a = shell.copy()
        nebula_wall(a, i)
        place_fragments(a, i)
        draw_vinyl(a, i, fm)
        Image.fromarray(a, "RGBA").save(OUT / name)
        print(OUT / name)
    Image.fromarray(front_wall_strip(), "RGBA").save(OUT / "front-wall.png")
    print(OUT / "front-wall.png")


# ------------------------------------------------------------------------------------------ props

SIGN_TEXT_RECT = (4, 7, 64, 12)       # x, y, w, h of the LCD's clear area


def build_sign():
    a = canvas(72, 22)
    chain, chain_dk = (150, 146, 140), (96, 92, 92)
    for cx in (12, 59):                                         # two short chains: links alternating
        for y in range(0, 4):
            if y % 2 == 0:
                px(a, cx, y, chain)
            else:
                px(a, cx - 1, y, chain_dk); px(a, cx + 1, y, chain_dk)
        rect(a, cx - 1, 3, cx + 1, 3, chain_dk)                 # the bracket on the frame
    frame, frame_hi, frame_sh = (152, 140, 112), (178, 166, 136), (112, 102, 82)
    lcd, lcd_sh, lcd_glare = (24, 28, 32), (14, 16, 20), (40, 46, 52)
    rect(a, 0, 4, 71, 21, INK)
    rect(a, 1, 5, 70, 20, frame)
    hline(a, 1, 70, 5, frame_hi)
    vline(a, 1, 5, 19, frame_hi)
    hline(a, 2, 70, 20, frame_sh)
    vline(a, 70, 6, 20, frame_sh)
    rect(a, 2, 6, 69, 19, INK)                                  # the bezel's inner line
    rect(a, 3, 6, 68, 19, lcd)
    hline(a, 3, 68, 6, lcd_sh)                                  # the inner shadow along the top
    vline(a, 3, 6, 19, lcd_sh)
    px(a, 68, 19, lcd_glare); px(a, 67, 19, lcd_glare); px(a, 68, 18, lcd_glare)
    px(a, 66, 20, (96, 160, 92))                                # a small power LED on the frame
    x, y, w, h = SIGN_TEXT_RECT
    assert (a[y:y + h, x:x + w, :3] == lcd).all()
    # the chain brackets drawn over the ink top line read as hooks
    for cx in (12, 59):
        px(a, cx, 4, frame_sh)
    Image.fromarray(a, "RGBA").save(THEME / "props" / "queue-sign.png")
    print(THEME / "props" / "queue-sign.png", "text rect", SIGN_TEXT_RECT)
    return a


def build_magazines():
    a = canvas(20, 10)
    covers = [((120, 70, 66), (92, 52, 52)), ((70, 104, 112), (52, 78, 88)), ((150, 132, 80), (112, 98, 60)),
              ((118, 96, 128), (88, 70, 98))]
    page = (176, 168, 150)
    # bottom to top, each 2 px thick (a page edge under a cover top), offset a little
    stack = [(2, 7, 15, 8), (1, 5, 14, 6), (3, 3, 16, 4), (2, 1, 15, 2)]
    for k, (x0, y0, x1, y1) in enumerate(stack):
        c, cs = covers[k]
        rect(a, x0, y0, x1, y0, c)
        rect(a, x0, y1, x1, y1, page)
        px(a, x1, y1, cs)
    # the top cover: a faded photo block and two stripes (no letters), a dog-eared corner
    rect(a, 2, 1, 15, 2, (110, 128, 140))
    rect(a, 4, 1, 8, 1, (150, 120, 96))
    hline(a, 10, 14, 1, (84, 100, 112))
    px(a, 15, 1, page)
    a[1, 15] = (*page, 255)
    a = outline(a)
    a[0, 15:17, 3] = 0
    Image.fromarray(a, "RGBA").save(THEME / "props" / "queue-magazines.png")
    print(THEME / "props" / "queue-magazines.png")
    return a


def build_plant():
    a = canvas(16, 22)
    stem = (96, 96, 56)
    brown, yellow, dull = (128, 92, 52), (150, 140, 70), (92, 110, 62)
    # stems: one upright with a droop, two bending over the rim
    vline(a, 8, 6, 15, stem)
    line(a, 8, 6, 11, 4, stem)
    px(a, 12, 5, stem); px(a, 12, 6, stem)
    line(a, 7, 10, 4, 8, stem)
    px(a, 3, 9, stem); px(a, 3, 10, stem); px(a, 3, 11, stem)
    # drooping leaves
    for (x0, y0, c) in ((12, 7, yellow), (2, 12, brown), (9, 11, dull), (5, 6, dull)):
        rect(a, x0, y0, x0 + 1, y0 + 2, c)
        px(a, x0 + (1 if x0 > 8 else 0), y0 + 3, c)
    px(a, 7, 3, dull); px(a, 8, 4, dull); px(a, 7, 4, (110, 126, 72))
    # the pot: a cheap beige plastic pot with a rim
    pot, pot_hi, pot_sh = (148, 136, 110), (170, 158, 128), (110, 100, 82)
    rect(a, 3, 14, 12, 15, pot_hi)
    rect(a, 4, 16, 11, 20, pot)
    vline(a, 10, 16, 20, pot_sh)
    hline(a, 4, 11, 16, pot_sh)
    rect(a, 4, 14, 11, 14, (60, 46, 36))                        # dry soil
    a = outline(a)
    # two fallen leaves on the floor by the pot (their own outline only on top)
    px(a, 0, 20, brown); px(a, 1, 20, brown); px(a, 0, 19, INK); px(a, 1, 19, INK)
    px(a, 13, 21, yellow); px(a, 14, 21, yellow); px(a, 13, 20, INK); px(a, 14, 20, INK)
    Image.fromarray(a, "RGBA").save(THEME / "props" / "queue-plant.png")
    print(THEME / "props" / "queue-plant.png")
    return a


# ------------------------------------------------------------------------------------- the piper

FW, FH = 43, 61
BOX, BOX_HI, BOX_SH = (78, 72, 92), (108, 102, 124), (54, 50, 66)
GRILLE, GRILLE_DOT = (46, 44, 56), (66, 64, 80)
METAL, METAL_HI, METAL_SH = (122, 124, 136), (160, 162, 174), (86, 88, 100)
EYE, CHEEK = (236, 226, 204), (176, 96, 110)
CUP, CUP_SH, SLEEVE, LID = (224, 216, 198), (184, 176, 160), (150, 104, 64), (196, 196, 204)
BAMBOO, BAMBOO_SH = (176, 148, 92), (132, 108, 66)


def piper_frame(f):
    a = canvas(FW, FH)
    # the tripod: three legs from a collar, rubber feet
    leg = METAL_SH
    line(a, 20, 49, 11, 59, leg, 2)
    line(a, 22, 49, 31, 59, leg, 2)
    vline(a, 21, 49, 59, METAL)
    rect(a, 10, 59, 12, 59, INK); rect(a, 31, 59, 33, 59, INK); rect(a, 20, 59, 22, 59, INK)
    rect(a, 18, 47, 24, 49, METAL)
    hline(a, 18, 24, 47, METAL_HI)
    # the pole
    rect(a, 20, 36, 22, 46, METAL)
    vline(a, 20, 36, 46, METAL_HI)
    vline(a, 22, 36, 46, METAL_SH)
    rect(a, 18, 34, 24, 35, METAL_SH)                           # the mount under the box
    # panpipes hung on the pole by a string: four tubes stepped by two, open ends dark, a binding
    for k in range(4):
        x = 11 + 2 * k
        rect(a, x, 39, x + 1, 47 - 2 * k, BAMBOO)
        vline(a, x + 1, 40, 47 - 2 * k, BAMBOO_SH)
        px(a, x, 39, (70, 52, 36)); px(a, x + 1, 39, (96, 74, 46))
    hline(a, 11, 18, 41, (120, 62, 52))
    px(a, 19, 38, (150, 140, 130)); px(a, 18, 39, (150, 140, 130))
    # the speaker box
    by = 11
    rect(a, 9, by, 33, by + 23, BOX)
    vline(a, 9, by, by + 23, BOX_HI)
    hline(a, 9, 33, by, BOX_HI)
    vline(a, 33, by + 1, by + 23, BOX_SH)
    hline(a, 10, 33, by + 23, BOX_SH)
    rect(a, 11, by + 3, 31, by + 21, GRILLE)
    for y in range(by + 3, by + 22):
        for x in range(11, 32):
            if (x + y) % 2 == 0 and (x - 11) % 2 == 0:
                px(a, x, y, GRILLE_DOT)
    rect(a, 16, by - 3, 26, by - 3, BOX_SH)                     # the carry handle
    px(a, 16, by - 2, BOX_SH); px(a, 16, by - 1, BOX_SH); px(a, 26, by - 2, BOX_SH); px(a, 26, by - 1, BOX_SH)
    px(a, 30, by + 1, (90, 40, 44))                             # the on-air LED: off, he's on break
    # the face on the grille
    ey = by + 8
    for ex in (15, 24):
        if f == 2:                                              # the sip: eyes shut, content
            hline(a, ex, ex + 2, ey + 1, EYE)
            px(a, ex, ey + 2, EYE); px(a, ex + 2, ey + 2, EYE)
        else:
            rect(a, ex, ey, ex + 2, ey + 2, EYE)
            if f == 0:                                          # half-lidded, bored
                hline(a, ex, ex + 2, ey, BOX_SH)
                px(a, ex + 1, ey + 2, INK); px(a, ex + 2, ey + 2, INK)
            elif f == 1:                                        # a sideways look
                px(a, ex + 2, ey + 1, INK); px(a, ex + 2, ey + 2, INK)
                hline(a, ex, ex + 2, ey, BOX_SH)
            else:
                px(a, ex + 1, ey + 1, INK); px(a, ex + 1, ey + 2, INK)
    px(a, 14, ey + 4, CHEEK); px(a, 28, ey + 4, CHEEK)
    my = by + 15
    if f == 3:                                                  # humming: a small round mouth
        rect(a, 20, my, 22, my + 1, INK)
        px(a, 21, my, (120, 56, 64))
    elif f == 2:
        hline(a, 19, 22, my, INK)
    else:
        hline(a, 19, 23, my, INK)
        px(a, 18, my - 1, INK) if f == 1 else px(a, 24, my - 1, INK)
    # the gooseneck arm from the pole to the cup, and the cup
    coil = [METAL_HI, METAL_SH]
    if f == 2:
        path = [(23, 43), (25, 42), (27, 41), (29, 39), (30, 37), (31, 35), (31, 33), (30, 31)]
        cx, cy = 25, by + 13                                    # the cup at the mouth
    else:
        path = [(23, 43), (25, 43), (27, 42), (29, 41), (31, 40), (33, 39), (34, 37), (35, 35)]
        cx, cy = 34, 28
    for k, (x, y) in enumerate(path):
        px(a, x, y, coil[k % 2]); px(a, x, y + 1, coil[(k + 1) % 2])
    # the cup: lid, cup, sleeve (6 x 8)
    rect(a, cx, cy, cx + 5, cy, LID)
    rect(a, cx + 1, cy + 1, cx + 4, cy + 7, CUP)
    vline(a, cx + 4, cy + 1, cy + 7, CUP_SH)
    rect(a, cx + 1, cy + 3, cx + 4, cy + 5, SLEEVE)
    px(a, cx + 1, cy - 1, LID) if f != 2 else None
    # steam
    if f in (0, 1, 3):
        st = [(cx + 2, cy - 2), (cx + 3, cy - 3), (cx + 2, cy - 4)] if f != 1 else [(cx + 3, cy - 2), (cx + 2, cy - 3), (cx + 3, cy - 5)]
        for (x, y) in st:
            px(a, x, y, (176, 170, 192))
    a = outline(a)
    # his own plug, pulled: a cable from the box down behind the left leg to a plug on the floor
    for y in range(34, 59):
        x = int(round(8 - (y - 34) * 4 / 24))
        if a[y, x, 3] == 0 or tuple(a[y, x, :3]) == INK:
            px(a, x, y, (40, 36, 48))
        if a[y, x - 1, 3] == 0:
            px(a, x - 1, y, INK)
    rect(a, 3, 57, 5, 59, (150, 150, 160))                    # the plug (x 1 and 41 stay empty: the rim)
    px(a, 2, 58, METAL_SH); px(a, 2, 57, INK); px(a, 2, 59, INK)
    hline(a, 3, 5, 60, INK); hline(a, 3, 5, 56, INK)
    # humming: a small note pictogram (a note head and a stem, no letters)
    if f == 3:
        n = canvas(FW, FH)
        rect(n, 37, 4, 38, 5, (200, 186, 230))
        vline(n, 39, 0, 5, (200, 186, 230))
        px(n, 40, 1, (200, 186, 230))
        n = outline(n)
        m = n[..., 3] > 0
        a[m & (a[..., 3] == 0)] = n[m & (a[..., 3] == 0)]
    return a


def build_piper():
    frames = [piper_frame(f) for f in range(4)]
    strip = np.concatenate(frames, axis=1)
    p = THEME / "characters" / "npc-piper.png"
    Image.fromarray(strip, "RGBA").save(p)
    print(p, strip.shape[1], "x", strip.shape[0])
    return strip


# ------------------------------------------------------------------------------------------ check

def check(outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    room = THEME / "room"
    fw = Image.open(OUT / "front-wall.png").convert("RGBA")
    door = Image.open(room / "door-locked.png").convert("RGBA")
    sdoor = Image.open(room / "side-door-locked.png").convert("RGBA")
    fdoor = Image.open(room / "front-door-locked.png").convert("RGBA")
    desk = Image.open(room / "desk.png").convert("RGBA")
    cooler = Image.open(room / "cooler.png").convert("RGBA")
    npc = Image.open(THEME / "characters" / "npc-hoofd-rnd.png").convert("RGBA").crop((0, 0, 43, 61))
    piper = Image.open(THEME / "characters" / "npc-piper.png").convert("RGBA").crop((0, 0, 43, 61))
    sign = Image.open(THEME / "props" / "queue-sign.png").convert("RGBA")
    mags = Image.open(THEME / "props" / "queue-magazines.png").convert("RGBA")
    plant = Image.open(THEME / "props" / "queue-plant.png").convert("RGBA")
    chars = sorted((THEME / "characters").glob("de-*.png"))
    for i, name in enumerate(("base.png", "base-1.png", "base-2.png")):
        im = Image.open(OUT / name).convert("RGBA")
        im.resize((W * 2, H * 2), Image.NEAREST).save(outdir / f"floor-check-base{i}.png")   # the bare base
        im.alpha_composite(door, (240 - 17, WALL_BOTTOM - door.height))
        im.alpha_composite(sdoor, (0, SIDE_DOOR_Y - sdoor.height // 2))
        im.alpha_composite(sdoor.transpose(Image.FLIP_LEFT_RIGHT), (W - sdoor.width, SIDE_DOOR_Y - sdoor.height // 2))
        im.alpha_composite(desk, (300 if i != 1 else 120, 59 - desk.height))
        im.alpha_composite(cooler, (60 if i != 2 else 420, 59 - cooler.height))
        im.alpha_composite(npc, (200, 150))
        im.alpha_composite(piper, (300, 140))
        im.alpha_composite(sign, (130, 70))
        im.alpha_composite(mags, (360, 230))
        im.alpha_composite(plant, (390, 220))
        for k, c in enumerate(chars[:3]):
            cim = Image.open(c).convert("RGBA")
            fwid = cim.width // 4 if cim.width >= cim.height * 2 else cim.width
            im.alpha_composite(cim.crop((0, 0, fwid, cim.height)), (90 + k * 120, 190 - (k % 2) * 60))
        im.alpha_composite(fw, (0, H - fw.height))
        im.alpha_composite(fdoor, (240 - 17, H - fdoor.height))
        im.resize((W * 2, H * 2), Image.NEAREST).save(outdir / f"q16-check-base{i}.png")
    # the sign at 6x on a floor swatch, the text rectangle marked in a second copy
    bg = Image.open(OUT / "base.png").convert("RGBA").crop((150, 100, 150 + 84, 100 + 30))
    s1 = bg.copy(); s1.alpha_composite(sign, (6, 4))
    s2 = bg.copy(); s2.alpha_composite(sign, (6, 4))
    x, y, w, h = SIGN_TEXT_RECT
    a2 = np.asarray(s2).copy()
    a2[4 + y:4 + y + h, 6 + x:6 + x + w, :3] = (a2[4 + y:4 + y + h, 6 + x:6 + x + w, :3] * 0.5 + np.array([200, 60, 60]) * 0.5).astype(np.uint8)
    s2 = Image.fromarray(a2, "RGBA")
    sheet = Image.new("RGBA", (84 * 2 + 4, 30 + 26), (9, 6, 14, 255))
    sheet.alpha_composite(s1, (0, 0)); sheet.alpha_composite(s2, (88, 0))
    sheet.alpha_composite(bg.crop((0, 0, 84, 26)), (0, 30))
    sheet.alpha_composite(mags, (10, 40)); sheet.alpha_composite(plant, (40, 32))
    sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(outdir / "q16-check-sign.png")
    # the host beside the Head of R&D: all four frames each, on the queue floor, 4x
    full_n = Image.open(THEME / "characters" / "npc-hoofd-rnd.png").convert("RGBA")
    full_p = Image.open(THEME / "characters" / "npc-piper.png").convert("RGBA")
    floor = Image.open(OUT / "base-1.png").convert("RGBA").crop((150, 90, 150 + 180, 90 + 130))
    sheet = floor.copy()
    sheet.alpha_composite(full_n, (4, 2))
    sheet.alpha_composite(full_p, (4, 66))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(outdir / "q16-check-host.png")
    print(outdir)


def main():
    build_bases()
    build_sign()
    build_magazines()
    build_plant()
    build_piper()
    if len(sys.argv) > 1:
        check(sys.argv[1])


if __name__ == "__main__":
    main()
