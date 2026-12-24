# Style preview A: crisp, more contrast

Preview only (see `../CONTRACT.md`). Nothing here is used by the game on `main`.

**Direction.** Today's grid and chibi figures, cleaned up: a dark, calm carpet with faint tile
seams instead of the washed-out checker and the big light cones; the room evenly lit (no
`light.png`, no `glow.png`); saturation of the characters up about 30 %; a 1 px ink outline
(`#14121c`) round every character, limb, held thing and prop; walls and furniture a little
greyer and cooler, so the colleagues and Mike are the brightest things in the room. Enemy shots
carry a magenta rim, Mike's ball a light cyan rim, and they differ by shape (round drop, arrow
slip). The three hearts differ by shape: plain red, amber with two plug pins and a bolt,
slate-violet and cracked.

## Provenance

- Model: claude-fable (Claude Code session), 2026-12-24. No image model, no prompt-to-image
  step, no reference images from outside this repository.
- Method: one deterministic script, `build.py` (Pillow + numpy; the only random draw is the
  carpet grain, fixed seed 17). Run:
  `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/style-previews/a/build.py`
  It writes every file in `preview/styles/a/` and `check.png` next to this file.
- Repository sprites used as a base (all our own art, `themes/b_helpdesk/`):
  - `characters/speler.png`, `characters/speler-idle.png`: Mike's idle and walk frames
    (polo shifted from teal to blue, saturation up); the two throw frames are pixel edits of
    walk frames (arm stubs removed, new arms drawn, the body sheared back / forward).
  - `characters/de-klant.png`, `de-klant-yell.png` (the open mouth only), `de-stagiair.png`,
    `de-projectmanager.png`: the **heads** only (frame 1 of each), with the eye glow
    strengthened, and variants made in the script (plain eyes for the freed colleague, shut
    eyes, open mouth). The Intern's cap is drawn new.
  - `room/base.png` (wall shell, desaturated; the floor is repainted), `room/door-locked.png`,
    `room/desk.png`, `room/plant.png`, `room/cooler.png`, `projectiles/stressball.png`.
- Drawn new in the script, from primitives: every body, arm, leg and shoe of the three
  colleagues (a small part rig: legs and arms with a two-bone bend, a torso that leans by
  shearing rows, the head on top, each part with its own ink outline), the coffee tray and
  cups, the clipboard, the ticket, the cap, the coffee splash, the ticket shot, the hearts and
  pickups, the side doorways. The heart shapes follow `art/plans-v17/mockups.py`.

## Visual pass (24 Dec 2026, after the first in-engine clip)

Same model, same script, same base sprites; no new sources. Changed after seeing it move at 1x:

- **The held wind-up frame (row 2, frame 2)** has a bigger pose and a 1 px bright yellow contour
  (`#ffe854`) outside the ink. The Customer drops low, leans far back and shakes a raised fist;
  the Intern rises on stretched legs with the chest blown up, elbows out and a tall plume of
  steam; the PM holds a large ticket high behind her head and points. Frame 1 is still the
  start of the motion, without the contour.
- **Possessed eyes (rows 0-5)**: the whole eye is a white-hot block with a teal ring on the face
  and a small flame at the outer corner; row 6 keeps plain white eyes with dark pupils and no
  glow at the ear.
- **The coffee splash**: a dark rim, a hot pink ring and a bright latte core, so it has
  luminance on the carpet.
- **Mike**: four pixels taller (two rows of polo, two of trouser), a lighter blue polo and his
  own light-blue 1 px contour (`#88ccf0`); the throw frames lean further (ball high behind,
  then the open hand at full reach).
- **The room**: a plum rug in the middle, cable covers from the two desks to the wall with a
  floor box and a socket, an air grille, a shelf of binders and a green lamp over the door.
  All flat decoration: `walk`, the doors and the props in `style.json` are unchanged.

## What each row shows (cell 44x64, feet on the bottom row, facing right)

| Sheet | idle | walk | wind-up (the tell) | strike | recover | hit | freed |
|---|---|---|---|---|---|---|---|
| Customer (dash) | looks at and taps his watch | a stomp, one foot lifted high | drops low and leans back, front heel dug in, a fist raised, mouth open, dust at the feet | the lunge, coat tails flying | bent over, arms hanging | thrown back, arms out, eyes shut | plain eyes, hand at his head, walking |
| Intern (ring) | bounces with the coffee tray | a scurry, the back foot kicked up | clutches the tray to the chest, stretched tall, chest blown up, cheeks out, a plume of steam | the tray flung up, cups and drops flying | bent over, the tray on the floor | thrown back, the cap off, tray tumbling | plain eyes, hand at the cap, empty tray under the arm |
| Project Manager (aimed shot) | lifts and checks her clipboard | a brisk step | a large ticket held high behind the head, the other hand pointing | the arm thrown forward, the ticket leaving | bent over, clipboard dangling | thrown back, clipboard in the air | plain eyes, hand at her temple, walking |

`player.png`: row 0 idle (breath, a blink), row 1 walk, row 2 throw (arm back with the ball,
arm forward with an open hand).

## Notes against the contract

- `cell` is 44x64, a little wider than "about 35x60 to 40x64", so the lunge, the pointing arm
  and the recoil fit without clipping. `heart` is 15x16 (the plug pins need the two rows on
  top); it fits the 18 px HUD band.
- No `light.png`, `glow.png` or `shadow.png`: A is evenly lit and uses the code's ellipse
  shadow (`shadow` in `style.json`).
- No text, letters or digits in any image (the clipboard and the ticket carry plain lines).
