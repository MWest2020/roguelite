# Style A: worn items

What a hero carries shows on the hero (Mark, 17 Dec 2026: "Items that are wearables should show
on the character"). The game's own look has a strip per piece and character, drawn on one
facing; a style A hero has three facings and sixteen frames. So a piece here is **one small
picture per facing** that the game lays on an anchor of the figure, frame by frame.

| File | What |
|---|---|
| `lib.py` | the letter grid a piece is drawn in (one letter a palette colour), the ink outline, turning and moving a drawing |
| `pieces_start.py` | the start items: the Five-Kilo Keyboard, the headset, the stress ball, the patch cable |
| `pieces_head.py` | hats, glasses, the dust mask |
| `pieces_body.py` | neck, chest, back, the hoverboard |
| `pieces_hands.py` | what is held |
| `pieces_mutations.py` | the nine mutations |
| `pieces_sheet.py` | what recolours the figure itself (shoes, shirts): one picture per hero, made from the hero's sheet |
| `hands.py` | where the two hands are, per hero, row and column: the figure's own anchors, the wrong ones put right by hand |
| `without.py` | a hero's sheet without what it has drawn in a hand (Jonathan's paper cup), shown while that hand holds a piece |
| `build.py` | writes `themes/b_helpdesk/stylea/wear/pieces/*.png` and `stylea/wear.json`; `--check <folder>` writes check sheets |
| `preview.py` | the check sheets: a hero's frames with pieces on, composed as the game does |
| `check.py` | palette, sizes, alpha, every key its picture, every anchor known, sheet pieces still fit |

```sh
cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/wear/build.py
cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/stylea/wear/check.py
# all sixteen columns of a hero, four views, with these pieces on:
... build.py --check <folder> --wear hat,tie,ruler --hero vera
# a few frames large: row and column (capital: mirrored)
... build.py --check <folder> --wear keyboard --hero sysadmin --strip s0,S2,d8,u8,s10,d11
```

Then the Godot import (the new pictures' `.import` files are committed).

## How a piece is placed

`stylea/figures.json` gives each hero `anchors`: zone -> facing -> a point per column of the
sheet (`art/stylea/figures/anchors.py`). `stylea/wear.json` gives each piece its cell, the point
of the cell that lies on the anchor (`origin`), the facings in which it is behind the figure
(`behind`) or not drawn (`hide`). `game/stylea/wear.gd` puts the two together; mirrored, the
piece turns about the foot point with the figure. The fields are described at the top of
`wear.gd`.

Beyond the first design:

- **`at`: per column.** A weapon carried on the back is in the hands when the hero strikes. The
  keyboard has three rows of cells: carried, level in both hands (the windup over the head:
  column 10), swung forward (11, 12), each with its own anchor (the middle of the two hands).
- **`sheet`: the figure recoloured.** Shoes walk with the feet and a shirt bends with the arms:
  one picture on an anchor cannot do that. Sneakers, skates, slippers, castors, the loud shirt
  and the pyjama top are the hero's own pixels in other colours, one picture per hero laid out
  as the hero's sheet. **They are made from the sheet: run `build.py` again when a hero's sheet
  changes** (`check.py` fails when a sheet piece has pixels beside its figure).
- **`baked`.** Mike's sheet has his headset drawn in: the headset piece is not drawn on him.
  Vera's strike frames draw her patch cable: the coil at her hip is hidden in columns 10-12.
- **`anchor: "foot"`**: the foot point itself (the hoverboard, the second shadow), the same in
  every frame; the `feet` anchor follows the walking feet.
- **`nudge`** per hero and facing (the side view of what hangs on the chest: the chests differ).
- Column 15 (the hero on the floor) shows nothing worn (`bare_columns`): a piece is not turned.
- The headset's zone is `ears`; the heroes have no such anchor, it sits on `eyes`.

After the third quality gate (29 Dec 2026):

- **`also`**: more rows of cells drawn with a piece, each with its own anchor and depth. What is
  carried on the back is behind the figure from the front; its strap over the chest (or two
  shoulder straps, a cape's collar) is an `also` row in front, so no piece shows only from behind.
- **Not mirrored in the front and back rows.** A mirrored front frame is the same pose with the
  arms swapped; a piece keeps its side of the screen there (the keyboard its shoulder, a mug its
  hand: the hands' anchors are swapped instead). From the side a piece turns with the figure.
- (The side walk's hands were smoothed here to their mean swing. Phase 1c took that out: see
  below, `hands.py`.)
- **Held pieces** are 9 to 12 pixels, with two pixels of fingers (`3`, `4`) over the grip, drawn
  reaching right from the grip and mirrored where the hand is on the other side of the screen
  (`pieces_hands.held`); flat things have their own cell from the side.
- **Head pieces sit in the hair** (two to three rows under its top, a dark row under a brim).
- **Dark pieces** have a lighter rim on the top-left edge and one accent colour.

After the fourth gate (29 Dec 2026):

- **Back pieces from the side** reach 4 pixels in under the torso (they are drawn behind it), with
  a `nudge` for Hank and Mike whose backs lie further out, so no floor shows behind the back.
- **Jonathan's cup.** His sheet draws a coffee cup in his left hand (side and front rows). (Phase
  1b laid the held piece over it by a `nudge`; a small piece did not cover it. Phase 1c: `without.py`.)
- **Mutations** sit 3 pixels further in, so their roots are under the body.
- The sheets have nineteen columns; `pieces_sheet.py` reads the count from `figures.json`.

After the fifth gate (phase 1c, 30 Dec 2026; worn items stood at 7.2 and 5):

- **The hands, frame by frame (`hands.py`, wear.json `hands`).** The figures' hand anchors are
  right in most frames; the smoothing of phase 1b replaced them all by a mean swing, so a held
  thing hung still while the arm moved, or beside the fist. Now every frame's own point is used
  and the wrong ones are given by hand, read off the sheet on a 5 px grid: Jonathan's cup hand,
  Hank's two-handed blow, Vera's passing frames. `check.py` fails when a point no longer lies on
  its frame. **When a hero's sheet changes: run `build.py`, then `check.py`, and look at the
  held pieces again** (`build.py --check <folder> --wear mug,stapler --hero <id>`).
- **Held things lie ON the fist from the front and from behind** (`lib.regrip`, `held(front=)`):
  the drawing's middle on the hand's point, the fingers over its middle. From the side it still
  reaches forward from the grip.
- **Jonathan without his cup (`without.py`, wear.json `without`).** While his left hand holds a
  piece the game shows his sheet with the cup painted out and a closed fist in its place
  (`wear/pieces/hotdesker-without-left_hand.png`, made from his sheet by the build). No cup-less
  drawing exists in the figures' sources.
- **One piece per part of the body (`slot`, `rank`).** The game's `WearZones` shows one piece
  per zone; pieces of different zones met on the same chest or back. In the view, of everything
  in one slot only the lowest rank is drawn in a frame:
  - `chest`: what hangs from the neck (1) hides the pod bandolier (2), which hides the strap or
    collar of what is on the back (3), which hides the coffee stain (4).
  - `back`: the back zone's own piece (1) hides the carried Five-Kilo Keyboard (2), which hides
    a mutation's wings (3), which hide the tentacle (4), which hides the crystals (5). A piece
    that lost its slot shows no strap either.
  - hands: `WearZones` already gives one piece per hand. While the keyboard is in both hands
    (`at` ... `hands`), what the right hand held is not drawn, and the back is free.
  A shirt, shoes, a hat, glasses, a mask, gills, eye-stalks, the halo, the third eye, the second
  shadow and the motes are never hidden by the cap.
- **`at` for every column of the blow.** The sheets have twenty-five columns; the keyboard is in
  the hands in 16, 10, 17, 23, 24 (over the head) and 11, 19, 20, 12 (the blow).
- **Dark glasses**: from the side one lens on the eye line, its front frame on the eyes' anchor
  (behind the nose), an arm to the ear. Mike's side face shows both eyes: his own drawing
  (`rows_for`: `shades-eerstelijns.png`, the same cells). Hank wears glasses: his own lenses go
  dark in every frame (`sheet_of` / `sheet_for`: `shades-sysadmin.png`, his sheet recoloured).
- **Hank's dust mask** sits under his glasses from the front (his mouth anchor lies right under
  them) and on nose and mouth from the side (his side anchors lie four to six rows low).
- **Mutations**: wings a third larger in a clear violet, from the side one folded wing rooted at
  the shoulder blade; gills at the jaw; crystals out of the shoulders; eye-stalks out of a
  shoulder; every root two pixels or more under the body.
- **Keyboards on the back, from the side**: seen three-quarters, the top face with its caps in
  rows, the case's edge, the top's corner (`pieces_start.side_board`).
- **The hitbox** (`game/hitbox_view.gd`, `ARing`): in style A nothing is drawn at rest. The mark
  is the hitbox itself: a white 3 x 3 core in an ink line and a one-pixel line in the palette's
  player-shot cyan round it, 7 pixels across (orange vanished on Mike's vest and Vera's jacket).
  It shows only while an enemy SHOT is a threat (within 72 units, coming closer, on a path that
  passes within 24 units of the hitbox; or within 12 units): not for an enemy's body, not during
  the blink after a hit. It comes and goes in two ticks and holds six ticks after the last
  threat. It is drawn in a node of its own right under the HUD (never over HUD text), and what
  the hero holds in a hand is drawn over it (`StyleWear.held_now`). A first pass of this phase
  drew a 13-pixel orange ring whenever a shot was within 72 units or the hero blinked: it was on
  through whole fights and read as a target on the chest.

## Rules (docs/reference/style-a.md)

Palette colours only (`lib.LEGEND` refuses others), alpha 0 or 255, cells in multiples of 4, an
ink outline (not on what is in the cloth or on the floor: a stain, the second shadow, sparks),
three flat steps lit from the top left. Drawn new: no pixel of the game's old strips is used;
they are the design that is followed (what the piece is, its colour).

## Why `wear/pieces/` and not `wear/`

A picture at `stylea/<path>` replaces the game's own picture of that path when the look is on.
The game's worn strips are `wear/<key>.png` (ten frames, one facing), and a Senior form still
wears them in the look. A style A piece at `stylea/wear/<key>.png` would be handed to that
strip's sprite (seen on 29 Dec: the old hat sprite showed a cell of the new picture at the
Senior's feet). So the pieces live one folder down, where no path of the game points.
