#!/usr/bin/env python3
"""v0.17 style pass (art/v017/CONTRACT.md section 3): style A on a dark floor.

Reads every ORIGINAL from git commit REV (`git show REV:<path>`) and writes the processed file in
place, so a second run gives the same bytes. No random draws.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/style_pass.py

What it does:
  characters/ and wear/   saturation +30 % (hue kept), the 1 px ink outline closed per frame
  room furniture, props   a little greyer, cooler and a touch darker, the outline closed
  room bases              the walkable floor dark and calm, the walls a step lighter than it
  doors, front walls      the walls' tone
  theme.json palette      `slate` and `wall` (the inner wall blocks), nothing else
  art/v017/style-check.png  before / after at 2x, and both in greyscale at 1x

Provenance: art/v017/README.md, section "Style pass".
"""
from __future__ import annotations

import io
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
REV = "d1c6d72"
TH = "themes/b_helpdesk/"
HERE = Path(__file__).resolve().parent

INK = (0x14, 0x12, 0x1C)
# The line of furniture nobody can use (desks, cabinets, plants, floating clutter): a dark slate,
# so true ink stays with the fighters, the pickups and what the player can use or break.
SLATE_LINE = (0x22, 0x25, 0x34)
USABLE_ROOM = {"cooler.png"}                         # read with the action button (room_view.gd)
DETAIL_STEP = 0.010       # a floor detail (worn path, rug) differs this much in luma
FLOOR_LIFT_MAX = 0.032    # pools and details together never lift the floor's tone by more
LOOK_KIND = {"": "carpet", "open": "carpet", "hr": "carpet", "marketing": "carpet", "board": "carpet",
             "upper": "carpet", "service": "tech", "server": "tech", "strato": "tech", "orbit": "tech",
             "roof": "tech", "cloud": "space", "deep": "space", "conclave": "space"}
W, H = 480, 270
# The room shell's geometry (art/departments/build.py; game/room_view.gd draws the base at 0,0 and
# core/room_layout.gd INNER is the same rectangle in Core units, twice the size).
HUD = 18
WALL_BOTTOM = 56
SIDE = 12
SLANT = 8
FLOOR_BOTTOM = 264
LIGHTS_X = (120, 360)

CHAR_SAT = 1.30
DARK_LIFT = 0.055         # added to a character's darkest tones, fading out towards the light ones
PROP_SAT = 0.60
PROP_GAIN = 0.68
PROP_KNEE = 0.30          # furniture luma above this keeps PROP_SLOPE of its rise: nothing in the
PROP_SLOPE = 0.30         # room is brighter than a colleague's face, also in greyscale (round 6: the
                          # desk tops were the brightest shapes on the dark floor; knee 0.36 -> 0.30,
                          # slope 0.40 -> 0.30)
WALL_SAT = 0.85
WALL_KNEE = 0.22
WALL_SLOPE = 0.40
FLOOR_L = 0.140          # the floor's luma (0-1, Rec. 709 on the stored values)
FLOOR_L_MIN = 0.085      # a look that was darker than FLOOR_L already keeps its own level, not below this
FLOOR_SAT = 0.85
FLOOR_SAT_MAX = 0.40
TILE_STEP = 0.030        # a lighter / darker tile differs this much from the base tone
SEAM = 0.80              # tile seams
LINE = 0.66              # cables, grid lines
SPECK = 1.40             # stars, the dashed line, the ring
POOL_STEP = 0.016        # one band of a light pool lifts the floor's luma by this
# Never written here: the other v0.17 script (build.py) draws them.
# A look whose floor leaves its old family: (hue 0-1, saturation). The open-plan floor's olive
# brown read warm and lighter than it measured; it is a cool grey-teal now.
FLOOR_FAMILY = {"open": (0.53, 0.22)}
SKIP = {TH + "props/uptime.png", TH + "props/firewall.png"}

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=float) / 16.0


# ---------------------------------------------------------------------------------------------
# git, files

def git_bytes(path: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{REV}:{path}"], check=True,
                          capture_output=True).stdout


def git_ls(prefix: str) -> list[str]:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", REV, prefix],
                         check=True, capture_output=True, text=True).stdout
    return sorted(p for p in out.splitlines() if p.endswith(".png"))


def load(path: str) -> np.ndarray:
    """The original at REV as float RGBA 0-1."""
    im = Image.open(io.BytesIO(git_bytes(path))).convert("RGBA")
    return np.asarray(im).astype(np.float64) / 255.0


def to_image(a: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(np.rint(a * 255.0), 0, 255).astype(np.uint8), "RGBA")


def save(path: str, a: np.ndarray) -> None:
    to_image(a).save(ROOT / path, format="PNG")


# ---------------------------------------------------------------------------------------------
# colour

def luma(rgb: np.ndarray) -> np.ndarray:
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def saturate(rgb: np.ndarray, k: float) -> np.ndarray:
    """Chroma times k round the pixel's own luma; where a channel would clip, k is lowered for
    that pixel, so the hue never shifts."""
    l = luma(rgb)[..., None]
    d = rgb - l
    if k > 1.0:
        with np.errstate(divide="ignore", invalid="ignore"):
            up = np.where(d > 1e-9, (1.0 - l) / d, np.inf)
            down = np.where(d < -1e-9, (0.0 - l) / d, np.inf)
        kmax = np.minimum(up, down).min(axis=-1, keepdims=True)
        kk = np.minimum(k, np.maximum(kmax, 1.0))
    else:
        kk = k
    return np.clip(l + d * kk, 0.0, 1.0)


def cool(rgb: np.ndarray, amount: float = 0.03) -> np.ndarray:
    out = rgb.copy()
    out[..., 0] *= 1.0 - amount
    out[..., 2] = np.minimum(1.0, out[..., 2] * (1.0 + amount))
    return out


def is_ink(a: np.ndarray) -> np.ndarray:
    b = np.rint(a[..., :3] * 255.0).astype(int)
    return (b[..., 0] == INK[0]) & (b[..., 1] == INK[1]) & (b[..., 2] == INK[2])


def teal(a: np.ndarray) -> np.ndarray:
    """The possessed pixels the game lights with a glow (game/main.gd _glow_texture), on the
    stored 8-bit values."""
    b = np.rint(a * 255.0) / 255.0
    r, g, bl = b[..., 0], b[..., 1], b[..., 2]
    return (b[..., 3] >= 0.5) & (g > 0.59) & (bl > 0.51) & (r < 0.59) & (g - r > 0.23)


def hsv_base(h: np.ndarray, s: np.ndarray) -> np.ndarray:
    """RGB of hue h (0-1), saturation s at value 1."""
    i = np.floor(h * 6.0)
    f = h * 6.0 - i
    p, q, t = 1.0 - s, 1.0 - s * f, 1.0 - s * (1.0 - f)
    i = i.astype(int) % 6
    one = np.ones_like(h)
    r = np.choose(i, [one, q, p, p, t, one])
    g = np.choose(i, [t, one, one, q, p, p])
    b = np.choose(i, [p, p, t, one, one, q])
    return np.stack([r, g, b], axis=-1)


def hue_sat(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mx = rgb.max(axis=-1)
    mn = rgb.min(axis=-1)
    c = mx - mn
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        h = np.where(mx == r, ((g - b) / c) % 6.0, np.where(mx == g, (b - r) / c + 2.0, (r - g) / c + 4.0))
        h = np.where(c < 1e-9, 0.0, h) / 6.0
        s = np.where(mx < 1e-9, 0.0, c / mx)
    return h % 1.0, s


def at_luma(h: np.ndarray, s: np.ndarray, l: np.ndarray) -> np.ndarray:
    """The colour of hue h and saturation s whose luma is l."""
    base = hsv_base(h, s)
    v = np.clip(l / np.maximum(luma(base), 1e-6), 0.0, 1.0)
    return base * v[..., None]


def _kernel(n: int, sigma: float) -> np.ndarray:
    """An n x n matrix that blurs a vector of n values (gaussian, the edges mirrored)."""
    r = int(np.ceil(sigma * 3.0))
    taps = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    taps /= taps.sum()
    k = np.zeros((n, n))
    for i in range(n):
        for t, wgt in zip(range(-r, r + 1), taps):
            j = i + t
            while j < 0 or j >= n:
                j = -j - 1 if j < 0 else 2 * n - 1 - j
            k[i, j] += wgt
    return k


def blur(a: np.ndarray, sigma: float) -> np.ndarray:
    return _kernel(a.shape[0], sigma) @ a @ _kernel(a.shape[1], sigma).T


def median(a: np.ndarray, size: int, lo: float, hi: float) -> np.ndarray:
    q = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    im = Image.fromarray(np.rint(q * 255.0).astype(np.uint8), "L").filter(ImageFilter.MedianFilter(size))
    return np.asarray(im).astype(np.float64) / 255.0 * (hi - lo) + lo


# ---------------------------------------------------------------------------------------------
# the outline

def neighbours4(m: np.ndarray) -> np.ndarray:
    """True where a 4-neighbour inside the array is True."""
    p = np.pad(m, 1)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def close_outline(a: np.ndarray, frames: int = 1, keep_clear: np.ndarray | None = None,
                  colour: tuple[int, int, int] = INK) -> np.ndarray:
    """A closed 1 px ink outline per frame. Most of the sprite's own edge is ink already (the
    strips were drawn with it): only where an opaque, not-dark pixel touches a transparent one,
    that transparent pixel becomes ink. Never across a frame border, and a silhouette that touches
    its cell's edge gets nothing on that side. Soft pixels (shadows, auras: alpha under 250) are
    not a silhouette and are left alone; `keep_clear` marks pixels that must stay as they are
    (the body a wearable lies on)."""
    out = a.copy()
    fw = a.shape[1] // frames
    for f in range(frames):
        cell = a[:, f * fw:(f + 1) * fw]
        solid = cell[..., 3] >= 250.0 / 255.0
        light = solid & (luma(cell[..., :3]) >= 0.16) & ~teal(cell)
        empty = cell[..., 3] < 0.5
        ring = empty & neighbours4(light)
        if keep_clear is not None:
            ring &= ~keep_clear[:, f * fw:(f + 1) * fw]
        o = out[:, f * fw:(f + 1) * fw]
        o[ring, 0], o[ring, 1], o[ring, 2], o[ring, 3] = colour[0] / 255.0, colour[1] / 255.0, colour[2] / 255.0, 1.0
    return out


# ---------------------------------------------------------------------------------------------
# characters and wearables

def character(a: np.ndarray, frames: int, keep_clear: np.ndarray | None = None) -> np.ndarray:
    out = a.copy()
    # Dark clothes a step up from the floor and from their own ink (no dark on dark).
    l = luma(a[..., :3])[..., None]
    lifted = np.clip(a[..., :3] + DARK_LIFT * (1.0 - l) ** 3, 0.0, 1.0)
    out[..., :3] = saturate(lifted, CHAR_SAT)
    # The glow rule: a pixel is possessed teal after the pass exactly when it was before.
    flip = teal(out) != teal(a)
    out[flip] = a[flip]
    ink = is_ink(a)
    out[ink] = a[ink]
    return close_outline(out, frames, keep_clear)


def frame_counts() -> dict[str, int]:
    """Frames per strip, from where the game reads them."""
    theme = json.loads(git_bytes(TH + "theme.json"))
    enemies = json.loads(git_bytes(TH + "enemies.json"))
    main = git_bytes("game/main.gd").decode()
    idle = int(re.search(r"const IDLE_FRAMES := (\d+)", main).group(1))
    walk = int(theme["player"]["frames"])
    counts: dict[str, int] = {}
    for d in enemies["enemies"]:
        n = int(d.get("frames", 1))
        counts[d["sprite"]] = n
        for rel in d.get("variants", {}).values():
            counts[rel] = n
        if "phase_sprite" in d:
            counts[d["phase_sprite"]["sprite"]] = n
    for path in git_ls(TH + "characters/"):
        rel = path[len(TH):]
        name = Path(rel).name
        if rel in counts:
            continue
        if name.startswith("speler"):
            counts[rel] = idle if name.endswith("-idle.png") else walk
        elif rel.startswith("characters/senior/"):
            counts[rel] = walk                      # worn instead of the walk strip
        elif name.endswith("-yell.png"):
            counts[rel] = 1                         # a pose frame (game/enemy_pose.gd FRAME_POSES)
        elif name.startswith("npc-"):
            w, h = Image.open(io.BytesIO(git_bytes(path))).size
            counts[rel] = 4 if w >= h * 2 else 1    # game/object_layer.gd
        else:
            counts[rel] = 4                         # familiars (main.gd: fs.hframes = 4) and the Greats
    for path in git_ls(TH + "wear/"):
        counts[path[len(TH):]] = walk               # main.gd: w.hframes = _player.hframes
    return counts


def body_masks(theme: dict) -> dict[str, np.ndarray]:
    """Per character id the walk strip's silhouette, and under "" the four together: where a
    wearable lies on the body it gets no ink (the ink would cut the figure)."""
    masks = {}
    for c in theme["characters"]["list"]:
        masks[c["id"]] = load(TH + c["sprite"])[..., 3] >= 0.5
    union = np.zeros_like(next(iter(masks.values())))
    for m in masks.values():
        union |= m
    masks[""] = union
    return masks


def body_under(wear: np.ndarray, body: np.ndarray, frames: int, below: int) -> np.ndarray:
    """`body` (a walk strip's silhouette) on the wearable strip's grid: bottom-centred per frame
    (main.gd _align_wear), the wearable `below` rows lower."""
    out = np.zeros(wear.shape[:2], dtype=bool)
    fw = wear.shape[1] // frames
    bw = body.shape[1] // frames
    bh = body.shape[0]
    for f in range(frames):
        cell = body[:, f * bw:(f + 1) * bw]
        x0 = f * fw + (fw - bw) // 2
        y0 = wear.shape[0] - below - bh
        ys, xs = np.nonzero(cell)
        ys, xs = ys + y0, xs + x0
        ok = (ys >= 0) & (ys < wear.shape[0]) & (xs >= f * fw) & (xs < (f + 1) * fw)
        out[ys[ok], xs[ok]] = True
    return out


def pass_characters(counts: dict[str, int]) -> int:
    n = 0
    for path in git_ls(TH + "characters/"):
        if Path(path).name.startswith("preview-"):
            continue                                # contact sheets of older art passes, not game sprites
        if Path(path).name.startswith("speler") or "/senior/" in path:
            continue                                # round 4: the players are drawn in style A (players.py)
        save(path, character(load(path), counts[path[len(TH):]]))
        n += 1
    return n


def pass_wear(counts: dict[str, int]) -> int:
    theme = json.loads(git_bytes(TH + "theme.json"))
    masks = body_masks(theme)
    behind = {theme["wear"][k] for k in theme.get("wear_behind", []) if k in theme["wear"]}
    below = {theme["wear"][k]: int(v) for k, v in theme.get("wear_below", {}).items() if k in theme["wear"]}
    owner = {}
    for variants in theme.get("wear_variants", {}).values():
        for cid, rel in variants.items():
            owner[rel] = cid
    for rel, looks in theme.get("blink", {}).items():   # the blink / wide looks of a wearable
        if not isinstance(looks, dict):
            continue
        for other in looks.values():
            if rel in behind:
                behind.add(other)
            if rel in below:
                below[other] = below[rel]
    # The mutations (m-*.png) are muted on purpose (tests/unit/test_v15f.gd): left as they are.
    muted = {theme["wear"][k] for k in theme["wear"] if k.startswith("m_")}
    n = 0
    for path in git_ls(TH + "wear/"):
        rel = path[len(TH):]
        if rel in muted:
            continue
        a = load(path)
        frames = counts[rel]
        keep = None
        if rel not in behind:                       # behind the body, the body covers the ink anyway
            keep = body_under(a, masks[owner.get(rel, "")], frames, below.get(rel, 0))
        save(path, character(a, frames, keep))
        n += 1
    return n


# ---------------------------------------------------------------------------------------------
# furniture, props, walls

def furniture(a: np.ndarray, outline: bool = True, slate: bool = False) -> np.ndarray:
    out = a.copy()
    c = cool(saturate(a[..., :3], PROP_SAT)) * PROP_GAIN
    l = luma(c)
    target = np.where(l > PROP_KNEE, PROP_KNEE + (l - PROP_KNEE) * PROP_SLOPE, l)
    out[..., :3] = c * (target / np.maximum(l, 1e-6))[..., None]
    ink = is_ink(a)
    out[ink] = a[ink]
    if slate:
        for k in range(3):
            out[..., k][ink] = SLATE_LINE[k] / 255.0
    return close_outline(out, colour=SLATE_LINE if slate else INK) if outline else out


def wall_tone(rgb: np.ndarray) -> np.ndarray:
    """Greyer, a little cooler, and the bright end pulled down (a white wall would outshine the
    colleagues on a dark floor): luma above WALL_KNEE keeps WALL_SLOPE of its rise."""
    c = cool(saturate(rgb, WALL_SAT), 0.02)
    l = luma(c)
    target = np.where(l > WALL_KNEE, WALL_KNEE + (l - WALL_KNEE) * WALL_SLOPE, l)
    out = c * (target / np.maximum(l, 1e-6))[..., None]
    dark = luma(rgb) < 0.06                         # the outer black and the ink stay exact
    out[dark] = rgb[dark]
    return np.clip(out, 0.0, 1.0)


def wall_sprite(a: np.ndarray) -> np.ndarray:
    out = a.copy()
    out[..., :3] = wall_tone(a[..., :3])
    return out


def side_wall_width(y: int) -> int:
    return SIDE + round(SLANT * (FLOOR_BOTTOM - y) / (FLOOR_BOTTOM - HUD))


def floor_mask() -> np.ndarray:
    m = np.zeros((H, W), dtype=bool)
    for y in range(WALL_BOTTOM + 1, FLOOR_BOTTOM):  # row WALL_BOTTOM is the skirting's line
        wy = side_wall_width(y)
        m[y, wy + 1:W - wy - 1] = True
    return m


def box_mean(a: np.ndarray, r: int) -> np.ndarray:
    """Mean over a (2r+1) square window, zero outside the array."""
    p = np.pad(a.astype(float), r)
    c = np.cumsum(np.cumsum(p, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    n = 2 * r + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / float(n * n)


def lamp_mask(rgb: np.ndarray) -> np.ndarray:
    """The ceiling panels' bright glass stays a lamp (the brightest pixels of each panel's box,
    not the lit wall round it)."""
    l = luma(rgb)
    m = np.zeros((H, W), dtype=bool)
    for x in LIGHTS_X:
        box = l[HUD:38, x - 30:x + 31]
        glass = (box > 0.55) & (box >= np.percentile(box, 96) - 0.10)
        core = box_mean(glass, 1) > 6.5 / 9.0        # solid glass, not the dithered glow round it
        m[HUD:38, x - 30:x + 31] = glass & (box_mean(core, 1) > 0.0)
    return m


def pools() -> np.ndarray:
    """Band index 0-2 of the light pools: one soft, low pool on the floor under each ceiling
    panel, two bands with a dithered seam (as game/light_view.gd bands its light)."""
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    level = np.zeros((H, W))
    for x in LIGHTS_X:
        d = ((xs - x) / 78.0) ** 2 + ((ys - 150.0) / 40.0) ** 2
        level = np.maximum(level, np.clip(1.0 - d, 0.0, 1.0))
    bay = BAYER[ys.astype(int) & 3, xs.astype(int) & 3]
    band = np.zeros((H, W), dtype=int)
    for k, edge in enumerate((0.08, 0.52)):
        band = np.where(level > edge + (bay - 0.5) * 0.10, k + 1, band)
    return band


def fit_checker(d: np.ndarray, m: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """The old floor's checker, found as a model (tile size and offset), so the new floor's tiles
    and seams are drawn clean instead of traced from a dithered picture. d: luma over its local
    mean, minus 1. Returns (sign per pixel: +1 / -1, seam mask) or None when the floor has no
    checker."""
    dm = np.where(m, d, 0.0)
    norm = np.abs(dm).sum()
    if norm < 1e-6:
        return None
    best = (0.0, 0, 0, 0)
    xs = np.arange(W)
    ys = np.arange(H)
    for p in range(10, 41):
        sx = np.array([np.where(((xs - o) // p) % 2 == 0, 1.0, -1.0) for o in range(2 * p)])
        sy = np.array([np.where(((ys - o) // p) % 2 == 0, 1.0, -1.0) for o in range(p)])
        score = sy @ dm @ sx.T
        k = np.unravel_index(np.argmax(score), score.shape)
        if score[k] > best[0] * 1.02:                # a bigger tile must fit clearly better
            best = (float(score[k]), p, int(k[1]), int(k[0]))
    if best[0] / norm < 0.55:
        return None
    _, p, ox, oy = best
    sign = np.outer(np.where(((ys - oy) // p) % 2 == 0, 1.0, -1.0), np.where(((xs - ox) // p) % 2 == 0, 1.0, -1.0))
    seam = np.zeros((H, W), dtype=bool)
    seam[:, (xs - ox) % p == 0] = True
    seam[(ys - oy) % p == 0, :] = True
    return sign, seam


def drawn(mask: np.ndarray, least: int) -> np.ndarray:
    """The pixels of `mask` that belong to a drawing (a cable, a grid line, a dash, a ring) and
    not to a dither pattern: pixels standing in a dither's checker (diagonal neighbours only, three
    or more) go first, then every 8-connected group smaller than `least`."""
    p = np.pad(mask, 1)
    straight = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    diagonal = p[:-2, :-2].astype(int) + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]
    keep = mask & ~(~straight & (diagonal >= 3))
    out = np.zeros_like(keep)
    seen = np.zeros_like(keep)
    hh, ww = keep.shape
    for y0, x0 in zip(*np.nonzero(keep)):
        if seen[y0, x0]:
            continue
        group = [(y0, x0)]
        seen[y0, x0] = True
        k = 0
        while k < len(group):
            y, x = group[k]
            k += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < hh and 0 <= nx < ww and keep[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        group.append((ny, nx))
        if len(group) >= least:
            for y, x in group:
                out[y, x] = True
    return out


def floor_details(tone: np.ndarray, base_l: float, look: str, variant: int) -> np.ndarray:
    """Two or three quiet things on the floor, per look and per base variant: a worn path between
    the four doors (a touch lighter, a ragged dithered edge), cable covers from the back or a
    side wall to a floor box, and on a carpet a rug (a border line, the field a touch darker).
    Nothing lifts the floor's tone by more than FLOOR_LIFT_MAX in all; the dark lines are darker
    than the floor, never lighter."""
    kind = LOOK_KIND.get(look, "carpet")
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    bay = BAYER[ys.astype(int) & 3, xs.astype(int) & 3]
    out = tone.copy()
    cy, cx = 160.0, 240.0                                # the side doors' and the top door's line
    # The worn path: a cross from door to door.
    wob_h = 8.0 + 1.6 * np.sin(xs * 0.11 + variant * 2.1) + 1.2 * np.sin(xs * 0.037 + 1.0)
    wob_v = 10.0 + 1.6 * np.sin(ys * 0.13 + variant * 1.3) + 1.2 * np.sin(ys * 0.041 + 2.0)
    level = np.maximum((wob_h - np.abs(ys - cy)) / 3.0, (wob_v - np.abs(xs - cx)) / 3.0)
    path = np.clip(level, 0.0, 1.0) > bay
    rug = np.zeros((H, W), dtype=bool)
    if kind == "carpet" and variant != 2:
        x0, y0, x1, y1 = ((150, 128, 330, 206), (60, 176, 196, 240))[variant]
        rug = (xs >= x0) & (xs <= x1) & (ys >= y0) & (ys <= y1)
        border = rug & ((xs == x0) | (xs == x1) | (ys == y0) | (ys == y1))
        inner = rug & ((xs == x0 + 3) | (xs == x1 - 3) | (ys == y0 + 3) | (ys == y1 - 3)) \
            & (xs >= x0 + 3) & (xs <= x1 - 3) & (ys >= y0 + 3) & (ys <= y1 - 3)
        out = np.where(rug, out - DETAIL_STEP * 0.6, out)
        out = np.where(border, base_l * 0.74, out)
        out = np.where(inner, out + DETAIL_STEP * 1.6, out)
    if kind != "space" or variant == 0:
        out = np.where(path & ~rug, out + DETAIL_STEP, out)
    out = np.minimum(out, base_l * (1.0 + TILE_STEP) + FLOOR_LIFT_MAX)
    # Cable covers: (x, y, length, vertical).
    runs = {0: [(150, WALL_BOTTOM + 3, 54, True)], 1: [(332, WALL_BOTTOM + 3, 70, True)],
            2: [(96, WALL_BOTTOM + 3, 44, True), (400, 214, 54, False)]}[variant]
    if kind == "tech":
        runs = runs + [((380, WALL_BOTTOM + 3, 40, True), (120, WALL_BOTTOM + 3, 62, True), (300, WALL_BOTTOM + 3, 36, True))[variant]]
    xi, yi = xs.astype(int), ys.astype(int)
    for x, y, n, vertical in runs:
        along, across = (yi - y, xi - x) if vertical else (xi - x, yi - y)
        on = (along >= 0) & (along < n)
        out = np.where(on & (across == -1), base_l * 1.16, out)
        out = np.where(on & ((across == 0) | (across == 1)), base_l * 0.72, out)
        out = np.where(on & (across >= 0) & (across <= 1) & (along % 9 == 8), base_l * 0.58, out)
        ex, ey = (x, y + n) if vertical else (x + n, y)
        box = (np.abs(xi - ex - (0 if not vertical else 0)) <= 3) & (np.abs(yi - ey) <= 3)
        rim = box & ((np.abs(xi - ex) == 3) | (np.abs(yi - ey) == 3))
        out = np.where(box, base_l * 0.84, out)
        out = np.where(rim, base_l * 0.60, out)
        out = np.where((xi == ex) & (yi == ey), base_l * 1.20, out)
    return out


def dark_floor(rgb: np.ndarray, m: np.ndarray, family: tuple[float, float] | None = None,
               look: str = "", variant: int = 0) -> tuple[np.ndarray, float, float]:
    """The floor of one room base, dark and calm, in the look's own colour family: one flat tone,
    the old checker as faint tiles with a 1 px seam, the old lines (cables, grid lines) a step
    darker and its specks (carpet grain, stars, the dashed line, the ring) a step lighter in
    their own hue, and a low pool of light under each ceiling panel. The old dither, the baked
    shade and the tile contrast are gone. Returns the new RGB and the floor's mean luma before
    and after."""
    l = luma(rgb)
    mf = m.astype(float)
    big = blur(l * mf, 26.0) / np.maximum(blur(mf, 26.0), 1e-6)       # the old baked light and shade
    small = blur(l * mf, 1.3) / np.maximum(blur(mf, 1.3), 1e-6)       # without the 1 px dither
    fine = l / np.maximum(small, 1e-6)                               # lines and specks
    h, s = hue_sat(rgb)
    fam = np.median(rgb[m], axis=0)                                  # the family: the floor's median colour
    fh, fs = hue_sat(fam[None, :])
    fh, fs = float(fh[0]), min(float(fs[0]) * FLOOR_SAT, FLOOR_SAT_MAX)
    if family is not None:
        fh, fs = family
    before = float(l[m].mean())
    base_l = max(min(FLOOR_L, before), FLOOR_L_MIN)
    tone = np.full((H, W), base_l)
    tiles = fit_checker(small / np.maximum(big, 1e-6) - 1.0, m)
    if tiles is not None:
        tone = np.where(tiles[1], base_l * SEAM, base_l * (1.0 + TILE_STEP * tiles[0]))
    tone = floor_details(tone + POOL_STEP * pools(), base_l, look, variant)
    # The wall's foot and the side walls throw a little shade.
    ys = np.arange(H)[:, None] * np.ones((1, W))
    tone = np.where(ys <= WALL_BOTTOM + 2, tone * 0.78, tone)
    edge = m & ~(np.roll(m, 1, axis=1) & np.roll(m, -1, axis=1) & np.roll(m, 2, axis=1) & np.roll(m, -2, axis=1))
    tone = np.where(edge, tone * 0.86, tone)
    # Lines and specks, but not the old dither.
    line = drawn((fine < 0.80) & m, 14)
    speck_all = (fine > 1.30) & m
    lonely = box_mean(((fine < 0.80) | (fine > 1.30)) & m, 4) < 0.05   # a star, a grain of the carpet
    speck = drawn(speck_all, 2) | (speck_all & lonely)
    tone = np.where(line, base_l * LINE, tone)
    tone = np.where(speck, tone * SPECK, tone)
    own = line | speck                                               # these keep their own hue
    hh = np.where(own & (family is None), h, fh)
    ss = np.where(own & (family is None), np.minimum(s * FLOOR_SAT, 0.60), fs)
    new = at_luma(hh, ss, tone)
    out = rgb.copy()
    out[m] = new[m]
    return out, before, float(luma(out)[m].mean())


def room_base(a: np.ndarray, m: np.ndarray, family: tuple[float, float] | None = None,
              look: str = "", variant: int = 0) -> tuple[np.ndarray, float, float]:
    rgb = a[..., :3]
    walls = wall_tone(rgb)
    lamps = lamp_mask(rgb)
    walls[lamps] = rgb[lamps]
    floor, before, after = dark_floor(rgb, m, family, look, variant)
    out = a.copy()
    out[..., :3] = np.where(m[..., None], floor, walls)
    return out, before, after


FURNITURE_SKIP = ("icon-", "coin", "card", "dust-")   # pickups and effects keep their colour


def pass_rooms() -> tuple[dict[str, int], dict[str, tuple[float, float]]]:
    n = {"room": 0, "props": 0}
    lum: dict[str, tuple[float, float]] = {}
    m = floor_mask()
    for path in git_ls(TH + "room/"):
        name = Path(path).name
        a = load(path)
        if name.startswith("base"):
            look = Path(path).parent.name
            look = "" if look == "room" else look
            variant = int(name[5]) if name.startswith("base-") else 0
            out, before, after = room_base(a, m, FLOOR_FAMILY.get(look), look, variant)
            lum[path[len(TH + "room/"):]] = (before, after)
        elif "door" in name or name.startswith("front-wall"):
            out = wall_sprite(a)
        else:
            out = furniture(a, slate=name not in USABLE_ROOM)
        save(path, out)
        n["room"] += 1
    for path in git_ls(TH + "props/"):
        name = Path(path).name
        if path in SKIP or name.startswith(FURNITURE_SKIP):
            continue
        save(path, furniture(load(path), slate="/drift/" in path))
        n["props"] += 1
    return n, lum


# ---------------------------------------------------------------------------------------------
# the inner walls' palette tokens

# game/room_view.gd _draw_inner_walls: `slate` the block's top, `wall` its front face, `night` the
# ceiling grid and `ink` the outline. `night` (the vignette's colour) and `ink` stay.
PALETTE = {"slate": "#2B3140", "wall": "#6A7182"}


def pass_palette() -> dict[str, tuple[str, str]]:
    """Only the values of PALETTE inside the "palette" object, in the working file (other edits
    to theme.json by the rest of v0.17 are kept)."""
    path = ROOT / TH / "theme.json"
    text = path.read_text(encoding="utf-8")
    block = re.search(r'"palette"\s*:\s*\{[^{}]*\}', text)
    old = json.loads(git_bytes(TH + "theme.json"))["palette"]
    new = block.group(0)
    for key, value in PALETTE.items():
        new, k = re.subn(r'("%s"\s*:\s*")#[0-9A-Fa-f]{6}(")' % re.escape(key), r"\g<1>%s\g<2>" % value, new)
        assert k == 1, key
    if new != block.group(0):
        path.write_text(text[:block.start()] + new + text[block.end():], encoding="utf-8")
    return {k: (old[k], v) for k, v in PALETTE.items()}


# ---------------------------------------------------------------------------------------------
# the check sheet

def hexc(s: str) -> tuple[int, int, int]:
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def lighten(c, f):
    return tuple(int(v + (255 - v) * f) for v in c)


def darken(c, f):
    return tuple(int(v * (1 - f)) for v in c)


def inner_wall(img: Image.Image, x: int, y: int, w: int, h: int, pal: dict[str, str]) -> None:
    """A block of inner wall as game/room_view.gd draws it."""
    px = img.load()
    top, hatch, face, ink = (hexc(pal[k]) for k in ("slate", "night", "wall", "ink"))
    rim = lighten(top, 0.25)
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            c = top
            if xx % 8 == 0 or yy % 8 == 0:
                c = hatch
            if xx in (x + 1, x + w - 2) or yy in (y + 1, y + h - 2):
                c = rim
            if xx in (x, x + w - 1) or yy in (y, y + h - 1):
                c = ink
            px[xx, yy] = c + (255,)
    for yy in range(y + h, y + h + 12):
        for xx in range(x, x + w):
            c = face
            if yy == y + h:
                c = rim
            if yy >= y + h + 9:
                c = darken(face, 0.3)
            if xx in (x, x + w - 1) or yy == y + h + 11:
                c = ink
            px[xx, yy] = c + (255,)


def scene(base: Image.Image, get, pal: dict[str, str], counts: dict[str, int]) -> Image.Image:
    """A room base with furniture, an inner wall block, colleagues and a player standing on it.
    `get(rel)` gives a sprite (the original or the processed one)."""
    img = base.copy()

    def put(rel: str, foot: tuple[int, int], frame: int = 0, flip: bool = False) -> None:
        s = get(rel)
        n = counts.get(rel, 1)
        fw = s.width // n
        s = s.crop((frame * fw, 0, (frame + 1) * fw, s.height))
        if flip:
            s = s.transpose(Image.FLIP_LEFT_RIGHT)
        # The game's soft ellipse shadow under a character.
        if rel.startswith("characters/"):
            sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
            spx = sh.load()
            for dy in range(-3, 4):
                for dx in range(-11, 12):
                    if (dx / 11.0) ** 2 + (dy / 3.0) ** 2 <= 1.0:
                        spx[foot[0] + dx, foot[1] - 1 + dy] = INK + (90,)
            img.alpha_composite(sh)
        img.alpha_composite(s, (foot[0] - fw // 2, foot[1] - s.height))

    inner_wall(img, 200, 64, 80, 40, pal)
    for rel, foot in (("room/cabinet.png", (42, 59)), ("room/cooler.png", (160, 59)), ("room/desk.png", (330, 59)),
                      ("room/printer.png", (412, 59)), ("room/plant.png", (22, 62)), ("room/plant.png", (458, 62))):
        put(rel, foot, flip=foot[0] > 440)
    for rel, foot in (("room/workstation.png", (96, 212)), ("props/vending-coffee.png", (392, 236)),
                      ("props/terminal.png", (300, 240)), ("room/meeting-table.png", (372, 168))):
        put(rel, foot)
    for rel, foot, frame, flip in (
            ("characters/de-klant.png", (70, 150), 1, False),
            ("characters/de-stagiair.png", (128, 118), 2, False),
            ("characters/de-projectmanager.png", (176, 176), 0, False),
            ("characters/de-printer.png", (226, 236), 1, False),
            ("characters/de-scrum-master.png", (300, 128), 1, True),
            ("characters/de-recruiter-c2.png", (348, 214), 2, True),
            ("characters/boss-manager.png", (432, 150), 0, True),
            ("characters/speler.png", (240, 170), 1, False),
            ("characters/speler-vera.png", (36, 236), 0, False),
    ):
        put(rel, foot, frame, flip)
    return img


def check_sheet(counts: dict[str, int], palette: dict[str, tuple[str, str]]) -> None:
    old_pal = json.loads(git_bytes(TH + "theme.json"))["palette"]
    old_pal = {k.lower(): v for k, v in old_pal.items()}
    new_pal = dict(old_pal)
    for k, (_, v) in palette.items():
        new_pal[k] = v

    def original(rel: str) -> Image.Image:
        return to_image(load(TH + rel))

    def processed(rel: str) -> Image.Image:
        return Image.open(ROOT / TH / rel).convert("RGBA")

    rows = ["room/base.png", "room/hr/base.png", "room/server/base.png"]
    gap = 8
    sheet = Image.new("RGB", (W * 2 * 2 + W + gap * 4, (H * 2 + gap) * len(rows) + gap), (12, 11, 18))
    for r, rel in enumerate(rows):
        before = scene(original(rel), original, old_pal, counts)
        after = scene(processed(rel), processed, new_pal, counts)
        y = gap + r * (H * 2 + gap)
        for k, im in enumerate((before, after)):
            sheet.paste(im.convert("RGB").resize((W * 2, H * 2), Image.NEAREST), (gap + k * (W * 2 + gap), y))
            sheet.paste(im.convert("RGB").convert("L").convert("RGB"), (gap * 3 + W * 4, y + k * H))
    sheet.save(HERE / "style-check.png", format="PNG")


# ---------------------------------------------------------------------------------------------

def main() -> None:
    import sys
    counts = frame_counts()
    # Round 4+: the worn pieces are re-seated on the new players by wear_remap.py (from their
    # style-passed state at 703b0db): this pass no longer writes them. --rooms-only: rooms and props.
    rooms_only = "--rooms-only" in sys.argv
    n_chars = 0 if rooms_only else pass_characters(counts)
    n_wear = 0
    n_rooms, lum = pass_rooms()
    palette = pass_palette()
    check_sheet(counts, palette)
    print(f"characters {n_chars}, wear {n_wear}, room {n_rooms['room']}, props {n_rooms['props']}")
    print("floor luma (mean over the walkable floor, 0-1): before -> after")
    for rel in sorted(lum):
        print(f"  {rel:24s} {lum[rel][0]:.3f} -> {lum[rel][1]:.3f}")
    b = np.mean([v[0] for v in lum.values()])
    a = np.mean([v[1] for v in lum.values()])
    print(f"  all {len(lum)} bases          {b:.3f} -> {a:.3f}")
    for k, (old, new) in palette.items():
        print(f"palette {k}: {old} -> {new}")


if __name__ == "__main__":
    main()
