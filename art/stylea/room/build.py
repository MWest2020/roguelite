#!/usr/bin/env python3
"""Builds style A's room kit of the Helpdesk (floor 1) under themes/b_helpdesk/stylea/room/.

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/room/build.py [--check]

- The room bases (base.png, base-1.png, base-2.png, 640 x 360): drawn here on the game's own
  geometry in the measures and colours of style frame A (its floor tile is 32 x 28 pixels on the
  640 grid with a dark joint and a light bevel; its wall, skirting and border, each brought to the
  nearest colour of the master palette). What hangs on the wall comes from a generated sheet.
- Furniture, doors and wall pieces: cut from generated sheets (src/, PROVENANCE.md), read on the
  sheet's own pixel grid, brought to their footprint by dropping or doubling whole rows and
  columns where the piece changes least, to the palette, with the ink outline.
`--check` writes contact sheets and the bases with the Core's room drawn over them to
art/stylea/room/check/ (not in git).
docs/reference/style-a.md has the rules (grid, palette, outline, light, the override by path).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
SRC = HERE / "src"
THEME = ROOT / "themes" / "b_helpdesk"
OUT = THEME / "stylea"
CHECK = HERE / "check"
PAL = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in json.loads((HERE.parent / "palette.json").read_text())["colors"]], np.uint8)
INK = np.array([0x14, 0x12, 0x1C], np.uint8)
W, H = 640, 360


def rgb(h: str) -> tuple:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _lab(c: np.ndarray) -> np.ndarray:
    c = c.astype(np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PAL_LAB = _lab(PAL)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float64) / 16.0 - 0.47


def snap(img: np.ndarray, dither: float = 0.0, allow: np.ndarray | None = None) -> np.ndarray:
    """Every pixel to its nearest palette colour (Lab). `dither`: an ordered 4 x 4 pattern of this
    many lightness steps first (rooms' light only). `allow`: only these palette colours."""
    # (a piece cut from a generated sheet keeps to the palette's first 96 colours: the seven
    # appended in phase 1c are the room's light and wall, drawn here by name, and no furniture's)
    pal = PAL[:96] if allow is None else allow
    pl = _lab(pal)
    lab = _lab(img[..., :3])
    if dither > 0.0:
        h, w = img.shape[:2]
        lab[..., 0] += np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither
    flat = lab.reshape(-1, 3)
    out = np.empty(len(flat), np.int32)
    for s in range(0, len(flat), 32768):
        out[s:s + 32768] = ((flat[s:s + 32768, None, :] - pl[None]) ** 2).sum(-1).argmin(1)
    return pal[out].reshape(img.shape[:2] + (3,))


# ---------------------------------------------------------------- generated sheets

def load(name: str) -> np.ndarray:
    for ext in ("jpg", "png", "jpeg", "webp"):
        p = SRC / f"{name}.{ext}"
        if p.exists():
            return np.asarray(Image.open(p).convert("RGB"))
    raise SystemExit(f"missing art/stylea/room/src/{name}.*")


def matte(img: np.ndarray) -> np.ndarray:
    """Alpha (0 or 1) of a sheet on flat green: the key is bright and pure (a plant's leaf is a
    darker green and stays)."""
    a = img.astype(np.float32)
    key = (a[..., 1] > 170) & (a[..., 0] < 120) & (a[..., 2] < 120) & (a[..., 1] - np.maximum(a[..., 0], a[..., 2]) > 90)
    # The key's soft edge: greenish pixels within two of the key go too.
    spill = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    for _ in range(2):
        key |= ndi.binary_dilation(key) & (spill > 45) & (a[..., 1] > 140)
    return 1.0 - key.astype(np.float32)


def _period(e: np.ndarray, top: float = 4.5) -> tuple[float, float]:
    """The period (2 to 4.5) and phase of the lines an edge count falls on, from its spectrum."""
    e = e - e.mean()
    n = 1 << 15
    f = np.fft.rfft(e * np.hanning(len(e)), n)
    mag = np.abs(f)
    lo, hi = int(n / top), int(n / 2.0)
    k = lo + int(np.argmax(mag[lo:hi]))
    p = n / k
    # The phase by trying: the offset whose lines catch most edges.
    idx = np.arange(len(e))
    best = max(np.arange(0.0, p, 0.05), key=lambda o: e[np.clip(np.round(o + np.arange(0, len(e) / p - 1) * p).astype(int), 0, len(e) - 1)].sum())
    return float(p), float(best)


def grid(img: np.ndarray, top: float = 4.5) -> tuple[float, float, float]:
    """The sheet's own pixel grid (pitch, x phase, y phase): the model draws its pixels between
    two and four picture pixels wide; the colour steps of the picture fall on that grid's lines."""
    g = img.astype(np.int32)
    ex = (np.abs(np.diff(g, axis=1)).sum(2) > 80).sum(0).astype(float)
    ey = (np.abs(np.diff(g, axis=0)).sum(2) > 80).sum(1).astype(float)
    px, ox = _period(ex, top)
    py, oy = _period(ey, top)
    if abs(px - py) > 0.08:
        print(f"  grid: x pitch {px:.3f}, y pitch {py:.3f}")
    # (an edge between columns c and c+1 is counted at c: the line lies half a pixel further)
    return (px + py) / 2.0, ox + 1.0, oy + 1.0


def pieces(name: str, want: int, join: float = 10.0, order: str = "rows", coarse: bool = False, pitch: float = 0.0, smooth: int = 0) -> list[np.ndarray]:
    """The objects of a sheet, in reading order, each read on the sheet's grid: RGBA, alpha 0 or
    255. Parts closer than `join` picture pixels are one object (a chair behind its table)."""
    img = load(name)
    alpha = matte(img)
    if smooth:
        # (phase 2: a sheet with JPEG noise in its flat fills: a median over `smooth` picture
        # pixels before it is read, so a desk top is one colour and not a speckle of two; not
        # near the key, whose green it would carry into the piece's edge)
        near_key = ndi.binary_dilation(alpha < 0.5, iterations=smooth)
        sm = ndi.median_filter(img, size=(smooth, smooth, 1))
        img = np.where(near_key[..., None], img, sm)
    solid = alpha > 0.5
    # (phase 4: the sheets that draw a thin ground line under each piece, GROUND_LINE_SHEETS)
    if name in GROUND_LINE_SHEETS:
        solid = _drop_ground_lines(solid)
    # A ground line the model drew under a row (a thin dark line most of the sheet wide) is no object.
    # (`coarse`: a sheet the model drew with larger pixels, up to 6.5 picture pixels)
    if coarse:
        solid[solid.sum(1) > 0.6 * solid.shape[1]] = False
    lab, n = ndi.label(ndi.binary_dilation(solid, iterations=int(join)))
    boxes = ndi.find_objects(lab)
    area = ndi.sum(solid, lab, range(1, n + 1))
    keep = [i for i in np.argsort(-area)[:want] if area[i] > 150]
    if len(keep) != want:
        raise SystemExit(f"{name}: {len(keep)} objects found, {want} wanted")
    # Reading order: rows by the objects' bottoms (they stand on ground lines), then left to right.
    bottoms = sorted(boxes[i][0].stop for i in keep)
    lines = [bottoms[0]]
    for b in bottoms[1:]:
        if b - lines[-1] > 60:
            lines.append(b)
    def key(i: int) -> tuple:
        row = int(np.argmin([abs(boxes[i][0].stop - ln) if boxes[i][0].stop <= ln + 30 else 1e9 for ln in lines])) if order == "rows" else 0
        row = min(range(len(lines)), key=lambda k: abs(boxes[i][0].stop - lines[k]) if boxes[i][0].stop >= lines[k] - 1 else abs(boxes[i][0].stop - lines[k]) + 0.5)
        if order == "halves3":
            # (a sheet of three rows of one: the third the piece's middle is in)
            row = int(3 * (boxes[i][0].start + boxes[i][0].stop) / 2 / img.shape[0])
        if order == "halves":
            # (phase 2: a sheet of two rows whose pieces hang at different heights: the row is the half the piece's middle is in)
            row = int((boxes[i][0].start + boxes[i][0].stop) / 2 > img.shape[0] / 2)
        return (row, boxes[i][1].start)
    gp, ox, oy = grid(img, 6.5 if coarse else 4.5)
    # (phase 2: a sheet whose grid the build reads wrong gets its pitch by hand, LOOK_FURNITURE_PITCH)
    pitch = pitch or gp
    out = []
    for i in sorted(keep, key=key):
        m = (lab == i + 1) & solid
        ys, xs = np.where(m)
        c0, c1 = int(np.floor((xs.min() - ox) / pitch)), int(np.ceil((xs.max() + 1 - ox) / pitch))
        r0, r1 = int(np.floor((ys.min() - oy) / pitch)), int(np.ceil((ys.max() + 1 - oy) / pitch))
        cell = np.zeros((r1 - r0, c1 - c0, 4), np.uint8)
        for j in range(r0, r1):
            for k in range(c0, c1):
                cx, cy = int(ox + (k + 0.5) * pitch), int(oy + (j + 0.5) * pitch)
                if not (1 <= cx < img.shape[1] - 1 and 1 <= cy < img.shape[0] - 1):
                    continue
                wm = m[cy - 1:cy + 2, cx - 1:cx + 2]
                if wm.sum() < 5:
                    continue
                cell[j - r0, k - c0, :3] = np.median(img[cy - 1:cy + 2, cx - 1:cx + 2][wm], axis=0)
                cell[j - r0, k - c0, 3] = 255
        out.append(crop(cell))
    return out


# Phase 4 (floors 8-10): sheets on which the model drew a thin dark ground line under each piece.
GROUND_LINE_SHEETS: set = set()


def _drop_ground_lines(solid: np.ndarray) -> np.ndarray:
    """A thin horizontal run (at most four picture pixels high, at least twelve long) with nothing
    above it nor below it is a ground line, not part of a piece: a leg standing on it keeps its foot."""
    h, w = solid.shape
    above = np.zeros_like(solid)
    below = np.zeros_like(solid)
    for d in range(3, 9):
        above[d:] |= solid[:-d]
    for d in range(1, 7):
        below[:-d] |= solid[d:]
    run = np.zeros(solid.shape, np.int32)
    for y in range(h):
        run[y] = np.where(solid[y], (run[y - 1] if y else 0) + 1, 0)
    thick = run.copy()
    for y in range(h - 2, -1, -1):
        thick[y] = np.where(solid[y] & solid[y + 1], thick[y + 1], run[y])
    thin = solid & (thick <= 4)
    line = thin & ~above & ~below
    lab, n = ndi.label(line, structure=np.ones((3, 3)))
    out = solid.copy()
    for i, sl in enumerate(ndi.find_objects(lab)):
        if sl is not None and sl[1].stop - sl[1].start >= 12:
            ys, xs = sl
            m = lab[sl] == i + 1
            cols = np.where(m.any(0))[0] + xs.start
            out[max(0, ys.start - 2):ys.stop + 2, cols] &= ~thin[max(0, ys.start - 2):ys.stop + 2, cols]
    return out


def crop(s: np.ndarray) -> np.ndarray:
    ys = np.where(s[..., 3].any(1))[0]
    xs = np.where(s[..., 3].any(0))[0]
    return s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _resize_axis(s: np.ndarray, n: int, axis: int) -> np.ndarray:
    """`s` with `n` lines along `axis`: whole lines dropped or doubled, spread over the piece, each
    time the line that differs least from its neighbour."""
    s = np.moveaxis(s, axis, 0)
    have = s.shape[0]
    if n == have:
        return np.moveaxis(s, 0, axis)
    k = abs(n - have)
    d = np.abs(np.diff(s.astype(np.int32), axis=0)).sum((1, 2)).astype(float)
    d = np.concatenate([d, [1e12]])       # (the last line has no next one)
    d[0] = 1e12                             # (and the outline's own lines stay)
    d[-2] = 1e12
    picks = []
    edges = np.linspace(0, have, k + 1).astype(int)
    for a, b in zip(edges[:-1], edges[1:]):
        if b > a:
            picks.append(a + int(np.argmin(d[a:b])))
    rows = []
    for i in range(have):
        if i in picks:
            if n > have:
                rows += [s[i], s[i]]
        else:
            rows.append(s[i])
    return np.moveaxis(np.array(rows), 0, axis)


def fit(s: np.ndarray, width: int, height: int = 0) -> np.ndarray:
    """A piece at `width` pixels (its height by the same factor, or `height`)."""
    f = width / s.shape[1]
    h = height if height > 0 else max(1, round(s.shape[0] * f))
    return _resize_axis(_resize_axis(s, width, 1), h, 0)


def finish(s: np.ndarray, outline: bool = True, drop: list = ()) -> np.ndarray:
    """Palette, hard alpha, the one-pixel ink outline (every solid pixel that touches the outside).
    `drop`: palette colours this piece does not use."""
    a = s[..., 3] > 127
    if drop:
        keep = np.array([("#%02X%02X%02X" % tuple(c)) not in drop for c in PAL[:96]])
        out = snap(s, allow=PAL[:96][keep])
    else:
        out = snap(s)
    if outline:
        pad = np.pad(a, 1)
        inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
        out[a & ~inner] = INK
    return np.dstack([out, a.astype(np.uint8) * 255])


def canvas(s: np.ndarray, w: int = 0, h: int = 0) -> np.ndarray:
    """On a canvas of multiples of four (or w x h), bottom centre on bottom centre."""
    w = w or -(-s.shape[1] // 4) * 4
    h = h or -(-s.shape[0] // 4) * 4
    out = np.zeros((h, w, 4), np.uint8)
    x = (w - s.shape[1]) // 2
    out[h - s.shape[0]:, x:x + s.shape[1]] = s
    return out


def save(s: np.ndarray, rel: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    assert s.shape[0] % 4 == 0 and s.shape[1] % 4 == 0, rel
    Image.fromarray(s, "RGBA" if s.shape[2] == 4 else "RGB").save(p, optimize=True)


def beside(parts: list[np.ndarray], gap: int = 0) -> np.ndarray:
    """Pieces shoulder to shoulder on one ground line."""
    h = max(p.shape[0] for p in parts)
    w = sum(p.shape[1] for p in parts) + gap * (len(parts) - 1)
    out = np.zeros((h, w, 4), np.uint8)
    x = 0
    for p in parts:
        out[h - p.shape[0]:, x:x + p.shape[1]] = p
        x += p.shape[1] + gap
    return out


# ---------------------------------------------------------------- the room base

# The game's geometry on the 640 x 360 grid (4/3 of themes/b_helpdesk/room/base.png): the HUD band
# covers the top 24 rows; the back wall's face ends at row 75 (theme.json room.wallBottom 56 layout
# units), the floor starts there; side walls 16 wide; the front strip the last 8 rows.
WALL_TOP, WALL_FOOT, SIDE, FRONT = 4, 75, 16, 352
# The Core's walkable inside (RoomLayout.INNER at 1.5 units a pixel, 8 rows lower).
INNER = (16, 53, 624, 352)
# Style frame A, measured on art/slices/src/room-a.jpg and brought to the palette: the floor tile
# is 67 x 59 picture pixels (32 x 28 here), its joint dark, a lighter bevel inside the top and left.
TILE = (32, 28)
# Phase 3, the board's rug (floor_pattern "rug"): [x0, x1, y0, y1] on the floor's joints, seven
# tiles by three in the lower middle (the floor's tiles start at x 16 and y 76).
RUG = (16 + 6 * 32, 16 + 13 * 32, 76 + 5 * 28, 76 + 8 * 28)
C = {k: rgb(v) for k, v in {
    "void": "#0E1B23", "trim": "#213845", "trim_hi": "#2D4A54", "wall": "#677072", "wall_worn": "#53595E", "wall_hi": "#828C91",
    "wall_shade": "#415161", "skirt_hi": "#415161", "skirt": "#2B3140", "skirt_lo": "#1E2230", "joint": "#213845", "joint_dark": "#15242D", "tile": "#284350",
    "tile_dark": "#213845", "tile_hi": "#2D4A54", "wall_mid": "#5B6D74",
}.items()}
# What hangs on the back wall per base: [piece, x of its middle, y of its top]. Between the wall
# furniture the game stands there (game/room_view.gd BACK_WALL_DECOR) and beside the door.
# "bare" (base-bare.png) hangs nothing: a closet's or a hall's own walls stand where it would hang.
DECOR = [
    [["whiteboard", 262, 29], ["clock", 358, 31], ["corkboard", 480, 38]],
    [["poster", 262, 27], ["clock", 358, 31], ["vent", 480, 40]],
    [["window", 262, 27], ["vent", 480, 40]],
    [],
]


# Phase 2 (floors 2-4): the departments. Each keeps the Helpdesk's measures (tile, wall, skirting,
# border, void) and changes the materials: per look the colours that differ from C (the rest is
# C's), what hangs on the wall per base (DECOR's layout: [piece, x of its middle, y of its top]),
# and `accent` (marketing: the floor's diagonal stripes). All colours are the palette's own; the
# light has a table per look (light.py LOOKS), because a colour can play another part here.
def _look_c(grain: int = 1, lift_every: int = 0, **kw) -> dict:
    out = dict(C)
    out.update({k: rgb(v) for k, v in kw.items()})
    out["grain"] = grain
    out["lift_every"] = lift_every
    return out


LOOKS = {
    "open": {"C": _look_c(grain=0, wall="#828C91", wall_mid="#677072", wall_worn="#5B6D74", wall_shade="#53595E", wall_hi="#99AFBA",
                          tile="#3A3F4E", tile_hi="#415161", rub="#3A3F4E", tile_dark="#2B3140", joint="#2B3140",
                          tile_lift="#3D4768", bevel_lift="#415161", lift_every=8),
             "halo": {"cyan": rgb("#85A2AB"), "amber": rgb("#C4C8CC")},
             # (the Helpdesk's three slots only, 262, 358 and 480: the game's wall furniture, the
             # corner plants and the lore terminal stand everywhere else; at 480 no wider than 40, the
             # room templates' wall furniture stands close by; the gate of floor 2)
             "decor": [[["window-wide", 262, 28], ["sconce", 358, 36], ["tv", 480, 30]],
                       [["kanban", 262, 29], ["sconce", 358, 36], ["window", 480, 28]],
                       [["hanging-plant", 262, 25], ["sconce", 358, 36], ["tv", 480, 30]],
                       []]},
    "hr": {"C": _look_c(grain=0, wall="#6C5949", wall_mid="#4B3F3A", wall_worn="#4B3F3A", wall_shade="#3A2218", wall_hi="#937A5D",
                        tile="#4B3F3A", tile_hi="#6C5949", rub="#4B3F3A", tile_dark="#302A2F", joint="#302A2F",
                        # (floor 3's gate, round 3: the frame's border in HR's dark warm, not the Helpdesk's teal)
                        trim="#302A2F", trim_hi="#4B3F3A", joint_dark="#14121C"),
           "halo": {"amber": rgb("#937A5D")},
           "decor": [[["sunset", 262, 31], ["sconce", 358, 36], ["notices", 480, 30]],
                     [["lockers", 262, 0], ["sconce", 358, 36], ["alarm", 480, 32]],
                     [["cabinet-glass", 262, 0], ["sconce", 358, 36], ["hills", 480, 31]],
                     []]},
    "marketing": {"C": _look_c(grain=0, wall="#6A7182", wall_mid="#56607A", wall_worn="#56607A", wall_shade="#3A3F4E", wall_hi="#99AFBA",
                               tile="#213845", tile_hi="#284350", tile_dark="#1B2E38", joint="#15242D", accent="#0C5F6B", tile_lift="#284350", bevel_lift="#2D4A54", lift_every=8,
                               # (the frame's border off the floor's own teal: the Helpdesk's trim is this floor's tile)
                               trim="#2B3140", trim_hi="#3A3F4E", joint_dark="#1E2230"),
                  # (floor 4's gate round 2: the softbox's halo pale cyan, as its pool; the video
                  # screen's cyan, not the violet of the way on; halos with a dithered fringe)
                  "halo": {"pink": rgb("#75617F"), "violet": rgb("#9558C0"), "white": rgb("#85A2AB"), "amber": rgb("#828C91"), "cyan": rgb("#85A2AB")},
                  "halo_fringe": True,
                  "decor": [[["stickies", 262, 28], ["ring-light", 358, 0], ["screen-play", 480, 30]],
                            [["neon-heart", 262, 30], ["ring-light", 358, 0], ["swatches", 480, 32]],
                            [["screen-play", 262, 30], ["ring-light", 358, 0], ["star", 480, 30]],
                            []], "accent": False},
    # Phase 3 (floors 5-7). Service (floor 5): a navy carpet tile #18305C with a slate bevel
    # #2B3140 and #1E2230 joints (a weave of lines on the tiles read as a grid of glyphs: plain), a
    # slate runner from the front door up the middle (`"runner": True`, a picture of its own);
    # a cool blue-grey plaster #5F828D, mid #5B6D74, worn #53595E, shade #415161, light line #85A2AB.
    # (floor 5's gate round 1: the flat saturated navy left frame A's world and matched the blue
    # screens; now a muted slate-blue carpet tile #3A3F4E with frame A's light bevel #56607A on its
    # top and left and a shade step #2B3140 on its bottom and right, joints #1E2230; the navy is
    # the runner's, a carpet between two doors, room_view.gd)
    "service": {"C": dict(_look_c(grain=0, wall="#5F828D", wall_mid="#5B6D74", wall_worn="#53595E", wall_shade="#415161", wall_hi="#85A2AB",
                                  tile="#3A3F4E", tile_hi="#56607A", tile_shade="#2B3140", rub="#3A3F4E", tile_dark="#2B3140", joint="#1E2230",
                                  trim="#2B3140", trim_hi="#3A3F4E", joint_dark="#14121C"), flat_top=True),
                # (floor 5's gate round 2: "a flat pale-grey oval halo round the amber sign": two
                # steps, a band of the light right round the piece (`halo_in`) and a wider one of
                # the plaster's own value in the light's hue, amber warm, with a dithered fringe)
                "halo": {"cyan": rgb("#85A2AB"), "amber": rgb("#937A5D")},
                "halo_in": {"cyan": rgb("#99AFBA"), "amber": rgb("#C8B48E")},
                "halo_fringe": True,
                # (floor 5's gate round 2: "the rooms are under-dressed": three more small pieces
                # per base, the take-a-number dispenser by the queue display, the rating board, the
                # big clock; game/room_view.gd hangs each only where nothing stands in front of it)
                "decor": [[["blinds", 262, 28], ["queue-display", 358, 31], ["screen-dash", 480, 30],
                           ["ticket", 404, 40], ["clock-big", 120, 32], ["stars", 560, 30]],
                          [["cork", 262, 30], ["queue-display", 358, 31], ["clock-big", 480, 32],
                           ["ticket", 404, 40], ["stars", 120, 30], ["blinds", 560, 28]],
                          [["stars", 262, 30], ["screen-dash", 358, 30], ["blinds", 480, 28],
                           ["ticket", 304, 40], ["clock-big", 120, 32], ["cork", 560, 30]],
                          []], "runner": True},
    # Server room (floor 6): the darkest floor, so what glows is the room: raised floor panels
    # #2B3140 with a #3A3F4E bevel and #1E2230 joints, two cold aisles of perforated panels and
    # two cable cut-outs per base (`pattern` "perf"); walls of grey-blue metal #415161, mid and
    # worn #3A3F4E, shade #2B3140, light line #56607A, a dark skirting.
    # (floor 6's gate round 1: "the floor hue drifts from frame A: slate #2B3140, it reads grey, not
    # dark and cool teal"; now the raised panels are frame A's teal one step darker, #213845, with
    # frame A's own tile #284350 as their bevel and #15242D joints; the vent slots and the scuffs
    # #1B2E38, a tone the violet beam takes flat (light.py), so the grilles never print as a mesh)
    "server": {"C": dict(_look_c(grain=0, wall="#415161", wall_mid="#3A3F4E", wall_worn="#3A3F4E", wall_shade="#2B3140", wall_hi="#56607A",
                            skirt_hi="#3A3F4E", skirt="#1E2230", skirt_lo="#14121C",
                            tile="#213845", tile_hi="#284350", rub="#213845", tile_dark="#1B2E38", joint="#15242D",
                            trim="#3A3F4E", trim_hi="#415161", joint_dark="#14121C", void="#0B0E14"),
                         # (agy, round 1: "the ceiling checker row returned": the step under the
                         # ceiling flat, as Service's)
                         flat_top=True),
               # (floor 6's gate round 1: "the wall halos are flat stickers": floor 5's two steps, a
               # band of the light right round the piece and a wider one of the metal's own value in
               # the light's hue, with a dithered fringe)
               "halo": {"cyan": rgb("#3B6379"), "amber": rgb("#56607A")},
               "halo_in": {"cyan": rgb("#5F828D"), "amber": rgb("#6A7182")},
               "halo_fringe": True,
               # (and "the rooms are under-dressed" as floor 5's were: three small pieces more per base,
               # the thermostat, the emergency power-off and the red alarm, each hung where it is free)
               "decor": [[["patch", 262, 28], ["screen-graph", 358, 30], ["status", 480, 30],
                          ["thermo", 404, 38], ["epo", 120, 36], ["alarm-red", 560, 30]],
                         [["tray", 262, 30], ["screen-graph", 358, 30], ["vent-big", 480, 30],
                          ["epo", 404, 36], ["thermo", 120, 38], ["alarm-red", 560, 30]],
                         [["vent-big", 262, 30], ["status", 358, 30], ["patch", 480, 28],
                          ["alarm-red", 304, 30], ["thermo", 120, 38], ["epo", 560, 36]],
                         []], "pattern": "perf", "grille": True},
    # The board (floor 7): dark wood panelling on the walls (#5C3626, mid and worn #3A2218 at the
    # corners... the plaster's steps in wood), a near-black navy carpet #1E2230 with a #2B3140
    # bevel and #14121C joints, a deep red rug in the middle of the floor (`pattern` "rug");
    # warm executive light from brass lamps.
    # (floor 7's gate round 1: "the floor tiles are flat navy with no texture": the Helpdesk's fine
    # grain, a pixel a step darker here and there, more on a worn tile)
    # (floor 7's gate round 2: "the open floor is near-black navy and flat, with dark single-pixel
    # specks": half the grain; a lifted tile, the bevel's tone, read as a checker: the palette has
    # no navy between the carpet and its bevel)
    "board": {"C": _look_c(grain=2, wall="#5C3626", wall_mid="#4B3F3A", wall_worn="#4B3F3A", wall_shade="#3A2218", wall_hi="#86523A",
                           skirt_hi="#3A2218", skirt="#282419", skirt_lo="#14121C",
                           tile="#1E2230", tile_hi="#2B3140", rub="#1E2230", tile_dark="#14121C", joint="#14121C",
                           trim="#3A2218", trim_hi="#5C3626", joint_dark="#14121C"),
              # (floor 7's gate round 1: "the sconce sits on a flat opaque brown oval; the wall screen
              # on an opaque grey disc"): two steps like Service's, a band of the light right round
              # the piece and a wider one of the wood's own value in the light's hue (amber a lit
              # wood, cyan a teal, never the chalky grey), no dithered fringe
              # (floor 7's gate round 2: "hard cyan wall halos": the cyan a step darker, its outer band
              # near the wood's value)
              "halo": {"amber": rgb("#86523A"), "cyan": rgb("#2D4A54")},
              "halo_in": {"amber": rgb("#C89440"), "cyan": rgb("#3B6379")},
              "sconce_in": rgb("#AE7450"),
              "halo_rect": [2, 4, 3],
              "decor": [[["painting", 262, 26], ["brass-sconce", 358, 32], ["curtains", 480, 24]],
                        [["portrait-gold", 262, 28], ["brass-sconce", 358, 32], ["screen-pie", 480, 30]],
                        [["curtains", 262, 24], ["brass-sconce", 358, 32], ["trophies", 480, 34]],
                        []], "pattern": "rug", "panels": True},
}

def _hash(x: int, y: int, k: int = 0) -> int:
    v = (x * 73856093) ^ (y * 19349663) ^ (k * 83492791)
    v = (v ^ (v >> 13)) * 1274126177
    return (v ^ (v >> 16)) & 0xFFFF


# The back wall's shading: darker towards its two corners and under the ceiling, in flat steps
# (plaster, its mid tone, worn, shade) with a seam of two pixels of a regular checker between
# two steps, straight down the corner (the gate's round 5: "large jagged patches read as damage;
# a short, regular dither seam that follows the corner").
# [distance from the side wall where the step ends, its colour], the last one is the plaster.
WALL_CORNER = [(4, "wall_shade"), (12, "wall_worn"), (28, "wall_mid")]
# The rows under the ceiling in the mid tone (the game's HUD bar covers the wall down to row 24).
WALL_TOP_SHADE = 28


def wall_tone(x: int, y: int, variant: int, K: dict = None) -> tuple:
    """The back wall's tone at a pixel (see WALL_CORNER). `K`: the look's materials (C: the Helpdesk's)."""
    K = C if K is None else K
    d = min(x - SIDE, W - SIDE - 1 - x)
    check = (x + y) % 2 == 0
    prev = None
    for end, name in WALL_CORNER:
        if d < end:
            return K[name]
        if d < end + 2:
            nxt = WALL_CORNER[WALL_CORNER.index((end, name)) + 1][1] if (end, name) != WALL_CORNER[-1] else "wall"
            if nxt == "wall" and y < WALL_TOP_SHADE:
                nxt = "wall_mid"
            return K[name] if check else K[nxt]
        prev = name
    if y < WALL_TOP_SHADE:
        return K["wall_mid"]
    if y < WALL_TOP_SHADE + 2:
        # (floor 5's gate round 2: "a checkerboard dither row along the top of the back wall, the one
        # place the no-dot-mesh rule slips": on floors 5-7, whose two tones are close, a flat step)
        if K.get("flat_top"):
            return K["wall_mid"] if y < WALL_TOP_SHADE + 1 else K["wall"]
        return K["wall_mid"] if check else K["wall"]
    # A few faint runs in the plaster under the ceiling's shade: one pixel wide, the mid tone, a
    # regular rhythm (every 46 pixels, a hashed length), never near a corner.
    if (x - SIDE) % 46 == 17 + (variant * 9) % 23 and y < WALL_TOP_SHADE + 2 + 5 + _hash(x, variant, 51) % 9:
        return K["wall_mid"]
    return K["wall"]


def wall_pieces() -> dict:
    """What hangs on the wall, from the doors-and-decor sheet, at its size here."""
    door_c, door_o, white, cork, clock, panel, poster, vent, window = pieces("doors-decor", 9, 3)
    out = {
        "door_locked": finish(fit(door_c, 48, 48)), "door_open": open_door(finish(fit(door_o, 48, 48))),
        "whiteboard": rim(finish(fit(white, 40), False)), "corkboard": rim(finish(fit(cork, 36), False)), "clock": rim(finish(fit(clock, 16), False)),
        "poster": rim(finish(fit(poster, 24), False)), "vent": rim(finish(fit(vent, 32), False)),
        "window": rim(finish(fit(window, 40, 36), False)),
    }
    return out


def look_pieces(look: str) -> dict:
    """Phase 2: what hangs on a department's wall, from its own generated sheet (decor-<look>), at
    its size here (the width; the height by the same factor), with the Helpdesk's clock."""
    names = {
        "open": [("window-wide", 64), ("window", 36), ("hanging-plant", 20), ("tv", 40), ("kanban", 40), ("shelf", 44), ("felt", 28), ("clock2", 16)],
        "hr": [("lockers", 40), ("sunset", 32), ("hills", 32), ("alarm", 14), ("portrait", 16), ("notices", 36), ("first-aid", 16), ("cabinet-glass", 28)],
        "marketing": [("neon-heart", 36), ("stickies", 40), ("ring-light", 20), ("star", 20), ("swatches", 32), ("chart", 24), ("rainbow", 22), ("screen-play", 40)],
        # (phase 3: floors 5-7)
        "service": [("queue-display", 40), ("headsets", 32), ("stars", 28), ("screen-dash", 40), ("blinds", 48), ("ticket", 12), ("cork", 32), ("clock-big", 18)],
        "server": [("patch", 48), ("vent-big", 32), ("screen-graph", 40), ("alarm-red", 14), ("tray", 64), ("thermo", 12), ("epo", 14), ("status", 44)],
        "board": [("painting", 44), ("curtains", 40), ("trophies", 36), ("brass-sconce", 24), ("screen-pie", 40), ("portrait-gold", 24), ("chart-gold", 28), ("clock-wood", 18)],
    }.get(look) or LOOK_PIECE_NAMES[look]
    try:
        got = pieces(f"decor-{look}", len(names), 10, order="halves")
    except SystemExit as e:
        # (code review L6: a department without its sheet fails the build, never a bare wall)
        raise SystemExit(f"{e}: generate the department's sheets (gen.sh) before building")
    out = {n: rim(finish(fit(p, w), False)) for (n, w), p in zip(names, got)}
    out["_raw"] = dict(zip([n for n, _ in names], got))
    out["sconce"] = rim(sconce())
    # (phase 4: a department's wall pieces made from its cut ones, LOOK_DECOR_EXTRA)
    for n, f in LOOK_DECOR_EXTRA.get(look, {}).items():
        out[n] = f(out)
    if look == "marketing":
        # (phase 3: the notes on a board, three layouts; a softbox for the ring light; the chart
        # small enough for a closet's wall)
        out["stickies"] = rim(sticky_board(0, 40, 28))
        out["stickies-b"] = rim(sticky_board(1, 32, 20))
        out["stickies-c"] = rim(sticky_board(2, 28, 16))
        out["ring-light"] = rim(softbox())
        out["chart-small"] = rim(finish(fit(got[5], 20), False))
        # (floor 4's gate round 2: the video screen glowed the violet that means the way on; its
        # screen in the blues, one palette colour for one)
        out["screen-play"] = recolour(out["screen-play"], {"#24163F": "#18305C", "#3F2578": "#18305C", "#6B3FD8": "#2458A6",
                                                           "#B14DFF": "#4DA3FF", "#D9B0FF": "#A8D8FF", "#624C8C": "#2458A6", "#9558C0": "#4DA3FF"})
    return out


# Phase 3 (floor 4's gate: "sticky-note clusters with ink outlines, in the hues kept for enemy
# shots and possession, repeated verbatim"): notes drawn here on a cork board, in paper tones
# (cream, pale yellow, one pale pink, a grey-blue), each with its curled lower edge a step
# darker, no outline; three layouts, so no two walls show the same board.
NOTE_TONES = [("#F4F1E8", "#C4C8CC"), ("#FFF2A8", "#E9C46A"), ("#F4F1E8", "#C4C8CC"), ("#DCE6EC", "#99AFBA"),
              ("#FFF2A8", "#E9C46A"), ("#FFD0E4", "#C8B48E")]


def sticky_board(variant: int, w: int, h: int) -> np.ndarray:
    """A cork board w x h with notes in a loose grid (`variant` picks which and where)."""
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 3] = 255
    out[..., :3] = rgb("#6F4B32")
    out[1:-1, 1:-1, :3] = rgb("#A57438")
    out[1, 1:-1, :3] = rgb("#C89440")
    out[-2, 1:-1, :3] = rgb("#8D6036")
    k = 0
    for gy in range(3, h - 6, 7):
        for gx in range(3, w - 6, 7):
            k += 1
            if _hash(gx, gy, 97 + variant) % 5 == 0:
                continue
            nx = gx + _hash(gx, gy, 98 + variant) % 2
            ny = gy + _hash(gx, gy, 99 + variant) % 2
            face, curl = NOTE_TONES[_hash(gx, gy, 100 + variant) % len(NOTE_TONES)]
            if nx + 5 > w - 2 or ny + 5 > h - 2:
                continue
            out[ny:ny + 4, nx:nx + 5, :3] = rgb(face)
            out[ny + 4, nx:nx + 5, :3] = rgb(curl)
    return out


def softbox() -> np.ndarray:
    """Phase 3 (floor 4's gate: "the wall's ring light reads as the enemy Ring Light"): a studio
    softbox on a stand, a square lit panel in a dark housing angled down, a pole and three feet;
    no ring, no eye. 20 x 44, standing on the floor line."""
    rows = [
        "....hhhhhhhhhhhh....",
        "...hwwwwwwwwwwwwh...",
        "...hwsssssssssswhh..",
        "...hwsssssssssswhh..",
        "...hwsssssssssswhh..",
        "...hwsssssssssswhh..",
        "...hwsssssssssswhh..",
        "...hwwwwwwwwwwwwh...",
        "....hhhhhhhhhhhh....",
        ".........pp.........",
        ".........pp.........",
    ] + [".........pp........."] * 26 + [
        "........pppp........",
        ".......pp..pp.......",
        "......pp....pp......",
        ".....pp..pp..pp.....",
        "....pp...pp...pp....",
        "...pp....pp....pp...",
        "..ff.....ff.....ff..",
    ]
    col = {"h": "#2B3140", "w": "#C4C8CC", "s": "#F4F1E8", "p": "#53595E", "f": "#14121C"}
    out = np.zeros((len(rows), 20, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r[:20]):
            if ch in col:
                out[y, x, :3] = rgb(col[ch])
                out[y, x, 3] = 255
    return out


def recolour(s: np.ndarray, cmap: dict) -> np.ndarray:
    """A piece with palette colours swapped one for one (hex -> hex)."""
    out = s.copy()
    for a, b in cmap.items():
        m = (out[..., 3] > 0) & (out[..., :3] == rgb(a)).all(-1)
        out[m, :3] = rgb(b)
    return out


def sconce() -> np.ndarray:
    """Phase 2: a brass wall sconce, an up-light (drawn here, a small thing, style-a.md section 8):
    a back plate on the wall, a short arm and a cup that throws its light up the wall, its warm
    rim and lamp showing. The warm light a department's back wall has (the gate of floor 2, round
    2: "the boss room has no light on its floor"; round 3: "a wall sconce, not a pendant")."""
    rows = [
        "...wwwwww...",
        "..gggggggg..",
        "..tbbbbbbt..",
        "...bbbbbb...",
        "....tbbt....",
        ".....aa.....",
        "....pppp....",
        "....pppp....",
        "....pppp....",
        ".....pp.....",
    ]
    col = {"p": "#413917", "a": "#8A6A10", "t": "#C89440", "b": "#D9A51E", "g": "#FFD84A", "w": "#FFF2A8"}
    out = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".":
                out[y, x, :3] = rgb(col[ch])
                out[y, x, 3] = 255
    out = np.concatenate([out, np.zeros((2, out.shape[1], 4), np.uint8)])
    return out


def rim(s: np.ndarray) -> np.ndarray:
    """A wall piece's outer pixels in the room's dark joint colour: the cut leaves a greenish or
    light edge of the sheet's key there (the quality gate of 29 Dec: "a green fringe")."""
    a = s[..., 3] > 0
    pad = np.pad(a, 1)
    inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
    out = s.copy()
    out[a & ~inner, :3] = C["joint_dark"]
    # (and what is still key-green one pixel further in goes to the piece's nearest dark)
    g = out[..., :3].astype(int)
    green = a & (g[..., 1] > g[..., 0] + 30) & (g[..., 1] > g[..., 2] + 30) & ~inner_of(inner)
    out[green, :3] = C["trim"]
    return out


def inner_of(m: np.ndarray) -> np.ndarray:
    pad = np.pad(m, 1)
    return pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]


def open_door(s: np.ndarray) -> np.ndarray:
    """The open back door (48 x 48) with its inside drawn here on the generated frame and leaves:
    the server room behind it as the frame has it, the brightest thing in the room. Two racks in
    mid violet with small lights, a dark aisle, and a clean floor that runs from deep violet at
    the racks to the lightest violet on the threshold, with two tile lines."""
    out = s.copy()
    px = out[..., :3]
    v = {k: rgb(c) for k, c in {"deep": "#24163F", "rack": "#3F2578", "edge": "#6B3FD8", "glow": "#B14DFF", "hot": "#D9B0FF", "led_c": "#2DE2C4", "led_p": "#FF8CC0", "dim": "#483B58"}.items()}
    px[5:31, 13:35] = v["deep"]
    for x0 in (13, 25):
        px[8:31, x0:x0 + 10] = v["rack"]
        px[8:31, x0] = v["edge"]
        px[8, x0:x0 + 10] = v["edge"]
        for y in range(12, 30, 4):
            px[y, x0 + 2:x0 + 9] = v["deep"]
        for k, y in enumerate(range(10, 30, 4)):
            led = v["led_c"] if _hash(x0, y, 3) % 3 else v["led_p"]
            px[y, x0 + 3 + (_hash(x0, y, 5) % 4)] = led
    # The floor: a trapezoid from the racks' feet to the threshold, over the leaves' feet.
    for y in range(31, 47):
        t = (y - 31) / 15.0
        x0, x1 = round(13 - 7 * t), round(35 + 7 * t)
        c = v["edge"] if y < 34 else v["glow"] if y < 41 else v["hot"]
        if y in (34, 41):
            c = v["edge"] if y == 34 else v["glow"]
        px[y, x0:x1] = c
        px[y, x0 - 1] = v["rack"]
        px[y, x1] = v["rack"]
    # The light on the inner jambs: one pixel of violet down both sides of the opening.
    px[5:47, 5] = v["edge"]
    px[5:47, 42] = v["edge"]
    px[28:47, 5] = v["glow"]
    px[28:47, 42] = v["glow"]
    return out


def base(variant: int, wall: dict, look: str = "", hang: bool = True) -> np.ndarray:
    K = LOOKS[look]["C"] if look else C
    decor = LOOKS[look]["decor"] if look else DECOR
    img = np.zeros((H, W, 3), np.uint8)
    img[...] = K["void"]
    # The back wall: the frame's desaturated grey-green, one flat tone, worn darker towards the
    # two corners in two steps with ragged edges (no straight break, no patch in the middle), a
    # light line, a low dark skirting and its foot. No lamps: the frame has none, the room is lit
    # by what glows in it (game/stylea/glow_view.gd).
    img[WALL_TOP:WALL_FOOT - 8, SIDE:W - SIDE] = K["wall"]
    for y in range(WALL_TOP, WALL_FOOT - 8):
        for x in range(SIDE, W - SIDE):
            img[y, x] = wall_tone(x, y, variant, K)
    if look and LOOKS[look].get("panels"):
        # (phase 3, the board: the wall is wood panelling, a joint every 48 pixels with its lit edge)
        for x in range(SIDE + 24, W - SIDE - 8, 48):
            for y in range(WALL_TOP_SHADE + 2, WALL_FOOT - 8):
                if tuple(int(v) for v in img[y, x]) in (K["wall"], K["wall_mid"], K["wall_worn"]):
                    img[y, x] = K["wall_shade"]
                    img[y, x + 1] = K["wall_hi"]
    img[WALL_FOOT - 8, SIDE:W - SIDE] = K["wall_hi"]
    img[WALL_FOOT - 7, SIDE:W - SIDE] = K["skirt_hi"]
    img[WALL_FOOT - 6:WALL_FOOT - 1, SIDE:W - SIDE] = K["skirt"]
    img[WALL_FOOT - 1:WALL_FOOT + 1, SIDE:W - SIDE] = K["skirt_lo"]
    # (phase 4: a department whose back wall is drawn its own way, the roof's sky over its parapet)
    if look and LOOKS[look].get("wall_draw"):
        LOOKS[look]["wall_draw"](img, variant, K)
    # The floor: the frame's tiles with a fine grain; one tile in seven is worn (more grain), one
    # in nine a touch lighter all over (the bevel's tone: the frame's tiles differ a little in
    # value; a flat darker tile made a patchwork). The shadow along the wall, the dark corners,
    # the lighter middle and every glow are the light pass's, not the picture's.
    for y in range(WALL_FOOT + 1, FRONT):
        for x in range(SIDE, W - SIDE):
            tx, ty = (x - SIDE) // TILE[0], (y - WALL_FOOT - 1) // TILE[1]
            ix, iy = (x - SIDE) % TILE[0], (y - WALL_FOOT - 1) % TILE[1]
            worn = (_hash(tx, ty, variant) % 7) == 0
            # (phase 2, the gates on floor 2: a department's tiles all carry their bevel and no
            # grain (random bevels read as scratches); one in `lift_every` is a step lighter, with
            # a bevel a step lighter again (round 2: "the floor is one flat colour"); not HR's
            # carpet: its next lighter red is a rust, and a rust tile in five read as a checker)
            # (round 3: in the middle of an open floor more of them, so the middle is lighter by
            # whole tiles, never by a curved rim)
            mid = look and ((tx + 0.5) / 19.0 - 0.5) ** 2 / 0.09 + ((ty + 0.5) / 10.0 - 0.5) ** 2 / 0.11 < 1.0
            every = (3 if mid else K["lift_every"]) if look else 9
            light = (not look or "tile_lift" in K) and (_hash(tx, ty, 61 + variant) % max(every, 1)) == 0
            # (a slight difference from tile to tile: one in four has lost its bevel's light)
            dull = (_hash(tx, ty, 31 + variant) % 4) == 0 and not look
            c = K.get("tile_lift", K["tile_hi"]) if light else K["tile"]
            if ix == 0 or iy == 0:
                c = K["joint"]
            elif (ix == 1 or iy == 1) and look and light:
                c = K["bevel_lift"]
            elif (ix == 1 or iy == 1) and not dull and not light:
                c = K["tile_hi"]
            elif "tile_shade" in K and (ix == TILE[0] - 1 or iy == TILE[1] - 1):
                # (phase 3: frame A's shade step inside a tile's lower and right edge)
                c = K["tile_shade"]
            elif K.get("grain", 1) and _hash(x, y, 7 + variant) % ((23 if worn else 67) * K.get("grain", 1)) == 0:
                c = K["tile"] if light else K["tile_dark"]
            img[y, x] = c
    # Scuffs where chairs rolled: two or three short parallel strokes a step darker, inside one
    # tile, and a few rubbed spots a touch lighter. Seven and five per room, never on a joint.
    def inside_tile(x: int, y: int) -> bool:
        return SIDE < x < W - SIDE - 1 and WALL_FOOT + 1 < y < FRONT - 1 and (x - SIDE) % TILE[0] > 1 and (y - WALL_FOOT - 1) % TILE[1] > 1
    for k in range(7):
        tx, ty = _hash(k, variant, 71) % 19, _hash(k, variant, 72) % 9
        x0 = SIDE + tx * TILE[0] + 5 + _hash(k, variant, 73) % 12
        y0 = WALL_FOOT + 1 + ty * TILE[1] + 6 + _hash(k, variant, 74) % 12
        up = 1 if _hash(k, variant, 75) % 2 else -1
        for line in range(2 + _hash(k, variant, 76) % 2):
            for i in range(5 + _hash(k + line, variant, 77) % 5):
                x, y = x0 + i + line * 2, y0 + line * 3 + up * (i // 2)
                if inside_tile(x, y) and (x - SIDE) // TILE[0] == tx and (y - WALL_FOOT - 1) // TILE[1] == ty:
                    img[y, x] = K["tile_dark"]
    for k in range(5):
        tx, ty = _hash(k, variant, 81) % 19, _hash(k, variant, 82) % 9
        x0 = SIDE + tx * TILE[0] + 6 + _hash(k, variant, 83) % 12
        y0 = WALL_FOOT + 1 + ty * TILE[1] + 6 + _hash(k, variant, 84) % 10
        for j in range(5):
            w0 = (2, 5, 7, 6, 3)[j] + _hash(k, j, 85 + variant) % 2
            for i in range(w0):
                x, y = x0 + i + (2, 1, 0, 0, 1)[j], y0 + j
                if inside_tile(x, y) and tuple(img[y, x]) == K["tile"]:
                    img[y, x] = K.get("rub", K["tile_hi"])
    # Phase 2, Marketing: the polished floor's diagonal accent, thin stripes a step lighter at
    # 45 degrees across the tiles (never on a joint), a pair of the brand's teal every 224 pixels.
    if look and LOOKS[look].get("accent"):
        for y in range(WALL_FOOT + 2, FRONT - 1):
            for x in range(SIDE + 1, W - SIDE - 1):
                if (x - SIDE) % TILE[0] == 0 or (y - WALL_FOOT - 1) % TILE[1] == 0:
                    continue
                d = (x + y) % 224
                if d < 2 or 5 <= d < 6:
                    img[y, x] = K["accent"]
                elif (x + y) % 40 in (20, 21):
                    img[y, x] = K["tile_hi"]
    # Phase 3: a department's floor pattern (LOOKS[look]["pattern"]); flat steps, no dither.
    pat = LOOKS[look].get("pattern", "") if look else ""
    if pat:
        floor_pattern(img, pat, variant, K)
    # A few short cracks, each inside one tile: a step darker than the tile, a lighter lower edge.
    rug = RUG if pat == "rug" and variant != 3 else None
    for k in range(4):
        tx, ty = _hash(k, variant, 21) % 19, _hash(k, variant, 22) % 9
        x, y = SIDE + tx * TILE[0] + 6 + _hash(k, variant, 23) % 10, WALL_FOOT + 1 + ty * TILE[1] + 8 + _hash(k, variant, 24) % 8
        for i in range(6 + _hash(k, variant, 25) % 6):
            if y + 1 >= FRONT - 1 or (y - WALL_FOOT - 1) % TILE[1] > TILE[1] - 3:
                break
            # (floor 7's gate round 1: a crack drawn over the rug; a crack is the tiles')
            if rug is not None and rug[0] - 1 <= x + i < rug[1] + 1 and rug[2] - 1 <= y < rug[3] + 1:
                continue
            img[y, x + i] = K["tile_dark"]
            img[y + 1, x + i] = K["tile_hi"]
            if _hash(i, k, 26 + variant) % 3 == 0:
                y += 1
    # The side walls and the front edge: the frame's border (dark, a slate band, a lighter inner line).
    for x0, flip in ((0, False), (W - SIDE, True)):
        col = np.zeros((H, SIDE, 3), np.uint8)
        col[...] = K["void"]
        col[WALL_TOP:FRONT, 5:14] = K["trim"]
        col[WALL_TOP:FRONT, 4] = K["joint_dark"]
        col[WALL_TOP:FRONT, 13] = K["trim_hi"]
        col[WALL_TOP:FRONT, 14:16] = K["joint_dark"]
        img[:, x0:x0 + SIDE] = col[:, ::-1] if flip else col
    img[WALL_TOP - 2:WALL_TOP, 4:W - 4] = K["trim"]
    img[FRONT:, :] = K["void"]
    # What hangs on the wall. (Phase 2: a top of 0 stands the piece on the floor line, a tall
    # cabinet or a ring light; a piece that glows, HALO, lights the plaster round it in one flat
    # step.)
    # (phase 3: a department's base is drawn without them; each is a picture of its own,
    # hangings(), hung by game/room_view.gd only where nothing stands in front of it)
    if hang:
        for entry in decor[variant]:
            if entry[0] in wall:
                hang_one(img, entry, wall, look, K)
    return img


def hang_one(img: np.ndarray, entry: list, wall: dict, look: str, K: dict) -> tuple:
    """One wall piece [name, x of its middle, y of its top (0: on the floor line)] on the base `img`,
    with its halo if it glows. Returns the piece's own box (x0, y0, x1, y1)."""
    name, cx, top = entry
    pic = wall[name]
    if top == 0:
        top = WALL_FOOT - 1 - pic.shape[0]
    if look and name in HALO:
        if name == "brass-sconce" or name in HALO_ROUND:
            # (floor 7's gate round 1: a brass up-light washes the panelling above its cups more
            # than below; the bright band hugs the lamp, the wider lit wood runs up the wall)
            inner = LOOKS[look].get("halo_in", {}).get(HALO[name])
            halo(img, cx, top + pic.shape[0] // 2 - 4, pic.shape[1] / 2 + 6, pic.shape[0] / 2 + 8, LOOKS[look]["halo"][HALO[name]], K,
                 fringe=False, inner=LOOKS[look].get("sconce_in", inner), inner_r=0.62)
        elif name == "sconce":
            # (an up-light: a small wash above the cup, one step over the plaster, a short fringe)
            halo(img, cx, top + 1, 8.0, 6.0, LOOKS[look]["halo"][HALO[name]], K, fringe=True)
        elif name == "ring-light":
            # (floor 4's gate round 2: the softbox's glow round its lamp head, not a grey egg
            # round the whole stand; one flat step and a dithered fringe)
            halo(img, cx, top + 5, 14.0, 10.0, LOOKS[look]["halo"][HALO[name]], K, fringe=True)
        elif LOOKS[look].get("halo_rect"):
            # (floor 7's gate round 2: "screen halos are opaque flat ovals with stepped rims that read
            # as plates behind the screens": on the board a screen's two steps follow its own frame, a
            # rounded rectangle, the panelling's joints showing through both)
            halo_rect(img, cx - pic.shape[1] // 2, top, pic, LOOKS[look]["halo"][HALO[name]], LOOKS[look]["halo_in"][HALO[name]], K,
                      LOOKS[look]["halo_rect"])
        else:
            inner = LOOKS[look].get("halo_in", {}).get(HALO[name])
            halo(img, cx, top + pic.shape[0] // 2, pic.shape[1] / 2 + 7, pic.shape[0] / 2 + 6, LOOKS[look]["halo"][HALO[name]], K,
                 fringe=bool(LOOKS[look].get("halo_fringe")), inner=inner, box=(pic.shape[1] / 2, pic.shape[0] / 2))
    put(img, pic, cx - pic.shape[1] // 2, top)
    return cx - pic.shape[1] // 2, top, cx - pic.shape[1] // 2 + pic.shape[1], top + pic.shape[0]


def hangings(look: str, variant: int, plain: np.ndarray, wall: dict) -> tuple:
    """Phase 3 (floor 4's gate: "back-wall hangings collide with and draw over wall furniture"):
    each wall piece of a department's base as a picture of its own: what it changes on the plain
    base (the piece and its halo on the plaster), cut to its box, and where it goes. Returns
    ({path: picture}, [{"pic", "at", "span", "light"}]): `span` the piece's own columns (pixels),
    `light` its pool on the floor [x, y, hue, strength, half width] or None."""
    pics, rows = {}, []
    K = LOOKS[look]["C"]
    for i, entry in enumerate(LOOKS[look]["decor"][variant]):
        if entry[0] not in wall:
            continue
        one = plain.copy()
        x0, y0, x1, y1 = hang_one(one, entry, wall, look, K)
        diff = (one != plain).any(-1)
        ys, xs = np.where(diff)
        if len(ys) == 0:
            continue
        bx0, by0 = int(xs.min()), int(ys.min())
        bw, bh = -(-(int(xs.max()) + 1 - bx0) // 4) * 4, -(-(int(ys.max()) + 1 - by0) // 4) * 4
        pic = np.zeros((bh, bw, 4), np.uint8)
        sub = one[by0:by0 + bh, bx0:bx0 + bw]
        m = diff[by0:by0 + bh, bx0:bx0 + bw]
        pic[:sub.shape[0], :sub.shape[1], :3][m] = sub[m]
        pic[:sub.shape[0], :sub.shape[1], 3][m] = 255
        rel = f"room/{look}/hang-{variant}-{i}.png"
        pics[rel] = pic
        name, cx, _ = entry
        light = None
        if name in BASE_LIGHT:
            light = [cx, (y0 + y1) // 2] + BASE_LIGHT[name] + [max((x1 - x0) // 2, 22)]
        rows.append({"pic": rel, "at": [bx0, by0], "span": [x0, x1], "light": light})
    return pics, rows


def floor_pattern(img: np.ndarray, pat: str, variant: int, K: dict) -> None:
    """Phase 3: what makes a department's floor its own, drawn on its tiles (inside a tile, never
    on a joint, in the floor's own colours or a step of them; flat, no dither):
    - "perf" (the server room): two cold aisles of perforated panels (a hole every third pixel,
      the joint colour) across the room, and two cable cut-outs per base (a black brush slot with
      a few cable ends) on tiles away from the doors;
    - "rug" (the board): a deep red rug with a border in the middle of the lower floor (under the
      door's beam's end), its edge a dark line; not in a closet or a hall (the bare base)."""
    if pat in FLOOR_PATTERNS:
        FLOOR_PATTERNS[pat](img, variant, K)
        return
    x0, y0 = SIDE, WALL_FOOT + 1
    def tile_at(x: int, y: int) -> tuple:
        return (x - x0) // TILE[0], (y - y0) // TILE[1], (x - x0) % TILE[0], (y - y0) % TILE[1]
    if pat == "perf":
        aisles = (2, 6) if variant != 1 else (1, 5)
        for y in range(y0, FRONT - 1):
            for x in range(x0, W - SIDE):
                tx, ty, ix, iy = tile_at(x, y)
                # (floor 6's gate round 1: "the vent tiles read as a dot mesh, a violet dot screen in
                # the beam": a hole every third pixel was a regular dot grid. Now one aisle tile in two
                # is a vent panel: a grille of slots four pixels long, two apart, in rows four apart,
                # staggered, inside a frame of the panel's own colour, in the scuff tone #1B2E38, which
                # the violet beam takes flat with the tile, light.py)
                if ty in aisles and (tx + ty) % 2 == 0 and 5 <= ix <= TILE[0] - 5 and 5 <= iy <= TILE[1] - 5 \
                        and (iy - 5) % 4 == 0 and (ix - 5 + 3 * (((iy - 5) // 4) % 2)) % 6 < 4:
                    img[y, x] = K["tile_dark"]
                # (a raised panel's corner: one pixel of the bevel's light at each pedestal)
                if ix == 2 and iy == 2:
                    img[y, x] = K["tile_hi"]
        for k in range(2):
            tx = 3 + (_hash(k, variant, 91) % 6) + k * 9
            ty = 3 + _hash(k, variant, 92) % 4
            if ty in aisles:
                ty += 1
            cx, cy = x0 + tx * TILE[0] + 8, y0 + ty * TILE[1] + 11
            img[cy:cy + 5, cx:cx + 16] = rgb("#14121C")
            img[cy, cx:cx + 16] = rgb("#0B0E14")
            img[cy + 5, cx:cx + 16] = K["tile_hi"]
            for i, c in enumerate(("#2458A6", "#D9A51E", "#2458A6", "#56607A")):
                xx = cx + 3 + i * 3 + _hash(i, k, 93 + variant) % 2
                img[cy + 1:cy + 3, xx] = rgb(c)
    elif pat == "rug":
        # (not on the bare base: a closet's or a hall's inner walls cut it into stray red
        # corners; the gate's lesson "a pattern only where it reads")
        if variant == 3:
            return
        # (floor 7's gate round 1: "a flat dead rectangle, 19,000 pixels of one colour"; "it
        # overlaps the bookcase on the south wall"): seven tiles by three on the joints, as
        # Service's carpet, clear of what stands against the front wall; a crimson field woven
        # with a lattice of the dark (a rose at every crossing), a lit crimson band with a gold
        # thread, its lower and right side a step darker (light from the top left); no medallion
        # (a desk of the room's template stands on the middle and cut it into an arrow head).
        # Flat steps, no dither; the light pass tints it (light.py).
        rx0, rx1, ry0, ry1 = RUG
        w, h = rx1 - rx0, ry1 - ry0
        c = {k: rgb(v) for k, v in {"edge": "#14121C", "band": "#9E2A36", "band_lo": "#72301A", "gold": "#8A6A10",
                                     "line": "#3A2218", "field": "#5A1A26", "rose": "#9E2A36"}.items()}
        for y in range(ry0, ry1):
            for x in range(rx0, rx1):
                u, v = x - rx0, y - ry0
                ring = min(u, v, w - 1 - u, h - 1 - v)
                lower = (w - 1 - u) == ring or (h - 1 - v) == ring
                if ring == 0:
                    col = c["edge"]
                elif ring <= 6:
                    col = c["gold"] if ring == 3 else (c["band_lo"] if lower and ring <= 2 else c["band"])
                    # (a dark knot in the band every eight pixels along the thread)
                    if ring in (2, 4) and ((u if v == ring or h - 1 - v == ring else v) % 8) == 4:
                        col = c["line"]
                elif ring == 7:
                    col = c["line"]
                else:
                    col = c["field"]
                    if (u + v) % 12 == 4 or (u - v) % 12 == 4:
                        col = c["line"]
                    if (u + v) % 12 == 4 and (u - v) % 12 == 4:
                        col = c["rose"]
                img[y, x] = col


# Phase 4: a department's floor pattern drawn by its kit (kits_p4.py): name -> f(img, variant, K).
FLOOR_PATTERNS: dict = {}
# Phase 4: a department's wall pieces (the names and widths of decor-<look>, kits_p4.py).
LOOK_PIECE_NAMES: dict = {}
# Phase 4: the departments with a back-wall row of their own (wall-<look>-front), besides floors 5-7's.
WALLROW_LOOKS: set = set()
# Phase 4: per department more pictures made from its built ones, {path: f(pics)} (set piece, boss rug).
LOOK_EXTRA: dict = {}
# Phase 4 (floors 11-12): per department wall pieces made from its cut ones, {name: f(pieces)}.
LOOK_DECOR_EXTRA: dict = {}
# Phase 4 (floors 11-12): a department's own marks on its closet and hall wall face, {look: f(face, C)}.
INNER_DRAW: dict = {}


def runner(K: dict) -> np.ndarray:
    """Phase 3 (floor 5's gate round 1: the runner was baked into every base in the violet beam's own
    tone, so it read as a beam with no source, also in doorless boss rooms): a navy carpet runner of
    its own, darker than the floor, with dark edges and a dashed slate line inside each; a picture
    game/room_view.gd lays between the back and the front door when a room has both."""
    h = FRONT - (WALL_FOOT + 1)
    out = np.zeros((h, 56, 4), np.uint8)
    out[..., 3] = 255
    out[..., :3] = rgb("#18305C")
    out[:, 0, :3] = K["joint"]
    out[:, -1, :3] = K["joint"]
    for x in (3, 52):
        for y in range(h):
            if y % 4 < 2:
                out[y, x, :3] = rgb("#2B3140")
    return out


def rug(K: dict) -> np.ndarray:
    """Phase 3 (floor 5's gate round 2: "the boss room is nearly bare, a big empty grey grid"): the
    waiting area's carpet, seven tiles by three: the runner's navy woven with a lattice of the
    joint's dark (a diamond every twelve pixels, one-pixel lines, no dither), inside a slate band
    between two dark lines; game/room_view.gd lays it in a Service boss room (which has no runner:
    it has no door pair). A flat navy field this size read as a blue tarp."""
    w, h = 7 * TILE[0], 3 * TILE[1]
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 3] = 255
    navy, dark, slate = rgb("#18305C"), K["joint"], rgb("#2B3140")
    out[..., :3] = navy
    for y in range(h):
        for x in range(w):
            if (x + y) % 12 == 0 or (x - y) % 12 == 0:
                out[y, x, :3] = dark
    out[:3, :, :3] = slate
    out[-3:, :, :3] = slate
    out[:, :3, :3] = slate
    out[:, -3:, :3] = slate
    for k in (0, 3):
        out[k, k:w - k, :3] = dark
        out[h - 1 - k, k:w - k, :3] = dark
        out[k:h - k, k, :3] = dark
        out[k:h - k, w - 1 - k, :3] = dark
    return out


# Phase 2 (floor 4's gate): what hangs on a department's closet or hall wall besides the clock.
WALL_A = {"open": "window", "hr": "sunset", "marketing": "stickies-b", "service": "cork", "server": "patch", "board": "painting"}
# (phase 3: more pieces for a department's inner walls, wall-a-1.png, wall-a-2.png, which
# game/room_view.gd takes in turn, so a closet's faces do not repeat one picture)
WALL_A_MORE = {"marketing": ["chart-small", "stickies-c"]}
# (phase 3: a department's closet piece at its own size, [width, height], from its raw cut)
WALL_A_FIT = {"board": [20, 16]}
# Phase 2: the wall pieces that glow, and the hue of their light (LOOKS[look]["halo"]: the plaster's lit step per hue).
HALO = {"tv": "cyan", "neon-heart": "pink", "screen-play": "cyan", "ring-light": "white", "sconce": "amber",
        # (phase 3)
        "queue-display": "amber", "screen-dash": "cyan", "screen-graph": "cyan", "status": "cyan", "brass-sconce": "amber", "screen-pie": "cyan"}
# Phase 2, round 2: what on a department's wall throws light on the floor too ([hue, strength] of
# the game's light, light.json look_geo base_lights; game/stylea/glow_view.gd): its pool at the
# wall's foot under it. A window gives a faint cool light (the night city), a lamp a warm one.
BASE_LIGHT = {"tv": ["cyan", 0.9], "screen-play": ["cyan", 0.8], "neon-heart": ["pink", 0.7], "ring-light": ["cyan", 0.5],
              "sconce": ["amber", 1.0], "window": ["cyan", 0.35], "window-wide": ["cyan", 0.4],
              # (phase 3: floors 5-7)
              "queue-display": ["amber", 0.8], "screen-dash": ["cyan", 0.9],
              "screen-graph": ["cyan", 0.9], "status": ["cyan", 0.6], "patch": ["cyan", 0.45],
              "screen-pie": ["cyan", 0.8]}
# (floor 7's gate round 1: "a muddy half-disc under the sconce, a boxy patch at the skirting": the
# brass sconce is an up-light, its light is the wash on the panelling above it; the room's floor
# light is the standing lamp's cone)
# (floor 5's gate round 1: the blinds and the curtains throw no light: a night window behind them
# is no source in sight; a pool under them read as light from nowhere)


# (phase 4: a wall lamp of floors 8-10 whose light is a wash round it as the brass sconce's, not a frame)
HALO_ROUND: set = set()


def halo(img: np.ndarray, cx: int, cy: int, rx: float, ry: float, lit: tuple, K: dict, fringe: bool = False,
         inner: tuple | None = None, box: tuple | None = None, inner_r: float = 0.0) -> None:
    """The plaster round a glowing wall piece one flat step lighter (`lit`); only the wall's
    plaster tones change (not the skirting, not another piece). `inner` (phase 3): a second, lighter
    step in a band of three pixels round the piece's own box (`box`: its half width and height)."""
    plaster = {K["wall"], K["wall_mid"], K["wall_worn"]}
    for y in range(max(WALL_TOP, int(cy - ry - 2)), min(WALL_FOOT - 8, int(cy + ry + 3))):
        for x in range(max(SIDE, int(cx - rx - 2)), min(W - SIDE, int(cx + rx + 3))):
            if tuple(int(v) for v in img[y, x]) not in plaster:
                continue
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            # (round 2 of the gate: one flat step, no checker edge; a lamp's wash a one-pixel fringe)
            if d < 0.9 or (fringe and d < 1.15 and (x + y) % 2 == 0):
                img[y, x] = lit
                if inner is not None and box is not None and max(abs(x + 0.5 - cx) - box[0], abs(y + 0.5 - cy) - box[1]) <= 3.0:
                    img[y, x] = inner
                # (phase 3: or an inner ellipse, `inner_r` of the halo's size: a lamp's own bright wash)
                if inner is not None and inner_r > 0.0 and d < inner_r * inner_r:
                    img[y, x] = inner


def halo_rect(img: np.ndarray, x: int, y: int, pic: np.ndarray, lit: tuple, inner: tuple, K: dict, pads: list) -> None:
    """Phase 3, the board: a glowing wall piece's halo as two flat steps that follow its own frame:
    the rows of the picture at least half its widest (the screen, not a thin stand under it), its
    box grown by `pads` [inner band, outer band, the outer band's corner radius] pixels; only the
    wall's plaster tones change (the panelling's joints and the skirting stay)."""
    plaster = {K["wall"], K["wall_mid"], K["wall_worn"]}
    solid = pic[..., 3] > 0
    widths = solid.sum(1)
    rows = np.where(widths >= widths.max() / 2)[0]
    cols = np.where(solid[rows].any(0))[0]
    bx0, bx1 = x + int(cols.min()), x + int(cols.max()) + 1
    by0, by1 = y + int(rows.min()), y + int(rows.max()) + 1
    p_in, p_out, rad = pads
    for yy in range(max(WALL_TOP, by0 - p_out), min(WALL_FOOT - 8, by1 + p_out)):
        for xx in range(max(SIDE, bx0 - p_out), min(W - SIDE, bx1 + p_out)):
            if tuple(int(v) for v in img[yy, xx]) not in plaster:
                continue
            dx = max(bx0 - xx, xx - (bx1 - 1), 0)
            dy = max(by0 - yy, yy - (by1 - 1), 0)
            # (the outer band's corners rounded: a pixel beyond both edges by more than the radius allows)
            if dx > p_out or dy > p_out:
                continue
            cdx, cdy = max(dx - (p_out - rad), 0), max(dy - (p_out - rad), 0)
            if cdx * cdx + cdy * cdy > rad * rad:
                continue
            img[yy, xx] = inner if max(dx, dy) <= p_in else lit


def put(img: np.ndarray, s: np.ndarray, x: int, y: int) -> None:
    h, w = s.shape[:2]
    m = s[..., 3] > 0
    img[y:y + h, x:x + w][m] = s[..., :3][m]


# ---------------------------------------------------------------- doors and the front strip

# The way on, from the dark of the wall to the light in the opening (flat steps, no dither).
# (7: the dark a step in from the opening; 8 and 9: the light's own floor tones, art/stylea/palette.py LIGHT)
V = [rgb(c) for c in ("#0B0E14", "#24163F", "#3F2578", "#6B3FD8", "#B14DFF", "#D9B0FF", "#0B0E14", "#14121C", "#624C8C", "#9558C0")]
DOOR = {k: rgb(v) for k, v in {"frame": "#53595E", "post_hi": "#828C91", "leaf": "#3A3F4E", "leaf_hi": "#415161", "leaf_lo": "#2B3140", "panel": "#56607A", "lock": "#E5484D", "lock_lo": "#9E2A36"}.items()}


def side_door(open_: bool) -> np.ndarray:
    """The door in the left wall (16 x 44; the right one is this mirrored), seen from above in
    the wall's thickness: a frame (a post at each end of the opening), a sill on the room's
    side, and between the posts either the leaf (two recessed panels and the lock) or, open, the
    way through: dark inside, with one lit edge of floor at the sill, where the light of the way
    on reaches (the gate's round 5: "flat colour bars, neon strips, not openings")."""
    s = np.zeros((44, 16, 4), np.uint8)
    s[..., 3] = 255
    s[..., :3] = INK
    # The posts: four rows each, lit from the top left.
    for y0 in (0, 39):
        s[y0 + 1:y0 + 4, 1:15, :3] = DOOR["frame"]
        s[y0 + 1, 1:15, :3] = DOOR["post_hi"]
        s[y0 + 3, 1:15, :3] = DOOR["leaf_hi"]
    # The sill: two columns on the room's side.
    s[5:39, 14, :3] = DOOR["leaf_hi"]
    s[5:39, 15, :3] = DOOR["leaf_lo"]
    if open_:
        for x in range(1, 14):
            s[5:39, x, :3] = V[(0, 0, 0, 0, 0, 0, 0, 0, 7, 7, 1, 1, 8, 9)[x]]
    else:
        s[5:39, 1:3, :3] = V[0]
        s[5:39, 3:13, :3] = DOOR["leaf"]
        s[5:39, 3, :3] = DOOR["leaf_hi"]
        s[5:39, 12, :3] = DOOR["leaf_lo"]
        s[5:39, 13, :3] = INK
        for y0, y1 in ((7, 20), (24, 37)):
            s[y0:y1, 5:11, :3] = DOOR["leaf_lo"]
            s[y0 + 1:y1, 6:11, :3] = DOOR["panel"]
            s[y1 - 1, 6:11, :3] = DOOR["leaf_hi"]
        s[21:23, 3:13, :3] = INK
        s[20:24, 10:13, :3] = DOOR["lock_lo"]
        s[21:23, 11, :3] = DOOR["lock"]
    return s


def front_door(open_: bool) -> np.ndarray:
    """The door in the front strip (48 x 8): we look down on the front wall's top. A post at
    each end, the sill along the room's side, and between the posts the leaf's top edge with its
    lock or, open, the way through: one lit edge of floor at the sill, dark below it."""
    s = np.zeros((8, 48, 4), np.uint8)
    s[..., 3] = 255
    s[..., :3] = INK
    for x0 in (0, 43):
        s[1:8, x0 + 1:x0 + 4, :3] = DOOR["frame"]
        s[1:8, x0 + 1, :3] = DOOR["post_hi"]
        s[1:8, x0 + 3, :3] = DOOR["leaf_hi"]
    s[0, 5:43, :3] = DOOR["leaf_lo"]
    s[1, 5:43, :3] = DOOR["leaf_hi"]
    if open_:
        for y in range(2, 8):
            s[y, 5:43, :3] = V[(0, 0, 9, 8, 1, 7, 0, 0)[y]]
    else:
        s[2:, 5:43, :3] = DOOR["leaf"]
        s[2, 5:43, :3] = DOOR["leaf_hi"]
        s[4:, 7:22, :3] = DOOR["panel"]
        s[4:, 26:41, :3] = DOOR["panel"]
        s[4, 7:22, :3] = DOOR["leaf_lo"]
        s[4, 26:41, :3] = DOOR["leaf_lo"]
        s[2:, 23:25, :3] = INK
        s[3:6, 21:27, :3] = DOOR["lock_lo"]
        s[4, 22:26, :3] = DOOR["lock"]
    return s


def front_wall(look: str = "") -> np.ndarray:
    """The front wall's top edge along the bottom of the screen (640 x 8)."""
    C = LOOKS[look]["C"] if look else globals()["C"]
    s = np.zeros((8, W, 4), np.uint8)
    s[..., 3] = 255
    s[..., :3] = C["void"]
    s[0, :, :3] = C["joint_dark"]
    s[1, :, :3] = C["trim_hi"]
    s[2:6, :, :3] = C["trim"]
    return s


# ---------------------------------------------------------------- furniture

def furniture() -> dict:
    """Every piece at 4/3 of the game's sprite (so it covers the same obstacle), bottom centre on
    bottom centre. {path under stylea/: picture}."""
    out = {}
    ws, ws_back, cab_copier, printer, planter, table = pieces("furniture-room", 6, 3)
    out["room/workstation.png"] = spill(spill(canvas(finish(fit(ws, 116)), 116, 56), 21, 14, "cyan"), 84, 14, "amber")
    out["room/workstation-back.png"] = canvas(finish(fit(ws_back, 116)), 116, 56)
    # The copy corner: the cabinet and copier with the printer's cupboard against them.
    corner = beside([cab_copier, printer])
    out["room/copier-station.png"] = canvas(finish(fit(corner, 108)), 108, 60)
    # The planter: the game's is a short box; the sheet's long one with its middle taken out.
    half = 29
    short = np.concatenate([planter[:, :half], planter[:, -half:]], axis=1)
    out["room/planter.png"] = canvas(finish(fit(short, 52)), 52, 56)
    out["room/meeting-table.png"] = canvas(finish(fit(table, 124)), 124, 52)
    try:
        desk, desk_b, desk_back, cabinet, cooler, copier, printer_s, plant, plant_small = pieces("furniture-wall", 9, 3)
    except SystemExit as e:
        print(f"  {e}")
        return out
    out["room/desk.png"] = spill(canvas(finish(fit(desk, 56)), 56, 52), 18, 14, "cyan")
    out["room/desk-b.png"] = spill(canvas(finish(fit(desk_b, 56)), 56, 52), 18, 15, "amber")
    out["room/desk-back.png"] = canvas(finish(fit(desk_back, 56)), 56, 52)
    # (the sheet's tall pieces lose rows only: the wall they stand against is 75 rows high)
    out["room/cabinet.png"] = canvas(finish(fit(cabinet, 24, 42)), 28, 44)
    out["room/cooler.png"] = canvas(finish(fit(cooler, 22, 48)), 24, 48)
    out["room/copier.png"] = canvas(finish(fit(copier, 44, 46)), 44, 48)
    out["room/printer.png"] = canvas(finish(fit(printer_s, 34, 44)), 36, 44)
    out["room/plant.png"] = canvas(finish(fit(plant, 28, 48)), 28, 48)
    out["room/plant-small.png"] = canvas(finish(fit(plant_small, 20, 28)), 20, 28)
    return out


# A desk top under a lit screen: what its beige steps become (docs/reference/style-a.md section 4:
# flat steps, no dither on a prop).
SPILL = {
    "amber": {"#E0CBA3": "#FFE4C8", "#C8B48E": "#E9C46A", "#F6C8A0": "#FFE4C8", "#937A5D": "#C89440", "#B88466": "#C89440"},
    "cyan": {"#E0CBA3": "#DCE6EC", "#C8B48E": "#99AFBA", "#F6C8A0": "#DCE6EC", "#937A5D": "#5F828D", "#B88466": "#85A2AB"},
}


def spill(s: np.ndarray, sx: int, sy: int, hue: str) -> np.ndarray:
    """The screen at (sx, sy) of a desk picture throws its light on the desk top in front of it:
    the beige within a flat ellipse under the monitor takes the hue's step (the quality gate of
    29 Dec, round 3: "a soft amber or cyan spill on the desk top")."""
    out = s.copy()
    table = {rgb(a): rgb(b) for a, b in SPILL[hue].items()}
    h, w = s.shape[:2]
    for y in range(h):
        for x in range(w):
            if s[y, x, 3] == 0:
                continue
            if ((x - sx) / 15.0) ** 2 + ((y - (sy + 12)) / 6.5) ** 2 < 1.0:
                c = tuple(int(v) for v in s[y, x, :3])
                if c in table:
                    out[y, x, :3] = table[c]
    return out


# Phase 2: a department's own furniture, by path (stylea/room/<look>/<piece>.png): the same size
# as the Helpdesk's piece it replaces, so it covers the same obstacle (game/prop_layer.gd and
# game/room_view.gd look there first). Per look: [the piece's file, its width, height] in the
# order of its generated sheet (src/furniture-<look>.jpg, three rows of one).
LOOK_FURNITURE = {
    "open": [("workstation", 116, 56), ("workstation-back", 116, 56), ("meeting-table", 124, 52)],
    # (HR's interview table came narrow for the meeting table's 124: it stands in the planter's
    # 52 x 56; the waiting bench, the sheet's second piece, is not used: None)
    "hr": [("planter", 52, 56), (None, 0, 0), ("copier-station", 108, 60)],
    "marketing": [("meeting-table", 124, 52), ("copier-station", 108, 60), ("planter", 52, 56)],
    # (phase 3: every one of the templates' five pieces, in the sheet's reading order: two, two, one)
    "service": [("workstation", 116, 56), ("workstation-back", 116, 56), ("copier-station", 108, 60), ("planter", 52, 56), ("meeting-table", 124, 52)],
    "server": [("workstation", 116, 56), ("workstation-back", 116, 56), ("copier-station", 108, 60), ("planter", 52, 56), ("meeting-table", 124, 52)],
    "board": [("workstation", 116, 56), ("workstation-back", 116, 56), ("copier-station", 108, 60), ("planter", 52, 56), ("meeting-table", 124, 52)],
}
# (phase 3: how far apart two parts of one piece may stand on a sheet, and the sheet's order)
LOOK_FURNITURE_JOIN = {"marketing": 18, "service": 14, "server": 12, "board": 16}
LOOK_FURNITURE_ORDER = {"service": "rows", "server": "rows", "board": "rows"}
# Phase 3: the back-wall row and the corners of a department (game/room_view.gd BACK_WALL_DECOR,
# CORNER_DECOR, and the wall obstacles' desks and cabinets), by path as the template's pieces:
# [file, width, height] of the Helpdesk's piece it stands in for, in the order of wall-<look>.
# The water cooler stays the Helpdesk's: it is read (main.gd: "facts or jokes").
LOOK_WALLROW = [("desk", 56, 52), ("desk-b", 56, 52), ("desk-back", 56, 52), ("cabinet", 28, 44),
                ("copier", 44, 48), ("printer", 36, 44), ("plant", 28, 48), ("plant-small", 20, 28)]


LOOK_FURNITURE_PITCH = {}
# (the desk tops' beige lay between two palette beiges and came out in blotches of both: the
# lighter peach ones are not used for a department's furniture)
FURNITURE_DROP = ["#F6C8A0", "#FFE4C8"]
# (Marketing's white plinth came speckled with desk beige)
FURNITURE_DROP_LOOK = {"marketing": ["#E0CBA3", "#C8B48E"]}


def look_furniture(look: str) -> dict:
    """A department's furniture from its sheet, each at the size of the piece it replaces (its
    width; its height by the same factor, no taller than the piece, on a canvas of the piece's size)."""
    # (phase 4: a department whose template pieces are made by its kit, LOOK_EXTRA, has none here)
    if not LOOK_FURNITURE[look]:
        return {}
    try:
        # (Marketing's sofa stands apart from its coffee table, the display from its banner: one piece each)
        got = pieces(f"furniture-{look}", len(LOOK_FURNITURE[look]), LOOK_FURNITURE_JOIN.get(look, 3), order=LOOK_FURNITURE_ORDER.get(look, "halves3"),
                     pitch=LOOK_FURNITURE_PITCH.get(look, 0.0), smooth=5)
    except SystemExit as e:
        raise SystemExit(f"{e}: generate the department's sheets (gen.sh) before building")
    out = {}
    for (name, w, h), p in zip(LOOK_FURNITURE[look], got):
        if name is None:
            continue
        out[f"room/{look}/{name}.png"] = _fit_piece(p, w, h, LOOK_TALL.get(look, {}).get(name, 0), FURNITURE_DROP + FURNITURE_DROP_LOOK.get(look, []))
    if look == "server" and "room/server/workstation.png" in out:
        # (and a second picture with other lights, the racks' blink: game/prop_layer.gd swaps the
        # two on the tick)
        racks = out["room/server/workstation.png"]
        blink = racks.copy()
        rack_fronts(racks, [(7, 14, 41, 64), (59, 14, 93, 64)])
        rack_fronts(blink, [(7, 14, 41, 64), (59, 14, 93, 64)], phase=1)
        out["room/server/workstation-blink.png"] = blink
    if look == "server" and "room/server/workstation-back.png" in out:
        # (floor 6's gate round 1: "the inside of the open racks is noisy, painterly mush with no
        # clear 3-step forms, next to clean closed racks": drawn by rule inside each door frame)
        cabinet_inside(out["room/server/workstation-back.png"], [(5, 12, 44, 66), (57, 12, 96, 66)])
    return out


def cabinet_inside(s: np.ndarray, boxes: list) -> None:
    """Phase 3 (floor 6's gate round 1): an open server cabinet's inside drawn by rule: the dark
    back, a mounting rail down each side (its lit and its shaded column), four rack units in flat
    bands (a lit top edge, the body, a shade row; a slot and two status lights at the right end)
    with the dark between them, and three patch cables in clean lines of one pixel and its shade
    step, from a unit's port down the inside and out at the bottom. Flat palette steps only."""
    c = {k: rgb(v) for k, v in {"back": "#14121C", "back2": "#1E2230", "rail": "#415161", "rail_lo": "#2B3140",
                                 "hi": "#56607A", "body": "#3A3F4E", "lo": "#2B3140", "slot": "#1E2230",
                                 "cy": "#2DE2C4", "gr": "#9BE564", "am": "#FFD84A",
                                 "c1": "#C89440", "c1s": "#86523A", "c2": "#4DA3FF", "c2s": "#2458A6",
                                 "c3": "#2DE2C4", "c3s": "#12A5B0"}.items()}
    for b, (x0, y0, x1, y1) in enumerate(boxes):
        s[y0:y1, x0:x1, :3] = c["back"]
        s[y0:y1, x0:x1, 3] = 255
        # (the back a step lighter in its lower half: the cabinet is deep, its floor lit from the room)
        s[y0 + (y1 - y0) * 2 // 3:y1, x0 + 3:x1 - 3, :3] = c["back2"]
        for x, col in ((x0 + 1, "rail"), (x0 + 2, "rail_lo"), (x1 - 3, "rail"), (x1 - 2, "rail_lo")):
            s[y0:y1, x, :3] = c[col]
        units = [(y0 + 3, 6), (y0 + 13, 8), (y0 + 25, 6), (y0 + 35, 6)]
        for u, (uy, uh) in enumerate(units):
            s[uy, x0 + 3:x1 - 3, :3] = c["hi"]
            s[uy + 1:uy + uh - 1, x0 + 3:x1 - 3, :3] = c["body"]
            s[uy + uh - 1, x0 + 3:x1 - 3, :3] = c["lo"]
            s[uy + uh // 2, x0 + 6:x0 + 6 + 8 + _hash(u, b, 41) % 8, :3] = c["slot"]
            for k in range(2):
                n = _hash(u, b * 5 + k, 43) % 6
                s[uy + uh // 2, x1 - 6 - 3 * k, :3] = c["am"] if n == 0 else c["gr"] if n < 3 else c["cy"]
        # Three cables: from a port on a unit straight down the inside, out at the bottom with a bend.
        for k, (ux, ui, name, bend) in enumerate(((x0 + 9, 0, "c1", 1), (x0 + 15, 1, "c2", -1), (x1 - 12, 2, "c3", 1))):
            ux += _hash(k, b, 47) % 3
            top = units[ui][0] + units[ui][1] // 2 + 1
            for y in range(top, y1 - 4):
                s[y, ux, :3] = c[name]
                s[y, ux + 1, :3] = c[name + "s"]
            for i in range(4):
                x = ux + bend * (i + 1)
                s[y1 - 4 + i, x, :3] = c[name]
                s[y1 - 4 + i, x + 1, :3] = c[name + "s"]


def lit_console(s: np.ndarray) -> np.ndarray:
    """Phase 3 (floor 6's gate round 1: "the server room has no focal light"): the set piece's
    console screen on (the room's focal light, light.json: its cone): the dark teal glass in the top
    rows goes to the lit screens' cyan, its glare to their pale cyan, with two lines of text."""
    out = s.copy()
    lit = {"#2D4A54": "#12A5B0", "#315E70": "#12A5B0", "#284350": "#0C5F6B", "#5F828D": "#2DE2C4", "#99AFBA": "#A8F0FF"}
    top = out[:12]
    rows = []
    for y in range(top.shape[0]):
        for x in range(top.shape[1]):
            if top[y, x, 3] == 0:
                continue
            h = "#%02X%02X%02X" % tuple(int(v) for v in top[y, x, :3])
            if h in lit:
                top[y, x, :3] = rgb(lit[h])
                rows.append((y, x))
    if rows:
        ys = sorted({y for y, _ in rows})
        for y in ys[1:3]:
            xs = sorted(x for yy, x in rows if yy == y)
            for x in xs[1:max(2, len(xs) * 2 // 3)]:
                top[y, x, :3] = rgb("#A8F0FF") if y == ys[1] else rgb("#2DE2C4")
    return out


def server_grille(K: dict) -> np.ndarray:
    """Phase 3 (floor 6's gate round 1: "the boss room is bare, a placeholder arena"): the server
    room's cold aisle, seven tiles by three, laid in the lower middle of its boss room as Service's
    carpet is (game/room_view.gd, walk-through decor): a steel frame round open floor grilles, each
    panel on the floor's joints a grate of slots in the darkest teal, the panels' bevel lit, and a
    dashed amber safety line just inside the frame along the two long sides. Flat, no dither."""
    w, h = 7 * TILE[0], 3 * TILE[1]
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 3] = 255
    # (the grate a step under the floor's tile, its slots one more: a black field read as a hole)
    deep, slot, hi, joint = rgb("#1B2E38"), rgb("#15242D"), rgb("#284350"), rgb("#15242D")
    frame, frame_hi, frame_lo, line = rgb("#3A3F4E"), rgb("#56607A"), rgb("#2B3140"), rgb("#C89440")
    out[..., :3] = deep
    for y in range(h):
        for x in range(w):
            ix, iy = x % TILE[0], y % TILE[1]
            if ix == 0 or iy == 0:
                out[y, x, :3] = joint
            elif ix == 1 or iy == 1:
                out[y, x, :3] = hi
            elif 4 <= ix <= TILE[0] - 4 and 4 <= iy <= TILE[1] - 4 and (iy - 4) % 3 == 0 and (ix - 4) % 4 < 3:
                out[y, x, :3] = slot
    # the frame: four pixels of steel, lit on its top and left edge, shaded on its bottom and right
    out[:4, :, :3] = frame
    out[-4:, :, :3] = frame
    out[:, :4, :3] = frame
    out[:, -4:, :3] = frame
    out[0, :, :3] = frame_hi
    out[:, 0, :3] = frame_hi
    out[-1, :, :3] = frame_lo
    out[:, -1, :3] = frame_lo
    out[3, 3:w - 3, :3] = frame_lo
    out[h - 4, 3:w - 3, :3] = frame_hi
    for y in (6, h - 7):
        for x in range(8, w - 8):
            if (x - 8) % 8 < 3:
                out[y, x, :3] = line
    return out


def rack_fronts(s: np.ndarray, boxes: list, phase: int = 0) -> None:
    """Phase 3: a server rack's front drawn by rule inside its door frame (the generated glass came
    as a speckle of five greys with no lights): server units of five rows (a lit top edge, the body,
    a dark gap), a vent slot and two status lights at each unit's right end, cyan or green, one in
    nine amber. Flat palette steps, inside the frame only. `phase` 1: the blink's other picture."""
    c = {k: rgb(v) for k, v in {"hi": "#415161", "body": "#2B3140", "slot": "#1E2230", "gap": "#14121C",
                                 "cy": "#2DE2C4", "cy2": "#00E5FF", "gr": "#9BE564", "am": "#FFD84A"}.items()}
    for b, (x0, y0, x1, y1) in enumerate(boxes):
        for u, y in enumerate(range(y0, y1 - 4, 5)):
            s[y, x0:x1, :3] = c["hi"]
            s[y + 1:y + 4, x0:x1, :3] = c["body"]
            s[y + 4, x0:x1, :3] = c["gap"]
            s[y + 2, x0 + 3:x0 + 3 + 8 + _hash(u, b, 11) % 9, :3] = c["slot"]
            for k in range(2):
                n = _hash(u, b * 7 + k, 13) % 9
                led = c["am"] if n == 0 else c["gr"] if n < 4 else (c["cy"] if k == 0 else c["cy2"])
                # (the blink's picture: one light in three off, the activity lights (the left of
                # each pair) another colour; the same units and slots)
                if phase and _hash(u, b * 7 + k, 17) % 3 == 0:
                    led = c["body"]
                elif phase and k == 1:
                    led = c["gr"] if led != c["gr"] else c["cy2"]
                s[y + 2, x1 - 4 - 3 * k, :3] = led
        s[y0:y1, x0:x1, 3] = 255


# Phase 3: a department piece that is taller than the Helpdesk's (a pair of server racks on a
# double desk's footprint) keeps the footprint's whole width and is brought to at most this many
# rows by dropping the rows that change least (a rack's repeated units), never narrower: a narrow
# picture on a wide obstacle left an invisible wall beside it.
LOOK_TALL = {
    # (the back-wall row's pieces at most 48: the HUD band covers the wall above that, floor 5's gate)
    "server": {"workstation": 72, "workstation-back": 72, "copier-station": 68, "planter": 64, "cabinet": 48, "copier": 48},
    "board": {"planter": 72, "plant": 56, "cabinet": 48},
    "service": {"planter": 64, "plant": 52},
}


def _fit_piece(p: np.ndarray, w: int, h: int, tall: int, drop: list) -> np.ndarray:
    """A piece at the width `w` of the piece it replaces: no taller than `h` (narrower if it must,
    the phase-2 rule), or with `tall` that whole width and at most `tall` rows."""
    if tall:
        nat = round(p.shape[0] * w / p.shape[1])
        hh = min(nat, tall)
        f = fit(p, w, hh)
        return canvas(finish(f, drop=drop), w, max(h, -(-hh // 4) * 4))
    f = fit(p, w)
    if f.shape[0] > h:
        f = fit(p, round(p.shape[1] * h / p.shape[0]), h)
    return canvas(finish(f, drop=drop), w, h)


def look_wallrow(look: str) -> dict:
    """Phase 3: a department's back-wall row and corner pieces from its sheet (wall-<look>), each
    at the size of the Helpdesk's piece (its width, no taller than the piece; on its canvas)."""
    if look not in ("service", "server", "board") and look not in WALLROW_LOOKS:
        return {}
    try:
        # (floor 5's gate round 1: the first sheets drew the service desk and the server room's
        # wall row at a 45-degree angle; wall-<look>-front draws them square to the viewer)
        sheet_name = f"wall-{look}-front" if any(SRC.glob(f"wall-{look}-front.*")) else f"wall-{look}"
        got = pieces(sheet_name, len(LOOK_WALLROW), 3, smooth=3)
    except SystemExit as e:
        raise SystemExit(f"{e}: generate the department's sheets (gen.sh) before building")
    out = {}
    for (name, w, h), p in zip(LOOK_WALLROW, got):
        drop = FURNITURE_DROP + LOOK_PIECE_DROP.get(look, {}).get(name, [])
        if name in LOOK_PIECE_FROM.get(look, {}):
            # (floor 7's gate round 1: the orchid on its thin stand came out of the cut as a ghost,
            # a dark body with a white blob over it, in both front corners: the sheet's palm in its
            # brass pot instead, small)
            p = got[[n for n, _, _ in LOOK_WALLROW].index(LOOK_PIECE_FROM[look][name])]
        out[f"room/{look}/{name}.png"] = _fit_piece(p, w, h, LOOK_TALL.get(look, {}).get(name, 0), drop)
    return out


# (phase 3: a corner piece cut from another piece of the sheet, LOOK_WALLROW's names)
LOOK_PIECE_FROM = {"board": {"plant-small": "plant"}}


# Phase 3 (floor 7's gate round 1: "the room has no focal light"): the board's standing lamp, drawn
# here (a small thing, style-a.md section 8): a brass floor lamp with a cream shade lit from inside,
# its lower rim the brightest; game/room_view.gd stands it in the back-wall row of every board room
# (A_SET) and light.json gives it the cone a Service kiosk throws, in amber.
def floor_lamp() -> np.ndarray:
    rows = [
        "....oooooooo....",
        "...occcccccco...",
        "...oscccccclo...",
        "..oscccccccclo..",
        "..oscccccccclo..",
        ".oscccccccccclo.",
        ".owwwwwwwwwwwwo.",
        "..oooooobboooo..",
        ".......obbo.....",
    ] + [".......obdo....."] * 28 + [
        "......obbddo....",
        "....oobbbbddoo..",
        "...obbbbbbbbddo.",
        "...oooooooooooo.",
    ]
    col = {"o": "#14121C", "c": "#E9C46A", "s": "#C89440", "l": "#FFF2A8", "w": "#FFF2A8", "b": "#C89440", "d": "#8A6A10"}
    out = np.zeros((len(rows), 16, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r[:16]):
            if ch in col:
                out[y, x, :3] = rgb(col[ch])
                out[y, x, 3] = 255
    return canvas(out, 16, 44)


# (a desk lamp's light came as a pale green cone on the desk top: a light is the room's, not the
# picture's; the shade keeps its own green)
LOOK_PIECE_DROP = {"service": {"desk-b": ["#9BE564", "#D6F5A0", "#E8F5C8", "#A8B34A"]},
                   "board": {"desk-b": ["#9BE564", "#D6F5A0", "#E8F5C8", "#A8B34A"]}}


# Phase 3 (floor 4's gate round 2: Marketing's template rooms still stood the Helpdesk's double
# desk with beige monitors): a department's own double desk, front and back, from a sheet of two
# (src/workstation-<look>.*), at the Helpdesk's footprint.
LOOK_WORKSTATION = {"marketing": "workstation-marketing"}


def look_workstation(look: str) -> dict:
    if look not in LOOK_WORKSTATION:
        return {}
    try:
        got = pieces(LOOK_WORKSTATION[look], 2, 3, smooth=5)
    except SystemExit as e:
        raise SystemExit(f"{e}: generate the department's sheets (gen.sh) before building")
    out = {}
    drop = FURNITURE_DROP + FURNITURE_DROP_LOOK.get(look, [])
    for name, p in zip(("workstation", "workstation-back"), got):
        f = fit(p, 116)
        if f.shape[0] > 56:
            f = fit(p, round(p.shape[1] * 56 / p.shape[0]), 56)
        out[f"room/{look}/{name}.png"] = canvas(finish(f, drop=drop), 116, 56)
    # (and the single desks of the back-wall row by rule: the double desk's halves, each brought
    # to the Helpdesk's 56 x 52 and outlined again; the left half is `desk`, the right one, with
    # the mug, `desk-b`, the back's left half `desk-back`)
    front, back = got
    for name, src, side in (("desk", front, 0), ("desk-b", front, 1), ("desk-back", back, 0)):
        w = src.shape[1] // 2
        half = src[:, :w + 1] if side == 0 else src[:, w - 1:]
        f = fit(crop(half), 56)
        if f.shape[0] > 52:
            f = fit(half, round(half.shape[1] * 52 / half.shape[0]), 52)
        out[f"room/{look}/{name}.png"] = canvas(finish(f, drop=drop), 56, 52)
    return out


def companions() -> dict:
    """What stands with the kit's desks in style A (view only, no obstacle: game/room_view.gd
    and game/prop_layer.gd place them): an office chair from behind, from the front and from
    the side, a partition post and a partition panel, as the frame has them with its desks."""
    try:
        chair_b, chair_f, chair_s, post, panel, _bin = pieces("chairs", 6, 3)
    except SystemExit as e:
        print(f"  {e}")
        return {}
    return {
        "room/chair-back.png": canvas(finish(fit(chair_b, 24))),
        "room/chair-front.png": canvas(finish(fit(chair_f, 24))),
        "room/chair-side.png": canvas(finish(fit(chair_s, 24))),
        "room/post.png": canvas(finish(fit(post, 10, 52))),
        "room/panel.png": canvas(finish(fit(panel, 52, 40))),
    }


def lit(s: np.ndarray) -> np.ndarray:
    """A note's look while the player stands at it: its ink outline turned light."""
    out = s.copy()
    m = (s[..., 3] > 0) & (s[..., :3] == INK).all(-1)
    a = s[..., 3] > 0
    pad = np.pad(a, 1)
    inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
    out[m & ~inner, :3] = rgb("#C4C8CC")
    return out


def notes(wall: dict) -> dict:
    """The readable notes of a room (game/object_layer.gd): the whiteboard and the poster on the
    wall, the fridge, the sticky note; each with its lit look."""
    _, _, white, _, _, _, poster, _, _ = pieces("doors-decor", 9, 3)
    out = {}
    out["props/whiteboard.png"] = canvas(finish(fit(white, 44, 28)), 44, 28)
    out["props/poster.png"] = canvas(finish(fit(poster, 24, 28)), 24, 28)
    try:
        fridge, postit = pieces("notes", 2, 3)
        out["props/fridge.png"] = canvas(finish(fit(fridge, 28, 48)), 28, 48)
        out["props/postit.png"] = canvas(finish(fit(postit, 12, 12)), 12, 12)
    except SystemExit as e:
        print(f"  {e}")
    for k in list(out):
        out[k.replace(".png", "-lit.png")] = lit(out[k])
    return out


def npc_strip(fig: np.ndarray, height: int, cell: tuple) -> np.ndarray:
    """An NPC's idle strip of four frames (the game's layout: game/object_layer.gd), from one
    standing figure: rest, rest, breath, breath. The breath is drawn here, as style A's idle is
    (docs/reference/style-a.md section 7): the head and chest one pixel lower."""
    f = finish(fit(fig, max(1, round(fig.shape[1] * height / fig.shape[0])), height))
    rest = canvas(f, cell[0], cell[1])
    breath = rest.copy()
    top = cell[1] - f.shape[0]
    k = top + int(f.shape[0] * 0.45)
    breath[top + 1:k + 1] = rest[top:k]
    breath[top] = 0
    return np.concatenate([rest, rest, breath, breath], axis=1)


def canteen() -> dict:
    """The canteen: its counter, its host, and the two colleagues one can talk to on floor 1."""
    try:
        host, holdout, concierge, counter = pieces("canteen", 4, 3, coarse=True)
    except SystemExit as e:
        print(f"  {e}")
        return {}
    return {
        "props/counter.png": canvas(finish(fit(counter, 96)), 96, 40),
        "characters/npc-kantine.png": npc_strip(host, 50, (56, 56)),
        "characters/npc-collega.png": npc_strip(holdout, 54, (40, 56)),
        "characters/npc-concierge.png": npc_strip(concierge, 50, (40, 56)),
    }


def inner_walls(look: str = "") -> dict:
    """For the inner walls of a closet or a hallway (game/room_view.gd `_draw_inner_walls`): the
    face that looks down on the floor, a strip 32 wide and 32 high that tiles sideways: the back
    wall's own plaster, top shade, light line and skirting, so an inner wall is as much a wall as
    the back one (a shorter wall shows the strip's lower part). inner-top.png (4 x 4, the dark
    mass) says the look has its own inner walls; the game draws a block's top and its band."""
    C = LOOKS[look]["C"] if look else globals()["C"]
    top = np.zeros((4, 4, 4), np.uint8)
    top[..., 3] = 255
    top[..., :3] = C["void"]
    face = np.zeros((32, 32, 4), np.uint8)
    face[..., 3] = 255
    face[..., :3] = C["wall"]
    face[0, :, :3] = C["joint_dark"]
    face[1, :, :3] = C["wall_worn"]
    face[24, :, :3] = C["wall_hi"]
    face[25, :, :3] = C["skirt_hi"]
    face[26:31, :, :3] = C["skirt"]
    face[31, :, :3] = C["skirt_lo"]
    if look and LOOKS[look].get("panels"):
        # (floor 7's gate round 1: the hall's wall was a flat brown stripe: the board's panelling,
        # a joint every 16 pixels with its lit edge, as on its back wall)
        for x in (7, 23):
            face[2:24, x, :3] = C["wall_shade"]
            face[2:24, x + 1, :3] = C["wall_hi"]
    if look in INNER_DRAW:
        INNER_DRAW[look](face, C)
    if look:
        # (phase 2: a department's inner walls are its own plaster; the dark mass is the same)
        return {f"room/{look}/inner-face.png": face}
    return {"room/inner-top.png": top, "room/inner-face.png": face}


def sheet(pics: dict, path: pathlib.Path, scale: int = 3) -> None:
    w = sum(p.shape[1] + 6 for p in pics.values()) + 6
    h = max(p.shape[0] for p in pics.values()) + 8
    bg = Image.new("RGBA", (w, h), C["tile"] + (255,))
    x = 6
    for p in pics.values():
        bg.alpha_composite(Image.fromarray(p if p.shape[2] == 4 else np.dstack([p, np.full(p.shape[:2], 255, np.uint8)]), "RGBA"), (x, h - 4 - p.shape[0]))
        x += p.shape[1] + 6
    bg.resize((w * scale, h * scale), Image.NEAREST).save(path)


def main() -> None:
    check = "--check" in sys.argv
    if check:
        CHECK.mkdir(exist_ok=True)
        (CHECK / ".gdignore").touch()
    wall = wall_pieces()
    for v, name in enumerate(("base", "base-1", "base-2", "base-bare")):
        img = base(v, wall)
        save(img, f"room/{name}.png")
        if check:
            cv = Image.fromarray(img).convert("RGB")
            d = ImageDraw.Draw(cv)
            d.rectangle([INNER[0], INNER[1], INNER[2] - 1, INNER[3] - 1], outline=(255, 255, 0))
            # The Core's doors: 68 layout units wide in the middle of each side (RoomLayout).
            d.rectangle([320 - 24, WALL_FOOT - 48, 320 + 23, WALL_FOOT], outline=(255, 0, 255))
            d.rectangle([0, 53 + 150 - 22, 15, 53 + 150 + 21], outline=(255, 0, 255))
            cv.resize((W * 2, H * 2), Image.NEAREST).save(CHECK / f"{name}.png")
    pics = {
        "room/door-locked.png": wall["door_locked"], "room/door-open.png": wall["door_open"],
        "room/side-door-locked.png": side_door(False), "room/side-door-open.png": side_door(True),
        "room/front-door-locked.png": front_door(False), "room/front-door-open.png": front_door(True),
        "room/front-wall.png": front_wall(),
    }
    pics.update(furniture())
    pics.update(companions())
    # (two of the wall's pieces on their own, for a closet's or a hall's inner wall faces)
    pics["room/wall-clock.png"] = canvas(wall["clock"])
    pics["room/wall-vent.png"] = canvas(wall["vent"])
    pics.update(notes(wall))
    pics.update(canteen())
    pics.update(inner_walls())
    # Phase 2: the departments of floors 2-4 (LOOKS): their bases, a bare base for a closet or a
    # hall, the front strip (the same border: the game would show its own department's strip),
    # the inner walls' face in their plaster; Marketing's rainbow note from its sheet.
    for look in LOOKS:
        lw = dict(wall)
        lw.update(look_pieces(look))
        raw = lw.pop("_raw")
        hung = {}
        for v, name in enumerate(("base", "base-1", "base-2", "base-bare")):
            img = base(v, lw, look, hang=False)
            pics[f"room/{look}/{name}.png"] = img
            if v < 3:
                hp, rows = hangings(look, v, img, lw)
                pics.update(hp)
                hung[str(v)] = rows
            if check:
                full = img.copy()
                for entry in LOOKS[look]["decor"][v]:
                    hang_one(full, entry, lw, look, LOOKS[look]["C"])
                Image.fromarray(full).resize((W * 2, H * 2), Image.NEAREST).save(CHECK / f"{look}-{name}.png")
        pics[f"room/{look}/front-wall.png"] = front_wall(look)
        if LOOKS[look].get("runner"):
            pics[f"room/{look}/runner.png"] = runner(LOOKS[look]["C"])
            pics[f"room/{look}/rug.png"] = rug(LOOKS[look]["C"])
        pics.update(look_furniture(look))
        pics.update(look_workstation(look))
        pics.update(look_wallrow(look))
        # (floor 5's gate round 1: the set piece of the back-wall row stood into the HUD band: the
        # department's planter piece brought to at most 48 pixels, set.png, game/room_view.gd A_SET)
        # (code review f7 L6: the board's back-wall row stands its brass lamp there, lamp.png; no set.png)
        if look in ("service", "server"):
            pl = crop(pics[f"room/{look}/planter.png"])
            if pl.shape[0] > 48:
                pl = fit(pl, max(4, round(pl.shape[1] * 48 / pl.shape[0])), 48)
            pics[f"room/{look}/set.png"] = canvas(pl)
            if look == "server":
                pics["room/server/set.png"] = lit_console(pics["room/server/set.png"])
        # (floor 6's gate round 1: the server room's boss room gets its cold aisle, as Service's its carpet)
        if LOOKS[look].get("grille"):
            pics[f"room/{look}/rug.png"] = server_grille(LOOKS[look]["C"])
        if look == "board":
            pics["room/board/lamp.png"] = floor_lamp()
        for rel, f in LOOK_EXTRA.get(look, {}).items():
            pics[rel] = f(pics)
        # (a piece of the department's wall for a closet's or a hall's inner walls, game/room_view.gd)
        # (floor 7's gate round 1: the hall's painting hung down over the skirting: a closet's or a
        # hall's face is 32 high, the piece hangs from its fifth row, so it is at most 16 high)
        if look in WALL_A_FIT:
            pics[f"room/{look}/wall-a.png"] = canvas(rim(finish(fit(raw[WALL_A[look]], *WALL_A_FIT[look]), False)))
        else:
            pics[f"room/{look}/wall-a.png"] = canvas(lw.get(WALL_A[look], lw["clock"]))
        for k, name in enumerate(WALL_A_MORE.get(look, [])):
            pics[f"room/{look}/wall-a-{k + 1}.png"] = canvas(lw[name])
        # (phase 3: what hangs on the wall per base, where, and the pool each throws on the floor:
        # game/room_view.gd hangs a piece only where nothing stands in front of it, and
        # game/stylea/glow_view.gd lights the floor under the ones it hung; it replaces light.json
        # look_geo base_lights, lights-<look>.json, which the base's baked pieces needed)
        hj = OUT / "room" / look / "hangings.json"
        hj.parent.mkdir(parents=True, exist_ok=True)
        hj.write_text(json.dumps({"_doc": "Written by art/stylea/room/build.py: per room base (0-2) the wall pieces as pictures of their own: pic, at (top left, pixels), span (the piece's own columns), light [x, y, hue, strength, half width] or null.", **hung}, indent=1) + "\n")
        pics.update(inner_walls(look))
        if look == "marketing":
            pics["props/rainbow.png"] = canvas(finish(fit(raw["rainbow"], 22, 28)), 28, 28)
            pics["props/rainbow-lit.png"] = lit(pics["props/rainbow.png"])
        if check:
            sheet({k: v for k, v in lw.items() if k not in wall or k == "clock"}, CHECK / f"wall-{look}.png", 4)
    for rel, p in pics.items():
        save(p, rel)
    if check:
        sheet({k: v for k, v in pics.items() if "front-wall" not in k}, CHECK / "kit.png")
        sheet({k: v for k, v in wall.items()}, CHECK / "wall.png", 4)
    # Every picture on the palette, alpha 0 or 255.
    pal = {tuple(c) for c in PAL}
    for p in [OUT / rel for rel in pics] + sorted((OUT / "room").glob("base*.png")):
        a = np.asarray(Image.open(p).convert("RGBA")).reshape(-1, 4)
        assert set(np.unique(a[:, 3])) <= {0, 255}, p
        assert {tuple(c) for c in np.unique(a[a[:, 3] > 0][:, :3], axis=0)} <= pal, p
    print(f"{len(pics) + 4} pictures")


# Phase 4: the kits of floors 8-10 (cloud, upper, roof) register their tables here.
sys.path.insert(0, str(HERE))
import kits_p4  # noqa: E402
kits_p4.register(sys.modules[__name__])


if __name__ == "__main__":
    main()
