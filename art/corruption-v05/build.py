"""Build corrupted sprite variants (c1 subtle, c2 elder, c3 fully eldritch)
for the 5 new Theme B ordinary enemies and 3 new Theme B bosses.

Reads existing 4-frame strips from WORK/<name>.png.
Writes into WORK/out/:
  <name>-c1.png, <name>-c2.png, <name>-c3.png (5 ordinary enemies)
  <name>-c3.png (3 bosses)
  preview-c1.png, preview-c2.png, preview-c3.png (4x side-by-side frame 0 on #3B4558)

Run:
  /home/agent/wordsworth/.venv/bin/python build.py
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image

WORK_DIR = Path(__file__).resolve().parent
SRC_DIR = WORK_DIR
OUT_DIR = WORK_DIR / "out"

FRAMES = 4

# --- Strict pixel-art palette (2-3 discrete shades per colour, no AA, no gradients, no #FF2E88 or #FF9F1C) ---
INK = (20, 18, 28)

TEAL_LO = (24, 152, 138)
TEAL = (45, 226, 196)
TEAL_HI = (190, 255, 240)

VOID_DEEP = (30, 18, 58)
VOID_MID = (58, 36, 102)     # #3A2466
VOID_HI = (107, 63, 216)     # #6B3FD8
STAR = (244, 248, 255)

# Tentacle 3-shade ramps: (hi, mid, dark)
TENT_C1 = ((134, 168, 160), (90, 124, 120), (54, 78, 80))
TENT_C2 = ((146, 206, 184), (86, 148, 134), (46, 90, 88))
TENT_C3 = ((114, 196, 182), (58, 124, 128), (34, 68, 82))
TENT_VOID = ((138, 106, 216), (76, 52, 144), (42, 26, 86))

# Sea-green c2 skin 3-shade ramp: (hi, mid, dark)
SKIN_C2_HI = (190, 224, 202)
SKIN_C2_MID = (146, 192, 170)
SKIN_C2_DARK = (96, 140, 126)
SPOT_C2 = (60, 100, 90)

# Ear gill-fin & dorsal fin ramps: (hi, mid, dark)
FIN_C2 = ((162, 222, 200), (92, 156, 142), (48, 92, 90))
DORSAL_C3 = ((132, 210, 194), (62, 122, 134), (44, 36, 94))

# Barnacle cluster: (shell_hi, shell_mid, dark_pore)
BARNACLE = ((218, 224, 200), (148, 160, 142), (46, 52, 66))

PREVIEW_BG = (59, 69, 88, 255)  # #3B4558

ORDINARY = [
    "de-moderator",
    "de-marketeer",
    "de-postbode",
    "de-programmeur",
    "de-loodgieter",
]
BOSSES = [
    "boss-ceo",
    "boss-cfo",
    "boss-cto",
]


# --- Canvas helpers ---

def load_frames(name: str) -> tuple[list[np.ndarray], int, int]:
    im = Image.open(SRC_DIR / f"{name}.png").convert("RGBA")
    arr = np.asarray(im)
    fw = im.width // FRAMES
    h = im.height
    frames = [arr[:, k * fw:(k + 1) * fw].copy() for k in range(FRAMES)]
    return frames, fw, h


def pad_frame(frame: np.ndarray, pad_x: int, pad_top: int, fix_f2_wrap: bool = False,
              f0_ref: np.ndarray | None = None) -> np.ndarray:
    """Pad left/right symmetrically by pad_x and top by pad_top. Bottom stays flush."""
    h, w, _ = frame.shape
    out = np.zeros((h + pad_top, w + 2 * pad_x, 4), dtype=np.uint8)
    out[pad_top:, pad_x:pad_x + w] = frame
    if fix_f2_wrap and pad_top >= 1 and f0_ref is not None:
        # Source walk_frames wrapped row 0 of frame 2 to row h-1; restore it cleanly to pad_top-1.
        bot_f2 = frame[-1, :, 3] == 255
        bot_f0 = f0_ref[-1, :, 3] == 255
        wrapped = bot_f2 & ~bot_f0
        if wrapped.any():
            out[pad_top - 1, pad_x:pad_x + w][wrapped] = frame[-1][wrapped]
            out[pad_top + h - 1, pad_x:pad_x + w][wrapped] = f0_ref[-1][wrapped]
    return out


def is_teal_px(rgb: np.ndarray) -> np.ndarray:
    r = rgb[..., 0].astype(int)
    g = rgb[..., 1].astype(int)
    b = rgb[..., 2].astype(int)
    return (g > 150) & (b > 130) & (r < 155) & (g - r > 50)


def is_skin_px(rgb: np.ndarray, pale: bool = False, relaxed: bool = False) -> np.ndarray:
    """Detect warm peach/tan human skin tones, excluding dark ink/hair, teal eyes, and whites."""
    r = rgb[..., 0].astype(int)
    g = rgb[..., 1].astype(int)
    b = rgb[..., 2].astype(int)
    not_white = ~((r > 234) & (g > 234) & (b > 228))
    if pale:
        return (
            (r >= 132) & (g >= 98) & (b >= 76)
            & (r > g + 10) & (g >= b + 4)
            & (r - b >= 26) & (r - b <= 130)
            & not_white
        )
    if relaxed:
        return (
            (r >= 112) & (g >= 62) & (b >= 45)
            & (r > g + 20) & (r > b + 35)
            & (g >= b - 14) & (r - b <= 155)
            & not_white
        )
    return (
        (r >= 152) & (g >= 90) & (b >= 62)
        & (r > g + 22) & (g >= b - 10)
        & (r - b >= 42) & (r - b <= 155)
        & not_white
    )


def in_boxes(h: int, w: int, boxes: list[tuple[int, int, int, int]], ox: int, oy: int) -> np.ndarray:
    m = np.zeros((h, w), dtype=bool)
    for x0, y0, x1, y1 in boxes:
        xa = max(0, x0 + ox)
        xb = min(w, x1 + ox)
        ya = max(0, y0 + oy)
        yb = min(h, y1 + oy)
        if xa < xb and ya < yb:
            m[ya:yb, xa:xb] = True
    return m


# --- Skin & surface transforms ---

def apply_skin_c1(arr: np.ndarray, boxes: list[tuple[int, int, int, int]],
                  ox: int, oy: int, pale: bool = False, relaxed: bool = False) -> None:
    """Subtle grey-green pallor on skin pixels only, keeping discrete palette feel."""
    h, w, _ = arr.shape
    mask = (arr[..., 3] == 255) & in_boxes(h, w, boxes, ox, oy) & is_skin_px(arr[..., :3], pale=pale, relaxed=relaxed)
    if not mask.any():
        return
    rgb = arr[..., :3].astype(float)
    target = np.array([148.0, 192.0, 170.0]) if pale else np.array([156.0, 190.0, 170.0])
    blend = 0.34 if pale else 0.28
    lum = rgb[mask].mean(axis=1)
    shifted = rgb[mask] * (1.0 - blend) + target * blend
    cool = np.where(lum[:, None] < 155, shifted * np.array([0.94, 1.0, 0.98]), shifted)
    arr[mask, :3] = np.clip(np.round(cool), 0, 255).astype(np.uint8)


def apply_skin_c2(arr: np.ndarray, boxes: list[tuple[int, int, int, int]],
                  ox: int, oy: int, spots: list[tuple[int, int]],
                  pale: bool = False, relaxed: bool = False) -> None:
    """Pale sea-green 3-shade marine skin + crisp darker spots."""
    h, w, _ = arr.shape
    mask = (arr[..., 3] == 255) & in_boxes(h, w, boxes, ox, oy) & is_skin_px(arr[..., :3], pale=pale, relaxed=relaxed)
    if mask.any():
        rgb = arr[..., :3].astype(float)
        lum = rgb[..., 0] * 0.35 + rgb[..., 1] * 0.45 + rgb[..., 2] * 0.20
        hi = mask & (lum >= 198)
        mid = mask & (lum >= 146) & (lum < 198)
        dark = mask & (lum < 146)
        arr[hi, :3] = SKIN_C2_HI
        arr[mid, :3] = SKIN_C2_MID
        arr[dark, :3] = SKIN_C2_DARK
    for sx, sy in spots:
        px, py = sx + ox, sy + oy
        if 0 <= py < h and 0 <= px < w and arr[py, px, 3] == 255:
            if not is_teal_px(arr[py:py + 1, px:px + 1, :3])[0, 0]:
                arr[py, px, :3] = SPOT_C2


def brighten_existing_teal(arr: np.ndarray, head_box: tuple[int, int, int, int], ox: int, oy: int) -> None:
    """Make existing possessed teal eyes crisper/brighter for c1+."""
    h, w, _ = arr.shape
    mask = (arr[..., 3] == 255) & in_boxes(h, w, [head_box], ox, oy) & is_teal_px(arr[..., :3])
    if not mask.any():
        return
    ys, xs = np.where(mask)
    for y, x in zip(ys, xs):
        g = int(arr[y, x, 1])
        if g < 242:
            arr[y, x, :3] = TEAL_HI if (y > 0 and not mask[y - 1, x]) else TEAL


# --- Pixel-art overlay layer (auto top-left lighting & #14121C outline) ---

class PixelLayer:
    """Draws crisp pixel-art shapes with automatic top-left lighting and 1px ink outline."""

    def __init__(self, h: int, w: int):
        self.h = h
        self.w = w
        self.rgba = np.zeros((h, w, 4), dtype=np.uint8)
        self.body = np.zeros((h, w), dtype=bool)
        self.outline_mode = np.zeros((h, w), dtype=np.uint8)  # 1 = 4-conn, 2 = 8-conn

    def set_px(self, x: int, y: int, col: tuple[int, int, int], outline: int = 1) -> None:
        if 0 <= y < self.h and 0 <= x < self.w:
            self.rgba[y, x, :3] = col
            self.rgba[y, x, 3] = 255
            self.body[y, x] = True
            self.outline_mode[y, x] = max(self.outline_mode[y, x], outline)

    def draw_shaded_blob(self, pixels: set[tuple[int, int]],
                         ramp: tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]],
                         outline: int = 1, suckers: list[tuple[int, int]] | None = None) -> None:
        """Shade a connected set of pixels using top-left lighting (3 discrete shades)."""
        hi, mid, dark = ramp
        sucker_set = set(suckers or [])
        for x, y in pixels:
            if not (0 <= y < self.h and 0 <= x < self.w):
                continue
            tl_exposed = ((x - 1, y) not in pixels) or ((x, y - 1) not in pixels)
            br_exposed = ((x + 1, y) not in pixels) and ((x, y + 1) not in pixels)
            if (x, y) in sucker_set:
                col = (184, 228, 214)
            elif tl_exposed and not br_exposed:
                col = hi
            elif br_exposed and not tl_exposed:
                col = dark
            elif tl_exposed and br_exposed:
                col = hi if (x + y) % 2 == 0 else mid
            else:
                col = mid
            self.set_px(x, y, col, outline=outline)

    def draw_tentacle(self, pts: list[tuple[float, float]], widths: list[float],
                      ramp: tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]],
                      frame: int, wiggle: tuple[float, float] = (1.0, 0.0), phase: int = 0,
                      outline: int = 1, add_suckers: bool = False) -> None:
        """Draw a tapered curling pixel-art tentacle with 4-frame wriggle animation (Bezier curve)."""
        f = (frame + phase) % 4
        wave_a = (0.0, 1.0, 0.0, -1.0)[f]
        wave_b = (0.0, 0.0, 1.0, 0.0)[f]
        wx, wy = wiggle
        px_w, py_w = -wy * 0.5, wx * 0.5

        anim_pts = []
        n = len(pts)
        for i, (x, y) in enumerate(pts):
            t = i / max(1, n - 1)
            if i == 0:
                anim_pts.append((x, y))
            elif i == n - 1:
                anim_pts.append((x + wx * wave_a + px_w * wave_b, y + wy * wave_a + py_w * wave_b))
            else:
                mw = (0.0, 0.55, 0.55, -0.55)[f]
                anim_pts.append((x + wx * mw * t, y + wy * mw * t))

        pixels: set[tuple[int, int]] = set()
        suckers: list[tuple[int, int]] = []
        total_steps = max(16, n * 12)
        for s in range(total_steps + 1):
            u = s / total_steps
            if n == 2:
                cx = anim_pts[0][0] * (1 - u) + anim_pts[1][0] * u
                cy = anim_pts[0][1] * (1 - u) + anim_pts[1][1] * u
                rad = widths[0] * (1 - u) + widths[1] * u
            elif n == 3:
                cx = (1 - u) ** 2 * anim_pts[0][0] + 2 * (1 - u) * u * anim_pts[1][0] + u ** 2 * anim_pts[2][0]
                cy = (1 - u) ** 2 * anim_pts[0][1] + 2 * (1 - u) * u * anim_pts[1][1] + u ** 2 * anim_pts[2][1]
                rad = (1 - u) ** 2 * widths[0] + 2 * (1 - u) * u * widths[1] + u ** 2 * widths[2]
            else:
                p0, p1, p2, p3 = anim_pts[0], anim_pts[1], anim_pts[2], anim_pts[3]
                om = 1.0 - u
                cx = om**3 * p0[0] + 3 * om**2 * u * p1[0] + 3 * om * u**2 * p2[0] + u**3 * p3[0]
                cy = om**3 * p0[1] + 3 * om**2 * u * p1[1] + 3 * om * u**2 * p2[1] + u**3 * p3[1]
                rad = om**3 * widths[0] + 3 * om**2 * u * widths[1] + 3 * om * u**2 * widths[2] + u**3 * widths[3]

            ix, iy = int(round(cx)), int(round(cy))
            if rad <= 0.62:
                pixels.add((ix, iy))
            else:
                r_int = int(math.ceil(rad))
                for dy in range(-r_int, r_int + 1):
                    for dx in range(-r_int, r_int + 1):
                        if dx * dx + dy * dy <= rad * rad + 0.15:
                            pixels.add((ix + dx, iy + dy))
            if add_suckers and s in (total_steps // 3, (2 * total_steps) // 3) and rad >= 0.85:
                suckers.append((ix, iy + 1))

        self.draw_shaded_blob(pixels, ramp, outline=outline, suckers=suckers)

    def draw_ear_fin(self, cx: int, cy: int, side: int, scale: int = 1, ramp=FIN_C2) -> None:
        """Draw aquatic gill-frill ear fin. side=-1 for left ear, +1 for right ear."""
        pixels: set[tuple[int, int]] = set()
        if scale == 1:
            offsets = [
                (side * 1, -2), (side * 2, -2), (side * 3, -3),
                (side * 1, -1), (side * 2, -1), (side * 3, -1),
                (side * 1, 0),  (side * 2, 0),  (side * 3, 0),
                (side * 1, 1),  (side * 2, 1),  (side * 3, 2),
                (side * 1, 2),
            ]
        else:
            offsets = [
                (side * 1, -3), (side * 2, -3), (side * 3, -4),
                (side * 1, -2), (side * 2, -2), (side * 3, -2),
                (side * 1, -1), (side * 2, -1), (side * 3, -1), (side * 4, -1),
                (side * 1, 0),  (side * 2, 0),  (side * 3, 0),
                (side * 1, 1),  (side * 2, 1),  (side * 3, 1),  (side * 4, 2),
                (side * 1, 2),  (side * 2, 2),
            ]
        for dx, dy in offsets:
            pixels.add((cx + dx, cy + dy))
        self.draw_shaded_blob(pixels, ramp, outline=1)

    def draw_dorsal_fin(self, anchor_x: int, anchor_y: int, direction: str = "ul",
                        size: int = 1, ramp=DORSAL_C3) -> None:
        """Draw swept aquatic dorsal fin/spines peeking behind back/top."""
        pixels: set[tuple[int, int]] = set()
        if direction == "ul":
            if size == 1:
                pts = [
                    (0, -1), (-1, -2), (-2, -3), (-3, -4),
                    (0, 0), (-1, -1), (-2, -2), (-3, -2),
                    (0, 1), (-1, 0), (-2, -1), (-3, -1), (-4, -1),
                    (-1, 1), (-2, 1), (-3, 0),
                    (-1, 2), (-2, 2), (-3, 2), (-4, 2),
                    (-1, 3), (-2, 3),
                ]
            else:
                pts = [
                    (0, -2), (-1, -3), (-2, -4), (-3, -5), (-4, -6),
                    (0, -1), (-1, -2), (-2, -3), (-3, -3), (-4, -4),
                    (0, 0), (-1, -1), (-2, -2), (-3, -2), (-4, -2), (-5, -2), (-6, -2),
                    (0, 1), (-1, 0), (-2, -1), (-3, -1), (-4, -1), (-5, -1),
                    (0, 2), (-1, 1), (-2, 0), (-3, 0), (-4, 0),
                    (0, 3), (-1, 2), (-2, 1), (-3, 1), (-4, 1), (-5, 1),
                    (-1, 3), (-2, 2), (-3, 2), (-4, 2),
                    (-1, 4), (-2, 3), (-3, 3), (-4, 4),
                    (-1, 5), (-2, 4),
                ]
        elif direction == "ur":
            if size == 1:
                pts = [
                    (0, -1), (1, -2), (2, -3), (3, -4),
                    (0, 0), (1, -1), (2, -2), (3, -2),
                    (0, 1), (1, 0), (2, -1), (3, -1), (4, -1),
                    (1, 1), (2, 1), (3, 0),
                    (1, 2), (2, 2), (3, 2), (4, 2),
                    (1, 3), (2, 3),
                ]
            else:
                pts = [
                    (0, -2), (1, -3), (2, -4), (3, -5), (4, -6),
                    (0, -1), (1, -2), (2, -3), (3, -3), (4, -4),
                    (0, 0), (1, -1), (2, -2), (3, -2), (4, -2), (5, -2), (6, -2),
                    (0, 1), (1, 0), (2, -1), (3, -1), (4, -1), (5, -1),
                    (0, 2), (1, 1), (2, 0), (3, 0), (4, 0),
                    (0, 3), (1, 2), (2, 1), (3, 1), (4, 1), (5, 1),
                    (1, 3), (2, 2), (3, 2), (4, 2),
                    (1, 4), (2, 3), (3, 3), (4, 4),
                ]
        else:  # "top"
            if size == 1:
                pts = [
                    (-3, 0), (-3, -1), (-4, -2), (-4, -3),
                    (-2, 0), (-2, -1), (-2, -2),
                    (-1, 0), (-1, -1), (-1, -2), (-1, -3), (-1, -4),
                    (0, 0), (0, -1), (0, -2), (0, -3),
                    (1, 0), (1, -1), (1, -2), (2, -3),
                    (2, 0), (2, -1),
                    (3, 0), (3, -1), (4, -2),
                ]
            else:
                pts = [
                    (-5, 0), (-5, -1), (-6, -2), (-6, -3), (-7, -4),
                    (-4, 0), (-4, -1), (-4, -2), (-5, -2),
                    (-3, 0), (-3, -1), (-3, -2), (-3, -3), (-3, -4), (-4, -5),
                    (-2, 0), (-2, -1), (-2, -2), (-2, -3),
                    (-1, 0), (-1, -1), (-1, -2),
                    (0, 0), (0, -1), (0, -2), (0, -3), (0, -4), (0, -5), (-1, -6),
                    (1, 0), (1, -1), (1, -2), (1, -3),
                    (2, 0), (2, -1), (2, -2),
                    (3, 0), (3, -1), (3, -2), (3, -3), (4, -4),
                    (4, 0), (4, -1), (4, -2),
                    (5, 0), (5, -1), (6, -2), (6, -3),
                ]
        for dx, dy in pts:
            pixels.add((anchor_x + dx, anchor_y + dy))
        self.draw_shaded_blob(pixels, ramp, outline=1)

    def render(self) -> np.ndarray:
        """Return RGBA image with crisp #14121C outline around all drawn body pixels."""
        out = np.zeros((self.h, self.w, 4), dtype=np.uint8)
        if not self.body.any():
            return out
        ring = np.zeros((self.h, self.w), dtype=bool)
        b4 = self.outline_mode >= 1
        b8 = self.outline_mode >= 2
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ys = slice(max(0, dy), self.h + min(0, dy))
            xs = slice(max(0, dx), self.w + min(0, dx))
            sy = slice(max(0, -dy), self.h + min(0, -dy))
            sx = slice(max(0, -dx), self.w + min(0, -dx))
            ring[ys, xs] |= b4[sy, sx]
        if b8.any():
            for dy, dx in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                ys = slice(max(0, dy), self.h + min(0, dy))
                xs = slice(max(0, dx), self.w + min(0, dx))
                sy = slice(max(0, -dy), self.h + min(0, -dy))
                sx = slice(max(0, -dx), self.w + min(0, -dx))
                ring[ys, xs] |= b8[sy, sx]
        ring &= ~self.body
        out[ring] = INK + (255,)
        out[self.body] = self.rgba[self.body]
        return out


def alpha_over(dst: np.ndarray, src: np.ndarray) -> np.ndarray:
    out = dst.copy()
    sa = src[..., 3]
    opaque = sa == 255
    out[opaque] = src[opaque]
    semi = (sa > 0) & (sa < 255) & (dst[..., 3] == 0)
    out[semi] = src[semi]
    return out


def alpha_under(dst: np.ndarray, behind: np.ndarray) -> np.ndarray:
    out = dst.copy()
    solid_dst = dst[..., 3] == 255
    has_behind = behind[..., 3] == 255
    place = has_behind & ~solid_dst
    out[place] = behind[place]
    return out


# --- Direct pixel detail drawers ---

def draw_eye(arr: np.ndarray, x: int, y: int, kind: str = "small", dark_ring: bool = True) -> None:
    """Draw a crisp glowing teal eye: 'glint', 'dot', 'small' (2x1), 'med' (2x2), 'big' (3x2)."""
    h, w, _ = arr.shape

    def put(px: int, py: int, col: tuple[int, int, int]) -> None:
        if 0 <= py < h and 0 <= px < w:
            arr[py, px, :3] = col
            arr[py, px, 3] = 255

    if kind == "glint":
        if dark_ring:
            put(x, y - 1, (54, 68, 72))
        put(x, y, TEAL_HI)
    elif kind == "dot":
        if dark_ring:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 <= y + dy < h and 0 <= x + dx < w and arr[y + dy, x + dx, 3] == 255:
                    if not is_teal_px(arr[y + dy:y + dy + 1, x + dx:x + dx + 1, :3])[0, 0]:
                        put(x + dx, y + dy, INK)
        put(x, y, TEAL_HI)
    elif kind == "small":
        if dark_ring:
            for dx in (0, 1):
                put(x + dx, y - 1, INK)
        put(x, y, TEAL_HI)
        put(x + 1, y, TEAL)
    elif kind == "med":
        if dark_ring:
            for dx in (-1, 0, 1, 2):
                for dy in (-1, 0, 1, 2):
                    if (dx in (0, 1) and dy in (0, 1)) or (dx in (-1, 2) and dy in (-1, 2)):
                        continue
                    px, py = x + dx, y + dy
                    if 0 <= py < h and 0 <= px < w and arr[py, px, 3] == 255:
                        if not is_teal_px(arr[py:py + 1, px:px + 1, :3])[0, 0]:
                            put(px, py, VOID_DEEP)
        put(x, y, TEAL_HI)
        put(x + 1, y, TEAL)
        put(x, y + 1, TEAL)
        put(x + 1, y + 1, TEAL_LO)
    elif kind == "big":
        if dark_ring:
            for dx in range(-1, 4):
                for dy in range(-1, 3):
                    if 0 <= dx <= 2 and 0 <= dy <= 1:
                        continue
                    px, py = x + dx, y + dy
                    if 0 <= py < h and 0 <= px < w and arr[py, px, 3] == 255:
                        if not is_teal_px(arr[py:py + 1, px:px + 1, :3])[0, 0]:
                            put(px, py, VOID_DEEP)
        put(x, y, TEAL_HI)
        put(x + 1, y, TEAL_HI)
        put(x + 2, y, TEAL)
        put(x, y + 1, TEAL)
        put(x + 1, y + 1, TEAL)
        put(x + 2, y + 1, TEAL_LO)


def draw_barnacle(arr: np.ndarray, x: int, y: int) -> None:
    """Draw a tiny 2x2 crisp barnacle cluster on existing opaque clothes pixels."""
    h, w, _ = arr.shape
    coords = [(x, y, BARNACLE[0]), (x + 1, y, BARNACLE[1]),
              (x, y + 1, BARNACLE[1]), (x + 1, y + 1, BARNACLE[2])]
    for px, py, col in coords:
        if 0 <= py < h and 0 <= px < w and arr[py, px, 3] == 255:
            if tuple(arr[py, px, :3]) != INK:
                arr[py, px, :3] = col


def draw_void_patch(arr: np.ndarray, cx: int, cy: int, rx: float, ry: float,
                    stars: list[tuple[int, int]] | None = None,
                    teal_rim: bool = True, seed: int = 0) -> None:
    """Break a dark void-violet (#3A2466, #6B3FD8) starry patch through existing opaque clothes."""
    h, w, _ = arr.shape
    patch: set[tuple[int, int]] = set()
    x0, x1 = int(math.floor(cx - rx - 1)), int(math.ceil(cx + rx + 1))
    y0, y1 = int(math.floor(cy - ry - 1)), int(math.ceil(cy + ry + 1))
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            if arr[y, x, 3] != 255:
                continue
            if tuple(arr[y, x, :3]) == INK:
                continue
            dx = (x - cx) / max(0.5, rx)
            dy = (y - cy) / max(0.5, ry)
            wob = 0.16 * math.sin((x + seed) * 1.7) * math.cos((y - seed) * 1.5)
            if dx * dx + dy * dy <= 1.0 + wob:
                patch.add((x, y))

    if not patch:
        return

    for x, y in patch:
        tl = ((x - 1, y) not in patch) or ((x, y - 1) not in patch)
        br = ((x + 1, y) not in patch) or ((x, y + 1) not in patch)
        if tl and not br:
            arr[y, x, :3] = VOID_HI
        elif br and not tl:
            arr[y, x, :3] = VOID_DEEP
        else:
            v = (x * 7 + y * 13 + seed) % 7
            arr[y, x, :3] = VOID_HI if v == 0 else (VOID_DEEP if v in (4, 5) else VOID_MID)

    if teal_rim:
        rim_pts = sorted([(x, y) for (x, y) in patch if (x - 1, y) not in patch or (x, y - 1) not in patch])
        for i, (x, y) in enumerate(rim_pts):
            if i % 3 == 0:
                arr[y, x, :3] = TEAL

    if stars is None:
        stars = [(cx, cy)]
    for sx, sy in stars:
        if (sx, sy) in patch:
            arr[sy, sx, :3] = STAR


def draw_glow_seam(arr: np.ndarray, pts: list[tuple[int, int]], ox: int, oy: int) -> None:
    """Draw a crisp 1px glowing teal seam on existing opaque pixels."""
    h, w, _ = arr.shape
    for i, (x, y) in enumerate(pts):
        px, py = x + ox, y + oy
        if 0 <= py < h and 0 <= px < w and arr[py, px, 3] == 255:
            arr[py, px, :3] = TEAL_HI if i % 4 == 0 else TEAL


def transform_head_c3(arr: np.ndarray, head_box: tuple[int, int, int, int],
                      ox: int, oy: int, eyes: list[tuple[int, int, str]],
                      pale: bool = False) -> None:
    """Turn a humanoid face into a dark cosmic void-violet eldritch cluster of many teal eyes.
    Preserves hair/hats/beanies/visors/headsets outside the face box so the role remains unmistakable."""
    h, w, _ = arr.shape
    x0, y0, x1, y1 = head_box
    xa, xb = max(0, x0 + ox), min(w, x1 + ox)
    ya, yb = max(0, y0 + oy), min(h, y1 + oy)

    face_pixels: set[tuple[int, int]] = set()
    cx = (xa + xb - 1) / 2.0
    cy = (ya + yb - 1) / 2.0
    rx = max(2.0, (xb - xa) / 2.0)
    ry = max(2.0, (yb - ya) / 2.0)
    for y in range(ya, yb):
        for x in range(xa, xb):
            if arr[y, x, 3] != 255:
                continue
            if tuple(arr[y, x, :3]) == INK:
                continue
            dx = (x - cx) / rx
            dy = (y - cy) / ry
            is_sk = bool(is_skin_px(arr[y:y + 1, x:x + 1, :3], pale=pale, relaxed=True)[0, 0])
            in_ellipse = (dx * dx + dy * dy) <= 1.05
            if is_sk or in_ellipse:
                face_pixels.add((x, y))

    for x, y in face_pixels:
        tl = ((x - 1, y) not in face_pixels) or ((x, y - 1) not in face_pixels)
        br = ((x + 1, y) not in face_pixels) or ((x, y + 1) not in face_pixels)
        if tl and not br:
            arr[y, x, :3] = VOID_HI
        elif br:
            arr[y, x, :3] = VOID_DEEP
        else:
            arr[y, x, :3] = VOID_MID if (x + y) % 3 != 0 else VOID_DEEP

    star_candidates = [(int(cx - rx * 0.45), int(cy - ry * 0.45)),
                       (int(cx + rx * 0.45), int(cy + ry * 0.25))]
    for sx, sy in star_candidates:
        if (sx, sy) in face_pixels:
            arr[sy, sx, :3] = STAR

    for ex, ey, ekind in eyes:
        draw_eye(arr, ex + ox, ey + oy, kind=ekind, dark_ring=True)


# --- Per-character anatomical specs (frame 0 pixel coordinates) ---

SPECS = {
    # 1. de-moderator (28x44): purple hoodie, headset over left ear, rubber gavel
    "de-moderator": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (9, 7, 21, 18),
        "skin_boxes": [(9, 7, 21, 18), (5, 27, 10, 31)],
        "c1": {
            "eye": (15, 8, "glint"),
            # Tiny 3px tentacle tip peeking from right hoodie cuff (keeps gavel & right item clear)
            "tentacle": ([(23, 29), (25, 30), (26, 32)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(11, 9), (17, 9), (14, 15)],
            "eyes": [(15, 8, "small"), (12, 14, "dot")],
            "ears": [(4, 12, -1), (20, 12, 1)],
            "tentacles": [
                # Short curling tentacle whiskers at chin/collar
                ([(12, 16), (10, 17), (10, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(15, 16), (15, 18), (16, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                ([(18, 16), (20, 17), (20, 19)], [0.75, 0.55, 0.4], (0.0, 1.0)),
                # Tentacle curling from right hoodie cuff
                ([(23, 29), (25, 30), (26, 32), (24, 34)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
            ],
            "barnacles": [(8, 22), (18, 22), (10, 25)],
        },
        "c3": {
            # Keep purple headset (x=4..9) and messy dark hair intact!
            "face_box": (10, 7, 20, 17),
            "eyes": [
                (11, 11, "med"), (17, 11, "med"),
                (15, 8, "small"), (11, 8, "dot"), (18, 8, "dot"),
                (14, 14, "small"), (17, 15, "dot"),
            ],
            "dorsal": [(4, 18, "ul", 1)],
            "behind_tentacles": [
                ([(5, 12), (2, 13), (0, 16), (2, 19)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(20, 10), (23, 11), (25, 14), (23, 17)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Cephalopod beard over purple hoodie chest (stops cleanly above rubber gavel!)
                ([(12, 16), (10, 19), (9, 21), (11, 22)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(15, 16), (14, 19), (16, 21), (15, 23)], [1.05, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(18, 16), (20, 18), (21, 20), (19, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long tentacles replacing hands while keeping gavel (x=10..15, y=27..33) & badge clear!
                ([(6, 29), (2, 30), (-1, 33), (1, 36)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(23, 28), (27, 27), (30, 30), (28, 33)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                (15, 24, 3.0, 3.0, [(14, 23), (16, 25), (15, 22)]),
                (8, 24, 2.2, 2.4, [(8, 24)]),
            ],
            "seams": [
                [(11, 19), (11, 22), (11, 25)],
                [(18, 19), (18, 22), (18, 25)],
            ],
        },
    },

    # 2. de-marketeer (29x44): lime turtleneck, round glasses, white foam board, small red megaphone
    "de-marketeer": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (7, 6, 21, 17),
        # Tight skin boxes: face + left hand on foam board (avoids brown belt & red/orange megaphone!)
        "skin_boxes": [(7, 6, 21, 17), (6, 27, 10, 31)],
        "c1": {
            "eye": (15, 8, "glint"),
            # Tiny tentacle tip from collar/left cuff under foam board
            "tentacle": ([(7, 30), (5, 31), (4, 33)], [0.65, 0.55, 0.4], (-1.0, 0.0)),
        },
        "c2": {
            "spots": [(11, 7), (12, 14), (19, 13)],
            "eyes": [(14, 7, "small"), (10, 13, "dot")],
            "ears": [(6, 11, -1), (20, 11, 1)],
            "tentacles": [
                # Short chin tendrils (keep lime turtleneck collar clear)
                ([(13, 16), (11, 18), (11, 20)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(16, 16), (18, 18), (18, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                # Tentacle curling from left cuff under foam board + small tendril by right sleeve
                ([(7, 30), (4, 31), (3, 33), (5, 35)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(22, 26), (25, 25), (27, 27)], [0.8, 0.6, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(10, 20), (17, 20), (16, 26)],
        },
        "c3": {
            # Keep voluminous brown hair, lime turtleneck, white foam board (x=2..14), red megaphone (x=21..26)!
            "face_box": (9, 7, 21, 17),
            "eyes": [
                (11, 10, "med"), (17, 10, "med"),
                (14, 7, "small"), (10, 8, "dot"), (19, 8, "dot"),
                (14, 14, "small"), (11, 14, "dot"), (18, 14, "dot"),
            ],
            "dorsal": [(4, 17, "ul", 1)],
            "behind_tentacles": [
                ([(5, 11), (2, 12), (0, 15), (2, 18)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(22, 10), (25, 11), (27, 14), (25, 17)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Eldritch chin tendrils over upper turtleneck
                ([(12, 16), (10, 19), (9, 21), (11, 23)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(15, 16), (15, 19), (17, 22), (15, 24)], [1.05, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(18, 16), (20, 18), (21, 20), (19, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long tentacles replacing hands, curving cleanly around foam board and megaphone!
                ([(7, 30), (3, 32), (0, 35), (2, 38)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(22, 26), (26, 24), (29, 26), (28, 30)], [1.15, 0.85, 0.6, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                (17, 22, 2.8, 3.0, [(16, 21), (18, 23)]),
                (15, 31, 2.6, 2.6, [(15, 31)]),
            ],
            "seams": [
                [(10, 19), (13, 19), (16, 19), (19, 19)],
                [(14, 25), (17, 25), (20, 25)],
            ],
        },
    },

    # 3. de-postbode (28x44): cap, light-blue shirt, satchel, stack of parcels, shorts
    "de-postbode": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (7, 8, 19, 18),
        # Tight skin boxes: face/neck, left forearm/hand, bare shins (AVOIDS cardboard parcels at x=15..24!)
        "skin_boxes": [(7, 8, 19, 19), (7, 23, 15, 28), (7, 33, 19, 36)],
        "c1": {
            "eye": (14, 9, "glint"),
            # Tiny tentacle tip peeking from left light-blue shirt sleeve cuff
            "tentacle": ([(8, 22), (5, 22), (4, 24)], [0.65, 0.55, 0.4], (-1.0, 0.0)),
        },
        "c2": {
            "spots": [(11, 9), (16, 10), (14, 15)],
            "eyes": [(14, 9, "small"), (11, 14, "dot")],
            "ears": [(6, 11, -1), (18, 10, 1)],
            "tentacles": [
                # Short chin tendrils
                ([(12, 16), (10, 18), (10, 20)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(15, 16), (16, 18), (17, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                # Tentacle curling out from light-blue sleeve cuff over satchel
                ([(8, 22), (4, 21), (2, 23), (4, 25)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "barnacles": [(9, 19), (12, 20), (14, 30)],
        },
        "c3": {
            # Keep mail cap (y=1..7), satchel (x=2..11, y=24..33), and parcel stack (x=15..24, y=14..28) clear!
            "face_box": (9, 8, 19, 17),
            "eyes": [
                (11, 11, "med"), (16, 11, "med"),
                (14, 8, "small"), (10, 9, "dot"), (17, 9, "dot"),
                (13, 14, "small"), (16, 14, "dot"),
            ],
            "dorsal": [(5, 16, "ul", 1)],
            "behind_tentacles": [
                ([(6, 10), (3, 11), (1, 14), (3, 17)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(19, 9), (22, 10), (25, 12), (24, 14)], [0.9, 0.7, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Hanging cephalopod beard (compact on right so parcel stack stays unmistakable!)
                ([(11, 16), (9, 19), (8, 22), (10, 24)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(14, 16), (13, 19), (14, 22), (13, 24)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                # Long curling tentacles replacing left arm & emerging beneath parcels
                ([(8, 23), (3, 21), (0, 23), (-2, 27)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(22, 28), (26, 29), (29, 32), (27, 35)], [1.15, 0.85, 0.6, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                (10, 20, 2.8, 2.8, [(10, 19), (11, 21)]),
                (15, 30, 2.6, 2.4, [(15, 30)]),
            ],
            "seams": [
                [(8, 18), (11, 18), (14, 18)],
                [(12, 29), (15, 29), (18, 29)],
            ],
        },
    },

    # 4. de-programmeur (26x44): grey ponytail & beard, flannel shirt, mechanical keyboard held like guitar
    "de-programmeur": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (6, 5, 19, 15),
        "skin_boxes": [(6, 5, 19, 15), (5, 25, 10, 29), (19, 21, 23, 25)],
        "c1": {
            "eye": (14, 7, "glint"),
            # Tiny tentacle tip peeking from right flannel sleeve cuff near keyboard neck
            "tentacle": ([(22, 23), (24, 23), (25, 25)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(10, 7), (16, 7), (11, 12)],
            "eyes": [(14, 7, "small"), (10, 8, "dot")],
            "ears": [(4, 10, -1), (18, 10, 1)],
            "tentacles": [
                # Short tendrils threading out through his grey beard
                ([(11, 15), (9, 17), (9, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(15, 16), (16, 18), (17, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                # Tentacle curling from right cuff & left cuff around keyboard
                ([(22, 23), (25, 22), (26, 25), (24, 27)], [1.0, 0.8, 0.6, 0.4], (0.0, 1.0)),
                ([(5, 27), (2, 28), (1, 30)], [0.85, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "barnacles": [(13, 22), (18, 28), (9, 31)],
        },
        "c3": {
            # Preserve grey hair/ponytail (left x=3..7) and mechanical keyboard held diagonally across chest!
            "face_box": (8, 5, 19, 14),
            "eyes": [
                (11, 10, "med"), (16, 10, "med"),
                (14, 6, "small"), (10, 7, "dot"), (17, 7, "dot"),
                (13, 12, "small"), (9, 12, "dot"),
            ],
            "dorsal": [(3, 17, "ul", 1)],
            "behind_tentacles": [
                # Tentacle fronds spilling out from grey ponytail & right temple
                ([(4, 11), (1, 12), (-1, 15), (1, 18)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(19, 9), (22, 10), (24, 13), (22, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Cephalopod beard weaving down through his grey beard (stops cleanly above keyboard keys!)
                ([(10, 14), (8, 16), (8, 18), (10, 19)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(14, 14), (14, 16), (15, 18), (14, 20)], [1.0, 0.75, 0.55, 0.4], (-1.0, 0.0)),
                ([(17, 14), (19, 16), (20, 17), (18, 19)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long curling tentacles replacing hands on both sides of the guitar-held keyboard
                ([(5, 26), (1, 27), (-2, 30), (0, 34)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(22, 22), (26, 21), (29, 24), (27, 28)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                (15, 29, 3.0, 3.0, [(14, 28), (16, 30)]),
                (9, 31, 2.2, 2.4, [(9, 31)]),
            ],
            "seams": [
                [(12, 19), (15, 19), (18, 19)],
                [(17, 26), (17, 29), (17, 32)],
            ],
        },
    },

    # 5. de-loodgieter (26x45): grey beanie, beard, yellow hi-vis vest, olive trousers, plunger & wrench
    "de-loodgieter": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (8, 8, 20, 15),
        "skin_boxes": [(8, 8, 20, 15), (5, 28, 9, 32), (19, 28, 22, 31)],
        "c1": {
            "eye": (16, 9, "glint"),
            # Tiny tentacle tip peeking from right grey sleeve cuff
            "tentacle": ([(21, 29), (23, 30), (24, 32)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(11, 9), (18, 9), (13, 14)],
            "eyes": [(16, 8, "small"), (11, 13, "dot")],
            "ears": [(8, 10, -1), (19, 11, 1)],
            "tentacles": [
                # Short tendrils sprouting from dark brown beard
                ([(12, 16), (10, 18), (10, 20)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(16, 16), (17, 18), (18, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                # Curling tentacle from left cuff & small tip on right cuff (plunger stays clear!)
                ([(5, 29), (2, 30), (1, 32), (3, 34)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(21, 29), (24, 29), (25, 31)], [0.8, 0.6, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(8, 22), (15, 22), (11, 31)],
        },
        "c3": {
            # Keep grey beanie (y=1..7), plunger over left shoulder (x=2..8, y=12..17), and bright yellow hi-vis vest!
            "face_box": (10, 8, 20, 16),
            "eyes": [
                (12, 10, "med"), (17, 10, "med"),
                (15, 8, "small"), (11, 8, "dot"), (18, 8, "dot"),
                (14, 13, "small"), (11, 13, "dot"), (18, 13, "dot"),
            ],
            "dorsal": [(21, 17, "ur", 1)],
            "behind_tentacles": [
                # Behind right temple & behind grey beanie left edge (cleanly above plunger!)
                ([(7, 8), (3, 7), (0, 9), (1, 11)], [0.9, 0.7, 0.55, 0.4], (1.0, 0.0)),
                ([(20, 9), (23, 10), (25, 13), (23, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Tentacle beard cascading out from dark beard over upper vest collar
                ([(11, 15), (9, 18), (8, 21), (10, 23)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(15, 16), (14, 19), (16, 22), (14, 24)], [1.05, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(18, 15), (20, 18), (21, 20), (19, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long curling tentacles replacing hands
                ([(6, 29), (2, 30), (-1, 33), (1, 36)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(21, 29), (25, 29), (28, 32), (26, 36)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                (14, 24, 2.8, 2.8, [(13, 23), (15, 25)]),
                (14, 33, 3.0, 3.2, [(13, 32), (15, 34)]),
            ],
            "seams": [
                [(10, 21), (10, 24), (10, 27)],
                [(18, 21), (18, 24), (18, 27)],
                [(11, 26), (14, 26), (17, 26)],
            ],
        },
    },

    # --- 3 BOSSES (c3 ONLY) ---

    # 6. boss-ceo (42x66): silver-haired CEO in navy three-piece suit, raised fist, golf club
    "boss-ceo": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (7, 9, 29, 26),
        # Face, raised right fist (x=30..39, y=9..17), left hand on golf club grip (x=9..16, y=39..44)
        "skin_boxes": [(7, 9, 29, 26), (30, 9, 39, 17), (9, 39, 16, 44)],
        "c3": {
            # Preserve silver swept hair (y=0..10), raised suit sleeve, navy 3-piece suit, and golf club (x=3..12, y=45..62)!
            "face_box": (11, 10, 28, 25),
            "eyes": [
                (15, 16, "big"), (23, 16, "big"),
                (19, 12, "med"), (14, 12, "small"), (24, 12, "small"),
                (17, 20, "small"), (22, 20, "small"),
                (20, 23, "dot"), (13, 19, "dot"), (26, 19, "dot"),
            ],
            "dorsal": [(6, 25, "ul", 2)],
            "behind_tentacles": [
                # Sweeping eldritch fronds from behind silver temples
                ([(7, 13), (2, 14), (-2, 19), (1, 24)], [1.5, 1.15, 0.85, 0.5], (1.0, 0.0)),
                ([(28, 12), (32, 9), (37, 7), (40, 10)], [1.3, 1.0, 0.75, 0.45], (0.0, -1.0)),
            ],
            "front_tentacles": [
                # Dramatic cephalopod beard framing the golden tie
                ([(14, 23), (10, 28), (9, 34), (12, 38)], [1.6, 1.25, 0.85, 0.5], (1.0, 0.0)),
                ([(18, 24), (17, 29), (19, 34), (17, 38)], [1.45, 1.1, 0.75, 0.5], (-1.0, 0.0)),
                ([(23, 24), (25, 29), (27, 35), (24, 39)], [1.6, 1.25, 0.85, 0.5], (1.0, 0.0)),
                ([(26, 22), (30, 26), (31, 31), (28, 34)], [1.35, 1.0, 0.7, 0.5], (-1.0, 0.0)),
                # Massive tentacles replacing raised right fist & curling from left golf-club hand (club shaft stays clear!)
                ([(34, 13), (39, 11), (44, 15), (42, 20)], [1.75, 1.35, 0.95, 0.5], (0.0, 1.0)),
                ([(34, 16), (39, 18), (43, 23), (40, 27)], [1.5, 1.15, 0.8, 0.5], (0.0, -1.0)),
                ([(9, 41), (3, 40), (-2, 44), (1, 49)], [1.7, 1.3, 0.9, 0.5], (1.0, 0.0)),
            ],
            "void_patches": [
                (15, 36, 4.0, 5.2, [(14, 34), (16, 37)]),
                (26, 37, 3.8, 5.0, [(25, 35), (27, 39)]),
                (20, 44, 3.4, 3.8, [(20, 44), (21, 42)]),
            ],
            "seams": [
                [(16, 29), (17, 33), (17, 37), (17, 41)],
                [(24, 29), (24, 33), (24, 37), (24, 41)],
                [(15, 47), (19, 47), (23, 47), (27, 47)],
            ],
        },
    },

    # 7. boss-cfo (41x64): green visor, grey waistcoat, huge calculator on right, giant scissors
    "boss-cfo": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (11, 12, 31, 25),
        # Face + left hand gripping giant scissors (y=40..46 keeps brass scissor ring intact) + right fingertips on calculator
        "skin_boxes": [(11, 12, 31, 25), (8, 40, 17, 46), (35, 35, 38, 38)],
        "c3": {
            # Preserve green visor (y=5..11), grey waistcoat, giant scissors (y=42..52) & calculator (x=32..38)!
            "face_box": (14, 12, 30, 25),
            "eyes": [
                (17, 16, "big"), (25, 16, "big"),
                (22, 13, "med"), (16, 13, "small"), (27, 13, "dot"),
                (19, 20, "small"), (24, 20, "small"),
                (22, 23, "dot"), (15, 20, "dot"), (28, 20, "dot"),
            ],
            "dorsal": [(10, 24, "ul", 2)],
            "behind_tentacles": [
                # Tentacle-hair curling from beneath green visor/temples
                ([(11, 15), (6, 16), (2, 20), (5, 24)], [1.45, 1.1, 0.8, 0.5], (1.0, 0.0)),
                ([(31, 14), (36, 15), (40, 19), (37, 23)], [1.45, 1.1, 0.8, 0.5], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Cephalopod beard draping over white collar & top of grey waistcoat
                ([(16, 23), (13, 28), (12, 33), (15, 36)], [1.5, 1.15, 0.8, 0.5], (1.0, 0.0)),
                ([(21, 23), (20, 28), (22, 33), (20, 37)], [1.55, 1.15, 0.8, 0.5], (-1.0, 0.0)),
                ([(26, 23), (28, 27), (29, 32), (26, 35)], [1.45, 1.1, 0.75, 0.5], (1.0, 0.0)),
                # Long tentacles emerging from hands/wrists around giant scissors & calculator (keeping both props unmistakable!)
                ([(10, 42), (4, 41), (-1, 45), (1, 50)], [1.65, 1.25, 0.85, 0.5], (0.0, 1.0)),
                ([(35, 38), (40, 37), (44, 41), (42, 46)], [1.6, 1.2, 0.85, 0.5], (0.0, -1.0)),
                ([(13, 47), (8, 50), (4, 54), (7, 58)], [1.4, 1.05, 0.75, 0.45], (1.0, 0.0)),
            ],
            "void_patches": [
                (23, 36, 4.4, 5.0, [(22, 34), (25, 38)]),
                (14, 34, 2.8, 3.6, [(14, 34)]),
                (23, 44, 3.4, 3.2, [(23, 44)]),
            ],
            "seams": [
                [(18, 29), (18, 33), (18, 37), (18, 41)],
                [(29, 29), (29, 33), (29, 37), (29, 41)],
                [(19, 43), (23, 43), (27, 43)],
            ],
        },
    },

    # 8. boss-cto (41x64): blazer over hoodie, VR headset on forehead, small drone(s), tablet
    "boss-cto": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (12, 11, 31, 25),
        # Face (below VR headset y=4..10!), left hand (x=9..16, y=41..46), right hand on tablet (x=32..38, y=36..40)
        "skin_boxes": [(12, 11, 31, 25), (9, 41, 16, 46), (32, 36, 38, 40)],
        "c3": {
            # Preserve VR headset on forehead (y=4..10), drones (x=2..10 y=19..29 & x=29..39 y=19..29), and tablet (x=28..39 y=31..40)!
            "face_box": (15, 11, 30, 24),
            "eyes": [
                (18, 16, "big"), (25, 16, "med"),
                (22, 12, "med"), (17, 13, "small"), (27, 13, "dot"),
                (20, 19, "small"), (25, 19, "small"),
                (22, 22, "dot"), (16, 19, "dot"), (28, 19, "dot"),
            ],
            "dorsal": [(11, 24, "ul", 2)],
            "behind_tentacles": [
                # Tentacle fronds spilling behind temples/VR strap (cleanly above the left & right drones!)
                ([(12, 11), (7, 10), (3, 13), (5, 17)], [1.4, 1.05, 0.75, 0.5], (0.0, 1.0)),
                ([(31, 11), (36, 10), (40, 13), (38, 17)], [1.4, 1.05, 0.75, 0.5], (0.0, -1.0)),
            ],
            "front_tentacles": [
                # Cephalopod beard cascading over grey hoodie chest inside dark blazer
                ([(17, 22), (14, 27), (13, 32), (16, 36)], [1.5, 1.15, 0.8, 0.5], (1.0, 0.0)),
                ([(22, 23), (21, 28), (23, 33), (21, 37)], [1.55, 1.15, 0.8, 0.5], (-1.0, 0.0)),
                ([(26, 22), (28, 26), (29, 30), (26, 33)], [1.4, 1.05, 0.75, 0.5], (1.0, 0.0)),
                # Long curling tentacles replacing left hand & right tablet-holding hand (drone & tablet remain crisp!)
                ([(10, 43), (4, 43), (-1, 47), (2, 52)], [1.7, 1.3, 0.9, 0.5], (0.0, 1.0)),
                ([(11, 46), (6, 49), (3, 54), (6, 57)], [1.35, 1.0, 0.7, 0.45], (1.0, 0.0)),
                ([(35, 39), (40, 40), (44, 44), (41, 49)], [1.65, 1.25, 0.85, 0.5], (0.0, -1.0)),
            ],
            "void_patches": [
                (23, 36, 3.8, 5.2, [(22, 34), (24, 38)]),
                (14, 34, 3.0, 4.4, [(14, 33), (15, 36)]),
                (22, 44, 3.6, 3.4, [(21, 44), (24, 45)]),
            ],
            "seams": [
                [(19, 27), (19, 31), (19, 35), (19, 39)],
                [(25, 27), (25, 31), (25, 35), (25, 39)],
                [(15, 45), (19, 45), (23, 45), (27, 45)],
            ],
        },
    },
}


# --- Stage builders ---

def build_variant(name: str, stage: str) -> Image.Image:
    spec = SPECS[name]
    kind = spec["kind"]
    is_boss = kind.startswith("boss")
    pale = spec.get("pale_skin", False)
    relaxed = spec.get("relaxed_skin", False)

    frames, fw, h = load_frames(name)
    f0_ref = frames[0]

    # Padding per stage (strictly <= 6 px per side, <= 8 px at top, 0 at bottom!)
    if stage == "c1":
        pad_x, pad_top = 2, 1
    elif stage == "c2":
        pad_x, pad_top = 4, 3
    else:  # c3
        pad_x, pad_top = 6, (7 if is_boss else 5)

    out_w = fw + 2 * pad_x
    out_h = h + pad_top
    strip = Image.new("RGBA", (out_w * FRAMES, out_h), (0, 0, 0, 0))

    for k in range(FRAMES):
        bob = 1 if k == 2 else 0
        arr = pad_frame(frames[k], pad_x, pad_top, fix_f2_wrap=(k == 2), f0_ref=f0_ref)
        ox = pad_x
        oy = pad_top - bob  # Upper-body features move up 1px on frame 2 in lockstep with the character!

        behind = PixelLayer(out_h, out_w)
        front = PixelLayer(out_h, out_w)

        if stage == "c1":
            cfg = spec["c1"]
            apply_skin_c1(arr, spec["skin_boxes"], ox, oy, pale=pale, relaxed=relaxed)
            brighten_existing_teal(arr, spec["head_box"], ox, oy)
            ex, ey, ekind = cfg["eye"]
            draw_eye(arr, ex + ox, ey + oy, kind=ekind, dark_ring=True)

            tpts, tw, twig = cfg["tentacle"]
            shifted = [(x + ox, y + oy) for x, y in tpts]
            front.draw_tentacle(shifted, tw, TENT_C1, frame=k, wiggle=twig, phase=0, outline=1)

        elif stage == "c2":
            cfg = spec["c2"]
            apply_skin_c2(arr, spec["skin_boxes"], ox, oy, cfg["spots"], pale=pale, relaxed=relaxed)
            brighten_existing_teal(arr, spec["head_box"], ox, oy)

            for ex, ey, side in cfg["ears"]:
                behind.draw_ear_fin(ex + ox, ey + oy, side=side, scale=1, ramp=FIN_C2)

            for ex, ey, ekind in cfg["eyes"]:
                draw_eye(arr, ex + ox, ey + oy, kind=ekind, dark_ring=True)

            for bx, by in cfg["barnacles"]:
                draw_barnacle(arr, bx + ox, by + oy)

            for idx, (tpts, tw, twig) in enumerate(cfg["tentacles"]):
                shifted = [(x + ox, y + oy) for x, y in tpts]
                front.draw_tentacle(shifted, tw, TENT_C2, frame=k, wiggle=twig, phase=idx, outline=1)

        else:  # c3 — FULLY ELDRITCH
            cfg = spec["c3"]
            for pi, (vx, vy, rx, ry, stars) in enumerate(cfg["void_patches"]):
                s_shifted = [(sx + ox, sy + oy) for sx, sy in stars]
                draw_void_patch(arr, vx + ox, vy + oy, rx, ry, stars=s_shifted, teal_rim=True, seed=pi * 17 + len(name))

            for seam in cfg["seams"]:
                draw_glow_seam(arr, seam, ox, oy)

            if "skin_boxes" in spec:
                apply_skin_c2(arr, spec["skin_boxes"], ox, oy, [], pale=pale, relaxed=relaxed)
            transform_head_c3(arr, cfg["face_box"], ox, oy, cfg["eyes"], pale=pale)

            for dx, dy, ddir, dsz in cfg["dorsal"]:
                behind.draw_dorsal_fin(dx + ox, dy + oy, direction=ddir, size=dsz, ramp=DORSAL_C3)

            for idx, (tpts, tw, twig) in enumerate(cfg.get("behind_tentacles", [])):
                shifted = [(x + ox, y + oy) for x, y in tpts]
                ramp = TENT_VOID if idx % 2 == 1 else TENT_C3
                behind.draw_tentacle(shifted, tw, ramp, frame=k, wiggle=twig, phase=idx + 1,
                                     outline=1, add_suckers=is_boss)

            for idx, (tpts, tw, twig) in enumerate(cfg["front_tentacles"]):
                shifted = [(x + ox, y + oy) for x, y in tpts]
                ramp = TENT_C3 if idx % 3 != 2 else TENT_VOID
                front.draw_tentacle(shifted, tw, ramp, frame=k, wiggle=twig, phase=idx,
                                    outline=1, add_suckers=is_boss)

        composed = alpha_under(arr, behind.render())
        composed = alpha_over(composed, front.render())
        strip.alpha_composite(Image.fromarray(composed, "RGBA"), (k * out_w, 0))

    return strip


def make_preview(names: list[str], stage: str, out_path: Path, cols: int = 3) -> None:
    """Side-by-side frame 0 of original and corrupted variant, at 4x, on #3B4558."""
    pairs = []
    for n in names:
        orig = Image.open(SRC_DIR / f"{n}.png").convert("RGBA")
        ofw = orig.width // FRAMES
        of0 = orig.crop((0, 0, ofw, orig.height))

        var = Image.open(OUT_DIR / f"{n}-{stage}.png").convert("RGBA")
        vfw = var.width // FRAMES
        vf0 = var.crop((0, 0, vfw, var.height))
        pairs.append((of0, vf0))

    gap_pair = 4
    pad_cell = 6
    max_pair_w = max(a.width + gap_pair + b.width for a, b in pairs)
    max_h = max(max(a.height, b.height) for a, b in pairs)
    cell_w = max_pair_w + 2 * pad_cell
    cell_h = max_h + 2 * pad_cell
    rows = (len(pairs) + cols - 1) // cols

    canvas = Image.new("RGBA", (cols * cell_w, rows * cell_h), PREVIEW_BG)
    for i, (of0, vf0) in enumerate(pairs):
        r, c = divmod(i, cols)
        pair_w = of0.width + gap_pair + vf0.width
        x0 = c * cell_w + (cell_w - pair_w) // 2
        y_bot = (r + 1) * cell_h - pad_cell
        canvas.alpha_composite(of0, (x0, y_bot - of0.height))
        canvas.alpha_composite(vf0, (x0 + of0.width + gap_pair, y_bot - vf0.height))

    scaled = canvas.resize((canvas.width * 4, canvas.height * 4), Image.Resampling.NEAREST)
    scaled.save(out_path, optimize=True)
    print(f"wrote {out_path} {scaled.size}")


def validate_outputs() -> None:
    """Verify forbidden colours, frame alignment, padding bounds, and outline clipping."""
    forbidden = {(255, 46, 136), (255, 159, 28)}  # #FF2E88, #FF9F1C
    for stage, names in (("c1", ORDINARY), ("c2", ORDINARY), ("c3", ORDINARY + BOSSES)):
        for n in names:
            orig = Image.open(SRC_DIR / f"{n}.png").convert("RGBA")
            var = Image.open(OUT_DIR / f"{n}-{stage}.png").convert("RGBA")
            ofw, oh = orig.width // FRAMES, orig.height
            assert var.width % FRAMES == 0, f"{n}-{stage}: width not divisible by 4"
            vfw, vh = var.width // FRAMES, var.height
            pad_x = (vfw - ofw) // 2
            pad_top = vh - oh
            assert (vfw - ofw) % 2 == 0 and 0 <= pad_x <= 6, f"{n}-{stage}: bad pad_x={pad_x}"
            assert 0 <= pad_top <= 8, f"{n}-{stage}: bad pad_top={pad_top}"

            arr = np.asarray(var)
            # Check forbidden colors in opaque pixels
            op = arr[arr[..., 3] == 255, :3]
            for fc in forbidden:
                hit = ((op[:, 0] == fc[0]) & (op[:, 1] == fc[1]) & (op[:, 2] == fc[2])).any()
                assert not hit, f"{n}-{stage}: forbidden color {fc} found!"

            # Check no non-ink body pixel touches extreme left/right/top frame edge (clipped outline)
            for k in range(FRAMES):
                fr = arr[:, k * vfw:(k + 1) * vfw]
                edges = [fr[:, 0], fr[:, -1], fr[0, :]]
                for ei, edge in enumerate(edges):
                    solid = edge[:, 3] == 255
                    if solid.any():
                        cols = edge[solid, :3]
                        non_ink = ~((cols[:, 0] == INK[0]) & (cols[:, 1] == INK[1]) & (cols[:, 2] == INK[2]))
                        if non_ink.any():
                            print(f"WARNING {n}-{stage} f{k} edge {ei} has {int(non_ink.sum())} non-ink pixels (possible clip)")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stage, names in (("c1", ORDINARY), ("c2", ORDINARY), ("c3", ORDINARY + BOSSES)):
        for n in names:
            strip = build_variant(n, stage)
            dest = OUT_DIR / f"{n}-{stage}.png"
            strip.save(dest, optimize=True)
            print(f"wrote {dest.name:26s} {strip.size}")

    make_preview(ORDINARY, "c1", OUT_DIR / "preview-c1.png", cols=3)
    make_preview(ORDINARY, "c2", OUT_DIR / "preview-c2.png", cols=3)
    make_preview(ORDINARY + BOSSES, "c3", OUT_DIR / "preview-c3.png", cols=3)
    validate_outputs()


if __name__ == "__main__":
    main()
