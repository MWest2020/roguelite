"""Check images and metadata for Azathoth's room (azathoth.py, azathoth_adds.py), written to a folder given on the
command line.

  azat-check-<base>.png   each sheet, stage 0 beside -c3, on the dark floor, a coloured bar per row; under it the idle
                          frame and every held tell at 1x and 2x, in colour and in greyscale
  azat-check-props.png    the props and the five shots at 6x and at 1x, beside e-diamond and e-ldiamond
  azat-check-room.png     a 480 x 270 mock of the boss room at 1x (the server-room floor): Rack 0, four pipers in the
                          corners with their light pools, two callers, the auto-piper, KPI tiles, a player, some shots;
                          azat-check-room-2x.png the same at 2x
  azat-art.json           (needs azat-boss.json and azat-adds.json in the folder: the two scripts' runs with that path)
                          cell sizes, anchors, move sets, strides, prop and shot sizes (from the drawn files)

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/azathoth_check.py <out dir>

  --cosmic (lore §22, the rack bursts): only these, no json needed:
  cosmic-check-<base>.png the three boss sheets (dozing, burst, migration), stage 0 beside -c3, as above
  cosmic-check-props.png  props/azathoth-mass.png (4 frames on the hall floor, the rack's feet marked), the dancers at
                          6x and 1x, the three burst stills at 2x and 1x
  cosmic-check-hall.png   a 480 x 270 mock of the boss hall in phase 2 (room/queue/hall.png): the mass behind the
                          burst rack, four dancers orbiting, four pipers in the corners with their pools, pink shots, a
                          player; -2x the same at 2x
  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/azathoth_check.py <out dir> --cosmic

  --cosmic2 (the second pass, "not a mainframe": the rack shatters): only these, no json needed:
  cosmic2-check-<base>.png   the three boss sheets, stage 0 beside -c3, as above
  cosmic2-check-props.png    the mass and the drain (4 frames each on the hall floor, the rack's feet marked), the dancers
                             at 6x with their 20 x 18 box, the husk at 2x beside the boss's idle cell (the feet line
                             marked), and at 1x; the burst stills
  cosmic2-check-hall-p2.png  a 480 x 270 mock of the boss hall in phase 2 (the shattered rack, the mass behind it, four
                             dancers orbiting, four pipers, pink shots, a player); -p3 the same in phase 3 (the clamped
                             sheet); -2x each at 2x; cosmic2-check-ending.png the drain's 4 frames round the husk
  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/azathoth_check.py <out dir> --cosmic2
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
THEME = HERE.parents[1] / "themes" / "b_helpdesk"
ANIM = THEME / "anim"
FLOOR, ALT = (27, 31, 46), (34, 38, 56)
BARS = [(120, 200, 255), (120, 230, 140), (255, 232, 84), (255, 120, 90), (230, 230, 240), (154, 107, 255),
        (255, 150, 220), (255, 190, 60), (220, 80, 60), (200, 160, 40), (160, 50, 40), (90, 220, 220), (255, 255, 255),
        (120, 255, 200), (60, 200, 160), (255, 170, 255), (200, 120, 220)]
SHEETS = [("boss-azathoth", (96, 112), 17), ("boss-azathoth-awake", (96, 112), 17), ("boss-azathoth-clamped", (96, 112), 17),
          ("de-piper", (32, 56), 13), ("de-autopiper", (32, 32), 13), ("de-caller", (44, 64), 13)]
TELLS = {"boss": [2, 7, 9, 13, 15], "de-piper": [2], "de-autopiper": [2], "de-caller": [2]}


def panel(sheet, cell, s):
    CW, CH = cell
    im = Image.new("RGBA", (6 + sheet.width, sheet.height), (*FLOOR, 255))
    for r in range(sheet.height // CH):
        for c in range(sheet.width // CW):
            if (r + c) % 2:
                im.paste((*ALT, 255), (6 + c * CW, r * CH, 6 + (c + 1) * CW, (r + 1) * CH))
        im.paste((*BARS[r % len(BARS)], 255), (0, r * CH + 2, 3, (r + 1) * CH - 2))
    im.alpha_composite(sheet, (6, 0))
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def cellim(sheet, cell, r, c):
    CW, CH = cell
    return sheet.crop((c * CW, r * CH, (c + 1) * CW, (r + 1) * CH))


def tell_strip(sheet, cell, rows):
    CW, CH = cell
    cells = [cellim(sheet, cell, 0, 0)] + [cellim(sheet, cell, r, 2) for r in rows]
    W = (CW + 4) * len(cells)
    one = Image.new("RGBA", (W, CH), (*FLOOR, 255))
    for i, c in enumerate(cells):
        one.alpha_composite(c, (i * (CW + 4), 0))
    grey = ImageOps.grayscale(one.convert("RGB")).convert("RGBA")
    out = Image.new("RGBA", (W * 3 + 8, CH * 2 + 4), (*FLOOR, 255))
    out.paste(one, (0, 0)); out.paste(grey, (0, CH + 4))
    big = one.resize((W * 2, CH * 2), Image.NEAREST)
    out.paste(big, (W + 8, 0))
    return out


def sheet_check(base, cell, out_dir, prefix="azat-check-"):
    a = Image.open(ANIM / f"{base}.png").convert("RGBA")
    b = Image.open(ANIM / f"{base}-c3.png").convert("RGBA")
    s = 2 if cell[0] >= 90 else 3
    pa, pb = panel(a, cell, s), panel(b, cell, s)
    rows = TELLS["boss"] if base.startswith("boss") else TELLS[base]
    ts = tell_strip(a, cell, rows)
    ts = ts.resize((ts.width * 2, ts.height * 2), Image.NEAREST) if cell[0] < 60 else ts
    W = pa.width + pb.width + 12
    im = Image.new("RGBA", (max(W, ts.width), pa.height + ts.height + 12), (12, 14, 20, 255))
    im.paste(pa, (0, 0)); im.paste(pb, (pa.width + 12, 0)); im.paste(ts, (0, pa.height + 12))
    im.save(out_dir / f"{prefix}{base}.png")


def props_check(out_dir):
    P = THEME / "props"
    J = THEME / "projectiles"
    items = [P / "kpi-tile.png", P / "power-switch.png", P / "icon-power-button.png", J / "e-note.png", J / "e-packet.png",
             J / "e-bigdiamond.png", J / "e-eqbar.png", J / "e-static.png", J / "e-diamond.png", J / "e-ldiamond.png"]
    ims = [Image.open(p).convert("RGBA") for p in items]
    W = sum(i.width + 4 for i in ims) + 4
    H = max(i.height for i in ims) + 8
    one = Image.new("RGBA", (W, H), (*FLOOR, 255))
    x = 4
    for i in ims:
        one.alpha_composite(i, (x, 4))
        x += i.width + 4
    big = one.resize((W * 6, H * 6), Image.NEAREST)
    out = Image.new("RGBA", (big.width, big.height + H + 8), (12, 14, 20, 255))
    out.paste(big, (0, 0)); out.paste(one, (0, big.height + 4))
    out.save(out_dir / "azat-check-props.png")


def put(room, im, x, y, alpha=1.0):
    """Bottom-centre anchored at (x, y)."""
    if alpha < 1:
        a = np.asarray(im).copy()
        a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        im = Image.fromarray(a)
    room.alpha_composite(im, (int(x - im.width // 2), int(y - im.height)))


def pool(room, x, y, rx, ry, k=0.10, col=(150, 190, 255)):
    a = np.asarray(room).astype(float)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    d = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2
    m = np.clip(1 - d, 0, 1) * k
    a[..., :3] = a[..., :3] * (1 - m[..., None]) + np.array(col) * m[..., None]
    return Image.fromarray(a.astype(np.uint8))


def room_check(out_dir):
    room = Image.open(THEME / "room" / "server" / "base.png").convert("RGBA")
    boss = Image.open(ANIM / "boss-azathoth.png").convert("RGBA")
    piper = Image.open(ANIM / "de-piper.png").convert("RGBA")
    drone = Image.open(ANIM / "de-autopiper.png").convert("RGBA")
    caller = Image.open(ANIM / "de-caller.png").convert("RGBA")
    tile = Image.open(THEME / "props" / "kpi-tile.png").convert("RGBA")
    J = THEME / "projectiles"
    corners = [(44, 104), (436, 104), (44, 252), (436, 252)]
    for (x, y) in corners:
        room = pool(room, x, y - 6, 48, 28, 0.22, (255, 196, 232))
    for (x, y) in corners:
        put(room, cellim(piper, (32, 56), 0, (x // 40) % 4), x, y)
    # the cables from its foot run across the floor (drawn by the game; a hint here)
    put(room, cellim(boss, (96, 112), 0, 1), 244, 160)
    tiles = [(150, 110), (338, 118), (182, 186), (306, 192), (244, 196)]
    for i, (x, y) in enumerate(tiles):
        room.alpha_composite(tile.crop((24 * (i % 4), 0, 24 * (i % 4) + 24, 18)), (x - 12, y - 9))
    put(room, cellim(caller, (44, 64), 1, 2), 130, 238, 1.0)
    put(room, cellim(caller, (44, 64), 1, 4), 358, 160, 1.0)
    put(room, cellim(drone, (32, 32), 1, 2), 262, 214)
    spk = THEME / "characters" / "speler.png"
    if spk.exists():                                  # a player for scale: frame 0 of the walk strip (240 x 61: 6 frames)
        pl = Image.open(spk).convert("RGBA")
        put(room, pl.crop((0, 0, pl.width // 6, pl.height)), 300, 250)
    shots = [("e-note", 70, 120), ("e-note", 412, 228), ("e-packet", 200, 98), ("e-packet", 288, 98), ("e-packet", 172, 140),
             ("e-bigdiamond", 270, 214), ("e-bigdiamond", 254, 224), ("e-eqbar", 120, 160), ("e-static", 330, 214)]
    for n, x, y in shots:
        im = Image.open(J / f"{n}.png").convert("RGBA")
        room.alpha_composite(im, (x - im.width // 2, y - im.height // 2))
    fw = THEME / "room" / "server" / "front-wall.png"
    if fw.exists():
        room.alpha_composite(Image.open(fw).convert("RGBA"))
    room.save(out_dir / "azat-check-room.png")
    room.resize((960, 540), Image.NEAREST).save(out_dir / "azat-check-room-2x.png")


def metadata(out_dir, extra):
    rel = lambda p: str(p.relative_to(THEME))
    boss_aim = extra.get("boss_aim", {})
    meta = {
        "_doc": "Azathoth's room art (art/v017/azathoth.py, azathoth_adds.py). Cells in sheet px, 6 columns, rows as "
                "game/enemy_anim.gd ROWS. aim = from the cell's bottom-centre (tell = held windup frame, strike = attack "
                "frame 1), as anchors.json / enemies.json anim.aim. No aim sheets (skipped). hurtbox/radius: suggestions.",
        "boss_azathoth": {
            "sprite": "characters/boss-azathoth.png", "sprite_variants": {"3": "characters/boss-azathoth-c3.png"},
            "anim": {
                "sheet": "anim/boss-azathoth.png", "cell": [96, 112], "variants": {"3": "anim/boss-azathoth-c3.png"},
                "rows": 17,
                "moves_by_set": {"A": "", "B": "_b", "C": "_c", "D": "_d", "E": "_e"},
                "moves_suggested": {"azat_heard (aimed fan of big diamonds at the last heard spot)": "",
                                    "azat_snore (ring of packets)": "_b", "azat_callers (summon two callers)": "_c",
                                    "azat_whip (cable whip slam along a line, static patch)": "_d",
                                    "azat_closing_ring (ring centred on the last heard spot)": "_e",
                                    "azat_equaliser (gap walls of eq bars; no set of its own: vents = B)": "_b"},
                "tells": {"A": "shot (lemon)", "B": "shot", "C": "soft (orchid)", "D": "body (vermilion)", "E": "shot"},
                "aim": boss_aim,
                "aim_note": "every set's anchor is the eye lamp (where the shots should leave); no aim_sheet",
                "stride": None, "stride_note": "stationary: walk = idle with a hum, no run row (row 12 empty)",
                "phase_sheets": [
                    {"below": 0.7, "sheet": "anim/boss-azathoth-awake.png", "variants": {"3": "anim/boss-azathoth-awake-c3.png"}},
                    {"below": 0.4, "sheet": "anim/boss-azathoth-clamped.png", "variants": {"3": "anim/boss-azathoth-clamped-c3.png"}},
                ],
            },
            "radius_suggested": 30, "hurtbox_suggested": {"radius": 34, "up": 96, "down": 8},
            "footprint_note": "seen three-quarter the cabinet stands left of the cell centre (x 10-71 of 96; the eye lamp at x 44): "
                              "the right of the cell is the whip cable's room. Its turn frame (front) is centred.",
        },
        "de_piper": {
            "sprite": "characters/de-piper.png", "sprite_variants": {"3": "characters/de-piper-c3.png"},
            "anim": {"sheet": "anim/de-piper.png", "cell": [32, 56], "variants": {"3": "anim/de-piper-c3.png"}, "rows": 13,
                     "moves_by_set": {"A": ""}, "moves_suggested": {"piper_note": ""}, "tells": {"A": "shot"},
                     "aim": extra["adds"]["de-piper"]["aim"], "stride": None,
                     "stride_note": "stationary: walk = idle (cone pulsing), no run row"},
            "radius_suggested": 9, "hurtbox_suggested": {"radius": 10, "up": 50, "down": 4},
        },
        "de_autopiper": {
            "sprite": "characters/de-autopiper.png", "sprite_variants": {"3": "characters/de-autopiper-c3.png"},
            "anim": {"sheet": "anim/de-autopiper.png", "cell": [32, 32], "variants": {"3": "anim/de-autopiper-c3.png"}, "rows": 13,
                     "moves_by_set": {"A": ""}, "moves_suggested": {"autopiper_chime": ""}, "tells": {"A": "soft"},
                     "aim": extra["adds"]["de-autopiper"]["aim"], "stride": None,
                     "stride_note": "floats: walk = a 0-2 px bob, no run row; the body hovers ~10 px over the cell floor"},
            "radius_suggested": 8, "hurtbox_suggested": {"radius": 9, "up": 26, "down": 2},
        },
        "de_caller": {
            "sprite": "characters/de-caller.png", "sprite_variants": {"3": "characters/de-caller-c3.png"},
            "anim": {"sheet": "anim/de-caller.png", "cell": [44, 64], "variants": {"3": "anim/de-caller-c3.png"}, "rows": 13,
                     "moves_by_set": {"A": ""}, "moves_suggested": {"caller_lunge": ""}, "tells": {"A": "body"},
                     "aim": extra["adds"]["de-caller"]["aim"],
                     "stride": [extra["adds"]["de-caller"]["stride_measured"]["walk"][0], extra["adds"]["de-caller"]["stride_measured"]["run"][0]],
                     "stride_measured": extra["adds"]["de-caller"]["stride_measured"]},
            "radius_suggested": 14, "hurtbox_suggested": {"radius": 20, "up": 50, "down": 16},
            "note": "translucent: body alpha 0.6, ink 0.9, eyes and the violet receiver opaque-ish; the dropped prop "
                    "(the receiver) in row 11 frame 6",
        },
        "props": {}, "projectiles": {},
    }
    for p in ("kpi-tile.png", "power-switch.png", "icon-power-button.png"):
        im = Image.open(THEME / "props" / p)
        meta["props"][f"props/{p}"] = {"size": list(im.size)}
    meta["props"]["props/kpi-tile.png"].update(frame=[24, 18], frames=4, note="sparkline climbs frame to frame")
    meta["props"]["props/power-switch.png"].update(frame=[32, 28], frames=2, note="frame 0 ON (lit), frame 1 OFF (dark)")
    meta["props"]["props/icon-power-button.png"].update(note="item icon, 16 x 16 like icon-*.png")
    for n in ("e-note", "e-packet", "e-bigdiamond", "e-eqbar", "e-static"):
        im = Image.open(THEME / "projectiles" / f"{n}.png")
        meta["projectiles"][f"projectiles/{n}.png"] = {"size": list(im.size)}
    meta["files"] = sorted(rel(p) for p in list(ANIM.glob("boss-azathoth*.png")) + list(ANIM.glob("de-piper*.png"))
                           + list(ANIM.glob("de-autopiper*.png")) + list(ANIM.glob("de-caller*.png"))
                           + list((THEME / "characters").glob("boss-azathoth*.png")) + list((THEME / "characters").glob("de-piper*.png"))
                           + list((THEME / "characters").glob("de-autopiper*.png")) + list((THEME / "characters").glob("de-caller*.png")))
    sizes = {}
    for f in meta["files"]:
        sizes[f] = list(Image.open(THEME / f).size)
    meta["file_sizes"] = sizes
    (out_dir / "azat-art.json").write_text(json.dumps(meta, indent=1) + "\n")


FOOT = (240, 159)                  # Rack 0's feet in the hall: spawn (480, 270) world -> (240, 141) + 18 (object_layer.gd)
MASS_FOOT = (160, 150)
BURST_FOOT = (70, 119)


def cosmic_props(out_dir):
    P = THEME / "props"
    mass = Image.open(P / "azathoth-mass.png").convert("RGBA")
    dan = Image.open(P / "azathoth-dancers.png").convert("RGBA")
    bur = Image.open(P / "azathoth-burst.png").convert("RGBA")
    hall = Image.open(THEME / "room" / "queue" / "hall.png").convert("RGBA")
    fw = mass.width // 4
    floor_ = hall.crop((80, 60, 80 + fw, 60 + mass.height))
    row = Image.new("RGBA", (fw * 4 + 12, mass.height), (12, 14, 20, 255))
    for f in range(4):
        tile = floor_.copy()
        tile.alpha_composite(mass.crop((f * fw, 0, (f + 1) * fw, mass.height)))
        a = np.asarray(tile).copy()
        x, y = MASS_FOOT
        a[y, x - 4:x + 5] = (255, 240, 90, 255); a[y - 4:y + 5, x] = (255, 240, 90, 255)   # the rack's feet
        row.paste(Image.fromarray(a), (f * (fw + 4), 0))
    big_d = Image.new("RGBA", (dan.width + 8, dan.height + 8), (*FLOOR, 255))
    big_d.alpha_composite(dan, (4, 4))
    big_d = big_d.resize((big_d.width * 6, big_d.height * 6), Image.NEAREST)
    bw = Image.new("RGBA", (bur.width + 8, bur.height + 8), (*FLOOR, 255))
    bw.alpha_composite(bur, (4, 4))
    a = np.asarray(bw).copy()
    for f in range(3):
        x, y = 4 + f * (bur.width // 3) + BURST_FOOT[0], 4 + BURST_FOOT[1]
        a[y, x - 3:x + 4] = (255, 240, 90, 255)
    bw = Image.fromarray(a)
    bw2 = bw.resize((bw.width * 2, bw.height * 2), Image.NEAREST)
    W = max(row.width, bw2.width, big_d.width + bw.width + 12)
    H = row.height + 8 + bw2.height + 8 + max(big_d.height, bw.height)
    out = Image.new("RGBA", (W, H), (12, 14, 20, 255))
    out.paste(row, (0, 0))
    out.paste(bw2, (0, row.height + 8))
    y = row.height + 8 + bw2.height + 8
    out.paste(big_d, (0, y)); out.paste(bw, (big_d.width + 12, y))
    out.save(out_dir / "cosmic-check-props.png")


def cosmic_hall(out_dir):
    import math
    room = Image.open(THEME / "room" / "queue" / "hall.png").convert("RGBA")
    mass = Image.open(THEME / "props" / "azathoth-mass.png").convert("RGBA")
    boss = Image.open(ANIM / "boss-azathoth-awake.png").convert("RGBA")
    piper = Image.open(ANIM / "de-piper.png").convert("RGBA")
    dan = Image.open(THEME / "props" / "azathoth-dancers.png").convert("RGBA")
    J = THEME / "projectiles"
    fw = mass.width // 4
    room.alpha_composite(mass.crop((fw, 0, 2 * fw, mass.height)), (FOOT[0] - MASS_FOOT[0], FOOT[1] - MASS_FOOT[1]))
    spots = [(60, 81), (420, 81), (60, 226), (420, 226)]
    for (x, y) in spots:
        room = pool(room, x, y + 4, 44, 26, 0.16, (255, 231, 168))
    for i, (x, y) in enumerate(spots):
        put(room, cellim(piper, (32, 56), 0, i % 4), x, y + 18)
    put(room, cellim(boss, (96, 112), 0, 1), FOOT[0], FOOT[1])
    cx, cy = FOOT[0], FOOT[1] - 18
    for i, t in enumerate((25, 115, 205, 295)):                 # the tiles' orbit: radius 150 world units = 75 px
        x, y = cx + 75 * math.cos(math.radians(t)), cy + 75 * math.sin(math.radians(t))
        d = dan.crop((26 * i, 0, 26 * (i + 1), 26))
        room.alpha_composite(d, (int(x - 13), int(y - 13)))
    spk = THEME / "characters" / "speler.png"
    if spk.exists():
        pl = Image.open(spk).convert("RGBA")
        put(room, pl.crop((0, 0, pl.width // 6, pl.height)), 330, 250)
    shots = [("e-bigdiamond", 300, 205), ("e-bigdiamond", 286, 214), ("e-bigdiamond", 314, 196), ("e-packet", 150, 70),
             ("e-packet", 170, 52), ("e-packet", 318, 58), ("e-packet", 336, 84), ("e-eqbar", 120, 120), ("e-eqbar", 360, 120),
             ("e-static", 200, 40), ("e-note", 90, 96), ("e-note", 392, 214), ("e-bigdiamond", 236, 30), ("e-packet", 108, 150),
             ("e-static", 372, 160)]
    for n, x, y in shots:
        im = Image.open(J / f"{n}.png").convert("RGBA")
        room.alpha_composite(im, (x - im.width // 2, y - im.height // 2))
    fw_ = THEME / "room" / "queue" / "front-wall.png"
    if fw_.exists():
        room.alpha_composite(Image.open(fw_).convert("RGBA"))
    room.save(out_dir / "cosmic-check-hall.png")
    room.resize((960, 540), Image.NEAREST).save(out_dir / "cosmic-check-hall-2x.png")


def cosmic(out_dir):
    for base, cell, _n in SHEETS[:3]:
        sheet_check(base, cell, out_dir, prefix="cosmic-check-")
    cosmic_props(out_dir)
    cosmic_hall(out_dir)


def floor_row(frames_im, n, hall, mark=True, husk=None):
    fw = frames_im.width // n
    floor_ = hall.crop((80, 60, 80 + fw, 60 + frames_im.height))
    row = Image.new("RGBA", (fw * n + 4 * (n - 1), frames_im.height), (12, 14, 20, 255))
    for f in range(n):
        tile = floor_.copy()
        tile.alpha_composite(frames_im.crop((f * fw, 0, (f + 1) * fw, frames_im.height)))
        if husk is not None:
            put(tile, husk, MASS_FOOT[0], MASS_FOOT[1] + 2)
        a = np.asarray(tile).copy()
        if mark:
            x, y = MASS_FOOT
            a[y, x - 4:x + 5] = (255, 240, 90, 255); a[y - 4:y + 5, x] = (255, 240, 90, 255)
        row.paste(Image.fromarray(a), (f * (fw + 4), 0))
    return row


def cosmic2_props(out_dir):
    P = THEME / "props"
    hall = Image.open(THEME / "room" / "queue" / "hall.png").convert("RGBA")
    mass = Image.open(P / "azathoth-mass.png").convert("RGBA")
    drain = Image.open(P / "azathoth-drain.png").convert("RGBA")
    dan = Image.open(P / "azathoth-dancers.png").convert("RGBA")
    husk = Image.open(P / "azathoth-husk.png").convert("RGBA")
    bur = Image.open(P / "azathoth-burst.png").convert("RGBA")
    idle = cellim(Image.open(ANIM / "boss-azathoth.png").convert("RGBA"), (96, 112), 0, 0)
    r1, r2 = floor_row(mass, 4, hall), floor_row(drain, 4, hall)
    bd = Image.new("RGBA", (dan.width + 8 + 12, dan.height + 8), (*FLOOR, 255))
    for f in range(4):                                          # each frame with its 20 x 18 box (cyan dots)
        bd.alpha_composite(dan.crop((26 * f, 0, 26 * (f + 1), 26)), (4 + f * 30, 4))
    bd = bd.resize((bd.width * 6, bd.height * 6), Image.NEAREST)
    a = np.asarray(bd).copy()
    for f in range(4):
        x0, y0, x1, y1 = (4 + f * 30 + 3) * 6, (4 + 4) * 6, (4 + f * 30 + 23) * 6 - 1, (4 + 22) * 6 - 1
        a[y0, x0:x1:3] = (90, 220, 220, 255); a[y1, x0:x1:3] = (90, 220, 220, 255)
        a[y0:y1:3, x0] = (90, 220, 220, 255); a[y0:y1:3, x1] = (90, 220, 220, 255)
    bd = Image.fromarray(a)
    hk = Image.new("RGBA", (96 * 2 + 12, 112), (*FLOOR, 255))
    hk.alpha_composite(idle, (0, 0)); hk.alpha_composite(husk, (96 + 12, 0))
    a = np.asarray(hk).copy()
    a[110, :] = np.where(a[110, :, 3:4] > 0, a[110, :], (255, 240, 90, 255))   # the feet line (cell row 110)
    hk = Image.fromarray(a)
    hk2 = hk.resize((hk.width * 2, hk.height * 2), Image.NEAREST)
    bw = Image.new("RGBA", (bur.width + 8, bur.height + 8), (*FLOOR, 255))
    bw.alpha_composite(bur, (4, 4))
    W = max(r1.width, bd.width + hk2.width + hk.width + 24, bw.width)
    H = r1.height + r2.height + 16 + max(bd.height, hk2.height) + 8 + bw.height
    out = Image.new("RGBA", (W, H), (12, 14, 20, 255))
    out.paste(r1, (0, 0)); out.paste(r2, (0, r1.height + 8))
    y = r1.height + r2.height + 16
    out.paste(bd, (0, y)); out.paste(hk2, (bd.width + 12, y)); out.paste(hk, (bd.width + hk2.width + 24, y))
    out.paste(bw, (0, y + max(bd.height, hk2.height) + 8))
    out.save(out_dir / "cosmic2-check-props.png")
    ending = floor_row(drain, 4, hall, mark=False, husk=husk)
    ending.save(out_dir / "cosmic2-check-ending.png")


def cosmic2_hall(out_dir, phase):
    import math
    room = Image.open(THEME / "room" / "queue" / "hall.png").convert("RGBA")
    mass = Image.open(THEME / "props" / "azathoth-mass.png").convert("RGBA")
    boss = Image.open(ANIM / ("boss-azathoth-awake.png" if phase == 2 else "boss-azathoth-clamped.png")).convert("RGBA")
    piper = Image.open(ANIM / "de-piper.png").convert("RGBA")
    dan = Image.open(THEME / "props" / "azathoth-dancers.png").convert("RGBA")
    J = THEME / "projectiles"
    fw = mass.width // 4
    f = 1 if phase == 2 else 2
    room.alpha_composite(mass.crop((f * fw, 0, (f + 1) * fw, mass.height)), (FOOT[0] - MASS_FOOT[0], FOOT[1] - MASS_FOOT[1]))
    spots = [(60, 81), (420, 81), (60, 226), (420, 226)]
    for (x, y) in spots:
        room = pool(room, x, y + 4, 44, 26, 0.16, (255, 231, 168))
    for i, (x, y) in enumerate(spots):
        put(room, cellim(piper, (32, 56), 0, i % 4), x, y + 18)
    put(room, cellim(boss, (96, 112), 0, f), FOOT[0], FOOT[1])
    cx, cy = FOOT[0], FOOT[1] - 18
    for i, t in enumerate((25, 115, 205, 295)):                 # the tiles' orbit: radius 150 world units = 75 px
        t += 30 * (phase - 2)
        x, y = cx + 75 * math.cos(math.radians(t)), cy + 75 * math.sin(math.radians(t))
        d = dan.crop((26 * ((i + phase) % 4), 0, 26 * ((i + phase) % 4 + 1), 26))
        room.alpha_composite(d, (int(x - 13), int(y - 13)))
    spk = THEME / "characters" / "speler.png"
    if spk.exists():
        pl = Image.open(spk).convert("RGBA")
        put(room, pl.crop((0, 0, pl.width // 6, pl.height)), 330, 250)
    shots = [("e-bigdiamond", 300, 205), ("e-bigdiamond", 286, 214), ("e-bigdiamond", 314, 196), ("e-packet", 150, 70),
             ("e-packet", 170, 52), ("e-packet", 318, 58), ("e-packet", 336, 84), ("e-eqbar", 120, 120), ("e-eqbar", 360, 120),
             ("e-static", 200, 40), ("e-note", 90, 96), ("e-note", 392, 214), ("e-bigdiamond", 236, 30), ("e-packet", 108, 150),
             ("e-static", 372, 160), ("e-packet", 210, 110), ("e-packet", 268, 96), ("e-bigdiamond", 190, 150)]
    if phase == 3:
        shots += [("e-packet", 226, 70), ("e-packet", 254, 132), ("e-static", 160, 118), ("e-note", 296, 150)]
    for n, x, y in shots:
        im = Image.open(J / f"{n}.png").convert("RGBA")
        room.alpha_composite(im, (x - im.width // 2, y - im.height // 2))
    fw_ = THEME / "room" / "queue" / "front-wall.png"
    if fw_.exists():
        room.alpha_composite(Image.open(fw_).convert("RGBA"))
    room.save(out_dir / f"cosmic2-check-hall-p{phase}.png")
    room.resize((960, 540), Image.NEAREST).save(out_dir / f"cosmic2-check-hall-p{phase}-2x.png")


def cosmic2(out_dir):
    for base, cell, _n in SHEETS[:3]:
        sheet_check(base, cell, out_dir, prefix="cosmic2-check-")
    cosmic2_props(out_dir)
    cosmic2_hall(out_dir, 2)
    cosmic2_hall(out_dir, 3)


def main():
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    if "--cosmic2" in sys.argv:
        cosmic2(out_dir)
        return
    if "--cosmic" in sys.argv:
        cosmic(out_dir)
        return
    for base, cell, _n in SHEETS:
        sheet_check(base, cell, out_dir)
    props_check(out_dir)
    room_check(out_dir)
    boss = json.loads((out_dir / "azat-boss.json").read_text())
    adds = json.loads((out_dir / "azat-adds.json").read_text())
    metadata(out_dir, dict(boss_aim=boss["boss-azathoth"]["aim"], adds=adds))


if __name__ == "__main__":
    main()
