#!/usr/bin/env python3
"""The Centre's own base image, room/queue/hall.png (480 x 270): Azathoth's hall past the portal,
where Rack 0 stands (lore phase 4; enemies.json "arena" base).

The shell, the layout and the helpers are art/queue-room/build.py's (imported, not copied), so the
HUD band, the side walls, the back wall band (its foot at y 59) and the playable rectangle match
room/queue/base.png exactly and the doors, the walls and the HUD line up. On it:
  - the back wall band: build.py's nebula wall (seed 3), dimmed to ~60 %, no floating fragments,
    and along its foot a thin dark rail with a row of small dead status LEDs (unlit red, amber and
    green, none behind the back door);
  - the floor: a dark raised computer-room floor over the void: 16 px grey-blue tiles on the
    carpet rooms' grid (a light bevel top and left, a dark one bottom and right, dark seams), some
    perforated vent tiles, a few tiles with one corner lifted (the lifted corner catches light,
    the gap under it leaks violet), and faint violet void light in the seams;
  - cable runs from the centre (under Rack 0, screen ~(240, 130)) out to the side walls, the back
    wall and the front, branching like roots; dark and low in contrast so they do not fight shots;
  - four soft round lighter spots where the pipers stand, screen (60, 75), (420, 75), (60, 220),
    (420, 220) (the guard spots in world units / 2);
  - the void shows along the sides and the front (ragged, 6-12 px, now and then a whole edge tile
    missing); where the floor ends over the void its tiles show their 2 px thickness and the
    pedestals that hold them up run down into the void.
Darker and cooler than the carpet rooms (floor luma ~0.14 against the carpet's ~0.165).

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/hall.py [check dir]

With a check dir it also writes hall-check-1x.png and hall-check-2x.png (the room with its doors,
the front wall, Rack 0, the four pipers and enemy shots, among them pink 8 px dots) and
hall-check-bare-2x.png (the bare image at 2x) and hall-check-vs-carpet.png (base.png and the hall side
by side at 1x).

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images.
Every random draw uses a fixed seed, so a second run gives the same bytes.
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

_spec = importlib.util.spec_from_file_location("queue_build", Path(__file__).with_name("build.py"))
qb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(qb)

W, H, HUD, WALL_BOTTOM, FLOOR_BOTTOM = qb.W, qb.H, qb.HUD, qb.WALL_BOTTOM, qb.FLOOR_BOTTOM
SIDE_DOOR_Y, DOOR_X, TOP_DOOR, INK, BAYER = qb.SIDE_DOOR_Y, qb.DOOR_X, qb.TOP_DOOR, qb.INK, qb.BAYER
OUT = qb.OUT / "hall.png"
SEED = 3

TILE = np.array([33, 38, 49], float)            # the raised floor tile, luma ~0.14
TILE_HI = np.array([44, 50, 63], float)         # its bevel, top and left
TILE_SH = np.array([25, 28, 38], float)         # its bevel, bottom and right
SEAM = np.array([14, 12, 22], float)
SEAM_GLOW = np.array([44, 26, 78], float)       # void light through the seams
VENT_HOLE = np.array([17, 16, 26], float)
CABLE = np.array([22, 24, 33], float)
CABLE_HI = np.array([38, 42, 55], float)
EDGE_FACE = (24, 26, 36)                        # a tile's cut side over the void
PEDESTAL = (34, 34, 50)
SPOT = np.array([86, 80, 112], float)           # the pipers' corner light
SPOTS = [(60, 75), (420, 75), (60, 220), (420, 220)]
CENTRE = (240, 130)


def tile_coords():
    Y, X = np.mgrid[0:H, 0:W]
    return Y, X, (X - 4) // 16, (Y - 57) // 16, (X - 4) % 16, (Y - 57) % 16


# --------------------------------------------------------------------------------- the back wall

def back_wall(a):
    qb.nebula_wall(a, SEED)
    wm = qb.wall_mask()
    inner = wm.copy()
    inner[WALL_BOTTOM - 1:WALL_BOTTOM + 1] = False               # the rim and the foot stay
    a[inner, :3] = (a[inner, :3].astype(float) * 0.6 + qb.VOID * 0.4 * 0.6).astype(np.uint8)
    # the rail along the foot: rows 50-53, a dim top edge, the LEDs set in it
    for y in range(50, 54):
        s = qb.side_w(y)
        a[y, s + 1:W - s - 1, :3] = (22, 20, 32) if y != 50 else (36, 32, 52)
    a[54, qb.side_w(54) + 1:W - qb.side_w(54) - 1, :3] = INK
    dead = [(58, 22, 26), (56, 46, 20), (22, 46, 30), (40, 38, 46)]
    k = 0
    for x in range(26, W - 26, 9):
        if TOP_DOOR[0] - 6 <= x <= TOP_DOOR[1] + 4:
            continue
        c = dead[int(qb.hashf(x, 1, 78) * 4)] if qb.hashf(x, 0, 77) > 0.12 else (30, 28, 38)   # a few empty sockets
        a[50, x - 1:x + 3, :3] = (48, 44, 66)                     # the bezel: a lit top edge,
        a[51:54, x - 1, :3] = INK                                 # ink round the lens
        a[51:54, x + 2, :3] = INK
        a[53, x:x + 2, :3] = INK
        a[51:53, x:x + 2, :3] = c                                 # the unlit lens, 2 x 2
        a[51, x, :3] = np.minimum(np.array(c) + 34, 255)          # its dead glint
        k += 1


# ---------------------------------------------------------------------------------- floor shape

def floor_shape(fm):
    """The raised floor's outline: ragged margins along the sides and the front, now and then a
    whole edge tile missing, tongues to the four doors, the top edge flush under the back wall."""
    Y, X, tx, ty, _, _ = tile_coords()
    m = np.zeros((H, W), bool)
    left = 6 + np.round(6 * qb.noise1(210 + SEED, H, 22)).astype(int)
    right = 6 + np.round(6 * qb.noise1(310 + SEED, H, 22)).astype(int)
    bottom = 4 + np.round(6 * qb.noise1(510 + SEED, W, 26)).astype(int)
    for y in range(WALL_BOTTOM + 1, FLOOR_BOTTOM):
        s = qb.side_w(y)
        m[y, s + left[y]:W - s - right[y]] = True
    for x in range(W):
        m[FLOOR_BOTTOM - bottom[x]:, x] = False
    # whole tiles gone at the edge: tiles the void already bites into, picked by a hash
    cut = fm & ~m
    bitten = set(zip(tx[cut].ravel().tolist(), ty[cut].ravel().tolist()))
    gone = np.zeros((H, W), bool)
    for (cx, cy) in sorted(bitten):
        if qb.hashf(cx, cy, 620) < 0.16 and cy >= 1 and abs(cy * 16 + 65 - SIDE_DOOR_Y) > 26 \
                and abs(cx * 16 + 12 - DOOR_X) > 30:
            gone |= (tx == cx) & (ty == cy)
    m &= ~gone
    # tongues to the doors
    for y in range(SIDE_DOOR_Y - 17, SIDE_DOOR_Y + 18):
        s = qb.side_w(y)
        m[y, s:s + 20] = True
        m[y, W - s - 20:W - s] = True
    m[WALL_BOTTOM + 1:WALL_BOTTOM + 8, DOOR_X - 19:DOOR_X + 19] = True
    m[FLOOR_BOTTOM - 12:FLOOR_BOTTOM, DOOR_X - 19:DOOR_X + 19] = True
    return m & fm


# ---------------------------------------------------------------------------------------- cables

def cable_paths():
    """Root-like runs: six trunks leave from under Rack 0, bend slowly out to the walls, and split
    once or twice on the way, the branches curving off to their own spot on the wall."""
    rng = np.random.default_rng(4100)
    roots = [((16, 104), [(16, 190)]), ((120, 58), [(40, 58)]), ((330, 58), [(420, 58)]),
             ((464, 110), [(464, 60 + 40)]), ((464, 214), [(400, 262)]), ((40, 262), [(16, 214), (170, 262)])]
    paths = []

    def walk(x, y, ang, tx, ty, steer=0.05):
        pts = [(x, y)]
        bend = 0.0
        for _ in range(900):
            want = math.atan2(ty - y, tx - x)
            d = (want - ang + math.pi) % (2 * math.pi) - math.pi
            bend = bend * 0.9 + rng.normal(0, 0.012)
            ang += steer * d + bend
            x += math.cos(ang) * 0.7
            y += math.sin(ang) * 0.7
            pts.append((x, y))
            if math.hypot(tx - x, ty - y) < 2 or not (22 <= x < W - 22 and WALL_BOTTOM + 1 <= y < FLOOR_BOTTOM - 2):
                break
        return pts

    for k, ((tx, ty), branches) in enumerate(roots):
        a0 = math.atan2(ty - CENTRE[1], tx - CENTRE[0])
        sx = CENTRE[0] + math.cos(a0) * 26
        sy = CENTRE[1] + 18 + math.sin(a0) * 8
        p = walk(sx, sy, a0 + rng.normal(0, 0.4), tx, ty)
        paths.append(p)
        for b, (bx_t, by_t) in enumerate(branches):
            j = int(len(p) * (0.35 + 0.2 * b + 0.1 * rng.random()))
            bx, by = p[j]
            a1 = math.atan2(p[j + 1][1] - by, p[j + 1][0] - bx)
            paths.append(walk(bx, by, a1, bx_t, by_t, steer=0.04))
    return paths


def draw_cables(col, region):
    """Cables, 2 px wide, round: a lighter top line, a dark body, a soft shadow row under them."""
    body = np.zeros((H, W), bool)
    for p in cable_paths():
        for (x, y) in p:
            xi, yi = int(round(x)), int(round(y))
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                if 0 <= yi + dy < H and 0 <= xi + dx < W:
                    body[yi + dy, xi + dx] = True
    body &= region
    top = body & ~qb.shift(body, 1, 0)
    under = qb.shift(body, 1, 0) & ~body & region
    col[under] = col[under] * 0.6 + SEAM * 0.4
    col[body] = CABLE
    col[top] = CABLE_HI
    return body


# ----------------------------------------------------------------------------------------- floor

def draw_floor(a, fm):
    Y, X, tx, ty, lx, ly = tile_coords()
    shape = floor_shape(fm)
    col = np.broadcast_to(TILE, (H, W, 3)).copy()
    # a small per-tile shade so the grid does not look printed
    tshade = 0.94 + 0.10 * qb.hashf(tx, ty, 4200)
    col *= tshade[..., None]
    # the bevel and the seams
    col[(lx == 1) | (ly == 1)] = TILE_HI
    col[(lx == 15) | (ly == 15)] = TILE_SH
    seam = (lx == 0) | (ly == 0)
    col[seam] = SEAM
    # void light through the seams: dithered, stronger where the noise is high
    n = qb.noise2(4300, 30)
    kg = np.clip((n - 0.35) * 1.6, 0, 1) * 0.55
    glow = seam & (kg > BAYER[Y % 4, X % 4])
    col[glow] = SEAM * 0.5 + SEAM_GLOW * 0.5
    # the cables lie on the tiles
    draw_cables(col, shape)
    # vent tiles: a perforated field inside a 3 px border, the holes a little violet underneath
    vent = (qb.hashf(tx, ty, 4400) < 0.10)
    holes = vent & (lx >= 3) & (lx <= 13) & (ly >= 3) & (ly <= 13) & (lx % 2 == 1) & (ly % 2 == 1)
    col[holes] = VENT_HOLE
    vg = holes & (qb.hashf(X, Y, 4500) < 0.35)
    col[vg] = VENT_HOLE * 0.6 + SEAM_GLOW * 0.4
    # lifted corners: a few tiles with one corner up; it catches light, the gap under it leaks violet
    rng = np.random.default_rng(4600)
    lifted = []
    for _ in range(40):
        cx, cy = int(rng.integers(1, 28)), int(rng.integers(0, 12))
        px0, py0 = 4 + cx * 16, 57 + cy * 16
        if math.hypot(px0 + 8 - CENTRE[0], py0 + 8 - CENTRE[1]) < 50:
            continue
        if not shape[py0 + 1:py0 + 15, px0 + 1:px0 + 15].all():
            continue
        lifted.append((px0, py0, int(rng.integers(0, 4))))
        if len(lifted) == 5:
            break
    for (px0, py0, corner) in lifted:
        for j in range(16):
            for i in range(16):
                u = i if corner in (0, 2) else 15 - i
                v = j if corner in (0, 1) else 15 - j
                yy, xx = py0 + j, px0 + i
                if u + v <= 5:
                    col[yy, xx] = TILE_HI * 1.12 if (u + v == 5 or u == 1 or v == 1) else TILE_HI
                    if u == 0 or v == 0:                            # the open gap at the seam
                        col[yy, xx] = SEAM_GLOW * 0.8 + SEAM * 0.2
                elif u + v == 6:
                    col[yy, xx] = TILE_SH * 0.8                     # the lifted edge's shadow
    # the pipers' spots: soft round light in three dithered steps
    for (sx, sy) in SPOTS:
        d = np.sqrt(((X - sx) / 46.0) ** 2 + ((Y - sy) / 32.0) ** 2)
        k = np.clip(1.0 - d, 0, 1) ** 0.7
        lev = np.floor(k * 3 + BAYER[Y % 4, X % 4]) / 3.0
        m = lev > 0
        col[m] = col[m] * (1 - 0.3 * lev[m, None]) + SPOT * 0.3 * lev[m, None]
    # violet void light along the edges, a dithered 4 px rim
    vm = fm & ~shape
    near = np.zeros((H, W))
    acc = vm.copy()
    for r in range(1, 5):
        acc = acc | qb.shift(acc, 1, 0) | qb.shift(acc, -1, 0) | qb.shift(acc, 0, 1) | qb.shift(acc, 0, -1)
        near = np.where(acc & (near == 0), r, near)
    kv = np.where(near > 0, (5 - near) / 5.0, 0) * 0.3
    lit = (kv > BAYER[Y % 4, X % 4] * 0.3) & shape
    col[lit] = col[lit] * 0.8 + np.array([92, 66, 150]) * 0.2
    # the back wall's shadow on the first rows
    for dy, f in ((1, 0.6), (2, 0.72), (3, 0.85)):
        col[WALL_BOTTOM + dy] = col[WALL_BOTTOM + dy] * f
    a[shape, :3] = np.clip(col[shape], 0, 255).astype(np.uint8)
    # the void, and where the floor ends over it: the tiles' 2 px thickness, the pedestals below
    void = fm & ~shape
    qb.draw_void(a, void, SEED)
    face = void & (qb.shift(shape, 1, 0) | qb.shift(shape, 2, 0))
    a[face, :3] = EDGE_FACE
    a[void & qb.shift(shape, 2, 0) & ~qb.shift(shape, 1, 0), :3] = INK
    under = void & ~face
    for x in range(W):
        if (x - 4) % 16 not in (7, 8):
            continue
        ys = np.nonzero(face[:, x])[0]
        for y0 in ys:
            if face[y0 + 1, x] if y0 + 1 < H else False:
                continue
            for d in range(1, 9):
                y = y0 + d
                if y >= H or not under[y, x]:
                    break
                c = np.array(PEDESTAL) * (1 - d / 10.0) + qb.VOID * (d / 10.0)
                a[y, x, :3] = c.astype(np.uint8)
    ink = void & ~face & (qb.shift(shape, -1, 0) | qb.shift(shape, 0, 1) | qb.shift(shape, 0, -1))
    a[ink, :3] = INK
    return shape


def build():
    names = ("base.png", "base-1.png", "base-2.png")
    shell = np.median(np.stack([np.asarray(Image.open(qb.SHELL / n).convert("RGBA")) for n in names]), axis=0)
    a = shell.astype(np.uint8)
    back_wall(a)
    shape = draw_floor(a, qb.floor_mask())
    Image.fromarray(a, "RGBA").save(OUT)
    lum = qb.luma(a[..., :3].astype(float)) / 255
    print(OUT, "floor luma %.3f" % lum[shape].mean())
    return a


# ------------------------------------------------------------------------------------------ check

def check(outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    th, room = qb.THEME, qb.THEME / "room"
    bare = Image.open(OUT).convert("RGBA")
    bare.resize((W * 2, H * 2), Image.NEAREST).save(outdir / "hall-check-bare-2x.png")
    im = bare.copy()
    door = Image.open(room / "door-locked.png").convert("RGBA")
    sdoor = Image.open(room / "side-door-locked.png").convert("RGBA")
    fdoor = Image.open(room / "front-door-locked.png").convert("RGBA")
    fw = Image.open(qb.OUT / "front-wall.png").convert("RGBA")
    im.alpha_composite(door, (240 - 17, WALL_BOTTOM - door.height))
    im.alpha_composite(sdoor, (0, SIDE_DOOR_Y - sdoor.height // 2))
    im.alpha_composite(sdoor.transpose(Image.FLIP_LEFT_RIGHT), (W - sdoor.width, SIDE_DOOR_Y - sdoor.height // 2))
    rack = Image.open(th / "characters" / "boss-azathoth.png").convert("RGBA").crop((0, 0, 96, 112))
    im.alpha_composite(rack, (CENTRE[0] - 48, CENTRE[1] + 30 - 112))
    piper = Image.open(th / "characters" / "de-piper.png").convert("RGBA").crop((0, 0, 32, 56))
    for (sx, sy) in SPOTS:
        im.alpha_composite(piper, (sx - 16, sy - 50))
    # pink 8 px dots (plain, and with an ink ring and a light core) and the room's real shots
    a = np.asarray(im).copy()
    Y, X = np.mgrid[0:H, 0:W]
    dots = [(110, 120), (150, 170), (200, 210), (300, 200), (350, 150), (380, 110), (90, 240), (260, 245),
            (420, 160), (60, 160), (170, 90), (320, 90), (60, 112), (420, 228)]
    for k, (cx, cy) in enumerate(dots):
        d = np.hypot(X - cx + 0.5, Y - cy + 0.5)
        if k % 2:
            a[d <= 4.2, :3] = INK
            a[d <= 3.2, :3] = (240, 76, 160)
            a[d <= 1.2, :3] = (255, 210, 236)
        else:
            a[d <= 4.0, :3] = (240, 76, 160)
    im = Image.fromarray(a, "RGBA")
    proj = th / "projectiles"
    for name, xy in (("e-note", (130, 140)), ("e-packet", (280, 170)), ("e-bigdiamond", (220, 190)),
                     ("e-eqbar", (400, 200)), ("e-static", (70, 200)), ("e-packet", (40, 90))):
        p = proj / f"{name}.png"
        if p.exists():
            im.alpha_composite(Image.open(p).convert("RGBA"), xy)
    im.alpha_composite(fw, (0, H - fw.height))
    im.alpha_composite(fdoor, (240 - 17, H - fdoor.height))
    im.save(outdir / "hall-check-1x.png")
    im.resize((W * 2, H * 2), Image.NEAREST).save(outdir / "hall-check-2x.png")
    # the carpet room and the hall side by side at 1x, for the darker-and-cooler read
    side = Image.new("RGBA", (W * 2 + 4, H), (0, 0, 0, 255))
    side.alpha_composite(Image.open(qb.OUT / "base.png").convert("RGBA"), (0, 0))
    side.alpha_composite(bare, (W + 4, 0))
    side.save(outdir / "hall-check-vs-carpet.png")
    print(outdir)


def main():
    build()
    if len(sys.argv) > 1:
        check(sys.argv[1])


if __name__ == "__main__":
    main()
