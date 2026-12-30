"""The contact sheet of the colleagues: before (the sheets at the commit in BEFORE: round 9, the
merge of v017 into v017-art2) and after (the sheets on disk, round 10), 8 types x 11 poses at 3x
on the floor colour.

Poses, left to right: idle, the walk's contact and passing frames, the held tell, the strike, hit,
death frames 2 and 3 (the glitch), the turn, the run's contact and flight (round 10; empty
before). Per type the left block is before, the right block after; a red and a green bar mark
them (no text in the image). Writes docs/images/v0.17/colleagues-r5.png.
  cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/contact_r5.py [type ...]
With type names (e.g. de-klant) it writes a working sheet of only those to the path in $R5_OUT.
"""
import io
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BEFORE = "3c0988c"
FLOOR = (27, 31, 46)
TYPES = [("de-klant", 44, 64), ("de-stagiair", 44, 64), ("de-projectmanager", 44, 64), ("de-scrum-master", 44, 64),
         ("de-printer", 44, 64), ("de-recruiter", 44, 64), ("boss-manager", 56, 80), ("boss-hr", 56, 80)]
POSES = [(0, 0), (1, 0), (1, 2), (2, 2), (3, 0), (4, 0), (5, 1), (5, 2), (11, 0), (12, 0), (12, 1)]      # (row, frame)
SC = 3


def before(base):
    raw = subprocess.run(["git", "-C", str(REPO), "show", f"{BEFORE}:themes/b_helpdesk/anim/{base}.png"],
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def main():
    only = sys.argv[1:]
    types = [t for t in TYPES if not only or t[0] in only]
    cw = 56 * SC + 6
    n = len(POSES)
    W = 20 + 2 * n * cw + 20
    H = sum(h * SC + 8 for _, _, h in types) + 8
    sheet = Image.new("RGBA", (W, H), (*FLOOR, 255))
    y = 8
    for base, w, h in types:
        for j, (im, bar) in enumerate(((before(base), (255, 120, 90)), (Image.open(REPO / "themes/b_helpdesk/anim" / f"{base}.png").convert("RGBA"), (120, 230, 140)))):
            x0 = 4 + j * (n * cw + 16)
            sheet.paste(Image.new("RGBA", (5, h * SC), (*bar, 255)), (x0, y))
            for i, (r, f) in enumerate(POSES):
                if (r + 1) * h > im.height:           # a row the older sheet does not have
                    continue
                c = im.crop((f * w, r * h, (f + 1) * w, (r + 1) * h)).resize((w * SC, h * SC), Image.NEAREST)
                sheet.alpha_composite(c, (x0 + 10 + i * cw + (56 - w) * SC // 2, y))
        y += h * SC + 8
    out = Path(os.environ["R5_OUT"]) if only else REPO / "docs/images/v0.17/colleagues-r5.png"
    sheet.convert("RGB").save(out)


if __name__ == "__main__":
    main()
