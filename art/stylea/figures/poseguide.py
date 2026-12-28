#!/usr/bin/env python3
"""Pose guides for the image model (ref/pose-*.png): grey mannequins drawn here, one per pose, so a
sheet is asked for with the poses shown, not only told. `pose-strike.png`: two rows of four (front
view, back view): standing, windup, strike (to the viewer / away), follow-through.
    cd /tmp && uv run --quiet --with pillow python <repo>/art/stylea/figures/poseguide.py"""
import pathlib
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
G, D, L = (150, 150, 160), (90, 90, 100), (200, 200, 210)


def limb(d, pts, w, fill=G):
    d.line(pts, fill=fill, width=w, joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)


def mannequin(d, ox, oy, pose, back):
    """A figure 200 px tall with its soles on (ox, oy). The character's right arm is the one that
    strikes: on the picture's left seen from the front, on the right seen from behind."""
    side = 1 if back else -1                       # where the striking arm is
    dip = {"stand": 0, "wind": -2, "strike": 10, "follow": 14}[pose]
    hy = oy - 172 + dip
    # legs
    for s in (-1, 1):
        limb(d, [(ox + s * 12, oy - 92 + dip), (ox + s * (15 if pose == "stand" else 22), oy - 8)], 20, D if s == 1 else G)
        d.ellipse([ox + s * (15 if pose == "stand" else 22) - 13, oy - 14, ox + s * (15 if pose == "stand" else 22) + 13, oy], fill=D)
    # the arm away from the strike hangs
    limb(d, [(ox - side * 32, hy + 44), (ox - side * 38, hy + 100)], 15)
    d.rounded_rectangle([ox - 30, hy + 30, ox + 30, oy - 84 + dip], 12, fill=L)
    sx, sy = ox + side * 32, hy + 44
    if pose == "stand":
        limb(d, [(sx, sy), (sx + side * 6, sy + 56)], 15)
    elif pose == "wind":
        limb(d, [(sx, sy), (sx + side * 26, sy - 14), (sx + side * 20, sy - 58)], 15)
        d.ellipse([sx + side * 20 - 13, sy - 76, sx + side * 20 + 13, sy - 50], fill=D)
    elif pose == "follow":
        limb(d, [(sx, sy), (sx + side * 4, sy + 36), (ox - side * 14, sy + 62)], 15, D if not back else G)
        if back:
            d.rounded_rectangle([ox - 30, hy + 30, ox + 30, oy - 84 + dip], 12, fill=L)
            limb(d, [(sx, sy), (sx + side * 8, sy + 30)], 15)
    head = [ox - 24, hy - 22, ox + 24, hy + 28]
    if pose == "strike" and back:
        # away from the viewer: the arm reaches up the screen past the head, the hand small and far
        limb(d, [(sx, sy), (sx + side * 8, sy - 40), (sx + side * 4, sy - 78)], 13)
        d.ellipse([sx + side * 4 - 9, sy - 92, sx + side * 4 + 9, sy - 74], fill=D)
    d.ellipse(head, fill=G)
    if not back:
        d.ellipse([ox - 12, hy, ox - 6, hy + 6], fill=D)
        d.ellipse([ox + 6, hy, ox + 12, hy + 6], fill=D)
    if pose == "strike" and not back:
        # to the viewer: foreshortened, the fist big in front of the chest
        limb(d, [(sx, sy), (sx - side * 8, sy + 22)], 17)
        d.ellipse([sx - side * 12 - 22, sy + 12, sx - side * 12 + 22, sy + 56], fill=D)
        d.ellipse([sx - side * 12 - 14, sy + 20, sx - side * 12 + 14, sy + 48], fill=G)


def main():
    img = Image.new("RGB", (1040, 560), (255, 255, 255))
    d = ImageDraw.Draw(img)
    for r, back in enumerate((False, True)):
        for c, pose in enumerate(("stand", "wind", "strike", "follow")):
            mannequin(d, 130 + c * 260, 250 + r * 270, pose, back)
    img.save(HERE / "ref" / "pose-strike.png")


if __name__ == "__main__":
    main()
