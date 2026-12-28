# Provenance of style A's things

Everything under `themes/b_helpdesk/stylea/` in `props/`, `projectiles/`, `fx/`, `hud/`,
`status/` and `title/` (not the furniture: that is the room's). 28 Dec 2026.

## Redrawn by code from the game's own sprite (303 pictures)

- **Source:** the picture of the same path under `themes/b_helpdesk/` (the game's own art, each
  with its own provenance in the folder under `art/` that drew it).
- **How:** `art/stylea/things/build.py` `redraw`: no model. A sprite is brought to 4/3 of its size
  (up to the next multiple of 4) by doubling whole rows and columns, one in every stretch of about
  three, each time the one where the sprite changes least, the same for every frame of a strip;
  then every pixel to the master palette (nearest in Lab), alpha to 0 or 255.
- **Edits on top:** the dithered smoke and dust (`fx/boom-4`, `fx/boom-5`, `props/dust-*`) and
  the burn mark (`fx/scorch`) are flat shapes (no dither on an effect; the burn in the floor
  ramp's darkest); an enemy shot's (`projectiles/e-*`) ink outline is the pink ramp's darkest.
- **Which:** every picture listed in `sizes.json` (written by the build, with the game's and
  style A's frame size): all of `projectiles/`, `fx/`, `hud/`, `status/`, and `props/` without
  the later floors' arenas (`SKIP_PROPS` in `build.py`).
- **Tries:** one. The smoke's flattening was added after the first check sheet.

## Generated

### src/title.jpg

Used for: `title/title.png` (brought to 640 x 360 by the picture's own pixels, a fifth darker,
the master palette with an ordered 4 x 4 dither).

- Model: agy `generate_image` (Google's image model through the Antigravity CLI, Mark's Ultra
  login), called by `gen.sh`. Date: 28 Dec 2026. Tries: one (an earlier call failed on a wrong
  reference path and made no picture).
- Reference: `docs/images/art-overhaul/frame-a-pixel-office.jpg` (our own style frame A).
- Prompt: `prompts/title.txt`. It names no game, studio or artist. No text in the picture.
