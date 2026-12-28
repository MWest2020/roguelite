# Enemy art audit (28 Dec 2026)

Mark's verdict of 27 Dec: "enemy art is scattered between old and new." This is the count of
what is old and what is new, what a script could fix, and what has to be drawn again. What this
PR delivers is a glow and contrast fix, one shadow convention, and a redraw plan. It is not
unified art: that needs the redraws.

Numbers come from `art/v017/enemy_audit.py` (it measures the files; rerun it after any art
change), the picture from the same script: `docs/images/enemy-generations.png`.

![every enemy type by generation](../images/enemy-generations.png)

Rows, top to bottom (the coloured bar above a row is its generation): A the eight on the v0.17
rig; B the ten v0.17 lore types (two rows); C the fourteen v0.13 strips (two rows); D the fifteen
v0.14 strips (two rows). Each on a floor of the game (Helpdesk, open plan, HR, marketing), at 4x.

## Headline

- **47 types, four generations.** A: 8 on the v0.17 rig (`art/v017/build.py`). B: 10 v0.17 lore
  sheets (`rnd.py`, `rnd_machines.py`, `nyarl.py`, `azathoth.py`). C: 14 strips last drawn in
  v0.13 (`art/chibi-v12` figures, `art/detail-v13`). D: 15 strips last drawn in v0.14
  (`art/detail-v14`). So 18 types are new and 29 are old.
- **The clash is not the outline.** Every old strip already had a closed line of exact ink
  `#14121c` round its opaque pixels (100 % of the silhouette edge, 99.7 % on one type). The style
  pass of 24 Dec did what an outline can do; this PR changes nothing about it.
- **The clash is size, head and motion.** The twelve old human colleagues stand 54-59 px tall
  with a head that is close to half the figure; the five human rig colleagues stand 40-49 px
  with a smaller head on a body with a cut of its own. That is about 1.3x: an old colleague next to a new one looks like an adult next to a child, and no
  whole-number scale fixes it. The old ones walk on 4 frames and act their moves by being
  squashed and tilted by code; the new ones have 13 rows of drawn poses.
- **Three things were louder than they had to be, and those are fixed here** (group b, below):
  the old strips' eyes glowed 2.7x stronger and twice as wide as a sheet's; their dark neutral
  clothes sat on the floor's own tone (mean luma of the twelve colleagues 0.31-0.53, eight of
  them under 0.40, against the rig's 0.44-0.57); and their contact shadow was a dithered patch
  baked into the strip, which lifted, turned and flashed with the sprite, while a sheet's is an
  ellipse the game draws and keeps on the floor.
- **Fixed mechanically: all 29 old types** (75 strip files). For **9** of them that is enough.
  **20 still need a redraw**: 12 colleagues and 8 bosses, about 14.5 working days of agent time
  in all, 5.5 for the eight that show on floors 1-3 (the table at the end).

## What was measured

- **Where**: `floors.json` per floor (1-16): `types` (waves), `bosses`, `elite` groups, `squads`,
  `spawners`.
- **Gen / drawn by**: the newest commit that drew the file before the style pass
  (`git log --follow`; the style pass of 24 Dec only recoloured). 37d3137 is the v0.13 detail
  pass, ea0d319 the v0.14 one, 89291a4 the v0.17 rig, fd43e10 / fc0ae72 / bc97612 the lore phases.
- **Cell, figure h**: the frame size the game reads and the height of the opaque pixels of frame
  0 (the old strips' baked shadow, 2-3 rows under the feet, is not counted).
- **View**: by eye from the contact sheet.
- **Outer edge = ink**: the share of silhouette-edge pixels (opaque with a not-opaque
  4-neighbour) that are `#14121c`, in frame 0. The same before and after this PR.
- **Colours**: distinct colours in frame 0. The old strips have FEWER than the rig (15-47 against
  43-56 for its seven figures): their ramps are already three or four steps, so nothing was snapped.
- **Mean luma**: of the pixels inside the outline, Rec. 709 on the stored values. "was" is before
  this PR.
- **Needs**: (a) nothing, (b) a mechanical fix, (c) a redraw on the rig.

| Type | Where (floors) | Gen | Drawn by (commit) | Cell | Figure h | View | Outer edge = ink | Colours | Mean luma | Walk frames | v0.17 sheet | Needs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `de_klant` | waves 1,2,5,8,10,11,12,13,14,16; elite 6,8,11,12,14,16; squads 1,2,5,8,16 | A | 89291a4 2026-12-24 | 44x64 | 44 | 3/4 right | 100 % | 45 | 0.56 | 6 | yes, 13 rows | (a) |
| `de_stagiair` | waves 1,2,3,8,10,12,13,14; elite 6,8,11,12,14; squads 1,2,3,10 | A | 89291a4 2026-12-24 | 44x64 | 40 | 3/4 right | 100 % | 49 | 0.57 | 6 | yes, 13 rows | (a) |
| `de_projectmanager` | waves 2,3,6,7,8,9,12,13,14; elite 6,8,11,12,14; squads 2,3,6,7,8,9,12,13 | A | 89291a4 2026-12-24 | 44x64 | 49 | 3/4 right | 100 % | 43 | 0.47 | 6 | yes, 13 rows | (a) |
| `de_scrum_master` | waves 2,3,7,8,9,11,12,13,14; elite 6,8,11,12,14; squads 2,3,7,11,14 | A | 89291a4 2026-12-24 | 44x64 | 42 | 3/4 right | 100 % | 47 | 0.44 | 6 | yes, 13 rows | (a) |
| `de_printer` | waves 2,6,7,8,10,12,13,14,16; elite 6,8,11,12,14; squads 2,6,7,8,10,13,16 | A | 89291a4 2026-12-24 | 44x64 | 46 | 3/4 right | 95 % | 18 | 0.55 | 6 | yes, 13 rows | (a) |
| `de_recruiter` | waves 3,6,7,8,10,12,13,14; elite 3,6,8,11,12,14; squads 3,6,7,8,10,12,14 | A | 89291a4 2026-12-24 | 44x64 | 48 | 3/4 right | 100 % | 46 | 0.54 | 6 | yes, 13 rows | (a) |
| `de_influencer` | waves 4,5,7,8,9,11,12,13,14,16; elite 4,5,7; squads 4,5,7,8,9,11,12,14,16 | C | 37d3137 2026-12-16 | 41x59 | 55 | 3/4 right | 100 % | 23 | 0.49 (was 0.47) | 4 | no | (c) redraw; (b) applied |
| `de_consultant` | waves 5,6,7,8,9,11,12,13,14; elite 6,7,9; squads 5,6,7,8,9,11,12,13,14 | C | 37d3137 2026-12-16 | 37x62 | 58 | 3/4 right | 100 % | 23 | 0.38 (was 0.34) | 4 | no | (c) redraw; (b) applied |
| `de_melding` | waves 4,5,6,8,10,11,12,13,14; elite 4,5,10; squads 4,5,8,10,11,13 | D | ea0d319 2026-12-17 | 20x25 | 23 | front (object) | 100 % | 17 | 0.39 (was 0.36) | 4 | no | (b) done |
| `de_developer` | waves 2,6,8,9,10,12,13,14,15,16; elite 16; squads 2,6,8,9,10,12,13,14,16 | C | 37d3137 2026-12-16 | 41x62 | 57 | 3/4 right | 100 % | 24 | 0.40 (was 0.36) | 4 | no | (c) redraw; (b) applied |
| `de_accountmanager` | waves 5,7,8,9,11,12,13,14,16; elite 16; squads 5,7,8,9,11,13,16 | C | 37d3137 2026-12-16 | 38x62 | 57 | 3/4 right | 100 % | 31 | 0.41 (was 0.39) | 4 | no | (c) redraw; (b) applied |
| `de_jurist` | waves 3,5,7,8,9,10,11,12,13,14; squads 3,5,7,8,9,10,11,12,13,14 | C | 37d3137 2026-12-16 | 41x60 | 55 | 3/4 right | 100 % | 28 | 0.41 (was 0.38) | 4 | no | (c) redraw; (b) applied |
| `de_moderator` | waves 3,4,5,8,11,13,14; elite 4,8,11,13; squads 3,4,5,8,11,13,14 | C | 37d3137 2026-12-16 | 40x61 | 57 | 3/4 right | 100 % | 29 | 0.34 (was 0.31) | 4 | no | (c) redraw; (b) applied |
| `de_marketeer` | waves 4,5,7,8,9,13,14; elite 4,5,7; squads 4,5,7,9,13,14 | C | 37d3137 2026-12-16 | 39x61 | 57 | 3/4 right | 100 % | 22 | 0.45 (was 0.41) | 4 | no | (c) redraw; (b) applied |
| `de_postbode` | waves 1,2,3,5,10,11; elite 2,3,5,9; squads 1,2,3,10,11 | C | 37d3137 2026-12-16 | 38x59 | 55 | 3/4 right | 100 % | 22 | 0.40 (was 0.38) | 4 | no | (c) redraw; (b) applied |
| `de_programmeur` | waves 2,6,7,9,12,14,15,16; elite 2,6,12; squads 2,6,7,9,12,14,16 | C | 37d3137 2026-12-16 | 39x61 | 56 | 3/4 right | 100 % | 32 | 0.43 (was 0.40) | 4 | no | (c) redraw; (b) applied |
| `de_loodgieter` | waves 6,10,12; elite 6,10,12; squads 6,10,12 | C | 37d3137 2026-12-16 | 44x64 | 59 | 3/4 right | 100 % | 30 | 0.41 (was 0.37) | 4 | no | (c) redraw; (b) applied |
| `boss_manager` | boss 1,2,3,5,6,7,9,10,11; elite 2,3,5,7,8,9 | A | 89291a4 2026-12-24 | 56x80 | 68 | 3/4 right | 100 % | 56 | 0.45 | 6 | yes, 13 rows | (a) |
| `boss_hr` | boss 1,2,3,6,7,9,11 | A | 89291a4 2026-12-24 | 56x80 | 64 | 3/4 right | 100 % | 48 | 0.46 | 6 | yes, 13 rows | (a) |
| `boss_kater` | boss 1,2,3,5,7,9,11 | D | ea0d319 2026-12-17 | 44x76 | 72 | 3/4 right | 100 % | 34 | 0.43 (was 0.41) | 4 | no | (c) redraw; (b) applied |
| `boss_ambitie` | boss 2,3,5,6,7,9,10,11 | D | ea0d319 2026-12-17 | 47x76 | 71 | 3/4 right | 100 % | 28 | 0.39 (was 0.35) | 4 | no | (c) redraw; (b) applied |
| `boss_klant` | boss 3,5,6,7,9,10,11 | D | ea0d319 2026-12-17 | 48x77 | 72 | 3/4 right | 100 % | 37 | 0.44 (was 0.41) | 4 | no | (c) redraw; (b) applied |
| `boss_printer` | boss 5,6,9,10 | D | ea0d319 2026-12-17 | 66x90 | 85 | 3/4 right | 100 % | 29 | 0.52 (was 0.49) | 4 | no | (b) done |
| `boss_ceo` | boss 7,9,11 | D | ea0d319 2026-12-17 | 60x80 | 73 | 3/4 right | 100 % | 32 | 0.45 (was 0.42) | 4 | no | (c) redraw; (b) applied |
| `boss_cfo` | boss 5,7,9,11; elite 7,9,11,14 | D | ea0d319 2026-12-17 | 49x76 | 71 | front, head 3/4 | 100 % | 39 | 0.43 (was 0.40) | 4 | no | (c) redraw; (b) applied |
| `boss_cto` | boss 6,7,9,10; elite 7,9,11,14 | D | ea0d319 2026-12-17 | 43x74 | 69 | 3/4 right | 100 % | 36 | 0.39 (was 0.36) | 4 | no | (c) redraw; (b) applied |
| `boss_cthulhu` | boss 8 | D | ea0d319 2026-12-17 | 61x108 | 106 | front | 100 % | 29 | 0.34 (was 0.33) | 4 | no | (b) done |
| `great_meeting` | boss 12,13,14; elite 9,10,11,12,13,14 | D | ea0d319 2026-12-17 | 49x75 | 72 | front | 100 % | 25 | 0.31 (was 0.27) | 4 | no | (b) done |
| `great_deepsea` | boss 12,13,14; elite 9,10,11,12,13,14 | D | ea0d319 2026-12-17 | 45x76 | 74 | 3/4 right | 100 % | 33 | 0.37 (was 0.34) | 4 | no | (b) done |
| `great_deadline` | boss 12,13,14; elite 9,10,11,12,13,14 | D | ea0d319 2026-12-17 | 42x77 | 74 | front | 100 % | 36 | 0.49 (was 0.47) | 4 | no | (b) done |
| `de_zwam` | spawner 4,5,6,7,8,9,10,11,12,13,14 | D | ea0d319 2026-12-17 | 26x30 | 26 | front | 100 % | 15 | 0.58 (was 0.58) | 4 | no | (b) done |
| `de_engagementboer` | waves 4,16; elite 4; squads 4,16 | C | 37d3137 2026-12-16 | 46x59 | 54 | front | 100 % | 41 | 0.45 (was 0.44) | 4 | no | (c) redraw; (b) applied |
| `de_ambassadeur` | waves 4,16; elite 4; squads 4,16 | C | 37d3137 2026-12-16 | 49x61 | 56 | 3/4 right | 100 % | 30 | 0.54 (was 0.53) | 4 | no | (c) redraw; (b) applied |
| `de_ringlamp` | waves 4; elite 4; squads 4 | C | 37d3137 2026-12-16 | 38x63 | 57 | front (object) | 100 % | 37 | 0.42 (was 0.40) | 4 | no | (b) done |
| `boss_purpose` | boss 4 | D | ea0d319 2026-12-17 | 56x80 | 75 | front | 100 % | 47 | 0.53 (was 0.51) | 4 | no | (c) redraw; (b) applied |
| `de_dagon` | waves 10,11,12,13,14 | C | 37d3137 2026-12-16 | 46x64 | 62 | front | 100 % | 35 | 0.47 (was 0.47) | 4 | no | (b) done |
| `boss_picket` | boss 4 | D | ea0d319 2026-12-17 | 91x78 | 76 | front (group of three) | 100 % | 39 | 0.55 (was 0.53) | 4 | no | (c) redraw; (b) applied |
| `de_onderzoeker` | waves 15,16; elite 15,16; squads 15,16 | B | fd43e10 2026-12-27 | 44x64 | 44 | 3/4 right | 97 % | 54 | 0.59 | 6 | yes, 13 rows | (a) |
| `de_prototype` | waves 15; elite 15; squads 15 | B | fd43e10 2026-12-27 | 44x64 | 42 | 3/4 right | 100 % | 27 | 0.42 | 6 | yes, 13 rows | (a) |
| `de_synergie` | squads 15 | B | fd43e10 2026-12-27 | 44x64 | 42 | 3/4 right | 81 % | 69 | 0.51 | 6 | yes, 13 rows | (a) |
| `de_ethicus` | waves 15; elite 15; squads 15 | B | fd43e10 2026-12-27 | 44x64 | 41 | 3/4 right | 100 % | 50 | 0.46 | 6 | yes, 13 rows | (a) |
| `boss_buddy` | elite 15 | B | fd43e10 2026-12-27 | 56x80 | 63 | 3/4 | 100 % | 25 | 0.61 | 6 | yes, 17 rows | (a) |
| `boss_nyarlathotep` | boss 15 | B | fc0ae72 2026-12-27 | 56x80 | 73 | 3/4 right | 100 % | 60 | 0.43 | 6 | yes, 13 rows | (a) |
| `boss_azathoth` | boss 16 | B | bc97612 2026-12-27 | 96x112 | 96 | front (machine) | 97 % | 42 | 0.57 | 6 | yes, 17 rows | (a) |
| `de_piper` | summoned or scripted only (floor 15-16) | B | bc97612 2026-12-27 | 32x56 | 50 | 3/4 right | 97 % | 17 | 0.53 | 6 | yes, 13 rows | (a) |
| `de_autopiper` | summoned or scripted only (floor 15-16) | B | bc97612 2026-12-27 | 32x32 | 23 | front (object) | 100 % | 12 | 0.52 | 6 | yes, 13 rows | (a) |
| `de_caller` | summoned or scripted only (floor 15-16) | B | bc97612 2026-12-27 | 44x64 | 43 | 3/4 right | 100 % | 37 | 0.74 | 6 | yes, 13 rows | (a) |

Not in the table because they are not in `enemies.json`: the NPCs and the four players.

A note on the new ones (group a, not touched): five sheets are a little under 100 % ink on
the outer edge in idle frame 0 (`de_synergie` 81 %, `de_printer` 95 %, `de_onderzoeker`,
`de_piper` and `boss_azathoth` 97 %); the rest of the edge is dark. Synergie's is its glow rim.
Not worth a pass; their scripts are in flight in PR #149.

## What clashes most on floors 1-4

Ranked by how often a new player sees an old type beside a new one.

1. **`de_postbode`** (waves on floors 1, 2 and 3; elite on 2 and 3). The only old strip on floor
   1, a quarter of every floor-1 wave, standing a head taller than De Klant and De Stagiair
   beside him. First to redraw.
2. **`boss_kater`** (1 of 4 boss draws on floor 1, 2 of 5 on floor 2, on 3 too). The first boss a
   new player may meet is an old strip with no drawn tells, while the other two floor-1 bosses
   (`boss_manager`, `boss_hr`) have thirteen rows. Second.
3. **`de_developer`, `de_programmeur`** (floor 2: two of eight wave types, among five rig types).
4. **`de_jurist`, `de_moderator`** (floor 3: two of eight, among four rig types). Both wear black;
   before this PR their bodies were holes in the HR floor.
5. **`boss_ambitie`** (floors 2, 3), **`boss_klant`** (floor 3).
6. **Floor 4 (marketing) is all old**: `de_influencer`, `de_engagementboer`, `de_ambassadeur`,
   `de_ringlamp`, `de_marketeer`, `de_melding`, `de_moderator`, bosses `boss_purpose` and
   `boss_picket`. Inside the floor nothing clashes, because nothing is new. The player feels it
   as a step back after floors 1-3. Redraw as one batch, after the six above.

## Group (b): fixed by a script in this PR

All 29 old types, 75 files (strips, corruption variants, `boss-klant-yell`, `boss-purpose-grijs`).
Cells, frame counts and the figures' pixels stay where they are, so nothing that reads or overlays
a strip moves.

- **Art (`art/v017/unify.py`, from the git originals, byte-identical on a second run):**
  - The baked contact shadow is removed: 15 318 partly transparent pixels over the 75 files (navy
    at alpha 175 in the bottom rows; ink at alpha 110 under De Zwam). 10 of them, where the
    shadow stood in for the line under a shoe, become opaque ink; the rest become clear. Those
    are the only alpha changes. The script refuses a strip with any other partly transparent
    pixel.
  - The dark NEUTRAL ramp (luma 0.11-0.50 and saturation under 0.30, fading to nothing at 0.45:
    slate suits, hair, trousers) is lifted by up to 0.085 at luma 0.19, hue kept, so a black
    suit is a dark suit and not the floor. Saturated darks (navy, brown, red, Cthulhu's purple)
    are left alone. Mean luma rises 0.00-0.04.
  - The possessed teal is never touched. The outline is not touched: it was ink already.
- **View (`game/main.gd`):** one contact shadow under a strip, the sheets' ellipse
  (`_strip_shadow`: flat on the floor under the soles, pose scale and turn undone; a freed strip
  colleague keeps it until the figure collapses), and the strips' eye glow at the sheets'
  strength (1 px halo, peak 0.55, `ANIM_GLOW`; it was 2 px at 0.9). Nothing under `core/`; the
  seed goldens are unchanged.

**Enough for 9 types**, which are creatures or objects and were never going to stand on the
colleague rig, and whose size is right for what they are: `de_melding`, `de_zwam`, `de_ringlamp`,
`de_dagon`, `boss_printer`, `boss_cthulhu`, `great_meeting`, `great_deepsea`, `great_deadline`.
They still walk on 4 frames; that is an animation job (a sheet of their own, as the R&D machines
got), not a style clash.

Tried and left out, because it did not make anything clearly better:

- **Ramp snapping.** The old strips already use fewer colours than the rig. The grain on De
  Developer's shorts and De Kater's suit is drawn texture; snapping it flattens the one thing
  those sprites have.
- **Inner lines as dark local hues.** Built (ink masses inside the figure recoloured to the dark
  step of the material next to them), 2 % of pixels changed, no visible gain at 1x or 4x, some
  risk of mud between skin and hair. The rig itself keeps ink between its parts, so this is not
  a rule the new sheets follow either.
- **Rescaling.** 57 px to 44 px is 0.77. Not a whole number, so not done.
- **Keeping the baked shadow.** It flashed with the hit flash and lifted and turned with the pose;
  under the game's own shadow it would have been a second one.

## Group (c): needs a redraw on the rig

Not done in this PR. Each of the eight rig types took a body cut, two head maps (side and
turned), a detail function, about 80 lines of poses for thirteen rows, its carried things, the
`anim` block with its moves, anchors and strides, and then several review rounds before it was
good. A quick ninth would be the weakest sheet in the game on the floor everyone sees first.

Order and estimate (agent working time, including two review rounds each):

| # | Type | Why here | Estimate |
|---|---|---|---|
| 1 | `de_postbode` | floors 1-3, the only old type on floor 1 | 0.5 day (new things: parcels, mail bag) |
| 2 | `boss_kater` | boss on floors 1-3 | 1 day (onesie cut, tail, three moves) |
| 3 | `de_developer` | floor 2 | 0.5 day |
| 4 | `de_programmeur` | floor 2 | 0.5 day |
| 5 | `de_jurist` | floor 3 | 0.5 day |
| 6 | `de_moderator` | floors 3, 4 | 0.5 day |
| 7 | `boss_ambitie` | boss on floors 2, 3 | 1 day |
| 8 | `boss_klant` | boss on floor 3 | 1 day (has the yell frame to carry over) |
| | **floors 1-3 clean** | | **5.5 days** |
| 9-12 | `de_influencer`, `de_marketeer`, `de_engagementboer`, `de_ambassadeur` | floor 4, as a batch | 2 days |
| 13 | `boss_purpose` | boss on floor 4 (two looks: rainbow and grey) | 1 day |
| 14 | `boss_picket` | boss on floor 4: three figures in one 91 px cell | 1.5 days, or keep as a set piece |
| 15-17 | `de_consultant`, `de_accountmanager`, `de_loodgieter` | floor 5 and up | 1.5 days |
| 18-20 | `boss_ceo`, `boss_cfo`, `boss_cto` | floor 5 and up | 3 days |
| | **everything** | | **14.5 days** (less if the batches can reuse cuts and gaits; not counted on) |

Corruption stages come with each redraw (the rig takes a stage's head from the old variant strip,
as it did for the first eight), so the 39 variant strips of these types need no separate work.

## How to rerun

```
cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/unify.py [check dir]
cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/enemy_audit.py [out dir]
```
