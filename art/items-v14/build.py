#!/usr/bin/env python3
"""v0.14 item icons and player projectile skins (Mark's playtest of v0.13, 17 Dec 2026: "WHERE
ARE MY MELEE ... attacks", "More weapon diversity", a "local model" against the AI bill, and the
"Super Senior" line).

Our own pixel maps, in the size and outline of the other pedestal icons (12x13, ink outline;
art/items-v13/build.py) and of the player shot skins (projectiles/keyboard.png, pencil.png):

  icon-lanyard.png        Lanyard Lasso (melee: a long, thin lash)
  icon-papiersnijder.png  Guillotine Paper Cutter (melee: a wide slash, a paper wave)
  icon-paraplu.png        Lost-and-Found Umbrella (melee: a thrust that bats shots away)
  icon-nietpistool.png    Staple Gun (rapid small shots)
  icon-elastiek.png       Box of Rubber Bands (ricochets)
  icon-mok.png            Boomerang Mug (comes back)
  icon-versnipperaar.png  Shredder Blunderbuss (a short spread)
  icon-lokaal-model.png   Local Model (a small beige home server with a sticky note)
  icon-promotiebrief.png  Promotion Letter (the Super Senior line)

  projectiles/staple.png, rubberband.png, mug.png, confetti.png, crescent.png (a paper crescent:
  the wave of a melee swing)

    uv run --quiet --with pillow python art/items-v14/build.py
"""
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "themes" / "b_helpdesk"
PAL = {".": (0, 0, 0, 0), "k": (20, 18, 28, 255), "d": (41, 46, 58, 255), "g": (122, 128, 145, 255),
       "G": (190, 196, 210, 255), "w": (255, 255, 255, 255), "y": (235, 202, 66, 255), "Y": (189, 148, 32, 255),
       "r": (229, 72, 77, 255), "R": (179, 40, 48, 255), "b": (150, 100, 60, 255), "B": (100, 64, 40, 255),
       "c": (168, 240, 255, 255), "C": (80, 140, 200, 255), "p": (244, 241, 232, 255), "P": (200, 194, 176, 255),
       "n": (52, 84, 160, 255), "N": (34, 52, 108, 255), "e": (214, 200, 160, 255), "E": (168, 152, 112, 255),
       "t": (64, 196, 178, 255), "m": (230, 120, 150, 255), "M": (176, 70, 104, 255), "s": (250, 236, 120, 255)}

ICONS = {
    "lanyard": """
...kkkkk....
..knnnnnk...
.knkkkkknk..
kNk.....kNk.
kNk.....kNk.
.knk...knk..
..knk.knk...
...knknk....
....kGGk....
...kGggGk...
...kpwwpk...
...kpPPpk...
....kkkk....""",
    "papiersnijder": """
.........kk.
........kGGk
.......kGgk.
......kGgk..
.....kGgk...
....kGgk....
...kGgk.....
.kkRkkkkkkk.
kpppppppppPk
kpkpkpkpkpPk
kPPPPPPPPPPk
.kBk....kBk.
..k......k..""",
    "paraplu": """
.....kk.....
...kkrrkk...
..krrrrRRk..
.krrrrrrRRk.
krrRrrRrrRRk
kkkkkkkkkkkk
.....kBk....
.....kBk....
.....kBk....
.....kBk....
..k..kBk....
..kBkkBk....
...kBBk.....""",
    "nietpistool": """
............
.kkkkkkkkk..
kGGGGGGGGGk.
kgggggggggGk
kddddddddgGk
.kkkkkkkkddk
.......kRRk.
......kRRk..
......kRRk..
.....kRRk...
.....kkk....
............
............""",
    "elastiek": """
............
..kkkkkkkk..
.kmmkkkmmmk.
kmkMk.kMkmk.
.kmmkkkmmk..
.kkkkkkkkkk.
keeeeeeeeEk.
keEEEEEEEEk.
keeeeeeeeEk.
keeeeeeeeEk.
kEEEEEEEEEk.
.kkkkkkkkk..
............""",
    "mok": """
.k..........
k...........
k..kkkkkk...
k.kwwwwwwk..
.kwbbbbbbwk.
.kwwwwwwwkkk
.kwwrrwwwk.k
.kwwrrwwwk.k
.kwwwwwwwkkk
.kPwwwwwPk..
..kPPPPPk...
...kkkkk....
............""",
    "versnipperaar": """
............
.kkkkkkkkkk.
kGGGGGGGGGGk
kGgkkkkkkgGk
kGgcggggggGk
kddddddddddk
kdkdkdkdkdkd
.kpkpkpkpk..
.kpkpkpkpk..
..kpkpkpk...
..kp.kp.kp..
...k..k..k..
............""",
    "lokaal-model": """
..kkkkkkkk..
.keeeeeeeEk.
.kekkkkkkEk.
.keeeeeeeEk.
.kekkkkkkEk.
.keeeeeeeEk.
.kektkkkkEk.
.keeeeeeeEk.
.kekkkkkkEk.
.keeekkkkkk.
.kEEEksssyk.
..kkkksyyyk.
.....kkkkk..""",
    "promotiebrief": """
............
............
kkkkkkkkkkk.
kpkPPPPPkpk.
kppkPPPkppk.
kpppkPkpppk.
kppppkppppk.
kppppyyyppk.
kpppyYsYypk.
kpppysyyypk.
kkkkkyYykkk.
.....kRk....
....kR.Rk...""",
}

SHOTS = {
    "staple": """
kkkkkkkkkkkk
kGGGGGGGGGGk
kgkkkkkkkkgk
kgk......kgk
kkk......kkk""",
    "rubberband": """
.kkkkkkkkkk.
kmmmmmmmmmmk
kmk......kmk
kMk......kMk
kMMMMMMMMMMk
.kkkkkkkkkk.""",
    "mug": """
..kkkkkk...
.kwwwwwwk..
kwbbbbbbwkk
kwwwwwwwwkwk
kwwrrwwwwkwk
kwwwwwwwwkk.
.kPPPPPPk..
..kkkkkk...""",
    "confetti": """
.k...k...k...
kpk.kwk.kmk..
.kk..kGk.kk.k
..kwk..kpk.kmk
.kmk.k..k...k
..k.kpk.kwk..
.....k...k...""",
    "crescent": """
......kkk...
.....kpwwk..
.......kpwk.
........kpwk
........kpwk
........kpwk
........kpwk
.......kpwk.
.....kpwwk..
......kkk...""",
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
        assert im.size == (12, 13), (name, im.size)
        im.save(THEME / "props" / f"icon-{name}.png")
        ims.append(im)
    for name, art in SHOTS.items():
        im = draw(art)
        # the item schema: a projectile skin is 12-24 px long
        assert 12 <= max(im.size) <= 24, (name, im.size)
        im.save(THEME / "projectiles" / f"{name}.png")
        ims.append(im)
    sheet = Image.new("RGBA", (len(ims) * 16 + 4, 17), (59, 69, 88, 255))
    for k, im in enumerate(ims):
        sheet.alpha_composite(im, (4 + k * 16, 2))
    sheet.resize((sheet.width * 8, sheet.height * 8), Image.NEAREST).save(Path(__file__).parent / "sheet.png")


if __name__ == "__main__":
    main()
