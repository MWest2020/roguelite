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
- `c3`, corruption stage 3 ("eldritch", floors 9-16; phase 4): the skin a deep violet (ABYSS on SEA's steps), extra
  eyes on the skin at fixed points from each drawing's own eyes, stage 2's cyan tendrils longer and a violet pair from
  the waist (`abyss()`), behind the figure only. Every colleague with a stage-3 sprite and every boss with one that meets
  the player on a stage-3 floor; `variants` "3": "c3"; a boss's late phase is drawn on it too (`<name>-c3`, `phase.stage`).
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

# Stage 3 ("eldritch", floors 9-16; phase 4): further gone than stage 2. The skin goes from stage 2's drowned
# grey-teal to the deep violet of what possesses it (the game's own -c3 sprites: an indigo face full of cyan eyes),
# step for step from SEA's steps (ABYSS: SEA's colour -> stage 3's; the paper white of eyes and teeth is not a key);
# extra eyes and more, longer tendrils are drawn by rule (`abyss()`).
ABYSS = {"#99AFBA": "#75617F", "#85A2AB": "#6B3FD8", "#5F828D": "#483B58", "#315E70": "#3F2578", "#2D4A54": "#24163F",
         "#213845": "#24163F"}
# Per figure, as SEA_FIG (whose entries hold here too): "hair" keeps a head of hair drawn in skin-ramp browns; "pale": skin
# colours that are also what it holds or wears (Ambition's papers and box, her camisole), remapped only in small patches
# touching the new skin (a highlight on a cheek), as the grow map; "nogrow": colours left out of the grow map
ABYSS_FIG = {
    "boss-ambitie": {"hair": ("#86523A", ["#7A4A3A", "#5C3626", "#72301A", "#A64C27", "#B8765A", "#AE7450", "#6F4B32", "#3A2218"]),
                     "pale": ["#FFE4C8", "#F6C8A0"], "nogrow": ["#C8B48E", "#E0CBA3"]},
}
# (a machine: its casing is drawn in the skin ramp's tones, which stay; it gets the eyes and tendrils only)
ABYSS_NOSKIN = {"boss-printer"}
# Stage 3's tendrils: the shoulders' cyan pair (stage 2's, longer: up past the crown, the tip hooked out), a second, violet
# pair from the waist (front, back) or the back of the hip (side) that hangs out and down in an S towards the floor, and
# the small things' feelers longer with a violet pair from their lower sides. Behind the figure only, as stage 2's.
UP3 = UP + [(6, -11), (7, -12), (7, -13), (6, -14)]
SHORT3 = SHORT + [(2, -6), (2, -7), (3, -8), (4, -8)]
LOW3 = [(0, 0), (1, 0), (2, 1), (3, 1), (4, 2), (4, 3), (4, 4), (5, 5), (5, 6), (5, 7), (4, 8), (4, 9), (5, 10), (6, 10)]
SMALL_UP3 = SMALL_UP + [(5, -6), (5, -7)]
SMALL_LOW3 = [(0, 0), (1, 0), (2, 1), (2, 2), (3, 3), (4, 3), (5, 4)]
V_CORE, V_SHADE, V_TIP = (0x6B, 0x3F, 0xD8), (0x3F, 0x25, 0x78), (0xB1, 0x4D, 0xFF)
# The possessed eyes as the build drew them (white, the shots' cyan-white in the glow only, the eye cyans): a patch of these
# with a white and a cyan pixel, in the head, is an eye. An extra eye is two by two: a white glint, cyan, and a darker cyan.
EYE_COLS = ["#FFFFFF", "#F4F1E8", "#A8F0FF", "#2DE2C4", "#00E5FF", "#12A5B0"]
EYE3 = [((0, 0), (0xF4, 0xF1, 0xE8)), ((1, 0), (0x00, 0xE5, 0xFF)), ((0, 1), (0x00, 0xE5, 0xFF)), ((1, 1), (0x12, 0xA5, 0xB0))]
EYE_GLOW = (0x2D, 0xE2, 0xC4)
# (a possessed boss's own sheets are stage 2 already, in place: which pixels are his skin is kept when the build remaps
# them, one mask per sheet, white where POSSESS changed a pixel to a skin tone; stage 3 maps only those)
MASKS = HERE / "possess"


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


def _head_refs(sheet: np.ndarray, r: int, cw: int, ch: int, height: int) -> list:
    """The reference heads of a row (its walk's first drawing and its ready stance), as `tendrils()` takes them."""
    refs = []
    for rc in (0, 8):
        if (rc + 1) * cw <= sheet.shape[1]:
            hp = _head_patch(sheet[r * ch:(r + 1) * ch, rc * cw:(rc + 1) * cw], height)
            if hp is not None and hp[0].shape[1] <= 22:
                refs.append(hp)
    return refs


def _head_box(cell: np.ndarray, refs: list, height: int):
    """Where a drawing's head is (`tendrils()`'s rule): (left, right, top, chin, score)."""
    m = cell[..., 3] > 0
    best = (-1.0, 0, 0, None)
    for p, hh in refs:
        sc, y, x = _match(cell, p)
        if sc > best[0]:
            best = (sc, y, x, (p, hh))
    if best[0] < 0.25:
        p, hh = best[3] if best[3] is not None else _head_patch(cell, height)
        ys = np.where(m.any(1))[0]
        xt = int(np.where(m[ys[0]])[0].mean())
        band = m[ys[0]:ys[0] + hh - 2, max(0, xt - 8):xt + 9]
        xs = np.where(band.any(0))[0] + max(0, xt - 8)
        return int(xs[0]), int(xs[-1]), int(ys[0]), int(ys[0]) + hh - 1, best[0]
    p, hh = best[3]
    return best[2], best[2] + p.shape[1] - 1, best[1], best[1] + hh - 1, best[0]


def _eyes(cell: np.ndarray, box) -> list:
    """The possessed eyes in a drawing's head: patches (8-connected) of EYE_COLS with a white and a cyan pixel; boxes
    (x0, y0, x1, y1), the largest first."""
    from scipy import ndimage as ndi
    hx0, hx1, top, chin = box[:4]
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    rgb, solid = cell[..., :3], cell[..., 3] > 0
    is_ = lambda cols: np.any([np.all(rgb == hx(c), -1) for c in cols], axis=0) & solid
    eye = is_(EYE_COLS)
    white, cyan = is_(["#FFFFFF", "#F4F1E8", "#A8F0FF"]), is_(["#00E5FF", "#2DE2C4", "#12A5B0"])
    win = np.zeros_like(eye)
    win[max(top, 0):chin + 4, max(hx0, 0):hx1 + 1] = True
    lab, n = ndi.label(eye & win, structure=np.ones((3, 3), bool))
    out = []
    for j, sl in enumerate(ndi.find_objects(lab), 1):
        part = lab[sl] == j
        size = int(part.sum())
        if 2 <= size <= 14 and (white[sl] & part).any() and (cyan[sl] & part).any():
            out.append((size, (sl[1].start, sl[0].start, sl[1].stop - 1, sl[0].stop - 1)))
    return [b for _, b in sorted(out, key=lambda t: -t[0])]


def _grown(shape: list, k: float) -> list:
    """A tendril's path `k` times as long, each step between two of its points filled in (8-connected, as drawn)."""
    if k <= 1.0:
        return list(shape)
    pts = [(int(round(dx * k)), int(round(dy * k))) for dx, dy in shape]
    out = [pts[0]]
    for x1, y1 in pts[1:]:
        x0, y0 = out[-1]
        while (x0, y0) != (x1, y1):
            x0 += (x1 > x0) - (x1 < x0)
            y0 += (y1 > y0) - (y1 < y0)
            out.append((x0, y0))
    return out


def abyss(path: pathlib.Path, out: pathlib.Path, meta: dict, skin: np.ndarray, ref: np.ndarray, glow_in, glow_out: pathlib.Path,
          skip_cols=(), tent=True) -> None:
    """Stage 3's drawn additions on one sheet that already has stage 3's skin (see the module's doc). `skin`: where that
    sheet's skin is (the pixels the skin's map changed); `ref`: the figure's main sheet (its heads are the references, a
    moves sheet's cells too); `glow_in`, `glow_out`: the glow sheet the extra eyes are added to."""
    a = np.array(Image.open(path).convert("RGBA"))
    g = np.array(Image.open(glow_in).convert("RGBA")) if glow_in is not None else np.zeros_like(a)
    cw, ch = meta["cell"]
    rcw, rch = meta.get("ref_cell", meta["cell"])
    rows, cols = a.shape[0] // ch, a.shape[1] // cw
    height = int(meta.get("height", 50))
    small = meta.get("class") == "small"
    facings = meta.get("facings", ["s", "d", "u"])
    for r in range(rows):
        fc = facings[r] if r < len(facings) else "d"
        refs = _head_refs(ref, r, rcw, rch, height)
        for c in range(cols):
            if c in skip_cols:
                continue
            cell = a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw].copy()
            gl = g[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw].copy()
            sk = skin[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            m = cell[..., 3] > 0
            if not m.any():
                continue
            ys_ = np.where(m.any(1))[0]
            if small:
                h_ = int(ys_[-1] - ys_[0] + 1)
                row = int(ys_[0]) + max(3, h_ // 3)
                low = int(ys_[0]) + max(5, (2 * h_) // 3)
                xs = np.where(m[row])[0]
                xl = np.where(m[low])[0]
                roots = [([(int(xs[0]) - 1, row, SMALL_UP3, -1)], 0), ([(int(xs[-1]) + 1, row, SMALL_UP3, 1)], 0),
                         ([(int(xl[0]) - 1, low, SMALL_LOW3, -1)], 1), ([(int(xl[-1]) + 1, low, SMALL_LOW3, 1)], 1)]
            else:
                box = _head_box(cell, refs, height)
                hx0, hx1, top, chin = box[:4]
                mid = (hx0 + hx1) // 2
                # extra eyes (front and side; from behind the head has none), at fixed points from the drawing's own
                # eyes, only on its skin and clear of another eye, so a hand, a prop or the hair is never drawn over
                eyes = _eyes(cell, box) if fc in ("d", "s") else []
                # (each spot a short list: the first that lies wholly on the skin, clear of the brows and the other eyes)
                spots = []
                if fc == "d" and len(eyes) >= 2:
                    L, R = sorted(eyes[:2])
                    for e, dx in ((L, -1), (R, 0)):
                        spots.append([((e[0] + e[2]) // 2 + dx, e[1] - k) for k in (4, 5, 3)])
                    spots.append([(L[0] - 2, L[3] + k) for k in (1, 2)])
                    spots.append([(R[2] + 1, R[3] + k) for k in (1, 2)])
                elif fc == "s" and eyes:
                    e = eyes[0]
                    spots.append([((e[0] + e[2]) // 2 - 1, e[1] - k) for k in (4, 5, 3)])
                    spots.append([(e[0] - k, e[3] + 1) for k in (4, 3, 5)])
                taken = m & np.any([np.all(cell[..., :3] == tuple(int(cc[i:i + 2], 16) for i in (1, 3, 5)), -1) for cc in EYE_COLS], axis=0)
                for alts in spots:
                    for x0, y0 in alts:
                        pts = [(x0 + dx, y0 + dy) for (dx, dy), _ in EYE3]
                        ring = [(x0 + dx, y0 + dy) for dx in range(-1, 3) for dy in range(-1, 3)]
                        if all(0 <= x < cw and 0 <= y < ch and sk[y, x] for x, y in pts) and \
                                not any(0 <= x < cw and 0 <= y < ch and taken[y, x] for x, y in ring):
                            break
                    else:
                        continue
                    for (dx, dy), col in EYE3:
                        cell[y0 + dy, x0 + dx, :3] = col
                        taken[y0 + dy, x0 + dx] = True
                        if col == (0x00, 0xE5, 0xFF):
                            gl[y0 + dy, x0 + dx, :3] = EYE_GLOW
                            gl[y0 + dy, x0 + dx, 3] = 255

                def edge(row, sgn, wide=6):
                    row = min(max(row, 0), ch - 1)
                    lim = hx0 - wide if sgn < 0 else hx1 + wide
                    xs_ = range(mid, max(lim, 0) - 1, -1) if sgn < 0 else range(mid, min(lim, cw - 1) + 1)
                    last = None
                    for xx in xs_:
                        if m[row, xx]:
                            last = xx
                    if last is None:
                        return hx0 - 1 if sgn < 0 else hx1 + 1
                    return last + sgn
                waist = chin + max(8, int(round(0.27 * height)))
                # (a boss stands 68 px: its tendrils grow with it, the paths scaled and the steps between filled in)
                k_ = max(1.0, height / 50.0)
                up, short, low = _grown(UP3, k_), _grown(SHORT3, k_), _grown(LOW3, k_)
                s5, s2, s7 = (int(round(v * k_)) for v in (5, 2, 7))
                if fc in ("d", "u"):
                    roots = [([(edge(chin + s5 + d, sg), chin + s5 + d, up, sg) for d in DROPS], 0) for sg in (-1, 1)]
                    roots += [([(edge(waist + d, sg, 10), waist + d, low, sg) for d in DROPS], 1) for sg in (-1, 1)]
                else:
                    roots = [([(edge(chin + s2 + d, -1), chin + s2 + d, up, -1) for d in DROPS], 0),
                             ([(edge(chin + s7 + d, -1), chin + s7 + d, short, -1) for d in DROPS], 0),
                             ([(edge(waist + d, -1, 10), waist + d, low, -1) for d in DROPS], 1)]
            # (the violet tentacles the figure was drawn with turn the possession's cyan in the upper part, as stage 2;
            # never its skin, which is violet now)
            top_rows = np.zeros_like(m)
            top_rows[int(ys_[0]):int(ys_[0]) + int(0.45 * height)] = True
            for k_, v_ in (SEA_TENT.items() if tent else ()):
                kk = tuple(int(k_[i:i + 2], 16) for i in (1, 3, 5))
                mm = top_rows & m & ~sk & np.all(cell[..., :3] == kk, axis=-1)
                cell[..., :3][mm] = tuple(int(v_[i:i + 2], 16) for i in (1, 3, 5))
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
            for cands, kind in roots:
                vis = [shown(rt) for rt in cands]
                good = [k for k, v in enumerate(vis) if v >= SHOW]
                rx, ry, shape, sgn = cands[good[0] if good else int(np.argmax(vis))]
                core, shade, tip = (T_CORE, T_SHADE, T_TIP) if kind == 0 else (V_CORE, V_SHADE, V_TIP)
                n = len(shape)
                pix = {}
                for k, (dx, dy) in enumerate(shape):
                    sx = sway if k >= n // 2 else 0
                    px, py = rx + sgn * (dx + sx), ry + dy
                    if 0 <= px < cw and 0 <= py < ch and not body[py, px] and not new[py, px]:
                        pix[(py, px)] = tip if k == n - 1 else core
                    qx = px + sgn
                    if k < (2 * n) // 3 and 0 <= qx < cw and 0 <= py < ch and not body[py, qx] and not new[py, qx] and (py, qx) not in pix:
                        pix[(py, qx)] = shade
                # (only what hangs together with the figure: a piece of tendril that touches no pixel of it, beyond a
                # raised arm's reach or left behind by a lunge, would float in the air; it is not drawn)
                keep, todo = set(), [q for q in pix if any(0 <= q[0] + dy < ch and 0 <= q[1] + dx < cw and body[q[0] + dy, q[1] + dx]
                                                           for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
                while todo:
                    q = todo.pop()
                    if q in keep:
                        continue
                    keep.add(q)
                    todo += [(q[0] + dy, q[1] + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (q[0] + dy, q[1] + dx) in pix]
                for (py, px), col in pix.items():
                    if (py, px) in keep:
                        cell[py, px, :3] = col
                        cell[py, px, 3] = 255
                        new[py, px] = True
            for py, px in zip(*np.where(new)):
                for qy, qx in ((py - 1, px), (py + 1, px), (py, px - 1), (py, px + 1)):
                    if 0 <= qy < ch and 0 <= qx < cw and cell[qy, qx, 3] == 0:
                        cell[qy, qx, :3] = INKC
                        cell[qy, qx, 3] = 255
            a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = cell
            g[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = gl
    Image.fromarray(a, "RGBA").save(out, optimize=True)
    Image.fromarray(g, "RGBA").save(glow_out, optimize=True)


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


def stage_three_ids() -> list:
    """Colleagues with a stage-3 sprite in the game, and the bosses with one that meet the player on a floor of corruption
    stage 3 (floors.json: a floor's bosses or an elite group's types)."""
    data = json.loads(ENEMIES.read_text())
    floors = json.loads((ENEMIES.parent / "floors.json").read_text())["floors"]
    met = set()
    for f in floors:
        if int(f.get("corruption", 0)) >= 3:
            met.update(f.get("bosses", []))
            for gr in f.get("elite", {}).get("groups", []):
                met.update(gr.get("types", []))
    return [e["id"].replace("_", "-") for e in data["enemies"] if "3" in e.get("variants", {}) and (not e.get("boss") or e["id"] in met)]


def _possess_mask(rel: str, before: np.ndarray) -> None:
    """POSSESS on a sheet fresh from the build: the pixels it turned to a skin tone, kept as a mask (MASKS) for stage 3.
    A second run changes nothing, and leaves the mask as it is."""
    after = np.array(Image.open(OUT / rel).convert("RGBA"))
    tones = np.any([np.all(after[..., :3] == tuple(int(k[i:i + 2], 16) for i in (1, 3, 5)), -1) for k in ABYSS], axis=0)
    changed = (after[..., 3] > 0) & np.any(after[..., :3] != before[..., :3], axis=-1) & tones
    if changed.any():
        MASKS.mkdir(exist_ok=True)
        Image.fromarray((changed * 255).astype(np.uint8), "L").save(MASKS / pathlib.Path(rel).name, optimize=True)


def _possess_skin(rel: str, sheet: np.ndarray) -> np.ndarray:
    p = MASKS / pathlib.Path(rel).name
    if not p.exists():
        raise SystemExit(f"skins.py: no skin mask {p}: build the figure again (build.py) so POSSESS records it")
    mk = np.array(Image.open(p)) > 0
    if mk.shape != sheet.shape[:2]:
        raise SystemExit(f"skins.py: the skin mask {p} is not the sheet's size: build the figure again")
    return mk & (sheet[..., 3] > 0)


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
    want3 = set(stage_three_ids())
    for fid, m in figs.items():
        if ids and fid not in ids:
            continue
        m.pop("skins", None)
        m.pop("variants", None)
        m.pop("phase", None)
        skins = {}
        sheets = [("sheet", m["sheet"], m.get("glow"))] + [(k, mv["sheet"], mv.get("glow")) for k, mv in m.get("moves", {}).items()]
        if fid in POSSESS:
            pz = POSSESS[fid]
            cells = {m["sheet"]: m["cell"]}
            cells.update({mv["sheet"]: mv["cell"] for mv in m.get("moves", {}).values()})
            for rel in sorted({rel for _, rel, _ in sheets}):
                top = (pz["hair_top"], cells[rel], int(m.get("height", 50))) if "hair_top" in pz else None
                before = np.array(Image.open(OUT / rel).convert("RGBA"))
                _remap_grown(OUT / rel, OUT / rel, pz["map"], pz.get("grow", {}), int(pz.get("most", 16)), hair=pz.get("hair"), top=top,
                             specks=[(pz["specks"], int(pz.get("specks_most", 8)))] if "specks" in pz else None)
                _possess_mask(rel, before)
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
        if fid in want3 and m.get("class") != "hero":
            sk = {}
            main = None
            made = {}
            for key, rel, glow in sheets:
                new = rel.replace(".png", "-c3.png")
                if rel in made:
                    # (a boss's moves share one sheet: drawn once)
                    sk.setdefault("moves", {})[key] = dict(made[rel])
                    continue
                base = np.array(Image.open(OUT / rel).convert("RGBA"))
                if fid in POSSESS:
                    skin = _possess_skin(rel, base)
                    _remap(OUT / rel, OUT / new, ABYSS)
                    after = np.array(Image.open(OUT / new).convert("RGBA"))
                    after[~skin, :3] = base[~skin, :3]
                    Image.fromarray(after, "RGBA").save(OUT / new, optimize=True)
                elif fid in ABYSS_NOSKIN:
                    Image.fromarray(base, "RGBA").save(OUT / new, optimize=True)
                    skin = np.zeros(base.shape[:2], bool)
                else:
                    fig = dict(SEA_FIG.get(fid, {}), **ABYSS_FIG.get(fid, {}))
                    deep = lambda mp: {k: ABYSS.get(v, v) for k, v in mp.items()}
                    cm = {k: v for k, v in deep(SEA).items() if k not in fig.get("pale", ())}
                    gm = {k: v for k, v in deep(dict(SEA_GROW, **fig.get("grow", {}))).items() if k not in fig.get("nogrow", ())}
                    gm.update({k: deep(SEA)[k] for k in fig.get("pale", ())})
                    _remap_grown(OUT / rel, OUT / new, cm, gm, hair=fig.get("hair"))
                    skin = np.any(np.array(Image.open(OUT / new).convert("RGBA"))[..., :3] != base[..., :3], axis=-1)
                if key == "sheet":
                    main = np.array(Image.open(OUT / new).convert("RGBA"))
                    lay = dict(m)
                else:
                    lay = dict(m["moves"][key], height=m.get("height", 50), facings=m.get("facings"), ref_cell=m["cell"], **{"class": m.get("class")})
                gl = new.replace(".png", "-glow.png")
                abyss(OUT / new, OUT / new, lay, skin, main if main is not None else base, OUT / glow if glow else None, OUT / gl,
                      FREED_COLS if key == "sheet" else (), fid not in SEA_TENT_SKIP)
                ent = {"sheet": new, "glow": gl}
                made[rel] = ent
                if key == "sheet":
                    sk.update(ent)
                else:
                    sk.setdefault("moves", {})[key] = ent
            skins["c3"] = sk
            m.setdefault("variants", {})["3"] = "c3"
        if fid in PHASE:
            name, cmap = PHASE[fid][:2]
            below = phase_below(fid)
            cmap = dict(cmap or _grey_map([OUT / rel for _, rel, _ in sheets]))
            # (a third entry: colours mapped on top of that, what else changes in the phase)
            cmap.update(PHASE[fid][2] if len(PHASE[fid]) > 2 else {})
            if fid in PHASE_SICK:
                cmap.update({k: v for k, v in SICK.items() if k not in cmap})
            # (phase 4: a boss with a stage-3 skin has its late phase drawn on that too, `{name}-c3`, as `phase.stage` says)
            c3 = skins.get("c3")
            c3_sheets = [(k, c3["sheet"] if k == "sheet" else c3["moves"][k]["sheet"], c3.get("glow") if k == "sheet" else c3["moves"][k].get("glow"))
                         for k, _, _ in sheets] if c3 else []
            for suffix, srcs in (("", sheets), ("-c3", c3_sheets)):
                if not srcs:
                    continue
                sk = {}
                for (key, rel, glow), (_, base_rel, _) in zip(srcs, sheets):
                    new = base_rel.replace(".png", f"-{name}{suffix}.png")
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
                skins[name + suffix] = sk
            m["phase"] = {"below": below, "skin": name}
            if c3:
                m["phase"]["stage"] = {"3": name + "-c3"}
        if skins:
            m["skins"] = skins
        print(fid, ", ".join(skins) or "-")
    path.write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    apply([a for a in sys.argv[1:] if not a.startswith("-")] or None)
