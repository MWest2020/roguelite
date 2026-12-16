#!/usr/bin/env python3
"""v0.13 room kit, computers, lore terminals and vending machines for Theme B (code only).

Mark, 16 Dec 2026, on v0.12:
  "The obstacles should all have slight curved edges; now they are too sharp."
  "Corner terminal for lore (doesn't have to be on each floor, can have different skins or
   furniture) has the old sizing; same for vending machines."
  "All blowable computers now have a smile. Need variation: Windows-like logos every now and
   then; Mac-like on marketing, Windows-like on most, Linux-like on server/tech departments."

What this script does, on top of art/props-v12/build.py (imported, not copied):

* Rounded corners. Every filled box of 6x6 pixels or more is drawn with 1-pixel rounded corners
  (a desk's top, a drawer, a screen bezel), and before the ink outline goes round a piece, its
  silhouette loses its convex corners twice over (a 2-pixel rounded corner: the corner pixel,
  then the two next to it), so no piece has a sharp right-angled outline any more. Thin parts
  (a leg, a cable) keep their shape: a corner pixel only goes when the 2x2 block diagonally
  inside it is solid.
* Screen motifs. Each breakable computer (flat screen, CRT, tower PC) gets three more faces next
  to the AI's grin, all our own generic parodies, never a real logo or a real OS's look:
    pane    a literal four-paned window with a sill on a blue boot screen; two panes have
            pupils (the window looks at you)
    fruit   a pale screen with a rounded menu strip on top and a pear with two leaves (no bite,
            no apple) in the middle
    penguin a black text console with prompt lines and a round, penguin-ish bird in the corner
  Each with the same two damage stages (cracks) as the grin; the game picks a face per computer
  from theme.json `screenOs` (weights per department), view only.
* Lore terminals at the v0.12 scale, three skins: an old beige kiosk on a pedestal (terminal),
  a slim info column with a wall panel (terminal_b), a standing desk with an open laptop
  (terminal_c); each with a lit look (in reach). They stand on the Core's 44x22-unit corner
  footprint (22 px wide), drawn taller, not wider, so the obstacle still matches.
* Vending machines at the v0.12 scale (about a colleague's height): snack, coffee and the empty
  one, with their lit looks.

Run: uv run --quiet --with numpy --with pillow python art/props-v13/build.py
Writes: themes/b_helpdesk/room/*.png (the kit, rounded), themes/b_helpdesk/props/{screen,crt,
tower}[-<face>][-hit1|-hit2].png, screen-sus*, screen-hidden*, the wrecks, terminal*.png,
vending-*.png, docs/images/v0.13/art-props-before-after.png
"""
from __future__ import annotations

import importlib.util
import io
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
THEME = REPO / "themes" / "b_helpdesk"
ROOM = THEME / "room"
PROPS = THEME / "props"
DOCS = REPO / "docs" / "images" / "v0.13"
BASE_REV = "e87a0d0"  # v0.12 (#79): the "before" of the sheet

spec = importlib.util.spec_from_file_location("props12", REPO / "art" / "props-v12" / "build.py")
p12 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p12)
c = p12.c
INK = p12.INK
Sprite = p12.Sprite

# --- rounded corners ------------------------------------------------------------------------------

_plain_box = Sprite.box


def _round_box(self, x0, y0, x1, y1, fill, line=None):
    if x1 - x0 >= 5 and y1 - y0 >= 5:
        self.d.rounded_rectangle((x0, y0, x1, y1), radius=1, fill=fill, outline=line)
    else:
        _plain_box(self, x0, y0, x1, y1, fill, line)


def round_silhouette(img: Image.Image, passes: int = 2) -> Image.Image:
    """Clears convex corner pixels of the silhouette `passes` times: a pixel goes when one
    horizontal and one vertical neighbour are empty and the 2x2 block diagonally inside it is
    solid (so legs and cables keep their shape)."""
    a = np.asarray(img).copy()
    for _ in range(passes):
        s = a[..., 3] > 0
        H, W = s.shape
        p = np.zeros((H + 4, W + 4), bool)
        p[2:-2, 2:-2] = s
        at = lambda dy, dx: p[2 + dy:H + 2 + dy, 2 + dx:W + 2 + dx]
        cut = np.zeros_like(s)
        for sy in (-1, 1):
            for sx in (-1, 1):
                empty = ~at(sy, 0) & ~at(0, sx)
                inside = at(-sy, 0) & at(0, -sx) & at(-sy, -sx) & at(-2 * sy, -2 * sx) & at(-2 * sy, -sx) & at(-sy, -2 * sx)
                cut |= s & empty & inside
        a[cut] = 0
    return Image.fromarray(a, "RGBA")


_plain_done = Sprite.done


def _round_done(self):
    self.img = round_silhouette(self.img)
    self.d = ImageDraw.Draw(self.img)
    return _plain_done(self)


Sprite.box = _round_box
Sprite.done = _round_done

# --- screen faces ---------------------------------------------------------------------------------

BLUE = c((52, 104, 196))
BLUE_DK = c((34, 66, 140))
BLUE_HI = c((150, 196, 250))
PALE = c((226, 230, 236))
PALE_DK = c((180, 186, 198))
BAR = c((246, 246, 250))
PEAR = c((168, 214, 96))
PEAR_DK = c((112, 164, 70))
LEAF = p12.LEAF
LEAF_DK = p12.LEAF_DARK
CONSOLE = c((16, 20, 26))
PROMPT = c((110, 230, 140))
PROMPT_DK = c((60, 140, 86))
BIRD = c((40, 42, 56))
BELLY = c((240, 240, 236))
BEAK = c((240, 206, 70))  # a yellow, never the player's orange
GLOW = p12.GLOW
GLOW_HI = p12.GLOW_HI
FACE = "grin"

_v12_screen = p12.glow_screen


def face_screen(s: Sprite, x0, y0, x1, y1, kind="screen"):
    """The screen face for the current FACE (grin: the v0.12 face)."""
    if kind != "screen" or FACE == "grin":
        return _v12_screen(s, x0, y0, x1, y1, kind)
    w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    if FACE == "pane":
        s.box(x0, y0, x1, y1, BLUE)
        s.hline(x0, x1, y1, BLUE_DK)
        hw = max(4, min(w // 2 - 3, 9))
        hh = max(3, min(h // 2 - 3, 6))
        wx0, wy0, wx1, wy1 = cx - hw, cy - hh - 1, cx + hw, cy + hh - 1
        s.d.rectangle((wx0, wy0, wx1, wy1), fill=BLUE_HI, outline=BAR)
        s.vline(cx, wy0, wy1, BAR)
        s.hline(wx0, wx1, (wy0 + wy1) // 2, BAR)
        s.hline(wx0 - 1, wx1 + 1, wy1 + 1, BAR)  # the sill
        # two of the panes look at you
        s.px(cx - hw // 2, (wy0 + wy1) // 2 - 2 if hh > 3 else wy0 + 1, INK)
        s.px(cx + hw // 2 + 1, (wy0 + wy1) // 2 - 2 if hh > 3 else wy0 + 1, INK)
        # boot dots
        if y1 - wy1 >= 4:
            for k in range(3):
                s.px(cx - 2 + 2 * k, y1 - 2, BAR if k != 1 else BLUE_HI)
        return
    if FACE == "fruit":
        s.box(x0, y0, x1, y1, PALE)
        s.hline(x0, x1, y1, PALE_DK)
        s.d.rounded_rectangle((x0 + 1, y0 + 1, x1 - 1, y0 + 2), radius=1, fill=BAR)
        for k in range(3):
            s.px(x0 + 3 + 3 * k, y0 + 1, PALE_DK)
        # a pear: a small top, a round bottom, a stalk and two leaves, kept under the menu strip
        # and inside the screen on every kind (agy's review of #80)
        py = min(max(cy + 1, y0 + 10), y1 - 5)
        lt = max(py - 7, y0 + 3)
        s.d.ellipse((cx - 4, py - 1, cx + 3, py + 5), fill=PEAR, outline=PEAR_DK)
        s.d.ellipse((cx - 2, py - 4, cx + 1, py + 1), fill=PEAR, outline=PEAR_DK)
        s.px(cx - 1, py - 1, PEAR)
        s.px(cx, py - 1, PEAR)
        s.vline(cx, lt + 1, py - 4, c((96, 70, 44)))
        s.px(cx + 1, lt + 1, LEAF)
        s.px(cx + 2, lt + 1, LEAF)
        s.px(cx + 2, lt, LEAF)
        s.px(cx - 1, lt, LEAF_DK)
        s.px(cx - 2, lt, LEAF_DK)
        s.px(cx - 2, py + 2, c((206, 240, 150)))
        return
    if FACE == "penguin":
        s.box(x0, y0, x1, y1, CONSOLE)
        for k, ln in enumerate((7, 11, 5, 9)):
            yy = y0 + 2 + 3 * k
            if yy > y1 - 2:
                break
            s.px(x0 + 2, yy, PROMPT)
            s.hline(x0 + 4, min(x0 + 4 + ln, cx - 1), yy, PROMPT_DK)
        if y0 + 14 <= y1:
            s.box(x0 + 4, y0 + 14, x0 + 5, y0 + 14, PROMPT)  # the cursor
        # the bird: round body, white belly, yellow beak and feet
        # the bird's head stays on the screen on the smaller screens too (agy's review of #80)
        bx, by = x1 - 7, min(y1 - 1, max(y1 - 2, y0 + 14))
        s.d.ellipse((bx - 4, by - 9, bx + 4, by), fill=BIRD)
        s.d.ellipse((bx - 2, by - 6, bx + 2, by), fill=BELLY)
        s.d.ellipse((bx - 3, by - 13, bx + 3, by - 7), fill=BIRD)
        # the possessed glow in its eyes: the AI is in this one too
        s.px(bx - 1, by - 11, GLOW)
        s.px(bx + 1, by - 11, GLOW)
        s.px(bx, by - 9, BEAK)
        s.px(bx + 1, by - 9, BEAK)
        s.hline(bx - 3, bx - 1, by, BEAK)
        s.hline(bx + 1, bx + 3, by, BEAK)
        return
    raise ValueError(FACE)


p12.glow_screen = face_screen
FACES = ["grin", "pane", "fruit", "penguin"]

# --- lore terminals -------------------------------------------------------------------------------

BEIGE = p12.BEIGE
BEIGE_DARK = p12.BEIGE_DARK
METAL = p12.METAL
METAL_LIGHT = p12.METAL_LIGHT
METAL_DARK = p12.METAL_DARK
WOOD = p12.WOOD
WOOD_TOP = p12.WOOD_TOP
WOOD_DARK = p12.WOOD_DARK
TEXT_GREEN = c((96, 220, 120))
TEXT_GREEN_DK = c((40, 110, 66))
TEXT_AMBER = c((250, 200, 90))
SCREEN_DIM = c((26, 50, 40))
SCREEN_LIT = c((36, 78, 58))
LIT_HALO = c((200, 255, 210))


def text_lines(s: Sprite, x0, y0, x1, y1, col, dim, lit):
    for k, y in enumerate(range(y0 + 2, y1 - 1, 2)):
        ln = (x1 - x0 - 4) - (k * 3) % 7
        s.hline(x0 + 2, x0 + 2 + max(2, ln), y, col if (lit or k % 2 == 0) else dim)


def terminal_kiosk(lit: bool) -> Image.Image:
    """An old beige terminal on a pedestal: a CRT head, a keyboard shelf, a column. 24x50."""
    W, H = 24, 50
    s = p12.padded(W, H)
    # the column and its foot
    s.box(9, 26, 16, 46, BEIGE_DARK, line=INK)
    s.hline(10, 15, 30, BEIGE)
    s.box(4, 45, 21, 50, METAL_DARK, line=INK)
    s.hline(5, 20, 46, METAL)
    # keyboard shelf
    s.box(2, 23, 23, 27, BEIGE, line=INK)
    for x in range(4, 22, 2):
        s.px(x, 25, BEIGE_DARK)
    # the CRT head
    s.box(2, 1, 23, 22, BEIGE, line=INK)
    s.hline(3, 22, 2, c((236, 230, 212)))
    s.box(4, 4, 21, 18, INK)
    scr = SCREEN_LIT if lit else SCREEN_DIM
    s.box(5, 5, 20, 17, scr)
    text_lines(s, 5, 5, 20, 17, TEXT_GREEN, TEXT_GREEN_DK, lit)
    s.px(19, 16, TEXT_GREEN if lit else TEXT_GREEN_DK)  # cursor
    s.box(17, 19, 19, 20, c((90, 200, 120)) if lit else c((60, 110, 80)))
    s.hline(4, 9, 20, BEIGE_DARK)
    if lit:
        s.hline(6, 8, 6, LIT_HALO)
    return s.done()


def terminal_panel(lit: bool) -> Image.Image:
    """A slim info column with a tall panel screen and a little card reader. 22x52."""
    W, H = 22, 52
    s = p12.padded(W, H)
    s.box(8, 30, 15, 48, METAL_DARK, line=INK)
    s.vline(10, 31, 47, METAL)
    s.box(4, 47, 19, 52, METAL_DARK, line=INK)
    s.box(1, 1, 22, 31, c((58, 64, 82)), line=INK)
    s.hline(2, 21, 2, c((96, 104, 126)))
    s.box(3, 4, 20, 26, INK)
    scr = c((30, 60, 120)) if not lit else c((44, 92, 170))
    s.box(4, 5, 19, 25, scr)
    s.box(4, 5, 19, 7, c((70, 130, 220)) if lit else c((46, 84, 150)))
    text_lines(s, 4, 8, 19, 25, c((190, 220, 255)) if lit else c((120, 150, 200)), c((70, 100, 160)), lit)
    s.box(9, 34, 14, 37, c((30, 32, 40)), line=INK)  # card reader
    s.px(11, 35, c((90, 200, 120)) if lit else c((60, 110, 80)))
    if lit:
        s.hline(5, 7, 9, c((230, 240, 255)))
    return s.done()


def terminal_laptop(lit: bool) -> Image.Image:
    """A small standing desk with an open laptop and a mug. 26x40."""
    W, H = 26, 40
    s = p12.padded(W, H)
    # the desk: top, a shelf, two legs
    s.box(1, 20, 26, 24, WOOD_TOP, line=INK)
    s.hline(2, 25, 24, WOOD)
    for lx in (3, 21):
        s.box(lx, 25, lx + 3, 40, WOOD_DARK, line=INK)
    s.box(5, 32, 22, 34, WOOD, line=INK)
    # the laptop: lid up, base on the desk
    s.box(5, 6, 21, 19, METAL_DARK, line=INK)
    scr = SCREEN_LIT if lit else SCREEN_DIM
    s.box(7, 8, 19, 17, scr)
    text_lines(s, 7, 8, 19, 17, TEXT_AMBER if lit else c((170, 140, 70)), c((110, 90, 50)), lit)
    s.box(3, 19, 23, 21, METAL_LIGHT, line=INK)
    p12.mug(s, 23, 15)
    if lit:
        s.hline(8, 10, 9, LIT_HALO)
    return s.done()

# --- vending machines -----------------------------------------------------------------------------

CAB = c((52, 60, 84))
CAB_HI = c((82, 92, 122))
CAB_DK = c((34, 38, 56))
GLASS = c((150, 190, 210))
GLASS_DK = c((96, 130, 154))
SNACKS = [c((229, 72, 77)), c((242, 210, 75)), c((77, 163, 255)), c((98, 196, 110)), c((150, 110, 226)), c((240, 140, 170))]
COFFEE_BODY = c((70, 46, 36))
COFFEE_HI = c((120, 80, 58))


def vending_cabinet(s: Sprite, W, H, lit: bool):
    s.box(1, 3, W, H - 2, CAB, line=INK)
    s.hline(2, W - 1, 4, CAB_HI)
    s.vline(2, 5, H - 4, CAB_HI)
    s.box(1, 0, W, 4, CAB_DK, line=INK)  # the lit header
    s.hline(3, W - 2, 2, c((240, 240, 200)) if lit else c((150, 150, 130)))
    s.box(3, H - 3, 6, H, CAB_DK, line=INK)  # feet
    s.box(W - 5, H - 3, W - 2, H, CAB_DK, line=INK)


def vending_snack(mode: str) -> Image.Image:
    """A glass-front snack machine with rows of snacks on spirals, a keypad and a drawer. 32x60."""
    W, H = 32, 60
    s = p12.padded(W, H)
    lit = mode == "lit"
    vending_cabinet(s, W, H, lit)
    s.box(3, 7, 22, 47, INK)
    s.box(4, 8, 21, 46, GLASS_DK if mode != "lit" else GLASS)
    for row in range(5):
        y = 10 + row * 7
        s.hline(4, 21, y + 5, c((60, 70, 90)))
        if mode == "empty":
            if row == 3:
                s.box(13, y + 1, 15, y + 4, SNACKS[1])
            continue
        for k in range(4):
            col = SNACKS[(row * 2 + k) % len(SNACKS)]
            s.box(5 + k * 4, y + 1, 7 + k * 4, y + 4, col)
            s.px(5 + k * 4, y + 1, c((255, 255, 255)))
    # glass glare
    for k in range(6):
        s.px(18 - k, 9 + k * 3, c((220, 236, 244)))
    # keypad column
    s.box(24, 8, 30, 30, CAB_DK, line=INK)
    s.box(25, 10, 29, 12, c((90, 200, 120)) if mode != "empty" else c((229, 72, 77)))
    for y in range(15, 28, 3):
        s.hline(25, 29, y, METAL_LIGHT if lit else METAL)
    s.box(25, 33, 29, 37, METAL_DARK, line=INK)  # coin slot
    s.vline(27, 34, 36, INK)
    # the drawer
    s.box(4, 49, 21, 55, CAB_DK, line=INK)
    s.hline(7, 18, 51, c((20, 22, 30)))
    return s.done()


def vending_coffee(lit: bool) -> Image.Image:
    """A coffee machine: a big picture of a steaming cup, buttons, a cup bay. 30x60."""
    W, H = 30, 60
    s = p12.padded(W, H)
    vending_cabinet(s, W, H, lit)
    # the picture panel
    s.box(3, 7, W - 2, 28, COFFEE_BODY, line=INK)
    s.hline(4, W - 3, 8, COFFEE_HI)
    s.d.rounded_rectangle((9, 15, 20, 25), radius=2, fill=c("paper"), outline=INK)
    s.hline(10, 19, 16, c("coffee"))
    s.d.arc((18, 17, 23, 22), 270, 90, fill=INK)
    for k, x in enumerate((11, 14, 17)):
        s.vline(x, 10 + (k % 2), 13 + (k % 2), c((230, 230, 230)) if lit else c((170, 160, 150)))
    # buttons and a display
    s.box(3, 30, W - 2, 38, CAB_DK, line=INK)
    s.box(5, 32, 14, 36, c((90, 200, 120)) if lit else c((50, 110, 70)))
    for k in range(3):
        s.box(17 + k * 4, 32, 19 + k * 4, 34, METAL_LIGHT if lit else METAL)
    # the cup bay
    s.box(8, 41, W - 7, 54, INK)
    s.box(9, 42, W - 8, 53, c((24, 26, 34)))
    s.box(12, 48, 17, 53, c("paper"))
    s.hline(12, 17, 48, c("coffee"))
    s.box(9, 52, W - 8, 53, METAL_DARK)
    return s.done()

# --- output ---------------------------------------------------------------------------------------


def old(rel: str) -> Image.Image | None:
    try:
        data = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE_REV}:themes/b_helpdesk/{rel}"],
                              check=True, capture_output=True).stdout
    except subprocess.CalledProcessError:
        return None
    return Image.open(io.BytesIO(data)).convert("RGBA")


def sheet(rows: list[list[Image.Image]], path: Path, z: int = 4) -> None:
    W = max(sum(i.width + 6 for i in r) for r in rows) + 6
    H = sum(max(i.height for i in r) + 12 for r in rows) + 6
    out = Image.new("RGBA", (W, H), c("carpet"))
    y = 6
    for r in rows:
        rh = max(i.height for i in r)
        x = 6
        for i in r:
            out.alpha_composite(i, (x, y + rh - i.height))
            x += i.width + 6
        y += rh + 12
    out.resize((W * z, H * z), Image.NEAREST).save(path)


def main() -> None:
    global FACE
    kit = {
        "workstation.png": p12.workstation_front(),
        "workstation-back.png": p12.workstation_back(),
        "meeting-table.png": p12.meeting_table(),
        "copier-station.png": p12.copier_station(),
        "planter.png": p12.planter(),
        "desk.png": p12.wall_desk(0),
        "desk-b.png": p12.wall_desk(1),
        "desk-back.png": p12.wall_desk_back(),
        "copier.png": p12.wall_copier(),
        "printer.png": p12.wall_printer(),
        "cabinet.png": p12.wall_cabinet(),
        "cooler.png": p12.wall_cooler(),
        "plant.png": p12.big_plant(),
        "plant-small.png": p12.small_plant(),
    }
    for name, img in kit.items():
        img.save(ROOM / name)
    faces = {}
    for face in FACES:
        FACE = face
        for kind in ("screen", "crt", "tower"):
            img, rect = p12.computer(kind)
            base = kind if face == "grin" else f"{kind}-{face}"
            img.save(PROPS / f"{base}.png")
            p12.damaged(img, rect, 1).save(PROPS / f"{base}-hit1.png")
            p12.damaged(img, rect, 2).save(PROPS / f"{base}-hit2.png")
            faces[base] = img
    FACE = "grin"
    for kind, base in (("sus", "screen-sus"), ("hidden", "screen-hidden")):
        img, rect = p12.computer(kind)
        img.save(PROPS / f"{base}.png")
        p12.damaged(img, rect, 1).save(PROPS / f"{base}-hit1.png")
        p12.damaged(img, rect, 2).save(PROPS / f"{base}-hit2.png")
    for kind in ("screen", "crt", "tower"):
        p12.wreck(kind).save(PROPS / f"{kind}-broken.png")
    terms = {}
    for key, fn in (("terminal", terminal_kiosk), ("terminal-b", terminal_panel), ("terminal-c", terminal_laptop)):
        for lit in (False, True):
            img = fn(lit)
            name = key + ("-lit" if lit else "")
            img.save(PROPS / f"{name}.png")
            terms[name] = img
    vend = {
        "vending-snack.png": vending_snack("normal"),
        "vending-snack-lit.png": vending_snack("lit"),
        "vending-empty.png": vending_snack("empty"),
        "vending-coffee.png": vending_coffee(False),
        "vending-coffee-lit.png": vending_coffee(True),
    }
    for name, img in vend.items():
        img.save(PROPS / name)
    DOCS.mkdir(parents=True, exist_ok=True)
    before_kit = [old(f"room/{n}") for n in ("workstation.png", "meeting-table.png", "copier-station.png", "planter.png", "cabinet.png", "desk.png")]
    after_kit = [kit[n] for n in ("workstation.png", "meeting-table.png", "copier-station.png", "planter.png", "cabinet.png", "desk.png")]
    before_tv = [old(f"props/{n}") for n in ("terminal.png", "terminal-lit.png", "vending-snack.png", "vending-coffee.png", "vending-empty.png")]
    after_tv = [terms[n] for n in ("terminal", "terminal-lit", "terminal-b", "terminal-b-lit", "terminal-c", "terminal-c-lit")] + \
        [vend[n] for n in ("vending-snack.png", "vending-snack-lit.png", "vending-coffee.png", "vending-empty.png")]
    comp_rows = [[faces[k if f == "grin" else f"{k}-{f}"] for f in FACES] + [Image.open(PROPS / (f"{k}-{FACES[i]}-hit2.png" if i else f"{k}-hit2.png")) for i in (1, 3)]
                 for k in ("screen", "crt", "tower")]
    sheet([[i for i in before_kit if i is not None], after_kit, [i for i in before_tv if i is not None], after_tv] + comp_rows,
          DOCS / "art-props-before-after.png")
    print("props written")


if __name__ == "__main__":
    main()
