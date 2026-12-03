"""Side-by-side of the approved style frame A, a new engine screenshot and the old M1 screenshot,
plus the readability checks (greyscale, deuteranopia, protanopia) of an engine screenshot.

Run: FONTS=<dir with SpaceGrotesk> [NEW_LABEL= NEW_SUB= OLD_LABEL= OLD_SUB=] python3 tools/art/compare.py <new.png> <old.png> <out.jpg> [<stress.png> <checks.jpg>]
(needs Pillow; the fonts are the OFL fonts of art/style-frames/compose.py)
"""
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "art" / "style-frames"))
from compose import PAPER, checks, font, save, text  # noqa: E402

PANEL = (1280, 720)


def panel(im, label, sub):
    im = im.convert("RGB")
    w, h = im.size
    k = min(PANEL[0] / w, PANEL[1] / h)
    size = (round(w * k), round(h * k))
    # whole-number factors stay sharp; others (the 1376 px frame) are resampled
    resample = Image.Resampling.NEAREST if abs(k - round(k)) < 1e-6 or abs(1 / k - round(1 / k)) < 1e-6 else Image.Resampling.LANCZOS
    body = im.resize(size, resample)
    out = Image.new("RGB", (PANEL[0], PANEL[1] + 70), (14, 14, 22))
    out.paste(body, ((PANEL[0] - size[0]) // 2, 70 + (PANEL[1] - size[1]) // 2))
    d = ImageDraw.Draw(out)
    text(d, (8, 8), label, font("SpaceGrotesk%5Bwght%5D.ttf", 30, 700), PAPER)
    text(d, (8, 42), sub, font("SpaceGrotesk%5Bwght%5D.ttf", 20, 500), (150, 160, 180))
    return out


def main():
    new, old, out = (Path(p) for p in sys.argv[1:4])
    frame_a = Image.open(REPO / "art" / "style-frames" / "a" / "gameplay.png")
    panels = [
        panel(frame_a, "Stijlframe A (goedgekeurd)", "mock, geen engine; 1376x768"),
        panel(Image.open(new), os.environ.get("NEW_LABEL", "Nieuw: engine na de art pass"),
              os.environ.get("NEW_SUB", "480x270 game pixels, 4x geschaald")),
        panel(Image.open(old), os.environ.get("OLD_LABEL", "Oud: M1 engine"),
              os.environ.get("OLD_SUB", "960x540, grijze placeholder-kamer")),
    ]
    sheet = Image.new("RGB", (PANEL[0] * 3 + 40, PANEL[1] + 70), (14, 14, 22))
    for i, p in enumerate(panels):
        sheet.paste(p, (i * (PANEL[0] + 20), 0))
    save(sheet, out, quality=90)
    if len(sys.argv) > 5:
        st = Image.open(sys.argv[4]).convert("RGB")
        save(checks(st, "a"), Path(sys.argv[5]), quality=90)


if __name__ == "__main__":
    main()
