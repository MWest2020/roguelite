"""Check images for the R&D floor's types (art/v017/rnd.py), written to a folder given on the command line.

Per sheet base: the human-stage and the c3 sheet side by side at 3x on the dark floor (a coloured
bar per row), and under them a strip of idle plus every held tell with its aimed thing put in the
hand at its anchor (as the game draws it), at 3x in colour and in greyscale.

  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/rnd_check.py <out dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ANIM = HERE.parents[1] / "themes" / "b_helpdesk" / "anim"
FLOOR = (27, 31, 46)
BARS = [(120, 200, 255), (120, 230, 140), (255, 232, 84), (255, 120, 90), (230, 230, 240), (154, 107, 255),
        (255, 150, 220), (255, 190, 60), (220, 80, 60), (200, 160, 40), (160, 50, 40), (90, 220, 220), (255, 255, 255)]
BASES = {"de-onderzoeker": (44, 64), "de-synergie": (44, 64), "de-ethicus": (44, 64), "de-prototype": (44, 64),
         "boss-buddy": (56, 80), "boss-buddy-cracked": (56, 80)}


def panel(sheet, cell, s=3):
    CW, CH = cell
    rows, cols = sheet.height // CH, sheet.width // CW
    im = Image.new("RGBA", (6 + sheet.width, sheet.height), (*FLOOR, 255))
    alt = tuple(c + 6 for c in FLOOR)
    for r in range(rows):
        for c in range(cols):
            if (r + c) % 2:
                im.paste((*alt, 255), (6 + c * CW, r * CH, 6 + (c + 1) * CW, (r + 1) * CH))
        im.paste((*BARS[r % len(BARS)], 255), (0, r * CH + 2, 3, (r + 1) * CH - 2))
    im.alpha_composite(sheet, (6, 0))
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    anchors = json.loads((HERE / "anchors.json").read_text())
    for base, cell in BASES.items():
        if not (ANIM / f"{base}.png").exists():
            continue
        CW, CH = cell
        s0 = Image.open(ANIM / f"{base}.png").convert("RGBA")
        s3 = Image.open(ANIM / f"{base}-c3.png").convert("RGBA")
        p0, p3 = panel(s0, cell), panel(s3, cell)
        aim = ANIM / f"{base}-aim.png"
        aim = Image.open(aim).convert("RGBA") if aim.exists() else None
        cells = [s0.crop((0, 0, CW, CH))]
        for key, r in (("A", 2), ("B", 7), ("C", 9)):
            f = s0.crop((2 * CW, r * CH, 3 * CW, (r + 1) * CH))
            if not np.asarray(f)[..., 3].any():
                continue
            f = f.copy()
            if aim is not None and key in anchors.get(base, {}):
                ax, ay = anchors[base][key]["tell"]
                f.alpha_composite(aim.crop(("ABC".index(key) * 16, 0, "ABC".index(key) * 16 + 16, 16)),
                                  (CW // 2 + ax - 3, CH + ay - 8))
            cells.append(f)
        strip = Image.new("RGBA", (len(cells) * (CW + 4) + 4, CH + 8), (*FLOOR, 255))
        for i, c in enumerate(cells):
            strip.alpha_composite(c, (4 + i * (CW + 4), 4))
        st3 = strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST)
        g3 = st3.convert("L").convert("RGBA")
        W = p0.width + p3.width + 24
        H = max(p0.height, p3.height) + st3.height * 2 + 36
        im = Image.new("RGBA", (max(W, st3.width * 2 + 12), H), (14, 16, 26, 255))
        im.alpha_composite(p0, (0, 0)); im.alpha_composite(p3, (p0.width + 24, 0))
        y = max(p0.height, p3.height) + 12
        im.alpha_composite(st3, (0, y)); im.alpha_composite(g3, (st3.width + 12, y))
        im.convert("RGB").save(out / f"art-check-{base}.png")
        print(out / f"art-check-{base}.png", im.size)


if __name__ == "__main__":
    main()
