# Provenance of style A's familiars (the strips of 28 Dec 2026, replaced)

**Not in the game any more.** The third gate asked for familiars of at most two thirds of a head
with a shadow; they are drawn small in code since (`fx.py` `familiars`, `PROVENANCE.md`).
Running `familiars.py` would write these larger strips over them: do not. Kept as a record.

The four strips under `themes/b_helpdesk/stylea/characters/` that replace the game's familiar
strips by path: `fan.png`, `duck.png`, `snorkast.png`, `snort.png`. 28 Dec 2026.
`familiars.py` builds all four again and checks them (size, four frames, alpha 0 or 255, palette
colours only). The game's own strip of the same path is the design that is followed (what the
thing is, its colours, its pose); no pixel of it is used and none is an enlargement.

Each strip is four frames of the game's layout at 4/3 the pixels, drawn bottom-centred by
`game/main.gd`. One base frame per familiar; the other frames are derived from it by code
(whole-pixel shifts, a small part drawn again), so the body is the same pixel in every frame.
A flat two-pixel shadow (`#0E1B23`) on the last two rows is the same in all four frames.

## Generated (3 pictures in `src/`)

- **Model:** agy `generate_image` (Google's image model through the Antigravity CLI, Mark's Ultra
  login), called by `gen.sh familiar-<name>`. **Date:** 28 Dec 2026.
- **Reference:** `docs/images/art-overhaul/frame-a-pixel-office.jpg` (our own style frame A), the
  only reference of every picture (`refs.json`, keys `familiar-duck`, `familiar-snorkast`,
  `familiar-snort`).
- **Prompts:** `prompts/familiar-<name>.txt`, the wording behind the kept picture. One object on
  flat magenta. None names a game, a studio or an artist; none asks for text.
- **Edits on `src/`:** none (as delivered). Everything after is `familiars.py`.

| Picture | Frame | Source | Tries | What the code does |
|---|---|---|---|---|
| `characters/snorkast.png` | 4 x 44x40 | `src/familiar-snorkast.jpg` | 2: the first was a fine cabinet but 59 x 53 of its own pixels (more than a fifth too large); made again asking for a smaller one, kept | Read on its grid (pitch 5.25: 64 x 44 with its cable). The cable is cut off; the case (50 x 44) is brought to 39 x 37 by dropping whole rows and columns (22 % of its columns, a little over the fifth the style lock names; it was judged by eye and kept), palette, ink outline. Per material one ramp (case 4 steps, moustache 4, panel 4), lone pixels removed; the side face made flat with three vent slots painted in place of the model's scatter of dots; a short cable painted at the back. Frames 1 and 3: the whole cabinet one pixel up but for the foot it stands on (left, then right), whose leg is one row longer. |
| `characters/snort.png` | 4 x 24x36 | `src/familiar-snort.jpg` | 1 | Read on its grid (24 x 40), brought to 22 x 33, palette, ink outline. The box to a front of two steps and a flat darker side; antennas and stand to their own ramps. Painted again by code: the face (slanted brows, eyes with a glint, a flat mouth: the model's was a smudge at this size) and the two lights (two pixels each). Frames 1 and 2: the box one pixel up, the neck one row longer. Frames 2 and 3: the red light dim, the blue one bright. |
| `characters/duck.png` | 4 x 24x24 | `src/familiar-duck.jpg` | 2: the first call failed on the service's capacity | Read on its grid (24 x 24), brought to 22 x 21, palette, ink outline. The body to three steps of yellow (the wing's orange line becomes the shade step), the bill flat orange with a darker underside, the eye ink, lone pixels removed. Frames 1 and 3: one pixel up. Frames 1 and 2: the tail's tip (a 5 x 4 patch) drawn again flicked up. |

## Drawn in code (1 picture)

| Picture | Frame | How |
|---|---|---|
| `characters/fan.png` | 4 x 28x32 | No model in the kept picture and no pixel of the game's sprite: the cage (a steel ring lit from the top left round a dark well), the cross of wires, the hub with its face and the two-toed foot are drawn once from shapes and a small pixel map; the three blades are drawn in four positions, 30 degrees on per frame, so the loop closes after four frames and only the blades differ between frames. A generated fan was tried once (same model, date and reference): its cage was drawn twice as coarse as its face and blades, so it could not be read on one grid; it is not in the repository. |
