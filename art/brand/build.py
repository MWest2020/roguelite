"""v0.17 the boot splash and the app icon (Mark, 26 Dec 2026: "een vervanging nodig voor het godot
scherm"): our own emblem, an office CRT with the power symbol on its screen, in the game's palette
(theme.json palette) and style A's rules (a 1 px ink outline, flat planes in three values).
No text, letters or digits (AGENTS.md rule 9). Deterministic: no randomness at all.

Writes game/brand/splash.png (480x270, the game's grid, the emblem at 2x; the engine scales it
to fit without filtering, project.godot application/boot_splash) and game/brand/icon.png (32x32 drawn, saved at 128x128).
Run: cd /tmp && uv run --quiet --with pillow python <abs path>/art/brand/build.py
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game" / "brand"

INK = (20, 18, 28, 255)        # palette ink #14121C, also the splash background (clear colour)
NIGHT = (30, 34, 48, 255)      # night
SLATE = (43, 49, 64, 255)      # slate
BEIGE_HI = (226, 212, 178, 255)
BEIGE = (200, 180, 142, 255)   # desk #C8B48E
BEIGE_LO = (150, 132, 100, 255)
SCREEN = (16, 26, 30, 255)
GLOW = (45, 226, 196, 255)     # possessed #2DE2C4
GLOW_LO = (24, 92, 84, 255)
ORANGE = (255, 159, 28, 255)   # player #FF9F1C
ORANGE_LO = (178, 98, 12, 255)
LED = (155, 229, 100, 255)     # uptime-on


def rect(img, x0, y0, x1, y1, c):
    """Fills the inclusive box [x0..x1] x [y0..y1]."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            img.putpixel((x, y), c)


def outline(img):
    """A 1 px ink outline round every opaque pixel (style A)."""
    w, h = img.size
    src = img.copy()
    for y in range(h):
        for x in range(w):
            if src.getpixel((x, y))[3] != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.getpixel((nx, ny))[3] != 0 and src.getpixel((nx, ny)) != INK:
                    img.putpixel((x, y), INK)
                    break


# The power symbol on a 9x9 grid: a ring open at the top, the bar through the gap.
POWER = [
    "....#....",
    "..#.#.#..",
    ".#..#..#.",
    "#...#...#",
    "#.......#",
    "#.......#",
    ".#.....#.",
    "..#...#..",
    "...###...",
]


def crt(scale_glow=True):
    """The emblem, 36x34: a beige CRT on a short neck and foot, its screen dark with the power
    symbol in the player's orange and a faint teal scan glow."""
    img = Image.new("RGBA", (38, 36), (0, 0, 0, 0))
    # Cabinet (x 2..35, y 2..26), bevelled: light top-left, dark bottom-right.
    rect(img, 2, 2, 35, 26, BEIGE)
    rect(img, 2, 2, 35, 2, BEIGE_HI)
    rect(img, 2, 2, 2, 26, BEIGE_HI)
    rect(img, 3, 26, 35, 26, BEIGE_LO)
    rect(img, 35, 3, 35, 26, BEIGE_LO)
    # Screen bezel and glass (x 6..29, y 5..21); the right strip keeps the knobs and the LED.
    rect(img, 5, 5, 29, 22, BEIGE_LO)
    rect(img, 6, 6, 29, 22, INK)
    rect(img, 7, 7, 28, 21, SCREEN)
    # Scan lines: every other row a shade of teal, brightest near the middle.
    for y in range(7, 22, 2):
        for x in range(7, 29):
            img.putpixel((x, y), (18, 40, 44, 255) if abs(y - 14) > 4 else (22, 54, 56, 255))
    # The power symbol, centred on the glass, with a one-pixel dark-orange drop.
    ox, oy = 13, 10
    for j, row in enumerate(POWER):
        for i, ch in enumerate(row):
            if ch == "#":
                img.putpixel((ox + i + 1, oy + j + 1), ORANGE_LO)
    for j, row in enumerate(POWER):
        for i, ch in enumerate(row):
            if ch == "#":
                img.putpixel((ox + i, oy + j), ORANGE)
    # A glint on the glass (top-left corner).
    img.putpixel((8, 8), GLOW)
    img.putpixel((9, 8), GLOW_LO)
    img.putpixel((8, 9), GLOW_LO)
    # Knobs and the green LED on the right.
    rect(img, 31, 7, 33, 8, BEIGE_LO)
    rect(img, 31, 11, 33, 12, BEIGE_LO)
    img.putpixel((32, 19), LED)
    # Neck and foot.
    rect(img, 13, 27, 24, 28, BEIGE_LO)
    rect(img, 8, 29, 29, 31, BEIGE)
    rect(img, 8, 29, 29, 29, BEIGE_HI)
    rect(img, 9, 31, 29, 31, BEIGE_LO)
    outline(img)
    return img


def splash():
    """The emblem at twice its pixel size (76x72 of the 480x270 grid: big enough on a phone), a
    flat two-step floor shadow under its foot; nothing else on the game's own background."""
    img = Image.new("RGBA", (480, 270), INK)
    emblem = crt().resize((38 * 2, 36 * 2), Image.NEAREST)
    ex = (480 - emblem.width) // 2
    ey = (270 - emblem.height) // 2 - 8
    foot = ey + emblem.height - 4
    rect(img, ex + 10, foot + 3, ex + emblem.width - 11, foot + 4, SLATE)
    rect(img, ex + 18, foot + 5, ex + emblem.width - 19, foot + 6, NIGHT)
    img.alpha_composite(emblem, (ex, ey))
    return img


def icon():
    """32x32: the emblem's screen alone, so it still reads as a favicon: a beige rim, the dark
    glass with its scan lines and the power symbol at twice the size."""
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    rect(img, 2, 1, 29, 30, BEIGE)
    rect(img, 1, 2, 30, 29, BEIGE)
    rect(img, 1, 2, 1, 29, BEIGE_HI)
    rect(img, 2, 1, 29, 1, BEIGE_HI)
    rect(img, 30, 2, 30, 29, BEIGE_LO)
    rect(img, 2, 30, 29, 30, BEIGE_LO)
    rect(img, 4, 4, 27, 27, INK)
    rect(img, 5, 5, 26, 26, SCREEN)
    for y in range(5, 27, 2):
        for x in range(5, 27):
            img.putpixel((x, y), (18, 40, 44, 255) if abs(y - 15) > 6 else (22, 54, 56, 255))
    ox, oy = 7, 7
    for j, row in enumerate(POWER):
        for i, ch in enumerate(row):
            if ch == "#":
                rect(img, ox + 2 * i + 1, oy + 2 * j + 1, ox + 2 * i + 2, oy + 2 * j + 2, ORANGE_LO)
    for j, row in enumerate(POWER):
        for i, ch in enumerate(row):
            if ch == "#":
                rect(img, ox + 2 * i, oy + 2 * j, ox + 2 * i + 1, oy + 2 * j + 1, ORANGE)
    img.putpixel((6, 6), GLOW)
    img.putpixel((7, 6), GLOW_LO)
    img.putpixel((6, 7), GLOW_LO)
    outline(img)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    splash().save(OUT / "splash.png")
    ic = icon()
    ic.resize((128, 128), Image.NEAREST).save(OUT / "icon.png")
    crt().resize((38 * 4, 36 * 4), Image.NEAREST).save(Path("/tmp") / "brand-emblem-4x.png")
    print("wrote", OUT / "splash.png", OUT / "icon.png")


if __name__ == "__main__":
    main()
