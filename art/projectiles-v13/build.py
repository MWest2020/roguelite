#!/usr/bin/env python3
"""v0.13 enemy projectile looks (Mark, 16 Dec 2026: "Enemy projectiles should match the
character/personality of each enemy type").

Every colleague throws something of its own, drawn here as a pixel map. The family of a shot
(the Core's shape: circle, diamond, card, arrow) keeps its silhouette and size, so the rule
"enemy projectiles differ by shape" (AGENTS.md rule 8) still reads at a glance: round things are
the round family, pointed things the pointed family, flat oblong things the card family. All in
the enemy-shot palette: ink outline, signal pink, white core, one light pink for detail.

    uv run --quiet --with pillow python art/projectiles-v13/build.py

Writes themes/b_helpdesk/projectiles/e-<look>.png and art/projectiles-v13/sheet.png.
Our own drawings; no other game's sprites used.
"""
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "themes" / "b_helpdesk" / "projectiles"
PAL = {".": (0, 0, 0, 0), "k": (20, 18, 28, 255), "p": (255, 46, 136, 255), "w": (255, 255, 255, 255), "l": (255, 160, 200, 255)}

LOOKS = {
    # ---- circle family (11x11)
    "like": """
...........
.kkk...kkk.
kpppk.kpppk
kpwppkppppk
kpwpppppppk
kppppppppk.
.kpppppppk.
..kpppppk..
...kpppk...
....kpk....
.....k.....""",
    "coffee": """
...kkkkk...
..kpppppk..
.kppllllpk.
kppkkkkkppk
kplk...klpk
kplk...klpk
kplk...klpk
kppkkkkkppk
.kppllllpk.
..kpppppk..
...kkkkk...""",
    "chat": """
..kkkkkkk..
.kpppppppk.
kpppppppppk
kpwpwpwpppk
kpppppppppk
kpppppppppk
.kpppppppk.
..kkkppkkk.
....kpk....
....kk.....
...........""",
    "toner": """
...kkkkk...
..kpppppk..
.kpwwppppk.
kpwwpppppk.
kppppppppk.
kpppppppppk
kpppppplppk
.kppppllpk.
.kpppppppk.
..kkpppkk..
....kkk....""",
    "flash": """
.....k.....
....kwk....
.k.kpwpk.k.
.kwkpwpkwk.
..kpwwwpk..
kwwwwwwwwwk
..kpwwwpk..
.kwkpwpkwk.
.k.kpwpk.k.
....kwk....
.....k.....""",
    "spore": """
...kkkkk...
..kpppppk..
.kplpppwpk.
kpppppppppk
kpwpplppppk
kpppppppwpk
kpplpppppk.
.kpppwpplk.
..kpppppk..
...kkkkk...
...........""",
    "bubble": """
...kkkkk...
..kpppppk..
.kpllllwpk.
kplllllwlpk
kplllllllpk
kplllllllpk
kplllllllpk
kplllllllpk
.kpllllllk.
..kpppppk..
...kkkkk...""",
    # ---- diamond family (13x13)
    "invoice": """
......k......
.....kpk.....
....kpppk....
...kpwwwpk...
..kpppppppk..
.kpwwwwwwwpk.
kppppppppppk.
.kpwwwwwwwpk.
..kpppppppk..
...kpwwwpk...
....kpppk....
.....kpk.....
......k......""",
    "objection": """
......k......
.....kpk.....
....kpwpk....
...kppwppk...
..kpppwpppk..
.kppppwppppk.
kpppppwpppppk
.kpppppppppk.
..kpppwpppk..
...kppppppk..
....kpppk....
.....kpk.....
......k......""",
    "kpi": """
......k......
.....kwk.....
....kwwwk....
...kwpwpwk...
..kpppwpppk..
.kppppwppppk.
kpppppwpppppk
.kppppwppppk.
..kpppwpppk..
...kppwppk...
....kpppk....
.....kpk.....
......k......""",
    "form": """
......k......
.....kpk.....
....kpppk....
...kpkkkpk...
..kppkwkppk..
.kpppkkkpppk.
kpppppppppppk
.kpwwwwwwwpk.
..kpppppppk..
...kpwwwpk...
....kpppk....
.....kpk.....
......k......""",
    "memo": """
......k......
.....kpk.....
....kpppk....
...kpwwwpk...
..kpwwwwwpk..
.kpwwwwwwwpk.
kppwwwwwwwppk
.kpwwwwwkkpk.
..kpwwwwklk..
...kpwwwkk...
....kpppk....
.....kpk.....
......k......""",
    # ---- card family (13x9, drawn pointing right; the game turns it by right angles)
    "paper": """
.kkkkkkkkkk..
.kwwwwwwwwlk.
.kwkkkkkwwwk.
.kwwwwwwwwwk.
.kwkkkkkkkwk.
.kwwwwwwwwwk.
.kwkkkkkwwwk.
.kwwwwwwwwwk.
.kkkkkkkkkkk.""",
    "keycap": """
..kkkkkkkkk..
.kplllllllpk.
.kpwwwwwwwpk.
.kpwwwkwwwpk.
.kpwwkwkwwpk.
.kpwwwwwwwpk.
.kpppppppppk.
.kpppppppppk.
..kkkkkkkkk..""",
    "parcel": """
.kkkkkkkkkkk.
.kpppplpppppk
.kpppplpppppk
.kpppplpppppk
.kllllwlllllk
.kpppplpppppk
.kpppplpppppk
.kpppplpppppk
.kkkkkkkkkkkk""",
    "code": """
.kkkkkkkkkkk.
kpppppppppppk
kppkpppppkppk
kpkwpppppwkpk
kkwpppkpppwkk
kpkwppkppwkpk
kppkpkppkppk.
kpppppppppppk
.kkkkkkkkkkk.""",
    "complaint": """
.kkkkkkkkkkk.
kpppppppppppk
kpwkpppppkwpk
kppwkpppkwppk
kpppppppppppk
kppkkkkkkkppk
kpkppppppppk.
.kkkkkkkkkkk.
..kpk........""",
    "budget": """
kkkkkkkkkkkkk
klpppppppppl.
kpplpppppllpk
kppkwwwwwkppk
kppkwkkkwkppk
kppkwwwwwkppk
kpplpppppllpk
klppppppppplk
kkkkkkkkkkkkk""",
    "doom": """
..kkkkkkkkk..
.kkpppppppkk.
.kpwwwwwwwpk.
.kpwkkkkkwpk.
.kpwwwwwwwpk.
.kpwkkkkkwpk.
.kpwwwwwwwpk.
.kkpppppppkk.
..kkkkkkkkk..""",
    # ---- arrow family (Dagon's fish, 13x9 pointing right)
    "fish": """
.............
kk....kkkk...
kpk..kppppk..
kppkkpppwkpk.
.kpppppppppk.
kppkkpppppk..
kpk..kppppk..
kk....kkkk...
.............""",
}


def draw(art: str) -> Image.Image:
    rows = [r for r in art.strip("\n").split("\n")]
    w = max(len(r) for r in rows)
    im = Image.new("RGBA", (w, len(rows)))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r.ljust(w, ".")):
            im.putpixel((x, y), PAL[ch])
    return im


def main() -> None:
    ims = []
    for name, art in LOOKS.items():
        im = draw(art)
        im.save(OUT / f"e-{name}.png")
        ims.append(im)
    W = sum(i.width + 4 for i in ims) + 4
    sheet = Image.new("RGBA", (W, 17), (59, 69, 88, 255))
    x = 4
    for i in ims:
        sheet.alpha_composite(i, (x, 4))
        x += i.width + 4
    sheet.resize((W * 6, 17 * 6), Image.NEAREST).save(Path(__file__).parent / "sheet.png")
    print(f"{len(ims)} looks")


if __name__ == "__main__":
    main()
