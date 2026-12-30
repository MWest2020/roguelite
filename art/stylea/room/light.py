#!/usr/bin/env python3
"""Style A's room light as data: themes/b_helpdesk/stylea/room/light.json.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/room/light.py [--check]

The screen's last pass sends every pixel to the nearest of the palette colours, so a light that
is blended in (a tint, an additive glow) comes out as a wide dither mesh or as a wrong hue. Style
A's light is therefore a REMAP FROM PALETTE COLOUR TO PALETTE COLOUR: for every hue a light can
have and every step of its strength, each palette colour has one palette colour it becomes. The
game's light pass (game/stylea/glow_view.gd) works out the step per pixel and looks the colour up;
a flat step is one flat set of colours, the tiles and their joints stay apart in every step, and
only the thin seam between two steps is dithered.

The table has `dark` rows (the room's dark corners, the shadow along a wall, the contact shadow
under furniture) and rows per hue (violet: the way on; amber and cyan: screens). The room's own
materials (floor tile, bevel, grain, joint, wall, its shade, worn plaster, skirting) have ramps
picked by hand below, looked at next to style frame A; every other palette colour gets the
nearest palette colour of a plain blend, never darker under a light, never lighter in the dark.
Since phase 1c the palette has seven in-between tones for this (art/stylea/palette.py LIGHT,
measured on style frame A), so a light TINTS the floor instead of covering it or dotting it:
- violet (the way on): the floor's teal goes to #3D4768 (the beam's far end, close to the teal
  in value), to #624C8C (its middle) and to #9558C0 only in the first half tile at the sill;
  the joints go to a darker step with it, so the tiles show under the beam to the threshold;
- amber (a screen): the teal goes to #3F4D4A and, right in front of the screen, to #5A5C50;
  never to an orange, a brown or a grey;
- the dark along the walls has #1B2E38 between the two darkest teals (a softer edge), the back
  wall #5B6D74 between its plaster and its worn tone.

`pieces` says, per kit picture that glows, where its screen is (pixels from the picture's top
left), its hue and its strength, and per picture the span of its feet (for the contact shadow).
`--check` writes swatches and a room lit by the same rules to art/stylea/room/check/ (not in git).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
OUT = ROOT / "themes" / "b_helpdesk" / "stylea"
CHECK = HERE / "check"
P = json.loads((HERE.parent / "palette.json").read_text())
HEX = [c.upper() for c in P["colors"]]
PAL = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in HEX], np.float64)

# The steps of a light and of the dark: a level (0-1) reaches step k at STEPS[k - 1].
LIGHT_STEPS = [0.05, 0.12, 0.22, 0.36, 0.55, 0.78]
DARK_STEPS = [0.25, 0.55, 0.78, 0.92]
# Where a step's dithered seam lies, per hue: [level where the step starts to show, level from
# which it is whole] for each of LIGHT_STEPS, on the floor and on the back wall. A seam is WIDE
# only between two tones that are close in value (the teal and the beam's far violet, the teal
# and the amber tint, the cyan's neighbours, the plaster and its lit grey): there the ordered
# pattern is a soft band of six to eight pixels and more. Between tones far apart (the beam's
# middle and its sill) it stays a few pixels. A step the floor does not show is a hair wide.
SEAMS = {
    "violet": [[0.02, 0.08], [0.115, 0.125], [0.21, 0.23], [0.29, 0.43], [0.54, 0.56], [0.72, 0.84]],
    "amber": [[0.045, 0.055], [0.06, 0.16], [0.21, 0.23], [0.3, 0.42], [0.54, 0.56], [0.76, 0.8]],
    "cyan": [[0.02, 0.08], [0.09, 0.15], [0.18, 0.26], [0.31, 0.41], [0.5, 0.6], [0.72, 0.84]],
    "pink": [[0.045, 0.055], [0.115, 0.125], [0.21, 0.23], [0.35, 0.37], [0.54, 0.56], [0.76, 0.8]],
}
WALL_SEAMS = {
    "violet": [[0.045, 0.055], [0.06, 0.18], [0.21, 0.23], [0.34, 0.38], [0.5, 0.6], [0.76, 0.8]],
    "amber": [[0.045, 0.055], [0.05, 0.19], [0.21, 0.23], [0.34, 0.38], [0.47, 0.63], [0.76, 0.8]],
    "cyan": [[0.045, 0.055], [0.05, 0.19], [0.21, 0.23], [0.3, 0.42], [0.54, 0.56], [0.72, 0.84]],
    "pink": [[0.045, 0.055], [0.115, 0.125], [0.21, 0.23], [0.35, 0.37], [0.54, 0.56], [0.76, 0.8]],
}
# The numbers of the light itself, for the game's pass and for light_check.py alike (buffer
# pixels; a strength is a level 0-1 that LIGHT_STEPS turns into a step).
GEO = {
    "seams": SEAMS, "wall_seams": WALL_SEAMS, "dark_seam": 0.3,
    # A beam's level along its length [pixels from the sill, level], and nothing after the last
    # point. The points lie ON the violet seams above, so every band has the width written
    # here: the sill (9 px), a seam of 6, the middle (33), a seam of 12, the far end (40), and
    # the last 28 px dissolve into the floor.
    "falloff": [[0, 0.9], [9, 0.84], [15, 0.72], [48, 0.43], [60, 0.29], [100, 0.08], [128, 0.02]],
    # A side or front door's short spill: the middle tone at the sill, then the same seams.
    "falloff_side": [[0, 0.6], [7, 0.43], [15, 0.29], [22, 0.08], [38, 0.02], [39, 0.0], [40, 0.0]],
    # A beam's edge [pixels inside its outline, the most the level can be there]: the same
    # seams across it, so the edge is the beam's own fade and not a cut. The widths are for the
    # beam's far end; at the sill they are `edge_near` of this (light is hard near its source).
    "edge": [[0, 0.02], [6, 0.08], [9, 0.29], [15, 0.43], [18, 0.72], [21, 0.84], [22, 1.0]],
    "edge_near": 0.3,
    # The way on's beam and a side or front door's short spill: half its width at the sill, its
    # length, its peak (the falloff's own levels: 1), how much wider it gets per pixel.
    "beam_back": [20.0, 132.0, 1.0, 0.5], "beam_side": [18.0, 40.0, 1.0, 0.45],
    # The halo on the wall round the way on's frame: a box (half width, half height) and its reach, its peak.
    "door_halo": [22.0, 24.0, 22.0, 0.3],
    # A screen against the back wall: the halo on the wall behind it [radii, peak, power].
    "wall_halo": [44.0, 24.0, 0.62, 1.0],
    # A screen's pool on the floor, per hue [radii, peak, power]: half an ellipse that BEGINS at
    # the foot of the furniture the screen stands on (never an oval loose on the floor), no
    # wider than that foot and `pool_past` pixels each side.
    "pool": {"cyan": [40.0, 18.0, 0.3, 1.0], "amber": [44.0, 20.0, 0.46, 1.0], "violet": [40.0, 18.0, 0.3, 1.0], "pink": [40.0, 18.0, 0.4, 1.0]},
    "pool_past": 6.0,
    # A prop that stands on its own in the room: the halo on the floor round its screen.
    "prop_halo": {"cyan": [36.0, 26.0, 0.42, 1.0], "amber": [36.0, 24.0, 0.3, 1.0], "violet": [36.0, 26.0, 0.42, 1.0], "pink": [36.0, 26.0, 0.42, 1.0]},
    # The dark along the walls [reach from a side wall, from the back or front wall, peak, how
    # much a tile shifts it] and the middle of an open floor [pixels its rim fades over, its
    # level, share of the room it takes]: a very soft pool of the tile's own lighter tone. (Until
    # gate 1 single tiles were lifted: on a large floor they read as a checker.)
    "dark": [44.0, 40.0, 0.8, 0.14], "lift": [14.0, 0.085, 0.34],
}
# (phase 3, issue #170: pink, a sign's light, Marketing's neon heart; the fourth hue)
HUES = {"violet": "#C860E8", "amber": "#E0A050", "cyan": "#4FC3D9", "pink": "#E8508F"}
# The blend a colour without a ramp of its own gets, per step.
LIGHT_MIX = [0.05, 0.11, 0.19, 0.3, 0.45, 0.62]
DARK_MUL = [0.93, 0.8, 0.68, 0.5]

# The room's materials: colour -> what it becomes at steps 1..n.
F, M, S = "#3D4768", "#624C8C", "#9558C0"      # violet on the floor: far, middle, sill
A1, A2 = "#3F4D4A", "#5A5C50"                  # amber on the floor: the pool, its inside
PK1, PK2 = "#5B3556", "#75345E"                # pink on the floor (phase 3, issue #170)
RAMPS = {
    # The floor's parts: tile #284350, its bevel #2D4A54, its joint and grain #213845 (a joint in
    # the dark is #1B2E38 or #15242D). The wall: #677072, its mid tone #5B6D74, worn #53595E and
    # #415161, its light line #828C91, its skirting #2B3140.
    "dark": {
        "#284350": ["#284350", "#213845", "#1B2E38", "#15242D"],
        "#2D4A54": ["#284350", "#213845", "#1B2E38", "#15242D"],
        "#213845": ["#213845", "#1B2E38", "#15242D", "#0E1B23"],
        "#1B2E38": ["#1B2E38", "#15242D", "#15242D", "#0E1B23"],
        "#15242D": ["#15242D", "#15242D", "#0E1B23", "#0E1B23"],
        "#677072": ["#5B6D74", "#53595E", "#415161", "#2B3140"],
        "#5B6D74": ["#53595E", "#53595E", "#415161", "#2B3140"],
        "#53595E": ["#53595E", "#415161", "#415161", "#2B3140"],
        "#415161": ["#415161", "#2B3140", "#2B3140", "#1E2230"],
        "#828C91": ["#677072", "#53595E", "#415161", "#2B3140"],
        "#2B3140": ["#2B3140", "#1E2230", "#1E2230", "#14121C"],
        "#0E1B23": ["#0E1B23"] * 4,
    },
    # Violet: steps 1-3 are the beam's far end, 4-5 its middle, 6 the sill. The joints and the
    # grain go to a slate, then to the dark violets: the tiles stay apart in every step. On the
    # wall round the door's frame one muted purple, no bright violet.
    "violet": {
        "#284350": [F, F, F, M, M, S],
        "#2D4A54": [F, F, F, M, M, S],
        "#213845": ["#3A3F4E", "#3A3F4E", "#3A3F4E", "#483B58", "#483B58", M],
        "#1B2E38": ["#2B3140", "#2B3140", "#2B3140", "#483B58", "#483B58", M],
        "#15242D": ["#1E2230", "#1E2230", "#24163F", "#24163F", "#3F2578", "#3F2578"],
        "#0E1B23": ["#0E1B23", "#14121C", "#24163F", "#24163F", "#3F2578", "#3F2578"],
        "#677072": ["#677072", "#75617F", "#75617F", "#75617F", S, S],
        "#5B6D74": ["#5B6D74", "#75617F", "#75617F", "#75617F", S, S],
        "#53595E": ["#53595E", "#75617F", "#75617F", "#75617F", S, S],
        "#415161": ["#415161", "#483B58", "#483B58", M, M, S],
        "#828C91": ["#828C91", "#828C91", "#828C91", "#828C91", "#D9B0FF", "#D9B0FF"],
        "#2B3140": ["#2B3140", "#2B3140", "#483B58", "#483B58", "#3F2578", "#6B3FD8"],
        "#1E2230": ["#1E2230", "#1E2230", "#24163F", "#24163F", "#3F2578", "#3F2578"],
    },
    # Amber: the pool on the floor is the tile's warm tint and one step more right at the
    # screen; its joints keep the teal's dark until the inside, where they take the tint. On the
    # wall the plaster goes one step LIGHTER in its own grey (frame A's wall by an amber screen is
    # #787F79-#80827B, a light grey a touch warm; the palette's nearest is #828C91, it has no
    # warm light grey), and to the warm cream only right round the monitor. Never to the tan
    # #937A5D: it is darker than the lit grey, and a halo of it read as a brown oval (gate 1).
    "amber": {
        "#284350": ["#284350", A1, A1, A2, A2, A2],
        "#2D4A54": ["#2D4A54", A1, A1, A2, A2, A2],
        "#213845": ["#213845", "#213845", "#213845", A1, A1, A1],
        "#1B2E38": ["#1B2E38", "#213845", "#213845", A1, A1, A1],
        "#15242D": ["#15242D", "#15242D", "#1B2E38", "#213845", "#213845", A1],
        "#0E1B23": ["#0E1B23", "#0E1B23", "#15242D", "#15242D", "#1B2E38", "#213845"],
        "#677072": ["#677072", "#828C91", "#828C91", "#828C91", "#C8B48E", "#C8B48E"],
        "#5B6D74": ["#5B6D74", "#677072", "#677072", "#677072", "#C8B48E", "#C8B48E"],
        "#53595E": ["#53595E", "#5B6D74", "#5B6D74", "#677072", "#828C91", "#C8B48E"],
        "#415161": ["#415161", "#53595E", "#53595E", "#5B6D74", "#677072", "#828C91"],
        "#828C91": ["#828C91", "#C4C8CC", "#C4C8CC", "#C4C8CC", "#E0CBA3", "#E0CBA3"],
        "#2B3140": ["#2B3140", "#2B3140", "#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949"],
    },
    "cyan": {
        "#284350": ["#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB", "#A8F0FF"],
        "#2D4A54": ["#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB", "#A8F0FF"],
        "#213845": ["#213845", "#284350", "#284350", "#315E70", "#3B6379", "#5F828D"],
        "#1B2E38": ["#1B2E38", "#213845", "#284350", "#315E70", "#3B6379", "#5F828D"],
        "#15242D": ["#15242D", "#213845", "#284350", "#315E70", "#3B6379", "#5F828D"],
        "#0E1B23": ["#0E1B23", "#15242D", "#213845", "#284350", "#315E70", "#3B6379"],
        "#677072": ["#677072", "#5F828D", "#5F828D", "#85A2AB", "#85A2AB", "#99AFBA"],
        "#5B6D74": ["#5B6D74", "#5F828D", "#5F828D", "#85A2AB", "#85A2AB", "#99AFBA"],
        "#53595E": ["#53595E", "#5F828D", "#5F828D", "#5F828D", "#85A2AB", "#99AFBA"],
        "#415161": ["#415161", "#3B6379", "#3B6379", "#5F828D", "#5F828D", "#85A2AB"],
        "#828C91": ["#828C91", "#85A2AB", "#99AFBA", "#99AFBA", "#A8F0FF", "#A8F0FF"],
        "#2B3140": ["#2B3140", "#213845", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
    },
    # Pink (phase 3, issue #170): a sign's pool on the teal floor goes to the two pink floor tints
    # (#5B3556, #75345E), the joints a darker step with it; on the plaster the muted #75617F.
    "pink": {
        "#284350": ["#284350", PK1, PK1, PK1, PK2, PK2],
        "#2D4A54": ["#2D4A54", PK1, PK1, PK2, PK2, PK2],
        "#213845": ["#213845", "#213845", "#2B3140", "#2B3140", PK1, PK1],
        "#1B2E38": ["#1B2E38", "#1B2E38", "#2B3140", "#2B3140", PK1, PK1],
        "#15242D": ["#15242D", "#15242D", "#1E2230", "#1E2230", "#2B3140", "#2B3140"],
        "#677072": ["#677072", "#75617F", "#75617F", "#75617F", "#75617F", "#FF8CC0"],
        "#5B6D74": ["#5B6D74", "#75617F", "#75617F", "#75617F", "#75617F", "#FF8CC0"],
    },
}

# Phase 2: the departments of floors 2-4 have their own floor and wall (build.py LOOKS), so each
# has its own table: RAMPS with these ramps over it (a colour may play another part there: the
# Helpdesk's joint #213845 is Marketing's tile). The same rules: a light tints a tile close to
# its value and keeps the joints a step darker; a wall halo is a step LIGHTER in the plaster's
# own family; the dark goes down in close steps of the material's own hue. A tile's first cyan
# step is also the open floor's lifted middle (glow_view.gd): the tile itself or its own lighter
# tone, never another hue.
LOOK_RAMPS = {
    # Open plan: a slate carpet tile #3A3F4E with a #415161 bevel on every tile and #2B3140
    # joints; one tile in eight (one in three in the middle) a touch lighter (#3D4768, its bevel
    # #415161). The plaster light
    # #828C91, its mid tone #677072, worn #5B6D74, shade #53595E, light line #99AFBA.
    # Gate round 1: its first tile #3F4D4A was the amber pool's own tone; the beam's far stretch
    # #3D4768 read as an indigo tongue (now the violet-grey #483B58). Round 2: the amber pool
    # #3F4D4A/#5A5C50 (measured over the Helpdesk's teal) read olive on the slate. Round 3: lighter
    # warm steps (#6C5949, #937A5D) read as a beige rug; the pool is #4B3F3A, at the screen #5A5C50.
    "open": {
        "dark": {
            "#3D4768": ["#3A3F4E", "#2B3140", "#1E2230", "#14121C"],
            "#3A3F4E": ["#3A3F4E", "#2B3140", "#1E2230", "#14121C"],
            "#415161": ["#3A3F4E", "#2B3140", "#1E2230", "#14121C"],
            "#56607A": ["#415161", "#3A3F4E", "#2B3140", "#1E2230"],
            "#2B3140": ["#2B3140", "#1E2230", "#14121C", "#14121C"],
            "#828C91": ["#677072", "#5B6D74", "#53595E", "#415161"],
            "#99AFBA": ["#828C91", "#677072", "#53595E", "#415161"],
        },
        "violet": {
            "#3D4768": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#3A3F4E": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#415161": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#56607A": ["#75617F", "#75617F", "#75617F", S, S, "#D9B0FF"],
            "#2B3140": ["#2B3140", "#2B3140", "#2B3140", "#483B58", "#483B58", M],
            "#828C91": ["#828C91", "#828C91", "#828C91", "#828C91", "#D9B0FF", "#D9B0FF"],
            "#99AFBA": ["#99AFBA", "#99AFBA", "#99AFBA", "#99AFBA", "#D9B0FF", "#D9B0FF"],
        },
        "amber": {
            "#3D4768": ["#4B3F3A", "#4B3F3A", "#4B3F3A", "#5A5C50", "#5A5C50", "#5A5C50"],
            # (round 3: only dark steps, never lighter than the floor's light tile: #6C5949 and
            # #937A5D read as a beige rug)
            "#3A3F4E": ["#4B3F3A", "#4B3F3A", "#4B3F3A", "#4B3F3A", "#5A5C50", "#5A5C50"],
            "#415161": ["#4B3F3A", "#4B3F3A", "#5A5C50", "#5A5C50", "#5A5C50", "#5A5C50"],
            "#56607A": ["#5A5C50", "#5A5C50", "#5A5C50", "#5A5C50", "#5A5C50", "#5A5C50"],
            "#2B3140": ["#2B3140", "#302A2F", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A"],
            "#828C91": ["#828C91", "#828C91", "#C8B48E", "#C8B48E", "#C8B48E", "#E0CBA3"],
            "#99AFBA": ["#99AFBA", "#99AFBA", "#C8B48E", "#C8B48E", "#C8B48E", "#E0CBA3"],
        },
        "cyan": {
            "#3D4768": ["#415161", "#415161", "#3B6379", "#3B6379", "#5F828D", "#85A2AB"],
            "#3A3F4E": ["#415161", "#415161", "#3B6379", "#3B6379", "#5F828D", "#85A2AB"],
            "#415161": ["#56607A", "#56607A", "#5F828D", "#5F828D", "#85A2AB", "#99AFBA"],
            "#56607A": ["#6A7182", "#6A7182", "#85A2AB", "#85A2AB", "#99AFBA", "#A8F0FF"],
            "#2B3140": ["#2B3140", "#2B3140", "#315E70", "#315E70", "#3B6379", "#5F828D"],
            "#828C91": ["#828C91", "#828C91", "#85A2AB", "#85A2AB", "#A8F0FF", "#A8F0FF"],
            "#99AFBA": ["#99AFBA", "#99AFBA", "#A8F0FF", "#A8F0FF", "#A8F0FF", "#A8F0FF"],
        },
    },
    # HR: a dark warm-grey carpet tile #4B3F3A (floor 1's value range; the gate of floor 3, round 1:
    # the burgundy #5A1A26 turned every light muddy, amber orange-brown, cyan grey, violet dull),
    # its bevel the warm #6C5949 on every tile (round 3: the plum #483B58 read as a lavender grid
    # with no violet source), its joint #302A2F; the plaster a warm grey-brown #6C5949,
    # mid and worn #4B3F3A, shade #3A2218, light line #937A5D. Amber a step above the carpet, cyan teal,
    # violet violet; the dark goes down in the carpet's own steps.
    "hr": {
        "dark": {
            # (the carpet's own darker steps: a cool slate band read as a blue border, round 2)
            "#4B3F3A": ["#4B3F3A", "#302A2F", "#302A2F", "#14121C"],
            "#483B58": ["#4B3F3A", "#302A2F", "#302A2F", "#14121C"],
            "#302A2F": ["#302A2F", "#14121C", "#14121C", "#0B0E14"],
            "#6C5949": ["#4B3F3A", "#4B3F3A", "#3A2218", "#302A2F"],
            "#3A2218": ["#3A2218", "#302A2F", "#282419", "#151F20"],
            "#937A5D": ["#6C5949", "#6C5949", "#4B3F3A", "#3A2218"],
        },
        "violet": {
            "#4B3F3A": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#483B58": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#302A2F": ["#302A2F", "#302A2F", "#302A2F", "#483B58", "#483B58", M],
            "#6C5949": ["#6C5949", "#75617F", "#75617F", "#75617F", S, S],
            "#3A2218": ["#3A2218", "#24163F", "#24163F", "#3F2578", "#3F2578", M],
            "#937A5D": ["#937A5D", "#937A5D", "#937A5D", "#937A5D", "#D9B0FF", "#D9B0FF"],
        },
        "amber": {
            # (floor 3's gate, round 3: the warm grey-brown steps read as tan stains; one flat
            # step of warm ochre, smaller, from the third step on, its seam two or three pixels)
            "#4B3F3A": ["#4B3F3A", "#4B3F3A", "#8A6A10", "#8A6A10", "#8A6A10", "#8A6A10"],
            "#483B58": ["#4B3F3A", "#4B3F3A", "#8A6A10", "#8A6A10", "#8A6A10", "#8A6A10"],
            "#302A2F": ["#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#4B3F3A", "#4B3F3A"],
            "#6C5949": ["#6C5949", "#6C5949", "#937A5D", "#937A5D", "#937A5D", "#C8B48E"],
            "#3A2218": ["#3A2218", "#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D"],
            "#937A5D": ["#937A5D", "#C8B48E", "#C8B48E", "#C8B48E", "#E0CBA3", "#E0CBA3"],
        },
        "cyan": {
            "#4B3F3A": ["#4B3F3A", "#2D4A54", "#2D4A54", "#315E70", "#3B6379", "#5F828D"],
            "#483B58": ["#483B58", "#315E70", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#302A2F": ["#302A2F", "#213845", "#213845", "#284350", "#2D4A54", "#315E70"],
            "#6C5949": ["#6C5949", "#6C5949", "#5F828D", "#5F828D", "#85A2AB", "#85A2AB"],
            "#3A2218": ["#3A2218", "#3A3F4E", "#3A3F4E", "#415161", "#56607A", "#5F828D"],
            "#937A5D": ["#937A5D", "#85A2AB", "#99AFBA", "#99AFBA", "#A8F0FF", "#A8F0FF"],
        },
    },
    # Marketing: a deep teal tile #213845 (the Helpdesk's joint), its bevel and the faint stripes
    # #284350, its grain #1B2E38, its joint #15242D, the accent stripes #0C5F6B; the plaster a
    # blue-grey #6A7182, mid and worn #56607A, shade #3A3F4E, light line #99AFBA.
    "marketing": {
        "dark": {
            "#213845": ["#213845", "#1B2E38", "#15242D", "#0E1B23"],
            "#284350": ["#213845", "#1B2E38", "#15242D", "#0E1B23"],
            "#2D4A54": ["#284350", "#213845", "#1B2E38", "#15242D"],
            "#1B2E38": ["#1B2E38", "#15242D", "#0E1B23", "#0E1B23"],
            "#15242D": ["#15242D", "#0E1B23", "#0E1B23", "#0B0E14"],
            "#0C5F6B": ["#0C5F6B", "#2D4A54", "#284350", "#1B2E38"],
            "#6A7182": ["#56607A", "#56607A", "#3A3F4E", "#2B3140"],
            "#56607A": ["#56607A", "#3A3F4E", "#3A3F4E", "#2B3140"],
            "#3A3F4E": ["#3A3F4E", "#2B3140", "#2B3140", "#1E2230"],
            "#99AFBA": ["#6A7182", "#56607A", "#3A3F4E", "#2B3140"],
        },
        "violet": {
            "#213845": ["#3A3F4E", F, F, M, M, S],
            "#284350": [F, F, F, M, M, S],
            "#1B2E38": ["#2B3140", "#2B3140", "#2B3140", "#483B58", "#483B58", M],
            "#2D4A54": [F, F, F, M, M, S],
            "#0C5F6B": [F, F, M, M, S, S],
            "#6A7182": ["#6A7182", "#75617F", "#75617F", "#75617F", S, S],
            "#56607A": ["#56607A", "#75617F", "#75617F", "#75617F", S, S],
            "#3A3F4E": ["#3A3F4E", "#483B58", "#483B58", M, M, S],
            "#99AFBA": ["#99AFBA", "#99AFBA", "#99AFBA", "#99AFBA", "#D9B0FF", "#D9B0FF"],
        },
        "amber": {
            "#213845": ["#213845", A1, A1, A1, A2, A2],
            "#284350": ["#284350", A1, A1, A2, A2, A2],
            "#2D4A54": ["#2D4A54", A1, A1, A2, A2, A2],
            "#0C5F6B": ["#0C5F6B", "#0C5F6B", A2, A2, A2, A2],
            "#6A7182": ["#6A7182", "#6A7182", "#828C91", "#828C91", "#828C91", "#C8B48E"],
            "#56607A": ["#56607A", "#6A7182", "#6A7182", "#828C91", "#828C91", "#C8B48E"],
            "#3A3F4E": ["#3A3F4E", "#56607A", "#56607A", "#6A7182", "#6A7182", "#828C91"],
            "#99AFBA": ["#99AFBA", "#C4C8CC", "#C4C8CC", "#C4C8CC", "#E0CBA3", "#E0CBA3"],
        },
        "cyan": {
            "#213845": ["#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#284350": ["#2D4A54", "#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#2D4A54": ["#315E70", "#315E70", "#3B6379", "#5F828D", "#85A2AB", "#A8F0FF"],
            "#0C5F6B": ["#0C5F6B", "#0C5F6B", "#3B6379", "#5F828D", "#85A2AB", "#A8F0FF"],
            "#6A7182": ["#6A7182", "#6A7182", "#5F828D", "#5F828D", "#85A2AB", "#85A2AB"],
            "#56607A": ["#56607A", "#5F828D", "#5F828D", "#5F828D", "#85A2AB", "#99AFBA"],
            "#3A3F4E": ["#3A3F4E", "#415161", "#415161", "#5F828D", "#5F828D", "#85A2AB"],
            "#99AFBA": ["#99AFBA", "#99AFBA", "#A8F0FF", "#A8F0FF", "#A8F0FF", "#A8F0FF"],
        },
        # (phase 3, issue #170: the neon heart's pool in its own hue, not the violet beam's tones;
        # the floor-4 gate saw a slate-blue oval under a pink sign)
        "pink": {
            "#213845": ["#213845", PK1, PK1, PK1, PK2, PK2],
            "#284350": ["#284350", PK1, PK1, PK2, PK2, PK2],
            "#2D4A54": ["#2D4A54", PK1, PK1, PK2, PK2, PK2],
            "#1B2E38": ["#1B2E38", "#2B3140", "#2B3140", PK1, PK1, PK1],
            "#15242D": ["#15242D", "#15242D", "#1E2230", "#1E2230", "#2B3140", "#2B3140"],
            "#0C5F6B": ["#0C5F6B", PK1, PK1, PK2, PK2, PK2],
            "#6A7182": ["#6A7182", "#75617F", "#75617F", "#75617F", "#75617F", "#FF8CC0"],
            "#56607A": ["#56607A", "#75617F", "#75617F", "#75617F", "#75617F", "#FF8CC0"],
            "#3A3F4E": ["#3A3F4E", "#483B58", "#483B58", "#75617F", "#75617F", "#75617F"],
            "#99AFBA": ["#99AFBA", "#99AFBA", "#99AFBA", "#99AFBA", "#FFD0E4", "#FFD0E4"],
        },
    },
    # Phase 3, Service (floor 5), after its gate round 1: a muted slate-blue carpet tile #3A3F4E,
    # its light bevel #56607A, its shade step #2B3140, joints #1E2230; the navy runner #18305C;
    # a cool blue-grey plaster #5F828D, light line #85A2AB. The dark goes down in close steps of
    # the slate (no jump to near-black); the beam's far end is the cool violet #3D4768 close to the
    # tile's value (#483B58 read as muddy mauve on the navy); amber warms the slate to #4B3F3A and
    # #5A5C50, cyan cools it to teal; none of these is a tone of the carpet itself.
    "service": {
        "dark": {
            "#3A3F4E": ["#3A3F4E", "#2B3140", "#2B3140", "#1E2230"],
            "#56607A": ["#415161", "#3A3F4E", "#2B3140", "#2B3140"],
            "#2B3140": ["#2B3140", "#1E2230", "#1E2230", "#14121C"],
            "#1E2230": ["#1E2230", "#1E2230", "#14121C", "#14121C"],
            "#18305C": ["#18305C", "#1E2230", "#1E2230", "#14121C"],
            "#5F828D": ["#5B6D74", "#53595E", "#415161", "#2B3140"],
            "#85A2AB": ["#5F828D", "#5B6D74", "#53595E", "#415161"],
        },
        "violet": {
            "#3A3F4E": ["#3D4768", "#3D4768", "#3D4768", M, M, S],
            "#56607A": ["#56607A", "#624C8C", "#624C8C", "#624C8C", S, "#D9B0FF"],
            "#2B3140": ["#2B3140", "#2B3140", "#3D4768", "#3F2578", "#3F2578", M],
            "#1E2230": ["#1E2230", "#2B3140", "#2B3140", "#24163F", "#3F2578", "#3F2578"],
            "#18305C": ["#24163F", "#24163F", "#3F2578", "#3F2578", M, S],
            "#5F828D": ["#5F828D", "#75617F", "#75617F", "#75617F", S, S],
            "#85A2AB": ["#85A2AB", "#85A2AB", "#85A2AB", "#85A2AB", "#D9B0FF", "#D9B0FF"],
        },
        # (floor 5's gate round 2: "the pools are flat one-tone decals that read as rugs; the one
        # under the queue sign is muddy khaki": a pool is light falling on the floor, so it is
        # stepped: its outer band a tint of the slate's own value in the light's hue (no edge to
        # see), then a step or two more of that hue towards its source; never the olive #5A5C50)
        "amber": {
            # (warm greys, not browns: an orange-brown core read as a rust stain at the skirting)
            "#3A3F4E": ["#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#C8B48E"],
            "#56607A": ["#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E", "#E0CBA3"],
            "#2B3140": ["#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949"],
            "#1E2230": ["#1E2230", "#282419", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A"],
            "#18305C": ["#2B3140", "#2B3140", "#483B58", "#4B3F3A", "#6C5949", "#6C5949"],
            "#415161": ["#415161", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E"],
            "#5F828D": ["#5F828D", "#937A5D", "#937A5D", "#937A5D", "#C8B48E", "#C8B48E"],
            "#85A2AB": ["#85A2AB", "#C4C8CC", "#C4C8CC", "#C4C8CC", "#E0CBA3", "#E0CBA3"],
        },
        "cyan": {
            # (the outer band #284350 is the slate's own value in teal: the pool's rim is a change
            # of hue, not an edge; then #2D4A54, #315E70 and #3B6379 towards the screen)
            "#3A3F4E": ["#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#56607A": ["#5B6D74", "#5B6D74", "#5F828D", "#5F828D", "#85A2AB", "#99AFBA"],
            "#2B3140": ["#213845", "#213845", "#284350", "#2D4A54", "#315E70", "#3B6379"],
            "#1E2230": ["#1B2E38", "#1B2E38", "#213845", "#213845", "#284350", "#315E70"],
            "#18305C": ["#213845", "#213845", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#5F828D": ["#5F828D", "#85A2AB", "#85A2AB", "#99AFBA", "#99AFBA", "#A8F0FF"],
            "#85A2AB": ["#85A2AB", "#99AFBA", "#99AFBA", "#A8F0FF", "#A8F0FF", "#A8F0FF"],
        },
    },
    # Phase 3, the server room (floor 6): metal walls #415161, mid #3A3F4E, shade #2B3140, light
    # line #56607A, skirting #1E2230. (Until floor 6's gate round 1 the raised panels were #2B3140
    # with a #3A3F4E bevel and #1E2230 joints, one ramp for the panel and the wall's shade.)
    # (floor 6's gate round 1: "the server room barely glows on the floor; the floor hue is slate,
    # not frame A's teal": the raised panels are now #213845 with frame A's tile #284350 as their
    # bevel, joints #15242D, vent slots and scuffs #1B2E38 (build.py). The metal wall keeps its
    # slate rows below. A cyan pool steps out from its source as Service's do: its outer band the
    # bevel's teal, then #2D4A54, #315E70, #3B6379 towards the screen, the joints a step darker
    # with it; the violet beam takes the slots flat with the tile (no dot screen in the beam), and
    # the joints to the slates, so the panels show under it; amber warms the teal to warm greys,
    # never the olive #5A5C50.)
    "server": {
        "dark": {
            # (agy, round 1: "harsh blocky dark tiles along the south wall, alternating near-black
            # squares": the band's third and fourth steps stay one tone, so the tiles' shifted edge
            # never makes a checker of two darks)
            "#213845": ["#213845", "#1B2E38", "#15242D", "#15242D"],
            "#284350": ["#284350", "#213845", "#1B2E38", "#1B2E38"],
            "#1B2E38": ["#1B2E38", "#15242D", "#15242D", "#15242D"],
            "#15242D": ["#15242D", "#15242D", "#0E1B23", "#0E1B23"],
            "#2B3140": ["#2B3140", "#1E2230", "#14121C", "#0B0E14"],
            "#3A3F4E": ["#3A3F4E", "#2B3140", "#1E2230", "#14121C"],
            "#1E2230": ["#1E2230", "#14121C", "#14121C", "#0B0E14"],
            "#56607A": ["#415161", "#3A3F4E", "#2B3140", "#1E2230"],
        },
        "violet": {
            "#213845": [F, F, F, M, M, S],
            "#284350": [F, F, F, M, M, S],
            "#1B2E38": [F, F, F, M, M, S],
            "#15242D": ["#2B3140", "#2B3140", "#2B3140", "#483B58", "#483B58", M],
            "#2B3140": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#3A3F4E": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#1E2230": ["#1E2230", "#1E2230", "#24163F", "#24163F", "#3F2578", "#3F2578"],
            "#56607A": ["#75617F", "#75617F", "#75617F", S, S, "#D9B0FF"],
        },
        "amber": {
            # (agy, round 1: "the amber desk's wall halo turns cooler towards the screen (#53595E,
            # then #5B6D74), its floor pool muddy dark brown": every step warm, lighter towards the
            # screen: the floor's outer band the warm grey #4B3F3A, the metal wall #6C5949, #937A5D
            # and the cream #C8B48E right round the monitor, as Service's plaster; never the olive)
            "#213845": ["#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#937A5D"],
            "#284350": ["#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E"],
            "#1B2E38": ["#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#6C5949"],
            "#15242D": ["#15242D", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949"],
            "#415161": ["#415161", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E"],
            "#2B3140": ["#2B3140", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949"],
            "#3A3F4E": ["#3A3F4E", "#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D"],
            "#1E2230": ["#1E2230", "#1E2230", "#302A2F", "#302A2F", "#302A2F", "#4B3F3A"],
            "#56607A": ["#56607A", "#937A5D", "#937A5D", "#C8B48E", "#C8B48E", "#E0CBA3"],
        },
        "cyan": {
            "#213845": ["#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#284350": ["#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB", "#99AFBA"],
            "#1B2E38": ["#213845", "#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D"],
            "#15242D": ["#1B2E38", "#1B2E38", "#213845", "#213845", "#284350", "#315E70"],
            "#2B3140": ["#2B3140", "#213845", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#3A3F4E": ["#3A3F4E", "#315E70", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#1E2230": ["#1E2230", "#213845", "#213845", "#284350", "#315E70", "#3B6379"],
            "#56607A": ["#56607A", "#5F828D", "#5F828D", "#85A2AB", "#85A2AB", "#99AFBA"],
        },
    },
    # Phase 3, the board (floor 7): a near-black navy carpet #1E2230, bevel #2B3140, joint
    # #14121C, a deep red rug #5A1A26 with a #9E2A36 line and a #3A2218 edge; dark wood panelling
    # #5C3626, mid and worn #4B3F3A, shade #3A2218, its lit edge #86523A, skirting #282419. Amber
    # warms the carpet to #302A2F and #4B3F3A and lights the wood to its own lighter browns.
    "board": {
        "dark": {
            # (floor 7's gate round 2: "the south wall's band drops whole tiles to the joints' ink
            # #14121C": the band's two darkest steps are one tone a step above the ink, #0E1B23, so the
            # joints, which go to #0B0E14, still show and the band's shifted edge never checkers)
            "#1E2230": ["#1E2230", "#0E1B23", "#0E1B23", "#0B0E14"],
            "#2B3140": ["#2B3140", "#1E2230", "#1E2230", "#0E1B23"],
            "#14121C": ["#14121C", "#0B0E14", "#0B0E14", "#0B0E14"],
            "#5A1A26": ["#5A1A26", "#5A1A26", "#3A2218", "#282419"],
            "#9E2A36": ["#9E2A36", "#5A1A26", "#5A1A26", "#3A2218"],
            "#72301A": ["#72301A", "#5A1A26", "#3A2218", "#282419"],
            "#8A6A10": ["#8A6A10", "#413917", "#413917", "#282419"],
            "#5C3626": ["#5C3626", "#3A2218", "#3A2218", "#282419"],
            "#4B3F3A": ["#4B3F3A", "#3A2218", "#302A2F", "#282419"],
            "#3A2218": ["#3A2218", "#282419", "#282419", "#14121C"],
            "#86523A": ["#5C3626", "#5C3626", "#3A2218", "#282419"],
            "#282419": ["#282419", "#14121C", "#14121C", "#0B0E14"],
        },
        "violet": {
            "#1E2230": ["#24163F", "#24163F", "#3F2578", "#3F2578", M, S],
            "#2B3140": ["#3D4768", "#3D4768", "#483B58", "#483B58", S, "#D9B0FF"],
            "#14121C": ["#14121C", "#14121C", "#24163F", "#24163F", "#24163F", "#3F2578"],
            "#5C3626": ["#5C3626", "#483B58", "#483B58", "#75617F", "#75617F", S],
            "#4B3F3A": ["#4B3F3A", "#483B58", "#483B58", "#75617F", "#75617F", S],
            "#86523A": ["#86523A", "#75617F", "#75617F", S, "#D9B0FF", "#D9B0FF"],
            "#3A2218": ["#3A2218", "#24163F", "#24163F", "#3F2578", "#3F2578", M],
            "#282419": ["#282419", "#24163F", "#24163F", "#3F2578", "#3F2578", M],
        },
        # (floor 7's gate round 1: "the sconce and desk-lamp pools are flat brown-grey stains; the
        # red carpet is one flat colour no light touches"): as Service's, a pool is light falling on
        # the floor, stepped out from its source in the light's own hue: its outer band a tint of
        # the carpet's own value (the warm dark #282419 on the near-black navy, so the rim is a
        # change of hue, not an edge), then the warm greys towards the lamp; the rug warms to rust
        # and a brighter crimson, its gold thread to brass. On the wood (the back wall's halos) two
        # steps only: the lit wood and the brass-bright band right at the lamp.
        "amber": {
            # (floor 7's gate round 2: "the lamp's cone is muddy khaki, its far end dithered into olive;
            # the floor's flecks turn to dark brown dots": the outer band the warm grey #302A2F, not the
            # olive #282419, and a fleck or joint one step under its tile, never a brown dot)
            "#1E2230": ["#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949", "#937A5D"],
            "#2B3140": ["#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#C8B48E"],
            "#14121C": ["#1E2230", "#1E2230", "#302A2F", "#302A2F", "#4B3F3A", "#6C5949"],
            "#0E1B23": ["#1E2230", "#1E2230", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A"],
            "#5A1A26": ["#72301A", "#72301A", "#9E2A36", "#9E2A36", "#A64C27", "#C45623"],
            "#9E2A36": ["#9E2A36", "#A64C27", "#A64C27", "#C45623", "#C45623", "#E0A07A"],
            "#72301A": ["#7A4A3A", "#7A4A3A", "#A64C27", "#A64C27", "#B8765A", "#B8765A"],
            "#8A6A10": ["#A57438", "#A57438", "#C89440", "#C89440", "#E9C46A", "#E9C46A"],
            "#3A2218": ["#5C3626", "#5C3626", "#5C3626", "#86523A", "#86523A", "#86523A"],
            "#5C3626": ["#86523A", "#86523A", "#86523A", "#AE7450", "#AE7450", "#AE7450"],
            "#4B3F3A": ["#6C5949", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#937A5D"],
            "#86523A": ["#AE7450", "#AE7450", "#AE7450", "#C89440", "#C89440", "#C89440"],
            "#282419": ["#3A2218", "#3A2218", "#3A2218", "#5C3626", "#5C3626", "#5C3626"],
        },
        # (cyan: the teal ramp out from the screen on the carpet; on the wood a teal band and a
        # pale teal one, never the chalky grey #677072; on the rug the red goes to warm and then
        # cool greys, the screen's light washing it out, never the way on's violet)
        "cyan": {
            "#1E2230": ["#1B2E38", "#213845", "#284350", "#2D4A54", "#315E70", "#3B6379"],
            "#2B3140": ["#213845", "#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D"],
            "#14121C": ["#14121C", "#15242D", "#1B2E38", "#213845", "#284350", "#2D4A54"],
            # (floor 7's gate round 2: "the cyan pool turns the rug's crimson border into a hard grey
            # strip with vertical ends, an olive band at the desk's feet": the rug keeps its own
            # colours in the pool's three outer steps, so its washed part is the pool's rounder middle,
            # stepping out from the desk's foot; the gold thread goes to a pale brass, never olive)
            "#5A1A26": ["#5A1A26", "#5A1A26", "#5A1A26", "#4B3F3A", "#4B3F3A", "#53595E"],
            "#9E2A36": ["#9E2A36", "#9E2A36", "#9E2A36", "#7A4A3A", "#7A4A3A", "#6C5949"],
            "#72301A": ["#72301A", "#72301A", "#72301A", "#6C5949", "#6C5949", "#677072"],
            "#8A6A10": ["#8A6A10", "#8A6A10", "#8A6A10", "#937A5D", "#937A5D", "#C8B48E"],
            # (floor 7's gate round 2: "hard cyan wall halos": on the wood the teal a step darker,
            # its outer band close to the panelling's value, so a halo reads as light on the wood)
            "#5C3626": ["#2D4A54", "#2D4A54", "#2D4A54", "#3B6379", "#3B6379", "#3B6379"],
            "#4B3F3A": ["#2D4A54", "#2D4A54", "#2D4A54", "#3B6379", "#3B6379", "#3B6379"],
            "#86523A": ["#3B6379", "#3B6379", "#3B6379", "#5F828D", "#5F828D", "#5F828D"],
            "#3A2218": ["#3A2218", "#3A2218", "#1B2E38", "#2D4A54", "#2D4A54", "#2D4A54"],
            # (floor 7's gate round 2: "a hard-edged grey-violet rectangle on the skirting under every
            # lit wall piece": the skirting's wood keeps its tone in the pool's two outer steps and
            # takes the teal's darks in its middle, so the lit part is narrower than the halo, its ends
            # stepped)
            "#282419": ["#282419", "#282419", "#1B2E38", "#1B2E38", "#213845", "#284350"],
        },
    },
}

# Phase 2 (the gate of floor 2: "the dark band is a field of dither"): in a department the dark
# band's steps are flat with a seam of a pixel or two (dark_seam, the share of a step's span the
# ordered pattern takes; the Helpdesk's 0.3 is a band of 6-8 pixels, teal on teal). The band's
# edge still shifts per tile (geo dark[3]).
# Round 2 ("dither shows as a wide band at the side doors' glow and as a stepped line round the
# room"; "screen pools too faint at 1x"): every seam of a department's light two or three pixels
# wide (a level band of +-0.012 at each step), the dark band's nearly none, and the screens' pools
# stronger, so a pool is two or three flat bands that read at 1x.
THIN = [[round(t - 0.012, 3), round(t + 0.012, 3)] for t in LIGHT_STEPS]
LOOK_GEO = {look: {"dark_seam": 0.02, "seams": {h: THIN for h in HUES}, "wall_seams": {h: THIN for h in HUES},
                   "pool": {"cyan": [40.0, 18.0, 0.45, 1.0], "amber": [44.0, 20.0, 0.5, 1.0], "violet": [40.0, 18.0, 0.3, 1.0], "pink": [40.0, 18.0, 0.5, 1.0]},
                   "prop_halo": {"cyan": [36.0, 26.0, 0.48, 1.0], "amber": [36.0, 24.0, 0.42, 1.0], "violet": [36.0, 26.0, 0.42, 1.0], "pink": [36.0, 26.0, 0.42, 1.0]},
                   "shade_hard": 1.0,
                   # (round 3: no lifted oval in the middle, its rim cut through tiles like a spot
                   # light; the middle's whole tiles are lighter in the base, build.py)
                   "lift": [14.0, 0.0, 0.34],
                   # (floor 3's gate, round 3: the band round the walls is whole tiles, about one
                   # deep, its edge along the joints and shifted per tile; no arc, no dither)
                   "dark_tile": 1.0, "dark": [36.0, 30.0, 1.1, 0.06],
                   # (floor 4's gate: a beam's end and its edge in a seam of two or three pixels,
                   # not a fringe of dither: the falloffs end steeply)
                   "falloff": [[0, 0.9], [9, 0.84], [15, 0.72], [48, 0.43], [60, 0.29], [100, 0.08], [103, 0.0]],
                   "falloff_side": [[0, 0.6], [7, 0.43], [15, 0.29], [22, 0.08], [24, 0.0], [25, 0.0], [26, 0.0]],
                   "edge": [[0, 0.0], [2, 0.08], [9, 0.29], [15, 0.43], [18, 0.72], [21, 0.84], [22, 1.0]]}
            for look in ("open", "hr", "marketing", "service", "server", "board")}
for _look in LOOK_GEO:
    LOOK_GEO[_look]["dark_seam"] = 0.001
# (floor 5's gate round 1: the dark band along the walls read as a hard near-black frame one
# tile wide; on floors 5-7 its peak is lower, so the band is a step or two in close tones, its edge
# still along the joints and shifted per tile)
for _look in ("service", "server", "board"):
    LOOK_GEO[_look]["dark"] = [36.0, 30.0, 0.8, 0.1]
# (floor 5's gate round 2: "the light pools are flat one-tone decals, rugs; the wall dashboard
# casts a detached half-disc at the skirting"): Service's pools are deeper and narrower (about a
# screen and a half wide) and stronger at their source, so the stepped ramps above show three or
# four bands from the furniture's foot outwards; a wall piece's pool begins on the skirting right
# under its halo (`hang_pool`: pixels above the floor's first row where its light starts, its
# middle there), so the light runs from the halo over the skirting onto the floor.
LOOK_GEO["service"]["pool"] = {"cyan": [28.0, 26.0, 0.68, 1.0], "amber": [26.0, 22.0, 0.62, 1.0],
                               "violet": [28.0, 26.0, 0.5, 1.0], "pink": [28.0, 26.0, 0.5, 1.0]}
LOOK_GEO["service"]["hang_pool"] = 7.0
# (floor 6's gate round 1: "the server room barely glows on the floor: a small flat half-oval under
# each cart, one step, no seam; darker and flatter than floor 5": the server room's pools are
# Service's, deep and stepped, and its wall pieces' pools begin on the skirting)
LOOK_GEO["server"]["pool"] = dict(LOOK_GEO["service"]["pool"])
LOOK_GEO["server"]["hang_pool"] = 7.0
# (and the seams of its cyan and amber a little wider than the other departments': three pixels of
# the ordered pattern between two close steps of a pool, so its bands read as a falloff, not as
# the rings of a target)
LOOK_GEO["service"]["seams"] = dict(LOOK_GEO["service"]["seams"])
LOOK_GEO["server"]["seams"] = dict(LOOK_GEO["server"]["seams"])
for _h in ("cyan", "amber"):
    LOOK_GEO["service"]["seams"][_h] = [[round(t - 0.03, 3), round(t + 0.03, 3)] for t in LIGHT_STEPS]
    LOOK_GEO["server"]["seams"][_h] = LOOK_GEO["service"]["seams"][_h]
# (floor 7's gate round 1: the board takes Service's stepped pools, its hang_pool and its wider
# seams on the floor; on the back wall its halos are two flat steps with no dithered seam ("an
# opaque grey disc with a checkered dot-mesh edge"), and the wall halo behind a screen is a little
# smaller, so the two bands read round the screen and not as a disc behind a desk)
LOOK_GEO["board"]["pool"] = dict(LOOK_GEO["service"]["pool"])
LOOK_GEO["board"]["hang_pool"] = LOOK_GEO["service"]["hang_pool"]
LOOK_GEO["board"]["seams"] = dict(LOOK_GEO["service"]["seams"])
LOOK_GEO["board"]["wall_seams"] = {h: [[round(t - 0.0005, 4), round(t + 0.0005, 4)] for t in LIGHT_STEPS] for h in HUES}
LOOK_GEO["board"]["wall_halo"] = [36.0, 20.0, 0.6, 1.0]
# (floor 7's gate round 2: "screen halos are opaque flat ovals with stepped rims, plates behind the
# screens"): on the panelling a screen's halo is a glow round its frame [half width, half height,
# reach, peak], its two steps a band each round the screen, the joints showing through; the floor's
# amber seams narrow, so the lamp's cone is flat warm steps, not a grainy wedge
LOOK_GEO["board"]["wall_halo_box"] = {"cyan": [10.0, 7.0, 6.0, 0.7]}
LOOK_GEO["board"]["seams"]["amber"] = THIN
# (HR: the white and red screen gives no pool on the carpet: a tan one read as dirt)
LOOK_GEO["hr"]["no_pool"] = ["props/screen-sus.png", "props/screen-sus-hit1.png", "props/screen-sus-hit2.png"]

# What glows in the kit: picture -> its screens [x, y, hue, strength], pixels from the top left
# of the picture as it is drawn unmirrored. Found by eye on the kit's contact sheet. A piece
# whose monitor we see from behind (desk-back, workstation-back: they stand against the front
# wall and face it) has no screen here: its light falls where we do not look, and a glow without
# a source read as an error (the gate's round 5).
SCREENS = {
    "room/desk.png": [[18, 14, "cyan", 1.0]],
    "room/desk-b.png": [[18, 15, "amber", 1.0]],
    "room/workstation.png": [[21, 14, "cyan", 1.0], [84, 14, "amber", 1.0]],
    "props/crt.png": [[28, 17, "cyan", 1.0]], "props/crt-fruit.png": [[28, 17, "cyan", 0.8]],
    "props/crt-pane.png": [[28, 17, "cyan", 1.0]], "props/crt-penguin.png": [[28, 17, "cyan", 0.7]],
    "props/screen.png": [[28, 12, "cyan", 1.0]], "props/screen-fruit.png": [[28, 12, "cyan", 0.8]],
    "props/screen-pane.png": [[28, 12, "cyan", 1.0]], "props/screen-penguin.png": [[28, 12, "cyan", 0.7]],
    "props/screen-sus.png": [[28, 13, "amber", 0.9]], "props/screen-hidden.png": [[28, 13, "cyan", 1.0]],
    "props/tower.png": [[38, 21, "cyan", 1.0]], "props/tower-fruit.png": [[38, 21, "cyan", 0.8]],
    "props/tower-pane.png": [[38, 21, "cyan", 1.0]], "props/tower-penguin.png": [[38, 21, "cyan", 0.7]],
    "props/terminal.png": [[18, 13, "cyan", 0.7]], "props/terminal-b.png": [[12, 22, "cyan", 0.8]],
    "props/terminal-c.png": [[17, 7, "cyan", 0.7]],
    # (phase 2: a department's own furniture; the open plan's bench island, three monitors, and
    # its row of hot desks, four laptops, a little dimmer)
    "room/open/workstation.png": [[19, 18, "cyan", 0.9], [56, 18, "cyan", 0.9], [94, 18, "cyan", 0.9]],
    "room/open/meeting-table.png": [[15, 28, "cyan", 0.6], [45, 28, "cyan", 0.6], [76, 28, "cyan", 0.6], [107, 28, "cyan", 0.6]],
    # (phase 3, floors 5-7: the departments' own pieces; positions by eye on the kit's sheet)
    "room/service/workstation.png": [[27, 15, "cyan", 0.9], [85, 15, "cyan", 0.9]],
    "room/service/copier-station.png": [[96, 14, "cyan", 0.6]],
    "room/service/planter.png": [[25, 12, "cyan", 0.8]],
    "room/service/desk.png": [[20, 10, "cyan", 1.0]],
    "room/service/desk-b.png": [[40, 10, "amber", 0.9]],
    # (floor 5's gate round 2: "the back-wall ticket kiosks' bright screens cast no light; normal
    # rooms lack one strong glowing source": the kiosk of the back-wall row is the room's focal
    # light; a fifth number is the length of the cone it throws on the floor, as the way on's beam)
    "room/service/set.png": [[18, 8, "cyan", 0.8, 100]],
    # (floor 6's gate round 1: "the rack pairs with LED rows cast nothing": each rack's front of
    # status lights throws a faint cool strip on the floor in front of its foot, two pools side by
    # side; the open cabinets' units a fainter one; the console of the set piece is the room's focal
    # light, a cone as Service's kiosk throws)
    "room/server/workstation.png": [[24, 50, "cyan", 0.6], [78, 50, "cyan", 0.6]],
    "room/server/workstation-back.png": [[24, 50, "cyan", 0.4], [78, 50, "cyan", 0.4]],
    "room/server/set.png": [[18, 5, "cyan", 0.8, 100]],
    "room/server/meeting-table.png": [[40, 8, "cyan", 0.8], [61, 6, "cyan", 0.8], [82, 8, "cyan", 0.8]],
    "room/server/copier-station.png": [[40, 29, "cyan", 0.4]],
    "room/server/planter.png": [[26, 10, "cyan", 0.4]],
    "room/server/cabinet.png": [[14, 22, "cyan", 0.4]],
    "room/server/copier.png": [[37, 19, "cyan", 0.5]],
    "room/server/desk.png": [[20, 10, "cyan", 1.0]],
    "room/server/desk-b.png": [[22, 11, "amber", 1.0]],
    # (floor 7's gate round 2: "the desk lamp drops an olive stain in front of the desk with no
    # source in sight": a desk lamp's fifth number is -1, it lights the desk top and throws no pool)
    "room/board/workstation.png": [[82, 8, "cyan", 0.8], [33, 6, "amber", 0.9, -1]],
    "room/board/workstation-back.png": [[96, 6, "amber", 0.9, -1]],
    "room/board/desk.png": [[27, 11, "cyan", 1.0]],
    "room/board/desk-b.png": [[16, 12, "amber", 1.0, -1]],
    # (floor 7's gate round 1: "give the room a focal light": the standing lamp of every board
    # room's back-wall row, its lit shade throwing a warm cone, as Service's kiosk throws a cyan one)
    # (round 2: "the cone starts at the lamp's foot, a spotlight in the pedestal; muddy in its first
    # third": a sixth number, its half width where it meets the floor, and a little stronger)
    "room/board/lamp.png": [[8, 9, "amber", 1.15, 110, 11]],
    # (phase 3: Marketing's white double hot desk, two slim monitors)
    "room/marketing/workstation.png": [[31, 13, "cyan", 0.9], [83, 13, "cyan", 0.9]],
    "room/marketing/desk.png": [[27, 12, "cyan", 1.0]], "room/marketing/desk-b.png": [[27, 12, "cyan", 1.0]],
    # (the canteen's counter: its warm lamp over the trays)
    "props/counter.png": [[48, 16, "amber", 0.8]],
}
# A hit stage or a lit look glows as its own picture does.
ALIAS = {"-hit1": "", "-hit2": "", "-lit": ""}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float64)


def lab(c):
    c = np.asarray(c, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PL = lab(PAL)
# (the colours before the pink floor tones of issue #170: what every row but pink may blend to)
OLD = np.arange(len(PAL)) < 103


def nearest(c, keep):
    d = ((PL - lab(c)) ** 2).sum(-1)
    d[~keep] = 1e18
    return int(d.argmin())


def table(look: str = "") -> dict:
    """{row name: [[palette index per palette colour] per step]}; `look`: a department's (LOOK_RAMPS over RAMPS)."""
    out = {}
    for name, base_ramps in RAMPS.items():
        ramps = dict(base_ramps)
        if look:
            ramps.update(LOOK_RAMPS[look].get(name, {}))
        n = len(DARK_STEPS) if name == "dark" else len(LIGHT_STEPS)
        rows = []
        for k in range(n):
            row = []
            for i, h in enumerate(HEX):
                if h in ramps:
                    assert len(ramps[h]) == n, (name, h)
                    row.append(HEX.index(ramps[h][k]))
                elif name == "dark":
                    row.append(nearest(PAL[i] * DARK_MUL[k], (PL[:, 0] <= PL[i, 0] + 0.01) & OLD))
                else:
                    a = LIGHT_MIX[k]
                    # (code review H1: the two pink floor tones (#170) are pink's only; every other
                    # row blends to the first 103 colours, so floors 1-4 keep their light exactly)
                    keep = PL[:, 0] >= PL[i, 0] - 0.01
                    row.append(nearest(PAL[i] * (1 - a) + rgb(HUES[name]) * a, keep if name == "pink" else keep & OLD))
            rows.append(row)
        out[name] = rows
    return out


def pieces() -> dict:
    """Per kit picture: its screens and the span of its feet (first and last solid column of its
    lowest four rows, and how many rows of the picture are empty under them)."""
    out = {}
    # (phase 2: a department's own furniture, room/<look>/<piece>.png; not its bases)
    looks = [f"room/{d.name}" for d in sorted((OUT / "room").iterdir()) if d.is_dir()]
    # (phase 3: a department's own computers and terminal, props/<look>/, their screens as the
    # things build found them, art/stylea/things/screens-looks.json)
    looks += [f"props/{d.name}" for d in sorted((OUT / "props").iterdir()) if d.is_dir()]
    sl = HERE.parent / "things" / "screens-looks.json"
    screens = dict(SCREENS)
    if sl.exists():
        screens.update(json.loads(sl.read_text()))
    for folder in ["room", "props"] + looks:
        for p in sorted((OUT / folder).glob("*.png")):
            # (phase 3, code review 2 L9: a department's wall pieces, hang-*.png and wall-a*.png,
            # are drawn on the wall and lit by hangings.json; no piece entry is read for them)
            if p.name.startswith(("base", "front-wall", "inner-", "hang-", "wall-a")):
                continue
            rel = f"{folder}/{p.name}"
            a = np.asarray(Image.open(p).convert("RGBA"))
            if a.shape[1] >= 640 or not (a[..., 3] > 0).any() or (a[..., 3] > 0).all():
                continue
            solid = a[..., 3] > 0
            bot = int(np.where(solid.any(1))[0].max())
            xs = np.where(solid[max(0, bot - 3):bot + 1].any(0))[0]
            e = {"size": [a.shape[1], a.shape[0]], "foot": [int(xs.min()), int(xs.max()) + 1, a.shape[0] - 1 - bot]}
            key = rel
            for suffix in ALIAS:
                key = key.replace(suffix + ".png", ".png")
            if key in screens:
                e["screens"] = screens[key]
            out[rel] = e
    return out


def main() -> None:
    t = table()
    data = {
        "_doc": "Style A's room light (art/stylea/room/light.py writes this file; game/stylea/glow_view.gd reads it). rows: per kind of light and per step, the palette index every palette colour becomes. pieces: per kit picture its size, the span of its feet [x0, x1, empty rows under them] and its screens [x, y, hue, strength]. geo: the light's own numbers (light.py GEO).",
        "light_steps": LIGHT_STEPS, "dark_steps": DARK_STEPS, "geo": GEO, "hues": list(HUES), "rows": t, "pieces": pieces(),
    }
    # (phase 2: a department's own table; game/stylea/glow_view.gd swaps it in on that department's floors)
    data["looks"] = {look: table(look) for look in LOOK_RAMPS}
    # (the dark band's seam per department: a pixel or two between flat steps, LOOK_GEO)
    data["look_geo"] = LOOK_GEO
    for look in LOOK_GEO:
        f = HERE / f"lights-{look}.json"
        if f.exists():
            LOOK_GEO[look]["base_lights"] = json.loads(f.read_text())
    (OUT / "room" / "light.json").write_text(json.dumps(data, separators=(",", ":")).replace('},"', '},\n"').replace(']],"', ']],\n"') + "\n")
    print(f"light.json: {sum(len(v) for v in t.values())} rows, {len(data['pieces'])} pieces")
    if "--check" in sys.argv:
        CHECK.mkdir(exist_ok=True)
        (CHECK / ".gdignore").touch()
        import light_check
        light_check.run(t, data, CHECK)


# Phase 4: the light tables of floors 8-10 (cloud, upper, roof) register here.
sys.path.insert(0, str(HERE))
import light_p4  # noqa: E402
light_p4.register(sys.modules[__name__])


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()
