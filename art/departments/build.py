#!/usr/bin/env python3
"""Generate 7 department room base kits + preview sheet from the Helpdesk bases.

Reads (never modifies):
  /home/agent/roguelite/themes/b_helpdesk/room/{base,base-1,base-2,front-wall}.png

Writes inside ./out/:
  out/<dept>/{base,base-1,base-2,front-wall}.png   for dept in
    open, hr, marketing, service, server, board, cloud
  out/preview.png                                  1x grid + 2x back-wall crops
"""
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# v0.3: drawn by agy (Antigravity CLI, Gemini, Mark's Ultra sign-in) on 2026-12-05 as code from
# brief.md; integrated by the coding session. Run: python3 art/departments/build.py (Pillow, numpy).
REPO = HERE.parent.parent
SRC = REPO / "themes" / "b_helpdesk" / "room"
OUT = SRC

W, H = 480, 270
HUD = 18
WALL_BOTTOM = 56
SIDE = 12
FLOOR_BOTTOM = 264
SLANT = 8
LIGHTS_X = (120, 360)

INK = (20, 18, 28)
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


def lum(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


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
    """Exact color mapping for every Helpdesk floor pixel (tiles + vignette + AO + cables)."""
    lut = {}
    base_map = [
        (HELPDESK_TILE_A, tile_a),
        (HELPDESK_TILE_B, tile_b),
        (HELPDESK_TILE_ACC, tile_acc),
    ]
    # All combinations of Helpdesk vignette (0.72, 0.8) and AO (0.75)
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
    # Cables & AO line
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
        # Panel sprite shades sampled from Helpdesk base.png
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


def remap_front_wall(fw_src, pal):
    out = fw_src.copy()
    lut = build_wall_lut(pal)
    rgb = fw_src[..., :3]
    for sc, dc in lut.items():
        m = np.all(rgb == sc, axis=2)
        out[m, :3] = dc
    # Special glowing seam on front wall for Cloud
    if "seam_glow" in pal:
        out[1, 3:W - 3, :3] = pal["seam_glow"]
        # subtle dithered violet-cyan pulse on row 1
        for x in range(3, W - 3):
            if (x % 6) == 0:
                out[1, x, :3] = pal["seam_glow_hi"]
    return out


def extract_panel_masks(base0):
    """Extract the exact Helpdesk ceiling light panel pixels at x=120 and x=360."""
    # In Helpdesk base.png, panel_sp sits at y=19..32, x=92..147 and x=332..387
    # Identify pixels belonging to the light fixture itself (bright or dark frame around it)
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


def build_clean_room(src_base, pal, panels, floor_fn=None, keep_cables=True):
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

    # 1. Start by remapping floor interior with floor_lut and walls/outer with wall_lut (strictly disjoint!)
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

    # 2. If a custom floor pattern is provided, draw it inside the exact floor mask
    #    with the exact Helpdesk vignette & AO math, optionally keeping Helpdesk floor cables.
    if floor_fn is not None:
        # Extract Helpdesk cable mask from src_base floor (y=57..263 inside side walls)
        cable_mask = np.zeros((H, W), dtype=np.uint8)  # 1=hi, 2=mid, 3=ink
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

        floor_rgb = floor_fn(pal)  # returns (H, W, 3) uint8 for y in [WALL_BOTTOM, FLOOR_BOTTOM)

        # Apply exact Helpdesk vignette + AO (from art/room/build.py)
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

        # Copy floor only inside the perspective side walls
        for y in range(WALL_BOTTOM, FLOOR_BOTTOM):
            wy = side_wall_width(y)
            out[y, wy + 1:W - wy - 1, :3] = floor_rgb[y, wy + 1:W - wy - 1]
            # AO next to side wall
            for x_ao in (wy + 1, W - wy - 2):
                if dither(0.5, x_ao, y):
                    out[y, x_ao, :3] = (out[y, x_ao, :3] * 0.75).astype(np.uint8)

        # Restore remapped floor cables if enabled
        if keep_cables:
            c_hi = pal.get("cable_hi", pal["wall"])
            c_mid = pal.get("cable_mid", pal["line"])
            out[cable_mask == 1, :3] = c_hi
            out[cable_mask == 2, :3] = c_mid
            out[cable_mask == 3, :3] = INK

    # 3. Rebuild clean back wall (rows 0..WALL_BOTTOM-1 inside side walls) to remove old
    #    Helpdesk whiteboard/clock/noticeboard while preserving exact trim, skirting & light cones.
    for y in range(0, WALL_BOTTOM):
        wy = side_wall_width(y) if y >= HUD else SIDE - 1
        x_lo = wy + 1 if y >= HUD else SIDE
        x_hi = W - wy - 1 if y >= HUD else W - SIDE
        for x in range(x_lo, x_hi):
            c = pal["wall"]
            if y >= HUD:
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

    # Glowing seams for Cloud (trim, skirting, side-wall bevel)
    if "seam_glow" in pal:
        sg = pal["seam_glow"]
        sgh = pal["seam_glow_hi"]
        wy = side_wall_width(HUD + 2)
        for x in range(wy + 1, W - wy - 1):
            out[HUD + 2, x, :3] = sgh if (x % 8 == 0) else sg
        wy = side_wall_width(WALL_BOTTOM - 4)
        for x in range(wy + 1, W - wy - 1):
            out[WALL_BOTTOM - 4, x, :3] = sgh if ((x + 4) % 10 == 0) else sg
        # Side wall top cap & inner edge glow
        for y in range(HUD, FLOOR_BOTTOM + 1):
            wy = side_wall_width(y)
            c_s = sgh if (y % 9 == 0) else sg
            out[y, 4, :3] = c_s
            out[y, W - 5, :3] = c_s
            if (y % 2) == 0:
                out[y, wy, :3] = pal["seam_inner"]
                out[y, W - 1 - wy, :3] = pal["seam_inner"]

    # 4. Re-stamp the exact Helpdesk ceiling light panel glow + fixtures at x=120, 360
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

    return out


# ---------------------------------------------------------------------------
# Pixel-art drawing helpers (crisp 1px grid, no AA, top-left lighting)
# ---------------------------------------------------------------------------

def pset(img, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        img[y, x, :3] = c


def rect(img, x0, y0, w, h, c):
    x1, y1 = max(0, x0), max(0, y0)
    x2, y2 = min(W, x0 + w), min(H, y0 + h)
    if x2 > x1 and y2 > y1:
        img[y1:y2, x1:x2, :3] = c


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
    rect(img, x0, y, x1 - x0 + 1, 1, c)


def vline(img, x, y0, y1, c):
    rect(img, x, y0, 1, y1 - y0 + 1, c)


def dither_rect(img, x0, y0, w, h, c, level):
    for y in range(max(0, y0), min(H, y0 + h)):
        for x in range(max(0, x0), min(W, x0 + w)):
            if dither(level, x, y):
                img[y, x, :3] = c


def draw_circle_filled(img, cx, cy, r, fill, border=INK, hi=None):
    """Crisp pixel-art filled circle (no 1px cardinal nibs) with 4-connected 1px outline."""
    sz = 2 * r + 3
    ox, oy = cx - r - 1, cy - r - 1
    mask = np.zeros((sz, sz), dtype=bool)
    # Use (r - 0.15)^2 for r >= 4 so small pixel circles have flat 3px cardinal edges instead of 1px nibs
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
    """Draw a small pixel-art pattern from strings, auto-adding 1px ink outline if requested."""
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


# ---------------------------------------------------------------------------
# Custom Floor Patterns (calm, mid-dark, pixel-crisp)
# ---------------------------------------------------------------------------

def floor_open(pal):
    """Warm sand-beige carpet with a subtle LARGER checker (36px tiles) and weave."""
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    ta, tb, tacc = pal["tile_a"], pal["tile_b"], pal["tile_acc"]
    ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
    xs = np.arange(SIDE, W - SIDE)[None, :]
    tx = (xs - SIDE) // 36
    ty = (ys - 40) // 36
    even = ((tx + ty) & 1) == 0
    sub = np.where(even[..., None], ta, tb).astype(np.uint8)
    # Sparse carpet weave speckle (deterministic hash)
    hsh = ((xs * 73856093) ^ (ys * 19349663)) % 23
    sub[hsh == 0] = tacc
    sub[(hsh == 1) & even] = tb
    # Subtle 1px darker tile seam on bottom/right of 36px carpet squares
    seam = (((xs - SIDE) % 36) == 35) | (((ys - 40) % 36) == 35)
    sub[seam] = scale_rgb(tb, 0.88)
    arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
    return arr


def floor_marketing(pal):
    """Deep teal carpet with a subtle thin diagonal stripe."""
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    ta, tb, ts = pal["tile_a"], pal["tile_b"], pal["stripe"]
    ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
    xs = np.arange(SIDE, W - SIDE)[None, :]
    # Subtle broad diagonal band + crisp 1px diagonal pinstripe every 20px
    diag = (xs + ys) % 20
    sub = np.where((diag < 10)[..., None], ta, tb).astype(np.uint8)
    # Thin diagonal stripe (1px main + 1px soft dither edge)
    sub[diag == 0] = ts
    # Light weave speckle
    hsh = ((xs * 73856093) ^ (ys * 19349663)) % 29
    sub[hsh == 0] = pal["tile_acc"]
    arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
    return arr


def floor_service(pal):
    """Dark blue-grey modular carpet tiles (24px) with crisp subtle tile seams."""
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    ta, tb, tacc = pal["tile_a"], pal["tile_b"], pal["tile_acc"]
    seam_c = pal["tile_seam"]
    ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
    xs = np.arange(SIDE, W - SIDE)[None, :]
    tx = (xs - SIDE) // 24
    ty = (ys - 40) // 24
    even = ((tx + ty) & 1) == 0
    sub = np.where(even[..., None], ta, tb).astype(np.uint8)
    hsh = ((xs * 73856093) ^ (ys * 19349663)) % 23
    sub[hsh == 0] = tacc
    sub[(hsh == 1) & even] = tb
    # Subtle 1px carpet-tile joint seam every 24px
    seam = (((xs - SIDE) % 24) == 0) | (((ys - 40) % 24) == 0)
    sub[seam] = seam_c
    arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
    return arr


def make_floor_server(variant):
    """Raised grey metal floor tiles with fine 16px grid and scattered perforated tiles."""
    def _fn(pal):
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        ta, tb = pal["tile_a"], pal["tile_b"]
        seam_c = pal["grid_seam"]
        hi_c = pal["tile_hi"]
        hole_c = pal["hole"]
        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        tx = (xs - SIDE) // 16
        ty = (ys - WALL_BOTTOM) // 16
        lx = (xs - SIDE) % 16
        ly = (ys - WALL_BOTTOM) % 16
        even = ((tx + ty) & 1) == 0
        sub = np.where(even[..., None], ta, tb).astype(np.uint8)
        # Subtle top-left metallic lip inside each 16x16 raised panel
        sub[(lx == 1) & (ly > 0) & (ly < 15)] = hi_c
        sub[(ly == 1) & (lx > 0) & (lx < 15)] = hi_c
        # Crisp 1px panel grid seams
        sub[(lx == 0) | (ly == 0)] = seam_c
        # Corner fastener dots
        sub[(lx == 2) & (ly == 2)] = seam_c
        sub[(lx == 14) & (ly == 2)] = seam_c
        sub[(lx == 2) & (ly == 14)] = seam_c
        sub[(lx == 14) & (ly == 14)] = seam_c
        # Perforated airflow tiles (~16% of tiles, deterministic per variant)
        tile_hash = ((tx * 37 + ty * 91 + variant * 17) ^ (tx * 13)) % 19
        is_perf = (tile_hash == 0) | (tile_hash == 5) | (tile_hash == 11)
        in_vent = is_perf & (lx >= 3) & (lx <= 13) & (ly >= 3) & (ly <= 13) & ((lx % 2) == 1) & ((ly % 2) == 1)
        sub[in_vent] = hole_c
        arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
        return arr
    return _fn


def make_floor_cloud(variant):
    """Cosmic dark violet void with faint dithered grid and sparse white & teal star pixels."""
    def _fn(pal):
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        bg = pal["tile_b"]        # #1A1033 (26, 16, 51)
        grid_c = pal["tile_a"]    # faint violet grid (38, 24, 72)
        grid_hi = pal["tile_acc"] # slightly brighter grid intersections (50, 36, 94)
        ys = np.arange(WALL_BOTTOM, FLOOR_BOTTOM)[:, None]
        xs = np.arange(SIDE, W - SIDE)[None, :]
        sub = np.empty((FLOOR_BOTTOM - WALL_BOTTOM, W - 2 * SIDE, 3), dtype=np.uint8)
        sub[:] = bg

        # Subtle dithered nebula cloud near the outer floor edges (keeping center dead calm!)
        cx = (xs - W / 2.0) / 200.0
        cy = (ys - 160.0) / 95.0
        r2 = cx * cx + cy * cy
        bgrid = BAYER[ys & 3, xs & 3]
        edge_neb = (r2 > 0.55) & (np.minimum(0.45, (r2 - 0.55) * 0.55) > bgrid)
        sub[edge_neb] = (31, 19, 60)

        # Faint dithered grid (24px spacing, dotted/dashed so never busy)
        gx = (xs - SIDE) % 24
        gy = (ys - WALL_BOTTOM) % 24
        on_x = (gx == 0) & ((ys & 1) == 0)
        on_y = (gy == 0) & ((xs & 1) == 0)
        # Even fainter in the very center (only every 4th pixel)
        in_mid = r2 < 0.45
        on_x = on_x & (~in_mid | ((ys & 3) == 0))
        on_y = on_y & (~in_mid | ((xs & 3) == 0))
        sub[on_x | on_y] = grid_c
        # Faint crosshairs at intersections
        sub[(gx == 0) & (gy == 0)] = grid_hi

        # Tiny white and teal star pixels (sparse, calmer in center)
        h1 = ((xs * 374761393 + ys * 668265263 + variant * 1442695041) ^ (xs * 1274126177)) & 0xFFFF
        # Outer arena stars
        star_w_out = (~in_mid) & (h1 < 95)
        star_t_out = (~in_mid) & (h1 >= 95) & (h1 < 185)
        # Center arena: dimmer & sparser so gameplay stays crystal clear
        star_w_mid = in_mid & (h1 < 35)
        star_t_mid = in_mid & (h1 >= 35) & (h1 < 68)
        sub[star_w_out] = (170, 178, 212)
        sub[star_t_out] = (45, 196, 182)
        sub[star_w_mid] = (96, 94, 134)
        sub[star_t_mid] = (38, 126, 132)

        arr[WALL_BOTTOM:FLOOR_BOTTOM, SIDE:W - SIDE] = sub
        return arr
    return _fn


# ---------------------------------------------------------------------------
# Department 1: Open Kantoor (open)
# ---------------------------------------------------------------------------

def draw_open_window(img, x0, y0, w, h, skyline_seed=0):
    """Tall office window with pale sky, city skyline silhouette, mullions & sill."""
    frame = (78, 80, 86)
    frame_hi = (106, 108, 114)
    sill = (124, 120, 112)
    sky_top = (172, 206, 226)
    sky_mid = (198, 224, 238)
    sky_bot = (220, 236, 244)
    far_city = (146, 166, 184)
    near_city = (102, 118, 138)
    city_win = (212, 226, 236)

    # Outer frame + sill
    box(img, x0, y0, w, h, sky_mid, border=INK, hi=frame_hi, sh=frame)
    rect(img, x0 + 1, y0 + 1, w - 2, h - 2, frame)
    ix, iy, iw, ih = x0 + 2, y0 + 2, w - 4, h - 4

    # Sky bands with Bayer dither seam
    for dy in range(ih):
        y = iy + dy
        for dx in range(iw):
            x = ix + dx
            if dy < ih // 3:
                c = sky_top
            elif dy == ih // 3:
                c = sky_top if dither(0.5, x, y) else sky_mid
            elif dy < (2 * ih) // 3:
                c = sky_mid
            elif dy == (2 * ih) // 3:
                c = sky_mid if dither(0.5, x, y) else sky_bot
            else:
                c = sky_bot
            img[y, x, :3] = c

    # Distant city skyline silhouette
    bx = 0
    k = skyline_seed * 7 + 3
    while bx < iw:
        bw = 4 + ((k * 5 + bx) % 6)
        bh = 5 + ((k * 11 + bx * 3) % 9)
        bw = min(bw, iw - bx)
        rect(img, ix + bx, iy + ih - bh, bw, bh, far_city)
        bx += bw + ((k + bx) % 2)
        k += 3

    # Closer city skyline silhouette (crisp buildings + antenna)
    bx = 1
    k = skyline_seed * 13 + 5
    while bx < iw - 1:
        bw = 5 + ((k * 7 + bx) % 7)
        bh = 4 + ((k * 9 + bx * 5) % 8)
        bw = min(bw, iw - bx)
        by = iy + ih - bh
        rect(img, ix + bx, by, bw, bh, near_city)
        # Occasional antenna or stepped roof
        if (k % 3 == 0) and bw >= 5 and bh < ih - 4:
            vline(img, ix + bx + bw // 2, by - 3, by - 1, near_city)
        # Subtle 1px reflective window dots on taller buildings
        if bh >= 7 and bw >= 6:
            for wy in range(by + 2, iy + ih - 1, 2):
                for wx in range(ix + bx + 1, ix + bx + bw - 1, 2):
                    if ((wx + wy + k) % 3) != 0:
                        pset(img, wx, wy, city_win)
        bx += bw + 1 + (k % 3)
        k += 5

    # Diagonal subtle glass reflection (top-left)
    for d in range(min(6, ih - 2)):
        pset(img, ix + 1 + d, iy + 1 + d, (236, 246, 250))

    # Mullions (vertical pane dividers)
    if iw >= 26:
        for mx in (ix + iw // 3, ix + (2 * iw) // 3):
            vline(img, mx, iy, iy + ih - 1, frame)
            vline(img, mx + 1, iy, iy + ih - 1, frame_hi)
    elif iw >= 16:
        mx = ix + iw // 2
        vline(img, mx, iy, iy + ih - 1, frame)

    # Window sill along bottom
    rect(img, x0 - 1, y0 + h - 1, w + 2, 2, INK)
    hline(img, x0, x0 + w - 1, y0 + h - 1, sill)


def draw_open_tv(img, x0, y0):
    """Wall-mounted flat TV screen (blank blue, crisp bezel, zero text)."""
    w, h = 42, 22
    # Shadow under TV
    rect(img, x0 + 2, y0 + h, w - 2, 2, (90, 86, 80))
    # Mount bracket peek below
    rect(img, x0 + w // 2 - 4, y0 + h - 1, 8, 3, INK)
    # Bezel
    box(img, x0, y0, w, h, (40, 44, 54), border=INK, hi=(68, 74, 86), sh=(28, 30, 38))
    # Blank blue screen
    sx, sy, sw, sh = x0 + 2, y0 + 2, w - 4, h - 5
    rect(img, sx, sy, sw, sh, (42, 92, 146))
    # Top-left bright blue band + ordered dither transition (screen sheen, no gradient)
    rect(img, sx, sy, sw, 4, (58, 118, 178))
    for y in range(sy + 4, sy + 7):
        for x in range(sx, sx + sw):
            if dither(0.5 if y == sy + 4 else 0.25, x, y):
                pset(img, x, y, (58, 118, 178))
    # Crisp diagonal glass highlight stripe
    for d in range(min(10, sh - 2)):
        pset(img, sx + 2 + d, sy + 1 + d, (98, 158, 210))
        pset(img, sx + 3 + d, sy + 1 + d, (78, 138, 194))
    # Darker bottom edge inside screen
    hline(img, sx, sx + sw - 1, sy + sh - 1, (30, 68, 112))
    # Tiny green standby LED dot on bottom-right bezel
    pset(img, x0 + w - 4, y0 + h - 2, (98, 212, 120))


def draw_hanging_plant(img, cx, top_y=20, length=8):
    """Graceful hanging potted office plant with narrow terracotta pot & trailing vines."""
    cord = (70, 66, 62)
    pot = (172, 102, 66)
    pot_hi = (204, 134, 94)
    pot_sh = (120, 64, 42)
    leaf_d = (32, 76, 46)
    leaf_m = (56, 122, 68)
    leaf_l = (96, 168, 92)

    pot_y = top_y + length
    # Ceiling hook + slender V cords
    pset(img, cx, top_y, INK)
    pset(img, cx, top_y + 1, cord)
    for dy in range(2, length):
        spread = 1 + (dy * 2) // max(1, length)
        pset(img, cx - spread, top_y + dy, cord)
        pset(img, cx + spread, top_y + dy, cord)

    # Tapered terracotta pot + overflowing leafy crown + trailing pixel vines
    plant_grid = [
        "...ll.l....",
        "..llmllm...",
        ".lmmllmmd..",
        ".drrrrrrd..",
        "..hpppds...",
        "..hpppds...",
        "..m.ppd.m..",
        ".lm..d..md.",
        ".md.....dm.",
        "..d......d.",
        "..m........",
    ]
    cmap = {
        "l": leaf_l, "m": leaf_m, "d": leaf_d,
        "r": pot_hi, "h": pot_hi, "p": pot, "s": pot_sh,
    }
    draw_sprite_outlined(img, cx - 5, pot_y - 3, plant_grid, cmap, outline_c=INK)


def decorate_open(img, variant):
    # Four bays: L(22..90), LC(150..220), RC(260..330), R(390..458)
    # Row of tall windows (y=21..50, h=29) + wall-mounted TV + hanging plants
    if variant == 0:
        draw_open_window(img, 24, 21, 56, 29, skyline_seed=1)
        draw_open_tv(img, 165, 25)
        draw_open_window(img, 265, 21, 58, 29, skyline_seed=2)
        draw_open_window(img, 394, 21, 56, 29, skyline_seed=3)
        draw_hanging_plant(img, 86, top_y=20, length=8)
        draw_hanging_plant(img, 155, top_y=20, length=9)
        draw_hanging_plant(img, 214, top_y=20, length=11)
    elif variant == 1:
        draw_open_window(img, 24, 21, 58, 29, skyline_seed=4)
        draw_open_window(img, 154, 21, 58, 29, skyline_seed=5)
        draw_open_tv(img, 274, 25)
        draw_open_window(img, 392, 21, 54, 29, skyline_seed=6)
        draw_hanging_plant(img, 264, top_y=20, length=10)
        draw_hanging_plant(img, 323, top_y=20, length=8)
        draw_hanging_plant(img, 452, top_y=20, length=9)
    else:
        draw_open_tv(img, 36, 25)
        draw_open_window(img, 154, 21, 58, 29, skyline_seed=7)
        draw_open_window(img, 264, 21, 56, 29, skyline_seed=8)
        draw_open_window(img, 394, 21, 56, 29, skyline_seed=9)
        draw_hanging_plant(img, 27, top_y=20, length=9)
        draw_hanging_plant(img, 84, top_y=20, length=11)
        draw_hanging_plant(img, 326, top_y=20, length=8)


# ---------------------------------------------------------------------------
# Department 2: HR-afdeling (hr)
# ---------------------------------------------------------------------------

def draw_filing_cabinet_bank(img, x0, count=4, base_y=53):
    """Row of tall metal office filing cabinets along the back wall."""
    w, h = 13, 29
    y0 = base_y - h
    body = (146, 148, 140)
    hi = (176, 178, 168)
    sh = (108, 110, 104)
    drawer = (132, 134, 126)
    label = (232, 226, 210)
    handle = (74, 76, 82)
    for i in range(count):
        cx = x0 + i * (w - 1)
        box(img, cx, y0, w, h, body, border=INK, hi=hi, sh=sh)
        # Top bevel
        hline(img, cx + 1, cx + w - 2, y0 + 1, hi)
        # 4 drawers
        for d in range(4):
            dy = y0 + 3 + d * 6
            rect(img, cx + 2, dy, w - 4, 5, drawer)
            hline(img, cx + 2, cx + w - 3, dy, hi)
            hline(img, cx + 2, cx + w - 3, dy + 4, sh)
            # Blank white label card + metallic handle
            rect(img, cx + 4, dy + 1, 5, 2, label)
            hline(img, cx + 5, cx + 7, dy + 3, handle)


def draw_hr_poster(img, x0, y0, kind):
    """Framed motivational poster with simple geometric shapes only (NO text)."""
    w, h = 19, 23
    frame = (98, 68, 52)
    mat = (232, 224, 206)
    box(img, x0, y0, w, h, mat, border=INK)
    rect(img, x0 + 1, y0 + 1, w - 2, h - 2, frame)
    rect(img, x0 + 2, y0 + 2, w - 4, h - 4, mat)
    ax, ay, aw, ah = x0 + 3, y0 + 3, w - 6, h - 6

    if kind == "mountain":
        # Pale sky + crisp snow-capped mountain peak
        rect(img, ax, ay, aw, ah, (158, 198, 220))
        rect(img, ax, ay + ah - 4, aw, 4, (86, 120, 102))
        peak_x = ax + aw // 2
        for dy in range(11):
            row_y = ay + 3 + dy
            span = (dy * 6) // 10
            for dx in range(-span, span + 1):
                px = peak_x + dx
                if ax <= px < ax + aw:
                    if dy < 4:
                        c = (242, 240, 234) if dx <= 0 else (206, 214, 222)
                    else:
                        c = (92, 114, 134) if dx <= 0 else (62, 78, 98)
                    pset(img, px, row_y, c)
    elif kind == "sunrise":
        # Warm muted sky + half sun over blue sea (no #FF9F1C!)
        rect(img, ax, ay, aw, 9, (226, 178, 128))
        rect(img, ax, ay, aw, 4, (214, 146, 128))
        rect(img, ax, ay + 9, aw, ah - 9, (68, 112, 148))
        # Half sun disc
        scx, scy = ax + aw // 2, ay + 9
        for dy in range(-4, 0):
            for dx in range(-4, 5):
                if dx * dx + dy * dy <= 16:
                    pset(img, scx + dx, scy + dy, (242, 216, 114))
        # Water shimmer bars
        hline(img, scx - 3, scx + 3, scy + 1, (236, 206, 124))
        hline(img, scx - 2, scx + 2, scy + 3, (176, 188, 186))
        hline(img, scx - 1, scx + 1, scy + 5, (124, 158, 182))
    else:  # "clasped" — two clasped rectangles
        rect(img, ax, ay, aw, ah, (194, 212, 206))
        # Left rectangle (warm tan) and right rectangle (slate blue) firmly clasping in center
        box(img, ax + 1, ay + 4, 8, 7, (198, 152, 102), border=INK, hi=(226, 188, 138))
        box(img, ax + 4, ay + 7, 8, 7, (78, 120, 158), border=INK, hi=(114, 158, 196))
        # Interlocking clasped fingers/notch
        rect(img, ax + 5, ay + 7, 3, 3, (198, 152, 102))
        hline(img, ax + 5, ax + 7, ay + 10, INK)
        vline(img, ax + 8, ay + 7, ay + 10, INK)


def draw_wall_clock(img, cx, cy):
    """Crisp round office wall clock (11x11)."""
    draw_circle_filled(img, cx, cy, 5, (242, 240, 232), border=INK)
    # Cardinal hour ticks
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4)):
        pset(img, cx + dx, cy + dy, (124, 126, 134))
    # Clock hands (10:10)
    pset(img, cx, cy, INK)
    pset(img, cx - 1, cy - 1, INK)
    pset(img, cx - 2, cy - 2, INK)
    pset(img, cx + 1, cy - 1, INK)
    pset(img, cx + 2, cy - 2, INK)
    pset(img, cx + 3, cy - 2, INK)


def draw_ticket_dispenser(img, x0, y0):
    """Classic red snail-shaped take-a-number ticket dispenser with protruding blank paper tab."""
    red = (196, 60, 66)
    red_hi = (232, 104, 108)
    red_sh = (138, 36, 44)
    paper = (244, 240, 228)
    # Snail shell circle
    draw_circle_filled(img, x0 + 6, y0 + 6, 5, red, border=INK, hi=red_hi)
    # Inner coil shadow
    pset(img, x0 + 6, y0 + 6, red_sh)
    pset(img, x0 + 7, y0 + 7, red_sh)
    pset(img, x0 + 8, y0 + 6, red_sh)
    # Dispensing spout on bottom
    rect(img, x0 + 4, y0 + 10, 5, 3, INK)
    rect(img, x0 + 5, y0 + 10, 3, 2, red_sh)
    # Protruding blank white paper ticket with crisp ink outline
    box(img, x0 + 4, y0 + 12, 5, 6, paper, border=INK)
    hline(img, x0 + 5, x0 + 7, y0 + 16, (210, 204, 190))


def decorate_hr(img, variant):
    if variant == 0:
        draw_filing_cabinet_bank(img, 24, count=5)
        draw_hr_poster(img, 154, 24, "mountain")
        draw_hr_poster(img, 178, 24, "sunrise")
        draw_ticket_dispenser(img, 203, 29)
        draw_wall_clock(img, 268, 32)
        draw_hr_poster(img, 282, 24, "clasped")
        draw_hr_poster(img, 306, 24, "mountain")
        draw_filing_cabinet_bank(img, 396, count=5)
    elif variant == 1:
        draw_filing_cabinet_bank(img, 24, count=5)
        draw_wall_clock(img, 160, 32)
        draw_hr_poster(img, 174, 24, "clasped")
        draw_hr_poster(img, 198, 24, "sunrise")
        draw_ticket_dispenser(img, 262, 29)
        draw_hr_poster(img, 280, 24, "mountain")
        draw_hr_poster(img, 304, 24, "clasped")
        draw_filing_cabinet_bank(img, 396, count=5)
    else:
        draw_filing_cabinet_bank(img, 24, count=4)
        draw_ticket_dispenser(img, 76, 29)
        draw_hr_poster(img, 156, 24, "sunrise")
        draw_hr_poster(img, 180, 24, "mountain")
        draw_wall_clock(img, 210, 32)
        draw_hr_poster(img, 266, 24, "clasped")
        draw_filing_cabinet_bank(img, 292, count=3)
        draw_filing_cabinet_bank(img, 396, count=5)


# ---------------------------------------------------------------------------
# Department 3: Marketing & Social Media (marketing)
# ---------------------------------------------------------------------------

def draw_neon_heart(img, cx, cy):
    """Big neon heart sign glowing pink-purple (#E06CB0 and #6B3FD8, NEVER #FF2E88)
    mounted on a dark-violet studio acrylic backing plaque so the neon glow pops on white."""
    purple = (107, 63, 216)      # #6B3FD8
    pink = (224, 108, 176)       # #E06CB0
    core = (252, 222, 240)
    glow_wall = (196, 176, 232)
    plaque = (34, 24, 52)
    plaque_hi = (54, 40, 80)

    pw, ph = 34, 26
    px0, py0 = cx - pw // 2, cy - ph // 2
    # Soft dithered purple-pink glow spilling onto white wall around the sign
    dither_rect(img, px0 - 3, py0 - 2, pw + 6, ph + 4, glow_wall, 0.45)
    # Dark studio acrylic mount plaque (rounded corners, 1px ink outline)
    box(img, px0, py0, pw, ph, plaque, border=INK, hi=plaque_hi, sh=(24, 16, 38))
    # Subtle inner purple glow dither on plaque behind heart
    dither_rect(img, px0 + 3, py0 + 2, pw - 6, ph - 4, (58, 34, 108), 0.5)

    # Hand-crafted crisp symmetrical pixel-art neon heart (22 x 18)
    heart = [
        "....pppp......pppp....",
        "..ppCCCCpp..ppCCCCpp..",
        ".pCCPPPPCCppCCPPPPCCp.",
        "pCPPP..PPCCCCPP..PPPCp",
        "pCPP....PPCCPP....PPPp",
        "pCP......PPPP......PPp",
        "pCP.......PP.......PPp",
        "pCPP..............PPPp",
        ".pCPP............PPPv.",
        "..pCPP..........PPvv..",
        "...vCPP........PPvv...",
        "....vCPP......PPvv....",
        ".....vCPP....PPvv.....",
        "......vvCP..PPvv......",
        ".......vvCPPPvv.......",
        "........vvCCvv........",
        ".........vvvv.........",
        "..........vv..........",
    ]
    cmap = {"p": pink, "P": pink, "v": purple, "C": core}
    hx0 = cx - len(heart[0]) // 2
    hy0 = cy - len(heart) // 2
    for dy, row in enumerate(heart):
        for dx, ch in enumerate(row):
            if ch in cmap:
                pset(img, hx0 + dx, hy0 + dy, cmap[ch])


def draw_ring_light(img, cx, base_y=53):
    """Studio ring light on a tall tripod stand (hollow center, crisp tripod)."""
    ring_cy = base_y - 23
    # Tripod pole + crossbar + 3 legs
    vline(img, cx, ring_cy + 8, base_y - 5, INK)
    vline(img, cx - 1, ring_cy + 9, base_y - 6, (92, 98, 112))
    # Adjustment knob on pole
    rect(img, cx - 2, base_y - 10, 4, 2, INK)
    # Three sleek tripod legs
    for i in range(6):
        pset(img, cx - i - 1, base_y - 5 + i, INK)
        pset(img, cx + i + 1, base_y - 5 + i, INK)
        pset(img, cx, base_y - 5 + i, (60, 64, 76))
    # Soft studio glow on white wall around ring
    for dy in range(-10, 11):
        for dx in range(-10, 11):
            r = np.hypot(dx, dy)
            if 7.0 <= r <= 10.2 and dither((10.2 - r) / 4.2, cx + dx, ring_cy + dy):
                pset(img, cx + dx, ring_cy + dy, (234, 248, 254))
    # Ring light: clean 15px outer diameter, 9px hollow inner hole (NOT an eyeball!)
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            r = np.hypot(dx, dy)
            px, py = cx + dx, ring_cy + dy
            if (6.8 <= r <= 7.8) or (3.6 <= r <= 4.5):
                pset(img, px, py, INK)
            elif 4.5 < r < 6.8:
                pset(img, px, py, (252, 254, 255) if (dx + dy < 2) else (190, 232, 248))
    # Slender gooseneck stem rising from bottom rim into lower-center (subtle phone mount)
    vline(img, cx, ring_cy + 1, ring_cy + 4, INK)
    hline(img, cx - 1, cx + 1, ring_cy + 1, (72, 78, 92))


def draw_sticky_notes_wall(img, x0, y0, cols=9, rows=4, seed=0):
    """Wall mosaic of colourful sticky notes (no #FF2E88 or #FF9F1C)."""
    colors = [
        ((244, 224, 96), (206, 184, 62)),   # sunny yellow
        ((96, 214, 188), (62, 168, 146)),   # mint teal
        ((118, 188, 238), (78, 142, 194)),  # sky blue
        ((224, 108, 176), (176, 74, 136)),  # pink-purple (#E06CB0)
        ((164, 132, 232), (118, 86, 188)),  # lavender
        ((155, 229, 100), (108, 178, 66)),  # lime green
    ]
    for r in range(rows):
        for c in range(cols):
            h = (r * 13 + c * 7 + seed * 11) % 17
            if h == 0 or h == 11:
                continue  # organic missing gap
            fill, sh = colors[(r * 5 + c * 3 + seed) % len(colors)]
            nx = x0 + c * 6 + ((r + c + seed) % 2)
            ny = y0 + r * 6 + ((c * 3 + seed) % 2)
            rect(img, nx, ny, 5, 5, INK)
            rect(img, nx + 1, ny + 1, 3, 3, fill)
            hline(img, nx + 1, nx + 3, ny + 3, sh)
            pset(img, nx + 3, ny + 2, sh)


def draw_big_star(img, cx, cy, r_out=12, r_in=5):
    """Large chunky pixel-art 5-pointed star mounted on the wall."""
    gold = (242, 206, 76)
    gold_hi = (252, 238, 154)
    gold_sh = (188, 144, 38)
    # Build 10-vertex star polygon
    verts = []
    for i in range(10):
        ang = np.radians(-90 + i * 36)
        r = r_out if (i % 2 == 0) else r_in
        verts.append((cx + r * np.cos(ang), cy + r * np.sin(ang)))

    def inside(px, py):
        cnt = False
        n = len(verts)
        for i in range(n):
            x1, y1 = verts[i]
            x2, y2 = verts[(i + 1) % n]
            if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1):
                cnt = not cnt
        return cnt

    mask = np.zeros((2 * r_out + 5, 2 * r_out + 5), dtype=bool)
    ox, oy = cx - r_out - 2, cy - r_out - 2
    for dy in range(mask.shape[0]):
        for dx in range(mask.shape[1]):
            if inside(ox + dx, oy + dy):
                mask[dy, dx] = True
    # 1px ink outline
    for dy in range(mask.shape[0]):
        for dx in range(mask.shape[1]):
            if mask[dy, dx]:
                continue
            for ky, kx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = dy + ky, dx + kx
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx]:
                    pset(img, ox + dx, oy + dy, INK)
                    break
    # Fill with top-left highlight & bottom-right shade
    for dy in range(mask.shape[0]):
        for dx in range(mask.shape[1]):
            if mask[dy, dx]:
                top_edge = (dy == 0) or not mask[dy - 1, dx] or (dx == 0) or not mask[dy, dx - 1]
                bot_edge = (dy == mask.shape[0] - 1) or not mask[dy + 1, dx] or (dx == mask.shape[1] - 1) or not mask[dy, dx + 1]
                c = gold_hi if top_edge else (gold_sh if bot_edge else gold)
                pset(img, ox + dx, oy + dy, c)
    # Two small sparkle pluses near star
    for sx, sy, sc in ((cx - r_out - 3, cy - 5, (107, 63, 216)), (cx + r_out + 2, cy + 4, (224, 108, 176))):
        pset(img, sx, sy, sc)
        pset(img, sx - 1, sy, sc)
        pset(img, sx + 1, sy, sc)
        pset(img, sx, sy - 1, sc)
        pset(img, sx, sy + 1, sc)


def draw_brand_swatches(img, x0, y0):
    """Simple colour-swatch wall board (no text, just clean studio colour blocks)."""
    box(img, x0, y0, 32, 22, (238, 240, 244), border=INK)
    swatches = [(45, 196, 182), (107, 63, 216), (224, 108, 176), (242, 206, 76)]
    for i, c in enumerate(swatches):
        sx = x0 + 3 + i * 7
        rect(img, sx, y0 + 3, 5, 16, INK)
        rect(img, sx + 1, y0 + 4, 3, 14, c)


def decorate_marketing(img, variant):
    if variant == 0:
        draw_sticky_notes_wall(img, 26, 23, cols=10, rows=4, seed=1)
        draw_neon_heart(img, 184, 36)
        draw_ring_light(img, 272, base_y=53)
        draw_brand_swatches(img, 290, 25)
        draw_big_star(img, 424, 36, r_out=12, r_in=5)
    elif variant == 1:
        draw_big_star(img, 54, 36, r_out=12, r_in=5)
        draw_ring_light(img, 162, base_y=53)
        draw_brand_swatches(img, 180, 25)
        draw_neon_heart(img, 294, 36)
        draw_sticky_notes_wall(img, 394, 23, cols=10, rows=4, seed=2)
    else:
        draw_sticky_notes_wall(img, 26, 23, cols=10, rows=4, seed=3)
        draw_big_star(img, 184, 36, r_out=12, r_in=5)
        draw_neon_heart(img, 294, 36)
        draw_ring_light(img, 404, base_y=53)
        draw_brand_swatches(img, 420, 25)


# ---------------------------------------------------------------------------
# Department 4: Klantenservice (service)
# ---------------------------------------------------------------------------

def draw_queue_dashboard(img, x0, y0, seed=0):
    """Big call-queue wall monitor showing coloured status bars (NO digits/text)."""
    w, h = 60, 26
    box(img, x0, y0, w, h, (38, 44, 56), border=INK, hi=(66, 74, 90), sh=(24, 28, 38))
    sx, sy, sw, sh = x0 + 2, y0 + 2, w - 4, h - 4
    rect(img, sx, sy, sw, sh, (20, 28, 42))
    # Top status header strip with small coloured indicator blocks (no letters)
    rect(img, sx, sy, sw, 4, (30, 42, 62))
    for i, c in enumerate(((96, 212, 108), (232, 198, 72), (229, 72, 77), (77, 163, 255))):
        rect(img, sx + 2 + i * 13, sy + 1, 9, 2, c)
    # Faint horizontal grid lines
    for gy in (sy + 8, sy + 13, sy + 18):
        hline(img, sx + 1, sx + sw - 2, gy, (28, 40, 58))
    # Horizontal coloured queue bars (left section)
    bar_specs = [
        (30, (96, 212, 108)),
        (22, (232, 198, 72)),
        (34, (229, 72, 77)),
        (16, (77, 163, 255)),
    ]
    for i, (blen, col) in enumerate(bar_specs):
        adj = ((i * 5 + seed * 7) % 9) - 4
        bl = max(8, min(35, blen + adj))
        by = sy + 6 + i * 4
        # Dark bar track
        rect(img, sx + 2, by, 35, 3, (14, 20, 32))
        # Lit coloured bar with 2px segment ticks
        rect(img, sx + 2, by, bl, 3, col)
        for tx in range(sx + 6, sx + 2 + bl, 4):
            vline(img, tx, by, by + 2, (20, 28, 42))
    # Vertical bar mini-chart (right section)
    vbars = [(11, (77, 163, 255)), (14, (229, 72, 77)), (7, (96, 212, 108)), (10, (232, 198, 72))]
    for i, (vh, col) in enumerate(vbars):
        adj = ((i * 3 + seed * 5) % 5) - 2
        hh = max(4, min(15, vh + adj))
        vx = sx + 40 + i * 4
        rect(img, vx, sy + sh - 1 - hh, 3, hh, col)


def draw_lamp_beacon(img, x0, y0, red_on=True):
    """Red & green call-queue wall lamp lights with soft dithered glow."""
    red_c = (229, 72, 77) if red_on else (96, 44, 52)
    red_hi = (250, 152, 154) if red_on else (118, 60, 68)
    grn_c = (96, 212, 108) if not red_on else (46, 98, 64)
    grn_hi = (178, 244, 184) if not red_on else (68, 124, 84)

    # Subtle dithered glow behind the active lamp
    glow_c = (184, 132, 152) if red_on else (124, 196, 174)
    gy = y0 + (4 if red_on else 12)
    dither_rect(img, x0 - 3, gy - 3, 14, 10, glow_c, 0.35)

    # Housing
    box(img, x0, y0, 8, 18, (64, 72, 86), border=INK, hi=(96, 106, 122))
    # Red lamp dome (top)
    rect(img, x0 + 2, y0 + 2, 4, 5, red_c)
    pset(img, x0 + 2, y0 + 2, red_hi)
    pset(img, x0 + 3, y0 + 2, red_hi)
    hline(img, x0 + 1, x0 + 6, y0 + 8, INK)
    # Green lamp dome (bottom)
    rect(img, x0 + 2, y0 + 10, 4, 5, grn_c)
    pset(img, x0 + 2, y0 + 10, grn_hi)
    pset(img, x0 + 3, y0 + 10, grn_hi)


def draw_headset_hooks(img, x0, y0, count=4):
    """Wall-mounted rack with hanging call-center headsets."""
    rail_w = count * 12 + 4
    # Mounting bar
    box(img, x0, y0, rail_w, 4, (78, 88, 104), border=INK, hi=(118, 130, 148))
    hs_band = (44, 48, 60)
    hs_hi = (88, 96, 114)
    hs_pad = (64, 70, 86)
    for i in range(count):
        hx = x0 + 7 + i * 12
        # Hook peg
        rect(img, hx - 1, y0 + 2, 3, 3, (150, 160, 176))
        # Headset hanging from hook: curved headband + two earcups + thin boom mic
        pattern = [
            "..bbb..",
            ".bhhhb.",
            ".b...b.",
            "pp...pp",
            "pp...pp",
            "pp...pp",
            ".p..m..",
            "...mm..",
        ]
        draw_sprite_outlined(
            img, hx - 3, y0 + 5, pattern,
            {"b": hs_band, "h": hs_hi, "p": hs_pad, "m": (110, 118, 134)},
            outline_c=INK,
        )


def draw_blank_number_display(img, x0, y0):
    """Blank 'take a number' wall LED display (red header + blank dark segment bars, NO digits)."""
    w, h = 38, 22
    box(img, x0, y0, w, h, (36, 40, 52), border=INK, hi=(68, 74, 92))
    # Blank red top banner (no letters!)
    rect(img, x0 + 2, y0 + 2, w - 4, 5, (186, 56, 64))
    hline(img, x0 + 2, x0 + w - 3, y0 + 2, (218, 96, 102))
    # Dark LED screen area
    rect(img, x0 + 2, y0 + 8, w - 4, 12, (16, 18, 26))
    # Two blank glowing horizontal dash bars (strictly dashes, NOT digits)
    for dx in (x0 + 7, x0 + 16, x0 + 25):
        rect(img, dx, y0 + 13, 6, 2, (229, 72, 77))
        hline(img, dx + 1, dx + 4, y0 + 13, (250, 134, 138))
    # Tiny ready indicator LED at bottom right
    pset(img, x0 + w - 4, y0 + h - 3, (96, 212, 108))


def decorate_service(img, variant):
    if variant == 0:
        draw_headset_hooks(img, 24, 26, count=4)
        draw_lamp_beacon(img, 80, 26, red_on=True)
        draw_queue_dashboard(img, 154, 23, seed=0)
        draw_lamp_beacon(img, 264, 26, red_on=False)
        draw_blank_number_display(img, 280, 25)
        draw_headset_hooks(img, 396, 26, count=4)
    elif variant == 1:
        draw_blank_number_display(img, 30, 25)
        draw_lamp_beacon(img, 76, 26, red_on=False)
        draw_headset_hooks(img, 156, 26, count=4)
        draw_queue_dashboard(img, 264, 23, seed=1)
        draw_lamp_beacon(img, 396, 26, red_on=True)
        draw_headset_hooks(img, 412, 26, count=3)
    else:
        draw_headset_hooks(img, 24, 26, count=4)
        draw_queue_dashboard(img, 154, 23, seed=2)
        draw_lamp_beacon(img, 266, 26, red_on=True)
        draw_headset_hooks(img, 280, 26, count=3)
        draw_blank_number_display(img, 398, 25)
        draw_lamp_beacon(img, 444, 26, red_on=False)


# ---------------------------------------------------------------------------
# Department 5: De Serverruimte (server)
# ---------------------------------------------------------------------------

def draw_cable_tray(img, x0, x1, y0=21):
    """Overhead metal cable ladder tray with bundled dark & cyan-blue cables."""
    metal = (86, 98, 114)
    metal_d = (50, 58, 72)
    cab_a = (36, 68, 108)
    cab_b = (48, 112, 148)
    cab_c = (44, 48, 60)
    # Tray rails
    hline(img, x0, x1, y0, INK)
    hline(img, x0, x1, y0 + 1, metal)
    hline(img, x0, x1, y0 + 4, metal_d)
    hline(img, x0, x1, y0 + 5, INK)
    # Cables bundled inside tray
    hline(img, x0, x1, y0 + 2, cab_a)
    hline(img, x0, x1, y0 + 3, cab_b)
    # Cross rungs every 6px
    for x in range(x0 + 2, x1, 6):
        vline(img, x, y0 + 1, y0 + 4, metal)
        if (x % 12) == 2:
            pset(img, x + 2, y0 + 2, cab_c)
            pset(img, x + 3, y0 + 3, cab_a)


def draw_server_rack_row(img, x0, count=4, base_y=53, seed=0):
    """Row of black server racks with horizontal 1U bays and single-pixel blinking LEDs."""
    rw, rh = 15, 27
    y0 = base_y - rh
    chassis = (28, 32, 42)
    bezel = (44, 52, 66)
    slot = (16, 18, 26)
    vent = (22, 26, 36)
    leds = [
        (76, 224, 104),   # green
        (77, 178, 255),   # cold blue
        (228, 188, 62),   # amber (NOT player orange #FF9F1C)
    ]

    for i in range(count):
        rx = x0 + i * (rw + 1)
        # Subtle cold blue under-glow / side reflection
        dither_rect(img, rx - 1, y0 + rh - 2, rw + 2, 3, (56, 106, 152), 0.45)
        box(img, rx, y0, rw, rh, chassis, border=INK, hi=bezel, sh=(18, 20, 28))
        # Vertical cable drop from overhead tray into rack top
        for cx in (rx + 4, rx + 5, rx + 9):
            vline(img, cx, 23, y0, (36, 78, 118) if cx != rx + 9 else (48, 112, 148))
        # Horizontal server blades (6 blades)
        for b in range(6):
            by = y0 + 2 + b * 4
            rect(img, rx + 2, by, rw - 4, 3, slot)
            hline(img, rx + 2, rx + rw - 3, by, vent)
            # Small perforated drive bay grille on left of blade
            for vx in range(rx + 3, rx + 8, 2):
                pset(img, vx, by + 1, (38, 44, 58))
            # Single-pixel blinking LEDs on right side of blade
            h = (i * 19 + b * 11 + seed * 23) % 13
            if h < 9:
                pset(img, rx + rw - 4, by + 1, leds[h % 3])
            if (h % 4) == 0:
                pset(img, rx + rw - 6, by + 1, leds[(h + 1) % 3])
            if (h % 5) == 1:
                pset(img, rx + rw - 8, by + 1, (54, 146, 212))


def decorate_server(img, variant):
    # Overhead cable trays spanning all 4 bays
    for a, b in ((22, 90), (149, 220), (260, 330), (389, 457)):
        draw_cable_tray(img, a, b, y0=21)
    # Rows of black server racks across all 4 bays
    draw_server_rack_row(img, 24, count=4, seed=variant * 5 + 1)
    draw_server_rack_row(img, 153, count=4, seed=variant * 5 + 2)
    draw_server_rack_row(img, 263, count=4, seed=variant * 5 + 3)
    draw_server_rack_row(img, 391, count=4, seed=variant * 5 + 4)
    # Subtle cold-blue vertical power conduit under the two light bays (y=33..52)
    for lx in LIGHTS_X:
        for dx in (-18, 18):
            x = lx + dx
            vline(img, x, 33, 52, INK)
            vline(img, x + 1, 33, 52, (46, 86, 126))
            vline(img, x + 2, 33, 52, INK)


# ---------------------------------------------------------------------------
# Department 6: De Directie (board)
# ---------------------------------------------------------------------------

def draw_wood_panelling(img, pal):
    """Rich dark walnut boiserie wood panelling across the back wall."""
    wd = pal["wall_dark"]
    wl = pal["wall_light"]
    # Horizontal chair rail moulding at y=40..41
    for x in range(22, 458):
        pset(img, x, 40, wd)
        pset(img, x, 41, scale_rgb(wl, 0.92))
    # Recessed rectangular wainscot panels below chair rail (y=43..50) and vertical stiles above
    for px0 in range(24, 444, 22):
        # Vertical stile above chair rail (skip ceiling light fixtures)
        for y in range(22, 40):
            if (y <= 32) and ((90 <= px0 <= 150) or (330 <= px0 <= 390)):
                continue
            pset(img, px0, y, wd)
            pset(img, px0 + 1, y, scale_rgb(wl, 0.88))
        # Recessed lower wainscot panel box
        pw = min(18, 456 - px0)
        if pw >= 8:
            hline(img, px0 + 1, px0 + pw - 2, 43, wd)
            vline(img, px0 + 1, 43, 50, wd)
            hline(img, px0 + 1, px0 + pw - 2, 50, scale_rgb(wl, 0.86))
            vline(img, px0 + pw - 2, 43, 50, scale_rgb(wl, 0.86))


def draw_board_painting(img, x0, y0, kind=0):
    """Ornate gold-framed abstract painting (simple geometric shapes, NO faces)."""
    w, h = 42, 23
    gold = (196, 154, 62)
    gold_hi = (232, 198, 106)
    gold_sh = (128, 94, 34)
    # Shadow below frame
    rect(img, x0 + 2, y0 + h, w - 2, 2, (40, 24, 18))
    # Ornate thick 2px gold frame
    box(img, x0, y0, w, h, gold, border=INK, hi=gold_hi, sh=gold_sh)
    rect(img, x0 + 2, y0 + 2, w - 4, h - 4, gold_sh)
    ax, ay, aw, ah = x0 + 3, y0 + 3, w - 6, h - 6

    if kind == 0:
        # Modernist geometric: deep navy canvas + cream wedge + crimson circle + gold bar
        rect(img, ax, ay, aw, ah, (28, 40, 68))
        for dy in range(ah):
            for dx in range(aw):
                if dx < dy + 4:
                    pset(img, ax + dx, ay + dy, (218, 206, 182))
        draw_circle_filled(img, ax + 24, ay + 8, 5, (162, 44, 56), border=None, hi=(198, 76, 84))
        rect(img, ax + 14, ay + 2, 3, ah - 4, (206, 168, 74))
    else:
        # Abstract colour-field composition: burgundy, teal, warm ochre, cream blocks
        rect(img, ax, ay, aw, ah, (124, 42, 52))
        rect(img, ax, ay, 14, ah, (48, 92, 98))
        rect(img, ax + 10, ay + 3, 12, 11, (212, 184, 114))
        rect(img, ax + 24, ay + 6, 10, 9, (226, 218, 200))
        hline(img, ax + 2, ax + aw - 3, ay + 12, (32, 24, 34))


def draw_board_night_window(img, x0, y0, w=58, h=27):
    """Big executive window looking out onto a dark night sky with moon & distant lit skyline."""
    wood_f = (66, 40, 28)
    wood_hi = (102, 66, 44)
    sky_top = (18, 24, 48)
    sky_bot = (28, 38, 72)
    skyline = (14, 18, 34)
    box(img, x0, y0, w, h, wood_f, border=INK, hi=wood_hi, sh=(38, 22, 16))
    ix, iy, iw, ih = x0 + 2, y0 + 2, w - 4, h - 4
    # Night sky with Bayer dither band
    for dy in range(ih):
        for dx in range(iw):
            if dy < ih // 2:
                c = sky_top
            elif dy == ih // 2:
                c = sky_top if dither(0.5, ix + dx, iy + dy) else sky_bot
            else:
                c = sky_bot
            pset(img, ix + dx, iy + dy, c)
    # Crisp crescent moon (top left)
    draw_circle_filled(img, ix + 10, iy + 6, 3, (238, 232, 198), border=None)
    draw_circle_filled(img, ix + 12, iy + 5, 3, sky_top, border=None)
    # Sparse 1px stars
    for sx, sy in ((22, 4), (31, 7), (44, 4), (49, 9), (16, 11), (38, 3), (27, 10)):
        if sx < iw - 1 and sy < ih - 6:
            pset(img, ix + sx, iy + sy, (216, 226, 246))
    # Dark night skyline silhouette + tiny warm skyscraper window dots
    towers = [(2, 7, 8), (10, 6, 11), (18, 8, 7), (28, 7, 10), (37, 8, 8), (46, 6, 9)]
    for tx, tw, th in towers:
        if tx + tw <= iw:
            rect(img, ix + tx, iy + ih - th, tw, th, skyline)
            for wy in range(iy + ih - th + 2, iy + ih - 1, 2):
                for wx in range(ix + tx + 1, ix + tx + tw - 1, 2):
                    if ((wx * 7 + wy * 3) % 5) == 0:
                        pset(img, wx, wy, (224, 196, 104))
    # Executive window mullions (vertical + subtle transom bar)
    for mx in (ix + iw // 3, ix + (2 * iw) // 3):
        vline(img, mx, iy, iy + ih - 1, wood_f)
        vline(img, mx + 1, iy, iy + ih - 1, wood_hi)
    hline(img, ix, ix + iw - 1, iy + ih - 1, wood_hi)


def draw_cabinet_and_trophy(img, x0, base_y=53):
    """Long executive mahogany credenza/cabinet with a gleaming golden trophy on top."""
    cw, ch = 58, 14
    cy = base_y - ch
    wood = (88, 50, 34)
    wood_hi = (122, 74, 48)
    wood_sh = (54, 30, 20)
    brass = (224, 186, 84)
    # Cabinet body
    box(img, x0, cy, cw, ch, wood, border=INK, hi=wood_hi, sh=wood_sh)
    # Polished tabletop overhang
    rect(img, x0 - 1, cy, cw + 2, 3, INK)
    hline(img, x0, x0 + cw - 1, cy + 1, wood_hi)
    # 4 recessed cabinet doors with brass knobs
    for i in range(4):
        dx = x0 + 3 + i * 13
        rect(img, dx, cy + 4, 11, 8, wood_sh)
        rect(img, dx + 1, cy + 5, 9, 6, wood)
        pset(img, dx + (8 if i % 2 == 0 else 2), cy + 7, brass)
    # Golden trophy centered on top of cabinet!
    tcx = x0 + cw // 2
    ty = cy - 14
    gold = (232, 188, 66)
    gold_hi = (252, 236, 146)
    gold_sh = (164, 118, 32)
    ped = (52, 30, 24)
    trophy = [
        "..hhhhhh..",
        ".hgggggds.",
        "h.hgggds.d",
        "h.hgggds.d",
        ".h.ggds.d.",
        "...ggds...",
        "....gs....",
        "....gs....",
        "...hggs...",
        "..pppppp..",
        ".pppppppp.",
        ".pppppppp.",
    ]
    draw_sprite_outlined(
        img, tcx - 5, ty + 2, trophy,
        {"h": gold_hi, "g": gold, "d": gold_sh, "s": gold_sh, "p": ped},
        outline_c=INK,
    )
    # Tiny brass nameplate on trophy pedestal
    hline(img, tcx - 2, tcx + 1, ty + 12, gold_hi)
    # Small decorative bookstack & globe/lamp flanking trophy
    box(img, x0 + 5, cy - 5, 11, 5, (142, 46, 56), border=INK, hi=(178, 76, 84))
    box(img, x0 + 7, cy - 8, 8, 4, (54, 88, 108), border=INK, hi=(86, 128, 148))
    # Small brass desk accent on right side
    box(img, x0 + cw - 13, cy - 8, 7, 8, (64, 96, 74), border=INK, hi=(98, 138, 106))
    rect(img, x0 + cw - 12, cy - 4, 5, 3, brass)


def decorate_board(img, variant, pal):
    draw_wood_panelling(img, pal)
    if variant == 0:
        draw_board_painting(img, 36, 24, kind=0)
        draw_board_painting(img, 164, 24, kind=1)
        draw_board_night_window(img, 266, 22, w=58, h=27)
        draw_cabinet_and_trophy(img, 394, base_y=53)
    elif variant == 1:
        draw_board_night_window(img, 28, 22, w=58, h=27)
        draw_cabinet_and_trophy(img, 156, base_y=53)
        draw_board_painting(img, 274, 24, kind=0)
        draw_board_painting(img, 402, 24, kind=1)
    else:
        draw_cabinet_and_trophy(img, 28, base_y=53)
        draw_board_painting(img, 164, 24, kind=1)
        draw_board_painting(img, 274, 24, kind=0)
        draw_board_night_window(img, 394, 22, w=58, h=27)


# ---------------------------------------------------------------------------
# Department 7: De Cloud (cloud)
# ---------------------------------------------------------------------------

def draw_chat_bubble(img, x0, y0, w, h, color_scheme="violet", tail_right=False):
    """Floating blank chat-bubble shape (rounded rect + speech tail, NO text)."""
    if color_scheme == "violet":
        fill = (107, 63, 216)   # #6B3FD8
        hi = (152, 114, 242)
        sh = (68, 36, 148)
        glow = (58, 36, 112)
    else:  # teal
        fill = (45, 198, 180)
        hi = (128, 238, 224)
        sh = (26, 128, 126)
        glow = (36, 86, 108)

    # Subtle cosmic glow halo around bubble
    dither_rect(img, x0 - 2, y0 - 2, w + 4, h + 4, glow, 0.35)
    # Rounded rectangle outline
    hline(img, x0 + 1, x0 + w - 2, y0, INK)
    hline(img, x0 + 1, x0 + w - 2, y0 + h - 1, INK)
    vline(img, x0, y0 + 1, y0 + h - 2, INK)
    vline(img, x0 + w - 1, y0 + 1, y0 + h - 2, INK)
    # Fill body
    rect(img, x0 + 1, y0 + 1, w - 2, h - 2, fill)
    # Top-left highlight + bottom-right bevel
    hline(img, x0 + 2, x0 + w - 3, y0 + 1, hi)
    vline(img, x0 + 1, y0 + 2, y0 + h - 3, hi)
    hline(img, x0 + 2, x0 + w - 3, y0 + h - 2, sh)
    vline(img, x0 + w - 2, y0 + 2, y0 + h - 3, sh)
    # Triangular speech tail on bottom
    tx = (x0 + w - 6) if tail_right else (x0 + 4)
    for step in range(3):
        ty = y0 + h - 1 + step
        if tail_right:
            rect(img, tx + step, ty, 3 - step, 1, fill)
            pset(img, tx + step - 1, ty, INK)
            pset(img, tx + 3, ty, INK)
        else:
            rect(img, tx, ty, 3 - step, 1, fill)
            pset(img, tx - 1, ty, INK)
            pset(img, tx + 3 - step, ty, INK)
    pset(img, tx + (2 if tail_right else 0), y0 + h + 2, INK)


def draw_notif_badge(img, cx, cy, r=4, scheme="teal"):
    """Floating round blank notification-badge shape in teal or violet (NO digits)."""
    if scheme == "teal":
        fill, hi, glow = (45, 226, 196), (176, 250, 238), (38, 108, 122)
    else:
        fill, hi, glow = (132, 92, 236), (196, 170, 250), (66, 44, 134)
    dither_rect(img, cx - r - 2, cy - r - 2, 2 * r + 5, 2 * r + 5, glow, 0.3)
    draw_circle_filled(img, cx, cy, r, fill, border=INK, hi=hi)


def draw_eye_pair(img, x, y, bright=True):
    """Tiny peering teal eye-like pair of dots in the cosmic wall."""
    c = (45, 226, 196) if bright else (38, 168, 160)
    hi = (164, 248, 236) if bright else (45, 206, 192)
    g = (32, 74, 102)
    # Two crisp 2x1 glowing eye slits with 2px gap + subtle glow rim
    pset(img, x - 1, y, g)
    pset(img, x + 6, y, g)
    pset(img, x, y, hi)
    pset(img, x + 1, y, c)
    pset(img, x + 4, y, c)
    pset(img, x + 5, y, hi)


def decorate_cloud(img, variant):
    # Subtle cosmic stars & faint violet nebula wisps on the back wall
    for y in range(22, 51):
        for x in range(22, 458):
            if 223 <= x <= 257:
                continue
            h = ((x * 2654435761 ^ y * 2246822519) + variant * 97) & 0xFF
            if h == 0:
                pset(img, x, y, (186, 196, 236))
            elif h == 1:
                pset(img, x, y, (45, 192, 186))

    # Floating blank chat bubbles & round notification badges across the 4 bays
    if variant == 0:
        draw_chat_bubble(img, 28, 25, 24, 13, "violet", tail_right=False)
        draw_notif_badge(img, 54, 26, r=4, scheme="teal")
        draw_chat_bubble(img, 60, 35, 20, 11, "teal", tail_right=True)

        draw_chat_bubble(img, 156, 28, 26, 14, "teal", tail_right=False)
        draw_notif_badge(img, 184, 29, r=4, scheme="violet")
        draw_chat_bubble(img, 192, 36, 20, 11, "violet", tail_right=True)

        draw_chat_bubble(img, 266, 24, 22, 12, "violet", tail_right=True)
        draw_notif_badge(img, 296, 36, r=5, scheme="teal")
        draw_chat_bubble(img, 304, 29, 20, 11, "teal", tail_right=False)

        draw_notif_badge(img, 402, 29, r=4, scheme="teal")
        draw_chat_bubble(img, 412, 25, 26, 13, "violet", tail_right=False)
        draw_notif_badge(img, 444, 39, r=4, scheme="violet")
    elif variant == 1:
        draw_notif_badge(img, 36, 30, r=5, scheme="teal")
        draw_chat_bubble(img, 48, 26, 26, 13, "violet", tail_right=True)

        draw_chat_bubble(img, 158, 24, 22, 12, "violet", tail_right=False)
        draw_chat_bubble(img, 184, 34, 24, 12, "teal", tail_right=True)
        draw_notif_badge(img, 209, 34, r=4, scheme="violet")

        draw_notif_badge(img, 272, 28, r=4, scheme="violet")
        draw_chat_bubble(img, 280, 26, 26, 13, "teal", tail_right=False)
        draw_notif_badge(img, 316, 38, r=4, scheme="teal")

        draw_chat_bubble(img, 394, 28, 24, 13, "teal", tail_right=False)
        draw_chat_bubble(img, 424, 24, 22, 12, "violet", tail_right=True)
        draw_notif_badge(img, 422, 25, r=3, scheme="teal")
    else:
        draw_chat_bubble(img, 28, 30, 26, 13, "teal", tail_right=False)
        draw_notif_badge(img, 58, 27, r=4, scheme="violet")
        draw_chat_bubble(img, 64, 24, 20, 11, "violet", tail_right=True)

        draw_notif_badge(img, 162, 34, r=5, scheme="teal")
        draw_chat_bubble(img, 174, 25, 28, 14, "violet", tail_right=True)

        draw_chat_bubble(img, 264, 32, 22, 12, "violet", tail_right=False)
        draw_notif_badge(img, 290, 27, r=4, scheme="teal")
        draw_chat_bubble(img, 298, 25, 24, 13, "teal", tail_right=True)

        draw_chat_bubble(img, 396, 25, 24, 12, "violet", tail_right=False)
        draw_notif_badge(img, 428, 36, r=5, scheme="teal")
        draw_notif_badge(img, 444, 27, r=3, scheme="violet")

    # Many tiny eerie teal eye-like dot pairs peering out of the dark cosmic wall
    eye_spots = [
        (28, 45, True), (46, 48, True), (64, 26, True), (82, 43, True),
        (94, 38, True), (110, 45, True), (124, 39, True), (138, 46, True),
        (154, 46, True), (170, 48, False), (196, 26, True), (212, 47, True),
        (264, 44, True), (280, 47, True), (314, 45, False), (324, 25, True),
        (336, 40, True), (352, 46, True), (366, 38, True), (380, 45, True),
        (394, 45, True), (414, 46, True), (432, 47, True), (446, 28, True),
    ]
    for i, (ex, ey, br) in enumerate(eye_spots):
        dx = ((variant * 5 + i * 3) % 5) - 2
        dy = ((variant * 3 + i) % 3) - 1
        x = max(24, min(448, ex + dx))
        y = max(23, min(49, ey + dy))
        if 220 <= x <= 258:
            continue
        # Only draw on dark wall pixels (avoid chat bubbles & badges)
        patch = img[y, x:x + 6, :3]
        if (patch[..., 0].max() < 92) and (patch[..., 1].max() < 95):
            draw_eye_pair(img, x, y, bright=br)


# ---------------------------------------------------------------------------
# Department Palettes & Specs
# ---------------------------------------------------------------------------

DEPTS = {
    "open": {
        "label": "1. OPEN KANTOOR",
        "pal": {
            "tile_a": (78, 68, 54),      # L=69.4 warm sand-beige (mid-dark)
            "tile_b": (65, 56, 44),      # L=57.3
            "tile_acc": (84, 74, 59),    # L=75.3
            "wall": (146, 142, 134),     # light warm-grey
            "wall_light": (168, 164, 155),
            "wall_dark": (106, 102, 95),
            "line": (42, 38, 36),
            "lit_2": (184, 180, 168),
            "light": (234, 236, 218),
            "light_hi": (248, 248, 238),
            "cable_hi": (92, 86, 76),
            "cable_mid": (46, 42, 38),
        },
        "floor": lambda v: floor_open,
        "keep_cables": True,
        "decorate": lambda img, v, pal: decorate_open(img, v),
    },
    "hr": {
        "label": "2. HR-AFDELING",
        "pal": {
            "tile_a": (82, 60, 70),      # L=67.7 muted mauve / dusty-rose
            "tile_b": (67, 48, 57),      # L=54.7
            "tile_acc": (90, 67, 78),    # L=75.1
            "wall": (186, 176, 154),     # warm cream
            "wall_light": (208, 198, 176),
            "wall_dark": (140, 128, 108),
            "line": (48, 38, 42),
            "lit_2": (220, 212, 188),
            "light": (242, 236, 208),
            "light_hi": (252, 248, 230),
            "cable_hi": (102, 84, 88),
            "cable_mid": (50, 38, 44),
        },
        "floor": None,  # exact Helpdesk checker remap
        "keep_cables": True,
        "decorate": lambda img, v, pal: decorate_hr(img, v),
    },
    "marketing": {
        "label": "3. MARKETING & SOCIAL",
        "pal": {
            "tile_a": (30, 72, 76),      # L=59.9 deep teal
            "tile_b": (24, 58, 63),      # L=48.4
            "tile_acc": (38, 82, 86),    # L=69.3
            "stripe": (46, 94, 98),      # thin diagonal stripe
            "wall": (214, 218, 224),     # crisp white walls
            "wall_light": (234, 238, 244),
            "wall_dark": (162, 168, 178),
            "line": (42, 46, 56),
            "lit_2": (226, 234, 244),
            "light": (238, 246, 250),
            "light_hi": (252, 254, 255),
            "cable_hi": (58, 92, 98),
            "cable_mid": (30, 48, 54),
        },
        "floor": lambda v: floor_marketing,
        "keep_cables": True,
        "decorate": lambda img, v, pal: decorate_marketing(img, v),
    },
    "service": {
        "label": "4. KLANTENSERVICE",
        "pal": {
            "tile_a": (52, 62, 74),      # L=60.4 dark blue-grey carpet tiles
            "tile_b": (42, 50, 62),      # L=49.0
            "tile_acc": (58, 70, 82),    # L=67.8
            "tile_seam": (34, 40, 50),   # crisp carpet tile joint seam
            "wall": (136, 166, 196),     # pale blue walls
            "wall_light": (162, 190, 216),
            "wall_dark": (92, 120, 150),
            "line": (30, 40, 56),
            "lit_2": (172, 204, 228),
            "light": (214, 238, 250),
            "light_hi": (238, 250, 255),
            "cable_hi": (72, 86, 102),
            "cable_mid": (34, 42, 56),
        },
        "floor": lambda v: floor_service,
        "keep_cables": True,
        "decorate": lambda img, v, pal: decorate_service(img, v),
    },
    "server": {
        "label": "5. DE SERVERRUIMTE",
        "pal": {
            "tile_a": (58, 64, 72),      # L=63.1 raised grey metal tiles
            "tile_b": (50, 56, 64),      # L=55.1
            "tile_acc": (64, 70, 78),
            "tile_hi": (64, 71, 80),     # calm subtle metallic bevel (keeps p95 <= 70)
            "grid_seam": (34, 38, 46),   # fine grid seam
            "hole": (24, 28, 36),        # perforated airflow dots
            "wall": (46, 54, 68),        # dark steel server wall
            "wall_light": (66, 80, 102),
            "wall_dark": (30, 36, 48),
            "line": (18, 22, 32),
            "lit_2": (68, 122, 168),     # cold blue glow
            "light": (132, 206, 250),
            "light_hi": (200, 238, 255),
            "cable_hi": (56, 88, 120),
            "cable_mid": (26, 36, 52),
        },
        "floor": make_floor_server,
        "keep_cables": True,
        "decorate": lambda img, v, pal: decorate_server(img, v),
    },
    "board": {
        "label": "6. DE DIRECTIE",
        "pal": {
            "tile_a": (86, 36, 46),      # L=52.1 deep wine-red carpet
            "tile_b": (70, 27, 36),      # L=40.9
            "tile_acc": (96, 44, 54),    # L=60.7
            "wall": (80, 50, 34),        # dark wood-panelled walls
            "wall_light": (108, 70, 48),
            "wall_dark": (52, 32, 22),
            "line": (26, 16, 14),
            "lit_2": (134, 94, 60),
            "light": (232, 206, 146),
            "light_hi": (248, 232, 188),
            "cable_hi": (84, 50, 46),
            "cable_mid": (40, 22, 24),
        },
        "floor": None,  # exact Helpdesk checker remap
        "keep_cables": True,
        "decorate": lambda img, v, pal: decorate_board(img, v, pal),
    },
    "cloud": {
        "label": "7. DE CLOUD",
        "pal": {
            "tile_a": (38, 24, 72),      # faint dithered grid
            "tile_b": (26, 16, 51),      # #1A1033 very dark violet void
            "tile_acc": (52, 36, 96),    # grid intersections
            "wall": (42, 24, 80),        # #2A1850 dark violet walls
            "wall_light": (66, 42, 118),
            "wall_dark": (26, 14, 52),
            "line": (18, 10, 36),
            "lit_2": (70, 56, 142),      # violet-cyan glow
            "light": (88, 214, 224),     # eerie cyan light
            "light_hi": (176, 246, 250),
            "seam_glow": (78, 138, 204), # glowing cyan-violet seams
            "seam_glow_hi": (72, 214, 224),
            "seam_inner": (68, 52, 136),
            "vignette": False,           # void is already dark and calm
        },
        "floor": make_floor_cloud,
        "keep_cables": False,
        "decorate": lambda img, v, pal: decorate_cloud(img, v),
    },
}


# ---------------------------------------------------------------------------
# Validation & Preview Sheet
# ---------------------------------------------------------------------------

def validate_image(path, arr, helpdesk_floor_mean, is_base=True):
    rgb = arr[..., :3].astype(int)
    # 1. Check forbidden gameplay colors (exact and near-match within RGB dist 24)
    for name, fcol in FORBIDDEN:
        d = np.sqrt(((rgb - fcol) ** 2).sum(axis=2))
        mn = float(d.min())
        if mn < 24.0:
            raise ValueError(f"{path}: pixel too close to forbidden {name} (dist={mn:.1f})")
    if is_base:
        assert arr.shape == (H, W, 4), f"{path}: bad shape {arr.shape}"
        floor = arr[57:263, 22:458, :3].astype(float)
        flum = 0.299 * floor[..., 0] + 0.587 * floor[..., 1] + 0.114 * floor[..., 2]
        fmean = float(flum.mean())
        fp95 = float(np.percentile(flum, 95))
        if fmean > helpdesk_floor_mean + 0.5:
            raise ValueError(f"{path}: floor too bright! mean={fmean:.1f} > helpdesk {helpdesk_floor_mean:.1f}")
        return fmean, fp95
    else:
        assert arr.shape == (6, W, 4), f"{path}: bad front-wall shape {arr.shape}"
        return None, None


def build_preview(helpdesk_base0, dept_base0s):
    """Build ./out/preview.png: 1x grid of all 8 floors + 2x crop of every back wall."""
    order = [("helpdesk", helpdesk_base0)] + [(k, dept_base0s[k]) for k in DEPTS]
    pad = 8
    # Top section: 2 cols x 4 rows of 480x270 at 1x
    grid_w = 2 * W + 3 * pad
    grid_h = 4 * H + 5 * pad
    # Bottom section: 8 stacked 2x crops of the back wall (x=16..464, y=18..58 => 448x40 -> 896x80)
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

    # 2x back wall crops (nearest neighbor, zero AA)
    cx = (total_w - cw2) // 2
    for idx, (name, arr) in enumerate(order):
        im = Image.fromarray(arr[crop_y0:crop_y1, crop_x0:crop_x1], "RGBA")
        im2 = im.resize((cw2, ch2), Image.Resampling.NEAREST)
        cy = grid_h + pad + idx * (ch2 + pad)
        sheet.paste(im2, (cx, cy))

    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(HERE / "preview.png", optimize=True)


def main():
    helpdesk_bases, helpdesk_fw = load_helpdesk()
    panels = extract_panel_masks(helpdesk_bases[0])
    # Measure Helpdesk floor mean luminance
    hf = helpdesk_bases[0][57:263, 22:458, :3].astype(float)
    hf_mean = float((0.299 * hf[..., 0] + 0.587 * hf[..., 1] + 0.114 * hf[..., 2]).mean())
    print(f"Helpdesk reference floor luminance: mean={hf_mean:.1f}")

    dept_base0s = {}
    for dept, spec in DEPTS.items():
        d_out = OUT / dept
        d_out.mkdir(parents=True, exist_ok=True)
        pal = spec["pal"]

        # Front wall
        fw = remap_front_wall(helpdesk_fw, pal)
        validate_image(d_out / "front-wall.png", fw, hf_mean, is_base=False)
        Image.fromarray(fw, "RGBA").save(d_out / "front-wall.png", optimize=True)

        # Three room base variants
        stats = []
        for v, fname in enumerate(("base.png", "base-1.png", "base-2.png")):
            floor_fn = spec["floor"](v) if spec["floor"] is not None else None
            arr = build_clean_room(
                helpdesk_bases[v],
                pal,
                panels,
                floor_fn=floor_fn,
                keep_cables=spec["keep_cables"],
            )
            spec["decorate"](arr, v, pal)
            fmean, fp95 = validate_image(d_out / fname, arr, hf_mean, is_base=True)
            Image.fromarray(arr, "RGBA").save(d_out / fname, optimize=True)
            stats.append((fmean, fp95))
            if v == 0:
                dept_base0s[dept] = arr

        print(f"  {dept:10s}: floor mean={stats[0][0]:4.1f}, p95={stats[0][1]:4.1f}  OK")

    build_preview(helpdesk_bases[0], dept_base0s)
    print("Wrote preview:", HERE / "preview.png")


if __name__ == "__main__":
    main()
