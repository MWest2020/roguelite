#!/usr/bin/env python3
"""The anchors of a hero's sheet: per row (s, d, u) and column the point in the cell where a worn
item of a zone attaches. build.py calls `anchors()` on every finished hero sheet and writes the
result in figures.json ("anchors"), so the anchors always belong to the sheet that is in the game.

Zones: head_top (middle of the top of the hair), eyes (between the eyes; from behind the same
height on the back of the head), mouth, neck (the collar's middle), torso (the chest's middle),
left_hand and right_hand (the hand's middle; the character's own left and right), back (between
the shoulder blades; from the front it is hidden and the torso point is given), feet (the middle
of what stands on the floor).

How: the head is found in every frame by laying the row's first walk frame's head (the head the
head lock uses) where its colours match best; the hands are the far ends of the skin-coloured
pieces outside the head; the rest follows from the head, the hips and the feet.
`check()` draws the anchors over the sheet at 4x.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ZONES = ["head_top", "eyes", "mouth", "neck", "torso", "left_hand", "right_hand", "back", "feet"]
SKIN = [(0x7A, 0x4A, 0x3A), (0xB8, 0x76, 0x5A), (0xE0, 0xA0, 0x7A), (0xF6, 0xC8, 0xA0), (0xFF, 0xE4, 0xC8)]
COLOURS = {"head_top": (255, 255, 255), "eyes": (0, 229, 255), "mouth": (255, 46, 136), "neck": (255, 216, 74),
           "torso": (155, 229, 100), "left_hand": (77, 163, 255), "right_hand": (229, 72, 77), "back": (177, 77, 255),
           "feet": (255, 159, 28)}


def _neck_row(a):
    rows = np.where(a.any(1))[0]
    top, h = rows.min(), rows.max() - rows.min() + 1
    lo, hi = top + int(h * 0.28), top + int(h * 0.58)
    w = a[lo:hi].sum(1).astype(float)
    return lo + int(np.where(w <= w.min() + 0.5)[0].max())


def _find_head(cell, head, hm, ymax=None):
    """Where the template head lies in a cell: the offset with most pixels of the same colour
    (a solid pixel of another colour counts a little: the shape)."""
    hh, hw = hm.shape
    ch, cw = cell.shape[:2]
    pad = 6
    c = np.pad(cell, ((pad, pad), (pad, pad), (0, 0)))
    best = (-1.0, 0, 0)
    for y in range(0, (ch + 2 * pad - hh + 1) if ymax is None else min(ymax + pad + 1, ch + 2 * pad - hh + 1)):
        for x in range(0, cw + 2 * pad - hw + 1):
            win = c[y:y + hh, x:x + hw]
            solid = win[..., 3] > 0
            same = (win[..., :3] == head[..., :3]).all(-1) & solid & hm
            score = same.sum() + 0.25 * (solid & hm).sum() - 0.02 * y
            if score > best[0]:
                best = (score, x - pad, y - pad)
    return best[1], best[2], best[0] / max(hm.sum(), 1)


def _row_x(a, y, near, reach=9):
    """The middle of what is solid in row y within `reach` of x = near."""
    y = int(min(max(y, 0), a.shape[0] - 1))
    xs = np.where(a[y])[0]
    xs = xs[np.abs(xs - near) <= reach]
    return float(xs.mean()) if len(xs) else float(near)


def anchors_of_row(cells, facing, foot):
    """cells: the sixteen RGBA cells of one row. Returns {zone: [[x, y] x 16]}."""
    a0 = cells[0][..., 3] > 0
    rows0 = np.where(a0.any(1))[0]
    nr = _neck_row(a0)
    head = cells[0][rows0.min():nr]
    cols = np.where((head[..., 3] > 0).any(0))[0]
    head = head[:, cols.min():cols.max() + 1]
    hm = head[..., 3] > 0
    hh, hw = hm.shape
    top_xs = np.where(hm[:2].any(0))[0]
    top_dx = float(top_xs.mean())
    mid_dx = (hw - 1) / 2.0
    face = {"s": 0.74, "d": 0.5, "u": 0.5}[facing]
    skin = {c for c in SKIN if ((head[..., :3] == c).all(-1) & hm).sum() >= 3} or set(SKIN[1:4])
    out = {z: [] for z in ZONES}
    for cell in cells:
        a = cell[..., 3] > 0
        if not a.any():
            for z in ZONES:
                out[z].append([foot[0], foot[1] - 1])
            continue
        rows = np.where(a.any(1))[0]
        top, bottom = int(rows.min()), int(rows.max())
        h = bottom - top + 1
        hx, hy, _ = _find_head(cell, head, hm)
        head_top = (hx + top_dx, hy)
        eyes = (hx + face * (hw - 1), hy + 0.56 * hh)
        mouth = (hx + (face if facing != "s" else 0.8) * (hw - 1), hy + 0.80 * hh)
        ny = min(hy + hh, bottom)
        neck = (_row_x(a, ny, hx + mid_dx, 5), ny)
        # (the hips: the middle of what is solid about three fifths down the body under the head)
        body = max(bottom - ny, 4)
        hip_y = ny + int(body * 0.42)
        hips = np.where(a[min(hip_y, bottom)])[0]
        hip_x = float(np.median(hips)) if len(hips) else neck[0]
        ty = ny + body * 0.2
        tx = neck[0] * 0.6 + hip_x * 0.4
        torso = (tx, ty)
        by = ny + body * 0.13
        back = {"s": (tx - 4, by), "d": torso, "u": (tx, by)}[facing]
        low = np.where(a[max(bottom - 2, 0):bottom + 1].any(0))[0]
        feet = (float(low.mean()), bottom)
        # Hands: skin outside the head and the neck, above the shoes.
        sk = np.zeros_like(a)
        for c in skin:
            sk |= (cell[..., :3] == c).all(-1) & a
        y0, y1, x0, x1 = max(hy - 1, 0), max(hy + hh + 1, 0), max(hx - 1, 0), max(hx + hw + 1, 0)
        sk[y0:y1, x0:x1] = False
        yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
        sk &= ~((yy <= ny + 3) & (yy >= ny - 2) & (np.abs(xx - neck[0]) <= 4))
        sk &= yy < bottom - max(int(body * 0.12), 3)
        if facing != "s":
            # (an open collar shows skin on the chest: not a hand)
            sk &= ~((np.abs(xx - tx) <= 3) & (yy < hip_y))
        labm, n = ndi.label(sk, structure=np.ones((3, 3)))
        ends = []
        for i in range(1, n + 1):
            ys, xs = np.where(labm == i)
            if len(ys) < 2:
                continue
            d = (xs - neck[0]) ** 2 + (ys - neck[1]) ** 2
            far = np.argsort(-d)[:4]
            ends.append((len(ys), float(xs[far].mean()), float(ys[far].mean())))
        hand_y = ny + body * 0.45
        reach = max(hw * 0.55, 6)
        if facing == "s":
            ends.sort(reverse=True)
            near = ends[0][1:] if ends else (tx + 2, hand_y)
            farh = ends[1][1:] if len(ends) > 1 else (2 * tx - near[0], near[1])
            right, left = near, farh           # (facing right: the near arm is the character's right)
        else:
            lefts = [e for e in ends if e[1] < tx]
            rights = [e for e in ends if e[1] >= tx]
            vl = max(lefts)[1:] if lefts else (tx - reach, hand_y)       # the viewer's left
            vr = max(rights)[1:] if rights else (tx + reach, hand_y)
            right, left = (vl, vr) if facing == "d" else (vr, vl)
        def on_body(p):
            # (a hand given by rule, not found: on the nearest solid pixel)
            x, y = int(round(p[0])), int(round(p[1]))
            if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and a[y, x]:
                return p
            ys, xs = np.where(a)
            k = ((xs - p[0]) ** 2 + (ys - p[1]) ** 2).argmin()
            return (float(xs[k]), float(ys[k]))
        left, right = on_body(left), on_body(right)
        vals = {"head_top": head_top, "eyes": eyes, "mouth": mouth, "neck": neck, "torso": torso, "left_hand": left,
                "right_hand": right, "back": back, "feet": feet}
        for z in ZONES:
            x, y = vals[z]
            out[z].append([int(round(min(max(x, 0), a.shape[1] - 1))), int(round(min(max(y, 0), a.shape[0] - 1)))])
    return out


def anchors(px, cw, ch, foot, facings=("s", "d", "u")):
    """px: the finished sheet (RGBA array). Returns {zone: {"s": [[x, y] x 16], "d": ..., "u": ...}}."""
    out = {z: {} for z in ZONES}
    for r, facing in enumerate(facings):
        cells = [px[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] for c in range(px.shape[1] // cw)]
        row = anchors_of_row(cells, facing, foot)
        for z in ZONES:
            out[z][facing] = row[z]
    return out


def check(sheet, meta, path, scale=4):
    """The sheet at 4x with every anchor as a coloured dot (a legend row on top)."""
    cw, ch = meta["cell"]
    from PIL import ImageDraw
    legend = 14
    img = Image.new("RGBA", (sheet.width * scale, sheet.height * scale + legend), (40, 58, 72, 255))
    img.alpha_composite(sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST), (0, legend))
    d = ImageDraw.Draw(img)
    x = 4
    for z in ZONES:
        d.rectangle([x, 3, x + 7, 10], fill=COLOURS[z] + (255,))
        d.text((x + 11, 1), z, fill=(230, 236, 240, 255))
        x += 22 + 7 * len(z)
    for z in ZONES:
        for r, facing in enumerate(meta["facings"]):
            for c, (ax, ay) in enumerate(meta["anchors"][z][facing]):
                X, Y = (c * cw + ax) * scale, (r * ch + ay) * scale + legend
                d.rectangle([X - 1, Y - 1, X + scale, Y + scale], fill=COLOURS[z] + (255,), outline=(0, 0, 0, 255))
    img.save(path)
