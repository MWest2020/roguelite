"""Check images for the art fix round 2 and Nyarlathotep, written to a folder given on the command line.

Every image is at 3x on the R&D lab's dark violet floor (sampled from room/lab/base.png), a coloured bar
per sheet row, the human stage beside stage 3; under the sheets a strip of idle and every held tell (the
aimed object put in the hand at its anchor, as the game draws it), in colour and in greyscale.

  art3-check-boss-nyarl-<phase>.png   the five sheets
  art3-check-boss-buddy.png           B.U.D.D.Y. 2.0 and its cracked phase, rows 11-16 (turn, run, D, E)
  art3-check-de-synergie.png          the Synergy (lavender, the tape dispenser)
  art3-check-de-onderzoeker.png       the Researcher (the acid flask)
  art3-check-extras.png               the bulge, the audience (and a row of it on a room's bottom wall), the shots,
                                      the icon, the walk strips

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/nyarl_check.py <out dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
THEME = HERE.parents[1] / "themes" / "b_helpdesk"
ANIM = THEME / "anim"
FLOOR = (41, 34, 52)
ALT = (48, 40, 60)
BARS = [(120, 200, 255), (120, 230, 140), (255, 232, 84), (255, 120, 90), (230, 230, 240), (154, 107, 255),
        (255, 150, 220), (255, 190, 60), (220, 80, 60), (200, 160, 40), (160, 50, 40), (90, 220, 220), (255, 255, 255),
        (120, 255, 200), (60, 200, 160), (255, 170, 255), (200, 120, 220)]
SETS = {"A": 2, "B": 7, "C": 9, "D": 13, "E": 15}


def panel(sheet, cell, rows=None, s=3):
    CW, CH = cell
    if rows:
        sheet = sheet.crop((0, rows[0] * CH, sheet.width, (rows[1] + 1) * CH))
    r0 = rows[0] if rows else 0
    im = Image.new("RGBA", (6 + sheet.width, sheet.height), (*FLOOR, 255))
    for r in range(sheet.height // CH):
        for c in range(sheet.width // CW):
            if (r + c) % 2:
                im.paste((*ALT, 255), (6 + c * CW, r * CH, 6 + (c + 1) * CW, (r + 1) * CH))
        im.paste((*BARS[(r + r0) % len(BARS)], 255), (0, r * CH + 2, 3, (r + 1) * CH - 2))
    im.alpha_composite(sheet, (6, 0))
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def tells(base, sheet, cell, anchors):
    CW, CH = cell
    aim = ANIM / f"{base}-aim.png"
    aim = Image.open(aim).convert("RGBA") if aim.exists() else None
    cells = [sheet.crop((0, 0, CW, CH))]
    for key, r in SETS.items():
        if (r + 1) * CH > sheet.height:
            continue
        f = sheet.crop((2 * CW, r * CH, 3 * CW, (r + 1) * CH))
        if not np.asarray(f)[..., 3].any():
            continue
        f = f.copy()
        if aim is not None and key in anchors.get(base, {}) and key in "ABC":
            ax, ay = anchors[base][key]["tell"]
            f.alpha_composite(aim.crop(("ABC".index(key) * 16, 0, "ABC".index(key) * 16 + 16, 16)), (CW // 2 + ax - 3, CH + ay - 8))
        cells.append(f)
    strip = Image.new("RGBA", (len(cells) * (CW + 4) + 4, CH + 8), (*FLOOR, 255))
    for i, c in enumerate(cells):
        strip.alpha_composite(c, (4 + i * (CW + 4), 4))
    st3 = strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST)
    return st3, st3.convert("L").convert("RGBA")


def sheet_check(out, base, cell, anchors, rows=None, variants=("", "-c3"), extra_bases=()):
    panels, strips = [], []
    for b in (base,) + tuple(extra_bases):
        for v in variants:
            p = ANIM / f"{b}{v}.png"
            sh = Image.open(p).convert("RGBA")
            panels.append(panel(sh, cell, rows))
            if v == "":
                strips.append(tells(b, sh, cell, anchors))
    W = sum(p.width for p in panels) + 24 * (len(panels) - 1)
    H = max(p.height for p in panels) + sum(s[0].height for s in strips) + 24 + 12 * len(strips)
    W = max(W, max(s[0].width * 2 + 12 for s in strips))
    im = Image.new("RGBA", (W, H), (14, 16, 26, 255))
    x = 0
    for p in panels:
        im.alpha_composite(p, (x, 0)); x += p.width + 24
    y = max(p.height for p in panels) + 12
    for c, g in strips:
        im.alpha_composite(c, (0, y)); im.alpha_composite(g, (c.width + 12, y)); y += c.height + 12
    path = out / f"art3-check-{base}.png"
    im.convert("RGB").save(path)
    print(path, im.size)


def extras_check(out):
    P = THEME / "props"
    bulge = Image.open(P / "nyarl-bulge.png").convert("RGBA")
    aud = Image.open(P / "audience.png").convert("RGBA")
    icon = Image.open(P / "icon-duizendste-masker.png").convert("RGBA")
    shots = [Image.open(THEME / "projectiles" / f"e-{n}.png").convert("RGBA") for n in ("flask", "gantt", "venn", "chevron", "ldiamond", "crescent")]
    strips = [Image.open(THEME / "characters" / f"boss-nyarl{v}.png").convert("RGBA") for v in ("", "-c3")]
    # a room's bottom strip: the lab floor 480 px wide with a row of 13 seats along the bottom wall
    base = Image.open(THEME / "room" / "lab" / "base.png").convert("RGBA")
    room = base.copy()
    for i in range(13):
        c, lk = i % 3, (i * 7 // 3) % 3
        room.alpha_composite(aud.crop((lk * 32, c * 36, lk * 32 + 32, c * 36 + 36)), (32 + i * 32, 270 - 36 - 14))
    for k in range(4):
        room.alpha_composite(bulge.crop((k * 40, 0, k * 40 + 40, 24)), (60 + k * 90, 150))
    room.alpha_composite(strips[1].crop((0, 0, 56, 80)), (380, 120))
    W = 480 * 2 + 20
    canvas = Image.new("RGBA", (W, 270 * 2 + 300), (14, 16, 26, 255))
    canvas.alpha_composite(room.resize((960, 540), Image.NEAREST), (10, 0))
    y = 560
    row = Image.new("RGBA", (320, 90), (*FLOOR, 255))
    row.alpha_composite(bulge, (2, 2))
    row.alpha_composite(aud, (170, 2) if aud.width < 150 else (2, 30))
    x = 2
    for s in shots:
        row.alpha_composite(s, (x, 70)); x += s.width + 4
    row.alpha_composite(icon, (x + 6, 68))
    canvas.alpha_composite(row.resize((960, 270), Image.NEAREST), (10, y - 10))
    canvas.convert("RGB").save(out / "art3-check-extras.png")
    sp = Image.new("RGBA", (strips[0].width * 2 + 8, 80), (*FLOOR, 255))
    sp.alpha_composite(strips[0], (0, 0)); sp.alpha_composite(strips[1], (strips[0].width + 8, 0))
    sp.resize((sp.width * 3, sp.height * 3), Image.NEAREST).convert("RGB").save(out / "art3-check-walkstrips.png")
    print(out / "art3-check-extras.png", canvas.size)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    anchors = json.loads((HERE / "anchors.json").read_text())
    for ph in ("lean", "team", "candour", "digital", "unmasked"):
        sheet_check(out, f"boss-nyarl-{ph}", (56, 80), anchors)
    sheet_check(out, "boss-buddy", (56, 80), anchors, rows=(11, 16), extra_bases=("boss-buddy-cracked",))
    sheet_check(out, "de-synergie", (44, 64), anchors)
    sheet_check(out, "de-onderzoeker", (44, 64), anchors)
    extras_check(out)


if __name__ == "__main__":
    main()
