# v0.17 art-direction mockups

Mockups for the v0.17 plan, so Mark can choose a direction. Not production art.

| File | What |
|---|---|
| `docs/images/v0.17/art-A-crisp.png` | Option A, "crisp, more contrast": today's grid and sprites, darker calm floor, ink outlines, no big light cones |
| `docs/images/v0.17/art-B-noir.png` | Option B, "late-shift noir": limited palette, one working tube and amber desk lamps, silhouettes with a rim light |
| `docs/images/v0.17/art-C-cartoon.png` | Option C, "bright cartoon": drawn at 240x135 and doubled, 2 px outlines, flat colours |
| `docs/images/v0.17/art-options.png` | the three side by side at 2x, labelled A/B/C |
| `docs/images/v0.17/hearts-v17.png` | the new hearts at 8x and 1x, in colour and in greyscale (rule 8: they differ by shape) |

Each scene is one room at 480x270 game pixels, shown at 3x (1440x810): the player throwing stress
balls, one colleague walking, one in a wind-up (squash, flash rim, floor telegraph), one flinching
from a hit, one being freed (teal and violet glitch pixels, a confused colleague walks off), two
desks and the HUD band with the plain hearts.

## Provenance

- **Made by:** the script `art/plans-v17/mockups.py` (Pillow and numpy), written by Claude
  (model `claude-fable-5-2`) on 2026-12-23. No image model, no prompt, no external reference images.
- **Run:** `uv run --quiet --with numpy --with pillow python art/plans-v17/mockups.py`
  (deterministic: the glitch pixels use a fixed seed).
- **Repository sprites used as a base (A and B, recoloured and re-outlined):**
  `themes/b_helpdesk/characters/speler.png`, `de-stagiair.png`, `de-klant-yell.png`,
  `de-projectmanager.png`, `de-scrum-master.png`; `themes/b_helpdesk/room/base.png`, `desk.png`,
  `workstation.png`, `plant.png`; `themes/b_helpdesk/projectiles/stressball.png`.
- **Option C and the hearts** are drawn from primitives in the script; nothing is loaded.
- **Font:** the A/B/C labels use `themes/b_helpdesk/fonts/Silkscreen-Regular.ttf` (OFL, already
  in the repository). No other text is baked in (rule 9); the grey squares in the HUD stand in
  for the text and slots that Godot renders. The small question mark over the freed colleague is
  a pictogram.

## The hearts

- red: full, half (left half filled, right half a hollow ring), empty (a hollow ring);
- backup power: amber, two plug pins on top and a dark bolt inside; absorbs damage first, cannot
  be healed;
- overworked: slate-violet, cracked, and the right half has dropped one pixel; locked by a
  negative status until it ends.

The HUD row shows 2 full + 1 half, 2 backup, 1 overworked.
