# Projectiles, Theme B, direction A

Player projectiles are office objects chosen by the items; enemy projectiles are filled geometric
shapes per family. The rules, the item data (`visual.projectileSprite`) and the priority rule
are in `docs/explanation/style-guide-b.md` §3 and §4.

- `sheet.png`: the review sheet. Per skin: gameplay size (1x) on dark and on the floor, 4x for
  review, the item it belongs to; the enemy shapes at the same scale underneath.
- `sprites/`: the sprites at gameplay size (drawn for the 640x360 grid; the game draws them as
  they are on its 480x270 grid since the M1 art pass, where they read larger), transparent PNG,
  pointing right. Player: `default` (ticket, v2), `mouse` plus `trail-cable`, `keyboard`,
  `phone`, `pencil` (Mulder), `beam` (laser, the engine stretches the body). Enemy: `e-ticket`
  (the bad ticket, the designed M1 enemy shot; unused since 4 Dec 2026 until the per-type design), `e-circle`, `e-diamond`, `e-arrow`, `e-star`,
  `e-wave`, `e-zone`, `e-beam` (enemy laser).
- **v0.4, 5 December 2026 (Mark's playtest: "Sprites moeten echt duidelijker. Nu lijken de
  muizen op spermacellen."):** the mouse is redrawn by agy (`art/projectiles-v04/`, build script,
  brief, provenance and the review sheets there): 21x16, a broad body with a semicircle front,
  two lighter buttons split by a seam, a scroll wheel and a short cable that hooks from the front
  over the top, drawn into the sprite, so it rotates with it. The wavy cable trail behind it is
  gone (the item's `trail` is `null`): an oval with a thin wavy tail was the problem. The eraser
  is redrawn too (16x10, a stepped grip over a square felt pad; the old one read as a pill). The
  other skins and the pickups were checked at 1x on four floors (the Helpdesk, the server room,
  the Cloud and the new dark deep-space floor) and in greyscale, and kept
  (`art/projectiles-v04/check.png`).
- **v2, 3 December 2026 (Mark's mail, 11:36):** the default ticket redrawn to read more clearly
  (a card with a dark header stripe, blank text lines, a folded corner, a perforated tail) and the
  bad ticket added (magenta, white core, torn ends, ink outline). Drawn by `build.py`, no new
  generation; the sheet and checks were rebuilt with them (`FONTS=<dir> python build.py`).
- `checks/stress-150.png`: about 150 player shots (all six skins, one sector each; in a run a
  build has one skin) and 60 enemy shots around the player, in the empty test room with the
  four enemies and the player from `art/model-sheets/` at gameplay size; shown at 2x.
  `checks/tickets-150.png`: the hardest case, one build with the brightest skin (150 paper
  tickets) fired from the player outward, from 8 game pixels off the hitbox, plus the enemy laser
  next to the player's white beams. `checks/on-mock-150.png`: the same load on the approved gameplay mock of the style frames (its
  old hollow enemy shots are still baked in, which shows the difference). `*-checks.jpg`:
  greyscale, deuteranopia and protanopia simulations of each.
- `raw/`: the two generated images; `provenance.yml`: tool, prompt and date (2 generations).
- `build.py`: draws every sprite pixel by pixel on the game grid and composes the sheet and checks.

## How the sprites were made

The image model drew the six objects well as designs (`raw/projectiles-v1.jpg`), but its pixel art
has no true grid: reduced automatically to 16-24 px the keyboard, phone and pencil turned into
mush (tried first). So the generated sheet sets the designs and colours, and `build.py` draws each
sprite on the 640x360 grid. That is also how production makes small sprites (style guide §9).

## Findings of the checks

- **Enemy shots are found at once** in colour, greyscale and both colour-blind simulations, on
  both backgrounds and between 150 player shots: a dark outline around a white core is visible
  on light and dark floor tiles alike. Direction A's weak point in the frames (hollow shots that
  faded into the grey floor in greyscale) is gone; compare the old hollow shots in
  `checks/on-mock-150.png`.
- **The player and hitbox stay findable**: the hitbox (white core, ink ring, orange ring) sits on
  top of everything.
- **Player shots compete more in greyscale than in colour**: paper and beige objects are light, so
  in greyscale they are as bright as the enemy shots' cores. What separates them there is the
  edge (light rim against a dark outline) and the form (object against simple shape), plus the
  75 % opacity. It holds in these checks, also in `tickets-150` right around the hitbox (the
  tightest case: tickets and enemy shots overlap there, and the enemy shots still stand out by
  their dark ring); the M2 engine test at 600 shots decides whether the paper ticket gets a darker
  shade or the player shots go down to 60 %.
- The enemy laser (magenta, white core, ink edges) and the player's beam (white, light-cyan edge)
  do not look alike in any of the three renders.
- The mouse's cable trail makes that sector the busiest; trails stay at one per projectile (rule
  4 of §4.3).
- These are composed mocks, not engine screenshots; the rotations use the same up-rotate-down
  method that production uses to pre-render 16 directions.
