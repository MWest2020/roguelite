#!/usr/bin/env python3
"""Builds style A's figure sheets from the pictures in src/ (docs/reference/style-a.md §5-§7, §9).

    cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/figures/build.py [id ...] [--check[=dir]]

Per figure two generated pictures: `<id>-walk` (three rows of eight: side, front, back) and
`<id>-act` (three rows of eight: idle, windup, two of the strike, hit, two of freed or down, idle).
The build reads each sprite on its picture's own pixel grid, brings it to its class height by
dropping whole rows and columns, snaps it to the master palette, inks the outline, and then does
what a generated sheet cannot: one head for the whole walk (head lock), the bob, the body over
one point, the idle's breath. It writes themes/b_helpdesk/stylea/figures/<id>.png (3 rows x 16
columns), <id>-glow.png for what is possessed, and figures.json. `fixes/<id>.json` holds the hand
fixes (see FIXES below). `--check` writes contact sheets and GIFs (not in git).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import anchors as anchors_mod  # noqa: E402
import rig  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
SRC = HERE / "src"
OUT = ROOT / "themes" / "b_helpdesk" / "stylea"
PALETTE = HERE.parent / "palette.json"
INK = (0x14, 0x12, 0x1C)
# The figures are drawn in the first 96 colours of the palette (the ones that never change). What was added after them
# (phase 1c: the in-between tones of the room's light) is the light's alone: a figure snapped to those came out greyer.
FIGURE_COLOURS = 96
CLASS_HEIGHT = {"hero": 50, "colleague": 50, "boss": 64, "small": 40}
CLASS_RANGE = {"hero": (48, 52), "colleague": (46, 54), "boss": (60, 68), "small": (20, 44)}
FIGURES = {
    "eerstelijns": "hero", "hotdesker": "hero", "sysadmin": "hero", "vera": "hero",
    "de-klant": "colleague", "de-stagiair": "colleague", "de-postbode": "colleague",
    "boss-manager": "boss", "boss-hr": "boss", "boss-kater": "boss",
    # Phase 2, floor 2.
    "de-projectmanager": "colleague", "de-scrum-master": "colleague", "de-developer": "colleague", "de-programmeur": "colleague",
    "boss-ambitie": "boss", "de-printer": "small",
    "de-ringlamp": "colleague", "de-melding": "small", "de-zwam": "small",
    # Phase 2, floor 3.
    "de-recruiter": "colleague", "de-jurist": "colleague", "de-moderator": "colleague", "boss-klant": "boss",
    "de-engagementboer": "colleague", "de-ambassadeur": "colleague",
    # Phase 2, floor 4.
    "boss-purpose": "boss",
    "de-influencer": "colleague", "de-marketeer": "colleague",
}
# A figure's own height inside its class's range (the Intern is slight, the Manager tall).
HEIGHT = {"boss-printer": 68, "de-ambassadeur": 54, "de-melding": 28, "de-zwam": 30, "de-ringlamp": 54, "de-stagiair": 48, "de-jurist": 48, "boss-manager": 66, "sysadmin": 51, "vera": 49, "boss-klant": 65, "de-influencer": 48}
ORANGE = ["#FF9F1C", "#FFC56B", "#D9621A", "#ED812D", "#C45623"]
# Palette colours a figure does not use (it has nothing orange; its skin is the skin ramp's).
AMBER = ["#C89440", "#D9A51E"]
SKIP = {"de-klant": ORANGE, "de-stagiair": ORANGE + AMBER, "de-postbode": ORANGE, "boss-manager": ORANGE + AMBER,
        "boss-kater": ORANGE + AMBER, "boss-hr": AMBER + ORANGE[:2], "hotdesker": ORANGE + AMBER, "sysadmin": ORANGE + AMBER,
        "de-projectmanager": ORANGE + AMBER, "de-scrum-master": ORANGE + AMBER,
        "de-developer": ORANGE + AMBER, "de-programmeur": ORANGE + AMBER,
        "vera": ORANGE[:2] + ORANGE[3:4] + ["#7A1848", "#C22670", "#5A1A26", "#9E2A36"],
        "boss-ambitie": ORANGE + AMBER, "de-printer": ORANGE + AMBER,
        "de-ringlamp": ORANGE, "de-melding": ORANGE, "de-zwam": ORANGE + AMBER,
        "de-recruiter": ORANGE + AMBER + ["#E9C46A", "#C8B48E"], "de-jurist": ORANGE + AMBER,
        "de-moderator": ORANGE + AMBER, "boss-klant": ORANGE[:2],
        "de-engagementboer": ORANGE[:2], "de-ambassadeur": ORANGE + AMBER,
        "de-influencer": ORANGE + AMBER, "de-marketeer": AMBER}
# Phase 2: the Picket Line (boss-picket) is a group (group.py): three "parts", each built as a figure of its own (64 px,
# a boss's people before the group grows to 68), laid side by side under the banner. A part is no figure of the game:
# its sheets are read by group.py and removed, it has no entry in figures.json.
CLASS_HEIGHT["part"] = 64
CLASS_RANGE["part"] = (60, 68)
FIGURES.update({"picket-drum": "part", "picket-mega": "part", "picket-green": "part", "boss-picket": "boss"})
SKIP.update({"picket-drum": ORANGE, "picket-mega": ORANGE + AMBER, "picket-green": ORANGE + AMBER})
# Phase 3, floors 5-7: the Consultant, the Account Manager, the Plumber.
FIGURES.update({"de-consultant": "colleague", "de-accountmanager": "colleague", "de-loodgieter": "colleague"})
SKIP.update({"de-consultant": ORANGE + AMBER, "de-accountmanager": ORANGE + AMBER, "de-loodgieter": ORANGE})
# Phase 3 (floors 5-7): the CFO, the CTO, the CEO and the Big Printer (a copier on four stubby feet, walking by rule).
FIGURES.update({"boss-cfo": "boss", "boss-cto": "boss", "boss-ceo": "boss", "boss-printer": "boss"})
SKIP.update({"boss-cfo": ORANGE + AMBER, "boss-cto": ORANGE + AMBER + ["#E9C46A"], "boss-ceo": ORANGE + AMBER, "boss-printer": ORANGE + AMBER})
# Phase 4: the three Greats of quarter 2 (style-a.md §5: the Great class, 88-104 px). Their pictures have fewer, larger sprites a
# row (fixes "walk_per", "act_per"): eight a row would leave a Great about 45 px of the model's own pixels.
CLASS_HEIGHT["great"] = 96
CLASS_RANGE["great"] = (88, 104)
FIGURES.update({"great-meeting": "great", "great-deadline": "great", "great-deepsea": "great"})
HEIGHT.update({"great-meeting": 90, "great-deadline": 100, "great-deepsea": 96})
SKIP.update({"great-meeting": ORANGE + AMBER, "great-deadline": ORANGE + AMBER, "great-deepsea": ORANGE + AMBER})
FACINGS = ["s", "d", "u"]
# Columns past the sixteen of the first sheets (phase 1b, made by rule from the frames beside them):
# 16 the way into the windup, 17 the windup's second hold drawing (it alternates with column 10
# while the pose is held), 18 the hit's second drawing (the way back up).
NC = 25
# Third pass (motion gate 3): columns 23 and 24 are the held pull-back's third and fourth drawings (by rule, live()): the
# hold loops over 10, 17, 23, 24. A figure's `<id>-fix` and `<id>-fix2` pictures (rows of four, each row starting with a
# ready stance) hold single poses drawn again; fixes "src" names them as "fix:n" (n counts through the picture in reading
# order), a boss's "mv_src" does the same for a move's poses.
# Phase 1b, second pass: a figure's `<id>-blow` picture (three rows of six: the ready stance, the pull-back, the contact,
# just after it, the recovery, the way back up) and `<id>-hurt` picture (three rows of four: the ready stance, the
# recoil, the stagger, the way back up) fill these columns (fixes "src" names another source per row and column:
# "blow:k", "hurt:k", "act:k", "strike:k" or "keep"):
#   8 the idle (the ready stance), 10 the pull-back, 11 the contact, 12 the recovery, 13 the recoil, 18 the hit's way
#   back up, 19 the held contact's second drawing (by rule: the body a pixel further into the blow), 20 the drawing
#   between contact and recovery, 21 the drawing between recovery and idle, 22 the hit's second drawing (the stagger).
SRC2 = {8: "blow:0", 10: "blow:1", 11: "blow:2", 20: "blow:3", 12: "blow:4", 21: "blow:5", 13: "hurt:1", 22: "hurt:2", 18: "hurt:3"}
# Which foot of a pose stands where the idle's does (side row; the front and back rows: the middle of the feet).
FOOT2 = {13: "rear", 22: "front", 18: "front"}
# The side row's own picture, `<id>-side` (two rows of four): the ready stance, the way into the pull-back, the
# pull-back, the contact, just after it, the recovery, the way back up, the ready stance again.
SIDE2 = {8: "side:0", 16: "side:1", 10: "side:2", 11: "side:3", 20: "side:4", 12: "side:5", 21: "side:6"}
# Columns of the sheet: 0-7 walk, 8 idle, 9 breath (drawn here), 10 wind, 11-12 strike, 13 hit, 14-15 freed/down.
ACT_COLS = {0: 8, 1: 10, 2: 11, 3: 12, 4: 13, 5: 14, 6: 15}
# The bob, per walk frame (rows the upper body is moved: +1 lower, -1 higher): contact, down,
# passing, up, twice.
BOB = [1, 1, 0, -1, 1, 1, 0, -1]
CYAN = [(0x2D, 0xE2, 0xC4), (0xA8, 0xF0, 0xFF), (0x00, 0xE5, 0xFF), (0x12, 0xA5, 0xB0)]
# FIXES, fixes/<id>.json (all optional):
#   "walk": {"s": [0, 1, 2, ...]}   which generated frame goes in each of the eight walk columns
#   "act": {"d": {"11": 2}}          which generated action frame goes in a column
#   "mirror": {"s": [3]}             generated walk frames to flip left-right before use
#   "walk_from": {"u": "d"} is not supported: a back view is never a front view
#   "no_headlock": ["u"]             facings whose walk keeps its own heads
#   "px": [[row, column, x, y, "#RRGGBB" or null], ...]   pixel edits on the finished sheet
#   "pitch": 3.5                     the pictures' pixel size, when the build reads it wrong
#   "skip": ["#RRGGBB", ...]         palette colours this figure does not use
#   "bob": {"s": [1, 0, -1, 0, 1, 0, -1, 0]}   the bob per walk frame, when the build's own reading is wrong
#   "no_far_leg": true               the side walk keeps its legs as drawn
#   "arm_swing": ["u"]               facings whose walk gets alternating arms from the build
#   "mirror_act": {"d": [10]}        action columns to flip left-right
#   "idle": {"s": 2}                 the walk column (or "act7") the idle is made from
#   "recolour": {"u": {"#RRGGBB": "#RRGGBB"}}   colours replaced in one row of the finished sheet
#   "recolour_below": 0.45           ... only below this part of a cell's height (the head keeps its colours)
#   "act_headlock": {"d": [10, 11]}  action columns that get the walk's head (a face that came out wrong)
#   "clips": {...}                   replaces clips in figures.json (a figure may repeat or skip a frame)
#   "cuts": {"walk": [[x0, y0, x1, y1], ...]}   lines that part two sprites that touch in a picture
#   "rig": {...}                     the walk built from parts (rig.py): "rows": ["s", "d", "u"] the rows it makes;
#                                    "hip": rows of leg above the floor (or "hip_s"/"hip_d"/"hip_u"); "legcols": the legs' and
#                                    shoes' colours (else read from the standing frame); "bands": [[t, [dark, mid, light]], ...]
#                                    colours along a leg (shorts, skin, sock); "shoe": [upper, sole, length]; "A": half a step;
#                                    "upper": {"s": [frame per phase]} the generated frame each phase takes its body from;
#                                    "still": "L"/"R"/"LR" arms (the viewer's side) that do not swing in the front and back rows;
#                                    "keep_behind": columns behind the body's middle from where what is solid is a tail, not a leg (side row);
#                                    "mirror_leg": the front/back base was caught mid-step: the standing leg, mirrored, is both;
#                                    "arm_w", "arm", "raise", "w", "joint", "hip_dx", "mid", "sway", "knee", "sole": see rig.py
#   "strike_own_head": {"d": [11]}   strike-sheet columns that keep their own head (the walk's head does not fit the pose)
#   "walk_headswap": ["s"]           facings whose walk frames all take the first frame's head by its colours (where head_lock fails)
#   "keep_act": {"d": [12]}          action columns that stay the first action sheet's though a strike sheet exists
#   "strike_pitch": 4.2              the strike sheet's pixel size, when the build reads it wrong
#   "move_own_head": ["kater_nap", "mgr_dash:s1"]   a boss's extra attacks (or single poses: attack:row+column) that keep their own head
#   "move_scale": {"kater_nap": 0.8}, "move_pitch": {...}   an attack picture's size / pixel size, when the build reads it wrong
#   "src": {"s": {"10": "act:1"}}   second pass: where a column's pose comes from (see SRC2), "keep": as the first pass made it
#   "swap_head": {"s": [10, 11]}, "own_head": {"d": [11]}   second pass: columns that take the walk's head / keep their own
#                                    (default: the front and back rows' blow and the back row's hit take the walk's head)
#   "head_recolour": {"#RRGGBB": "#RRGGBB"}   second pass: colours replaced above a pose's neck (hair that came back in another shade)
#   "extra_colours": ["#RRGGBB"]     second pass: colours the blow and hurt pictures may use beyond the walk and action sheets'
#   "lift": {"s": {"11": 4}}         second pass: rows a pose is off the floor (else read from its picture's ground line)
#   "foot": {"s": {"11": "mid"}}     second pass: which foot stands where the idle's does ("rear", "front", "mid", "body")
#   "nudge": {"s": {"11": 2}}        second pass: a pose moved this many pixels forward (to the right in the side row)
#   "stance": [0.8, -0.6], "crouch": 1   (in "rig") the side idle's feet (far, near, in half steps) and how far its hips are lowered
#   "blow_pitch", "hurt_pitch", "blow_scale", "hurt_scale"   a picture's pixel size / size, when the build reads it wrong
#   "blow_grid": [8, {"s": [...], "d": [...], "u": [...]}], "hurt_grid": [8, [...]]   phase 2: a blow or hurt picture with more poses a
#                                    row than asked for: how many, and the six (blow) or four (hurt) used, per row or for all
#   "mv_grid": {"kater_nap": [8, [0, 2, 4, 5, 3]]}   a move picture that came with more poses a row: how many, and the five used
#   "move_still": ["kater_nap"], "move_foot": {"mgr_dash": "rear"}, "no_mv": [...]   see build_moves
#   "head_from_idle": ["s"]          1c: rows whose walk (and a boss's moves) take the ready stance's head, not the walk's own
#   "move_colours": ["#RRGGBB"]      1c: colours a boss's moves sheet may use beyond the main sheet's own (see build_moves)
#   "drift": {"props": [...], "also": {...}}   1c: what drift.py is told (colours of what is carried; a shade more in a class)
#   "above": 14                      phase 2: pixels of what is held up above the head (a tablet): the picture is brought to the
#                                    class height plus this, and `height` is the body's (soles to the top of the head)
#   "walk_per": 4, "act_per": 4      phase 4: the walk / action picture has this many sprites a row (a Great's, drawn larger); "act"
#                                    maps the action columns to them, columns it leaves out are the ready stance until the ops redraw them
#   "act_rest": 0                    phase 4: the action picture's sprite that is the second rest pose (else its eighth, or its last)
#   "walk_cols": {"14": 2}           phase 4: columns taken from the walk picture's sprites (a thing that floats: its walk is by rule,
#                                    so its walk picture carries its freed drawings)
#   "align": "base"                  phase 4: every drawing stands with the middle of its lowest rows on the foot point (no head)
#   "row_like": {"u": "d"}           phase 4: a row that is another row's drawings (a table seen from behind is the table)
#   "note": what was done by hand, for the provenance


def load(name):
    for ext in ("jpg", "png", "jpeg", "webp"):
        p = SRC / f"{name}.{ext}"
        if p.exists():
            return np.asarray(Image.open(p).convert("RGB"))
    raise SystemExit(f"missing art/stylea/figures/src/{name}.*")


def matte(rgb):
    """The flat green ground keyed out: RGBA float (0-1). Only the ground's own bright green goes
    (and its soft fringe next to it), so a green hoodie stays a green hoodie; colours are not changed."""
    a = rgb.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    spill = g - np.maximum(r, b)
    ground = (g > 200) & (r < 100) & (b < 100)
    fringe = ndi.binary_dilation(ground, iterations=2) & (g > 150) & (spill > 60)
    solid = ~(ground | fringe)
    alpha = solid.astype(np.float32)
    return np.dstack([r, g, b, alpha * 255.0]) / 255.0


def _gap(a, b):
    dx = max(a[1].start - b[1].stop, b[1].start - a[1].stop, 0)
    dy = max(a[0].start - b[0].stop, b[0].start - a[0].stop, 0)
    return float(np.hypot(dx, dy))


def pieces(alpha, want, rows, cuts=None):
    """The sprites of a picture as masks, in reading order; loose bits go to the nearest sprite."""
    solid = alpha > 0.5
    if cuts:
        from PIL import ImageDraw
        img = Image.fromarray((solid * 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        for c in cuts:
            d.line(c, fill=0, width=3)
        solid = np.asarray(img) > 0
    lab, n = ndi.label(solid)
    area = ndi.sum(solid, lab, range(1, n + 1))
    boxes = ndi.find_objects(lab)
    order = np.argsort(-area)
    mains = [int(i) for i in order[:want] if area[i] > 0.12 * area[order[0]]]
    if len(mains) != want:
        raise SystemExit(f"{len(mains)} sprites found, {want} wanted (give cuts in fixes)")
    masks = {i: lab == i + 1 for i in mains}
    for i in order[want:]:
        i = int(i)
        if area[i] < 6:
            continue
        best = min(mains, key=lambda m: _gap(boxes[i], boxes[m]))
        if _gap(boxes[i], boxes[best]) < 28:
            masks[best] |= lab == i + 1
    h = alpha.shape[0]
    cy = {i: (boxes[i][0].start + boxes[i][0].stop) / 2 for i in mains}
    cx = {i: (boxes[i][1].start + boxes[i][1].stop) / 2 for i in mains}
    return [masks[i] for i in sorted(mains, key=lambda i: (int(cy[i] * rows / h), cx[i]))]


def grid(rgb, force=None, hi=4.3):
    """The picture's own pixel grid: pitch and phase, as the grid on whose lines most colour steps
    fall. `force`: the pitch is known (the figure's other picture), only the phase is looked for."""
    g = rgb.astype(np.int32)
    ex = (np.abs(np.diff(g, axis=1)).sum(2) > 80).sum(0).astype(float)
    ey = (np.abs(np.diff(g, axis=0)).sum(2) > 80).sum(1).astype(float)
    best = (0.0, 3.0, 0.0, 0.0)
    for p in (np.arange(force - 0.03, force + 0.0301, 0.005) if force else np.arange(2.8, hi + 0.0001, 0.005)):
        sc = []
        for e in (ex, ey):
            idx = np.arange(len(e)) + 1.0
            ph = (idx % p) / p
            hist = np.zeros(12)
            np.add.at(hist, (ph * 12).astype(int) % 12, e)
            hist = hist + np.roll(hist, 1)
            sc.append((hist.max() / max(hist.sum(), 1.0), hist.argmax() / 12 * p))
        score = sc[0][0] + sc[1][0]
        if score > best[0]:
            best = (score, float(p), sc[0][1], sc[1][1])
    return best[1], best[2], best[3], best[0]


def read_sprites(name, rows, per_row, cuts=None, force=None, hi=4.3):
    """(kept between runs in the temp folder: finding a picture's grid is the slow part)"""
    import hashlib, pickle, tempfile
    src = next(p for p in sorted(SRC.glob(name + ".*")))
    key = hashlib.sha1(src.read_bytes() + repr((rows, per_row, cuts, force, 4, hi)).encode()).hexdigest()[:16]
    cache = pathlib.Path(tempfile.gettempdir()) / f"stylea-fig-{key}.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    out = _read_sprites(name, rows, per_row, cuts, force, hi)
    cache.write_bytes(pickle.dumps(out))
    return out


def _read_sprites(name, rows, per_row, cuts=None, force=None, hi=4.3):
    rgb = load(name)
    rgba = matte(rgb)
    try:
        masks = pieces(rgba[..., 3], rows * per_row, rows, cuts)
    except SystemExit as e:
        raise SystemExit(f"{name}: {e}")
    pitch, ox, oy, score = grid(rgb, force, hi)
    out = [[] for _ in range(rows)]
    for n, m in enumerate(masks):
        ys, xs = np.where(m)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        c0, c1 = int(np.floor((x0 - ox) / pitch)), int(np.ceil((x1 - ox) / pitch))
        r0, r1 = int(np.floor((y0 - oy) / pitch)), int(np.ceil((y1 - oy) / pitch))
        cell = np.zeros((r1 - r0, c1 - c0, 4), np.uint8)
        for j in range(r0, r1):
            for i in range(c0, c1):
                cx, cy = int(ox + (i + 0.5) * pitch), int(oy + (j + 0.5) * pitch)
                if not (1 <= cx < rgb.shape[1] - 1 and 1 <= cy < rgb.shape[0] - 1):
                    continue
                wm = m[cy - 1:cy + 2, cx - 1:cx + 2]
                if wm.sum() < 5:
                    continue
                cell[j - r0, i - c0, :3] = np.median((rgba[cy - 1:cy + 2, cx - 1:cx + 2, :3] * 255.0)[wm], axis=0)
                cell[j - r0, i - c0, 3] = 255
        out[n // per_row].append(crop(cell))
    return out, pitch, score


def sprite_lifts(name, rows, per, cuts=None):
    """How far each sprite of a picture is off its row's ground line, in the picture's pixels (a leap)."""
    rgba = matte(load(name))
    masks = pieces(rgba[..., 3], rows * per, rows, cuts)
    bottoms = [int(np.where(m.any(1))[0].max()) for m in masks]
    out = []
    for r in range(rows):
        b = bottoms[r * per:(r + 1) * per]
        ground = float(np.median(sorted(b)[len(b) // 2:]))
        out.append([max(ground - v, 0.0) for v in b])
    return out


def read_fit(name, rows, per, cuts, head_ref, target, fw, palette, pitch=None, fscale=None, ready=None):
    """A second-pass picture: its first pose in every row is the ready stance (a little crouched: a pixel under the
    standing height). One factor for the picture, from the three rows' ready stances; then read once more at the
    pixel size that needs the walk sheet's own factor. Returns the sprites (scaled, not inked), and per sprite its
    lift in sheet pixels."""
    st, sp, _ = read_sprites(name, rows, per, cuts, pitch, 6.5)
    ready = ready or [(r, 0) for r in range(rows)]
    f = fscale or (target - 1.0) / float(np.median([st[r][k].shape[0] for r, k in ready]))
    best = (0.0, f)
    if pitch is None and abs(f - fw) > 0.03:
        st, sp, _ = read_sprites(name, rows, per, cuts, round(sp * fw / f, 3), 6.5)
        f = fw
    lifts = sprite_lifts(name, rows, per, cuts)
    out = [[crop(resize_axis(resize_axis(x, f, 0), f, 1)) for x in row] for row in st]
    lift = [[int(round(v / sp * f)) for v in row] for row in lifts]
    print(f"  {name}: read at pitch {sp:.2f}, x{f:.2f}, ready stance {[x[0].shape[0] for x in out]}")
    return out, lift


def head_map(ready, ref):
    """A picture's hair in the walk's colours: the colours of the picture's ready stance's head that the walk's head
    (`ref`: the row's first walk frame) does not have, each to the walk head's nearest colour that is not skin."""
    def head_cols(s, share):
        part = s[:neck_row(s)]
        a = (part[..., 3] > 0) & ~((part[..., :3] == INK).all(-1))
        cs, n = np.unique(part[a][:, :3], axis=0, return_counts=True)
        return [tuple(int(v) for v in c) for c, k in zip(cs, n) if k >= share * a.sum()]
    skin = set(rig.SKIN)
    theirs = [c for c in head_cols(ref, 0.02) if c not in skin]
    if not theirs:
        return {}
    out = {}
    for c in head_cols(ready, 0.03):
        if c in skin or c in head_cols(ref, 0.005):
            continue
        d = ((lab(np.array([c], np.uint8)) - lab(np.array(theirs, np.uint8))) ** 2).sum(-1)
        out[c] = theirs[int(d.argmin())]
    return out


def head_recolour(s, table):
    if not table:
        return s
    out = s.copy()
    part = out[:neck_row(s)]
    for a, b in table.items():
        m = (part[..., :3] == a).all(-1) & (part[..., 3] > 0)
        part[..., :3][m] = b
    return out


def feet_at(s, which):
    """Where a pose stands, across: the middle of its rear (left) or front (right) foot, or of both."""
    a = s[..., 3] > 0
    low = a[-3:].any(0)
    xs = np.where(low)[0]
    if which == "mid":
        return (xs.min() + xs.max() + 1) / 2.0
    runs, start = [], None
    for x in range(len(low) + 1):
        on = x < len(low) and low[x]
        if on and start is None:
            start = x
        if not on and start is not None:
            runs.append((start, x))
            start = None
    r0 = runs[0] if which == "rear" else runs[-1]
    # (a foot is no wider than nine pixels: of a wider run, its outer end)
    if r0[1] - r0[0] > 9:
        r0 = (r0[0], r0[0] + 9) if which == "rear" else (r0[1] - 9, r0[1])
    return (r0[0] + r0[1]) / 2.0


def push_dx(s):
    """How many columns push() adds on the left of a sprite (two when something has left the hand)."""
    return 2 if ndi.label(s[..., 3] > 0, structure=np.ones((3, 3)))[1] > 1 else 0


def push(s, facing):
    """A held contact's second drawing: the body a pixel further into the blow, the feet where they are; what has
    left the hand (a parcel, memos: pieces not joined to the figure) two pixels further on its way."""
    a = s[..., 3] > 0
    labm, n = ndi.label(a, structure=np.ones((3, 3)))
    if n > 1:
        area = ndi.sum(a, labm, range(1, n + 1))
        main = labm == int(np.argmax(area)) + 1
        loose = a & ~main
        body = s.copy()
        body[loose] = 0
        body = push(body, facing)       # (the body alone is one piece)
        # (the body's own frame may have grown a row or a column: the loose pieces go by the sprite's lower left corner;
        # each piece moves away from the body's middle)
        H, W = max(body.shape[0], s.shape[0]) + 4, max(body.shape[1], s.shape[1]) + 4
        out = np.zeros((H, W, 4), np.uint8)
        out[H - body.shape[0] - 2:H - 2, 2:2 + body.shape[1]] = body
        my, mx = [float(v.mean()) for v in np.where(main)]
        for i in range(1, n + 1):
            piece = (labm == i) & loose
            if not piece.any():
                continue
            ys, xs = np.where(piece)
            vy, vx = ys.mean() - my, xs.mean() - mx
            d = max(float(np.hypot(vx, vy)), 1.0)
            dy, dx = int(round(2 * vy / d)), int(round(2 * vx / d))
            out[ys + (H - 2 - s.shape[0]) + dy, xs + 2 + dx] = s[ys, xs]
        # (two spare columns on the left stay: the sprite's own left edge is two columns in, see push_dx)
        rows = np.where((out[..., 3] > 0).any(1))[0]
        return out[rows.min():H - 2]
    h = s.shape[0]
    if facing == "d":
        return sink(s, 1)
    if facing == "u":
        hip = int(h * 0.62)
        return np.concatenate([s[:hip], s[hip:hip + 1], s[hip:]], 0)
    cut = int(h * 0.6)
    out = np.zeros((h, s.shape[1] + 1, 4), np.uint8)
    out[:cut, 1:] = s[:cut]
    out[cut:, :-1] = s[cut:]
    # (the row at the cut: joined, so no step shows in the outline)
    m = s[cut - 1, :, 3] > 0
    out[cut - 1, :-1][m & (out[cut - 1, :-1, 3] == 0)] = s[cut - 1][m & (out[cut - 1, :-1, 3] == 0)]
    return out


def _violet(s):
    r, g, b = [s[..., i].astype(int) for i in range(3)]
    return (s[..., 3] > 0) & (r > g + 8) & (b > g + 12) & (b >= r - 4) & (b < 170)


def _shift(m, dy, dx):
    out = np.zeros_like(m)
    h, w = m.shape[:2]
    ys, xs = slice(max(dy, 0), h + min(dy, 0)), slice(max(dx, 0), w + min(dx, 0))
    yd, xd = slice(max(-dy, 0), h + min(-dy, 0)), slice(max(-dx, 0), w + min(-dx, 0))
    out[ys, xs] = m[yd, xd]
    return out


def live(s, level, opts=None):
    """A held pose's other drawings, by rule (the hold loops over levels 0-3): a pixel of breath on the odd levels
    (sink), what possesses moving at the collar (the violet tentacles a pixel up, sideways, up), and the raised limb
    with what it holds a pixel (level 1, 2) or two (level 3) further into the pull-back: away from the body's middle.
    Returns the sprite and how many columns it grew on the left. `opts` (fixes "live", per row): "limb": false keeps
    the limbs still, "dir": [dy, dx] names the limb's direction, "r": the opening's radius (what is thinner is a limb),
    "tent": false keeps the tentacles still, "sinks": [l1, l2, l3] the drop of each level (default a pixel on the odd ones)."""
    opts = opts or {}
    if level == 0:
        return s, 0
    P = 3
    big = np.zeros((s.shape[0] + P, s.shape[1] + 2 * P, 4), np.uint8)
    big[P:, P:-P] = s
    a = big[..., 3] > 0
    h = s.shape[0]
    out = big.copy()

    def move(part, dy, dx):
        """`part` (a mask) moved; what it leaves stays where it touches the rest of the figure (no hole at the joint)."""
        if not part.any() or (dy == 0 and dx == 0):
            return
        src = out.copy()
        rest = (out[..., 3] > 0) & ~part
        new = _shift(part, dy, dx)
        left = part & ~new
        joint = left & ndi.binary_dilation(rest, np.ones((3, 3)))
        out[left & ~joint] = 0
        moved = np.zeros_like(out)
        ys, xs = np.where(part)
        moved[ys + dy, xs + dx] = src[ys, xs]
        out[new] = moved[new]
    # (the body: the largest piece of what is thick; limbs and what they hold: the rest above the hips)
    r = int(opts.get("r", 4))
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    disk = yy * yy + xx * xx <= r * r + 1
    core = ndi.binary_opening(a, disk)
    labc, n = ndi.label(core)
    if n > 1:
        area = ndi.sum(core, labc, range(1, n + 1))
        core = labc == int(np.argmax(area)) + 1
    core = ndi.binary_dilation(core, np.ones((3, 3))) & a
    vio = _violet(big)
    tent = ndi.binary_dilation(vio, np.ones((3, 3))) & a & (vio | (big[..., :3] == INK).all(-1)) & ~core
    limb = a & ~core & ~tent
    limb[P + int(h * float(opts.get("below", 0.6))):] = False
    labl, n = ndi.label(limb, structure=np.ones((3, 3)))
    cy, cx = [float(v.mean()) for v in np.where(core)] if core.any() else (h / 2, big.shape[1] / 2)
    step = {1: 1, 2: 1, 3: 2}[level]
    if opts.get("limb", True):
        for i in range(1, n + 1):
            part = labl == i
            if part.sum() < int(opts.get("min", 10)):
                continue
            ys, xs = np.where(part)
            if "dir" in opts:
                dy, dx = opts["dir"]
            else:
                vy, vx = ys.mean() - cy, xs.mean() - cx
                d = max(float(np.hypot(vx, vy)), 1.0)
                dy, dx = int(round(vy / d)), int(round(vx / d))
            for _ in range(step):
                # (a pixel at a time: the joint closes behind every step)
                move(part, dy, dx)
                part = _shift(part, dy, dx)
    if opts.get("tent", True) and tent.any():
        labt, n = ndi.label(tent, structure=np.ones((3, 3)))
        for i in range(1, n + 1):
            part = labt == i
            # (each tentacle its own way: up on the odd levels, outward on level 2)
            xs = np.where(part)[1]
            side = 1 if xs.mean() > cx else -1
            dy, dx = [(0, 0), (-1, 0), (0, side), (-1, side)][level] if i % 2 else [(0, 0), (0, side), (-1, 0), (0, 0)][level]
            move(part & (out[..., 3] > 0), dy, dx)
    cols_ = np.where((out[..., 3] > 0).any(0))[0]
    rows_ = np.where((out[..., 3] > 0).any(1))[0]
    grew = P - int(cols_.min())
    res = out[rows_.min():, cols_.min():cols_.max() + 1]
    # (phase 3, f4 gate g2: a crouched hold whose arms and prop are part of the body's bulk has no limb to move, and a
    # pixel of breath on every other drawing read as a stopped frame: "sinks" [l1, l2, l3] gives each level its own
    # drop, e.g. [1, 2, 1], a crouch that coils and eases)
    n_sink = int(opts["sinks"][level - 1]) if "sinks" in opts else (1 if level % 2 and opts.get("breath", True) else 0)
    if n_sink > 0:
        w0 = res.shape[1]
        res = sink(res, n_sink)
        if res.shape[1] != w0:
            grew = 0
    return res, grew


def crop(s):
    a = s[..., 3] > 0
    if not a.any():
        return s[:1, :1]
    r = np.where(a.any(1))[0]
    c = np.where(a.any(0))[0]
    return s[r.min():r.max() + 1, c.min():c.max() + 1]


def lab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def snap(rgb, palette):
    flat = lab(rgb).reshape(-1, 3)
    d = ((flat[:, None, :] - lab(palette)[None]) ** 2).sum(-1)
    return palette[d.argmin(1)].reshape(rgb.shape)


def resize_axis(s, factor, axis):
    """Brings a sprite to `factor` of its size along an axis by dropping (or doubling) whole rows
    or columns, spread evenly and, within each stretch, where the sprite changes least."""
    n = s.shape[axis]
    want = max(1, int(round(n * factor)))
    if want == n:
        return s
    a = np.moveaxis(s, axis, 0).astype(np.int32)
    diff = np.abs(np.diff(a, axis=0)).sum((1, 2)).astype(float)      # change between line k and k+1
    k = abs(n - want)
    picks = []
    edges = np.linspace(0, n - 1, k + 1)
    for i in range(k):
        lo, hi = int(np.floor(edges[i])), max(int(np.floor(edges[i + 1])), int(np.floor(edges[i])) + 1)
        seg = diff[lo:hi]
        picks.append(lo + int(seg.argmin()) if len(seg) else lo)
    keep = list(range(n))
    if want < n:
        for p in sorted(set(picks), reverse=True):
            del keep[p]
    else:
        for p in sorted(set(picks), reverse=True):
            keep.insert(p, p)
    return np.moveaxis(np.moveaxis(s, axis, 0)[keep], 0, axis)


def despeckle_alpha(s):
    """Drops loose specks: solid pixels not joined to the figure's largest piece (8-connected)
    unless they are a piece of at least six pixels (a thrown memo, a tentacle tip)."""
    a = s[..., 3] > 0
    labm, n = ndi.label(a, structure=np.ones((3, 3)))
    if n <= 1:
        return s
    area = ndi.sum(a, labm, range(1, n + 1))
    out = s.copy()
    for i in range(n):
        if area[i] < 6 and area[i] < area.max():
            out[labm == i + 1] = 0
    return out


def ink(s, palette):
    """Palette, hard alpha, and the one-pixel ink outline: every solid pixel that touches the outside."""
    s = despeckle_alpha(s)
    a = s[..., 3] > 0
    rgb = snap(s[..., :3], palette)
    pad = np.pad(a, 1)
    inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
    rgb[a & ~inner] = INK
    rgb[~a] = 0
    return np.dstack([rgb, a.astype(np.uint8) * 255])


def legs_to(s, height):
    """A walk frame brought to the walk's common height in its legs only (rows dropped or doubled
    below the hips): the model draws a sinking step up to six pixels shorter, which pumps; the
    head and chest stay as drawn and the build's own bob does the rest."""
    h = s.shape[0]
    if h == height:
        return s
    hip = int(h * 0.62)
    legs = s[hip:]
    want = max(legs.shape[0] + height - h, 4)
    return crop(np.concatenate([s[:hip], resize_axis(legs, want / legs.shape[0], 0)], 0))


def ground(s):
    """How much of a frame stands on the floor: solid columns in its lowest three rows. Wide on a
    contact (both feet down, apart), narrow when the legs pass (one foot, or two together)."""
    a = s[..., 3] > 0
    return int(a[-3:].any(0).sum())


def feet_spread(s):
    """How far apart the feet are: the width of the lowest eighth."""
    a = s[..., 3] > 0
    xs = np.where(a[int(a.shape[0] * 0.88):].any(0))[0]
    return int(xs.max() - xs.min() + 1)


def bob_table(frames):
    """The bob per walk frame from the legs the frame really has: lowest (+1) where the feet are
    widest apart (a contact), highest (-1) where they pass, nothing between; never more than one
    pixel from one frame to the next, round the cycle."""
    g = np.array([feet_spread(f) + ground(f) for f in frames], float)
    t = (g - g.min()) / max(g.max() - g.min(), 1.0)
    b = [1 if v > 0.62 else (-1 if v < 0.3 else 0) for v in t]
    for _ in range(4):
        for k in range(len(b)):
            if abs(b[k] - b[k - 1]) > 1:
                # (the frame nearer the middle of the range gives way)
                j = k if abs(t[k] - 0.46) < abs(t[k - 1] - 0.46) else k - 1
                b[j] = 0
    return b


def far_leg(s, forward, cs):
    """Seen from the side on a wide step: the leg away from the viewer a step darker (`forward`:
    it is the one in front). The model draws both halves of a walk with the same leg leading;
    this is what tells the two halves apart."""
    a = s[..., 3] > 0
    h = a.shape[0]
    low = a[int(h * 0.9):].any(0)
    xs = np.where(low)[0]
    if len(xs) < 4:
        return s
    # The gap between the two feet (the widest run of empty columns between them).
    gaps, start = [], None
    for x in range(xs.min(), xs.max() + 1):
        if not low[x] and start is None:
            start = x
        if low[x] and start is not None:
            gaps.append((x - start, start, x))
            start = None
    if not gaps:
        return s
    _, g0, g1 = max(gaps)
    split = (g0 + g1) // 2
    out = s.copy()
    top = int(h * 0.74)
    sel = np.zeros_like(a)
    if forward:
        sel[top:, split:] = True      # (facing right: in front is to the right)
    else:
        sel[top:, :split] = True
    sel &= a & ~((s[..., 0] == INK[0]) & (s[..., 1] == INK[1]) & (s[..., 2] == INK[2]))
    if sel.any():
        dark = (s[..., :3][sel].astype(float) * 0.68).astype(np.uint8)
        out[..., :3][sel] = snap(dark.reshape(-1, 1, 3), cs).reshape(-1, 3)
    return out


def arm_swing(s, k):
    """Seen from the front or the back, where the legs show little: the arms take turns, the one
    on the left a pixel lower in the first half of the cycle, the one on the right in the second
    (what is outside the trunk between the shoulders and the hips)."""
    a = s[..., 3] > 0
    h, w = a.shape
    y0, y1 = int(h * 0.5), int(h * 0.8)
    band = a[y0:y1]
    if not band.any():
        return s
    # The trunk: the columns solid in nearly every row of the band; the arms are outside it.
    full = band.mean(0) > 0.85
    xs = np.where(full)[0]
    if len(xs) < 4:
        return s
    lo, hi = xs.min() + 2, xs.max() - 1
    out = s.copy()
    phase = k % 8
    if phase in (0, 1, 7):
        cols = slice(0, lo)
    elif phase in (3, 4, 5):
        cols = slice(hi, w)
    else:
        return s
    part = out[y0 - 2:y1 + 3, cols].copy()
    out[y0 - 1:y1 + 4, cols][part[..., 3] > 0] = part[part[..., 3] > 0]
    return out


def planted(s):
    """Whether a frame stands: both feet reach the floor (the legs' left and right half each have
    something in the lowest two rows) and they are not a stride apart."""
    a = s[..., 3] > 0
    h = a.shape[0]
    legs = a[int(h * 0.8):]
    xs = np.where(legs.any(0))[0]
    mid = (xs.min() + xs.max() + 1) // 2
    return bool(a[-2:, :mid].any() and a[-2:, mid:].any() and feet_spread(s) <= h * 0.42)


def standing(cands):
    """Of these frames, the one that stands best: feet close and both on the floor."""
    return min(cands, key=lambda f: feet_spread(f) * 2 - ground(f))


def neck_row(s):
    """The row where the head ends: the narrowest row between 28 % and 58 % of the height."""
    a = s[..., 3] > 0
    h = a.shape[0]
    lo, hi = int(h * 0.28), int(h * 0.58)
    w = a[lo:hi].sum(1).astype(float)
    # (the lowest of the narrowest rows: under the chin)
    return lo + int(np.where(w <= w.min() + 0.5)[0].max())


def head_lock(frames, min_match=0.72):
    """One head for a walk: the first frame's head (down to its neck) laid over every other frame
    where that frame's own head is: the place where the two heads' shapes cover each other best.
    A frame whose head has another shape (less than `min_match` in common) keeps its own.
    Returns the frames and how many were locked."""
    ref = frames[0]
    nr = neck_row(ref)
    head = ref[:nr]
    hm = head[..., 3] > 0
    cols = np.where(hm.any(0))[0]
    head = head[:, cols.min():cols.max() + 1]
    hm = head[..., 3] > 0
    hx = int(cols.min())
    hh, hw = hm.shape
    out = [ref]
    locked = 0
    for f in frames[1:]:
        pad = 8
        fa = np.pad(f[..., 3] > 0, pad)
        # (the frame's own head: what is solid above its own neck)
        fn = neck_row(f)
        own = fa.copy()
        own[pad + fn:] = False
        best = (-1.0, 0, 0)
        for dy in range(-4, 5):
            for dx in range(hx - 7, hx + 8):
                win = own[pad + dy:pad + dy + hh, pad + dx:pad + dx + hw]
                if win.shape != hm.shape:
                    continue
                inter = (win & hm).sum()
                union = (win | hm).sum() + own.sum() - win.sum()
                score = inter / max(union, 1)
                if score > best[0]:
                    best = (score, dy, dx)
        if best[0] < min_match:
            out.append(f)
            continue
        _, dy, dx = best
        g = np.pad(f, ((pad, pad), (pad, pad), (0, 0)))
        # The frame's own head goes (what is above its neck, in the head's columns and two more
        # each side), then the first frame's head comes in its place.
        # (only down to where the new head ends: a neck that showed below it stays)
        g[:pad + dy + hh, max(pad + dx - 2, 0):pad + dx + hw + 2][own[:pad + dy + hh, max(pad + dx - 2, 0):pad + dx + hw + 2]] = 0
        region = g[pad + dy:pad + dy + hh, pad + dx:pad + dx + hw]
        region[hm] = head[hm]
        out.append(crop(g))
        locked += 1
    return out, locked


def head_swap(ref, f):
    """The head of `ref` laid over `f` where its colours fit best (anchors.py finds it): for a pose
    whose arms are up beside the head, where head_lock's own reading of 'the head' fails. Only
    what lies under the new head goes."""
    nr = neck_row(ref)
    head = ref[:nr]
    cols_ = np.where((head[..., 3] > 0).any(0))[0]
    head = head[:, cols_.min():cols_.max() + 1]
    hm = head[..., 3] > 0
    pad = 6
    g = np.pad(f, ((pad, pad), (pad, pad), (0, 0)))
    hx, hy, _ = anchors_mod._find_head(g, head, hm, pad + 9)
    hx, hy = hx, max(hy, 1)
    hh, hw = hm.shape
    reg = g[hy:hy + hh, hx:hx + hw]
    # (the pose's own head is drawn smaller: the walk's head covers it; an arm beside it stays)
    reg[hm] = head[hm]
    return crop(g)


def bob(s, by):
    """Moves the body above the hips `by` rows (positive: lower) with the feet where they are."""
    if by == 0:
        return s
    hip = int(s.shape[0] * 0.66)
    if by > 0:
        # A row goes at the hips; the figure is a row shorter.
        return np.concatenate([s[:hip], s[hip + 1:]], 0)
    return np.concatenate([s[:hip], s[hip:hip + 1], s[hip:]], 0)


def sink(s, n):
    """A pose `n` pixels lower with its feet where they are: rows taken out between the chest and
    the knees (the body ducks), the top padded so the frame keeps its height."""
    h = s.shape[0]
    lo, hi = int(h * 0.48), int(h * 0.74)
    drop = set(np.round(np.linspace(lo, hi, n)).astype(int).tolist())
    keep = [y for y in range(h) if y not in drop]
    return crop(s[keep])


def breath(s):
    """The idle's second frame: chest and head one pixel lower, the feet where they are."""
    chest = int(s.shape[0] * 0.56)
    out = np.concatenate([np.zeros_like(s[:1]), s[:chest], s[chest + 1:]], 0)
    return out


def body_x(s):
    """Where the body is, across: the middle of the head and chest (the top 45 %)."""
    a = s[..., 3] > 0
    part = a[: max(int(a.shape[0] * 0.45), 1)]
    cols = part.sum(0).astype(float)
    return float((cols * (np.arange(len(cols)) + 0.5)).sum() / max(cols.sum(), 1.0))


def stand_height(row):
    return int(np.median([s.shape[0] for s in row]))


def build_moves(fid, palette, cols, fx, target, check, fw=1.0, extra=None, main=None):
    """A boss's other attacks: `src/<id>-move-<attack>.*` (three rows of three: side, front, back;
    windup, strike, follow-through) -> `<id>-moves.png` (three rows, three columns per attack, in
    the attacks' alphabetical order) and its glow sheet. Returns the "moves" table of figures.json:
    per attack the sheet, its cell and foot point, and the columns of "wind" and "strike".
    The pictures have no standing pose to measure: the size is the one at which the figure's own
    head (the walk's) fits the front row's windup best; every pose then takes that head, unless
    fixes name it in "move_own_head" (asleep on the floor, the head is another drawing)."""
    # (phase 2: an attack may have only its picture with the in-betweens, `<id>-mv-<attack>`, made without a first one)
    names = sorted({p.stem for p in SRC.glob(f"{fid}-move-*.*")} | {p.stem.replace("-mv-", "-move-", 1) for p in SRC.glob(f"{fid}-mv-*.*")})
    # (phase 4: fixes "mv_rule": {attack: other} an attack without a picture of its own: its ten columns start as the other's
    # drawings and the sheet ops draw it from the main sheet; the Meeting's slam is its own table raised and brought down)
    rule = fx.get("mv_rule", {})
    names = sorted(set(names) | {f"{fid}-move-{m}" for m in rule})
    if not names:
        return None
    sprites = {}
    lifts, mids = {}, {}
    for name in names:
        mid = name.split("-move-")[1]
        if mid in rule:
            name = f"{fid}-move-{rule[mid]}"
        # (second pass: the attack's picture with its in-betweens, three rows of five, when there is one)
        per = 3
        if list(SRC.glob(f"{fid}-mv-{rule.get(mid, mid)}.*")) and mid not in fx.get("no_mv", []):
            name, per = f"{fid}-mv-{rule.get(mid, mid)}", 5
        # (a picture that came with more poses a row than asked: fixes "mv_grid" says how many, and which five count)
        grid_n, picks = fx.get("mv_grid", {}).get(mid, [per, list(range(per))]) if per == 5 else (per, list(range(per)))
        per_out, per = per, grid_n
        st, sp, _ = read_sprites(name, 3, per, fx.get("cuts", {}).get(mid), fx.get("move_pitch", {}).get(mid), 6.5)
        ref = cols[1][0]
        nr = neck_row(ref)
        head = ref[:nr]
        hc = np.where((head[..., 3] > 0).any(0))[0]
        head = head[:, hc.min():hc.max() + 1]
        hm = head[..., 3] > 0
        f0 = target / max(st[1][0].shape[0], 1)
        best = (-1.0, f0)
        for f in ([fx["move_scale"][mid]] if mid in fx.get("move_scale", {}) else np.linspace(0.62, 1.3, 18) * f0):
            probe = ink(crop(resize_axis(resize_axis(st[1][0], f, 0), f, 1)), palette)
            _, _, score = anchors_mod._find_head(probe, head, hm, 12)
            if score > best[0]:
                best = (score, float(f))
        f = best[1]
        if mid not in fx.get("move_pitch", {}) and abs(f - fw) > 0.04:
            # (read again at the pixel size that needs the walk sheet's own factor and no other)
            st, sp, _ = read_sprites(name, 3, per, fx.get("cuts", {}).get(mid), round(sp * fw / f, 3), 6.5)
            f = fw
        lf = sprite_lifts(name, 3, per, fx.get("cuts", {}).get(mid))
        pk = [picks[f_] if isinstance(picks, dict) else picks for f_ in FACINGS]
        st = [[row[i] for i in pk[r_]] for r_, row in enumerate(st)]
        lf = [[row[i] for i in pk[r_]] for r_, row in enumerate(lf)]
        per = per_out
        own = fx.get("move_own_head", [])
        out = []
        for r in range(3):
            row = []
            for k in range(per):
                # (phase 4: fixes "move_sy": {attack: k} a picture drawn flatter than the main sheet, its rows k times as many: the
                # Meeting's table seen from a lower camera in its move pictures)
                spr = ink(crop(resize_axis(resize_axis(st[r][k], f * float(fx.get("move_sy", {}).get(mid, 1.0)), 0), f, 1)), palette)
                if mid not in own and f"{mid}:{FACINGS[r]}{k}" not in own:
                    spr = ink(head_swap(cols[r][8 if FACINGS[r] in fx.get("head_from_idle", []) else 0], spr), palette)
                # (the main sheet's recolours hold here too: what the figure does not carry stays out)
                table = fx.get("recolour", {}).get(FACINGS[r], {})
                if table:
                    band = spr[int(spr.shape[0] * float(fx.get("recolour_below", 0.0))):]
                    for ca_, cb_ in table.items():
                        ca, cb = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (ca_, cb_)]
                        mm = (band[..., 0] == ca[0]) & (band[..., 1] == ca[1]) & (band[..., 2] == ca[2]) & (band[..., 3] > 0)
                        band[..., :3][mm] = cb
                row.append(spr)
            # (third pass: single poses drawn again, fixes "mv_src": {attack: {row: {pose: "fix:n"}}}; pose 5 is the drawing
            # between the windup and the blow ("into"), which no first picture has)
            into = None
            for k_, ref_ in fx.get("mv_src", {}).get(mid, {}).get(FACINGS[r], {}).items():
                kind_, n_ = ref_.split(":")
                spr = ink(extra[kind_][int(n_)], palette) if kind_ != "main" else cols[r][int(n_)]
                if kind_ != "main" and mid not in own and f"{mid}:{FACINGS[r]}{k_}" not in own:
                    spr = ink(head_swap(cols[r][8 if FACINGS[r] in fx.get("head_from_idle", []) else 0], spr), palette)
                if int(k_) == 5:
                    into = spr
                else:
                    row[int(k_)] = spr
                    lf[r][int(k_)] = 0
            for k_ in fx.get("mv_mirror", {}).get(mid, {}).get(FACINGS[r], []):
                row[int(k_)] = row[int(k_)][:, ::-1]
            row.append(into)
            out.append(row)
        # Eight drawings a row: the way into the windup, its two hold drawings, the blow, the held blow's second drawing
        # (by rule), the drawing between blow and follow-through, the follow-through, the way back up.
        still = mid in fx.get("move_still", [])       # (a blow that lies still: its second drawing breathes)
        rows8, lift8, mid8 = [], [], []
        for r, row in enumerate(out):
            fac = FACINGS[r]
            hold2 = ink(sink(row[1], 1) if still else push(row[1], fac), palette)
            into = row[-1]
            lv = [live(row[0], lvl, fx.get("mv_live", {}).get(mid, {}).get(fac, fx.get("mv_live", {}).get(mid, {}).get("all"))) for lvl in (1, 2, 3)]
            holds = [ink(x[0], palette) for x in lv]
            if per == 5:
                r8 = [ink(sink(row[0], 2), palette), row[0]] + holds + [row[1], hold2, row[2], row[3], row[4]]
                l8 = [lf[r][i] for i in (0, 0, 0, 0, 0, 1, 1, 2, 3, 4)]
            else:
                r8 = [ink(sink(row[0], 2), palette), row[0]] + holds + [row[1], hold2, row[2], row[2], ink(sink(row[2], 1), palette)]
                l8 = [lf[r][i] for i in (0, 0, 0, 0, 0, 1, 1, 2, 2, 2)]
            if into is not None:
                # (the blow's first drawing is the way into it; its second the blow itself: they alternate every four
                # ticks, the blow lasts nine: way in, blow, a tick of the way in again on the way out)
                r8[5], r8[6] = into, row[1]
                l8[5] = 0
            l8 = [int(round(v / sp * f)) for v in l8]
            l8 = [v if v >= 2 else 0 for v in l8]
            # (phase 3, f6 gate 2: fixes "mv_lift": {attack: {row or "all": {column: px}}} stands a drawing that many pixels
            # off the floor, columns 0-9 of the move: the CTO stands on his drone's deck; the cell grows to hold it)
            mlift = fx.get("mv_lift", {}).get(mid, {})
            for k_, v_ in {**mlift.get("all", {}), **mlift.get(fac, {})}.items():
                l8[int(k_)] = int(v_)
            # Where a pose stands: its body's middle over the foot point; fixes "move_foot" names a foot instead
            # (a charge: the rear foot stays where the windup's is).
            which = fx.get("move_foot", {}).get(mid)
            if which:
                base = feet_at(r8[1], which if fac == "s" else "mid") - body_x(r8[1])
                m8 = [feet_at(x, which if fac == "s" else "mid") - base if l8[i] == 0 else body_x(x) for i, x in enumerate(r8)]
            else:
                m8 = [body_x(x) for x in r8]
            m8[0] = m8[1]
            for i_ in (2, 3, 4):
                m8[i_] = m8[1] + lv[i_ - 2][1]
            if into is None:
                m8[6] = m8[5] + push_dx(r8[5])
            rows8.append(r8)
            lift8.append(l8)
            mid8.append(m8)
        sprites[mid], lifts[mid], mids[mid] = rows8, lift8, mid8
        print(f"  {name}: read at pitch {sp:.2f}, x{f:.2f} (head fit {best[0]:.2f})")
    NM = 10
    # (phase 3, f6 code review M1: fixes "mv_pad": n, or [sides, top], gives the moves cell that many more pixels to the left
    # and the right of the foot point and above it, for what the sheet ops draw past the read drawings: the CTO's ride
    # pastes him onto the drone's deck and the drone's arm reaches past his side; the ops' points and boxes count from the
    # foot point, so they keep their places. The width still rounds to a multiple of four, so the foot moves by twos.)
    pad = fx.get("mv_pad", 0)
    pad_x, pad_y = (int(pad), int(pad)) if isinstance(pad, (int, float)) else (int(pad[0]), int(pad[1]))
    half = max(int(np.ceil(max(mids[k][r][i], s.shape[1] - mids[k][r][i]))) for k, m in sprites.items() for r, row in enumerate(m) for i, s in enumerate(row)) + 1 + pad_x
    top = max(s.shape[0] + lifts[k][r][i] for k, m in sprites.items() for r, row in enumerate(m) for i, s in enumerate(row)) + 1 + pad_y
    cw, ch = (half * 2 + 3) // 4 * 4, (top + 1 + 3) // 4 * 4
    foot = (cw // 2, ch - 1)
    sheet = Image.new("RGBA", (cw * NM * len(sprites), ch * 3), (0, 0, 0, 0))
    table = {}
    for n, (mid, m) in enumerate(sprites.items()):
        for r in range(3):
            for k in range(NM):
                spr = m[r][k]
                x = (n * NM + k) * cw + foot[0] - int(round(mids[mid][r][k]))
                x = min(max(x, (n * NM + k) * cw), (n * NM + k + 1) * cw - spr.shape[1])
                sheet.alpha_composite(Image.fromarray(spr, "RGBA"), (x, r * ch + foot[1] - spr.shape[0] - lifts[mid][r][k]))
        b = n * NM
        table[mid] = {"sheet": f"figures/{fid}-moves.png", "glow": f"figures/{fid}-moves-glow.png", "cell": [cw, ch], "foot": list(foot),
                      "wind": [b, b + 1, b + 2, b + 3, b + 4], "strike": [b + 5, b + 6, b + 7, b + 8], "recover": [b + 9]}
        # (phase 3: fixes "mv_meta": {attack: {...}} adds keys to the move's entry, e.g. "strike_cycle": every strike
        # drawing in turn while the blow lasts, the last in the recovery: a bounce of rise, apex, fall, land;
        # "wind_fill": true, the engine picks the "wind" list's entry by the windup's fill, not by ticks; "top": true,
        # measured below, after the ops)
        table[mid].update(fx.get("mv_meta", {}).get(mid, {}))
    px = np.asarray(sheet).copy()
    if main is not None:
        # One palette per figure (1c): a moves sheet uses the main sheet's colours and no others (fixes "move_colours"
        # names what a move alone shows: a mug, a keyboard); anything else goes to the nearest of them.
        mpx = main[0]
        own_c = np.unique(mpx[mpx[..., 3] > 0][:, :3], axis=0)
        hx3 = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        own_c = np.array(own_c.tolist() + [hx3(c) for c in fx.get("move_colours", [])], np.uint8)
        solid = px[..., 3] > 0
        px[..., :3][solid] = snap(px[solid][:, :3].reshape(-1, 1, 3), own_c).reshape(-1, 3)
    sheet_ops(px, [o for o in fx.get("ops", []) if o.get("sheet") == "moves"], cw, ch, foot, main)
    # (phase 3, code review f7-2 M3/L2: fixes mv_meta "top": true measures the top of each of the move's ten drawings,
    # buffer pixels above the foot point, one list per row of the sheet (top_from: the move's first column), for the
    # engine's push under the top bar and the status icon over the head: the CTO's ride stands on his drone's deck)
    for n, mid in enumerate(sprites):
        if table[mid].get("top") is True:
            rows_t = []
            for r in range(3):
                row_t = []
                for k in range(NM):
                    a = px[r * ch:(r + 1) * ch, (n * NM + k) * cw:(n * NM + k + 1) * cw, 3]
                    ys = np.nonzero(a.max(axis=1))[0]
                    row_t.append(int(foot[1] - ys.min() + 1) if len(ys) else 0)
                rows_t.append(row_t)
            table[mid]["top"] = rows_t
            table[mid]["top_from"] = n * NM
    sheet = Image.fromarray(px, "RGBA")
    sheet.save(OUT / "figures" / f"{fid}-moves.png", optimize=True)
    g = np.zeros_like(px)
    gm = np.zeros(px.shape[:2], bool)
    for c in CYAN:
        gm |= (px[..., 0] == c[0]) & (px[..., 1] == c[1]) & (px[..., 2] == c[2]) & (px[..., 3] > 0)
    g[gm] = px[gm]
    Image.fromarray(g, "RGBA").save(OUT / "figures" / f"{fid}-moves-glow.png", optimize=True)
    if check:
        check.mkdir(parents=True, exist_ok=True)
        bg = Image.new("RGBA", sheet.size, (40, 58, 72, 255))
        bg.alpha_composite(sheet)
        bg.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(check / f"{fid}-moves.png")
    return table


def sheet_ops(px, ops, cw, ch, foot, other=None):
    """Hand fixes on a finished sheet, as data (fixes "ops", in order). A cell is [row, column]; a box is [x0, y0, x1, y1]
    and a point [x, y], both counted from the cell's foot point (x to the right, y down: above the floor is negative),
    x1 and y1 not included.
      {"op": "paste", "from": cell, "box": box, "to": cell or [cells], "at": point, "flip": bool, "under": bool, "only": bool, "colours": [...]}
          a piece of one cell laid in another with its top left at "at" ("under": only where nothing is drawn yet;
          "only": only where something is drawn already; "colours": only its pixels of those colours); "at" may be left out (the same place)
      {"op": "erase", "at": cell or [cells], "box": box, "colours": ["#RRGGBB", ...]}   (only those colours, when named)
      {"op": "move", "at": cell, "box": box, "by": [dx, dy]}     a piece moved inside its cell
      {"op": "stretch", "at": cell or [cells], "axis": "y"|"x", "line": n, "by": k}   phase 3: a whole-pixel squash or stretch
          of a small thing's drawing: k > 0 doubles the row (column) at "line" (counted from the foot point) k times, k < 0
          takes |k| rows (columns) out there. Rows: what is above the line moves up (down), the soles stay on the ground.
          Columns: the left part moves out by half of it, the right part by the rest, so the middle stays; "rows": [y0, y1]
          limits a widening to those rows (from the foot point), the rest of the drawing stays as it is
      {"op": "cell", "to": cell or [cells], "from": cell, "by": [dx, dy]}   a whole drawing copied over another
      {"op": "graft", "to": cell, "legs": cell, "upper": cell, "cut": [yl, yu], "dx": n}   the legs of one drawing (rows
          from yl down) under the upper body of another (its rows above yu, laid so that yu falls on yl), moved dx;
          "band": true takes the whole other drawing down to row "hips" and from there only the walk's legs, as wide as its feet
      {"op": "loose", "at": cell or [cells], "keep": n}          drops every piece not joined to the largest `n` (default 1)
      {"op": "turn", "from_row": 1, "to_row": 0, "cols": "all", "at_x": x, "flank": n, "drop": [x, ...], "flank_map": {...},
       "seam": {...}, "top": [...], "dx": n}   phase 3, f6: a box's side row from its front row by rule (a flank of n pixels
          left of column at_x, its rows the face's own left edge through flank_map, the corner through seam; see the op)
      {"op": "lift", "at": cell or [cells], "line": y, "x": [x0, x1], "by": n, "fill": ["#RRGGBB", ...]}   phase 3: what is
          above row "line" between columns x0 and x1 lifted n pixels, the band it leaves filled (a lid that rises over
          the paper, the last colour at the bottom, ink at both ends)
      {"op": "lean", "to": cell or [cells], "from": cell, "by": [dx, dy], "hip": y, "neck": y, "head_by": [dx, dy], "loose": [...], "feet": y}
          phase 3: a drawing (of "from", else the cell's own) with what is above row "hip" (from the foot point) moved
          by [dx, dy] and the legs where they stand (sway(): a hanging hand and what it holds move with the arm); what is
          above row "neck" moves "head_by" further (a head thrown back). A big figure's hit: a flinch, the prop in the hand;
          "feet": the soles' row when the drawing stands off the floor (the legs are what reaches it)
      {"op": "recolour", "at": cell or [cells], "box": box, "map": {"#from": "#to"}}
      {"op": "fill", "at": cell or [cells], "box": box, "colour": "#RRGGBB"}
      {"op": "cyan_eyes", "at": cell or [cells], "box": box}   phase 2: white eyes of a possessed drawing to the possessed cyan
      {"op": "screen", "at": cell or [cells], "colours": [...], "low": "#RRGGBB", "band": 0.35, "heart": "#RRGGBB", "gap": bool}
          phase 2: a held screen's flat white as a slide (a lower band, a heart); "gap" parts it from the head under it
      {"op": "stripes", "at": cell or [cells], "box": box, "colours": [...], "ramp": [...], "shade": "#RRGGBB", "dark": [...], "every": n}
          phase 2: the pixels of "colours" in the box striped by rows from their top (a rainbow scarf the reading flattened)
      {"op": "ink", "at": cell or [cells]}                       the outline drawn again after an edit
      {"op": "flip", "at": cell or [cells], "box": box}          a drawing mirrored left to right about the foot point (what
          is carried changes hands); with a box (it must lie evenly about the foot point) only that part
      {"op": "art", "at": cell or [cells], "pt": point, "rows": ["..ab", ...], "key": {"a": "#RRGGBB"}}   pixels drawn by
          hand, the first row's first letter at "pt": "." leaves a pixel as it is, "_" takes it out, "#" is ink; "under": true
          draws only where nothing is drawn yet (a thing behind the figure)
      {"op": "shade", "at": cell or [cells], "box": box, "light": "#RRGGBB", "mid": "#RRGGBB", "grow": n}   the lit patch of
          a face (colour "light" on "mid") n rings larger (n > 0) or smaller (n < 0; "half": true takes only its lower and right edge): one skin ramp, lit as
          the stance is
      {"op": "shear", "at": cell or [cells], "box": box, "stays": "left|right|top|bottom", "by": n, "curve": 1.0, "colours": [...]}
          a tail or a limb swung about the end that stays: the far end moves "by" pixels (across the box's length)
      {"op": "rot", "at": cell or [cells], "box": box, "pivot": point, "deg": a, "by": [dx, dy]}   a piece turned about a point
      {"op": "outline", "at": cell or [cells], "box": box}       ink laid round what an edit left bare
      {"op": "dome", "at": cell or [cells], "box": box, "base": "#RRGGBB", "light": [...], "lit": 0.45, "wx": 1.0}   phase 3: a
          round head of hair from behind in two flat steps: the speckled light pixels of its largest patch to the base, one
          lit patch at its top left
      {"op": "tendril", "at": cell or [cells], "box": box, "map": {"#from": "#to"}}   phase 3: the thin pixels (one or two
          wide: not in a 3 x 3 opening of what is drawn) of those colours in the box recoloured: a tentacle drawn in a suit's colours
      {"op": "garment", "at": cell(s) or "all", "map": {...}, "hip": 0.28, "neck": 0.7, "keep": [...], "keep_grow": 2,
          "keep_below": 0.6, "keep_box": {"u": box, "u:12": box}}   phase 3: a clothing mass in a hue of its own: the colours
          of "map" recoloured between the collar ("neck") and the hips ("hip"), shares of the way from the soles to the top of
          the head (the highest row "wide" (9) pixels wide), the legs below keep theirs; above the collar only what joins the
          mass below it (a raised sleeve, never a speck of hair); what is carried in the same colours is left: near a colour
          of "keep" in the lower "keep_below" of the figure, or inside its "keep_box" (per row, or per "row:column")
      {"op": "eyes", "at": "all"}                                a white core in every flat glowing eye ("all": every cell)
      {"op": "plaque", "at": cell(s) or "all", "colours": [...], "shade": "#RRGGBB", "min": n, "rows": [...], "key": {...}, "above": y}
          phase 2: every flat light patch (its middle above row y of the foot point, when given) of those colours (a placard) of at least `min` pixels gets a shade step on its
          lower and right edge and the small mark `rows` (as "art") laid on its middle, only on the patch's own pixels
      {"op": "plain", "at": cell(s) or "all", "colours": [...], "into": [...], "box": box, "keep_edge": bool, "edge_below": y}
          phase 3, f7 g3: a pinstripe taken out: its pixels take the commonest neighbouring colour of "into" (one cloth)
      {"op": "prop", "at": cell(s) or "all", "colours": [...], "seed": [...], "map": {...}, "box": box}   phase 3, f7 g3:
          the pieces of "colours" that hold a "seed" colour recoloured (a held prop out of the shots' pink)
    fixes "more": [column, ...] appends columns after the build's own, each a copy of the column named, for ops to
    work into a drawing of its own (a throw, a push-off); fixes "clips" names them, fixes "meta" adds keys to the
    figure's entry in figures.json.
    "sheet": "moves" names a boss's moves sheet (the columns count through all its attacks); a paste there may say
    "from_sheet": "main" (the piece comes from the figure's main sheet, its box counted from that sheet's foot point).
    Third-phase hand work (1c): every transplant and pixel edit is one of these, so a rebuild draws it again."""
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))

    def cells(v):
        if v == "all":
            return [[r, c] for r in range(px.shape[0] // ch) for c in range(px.shape[1] // cw)]
        return [v] if isinstance(v[0], int) else v

    def view(cell):
        r, c = cell
        return px[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]

    def box_of(b):
        x0, y0, x1, y1 = b
        return max(foot[1] + y0, 0), min(foot[1] + y1, ch), max(foot[0] + x0, 0), min(foot[0] + x1, cw)
    for o in ops:
        kind = o["op"]
        if kind == "paste":
            y0, y1, x0, x1 = box_of(o["box"])
            if o.get("from_sheet") and other is not None:
                opx, ocw, och, ofoot = other
                fr, fc = o["from"]
                bx0, by0, bx1, by1 = o["box"]
                piece = opx[fr * och:(fr + 1) * och, fc * ocw:(fc + 1) * ocw][max(ofoot[1] + by0, 0):min(ofoot[1] + by1, och), max(ofoot[0] + bx0, 0):min(ofoot[0] + bx1, ocw)].copy()
            else:
                piece = view(o["from"])[y0:y1, x0:x1].copy()
            if o.get("flip"):
                piece = piece[:, ::-1]
            for cell in cells(o["to"]):
                ax, ay = o.get("at", [o["box"][0], o["box"][1]])
                # (clipped to the cell: a piece laid partly outside it keeps what falls inside)
                ty, tx = foot[1] + ay, foot[0] + ax
                sy, sx = max(-ty, 0), max(-tx, 0)
                pc = piece[sy:, sx:]
                ty, tx = ty + sy, tx + sx
                pc = pc[:max(min(pc.shape[0], ch - ty), 0), :max(min(pc.shape[1], cw - tx), 0)]
                dst = view(cell)[ty:ty + pc.shape[0], tx:tx + pc.shape[1]]
                piece_c = pc
                m = piece_c[..., 3] > 0
                if "colours" in o:
                    # (phase 3: only the piece's pixels of these colours, a tentacle off a drawing without what it lies on)
                    mc = np.zeros_like(m)
                    for c in o["colours"]:
                        mc |= (piece_c[..., :3] == hx(c)).all(-1)
                    m &= mc
                if o.get("under"):
                    m &= dst[..., 3] == 0
                if o.get("only"):
                    m &= dst[..., 3] > 0
                dst[m] = piece_c[m]
        elif kind == "erase":
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o.get("box", [-cw, -ch, cw, ch]))
                part = view(cell)[y0:y1, x0:x1]
                m = part[..., 3] > 0
                if "colours" in o:
                    mm = np.zeros_like(m)
                    for c in o["colours"]:
                        mm |= (part[..., :3] == hx(c)).all(-1)
                    m &= mm
                part[m] = 0
        elif kind == "move":
            y0, y1, x0, x1 = box_of(o["box"])
            v = view(o["at"])
            piece = v[y0:y1, x0:x1].copy()
            v[y0:y1, x0:x1] = 0
            dx, dy = o["by"]
            dst = v[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            m = piece[..., 3] > 0
            dst[m] = piece[m]
        elif kind == "stretch":
            ax = o.get("axis", "y")
            k = int(o["by"])
            for cell in cells(o["at"]):
                v = view(cell)
                src = v.copy()
                v[:] = 0
                if ax == "y":
                    ln = foot[1] + int(o["line"])
                    if k >= 0:
                        # rows 0..ln up by k; row ln repeated k+1 times
                        v[ln:] = src[ln:]
                        for j in range(k + 1):
                            if 0 <= ln - j < ch:
                                v[ln - j] = src[ln]
                        v[:max(ln - k, 0)] = src[k:ln] if ln - k > 0 else v[:0]
                    else:
                        n = -k
                        v[ln:] = src[ln:]
                        # rows ln-n..ln-1 go; what is above them comes down by n
                        v[n:ln] = src[0:ln - n]
                else:
                    ln = foot[0] + int(o["line"])
                    if "rows" in o:
                        # (only these rows, [y0, y1) from the foot point, are widened or narrowed: a cap, not its stem)
                        ry0, ry1 = foot[1] + int(o["rows"][0]), foot[1] + int(o["rows"][1])
                        keep_rows = np.ones(ch, bool)
                        keep_rows[max(ry0, 0):min(ry1, ch)] = False
                        v[keep_rows] = src[keep_rows]
                        sel = ~keep_rows
                    else:
                        sel = np.ones(ch, bool)
                    full = src
                    src = np.zeros_like(full)
                    src[sel] = full[sel]
                    if k >= 0:
                        lft, rgt = k // 2, k - k // 2
                        # the left part out by lft, column ln repeated over [ln - lft, ln + rgt], the right part out by rgt
                        if ln - lft > 0:
                            v[:, :ln - lft] = src[:, lft:ln]
                        for j in range(-lft, rgt + 1):
                            if 0 <= ln + j < cw:
                                v[:, ln + j] = src[:, ln]
                        w_r = cw - (ln + rgt + 1)
                        if w_r > 0:
                            v[:, ln + rgt + 1:] = src[:, ln + 1:ln + 1 + w_r]
                    else:
                        n = -k
                        lft, rgt = n // 2, n - n // 2
                        # columns ln-lft .. ln+rgt-1 go; the left part moves right by lft, the right part left by rgt
                        v[:, lft:ln] = src[:, :ln - lft]
                        v[:, ln:cw - rgt] = src[:, ln + rgt:]
                    # (rows left out of the widening keep the drawing as it was, on top of nothing: put them back)
                    v[~sel] = full[~sel]
        elif kind == "cell":
            src = view(o["from"]).copy()
            dx, dy = o.get("by", [0, 0])
            for cell in cells(o["to"]):
                v = view(cell)
                v[:] = 0
                v[max(dy, 0):ch + min(dy, 0), max(dx, 0):cw + min(dx, 0)] = src[max(-dy, 0):ch + min(-dy, 0), max(-dx, 0):cw + min(-dx, 0)]
        elif kind == "graft":
            # (the throw while walking: the legs of one drawing under the upper body of another, joined at a row;
            # "cut": [legs row, upper row] in cell pixels, the upper body's row "upper row" lands on "legs row";
            # "dx": the upper body moved sideways so its chest stands over the legs' hips)
            legs = view(o["legs"]).copy()
            upper = view(o["upper"]).copy()
            yl, yu = o["cut"]
            dx = int(o.get("dx", 0))
            out = np.zeros_like(legs)
            out[yl:] = legs[yl:]
            dy = yl - yu
            # (what of the upper body would land above the cell, a fist raised high, stays: the upper body
            # sits that much lower and loses as many rows at the waist instead)
            top = np.where(upper[:yu, :, 3].any(1))[0]
            if len(top) and top[0] + dy < 0:
                dy = -int(top[0])
            tx0, tx1 = max(dx, 0), cw + min(dx, 0)
            if o.get("band"):
                # (front and back: the whole upper drawing, its hands too, down to the hips ("hips", a row); from there
                # only the band of the legs, as wide as the walk's feet, and that from the walk: neither the walk's
                # swinging hands nor the other drawing's wider stance show beside it)
                out[:] = 0
                for y in range(ch):
                    ty = y + dy
                    if 0 <= ty < ch:
                        out[ty, tx0:tx1] = upper[y, tx0 - dx:tx1 - dx]
                rows = np.where(legs[..., 3].any(1))[0]
                feet = legs[rows.max() - 2:rows.max() + 1, :, 3].any(0)
                xs = np.where(feet)[0]
                b = int(max(abs(xs.min() - foot[0]), abs(xs.max() - foot[0])))
                x0, x1 = max(foot[0] - b, 0), min(foot[0] + b + 1, cw)
                yh = max(int(o.get("hips", yl)), yl)
                # (below the hips the other drawing's legs and stance go: every piece there that reaches its own bottom
                # rows; a fist, a cable or a hand that hangs low stays)
                low = out[yh:].copy()
                lab, n = ndi.label(low[..., 3] > 0, structure=np.ones((3, 3)))
                orows = np.where(out[..., 3].any(1))[0]
                bottom = (orows.max() - 2 - yh) if len(orows) else low.shape[0]
                for i in range(1, n + 1):
                    if (np.where(lab == i)[0] >= bottom).any():
                        low[lab == i] = 0
                out[yh:] = low
                out[yh:, x0:x1] = np.where(legs[yh:, x0:x1, 3:4] > 0, legs[yh:, x0:x1], out[yh:, x0:x1])
            else:
                for y in range(0, yu):
                    ty = y + dy
                    if 0 <= ty < yl:
                        out[ty, tx0:tx1] = upper[y, tx0 - dx:tx1 - dx]
            for cell in cells(o["to"]):
                view(cell)[:] = out
        elif kind == "lean":
            # (phase 3, f5 gate g2: a boss's hit as a flinch that keeps what he holds, made from a drawing by rule)
            src = view(o["from"]).copy() if "from" in o else None
            hip_y = foot[1] + int(o.get("hip", -26))
            neck = foot[1] + int(o["neck"]) if "neck" in o else None
            loose_c = [hx(c) for c in o.get("loose", [])]
            for cell in cells(o["to"]):
                v = view(cell)
                base = src if src is not None else v.copy()
                # (phase 3, f6 gate 2: "feet", the soles' row from the foot point, for a drawing that stands off the floor)
                v[:] = sway(base, hip_y, foot[1] + int(o.get("feet", 0)), loose_c, tuple(o["by"]), neck, tuple(o.get("head_by", (0, 0))))
        elif kind == "lift":
            # (phase 3, f5 gate g2: the Big Printer's paper_storm windup had no tell: its lid lifts and rattles over a
            # band of paper) what is above row "line" and inside columns "x" [x0, x1] (from the foot point, both
            # included) moves up "by" pixels; the band it leaves is filled, row by row from the top with the colours of
            # "fill" (the last one at the bottom), ink at both ends
            for cell in cells(o["at"]):
                v = view(cell)
                L = int(o["by"])
                if L <= 0:
                    continue
                yl = foot[1] + int(o["line"])
                xa, xb = (foot[0] + int(o["x"][0]), foot[0] + int(o["x"][1])) if "x" in o else (0, cw - 1)
                top = v[:yl, xa:xb + 1].copy()
                v[:yl, xa:xb + 1] = 0
                v[:yl - L, xa:xb + 1] = top[L:]
                fill = [hx(c) for c in o.get("fill", ["#FFFFFF"])]
                for k in range(L):
                    y = yl - L + k
                    col = fill[min(k, len(fill) - 1)] if k < L - 1 or L == 1 else fill[-1]
                    v[y, xa + 1:xb] = col + (255,)
                    v[y, xa] = INK + (255,)
                    v[y, xb] = INK + (255,)
        elif kind == "turn":
            # (phase 3, f6: the Big Printer's side row was another machine, a taller box on four long legs: every turn
            # popped 5-8 px) a box's side row made from its front row by rule, so the three facings are one machine:
            # the front drawing with the columns "drop" (from the foot point) taken out of its face (foreshortened), a
            # flank "flank" pixels wide on the trailing (left) side, each row the colour of the face's own left edge
            # (the lid, the bands, the base wrap round the corner), the corner a step darker ("seam" map, the lid's top
            # surface has none), what is left of the body (an ear, a cable) and the near feet laid out with it, the far
            # foot where the front's left foot stood; everything moved "dx" so the box keeps its middle. The heights,
            # the feet and the soles are the front's, so a turn changes no height.
            fr, tr = int(o.get("from_row", 1)), int(o.get("to_row", 0))
            F = int(o["flank"])
            drop = [foot[0] + int(d) for d in o.get("drop", [])]
            seam_map = {hx(a): hx(b) for a, b in o.get("seam", {}).items()}
            flank_map = {hx(a): hx(b) for a, b in o.get("flank_map", {}).items()}
            xs0 = foot[0] + int(o["at_x"])
            top_c = [hx(c) for c in o.get("top", [])]
            dx = int(o.get("dx", 0))
            cs = range(px.shape[1] // cw) if o.get("cols", "all") == "all" else o["cols"]
            for c in cs:
                src = view([fr, c])
                keep = [x for x in range(cw) if x not in drop]
                S = np.zeros((ch, cw + F + 4, 4), px.dtype)
                S[:, :len(keep)] = src[:, keep]
                xs = xs0
                mx = foot[0] - sum(1 for d in drop if d < foot[0])     # the middle column after the drops
                O = np.zeros_like(S)
                solid = S[..., 3] > 0
                is_ink = solid & (S[..., 0] == INK[0]) & (S[..., 1] == INK[1]) & (S[..., 2] == INK[2])
                body = [y for y in range(ch) if solid[y, mx]]
                top_b = min(body) if body else ch
                bot_b = max(body) if body else -1
                for y in range(ch):
                    row = S[y]
                    if top_b <= y <= bot_b and solid[y, mx]:
                        # the face's left edge in this row: the first drawn pixel from the seam column on (a rounded lid
                        # corner starts a few columns in); its first interior colours give the flank's colour
                        j = next((k for k in range(0, 6) if solid[y, xs + k]), None)
                        if j is None:
                            O[y, :xs] = row[:xs]
                            O[y, xs + F:xs + F + cw - xs] = row[xs:cw]
                            continue
                        e = xs + j
                        if is_ink[y, mx]:
                            col = INK
                        else:
                            inner = [tuple(row[x, :3]) for x in range(e + 1, e + 5) if solid[y, x] and not is_ink[y, x]]
                            col = max(set(inner), key=inner.count) if inner else INK
                        O[y, :e + 1] = row[:e + 1]
                        fc = flank_map.get(col, col)
                        O[y, e + 1:e + 1 + F] = fc + (255,)
                        O[y, e + 1 + F:e + 1 + F + cw - e - 1] = row[e + 1:cw]
                        O[y, e + F] = seam_map.get(col, col) + (255,)
                        if col in top_c:
                            # (the lid's top runs on round the corner: the face's own rounded corner and its shading go)
                            for x in range(e + 1 + F, e + 4 + F):
                                if O[y, x, 3] and tuple(O[y, x, :3]) != col and sum(O[y, x, :3]) < 600:
                                    O[y, x, :3] = col
                    elif y > bot_b:
                        # feet: the far foot where the front's left foot stood, the near ones moved out with the face
                        O[y, :mx] = row[:mx]
                        sh = row[xs:cw]
                        m = sh[..., 3] > 0
                        O[y, xs + F:xs + F + sh.shape[0]][m] = sh[m]
                    else:
                        O[y, :xs] = row[:xs]
                        O[y, xs + F:xs + F + cw - xs] = row[xs:cw]
                # the flank's own outline below it (the base's bottom edge), where the rows above left it open
                for x in range(xs, xs + F + 1):
                    ys = np.where(O[:, x, 3] > 0)[0]
                    ys = ys[ys <= bot_b] if len(ys) else ys
                    if len(ys) and ys.max() + 1 < ch and O[ys.max() + 1, x, 3] == 0:
                        O[ys.max() + 1, x] = INK + (255,)
                # (f6 code review L1: what "dx" or the flank would push past the cell is an error, not a silent crop)
                lost_l, lost_r = O[:, :max(0, -dx), 3], O[:, max(0, cw - dx):, 3]
                assert not lost_l.any() and not lost_r.any(), (
                    f"turn: cell [{tr}, {c}] would lose {int((lost_l > 0).sum())} px on the left and {int((lost_r > 0).sum())} "
                    f"on the right (dx {dx}, flank {F}, cell {cw} wide): change dx or flank")
                out = np.zeros_like(src)
                for x in range(cw):
                    sx = x - dx
                    if 0 <= sx < O.shape[1]:
                        out[:, x] = O[:, sx]
                view([tr, c])[:] = out
        elif kind == "loose":
            for cell in cells(o["at"]):
                v = view(cell)
                labm, n = ndi.label(v[..., 3] > 0, structure=np.ones((3, 3)))
                if n > 1:
                    area = ndi.sum(v[..., 3] > 0, labm, range(1, n + 1))
                    for i in np.argsort(-area)[int(o.get("keep", 1)):]:
                        v[labm == i + 1] = 0
        elif kind == "recolour":
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o.get("box", [-cw, -ch, cw, ch]))
                part = view(cell)[y0:y1, x0:x1]
                for a_, b_ in o["map"].items():
                    part[..., :3][(part[..., :3] == hx(a_)).all(-1) & (part[..., 3] > 0)] = hx(b_)
        elif kind == "garment":
            # (phase 3, floor 6 gate 1: the Programmer was grey hair, grey jumper and grey trousers, in the stage-2 skin
            # grey-teal too, on the server room's slate floor: one clothing mass in a hue of its own) the colours of "map"
            # recoloured above the hips, the legs below them keep theirs. The hips lie "hip" (a share) of the way from the
            # soles to the top of the head, the highest row at least "wide" pixels wide (a raised fist or prop does not
            # count, a crouch has its hips lower). What is carried in the same colours is left: every pixel within
            # "keep_grow" of a colour of "keep" (the keyboard's own greys) in the lower "keep_below" of the figure
            fr = float(o.get("hip", 0.28))
            wide = int(o.get("wide", 9))
            mp = [(hx(a_), hx(b_)) for a_, b_ in o["map"].items()]
            for cell in cells(o["at"]):
                v = view(cell)
                a = v[..., 3] > 0
                rows_w = np.where(a.sum(1) >= wide)[0]
                if not len(rows_w):
                    continue
                tall = foot[1] - rows_w.min()
                go = a & ~(v[..., :3] == INK).all(-1)
                go[int(round(foot[1] - fr * tall)):] = False
                if o.get("keep"):
                    kp = np.zeros_like(a)
                    for c in o["keep"]:
                        kp |= a & (v[..., :3] == hx(c)).all(-1)
                    kp[:int(round(foot[1] - float(o.get("keep_below", 0.6)) * tall))] = False
                    if kp.any():
                        kp = ndi.binary_dilation(kp, iterations=int(o.get("keep_grow", 2)))
                    go &= ~kp
                kb = o.get("keep_box", {})
                kb = kb.get(f"{'sdu'[cell[0]]}:{cell[1]}", kb.get("sdu"[cell[0]]))
                if kb:
                    y0, y1, x0, x1 = box_of(kb)
                    go[y0:y1, x0:x1] = False
                if "neck" in o:
                    # (above the collar only what joins the jumper below it: a raised sleeve, never a grey speck of hair,
                    # a lens's rim or a tentacle's tip)
                    ny = int(round(foot[1] - float(o["neck"]) * tall))
                    cm = np.zeros_like(a)
                    for a_, _ in mp:
                        cm |= go & (v[..., :3] == a_).all(-1)
                    lab, _ = ndi.label(cm)
                    joined = set(np.unique(lab[ny:])) - {0}
                    go[:ny] &= np.isin(lab[:ny], list(joined))
                for a_, b_ in mp:
                    m = go & (v[..., :3] == a_).all(-1)
                    v[..., :3][m] = b_
        elif kind == "cyan_eyes":
            # (phase 2: a possessed drawing whose eyes came white: the two highest small pieces of "colours" (eye whites and
            # greys, a glint of cyan) set in skin get the possessed cyan, their top row "light", the rest "glow"; teeth lie
            # lower and are left)
            skin = [hx(c) for c in o.get("skin", ["#E0A07A", "#F6C8A0", "#B88466", "#B8765A", "#AE7450", "#86523A", "#7A4A3A", "#C8B48E", "#FFE4C8"])]
            eye_c = [hx(c) for c in o.get("colours", ["#F4F1E8", "#DCE6EC", "#FFFFFF", "#99AFBA", "#C4C8CC", "#A8F0FF", "#2DE2C4"])]
            for cell in cells(o["at"]):
                v = view(cell)
                y0, y1, x0, x1 = box_of(o.get("box", [-cw, -ch, cw, ch]))
                part = v[y0:y1, x0:x1]
                sk = np.zeros(part.shape[:2], bool)
                for c in skin:
                    sk |= (part[..., :3] == c).all(-1) & (part[..., 3] > 0)
                em = np.zeros(part.shape[:2], bool)
                for c in eye_c:
                    em |= (part[..., :3] == c).all(-1) & (part[..., 3] > 0)
                lab, n = ndi.label(em)
                found = []
                for i in range(1, n + 1):
                    pc = lab == i
                    ys, xs = np.where(pc)
                    if not (2 <= pc.sum() <= 32) or ys.max() - ys.min() > 5 or xs.max() - xs.min() > 7:
                        continue
                    ring = ndi.binary_dilation(pc) & ~pc
                    if sk[ring].mean() < 0.4:
                        continue
                    found.append((ys.min(), xs.min(), xs.max(), pc))
                # (eyes come as a pair side by side; a mouth comes alone, lower)
                pairs = [(a_, b_) for i_, a_ in enumerate(found) for b_ in found[i_ + 1:]
                         if abs(a_[0] - b_[0]) <= 2 and (b_[1] > a_[2] + 1 or a_[1] > b_[2] + 1) and abs(a_[1] - b_[1]) <= 14]
                if not pairs:
                    continue
                pairs.sort(key=lambda t: min(t[0][0], t[1][0]))
                for yy, _, _, pc in pairs[0]:
                    ys, xs = np.where(pc)
                    part[pc, :3] = hx(o.get("glow", "#2DE2C4"))
                    first = ys == ys.min()
                    part[ys[first], xs[first], :3] = hx(o.get("light", "#A8F0FF"))
        elif kind == "stripes":
            # (phase 2: what the build's reading flattened into one colour, a striped scarf, striped again by rows: from the
            # topmost pixel of "colours" in the box down, every "every" rows the next colour of "ramp"; "shade" maps a
            # darker source colour to the darker ramp "dark")
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o["box"])
                part = view(cell)[y0:y1, x0:x1]
                src = [hx(c) for c in o["colours"]]
                m = np.zeros(part.shape[:2], bool)
                for c in src:
                    m |= (part[..., :3] == c).all(-1) & (part[..., 3] > 0)
                if not m.any():
                    continue
                dark = (part[..., :3] == hx(o["shade"])).all(-1) if o.get("shade") else np.zeros_like(m)
                every = int(o.get("every", 1))
                # (each piece of it on its own, from its own top; a stray pixel or two stays as it is)
                lab, n = ndi.label(m, structure=np.ones((3, 3)))
                for i in range(1, n + 1):
                    piece = lab == i
                    if piece.sum() < int(o.get("min", 6)):
                        continue
                    ys = np.where(piece.any(1))[0]
                    for y in ys:
                        k = min((y - ys.min()) // every, len(o["ramp"]) - 1)
                        row = piece[y]
                        if o.get("cap") and (y - ys.min()) // every >= len(o["ramp"]):
                            # (a scarf drawn longer than the walk's ends where the walk's does: the rest is the jacket)
                            part[y, row, :3] = hx(o["cap"])
                            continue
                        part[y, row & ~dark[y], :3] = hx(o["ramp"][k])
                        if o.get("dark"):
                            part[y, row & dark[y], :3] = hx(o["dark"][min(k, len(o["dark"]) - 1)])
        elif kind == "screen":
            # (phase 2: a screen the reading left flat white, the largest piece of "colours" in the cell, gets a slide:
            # its lower "band" share in "low", a heart ("heart" colour) in the middle of the rest when it fits; "gap": the
            # first row under the screen's frame that is not the frame taken out across the screen's width, so a held
            # screen stays a shape of its own in a white hit frame)
            HEART = [".X.X.", "XXXXX", ".XXX.", "..X.."]
            for cell in cells(o["at"]):
                v = view(cell)
                src = [hx(c) for c in o.get("colours", ["#FFFFFF", "#F4F1E8"])]
                m = np.zeros(v.shape[:2], bool)
                for c in src:
                    m |= (v[..., :3] == c).all(-1) & (v[..., 3] > 0)
                lab, n = ndi.label(m)
                if n == 0:
                    continue
                sizes = ndi.sum(m, lab, range(1, n + 1))
                k = int(np.argmax(sizes)) + 1
                if sizes[k - 1] < int(o.get("min", 30)):
                    continue
                ys, xs = np.where(lab == k)
                y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
                scr = lab == k
                band = int(round((y1 - y0 + 1) * float(o.get("band", 0.35))))
                if o.get("low") and band > 0:
                    low = scr.copy()
                    low[:y1 + 1 - band] = False
                    v[low, :3] = hx(o["low"])
                if o.get("heart") and (x1 - x0 + 1) >= 7 and (y1 - y0 + 1 - band) >= 5:
                    hx0 = (x0 + x1) // 2 - 2
                    hy0 = y0 + max((y1 - band - y0 + 1 - 4) // 2, 0)
                    for dy, line in enumerate(HEART):
                        for dx, ch_ in enumerate(line):
                            if ch_ == "X" and scr[hy0 + dy, hx0 + dx]:
                                v[hy0 + dy, hx0 + dx, :3] = hx(o["heart"])
                if o.get("gap"):
                    y = y1 + 1
                    while y < v.shape[0] and (v[y, x0:x1 + 1, :3].sum(-1) < 240).mean() > 0.6 and (v[y, x0:x1 + 1, 3] > 0).mean() > 0.6:
                        y += 1
                    if y < v.shape[0] and y - y1 <= 4:
                        v[y, x0:x1 + 1] = 0
        elif kind == "fill":
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o["box"])
                view(cell)[y0:y1, x0:x1] = hx(o["colour"]) + (255,)
        elif kind == "ink":
            for cell in cells(o["at"]):
                v = view(cell)
                a = v[..., 3] > 0
                pad = np.pad(a, 1)
                inner = pad[1:-1, :-2] & pad[1:-1, 2:] & pad[:-2, 1:-1] & pad[2:, 1:-1]
                v[..., :3][a & ~inner] = INK
        elif kind == "flip":
            for cell in cells(o["at"]):
                v = view(cell)
                if "box" in o:
                    y0, y1, x0, x1 = box_of(o["box"])
                    v[y0:y1, x0:x1] = v[y0:y1, x0:x1][:, ::-1].copy()
                else:
                    # (about the foot point: column foot + d <-> foot - 1 - d)
                    out = np.zeros_like(v)
                    for x in range(cw):
                        x2 = 2 * foot[0] - 1 - x
                        if 0 <= x2 < cw:
                            out[:, x2] = v[:, x]
                    v[:] = out
        elif kind == "art":
            key = {k: hx(c) + (255,) for k, c in o.get("key", {}).items()}
            key["#"] = INK + (255,)
            for cell in cells(o["at"]):
                v = view(cell)
                for j, line in enumerate(o["rows"]):
                    for i, chr_ in enumerate(line):
                        y, x = foot[1] + o["pt"][1] + j, foot[0] + o["pt"][0] + i
                        if chr_ == "." or not (0 <= y < ch and 0 <= x < cw):
                            continue
                        # (phase 3, f6 gate 2: "under": only where nothing is drawn yet, a thing behind the figure)
                        if o.get("under") and v[y, x, 3]:
                            continue
                        v[y, x] = (0, 0, 0, 0) if chr_ == "_" else key[chr_]
        elif kind == "shade":
            # (a face drawn with more or less light than the stance's: the lit patch a ring smaller or larger)
            lt, md = hx(o["light"]), hx(o["mid"])
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o.get("box", [-cw, -ch, cw, ch]))
                part = view(cell)[y0:y1, x0:x1]
                for _ in range(abs(int(o["grow"]))):
                    a_, b_ = (lt, md) if o["grow"] < 0 else (md, lt)
                    ma = (part[..., :3] == a_).all(-1) & (part[..., 3] > 0)
                    mb = (part[..., :3] == b_).all(-1) & (part[..., 3] > 0)
                    if o["grow"] < 0:
                        edge = ma & ~ndi.binary_erosion(ma, border_value=1)
                        if o.get("half"):
                            # (half a ring: only the patch's lower and right edge)
                            edge = ma & ~(np.roll(ma, -1, 0) & np.roll(ma, -1, 1))
                    else:
                        edge = ma & ndi.binary_dilation(mb)
                    part[..., :3][edge] = b_
        elif kind == "shear":
            # (a limb or a tail swung about one end: the piece's columns slide up or down, or its rows left or right,
            # by nothing at the end that stays and by "by" pixels at the other)
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o["box"])
                v = view(cell)
                piece = v[y0:y1, x0:x1].copy()
                if "colours" in o:
                    mm = np.zeros(piece.shape[:2], bool)
                    for c in o["colours"]:
                        mm |= (piece[..., :3] == hx(c)).all(-1)
                    piece[~mm] = 0
                v[y0:y1, x0:x1][piece[..., 3] > 0] = 0
                h_, w_ = piece.shape[:2]
                stays = o.get("stays", "left")
                for j in range(h_):
                    for i in range(w_):
                        if not piece[j, i, 3]:
                            continue
                        if stays in ("left", "right"):
                            t = (i if stays == "left" else w_ - 1 - i) / max(w_ - 1, 1)
                            y, x = y0 + j + int(round(o["by"] * t ** float(o.get("curve", 1.0)))), x0 + i
                        else:
                            t = (j if stays == "top" else h_ - 1 - j) / max(h_ - 1, 1)
                            y, x = y0 + j, x0 + i + int(round(o["by"] * t ** float(o.get("curve", 1.0))))
                        if 0 <= y < ch and 0 <= x < cw and not (o.get("under") and v[y, x, 3]):
                            v[y, x] = piece[j, i]
                # (a tear where the piece left the body: what was there stays where it is still closed in on two sides)
                for j in range(h_):
                    for i in range(w_):
                        y, x = y0 + j, x0 + i
                        if piece[j, i, 3] and not v[y, x, 3]:
                            a_ = v[..., 3] > 0
                            ud = a_[max(y - 2, 0):y, x].any() and a_[y + 1:y + 3, x].any()
                            lr = a_[y, max(x - 2, 0):x].any() and a_[y, x + 1:x + 3].any()
                            if ud or lr:
                                v[y, x] = piece[j, i]
        elif kind == "edge_light":
            # (phase 3, f5 gate g1: the CFO's dark tendrils vanished on the navy floor): pixels of o["map"]'s dark colours
            # whose upper or left neighbour is ink or bare take the lighter colour: a lit edge, light from the top left
            mp = {hx(a_): hx(b_) for a_, b_ in o["map"].items()}
            for cell in cells(o["at"]):
                v = view(cell)
                al = v[..., 3] > 0
                ink_ = al & (v[..., :3] == INK).all(-1)
                open_ = ~al | ink_
                up = np.zeros_like(open_); up[1:] = open_[:-1]; up[0] = True
                lf = np.zeros_like(open_); lf[:, 1:] = open_[:, :-1]; lf[:, 0] = True
                for a_, b_ in mp.items():
                    m = al & (v[..., :3] == a_).all(-1) & (up | lf)
                    v[..., :3][m] = b_
        elif kind == "prop_swap":
            # (phase 3, f4 gate g2: a prop the picture drew too small, the Purpose boss's tablet as a card in his blow): the
            # largest patch of the prop's colours (o["find"]) and its rim go, the prop is drawn again at its proper size
            # (o["rows"], as "art"), centred where the patch was (o["dx"], o["dy"] move it); "under": only on bare pixels
            # (held behind the head or the arm), else over everything but the colours of o["keep"] (the fingers that hold it)
            fnd = [hx(c) for c in o.get("find", ["#FFFFFF", "#F4F1E8", "#FFD0E4", "#E5484D"])]
            kp = [hx(c) for c in o.get("keep", ["#E0A07A", "#F6C8A0", "#B88466", "#B8765A", "#AE7450", "#86523A", "#7A4A3A"])]
            key = {k: hx(v) for k, v in o["key"].items()}
            key["#"] = INK
            spr = o["rows"]
            h_, w_ = len(spr), max(len(r_) for r_ in spr)
            for cell in cells(o["at"]):
                v = view(cell)
                al = v[..., 3] > 0
                fm = np.zeros_like(al)
                for c in fnd:
                    fm |= (v[..., :3] == c).all(-1) & al
                lab, nl = ndi.label(fm)
                if not nl:
                    continue
                big = max(range(1, nl + 1), key=lambda j: (lab == j).sum())
                ys, xs = np.where(lab == big)
                sk = np.zeros_like(al)
                for c in kp:
                    sk |= (v[..., :3] == c).all(-1)
                # (the patch and its rim, o["rim"] pixels round it (2), what is not skin)
                rim = ndi.binary_dilation(lab == big, iterations=int(o.get("rim", 2))) & al & ~sk
                # (where the old prop was: only there may a stray bit of its outline be painted over)
                near_old = ndi.binary_dilation(lab == big, iterations=int(o.get("rim", 2)) + 2)
                v[rim] = 0
                al2 = v[..., 3] > 0
                before = v.copy()
                cx, cy = (xs.min() + xs.max()) // 2 + int(o.get("dx", 0)), (ys.min() + ys.max()) // 2 + int(o.get("dy", 0))
                bx, by = cx - w_ // 2, cy - h_ // 2
                for j, line in enumerate(spr):
                    for i, chh in enumerate(line):
                        if chh == ".":
                            continue
                        yy, xx = by + j, bx + i
                        if not (0 <= yy < ch and 0 <= xx < cw):
                            continue
                        if o.get("under") and al2[yy, xx]:
                            # (a stray bit of the old prop's outline inside the new one goes, but not the outline of the
                            # hand or the head that lies in front of it)
                            # (code review 3, L9: only ink that lay round the old prop, and none that outlines the hand, the
                            # hair, the glasses or anything else still drawn there: no coloured pixel of the figure beside it)
                            nb = before[max(yy - 1, 0):yy + 2, max(xx - 1, 0):xx + 2]
                            figure_beside = ((nb[..., 3] > 0) & ~(nb[..., :3] == INK).all(-1)).any()
                            stray = chh != "#" and near_old[yy, xx] and (v[yy, xx, :3] == INK).all() and not figure_beside
                            if not stray:
                                continue
                        if not o.get("under") and al2[yy, xx] and sk[yy, xx]:
                            continue
                        v[yy, xx] = (*key[chh], 255)
                # (an outline closed where the swap left a body edge bare)
                al3 = v[..., 3] > 0
                bare = ~al3 & ndi.binary_dilation(rim, iterations=1) & ndi.binary_dilation(al3 & ~(v[..., :3] == INK).all(-1), structure=ndi.generate_binary_structure(2, 1))
                v[bare] = (*INK, 255)
        elif kind == "tablet_side":
            # (phase 3, f4 gate r3: from the side the Purpose boss's tablet over his head was a tall pink slab facing the
            # viewer, read as a phone): the slab (the largest patch of the screen's colours in the drawing's top part,
            # when it stands taller than wide) and its bezel go; the tablet is drawn again as a landscape tablet seen
            # three-quarter from below, leaning back, its screen glowing (o["rows"], as "art"), in front of the hand that
            # holds it up, centred where the slab's screen was
            scr = [hx(c) for c in o.get("screen", ["#FFFFFF", "#F4F1E8", "#FFD0E4", "#E5484D"])]
            keep = [hx(c) for c in o.get("keep", ["#E0A07A", "#F6C8A0", "#B88466", "#B8765A", "#AE7450", "#86523A", "#7A4A3A",
                                                   "#5C3626", "#3A2218", "#C8B48E", "#FFE4C8"])]
            key = {k: hx(v) for k, v in o["key"].items()}
            key["#"] = INK
            spr = o["rows"]
            for cell in cells(o["at"]):
                v = view(cell)
                al = v[..., 3] > 0
                rows_ = np.where(al.any(1))[0]
                if not len(rows_):
                    continue
                top = rows_.min()
                band = np.zeros_like(al)
                band[top:top + int(o.get("depth", 30))] = True
                sm = np.zeros_like(al)
                for c in scr:
                    sm |= (v[..., :3] == c).all(-1) & al
                lab, nl = ndi.label(sm & band)
                if not nl:
                    continue
                big = max(range(1, nl + 1), key=lambda j: (lab == j).sum())
                ys, xs = np.where(lab == big)
                # (only a slab held over the head, the highest thing of the drawing, standing taller than wide)
                if (lab == big).sum() < 30 or xs.max() - xs.min() >= ys.max() - ys.min() or ys.min() > top + 8:
                    continue
                # (phase 3, round 2: a screen cut in two by a thumb or the bezel's line is one slab: the other patches of the
                # screen's colours beside it, at its height, belong to it)
                slab = lab == big
                for j in range(1, nl + 1):
                    if j == big:
                        continue
                    jy, jx = np.where(lab == j)
                    if jy.min() <= ys.max() and jy.max() >= ys.min() and (jx.max() >= xs.min() - 8 and jx.min() <= xs.max() + 8):
                        slab |= lab == j
                ys, xs = np.where(slab)
                x0, x1, y0, y1 = max(xs.min() - 1, 0), xs.max() + 3, max(ys.min() - 4, 0), ys.max() + 1
                box = np.zeros_like(al)
                box[y0:y1 + 1, x0:x1 + 1] = True
                sk = np.zeros_like(al)
                for c in keep:
                    sk |= (v[..., :3] == c).all(-1)
                gone = box & al & ~sk
                v[gone] = 0
                # (what of the face's or the hand's outline the slab took goes back as ink)
                al2 = v[..., 3] > 0
                ring = ndi.binary_dilation(al2, structure=ndi.generate_binary_structure(2, 1)) & ~al2 & box
                inner_ok = ndi.binary_dilation(sk & al2, structure=ndi.generate_binary_structure(2, 1))
                v[ring & inner_ok] = (*INK, 255)
                h_, w_ = len(spr), max(len(r_) for r_ in spr)
                cx = (xs.min() + xs.max()) // 2 + int(o.get("dx", 0))
                # (the tablet at the height of the slab's middle, in front of the raised arm, whose hand it hides; what of
                # the arm stood above it goes)
                bx, by = cx - w_ // 2, (ys.min() + ys.max()) // 2 - h_ // 2 + int(o.get("dy", 0))
                ca, cb = max(min(bx - 2, x0 - 6), 0), min(max(bx + w_ + 2, x1 + 1), cw)
                v[:max(by + 2, 0), ca:cb] = 0
                # (an arm cut by that clear gets its outline back where it was cut)
                yc = by + 1
                if 0 <= yc < ch - 1:
                    xa, xb = ca, cb
                    below = (v[yc + 1, xa:xb, 3] > 0) & ~(v[yc + 1, xa:xb, :3] == INK).all(-1)
                    v[yc, xa:xb][below] = (*INK, 255)
                for j, line in enumerate(spr):
                    for i, chh in enumerate(line):
                        if chh == ".":
                            continue
                        yy, xx = by + j, bx + i
                        if 0 <= yy < ch and 0 <= xx < cw:
                            v[yy, xx] = (*key[chh], 255)
        elif kind == "plaque":
            pc = np.array([hx(c) for c in o["colours"]])
            shade = np.array(hx(o["shade"]), np.uint8)
            for cell in cells(o["at"]):
                v = view(cell)
                m = (v[..., 3] > 0) & (v[..., :3][..., None, :] == pc[None, None]).all(-1).any(-1)
                lab, n = ndi.label(m)
                for i in range(1, n + 1):
                    comp = lab == i
                    if comp.sum() < int(o.get("min", 12)):
                        continue
                    if "above" in o and np.nonzero(comp)[0].mean() - foot[1] > float(o["above"]):
                        continue
                    right = np.zeros_like(comp)
                    right[:, :-1] = comp[:, 1:]
                    below = np.zeros_like(comp)
                    below[:-1] = comp[1:]
                    v[..., :3][comp & (~right | ~below)] = shade
                    ys, xs = np.nonzero(comp)
                    rows = o.get("rows", [])
                    if rows:
                        cy, cx = int(round(ys.mean())) - len(rows) // 2, int(round(xs.mean())) - len(rows[0]) // 2
                        for dy, line in enumerate(rows):
                            for dx, ch_ in enumerate(line):
                                yy, xx = cy + dy, cx + dx
                                if ch_ != "." and 0 <= yy < ch and 0 <= xx < cw and comp[yy, xx]:
                                    v[yy, xx, :3] = hx(o["key"][ch_]) if ch_ != "#" else INK
        elif kind == "rot":
            # (a piece turned about a point, "deg" clockwise on the screen; nearest pixel, so keep it to limbs)
            import math
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o["box"])
                v = view(cell)
                piece = v[y0:y1, x0:x1].copy()
                v[y0:y1, x0:x1] = 0
                px_, py_ = foot[0] + o["pivot"][0], foot[1] + o["pivot"][1]
                ca, sa = math.cos(math.radians(o["deg"])), math.sin(math.radians(o["deg"]))
                dx, dy = o.get("by", [0, 0])
                for y in range(ch):
                    for x in range(cw):
                        u, w = x - dx - px_, y - dy - py_
                        sx, sy = int(round(px_ + u * ca + w * sa)), int(round(py_ - u * sa + w * ca))
                        if y0 <= sy < y1 and x0 <= sx < x1 and piece[sy - y0, sx - x0, 3] and not (o.get("under") and v[y, x, 3]):
                            v[y, x] = piece[sy - y0, sx - x0]
        elif kind == "eyes":
            # (glowing eyes drawn as flat blocks get what the others' have: a white core, a paler pixel over and
            # beside it, the block's own colour left as the rim)
            glow = [(0x2D, 0xE2, 0xC4), (0x00, 0xE5, 0xFF)]
            for cell in cells(o["at"]):
                v = view(cell)
                rows_ = np.where((v[..., 3] > 0).any(1))[0]
                if not len(rows_):
                    continue
                m = np.zeros(v.shape[:2], bool)
                for c in CYAN:
                    m |= (v[..., :3] == c).all(-1) & (v[..., 3] > 0)
                m[rows_.min() + int((rows_.max() - rows_.min()) * 0.6):] = False
                labm, n = ndi.label(m)
                for i in range(1, n + 1):
                    blob = labm == i
                    flat = sum(int(((v[..., :3] == c).all(-1) & blob).sum()) for c in glow)
                    if blob.sum() < int(o.get("min", 9)) or flat * 2 < blob.sum():
                        continue
                    core = ndi.binary_erosion(blob)
                    if not core.any():
                        continue
                    pale = blob & ~core & (np.roll(core, -1, 0) | np.roll(core, -1, 1))
                    v[pale] = (0xA8, 0xF0, 0xFF, 255)
                    v[core] = (0xFF, 0xFF, 0xFF, 255)
        elif kind == "dome":
            # (phase 3, f7 pre-gate: the CEO's grey hair from behind was a band of speckled highlights) in the box, the largest
            # patch (4-connected) of "base" and "light" colours: its "light" pixels go to "base", then the patch's top-left
            # part, a pixel in from its edge (x and y shares of its size adding up to under "lit"), takes "light"[0]: one lit
            # patch, as the light falls from the top left
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o["box"])
                v = view(cell)
                part = v[y0:y1, x0:x1]
                base = hx(o["base"])
                lights = [hx(c) for c in o["light"]]
                m = (part[..., 3] > 0) & ((part[..., :3] == base).all(-1) | np.any([(part[..., :3] == c).all(-1) for c in lights], 0))
                lab, n = ndi.label(m)
                if n == 0:
                    continue
                big = lab == (int(np.argmax(ndi.sum(m, lab, range(1, n + 1)))) + 1)
                if big.sum() < int(o.get("min", 40)):
                    continue
                lit_m = big & np.any([(part[..., :3] == c).all(-1) for c in lights], 0)
                part[..., :3][lit_m] = base
                ys, xs = np.where(big)
                inner = ndi.binary_erosion(big, np.ones((3, 3), bool))
                fy_ = (np.arange(part.shape[0])[:, None] - ys.min()) / max(ys.max() - ys.min(), 1)
                fx_ = (np.arange(part.shape[1])[None, :] - xs.min()) / max(xs.max() - xs.min(), 1)
                spot = inner & (fx_ * float(o.get("wx", 1.0)) + fy_ < float(o.get("lit", 0.45)))
                part[..., :3][spot] = lights[0]
        elif kind == "tendril":
            # (phase 3, f7 pre-gate: drawings whose tentacles came in the suit's navy, so the possession's cyan never
            # reached them) in the box, the pixels of the map's colours that are thin (not in the opening of what is drawn,
            # ink left out, by a 3 x 3 square: a tentacle one or two pixels wide, never the suit's bulk) take the map
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o["box"])
                v = view(cell)
                a = (v[..., 3] > 0) & ~(v[..., :3] == INK).all(-1)
                thin = a & ~ndi.binary_opening(a, np.ones((3, 3), bool))
                box = np.zeros_like(a)
                box[y0:y1, x0:x1] = True
                for c_from, c_to in o["map"].items():
                    mm = thin & box & (v[..., :3] == hx(c_from)).all(-1)
                    v[..., :3][mm] = hx(c_to)
        elif kind == "plain":
            # (phase 3, f7 gate round 3: the CEO's suit was plain in the walks and the dash, pinstriped in the swing and the
            # stance, so it flickered on every swing) the pixels of "colours" (a pinstripe) in the box take the commonest
            # colour of "into" among their eight neighbours, so the cloth is one plain material in every drawing; "keep_edge"
            # keeps those that touch the ink outline (left, right) below row "edge_below" (a leg's lit edge, rig "edge")
            src_cols = [hx(c) for c in o["colours"]]
            into = [hx(c) for c in o["into"]]
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o.get("box", [-cw, -ch, cw, ch]))
                v = view(cell)
                for _ in range(int(o.get("passes", 2))):
                    a = v[..., 3] > 0
                    rgb = v[..., :3].copy()
                    m = np.zeros(a.shape, bool)
                    for c in src_cols:
                        m |= (rgb == c).all(-1)
                    m &= a
                    box = np.zeros_like(m)
                    box[y0:y1, x0:x1] = True
                    m &= box
                    if o.get("keep_edge"):
                        ink_ = a & (rgb == INK).all(-1)
                        side = np.zeros_like(m)
                        side[:, 1:] |= ink_[:, :-1]
                        side[:, :-1] |= ink_[:, 1:]
                        low = np.zeros_like(m)
                        low[max(foot[1] + int(o.get("edge_below", 0)), 0):] = True
                        m &= ~(side & low)
                    for y, x in zip(*np.where(m)):
                        votes = {}
                        for dy in (-1, 0, 1):
                            for dx in (-1, 0, 1):
                                yy, xx = y + dy, x + dx
                                if (dy or dx) and 0 <= yy < ch and 0 <= xx < cw and a[yy, xx]:
                                    t_ = tuple(int(q) for q in rgb[yy, xx])
                                    if t_ in into:
                                        # (the four sides count double: a vertical stripe takes the cloth beside it)
                                        votes[t_] = votes.get(t_, 0) + (1 if dy and dx else 2)
                        if votes:
                            best = max(votes.items(), key=lambda kv: (kv[1], -into.index(kv[0])))[0]
                            v[y, x, :3] = best
                if o.get("lines"):
                    # ("lines": a pinstripe drawn in the cloth's own steps: a pixel of one step of "into" between two of
                    # another, with its own step above or below it (a vertical line, never a diagonal fold or a dot),
                    # takes the cloth beside it)
                    for _ in range(int(o.get("passes", 2))):
                        rgb = v[..., :3].astype(np.int32)
                        code = rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2]
                        ok = np.isin(code, [c[0] * 65536 + c[1] * 256 + c[2] for c in into]) & (v[..., 3] > 0)
                        L, R = np.full_like(code, -1), np.full_like(code, -1)
                        L[:, 1:], R[:, :-1] = code[:, :-1], code[:, 1:]
                        U, D = np.full_like(code, -1), np.full_like(code, -1)
                        U[1:], D[:-1] = code[:-1], code[1:]
                        okL, okR = np.zeros_like(ok), np.zeros_like(ok)
                        okL[:, 1:], okR[:, :-1] = ok[:, :-1], ok[:, 1:]
                        m = ok & okL & okR & (L == R) & (L != code) & ((U == code) | (D == code))
                        box = np.zeros_like(m)
                        box[y0:y1, x0:x1] = True
                        m &= box
                        # (the line is the rarer step of the two: alternate columns never swap places)
                        cnt = {int(c): int((code[ok] == c).sum()) for c in np.unique(code[ok])}
                        rare = np.vectorize(lambda a_, b_: cnt.get(int(a_), 0) < cnt.get(int(b_), 0), otypes=[bool])
                        if m.any():
                            m[m] = rare(code[m], L[m])
                        if not m.any():
                            break
                        lv = L[m]
                        v[..., 0][m], v[..., 1][m], v[..., 2][m] = lv // 65536, (lv // 256) % 256, lv % 256
        elif kind == "prop":
            # (phase 3, f7 gate round 3, Opus: held props in the shots' pink read as shots that have not left; the lock keeps
            # the danger pink for what hurts) every piece (8-connected) of the "colours" that holds a pixel of a "seed" colour
            # takes the "map": a prop drawn in a few colours that it shares with something else (the Account Manager's card
            # and his tie share two pinks) is found by the colour only it has
            cols_ = [hx(c) for c in o["colours"]]
            seeds = [hx(c) for c in o["seed"]]
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o.get("box", [-cw, -ch, cw, ch]))
                v = view(cell)
                a = v[..., 3] > 0
                rgb = v[..., :3]
                m = np.zeros(a.shape, bool)
                for c in cols_:
                    m |= (rgb == c).all(-1)
                m &= a
                box = np.zeros_like(m)
                box[y0:y1, x0:x1] = True
                m &= box
                sd = np.zeros_like(m)
                for c in seeds:
                    sd |= (rgb == c).all(-1)
                lab, n = ndi.label(m, structure=np.ones((3, 3)))
                hit = set(int(q) for q in np.unique(lab[sd & m])) - {0}
                part = np.isin(lab, list(hit)) if hit else np.zeros_like(m)
                before = rgb.copy()
                for c_from, c_to in o["map"].items():
                    rgb[part & (before == hx(c_from)).all(-1)] = hx(c_to)
        elif kind == "outline":
            # (after a piece was moved: every drawn pixel that touches nothing on one of its four sides and is not ink
            # gets ink laid outside it, where there is room)
            for cell in cells(o["at"]):
                y0, y1, x0, x1 = box_of(o.get("box", [-cw, -ch, cw, ch]))
                v = view(cell)
                a = v[..., 3] > 0
                notink = a & ~(v[..., :3] == INK).all(-1)
                grow = ndi.binary_dilation(notink, structure=ndi.generate_binary_structure(2, 1)) & ~a
                box = np.zeros_like(a)
                box[y0:y1, x0:x1] = True
                v[grow & box] = INK + (255,)
        else:
            raise SystemExit(f"unknown op {kind}")


def rig_cfg(rg, facing, frames, palette):
    """A row's settings for rig.py: the fixes' own, and what is read from the frames."""
    cfg = dict(rg)
    for k in ("hip", "A", "arm_w", "w", "joint", "hip_dx", "mid", "raise", "arm", "still", "shoulder", "lift", "mirror_leg", "skin_reach", "keep_behind"):
        if f"{k}_{facing}" in rg:
            cfg[k] = rg[f"{k}_{facing}"]
    H = cfg["hip"]
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    # (the calmest frame: feet closest together)
    f = min(frames, key=feet_spread)
    h = f.shape[0]
    skin = [] if cfg.get("skin_legs") else rig.SKIN
    leg = [hx(c) for c in cfg["leg"]] if "leg" in cfg else rig.ramp_of(f, slice(h - H + 3, h - 5), skin)
    sh = [hx(c) for c in cfg["shoe"][:2]] if "shoe" in cfg else rig.ramp_of(f, slice(h - 3, h), skin, 0.1, 2)
    if "bands" in cfg:
        cfg["bands"] = [(t, rig.ramp3([hx(c) for c in r])) for t, r in cfg["bands"]]
    else:
        cfg["bands"] = [(1.0, rig.ramp3(leg))]
    band_cols = [c for _, r in cfg["bands"] for c in r]
    sh = sh or leg
    cfg["shoe"] = (sh[-1], sh[0], float(cfg["shoe"][2]) if "shoe" in cfg and len(cfg["shoe"]) > 2 else 4.0)
    cfg["legcols"] = [hx(c) for c in cfg["legcols"]] if "legcols" in cfg else list(dict.fromkeys(leg + band_cols + sh + rig.ramp_of(f, slice(h - H + 2, h), skin, 0.03, 8)))
    cfg["A"] = cfg.get("A", max(4, round(H * 0.36)))
    cfg["snap"] = lambda c: tuple(int(v) for v in snap(np.array([[c]], np.uint8), palette)[0, 0])
    return cfg


def pick_grid(rows, lifts, grid):
    """Phase 2: a blow or hurt picture that came back with more poses a row than asked for (the walk sheet's eight):
    fixes "blow_grid" / "hurt_grid" = [poses a row, the ones used in order] or [poses a row, {"s": [...], "d": [...], "u": [...]}]."""
    if not grid or len(grid) < 2:
        return rows, lifts
    pick = grid[1]
    out, out_l = [], []
    for r, key in enumerate(FACINGS):
        ix = pick[key] if isinstance(pick, dict) else pick
        out.append([rows[r][i] for i in ix])
        out_l.append([lifts[r][i] for i in ix])
    return out, out_l
def waddle(stand, cfg, facing):
    """Phase 2: the walk of a thing on two stubby feet (class "small": the Printer), made by rule from its standing pose
    so the box, its face and its paper never change from frame to frame (a generated walk sheet of a box flickers in
    every detail). fixes "waddle": {"feet": rows of feet under the body, "lift": pixels a foot lifts, "sink": pixels the
    body drops when both feet are down}, and per row "lift_d", "sink_u" and so on; "step": pixels the lifted foot goes forward in the side row. The feet are the solid runs in the lowest `feet` rows, split at the gap between
    them; one foot lifts (in the side row also a pixel forward) while the other stands, then the other: eight frames,
    stand, lift A, A down ahead, both down (the body a pixel lower), lift B, B down, both down, stand."""
    h, w = stand.shape[:2]
    nf = int(cfg.get("feet", 5))
    lift = int(cfg.get(f"lift_{facing}", cfg.get("lift", 2)))
    sink_ = int(cfg.get(f"sink_{facing}", cfg.get("sink", 1)))
    a = stand[..., 3] > 0
    feet = np.zeros_like(a)
    feet[h - nf:] = a[h - nf:]
    xs = np.where(feet[h - nf:].any(0))[0]
    # (two feet: split the columns at the widest gap, or in the middle of the run when they touch)
    gaps = np.where(np.diff(xs) > 1)[0]
    cut = (xs[gaps[np.argmax(np.diff(xs)[gaps])]] + 1) if len(gaps) else (xs.min() + xs.max() + 1) // 2
    footA = feet.copy()
    footA[:, cut:] = False           # the viewer's left foot (the far one in the side row)
    footB = feet & ~footA
    body = stand.copy()
    body[feet] = 0
    seq = [(0, 0, 0, 0), (lift, 0, 0, 0), (1, 0, 0, 1), (0, 0, sink_, 1), (0, lift, 0, 1), (0, 1, 0, 2), (0, 0, sink_, 2), (0, 0, 0, 0)]
    out = []
    fwd = int(cfg.get("step", 1)) if facing == "s" else 0
    for la, lb, sk, step in seq:
        f = np.zeros((h, w + 2, 4), np.uint8)
        def lay(part_mask, src, dy, dx):
            ys, xs_ = np.where(part_mask)
            ty, tx = ys - dy, xs_ + 1 + dx
            ok = (ty >= 0) & (tx >= 0) & (tx < w + 2)
            f[ty[ok], tx[ok]] = src[ys[ok], xs_[ok]]
        # (in the side row the foot that lifts goes a pixel forward and stays there until the other one has come by)
        dxa = fwd if step == 1 and la == 0 else (fwd if la else 0)
        dxb = fwd if step == 2 and lb == 0 else (fwd if lb else 0)
        lay(footA, stand, la, dxa if facing == "s" else 0)
        lay(footB, stand, lb, dxb if facing == "s" else 0)
        lay(body[..., 3] > 0, body, -sk, 0)
        # (not cropped: every frame as tall as the stance, its lowest row the ground line, one column of air each side)
        out.append(f)
    return out


def hover(stand, cfg):
    """Phase 2: the walk of a thing that floats (class "small": the Notification), made by rule from its standing pose:
    the whole drawing bobs up and down by whole pixels (fixes "float": {"bob": [rows up per frame, eight of them]}), so
    nothing of it changes from frame to frame. The frames are as tall as the stance plus the highest bob; the lowest row
    stays the ground line (the shadow's), the thing above it."""
    bob = [int(v) for v in cfg.get("bob", [0, 1, 1, 2, 2, 1, 1, 0])]
    h, w = stand.shape[:2]
    top = max(bob)
    # (phase 4, the Deadline's lanyards: "wave": {"below": share, "amp": px, "k": rad a row} sways what hangs under that share
    # of the height, row by row, a wave running down it, the most at the tips, a phase of the cycle a frame)
    wv = cfg.get("wave")
    pad = int(np.ceil(float(wv.get("amp", 1.5)))) + 1 if wv else 0
    out = []
    for i, b in enumerate(bob):
        src = stand
        if wv:
            y0 = int(h * float(wv.get("below", 0.5)))
            src = np.zeros((h, w + 2 * pad, 4), np.uint8)
            src[:, pad:pad + w] = stand
            for y in range(y0, h):
                d = (y - y0) / max(h - 1 - y0, 1)
                dx = int(round(float(wv.get("amp", 1.5)) * d * np.sin(2 * np.pi * i / len(bob) - (y - y0) * float(wv.get("k", 0.18)))))
                if dx:
                    src[y] = np.roll(src[y], dx, axis=0)
        f = np.zeros((h + top, src.shape[1] + 2, 4), np.uint8)
        f[top - b:top - b + h, 1:src.shape[1] + 1] = src
        out.append(f)
    return out


def build_figure(fid, palette, check):
    cls = FIGURES[fid]
    fx_path = HERE / "fixes" / f"{fid}.json"
    fx = json.loads(fx_path.read_text()) if fx_path.exists() else {}
    cuts = fx.get("cuts", {})
    walk_per, act_per = int(fx.get("walk_per", 8)), int(fx.get("act_per", 8))
    act_rest = int(fx.get("act_rest", min(7, act_per - 1)))
    walk, wp, ws = read_sprites(f"{fid}-walk", 3, walk_per, cuts.get("walk"))
    act, ap, as_ = read_sprites(f"{fid}-act", 3, act_per, cuts.get("act"))
    # Both pictures of a figure are drawn at one pixel size. Where the two readings differ, the
    # surer one counts for both (fixes may name it: "pitch").
    want_p = fx.get("pitch", wp if ws >= as_ else ap)
    if abs(wp - want_p) > 0.06:
        walk, wp, ws = read_sprites(f"{fid}-walk", 3, walk_per, cuts.get("walk"), want_p)
    if abs(ap - want_p) > 0.06:
        act, ap, as_ = read_sprites(f"{fid}-act", 3, act_per, cuts.get("act"), want_p)
    # A figure's own part of the palette: without the colours it has nothing of (skin that came
    # back warm would land on the hero's orange).
    palette = np.array([c for c in palette if "#%02X%02X%02X" % tuple(c) not in set(SKIP.get(fid, []) + fx.get("skip", []))], np.uint8)
    target = HEIGHT.get(fid, CLASS_HEIGHT[cls])
    # Phase 2: what is held up above the head (fixes "above": pixels, the Chief Purpose Officer's tablet) is not part of
    # the standing height: the picture is brought to the height of the body plus it, and `height` is the body's.
    above = int(fx.get("above", 0))
    target += above
    # One factor per picture, from the side row's standing height (the model keeps one scale a picture).
    h_walk = stand_height(walk[0] + walk[1] + walk[2])
    h_act = int(np.median([act[r][0].shape[0] for r in range(3)] + [act[r][act_rest].shape[0] for r in range(3)]))
    fw, fa = target / h_walk, target / h_act
    if above and fx.get("act_body"):
        # (the action sheet's standing poses came without what is held above the head: they are the body alone)
        fa = (target - above) / h_act

    def scale(s, f):
        return crop(resize_axis(resize_axis(s, f, 0), f, 1))
    cols = [[None] * NC for _ in range(3)]
    at_x = {}        # (row, column) -> the body's middle in a frame built from parts (else body_x reads it)
    notes = []
    # The strike seen from the front and from behind has its own picture (two rows of four:
    # standing, windup, strike, follow-through), drawn larger: its own scale, from its standing pose.
    strike = None
    if list(SRC.glob(f"{fid}-strike.*")) and not fx.get("no_strike_sheet"):
        st, sp, _ = read_sprites(f"{fid}-strike", 2, 4, cuts.get("strike"), fx.get("strike_pitch"), 6.5)
        if "strike_pitch" not in fx:
            # (read again at the pixel size that makes the standing pose as many pixels tall as the walk sheet's)
            st, sp, _ = read_sprites(f"{fid}-strike", 2, 4, cuts.get("strike"), round(st[0][0].shape[0] * sp / h_walk, 3), 6.5)
        strike = {"d": [crop(resize_axis(resize_axis(x, target / st[0][0].shape[0], 0), target / st[0][0].shape[0], 1)) for x in st[0]],
                  "u": [crop(resize_axis(resize_axis(x, target / st[1][0].shape[0], 0), target / st[1][0].shape[0], 1)) for x in st[1]]}
        notes.append(f"strike sheet read at pitch {sp:.2f}, standing {st[0][0].shape[0]}/{st[1][0].shape[0]}")
    # The second pass's pictures: the blow with its in-betweens and the ready stance, and the hit.
    blow = hurt = side = blow2 = None
    lifts = {}
    extra = {}
    if list(SRC.glob(f"{fid}-blow.*")) and not fx.get("no_blow_sheet"):
        head_ref = ink(scale(walk[1][fx.get("walk", {}).get("d", [0])[0]], fw), palette)
        blow, blow_lift = read_fit(f"{fid}-blow", 3, int(fx.get("blow_grid", [6])[0]), cuts.get("blow"), head_ref, target, fw, palette, fx.get("blow_pitch"), fx.get("blow_scale"))
        blow, blow_lift = pick_grid(blow, blow_lift, fx.get("blow_grid"))
        if list(SRC.glob(f"{fid}-blow2.*")):
            # (a second try of the blow picture, for the single poses fixes "src" names as "blow2:k")
            blow2, blow2_lift = read_fit(f"{fid}-blow2", 3, int(fx.get("blow2_per", 6)), cuts.get("blow2"), head_ref, target, fw, palette, fx.get("blow2_pitch"), fx.get("blow2_scale"))
        if list(SRC.glob(f"{fid}-side.*")) and not fx.get("no_side_sheet"):
            # (the side row's own picture: two rows of four, one after the other)
            sd, sd_lift = read_fit(f"{fid}-side", 2, 4, cuts.get("side"), head_ref, target, fw, palette, fx.get("side_pitch"), fx.get("side_scale"), [(0, 0), (1, 3)])
            side, side_lift = sd[0] + sd[1], sd_lift[0] + sd_lift[1]
        for kind in ("fix", "fix2"):
            if list(SRC.glob(f"{fid}-{kind}.*")):
                nrows = int(fx.get(kind + "_rows", 2))
                got, got_lift = read_fit(f"{fid}-{kind}", nrows, 4, cuts.get(kind), head_ref, target, fw, palette, fx.get(kind + "_pitch"), fx.get(kind + "_scale"))
                extra[kind] = ([x for row in got for x in row], [x for row in got_lift for x in row])
        if list(SRC.glob(f"{fid}-hurt.*")) and not fx.get("no_hurt_sheet"):
            hurt, hurt_lift = read_fit(f"{fid}-hurt", 3, int(fx.get("hurt_grid", [4])[0]), cuts.get("hurt"), head_ref, target, fw, palette, fx.get("hurt_pitch"), fx.get("hurt_scale"))
            hurt, hurt_lift = pick_grid(hurt, hurt_lift, fx.get("hurt_grid"))
        # These pictures may use the walk and action sheets' colours and no others (a hoodie that came back darker
        # lands on the walk's greens).
        pix = np.concatenate([x[x[..., 3] > 0][:, :3] for row in walk + act for x in row])
        pcs, pn = np.unique(snap(pix.reshape(-1, 1, 3), palette).reshape(-1, 3), axis=0, return_counts=True)
        hx3 = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        refpal = np.array([c for c, k in zip(pcs.tolist(), pn) if k >= pn.sum() * 0.0015] + [list(INK)] + ([list(c) for c in CYAN] if cls != "hero" else [])
                          + [hx3(c) for c in fx.get("extra_colours", [])], np.uint8)
    for r, facing in enumerate(FACINGS):
        order = fx.get("walk", {}).get(facing, list(range(8)))
        flip = set(fx.get("mirror", {}).get(facing, []))
        frames = []
        for k in order:
            s = walk[r][k]
            if k in flip:
                s = s[:, ::-1]
            frames.append(ink(scale(s, fw), palette))
        # (every frame as tall as the first before the bob: the model's own bob goes, the build's comes)
        h0 = int(np.median([f.shape[0] for f in frames]))
        frames = [legs_to(f, h0) for f in frames]
        if facing not in fx.get("no_headlock", []):
            frames, locked = head_lock(frames)
            notes.append(f"{facing}: head lock on {locked} of 7")
        if facing in fx.get("walk_headswap", []):
            # (a head the head lock could not lay: by its colours, as on the strike poses)
            frames = [frames[0]] + [ink(head_swap(frames[0], f), palette) for f in frames[1:]]
        rg = fx.get("rig", {})
        rigged = facing in rg.get("rows", [])
        if rigged:
            rcfg = rig_cfg(rg, facing, frames, palette)
        if rigged and facing == "s":
            src = rg.get("upper", {}).get("s", list(range(8)))
            ups = []
            for j in src:
                m, _ = rig.split(frames[j], rcfg["hip"], rcfg["legcols"], rcfg.get("skin_reach", 0))
                if "keep_behind" in rcfg:
                    # (a tail: what is solid this far behind the body under the hips is no leg)
                    tail = frames[j][..., 3] > 0
                    tail[:, max(int(body_x(frames[j])) - int(rcfg["keep_behind"]), 0):] = False
                    tail[frames[j].shape[0] - 3:] = False
                    m = m | tail
                ups.append((frames[j], m, body_x(frames[j]) + rcfg.get("hip_dx", 0.0)))
            frames, side_x, rig_stride = rig.side_walk(ups, rcfg, rcfg["snap"])
            frames = [ink(f, palette) for f in frames]
            for k in range(8):
                at_x[(r, k)] = side_x[k] - rcfg.get("hip_dx", 0.0)
            hexs = lambda cs: [("#%02X%02X%02X" % tuple(c[:3])) for c in cs]
            notes.append(f"side walk from parts: bodies of frames {src}, legs drawn, half step {rcfg['A']}, leg {[hexs(r) for _, r in rcfg['bands']]}, shoe {hexs(rcfg['shoe'][:2])}")
        table = fx.get("bob", {}).get(facing) or bob_table(frames)
        if rigged:
            table = [0] * 8
        if facing == "s" and not rigged and not fx.get("no_far_leg", False):
            # (the far leg: behind on the first half's wide steps, in front on the second half's)
            wide = [feet_spread(f) for f in frames]
            mid = (max(wide) + min(wide)) / 2.0
            fig_cols = np.unique(np.concatenate([f[..., :3][f[..., 3] > 0] for f in frames]), axis=0)
            frames = [far_leg(f, k in (3, 4, 5, 6), fig_cols) if wide[k] > mid else f for k, f in enumerate(frames)]
        if facing in fx.get("arm_swing", []):
            frames = [arm_swing(f, k) for k, f in enumerate(frames)]
        # (and every frame exactly as tall as its bob says: the head moves a pixel at most)
        if not rigged:
            frames = [ink(legs_to(bob(f, table[k]), h0 - table[k]), palette) for k, f in enumerate(frames)]
        notes.append(f"bob {table}" + (f" feet apart {[feet_spread(f) for f in frames]}" if facing == "s" else ""))
        for k, f in enumerate(frames):
            cols[r][k] = f
        amap = dict(ACT_COLS)
        src_of = {v: k for k, v in amap.items()}
        for col, k in fx.get("act", {}).get(facing, {}).items():
            src_of[int(col)] = int(k)
        for col, k in src_of.items():
            if k < act_per:
                cols[r][col] = ink(scale(act[r][k], fa), palette)
        for col, k in fx.get("walk_cols", {}).items():
            cols[r][int(col)] = ink(scale(walk[r][int(k)], fw), palette)
        if strike and facing in strike:
            # The strike sheet's figure is drawn slimmer than the walk sheet's: its poses are widened
            # to the standing frame's trunk (whole columns doubled), and take the walk's head.
            def trunk(sp):
                a = sp[..., 3] > 0
                return float(np.median(a[int(a.shape[0] * 0.42):int(a.shape[0] * 0.6)].sum(1)))
            own = ink(scale(act[r][0], fa), palette)
            wide = min(max(trunk(own) / max(trunk(strike[facing][0]), 1.0), 1.0), fx.get("strike_wide_max", 1.25))
            notes.append(f"strike poses x{wide:.2f} wide")
            for col, k in ((10, 1), (11, 2), (12, 3)):
                if col not in fx.get("keep_act", {}).get(facing, []):
                    sp = ink(crop(resize_axis(strike[facing][k], wide, 1)), palette)
                    if col not in fx.get("strike_own_head", {}).get(facing, []):
                        sp = ink(head_swap(cols[r][0], sp), palette)
                    cols[r][col] = sp
        for col in fx.get("act_headlock", {}).get(facing, []):
            pair, ok = head_lock([cols[r][0], cols[r][int(col)]], 0.4)
            notes.append(f"column {col} head {'locked' if ok else 'NOT locked'}")
            cols[r][int(col)] = ink(pair[1], palette)
        for col in fx.get("mirror_act", {}).get(facing, []):
            cols[r][int(col)] = cols[r][int(col)][:, ::-1]
        # The idle stands: of the action sheet's two rest poses the one with its feet together and
        # on the floor; when both are mid-step, the walk's own frame with the legs closest together.
        rest = [ink(scale(act[r][0], fa), palette), ink(scale(act[r][act_rest], fa), palette)]
        # (what is possessed stands as the sheet's first pose: its last one comes after the freed
        # frames and the model draws it freed)
        best = standing(rest) if cls == "hero" else rest[0]
        calm = standing(list(cols[r][:8]))
        if "idle" in fx and facing in fx["idle"]:
            best = cols[r][int(fx["idle"][facing])] if fx["idle"][facing] not in ("act7", "act0") else rest[1 if fx["idle"][facing] == "act7" else 0]
        elif not planted(best):
            best = legs_to(calm, h0)
            notes.append("idle from the walk")
        cols[r][8] = best
        # The idle stands with the walk's head, so nothing changes when a figure stops.
        if facing not in fx.get("no_headlock", []):
            pair, ok = head_lock([cols[r][0], cols[r][8]])
            cols[r][8] = ink(pair[1], palette)
            notes[-1] += ", idle" if ok else ", idle keeps its own head"
        def side_idle(idle, ready=False):
            # (the side idle stands on the same drawn legs as the walk: nothing changes style when a figure stops;
            # the ready stance: the feet apart, the hips a little lower)
            rcfg = rig_cfg(rg, facing, [idle], palette)
            if ready:
                rcfg["stance_now"] = rg.get("stance", [0.85, -0.6])
                rcfg["crouch_now"] = rg.get("crouch", 1)
            m, _ = rig.split(idle, rcfg["hip"], rcfg["legcols"], rcfg.get("skin_reach", 0))
            if "keep_behind" in rcfg:
                tail = idle[..., 3] > 0
                tail[:, max(int(body_x(idle)) - int(rcfg["keep_behind"]), 0):] = False
                tail[idle.shape[0] - 3:] = False
                m = m | tail
            ups9 = [(idle, m, body_x(idle) + rcfg.get("hip_dx", 0.0))] * 9
            got, got_x, _ = rig.side_walk(ups9, rcfg, rcfg["snap"])
            cols[r][8] = ink(got[8], palette)
            at_x[(r, 8)] = at_x[(r, 9)] = got_x[8] - rcfg.get("hip_dx", 0.0)
        if rigged and facing == "s" and rg.get("side_idle", True):
            side_idle(cols[r][8])
        if rigged and facing != "s":
            base = cols[r][8]
            rcfg = rig_cfg(rg, facing, [base], palette)
            made, stand, front_x = rig.front_walk(base, rcfg, rcfg["snap"], back=facing == "u")
            made = [ink(f, palette) for f in made]
            for k in range(8):
                at_x[(r, k)] = front_x[k]
            at_x[(r, 8)] = at_x[(r, 9)] = body_x(base)
            if rcfg.get("mirror_leg"):
                cols[r][8] = ink(stand, palette)
                at_x[(r, 8)] = at_x[(r, 9)] = front_x[8]
            for k, f in enumerate(made):
                cols[r][k] = f
            notes.append("walk from parts: the standing frame's own legs and arms, per phase")
        for col in range(10, 16):
            if cols[r][col] is None:
                # (phase 4: a column the action picture leaves out starts as the ready stance; the ops redraw it)
                cols[r][col] = cols[r][8]
        cols[r][9] = ink(breath(cols[r][8]), palette)
        # The windup lives: a way in (the pose still sinking), and a second hold drawing a pixel lower
        # (a tremble); the hit has a way back up (the standing figure, still ducked).
        cols[r][16] = ink(sink(cols[r][10], 2), palette)
        cols[r][17] = ink(sink(cols[r][10], 1), palette)
        cols[r][18] = ink(sink(cols[r][8], 2), palette)
        if (r, 8) in at_x:
            at_x[(r, 18)] = at_x[(r, 8)]
        if blow:
            srcs = {"blow": blow[r], "hurt": hurt[r] if hurt else None, "act": [scale(x, fa) for x in act[r]],
                    "strike": strike[facing] if strike and facing in strike else None, "side": side, "blow2": blow2[r] if blow2 else None,
                    **{k: v[0] for k, v in extra.items()}}
            lf = {**{k: v[1] for k, v in extra.items()}, "blow": blow_lift[r], "hurt": hurt_lift[r] if hurt else None, "side": side_lift if side else None, "blow2": blow2_lift[r] if blow2 else None}
            mp = {c: v for c, v in SRC2.items() if hurt or not v.startswith("hurt")}
            if facing == "s":
                # (the three-row picture draws the side row as a flat profile: the side row has its own picture)
                mp = {c: v for c, v in mp.items() if not v.startswith("blow")}
                if side:
                    mp.update(SIDE2)
            mp.update({int(c): v for c, v in fx.get("src", {}).get(facing, {}).items()})
            base, base_at = cols[r][8], at_x.get((r, 8), body_x(cols[r][8]))
            hx3t = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
            fixmap = {hx3t(a_): hx3t(b_) for a_, b_ in fx.get("head_recolour", {}).items()}
            hmaps = {kind: head_map(ink(v[0], refpal), cols[r][0]) for kind, v in srcs.items() if v is not None and kind in ("blow", "blow2", "hurt", "side")}
            for kind in extra:
                # (a fix picture: the head colours of the row's own ready stance there, when "fix_ready" names it)
                k0 = fx.get(kind + "_ready", {}).get(facing)
                hmaps[kind] = head_map(ink(extra[kind][0][int(k0)], refpal), cols[r][0]) if k0 is not None else {}
            if any(hmaps.values()):
                notes.append(f"{facing}: head colours " + str({k: len(v) for k, v in hmaps.items() if v}))
            for col, ref in mp.items():
                if ref == "keep":
                    continue
                kind, k = ref.split(":")
                sp = head_recolour(ink(srcs[kind][int(k)], refpal), {**(hmaps.get(kind) or {}), **fixmap})
                # (the three-row pictures draw the head a little smaller than the walk sheet: their front and back poses
                # take the walk's head; a hit seen from the front keeps its own face)
                swap = (kind in ("blow", "blow2") or (kind in ("hurt", "fix", "fix2") and facing == "u") or (kind in ("fix", "fix2") and facing == "d")) and col not in fx.get("own_head", {}).get(facing, [])
                if swap or col in fx.get("swap_head", {}).get(facing, []):
                    sp = ink(head_swap(cols[r][0], sp), palette)
                cols[r][col] = sp
                at_x.pop((r, col), None)
                # (only a contact, the drawing after it and a recoil leave the floor by themselves)
                lv = fx.get("lift", {}).get(facing, {}).get(str(col), lf[kind][int(k)] if lf.get(kind) and col in (11, 19, 20, 13) else 0)
                lifts[(r, col)] = int(lv) if lv >= 2 else 0
            if mp.get(8, "keep") != "keep":
                # The ready stance takes the walk's head too, and in the side row the walk's drawn legs, set apart.
                if facing not in fx.get("no_headlock", []) and facing not in fx.get("idle_own_head", []):
                    pair, ok = head_lock([cols[r][0], cols[r][8]])
                    cols[r][8] = ink(pair[1], palette)
                    notes.append(f"{facing}: ready stance " + ("with the walk's head" if ok else "keeps its own head"))
                if rigged and facing == "s" and rg.get("side_idle", True) and not rg.get("ready_own_legs"):
                    side_idle(cols[r][8], True)
                else:
                    at_x[(r, 8)] = at_x[(r, 9)] = feet_at(cols[r][8], "mid") + base_at - feet_at(base, "mid")
                cols[r][9] = ink(breath(cols[r][8]), palette)
            if mp.get(10, "keep") != "keep":
                if mp.get(16, "keep") == "keep":
                    cols[r][16] = ink(sink(cols[r][10], 2), palette)
            for col, of in ((20, 12), (21, 8), (22, 13), (18, 8)):
                if mp.get(col, "keep") == "keep":
                    # (no drawing for it: by rule)
                    cols[r][col] = cols[r][of] if col not in (21, 18) else ink(sink(cols[r][8], 2 if col == 21 else 3), palette)
                    lifts[(r, col)] = 0
                    if (r, of) in at_x:
                        at_x[(r, col)] = at_x[(r, of)]
            if mp.get(19, "keep") == "keep":
                cols[r][19] = ink(push(cols[r][11], facing), palette)
            # Where a pose stands: a foot (side row: the rear one, planted through the whole blow) where the idle's is.
            idle, idle_at = cols[r][8], at_x.get((r, 8), body_x(cols[r][8]))
            for col, ref in mp.items():
                if col == 8 or ref == "keep":
                    continue
                which = fx.get("foot", {}).get(facing, {}).get(str(col), "mid" if facing != "s" else FOOT2.get(col, "rear"))
                if which == "body":
                    continue
                at_x[(r, col)] = feet_at(cols[r][col], which) + idle_at - feet_at(idle, which) - float(fx.get("nudge", {}).get(facing, {}).get(str(col), 0))
            # The held pull-back's other drawings (the hold loops over 10, 17, 23, 24).
            grew = {}
            for lvl, col in ((1, 17), (2, 23), (3, 24)):
                got, grew[col] = live(cols[r][10], lvl, fx.get("live", {}).get(facing))
                cols[r][col] = ink(got, palette)
            for col, of in ((20, 12), (22, 13)):
                if mp.get(col, "keep") == "keep" and (r, of) in at_x:
                    at_x[(r, col)] = at_x[(r, of)]
                    lifts[(r, col)] = lifts.get((r, of), 0)
            for col, of in ((16, 10), (17, 10), (23, 10), (24, 10), (19, 11)):
                if col in mp and mp[col] != "keep":
                    continue
                if (r, of) in at_x:
                    at_x[(r, col)] = at_x[(r, of)] + (push_dx(cols[r][11]) if col == 19 else 0) + grew.get(col, 0)
                elif col in grew:
                    at_x[(r, col)] = body_x(cols[r][of]) + grew[col]
                else:
                    at_x.pop((r, col), None)
                lifts[(r, col)] = lifts.get((r, of), 0)
        else:
            # (no second-pass pictures yet: the new columns by rule)
            cols[r][19] = ink(push(cols[r][11], facing), palette)
            cols[r][20] = cols[r][12]
            cols[r][21] = ink(sink(cols[r][8], 2), palette)
            cols[r][22] = cols[r][13]
            cols[r][23] = cols[r][24] = cols[r][17]
            if (r, 8) in at_x:
                at_x[(r, 21)] = at_x[(r, 8)]
            if facing in fx.get("live", {}):
                # (phase 3, f5 gate g2: the Big Printer has no second-pass pictures, so its paper_storm hold showed one
                # drawing for 17, 23 and 24 and its fixes "live" did nothing: the hold drawings by rule, as for the rest)
                for lvl, col in ((1, 17), (2, 23), (3, 24)):
                    got, grew_ = live(cols[r][10], lvl, fx["live"][facing])
                    cols[r][col] = ink(got, palette)
                    if (r, 10) in at_x:
                        at_x[(r, col)] = at_x[(r, 10)] + grew_
                    lifts[(r, col)] = lifts.get((r, 10), 0)
    # Phase 4: a row that is another row's drawings (fixes "row_like": the Meeting's table seen from behind is the same table).
    for facing, like in fx.get("row_like", {}).items():
        r, r2 = FACINGS.index(facing), FACINGS.index(like)
        cols[r] = list(cols[r2])
        for (rr, c), v in list(at_x.items()):
            if rr == r2:
                at_x[(r, c)] = v
        for (rr, c), v in list(lifts.items()):
            if rr == r2:
                lifts[(r, c)] = v
        notes.append(f"{facing}: the {like} row's drawings")
    # Phase 2: a thing on two stubby feet walks by rule from its standing pose (waddle()).
    if "waddle" in fx:
        for r, facing in enumerate(FACINGS):
            made = waddle(cols[r][8], fx["waddle"], facing)
            for k in range(8):
                cols[r][k] = ink(made[k], palette)
                at_x[(r, k)] = at_x.get((r, 8), body_x(cols[r][8])) + 1
        notes.append("walk by rule (waddle) from the standing pose")
    if "float" in fx:
        for r, facing in enumerate(FACINGS):
            made = hover(cols[r][8], fx["float"])
            for k in range(8):
                at_x[(r, k)] = at_x.get((r, 8), body_x(cols[r][8])) + 1 + (made[k].shape[1] - 2 - cols[r][8].shape[1]) // 2
                cols[r][k] = ink(made[k], palette)
        notes.append("walk by rule (float) from the standing pose")
    # One face for a row (1c): where the walk's head is another drawing than the ready stance's (a lighter face, other
    # shading), the walk takes the stance's head; a boss's moves take it too (build_moves). fixes "head_from_idle": ["s"].
    for facing in fx.get("head_from_idle", []):
        r = FACINGS.index(facing)
        for k in fx.get("head_from_idle_cols", {}).get(facing, list(range(8))):
            x0 = body_x(cols[r][k])
            new = ink(head_swap(cols[r][8], cols[r][k]), palette)
            if (r, k) in at_x:
                at_x[(r, k)] += body_x(new) - x0 if new.shape[1] != cols[r][k].shape[1] else 0
            cols[r][k] = new
    if fx.get("align") == "base":
        # (phase 4: a thing without a head, the Meeting's table on its ring of chairs, stands with the middle of its lowest
        # rows on the foot point: the top 45 % that body_x reads is a paper stack or a tilted table top)
        for r in range(3):
            for c in range(NC):
                a_ = cols[r][c][..., 3] > 0
                low = a_[int(a_.shape[0] * 0.7):].any(0)
                xs_ = np.where(low)[0]
                if len(xs_):
                    at_x[(r, c)] = (xs_.min() + xs_.max() + 1) / 2.0
    # One cell for all: the body's middle on the foot point's x, the soles on its y.
    def mid(r, c):
        return at_x.get((r, c), body_x(cols[r][c]))
    # The idle's head stands where the walk's head is (no step sideways when a figure stops).
    for r in range(3):
        ref = cols[r][0]
        nr = neck_row(ref)
        head = ref[:nr]
        hc = np.where((head[..., 3] > 0).any(0))[0]
        head = head[:, hc.min():hc.max() + 1]
        hm = head[..., 3] > 0
        h0x = anchors_mod._find_head(ref, head, hm, 9)[0] - mid(r, 0)
        hix, _, fit = anchors_mod._find_head(cols[r][8], head, hm, 9)
        if fit > 0.6 and abs((hix - mid(r, 8)) - h0x) <= 4 and not blow:
            at_x[(r, 8)] = at_x[(r, 9)] = hix - h0x
    left = max(mid(r, c) for r in range(3) for c in range(NC))
    right = max(cols[r][c].shape[1] - mid(r, c) for r in range(3) for c in range(NC))
    half = int(np.ceil(max(left, right))) + 1
    top = max(cols[r][c].shape[0] + lifts.get((r, c), 0) for r in range(3) for c in range(NC)) + 1
    cw = (half * 2 + 3) // 4 * 4
    ch = (top + 1 + 3) // 4 * 4
    foot = (cw // 2, ch - 1)
    sheet = Image.new("RGBA", (cw * NC, ch * 3), (0, 0, 0, 0))
    for r in range(3):
        for c in range(NC):
            s = cols[r][c]
            x = c * cw + foot[0] - int(round(mid(r, c)))
            x = min(max(x, c * cw), (c + 1) * cw - s.shape[1])
            sheet.alpha_composite(Image.fromarray(s, "RGBA"), (x, r * ch + foot[1] - s.shape[0] - lifts.get((r, c), 0)))
    px = np.asarray(sheet).copy()
    # A figure's colours: what fewer than one pixel in 300 has goes to the nearest colour it keeps
    # (a generated sheet scatters near-colours; a drawn one has a few ramps).
    solid = px[..., 3] > 0
    cs, counts = np.unique(px[solid][:, :3], axis=0, return_counts=True)
    keep = (counts >= max(solid.sum() / 300.0, 8)) | np.array([tuple(c) in CYAN or tuple(c) == INK for c in cs])
    if keep.sum() >= 8 and not keep.all():
        px[..., :3][solid] = snap(px[solid][:, :3].reshape(-1, 1, 3), cs[keep]).reshape(-1, 3)
    if cls != "hero":
        # What possesses glows at the head and collar; a cyan speck lower down (a hand, a hem) is
        # noise of the sheet and takes its left neighbour's colour.
        for r in range(3):
            for c in range(NC):
                cell = px[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
                rows = np.where((cell[..., 3] > 0).any(1))[0]
                if not len(rows):
                    continue
                cut = rows.min() + int((rows.max() - rows.min()) * 0.5)
                for y in range(cut, ch):
                    for x in range(1, cw):
                        if cell[y, x, 3] and tuple(cell[y, x, :3]) in CYAN and cell[y, x - 1, 3]:
                            cell[y, x, :3] = cell[y, x - 1, :3]
    for facing, table in fx.get("recolour", {}).items():
        r = FACINGS.index(facing)
        band = px[r * ch + int(ch * float(fx.get("recolour_below", 0.0))):(r + 1) * ch]
        for a, b in table.items():
            ca, cb = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b)]
            m = (band[..., 0] == ca[0]) & (band[..., 1] == ca[1]) & (band[..., 2] == ca[2]) & (band[..., 3] > 0)
            band[..., :3][m] = cb
    # Columns appended after the build's own (round 2 of 1c: fixes "more"): each starts as a copy of a column the build
    # made and is then worked into its own drawing by the ops below.
    more = fx.get("more", [])
    if more:
        wide = np.zeros((px.shape[0], cw * (NC + len(more)), 4), px.dtype)
        wide[:, :px.shape[1]] = px
        for i, src_c in enumerate(more):
            wide[:, (NC + i) * cw:(NC + i + 1) * cw] = px[:, int(src_c) * cw:(int(src_c) + 1) * cw]
        px = wide
    sheet_ops(px, [o for o in fx.get("ops", []) if o.get("sheet", "main") == "main"], cw, ch, foot)
    for row, col, x, y, colour in fx.get("px", []):
        px[row * ch + y, col * cw + x] = (0, 0, 0, 0) if colour is None else tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    sheet = Image.fromarray(px, "RGBA")
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / "figures" / f"{fid}.png", optimize=True)
    heights = [int(np.median([cols[r][c].shape[0] for c in (2, 6, 8)])) for r in range(3)]
    stand = int(np.median(heights)) - above
    # The stride: how far the feet are apart at a contact against a passing frame, over four frames.
    def feet_w(s):
        a = s[..., 3] > 0
        xs = np.where(a[int(a.shape[0] * 0.9):].any(0))[0]
        # (a thing that floats may have nothing in its lowest rows in a frame of its hover)
        return xs.max() - xs.min() + 1 if len(xs) else 0
    spread = max(feet_w(cols[0][0]), feet_w(cols[0][4])) - min(feet_w(cols[0][2]), feet_w(cols[0][6]))
    # (kept within what a figure of its class can step: a coat or a parcel hides the feet's spread)
    lo_s, hi_s = (4.0, 5.5) if cls in ("boss", "great") else (3.0, 4.5)
    stride = max(lo_s, min(hi_s, round(spread / 4.0 * 2) / 2))
    if "s" in fx.get("rig", {}).get("rows", []):
        stride = rig_stride          # (the drawn legs' stance foot moves exactly this far a frame)
    end = "down" if cls == "hero" else "freed"
    meta = {"sheet": f"figures/{fid}.png", "class": cls, "cell": [cw, ch], "foot": list(foot), "cols": NC + len(more), "height": stand,
            "stride": stride, "facings": FACINGS,
            "clips": {"walk": list(range(8)), "idle": [8, 9], "wind": [16, 10] if cls == "hero" else [16, 10, 17, 23, 24], "strike": [11, 19, 20, 12], "recover": [21], "hit": [13, 22, 18], end: [14, 15]}}
    meta["clips"].update(fx.get("clips", {}))
    if above:
        meta["above"] = above
    # (what else the engine is told about this figure: a clip of one row, "clips_u", the throw's split line)
    meta.update(fx.get("meta", {}))
    if cls != "hero":
        # What glows: the cyan of what possesses, never in the freed frames.
        g = np.zeros_like(px)
        m = np.zeros(px.shape[:2], bool)
        for c in CYAN:
            m |= (px[..., 0] == c[0]) & (px[..., 1] == c[1]) & (px[..., 2] == c[2]) & (px[..., 3] > 0)
        m[:, 14 * cw:16 * cw] = False
        g[m] = px[m]
        Image.fromarray(g, "RGBA").save(OUT / "figures" / f"{fid}-glow.png", optimize=True)
        meta["glow"] = f"figures/{fid}-glow.png"
    if cls == "hero":
        # Where worn items attach, per row and column (anchors.py), from the sheet as it is written.
        meta["anchors"] = anchors_mod.anchors(px, cw, ch, foot, FACINGS)
    if cls in ("boss", "great") or list(SRC.glob(f"{fid}-move-*.*")):
        moves = build_moves(fid, palette, cols, fx, target, check, fw, {k: [ink(x, refpal) for x in v[0]] for k, v in extra.items()}, (px, cw, ch, foot))
        if moves:
            meta["moves"] = moves
    lo, hi = CLASS_RANGE[cls]
    flag = "" if lo <= stand <= hi else "  OUT OF RANGE"
    print(f"{fid}: {cls}, standing {stand} px (s/d/u {heights}){flag}, cell {cw}x{ch}, stride {stride}, read at pitch {wp:.2f}/{ap:.2f} "
          f"(walk {h_walk} -> x{fw:.2f}, act {h_act} -> x{fa:.2f}); " + "; ".join(notes))
    if check:
        write_check(fid, sheet, meta, check)
    return meta


# Phase 3 (floor 2 gate r4: "long idle holds read as stopped frames"; the breath was one pixel every 0.6 s): figures whose
# idle is the ready stance and its breath get two more drawings by rule, the same two with the body above the hips a
# pixel over (a weight shift: head, shoulders, arms and what the hands hold), so the idle is four drawings in 1.2 s:
# rest, breath, rest shifted, breath shifted. Heroes keep theirs (their worn items have anchors per column); a figure
# with an idle of its own (a thing that pulses) keeps its own; fixes "idle_sway": false opts out.
SWAY_HIP = 0.42
# (the things drawn by things.py keep their own idles: the Ring Light walks and stands on its tripod by its own rule)
SWAY_SKIP = {"de-ringlamp", "de-melding", "de-zwam"}


def sway(cell, hip, foot_y, loose_colours=(), by=(1, 0), neck=None, head_by=(0, 0)):
    """One drawing of the idle's weight shift: what stands on the floor stays, the rest moves a pixel to the right.
    Below the hips only the legs stay: the pieces of colour inside the ink (4-connected) that reach the feet. A hand that
    hangs below the hips, the hammer or the parcel it holds, is not a leg and moves with the arm (phase 3: the Moderator's
    hammer head stayed by his ankle while its handle moved with his hand, a kink). Ink between a moving and a staying
    piece is drawn at both places; ink is laid round whatever the move left bare. `by` (phase 3, op "lean"): how far
    what moves goes, [dx, dy]; above row `neck` it goes `head_by` further."""
    a = cell[..., 3] > 0
    k = a & (cell[..., :3] == INK).all(-1)
    inner = a & ~k
    low = np.zeros_like(a)
    low[hip:] = True
    lab, nl = ndi.label(inner & low)
    legs = np.zeros_like(a)
    for j in set(np.unique(lab[max(foot_y - 2, 0):foot_y + 1])) - {0}:
        legs |= lab == j
    # (colours that are never a leg, fixes "sway_loose": the Picket Line's poles, held in the fists, end below the hips)
    for c in loose_colours:
        legs &= ~(cell[..., :3] == c).all(-1)
    near = lambda m: ndi.binary_dilation(m, structure=ndi.generate_binary_structure(2, 1))
    loose = inner & low & ~legs
    move = (a & ~low) | loose | (k & low & near(loose))
    stay = a & ~move | (k & low & near(legs))
    out = np.zeros_like(cell)
    out[stay] = cell[stay]
    shifted = np.zeros_like(cell)
    H, W = move.shape
    parts = [(move, by)]
    if neck is not None and tuple(head_by) != (0, 0):
        top = np.zeros_like(move)
        top[:neck] = True
        parts = [(move & ~top, by), (move & top, (by[0] + head_by[0], by[1] + head_by[1]))]
    for part, (dx, dy) in parts:
        ys, xs = np.where(part)
        ty, tx = ys + int(dy), xs + int(dx)
        ok = (ty >= 0) & (ty < H) & (tx >= 0) & (tx < W)
        shifted[ty[ok], tx[ok]] = cell[ys[ok], xs[ok]]
    sm = shifted[..., 3] > 0
    out[sm] = shifted[sm]
    oa = out[..., 3] > 0
    oi = oa & ~(out[..., :3] == INK).all(-1)
    # (a closed outline where the move opened one: round the moved pieces and round what they left)
    bare = ~oa & near(oi) & (near(sm) | a)
    out[bare] = (*INK, 255)
    return out


def idle_cycle(fid, meta):
    fx_path = HERE / "fixes" / f"{fid}.json"
    fx = json.loads(fx_path.read_text()) if fx_path.exists() else {}
    if meta.get("class") not in ("colleague", "boss", "great") or fx.get("idle_sway", True) is False or fid in SWAY_SKIP:
        return
    if list(meta["clips"].get("idle", [])) != [8, 9] or any(k.startswith("clips_") and "idle" in v for k, v in meta.items() if isinstance(v, dict)):
        return
    cw, ch = meta["cell"]
    fxp, fyp = meta["foot"]
    n = int(meta.get("cols", 25))
    hip = fyp - int(round(meta.get("height", 50) * SWAY_HIP))
    loose = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in fx.get("sway_loose", [])]

    px = np.asarray(Image.open(OUT / meta["sheet"]).convert("RGBA"))
    out = np.zeros((px.shape[0], px.shape[1] + 2 * cw, 4), np.uint8)
    out[:, :px.shape[1]] = px
    for i, src in enumerate((8, 9)):
        for r in range(px.shape[0] // ch):
            cell = px[r * ch:(r + 1) * ch, src * cw:(src + 1) * cw].copy()
            out[r * ch:(r + 1) * ch, (n + i) * cw:(n + i + 1) * cw] = sway(cell, hip, fyp, loose)
    Image.fromarray(out, "RGBA").save(OUT / meta["sheet"], optimize=True)
    if meta.get("glow"):
        # (the glow sheet's new columns: what glows of the main sheet's new drawings, the cyan of what possesses, as
        # the build draws every glow sheet; sway() is never run on a glow sheet, its outline step would ink the glow)
        gp = OUT / meta["glow"]
        g0 = np.asarray(Image.open(gp).convert("RGBA"))
        g = np.zeros((g0.shape[0], g0.shape[1] + 2 * cw, 4), np.uint8)
        g[:, :g0.shape[1]] = g0
        new = out[:, n * cw:(n + 2) * cw]
        m = np.zeros(new.shape[:2], bool)
        for c in CYAN:
            m |= (new[..., :3] == c).all(-1) & (new[..., 3] > 0)
        blk = np.zeros_like(new)
        blk[m] = new[m]
        g[:, n * cw:(n + 2) * cw] = blk
        Image.fromarray(g, "RGBA").save(gp, optimize=True)
    meta["cols"] = n + 2
    meta["clips"]["idle"] = [8, 9, n, n + 1]


def grow_figure(fid, meta):
    """Phase 1d (the gate: "the bosses are the size of a colleague"): fixes "grow": {"rows": [h, ...]} doubles the rows
    that lie h pixels above the foot line (legs and body, never the head) in every cell of the figure's sheets (main, glow,
    moves, moves glow), the last step of the build, after every hand fix, so the ops keep their coordinates. A cell grows
    by four rows (the ones not doubled are empty rows on top), the foot point moves down with it; nothing is resampled.
    The standing height grows by the rows doubled. fixes "hand" (per row s/d/u, and per attack under "moves") is in the
    grown sheet's pixels."""
    fx_path = HERE / "fixes" / f"{fid}.json"
    fx = json.loads(fx_path.read_text()) if fx_path.exists() else {}
    rows = sorted(int(h) for h in fx.get("grow", {}).get("rows", []))
    if rows:
        assert len(rows) <= 4, f"{fid}: at most four rows grow"

        def grown(path, cw, ch, foot):
            px = np.asarray(Image.open(path).convert("RGBA"))
            nrows = px.shape[0] // ch
            out = np.zeros((nrows * (ch + 4), px.shape[1], 4), np.uint8)
            dup = {foot[1] - h for h in rows}
            for r in range(nrows):
                cell = px[r * ch:(r + 1) * ch]
                lines = []
                for y in range(ch):
                    lines.append(cell[y])
                    if y in dup:
                        lines.append(cell[y])
                block = np.stack(lines)
                pad = ch + 4 - block.shape[0]
                out[r * (ch + 4) + pad:(r + 1) * (ch + 4)] = block
            Image.fromarray(out, "RGBA").save(path, optimize=True)
        cw, ch = meta["cell"]
        for rel in (meta["sheet"], meta.get("glow")):
            if rel:
                grown(OUT / rel, cw, ch, meta["foot"])
        done = set()
        for mv in (meta.get("moves") or {}).values():
            mcw, mch = mv["cell"]
            for rel in (mv["sheet"], mv.get("glow")):
                if rel and rel not in done:
                    done.add(rel)
                    grown(OUT / rel, mcw, mch, mv["foot"])
        for m in [meta] + list((meta.get("moves") or {}).values()):
            m["cell"] = [m["cell"][0], m["cell"][1] + 4]
            m["foot"] = [m["foot"][0], m["foot"][1] + 4]
            # (a move's measured tops, build_moves "top", grow by the doubled rows under them)
            if isinstance(m.get("top"), list):
                m["top"] = [[t + sum(1 for h in rows if h < t) if t else 0 for t in row] for row in m["top"]]
        meta["height"] = meta["height"] + len(rows)
        print(f"{fid}: grown by {len(rows)} rows (at {rows} above the foot line) to {meta['height']} px")
    hand = fx.get("hand", {})
    if hand:
        if any(k in FACINGS for k in hand):
            meta["hand"] = {k: v for k, v in hand.items() if k in FACINGS}
        for attack, h in hand.get("moves", {}).items():
            if attack in (meta.get("moves") or {}):
                meta["moves"][attack]["hand"] = h


def cut_cells(fid, meta):
    """(phase 3, f6 code review M1/L1) A drawing that fits its cell has nothing but its outline, or nothing, on the cell's
    border; a pixel of any other colour there is a drawing cut by the cell's edge (a head's top, a drone's arm, a tray).
    Checks the figure's own sheets (main and moves, as build.py wrote them). Returns [(sheet, row, column, edges)],
    edges "T", "L", "R", "B" for the top, left, right and bottom border."""
    found = []
    sheets = [(meta["sheet"], meta["cell"])] + [(mv["sheet"], mv["cell"]) for mv in (meta.get("moves") or {}).values()]
    for rel, (cw, ch) in dict(sheets).items():
        px = np.asarray(Image.open(OUT / rel).convert("RGBA"))
        col = (px[..., 3] > 0) & ~((px[..., 0] == INK[0]) & (px[..., 1] == INK[1]) & (px[..., 2] == INK[2]))
        for r in range(px.shape[0] // ch):
            for c in range(px.shape[1] // cw):
                m = col[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
                edges = "".join(e for e, b in (("T", m[0]), ("L", m[:, 0]), ("R", m[:, -1]), ("B", m[-1])) if b.any())
                if edges:
                    found.append((rel, r, c, edges))
    return found


def write_check(fid, sheet, meta, out):
    out.mkdir(parents=True, exist_ok=True)
    cw, ch = meta["cell"]
    bg = Image.new("RGBA", sheet.size, (40, 58, 72, 255))
    px = bg.load()
    for r in range(3):
        for x in range(sheet.width):
            px[x, r * ch + meta["foot"][1]] = (70, 90, 104, 255)
    bg.alpha_composite(sheet)
    bg.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(out / f"{fid}.png")

    def frame(r, c):
        f = Image.new("RGBA", (cw, ch), (40, 58, 72, 255))
        f.alpha_composite(sheet.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)))
        return f
    end = "down" if "down" in meta["clips"] else "freed"
    for name, seq, ms in (("walk", meta["clips"]["walk"], 80), ("idle", [8, 8, 9, 9], 300),
                          ("act", [8, 10, 10, 10, 11, 12, 12, 8, 13, 13, 8, 8] + meta["clips"][end] * 2, 140)):
        frames = []
        for c in seq:
            row = Image.new("RGBA", (cw * 3 + 8, ch), (40, 58, 72, 255))
            for r in range(3):
                row.paste(frame(r, c), (r * (cw + 4), 0))
            frames.append(row.resize((row.width * 4, row.height * 4), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
        frames[0].save(out / f"{fid}-{name}.gif", save_all=True, append_images=frames[1:], duration=ms, loop=0)
    # The walk as a strip per facing, for a look frame by frame.
    strip = Image.new("RGBA", (cw * 8, ch * 3), (40, 58, 72, 255))
    strip.alpha_composite(sheet.crop((0, 0, cw * 8, ch * 3)))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(out / f"{fid}-walk.png")
    if "anchors" in meta:
        anchors_mod.check(sheet, meta, out / f"{fid}-anchors.png")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = None
    for a in sys.argv[1:]:
        if a == "--check":
            check = HERE / "check"
        elif a.startswith("--check="):
            check = pathlib.Path(a[8:])
    palette = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in json.loads(PALETTE.read_text())["colors"][:FIGURE_COLOURS]], np.uint8)
    path = OUT / "figures.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data["_doc"] = ("Style A's figures (art/stylea/figures/build.py writes this file; docs/reference/style-a.md §6). Per figure: the "
                    "sheet (three rows: s side facing right, d to the viewer, u from behind; `cols` columns), the cell, the foot "
                    "point in a cell (the soles' middle; the sprite's lowest row is the row above foot y), the standing height, the "
                    "stride (pixels the body travels per walk frame), the clips (clip -> columns) and, for what is possessed, a "
                    "second sheet with only what glows. Clips: walk (eight), idle [ready stance, its breath], wind (a hero: [pull-back]; "
                    "others: [way in, hold, hold'], the way in three ticks, then the holds alternate), strike [contact, the held "
                    "contact's second drawing, the drawing between contact and recovery, recovery] (contact 4 ticks, then the two "
                    "contact drawings alternate every 4 ticks while the strike lasts, the in-between 3 ticks, the recovery the rest), "
                    "recover [the drawing between recovery and idle] (3 ticks before idle), hit [recoil, stagger, way back up], "
                    "freed or down. A boss's other attacks are in \"moves\": per attack id its own sheet (and glow sheet), that "
                    "sheet's cell and foot point, and its clips wind [way in, hold, hold'], strike (four drawings, as the clip "
                    "strike) and recover (one); an attack not listed plays the figure's own clips. Heroes have anchors "
                    "(art/stylea/figures/anchors.py): per zone and row the point in the cell, per column, where a worn item "
                    "attaches (buffer pixels, cell coordinates). Phase 2 (art/stylea/figures/skins.py): `skins` (name -> sheet, glow "
                    "and moves in the figure's own layout), `variants` (corruption stage -> skin) and `phase` ({below, skin}: a "
                    "boss's look under that share of its hit points).")
    data.setdefault("figures", {})
    # (phase 2: a group is built after its parts, group.py; asking for a group builds its parts first)
    import group as group_mod
    order = []
    for fid in (args or FIGURES):
        for p in group_mod.GROUPS.get(fid, {}).get("parts", []):
            if p not in order:
                order.append(p)
        if fid not in order:
            order.append(fid)
    parts_meta = {}
    for fid in order:
        if fid in group_mod.GROUPS:
            if not all(p in parts_meta for p in group_mod.GROUPS[fid]["parts"]):
                print(f"{fid}: its parts are not all there")
                continue
            gfx = HERE / "fixes" / f"{fid}.json"
            data["figures"][fid] = group_mod.compose(fid, parts_meta, json.loads(gfx.read_text()) if gfx.exists() else {})
            grow_figure(fid, data["figures"][fid])
            idle_cycle(fid, data["figures"][fid])
            if check:
                write_check(fid, Image.open(OUT / data["figures"][fid]["sheet"]).convert("RGBA"), data["figures"][fid], check)
            continue
        if not list(SRC.glob(f"{fid}-walk.*")) or not list(SRC.glob(f"{fid}-act.*")):
            print(f"{fid}: no pictures yet")
            continue
        meta = build_figure(fid, palette, check)
        if FIGURES[fid] == "part":
            parts_meta[fid] = meta
            continue
        data["figures"][fid] = meta
        grow_figure(fid, data["figures"][fid])
        idle_cycle(fid, data["figures"][fid])
    data["figures"] = {k: data["figures"][k] for k in FIGURES if k in data["figures"] and FIGURES[k] != "part"}
    path.write_text(json.dumps(data, indent=1) + "\n")
    # Phase 2: the skins made by rule from the finished sheets (corruption stage 1, a boss's late phase).
    import skins
    skins.apply(args or None)
    if check:
        # One palette and one skin ramp per figure, across its sheets (drift.py): the build fails on drift.
        import drift
        # (a group is checked through its parts, one person each: the group's own frames hold three skins and a banner)
        bad = sum(drift.check(fid, data["figures"][fid]) for fid in order if fid in data["figures"] and "group" not in data["figures"][fid])
        bad += sum(drift.check(fid, m) for fid, m in parts_meta.items())
        print("drift: %d frame(s) flagged" % bad if bad else "drift: clean")
    # (phase 3, f6 code review M1: three drawings went out cut by their cell and nothing said so) a coloured pixel on a
    # cell's top, left or right border fails the build; on the bottom border (the foot line, where a thing laid on the
    # floor may end) it is reported only
    cut = [x for fid in order if fid in data["figures"] for x in cut_cells(fid, data["figures"][fid])]
    for rel, r, c, edges in cut:
        print(f"CUT {rel} cell [{r}, {c}]: a coloured pixel on its border ({edges}){'' if set(edges) - {'B'} else ', bottom only: reported'}")
    hard = [x for x in cut if set(x[3]) - {"B"}]
    for gid in group_mod.GROUPS:
        if gid in order:
            group_mod.remove_parts(data, gid)
    if hard:
        raise SystemExit(f"build: {len(hard)} cell(s) cut by their border (CUT above); give the drawing room (fixes mv_pad, an op's dx)")
    if check and bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
