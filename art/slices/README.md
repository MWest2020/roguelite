# art/slices: the art of the two style slices

Mark (mail, 28 Dec 2026, on the first slices): "Eerder gaf je twee stijlen. Nu zie ik er 1. En was
nog een cartooneske stijl." The first slices drew both looks from one puppet rig, so they were one
look twice. This folder is the second pipeline: each look is made after its own style frame
(`docs/images/art-overhaul/`), with nothing shared but the Core's fight
(`game/slice/`, `docs/plans/art-overhaul.md` §"The slices again").

| File | What |
|---|---|
| `prompts/*.txt` | one prompt per generated picture |
| `refs.json` | the reference pictures each one was generated with |
| `ref/*.jpg` | crops of the style frames used as references |
| `gen.sh <name>` | asks agy's `generate_image` for `prompts/<name>.txt` with its references, saves `src/<name>.jpg` |
| `src/*.jpg` | the pictures as the model delivered them, not edited |
| `palette-a.json` | style A's palette (written by the build) |
| `build.py` | cuts the sheets, builds both rooms, writes `themes/b_helpdesk/slice/a/` and `b/` |
| `PROVENANCE.md` | model, date, prompt and references per picture |

```sh
art/slices/gen.sh b-hero-walk-f       # one picture again (needs agy, Mark's Ultra login)
cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/slices/build.py --check
godot --headless --path <repo> --import
```

`--check` writes contact sheets and the rooms with their walkable floor to
`themes/b_helpdesk/slice/check/` (not in git, not in the build).

## The rooms: the frames themselves

Each room is its style frame with the figures and the tickets taken out (the image model, with the
frame as its reference: `room-a`, `room-b`). So the furniture, the light and the camera are the
frame's.

- **Where one can walk** is a polygon drawn on the picture (`A_WALK`, `B_WALK` in `build.py`). The
  build lays the Core's room over the picture (`*_ORIGIN`, `*_U`, `*_V`: where the room's corner
  is and what one world unit right and down is there), marks every 16-unit cell whose centre is
  not on the polygon and joins those into the template's obstacles. The template is `fixed`: the
  Core does not mirror it or add desks.
- **Style A** looks at the room from the front. The picture is brought to a 640 x 360 grid (its
  own pixels are about two wide at 1344), then to the palette with an ordered 4 x 4 dither so the
  glows stay soft.
- **Style B** keeps the picture as painted, at its isometric angle: a world unit right goes down
  and to the right on the screen, a unit down goes down and to the left. The cubicles between the
  floor and the camera are drawn again over the figures (`B_FRONT`, a mask), and feet may go 30
  pixels behind them. A small blurred copy of the room (`light.png`) says what the painted light
  does to a figure that stands in it.

## The figures

- **Style A:** one sheet per figure: three rows (side, front, back) of seven sprites (idle, four
  walk frames, windup, strike). The model draws its pixels three picture pixels wide; the build
  finds that grid and reads one colour per cell, so a sprite is the model's own pixel art (60
  pixels tall), not a reduced painting. Then the palette, and a dark outline where the sheet has
  a light edge. Left is right mirrored.
- **Style B:** four sheets per figure: a six-frame walk and six action frames (idle, windup, two
  of the strike, hit, freed; the hero: idle, windup, two of the swing, one not used, hit), seen
  from the front and from the back. The build keys the green out, brings a sheet to one scale,
  and stands every frame on one foot point. What glows cyan (the eyes) is written as a second
  sheet and drawn over the room's dark. Left is right mirrored.

The palette is 56 colours found on the room and 40 on the figures.

## What is done by hand

- The walk polygons, the overlay polygons and the rooms' corners, measured on the pictures.
- `B_CUTS`: two lines that part the hero's action frames where they touch.
- The clip tables (`A_CLIPS`, `B_CLIPS`): which frame is which pose; the hero's windup seen from
  the back is another frame than from the front.

Kept from the first slices: style B's painted shots and hearts (`b/fx`, from `src/fx-b.jpg`) and
style A's keycap (`a/fx/key.png`, snapped to the new palette).
