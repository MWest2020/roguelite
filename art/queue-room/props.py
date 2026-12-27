#!/usr/bin/env python3
"""Queue architecture for floor 16, the Hold Queue: the props that make the vinyl-floored room read
as a call-centre waiting room past the portal, not a generic office. Drawn straight in the room kit's
style (dark ink outline, flat muted fills, one highlight and one shade per material), at screen
scale like room/workstation.png: half of world units, bottom centre on the foot point.

  - room/queue-belt.png (124 x 22): a retractable-belt queue barrier seen from the 3/4 top-down
    view: three chrome stanchions (left end, centre, right end) on round weighted bases, a dark
    blue belt with a lighter top edge between their heads, sagging 1 px in the middle of each
    span. It covers a 248 world-unit wide obstacle; the foot (bottom centre, 62, 22) is the
    bottom of the centre post's base, 16 px under the belt's bottom edge.
  - room/queue-chairs.png (84 x 30): four joined plastic waiting-room chairs on one metal beam,
    from the front-top: faded teal shells (one replaced in faded orange), armrests between them,
    a T-leg at each end.
  - room/queue-dispenser.png (18 x 34): a take-a-number ticket dispenser on a chrome pole with a
    round base: a red housing, a paper ticket hanging from its slot (no digits).
  - props/now-serving.png (104 x 31): a wall display in props/queue-sign.png's frame and chains,
    with two blank dark LCD panels stacked; the game writes their text. Panel clear areas (x, y,
    w, h): top (4, 6, 96, 10), bottom (4, 19, 96, 10), one flat colour each.
  - room/queue-counter.png (72 x 34): the service window at the head of the queue, seen 3/4 from
    the front: a beige desk front in three panels over a dark plinth, its top seen from above with a
    stack of forms and a small brass bell, a two-pane glass window in an aluminium frame standing on
    the top's back edge with a narrow dark slot at its foot, and an unlit round "next" lamp (a red
    lens, no text) on the frame. Foot: bottom centre (36, 34), the bottom of the plinth.
No letters or digits anywhere; nothing rotated. The belt was checked against the light vinyl floor
and kept as it is: the dark blue belt reads more strongly on it than on the carpet.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/props.py [check dir]

With a check dir it writes arch-check-belt.png, arch-check-chairs.png, arch-check-dispenser.png,
arch-check-now-serving.png, arch-check-counter.png (each 4x, on the queue floor and on grey; the
now-serving copy marks the two panel rectangles, the belt and counter copies their foot point),
arch-check-room.png (a queue room at 2x: two belt lanes, two chair rows, the dispenser, the board on
the back wall, the doors, the front wall and a few characters) and floor-check-mock.png,
floor-check-mock-base2.png (base and base-2 at 2x: a switchback of three belt rows on the left
leading up to the counter, chairs on the right, enemies, pink 8 px dots and real enemy shots).

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code; no image model, no reference images.
No random draws: a second run gives the same bytes.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image

_spec = importlib.util.spec_from_file_location("queue_build", Path(__file__).with_name("build.py"))
qb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(qb)

THEME, INK = qb.THEME, qb.INK
canvas, px, rect, hline, vline, ellipse, outline = qb.canvas, qb.px, qb.rect, qb.hline, qb.vline, qb.ellipse, qb.outline

# chrome (a touch cool, as the kit's metals), the belt, the seats
CHR_HI, CHR, CHR_SH, CHR_DK = (214, 218, 228), (156, 160, 172), (104, 108, 122), (72, 74, 88)
BELT, BELT_HI, BELT_SH = (40, 56, 112), (96, 120, 182), (28, 38, 80)
# Art pass, 28 Dec 2026 (lore-q3 section 25; the review of #149: the teal seats sat next to the cyan
# party and the orange one next to the amber party): the seats are slate now, the replaced one a
# paler grey; queue furniture is navy and slate, and warm and cyan belong to the parties.
TEAL, TEAL_HI, TEAL_SH = (98, 108, 142), (130, 140, 172), (68, 76, 108)
ORNG, ORNG_HI, ORNG_SH = (150, 154, 170), (180, 184, 198), (110, 114, 134)
STEEL, STEEL_HI, STEEL_SH = (92, 96, 108), (126, 130, 142), (60, 62, 74)
RED, RED_HI, RED_SH = (176, 54, 54), (212, 92, 82), (122, 34, 42)
PAPER, PAPER_SH = (232, 226, 208), (184, 178, 160)
FRAME, FRAME_HI, FRAME_SH = (152, 140, 112), (178, 166, 136), (112, 102, 82)     # queue-sign's frame
LCD, LCD_SH, LCD_GLARE = (24, 28, 32), (14, 16, 20), (40, 46, 52)                # queue-sign's LCD

BELT_POSTS = (4, 61, 118)               # left x of each 2 px pole: centres 4.5, 61.5, 118.5
BELT_TOP = 3                            # the belt's light top edge row (sagged: +1)
PANELS = ((4, 6, 96, 10), (4, 19, 96, 10))


def save(a, rel):
    p = THEME / rel
    Image.fromarray(a, "RGBA").save(p)
    print(p, a.shape[1], "x", a.shape[0])


# ------------------------------------------------------------------------------------ the belt

def stanchion(a, x, belt_sides):
    """One chrome post with its 2 px pole at x, x+1: a weighted round base on the floor, the pole,
    and a belt head with a domed cap."""
    # the base: a flat disc, its top face and a 1 px front rim
    ellipse(a, x + 0.5, 18.5, 3.6, 1.6, CHR)
    hline(a, x - 3, x + 4, 20, CHR_SH)
    px(a, x - 2, 18, CHR_HI); px(a, x - 1, 18, CHR_HI)
    # the pole: highlight left, shade right
    vline(a, x, 5, 18, CHR_HI)
    vline(a, x + 1, 5, 18, CHR_SH)
    # the belt head: a 4 px housing with a dark slot where the belt comes out, a domed cap
    rect(a, x - 1, 2, x + 2, 6, CHR)
    vline(a, x - 1, 2, 6, CHR_HI)
    vline(a, x + 2, 2, 6, CHR_SH)
    hline(a, x, x + 1, 1, CHR_HI)
    hline(a, x - 1, x + 2, 6, CHR_DK)
    for side in belt_sides:                                      # the belt's slot on that side
        sx = x - 1 if side < 0 else x + 2
        vline(a, sx, 3, 5, CHR_DK)


def build_belt():
    w, h = 124, 22
    a = canvas(w, h)
    # the belt between neighbouring heads: light top edge, two rows of dark blue, sagging 1 px in
    # the middle third of each span
    for left, right in zip(BELT_POSTS[:-1], BELT_POSTS[1:]):
        x0, x1 = left + 3, right - 2
        n = x1 - x0
        for x in range(x0, x1 + 1):
            t = (x - x0) / n
            sag = 1 if 0.28 < t < 0.72 else 0
            y = BELT_TOP + sag
            px(a, x, y, BELT_HI)
            px(a, x, y + 1, BELT)
            px(a, x, y + 2, BELT_SH if (x - x0) % 9 == 4 else BELT)   # a faint weave mark
    for k, x in enumerate(BELT_POSTS):
        sides = [s for s, ok in ((-1, k > 0), (1, k < len(BELT_POSTS) - 1)) if ok]
        stanchion(a, x, sides)
    a = outline(a)
    assert a.shape[:2] == (h, w) and a[h - 1, w // 2 - 1:w // 2 + 1, 3].all()      # the foot is on the base
    save(a, "room/queue-belt.png")
    return a


# ---------------------------------------------------------------------------------- the chairs

def build_chairs():
    w, h = 84, 30
    a = canvas(w, h)
    seats = [(TEAL, TEAL_HI, TEAL_SH)] * 4
    seats[2] = (ORNG, ORNG_HI, ORNG_SH)                          # one replaced in another colour
    x0s = [4 + 19 * i for i in range(4)]                         # each shell 17 px wide, 2 px gap
    # the beam and the legs first (behind the seats' front lip)
    rect(a, 3, 20, 80, 21, STEEL)
    hline(a, 3, 80, 20, STEEL_HI)
    for lx in (8, 74):                                           # a T-leg at each end
        rect(a, lx, 21, lx + 1, 26, STEEL)
        vline(a, lx, 21, 26, STEEL_HI)
        rect(a, lx - 3, 27, lx + 4, 27, STEEL_SH)
        px(a, lx - 3, 27, STEEL_HI)
    for i, x0 in enumerate(x0s):
        c, hi, sh = seats[i]
        x1 = x0 + 16
        # the back shell: rounded top corners, a light top rim, a shade down the right
        rect(a, x0 + 1, 2, x1 - 1, 11, c)
        hline(a, x0 + 2, x1 - 2, 1, hi)
        px(a, x0 + 1, 2, hi); px(a, x1 - 1, 2, c)
        vline(a, x0 + 1, 3, 11, hi)
        vline(a, x1 - 1, 3, 11, sh)
        hline(a, x0 + 4, x1 - 4, 9, sh)                          # the shell's lumbar fold
        # the seat seen from above, a little wider than the back, then its front lip
        rect(a, x0, 12, x1, 16, c)
        hline(a, x0, x1, 12, sh)                                 # where the back meets the seat
        hline(a, x0 + 1, x1 - 1, 14, hi)
        rect(a, x0, 17, x1, 18, sh)
        hline(a, x0 + 1, x1 - 1, 17, c)
        # the bracket from the seat down to the beam
        rect(a, x0 + 7, 19, x0 + 9, 19, STEEL_SH)
    # armrests on the gaps and the ends: a dark post with a pad
    for ax in [x0s[0] - 2] + [x0 + 17 for x0 in x0s[:-1]] + [x0s[-1] + 17]:
        rect(a, ax, 10, ax + 1, 10, STEEL_HI)
        rect(a, ax, 11, ax + 1, 16, STEEL_SH)
        vline(a, ax, 11, 16, STEEL)
    a = outline(a)
    save(a, "room/queue-chairs.png")
    return a


# ------------------------------------------------------------------------------ the dispenser

def build_dispenser():
    w, h = 18, 34
    a = canvas(w, h)
    # the base and the pole
    ellipse(a, 8.5, 30.5, 5.6, 1.8, CHR)
    hline(a, 3, 14, 32, CHR_SH)
    px(a, 5, 30, CHR_HI); px(a, 6, 29, CHR_HI); px(a, 7, 29, CHR_HI)
    vline(a, 8, 13, 30, CHR_HI)
    vline(a, 9, 13, 30, CHR_SH)
    rect(a, 7, 12, 10, 13, CHR_SH)                               # the collar under the housing
    # the housing: a rounded red box with a lighter top face and a shaded right side
    rect(a, 3, 2, 14, 11, RED)
    hline(a, 4, 13, 1, RED_HI)
    rect(a, 3, 2, 14, 3, RED_HI)
    vline(a, 3, 3, 10, RED_HI)
    vline(a, 14, 3, 11, RED_SH)
    hline(a, 4, 14, 11, RED_SH)
    px(a, 3, 2, RED); px(a, 14, 2, RED)
    # a round grey dial window (empty) and the dark ticket slot
    rect(a, 6, 5, 8, 6, (68, 62, 70))
    px(a, 6, 5, (110, 104, 112))
    hline(a, 9, 12, 8, (40, 22, 28))
    # the ticket: hanging out of the slot, a little curled at the bottom
    rect(a, 10, 9, 12, 14, PAPER)
    vline(a, 12, 10, 14, PAPER_SH)
    px(a, 11, 15, PAPER); px(a, 12, 15, PAPER_SH)
    hline(a, 10, 11, 11, PAPER_SH)                               # a tear line, no digits
    a = outline(a)
    save(a, "room/queue-dispenser.png")
    return a


# ---------------------------------------------------------------------------- the counter

DESK, DESK_HI, DESK_SH, DESK_DK = (176, 160, 124), (200, 186, 148), (136, 122, 94), (104, 94, 74)
ALU, ALU_HI, ALU_SH = (146, 150, 162), (182, 186, 196), (104, 108, 122)            # the window frame
GLASS, GLASS_DK, GLARE = (78, 104, 126), (60, 82, 104), (148, 176, 194)
BRASS, BRASS_HI, BRASS_SH = (196, 162, 84), (232, 208, 132), (142, 112, 58)
LENS, LENS_SH, LENS_HI = (122, 58, 52), (88, 40, 42), (176, 116, 104)             # the lamp, unlit
COUNTER_FOOT = (36, 34)


def build_counter():
    """A service window: a beige desk front, its top seen from above, a glass window standing on the
    top's back edge with a narrow slot at its foot, a small brass bell on the top, and an unlit
    round "next" lamp on the frame. 72 x 34, the foot bottom centre (36, 34)."""
    w, h = 72, 34
    a = canvas(w, h)
    # the "next" lamp on a short stub on the frame's top, right of centre: a round housing, an unlit lens
    vline(a, 56, 5, 6, ALU_SH)
    ellipse(a, 56, 3, 2.6, 2.4, ALU_SH)
    ellipse(a, 56, 3, 1.8, 1.6, LENS)
    px(a, 57, 4, LENS_SH); px(a, 56, 4, LENS_SH)
    px(a, 55, 2, LENS_HI)
    # the window frame (aluminium) and the glass
    rect(a, 6, 6, 65, 20, ALU)
    hline(a, 6, 65, 6, ALU_HI)
    vline(a, 6, 6, 20, ALU_HI)
    vline(a, 65, 7, 20, ALU_SH)
    rect(a, 8, 8, 63, 19, GLASS)
    hline(a, 8, 63, 8, GLASS_DK)                                 # the frame's shadow on the glass
    vline(a, 8, 8, 19, GLASS_DK)
    vline(a, 35, 7, 19, ALU)                                     # a mullion: two panes
    vline(a, 36, 7, 19, ALU_SH)
    for x0, ln in ((14, 9), (17, 6), (44, 9), (47, 5)):          # glare: short diagonals, bottom left to top right
        for k in range(ln):
            px(a, x0 + k, 18 - k, GLARE)
    # the slot: a narrow dark gap at the glass's foot under the mullion, the frame cut away there
    rect(a, 30, 18, 41, 19, (30, 30, 40))
    hline(a, 30, 41, 20, ALU_SH)
    # the counter's top seen from above, a light front edge
    rect(a, 1, 21, 70, 25, DESK_HI)
    hline(a, 1, 70, 21, DESK_SH)                                 # where the window stands on it
    hline(a, 2, 69, 22, DESK)
    hline(a, 1, 70, 25, (214, 202, 166))
    # the desk front: three panels, a shade on the right, a dark recessed plinth
    rect(a, 2, 26, 69, 32, DESK)
    vline(a, 2, 26, 30, DESK_HI)
    vline(a, 69, 26, 32, DESK_SH)
    hline(a, 2, 69, 26, DESK_SH)                                 # the top's shadow on the front
    for sx in (24, 47):
        vline(a, sx, 27, 30, DESK_SH)
        vline(a, sx + 1, 27, 30, DESK_HI)
    rect(a, 3, 31, 68, 32, DESK_DK)
    # the bell on the top, in front of the right pane: a dark plate, a brass dome, the plunger
    hline(a, 49, 57, 24, (64, 60, 66))
    for y, x0, x1 in ((20, 52, 54), (21, 51, 55), (22, 50, 56), (23, 50, 56)):
        hline(a, x0, x1, y, BRASS)
    hline(a, 50, 56, 23, BRASS_SH)
    vline(a, 56, 21, 23, BRASS_SH)
    px(a, 52, 21, BRASS_HI); px(a, 51, 22, BRASS_HI); px(a, 52, 22, BRASS_HI); px(a, 53, 20, BRASS_HI)
    px(a, 53, 19, (64, 60, 66))                                  # the plunger
    # a short stack of forms on the left of the top
    rect(a, 12, 22, 18, 24, PAPER)
    hline(a, 12, 18, 24, PAPER_SH)
    hline(a, 13, 17, 23, PAPER_SH)
    a = outline(a)
    assert a.shape[:2] == (h, w) and a[h - 1, w // 2 - 1:w // 2 + 1, 3].all()      # the foot is on the plinth
    save(a, "room/queue-counter.png")
    return a


# ---------------------------------------------------------------------------- the now-serving

def build_now_serving():
    w, h = 104, 31
    a = canvas(w, h)
    chain, chain_dk = (150, 146, 140), (96, 92, 92)
    for cx in (14, 89):                                          # two short chains, links alternating
        for y in range(0, 3):
            if y % 2 == 0:
                px(a, cx, y, chain)
            else:
                px(a, cx - 1, y, chain_dk); px(a, cx + 1, y, chain_dk)
        rect(a, cx - 1, 2, cx + 1, 2, chain_dk)
    rect(a, 0, 3, w - 1, h - 1, INK)
    rect(a, 1, 4, w - 2, h - 2, FRAME)
    hline(a, 1, w - 2, 4, FRAME_HI)
    vline(a, 1, 4, h - 3, FRAME_HI)
    hline(a, 2, w - 2, h - 2, FRAME_SH)
    vline(a, w - 2, 5, h - 2, FRAME_SH)
    for (x, y, pw, ph) in PANELS:
        # the bezel's inner line left and right, the LCD with its inner shadow top and left; the
        # clear area is one flat colour (the game's text goes there)
        rect(a, x - 2, y - 1, x + pw + 1, y + ph - 1, INK)
        rect(a, x - 1, y - 1, x + pw, y + ph - 1, LCD)
        hline(a, x - 1, x + pw, y - 1, LCD_SH)
        vline(a, x - 1, y - 1, y + ph - 1, LCD_SH)
        px(a, x + pw, y + ph - 1, LCD_GLARE); px(a, x + pw, y + ph - 2, LCD_GLARE)
    # the divider between the panels: a beige bar with its own highlight and shade
    y_div = PANELS[0][1] + PANELS[0][3]
    hline(a, 2, w - 3, y_div, FRAME_SH)
    hline(a, 2, w - 3, y_div + 1, FRAME_HI)
    px(a, w - 6, h - 2, (96, 160, 92))                           # a small power LED on the frame
    for cx in (14, 89):                                          # the chain brackets read as hooks
        px(a, cx, 3, FRAME_SH)
    for (x, y, pw, ph) in PANELS:
        assert (a[y:y + ph, x:x + pw, :3] == LCD).all()
    save(a, "props/now-serving.png")
    return a


# ------------------------------------------------------------------------------------- check

def _im(a):
    return Image.fromarray(a, "RGBA")


def check(outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    room = THEME / "room"
    carpet = Image.open(room / "queue" / "base-1.png").convert("RGBA")
    grey = (70, 70, 74, 255)
    sprites = {
        "belt": Image.open(room / "queue-belt.png").convert("RGBA"),
        "chairs": Image.open(room / "queue-chairs.png").convert("RGBA"),
        "dispenser": Image.open(room / "queue-dispenser.png").convert("RGBA"),
        "now-serving": Image.open(THEME / "props" / "now-serving.png").convert("RGBA"),
        "counter": Image.open(room / "queue-counter.png").convert("RGBA"),
    }
    for name, s in sprites.items():
        pad = 6
        cw, ch = s.width + 2 * pad, s.height + 2 * pad
        sheet = Image.new("RGBA", (cw * 2 + 4, ch), (9, 6, 14, 255))
        if name == "now-serving":
            bg = Image.open(room / "queue" / "base.png").convert("RGBA").crop((120, 18, 120 + cw, 18 + ch))
        else:
            bg = carpet.crop((150, 120, 150 + cw, 120 + ch))
        sheet.alpha_composite(bg, (0, 0))
        sheet.alpha_composite(s, (pad, pad))
        g = Image.new("RGBA", (cw, ch), grey)
        g.alpha_composite(s, (pad, pad))
        if name == "now-serving":
            ga = np.asarray(g).copy()
            for (x, y, pw, ph) in PANELS:
                reg = ga[pad + y:pad + y + ph, pad + x:pad + x + pw, :3]
                ga[pad + y:pad + y + ph, pad + x:pad + x + pw, :3] = (reg * 0.5 + np.array([200, 60, 60]) * 0.5).astype(np.uint8)
            g = Image.fromarray(ga, "RGBA")
        if name in ("belt", "counter"):                           # the foot point, marked on the grey copy
            ga = np.asarray(g).copy()
            fx, fy = pad + s.width // 2, pad + s.height
            ga[fy, fx - 1:fx + 1, :3] = (240, 60, 60)
            g = Image.fromarray(ga, "RGBA")
        sheet.alpha_composite(g, (cw + 4, 0))
        sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(outdir / f"arch-check-{name}.png")
    # the mock room: base-1 with doors, two belt lanes in the middle, two chair rows, the dispenser at
    # the lane mouth, the board on the back wall, characters for scale, the front wall last
    im = carpet.copy()
    door = Image.open(room / "door-locked.png").convert("RGBA")
    sdoor = Image.open(room / "side-door-locked.png").convert("RGBA")
    fdoor = Image.open(room / "front-door-locked.png").convert("RGBA")
    fw = Image.open(room / "queue" / "front-wall.png").convert("RGBA")
    im.alpha_composite(door, (240 - 17, qb.WALL_BOTTOM - door.height))
    im.alpha_composite(sdoor, (0, qb.SIDE_DOOR_Y - sdoor.height // 2))
    im.alpha_composite(sdoor.transpose(Image.FLIP_LEFT_RIGHT), (qb.W - sdoor.width, qb.SIDE_DOOR_Y - sdoor.height // 2))
    ns = sprites["now-serving"]
    im.alpha_composite(ns, (330 - ns.width // 2, 20))
    sign = Image.open(THEME / "props" / "queue-sign.png").convert("RGBA")
    im.alpha_composite(sign, (120 - sign.width // 2, 22))
    items = []                                                   # (sprite, foot x, foot y)
    belt, chairs, disp = sprites["belt"], sprites["chairs"], sprites["dispenser"]
    items += [(belt, 300, 120), (belt, 300, 150), (belt, 300, 180)]   # two lanes between three belts
    items += [(chairs, 110, 110), (chairs, 110, 200)]
    items += [(disp, 228, 132)]
    plant = Image.open(THEME / "props" / "queue-plant.png").convert("RGBA")
    items += [(plant, 170, 108)]
    chars = []
    for nm in ("speler.png", "npc-piper.png"):
        p = THEME / "characters" / nm
        if p.exists():
            c = Image.open(p).convert("RGBA")
            fwid = c.width // 4 if c.width >= c.height * 2 else c.width
            chars.append(c.crop((0, 0, fwid, c.height)))
    de = sorted((THEME / "characters").glob("de-*.png"))[:2]
    for p in de:
        c = Image.open(p).convert("RGBA")
        fwid = c.width // 4 if c.width >= c.height * 2 else c.width
        chars.append(c.crop((0, 0, fwid, c.height)))
    spots = [(300, 138), (420, 232), (330, 166), (250, 168)]
    for c, (fx, fy) in zip(chars, spots):
        items.append((c, fx, fy))
    for s, fx, fy in sorted(items, key=lambda t: t[2]):
        im.alpha_composite(s, (fx - s.width // 2, fy - s.height))
    im.alpha_composite(fw, (0, qb.H - fw.height))
    im.alpha_composite(fdoor, (240 - 17, qb.H - fdoor.height))
    im.resize((qb.W * 2, qb.H * 2), Image.NEAREST).save(outdir / "arch-check-room.png")
    floor_mock(outdir)
    floor_mock(outdir, "base-2.png", "-base2")
    print(outdir)


def _frame0(path):
    c = Image.open(path).convert("RGBA")
    fwid = c.width // 4 if c.width >= c.height * 2 else c.width
    return c.crop((0, 0, fwid, c.height))


def floor_mock(outdir, base="base.png", tag=""):
    """The vinyl floor in use: a switchback of three belt rows on the left leading up to the counter,
    chairs on the right, the dispenser at the lane mouth, a few enemies, pink 8 px enemy dots (plain,
    and with an ink ring and a light core) and some of the room's real shots; 2x."""
    room = THEME / "room"
    im = Image.open(room / "queue" / base).convert("RGBA")
    door = Image.open(room / "door-locked.png").convert("RGBA")
    sdoor = Image.open(room / "side-door-locked.png").convert("RGBA")
    fdoor = Image.open(room / "front-door-locked.png").convert("RGBA")
    fw = Image.open(room / "queue" / "front-wall.png").convert("RGBA")
    im.alpha_composite(door, (240 - 17, qb.WALL_BOTTOM - door.height))
    im.alpha_composite(sdoor, (0, qb.SIDE_DOOR_Y - sdoor.height // 2))
    im.alpha_composite(sdoor.transpose(Image.FLIP_LEFT_RIGHT), (qb.W - sdoor.width, qb.SIDE_DOOR_Y - sdoor.height // 2))
    ns = Image.open(THEME / "props" / "now-serving.png").convert("RGBA")
    im.alpha_composite(ns, (110 - ns.width // 2, 20))
    belt = Image.open(room / "queue-belt.png").convert("RGBA")
    chairs = Image.open(room / "queue-chairs.png").convert("RGBA")
    counter = Image.open(room / "queue-counter.png").convert("RGBA")
    disp = Image.open(room / "queue-dispenser.png").convert("RGBA")
    items = [(counter, 96, 92)]                                  # the window at the top of the lanes
    items += [(belt, 110, 124), (belt, 130, 154), (belt, 110, 184)]   # the switchback: three rows
    items += [(disp, 200, 214)]
    items += [(chairs, 372, 110), (chairs, 372, 170), (chairs, 372, 230)]
    chars = THEME / "characters"
    who = [("speler.png", 250, 230), ("de-developer.png", 150, 140), ("de-klant.png", 60, 170),
           ("de-influencer.png", 300, 130), ("de-accountmanager.png", 420, 200), ("de-onderzoeker.png", 280, 190)]
    for nm, fx, fy in who:
        if (chars / nm).exists():
            items.append((_frame0(chars / nm), fx, fy))
    for sp, fx, fy in sorted(items, key=lambda t: t[2]):
        im.alpha_composite(sp, (fx - sp.width // 2, fy - sp.height))
    a = np.asarray(im).copy()
    Y, X = np.mgrid[0:qb.H, 0:qb.W]
    dots = [(70, 116), (150, 108), (176, 166), (90, 200), (210, 150), (240, 110), (268, 246), (320, 210),
            (330, 92), (350, 140), (420, 132), (440, 240), (40, 240), (200, 80), (140, 226), (300, 160)]
    for k, (cx, cy) in enumerate(dots):
        d = np.hypot(X - cx + 0.5, Y - cy + 0.5)
        if k % 2:
            a[d <= 4.2, :3] = INK
            a[d <= 3.2, :3] = (240, 76, 160)
            a[d <= 1.2, :3] = (255, 210, 236)
        else:
            a[d <= 4.0, :3] = (240, 76, 160)
    im = Image.fromarray(a, "RGBA")
    proj = THEME / "projectiles"
    for name, xy in (("e-note", (250, 150)), ("e-packet", (180, 100)), ("e-bigdiamond", (400, 160)),
                     ("e-ticket", (60, 136)), ("e-static", (330, 236)), ("e-like", (230, 196)),
                     ("e-code", (130, 196)), ("e-envelope", (440, 90))):
        pth = proj / f"{name}.png"
        if pth.exists():
            im.alpha_composite(Image.open(pth).convert("RGBA"), xy)
    im.alpha_composite(fw, (0, qb.H - fw.height))
    im.alpha_composite(fdoor, (240 - 17, qb.H - fdoor.height))
    im.resize((qb.W * 2, qb.H * 2), Image.NEAREST).save(Path(outdir) / f"floor-check-mock{tag}.png")


def main():
    build_belt()
    build_chairs()
    build_dispenser()
    build_now_serving()
    build_counter()
    if len(sys.argv) > 1:
        check(sys.argv[1])


if __name__ == "__main__":
    main()
