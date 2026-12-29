#!/usr/bin/env python3
"""Style A's item icons and status icons, drawn new at their style A size (docs/reference/style-a.md
§3, §4, §11): an item icon is 24x24 with the drawing about 20x20 (the game's are 16x16), a status
icon 12x12 (the game's 8x8). No pixel of the game's icons is used: every map in maps_*.py is drawn
for this grid. What an icon shows follows the item (its name and flavour in
themes/b_helpdesk/items/<id>.json and text.json) and the rules of docs/reference/item-icons.md
(one object, one accent ramp per category), so an item is the same thing in both looks.

A map is flat colour, one letter a pixel: a lowercase letter is a ramp's base colour, an
uppercase letter the ramp's shade, `k` ink (eyes, a gap between two parts), `w` the white glint,
`.` empty. The build does the rest the same way for every icon:

  1. three flat steps lit from the top left: the top and left edge of a colour area take the
     ramp's light step, the bottom and right edge its shade (a part one pixel thin stays flat);
  2. a one-pixel ink outline round the silhouette, closed, also along the bottom;
  3. the drawing centred on its grid;
  4. checks: the size, only palette colours, alpha 0 or 255, the outline closed, one accent ramp
     and it is the category's (or the object's own, OWN_COLOUR), the drawing's size.

A status icon (maps_status.py, `STATUS`) is drawn the same way at 12x12 (the drawing at most
10x10) in its status's colour (theme.json `statusColors`): a shape of its own first, a colour
second (AGENTS.md rule 8), no letters, no digits.

Ramps (all from art/stylea/palette.json): d charcoal, g metal, p paper, e office beige, b wood and
cardboard, f coffee, h skin, t the teal of a lit screen (free, a small part); accents o shots,
r melee, a actives, v mutations, y familiars, n passives.

    cd /tmp && uv run --quiet --with pillow python <repo>/art/stylea/icons/build.py [--check DIR] [--only maps_x]

Writes themes/b_helpdesk/stylea/props/icon-*.png and stylea/status/*.png; with --check DIR only
the contact sheets (6x) into DIR and no game file; --only reads one maps file (its own sheet).
"""
import importlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
THEME = REPO / "themes" / "b_helpdesk"
OUT = THEME / "stylea"
sys.path.insert(0, str(HERE))

PALETTE = {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((HERE.parent / "palette.json").read_text())["colors"]}


def C(hexcode: str) -> tuple:
    rgb = tuple(int(hexcode[i:i + 2], 16) for i in (1, 3, 5))
    assert rgb in PALETTE, f"{hexcode} is not a palette colour"
    return rgb + (255,)


INK = C("#14121C")
WHITE = C("#FFFFFF")
# light, base, shade
RAMPS = {
    "d": (C("#6A7182"), C("#56607A"), C("#3A3F4E")),   # charcoal plastic
    "g": (C("#DCE6EC"), C("#99AFBA"), C("#6A7182")),   # metal
    "p": (C("#FFFFFF"), C("#F4F1E8"), C("#C8B48E")),   # paper
    "e": (C("#E0CBA3"), C("#C8B48E"), C("#937A5D")),   # office beige
    "b": (C("#AE7450"), C("#86523A"), C("#5C3626")),   # wood, cardboard
    "f": (C("#7A4E2D"), C("#5C3626"), C("#3A2218")),   # coffee
    "h": (C("#FFE4C8"), C("#F6C8A0"), C("#E0A07A")),   # skin
    "t": (C("#A8F0FF"), C("#2DE2C4"), C("#12A5B0")),   # a lit screen's teal (not an accent)
    "o": (C("#FFC56B"), C("#FF9F1C"), C("#D9621A")),   # accent: shots
    "r": (C("#FF8A7A"), C("#E5484D"), C("#9E2A36")),   # accent: melee
    "a": (C("#A8D8FF"), C("#4DA3FF"), C("#2458A6")),   # accent: actives
    "v": (C("#D9B0FF"), C("#B14DFF"), C("#6B3FD8")),   # accent: mutations
    "y": (C("#FFF2A8"), C("#FFD84A"), C("#D9A51E")),   # accent: familiars
    "n": (C("#9BE564"), C("#3C9A48"), C("#22603A")),   # accent: passives
}
# The statuses' own colours (theme.json `statusColors`), for the status maps only.
STATUS_RAMPS = dict(RAMPS, **{
    "i": (C("#FFFFFF"), C("#A8F0FF"), C("#5F828D")),   # ice (freeze)
    "l": (C("#FFFFFF"), C("#E8F5C8"), C("#A8B34A")),   # fluorescent (shock, out of office)
    "x": (C("#D6F5A0"), C("#A8B34A"), C("#4A5220")),   # toxic olive
    "c": (C("#A8F0FF"), C("#00E5FF"), C("#12A5B0")),   # glitch cyan (cc)
    "s": (C("#FFF2A8"), C("#E9C46A"), C("#C89440")),   # weekend warm
    "m": (C("#AE7450"), C("#7A4E2D"), C("#5C3626")),   # coffee (wet)
    "u": (C("#B14DFF"), C("#6B3FD8"), C("#3F2578")),   # the void (corrupt)
    "j": (C("#A8F0FF"), C("#A8F0FF"), C("#A8F0FF")),   # ice, one flat step (thin lines)
    "q": (C("#2DE2C4"), C("#2DE2C4"), C("#12A5B0")),   # possessed teal, lit flat (charm)
})
ACCENTS = "oravyn"
MIN_ACCENT = 0.15
CATEGORY_ACCENT = {"shot": "o", "melee": "r", "active": "a", "mutation": "v", "familiar": "y", "passive": "n"}
# Objects whose own colour is the point (docs/reference/item-icons.md): still one accent idea.
OWN_COLOUR = {
    "brandalarm": "r", "noodstop": "r", "badeend": "yo", "debug-eend": "yo", "dienstjarenspeld": "y",
}

ITEM = 24          # an item icon's picture
ITEM_MAX = 22      # the drawing inside its outline, at most
ITEM_MIN = 15      # the drawing's longer side, at least (about 20 is the aim)
STATUS = 12
STATUS_MAX = 10


def category(item: dict) -> str:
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


def parse(art: str) -> list:
    rows = [r.rstrip(".").rstrip() for r in art.strip("\n").split("\n")]
    while rows and not rows[0]:
        rows.pop(0)
    while rows and not rows[-1]:
        rows.pop()
    lead = min(len(r) - len(r.lstrip(".")) for r in rows if r)
    rows = [r[lead:] for r in rows]
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".") for r in rows]


def render(art: str, grid: int, inside: int, ramps: dict = RAMPS) -> Image.Image:
    def ramp_of(ch: str):
        return ch.lower() if ch.lower() in ramps else None

    rows = parse(art)
    h, w = len(rows), len(rows[0])
    assert h <= inside and w <= inside, f"map {w}x{h} is over {inside}x{inside}"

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
            light, base, shade = ramps[r]
            if ch.isupper():
                inner.putpixel((x, y), shade)
                continue

            def same(dx, dy):
                return ramp_of(at(x + dx, y + dy)) == r
            tone = base
            if (not same(0, 1) and same(0, -1)) or (not same(1, 0) and same(-1, 0)):
                tone = shade
            elif (not same(0, -1) and same(0, 1)) or (not same(-1, 0) and same(1, 0)):
                tone = light
            inner.putpixel((x, y), tone)
    im = Image.new("RGBA", (grid, grid), (0, 0, 0, 0))
    ox, oy = (grid - w) // 2, (grid - h) // 2
    im.alpha_composite(inner, (ox, oy))
    solid = {(x, y) for y in range(grid) for x in range(grid) if im.getpixel((x, y))[3] > 0}
    for x, y in [(x, y) for y in range(grid) for x in range(grid) if (x, y) not in solid]:
        if any((x + dx, y + dy) in solid for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            im.putpixel((x, y), INK)
    return im


def check(art: str, im: Image.Image, grid: int, accent, least: int) -> list:
    errs = []
    if im.size != (grid, grid):
        errs.append(f"size {im.size}")
    for y in range(grid):
        for x in range(grid):
            p = im.getpixel((x, y))
            if p[3] == 0:
                continue
            if p[3] != 255 or p[:3] not in PALETTE:
                errs.append(f"colour {p} at {x},{y}")
            edge = any(not (0 <= x + dx < grid and 0 <= y + dy < grid) or im.getpixel((x + dx, y + dy))[3] == 0
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge and p != INK:
                errs.append(f"open outline at {x},{y}")
    rows = parse(art)
    if max(len(rows), len(rows[0])) < least:
        errs.append(f"the drawing is {len(rows[0])}x{len(rows)}: its longer side under {least}")
    if accent is not None:
        flat = "".join(rows).replace(".", "")
        used = {c.lower() for c in flat if c.lower() in ACCENTS}
        share = sum(c.lower() in ACCENTS for c in flat) / max(1, len(flat))
        if share < MIN_ACCENT:
            errs.append(f"accent covers {share:.0%} of the object (at least {MIN_ACCENT:.0%})")
        if not used <= set(accent):
            errs.append(f"accent {sorted(used)} is not the category's {accent!r}")
        teal = sum(c.lower() == "t" for c in flat) / max(1, len(flat))
        if teal > 0.2:
            errs.append(f"screen teal covers {teal:.0%} (a small part only)")
    return errs


def items() -> dict:
    """icon name (the picture's name without icon- and .png) -> [item, relative path]."""
    out = {}
    for f in sorted((THEME / "items").glob("*.json")):
        d = json.loads(f.read_text())
        rel = d.get("visual", {}).get("sprite", "")
        if rel.startswith("props/icon-"):
            out[rel[len("props/icon-"):-len(".png")]] = [d, rel]
    return out


def sheet(entries: list, path: Path, grid: int, scale=6, cols=12) -> None:
    """Contact sheet at 6x: each icon on the floor's slate-teal and on the HUD band's ink, its name under it."""
    cell_w, cell_h = grid + 8, grid * 2 + 14
    rows = (len(entries) + cols - 1) // cols
    sh = Image.new("RGBA", (cols * cell_w, rows * cell_h), (33, 56, 69, 255))
    for i, (name, im) in enumerate(entries):
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        ImageDraw.Draw(sh).rectangle((x + 2, y + grid + 4, x + cell_w - 3, y + grid * 2 + 7), fill=(20, 18, 28, 255))
        sh.alpha_composite(im, (x + 4, y + 2))
        sh.alpha_composite(im, (x + 4, y + grid + 6))
    sh = sh.resize((sh.width * scale, sh.height * scale), Image.NEAREST)
    dr = ImageDraw.Draw(sh)
    for i, (name, im) in enumerate(entries):
        x, y = (i % cols) * cell_w * scale, ((i // cols) * cell_h + grid * 2 + 8) * scale
        dr.text((x + 6, y + 6), name[:26], fill=(220, 230, 236, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    sh.save(path)


def main() -> int:
    args = sys.argv[1:]
    check_dir = Path(args[args.index("--check") + 1]) if "--check" in args else None
    only = args[args.index("--only") + 1] if "--only" in args else None
    icons, looks, status = {}, {}, {}
    errs = []
    for f in sorted(HERE.glob("maps_*.py")):
        if only and f.stem != only:
            continue
        m = importlib.import_module(f.stem)
        for k, v in getattr(m, "ICONS", {}).items():
            if k in icons:
                errs.append(f"{k}: drawn twice")
            icons[k] = v
        looks.update(getattr(m, "LOOKS", {}))
        status.update(getattr(m, "STATUS", {}))
    known = items()
    entries = []
    for name in sorted(icons):
        if name not in known:
            errs.append(f"{name}: an icon for no item")
            continue
        item, rel = known[name]
        accent = OWN_COLOUR.get(name, CATEGORY_ACCENT[category(item)])
        try:
            im = render(icons[name], ITEM, ITEM_MAX)
        except AssertionError as e:
            errs.append(f"{name}: {e}")
            continue
        errs += [f"{name}: {e}" for e in check(icons[name], im, ITEM, accent, ITEM_MIN)]
        entries.append((name, im))
        if check_dir is None:
            (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
            im.save(OUT / rel)
        for look, art in looks.get(name, {}).items():
            lim = render(art, ITEM, ITEM_MAX)
            errs += [f"{name} {look}: {e}" for e in check(art, lim, ITEM, accent, ITEM_MIN)]
            entries.append((f"{name}-{look}", lim))
            if check_dir is None:
                lim.save(OUT / rel.replace(".png", f"-{look}.png"))
    if not only:
        errs += [f"{k}: no icon drawn" for k in known if k not in icons]
    stat_entries = []
    stat_ids = sorted(p.stem for p in (THEME / "status").glob("*.png"))
    for name in sorted(status):
        if name not in stat_ids:
            errs.append(f"status {name}: no such status")
            continue
        try:
            im = render(status[name], STATUS, STATUS_MAX, STATUS_RAMPS)
        except AssertionError as e:
            errs.append(f"status {name}: {e}")
            continue
        errs += [f"status {name}: {e}" for e in check(status[name], im, STATUS, None, 7)]
        stat_entries.append((name, im))
        if check_dir is None:
            (OUT / "status").mkdir(parents=True, exist_ok=True)
            im.save(OUT / "status" / f"{name}.png")
    if not only:
        errs += [f"status {k}: no icon drawn" for k in stat_ids if k not in status]
    tag = f"-{only}" if only else ""
    if entries and check_dir is not None:
        sheet(entries, check_dir / f"item-icons{tag}.png", ITEM)
    if stat_entries and check_dir is not None:
        sheet(stat_entries, check_dir / f"status-icons{tag}.png", STATUS, scale=12, cols=9)
    for e in errs:
        print(e)
    print(f"{len(entries)} item icons, {len(stat_entries)} status icons, {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
