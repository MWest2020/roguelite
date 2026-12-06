#!/usr/bin/env python3
"""Generate 6 space-ascent room looks + 10 floating office drift sprites + preview sheets.

Reads (never modifies):
  /home/agent/roguelite/themes/b_helpdesk/room/{base,base-1,base-2,front-wall}.png

Writes inside ./out/:
  out/<look>/{base,base-1,base-2,front-wall}.png   for look in
    upper, roof, strato, orbit, deep, conclave
  out/preview.png                                  1x grid + 2x back-wall crops
  out/drift/<name>.png                             10 transparent 1x sprites (10-24 px)
  out/drift/preview.png                            4x showcase + 1x strip on dark bg
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# v0.4: drawn by agy (Antigravity CLI, Gemini, Mark's Ultra sign-in) on 2026-12-05 as code from
# brief.md; the coding session changed only these paths. Run: python3 art/space/build.py
# (Pillow, numpy); it writes to art/space/out/, then copy out/<look>/ to themes/b_helpdesk/room/<look>/
# and out/drift/*.png to themes/b_helpdesk/props/drift/.
SRC = HERE.parent.parent / "themes" / "b_helpdesk" / "room"
OUT = HERE / "out"

W, H = 480, 270
HUD = 18
WALL_BOTTOM = 56
SIDE = 12
FLOOR_BOTTOM = 264
SLANT = 8
LIGHTS_X = (120, 360)
TOP_DOOR_X0, TOP_DOOR_X1 = 223, 256  # keep clear for top double-door frame

INK = (20, 18, 28)          # #14121C mandatory 1px outline ink
OUTER = (9, 5, 23)
HELPDESK_LINE = (31, 34, 53)
HELPDESK_WALL = (70, 87, 93)
HELPDESK_WALL_DARK = (53, 69, 87)
HELPDESK_WALL_LIGHT = (86, 100, 106)
HELPDESK_LIT_2 = (99, 136, 140)
HELPDESK_LIT_1 = (87, 120, 130)
HELPDESK_LIGHT = (181, 231, 203)
HELPDESK_LIGHT_HI = (217, 242, 224)
HELPDESK_TILE_A = (55, 75, 99)
HELPDESK_TILE_B = (44, 59, 83)
HELPDESK_TILE_ACC = (60, 83, 105)

BAYER = np.array(
    [[0, 8, 2, 10],
     [12, 4, 14, 6],
     [3, 11, 1, 9],
     [15, 7, 13, 5]],
    dtype=float,
) / 16.0

FORBIDDEN = [
    ("enemy-shot magenta #FF2E88", np.array([255, 46, 136])),
    ("player orange #FF9F1C", np.array([255, 159, 28])),
]


def dither(level, x, y):
    return level > BAYER[y & 3, x & 3]


def side_wall_width(y):
    return SIDE + round(SLANT * (FLOOR_BOTTOM - y) / (FLOOR_BOTTOM - HUD))


def scale_rgb(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def load_helpdesk():
    bases = [
        np.asarray(Image.open(SRC / n).convert("RGBA"))
        for n in ("base.png", "base-1.png", "base-2.png")
    ]
    fw = np.asarray(Image.open(SRC / "front-wall.png").convert("RGBA"))
    return bases, fw


def build_floor_lut(tile_a, tile_b, tile_acc, wall_c, line_c, ink_c=INK):
    """Exact color mapping for Helpdesk floor pixels (tiles + vignette + AO + cables)."""
    lut = {}
    base_map = [
        (HELPDESK_TILE_A, tile_a),
        (HELPDESK_TILE_B, tile_b),
        (HELPDESK_TILE_ACC, tile_acc),
    ]
    for src_c, dst_c in base_map:
        for v1 in (1.0, 0.72):
            for v2 in (1.0, 0.8):
                if v1 == 1.0 and v2 != 1.0:
                    continue
                for ao in (1.0, 0.75):
                    sc = np.array(src_c, dtype=np.uint8)
                    dc = np.array(dst_c, dtype=np.uint8)
                    if v1 != 1.0:
                        sc = (sc * v1).astype(np.uint8)
                        dc = (dc * v1).astype(np.uint8)
                    if v2 != 1.0:
                        sc = (sc * v2).astype(np.uint8)
                        dc = (dc * v2).astype(np.uint8)
                    if ao != 1.0:
                        sc = (sc * ao).astype(np.uint8)
                        dc = (dc * ao).astype(np.uint8)
                    lut[tuple(int(x) for x in sc)] = tuple(int(x) for x in dc)
    lut[HELPDESK_LINE] = line_c
    lut[INK] = ink_c
    lut[HELPDESK_WALL] = wall_c
    return lut


def build_wall_lut(pal):
    """Exact mapping for walls, light panels, front wall, and trim."""
    return {
        OUTER: pal.get("outer", OUTER),
        INK: INK,
        HELPDESK_LINE: pal["line"],
        HELPDESK_WALL: pal["wall"],
        HELPDESK_WALL_DARK: pal["wall_dark"],
        HELPDESK_WALL_LIGHT: pal["wall_light"],
        HELPDESK_LIT_2: pal["lit_2"],
        HELPDESK_LIT_1: pal.get("lit_1", pal["lit_2"]),
        HELPDESK_LIGHT: pal["light"],
        HELPDESK_LIGHT_HI: pal["light_hi"],
        (164, 225, 195): pal["light"],
        (68, 88, 103): pal["wall_dark"],
        (59, 69, 88): pal["wall_dark"],
        (59, 69, 87): pal["wall_dark"],
        (44, 59, 83): pal["wall_dark"],
        (20, 20, 42): INK,
        (86, 96, 122): pal["wall_light"],
        (140, 147, 163): pal["light"],
        (150, 156, 164): pal["light"],
        (110, 116, 124): pal["wall_light"],
    }


def remap_front_wall(fw_src, pal, style=None):
    out = fw_src.copy()
    lut = build_wall_lut(pal)
    rgb = fw_src[..., :3]
    for sc, dc in lut.items():
        m = np.all(rgb == sc, axis=2)
        out[m, :3] = dc
    if style == "conclave":
        # Subtle dim teal inlaid dots along the basalt front coping
        for x in range(18, W - 18, 24):
            if 220 <= x <= 260:
                continue
            out[1, x, :3] = (46, 126, 130)
            out[1, x + 1, :3] = (34, 92, 98)
    elif style == "roof":
        # Concrete expansion joints on front parapet
        for x in range(28, W - 28, 32):
            if 220 <= x <= 260:
                continue
            out[1:5, x, :3] = pal["wall_dark"]
    elif style == "deep":
        # Subtle steel highlight rib ticks on thin dark frame
        for x in range(20, W - 20, 40):
            if 220 <= x <= 260:
                continue
            out[1, x:x + 2, :3] = (62, 82, 116)
    return out


def extract_panel_masks(base0):
    """Extract the exact Helpdesk ceiling light panel pixels at x=120 and x=360."""
    bg_wall = {HELPDESK_WALL, HELPDESK_WALL_DARK, HELPDESK_WALL_LIGHT, HELPDESK_LIT_2}
    panels = []
    for lx in LIGHTS_X:
        x0, x1 = lx - 28, lx + 28
        y0, y1 = 19, 32
        patch = base0[y0:y1, x0:x1, :3].copy()
        mask = np.zeros((y1 - y0, x1 - x0), dtype=bool)
        for dy in range(y1 - y0):
            for dx in range(x1 - x0):
                c = tuple(int(v) for v in patch[dy, dx])
                if c not in bg_wall:
                    mask[dy, dx] = True
        panels.append((x0, y0, patch, mask))
    return panels


def stamp_light_panels(out, pal, panels, with_glow=True):
    """Stamp ceiling light fixtures at exact x=120, 360 positions."""
    wall_lut = build_wall_lut(pal)
    if with_glow:
        for lx in LIGHTS_X:
            x0, x1 = lx - 31, lx + 31
            for yy in range(HUD + 2, HUD + 13):
                for xx in range(x0, x1):
                    e = min(xx - x0, x1 - 1 - xx, HUD + 12 - yy) / 3.0
                    if dither(min(1.0, 0.3 + e), xx, yy):
                        out[yy, xx, :3] = pal["lit_2"]
    for x0, y0, patch, mask in panels:
        for dy in range(patch.shape[0]):
            for dx in range(patch.shape[1]):
                if mask[dy, dx]:
                    sc = tuple(int(v) for v in patch[dy, dx])
                    out[y0 + dy, x0 + dx, :3] = wall_lut.get(sc, pal["light"])


def build_clean_room(src_base, pal, panels, floor_fn=None, keep_cables=True, stamp_lights=True):
    """Start from a Helpdesk base, remap walls/floor/lights cleanly, erase old wall decor."""
    out = np.zeros_like(src_base)
    out[..., 3] = 255
    wall_lut = build_wall_lut(pal)
    floor_lut = build_floor_lut(
        pal["tile_a"], pal["tile_b"], pal["tile_acc"],
        pal.get("cable_hi", pal["wall"]),
        pal.get("cable_mid", pal["line"]),
        INK,
    )

    rgb = src_base[..., :3]
    out[..., :3] = pal.get("outer", OUTER)
    is_floor = np.zeros((H, W), dtype=bool)
    for y in range(WALL_BOTTOM, FLOOR_BOTTOM):
        wy = side_wall_width(y)
        is_floor[y, wy + 1:W - wy - 1] = True
    for sc, dc in floor_lut.items():
        m = is_floor & np.all(rgb == sc, axis=2)
        out[m, :3] = dc
    for sc, dc in wall_lut.items():
        m = (~is_floor) & np.all(rgb == sc, axis=2)
        out[m, :3] = dc

    if floor_fn is not None:
        cable_mask = np.zeros((H, W), dtype=np.uint8)
        if keep_cables:
            for y in range(WALL_BOTTOM + 1, FLOOR_BOTTOM - 1):
                wy = side_wall_width(y)
                row = rgb[y, wy + 1:W - wy - 1]
                m_ink = np.all(row == INK, axis=1)
                m_line = np.all(row == HELPDESK_LINE, axis=1)
                m_hi = np.all(row == HELPDESK_WALL, axis=1)
                cable_mask[y, wy + 1:W - wy - 1][m_hi] = 1
                cable_mask[y, wy + 1:W - wy - 1][m_line] = 2
                cable_mask[y, wy + 1:W - wy - 1][m_ink] = 3

        floor_rgb = floor_fn(pal)

        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        bayer_grid = BAYER[ys & 3, xs & 3]
        dx = (xs - W / 2.0) / (W / 2.0 - SIDE)
        dy = (ys - 150.0) / 120.0
        v = np.maximum(0.0, (dx * dx + np.maximum(0.0, dy) ** 2 * 1.1) - 0.3)
        sub = floor_rgb[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE].copy()
        if pal.get("vignette", True):
            m1 = (v > 0) & (np.minimum(1.0, v * 1.6) > bayer_grid)
            sub[m1] = (sub[m1] * 0.72).astype(np.uint8)
            m2 = (v > 0.45) & (np.minimum(1.0, (v - 0.45) * 1.6) > bayer_grid)
            sub[m2] = (sub[m2] * 0.8).astype(np.uint8)

        # AO along back wall base
        sub[0, :] = pal["line"]
        for row_off, lvl in ((1, 0.5), (2, 0.25)):
            m_ao = lvl > bayer_grid[row_off]
            sub[row_off, m_ao] = (sub[row_off, m_ao] * 0.75).astype(np.uint8)

        floor_rgb[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub

        for y in range(WALL_BOTTOM, FLOOR_BOTTOM):
            wy = side_wall_width(y)
            out[y, wy + 1:W - wy - 1, :3] = floor_rgb[y, wy + 1:W - wy - 1]
            for x_ao in (wy + 1, W - wy - 2):
                if dither(0.5, x_ao, y):
                    out[y, x_ao, :3] = (out[y, x_ao, :3] * 0.75).astype(np.uint8)

        if keep_cables:
            c_hi = pal.get("cable_hi", pal["wall"])
            c_mid = pal.get("cable_mid", pal["line"])
            out[cable_mask == 1, :3] = c_hi
            out[cable_mask == 2, :3] = c_mid
            out[cable_mask == 3, :3] = INK

    # Clean back wall (rows 0..WALL_BOTTOM-1 inside side walls)
    for y in range(0, WALL_BOTTOM):
        wy = side_wall_width(y) if y >= HUD else SIDE - 1
        x_lo = wy + 1 if y >= HUD else SIDE
        x_hi = W - wy - 1 if y >= HUD else W - SIDE
        for x in range(x_lo, x_hi):
            c = pal["wall"]
            if y >= HUD and stamp_lights:
                for lx in LIGHTS_X:
                    t = (y - 26) / 30.0
                    if 0.0 <= t <= 1.0:
                        half = 24.0 + 14.0 * t
                        e = 1.0 - abs(x - lx) / half
                        if e > 0.0:
                            lv = min(1.0, e * 1.6) * (1.0 - 0.5 * t)
                            if dither(lv, x, y):
                                c = pal["wall_light"]
                            if lv > 0.6 and dither((lv - 0.6) * 2.0, x, y):
                                c = pal["lit_2"]
            out[y, x, :3] = c

    # Trim & skirting (exact Helpdesk rows)
    for y in range(HUD, HUD + 2):
        wy = side_wall_width(y)
        out[y, wy + 1:W - wy - 1, :3] = pal["wall_dark"]
    wy = side_wall_width(HUD + 2)
    out[HUD + 2, wy + 1:W - wy - 1, :3] = pal["wall_light"]
    for y in range(WALL_BOTTOM - 4, WALL_BOTTOM - 1):
        wy = side_wall_width(y)
        out[y, wy + 1:W - wy - 1, :3] = pal["wall_dark"]
    wy = side_wall_width(WALL_BOTTOM - 4)
    out[WALL_BOTTOM - 4, wy + 1:W - wy - 1, :3] = pal["line"]
    wy = side_wall_width(WALL_BOTTOM - 1)
    out[WALL_BOTTOM - 1, wy + 1:W - wy - 1, :3] = pal["line"]

    if stamp_lights:
        stamp_light_panels(out, pal, panels, with_glow=True)

    return out


# ---------------------------------------------------------------------------
# Pixel-art drawing primitives (crisp 1px grid, no AA, top-left lighting)
# ---------------------------------------------------------------------------

def pset(img, x, y, c):
    h, w = img.shape[:2]
    if 0 <= x < w and 0 <= y < h:
        img[y, x, :3] = c
        if img.shape[2] == 4:
            img[y, x, 3] = 255


def rect(img, x0, y0, w, h, c):
    ih, iw = img.shape[:2]
    x1, y1 = max(0, x0), max(0, y0)
    x2, y2 = min(iw, x0 + w), min(ih, y0 + h)
    if x2 > x1 and y2 > y1:
        img[y1:y2, x1:x2, :3] = c
        if img.shape[2] == 4:
            img[y1:y2, x1:x2, 3] = 255


def box(img, x0, y0, w, h, fill, border=INK, hi=None, sh=None):
    rect(img, x0, y0, w, h, border)
    if w > 2 and h > 2:
        rect(img, x0 + 1, y0 + 1, w - 2, h - 2, fill)
        if hi is not None:
            rect(img, x0 + 1, y0 + 1, w - 2, 1, hi)
            rect(img, x0 + 1, y0 + 1, 1, h - 2, hi)
        if sh is not None:
            rect(img, x0 + 1, y0 + h - 2, w - 2, 1, sh)
            rect(img, x0 + w - 2, y0 + 1, 1, h - 2, sh)


def hline(img, x0, x1, y, c):
    if x1 >= x0:
        rect(img, x0, y, x1 - x0 + 1, 1, c)


def vline(img, x, y0, y1, c):
    if y1 >= y0:
        rect(img, x, y0, 1, y1 - y0 + 1, c)


def line_px(img, x0, y0, x1, y1, c):
    """Crisp Bresenham 1px line."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        pset(img, x, y, c)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def dither_rect(img, x0, y0, w, h, c, level):
    ih, iw = img.shape[:2]
    for y in range(max(0, y0), min(ih, y0 + h)):
        for x in range(max(0, x0), min(iw, x0 + w)):
            if dither(level, x, y):
                pset(img, x, y, c)


def draw_circle_filled(img, cx, cy, r, fill, border=INK, hi=None):
    sz = 2 * r + 3
    ox, oy = cx - r - 1, cy - r - 1
    mask = np.zeros((sz, sz), dtype=bool)
    rad = (r - 0.15) if r >= 4 else (r + 0.1)
    thresh = rad * rad
    for dy in range(sz):
        for dx in range(sz):
            rx, ry = dx - (r + 1), dy - (r + 1)
            if rx * rx + ry * ry <= thresh:
                mask[dy, dx] = True
    if border is not None:
        for dy in range(sz):
            for dx in range(sz):
                if mask[dy, dx]:
                    continue
                if (
                    (dy > 0 and mask[dy - 1, dx])
                    or (dy + 1 < sz and mask[dy + 1, dx])
                    or (dx > 0 and mask[dy, dx - 1])
                    or (dx + 1 < sz and mask[dy, dx + 1])
                ):
                    pset(img, ox + dx, oy + dy, border)
    for dy in range(sz):
        for dx in range(sz):
            if mask[dy, dx]:
                pset(img, ox + dx, oy + dy, fill)
    if hi is not None and r >= 3:
        hx, hy = cx - max(1, r // 2), cy - max(1, r // 2)
        pset(img, hx, hy, hi)
        pset(img, hx + 1, hy, hi)
        pset(img, hx, hy + 1, hi)


def draw_sprite_outlined(img, x0, y0, grid, cmap, outline_c=INK):
    """Draw a pixel-art sprite from string rows, auto-adding 4-connected 1px ink outline."""
    h = len(grid)
    w = len(grid[0])
    occ = np.zeros((h, w), dtype=bool)
    for dy, row in enumerate(grid):
        for dx, ch in enumerate(row):
            if ch != "." and ch != " ":
                occ[dy, dx] = True
    if outline_c is not None:
        for dy in range(-1, h + 1):
            for dx in range(-1, w + 1):
                if 0 <= dy < h and 0 <= dx < w and occ[dy, dx]:
                    continue
                hit = False
                for oy, ox in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    ny, nx = dy + oy, dx + ox
                    if 0 <= ny < h and 0 <= nx < w and occ[ny, nx]:
                        hit = True
                        break
                if hit:
                    pset(img, x0 + dx, y0 + dy, outline_c)
    for dy, row in enumerate(grid):
        for dx, ch in enumerate(row):
            if ch in cmap:
                pset(img, x0 + dx, y0 + dy, cmap[ch])


def draw_sprite_to_rgba(grid, cmap, outline_c=INK):
    """Render an ASCII grid with 1px 4-connected ink outline into a tight transparent RGBA array."""
    h = len(grid)
    w = len(grid[0])
    pad = 1 if outline_c is not None else 0
    arr = np.zeros((h + 2 * pad, w + 2 * pad, 4), dtype=np.uint8)
    draw_sprite_outlined(arr, pad, pad, grid, cmap, outline_c=outline_c)
    # Trim any completely empty outer rows/cols
    ys, xs = np.where(arr[..., 3] > 0)
    return arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def blit_rgba(dst, src, x0, y0):
    """Nearest-neighbor opaque blit of an RGBA sprite onto dst."""
    sh, sw = src.shape[:2]
    dh, dw = dst.shape[:2]
    for dy in range(sh):
        ty = y0 + dy
        if not (0 <= ty < dh):
            continue
        for dx in range(sw):
            tx = x0 + dx
            if not (0 <= tx < dw):
                continue
            if src[dy, dx, 3] > 128:
                dst[ty, tx, :3] = src[dy, dx, :3]


# ===========================================================================
# LOOK 1: upper — De Bovenste Verdieping (Top office floors above the clouds)
# ===========================================================================

def floor_upper(pal):
    """Cool pale-grey executive carpet (kept mid-dark) with subtle 32x24 architectural weave."""
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    ta, tb, tacc = pal["tile_a"], pal["tile_b"], pal["tile_acc"]
    seam_c = pal["tile_seam"]
    ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
    xs = np.arange(SIDE, W - SIDE)[None, :]
    tx = (xs - SIDE) // 32
    ty = (ys - WALL_BOTTOM) // 24
    even = ((tx + ty) & 1) == 0
    sub = np.where(even[..., None], ta, tb).astype(np.uint8)
    # Fine calm architectural carpet grain
    hsh = ((xs * 73856093) ^ (ys * 19349663)) % 29
    sub[hsh == 0] = tacc
    sub[(hsh == 1) & even] = tb
    # Very faint 1px plank seam
    seam = (((xs - SIDE) % 32) == 0) | (((ys - WALL_BOTTOM) % 24) == 0)
    sub[seam] = seam_c
    arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
    return arr


def draw_upper_cloud_window(img, x0, y0, w, h, seed=0, has_sun=False, sun_rel_x=0.72):
    """Floor-to-ceiling glass-and-steel window looking onto a SEA OF CLOUDS BELOW."""
    frame = (78, 92, 110)
    frame_hi = (128, 146, 166)
    frame_sh = (48, 58, 74)
    sky_top = (124, 174, 218)
    sky_mid = (164, 204, 236)
    sky_bot = (198, 224, 244)
    cloud_hi = (246, 250, 254)
    cloud_mid = (212, 226, 240)
    cloud_sh = (162, 184, 210)
    cloud_deep = (126, 152, 184)

    box(img, x0, y0, w, h, sky_mid, border=INK, hi=frame_hi, sh=frame_sh)
    rect(img, x0 + 1, y0 + 1, w - 2, h - 2, frame)
    ix, iy, iw, ih = x0 + 2, y0 + 2, w - 4, h - 4

    # High-altitude pale blue sky bands with Bayer dither transitions
    for dy in range(ih):
        y = iy + dy
        for dx in range(iw):
            x = ix + dx
            if dy < 6:
                c = sky_top
            elif dy == 6:
                c = sky_top if dither(0.5, x, y) else sky_mid
            elif dy < 13:
                c = sky_mid
            elif dy == 13:
                c = sky_mid if dither(0.5, x, y) else sky_bot
            else:
                c = sky_bot
            pset(img, x, y, c)

    # Far-away sun disc (pale cream-yellow, small & crisp, never orange)
    if has_sun:
        scx = ix + int(iw * sun_rel_x)
        scy = iy + 6
        # Subtle dithered halo
        for dy in range(-5, 6):
            for dx in range(-5, 6):
                r2 = dx * dx + dy * dy
                px, py = scx + dx, scy + dy
                if ix <= px < ix + iw and iy <= py < iy + ih:
                    if 9 < r2 <= 25 and dither(0.35, px, py):
                        pset(img, px, py, (226, 238, 244))
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if dx * dx + dy * dy <= 9:
                    px, py = scx + dx, scy + dy
                    if ix <= px < ix + iw and iy <= py < iy + ih:
                        c = (252, 248, 214) if (dx + dy <= 1) else (242, 234, 186)
                        pset(img, px, py, c)

    # SEA OF CLOUDS BELOW at eye height (3 overlapping billowy cloud decks!)
    # Far cloud bank (pale mist)
    for dx in range(iw):
        phase = dx * 0.22 + seed * 1.7
        ridge = int(14.5 + 2.2 * math.sin(phase) + 1.1 * math.cos(phase * 1.9 + 0.5))
        for dy in range(max(0, ridge), ih):
            pset(img, ix + dx, iy + dy, cloud_mid if dy <= ridge + 1 else cloud_sh)

    # Mid bright cumulus billows (puffy white domes)
    bumps = []
    bx = 3 + (seed * 5) % 6
    k = seed * 11 + 3
    while bx < iw + 4:
        br = 4 + (k % 4)
        by = ih - 8 - ((k * 3) % 4)
        bumps.append((bx, by, br))
        bx += br + 3 + (k % 3)
        k += 5
    for cx, cy, r in bumps:
        for dy in range(-r, r + 1):
            for dx in range(-r - 1, r + 2):
                # Slightly flattened wide puffs
                if (dx * dx) / ((r + 1.2) ** 2) + (dy * dy) / ((r - 0.1) ** 2) <= 1.0:
                    px, py = ix + cx + dx, iy + cy + dy
                    if ix <= px < ix + iw and iy <= py < iy + ih:
                        if dy <= -r // 2 or (dy <= 0 and dx <= 0):
                            pset(img, px, py, cloud_hi)
                        elif dy <= 1:
                            pset(img, px, py, cloud_mid)
                        else:
                            pset(img, px, py, cloud_sh)

    # Foreground lower cloud deck filling bottom edge with deep cool undersides
    for dx in range(iw):
        phase = dx * 0.28 + seed * 2.9 + 1.1
        ridge = int(ih - 5.5 + 1.8 * math.sin(phase) + 0.9 * math.sin(phase * 2.3))
        for dy in range(max(0, ridge), ih):
            px, py = ix + dx, iy + dy
            if dy == ridge:
                pset(img, px, py, cloud_hi)
            elif dy == ridge + 1:
                pset(img, px, py, cloud_mid)
            elif dy <= ridge + 3:
                pset(img, px, py, cloud_sh)
            else:
                pset(img, px, py, cloud_deep if dither(0.5, px, py) else cloud_sh)

    # Crisp glass reflection diagonals (top-left of panes)
    for d in range(min(7, ih - 4)):
        pset(img, ix + 2 + d, iy + 1 + d, (238, 248, 255))

    # Sleek vertical steel curtain-wall mullions
    if iw >= 42:
        for mx in (ix + iw // 3, ix + (2 * iw) // 3):
            vline(img, mx, iy, iy + ih - 1, frame_sh)
            vline(img, mx + 1, iy, iy + ih - 1, frame_hi)
    elif iw >= 20:
        mx = ix + iw // 2
        vline(img, mx, iy, iy + ih - 1, frame_sh)
        vline(img, mx + 1, iy, iy + ih - 1, frame_hi)

    # Thin horizontal steel transom near top
    hline(img, ix, ix + iw - 1, iy + 3, frame)

    # Floor-to-ceiling base kickplate rail
    hline(img, x0, x0 + w - 1, y0 + h - 1, frame_hi)
    hline(img, x0, x0 + w - 1, y0 + h, INK)


def draw_slim_palm(img, cx, base_y=53):
    """Slim executive potted palm with arching fronds in a sleek white cylindrical planter."""
    grid = [
        "....ll..ll....",
        "..llmm..mmll..",
        ".lm..lmm..ml..",
        "..l.dmddmd.l..",
        "...ddm..mdd...",
        "..lm..md..ml..",
        ".d...lmd...d..",
        ".....dm.......",
        "......d.......",
        "......t.......",
        "......t.......",
        "......t.......",
        ".....ttt......",
        "....hwwps.....",
        "....hwwps.....",
        "....hwwps.....",
        "....hwwps.....",
        "....hwwps.....",
        "....hwwps.....",
        "....hwwps.....",
        "....hwwps.....",
        ".....pps......",
    ]
    cmap = {
        "l": (110, 184, 102),
        "m": (62, 132, 76),
        "d": (34, 82, 52),
        "t": (98, 72, 54),
        "h": (240, 244, 248),
        "w": (204, 212, 222),
        "p": (162, 172, 186),
        "s": (112, 122, 138),
    }
    draw_sprite_outlined(img, cx - 7, base_y - len(grid), grid, cmap, outline_c=INK)


def draw_water_cooler(img, cx, base_y=53):
    """Lonely executive water cooler: pale-blue bottle on a tall slim white pedestal."""
    grid = [
        "..hhhh..",
        ".hbbbbd.",
        ".hbbbbd.",
        ".hwwwwd.",
        ".hwwwwd.",
        ".hwwwwd.",
        "..bwwd..",
        ".hGGGGs.",
        ".hGGGGs.",
        ".hGRGBs.",
        ".hGGGGs.",
        ".hGDDGs.",
        ".hGDDGs.",
        ".hGGGGs.",
        ".hGGGGs.",
        ".hGGGGs.",
        ".hGGGGs.",
        ".hGGGGs.",
        ".hsssss.",
    ]
    cmap = {
        "h": (226, 244, 254),
        "b": (152, 206, 238),
        "w": (96, 166, 214),
        "d": (62, 118, 166),
        "G": (212, 218, 226),
        "s": (140, 148, 162),
        "D": (76, 86, 102),
        "R": (204, 68, 72),
        "B": (68, 142, 216),
    }
    draw_sprite_outlined(img, cx - 4, base_y - len(grid), grid, cmap, outline_c=INK)


def decorate_upper(img, variant, pal):
    # Subtle glass-and-steel vertical reflection band on slanted side walls
    for y in range(HUD + 4, FLOOR_BOTTOM - 2):
        wy = side_wall_width(y)
        if (y % 28) < 22:
            pset(img, wy - 2, y, (148, 174, 198))
            pset(img, W - 1 - (wy - 2), y, (148, 174, 198))

    # Subtle architectural steel panel seams on the piers between windows
    for sx in (119, 120, 239, 240, 359, 360):
        for y in range(33, 52):
            pset(img, sx, y, pal["wall_dark"] if (sx % 2 == 1) else pal["wall_light"])
    for x in range(22, 458):
        if not (23 <= x < 88 or 152 <= x < 218 or 261 <= x < 327 or 391 <= x < 455):
            pset(img, x, 38, pal["wall_dark"])
            pset(img, x, 39, pal["wall_light"])

    # Tall floor-to-ceiling windows across all 4 bays (y=20..52, h=32)
    # Place far-away sun cleanly inside a single unobstructed glass pane (rel_x=0.50 or 0.83)
    if variant == 0:
        draw_upper_cloud_window(img, 23, 20, 65, 32, seed=1, has_sun=False)
        draw_upper_cloud_window(img, 152, 20, 66, 32, seed=2, has_sun=True, sun_rel_x=0.83)
        draw_upper_cloud_window(img, 261, 20, 66, 32, seed=3, has_sun=False)
        draw_upper_cloud_window(img, 391, 20, 64, 32, seed=4, has_sun=False)
        # Slim potted palm by left pier, lonely executive water cooler by right-center pier
        draw_slim_palm(img, 99, base_y=53)
        draw_water_cooler(img, 381, base_y=53)
    elif variant == 1:
        draw_upper_cloud_window(img, 23, 20, 65, 32, seed=5, has_sun=True, sun_rel_x=0.18)
        draw_upper_cloud_window(img, 152, 20, 66, 32, seed=6, has_sun=False)
        draw_upper_cloud_window(img, 261, 20, 66, 32, seed=7, has_sun=False)
        draw_upper_cloud_window(img, 391, 20, 64, 32, seed=8, has_sun=False)
        draw_water_cooler(img, 99, base_y=53)
        draw_slim_palm(img, 339, base_y=53)
    else:
        draw_upper_cloud_window(img, 23, 20, 65, 32, seed=9, has_sun=False)
        draw_upper_cloud_window(img, 152, 20, 66, 32, seed=10, has_sun=False)
        draw_upper_cloud_window(img, 261, 20, 66, 32, seed=11, has_sun=False)
        draw_upper_cloud_window(img, 391, 20, 64, 32, seed=12, has_sun=True, sun_rel_x=0.50)
        draw_slim_palm(img, 141, base_y=53)
        draw_water_cooler(img, 339, base_y=53)


# ===========================================================================
# LOOK 2: roof — Het Dak (Tower roof at night, wind-swept & high)
# ===========================================================================

def make_floor_roof(variant):
    """Dark grey tar roofing with fine gravel dither, metal hatch outlines & dull yellow safety lines."""
    def _fn(pal):
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        tar_a = pal["tile_a"]      # (44, 48, 56)
        tar_b = pal["tile_b"]      # (37, 41, 49)
        gravel_hi = (52, 56, 66)
        gravel_lo = (31, 34, 42)
        seam_c = (28, 31, 38)
        yel = (140, 122, 52)       # dull weathered safety yellow (NOT orange!)
        yel_sh = (102, 88, 40)
        hatch_f = (54, 60, 70)
        hatch_hi = (66, 72, 84)
        hatch_d = (26, 29, 36)

        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        # Broad tar roll strips (40px wide roofing felt membranes)
        strip = (((xs - SIDE) // 40) + ys * 0) & 1
        sub = np.where((strip == 0)[..., None], tar_a, tar_b).astype(np.uint8)

        # Fine gravel dither (ordered + deterministic sparse pebble speckle, low contrast)
        h1 = ((xs * 374761393 + ys * 668265263 + variant * 1337) ^ (xs * 1274126177)) & 0xFF
        bmask = BAYER[ys & 3, xs & 3]
        sub[(h1 < 32) & (bmask < 0.5)] = gravel_hi
        sub[(h1 >= 210) & (bmask >= 0.35)] = gravel_lo
        # Subtle tar membrane overlap seam every 40px
        sub[(((xs - SIDE) % 40) + ys * 0) == 0] = seam_c
        arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub

        # Painted safety lines in dull yellow: crisp perimeter warning border (inset 12px from walls)
        # Skip door zones cleanly so paths stay inviting
        def draw_dashed_h(x0, x1, y):
            for x in range(x0, x1 + 1):
                if 220 <= x <= 260:
                    continue
                if ((x // 8) % 2) == 0:
                    # Slight weathering wear
                    if ((x * 19 + y * 7 + variant * 5) % 13) != 0:
                        arr[y, x] = yel
                        arr[y + 1, x] = yel_sh

        def draw_dashed_v(x, y0, y1):
            for y in range(y0, y1 + 1):
                if 132 <= y <= 172:
                    continue
                if ((y // 8) % 2) == 0:
                    if ((x * 11 + y * 17 + variant * 3) % 13) != 0:
                        arr[y, x] = yel
                        arr[y, x + 1] = yel_sh

        draw_dashed_h(34, W - 36, WALL_BOTTOM + 10)
        draw_dashed_h(26, W - 28, FLOOR_BOTTOM - 12)
        draw_dashed_v(32, WALL_BOTTOM + 12, FLOOR_BOTTOM - 14)
        draw_dashed_v(W - 34, WALL_BOTTOM + 12, FLOOR_BOTTOM - 14)

        # A few flat metal roof-hatch outlines near outer margins (out of center combat lane)
        hatches = [
            [(52, 82, 26, 22), (398, 214, 28, 22), (398, 84, 22, 18)],
            [(394, 80, 26, 22), (56, 212, 28, 22), (54, 86, 22, 18)],
            [(54, 206, 26, 22), (398, 86, 26, 22), (394, 214, 22, 18)],
        ][variant]
        for hx, hy, hw, hh in hatches:
            # Outer recessed dark rim
            arr[hy:hy + hh, hx:hx + hw] = hatch_d
            # Inner flat metal lid
            arr[hy + 1:hy + hh - 1, hx + 1:hx + hw - 1] = hatch_f
            # Subtle top-left bevel
            arr[hy + 1, hx + 1:hx + hw - 1] = hatch_hi
            arr[hy + 1:hy + hh - 1, hx + 1] = hatch_hi
            # Hinges & recessed handle slot
            arr[hy + 3:hy + 5, hx + 4:hx + 7] = hatch_d
            arr[hy + 3:hy + 5, hx + hw - 7:hx + hw - 4] = hatch_d
            arr[hy + hh - 4, hx + hw // 2 - 3:hx + hw // 2 + 3] = hatch_d
            # Subtle inner perimeter seam
            arr[hy + 3, hx + 3:hx + hw - 3] = (46, 51, 61)
            arr[hy + hh - 3, hx + 3:hx + hw - 3] = (46, 51, 61)
            # Faint yellow safety corner brackets around hatch
            for dx in range(-2, 4):
                arr[hy - 2, hx + dx] = yel_sh
                arr[hy + hh + 1, hx + hw - 1 - dx] = yel_sh

        return arr
    return _fn


def draw_night_sky_band(img, y0, y1, seed=0):
    """Deep blue night sky clipped cleanly inside slanted side walls, with Bayer dither bands and crisp 1px stars."""
    sky_top = (14, 20, 44)
    sky_mid = (20, 30, 62)
    sky_low = (28, 42, 80)
    h = y1 - y0
    for y in range(y0, y1):
        dy = y - y0
        wy = side_wall_width(y)
        for x in range(wy + 1, W - wy - 1):
            if dy < h // 3:
                c = sky_top
            elif dy == h // 3:
                c = sky_top if dither(0.5, x, y) else sky_mid
            elif dy < (2 * h) // 3:
                c = sky_mid
            elif dy == (2 * h) // 3:
                c = sky_mid if dither(0.5, x, y) else sky_low
            else:
                c = sky_low
            pset(img, x, y, c)
            hs = ((x * 2654435761 ^ y * 2246822519) + seed * 1013) & 0xFF
            if dy < h - 4 and hs == 0:
                pset(img, x, y, (224, 232, 250))
            elif dy < h - 2 and hs == 7:
                pset(img, x, y, (132, 154, 198))


def draw_crescent_moon(img, cx, cy):
    """Thin crisp silver-cream crescent moon in the night sky."""
    moon_hi = (244, 242, 220)
    moon_mid = (204, 208, 204)
    for dy in range(-5, 6):
        for dx in range(-5, 6):
            r_out = dx * dx + dy * dy
            r_in = (dx - 1.9) ** 2 + (dy + 0.6) ** 2
            if r_out <= 20 and r_in > 16.5:
                pset(img, cx + dx, cy + dy, moon_hi if dx <= 0 else moon_mid)


def draw_radio_mast(img, cx, top_y, bot_y, wide=False):
    """Tall rooftop radio lattice mast with crossbar antenna and single-pixel red blinking lamp."""
    steel = (78, 88, 104)
    steel_hi = (118, 130, 148)
    red_lamp = (236, 62, 66)
    red_glow = (118, 38, 56)

    # Tiny red blinking lamp at tip (single bright pixel + subtle 4-neighbor dim glow)
    for ox, oy in ((-1, 0), (1, 0), (0, -1)):
        pset(img, cx + ox, top_y + oy, red_glow)
    pset(img, cx, top_y, red_lamp)

    # Mast pole & lattice
    if wide:
        for y in range(top_y + 1, bot_y + 1):
            t = (y - top_y) / max(1, bot_y - top_y)
            half = 1 + int(t * 3.5)
            pset(img, cx - half - 1, y, INK)
            pset(img, cx - half, y, steel_hi)
            pset(img, cx + half, y, steel)
            pset(img, cx + half + 1, y, INK)
            if (y % 4) == 0:
                hline(img, cx - half, cx + half, y, steel)
            elif (y % 4) == 2:
                pset(img, cx, y, steel)
        # Horizontal dipole antenna bars near top
        for ay, span in ((top_y + 4, 5), (top_y + 8, 7)):
            hline(img, cx - span, cx + span, ay - 1, INK)
            hline(img, cx - span, cx + span, ay, steel_hi)
            hline(img, cx - span, cx + span, ay + 1, INK)
    else:
        vline(img, cx - 1, top_y + 1, bot_y, INK)
        vline(img, cx, top_y + 1, bot_y, steel_hi)
        vline(img, cx + 1, top_y + 1, bot_y, INK)
        # Small yagi antenna twigs
        for ay, span in ((top_y + 4, 4), (top_y + 7, 6)):
            hline(img, cx - span, cx + span, ay, steel)
            pset(img, cx - span, ay - 1, steel_hi)
            pset(img, cx + span, ay - 1, steel)


def draw_satellite_dish(img, cx, base_y, face_right=True):
    """Rooftop parabolic satellite dish on a steel mount."""
    if face_right:
        grid = [
            ".h......",
            "hmd...f.",
            "hmmd.s..",
            ".hmms...",
            "..hmmd..",
            "...hmmd.",
            "....dd..",
            "...pp...",
            "..pppp..",
        ]
    else:
        grid = [
            "......h.",
            ".f...dmh",
            "..s.dmmh",
            "...smmh.",
            "..dmmh..",
            ".dmmh...",
            "..dd....",
            "...pp...",
            "..pppp..",
        ]
    cmap = {
        "h": (208, 216, 228),
        "m": (146, 158, 174),
        "d": (86, 96, 114),
        "s": (110, 120, 136),
        "f": (228, 88, 88),
        "p": (68, 76, 90),
    }
    draw_sprite_outlined(img, cx - 4, base_y - len(grid), grid, cmap, outline_c=INK)


def draw_rooftop_ac(img, x0, base_y=52):
    """Big industrial rooftop HVAC air-con unit with louver slats, exhaust grille & pipes."""
    w, h = 44, 22
    y0 = base_y - h
    body = (92, 100, 112)
    hi = (128, 138, 152)
    sh = (58, 64, 76)
    dark = (30, 34, 44)
    # Main unit chassis
    box(img, x0, y0, w, h, body, border=INK, hi=hi, sh=sh)
    # Top metal cap overhang + exhaust fan shroud
    rect(img, x0 - 1, y0, w + 2, 3, INK)
    hline(img, x0, x0 + w - 1, y0 + 1, hi)
    box(img, x0 + 6, y0 - 4, 14, 5, sh, border=INK, hi=hi)
    hline(img, x0 + 8, x0 + 17, y0 - 2, dark)
    # Left circular fan grille (13x13)
    fcx, fcy = x0 + 12, y0 + 12
    draw_circle_filled(img, fcx, fcy, 6, dark, border=INK)
    # Fan blades + safety crossbars
    for dx, dy in ((-3, -2), (-2, -1), (2, 1), (3, 2), (-2, 2), (-1, 1), (1, -1), (2, -2)):
        pset(img, fcx + dx, fcy + dy, (64, 72, 86))
    hline(img, fcx - 5, fcx + 5, fcy, (84, 92, 106))
    vline(img, fcx, fcy - 5, fcy + 5, (84, 92, 106))
    pset(img, fcx, fcy, hi)
    # Right louver vent panel
    box(img, x0 + 23, y0 + 5, 17, 13, sh, border=INK)
    for ly in range(y0 + 7, y0 + 16, 2):
        hline(img, x0 + 25, x0 + 37, ly, dark)
        hline(img, x0 + 25, x0 + 37, ly + 1, (108, 116, 128))
    # Tiny blinking red & green status LEDs + conduit pipe on side
    pset(img, x0 + 24, y0 + 3, (96, 212, 108))
    pset(img, x0 + 26, y0 + 3, (236, 64, 68))
    # Side ductwork pipe curving down into parapet
    rect(img, x0 + w - 1, y0 + 12, 6, 4, INK)
    hline(img, x0 + w, x0 + w + 3, y0 + 13, hi)
    hline(img, x0 + w, x0 + w + 3, y0 + 14, sh)
    rect(img, x0 + w + 3, y0 + 14, 3, base_y - (y0 + 14), INK)
    vline(img, x0 + w + 4, y0 + 14, base_y - 1, body)


def draw_catenary_cable(img, x0, y0, x1, y1, sag=4, c=(26, 28, 38)):
    """Crisp 1px sagging cable between two rooftop points."""
    steps = max(abs(x1 - x0), abs(y1 - y0)) * 2
    for i in range(steps + 1):
        t = i / max(1, steps)
        x = round(x0 + (x1 - x0) * t)
        y = round(y0 + (y1 - y0) * t + sag * math.sin(math.pi * t))
        pset(img, x, y, c)


def draw_concrete_parapet(img, pal, parapet_y=43):
    """Low concrete parapet wall across the back wall band with light coping and seams."""
    coping_hi = pal["wall_light"]
    wall_m = pal["wall"]
    wall_d = pal["wall_dark"]
    line_c = pal["line"]
    # Coping slab (y = parapet_y .. parapet_y + 2)
    for y in range(parapet_y, WALL_BOTTOM):
        wy = side_wall_width(y)
        x_lo, x_hi = wy + 1, W - wy - 1
        if y == parapet_y:
            hline(img, x_lo, x_hi - 1, y, INK)
        elif y == parapet_y + 1:
            hline(img, x_lo, x_hi - 1, y, coping_hi)
        elif y == parapet_y + 2:
            hline(img, x_lo, x_hi - 1, y, wall_m)
        elif y == parapet_y + 3:
            hline(img, x_lo, x_hi - 1, y, wall_d)
        elif y == WALL_BOTTOM - 1:
            hline(img, x_lo, x_hi - 1, y, line_c)
        else:
            for x in range(x_lo, x_hi):
                # Subtle floodlight illumination under LIGHTS_X
                c = wall_m
                for lx in LIGHTS_X:
                    dist = abs(x - lx)
                    if dist < 34:
                        lv = (1.0 - dist / 34.0) * 0.75
                        if dither(lv, x, y):
                            c = coping_hi
                if y >= WALL_BOTTOM - 3 and dither(0.5, x, y):
                    c = wall_d
                pset(img, x, y, c)
    # Concrete expansion joints
    for jx in range(36, W - 36, 32):
        if TOP_DOOR_X0 - 4 <= jx <= TOP_DOOR_X1 + 4:
            continue
        vline(img, jx, parapet_y + 1, WALL_BOTTOM - 2, wall_d)
        vline(img, jx + 1, parapet_y + 2, WALL_BOTTOM - 2, coping_hi)


def decorate_roof(img, variant, pal, panels):
    # Replace back wall upper band (y=18..43) with deep blue night sky & stars clipped to slanted side walls
    draw_night_sky_band(img, HUD, 44, seed=variant * 13 + 3)

    # Side-wall concrete parapet expansion joints
    for y in range(HUD + 6, FLOOR_BOTTOM - 4, 22):
        wy = side_wall_width(y)
        hline(img, 6, wy - 1, y, pal["wall_dark"])
        hline(img, W - wy, W - 7, y, pal["wall_dark"])

    # Crescent moon in an open night-sky bay
    moon_pos = [(194, 27), (308, 26), (56, 26)][variant]
    draw_crescent_moon(img, moon_pos[0], moon_pos[1])

    # Behind-parapet distant rooftop silhouettes (antennas, radio masts, cables)
    if variant == 0:
        draw_radio_mast(img, 36, 19, 44, wide=True)
        draw_radio_mast(img, 62, 23, 44, wide=False)
        draw_catenary_cable(img, 38, 27, 62, 31, sag=4)
        draw_catenary_cable(img, 62, 31, 90, 38, sag=3)
        draw_satellite_dish(img, 166, 44, face_right=True)
        draw_radio_mast(img, 212, 20, 44, wide=False)
        draw_radio_mast(img, 412, 20, 44, wide=True)
        draw_satellite_dish(img, 442, 44, face_right=False)
        draw_catenary_cable(img, 386, 34, 412, 28, sag=4)
    elif variant == 1:
        draw_satellite_dish(img, 44, 44, face_right=True)
        draw_radio_mast(img, 76, 19, 44, wide=True)
        draw_catenary_cable(img, 76, 28, 102, 36, sag=3)
        draw_radio_mast(img, 272, 20, 44, wide=True)
        draw_radio_mast(img, 404, 22, 44, wide=False)
        draw_satellite_dish(img, 434, 44, face_right=False)
        draw_catenary_cable(img, 404, 30, 434, 36, sag=3)
    else:
        draw_radio_mast(img, 80, 20, 44, wide=False)
        draw_radio_mast(img, 164, 19, 44, wide=True)
        draw_satellite_dish(img, 198, 44, face_right=True)
        draw_catenary_cable(img, 164, 29, 198, 36, sag=3)
        draw_radio_mast(img, 274, 21, 44, wide=False)
        draw_satellite_dish(img, 310, 44, face_right=False)
        draw_radio_mast(img, 442, 19, 44, wide=True)

    # Low concrete parapet across y=43..55
    draw_concrete_parapet(img, pal, parapet_y=43)

    # Big rooftop HVAC air-con unit sitting right against the parapet (foreground!)
    ac_x = [268, 160, 392][variant]
    draw_rooftop_ac(img, ac_x, base_y=52)

    # Re-stamp rooftop floodlight gantries at exact LIGHTS_X positions (no glow bleed over sky!)
    # Small steel support legs connecting floodlight hood down to the parapet
    for lx in LIGHTS_X:
        for sx in (lx - 24, lx + 23):
            vline(img, sx, 31, 43, INK)
            vline(img, sx + 1, 31, 43, (78, 86, 100))
    stamp_light_panels(img, pal, panels, with_glow=False)

    # Clean dark outer trim at top (row 18) & side-wall inner edge restoration
    for y in range(HUD, WALL_BOTTOM):
        wy = side_wall_width(y)
        pset(img, wy, y, pal["line"])
        pset(img, W - 1 - wy, y, pal["line"])


# ===========================================================================
# LOOK 3: strato — Het Stratosfeerkantoor (Office floating in stratosphere)
# ===========================================================================

def make_floor_strato(variant):
    """Pale office carpet tiles drifting apart with dark blue-violet sky gaps showing through."""
    def _fn(pal):
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        sky_a = (16, 18, 42)      # deep dark blue-violet stratosphere sky
        sky_b = (22, 24, 54)
        tile_a = pal["tile_a"]    # (66, 72, 86) pale cool office carpet (mid-dark)
        tile_b = pal["tile_b"]    # (56, 62, 76)
        tile_hi = (74, 80, 96)    # calm top-left floating tile lip
        tile_edge = (32, 36, 50)  # tile thickness underside
        tile_acc = pal["tile_acc"]

        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        # Base void sky with subtle ordered dither
        bgrid = BAYER[ys & 3, xs & 3]
        sub = np.empty((FLOOR_BOTTOM - WALL_BOTTOM, W - 2 * SIDE, 3), dtype=np.uint8)
        sub[:] = sky_a
        grad = (ys - WALL_BOTTOM) / float(FLOOR_BOTTOM - WALL_BOTTOM)
        sub[(grad * 0.45) > bgrid] = sky_b
        # Sparse tiny stars peeking through sky gaps
        hstar = ((xs * 374761393 + ys * 668265263 + variant * 997) ^ (xs * 1274126177)) & 0xFFFF
        sub[hstar < 90] = (146, 162, 212)

        # Grid of 24x24 cells; compute distance per TILE CENTER so every tile stays a crisp unbroken rectangle!
        cell = 24
        tx = (xs - SIDE) // cell
        ty = (ys - WALL_BOTTOM) // cell
        lx = (xs - SIDE) % cell
        ly = (ys - WALL_BOTTOM) % cell

        # Tile center coordinates (constant per tile!)
        tcx = (SIDE + tx * cell + cell * 0.5 - W / 2.0) / 210.0
        tcy = (WALL_BOTTOM + ty * cell + cell * 0.5 - 160.0) / 100.0
        tr2 = tcx * tcx + tcy * tcy

        th = ((tx * 37 + ty * 91 + variant * 29) ^ (tx * 17)) & 0xFF
        # Slightly wider gaps near the outer perimeter as tiles drift apart, cleanly per tile!
        tw = np.where(tr2 > 0.72, 18, np.where(tr2 > 0.45, 19, 20))
        th_sz = np.where(tr2 > 0.72, 18, np.where(tr2 > 0.45, 19, 20))
        ox = 1 + (th % (cell - tw - 1))
        oy = 1 + ((th >> 2) % (cell - th_sz - 1))

        # Occasional drifted-away missing tile only on very outer corners
        missing = (tr2 > 0.90) & ((th % 5) == 0)

        in_tile = (~missing) & (lx >= ox) & (lx < ox + tw) & (ly >= oy) & (ly < oy + th_sz)
        # 2px tile thickness visible below bottom edge
        in_thick = (~missing) & (lx >= ox) & (lx < ox + tw) & (ly >= oy + th_sz) & (ly < oy + th_sz + 2)
        sub[in_thick] = tile_edge

        even = ((tx + ty) & 1) == 0
        tcol = np.where(even[..., None], tile_a, tile_b).astype(np.uint8)
        # Fine carpet weave speckle
        weave = ((xs * 73856093) ^ (ys * 19349663)) % 23
        tcol[weave == 0] = tile_acc
        sub[in_tile] = tcol[in_tile]

        # Crisp 1px top-left highlight edge on each floating tile
        is_top = in_tile & ((ly == oy) | (lx == ox))
        sub[is_top] = tile_hi
        # Dark 1px bottom-right edge
        is_bot = in_tile & ((ly == oy + th_sz - 1) | (lx == ox + tw - 1))
        sub[is_bot] = (44, 48, 62)

        arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
        return arr
    return _fn


def draw_strato_horizon_pixel(img, x, y, wx0, wy0, ww, wh, seed=0):
    """Draw one pixel of the stratosphere view: curved Earth horizon, thin blue atmosphere, dark violet sky, stars."""
    # Gentle Earth curve spanning the full room width (centered at x=240)
    dx = (x - 240.0) / 220.0
    # Horizon y sits around y=40 at center, dipping to y=45.5 near screen edges (visible in portholes too!)
    horizon_y = 39.8 + 5.6 * (dx * dx)
    dy = y - horizon_y
    if dy >= 3.0:
        # Deep Earth ocean / clouds far below
        c = (34, 82, 148)
        if ((x * 7 + y * 13 + seed * 19) % 17) < 3 and dither(0.6, x, y):
            c = (158, 198, 228)  # distant cloud wisp
    elif dy >= 1.2:
        c = (54, 134, 212)       # bright blue lower atmosphere
    elif dy >= 0.0:
        c = (132, 216, 252)      # crisp thin glowing blue atmosphere line!
    elif dy >= -2.0:
        c = (56, 108, 188) if dither(0.55, x, y) else (32, 46, 104)
    elif dy >= -6.0:
        c = (28, 30, 74) if dither(0.6, x, y) else (20, 20, 56)
    else:
        c = (16, 16, 44) if dither(0.5, x, y) else (12, 12, 34)
        # First stars in the dark violet upper sky
        hs = ((x * 2654435761 ^ y * 2246822519) + seed * 313) & 0xFF
        if hs == 0:
            c = (232, 238, 255)
        elif hs == 11:
            c = (144, 158, 214)
    pset(img, x, y, c)


def draw_strato_window(img, x0, y0, w, h, seed=0):
    """Wide stratosphere observation window showing curved Earth horizon & thin blue atmosphere line."""
    frame = (132, 142, 160)
    frame_hi = (224, 232, 244)
    box(img, x0, y0, w, h, frame, border=INK, hi=frame_hi, sh=(88, 96, 114))
    ix, iy, iw, ih = x0 + 2, y0 + 2, w - 4, h - 4
    rect(img, ix - 1, iy - 1, iw + 2, ih + 2, INK)
    for y in range(iy, iy + ih):
        for x in range(ix, ix + iw):
            draw_strato_horizon_pixel(img, x, y, ix, iy, iw, ih, seed=seed)


def draw_porthole(img, cx, cy, r=9, seed=0):
    """Crisp circular spacecraft/office porthole in the white wall showing the curved stratosphere."""
    rim = (136, 146, 164)
    rim_hi = (224, 232, 242)
    rim_sh = (82, 90, 108)
    # Outer metallic rim
    draw_circle_filled(img, cx, cy, r, rim, border=INK)
    # Top-left highlight arc, bottom-right shadow arc on rim
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d2 = dx * dx + dy * dy
            if (r - 2.3) ** 2 <= d2 <= (r - 0.1) ** 2:
                if dx + dy < -2:
                    pset(img, cx + dx, cy + dy, rim_hi)
                elif dx + dy > 3:
                    pset(img, cx + dx, cy + dy, rim_sh)
    # Inner dark bezel + stratosphere glass
    ir = r - 2
    for dy in range(-ir, ir + 1):
        for dx in range(-ir, ir + 1):
            d2 = dx * dx + dy * dy
            if (ir - 0.9) ** 2 < d2 <= (ir + 0.3) ** 2:
                pset(img, cx + dx, cy + dy, INK)
            elif d2 <= (ir - 0.9) ** 2:
                draw_strato_horizon_pixel(img, cx + dx, cy + dy, cx - ir, cy - ir, 2 * ir, 2 * ir, seed=seed)
    # Tiny rivets at 4 cardinal points on rim
    for ox, oy in ((0, -r + 1), (0, r - 1), (-r + 1, 0), (r - 1, 0)):
        pset(img, cx + ox, cy + oy, INK)
    # Crisp 2px glass glint
    pset(img, cx - ir // 2, cy - ir // 2, (218, 238, 255))


def draw_mini_floating_items_strato(img, variant):
    """Small frozen floating office items drifting at odd angles on the stratosphere back wall."""
    # 1. Upside-down desk chair (5-star wheels UP, backrest DOWN, brighter steel so it pops!)
    chair_upside = [
        "w..w..w",
        ".sssss.",
        "...s...",
        "..hhh..",
        ".hbbbd.",
        ".hbbbd.",
        "..ddd..",
        ".hbbbd.",
        ".hbbbd.",
        "..ddd..",
    ]
    chair_cmap = {
        "w": (76, 86, 108), "s": (204, 214, 228),
        "h": (146, 166, 194), "b": (96, 114, 144), "d": (56, 68, 92),
    }

    # 2. Tilted floating monitor (blank dark screen)
    mon = [
        "..hhhhhhh.",
        ".hssssssbd",
        ".hsgggssbd",
        "hssgssssbd",
        "hssssssbd.",
        ".bbbbbbd..",
        "...dd.....",
        "..dddd....",
    ]
    mon_cmap = {
        "h": (166, 176, 194), "b": (92, 102, 120), "d": (54, 62, 78),
        "s": (26, 36, 56), "g": (78, 108, 148),
    }

    # 3. Loose blank floating papers (drifting sheets)
    papers = [
        ".hhhh..",
        "hwwwws.",
        "hwwwws.",
        ".ssss..",
        "...hhhh",
        "..hwwww",
        "..hwwww",
        "...ssss",
    ]
    paper_cmap = {"h": (248, 248, 242), "w": (222, 226, 234), "s": (156, 164, 182)}

    # 4. Floating stapler (red/grey, tilted)
    stapler = [
        "..hhhh.",
        ".hrrrrd",
        "hrrrrd.",
        ".m..dd.",
        ".gggg..",
    ]
    stapler_cmap = {
        "h": (232, 112, 116), "r": (196, 58, 66), "d": (122, 34, 42),
        "m": (186, 196, 212), "g": (82, 90, 106),
    }

    # 5. Floating coffee mug + tiny floating coffee drops
    mug = [
        ".c...c.",
        "..hhh..",
        ".hccch.",
        ".hwwwdh",
        ".hwtdd.",
        "..ddd..",
    ]
    mug_cmap = {
        "h": (244, 240, 230), "w": (208, 204, 194), "t": (56, 166, 170),
        "d": (132, 128, 122), "c": (78, 48, 36),
    }

    # 6. Floating desk lamp (tilted)
    lamp = [
        "..hhh..",
        ".hyyyd.",
        "hbyyydd",
        "..dd.a.",
        "....a..",
        "...a...",
        "..yyd..",
    ]
    lamp_cmap = {
        "h": (242, 226, 144), "y": (202, 178, 86), "d": (132, 110, 44),
        "b": (248, 246, 218), "a": (152, 164, 182),
    }

    # Position every floating item cleanly inside open window space or clear white wall (never clipping porthole rims!)
    layouts = [
        # (chair, monitor, papers, stapler, mug, lamp)
        ((31, 26), (52, 27), (71, 29), (153, 39), (275, 31), (308, 26)),
        ((162, 26), (192, 27), (262, 35), (402, 33), (434, 30), (54, 39)),
        ((32, 26), (164, 27), (194, 30), (68, 34), (404, 32), (432, 26)),
    ]
    p_ch, p_mn, p_pp, p_st, p_mg, p_lm = layouts[variant]
    draw_sprite_outlined(img, p_ch[0], p_ch[1], chair_upside, chair_cmap)
    draw_sprite_outlined(img, p_mn[0], p_mn[1], mon, mon_cmap)
    draw_sprite_outlined(img, p_pp[0], p_pp[1], papers, paper_cmap)
    draw_sprite_outlined(img, p_st[0], p_st[1], stapler, stapler_cmap)
    draw_sprite_outlined(img, p_mg[0], p_mg[1], mug, mug_cmap)
    draw_sprite_outlined(img, p_lm[0], p_lm[1], lamp, lamp_cmap)


def decorate_strato(img, variant, pal):
    # Subtle side-wall porthole slots showing dark stratosphere sky
    for py in (78, 112, 194, 230):
        wy = side_wall_width(py)
        rect(img, wy - 5, py, 3, 9, INK)
        rect(img, wy - 4, py + 1, 1, 7, (28, 36, 86))
        pset(img, wy - 4, py + 6, (112, 192, 242))
        rect(img, W - wy + 2, py, 3, 9, INK)
        rect(img, W - wy + 3, py + 1, 1, 7, (28, 36, 86))
        pset(img, W - wy + 3, py + 6, (112, 192, 242))

    # Mix of wide curved-horizon windows and circular portholes across the 4 bays
    if variant == 0:
        draw_strato_window(img, 24, 22, 62, 28, seed=1)
        draw_porthole(img, 174, 36, r=10, seed=2)
        draw_porthole(img, 206, 36, r=10, seed=3)
        draw_strato_window(img, 264, 22, 62, 28, seed=4)
        draw_porthole(img, 412, 36, r=10, seed=5)
        draw_porthole(img, 442, 36, r=10, seed=6)
    elif variant == 1:
        draw_porthole(img, 42, 36, r=10, seed=7)
        draw_porthole(img, 74, 36, r=10, seed=8)
        draw_strato_window(img, 154, 22, 62, 28, seed=9)
        draw_porthole(img, 282, 36, r=10, seed=10)
        draw_porthole(img, 312, 36, r=10, seed=11)
        draw_strato_window(img, 394, 22, 60, 28, seed=12)
    else:
        draw_strato_window(img, 24, 22, 62, 28, seed=13)
        draw_strato_window(img, 154, 22, 62, 28, seed=14)
        draw_porthole(img, 282, 36, r=10, seed=15)
        draw_porthole(img, 312, 36, r=10, seed=16)
        draw_strato_window(img, 394, 22, 60, 28, seed=17)

    # Floating office equipment frozen in mid-air across the bays!
    draw_mini_floating_items_strato(img, variant)


# ===========================================================================
# LOOK 4: orbit — De Baan (Space station office module in orbit)
# ===========================================================================

def make_floor_orbit(variant):
    """Grey metal space-station deck plates with corner rivets and a soft grid."""
    def _fn(pal):
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        pa = pal["tile_a"]       # (58, 64, 74)
        pb = pal["tile_b"]       # (51, 57, 67)
        seam = pal["grid_seam"]  # (32, 36, 46)
        hi = pal["tile_hi"]      # (70, 78, 90)
        riv_d = (28, 32, 42)
        riv_h = (82, 90, 104)

        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        pw, ph = 32, 24
        tx = (xs - SIDE) // pw
        ty = (ys - WALL_BOTTOM) // ph
        # Running-bond slight offset on odd rows for structural deck plates
        x_off = (xs - SIDE + (ty & 1) * 16)
        px = x_off % pw
        py = (ys - WALL_BOTTOM) % ph
        ptx = x_off // pw
        even = ((ptx + ty) & 1) == 0
        sub = np.where(even[..., None], pa, pb).astype(np.uint8)

        # Soft top-left metallic bevel inside each plate
        sub[(px == 1) & (py > 0) & (py < ph - 1)] = hi
        sub[(py == 1) & (px > 0) & (px < pw - 1)] = hi
        # Crisp soft grid seams
        sub[(px == 0) | (py == 0)] = seam
        # Subtle recessed center seam line on occasional plates
        phash = ((ptx * 31 + ty * 73 + variant * 17) ^ (ptx * 11)) % 7
        sub[(phash == 0) & (py == ph // 2) & (px >= 4) & (px <= pw - 5) & ((px & 1) == 0)] = seam

        # Crisp corner rivets (1px dark dot + 1px top-left highlight)
        for rx, ry in ((3, 3), (pw - 4, 3), (3, ph - 4), (pw - 4, ph - 4)):
            sub[(px == rx) & (py == ry)] = riv_d
            sub[(px == rx - 1) & (py == ry - 1)] = riv_h

        arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
        return arr
    return _fn


def draw_station_padded_wall(img, pal):
    """White padded station panels with quilted seams and blue-grey EVA handrails."""
    seam_d = pal["wall_dark"]
    seam_h = pal["wall_light"]
    # Vertical padded bulkhead seams across back wall (y=22..51)
    for px0 in range(24, 456, 20):
        for y in range(22, 51):
            if y <= 32 and ((90 <= px0 <= 150) or (330 <= px0 <= 390)):
                continue
            if TOP_DOOR_X0 - 2 <= px0 <= TOP_DOOR_X1 + 2:
                continue
            pset(img, px0, y, seam_d)
            pset(img, px0 + 1, y, seam_h)
    # Horizontal mid-seam between upper and lower padded cushions
    for x in range(22, 458):
        if TOP_DOOR_X0 <= x <= TOP_DOOR_X1:
            continue
        pset(img, x, 37, seam_d)
        pset(img, x, 38, seam_h)

    # Vertical EVA handrails mounted along the slanted side walls
    rail = (86, 134, 178)
    rail_hi = (146, 192, 226)
    for seg_y0, seg_y1 in ((74, 108), (190, 226)):
        for y in range(seg_y0, seg_y1 + 1):
            wy = side_wall_width(y)
            pset(img, wy - 4, y, INK)
            pset(img, wy - 3, y, rail_hi if y < seg_y1 else rail)
            pset(img, wy - 2, y, INK)
            pset(img, W - wy + 1, y, INK)
            pset(img, W - wy + 2, y, rail_hi if y < seg_y1 else rail)
            pset(img, W - wy + 3, y, INK)


def draw_orbit_handrail(img, x0, x1, y):
    """Horizontal tubular space-station handrail mounted on white padded wall."""
    rail = (74, 126, 174)
    rail_hi = (142, 194, 232)
    bracket = (72, 78, 92)
    # Shadow below rail
    hline(img, x0 + 1, x1 - 1, y + 3, (152, 160, 174))
    # End brackets
    rect(img, x0, y, 3, 4, INK)
    pset(img, x0 + 1, y + 1, bracket)
    rect(img, x1 - 2, y, 3, 4, INK)
    pset(img, x1 - 1, y + 1, bracket)
    # Rail bar
    hline(img, x0 + 2, x1 - 2, y, INK)
    hline(img, x0 + 2, x1 - 2, y + 1, rail_hi)
    hline(img, x0 + 2, x1 - 2, y + 2, rail)
    hline(img, x0 + 2, x1 - 2, y + 3, INK)


def draw_orbit_earth_window(img, x0, y0, w=66, h=29, solar_right=True, seed=0):
    """Wide orbital cupola window showing Earth's blue curve + white cloud swirls, black starfield, and solar panel wing."""
    frame = (102, 110, 126)
    frame_hi = (176, 184, 198)
    frame_sh = (58, 64, 78)
    box(img, x0, y0, w, h, frame, border=INK, hi=frame_hi, sh=frame_sh)
    ix, iy, iw, ih = x0 + 2, y0 + 2, w - 4, h - 4
    rect(img, ix - 1, iy - 1, iw + 2, ih + 2, INK)

    # Corner hull bolts on thick frame
    for bx, by in ((x0 + 1, y0 + 1), (x0 + w - 2, y0 + 1), (x0 + 1, y0 + h - 2), (x0 + w - 2, y0 + h - 2)):
        pset(img, bx, by, INK)

    # Space background + Earth's dramatic curved limb
    ecx = ix + (int(iw * 0.36) if solar_right else int(iw * 0.64))
    ecy = iy + ih + 30
    earth_r = 41.0
    for dy in range(ih):
        y = iy + dy
        for dx in range(iw):
            x = ix + dx
            dist = math.hypot(x - ecx, y - ecy)
            if dist <= earth_r - 2.0:
                # Deep ocean blue with white cloud swirls!
                ang = math.atan2(y - ecy, x - ecx)
                swirl = math.sin(ang * 14.0 + dist * 0.45 + seed * 1.9) + 0.6 * math.cos(ang * 23.0 - dist * 0.3)
                if swirl > 0.72:
                    c = (242, 248, 254)
                elif swirl > 0.48:
                    c = (196, 224, 246)
                elif dist > earth_r - 6.0:
                    c = (56, 134, 214)
                else:
                    c = (32, 92, 176)
            elif dist <= earth_r - 0.6:
                c = (118, 206, 252)   # crisp bright atmospheric rim
            elif dist <= earth_r + 1.0:
                c = (64, 136, 212) if dither(0.55, x, y) else (10, 12, 22)
            else:
                # Pitch-black orbital sky + sharp stars
                c = (10, 12, 22)
                hs = ((x * 2654435761 ^ y * 2246822519) + seed * 73) & 0xFF
                if hs == 0:
                    c = (238, 244, 255)
                elif hs == 9:
                    c = (138, 156, 198)
            pset(img, x, y, c)

    # Solar panel wing extending outside the station!
    pv_dark = (22, 46, 102)
    pv_mid = (36, 74, 148)
    pv_grid = (108, 152, 204)
    truss = (192, 166, 94)
    if solar_right:
        sx0, sx1 = ix + iw - 24, ix + iw - 2
        sy0 = iy + 4
        # Gold structural mast
        hline(img, sx0 - 4, sx1, sy0 + 4, INK)
        hline(img, sx0 - 3, sx1, sy0 + 5, truss)
        # Upper and lower solar array blankets
        for py0 in (sy0, sy0 + 7):
            box(img, sx0, py0, sx1 - sx0 + 1, 5, pv_mid, border=INK)
            hline(img, sx0 + 1, sx1 - 1, py0 + 2, pv_dark)
            for gx in range(sx0 + 3, sx1, 4):
                vline(img, gx, py0 + 1, py0 + 3, pv_grid)
    else:
        sx0, sx1 = ix + 2, ix + 24
        sy0 = iy + 4
        hline(img, sx0, sx1 + 4, sy0 + 4, INK)
        hline(img, sx0, sx1 + 3, sy0 + 5, truss)
        for py0 in (sy0, sy0 + 7):
            box(img, sx0, py0, sx1 - sx0 + 1, 5, pv_mid, border=INK)
            hline(img, sx0 + 1, sx1 - 1, py0 + 2, pv_dark)
            for gx in range(sx0 + 3, sx1, 4):
                vline(img, gx, py0 + 1, py0 + 3, pv_grid)

    # Window center mullion strut (chamfered)
    mx = ix + iw // 2
    vline(img, mx - 1, iy, iy + ih - 1, INK)
    vline(img, mx, iy, iy + ih - 1, frame_hi)
    vline(img, mx + 1, iy, iy + ih - 1, frame_sh)
    vline(img, mx + 2, iy, iy + ih - 1, INK)


def draw_orbit_control_panel(img, x0, y0, seed=0):
    """Blinking space-station control panel (simple orbital curve + status LEDs, NO text)."""
    w, h = 44, 24
    box(img, x0, y0, w, h, (56, 62, 76), border=INK, hi=(104, 114, 132), sh=(34, 38, 50))
    # Left dark radar/orbit display (simple curved arc + orbital dot, no text!)
    sx, sy, sw, sh = x0 + 3, y0 + 3, 22, 13
    box(img, sx, sy, sw, sh, (16, 26, 40), border=INK)
    # Faint grid inside display
    hline(img, sx + 1, sx + sw - 2, sy + 6, (26, 44, 66))
    vline(img, sx + 11, sy + 1, sy + sh - 2, (26, 44, 66))
    # Simple curved trajectory arc
    for dx in range(2, sw - 2):
        arc_y = sy + sh - 3 - int(6.5 * math.sin(math.pi * (dx - 2) / (sw - 4)))
        pset(img, sx + dx, arc_y, (52, 198, 186))
    # Blinking satellite blip on arc
    bx = sx + 7 + (seed * 4) % 9
    by = sy + sh - 3 - int(6.5 * math.sin(math.pi * (bx - sx - 2) / (sw - 4)))
    pset(img, bx, by, (242, 248, 255))

    # Right vertical status LEDs & bar meters
    leds = [(96, 218, 114), (78, 194, 242), (236, 208, 82), (228, 74, 78)]
    for r in range(4):
        ly = y0 + 4 + r * 3
        for c_i in range(4):
            lx = x0 + 28 + c_i * 3
            on = ((r * 5 + c_i * 7 + seed * 3) % 5) != 0
            col = leds[(r + c_i + seed) % 4] if on else (32, 38, 50)
            pset(img, lx, ly, col)
            pset(img, lx + 1, ly, col)

    # Bottom row of tactile toggle switches & horizontal bar
    rect(img, x0 + 3, y0 + 18, 38, 3, (30, 34, 46))
    for i in range(6):
        tx = x0 + 5 + i * 6
        col = leds[(i + seed) % 4] if ((i + seed) % 2 == 0) else (136, 146, 162)
        rect(img, tx, y0 + 19, 3, 1, col)


def draw_tethered_items_orbit(img, x0, y0):
    """Floating office filing tray + cactus pot tethered by thin cables to a station handrail."""
    # Handrail anchor bar near bottom
    draw_orbit_handrail(img, x0 + 2, x0 + 56, y0 + 22)

    # Tether cable 1 -> floating tilted office inbox filing tray with stacked blank papers!
    draw_catenary_cable(img, x0 + 15, y0 + 22, x0 + 18, y0 + 11, sag=-3, c=(42, 48, 62))
    pset(img, x0 + 15, y0 + 21, (192, 198, 212))  # carabiner clip on handrail
    tray = [
        "...hhhhhhh..",
        "..hwwwwwwws.",
        ".hbbwwwwwbbd",
        "hbbbbbbbbbbd",
        "hbddddddddbd",
        ".hbbbbbbbbd.",
        "..dddddddd..",
    ]
    tray_cmap = {
        "h": (246, 244, 236), "w": (214, 218, 228), "s": (158, 166, 184),
        "b": (88, 104, 128), "d": (48, 56, 72),
    }
    draw_sprite_outlined(img, x0 + 8, y0 + 2, tray, tray_cmap)

    # Tether cable 2 -> floating tilted potted cactus
    draw_catenary_cable(img, x0 + 44, y0 + 22, x0 + 41, y0 + 14, sag=3, c=(42, 48, 62))
    pset(img, x0 + 44, y0 + 21, (192, 198, 212))  # carabiner clip on handrail
    cactus = [
        "...ll...",
        "l..lm..l",
        "lm.lm.ml",
        ".lmlmml.",
        "..lmml..",
        ".hhrrrs.",
        "..hpps..",
        "..hpps..",
        "...ss...",
    ]
    cactus_cmap = {
        "l": (118, 198, 104), "m": (54, 134, 74),
        "h": (218, 142, 98), "r": (184, 104, 66), "p": (162, 86, 54), "s": (112, 56, 36),
    }
    draw_sprite_outlined(img, x0 + 36, y0 + 3, cactus, cactus_cmap)


def decorate_orbit(img, variant, pal):
    draw_station_padded_wall(img, pal)
    if variant == 0:
        draw_orbit_earth_window(img, 23, 21, w=66, h=29, solar_right=True, seed=1)
        draw_orbit_control_panel(img, 162, 24, seed=0)
        draw_tethered_items_orbit(img, 266, 23)
        draw_orbit_earth_window(img, 391, 21, w=64, h=29, solar_right=False, seed=2)
    elif variant == 1:
        draw_orbit_control_panel(img, 34, 24, seed=1)
        draw_orbit_earth_window(img, 152, 21, w=66, h=29, solar_right=True, seed=3)
        draw_orbit_earth_window(img, 261, 21, w=66, h=29, solar_right=False, seed=4)
        draw_tethered_items_orbit(img, 394, 23)
    else:
        draw_tethered_items_orbit(img, 26, 23)
        draw_orbit_earth_window(img, 152, 21, w=66, h=29, solar_right=False, seed=5)
        draw_orbit_control_panel(img, 272, 24, seed=2)
        draw_orbit_earth_window(img, 391, 21, w=64, h=29, solar_right=True, seed=6)
    # Extra short EVA handrails under light panels (y=44)
    for lx in LIGHTS_X:
        draw_orbit_handrail(img, lx - 18, lx + 18, 44)


# ===========================================================================
# LOOK 5: deep — De Diepe Ruimte (Deep space far from everything)
# ===========================================================================

def make_floor_deep(variant):
    """Dark translucent glass deck (#0E1430) with faint dithered grid and tiny star pixels showing through."""
    def _fn(pal):
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        bg = (14, 20, 48)        # #0E1430 exact requested very dark navy!
        bg_neb = (22, 18, 56)    # faint outer deep-space violet tint
        grid_c = (24, 34, 68)
        grid_hi = (36, 52, 92)

        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        sub = np.empty((FLOOR_BOTTOM - WALL_BOTTOM, W - 2 * SIDE, 3), dtype=np.uint8)
        sub[:] = bg

        cx = (xs - W / 2.0) / 200.0
        cy = (ys - 160.0) / 95.0
        r2 = cx * cx + cy * cy
        bgrid = BAYER[ys & 3, xs & 3]

        # Very faint nebula shadow near outer floor rim only (center stays dead calm #0E1430!)
        outer_neb = (r2 > 0.6) & (np.minimum(0.4, (r2 - 0.6) * 0.5) > bgrid)
        sub[outer_neb] = bg_neb

        # Faint dithered structural glass-deck grid (24px spacing)
        gx = (xs - SIDE) % 24
        gy = (ys - WALL_BOTTOM) % 24
        in_mid = r2 < 0.45
        on_x = (gx == 0) & ((ys & 1) == 0) & (~in_mid | ((ys & 3) == 0))
        on_y = (gy == 0) & ((xs & 1) == 0) & (~in_mid | ((xs & 3) == 0))
        sub[on_x | on_y] = grid_c
        sub[(gx == 0) & (gy == 0)] = grid_hi

        # Tiny star pixels shining up through the translucent glass deck (sparser & dimmer in middle!)
        h1 = ((xs * 374761393 + ys * 668265263 + variant * 1442695041) ^ (xs * 1274126177)) & 0xFFFF
        sub[(~in_mid) & (h1 < 90)] = (176, 190, 228)
        sub[(~in_mid) & (h1 >= 90) & (h1 < 155)] = (52, 180, 178)
        sub[(~in_mid) & (h1 >= 155) & (h1 < 210)] = (122, 110, 178)
        # Center stars: dim & sparse so gameplay projectiles read cleanly
        sub[in_mid & (h1 < 32)] = (84, 96, 138)
        sub[in_mid & (h1 >= 32) & (h1 < 56)] = (34, 114, 128)

        arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
        return arr
    return _fn


def draw_deep_space_backdrop(img, y0, y1, seed=0):
    """Deep space backdrop clipped cleanly inside slanted side walls with violet-and-teal nebula and stars."""
    void_a = (9, 11, 24)
    void_b = (14, 16, 34)
    vio_d = (42, 22, 78)
    vio_m = (72, 38, 126)
    vio_h = (104, 62, 168)
    teal_d = (18, 62, 86)
    teal_m = (32, 116, 136)
    teal_h = (56, 176, 176)

    for y in range(y0, y1):
        wy = side_wall_width(y)
        for x in range(wy + 1, W - wy - 1):
            nx = (x + seed * 53) * 0.022
            ny = (y - 36) * 0.085
            # Flowing organic nebula ribbon value using smooth trig fields -> crisp Bayer quantized!
            wave1 = math.sin(nx * 1.1 + math.cos(ny * 1.4)) * 0.55 + math.cos(nx * 2.1 - ny * 1.2) * 0.45
            wave2 = math.sin(nx * 1.6 - ny * 1.1 + 1.8) * 0.6 + math.cos(nx * 0.8 + ny * 1.7) * 0.4
            c = void_a
            if wave1 > 0.12:
                lv = min(1.0, (wave1 - 0.12) * 1.5)
                if lv > 0.65 and dither((lv - 0.65) * 2.4, x, y):
                    c = vio_h
                elif lv > 0.30 and dither((lv - 0.30) * 2.2, x, y):
                    c = vio_m
                elif dither(lv * 2.0, x, y):
                    c = vio_d
            if wave2 > 0.28:
                lv = min(1.0, (wave2 - 0.28) * 1.7)
                if lv > 0.62 and dither((lv - 0.62) * 2.2, x, y):
                    c = teal_h
                elif lv > 0.26 and dither((lv - 0.26) * 2.2, x, y):
                    c = teal_m
                elif dither(lv * 2.0, x, y):
                    c = teal_d
            elif c == void_a and dither(0.25, x, y):
                c = void_b

            pset(img, x, y, c)

            # Many crisp stars
            hs = ((x * 2654435761 ^ y * 2246822519) + seed * 409) & 0xFF
            if hs == 0:
                pset(img, x, y, (240, 246, 255))
            elif hs == 3:
                pset(img, x, y, (176, 198, 240))
            elif hs == 7:
                pset(img, x, y, (108, 224, 218))
            elif hs == 11:
                pset(img, x, y, (176, 146, 232))


def draw_ringed_planet(img, cx, cy, r=7):
    """Distant ringed planet: crisp banded sphere + tilted elliptical ring (back & front)."""
    ring_a = (188, 178, 206)
    ring_b = (128, 120, 158)
    ring_sh = (72, 64, 102)
    body_hi = (164, 152, 204)
    body_m = (108, 92, 156)
    body_b = (86, 136, 162)
    body_sh = (42, 34, 74)

    # Tilted ring ellipse helper
    cos_a, sin_a = math.cos(-0.34), math.sin(-0.34)
    rx_out, ry_out = r * 2.25, r * 0.68
    rx_in, ry_in = r * 1.38, r * 0.38

    def on_ring(dx, dy):
        ux = dx * cos_a - dy * sin_a
        uy = dx * sin_a + dy * cos_a
        o = (ux / rx_out) ** 2 + (uy / ry_out) ** 2
        i = (ux / rx_in) ** 2 + (uy / ry_in) ** 2
        return (o <= 1.0) and (i >= 1.0), uy

    # 1. Back half of ring (uy < 0)
    for dy in range(-12, 13):
        for dx in range(-18, 19):
            hit, uy = on_ring(dx, dy)
            if hit and uy < 0:
                pset(img, cx + dx, cy + dy, ring_b if (dx + dy) % 2 == 0 else ring_sh)

    # 2. Planet sphere with crisp horizontal bands & top-left lighting
    for dy in range(-r - 1, r + 2):
        for dx in range(-r - 1, r + 2):
            d2 = dx * dx + dy * dy
            if (r - 0.15) ** 2 < d2 <= (r + 0.95) ** 2:
                pset(img, cx + dx, cy + dy, INK)
            elif d2 <= (r - 0.15) ** 2:
                if dx + dy > r * 0.55:
                    c = body_sh
                elif dx + dy < -r * 0.45:
                    c = body_hi
                elif dy in (-1, 2):
                    c = body_b
                else:
                    c = body_m
                pset(img, cx + dx, cy + dy, c)

    # 3. Front half of ring (uy >= 0) crossing over planet
    for dy in range(-12, 13):
        for dx in range(-18, 19):
            hit, uy = on_ring(dx, dy)
            if hit and uy >= 0:
                c = ring_a if dx < 4 else ring_b
                pset(img, cx + dx, cy + dy, c)


def draw_drifting_doorframe(img, x0, y0):
    """Isolated office door frame + ajar door drifting slowly in deep space."""
    grid = [
        "..hhhhhhhhh..",
        ".hmmmmmmmmmd.",
        ".hm..dddd..d.",
        ".hm.dmmmmmd..",
        ".hm.dmhhmmd..",
        "hm..dmhhmmd..",
        "hm..dmmmmmd..",
        "hm..dmkkdmd..",
        "hm..dmmmmmd..",
        "hm..dmhhmmd..",
        "hm..dmhhmmd..",
        "hm..dmmmmmd..",
        "hd..ddddddd..",
        "hd...........",
    ]
    cmap = {
        "h": (182, 194, 214),
        "m": (118, 132, 156),
        "d": (62, 72, 92),
        "k": (228, 206, 114),
    }
    draw_sprite_outlined(img, x0, y0, grid, cmap, outline_c=INK)


def draw_drifting_desk(img, x0, y0):
    """Floating office desk drifting at a tilt in the deep-space void."""
    grid = [
        "...hhhhhhhhhhhh...",
        ".hhttttttttttttd..",
        "htttttttttttttdd..",
        "ddddddddddddddbd..",
        ".dd.........dbbbd.",
        ".dd.........dbkbd.",
        ".dd.........dbbbd.",
        ".dd.........dbkbd.",
        ".dd.........ddddd.",
        "..................",
    ]
    cmap = {
        "h": (204, 174, 132),
        "t": (156, 122, 88),
        "d": (86, 64, 48),
        "b": (112, 86, 64),
        "k": (196, 204, 218),
    }
    draw_sprite_outlined(img, x0, y0, grid, cmap, outline_c=INK)


def draw_deep_eye_pair(img, x, y):
    """Tiny hidden watching teal eye-like dot pair in deep space."""
    c_hi = (164, 250, 238)
    c_m = (48, 218, 196)
    c_g = (24, 76, 98)
    pset(img, x - 1, y, c_g)
    pset(img, x, y, c_hi)
    pset(img, x + 1, y, c_m)
    pset(img, x + 4, y, c_m)
    pset(img, x + 5, y, c_hi)
    pset(img, x + 6, y, c_g)


def decorate_deep(img, variant, pal, panels):
    # Open panoramic deep-space viewport across the whole back wall (y=20..52) behind thin dark frames!
    draw_deep_space_backdrop(img, 20, 52, seed=variant * 17 + 5)

    # Thin dark structural observation-deck frame mullions dividing the back wall cleanly
    frame_d = (18, 22, 40)
    frame_h = (48, 60, 92)
    for mx in (90, 149, 222, 257, 330, 389):
        vline(img, mx - 1, 20, 52, INK)
        vline(img, mx, 20, 52, frame_h)
        vline(img, mx + 1, 20, 52, frame_d)
        vline(img, mx + 2, 20, 52, INK)
    # Thin top & bottom steel deck framing rails clipped inside slanted side walls
    for ry, rc in ((19, INK), (20, frame_h), (51, frame_h), (52, frame_d)):
        wy = side_wall_width(ry)
        hline(img, wy + 1, W - wy - 2, ry, rc)

    # Thin dark-frame glass slots on slanted side walls with tiny star specks
    for y in range(HUD + 6, FLOOR_BOTTOM - 4):
        wy = side_wall_width(y)
        if (y % 26) != 0 and (y % 26) != 1:
            pset(img, wy - 3, y, (12, 16, 36))
            pset(img, W - wy + 2, y, (12, 16, 36))
            if ((y * 37 + variant * 11) % 23) == 0:
                pset(img, wy - 3, y, (148, 174, 218))
            if ((y * 53 + variant * 7) % 23) == 0:
                pset(img, W - wy + 2, y, (56, 186, 184))

    # Distant ringed planet + slowly drifting office door frame + floating desk in the void
    if variant == 0:
        draw_ringed_planet(img, 55, 34, r=7)
        draw_drifting_doorframe(img, 178, 28)
        draw_drifting_desk(img, 286, 31)
        eyes = [(106, 44), (356, 44), (414, 28), (440, 44), (160, 43)]
    elif variant == 1:
        draw_drifting_desk(img, 42, 31)
        draw_ringed_planet(img, 186, 35, r=7)
        draw_drifting_doorframe(img, 288, 28)
        eyes = [(118, 43), (348, 44), (410, 34), (442, 27), (268, 44)]
    else:
        draw_drifting_doorframe(img, 46, 28)
        draw_drifting_desk(img, 172, 31)
        draw_ringed_planet(img, 422, 35, r=7)
        eyes = [(114, 44), (358, 43), (282, 30), (312, 43), (156, 28)]

    for ex, ey in eyes:
        # Only draw watching eyes on darker space pockets so they read as hidden watchers
        patch = img[ey, ex:ex + 6, :3]
        if patch[..., 1].max() < 110:
            draw_deep_eye_pair(img, ex, ey)

    # Re-stamp slim observation-deck light strips at exact LIGHTS_X (no muddy glow over stars)
    stamp_light_panels(img, pal, panels, with_glow=False)

    # Restore exact side-wall inner edge
    for y in range(HUD, WALL_BOTTOM):
        wy = side_wall_width(y)
        pset(img, wy, y, pal["line"])
        pset(img, W - 1 - wy, y, pal["line"])


# ===========================================================================
# LOOK 6: conclave — De Samenkomst (Elder Greats' ancient hall at space edge)
# ===========================================================================

def make_floor_conclave(variant):
    """Very dark violet stone tiles in a circular pattern around center + big faint dim-teal inlaid ring."""
    def _fn(pal):
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        st_a = pal["tile_a"]     # (34, 24, 52)
        st_b = pal["tile_b"]     # (26, 18, 42)
        st_c = pal["tile_acc"]   # (40, 29, 60)
        mortar = (16, 11, 28)
        teal_dim = (30, 82, 92)
        teal_hi = (42, 118, 126)

        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        cx, cy = W / 2.0, (WALL_BOTTOM + FLOOR_BOTTOM) / 2.0
        dx = xs - cx
        dy = (ys - cy) * 1.18  # gentle top-down perspective foreshortening of circular temple floor
        r = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)  # -pi .. pi

        ring_w = 22.0
        ring_idx = np.floor(r / ring_w).astype(int)
        # Number of radial stone sectors scales with ring radius so stone blocks stay similar size!
        sectors = np.maximum(6, ring_idx * 8)
        # Stagger every other ring by half a sector
        a_shift = (ang + np.pi + (ring_idx & 1) * (np.pi / sectors)) % (2.0 * np.pi)
        sec_idx = np.floor(a_shift / (2.0 * np.pi / sectors)).astype(int)

        # Stone variation (calm, low contrast!)
        shash = ((ring_idx * 31 + sec_idx * 17 + variant * 13) ^ (sec_idx * 7)) % 5
        sub = np.where((shash == 0)[..., None], st_c,
                       np.where(((ring_idx + sec_idx) & 1)[..., None] == 0, st_a, st_b)).astype(np.uint8)

        # Subtle circular mortar seams + radial stone block seams
        r_mod = r % ring_w
        on_ring_seam = (r > 12.0) & (r_mod < 1.15)
        sec_ang = (2.0 * np.pi) / sectors
        arc_dist = (a_shift % sec_ang) * r
        on_rad_seam = (r > 18.0) & (arc_dist < 1.15)
        sub[on_ring_seam | on_rad_seam] = mortar

        # Subtle stone texture speckle
        bgrid = BAYER[ys & 3, xs & 3]
        hsp = ((xs * 73856093) ^ (ys * 19349663)) % 31
        sub[(hsp == 0) & (~on_ring_seam)] = st_c

        # BIG FAINT RING INLAID IN DIM TEAL around the room center (radius ~72..76px + delicate inner hair ring ~44px)
        big_ring = (r >= 71.0) & (r <= 75.5)
        big_ring_core = (r >= 72.3) & (r <= 74.2)
        inner_ring = (r >= 43.2) & (r <= 44.5)
        # Keep inlay calm with ordered dither
        sub[big_ring & (0.7 > bgrid)] = teal_dim
        sub[big_ring_core & (0.55 > bgrid)] = teal_hi
        sub[inner_ring & (0.45 > bgrid)] = teal_dim

        # Subtle 8-point ceremonial ticks along the big teal ring
        tick_ang = np.abs(((ang + np.pi) % (np.pi / 4.0)) - (np.pi / 8.0)) * r
        on_tick = (r >= 67.5) & (r <= 79.0) & (tick_ang < 1.1)
        sub[on_tick] = teal_dim

        arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
        return arr
    return _fn


def draw_basalt_masonry(img, pal):
    """Dark violet basalt ashlar stone joints across back wall & side walls."""
    wd = pal["wall_dark"]
    wl = pal["wall_light"]
    for row_i, y in enumerate((26, 34, 42, 50)):
        for x in range(22, 458):
            if y <= 32 and ((90 <= x <= 150) or (330 <= x <= 390)):
                continue
            if TOP_DOOR_X0 <= x <= TOP_DOOR_X1:
                continue
            pset(img, x, y, wd)
        # Vertical staggered basalt joints
        off = (row_i % 2) * 10
        for x in range(26 + off, 456, 20):
            if TOP_DOOR_X0 - 2 <= x <= TOP_DOOR_X1 + 2:
                continue
            y_top = max(21, y - 7)
            if y_top <= 32 and ((90 <= x <= 150) or (330 <= x <= 390)):
                continue
            vline(img, x, y_top, y, wd)
            pset(img, x + 1, y_top + 1, wl)

    # Side-wall basalt stone block ticks
    for y in range(HUD + 10, FLOOR_BOTTOM - 6, 18):
        wy = side_wall_width(y)
        hline(img, 6, wy - 1, y, wd)
        hline(img, W - wy, W - 7, y, wd)


def draw_arched_star_window(img, x0, y0, w=16, h=30, seed=0):
    """Tall pointed/arched basalt temple window opening onto a deep starfield."""
    stone_hi = (78, 60, 108)
    stone_m = (52, 38, 76)
    stone_sh = (26, 18, 42)
    space = (9, 8, 22)
    cx = x0 + w // 2
    arch_r = w // 2

    # Draw outer arch frame + inner dark starfield
    for dy in range(h):
        y = y0 + dy
        for dx in range(w):
            x = x0 + dx
            in_outer = False
            in_inner = False
            if dy >= arch_r:
                in_outer = True
                in_inner = (2 <= dx <= w - 3) and (dy <= h - 3)
            else:
                d2 = (dx - arch_r + 0.5) ** 2 + (dy - arch_r) ** 2
                in_outer = d2 <= (arch_r + 0.2) ** 2
                in_inner = d2 <= (arch_r - 2.1) ** 2
            if not in_outer:
                continue
            if in_inner:
                c = space
                hs = ((x * 2654435761 ^ y * 2246822519) + seed * 197) & 0xFF
                if hs == 0 or hs == 17:
                    c = (232, 240, 255)
                elif hs == 5:
                    c = (72, 214, 206)
                elif hs == 11:
                    c = (156, 134, 212)
                pset(img, x, y, c)
            else:
                # Chiseled basalt arch stone with ink edge
                on_border = (dx == 0 or dx == w - 1 or dy == h - 1) or (
                    dy < arch_r and ((dx - arch_r + 0.5) ** 2 + (dy - arch_r) ** 2 > (arch_r - 0.9) ** 2)
                )
                if on_border:
                    pset(img, x, y, INK)
                elif dx < w // 2 or dy < arch_r // 2:
                    pset(img, x, y, stone_hi)
                else:
                    pset(img, x, y, stone_sh if dy > h - 4 else stone_m)
    # Thin inner stone tracery mullion
    vline(img, cx, y0 + arch_r // 2 + 2, y0 + h - 3, stone_sh)
    hline(img, x0 + 2, x0 + w - 3, y0 + arch_r + 2, stone_sh)


def draw_stone_relief(img, x0, y0, kind):
    """Carved ancient basalt relief tablet of simple office shapes: table, clock, or briefcase."""
    w, h = 24, 22
    slab = (42, 30, 62)
    carve_hi = (106, 86, 140)
    carve_m = (72, 54, 102)
    carve_sh = (22, 15, 36)

    box(img, x0, y0, w, h, slab, border=INK, hi=carve_hi, sh=carve_sh)
    # Recessed inner relief niche
    rect(img, x0 + 2, y0 + 2, w - 4, h - 4, carve_sh)
    rect(img, x0 + 3, y0 + 3, w - 5, h - 5, slab)

    if kind == "table":
        # Ancient carved meeting table + two flanking ceremonial chairs!
        # Table top
        rect(img, x0 + 6, y0 + 9, 12, 3, carve_m)
        hline(img, x0 + 6, x0 + 17, y0 + 9, carve_hi)
        hline(img, x0 + 6, x0 + 17, y0 + 12, carve_sh)
        # Table pedestal legs
        rect(img, x0 + 8, y0 + 12, 2, 5, carve_m)
        rect(img, x0 + 14, y0 + 12, 2, 5, carve_m)
        vline(img, x0 + 8, y0 + 12, y0 + 16, carve_hi)
        vline(img, x0 + 14, y0 + 12, y0 + 16, carve_hi)
        # Flanking chair backs (left & right)
        vline(img, x0 + 4, y0 + 7, y0 + 16, carve_hi)
        hline(img, x0 + 4, x0 + 6, y0 + 13, carve_m)
        vline(img, x0 + 19, y0 + 7, y0 + 16, carve_m)
        hline(img, x0 + 17, x0 + 19, y0 + 13, carve_hi)
        # Sacred little circle above table (symbolic meeting orb)
        draw_circle_filled(img, x0 + 12, y0 + 6, 1, carve_hi, border=None)
    elif kind == "clock":
        # Ancient carved round wall clock with stone hands
        cx, cy = x0 + 12, y0 + 11
        draw_circle_filled(img, cx, cy, 6, carve_m, border=carve_sh)
        draw_circle_filled(img, cx, cy, 5, slab, border=carve_hi)
        # Cardinal stone hour ticks
        for ox, oy in ((0, -4), (0, 4), (-4, 0), (4, 0)):
            pset(img, cx + ox, cy + oy, carve_hi)
        # Carved clock hands (10:10)
        for ox, oy in ((0, 0), (-1, -1), (-2, -2), (1, -1), (2, -2), (3, -2)):
            pset(img, cx + ox, cy + oy, carve_hi)
    else:  # "briefcase"
        # Ancient carved briefcase with handle and two clasps
        bx, by = x0 + 5, y0 + 8
        # Handle
        hline(img, bx + 4, bx + 9, by - 2, carve_hi)
        pset(img, bx + 4, by - 1, carve_hi)
        pset(img, bx + 9, by - 1, carve_m)
        # Case body
        rect(img, bx, by, 14, 9, carve_m)
        hline(img, bx, bx + 13, by, carve_hi)
        vline(img, bx, by, by + 8, carve_hi)
        hline(img, bx, bx + 13, by + 8, carve_sh)
        vline(img, bx + 13, by, by + 8, carve_sh)
        # Center lid seam + 2 clasps
        hline(img, bx + 1, bx + 12, by + 3, carve_sh)
        rect(img, bx + 3, by + 2, 2, 3, carve_hi)
        rect(img, bx + 9, by + 2, 2, 3, carve_hi)


def draw_teal_brazier(img, cx, base_y=53):
    """Ancient stone/iron brazier with cold teal flames (crisp flat shapes, NO gradients)."""
    # Subtle cold teal dithered glow on wall around flame
    dither_rect(img, cx - 8, base_y - 27, 17, 15, (34, 76, 96), 0.32)

    # Flat-shaded cold teal flame (3 crisp flat colors, no gradient!) + stone bowl + tripod pedestal
    grid = [
        ".....t.....",
        "....tmt....",
        "...tmmt.t..",
        "..t.mmmtm..",
        "..tmccmmt..",
        ".tmmcccmmt.",
        ".tmmccmmmt.",
        "..tmmmmmt..",
        "hbbbbbbbbbs",
        ".hbbbbbbbs.",
        "..hbbbbbs..",
        "....pdp....",
        "...ppdpp...",
        "..pp.d.pp..",
        ".pp..d..pp.",
    ]
    cmap = {
        "t": (30, 142, 146),     # outer cold teal flame
        "m": (58, 222, 202),     # mid bright cold teal
        "c": (186, 252, 242),    # pale ice-teal core
        "h": (108, 88, 142),     # basalt bowl highlight
        "b": (60, 46, 86),       # basalt bowl body
        "s": (32, 22, 48),       # shadow
        "p": (72, 56, 100),      # pedestal leg
        "d": (36, 26, 54),       # center stem
    }
    draw_sprite_outlined(img, cx - 5, base_y - len(grid), grid, cmap, outline_c=INK)


def draw_eye_banner(img, cx, top_y=21):
    """Hanging ceremonial temple banner bearing a simple stylized eye shape (no text)."""
    grid = [
        "rrrrrrrrrrr",
        ".hbbbbbbbs.",
        ".hbbbbbbbs.",
        ".hb.eee.bs.",
        ".hbeiiiebs.",
        ".hbeipiebs.",
        ".hbeiiiebs.",
        ".hb.eee.bs.",
        ".hbbbbbbbs.",
        ".hbbbbbbbs.",
        ".hbgbbbgbs.",
        ".hbbgggbb..",
        ".hbb.g.bbs.",
        ".hb.....bs.",
        ".h.......s.",
    ]
    cmap = {
        "r": (118, 102, 146),    # stone/iron rod
        "h": (92, 58, 128),      # plum banner highlight
        "b": (62, 34, 96),       # deep plum-violet cloth
        "s": (36, 18, 62),       # cloth shadow
        "g": (46, 134, 138),     # teal trim
        "e": (198, 228, 234),    # stylized eye sclera
        "i": (56, 214, 198),     # cold teal iris
        "p": INK,                # vertical slit pupil
    }
    draw_sprite_outlined(img, cx - 5, top_y, grid, cmap, outline_c=INK)


def decorate_conclave(img, variant, pal):
    draw_basalt_masonry(img, pal)
    # Solemn ceremonial symmetry across the 4 bays + two braziers flanking the center door!
    relief_orders = [
        ("table", "clock", "briefcase"),
        ("clock", "briefcase", "table"),
        ("briefcase", "table", "clock"),
    ]
    r1, r2, r3 = relief_orders[variant]

    # Bay L (22..90): Arched star window + carved stone relief + hanging eye banner
    draw_arched_star_window(img, 25, 22, w=16, h=29, seed=variant * 10 + 1)
    draw_stone_relief(img, 45, 25, r1)
    draw_eye_banner(img, 79, top_y=22)

    # Bay LC (150..221): Arched window + carved relief + cold-teal BRAZIER flanking door
    draw_arched_star_window(img, 154, 22, w=16, h=29, seed=variant * 10 + 2)
    draw_stone_relief(img, 174, 25, r2)
    draw_teal_brazier(img, 211, base_y=53)

    # Bay RC (259..330): Cold-teal BRAZIER flanking door + carved relief + arched window
    draw_teal_brazier(img, 268, base_y=53)
    draw_stone_relief(img, 282, 25, r3)
    draw_arched_star_window(img, 310, 22, w=16, h=29, seed=variant * 10 + 3)

    # Bay R (390..457): Hanging eye banner + arched star window + second arched window
    draw_eye_banner(img, 400, top_y=22)
    draw_arched_star_window(img, 412, 22, w=16, h=29, seed=variant * 10 + 4)
    draw_arched_star_window(img, 434, 22, w=16, h=29, seed=variant * 10 + 5)

    # Hanging narrow banners under the two ceiling light shrines (clean gap below light panel)
    for lx in LIGHTS_X:
        draw_eye_banner(img, lx, top_y=36)


# ===========================================================================
# Look Palettes & Specs
# ===========================================================================

LOOKS = {
    "upper": {
        "label": "1. UPPER (DE BOVENSTE VERDIEPING)",
        "pal": {
            "tile_a": (62, 68, 76),      # cool pale-grey carpet kept mid-dark
            "tile_b": (52, 58, 66),
            "tile_acc": (68, 74, 82),
            "tile_seam": (44, 50, 58),
            "wall": (124, 138, 154),     # glass-and-steel architectural walls
            "wall_light": (162, 178, 194),
            "wall_dark": (78, 92, 110),
            "line": (30, 36, 48),
            "lit_2": (176, 198, 218),
            "light": (222, 240, 250),
            "light_hi": (244, 252, 255),
            "cable_hi": (84, 92, 104),
            "cable_mid": (38, 44, 54),
        },
        "floor": lambda v: floor_upper,
        "keep_cables": True,
        "stamp_lights": True,
        "fw_style": None,
        "decorate": lambda img, v, pal, panels: decorate_upper(img, v, pal),
    },
    "roof": {
        "label": "2. ROOF (HET DAK)",
        "pal": {
            "tile_a": (44, 48, 56),      # dark grey tar roofing
            "tile_b": (37, 41, 49),
            "tile_acc": (50, 54, 64),
            "wall": (78, 82, 90),        # low concrete parapet
            "wall_light": (106, 110, 118),
            "wall_dark": (52, 56, 64),
            "line": (24, 26, 34),
            "lit_2": (118, 126, 138),
            "light": (214, 224, 232),    # rooftop work floodlight
            "light_hi": (244, 248, 252),
            "cable_hi": (56, 60, 70),
            "cable_mid": (26, 28, 36),
        },
        "floor": make_floor_roof,
        "keep_cables": True,
        "stamp_lights": False,  # decorate_roof stamps floodlights cleanly over sky
        "fw_style": "roof",
        "decorate": lambda img, v, pal, panels: decorate_roof(img, v, pal, panels),
    },
    "strato": {
        "label": "3. STRATO (HET STRATOSFEERKANTOOR)",
        "pal": {
            "tile_a": (68, 74, 88),      # pale carpet tiles over dark violet gaps (overall mid-dark)
            "tile_b": (58, 64, 78),
            "tile_acc": (76, 82, 98),
            "wall": (196, 204, 216),     # crisp white walls with portholes
            "wall_light": (224, 232, 242),
            "wall_dark": (130, 140, 158),
            "line": (36, 40, 56),
            "lit_2": (208, 226, 244),
            "light": (224, 244, 254),
            "light_hi": (248, 252, 255),
            "vignette": True,
        },
        "floor": make_floor_strato,
        "keep_cables": False,
        "stamp_lights": True,
        "fw_style": None,
        "decorate": lambda img, v, pal, panels: decorate_strato(img, v, pal),
    },
    "orbit": {
        "label": "4. ORBIT (DE BAAN)",
        "pal": {
            "tile_a": (58, 64, 74),      # grey metal deck plates with rivets
            "tile_b": (51, 57, 67),
            "tile_acc": (66, 72, 82),
            "tile_hi": (70, 78, 90),
            "grid_seam": (32, 36, 46),
            "wall": (198, 202, 210),     # white padded station panels
            "wall_light": (226, 230, 236),
            "wall_dark": (134, 140, 152),
            "line": (34, 38, 50),
            "lit_2": (210, 226, 240),
            "light": (222, 242, 252),
            "light_hi": (246, 252, 255),
        },
        "floor": make_floor_orbit,
        "keep_cables": False,
        "stamp_lights": True,
        "fw_style": None,
        "decorate": lambda img, v, pal, panels: decorate_orbit(img, v, pal),
    },
    "deep": {
        "label": "5. DEEP (DE DIEPE RUIMTE)",
        "pal": {
            "tile_a": (24, 34, 68),
            "tile_b": (14, 20, 48),      # #0E1430 dark translucent glass deck
            "tile_acc": (36, 52, 92),
            "wall": (18, 22, 42),        # thin dark frames
            "wall_light": (48, 60, 92),
            "wall_dark": (11, 13, 28),
            "line": (16, 16, 28),
            "lit_2": (36, 62, 96),
            "light": (78, 174, 196),
            "light_hi": (156, 228, 236),
            "vignette": False,
        },
        "floor": make_floor_deep,
        "keep_cables": False,
        "stamp_lights": False,  # decorate_deep stamps slim lights cleanly over space
        "fw_style": "deep",
        "decorate": lambda img, v, pal, panels: decorate_deep(img, v, pal, panels),
    },
    "conclave": {
        "label": "6. CONCLAVE (DE SAMENKOMST)",
        "pal": {
            "tile_a": (34, 24, 52),      # very dark violet basalt stone tiles
            "tile_b": (26, 18, 42),
            "tile_acc": (40, 29, 60),
            "wall": (46, 34, 66),        # dark violet basalt walls
            "wall_light": (72, 54, 100),
            "wall_dark": (28, 20, 44),
            "line": (18, 12, 28),
            "lit_2": (48, 74, 102),      # cold teal glow on basalt
            "light": (64, 204, 196),
            "light_hi": (168, 248, 238),
            "vignette": True,
        },
        "floor": make_floor_conclave,
        "keep_cables": False,
        "stamp_lights": True,
        "fw_style": "conclave",
        "decorate": lambda img, v, pal, panels: decorate_conclave(img, v, pal),
    },
}


# ===========================================================================
# 10 Floating Office Equipment Sprites (10-24 px, transparent PNG, 1px ink)
# ===========================================================================

DRIFT_SPECS = {
    # 1. chair: desk chair at a dynamic tilt (16x19 with 1px outline)
    "chair": (
        [
            ".....hhhhh....",
            "....hbbbbbd...",
            "....hbbbbbd...",
            "...hbbbbbd....",
            "...hbbbbbd....",
            "..a.ddddd.....",
            ".ahhhhhhba....",
            ".hbbbbbbbd....",
            "..ddddddd.....",
            ".....sss......",
            ".....s.s......",
            "....s..s......",
            "...ss..s......",
            "..sshhhsd.....",
            ".w..s..s.w....",
            "....w.....w...",
        ],
        {
            "h": (128, 148, 176),
            "b": (76, 94, 122),
            "d": (46, 56, 76),
            "a": (62, 72, 92),
            "s": (182, 194, 210),
            "w": (66, 74, 92),
        },
    ),
    # 2. monitor: flat screen, dark blank screen (19x16 with outline)
    "monitor": (
        [
            "..hhhhhhhhhhhhhhh",
            ".hbbbbbbbbbbbbbbd",
            ".hbssssssssssssbd",
            ".hbsggsssssssssbd",
            "hbssggssssssssbd.",
            "hbsgssssssssssbd.",
            "hbssssssssssssbd.",
            "hbsssssssssssbbd.",
            "hbbbbbbbbbbbbbd..",
            ".ddddddddddddlg..",
            ".....hbbd........",
            ".....hbbd........",
            "...hhbbbbdd......",
            "..dddddddd.......",
        ],
        {
            "h": (152, 162, 178),
            "b": (82, 92, 108),
            "d": (48, 54, 68),
            "s": (26, 36, 54),
            "g": (68, 92, 126),
            "l": (92, 214, 116),
        },
    ),
    # 3. papers: three crisp rectangular loose blank sheets fluttering (19x16 with outline)
    "papers": (
        [
            ".hhhhhhh.........",
            ".hwwwwws.........",
            ".hwgggws...hhhhhh",
            ".hwwwwws...hwwwws",
            ".hwgggws...hwggws",
            ".sssssss...hwwwws",
            "....hhhhhh.hwggws",
            "....hwwwws.ssssss",
            "....hwggws.......",
            "....hwwwws.......",
            "....hwggws.......",
            "....hwwwws.......",
            "....ssssss.......",
        ],
        {
            "h": (246, 244, 236),
            "w": (218, 220, 228),
            "g": (182, 188, 200),
            "s": (146, 152, 168),
        },
    ),
    # 4. mug: ceramic coffee mug slightly tilted with crisp teal stripe (14x13 with outline)
    "mug": (
        [
            "..hhhhhhh...",
            ".hccccccch..",
            ".hccccccch..",
            ".hwwwwwwwdhh",
            ".hwwwwwwwd.h",
            ".htttttttd.d",
            ".htttttttd.d",
            ".hwwwwwwwdd.",
            ".hwwwwwwwd..",
            "..hwwwwwd...",
            "...ddddd....",
        ],
        {
            "h": (244, 240, 228),
            "w": (208, 204, 194),
            "d": (136, 134, 128),
            "t": (52, 166, 170),
            "c": (76, 48, 36),
        },
    ),
    # 5. stapler: unmistakable red/steel stapler (18x10 with outline)
    "stapler": (
        [
            "....hhhhhhhhhh..",
            "..hhrrrrrrrrrrd.",
            ".hrrrrrrrrrrrrd.",
            "hrrrrrrrrrrrrrd.",
            "hddddddddddddd..",
            ".mm........ddd..",
            ".gggggggggggggd.",
            "ddddddddddddddd.",
        ],
        {
            "h": (232, 108, 112),
            "r": (192, 56, 64),
            "d": (118, 34, 42),
            "m": (186, 196, 210),
            "g": (74, 80, 96),
        },
    ),
    # 6. lamp: articulated desk lamp at a slight tilt, clean shade & bulb (16x18 with outline)
    "lamp": (
        [
            "....hhhhhh....",
            "..hhyyyyyyd...",
            ".hyyyyyyyyyd..",
            "hyyyyyyyyyydd.",
            ".dbbbddddddss.",
            "..bbd......s..",
            "..........s...",
            "........hss...",
            ".........ss...",
            "........s.....",
            ".......s......",
            "......s.......",
            ".....s........",
            "..hhhhhhh.....",
            ".hyyyyyyyd....",
            ".ddddddddd....",
        ],
        {
            "h": (240, 224, 142),
            "y": (198, 174, 84),
            "d": (132, 110, 44),
            "b": (248, 246, 216),
            "s": (154, 166, 184),
        },
    ),
    # 7. plant: small potted office plant with lush leaves & sturdy terracotta pot (15x18 with outline)
    "plant": (
        [
            "....ll..ll...",
            "..llmm..mml..",
            ".lmm.lml.mml.",
            ".lm.lmmmd.md.",
            "..l.dmmmd.d..",
            "..md.mmd.ml..",
            "...d..mdm....",
            ".....ddd.....",
            "..hhhhhhhhh..",
            "..hrrrrrrrs..",
            "...hppppps...",
            "...hppppps...",
            "...hppppps...",
            "....hppps....",
            "....hppps....",
            "....sssss....",
        ],
        {
            "l": (116, 194, 102),
            "m": (60, 136, 76),
            "d": (32, 82, 50),
            "h": (218, 142, 98),
            "r": (186, 106, 66),
            "p": (162, 86, 54),
            "s": (112, 56, 36),
        },
    ),
    # 8. phone: office desk phone with handset, keypad & bright-edged curly cord (19x16 with outline)
    "phone": (
        [
            "....hhhhhhhhh....",
            "...hbbbbbbbbbd...",
            "...hbd.....dbd...",
            "....d.hhhhh.d....",
            "...hhbsssssbbd...",
            "...hbbsssssbbd...",
            "..hbbbbbbbbbbbd..",
            "..hbk.k.k.bbbbd..",
            ".c.hbk.k.k.bbbd..",
            "c..hbk.k.k.bbbd..",
            ".c..hbbbbbbbbd...",
            "c....dddddddd....",
            ".c...............",
            "..cc.............",
        ],
        {
            "h": (136, 148, 168),
            "b": (80, 90, 108),
            "d": (48, 54, 70),
            "s": (34, 58, 82),
            "k": (192, 202, 218),
            "c": (106, 118, 138),
        },
    ),
    # 9. binder: blue ring binder slightly open showing white pages & 3 curved silver rings (17x17 with outline)
    "binder": (
        [
            "..hhhhhhhhhh...",
            ".hbbbbbbbbbhs..",
            ".hbwwwbbbbbwws.",
            "hbbwwwbbbbbwwws",
            "hbbbbbbbrrrwwws",
            "hbbbbbbbr.rwwws",
            "hbbbbbbbbbbwwws",
            "hbbbbbbbrrrwwws",
            "hbbbbbbbr.rwwws",
            "hbbbbbbbbbbwwws",
            "hbbbbbbbrrrwwws",
            "hbbbbbbbr.rwwws",
            "hbbbobbbbbbwwws",
            "hbbbbbbbbbbwws.",
            ".ddddddddddds..",
        ],
        {
            "h": (118, 170, 232),
            "b": (62, 112, 182),
            "d": (38, 70, 124),
            "s": (146, 154, 172),
            "w": (238, 240, 244),
            "r": (208, 218, 232),
            "o": (30, 42, 68),
        },
    ),
    # 10. keyboard: office keyboard at a slight tilt (22x11 with outline)
    "keyboard": (
        [
            "...hhhhhhhhhhhhhhhhh",
            "..hbbbbbbbbbbbbbbblb",
            "..hbdkdkdkdkdkdkdbbd",
            ".hbddkdkdkdkdkdkdbbd",
            ".hbd.k.k.k.k.k.kdbbd",
            "hbddkdkdkdkdkdkdbbd.",
            "hbd.kk.kkkkkk.kdbbd.",
            "hbbbbbbbbbbbbbbbbd..",
            ".dddddddddddddddd...",
        ],
        {
            "h": (222, 228, 236),
            "b": (176, 184, 196),
            "d": (108, 116, 132),
            "k": (52, 58, 72),
            "l": (96, 218, 118),
        },
    ),
}


def build_drift_sprites():
    drift_dir = OUT / "drift"
    drift_dir.mkdir(parents=True, exist_ok=True)
    sprites = {}
    for name, (grid, cmap) in DRIFT_SPECS.items():
        arr = draw_sprite_to_rgba(grid, cmap, outline_c=INK)
        h, w = arr.shape[:2]
        assert 10 <= w <= 24 and 10 <= h <= 24, f"drift/{name}: size {w}x{h} outside 10-24px!"
        validate_forbidden(drift_dir / f"{name}.png", arr)
        Image.fromarray(arr, "RGBA").save(drift_dir / f"{name}.png", optimize=True)
        sprites[name] = arr
        print(f"  drift/{name:10s}: {w:2d}x{h:2d} px  OK")

    # Build out/drift/preview.png: 4x grid on dark background + 1x reference strip underneath
    names = list(DRIFT_SPECS.keys())
    cols = 5
    rows = 2
    cell4 = 24 * 4 + 16  # 112px cell for 4x sprites
    pad = 12
    sheet_w = cols * cell4 + 2 * pad
    strip_h = 44  # 1x row at bottom so we can check 1x readability directly
    sheet_h = rows * cell4 + strip_h + 3 * pad
    sheet = Image.new("RGBA", (sheet_w, sheet_h), (16, 18, 32, 255))

    # Draw subtle cell boxes and paste 4x sprites
    s_arr = np.asarray(sheet).copy()
    for idx, name in enumerate(names):
        r, c = divmod(idx, cols)
        cx0 = pad + c * cell4
        cy0 = pad + r * cell4
        box(s_arr, cx0 + 2, cy0 + 2, cell4 - 4, cell4 - 4, (22, 26, 44), border=(40, 46, 72))
    # 1x reference strip box
    sy0 = pad + rows * cell4 + pad
    box(s_arr, pad + 2, sy0, sheet_w - 2 * pad - 4, strip_h, (14, 18, 36), border=(40, 46, 72))
    sheet = Image.fromarray(s_arr, "RGBA")

    for idx, name in enumerate(names):
        r, c = divmod(idx, cols)
        sp = Image.fromarray(sprites[name], "RGBA")
        sp4 = sp.resize((sp.width * 4, sp.height * 4), Image.Resampling.NEAREST)
        cx0 = pad + c * cell4 + (cell4 - sp4.width) // 2
        cy0 = pad + r * cell4 + (cell4 - sp4.height) // 2
        sheet.alpha_composite(sp4, (cx0, cy0))

        # 1x sprite in the bottom strip
        x1 = pad + 24 + idx * ((sheet_w - 2 * pad - 48) // len(names))
        y1 = sy0 + (strip_h - sp.height) // 2
        sheet.alpha_composite(sp, (x1, y1))

    sheet.save(drift_dir / "preview.png", optimize=True)
    print("Wrote drift preview:", drift_dir / "preview.png")


# ===========================================================================
# Validation & Preview Sheet
# ===========================================================================

def validate_forbidden(path, arr):
    mask = arr[..., 3] > 0 if arr.shape[2] == 4 else np.ones(arr.shape[:2], dtype=bool)
    if not np.any(mask):
        return
    rgb = arr[..., :3][mask].astype(int)
    for name, fcol in FORBIDDEN:
        d = np.sqrt(((rgb - fcol) ** 2).sum(axis=1))
        mn = float(d.min())
        if mn < 24.0:
            raise ValueError(f"{path}: pixel too close to forbidden {name} (dist={mn:.1f})")


def validate_image(path, arr, helpdesk_floor_mean, is_base=True):
    validate_forbidden(path, arr)
    if is_base:
        assert arr.shape == (H, W, 4), f"{path}: bad shape {arr.shape}"
        floor = arr[57:263, 22:458, :3].astype(float)
        flum = 0.299 * floor[..., 0] + 0.587 * floor[..., 1] + 0.114 * floor[..., 2]
        fmean = float(flum.mean())
        fp95 = float(np.percentile(flum, 95))
        if fmean > helpdesk_floor_mean + 0.5:
            raise ValueError(
                f"{path}: floor too bright! mean={fmean:.1f} > helpdesk {helpdesk_floor_mean:.1f}"
            )
        return fmean, fp95
    else:
        assert arr.shape == (6, W, 4), f"{path}: bad front-wall shape {arr.shape}"
        return None, None


def build_preview(look_base0s):
    """Build ./out/preview.png: 1x grid of all 6 space-ascent looks + 2x crop of every back wall."""
    order = [(k, look_base0s[k]) for k in LOOKS]
    pad = 8
    # Top section: 2 cols x 3 rows of 480x270 at 1x
    grid_w = 2 * W + 3 * pad
    grid_h = 3 * H + 4 * pad
    # Bottom section: 6 stacked 2x crops of the back wall (x=16..464, y=18..58 => 448x40 -> 896x80)
    crop_x0, crop_x1, crop_y0, crop_y1 = 16, 464, 18, 58
    cw2, ch2 = (crop_x1 - crop_x0) * 2, (crop_y1 - crop_y0) * 2
    crops_h = len(order) * (ch2 + pad) + pad

    total_w = max(grid_w, cw2 + 2 * pad)
    total_h = grid_h + crops_h + pad
    sheet = Image.new("RGBA", (total_w, total_h), (14, 14, 22, 255))

    for idx, (name, arr) in enumerate(order):
        im = Image.fromarray(arr, "RGBA")
        col = idx % 2
        row = idx // 2
        x = pad + col * (W + pad)
        y = pad + row * (H + pad)
        sheet.paste(im, (x, y))

    cx = (total_w - cw2) // 2
    for idx, (name, arr) in enumerate(order):
        im = Image.fromarray(arr[crop_y0:crop_y1, crop_x0:crop_x1], "RGBA")
        im2 = im.resize((cw2, ch2), Image.Resampling.NEAREST)
        cy = grid_h + pad + idx * (ch2 + pad)
        sheet.paste(im2, (cx, cy))

    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / "preview.png", optimize=True)


def main():
    helpdesk_bases, helpdesk_fw = load_helpdesk()
    panels = extract_panel_masks(helpdesk_bases[0])
    hf = helpdesk_bases[0][57:263, 22:458, :3].astype(float)
    hf_mean = float((0.299 * hf[..., 0] + 0.587 * hf[..., 1] + 0.114 * hf[..., 2]).mean())
    print(f"Helpdesk reference floor luminance: mean={hf_mean:.1f}")

    look_base0s = {}
    for look, spec in LOOKS.items():
        d_out = OUT / look
        d_out.mkdir(parents=True, exist_ok=True)
        pal = spec["pal"]

        fw = remap_front_wall(helpdesk_fw, pal, style=spec.get("fw_style"))
        validate_image(d_out / "front-wall.png", fw, hf_mean, is_base=False)
        Image.fromarray(fw, "RGBA").save(d_out / "front-wall.png", optimize=True)

        stats = []
        for v, fname in enumerate(("base.png", "base-1.png", "base-2.png")):
            floor_fn = spec["floor"](v) if spec["floor"] is not None else None
            arr = build_clean_room(
                helpdesk_bases[v],
                pal,
                panels,
                floor_fn=floor_fn,
                keep_cables=spec["keep_cables"],
                stamp_lights=spec["stamp_lights"],
            )
            spec["decorate"](arr, v, pal, panels)
            fmean, fp95 = validate_image(d_out / fname, arr, hf_mean, is_base=True)
            Image.fromarray(arr, "RGBA").save(d_out / fname, optimize=True)
            stats.append((fmean, fp95))
            if v == 0:
                look_base0s[look] = arr

        print(f"  {look:10s}: floor mean={stats[0][0]:4.1f}, p95={stats[0][1]:4.1f}  OK")

    build_preview(look_base0s)
    print("Wrote preview:", OUT / "preview.png")

    build_drift_sprites()


if __name__ == "__main__":
    main()
