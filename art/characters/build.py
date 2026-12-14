"""Build the Theme B character sprites (direction A) for the 480x270 game grid.

Source: the approved model sheets' three-quarter view (art/model-sheets/raw/, provenance there).
Steps, all on the real grid, no image model involved:
  1. cut the three-quarter view out of the flat background;
  2. reduce it to gameplay height with a palette-mode filter: every game pixel takes the most
     common colour of its source block from the character's own 28-colour palette (dark lines
     weighted up), so colours stay the sheet's colours instead of averaged mud;
  3. keep the signal details a plain reduction loses: the possessed teal of eyes and earpieces
     (enemies) and the player's orange lanyard, whenever a block holds enough of them;
  4. a 1-pixel ink outline and a 1-pixel rim of light on the top-left edges (light from the top
     left, style guide §10), so the silhouette reads on the carpet;
  5. hand edits per character (EDITS: pixel, colour), the clean-up pass on the grid;
  6. a clean-up of single-pixel noise (clean(): an interior pixel whose neighbours mostly share
     one similar colour takes it), then near-black clothing lifted towards charcoal violet
     (lift_darks, enemies only) so suits separate from the dark carpet, both before the outline;
  7. a firmer dithered floor shadow and a 4-frame step cycle (pose, left leg lifted, passing
     with a 1-pixel bob, right leg lifted), side by side in one strip.
Run: python3 art/characters/build.py   (needs Pillow and numpy)
Writes: themes/b_helpdesk/characters/<name>.png (strip of FRAMES frames) and art/characters/preview.png.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

S = Path(__file__).resolve().parent
REPO = S.parent.parent
sys.path.insert(0, str(REPO / "art" / "style-frames"))
from compose import blobs_x  # noqa: E402

OUT = REPO / "themes" / "b_helpdesk" / "characters"
INK = (20, 18, 28)
TEAL = (45, 226, 196)
TEAL_HI = (190, 255, 240)
ORANGE = (255, 159, 28)
FRAMES = 4

# name, raw turnaround, height in game pixels (outline excluded), signal colours to keep
# v0.2 (Mark's playtest of 4 Dec 2026: "enemies mogen meer dezelfde stijl als main character"):
# the enemies come from the ms2-* sheets, drawn by agy in the player's stocky proportions with the
# player's sheet as the style reference; the bosses and familiars are new (provenance.yml).
CHARS = [
    ("speler", "ms-player-v2", 40, ["orange"]),
    ("de-klant", "ms2-klant", 40, ["teal"]),
    ("de-projectmanager", "ms2-pm", 42, ["teal"]),
    ("de-scrum-master", "ms2-scrum", 41, ["teal"]),
    ("de-stagiair", "ms2-stagiair", 38, ["teal"]),
    ("boss-manager", "ms2-boss-manager", 60, ["teal"]),
    ("boss-hr", "ms2-boss-hr", 58, ["teal"]),
    ("snort", "ms2-snort", 22, []),
    ("snorkast", "ms2-snorkast", 24, []),
    # v0.3 (Mark's playtest of 4 Dec 2026: "no new enemies, no new bosses"): five new enemies and
    # five new bosses, drawn by agy with the player's sheet as the style reference.
    ("de-printer", "ms3-printer", 30, ["teal"]),
    ("de-recruiter", "ms3-recruiter", 40, ["teal"]),
    ("de-influencer", "ms3-influencer", 40, ["teal"]),
    ("de-consultant", "ms3-consultant", 41, ["teal"]),
    ("de-melding", "ms3-melding", 18, ["teal"]),
    ("boss-kater", "ms3-boss-kater", 60, ["teal"]),
    ("boss-ambitie", "ms3-boss-ambitie", 60, ["teal"]),
    ("boss-klant", "ms3-boss-klant", 60, ["teal"]),
    ("boss-printer", "ms3-boss-printer", 68, ["teal"]),
    ("boss-cthulhu", "ms3-boss-cthulhu", 104, ["teal"]),
    # v0.4 (Mark's playtest of 5 Dec 2026: "meer enemies, interacties tussen enemies", "congregation
    # rooms of the greats, elder"): three new roles that clash with the others, and three elder
    # Greats for the congregation rooms after floor 8, drawn by agy with the player's sheet (and,
    # for the Greats, De Manager's sheet) as the reference. Options: float (no legs: a 1-pixel
    # hover bob instead of the step cycle), warm_to (recolour orange-ish pixels: the player's
    # orange is a gameplay signal, style guide §2), teal_strict (only green-leaning teal counts as the
# possessed glow: a light-blue suit is not teal), crop_bottom (source pixels cut off below the
# view: a drawn baseline), largest (only the biggest connected shape: bits of the next view).
    ("de-developer", "ms4-developer", 40, ["teal"]),
    ("de-accountmanager", "ms4-accountmanager", 41, ["teal"], {"teal_strict": True}),
    ("de-jurist", "ms4-jurist", 40, ["teal"]),
    ("great-meeting", "ms4-great-meeting", 70, ["teal"], {"float": True, "crop_bottom": 40, "largest": True}),
    ("great-deepsea", "ms4-great-deepsea", 72, ["teal"]),
    ("great-deadline", "ms4-great-deadline", 72, ["teal"], {"float": True, "warm_to": (176, 120, 232)}),
    # v0.5 (Mark's playtest of v0.4: "Her en der NPC's om mee te interacteren"): three NPCs who are
    # not possessed (no teal kept), drawn by agy with the player's sheet as the reference.
    ("npc-kantine", "ms5-npc-kantine", 40, []),
    ("npc-concierge", "ms5-npc-concierge", 41, []),
    ("npc-collega", "ms5-npc-collega", 40, []),
    # v0.5 (Mark: "Ideas voor enemies, champions & bosses: Discord Mods, marketing department,
    # mailmen, programmers, CEO's, CFO, CTO, Plumbers"): five roles and the C-suite as original
    # office-parody designs by agy (the plumber redrawn once: the first sheet looked too much like
    # a famous game plumber).
    ("de-moderator", "ms5-moderator", 40, ["teal"]),
    ("de-marketeer", "ms5-marketeer", 40, ["teal"], {"off_orange": 40}),
    ("de-postbode", "ms5-postbode", 40, ["teal"]),
    ("de-programmeur", "ms5-programmeur", 40, ["teal"]),
    ("de-loodgieter", "ms5-loodgieter2", 41, ["teal"]),
    ("boss-ceo", "ms5-ceo", 62, ["teal"]),
    ("boss-cfo", "ms5-cfo", 60, ["teal"]),
    ("boss-cto", "ms5-cto", 60, ["teal"]),
    # v0.9 (Mark: two more playable characters): De Hotdesker (quick) and De Sysadmin (heavy, melee),
    # drawn by agy with the player's sheet as the reference. Both keep the player's orange lanyard
    # (the orange is the player's signal) and, like the player, keep their own darks (no lift_darks).
    ("speler-snel", "ms9-hotdesker", 40, ["orange"]),
    # The rack rail is about 1.5 game pixels thick at this size and took the shorts' khaki in the
    # palette reduction, so it is redrawn on the grid before the outline (pre_edits, below).
    ("speler-zwaar", "ms9-sysadmin", 40, ["orange"], {"pre_edits": "sysadmin"}),
    # v0.10 (Mark: a "Marketing & Socials" floor 4; the satire aims up at corporate performative
    # virtue, never at people): three enemies and a boss by agy with the player's sheet as the
    # reference (and De Manager's sheet for the boss scale). De Ringlamp is an object (a ring light
    # on a tripod, the teal eye on its phone screen). The boss's grey "1 July" variant
    # (boss-purpose-grijs.png) is recoloured from this strip by art/corruption-v10/build.py.
    # The views of these two sheets touch (a hat brim, the sign), so `box` sets the cut by hand.
    ("de-engagementboer", "ms10-engagementboer", 40, ["teal"], {"box": (376, 92, 692, 680)}),
    ("de-ambassadeur", "ms10-ambassadeur", 40, ["teal"], {"box": (396, 92, 735, 676), "largest": True}),
    ("de-ringlamp", "ms10-ringlamp", 40, ["teal"]),
    ("boss-purpose", "ms10-boss-purpose", 62, ["teal"]),
]

# v0.9: hand drawing on the reduced grid BEFORE the outline (so the outline wraps it), for props too
# thin to survive the reduction. Ops: ("pad", left, right) widens the canvas; ("erase", x0, y0, x1,
# y1) clears a box (inclusive); ("rail", x0, y0, x1, y1) a 2-pixel steel rail with a row of holes,
# drawn only into empty pixels (so it passes behind the head); ("px", x, y, colour).
STEEL, STEEL_DK, STEEL_HOLE = (184, 192, 206), (108, 116, 134), (52, 56, 70)
SKIN, SKIN_DK = (241, 193, 156), (201, 137, 101)
HOOD, HOOD_DK = (72, 118, 80), (65, 106, 78)
PRE_EDITS = {
    "sysadmin": [
        ("pad", 0, 2),
        ("erase", 0, 7, 3, 13), ("erase", 18, 13, 24, 18),
        ("px", 4, 11, None), ("px", 4, 12, None), ("px", 3, 12, None), ("px", 5, 12, None),
        ("px", 17, 15, None), ("px", 17, 16, None),
        ("rail", 0, 12, 24, 17),
        # the hand that grips the rail, and the raised sleeve under it
        ("px", 19, 15, SKIN), ("px", 20, 15, SKIN), ("px", 19, 16, SKIN_DK), ("px", 20, 16, SKIN_DK),
        ("px", 18, 17, HOOD), ("px", 19, 17, HOOD), ("px", 20, 17, HOOD_DK),
        ("px", 19, 18, HOOD), ("px", 20, 18, HOOD_DK),
    ],
}


def pre_edit(sp, ops):
    px = np.asarray(sp).copy()
    for op in ops:
        if op[0] == "pad":
            h = px.shape[0]
            px = np.concatenate([np.zeros((h, op[1], 4), np.uint8), px, np.zeros((h, op[2], 4), np.uint8)], 1)
        elif op[0] == "erase":
            _, x0, y0, x1, y1 = op
            px[y0:y1 + 1, x0:x1 + 1] = 0
        elif op[0] == "px":
            _, x, y, c = op
            px[y, x] = (0, 0, 0, 0) if c is None else tuple(c) + (255,)
        elif op[0] == "rail":
            _, x0, y0, x1, y1 = op
            for x in range(x0, x1 + 1):
                y = int(y0 + (x - x0) * (y1 - y0) / (x1 - x0) + 0.5)
                for yy, c in ((y, STEEL_HOLE if x % 3 == 1 else STEEL), (y + 1, STEEL_DK)):
                    if 0 <= yy < px.shape[0] and px[yy, x, 3] == 0:
                        px[yy, x] = c + (255,)
    return Image.fromarray(px, "RGBA")

# Hand edits after the reduction: (x, y, colour) in sprite pixels (outline included, before the
# shadow padding). Eyes get a bright teal core so the possession reads at gameplay size.
# (The M1 sheets needed De Klant's eyes and mouth redrawn; the v0.2 sheets reduce cleanly.)
# v0.10, De Chief Purpose Officer: the sheet's rainbow scarf and lanyard reduce to brown mud at 62
# px, so they are redrawn on the grid: a six-stripe scarf (wrapped round the neck, one end hanging
# down the front with a fringe), a rainbow lanyard round a blank badge, and the white T-shirt with
# one plain heart between the lanyard strands. The orange stripe is a red-orange, never the player's
# #FF9F1C. RAINBOW (light, dark per stripe) is the exact set boss-purpose-grijs.png turns grey
# (art/corruption-v10/build.py); the heart uses other reds and stays red.
RAINBOW = [
    ((229, 72, 77), (168, 44, 52)),     # red
    ((242, 107, 58), (194, 74, 34)),    # red-orange (not the player's orange)
    ((242, 210, 75), (212, 167, 44)),   # yellow
    ((98, 196, 110), (48, 130, 82)),    # green
    ((77, 163, 255), (43, 108, 176)),   # blue
    ((150, 110, 226), (107, 63, 216)),  # violet
]
HEART, HEART_DK, SHIRT, SHIRT_DK = (224, 82, 69), (192, 57, 43), (250, 250, 246), (206, 214, 212)


def purpose_edits():
    """Edits in strip coordinates of frame 0 (the shadow pad adds 2 px on the left: x - 2)."""
    e = []
    # the white T-shirt between the lapels and the heart on it
    for y in range(31, 46):
        for x in range(19, 24):
            e.append((x, y, SHIRT if x < 23 else SHIRT_DK))
    heart = {32: (19, 20, 22, 23), 33: (19, 20, 21, 22, 23), 34: (19, 20, 21, 22, 23), 35: (20, 21, 22), 36: (21,)}
    for y, xs in heart.items():
        for x in xs:
            e.append((x, y, HEART if (y < 34 and x < 22) or x == 19 else HEART_DK))
    # the blank badge on the lanyard, below the heart
    for y in range(38, 43):
        for x in range(19, 24):
            edge = y in (38, 42) or x in (19, 23)
            e.append((x, y, INK if edge else SHIRT))
    # the lanyard: two strands from the scarf to the badge, a stripe colour per pixel
    for i, y in enumerate(range(31, 39)):
        e.append((18 if y < 38 else 19, y, RAINBOW[i % 6][0]))
        e.append((24 if y < 38 else 23, y, RAINBOW[(i + 3) % 6][1]))
    # the scarf round the neck: two-pixel colour bands, light on top, dark below
    for x in range(12, 26):
        c = RAINBOW[((x - 12) // 2) % 6]
        e.append((x, 27, INK))
        e.append((x, 28, c[0]))
        e.append((x, 29, c[0]))
        e.append((x, 30, c[1]))
    # the end hanging down the front: one stripe per two rows, a fringe, an ink edge
    for i, y in enumerate(range(31, 43)):
        c = RAINBOW[i // 2]
        e.append((11, y, INK))
        e.append((12, y, c[0]))
        e.append((13, y, c[0]))
        e.append((14, y, c[1]))
        e.append((15, y, INK))
    for x in (12, 14):
        e.append((x, 43, RAINBOW[5][1]))
    for x in (11, 13, 15):
        e.append((x, 43, INK))
    for x in (12, 14):
        e.append((x, 44, INK))
    return [(x - 2, y, c) for x, y, c in e]


EDITS = {
    # v0.10: a slit pupil in De Ringlamp's teal phone-screen eye, so the blob reads as an eye.
    "de-ringlamp": [(12, 9, INK), (12, 10, INK)],
    "boss-purpose": purpose_edits(),
}


TEAL_STRICT = False


def is_teal(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    t = (g > 150) & (b > 130) & (r < 150) & (g - r > 60)
    if TEAL_STRICT:
        t = t & (g.astype(int) >= b.astype(int) - 6)
    return t


def is_orange(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 200) & (g > 90) & (g < 190) & (b < 90)


def reduce(view, bg, height, keep):
    src = np.asarray(view.convert("RGB")).astype(float)
    mask = np.abs(src - np.array(bg, float)).sum(2) >= 48
    ys, xs = np.where(mask)
    src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    mask = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = mask.shape
    width = max(1, round(w * height / h))
    subj = Image.fromarray(np.where(mask[..., None], src, 0).astype("uint8"))
    pal = np.array(subj.quantize(colors=28, method=Image.Quantize.MEDIANCUT).getpalette()[:28 * 3], float).reshape(-1, 3)
    lum = pal.sum(1)
    out = np.zeros((height, width, 4), np.uint8)
    for y in range(height):
        y0 = int(y * h / height)
        y1 = max(y0 + 1, int((y + 1) * h / height))
        for x in range(width):
            x0 = int(x * w / width)
            x1 = max(x0 + 1, int((x + 1) * w / width))
            m = mask[y0:y1, x0:x1]
            if m.mean() < 0.45:
                continue
            blk = src[y0:y1, x0:x1][m]
            if "teal" in keep and is_teal(blk).mean() > 0.12:
                out[y, x] = TEAL_HI + (255,) if is_teal(blk).mean() > 0.3 else TEAL + (255,)
                continue
            if "orange" in keep and is_orange(blk).mean() > 0.2:
                out[y, x] = ORANGE + (255,)
                continue
            idx = np.argmin(((blk[:, None, :] - pal[None]) ** 2).sum(2), 1)
            cnt = np.bincount(idx, minlength=len(pal)).astype(float)
            cnt[lum < 120] *= 1.6  # dark lines survive the reduction
            out[y, x, :3] = pal[cnt.argmax()]
            out[y, x, 3] = 255
    return Image.fromarray(out, "RGBA")


def outline_and_rim(sp):
    w, h = sp.size
    a = np.asarray(sp.getchannel("A")) > 0
    big = np.zeros((h + 2, w + 2), bool)
    big[1:-1, 1:-1] = a
    ring = np.asarray(Image.fromarray(big.astype("uint8") * 255).filter(ImageFilter.MaxFilter(3))) > 0
    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    out[ring] = INK + (255,)
    px = np.asarray(sp).copy()
    # rim light: pixels whose upper or left neighbour is outside the silhouette
    up = np.zeros_like(a)
    up[1:] = ~a[:-1]
    up[0] = True
    left = np.zeros_like(a)
    left[:, 1:] = ~a[:, :-1]
    left[:, 0] = True
    rim = a & (up | left)
    col = px[..., :3].astype(int)
    col[rim] = np.minimum(255, col[rim] * 1.25 + 18)
    px[..., :3] = col.astype(np.uint8)
    inner = out[1:-1, 1:-1]
    inner[a] = px[a]
    return Image.fromarray(out, "RGBA")


def shadow_pad(sp):
    """Adds two rows below the feet and a dithered ellipse shadow behind them."""
    w, h = sp.size
    W = w + 4
    out = Image.new("RGBA", (W, h + 2), (0, 0, 0, 0))
    a = np.asarray(sp.getchannel("A")) > 0
    cols = np.where(a[-3:].any(0))[0]
    cx = (cols.min() + cols.max()) / 2 + 2 if len(cols) else W / 2
    rx = max(6, (cols.max() - cols.min()) / 2 + 3) if len(cols) else W / 3
    px = out.load()
    for y in range(h - 3, h + 2):
        for x in range(W):
            dx = (x - cx) / rx
            dy = (y - (h - 0.5)) / 2.2
            if dx * dx + dy * dy <= 1 and ((x + y) % 2 == 0 or dx * dx + dy * dy < 0.7):
                px[x, y] = (10, 12, 20, 175)
    out.alpha_composite(sp, (2, 0))
    return out


def walk_frames(sp):
    """Four frames from one pose, a real step cycle instead of a shuffle: 0 the pose (also the
    idle frame), 1 the left lower leg lifted 3 px (its foot leaves the floor), 2 passing (the body
    up 1 px), 3 the right leg lifted. The lifted lower leg is drawn over the body above it, the
    planted one stays on the shadow, so every frame differs at gameplay size (the old cycle moved
    the lower legs by one pixel and read as standing still)."""
    w, h = sp.size
    arr = np.asarray(sp)
    a = arr[..., 3] > 0
    body = np.zeros_like(a)
    body[:-2] = a[:-2]
    rows = np.where(body.any(1))[0]
    top, bottom = rows.min(), rows.max()
    knee = top + int((bottom - top) * 0.74)
    cols = np.where(body[knee:].any(0))[0]
    mid = (cols.min() + cols.max() + 1) // 2 if len(cols) else w // 2
    figure = np.where(body[..., None], arr, 0).astype(np.uint8)
    ground = np.where(body[..., None], 0, arr).astype(np.uint8)  # the shadow rows and dither
    strip = Image.new("RGBA", (w * FRAMES, h), (0, 0, 0, 0))
    for k in range(FRAMES):
        bob = 1 if k == 2 else 0
        lift_left = k == 1
        lift_right = k == 3
        layer = np.zeros_like(arr)
        # body above the knee: rises by `bob` on the passing frames
        for y in range(top, knee):
            for x in range(w):
                if figure[y, x, 3]:
                    layer[y - bob, x] = figure[y, x]
        if bob:
            # the knee row stays, so the body does not tear from the legs
            for x in range(w):
                if figure[knee - 1, x, 3] and not layer[knee - 1, x, 3]:
                    layer[knee - 1, x] = figure[knee - 1, x]
        # lower legs: the planted one first, the lifted one 3 px higher on top of it
        for lifted in (False, True):
            for y in range(knee, h):
                for x in range(w):
                    if not figure[y, x, 3]:
                        continue
                    left = x < mid
                    up = 3 if (left and lift_left) or (not left and lift_right) else 0
                    if (up > 0) != lifted:
                        continue
                    layer[y - up, x] = figure[y, x]
        frame = Image.fromarray(ground, "RGBA")
        frame.alpha_composite(Image.fromarray(layer, "RGBA"))
        strip.alpha_composite(frame, (k * w, 0))
    return strip


def lift_darks(sp, target=(78, 74, 98), amount=0.45, below=150):
    """Near-black clothing (the suits) moves part of the way to a charcoal violet, so a dark
    figure still separates from the dark carpet and its ink outline reads around it."""
    px = np.asarray(sp).copy()
    a = px[..., 3] > 0
    rgb = px[..., :3].astype(float)
    dark = a & (rgb.sum(2) < below) & ~is_teal(px[..., :3])
    rgb[dark] += (np.array(target, float) - rgb[dark]) * amount
    px[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return Image.fromarray(px, "RGBA")


def clean(sp, keep):
    """Crisper sprites: an interior pixel whose four neighbours mostly share one other, similar
    colour takes that colour (the reduction's single-pixel noise), signal colours excepted."""
    px = np.asarray(sp).copy()
    a = px[..., 3] > 0
    h, w = a.shape
    out = px.copy()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not a[y, x]:
                continue
            c = tuple(px[y, x, :3])
            if ("teal" in keep and is_teal(px[y, x, :3][None])[0]) or ("orange" in keep and is_orange(px[y, x, :3][None])[0]):
                continue
            nb = [tuple(px[y + dy, x + dx, :3]) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if a[y + dy, x + dx]]
            if len(nb) < 4:
                continue
            best = max(set(nb), key=nb.count)
            if best != c and nb.count(best) >= 3 and sum(abs(int(p) - int(q)) for p, q in zip(best, c)) < 150:
                out[y, x, :3] = best
    return Image.fromarray(out, "RGBA")


def hover_frames(sp):
    """Four frames for a body without legs: it hovers, up one pixel in frames 1 and 2, over a
    shadow that stays on the floor."""
    w, h = sp.size
    arr = np.asarray(sp)
    shadow = arr.copy()
    shadow[(arr[..., 3] > 0) & (arr[..., 3] < 255)] = arr[(arr[..., 3] > 0) & (arr[..., 3] < 255)]
    strip = Image.new("RGBA", (w * FRAMES, h + 1), (0, 0, 0, 0))
    solid = arr.copy()
    solid[solid[..., 3] < 255] = 0
    soft = arr.copy()
    soft[soft[..., 3] == 255] = 0
    for k, up in enumerate((0, 1, 1, 0)):
        strip.alpha_composite(Image.fromarray(soft, "RGBA"), (k * w, 1))
        strip.alpha_composite(Image.fromarray(solid, "RGBA"), (k * w, 1 - up))
    return strip


def warm_to(sp, colour):
    """Orange-ish pixels (a warm hue, saturated) take `colour`, shaded by their own brightness."""
    px = np.asarray(sp).copy()
    rgb = px[..., :3].astype(float)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    warm = (px[..., 3] > 0) & (r > 150) & (r - b > 90) & (g < r - 30)
    shade = (rgb[warm].sum(1) / 3.0 / 160.0)[:, None]
    rgb[warm] = np.clip(np.array(colour, float)[None] * shade, 0, 255)
    px[..., :3] = rgb.astype(np.uint8)
    return Image.fromarray(px, "RGBA")


def largest_shape(sp):
    """Keeps the biggest 8-connected shape of the sprite's opaque pixels."""
    px = np.asarray(sp).copy()
    a = px[..., 3] > 0
    h, w = a.shape
    label = np.zeros((h, w), int)
    sizes = [0]
    for y in range(h):
        for x in range(w):
            if a[y, x] and not label[y, x]:
                n = len(sizes)
                stack = [(y, x)]
                label[y, x] = n
                count = 0
                while stack:
                    cy, cx = stack.pop()
                    count += 1
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and a[ny, nx] and not label[ny, nx]:
                                label[ny, nx] = n
                                stack.append((ny, nx))
                sizes.append(count)
    keep = int(np.argmax(sizes))
    px[label != keep] = 0
    return Image.fromarray(px, "RGBA")


def off_orange(sp, degrees):
    """v0.5: turn the colours near the player's orange (#FF9F1C, a gameplay signal) by `degrees`
    of hue, keeping their light and dark steps (warm_to recolours every orange-ish pixel to one
    colour and also caught skin tones)."""
    import colorsys
    px = np.asarray(sp).copy()
    d = np.abs(px[..., :3].astype(int) - np.array(ORANGE)).sum(2)
    for y, x in zip(*np.where((d < 100) & (px[..., 3] > 0))):
        r, g, b = (px[y, x, :3] / 255.0).tolist()
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        r, g, b = colorsys.hls_to_rgb((h + degrees / 360.0) % 1.0, l, s)
        px[y, x, :3] = [int(r * 255), int(g * 255), int(b * 255)]
    return Image.fromarray(px, "RGBA")


def build(key, raw, height, keep, opts=None):
    global TEAL_STRICT
    opts = opts or {}
    TEAL_STRICT = bool(opts.get("teal_strict"))
    im = Image.open(REPO / "art" / "model-sheets" / "raw" / f"{raw}.jpg").convert("RGB")
    bg = im.getpixel((8, 8))
    # v0.10: `box` overrides the automatic cut when the views touch (a prop of the next view)
    x0, y0, x1, y1 = opts.get("box") or blobs_x(im, 4)[1]
    y1 -= int(opts.get("crop_bottom", 0))
    view = im.crop((max(0, x0 - 8), max(0, y0 - 8), min(im.size[0], x1 + 8), min(im.size[1], y1 + 8)))
    sp = clean(reduce(view, bg, height, keep), keep)
    if "pre_edits" in opts:
        sp = pre_edit(sp, PRE_EDITS[opts["pre_edits"]])
    if opts.get("largest"):
        sp = largest_shape(sp)
    if "warm_to" in opts:
        sp = warm_to(sp, opts["warm_to"])
    if "off_orange" in opts:
        sp = off_orange(sp, opts["off_orange"])
    if not key.startswith("speler"):
        sp = lift_darks(sp)
    sp = outline_and_rim(sp).copy()
    px = sp.load()
    for x, y, c in EDITS.get(key, []):
        px[x, y] = tuple(c) + (255,)
    strip = hover_frames(shadow_pad(sp)) if opts.get("float") else walk_frames(shadow_pad(sp))
    OUT.mkdir(parents=True, exist_ok=True)
    strip.save(OUT / f"{key}.png", optimize=True)
    print("wrote", OUT / f"{key}.png", strip.size)
    return strip


def main():
    # `build.py name ...` rebuilds only those sprites (the others stay as they are).
    only = set(sys.argv[1:])
    strips = [build(*c) for c in CHARS if not only or c[0] in only]
    fw = [s.width // FRAMES for s in strips]
    H = max(s.height for s in strips) + 4
    W = sum(w + 4 for w in fw) + 4
    prev = Image.new("RGBA", (W, H * FRAMES), (70, 82, 104, 255))
    x = 4
    for s, w in zip(strips, fw):
        for k in range(FRAMES):
            prev.alpha_composite(s.crop((k * w, 0, (k + 1) * w, s.height)), (x, k * H + H - s.height - 2))
        x += w + 4
    prev.resize((W * 6, H * FRAMES * 6), Image.Resampling.NEAREST).save(S / "preview.png", optimize=True)


if __name__ == "__main__":
    main()
