# Style preview C: bright cartoon

The direction of `docs/plans/v0.17.md` §6, option C, in motion: a warm, bright office (a warm beige
checker floor under lamp light, dusk in the windows, a mint back wall, a wooden double door, a soft rug),
flat colours, a 2 px plum ink outline round every character, prop and pickup, and colleagues about
1.5x today's size with a big head and a face that carries the state. Everything is drawn at half
resolution and doubled, so a drawn pixel is a 2x2 block. The possession still shows, but cheerful:
teal glowing eyes with a pale halo (the Customer's whole lenses glow); a freed colleague has plain
wide eyes, a puzzled mouth and two thought bubbles, and walks off. The least horror of the three,
the most readable.

## Provenance

- **Model:** claude-fable (Claude Fable 5.2), as art director and pixel artist.
- **Date:** 2026-12-24.
- **Method:** drawn from primitives by one deterministic script, `build.py` (Pillow and numpy:
  rectangles, ellipses, polygons and hand-written pixel maps; no image model, no randomness, no
  external image). The characters are a small puppet (legs, torso, two arms, head, face, things in
  the hands, effects), each part outlined on its own layer, posed per frame from a table of numbers.
- **Visual pass, 2026-12-24 (same model, same script),** after the first run in the engine and an
  outside critique: the windows show an early-evening dusk sky with a low sun instead of a daytime
  sky, with two lit ceiling lamps and pools of lamp light on the floor; the floor is a little
  deeper and cooler; the stress ball and both enemy shots have a saturated core, the ink line and
  a pale rim outside it; the held wind-up frame (row 2, frame 2) of every colleague has a bright
  pink 2 px contour outside the ink line; the bodies are 4 px shorter (the cell stays 60x84); the
  HUD band takes a deep mint from the wall (`style.json` `hud`).
- **Repository sprites used as a base:** none. C is drawn fresh. The approach (half resolution,
  doubled) and the starting palette follow the still mockup `docs/images/v0.17/art-C-cartoon.png`
  made by `art/plans-v17/mockups.py`.
- **References to other work:** none. The four characters are our own designs; no text, letters or
  digits in any image; no gore.

## Run

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/style-previews/c/build.py

It writes every file of `../CONTRACT.md` into `preview/styles/c/` and the contact still
`check.png` (2x) next to this file, and prints a warning if a frame would fall outside its cell.

## What is in it

| File | Size | Note |
|---|---|---|
| `room.png` | 480x270 | back wall 18..70, side doorways at y 122..178, front wall from 258 |
| `player.png` | 240x252 | Mike: idle 4, walk 4, throw 2 |
| `enemy-klant.png`, `enemy-stagiair.png`, `enemy-pm.png` | 240x588 | 7 rows each, as in the contract |
| `hearts.png` | 192x16 | 8 hearts of 24x16 |
| `ball.png` 20x20, `shot-stagiair.png` 18x18, `shot-pm.png` 20x16 | | round splash against a pointed ticket: different by shape |
| `pickup-heart.png` 22x20, `pickup-backup.png` 22x22 | | |
| `prop-desk.png` 84x66, `prop-plant.png` 36x54, `prop-cooler.png` 32x62 | | |
| `style.json` | | cell 60x84, heart 24x16; no light, glow or shadow image |

The cell is 60x84 rather than 52x84: the bodies are about 40 px wide, the extra width is room for
the lunge, the thrown arm and the things that fly off in a hit.

The tells: the Customer leans back, digs a heel in and grits his teeth, then goes head first; the
Intern hugs the tray and puffs up, then flings it over the head (coffee all round); the Project
Manager lifts the pink ticket, leans back and points, then whips the arm forward.
