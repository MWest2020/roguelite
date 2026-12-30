"""Phase 4 (floors 8-10): style A's room kits of the Cloud (`cloud`), the upper floor (`upper`) and the
roof (`roof`), registered into build.py (`register`), so build.py's own tables only grow by hooks.

- The Cloud (floor 8, quarter 1's last floor): the AI's data hall. Pale slate cladding panels on the
  walls, a black-glass raised floor (#15242D, its bevel #213845, joints #0E1B23) with one fibre
  channel across it, leaks from the ceiling in puddles, cooling tiles and cable ramps; cyan is the
  room (the AI is what possesses), the token meter amber. Its focal light: the immersion tank of
  glowing cyan coolant in the back-wall row. Its boss room: the inference stage, a dark glass plate
  with a ring of cyan traces.
- The upper floor (floor 9, quarter 2 starts, corruption stage 3): the founders' penthouse. A pale
  blue-grey plaster with a brass skirting, a grey stone floor (#415161, bevel #53595E, joints
  #2B3140) with pale veins, windows on the moonlit cloud sea; one vein per room glows the possessed
  cyan (the stage-3 crack, sparingly). Its focal light: the aquarium with the many-eyed thing in it.
  Its boss room: a charcoal rug with a brass lattice.
- The roof (floor 10): night and storm. The back wall is the parapet (concrete, its coping lit)
  with the storm sky above it; the floor wet concrete pavers (#2B3140, bevel #3A3F4E, joints
  #1E2230) with gravel, puddles, a drain and the yellow walkway line. Its focal light: the patio
  heater of the smoking corner (drawn here), an amber cone. In one room of three a tentacle rises
  behind the parapet (stage 3, sparingly). Its boss room: the helipad.
"""
import numpy as np

LOOKS_P4 = ("cloud", "upper", "roof", "strato", "orbit")


def register(b) -> None:
    rgb, _look_c, _hash = b.rgb, b._look_c, b._hash
    W, SIDE, FRONT, WALL_TOP, WALL_FOOT, TILE = b.W, b.SIDE, b.FRONT, b.WALL_TOP, b.WALL_FOOT, b.TILE
    FY = WALL_FOOT + 1

    def tile_of(x: int, y: int) -> tuple:
        return (x - SIDE) // TILE[0], (y - FY) // TILE[1], (x - SIDE) % TILE[0], (y - FY) % TILE[1]

    def inside(x: int, y: int) -> bool:
        tx, ty, ix, iy = tile_of(x, y)
        return SIDE < x < W - SIDE - 1 and FY < y < FRONT - 1 and ix > 0 and iy > 0

    def clear_of_doors(x: int, y: int, r: int = 0) -> bool:
        """Away from the four doors' beams (the back door's 48 px down the middle, the side doors'
        rows, the front door's foot)."""
        if 276 - r < x < 364 + r and (y < FY + 120 or y > FRONT - 70):
            return False
        if (x < SIDE + 70 + r or x > W - SIDE - 70 - r) and 160 - r < y < 245 + r:
            return False
        return True

    # ------------------------------------------------------------------ floor props (flat, baked)
    def puddle(img, cx, cy, w, h, c_in, c_rim, c_glint, var):
        """A puddle: an irregular flat ellipse of the floor's wet tone over tiles and joints alike
        (water does), a rim a step lighter along its upper left edge and one short glint (light from
        the top left); flat steps."""
        ys, xs = np.mgrid[cy - h - 1:cy + h + 2, cx - w - 1:cx + w + 2]
        d = ((xs - cx) / w) ** 2 + ((ys - cy) / h) ** 2
        wob = 0.12 * np.sin((xs * 0.7 + var) * 0.9) + 0.1 * np.cos(ys * 1.3 + var)
        m = (d < 0.85 + wob) & (ys > FY) & (ys < FRONT - 1) & (xs > SIDE) & (xs < W - SIDE - 1)
        up = np.zeros_like(m)
        up[1:] = m[:-1]
        left = np.zeros_like(m)
        left[:, 1:] = m[:, :-1]
        rim = m & ((~up & (xs < cx + w // 3)) | (~left & (ys < cy)))
        img[ys[m], xs[m]] = c_in
        img[ys[rim], xs[rim]] = c_rim
        gy, gx = cy - max(1, h // 3), cx - w // 3
        for k in range(max(3, w // 3)):
            if m[gy - (cy - h - 1), gx + k - (cx - w - 1)]:
                img[gy, gx + k] = c_glint

    def cable_ramp(img, x0, y0, n, K):
        """A cable protector across the floor: a dark rubber hump n pixels long, its lit top row, a
        yellow edge dash every eight pixels."""
        for i in range(n):
            x = x0 + i
            if not (SIDE < x < W - SIDE - 1):
                continue
            img[y0, x] = rgb("#3A3F4E")
            img[y0 + 1:y0 + 4, x] = rgb("#1E2230")
            img[y0 + 4, x] = rgb("#14121C")
            if i % 8 < 3:
                img[y0 + 1, x] = rgb("#D9A51E")
                img[y0 + 3, x] = rgb("#8A6A10")

    def vent_tile(img, tx, ty, K, c):
        x0, y0 = SIDE + tx * TILE[0], FY + ty * TILE[1]
        for iy in range(5, TILE[1] - 4):
            for ix in range(5, TILE[0] - 4):
                if (iy - 5) % 4 == 0 and (ix - 5 + 3 * (((iy - 5) // 4) % 2)) % 6 < 4:
                    img[y0 + iy, x0 + ix] = c
        img[y0 + 2, x0 + 2] = K["tile_hi"]

    # ------------------------------------------------------------------ the Cloud
    CL = dict(_look_c(grain=0, wall="#6A7182", wall_mid="#56607A", wall_worn="#56607A", wall_shade="#3A3F4E", wall_hi="#99AFBA",
                      skirt_hi="#3A3F4E", skirt="#1E2230", skirt_lo="#14121C",
                      tile="#15242D", tile_hi="#213845", rub="#15242D", tile_dark="#0E1B23", joint="#0E1B23",
                      trim="#2B3140", trim_hi="#3A3F4E", joint_dark="#14121C", void="#0B0E14"), flat_top=True)

    def open_tile(img, tx, ty, var):
        """A raised-floor tile lifted out: the dark under-floor inset in the tile with a bundle of
        cables (blue, cyan, one yellow) running through it, the opening's far edge lit."""
        x0, y0 = SIDE + tx * TILE[0], FY + ty * TILE[1]
        img[y0 + 1:y0 + TILE[1], x0 + 1:x0 + TILE[0]] = rgb("#0B0E14")
        img[y0 + 1, x0 + 1:x0 + TILE[0]] = rgb("#14121C")
        img[y0 + TILE[1] - 1, x0 + 1:x0 + TILE[0]] = rgb("#213845")
        for k, (c, c_lo) in enumerate((("#2458A6", "#18305C"), ("#12A5B0", "#0C5F6B"), ("#3A3F4E", "#1E2230"), ("#2458A6", "#18305C"))):
            yb = y0 + 8 + 4 * k
            for x in range(x0 + 1, x0 + TILE[0]):
                y = yb + int(1.5 * np.sin((x - x0) * 0.25 + k + var))
                img[y, x] = rgb(c)
                img[y + 1, x] = rgb(c_lo)

    def cloud_floor(img, variant, K):
        # (the aisle's guide lights: one small lit marker at every joint crossing along one joint row,
        # in the deep teal with a lit core; deliberate, sparse, sources of their own, no pool)
        row = (3, 6, 4)[variant % 3]
        y = FY + row * TILE[1]
        for tx in range(1, 19):
            x = SIDE + tx * TILE[0]
            if 276 < x < 364:
                continue
            img[y, x - 2:x + 3] = rgb("#0C5F6B")
            img[y, x - 1:x + 2] = rgb("#12A5B0")
        # (cooling tiles: two per room, a staggered grille in the joint tone)
        for k in range(2):
            tx = (2 + _hash(k, variant, 301) % 5) + k * 11
            ty = (1 + _hash(k, variant, 302) % 3) if k == 0 else (6 + _hash(k, variant, 303) % 3)
            if ty == row:
                ty += 1
            vent_tile(img, tx, ty, K, rgb("#0B0E14"))
        # (the leaks, CLD_OUTAGE's "everything leaks": a puddle or two, a wet sheen a step over the
        # glass with its rim and a glint of the teal light)
        spots = [(150, 300, 15, 6), (470, 140, 12, 5), (520, 280, 17, 6), (110, 140, 13, 5)]
        for k in range(2 if variant != 1 else 1):
            cx, cy, w, h = spots[(variant + 2 * k) % 4]
            puddle(img, cx, cy, w, h, rgb("#1B2E38"), rgb("#284350"), rgb("#3B6379"), variant + k)
        # (a raised-floor tile lifted out, its cables showing)
        tx, ty = ((13, 8), (4, 5), (11, 7))[variant % 3]
        open_tile(img, tx, ty, variant)

    def cloud_stage(K):
        """The boss room's inference stage (seven tiles by three, game/room_view.gd lays it as a
        rug): a dark glass plate, a ring of the deep teal traces with lit nodes, a band of the
        cladding's slate round it. Flat steps; the light pass tints it."""
        w, h = 7 * TILE[0], 3 * TILE[1]
        out = np.zeros((h, w, 4), np.uint8)
        out[..., 3] = 255
        out[..., :3] = rgb("#0E1B23")
        edge, band, band_lo, trace, node = rgb("#0B0E14"), rgb("#2B3140"), rgb("#1E2230"), rgb("#0C5F6B"), rgb("#12A5B0")
        for y in range(h):
            for x in range(w):
                ring = min(x, y, w - 1 - x, h - 1 - y)
                lower = (w - 1 - x) == ring or (h - 1 - y) == ring
                if ring == 0:
                    out[y, x, :3] = edge
                elif ring <= 3:
                    out[y, x, :3] = band_lo if lower else band
                elif ring == 4:
                    out[y, x, :3] = edge
        # (traces: an inner rounded ring, and short runs out to the band like a circuit, a node at
        # each end)
        cx, cy, rx, ry = w // 2, h // 2, w // 2 - 22, h // 2 - 13
        for y in range(5, h - 5):
            for x in range(5, w - 5):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if 0.86 < d < 1.0:
                    out[y, x, :3] = trace
        for k, (x, y0, y1) in enumerate(((40, 5, 30), (70, 54, h - 5), (150, 5, 26), (186, 58, h - 5))):
            out[y0:y1, x, :3] = trace
            yy = y1 - 1 if y0 == 5 else y0
            out[yy - 1:yy + 2, x - 1:x + 2, :3] = node
        for x in range(cx - 30, cx + 31, 12):
            out[cy, x:x + 6, :3] = trace
        out[cy - 1:cy + 2, cx - 1:cx + 2, :3] = node
        return out

    b.LOOKS["cloud"] = {
        "C": CL,
        # (on the slate cladding a halo is a hue shift a step lighter: the teal-grey, then the pale
        # teal right round the piece; amber the warm grey, then the cream)
        "halo": {"cyan": rgb("#5F828D"), "amber": rgb("#937A5D")},
        "halo_in": {"cyan": rgb("#85A2AB"), "amber": rgb("#C8B48E")},
        "halo_rect": [2, 4, 3],
        "decor": [[["screen-tokens", 262, 30], ["meter", 358, 32], ["fibre", 480, 30], ["eye", 404, 30], ["pipes", 120, 36], ["poster-cloud", 560, 29]],
                  [["bubbles", 262, 32], ["screen-tokens", 358, 30], ["vent-glow", 480, 31], ["eye", 404, 30], ["meter", 120, 32], ["pipes", 560, 36]],
                  [["pipes", 262, 36], ["bubbles", 358, 32], ["screen-tokens", 480, 30], ["meter", 304, 32], ["poster-cloud", 120, 29], ["fibre", 560, 30]],
                  []],
        "pattern": "cloud", "panels": True,
    }

    # ------------------------------------------------------------------ the upper floor
    UP = dict(_look_c(grain=0, wall="#85A2AB", wall_mid="#5F828D", wall_worn="#5F828D", wall_shade="#53595E", wall_hi="#C4C8CC",
                      skirt_hi="#C89440", skirt="#8A6A10", skirt_lo="#413917",
                      tile="#415161", tile_hi="#53595E", rub="#415161", tile_dark="#2B3140", joint="#2B3140",
                      trim="#3A3F4E", trim_hi="#53595E", joint_dark="#14121C", void="#0E1B23"), flat_top=True)

    def upper_floor(img, variant, K):
        """Large stone slabs (two tiles by two: 64 x 56, a joint and the bevel's light only round a
        slab), pale veins running on from slab to slab, one crack that glows the possessed cyan
        (stage 3, sparingly), and the floor's props: a putting mat (loose papers read as pickups)."""
        tile, hi, joint = K["tile"], K["tile_hi"], K["joint"]
        for y in range(FY, FRONT):
            for x in range(SIDE, W - SIDE):
                sx, sy = (x - SIDE) % 64, (y - FY) % 56
                c = tile
                if sx == 0 or sy == 0:
                    c = joint
                elif sx == 1 or sy == 1:
                    c = hi
                img[y, x] = c
        vein, vein_hi = rgb("#53595E"), rgb("#677072")
        # (veins flow: one long gentle diagonal each, a slow sway, never doubling back; a zigzag read
        # as a scribble)
        for k in range(6 + (variant == 1)):
            x0 = SIDE + 30 + _hash(k, variant, 401) % (W - 2 * SIDE - 60)
            y0 = FY + 8 + _hash(k, variant, 402) % 230
            dx = 1 if _hash(k, variant, 403) % 2 else -1
            slope = 0.3 + (_hash(k, variant, 404) % 30) / 100.0
            ph = (_hash(k, variant, 405) % 60) / 10.0
            for i in range(110 + _hash(k, variant, 406) % 90):
                x = x0 + dx * i
                y = y0 + int(i * slope + 3.0 * np.sin(i / 17.0 + ph))
                if not (SIDE + 1 < x < W - SIDE - 2 and FY + 1 < y < FRONT - 2):
                    break
                if tuple(img[y, x]) == tile and clear_of_doors(x, y):
                    img[y, x] = vein_hi if (i // 9) % 5 == 2 else vein
        # (the crack: a jagged fissure of the deep teal two pixels wide with a lit core, a branch)
        x, y = ((452, 286), (178, 152), (500, 170))[variant % 3]
        for i in range(34):
            if not (SIDE < x < W - SIDE - 2 and FY < y < FRONT - 2):
                break
            img[y, x] = rgb("#0C5F6B")
            img[y + 1, x] = rgb("#15242D")
            if 4 <= i <= 26:
                img[y, x] = rgb("#12A5B0")
                img[y - 1, x] = rgb("#0C5F6B")
            x += 1
            if _hash(i, variant, 408) % 3 == 0:
                y += 1 if _hash(i, variant, 409) % 2 else -1
            if i == 14:
                bx, by = x, y
        for i in range(8):
            img[by + i, bx - i // 2] = rgb("#0C5F6B")
        # (the putting mat, two rooms of three: an artificial green with a lighter top edge and a
        # darker fringe, rounded ends, the cup with its little flag and a white ball; the founders'
        # office golf)
        if variant in (0, 1):
            mx, my = ((96, 268), (430, 292))[variant]
            mw, mh = 64, 16
            for y in range(my, my + mh):
                for x in range(mx, mx + mw):
                    r = min(x - mx, mx + mw - 1 - x)
                    if r < 3 and (y - my < 3 - r or my + mh - 1 - y < 3 - r):
                        continue
                    c = "#22603A"
                    if y == my or (r == 0):
                        c = "#3C9A48"
                    if y == my + mh - 1 or x == mx + mw - 1:
                        c = "#16382B"
                    img[y, x] = rgb(c)
            hx, hy = mx + 50, my + 8
            img[hy:hy + 3, hx:hx + 4] = rgb("#14121C")
            img[hy - 1, hx + 1:hx + 3] = rgb("#16382B")
            img[hy - 9:hy + 1, hx + 2] = rgb("#C4C8CC")
            img[hy - 9:hy - 6, hx + 3:hx + 7] = rgb("#E5484D")
            img[hy - 7, hx + 3:hx + 7] = rgb("#9E2A36")
            img[my + 8:my + 10, mx + 14:mx + 16] = rgb("#F4F1E8")
            img[my + 9, mx + 15] = rgb("#C4C8CC")

    def upper_rug(K):
        """The founder's rug (seven tiles by three): charcoal woven with a brass lattice, a band of
        the stone's slate and a brass thread, its lower and right side a step darker."""
        w, h = 7 * TILE[0], 3 * TILE[1]
        out = np.zeros((h, w, 4), np.uint8)
        out[..., 3] = 255
        c = {k: rgb(v) for k, v in {"edge": "#14121C", "band": "#53595E", "band_lo": "#415161", "gold": "#C89440",
                                     "line": "#8A6A10", "field": "#1E2230", "knot": "#C89440"}.items()}
        for y in range(h):
            for x in range(w):
                ring = min(x, y, w - 1 - x, h - 1 - y)
                lower = (w - 1 - x) == ring or (h - 1 - y) == ring
                if ring == 0:
                    col = c["edge"]
                elif ring <= 5:
                    col = c["gold"] if ring == 3 else (c["band_lo"] if lower and ring <= 2 else c["band"])
                elif ring == 6:
                    col = c["edge"]
                else:
                    col = c["field"]
                    if (x + y) % 14 == 6 or (x - y) % 14 == 6:
                        col = c["line"]
                    if (x + y) % 14 == 6 and (x - y) % 14 == 6:
                        col = c["knot"]
                out[y, x, :3] = col
        return out

    b.LOOKS["upper"] = {
        "C": UP,
        "halo": {"cyan": rgb("#99AFBA"), "amber": rgb("#C8B48E")},
        "halo_in": {"cyan": rgb("#C4C8CC"), "amber": rgb("#E0CBA3")},
        "halo_rect": [2, 4, 3],
        "decor": [[["window-clouds", 262, 28], ["globe-lamp", 358, 34], ["screen-deck", 480, 30], ["gold-record", 404, 32], ["circle-art", 120, 30], ["clock-white", 560, 31]],
                  [["circle-art", 262, 30], ["screen-deck", 358, 30], ["window-clouds", 480, 28], ["founder", 404, 31], ["globe-lamp", 120, 34], ["books", 560, 34]],
                  [["books", 262, 34], ["window-clouds", 358, 28], ["globe-lamp", 480, 34], ["screen-deck", 304, 30], ["gold-record", 120, 32], ["founder", 560, 31]],
                  []],
        "pattern": "upper",
    }

    # ------------------------------------------------------------------ the roof
    RF = dict(_look_c(grain=1, wall="#53595E", wall_mid="#415161", wall_worn="#415161", wall_shade="#2B3140", wall_hi="#828C91",
                      skirt_hi="#2B3140", skirt="#1E2230", skirt_lo="#14121C",
                      tile="#2B3140", tile_hi="#3A3F4E", rub="#2B3140", tile_dark="#1E2230", joint="#1E2230",
                      trim="#3A3F4E", trim_hi="#53595E", joint_dark="#14121C", void="#0B0E14"), flat_top=True)
    PARAPET = 44          # the coping's row: the storm sky above it, the parapet's face below

    def roof_wall(img, variant, K):
        """The back wall of the roof: the storm sky down to the parapet's coping (flat bands of the
        night, a few stars, torn clouds lit at their upper edge, the moon or far lightning), then the
        coping's lit edge and the parapet's concrete face (the wall's tones, so halos land on it)."""
        sky = [(30, "#14121C"), (38, "#1E2230"), (PARAPET, "#1E2230")]
        for y in range(WALL_TOP, PARAPET):
            c = next(cc for yy, cc in sky if y < yy)
            img[y, SIDE:W - SIDE] = rgb(c)
        # (torn cloud banks: wide flat shapes of the slate, a lit upper edge)
        for k in range(5):
            cx = SIDE + 30 + (_hash(k, variant, 501) % (W - 2 * SIDE - 60))
            cy = 32 + _hash(k, variant, 502) % 8
            w = 30 + _hash(k, variant, 503) % 40
            for y in range(cy - 4, min(cy + 4, PARAPET)):
                for x in range(cx - w, cx + w):
                    if not (SIDE <= x < W - SIDE):
                        continue
                    d = ((x - cx) / w) ** 2 + ((y - cy) / 4.0) ** 2 + 0.25 * np.sin(x * 0.31 + k)
                    if d < 0.9:
                        img[y, x] = rgb("#2B3140")
            for x in range(cx - w, cx + w):
                if SIDE <= x < W - SIDE:
                    for y in range(cy - 4, min(cy + 4, PARAPET)):
                        if tuple(img[y, x]) == rgb("#2B3140"):
                            img[y, x] = rgb("#3A3F4E")
                            break
        for k in range(14):
            x = SIDE + 4 + _hash(k, variant, 511) % (W - 2 * SIDE - 8)
            y = WALL_TOP + 20 + _hash(k, variant, 512) % 16
            if tuple(img[y, x]) in (rgb("#14121C"), rgb("#1E2230")):
                img[y, x] = rgb("#85A2AB") if k % 3 else rgb("#C4C8CC")
        if variant == 0:
            # (the moon behind the clouds, a crescent)
            mx, my = 520, 32
            for y in range(my - 4, my + 5):
                for x in range(mx - 4, mx + 5):
                    if (x - mx) ** 2 + (y - my) ** 2 <= 16 and (x - mx - 2) ** 2 + (y - my + 1) ** 2 > 10:
                        img[y, x] = rgb("#DCE6EC")
        elif variant == 1:
            # (far lightning, storm Karen: a thin bolt to the horizon)
            x, y = 140, 28
            while y < PARAPET:
                img[y, x] = rgb("#C4C8CC")
                if y % 3 == 0:
                    x += 1 if (y // 3) % 2 else -1
                    img[y, x] = rgb("#85A2AB")
                y += 1
        else:
            # (corruption stage 3, sparingly: a tentacle rises behind the parapet against the clouds,
            # darker than the night, with two suckers lit the possessed cyan)
            base_x = 470
            for y in range(WALL_TOP + 22, PARAPET):
                t = (PARAPET - y) / (PARAPET - WALL_TOP - 22)
                cx = base_x + int(10 * np.sin(t * 2.6)) - int(8 * t * t)
                hw = max(1, int(5 - 4 * t))
                img[y, cx - hw:cx + hw + 1] = rgb("#0B0E14")
                if hw > 1:
                    img[y, cx - hw] = rgb("#14121C")
            for sy in (38, 34):
                t = (PARAPET - sy) / (PARAPET - WALL_TOP - 22)
                cx = base_x + int(10 * np.sin(t * 2.6)) - int(8 * t * t)
                img[sy, cx + 1] = rgb("#12A5B0")
        # (the coping: its lit top edge and a shade row, then the parapet's face in the wall's tones,
        # a joint every 64 pixels)
        img[PARAPET, SIDE:W - SIDE] = K["wall_hi"]
        img[PARAPET + 1, SIDE:W - SIDE] = rgb("#677072")
        img[PARAPET + 2, SIDE:W - SIDE] = K["wall_shade"]
        for x in range(SIDE + 40, W - SIDE - 8, 64):
            for y in range(PARAPET + 3, WALL_FOOT - 8):
                if tuple(int(v) for v in img[y, x]) in (K["wall"], K["wall_mid"], K["wall_worn"]):
                    img[y, x] = K["wall_shade"]
        # (rain streaks down the concrete: a few one-pixel runs of its worn tone)
        for k in range(9):
            x = SIDE + 10 + _hash(k, variant, 521) % (W - 2 * SIDE - 20)
            for y in range(PARAPET + 3, PARAPET + 6 + _hash(k, variant, 522) % 10):
                if tuple(int(v) for v in img[y, x]) == K["wall"]:
                    img[y, x] = K["wall_mid"]

    def roof_floor(img, variant, K):
        # (the walkway: a dashed yellow line two tiles in from the back wall, along the room, broken
        # at the back door, paint worn: a pixel of the floor every few)
        y = FY + 2 * TILE[1] + 14
        for x in range(SIDE + 24, W - SIDE - 24):
            if 280 < x < 360:
                continue
            if (x - SIDE) % 16 < 9 and (x * 7 + variant) % 13:
                img[y, x] = rgb("#D9A51E")
                img[y + 1, x] = rgb("#8A6A10")
        # (gravel along the parapet's foot: specks of the light and dark slate in the first row)
        for x in range(SIDE + 1, W - SIDE - 1):
            for yy in range(FY + 1, FY + 6):
                h = _hash(x, yy, 531 + variant) % 9
                if h == 0:
                    img[yy, x] = rgb("#415161")
                elif h == 1:
                    img[yy, x] = rgb("#14121C")
        # (puddles: the storm's water on the pavers, the night sky's navy in them, a pale glint; a
        # black one read as a hole)
        spots = [(140, 270, 18, 6), (500, 300, 16, 5), (470, 160, 13, 5), (120, 150, 12, 4)]
        for k in range(2):
            cx, cy, w, h = spots[(variant + k * 2) % 4]
            puddle(img, cx, cy, w, h, rgb("#18305C"), rgb("#3A3F4E"), rgb("#5F828D"), variant + k)
        # (a roof drain: a square grate of the joint's dark with slots, on a tile away from the doors)
        dx, dy = ((410, 240), (210, 290), (560, 250))[variant % 3]
        img[dy:dy + 10, dx:dx + 12] = rgb("#14121C")
        img[dy, dx:dx + 12] = rgb("#0B0E14")
        img[dy + 9, dx:dx + 12] = K["tile_hi"]
        for xx in range(dx + 2, dx + 11, 3):
            img[dy + 2:dy + 8, xx] = rgb("#3A3F4E")
        # (cigarette ends by the smoking corner: a few pale two-pixel stubs)
        for k in range(5):
            x = (260, 520, 90)[variant % 3] + _hash(k, variant, 541) % 30
            yy = (300, 200, 250)[variant % 3] + _hash(k, variant, 542) % 16
            if inside(x, yy) and inside(x + 1, yy):
                img[yy, x] = rgb("#E0CBA3")
                img[yy, x + 1] = rgb("#C45623") if k % 2 else rgb("#C8B48E")

    def helipad(K):
        """The roof's boss room: the board's helipad (seven tiles by three): a dark asphalt pad, a
        worn white circle with the H in it, a dashed yellow edge; flat steps, worn paint."""
        w, h = 7 * TILE[0], 3 * TILE[1]
        out = np.zeros((h, w, 4), np.uint8)
        out[..., 3] = 255
        out[..., :3] = rgb("#1E2230")
        white, white_lo, yellow, yellow_lo, edge = rgb("#C4C8CC"), rgb("#828C91"), rgb("#D9A51E"), rgb("#8A6A10"), rgb("#14121C")
        for y in range(h):
            for x in range(w):
                ring = min(x, y, w - 1 - x, h - 1 - y)
                if ring == 0:
                    out[y, x, :3] = edge
                elif ring in (3, 4) and ((x + y) // 6) % 2 == 0:
                    out[y, x, :3] = yellow if ring == 3 else yellow_lo
        cx, cy, r = w // 2, h // 2, 34
        for y in range(h):
            for x in range(w):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if r - 3 <= d < r:
                    worn = _hash(x, y, 551) % 9 == 0
                    out[y, x, :3] = white_lo if (worn or d >= r - 1 and y > cy) else white
        # (the H: two posts and the bar)
        for y in range(cy - 16, cy + 17):
            for x in list(range(cx - 14, cx - 8)) + list(range(cx + 8, cx + 14)):
                out[y, x, :3] = white_lo if (x in (cx - 9, cx + 13) or y == cy + 16 or _hash(x, y, 552) % 11 == 0) else white
        for y in range(cy - 3, cy + 3):
            for x in range(cx - 8, cx + 8):
                out[y, x, :3] = white_lo if y == cy + 2 or _hash(x, y, 553) % 11 == 0 else white
        return out

    def patio_heater():
        """The smoking corner's patio heater (16 x 44, drawn here: a small thing): a steel pole on a
        round base, a wide mushroom reflector at the top and under it the burner glowing amber,
        brightest at its lower rim; game/room_view.gd stands it in the back-wall row of every roof
        room (A_SET), light.json gives it the amber cone."""
        rows = [
            "....oooooooo....",
            "..oosssssssloo..",
            ".ossssssssssslo.",
            "oddddddddddddddo",
            ".oo.oaccccao.oo.",
            "....oaccccao....",
            "....oayyyyao....",
            ".....owwwwo.....",
            "......oggo......",
        ] + ["......ogpo......"] * 27 + [
            "......ogpo......",
            ".....oogppo.....",
            "...oogggpppoo...",
            "..oggggggppppo..",
            "..oooooooooooo..",
        ]
        col = {"o": "#14121C", "s": "#99AFBA", "l": "#DCE6EC", "d": "#53595E", "a": "#8A3A0C", "c": "#D9621A",
               "y": "#FF9F1C", "w": "#FFC56B", "g": "#828C91", "p": "#53595E"}
        out = np.zeros((len(rows), 16, 4), np.uint8)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r[:16]):
                if ch in col:
                    out[y, x, :3] = rgb(col[ch])
                    out[y, x, 3] = 255
        return b.canvas(out, 16, 44)

    def draw_rows(rows, col):
        out = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch in col:
                    out[y, x, :3] = rgb(col[ch])
                    out[y, x, 3] = 255
        return out

    def outlined(a):
        """A drawn piece with the kit's one-pixel ink outline round its solid pixels."""
        m = a[..., 3] > 0
        pad = np.pad(m, 1)
        inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
        out = np.pad(a, ((1, 1), (1, 1), (0, 0)))
        mm = np.pad(m, 1)
        grow = mm.copy()
        grow[1:] |= mm[:-1]
        grow[:-1] |= mm[1:]
        grow[:, 1:] |= mm[:, :-1]
        grow[:, :-1] |= mm[:, 1:]
        ring = grow & ~mm
        out[ring, :3] = b.INK
        out[ring, 3] = 255
        return out

    def condenser():
        """The roof's air-conditioning condenser (the copier's place, 44 x 48): a galvanised box lit
        from the top left, one big round fan grille, a vent panel, a rust streak, a warning sticker."""
        w, h = 40, 30
        a = np.zeros((h, w, 4), np.uint8)
        a[..., 3] = 255
        a[..., :3] = rgb("#828C91")
        a[:3, :, :3] = rgb("#C4C8CC")
        a[3, :, :3] = rgb("#99AFBA")
        a[3:, 0, :3] = rgb("#99AFBA")
        a[3:, -2:, :3] = rgb("#677072")
        a[-3:, :, :3] = rgb("#53595E")
        cx, cy, r = 14, 15, 9
        for y in range(h):
            for x in range(w):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d <= r:
                    a[y, x, :3] = rgb("#53595E") if d > r - 1.5 else (rgb("#677072") if (y % 2 == 0) else rgb("#2B3140"))
                    if d < 2.2:
                        a[y, x, :3] = rgb("#99AFBA")
        for y in range(8, 24, 3):
            a[y, 28:36, :3] = rgb("#53595E")
            a[y + 1, 28:36, :3] = rgb("#99AFBA")
        a[5:12, 37, :3] = rgb("#7A4E2D")
        a[4:7, 30:34, :3] = rgb("#D9A51E")
        a[6, 30:34, :3] = rgb("#8A6A10")
        a = np.concatenate([a, np.zeros((2, w, 4), np.uint8)])
        for x in (3, 4, 35, 36):
            a[h:, x, :3] = rgb("#2B3140")
            a[h:, x, 3] = 255
        return b.canvas(outlined(a), 44, 48)

    def exhaust():
        """A mushroom exhaust vent (the printer's place, 36 x 44): a domed rain cap wider than its
        duct, the dark louvred gap under it, the galvanised duct lit from the left, its base plate."""
        rows = [
            ".......hhhhhh.......",
            ".....hhllllllss.....",
            "...hhllllllllssss...",
            "..hlllllllllllssss..",
            ".ssssssssssssssssssd",
            "..kkkkkkkkkkkkkkkk..",
            "...kgkgkgkgkgkgkgk..",
            "...kkkkkkkkkkkkkkk..",
            "....wllllllpppmmd...",
        ] + ["....wllllllpppmmd..."] * 20 + [
            "....wlrlllpppmmmd...",
            "...wwllllllpppmmdd..",
            ".ppppppppppppppppdd.",
            ".dddddddddddddddddd.",
        ]
        col = {"h": "#DCE6EC", "l": "#99AFBA", "s": "#677072", "d": "#53595E", "k": "#14121C", "g": "#53595E",
               "p": "#828C91", "m": "#677072", "w": "#C4C8CC", "r": "#7A4E2D"}
        return b.canvas(outlined(draw_rows(rows, col)), 36, 44)

    def cone():
        """An orange traffic cone with a white band (the front corners' small piece, 20 x 28)."""
        rows = [
            "......o......",
            ".....ooa.....",
            ".....ooa.....",
            "....oooaa....",
            "....wwwwc....",
            "...wwwwwcc...",
            "...oooooaa...",
            "..ooooooaaa..",
            "..oooooooaa..",
            ".ooooooooaaa.",
            "bbbbbbbbbbbbd",
            "bbbbbbbbbbbbd",
        ]
        col = {"o": "#D9621A", "a": "#8A3A0C", "w": "#F4F1E8", "c": "#C4C8CC", "b": "#2B3140", "d": "#14121C"}
        a = draw_rows(rows, col)
        a[1:4, 5, :3] = rgb("#ED812D")
        a[6:9, 3:5, :3] = rgb("#ED812D")
        return b.canvas(outlined(a), 20, 28)

    _cut = {}

    def roof_cut(name, n, join, order):
        if name not in _cut:
            _cut[name] = b.pieces(name, n, join, order=order, smooth=5 if name.startswith("furniture") else 0)
        return _cut[name]

    GLASS = ["#284350", "#315E70", "#3B6379", "#5F828D", "#85A2AB", "#99AFBA"]
    LIT = {"cyan": {"#284350": "#0C5F6B", "#315E70": "#0C5F6B", "#3B6379": "#12A5B0", "#5F828D": "#2DE2C4", "#85A2AB": "#A8F0FF", "#99AFBA": "#A8F0FF"},
           "amber": {"#284350": "#8A3A0C", "#315E70": "#8A3A0C", "#3B6379": "#D9621A", "#5F828D": "#FF9F1C", "#85A2AB": "#FFC56B", "#99AFBA": "#FFF2A8"}}

    def lit_screens(pic, hues, top=24, least=24):
        """The roof's monitors came as dull teal glass: the glass of each monitor (a patch of the teal
        greys in the picture's upper rows, at least `least` pixels) lit in its hue, left to right."""
        from scipy import ndimage as ndi
        out = pic.copy()
        hexes = np.array(["#%02X%02X%02X" % tuple(c) for c in out[..., :3].reshape(-1, 3)]).reshape(out.shape[:2])
        glass = np.isin(hexes, GLASS) & (out[..., 3] > 0)
        # (only above the table top: the first row at least three quarters of the piece's width)
        widths = (out[..., 3] > 0).sum(1)
        table = int(np.argmax(widths >= 0.75 * widths.max()))
        glass[min(top, max(0, table - 1)):] = False
        lab, n = ndi.label(glass)
        comps = sorted([((lab == k).sum(), k) for k in range(1, n + 1) if (lab == k).sum() >= least], reverse=True)[:len(hues)]
        comps = sorted((int(np.where(lab == k)[1].mean()), k) for _, k in comps)
        for (_, k), hue in zip(comps, hues):
            m = lab == k
            for a_, b_ in LIT[hue].items():
                mm = m & (hexes == a_)
                out[mm, :3] = rgb(b_)
        return out

    def roof_desks(kind):
        """The roof's single desks of the back-wall row by rule (the model's sheet for them failed
        three times, so none of its own): its workbench with the middle taken out, one monitor kept
        whole (the left one for `desk`, the right one for `desk-b`), brought to the Helpdesk's
        56 x 52; the monitor's glass lit cyan, `desk-b`'s amber."""
        def f(pics):
            got = roof_cut("furniture-roof", 5, 14, "rows")
            src = got[1] if kind == "desk-back" else got[0]
            w = src.shape[1]
            if kind == "desk-b":
                half = np.concatenate([src[:, :int(0.14 * w)], src[:, int(0.57 * w):]], axis=1)
            else:
                half = np.concatenate([src[:, :int(0.56 * w)], src[:, int(0.86 * w):]], axis=1)
            fp = b.fit(b.crop(half), 56)
            if fp.shape[0] > 52:
                fp = b.fit(half, round(half.shape[1] * 52 / half.shape[0]), 52)
            out = b.canvas(b.finish(fp, drop=b.FURNITURE_DROP), 56, 52)
            if kind != "desk-back":
                out = lit_screens(out, ["amber" if kind == "desk-b" else "cyan"], top=26, least=12)
            return out
        return f

    def roof_workstation(pics):
        return lit_screens(pics["room/roof/workstation.png"], ["cyan", "cyan"])

    def roof_from_decor(idx, w, h, tall):
        def f(pics):
            got = roof_cut("decor-roof", 8, 10, "halves")
            return b._fit_piece(got[idx], w, h, tall, b.FURNITURE_DROP)
        return f

    def lectern():
        """The congregation's lectern (props/lectern.png, 28 x 36, floors 9-14's lore room where the
        Greats stand round it; drawn here, a small thing): a dark stone pedestal with a carved eye that
        glows the possessed cyan, its slanted top, and an open book whose lines glow cyan."""
        a = np.zeros((34, 26, 4), np.uint8)
        def box(x0, y0, x1, y1, c):
            a[y0:y1, x0:x1, :3] = rgb(c)
            a[y0:y1, x0:x1, 3] = 255
        box(1, 0, 25, 8, "#DCE6EC")
        box(1, 0, 25, 1, "#3A2218")
        box(0, 1, 1, 8, "#3A2218")
        box(25, 1, 26, 8, "#3A2218")
        box(12, 0, 14, 8, "#85A2AB")
        box(1, 7, 25, 8, "#99AFBA")
        for y in (2, 4, 6):
            box(3, y, 10 - (y == 6) * 3, y + 1, "#12A5B0")
            box(16, y, 23 - (y == 4) * 2, y + 1, "#12A5B0")
        box(0, 8, 26, 9, "#5C3626")
        box(1, 9, 25, 12, "#56607A")
        box(1, 9, 25, 10, "#6A7182")
        box(1, 11, 25, 12, "#3A3F4E")
        box(7, 12, 19, 29, "#2B3140")
        box(7, 12, 9, 29, "#3A3F4E")
        box(17, 12, 19, 29, "#1E2230")
        box(10, 17, 16, 21, "#0C5F6B")
        box(11, 18, 15, 20, "#12A5B0")
        box(12, 18, 14, 20, "#0B0E14")
        box(3, 29, 23, 31, "#3A3F4E")
        box(3, 29, 23, 30, "#56607A")
        box(2, 31, 24, 34, "#2B3140")
        box(2, 33, 24, 34, "#1E2230")
        return b.canvas(outlined(a), 28, 36)

    def drift_pieces(pics):
        """The office things that float through a room with drift (floors 10 on, theme.json `drift`,
        game/drift_layer.gd), at 4/3 of the game's: drawn here (small things), the chair and the plant
        from the kit's own pieces."""
        def blank(w, h):
            return np.zeros((h - 2, w - 2, 4), np.uint8)

        def box(a, x0, y0, x1, y1, c):
            a[y0:y1, x0:x1, :3] = rgb(c)
            a[y0:y1, x0:x1, 3] = 255

        out = {}
        a = blank(17, 17)                                   # mug
        box(a, 1, 2, 11, 14, "#DCE6EC"); box(a, 1, 2, 2, 14, "#F4F1E8"); box(a, 9, 2, 11, 14, "#99AFBA")
        box(a, 1, 2, 11, 3, "#C4C8CC"); box(a, 2, 3, 10, 5, "#6F4B32"); box(a, 2, 3, 10, 4, "#7A4E2D")
        box(a, 11, 5, 14, 6, "#99AFBA"); box(a, 13, 5, 14, 11, "#99AFBA"); box(a, 11, 10, 14, 11, "#99AFBA")
        box(a, 4, 8, 8, 10, "#12A5B0")
        out["mug"] = a
        a = blank(23, 13)                                   # stapler
        box(a, 0, 8, 21, 11, "#2B3140"); box(a, 0, 8, 21, 9, "#3A3F4E")
        box(a, 1, 3, 19, 8, "#E5484D"); box(a, 1, 3, 19, 4, "#FF8A7A"); box(a, 1, 7, 19, 8, "#9E2A36")
        box(a, 17, 4, 21, 9, "#53595E"); box(a, 17, 4, 21, 5, "#828C91")
        out["stapler"] = a
        a = blank(24, 20)                                   # papers
        box(a, 1, 3, 17, 17, "#C4C8CC"); box(a, 5, 1, 21, 14, "#99AFBA")
        box(a, 3, 4, 19, 18, "#F4F1E8"); box(a, 3, 17, 19, 18, "#C4C8CC")
        for y in (7, 9, 11, 13):
            box(a, 5, y, 16 - (y == 13) * 4, y + 1, "#828C91")
        out["papers"] = a
        a = blank(23, 23)                                   # binder
        box(a, 1, 1, 20, 20, "#2458A6"); box(a, 1, 1, 20, 2, "#4DA3FF"); box(a, 1, 1, 5, 20, "#18305C")
        box(a, 2, 1, 3, 20, "#2458A6"); box(a, 8, 5, 17, 10, "#F4F1E8"); box(a, 8, 9, 17, 10, "#C4C8CC")
        box(a, 19, 2, 20, 20, "#18305C")
        out["binder"] = a
        a = blank(23, 21)                                   # phone
        box(a, 1, 8, 20, 18, "#2B3140"); box(a, 1, 8, 20, 9, "#3A3F4E")
        box(a, 0, 3, 21, 7, "#1E2230"); box(a, 0, 3, 21, 4, "#3A3F4E"); box(a, 0, 5, 3, 8, "#1E2230"); box(a, 18, 5, 21, 8, "#1E2230")
        for yy in (11, 13, 15):
            for xx in (3, 6, 9):
                box(a, xx, yy, xx + 2, yy + 1, "#56607A")
        box(a, 13, 11, 18, 14, "#12A5B0"); box(a, 13, 13, 18, 14, "#0C5F6B")
        out["phone"] = a
        a = blank(29, 15)                                   # keyboard
        box(a, 0, 2, 27, 12, "#53595E"); box(a, 0, 2, 27, 3, "#828C91")
        for yy in (4, 6, 8):
            for xx in range(2, 25, 3):
                box(a, xx, yy, xx + 2, yy + 1, "#C4C8CC")
        box(a, 7, 10, 20, 11, "#C4C8CC")
        out["keyboard"] = a
        a = blank(20, 24)                                   # desk lamp
        box(a, 3, 19, 15, 22, "#2B3140"); box(a, 3, 19, 15, 20, "#3A3F4E")
        for k in range(12):
            box(a, 8 + k // 3, 18 - k, 10 + k // 3, 19 - k, "#53595E")
        box(a, 9, 2, 17, 7, "#3A3F4E"); box(a, 9, 2, 17, 3, "#56607A"); box(a, 8, 6, 18, 8, "#2B3140")
        box(a, 10, 7, 16, 8, "#FFF2A8")
        out["lamp"] = a
        a = blank(25, 21)                                   # monitor
        box(a, 0, 0, 23, 14, "#2B3140"); box(a, 1, 1, 22, 13, "#1E2230"); box(a, 0, 0, 23, 1, "#3A3F4E")
        for k in range(6):
            box(a, 4 + 2 * k, 10 - k, 6 + 2 * k, 11 - k, "#3A3F4E")
        box(a, 10, 14, 13, 17, "#53595E"); box(a, 6, 17, 17, 19, "#3A3F4E"); box(a, 6, 17, 17, 18, "#56607A")
        out["monitor"] = a
        res = {f"props/drift/{k}.png": b.canvas(outlined(v)) for k, v in out.items()}
        for name, src, (w, h) in (("chair", "room/chair-side.png", (16, 24)), ("plant", "room/plant-small.png", (17, 24))):
            pc = b.crop(pics[src])
            f = b.fit(pc, w, h) if pc.shape[1] > w or pc.shape[0] > h else pc
            res[f"props/drift/{name}.png"] = b.canvas(f)
        return res

    b.LOOKS["roof"] = {
        "C": RF,
        "halo": {"cyan": rgb("#5F828D"), "amber": rgb("#6C5949")},
        "halo_in": {"cyan": rgb("#85A2AB"), "amber": rgb("#937A5D")},
        "halo_rect": [2, 4, 3],
        # (the fire bell, 14 pixels of red, read as an apple: the parapet carries junction boxes)
        "decor": [[["dish", 262, 0], ["flood", 358, 0], ["weather", 480, 0], ["junction", 404, 0], ["nosmoke", 120, 0]],
                  [["weather", 262, 0], ["flood", 358, 0], ["dish", 480, 0], ["nosmoke", 404, 0], ["junction", 560, 0]],
                  [["nosmoke", 262, 0], ["flood", 358, 0], ["dish", 480, 0], ["junction", 304, 0], ["weather", 120, 0]],
                  []],
        "pattern": "roof", "wall_draw": roof_wall,
    }

    # ------------------------------------------------------------------ the tables build.py reads
    b.HALO_ROUND.update({"globe-lamp", "flood"})
    b.FLOOR_PATTERNS.update({"cloud": cloud_floor, "upper": upper_floor, "roof": roof_floor})
    b.LOOK_PIECE_NAMES.update({
        "cloud": [("screen-tokens", 40), ("bubbles", 32), ("fibre", 48), ("meter", 24), ("pipes", 36), ("vent-glow", 22), ("eye", 14), ("poster-cloud", 20)],
        "upper": [("window-clouds", 44), ("circle-art", 32), ("screen-deck", 40), ("gold-record", 18), ("founder", 18), ("globe-lamp", 12), ("books", 36), ("clock-white", 16)],
        "roof": [("dish", 34), ("flood", 16), ("weather", 22), ("nosmoke", 16), ("antenna", 16), ("junction", 16), ("bell", 14), ("railing", 40)],
    })
    b.WALL_A.update({"cloud": "vent-glow", "upper": "gold-record", "roof": "junction"})
    b.WALL_A_MORE.update({"cloud": ["poster-cloud", "eye"], "upper": ["clock-white", "founder"]})
    b.HALO.update({"screen-tokens": "cyan", "bubbles": "cyan", "meter": "amber", "vent-glow": "cyan",
                   "screen-deck": "cyan", "globe-lamp": "amber", "flood": "amber"})
    b.BASE_LIGHT.update({"screen-tokens": ["cyan", 0.9], "bubbles": ["cyan", 0.6], "vent-glow": ["cyan", 0.4],
                         "screen-deck": ["cyan", 0.9], "globe-lamp": ["amber", 0.9], "window-clouds": ["cyan", 0.35],
                         "flood": ["amber", 1.0]})
    for look in LOOKS_P4:
        b.LOOK_FURNITURE[look] = [("workstation", 116, 56), ("workstation-back", 116, 56), ("copier-station", 108, 60), ("planter", 52, 56), ("meeting-table", 124, 52)]
        b.LOOK_FURNITURE_JOIN[look] = 14
        b.LOOK_FURNITURE_ORDER[look] = "rows"
        if look != "roof":
            b.WALLROW_LOOKS.add(look)
        b.GROUND_LINE_SHEETS.update({f"furniture-{look}", f"wall-{look}-front"})
    b.LOOK_TALL.update({
        "cloud": {"planter": 64, "copier-station": 68, "cabinet": 48, "plant": 52},
        "upper": {"planter": 60, "plant": 56, "cabinet": 48},
        "roof": {"planter": 60, "copier-station": 64, "cabinet": 48, "plant": 52},
    })
    b.LOOK_PIECE_DROP.update({"upper": {"desk-b": ["#9BE564", "#D6F5A0", "#E8F5C8", "#A8B34A"]}})

    def set_from_planter(look):
        def f(pics):
            pl = b.crop(pics[f"room/{look}/planter.png"])
            if pl.shape[0] > 48:
                pl = b.fit(pl, max(4, round(pl.shape[1] * 48 / pl.shape[0])), 48)
            return b.canvas(pl)
        return f

    b.LOOK_EXTRA.update({
        "cloud": {"room/cloud/set.png": set_from_planter("cloud"), "room/cloud/rug.png": lambda pics: cloud_stage(CL)},
        "upper": {"props/lectern.png": lambda pics: lectern(), "props/lectern-lit.png": lambda pics: b.lit(lectern()),
                  "room/upper/set.png": set_from_planter("upper"), "room/upper/rug.png": lambda pics: upper_rug(UP)},
        "roof": {"room/roof/workstation.png": roof_workstation, "room/roof/set.png": lambda pics: patio_heater(), "room/roof/rug.png": lambda pics: helipad(RF),
                 "room/roof/desk.png": roof_desks("desk"), "room/roof/desk-b.png": roof_desks("desk-b"),
                 "room/roof/desk-back.png": roof_desks("desk-back"),
                 "room/roof/cabinet.png": roof_from_decor(5, 28, 44, 44), "room/roof/plant.png": roof_from_decor(4, 28, 48, 52),
                 "room/roof/copier.png": lambda pics: condenser(), "room/roof/printer.png": lambda pics: exhaust(),
                 "room/roof/plant-small.png": lambda pics: cone(),
                 **{f"props/drift/{k}.png": (lambda k: lambda pics: drift_pieces(pics)[f"props/drift/{k}.png"])(k)
                    for k in ("chair", "monitor", "papers", "mug", "stapler", "lamp", "plant", "phone", "binder", "keyboard")}},
    })

    register_1112(b, dict(tile_of=tile_of, inside=inside, clear_of_doors=clear_of_doors, puddle=puddle,
                          vent_tile=vent_tile, outlined=outlined, draw_rows=draw_rows, set_from_planter=set_from_planter))


def register_1112(b, h: dict) -> None:
    """Floors 11 and 12: the Stratosphere Office (`strato`) and the Orbit (`orbit`).

    - The Stratosphere Office (floor 11, 25 km up, thin air and cold; QUIRK_STRATO low gravity): a
      pressurised cabin of grey insulated panels with a rime of frost under the ceiling and in the
      corners, icicles; steel deck plates (#3A3F4E, a lit bevel #56607A, a shade #2B3140, joints
      #1E2230) with rivets, frost feathers creeping in from the walls, an ice patch, a tethered
      stapler or a dropped oxygen mask ("Tether your stapler"). Windows on the cloud sea far below and
      a dark sky; in one room of three a tentacle rises out of the clouds in the window (stage 3,
      sparingly). Its focal light: the flight radar console (cyan cone). Its boss room: a glass floor
      panel over the cloud sea, 25 km down ("no ceiling, no floor").
    - The Orbit (floor 12, a station module in orbit, zero gravity): white padded module panels with
      a blue handrail along the wall and a cable tray under the ceiling; padded deck mats in frame A's
      teal (#284350, bevel #2D4A54, shade #213845, joints #15242D) with velcro squares, foot loops and
      a clipped cable run. Viewports on the Earth; in one room a hull plate cracked open on the stars
      with the possessed cyan seeping out, in another the dark beside the Earth has an eye (stage 3,
      sparingly). Its focal light: the plant growth chamber's warm lamp (amber cone). Its boss room:
      the docking hatch the Great came aboard by ("Merger Docked"), its seams seeping cyan.
    """
    rgb, _look_c, _hash = b.rgb, b._look_c, b._hash
    W, SIDE, FRONT, WALL_TOP, WALL_FOOT, TILE = b.W, b.SIDE, b.FRONT, b.WALL_TOP, b.WALL_FOOT, b.TILE
    FY = WALL_FOOT + 1
    inside, clear_of_doors, puddle, outlined, draw_rows = h["inside"], h["clear_of_doors"], h["puddle"], h["outlined"], h["draw_rows"]

    def px(img, x, y, c):
        if SIDE < x < W - SIDE - 1 and FY < y < FRONT - 1:
            img[y, x] = rgb(c) if isinstance(c, str) else c

    def same(img, y, x, c) -> bool:
        return tuple(int(v) for v in img[y, x]) == (rgb(c) if isinstance(c, str) else tuple(c))

    # ------------------------------------------------------------------ the stratosphere office
    ST = dict(_look_c(grain=0, wall="#677072", wall_mid="#5B6D74", wall_worn="#53595E", wall_shade="#415161", wall_hi="#99AFBA",
                      skirt_hi="#53595E", skirt="#2B3140", skirt_lo="#14121C",
                      tile="#3A3F4E", tile_hi="#56607A", rub="#3A3F4E", tile_dark="#2B3140", joint="#1E2230",
                      trim="#2B3140", trim_hi="#3A3F4E", joint_dark="#14121C", void="#0B0E14"), flat_top=True)

    def frost_fern(img, x, y, dx, dy, n, var, tone="#85A2AB", tip="#C4C8CC"):
        """A frost feather: a stem of `n` pixels away from a wall with short side branches every other
        pixel, the cool grey-teal with a paler tip; flat, one pixel wide."""
        for i in range(n):
            xx, yy = x + dx * i, y + dy * i
            if not (SIDE < xx < W - SIDE - 1 and FY - 1 < yy < FRONT - 1):
                return
            img[yy, xx] = rgb(tip if i >= n - 2 else tone)
            if i % 2 == 1 and i < n - 2:
                for k in range(1, 2 + (n - i) // 4):
                    for sgn in (1, -1):
                        if dx == 0:
                            bx, by = xx + sgn * k, yy - dy * (k - 1)
                        else:
                            bx, by = xx - dx * (k - 1), yy + sgn * k
                        if SIDE < bx < W - SIDE - 1 and FY < by < FRONT - 1 and _hash(i, k + 3 * (sgn > 0), var) % 4:
                            img[by, bx] = rgb(tone)

    def ice(img, cx, cy, w, hh, var):
        """A patch of ice on the deck: a flat sheet a step lighter and cooler than the steel, its upper
        left rim pale, a white glint and two thin cracks (a frozen leak, not a pool of light)."""
        puddle(img, cx, cy, w, hh, rgb("#56607A"), rgb("#85A2AB"), rgb("#DCE6EC"), var)
        for k in range(2):
            x, y = cx - w // 2 + k * w // 2, cy - 1 + k
            for i in range(w // 2):
                xx, yy = x + i, y + (i // 3) * (1 if k else -1) // 2
                if same(img, yy, xx, "#56607A"):
                    img[yy, xx] = rgb("#85A2AB")

    def stapler(img, x, y):
        """A red stapler tethered to a floor ring by a coiled cord ("PA: Tether your stapler"), lit
        from the top left, its dark base and hinge, the coil a grey zigzag, the ring a bolted eye."""
        rows = ["..llllllllll....",
                ".lrrrrrrrrrrhh..",
                "lrrrrrrrrrrrrhg.",
                "ddddddddddddddgg",
                "kkkkkkkkkkkkkkkk"]
        col = {"l": "#FF8A7A", "r": "#E5484D", "h": "#9E2A36", "g": "#828C91", "d": "#2B3140", "k": "#14121C"}
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in col:
                    px(img, x + i, y + j, col[ch])
        for i in range(22):
            px(img, x + 16 + i, y + 3 + (-1 if (i // 2) % 2 else 1) * (i % 2), "#99AFBA" if i % 4 == 0 else "#828C91")
        rx, ry = x + 39, y + 1
        for dx, dy, c in ((1, 0, "#C4C8CC"), (2, 0, "#C4C8CC"), (0, 1, "#C4C8CC"), (3, 1, "#53595E"), (0, 2, "#828C91"),
                          (3, 2, "#53595E"), (1, 3, "#53595E"), (2, 3, "#53595E"), (1, 1, "#14121C"), (2, 1, "#14121C"),
                          (1, 2, "#14121C"), (2, 2, "#14121C")):
            px(img, rx + dx, ry + dy, c)

    def mask(img, x, y):
        """A dropped yellow oxygen mask, its strap and its clear tube curling away over the deck."""
        rows = ["..yyyy..", ".yLLLLy.", "yLyyyyay", "yyyyyyaa", ".aaaaaa.", "..kkkk.."]
        col = {"y": "#D9A51E", "L": "#FFD84A", "a": "#8A6A10", "k": "#14121C"}
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in col:
                    px(img, x + i, y + j, col[ch])
        for i in range(24):
            yy = y + 3 + int(round(2.6 * np.sin(i / 2.6)))
            px(img, x + 8 + i, yy, "#C4C8CC" if i % 3 == 0 else "#99AFBA")
            px(img, x + 8 + i, yy + 1, "#53595E")

    def strato_floor(img, variant, K):
        """Steel deck plates two tiles by two (64 x 56): a joint, a lit bevel on the top and left, a
        shade on the bottom and right, a rivet every 16 pixels along the edges; one plate in four a
        tread plate (raised dashes, lit on their upper left, turned in turn). Frost feathers creep
        in from the back and side walls, an ice patch, and one of the cabin's small things on the deck."""
        tile, hi, sh, joint = K["tile"], K["tile_hi"], K["tile_dark"], K["joint"]
        rivet_lo = rgb("#1E2230")
        for y in range(FY, FRONT):
            iy = (y - FY) % 56
            for x in range(SIDE, W - SIDE):
                ix = (x - SIDE) % 64
                plate = ((x - SIDE) // 64, (y - FY) // 56)
                c = tile
                if ix == 0 or iy == 0:
                    c = joint
                elif ix == 1 or iy == 1:
                    c = hi
                elif ix == 63 or iy == 55:
                    c = sh
                elif (ix in (4, 59) and iy % 16 == 4) or (iy in (4, 51) and ix % 16 == 8):
                    c = hi
                elif (ix in (5, 60) and iy % 16 == 5) or (iy in (5, 52) and ix % 16 == 9):
                    c = rivet_lo
                elif _hash(plate[0], plate[1], 611 + variant) % 6 == 0 and 8 <= ix <= 55 and 8 <= iy <= 47:
                    # (diamond tread: a dash of three pixels every 8 by 6, the next row turned)
                    cx, cy = (ix - 8) % 8, (iy - 8) % 6
                    turn = ((ix - 8) // 8 + (iy - 8) // 6) % 2
                    # (a dash lies one way, its neighbour the other way; its shade under or right of it)
                    if (turn == 0 and cy == 2 and 2 <= cx <= 4) or (turn == 1 and cx == 3 and 1 <= cy <= 3):
                        c = hi
                    elif (turn == 0 and cy == 3 and 3 <= cx <= 5) or (turn == 1 and cx == 4 and 2 <= cy <= 4):
                        c = sh
                img[y, x] = c
        # (frost feathers from the back wall's foot and up the side walls, more in the back corners)
        for k in range(26):
            side = k % 3
            if side == 0:
                x = SIDE + 4 + _hash(k, variant, 621) % (W - 2 * SIDE - 8)
                if not clear_of_doors(x, FY + 2, 6):
                    continue
                frost_fern(img, x, FY + 1, 0, 1, 6 + _hash(k, variant, 622) % 9, variant + k)
            else:
                y = FY + 3 + (_hash(k, variant, 623) % 120 if k % 2 else 150 + _hash(k, variant, 623) % 120)
                if not clear_of_doors(SIDE + 2, y, 6):
                    continue
                if side == 1:
                    frost_fern(img, SIDE + 1, y, 1, 0, 6 + _hash(k, variant, 624) % 8, variant + k)
                else:
                    frost_fern(img, W - SIDE - 2, y, -1, 0, 6 + _hash(k, variant, 624) % 8, variant + k)
        for cx, dx in ((SIDE + 1, 1), (W - SIDE - 2, -1)):
            for k in range(6):
                frost_fern(img, cx + dx * 4 * k, FY + 1, 0, 1, 16 - 2 * k, variant + 40 + k)
            # (a rime along the deck's first row and up the side wall's foot in the back corners)
            for k in range(40):
                img[FY + 1 + (k % 2) * (_hash(k, variant, 625) % 2), cx + dx * k] = rgb("#85A2AB")
        # (the floor's props: an ice patch (two in the bare base), a tethered stapler or a dropped mask)
        spots = [(150, 290, 24, 7), (482, 150, 20, 6), (520, 300, 22, 7), (120, 150, 18, 6)]
        for k in range(1 if variant < 3 else 2):
            cx, cy, w, hh = spots[(variant + 2 * k) % 4]
            ice(img, cx, cy, w, hh, variant + k)
        # (a floor vent breathing the cabin's cold air, frost feathered round its grille)
        tx, ty = ((14, 2), (4, 6), (12, 4), (6, 3))[variant % 4]
        h["vent_tile"](img, tx, ty, K, rgb("#1E2230"))
        vx, vy = SIDE + tx * TILE[0], FY + ty * TILE[1]
        for k in range(5):
            frost_fern(img, vx + 6 + 5 * k, vy + TILE[1] - 3, 0, -1, 3 + _hash(k, variant, 626) % 3, variant + 60 + k)
            frost_fern(img, vx + 6 + 5 * k, vy + 3, 0, 1, 2 + _hash(k, variant, 627) % 3, variant + 70 + k)
        if variant in (0, 2, 3):
            stapler(img, *((440, 268), (230, 180), (380, 300), (200, 250))[variant])
        if variant in (1, 3):
            mask(img, *((0, 0), (410, 286), (0, 0), (470, 200))[variant])

    def strato_wall(img, variant, K):
        """The cabin's back wall: insulated panels (a seam every 64 pixels with a rivet top and bottom,
        a rail at mid height), a rime of frost under the ceiling with icicles, frost in the two upper
        corners and on the rubber seal at the foot."""
        top = b.WALL_TOP_SHADE
        lo = WALL_FOOT - 8
        plaster = {K["wall"], K["wall_mid"], K["wall_worn"]}
        for x in range(SIDE + 32, W - SIDE - 8, 64):
            for y in range(top + 2, lo):
                if tuple(int(v) for v in img[y, x]) in plaster:
                    img[y, x] = K["wall_shade"]
                    if tuple(int(v) for v in img[y, x + 1]) in plaster:
                        img[y, x + 1] = K["wall_hi"]
            for y in (top + 6, lo - 5):
                img[y, x - 3] = K["wall_hi"]
                img[y + 1, x - 3] = K["wall_shade"]
                img[y, x + 4] = K["wall_hi"]
                img[y + 1, x + 4] = K["wall_shade"]
        # (the rail: a shade line with its light line above, at two thirds of the wall)
        ry = top + 22
        for x in range(SIDE + 1, W - SIDE - 1):
            if tuple(int(v) for v in img[ry, x]) in plaster:
                img[ry, x] = K["wall_shade"]
            if tuple(int(v) for v in img[ry - 1, x]) in plaster:
                img[ry - 1, x] = K["wall_hi"]
        # (rime under the ceiling: a ragged white band two or three pixels deep, icicles below it)
        for x in range(SIDE, W - SIDE):
            d = 2 + _hash(x // 3, variant, 631) % 2
            img[top - 1:top - 1 + d, x] = rgb("#99AFBA")
            img[top - 1, x] = rgb("#C4C8CC")
            if _hash(x, variant, 632) % 9 == 0:
                n = 2 + _hash(x, variant, 633) % 5
                for y in range(top - 1 + d, top - 1 + d + n):
                    img[y, x] = rgb("#C4C8CC") if y < top + d + n - 2 else rgb("#DCE6EC")
        # (frost in the upper corners: feathers grown in from the corner, on the plaster only)
        for cx, dx in ((SIDE, 1), (W - SIDE - 1, -1)):
            for k in range(7):
                x0 = cx + dx * (1 + _hash(k, variant, 634) % 18)
                y0 = top + 1 + _hash(k, variant, 635) % 20
                for i in range(3 + _hash(k, variant, 636) % 6):
                    x, y = x0 + dx * i, y0 + (i // 2)
                    if tuple(int(v) for v in img[y, x]) in plaster | {K["wall_shade"], K["wall_hi"]}:
                        img[y, x] = rgb("#99AFBA" if i < 3 else "#85A2AB")
        # (frost on the rubber seal at the foot: pale flecks)
        for x in range(SIDE + 2, W - SIDE - 2):
            if _hash(x, variant, 637) % 7 == 0:
                img[WALL_FOOT - 5, x] = rgb("#53595E")
                if _hash(x, variant, 638) % 3 == 0:
                    img[WALL_FOOT - 6, x] = rgb("#85A2AB")

    def glass_floor(K):
        """The strato boss room: a glass floor panel, seven tiles by three, over the cloud sea 25 km
        down: a steel frame (lit top and left, shaded bottom and right) with bolts, two mullions, and
        through the glass the deep blue with the tops of the clouds far below lit from the top left,
        a frost rim inside the frame and one long reflection across the panes."""
        w, hh = 7 * TILE[0], 3 * TILE[1]
        out = np.zeros((hh, w, 4), np.uint8)
        out[..., 3] = 255
        c = {k: rgb(v) for k, v in {"deep": "#18305C", "blue": "#2458A6", "cl": "#C4C8CC", "cl_hi": "#DCE6EC", "cl_lo": "#99AFBA",
                                     "cl_sh": "#85A2AB", "fr": "#53595E", "fr_hi": "#828C91", "fr_lo": "#2B3140", "edge": "#14121C",
                                     "frost": "#85A2AB", "refl": "#4DA3FF", "bolt": "#C4C8CC"}.items()}
        out[..., :3] = c["deep"]
        # (the cloud sea: rounded cloud tops in rows, each lit on its upper left, its underside the
        # cooler grey; a blue gap between the banks)
        for k in range(70):
            cx = (_hash(k, 1, 641) % (w + 20)) - 10
            cy = 8 + (_hash(k, 2, 642) % (hh - 10))
            r = 3 + _hash(k, 3, 643) % 5
            for y in range(max(0, cy - r), min(hh, cy + r // 2 + 1)):
                for x in range(max(0, cx - 2 * r), min(w, cx + 2 * r + 1)):
                    d = ((x - cx) / (2.0 * r)) ** 2 + ((y - cy) / float(r)) ** 2
                    if d < 1.0:
                        lit = ((x - cx) / (2.0 * r) + (y - cy) / float(r)) < -0.45
                        low = (y - cy) > r * 0.15
                        out[y, x, :3] = c["cl_hi"] if lit else (c["cl_sh"] if low else c["cl"])
        # (the haze between the banks: a band of the mid blue where the deep blue meets a cloud below it)
        deep = (out[..., :3] == c["deep"]).all(-1)
        under = np.zeros_like(deep)
        under[:-2] = ~deep[2:]
        out[deep & under, :3] = c["blue"]
        # (one long reflection across the glass, two pixels wide)
        for x in range(w):
            y = int(hh * 0.85 - x * 0.32)
            for d in (0, 1):
                if 0 <= y + d < hh and (x // 50) % 2 == 0:
                    out[y + d, x, :3] = c["refl"] if d == 0 else c["cl_lo"]
        # (the frame: an edge, a steel band four pixels wide lit top and left, frost inside, mullions)
        for y in range(hh):
            for x in range(w):
                ring = min(x, y, w - 1 - x, hh - 1 - y)
                lower = (w - 1 - x) == ring or (hh - 1 - y) == ring
                if ring == 0:
                    out[y, x, :3] = c["edge"]
                elif ring <= 4:
                    out[y, x, :3] = c["fr_lo"] if lower else (c["fr_hi"] if ring == 1 else c["fr"])
                elif ring == 5:
                    out[y, x, :3] = c["edge"]
                elif ring == 6 and _hash(x, y, 644) % 3:
                    out[y, x, :3] = c["frost"]
        for mx in (w // 3, 2 * w // 3):
            out[5:hh - 5, mx - 2:mx + 2, :3] = c["fr"]
            out[5:hh - 5, mx - 2, :3] = c["fr_hi"]
            out[5:hh - 5, mx + 1, :3] = c["fr_lo"]
            out[5:hh - 5, mx - 3, :3] = c["edge"]
            out[5:hh - 5, mx + 2, :3] = c["edge"]
        for bx in list(range(10, w - 5, 24)):
            for by in (2, hh - 3):
                out[by, bx, :3] = c["bolt"]
                out[by, bx + 1, :3] = c["fr_lo"]
        return out

    def tentacle_window(pic, kind):
        """Stage 3, sparingly: a window piece with a tentacle rising out of the clouds far below
        (strato) or an eye opening in the dark beside the Earth (orbit), the possessed cyan in it;
        drawn only where the picture shows its glass, so the frame stays whole."""
        out = pic.copy()
        hx = np.array(["#%02X%02X%02X" % tuple(int(v) for v in q) for q in out[..., :3].reshape(-1, 3)]).reshape(out.shape[:2])
        glass = (out[..., 3] > 0) & np.isin(hx, ["#14121C", "#0B0E14", "#1E2230", "#18305C", "#2458A6", "#24163F", "#2B3140", "#15242D", "#0E1B23",
                                                  "#4DA3FF", "#A8D8FF", "#C4C8CC", "#DCE6EC", "#99AFBA", "#85A2AB", "#F4F1E8", "#FFFFFF", "#3B6379", "#5F828D"])
        ys, xs = np.where(glass)
        if len(ys) == 0:
            return out
        gx0, gx1, gy0, gy1 = xs.min(), xs.max(), ys.min(), ys.max()
        if kind == "tentacle":
            bx = gx0 + (gx1 - gx0) * 2 // 3
            for y in range(gy1, gy0 + 2, -1):
                t = (gy1 - y) / max(1, gy1 - gy0 - 2)
                cx = bx + int(3 * np.sin(t * 3.4)) - int(4 * t * t)
                hw = max(0, int(2.6 - 2.2 * t))
                for x in range(cx - hw, cx + hw + 1):
                    if glass[y, x]:
                        out[y, x, :3] = rgb("#14121C") if x > cx - hw or hw == 0 else rgb("#2B3140")
                if hw >= 1 and (gy1 - y) % 4 == 2 and glass[y, cx + hw]:
                    out[y, cx + hw, :3] = rgb("#12A5B0")
        else:
            cx, cy = (gx0 + gx1) // 2 - (gx1 - gx0) // 5, gy0 + (gy1 - gy0) // 3
            for y in range(cy - 2, cy + 3):
                for x in range(cx - 5, cx + 6):
                    if not glass[y, x]:
                        continue
                    d = ((x - cx) / 5.5) ** 2 + ((y - cy) / 2.5) ** 2
                    if d < 1.0:
                        out[y, x, :3] = rgb("#0C5F6B")
                        if abs(x - cx) <= 1:
                            out[y, x, :3] = rgb("#14121C") if abs(x - cx) == 0 else rgb("#12A5B0")
                    elif d < 1.6 and y == cy - 2 or (d < 1.6 and y == cy + 2):
                        out[y, x, :3] = rgb("#14121C")
            if glass[cy, cx - 2]:
                out[cy, cx - 2, :3] = rgb("#A8F0FF")
        return out

    b.LOOKS["strato"] = {
        "C": ST,
        "halo": {"cyan": rgb("#5F828D"), "amber": rgb("#937A5D")},
        "halo_in": {"cyan": rgb("#85A2AB"), "amber": rgb("#C8B48E")},
        "halo_rect": [2, 4, 3],
        "decor": [[["window-strato", 262, 30], ["heat-lamp", 358, 32], ["screen-radar", 480, 30], ["altimeter", 404, 33], ["mask-box", 120, 36], ["poster-up", 560, 31]],
                  [["porthole", 262, 31], ["screen-radar", 358, 30], ["window-strato", 480, 30], ["mask-box", 404, 36], ["heat-lamp", 120, 32], ["thermo", 560, 30]],
                  [["window-deep", 262, 30], ["porthole", 358, 31], ["heat-lamp", 480, 32], ["screen-radar", 304, 30], ["thermo", 120, 30], ["altimeter", 560, 33]],
                  []],
        "pattern": "strato", "wall_draw": strato_wall,
    }

    # ------------------------------------------------------------------ the orbit
    OB = dict(_look_c(grain=0, wall="#828C91", wall_mid="#677072", wall_worn="#5B6D74", wall_shade="#53595E", wall_hi="#C4C8CC",
                      skirt_hi="#53595E", skirt="#2B3140", skirt_lo="#14121C",
                      tile="#284350", tile_hi="#2D4A54", rub="#284350", tile_dark="#213845", joint="#15242D",
                      trim="#2B3140", trim_hi="#3A3F4E", joint_dark="#0E1B23", void="#0B0E14"), flat_top=True)

    def foot_loop(img, x, y):
        """A foot restraint loop strapped to a mat: a grey fabric U, lit on its top."""
        rows = [".hhhhhhhhhh.", "hggggggggggs", "hg........gs", "hg........gs", "hg........gs", "sk........ks", "kk........kk"]
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != ".":
                    px(img, x + i, y + j, {"h": "#C4C8CC", "g": "#828C91", "s": "#53595E", "k": "#14121C"}[ch])

    def hull_crack(img, tx, ty, var):
        """Stage 3, one room of three: a mat torn and the hull plate under it cracked open on the
        stars across two tiles, the possessed cyan seeping along both lips of the crack."""
        x0, y0 = SIDE + tx * TILE[0], FY + ty * TILE[1]
        x, y = x0 + 3, y0 + 14
        n = 2 * TILE[0] - 6
        for i in range(n):
            wdt = int(round(3.2 * np.sin(np.pi * i / n)))
            for d in range(-wdt, wdt + 1):
                px(img, x, y + d, "#0B0E14")
                if wdt >= 2 and _hash(i, d, var + 653) % 9 == 0:
                    px(img, x, y + d, "#DCE6EC" if _hash(i, d, var + 654) % 2 else "#85A2AB")
            px(img, x, y - wdt - 1, "#12A5B0" if i % 3 else "#A8F0FF")
            px(img, x, y - wdt - 2, "#0C5F6B")
            px(img, x, y + wdt + 1, "#0C5F6B")
            if i % 5 == 2:
                px(img, x, y + wdt + 2, "#0C5F6B")
            x += 1
            if _hash(i, var, 651) % 3 == 0:
                y += 1 if _hash(i, var, 652) % 2 else -1
            y = min(max(y, y0 + 6), y0 + TILE[1] - 6)

    def orbit_floor(img, variant, K):
        """Padded deck mats in frame A's teal: each tile a mat with rounded corners (the joint's dark
        in its corner pixels), its lit edge on the top and left, a shade on the bottom and right; one
        in four with a grey velcro square, a few with a foot loop; a bundle of cables clipped along a
        joint row (a blue, a grey), and in one room of three the hull crack."""
        tile, hi, sh, joint = K["tile"], K["tile_hi"], K["tile_dark"], K["joint"]
        for y in range(FY, FRONT):
            ty, iy = (y - FY) // TILE[1], (y - FY) % TILE[1]
            for x in range(SIDE, W - SIDE):
                tx, ix = (x - SIDE) // TILE[0], (x - SIDE) % TILE[0]
                c = tile
                corner = min(ix, TILE[0] - ix) <= 1 and min(iy, TILE[1] - iy) <= 1
                if ix == 0 or iy == 0 or corner:
                    c = joint
                elif ix == 1 or iy == 1:
                    c = hi
                elif ix == TILE[0] - 1 or iy == TILE[1] - 1:
                    c = sh
                elif _hash(tx, ty, 661 + variant) % 13 == 0 and 10 <= ix <= 21 and 9 <= iy <= 17:
                    c = rgb("#53595E") if iy < 17 and ix < 21 else rgb("#3A3F4E")
                    if iy == 9 or ix == 10:
                        c = rgb("#677072")
                img[y, x] = c
        # (foot loops near the desks' places: a few, away from the doors)
        for k in range(5):
            tx, ty = 1 + _hash(k, variant, 662) % 17, _hash(k, variant, 663) % 9
            x, y = SIDE + tx * TILE[0] + 12, FY + ty * TILE[1] + 11
            if clear_of_doors(x, y, 10) and _hash(tx, ty, 661 + variant) % 7:
                foot_loop(img, x, y)
        # (the cable run along a joint row: a blue and a grey cable side by side, a clip every tile)
        row = (5, 3, 6, 4)[variant % 4]
        y = FY + row * TILE[1]
        for x in range(SIDE + 2, W - SIDE - 2):
            if 270 < x < 370 and variant < 3:
                continue
            img[y - 1, x] = rgb("#4DA3FF")
            img[y, x] = rgb("#2458A6")
            img[y + 1, x] = rgb("#828C91")
            img[y + 2, x] = rgb("#53595E")
            if (x - SIDE) % TILE[0] in (14, 15, 16):
                img[y - 2:y + 4, x] = rgb("#C4C8CC") if (x - SIDE) % TILE[0] == 14 else rgb("#828C91")
        if variant == 1:
            hull_crack(img, 12, 6, variant)

    def orbit_wall(img, variant, K):
        """The module's back wall: a cable tray under the ceiling (a dark channel with a blue and a grey
        cable, clips), white padded panels (a seam every 48 pixels, a seam across, small velcro
        patches), and the blue handrail along the wall on its standoffs, broken at the back door."""
        top = b.WALL_TOP_SHADE
        lo = WALL_FOOT - 8
        plaster = {K["wall"], K["wall_mid"], K["wall_worn"]}
        img[top - 2:top + 3, SIDE:W - SIDE] = rgb("#2B3140")
        img[top - 2, SIDE:W - SIDE] = rgb("#3A3F4E")
        img[top + 3, SIDE:W - SIDE] = rgb("#14121C")
        for x in range(SIDE, W - SIDE):
            img[top - 1, x] = rgb("#2458A6")
            img[top, x] = rgb("#18305C")
            img[top + 1, x] = rgb("#828C91")
            img[top + 2, x] = rgb("#53595E")
            if (x - SIDE) % 40 in (0, 1):
                img[top - 2:top + 3, x] = rgb("#C4C8CC") if (x - SIDE) % 40 == 0 else rgb("#828C91")
        for x in range(SIDE + 24, W - SIDE - 8, 48):
            for y in range(top + 4, lo):
                if tuple(int(v) for v in img[y, x]) in plaster:
                    img[y, x] = K["wall_shade"]
                    if tuple(int(v) for v in img[y, x + 1]) in plaster:
                        img[y, x + 1] = K["wall_hi"]
        sy = top + 17
        for x in range(SIDE + 1, W - SIDE - 1):
            if tuple(int(v) for v in img[sy, x]) in plaster:
                img[sy, x] = K["wall_mid"]
        for k in range(12):
            x = SIDE + 30 + _hash(k, variant, 671) % (W - 2 * SIDE - 60)
            y = top + 7 + _hash(k, variant, 672) % 26
            if all(tuple(int(v) for v in img[y + j, x + i]) in plaster for i in range(4) for j in range(3)):
                img[y:y + 3, x:x + 4] = K["wall_hi"]
                img[y + 2, x:x + 4] = K["wall_mid"]
        # (the handrail: a blue bar lit on its top, a shade under it, a standoff every 64 pixels)
        hy = lo - 7
        for x in range(SIDE + 6, W - SIDE - 6):
            if 288 < x < 352:
                continue
            img[hy, x] = rgb("#4DA3FF")
            img[hy + 1, x] = rgb("#2458A6")
            img[hy + 2, x] = rgb("#18305C")
            if (x - SIDE - 6) % 64 in (8, 9, 10):
                img[hy + 3:hy + 6, x] = rgb("#C4C8CC") if (x - SIDE - 6) % 64 == 8 else rgb("#53595E")

    def docking_hatch(K):
        """The orbit's boss room: the docking hatch in the deck, seven tiles by three, where the Great
        came aboard ("Merger Docked"): a dark steel plate with a hazard band, a round ring lit on its
        upper left with eight bolts, the hatch with its two handles, and the possessed cyan seeping
        from its seam."""
        w, hh = 7 * TILE[0], 3 * TILE[1]
        out = np.zeros((hh, w, 4), np.uint8)
        out[..., 3] = 255
        c = {k: rgb(v) for k, v in {"plate": "#2B3140", "plate_hi": "#3A3F4E", "edge": "#14121C", "y": "#D9A51E", "y_lo": "#8A6A10",
                                     "ring": "#828C91", "ring_hi": "#C4C8CC", "ring_lo": "#53595E", "hatch": "#3A3F4E", "hatch_hi": "#56607A",
                                     "hatch_lo": "#2B3140", "seep": "#12A5B0", "seep_lo": "#0C5F6B", "bolt": "#DCE6EC"}.items()}
        out[..., :3] = c["plate"]
        for y in range(hh):
            for x in range(w):
                ring = min(x, y, w - 1 - x, hh - 1 - y)
                if ring == 0:
                    out[y, x, :3] = c["edge"]
                elif ring == 1:
                    out[y, x, :3] = c["plate_hi"]
                elif 3 <= ring <= 6:
                    out[y, x, :3] = c["y"] if ((x + y) // 5) % 2 == 0 else c["edge"]
                    if ring == 6 and ((x + y) // 5) % 2 == 0:
                        out[y, x, :3] = c["y_lo"]
                elif ring == 7:
                    out[y, x, :3] = c["edge"]
        cx, cy = w // 2, hh // 2
        R = 34
        for y in range(hh):
            for x in range(w):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d > R + 1:
                    continue
                ang = (x - cx) + (y - cy)
                if d > R:
                    out[y, x, :3] = c["edge"]
                elif d > R - 7:
                    out[y, x, :3] = c["ring_hi"] if (d > R - 2 and ang < 0) else (c["ring_lo"] if ang > 6 else c["ring"])
                elif d > R - 9:
                    out[y, x, :3] = c["seep"] if (_hash(x, y, 681) % 5) else c["seep_lo"]
                elif d > R - 10:
                    out[y, x, :3] = c["edge"]
                else:
                    out[y, x, :3] = c["hatch_hi"] if ang < -20 else (c["hatch_lo"] if ang > 22 else c["hatch"])
        for k in range(8):
            a = k * np.pi / 4 + np.pi / 8
            bx, by = int(round(cx + (R - 3.5) * np.cos(a))), int(round(cy + (R - 3.5) * np.sin(a)))
            out[by - 1:by + 1, bx - 1:bx + 1, :3] = c["bolt"]
            out[by + 1, bx - 1:bx + 1, :3] = c["ring_lo"]
        # (the hatch's handwheel in its middle: a rim lit on its upper left, four spokes, the hub;
        # a wheel, not two bars, which read as the roof's helipad letter)
        for y in range(cy - 13, cy + 14):
            for x in range(cx - 13, cx + 14):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                ang = (x - cx) + (y - cy)
                if 9.5 <= d <= 12.5:
                    out[y, x, :3] = c["ring_hi"] if (ang < -4 and d <= 11.5) else (c["ring_lo"] if ang > 4 else c["ring"])
                elif 12.5 < d <= 13.5 or 8.5 <= d < 9.5:
                    out[y, x, :3] = c["edge"]
                elif d < 8.5 and (abs(x - cx) <= 1 or abs(y - cy) <= 1):
                    out[y, x, :3] = c["ring"] if (x - cx == -1 or y - cy == -1) else c["ring_lo"]
                    if abs(x - cx) <= 1 and abs(y - cy) <= 1:
                        out[y, x, :3] = c["bolt"]
        return out

    b.LOOKS["orbit"] = {
        "C": OB,
        "halo": {"cyan": rgb("#85A2AB"), "amber": rgb("#937A5D")},
        "halo_in": {"cyan": rgb("#99AFBA"), "amber": rgb("#C8B48E")},
        "halo_rect": [2, 4, 3],
        "decor": [[["viewport", 262, 29], ["beacon", 358, 33], ["screen-orbit", 480, 30], ["intercom", 404, 35], ["bags", 120, 31], ["handle", 560, 31]],
                  [["window-space", 262, 30], ["screen-orbit", 358, 30], ["viewport", 480, 29], ["clock-orbit", 404, 32], ["beacon", 120, 33], ["bags", 560, 31]],
                  [["viewport-deep", 262, 29], ["clock-orbit", 358, 32], ["window-space", 480, 30], ["beacon", 304, 33], ["handle", 120, 31], ["screen-orbit", 560, 30]],
                  []],
        "pattern": "orbit", "wall_draw": orbit_wall,
    }

    def strato_inner(face, K):
        """A closet's or a hall's wall face in the cabin's panels: its rime, a seam and rivets."""
        face[1, :, :3] = rgb("#C4C8CC")
        face[2, :, :3] = rgb("#99AFBA")
        for x in (5, 17, 28):
            face[3:3 + 1 + (x % 3), x, :3] = rgb("#C4C8CC")
        face[2:24, 15, :3] = K["wall_shade"]
        face[2:24, 16, :3] = K["wall_hi"]
        face[14, :, :3] = K["wall_shade"]
        face[13, :15, :3] = K["wall_hi"]
        face[13, 17:, :3] = K["wall_hi"]

    def orbit_inner(face, K):
        """A closet's or a hall's wall face in the module's padded panels, with the blue handrail."""
        face[1:4, :, :3] = rgb("#2B3140")
        face[2, :, :3] = rgb("#2458A6")
        face[2:24, 23, :3] = K["wall_shade"]
        face[2:24, 24, :3] = K["wall_hi"]
        face[18, :, :3] = rgb("#4DA3FF")
        face[19, :, :3] = rgb("#2458A6")
        face[20, :, :3] = rgb("#18305C")
        face[21:24, 8, :3] = rgb("#C4C8CC")
        face[21:24, 9, :3] = rgb("#53595E")

    b.INNER_DRAW.update({"strato": strato_inner, "orbit": orbit_inner})

    # ------------------------------------------------------------------ the tables build.py reads
    b.HALO_ROUND.update({"heat-lamp", "beacon"})
    b.FLOOR_PATTERNS.update({"strato": strato_floor, "orbit": orbit_floor})
    b.LOOK_PIECE_NAMES.update({
        "strato": [("window-strato", 44), ("porthole", 28), ("screen-radar", 40), ("altimeter", 24), ("mask-box", 22), ("heat-lamp", 22), ("thermo", 12), ("poster-up", 22)],
        "orbit": [("viewport", 34), ("window-space", 48), ("screen-orbit", 40), ("handle", 22), ("intercom", 16), ("clock-orbit", 18), ("bags", 32), ("beacon", 14)],
    })
    b.WALL_A.update({"strato": "mask-box", "orbit": "intercom"})
    b.WALL_A_MORE.update({"strato": ["porthole-small", "thermo"], "orbit": ["beacon", "clock-orbit"]})
    b.HALO.update({"screen-radar": "cyan", "heat-lamp": "amber", "screen-orbit": "cyan", "beacon": "amber"})
    b.BASE_LIGHT.update({"screen-radar": ["cyan", 0.9], "heat-lamp": ["amber", 0.9], "window-strato": ["cyan", 0.35], "window-deep": ["cyan", 0.35],
                         "porthole": ["cyan", 0.25], "screen-orbit": ["cyan", 0.9], "beacon": ["amber", 0.7], "viewport": ["cyan", 0.35],
                         "viewport-deep": ["cyan", 0.35], "window-space": ["cyan", 0.3]})
    for look in ("strato", "orbit"):
        b.LOOK_FURNITURE[look] = [] if look == "orbit" else [("workstation", 116, 56), ("workstation-back", 116, 56), ("copier-station", 108, 60), ("planter", 52, 56), ("meeting-table", 124, 52)]
        b.LOOK_FURNITURE_JOIN[look] = 14
        b.LOOK_FURNITURE_ORDER[look] = "rows"
        b.WALLROW_LOOKS.add(look)
        b.GROUND_LINE_SHEETS.update({f"furniture-{look}", f"wall-{look}-front"})
    b.LOOK_TALL.update({
        "strato": {"planter": 60, "copier-station": 64, "cabinet": 48, "plant": 52},
        "orbit": {"planter": 60, "copier-station": 64, "cabinet": 48, "plant": 52},
    })

    b.LOOK_DECOR_EXTRA.update({
        "strato": {"window-deep": lambda lw: tentacle_window(lw["window-strato"], "tentacle"),
                   "porthole-small": lambda lw: b.rim(b.finish(b.fit(lw["_raw"]["porthole"], 16), False))},
        "orbit": {"viewport-deep": lambda lw: tentacle_window(lw["viewport"], "eye")},
    })
    # (the orbit's template furniture sheet failed three times at the service (503, no capacity): its
    # pieces are made by rule from the orbit's back-wall sheet, wall-orbit-front: the double
    # workstation two of its desks side by side, its back two desk backs, the stowage corner its rack
    # beside its coffee machine, the planter two plant growth columns (also the set piece), the module
    # table a desk's body drawn out long with its things drawn on top)
    def warm(pic, box, cmap):
        """Recolour `pic` inside `box` (x0, y0, x1, y1; None: all of it) by a palette map."""
        out = pic.copy()
        x0, y0, x1, y1 = box or (0, 0, pic.shape[1], pic.shape[0])
        sub = out[y0:y1, x0:x1]
        for a_, b_ in cmap.items():
            m = (sub[..., :3] == rgb(a_)).all(-1) & (sub[..., 3] > 0)
            sub[m, :3] = rgb(b_)
        return out

    _oc = {}
    GREENS = ["#9BE564", "#D6F5A0", "#E8F5C8", "#A8B34A"]

    def orbit_cut():
        if "w" not in _oc:
            _oc["w"] = b.pieces("wall-orbit-front", 8, 3, smooth=3)
        return _oc["w"]

    def orbit_piece(name):
        def f(pics):
            desk, desk_b, desk_back, rack, coffee, bike, tube, helmet = orbit_cut()
            drop = b.FURNITURE_DROP
            if name == "workstation":
                return np.concatenate([b._fit_piece(desk, 58, 56, 0, drop), b._fit_piece(desk_b, 58, 56, 0, drop + GREENS)], axis=1)
            if name == "workstation-back":
                half = b._fit_piece(desk_back, 58, 56, 0, drop)
                return np.concatenate([half, half[:, ::-1]], axis=1)
            if name == "copier-station":
                return b._fit_piece(b.beside([rack, coffee], 4), 108, 60, 64, drop)
            if name == "planter":
                # (the growth column's glass came pale green: lit warm here, the grow lamp's amber,
                # so the cone it throws has its source in sight; the lettuce stays green)
                col = warm(b._fit_piece(tube, 26, 56, 60, drop), None, {"#E8F5C8": "#FFF2A8", "#D6F5A0": "#E9C46A", "#9BE564": "#E9C46A", "#A8B34A": "#C89440"})
                return np.concatenate([col, col], axis=1)
            # (the module table: the desk's body from its top down, drawn out to the table's width)
            widths = (desk[..., 3] > 0).sum(1)
            top = int(np.argmax(widths >= 0.75 * widths.max()))
            body = b.finish(b.fit(b.crop(desk[max(0, top - 1):]), 124, 42), drop=drop)
            out = np.zeros((52, 124, 4), np.uint8)
            out[52 - body.shape[0]:, :body.shape[1]] = body
            ty = 52 - body.shape[0]
            things = outlined(draw_rows([
                "dddddddddd.....ssss....ssss.......dddddddddd",
                "dcccccccbd.....sLLs....sLLs.......dcccccccbd",
                "dcCCCCCcbd.....sbbs....sbbs.......dcCCCCCcbd",
                "dcccccccbd....yyyyyy..yyyyyy......dcccccccbd",
                "dddddddddd.....ssss....ssss.......dddddddddd",
            ], {"d": "#2B3140", "c": "#12A5B0", "C": "#A8F0FF", "b": "#0C5F6B", "s": "#C4C8CC", "L": "#DCE6EC",
                "y": "#D9A51E"}))
            tx = (124 - things.shape[1]) // 2
            m = things[..., 3] > 0
            region = out[ty - things.shape[0] + 3:ty + 3, tx:tx + things.shape[1]]
            region[m] = things[m]
            return out
        return f

    b.LOOK_PIECE_DROP.update({"orbit": {"desk-b": GREENS}, "strato": {"desk-b": GREENS}})

    b.LOOK_EXTRA.update({
        "strato": {"room/strato/desk-b.png": lambda pics: warm(pics["room/strato/desk-b.png"], (0, 0, 30, 22),
                                                               {"#C8B48E": "#FF9F1C", "#E0CBA3": "#FFC56B", "#937A5D": "#D9621A", "#B88466": "#D9621A",
                                                                "#E0A07A": "#FF9F1C", "#3C9A48": "#937A5D"}),
                   "room/strato/set.png": h["set_from_planter"]("strato"), "room/strato/rug.png": lambda pics: glass_floor(ST)},
        "orbit": {"room/orbit/desk-b.png": lambda pics: warm(pics["room/orbit/desk-b.png"], (0, 0, 30, 20), {"#3C9A48": "#FFC56B"}),
                  **{f"room/orbit/{n}.png": orbit_piece(n) for n in ("workstation", "workstation-back", "copier-station", "planter", "meeting-table")},
                  "room/orbit/set.png": h["set_from_planter"]("orbit"), "room/orbit/rug.png": lambda pics: docking_hatch(OB)},
    })
