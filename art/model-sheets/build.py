"""Build the Theme B model sheets (direction A, crisp pixel art) from the generated turnarounds.

Every sheet: the character in four views on a true pixel grid, the anchors (pose and props) as a
caption, and the character at gameplay size (640x360 game pixels) at 1x and 4x.
Inputs: raw/ms-*.jpg (see provenance.yml) and the OFL font VT323 in $FONTS (as compose.py).
Run: FONTS=<dir> python3 art/model-sheets/build.py   (needs Pillow)
Writes: <name>.png (the sheet), sprites/<name>.png (the rough gameplay-size sprite, transparent).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = Path(__file__).resolve().parent
sys.path.insert(0, str(S.parent / "style-frames"))
from compose import INK, NIGHT, PAPER, SLATE, blobs_x, font, text  # noqa: E402

GRID = 6  # screen pixels per pixel on the sheet views: snaps the model's loose grid to a real one
BG = (59, 69, 88)  # slate: the sheet background

# name, raw file, caption (Dutch, the anchors: pose and props, never a body type), gameplay height
CHARS = [
    ("speler", "ms-player-v2", "De speler (helpdesk-technicus)",
     "Anker: headset met microfoon, oranje keycord (alleen de speler draagt oranje), schroevendraaier aan de riem. Geen tas.", 34),
    ("de-klant", "ms-klant", "De Klant",
     "Anker: voorovergebogen, wijzende vinger, mond open. Beige regenjas, losse groene das.", 42),
    ("de-projectmanager", "ms-pm", "De Projectmanager",
     "Anker: kaarsrecht, klembord onder de arm, kijkt op haar horloge. Donkerblauw pak, knot.", 44),
    ("de-scrum-master", "ms-scrum-v2", "De Scrum Master",
     "Anker: een hand omhoog (stand-up!), waaier blanco sticky notes in de andere. Groene hoodie, keycord.", 42),
    ("de-stagiair", "ms-stagiair", "De Stagiair",
     "Anker: klein, halverwege een stap, koffiebeker vooruit. Te lang keycord, rugzak, witte sneakers.", 36),
]
VIEWS = ["voor", "driekwart", "zij", "achter"]


def snap(im, f=GRID, colors=64):
    w, h = im.size
    small = im.resize((w // f, h // f), Image.Resampling.BOX)
    small = small.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")
    return small, small.resize((w // f * f, h // f * f), Image.Resampling.NEAREST)


def cutout(im, bg, thresh=48):
    """Transparent copy: pixels close to the flat background colour become clear."""
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, _ = px[x, y]
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) < thresh:
                px[x, y] = (0, 0, 0, 0)
    return im


def gameplay_sprite(view, bg, height):
    """The 3/4 view at gameplay height: a rough reduction, the starting point for hand cleanup."""
    w, h = view.size
    width = max(1, round(w * height / h))
    small = view.resize((width, height), Image.Resampling.BOX)
    small = small.quantize(colors=24, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")
    sp = cutout(small, bg, 40)
    # a 1-pixel ink outline closes the silhouette (style guide: 1 game pixel, ink)
    a = sp.getchannel("A")
    out = Image.new("RGBA", (width + 2, height + 2), (0, 0, 0, 0))
    big = Image.new("L", out.size, 0)
    big.paste(a, (1, 1))
    ring = big.filter(ImageFilter.MaxFilter(3))
    out.paste(Image.new("RGBA", out.size, INK + (255,)), (0, 0), ring)
    out.paste(sp, (1, 1), a)
    return out


def sheet(key, raw, title, caption, height):
    im = Image.open(S / "raw" / f"{raw}.jpg").convert("RGB")
    bg = im.getpixel((8, 8))
    boxes = blobs_x(im, 4)
    _, snapped = snap(im)
    W, H = snapped.size
    top_h, cap_h, low_h = 70, 92, 290
    out = Image.new("RGB", (W, top_h + H + cap_h + low_h), NIGHT)
    d = ImageDraw.Draw(out)
    d.fontmode = "1"
    text(d, (24, 18), title, font("VT323-Regular.ttf", 44), PAPER)
    text(d, (W - 24, 30), "modelsheet, stijl A (pixel art), vaste referentie voor productie", font("VT323-Regular.ttf", 26), (150, 160, 180), anchor="ra")
    out.paste(snapped, (0, top_h))
    fv = font("VT323-Regular.ttf", 28)
    for (x0, _, x1, _), v in zip(boxes, VIEWS):
        text(d, ((x0 + x1) // 2, top_h + H + 12), v, fv, PAPER, anchor="ma")
    text(d, (24, top_h + H + 50), caption, font("VT323-Regular.ttf", 28), (232, 245, 200))
    # gameplay size: the 3/4 view reduced to the game grid
    x0, y0, x1, y1 = boxes[1]
    view = im.crop((max(0, x0 - 8), max(0, y0 - 8), min(W, x1 + 8), min(im.size[1], y1 + 8)))
    sp = gameplay_sprite(view, bg, height)
    (S / "sprites").mkdir(exist_ok=True)
    sp.save(S / "sprites" / f"{key}.png", optimize=True)
    ly = top_h + H + cap_h + 20
    d.rectangle([0, ly - 20, W, ly - 18], fill=SLATE)
    fl = font("VT323-Regular.ttf", 26)
    text(d, (24, ly), f"op speelgrootte ({sp.size[1]} px hoog bij 640x360): 1x en 4x", fl, PAPER)
    pw, ph = 56, 56
    patch = Image.new("RGB", (pw, ph), (86, 96, 122))
    pd = ImageDraw.Draw(patch)
    for yy in range(0, ph, 8):
        for xx in range(0, pw, 8):
            if (xx // 8 + yy // 8) % 2:
                pd.rectangle([xx, yy, xx + 7, yy + 7], fill=(59, 69, 88))
    patch.paste(sp, ((pw - sp.size[0]) // 2, (ph - sp.size[1]) // 2), sp)
    out.paste(patch, (24, ly + 40 + 3 * ph // 2))
    out.paste(patch.resize((pw * 4, ph * 4), Image.Resampling.NEAREST), (110, ly + 36))
    note = ("Ruwe verkleining van het driekwartaanzicht; de productiesprite wordt op dit formaat "
            "met de hand opgeschoond (contour, ogen, oortje).")
    words, line, yy = note.split(), "", ly + 60
    for wd in words:
        if d.textlength(line + " " + wd, font=fl) > W - 400:
            text(d, (370, yy), line.strip(), fl, (150, 160, 180))
            line, yy = "", yy + 28
        line += " " + wd
    text(d, (370, yy), line.strip(), fl, (150, 160, 180))
    out.save(S / f"{key}.png", optimize=True)
    print("wrote", S / f"{key}.png", (S / f"{key}.png").stat().st_size // 1024, "KiB")
    return out


def main():
    for c in CHARS:
        sheet(*c)


if __name__ == "__main__":
    main()
