#!/usr/bin/env python3
"""v0.16 projectile skins: what the 13 new ranged and thrown items fire or throw
(docs/plans/v0.16.md section 3; the webcam uses the existing beam).

The rules are docs/reference/item-visuals.md and the style guide's (docs/explanation/style-guide-b.md
sections 3 and 4): a small office object on the game grid, pointing right, 12-24 game pixels long,
with the 1 px light `player-shot` rim (#A8F0FF) instead of an ink outline (a light edge is yours, a
dark edge is theirs), never in the enemy's magenta range and never the player orange #FF9F1C.

The maps below are the object without its rim; the build adds the rim (8-neighbour, like the
pencil's) and checks: the length, the height, a closed rim, the colour rules, no two skins alike.

    uv run --quiet --with numpy --with pillow python art/projectiles-v16/build.py

Writes themes/b_helpdesk/projectiles/<name>.png and docs/images/v0.16/projectiles-v16.png (4x and
1x on three floors; the labels are doc text). Our own drawings; no other game's sprites.
"""
import colorsys
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "themes" / "b_helpdesk"
OUT = THEME / "projectiles"
SHEET = REPO / "docs" / "images" / "v0.16" / "projectiles-v16.png"
RIM = (168, 240, 255, 255)   # palette `player-shot`
MIN_LEN, MAX_LEN, MAX_HIGH = 12, 24, 16   # core/item_schema.gd SKIN_MIN_LENGTH / SKIN_MAX_LENGTH

PAL = {
    "p": "#F4F1E8",  # paper
    "q": "#D8D2C4",  # paper in shade
    "s": "#B4AE9E",  # paper's dark edge
    "g": "#A8ACB8",  # a grey line
    "G": "#8C93A3",  # wall grey
    "d": "#56607A",  # carpet slate
    "D": "#3B4558",  # dark slate
    "w": "#FFFFFF",
    "y": "#FBE38A",  # light yellow
    "Y": "#F2C94C",  # yellow
    "z": "#C9962E",  # yellow in shade
    "u": "#A8C2D8",  # light blue
    "b": "#6294C4",  # blue
    "B": "#3D6A9C",  # blue in shade
    "m": "#869CC6",  # Monday's grey-blue
    "c": "#96643C",  # coffee
    "C": "#6E4626",  # coffee in shade
    "e": "#E2D4B4",  # beige
    "E": "#C8B48E",  # desk beige
    "f": "#E6B98A",  # sponge
    "t": "#9BE564",  # a fresh green
    "T": "#5FB04A",
}

# name: the map (the item it belongs to, what it is)
SKINS = {
    "paper-plane": """
pp
qppp
.qpppppp
..qppppppppp
...ssssssssspppp
..qppppppppp
.qpppppp
qppp
pp""",            # b_papieren_vliegtuig: a dart seen from above
    "label-strip": """
YYpppppppppppppp
YYpDDDpDDDDpDDpp
YYpppppppppppppp
zzssssssssssssss""",  # b_labelprinter: a printed strip, the backing still on one end
    "gossip": """
...pppp
.pppppppp..pp
ppggggpppp.ppp
pgppppgpppp.pp
pgpggpgpppp
pgpgppgppp
ppgggggpp..p
.ppppppp
..qqqqq""",         # b_roddelcircuit: a puff of steam with a swirl in it, two wisps behind
    "monday-mail": """
pppppppppppppp
pgppppppppmmmp
ppgppppppgmDmp
pppgppppgppmpp
ppppggggpppppp
pppppppppppppp
pppppppppppppp
qqqqqqqqqqqqqq""",   # b_maandagmail: an envelope, a grey-blue stamp
    "invite": """
.D......D
bDbbbbbbDbbb
bbbbbbbbbbbb
pppppppppppp
pggpggpYYpgp
pggpggpYYpgp
pppppppppppp
pggpggpggpgp
qqqqqqqqqqqq""",    # b_kalenderuitnodiging: a calendar card, one day marked
    "page": """
pppppppppps
ppppppppppps
pggggggggppps
pppppppppppps
pgggggggggpps
pppppppppppps
pggggggpppppp
ppppppppppppp
qqqqqqqqqqqqq""",   # b_printerwachtrij: a sheet with a folded corner
    "receipt": """
.ppppppppppppppppppppp
ppgggpggggpgggpggpgggp
.ppppppppppppppppppppp
qqqqqqqqqqqqqqqqqqqqqq""",  # b_bonnetjesrol: a long strip, torn ends
    "stressball": """
...YYYY
.YYyyYYYY
.YywyYYYYY
YYyYYYYYYY
YYYDYYDYYY
YYYYYYYYYz
YYYDDDDYYz
.YYYYYYYz
.YYYYYzzz
...zzzz""",         # b_stressbal: a yellow ball with a flat face
    "coffee-pod": """
gg
gGccccc
gGccccccc
gGcwccccce
gGcccccccE
gGcccccccE
gGcccccCC
gGCCCCC
gg""",              # b_koffiecups: a pod on its side, the foil lid behind
    "sticky-note": """
yyyyyyyyyy
yYYYYYYYYY
yYYYYYYYYY
yYYgggggYY
yYYYYYYYYY
yYYggggYYY
yYYYYYYYYY
yYYYYYYzzz
yYYYYYYzp
zzzzzzzz""",        # b_plakbriefjes: a note, the corner curling
    "lunchbox": """
.bbbbbbbbbbbb
bbuubbbbbbbbbb
BBBBBBBBBBBBBB
uuuuuuuuuuuuuu
uuuuuuGGuuuuuu
uuuuuuuuuuuuuu
uuuuuuuuuuuuuu
.bbbbbbbbbbbb""",    # b_lunchbakje: a closed box with a blue lid and a clip
    "cake": """
.....y
.....b
.....b
.pppppppppp
pppppppppppp
ppTpppTpppTp
ffffffffffff
pppppppppppp
ffffffffffff
.EEEEEEEEEE""",      # b_verjaardagstaart: a cake with one candle
    "tape-roll": """
...eeee
.eeeeeeee
.eeEGGEee
eeEGDDGEee
eeGDDDDGee
eeGDDDDGee
eeEGDDGEEe
.eeEGGEEE
.eeeeeEEE
...EEEE""",          # b_plakbandrol: a roll of tape, flat on
}
ORDER = ["paper-plane", "label-strip", "gossip", "monday-mail", "invite", "page", "receipt",
         "stressball", "coffee-pod", "sticky-note", "lunchbox", "cake", "tape-roll"]


def rgb(hexa: str):
    return tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5))


def render(art: str) -> Image.Image:
    rows = art.strip("\n").split("\n")
    h, w = len(rows), max(len(r) for r in rows)
    im = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    solid = set()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x + 1, y + 1), rgb(PAL[ch]) + (255,))
                solid.add((x + 1, y + 1))
    for y in range(h + 2):
        for x in range(w + 2):
            if (x, y) not in solid and any((x + dx, y + dy) in solid for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                im.putpixel((x, y), RIM)
    return im


def check(name: str, im: Image.Image) -> list[str]:
    errs = []
    w, h = im.size
    if not MIN_LEN <= w <= MAX_LEN:
        errs.append(f"{w} px long, must be {MIN_LEN}-{MAX_LEN}")
    if h > MAX_HIGH or h > w:
        errs.append(f"{h} px high")
    for y in range(h):
        for x in range(w):
            p = im.getpixel((x, y))
            if p[3] == 0:
                continue
            if p[3] != 255:
                errs.append(f"half-transparent pixel at {x},{y}")
            edge = any(not (0 <= x + dx < w and 0 <= y + dy < h) or im.getpixel((x + dx, y + dy))[3] == 0
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge and p != RIM:
                errs.append(f"open rim at {x},{y}")
            if p[:3] == (20, 18, 28):
                errs.append(f"ink at {x},{y}: a dark edge is the enemy's")
            if p[:3] == (255, 159, 28):
                errs.append(f"the player orange at {x},{y}")
            hue, sat, _val = colorsys.rgb_to_hsv(*(c / 255 for c in p[:3]))
            if sat > 0.2 and (hue * 360 >= 300 or hue * 360 < 20):
                errs.append(f"enemy magenta range at {x},{y}")
    return errs


def sheet(entries, path: Path):
    font = ImageFont.truetype(str(THEME / "fonts" / "VT323-Regular.ttf"), 20)
    scale, cols, cw, ch = 4, 5, 190, 150
    rows = (len(entries) + cols - 1) // cols
    sh = Image.new("RGBA", (cols * cw, rows * ch), (45, 52, 70, 255))
    d = ImageDraw.Draw(sh)
    floors = ((86, 96, 122), (30, 34, 48), (200, 180, 142))  # carpet, night, desk
    for i, (name, im) in enumerate(entries):
        x, y = (i % cols) * cw, (i // cols) * ch
        d.rectangle((x + 4, y + 4, x + cw - 5, y + ch - 5), fill=(58, 66, 86, 255))
        big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        sh.alpha_composite(big, (x + (cw - big.width) // 2, y + 10 + (64 - big.height) // 2))
        for k, floor in enumerate(floors):
            fx = x + 14 + k * 56
            d.rectangle((fx, y + 82, fx + 49, y + 82 + 23), fill=floor)
            ghost = im.copy()
            ghost.putalpha(ghost.getchannel("A").point(lambda a: a * 3 // 4))  # the game draws player shots at 75 %
            sh.alpha_composite(ghost, (fx + (50 - im.width) // 2, y + 82 + (24 - im.height) // 2))
        d.text((x + cw // 2, y + ch - 24), f"{name} {im.width}x{im.height}", font=font, fill=(236, 232, 222), anchor="mm")
    path.parent.mkdir(parents=True, exist_ok=True)
    sh.convert("RGB").save(path, optimize=True)


def main() -> int:
    errs, entries, seen = [], [], {}
    for name in ORDER:
        im = render(SKINS[name])
        errs += [f"{name}: {e}" for e in check(name, im)]
        if im.tobytes() in seen:
            errs.append(f"{name}: the same picture as {seen[im.tobytes()]}")
        seen[im.tobytes()] = name
        entries.append((name, im))
    errs += [f"{k}: not in ORDER" for k in SKINS if k not in ORDER]
    for old in ("default", "beam", "pencil", "mouse", "mug", "phone", "eraser", "keyboard", "staple", "rubberband",
                "confetti", "crescent"):
        if old in SKINS:
            errs.append(f"{old}: the name is an existing skin's")
    if not errs:
        for name, im in entries:
            im.save(OUT / f"{name}.png")
    sheet(entries, SHEET)
    for e in errs:
        print(e)
    print(f"{len(entries)} skins, {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
