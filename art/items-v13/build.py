#!/usr/bin/env python3
"""v0.13 item icons (Mark, 16 Dec 2026: melee, a big beam, a release power, a hunter line).

Our own pixel maps, the size and outline of the other pedestal icons (12x13, ink outline):

  icon-wijzer.png      Telescopic Pointer (the melee swing)
  icon-beamer.png      The Beamer (the charged beam; a beamer is Dutch for a projector)
  icon-briefopener.png Letter Opener (the release)
  icon-jachtakte.png   Headhunt Mandate (the hunt)
  icon-jagershoed.png  Headhunter's Hat

    uv run --quiet --with pillow python art/items-v13/build.py
"""
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "themes" / "b_helpdesk" / "props"
PAL = {".": (0, 0, 0, 0), "k": (20, 18, 28, 255), "d": (41, 46, 58, 255), "g": (122, 128, 145, 255),
       "G": (190, 196, 210, 255), "w": (255, 255, 255, 255), "y": (235, 202, 66, 255), "Y": (189, 148, 32, 255),
       "r": (229, 72, 77, 255), "R": (179, 40, 48, 255), "b": (150, 100, 60, 255), "B": (100, 64, 40, 255),
       "c": (168, 240, 255, 255), "C": (80, 140, 200, 255), "p": (244, 241, 232, 255), "P": (200, 194, 176, 255)}

ICONS = {
    "wijzer": """
.........kk.
........kwrk
.......kGrRk
......kGgkk.
.....kGgk...
....kGgk....
...kGgk.....
..kGgk......
.kkdk.......
kbbk........
kBbk........
.kk.........
............""",
    "beamer": """
............
............
..kkkkkkkk..
.kGGGGGGGGk.
kGgggggkkGGk
kGgggggkcwGk
kGgggggkccGk
kGgggggkkGGk
kddddddddddk
.kdk....kdk.
..k......k..
............
............""",
    "briefopener": """
...........k
..........kw
.........kwG
........kwGk
.......kwGk.
......kwGk..
.....kwGk...
...kkkGk....
..kyYkk.....
.kyYk.......
kyYk........
kYk.........
.k..........""",
    "jachtakte": """
.kkkkkkkkk..
.kppppppppk.
.kpkkkkkppk.
.kppppppppk.
.kpkkkkkkpk.
.kppppppppk.
.kpkkkkppPk.
.kppppprrRk.
.kpppprRrRk.
.kpPPPPrRrk.
.kkkkkkkRk..
.......kRk..
........k...""",
    "jagershoed": """
............
...kkkkkk...
..kBBBBBBk..
..kBbbbbBk..
..kBbbbbBk..
.kkRRRRRRkk.
.kBBBBBBBBk.
kBBbbbbbbBBk
kBbbbbbbbbBk
.kkkkkkkkkk.
............
............
............""",
}


def draw(art: str) -> Image.Image:
    rows = art.strip("\n").split("\n")
    w = max(len(r) for r in rows)
    im = Image.new("RGBA", (w, len(rows)))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r.ljust(w, ".")):
            im.putpixel((x, y), PAL[ch])
    return im


def main() -> None:
    ims = []
    for name, art in ICONS.items():
        im = draw(art)
        im.save(OUT / f"icon-{name}.png")
        ims.append(im)
    sheet = Image.new("RGBA", (len(ims) * 16 + 4, 17), (59, 69, 88, 255))
    for k, im in enumerate(ims):
        sheet.alpha_composite(im, (4 + k * 16, 2))
    sheet.resize((sheet.width * 8, sheet.height * 8), Image.NEAREST).save(Path(__file__).parent / "sheet.png")


if __name__ == "__main__":
    main()
