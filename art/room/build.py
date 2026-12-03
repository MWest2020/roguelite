"""Build the Theme B room kit (direction A) for the 480x270 game grid.

Inputs: raw/props.jpg and raw/wall.jpg, generated with agy with the approved style frame A as the
reference image (provenance.yml), and the frame's own colours (art/style-frames/a/gameplay.png).
Everything is snapped to the real grid here, no image model output is used unsnapped:
  * props and wall pieces: cut out of the flat magenta background, reduced to their game size
    with a palette-mode filter (each game pixel takes the most common colour of its source block,
    dark lines weighted up), then locked to the room palette (frame A's colours plus the theme
    tokens of style guide §2);
  * the room base (floor, walls, light, floor cables) is drawn here on the grid: frame A's
    carpet checker, ordered-dither light cones under the panels, the wall with skirting and trim;
  * doors (locked and open) for the back wall, the side walls and the front strip.
Run: python3 art/room/build.py   (needs Pillow and numpy)
Writes: themes/b_helpdesk/room/*.png and art/room/preview.png (the kit on one sheet).
The layout numbers match game/view.gd (480x270, 2 world units per pixel, room offset 6 px) and
core/room_layout.gd (walls, doors, obstacles).
"""
from pathlib import Path

import numpy as np
from PIL import Image

S = Path(__file__).resolve().parent
REPO = S.parent.parent
OUT = REPO / "themes" / "b_helpdesk" / "room"
W, H = 480, 270
HUD = 18           # HUD band (drawn by the game over the top of the base)
WALL_BOTTOM = 56   # where the back wall meets the floor (theme.json room.wallBottom)
SIDE = 12          # side walls, x 0-12 and 468-480
FLOOR_BOTTOM = 264 # the front wall strip starts here
TOP_DOOR = (225, 255)
SIDE_DOOR = (137, 167)
SLANT = 8          # extra side-wall width at the top (perspective)

# Frame A's colours (sampled from art/style-frames/a/gameplay.png) and the theme tokens.
INK = (20, 18, 28)
NIGHT = (30, 34, 48)
OUTER = (9, 5, 23)
LINE = (31, 34, 53)
WALL = (70, 87, 93)
WALL_DARK = (53, 69, 87)
WALL_LIGHT = (86, 100, 106)
TILE_A = (55, 75, 99)
TILE_B = (44, 59, 83)
TILE_ACC = (60, 83, 105)
LIT_1 = (87, 120, 130)
LIT_2 = (99, 136, 140)
LIGHT = (181, 231, 203)
LIGHT_HI = (217, 242, 224)
ALERT = (229, 72, 77)
DOOR = (58, 60, 67)
DOOR_DARK = (40, 42, 50)

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def room_palette():
    """Frame A quantised to 40 colours plus the theme tokens: the lock for every room sprite."""
    fa = Image.open(REPO / "art" / "style-frames" / "a" / "gameplay.png").convert("RGB")
    q = fa.quantize(colors=40, method=Image.Quantize.MEDIANCUT)
    pal = [tuple(q.getpalette()[i * 3:i * 3 + 3]) for i in range(40)]
    # drop frame A's signal magentas (enemy shots) so props never take them
    pal = [c for c in pal if not (c[0] > 150 and c[2] > 100 and c[1] < 90)]
    tokens = [INK, NIGHT, (59, 69, 88), (86, 96, 122), (140, 147, 163), (200, 180, 142), (244, 241, 232),
              (232, 245, 200), (122, 78, 45), WALL, WALL_DARK, TILE_A, TILE_B, LIGHT, LIGHT_HI, DOOR, ALERT,
              # props: plant greens, terracotta, water blue, cardboard, cream plastic, screen teal
              (40, 88, 64), (62, 120, 80), (160, 84, 52), (196, 116, 76), (120, 170, 210), (176, 210, 236),
              (176, 140, 98), (214, 208, 176), (236, 232, 206), (38, 92, 96), (110, 116, 124), (150, 156, 164)]
    return np.array(pal + tokens, float)


PAL = None


def lock(img):
    """Maps every opaque pixel to the nearest room palette colour."""
    a = np.asarray(img.convert("RGBA")).copy()
    rgb = a[..., :3].reshape(-1, 3).astype(float)
    d = ((rgb[:, None, :] - PAL[None]) ** 2).sum(2)
    a[..., :3] = PAL[d.argmin(1)].reshape(a.shape[0], a.shape[1], 3).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def pieces(path, min_area=600):
    """Connected non-magenta blobs of a generated sheet, top to bottom, left to right."""
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(int)
    # the magenta key and its blended fringe (red and blue both well above green)
    fg = ~(((a[..., 0] - a[..., 1]) > 70) & ((a[..., 2] - a[..., 1]) > 70))
    h, w = fg.shape
    small = fg[::4, ::4]
    sh, sw = small.shape
    lab = np.zeros(small.shape, int)
    n = 0
    boxes = []
    for y in range(sh):
        for x in range(sw):
            if small[y, x] and lab[y, x] == 0:
                n += 1
                stack = [(y, x)]
                lab[y, x] = n
                y0 = y1 = y
                x0 = x1 = x
                cnt = 0
                while stack:
                    cy, cx = stack.pop()
                    cnt += 1
                    y0, y1, x0, x1 = min(y0, cy), max(y1, cy), min(x0, cx), max(x1, cx)
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < sh and 0 <= nx < sw and small[ny, nx] and lab[ny, nx] == 0:
                            lab[ny, nx] = n
                            stack.append((ny, nx))
                if cnt * 16 >= min_area:
                    boxes.append((x0 * 4, y0 * 4, x1 * 4 + 4, y1 * 4 + 4))
    rows = sorted(boxes, key=lambda b: (0 if (b[1] + b[3]) / 2 < h / 2 else 1, b[0]))
    return im, fg, rows


def reduce(im, fg, box, size):
    """Palette-mode reduction of one blob to `size` (w, h) game pixels."""
    x0, y0, x1, y1 = box
    src = np.asarray(im.crop(box)).astype(float)
    mask = fg[y0:y1, x0:x1]
    h, w = mask.shape
    tw, th = size
    out = np.zeros((th, tw, 4), np.uint8)
    flat = src[mask]
    q = Image.fromarray(flat.reshape(1, -1, 3).astype("uint8")).quantize(colors=24, method=Image.Quantize.MEDIANCUT)
    pal = np.array(q.getpalette()[:72], float).reshape(-1, 3)
    lum = pal.sum(1)
    for y in range(th):
        ya = int(y * h / th)
        yb = max(ya + 1, int((y + 1) * h / th))
        for x in range(tw):
            xa = int(x * w / tw)
            xb = max(xa + 1, int((x + 1) * w / tw))
            m = mask[ya:yb, xa:xb]
            if m.mean() < 0.4:
                continue
            blk = src[ya:yb, xa:xb][m]
            idx = np.argmin(((blk[:, None, :] - pal[None]) ** 2).sum(2), 1)
            cnt = np.bincount(idx, minlength=len(pal)).astype(float)
            cnt[lum < 150] *= 1.5
            out[y, x, :3] = pal[cnt.argmax()]
            out[y, x, 3] = 255
    return lock(Image.fromarray(out, "RGBA"))


def fit(im, fg, box, width):
    x0, y0, x1, y1 = box
    return reduce(im, fg, box, (width, max(1, round((y1 - y0) * width / (x1 - x0)))))


def outline(sp):
    """Closes the silhouette with a 1-pixel ink line where the reduction left none."""
    a = np.asarray(sp).copy()
    op = a[..., 3] > 0
    h, w = op.shape
    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    big = np.zeros((h + 2, w + 2), bool)
    big[1:-1, 1:-1] = op
    ring = big.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(big, dy, 0), dx, 1)
    out[ring & ~big] = INK + (255,)
    out[1:-1, 1:-1][op] = a[op]
    return Image.fromarray(out, "RGBA")


def compose(parts, size, anchor="bottom"):
    """Places (sprite, x) pairs side by side on a canvas, bottoms aligned."""
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    for sp, x, *dy in parts:
        y = size[1] - sp.height - (dy[0] if dy else 0)
        canvas.alpha_composite(sp, (x, y))
    return canvas


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / name, optimize=True)
    return img


def dither(level, x, y):
    return level > BAYER[y % 4, x % 4]


def band(level, edge, x, y, seam=0.05):
    """True above `edge`; within `seam` of it, an ordered dither between the two sides."""
    if level >= edge + seam:
        return True
    if level <= edge - seam:
        return False
    return dither((level - (edge - seam)) / (2 * seam), x, y)


def build_base(props_im, props_fg, props_boxes):
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = OUTER
    # Floor: frame A's carpet checker, 24 px tiles, with a sparse weave speckle.
    for y in range(WALL_BOTTOM - 8, FLOOR_BOTTOM):
        for x in range(SIDE, W - SIDE):
            tx, ty = (x - SIDE) // 24, (y - 40) // 24
            c = TILE_A if (tx + ty) % 2 == 0 else TILE_B
            hsh = (x * 73856093 ^ y * 19349663) % 23
            if hsh == 0:
                c = TILE_ACC
            elif hsh == 1 and c == TILE_A:
                c = TILE_B
            img[y, x] = c
    # Light: cones under the two back-wall panels and two pools from unseen ceiling lights,
    # three banded levels (frame A's pools).
    lights = [(120, 54), (360, 54)]  # the panels' x (wall decor below)
    pools = [(160, 200, 62, 34), (320, 200, 62, 34)]
    for y in range(WALL_BOTTOM - 8, FLOOR_BOTTOM):
        for x in range(SIDE, W - SIDE):
            lv = 0.0
            for lx, ly in lights:
                t = (y - ly) / 120.0
                if 0 <= t <= 1:
                    half = 22 + 44 * t
                    edge = 1 - abs(x - lx) / half
                    if edge > 0:
                        lv = max(lv, min(1, edge * 2.2) * (1 - t) ** 1.2)
            for px, py, rx, ry in pools:
                d = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2
                if d < 1:
                    lv = max(lv, (1 - d) * 0.5)
            base = img[y, x].astype(float)
            # Hard bands with dither only in a thin seam at each band edge (the same rule as the
            # game's light layer, game/light_view.gd), not an all-over screen-door dither.
            k = 0.0
            if band(lv, 0.12, x, y):
                k = 0.22
            if band(lv, 0.3, x, y):
                k = 0.46
            if band(lv, 0.6, x, y):
                k = 0.6
            if k > 0:
                img[y, x] = (base + (np.array(LIT_2) - base) * k * 2).clip(0, 255) if k >= 0.5 else (base + (np.array(LIT_1) - base) * k * 2).clip(0, 255)
    # Vignette: the floor darkens one dithered step towards the walls and most in the bottom
    # corners (frame A's lower left is its darkest floor).
    for y in range(WALL_BOTTOM, FLOOR_BOTTOM):
        for x in range(SIDE, W - SIDE):
            dx = (x - W / 2) / (W / 2 - SIDE)
            dy = (y - 150) / 120.0
            v = max(0.0, (dx * dx * 1.0 + max(0.0, dy) ** 2 * 1.1) - 0.3)
            if v > 0 and dither(min(1.0, v * 1.6), x, y):
                img[y, x] = (img[y, x] * 0.72).astype(np.uint8)
            if v > 0.45 and dither(min(1.0, (v - 0.45) * 1.6), x, y):
                img[y, x] = (img[y, x] * 0.8).astype(np.uint8)
    # Ambient occlusion: a dark line and a dithered band along the wall bases.
    for x in range(SIDE, W - SIDE):
        img[WALL_BOTTOM, x] = LINE
        for y in (WALL_BOTTOM + 1, WALL_BOTTOM + 2):
            if dither(0.5 if y == WALL_BOTTOM + 1 else 0.25, x, y):
                img[y, x] = (img[y, x] * 0.75).astype(np.uint8)
    for y in range(WALL_BOTTOM, FLOOR_BOTTOM):
        img[y, SIDE] = LINE
        img[y, W - SIDE - 1] = LINE
        for x in (SIDE + 1, W - SIDE - 2):
            if dither(0.5, x, y):
                img[y, x] = (img[y, x] * 0.75).astype(np.uint8)
    # Back wall: trim, face, light below the panels, skirting.
    for y in range(0, WALL_BOTTOM):
        for x in range(SIDE, W - SIDE):
            c = np.array(WALL, float)
            for lx, _ in lights:
                t = (y - 26) / 30.0
                if 0 <= t <= 1:
                    half = 24 + 14 * t
                    e = 1 - abs(x - lx) / half
                    if e > 0:
                        lv = min(1, e * 1.6) * (1 - 0.5 * t)
                        if dither(lv, x, y):
                            c = np.array(WALL_LIGHT, float)
                        if lv > 0.6 and dither((lv - 0.6) * 2.0, x, y):
                            c = np.array(LIT_2, float)
            img[y, x] = c
    img[HUD:HUD + 2, SIDE:W - SIDE] = WALL_DARK
    img[HUD + 2, SIDE:W - SIDE] = WALL_LIGHT
    img[WALL_BOTTOM - 4:WALL_BOTTOM - 1, SIDE:W - SIDE] = WALL_DARK
    img[WALL_BOTTOM - 4, SIDE:W - SIDE] = LINE
    img[WALL_BOTTOM - 1, SIDE:W - SIDE] = LINE
    # Side walls in perspective (frame A's room box): 12 px at the front, widening to 12 + SLANT
    # at the top, so the room narrows towards the back wall. Outer edge, a light top cap, an ink
    # line, the inner face in shadow.
    for y in range(HUD, FLOOR_BOTTOM + 1):
        wy = SIDE + round(SLANT * (FLOOR_BOTTOM - y) / (FLOOR_BOTTOM - HUD))
        for x0, sgn in ((0, 1), (W - 1, -1)):
            for i in range(wy + 1):
                x = x0 + sgn * i
                if i < 3:
                    c = OUTER
                elif i < 5:
                    c = WALL_LIGHT
                elif i == 5:
                    c = LINE
                elif i == wy:
                    c = LINE
                else:
                    c = WALL_DARK if dither(0.25 + 0.5 * (i - 6) / max(1, wy - 6), x, y) else WALL
                img[y, x] = c
    base = Image.fromarray(img, "RGB").convert("RGBA")
    return base


CABLES = [
    [
        [(SIDE + 1, 250), (40, 244), (58, 258), (84, 252), (104, 262)],
        [(SIDE + 1, 232), (30, 236), (44, 226), (62, 230)],
        [(W - SIDE - 2, 120), (448, 128), (452, 146), (436, 158), (444, 176)],
        [(30, WALL_BOTTOM + 1), (34, 64), (52, 72), (48, 90), (SIDE + 1, 104)],
    ],
    [
        [(W - SIDE - 2, 240), (440, 246), (420, 236), (398, 250), (380, 262)],
        [(SIDE + 1, 150), (36, 156), (40, 176), (26, 190), (SIDE + 1, 200)],
        [(200, WALL_BOTTOM + 1), (204, 70), (186, 82), (170, 78)],
    ],
    [
        [(SIDE + 1, 120), (34, 112), (60, 124), (88, 118)],
        [(W - SIDE - 2, 70), (446, 84), (430, 92), (438, 110), (W - SIDE - 2, 124)],
        [(300, FLOOR_BOTTOM - 2), (306, 250), (330, 244), (352, 252), (370, FLOOR_BOTTOM - 2)],
    ],
]
# Wall decor per variant: (whiteboard x, clock x, notice board x), clear of the doors, the light
# panels and the back-wall furniture slots of game/room_view.gd.
WALL_DECOR = [(184, 264, 428), (420, 268, 186), (180, 432, 262)]


def draw_cables(base, variant):
    """Floor cables (frame A: bundles running from the walls): 2-pixel curves on the grid, an ink
    core with a dull highlight on the upper side."""
    px = base.load()
    paths = CABLES[variant]
    for pts in paths:
        last = None
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            steps = max(abs(x1 - x0), abs(y1 - y0)) * 2
            for k in range(steps + 1):
                t = k / steps
                # a gentle sag between the points
                x = round(x0 + (x1 - x0) * t)
                y = round(y0 + (y1 - y0) * t + 2 * np.sin(np.pi * t))
                if (x, y) == last:
                    continue
                last = (x, y)
                # a bundle: two 2-pixel cables side by side, highlight on top
                for off in (0, 3):
                    yy = y + off
                    if SIDE <= x < W - SIDE and WALL_BOTTOM < yy < FLOOR_BOTTOM - 1:
                        if px[x, yy - 1][:3] not in (LINE, INK):
                            px[x, yy - 1] = WALL + (255,)
                        px[x, yy] = LINE + (255,)
                        px[x, yy + 1] = INK + (255,)


def papers():
    """Loose sheets on the floor, drawn on the grid: dull paper in the floor's shadow, no ink
    outline and no white, so in greyscale they never read like an enemy shot (dark edge, white
    core)."""
    im = np.zeros((10, 15, 4), np.uint8)
    for (x, y, w, h) in ((0, 2, 6, 5), (5, 0, 6, 5), (8, 4, 6, 5)):
        im[y + 1:y + h + 1, x + 1:x + w + 1] = (40, 52, 72, 160)   # soft floor shadow
    for (x, y, w, h) in ((0, 2, 6, 5), (5, 0, 6, 5), (8, 4, 6, 5)):
        im[y:y + h, x:x + w] = (120, 134, 150, 255)
        im[y + 2, x + 1:x + w - 1] = (100, 114, 132, 255)
        im[y, x:x + w] = (134, 146, 160, 255)
    return Image.fromarray(im, "RGBA")


def main():
    global PAL
    PAL = room_palette()
    pim, pfg, pb = pieces(S / "raw" / "props.jpg")
    wim, wfg, wb = pieces(S / "raw" / "wall.jpg")
    assert len(pb) >= 11, f"props sheet: {len(pb)} pieces"
    # props.jpg, in prompt order: desk front, desk back, copier, water cooler, filing cabinet /
    # chair, tall plant, small plant, printer on cabinet, boxes, cables
    desk_f, desk_k, copier, cooler, cab, chair, plant, plant_s, printer, boxes, cables = pb[:11]
    kit = {}
    kit["desk"] = fit(pim, pfg, desk_f, 38)
    kit["desk-back-only"] = fit(pim, pfg, desk_k, 38)
    kit["copier"] = fit(pim, pfg, copier, 26)
    kit["cooler-only"] = fit(pim, pfg, cooler, 12)
    kit["cabinet-one"] = fit(pim, pfg, cab, 12)
    kit["chair"] = fit(pim, pfg, chair, 14)
    kit["plant"] = fit(pim, pfg, plant, 20)
    kit["plant-small"] = fit(pim, pfg, plant_s, 12)
    kit["printer-only"] = fit(pim, pfg, printer, 16)
    kit["boxes-only"] = fit(pim, pfg, boxes, 16)
    kit["cables"] = fit(pim, pfg, cables, 30)
    # Composite props that fill a 24 px obstacle (48 world units).
    one = kit["cabinet-one"]
    kit["cabinet"] = compose([(one, 0), (one, 12)], (24, one.height))
    flat = np.asarray(one).copy()
    body = flat[flat.shape[0] // 2, flat.shape[1] // 2, :3].copy()
    inner = flat[1:-1, 1:-1]
    sel = inner[..., 3] > 0
    inner[sel, :3] = body
    flat[1:-1, 1:-1] = inner
    back_one = Image.fromarray(flat, "RGBA")
    kit["cabinet-back"] = compose([(back_one, 0), (back_one, 12)], (24, one.height))
    hgt = max(kit["cooler-only"].height, kit["plant-small"].height)
    kit["cooler"] = compose([(kit["cooler-only"], 1), (kit["plant-small"], 12)], (24, hgt))
    hgt = max(kit["printer-only"].height, kit["boxes-only"].height)
    kit["printer"] = compose([(kit["printer-only"], 0), (kit["boxes-only"].resize((9, round(kit["boxes-only"].height * 9 / 16)), Image.Resampling.NEAREST), 15)], (24, hgt))
    kit["boxes"] = compose([(kit["boxes-only"], 0), (kit["boxes-only"].transpose(Image.Transpose.FLIP_LEFT_RIGHT).crop((0, 6, 16, kit["boxes-only"].height)), 9)], (25, kit["boxes-only"].height))
    # Desk against the front wall: we see the monitor's back and its cables.
    db = kit["desk-back-only"]
    kit["desk-back"] = db
    # A second desk layout: the same desk with a printer instead of the mouse side.
    kit["desk-b"] = kit["desk"].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    # Wall pieces, wall.jpg in prompt order: wall section, door closed, door open, light panel,
    # (light panel lit), whiteboard, clock, notice board.
    wb = [b for b in wb if (b[2] - b[0]) < 700]  # drop the long blank wall section
    door_c, door_o, panel = wb[0], wb[1], wb[2]
    rest = wb[3:]
    panel_sp = fit(wim, wfg, panel, 56)
    white = fit(wim, wfg, rest[1], 30) if len(rest) > 1 else None
    clock = fit(wim, wfg, rest[2], 10) if len(rest) > 2 else None
    board = fit(wim, wfg, rest[3], 24) if len(rest) > 3 else None
    # Doors in the back wall: double doors, 30 px gap + frame, from the generated door.
    leaf = reduce(wim, wfg, (door_c[0] + int((door_c[2] - door_c[0]) * 0.18), door_c[1] + int((door_c[3] - door_c[1]) * 0.2),
                              door_c[2] - int((door_c[2] - door_c[0]) * 0.18), door_c[3] - int((door_c[3] - door_c[1]) * 0.06)), (15, 33))
    px = np.zeros((36, 34, 4), np.uint8)
    px[0:36, 0:34] = WALL_DARK + (255,)
    px[0, :] = LINE + (255,)
    px[:, 0] = LINE + (255,)
    px[:, 33] = LINE + (255,)
    door_l = Image.fromarray(px, "RGBA")
    door_open = door_l.copy()
    door_l.alpha_composite(leaf, (2, 2))
    door_l.alpha_composite(leaf.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (17, 2))
    dl = np.asarray(door_l).copy()
    dl[2:35, 16:18] = LINE + (255,)
    dl[14:16, 14:16] = ALERT + (255,)
    dl[14:16, 18:20] = ALERT + (255,)
    dl[13, 14:20] = (255, 140, 140, 255)
    kit["door-locked"] = Image.fromarray(dl, "RGBA")
    do = np.asarray(door_open).copy()
    do[2:36, 2:32] = OUTER + (255,)
    for y in range(26, 36):
        for x in range(2, 32):
            if dither((y - 25) / 12.0, x, y):
                do[y, x] = TILE_B + (255,)
    do[2:36, 2] = DOOR + (255,)
    do[2:36, 31] = DOOR + (255,)
    kit["door-open"] = Image.fromarray(do, "RGBA")
    # Side doors (seen edge-on in the side wall, 12 x 34) and the front door (in the 6 px strip).
    sd = np.zeros((34, SIDE, 4), np.uint8)
    sd[:, 3:SIDE] = DOOR + (255,)
    sd[:, 3] = LINE + (255,)
    sd[0, 3:] = LINE + (255,)
    sd[-1, 3:] = LINE + (255,)
    sd[1:-1, 5:SIDE - 1] = DOOR_DARK + (255,)
    sd[1:-1, 5] = (78, 82, 92, 255)
    sd[15:18, 8:10] = ALERT + (255,)
    kit["side-door-locked"] = Image.fromarray(sd, "RGBA")
    so = np.zeros((34, SIDE, 4), np.uint8)
    so[:, 3:SIDE] = OUTER + (255,)
    so[0, 3:] = LINE + (255,)
    so[-1, 3:] = LINE + (255,)
    for y in range(1, 33):
        for x in range(7, SIDE):
            if dither((x - 6) / 8.0, x, y):
                so[y, x] = TILE_B + (255,)
    kit["side-door-open"] = Image.fromarray(so, "RGBA")
    fw = np.zeros((H - FLOOR_BOTTOM, W, 4), np.uint8)
    fw[:, :] = WALL + (255,)
    fw[0] = LINE + (255,)
    fw[1] = WALL_LIGHT + (255,)
    fw[3:, :] = WALL_DARK + (255,)
    fw[:, 0:3] = OUTER + (255,)
    fw[:, W - 3:] = OUTER + (255,)
    kit["front-wall"] = Image.fromarray(fw, "RGBA")
    fd = np.zeros((H - FLOOR_BOTTOM, 34, 4), np.uint8)
    fd[:, :] = DOOR + (255,)
    fd[0] = LINE + (255,)
    fd[:, 0] = LINE + (255,)
    fd[:, 33] = LINE + (255,)
    fd[2:4, 16:18] = ALERT + (255,)
    kit["front-door-locked"] = Image.fromarray(fd, "RGBA")
    fo = np.zeros((H - FLOOR_BOTTOM, 34, 4), np.uint8)
    fo[:, :] = OUTER + (255,)
    fo[:, 0] = LINE + (255,)
    fo[:, 33] = LINE + (255,)
    for y in range(H - FLOOR_BOTTOM):
        for x in range(2, 32):
            fo[y, x] = (TILE_B if (x // 6 + y) % 2 == 0 else TILE_A) + (255,) if y < 3 else OUTER + (255,)
    kit["front-door-open"] = Image.fromarray(fo, "RGBA")
    # Bases (three variants, the game picks one per room): floor, walls, light, then the wall
    # decor and the floor cables baked in.
    for v in range(len(WALL_DECOR)):
        base = build_base(pim, pfg, pb)
        gp = base.load()
        for x in (120, 360):
            # a dithered glow around the panel on the wall
            x0, x1 = x - panel_sp.width // 2 - 3, x + panel_sp.width // 2 + 3
            for yy in range(HUD + 2, HUD + 13):
                for xx in range(x0, x1):
                    e = min(xx - x0, x1 - 1 - xx, HUD + 12 - yy) / 3.0
                    if dither(min(1.0, 0.3 + e), xx, yy):
                        gp[xx, yy] = LIT_2 + (255,)
            base.alpha_composite(panel_sp, (x - panel_sp.width // 2, HUD + 1))
        wx, cx, bx = WALL_DECOR[v]
        if white is not None:
            base.alpha_composite(white, (wx, 25))
        if clock is not None:
            base.alpha_composite(clock, (cx, 26))
        if board is not None:
            base.alpha_composite(board, (bx, 25))
        draw_cables(base, v)
        base = base.convert("RGB").convert("RGBA")
        save(base, "base.png" if v == 0 else f"base-{v}.png")
        if v == 0:
            base0 = base
    base = base0
    # Floor clutter (decoration, not solid): a chair and loose papers.
    kit["papers"] = papers()
    names = {
        "desk": "desk.png", "desk-b": "desk-b.png", "desk-back": "desk-back.png", "copier": "copier.png",
        "printer": "printer.png", "cabinet": "cabinet.png", "cooler": "cooler.png",
        "boxes": "boxes.png", "plant": "plant.png", "plant-small": "plant-small.png",
        "chair": "chair.png", "papers": "papers.png",
        "door-locked": "door-locked.png", "door-open": "door-open.png", "side-door-locked": "side-door-locked.png",
        "side-door-open": "side-door-open.png", "front-wall": "front-wall.png", "front-door-locked": "front-door-locked.png",
        "front-door-open": "front-door-open.png",
    }
    for k, n in names.items():
        save(kit[k], n)
    # Preview: the kit on one sheet at 3x.
    sheet = Image.new("RGBA", (W, H + 70), NIGHT + (255,))
    sheet.alpha_composite(base, (0, 0))
    x = 4
    for k in ["desk", "desk-b", "desk-back", "copier", "printer", "cabinet", "cooler", "boxes", "plant",
              "plant-small", "door-locked", "door-open", "side-door-locked", "side-door-open"]:
        sp = kit[k]
        sheet.alpha_composite(sp, (x, H + 66 - sp.height))
        x += sp.width + 4
    sheet.resize((W * 3, (H + 70) * 3), Image.Resampling.NEAREST).save(S / "preview.png", optimize=True)
    print("room kit:", ", ".join(sorted(names.values())), "+ base.png")


if __name__ == "__main__":
    main()
