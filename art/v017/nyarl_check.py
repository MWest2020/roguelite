"""Check images for Nyarlathotep (art round 4), written to a folder given on the command line.

Every sheet is at 3x on the R&D lab's dark violet floor (sampled from room/lab/base.png), a coloured bar per
sheet row, the human stage beside stage 3; under the sheets a strip of idle and every held tell (the aimed
object put in the hand at its anchor, as the game draws it), in colour and in greyscale.

  art4-check-boss-nyarl-<phase>.png   the five sheets
  art4-check-masks.png                the five phases side by side at game scale: idle and both held tells, at 1x
                                      and 2x, on the lab floor, in colour and greyscale
  art4-check-room.png                 a mock of his room on the lab floor at 3x: the projector screen on the back
                                      wall (each slide under it), the two AV racks, the stage lip tiled along the
                                      bottom, the audience row behind it, him on the stage
  art4-check-props.png                the new props alone at 4x
  art4-check-walkstrips.png           the walk strips
  (--all: also the art3 checks of B.U.D.D.Y., the Synergy and the Researcher, as art4-check-<base>.png)

It also counts, per masked sheet, the frames in which any pixel of the starfield face shows (the void, the
nebula, the stars): before the unmasked phase there must be none outside the death row.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/nyarl_check.py <out dir> [--all]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
THEME = HERE.parents[1] / "themes" / "b_helpdesk"
ANIM = THEME / "anim"
PROPS = THEME / "props"
FLOOR = (41, 34, 52)
ALT = (48, 40, 60)
BARS = [(120, 200, 255), (120, 230, 140), (255, 232, 84), (255, 120, 90), (230, 230, 240), (154, 107, 255),
        (255, 150, 220), (255, 190, 60), (220, 80, 60), (200, 160, 40), (160, 50, 40), (90, 220, 220), (255, 255, 255),
        (120, 255, 200), (60, 200, 160), (255, 170, 255), (200, 120, 220)]
SETS = {"A": 2, "B": 7, "C": 9, "D": 13, "E": 15}
PHASES = ("lean", "team", "candour", "digital", "unmasked")
# the starfield face (nyarl.py VOID, VOID_D, NEB, STAR, STAR_D) as drawn on stage 0
STARFIELD = [(58, 40, 124), (36, 26, 86), (104, 72, 196), (250, 250, 255), (170, 156, 236)]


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


def tell_cells(base, sheet, cell, anchors):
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
    return cells


def tells(base, sheet, cell, anchors):
    CW, CH = cell
    cells = tell_cells(base, sheet, cell, anchors)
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
    path = out / f"art4-check-{base}.png"
    im.convert("RGB").save(path)
    print(path, im.size)


def starfield_leaks():
    """Frames of the four masked sheets (stage 0) that show any starfield pixel, outside the death row (5)."""
    bad = {}
    for ph in PHASES[:-1]:
        a = np.asarray(Image.open(ANIM / f"boss-nyarl-{ph}.png").convert("RGBA")).astype(int)
        m = np.zeros(a.shape[:2], bool)
        for c in STARFIELD:
            m |= (a[..., :3] == np.array(c)).all(-1) & (a[..., 3] > 0)
        for r in range(a.shape[0] // 80):
            if r == 5:
                continue
            for c in range(6):
                n = int(m[r * 80:(r + 1) * 80, c * 56:(c + 1) * 56].sum())
                if n:
                    bad.setdefault(ph, []).append((r, c, n))
    return bad


def masks_check(out, anchors):
    """The five phases at game scale: idle, held tell A, held tell B per phase, a row at 1x and a row at 2x."""
    cells = []
    for ph in PHASES:
        base = f"boss-nyarl-{ph}"
        sh = Image.open(ANIM / f"{base}.png").convert("RGBA")
        tc = tell_cells(base, sh, (56, 80), anchors)
        cells.append(tc[:3])
    gap = 6
    W1 = 5 * (3 * 56 + gap) + gap
    one = Image.new("RGBA", (W1, 80 + 8), (*FLOOR, 255))
    for i, cs in enumerate(cells):
        for j, c in enumerate(cs):
            one.alpha_composite(c, (gap + i * (3 * 56 + gap) + j * 56, 4))
    two = one.resize((one.width * 2, one.height * 2), Image.NEAREST)
    canvas = Image.new("RGBA", (two.width + 8, one.height + 8 + two.height * 2 + 16), (14, 16, 26, 255))
    canvas.alpha_composite(one, (4, 4))
    canvas.alpha_composite(two, (4, one.height + 12))
    canvas.alpha_composite(two.convert("L").convert("RGBA"), (4, one.height + 16 + two.height))
    canvas.convert("RGB").save(out / "art4-check-masks.png")
    print(out / "art4-check-masks.png", canvas.size)


def room_check(out):
    """His room on the lab floor at 3x."""
    base = Image.open(THEME / "room" / "lab" / "base.png").convert("RGBA")
    rack = Image.open(PROPS / "av-rack.png").convert("RGBA")
    scr = Image.open(PROPS / "projector-1.png").convert("RGBA")
    lip = Image.open(PROPS / "stage-lip.png").convert("RGBA")
    aud = Image.open(PROPS / "audience.png").convert("RGBA")
    ny = Image.open(ANIM / "boss-nyarl-team-c3.png").convert("RGBA")
    room = base.copy()
    room.alpha_composite(scr, ((480 - scr.width) // 2, 17))
    foot = 262                                               # the audience row's feet (object_layer.gd: INNER's end + 16)
    lip_y = foot - 36 - lip.height + 6                       # the lip just in front of the seats' backs
    for x in range(12, 468, lip.width):
        room.alpha_composite(lip.crop((0, 0, min(lip.width, 468 - x), lip.height)), (x, lip_y))
    for i in range(13):
        c, lk = (i * 7 + 1) % 3, (0 if 32 + i * 32 + 16 < 220 else 2 if 32 + i * 32 + 16 > 268 else 1)
        room.alpha_composite(aud.crop((lk * 32, c * 36, lk * 32 + 32, c * 36 + 36)), (32 + i * 32, foot - 36))
    for rx in (130, 480 - 130 - rack.width):
        room.alpha_composite(rack, (rx, 130 - rack.height + 30))
    room.alpha_composite(ny.crop((0, 0, 56, 80)), (240 - 28, 70))
    room.alpha_composite(ny.crop((2 * 56, 7 * 80, 3 * 56, 8 * 80)), (190, 130))
    big = room.resize((480 * 3, 270 * 3), Image.NEAREST)
    slides = [Image.open(PROPS / f"projector-{k}.png").convert("RGBA") for k in range(5)]
    sw = slides[0].width
    strip = Image.new("RGBA", (6 * (sw + 8) + 8, slides[0].height + 16), (*FLOOR, 255))
    for k, s in enumerate([Image.open(PROPS / "projector.png").convert("RGBA")] + slides):
        strip.alpha_composite(s, (8 + k * (sw + 8), 8))
    strip3 = strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST)
    canvas = Image.new("RGBA", (max(big.width, strip3.width), big.height + strip3.height + 12), (14, 16, 26, 255))
    canvas.alpha_composite(big, (0, 0))
    canvas.alpha_composite(strip3, (0, big.height + 12))
    canvas.convert("RGB").save(out / "art4-check-room.png")
    print(out / "art4-check-room.png", canvas.size)


def props_check(out):
    names = ["av-rack.png", "projector.png"] + [f"projector-{k}.png" for k in range(5)] + ["stage-lip.png"]
    ims = [Image.open(PROPS / n).convert("RGBA") for n in names]
    W = sum(i.width for i in ims[:2]) + 30
    row2 = sum(i.width for i in ims[2:]) + 8 * 7
    canvas = Image.new("RGBA", (max(W, row2) + 8, 60 + 44 + 30), (*FLOOR, 255))
    canvas.alpha_composite(ims[0], (4, 4)); canvas.alpha_composite(ims[1], (34, 4))
    x = 4
    for i in ims[2:7]:
        canvas.alpha_composite(i, (x, 62)); x += i.width + 8
    for k in range(4):
        canvas.alpha_composite(ims[7], (140 + k * ims[7].width, 30))
    canvas = canvas.resize((canvas.width * 4, canvas.height * 4), Image.NEAREST)
    canvas.convert("RGB").save(out / "art4-check-props.png")
    print(out / "art4-check-props.png", canvas.size)


def walk_check(out):
    strips = [Image.open(THEME / "characters" / f"boss-nyarl{v}.png").convert("RGBA") for v in ("", "-c3")]
    sp = Image.new("RGBA", (strips[0].width * 2 + 8, 80), (*FLOOR, 255))
    sp.alpha_composite(strips[0], (0, 0)); sp.alpha_composite(strips[1], (strips[0].width + 8, 0))
    sp.resize((sp.width * 3, sp.height * 3), Image.NEAREST).convert("RGB").save(out / "art4-check-walkstrips.png")


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    anchors = json.loads((HERE / "anchors.json").read_text())
    for ph in PHASES:
        sheet_check(out, f"boss-nyarl-{ph}", (56, 80), anchors)
    masks_check(out, anchors)
    room_check(out)
    props_check(out)
    walk_check(out)
    if "--all" in sys.argv:
        sheet_check(out, "boss-buddy", (56, 80), anchors, rows=(11, 16), extra_bases=("boss-buddy-cracked",))
        sheet_check(out, "de-synergie", (44, 64), anchors)
        sheet_check(out, "de-onderzoeker", (44, 64), anchors)
    leaks = starfield_leaks()
    print("starfield before the unmasked phase (row, frame, px):", leaks or "none")


if __name__ == "__main__":
    main()
