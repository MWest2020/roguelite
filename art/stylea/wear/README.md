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
- A hand anchor that lies on a shoe (a frame where the build found no hand) is held at the hip
  by `wear.gd` (`HAND_LOW`); `check.py` lists those frames.

After the third quality gate (29 Dec 2026):

- **`also`**: more rows of cells drawn with a piece, each with its own anchor and depth. What is
  carried on the back is behind the figure from the front; its strap over the chest (or two
  shoulder straps, a cape's collar) is an `also` row in front, so no piece shows only from behind.
- **Not mirrored in the front and back rows.** A mirrored front frame is the same pose with the
  arms swapped; a piece keeps its side of the screen there (the keyboard its shoulder, a mug its
  hand: the hands' anchors are swapped instead). From the side a piece turns with the figure.
- **The side walk's hands are smoothed** in `wear.gd` (`_anchors_of`): each hand's path over the
  walk's columns is replaced by its mean and first harmonic. Read off the sheets, the side rows
  of Hank, Jonathan and Vera hop (the far hand is hidden half the time); Mike's are fine.
- **Held pieces** are 9 to 12 pixels, with two pixels of fingers (`3`, `4`) over the grip, drawn
  reaching right from the grip and mirrored where the hand is on the other side of the screen
  (`pieces_hands.held`); flat things have their own cell from the side.
- **Head pieces sit in the hair** (two to three rows under its top, a dark row under a brim).
- **Dark pieces** have a lighter rim on the top-left edge and one accent colour.

After the fourth gate (29 Dec 2026):

- **Back pieces from the side** reach 4 pixels in under the torso (they are drawn behind it), with
  a `nudge` for Hank and Mike whose backs lie further out, so no floor shows behind the back.
- **Jonathan's cup.** His sheet draws a coffee cup in his left hand (side and front rows). What
  his left hand carries is laid over the cup by a `nudge` (`pieces_hands.CUP`), so the two do not
  show side by side. A small piece does not cover all of it; a sheet without the cup would.
- **Mutations** sit 3 pixels further in, so their roots are under the body.
- The sheets have nineteen columns; `pieces_sheet.py` reads the count from `figures.json`.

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
