#!/usr/bin/env python3
"""Style A's room light as data: themes/b_helpdesk/stylea/room/light.json.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/room/light.py [--check]

The screen's last pass sends every pixel to the nearest of the 96 palette colours, so a light that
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
All 96 colours are in use by style A pictures (counted 28 Dec 2026), so no colour was replaced:
the ramps use what the palette has (the slate #3A3F4E as the first hint of violet or amber on
teal, the frame's own muted purples #483B58 and #75617F for the beam's far end).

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
DARK_STEPS = [0.2, 0.45, 0.7, 0.9]
HUES = {"violet": "#C860E8", "amber": "#E0A050", "cyan": "#4FC3D9"}
# The blend a colour without a ramp of its own gets, per step.
LIGHT_MIX = [0.05, 0.11, 0.19, 0.3, 0.45, 0.62]
DARK_MUL = [0.93, 0.8, 0.68, 0.5]

# The room's materials: colour -> what it becomes at steps 1..n.
RAMPS = {
    "dark": {
        "#284350": ["#284350", "#213845", "#213845", "#15242D"],   # tile
        "#2D4A54": ["#284350", "#213845", "#213845", "#15242D"],   # its bevel
        "#213845": ["#213845", "#213845", "#15242D", "#0E1B23"],   # grain, cracks
        "#15242D": ["#15242D", "#15242D", "#0E1B23", "#0E1B23"],   # joint
        "#6A7182": ["#56607A", "#56607A", "#415161", "#2B3140"],   # wall
        "#677072": ["#53595E", "#53595E", "#415161", "#2B3140"],   # worn plaster
        "#828C91": ["#6A7182", "#56607A", "#415161", "#2B3140"],   # the light line
        "#56607A": ["#415161", "#415161", "#3A3F4E", "#2B3140"],   # the wall's shade under the ceiling
        "#53595E": ["#53595E", "#415161", "#415161", "#2B3140"],
        "#415161": ["#415161", "#3A3F4E", "#2B3140", "#1E2230"],   # wall shade
        "#3A3F4E": ["#3A3F4E", "#2B3140", "#2B3140", "#1E2230"],   # skirting
        "#2B3140": ["#2B3140", "#1E2230", "#1E2230", "#14121C"],   # its foot
        "#0E1B23": ["#0E1B23"] * 4,
    },
    "violet": {
        "#284350": ["#3A3F4E", "#483B58", "#483B58", "#75617F", "#B14DFF", "#D9B0FF"],
        "#2D4A54": ["#3A3F4E", "#483B58", "#483B58", "#75617F", "#B14DFF", "#D9B0FF"],
        "#213845": ["#2B3140", "#3A3F4E", "#3A3F4E", "#75617F", "#B14DFF", "#D9B0FF"],
        "#15242D": ["#1E2230", "#24163F", "#24163F", "#3F2578", "#6B3FD8", "#B14DFF"],
        "#0E1B23": ["#0E1B23", "#1E2230", "#24163F", "#24163F", "#3F2578", "#6B3FD8"],
        "#56607A": ["#56607A", "#75617F", "#75617F", "#75617F", "#B14DFF", "#D9B0FF"],
        "#53595E": ["#53595E", "#75617F", "#75617F", "#75617F", "#B14DFF", "#D9B0FF"],
        "#6A7182": ["#6A7182", "#75617F", "#75617F", "#B14DFF", "#D9B0FF", "#D9B0FF"],
        "#677072": ["#677072", "#75617F", "#75617F", "#B14DFF", "#D9B0FF", "#D9B0FF"],
        "#415161": ["#415161", "#483B58", "#483B58", "#75617F", "#75617F", "#B14DFF"],
        "#3A3F4E": ["#3A3F4E", "#483B58", "#483B58", "#75617F", "#B14DFF", "#D9B0FF"],
        "#2B3140": ["#2B3140", "#302A2F", "#24163F", "#3F2578", "#6B3FD8", "#B14DFF"],
    },
    "amber": {
        "#284350": ["#2D4A54", "#53595E", "#6C5949", "#937A5D", "#C89440", "#E9C46A"],
        "#2D4A54": ["#2D4A54", "#53595E", "#6C5949", "#937A5D", "#C89440", "#E9C46A"],
        "#213845": ["#284350", "#3A3F4E", "#53595E", "#937A5D", "#C89440", "#E9C46A"],
        "#15242D": ["#15242D", "#1E2230", "#2B3140", "#3A3F4E", "#6C5949", "#8D6036"],
        "#0E1B23": ["#0E1B23", "#15242D", "#1E2230", "#2B3140", "#4B3F3A", "#6C5949"],
        "#56607A": ["#677072", "#677072", "#828C91", "#937A5D", "#C89440", "#E9C46A"],
        "#53595E": ["#677072", "#677072", "#828C91", "#937A5D", "#C89440", "#E9C46A"],
        "#6A7182": ["#828C91", "#828C91", "#937A5D", "#C89440", "#E9C46A", "#E9C46A"],
        "#677072": ["#828C91", "#828C91", "#937A5D", "#C89440", "#E9C46A", "#E9C46A"],
        "#415161": ["#415161", "#53595E", "#53595E", "#677072", "#937A5D", "#C89440"],
        "#3A3F4E": ["#3A3F4E", "#4B3F3A", "#4B3F3A", "#6C5949", "#937A5D", "#C89440"],
        "#2B3140": ["#2B3140", "#302A2F", "#302A2F", "#4B3F3A", "#6C5949", "#8D6036"],
    },
    "cyan": {
        "#284350": ["#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB", "#A8F0FF"],
        "#2D4A54": ["#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB", "#A8F0FF"],
        "#213845": ["#284350", "#2D4A54", "#315E70", "#5F828D", "#85A2AB", "#A8F0FF"],
        "#15242D": ["#15242D", "#213845", "#284350", "#315E70", "#3B6379", "#5F828D"],
        "#0E1B23": ["#0E1B23", "#15242D", "#213845", "#284350", "#315E70", "#3B6379"],
        "#56607A": ["#56607A", "#5F828D", "#5F828D", "#85A2AB", "#99AFBA", "#A8F0FF"],
        "#53595E": ["#53595E", "#5F828D", "#5F828D", "#85A2AB", "#99AFBA", "#A8F0FF"],
        "#6A7182": ["#5F828D", "#5F828D", "#85A2AB", "#99AFBA", "#A8F0FF", "#A8F0FF"],
        "#677072": ["#5F828D", "#5F828D", "#85A2AB", "#99AFBA", "#A8F0FF", "#A8F0FF"],
        "#415161": ["#415161", "#3B6379", "#3B6379", "#5F828D", "#85A2AB", "#99AFBA"],
        "#3A3F4E": ["#3A3F4E", "#415161", "#3B6379", "#5F828D", "#85A2AB", "#99AFBA"],
        "#2B3140": ["#2B3140", "#213845", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
    },
}

# What glows in the kit: picture -> its screens [x, y, hue, strength], pixels from the top left
# of the picture as it is drawn unmirrored. `back`: we see the monitor's back (it faces the wall
# behind us): only a small glow round it. Found by eye on the kit's contact sheet.
SCREENS = {
    "room/desk.png": [[18, 14, "cyan", 1.0]],
    "room/desk-b.png": [[18, 15, "amber", 1.0]],
    "room/desk-back.png": [[29, 9, "amber", 0.7]],
    "room/workstation.png": [[21, 14, "cyan", 1.0], [84, 14, "amber", 1.0]],
    "room/workstation-back.png": [[33, 10, "cyan", 0.7], [91, 10, "amber", 0.7]],
    "props/crt.png": [[28, 17, "cyan", 1.0]], "props/crt-fruit.png": [[28, 17, "cyan", 0.8]],
    "props/crt-pane.png": [[28, 17, "cyan", 1.0]], "props/crt-penguin.png": [[28, 17, "cyan", 0.7]],
    "props/screen.png": [[28, 12, "cyan", 1.0]], "props/screen-fruit.png": [[28, 12, "cyan", 0.8]],
    "props/screen-pane.png": [[28, 12, "cyan", 1.0]], "props/screen-penguin.png": [[28, 12, "cyan", 0.7]],
    "props/screen-sus.png": [[28, 13, "amber", 0.9]], "props/screen-hidden.png": [[28, 13, "cyan", 1.0]],
    "props/tower.png": [[38, 21, "cyan", 1.0]], "props/tower-fruit.png": [[38, 21, "cyan", 0.8]],
    "props/tower-pane.png": [[38, 21, "cyan", 1.0]], "props/tower-penguin.png": [[38, 21, "cyan", 0.7]],
    "props/terminal.png": [[18, 13, "cyan", 0.7]], "props/terminal-b.png": [[12, 22, "cyan", 0.8]],
    "props/terminal-c.png": [[17, 7, "cyan", 0.7]],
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


def nearest(c, keep):
    d = ((PL - lab(c)) ** 2).sum(-1)
    d[~keep] = 1e18
    return int(d.argmin())


def table() -> dict:
    """{row name: [[palette index per palette colour] per step]}."""
    out = {}
    for name, ramps in RAMPS.items():
        n = len(DARK_STEPS) if name == "dark" else len(LIGHT_STEPS)
        rows = []
        for k in range(n):
            row = []
            for i, h in enumerate(HEX):
                if h in ramps:
                    assert len(ramps[h]) == n, (name, h)
                    row.append(HEX.index(ramps[h][k]))
                elif name == "dark":
                    row.append(nearest(PAL[i] * DARK_MUL[k], PL[:, 0] <= PL[i, 0] + 0.01))
                else:
                    a = LIGHT_MIX[k]
                    row.append(nearest(PAL[i] * (1 - a) + rgb(HUES[name]) * a, PL[:, 0] >= PL[i, 0] - 0.01))
            rows.append(row)
        out[name] = rows
    return out


def pieces() -> dict:
    """Per kit picture: its screens and the span of its feet (first and last solid column of its
    lowest four rows, and how many rows of the picture are empty under them)."""
    out = {}
    for folder in ("room", "props"):
        for p in sorted((OUT / folder).glob("*.png")):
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
            if key in SCREENS:
                e["screens"] = SCREENS[key]
            out[rel] = e
    return out


def main() -> None:
    t = table()
    data = {
        "_doc": "Style A's room light (art/stylea/room/light.py writes this file; game/stylea/glow_view.gd reads it). rows: per kind of light and per step, the palette index every palette colour becomes. pieces: per kit picture its size, the span of its feet [x0, x1, empty rows under them] and its screens [x, y, hue, strength].",
        "light_steps": LIGHT_STEPS, "dark_steps": DARK_STEPS, "hues": list(HUES), "rows": t, "pieces": pieces(),
    }
    (OUT / "room" / "light.json").write_text(json.dumps(data, separators=(",", ":")).replace('},"', '},\n"').replace(']],"', ']],\n"') + "\n")
    print(f"light.json: {sum(len(v) for v in t.values())} rows, {len(data['pieces'])} pieces")
    if "--check" in sys.argv:
        CHECK.mkdir(exist_ok=True)
        (CHECK / ".gdignore").touch()
        import light_check
        light_check.run(t, data, CHECK)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()
