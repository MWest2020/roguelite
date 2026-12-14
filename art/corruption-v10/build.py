#!/usr/bin/env python3
"""v0.10 variants drawn by code over the Theme B sprites (no image model):

1. `<name>-c1.png` for the three floor-4 enemies (De Engagementboer, De Merkambassadeur, De
   Ringlamp): the subtle corruption stage, made exactly like art/corruption/build.py makes c1 (its
   functions and its build_variant, with SPECS for the new sprites): a grey-green pallor on the
   skin, the teal eyes brighter, one small eye-like teal glint, one tiny teal-grey tentacle tip that
   wriggles a pixel per frame. De Ringlamp is an object: a faint sea-green patina instead.
2. `boss-purpose-grijs.png`: De Chief Purpose Officer's "1 July" phase. Only the rainbow pixels
   (art/characters/build.py RAINBOW, the scarf and the lanyard) turn into flat greys, light stripes
   to light greys and dark to dark; every other pixel stays. Same size as boss-purpose.png.
3. `npc-kantine-e1/e2/e3.png`: the canteen host's eldritch stages (Mark: "Canteen lady ... may
   show Eldritch characteristics later on"; subtle first). She is not possessed: no teal until e3.
   e1 one small violet-grey tentacle tip curling out from under the apron hem; e2 adds two small
   extra eyes like her own (cheek, forehead under the hairnet) and tentacle-like fingertips on the
   tray hand; e3 three tentacles under the apron, all her eyes glowing faintly teal and void violet,
   a tiny starry void patch on the apron. Still smiling, still the tray. No gore, no teeth.
   The parts are drawn on frame 0's grid and moved with the same walk cycle as the sprite
   (art/characters/build.py walk_frames: the body above the knee bobs up in frame 2, the left lower
   leg lifts 3 px in frame 1, the right in frame 3), so they stay attached; same frame size (31x44).
4. Previews for Mark: docs/images/v0.10/floor4.png and docs/images/v0.10/kantine.png.

Run: python3 art/corruption-v10/build.py   (Pillow, numpy)
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CHARS = REPO / "themes" / "b_helpdesk" / "characters"
DOCS = REPO / "docs" / "images" / "v0.10"
FRAMES = 4


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


corr = load_module("corruption_v04", REPO / "art" / "corruption" / "build.py")
chars = load_module("characters_build", REPO / "art" / "characters" / "build.py")

INK = corr.INK
TEAL, TEAL_HI, TEAL_LO = corr.TEAL, corr.TEAL_HI, corr.TEAL_LO
VOID_DEEP, VOID_MID, VOID_HI, STAR = corr.VOID_DEEP, corr.VOID_MID, corr.VOID_HI, corr.STAR
FORBIDDEN = {(255, 46, 136), (255, 159, 28)}
PREVIEW_BG = (59, 69, 88, 255)  # #3B4558

# ---------------------------------------------------------------------------------------------
# 1. c1 for the floor-4 enemies, in art/corruption/build.py's SPECS format (frame-0 coordinates)
# ---------------------------------------------------------------------------------------------
corr.SPECS.update({
    "de-engagementboer": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (6, 2, 22, 17),
        # face and the two hands that hold the phones up (not the burlap seed bag: it is tan too)
        "skin_boxes": [(7, 3, 21, 17), (2, 7, 8, 12), (19, 15, 25, 22)],
        "c1": {
            "eye": (16, 13, "glint"),
            # a tiny tentacle tip out of the left sleeve cuff, under the phone hand
            "tentacle": ([(4, 13), (2, 14), (1, 16)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
    },
    "de-ambassadeur": {
        "kind": "human",
        "relaxed_skin": True,
        "head_box": (5, 1, 20, 18),
        # face, the hand on the sign's stick (not the stick), the arm with the clipboard; not the
        # khaki chinos
        "skin_boxes": [(7, 6, 19, 18), (18, 18, 25, 25), (2, 22, 10, 31)],
        "c1": {
            "eye": (11, 9, "glint"),
            # out of the polo's left sleeve cuff, above the clipboard
            "tentacle": ([(4, 22), (2, 23), (1, 25)], [0.65, 0.55, 0.4], (0.0, 1.0)),
        },
    },
    "de-ringlamp": {
        "kind": "object",
        "no_eye_ring": True,
        "c1": {
            "tint_boxes": [(6, 1, 23, 17)],
            # an eye-like glint on the lamp's ring, at the left
            "eyes": [(8, 9, "glint")],
            # a tentacle tip peeking out from behind the ring, right side
            "tentacle": ([(20, 10), (22, 9), (23, 7)], [0.65, 0.55, 0.4], (1.0, 0.0)),
        },
    },
})
C1_NAMES = ["de-engagementboer", "de-ambassadeur", "de-ringlamp"]


def build_c1():
    out = {}
    for n in C1_NAMES:
        strip = corr.build_variant(n, "c1")
        check(strip, f"{n}-c1")
        strip.save(CHARS / f"{n}-c1.png", optimize=True)
        print("wrote", f"characters/{n}-c1.png", strip.size)
        out[n] = strip
    return out


# ---------------------------------------------------------------------------------------------
# 2. the grey "1 July" boss
# ---------------------------------------------------------------------------------------------
GREY_LT = [(196, 198, 204), (170, 172, 180), (150, 152, 160), (184, 186, 192), (162, 164, 172), (140, 142, 150)]
GREY_DK = [(124, 126, 134), (110, 112, 120), (98, 100, 108), (116, 118, 126), (104, 106, 114), (92, 94, 102)]


def build_grey():
    im = Image.open(CHARS / "boss-purpose.png").convert("RGBA")
    px = np.asarray(im).copy()
    hit = 0
    for i, (lt, dk) in enumerate(chars.RAINBOW):
        for src, dst in ((lt, GREY_LT[i]), (dk, GREY_DK[i])):
            m = (px[..., :3] == np.array(src, np.uint8)).all(2) & (px[..., 3] > 0)
            px[m, :3] = dst
            hit += int(m.sum())
    assert hit > 0, "no rainbow pixels found in boss-purpose.png"
    out = Image.fromarray(px, "RGBA")
    check(out, "boss-purpose-grijs")
    out.save(CHARS / "boss-purpose-grijs.png", optimize=True)
    print("wrote", "characters/boss-purpose-grijs.png", out.size, f"({hit} rainbow pixels greyed)")
    return out


# ---------------------------------------------------------------------------------------------
# 3. the canteen host's eldritch stages
# ---------------------------------------------------------------------------------------------
TENT_GREY = ((158, 146, 186), (112, 100, 146), (70, 60, 98))   # violet-grey (hi, mid, dark)
TENT_DEEP = ((138, 106, 216), (90, 62, 160), (50, 32, 96))
SKIN_HI, SKIN, SKIN_DK = (246, 196, 150), (234, 170, 124), (204, 130, 96)  # her skin tones


def walk_geometry(strip):
    """knee row and mid column, exactly as art/characters/build.py walk_frames computes them."""
    fw = strip.width // FRAMES
    arr = np.asarray(strip)[:, :fw]
    a = arr[..., 3] > 0
    body = np.zeros_like(a)
    body[:-2] = a[:-2]
    rows = np.where(body.any(1))[0]
    top, bottom = rows.min(), rows.max()
    knee = top + int((bottom - top) * 0.74)
    cols = np.where(body[knee:].any(0))[0]
    mid = (cols.min() + cols.max() + 1) // 2
    return knee, mid


def walk_move(layer, k, knee, mid):
    """Moves a frame-0 overlay like the walk cycle moves the body in frame k."""
    h, w, _ = layer.shape
    out = np.zeros_like(layer)
    bob = 1 if k == 2 else 0
    for y in range(h):
        for x in range(w):
            if not layer[y, x, 3]:
                continue
            if y < knee:
                ny = y - bob
            else:
                ny = y - (3 if (x < mid and k == 1) or (x >= mid and k == 3) else 0)
            if 0 <= ny < h:
                out[ny, x] = layer[y, x]
    return out


def over(dst, src):
    m = src[..., 3] > 0
    dst = dst.copy()
    dst[m] = src[m]
    return dst


def kantine_stage(stage, f):
    """The overlay for one stage on frame 0's grid, wriggle phase f. Returns (front, direct) where
    front is an outlined PixelLayer render and direct holds single pixels drawn without outline."""
    h, w = 44, 31
    L = corr.PixelLayer(h, w)
    direct = np.zeros((h, w, 4), np.uint8)

    def px(x, y, c):
        direct[y, x, :3] = c
        direct[y, x, 3] = 255

    sway = (0, 1, 0, -1)[f]
    # e1+: a small tentacle tip curling out from under the apron and skirt hem (her right side)
    if stage >= 1:
        L.draw_tentacle([(18, 34), (20, 35), (21, 37), (20 + sway, 38)], [0.9, 0.75, 0.6, 0.45],
                        TENT_GREY if stage < 3 else TENT_DEEP, frame=0, wiggle=(0.0, 0.0))
    # e2+: tentacle-like fingertips on the tray hand, curling down
    if stage >= 2:
        for i, (x0, y0) in enumerate(((19, 26), (21, 26))):
            s = (0, 1, 0, -1)[(f + i) % 4]
            L.draw_tentacle([(x0, y0), (x0, y0 + 2), (x0 + s, y0 + 3)], [0.55, 0.5, 0.45],
                            ((SKIN_HI), (SKIN), (SKIN_DK)) if stage < 3 else TENT_GREY,
                            frame=0, wiggle=(0.0, 0.0))
    # e3: two more tentacles under the apron (left side and the middle)
    if stage >= 3:
        L.draw_tentacle([(8, 34), (6, 35), (5, 37), (6 - sway, 39)], [0.95, 0.8, 0.6, 0.45], TENT_DEEP,
                        frame=0, wiggle=(0.0, 0.0))
        L.draw_tentacle([(13, 34), (13, 36), (12 + sway, 38)], [0.8, 0.65, 0.45], TENT_GREY,
                        frame=0, wiggle=(0.0, 0.0))
    front = L.render()
    # suckers on the bigger tentacles
    if stage >= 1:
        for x, y in ((20, 36),):
            if front[y, x, 3] and tuple(front[y, x, :3]) != INK:
                front[y, x, :3] = (196, 186, 220)
    # e2: two small extra eyes like her own (white, dark pupil, an ink lid); in e3 they glow
    if stage >= 2:
        glow = stage >= 3
        # forehead, under the hairnet
        px(14, 8, INK)
        px(15, 8, INK)
        px(14, 9, TEAL_HI if glow else (244, 241, 232))
        px(15, 9, VOID_HI if glow else (40, 30, 36))
        # on the cheek (the viewer's left)
        px(9, 13, INK)
        px(10, 13, INK)
        px(9, 14, TEAL if glow else (244, 241, 232))
        px(10, 14, VOID_MID if glow else (40, 30, 36))
    # e3: her own eyes glow faintly (teal, a violet pupil), and a tiny starry void on the apron
    if stage >= 3:
        for x, y, c in ((12, 11, TEAL_HI), (12, 12, TEAL), (18, 11, TEAL_HI), (18, 12, TEAL)):
            px(x, y, c)
        patch = [(14, 28), (15, 28), (13, 29), (14, 29), (15, 29), (16, 29), (14, 30), (15, 30), (16, 30)]
        for x, y in patch:
            c = VOID_HI if (x, y) in ((14, 28), (13, 29)) else (VOID_DEEP if (x, y) in ((16, 30), (16, 29)) else VOID_MID)
            px(x, y, c)
        px(15, 29, STAR)
        if f % 2 == 0:
            px(14, 30, STAR)
    return over(front, direct)


def build_kantine():
    src = Image.open(CHARS / "npc-kantine.png").convert("RGBA")
    fw = src.width // FRAMES
    knee, mid = walk_geometry(src)
    arr = np.asarray(src)
    outs = {}
    for stage in (1, 2, 3):
        strip = np.zeros_like(arr)
        for k in range(FRAMES):
            base = arr[:, k * fw:(k + 1) * fw]
            ov = walk_move(kantine_stage(stage, k), k, knee, mid)
            strip[:, k * fw:(k + 1) * fw] = over(base, ov)
        im = Image.fromarray(strip, "RGBA")
        check(im, f"npc-kantine-e{stage}")
        im.save(CHARS / f"npc-kantine-e{stage}.png", optimize=True)
        print("wrote", f"characters/npc-kantine-e{stage}.png", im.size)
        outs[stage] = im
    return outs


# ---------------------------------------------------------------------------------------------
# helpers and previews
# ---------------------------------------------------------------------------------------------

def check(im, name):
    px = np.asarray(im)
    for c in FORBIDDEN:
        assert not ((px[..., :3] == c).all(2) & (px[..., 3] > 0)).any(), f"{name}: reserved colour {c}"


def frame0(path_or_im):
    im = path_or_im if isinstance(path_or_im, Image.Image) else Image.open(path_or_im).convert("RGBA")
    fw = im.width // FRAMES
    return im.crop((0, 0, fw, im.height))


def row_preview(groups, out, scale=4, pad=6, gap=3):
    """groups: list of lists of images (frame 0), each group side by side, groups apart."""
    H = max(i.height for g in groups for i in g) + 2 * pad
    W = pad + sum(sum(i.width for i in g) + gap * (len(g) - 1) + pad * 2 for g in groups)
    can = Image.new("RGBA", (W, H), PREVIEW_BG)
    x = pad
    for g in groups:
        for i in g:
            can.alpha_composite(i, (x, H - pad - i.height))
            x += i.width + gap
        x += pad * 2 - gap
    can = can.resize((W * scale, H * scale), Image.Resampling.NEAREST)
    DOCS.mkdir(parents=True, exist_ok=True)
    can.save(out, optimize=True)
    print("wrote", out.relative_to(REPO), can.size)


def main():
    c1 = build_c1()
    grey = build_grey()
    kant = build_kantine()
    # floor 4: each enemy next to its c1, then the boss in colour next to the grey boss
    groups = [[frame0(CHARS / f"{n}.png"), frame0(c1[n])] for n in C1_NAMES]
    groups.append([frame0(CHARS / "boss-purpose.png"), frame0(grey)])
    row_preview(groups, DOCS / "floor4.png")
    row_preview([[frame0(CHARS / "npc-kantine.png")] + [frame0(kant[s]) for s in (1, 2, 3)]],
                DOCS / "kantine.png", gap=6)


if __name__ == "__main__":
    main()
