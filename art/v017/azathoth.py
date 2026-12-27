"""Azathoth, "Rack 0": the final boss (docs/plans/lore-q3.md 6.3), drawn as a machine of its own.

A huge beige 1978 mainframe cabinet seen three-quarter, facing right (its left side shows as a
darker strip with vent slits): a top cap, a header with one big round milky status lamp (its
blind eye) between two banks of small indicator lamps, a 70s stripe, a smoked window with two tape
reels, a middle door with vent slits, a lower door, a kick plinth with a floor-socket hatch, and
cables trailing from its foot to holes in the floor on the left; on the right a loose cable with a
plug lies on the floor (the one it whips with). Drawn the printer's way (build.py): parts posed,
never sheared, leaned, tilted or turned; every move is a frame swap or a small translation (the
"heard you" jerk is 2-3 px sideways). No text, letter or digit; the power switch carries only a
drawn power pictogram.

  boss-azathoth          phase 1, dozing: the lamp dim, the reels slow; something sleeps inside (lore §22): short
                         runs of faint violet seep out of the panel seams and a slow bubble rises behind the smoked glass.
  boss-azathoth-awake    phase 2, "the rack shatters" (lore §22, burst_frame; 2nd pass, "not a mainframe"): of the cabinet
                         only a jagged lower shell (the lower door with the power switch, the plinth with its hatch) and
                         four shards floating apart (the header's two halves, a stripe piece with a reel hanging off it,
                         a vented piece); the god's mass is the body, 70 % or more of the figure: near-black violet lobes
                         that writhe frame to frame (metaballs, frame swaps), heaving surface lobes, two pseudopods, drips
                         over the shell's torn lip. Blind: no eyes, nothing pale, three dim sealed folds. The mass does
                         every tell (burst_rows).
  boss-azathoth-clamped  phase 3 (< 40 %), "migration": the mass has swallowed the shards (a corner of the plinth pokes
                         out); B.U.D.D.Y. 2.0's bold teal clamps (3 px, a light edge) bite its sides and crown, 3 px teal
                         cables plug into the floor, a small teal progress bar (no digits) top left.
  each with a -c3 variant (corruption stage 3): a cooler, greyer beige, a violet void behind the smoked glass,
  violet light in the panel seams and cables, the lamp's blind glow a possessed teal; rnd.finish on top.

Move sets (rows, 6 columns, cell 96 x 112, 17 rows): A "it heard you" (the jerk, the lamp's glow slides to
the side, both reels whirl, a cassette-click flash; attack: the lamp flares), B the snore (a 1-2 px rattle,
the vents glow), C callers (the hatch in its plinth opens, a coiled phone cord rings in it), D the cable
whip (the loose cable lifts from its foot, then slams along the floor), E the closing ring (the lamp pulses
in rings). It does not walk: the walk row is the idle with a slight hum. No run row.

Run: cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/azathoth.py
Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code: no image model, no reference images.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402
globals().update({k: v for k, v in vars(B).items() if not k.startswith("__")})
import rnd as R  # noqa: E402


def part():
    return blank()

CELL = (96, 112)
NROWS = 17


# ------------------------------------------------------------------ palette per stage
def pal(stage):
    if stage == 3:
        return dict(
            body=(190, 184, 186), hi=(222, 218, 222), sh=(146, 138, 148), sh2=(108, 100, 116),
            top=(104, 92, 108), top_hi=(146, 134, 150), kick=(52, 46, 60), kick_hi=(84, 76, 96),
            stripe=(176, 96, 150), stripe_sh=(118, 60, 108),
            glass=(44, 30, 76), glass_d=(32, 22, 58), glare=(96, 78, 150),
            seam=(154, 107, 255), cable=(96, 86, 116), cable_hi=(150, 136, 176), vein=(176, 130, 255))
    return dict(
        body=(218, 204, 168), hi=(242, 232, 204), sh=(176, 160, 126), sh2=(136, 120, 94),
        top=(128, 108, 86), top_hi=(170, 150, 120), kick=(62, 54, 56), kick_hi=(96, 86, 86),
        stripe=(214, 116, 48), stripe_sh=(150, 74, 38),
        glass=(58, 50, 54), glass_d=(42, 36, 42), glare=(104, 96, 100),
        seam=None, cable=(96, 94, 104), cable_hi=(146, 144, 156), vein=None)


REEL_RIM, TAPE, TAPE_HI, HUB = (196, 200, 210), (104, 76, 60), (150, 116, 90), (226, 228, 236)
LED_ON = [(255, 176, 60), (120, 230, 110), (240, 84, 72)]
LED_DIM = [(110, 78, 48), (60, 96, 60), (104, 54, 52)]
LED_OFF = (52, 48, 52)
VENT_OFF = (82, 70, 60)
VENT_1, VENT_1C = (232, 136, 56), (255, 200, 112)
VENT_2, VENT_2C = (255, 196, 96), (255, 246, 196)
VOID, VOID_D, NEB, STAR, STAR_D = (58, 40, 124), (36, 26, 86), (104, 72, 196), (250, 250, 255), (176, 160, 240)
BR, BR_HI, BR_SH = (40, 150, 142), (156, 214, 204), (24, 98, 100)      # B.U.D.D.Y.'s teal, kept under the glow rule
FLASH = (255, 244, 170)
SWITCH, SWITCH_HI, SWITCH_SH, SWITCH_D = (226, 212, 172), (248, 240, 214), (178, 162, 126), (110, 92, 70)


def mix(c, d, k):
    return tuple(int(round(a + (b - a) * k)) for a, b in zip(c, d))


def disc(a, x, y, r, col):
    for yy in range(-r, r + 1):
        hw = int(math.floor(math.sqrt(max(0.0, (r + 0.5) ** 2 - yy * yy))))
        rect(a, x - hw, y + yy, x + hw, y + yy, col)


def ring(a, x, y, r, col, step=6, skip=None):
    seen = set()
    for t in range(0, 360, step):
        if skip and skip(t):
            continue
        q = (int(round(x + r * math.cos(math.radians(t)))), int(round(y + r * math.sin(math.radians(t)))))
        if q not in seen:
            seen.add(q)
            px(a, q[0], q[1], col)


def bezier(p0, p1, p2, n=40):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]


def cable_path(a, pts, wd, col, hi, vein=None, k=0):
    for i in range(len(pts) - 1):
        thick(a, pts[i], pts[i + 1], wd, col)
    for i, (x, y) in enumerate(pts[:-1]):             # a light ridge along its top
        px(a, x, y - (wd - 1) // 2, hi)
    if vein:                                          # (c3) violet light running along it
        for i, (x, y) in enumerate(pts):
            if (i + k) % 9 < 2:
                px(a, x, y, vein)


def plug(a, x, y, flip=False):
    s = -1 if flip else 1
    rect(a, x - 1, y - 2, x + 1, y + 1, (170, 168, 176))
    px(a, x - 1, y - 2, (220, 220, 228))
    px(a, x + 2 * s, y - 2, (230, 200, 120)); px(a, x + 2 * s, y, (230, 200, 120))


# ------------------------------------------------------------------ the cabinet
def lamp(a, x, y, mode, look, stage, breath=0):
    """The big round status lamp: a dark bezel, a milky lens with a soft glow spot (its blind pupil),
    which slides sideways by `look` px."""
    disc(a, x, y, 10, (70, 64, 66))
    ring(a, x, y, 10, (40, 36, 40), step=3)
    for t in range(190, 290, 6):                      # the bezel's light edge, top left
        px(a, x + int(round(10 * math.cos(math.radians(t)))), y + int(round(10 * math.sin(math.radians(t)))), (156, 150, 146))
    c3 = stage == 3
    if mode == "dim":
        base, shade, spot = ((140, 132, 156), (112, 104, 130), (176, 168, 192)) if c3 else ((152, 148, 140), (122, 118, 112), (192, 186, 172))
        if breath:
            base, spot = mix(base, (230, 226, 214), 0.18), mix(spot, (255, 252, 236), 0.3)
    elif mode == "bright":
        base, shade, spot = ((206, 198, 226), (170, 160, 196), (255, 255, 255)) if c3 else ((218, 210, 188), (184, 174, 152), (255, 255, 246))
    elif mode == "flare":
        base, shade, spot = (255, 255, 250), (242, 238, 226), (255, 255, 255)
    elif mode == "blink":
        base, shade, spot = (96, 92, 96), (80, 76, 82), (110, 106, 110)
    else:                                             # out
        base, shade, spot = (60, 58, 64), (46, 44, 50), (60, 58, 64)
    disc(a, x, y, 8, base)
    for yy in range(-8, 9):                           # the lower right crescent: the lens is a dome
        for xx in range(-8, 9):
            d = math.hypot(xx, yy)
            if d <= 8.5 and math.hypot(xx + 2, yy + 2) > 8.4:
                px(a, x + xx, y + yy, shade)
    if mode in ("dim", "bright", "flare"):
        sx = x + look
        disc(a, sx, y, 2 if mode == "dim" else 3, spot)
        if mode == "bright":
            ring(a, sx, y, 4, mix(base, spot, 0.5), step=10)
        if mode == "bright":
            disc(a, sx, y, 1, (255, 255, 255))
        if c3 and mode != "flare":                    # the possessed glow in the blind eye
            rect(a, sx - 1, y - 1, sx, y, TEAL)
            px(a, sx - 1, y - 1, (226, 255, 250))
    px(a, x - 5, y - 4, (236, 234, 228) if mode != "out" else (108, 106, 114))     # a glint on the dome
    px(a, x - 4, y - 5, (236, 234, 228) if mode != "out" else (90, 88, 96))


def reel(a, x, y, ang, streak, P, stopped=False):
    """A tape reel behind the smoked glass: flange, tape pack, hub, three windows that turn with `ang`;
    `streak` 1-2: whirling, the windows smeared into arcs."""
    sm = lambda c: mix(c, P["glass"], 0.34)
    disc(a, x, y, 8, sm(REEL_RIM))
    disc(a, x, y, 7, sm(TAPE))
    disc(a, x, y, 3, sm(HUB))
    px(a, x, y, P["glass_d"])
    if streak:
        for k in range(3):
            a0 = ang + k * 120
            for t in range(0, 40 + 30 * streak, 6):
                th = math.radians(a0 - t)
                for rr in (5, 6) if streak == 2 else (5,):
                    px(a, x + int(round(rr * math.cos(th))), y + int(round(rr * math.sin(th))), sm(TAPE_HI))
    else:
        for k in range(3):
            th = math.radians(ang + k * 120)
            hx, hy = x + 5 * math.cos(th), y + 5 * math.sin(th)
            rect(a, hx - 1, hy - 1, hx, hy, P["glass_d"])
    for t in range(200, 280, 10):                     # the flange's glint
        px(a, x + int(round(8 * math.cos(math.radians(t)))), y + int(round(8 * math.sin(math.radians(t)))), sm((240, 242, 248)))


def starfield(a, x0, y0, x1, y1, tw, seed=7, dim=0):
    rect(a, x0, y0, x1, y1, VOID)
    rng = np.random.default_rng(seed)
    for yy in range(y0, y1 + 1):
        for xx in range(x0, x1 + 1):
            if (xx + yy) % 2 == 0 and (xx * 3 + yy * 5) % 7 < 3:
                px(a, xx, yy, VOID_D)
    for _ in range(4):                                # nebula patches
        cx_, cy_ = rng.integers(x0 + 3, x1 - 2), rng.integers(y0 + 2, y1 - 1)
        for yy in range(-2, 3):
            for xx in range(-4, 5):
                if abs(xx) / 4.5 + abs(yy) / 2.5 < 1 and (xx + yy) % 2 == 0:
                    px(a, cx_ + xx, cy_ + yy, NEB if not dim else VOID)
    stars = [(int(rng.integers(x0 + 1, x1)), int(rng.integers(y0 + 1, y1))) for _ in range(16)]
    for i, (sx, sy) in enumerate(stars):
        if dim and i % 2:
            continue
        lit = (i + tw) % 4 != 0
        px(a, sx, sy, (STAR if lit else STAR_D) if not dim else STAR_D)
        if i % 5 == 0 and lit and not dim:            # a few bright ones with a cross
            for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px(a, sx + u, sy + v, STAR_D)


def rocker(a, x, y, lit=True):
    """The beige rocker switch in its dark recess, a drawn power pictogram on the raised half (no letters)."""
    rect(a, x - 8, y - 6, x + 8, y + 6, (96, 84, 72))           # the bezel plate
    rect(a, x - 7, y - 5, x + 7, y + 5, (36, 30, 34))
    rect(a, x - 6, y - 5, x + 6, y - 1, SWITCH_HI)              # the upper half pressed out (on)
    rect(a, x - 6, y, x + 6, y + 4, SWITCH_SH)
    rect(a, x - 6, y - 5, x + 6, y - 5, (255, 250, 230))
    rect(a, x - 6, y + 4, x + 6, y + 4, SWITCH_D)
    rect(a, x + 6, y - 5, x + 6, y + 4, SWITCH_D)
    for t in range(-60, 241, 20):                               # the pictogram: a broken ring and a bar
        px(a, x + int(round(2.4 * math.cos(math.radians(t - 90 + 180)))), y - 3 + int(round(2.0 * math.sin(math.radians(t - 90 + 180)))),
           SWITCH_D)
    rect(a, x, y - 6 + 1, x, y - 3, SWITCH_D)
    px(a, x - 10, y - 7, (255, 176, 60) if lit else LED_OFF)    # its pilot light
    px(a, x - 10, y - 6, (255, 220, 140) if lit else LED_OFF)


def cabinet_frame(m, stage=0, **p):
    g = p.get
    CW, G = Cell.W, Cell.GROUND
    P = pal(stage)
    look_ = m.look                                     # doze / awake / clamp
    front = g("front", False)
    dx, hop = g("dx", 0), g("hop", 0)
    cx = CW // 2 + dx
    FW, SD = 54, (0 if front else 8)
    xl = (CW // 2 - 27 if front else 10) + dx         # (seen three-quarter the cabinet stands left of centre: the right is the whip's room)
    fx0, fx1 = xl + SD, xl + SD + FW - 1
    fc = (fx0 + fx1) // 2
    base = G - hop
    yb = base - 7                                      # the body's bottom row (the plinth below it)
    y0 = yb - 82                                       # the body's top row (the cap above it)
    awake = look_ in ("awake", "clamp")
    lampm = g("lamp", "bright" if awake else "dim")
    spin, streak = g("spin", 0), g("streak", 1 if awake else 0)
    tw = g("tw", 0)
    shell = g("shell", False)                          # (the burst look draws over this cabinet: no seep, no bubble)
    bph = g("bph", int(spin // 20) % 6)                # the sleeper's slow bubble, a step a frame
    layers = []

    # --- the cables from its foot: to holes in the floor on the left; the loose one with a plug on the right
    cab = part()
    holes = part()
    starts = [(xl + 2, base - 1), (xl + 5, base), (xl + 9, base)] if not front else [(xl + 4, base), (xl + 9, base)]
    ends = [(6, base - 13), (5, base - 3), (8, base - 7)] if not front else [(7, base - 8), (5, base - 2)]
    for k, (s_, e_) in enumerate(zip(starts, ends)):
        mid = ((s_[0] + e_[0]) / 2, max(s_[1], e_[1]) + 1)
        pts = bezier((s_[0], s_[1]), mid, e_, 24)
        cable_path(cab, pts, 3, P["cable"], P["cable_hi"], P["vein"], k * 3 + tw)
        rect(holes, e_[0] - 2, e_[1] - 1, e_[0] + 2, e_[1] + 1, (22, 20, 28))
    whip = g("cable", "rest")
    wb = (fx1 - 1, base - 2)                           # where the loose cable leaves the plinth
    wpath = dict(
        rest=[wb, (fx1 + 10, base + 1), (CW - 5, base - 2)],
        lift1=[wb, (fx1 + 14, base + 2), (CW - 6, base - 16)],
        lift2=[wb, (fx1 + 24, base - 2), (CW - 8, base - 36)],
        lift3=[wb, (fx1 + 30, base - 16), (CW - 12, base - 62)],
        slam=[wb, (fx1 + 10, base + 1), (CW - 3, base - 1)],
        lie=[wb, (fx1 + 10, base - 3), (CW - 4, base - 1)],
        back=[wb, (fx1 + 6, base + 1), (CW - 11, base - 1)],
    )
    if not front and not g("no_whip", False):
        q = wpath[whip]
        pts = bezier(q[0], q[1], q[2], 40)
        if whip == "lie":                              # the follow-through: a wiggle travelling along it
            pts = [(x, y - (1 if (i // 5) % 2 and i > 8 else 0)) for i, (x, y) in enumerate(pts)]
        wl = part()
        cable_path(wl, pts, 3, P["cable"], P["cable_hi"], P["vein"], tw)
        tip = pts[-1]
        plug(wl, int(round(tip[0])), int(round(tip[1])) + (0 if whip in ("rest", "slam", "lie", "back") else 1))
        layers.append((12 if whip in ("rest", "slam", "lie", "back") else 52, outline(wl)))
    layers.append((8, holes))
    layers.append((10, outline(cab)))

    # --- the plinth (kick), with the floor-socket hatch
    kick = part()
    rect(kick, fx0 + 1, yb + 1, fx1 - 1, base, P["kick"])
    rect(kick, fx0 + 1, yb + 1, fx1 - 1, yb + 1, P["kick_hi"])
    if SD:
        rect(kick, xl + 2, yb + 1, fx0, base - 1, mix(P["kick"], (0, 0, 0), 0.3))
    hx0, hx1 = fc - 9, fc + 9
    hatch = g("hatch", 0)
    if hatch == 0:
        rect(kick, hx0, yb + 2, hx1, base - 1, mix(P["kick"], (255, 255, 255), 0.12))
        for (u, v) in ((hx0, yb + 2), (hx1, yb + 2), (hx0, base - 1), (hx1, base - 1)):
            px(kick, u, v, P["kick_hi"])
        for u in range(hx0 + 3, hx1 - 2, 3):
            rect(kick, u, yb + 4, u, base - 3, P["kick"])
    else:
        glow = (154, 107, 255) if hatch == 1 else (200, 176, 255)
        rect(kick, hx0, yb + 2, hx1, base - 1, (40, 26, 70))
        rect(kick, hx0 + 1, base - 2 - min(hatch, 3), hx1 - 1, base - 1, glow)
        if hatch >= 2:
            rect(kick, hx0 + 2, base - 1 - min(hatch, 3), hx1 - 2, base - 1, (240, 232, 255))
    layers.append((14, outline(kick)))

    # --- the body: side, front, cap
    body = part()
    if SD:
        for u in range(SD):
            col = P["sh2"] if u < 2 else P["sh"]
            rect(body, xl + u, y0 + 2, xl + u, yb, col)
        rect(body, xl, y0 + 2, fx0 - 1, y0 + 2, P["sh"])
    rect(body, fx0, y0, fx1, yb, P["body"])
    rect(body, fx0, y0, fx0 + 1, yb, P["hi"])
    rect(body, fx1, y0, fx1, yb, P["sh"])
    rect(body, fx0, yb, fx1, yb, P["sh"])
    # the cap
    rect(body, xl - (0 if front else 0), y0 - 3, fx1 + 1, y0 - 1, P["top"])
    rect(body, xl + (1 if SD else 0), y0 - 4, fx1, y0 - 4, P["top_hi"])
    rect(body, fx0 - 1, y0 - 1, fx1 + 1, y0 - 1, mix(P["top"], (0, 0, 0), 0.25))
    # panel seams (front)
    seam_rows = [y0 + 24, y0 + 50, y0 + 66]
    for yy in seam_rows:
        rect(body, fx0 + 1, yy, fx1 - 1, yy, P["sh"])
        if P["seam"]:
            for xx in range(fx0 + 3, fx1 - 2, 7):
                px(body, xx, yy, P["seam"])
    if look_ == "doze" and not shell:                 # something sleeps inside: a faint violet seep at the seams
        seep, bead = mix(P["sh"], VIOLET, 0.62), mix(P["body"], VIOLET, 0.4)
        for j, yy in enumerate(seam_rows):
            for i, xx in enumerate(range(fx0 + 5 + 3 * j, fx1 - 4, 9)):
                n = 1 + (i + j) % 3                   # short runs of violet light leaking out of the seam
                rect(body, xx, yy, xx + n - 1, yy, seep)
                if (i + j + bph) % 4 == 0:            # now and then a bead of it creeps out below the seam
                    px(body, xx + n // 2, yy + 1, bead)
        for yy in range(y0 + 69, yb - 2, 5):          # and down the lower door's edge
            px(body, fx1 - 3, yy + bph % 2, seep)
    # the stripe
    rect(body, fx0, y0 + 25, fx1, y0 + 26, P["stripe"])
    rect(body, fx0, y0 + 27, fx1, y0 + 27, P["stripe_sh"])
    if SD:
        rect(body, xl, y0 + 26, fx0 - 1, y0 + 27, P["stripe_sh"])
    # the header: indicator lamps either side of the eye
    lx, ly = fc, y0 + 12
    leds = g("leds", "awake" if awake else "doze")
    ledk = g("ledk", 0)
    cols = [fx0 + 4, fx0 + 8, fx0 + 12, fx1 - 13, fx1 - 9, fx1 - 5]
    for j, xx in enumerate(cols):
        for i, yy in enumerate((y0 + 7, y0 + 14)):
            n = j * 2 + i
            ci = (j + i) % 3
            if leds == "all":
                c, cc = (255, 252, 226), LED_ON[ci]
            elif leds == "off":
                c, cc = LED_OFF, LED_OFF
            elif leds == "awake":
                c = LED_ON[ci] if (n + ledk) % 5 else LED_DIM[ci]
                cc = c
            else:                                     # dozing: one lamp slowly blinking
                c = LED_ON[ci] if n == (ledk * 5 + 3) % 12 else LED_DIM[ci]
                cc = c
            rect(body, xx - 1, yy - 1, xx + 2, yy + 2, P["sh2"])
            rect(body, xx, yy, xx + 1, yy + 1, c)
            if leds == "all":
                px(body, xx + 1, yy + 1, cc)
    # a dial and two toggles under the right bank
    rect(body, fx1 - 13, y0 + 19, fx1 - 5, y0 + 20, P["sh"])
    rect(body, fx0 + 4, y0 + 19, fx0 + 12, y0 + 20, P["sh"])
    # the window and its reels
    wx0, wx1, wy0, wy1 = fx0 + 4, fx1 - 4, y0 + 30, y0 + 47
    rect(body, wx0 - 1, wy0 - 1, wx1 + 1, wy1 + 1, P["sh2"])
    rect(body, wx0, wy0, wx1, wy1, P["glass"])
    if stage == 3:                                    # (c3) a void behind the glass, a few stars in it
        for k in range(14):
            px(body, wx0 + 2 + (k * 11) % (wx1 - wx0 - 3), wy0 + 1 + (k * 7) % (wy1 - wy0 - 1), (130, 110, 210) if k % 3 else (220, 210, 255))
    stopped = g("stopped", False)
    reel(body, wx0 + 11, (wy0 + wy1) // 2, spin, 0 if stopped else streak, P)
    reel(body, wx1 - 11, (wy0 + wy1) // 2, spin + 40, 0 if stopped else streak, P)
    if look_ == "doze" and not shell:                 # a slow bubble rising behind the smoked glass, between the reels
        bx, by = (wx0 + wx1) // 2 + bph % 2, wy1 - 4 - 2 * bph
        ring(body, bx, by, 2 if bph < 3 else 3, mix(VIOLET, P["glass"], 0.4), step=10)
        px(body, bx - 1, by - 1, mix((236, 228, 255), P["glass"], 0.3))
    for k in range(3):                                # the glare across the glass, top left
        for i in range(7 - 2 * k):
            px(body, wx0 + 2 + i + k * 3, wy0 + 6 - i + k * 0, P["glare"]) if wy0 + 6 - i >= wy0 else None
    rect(body, wx0 + 1, wy0, wx0 + 6, wy0, P["glare"])
    # the middle door: vent slits (dozing) or open on the starfield (awake)
    my0, my1 = y0 + 52, y0 + 64
    vents = g("vents", 0)
    vcol = [(VENT_OFF, VENT_OFF), (VENT_1, VENT_1C), (VENT_2, VENT_2C)][vents]
    if awake:
        rect(body, fx0 + 3, my0 - 1, fx1 - 3, my1 + 1, P["sh2"])
        starfield(body, fx0 + 4, my0, fx1 - 4, my1, tw, dim=g("stars_dim", 0))
    else:
        rect(body, fx0 + 3, my0, fx1 - 3, my1, P["sh"])
        rect(body, fx0 + 4, my0 + 1, fx1 - 4, my1 - 1, P["body"])
        for yy in range(my0 + 3, my1 - 1, 3):
            rect(body, fx0 + 9, yy, fx1 - 9, yy, vcol[0])
            if vents:
                rect(body, fx0 + 13, yy, fx1 - 13, yy, vcol[1])
        rect(body, fx1 - 7, my0 + 6, fx1 - 6, my0 + 10, P["sh2"])        # the latch
    if SD:                                            # the side's vent slits
        for yy in range(y0 + 31, y0 + 64, 3):
            rect(body, xl + 3, yy, fx0 - 2, yy, vcol[0] if vents else P["sh2"])
            if vents == 2:
                px(body, xl + 4, yy, vcol[1]); px(body, xl + 5, yy, vcol[1])
    # the lower door: closed, or dropped open on the power switch
    ly0, ly1 = y0 + 67, yb - 1
    door = g("door", 0)
    if door == 0:
        rect(body, fx0 + 3, ly0, fx1 - 3, ly1, P["sh"])
        rect(body, fx0 + 4, ly0 + 1, fx1 - 4, ly1, P["body"])
        rect(body, fx0 + 4, ly0 + 1, fx1 - 4, ly0 + 1, P["hi"])
        rect(body, fc - 4, ly0 + 4, fc + 4, ly0 + 5, P["sh2"])     # the handle
    else:
        rect(body, fx0 + 3, ly0, fx1 - 3, ly1, (30, 26, 32))
        rect(body, fx0 + 4, ly0 + 1, fx1 - 4, ly0 + 1, (20, 18, 26))
        rocker(body, fc, (ly0 + ly1) // 2, lit=g("pilot", True))
        dh = {1: 9, 2: 5, 3: 2}[door]                 # the door falls forward on its bottom hinge: shorter as it drops
        if door < 3:
            rect(body, fx0 + 3, ly1 - dh + 1, fx1 - 3, ly1, mix(P["body"], (255, 255, 255), 0.15))
            rect(body, fx0 + 3, ly1 - dh + 1, fx1 - 3, ly1 - dh + 1, P["hi"])
            rect(body, fx0 + 3, ly1, fx1 - 3, ly1, P["sh"])
    layers.append((20, outline(body)))
    if door == 3:                                     # fully down: the door lies over the plinth, its inside up
        dr = part()
        rect(dr, fx0 + 2, yb, fx1 - 2, yb + 3, mix(P["body"], (255, 255, 255), 0.15))
        rect(dr, fx0 + 2, yb + 3, fx1 - 2, yb + 3, P["sh"])
        rect(dr, fc - 4, yb + 1, fc + 4, yb + 1, P["sh2"])
        layers.append((22, outline(dr)))
    if awake and SD:                                  # the middle door swung open: its edge stands out on the left
        dd = part()
        rect(dd, fx0 - 5, my0 - 2, fx0 - 1, my1 + 2, mix(P["body"], (120, 120, 120), 0.25))
        rect(dd, fx0 - 5, my0 - 2, fx0 - 5, my1 + 2, P["hi"])
        for yy in (my0 + 2, my1 - 2):
            px(dd, fx0 - 1, yy, (80, 80, 88))
        for yy in range(my0 + 2, my1 - 1, 3):
            rect(dd, fx0 - 4, yy, fx0 - 2, yy, P["sh"])
        layers.append((24, outline(dd)))

    # --- the eye
    if lampm != "none":                               # (the burst rack has lost its lamp)
        eye = part()
        lamp(eye, lx, ly, lampm, g("look", 0), stage, breath=g("drop", 0) < 0)
        layers.append((30, eye))

    # --- B.U.D.D.Y. 2.0's clamps (phase 3)
    if look_ == "clamp":
        cl = part()
        L = 9
        for (cx_, cy_, sx_, sy_) in ((fx0 - 1, y0 - 4, 1, 1), (fx1 + 1, y0 - 4, -1, 1), (fx0 - 1, yb + 1, 1, -1), (fx1 + 1, yb + 1, -1, -1)):
            if front is False and sx_ == 1 and SD:
                cx_ = xl - 1                          # on the left, the bracket wraps the side's edge
            rect(cl, cx_, cy_, cx_ + sx_ * (L - 1), cy_ + sy_ * 2, BR)
            rect(cl, cx_, cy_, cx_ + sx_ * 2, cy_ + sy_ * (L - 1), BR)
            rect(cl, cx_, cy_, cx_ + sx_ * (L - 1), cy_, BR_HI if sy_ > 0 else BR_SH)
            rect(cl, cx_, cy_, cx_, cy_ + sy_ * (L - 1), BR_HI if sx_ > 0 else BR_SH)
            px(cl, cx_ + sx_ * 5, cy_ + sy_ * 1, (236, 244, 240))      # a bolt
            px(cl, cx_ + sx_ * 1, cy_ + sy_ * 5, (236, 244, 240))
        prog = g("prog", 0.3)
        bx0, bx1, by0, by1 = fc - 10, fc + 10, y0 - 11, y0 - 6
        rect(cl, fc - 1, by1, fc + 1, y0 - 4, BR_SH)                   # its little mount
        rect(cl, bx0, by0, bx1, by1, BR_SH)
        rect(cl, bx0 + 1, by0 + 1, bx1 - 1, by1 - 1, (22, 30, 38))
        fill = bx0 + 1 + int(round((bx1 - bx0 - 2) * prog))
        if fill > bx0 + 1:
            rect(cl, bx0 + 1, by0 + 1, fill, by1 - 1, BR)
            rect(cl, bx0 + 1, by0 + 1, fill, by0 + 1, BR_HI)
        layers.append((40, outline(cl)))

    LAST["head_bottom"] = wy1 + 2                     # (the death glitch keeps the lamp and the window whole)
    LAST["grip"] = (lx, ly)
    LAST["hands"] = {"a": (lx, ly), "b": (lx, ly)}

    out = blank()
    core = np.zeros(out.shape[:2], bool)
    for z, lyr in sorted(layers, key=lambda q: q[0]):
        over(out, lyr)
        if z >= 14:
            core |= lyr[..., 3] > 0
    fx = part()
    cxp = fc
    if g("click", 0):                                 # the cassette-click flash between the reels
        cc = (cxp - 2, wy0 + 4)
        s = 3 if g("click") == 2 else 2
        rect(fx, cc[0] - s, cc[1], cc[0] + s, cc[1], (255, 255, 255))
        rect(fx, cc[0], cc[1] - s, cc[0], cc[1] + s, (255, 255, 255))
        for (u, v) in ((s + 1, 0), (-s - 1, 0), (0, s + 1), (0, -s - 1)):
            px(fx, cc[0] + u, cc[1] + v, FLASH)
    if lampm == "flare":                              # rays round the flaring lamp
        for t in range(0, 360, 30):
            for rr in range(12, 18 if t % 60 == 0 else 15):
                px(fx, lx + int(round(rr * math.cos(math.radians(t)))), ly + int(round(rr * math.sin(math.radians(t)))),
                   (255, 255, 255) if rr < 14 else FLASH)
    if hatch >= 2:                                    # light from the open socket: up the door's foot and out along the floor
        lc = (200, 176, 255) if hatch == 2 else (232, 220, 255)
        for k, u in enumerate(range(hx0 + 1, hx1, 3)):
            n = 2 + (k % 2) + (hatch - 2) * 2
            rect(fx, u, yb - n + 1, u, yb, lc)
        if hatch >= 3:
            rect(fx, hx0 - 6, base, hx0 - 2, base, lc); rect(fx, hx1 + 2, base, hx1 + 6, base, lc)
    pulse = g("pulse", 0)                             # set E: rings pulsing out of the lamp
    for k in range(pulse):
        rr = 13 + 4 * k
        col = (255, 255, 255) if k == pulse - 1 else FLASH
        ring(fx, lx, ly, rr, col, step=3)
        if k == pulse - 1 and pulse >= 3:
            ring(fx, lx, ly, rr + 1, FLASH, step=4, skip=lambda t: t % 24 < 12)
    for th_ in g("things", []):
        over(fx, THINGS[th_["kind"]](cxp + th_["x"], G + th_["y"], **th_["kw"]))
    over(out, fx)
    contour(out, core, g("tell", None))
    return fit(out, f"azathoth-{look_}-c{stage} {p.get('_tag', '?')}")


class Cab:
    def __init__(self, look):
        self.look, self.name = look, "azathoth-" + look

    def frame(self, stage=0, **p):
        return cabinet_frame(self, stage, **p)


PT = lambda kind, x=0, y=0, **kw: dict(kind=kind, x=x, y=y, kw=kw)
LN = lambda pts, col=(255, 244, 170): PT("lines", 0, 0, pts=pts, col=col)
PUFF = lambda pts, col=(206, 200, 196): PT("puffs", 0, 0, pts=pts, col=col)


def t_packets(x, y, pts=()):
    """Small square data packets thrown off by the snore (an effect)."""
    def draw(a):
        for (dx, dy) in pts:
            rect(a, x + dx, y + dy, x + dx + 2, y + dy + 2, (255, 46, 136))
            px(a, x + dx + 1, y + dy + 1, (255, 255, 255))
    return lay(draw)


def t_cord(x, y, n=6, ring_=False):
    """The coiled phone cord poking up out of the hatch, ringing (an effect of set C)."""
    def draw(a):
        for i in range(n):
            xx = x + (1 if (i // 2) % 2 else -1)
            rect(a, xx - 1, y - i, xx + 1, y - i, (236, 232, 244) if i % 2 == 0 else (176, 170, 196))
        rect(a, x - 4, y - n - 3, x + 3, y - n - 1, (236, 232, 244))    # the receiver's end, lying across
        rect(a, x - 4, y - n - 1, x + 3, y - n - 1, (176, 170, 196))
        rect(a, x - 4, y - n - 4, x - 3, y - n - 4, (236, 232, 244)); rect(a, x + 2, y - n - 4, x + 3, y - n - 4, (236, 232, 244))
    return lay(draw)


THINGS_AZ = dict(packets=t_packets, cord=t_cord)


def rows_for(look):
    awake = look != "doze"
    sp = 60 if awake else 20                         # reel degrees a frame
    st = 1 if awake else 0
    L = "bright" if awake else "dim"
    hum = lambda k: LN(((-37, -60 + k, 2, True), (-37, -40 - k, 3, True), (31, -62 + k, 2, True), (31, -42 - k, 3, True)),
                       col=(200, 196, 220))
    rattle = lambda k=0: LN(((-40, -70 + k, 3, True), (-40, -52 - k, 4, True), (-40, -34, 2, True),
                             (32, -72 + k, 3, True), (32, -54 - k, 4, True), (32, -36, 2, True)), col=(255, 226, 150))
    smoke = lambda y=-100: PUFF(((-6, y, 2), (-4, y - 3, 2), (-7, y - 6, 1)))
    jerk = lambda k=0: LN(((-44, -86, 4 + k, False), (-45, -66, 5 + k, False), (-44, -46, 4 + k, False), (-45, -26, 3 + k, False)),
                          col=(226, 222, 236))                 # where it jerked from: streaks on its trailing side
    impact = lambda: LN(((33, -64, 4, False), (35, -56, 5, False), (33, -48, 3, False)), col=(255, 255, 255))
    prog = {"doze": 0, "awake": 0, "clamp": 1}[look]
    P_ = lambda k: dict(prog=0.22 + 0.06 * k) if prog else {}
    f = lambda **k: w(**{**P_(k.pop("pk", 0)), **k})
    rows = dict(
        idle=[f(spin=0, streak=st, tw=0, ledk=0, pk=0), f(spin=sp, streak=st, tw=1, ledk=0, pk=1),
              f(spin=2 * sp, streak=st, tw=2, ledk=1, pk=2), f(spin=3 * sp, streak=st, tw=3, ledk=1, pk=3,
                                                            things=[] if awake else [smoke(-100)])],
        walk=[f(spin=i * sp, streak=st, tw=i, ledk=i // 2, dx=(0, 0, 1, 0, 0, -1)[i], pk=i % 4, things=[hum(i % 2)]) for i in range(6)],
        # A: it heard you. The jerk sideways, the glow slides over, the reels whirl, the cassette click
        windup=[f(dx=2, look=2, lamp="bright", spin=sp, streak=1, leds="awake", ledk=1),
                f(dx=3, look=3, lamp="bright", spin=2 * sp, streak=2, click=2, leds="awake", things=[jerk()]),
                f(tell="shot", dx=3, look=3, lamp="bright", spin=3 * sp, streak=2, click=1, leds="awake", ledk=2, things=[jerk(1)])],
        attack=[f(dx=3, look=3, lamp="flare", spin=4 * sp, streak=2, leds="all"),
                f(dx=2, look=2, lamp="bright", spin=5 * sp, streak=1, leds="awake"),
                f(dx=1, look=0, lamp="blink" if not awake else "dim", spin=5 * sp + 10, streak=0, things=[smoke(-98)])],
        hit=[f(dx=-2, lamp="blink", spin=sp, streak=0, things=[impact()]), f(dx=-1, lamp=L, spin=sp, streak=st)],
        surprised=[f(hop=2, dx=-2, lamp="bright", look=-2, leds="awake", spin=sp, streak=2,
                     things=[LN(((-30, -104, 3, True), (24, -104, 3, True), (-3, -108, 3, True)))]),
                   f(dx=-2, lamp="bright", look=-1, spin=sp, streak=1),
                   f(lamp="blink", leds="off", stopped=True, things=[PT("swirl", -4, -100)]),
                   f(lamp="bright", vents=1, leds="awake", spin=sp, streak=1),
                   f(hop=1, lamp="flare", vents=2, leds="all", spin=2 * sp, streak=2,
                     things=[LN(((-42, -80, 3, False), (40, -82, 3, False), (-4, -110, 3, True), (-38, -100, 2, True),
                                 (36, -100, 2, True)), col=(255, 255, 255))])],
        # B: the snore. A 1-2 px rattle, the vents glow, then a puff of packets
        windup_b=[f(dx=-1, vents=1, spin=sp), f(dx=1, vents=1, spin=2 * sp, things=[rattle()]),
                  f(tell="shot", dx=-2, vents=2, spin=3 * sp, things=[rattle(1)])],
        attack_b=[f(dx=1, vents=2, spin=4 * sp, things=[PT("packets", -40, -62, pts=((0, 0), (-1, 10), (71, -4), (70, 8))),
                                                          rattle()]),
                  f(dx=0, vents=1, spin=5 * sp, things=[PT("packets", -42, -66, pts=((-2, 2), (75, 2)))]),
                  f(dx=0, vents=0, spin=5 * sp + 10, things=[PUFF(((-38, -60, 2), (-40, -63, 1)))])],
        # C: callers on hold. The hatch in the plinth opens, a coiled phone cord comes up ringing
        windup_c=[f(hatch=1, spin=sp), f(hatch=2, spin=2 * sp, things=[PT("cord", 0, -4, n=3)]),
                  f(tell="soft", hatch=3, spin=3 * sp, things=[PT("cord", 0, -4, n=6),
                                                               LN(((-9, -18, 2, True), (8, -18, 2, True), (-11, -14, 2, False), (9, -14, 2, False), (-1, -22, 2, True)))])],
        attack_c=[f(hatch=3, spin=4 * sp, things=[LN(((-14, -2, 6, False), (20, -2, 6, False), (-12, -6, 4, False), (20, -6, 4, False)),
                                                     col=(220, 200, 255)), PT("cord", 0, -4, n=8)]),
                  f(hatch=2, spin=5 * sp, things=[PT("cord", 0, -4, n=3)]),
                  f(hatch=0, spin=5 * sp + 10, things=[PUFF(((4, -6, 2), (8, -8, 1)))])],
        # D: the cable whip. The loose cable lifts from its foot, then slams along the floor
        windup_d=[f(cable="lift1", spin=sp), f(cable="lift2", spin=2 * sp, dx=-1),
                  f(tell="body", cable="lift3", spin=3 * sp, dx=-1, things=[PUFF(((33, -4, 2), (37, -6, 1)))])],
        attack_d=[f(cable="slam", spin=4 * sp, dx=1, things=[PT("arc", 26, -24, r=20, a0=-95, a1=-5, col=(236, 232, 246), dim=(150, 146, 170)),
                                                             PT("stars", 36, -7, pts=((0, 0), (12, -2)), col=FLASH),
                                                             PUFF(((30, -6, 2), (42, -7, 2), (47, -5, 1), (35, -9, 1))),
                                                             LN(((32, -3, 3, False), (40, -3, 4, False)), col=(255, 255, 255))]),
                  f(cable="lie", spin=5 * sp, things=[PT("stars", 40, -5, pts=((0, 0),), col=FLASH)]),
                  f(cable="back", spin=5 * sp + 10, things=[PUFF(((36, -3, 2), (40, -5, 1)))])],
        # E: the closing ring. The lamp pulses in rings
        windup_e=[f(pulse=1, lamp="bright", spin=sp), f(pulse=2, lamp="bright", spin=2 * sp, leds="awake"),
                  f(tell="shot", pulse=3, lamp="bright", spin=3 * sp, leds="awake", ledk=1)],
        attack_e=[f(pulse=4, lamp="flare", spin=4 * sp, leds="all"), f(pulse=2, lamp="bright", spin=5 * sp),
                  f(lamp="dim", spin=5 * sp + 10, things=[smoke(-98)])],
        turn=[f(front=True, spin=sp, streak=st, pk=1)],
    )
    # death: all lamps flash; the lower door drops open on the power switch (glitched in frames 2-3); the lamp goes out
    out_ = dict(stopped=True, leds="off", stars_dim=1)
    rows["death_poses"] = [
        f(hop=1, lamp="flare", leds="all", vents=2, spin=sp, streak=2),
        f(lamp="bright", door=1, vents=1, spin=sp, streak=1, pk=2),
        f(lamp="dim", door=2, spin=sp + 20, streak=0, leds="doze", pk=1),
        f(lamp="dim", door=3, **{**out_, "stars_dim": 0}),
        f(lamp="out", door=3, things=[smoke(-98)], **out_),
        f(lamp="out", door=3, things=[PUFF(((-5, -104, 2), (-3, -108, 1), (-6, -109, 1)))], **out_),
    ]
    rows["jolt"] = rows["death_poses"][0]
    rows["tells"] = dict(windup="shot", windup_b="shot", windup_c="soft", windup_d="body", windup_e="shot")
    rows["aim"] = dict(A=("grip", None), B=("grip", None), C=("grip", None), D=("grip", None), E=("grip", None))
    return rows


# ================================================================== the god (lore §22): the rack shatters
# "the blind idiot god Azathoth ... encircled by his flopping horde of mindless and amorphous dancers" (Lovecraft,
# The Haunter of the Dark) and "that last amorphous blight of nethermost confusion which blasphemes and bubbles at
# the centre of all infinity" (The Dream-Quest of Unknown Kadath): a formless, bubbling, blind mass. Rack 0 is only
# the vessel he seeped into in his sleep. Second pass (27 Dec, "not a mainframe"): in phase 2 the rack is shattered,
# only a jagged lower shell and a few floating panel shards are left and the mass is the body; in phase 3 the mass has
# swallowed the shards. Blind: no eyes and nothing pale on it, only a few dim sealed folds. No teeth, nothing staring.
GOD, GOD_D, GOD_N, GOD_RIM = (31, 19, 60), (20, 12, 42), (64, 42, 122), (150, 120, 226)     # (the burst prop's puff)
GOD_BUB, GOD_BUB_HI = (126, 100, 204), (220, 210, 252)
POP = (236, 226, 255)
WIRES = [(200, 70, 60), (70, 110, 200), (220, 190, 70)]
# the mass itself: near-black violet, four tones, a dim violet rim on its lit edge
G_T = [(8, 5, 15), (15, 9, 27), (25, 16, 44), (40, 27, 70), (58, 42, 100)]
G_RIM = (108, 80, 182)
G_FOLD, G_LIP = (3, 2, 8), (34, 24, 58)
G_STAR = (78, 68, 122)
G_BUB, G_BUB_HI = (50, 36, 86), (92, 76, 142)
G_POP = (150, 130, 200)
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BR_BODY = (50, 150, 146)           # the clamps' body: B.U.D.D.Y.'s teal, kept under the glow rule (g <= 150)
assert not is_glow(np.array([[[*BR_BODY, 255], [*BR_HI, 255]]], np.uint8)).any()


def hsh(x, y, s=0):
    """A small integer hash (deterministic texture, no RNG)."""
    h = (int(x) * 374761393 + int(y) * 668265263 + int(s) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


def hsh_np(u, v, s=0):
    u = (np.asarray(u, np.int64) + 4096).astype(np.uint64)
    v = (np.asarray(v, np.int64) + 4096).astype(np.uint64)
    h = (u * np.uint64(374761393) + v * np.uint64(668265263) + np.uint64(s * 2246822519 % 2 ** 32)) & np.uint64(0xFFFFFFFF)
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xFFFFFFFF)
    return h ^ (h >> np.uint64(16))


def jag(i, s, amp=2):
    return int(hsh(i, s) % (2 * amp + 1)) - amp


def god_mask(shape, blobs, M=None):
    """Union of ellipses (x, y, rx, ry) in cell coordinates on an array of `shape` (with the margin M)."""
    M = Cell.M if M is None else M
    H, W = shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    xx, yy = xx - M, yy - M
    m = np.zeros((H, W), bool)
    for b in blobs:
        x, y, rx = b[:3]
        ry = b[3] if len(b) > 3 else rx
        if rx < 1 or ry < 1:
            continue
        m |= ((xx - x) / (rx + 0.5)) ** 2 + ((yy - y) / (ry + 0.5)) ** 2 <= 1
    return m, xx, yy


def god_fill(a, mask, xx, yy, ox, oy, seed=0, stars=True, rim=True):
    """The burst prop's puff of void: dark violet with a dither, nebula wisps and stars, a pale violet rim."""
    u, v = xx - ox, yy - oy
    a[mask] = (*GOD, 255)
    a[mask & ((u + v) % 2 == 0) & ((u * 3 + v * 5) % 7 < 3)] = (*GOD_D, 255)
    neb = (np.sin(u * 0.31 + v * 0.17 + seed) + np.sin(v * 0.43 - u * 0.11 + 2 * seed)) > 1.2
    a[mask & neb & ((u + v) % 2 == 0)] = (*GOD_N, 255)
    if stars:
        h = hsh_np(u, v, seed)
        a[mask & (h % 71 == 0)] = (*STAR_D, 255)
        a[mask & (h % 157 == 3)] = (*STAR, 255)
    if rim:
        out = ~mask
        top = np.zeros_like(mask); top[1:] = out[:-1]
        left = np.zeros_like(mask); left[:, 1:] = out[:, :-1]
        a[mask & (top | left)] = (*GOD_RIM, 255)


def bubble(a, x, y, r, col=GOD_BUB, hi=GOD_BUB_HI):
    if r <= 1:
        px(a, x, y, col); px(a, x - 1, y - 1, hi)
        return
    ring(a, x, y, r, col, step=8 if r < 4 else 5)
    px(a, x - r // 2, y - r // 2, hi)
    if r >= 4:
        px(a, x - r // 2 + 1, y - r // 2, hi)


def pop(a, x, y, r=3, big=False):
    """A bubble bursting on the dark skin: short dim rays and a broken ring (no white: the shots stay the brightest)."""
    for t in range(0, 360, 45):
        n = 3 if big and t % 90 == 0 else 2
        for rr in range(r, r + n):
            px(a, x + int(round(rr * math.cos(math.radians(t)))), y + int(round(rr * math.sin(math.radians(t)))),
               POP if rr == r else G_POP)
    ring(a, x, y, max(1, r - 2), G_BUB_HI, step=40)


def loose_reel(a, x, y, ang, P):
    """A tape reel hanging loose (no glass in front of it any more)."""
    disc(a, x, y, 6, REEL_RIM)
    disc(a, x, y, 5, TAPE)
    disc(a, x, y, 2, HUB)
    px(a, x, y, (60, 56, 64))
    for k in range(3):
        th = math.radians(ang + k * 120)
        px(a, x + 4 * math.cos(th), y + 4 * math.sin(th), (60, 56, 64))
    for t in range(200, 280, 12):
        px(a, x + int(round(6 * math.cos(math.radians(t)))), y + int(round(6 * math.sin(math.radians(t)))), (240, 242, 248))


# ------------------------------------------------------------------ the mass: metaballs, writhing by frame swaps
def metaball(shape, blobs, M=None):
    """A soft field of ellipses (x, y, rx, ry[, weight]) in cell coordinates; the radii are the visual ones (where a
    lone blob crosses the threshold). Returns the mask and, per pixel, the strongest blob's local coordinates and the
    two strongest contributions (for the lobes' domes and the creases between them). A negative weight carves."""
    M = Cell.M if M is None else M
    H, W = shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    xx -= M; yy -= M
    F = np.zeros((H, W)); best = np.zeros((H, W)); second = np.zeros((H, W))
    lx = np.zeros((H, W)); ly = np.zeros((H, W))
    S = 1.31                                          # (1 - d2)^2 = 0.18 at d = 0.76: the visual radius
    for b in blobs:
        x, y, rx, ry = b[:4]
        wt = b[4] if len(b) > 4 else 1.0
        if rx < 0.8 or ry < 0.8:
            continue
        d2 = ((xx - x) / (rx * S)) ** 2 + ((yy - y) / (ry * S)) ** 2
        c = np.clip(1 - d2, 0, 1) ** 2
        F += c * wt
        if wt > 0:
            top = c > best
            second = np.where(top, best, np.maximum(second, c))
            lx = np.where(top, (xx - x) / (rx * S), lx)
            ly = np.where(top, (yy - y) / (ry * S), ly)
            best = np.where(top, c, best)
    return F >= 0.18, dict(F=F, best=best, second=second, lx=lx, ly=ly, xx=xx, yy=yy)


def god_paint(a, mask, fld, base, seed=3, ox=0, oy=0, stars=True, rim=True):
    """Paint the mass: near-black violet in four dithered tones; each lobe a dim dome lit on its upper left and dark
    to its lower right, a deep crease where two lobes meet, darker towards the floor; a few dim stars fixed to the mass
    (ox, oy), a 1 px dim violet rim along the lit (top and left) edge."""
    F, lx, ly, best, second, xx, yy = (fld[k] for k in ("F", "lx", "ly", "best", "second", "xx", "yy"))
    gy, gx = np.gradient(F)                            # the outline's normal (outward), lit from the upper left
    gn = np.maximum(np.hypot(gx, gy), 1e-6)
    lit = (gx * 0.6 + gy * 0.8) / gn
    din = np.zeros(mask.shape)                         # how deep inside the mass, in px (to 7)
    er = mask.copy()
    for d in range(1, 8):
        er = er & ~grow(~er, False)
        din[er] = d
    t = 1.0 + np.clip(lit, 0, 1) * np.clip(1 - din / 6.0, 0, 1) * 3.2
    t -= np.clip(-lit, 0, 1) * np.clip(1 - din / 4.0, 0, 1) * 1.1
    light = -(lx + ly) / 1.414                         # inside: each lobe a faint dome, a crease where two meet
    rr = np.sqrt(lx ** 2 + ly ** 2)
    t += np.clip(light * 1.6 - 0.3, 0, 1.2) * np.clip(rr * 2.0 - 0.7, 0, 1) * (din >= 3)
    t = np.where((second > best * 0.8) & (best > 0.015) & (best < 0.55) & (din >= 2), t - 1.2, t)
    t -= np.clip((yy - (base - 26)) / 26, 0, 1) * 0.6
    H, W = mask.shape
    th = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
    ti = np.clip(np.floor(t + th - 0.5), 0, len(G_T) - 1).astype(int)
    for k, c in enumerate(G_T):
        a[mask & (ti == k)] = (*c, 255)
    if stars:
        h = hsh_np((xx - ox).astype(int), (yy - oy).astype(int), seed)
        inner = mask & ~grow(~mask, True)
        a[inner & (h % 389 == 0)] = (*G_STAR, 255)
    if rim:
        out = ~mask
        top = np.zeros_like(mask); top[1:] = out[:-1]
        left = np.zeros_like(mask); left[:, 1:] = out[:, :-1]
        a[mask & (top | left)] = (*G_RIM, 255)
    return din


def surface_lobes(a, mask, din, cx, base, ph, k=1.0, rear=0):
    """Lobes heaving on the mass's front: each a dark dome with a dim lit arc on its upper left and a deep crease
    under its lower right; they shift, swell and shrink on their own beats (frame swaps), so the body writhes inside
    its outline too. Dark, never filled pale: nothing that reads as a pebble or an eye."""
    t = (ph % 4) * math.pi / 2
    M = Cell.M
    H, W = mask.shape
    yy, xx = np.mgrid[0:H, 0:W]
    xx, yy = xx - M, yy - M
    th = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
    L = [(-13, -64, 9, 7, 0.0), (11, -72, 8, 6, 1.7), (-3, -47, 11, 7, 3.1), (15, -40, 7, 6, 4.4), (-17, -31, 8, 5, 5.5),
         (4, -86, 7, 5, 2.4)]
    for (u, v, rx, ry, off) in L:
        x = cx + (u + 1.6 * math.sin(t + off)) * k
        y = base - 10 + (v + 10 + 1.6 * math.cos(t + off * 1.3) - (rear if v < -60 else 0)) * k
        rx_, ry_ = (rx + 1.2 * math.sin(2 * t + off)) * k, (ry + 1.0 * math.cos(2 * t + off)) * k
        if rx_ < 3:
            continue
        e = ((xx - x) / (rx_ + 0.5)) ** 2 + ((yy - y) / (ry_ + 0.5)) ** 2 <= 1
        ok = mask & (din >= 3)
        up = np.zeros_like(e); up[1:] = e[:-1]
        lf = np.zeros_like(e); lf[:, 1:] = e[:, :-1]
        dn = np.zeros_like(e); dn[:-1] = e[1:]
        rt = np.zeros_like(e); rt[:, :-1] = e[:, 1:]
        a[ok & e & (yy < y)] = (*G_T[2], 255)
        a[ok & e & (yy < y) & (th < 0.5)] = (*G_T[1], 255)
        a[ok & e & (yy >= y)] = (*G_T[1], 255)
        arc = e & (~up | ~lf) & ((xx - x) / rx_ + (yy - y) / ry_ < 0.3)
        a[ok & arc] = (*G_T[3], 255)
        a[ok & arc & ((xx - x) / rx_ + (yy - y) / ry_ < -0.6)] = (*G_T[4], 255)
        crease = ~e & (up | lf) & ((xx - x) / rx_ + (yy - y) / ry_ > -0.2)
        a[ok & crease] = (*G_T[0], 255)
        a[ok & crease & np.roll(crease, 1, 0)] = (*G_FOLD, 255)


def fold(a, mask, x, y, n):
    """A dim sealed fold: a short dark crease, sagging a pixel in its middle, a slightly lighter lip over it. Shut
    for good: nothing opens, nothing looks."""
    M = Cell.M
    for i in range(-n, n + 1):
        sag = 1 if abs(i) < n * 0.5 else 0
        X, Y = int(x + i), int(y + sag)
        if 0 <= Y + M - 1 < mask.shape[0] and 0 <= X + M < mask.shape[1] and mask[Y + M, X + M] and mask[Y + M - 2, X + M]:
            px(a, X, Y, G_FOLD)
            if abs(i) < n:
                px(a, X, Y - 1, G_LIP)


def god_blobs(cx, base, ph, sw=0, rear=0, k=1.0, clamp=False, front=False):
    """The mass for one frame: a trunk, a chest and a crown lobe (it rears up for the "heard you" tell), shoulders,
    a skirt of lobes spilling over the floor, a ring of lobes that writhe (each moves in and out, sideways and
    swells on its own beat, 4 frames to a loop), and two bulbous pseudopods that curl and reach. `k` < 1 sinks it all
    towards its feet (the death)."""
    t = (ph % 4) * math.pi / 2
    cy = base - 53 + (3 if clamp else 0)
    hs = 0.72 if clamp else 0.86                       # (phase 3: a little narrower, so the clamps fit in the cell)
    sh_ = 20 if clamp else 24
    B = [(cx, cy + 8, (24 if clamp else 27) + sw, 33 + sw),
         (cx - 2, cy - 18 - rear // 2, 21 + sw, 16 + rear // 3),
         (cx + 1 + (rear // 2 if not front else 0), cy - 33 - rear, 12 - rear // 4, 10 + rear // 2),
         (cx - sh_, cy - 4, 11, 14), (cx + sh_, cy, 11, 14),
         (cx - 27, base - 9, 14, 8), (cx + 27, base - 8, 14, 8), (cx, base - 5, 30, 7)]
    if clamp:                                         # (phase 3: no shell, the mass stands on the floor itself)
        B += [(cx, base - 18, 27, 16), (cx - 30, base - 4, 7, 4), (cx + 31, base - 4, 7, 4)]
    lobes = [(198, 31, 9, 0.0, 1), (228, 33, 10, 1.3, 2), (258, 36, 8, 2.6, 1), (290, 35, 9, 3.9, 2), (320, 32, 10, 5.2, 1),
             (350, 30, 8, 0.7, 2), (168, 29, 9, 2.0, 1), (16, 29, 8, 4.4, 2), (148, 31, 8, 3.3, 1), (36, 31, 8, 1.1, 1)]
    for (ang, dist, r, off, fq) in lobes:
        s, c = math.sin(fq * t + off), math.cos(fq * t + off)
        a_ = math.radians(ang + 9 * c)
        d = dist + 4 * s + sw * 0.7
        B.append((cx + d * math.cos(a_) * hs, cy + 2 + d * math.sin(a_) * 1.1, r + 2 * c, r - 1 + 2 * s))
    pods = ((212, 4, 0.5, -1), (322, 3, 2.2, 1)) if not front else ((214, 3, 0.5, -1), (326, 3, 2.2, 1))
    for (ang0, n, off, cs) in pods:                   # two bulbous pseudopods curling over its shoulders
        a_ = math.radians(ang0)
        x, y, r = cx + 25 * math.cos(a_) * 0.8, cy + 28 * math.sin(a_), 6.5
        curl = cs * (16 + 14 * math.sin(t + off))
        for j in range(n):
            step = r * 1.2 + 1.5 * (1 + math.sin(2 * t + off + j))
            x += step * math.cos(a_) * 0.62
            y += step * math.sin(a_)
            r *= 0.8
            a_ += math.radians(curl)
            B.append((x, y, r + 0.6, r))
        B.append((x + r * 0.4 * math.cos(a_), y + r * 0.4 * math.sin(a_), r + 1.0, r + 0.6))   # a blunt knob
    if k < 1:
        sx_, sy_ = cx, base - 10
        B = [(sx_ + (b[0] - sx_) * k, sy_ + (b[1] - sy_) * k, b[2] * k, b[3] * k) + tuple(b[4:]) for b in B]
    return B


# ------------------------------------------------------------------ the vessel's shards
# polygons on the whole cabinet (cell coordinates relative to the front's top-left corner fx0, y0), where each shard
# floats (dx, dy) and, after the death, where it lies on the floor (x relative to fx0, its bottom on the floor)
SHARDS = [
    dict(poly=[(-6, -4), (10, -4), (13, 2), (9, 5), (11, 10), (2, 13), (-2, 9), (-6, 6)], off=(-7, -8), floor=-12),
    dict(poly=[(40, -4), (55, -4), (55, 7), (51, 11), (46, 7), (41, 9), (39, 2)], off=(10, -10), floor=50),
    dict(poly=[(2, 20), (12, 19), (15, 24), (11, 28), (6, 31), (2, 27)], off=(-13, 12), floor=-4, reel=True),
    dict(poly=[(44, 51), (53, 49), (53, 57), (48, 60), (45, 56)], off=(14, 4), floor=58),
]


def poly_mask(shape, pts):
    """Even-odd fill of a polygon (cell coordinates, no margin) on an array of `shape`."""
    H, W = shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    xx, yy = xx + 0.5, yy + 0.5
    m = np.zeros((H, W), bool)
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        if y0 == y1:
            continue
        cond = ((y0 <= yy) & (yy < y1)) | ((y1 <= yy) & (yy < y0))
        xi = x0 + (yy - y0) * (x1 - x0) / (y1 - y0)
        m ^= cond & (xx < xi)
    return m


def shard_layer(cab, fx0, y0, P, ph, k, base, jolt=0, which=None):
    """The floating shards of the cabinet: cut out of the whole cabinet (`cab`, a cell array), each moved out by its
    own offset and bobbing a pixel on its own beat (translations only: nothing turns); after the death they lie on
    the floor. Each cut edge gets a darker lower-right side (its thickness) and the ink line."""
    lyr = part()
    M = Cell.M
    for i, sd in enumerate(SHARDS):
        if which is not None and i not in which:
            continue
        pts = [(fx0 + x, y0 + y) for x, y in sd["poly"]]
        m = poly_mask(cab.shape, pts) & (cab[..., 3] > 0)
        ys, xs = np.nonzero(m)
        if not len(ys):
            continue
        piece = np.zeros_like(cab)
        piece[m] = cab[m]
        ins = (cab[..., :3] == INK).all(-1) & m       # the cabinet's own ink inside a shard stays
        edge_ = m & ~np.roll(m, -1, 0) | m & ~np.roll(m, -1, 1)
        piece[edge_ & ~ins] = (*P["sh2"], 255)
        sgn = -1 if sd["off"][0] < 0 else 1
        if k >= 0.75:
            dx_ = sd["off"][0] + sgn * jolt
            dy_ = sd["off"][1] + (0, 1, 1, 0)[(ph + i) % 4] - jolt
        else:                                          # dropped: on the floor beside the vessel
            fall = min(1.0, (0.75 - k) / 0.33)
            dx_ = int(round(sd["off"][0] + (fx0 + sd["floor"] - xs.min() - sd["off"][0]) * fall))
            dy_ = int(round(sd["off"][1] + (base - 1 - ys.max() - sd["off"][1]) * fall))
        sub = piece[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        over(lyr, outline(np.pad(sub, ((1, 1), (1, 1), (0, 0)))), xs.min() + dx_ + M - 1, ys.min() + dy_ + M - 1)
        if sd.get("reel") and k >= 0.75:              # a tape reel hanging off this shard on its tape
            rl = part()
            tx, ty = fx0 + 7 + dx_, y0 + 30 + dy_
            sway = (0, 1, 0, -1)[ph % 4]
            hx, hy = tx - 2 + sway, ty + 12
            for (x_, y_) in bezier((tx, ty), (tx - 3, ty + 6), (hx, hy - 5), 16):
                px(rl, x_, y_, TAPE)
            loose_reel(rl, hx, hy, ph * 25, P)
            over(lyr, outline(rl))
    return lyr


def clamp_c(a, x, y, s, h=15, jaw=6):
    """B.U.D.D.Y. 2.0's C-clamp biting the mass's edge at (x, y): a 3 px spine outside the edge, two 3 px jaws
    reaching `jaw` px in, a light top-left edge, a dark lower-right one, a screw handle and two bolts. s = +1 on the
    left edge (jaws point right), -1 on the right."""
    sx0 = x - s * 5                                    # the spine's outer column
    sxa, sxb = sorted((sx0, sx0 + s * 2))
    ya, yb = y - h // 2, y + h // 2
    jx0, jx1 = sorted((sx0, x + s * jaw))
    rect(a, sxa, ya, sxb, yb, BR_BODY)
    for yj in (ya, yb - 2):
        rect(a, jx0, yj, jx1, yj + 2, BR_BODY)
        rect(a, jx0, yj, jx1, yj, BR_HI)
        rect(a, jx0, yj + 2, jx1, yj + 2, BR_SH)
        px(a, x + s * jaw, yj + 1, (236, 244, 240))                # the bolt at its tip
    rect(a, sxa, ya, sxa, yb, BR_HI if s > 0 else BR_SH)
    rect(a, sxb, ya + 1, sxb, yb, BR_SH if s > 0 else BR_HI)
    rect(a, sx0 - s * 3, y - 1, sx0 - s, y + 1, BR_BODY)              # the screw's handle
    rect(a, sx0 - s * 3, y - 1, sx0 - s, y - 1, BR_HI)
    rect(a, sx0 - s * 4, y - 3, sx0 - s * 4, y + 3, BR_BODY)
    px(a, sx0 - s * 4, y - 3, BR_HI)


def clamp_top(a, x, y, w=13, jaw=5):
    """A clamp biting the crown from above: a 3 px bar, two jaws reaching down `jaw` px."""
    rect(a, x - w // 2, y - 2, x + w // 2, y, BR_BODY)
    rect(a, x - w // 2, y - 2, x + w // 2, y - 2, BR_HI)
    rect(a, x - w // 2, y, x + w // 2, y, BR_SH)
    for xj in (x - w // 2, x + w // 2 - 2):
        rect(a, xj, y, xj + 2, y + jaw, BR_BODY)
        rect(a, xj, y, xj, y + jaw, BR_HI)
        rect(a, xj + 2, y + 1, xj + 2, y + jaw, BR_SH)
        px(a, xj + 1, y + jaw, (236, 244, 240))
    rect(a, x - 1, y - 5, x + 1, y - 3, BR_BODY)                     # the screw's handle
    rect(a, x - 1, y - 5, x + 1, y - 5, BR_HI)


def teal_cable(a, pts):
    """A 3 px teal cable with a light ridge on top and a dark underside."""
    for i in range(len(pts) - 1):
        thick(a, pts[i], pts[i + 1], 3, BR_BODY)
    for (x_, y_) in pts:
        px(a, x_, y_ - 1, BR_HI)
        px(a, x_, y_ + 1, BR_SH)


def own(out_owner, lyr, idx):
    out_owner[lyr[..., 3] > 0] = idx


def burst_frame(m, stage=0, **p):
    """Phase 2 (the rack shattered) and phase 3 (migration). Phase 2: of the cabinet only a jagged lower shell is left
    (the lower door with the power switch, the plinth with its hatch, a stub of the side) and four shards floating
    apart (the header's two halves with their lamps, a piece of the window with a reel hanging off it on its tape, a
    piece of the vented door); the mass stands in the shell and fills the cell: near-black violet lobes that writhe
    frame to frame, two pseudopods, drips over the shell's torn lip. Phase 3: the mass has swallowed the shards (a
    corner of the plinth pokes out of it), and B.U.D.D.Y. 2.0's teal clamps bite into it, cables out, a progress bar."""
    g = p.get
    CW, G, M = Cell.W, Cell.GROUND, Cell.M
    P = pal(stage)
    clamp = m.look == "clamp"
    front = g("front", False)
    dx, hop = g("dx", 0), g("hop", 0)
    FW, SD = 54, (0 if front else 8)
    xl = (CW // 2 - 27 if front else 10) + dx
    fx0, fx1 = xl + SD, xl + SD + FW - 1
    fc = (fx0 + fx1) // 2
    base = G - hop
    yb = base - 7
    y0 = yb - 82
    ph = g("ph", 0)
    k = g("k", 1.0)
    sw = g("swell", 0)
    rear = g("rear", 0)
    cx = fc + (2 if not front else 0)

    # --- the vessel: the whole dozing cabinet (no lamp: it blew out), then cut down to its jagged lower shell
    cab = cabinet_frame(Cab("doze"), stage, shell=True, no_whip=True, front=front, dx=dx, hop=hop, lamp="none",
                        leds=g("leds", "awake"), ledk=ph, stopped=True, door=g("door", 0), pilot=g("pilot", True),
                        hatch=g("hatch", 0), _tag=p.get("_tag", "?"))
    H_, W_ = cab.shape[:2]
    show_shell = (not clamp) or k < 0.75
    yy_, xx_ = np.mgrid[0:H_, 0:W_]
    # the torn top edge: a few long breaks (a polyline across the front), not a row of teeth
    cut_pts = [(-9, 64), (-1, 68), (7, 73), (13, 70), (21, 76), (26, 74), (33, 78), (40, 74), (46, 79), (52, 76), (56, 79)]
    xs_ = np.arange(W_)
    ycut = np.round(np.interp(xs_, [fx0 + u for u, _ in cut_pts], [y0 + v for _, v in cut_pts])).astype(int)
    if g("door", 0):                                  # (the death: the lower door drops open, the power switch shows whole)
        ycut[fx0 + 3:fx1 - 2] = np.minimum(ycut[fx0 + 3:fx1 - 2], y0 + 66)
    keep = yy_ >= ycut[None, :]
    shell = np.zeros_like(cab)
    shell[keep] = cab[keep]
    lip = keep & ~np.roll(keep, 1, 0) & (shell[..., 3] > 0)          # the torn edge: a dark break, a light lip
    shell[lip] = (*P["hi"], 255)
    under = np.roll(lip, 1, 0) & (shell[..., 3] > 0)
    shell[under & ~(shell[..., :3] == INK).all(-1)] = (*P["sh2"], 255)
    shell = outline(shell)

    layers = []                                        # (z, layer on the margin canvas, owner: 1 mass, 2 vessel, 3 other)
    big = lambda a_: np.pad(a_, ((M, M), (M, M), (0, 0)))
    if show_shell:
        layers.append((14, big(shell), 2))

    # --- the mass
    blobs = god_blobs(cx, base, ph, sw, rear, k, clamp, front)
    clamps = []
    if clamp and k >= 0.75:                            # the clamps' bite: the mass bulges out between the jaws
        mk0, _ = metaball(part().shape, blobs)
        row = lambda y: np.nonzero(mk0[int(y) + M])[0] - M
        yl, yr = base - 56, base - 48
        lx_, rx_ = int(row(yl).min()) + 2, int(row(yr).max()) - 2
        clamps = [(lx_, yl, 1), (rx_, yr, -1)]
        for (x_, y_, s_) in clamps:
            blobs.append((x_ - s_ * 2, y_, 3, 4))
        col_ = np.nonzero(mk0[:, cx + M])[0]
        clamps.append((cx, int(col_.min()) - M + 3, 0))
    mk, fld = metaball(part().shape, blobs)
    mass = part()
    if k > 0.02 and mk.any():
        din = god_paint(mass, mk, fld, base, ox=cx, oy=base)
        surface_lobes(mass, mk, din, cx, base, ph, k, rear)
        if k >= 0.75:
            for (fx_, fy_, n) in ((-10, -74, 4), (11, -52, 3), (-4, -34, 5)):     # three dim sealed folds, never a pair
                fold(mass, mk, cx + fx_, base + fy_ - rear // 3, n)
        inside = lambda x, y: 0 <= int(y) + M < mk.shape[0] and 0 <= int(x) + M < mk.shape[1] and mk[int(y) + M, int(x) + M]
        for j in range(4):                             # a few dim bubbles rising through it
            bx = cx + (-13, 8, -2, 15)[j]
            by = base - 20 - ((ph * 5 + j * 13) % 52)
            r = 1 + (j + ph) % 3
            if all(inside(bx + u, by + v) for u, v in ((0, 0), (r + 1, 0), (-r - 1, 0), (0, r + 1), (0, -r - 1))):
                ring(mass, bx, by, r, G_BUB, step=10)
                px(mass, bx - (r + 1) // 2, by - (r + 1) // 2, G_BUB_HI)
        layers.append((12, outline(mass), 1))
        if show_shell and k >= 0.75:                   # drips over the shell's torn lip
            dr = []
            for (ux, ln, wd) in ((fx0 + 4, 5 + ph % 2, 8), (fc + 3, 2 + (ph + 1) % 3, 4), (fx1 - 3, 4 + (ph + 2) % 3, 7)):
                y_ = int(ycut[max(0, ux - wd):ux + wd].min())  # (ycut: cell rows by cell column)
                dr += [(ux, y_ + 1, wd, 4), (ux + (1 if ux < fc else -1), y_ + 3 + ln // 2, wd * 0.6, 2 + ln // 2)]
            dm, dfld = metaball(part().shape, dr)
            drip = part()
            god_paint(drip, dm, dfld, base, stars=False)
            layers.append((16, outline(drip), 1))

    # --- the shards: floating apart (phase 2), swallowed (phase 3: a corner of the plinth pokes out)
    if not clamp or k < 0.75:
        layers.append((30, shard_layer(cab, fx0, y0, P, ph, k, base, jolt=g("jolt", 0)), 2))
    elif not front:
        corner = np.zeros_like(cab)
        cm = poly_mask(cab.shape, [(xl - 1, base + 1), (xl + 9, base + 1), (xl + 13, base - 6), (xl + 4, base - 9), (xl - 1, base - 6)])
        cm &= cab[..., 3] > 0
        corner[cm] = cab[cm]
        corner[cm & ~np.roll(cm, 1, 0)] = (*P["hi"], 255)
        layers.append((18, outline(big(corner)), 2))

    # --- a pseudopod (set D; at rest a lobe lying on the floor)
    pod = g("pod", "rest")
    if not front and k > 0.55 and pod:
        wb = (cx + 28, base - 6)
        wpath = dict(
            rest=[wb, (cx + 33, base - 2), (cx + 38, base - 3)],
            lift1=[wb, (cx + 38, base - 4), (CW - 10, base - 18)],
            lift2=[wb, (cx + 42, base - 8), (CW - 11, base - 38)],
            lift3=[wb, (cx + 44, base - 22), (CW - 16, base - 60)],
            slam=[wb, (cx + 38, base), (CW - 6, base - 3)],
            lie=[wb, (cx + 38, base - 3), (CW - 7, base - 3)],
            back=[wb, (cx + 34, base), (CW - 15, base - 3)],
        )[pod]
        pts = bezier(*wpath, 18)
        n = len(pts)
        dsc = [(x_, y_ - (1 if pod == "lie" and (i // 4) % 2 and i > 5 else 0), 5.5 - 2.6 * i / (n - 1),
                5.0 - 2.6 * i / (n - 1)) for i, (x_, y_) in enumerate(pts)]
        dsc.append((pts[-1][0] - 1, pts[-1][1], 3.6, 3.4))
        pm, pfld = metaball(part().shape, dsc)
        pl = part()
        god_paint(pl, pm, pfld, base, ox=cx, oy=base)
        layers.append((52 if pod.startswith("lift") else 13, outline(pl), 1))

    # --- B.U.D.D.Y. 2.0's migration: bold teal clamps bitten into the mass, cables, a small progress bar
    LAST["grip"] = (cx + 1, base - 86 - rear)
    if clamps:
        cl = part()
        (lx_, yl, _), (rx_, yr, _), (tx_, ty_, _) = clamps
        teal_cable(cl, bezier((lx_ - 9, yl), (lx_ - 12, yl + 30), (lx_ - 4, base - 1), 26))
        teal_cable(cl, bezier((rx_ + 9, yr), (rx_ + 13, yr + 24), (rx_ + 4, base - 1), 26))
        for (px_, s_) in ((lx_ - 4, -1), (rx_ + 4, 1)):              # their plugs in the floor
            rect(cl, px_ - 2, base - 2, px_ + 2, base, BR_SH)
            rect(cl, px_ - 2, base - 2, px_ + 2, base - 2, BR_HI)
        bx0, bx1, by0, by1 = 3, 25, 4, 10                              # the progress bar (no digits), top left
        teal_cable(cl, bezier((tx_, ty_ - 5), (tx_ - 10, by0 - 2), (bx1, (by0 + by1) // 2), 20))
        clamp_c(cl, lx_, yl, 1)
        clamp_c(cl, rx_, yr, -1)
        clamp_top(cl, tx_, ty_)
        prog = g("prog", 0.3)
        rect(cl, bx0, by0, bx1, by1, BR_SH)
        rect(cl, bx0, by0, bx1, by0, BR_HI)
        rect(cl, bx0 + 1, by0 + 1, bx1 - 1, by1 - 1, (16, 24, 32))
        fill_ = bx0 + 1 + int(round((bx1 - bx0 - 2) * prog))
        if fill_ > bx0 + 1:
            rect(cl, bx0 + 1, by0 + 1, fill_, by1 - 1, BR_BODY)
            rect(cl, bx0 + 1, by0 + 1, fill_, by0 + 1, BR_HI)
        layers.append((40, outline(cl), 3))

    LAST["head_bottom"] = base - 92                    # (the death glitch keeps the crown whole)
    LAST["hands"] = {"a": LAST["grip"], "b": LAST["grip"]}

    out = part()
    owner = np.zeros(out.shape[:2], np.uint8)
    core = np.zeros(out.shape[:2], bool)
    for z, lyr, who in sorted(layers, key=lambda q: q[0]):
        over(out, lyr)
        own(owner, lyr, who)
        core |= lyr[..., 3] > 0
    cell_ = lambda a_: a_[M:M + Cell.H, M:M + CW]
    LAST["share"] = dict(mass=int((cell_(owner) == 1).sum()), vessel=int((cell_(owner) == 2).sum()),
                         other=int((cell_(owner) == 3).sum()))
    fx = part()
    for where in g("pops", []):                        # bubbles bursting on its skin
        at = dict(top=(cx + 2, base - 90 - rear), left=(cx - 26, base - 66), right=(cx + 27, base - 60),
                  low=(cx - 6, base - 22), belly=(cx + 9, base - 40))[where]
        pop(fx, at[0], at[1], 3, big=where == "top")
    pulse = g("pulse", 0)                              # set E: the mass swells, rings go out of it (the upper half)
    for kk in range(pulse):
        rx_, ry_ = 40 + 3 * kk, 46 + 4 * kk
        col = (255, 255, 255) if kk == pulse - 1 else (200, 176, 255)
        for tt in range(180, 361, 3):
            X = cx + int(round(rx_ * math.cos(math.radians(tt))))
            Y = base - 52 + int(round(ry_ * math.sin(math.radians(tt))))
            if 1 <= X < CW - 1 and Y >= 0:
                px(fx, X, Y, col)
    for th_ in g("things", []):
        over(fx, THINGS[th_["kind"]](fc + th_["x"], G + th_["y"], **th_["kw"]))
    over(out, fx)
    contour(out, core, g("tell", None))
    return fit(out, f"azathoth-burst-{m.look}-c{stage} {p.get('_tag', '?')}")


class Burst:
    def __init__(self, look):
        self.look, self.name = look, "azathoth-burst-" + look

    def frame(self, stage=0, **p):
        im = burst_frame(self, stage, **p)
        SHARE[(self.look, stage, p.get("_tag", "?"))] = LAST.get("share")
        return im


SHARE = {}                                             # (look, stage, frame tag) -> pixels of mass / vessel / other


GODPUFF = (150, 120, 226)


def burst_rows(look):
    """The awake (shattered) and clamped (migration) sheets: the same 17 rows and five sets as the dozing rack, but
    the mass does the tell. A "heard you": it jerks, its crown lobe rears up, the shards jolt, bubbles burst; B the
    snore: it swells and rattles, bubbles burst and throw packets; C callers: the hatch in the shell's plinth opens
    (phase 3: out of the puddle), a coiled cord rises; D a pseudopod lifts and slams along the floor; E the mass swells
    and rings go out of it. The lobes writhe in every frame (`ph`)."""
    clamp = look == "clamp"
    P_ = lambda k: dict(prog=0.22 + 0.06 * k) if clamp else {}
    f = lambda **k: w(**{**P_(k.pop("pk", 0)), **k})
    rattle = lambda k=0: LN(((-40, -70 + k, 3, True), (-40, -52 - k, 4, True), (-40, -34, 2, True),
                             (40, -72 + k, 3, True), (40, -54 - k, 4, True), (40, -36, 2, True)), col=(200, 176, 255))
    jerk = lambda k=0: LN(((-44, -86, 4 + k, False), (-45, -66, 5 + k, False), (-44, -46, 4 + k, False), (-45, -26, 3 + k, False)),
                          col=(200, 186, 236))
    impact = lambda: LN(((38, -64, 4, False), (40, -56, 5, False), (38, -48, 3, False)), col=(255, 255, 255))
    vpuff = lambda y=-104: PUFF(((-4, y, 2), (-2, y - 3, 2), (-5, y - 6, 1)), col=GODPUFF)
    cy = -6 if clamp else -4                           # (the cord: out of the hatch, or out of the puddle)
    rows = dict(
        idle=[f(ph=i, pk=i, swell=(0, 0, 1, 0)[i]) for i in range(4)],
        walk=[f(ph=i, pk=i % 4, dx=(0, 0, 1, 0, 0, -1)[i], swell=(0, 1, 1, 0, 0, 1)[i]) for i in range(6)],
        windup=[f(dx=2, ph=1, rear=3, swell=1, jolt=1),
                f(dx=3, ph=2, rear=6, swell=1, jolt=1, things=[jerk()]),
                f(tell="shot", dx=3, ph=3, rear=8, swell=2, jolt=2, things=[jerk(1)])],
        attack=[f(dx=3, ph=0, rear=-2, swell=2, jolt=2, pops=["top", "left"]),
                f(dx=2, ph=1, swell=1, pops=["right"]),
                f(dx=1, ph=2, things=[vpuff()])],
        hit=[f(dx=-2, swell=-1, ph=1, jolt=1, things=[impact()]), f(dx=-1, ph=2)],
        surprised=[f(hop=2, dx=-2, swell=2, rear=4, jolt=2, pops=["top"],
                     things=[LN(((-30, -104, 3, True), (32, -104, 3, True)))]),
                   f(dx=-2, swell=1, rear=2, ph=1),
                   f(ph=2, swell=-1, things=[PT("swirl", -2, -100)]),
                   f(ph=3, swell=1, rear=3),
                   f(hop=1, ph=0, swell=3, rear=6, jolt=2, pops=["top", "left", "right"],
                     things=[LN(((-42, -80, 3, False), (44, -82, 3, False), (-38, -100, 2, True), (38, -100, 2, True)),
                                col=(255, 255, 255))])],
        windup_b=[f(dx=-1, swell=1, ph=1), f(dx=1, swell=0, ph=2, things=[rattle()]),
                  f(tell="shot", dx=-2, swell=2, ph=3, things=[rattle(1)])],
        attack_b=[f(dx=1, swell=2, ph=0, pops=["left", "right"],
                    things=[PT("packets", -40, -62, pts=((0, 0), (-1, 10), (81, -4), (80, 8))), rattle()]),
                  f(swell=1, ph=1, pops=["belly"], things=[PT("packets", -40, -66, pts=((-2, 2), (83, 2)))]),
                  f(swell=0, ph=2, things=[PUFF(((-38, -60, 2), (-40, -63, 1)), col=GODPUFF)])],
        windup_c=[f(ph=1, hatch=1, pops=["low"]), f(ph=2, hatch=2, things=[PT("cord", 0, cy, n=3)]),
                  f(tell="soft", ph=3, hatch=3, swell=1, things=[PT("cord", 0, cy, n=6),
                                                                 LN(((-10, -20, 2, True), (9, -20, 2, True), (-12, -16, 2, False), (10, -16, 2, False), (-1, -24, 2, True)))])],
        attack_c=[f(ph=0, hatch=3, swell=1, things=[LN(((-16, -2, 6, False), (22, -2, 6, False), (-14, -6, 4, False), (22, -6, 4, False)),
                                                       col=(220, 200, 255)), PT("cord", 0, cy, n=8)]),
                  f(ph=1, hatch=2, things=[PT("cord", 0, cy, n=3)]),
                  f(ph=2, things=[PUFF(((4, -6, 2), (8, -8, 1)), col=GODPUFF)])],
        windup_d=[f(pod="lift1", ph=1), f(pod="lift2", ph=2, dx=-1),
                  f(tell="body", pod="lift3", ph=3, dx=-1, swell=1, things=[PUFF(((37, -4, 2), (41, -6, 1)), col=GODPUFF)])],
        attack_d=[f(pod="slam", ph=0, dx=1, things=[PT("arc", 27, -24, r=20, a0=-95, a1=-5, col=(226, 214, 255), dim=(150, 130, 210)),
                                                    PT("stars", 38, -7, pts=((0, 0), (10, -2)), col=POP),
                                                    PUFF(((32, -6, 2), (42, -7, 2), (45, -5, 1), (37, -9, 1)), col=GODPUFF),
                                                    LN(((34, -3, 3, False), (40, -3, 4, False)), col=(255, 255, 255))]),
                  f(pod="lie", ph=1, things=[PT("stars", 40, -5, pts=((0, 0),), col=POP)]),
                  f(pod="back", ph=2, things=[PUFF(((36, -3, 2), (40, -5, 1)), col=GODPUFF)])],
        windup_e=[f(pulse=1, swell=1, ph=1), f(pulse=2, swell=2, ph=2),
                  f(tell="shot", pulse=3, swell=3, ph=3, rear=2)],
        attack_e=[f(pulse=4, swell=3, ph=0, rear=2, pops=["top", "left", "right", "belly"]), f(pulse=2, swell=1, ph=1),
                  f(ph=2, things=[vpuff()])],
        turn=[f(front=True, ph=1, pk=1)],
    )
    # death: the mass flares, then sinks back into its vessel (phase 3: it lets go of the shards it swallowed, the
    # clamps fall away); the shards drop to the floor; the lower door drops open on the power switch
    rows["death_poses"] = [
        f(hop=1, swell=3, rear=6, ph=1, jolt=2, pops=["top", "left", "right"]),
        f(k=0.7, door=1, ph=2, pk=2),
        f(k=0.42, door=2, ph=3, leds="doze", pk=1),
        f(k=0.18, door=3, ph=0, leds="off"),
        f(k=0.0, door=3, leds="off", things=[vpuff(-70)]),
        f(k=0.0, door=3, leds="off", things=[PUFF(((-5, -76, 2), (-3, -80, 1), (-6, -81, 1)), col=(176, 170, 180))]),
    ]
    rows["jolt"] = rows["death_poses"][0]
    rows["tells"] = dict(windup="shot", windup_b="shot", windup_c="soft", windup_d="body", windup_e="shot")
    rows["aim"] = dict(A=("grip", None), B=("grip", None), C=("grip", None), D=("grip", None), E=("grip", None))
    return rows


def install():
    B.THINGS.update(THINGS_AZ)
    B.FX.update({"packets", "cord"})


def clear_edges(sheet, cell):
    """The game draws a rim round a sprite, so no frame may touch its own left or right column
    (tests/unit/test_v14_art.gd): whatever still reaches column 0 or the last one (an effect at the cell's edge) is
    cleared, and the pixel next to it that is left bare becomes ink, so the outline stays closed."""
    CW, CH = cell
    out = sheet.copy()
    for c in range(out.shape[1] // CW):
        x0 = c * CW
        for col, nb in ((x0, x0 + 1), (x0 + CW - 1, x0 + CW - 2)):
            hit = out[:, col, 3] > 0
            if not hit.any():
                continue
            out[hit, col] = 0
            bare = hit & (out[:, nb, 3] > 0)
            out[bare, nb] = (*INK, 255)
    return out


def ghost_free_check(sheet, cell):
    """Count the pixels under the game's glow rule per row (only the c3 lamp should have any)."""
    CW, CH = cell
    out = {}
    for r in range(sheet.shape[0] // CH):
        n = int(is_glow(sheet[r * CH:(r + 1) * CH]).sum())
        if n:
            out[r] = n
    return out


def main():
    install()
    meta = {}
    THEME_ = B.THEME
    strips = {}
    for look, base in (("doze", "boss-azathoth"), ("awake", "boss-azathoth-awake"), ("clamp", "boss-azathoth-clamped")):
        set_cell(*CELL)
        if look == "doze":
            rows, m = rows_for(look), Cab(look)
        else:                                        # (lore §22: the rack bursts; migration)
            rows, m = burst_rows(look), Burst(look)
        for st in (0, 3):
            anchors = {}
            sh = make_sheet(base, CELL, NROWS, st, m, rows, anchors)
            if st == 3:
                sh = R.finish(sh, st, CELL)
            sh = clear_edges(sh, CELL)
            name = base + ("-c3" if st else "")
            B.save(sh, THEME_ / "anim" / f"{name}.png")
            meta[name] = dict(size=[sh.shape[1], sh.shape[0]], aim=anchors, glow_px=ghost_free_check(sh, CELL))
            if look == "doze":
                strips[st] = sh[0:CELL[1], 0:4 * CELL[0]]
    for st, s in strips.items():                     # the plain strip for the `sprite` field: the 4 idle frames
        B.save(s, THEME_ / "characters" / f"boss-azathoth{'-c3' if st else ''}.png")
    for wn in WARN:
        print("  !", wn)
    print(json.dumps(meta, indent=1))
    if len(sys.argv) > 1:                            # (a path: the run's numbers for azathoth_check.py)
        Path(sys.argv[1]).write_text(json.dumps(meta, indent=1) + "\n")
    return meta


if __name__ == "__main__":
    main()
