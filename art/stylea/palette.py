#!/usr/bin/env python3
"""Style A's master palette: 105 colours, one file, the same for every sprite, room and screen.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/palette.py

Writes art/stylea/palette.json (the colours, with a name per ramp), themes/b_helpdesk/stylea/palette.png
(105 x 1, the palette as a picture) and themes/b_helpdesk/stylea/palette-lut.png (the look-up
the game's screen pass reads: 64 x 64 x 64 RGB cells laid out 4096 x 64, each holding the nearest
palette colour in Lab; a cell that holds a palette colour maps to it, so art on the palette passes
unchanged). docs/reference/style-a.md says how the palette was chosen.

The palette has five parts, in this order (the first 103 are the sprites' colours; the two pink floor
tones of part 5 are the room light's only):
1. ANCHORS: the theme's 22 colour tokens (theme.json `palette`): the HUD, the effects and the
   statuses are written in them, so they are in the palette exactly.
2. RAMPS: hand-picked ramps for what style frame A does not show but the game needs (greens for
   plants and uptime, reds for hearts and alerts, blues for screens and the firewall, yellows,
   two skin ramps, a white).
3. FRAME: the rest, found on style frame A and the slice's figure sheets (k-means in Lab from a
   median-cut start, no RNG), keeping only colours at least MIN_DE away from everything already in.
   These three parts are the first 96 colours (phase 1): they and their order never change.
4. LIGHT (phase 1c, issue #163): seven in-between tones the room's light needs, appended, measured
   on style frame A: what the floor's teal becomes under the violet of the way on (three steps)
   and under an amber screen (two), the back wall's mid tone, and a floor dark between the two
   darkest teals. New colours are only ever appended, so every picture made on the palette stays
   on it.
5. Phase 3 (issue #170): two pink floor tones, so a pink light (Marketing's neon heart) tints the
   floor in its own hue instead of a dot pattern or the violet beam's tones.
"""
import json
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
THEME = ROOT / "themes" / "b_helpdesk"
OUT = THEME / "stylea"
BASE_N = 96
MIN_DE = 5.5

RAMPS = {
    "ink": ["#0B0E14", "#14121C"],
    "white": ["#FFFFFF", "#DCE6EC"],
    "green": ["#16382B", "#22603A", "#3C9A48", "#9BE564", "#D6F5A0"],
    "red": ["#5A1A26", "#9E2A36", "#E5484D", "#FF8A7A"],
    "blue": ["#18305C", "#2458A6", "#4DA3FF", "#A8D8FF"],
    "yellow": ["#8A6A10", "#D9A51E", "#FFD84A", "#FFF2A8"],
    "cyan": ["#0C5F6B", "#12A5B0", "#2DE2C4", "#A8F0FF"],
    "pink": ["#7A1848", "#C22670", "#FF2E88", "#FF8CC0", "#FFD0E4"],
    "violet": ["#24163F", "#3F2578", "#6B3FD8", "#B14DFF", "#D9B0FF"],
    "orange": ["#8A3A0C", "#D9621A", "#FF9F1C", "#FFC56B"],
    "skin_light": ["#7A4A3A", "#B8765A", "#E0A07A", "#F6C8A0", "#FFE4C8"],
    "skin_dark": ["#3A2218", "#5C3626", "#86523A", "#AE7450"],
    "olive": ["#4A5220", "#A8B34A"],
    # The frame's own floor and wall: slate going to teal (measured on the frame).
    "teal": ["#0E1B23", "#15242D", "#213845", "#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
}

# Appended after the first 96 (part 4 above), each with the place on style frame A it was measured
# at (medians of a 7 x 7 patch in a tile's inside, frame pixels):
LIGHT = {
    # The violet beam on the floor: its far end (672,392: #3F4C67; 568,350: #42466C), its middle
    # (592,300: #654D8E; 640,300: #5F498A) and the tiles next to the sill (672,236: #9555C0).
    "light_violet": ["#3D4768", "#624C8C", "#9558C0"],
    # An amber screen's pool on the floor (390,600: #3E4F51) and its inside (420,610: #585851),
    # taken a touch warmer so that they stay apart from the teal bevel #2D4A54 and the grey #53595E.
    "light_amber": ["#3F4D4A", "#5A5C50"],
    # The back wall's own mid tone (300,90 and 500,100: #5A6D74).
    "light_wall": ["#5B6D74"],
    # The floor between its two darkest teals (#15242D and #213845): the soft edge of the dark.
    "light_floor": ["#1B2E38"],
    # Phase 3 (issue #170): a pink sign's pool on a teal floor: Marketing's tile #213845 with 26 and
    # 38 per cent of the enemy pink #FF2E88 (dE 10.7 from the plum #483B58, 14.1 from #7A1848), dark
    # floor tints a step over the tile, never the shots' pink (AGENTS.md rule 8).
    "light_pink": ["#5B3556", "#75345E"],
}
N = BASE_N + sum(len(v) for v in LIGHT.values())


def hexes(cs):
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in cs], np.float64)


def lab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def frame_colours(n):
    """Candidate colours from style frame A and the slice's figure sheets, most used first."""
    px = [np.asarray(Image.open(ROOT / "docs/images/art-overhaul/frame-a-pixel-office.jpg").convert("RGB")).reshape(-1, 3)[::23]]
    for fig in ("hero", "klant", "stagiair", "pm"):
        a = np.asarray(Image.open(THEME / "slice" / "a" / f"{fig}.png").convert("RGBA")).reshape(-1, 4)
        a = a[a[:, 3] > 0][:, :3]
        # (figures are few pixels against a room: count them twenty times)
        px.append(np.repeat(a, 6, axis=0))
    px = np.concatenate(px)
    q = Image.fromarray(px.reshape(1, -1, 3).astype(np.uint8)).quantize(n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette()[: n * 3], np.float64).reshape(-1, 3)
    L = lab(px[::3])
    rgb = px[::3].astype(np.float64)
    count = np.zeros(len(pal))
    for _ in range(10):
        idx = np.concatenate([((L[s:s + 20000, None, :] - lab(pal)[None]) ** 2).sum(-1).argmin(1) for s in range(0, len(L), 20000)])
        for k in range(len(pal)):
            m = idx == k
            count[k] = m.sum()
            if m.any():
                pal[k] = rgb[m].mean(0)
    return np.round(pal[np.argsort(-count)])


def main():
    theme = json.loads((THEME / "theme.json").read_text())["palette"]
    names, cols = [], []

    def add(name, rgb, force=False):
        rgb = np.asarray(rgb, np.float64)
        if cols:
            d = np.sqrt(((lab(np.array(cols)) - lab(rgb)) ** 2).sum(-1)).min()
            if d < (0.5 if force else MIN_DE):
                return False
        names.append(name)
        cols.append(rgb)
        return True

    for k, v in theme.items():
        add("token:" + k, hexes([v])[0], True)
    for ramp, cs in RAMPS.items():
        for i, c in enumerate(hexes(cs)):
            add(f"{ramp}:{i}", c, True)
    for c in frame_colours(160):
        if len(cols) >= BASE_N:
            break
        add("frame", c)
    if len(cols) != BASE_N:
        raise SystemExit(f"{len(cols)} colours, {BASE_N} wanted (change MIN_DE)")
    for ramp, cs in LIGHT.items():
        for i, c in enumerate(hexes(cs)):
            if not add(f"{ramp}:{i}", c, True):
                raise SystemExit(f"{ramp}:{i} is a colour the palette has already")
    last = np.array(cols[BASE_N:])
    rest = np.array(cols[:BASE_N])
    for k, c in enumerate(last):
        others = np.concatenate([rest, np.delete(last, k, 0)])
        d = np.sqrt(((lab(others) - lab(c)) ** 2).sum(-1))
        print(f"  {names[BASE_N + k]} #%02X%02X%02X: nearest other colour #%02X%02X%02X at dE {d.min():.1f}" % (*c.astype(int), *others[d.argmin()].astype(int)))
    pal = np.array(cols).astype(np.uint8)
    (HERE / "palette.json").write_text(json.dumps({
        "_doc": "Style A's master palette (art/stylea/palette.py writes this file; docs/reference/style-a.md). %d colours: the theme's tokens, the hand ramps, the colours of style frame A (the first 96, which never change), then the in-between tones of the room's light." % N,
        "colors": ["#%02X%02X%02X" % tuple(c) for c in pal], "names": names}, indent=1) + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pal.reshape(1, N, 3)).save(OUT / "palette.png")
    # The look-up: every cell of 4 values per channel (its middle) to its nearest palette colour.
    g = (np.arange(64) * 4 + 2).astype(np.float64)
    r, gg, b = np.meshgrid(g, g, g, indexing="ij")
    cells = np.stack([r, gg, b], -1).reshape(-1, 3)
    pl = lab(pal)
    idx = np.concatenate([((lab(cells[s:s + 4096])[:, None, :] - pl[None]) ** 2).sum(-1).argmin(1) for s in range(0, len(cells), 4096)])
    # Laid out x = r + 64 * b, y = g.
    lut = np.zeros((64, 4096, 3), np.uint8)
    ri, gi, bi = [a.reshape(-1).astype(int) for a in np.meshgrid(np.arange(64), np.arange(64), np.arange(64), indexing="ij")]
    lut[gi, ri + 64 * bi] = pal[idx]
    own = {}
    for k, c in enumerate(pal):
        cell = tuple(int(v) // 4 for v in c)
        if cell in own:
            raise SystemExit(f"{names[own[cell]]} and {names[k]} share a look-up cell")
        own[cell] = k
        lut[cell[1], cell[0] + 64 * cell[2]] = c
    Image.fromarray(lut).save(OUT / "palette-lut.png")
    print(f"{N} colours; anchors {len(theme)}, ramps {sum(len(v) for v in RAMPS.values())}, frame {names.count('frame')}, light {N - BASE_N}")


if __name__ == "__main__":
    main()
