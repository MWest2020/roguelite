#!/usr/bin/env python3
"""v0.17 enemy sheets, HUD hearts and heart pickups (art/v017/CONTRACT.md sections 1 and 2).

Style A on a dark floor: crisp chibi figures, a 1 px ink outline round every part, saturation
up, the colleagues the brightest things in the room.

Method (no image model, no reference images from outside this repository): the heads (and, for
the deeper floors, the skin, eyes, tentacles and seams) come from this repository's own strips
as they were at commit d1c6d72 (read with `git show`, never from the working tree, so a style
pass over characters/ can not double-outline them). Every body, limb, held thing and pose is
drawn here from primitives by a small part rig (legs and arms by two-bone IK from planted feet,
an upright torso that is carried by the hips and drawn with a rounded back when it stoops, the
head on its neck, each part with its own ink outline). Nothing is ever sheared: no row or column
of a body, a head or a prop slides against its neighbours. The printer keeps its old body as a
skin and gets casters it steps on, a sliding tray, a lifting lid and a swelling body.
No text, letter or digit is drawn anywhere. Deterministic: the only random draws (the glitch of
the death row) use fixed seeds.

Run: cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/build.py
Writes: themes/b_helpdesk/anim/*.png, themes/b_helpdesk/hud/hearts.png,
        themes/b_helpdesk/props/uptime.png, themes/b_helpdesk/props/firewall.png,
        art/v017/check.png
"""
import io
import json
import math
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heads as HD  # noqa: E402  (the heads' colour maps)

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
THEME = REPO / "themes" / "b_helpdesk"
SRC_COMMIT = "d1c6d72"          # the strips before the v0.17 style pass

INK = (20, 18, 28)
PAPER = (244, 241, 232)
TEAL = (79, 227, 208)
VIOLET = (154, 107, 255)
MAGENTA = (255, 46, 136)
TELLS = dict(shot=(255, 240, 90),      # the 1 px contour on a held wind-up frame, by threat class:
             body=(255, 74, 43),       # a projectile move (lemon); a body move that hits for two
             soft=(216, 150, 255))     # (vermilion); a harmless move (orchid)
TELL = TELLS["shot"]
FLOOR = (27, 31, 46)            # the dark floor the sheets are judged on (check.png only)
SKINS = [((246, 178, 128), (204, 122, 92)),      # stage 0: human
         ((232, 186, 146), (186, 136, 108)),     # c1: paler
         ((160, 198, 170), (104, 146, 128)),     # c2: grey-green
         ((126, 164, 152), (70, 108, 108))]      # c3: deep


# ------------------------------------------------------------------ the cell (set per sheet)
class Cell:
    W, H, M, GROUND = 44, 64, 30, 62


def set_cell(w, h):
    Cell.W, Cell.H, Cell.GROUND = w, h, h - 2


# ------------------------------------------------------------------ pixel helpers
def edge(alpha, eight=False):
    m = alpha > 0
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    if eight:
        n[1:, 1:] |= m[:-1, :-1]; n[:-1, :-1] |= m[1:, 1:]
        n[1:, :-1] |= m[:-1, 1:]; n[:-1, 1:] |= m[1:, :-1]
    return n & ~m


def grow(m, eight=True):
    n = m.copy()
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    if eight:
        n[1:, 1:] |= m[:-1, :-1]; n[:-1, :-1] |= m[1:, 1:]
        n[1:, :-1] |= m[:-1, 1:]; n[:-1, 1:] |= m[1:, :-1]
    return n


def outline(a, col=INK, eight=False):
    a = a.copy()
    a[edge(a[..., 3], eight)] = (*col, 255)
    return a


def tone(c, k):
    """A step along a colour's ramp: k < 0 darker (and a little cooler), k > 0 lighter (warmer)."""
    r, g, b = c
    if k < 0:
        f = 1.0 + 0.27 * k
        return (int(r * f * 0.97), int(g * f * 0.98), int(min(255, b * f * 1.06)))
    f = 0.3 * k
    return (int(r + (255 - r) * f), int(g + (255 - g) * f * 0.96), int(b + (255 - b) * f * 0.8))


def rim(a, cols):
    """Form light from the top left on a flat part: a pixel in one of the base colours `cols`
    with nothing on its left or above goes a step lighter, one with nothing on its right or below
    a step darker. So every limb gets a three-step ramp (light edge, base, shaded edge)."""
    out = a.copy()
    solid = a[..., 3] > 0
    e = ~solid
    left = np.zeros_like(e); left[:, 1:] = e[:, :-1]
    up = np.zeros_like(e); up[1:] = e[:-1]
    right = np.zeros_like(e); right[:, :-1] = e[:, 1:]
    down = np.zeros_like(e); down[:-1] = e[1:]
    for b in {tuple(c) for c in cols}:
        m = solid & (a[..., :3] == b).all(-1)
        out[m & (right | down)] = (*tone(b, -1), 255)
        out[m & (left | up) & ~(right & down)] = (*tone(b, 1), 255)
        SHADES.update((tone(b, -1), tone(b, 1)))
    return out


SHADES = set()                  # the shading colours of the frame being drawn (rim light, form shade, seams)


def tidy(out, keep):
    """Clean clusters: a single pixel of shading (a rim light, a form shade or a seam with no
    pixel of its own colour next to it, diagonals count) is noise, not form: it takes the colour
    most of its neighbours have. Placed accents (a buckle, a button, a glint) are not shading and
    stay. `keep`: pixels left alone (the head has its own drawn clusters)."""
    H, W = out.shape[:2]
    for _ in range(2):
        solid = out[..., 3] > 0
        changed = False
        for y, x in zip(*np.nonzero(solid & ~keep)):
            c = tuple(int(v) for v in out[y, x, :3])
            if c not in SHADES:
                continue
            near, alone = {}, True
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if (dy or dx) and 0 <= yy < H and 0 <= xx < W and solid[yy, xx]:
                        n = tuple(int(v) for v in out[yy, xx, :3])
                        if n == c:
                            alone = False
                        elif n != INK and not (dy and dx) and not keep[yy, xx]:
                            near[n] = near.get(n, 0) + 1
            if alone and near:
                best = max(near.items(), key=lambda kv: (kv[1], -sum(abs(a_ - b_) for a_, b_ in zip(kv[0], c))))[0]
                out[y, x, :3] = best
                changed = True
        if not changed:
            break


def lum(a):
    return a[..., :3].astype(float) @ np.array([0.299, 0.587, 0.114])


def close_outline(a):
    """Ink only where the border of a sprite is not dark already (old sprites carry their own)."""
    a = a.copy()
    light = (a[..., 3] > 0) & (lum(a) > 60)
    a[grow(light, False) & (a[..., 3] == 0)] = (*INK, 255)
    return a


def is_glow(a):
    """The game's rule for a possessed-eye pixel (game/main.gd _glow_texture)."""
    r, g, b = (a[..., i].astype(float) / 255 for i in range(3))
    return (a[..., 3] > 0) & (g > 0.59) & (b > 0.51) & (r < 0.59) & (g - r > 0.23)


def is_mint(a):
    """The pale core of a possessed eye (not plain white: paper and teeth stay out)."""
    return (a[..., 3] > 0) & (a[..., 0] > 170) & (a[..., 1] > 220) & (a[..., 2] > 200) \
        & (a[..., 1].astype(int) - a[..., 0].astype(int) >= 25)


def saturate(a, s, v=1.0):
    """Saturation up; a pixel never crosses the glow rule (in or out) by it."""
    rgb = a[..., :3].astype(float)
    g = rgb @ np.array([0.299, 0.587, 0.114])
    rgb = (g[..., None] + (rgb - g[..., None]) * s) * v
    out = a.copy()
    out[..., :3] = np.clip(rgb, 0, 255)
    flip = is_glow(out) != is_glow(a)
    out[flip] = a[flip]
    return out


def over(dst, src, ox=0, oy=0):
    """Composite src on dst (hard alpha) with its top-left at (ox, oy); clips."""
    h, w = src.shape[:2]
    x0, y0 = max(ox, 0), max(oy, 0)
    x1, y1 = min(ox + w, dst.shape[1]), min(oy + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return dst
    s = src[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    m = s[..., 3] > 0
    dst[y0:y1, x0:x1][m] = s[m]
    return dst


def blank():
    return np.zeros((Cell.H + 2 * Cell.M, Cell.W + 2 * Cell.M, 4), np.uint8)


def rect(a, x0, y0, x1, y1, col):
    """Filled rectangle, inclusive, in cell coordinates."""
    M = Cell.M
    x0, x1 = sorted((int(round(x0)), int(round(x1)))); y0, y1 = sorted((int(round(y0)), int(round(y1))))
    a[max(y0 + M, 0):max(y1 + M + 1, 0), max(x0 + M, 0):max(x1 + M + 1, 0)] = (*col, 255)


def px(a, x, y, col, only_on=False):
    x, y = int(round(x)) + Cell.M, int(round(y)) + Cell.M
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and (not only_on or a[y, x, 3] > 0):
        a[y, x] = (*col, 255)


def thick(a, p0, p1, w, col):
    """A line of square stamps, w pixels wide."""
    (x0, y0), (x1, y1) = p0, p1
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    lo, hi = (w - 1) // 2, w // 2
    for i in range(n + 1):
        t = i / n
        x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
        rect(a, x - lo, y - lo, x + hi, y + hi, col)


def smear_arc(S, F0, H, light, mid, k=1.0):
    """The path a striking hand came along: a crescent round the shoulder S from F0 to the hand H,
    one pixel wide at its tail and three at its head, in a light tint of the sleeve."""
    a = blank()
    a0 = math.atan2(F0[1] - S[1], F0[0] - S[0])
    a1 = math.atan2(H[1] - S[1], H[0] - S[0])
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    r0 = math.hypot(F0[0] - S[0], F0[1] - S[1]) + 2
    r1 = math.hypot(H[0] - S[0], H[1] - S[1]) + 3
    n = int(abs(d) * max(r0, r1)) * 2 + 6
    for i in range(n + 1):
        t = i / n
        if t > 0.9:
            break
        ang, r = a0 + d * t, r0 + (r1 - r0) * t
        wd = int(round((1 + t * 2.2) * k))
        x, y = int(round(S[0] + r * math.cos(ang))), int(round(S[1] + r * math.sin(ang)))
        lo = (wd - 1) // 2
        rect(a, x - lo, y - lo, x - lo + wd - 1, y - lo + wd - 1, mid if t < 0.3 else light)
    return a


def two_bone(p0, p1, seg, bend):
    """The middle joint of a two-segment limb from p0 to p1; `bend` is the side it bulges to."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if d >= 2 * seg or d < 0.01:
        return (mx, my)
    h = math.sqrt(seg * seg - (d / 2) ** 2)
    nx, ny = -dy / d, dx / d
    bx, by = bend
    if nx * bx + ny * by < 0:
        nx, ny = -nx, -ny
    return (mx + nx * h, my + ny * h)


def components(mask):
    """8-connected components of a small boolean image, as lists of (y, x)."""
    seen = np.zeros_like(mask)
    out = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack, comp = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            comp.append((cy, cx))
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        out.append(comp)
    return out


# ------------------------------------------------------------------ the old strips (from git)
_SRC = {}


def src_frame(name, i=0, n=4, folder="characters"):
    key = (name, i, n, folder)
    if key not in _SRC:
        raw = subprocess.run(["git", "-C", str(REPO), "show", f"{SRC_COMMIT}:themes/b_helpdesk/{folder}/{name}.png"],
                             check=True, capture_output=True).stdout
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        w = im.width // n
        a = np.asarray(im.crop((i * w, 0, (i + 1) * w, im.height))).copy()
        a[a[..., 3] < 255] = 0          # drop the baked soft shadow; the game draws its own
        _SRC[key] = a
    return _SRC[key].copy()


def align(base, var):
    """Where the base frame sits inside a (bigger) variant frame: the best pixel match."""
    h, w = base.shape[:2]
    H, W = var.shape[:2]
    big = np.zeros((H + 8, W, 4), np.uint8)
    big[:H] = var
    best = (-1, 0, 0)
    solid = base[..., 3] > 0
    for dy in range(0, H + 8 - h + 1):
        for dx in range(0, W - w + 1):
            m = int(((big[dy:dy + h, dx:dx + w] == base).all(-1) & solid).sum())
            if m > best[0]:
                best = (m, dx, dy)
    return best[1], best[2]


def tentish(a):
    """Tentacle, seam and void colours of the corruption stages (teal-green or violet family)."""
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (a[..., 3] > 0) & (((g >= r + 12) & (b >= r)) | ((b > r + 20) & (b > g + 20)))


def inkish(a):
    return (a[..., 3] > 0) & (lum(a) < 40)


def skinish(a):
    return (a[..., 3] > 0) & (a[..., 0].astype(int) > a[..., 1].astype(int) + 25) & (a[..., 0] > 150)


HEADSPEC = dict(
    klant=dict(eye="squint", file="de-klant", top=3, neck={26: (9, 26), 27: (10, 26), 28: (13, 23)}, max_x=29,
               anchor=(19, 28), ear_x=13, lens=True, mouth=(21, 24),
               boxes=[(16, 19, 20, 21), (25, 19, 28, 21)]),
    stagiair=dict(eye="wide", file="de-stagiair", top=4, neck={26: (11, 27), 27: (13, 26)}, max_x=None,
                  anchor=(20, 27), ear_x=14, mouth=(21, 24),
                  boxes=[(17, 18, 20, 22), (26, 19, 27, 22)]),
    pm=dict(eye="narrow", file="de-projectmanager", top=2, neck={29: (12, 33), 30: (15, 29)}, max_x=None,
            anchor=(22, 30), ear_x=16, mouth=(24, 28),
            boxes=[(20, 22, 22, 25), (28, 22, 30, 25)]),
    scrum=dict(eye="round", file="de-scrum-master", top=3, neck={29: (10, 31), 30: (10, 31), 31: (10, 30), 32: (10, 29),
                                                     33: (10, 28), 34: (11, 27)}, max_x=33,
               anchor=(20, 34), ear_x=17, mouth=(23, 32),
               boxes=[(20, 21, 24, 23), (30, 21, 31, 23)]),
    recruiter=dict(eye="sly", file="de-recruiter", top=3, neck={28: (10, 26), 29: (12, 23)}, max_x=None,
                   anchor=(18, 29), ear_x=12, mouth=(18, 27)),
    manager=dict(eye="stern", file="boss-manager", top=3, neck={35: (13, 33), 36: (15, 29)}, max_x=None,
                 anchor=(22, 36), ear_x=15, mouth=(24, 33)),
    hr=dict(eye="specs", file="boss-hr", top=2, neck={30: (7, 39), 31: (11, 32), 32: (17, 31), 33: (19, 30)}, max_x=None,
            anchor=(24, 33), ear_x=17, lens=True, mouth=(25, 31)),
)


class Head:
    """A head cut from an old strip: the image (in its frame's coordinates), the neck anchor,
    the eye boxes and the face region the eye variants work in."""

    def __init__(self, name, stage):
        sp = HD.HEADS[name]
        self.name, self.stage, self.lens, self.eye = name, stage, sp.get("lens", False), sp.get("eye", "narrow")
        self.big = sp.get("big", False)
        rows = HD.rows_of(sp["map"])
        pl, pt, pr, pb = HD.PAD
        wd = max(len(r) for r in rows)
        skin, skin_sh = SKINS[stage]
        blush = tuple((a_ + b_) // 2 for a_, b_ in zip(skin, (240, 124, 112))) if stage < 2 else skin_sh
        pal = dict(S=skin, s=skin_sh, T=tone(skin, 0.6) if stage < 2 else skin, c=blush, a=skin_sh, u=skin_sh,
                   n=tone(skin_sh, -0.7),
                   E=TEAL, k=(40, 30, 48), w=(250, 250, 246), m=(130, 52, 56), D=(60, 44, 44), F=(70, 70, 96))
        pal.update({k_: v for k_, v in sp["pal"].items() if not (stage >= 2 and k_ in ("a", "u"))})
        if stage >= 2:
            pal["m"] = skin_sh
        img = np.zeros((len(rows) + pt + pb, wd + pl + pr, 4), np.uint8)
        hm = np.zeros(img.shape[:2], bool)
        facey = np.zeros(img.shape[:2], bool)              # what is face (not hair, beard, frame) right of the ear
        for y, r in enumerate(rows):
            for x, ch_ in enumerate(r):
                if ch_ != ".":
                    img[y + pt, x + pl] = (*pal[ch_], 255)
                    hm[y + pt, x + pl] = True
                    facey[y + pt, x + pl] = ch_ in sp.get("face_letters", "SsTncmauDEkwF") and x > sp["ear_x"]      # (R&D: a head may keep its glasses or goggles out of the c3 void)
        sh = lambda b: [b[0] + pl, b[1] + pt, b[2] + pl, b[3] + pt]
        near, far = sh(sp["near"]), sh(sp["far"])
        mx, my = sp["mouth"][0] + pl, sp["mouth"][1] + pt
        seed = sum(ord(c_) * (i_ + 3) for i_, c_ in enumerate(name))
        teal, mint = (*TEAL, 255), (226, 255, 250, 255)
        if stage == 1:                                    # a first crack of light down the brow
            cx_, cy_ = near[2] + 2, near[1] - 4
            for i_, dx_ in enumerate((0, 0, 1, 1, 0)):
                if hm[cy_ + i_, cx_ + dx_] and facey[cy_ + i_, cx_ + dx_]:
                    img[cy_ + i_, cx_ + dx_] = mint if i_ == 2 else teal
        if stage == 2:                                    # the face a mask coming loose: seams, drips
            seam = (*SKINS[3][1], 255)
            cx_ = near[2] + 2
            ys_ = np.nonzero(facey.any(1))[0]
            for y in range(ys_.min(), ys_.max() + 1):
                x = cx_ + (1 if (y + seed) % 5 < 2 else 0)
                if facey[y, x]:
                    img[y, x] = seam
            for x in range(pl + sp["ear_x"] + 1, img.shape[1]):
                y = near[3] + 2 + (1 if (x + seed) % 6 < 2 else 0)
                if facey[y, x]:
                    img[y, x] = seam
            for b in (near, far):                         # the eyes wide open with light
                img[b[1]:b[3] + 1, b[0]:b[2] + 1][facey[b[1]:b[3] + 1, b[0]:b[2] + 1]] = teal
                img[(b[1] + b[3]) // 2, (b[0] + b[2] + 1) // 2] = mint
        if stage == 3:                                    # the face gone: a violet void, eyes opening in it
            v0, v1, v2 = (52, 36, 110, 255), (34, 24, 72, 255), (96, 64, 190, 255)
            top_, bot_ = near[1] - 3, my + 3
            void = facey.copy()
            void[:top_] = False; void[bot_ + 1:] = False
            ys_, xs_ = np.nonzero(void)
            for y, x in zip(ys_, xs_):
                img[y, x] = v0 if ((x // 2) + (y // 2)) % 2 else v1
                if (x * 7 + y * 13 + seed) % 23 == 0:
                    img[y, x] = v2
            eyes_ = [(near[0] + 1, near[1]), (far[0], far[1]), (near[2] + 2, near[1] - 2), ((near[0] + far[2]) // 2, my - 1),
                     (near[0] - 1, my), (far[0] + 1, near[3] + 2)]
            for k_, (x, y) in enumerate(eyes_):
                for dy_ in range(2):
                    for dx_ in range(2 + (k_ < 2)):
                        if void[y + dy_, x + dx_]:
                            img[y + dy_, x + dx_] = mint if (dx_, dy_) == (0, 0) else teal
        if stage >= 2:                                    # what hangs from the jaw
            cols = [((126, 164, 152), (79, 227, 208))] if stage == 2 else [((60, 160, 150), (79, 227, 208)), ((104, 72, 204), (154, 107, 255))]
            n_ = 3 if stage == 2 else sp.get("tent_n", 6)        # (R&D: fewer, shorter tentacles keep a type readable)
            fx0, fx1 = pl + sp["ear_x"] + 2, near[0] + (far[2] - near[0])
            for k_ in range(n_):
                x = fx0 + (fx1 - fx0) * k_ // max(n_ - 1, 1)
                col_ = np.nonzero(hm[:, x])[0]
                if not len(col_):
                    continue
                y_ = int(col_.max())
                ln = (3 + (seed + k_ * 5) % 3) if stage == 2 else (sp["tent_len"][0] + (seed + k_ * 7) % sp["tent_len"][1]) if "tent_len" in sp else (6 + (seed + k_ * 7) % 9)
                body_, tip_ = cols[k_ % len(cols)]
                for i_ in range(ln):
                    xx = x + int(round(math.sin((i_ + k_ * 2 + seed) * 0.7) * (1.4 if stage == 3 else 0.6)))
                    if y_ + 1 + i_ < img.shape[0] - 1:
                        img[y_ + 1 + i_, xx] = (*(tip_ if i_ >= ln - 1 else body_), 255)
                        if stage == 3 and i_ < ln // 3:
                            img[y_ + 1 + i_, xx + 1] = (*body_, 255)
        self.off = (0, 0)
        self.top = pt
        self.img = outline(img)
        self.anchor = (sp["neck"][0] + pl, sp["neck"][1] + pt)
        self.mouth_at = (mx, my)
        ear_x = sp["ear_x"] + pl
        self.face = hm.copy(); self.face[:, :ear_x + 1] = False
        self.ear = hm.copy(); self.ear[:, ear_x + 1:] = False
        self.boxes0 = [near, far]
        self.boxes = [near, far] if stage <= 1 else []
        self.face_col = skin
        self.ear_col = skin_sh
        self.yell = None

    def variant(self, eyes="glow", mouth=None):
        if eyes == "angry":
            a = self.variant("glow", mouth)
            if self.stage <= 1:
                for i, (x0, y0, x1, y1) in enumerate(self.boxes):
                    n = x1 - x0 + 1
                    for j in range(n):                    # down toward the nose: a scowl
                        yy = y0 - 2 + (j * 2) // max(n, 1) if i == 0 else y0 - 1
                        if a[yy, x0 + j, 3] > 0 and self.face[yy, x0 + j]:
                            a[yy, x0 + j] = (*INK, 255)
            return a
        a = self.img.copy()
        solid = a[..., 3] > 0
        gm_all = is_glow(a) | is_mint(a)
        gm = gm_all & self.face
        deep = self.stage >= 2
        skin, skin_sh = SKINS[self.stage]
        if eyes == "plain":
            a[gm] = (246, 246, 240, 255)
            for (x0, y0, x1, y1) in self.boxes:
                ym = (y0 + y1) // 2
                a[ym:ym + 2, max(x1 - 1, x0):x1 + 1][solid[ym:ym + 2, max(x1 - 1, x0):x1 + 1]] = (46, 34, 44, 255)
            a[gm_all & self.ear] = (*self.ear_col, 255)
            left = is_glow(a)
            a[left] = (*self.ear_col, 255)
        elif eyes == "shut":
            if deep:
                a[gm] = (52, 40, 86, 255)
            else:
                a[gm] = ((200, 208, 210, 255) if self.lens else (*skin_sh, 255))
                for (x0, y0, x1, y1) in self.boxes:
                    ym = (y0 + y1 + 1) // 2
                    row = np.zeros(a.shape[:2], bool)
                    row[ym, x0:x1 + 1] = True
                    a[row & solid] = (*INK, 255)
        elif deep:
            if eyes in ("wide", "flare"):
                ring = grow(gm, eyes == "flare") & solid & ~gm
                a[ring] = (*TEAL, 255)
                a[gm] = (255, 255, 255, 255) if eyes == "flare" else (226, 255, 250, 255)
        else:
            # The possessed eye is small: a dark socket (or the lens) and one or two teal pixels,
            # and every type has its own eye shape.
            style = self.eye
            fc = (*self.face_col, 255)
            lensc, sock, teal, ink = (206, 216, 226, 255), (44, 36, 72, 255), (*TEAL, 255), (*INK, 255)

            def put(xa, ya, xb, yb, col, box):
                bx0, by0, bx1, by1 = box
                xa, xb = max(xa, bx0), min(xb, bx1)
                ya, yb = max(ya, by0), min(yb, by1)
                if xa > xb or ya > yb:
                    return
                reg = np.zeros(a.shape[:2], bool)
                reg[ya:yb + 1, xa:xb + 1] = True
                a[reg & solid] = col
            for (x0, y0, x1, y1) in self.boxes:
                if eyes == "flare":
                    fx0, fy0, fx1, fy1 = x0 - 1, y0 - 1, x1 + 1, y1 + 1
                    ring = np.zeros(a.shape[:2], bool)
                    ring[fy0 - 1:fy1 + 2, fx0 - 1:fx1 + 2] = True
                    reg = np.zeros(a.shape[:2], bool)
                    reg[fy0:fy1 + 1, fx0:fx1 + 1] = True
                    a[ring & solid & ~reg] = teal
                    a[reg & solid] = (255, 255, 255, 255)
                    continue
                if eyes == "wide":                         # startled: big whites, a pin-prick of teal
                    box = (x0, y0 - 1, x1, y1)
                    put(x0, y0 - 1, x1, y1, (246, 250, 246, 255), box)
                    cxm, cym = (x0 + x1 + 1) // 2, (y0 - 1 + y1) // 2
                    put(cxm, cym, cxm, cym, teal, box)
                    put(x0, y0 - 2, x1, y0 - 2, ink, (x0, y0 - 2, x1, y0 - 2))
                    continue
                box = (x0, y0, x1, y1)
                ym = (y0 + y1) // 2
                put(x0, y0, x1, y1, lensc if self.lens else fc, box)
                if style == "squint":                      # narrowed behind his glasses
                    put(x0, y0, x1, y0, (150, 162, 180, 255), box)
                    put(x0, ym, x1, ym, sock, box)
                    put(x1 - 2, ym, x1 - 1, ym, teal, box)
                elif style == "specs":                     # round and prim behind hers
                    put(x1 - 2, ym, x1 - 1, ym + 1, sock, box)
                    put(x1 - 1, ym, x1 - 1, ym + 1, teal, box)
                elif style == "wide":                      # big, eager
                    put(x0, y0, x1, y1, (236, 242, 240, 255), box)
                    put(x0, y0, x1, y0, ink, box)
                    put(x1 - 1, ym, x1, ym + 1, sock, box)
                    put(x1 - 1, ym, x1 - 1, ym + 1, teal, box)
                elif style == "narrow":                    # a level, measuring look
                    put(x0, y0, x1, y0, sock, box)
                    put(x1 - 1, y0, x1, y0, teal, box)
                    put(x0, y0, x0, y0, ink, box)
                elif style == "round":                     # small and round
                    put(x1 - 1, ym, x1, ym + 1, sock, box)
                    put(x1, ym, x1, ym, teal, box)
                    put(x1 - 1, ym - 1, x1, ym - 1, ink, box)
                elif style == "sly":                       # half-lidded
                    put(x0, y0, x1, y0, ink, box)
                    put(x0 + 1, y0 + 1, x1, y0 + 1, sock, box)
                    put(x1 - 1, y0 + 1, x1, y0 + 1, teal, box)
                else:                                      # stern: a heavy lid over a small hard light, a bag under it
                    put(x0, y0, x1, y0, ink, box)
                    put(x0, y0 + 1, x1, y0 + 1, sock, box)
                    put(x1 - 2, y0 + 1, x1 - 1, y0 + 1, teal, box)
                    put(x1 - 1, y0 + 1, x1 - 1, y0 + 1, (226, 255, 250, 255), box)
                    put(x0 + 1, y0 + 2, x1 - 1, y0 + 2, (*skin_sh, 255), box)
        if mouth and not deep:
            mx, my = self.mouth_at
            if self.yell is not None and mouth in ("open", "yell", "o"):
                patch, px_, py_ = self.yell
                a[py_:py_ + patch.shape[0], px_:px_ + patch.shape[1]] = patch
            elif mouth in ("open", "yell", "huge"):
                wdt = 3 if mouth != "open" else 2
                a[my, mx:mx + wdt] = (112, 44, 44, 255)
                a[my + 1, mx:mx + wdt] = (*INK, 255)
                if mouth == "yell":
                    a[my - 1, mx:mx + wdt] = (112, 44, 44, 255)
            if mouth in ("open", "yell") and self.big:     # a boss's mouth: wider, a tongue
                a[my - 1:my + 2, mx:mx + 6] = (112, 44, 44, 255)
                a[my + 2, mx:mx + 6] = (*INK, 255)
                if mouth == "yell":
                    a[my - 1, mx + 1:mx + 5] = (250, 250, 246, 255)
                    a[my + 1, mx + 2:mx + 5] = (232, 110, 120, 255)
            if mouth == "huge" and self.big:               # the roar: the jaw dropped, teeth, a tongue
                a[my - 3:my + 4, mx - 1:mx + 8] = (112, 44, 44, 255)
                a[my - 4, mx - 1:mx + 8] = (*INK, 255)
                a[my + 4, mx:mx + 7] = (*INK, 255)
                a[my - 3, mx:mx + 7] = (250, 250, 246, 255)
                a[my + 2:my + 4, mx + 1:mx + 6] = (232, 110, 120, 255)
                a[my + 3, mx - 1] = (*INK, 255); a[my + 3, mx + 7] = (*INK, 255)
            elif mouth == "huge":                          # a yell that takes half the face
                a[my - 2:my + 2, mx - 1:mx + 3] = (112, 44, 44, 255)
                a[my - 3, mx - 1:mx + 3] = (*INK, 255)
                a[my + 2, mx - 1:mx + 3] = (*INK, 255)
                a[my + 1, mx:mx + 2] = (232, 110, 120, 255)
                a[my - 2, mx:mx + 2] = (250, 250, 246, 255)
            elif mouth == "o" and self.yell is None:       # a round O
                a[my - 1:my + 2, mx:mx + 2] = (*INK, 255)
                a[my, mx:mx + 2] = (112, 44, 44, 255)
            elif mouth == "puff":
                a[my, mx + 1] = (112, 44, 44, 255)
                a[my - 1:my + 1, mx - 3:mx - 1] = (255, 140, 120, 255)
                a[my - 1:my + 1, mx + 3:mx + 5] = (255, 140, 120, 255)
        return a


_HEADS = {}


def head_of(name, stage):
    if (name, stage) not in _HEADS:
        _HEADS[(name, stage)] = Head(name, stage)
    return _HEADS[(name, stage)]


CAP = (52, 196, 104)
CAP_SH = (30, 136, 84)
CAP_HI = (150, 240, 170)


def cap_image():
    """The Intern's cap from its map, outlined."""
    rows = HD.rows_of(HD.CAP)
    a = np.zeros((len(rows) + 2, max(len(r) for r in rows) + 6, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch_ in enumerate(r):
            if ch_ != ".":
                a[y + 1, x + 3] = (*HD.CAP_PAL[ch_], 255)
    return outline(a)


def with_cap(head_img, off, lift_=0):
    a = head_img.copy()
    pl, pt = HD.PAD[0], HD.PAD[1]
    over(a, cap_image(), pl + HD.CAP_AT[0] - 3, pt + HD.CAP_AT[1] - 1 - lift_)
    return a, 0, 0


# ------------------------------------------------------------------ held things
def lay(fn):
    a = blank()
    fn(a)
    return outline(a)


def bare(fn):
    a = blank()
    fn(a)
    return a


def t_tray(x, y, cups=2, pitch=0, jig=0):
    """The tray seen edge on: a board two pixels thick. `pitch`: thrown and turning in the air, the
    board drawn as a sloping line (only ever off the hands; in a hand it is level)."""
    def draw(a):
        for i in range(-5, 7):
            yy = y + int(round(pitch * i / 6))
            rect(a, x + i, yy, x + i, yy + 1, (206, 150, 84))
            px(a, x + i, yy + 1, (156, 104, 58))
        for n, cx_ in enumerate((-4, 2)[:cups]):
            yy = y + int(round(pitch * (cx_ + 1) / 6)) - (jig if n == 1 else 0)
            rect(a, x + cx_, yy - 4, x + cx_ + 2, yy - 1, (244, 244, 238))
            rect(a, x + cx_, yy - 5, x + cx_ + 2, yy - 5, (128, 80, 48))
            rect(a, x + cx_, yy - 2, x + cx_ + 2, yy - 2, (232, 122, 60))
    return lay(draw)


def t_tray_side(x, y, h=9):
    def draw(a):
        rect(a, x, y, x + 1, y + h, (206, 150, 84))
        rect(a, x, y, x, y + h, (156, 104, 58))
    return lay(draw)


def t_cup(x, y, lying=0):
    def draw(a):
        if lying:
            rect(a, x, y, x + 3, y + 2, (244, 244, 238))
            rect(a, x + (4 if lying > 0 else -1), y, x + (4 if lying > 0 else -1), y + 2, (128, 80, 48))
            rect(a, x + 1, y, x + 1, y + 2, (232, 122, 60))
        else:
            rect(a, x, y, x + 2, y + 3, (244, 244, 238))
            rect(a, x, y - 1, x + 2, y - 1, (128, 80, 48))
            rect(a, x, y + 2, x + 2, y + 2, (232, 122, 60))
    return lay(draw)


def t_blob(x, y, s=2):
    def draw(a):
        rect(a, x, y, x + s - 1, y + s - 1, (150, 86, 44))
        px(a, x, y, (222, 160, 96))
    return lay(draw)


def t_clipboard(x, y, flat=False, thumb=True, big=False):
    """A clipboard, centre near (x, y). `big`: the Project Manager's own, large and light.
    `flat`: on its long side (dropped, or turning in the air), drawn as such."""
    if big and flat:
        def drawf(a):
            rect(a, x - 6, y - 4, x + 5, y + 4, (236, 214, 150))
            rect(a, x - 5, y - 3, x + 4, y + 3, (252, 250, 240))
            for i in (-3, -1, 1, 3):
                rect(a, x + i, y - 2, x + i, y + 1 + (i % 4 == 1), (150, 160, 190))
            rect(a, x - 6, y - 1, x - 6, y + 1, (190, 198, 216))
        return lay(drawf)
    if big:
        def drawb(a):
            for j in range(-6, 6):
                sx = 0
                rect(a, x - 4 + sx, y + j, x + 4 + sx, y + j, (236, 214, 150))
                if -5 <= j <= 4:
                    rect(a, x - 3 + sx, y + j, x + 3 + sx, y + j, (252, 250, 240))
                if j in (-3, -1, 1, 3):
                    rect(a, x - 2 + sx, y + j, x + 1 + sx + (j % 4 == 1), y + j, (150, 160, 190))
                if j == -6:
                    rect(a, x - 1 + sx, y + j, x + 1 + sx, y + j, (190, 198, 216))
            if thumb:
                rect(a, x - 4, y + 2, x - 3, y + 3, SKINS[0][0])
        return lay(drawb)

    def draw(a):
        for j in range(-5, 4):
            sx = 0
            rect(a, x - 3 + sx, y + j, x + 3 + sx, y + j, (150, 100, 60))
            if -4 <= j <= 2:
                rect(a, x - 2 + sx, y + j, x + 2 + sx, y + j, (240, 236, 218))
            if j in (-2, 0):
                rect(a, x - 1 + sx, y + j, x + 1 + sx, y + j, (150, 156, 170))
            if j == -5:
                rect(a, x - 1 + sx, y + j, x + 1 + sx, y + j, (172, 180, 198))
        if thumb:
            rect(a, x - 3, y + 2, x - 2, y + 3, SKINS[0][0])
    return lay(draw)


def t_ticket(x, y, big=False):
    def draw(a):
        if big:
            rect(a, x - 4, y - 3, x + 4, y + 2, MAGENTA)
            rect(a, x - 3, y - 2, x + 3, y + 1, PAPER)
            rect(a, x - 2, y - 1, x + 2, y - 1, (255, 150, 196))
            rect(a, x - 2, y + 1, x + 1, y + 1, (255, 150, 196))
        else:
            rect(a, x - 2, y - 2, x + 3, y + 1, MAGENTA)
            rect(a, x - 1, y - 1, x + 2, y - 1, (255, 214, 232))
            px(a, x + 3, y - 2, (255, 150, 196))
    return lay(draw)


def t_receipt(x, y, n=10, wave=1, flat=False):
    """The Customer's complaint: a long till slip with a red stamp, hanging from (x, y) or flying."""
    def draw(a):
        for i in range(n):
            if flat:
                sx = x + i
                sy = y + (1 if (i // 3) % 2 else 0) * wave
                rect(a, sx, sy - 2, sx, sy + 2, PAPER)
                if i % 2 == 0 and i:
                    rect(a, sx, sy - 1, sx, sy + (0 if i % 4 else 1), (255, 150, 196))
            else:
                sx = x + (1 if (i // 3) % 2 else 0) * wave
                sy = y + i
                rect(a, sx - 2, sy, sx + 2, sy, PAPER)
                if i % 2 == 1:
                    rect(a, sx - 1, sy, sx + (0 if i % 4 == 1 else 1), sy, (255, 150, 196))
        if flat:
            rect(a, x + 1, y - 1, x + 2, y, MAGENTA)
        else:
            rect(a, x - 1, y + 1, x, y + 2, MAGENTA)
    return lay(draw)


def t_hourglass(x, y, big=False, lying=False, sand=0):
    """The Scrum Master's timebox: an hourglass, centre (x, y)."""
    wood, glass, amber, amber_d = (190, 120, 62), (214, 228, 244), (255, 196, 60), (214, 140, 40)
    hw, hh = (4, 6) if big else (3, 4)

    def draw(a):
        def p(u, v, col):                 # u across, v along the axis
            if lying:
                px(a, x + v, y + u, col)
            else:
                px(a, x + u, y + v, col)
        for v in range(-hh, hh + 1):
            wd = hw if abs(v) == hh else max(1, int(round((hw - 1) * abs(v) / (hh - 1))) if hh > 1 else 1)
            for u in range(-wd, wd + 1):
                if abs(v) == hh:
                    col = wood
                else:
                    filled = (v > 0 and v >= hh - 1 - (hh - 2) * (1 - sand)) or (v < 0 and -v <= (hh - 1) * sand and abs(u) < wd)
                    col = amber if filled else glass
                    if filled and u == -wd + 1:
                        col = amber_d
                p(u, v, col)
        p(0, 0, amber)
    return lay(draw)


NOTE_COLS = [((255, 222, 84), (214, 168, 40)), ((255, 122, 172), (206, 70, 124)), ((255, 164, 72), (214, 110, 36)),
             ((255, 240, 150), (214, 190, 90)), ((255, 170, 210), (214, 110, 160))]


def t_notes(x, y, pts=((0, 0),), s=4, cols=NOTE_COLS):
    """Sticky notes (squares) at offsets from (x, y)."""
    def draw(a):
        for i, (dx, dy) in enumerate(pts):
            c, d = cols[i % len(cols)]
            rect(a, x + dx, y + dy, x + dx + s - 1, y + dy + s - 1, c)
            rect(a, x + dx, y + dy + s - 1, x + dx + s - 1, y + dy + s - 1, d)
            px(a, x + dx + s - 1, y + dy, (255, 255, 240))
    return lay(draw)


def t_sheets(x, y, pts=((0, 0),), w=5, h=6, band=None):
    """Paper sheets (memos, forms) at offsets from (x, y); `band` colours a header strip."""
    def draw(a):
        for i, (dx, dy) in enumerate(pts):
            rect(a, x + dx, y + dy, x + dx + w - 1, y + dy + h - 1, PAPER)
            if band:
                rect(a, x + dx, y + dy, x + dx + w - 1, y + dy, band)
            for j in range(2, h - 1, 2):
                rect(a, x + dx + 1, y + dy + j, x + dx + w - 2 - (j // 2) % 2, y + dy + j, (164, 170, 190))
    return lay(draw)


def t_phone(x, y, lying=False):
    def draw(a):
        if lying:
            rect(a, x - 3, y - 1, x + 3, y + 1, (58, 62, 92))
            rect(a, x - 2, y - 1, x + 2, y, (255, 246, 214))
        else:
            rect(a, x - 1, y - 3, x + 2, y + 3, (58, 62, 92))
            rect(a, x, y - 2, x + 1, y + 1, (255, 246, 214))
            px(a, x, y - 2, (255, 255, 255))
    return lay(draw)


def t_card(x, y):
    def draw(a):
        rect(a, x - 2, y - 2, x + 3, y + 1, PAPER)
        rect(a, x - 1, y - 1, x + 1, y - 1, (240, 180, 60))
        rect(a, x - 1, y + 1, x + 2, y + 1, (164, 170, 190))
    return lay(draw)


def t_mug(x, y, tip=0, lying=False):
    def draw(a):
        if lying:                        # (anim pass round 5: dropped, on its side, the mouth to the back, a little spill)
            rect(a, x - 2, y - 1, x + 2, y + 2, (246, 246, 240))
            rect(a, x - 2, y - 1, x - 2, y + 2, (128, 80, 48))
            rect(a, x, y - 1, x, y + 2, (214, 60, 70))
            rect(a, x - 1, y - 3, x + 1, y - 2, (246, 246, 240))
            px(a, x, y - 2, INK)
            rect(a, x - 5, y + 2, x - 3, y + 2, (150, 86, 44))
            return
        rect(a, x - 2, y - 2, x + 1, y + 2, (246, 246, 240))
        rect(a, x - 2, y - 2, x + 1, y - 2, (128, 80, 48))
        rect(a, x - 2, y, x + 1, y, (214, 60, 70))
        rect(a, x + 2, y - 1, x + 3, y + 1, (246, 246, 240))
        px(a, x + 2, y, INK)
        if tip:
            rect(a, x - 4, y - 4, x - 3, y - 3, (150, 86, 44))
            px(a, x - 6, y - 6, (150, 86, 44))
    return lay(draw)


BINDER = (72, 118, 226)
BINDER_SH = (44, 76, 160)


def t_binder(x, y, big=False, flat=False, huge=False):
    """HR's binder, centre (x, y): a thick cover, white pages on the open side, a blank label."""
    w, h = (8, 10) if huge else (6, 7) if big else (4, 5)

    def draw(a):
        if flat:                         # lying on the floor, seen from the side
            rect(a, x - h, y - 3, x + h, y, BINDER)
            rect(a, x - h + 1, y - 2, x + h, y - 1, PAPER)
            rect(a, x - h, y - 3, x - h, y, BINDER_SH)
            return
        rect(a, x - w, y - h, x + w, y + h, BINDER)
        rect(a, x - w, y - h, x - w + 1, y + h, BINDER_SH)
        rect(a, x + w - 1, y - h + 1, x + w, y + h - 1, PAPER)
        rect(a, x - w + 3, y - h + 2, x + w - 3, y - h + 4, (250, 250, 246))
        px(a, x - w, y, (214, 220, 240))
    return lay(draw)


def t_bell(x, y, swing=0):
    gold, gold_d = (255, 206, 72), (204, 140, 40)

    def draw(a):
        rect(a, x - 1, y - 5, x, y - 3, (120, 80, 60))
        for j, hw in enumerate((1, 2, 3, 3)):
            sx = int(round(swing * (j + 1) / 4))
            rect(a, x - hw + sx, y - 2 + j, x + hw - 1 + sx, y - 2 + j, gold)
            px(a, x - hw + sx, y - 2 + j, gold_d)
        px(a, x + swing + (1 if swing >= 0 else -2), y + 2, (120, 80, 60))
        px(a, x, y - 1, (255, 250, 210))
    return lay(draw)


def t_puffs(x, y, pts=(), col=(226, 232, 244)):
    def draw(a):
        for (dx, dy, s) in pts:
            rect(a, x + dx, y + dy, x + dx + s - 1, y + dy + s - 1, col)
    return bare(draw)


def t_lines(x, y, pts=(), col=PAPER):
    """Short motion lines: (dx, dy, length, vertical)."""
    def draw(a):
        for (dx, dy, n, vert) in pts:
            if vert:
                rect(a, x + dx, y + dy, x + dx, y + dy + n - 1, col)
            else:
                rect(a, x + dx, y + dy, x + dx + n - 1, y + dy, col)
    return bare(draw)


def t_stars(x, y, pts=((0, 0),), col=(255, 236, 130)):
    """Small four-point sparks (dizzy stars, a ring of a bell, an impact)."""
    def draw(a):
        for (dx, dy) in pts:
            rect(a, x + dx - 1, y + dy, x + dx + 1, y + dy, (255, 255, 255))
            rect(a, x + dx, y + dy - 1, x + dx, y + dy + 1, (255, 255, 255))
            for (u, v) in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                px(a, x + dx + u, y + dy + v, col)
    return lay(draw)


def t_arc(x, y, r=12, a0=-150, a1=-20, col=(255, 255, 255), dim=None):
    """A smear of motion: an arc round (x, y) from angle a0 to a1 (degrees, 0 = right, up is
    negative), one pixel at its tail and three at its head, in a light tint (`col`; `dim` its tail)."""
    def draw(a):
        n = max(12, int(abs(a1 - a0) / 2))
        for i in range(n + 1):
            t = i / n
            ang = math.radians(a0 + (a1 - a0) * t)
            wd = 1 + int(t * 2.7)
            X, Y = int(round(x + r * math.cos(ang))), int(round(y + r * math.sin(ang)))
            lo = (wd - 1) // 2
            rect(a, X - lo, Y - lo, X - lo + wd - 1, Y - lo + wd - 1, (dim or col) if t < 0.3 else col)
    return bare(draw)


def t_swirl(x, y):
    """Dizzy: a small swirl with two stars, over a head."""
    def draw(a):
        c = (255, 236, 130)
        for (dx, dy) in ((-4, 0), (-3, -1), (-2, -2), (-1, -2), (0, -2), (1, -2), (2, -1), (3, 0), (2, 1), (1, 1), (0, 1), (-1, 0)):
            px(a, x + dx, y + dy, c)
        for (dx, dy) in ((-3, 0), (-2, -1), (-1, -1), (0, -1), (1, -1), (2, 0)):
            px(a, x + dx, y + dy, (255, 255, 255))
        for (sx, sy) in ((-9, -1), (8, -4), (1, -7)):        # three stars, big enough to read at 1x
            rect(a, x + sx - 1, y + sy, x + sx + 1, y + sy, (255, 255, 255))
            rect(a, x + sx, y + sy - 1, x + sx, y + sy + 1, (255, 255, 255))
            for (u, v) in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                px(a, x + sx + u, y + sy + v, c)
    return lay(draw)


def t_zaps(x, y):
    """Static: short zigzag sparks round the shoulders of a figure in a rage."""
    def draw(a):
        for (ox, oy, flip) in ((-15, -6, 1), (13, -8, -1), (-16, 8, -1), (14, 7, 1), (-2, -20, 1)):
            c = (255, 244, 170)
            pts = ((0, 0), (1, 1), (0, 2), (1, 3), (2, 4)) if flip > 0 else ((2, 0), (1, 1), (2, 2), (1, 3), (0, 4))
            for i, (dx, dy) in enumerate(pts):
                px(a, x + ox + dx, y + oy + dy, (255, 255, 255) if i in (1, 3) else c)
    return bare(draw)


def t_stack(x, y, tall=False):
    """The Manager's stack of memos under his arm; `tall`: a pile from the hip to the chin."""
    if tall:
        def drawt(a):
            rect(a, x - 5, y - 12, x + 5, y + 12, PAPER)
            for j in range(-11, 12, 2):
                rect(a, x - 5, y + j, x + 5 - (j % 4 == 1), y + j, (176, 182, 204))
            rect(a, x - 5, y - 12, x - 4, y + 12, (214, 60, 70))
            rect(a, x - 3, y - 14, x + 4, y - 13, PAPER)        # a loose sheet on top
            rect(a, x + 2, y + 3, x + 6, y + 4, (255, 222, 84)) # a sticky tab
        return lay(drawt)

    def draw(a):
        rect(a, x - 4, y - 3, x + 4, y + 3, PAPER)
        for j in (-2, 0, 2):
            rect(a, x - 4, y + j, x + 4, y + j, (176, 182, 204))
        rect(a, x - 4, y - 3, x - 3, y + 3, (214, 60, 70))
    return lay(draw)


def t_cap(x, y):
    a = blank()
    c = cap_image()
    over(a, c, Cell.M + x - 14, Cell.M + y - 4)
    return a


def t_watch(x, y):
    return bare(lambda a: (rect(a, x, y, x + 1, y + 1, (255, 208, 70)), px(a, x, y, (255, 250, 200))))


THINGS = dict(tray=t_tray, tray_side=t_tray_side, cup=t_cup, blob=t_blob, clipboard=t_clipboard, ticket=t_ticket,
              receipt=t_receipt, hourglass=t_hourglass, notes=t_notes, sheets=t_sheets, phone=t_phone, card=t_card,
              mug=t_mug, binder=t_binder, bell=t_bell, puffs=t_puffs, lines=t_lines, stars=t_stars, cap=t_cap,
              watch=t_watch, arc=t_arc, swirl=t_swirl, zaps=t_zaps, stack=t_stack)
FX = {"puffs", "lines", "stars", "arc", "swirl", "zaps", "cloud", "blob"}    # never inside a tell contour
GLOW_THINGS = set()             # (floor 15) things whose teal is a possessed eye: kept out of the stray-glow clamp


def T(kind, at="s", x=0, y=0, z=75, **kw):
    """A thing in a pose: anchored at the shoulders "s", a hand "a"/"b" or the floor "f"."""
    return dict(kind=kind, at=at, x=x, y=y, z=z, kw=kw)


# ------------------------------------------------------------------ the part rig
class Char:
    def __init__(self, **kw):
        self.s, self.arm_w, self.belly, self.hair = 1.0, 3, 0, 0
        self.__dict__.update(kw)


def draw_leg(ch, hip, foot_x, lift_, shoe, shade, cx, toes=0, straight=False):
    a = blank()
    G = Cell.GROUND
    sh = ch.shoe_h
    ay = G - sh + 1 - lift_ - toes
    ankle = (cx + foot_x, ay - 1)
    seg = ch.leg / 2 + 0.6
    # `straight` (anim pass round 5, the Manager's stiff walk): the knee locked, the leg one bar
    knee = ((hip[0] + ankle[0]) / 2, (hip[1] + ankle[1]) / 2) if straight else two_bone(hip, ankle, seg, (1, -0.2))
    col = ch.pants_sh if shade else ch.pants
    w = ch.leg_w
    thick(a, hip, knee, w, col)
    thick(a, knee, ankle, w, col)
    ax = cx + foot_x
    sc = ch.shoe_sh if shade else ch.shoe
    lo = (w - 1) // 2
    M = Cell.M
    if shoe == "front":                         # seen from the front: a blunt toe as wide as the leg and a bit more
        x0, x1 = ax - lo - 1, ax - lo + w
        rect(a, x0, ay, x1, ay + sh - 1, sc)
        rect(a, x0, ay + sh - 1, x1, ay + sh - 1, ch.sole)
        rect(a, x0 + 1, ay, x0 + 2, ay, ch.shoe_hi)
    elif shoe == "down":
        bot = min(ay + sh + 1, G)
        rect(a, ax - lo, ay, ax - lo + 2, bot, sc)
        px(a, ax - lo, bot, ch.sole)
    else:
        x0, x1 = ax - lo, ax - lo + ch.shoe_len - 1
        rect(a, x0, ay, x1, ay + sh - 1, sc)
        rect(a, x0, ay + sh - 1, x1, ay + sh - 1, ch.sole)
        px(a, x1 - 1, ay, ch.shoe_hi)
        if toes:                                # up on the toes: the heel lifted, the toe on the floor
            rect(a, x1 - 2, ay + sh, x1, G, sc)
            rect(a, x1 - 2, G, x1, G, ch.sole)
        if shoe == "up":
            a[ay + M - 1:ay + M + sh - 1, x1 - 1 + M:x1 + M + 1] = a[ay + M:ay + M + sh, x1 - 1 + M:x1 + M + 1]
            a[ay + M + sh - 1, x1 - 1 + M:x1 + M + 1] = 0
    return outline(rim(a, [col, sc]))


def draw_arm(ch, shoulder, hand, bend, back, kind, skin):
    a = blank()
    el = two_bone(shoulder, hand, ch.arm / 2, bend)
    col = ch.top_sh if back else tone(ch.sleeve, 0.45)
    w = ch.arm_w
    thick(a, shoulder, el, w, col)
    thick(a, el, hand, w, col)
    hx, hy = int(round(hand[0])), int(round(hand[1]))
    if getattr(ch, "cut", None) and w >= 5:              # a sleeve with cloth in it: a crease cluster in the crook of the elbow
        ux, uy = el[0] - shoulder[0], el[1] - shoulder[1]
        vx, vy = hand[0] - el[0], hand[1] - el[1]
        lu, lv = math.hypot(ux, uy) or 1.0, math.hypot(vx, vy) or 1.0
        if lu > 3 and lv > 3:
            ix, iy = vx / lv - ux / lu, vy / lv - uy / lu      # toward the inside of the bend
            li = math.hypot(ix, iy)
            crease = tone(col, -1.3)
            SHADES.add(crease)
            if li > 0.35:
                ix, iy = ix / li, iy / li
                for k in range(0, max(2, w // 2)):
                    px(a, el[0] + ix * k, el[1] + iy * k, crease, True)
                px(a, el[0] + ix + ux / lu, el[1] + iy + uy / lu, crease, True)
            else:                                        # a straight, hanging sleeve: one short crease across it at the elbow
                for k in range(-(w // 2) + 1, 1):
                    px(a, el[0] - (uy / lu) * k, el[1] + (ux / lu) * k, crease, True)
    cuff = getattr(ch, "cuff", None)
    if cuff and kind != "none":                 # a shirt cuff between the sleeve and the hand
        dl = math.hypot(hand[0] - el[0], hand[1] - el[1]) or 1.0
        qx, qy = hand[0] - (hand[0] - el[0]) / dl * 2, hand[1] - (hand[1] - el[1]) / dl * 2
        thick(a, (qx, qy), (qx, qy), w, tone(cuff, -0.6) if back else cuff)
    sk, sk_sh = skin
    r = 1 if w <= 3 else 2
    if kind != "none":
        rect(a, hx - 1, hy - 1, hx + r, hy + r, sk)
        px(a, hx - 1, hy + r, sk_sh)
        if kind == "point":
            rect(a, hx + r + 1, hy, hx + r + 2, hy, sk)
        elif kind == "point_l":
            rect(a, hx - 3, hy, hx - 2, hy, sk)
        elif kind == "point_up":
            rect(a, hx, hy - 3, hx, hy - 2, sk)
        elif kind == "open":
            px(a, hx + r + 1, hy - 1, sk); px(a, hx + r + 1, hy + 1, sk); px(a, hx, hy - 2, sk)
        elif kind == "open_l":
            px(a, hx - 2, hy - 1, sk); px(a, hx - 2, hy + 1, sk); px(a, hx, hy - 2, sk)
    return outline(rim(a, [col, sk]))


def torso_shape(ch, cx, y0, y1, puff):
    """The torso: rounded shoulders, a width that runs shoulder - waist - hem, and form light from
    the top left in three values (a lit wedge on the near shoulder and chest, the base, a shade
    band down the far side that widens toward the belly, one deeper pixel at the far edge)."""
    t = blank()
    ws, wh, ww = ch.ws, ch.wh, getattr(ch, "ww", None)
    deep = tone(ch.top_sh, -0.8)
    SHADES.update((ch.top_sh, ch.top_hi, deep))
    for y in range(y0, y1 + 1):
        f = (y - y0) / max(y1 - y0, 1)
        if ww is None:
            half = ws + (wh - ws) * f
        elif f < 0.6:
            half = ws + (ww - ws) * (f / 0.6)
        else:
            half = ww + (wh - ww) * ((f - 0.6) / 0.4)
        half += puff * math.sin(math.pi * min(f * 1.25, 1.0)) * 0.5 + puff * 0.25
        x0, x1 = int(round(cx - half)), int(round(cx + half)) - 1
        if y == y0:
            x0 += 2; x1 -= 2
        elif y == y0 + 1:
            x0 += 1; x1 -= 1
        elif y == y1:                                    # the hem's corners rounded
            x0 += 1 + (ch.wh >= 14); x1 -= 1 + (ch.wh >= 14)
        elif y == y1 - 1 and ch.wh >= 14:
            x0 += 1; x1 -= 1
        wd = x1 - x0 + 1
        rect(t, x0, y, x1, y, ch.top)
        sw = max(2, int(round(wd * (0.14 + 0.16 * f))))
        rect(t, x1 - sw + 1, y, x1, y, ch.top_sh)
        px(t, x1, y, deep)
        hw_ = int(round(wd * 0.30 * max(0.0, 1 - f * 1.8)))
        rect(t, x0, y, x0 + max(hw_, 1) - 1, y, ch.top_hi)
    return t


def torso_cut(ch, cx, y0, y1, puff):
    """A tailored torso (round 10: the Manager's suit, the Klant's coat): the outline is drawn
    from a profile `ch.profile` of (height 0-1, half-width on the back side, half-width on the
    front side), so the shoulders slope down from the neck, the back comes in under the arm and
    the belly sits forward of the hips, instead of one rounded box. Shaded in planes with the
    light from the top left: the top of the shoulders and a wedge on the near chest lit, the front
    plane in the base tone, the far side a band of shade that widens over the belly with one
    deeper pixel at its edge. The type's own `detail` adds the fold clusters and breaks the hem."""
    t = blank()
    prof = ch.profile
    deep = tone(ch.top_sh, -0.8)
    SHADES.update((ch.top_sh, ch.top_hi, deep))
    extra = puff - ch.belly
    n = max(y1 - y0, 1)
    for y in range(y0, y1 + 1):
        f = (y - y0) / n
        for (f0, l0, r0), (f1, l1, r1) in zip(prof, prof[1:]):
            if f0 <= f <= f1:
                k = (f - f0) / max(f1 - f0, 1e-6)
                L, R = l0 + (l1 - l0) * k, r0 + (r1 - r0) * k
                break
        sw_ = math.sin(math.pi * min(f * 1.25, 1.0))
        L += extra * (0.4 * sw_ + 0.2)
        R += extra * (0.42 * sw_ + 0.2)
        x0, x1 = int(round(cx - L)), int(round(cx + R)) - 1
        wd = x1 - x0 + 1
        rect(t, x0, y, x1, y, ch.top)
        sw = max(2, int(round(wd * (0.15 + 0.15 * f))))
        if f > 0.12:
            rect(t, x1 - sw + 1, y, x1, y, ch.top_sh)
            px(t, x1, y, deep)
        else:                                            # the top of the shoulders: lit on the near side, plain on the far one
            rect(t, x0, y, x0 + int(wd * 0.55), y, ch.top_hi)
        hw_ = int(round(wd * 0.32 * max(0.0, 1 - f * 1.7)))
        if hw_ > 0:
            rect(t, x0, y, x0 + hw_ - 1, y, ch.top_hi)
    return t


BENDS = {"down": (0, 1), "up": (0, -1), "back": (-1, 0.3), "fwd": (1, 0.3)}
WARN = []


def fit(out, tag):
    """Crop the working canvas to the cell; anything outside is cut and the cut inked."""
    M, CW, CH = Cell.M, Cell.W, Cell.H
    cell = out[M:M + CH, M:M + CW].copy()
    spill = out.copy()
    spill[M:M + CH, M:M + CW] = 0
    if spill[..., 3].any():
        sm = spill[..., 3] > 0
        hit = np.zeros((CH, CW), bool)
        hit[:, 0] = sm[M:M + CH, M - 1]; hit[:, -1] |= sm[M:M + CH, M + CW]
        hit[0, :] |= sm[M - 1, M:M + CW]
        hit &= cell[..., 3] > 0
        cell[hit] = (*INK, 255)
        ys, xs = np.nonzero(sm[:M + CH])            # below the feet only the contour falls off
        solid = sm[:M + CH] & ~(spill[:M + CH, :, :3] == INK).all(-1)
        for tc in TELLS.values():
            solid &= ~(spill[:M + CH, :, :3] == tc).all(-1)
        if solid.sum() > 0:
            ys, xs = np.nonzero(solid)
            WARN.append(f"{tag}: {len(xs)} px outside the cell (x {xs.min() - M}..{xs.max() - M}, "
                        f"y {ys.min() - M}..{ys.max() - M})")
    return cell


LAST = {}


def sel_out(out, keep):
    """Ink stays on the outer silhouette only. Inside the figure a seam between two parts becomes
    a dark shade of the colours next to it, so overlapping limbs and props make no black clumps.
    `keep`: pixels that are left alone (the head from the old strip has its own lines)."""
    solid = out[..., 3] > 0
    ink = solid & (out[..., :3] == INK).all(-1) & ~keep
    inner = ink & ~grow(~solid, True)
    H, W = inner.shape
    seam = np.zeros_like(inner)
    for _ in range(3):
        ys, xs = np.nonzero(inner)
        if not len(ys):
            break
        new = {}
        for y, x in zip(ys, xs):
            cols = []
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and solid[yy, xx] and not ink[yy, xx] and not seam[yy, xx]:
                    cols.append(tuple(int(v) for v in out[yy, xx, :3]))
            if cols:                                    # the darkest thing next to it, a step darker: one tone, not a blend
                d = min(cols, key=lambda c: c[0] * 0.299 + c[1] * 0.587 + c[2] * 0.114)
                new[(y, x)] = tuple(int(v * 0.62) for v in d)
        for (y, x), c in new.items():
            out[y, x, :3] = c
            inner[y, x] = False
            ink[y, x] = False
            seam[y, x] = True
        if not new:
            break
    for comp in components(seam):                       # along one run of seam: its commonest tones only
        count = {}
        for y, x in comp:
            c = tuple(int(v) for v in out[y, x, :3])
            count[c] = count.get(c, 0) + 1
        main = sorted(count, key=lambda c: -count[c])
        for y, x in comp:
            c = tuple(int(v) for v in out[y, x, :3])
            for m in main:
                if sum(abs(a_ - b_) for a_, b_ in zip(m, c)) <= 70:
                    out[y, x, :3] = m
                    SHADES.add(m)
                    break


def contour(out, core, kind):
    """The 1 px tell contour: one closed line round the main silhouette and what it holds; no
    line round loose specks, sparks, dust or the printer's casters."""
    if not kind:
        return
    col = TELLS["shot" if kind is True else kind]
    keep = np.zeros_like(core)
    for comp in components(core):
        if len(comp) >= 14:
            for y, x in comp:
                keep[y, x] = True
    ring = grow(keep) & (out[..., 3] == 0)
    out[ring] = (*col, 255)


def render(ch, stage=0, **p):
    """One frame of a human type. Offsets of hands and things are in the type's own scale."""
    g = lambda k, d: p.get(k, d)
    s = ch.s
    sc = lambda v: int(round(v * s))
    CW, G, M = Cell.W, Cell.GROUND, Cell.M
    plain = g("eyes", "glow") == "plain"
    st = 0 if plain else stage                          # the freed colleague is plain again
    skin = ch.hand_skin if getattr(ch, "hand_skin", None) else SKINS[st]      # (floor 15: Nyarlathotep's gloves)
    bad = {"lean", "tilt", "sway", "rock", "tip"} & set(p)
    assert not bad, f"{ch.name} {p.get('_tag', '?')}: {bad} is gone; pose the body (hipx, bob, drop, shift, hunch, head)"
    SHADES.clear()
    turn = g("turn", False)                             # square to us: the front head, the shirt front in the middle
    cx0 = CW // 2 + g("dx", 0)                          # the floor under the figure: the feet are placed from here
    cx = cx0 + sc(g("hipx", 0))                         # the hips travel over the planted feet
    bob, drop, puff = sc(g("bob", 0)), sc(g("drop", 0)), g("puff", 0) + ch.belly
    hop, toes = g("hop", 0), g("toes", 0)
    hip_y = ch.hip + bob - hop - toes
    y0 = ch.neck + bob + drop - hop - toes
    y1 = hip_y + ch.skirt
    shift = g("shift", 0)                               # the chest a pixel or two off the hips, the whole torso as one upright block
    assert abs(shift) <= 2, "a torso is carried by its hips: move the hips"
    hunch = sc(g("hunch", 0))                           # a stoop: the back rounds over, the front shoulder comes down (drawn, see below)
    tx = cx + shift
    layers = []

    legs = g("legs", {})
    la = tuple(legs.get("a", (-4, 0, "flat")))
    lb = tuple(legs.get("b", (3, 0, "flat")))
    la = la + ("flat",) * (3 - len(la))
    lb = lb + ("flat",) * (3 - len(lb))
    hw = max(2, ch.leg_w // 2)
    lt = getattr(ch, "leg_top", 0)                      # a skirt: the legs come out of the hem
    sk_ = getattr(ch, "stride_k", 1.0)
    fx_of = (lambda v: int(round(v))) if g("feet_px", False) else (lambda v: int(round(sc(v) * sk_)))
    LAST["feet"] = dict(a=fx_of(la[0]), b=fx_of(lb[0]))      # where each foot stands, from the cell's centre (art/v017/stride.py)
    stiff_ = g("stiff", False)
    leg_b = draw_leg(ch, (cx + hw, hip_y + lt), fx_of(lb[0]), sc(lb[1]) + hop, lb[2], True, cx0, toes, stiff_)
    leg_a = draw_leg(ch, (cx - hw, hip_y + lt), fx_of(la[0]), sc(la[1]) + hop, la[2], False, cx0, toes, stiff_)
    if getattr(ch, "leg_hook", None):                   # (R&D floor: a type whose two legs differ, the Synergy)
        leg_a, leg_b = ch.leg_hook("a", leg_a), ch.leg_hook("b", leg_b)
    layers.append((20, leg_b))
    layers.append((30, leg_a))
    if not lt:                                          # the seat: one block from hip to hip, so no leg hangs loose
        seat = blank()
        lo_ = (ch.leg_w - 1) // 2
        rect(seat, cx - hw - lo_, hip_y - 1, cx + hw + ch.leg_w // 2, hip_y + 1 + ch.leg_w // 3, ch.pants)
        rect(seat, cx + hw, hip_y - 1, cx + hw + ch.leg_w // 2, hip_y + 1 + ch.leg_w // 3, ch.pants_sh)
        layers.append((31, outline(seat)))

    ws, wh = ch.ws, ch.wh
    t = (torso_cut if getattr(ch, "cut", None) else torso_shape)(ch, tx, y0, y1, puff)
    ch.detail(t, tx - (2 if turn else 0), y0, y1, hip_y, p, ch)
    flare = int(g("flare", 0))
    if flare and ch.skirt >= 2 and not turn and not getattr(ch, "fitted", False):
        # The anim pass (25 Dec): cloth with weight. The hem of a coat, a jacket or a skirt trails
        # behind the move and swings out when the body drops (overlap): pixels are added at the back
        # edge of the bottom rows, most at the hem, in the edge's own colour and a fold shade; the
        # body itself is not slid (no row moves).
        n_ = min(ch.skirt + 2, 6)
        for k in range(n_):
            y = y1 - k
            ext = flare - k // 2
            if ext <= 0:
                break
            row = t[y + M]
            xs_ = np.nonzero(row[:, 3] > 0)[0]
            if not len(xs_):
                continue
            xl = int(xs_.min())
            col = tuple(int(v) for v in row[min(xl + 1, int(xs_.max())), :3])
            fold = tone(col, -0.7)
            t[y + M, xl - ext:xl] = (*col, 255)
            if ext >= 2:
                t[y + M, xl - ext + 1] = (*fold, 255)
    top_at = lambda x: 0                                # how far the torso's top line lies under the neck at column x
    if hunch:
        # A stooped torso is its own shape, not a copy pushed over: the sides stay upright and
        # the hem level, the top line runs from the high point of the rounded back down to the
        # front shoulder in a curve (and the other way round for a chest thrown out).
        sgn = 1 if hunch > 0 else -1
        back = 3 if abs(hunch) < 6 else ws * 2 // 3     # a deep bow: the high point of the back lies further back
        xs_, span = tx - sgn * back, ws + back + (puff + 1) // 2
        top_at = lambda x: int(round(abs(hunch) * min(max(sgn * (x - xs_) / span, 0.0), 1.0) ** 1.4))
        M_ = Cell.M
        for x in range(tx - 40, tx + 40):
            d = top_at(x)
            if d:
                t[:y0 + d + M_, x + M_] = 0
    layers.append((40, outline(t)))
    tint, tint_d = tone(ch.sleeve, 1.9), tone(ch.sleeve, 0.9)

    arms = g("arms", {})
    gap_ink = np.zeros(t.shape[:2], bool)
    fx_ids = set()
    wsp = ws + (puff + 1) // 2
    hands = {}
    for key, sx in (("b", wsp - 1), ("a", -wsp + 1)):
        spec = dict(ch.arms[key]); spec.update(arms.get(key, {}))
        if "sx" in spec:                                # the shoulder brought round to the front (a throw's strike): the arm
            sx = sc(spec["sx"])                         # leaves the chest there, it does not lie across it
        S = (tx + sx, y0 + 2 + getattr(ch, "sh_drop", 0) + top_at(tx + sx))
        H = (tx + sc(spec["h"][0]), y0 + sc(spec["h"][1]) + g("lag", 0))      # lag: the hands a beat behind the bob
        hands[key] = H
        z = spec.get("z", 70 if key == "a" else 69)
        arm_ = draw_arm(ch, S, H, BENDS[spec.get("el", "down")], z < 40, spec.get("hand", "fist"), skin)
        if getattr(ch, "arm_hook", None):               # (R&D floor: a type whose two sleeves differ, the Synergy)
            arm_ = ch.arm_hook(key, arm_)
        layers.append((z, arm_))
        if getattr(ch, "cut", None) and z >= 40 and H[1] - S[1] >= 5:      # a hanging arm stands off the body: its line stays ink
            am = (arm_[..., :3] == INK).all(-1) & (arm_[..., 3] > 0)
            am[:int(S[1]) + 3 + M] = False
            am[int(H[1]) - 1 + M:] = False
            gap_ink |= am
        if "smear" in spec:                             # where the hand came from: the limb stretched along its path
            fx, fy = spec["smear"]
            F0 = (tx + sc(fx), y0 + sc(fy))
            sm = smear_arc(S, F0, H, tint, tint_d, s)
            layers.append((45, sm))                     # over the torso, behind the head: the face stays clear
            fx_ids.add(id(sm))

    hd = head_of(g("head_name", None) or ch.name + ("_turn" if turn else ""), st)      # (head_name: floor 15's back view)
    hx_, hy_ = g("head", (0, 0))
    hx_, hy_ = sc(hx_), sc(hy_)
    img = hd.variant(g("eyes", "glow"), g("mouth", None))
    ox = oy = 0
    if ch.name == "stagiair" and g("cap", True) and not turn:
        img, ox, oy = with_cap(img, hd.off, g("cap_lift", 0))
    H_ = blank()                                        # the head: whole, its pixels intact, carried by the neck
    ax, ay = hd.anchor
    if not g("nohead", False):                          # (floor 15: the empty suit of a freed Nyarlathotep has none)
        over(H_, img, M + tx + hx_ - ax - ox, M + y0 + 1 + hy_ - ay - oy)
        layers.append((60, H_))
        LAST["head_bottom"] = int(np.nonzero(H_[..., 3].any(1))[0].max()) - M      # the death glitch leaves the head whole
    if hy_ < 0 or abs(hx_) >= 3:                        # the neck shows when the head lifts or reaches off the shoulders
        nk = blank()
        thick(nk, (tx + int(round(hx_ * 0.7)), y0 + hy_ - 1), (tx + int(round(hx_ * 0.3)), y0 + 2), max(3, ws // 2), skin[1])
        layers.append((39, outline(nk)))
    vol = None
    if ch.hair:                                         # big hair: more volume behind the head
        hy, hx = np.nonzero(H_[..., 3])
        top = hy.min()
        hp = H_[(H_[..., 3] > 0) & (H_[..., 0] > 150) & (H_[..., 1] < 125) & (H_[..., 2] < 100)]
        base = tuple(int(v) for v in np.median(hp[:, :3], axis=0)) if len(hp) > 20 else (206, 78, 40)
        shade = tuple(int(v * 0.74) for v in base)
        vol = blank()
        n = ch.hair
        xc, hw_ = (hx.min() + hx.max()) / 2 - M, (hx.max() - hx.min()) / 2 + n
        yc, hh_ = top - M + 12, 12 + n
        for yy in range(int(yc - hh_), int(yc + hh_ * 0.7)):
            f = (yy - yc) / hh_
            half = hw_ * math.sqrt(max(0.0, 1 - f * f)) + ((yy // 2) % 2)
            rect(vol, xc - half, yy, xc + half, yy, base)
            rect(vol, xc - half, yy, xc - half + 2, yy, shade)
        layers.append((58, outline(vol)))

    glow_ids = set()
    for th in g("things", []):
        at = th["at"]
        if at == "s":
            bx, by = tx + sc(th["x"]), y0 + sc(th["y"]) + g("lag", 0)
        elif at == "f":
            bx, by = cx0 + th["x"], G + th["y"]
        elif at == "h":                                   # the top of the head
            bx, by = tx + hx_ + th["x"], y0 + 1 + hy_ - (ay - hd.top) + th["y"]
        else:
            bx, by = hands[at][0] + th["x"], hands[at][1] + th["y"]
        kw_ = th["kw"]
        if th["kind"] == "arc" and "col" not in kw_:    # a strike's smear: a light tint of the type's colour
            kw_ = dict(kw_, col=tint, dim=tint_d)
        lyr = THINGS[th["kind"]](int(round(bx)), int(round(by)), **kw_)
        layers.append((th["z"], lyr))
        if th["kind"] in FX:
            fx_ids.add(id(lyr))
        if th["kind"] in GLOW_THINGS:                   # (floor 15: a mask's eyeholes may show the possessed teal)
            glow_ids.add(id(lyr))

    out = blank()
    core = np.zeros(out.shape[:2], bool)
    from_head = np.zeros(out.shape[:2], bool)
    for z, lyr in sorted(layers, key=lambda q: q[0]):
        over(out, lyr)
        m = lyr[..., 3] > 0
        from_head[m] = (lyr is H_) or id(lyr) in glow_ids
        if id(lyr) not in fx_ids:
            core |= m
    LAST["hands"] = {k: (int(round(v[0])), int(round(v[1]))) for k, v in hands.items()}
    gap_ink &= (out[..., :3] == INK).all(-1)             # (only where that line is still on top)
    sel_out(out, from_head | gap_ink)
    tidy(out, from_head)
    if vol is not None:                                 # the head's own ink where it lies on the big hair: a seam, not a ring
        solid = out[..., 3] > 0
        hm_ = H_[..., 3] > 0
        hair_ = hm_ & (H_[..., 0] > 120) & (H_[..., 1] < 125) & (H_[..., 2] < 100)
        seam = hm_ & grow(~hm_, False) & (lum(out) < 80) & ~grow(~solid, True) & grow((vol[..., 3] > 0) & ~hm_, False) \
            & grow(hair_, True)
        out[seam] = (*shade, 255)
    stray = is_glow(out) & ~from_head
    if stray.any():                                     # a lit edge of the body must not fall under the game's glow rule
        out[stray, 2] = np.minimum(out[stray, 2], 126)
    stray = is_glow(out) & ~from_head
    if stray.any():
        WARN.append(f"{ch.name} {p.get('_tag', '?')}: {int(stray.sum())} glow-rule px outside the head")
    contour(out, core, g("tell", None))
    cell = fit(out, f"{ch.name}-c{stage} {p.get('_tag', '?')}")
    hook = getattr(ch, "frame_hook", None)              # (floor 15: Nyarlathotep sinks into the floor and rises out of it)
    return hook(cell, p, stage) if hook else cell


# ------------------------------------------------------------------ the seven human types
def klant_detail(t, cx, y0, y1, hip, p, ch):
    """A short belted trench coat with cloth in it (round 10). Over the planes of `torso_cut`: a
    shirt and tie in the open collar between two lit lapels; a leather belt that pulls the coat
    in, two gathers above it and a row of shade under it; the front panel lapping over, its edge
    a band of shade down to a notch in the hem; a slanted pocket flap; a vent at the back; and on
    each panel of the skirt one fold from the belt to the hem that swings with the leg under it
    (`legs`), a lit ridge beside it, the hem kicked out a pixel on the side a foot is far out."""
    sh, hi, deep = ch.top_sh, ch.top_hi, tone(ch.top_sh, -0.8)
    belt, belt_sh = (132, 88, 52), (94, 60, 42)
    M_ = Cell.M
    cols = lambda y: np.nonzero(t[y + M_, :, 3])[0] - M_
    for i in range(6):                                       # shirt and tie in the open collar
        hw = max(0, 2 - i // 2)
        rect(t, cx + 2 - hw, y0 + i, cx + 2 + hw, y0 + i, (236, 240, 232))
        px(t, cx + 2, y0 + i, (176, 48, 60))
        for k in (1, 2):                                     # the lapels: lit on the near side, in shade on the far one
            px(t, cx + 2 - hw - k, y0 + i, hi, True); px(t, cx + 2 + hw + k, y0 + i, sh if k == 2 else ch.top, True)
    px(t, cx - 2, y0 + 5, sh, True); px(t, cx - 1, y0 + 6, sh, True)      # the near lapel's lower edge: a notch of shade
    by = min(y0 + 9, y1 - 4)
    xs = cols(by)
    if not len(xs):
        return
    for x in cols(by - 1):                                   # the gathers above the belt
        if x in (cx - 6, cx - 5, cx + 7):
            px(t, x, by - 1, sh, True); px(t, x, by - 2, sh, True)
    for x in xs:
        px(t, x, by, belt)
    for x in cols(by + 1):
        px(t, x, by + 1, belt_sh)
    px(t, xs.max(), by, belt_sh)
    rect(t, cx + 1, by, cx + 3, by + 1, (255, 220, 120))     # the buckle
    px(t, cx + 2, by + 1, (196, 150, 70))
    for x in cols(by + 2):                                   # the belt's shadow on the skirt, on the front half
        if x > cx - 2 and tuple(t[by + 2 + M_, x + M_, :3]) == ch.top:
            px(t, x, by + 2, sh)
    legs = p.get("legs", {})
    fa, fb = legs.get("a", (-4, 0))[0], legs.get("b", (3, 0))[0]
    sway = lambda v: max(-2, min(2, int(round(v / 3.0))))
    n = max(y1 - (by + 2), 1)
    for y in range(by + 2, y1 + 1):                          # the skirt
        k = (y - by - 2) / n
        px(t, cx + 3, y, sh, True)                           # the front panel's edge
        xa = cx - 5 + int(round(sway(fa) * k))               # the near panel's fold: it swings with the near leg
        if by + 2 < y < y1:
            px(t, xa, y, sh, True)
    px(t, cx - 10, by + 3, sh, True); px(t, cx - 9, by + 3, sh, True); px(t, cx - 8, by + 3, sh, True)      # the pocket flap
    # the hem, broken: the corners rounded, a notch where the front panel laps over, the vent's line at the back
    xs = cols(y1)
    if len(xs):
        t[y1 + M_, xs.min() + M_] = 0; t[y1 + M_, xs.max() + M_] = 0
        t[y1 + M_, cx + 3 + M_] = 0; t[y1 + M_, cx + 2 + M_] = 0
        px(t, cx + 2, y1 - 1, deep, True); px(t, cx + 3, y1 - 1, deep, True)
        vx = xs.min() + 3
        px(t, vx, y1, sh, True); px(t, vx, y1 - 1, sh, True)
    for i in range(min(p.get("tails", 0), 3)):               # the coat lifting behind him in a dash
        x = (xs.min() if len(xs) else cx - ch.wh) - 1 - i
        rect(t, x, y1 - 4 + i, x, y1 - 1 - i // 2, sh if i == 2 else ch.top)


def stagiair_detail(t, cx, y0, y1, hip, p, ch):
    sh = ch.top_sh
    for x in range(cx - 22, cx + 22):
        px(t, x, y0, sh, True)
        px(t, x, y1, sh, True)
    for y in range(y0, min(y0 + 9, y1)):
        px(t, cx - 4, y, (64, 70, 108), True)
        px(t, cx + 5, y, (64, 70, 108), True)
    for i in range(3):
        px(t, cx - 1 + i, y0 + 1 + i, (52, 206, 120), True)
        px(t, cx + 4 - i, y0 + 1 + i, (52, 206, 120), True)
    rect(t, cx + 1, y0 + 4, cx + 2, y0 + 6, (250, 250, 246))
    px(t, cx + 1, y0 + 4, (52, 206, 120)); px(t, cx + 2, y0 + 4, (52, 206, 120))
    if y1 - y0 > 11:
        for x in range(cx - 2, cx + 4):
            px(t, x, y0 + 10, sh, True)


def pm_detail(t, cx, y0, y1, hip, p, ch):
    white = (246, 246, 250)
    vee = [(cx - 1, cx + 4), (cx, cx + 3), (cx, cx + 3), (cx + 1, cx + 2), (cx + 1, cx + 2)]
    for i, (x0, x1) in enumerate(vee):
        if y0 + i < y1:
            rect(t, x0, y0 + i, x1, y0 + i, white)
            px(t, x0 - 1, y0 + i, ch.top_hi, True); px(t, x1 + 1, y0 + i, ch.top_hi, True)
    coral = (255, 104, 96)
    for i in range(1, 5):
        px(t, cx + 1, y0 + i, coral); px(t, cx + 2, y0 + i, coral)
    rect(t, cx + 1, y0 + 5, cx + 2, y0 + 7, (250, 250, 246))
    px(t, cx + 1, y0 + 5, coral); px(t, cx + 2, y0 + 5, coral)
    px(t, cx + 2, y0 + 10, ch.top_hi, True)
    for x in range(cx - 22, cx + 22):
        px(t, x, y1, ch.top_sh, True)


def scrum_detail(t, cx, y0, y1, hip, p, ch):
    """A hoodie: the hood bunched round the neck, two drawstrings, a pouch with its own shadow, a
    ribbed hem."""
    sh, hi = ch.top_sh, ch.top_hi
    for x in range(cx - 24, cx + 24):
        px(t, x, y0 + 1, sh, True)
        px(t, x, y1, sh, True); px(t, x, y1 - 1, sh, True)
    rect(t, cx - 4, y0, cx + 1, y0, hi)
    for i in range(2, 7):                                    # two drawstrings
        px(t, cx, y0 + i, (244, 244, 236), True)
        px(t, cx + 3, y0 + i - (1 if i > 5 else 0), (244, 244, 236), True)
    py = y0 + (y1 - y0) * 6 // 10
    for x in range(cx - 4, cx + 7):                          # the pouch
        px(t, x, py, sh, True)
    for y in range(py + 1, y1 - 1):
        px(t, cx - 5, y, sh, True); px(t, cx + 7, y, sh, True)
        px(t, cx - 4, y, hi, True)


def recruiter_detail(t, cx, y0, y1, hip, p, ch):
    """A sharp blazer: a white shirt, two lit lapels, a pocket square, one button."""
    white = (248, 248, 250)
    n = y1 - y0
    for i in range(n):
        w_ = 3 if i < n * 6 // 10 else 1
        rect(t, cx + 1, y0 + i, cx + w_, y0 + i, white)
        px(t, cx, y0 + i, ch.top_hi, True); px(t, cx + w_ + 1, y0 + i, ch.top_sh, True)
    for i in range(5):                                       # lapels
        rect(t, cx - 2 - i // 3, y0 + 1 + i, cx - 1, y0 + 1 + i, ch.top_hi)
        px(t, cx + 5 + i // 3, y0 + 1 + i, ch.top_hi, True)
    rect(t, cx - 6, y0 + 4, cx - 4, y0 + 4, (255, 96, 120))   # a pocket square
    px(t, cx + 1, y0 + n * 7 // 10, (255, 240, 170), True)
    for x in range(cx - 24, cx + 24):
        px(t, x, y1, ch.top_sh, True)


def manager_detail(t, cx, y0, y1, hip, p, ch):
    """A big suit with a man in it (round 10). Over the planes of `torso_cut`: a shirt front and
    a red tie under the chin's shadow, two wide lapels (the near one lit, the far one in shade,
    each with a notch) rolling down to the top button; the jacket strained over the belly: pull
    folds fanning from the button, the belly's own shadow under it curving up at the sides; a
    breast pocket with a square; the hem broken: the fronts cut away below the lower button, a
    vent at the back, the back panel a pixel shorter."""
    white, white_sh, red, red_d = (240, 242, 248), (196, 202, 222), (226, 52, 66), (160, 32, 52)
    sh, hi, deep = ch.top_sh, ch.top_hi, tone(ch.top_sh, -0.8)
    M_ = Cell.M
    cols = lambda y: np.nonzero(t[y + M_, :, 3])[0] - M_
    c0 = cx + 2                                              # the front's centre line (3/4 view)
    V = 12                                                   # depth of the shirt's V
    for i in range(V):
        hw = max(0, 5 - (i * 5) // (V - 1))
        rect(t, c0 - hw, y0 + i, c0 + hw, y0 + i, white if i > 1 else white_sh)      # (the chin's shadow on the collar)
        px(t, c0 + hw, y0 + i, white_sh, True)
        for k in range(4):                                   # the lapels: the near one lit with a dark roll line, the far one in shade
            px(t, c0 - hw - 1 - k, y0 + i, (hi, hi, hi, sh)[k], True)
            px(t, c0 + hw + 1 + k, y0 + i, (ch.top, ch.top, sh, deep)[k], True)
    for k in range(3):                                       # the notches
        px(t, c0 - 8 - k, y0 + 4, sh, True); px(t, c0 - 8 - k, y0 + 5, ch.top, True)
        px(t, c0 + 8 + k, y0 + 4, deep, True)
    fly = p.get("tie", 0)
    if fly:                                                  # the tie flying back over the shoulder
        for i in range(9):
            rect(t, c0 - 1 - i, y0 + 2 - (i // 3), c0 - i, y0 + 3 - (i // 3), red if i % 4 else red_d)
    else:
        rect(t, c0 - 1, y0, c0 + 1, y0 + 1, red_d)
        for i in range(2, V + 2):
            rect(t, c0 - 1, y0 + i, c0 + 1, y0 + i, red)
            px(t, c0 + 1, y0 + i, red_d)
        px(t, c0, y0 + V + 2, red_d)
    for y in range(y0 + V + 1, y1):                          # the front edge and two buttons
        px(t, c0 + 2, y, sh, True)
    b1, b2 = y0 + V + 4, y0 + V + 8
    px(t, c0 + 1, b1, hi, True); px(t, c0 + 1, b2, hi, True)
    for (dx_, dy_) in ((-2, -1), (-3, -2), (-4, -2), (-5, -3), (-6, -3)):      # one pull fold from the top button up to the near arm
        if tuple(t[b1 + dy_ + M_, c0 + dx_ + M_, :3]) == ch.top:
            px(t, c0 + dx_, b1 + dy_, sh, True)
    for (dx_, dy_) in ((-4, 2), (-5, 2), (-6, 2), (-7, 3), (-8, 3), (-5, 3), (-6, 3)):      # the light on the round of the belly
        if tuple(t[b1 + dy_ + M_, c0 + dx_ + M_, :3]) == ch.top:
            px(t, c0 + dx_, b1 + dy_, hi, True)
    rect(t, cx - 12, y0 + 8, cx - 9, y0 + 8, white)           # the pocket square
    rect(t, cx - 12, y0 + 9, cx - 9, y0 + 9, sh)
    n = y1 - y0
    for y in range(y0 + n * 3 // 4, y1 + 1):                 # under the belly: a band of shade that curves up at the sides
        xs = cols(y)
        if not len(xs):
            continue
        k = y - (y0 + n * 3 // 4)
        for x in range(xs.min() + max(1, 7 - 2 * k), xs.max() + 1):
            if tuple(t[y + M_, x + M_, :3]) == ch.top:
                px(t, x, y, sh)
    xs = cols(y1)
    if not len(xs):
        return
    for x in range(xs.min(), xs.max() + 1):
        px(t, x, y1, deep, True)
    # the hem, broken: the corners rounded, the fronts cut away under the button, the vent, a shorter back panel
    lo, hi_x = int(xs.min()), int(xs.max())
    for x in (lo, lo + 1, hi_x, hi_x - 1):
        t[y1 + M_, x + M_] = 0
    t[y1 - 1 + M_, lo + M_] = 0; t[y1 - 1 + M_, hi_x + M_] = 0
    for (dx_, dy_) in ((2, 0), (3, 0), (4, 0), (3, -1)):     # the fronts cut away: a notch like a roof
        t[y1 + dy_ + M_, c0 + dx_ + M_] = 0
    px(t, c0 + 1, y1, hi, True)
    vx = lo + 5
    for k in (0, 1, 2):                                      # the vent
        px(t, vx, y1 - k, tone(deep, -1), True)


def hr_detail(t, cx, y0, y1, hip, p, ch):
    """A cardigan in three values over a cream blouse, a fold where it gathers at the waist, and
    a pencil skirt with a lit near edge, a shaded far side and one pleat."""
    cream, cream_sh = (252, 240, 214), (222, 200, 176)
    skirt, skirt_sh, skirt_hi = (112, 76, 128), (76, 50, 92), (150, 108, 164)
    sh, hi, deep = ch.top_sh, ch.top_hi, tone(ch.top_sh, -0.8)
    M_ = Cell.M
    for i in range(8):                                       # the blouse in the cardigan's V
        hw = max(0, 3 - i // 2)
        rect(t, cx + 1 - hw, y0 + i, cx + 2 + hw, y0 + i, cream)
        px(t, cx + 2 + hw, y0 + i, cream_sh, True)
        px(t, cx - hw, y0 + i, hi, True); px(t, cx + 3 + hw, y0 + i, sh, True)
    for i in range(1, 6):                                    # a lanyard and a badge
        px(t, cx - 1 + (i + 1) // 3, y0 + i, (255, 130, 160)); px(t, cx + 4 - (i + 1) // 3, y0 + i, (255, 130, 160))
    rect(t, cx + 1, y0 + 6, cx + 3, y0 + 8, (250, 250, 246))
    px(t, cx + 2, y0 + 7, (255, 130, 160))
    for y in range(y0 + 9, hip):                             # the buttoned front
        px(t, cx + 2, y, sh, True)
    px(t, cx + 1, y0 + 11, hi, True); px(t, cx + 1, hip - 4, hi, True)
    wy = hip - 3                                             # the fold at the waist
    xs = np.nonzero(t[wy + M_, :, 3])[0] - M_
    if len(xs):
        for x in range(xs.min() + 2, xs.max() + 1):
            px(t, x, wy + (1 if x > cx + 4 else 0), sh, True)
        for x in range(xs.min() + 1, cx):
            px(t, x, wy - 1, hi, True)
    for y in range(hip - 1, y1 + 1):
        xs = np.nonzero(t[y + M_, :, 3])[0] - M_
        if not len(xs):
            continue
        xa, xb = xs.min(), xs.max()
        if y == hip - 1:                                     # the cardigan's ribbed hem
            rect(t, xa, y, xb, y, sh)
            continue
        rect(t, xa, y, xb, y, skirt)
        rect(t, xa, y, xa + 1, y, skirt_hi)
        rect(t, xb - (xb - xa) // 4, y, xb, y, skirt_sh)
        if y > hip + 2:
            px(t, cx - 2, y, skirt_sh); px(t, cx - 1, y, skirt_hi)
    for x in range(cx - 28, cx + 28):
        px(t, x, y1, skirt_sh, True)


w = dict
SHOES_W = dict(shoe=(240, 244, 248), shoe_sh=(184, 192, 208), shoe_hi=(255, 255, 255), sole=(120, 130, 156))
# Chunky chibis, each with a body of its own: the Klant wide and heavy, the Stagiair thin and small,
# the Projectmanager tall and upright, the Scrum Master stocky, the Recruiter lanky.
K = Char(name="klant", neck=37, hip=50, skirt=3, ws=9, ww=12, wh=11, belly=1, leg=9, leg_w=5, arm=10, arm_w=4,
         cut="coat", sh_drop=1,                              # (height, half-width at the back, at the front): sloping shoulders, a belted waist, a skirt
         profile=[(0, 5, 5), (0.12, 8, 8), (0.25, 10, 10), (0.48, 11, 12), (0.56, 10, 11), (0.66, 10, 11), (0.8, 12, 13), (1, 12, 13)],
         top=(222, 180, 106), top_sh=(168, 124, 68), top_hi=(248, 216, 150), sleeve=(222, 180, 106),
         pants=(108, 90, 96), pants_sh=(78, 64, 74), shoe=(160, 82, 44), shoe_sh=(120, 60, 36),
         shoe_hi=(214, 126, 74), sole=(70, 40, 30), shoe_h=3, shoe_len=7, detail=klant_detail,
         arms=w(a=w(h=(-13, 9), el="back"), b=w(h=(12, 9), el="fwd")))
S = Char(name="stagiair", neck=41, hip=52, skirt=1, ws=6, wh=6, leg=8, leg_w=3, arm=8,
         top=(214, 220, 234), top_sh=(154, 164, 190), top_hi=(242, 246, 252), sleeve=(214, 220, 234),
         pants=(88, 104, 168), pants_sh=(62, 74, 126), shoe_h=3, shoe_len=5, detail=stagiair_detail,
         arms=w(a=w(h=(4, 7), z=70), b=w(h=(9, 7), z=50)), **SHOES_W)
PM = Char(name="pm", neck=33, hip=48, skirt=1, ws=6, ww=5, wh=6, leg=12, leg_w=3, arm=11,
          top=(80, 108, 196), top_sh=(54, 74, 142), top_hi=(126, 152, 232), sleeve=(80, 108, 196),
          pants=(74, 86, 146), pants_sh=(52, 60, 108), shoe=(214, 60, 90), shoe_sh=(156, 42, 68),
          shoe_hi=(255, 140, 160), sole=(96, 26, 48), shoe_h=3, shoe_len=5, detail=pm_detail,
          arms=w(a=w(h=(-6, 10), el="back"), b=w(h=(3, 7), z=71)))
SC = Char(name="scrum", neck=38, hip=52, skirt=1, ws=10, wh=10, leg=8, leg_w=5, arm=10, arm_w=4,
          top=(64, 168, 92), top_sh=(40, 116, 68), top_hi=(128, 210, 122), sleeve=(64, 168, 92),
          pants=(100, 130, 184), pants_sh=(70, 94, 140), shoe=(170, 96, 50), shoe_sh=(124, 68, 40),
          shoe_hi=(220, 146, 88), sole=(70, 40, 30), shoe_h=3, shoe_len=7, detail=scrum_detail,
          arms=w(a=w(h=(-7, 7), el="back"), b=w(h=(8, 5), el="fwd")))
RC = Char(name="recruiter", neck=33, hip=47, skirt=2, ws=8, ww=6, wh=6, leg=13, leg_w=3, arm=12,
          top=(238, 182, 58), top_sh=(184, 126, 34), top_hi=(255, 226, 130), sleeve=(238, 182, 58),
          pants=(104, 96, 150), pants_sh=(74, 68, 112), shoe_h=3, shoe_len=6, detail=recruiter_detail,
          cuff=(248, 248, 250), arms=w(a=w(h=(-6, 10), el="back"), b=w(h=(5, 5), el="fwd")), **SHOES_W)
# The bosses fill their cell with body, not with head: the head about a third of the figure, the
# weight in the shoulders and the belly, thick limbs, and one oversized thing each.
MG = Char(name="manager", s=1.3, arm_w=6, neck=35, hip=58, skirt=3, ws=18, wh=17, belly=3, leg=17, leg_w=8, arm=17,
          cut="suit", sh_drop=1,                             # sloping shoulders, the back coming in under the arm, the belly forward of the hips
          profile=[(0, 11, 10), (0.08, 16, 15), (0.17, 19, 18), (0.3, 18, 18), (0.5, 17, 20), (0.72, 17, 21), (0.9, 17, 21), (1, 17, 20)],
          top=(96, 102, 134), top_sh=(64, 68, 96), top_hi=(142, 150, 184), sleeve=(96, 102, 134),
          pants=(110, 114, 142), pants_sh=(80, 84, 110), shoe=(108, 72, 64), shoe_sh=(74, 50, 50),
          shoe_hi=(178, 138, 126), sole=(40, 30, 38), shoe_h=4, shoe_len=10, detail=manager_detail,
          cuff=(240, 242, 248), arms=w(a=w(h=(-10, 9), el="back"), b=w(h=(10, 5), el="fwd")))
HR = Char(name="hr", fitted=True, s=1.3, arm_w=5, hair=0, neck=37, hip=55, skirt=10, ws=13, ww=11, wh=13, leg=10, leg_w=5, arm=14,
          leg_top=8, stride_k=0.85,
          top=(176, 84, 136), top_sh=(124, 54, 98), top_hi=(226, 146, 188), sleeve=(176, 84, 136),
          pants=(226, 170, 134), pants_sh=(186, 130, 104), shoe=(110, 74, 126), shoe_sh=(76, 50, 90),
          shoe_hi=(176, 136, 188), sole=(40, 28, 48), shoe_h=3, shoe_len=8, detail=hr_detail,
          arms=w(a=w(h=(-1, 8), z=70), b=w(h=(7, 8), z=71)))


def mrg(base, **ov):
    """A pose from a base pose: `arms` and `legs` merge per limb, `add` appends things."""
    out = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v) for k, v in base.items()}
    for k, v in ov.items():
        if k == "arms":
            arms = {kk: dict(vv) for kk, vv in out.get("arms", {}).items()}
            for kk, vv in v.items():
                arms[kk] = {**arms.get(kk, {}), **vv}
            out["arms"] = arms
        elif k == "legs":
            out["legs"] = {**out.get("legs", {}), **v}
        elif k == "add":
            out["things"] = list(out.get("things", [])) + list(v)
        else:
            out[k] = v
    return out


def mm(*mods):
    """Several override dicts as one (later ones win; `add` lists join)."""
    out = {}
    for m in mods:
        for k, v in (m or {}).items():
            if k == "add":
                out["add"] = list(out.get("add", [])) + list(v)
            elif k in ("arms", "legs") and k in out:
                merged = {kk: dict(vv) if isinstance(vv, dict) else vv for kk, vv in out[k].items()}
                for kk, vv in v.items():
                    merged[kk] = {**merged.get(kk, {}), **vv} if isinstance(vv, dict) else vv
                out[k] = merged
            else:
                out[k] = v
    return out


SWEAT = lambda x=11, y=0: T("puffs", "s", x, y, 80, pts=((0, 0, 2), (3, -2, 2), (6, 0, 1), (4, 2, 1)), col=(206, 226, 255))
DUST = lambda *pts: T("puffs", "f", 0, 0, 80, pts=pts, col=(176, 182, 204))
SPEED = lambda x=-14, y=0: T("lines", "s", x, y, 5, pts=((0, 0, 6, False), (-3, 4, 8, False), (-1, 8, 7, False), (2, 12, 5, False)))
ARC = lambda x, y, r, a0, a1, at="s", z=83: T("arc", at, x, y, z, r=r, a0=a0, a1=a1)
DIZZY = lambda x=0, y=-3: T("swirl", "h", x, y, 82)
SHOCK = lambda x=0, y=0: T("lines", "h", x, y, 82, pts=((-12, 5, 2, False), (-10, 1, 2, True), (0, -2, 2, True),
                                                          (10, 1, 2, True), (11, 5, 2, False)), col=(255, 244, 170))
STATIC = lambda: T("zaps", "s", 0, 0, 84)
IMPACT = lambda x=11, y=4: T("stars", "s", x, y, 82, pts=((0, 0),), col=(255, 255, 255))

# --- the body language per kind of move: three wind-up frames (the first already breaks the idle
# silhouette, the third is held), then the strike, the follow-through and the off-balance recovery.
# Every pose is a body: the feet are planted on the floor (their x is from the cell's centre), the
# hips travel over them (`hipx`) and sink (`bob`: the knees bend), the torso stays an upright block
# on the hips that gets shorter (`drop`) and round-backed (`hunch`) when it stoops, the head sits on
# its neck (`head`), and the arms carry the action. Nothing leans by sliding rows.
FEET = lambda: DUST((-11, -2, 2), (-13, -4, 1), (12, -2, 2), (14, -5, 2), (10, -5, 1))
# the punish window: a stumble. The weight has run past the front foot: the hips are over a bent
# front knee, the back foot is off the floor with its heel up, the back is round, one arm flails up
# behind and the other reaches for balance
RECOVER = w(hipx=3, bob=2, drop=1, hunch=3, head=(3, 3), mouth="o", eyes="wide",
            legs=w(a=(-8, 5, "down"), b=(7, 0)),
            arms=w(a=w(h=(-12, -6), el="up", hand="open_l", z=10), b=w(h=(9, 7), el="fwd", hand="open")),
            things=[SWEAT(-10, -8), SWEAT(12, -4)])
# the charge: he sits back into a crouch on the back foot (hips back and down, the front leg long,
# its toe up), the fists come up; then the hips drive forward over a bent front knee, the back leg
# long behind on its toe, the fist out in front
DASH = [
    w(hipx=-1, bob=2, head=(0, 1), legs=w(a=(-7, 0), b=(7, 0, "up")),
      arms=w(a=w(h=(-10, 6), el="back", z=10), b=w(h=(8, 2), el="fwd"))),
    w(hipx=-3, bob=4, head=(0, 1), legs=w(a=(-8, 0), b=(8, 0, "up")),
      arms=w(a=w(h=(-9, 3), el="back", z=10), b=w(h=(8, -3), el="fwd", z=72)),
      things=[DUST((12, -2, 1), (-11, -1, 1))]),
    w(eyes="angry", tell="body", hipx=-4, bob=5, hunch=2, head=(1, 2), mouth="yell", legs=w(a=(-9, 0), b=(9, 0, "up")),
      arms=w(a=w(h=(-9, 1), el="back", z=10), b=w(h=(9, -6), el="fwd", z=72)), things=[FEET()]),
    w(hipx=3, bob=2, hunch=2, head=(3, 2), mouth="yell", eyes="angry", legs=w(a=(-12, 1, "down"), b=(9, 0)),
      arms=w(a=w(h=(-12, 2), el="up", z=10), b=w(h=(14, 1), el="down", smear=(4, -13))), things=[SPEED(-16, 0)]),
    w(hipx=4, bob=3, drop=2, hunch=4, head=(3, 5), mouth="open", legs=w(a=(-10, 3, "down"), b=(9, 0)),
      arms=w(a=w(h=(-12, -2), el="up", z=10, hand="open_l"), b=w(h=(8, 11), hand="open")), things=[SWEAT(10, -3)]),
    RECOVER,
]
# the throw: the weight goes to the back foot while the throwing arm comes up and over the head,
# the other hand points; then a step through onto the front foot, the arm whipped out
AIMED = [
    w(hipx=-1, legs=w(a=(-6, 0), b=(5, 0)), arms=w(a=w(h=(-12, 2), z=70), b=w(h=(6, 5), el="fwd", z=69))),
    w(hipx=-2, bob=1, legs=w(a=(-7, 0), b=(7, 0)),
      arms=w(a=w(h=(-11, -5), z=70), b=w(h=(10, 2), hand="point", z=69))),
    w(eyes="angry", tell="shot", hipx=-3, bob=2, head=(-1, 0), legs=w(a=(-8, 0), b=(8, 0, "up")),
      arms=w(a=w(h=(-9, -11), z=70, hand="open_l"), b=w(h=(13, -1), hand="point", z=69))),
    w(hipx=3, bob=1, hunch=1, head=(2, 1), eyes="angry", mouth="open", legs=w(a=(-10, 1, "down"), b=(8, 0)),
      arms=w(a=w(h=(14, -4), z=70, hand="open", smear=(-2, -16)), b=w(h=(-10, 4), z=10, hand="open_l"))),
    w(hipx=4, bob=3, drop=2, hunch=4, head=(3, 4), mouth="open", legs=w(a=(-9, 4, "down"), b=(8, 0)),
      arms=w(a=w(h=(8, 11), z=70, hand="open"), b=w(h=(-10, 1), z=10, hand="open_l")), things=[SWEAT(11, 0)]),
    RECOVER,
]
# the fan: the same, but the arm is wound flat and far back at shoulder height
FAN = [
    w(hipx=-1, legs=w(a=(-6, 0), b=(5, 0)), arms=w(a=w(h=(-12, 5), el="up"), b=w(h=(7, 5), el="fwd"))),
    w(hipx=-2, bob=1, legs=w(a=(-7, 0), b=(7, 0)),
      arms=w(a=w(h=(-13, 2), el="up"), b=w(h=(9, 2), hand="open"))),
    w(eyes="angry", tell="shot", hipx=-3, bob=3, head=(-1, 0), legs=w(a=(-9, 0), b=(9, 0, "up")),
      arms=w(a=w(h=(-14, -8), el="back", hand="open_l", z=72), b=w(h=(12, -3), hand="open"))),
    w(hipx=3, bob=1, hunch=1, head=(2, 1), eyes="angry", mouth="open", legs=w(a=(-10, 1, "down"), b=(8, 0)),
      arms=w(a=w(h=(14, 1), hand="open", smear=(-13, -9)), b=w(h=(-10, 3), z=10, hand="open_l"))),
    w(hipx=4, bob=3, drop=2, hunch=4, head=(3, 4), mouth="open", legs=w(a=(-9, 4, "down"), b=(8, 0)),
      arms=w(a=w(h=(4, 12), hand="open"), b=w(h=(-10, 1), z=10, hand="open_l")), things=[SWEAT(7, 1)]),
    RECOVER,
]
# the slam: a squat to gather, up on the toes with both arms overhead, then the whole body folds
# down over bent knees, the seat going back as the arms come down in front; the recovery staggers
# back onto the heels, a foot off the floor
SLAM = [
    w(bob=4, hunch=1, head=(0, 1), legs=w(a=(-7, 0), b=(6, 0)), arms=w(a=w(h=(4, 10)), b=w(h=(10, 9), z=71))),
    w(bob=-1, legs=w(a=(-5, 0), b=(4, 0)),
      arms=w(a=w(h=(1, -9), el="back", z=55), b=w(h=(10, -8), el="fwd", z=54))),
    w(eyes="angry", tell="body", toes=3, hipx=-1, head=(-1, 0), mouth="open", legs=w(a=(-4, 0), b=(3, 0)),
      arms=w(a=w(h=(2, -18), el="back", z=55), b=w(h=(10, -17), el="fwd", z=54)),
      things=[DUST((-9, -2, 2), (-11, -4, 1), (9, -2, 2), (12, -4, 1))]),
    # the strike: still tall, the heels back on the floor and the knees giving, the arms half way
    # down with the thing at the chest (the smear says where they came from)
    w(bob=2, hunch=1, head=(1, 1), mouth="yell", eyes="angry", legs=w(a=(-7, 0), b=(7, 0)),
      arms=w(a=w(h=(4, 3), el="back", z=72), b=w(h=(11, 2), el="fwd", z=71, smear=(9, -15)))),
    # the follow-through: the squash, folded over the knees, the thing on the floor
    w(hipx=-2, bob=5, drop=4, hunch=5, head=(3, 6), mouth="open", eyes="shut", legs=w(a=(-8, 0), b=(8, 0)),
      arms=w(a=w(h=(4, 12), hand="open", z=50), b=w(h=(10, 11), hand="open", z=50))),
    w(hipx=-3, bob=2, head=(-2, 0), mouth="open", eyes="shut", legs=w(a=(-7, 0), b=(5, 4, "up")),
      arms=w(a=w(h=(-13, -3), el="up", hand="open_l", z=10), b=w(h=(12, 2), el="fwd", hand="open")),
      things=[DIZZY(-2, -3), SWEAT(9, 2)]),
]
SUMMON = [
    w(arms=w(a=w(h=(-10, 5), el="back", hand="open_l"), b=w(h=(9, -3), el="fwd", z=72))),
    w(bob=-1, hipx=-1, arms=w(a=w(h=(-12, 0), el="back", hand="open_l"), b=w(h=(10, -9), el="fwd", z=72))),
    w(tell="soft", toes=2, hipx=-1, legs=w(a=(-6, 0), b=(5, 0)), head=(-1, 0), mouth="open",
      arms=w(a=w(h=(-13, -7), el="up", hand="open_l"), b=w(h=(11, -14), el="fwd", z=72))),
    w(hipx=2, bob=1, head=(1, 0), legs=w(a=(-8, 0, "down"), b=(7, 0)), mouth="yell",
      arms=w(a=w(h=(15, -2), hand="point", z=72, smear=(-4, -14)), b=w(h=(-4, -12), el="up", z=71))),
    w(hipx=1, drop=1, bob=1, head=(2, 2), arms=w(a=w(h=(9, 8), hand="open", z=72), b=w(h=(-6, 3), el="back", z=71)),
      legs=w(a=(-6, 0), b=(5, 0))),
    w(drop=2, bob=2, hunch=3, head=(2, 4), eyes="shut", arms=w(a=w(h=(-6, 11), hand="open_l"), b=w(h=(6, 5), el="fwd", z=72)),
      legs=w(a=(-6, 0), b=(5, 0)), things=[SWEAT(10, 1)]),
]
RALLY = [
    w(bob=4, head=(0, 1), legs=w(a=(-7, 0), b=(6, 0)), arms=w(a=w(h=(-9, 4), el="back"), b=w(h=(9, 3), el="fwd"))),
    w(arms=w(a=w(h=(-10, -3), el="back"), b=w(h=(9, -7), el="fwd", z=72))),
    w(tell="soft", toes=2, mouth="yell", head=(-1, 0), legs=w(a=(-6, 0), b=(5, 0)),
      arms=w(a=w(h=(-12, -9), el="up", z=72), b=w(h=(10, -15), el="fwd", z=72))),
    w(hop=4, mouth="yell", legs=w(a=(-7, 1), b=(6, 2)),
      arms=w(a=w(h=(-12, -13), el="up", z=72), b=w(h=(12, -13), el="fwd", z=72))),
    w(bob=3, legs=w(a=(-7, 0), b=(6, 0)), mouth="open",
      arms=w(a=w(h=(-11, 2), el="back", hand="open_l"), b=w(h=(11, 1), el="fwd", hand="open"))),
    mrg(RECOVER, things=[SWEAT(9, 1)]),
]
# a hit: a real recoil away from the player (to the left): the hips knocked back over buckling
# knees, the head thrown back on the neck, the chest caved, the arms flung out; then half way back
HIT = [
    # The anim pass (25 Dec; the reviews: the old hit, arms flung up and the head thrown back, read
    # as "surprised"): a blow that lands. The body is knocked back AWAY from the player and folds
    # round the impact: the seat goes back behind the heels, the torso doubles over (shorter, a
    # round back), the head drops forward, eyes shut, and the arms trail forward toward the blow
    # (the body went, they did not); the front foot skids off the floor, impact lines at the front.
    w(hipx=-4, bob=3, drop=2, hunch=4, head=(1, 3), eyes="shut", mouth="open", legs=w(a=(-9, 0), b=(6, 3, "up")),
      arms=w(a=w(h=(5, 10), el="down", hand="open", z=72), b=w(h=(12, 7), el="down", hand="open", z=73)),
      things=[T("lines", "s", 15, 3, 5, pts=((0, 0, 4, False), (2, 5, 5, False), (0, 10, 3, False)))]),
    # half way back: the weight comes up over the knees, the arms come in, a wince
    w(hipx=-2, bob=2, drop=1, hunch=2, head=(1, 1), eyes="shut", legs=w(a=(-7, 0), b=(5, 0)),
      arms=w(a=w(h=(-6, 8), el="back", hand="open_l"), b=w(h=(9, 7), el="fwd", hand="open"))),
]
# surprised: a startled jump back, landed on the heels, dazed (after a dash into a wall: knees
# soft, the head hanging), and the roar in two frames (the inhale, then the mouth wide and the
# arms thrown out)
SURPRISED = [
    w(hop=4, hipx=-2, head=(-1, -1), eyes="wide", mouth="o", legs=w(a=(-7, 1), b=(6, 3)),
      arms=w(a=w(h=(-10, -5), el="back", hand="open_l", z=72), b=w(h=(10, -6), el="fwd", hand="open", z=72)), things=[SHOCK()]),
    w(hipx=-3, bob=2, head=(-1, 0), eyes="wide", mouth="o", legs=w(a=(-7, 0), b=(7, 0, "up")),
      arms=w(a=w(h=(-8, 3), el="back", hand="open_l"), b=w(h=(7, 2), el="fwd", hand="open", z=72))),
    w(bob=3, drop=1, hunch=3, head=(2, 4), eyes="shut", mouth="open", legs=w(a=(-7, 0), b=(6, 0)),
      arms=w(a=w(h=(-7, 12), hand="open_l"), b=w(h=(8, 12), hand="open")), things=[DIZZY(2, -1)]),
    w(puff=7, hipx=-1, bob=1, head=(-1, -2), mouth="puff", legs=w(a=(-7, 0), b=(7, 0)),
      arms=w(a=w(h=(-9, 5), el="back"), b=w(h=(9, 5), el="fwd"))),
    w(puff=4, hipx=1, toes=1, head=(2, 0), mouth="huge", legs=w(a=(-8, 0), b=(8, 0)),
      arms=w(a=w(h=(-14, -1), el="up", z=10), b=w(h=(14, -2), el="up", z=72)),
      things=[STATIC(), T("lines", "h", 0, 0, 83, pts=((-14, 3, 3, False), (12, 3, 3, False), (-11, -2, 2, True), (11, -2, 2, True),
                                                      (0, -4, 3, True)), col=(255, 255, 255))]),
]
JOLT = w(hop=1, eyes="flare", mouth="o", head=(0, -1), legs=w(a=(-3, 0), b=(2, 0)),
         arms=w(a=w(h=(-11, 6), el="back", hand="open_l"), b=w(h=(11, 6), el="fwd", hand="open")))
FREED = [
    # round 2 of the anim pass: half risen out of the slump (knees still bent, the back still round,
    # one hand at the head), so the plain colleague comes back up instead of popping upright
    w(eyes="plain", bob=5, drop=2, hunch=3, head=(1, 3), legs=w(a=(-6, 0), b=(5, 0)),      # (round 4: lower: a dazed crouch)
      arms=w(a=w(h=(-9, -3), el="back"), b=w(h=(6, 12))), things=[DIZZY()]),
    w(eyes="plain", head=(1, 0), legs=w(a=(-2, 0), b=(1, 3)),
      arms=w(a=w(h=(-9, -7), el="back"), b=w(h=(6, 10)))),
    w(eyes="plain", bob=1, legs=w(a=(4, 0), b=(-5, 0)), arms=w(a=w(h=(-9, -5), el="back"), b=w(h=(5, 10)))),
]


def turned(ch, arms=None, things=(), **kw):
    """The `turn` row's one frame: the body square to us between facing right and facing left (the
    front head, both shoes toe-on, the shoulders level, the arms a little out as it swings round)."""
    hw = max(2, ch.leg_w // 2)
    fo = (hw + 1) / ch.s / getattr(ch, "stride_k", 1.0)
    base = w(turn=True, bob=1, legs=w(a=(-fo, 0, "front"), b=(fo, 0, "front")),
             arms=w(a=w(h=(-(ch.ws + 2) / ch.s - 1, 9), el="back", z=70), b=w(h=((ch.ws + 2) / ch.s + 1, 9), el="fwd", z=69)),
             things=list(things))
    return [mrg(base, arms=arms or {}, **kw)]


def build(seq, *mods):
    """A row from a base sequence and one override dict per frame (None or missing = as the base)."""
    mods = list(mods) + [None] * (len(seq) - len(mods))
    return [mrg(b, **(m or {})) for b, m in zip(seq, mods)]


def gait(stride=6, lift=4, dip=2, up=-1, nod=1, arms=None, things=None, extra=None, step=None, px=False, weight=True, cloth=0):
    """A six-frame walk with weight, three frames a step: the contact (the front heel strikes with
    the toe up, the back foot rolls onto its toe; the body a little down), the down (the weight
    lands on the front leg, its knee bends, the body at its lowest and the head a beat behind it:
    `nod`), and the passing (the standing leg straight under the hips, the body at its highest, the
    free knee lifted through). The standing foot goes back along the floor by exactly `step`
    pixels every frame (round 10: the same whole number between every two frames, also from the
    passing frame to the next contact, where it has become the back foot), so the game can pin it
    to the floor: it stands at `stride`, `stride - step`, `stride - 2 step`, then `stride - 3 step`
    on its toe. The free foot never touches. `px`: the numbers are sheet pixels (the bosses, whose
    rig is scaled). `arms`, `things` and `extra` get the swing phase (1 .. -1) and the frame
    number; the near arm is forward when the near leg is back."""
    ph = [1, 0.5, -0.3, -1, -0.5, 0.3]
    stride = int(round(stride))
    d = int(round(stride * 2 / 3.0)) if step is None else step
    st = [stride, stride - d, stride - 2 * d]                                  # the standing foot: contact, down, passing
    back = stride - 3 * d
    sw = [(back, 0, "down"), (back + int(round(d * 0.5)), max(lift // 2, 1), "down"), (stride - d - 1, lift, "flat")]
    legs = []
    for i in range(6):
        k = i % 3
        front = (st[k], 0, "up" if k == 0 else "flat")
        legs.append(w(a=sw[k], b=front) if i < 3 else w(a=front, b=sw[k]))
    bobs = [max(dip - 1, 0), dip, up] * 2
    out = []
    for i in range(6):
        f = w(bob=bobs[i], legs=legs[i])
        if px:
            f["feet_px"] = True
        if nod and i % 3 == 1:
            f["head"] = (0, nod)
        if arms:
            f["arms"] = arms(ph[i], i)
        if things:
            f["things"] = things(ph[i], i)
        if extra:
            f = mrg(f, **(extra(ph[i], i) or {}))
        if weight:
            # The anim pass (25 Dec): squash and stretch in whole pixels, and overlap. On the down
            # frame the torso is a row shorter (the weight lands; `drop`), on the passing frame the
            # neck stretches a row (the head rides up a beat after the hips); the hands and what the
            # torso carries trail the bob by a pixel (`lag`: up as the body drops, down as it rises);
            # a coat's or a skirt's hem swings out at the back when the body drops (`flare`).
            k = i % 3
            hx, hy = f.get("head", (0, 0))
            f["drop"] = f.get("drop", 0) + (1 if k == 1 else 0)
            if k == 1:                                  # (round 4: the squash keeps its volume: a pixel wider)
                f["puff"] = f.get("puff", 0) + 1
            if k == 2 and hy >= 0:                      # (round 2: never on top of a type's own lifted chin)
                f["head"] = (hx, hy - 1)
            f["lag"] = (0, -1, 1)[k]
            f["flare"] = (0, 2, 1 + cloth)[k]
        out.append(f)
    return out


def sprint(reach=5, step=13, kick=5, knee=4, air=2, dip=2, hunch=3, shift=2, head=(3, 2), drop=0, fwd=(8, 0), mid=(5, 4),
           rear=(-8, 3), near=True, far=True, things=None, extra=None, px=False, hipx=2, dx=-2):
    """The `run` row, four frames, two a step: the CONTACT (the front foot lands flat a little
    ahead of the hips, the knee gives and the body is at its lowest; the other leg folded up
    behind, heel high) and the FLIGHT (both feet off the floor: the leg that pushed is long behind
    on its pointed toe, the other knee driven forward and up, the body at its highest). The torso
    drives forward the drawn way: the chest block ahead of the hips (`shift`), the back round and
    the front shoulder down (`hunch`), the head out in front on its neck; nothing is slid. The
    foot that landed at `reach` is `step` pixels further back one frame later, so the game can
    pin it. The arms pump against the legs, widest in the flight, bent at the elbow and never
    lying across the chest: `fwd` and `rear` are the near fist forward (up at the chest) and back
    (the elbow out behind), `mid` the far fist punched out in front; `dx` sets the
    whole figure a little back in its cell (it reaches out ahead of its feet); `near` /
    `far` False leaves that arm to the type (it carries something tight). `things(i)` and
    `extra(i)` per frame."""
    back = reach - step
    con = lambda: ((reach, 0, "flat"), (back + 1, kick, "down"))                # the landing foot, the folded one
    fly = lambda: ((back, 1, "down"), (reach + 4, knee, "up"))                  # the one that pushed, the driven knee
    out = []
    for i in range(4):
        land, other = con() if i % 2 == 0 else fly()
        if i in (0, 1):
            legs = w(b=land, a=other)
        else:
            legs = w(a=land, b=other)
        f = w(legs=legs, hunch=hunch, shift=shift, drop=drop, hipx=hipx if i % 2 == 0 else hipx + 1, dx=dx)
        if i % 2 == 0:                                    # the landing: the knee gives, the head nods a pixel
            f["bob"], f["head"] = dip, (head[0], head[1] + 1)
        else:
            f["hop"], f["head"] = air, head
        if px:
            f["feet_px"] = True
        a_fwd = i in (3, 0)                               # the near arm is forward while the far leg is
        k = 0 if i % 2 else 2                             # at the contact both fists are two pixels nearer the middle of their swing
        arms = {}
        if near:                                          # the near arm: its fist up at the chest, or its elbow out behind like a piston
            arms["a"] = w(h=(fwd[0] - k, fwd[1] + k // 2), el="down", z=72) if a_fwd else w(h=(rear[0] + k, rear[1]), el="back", z=72)
        if far:                                           # the far arm: behind the body, or its fist punched out in front of the chest
            arms["b"] = w(h=(mid[0] - 9, mid[1] + 2), el="back", z=10) if a_fwd else w(h=(mid[0] - k, mid[1]), el="down", z=69)
        f["arms"] = arms
        if things:
            f["things"] = things(i)
        if extra:
            f = mrg(f, **(extra(i) or {}))
        # The anim pass: the landing squashes a row, the flight stretches the neck a row; the hem
        # flies out behind (more in the flight); what is carried trails the body by a pixel.
        hx, hy = f.get("head", (0, 0))
        if i % 2 == 0:
            f["drop"] = f.get("drop", 0) + 1
            f["lag"] = -1
        else:
            f["head"] = (hx, hy - 1)
            f["lag"] = 1
        if not f.get("tails"):                            # (the Klant's coat tails are the flare already)
            f["flare"] = 2 if i % 2 == 0 else 3
        out.append(f)
    return out


def common(c):
    """hit, surprised and the death poses of a human type. `c` gives what the hands do with the
    thing they carry (hold, fly, dangle) and the type's own touch per frame."""
    g = lambda *ks: mm(*[c.get(k) for k in ks])
    return dict(
        hit=build(HIT, mm(c.get("hit1", c.get("hold")), c.get("hit")), g("hold", "hit2")),
        surprised=build(SURPRISED, g("fly", "sur1"), g("hold", "sur2"), g("dangle", "dazed"), g("hold", "rage"),
                        g("hold", "rage", "roar")),
        jolt=mrg(JOLT, **g("fly")),
        # anim pass round 5 (both reviewers of round 4: the prop that fell snapped back into the hand
        # at the walk-off): the freed colleague walks off empty-handed; what it dropped stays on the
        # floor as a thing of the room (the `prop` cell, row 11 frame 6; game/main.gd _drop_prop)
        freed=build(FREED),
    )


def klant_rows():
    watch = lambda z=74: T("watch", "b", -2, 2, z)
    idle = [                      # arms down; the watch arm swings up and out in front of his face; he taps it; a huff
        w(),                    # (round 10: the fists at his sides, bowed out off the coat, so the collar, the belt and the skirt show)
        w(bob=1, head=(1, 1), arms=w(b=w(h=(13, 3), el="down", z=73)), things=[watch()]),
        w(bob=1, head=(2, 2), arms=w(a=w(h=(8, 0), el="down", hand="point", z=75), b=w(h=(15, -5), el="down", z=73)),
          things=[watch()]),
        w(head=(1, 0), mouth="open", legs=w(b=(4, 0, "up")),
          arms=w(a=w(h=(7, 2), el="down", hand="point", z=75), b=w(h=(15, -5), el="down", z=73)),
          things=[watch(), T("stars", "b", -1, -5, 80, pts=((0, 0),), col=(255, 244, 170))]),
    ]
    # a heavy, impatient stomp: the head pushed forward on a round back, the fists swinging wide,
    # a deep dip and dust on every landing
    # (anim pass round 5, both reviewers: the head travelled 6-8 px a cycle, a bounce, not weight:
    # every walk's head now travels 3-4 px; the dip is the squash, not a drop of the whole body)
    walk = gait(stride=7, step=5, lift=5, dip=2, up=0, nod=0, cloth=1,
                arms=lambda p, i: w(a=w(h=(-12 + int(round(5 * p)), 9 - int(round(2 * abs(p)))), el="back"),      # (round 10: at his sides, off the coat)
                                    b=w(h=(11 - int(round(5 * p)), 9 - int(round(2 * abs(p)))), el="fwd")),
                things=lambda p, i: [DUST((11, -1, 2), (13, -3, 1), (9, -3, 1))] if i % 3 == 1 else [],
                extra=lambda p, i: w(hunch=2, head=(2, 1)))
    # the full surge: head down and out in front, the coat flying behind, fists pumping, dust at every landing
    run = sprint(reach=8, step=15, kick=5, knee=4, air=2, dip=1, hunch=4, shift=2, head=(4, 2), fwd=(-1, 3), mid=(15, 2), rear=(-14, 3),
                 things=lambda i: [DUST((-9, -1, 2), (-12, -3, 1), (-6, -3, 1))] if i % 2 == 0 else [SPEED(-16, 2)],
                 extra=lambda i: w(tails=3 if i % 2 else 2, eyes="angry", mouth="open" if i % 2 else None))
    card = lambda x=-1, y=-3: T("card", "a", x, y, 75)
    shout = lambda: T("lines", "h", 14, 20, 83, pts=((0, -3, 3, False), (1, 0, 4, False), (0, 3, 3, False)), col=(255, 255, 255))
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the storm: he sinks into a crouch, head down between the shoulders, feet wide, fists back
        windup=build(DASH, w(bob=3, head=(0, 1)), w(bob=5, hunch=1, head=(1, 2), legs=w(a=(-10, 0), b=(9, 0, "up"))),
                     w(bob=7, hunch=3, head=(2, 4), legs=w(a=(-11, 0), b=(11, 0, "up")),
                       arms=w(a=w(h=(-12, 7), el="up", z=10), b=w(h=(10, 6), el="fwd", z=72)))),
        attack=build(DASH[3:], w(tails=3), w(tails=2), None),
        # the complaint: one card high behind the head, the other hand pointing at you
        windup_b=build(AIMED, w(add=[card()]), w(mouth="open", add=[card()]), w(mouth="open")),
        attack_b=build(AIMED[3:], w(mouth="yell"), None, None),
        # the rant: a huge yell, both arms flinging the cards
        windup_c=[
            w(puff=1, bob=3, head=(0, 1), legs=w(a=(-6, 0), b=(6, 0)), arms=w(a=w(h=(-9, 5), el="back"), b=w(h=(9, 4), el="fwd")),
              things=[T("card", "b", 1, -3, 75), T("card", "b", -3, -1, 74)]),
            w(puff=2, hipx=-1, head=(-1, -1), mouth="open", legs=w(a=(-6, 0), b=(6, 0)),
              arms=w(a=w(h=(-10, 1), el="up", z=72), b=w(h=(8, -4), el="fwd", z=72)),
              things=[T("card", "b", 2, -3, 75), T("card", "a", -2, -3, 75)]),
            w(tell="shot", puff=3, hipx=-2, hunch=-2, toes=1, head=(-2, -2), mouth="huge", legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(-11, -10), el="up", hand="open_l", z=72), b=w(h=(9, -12), el="fwd", z=72, hand="open")),
              things=[shout()]),
        ],
        attack_c=[
            w(hipx=1, bob=1, hunch=2, mouth="huge", head=(2, 2), legs=w(a=(-10, 1, "down"), b=(8, 0)),
              arms=w(a=w(h=(7, -4), hand="open", z=72), b=w(h=(12, 3), hand="open", z=73)),
              things=[ARC(0, 2, 15, -70, 16), shout()]),
            w(hipx=4, bob=3, drop=2, hunch=4, head=(3, 4), mouth="open", legs=w(a=(-9, 3, "down"), b=(8, 0)),
              arms=w(a=w(h=(6, 11), hand="open", z=72), b=w(h=(11, 10), hand="open", z=73)), things=[SWEAT(11, -2)]),
            RECOVER,
        ],
    )
    rows.update(common(dict(
        hit1=w(tails=3),
        sur1=w(tails=3, arms=w(a=w(h=(2, 3), el="back", z=73, hand="open"))),      # a hand at his chest: well, I never
        sur2=w(arms=w(b=w(h=(8, -2), el="fwd", hand="point_up", z=72))),
        rage=w(tails=2), roar=w(arms=w(b=w(h=(11, -10), el="fwd", z=72))),
    )))
    rows["turn"] = turned(K, arms=w(a=w(h=(-11, 10)), b=w(h=(11, 10))))
    rows["tells"] = dict(windup="body", windup_b="shot", windup_c="shot")
    rows["aim"] = dict(B=("a", "card"), C=("b", "cards3"))
    return rows


def stagiair_rows():
    TRAY = lambda x=9, y=7, z=55, **kw: T("tray", "s", x, y, z, **kw)
    idle = [
        w(things=[TRAY()]),
        w(bob=2, things=[TRAY(9, 7)]),
        w(hop=3, cap_lift=1, legs=w(a=(-5, 0), b=(4, 1)), things=[TRAY(9, 6, jig=2)], arms=w(a=w(h=(5, 7)), b=w(h=(10, 7)))),
        w(bob=2, eyes="shut", things=[TRAY(9, 8, jig=1)], arms=w(a=w(h=(5, 9)), b=w(h=(10, 9)))),
    ]
    walk = [                      # a quick, eager scurry: short fast steps, the cups jiggling on the tray
        # (round 10: each foot 4 px further back every frame: 6, 2, -2, -6, so it can be pinned)
        # (anim pass round 5, both reviewers: the scurry hopped, 8 px of head travel and both feet off
        # the floor; now one foot is always on the floor and the head travels 3 px; the eagerness is
        # in the cadence, the forward lean and the jiggling cups)
        w(bob=1, legs=w(a=(-6, 0, "down"), b=(6, 0, "up")), things=[TRAY(10, 8)], arms=w(a=w(h=(5, 9)), b=w(h=(10, 9)))),
        w(legs=w(a=(-4, 3, "down"), b=(2, 0)), things=[TRAY(10, 7, jig=1)],
          arms=w(a=w(h=(5, 8)), b=w(h=(10, 8)))),
        w(legs=w(a=(2, 3), b=(-2, 0)), things=[TRAY(10, 7, jig=2)]),
        w(bob=1, legs=w(a=(6, 0, "up"), b=(-6, 0, "down")), things=[TRAY(10, 8)], arms=w(a=w(h=(5, 9)), b=w(h=(10, 9)))),
        w(legs=w(a=(2, 0), b=(-4, 3, "down")), things=[TRAY(10, 7, jig=1)],
          arms=w(a=w(h=(5, 8)), b=w(h=(10, 8)))),
        w(legs=w(a=(-2, 0), b=(2, 3)), things=[TRAY(10, 7, jig=2)]),
    ]
    for i, f in enumerate(walk):  # anim pass round 2: the landing squashes a row, the push-off stretches the neck, the tray trails the bounce
        k = i % 3
        f["hunch"] = 1            # (round 5: leaning into it)
        if k == 0:
            f["drop"], f["lag"] = 1, -1
        elif k == 1:
            f["lag"] = 1
        else:
            f["head"] = (0, -1)
    blob_ = lambda x, y: T("blob", "s", x, y, 76)
    # the sprint: the tray clamped to his chest in the far arm, the near arm pumping, cups jumping, coffee flying behind
    run = sprint(reach=7, step=13, kick=5, knee=4, air=3, dip=0, hunch=3, shift=2, head=(2, 2), far=False,
                 fwd=(0, 3), mid=(11, 2), rear=(-10, 3),
                 things=lambda i: [T("tray", "b", 2, -1, 75, jig=(2 if i % 2 else 0))]
                 + ([blob_(-9, -2), blob_(-13, 1)] if i % 2 else [DUST((-8, -1, 1), (-10, -3, 1))]),
                 extra=lambda i: w(arms=w(b=w(h=(8, 8), el="fwd", z=76)), cap_lift=1 if i % 2 else 0, mouth="open"))
    blob = lambda x, y: T("blob", "s", x, y, 76)
    windup = [                    # the eager dash: a sprinter's start, head down, the tray clutched
        w(bob=3, hipx=-1, head=(0, 1), legs=w(a=(-7, 0), b=(6, 0)),
          arms=w(a=w(h=(-6, 6), el="back"), b=w(h=(9, 7), el="fwd", z=76)), things=[T("tray", "b", 3, -1, 75)]),
        w(bob=4, hipx=-2, hunch=1, head=(1, 2), legs=w(a=(-9, 0), b=(7, 0, "up")),
          arms=w(a=w(h=(-8, 4), el="back", z=10), b=w(h=(10, 6), el="fwd", z=76)), things=[T("tray", "b", 3, -1, 75, jig=1)]),
        w(tell="body", bob=5, hipx=-3, hunch=2, head=(1, 3), mouth="puff", legs=w(a=(-10, 0), b=(8, 0, "up")),
          arms=w(a=w(h=(-10, 2), el="up", z=10), b=w(h=(11, 5), el="fwd", z=76)),
          things=[T("tray", "b", 3, -1, 75, jig=2), blob(12, -5), blob(17, -7), FEET()]),
    ]
    attack = [
        w(hipx=2, bob=2, drop=1, hunch=2, head=(3, 3), mouth="open", legs=w(a=(-11, 2, "down"), b=(8, 3)),
          arms=w(a=w(h=(-11, 2), el="up", z=10), b=w(h=(11, 4), hand="open")),
          things=[T("tray", "b", 2, -3, 75, cups=1), T("cup", "s", -17, -8, 76, lying=-1),
                  blob(-13, -11), blob(-9, 10), SPEED(-13, 6)]),
        w(hipx=-3, bob=3, head=(-1, 0), mouth="o", eyes="wide", legs=w(a=(-2, 0, "up"), b=(8, 0, "up")),
          arms=w(a=w(h=(-12, -5), el="up", z=10, hand="open_l"), b=w(h=(12, -6), el="up", hand="open")),
          things=[T("tray", "s", 14, -18, 76, cups=0, pitch=-3), T("cup", "s", 17, -9, 76, lying=1),
                  T("cup", "s", 8, -24, 76, lying=1), blob(19, -1), blob(13, -13), blob(20, -20),
                  DUST((13, -2, 2), (16, -4, 1), (5, -1, 1))]),
        mrg(RECOVER, add=[T("tray", "f", 14, -1, 15, cups=0), T("cup", "f", -17, -2, 76, lying=-1)]),
    ]
    rows = dict(idle=idle, walk=walk, windup=windup, attack=attack, run=run)
    rows.update(common(dict(
        hold=w(add=[T("tray", "s", 8, 7, 76, cups=2, jig=1)]),
        hit1=w(cap_lift=4, add=[T("tray", "b", 1, -4, 76, cups=1, pitch=3), T("cup", "s", 3, -22, 76, lying=1), blob(8, -17)]),
        hit=w(add=[blob(15, -1)]),
        fly=w(cap_lift=6, add=[T("tray", "s", 12, -6, 76, cups=1, pitch=3), T("cup", "s", 14, -17, 76, lying=1),
                               blob(18, -4), blob(5, -15)]),
        sur1=w(hop=3),
        sur2=w(cap_lift=2),
        dangle=w(arms=w(b=w(h=(8, 9), z=74)), add=[T("tray_side", "s", 9, 3, 72)]),
        dazed=w(cap_lift=1),
        rage=w(add=[T("puffs", "h", 0, 0, 82, pts=((-4, -5, 2), (-2, -8, 2), (4, -6, 2), (6, -9, 1)))]),
    )))
    rows["turn"] = turned(S, arms=w(a=w(h=(-5, 7), el="down"), b=w(h=(5, 7), el="down", z=70)), things=[T("tray", "s", -1, 7, 76)])
    rows["tells"] = dict(windup="body")
    rows["aim"] = {}
    return rows


def pm_rows():
    CLIP = lambda at="b", x=1, y=0, z=73, **kw: T("clipboard", at, x, y, z, big=True, **kw)
    idle = [
        w(things=[CLIP()]),
        w(bob=1, head=(1, 1), things=[CLIP()]),
        w(bob=1, head=(1, 1), things=[CLIP(x=1, y=-5, z=74)],          # raised to read: the board up beside her face
          arms=w(a=w(h=(4, -2), el="down", hand="point", z=76), b=w(h=(10, -6), el="down", z=71))),
        w(bob=1, head=(0, 0), eyes="shut", things=[CLIP(x=1, y=-2)], arms=w(a=w(h=(0, 4), el="back", hand="point", z=76), b=w(h=(8, 1), el="down", z=71)),
          legs=w(b=(4, 0, "up"))),
    ]
    # Anim pass round 5 (Mark, 26 Dec 2026, on the preview: "Wel kan dit stijf lopen bij 1 character
    # grappig zijn"): the one deliberately stiff walk in the game, as character. The project manager
    # walks by the book: the knees locked, the legs swinging from the hip like the two arms of a
    # pair of compasses, low over the floor, the heel striking toe-up; she vaults up over each
    # straight leg and drops a pixel as the legs open. Above the belt nothing moves at all: the
    # back straight, the chest out, the chin up, the near arm pressed flat to her side, the
    # clipboard held up square in front of her like a shield. Everyone else walks with weight and
    # overlap, so this reads as her, not as a missing frame. The standing foot still goes back
    # 5 px a frame (stride.py pins it).
    # (round 5, Opus: the clipboard square in front of her chest like a shield, both hands at its
    # lower corners, not presented at the side; the vault 3 px, the locked free leg higher at the
    # passing, so the compass sweep shows at 1x)
    pose = dict(hunch=-1, head=(1, -1), stiff=True, eyes="glow",
                arms=w(a=w(h=(-1, 12), el="down", z=74), b=w(h=(6, 12), el="down", z=74)))
    walk = []
    for i in range(6):
        k = i % 3
        front = [(8, 0, "up"), (3, 0, "flat"), (-2, 0, "flat")][k]            # the standing leg
        swing = [(-7, 0, "down"), (-5, 1, "down"), (2, 3, "flat")][k]          # the free leg, locked, just off the floor
        legs = w(a=swing, b=front) if i < 3 else w(a=front, b=swing)
        walk.append(mrg(w(**pose), legs=legs, bob=(1, 0, -2)[k], things=[T("clipboard", "s", 3, 7, 76, big=True, thumb=False)]))
    tuck = lambda x=5, y=9: T("clipboard", "s", x, y, 45, big=True, thumb=False)
    # the run: long legs, the clipboard clamped under the far arm against her side, the near arm pumping
    run = sprint(reach=7, step=15, kick=6, knee=5, air=2, dip=1, hunch=3, shift=2, head=(3, 1), far=False,
                 fwd=(1, 3), mid=(11, 2), rear=(-11, 4),
                 things=lambda i: [T("clipboard", "s", 3, 7, 71, big=True, thumb=False)] + ([SPEED(-14, 2)] if i % 2 else []),
                 extra=lambda i: w(arms=w(b=w(h=(6, 9), el="back", z=73))))
    tk = lambda x, y, **k: T("ticket", "a", x, y, 75, **k)
    flag = lambda y=-6, x=-1: T("clipboard", "a", x, y, 75, big=True, thumb=False)
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the ticket: drawn, lifted, then held at the full stretch of the arm over her head
        windup=build(AIMED, w(add=[tuck(4, 8), tk(-1, -3)]), w(arms=w(a=w(h=(-8, -10), el="back")), add=[tuck(4, 9), tk(0, -4)]),
                     w(toes=1, arms=w(a=w(h=(-4, -19), el="back", hand="open")), add=[tuck(3, 10)])),
        attack=build(AIMED[3:], w(add=[tuck(8, 9)]), w(add=[tuck(7, 10)]),
                     w(add=[T("clipboard", "f", 12, -5, 15, big=True, thumb=False, flat=True)])),      # dropped
        # the rally: the clipboard up like a flag, a fist pumping
        windup_b=build(RALLY, w(add=[flag(-4)]), w(add=[flag(-6)]),
                       w(add=[flag(-7), T("lines", "b", 0, -7, 82, pts=((-3, 0, 2, True), (0, -2, 3, True), (3, 0, 2, True)),
                                                col=(255, 244, 170))])),
        attack_b=build(RALLY[3:], w(add=[flag(-8), T("stars", "s", 0, -22, 82, pts=((-16, 8), (15, 6), (-9, -1), (9, -2)))]),
                       w(add=[flag(-5, 0)]), w(add=[T("clipboard", "a", 0, 6, 75, big=True, thumb=False)])),
    )
    rows.update(common(dict(
        hold=w(arms=w(b=w(h=(4, 5), el="fwd", z=74)), add=[T("clipboard", "s", 3, 6, 73, big=True)]),   # clutched to the chest
        hit1=w(add=[T("clipboard", "b", 1, -6, 75, big=True, thumb=False)]),
        fly=w(add=[T("clipboard", "s", 12, -12, 75, big=True, flat=True, thumb=False)]),
        dangle=w(add=[T("clipboard", "b", 0, 6, 72, big=True, thumb=False)]),
        rage=w(arms=w(b=w(h=(9, 5), el="fwd"))),
    )))
    rows["turn"] = turned(PM, arms=w(b=w(h=(3, 6), el="fwd", z=74)), things=[T("clipboard", "s", 0, 6, 73, big=True)])
    rows["tells"] = dict(windup="shot", windup_b="soft")
    rows["aim"] = dict(A=("a", "ticket"))
    return rows


def scrum_rows():
    HG = lambda x=1, y=-4, **kw: T("hourglass", "b", x, y, 75, **kw)
    idle = [
        w(things=[HG()]),
        w(bob=1, head=(1, 1), arms=w(b=w(h=(7, 2))), things=[HG()]),
        w(bob=2, head=(1, 2), arms=w(b=w(h=(7, 1)), a=w(h=(3, -1), el="back", hand="point", z=76)),
          things=[HG(2, -4, lying=True)]),
        w(bob=1, arms=w(b=w(h=(7, 2)), a=w(h=(-6, 7), el="back")), legs=w(b=(4, 0, "up")),
          things=[HG(sand=1), T("stars", "b", 6, -8, 80, pts=((0, 0),))]),
    ]
    walk = gait(stride=8, step=5, lift=7, dip=1, up=-1, nod=0,        # a march: knees high, elbows pumping, the body rising on each step
                arms=lambda p, i: w(a=w(h=(int(round(9 * p)), 7 - int(round(9 * max(p, 0)))), el="back" if p <= 0 else "down", z=72),
                                    b=w(h=(int(round(-8 * p)) + 2, 6 - int(round(8 * max(-p, 0)))), el="fwd", z=72 if p < 0 else 35)),
                things=lambda p, i: [HG(0, -4)])
    # the charge down a line: the head down like a ram, the hourglass clamped to the chest, the near arm driving, dust
    run = sprint(reach=8, step=15, kick=5, knee=5, air=2, dip=1, hunch=4, shift=2, head=(4, 3), far=False,
                 fwd=(-1, 2), mid=(15, 2), rear=(-15, 3),
                 things=lambda i: [T("hourglass", "b", 1, -4, 75)]
                 + ([DUST((-9, -1, 2), (-12, -3, 1))] if i % 2 == 0 else [SPEED(-16, 1)]),
                 extra=lambda i: w(arms=w(b=w(h=(6, 5), el="fwd", z=74)), eyes="angry"))
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the timebox: the hourglass up high in both hands, then down on the floor
        windup=build(SLAM, w(add=[T("hourglass", "b", -3, -5, 75)]), w(add=[T("hourglass", "b", -3, -6, 75, big=True)]),
                     w(add=[T("hourglass", "b", -3, -8, 75, big=True, sand=1)])),
        attack=build(SLAM[3:], w(add=[T("hourglass", "b", -3, -4, 75, big=True, sand=1)]),
                     w(add=[T("hourglass", "f", 10, -7, 75, big=True, sand=1),
                            T("lines", "f", 9, 0, 82, pts=((-10, -1, 4, False), (7, -1, 3, False), (-8, -5, 3, False),
                                                           (6, -6, 2, False), (-3, -17, 3, True), (3, -18, 3, True))),
                            DUST((3, -3, 2), (1, -6, 1), (17, -5, 1))]),
                     w(add=[T("hourglass", "f", 11, -3, 75, big=True, lying=True, sand=1)])),
        # the fan of sticky notes
        windup_b=build(FAN, w(add=[T("notes", "a", 0, 0, 75, pts=((-3, -4),))]),
                       w(add=[T("notes", "a", 0, 0, 75, pts=((-5, -5), (-1, -6)))]), None),
        attack_b=build(FAN[3:], None, None, None),
    )
    rows.update(common(dict(
        hold=w(add=[HG(2, -4)]),
        hit1=w(add=[HG(1, -5)]),
        fly=w(add=[T("hourglass", "h", 11, -4, 75, lying=True)]),
        dangle=w(add=[T("hourglass", "b", 0, 4, 75, sand=1)]),
        rage=w(add=[HG(1, -5, sand=1)]),
    )))
    for r in rows["surprised"][3:]:                   # one hourglass, not two
        hg = [t for t in r["things"] if t["kind"] == "hourglass"]
        r["things"] = [t for t in r["things"] if t["kind"] != "hourglass"] + hg[-1:]
    rows["turn"] = turned(SC, arms=w(b=w(h=(7, 4), el="fwd", z=72)), things=[T("hourglass", "b", 0, -4, 75)])
    rows["tells"] = dict(windup="body", windup_b="shot")
    rows["aim"] = dict(B=("a", "notes3"))
    return rows


def recruiter_rows():
    PH = lambda x=1, y=-3, **kw: T("phone", "b", x, y, 75, **kw)
    idle = [
        w(things=[PH()]),
        w(bob=1, head=(1, 1), things=[PH()]),
        w(bob=2, head=(1, 2), arms=w(a=w(h=(3, 2), el="back", hand="point", z=76)), things=[PH()]),
        w(bob=1, head=(-1, -1), mouth="open", arms=w(a=w(h=(-1, -8), el="back", z=76)), things=[PH(),
          T("stars", "s", 5, -5, 82, pts=((0, 0),), col=(255, 255, 255))]),
    ]
    walk = gait(stride=7, step=5, lift=2, dip=1, up=0, nod=0,        # a glide: hardly a bob, the hips leading (the chest a pixel behind them), the free arm wide
                arms=lambda p, i: w(a=w(h=(int(round(8 * p)) - 2, 10 - int(round(2 * abs(p)))), el="back" if p <= 0 else "down")),
                things=lambda p, i: [PH()], extra=lambda p, i: w(shift=-1, head=(1, 0)))
    # the run: lanky, the longest stride of all, both arms pumping, the phone in the far fist
    run = sprint(reach=7, step=16, kick=6, knee=5, air=2, dip=1, hunch=3, shift=2, head=(3, 1),
                 fwd=(0, 3), mid=(13, 1), rear=(-13, 4),
                 things=lambda i: [T("phone", "b", 1, -3, 75 if i in (1, 2) else 5)] + ([SPEED(-15, 2)] if i % 2 else []))
    waves = lambda: T("lines", "b", 1, -8, 82, pts=((-4, -1, 2, True), (-2, -3, 2, False), (2, -3, 2, False), (5, -1, 2, True),
                                                    (-6, -4, 2, True), (7, -4, 2, True), (0, -6, 2, False)),
                      col=(255, 244, 170))
    card = lambda x=3, y=-1: T("card", "b", x, y, 75)
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the call for back-up: the phone held high, the other arm beckoning
        windup=build(SUMMON, w(add=[PH()]), w(add=[PH(1, -4)]), w(add=[PH(1, -4), waves()])),
        attack=build(SUMMON[3:], w(add=[PH(1, -4)]), w(add=[PH(1, -3)]), w(add=[PH(1, -3)])),
        # the pitch: a business card out front, then the lunge with it
        windup_b=build(DASH, w(arms=w(b=w(h=(6, 4), el="fwd")), add=[card()]),
                       w(arms=w(b=w(h=(9, 1), el="fwd")), add=[card()]),
                       w(mouth="open", arms=w(b=w(h=(11, -4), el="fwd", z=72)), add=[card(3, -1),
                         T("stars", "b", 7, -5, 82, pts=((0, 0),), col=(255, 255, 255))])),
        attack_b=build(DASH[3:], w(mouth="open", arms=w(b=w(h=(12, 1), el="down")), add=[card(3, 0)]),
                       w(add=[T("card", "s", 10, -9, 75)]), w(add=[T("card", "f", 11, -2, 75)])),
    )
    rows.update(common(dict(
        hold=w(add=[PH(1, -3)]),
        hit1=w(add=[PH(1, -4)]),
        fly=w(add=[T("phone", "s", 13, -14, 75, lying=True)]),
        dangle=w(arms=w(b=w(h=(6, 4), el="fwd", z=72)), add=[PH()]),
    )))
    rows["turn"] = turned(RC, arms=w(b=w(h=(8, 3), el="fwd", z=72)), things=[T("phone", "b", 1, -3, 75)])
    rows["tells"] = dict(windup="soft", windup_b="body")
    rows["aim"] = {}
    return rows


def manager_rows():
    MUG = lambda x=3, y=-3, **kw: T("mug", "b", x, y, 75, **kw)
    STACK = lambda x=-13, y=4, z=66: T("stack", "s", x, y, z, tall=True)
    idle = [
        w(things=[MUG(), STACK()]),
        w(bob=1, arms=w(b=w(h=(9, 2))), things=[MUG(), STACK()]),
        w(bob=2, head=(-1, 1), arms=w(b=w(h=(6, -2), z=72)), things=[MUG(1, -2), STACK(),
          T("puffs", "b", 0, -9, 80, pts=((0, 0, 1), (2, -2, 1)))]),
        w(bob=1, arms=w(b=w(h=(9, 4))), legs=w(b=(5, 0, "up")), things=[MUG(), STACK()]),
    ]
    walk = gait(stride=12, step=8, px=True, lift=5, dip=2, up=0, nod=0, cloth=1,        # heavy: a long stride, a dip on each landing
                arms=lambda p, i: w(a=w(h=(-10 + int(round(4 * p)), 9), el="back"), b=w(h=(9 + int(round(-2 * p)), 5 + int(round(abs(p)))), el="fwd")),
                # (round 5, agy: a hand-set pixel on the pile cancelled the trailing lag of gait; gone)
                things=lambda p, i: [MUG(3, -3 if i % 3 else -2), STACK(-13, 4)]
                + ([DUST((17, -1, 2), (19, -3, 1), (14, -3, 1))] if i in (1, 4) else []))
    # the run: a heavy man at full tilt. The pile clamped under the near arm, the mug pulled in to the chest and
    # slopping, the tie over his shoulder, the floor shaking at every landing
    run = sprint(reach=9, step=19, px=True, dx=-3, kick=6, knee=5, air=2, dip=2, hunch=5, shift=2, head=(2, 2), near=False, far=False,
                 things=lambda i: [T("mug", "b", 3, -3, 75), STACK(-12, 5 + (0 if i % 2 else 1))]
                 + ([DUST((-12, -1, 2), (-15, -3, 2), (-9, -4, 1), (14, -1, 1))] if i % 2 == 0
                    else [SWEAT(-13, -9)]),
                 extra=lambda i: w(tie=1, mouth="open" if i % 2 else None,
                                   arms=w(a=w(h=(-9, 9 if i % 2 else 10), el="back"),
                                          b=w(h=((10, 8), (11, 6), (9, 9), (11, 7))[i], el="fwd", z=72))))
    memo = lambda pts, **k: T("sheets", "a", 0, 0, 75, pts=pts, **k)
    # the pile set down behind him: it stands on the floor, whatever his hips do
    DOWN = lambda _=0, dy=0: T("stack", "f", -21, -13 + dy, 15, tall=True)
    def ring(r):
        pts = tuple((int(round(r * 1.15 * math.cos(math.radians(a_)))) - 2,
                     int(round(r * math.sin(math.radians(a_)))) + 6 if a_ != -90 else -(max(r, 13) + 9))      # the top one clear of his head
                    for a_ in (-150, -90, -30, 30, 150))
        return T("sheets", "s", 0, 0, 74, w=5, h=6, pts=pts)
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the memo fan: the arm wound far back, flat, with a spread of sheets
        windup=build(FAN, w(add=[memo(((-3, -6),)), DOWN(1, -6), MUG()]),
                     w(arms=w(a=w(h=(-14, 3), el="up")), add=[memo(((-6, -7), (-1, -8))), DOWN(3), MUG()]),
                     w(arms=w(a=w(h=(-12, -9), el="back", hand="open_l", z=72), b=w(h=(8, 3), hand="fist")), add=[DOWN(5), MUG()])),
        # (round 10: the strike's arm comes from the shoulder swung round to the front and points down the line; it no
        # longer lies across the chest as a slab, and the chest shows its lapels and the flying tie)
        attack=build(FAN[3:], w(tie=1, mouth="yell", hipx=1, hunch=2,
                                arms=w(a=w(h=(14, 5), sx=5, el="down", hand="open", z=72, smear=(3, -13)),
                                       b=w(h=(-12, 5), el="back", z=10, hand="open_l")), add=[DOWN(-5)]),
                     w(add=[DOWN(-4)]), w(add=[DOWN(-2)])),
        # the charge: head down like a bull, a fist cocked, steam
        windup_b=build(DASH, None, w(add=[T("puffs", "h", 16, 22, 80, pts=((0, 0, 2),))]),
                       w(head=(2, 4), hunch=3, mouth=None, bob=4, arms=w(b=w(h=(10, -8), el="fwd", z=72)),
                         add=[T("puffs", "h", 17, 22, 80, pts=((0, 0, 2), (3, -2, 2), (5, 1, 1), (-34, 2, 2), (-37, 0, 1)))])),
        attack_b=build(DASH[3:],
                       w(hipx=-3, shift=2, bob=3, drop=2, hunch=8, head=(7, 6), legs=w(a=(-12, 1, "down"), b=(7, 0)),
                         arms=w(a=w(h=(-13, 4), el="up", z=10), b=w(h=(12, 9), el="down", smear=(8, -8)))),
                       w(hipx=-2, shift=2, bob=5, drop=4, hunch=9, head=(7, 10), legs=w(a=(-11, 3, "down"), b=(7, 0)),
                         arms=w(a=w(h=(-9, 10), el="back", z=10, hand="open_l"), b=w(h=(11, 13), el="down", hand="open"))),
                       None),
        # the memo ring: the chest swells, the memos circle him, then fly out all round
        windup_c=[
            w(puff=3, bob=2, head=(0, 1), legs=w(a=(-5, 0), b=(5, 0)), arms=w(a=w(h=(-4, 7), el="back"), b=w(h=(5, 6), el="fwd")),
              things=[T("sheets", "s", 0, 5, 75, pts=((-2, 0), (2, -1)))]),
            w(puff=6, head=(0, -1), mouth="open", legs=w(a=(-6, 0), b=(6, 0)),
              arms=w(a=w(h=(-10, 3), el="up", hand="open_l"), b=w(h=(10, 3), el="up", hand="open")), things=[ring(10)]),
            w(tell="shot", puff=10, toes=1, dx=-1, head=(-1, -2), mouth="puff", legs=w(a=(-9, 0), b=(9, 0)),
              arms=w(a=w(h=(-14, -1), el="up", hand="open_l", z=72), b=w(h=(14, -1), el="up", hand="open", z=72)), things=[ring(14)]),
        ],
        attack_c=[
            w(puff=3, bob=3, head=(0, 1), mouth="yell", tie=1, legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(-16, 2), el="down", hand="open_l"), b=w(h=(16, 2), el="down", hand="open")),
              things=[ring(18), T("lines", "s", 0, 6, 83, pts=((-17, -9, 4, False), (13, -9, 4, False), (-19, 0, 5, False),
                                                              (14, 0, 5, False), (-17, 9, 4, False), (13, 9, 4, False), (0, -17, 4, True)),
                                col=(255, 255, 255))]),
            w(drop=4, bob=3, hunch=4, head=(3, 6), mouth="open", eyes="shut", legs=w(a=(-7, 0), b=(6, 0)),
              arms=w(a=w(h=(-7, 12), hand="open_l"), b=w(h=(8, 12), hand="open")),
              things=[SWEAT(12, 0), T("sheets", "s", -16, -4, 75, pts=((0, 0),))]),
            mrg(RECOVER, add=[T("sheets", "f", -20, -6, 75, pts=((0, 0),))]),
        ],
    )
    rows.update(common(dict(
        hold=w(add=[MUG(3, -3), STACK()]),
        hit1=w(arms=w(a=w(h=(-4, 9), el="back")), add=[T("mug", "b", 3, -4, 75, tip=1), T("stack", "f", -17, -13, 15, tall=True),
                    T("sheets", "s", 0, 0, 76, pts=((17, 8), (12, 16)), w=4, h=5)]),
        fly=w(add=[T("mug", "s", 13, -12, 75, tip=1), T("sheets", "s", 0, 0, 76, pts=((-17, -6), (-13, -15)), w=4, h=5)]),
        dangle=w(add=[T("mug", "b", 3, 3, 75)]),
        rage=w(tie=1, add=[T("puffs", "h", 17, 20, 80, pts=((0, 0, 2), (3, -2, 2), (-36, 1, 2), (-39, -1, 2)))]),
        # the roar: the head thrown back, the jaw dropped, both arms flung out as wide as he is tall
        roar=w(hunch=-2, puff=6, head=(-1, -2), legs=w(a=(-10, 0), b=(10, 0)),
               arms=w(a=w(h=(-17, -7), el="down", hand="open_l", z=72), b=w(h=(16, -8), el="down", hand="open", z=72))),
    )))
    for r in rows["surprised"][4:]:                   # his hands are empty in the roar: the mug and the pile are down
        r["things"] = [t for t in r["things"] if t["kind"] not in ("mug", "stack")] + [T("stack", "f", -19, -13, 15, tall=True)]
    rows["turn"] = turned(MG, arms=w(a=w(h=(-13, 9)), b=w(h=(11, 4), el="fwd", z=72)), things=[T("mug", "b", 3, -3, 75), T("stack", "s", -14, 4, 66, tall=True)])
    rows["tells"] = dict(windup="shot", windup_b="body", windup_c="shot")
    rows["aim"] = dict(A=("a", "memos"))
    return rows


def hr_rows():
    BIND = lambda x=5, y=9, z=68, **kw: T("binder", "s", x, y, z, huge=True, **kw)
    idle = [
        w(things=[BIND()]),
        w(bob=1, things=[BIND()]),
        w(bob=2, head=(-1, 1), arms=w(b=w(h=(9, -5), el="fwd", hand="point_l", z=76)), things=[BIND()]),
        w(bob=1, arms=w(b=w(h=(10, 4), hand="point_l", z=72)), legs=w(b=(4, 0, "up")),
          things=[BIND(), T("stars", "s", 9, 0, 80, pts=((0, 0),))]),
    ]
    walk = gait(stride=8, step=5, px=True, lift=4, dip=1, up=0, nod=0,        # prim but going somewhere: quick short steps under the skirt, the chin up, the binder bouncing
                arms=lambda p, i: w(a=w(h=(1, 9), z=70), b=w(h=(10, 8 - (2 if i % 3 == 2 else 0)), el="fwd", hand="open", z=72)),
                things=lambda p, i: [BIND(5, 9)],        # (round 5, agy: the hand-set bounce cancelled gait's lag)
                extra=lambda p, i: w(head=(0, -1 if i % 3 != 1 else 0)))
    # the run: the binder hugged to her chest in both arms, quick long steps out of the skirt, the chin down
    run = sprint(reach=7, step=14, px=True, kick=4, knee=3, air=2, dip=1, hunch=3, shift=2, head=(3, 2), near=False, far=False,
                 things=lambda i: [BIND(5, 8 if i % 2 else 9, z=73)]
                 + ([DUST((-10, -1, 2), (-13, -3, 1))] if i % 2 == 0 else [SPEED(-17, 4)]),
                 extra=lambda i: w(arms=w(a=w(h=(4, 7 if i % 2 else 8), el="back", z=76), b=w(h=(7, 8), z=60))))
    tuck = lambda x=6, y=10: T("binder", "s", x, y, 45, big=True)
    back = lambda: T("binder", "s", -9, 9, 5, huge=True)        # slung behind her while she draws
    forms = lambda pts, **k: T("sheets", "a", 0, 0, 75, pts=pts, band=MAGENTA, **k)
    bell = lambda x=1, y=-6, **k: T("bell", "b", x, y, 75, **k)
    ring = lambda: T("lines", "b", 1, -7, 82, pts=((-6, -1, 2, True), (-4, -5, 2, False), (4, -5, 2, False), (7, -1, 2, True),
                                                   (-9, -4, 2, True), (10, -4, 2, True)), col=(255, 244, 170))
    rows = dict(
        idle=idle, walk=walk, run=run,
        # the three forms: drawn low at the hip like a blade, the other hand pointing
        windup=[
            w(hipx=-1, bob=2, legs=w(a=(-6, 0), b=(6, 0)), arms=w(a=w(h=(-11, 8), el="back"), b=w(h=(9, 3), el="fwd")),
              things=[back(), forms(((-3, -3),))]),
            w(hipx=-2, bob=3, legs=w(a=(-8, 0), b=(8, 0)),
              arms=w(a=w(h=(-14, 7), el="back"), b=w(h=(12, 0), el="fwd", hand="point", z=72)),
              things=[back(), forms(((-6, -4), (-3, 0)))]),
            w(tell="shot", hipx=-3, bob=5, head=(-1, 1), legs=w(a=(-10, 0), b=(10, 0, "up")),
              arms=w(a=w(h=(-16, 5), el="up", hand="open_l", z=10), b=w(h=(14, -5), el="fwd", hand="point", z=72)), things=[back()]),
        ],
        attack=[
            w(hipx=3, bob=2, hunch=1, head=(2, 1), legs=w(a=(-10, 1, "down"), b=(8, 0)),
              arms=w(a=w(h=(14, 1), hand="open", z=72, smear=(-13, -9)), b=w(h=(-10, 3), z=10, hand="open_l")),
              things=[back()]),
            mrg(AIMED[4], add=[back()]),
            mrg(RECOVER, add=[back()]),
        ],
        # the mandatory training: the hand bell rung high, the other arm beckoning
        windup_b=build(SUMMON, w(add=[tuck(), bell()]), w(add=[tuck(), bell(swing=-1)]),
                       w(add=[tuck(), bell(swing=2), ring()])),
        attack_b=build(SUMMON[3:], w(add=[tuck(), bell(swing=-2), ring()]), w(add=[tuck(), bell(1, -4)]),
                       w(add=[tuck(), bell(1, -4)])),
        # the slam: the binder high in both hands, then flat on the floor
        windup_c=build(SLAM, w(add=[T("binder", "b", -4, -1, 68, huge=True)]), w(add=[T("binder", "b", -5, -8, 68, huge=True)]),
                       w(hipx=-1, arms=w(a=w(h=(2, -12), el="back", z=55), b=w(h=(10, -11), el="fwd", z=54)),
                         add=[T("binder", "b", -5, -8, 68, huge=True)])),
        attack_c=build(SLAM[3:], w(add=[T("binder", "b", -5, 6, 75, huge=True)]),
                       w(add=[T("binder", "f", 11, 0, 75, big=True, flat=True),
                              T("lines", "f", 9, 0, 82, pts=((-14, -2, 5, False), (9, -2, 5, False), (-12, -7, 4, False),
                                                             (8, -8, 3, False), (-4, -12, 4, True), (4, -13, 4, True))),
                              DUST((2, -4, 2), (0, -8, 2), (23, -6, 2))]),
                       w(add=[T("binder", "f", 11, 0, 75, big=True, flat=True)])),
    )
    rows.update(common(dict(
        hold=w(add=[BIND(5, 8, z=73)]),
        hit1=w(add=[T("binder", "b", 0, -6, 75, big=True), T("sheets", "s", 0, 0, 76, pts=((19, 6), (14, 14)), w=4, h=5)]),
        fly=w(add=[T("binder", "s", 9, -13, 75, huge=True), T("sheets", "s", 0, 0, 76, pts=((6, -20), (-15, -8)), w=4, h=5)]),
        sur1=w(arms=w(a=w(h=(2, 2), el="back", z=73, hand="open"))),
        dangle=w(arms=w(b=w(h=(6, 9), z=71)), add=[BIND(5, 10, z=68)]),
        rage=w(add=[T("sheets", "s", 0, 0, 76, pts=((-19, -12), (15, -15), (17, 4)), w=4, h=5, band=MAGENTA)]),
    )))
    for r in rows["surprised"][3:]:                   # in her rage the binder is down at her side
        r["things"] = [t for t in r["things"] if t["kind"] != "binder"] + [T("binder", "f", -18, -10, 20, huge=True)]
    rows["turn"] = turned(HR, arms=w(a=w(h=(-5, 9), el="down", z=70), b=w(h=(5, 9), el="down", z=71)),
                          things=[T("binder", "s", 0, 9, 68, huge=True)])
    rows["tells"] = dict(windup="shot", windup_b="soft", windup_c="body")
    rows["aim"] = dict(A=("a", "forms"))
    return rows


# ------------------------------------------------------------------ the death glitch
def seed_of(*parts):
    return zlib.crc32("/".join(str(p) for p in parts).encode())


GLITCH_LINE = (92, 62, 176)       # a dead scan line inside the figure (frame 3 only): deep violet, not a hole


def glitch(cell, level, seed, head_bottom=None, plain=None):
    """The AI pushed out of a colleague, round 10: the figure stays this colleague. A few bands of
    rows (3-4 in frame 2 = level 1, 5-6 in frame 3 = level 2) slip sideways by 1-3 px like a bad
    signal; every other row stays where it was. Level 1 leaves the head whole (no band above
    `head_bottom`, a cell row); level 2 may slip one band through the chin, shows the plain
    colleague (`plain`: the same pose with its own eyes back) in two of its bands, and has two dead
    scan lines inside the body. The ink outline is closed again after the slip (a body pixel left
    bare at a band's step becomes ink). Teal and violet peel off the outline only: a fringe at the
    ends of the slipped bands (violet on the side the band came from, teal ahead of it) and a few
    two-pixel flakes drifting up from the edge; none on the face."""
    rng = np.random.default_rng(seed)
    CH, CW = cell.shape[:2]
    solid0 = cell[..., 3] > 0
    ys = np.nonzero(solid0.any(1))[0]
    if not len(ys):
        return cell.copy()
    top, bot = int(ys.min()), int(ys.max())
    if head_bottom is None:
        head_bottom = top + int((bot - top) * 0.42)       # the printer: the lid and its screen stay whole
    head_bottom = min(max(head_bottom, top + 4), bot - 12)
    out = cell.copy()
    y_lo = head_bottom + 1 if level == 1 else head_bottom - 3
    n_bands = int(rng.integers(3, 5)) if level == 1 else int(rng.integers(5, 7))
    span = bot - 1 - y_lo
    slot = span / n_bands
    max_sh = 2 if level == 1 else 3
    bands = []
    last = 0
    for i in range(n_bands):
        h = int(rng.integers(2, 4)) if level == 1 else int(rng.integers(2, 5))
        h = min(h, max(2, int(slot) - 1))                 # at least one still row between two bands
        y0 = y_lo + int(round(i * slot)) + int(rng.integers(0, max(1, int(slot) - h)))
        sh = int(rng.integers(1, max_sh + 1)) * (1 if rng.random() < 0.5 else -1)
        if sh == last:                                    # two neighbours never slip the same way: it would read as a lean
            sh = -sh
        last = sh
        if level == 1 and i == 0:
            sh = max(-1, min(1, sh))                      # the band under the chin: one pixel, the neck holds
        bands.append((y0, min(y0 + h, bot), sh))
    for k, (y0, y1, sh) in enumerate(bands):
        src = plain if (plain is not None and level == 2 and k % 3 == 1) else cell
        band = src[y0:y1]
        moved = np.zeros_like(band)
        if sh > 0:
            moved[:, sh:] = band[:, :-sh]
        else:
            moved[:, :sh] = band[:, -sh:]
        out[y0:y1] = moved
    if level == 2:                                        # two dead scan lines, inside the silhouette, below the head
        for _ in range(2):
            y = int(rng.integers(head_bottom + 2, bot - 2))
            row = out[y]
            inner = (row[:, 3] > 0) & ~(row[:, :3] == INK).all(-1)
            row[inner] = (*GLITCH_LINE, 255)
    # the outline closed again: a coloured pixel that now touches nothing becomes ink
    solid = out[..., 3] > 0
    ink = solid & (out[..., :3] == INK).all(-1)
    bare = solid & ~ink & grow(~solid, False)
    bare[0] = bare[-1] = False; bare[:, 0] = bare[:, -1] = False
    out[bare] = (*INK, 255)
    # the fringe at the ends of the slipped bands, outside the ink
    fr = out.copy()
    for (y0, y1, sh) in bands:
        for y in range(y0, y1):
            xs = np.nonzero(out[y, :, 3])[0]
            if len(xs) < 5:
                continue
            xl, xr = int(xs[0]), int(xs[-1])
            lead, trail = (xr + 1, xl - 1) if sh > 0 else (xl - 1, xr + 1)
            if 0 <= lead < CW:
                fr[y, lead] = (*TEAL, 255)
            if 0 <= trail < CW and (y - y0) % 2 == 0:
                fr[y, trail] = (*VIOLET, 255)
    out = fr
    # flakes peeling off the outline and drifting up: from the body's sides and the shoulders, never over the face
    solid = out[..., 3] > 0
    e = edge(out[..., 3], False)
    e[:head_bottom + 1 if level == 1 else top + 2] = False
    eys, exs = np.nonzero(e)
    n = (7 if level == 1 else 16) * (2 if CW > 50 else 1) // 1
    if len(exs):
        cxm = float(np.nonzero(solid.any(0))[0].mean())
        for i in rng.choice(len(exs), size=min(len(exs), n), replace=False):
            x, y = int(exs[i]), int(eys[i])
            col = TEAL if rng.random() < 0.55 else VIOLET
            away = 1 if x >= cxm else -1
            rise = int(rng.integers(0, 3 + 3 * level))
            px_, py_ = x + away * int(rng.integers(0, 1 + 2 * level)), y - rise
            for (qx, qy) in ((px_, py_), (px_ + away * int(rng.integers(0, 2)), py_ - 1)):
                if 0 <= qy < CH and 0 <= qx < CW and out[qy, qx, 3] == 0:
                    out[qy, qx] = (*col, 255)
    return out


# ------------------------------------------------------------------ the printer (its body says it)
PR_L, PR_W, PR_H = 6, 29, 40     # the art's left margin, the body's width and height (lid 0-5, body 6-39)
PR_WF = 23                       # the body's width seen from the front (the `turn` row)
PR_LID = ((70, 78, 112), (108, 118, 156), (46, 52, 80))            # the lid and the tray: base, light, shade
PR_BODY = ((206, 210, 222), (240, 243, 248), (152, 160, 184), (112, 120, 148))
PR_DARK = (30, 28, 46)
PR_SCREEN = (36, 40, 64)


def printer_art(stage, eyes="glow", led="on", front=False):
    """The printer, drawn: a dark lid on a light body (four clusters of value: the lid, the lit
    front, the shaded side, the dark screen), and on the screen one clear face: two eyes of light
    and a small crooked mouth. Body-local coordinates (u, v); returns the image. `front`: the box
    seen square on (the `turn` row): narrower, the screen in the middle, a sliver of each side."""
    a = np.zeros((PR_H + 2, PR_L + PR_W + 6, 4), np.uint8)
    mul = {0: (1, 1, 1), 1: (0.98, 1, 1), 2: (0.84, 0.97, 0.9), 3: (0.8, 0.76, 1.0)}[stage]
    tn = lambda c: tuple(int(min(255, v * m)) for v, m in zip(c, mul))
    B, HI, SH, SH2 = (tn(c) for c in PR_BODY)
    LID, LID_HI, LID_SH = PR_LID
    W = PR_WF if front else PR_W
    side = 2 if front else 5                                    # the side panel's width
    d = 1 if front else 0                                       # the screen's content, moved to the middle
    s1 = 19 + d                                                 # the screen frame's right edge

    def R(u0, v0, u1, v1, col):
        a[v0:v1 + 1, PR_L + u0:PR_L + u1 + 1] = (*col, 255)
    W1 = W - 1
    R(0, 6, W1, 39, B)
    R(0, 7, 1, 39, HI); R(0, 7, W1 - side, 7, HI)
    R(W1 - side + 1, 7, W1, 39, SH); R(W1, 7, W1, 39, SH2)      # the side panel
    R(0, 6, W1, 6, PR_DARK)                                     # the seam under the lid
    R(2, 22, W1 - side - 1, 24, PR_DARK)                        # the mouth of the paper path
    R(2, 25, W1 - side - 1, 25, HI)
    R(0, 27, W1 - side, 27, SH)                                 # two drawers
    R(0, 33, W1 - side, 33, SH)
    R(8, 29, 15 - d, 30, SH2); R(8, 35, 15 - d, 36, SH2)
    R(0, 39, W1, 39, SH2)
    R(2, 9, s1, 20, SH2); R(3, 10, s1 - 1, 19, PR_SCREEN)       # the screen in its frame
    ledc = {"on": (120, 244, 110), "off": (70, 78, 96), "red": (255, 84, 84)}[led]
    if front:
        R(s1 - 1, 21, s1, 21, ledc)                             # the status light under the screen's corner
    else:
        R(21, 14, 22, 15, SH2); R(21, 18, 22, 19, SH2)          # two keys
        R(21, 10, 22, 11, ledc)
    R(-1, 0, W, 5, LID); R(-1, 0, W, 0, LID_HI); R(-1, 1, 0, 4, LID_HI)
    R(-1, 5, W, 5, LID_SH); R(W - (2 if front else 4), 1, W, 5, LID_SH)
    R(5, 2, 13, 2, LID_HI)                                      # the light along its top
    a[0, PR_L - 1] = 0; a[0, PR_L + W] = 0
    teal, mint, off = TEAL, (226, 255, 250), (84, 92, 116)
    E = [(5 + d, 12), (12 + d, 12)]                             # the two eyes: 4 x 4, top-left corners
    if stage == 3:                                              # the screen a void, five eyes opening in it
        R(3, 10, s1 - 1, 19, (52, 36, 110))
        for (u, v) in ((4, 11), (9, 10), (15, 11), (6, 16), (11, 15), (16, 17)):
            R(u + d, v, u + d + 1, v + 1, (34, 24, 72))
        E = [(4 + d, 12), (13 + d, 12), (9 + d, 16)]
    for i, (u, v) in enumerate(E):
        if eyes == "dark":                                      # freed: a plain idle screen
            R(u + 1, v + 2, u + 2, v + 2, off)
        elif eyes == "shut":
            R(u, v + 2, u + 3, v + 2, off)
        elif eyes == "flare":
            R(u - 1, v - 1, u + 4, v + 4, teal); R(u, v, u + 3, v + 3, (255, 255, 255))
        elif eyes == "wide":
            R(u, v - 1, u + 3, v + 3, teal); R(u + 1, v, u + 2, v + 1, mint)
        else:                                                   # a scowl of light: the inner top corner cut
            R(u, v, u + 3, v + 3, teal); R(u + 2, v + 1, u + 2, v + 2, mint)
            cu = u + 3 if i == 0 else u
            if stage < 3:
                R(cu, v, cu, v, PR_SCREEN); R(cu - (1 if i == 0 else -1), v, cu - (1 if i == 0 else -1), v, PR_SCREEN)
                R(cu, v + 1, cu, v + 1, PR_SCREEN)
    if stage < 3:                                               # the mouth: a short crooked line
        mc = (214, 222, 236) if eyes != "dark" else off
        for k, dv in enumerate((0, 1, 1, 0, 1, 1, 0)):
            R(7 + d + k, 17 + dv, 7 + d + k, 17 + dv, mc)
        if eyes in ("wide", "flare"):
            R(8 + d, 17, 12 + d, 18, PR_DARK); R(8 + d, 17, 12 + d, 17, mc)
    if stage == 1:                                              # a first crack of light in the glass
        for (u, v) in ((18, 10), (17, 11), (17, 12), (16, 13)):
            R(u + d, v, u + d, v, mint if v == 12 else teal)
    if stage >= 2:                                              # what hangs out of the paper path
        cols = [((126, 164, 152), TEAL)] if stage == 2 else [((60, 160, 150), TEAL), ((104, 72, 204), VIOLET)]
        us = ((4, 9, 14, 19) if stage == 2 else (3, 7, 11, 15, 19, 21)) if not front else \
            ((4, 9, 13, 18) if stage == 2 else (3, 6, 9, 12, 15, 18))
        for k, u in enumerate(us):
            ln = (3 + (k * 5) % 3) if stage == 2 else (7 + (k * 7) % 7)
            body_, tip_ = cols[k % len(cols)]
            for i in range(ln):
                uu = u + int(round(math.sin((i + k * 2) * 0.8) * (1.3 if stage == 3 else 0.5)))
                R(uu, 24 + i, uu, 24 + i, tip_ if i == ln - 1 else body_)
        seam = SKINS[3][1]
        for v in range(8, 39):
            if v not in range(9, 26) and (v // 3) % 2:
                R(W1 - side, v, W1 - side, v, seam)
    return a


def t_cloud(x, y, s=2, specks=True, col=(176, 170, 204)):
    """A toner puff: an outlined cloud with a magenta and a yellow speck."""
    def draw(a):
        rect(a, x - s, y - s + 1, x + s, y + s - 1, col)
        rect(a, x - s + 1, y - s, x + s - 1, y + s, col)
        px(a, x - s + 1, y - s + 1, (226, 222, 244))
        if specks:
            px(a, x + s - 1, y, MAGENTA)
            px(a, x - 1, y + s - 1, (255, 222, 84))
    return lay(draw)


THINGS["cloud"] = t_cloud
PT = lambda kind, x=0, y=0, z=80, **kw: dict(kind=kind, x=x, y=y, z=z, kw=kw)


def printer_frame(stage=0, **p):
    """One frame of the printer. Extra things are placed from the floor centre under it."""
    g = p.get
    CW, G, M = Cell.W, Cell.GROUND, Cell.M
    eyes = g("eyes", "glow")
    st = 0 if eyes == "dark" else stage
    front = g("front", False)
    sk = printer_art(st, eyes, g("led", "on"), front)
    bxo, byo, BW, BH = PR_L, 0, (PR_WF if front else PR_W), PR_H
    lid = g("lid", 0)
    P = 12
    sk = np.pad(sk, ((P, 0), (0, 0), (0, 0)))
    if lid:                                             # the lid swings up on its hinge at the back: a dark wedge opens
        seam = P + 6
        for x in range(sk.shape[1]):
            l = int(round(lid * (x - bxo + 2) / (BW + 2)))
            col = sk[:, x].copy()
            if l <= 0 or not col[seam - 1, 3]:
                continue
            sk[:seam - l, x] = col[l:seam]
            sk[seam - l:seam, x] = (*PR_DARK, 255)
            if g("scan", False):                        # the scanner's bar of light in the gap
                sk[seam - 1, x] = (255, 248, 196, 255)
                if l > 3:
                    sk[seam - 2, x] = (255, 214, 120, 255)
    # Reared up on its back caster (a hit, a shot's kick). The box is not turned and nothing
    # slides: its sides stay upright and its features where they are; the floor line of the box is
    # drawn climbing toward the front in level steps, and the casters under it hang at their step.
    rear = g("rear", 0)
    step = lambda u: (max(0, min(u, BW - 1)) * (rear + 1)) // BW
    if rear:
        base = P + 39
        for u in range(-1, BW + 1):
            r_ = step(u)
            if r_ and sk[base, bxo + u, 3]:
                line = sk[base, bxo + u].copy()
                sk[base - r_ + 1:base + 1, bxo + u] = 0
                sk[base - r_, bxo + u] = line
    swell, tall = g("swell", 0), g("tall", 0)
    H0, W0 = sk.shape[:2]
    if swell or tall:
        im = Image.fromarray(sk).resize((W0 + swell, H0 + tall), Image.NEAREST)
        sk = np.asarray(im).copy()
    sx, sy = sk.shape[1] / W0, sk.shape[0] / H0
    cx = CW // 2 + g("dx", 0)
    hop = g("hop", 0)
    bot = G - 4 - hop                                   # the body's lowest row; the casters go below
    ox = cx - int(round((bxo + BW / 2) * sx))
    oy = bot - int(round((P + byo + BH) * sy)) + 1
    U = lambda u: ox + int(round((bxo + u) * sx))
    V = lambda v: oy + int(round((P + byo + v) * sy))

    bodyl = blank()
    over(bodyl, sk, M + ox, M + oy)
    bodyl = close_outline(bodyl)

    # The casters are its feet. The body is a box and stays a box: level, its sides upright. When
    # it steps, the body comes up (`hop`) and the casters named in `plant` stay on the floor on a
    # longer stem (the leg it stands on); the others hang under the body, off the floor.
    cast = blank()
    roll = g("roll", 0)
    plant = g("plant", "")
    for i, (u, side) in enumerate(((11, "m"), (3, "l"), (19, "r")) if front else ((13, "m"), (3, "l"), (25, "r"))):      # the middle one first: it sits behind
        X = U(u)
        colm = bodyl[:, X + M, 3]
        ys = np.nonzero(colm[:bot + M + 2])[0]
        yb = (ys.max() - M) if len(ys) else bot
        up_ = (0 if side in plant else hop) + step(u)
        rect(cast, X, yb, X, G - 3 - up_, (120, 126, 150))
        dark = i == 0
        rect(cast, X - 2, G - 2 - up_, X + 2, G - up_, (104, 110, 140) if dark else (150, 158, 190))
        rect(cast, X - 1, G - 3 - up_, X + 1, G - 3 - up_, (104, 110, 140) if dark else (150, 158, 190))
        hx, hy = ((-1, -2), (1, -2), (1, 0), (-1, 0))[(roll + i) % 4]
        px(cast, X + hx, G - up_ + hy, (236, 240, 250))
        px(cast, X, G - 1 - up_, (40, 40, 58))
    cast = outline(cast)

    trayl = blank()
    tray, sheet, droop = g("tray", 0), g("sheet", 0), g("droop", 0)
    tx0, ty = U(BW - 3), V(23)
    grip = [tx0 + tray + 3, ty]                         # the tray's mouth: where the sheet leaves
    if tray or sheet:
        for i in range(tray + 3):
            yy = ty + int(round(droop * max(i - 2, 0) / max(tray, 1)))
            rect(trayl, tx0 + i, yy + 1, tx0 + i, yy + 4, PR_LID[0])
            px(trayl, tx0 + i, yy + 1, PR_LID[1])
            px(trayl, tx0 + i, yy + 4, PR_LID[2])
        rect(trayl, tx0 + tray + 2, ty + droop - 1, tx0 + tray + 2, ty + droop + 1, PR_LID[1])      # the tray's lip
        for i in range(tray + sheet + 2 if sheet else 0):
            sag = max(0, i - tray - 2) // 2 if g("sag", False) else 0
            yy = ty + int(round(droop * max(i - 2, 0) / max(tray, 1))) + sag
            rect(trayl, tx0 + 1 + i, yy - 1, tx0 + 1 + i, yy, PAPER)
            if i % 3 == 1:
                px(trayl, tx0 + 1 + i, yy, (255, 150, 196))
        trayl = outline(trayl)

    out = blank()
    over(out, cast); over(out, bodyl); over(out, trayl)
    corel = blank()
    over(corel, bodyl); over(corel, trayl)
    bad = {"rock", "tip", "lean", "tilt"} & set(p)
    assert not bad, f"printer {p.get('_tag', '?')}: {bad} is gone; a box stays a box (hop, plant, tall, swell, dx)"
    LAST["grip"] = (grip[0], grip[1])
    for th in g("things", []):
        lyr = THINGS[th["kind"]](cx + th["x"], G + th["y"], **th["kw"])
        if th["z"] < 0:
            lyr2 = lyr.copy(); over(lyr2, out); out = lyr2
        else:
            over(out, lyr)
    contour(out, corel[..., 3] > 0, g("tell", None))
    return fit(out, f"printer-c{stage} {p.get('_tag', '?')}")


def printer_rows():
    sheet = lambda x, y, **k: PT("sheets", x, y, w=6, h=4, **k)
    cl = lambda x, y, s=2, **k: PT("cloud", x, y, s=s, **k)
    lines = lambda pts, **k: PT("lines", 0, 0, pts=pts, **k)
    stars = lambda pts, **k: PT("stars", 0, 0, pts=pts, **k)
    dustl = PT("puffs", -19, -1, pts=((0, 0, 2), (-2, -3, 1), (2, -3, 1)), col=(176, 182, 204))
    dustr = PT("puffs", 17, -1, pts=((0, 0, 2), (2, -3, 1), (-2, -3, 1)), col=(176, 182, 204))
    rows = dict(
        # the status light blinks, the body hums up and down, a sheet peeks out like a tongue
        idle=[w(), w(led="off", tall=1), w(tall=2, tray=2, sheet=1), w(led="off", tall=1, tray=1)],
        # it walks on its casters: up onto the front one, a heavy landing that squashes the box and
        # kicks up dust, a rebound; then the same on the back one. The tray bounces a beat behind.
        # (anim pass round 5: a lower hop and a smaller squash, the lid travelling 3-4 px, not 5)
        walk=[w(hop=2, plant="r", roll=0, dx=1, tall=1, tray=2, sheet=1),
              w(roll=1, dx=1, tall=-2, swell=2, tray=3, lid=1, things=[dustr]),
              w(hop=1, plant="lmr", roll=2, tall=1, tray=1),
              w(hop=2, plant="l", roll=3, dx=-1, tall=1, tray=1),
              w(roll=0, dx=-1, tall=-2, swell=2, tray=2, sheet=1, lid=1, things=[dustl]),
              w(hop=1, plant="lmr", roll=1, tall=1, tray=3)],
        # the feed: the tray slides out, the lid lifts, the scanner bar lights (the sheet itself is
        # drawn by the game at the tray's mouth, turned to the aim); it rolls back on its casters
        windup=[w(tray=3, sheet=1, lid=3, dx=-1),
                w(tray=6, sheet=1, lid=7, dx=-2, tall=-1, scan=True),
                w(tell="shot", tray=9, lid=11, dx=-3, tall=1, scan=True, eyes="wide")],
        # the shot kicks it back and flat; it bounces up on its back caster, then drops and sags
        # the strike is a recoil: the box kicked two pixels further back and up on its back caster,
        # the tray snapped in, the lid slammed shut, a puff of paper dust and scraps at the slot
        attack=[w(tray=2, tall=-3, swell=1, dx=-5, rear=3, lid=0, eyes="wide",
                  things=[cl(21, -23, 2, specks=False, col=(232, 236, 246)), PT("sheets", 23, -32, w=4, h=3), PT("sheets", 24, -17, w=3, h=3),
                          PT("puffs", 0, 0, pts=((25, -26, 2), (18, -29, 1), (22, -18, 1)), col=PAPER),
                          lines(((16, -36, 5, False), (17, -12, 4, False)), col=(226, 232, 246))]),
                w(tray=4, droop=3, lid=5, hop=3, plant="l", tall=2, dx=-2, eyes="shut", led="red",
                  things=[cl(-4, -54, 2, specks=False), PT("puffs", -2, -58, pts=((0, 0, 2), (3, -2, 1)))]),
                w(tray=5, droop=4, lid=6, tall=-4, swell=2, eyes="shut", led="off", dx=0,
                  things=[cl(2, -50, 1, specks=False), PT("puffs", 15, -40, pts=((0, 0, 2), (3, -2, 2), (5, 1, 1)), col=(206, 226, 255)),
                          dustl, dustr])],
        # a hit: crunched flat and shoved back
        # a hit: knocked back onto its back caster, the front ones in the air, the lid jolted wide
        # open, a scrap of paper flying out of it; then it drops back
        hit=[w(rear=5, dx=-4, lid=10, tall=-1, tray=2, droop=2, eyes="shut", led="red",
               things=[PT("sheets", 6, -60, w=5, h=4), PT("sheets", 15, -55, w=3, h=3),
                       PT("puffs", 0, 0, pts=((3, -55, 1), (13, -59, 1), (19, -51, 1)), col=PAPER),
                       lines(((17, -40, 4, False), (19, -34, 5, False), (17, -28, 3, False)), col=(226, 232, 246))]),
             w(rear=2, tall=-2, swell=1, dx=-2, lid=4, eyes="shut", things=[PT("sheets", 12, -56, w=4, h=3)])],
        # startled (it jumps, the lid and the tray fly open), landed flat, dazed (sagging on its
        # casters, a sheet hanging out), a rage
        surprised=[w(hop=3, dx=-2, lid=8, tray=3, sheet=1, tall=2, eyes="wide",
                     things=[sheet(-12, -62), sheet(3, -60),
                             lines(((-19, -52, 2, True), (17, -54, 2, True)), col=(255, 244, 170))]),
                   w(tall=-3, swell=1, dx=-2, lid=3, tray=2, eyes="wide"),
                   w(tall=-2, lid=2, tray=3, droop=2, sheet=3, sag=True, eyes="shut", led="off", dx=-1,
                     things=[PT("swirl", 0, -50)]),
                   w(swell=3, tall=5, lid=1, eyes="wide", led="red", things=[cl(-9, -57, 1, specks=False)]),
                   w(swell=5, tall=-2, lid=9, tray=4, eyes="flare", led="red",
                     things=[PT("zaps", 0, -28), cl(-12, -55, 2, specks=False), cl(10, -58, 2, specks=False),
                             lines(((-21, -40, 3, False), (19, -42, 3, False), (0, -62, 3, True)), col=(255, 255, 255))])],
        # the toner: the whole machine swells, panels bulging, toner puffing at the seams
        windup_b=[w(swell=2, tall=1, things=[cl(-17, -40, 1)]),
                  w(swell=3, tall=2, lid=1, dx=-1, things=[cl(-18, -42, 2), cl(18, -26, 1)]),
                  w(tell="shot", swell=8, tall=5, lid=2, eyes="wide", led="red",
                    things=[cl(-19, -44, 2), cl(19, -30, 2), cl(-10, -54, 2), cl(14, -50, 1), cl(-19, -18, 1)])],
        # the burst: the box blown flat and wide and off the floor, the lid thrown open, the tray
        # shot out, toner bursting from every seam
        attack_b=[w(swell=5, tall=-8, hop=3, lid=9, tray=3, droop=2, dx=-1, eyes="flare", led="red",
                    things=[cl(-18, -40, 3), cl(18, -44, 3), cl(-17, -14, 3), cl(18, -12, 3), cl(-7, -57, 3),
                            cl(8, -57, 3), cl(-19, -27, 2), cl(19, -28, 2), cl(0, -8, 2),
                            lines(((-21, -51, 3, False), (19, -53, 3, False), (0, -61, 3, True), (-12, -60, 2, True),
                                   (13, -61, 2, True), (-21, -20, 3, False), (19, -20, 3, False)), col=(255, 255, 255))]),
                  w(swell=-2, tall=-3, lid=4, eyes="shut", led="off",
                    things=[cl(-17, -6, 2), cl(17, -5, 2), cl(-8, -50, 1, specks=False),
                            PT("puffs", 15, -44, pts=((0, 0, 2), (3, -2, 2), (5, 1, 1)), col=(206, 226, 255))]),
                  w(tall=-4, swell=1, lid=5, eyes="shut", led="off", tray=5, droop=4, dx=-1,
                    things=[cl(-16, -4, 1), cl(16, -3, 1), PT("swirl", 0, -50)])],
    )
    # the scoot: nose up on its back caster, the box low and wide, the casters spinning half a turn a frame, the tray
    # pulled in and the lid chattering, dust and streaks behind
    streak = lambda y0=-30: lines(((-20, y0, 3, False), (-19, y0 + 9, 4, False), (-20, y0 + 18, 3, False)), col=(226, 232, 246))
    dustb = lambda k=0: PT("puffs", -16 - k, -1, pts=((0, 0, 2), (-2, -2, 2), (0, -4, 1), (-3, 0, 1)), col=(176, 182, 204))
    rows["run"] = [w(rear=5, dx=4, tall=-3, swell=2, roll=0, lid=1, eyes="wide", things=[dustb(), streak()]),
                   w(rear=3, dx=5, tall=-1, roll=2, hop=1, plant="l", lid=3, eyes="wide", things=[dustb(1), streak(-33)]),
                   w(rear=5, dx=4, tall=-3, swell=2, roll=0, lid=2, eyes="wide", things=[dustb(1), streak(-28)]),
                   w(rear=3, dx=5, tall=-1, roll=2, hop=1, plant="l", lid=4, eyes="wide", things=[dustb(), streak(-31)])]
    jolt = w(tall=5, swell=-2, hop=1, eyes="flare", led="red", lid=1)
    freed = [w(eyes="dark", hop=2, tray=3, sheet=1, tall=1),
             w(eyes="dark", tall=-2, swell=1, tray=3, sheet=3, dx=-2),
             w(eyes="dark", tray=3, sheet=5, sag=True, dx=-3)]
    rows.update(jolt=jolt, freed=freed)
    rows["turn"] = [w(front=True, hop=1, plant="lr", tall=1)]      # square on, a caster off the floor: mid-pivot
    rows["tells"] = dict(windup="shot", windup_b="shot")
    rows["aim"] = dict(A=("grip", "sheet"))
    return rows


# ------------------------------------------------------------------ sheets
ROWS = ["idle", "walk", "windup", "attack", "hit", "death", "surprised", "windup_b", "attack_b", "windup_c", "attack_c",
        "turn", "run",
        "windup_d", "attack_d", "windup_e", "attack_e"]     # (R&D: B.U.D.D.Y.'s move sets D and E, rows 13-16 of a 17-row sheet)
SETS = dict(A=("windup", "attack"), B=("windup_b", "attack_b"), C=("windup_c", "attack_c"), D=("windup_d", "attack_d"),
            E=("windup_e", "attack_e"))
PROP_CELL = (11, 5)               # anim pass round 5: what the freed colleague dropped, where it lies in death frame 3
TYPES = [                         # (sheet base, cell, rows in the sheet, stages, character, row function)
    ("de-klant", (44, 64), 13, (0, 1, 2, 3), K, klant_rows),
    ("de-stagiair", (44, 64), 13, (0, 1, 2, 3), S, stagiair_rows),
    ("de-projectmanager", (44, 64), 13, (0, 1, 2, 3), PM, pm_rows),
    ("de-scrum-master", (44, 64), 13, (0, 1, 2, 3), SC, scrum_rows),
    ("de-printer", (44, 64), 13, (0, 1, 2, 3), None, printer_rows),
    ("de-recruiter", (44, 64), 13, (0, 1, 2, 3), RC, recruiter_rows),
    ("boss-manager", (56, 80), 13, (0, 3), MG, manager_rows),
    ("boss-hr", (56, 80), 13, (0, 3), HR, hr_rows),
]
CHECK_TYPES = list(TYPES)         # check.png shows the first eight; the R&D floor's types have their own check (art/v017/rnd.py)


def make_sheet(base, cell, nrows, stage, ch, rows, anchors=None):
    """One sheet. With `anchors` (a dict) the hand's grip point of every directional set is noted:
    in the held tell frame and in the strike frame, from the cell's bottom-centre."""
    set_cell(*cell)
    CW, CH = cell
    machine = ch is not None and hasattr(ch, "frame")   # (R&D floor: a drawn machine of its own, like the printer)
    if ch is None:
        draw = lambda pose, tag, st=stage: printer_frame(st, _tag=tag, **pose)
    elif machine:
        draw = lambda pose, tag, st=stage: ch.frame(st, _tag=tag, **pose)
    else:
        draw = lambda pose, tag, st=stage: render(ch, st, _tag=tag, **pose)
    where = {}                                    # (row name, frame) -> (set, "tell" | "strike", hand)
    for key, (hand, _obj) in rows.get("aim", {}).items():
        where[(SETS[key][0], 2)] = (key, "tell", hand)
        where[(SETS[key][1], 0)] = (key, "strike", hand)
    sheet = np.zeros((nrows * CH, 6 * CW, 4), np.uint8)
    prop = None
    for r, name in enumerate(ROWS[:nrows]):
        if name == "death" and "death_poses" in rows:
            # (floor 15: a death of its own, six poses: frames 2 and 3 glitched as every death is; a pose may be a
            # function that draws its cell itself; the dropped prop in `prop_pose`)
            frames = []
            for i, f in enumerate(rows["death_poses"]):
                LAST.pop("head_bottom", None)
                im = f() if callable(f) else draw(f, f"death{i}")
                if i in (1, 2):
                    im = glitch(im, i, seed_of(base, stage, 2 * i - 1), LAST.get("head_bottom"))
                frames.append(im)
            if rows.get("prop_pose"):
                prop = rows["prop_pose"]()
        elif name == "death":
            jolt, freed = rows["jolt"], rows["freed"]
            stiff = {**jolt, "hop": 0}
            LAST.pop("head_bottom", None)
            body = draw(stiff, "death1")
            hb = LAST.get("head_bottom")                  # (the printer has none: its lid and screen are kept)
            same = draw({**stiff, "eyes": "dark" if ch is None else "plain", "things": []}, "death2b", 0)      # this colleague, its own eyes back
            if ch is not None and not machine:
                # The anim pass (25 Dec): the body gives as the AI is pushed out, so the death has
                # weight: frame 2 the knees buckle and the arms drop, frame 3 it sags over bent
                # knees, head hanging, arms limp; then frame 4 the plain colleague comes back up.
                def sag(k, land=False):
                    hx_, hy_ = stiff.get("head", (0, 0))
                    arms_ = {kk: dict(vv, h=(int(round(vv["h"][0] * (0.85 if k == 1 else 0.6))), vv["h"][1] + 4 * k), el="down")
                             for kk, vv in stiff.get("arms", {}).items() if "h" in vv}
                    # round 2: what was flung up falls, faster each frame (+4, then +9 px)
                    # round 3: frame 2 the top of its arc, frame 3 on the floor beside the front foot
                    # (round 4: the top of the arc is well above where it left the hand, clear of the
                    # sagging head; the landing gets a dust tick)
                    # (round 5: frame 3 is drawn without it; `land` draws the main prop alone where it
                    # lands, for the prop cell the game puts on the floor, steady, out of the glitch)
                    things_ = stiff.get("things", [])
                    if k == 1:
                        th_ = [dict(t_, y=t_["y"] - 9) for t_ in things_]
                    elif land:
                        # (round 5: what can lie flat lies flat: the binder on its back, the mug on its side)
                        # (and a little further out, x 11: beside the front foot, not under it)
                        lie = lambda t_: dict(t_, at="f", x=9, y=-1, kw={**t_.get("kw", {}), "flat": True, "huge": True}) if t_["kind"] == "binder" else \
                            dict(t_, at="f", x=11, y=-3, kw={**t_.get("kw", {}), "lying": True, "tip": 0}) if t_["kind"] == "mug" else \
                            dict(t_, at="f", x=11, y=-2, kw={**t_.get("kw", {}), "pitch": 0, "cups": 0, "jig": 0}) if t_["kind"] == "tray" else \
                            dict(t_, at="f", x=11, y=-11 if t_["kind"] == "stack" else -4)
                        th_ = [lie(t_) for t_ in things_[:1]]
                    else:
                        th_ = []
                    return mrg(stiff, bob=2 * k, drop=k, hunch=(0, 1, 3)[k], head=(hx_ + k - 1, hy_ + 2 * k), arms=arms_, things=th_)
                LAST.pop("head_bottom", None)
                b2 = draw(sag(1), "death1")
                hb2 = LAST.get("head_bottom", hb)
                b3 = draw(sag(2), "death2")
                hb3 = LAST.get("head_bottom", hb)
                same3 = draw({**sag(2), "eyes": "plain", "things": []}, "death2b", 0)
                f2 = glitch(b2, 1, seed_of(base, stage, 1), hb2)
                f3 = glitch(b3, 2, seed_of(base, stage, 3), hb3, same3)
                landed = sag(2, land=True)
                if landed["things"]:
                    # the prop alone, drawn where render() puts a floor thing (its own outline)
                    th_ = landed["things"][0]
                    px0 = CW // 2 + landed.get("dx", 0) + th_["x"]
                    raw = THINGS[th_["kind"]](px0, Cell.GROUND + th_["y"], **th_["kw"])
                    if th_["kind"] == "tray":         # (round 5, Opus: a bare bar did not read: its cups lie beside it)
                        over(raw, t_cup(px0 - 10, Cell.GROUND - 2, lying=1))
                        over(raw, t_cup(px0 - 16, Cell.GROUND - 3, lying=-1))
                    prop = fit(raw, f"{base} prop")
                    # and the dust tick of the landing, over the glitched frame (it jitters with it)
                    dusty = draw(mrg(sag(2), things=[DUST((10, -1, 1), (17, -2, 1))]), "death2d")
                    dd = (dusty != b3).any(-1) & (dusty[..., 3] > 0)
                    f3 = f3.copy()
                    f3[dd] = dusty[dd]
            elif machine:
                # (R&D floor) a machine gives in two poses of its own (`sag`), then its freed frames
                s2, s3 = rows["sag"]
                b2 = draw(s2, "death1")
                b3 = draw(s3, "death2")
                same3 = draw({**s3, "eyes": "dark", "things": []}, "death2b", 0)
                f2 = glitch(b2, 1, seed_of(base, stage, 1), hb)
                f3 = glitch(b3, 2, seed_of(base, stage, 3), hb, same3)
            else:
                # round 2: the printer gives too: the box sinks on its casters and the lid drops open
                b2 = draw({**stiff, "tall": 1, "swell": 0, "lid": 2, "droop": 1}, "death1")
                b3 = draw({**stiff, "tall": -2, "swell": 1, "lid": 4, "droop": 3}, "death2")
                same3 = draw({**stiff, "tall": -2, "swell": 1, "lid": 4, "droop": 3, "eyes": "dark", "things": []}, "death2b", 0)
                f2 = glitch(b2, 1, seed_of(base, stage, 1), hb)
                f3 = glitch(b3, 2, seed_of(base, stage, 3), hb, same3)
            frames = [draw(jolt, "death0"), f2, f3] + [draw(f, f"death{3 + i}") for i, f in enumerate(freed)]
        elif name in rows:
            frames = []
            src = rows[name][:3] if name.startswith(("windup", "attack")) else rows[name]
            if name == "idle" and ch is not None:
                # anim pass round 3: frame 1 is the in-breath of frame 0 (the chest a row up), so the
                # slow 0-1 breath never pumps an arm; frames 2-3 are the type's fidget (its own timer)
                f0 = src[0]
                src = [f0, mrg(f0, drop=f0.get("drop", 0) - 1)] + list(src[2:4])
            for i, f in enumerate(src):
                frames.append(draw(f, f"{name}{i}"))
                if anchors is not None and (name, i) in where:
                    key, phase, hand = where[(name, i)]
                    hx, hy = LAST["grip"] if hand == "grip" else LAST["hands"][hand]
                    anchors.setdefault(key, {})[phase] = [int(hx - CW // 2), int(hy - CH)]
        else:
            frames = []
        for c, f in enumerate(frames):
            sheet[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = f
    if prop is not None:                          # anim pass round 5: the dropped prop, row 11 (`turn`) frame 6
        r, c = PROP_CELL
        sheet[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = prop
    return sheet


# ------------------------------------------------------------------ the aimed objects (drawn by the game at the hand)
AIM_EXTRA = {}


def aim_cell(kind):
    """One 16x16 cell: the thrown thing pointing right (a tapered nose, a coloured tip), its
    grip point at pixel (3, 8)."""
    if kind in AIM_EXTRA:                    # (R&D floor: art/v017/rnd.py draws its own)
        return AIM_EXTRA[kind]()
    a = np.zeros((16, 16, 4), np.uint8)

    def dart(x0, yc, ln, hh, col=PAPER, tip=MAGENTA, line=(164, 170, 190)):
        for i in range(ln):
            h = min(hh, ln - 1 - i)
            a[yc - h:yc + h + 1, x0 + i] = (*col, 255)
            if ln - 1 - i <= hh + 1:
                a[yc - h:yc + h + 1, x0 + i] = (*tip, 255)
        if line and hh >= 2:
            a[yc - 1, x0 + 1:x0 + ln - hh - 3] = (*line, 255)
            a[yc + 1, x0 + 1:x0 + ln - hh - 4] = (*line, 255)
        elif line:
            a[yc, x0 + 1:x0 + ln - hh - 3] = (*line, 255)
    if kind == "card":                       # the Customer's complaint card, folded to a point
        dart(3, 8, 11, 3)
    elif kind == "cards3":                   # three of them, an arrowhead
        dart(2, 3, 8, 1); dart(2, 13, 8, 1); dart(4, 8, 11, 2)
    elif kind == "ticket":                   # the ticket: a magenta slip with an arrow nose and a notched tail
        for y in range(4, 13):
            x1 = 10 + (4 - abs(y - 8))
            a[y, 3:min(x1, 14) + 1] = (*MAGENTA, 255)
        for y in range(5, 12):
            x1 = 9 + (3 - abs(y - 8))
            a[y, 4:min(x1, 12) + 1] = (*PAPER, 255)
        a[7, 5:10] = (255, 150, 196, 255); a[9, 5:9] = (255, 150, 196, 255)
        a[8, 3] = 0; a[8, 4] = (*MAGENTA, 255)
    elif kind == "notes3":                   # three sticky notes, an arrowhead
        dart(2, 3, 8, 1, NOTE_COLS[1][0], NOTE_COLS[1][1], None)
        dart(2, 13, 8, 1, NOTE_COLS[2][0], NOTE_COLS[2][1], None)
        dart(4, 8, 11, 2, NOTE_COLS[0][0], NOTE_COLS[0][1], None)
    elif kind == "sheet":                    # the printer's sheet, folded to a nose
        dart(3, 8, 12, 3)
    elif kind == "memos":                    # a spread of memos, an arrowhead with red tips
        dart(2, 3, 8, 1, tip=(214, 60, 70)); dart(2, 13, 8, 1, tip=(214, 60, 70)); dart(4, 8, 11, 2, tip=(214, 60, 70))
    elif kind == "forms":                    # the three forms: wider, pink-banded
        for (x0, yc, ln) in ((2, 3, 9), (2, 13, 9), (5, 8, 10)):
            dart(x0, yc, ln, 2 if yc == 8 else 1)
            a[yc - (1 if yc != 8 else 2):yc + (2 if yc != 8 else 3), x0] = (255, 150, 196, 255)
    b = outline(np.pad(a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
    return b


def aim_strip(aim):
    cells = [aim_cell(aim[k][1]) if k in aim else np.zeros((16, 16, 4), np.uint8) for k in "ABC"]
    return np.concatenate(cells, axis=1)


# ------------------------------------------------------------------ hearts and pickups
H_RED = ["..##...##..",
         ".####.####.",
         "###########",
         "###########",
         "###########",
         ".#########.",
         "..#######..",
         "...#####...",
         "....###....",
         ".....#....."]
H_BACKUP = ["..##...##..",        # two plug pins
            "..##...##..",
            ".#########.",
            "###########",
            "###########",
            "###########",
            ".#########.",
            "..#######..",
            "...#####...",
            ".....#....."]
H_NINE = ["..##...##..",
          ".####.####.",
          "###########",
          "###########",
          ".#########.",
          "..#######..",
          "...#####...",
          "....###....",
          ".....#....."]
BOLT = [(6, 3), (5, 4), (4, 5), (5, 5), (6, 5), (5, 6), (4, 7)]
CRACK = [(5, 1), (5, 2), (4, 3), (5, 4), (6, 5), (5, 6), (5, 7), (5, 8)]
BANDAGE = [(1, 5), (2, 4), (3, 3), (4, 2), (1, 4), (2, 3), (3, 2)]      # (until round 6) a strip of plaster
STAPLE = [(2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (7, 3), (8, 3), (3, 4), (4, 4), (5, 4), (6, 4), (7, 4),
          (2, 4), (8, 4), (2, 5), (8, 5)]   # round 6-9: a broad staple across the crack, its legs into the heart
HEART_COLS = dict(
    red=dict(fill=(236, 62, 70), rim=(150, 30, 52), hi=(255, 196, 190), lo=(196, 40, 60), dark=(70, 54, 76),
             rim_e=(196, 92, 112)),
    backup=dict(fill=(248, 182, 58), rim=(160, 98, 24), hi=(255, 240, 170), lo=(216, 140, 40), dark=(66, 58, 64),
                rim_e=(176, 120, 44)),
    overworked=dict(fill=(170, 152, 214), rim=(92, 76, 132), hi=(214, 202, 242), lo=(142, 126, 186), dark=(28, 25, 41),
                    rim_e=(150, 138, 188)),
)
BOLT_COL = (255, 255, 246)   # round 9: brighter, with BOLT_SH beside it
BOLT_SH = (150, 84, 20)          # round 4: a dark edge beside the bolt so it reads on the amber
BOLT_HALF = [(3, 3), (2, 4), (3, 4), (2, 5)]
PIN, PIN_HI, PIN_OFF, PIN_BASE = (206, 210, 222), (244, 246, 250), (120, 122, 138), (74, 44, 14)


def mask_of(rows_):
    return np.array([[c == "#" for c in r] for r in rows_])


def heart(kind, fill="full", half=False):
    """One 11x10 HUD heart. Shape carries the meaning: red is a plain round heart, backup has two
    metal plug pins and a bright bolt, overworked is cracked down the middle with its right half
    dropped and a strip of plaster. `half`: a half container, the left half only, closed on its
    straight edge."""
    c = HEART_COLS[kind]
    a = np.zeros((10, 11, 4), np.uint8)
    if kind == "overworked":
        nine = mask_of(H_NINE)
        m = np.zeros((10, 11), bool)
        m[0:9, :5] = nine[:, :5]
        m[1:10, 5:] = nine[:, 5:]
    else:
        m = mask_of(H_RED if kind == "red" else H_BACKUP)
    xs = np.arange(11)[None, :].repeat(10, 0)
    ys = np.arange(10)[:, None].repeat(11, 1)
    if half:
        m &= xs <= 5
    pm_ = np.pad(m, 1)
    inner = m & pm_[2:, 1:-1] & pm_[:-2, 1:-1] & pm_[1:-1, 2:] & pm_[1:-1, :-2]
    lit = np.ones((10, 11), bool) if fill == "full" else (xs <= 4 if fill == "half" else np.zeros((10, 11), bool))
    a[m] = (*c["rim"], 255)
    a[m & ~lit] = (*c["rim_e"], 255)
    a[inner & lit] = (*c["fill"], 255)
    a[inner & ~lit] = (*c["dark"], 255)
    a[inner & lit & (ys >= 6)] = (*c["lo"], 255)
    if half:                                 # a container of its own: a thick, closed straight edge
        edge_col = c["rim"] if fill == "full" else c["rim_e"]
        a[m & (xs >= 4)] = (*edge_col, 255)
    if kind == "backup":
        for (x0, on) in ((2, fill != "empty"), (7, fill == "full")):
            a[0:2, x0:x0 + 2] = (*(PIN if on else PIN_OFF), 255)
            if on:
                a[0, x0] = (*PIN_HI, 255)
            a[2, x0:x0 + 2] = (*PIN_BASE, 255)
        # Round 4: a half backup heart keeps a whole small bolt in its lit lobe (no sliced bolt).
        for (x, y) in (BOLT if fill != "half" else BOLT_HALF):
            if lit[y, x]:
                a[y, x] = (*BOLT_COL, 255)
                if fill != "half" and x + 1 < 11 and lit[y, x + 1] and (x + 1, y) not in BOLT:
                    a[y, x + 1] = (*BOLT_SH, 255)
        if lit[4, 2]:
            a[4, 2] = (*c["hi"], 255)
    elif kind == "overworked":
        # Round 4: the crack is bright where the heart still holds health (it reads at 1x), dark
        # where it is empty.
        # Round 6 (both reviewers): a solid slate-violet heart split by a jagged ink crack and held
        # together by a steel staple across it: "held", not shine and not a bandage.
        for (x, y) in CRACK:
            if m[y, x]:
                a[y, x] = (24, 20, 38, 255) if lit[y, x] else (*c["rim_e"], 255)
        for (x, y) in STAPLE:
            if m[y, x]:
                a[y, x] = (214, 218, 230, 255) if (x, y) != (5, 3) else (244, 246, 250, 255)
        if lit[2, 1]:
            a[2, 1] = (*c["hi"], 255)
    else:
        if lit[2, 2]:
            a[2, 2] = (*c["hi"], 255); a[1, 2] = (*c["hi"], 255); a[2, 1] = (255, 236, 232, 255)
    return a


def hearts_strip():
    order = [("red", "full", False), ("red", "half", False), ("red", "empty", False),
             ("backup", "full", False), ("backup", "half", False),
             ("overworked", "full", False), ("overworked", "half", False), ("overworked", "empty", False),
             ("red", "full", True), ("red", "empty", True), ("overworked", "full", True), ("overworked", "empty", True)]
    return np.concatenate([heart(k, f, h) for k, f, h in order], axis=1)


def backup_break():
    """Three frames of a backup heart used up: it sparks and cracks, splits, and falls apart dark."""
    full, dead = heart("backup", "full"), heart("backup", "empty")
    spark, spark2 = (255, 255, 255, 255), (255, 240, 130, 255)

    def shifted(src, x0, x1, dx, dy):
        out = np.zeros_like(src)
        part = np.zeros_like(src)
        part[:, x0:x1] = src[:, x0:x1]
        ys, xs = np.nonzero(part[..., 3])
        for y, x in zip(ys, xs):
            if 0 <= y + dy < 10 and 0 <= x + dx < 11:
                out[y + dy, x + dx] = part[y, x]
        return out
    f0 = full.copy()
    for (x, y) in ((5, 3), (6, 4), (5, 5), (4, 6), (5, 7), (5, 8)):
        f0[y, x] = (60, 30, 10, 255)
    for (x, y, c) in ((0, 1, spark), (10, 2, spark), (5, 0, spark2), (1, 8, spark2), (9, 8, spark)):
        f0[y, x] = c
    f1 = np.zeros_like(full)
    over(f1, shifted(full, 0, 5, -1, 0)); over(f1, shifted(full, 6, 11, 1, 1))
    for (x, y, c) in ((5, 2, spark), (5, 4, spark2), (4, 6, spark), (6, 7, spark2), (5, 9, spark), (0, 0, spark2), (10, 0, spark)):
        f1[y, x] = c
    f2 = np.zeros_like(full)
    over(f2, shifted(dead, 0, 5, -1, 1)); over(f2, shifted(dead, 6, 11, 1, 2))
    for (x, y, c) in ((5, 1, spark2), (4, 4, spark), (6, 5, spark2)):
        f2[y, x] = c
    return np.concatenate([f0, f1, f2], axis=1)


def pickup(kind):
    """A heart pickup for the dark floor: the HUD heart, a 1 px ink outline, a 1 px light rim."""
    a = np.pad(heart(kind), ((2, 2), (2, 2), (0, 0)))
    a = outline(a)
    rim = (255, 226, 220) if kind == "red" else (255, 246, 190)
    return outline(a, rim, eight=True)


# ------------------------------------------------------------------ check.png
BAR_COLS = [(120, 200, 255), (120, 230, 140), (255, 232, 84), (255, 120, 90), (230, 230, 240), (154, 107, 255),
            (255, 150, 220), (255, 190, 60), (220, 80, 60), (200, 160, 40), (160, 50, 40), (90, 220, 220), (255, 255, 255)]


def on_bg(sprite, col, scale=1, padx=0, pady=0):
    h, w_ = sprite.shape[:2]
    im = Image.new("RGBA", (w_ + 2 * padx, h + 2 * pady), (*col, 255))
    im.alpha_composite(Image.fromarray(sprite), (padx, pady))
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    return im


def grey(im):
    return im.convert("L").convert("RGBA")


def sheet_panel(sheet, cell, scale=2):
    """A sheet on the floor colour, the cells in a faint checker, a coloured bar per row."""
    CW, CH = cell
    rows_, cols = sheet.shape[0] // CH, sheet.shape[1] // CW
    bar = 5
    im = Image.new("RGBA", (bar + cols * CW, rows_ * CH), (*FLOOR, 255))
    alt = tuple(min(255, c + 7) for c in FLOOR)
    for r in range(rows_):
        for c in range(cols):
            if (r + c) % 2:
                im.paste((*alt, 255), (bar + c * CW, r * CH, bar + (c + 1) * CW, (r + 1) * CH))
        im.paste((*BAR_COLS[r], 255), (0, r * CH + 2, bar - 2, (r + 1) * CH - 2))
    im.alpha_composite(Image.fromarray(sheet), (bar, 0))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def make_check(sheets, hearts, brk, pick_heart, pick_backup, anchors, aims):
    gap = 16
    # --- top band: hearts, pickups
    band = []
    hud = on_bg(np.concatenate([hearts, np.zeros((10, 6, 4), np.uint8), brk], axis=1), INK, 1, 6, 5)
    band.append(hud); band.append(grey(hud))
    spaced = np.zeros((10, 13 * 15, 4), np.uint8)              # as the HUD lays them out: a gap between
    for i in range(12):
        over(spaced, hearts[:, i * 11:(i + 1) * 11], i * 13, 0)
    for i in range(3):
        over(spaced, brk[:, i * 11:(i + 1) * 11], (12 + i) * 13, 0)
    hud4 = on_bg(spaced, INK, 4, 3, 3)
    band.append(hud4); band.append(grey(hud4))
    pk = np.zeros((16, 40, 4), np.uint8)
    over(pk, pick_heart, 2, 1); over(pk, pick_backup, 22, 1)
    band.append(on_bg(pk, FLOOR, 1, 4, 4)); band.append(on_bg(pk, FLOOR, 4, 2, 2))
    # --- the held tells next to idle, the aimed object put in the hand as the game does (pointing right)
    tells = []
    for (base, cell, nrows, stages, ch, fn) in CHECK_TYPES:
        CW, CH = cell
        sh = sheets[(base, 0)]
        fr = lambda r, c: sh[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW].copy()
        cells = [fr(0, 0)]
        for key, r in (("A", 2), ("B", 7), ("C", 9)):
            if r >= nrows or not fr(r, 2)[..., 3].any():
                continue
            f = np.pad(fr(r, 2), ((0, 0), (0, 10), (0, 0)))
            if key in anchors.get(base, {}):
                ax, ay = anchors[base][key]["tell"]
                over(f, aims[base][:, "ABC".index(key) * 16:"ABC".index(key) * 16 + 16], CW // 2 + ax - 3, CH + ay - 8)
            cells.append(f)
        tells.append(np.concatenate(cells, axis=1))
    th = max(t.shape[0] for t in tells)
    strip = np.zeros((th, sum(t.shape[1] + 6 for t in tells), 4), np.uint8)
    x = 0
    for t in tells:
        over(strip, t, x, th - t.shape[0])
        x += t.shape[1] + 6
    t1 = on_bg(strip, FLOOR, 1, 4, 4)
    t2 = on_bg(strip, FLOOR, 2, 4, 4)
    # --- every base sheet at 1x, side by side: what the player really sees
    ov_h = max(sheets[(b, 0)].shape[0] for (b, *_r) in CHECK_TYPES)
    ov = np.zeros((ov_h, sum(sheets[(b, 0)].shape[1] + 8 for (b, *_r) in CHECK_TYPES), 4), np.uint8)
    x = 0
    for (b, *_r) in CHECK_TYPES:
        over(ov, sheets[(b, 0)], x, 0)
        x += sheets[(b, 0)].shape[1] + 8
    ov1 = on_bg(ov, FLOOR, 1, 4, 4)
    # --- the sheets at 2x: a column per type, a row per stage
    cols = []
    for (base, cell, nrows, stages, ch, fn) in CHECK_TYPES:
        cols.append([sheet_panel(sheets[(base, st)], cell) for st in stages])
    nrow = max(len(c) for c in cols)
    row_h = [max((c[i].height for c in cols if i < len(c)), default=0) for i in range(nrow)]
    col_w = [c[0].width for c in cols]
    W = gap + sum(wd + gap for wd in col_w)
    band_h = max(i.height for i in band)
    top_h = gap + band_h + gap + t1.height + gap + t2.height + gap + t2.height + gap + ov1.height + gap
    Hh = top_h + sum(h + gap for h in row_h)
    out = Image.new("RGBA", (max(W, t2.width + 2 * gap, ov1.width * 2 + 3 * gap), Hh), (14, 16, 26, 255))
    x = gap
    for im in band:
        out.alpha_composite(im, (x, gap))
        x += im.width + gap
    y = gap + band_h + gap
    out.alpha_composite(t1, (gap, y)); out.alpha_composite(grey(t1), (gap + t1.width + gap, y))
    y += t1.height + gap
    out.alpha_composite(t2, (gap, y))
    y += t2.height + gap
    out.alpha_composite(grey(t2), (gap, y))
    y += t2.height + gap
    out.alpha_composite(ov1, (gap, y)); out.alpha_composite(grey(ov1), (gap + ov1.width + gap, y))
    x = gap
    for c, wd in zip(cols, col_w):
        y = top_h
        for i, im in enumerate(c):
            out.alpha_composite(im, (x, y))
            y += row_h[i] + gap
        x += wd + gap
    return out


# ------------------------------------------------------------------ main
def save(arr, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr, "RGBA").save(path, optimize=True)
    return path


def main():
    # `--only a,b`: render just these sheet bases (anchors.json is merged, hearts and check.png are left alone)
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    written = []
    sheets, anchors, aims = {}, {}, {}
    if only:
        anchors = json.loads((HERE / "anchors.json").read_text())
    for (base, cell, nrows, stages, ch, fn) in TYPES:
        if only and base not in only:
            continue
        set_cell(*cell)
        rows = fn()
        own = {}
        for st in stages:
            sh = make_sheet(base, cell, nrows, st, ch, rows, own if st == 0 else None)
            if getattr(ch, "post", None):               # (R&D floor: a type's own finishing pass, art/v017/rnd.py)
                sh = ch.post(sh, st, cell)
            sheets[(base, st)] = sh
            name = base + (f"-c{st}" if st else "")
            written.append(save(sh, THEME / "anim" / f"{name}.png"))
            if rows["aim"]:
                strip = aim_strip(rows["aim"])
                aims[base] = strip
                anchors[name] = own
                written.append(save(strip, THEME / "anim" / f"{name}-aim.png"))
    (HERE / "anchors.json").write_text(json.dumps(anchors, indent=1, sort_keys=True) + "\n")
    written.append(HERE / "anchors.json")
    if only:
        for wn in WARN:
            print("  !", wn)
        for pth in written:
            print(pth.relative_to(REPO))
        return
    hearts = hearts_strip()
    written.append(save(hearts, THEME / "hud" / "hearts.png"))
    brk = backup_break()
    written.append(save(brk, THEME / "hud" / "backup-break.png"))
    pu, pb = pickup("red"), pickup("backup")
    written.append(save(pu, THEME / "props" / "uptime.png"))
    written.append(save(pb, THEME / "props" / "firewall.png"))
    chk = make_check(sheets, hearts, brk, pu, pb, anchors, aims)
    chk.save(HERE / "check.png", optimize=True)
    written.append(HERE / "check.png")
    for wn in WARN:
        print("  !", wn)
    for pth in written:
        if pth.suffix == ".png":
            im = Image.open(pth)
            print(f"{pth.relative_to(REPO)}  {im.width}x{im.height}")
        else:
            print(pth.relative_to(REPO))


sys.modules.setdefault("build", sys.modules[__name__])      # (so rnd.py can import this module by name)
import rnd as _rnd  # noqa: E402  (the R&D floor's five types: art/v017/rnd.py adds them to TYPES)
_rnd.register(sys.modules[__name__])

if __name__ == "__main__":
    main()
