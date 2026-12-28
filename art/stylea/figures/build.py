#!/usr/bin/env python3
"""Builds style A's figure sheets from the pictures in src/ (docs/reference/style-a.md §5-§7, §9).

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/figures/build.py [id ...] [--check[=dir]]

Per figure two generated pictures: `<id>-walk` (three rows of eight: side, front, back) and
`<id>-act` (three rows of eight: idle, windup, two of the strike, hit, two of freed or down, idle).
The build reads each sprite on its picture's own pixel grid, brings it to its class height by
dropping whole rows and columns, snaps it to the master palette, inks the outline, and then does
what a generated sheet cannot: one head for the whole walk (head lock), the bob, the body over
one point, the idle's breath. It writes themes/b_helpdesk/stylea/figures/<id>.png (3 rows x 16
columns), <id>-glow.png for what is possessed, and figures.json. `fixes/<id>.json` holds the hand
fixes (see FIXES below). `--check` writes contact sheets and GIFs (not in git).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
SRC = HERE / "src"
OUT = ROOT / "themes" / "b_helpdesk" / "stylea"
PALETTE = HERE.parent / "palette.json"
INK = (0x14, 0x12, 0x1C)
CLASS_HEIGHT = {"hero": 50, "colleague": 50, "boss": 64}
CLASS_RANGE = {"hero": (48, 52), "colleague": (46, 54), "boss": (60, 68)}
FIGURES = {
    "eerstelijns": "hero", "hotdesker": "hero", "sysadmin": "hero", "vera": "hero",
    "de-klant": "colleague", "de-stagiair": "colleague", "de-postbode": "colleague",
    "boss-manager": "boss", "boss-hr": "boss", "boss-kater": "boss",
}
# A figure's own height inside its class's range (the Intern is slight, the Manager tall).
HEIGHT = {"de-stagiair": 48, "boss-manager": 66, "sysadmin": 51, "vera": 49}
ORANGE = ["#FF9F1C", "#FFC56B", "#D9621A", "#ED812D", "#C45623"]
# Palette colours a figure does not use (it has nothing orange; its skin is the skin ramp's).
AMBER = ["#C89440", "#D9A51E"]
SKIP = {"de-klant": ORANGE + AMBER, "de-stagiair": ORANGE + AMBER, "de-postbode": ORANGE, "boss-manager": ORANGE + AMBER,
        "boss-kater": ORANGE + AMBER, "boss-hr": AMBER + ORANGE[:2], "hotdesker": ORANGE + AMBER, "sysadmin": ORANGE + AMBER,
        "vera": ORANGE[:2] + ORANGE[3:4] + ["#7A1848", "#C22670", "#5A1A26", "#9E2A36"]}
FACINGS = ["s", "d", "u"]
# Columns of the sheet: 0-7 walk, 8 idle, 9 breath (drawn here), 10 wind, 11-12 strike, 13 hit, 14-15 freed/down.
ACT_COLS = {0: 8, 1: 10, 2: 11, 3: 12, 4: 13, 5: 14, 6: 15}
# The bob, per walk frame (rows the upper body is moved: +1 lower, -1 higher): contact, down,
# passing, up, twice.
BOB = [1, 1, 0, -1, 1, 1, 0, -1]
CYAN = [(0x2D, 0xE2, 0xC4), (0xA8, 0xF0, 0xFF), (0x00, 0xE5, 0xFF), (0x12, 0xA5, 0xB0)]
# FIXES, fixes/<id>.json (all optional):
#   "walk": {"s": [0, 1, 2, ...]}   which generated frame goes in each of the eight walk columns
#   "act": {"d": {"11": 2}}          which generated action frame goes in a column
#   "mirror": {"s": [3]}             generated walk frames to flip left-right before use
#   "walk_from": {"u": "d"} is not supported: a back view is never a front view
#   "no_headlock": ["u"]             facings whose walk keeps its own heads
#   "px": [[row, column, x, y, "#RRGGBB" or null], ...]   pixel edits on the finished sheet
#   "pitch": 3.5                     the pictures' pixel size, when the build reads it wrong
#   "skip": ["#RRGGBB", ...]         palette colours this figure does not use
#   "clips": {...}                   replaces clips in figures.json (a figure may repeat or skip a frame)
#   "cuts": {"walk": [[x0, y0, x1, y1], ...]}   lines that part two sprites that touch in a picture
#   "note": what was done by hand, for the provenance


def load(name):
    for ext in ("jpg", "png", "jpeg", "webp"):
        p = SRC / f"{name}.{ext}"
        if p.exists():
            return np.asarray(Image.open(p).convert("RGB"))
    raise SystemExit(f"missing art/stylea/figures/src/{name}.*")


def matte(rgb):
    """The flat green ground keyed out: RGBA float (0-1). Only the ground's own bright green goes
    (and its soft fringe next to it), so a green hoodie stays a green hoodie; colours are not changed."""
    a = rgb.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    spill = g - np.maximum(r, b)
    ground = (g > 200) & (r < 100) & (b < 100)
    fringe = ndi.binary_dilation(ground, iterations=2) & (g > 150) & (spill > 60)
    alpha = 1.0 - (ground | fringe).astype(np.float32)
    return np.dstack([r, g, b, alpha * 255.0]) / 255.0


def _gap(a, b):
    dx = max(a[1].start - b[1].stop, b[1].start - a[1].stop, 0)
    dy = max(a[0].start - b[0].stop, b[0].start - a[0].stop, 0)
    return float(np.hypot(dx, dy))


def pieces(alpha, want, rows, cuts=None):
    """The sprites of a picture as masks, in reading order; loose bits go to the nearest sprite."""
    solid = alpha > 0.5
    if cuts:
        from PIL import ImageDraw
        img = Image.fromarray((solid * 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        for c in cuts:
            d.line(c, fill=0, width=3)
        solid = np.asarray(img) > 0
    lab, n = ndi.label(solid)
    area = ndi.sum(solid, lab, range(1, n + 1))
    boxes = ndi.find_objects(lab)
    order = np.argsort(-area)
    mains = [int(i) for i in order[:want] if area[i] > 0.12 * area[order[0]]]
    if len(mains) != want:
        raise SystemExit(f"{len(mains)} sprites found, {want} wanted (give cuts in fixes)")
    masks = {i: lab == i + 1 for i in mains}
    for i in order[want:]:
        i = int(i)
        if area[i] < 6:
            continue
        best = min(mains, key=lambda m: _gap(boxes[i], boxes[m]))
        if _gap(boxes[i], boxes[best]) < 28:
            masks[best] |= lab == i + 1
    h = alpha.shape[0]
    cy = {i: (boxes[i][0].start + boxes[i][0].stop) / 2 for i in mains}
    cx = {i: (boxes[i][1].start + boxes[i][1].stop) / 2 for i in mains}
    return [masks[i] for i in sorted(mains, key=lambda i: (int(cy[i] * rows / h), cx[i]))]


def grid(rgb, force=None):
    """The picture's own pixel grid: pitch and phase, as the grid on whose lines most colour steps
    fall. `force`: the pitch is known (the figure's other picture), only the phase is looked for."""
    g = rgb.astype(np.int32)
    ex = (np.abs(np.diff(g, axis=1)).sum(2) > 80).sum(0).astype(float)
    ey = (np.abs(np.diff(g, axis=0)).sum(2) > 80).sum(1).astype(float)
    best = (0.0, 3.0, 0.0, 0.0)
    for p in (np.arange(force - 0.03, force + 0.0301, 0.005) if force else np.arange(2.8, 4.3001, 0.005)):
        sc = []
        for e in (ex, ey):
            idx = np.arange(len(e)) + 1.0
            ph = (idx % p) / p
            hist = np.zeros(12)
            np.add.at(hist, (ph * 12).astype(int) % 12, e)
            hist = hist + np.roll(hist, 1)
            sc.append((hist.max() / max(hist.sum(), 1.0), hist.argmax() / 12 * p))
        score = sc[0][0] + sc[1][0]
        if score > best[0]:
            best = (score, float(p), sc[0][1], sc[1][1])
    return best[1], best[2], best[3], best[0]


def read_sprites(name, rows, per_row, cuts=None, force=None):
    rgb = load(name)
    rgba = matte(rgb)
    masks = pieces(rgba[..., 3], rows * per_row, rows, cuts)
    pitch, ox, oy, score = grid(rgb, force)
    out = [[] for _ in range(rows)]
    for n, m in enumerate(masks):
        ys, xs = np.where(m)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        c0, c1 = int(np.floor((x0 - ox) / pitch)), int(np.ceil((x1 - ox) / pitch))
        r0, r1 = int(np.floor((y0 - oy) / pitch)), int(np.ceil((y1 - oy) / pitch))
        cell = np.zeros((r1 - r0, c1 - c0, 4), np.uint8)
        for j in range(r0, r1):
            for i in range(c0, c1):
                cx, cy = int(ox + (i + 0.5) * pitch), int(oy + (j + 0.5) * pitch)
                if not (1 <= cx < rgb.shape[1] - 1 and 1 <= cy < rgb.shape[0] - 1):
                    continue
                wm = m[cy - 1:cy + 2, cx - 1:cx + 2]
                if wm.sum() < 5:
                    continue
                cell[j - r0, i - c0, :3] = np.median((rgba[cy - 1:cy + 2, cx - 1:cx + 2, :3] * 255.0)[wm], axis=0)
                cell[j - r0, i - c0, 3] = 255
        out[n // per_row].append(crop(cell))
    return out, pitch, score


def crop(s):
    a = s[..., 3] > 0
    if not a.any():
        return s[:1, :1]
    r = np.where(a.any(1))[0]
    c = np.where(a.any(0))[0]
    return s[r.min():r.max() + 1, c.min():c.max() + 1]


def lab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def snap(rgb, palette):
    flat = lab(rgb).reshape(-1, 3)
    d = ((flat[:, None, :] - lab(palette)[None]) ** 2).sum(-1)
    return palette[d.argmin(1)].reshape(rgb.shape)


def resize_axis(s, factor, axis):
    """Brings a sprite to `factor` of its size along an axis by dropping (or doubling) whole rows
    or columns, spread evenly and, within each stretch, where the sprite changes least."""
    n = s.shape[axis]
    want = max(1, int(round(n * factor)))
    if want == n:
        return s
    a = np.moveaxis(s, axis, 0).astype(np.int32)
    diff = np.abs(np.diff(a, axis=0)).sum((1, 2)).astype(float)      # change between line k and k+1
    k = abs(n - want)
    picks = []
    edges = np.linspace(0, n - 1, k + 1)
    for i in range(k):
        lo, hi = int(np.floor(edges[i])), max(int(np.floor(edges[i + 1])), int(np.floor(edges[i])) + 1)
        seg = diff[lo:hi]
        picks.append(lo + int(seg.argmin()) if len(seg) else lo)
    keep = list(range(n))
    if want < n:
        for p in sorted(set(picks), reverse=True):
            del keep[p]
    else:
        for p in sorted(set(picks), reverse=True):
            keep.insert(p, p)
    return np.moveaxis(np.moveaxis(s, axis, 0)[keep], 0, axis)


def despeckle_alpha(s):
    """Drops loose specks: solid pixels not joined to the figure's largest piece (8-connected)
    unless they are a piece of at least six pixels (a thrown memo, a tentacle tip)."""
    a = s[..., 3] > 0
    labm, n = ndi.label(a, structure=np.ones((3, 3)))
    if n <= 1:
        return s
    area = ndi.sum(a, labm, range(1, n + 1))
    out = s.copy()
    for i in range(n):
        if area[i] < 6 and area[i] < area.max():
            out[labm == i + 1] = 0
    return out


def ink(s, palette):
    """Palette, hard alpha, and the one-pixel ink outline: every solid pixel that touches the outside."""
    s = despeckle_alpha(s)
    a = s[..., 3] > 0
    rgb = snap(s[..., :3], palette)
    pad = np.pad(a, 1)
    inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
    rgb[a & ~inner] = INK
    rgb[~a] = 0
    return np.dstack([rgb, a.astype(np.uint8) * 255])


def legs_to(s, height):
    """A walk frame brought to the walk's common height in its legs only (rows dropped or doubled
    below the hips): the model draws a sinking step up to six pixels shorter, which pumps; the
    head and chest stay as drawn and the build's own bob does the rest."""
    h = s.shape[0]
    if h == height:
        return s
    hip = int(h * 0.62)
    legs = s[hip:]
    want = max(legs.shape[0] + height - h, 4)
    return crop(np.concatenate([s[:hip], resize_axis(legs, want / legs.shape[0], 0)], 0))


def neck_row(s):
    """The row where the head ends: the narrowest row between 28 % and 58 % of the height."""
    a = s[..., 3] > 0
    h = a.shape[0]
    lo, hi = int(h * 0.28), int(h * 0.58)
    w = a[lo:hi].sum(1).astype(float)
    # (the lowest of the narrowest rows: under the chin)
    return lo + int(np.where(w <= w.min() + 0.5)[0].max())


def head_lock(frames, min_match=0.72):
    """One head for a walk: the first frame's head (down to its neck) laid over every other frame
    where that frame's own head is: the place where the two heads' shapes cover each other best.
    A frame whose head has another shape (less than `min_match` in common) keeps its own.
    Returns the frames and how many were locked."""
    ref = frames[0]
    nr = neck_row(ref)
    head = ref[:nr]
    hm = head[..., 3] > 0
    cols = np.where(hm.any(0))[0]
    head = head[:, cols.min():cols.max() + 1]
    hm = head[..., 3] > 0
    hx = int(cols.min())
    hh, hw = hm.shape
    out = [ref]
    locked = 0
    for f in frames[1:]:
        pad = 8
        fa = np.pad(f[..., 3] > 0, pad)
        # (the frame's own head: what is solid above its own neck)
        fn = neck_row(f)
        own = fa.copy()
        own[pad + fn:] = False
        best = (-1.0, 0, 0)
        for dy in range(-4, 5):
            for dx in range(hx - 7, hx + 8):
                win = own[pad + dy:pad + dy + hh, pad + dx:pad + dx + hw]
                if win.shape != hm.shape:
                    continue
                inter = (win & hm).sum()
                union = (win | hm).sum() + own.sum() - win.sum()
                score = inter / max(union, 1)
                if score > best[0]:
                    best = (score, dy, dx)
        if best[0] < min_match:
            out.append(f)
            continue
        _, dy, dx = best
        g = np.pad(f, ((pad, pad), (pad, pad), (0, 0)))
        # The frame's own head goes (what is above its neck, in the head's columns and two more
        # each side), then the first frame's head comes in its place.
        # (only down to where the new head ends: a neck that showed below it stays)
        g[:pad + dy + hh, max(pad + dx - 2, 0):pad + dx + hw + 2][own[:pad + dy + hh, max(pad + dx - 2, 0):pad + dx + hw + 2]] = 0
        region = g[pad + dy:pad + dy + hh, pad + dx:pad + dx + hw]
        region[hm] = head[hm]
        out.append(crop(g))
        locked += 1
    return out, locked


def bob(s, by):
    """Moves the body above the hips `by` rows (positive: lower) with the feet where they are."""
    if by == 0:
        return s
    hip = int(s.shape[0] * 0.66)
    if by > 0:
        # A row goes at the hips; the figure is a row shorter.
        return np.concatenate([s[:hip], s[hip + 1:]], 0)
    return np.concatenate([s[:hip], s[hip:hip + 1], s[hip:]], 0)


def breath(s):
    """The idle's second frame: chest and head one pixel lower, the feet where they are."""
    chest = int(s.shape[0] * 0.56)
    out = np.concatenate([np.zeros_like(s[:1]), s[:chest], s[chest + 1:]], 0)
    return out


def body_x(s):
    """Where the body is, across: the middle of the head and chest (the top 45 %)."""
    a = s[..., 3] > 0
    part = a[: max(int(a.shape[0] * 0.45), 1)]
    cols = part.sum(0).astype(float)
    return float((cols * (np.arange(len(cols)) + 0.5)).sum() / max(cols.sum(), 1.0))


def stand_height(row):
    return int(np.median([s.shape[0] for s in row]))


def build_figure(fid, palette, check):
    cls = FIGURES[fid]
    fx_path = HERE / "fixes" / f"{fid}.json"
    fx = json.loads(fx_path.read_text()) if fx_path.exists() else {}
    cuts = fx.get("cuts", {})
    walk, wp, ws = read_sprites(f"{fid}-walk", 3, 8, cuts.get("walk"))
    act, ap, as_ = read_sprites(f"{fid}-act", 3, 8, cuts.get("act"))
    # Both pictures of a figure are drawn at one pixel size. Where the two readings differ, the
    # surer one counts for both (fixes may name it: "pitch").
    want_p = fx.get("pitch", wp if ws >= as_ else ap)
    if abs(wp - want_p) > 0.06:
        walk, wp, ws = read_sprites(f"{fid}-walk", 3, 8, cuts.get("walk"), want_p)
    if abs(ap - want_p) > 0.06:
        act, ap, as_ = read_sprites(f"{fid}-act", 3, 8, cuts.get("act"), want_p)
    # A figure's own part of the palette: without the colours it has nothing of (skin that came
    # back warm would land on the hero's orange).
    palette = np.array([c for c in palette if "#%02X%02X%02X" % tuple(c) not in set(SKIP.get(fid, []) + fx.get("skip", []))], np.uint8)
    target = HEIGHT.get(fid, CLASS_HEIGHT[cls])
    # One factor per picture, from the side row's standing height (the model keeps one scale a picture).
    h_walk = stand_height(walk[0] + walk[1] + walk[2])
    h_act = int(np.median([act[r][0].shape[0] for r in range(3)] + [act[r][7].shape[0] for r in range(3)]))
    fw, fa = target / h_walk, target / h_act

    def scale(s, f):
        return crop(resize_axis(resize_axis(s, f, 0), f, 1))
    cols = [[None] * 16 for _ in range(3)]
    notes = []
    for r, facing in enumerate(FACINGS):
        order = fx.get("walk", {}).get(facing, list(range(8)))
        flip = set(fx.get("mirror", {}).get(facing, []))
        frames = []
        for k in order:
            s = walk[r][k]
            if k in flip:
                s = s[:, ::-1]
            frames.append(ink(scale(s, fw), palette))
        # (every frame as tall as the first before the bob: the model's own bob goes, the build's comes)
        h0 = int(np.median([f.shape[0] for f in frames]))
        frames = [legs_to(f, h0) for f in frames]
        if facing not in fx.get("no_headlock", []):
            frames, locked = head_lock(frames)
            notes.append(f"{facing}: head lock on {locked} of 7")
        frames = [ink(bob(f, BOB[k]), palette) for k, f in enumerate(frames)]
        for k, f in enumerate(frames):
            cols[r][k] = f
        amap = dict(ACT_COLS)
        src_of = {v: k for k, v in amap.items()}
        for col, k in fx.get("act", {}).get(facing, {}).items():
            src_of[int(col)] = int(k)
        for col, k in src_of.items():
            cols[r][col] = ink(scale(act[r][k], fa), palette)
        # The idle stands with the walk's head, so nothing changes when a figure stops.
        if facing not in fx.get("no_headlock", []):
            pair, ok = head_lock([cols[r][0], cols[r][8]])
            cols[r][8] = ink(pair[1], palette)
            notes[-1] += ", idle" if ok else ", idle keeps its own head"
        cols[r][9] = ink(breath(cols[r][8]), palette)
    # One cell for all: the body's middle on the foot point's x, the soles on its y.
    left = max(body_x(s) for row in cols for s in row)
    right = max(s.shape[1] - body_x(s) for row in cols for s in row)
    half = int(np.ceil(max(left, right))) + 1
    top = max(s.shape[0] for row in cols for s in row) + 1
    cw = (half * 2 + 3) // 4 * 4
    ch = (top + 1 + 3) // 4 * 4
    foot = (cw // 2, ch - 1)
    sheet = Image.new("RGBA", (cw * 16, ch * 3), (0, 0, 0, 0))
    for r in range(3):
        for c in range(16):
            s = cols[r][c]
            x = c * cw + foot[0] - int(round(body_x(s)))
            x = min(max(x, c * cw), (c + 1) * cw - s.shape[1])
            sheet.alpha_composite(Image.fromarray(s, "RGBA"), (x, r * ch + foot[1] - s.shape[0]))
    px = np.asarray(sheet).copy()
    # A figure's colours: what fewer than one pixel in 300 has goes to the nearest colour it keeps
    # (a generated sheet scatters near-colours; a drawn one has a few ramps).
    solid = px[..., 3] > 0
    cs, counts = np.unique(px[solid][:, :3], axis=0, return_counts=True)
    keep = (counts >= max(solid.sum() / 300.0, 8)) | np.array([tuple(c) in CYAN or tuple(c) == INK for c in cs])
    if keep.sum() >= 8 and not keep.all():
        px[..., :3][solid] = snap(px[solid][:, :3].reshape(-1, 1, 3), cs[keep]).reshape(-1, 3)
    for row, col, x, y, colour in fx.get("px", []):
        px[row * ch + y, col * cw + x] = (0, 0, 0, 0) if colour is None else tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    sheet = Image.fromarray(px, "RGBA")
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / "figures" / f"{fid}.png", optimize=True)
    heights = [int(np.median([cols[r][c].shape[0] for c in (2, 6, 8)])) for r in range(3)]
    stand = int(np.median(heights))
    # The stride: how far the feet are apart at a contact against a passing frame, over four frames.
    def feet_w(s):
        a = s[..., 3] > 0
        xs = np.where(a[int(a.shape[0] * 0.9):].any(0))[0]
        return xs.max() - xs.min() + 1
    spread = max(feet_w(cols[0][0]), feet_w(cols[0][4])) - min(feet_w(cols[0][2]), feet_w(cols[0][6]))
    # (kept within what a figure of its class can step: a coat or a parcel hides the feet's spread)
    lo_s, hi_s = (4.0, 5.5) if cls == "boss" else (3.0, 4.5)
    stride = max(lo_s, min(hi_s, round(spread / 4.0 * 2) / 2))
    end = "down" if cls == "hero" else "freed"
    meta = {"sheet": f"figures/{fid}.png", "class": cls, "cell": [cw, ch], "foot": list(foot), "cols": 16, "height": stand,
            "stride": stride, "facings": FACINGS,
            "clips": {"walk": list(range(8)), "idle": [8, 9], "wind": [10], "strike": [11, 12], "hit": [13], end: [14, 15]}}
    meta["clips"].update(fx.get("clips", {}))
    if cls != "hero":
        # What glows: the cyan of what possesses, never in the freed frames.
        g = np.zeros_like(px)
        m = np.zeros(px.shape[:2], bool)
        for c in CYAN:
            m |= (px[..., 0] == c[0]) & (px[..., 1] == c[1]) & (px[..., 2] == c[2]) & (px[..., 3] > 0)
        m[:, 14 * cw:] = False
        g[m] = px[m]
        Image.fromarray(g, "RGBA").save(OUT / "figures" / f"{fid}-glow.png", optimize=True)
        meta["glow"] = f"figures/{fid}-glow.png"
    lo, hi = CLASS_RANGE[cls]
    flag = "" if lo <= stand <= hi else "  OUT OF RANGE"
    print(f"{fid}: {cls}, standing {stand} px (s/d/u {heights}){flag}, cell {cw}x{ch}, stride {stride}, read at pitch {wp:.2f}/{ap:.2f} "
          f"(walk {h_walk} -> x{fw:.2f}, act {h_act} -> x{fa:.2f}); " + "; ".join(notes))
    if check:
        write_check(fid, sheet, meta, check)
    return meta


def write_check(fid, sheet, meta, out):
    out.mkdir(parents=True, exist_ok=True)
    cw, ch = meta["cell"]
    bg = Image.new("RGBA", sheet.size, (40, 58, 72, 255))
    px = bg.load()
    for r in range(3):
        for x in range(sheet.width):
            px[x, r * ch + meta["foot"][1]] = (70, 90, 104, 255)
    bg.alpha_composite(sheet)
    bg.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(out / f"{fid}.png")

    def frame(r, c):
        f = Image.new("RGBA", (cw, ch), (40, 58, 72, 255))
        f.alpha_composite(sheet.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)))
        return f
    end = "down" if "down" in meta["clips"] else "freed"
    for name, seq, ms in (("walk", meta["clips"]["walk"], 80), ("idle", [8, 8, 9, 9], 300),
                          ("act", [8, 10, 10, 10, 11, 12, 12, 8, 13, 13, 8, 8] + meta["clips"][end] * 2, 140)):
        frames = []
        for c in seq:
            row = Image.new("RGBA", (cw * 3 + 8, ch), (40, 58, 72, 255))
            for r in range(3):
                row.paste(frame(r, c), (r * (cw + 4), 0))
            frames.append(row.resize((row.width * 4, row.height * 4), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
        frames[0].save(out / f"{fid}-{name}.gif", save_all=True, append_images=frames[1:], duration=ms, loop=0)
    # The walk as a strip per facing, for a look frame by frame.
    strip = Image.new("RGBA", (cw * 8, ch * 3), (40, 58, 72, 255))
    strip.alpha_composite(sheet.crop((0, 0, cw * 8, ch * 3)))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(out / f"{fid}-walk.png")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = None
    for a in sys.argv[1:]:
        if a == "--check":
            check = HERE / "check"
        elif a.startswith("--check="):
            check = pathlib.Path(a[8:])
    palette = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in json.loads(PALETTE.read_text())["colors"]], np.uint8)
    path = OUT / "figures.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data["_doc"] = ("Style A's figures (art/stylea/figures/build.py writes this file; docs/reference/style-a.md §6). Per figure: the "
                    "sheet (three rows: s side facing right, d to the viewer, u from behind; sixteen columns), the cell, the foot "
                    "point in a cell (the soles' middle; the sprite's lowest row is the row above foot y), the standing height, the "
                    "stride (pixels the body travels per walk frame), the clips (clip -> columns) and, for what is possessed, a "
                    "second sheet with only what glows.")
    data.setdefault("figures", {})
    for fid in (args or FIGURES):
        if not (SRC / f"{fid}-walk.jpg").exists() or not (SRC / f"{fid}-act.jpg").exists():
            print(f"{fid}: no pictures yet")
            continue
        data["figures"][fid] = build_figure(fid, palette, check)
    data["figures"] = {k: data["figures"][k] for k in FIGURES if k in data["figures"]}
    path.write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    main()
