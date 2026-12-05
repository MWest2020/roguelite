"""Build corrupted sprite variants (c1 subtle, c2 elder, c3 fully eldritch)
for Theme B enemies and bosses.

Reads existing 4-frame strips from:
  /home/agent/.worktrees/roguelite-v04-ascent/themes/b_helpdesk/characters/<name>.png
Writes into WORK/out/:
  <name>-c1.png, <name>-c2.png, <name>-c3.png (12 ordinary enemies)
  <name>-c3.png (6 bosses)
  preview-c1.png, preview-c2.png, preview-c3.png (4x side-by-side frame 0 on #3B4558)

Run:
  /home/agent/wordsworth/.venv/bin/python build.py
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image

# v0.4: drawn by agy (Antigravity CLI, Gemini, Mark's Ultra sign-in) on 2026-12-05 as code from
# brief.md; the coding session changed only this path. Run: python3 art/corruption/build.py
# (Pillow, numpy); it writes art/corruption/out/, copy out/*-c[123].png to themes/b_helpdesk/characters/.
SRC_DIR = Path(__file__).resolve().parent.parent.parent / "themes" / "b_helpdesk" / "characters"
WORK_DIR = Path(__file__).resolve().parent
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
TENT_CABLE = ((118, 150, 152), (68, 96, 104), (38, 54, 66))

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
    "de-klant", "de-stagiair", "de-projectmanager", "de-scrum-master",
    "de-printer", "de-recruiter", "de-influencer", "de-consultant",
    "de-melding", "de-developer", "de-accountmanager", "de-jurist",
]
BOSSES = [
    "boss-manager", "boss-hr", "boss-kater", "boss-ambitie", "boss-klant", "boss-printer",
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
        # de-developer has paler skin around (229,196,168) and (161,124,100)
        return (
            (r >= 132) & (g >= 98) & (b >= 76)
            & (r > g + 10) & (g >= b + 4)
            & (r - b >= 26) & (r - b <= 130)
            & not_white
        )
    if relaxed:
        # For tight hand/ankle/influencer-cheek boxes where shaded peach can lean pink-tan
        return (
            (r >= 145) & (g >= 86) & (b >= 60)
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


def apply_object_tint(arr: np.ndarray, boxes: list[tuple[int, int, int, int]],
                      ox: int, oy: int, tint: tuple[int, int, int], strength: float) -> None:
    """Subtle marine/cosmic patina on selected regions of non-human objects."""
    h, w, _ = arr.shape
    mask = (arr[..., 3] == 255) & in_boxes(h, w, boxes, ox, oy) & ~is_teal_px(arr[..., :3])
    lum = arr[..., :3].astype(int).sum(axis=2)
    mask &= (lum > 110)
    if not mask.any():
        return
    rgb = arr[mask, :3].astype(float)
    t = np.array(tint, float)
    out = rgb * (1.0 - strength) + t * strength
    arr[mask, :3] = np.clip(np.round(out), 0, 255).astype(np.uint8)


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
                # Cubic Bezier for 4 points -> genuinely smooth S/J curls!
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
    Preserves hair/hats/beanies/buns outside the face box so the role remains unmistakable."""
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
    "de-klant": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (7, 3, 18, 16),
        "skin_boxes": [(7, 2, 19, 16), (5, 19, 10, 24), (17, 27, 21, 31)],
        "c1": {
            "eye": (14, 7, "glint"),
            # Tiny 3px curved tentacle tip peeking from right sleeve cuff
            "tentacle": ([(19, 28), (21, 28), (22, 30)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(10, 6), (15, 6), (10, 13)],
            "eyes": [(14, 7, "small"), (9, 8, "dot")],
            "ears": [(5, 10, -1), (18, 10, 1)],
            "tentacles": [
                # Short curling tentacle beard around mouth (ends right at collar)
                ([(12, 15), (10, 16), (10, 18)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(14, 15), (14, 17), (15, 18)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                ([(16, 15), (18, 16), (18, 18)], [0.75, 0.55, 0.4], (0.0, 1.0)),
                # Tentacle curling out of right raincoat sleeve
                ([(19, 28), (22, 28), (23, 30), (21, 32)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
            ],
            "barnacles": [(8, 18), (18, 21), (10, 26)],
        },
        "c3": {
            "face_box": (8, 4, 18, 16),
            "eyes": [
                (10, 9, "med"), (15, 9, "med"),
                (13, 6, "small"), (9, 6, "dot"), (16, 6, "dot"),
                (12, 12, "small"), (16, 13, "dot"),
            ],
            "dorsal": [(5, 17, "ul", 1)],
            "behind_tentacles": [
                # Drooping cosmic tentacle-hair fronds from behind ears/temples
                ([(7, 9), (4, 10), (2, 13), (4, 15)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(18, 8), (21, 9), (23, 12), (21, 15)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Curling cephalopod beard hanging over collar
                ([(10, 14), (8, 17), (7, 19), (9, 21)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(13, 15), (12, 18), (14, 21), (12, 23)], [1.1, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(16, 14), (18, 17), (19, 19), (17, 21)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                # Long curling tentacles replacing both hands (beige raincoat stays unmistakable!)
                ([(7, 21), (3, 19), (0, 21), (-2, 24)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(19, 28), (23, 29), (26, 32), (24, 35)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                (14, 24, 3.0, 4.0, [(13, 23), (15, 26)]),
                (9, 26, 2.2, 2.5, [(9, 26)]),
            ],
            "seams": [[(11, 19), (11, 22), (11, 25), (11, 28)], [(17, 20), (17, 24), (17, 28)]],
        },
    },

    "de-stagiair": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (8, 7, 19, 16),
        "skin_boxes": [(8, 7, 19, 16), (4, 26, 9, 31)],
        "c1": {
            "eye": (14, 8, "glint"),
            # Tiny curved tentacle peeking from left hoodie cuff
            "tentacle": ([(5, 29), (3, 29), (2, 31)], [0.65, 0.55, 0.4], (-1.0, 0.0)),
        },
        "c2": {
            "spots": [(10, 9), (14, 14), (17, 14)],
            "eyes": [(14, 8, "small"), (10, 14, "dot")],
            "ears": [(6, 12, -1), (19, 11, 1)],
            "tentacles": [
                # Short mouth whiskers
                ([(12, 15), (10, 16), (10, 18)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(15, 15), (17, 16), (17, 18)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                # Curling tentacle out of left hoodie cuff
                ([(5, 29), (2, 29), (1, 31), (3, 33)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                # Small tendril curling around coffee cup (cup stays clear!)
                ([(22, 26), (25, 25), (26, 27)], [0.75, 0.55, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(8, 20), (16, 22), (11, 26)],
        },
        "c3": {
            "face_box": (9, 7, 19, 16),
            "eyes": [
                (10, 10, "med"), (15, 10, "med"),
                (13, 7, "small"), (9, 8, "dot"), (17, 8, "dot"),
                (13, 13, "small"), (10, 14, "dot"),
            ],
            "dorsal": [(4, 17, "ul", 1)],
            "behind_tentacles": [
                ([(7, 9), (4, 10), (2, 13), (4, 16)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(19, 9), (22, 10), (24, 13), (22, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(11, 15), (9, 18), (8, 20), (10, 22)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(14, 15), (13, 18), (15, 21), (14, 23)], [1.1, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(17, 15), (19, 17), (20, 19), (18, 21)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long curling tentacle replacing left hand + tendril coiling under coffee cup!
                ([(5, 28), (1, 29), (-2, 32), (0, 35)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(21, 27), (25, 28), (28, 25), (27, 21)], [1.1, 0.85, 0.6, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                (13, 24, 3.2, 3.4, [(12, 23), (15, 25)]),
                (8, 25, 2.0, 2.4, [(8, 25)]),
            ],
            "seams": [[(9, 19), (9, 22), (9, 25), (9, 28)], [(11, 27), (14, 27), (17, 27)]],
        },
    },

    "de-projectmanager": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (9, 8, 20, 18),
        "skin_boxes": [(9, 8, 20, 18), (4, 28, 12, 34), (13, 21, 19, 26)],
        "c1": {
            "eye": (15, 9, "glint"),
            # Tiny curved tentacle peeking from folded right sleeve cuff
            "tentacle": ([(20, 24), (22, 24), (23, 26)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(11, 10), (15, 15), (18, 10)],
            "eyes": [(15, 9, "small"), (10, 11, "dot")],
            "ears": [(7, 13, -1), (20, 12, 1)],
            "tentacles": [
                ([(13, 16), (11, 18), (11, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(16, 16), (18, 18), (18, 19)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                ([(20, 24), (23, 23), (25, 25), (23, 27)], [1.0, 0.8, 0.6, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(8, 21), (18, 20), (15, 28)],
        },
        "c3": {
            "face_box": (10, 8, 20, 17),
            "eyes": [
                (11, 11, "med"), (16, 11, "med"),
                (14, 8, "small"), (10, 9, "dot"), (18, 9, "dot"),
                (14, 14, "small"), (11, 15, "dot"),
            ],
            "dorsal": [(4, 19, "ul", 1)],
            "behind_tentacles": [
                # Drooping hair tendrils spilling out of hair bun & right temple!
                ([(5, 6), (2, 8), (1, 12), (3, 14)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(20, 10), (23, 11), (25, 14), (23, 17)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(12, 16), (10, 19), (9, 21), (11, 23)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(15, 16), (14, 19), (16, 22), (15, 24)], [1.1, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(18, 16), (20, 18), (21, 20), (19, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long curling tentacles from folded right sleeve & left clipboard arm!
                ([(20, 24), (24, 23), (27, 26), (25, 29)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
                ([(5, 31), (1, 32), (-1, 35), (1, 38)], [1.1, 0.85, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "void_patches": [
                (15, 27, 3.0, 3.2, [(14, 26), (16, 29)]),
                (9, 24, 2.2, 2.6, [(9, 24)]),
            ],
            "seams": [[(12, 20), (13, 23), (14, 26)], [(19, 27), (19, 29), (19, 31)]],
        },
    },

    "de-scrum-master": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (10, 6, 21, 16),
        "skin_boxes": [(10, 6, 21, 16), (22, 5, 28, 12), (5, 28, 11, 35)],
        "c1": {
            "eye": (16, 8, "glint"),
            "tentacle": ([(25, 12), (27, 12), (28, 14)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(12, 8), (18, 8), (12, 13)],
            "eyes": [(16, 8, "small"), (11, 9, "dot")],
            "ears": [(8, 11, -1), (21, 11, 1)],
            "tentacles": [
                # Short curling beard tentacles
                ([(12, 16), (10, 18), (10, 20)], [0.85, 0.6, 0.4], (1.0, 0.0)),
                ([(15, 16), (15, 18), (16, 20)], [0.85, 0.6, 0.4], (-1.0, 0.0)),
                ([(18, 16), (20, 18), (20, 20)], [0.85, 0.6, 0.4], (1.0, 0.0)),
                # Tentacle curling from raised waving cuff
                ([(25, 12), (28, 11), (30, 13), (28, 15)], [1.0, 0.8, 0.6, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(11, 21), (19, 23), (15, 28)],
        },
        "c3": {
            "face_box": (10, 6, 21, 16),
            "eyes": [
                (12, 10, "med"), (17, 10, "med"),
                (15, 7, "small"), (11, 7, "dot"), (19, 7, "dot"),
                (14, 13, "small"), (18, 13, "dot"),
            ],
            "dorsal": [(7, 19, "ul", 1)],
            "behind_tentacles": [
                ([(9, 9), (6, 10), (4, 13), (6, 16)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
            ],
            "front_tentacles": [
                # Curling tentacle beard
                ([(11, 15), (9, 18), (8, 21), (10, 23)], [1.1, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(15, 16), (14, 19), (16, 22), (14, 24)], [1.1, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(19, 15), (21, 18), (22, 20), (20, 22)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                # Raised waving arm becomes curling twin tentacles!
                ([(25, 10), (27, 5), (30, 2), (28, -1)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
                ([(26, 11), (30, 10), (33, 12), (31, 15)], [1.1, 0.8, 0.6, 0.4], (0.0, 1.0)),
                # Lower-left hand extends curling tentacle beside sticky note
                ([(6, 31), (2, 32), (0, 35), (2, 37)], [1.1, 0.85, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "void_patches": [
                (15, 25, 3.2, 3.6, [(14, 24), (16, 27)]),
                (22, 18, 2.2, 2.5, [(22, 18)]),
            ],
            "seams": [[(11, 20), (11, 24), (11, 28)], [(20, 19), (20, 23), (20, 27)]],
        },
    },

    "de-printer": {
        "kind": "object",
        "head_box": (12, 7, 25, 15),
        "c1": {
            "tint_boxes": [(6, 10, 14, 22)],
            "eyes": [(14, 10, "small"), (20, 10, "small"), (17, 8, "glint")],
            "tentacle": ([(25, 20), (27, 20), (28, 22)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "tint_boxes": [(4, 5, 26, 26)],
            "eyes": [(14, 10, "dot"), (21, 10, "dot"), (17, 8, "small"), (18, 12, "dot")],
            "ears": [(3, 12, -1), (26, 12, 1)],
            "tentacles": [
                ([(24, 19), (28, 19), (30, 21), (28, 23)], [1.0, 0.8, 0.6, 0.4], (0.0, 1.0)),
                ([(5, 18), (1, 18), (-1, 21), (1, 23)], [1.0, 0.8, 0.6, 0.4], (0.0, -1.0)),
                ([(23, 26), (26, 27), (27, 30)], [0.9, 0.65, 0.4], (1.0, 0.0)),
            ],
            "barnacles": [(9, 6), (20, 5), (7, 19), (10, 14)],
        },
        "c3": {
            "eyes": [
                (13, 9, "med"), (20, 9, "med"),
                (17, 7, "small"), (11, 12, "dot"), (23, 12, "dot"),
                (16, 12, "small"), (19, 13, "dot"), (14, 6, "dot"),
            ],
            "dorsal": [(15, 3, "top", 1)],
            "behind_tentacles": [
                ([(6, 8), (2, 6), (-1, 4), (1, 1)], [1.1, 0.85, 0.6, 0.4], (0.0, 1.0)),
                ([(24, 8), (28, 6), (31, 4), (29, 1)], [1.1, 0.85, 0.6, 0.4], (0.0, -1.0)),
            ],
            "front_tentacles": [
                # Curling cable-tentacles bursting from flanks & tray (white paper stays clear!)
                ([(5, 17), (1, 17), (-3, 20), (-2, 24)], [1.3, 1.0, 0.7, 0.4], (0.0, 1.0)),
                ([(25, 18), (29, 18), (33, 21), (32, 25)], [1.3, 1.0, 0.7, 0.4], (0.0, -1.0)),
                ([(15, 22), (13, 25), (14, 29)], [1.0, 0.7, 0.4], (1.0, 0.0)),
                ([(23, 25), (27, 27), (29, 30)], [1.1, 0.8, 0.4], (-1.0, 0.0)),
            ],
            "void_patches": [
                (9, 16, 3.6, 5.2, [(8, 14), (10, 18)]),
                (16, 5, 4.0, 2.0, [(15, 5), (18, 5)]),
            ],
            "seams": [[(13, 14), (16, 14), (19, 14), (22, 14)],
                      [(12, 21), (15, 21), (18, 21), (21, 21)],
                      [(6, 7), (9, 7), (12, 7)]],
        },
    },

    "de-recruiter": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (8, 7, 19, 17),
        "skin_boxes": [(8, 7, 19, 17), (5, 28, 9, 32), (19, 23, 26, 28)],
        "c1": {
            "eye": (14, 9, "glint"),
            "tentacle": ([(6, 30), (4, 30), (3, 32)], [0.65, 0.55, 0.4], (-1.0, 0.0)),
        },
        "c2": {
            "spots": [(10, 9), (15, 9), (10, 14)],
            "eyes": [(14, 8, "small"), (10, 10, "dot")],
            "ears": [(6, 12, -1), (19, 11, 1)],
            "tentacles": [
                # Short curling tentacle whiskers over grin (no teeth!)
                ([(12, 15), (10, 17), (10, 19)], [0.85, 0.6, 0.4], (1.0, 0.0)),
                ([(15, 15), (15, 17), (16, 19)], [0.85, 0.6, 0.4], (-1.0, 0.0)),
                ([(17, 15), (19, 17), (19, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(6, 30), (2, 30), (1, 32), (3, 34)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "barnacles": [(7, 21), (18, 21), (14, 27)],
        },
        "c3": {
            "face_box": (9, 7, 19, 17),
            "eyes": [
                (11, 10, "med"), (15, 10, "med"),
                (14, 7, "small"), (10, 8, "dot"), (17, 8, "dot"),
                (13, 13, "small"), (16, 14, "dot"),
            ],
            "dorsal": [(4, 19, "ul", 1)],
            "behind_tentacles": [
                ([(7, 9), (4, 10), (2, 13), (4, 16)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(19, 9), (22, 10), (24, 13), (22, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(11, 15), (9, 18), (8, 20), (10, 22)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(14, 15), (13, 18), (15, 21), (14, 23)], [1.1, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(17, 15), (19, 18), (20, 20), (18, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long curling tentacles from left sleeve & coiling past phone (white screen stays clear!)
                ([(6, 29), (2, 30), (-2, 33), (0, 36)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(23, 26), (27, 27), (30, 24), (28, 20)], [1.1, 0.85, 0.6, 0.4], (0.0, -1.0)),
            ],
            "void_patches": [
                (14, 24, 3.0, 3.6, [(13, 23), (15, 26)]),
                (9, 25, 2.0, 2.4, [(9, 25)]),
            ],
            "seams": [[(11, 19), (11, 23), (11, 27)], [(18, 20), (18, 24), (18, 28)]],
        },
    },

    "de-influencer": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (7, 9, 18, 17),
        "skin_boxes": [(7, 9, 18, 17), (19, 15, 25, 20), (6, 22, 11, 27)],
        "c1": {
            "eye": (13, 9, "glint"),
            "tentacle": ([(21, 19), (23, 19), (24, 21)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(9, 14), (15, 14), (13, 15)],
            "eyes": [(13, 9, "small"), (9, 14, "dot")],
            "ears": [(5, 12, -1), (18, 11, 1)],
            "tentacles": [
                ([(11, 16), (9, 18), (9, 20)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(14, 16), (15, 18), (16, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                ([(22, 18), (25, 17), (27, 19), (25, 21)], [1.0, 0.8, 0.6, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(8, 20), (16, 22), (13, 27)],
        },
        "c3": {
            # Keep pink beanie (y=2..8) untouched!
            "face_box": (8, 9, 17, 17),
            "eyes": [
                (9, 10, "med"), (14, 10, "med"),
                (12, 9, "small"), (10, 13, "small"), (14, 13, "small"),
                (12, 15, "dot"),
            ],
            "dorsal": [(4, 19, "ul", 1)],
            "behind_tentacles": [
                ([(6, 11), (3, 12), (1, 15), (3, 17)], [0.95, 0.75, 0.55, 0.4], (0.0, 1.0)),
                ([(18, 10), (21, 11), (23, 13), (21, 15)], [0.95, 0.75, 0.55, 0.4], (0.0, -1.0)),
            ],
            "front_tentacles": [
                ([(10, 16), (8, 19), (7, 21), (9, 23)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(13, 16), (12, 19), (14, 22), (13, 24)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(16, 16), (18, 18), (19, 20), (17, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Waving hand splits into curling twin tentacles!
                ([(21, 17), (25, 15), (28, 12), (26, 9)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
                ([(22, 19), (26, 19), (29, 22), (27, 24)], [1.0, 0.8, 0.6, 0.4], (0.0, 1.0)),
                ([(7, 25), (3, 26), (0, 29), (2, 31)], [1.1, 0.85, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "void_patches": [
                (13, 24, 3.0, 3.2, [(12, 23), (14, 25)]),
                (17, 24, 2.0, 2.4, [(17, 24)]),
            ],
            "seams": [[(9, 28), (12, 28), (15, 28)], [(6, 21), (6, 25), (6, 28)]],
        },
    },

    "de-consultant": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (8, 7, 19, 17),
        "skin_boxes": [(8, 7, 19, 17), (5, 28, 10, 34), (18, 28, 21, 33)],
        "c1": {
            "eye": (15, 8, "glint"),
            # Tiny curved tentacle peeking from right suit cuff
            "tentacle": ([(19, 30), (21, 30), (22, 32)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(10, 9), (15, 14), (17, 14)],
            "eyes": [(15, 8, "small"), (10, 10, "dot")],
            "ears": [(6, 12, -1), (19, 11, 1)],
            "tentacles": [
                ([(12, 15), (10, 17), (10, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(15, 15), (15, 18), (16, 20)], [0.85, 0.6, 0.4], (-1.0, 0.0)),
                ([(17, 15), (19, 17), (19, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(19, 30), (22, 30), (24, 32), (22, 34)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
            ],
            "barnacles": [(7, 21), (17, 22), (14, 27)],
        },
        "c3": {
            "face_box": (9, 7, 19, 17),
            "eyes": [
                (11, 10, "med"), (15, 10, "med"),
                (14, 7, "small"), (10, 8, "dot"), (17, 8, "dot"),
                (13, 13, "small"), (16, 14, "dot"),
            ],
            "dorsal": [(4, 18, "ul", 1)],
            "behind_tentacles": [
                ([(7, 9), (4, 10), (2, 13), (4, 16)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(19, 9), (22, 10), (24, 13), (22, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(11, 15), (9, 18), (8, 20), (10, 22)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(14, 15), (13, 18), (15, 21), (14, 23)], [1.1, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(17, 15), (19, 18), (20, 20), (18, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long curling tentacles replacing right hand & curling below grey laptop!
                ([(19, 30), (23, 30), (26, 33), (24, 36)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
                ([(6, 32), (2, 33), (-1, 35), (1, 38)], [1.1, 0.85, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "void_patches": [
                (14, 25, 3.0, 4.0, [(13, 24), (15, 27)]),
                (18, 25, 2.0, 2.6, [(18, 25)]),
            ],
            "seams": [[(11, 20), (12, 23), (13, 26)], [(17, 21), (17, 25), (17, 29)]],
        },
    },

    "de-melding": {
        "kind": "object",
        "no_eye_ring": True,
        "head_box": (6, 6, 14, 15),
        "c1": {
            "tint_boxes": [(5, 13, 14, 16)],
            # Crisp cyan eyes + 1 tiny forehead glint (NO heavy black ring on tiny red face!)
            "eyes": [(8, 10, "dot"), (11, 10, "dot"), (9, 7, "glint")],
            "tentacle": ([(13, 13), (15, 13), (16, 15)], [0.6, 0.5, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "tint_boxes": [(4, 13, 15, 16)],
            # 4 glowing teal eyes directly on bright red notification circle!
            "eyes": [(8, 10, "dot"), (11, 10, "dot"), (9, 7, "small"), (10, 12, "dot")],
            "ears": [(4, 10, -1), (14, 10, 1)],
            "tentacles": [
                ([(6, 13), (3, 14), (2, 16), (4, 17)], [0.85, 0.65, 0.5, 0.4], (-1.0, 0.0)),
                ([(13, 13), (16, 14), (17, 16), (15, 17)], [0.85, 0.65, 0.5, 0.4], (1.0, 0.0)),
            ],
            "barnacles": [(5, 7), (12, 11)],
        },
        "c3": {
            "eyes": [
                (7, 9, "small"), (11, 9, "dot"),
                (9, 7, "dot"), (8, 12, "dot"), (11, 12, "dot"),
            ],
            "dorsal": [(9, 6, "top", 1)],
            "behind_tentacles": [
                # Outward curling tendrils below the white wings so the wings stay crisp!
                ([(5, 11), (1, 11), (-1, 13), (1, 15)], [0.9, 0.7, 0.5, 0.4], (0.0, 1.0)),
                ([(14, 11), (18, 11), (20, 13), (18, 15)], [0.9, 0.7, 0.5, 0.4], (0.0, -1.0)),
            ],
            "front_tentacles": [
                # Curling jellyfish tentacles hanging beneath red notification badge!
                ([(6, 13), (3, 15), (1, 18), (3, 20)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(9, 14), (8, 17), (10, 19), (9, 21)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(13, 13), (16, 15), (18, 18), (16, 20)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
            ],
            "void_patches": [
                # Compact void breach on left side so right side stays bright iconic red!
                (7, 11, 1.8, 2.2, [(7, 11)]),
            ],
            "seams": [[(5, 9), (5, 11), (8, 14), (11, 14), (14, 11)]],
        },
    },

    "de-developer": {
        "kind": "human",
        "pale_skin": True,
        "head_box": (8, 8, 18, 18),
        "skin_boxes": [(8, 8, 18, 18), (5, 28, 9, 32), (7, 35, 16, 39)],
        "c1": {
            "eye": (13, 9, "glint"),
            "tentacle": ([(5, 29), (3, 29), (2, 31)], [0.65, 0.55, 0.4], (-1.0, 0.0)),
        },
        "c2": {
            "spots": [(9, 14), (14, 15), (16, 14)],
            "eyes": [(13, 9, "small"), (9, 14, "dot")],
            "ears": [(6, 12, -1), (18, 11, 1)],
            "tentacles": [
                ([(11, 16), (9, 18), (9, 20)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(14, 16), (15, 18), (16, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                ([(5, 29), (2, 29), (1, 31), (3, 33)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "barnacles": [(8, 21), (13, 23), (10, 27)],
        },
        "c3": {
            "face_box": (9, 8, 18, 17),
            "eyes": [
                (10, 11, "med"), (14, 11, "med"),
                (13, 8, "small"), (9, 9, "dot"), (16, 9, "dot"),
                (12, 14, "small"), (15, 14, "dot"),
            ],
            "dorsal": [(4, 19, "ul", 1)],
            "behind_tentacles": [
                ([(7, 9), (4, 10), (2, 13), (4, 16)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(18, 9), (21, 10), (23, 13), (21, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(11, 16), (9, 19), (8, 21), (10, 23)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(14, 16), (13, 19), (15, 22), (14, 24)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                # Long curling tentacle replacing left hand + tendril coiling past open grey laptop!
                ([(5, 29), (1, 30), (-2, 33), (0, 36)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(22, 26), (26, 27), (29, 24), (27, 20)], [1.1, 0.85, 0.6, 0.4], (0.0, -1.0)),
            ],
            "void_patches": [
                (11, 24, 3.0, 3.6, [(10, 23), (12, 26)]),
                (8, 25, 2.0, 2.2, [(8, 25)]),
            ],
            "seams": [[(7, 21), (7, 25), (7, 28)], [(16, 23), (19, 23), (22, 23)]],
        },
    },

    "de-accountmanager": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (10, 7, 22, 17),
        "skin_boxes": [(10, 7, 22, 17), (23, 21, 29, 27)],
        "c1": {
            "eye": (17, 8, "glint"),
            "tentacle": ([(25, 25), (27, 25), (28, 27)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
        "c2": {
            "spots": [(12, 9), (17, 13), (20, 13)],
            "eyes": [(17, 8, "small"), (12, 10, "dot")],
            "ears": [(8, 12, -1), (22, 11, 1)],
            "tentacles": [
                # Short curling tentacle whiskers over grin (no teeth!)
                ([(14, 15), (12, 17), (12, 19)], [0.85, 0.6, 0.4], (1.0, 0.0)),
                ([(17, 15), (17, 17), (18, 19)], [0.85, 0.6, 0.4], (-1.0, 0.0)),
                ([(20, 15), (22, 17), (22, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(25, 25), (29, 24), (31, 26), (29, 28)], [1.0, 0.8, 0.6, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(11, 21), (21, 22), (13, 27)],
        },
        "c3": {
            "face_box": (11, 7, 21, 17),
            "eyes": [
                (13, 10, "med"), (18, 10, "med"),
                (16, 7, "small"), (12, 8, "dot"), (20, 8, "dot"),
                (15, 13, "small"), (19, 14, "dot"),
            ],
            "dorsal": [(7, 18, "ul", 1)],
            "behind_tentacles": [
                ([(9, 9), (6, 10), (4, 13), (6, 16)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(22, 9), (25, 10), (27, 13), (25, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(14, 15), (12, 18), (11, 20), (13, 22)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(17, 15), (16, 18), (18, 21), (17, 23)], [1.1, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(20, 15), (22, 18), (23, 20), (21, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Curling tentacles replacing thumbs-up right hand & left sleeve (sky-blue suit & rolled paper stay clear!)
                ([(25, 24), (29, 22), (33, 19), (31, 16)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
                ([(26, 26), (30, 26), (33, 29), (31, 31)], [1.0, 0.8, 0.6, 0.4], (0.0, -1.0)),
                ([(8, 29), (4, 30), (1, 33), (3, 36)], [1.1, 0.85, 0.6, 0.4], (-1.0, 0.0)),
            ],
            "void_patches": [
                (12, 25, 2.8, 3.4, [(11, 24), (13, 26)]),
                (20, 25, 2.2, 2.6, [(20, 25)]),
            ],
            "seams": [[(13, 20), (14, 24), (15, 28)], [(21, 20), (21, 24), (21, 28)]],
        },
    },

    "de-jurist": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (8, 7, 19, 17),
        "skin_boxes": [(8, 7, 19, 17), (5, 28, 9, 32), (19, 18, 24, 24), (8, 37, 18, 40)],
        "c1": {
            "eye": (14, 9, "glint"),
            "tentacle": ([(5, 29), (3, 29), (2, 31)], [0.65, 0.55, 0.4], (-1.0, 0.0)),
        },
        "c2": {
            "spots": [(10, 9), (14, 14), (17, 14)],
            "eyes": [(14, 9, "small"), (9, 11, "dot")],
            "ears": [(6, 12, -1), (19, 11, 1)],
            "tentacles": [
                ([(11, 15), (9, 17), (9, 19)], [0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(14, 15), (15, 18), (16, 20)], [0.75, 0.55, 0.4], (-1.0, 0.0)),
                ([(5, 29), (2, 29), (1, 31), (3, 33)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(22, 21), (25, 20), (27, 22)], [0.9, 0.65, 0.4], (0.0, 1.0)),
            ],
            "barnacles": [(8, 21), (17, 23), (12, 27)],
        },
        "c3": {
            # Keep grey bun hair (y=2..8) clearly recognizable!
            "face_box": (9, 8, 19, 17),
            "eyes": [
                (11, 11, "med"), (16, 11, "med"),
                (14, 8, "small"), (10, 9, "dot"), (17, 9, "dot"),
                (13, 14, "small"), (16, 14, "dot"),
            ],
            "dorsal": [(4, 19, "ul", 1)],
            "behind_tentacles": [
                ([(6, 9), (3, 10), (1, 13), (3, 16)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                ([(19, 9), (22, 10), (24, 13), (22, 16)], [0.95, 0.75, 0.55, 0.4], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(11, 15), (9, 18), (8, 20), (10, 22)], [1.0, 0.8, 0.6, 0.4], (1.0, 0.0)),
                ([(14, 15), (13, 18), (15, 21), (14, 23)], [1.0, 0.8, 0.6, 0.4], (-1.0, 0.0)),
                ([(17, 15), (19, 18), (20, 20), (18, 22)], [0.95, 0.75, 0.55, 0.4], (1.0, 0.0)),
                # Long curling tentacles replacing pointing right hand & left hand
                ([(22, 20), (26, 18), (29, 15), (27, 12)], [1.2, 0.9, 0.65, 0.4], (1.0, 0.0)),
                ([(5, 29), (1, 30), (-2, 33), (0, 36)], [1.2, 0.9, 0.65, 0.4], (0.0, 1.0)),
            ],
            "void_patches": [
                (13, 25, 3.0, 3.6, [(12, 24), (14, 27)]),
                (8, 24, 2.0, 2.4, [(8, 24)]),
            ],
            "seams": [[(11, 20), (12, 23), (13, 26)], [(17, 21), (17, 25), (17, 29)]],
        },
    },

    # --- 6 BOSSES (c3 ONLY) ---

    "boss-manager": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (9, 8, 27, 25),
        "skin_boxes": [(9, 8, 27, 25), (28, 31, 37, 41), (6, 38, 12, 45)],
        "c3": {
            "face_box": (10, 9, 26, 25),
            "eyes": [
                (13, 15, "big"), (21, 15, "big"),
                (17, 11, "med"), (12, 11, "small"), (22, 11, "small"),
                (15, 19, "small"), (20, 19, "small"),
                (18, 22, "dot"), (11, 18, "dot"), (24, 18, "dot"),
            ],
            "dorsal": [(6, 24, "ul", 2)],
            "behind_tentacles": [
                # Dramatic drooping tentacle-hair spilling from behind head/ears (not horn-like!)
                ([(8, 12), (3, 13), (0, 18), (3, 22)], [1.5, 1.15, 0.85, 0.5], (1.0, 0.0)),
                ([(27, 13), (32, 14), (35, 19), (32, 24)], [1.5, 1.15, 0.85, 0.5], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                # Curling cephalopod beard (red tie at x=16..19 peeks cleanly between them!)
                ([(12, 22), (8, 27), (7, 33), (10, 38)], [1.6, 1.25, 0.85, 0.5], (1.0, 0.0)),
                ([(16, 23), (14, 28), (16, 33), (14, 37)], [1.5, 1.1, 0.75, 0.5], (-1.0, 0.0)),
                ([(21, 23), (23, 28), (25, 34), (22, 39)], [1.6, 1.25, 0.85, 0.5], (1.0, 0.0)),
                ([(24, 22), (28, 26), (29, 30), (26, 33)], [1.4, 1.0, 0.7, 0.5], (-1.0, 0.0)),
                # Massive curling tentacles replacing gesturing right hand & left hand
                ([(30, 35), (36, 33), (41, 29), (38, 24)], [1.8, 1.4, 1.0, 0.5], (0.0, 1.0)),
                ([(31, 38), (37, 38), (42, 42), (39, 46)], [1.6, 1.25, 0.85, 0.5], (0.0, -1.0)),
                ([(7, 41), (2, 42), (-3, 46), (0, 51)], [1.7, 1.3, 0.9, 0.5], (1.0, 0.0)),
            ],
            "void_patches": [
                (11, 33, 4.2, 5.5, [(10, 31), (12, 35)]),
                (23, 36, 4.0, 5.2, [(22, 35), (24, 39)]),
                (17, 40, 3.2, 3.6, [(17, 40)]),
            ],
            "seams": [
                [(14, 28), (15, 32), (15, 36), (15, 40)],
                [(21, 28), (21, 32), (21, 36), (21, 40)],
                [(10, 44), (14, 44), (18, 44), (22, 44)],
            ],
        },
    },

    "boss-hr": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (10, 10, 26, 24),
        # Include hands AND bare calves so no warm human skin remains in c3!
        "skin_boxes": [(10, 10, 26, 24), (26, 22, 34, 31), (4, 36, 12, 43), (10, 49, 26, 58)],
        "c3": {
            "face_box": (12, 10, 25, 24),
            "eyes": [
                (14, 15, "big"), (21, 15, "med"),
                (18, 11, "med"), (13, 12, "small"), (23, 12, "dot"),
                (16, 19, "small"), (21, 19, "small"),
                (19, 22, "dot"), (14, 21, "dot"),
            ],
            "dorsal": [(4, 24, "ul", 2)],
            "behind_tentacles": [
                # Tentacle-hair tendrils spilling out from beneath auburn bob!
                ([(6, 14), (1, 15), (-2, 20), (1, 24)], [1.4, 1.05, 0.75, 0.5], (1.0, 0.0)),
                ([(27, 13), (32, 14), (35, 18), (32, 22)], [1.4, 1.05, 0.75, 0.5], (-1.0, 0.0)),
            ],
            "front_tentacles": [
                ([(14, 22), (11, 26), (10, 30), (13, 33)], [1.4, 1.05, 0.7, 0.5], (1.0, 0.0)),
                ([(18, 23), (17, 28), (19, 32), (18, 35)], [1.5, 1.1, 0.75, 0.5], (-1.0, 0.0)),
                ([(22, 22), (25, 26), (26, 30), (23, 33)], [1.3, 0.95, 0.65, 0.5], (1.0, 0.0)),
                # Curling tentacles from raised right arm & wrapping below white HR folder!
                ([(30, 26), (35, 24), (40, 20), (37, 15)], [1.7, 1.3, 0.9, 0.5], (0.0, 1.0)),
                ([(30, 29), (35, 30), (39, 34), (36, 37)], [1.4, 1.05, 0.7, 0.5], (0.0, -1.0)),
                ([(5, 39), (0, 40), (-3, 44), (0, 48)], [1.6, 1.2, 0.8, 0.5], (1.0, 0.0)),
            ],
            "void_patches": [
                (23, 33, 3.8, 4.8, [(22, 32), (24, 35)]),
                (19, 40, 4.5, 3.4, [(17, 39), (21, 41)]),
            ],
            "seams": [
                [(10, 26), (10, 30), (10, 34)],
                [(26, 27), (26, 32), (26, 37)],
                [(12, 49), (16, 49), (20, 49), (24, 49)],
            ],
        },
    },

    "boss-kater": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (12, 10, 27, 23),
        "skin_boxes": [(12, 10, 27, 23), (11, 35, 16, 41)],
        "c3": {
            # Keep cat-ear hood & curling cat tail unmistakable!
            "face_box": (13, 10, 26, 23),
            "eyes": [
                (15, 15, "big"), (22, 15, "med"),
                (19, 11, "med"), (14, 12, "small"), (23, 12, "dot"),
                (17, 19, "small"), (22, 19, "small"),
                (19, 21, "dot"), (14, 19, "dot"),
            ],
            "dorsal": [(6, 21, "ul", 2)],
            "behind_tentacles": [
                ([(7, 15), (2, 16), (-2, 20), (1, 24)], [1.4, 1.05, 0.75, 0.5], (0.0, 1.0)),
                ([(30, 15), (35, 16), (39, 20), (36, 24)], [1.4, 1.05, 0.75, 0.5], (0.0, -1.0)),
            ],
            "front_tentacles": [
                ([(15, 22), (12, 26), (11, 30), (14, 33)], [1.4, 1.05, 0.7, 0.5], (1.0, 0.0)),
                ([(19, 22), (18, 27), (20, 31), (18, 34)], [1.5, 1.1, 0.75, 0.5], (-1.0, 0.0)),
                ([(23, 22), (26, 26), (27, 30), (24, 33)], [1.4, 1.05, 0.7, 0.5], (1.0, 0.0)),
                # Long curling tentacles from sleeves + curling cosmic tip on cat tail!
                ([(11, 38), (5, 39), (0, 42), (-2, 46)], [1.6, 1.2, 0.85, 0.5], (0.0, 1.0)),
                ([(31, 41), (36, 41), (40, 45), (38, 49)], [1.6, 1.2, 0.85, 0.5], (1.0, 0.0)),
                ([(3, 49), (-1, 47), (-3, 43), (0, 41)], [1.2, 0.9, 0.65, 0.45], (0.0, -1.0)),
            ],
            "void_patches": [
                (20, 35, 4.5, 5.2, [(19, 34), (21, 37)]),
                (26, 37, 2.8, 3.6, [(26, 37)]),
            ],
            "seams": [
                [(19, 26), (19, 30), (19, 34), (19, 38), (19, 42)],
                [(11, 29), (11, 34)],
                [(28, 30), (28, 35)],
            ],
        },
    },

    "boss-ambitie": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (10, 10, 26, 25),
        "skin_boxes": [(10, 10, 26, 25), (15, 33, 22, 40), (24, 38, 30, 44), (11, 52, 26, 58)],
        "c3": {
            "face_box": (11, 10, 26, 25),
            "eyes": [
                (14, 16, "big"), (22, 16, "med"),
                (18, 12, "med"), (13, 12, "small"), (23, 12, "dot"),
                (16, 20, "small"), (21, 20, "small"),
                (19, 23, "dot"), (13, 20, "dot"),
            ],
            "dorsal": [(27, 22, "ur", 2)],
            "behind_tentacles": [
                ([(3, 14), (-1, 16), (-4, 21), (-1, 25)], [1.4, 1.05, 0.75, 0.5], (0.0, 1.0)),
                ([(26, 13), (31, 14), (34, 19), (31, 23)], [1.4, 1.05, 0.75, 0.5], (0.0, -1.0)),
            ],
            "front_tentacles": [
                ([(14, 23), (11, 27), (10, 31), (13, 33)], [1.4, 1.05, 0.7, 0.5], (1.0, 0.0)),
                ([(18, 24), (17, 28), (19, 32), (18, 34)], [1.5, 1.1, 0.75, 0.5], (-1.0, 0.0)),
                ([(22, 23), (25, 27), (26, 30), (23, 33)], [1.4, 1.05, 0.7, 0.5], (1.0, 0.0)),
                # Long curling tentacles from right red sleeve & left sleeve beside mint clipboard
                ([(27, 41), (32, 41), (36, 45), (34, 49)], [1.6, 1.2, 0.85, 0.5], (1.0, 0.0)),
                ([(8, 39), (3, 40), (-2, 44), (0, 48)], [1.6, 1.2, 0.85, 0.5], (-1.0, 0.0)),
            ],
            "void_patches": [
                (23, 35, 3.2, 4.5, [(23, 34), (24, 37)]),
                (11, 35, 2.8, 3.6, [(11, 35)]),
            ],
            "seams": [
                [(9, 27), (9, 31), (9, 35), (9, 39)],
                [(25, 28), (25, 32), (25, 36)],
                [(11, 43), (15, 43), (19, 43), (23, 43)],
            ],
        },
    },

    "boss-klant": {
        "kind": "boss_human",
        "relaxed_skin": True,
        "head_box": (15, 10, 32, 25),
        "skin_boxes": [(15, 10, 32, 25), (19, 32, 26, 38), (34, 30, 40, 38)],
        "c3": {
            "face_box": (16, 11, 31, 24),
            "eyes": [
                (19, 15, "big"), (26, 15, "big"),
                (23, 12, "med"), (18, 12, "dot"), (29, 12, "dot"),
                (21, 19, "small"), (26, 19, "small"),
                (24, 22, "dot"), (18, 20, "dot"),
            ],
            "dorsal": [(11, 24, "ul", 2)],
            "behind_tentacles": [
                ([(12, 14), (7, 15), (3, 19), (6, 23)], [1.4, 1.05, 0.75, 0.5], (0.0, 1.0)),
                ([(32, 14), (37, 15), (41, 19), (38, 23)], [1.4, 1.05, 0.75, 0.5], (0.0, -1.0)),
            ],
            "front_tentacles": [
                ([(19, 23), (16, 27), (15, 31), (18, 34)], [1.4, 1.05, 0.7, 0.5], (1.0, 0.0)),
                ([(24, 23), (23, 28), (25, 32), (24, 35)], [1.5, 1.1, 0.75, 0.5], (-1.0, 0.0)),
                ([(28, 23), (31, 27), (32, 31), (29, 33)], [1.4, 1.05, 0.7, 0.5], (1.0, 0.0)),
                # Long curling tentacles around handbag & umbrella (keeping both props clear!)
                ([(12, 40), (6, 40), (1, 43), (3, 47)], [1.6, 1.2, 0.85, 0.5], (0.0, 1.0)),
                ([(36, 33), (41, 31), (45, 27), (43, 23)], [1.6, 1.2, 0.85, 0.5], (0.0, -1.0)),
            ],
            "void_patches": [
                (25, 37, 4.5, 5.2, [(24, 36), (26, 39)]),
                (16, 34, 3.0, 3.6, [(16, 34)]),
            ],
            "seams": [
                [(23, 30), (23, 34), (23, 38), (23, 42), (23, 46)],
                [(15, 27), (19, 27), (23, 27), (27, 27), (31, 27)],
            ],
        },
    },

    "boss-printer": {
        "kind": "boss_object",
        "head_box": (14, 12, 36, 42),
        "c3": {
            "eyes": [
                (21, 33, "big"), (28, 33, "big"),
                (25, 30, "med"), (18, 35, "small"), (33, 34, "small"),
                (22, 38, "small"), (28, 38, "small"),
                # Eyes peering out from under the open scanner lid!
                (17, 15, "med"), (24, 13, "small"), (29, 14, "small"),
                (21, 16, "dot"),
            ],
            "dorsal": [(23, 4, "top", 2)],
            "behind_tentacles": [
                # Curling cable-tentacles bursting behind scanner lid
                ([(11, 14), (5, 11), (0, 7), (3, 3)], [1.7, 1.3, 0.9, 0.5], (0.0, 1.0)),
                ([(34, 10), (40, 8), (46, 5), (44, 1)], [1.6, 1.2, 0.85, 0.5], (0.0, -1.0)),
            ],
            "front_tentacles": [
                # Thick curling cable-tentacles bursting from flanks, under lid & paper-jam bay!
                ([(10, 36), (4, 37), (-2, 41), (0, 46)], [1.9, 1.5, 1.0, 0.5], (0.0, 1.0)),
                ([(37, 39), (43, 39), (49, 43), (47, 48)], [1.9, 1.5, 1.0, 0.5], (0.0, -1.0)),
                ([(22, 46), (18, 51), (16, 56), (19, 60)], [1.6, 1.2, 0.85, 0.5], (1.0, 0.0)),
                ([(30, 46), (34, 51), (37, 56), (34, 60)], [1.6, 1.2, 0.85, 0.5], (-1.0, 0.0)),
                ([(32, 22), (39, 21), (45, 25), (43, 30)], [1.5, 1.15, 0.8, 0.5], (0.0, 1.0)),
            ],
            "void_patches": [
                (14, 42, 4.8, 7.2, [(13, 39), (15, 44), (13, 46)]),
                (28, 46, 6.2, 4.0, [(26, 45), (31, 47)]),
                (19, 9, 5.5, 3.2, [(17, 9), (21, 8)]),
            ],
            "seams": [
                [(12, 26), (16, 26), (20, 26), (24, 26), (28, 26), (32, 26), (36, 26)],
                [(18, 31), (18, 35), (18, 39), (18, 43)],
                [(35, 31), (35, 35), (35, 39), (35, 43)],
                [(14, 54), (18, 54), (22, 54), (26, 54), (30, 54), (34, 54)],
            ],
        },
    },
}


# --- Stage builders ---

def build_variant(name: str, stage: str) -> Image.Image:
    spec = SPECS[name]
    kind = spec["kind"]
    is_boss = kind.startswith("boss")
    is_obj = "object" in kind
    pale = spec.get("pale_skin", False)
    relaxed = spec.get("relaxed_skin", False)
    no_eye_ring = spec.get("no_eye_ring", False)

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
            if is_obj:
                apply_object_tint(arr, cfg["tint_boxes"], ox, oy, (124, 168, 152), 0.16)
                for ex, ey, ekind in cfg["eyes"]:
                    draw_eye(arr, ex + ox, ey + oy, kind=ekind,
                             dark_ring=(not no_eye_ring and ekind != "glint"))
            else:
                apply_skin_c1(arr, spec["skin_boxes"], ox, oy, pale=pale, relaxed=relaxed)
                brighten_existing_teal(arr, spec["head_box"], ox, oy)
                ex, ey, ekind = cfg["eye"]
                draw_eye(arr, ex + ox, ey + oy, kind=ekind, dark_ring=True)

            tpts, tw, twig = cfg["tentacle"]
            shifted = [(x + ox, y + oy) for x, y in tpts]
            front.draw_tentacle(shifted, tw, TENT_C1, frame=k, wiggle=twig, phase=0, outline=1)

        elif stage == "c2":
            cfg = spec["c2"]
            if is_obj:
                apply_object_tint(arr, cfg["tint_boxes"], ox, oy, (122, 178, 158), 0.24)
            else:
                apply_skin_c2(arr, spec["skin_boxes"], ox, oy, cfg["spots"], pale=pale, relaxed=relaxed)
                brighten_existing_teal(arr, spec["head_box"], ox, oy)

            for ex, ey, side in cfg["ears"]:
                behind.draw_ear_fin(ex + ox, ey + oy, side=side, scale=1, ramp=FIN_C2)

            for ex, ey, ekind in cfg["eyes"]:
                draw_eye(arr, ex + ox, ey + oy, kind=ekind, dark_ring=not no_eye_ring)

            for bx, by in cfg["barnacles"]:
                draw_barnacle(arr, bx + ox, by + oy)

            ramp = TENT_CABLE if is_obj else TENT_C2
            for idx, (tpts, tw, twig) in enumerate(cfg["tentacles"]):
                shifted = [(x + ox, y + oy) for x, y in tpts]
                front.draw_tentacle(shifted, tw, ramp, frame=k, wiggle=twig, phase=idx, outline=1)

        else:  # c3 — FULLY ELDRITCH
            cfg = spec["c3"]
            for pi, (vx, vy, rx, ry, stars) in enumerate(cfg["void_patches"]):
                s_shifted = [(sx + ox, sy + oy) for sx, sy in stars]
                draw_void_patch(arr, vx + ox, vy + oy, rx, ry, stars=s_shifted, teal_rim=True, seed=pi * 17 + len(name))

            for seam in cfg["seams"]:
                draw_glow_seam(arr, seam, ox, oy)

            if is_obj:
                apply_object_tint(arr, [(0, 0, fw, h)], ox, oy, (82, 118, 128), 0.14 if name != "de-melding" else 0.0)
                for ex, ey, ekind in cfg["eyes"]:
                    draw_eye(arr, ex + ox, ey + oy, kind=ekind, dark_ring=not no_eye_ring)
            else:
                if "skin_boxes" in spec:
                    apply_skin_c2(arr, spec["skin_boxes"], ox, oy, [], pale=pale, relaxed=relaxed)
                transform_head_c3(arr, cfg["face_box"], ox, oy, cfg["eyes"], pale=pale)

            for dx, dy, ddir, dsz in cfg["dorsal"]:
                behind.draw_dorsal_fin(dx + ox, dy + oy, direction=ddir, size=dsz, ramp=DORSAL_C3)

            for idx, (tpts, tw, twig) in enumerate(cfg.get("behind_tentacles", [])):
                shifted = [(x + ox, y + oy) for x, y in tpts]
                ramp = TENT_VOID if idx % 2 == 1 else (TENT_CABLE if is_obj else TENT_C3)
                behind.draw_tentacle(shifted, tw, ramp, frame=k, wiggle=twig, phase=idx + 1,
                                     outline=1, add_suckers=is_boss)

            for idx, (tpts, tw, twig) in enumerate(cfg["front_tentacles"]):
                shifted = [(x + ox, y + oy) for x, y in tpts]
                if is_obj:
                    ramp = TENT_C3 if idx % 2 == 0 else TENT_CABLE
                else:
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


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stage, names in (("c1", ORDINARY), ("c2", ORDINARY), ("c3", ORDINARY + BOSSES)):
        for n in names:
            strip = build_variant(n, stage)
            dest = OUT_DIR / f"{n}-{stage}.png"
            strip.save(dest, optimize=True)
            print(f"wrote {dest.name:26s} {strip.size}")

    make_preview(ORDINARY, "c1", OUT_DIR / "preview-c1.png", cols=4)
    make_preview(ORDINARY, "c2", OUT_DIR / "preview-c2.png", cols=4)
    make_preview(ORDINARY + BOSSES, "c3", OUT_DIR / "preview-c3.png", cols=3)


if __name__ == "__main__":
    main()
