#!/usr/bin/env python3
"""Walks built from parts (phase 1b). A generated sheet does not hold a walk cycle: its eight
frames are a few wide strides and a few small steps in no order. Here the cycle is made by rule:

- side view (`side_walk`): the body above the hips comes from the generated frames (their arms
  swing), the legs are drawn: two-bone legs whose ankles follow one table for the eight phases
  (contact, down, passing, up, and the same with the other leg), the stance foot moving back the
  same distance every frame (that distance is the figure's stride), the far leg a step darker.
- front and back view (`front_walk`): the standing figure's own legs are cut apart and redrawn
  per phase (the leg that swings is shorter: its foot is off the floor, its knee comes forward),
  the arms outside the trunk take turns (the one that swings to the camera is longer), the body
  bobs a pixel.

Everything is the figure's own colours; build.py inks and snaps the result as it does every frame.
"""
import numpy as np
from scipy import ndimage as ndi

INK = (0x14, 0x12, 0x1C)
SKIN = [(0x7A, 0x4A, 0x3A), (0xB8, 0x76, 0x5A), (0xE0, 0xA0, 0x7A), (0xF6, 0xC8, 0xA0), (0xFF, 0xE4, 0xC8)]
# The bob per phase (rows the body is lower): contact, down, passing, up, twice.
BOB = [0, 1, 0, 0, 0, 1, 0, 0]        # (one pixel in all: lowest as the weight comes down)


def _hex(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def _is(s, cols):
    m = np.zeros(s.shape[:2], bool)
    for c in cols:
        m |= (s[..., 0] == c[0]) & (s[..., 1] == c[1]) & (s[..., 2] == c[2])
    return m & (s[..., 3] > 0)


def _lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def _dark(c, f=0.7):
    return tuple(int(v * f) for v in c)


def ramp_of(s, rows, exclude=(), share=0.08, at_most=3):
    """The colours of a band of rows (not ink, not `exclude`), as a ramp dark to light."""
    part = s[rows]
    a = (part[..., 3] > 0) & ~_is(part, [INK] + list(exclude))
    if not a.any():
        return []
    cs, n = np.unique(part[a][:, :3], axis=0, return_counts=True)
    keep = [tuple(int(v) for v in c) for c, k in sorted(zip(cs, n), key=lambda t: -t[1]) if k >= share * a.sum()][:at_most]
    return sorted(keep, key=_lum)


def ramp3(r):
    """A ramp of exactly three: dark, mid, light."""
    if not r:
        return [(60, 60, 70)] * 3
    if len(r) == 1:
        return [_dark(r[0], 0.78), r[0], r[0]]
    if len(r) == 2:
        return [r[0], r[1], r[1]]
    return [r[0], r[len(r) // 2], r[-1]]


def split(s, hip, legcols, skin_reach=0):
    """A sprite parted at the hips (`hip`: rows of legs above the floor). Returns the mask of the
    body: everything above the cut, and below it what is not legs (a hand, a cup, a coat tail)
    with its outline."""
    a = s[..., 3] > 0
    cut = s.shape[0] - hip
    up = a.copy()
    up[cut:] = False
    below = a.copy()
    below[:cut] = False
    below[s.shape[0] - 4:] = False
    ink = _is(s, [INK])
    other = below & ~ink & ~_is(s, legcols)
    if skin_reach:
        # (legs of skin: a hand that hangs just under the cut is still a hand)
        near = np.zeros_like(a)
        near[cut:cut + skin_reach] = True
        other |= below & near & _is(s, SKIN) & ndi.binary_dilation(up | other, np.ones((3, 3)), iterations=skin_reach)
    other = ndi.binary_opening(other, np.ones((2, 2))) | (other & ndi.binary_dilation(up, iterations=2))
    lab, n = ndi.label(other, structure=np.ones((3, 3)))
    keep = np.zeros_like(other)
    for i in range(1, n + 1):
        m = lab == i
        # (only what hangs from the body: it touches the cut or reaches near it)
        if m.sum() >= 3 and np.where(m.any(1))[0].min() <= cut + 3:
            keep |= m
    edge = below & ink & ndi.binary_dilation(keep, np.ones((3, 3)))
    return up | keep | edge, cut


# ---------------------------------------------------------------- side view

def _stamp(mask, tmap, x, y, w, t):
    r = w / 2.0
    y0, y1 = int(np.floor(y - r)), int(np.ceil(y + r))
    x0, x1 = int(np.floor(x - r)), int(np.ceil(x + r))
    for py in range(max(y0, 0), min(y1 + 1, mask.shape[0])):
        for px in range(max(x0, 0), min(x1 + 1, mask.shape[1])):
            if (px + 0.5 - x) ** 2 + (py + 0.5 - y) ** 2 <= r * r + 0.01:
                if not mask[py, px]:
                    tmap[py, px] = t
                mask[py, px] = True


def _shade(layer, mask, tmap, bands):
    """Fills a limb: per row light on its left pixel, dark on its right, the middle between."""
    for y in range(mask.shape[0]):
        xs = np.where(mask[y])[0]
        if not len(xs):
            continue
        for x in xs:
            ramp = next(r for t_end, r in bands if tmap[y, x] <= t_end + 1e-6)
            left = not mask[y, x - 1] if x > 0 else True
            right = not mask[y, x + 1] if x + 1 < mask.shape[1] else True
            c = ramp[2] if (left and not right) else (ramp[0] if right else ramp[1])
            layer[y, x] = c + (255,)


def _ring(layer, mask):
    ring = ndi.binary_dilation(mask) & ~mask
    layer[ring] = INK + (255,)
    return mask | ring


def shoe_drop(pitch, length):
    """How far under the ankle a shoe at this pitch reaches."""
    ca, sa = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    return max(1.6 * ca + u * sa for u in (-1.2, length)) + 1.5


def draw_leg(canvas, hip, ankle, pitch, bands, shoe, w, bone):
    """One leg from the side on `canvas`: thigh and shin (two bones, the knee forward), the shoe.
    hip, ankle: (x, y) floats; pitch: the shoe's angle (positive: heel up); bands: [(t_end, ramp)]
    along the leg; shoe: (upper colour, sole colour); w: (width at the hip, at the ankle)."""
    hx, hy = hip
    ax, ay = ankle
    d = float(np.hypot(ax - hx, ay - hy))
    l = max(d, bone * 2) / 2.0
    # the knee: on the forward side of the line from hip to ankle
    mx, my = (hx + ax) / 2.0, (hy + ay) / 2.0
    off = np.sqrt(max(l * l - (d / 2.0) ** 2, 0.0))
    ux, uy = (ay - hy) / max(d, 1e-6), -(ax - hx) / max(d, 1e-6)      # normal, pointing forward (x+)
    if ux < 0:
        ux, uy = -ux, -uy
    kx, ky = mx + ux * off, my + uy * off
    mask = np.zeros(canvas.shape[:2], bool)
    tmap = np.ones(canvas.shape[:2], float)
    n = 36
    for i in range(n + 1):
        t = i / n
        if t < 0.5:
            x, y = hx + (kx - hx) * t * 2, hy + (ky - hy) * t * 2
        else:
            x, y = kx + (ax - kx) * (t - 0.5) * 2, ky + (ay - ky) * (t - 0.5) * 2
        _stamp(mask, tmap, x, y, w[0] + (w[1] - w[0]) * t, t)
    layer = np.zeros_like(canvas)
    _shade(layer, mask, tmap, bands)
    # the shoe: from the heel to the toe, turned by its pitch about the ankle
    ca, sa = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    sm = np.zeros_like(mask)
    st = np.zeros_like(tmap)
    for i in range(13):
        u = -1.2 + (shoe[2] + 1.2) * i / 12.0          # along the foot, from the heel
        _stamp(sm, st, ax + u * ca - 1.6 * sa, ay + 1.6 * ca + u * sa, 3.0 if u < shoe[2] - 1 else 2.4, 0)
    for y in range(sm.shape[0]):
        for x in np.where(sm[y])[0]:
            under = y + 1 >= sm.shape[0] or not sm[y + 1, x]
            layer[y, x] = (shoe[1] if under else shoe[0]) + (255,)
    whole = _ring(layer, mask | sm)
    canvas[whole] = layer[whole]


# Ankle tables for the eight phases of the near leg (the far leg is four phases on): x in half
# steps A (forward +), lift in pixels, the shoe's pitch.
SIDE_X = [1.0, 0.5, 0.0, -0.5, -1.0, -0.75, 0.0, 0.7]
SIDE_LIFT = [0.0, 0.0, 0.0, 0.0, 0.0, 3.0, 3.5, 1.5]      # (over what the pitch itself lifts)
SIDE_PITCH = [-22.0, 0.0, 0.0, 10.0, 38.0, 48.0, 12.0, -14.0]


def side_walk(uppers, cfg, snap):
    """uppers: eight (sprite, mask) of the body above the hips, in phase order, each with the
    sprite's hip point x. Returns eight frames (bottom row = the floor) and the stride."""
    H = cfg["hip"]
    A = cfg.get("A", max(4, round(H * 0.36)))
    bands = cfg["bands"]
    far_bands = [(t, [snap(_dark(c)) for c in r]) for t, r in bands]
    shoe = cfg["shoe"]
    far_shoe = (snap(_dark(shoe[0])), snap(_dark(shoe[1])), shoe[2])
    w = cfg.get("w", (5.0, 3.4))
    gap = cfg.get("depth", 1.0)                    # the far leg stands a little higher and further
    out, anchor = [], []
    joint = cfg.get("joint", 1.0)
    # (one height for all eight: the head is the top of every body, so it only moves by the bob)
    h_ref = int(np.median([u[0].shape[0] for u in uppers[:8]]))
    for k in range(len(uppers)):
        s, m, hipx = uppers[k]
        stand = k >= 8                              # (a ninth body: the idle's, on standing legs)
        bob = BOB[k] if not stand else 0
        if stand:
            h_ref = s.shape[0]
        pad, top = 24, 2
        ground = h_ref + top                        # the row under the soles
        canvas = np.zeros((ground, s.shape[1] + 2 * pad, 4), np.uint8)
        crouch = int(cfg.get("crouch_now", 0)) if stand else 0      # (the ready stance: the hips lower, the knees bent)
        hy = ground - H + bob + joint + crouch
        hx = pad + hipx
        for far in (True, False):
            p = (k + 4) % 8 if far else k
            stance = cfg.get("stance_now", (0.45, -0.1))
            sx, sl, sp = (SIDE_X[p], SIDE_LIFT[p], SIDE_PITCH[p]) if not stand else ((stance[0] if far else stance[1]), 0.0, 0.0)
            ax = hx + sx * A + (0.6 if far else -0.4)
            ay = ground - shoe_drop(sp, shoe[2]) - sl * cfg.get("lift", 1.0) - (gap if far else 0.0)
            draw_leg(canvas, (hx + (0.8 if far else -0.4), hy), (ax, ay), sp, far_bands if far else bands,
                     far_shoe if far else shoe, w, (H - 3.1 - joint) / 2.0)
        # the body on top, moved by the bob
        reg = canvas[top + bob + crouch:top + bob + crouch + s.shape[0], pad:pad + s.shape[1]]
        mm = m[:reg.shape[0]]
        reg[mm] = s[:reg.shape[0]][mm]
        f, ax = trim(dewhisker(canvas), pad + hipx)
        out.append(f)
        anchor.append(ax)
    return out, anchor, A / 2.0


def dewhisker(s):
    """Takes off outline that outlines nothing: ink pixels with no coloured pixel beside them
    (also diagonally), left where a hand's or a leg's outline was cut loose from its fill."""
    out = s.copy()
    for _ in range(3):
        a = out[..., 3] > 0
        ink = _is(out, [INK])
        colour = a & ~ink
        loose = ink & ~ndi.binary_dilation(colour, np.ones((3, 3)))
        if not loose.any():
            break
        out[loose] = 0
    return out


def trim(s, x=0.0):
    """Empty rows off the top and empty columns off the sides; the bottom row stays the floor.
    Returns the frame and where column x of the untrimmed frame is in it."""
    a = s[..., 3] > 0
    r = np.where(a.any(1))[0]
    c = np.where(a.any(0))[0]
    return s[r.min():, c.min():c.max() + 1], x - c.min()


# ---------------------------------------------------------------- front and back view

def _squash(piece, rows, lo=0.3, hi=0.75):
    """A leg piece `rows` shorter (or longer when negative): rows taken out of (or doubled in) its
    middle, the top where it was."""
    if rows == 0:
        return piece
    h = piece.shape[0]
    a, b = int(h * lo), max(int(h * hi), int(h * lo) + abs(rows) + 1)
    b = min(b, h - 2)
    mid = list(range(a, b))
    if rows > 0:
        drop = set(np.round(np.linspace(a, b - 1, min(rows, len(mid)))).astype(int).tolist())
        keep = [y for y in range(h) if y not in drop]
    else:
        dup = np.round(np.linspace(a, b - 1, -rows)).astype(int).tolist()
        keep = sorted(list(range(h)) + dup)
    return piece[keep]


# Per phase of a leg (the other leg is four phases on): rows its foot is off the floor seen from
# the front (walking to the viewer: the forward foot is low, the swinging one high) and from
# behind (the forward foot is far: higher).
FRONT_RAISE = [0, 0, 0, 0, 1, 3, 4, 2]
BACK_RAISE = [1, 0, 0, 0, 0, 2, 4, 3]
FRONT_SHADE = [0, 0, 0, 0, 1, 1, 0, 0]          # the leg behind is a step darker
BACK_SHADE = [1, 0, 0, 0, 0, 0, 0, 1]
FRONT_KNEE = [0, 0, 0, 0, 0, 0, 1, 1]           # the knee comes to the viewer: the thigh catches the light
BACK_SOLE = [0, 0, 0, 0, 1, 1, 1, 1]            # from behind the lifted foot shows its sole
ARM = [2, 1, 0, -1, -2, -1, 0, 1]
SWAY = [0, 1, 1, 0, 0, -1, -1, 0]


def front_walk(base, cfg, snap, back=False):
    """base: the standing sprite (bottom row = the soles). Returns eight frames (bottom row = the floor)."""
    H = cfg["hip"]
    legcols = cfg["legcols"]
    upm, cut = split(base, H, legcols, cfg.get("skin_reach", 0))
    a = base[..., 3] > 0
    legm = a & ~upm
    legm[:cut] = False
    # (a pixel-thin bit that sticks out of the legs is a hand's outline: it goes with the body)
    thick = ndi.binary_opening(legm, np.ones((2, 2)))
    upm = upm | (legm & ~thick)
    legm = thick
    # (and so does what lies beside the legs at hip height: wider than the thighs under it)
    lowc = np.where(legm[cut + 4:cut + 9].any(0))[0]
    if len(lowc):
        beside = legm.copy()
        beside[:, lowc.min() - 1:lowc.max() + 2] = False
        beside[cut + 5:] = False
        upm = upm | beside
        legm = legm & ~beside
    h, wd = a.shape
    # the middle between the legs: the column, near the body's middle, with least leg colour low down
    cols = np.where(legm.any(0))[0]
    x0, x1 = cols.min(), cols.max()
    low = legm[cut + (h - cut) // 2:]
    inkm = _is(base, [INK])
    score = [(low[:, x].sum() - 0.9 * (low[:, x] & inkm[cut + (h - cut) // 2:, x]).sum(), abs(x - (x0 + x1) / 2.0)) for x in range(x0 + 2, x1 - 1)]
    xc = cfg.get("mid", x0 + 2 + int(np.argmin([sc[0] + 0.3 * sc[1] for sc in score])))
    legs = np.where(legm[..., None], base, 0)
    pieces = [legs[cut:, :xc + 1].copy(), legs[cut:, xc:].copy()]      # the viewer's left, right
    offs = [0, xc]
    if cfg.get("mirror_leg"):
        # (a base caught mid-step: the leg that stands, mirrored, is the other leg too)
        solid = [int((pc[..., 3] > 0).sum()) for pc in pieces]
        good = int(np.argmax(solid)) if cfg["mirror_leg"] is True else {"L": 0, "R": 1}[cfg["mirror_leg"]]
        g = pieces[good]
        gc = np.where((g[..., 3] > 0).any(0))[0]
        g = g[:, gc.min():gc.max() + 1]
        if good == 0:
            pieces = [g, g[:, ::-1]]
            offs = [xc + 1 - g.shape[1], xc]
        else:
            pieces = [g[:, ::-1], g]
            offs = [xc + 1 - g.shape[1], xc + gc.min()]
            offs[1] = xc
        offs[0] = max(offs[0], 0)
    raise_t = BACK_RAISE if back else FRONT_RAISE
    shade_t = BACK_SHADE if back else FRONT_SHADE
    amp = cfg.get("raise", 1.0)
    # the arms: what is outside the trunk, from the shoulders down
    up = np.where(upm[..., None], base, 0)
    rows = np.where(upm.any(1))[0]
    aw = cfg.get("arm_w", 4)
    sh = cfg.get("shoulder", int(rows.min() + (cut - rows.min()) * 0.55))
    band = upm[sh:]
    bc = np.where(band.any(0))[0]
    bx0, bx1 = bc.min(), bc.max()
    still = cfg.get("still", "")
    out, anchor = [], []
    a45 = a[: max(int(h * 0.45), 1)].sum(0).astype(float)
    mid_x = float((a45 * (np.arange(wd) + 0.5)).sum() / max(a45.sum(), 1.0))      # the body's middle (head and chest)
    for k in list(range(8)) + [None]:
        # (k None: standing, both feet down, arms as drawn)
        bob = BOB[k] if k is not None else 0
        canvas = np.zeros((h + 4, wd + 4, 4), np.uint8)
        order = []
        for side in (0, 1):
            p = (k if side == 0 else (k + 4) % 8) if k is not None else 0
            r = int(round(raise_t[p] * amp)) if k is not None else 0
            piece = _squash(pieces[side], r + bob)
            if cfg.get("edge") or cfg.get("toe"):
                # (dark legs on a dark floor: a lighter edge on each leg's lit side and a lighter shoe top, so the step reads)
                piece = piece.copy()
                solid = (piece[..., 3] > 0) & ~_is(piece, [INK])
                shoe_from = max(piece.shape[0] - int(cfg.get("shoe_rows", 4)), 0)
                if cfg.get("edge"):
                    left = np.zeros_like(solid)
                    left[:, 1:] = solid[:, :-1]
                    m = solid & ~left
                    m[:2] = False
                    m[shoe_from:] = False
                    piece[..., :3][m] = _hex(cfg["edge"])
                if cfg.get("toe"):
                    m = solid.copy()
                    m[:shoe_from] = False
                    above = np.zeros_like(solid)
                    above[1:] = solid[:-1]
                    above[:shoe_from + 1] = False
                    piece[..., :3][m & ~above] = _hex(cfg["toe"])
            if shade_t[p] and k is not None:
                m = (piece[..., 3] > 0) & ~_is(piece, [INK])
                m[:2] = False
                piece = piece.copy()
                if m.any():
                    piece[..., :3][m] = [snap(_dark(tuple(int(v) for v in c), cfg.get("shade", 0.78))) for c in piece[..., :3][m]]
            if k is not None and not back and FRONT_KNEE[p] and cfg.get("knee", True):
                piece = piece.copy()
                m = (piece[..., 3] > 0) & ~_is(piece, [INK])
                m[:2] = False
                m[int(piece.shape[0] * 0.5):] = False
                # (a step up the leg's own ramp: never a colour the figure does not have)
                rmp = ramp_of(piece, slice(2, max(int(piece.shape[0] * 0.5), 3)), (), 0.15, 3)
                up1 = {c: rmp[min(i + 1, len(rmp) - 1)] for i, c in enumerate(rmp)}
                if m.any():
                    piece[..., :3][m] = [up1.get(tuple(int(v) for v in c), tuple(int(v) for v in c)) for c in piece[..., :3][m]]
            if k is not None and back and BACK_SOLE[p] and cfg.get("sole", True):
                piece = piece.copy()
                # (the sole: the shoe's own lightest colour, flat, so the lifted heel shows against the floor)
                m = (piece[..., 3] > 0) & ~_is(piece, [INK])
                m[:max(piece.shape[0] - 4, 0)] = False
                if m.any():
                    cs_ = [tuple(int(v) for v in c) for c in np.unique(piece[..., :3][m], axis=0)]
                    piece[..., :3][m] = max(cs_, key=_lum)
            order.append((r, side, piece))
        # (the higher foot is the one further away: drawn first)
        for r, side, piece in sorted(order, key=lambda t: -t[0] if not back else t[0]):
            y = cut + bob
            # (the hips sway: over the leg that carries, so the legs stand a pixel to the other side)
            x = offs[side] + 2 + (SWAY[k] * cfg.get("sway", 1) if k is not None else 0)
            reg = canvas[y:y + piece.shape[0], x:x + piece.shape[1]]
            pm = piece[..., 3] > 0
            reg[pm] = piece[pm]
        body = up.copy()
        bm = upm.copy()
        for side, cols_ in ((0, slice(bx0, bx0 + aw)), (1, slice(bx1 - aw + 1, bx1 + 1))):
            if ("L" if side == 0 else "R") in still or k is None:
                continue
            # (the arm on the side of the leg that is forward swings back)
            n = ARM[k] if side == 1 else -ARM[k]
            n = int(round(n * cfg.get("arm", 2.5))) * (-1 if back else 1)
            if n == 0:
                continue
            col = body[sh:, cols_]
            cm = col[..., 3] > 0
            rws = np.where(cm.any(1))[0]
            if not len(rws):
                continue
            arm = col[:rws.max() + 1]
            new = _squash(arm, -n, 0.2, 0.8)
            col[:] = 0
            # (the shoulder goes with the arm: a pixel lower on the arm that swings to the camera, a pixel higher on the other)
            dy = (1 if n > 0 else -1) if cfg.get("shoulder_shift", True) and abs(n) >= 2 else 0
            if dy >= 0:
                mrows = min(new.shape[0], col.shape[0] - dy)
                col[dy:dy + mrows] = new[:mrows]
                if dy:
                    # (the row the shoulder left: the body's own colour of the row under it, so no notch shows)
                    top = col[1].copy()
                    inner = slice(1, None) if side == 0 else slice(None, -1)
                    col[0][inner] = top[inner]
            else:
                mrows = min(new.shape[0] - 1, col.shape[0])
                col[:mrows] = new[1:1 + mrows]
                up_row = body[sh - 1, cols_]
                free = up_row[..., 3] == 0
                up_row[free] = new[0][free]
        bm = body[..., 3] > 0
        full = np.concatenate([np.zeros_like(canvas[:2]), canvas[:h]], 0)       # two spare rows on top
        reg = full[2 + bob:2 + bob + h]
        reg = reg[:, 2:2 + wd]
        reg[bm[:reg.shape[0]]] = body[:reg.shape[0]][bm[:reg.shape[0]]]
        f, ax = trim(dewhisker(full), 2 + mid_x)
        out.append(f)
        anchor.append(ax)
    return out[:8], out[8], anchor
