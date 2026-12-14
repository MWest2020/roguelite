"""v0.9 De Zwam (the spawner, roguelite #61): drawn by script, no generation, no reference.

A cluster of three caps grown out of a floor cable socket, in the possessed teal of the AI, with
a pulsing glow (4 frames; the game plays them on the tick like a walk cycle). Writes
themes/b_helpdesk/characters/de-zwam.png (4 frames of 26x30) and art/spawner/preview.png (6x).
Run: uv run --with pillow python art/spawner/build.py
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
W, H = 26, 30
INK = (20, 18, 28, 255)
SOCKET = (140, 147, 163, 255)
SOCKET_D = (59, 69, 88, 255)
STEM = (232, 245, 200, 255)
STEM_D = (180, 190, 170, 255)
TEAL = (45, 226, 196, 255)
TEAL_D = (22, 140, 128, 255)
TEAL_L = (168, 255, 236, 255)
VOID = (107, 63, 216, 255)
SHADOW = (20, 18, 28, 110)


def cap(d, cx, cy, rx, ry, glow):
    d.ellipse([cx - rx - 1, cy - ry - 1, cx + rx + 1, cy + ry + 1], fill=INK)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=TEAL_D)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry - 1], fill=TEAL)
    # spots that pulse (the AI thinking)
    spot = TEAL_L if glow else STEM
    d.point([(cx - rx // 2, cy - 1), (cx + rx // 2, cy - ry // 2), (cx, cy - ry + 1)], fill=spot)
    d.line([cx - rx + 1, cy + ry - 1, cx + rx - 1, cy + ry - 1], fill=VOID)


def frame(k):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bob = [0, 1, 1, 0][k]
    glow = k in (1, 2)
    # dithered floor shadow
    for x in range(3, W - 3):
        for y in range(H - 4, H - 1):
            if (x + y) % 2 == 0:
                im.putpixel((x, y), SHADOW)
    # floor socket with a cable stub
    d.rectangle([8, H - 7, 17, H - 3], fill=INK)
    d.rectangle([9, H - 6, 16, H - 4], fill=SOCKET)
    d.point([(11, H - 5), (14, H - 5)], fill=SOCKET_D)
    d.line([17, H - 4, 23, H - 4], fill=INK)
    # stems
    for x0, top in ((7, 16), (12, 10 + bob), (18, 15)):
        d.rectangle([x0 - 1, top, x0 + 1, H - 7], fill=INK)
        d.line([x0, top + 1, x0, H - 8], fill=STEM)
        d.point((x0 + 1, H - 9), fill=STEM_D)
    # caps: small left, big middle, small right
    cap(d, 7, 14, 4, 3, glow)
    cap(d, 18, 13, 4, 3, not glow)
    cap(d, 12, 8 + bob, 7, 5, glow)
    # spores in the air on the glow frames
    if glow:
        for p in ((3, 4 + k), (22, 3 + k), (16, 1 + k)):
            d.point(p, fill=TEAL_L)
    return im


def main():
    frames = [frame(k) for k in range(4)]
    strip = Image.new("RGBA", (W * 4, H), (0, 0, 0, 0))
    for k, f in enumerate(frames):
        strip.paste(f, (k * W, 0))
    out = ROOT / "themes/b_helpdesk/characters/de-zwam.png"
    strip.save(out)
    strip.resize((W * 4 * 6, H * 6), Image.NEAREST).save(ROOT / "art/spawner/preview.png")
    print(out)


if __name__ == "__main__":
    main()
