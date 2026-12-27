#!/usr/bin/env python3
"""The R&D floor's enemy shot looks (floor 15, 27 Dec 2026), in the rules of art/projectiles-v13:
each look keeps its family's silhouette and size (circle 11x11, card 13x9 pointing right), the
enemy-shot palette (ink outline, signal pink, white core, one light pink), no letters.

  e-flask     circle  The Researcher's round-bottomed flask (it bursts on landing)
  e-results   card    The Researcher's page of results (a dog-eared sheet with a rising bar chart)
  e-envelope  card    The Ethics Board's approval envelope (a V flap and a seal)
  e-prompt    card    B.U.D.D.Y.'s prompt card (a speech bubble on a card)
The Synergy reuses e-memo (its fan) and e-results (its aimed slide); no e-memo2.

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

LOOKS = {
    "flask": """
....kkk....
....kwk....
....kpk....
...kkpkk...
..kpwwppk..
.kpwpppppk.
kppwppppppk
kpppppppppk
kplllllllpk
.kplllllpk.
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
}


def main():
    ims = []
    for name, art in LOOKS.items():
        rows = art.strip("\n").split("\n")
        w = 11 if name == "flask" else 13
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
