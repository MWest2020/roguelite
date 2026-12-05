"""Redraw the computer mouse projectile (v2) and audit/check all player projectiles and pickups.

Reads original sprites and room bases from /home/agent/roguelite/themes/b_helpdesk (read-only).
Writes redrawn sprites and review sheets to ./out/:
  - out/mouse.png        (21x16, redrawn top-down computer mouse with front-curled cable stub)
  - out/trail-cable.png  (1x1 transparent — no tail behind the mouse)
  - out/eraser.png       (16x10, redrawn stepped whiteboard eraser)
  - out/check.png        (1x & 3x on 4 floor backgrounds + enemy shots + greyscale copy)
  - out/mouse-zoom.png   (6x zoom of old, v1, and v2 mouse, at 0, 45, and 90 degrees)

Run with: /home/agent/wordsworth/.venv/bin/python build.py
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WORK = Path(__file__).resolve().parent
OUT = WORK / "out"
# v0.4: drawn by agy (Antigravity CLI, Gemini, Mark's Ultra sign-in) on 2026-12-05 as code from
# brief.md plus one review round (the first mouse read as a battery); the coding session changed
# only this path. Writes art/projectiles-v04/out/; mouse.png and eraser.png go to
# themes/b_helpdesk/projectiles/ (the mouse's cable trail is gone: the item has trail null).
ROGUELITE = Path(__file__).resolve().parent.parent.parent / "themes" / "b_helpdesk"

# Core style-guide palette tokens (never use enemy magenta #FF2E88 or player orange #FF9F1C)
INK = (0x14, 0x12, 0x1C)         # #14121C 1-px outline
NIGHT = (0x1E, 0x22, 0x30)       # #1E2230 UI dark
PAPER = (0xF4, 0xF1, 0xE8)       # #F4F1E8 off-white paper/felt
RIM = (0xA8, 0xF0, 0xFF)         # #A8F0FF signal `player-shot` light rim
SPACE_NAVY = (0x0E, 0x14, 0x30)  # #0E1430 deep-space floor background

FORBIDDEN_RGB = {
    (0xFF, 0x2E, 0x88),  # enemy-shot magenta
    (0xFF, 0x9F, 0x1C),  # player orange
}

# Mouse palette (2-3 crisp shades per surface, cool office grey/slate, light from top-left)
BTN_HI = (244, 246, 250)         # bright top-left highlight on buttons
BTN_LT = (216, 222, 232)         # top button light grey
BTN_MID = (188, 196, 210)        # bottom button mid-light grey
BTN_SH = (146, 155, 172)         # button bottom shadow

PALM_HI = (156, 165, 182)        # palm top-left bevel highlight
PALM_MID = (112, 121, 140)       # darker palm body (clear contrast against buttons)
PALM_SH = (76, 84, 104)          # palm bottom-right shadow

WHEEL_DK = (48, 54, 72)          # dark rubber scroll wheel pill
WHEEL_HI = (212, 220, 234)       # crisp 1-px light highlight on scroll wheel

# Whiteboard eraser palette (same family as original: grey-blue handle, dusty felt + faded smudges)
ER_H_HI = (0xA8, 0xC2, 0xD8)     # grey-blue plastic handle top-left highlight
ER_H_MID = (0x62, 0x7E, 0x9C)    # grey-blue plastic handle mid
ER_H_SH = (0x3D, 0x52, 0x6B)     # grey-blue plastic handle shadow
ER_F_HI = PAPER                  # dusty off-white felt highlight
ER_F_MID = (0xD8, 0xD2, 0xC4)    # dusty felt mid
ER_F_SH = (0xB4, 0xAE, 0x9E)     # dusty felt bottom shadow
ER_SM_B = (0x62, 0x94, 0xC4)     # faded blue marker smudge
ER_SM_R = (0xC6, 0x6A, 0x76)     # faded red marker smudge


def canvas(w: int, h: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def with_rim(im: Image.Image) -> Image.Image:
    """Add the 1-game-pixel `player-shot` light rim (#A8F0FF) around opaque pixels."""
    w, h = im.size
    a = im.getchannel("A").point(lambda v: 255 if v > 0 else 0)
    big = Image.new("L", (w + 2, h + 2), 0)
    big.paste(a, (1, 1))
    ring = big.filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", out.size, RIM + (255,)), (0, 0), ring)
    out.paste(im, (1, 1), a)
    return out


def draw_grid(rows: list[str], cmap: dict[str, tuple[int, int, int]]) -> Image.Image:
    h = len(rows)
    w = len(rows[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        assert len(row) == w, f"Row {y} length mismatch: {len(row)} != {w}"
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), cmap[ch] + (255,))
    return im


def build_mouse_v1() -> Image.Image:
    """First-iteration mouse (kept only for the old / v1 / v2 comparison sheet)."""
    cmap = {
        "I": INK,
        "H": BTN_HI,
        "L": BTN_LT,
        "M": BTN_MID,
        "S": BTN_SH,
        "p": PALM_HI,
        "P": PALM_MID,
        "d": PALM_SH,
        "w": WHEEL_DK,
        "W": WHEEL_HI,
    }
    grid = [
        "..IIIIIIIIIIIII.",
        ".IpppppIHHHHHLLI",
        "IpPPPPPILLLLLLLI",
        "IpPPPPPILLwwwLLI",
        "IPPPPPPIIwWwIIII",
        "IPPPPPPIMMwwwMMI",
        "IdPPPPPIMMMMMMMI",
        ".IddddddISSSSSSI",
        "..IIIIIIIIIIIII.",
    ]
    return with_rim(draw_grid(grid, cmap))


def build_mouse() -> Image.Image:
    """Unmistakable top-down computer mouse pointing right (v2: 21x16 with rim).

    - Wide rounded ergonomic silhouette (16x11 ink body; full semicircle front on the right,
      gently rounded back on the left).
    - Two clearly lighter buttons across the front third, split by a 1-px ink seam along the
      long axis ending at a short ink button-edge line (stopping shy of the outer shell), with
      a dark scroll wheel pill and crisp 1-px highlight sitting in the seam.
    - Short 2-px-thick cable stub leaving from the front centre and immediately curling up and
      back over the top edge like a small open hook ending in a tiny plug, drawn inside
      mouse.png so it rotates with the projectile (never a tail behind the mouse).
    - Preserves the 1-px #14121C ink outline, existing cool-slate palette, and with_rim().
    """
    cmap = {
        "I": INK,
        "H": BTN_HI,
        "L": BTN_LT,
        "M": BTN_MID,
        "S": BTN_SH,
        "p": PALM_HI,
        "P": PALM_MID,
        "d": PALM_SH,
        "w": WHEEL_DK,
        "W": WHEEL_HI,
        "c": PALM_HI,   # 2-px cable highlight (contrasts cleanly against #A8F0FF rim)
        "k": PALM_SH,   # tiny plug housing shade
        "T": BTN_HI,    # tiny plug bright metal tip
    }
    # 19x14 ink-outlined sprite (16x11 mouse body + short front-curled cable hook & tiny plug)
    # -> 21x16 after with_rim()
    grid = [
        "...........TIIcc...",  # y=0  tiny plug (bright tip + dark housing) + cable hook top
        "............kIIcI..",  # y=1  plug housing + cable curving down-right (open mouth left)
        "...............cI..",  # y=2  open gap above mouse top edge
        "...IIIIIIII.....cI.",  # y=3  mouse top ink outline (x=3..10) + cable curve
        "..IppppppHHII....cI",  # y=4  gently rounded back | top button highlight + semicircle arc
        ".IppPPPPPILHLI...cI",  # y=5  palm curved top-left highlight | short button-edge seam | top btn
        "IpPPPPPPPIHLLLI..cI",  # y=6  palm body | top button bright fill | semicircle front
        "IpPPPPPPPIHwwwLI.cI",  # y=7  palm body | top button + upper edge of dark scroll wheel pill
        "IPPPPPPPPIIwWwIIcI.",  # y=8  CENTER: 1-px ink seam + scroll wheel 1-px highlight + cable exit
        "IPPPPPPPPILwwwMI...",  # y=9  palm body | bottom button + lower edge of dark scroll wheel pill
        "IdPPPPPPPILMMMI....",  # y=10 palm shadow | bottom button fill | semicircle front
        ".IddPPPPPILMMI.....",  # y=11 palm curved bottom shadow | short button-edge seam | bottom btn
        "..IddddddSSII......",  # y=12 palm bottom shade | bottom button shade + semicircle arc
        "...IIIIIIII........",  # y=13 mouse bottom ink outline (x=3..10)
    ]
    return with_rim(draw_grid(grid, cmap))


def build_trail_cable() -> Image.Image:
    """No cable trail (empty 1x1 transparent RGBA).

    Removing the cable trail completely eliminates any tail/sperm-cell silhouette, avoids visual
    clutter in dense homing-mouse volleys, and avoids the Godot engine's -7 px trail placement
    offset (main.gd) burying most of a <=12 px trail under the 18 px mouse body.
    """
    return Image.new("RGBA", (1, 1), (0, 0, 0, 0))


def build_eraser() -> Image.Image:
    """Dirty whiteboard eraser seen from the side, pointing right (16x10 with rim).

    Stepped rectangular grey-blue plastic grip handle on top, dark backing seam, and a thick
    square-ended dusty off-white felt pad below with faded blue and red marker smudges,
    framed by a 1-px ink outline inside the #A8F0FF player-shot rim so it reads crisply at 1x.
    """
    cmap = {
        "I": INK,
        "H": ER_H_HI,
        "M": ER_H_MID,
        "s": ER_H_SH,
        "W": ER_F_HI,
        "F": ER_F_MID,
        "S": ER_F_SH,
        "b": ER_SM_B,
        "r": ER_SM_R,
    }
    # 14x8 ink-outlined body -> 16x10 after with_rim() (+2 px over original 14x8)
    grid = [
        "..IIIIIIIIII..",  # y=0 stepped grip handle top ink
        ".IHHHHHHHHMsI.",  # y=1 grey-blue plastic grip handle highlight
        ".IHMMMMMMMMsI.",  # y=2 grey-blue plastic grip handle body
        "IIIIIIIIIIIIII",  # y=3 crisp dark backing plate
        "IWWWbbWWFFrrWI",  # y=4 thick dusty white felt pad with faded blue & red smudges
        "IWFbbFFWFFrrFI",  # y=5 felt mid + marker residue
        "ISSSbSSSSSSrSI",  # y=6 dusty felt bottom shadow
        "IIIIIIIIIIIIII",  # y=7 bottom ink outline
    ]
    return with_rim(draw_grid(grid, cmap))


def verify_sprite(name: str, im: Image.Image) -> None:
    """Ensure crisp RGBA pixel art: no semi-transparency, no forbidden signal colours."""
    assert im.mode == "RGBA", f"{name}: expected RGBA, got {im.mode}"
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            assert a in (0, 255), f"{name}: anti-aliased/semi-transparent pixel at ({x},{y}) alpha={a}"
            if a == 255:
                assert (r, g, b) not in FORBIDDEN_RGB, f"{name}: forbidden colour {(r,g,b)} at ({x},{y})"


# ---------------------------------------------------------------- engine-accurate rotation & composition

def pad_even(src: Image.Image) -> Image.Image:
    """Match Godot SpriteAtlas.pad_even: pad odd dimensions with a transparent column/row."""
    w, h = src.size
    if w % 2 == 0 and h % 2 == 0:
        return src
    out = Image.new("RGBA", (w + w % 2, h + h % 2), (0, 0, 0, 0))
    out.paste(src, (w % 2, 0))
    return out


def engine_rotate(src: Image.Image, deg: float) -> Image.Image:
    """Match Godot SpriteAtlas._draw_rotated (3x3 supersampled nearest-neighbour majority vote)."""
    img = pad_even(src)
    w, h = img.size
    s = int(math.ceil(math.sqrt(w * w + h * h))) + 2
    s += s % 2
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    angle = math.radians(deg)
    c = math.cos(-angle)
    sn = math.sin(-angle)
    half = s / 2.0
    super_n = 3
    px_src = img.load()
    px_out = out.load()
    for y in range(s):
        for x in range(s):
            counts: dict[tuple[int, int, int, int], int] = {}
            best = (0, 0, 0, 0)
            best_n = 0
            opaque = 0
            for sy in range(super_n):
                for sx in range(super_n):
                    px = x + (sx + 0.5) / super_n - half
                    py = y + (sy + 0.5) / super_n - half
                    u = px * c - py * sn + w / 2.0
                    v = px * sn + py * c + h / 2.0
                    if u < 0.0 or v < 0.0 or u >= w or v >= h:
                        continue
                    col = px_src[int(u), int(v)]
                    if col[3] < 128:
                        continue
                    opaque += 1
                    n = counts.get(col, 0) + 1
                    counts[col] = n
                    if n > best_n:
                        best_n = n
                        best = col
            if opaque * 2 > super_n * super_n:
                px_out[x, y] = best
    bb = out.getbbox()
    return out.crop(bb) if bb else out


def compose_mouse_with_trail(mouse_im: Image.Image, trail_im: Image.Image) -> Image.Image:
    """Compose mouse + trail using the engine's actual placement (trail centered 7 px behind mouse)."""
    if trail_im.getbbox() is None:
        return mouse_im.copy()
    mw, mh = mouse_im.size
    tw, th = trail_im.size
    x0 = min(-mw // 2, -7 - tw // 2)
    x1 = max(mw - mw // 2, -7 + tw - tw // 2)
    h = max(mh, th)
    out = Image.new("RGBA", (x1 - x0, h), (0, 0, 0, 0))
    out.alpha_composite(trail_im, (-7 - tw // 2 - x0, (h - th) // 2))
    out.alpha_composite(mouse_im, (-mw // 2 - x0, (h - mh) // 2))
    return out


def fade(im: Image.Image, alpha: int = 191) -> Image.Image:
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: v * alpha // 255)))


def load_orig(rel: str) -> Image.Image:
    return Image.open(ROGUELITE / rel).convert("RGBA")


def load_font(size: int = 8) -> ImageFont.ImageFont:
    fp = ROGUELITE / "fonts" / "Silkscreen-Regular.ttf"
    if fp.exists():
        return ImageFont.truetype(str(fp), size)
    return ImageFont.load_default()


# ---------------------------------------------------------------- review sheets

def build_mouse_zoom(old_mouse: Image.Image, old_trail: Image.Image,
                     v1_mouse: Image.Image, v2_mouse: Image.Image,
                     new_trail: Image.Image) -> Image.Image:
    """6x zoom comparison of old, v1, and v2 mouse at 0, 45, and 90 degrees, plus 1x on floors."""
    old_combo = compose_mouse_with_trail(old_mouse, old_trail)
    v1_combo = compose_mouse_with_trail(v1_mouse, new_trail)
    v2_combo = compose_mouse_with_trail(v2_mouse, new_trail)

    bg_office = load_orig("room/base.png").crop((160, 120, 268, 182)).convert("RGB")
    bg_space = Image.new("RGB", (108, 62), SPACE_NAVY)

    scale = 6
    font = load_font(8)
    cols = [
        ("1X OFFICE & SPACE", 120),
        ("6X  0 DEG", 160),
        ("6X  45 DEG (ENGINE)", 168),
        ("6X  90 DEG (ENGINE)", 164),
    ]
    label_w = 142
    row_h = 152
    hdr_h = 34
    rows_data = [
        ("OLD MOUSE + TRAIL", "14x9 + 16x9 wavy", (229, 72, 77), old_combo),
        ("V1 MOUSE (NO CABLE)", "18x11 + 1x1 empty", (245, 194, 86), v1_combo),
        ("V2 MOUSE (HOOK STUB)", "21x16 + 1x1 empty", (155, 229, 100), v2_combo),
    ]
    W = label_w + sum(w for _, w in cols) + 16
    H = hdr_h + len(rows_data) * row_h + 12

    sheet = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(sheet)
    d.fontmode = "1"
    d.text((8, 6), "MOUSE COMPARISON: OLD VS V1 VS V2 (1X FLOORS + 6X ENGINE ROTATION)", fill=PAPER, font=font)

    cx = label_w
    for title, cw in cols:
        d.text((cx + 4, 20), title, fill=RIM, font=font)
        cx += cw

    for ri, (title, sub, accent, combo) in enumerate(rows_data):
        y = hdr_h + ri * row_h
        d.rectangle([4, y, W - 5, y + row_h - 6], fill=(32, 37, 52))
        d.text((10, y + 18), title, fill=accent, font=font)
        d.text((10, y + 34), sub, fill=(180, 188, 204), font=font)
        d.text((10, y + 54), f"combo: {combo.size[0]}x{combo.size[1]}", fill=(150, 160, 180), font=font)

        # Column 0: 1x on office (100%, 75%, 45 deg, 90 deg) and space
        x = label_w
        r45_1x = engine_rotate(combo, 45)
        r90_1x = engine_rotate(combo, 90)
        for bi, bg in enumerate((bg_office, bg_space)):
            patch_1x = bg.crop((0, 0, 108, 62)).convert("RGBA")
            patch_1x.alpha_composite(combo, (8, 16 - combo.size[1] // 2))
            patch_1x.alpha_composite(fade(combo, 191), (8, 44 - combo.size[1] // 2))
            patch_1x.alpha_composite(r45_1x, (44, (62 - r45_1x.size[1]) // 2))
            patch_1x.alpha_composite(r90_1x, (78, (62 - r90_1x.size[1]) // 2))
            sheet.paste(patch_1x.convert("RGB"), (x + 4, y + 8 + bi * 68))
        x += cols[0][1]

        # Columns 1-3: 6x zoomed at 0, 45, 90 degrees
        for ci, deg in enumerate((0, 45, 90), start=1):
            cw = cols[ci][1]
            spr = combo if deg == 0 else engine_rotate(combo, deg)
            big = spr.resize((spr.size[0] * scale, spr.size[1] * scale), Image.Resampling.NEAREST)
            patch = Image.new("RGBA", (cw - 8, row_h - 14), (24, 29, 44, 255))
            px_x = (patch.size[0] - big.size[0]) // 2
            px_y = (patch.size[1] - big.size[1]) // 2
            patch.alpha_composite(big, (max(0, px_x), max(0, px_y)))
            sheet.paste(patch.convert("RGB"), (x + 4, y + 4))
            x += cw

    return sheet


def build_check_sheet(new_mouse: Image.Image, new_trail: Image.Image, new_eraser: Image.Image) -> Image.Image:
    """Build out/check.png: every player projectile & pickup at 1x and 3x on 4 floor backgrounds,
    next to enemy shots (e-circle, e-diamond, e-ticket) at 1x, plus a greyscale copy of the sheet."""
    col_w = 168
    row_h = 54
    bgs = [
        ("office", load_orig("room/base.png").crop((156, 120, 156 + col_w, 120 + row_h)).convert("RGB")),
        ("server", load_orig("room/server/base.png").crop((156, 120, 156 + col_w, 120 + row_h)).convert("RGB")),
        ("cloud", load_orig("room/cloud/base.png").crop((156, 120, 156 + col_w, 120 + row_h)).convert("RGB")),
        ("space #0E1430", Image.new("RGB", (col_w, row_h), SPACE_NAVY)),
    ]

    enemies = [
        load_orig("projectiles/e-circle.png"),
        load_orig("projectiles/e-diamond.png"),
        load_orig("projectiles/e-ticket.png"),
    ]

    entries = [
        ("mouse", new_mouse, True, "REDRAWN"),
        ("trail-cable", new_trail, True, "EMPTY 1X1"),
        ("default", load_orig("projectiles/default.png"), True, "KEPT"),
        ("keyboard", load_orig("projectiles/keyboard.png"), True, "KEPT"),
        ("phone", load_orig("projectiles/phone.png"), True, "KEPT"),
        ("pencil", load_orig("projectiles/pencil.png"), True, "KEPT"),
        ("eraser", new_eraser, True, "REDRAWN"),
        ("beam", load_orig("projectiles/beam.png"), True, "KEPT"),
        ("uptime", load_orig("props/uptime.png"), False, "KEPT"),
        ("firewall", load_orig("props/firewall.png"), False, "KEPT"),
        ("card", load_orig("props/card.png"), False, "KEPT"),
    ]

    font = load_font(8)
    label_w = 114
    col_gap = 4
    row_gap = 4
    hdr_h = 30

    W = label_w + len(bgs) * (col_w + col_gap) + 8
    H = hdr_h + len(entries) * (row_h + row_gap) + 8

    sheet = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(sheet)
    d.fontmode = "1"
    d.text((8, 6), "SPRITE READABILITY CHECK: 1X (100% / 75%) | 3X | ENEMY SHOTS (1X)", fill=PAPER, font=font)
    for ci, (bname, _) in enumerate(bgs):
        x = label_w + ci * (col_w + col_gap)
        d.text((x + 4, 18), bname.upper(), fill=RIM, font=font)

    for ri, (name, im, is_proj, status) in enumerate(entries):
        y = hdr_h + ri * (row_h + row_gap)
        d.rectangle([4, y, label_w - 4, y + row_h - 1], fill=NIGHT)
        d.text((8, y + 8), name, fill=PAPER, font=font)
        d.text((8, y + 22), f"{im.size[0]}x{im.size[1]}", fill=(168, 176, 194), font=font)
        st_col = (155, 229, 100) if status != "KEPT" else (140, 154, 178)
        d.text((8, y + 36), status, fill=st_col, font=font)

        im3 = im.resize((im.size[0] * 3, im.size[1] * 3), Image.Resampling.NEAREST)
        im75 = fade(im, 191) if is_proj else im

        for ci, (_, bg) in enumerate(bgs):
            x = label_w + ci * (col_w + col_gap)
            cell = bg.copy().convert("RGBA")
            if is_proj:
                cell.alpha_composite(im, (6, 14 - im.size[1] // 2))
                cell.alpha_composite(im75, (6, 38 - im.size[1] // 2))
            else:
                cell.alpha_composite(im, (10, (row_h - im.size[1]) // 2))

            cx = 40 + (98 - im3.size[0]) // 2
            cy = (row_h - im3.size[1]) // 2
            cell.alpha_composite(im3, (max(36, cx), max(0, cy)))

            ey = 4
            for es in enemies:
                cell.alpha_composite(es, (col_w - 18, ey))
                ey += es.size[1] + 4

            sheet.paste(cell.convert("RGB"), (x, y))

    # Append greyscale copy of the entire sheet on the right
    gray = sheet.convert("L").convert("RGB")
    both = Image.new("RGB", (W * 2 + 8, H), INK)
    both.paste(sheet, (0, 0))
    both.paste(gray, (W + 8, 0))
    return both


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    new_mouse = build_mouse()
    new_trail = build_trail_cable()
    new_eraser = build_eraser()

    verify_sprite("mouse.png", new_mouse)
    verify_sprite("trail-cable.png", new_trail)
    verify_sprite("eraser.png", new_eraser)

    new_mouse.save(OUT / "mouse.png", optimize=True)
    new_trail.save(OUT / "trail-cable.png", optimize=True)
    new_eraser.save(OUT / "eraser.png", optimize=True)

    old_mouse = load_orig("projectiles/mouse.png")
    old_trail = load_orig("projectiles/trail-cable.png")
    v1_mouse = build_mouse_v1()

    zoom = build_mouse_zoom(old_mouse, old_trail, v1_mouse, new_mouse, new_trail)
    zoom.save(OUT / "mouse-zoom.png", optimize=True)

    check = build_check_sheet(new_mouse, new_trail, new_eraser)
    check.save(OUT / "check.png", optimize=True)

    for p in sorted(OUT.iterdir()):
        im = Image.open(p)
        print(f"wrote {p.relative_to(WORK)}: {im.size[0]}x{im.size[1]} {im.mode} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
