# Character sprites, Theme B, direction A

The production sprites for the 480x270 game grid: the player 42 game pixels high; since v0.2
(Mark's playtest of 4 December 2026: "enemies mogen meer dezelfde stijl als main character") the
four enemies come from new sheets in the player's stocky proportions (`art/model-sheets/raw/ms2-*`,
provenance there) at 40-44 (De Stagiair 40), plus the two first bosses (60-64) and the two
familiars. M1 had the enemies at 46-48 in realistic proportions.

- `build.py` writes `themes/b_helpdesk/characters/<name>.png` (a strip of 4 walk frames) and
  `preview.png` (all frames at 6x). Run: `python3 art/characters/build.py` (Pillow, numpy).
- Source: the three-quarter view of each approved model sheet (`art/model-sheets/raw/`); no new
  generation. The reduction keeps the sheet's own colours (palette mode, not averaging), keeps the
  possessed teal of eyes and earpieces and the player's orange lanyard, adds an ink outline, a
  rim of light on the top-left edges and a dithered floor shadow. `EDITS` holds the hand
  clean-up per character (De Klant's eyes and open mouth).
- The walk cycle is a step cycle made by script from the one pose (art pass 2, 3 December 2026):
  the pose (also the idle frame), left lower leg lifted 3 px, passing with a 1-pixel bob, right
  leg lifted. The first
  version moved the lower legs by one pixel and read as standing still. Near-black clothing of the
  enemies is lifted towards charcoal violet (`lift_darks`) so suits separate from the dark carpet,
  single-pixel noise is cleaned before the outline (`clean`), and the floor shadow is firmer.
  Hand-drawn cycles and the other views (back, side) come with the M2 animation pass.

## v0.4 (Mark's playtest of 5 December 2026)

- Six new sheets by agy (`art/model-sheets/raw/ms4-*`, provenance there): three roles that clash
  with the others (De Developer, De Accountmanager, De Jurist, 40-41 px) and three elder Greats
  (De Eeuwige Vergadering, De Diepzeedirecteur, De Deadline, 70-72 px).
- `build.py name ...` rebuilds only those sprites. New per-character options: `float` (no legs:
  a 1-pixel hover bob over a fixed shadow instead of the step cycle), `teal_strict` (only
  green-leaning teal counts as the possessed glow, so a light-blue suit stays blue), `warm_to`
  (orange-ish pixels recoloured: the player's orange is a gameplay signal), `crop_bottom` and
  `largest` (clean-up of a drawn baseline and bits of the neighbouring view).
- The corrupted variants per depth (`<name>-c1/-c2/-c3.png`) are drawn over these sprites by
  `art/corruption/build.py` (agy).
