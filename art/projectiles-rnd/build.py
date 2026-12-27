#!/usr/bin/env python3
"""The R&D floor's enemy shot looks (floor 15, 27 Dec 2026), in the rules of art/projectiles-v13:
each look keeps its family's silhouette and size (circle 11x11, card 13x9 pointing right), the
enemy-shot palette (ink outline, signal pink, white core, one light pink), no letters.

  e-flask     circle  The Researcher's round-bottomed flask: a signal-pink bulb with acid-green liquid (phase 3 review)
  e-results   card    The Researcher's page of results (a dog-eared sheet with a rising bar chart)
  e-envelope  card    The Ethics Board's approval envelope (a V flap and a seal)
  e-prompt    card    B.U.D.D.Y.'s prompt card (a speech bubble on a card)
The Synergy reuses e-memo (its fan) and e-results (its aimed slide); no e-memo2.
Nyarlathotep (art/v017/nyarl.py), one look per mask, each its family's frame and size:
  e-gantt     card     Lean: a Gantt bar, a long pill with its tick marks (13x9)
  e-venn      circle   Self-Managing Teams: a hollow Venn ring, thick, a white inner edge (11x11)
  e-chevron   arrow    Radical Candour: a chevron, its point where it flies (13x11)
  e-ldiamond  diamond  Digital Transformation: a long diamond (13x13)
  e-crescent  star     Unmasked: a crescent (13x13)

    cd /tmp && uv run --quiet --with pillow python <abs path>/art/projectiles-rnd/build.py

Writes themes/b_helpdesk/projectiles/e-<look>.png and art/projectiles-rnd/sheet.png (never v13's).
Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as pixel maps; no image model, no reference images.
"""
import importlib.util
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("p13", HERE.parent / "projectiles-v13" / "build.py")
P13 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P13)
OUT = P13.OUT
# (art fix round 2, 27 Dec 2026) the Researcher's flask is acid green, toxic, with a light core, so it stands out on
# the violet lab floor and against her lavender coat; still the circle family (11 x 11), an ink outline, a white core.
P13.PAL.update({"a": (118, 226, 44, 255), "A": (64, 160, 40, 255), "L": (226, 255, 168, 255), "g": (206, 236, 226, 255)})
# (lore phase 3 review, 27 Dec 2026: "acid-green flasks read as pickups") the projectile keeps the
# enemy-shot rule after all: a signal-pink glass bulb (every enemy shot is pink), the acid-green
# liquid inside as the core. The Researcher's held flask (her sheet) stays green.
P13.PAL.update({"a": (255, 46, 136, 255), "A": (190, 24, 98, 255), "L": (118, 226, 44, 255)})

LOOKS = {
    "flask": """
....kkk....
....kgk....
....kgk....
...kkgkk...
..kgwgggk..
.kaaaaaaak.
kaaaLLLaaak
kaaLwwwLaak
kaaaLLLaaak
.kAaaaaaAk.
..kkkkkkk..""",
    "results": """
.kkkkkkkkkkk.
.kwwwwwwwwplk
.kwwwwwwkwppk
.kwwwwkwkwwwk
.kwwkwkwkwwwk
.kwkkkkkkkwwk
.kwwwwwwwwwwk
.kppppppppppk
.kkkkkkkkkkkk""",
    "envelope": """
kkkkkkkkkkkkk
kwwpppppppwwk
kpwwpppppwwpk
kppwwpppwwppk
kpppwwlwwpppk
kppppwlwppppk
kpppppppppppk
kplllllllllpk
kkkkkkkkkkkkk""",
    "prompt": """
..kkkkkkkkk..
.kpppppppppk.
.kpwwwwwwwpk.
.kpwwwwwwwpk.
.kpwwwwwwwpk.
.kppwkkpppppk
.kppwkpppppk.
.kpppppppppk.
..kkkkkkkkk..""",
    # ---- Nyarlathotep (floor 15's boss, 27 Dec 2026): one look per mask's shot, each in its family's frame
    "gantt": """
.............
..kkkkkkkkk..
.kpppppppppk.
kpwwwwwwwwwpk
kpplpppplpppk
.kplllllllpk.
..kkkkkkkkk..
.............
.............""",
    "venn": """
...kkkkk...
..kpppppk..
.kppwwwppk.
kppk...kppk
kpwk...kwpk
kpwk...kwpk
kpwk...kwpk
kppk...kppk
.kppwwwppk.
..kpppppk..
...kkkkk...""",
    "chevron": """
kkkk.........
kpppk........
.kpppk.......
..kpwppk.....
...kpwwppk...
....kpwwwppk.
...kpwwppk...
..kpwppk.....
.kpppk.......
kpppk........
kkkk.........""",
    "ldiamond": """
.............
.............
......k......
.....kpk.....
...kkpppkk...
.kkppwwwppkk.
kppwwwwwwwppk
.kkppwwwppkk.
...kkpppkk...
.....kpk.....
......k......
.............
.............""",
    "crescent": """
.....kkkkk...
...kkpppppk..
..kpppppkk...
.kppwppk.....
.kpwwpk......
kpwwpk.......
kpwwpk.......
kpwwpk.......
.kpwwpk......
.kppwppk.....
..kpppppkk...
...kkpppppk..
.....kkkkk...""",
}
SIZES = {"flask": 11, "venn": 11, "gantt": 13, "chevron": 13, "ldiamond": 13, "crescent": 13}


def main():
    ims = []
    for name, art in LOOKS.items():
        rows = art.strip("\n").split("\n")
        w = SIZES.get(name, 13)
        art = "\n".join(r[:w].ljust(w, ".") for r in rows)
        im = P13.draw(art)
        im.save(OUT / f"e-{name}.png")
        ims.append(im)
        print(f"e-{name}.png {im.size}")
    W = sum(i.width + 4 for i in ims) + 4
    sheet = Image.new("RGBA", (W, 17), (27, 31, 46, 255))
    x = 4
    for i in ims:
        sheet.alpha_composite(i, (x, 4))
        x += i.width + 4
    sheet.resize((W * 6, 17 * 6), Image.NEAREST).save(HERE / "sheet.png")


if __name__ == "__main__":
    main()
