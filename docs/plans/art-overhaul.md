# Art overhaul: why it looks rough, and three ways out

28 Dec 2026. Mark (mail, 27 Dec, 22:45): "It shows potential, but art is still very, very rough.
Nowadays people pull insane great art games with three.js alone. Main characters still walk awkward,
enemy art is scattered between old and new."

This page is an assessment and a proposal. Nothing here is built except the three quick wins named
at the end. Mark picks the direction from the style frames.

## Why it looks rough

1. **Every sprite is drawn by code.** Since v0.12 the characters come out of Python scripts
   (`art/v017/build.py`, `players.py`: a part rig with two-bone limbs and colour-map heads). No
   image model and no hand drew them; `AGENTS.md` asked for that until style frames were approved.
   A rig of capsules gives correct, readable, stiff figures. It cannot give a drawn silhouette, a
   weight shift or a face that acts. That is the ceiling Mark is looking at.
2. **Five sprite generations are on screen together.** Of the 47 enemy types, 18 have a v0.17
   sheet (3/4 view, 46-48 px, seven poses). The other 29 are four-frame strips from v0.12-v0.15:
   other proportions, some in front view, flat fills. A style pass (saturation, a closed outline)
   was run over them; it does not change a proportion or a view. `art/` holds 50 folders of
   generations. `docs/plans/enemy-art-audit.md` (PR in flight) lists every type.
3. **The walks are procedural.** The heroes had four frames until 26 Dec and have six now
   (contact, down, passing). There is no up pose, the arms swing on a formula, and the worn items
   (397 strips) had to be remapped onto every frame, which is why the frame count stayed low.
4. **The grid is small and the phone makes it smaller.** 480 x 270 shows at 1.44x on a phone, not
   at a whole multiple. A 46 px figure has about 20 px of face. Detail does not survive, so the
   art leans on outlines and tints, and every room needs its own readability rescue (§25 of
   `lore-q3.md` is one).
5. **Rooms are baked pictures plus props from four kits.** Light is painted in. Nothing casts a
   shadow or reacts to a shot, except in the two boss halls where a shader does it.
6. **Polish went to rounds, not to a look.** Ten review rounds on v0.17 and five on quarter 3 each
   raised a score by fixing the reviewers' points. None of them could change the method.

What is good and should survive any direction: the readability rules (enemy shots by shape, one job
per hue), the dark floor, the humour in the props, the god drawn by a shader, the seeded Core,
which does not know how anything is drawn.

## Three directions

| | (a) Unified hi-fi pixel art | (b) Illustrated 2D, cut-out animation | (c) 2.5D / 3D |
|---|---|---|---|
| What it is | The same 480 x 270 grid; every character redrawn to one sheet standard (a strict 32-colour palette, one outline rule, 8-frame walks, 7 poses), rooms rebuilt from one tile kit with real light | Painted characters and rooms at 960 x 540 or higher; each character painted once as parts (head, torso, limbs) and animated with bones in Godot, so motion is smooth at any frame rate | 3D rooms and characters with a toon shader under a fixed camera; the Core stays 2D |
| Style frame | `docs/images/art-overhaul/frame-a-pixel-office.jpg` | `frame-b-office.jpg`, `frame-b-hero.jpg`, `frame-b-enemy.jpg` | none made |
| Fixes "walks awkward" | Partly: 8 drawn frames per walk, per character, per worn item | Yes, by construction: a walk is a bone animation shared by every character, worn items are attached parts | Yes: skeletal animation |
| Fixes "old and new mixed" | Yes, after all 47 types and 4 heroes are redrawn | Yes, after all are repainted; one method from then on | Yes, after all are modelled |
| Where image generation helps | Little. Models do not hold a pixel grid, a palette or a character across frames; every frame needs cleaning by code or hand | A lot. One painted figure per character is what the models are good at; the frames above came out in one try each | Little today: generated meshes need retopology, rigging and skinning we cannot review well |
| What is thrown away | Old strips; the rig stays as a fallback | Every sprite, room base and wear strip; the pixel fonts and HUD are redrawn larger | All of the 2D art and the view layer |
| What stays | Core, HUD, rooms' layout, shaders | Core, room layouts, text, audio, the god shader's idea | Core, text, audio |
| Readability on a phone | As now: tight | Better: four times the pixels, text at a real size | Good, if the camera and outlines are kept disciplined |
| Risk | Months of frame-by-frame work for a look that is still "small pixel game"; the wear system multiplies every frame | A cut-out puppet can look like paper if the rig is lazy; needs a part-cutting pipeline and one good rig; web build size goes up | No modeller or animator in the pipeline; web performance; a second engine layer to keep readable |
| Effort (agent weeks, with reviews) | 5-7 | 4-6 | 10-14, with a real chance of stopping half way |

## Recommendation: (b), illustrated 2D with cut-out animation

- **It attacks the cause.** The roughness comes from the method (figures assembled from capsules,
  frame by frame). A painted figure on a bone rig replaces the method, not one generation with a
  sixth.
- **It uses what we now have.** The image model paints a whole character in the look in one pass
  (the hero and the Customer frames). Cutting it into parts, rigging it once and reusing the walk,
  the hit and the wind-up across 47 types is engineering, which this pipeline is good at.
- **Walks and worn items stop being a per-frame cost.** One walk animation, attached parts.
- **It is the biggest visible step per week.** A player sees it in the first second.
- **(a) is the fallback** if Mark wants to stay in pixel art: the pixel frame shows what "unified"
  would look like. It costs about the same and ends at a lower ceiling.
- **(c) is not advised now.** The games Mark has in mind were made by people who model and animate.
  We would spend the first month learning to and the second finding out what we cannot review.

**How (b) would run, with stop points:**

| Step | What | Result Mark judges | Weeks |
|---|---|---|---|
| 1 | Style lock: palette, line weight, light rule, scale (a figure 96-110 px at 960 x 540), three final frames | SHIP / AGAIN on the frames | 0.5 |
| 2 | One vertical slice on floor 1: the hero rigged (idle, walk, strike, hit), De Klant and De Stagiair with their stages, one room kit with light, the HUD at the new size | A playable preview of one room next to the current one | 1.5 |
| 3 | The other three heroes and the 16 types of floors 1-4; worn items as attached parts | Floors 1-4 in one look | 1.5 |
| 4 | The remaining 29 types, the bosses, the room looks of floors 5-16 | The whole run | 1.5-2.5 |

The Core, the seeds and the balance do not change in any step: the view reads the same sim.

**Rules for generated art** (as `AGENTS.md` asks): our own designs, concepts only; no game, studio
or artist named in any prompt; every kept image with its model, prompt and date next to it; Mark's
word on the frames before production.

## Quick wins now, in the current look

These do not wait for the choice. Each is its own PR.

1. **An eight-frame hero walk** with contact, down, passing and up poses, on the existing rig.
2. **The old enemy strips brought to the current rules** where that can be done mechanically, and an
   ordered list of the types that need a redraw (`docs/plans/enemy-art-audit.md`).
3. **Quarter 3's art pass** (`lore-q3.md` §25, PR #149).

## The style frames

Made with agy's `generate_image` (Google's image model through the Antigravity CLI) on 28 Dec 2026,
one try each, not edited. They are concept frames for choosing a direction, not game assets; none
is used in the build. The prompts are in `docs/images/art-overhaul/PROVENANCE.md`.

| File | Shows |
|---|---|
| `frame-b-office.jpg` | (b): the helpdesk floor at night, the hero and three possessed colleagues. Drawn at an isometric angle; the game's rooms stay one rectangle seen from the front, as in the pixel frame |
| `frame-b-hero.jpg` | (b): the hero in five poses (idle, two walk keys, a strike, a flinch) |
| `frame-b-enemy.jpg` | (b): De Klant in four stages of corruption |
| `frame-a-pixel-office.jpg` | (a): the same room as unified hi-fi pixel art, for comparison |

## Mark decides

1. **Direction:** `B` (illustrated, recommended), `A` (stay pixel, unify) or `C` (3D).
   Default without an answer: the quick wins ship, step 1 of (b) is prepared (the style lock and
   three final frames), and nothing in the game's art method changes until his word.

## The two slices (28 Dec 2026)

Mark on the frames (mail, 28 Dec, 01:59): "A en B zijn geweldig. Kun je van beide 1 level maken en
previewen?" Both are built: one office room of the Core, playable, once in each look.

| | Style A | Style B |
|---|---|---|
| Open it | `godot --path . -- --style=a`; on the Web `?style=a` | `--style=b`; `?style=b` |
| Screen | the game's 480 x 270 grid, whole-number scaling | 960 x 540 and up: the canvas scales to the window, textures at twice that size |
| Figures | pixel sheets, 32 colours, a one-pixel outline, an eight-frame walk, idle, attack, hit, freed | painted parts on a `Skeleton2D` of `Bone2D`s, the same clips on an `AnimationPlayer`, blended |
| Room | one generated room brought to the grid and the palette; props the same way | one painted room; painted props |
| Light | a dim room, lamp pools, the violet door, screens and the hero lit; falls off in hard bands | the same lights, smooth |
| Shots and HUD | a hand-drawn keycap, the theme's own pixel tickets and hearts, the pixel font | painted keycaps, tickets and hearts, a glow under every shot, a soft plate and a smooth font |

**The same in both:** the room (the slice's own template in `themes/b_helpdesk/slice/slice.json`),
the seed, the hero with the five-kilo keyboard (it swings in reach and throws keycaps), De Klant,
De Stagiair and De Projectmanager with their own moves, the windups, the hearts, the doors that
open when the room is clear and lead to the room again. The Core runs the fight; the slice only
draws it (`game/slice/`), and a test holds both looks to the same simulation state. The game
itself does not change: without `--style` or `?style` nothing of the slice runs, floors and seeds
are untouched. A preview branch opens its look by itself with one line `style=a` (or `b`) in
`preview.cfg` (`docs/how-to/polish-previews.md`); `?style=game` there opens the game, `?fps=1`
shows the frame rate, `?light=0` plays without the lights (for a device that cannot afford them).

**How the art was made** (`art/slices/README.md`, `art/slices/PROVENANCE.md`): nine generated
sheets. A figure is generated once as a sheet of loose parts, cut by script, rigged by a table of
joints, and animated by one shared set of clips. Style A's sheets are those same poses drawn small
and snapped to the palette. So one design gives both looks, and a walk is written once.

**What a slice does not have:** one facing only (mirrored for left; no walking up or down the
screen as its own drawing), no worn items, no corruption stages, no boss, no title, menus, text
bubbles or pickups, three colleagues of 47, one room of some 30 looks. The painted room's side
doors are not where the Core's doors are (a chevron marks the way). In style B the floor is drawn
foreshortened (0.71 of its depth), which the game's rooms are not.

**What it would cost to finish** is in the table under "Three directions", revised in
"After the slices" below once both were reviewed.
