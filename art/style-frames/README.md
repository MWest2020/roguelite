# Style frames, Theme B (De Helpdesk)

Three art directions for Theme B, for Mark to choose from (A, B, C or a mix). **Decided on 3
December 2026: A, crisp pixel art** (Mark's mail: "A, 100%"), with themed objects as the player's
projectiles. This folder is kept as history; the rules are in `docs/explanation/style-guide-b.md`,
the production references in `art/model-sheets/` and `art/projectiles/`. **Nothing here is a
production asset.**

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
| Readability (gameplay) | player clear; **enemy shots weak in greyscale** (hollow magenta shapes on a mid-grey floor) | best: filled shots with white cores and dark outlines hold up in greyscale and both colour-blind simulations, also with ~100 shots | player clear; enemy shots are hollow outlines with a dark edge: they hold up in greyscale, but lighter than B's; the glitch and colour split must stay off the bullet layer |
| Consistency from the image model | the style holds, but the model's "pixel art" is not on a real grid; every sprite needs a snap and cleanup pass | the style holds best across the sheets | the style holds; the look depends on a post-effect shader |
| Production risk | animation frame by frame; grid cleanup per sprite | lowest; scales cleanly to 1080p | the shader must be switchable (spec §11), and without it C is the plainest of the three |

## Recommendation

(Overtaken by Mark's choice of A.) **B**, with two things borrowed: C's glitch and scanline layer as the *Sanity* effect only (a
shader that grows as Sanity drops and can be switched off), and A's lesson that enemy shots need a
filled bright core, not a hollow outline. Mark decides.

## Known flaws in these frames

- **Characters are not yet the same person on every sheet.** In every direction the lineup, the
  gameplay mock and the depth sheet were generated separately: De Scrum Master is a round man in
  a hoodie in the lineup but slimmer and in a shirt in the gameplay mocks, De Stagiair changes
  gender between sheets, De Klant on the depth sheet is a different man. Production fixes this
  with reference images (one approved model sheet per character). The frames judge the *style*,
  not the character designs.
- The lineups anchor De Scrum Master on being round; the style guide now anchors on pose and
  prop instead (no body-type jokes), so that design changes in production.
- **The frames break some hard rules of the style guide** (§3): the enemy shots do not follow the
  shape-per-family table (rule 2, they come from the image model); A's and C's shots are hollow
  (rule 4); in C the colour split covers the bullets, and the raw C image has glitch slices from
  the image model across the play field (rule 5). In the engine the CRT/glitch pass runs on the
  world layer only; the mock keeps only the HUD and the player clean.
- The stress test shows about 100 enemy shots, not the 200 of the quality bar, and no shot
  crosses the player's fan of fire or comes close to the player. The real test is an engine
  screenshot in M2.
- One generated detail had to be retouched: letters on De Projectmanager's sleeve in the B
  lineup (`compose.py`, `RETOUCH`).

- They are mocks, not engine screenshots: perspective is a three-quarter view, the counts are
  placeholders, and the mock invoice shows `€ 0,00` while enemies are alive.
- Generated details are imperfect: in the B stress test a ceiling light sits on the floor; the
  A frames were snapped to a grid afterwards, so some edges are soft.
- The enemy shot shapes in the frames come from the image model and do not yet follow the
  shape-per-family table of the style guide.
