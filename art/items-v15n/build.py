#!/usr/bin/env python3
"""v0.15n item icons: every item gets its own icon, all in one style (docs/reference/item-icons.md).

Mark's mail of 21 Dec 2026 on polish-4: "kunnen we qua items deze stijl benaderen?" with a reference
sheet of item icons. Concepts only (AGENTS.md rule 2): we took the general qualities (one clear
object per icon, a bold dark outline, a strong silhouette, a small palette with one accent, light
from one side, no noise), never a shape, an item or a name.

The maps in icons.py are flat colour: a lowercase letter is a ramp's base colour, an uppercase
letter its shadow tone, `k` ink, `w` the one white glint, `.` empty. This script does the rest the
same way for every icon:

  1. form light from the top left: the top edge of a colour area gets the ramp's light tone, its
     bottom and right edges the shadow tone (areas thinner than 2 px stay flat, so lines stay lines);
  2. a 1 px ink outline around the silhouette (8-neighbour: as thick on a diagonal as on a straight);
  3. the icon centred on the 16x16 grid (the map is at most 14x14 inside the outline);
  4. checks: the grid, the outline is closed, only palette colours, at most one accent ramp and it
     is the item category's accent (or a listed own-colour exception).

Writes themes/b_helpdesk/props/icon-*.png (the existing paths keep their names), the eye looks of
the two blinking icons, and the sheet docs/images/v0.15n/item-icons.png.

    uv run --quiet --with pillow python art/items-v15n/build.py [--sheet-only]
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
THEME = REPO / "themes" / "b_helpdesk"
sys.path.insert(0, str(HERE))
from icons import ICONS, LOOKS  # noqa: E402

GRID = 16
INSIDE = GRID - 2
INK = (20, 18, 28, 255)
WHITE = (255, 255, 255, 255)

# Ramps: dark, base, light. Neutral materials first, then the six accents.
RAMPS = {
    "d": ((52, 56, 74), (84, 91, 114), (126, 134, 160)),    # charcoal plastic (light enough to part from the ink)
    "g": ((104, 110, 130), (158, 165, 184), (214, 219, 230)),  # metal
    "p": ((178, 170, 142), (230, 223, 203), (255, 251, 239)),  # paper
    "e": ((150, 137, 102), (201, 188, 148), (233, 224, 190)),  # office beige
    "b": ((90, 55, 34), (133, 85, 47), (176, 122, 74)),     # wood, cardboard
    "f": ((52, 32, 20), (86, 56, 34), (128, 86, 54)),       # coffee
    "h": ((176, 112, 86), (232, 168, 130), (255, 210, 180)),  # skin (one pointing hand)
    "o": ((168, 90, 12), (255, 159, 28), (255, 210, 127)),  # accent: shots
    "r": ((154, 38, 50), (229, 72, 77), (255, 156, 156)),   # accent: melee
    "a": ((27, 120, 166), (54, 195, 242), (180, 238, 255)),  # accent: actives
    "v": ((90, 46, 166), (155, 92, 255), (211, 182, 255)),  # accent: mutations
    "y": ((169, 130, 15), (242, 206, 54), (255, 241, 160)),  # accent: familiars
    "n": ((31, 122, 69), (71, 199, 116), (178, 242, 198)),  # accent: passives
}
ACCENTS = "oravyn"
MIN_ACCENT = 0.15  # the accent is a part you see at a glance, not a dot (agy's review: "1-3 pixels are invisible")
CATEGORY_ACCENT = {"shot": "o", "melee": "r", "active": "a", "mutation": "v", "familiar": "y", "passive": "n"}
# Objects whose own colour is the point: they wear it instead of the category's accent (still one).
OWN_COLOUR = {
    "brandalarm": "r",      # a fire alarm is red
    "noodstop": "r",        # the big red button
    "badeend": "yo",        # a rubber duck is yellow, with an orange beak
    "debug_eend": "yo",     # the same duck, a familiar
    "dienstjarenspeld": "y",  # a gold service pin
}


def category(item: dict) -> str:
    """The icon category of an item (its accent), from its type and tags."""
    tags = set(item.get("tags", []))
    if "mutation" in tags or "transformation" in tags or any(t.startswith("transform:") for t in tags):
        return "mutation"
    if item.get("type") == "active":
        return "active"
    if "melee" in tags or "lash" in tags or item.get("swing"):
        return "melee"
    if item.get("type") == "familiar":
        return "familiar"
    if tags & {"projectile", "beam", "laser"}:
        return "shot"
    return "passive"


def parse(art: str) -> list[str]:
    """The map's rows, cropped to what is drawn (the build centres it on the grid)."""
    rows = [r.rstrip(".") for r in art.strip("\n").split("\n")]
    while rows and not rows[0]:
        rows.pop(0)
    while rows and not rows[-1]:
        rows.pop()
    lead = min(len(r) - len(r.lstrip(".")) for r in rows if r)
    rows = [r[lead:] for r in rows]
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".") for r in rows]


def ramp_of(ch: str):
    return ch.lower() if ch.lower() in RAMPS else None


def render(art: str) -> Image.Image:
    rows = parse(art)
    h, w = len(rows), len(rows[0])
    assert h <= INSIDE and w <= INSIDE, f"map {w}x{h} is over {INSIDE}x{INSIDE}"

    def at(x, y):
        return rows[y][x] if 0 <= x < w and 0 <= y < h else "."

    inner = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            ch = rows[y][x]
            if ch == ".":
                continue
            if ch == "k":
                inner.putpixel((x, y), INK)
                continue
            if ch == "w":
                inner.putpixel((x, y), WHITE)
                continue
            r = ramp_of(ch)
            assert r, f"unknown colour {ch!r}"
            dark, base, light = RAMPS[r]
            if ch.isupper():
                inner.putpixel((x, y), dark + (255,))
                continue

            def same(dx, dy):
                return ramp_of(at(x + dx, y + dy)) == r
            tone = base
            if (not same(0, 1) and same(0, -1)) or (not same(1, 0) and same(-1, 0)):
                tone = dark
            elif not same(0, -1) and same(0, 1):
                tone = light
            inner.putpixel((x, y), tone + (255,))
    # The outline, around everything that is not empty.
    im = Image.new("RGBA", (GRID, GRID), (0, 0, 0, 0))
    ox, oy = (GRID - w) // 2, (GRID - h) // 2
    im.alpha_composite(inner, (ox, oy))
    solid = {(x, y) for y in range(GRID) for x in range(GRID) if im.getpixel((x, y))[3] > 0}
    for x, y in [(x, y) for y in range(GRID) for x in range(GRID) if (x, y) not in solid]:
        if any((x + dx, y + dy) in solid for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            im.putpixel((x, y), INK)
    return im


def check(name: str, art: str, im: Image.Image, accent: str) -> list[str]:
    errs = []
    if im.size != (GRID, GRID):
        errs.append(f"size {im.size}")
    allowed = {INK, WHITE} | {c + (255,) for ramp in RAMPS.values() for c in ramp}
    for y in range(GRID):
        for x in range(GRID):
            p = im.getpixel((x, y))
            if p[3] == 0:
                continue
            if p not in allowed:
                errs.append(f"colour {p} at {x},{y}")
            edge = any(not (0 <= x + dx < GRID and 0 <= y + dy < GRID) or im.getpixel((x + dx, y + dy))[3] == 0
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge and p != INK:
                errs.append(f"open outline at {x},{y}")
    flat = "".join(parse(art)).replace(".", "")
    used = {c.lower() for c in flat if c.lower() in ACCENTS}
    share = sum(c.lower() in ACCENTS for c in flat) / max(1, len(flat))
    if share < MIN_ACCENT:
        errs.append(f"accent covers {share:.0%} of the object (at least {MIN_ACCENT:.0%})")
    if len(used) > len(accent):
        errs.append(f"{len(used)} accents {sorted(used)}")
    if not used <= set(accent):
        errs.append(f"accent {sorted(used)} is not the category's {accent!r}")
    return errs


def items() -> list[tuple[str, dict, Path]]:
    out = []
    for f in sorted((THEME / "items").glob("*.json")):
        d = json.loads(f.read_text())
        short = d["id"].removeprefix("b_")
        rel = d.get("visual", {}).get("sprite", "")
        if not rel.startswith("props/icon-"):  # none yet, or a shared prop (the onboarding pass's card)
            rel = f"props/icon-{short.replace('_', '-')}.png"
        out.append((short, d, rel))
    return out


def sheet(entries, path: Path, scale=4):
    """The icons as they stand in the game, 4x: on the floor colour, over a pedestal-grey slab."""
    cols = 10
    cell = 22
    rows = (len(entries) + cols - 1) // cols
    sh = Image.new("RGBA", (cols * cell, rows * cell), (45, 52, 70, 255))
    for i, (name, im) in enumerate(entries):
        x, y = (i % cols) * cell, (i // cols) * cell
        ImageDraw.Draw(sh).rectangle((x + 1, y + 1, x + cell - 2, y + cell - 2), fill=(58, 66, 86, 255))
        sh.alpha_composite(im, (x + (cell - GRID) // 2, y + (cell - GRID) // 2))
    sh = sh.resize((sh.width * scale, sh.height * scale), Image.NEAREST)
    path.parent.mkdir(parents=True, exist_ok=True)
    sh.save(path)


def main() -> int:
    sheet_only = "--sheet-only" in sys.argv
    errs, entries, done = [], [], set()
    for short, item, rel in items():
        if short not in ICONS:
            errs.append(f"{short}: no icon in icons.py")
            continue
        cat = category(item)
        accent = OWN_COLOUR.get(short, CATEGORY_ACCENT[cat])
        try:
            im = render(ICONS[short])
        except AssertionError as e:
            errs.append(f"{short}: {e}")
            continue
        errs += [f"{short}: {e}" for e in check(short, ICONS[short], im, accent)]
        entries.append((short, im))
        done.add(short)
        if not sheet_only:
            im.save(THEME / rel)
        for look, art in LOOKS.get(short, {}).items():
            lim = render(art)
            errs += [f"{short} {look}: {e}" for e in check(short, art, lim, accent)]
            if not sheet_only:
                lim.save(THEME / rel.replace(".png", f"-{look}.png"))
    errs += [f"{k}: an icon for no item" for k in ICONS if k not in done]
    sheet(entries, REPO / "docs" / "images" / "v0.15n" / "item-icons.png")
    for e in errs:
        print(e)
    print(f"{len(entries)} icons, {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
