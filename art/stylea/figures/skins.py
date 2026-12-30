#!/usr/bin/env python3
"""Style A's other drawings of a figure (phase 2), made by rule from its finished sheets: a figure's
`skins` in stylea/figures.json, the same layout as its own sheet (game/stylea/figures.gd picks one).

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/figures/skins.py [id ...]

Run it after build.py (build.py writes a figure's entry anew and calls this at its end).

- `c1`, corruption stage 1 ("subtle", floor 4; floors.json `corruption`): the skin goes a sickly
  grey-beige, one ramp step for one ramp step (SICK), on every sheet of the figure (main, glow
  untouched, moves). Floor 4's own types and every colleague with a stage-1 sprite in the game
  (enemies.json `variants` "1") get it; `variants` {"1": "c1"} says so.
- `c2`, corruption stage 2 ("elder", floors 5-7): the skin a drowned grey-teal (SEA, one palette colour for one),
  and drawn additions by rule (`tendrils()`): cyan tendrils (12 px, two thick at the root) from both shoulders
  (front, back) and from the back of the neck and the back shoulder (side), up to about the eyes, behind the figure
  only (never over a face, a hand or a prop), the small things two short ones from the top,
  placed on the head of every drawing (found by matching the walk's and the stance's head, so they stay on the
  same point of the face from drawing to drawing), a pixel of sway per column, a darker cyan underside and an
  ink outline where they leave the figure; a raised arm or prop is in front of them (never a tendril pixel over the figure). Every colleague with a stage-2 sprite in the game (variants "2");
  `variants` {"1": "c1", "2": "c2"}. The freed columns (14, 15) get the skin but no tendrils.
- a boss's late phase (enemies.json `phase_sprite`, under `below` of its hit points): a skin named
  in PHASE, its colours mapped as written there (Purpose's rainbow scarf goes grey).
Only palette colours are used (a map from palette colour to palette colour), so the sheets stay on
the palette with alpha 0 or 255.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
OUT = ROOT / "themes" / "b_helpdesk" / "stylea"
ENEMIES = ROOT / "themes" / "b_helpdesk" / "enemies.json"

# The two skin ramps of the palette (art/stylea/palette.py) and the colours the figures' faces
# came out in, each to a greyer, paler tone of the palette: possessed for longer, not a monster yet.
SICK = {
    "#7A4A3A": "#6C5949", "#B8765A": "#937A5D", "#E0A07A": "#C8B48E", "#F6C8A0": "#E0CBA3", "#FFE4C8": "#F4F1E8",
    "#3A2218": "#302A2F", "#5C3626": "#4B3F3A", "#86523A": "#6C5949", "#AE7450": "#937A5D", "#B88466": "#937A5D",
}
# Stage 2: the skin a cold grey-teal, drowned rather than sick (the game's stage-2 sprites go sea-green; the
# palette's figure colours have no mint, and the possessing cyan stays for the tendrils and the eyes).
SEA = {
    "#FFE4C8": "#99AFBA", "#F6C8A0": "#85A2AB", "#E0A07A": "#5F828D", "#B8765A": "#315E70", "#7A4A3A": "#2D4A54",
    "#B88466": "#5F828D", "#AE7450": "#5F828D",
}
# (the darker ramp's three dark steps are left: on these sheets they are mostly hair, brows and beards)
# (floor-5 review: in the possession cyans of the glow sheets, never the player shots' cyan-white #A8F0FF or their rim)
T_CORE, T_SHADE, T_TIP, INKC = (0x00, 0xE5, 0xFF), (0x12, 0xA5, 0xB0), (0x00, 0xE5, 0xFF), (0x14, 0x12, 0x1C)
# Warm tones the build snapped some skin pixels to (and stage 1's own targets): remapped where they touch the skin, so
# no tan speck stays on a stage-2 face or hand (floor-5 gate); a vest stripe in the same tone elsewhere keeps its colour.
# (f5 code review 2, L1: not paper white #F4F1E8. The c2 sheets are made from the base sheets, where that is real white,
# not a snapped skin tone: teeth, eye whites, a collar tip and small papers went grey)
SEA_GROW = {"#937A5D": "#5F828D", "#C8B48E": "#85A2AB", "#6C5949": "#315E70", "#E0CBA3": "#99AFBA",
            "#86523A": "#315E70", "#A57438": "#5F828D", "#8D6036": "#315E70"}
# Per figure (f5 gate round 2): "hair" (main colour, [colours]): those colours stay where they are joined (4-connected,
# through one another) to the hair's main colour: a brown head of hair drawn with skin-ramp highlights went streaky
# grey-teal, and a lone highlight on the back of the head read as a cyan eye; "grow": more warm tones remapped as
# SEA_GROW is (small patches touching the remapped skin; outside the hair), the brown speck under a lip.
SEA_FIG = {
    "de-consultant": {"hair": ("#6F4B32", ["#7A4A3A", "#86523A", "#AE7450", "#5C3626", "#937A5D"]), "grow": {"#5C3626": "#2D4A54", "#6F4B32": "#315E70"}},
    # (f7 gate round 1, agy: teal specks in his brown hair from behind, brown in his grey hands) the skin-ramp brown in
    # his hair stays where it joins the hair; the hair's brown in a hand goes with the skin
    "de-scrum-master": {"hair": ("#7A4E2D", ["#7A4A3A", "#5C3626", "#6F4B32"]), "grow": {"#7A4E2D": "#315E70"}},
}
# Stage 2's tentacles are the possession's cyan, not the violet of stages 0-1 (a violet one read as a scarf).
SEA_TENT = {"#75617F": "#12A5B0", "#483B58": "#315E70", "#3F2578": "#315E70", "#24163F": "#2D4A54"}
# (figures whose clothes are in those violets: the Influencer's lilac hoodie, the Moderator's hoodie, the Intern's tie,
# the Notification's shading; their tentacles keep the violet)
SEA_TENT_SKIP = {"de-influencer", "de-moderator", "de-stagiair", "de-melding"}
FREED_COLS = (14, 15)
# (a tendril's root tried this many pixels lower when a raised arm hides more than 1 - SHOW of it)
DROPS = (0, 2, 4)
SHOW = 0.6
# Tendril paths (dx, dy) from their root, the root on the head's lower edge; "hang" curls outward going down,
# "rise" leaves the neck outward and curls up. The last two points sway a pixel per column.
HANG = [(0, 0), (0, 1), (1, 2), (1, 3), (2, 4), (3, 4)]
# "gill" leaves the jaw's edge outward, like a gill or a whisker, and hooks down (nothing runs over the mouth)
GILL = [(0, 0), (1, 1), (2, 1), (3, 2), (3, 3), (2, 4)]
RISE = [(0, 0), (1, 0), (2, -1), (3, -2), (3, -3), (2, -4)]
# (polish pass) the tendrils as a clear trait: from the shoulders (front, back) and the back of the neck (side), up
# past the chin to about the eyes in an S, the tip hooked outward; two pixels thick for two thirds; behind the figure only.
UP = [(0, 0), (1, -1), (2, -1), (3, -2), (3, -3), (3, -4), (2, -5), (2, -6), (2, -7), (2, -8), (3, -9), (4, -10), (5, -10)]
SHORT = [(0, 0), (1, -1), (2, -1), (3, -2), (3, -3), (3, -4), (2, -5)]
SMALL_UP = [(0, 0), (1, -1), (2, -1), (2, -2), (2, -3), (2, -4), (3, -5), (4, -5)]
# A boss's late phase: skin name and a colour map (None: its saturated colours to greys); the share
# of hit points at or under which it shows is the game's own (enemies.json `phase_sprite.below`).
PHASE = {
    # (floor 4 gate round 1: only the lanyard and the heart went grey; the suit goes a silver grey too, as the
    # game's own grey sprite has it, so the late phase shows at a glance)
    "boss-purpose": ("grey", None, {"#415161": "#6A7182", "#3A3F4E": "#56607A", "#2B3140": "#3A3F4E", "#1E2230": "#2B3140"}),
    # (phase 3, f5 gate g1: the late phases of floor 5's bosses barely showed) the CFO in the red: his green visor and
    # grey-green vest go red and maroon; the Big Printer overheats: its cream body goes hot amber
    # (f5 gate g2: #315E70 is his possessed skin's shade now, and stays: the vest has none)
    "boss-cfo": ("red", {"#22603A": "#9E2A36", "#3C9A48": "#E5484D", "#2D4A54": "#5A1A26", "#284350": "#5A1A26"}),
    # (f5 gate g2: two cream steps went to one amber and the casing's light greys stayed grey, blotches on the lid and the
    # top-left light gone) one warm step for each step of the casing, its light greys included, lightness for lightness,
    # so the box keeps its shading: pale yellow lit faces, amber, ochre, orange edges, rust shade; the dark greys (feet,
    # face panel) and the paper stay
    # (phase 3, f6, after the f5 gate round 3: Opus read the saturated yellow as the opposite of the floor's cold corruption,
    # the largest warm field on screen, and agy saw the paper go cream with it) still an overheat, but scorched rather than
    # lit: each casing step one muted warm step, lightness for lightness and two steps no longer one (the mid grey and the
    # beige both went to one amber), peach lit edges, a dusty terracotta body, rust and a burnt brown in the shade; the
    # paper white (the lid's top, the sheets in the mouth) and the dark greys stay, so the paper reads against the casing
    "boss-printer": ("hot", {"#FFE4C8": "#F6C8A0", "#E0CBA3": "#E0A07A", "#C4C8CC": "#E0CBA3",
                             "#C8B48E": "#B88466", "#828C91": "#AE7450", "#937A5D": "#86523A", "#6C5949": "#5C3626"}),
    # Phase 3 (floors 6-7; the game has no late sprite for these: the share is the default half): the CTO's black hoodie
    # turns the violet of what possesses him, step for step, so the late phase shows at a glance.
    # The CEO's navy pinstripe suit turns gold, step for step (he shares floor 7 with the CTO, whose late phase is violet,
    # and the board room's floor is a dark crimson, so a red suit would sink into it).
    # (f7 gate round 1: the gold read as a flat mustard suit: its two top steps were a dusty tan and an ochre of one
    # lightness) the palette's gold ramp, one step for each step of the suit, dark bronze to a pale lit gold; PHASE_RIM
    # lights its top-left edges and makes it glow
    "boss-ceo": ("gold", {"#1E2230": "#282419", "#2B3140": "#413917", "#3A3F4E": "#8A6A10", "#415161": "#D9A51E", "#56607A": "#E9C46A"}),
    "boss-cto": ("glitch", {"#1E2230": "#24163F", "#2B3140": "#3F2578", "#3A3F4E": "#483B58", "#415161": "#6B3FD8"}),
    # (code review f6 H1: #624C8C and #9558C0 are the violet beam's floor tones, indices 97-98, kept for the light;
    # figures stay on indices 95 and below: the same lightness from the figure ramps)
}
# (phase 3, f5 gate g2: the CFO read as the least possessed figure of his floor, warm tan skin and dull violet tentacles
# among stage-2 colleagues in grey-teal with bright cyan tendrils) A boss that is possessed as far as its floor: its own
# sheets (main, moves) take the stage-2 skin in place, before any phase is drawn from them: SEA, the darkest step to the
# deep teal (#2D4A54 is the CFO's vest line, which goes maroon in the red), the darker ramp's patches that touch the skin
# (his scissor fist, lips, brows: at most `most` pixels) as the grow map says, and his tentacles in the possession's cyan.
# A colour map only (palette to palette), so a second run changes nothing.
POSSESS = {
    "boss-cfo": {
        "map": dict(SEA, **{"#7A4A3A": "#213845", "#75617F": "#00E5FF", "#483B58": "#12A5B0"}),
        "grow": dict(SEA_GROW, **{"#5C3626": "#315E70", "#4B3F3A": "#315E70", "#86523A": "#315E70", "#3A2218": "#213845"}),
        "most": 60,
    },
    # (phase 3, f6/f7 pre-gate: the floor-5 lesson up front) the CTO (floor 6) and the CEO (floor 7) are stage-2 floors'
    # bosses too: the same drowned skin and cyan tentacles as the CFO. The CTO's brown hair is drawn with skin-ramp
    # highlights: "hair" (as SEA_FIG) keeps what is joined to its main colour; his beard (#5C3626, #3A2218) stays brown.
    "boss-cto": {
        "map": dict(SEA, **{"#75617F": "#00E5FF", "#483B58": "#12A5B0"}),
        "grow": dict(SEA_GROW, **{"#86523A": "#315E70"}),
        "most": 60,
        "specks": {"#3A2218": "#213845", "#5C3626": "#2D4A54", "#6F4B32": "#315E70", "#86523A": "#315E70", "#4B3F3A": "#2D4A54"},
        "specks_most": 10,
        "hair_top": ["#6F4B32", "#7A4A3A", "#86523A", "#AE7450", "#B88466", "#937A5D", "#C8B48E", "#6C5949", "#5C3626", "#3A2218"],
    },
    "boss-ceo": {
        "map": dict(SEA, **{"#75617F": "#00E5FF", "#483B58": "#12A5B0"}),
        "grow": dict(SEA_GROW, **{"#5C3626": "#315E70", "#86523A": "#315E70"}),
        "most": 60,
    },
}
# (phase 3, f4 gate round 3: the grey phase kept his warm skin, so the overhead drawing read as another man than
# the grey suit; in these phases the skin and hair go the way of corruption stage 1, SICK, too)
PHASE_SICK = {"boss-purpose"}
# (phase 3, the CTO: his hoodie's slate greys are also the shading of his jeans and the drone's body: the phase's map
# works only above this share of the standing height over each cell's foot point, so the legs and the drone keep theirs)
PHASE_ABOVE = {"boss-cto": 0.26}
# (phase 3, f6 gate 2: the CTO's goggles on his forehead are drawn in the hoodie's slate greys and went violet with it) a
# patch of the mapped colours (8-connected, per cell) that lies wholly within this many rows of the drawing's top keeps
# its colours: a thing on the head; the hoodie, its hood and a raised sleeve reach further down
PHASE_HEAD = {"boss-cto": 17}
# (phase 3, f7 pre-gate: the CEO's late phase turned his golf club's dark grip and shaft gold: they are drawn in the
# suit's navy steps) the phase's map works only on the bulk of those colours: what survives an opening of the mapped
# colours' mask by a 3 x 3 square, grown back this many pixels inside the mask (the suit's one-pixel edges), so a club
# or a tentacle one or two pixels thick keeps its colours
# (and under `below` of the height over each cell's foot point the whole map works: the legs drawn by rule are thin too)
PHASE_THIN = {"boss-ceo": {"grow": 2, "below": 0.3}}
# (phase 3, f7 gate round 1: "a late phase that reads as a phase": things that matter glow) the pixels the phase's map
# changed that have ink or nothing above them or to their left (the lit edges, light from the top left) take `light`,
# and the phase has a glow sheet of its own: the figure's glow plus those edges in `glow` (drawn additively, a gilt rim)
PHASE_RIM = {"boss-ceo": {"light": "#FFD84A", "glow": "#8A6A10"}}
# Phase 4 (floor 8): a boss of three phases (enemies.json `pattern.phases`, under 0.6 and 0.3), C.T.H.U.L.H.U.: per late phase
# (below, name, colour map, rim or None), from his own sheets each (never one phase drawn from the other), written to
# figures.json `phases` (the game picks the lowest share at or over the hit points, figures.gd) and `phase` (the last).
# Filled in below his maps (PHASES_CTH).
PHASES = {}
# C.T.H.U.L.H.U. (floor 8): 1, the helpdesk chat, his own violet suit, white bubbles and blue-grey cloud wings; 2, the tide of
# the feed (under 0.6): the suit the deep blue of the sea, step for step (its lit step a muted blue-grey, a bright blue
# read as a toy), the cloud wings a dark storm; 3, the stars are right
# (under 0.3): the suit a bright violet, the cloud wings a starry night blue with lilac lights, the bubbles' shade lilac
# (their white stays: an all-violet head and suit merged into one shape), every lit edge of what changed a light violet
# that glows (PHASE_RIM's rule), so he lights up in the last phase. The cyan eyes and the ink never change.
PHASES_CTH = [
    (0.6, "tide", {"#24163F": "#18305C", "#483B58": "#2458A6", "#75617F": "#3B6379", "#3F2578": "#18305C",
                   "#85A2AB": "#56607A", "#5F828D": "#3A3F4E", "#3B6379": "#2B3140", "#A8D8FF": "#85A2AB"}, None),
    (0.3, "stars", {"#483B58": "#3F2578", "#75617F": "#6B3FD8", "#85A2AB": "#2458A6", "#5F828D": "#18305C", "#3B6379": "#18305C",
                    "#A8D8FF": "#B14DFF", "#56607A": "#2458A6", "#99AFBA": "#D9B0FF", "#6A7182": "#483B58", "#828C91": "#75617F"},
     {"light": "#D9B0FF", "glow": "#6B3FD8"}),
]
PHASES["boss-cthulhu"] = PHASES_CTH


def _hex(c) -> str:
    return "#%02X%02X%02X" % tuple(int(v) for v in c[:3])


def _bulk(m: np.ndarray, grow: int) -> np.ndarray:
    """The pixels of mask `m` that survive an opening by a 3 x 3 square, grown back `grow` pixels (4-connected) inside `m`."""
    def sh(x, dy, dx):
        r = np.zeros_like(x)
        H, W = x.shape
        r[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = x[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
        return r
    sq = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    ero = np.ones_like(m)
    for dy, dx in sq:
        ero &= sh(m, dy, dx)
    core = np.zeros_like(m)
    for dy, dx in sq:
        core |= sh(ero, dy, dx)
    core &= m
    for _ in range(grow):
        core = (core | sh(core, 1, 0) | sh(core, -1, 0) | sh(core, 0, 1) | sh(core, 0, -1)) & m
    return core


def _remap(path: pathlib.Path, out: pathlib.Path, cmap: dict, above=None, thin=None, head=None) -> None:
    """`above`: (cell height, foot row, pixels): only the rows of each cell higher than that over its foot point.
    `thin` (grow, mask): only the bulk of the mapped colours (`_bulk`), never a thin prop drawn in them, and all of them
    where the mask is set (PHASE_THIN's `below`). `head` (cell width, cell height, rows): PHASE_HEAD."""
    a = np.array(Image.open(path).convert("RGBA"))
    keys = {tuple(int(k[i:i + 2], 16) for i in (1, 3, 5)): tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in cmap.items()}
    rgb = a[..., :3]
    solid = a[..., 3] > 0
    if head is not None:
        from scipy import ndimage as ndi
        hw, hh, hrows = head
        mapped = np.zeros_like(solid)
        for src in keys:
            mapped |= solid & np.all(rgb == src, axis=-1)
        for y0 in range(0, a.shape[0] - hh + 1, hh):
            for x0 in range(0, a.shape[1] - hw + 1, hw):
                drawn = np.where(a[y0:y0 + hh, x0:x0 + hw, 3].any(1))[0]
                if not len(drawn):
                    continue
                lab, n = ndi.label(mapped[y0:y0 + hh, x0:x0 + hw], structure=np.ones((3, 3), bool))
                for j, sl in enumerate(ndi.find_objects(lab), 1):
                    if sl is not None and sl[0].stop - 1 < drawn[0] + hrows:
                        solid[y0:y0 + hh, x0:x0 + hw][lab == j] = False
    if above is not None:
        ch, fy, px = above
        solid = solid & ((np.arange(a.shape[0]) % ch) < fy - px)[:, None]
    if thin is not None:
        grow, low = thin
        mapped = np.zeros_like(solid)
        for src in keys:
            mapped |= solid & np.all(rgb == src, axis=-1)
        solid = solid & (_bulk(mapped, int(grow)) | low)
    res = rgb.copy()
    for src, dst in keys.items():
        m = solid & np.all(rgb == src, axis=-1)
        res[m] = dst
    a[..., :3] = res
    Image.fromarray(a, "RGBA").save(out, optimize=True)


def _rim(base: pathlib.Path, out: pathlib.Path, spec: dict, glow) -> str:
    """PHASE_RIM on a phase sheet `out` made from `base`; writes and returns the phase's glow sheet (relative path)."""
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    a = np.array(Image.open(base).convert("RGBA"))
    b = np.array(Image.open(out).convert("RGBA"))
    solid = b[..., 3] > 0
    mapped = solid & np.any(a[..., :3] != b[..., :3], axis=-1)
    dark = ~solid | np.all(b[..., :3] == hx("#14121C"), axis=-1)
    up = np.ones_like(dark)
    up[1:] = dark[:-1]
    left = np.ones_like(dark)
    left[:, 1:] = dark[:, :-1]
    edge = mapped & (up | left)
    b[edge, :3] = hx(spec["light"])
    Image.fromarray(b, "RGBA").save(out, optimize=True)
    g = np.array(Image.open(OUT / glow).convert("RGBA")) if glow and (OUT / glow).exists() else np.zeros_like(b)
    g[edge, :3] = hx(spec["glow"])
    g[edge, 3] = 255
    rel = str(out.relative_to(OUT)).replace(".png", "-glow.png")
    Image.fromarray(g, "RGBA").save(OUT / rel, optimize=True)
    return rel


def _head_patch(cell: np.ndarray, height: int):
    """The head of a drawing: its top rows (0.29 of the standing height), cut to what is drawn there."""
    m = cell[..., 3] > 0
    ys = np.where(m.any(1))[0]
    if len(ys) == 0:
        return None
    y0, hh = int(ys[0]), max(8, int(round(0.29 * height)))
    rows = cell[y0:y0 + hh - 2]
    xs = np.where((rows[..., 3] > 0).any(0))[0]
    return rows[:, xs[0]:xs[-1] + 1], hh


def _match(cell: np.ndarray, p: np.ndarray):
    ph, pw = p.shape[:2]
    pm = p[..., 3] > 0
    n = max(1, int(pm.sum()))
    H, W = cell.shape[:2]
    best = (-1.0, 0, 0)
    same = None
    for y in range(0, H - ph + 1):
        for x in range(0, W - pw + 1):
            c = cell[y:y + ph, x:x + pw]
            sc = float((np.all(c[..., :3] == p[..., :3], -1) & pm & (c[..., 3] > 0)).sum()) / n
            if sc > best[0]:
                best = (sc, y, x)
    return best


def tendrils(path: pathlib.Path, out: pathlib.Path, meta: dict, skip_cols=(), tent=True) -> None:
    """Stage 2's drawn additions on one sheet (same layout): see the module's doc."""
    a = np.array(Image.open(path).convert("RGBA"))
    cw, ch = meta["cell"]
    rows = a.shape[0] // ch
    cols = a.shape[1] // cw
    height = int(meta.get("height", 50))
    small = meta.get("class") == "small"
    facings = meta.get("facings", ["s", "d", "u"])
    for r in range(rows):
        fc = facings[r] if r < len(facings) else "d"
        cells = [a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw].copy() for c in range(cols)]
        refs = []
        for rc in (0, 8):
            if rc < cols:
                hp = _head_patch(cells[rc], height)
                # (a reference is a head: never wider than a head, or a raised hand was taken for one)
                if hp is not None and hp[0].shape[1] <= 22:
                    refs.append(hp)
        for c in range(cols):
            if c in skip_cols:
                continue
            cell = cells[c]
            m = cell[..., 3] > 0
            if not m.any():
                continue
            if small:
                # (a thing: from its sides a third of the way down, out and up; the rows above may be its own feelers)
                ys = np.where(m.any(1))[0]
                h_ = int(ys[-1] - ys[0] + 1)
                row = int(ys[0]) + max(3, h_ // 3)
                xs = np.where(m[row])[0]
                left, right = int(xs[0]) - 1, int(xs[-1]) + 1
                roots = [[(left, row, SMALL_UP, -1)], [(right, row, SMALL_UP, 1)]]
            else:
                best = (-1.0, 0, 0, None)
                for p, hh in refs:
                    sc, y, x = _match(cell, p)
                    if sc > best[0]:
                        best = (sc, y, x, (p, hh))
                if best[0] < 0.25:
                    # (no head like the reference's: the drawing's own top, cut to a head's width round its top pixel)
                    p, hh = best[3] if best[3] is not None else _head_patch(cell, height)
                    ys = np.where(m.any(1))[0]
                    xt = int(np.where(m[ys[0]])[0].mean())
                    band = m[ys[0]:ys[0] + hh - 2, max(0, xt - 8):xt + 9]
                    xs = np.where(band.any(0))[0] + max(0, xt - 8)
                    y, x = int(ys[0]), int(xs[0])
                    p = p[:, :int(xs[-1] - xs[0] + 1)] if p.shape[1] > xs[-1] - xs[0] + 1 else np.zeros((p.shape[0], int(xs[-1] - xs[0] + 1), 4), np.uint8)
                else:
                    p, hh = best[3]
                    y, x = best[1], best[2]
                hx0, hx1, chin = x, x + p.shape[1] - 1, y + hh - 1
                mid = (hx0 + hx1) // 2

                def edge(row, sgn):
                    """The first empty pixel outside the figure's outline on that row, on that side of the head's middle,
                    kept near the head's edge (an arm out wide does not carry the root away)."""
                    row = min(max(row, 0), ch - 1)
                    lim = hx0 - 6 if sgn < 0 else hx1 + 6
                    xs_ = range(mid, max(lim, 0) - 1, -1) if sgn < 0 else range(mid, min(lim, cw - 1) + 1)
                    last = None
                    for xx in xs_:
                        if m[row, xx]:
                            last = xx
                    if last is None:
                        return hx0 - 1 if sgn < 0 else hx1 + 1
                    return last + sgn
                if fc in ("d", "u"):
                    roots = [[(edge(chin + 5 + d, sg), chin + 5 + d, UP, sg) for d in DROPS] for sg in (-1, 1)]
                else:
                    # facing right: from the back of the neck and the back shoulder, up and back, behind the figure
                    roots = [[(edge(chin + 2 + d, -1), chin + 2 + d, UP, -1) for d in DROPS], [(edge(chin + 7 + d, -1), chin + 7 + d, SHORT, -1) for d in DROPS]]
            # (stage 2: the violet tentacles at the collar turn the possession's cyan, in the upper part of the drawing)
            ys_ = np.where(m.any(1))[0]
            top_rows = slice(int(ys_[0]), int(ys_[0]) + int(0.45 * height))
            for k_, v_ in (SEA_TENT.items() if tent else ()):
                kk = tuple(int(k_[i:i + 2], 16) for i in (1, 3, 5))
                vv = tuple(int(v_[i:i + 2], 16) for i in (1, 3, 5))
                part = cell[top_rows]
                mm = (part[..., 3] > 0) & np.all(part[..., :3] == kk, axis=-1)
                part[..., :3][mm] = vv
            sway = (0, 1, 0, -1)[c % 4]
            body = m.copy()
            new = np.zeros(m.shape, bool)

            def shown(root):
                rx, ry, shape, sgn = root
                n = len(shape)
                ok = 0
                for k, (dx, dy) in enumerate(shape):
                    px, py = rx + sgn * (dx + (sway if k >= n // 2 else 0)), ry + dy
                    ok += 0 <= px < cw and 0 <= py < ch and not body[py, px]
                return ok / n
            # (a raised arm in front of a tendril may hide most of it: the root a little lower on the same edge, the
            # first that leaves SHOW of it in sight, else the one that shows most)
            picked = []
            for cands in roots:
                vis = [shown(rt) for rt in cands]
                good = [k for k, v in enumerate(vis) if v >= SHOW]
                picked.append(cands[good[0] if good else int(np.argmax(vis))])
            for rx, ry, shape, sgn in picked:
                n = len(shape)
                for k, (dx, dy) in enumerate(shape):
                    sx = sway if k >= n // 2 else 0
                    px, py = rx + sgn * (dx + sx), ry + dy
                    # (behind the figure, always: never over any of its pixels. f5 gate round 2: drawn over clothes and
                    # the outline, a tendril lay across a raised invoice, a raised sleeve and a hand; a raised arm or prop
                    # is in front of the tendril, which shows again beyond it)
                    if 0 <= px < cw and 0 <= py < ch and not body[py, px]:
                        cell[py, px, :3] = T_TIP if k == n - 1 else T_CORE
                        cell[py, px, 3] = 255
                        new[py, px] = True
                    # (the lower part two pixels thick: a darker cyan on its outer side)
                    qx = px + sgn
                    if k < (2 * n) // 3 and 0 <= qx < cw and 0 <= py < ch and not body[py, qx] and not new[py, qx]:
                        cell[py, qx, :3] = T_SHADE
                        cell[py, qx, 3] = 255
                        new[py, qx] = True
            # an ink outline round the tendrils, on empty pixels only
            for py, px in zip(*np.where(new)):
                for qy, qx in ((py - 1, px), (py + 1, px), (py, px - 1), (py, px + 1)):
                    if 0 <= qy < ch and 0 <= qx < cw and cell[qy, qx, 3] == 0:
                        cell[qy, qx, :3] = INKC
                        cell[qy, qx, 3] = 255
            a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = cell
    Image.fromarray(a, "RGBA").save(out, optimize=True)


def _hair_keep(rgb: np.ndarray, solid: np.ndarray, hair) -> np.ndarray:
    """The pixels of a figure's hair colours joined to its hair's main colour (SEA_FIG "hair"): left as they are. Only a
    head of hair counts (a patch of the main colour of at least `big` pixels): a hand or a lip shaded in it is skin."""
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    main, cols = hair
    big = 12
    main_m = solid & np.all(rgb == hx(main), axis=-1)
    seed = np.zeros(main_m.shape, bool)
    seen = np.zeros(main_m.shape, bool)
    H, W = main_m.shape
    for y0, x0 in zip(*np.where(main_m)):
        if seen[y0, x0]:
            continue
        comp, stack = [], [(y0, x0)]
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < H and 0 <= xx < W and main_m[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        if len(comp) >= big:
            for y, x in comp:
                seed[y, x] = True
    allowed = main_m.copy()
    for c in cols:
        allowed |= solid & np.all(rgb == hx(c), axis=-1)
    keep = seed.copy()
    while True:
        grown = keep.copy()
        grown[1:] |= keep[:-1]
        grown[:-1] |= keep[1:]
        grown[:, 1:] |= keep[:, :-1]
        grown[:, :-1] |= keep[:, 1:]
        grown &= allowed
        if (grown == keep).all():
            return keep
        keep = grown


HAIR_DEPTH = 0.3


def _hair_top(rgb: np.ndarray, solid: np.ndarray, cols, cell, height: int) -> np.ndarray:
    """POSSESS "hair_top": per drawing (cells of `cell` = [w, h]), the patches (4-connected) of the colours `cols` that
    have a pixel in the drawing's top three rows, cut to its top HAIR_DEPTH * height rows: a head of hair drawn in
    skin-ramp browns, never a face or a hand below it."""
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    m = np.zeros(solid.shape, bool)
    for c in cols:
        m |= solid & np.all(rgb == hx(c), axis=-1)
    keep = np.zeros(solid.shape, bool)
    cw, ch = cell
    depth = int(round(HAIR_DEPTH * height))
    for r0 in range(0, solid.shape[0] - ch + 1, ch):
        for c0 in range(0, solid.shape[1] - cw + 1, cw):
            sv = solid[r0:r0 + ch, c0:c0 + cw]
            ys = np.where(sv.any(1))[0]
            if len(ys) == 0:
                continue
            top = int(ys[0])
            mv = m[r0:r0 + ch, c0:c0 + cw].copy()
            mv[top + depth:] = False
            seed = np.zeros_like(mv)
            seed[top:top + 3] = mv[top:top + 3]
            while True:
                g = seed.copy()
                g[1:] |= seed[:-1]
                g[:-1] |= seed[1:]
                g[:, 1:] |= seed[:, :-1]
                g[:, :-1] |= seed[:, 1:]
                g &= mv
                if (g == seed).all():
                    break
                seed = g
            keep[r0:r0 + ch, c0:c0 + cw] = seed
    return keep


def _remap_grown(path: pathlib.Path, out: pathlib.Path, cmap: dict, grow: dict, most: int = 16, hair=None, top=None, specks=None) -> None:
    """`_remap`, then every small patch (at most `most` pixels, 4-connected) of the `grow` colours that touches what was
    remapped: the tan specks a face or a fist was snapped to, never a shirt or a vest in the same tones (large patches).
    `hair` (SEA_FIG): the hair's own pixels are left as they were. `specks`: more passes [(map, most)], each after the
    one before (what it remapped counts as remapped): the browns of a beard on the fingers, only in specks that small."""
    a = np.array(Image.open(path).convert("RGBA"))
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    rgb = a[..., :3].copy()
    solid = a[..., 3] > 0
    keep = _hair_keep(rgb, solid, hair) if hair else np.zeros(solid.shape, bool)
    if top is not None:
        keep |= _hair_top(rgb, solid, *top)
    solid = solid & ~keep
    done = np.zeros(solid.shape, bool)
    for k, v in cmap.items():
        m = solid & np.all(rgb == hx(k), axis=-1)
        a[..., :3][m] = hx(v)
        done |= m
    for gmap, gmost in ((grow, most),) + (tuple(specks) if specks else ()):
        # (the first pass reads the colours as they were before the map, every later pass as the one before left them)
        warm = np.zeros(solid.shape, bool)
        for k in gmap:
            warm |= solid & np.all(rgb == hx(k), axis=-1)
        seen = np.zeros_like(warm)
        H, W = warm.shape
        got = np.zeros_like(warm)
        for y0, x0 in zip(*np.where(warm)):
            if seen[y0, x0]:
                continue
            comp, stack, touch = [], [(y0, x0)], False
            seen[y0, x0] = True
            while stack:
                y, x = stack.pop()
                comp.append((y, x))
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < H and 0 <= xx < W:
                        if done[yy, xx]:
                            touch = True
                        if warm[yy, xx] and not seen[yy, xx]:
                            seen[yy, xx] = True
                            stack.append((yy, xx))
            if touch and len(comp) <= gmost:
                for y, x in comp:
                    a[y, x, :3] = hx(gmap["#%02X%02X%02X" % tuple(int(v) for v in rgb[y, x])])
                    got[y, x] = True
        done |= got
        rgb = a[..., :3].copy()
    Image.fromarray(a, "RGBA").save(out, optimize=True)


def _grey_map(paths: list) -> dict:
    """Every saturated colour of these sheets to the palette grey of its lightness (a rainbow goes
    to a run of greys; skin, ink and what glows keep theirs)."""
    pal = json.loads((HERE.parent / "palette.json").read_text())["colors"][:96]
    greys = [c for c in pal if max(int(c[i:i + 2], 16) for i in (1, 3, 5)) - min(int(c[i:i + 2], 16) for i in (1, 3, 5)) < 18]
    glv = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in greys], float)
    keep = set(SICK) | set(SICK.values()) | {"#14121C", "#2DE2C4", "#A8F0FF", "#00E5FF", "#12A5B0", "#6B3FD8", "#3F2578", "#24163F", "#B14DFF"}
    out = {}
    for p in paths:
        a = np.array(Image.open(p).convert("RGBA"))
        cols = {tuple(c) for c in a[a[..., 3] > 0][:, :3]}
        for c in cols:
            h = _hex(c)
            if h in keep or max(c) - min(c) < 40:
                continue
            lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
            out[h] = greys[int(np.abs(glv @ np.array([0.3, 0.59, 0.11]) - lum).argmin())]
    return out


def stage_one_ids() -> list:
    """Colleagues (no bosses: their only variant is stage 3) with a stage-1 sprite in the game."""
    data = json.loads(ENEMIES.read_text())
    return [e["id"].replace("_", "-") for e in data["enemies"] if not e.get("boss") and "1" in e.get("variants", {})]


def stage_two_ids() -> list:
    data = json.loads(ENEMIES.read_text())
    return [e["id"].replace("_", "-") for e in data["enemies"] if not e.get("boss") and "2" in e.get("variants", {})]


def phase_below(fid: str) -> float:
    data = json.loads(ENEMIES.read_text())
    for e in data["enemies"]:
        if e["id"].replace("_", "-") == fid:
            return float(e.get("phase_sprite", {}).get("below", 0.5))
    return 0.5


def apply(ids=None) -> None:
    path = OUT / "figures.json"
    data = json.loads(path.read_text())
    figs = data["figures"]
    want = set(stage_one_ids())
    want2 = set(stage_two_ids())
    for fid, m in figs.items():
        if ids and fid not in ids:
            continue
        m.pop("skins", None)
        m.pop("variants", None)
        m.pop("phase", None)
        m.pop("phases", None)
        skins = {}
        sheets = [("sheet", m["sheet"], m.get("glow"))] + [(k, mv["sheet"], mv.get("glow")) for k, mv in m.get("moves", {}).items()]
        if fid in POSSESS:
            pz = POSSESS[fid]
            cells = {m["sheet"]: m["cell"]}
            cells.update({mv["sheet"]: mv["cell"] for mv in m.get("moves", {}).values()})
            for rel in sorted({rel for _, rel, _ in sheets}):
                top = (pz["hair_top"], cells[rel], int(m.get("height", 50))) if "hair_top" in pz else None
                _remap_grown(OUT / rel, OUT / rel, pz["map"], pz.get("grow", {}), int(pz.get("most", 16)), hair=pz.get("hair"), top=top,
                             specks=[(pz["specks"], int(pz.get("specks_most", 8)))] if "specks" in pz else None)
        if fid in want and m.get("class") != "hero":
            sk = {}
            for key, rel, glow in sheets:
                new = rel.replace(".png", "-c1.png")
                _remap(OUT / rel, OUT / new, SICK)
                ent = {"sheet": new}
                if glow:
                    ent["glow"] = glow
                if key == "sheet":
                    sk.update(ent)
                else:
                    sk.setdefault("moves", {})[key] = ent
            skins["c1"] = sk
            m["variants"] = {"1": "c1"}
        if fid in want2 and m.get("class") != "hero":
            sk = {}
            for key, rel, glow in sheets:
                new = rel.replace(".png", "-c2.png")
                fig = SEA_FIG.get(fid, {})
                _remap_grown(OUT / rel, OUT / new, SEA, dict(SEA_GROW, **fig.get("grow", {})), hair=fig.get("hair"))
                lay = m if key == "sheet" else dict(m["moves"][key], height=m.get("height", 50), facings=m.get("facings"), **{"class": m.get("class")})
                tendrils(OUT / new, OUT / new, lay, FREED_COLS if key == "sheet" else (), fid not in SEA_TENT_SKIP)
                ent = {"sheet": new}
                if glow:
                    ent["glow"] = glow
                if key == "sheet":
                    sk.update(ent)
                else:
                    sk.setdefault("moves", {})[key] = ent
            skins["c2"] = sk
            m.setdefault("variants", {})["2"] = "c2"
        if fid in PHASE:
            name, cmap = PHASE[fid][:2]
            below = phase_below(fid)
            cmap = dict(cmap or _grey_map([OUT / rel for _, rel, _ in sheets]))
            # (a third entry: colours mapped on top of that, what else changes in the phase)
            cmap.update(PHASE[fid][2] if len(PHASE[fid]) > 2 else {})
            if fid in PHASE_SICK:
                cmap.update({k: v for k, v in SICK.items() if k not in cmap})
            sk = {}
            for key, rel, glow in sheets:
                new = rel.replace(".png", f"-{name}.png")
                lay = m if key == "sheet" else m["moves"][key]
                above = (lay["cell"][1], lay["foot"][1], int(round(PHASE_ABOVE[fid] * m.get("height", 50)))) if fid in PHASE_ABOVE else None
                thin = None
                if fid in PHASE_THIN:
                    pt = PHASE_THIN[fid]
                    shp = Image.open(OUT / rel).size
                    ch_, fy_ = lay["cell"][1], lay["foot"][1]
                    low = ((np.arange(shp[1]) % ch_) >= fy_ - int(round(pt["below"] * m.get("height", 50))))[:, None] & np.ones((1, shp[0]), bool)
                    thin = (pt["grow"], low)
                head = (lay["cell"][0], lay["cell"][1], PHASE_HEAD[fid]) if fid in PHASE_HEAD else None
                _remap(OUT / rel, OUT / new, cmap, above, thin, head)
                ent = {"sheet": new}
                if fid in PHASE_RIM:
                    glow = _rim(OUT / rel, OUT / new, PHASE_RIM[fid], glow)
                if glow:
                    ent["glow"] = glow
                if key == "sheet":
                    sk.update(ent)
                else:
                    sk.setdefault("moves", {})[key] = ent
            skins[name] = sk
            m["phase"] = {"below": below, "skin": name}
        if fid in PHASES:
            plist = []
            for below, name, cmap, rim in PHASES[fid]:
                sk = {}
                for key, rel, glow in sheets:
                    new = rel.replace(".png", f"-{name}.png")
                    _remap(OUT / rel, OUT / new, cmap)
                    ent = {"sheet": new}
                    if rim:
                        glow = _rim(OUT / rel, OUT / new, rim, glow)
                    if glow:
                        ent["glow"] = glow
                    if key == "sheet":
                        sk.update(ent)
                    else:
                        sk.setdefault("moves", {})[key] = ent
                skins[name] = sk
                plist.append({"below": below, "skin": name})
            m["phases"] = plist
            m["phase"] = dict(min(plist, key=lambda p: p["below"]))
        if skins:
            m["skins"] = skins
        print(fid, ", ".join(skins) or "-")
    path.write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    apply([a for a in sys.argv[1:] if not a.startswith("-")] or None)
