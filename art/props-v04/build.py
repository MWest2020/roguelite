#!/usr/bin/env python3
"""Pixel-by-pixel sprite generator for the Lectern of the Elder Greats."""

from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "out"
BASE_ROOM = Path("/home/agent/.worktrees/roguelite-v04-ascent/themes/b_helpdesk/room/base.png")


def hx(s: str, a: int = 255) -> tuple[int, int, int, int]:
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


# Forbidden colors (never use anywhere in generated sprites)
FORBIDDEN_RGB = {
    (0xFF, 0x2E, 0x88),  # enemy-shot magenta
    (0xFF, 0x9F, 0x1C),  # player orange
}

# Core game ink & transparency
INK = hx("#14121C")
SHADOW = hx("#14121C", 165)
CLEAR = (0, 0, 0, 0)

# Dark-violet stone ramp (3 crisp shades, top-left lit)
STONE_HI = hx("#755D9F")   # crisp top-left stone bevel highlight
STONE_MD = hx("#4E3B72")   # primary dark-violet stone
STONE_DK = hx("#31224C")   # shaded right side, overhang, carved recess

# Open thick agenda book ramp (normal: blank cream/off-white pages, 3 shades)
PAGE_HI = hx("#F4F1E8")    # theme PAPER (bright top-left open page)
PAGE_MD = hx("#D6DCE0")    # gently shaded right page & thick left page-stack
PAGE_DK = hx("#95A2B6")    # center spine fold & thick right page-stack
COVER_DK = hx("#231738")   # dark bound book cover corners & spine foot

# Open book ramp (lit: glowing teal-white pages, 3 shades)
LIT_PAGE_HI = hx("#FFFFFF")
LIT_PAGE_MD = hx("#D4FFF7")
LIT_PAGE_DK = hx("#7CF5DF")

# Cosmic teal glow & carved eye dots (3 shades, anchored to theme possessed #2DE2C4)
TEAL_HI = hx("#9CFCEB")    # bright teal-white glow (lit glow line & lit eyes)
TEAL_MD = hx("#2DE2C4")    # theme POSSESSED teal
TEAL_DK = hx("#188A7A")    # shaded teal glow line on right/bottom

# Lit outer outline halo (matches props-v03 add_halo style, in bright teal-white)
LIT_HALO = hx("#B8FFF2", 220)


class Canvas:
    """Crisp pixel-grid RGBA drawing surface (no anti-aliasing, no gradients)."""

    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h
        self.img = Image.new("RGBA", (w, h), CLEAR)
        self.px = self.img.load()

    def p(self, x: int, y: int, c: tuple[int, int, int, int]):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = c

    def get(self, x: int, y: int) -> tuple[int, int, int, int]:
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[x, y]
        return CLEAR

    def rect(self, x0: int, y0: int, x1: int, y1: int, c: tuple[int, int, int, int]):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p(x, y, c)

    def hline(self, x0: int, x1: int, y: int, c: tuple[int, int, int, int]):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.p(x, y, c)

    def vline(self, x: int, y0: int, y1: int, c: tuple[int, int, int, int]):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.p(x, y, c)

    def outline(self, col=INK, diag=False, ignore_alpha_below=200):
        """Add a 1px outline around solid pixels into transparent neighbors."""
        coords = []
        nbrs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diag:
            nbrs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        for y in range(self.h):
            for x in range(self.w):
                if self.px[x, y][3] < ignore_alpha_below:
                    for dx, dy in nbrs:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.w and 0 <= ny < self.h:
                            if self.px[nx, ny][3] >= ignore_alpha_below:
                                coords.append((x, y))
                                break
        for x, y in coords:
            if self.px[x, y][3] == 0:
                self.px[x, y] = col

    def floor_shadow(self, x0: int, x1: int, y0: int, rows: int = 2, col=SHADOW):
        """Draw a 1-2 row dithered dark floor shadow underneath an object."""
        for r in range(rows):
            y = y0 + r
            inset = r
            for x in range(x0 + inset, x1 - inset + 1):
                if self.get(x, y)[3] == 0:
                    if r == 0 and (x == x0 or x == x1):
                        if (x + y) % 2 == 0:
                            self.p(x, y, col)
                    elif r == rows - 1 and rows > 1:
                        if x in (x0 + inset, x1 - inset):
                            if (x + y) % 2 == 0:
                                self.p(x, y, col)
                        else:
                            self.p(x, y, col)
                    else:
                        self.p(x, y, col)


def add_halo(img: Image.Image, halo_color=LIT_HALO, max_y: int | None = None) -> Image.Image:
    """Return a copy of img with a 1px bright halo around opaque pixels (kept above floor shadow)."""
    w, h = img.size
    out = img.copy()
    src = img.load()
    dst = out.load()
    y_lim = h if max_y is None else min(h, max_y + 1)
    for y in range(y_lim):
        for x in range(w):
            if src[x, y][3] == 0:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] == 255:
                        dst[x, y] = halo_color
                        break
    return out


def make_lectern(lit: bool = False) -> Image.Image:
    """Build lectern.png or lectern-lit.png (21x26, bottom-center anchored)."""
    c = Canvas(21, 26)

    if lit:
        pg_hi = LIT_PAGE_HI
        pg_md = LIT_PAGE_MD
        pg_dk = LIT_PAGE_DK
        glow_hi = TEAL_HI
        glow_md = TEAL_HI
        glow_dk = TEAL_MD
        eye_c = TEAL_HI
    else:
        pg_hi = PAGE_HI
        pg_md = PAGE_MD
        pg_dk = PAGE_DK
        glow_hi = TEAL_MD
        glow_md = TEAL_MD
        glow_dk = TEAL_DK
        eye_c = TEAL_MD

    # ------------------------------------------------------------------
    # 1. SLANTED DARK-VIOLET STONE READING DESK (3/4 top-down, y=3..10)
    # ------------------------------------------------------------------
    # Perspective foreshortening: narrower back (y=3: x=3..17), wider front (y=4..9: x=2..18)
    c.hline(3, 17, 3, STONE_HI)
    c.p(17, 3, STONE_MD)
    c.rect(2, 4, 18, 9, STONE_MD)
    c.vline(2, 4, 8, STONE_HI)    # left lit stone bevel
    c.vline(18, 4, 9, STONE_DK)   # right shaded stone bevel

    # Front book-stop lip (y=9) catching top-left light
    c.hline(2, 10, 9, STONE_HI)
    c.hline(11, 17, 9, STONE_MD)
    c.p(18, 9, STONE_DK)

    # Shaded underside overhang beneath the slanted lectern desk (y=10)
    c.hline(3, 17, 10, STONE_DK)
    c.p(3, 10, STONE_MD)

    # ------------------------------------------------------------------
    # 2. THIN TEAL GLOW LINE AROUND THE OPEN BOOK (y=2..8, x=3..17)
    # ------------------------------------------------------------------
    # Top glow edge arches over left & right pages, dipping at center spine (x=10)
    c.hline(4, 9, 2, glow_hi)
    c.hline(11, 16, 2, glow_md)
    # Left & right thin 1px teal glow lines beside the book on the stone desk
    c.vline(3, 3, 7, glow_hi)
    c.p(3, 7, glow_md)
    c.vline(17, 3, 7, glow_dk)
    c.p(17, 3, glow_md)
    # Bottom thin teal glow line tucked along the base of the thick book (y=8)
    c.hline(4, 9, 8, glow_md)
    c.hline(11, 16, 8, glow_dk)
    c.p(10, 8, COVER_DK)          # bound spine foot breaks the bottom glow line

    # ------------------------------------------------------------------
    # 3. OPEN THICK AGENDA BOOK (blank pages, no text, x=4..16, y=3..7)
    # ------------------------------------------------------------------
    # Wide open double-page spread (left page x=4..9, spine x=10, right page x=11..16)
    # Left blank page (x=4..9, y=3..6) — bright top-left lit paper
    c.rect(4, 3, 9, 6, pg_hi)
    c.vline(9, 3, 6, pg_md)       # gentle page curve dipping toward center spine

    # Right blank page (x=11..16, y=3..6) — gently shaded 3/4 spread
    c.rect(11, 3, 16, 6, pg_md)
    c.hline(12, 16, 3, pg_hi)     # top catchlight along upper page edge
    c.vline(11, 3, 6, pg_dk if not lit else pg_md)

    # Crisp 1px open book spine fold (x=10, y=3..7)
    c.vline(10, 3, 6, pg_dk)
    c.p(10, 3, COVER_DK if not lit else TEAL_DK)  # subtle spine top notch
    c.p(10, 7, COVER_DK)          # dark bound spine foot

    # Thick page-stack edge along bottom of the open agenda book (y=7)
    c.hline(4, 8, 7, pg_md)       # thick left page stack
    c.p(9, 7, pg_dk)              # curve into center spine
    c.hline(11, 16, 7, pg_dk)     # thick shaded right page stack

    # ------------------------------------------------------------------
    # 4. CARVED DARK-VIOLET STONE COLUMN / PEDESTAL (x=5..15, y=11..19)
    # ------------------------------------------------------------------
    # Shadowed collar directly under desktop overhang (y=11)
    c.hline(5, 15, 11, STONE_DK)
    c.p(5, 11, STONE_MD)

    # Upright stone pillar (x=5..15, y=12..19)
    c.rect(5, 12, 15, 19, STONE_MD)
    c.vline(5, 12, 19, STONE_HI)   # left lit bevel
    c.vline(15, 12, 19, STONE_DK)  # right shaded edge

    # Recessed carved stone front panel (x=6..14, y=12..18)
    c.rect(6, 12, 14, 18, STONE_DK)
    # Inner bottom-right bevel catches light from top-left
    c.hline(6, 14, 18, STONE_MD)
    c.vline(14, 13, 18, STONE_MD)
    c.p(14, 18, STONE_HI)

    # Three small teal eye-like dots carved into the front (for the 3 Elder Greats)
    eyes = [
        (10, 14),  # upper center eye
        (8, 17),   # lower-left eye
        (12, 17),  # lower-right eye
    ]
    for ex, ey in eyes:
        c.p(ex - 1, ey, INK)
        c.p(ex + 1, ey, INK)
        c.p(ex, ey, eye_c)

    # ------------------------------------------------------------------
    # 5. STEPPED STONE PLINTH / BASE STANDING ON BOTTOM ROWS (y=20..23)
    # ------------------------------------------------------------------
    # Upper step (x=4..16, y=20..21)
    c.rect(4, 20, 16, 21, STONE_MD)
    c.hline(4, 15, 20, STONE_HI)
    c.vline(4, 20, 21, STONE_HI)
    c.vline(16, 20, 21, STONE_DK)
    c.hline(5, 16, 21, STONE_DK)

    # Wide bottom stone foot (x=3..17, y=22..23)
    c.rect(3, 22, 17, 23, STONE_MD)
    c.hline(3, 16, 22, STONE_HI)
    c.vline(3, 22, 23, STONE_HI)
    c.vline(17, 22, 23, STONE_DK)
    c.hline(3, 17, 23, STONE_DK)

    # ------------------------------------------------------------------
    # 6. 1-PIXEL INK OUTLINE (#14121C) + LIT HALO + FLOOR SHADOW
    # ------------------------------------------------------------------
    c.outline(INK, diag=False)

    if lit:
        # Brighten outline with a 1px teal-white halo up to the floor line (y <= 24),
        # keeping the grounded dark floor shadow intact on the bottom row (y = 25).
        img = add_halo(c.img, LIT_HALO, max_y=24)
        c2 = Canvas(21, 26)
        c2.img = img
        c2.px = c2.img.load()
        c2.floor_shadow(2, 18, 24, rows=2)
        return c2.img

    c.floor_shadow(2, 18, 24, rows=2)
    return c.img


def verify_sprite(name: str, img: Image.Image):
    px = img.load()
    w, h = img.size
    unique_rgb = set()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 0:
                if (r, g, b) in FORBIDDEN_RGB:
                    raise AssertionError(f"Forbidden color #{r:02X}{g:02X}{b:02X} in {name} at ({x},{y})")
                unique_rgb.add((r, g, b))
    for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        assert px[cx, cy][3] == 0, f"{name} corner ({cx},{cy}) not transparent"
    has_bottom = any(px[x, h - 1][3] > 0 for x in range(w))
    assert has_bottom, f"{name} does not reach bottom row"
    print(f"Verified {name}: {w}x{h}, {len(unique_rgb)} RGB colors, clean corners, grounded bottom.")


def make_preview(lectern: Image.Image, lectern_lit: Image.Image) -> Image.Image:
    """Create out/preview.png showing 1x and 4x on #241638 floor and Helpdesk carpet."""
    w, h = lectern.size
    scale = 4

    pad_x = 12
    pad_y = 10
    gap = 14
    strip_w = pad_x * 2 + w * 2 + gap
    strip_h = pad_y * 2 + h

    # Background 1: Dark violet floor (#241638)
    violet_1x = Image.new("RGBA", (strip_w, strip_h), hx("#241638"))
    violet_1x.alpha_composite(lectern, (pad_x, pad_y))
    violet_1x.alpha_composite(lectern_lit, (pad_x + w + gap, pad_y))
    violet_4x = violet_1x.resize((strip_w * scale, strip_h * scale), Image.NEAREST)

    # Background 2: Helpdesk carpet cropped cleanly from room/base.png
    room = Image.open(BASE_ROOM).convert("RGBA")
    carpet_crop = room.crop((140, 100, 140 + strip_w, 100 + strip_h))
    carpet_1x = carpet_crop.copy()
    carpet_1x.alpha_composite(lectern, (pad_x, pad_y))
    carpet_1x.alpha_composite(lectern_lit, (pad_x + w + gap, pad_y))
    carpet_4x = carpet_1x.resize((strip_w * scale, strip_h * scale), Image.NEAREST)

    margin = 12
    mid_gap = 12
    total_w = margin * 2 + strip_w + mid_gap + strip_w * scale
    total_h = margin * 2 + (strip_h * scale) * 2 + mid_gap
    sheet = Image.new("RGBA", (total_w, total_h), INK)

    row1_y = margin
    sheet.paste(violet_1x, (margin, row1_y + (strip_h * scale - strip_h) // 2))
    sheet.paste(violet_4x, (margin + strip_w + mid_gap, row1_y))

    row2_y = margin + strip_h * scale + mid_gap
    sheet.paste(carpet_1x, (margin, row2_y + (strip_h * scale - strip_h) // 2))
    sheet.paste(carpet_4x, (margin + strip_w + mid_gap, row2_y))

    return sheet


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lectern = make_lectern(lit=False)
    lectern_lit = make_lectern(lit=True)

    verify_sprite("out/lectern.png", lectern)
    verify_sprite("out/lectern-lit.png", lectern_lit)

    lectern.save(OUT_DIR / "lectern.png")
    lectern_lit.save(OUT_DIR / "lectern-lit.png")

    preview = make_preview(lectern, lectern_lit)
    preview.save(OUT_DIR / "preview.png")
    print(f"Wrote {OUT_DIR / 'lectern.png'}, {OUT_DIR / 'lectern-lit.png'}, {OUT_DIR / 'preview.png'}")


if __name__ == "__main__":
    main()
