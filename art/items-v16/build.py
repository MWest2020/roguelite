#!/usr/bin/env python3
"""v0.16 item icons: the 40 new weapons and passives (docs/plans/v0.16.md section 3), in the v0.15n
style (docs/reference/item-icons.md).

The pipeline is art/items-v15n/build.py's, imported, not copied: its render() adds the light, the
shadow and the outline, its check() holds every rule (grid, closed outline, palette, one accent of
at least 15 %). This script only brings the maps (icons.py) and the category of each item: the item
files do not exist yet when the art is drawn, so the category comes from the table below (the
plan's), not from themes/b_helpdesk/items.

Writes themes/b_helpdesk/props/icon-<name>.png (the id without b_, _ as -) and the numbered sheet
docs/images/v0.16/item-icons-v16.png (4x; the numbers and ids are doc text, not game text).

    uv run --quiet --with numpy --with pillow python art/items-v16/build.py [--sheet-only]
"""
import importlib.util
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
THEME = REPO / "themes" / "b_helpdesk"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v15n = _load("items_v15n_build", REPO / "art" / "items-v15n" / "build.py")  # render, check, the ramps
ICONS = _load("items_v16_icons", HERE / "icons.py").ICONS

# The plan's categories, in the plan's order. Ranged and thrown both change what you fire: orange.
CATEGORY = {
    "melee": ["nietmachine", "perforator", "stalen_liniaal", "monitorarm", "gesplitst_toetsenbord", "numpad",
              "golfparaplu", "kantinedienblad", "hoorn_krulsnoer", "badgejojo", "laptoplader", "thermosbeker",
              "kantoorplant", "ordner", "klembord", "plakbandhouder", "draaistoel", "flipover"],
    "ranged": ["papieren_vliegtuig", "labelprinter", "roddelcircuit", "maandagmail", "kalenderuitnodiging",
               "printerwachtrij", "webcamlampje", "bonnetjesrol"],
    "thrown": ["stressbal", "koffiecups", "plakbriefjes", "lunchbakje", "verjaardagstaart", "plakbandrol"],
    "passive": ["hawaihemd", "pyjamashirt", "stofmasker", "deadline_hoofdband", "pantoffels", "papieren_kroon",
                "lanyard_vol_pasjes", "vierdaagse_werkweek"],
}
ACCENT = {"melee": v15n.CATEGORY_ACCENT["melee"], "ranged": v15n.CATEGORY_ACCENT["shot"],
          "thrown": v15n.CATEGORY_ACCENT["shot"], "passive": v15n.CATEGORY_ACCENT["passive"]}
ORDER = [(short, cat) for cat, names in CATEGORY.items() for short in names]


def rel_path(short: str) -> str:
    return f"props/icon-{short.replace('_', '-')}.png"


def sheet(entries, path: Path, scale=4):
    """All icons 4x on the floor colour over a pedestal-grey slab, numbered in the plan's order."""
    cols, cw, ch = 8, 44, 30
    font = ImageFont.truetype(str(THEME / "fonts" / "VT323-Regular.ttf"), 16)
    rows = (len(entries) + cols - 1) // cols
    sh = Image.new("RGBA", (cols * cw * scale, rows * ch * scale), (45, 52, 70, 255))
    d = ImageDraw.Draw(sh)
    for i, (short, cat, im) in enumerate(entries):
        x, y = (i % cols) * cw * scale, (i // cols) * ch * scale
        d.rectangle((x + scale, y + scale, x + (cw - 1) * scale - 1, y + (ch - 1) * scale - 1), fill=(58, 66, 86, 255))
        big = im.resize((v15n.GRID * scale, v15n.GRID * scale), Image.NEAREST)
        sh.alpha_composite(big, (x + (cw - v15n.GRID) // 2 * scale, y + 2 * scale))
        accent = v15n.RAMPS[ACCENT[cat]][1]
        d.text((x + 2 * scale, y + 2 * scale), str(i + 1), font=font, fill=accent)
        label = short.replace("_", " ")
        d.text((x + cw * scale // 2, y + (ch - 6) * scale), label, font=font, fill=(214, 219, 230), anchor="mm")
    path.parent.mkdir(parents=True, exist_ok=True)
    sh.convert("RGB").save(path, optimize=True)


def main() -> int:
    sheet_only = "--sheet-only" in sys.argv
    errs, entries = [], []
    taken = set(v15n.ICONS)  # no v0.16 icon may take a v0.15n icon's name
    for short, cat in ORDER:
        if short not in ICONS:
            errs.append(f"{short}: no icon in icons.py")
            continue
        if short in taken:
            errs.append(f"{short}: the name is a v0.15n icon's")
        try:
            im = v15n.render(ICONS[short])
        except AssertionError as e:
            errs.append(f"{short}: {e}")
            continue
        errs += [f"{short}: {e}" for e in v15n.check(short, ICONS[short], im, ACCENT[cat])]
        entries.append((short, cat, im))
        if not sheet_only:
            im.save(THEME / rel_path(short))
    errs += [f"{k}: an icon for no item of the plan" for k in ICONS if k not in dict(ORDER)]
    seen = {}
    for short, _cat, im in entries:  # no two icons alike
        key = im.tobytes()
        if key in seen:
            errs.append(f"{short}: the same picture as {seen[key]}")
        seen[key] = short
    sheet(entries, REPO / "docs" / "images" / "v0.16" / "item-icons-v16.png")
    for e in errs:
        print(e)
    print(f"{len(entries)} icons, {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
