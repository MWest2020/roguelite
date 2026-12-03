"""Build the Theme B projectile sprites (direction A), the review sheet and the readability checks.

Player projectiles are objects whose look comes from an item (style guide §4); enemy projectiles
are filled geometric shapes per family. Every sprite is drawn here pixel by pixel on the game grid
(640x360 game pixels), using raw/projectiles-v1.jpg as the design reference: the image model's
"pixel art" has no true grid and goes to mush when reduced to 16-24 px (tried, see README), so the
generated sheet sets the designs and colours and this script draws them on a real grid.

Inputs: raw/projectiles-v1.jpg (design reference), raw/room-empty.jpg (the test room), the
gameplay-size character sprites in ../model-sheets/sprites/, the OFL font VT323 in $FONTS.
Run: FONTS=<dir> python3 art/projectiles/build.py   (needs Pillow)
Writes: sprites/*.png (1x, transparent), sheet.png (review sheet, 4x), checks/*.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = Path(__file__).resolve().parent
sys.path.insert(0, str(S.parent / "style-frames"))
from compose import INK, NIGHT, PAPER, SLATE, checks, font, text  # noqa: E402

# palette (docs/explanation/style-guide-b.md §2 plus the object colours of §4)
RIM = (168, 240, 255)        # signal `player-shot`: the light rim every player projectile wears
MAGENTA = (255, 46, 136)     # signal `enemy-shot`
WHITE = (255, 255, 255)
ORANGE = (255, 159, 28)
PAPER_SH = (200, 194, 176)
LGREY, MGREY, DGREY = (201, 206, 216), (140, 147, 163), (86, 96, 122)
DESK, DESK_SH = (200, 180, 142), (158, 140, 106)
KEY = (70, 78, 98)
PHONE = (59, 69, 88)
SCREEN = (214, 246, 255)
YEL, YEL_HI, YEL_SH = (242, 201, 76), (251, 227, 138), (201, 150, 46)
WOOD, LEAD, ERASER = (230, 185, 138), (59, 69, 88), (232, 160, 168)
BEAM_EDGE = (95, 211, 230)
HEADER, HEADER_SH = (59, 69, 88), (40, 46, 62)   # the ticket's header stripe: dark slate, never magenta
LINE = (168, 172, 184)                            # blank text lines on the ticket

GAME_W, GAME_H = 640, 360
PLAYER_ALPHA = 191  # player projectiles at 75 % opacity: they sit behind the enemy shots


# ---------------------------------------------------------------- player projectiles (objects)

def canvas(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def with_rim(im):
    """Add the 1-game-pixel `player-shot` rim around the opaque pixels (no ink outline)."""
    w, h = im.size
    a = im.getchannel("A").point(lambda v: 255 if v > 0 else 0)
    big = Image.new("L", (w + 2, h + 2), 0)
    big.paste(a, (1, 1))
    ring = big.filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", out.size, RIM + (255,)), (0, 0), ring)
    out.paste(im, (1, 1), a)
    return out


def ticket():
    """Default skin: a support ticket (v2, Mark's mail of 3 Dec 2026: tickets are the player's
    bullet, make them read more clearly). A paper card pointing right with a dark header stripe at
    the front, two blank text lines, a folded top corner and a perforated tail. Clean, straight
    edges: the enemy's bad ticket (e_ticket) is torn, magenta and ink-outlined."""
    im, d = canvas(16, 8)
    d.rectangle([0, 0, 15, 7], fill=PAPER)
    d.rectangle([12, 0, 15, 7], fill=HEADER)             # header stripe at the front
    d.line([(12, 0), (12, 7)], fill=HEADER_SH)
    d.line([(3, 2), (9, 2)], fill=LINE)                  # blank text lines, no letters
    d.line([(3, 5), (7, 5)], fill=LINE)
    im.putpixel((15, 0), (0, 0, 0, 0))                   # folded corner
    im.putpixel((14, 0), PAPER_SH + (255,))
    im.putpixel((15, 1), PAPER_SH + (255,))
    for y in (1, 3, 5, 7):
        im.putpixel((0, y), (0, 0, 0, 0))                # perforated tail
    return with_rim(im)


def mouse():
    """A computer mouse from above; the cable is a trail drawn by the engine (trail: cable)."""
    im, d = canvas(12, 7)
    d.ellipse([0, 0, 11, 6], fill=LGREY)
    d.line([(1, 5), (10, 5)], fill=MGREY)
    d.point([(2, 6), (9, 6)], fill=MGREY)
    d.line([(7, 1), (7, 5)], fill=MGREY)      # seam between palm and buttons
    d.line([(9, 3), (11, 3)], fill=DGREY)     # split between the two buttons
    d.point([(8, 3)], fill=KEY)               # scroll wheel
    d.point([(2, 1), (3, 1)], fill=WHITE)     # highlight
    return with_rim(im)


def keyboard():
    """A short, heavy keyboard from above: beige case, blank keys, a dark front edge (weight)."""
    im, d = canvas(20, 9)
    d.rectangle([0, 0, 19, 8], fill=DESK)
    d.line([(0, 8), (19, 8)], fill=DESK_SH)
    d.line([(19, 0), (19, 8)], fill=DESK_SH)
    d.line([(0, 0), (18, 0)], fill=(226, 212, 180))
    for row, (y, x0) in enumerate([(2, 2), (4, 3), (6, 2)]):
        for x in range(x0, 18, 2):
            d.point([(x, y)], fill=KEY)
    d.line([(6, 6), (13, 6)], fill=KEY)       # space bar
    return with_rim(im)


def phone():
    """A phone from above with a blank glowing screen; it tumbles a quarter turn per bounce."""
    im, d = canvas(15, 8)
    d.rounded_rectangle([0, 0, 14, 7], radius=1, fill=PHONE)
    d.rectangle([2, 1, 12, 6], fill=SCREEN)
    d.point([(3, 2), (4, 2), (3, 3)], fill=WHITE)  # glare
    d.line([(1, 3), (1, 4)], fill=DGREY)            # earpiece
    d.point([(13, 3), (13, 4)], fill=DGREY)         # button
    return with_rim(im)


def pencil():
    """Mulder: a yellow pencil, point first. It pierces, so it is long and thin."""
    im, d = canvas(22, 4)
    d.rectangle([0, 0, 1, 3], fill=ERASER)
    d.rectangle([2, 0, 3, 3], fill=LGREY)
    d.line([(2, 3), (3, 3)], fill=MGREY)
    d.rectangle([4, 0, 17, 3], fill=YEL)
    d.line([(4, 0), (17, 0)], fill=YEL_HI)
    d.line([(4, 3), (17, 3)], fill=YEL_SH)
    d.line([(18, 0), (19, 0)], fill=WOOD)
    d.line([(18, 1), (20, 1)], fill=WOOD)
    d.line([(18, 2), (20, 2)], fill=WOOD)
    d.line([(18, 3), (19, 3)], fill=WOOD)
    d.point([(21, 1), (21, 2)], fill=LEAD)
    return with_rim(im)


def beam(length=24):
    """Laser: a beam the engine stretches; a round flare at the emitter end, a body that tiles."""
    im, d = canvas(length, 7)
    d.rectangle([3, 1, length - 1, 5], fill=RIM)
    d.rectangle([3, 2, length - 1, 4], fill=WHITE)
    d.ellipse([0, 0, 6, 6], fill=RIM)
    d.ellipse([1, 1, 5, 5], fill=WHITE)
    for x in range(8, length, 6):
        d.point([(x, 1)], fill=BEAM_EDGE)
    return im


PLAYER_SKINS = [
    # file, Dutch label, item (name is a placeholder until M2 item design), hint
    ("default", "standaard: ticket", "geen item (thema-standaard)", ticket),
    ("mouse", "muis + kabelspoor", "Tentakel-muis (homing)", mouse),
    ("keyboard", "toetsenbord", "Mechanisch Toetsenbord (zwaar, traag)", keyboard),
    ("phone", "telefoon", "Bedrijfstelefoon (stuitert)", phone),
    ("pencil", "potlood", "Mulder (doorboort)", pencil),
    ("beam", "laser", "Laserpointer (shape: laser)", beam),
]


def cable_trail(length=14, phase=0.0):
    """The mouse's trail: a 1-pixel cable in a soft wave behind the mouse, with the rim."""
    im, d = canvas(length, 7)
    for x in range(length):
        y = 3 + round(1.6 * math.sin((x + phase) / 2.2))
        d.point([(x, y)], fill=DGREY)
    return with_rim(im)


def mouse_with_trail():
    m = mouse()
    t = cable_trail()
    out, _ = canvas(t.size[0] + m.size[0] - 2, max(t.size[1], m.size[1]))
    out.paste(t, (0, (out.size[1] - t.size[1]) // 2), t)
    out.paste(m, (t.size[0] - 2, (out.size[1] - m.size[1]) // 2), m)
    return out


# ---------------------------------------------------------------- enemy projectiles (shapes)

def outlined(mask_draw, size, core):
    """Filled magenta shape, a light core, a 1-game-pixel ink outline: reads in greyscale."""
    w, h = size
    m = Image.new("L", (w, h), 0)
    mask_draw(ImageDraw.Draw(m), w, h)
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    big = Image.new("L", out.size, 0)
    big.paste(m, (1, 1))
    out.paste(Image.new("RGBA", out.size, INK + (255,)), (0, 0), big.filter(ImageFilter.MaxFilter(3)))
    out.paste(Image.new("RGBA", out.size, MAGENTA + (255,)), (0, 0), big)
    d = ImageDraw.Draw(out)
    core(d, w + 2, h + 2)
    return out


def e_circle():
    return outlined(lambda d, w, h: d.ellipse([0, 0, w - 1, h - 1], fill=255), (9, 9),
                    lambda d, w, h: d.rectangle([w // 2 - 1, h // 2 - 1, w // 2 + 1, h // 2 + 1], fill=WHITE))


def e_diamond():
    return outlined(lambda d, w, h: d.polygon([(w // 2, 0), (w - 1, h // 2), (w // 2, h - 1), (0, h // 2)], fill=255), (11, 11),
                    lambda d, w, h: d.polygon([(w // 2, h // 2 - 2), (w // 2 + 2, h // 2), (w // 2, h // 2 + 2), (w // 2 - 2, h // 2)], fill=WHITE))


def e_arrow():
    return outlined(lambda d, w, h: d.polygon([(0, 0), (w - 1, h // 2), (0, h - 1), (3, h // 2)], fill=255), (11, 9),
                    lambda d, w, h: d.line([(5, h // 2), (8, h // 2)], fill=WHITE))


def e_ticket():
    """The enemy's only shot in M1 (Mark's mail of 3 Dec 2026): a "bad ticket". The same idea as
    the player's ticket but in the enemy's language: filled magenta, a white core, a 1-pixel ink
    outline, torn zigzag ends, 100 % opacity, smaller (13x9 with the outline)."""
    def torn(d, w, h):
        d.polygon([(1, 0), (w - 2, 0), (w - 1, 1), (w - 2, 2), (w - 1, 3), (w - 2, 4), (w - 1, 5), (w - 2, 6),
                   (1, 6), (0, 5), (1, 4), (0, 3), (1, 2), (0, 1)], fill=255)
    return outlined(torn, (11, 7), lambda d, w, h: d.rectangle([4, 3, w - 5, h - 4], fill=WHITE))


def e_star():
    def star(d, w, h):
        cx, cy = (w - 1) / 2, (h - 1) / 2
        pts = []
        for i in range(16):
            r = (w / 2) if i % 2 == 0 else (w / 4.2)
            a = math.pi * i / 8
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=255)
    return outlined(star, (11, 11), lambda d, w, h: d.rectangle([w // 2 - 1, h // 2 - 1, w // 2 + 1, h // 2 + 1], fill=WHITE))


def e_wave(r=14):
    """The stand-up wave: a thick filled band (not a hollow line) with a white inner edge."""
    size = 2 * r + 1
    def band(d, w, h):
        d.ellipse([0, 0, w - 1, h - 1], fill=255)
        d.ellipse([3, 3, w - 4, h - 4], fill=0)
    return outlined(band, (size, size), lambda d, w, h: d.ellipse([4, 4, w - 5, h - 5], outline=WHITE))


def e_zone(r=22, t=0.6):
    """Deadline zone: floor magenta at 35 % with a crisp edge and a countdown ring (no number)."""
    s = 2 * r + 1
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=MAGENTA + (90,), outline=MAGENTA + (255,))
    d.arc([3, 3, s - 4, s - 4], start=-90, end=-90 + 360 * t, fill=WHITE + (255,), width=2)
    return im


def e_beam(length=40):
    """Enemy laser: a magenta beam with a white core and ink edges (never the player's white-cyan)."""
    im = Image.new("RGBA", (length, 7), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, length - 1, 6], fill=INK)
    d.rectangle([0, 1, length - 1, 5], fill=MAGENTA)
    d.rectangle([0, 3, length - 1, 3], fill=WHITE)
    return im


ENEMY_SHOTS = [
    ("e-circle", "cirkel: basisschot", e_circle),
    ("e-diamond", "ruit: tickets, verzoeken", e_diamond),
    ("e-arrow", "pijlpunt: gerichte schoten", e_arrow),
    ("e-star", "ster: bursts", e_star),
    ("e-wave", "dikke ring: golven", e_wave),
    ("e-ticket", "slecht ticket: het M1-vijandschot", e_ticket),
]


# ---------------------------------------------------------------- helpers

def rot(sprite, deg):
    """Rotate a pixel sprite and stay on the grid (8x up, rotate nearest, back down nearest).
    Production pre-renders 16 directions this way (tools/, M2); the engine never rotates freely."""
    k = 8
    big = sprite.resize((sprite.size[0] * k, sprite.size[1] * k), Image.Resampling.NEAREST)
    big = big.rotate(deg, resample=Image.Resampling.NEAREST, expand=True)
    w, h = big.size
    return big.resize((max(1, w // k), max(1, h // k)), Image.Resampling.NEAREST)


def fade(sprite, alpha):
    r, g, b, a = sprite.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: v * alpha // 255)))


def room():
    """The empty test room (generated, same style) reduced to the 640x360 game grid."""
    im = Image.open(S / "raw" / "room-empty.jpg").convert("RGB")
    small = im.resize((GAME_W, GAME_H), Image.Resampling.BOX)
    return small.quantize(colors=48, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")


def char(name):
    p = S.parent / "model-sheets" / "sprites" / f"{name}.png"
    return Image.open(p).convert("RGBA") if p.exists() else None


def hitbox(im, cx, cy):
    d = ImageDraw.Draw(im)
    d.rectangle([cx - 5, cy - 5, cx + 4, cy + 4], outline=ORANGE)
    d.rectangle([cx - 3, cy - 3, cx + 2, cy + 2], fill=INK)
    d.rectangle([cx - 2, cy - 2, cx + 1, cy + 1], fill=WHITE)


# ---------------------------------------------------------------- the review sheet

def sheet(sprites, enemy):
    k = 4
    W = 1376
    row_h = 150
    rows = len(sprites) + 1
    out = Image.new("RGB", (W, 90 + row_h * rows + 70), NIGHT)
    d = ImageDraw.Draw(out)
    d.fontmode = "1"
    fT, fL, fS = font("VT323-Regular.ttf", 44), font("VT323-Regular.ttf", 30), font("VT323-Regular.ttf", 24)
    text(d, (24, 18), "Projectielen, stijl A: speler = voorwerpen, vijand = vormen", fT, PAPER)
    text(d, (24, 62), "kolommen: speelgrootte 1x op donker en op vloer | 4x ter beoordeling | item en regel", fS, (150, 160, 180))
    floor = room().crop((250, 200, 330, 240))
    y = 90
    for key, label, item, im in sprites:
        d.rectangle([0, y, W, y + row_h - 8], fill=(26, 30, 42))
        cy = y + (row_h - 8) // 2
        # 1x on dark and on the floor
        out.paste(im, (40, cy - im.size[1] // 2), im)
        f = floor.copy()
        f.paste(im, ((80 - im.size[0]) // 2, (40 - im.size[1]) // 2), im)
        out.paste(f, (90, cy - 20))
        big = im.resize((im.size[0] * k, im.size[1] * k), Image.Resampling.NEAREST)
        out.paste(big, (220, cy - big.size[1] // 2), big)
        text(d, (420, cy - 34), label, fL, PAPER)
        text(d, (420, cy + 2), item, fS, (232, 245, 200))
        text(d, (W - 24, cy - 34), f"{im.size[0]}x{im.size[1]} px", fS, (150, 160, 180), anchor="ra")
        y += row_h
    # enemy shapes, same scale, for contrast
    d.rectangle([0, y, W, y + row_h - 8], fill=(40, 26, 40))
    cy = y + (row_h - 8) // 2
    text(d, (24, y + 6), "vijandschoten (ter vergelijking, zelfde schaal): gevulde vormen, lichte kern, inktrand", fS, PAPER)
    x = 40
    for key, label, im in enemy:
        big = im.resize((im.size[0] * k, im.size[1] * k), Image.Resampling.NEAREST)
        if big.size[1] > 110:
            big = im.resize((im.size[0] * 3, im.size[1] * 3), Image.Resampling.NEAREST)
        out.paste(big, (x, cy - big.size[1] // 2 + 12), big)
        text(d, (x, y + row_h - 34), label.split(":")[0], fS, (150, 160, 180))
        x += max(big.size[0], 150) + 60
    y += row_h
    text(d, (24, y + 14), "Speler: lichte rand, geen inktlijn, 75 % dekking. Vijand: magenta, witte kern, zwarte rand, 100 %.", fS, PAPER)
    return out


# ---------------------------------------------------------------- the stress test

def mock_room():
    """The approved direction-A gameplay mock (style frames) on the game grid, as a second
    background. It still has the frames' old hollow enemy shots baked in: they show the contrast."""
    im = Image.open(S.parent / "style-frames" / "a" / "gameplay.png").convert("RGB")
    return im.resize((GAME_W, GAME_H), Image.Resampling.BOX).quantize(
        colors=64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")


def stress(sprites, enemy, n_player=150, n_enemy=60, seed=20261203, bg=None, cast=True,
           order=("default", "mouse", "keyboard", "phone", "pencil", "default"), r_min=26):
    """About 150 player shots (all six skins, one sector each) and 60 enemy shots near the player.

    In a run a build has one skin; mixing them here tests every skin under the same load."""
    rnd = random.Random(seed)
    im = (bg or room()).convert("RGBA")
    px, py = (320, 236) if cast else (320, 219)  # the mock's own player stands at (320, 219)
    # characters at gameplay size
    for name, (x, y) in ([] if not cast else [("de-klant", (190, 150)), ("de-projectmanager", (450, 130)),
                         ("de-scrum-master", (520, 250)), ("de-stagiair", (120, 280))]):
        c = char(name)
        if c:
            im.paste(c, (x - c.size[0] // 2, y - c.size[1] // 2), c)
    im.alpha_composite(e_zone(), (430 - 22, 150 - 22))
    im.alpha_composite(e_zone(r=18, t=0.25), (230 - 18, 300 - 18))
    # player shots: six sectors around the player, fanning outward
    skins = {k: s for k, _, _, s in sprites}
    for i in range(n_player):
        sector = i % 6
        key = order[sector]
        a = -math.pi / 2 + (sector - 2.5) * (math.pi / 3.2) + rnd.uniform(-0.35, 0.35)
        r = rnd.uniform(r_min, 230)
        x, y = px + r * math.cos(a), py + r * math.sin(a) * 0.85
        spr = rot(skins[key] if key != "mouse" else mouse_with_trail(), -math.degrees(a))
        if 44 < y < GAME_H - 6 and 4 < x < GAME_W - 4:
            im.alpha_composite(fade(spr, PLAYER_ALPHA), (int(x - spr.size[0] / 2), int(y - spr.size[1] / 2)))
    # two laser beams (the laser skin) from the player
    for a in (-100, -70):
        b = rot(beam(120), -a)
        im.alpha_composite(fade(b, PLAYER_ALPHA), (int(px + 70 * math.cos(math.radians(a)) - b.size[0] / 2),
                                          int(py + 70 * math.sin(math.radians(a)) - b.size[1] / 2)))
    # enemies' shots on top (draw order: player shots under enemies' shots)
    shapes = [e for e in enemy if e[0] != "e-wave"]
    for i in range(n_enemy):
        key, _, s = shapes[i % len(shapes)]
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(18, 170)
        x, y = px + r * math.cos(a), py + r * math.sin(a) * 0.8
        spr = rot(s, rnd.choice([0, 45, 90, 135, 180, 225, 270, 315])) if key == "e-arrow" else s
        if 44 < y < GAME_H - 6:
            im.alpha_composite(spr, (int(x - spr.size[0] / 2), int(y - spr.size[1] / 2)))
    eb = rot(e_beam(160), 20)
    im.alpha_composite(eb, (360 - eb.size[0] // 2, 300 - eb.size[1] // 2))
    w = e_wave(30)
    im.alpha_composite(w, (520 - w.size[0] // 2, 250 - w.size[1] // 2))
    pl = char("speler")
    if pl and cast:
        im.alpha_composite(pl, (px - pl.size[0] // 2, py - pl.size[1] + 8))
    hitbox(im, px, py)
    return im.convert("RGB")


def save(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".jpg":
        im.convert("RGB").save(path, quality=88, optimize=True)
    else:
        im.save(path, optimize=True)
    print("wrote", path.relative_to(S), path.stat().st_size // 1024, "KiB")


def main():
    sprites = []
    for key, label, item, fn in PLAYER_SKINS:
        im = fn()
        save(im, S / "sprites" / f"{key}.png")
        sprites.append((key, label, item, im))
    save(cable_trail(), S / "sprites" / "trail-cable.png")
    enemy = []
    for key, label, fn in ENEMY_SHOTS:
        im = fn()
        save(im, S / "sprites" / f"{key}.png")
        enemy.append((key, label, im))
    save(e_zone(), S / "sprites" / "e-zone.png")
    save(e_beam(), S / "sprites" / "e-beam.png")
    shown = [(k, lab, it, mouse_with_trail() if k == "mouse" else im) for k, lab, it, im in sprites]
    save(sheet(shown, enemy), S / "sheet.png")
    st = stress(sprites, enemy)
    save(st.resize((GAME_W * 2, GAME_H * 2), Image.Resampling.NEAREST), S / "checks" / "stress-150.png")
    save(checks(st.resize((GAME_W * 4, GAME_H * 4), Image.Resampling.NEAREST), "a"), S / "checks" / "stress-150-checks.jpg")
    # the hardest case: one build, the brightest skin (paper tickets), fired from the player outward
    tk = stress(sprites, enemy, order=("default",) * 6, r_min=8, seed=7)
    save(tk.resize((GAME_W * 2, GAME_H * 2), Image.Resampling.NEAREST), S / "checks" / "tickets-150.png")
    save(checks(tk.resize((GAME_W * 4, GAME_H * 4), Image.Resampling.NEAREST), "a"), S / "checks" / "tickets-150-checks.jpg")
    mk = stress(sprites, enemy, bg=mock_room(), cast=False)
    save(mk.resize((GAME_W * 2, GAME_H * 2), Image.Resampling.NEAREST), S / "checks" / "on-mock-150.png")
    save(checks(mk.resize((GAME_W * 4, GAME_H * 4), Image.Resampling.NEAREST), "a"), S / "checks" / "on-mock-150-checks.jpg")


if __name__ == "__main__":
    main()
