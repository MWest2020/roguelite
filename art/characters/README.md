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

## v0.9 (two more playable characters)

- Two new sheets by agy (`art/model-sheets/raw/ms9-*`, provenance there), with the player's sheet
  as the style and proportion reference: **De Hotdesker** (`speler-snel.png`: lean and quick, rolled
  sleeves, headset, red sneakers, laptop bag, takeaway coffee) and **De Sysadmin**
  (`speler-zwaar.png`: big and heavy-set, beard, glasses, green hoodie, cargo shorts, a steel
  server-rack rail over his shoulders as a melee club). Both are 40 px plus the outline (42), like
  the player, and both keep the player's orange lanyard: the orange is the player's signal.
- The player variants keep their own darks like the player (no `lift_darks`: the `speler*` keys).
- New option `pre_edits` (table `PRE_EDITS`): hand drawing on the reduced grid *before* the outline,
  for props too thin to survive the reduction. De Sysadmin's rack rail is about 1.5 px thick at
  gameplay size and took the khaki of his shorts in the palette, so the rail (2 px of steel with a
  row of holes, passing behind his head), the hand that grips it and the raised sleeve are redrawn
  there. Everything else is the plain reduction; no fallback derivation from `speler.png` was needed.
- Not wired into the game here: the sprites only exist in the theme folder (the character choice is
  gameplay work).

## v0.10 (floor 4 "Marketing & Socials", the canteen host, mutations)

- Four new sheets by agy (`art/model-sheets/raw/ms10-*`, provenance there), with the player's sheet as
  the reference (and De Manager's for the boss scale). Mark wanted an influencer/social-media floor; the
  satire aims up at corporate performative virtue, never at people or identities:
  **De Engagementboer** (`de-engagementboer.png`, a farmer with a phone in each hand and a seed bag spilling
  blank hearts and speech bubbles), **De Merkambassadeur** (`de-ambassadeur.png`, a paid "protester" with a
  blank sign, a price tag and receipt, a timesheet clipboard), **De Ringlamp** (`de-ringlamp.png`, a ring
  light on a walking tripod, the teal eye on its phone screen) and the boss **De Chief Purpose Officer**
  (`boss-purpose.png`, 62 px, a beaming executive holding up a giant phone, rainbow scarf and lanyard).
- New option `box`: the crop of the three-quarter view set by hand, when the sheet's views touch (the next
  view's hat brim, the previous view's price tag); with `largest` for the stray bits.
- `EDITS` now holds De Ringlamp's slit pupil and De Chief Purpose Officer's `purpose_edits()`: the sheet's
  six-stripe scarf and lanyard reduce to brown at 62 px, so scarf, lanyard, badge and the heart T-shirt are
  redrawn on the grid. `RAINBOW` is the exact stripe palette (the orange stripe a red-orange, never the
  player's orange) that `art/corruption-v10/build.py` turns grey for `boss-purpose-grijs.png` (the "1 July"
  phase: only those pixels change).
- Code-drawn on top (no image model): the floor-4 enemies' `-c1` variants, the canteen host's eldritch stages
  `npc-kantine-e1/e2/e3.png` (`art/corruption-v10/`), and nine mutation wearables `wear/m-*.png` plus ten
  item icons (`art/mutations-v10/`). Previews in `docs/images/v0.10/`.

## v0.11 clean pass (Mark, 15 Dec 2026: "less detail, a bit larger")

`art/clean-v11/build.py` (code only, no image model; provenance in `art/clean-v11/provenance.yml`). A
first pass towards a cleaner look, from our own model sheets:

- **Ordinary enemies** (all 20 ordinary colleagues except De Zwam): re-reduced from their sheet at
  1.18x the v0.10 height (40 -> 47 px, figure with outline 42 -> 49), with a palette of 8 colours per
  sprite (median cut over the figure's own pixels, near-equal colours merged) instead of 28, so
  shading reads as flat two-tone areas; the possessed teal stays on top as a signal. Two majority
  passes remove single-pixel noise, stray silhouette dots are cut, dark suits are lifted further
  (0.6 instead of 0.45) so they separate from the ink outline, and the outline is solid ink with no
  rim of light (the rim was the speckle). Shadow and step cycle as before. About 10 colours per
  sprite (was 37-51).
- **Corruption variants** (`-c1/-c2/-c3`): the pixels each v0.10 variant added or changed over its
  base are carried onto the new base frame by frame (per-axis scale from the old figure's box to the
  new one, anchored at the feet, nearest neighbour). The padding scheme stays (sides and top, none
  below, scaled with the figure), so a variant is still drawn bottom-centred on the same spot.
- **Player characters**: exactly the same silhouette and 24x44 (27x44, 31x44) frames, because every
  wear overlay (`wear/*.png`) is drawn at fixed pixel coordinates of that frame: only the colours
  change (rim light out, a shared small palette over the four frames, single-pixel noise cleaned;
  the orange lanyard, the ink and small accents such as De Hotdesker's red sneakers stay exact). The
  script asserts the alpha is unchanged. Making the player larger needs the wear overlays redrawn.
- The old sprites are read from git at v0.10 (`BASE_REV`), so a re-run gives the same files.
  Before/after: `docs/images/v0.11/sprites-before-after.png`.
