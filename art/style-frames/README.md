# Style frames, Theme B (De Helpdesk)

Three art directions for Theme B, for Mark to choose from (A, B, C or a mix). **Nothing here is a
production asset**: production starts only after his choice (`docs/explanation/agy-and-factory.md`
§3). The rules every direction must meet are in `docs/explanation/style-guide-b.md`.

- `contact-sheet.png`: the three directions side by side (columns A, B, C; rows: gameplay mock,
  enemies, items, takeover per floor depth, death screen).
- `a/`, `b/`, `c/`: the individual frames at 1376 px wide, plus `checks-gameplay.jpg` (greyscale,
  deuteranopia and protanopia simulations). `b/stress-test.jpg` is an extra frame with about 100
  enemy shots and an overpowered player.
- `raw/`: the images as the image model returned them; `provenance.yml`: tool, prompt and date
  per image (14 generations, one rejected).
- `compose.py`: the script that turns `raw/` into the frames. All text (HUD, labels, dialogs) is
  set by this script, never by the image model, so the Dutch is exact.

## What each direction shows

| | A: crisp pixel art | B: hand-painted 2D, bold outlines | C: flat vector + CRT/glitch |
|---|---|---|---|
| Look | the most "game-like" at a glance, warm nostalgia; dithered light pools | the richest characters and the strongest silhouettes; the cosmic stage (floor 5) reads best | clean and modern; the CRT layer gives the cosmic-office dread for free |
| Readability (gameplay) | player clear; **enemy shots weak in greyscale** (hollow magenta shapes on a mid-grey floor) | best: filled shots with white cores and dark outlines hold up in greyscale and both colour-blind simulations, also with ~100 shots | player clear; enemy shots are thin outlines and weaken in greyscale; the glitch slices must be kept off the bullet layer |
| Consistency from the image model | good, but the model's "pixel art" is not on a real grid; every sprite needs a snap and cleanup pass | most consistent across the four sheets | consistent shapes; the look depends on a post-effect shader |
| Production risk | animation frame by frame; grid cleanup per sprite | lowest; scales cleanly to 1080p | the shader must be switchable (spec §11), and without it C is the plainest of the three |

## Recommendation

**B**, with two things borrowed: C's glitch and scanline layer as the *Sanity* effect only (a
shader that grows as Sanity drops and can be switched off), and A's lesson that enemy shots need a
filled bright core, not a hollow outline. Mark decides.

## Known flaws in these frames

- They are mocks, not engine screenshots: perspective is a three-quarter view, the counts are
  placeholders, and the mock invoice shows `€ 0,00` while enemies are alive.
- Generated details are imperfect: in the B stress test a ceiling light sits on the floor; the
  A frames were snapped to a grid afterwards, so some edges are soft.
- The enemy shot shapes in the frames come from the image model and do not yet follow the
  shape-per-family table of the style guide.
