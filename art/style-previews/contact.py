"""PREVIEW ONLY. The side-by-side contact sheet of the three style previews (art/style-previews/).
Top: one still of each preview build in play (from capture.sh, 3x), shown at 2x. Below: per style,
each colleague's states at 2x on that style's floor (idle, walk, wind-up held, strike, recover, hit,
freed) and Mike (idle, walk, throw). Labels are the letters A, B, C only (Silkscreen, OFL).
Run: cd /tmp && uv run --quiet --with pillow python <repo>/art/style-previews/contact.py <stills dir> <out.png>
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

repo = Path(__file__).resolve().parents[2]
stills, out = Path(sys.argv[1]), Path(sys.argv[2])
font = ImageFont.truetype(str(repo / "themes/b_helpdesk/fonts/Silkscreen-Regular.ttf"), 32)
BG = (20, 18, 28)
W, H = 960, 540
PAD = 24
LABEL = 44
# state row, frame column: idle, walk, wind-up (held), strike, recover, hit, freed
PICK = [(0, 0), (1, 1), (2, 1), (3, 1), (4, 0), (5, 0), (6, 1)]
PLAYER = [(0, 0), (1, 1), (2, 1)]

def strip(style):
    d = repo / "preview/styles" / style
    s = json.loads((d / "style.json").read_text())
    cw, ch = s["cell"]
    room = Image.open(d / "room.png").convert("RGBA")
    floor = room.getpixel((240, 200))
    cells = []
    for name, picks in [("player", PLAYER), ("enemy-klant", PICK), ("enemy-stagiair", PICK), ("enemy-pm", PICK)]:
        sh = Image.open(d / f"{name}.png").convert("RGBA")
        for r, c in picks:
            cells.append(sh.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)))
        cells.append(None)
    n = len(cells)
    im = Image.new("RGBA", (n * (cw + 4), ch + 8), floor)
    x = 4
    for c in cells:
        if c is None:
            x += cw // 2
            continue
        im.alpha_composite(c, (x, 4))
        x += cw + 4
    im = im.crop((0, 0, x, ch + 8))
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)

strips = {s: strip(s) for s in "abc"}
sw = max(st.width for st in strips.values())
width = max(3 * W + 4 * PAD, sw + 2 * PAD + LABEL)
height = LABEL + H + PAD * 2 + sum(st.height + PAD for st in strips.values()) + PAD
sheet = Image.new("RGB", (width, height), BG)
dr = ImageDraw.Draw(sheet)
for i, s in enumerate("abc"):
    x = PAD + i * (W + PAD)
    dr.text((x, 6), s.upper(), font=font, fill=(235, 235, 240))
    st = Image.open(stills / f"roguelite-style-{s}-still.png").convert("RGB").resize((W, H), Image.NEAREST)
    sheet.paste(st, (x, LABEL))
y = LABEL + H + PAD * 2
for s in "abc":
    dr.text((PAD, y + strips[s].height // 2 - 16), s.upper(), font=font, fill=(235, 235, 240))
    sheet.paste(strips[s].convert("RGB"), (PAD + LABEL, y))
    y += strips[s].height + PAD
sheet.save(out, optimize=True)
print(out, sheet.size)
