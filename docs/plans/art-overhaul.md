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

> Superseded the same day by "The slices again" at the end of this page: Mark saw one look twice.
> This section and "After the slices" describe the first attempt (PR #155) and its costs.

Mark on the frames (mail, 28 Dec, 01:59): "A en B zijn geweldig. Kun je van beide 1 level maken en
previewen?" Both are built: one office room of the Core, playable, once in each look.

| | Style A | Style B |
|---|---|---|
| Open it | `godot --path . -- --style=a`; on the Web `?style=a` | `--style=b`; `?style=b` |
| Screen | the game's 480 x 270 grid, whole-number scaling | 960 x 540 and up: the canvas scales to the window, textures at twice that size |
| Figures | pixel sheets, 32 colours, a one-pixel outline, an eight-frame walk, idle, attack, hit, freed | painted parts on a `Skeleton2D` of `Bone2D`s, the same clips on an `AnimationPlayer`, blended |
| Room | one generated room brought to the grid and the palette; props the same way | one painted room; painted props |
| Light | one light picture multiplied over the room (`game/slice/slice_light.gd`): lamps, the violet door, screens, the hero, every shot; falls off in hard bands | the same, smooth |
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

## After the slices: scores, frame rate, cost (28 Dec 2026)

Previews: `https://preview-slice-a.roguelite-playtest.pages.dev/` and
`https://preview-slice-b.roguelite-playtest.pages.dev/` (noindex; each also takes `?style=a|b|game`).

### Scores

Stills, frame strips, the sheets and the clip were given to four reviewers; none played it.

| Reviewer | Style A | Style B | Says |
|---|---|---|---|
| Opus (one independent review per slice) | 6.1 | 6.1 | room 7-7.5, light 6.5-7, figures 5.5-6.5, animation 4.5; better than the current game by 1-1.5 |
| agy (Gemini) | 3.9 | 3.3 | room 5-6, everything else 2-4; "only the room's mood beats the current game" |

Neither look reaches Mark's 8. Where the reviewers agree:

1. **The motion is a puppet's.** Rigid torsos, scissoring legs, round caps at knees and elbows, a
   fall like a plank, one body language for all three colleagues. This is the rig and the clips,
   so it holds for both looks; in A the baked frames inherit it.
2. **Style A's figures are shrunken paintings.** Speckled shading and mushy faces: clusters nobody
   placed. The script shows.
3. **The hero is weakly staged**: thin, the keyboard reads as a vest, the swing has no arc or smear.
4. **The HUD is a placeholder** in both, and has less character than the game's receipt HUD.
5. **The room and the light are the gain.** Mood, depth and unity are clearly ahead of the game.
6. **The current game's big heads and chunky silhouettes read better** than either slice's figures.

Fixed after the reviews: style A's freed frames were cut off by their cell; the keycaps were as big
as heads and glowed over faces; the hit flash erased the pose; shadows were faint.

### Frame rate

The agent host has no GPU: the numbers are headless Chromium with software rendering, memory-capped
at 1.5 GB, on a host at load 7-15. They compare the three builds; they do not say what a phone does.

| Build | 1280 x 720 | 844 x 390 (touch) |
|---|---|---|
| The game (v017) | 5-6 fps | 13 fps |
| Style A | 5-11 fps | 10-16 fps |
| Style B | 6 fps | 11 fps |
| Style B with a `PointLight2D` per lamp (first version) | 1-2 fps | 5 fps |

So style B costs about what the game costs once the light is one multiplied picture; four engine
lights cost a factor of three to five. Touch works in both (two fingers, walk and strike). The Web
build grew by 2.8 MB for four figures, one room and eight props per look.

### What each look would cost to finish

What the slices taught:

- **The art is faster than estimated, the engine work slower.** A figure is one generated sheet,
  cut by script, and about twenty lines of joints tuned by eye. Nine sheets made everything here.
- **One pipeline serves both looks.** Style A's sheets are style B's rig drawn small. Choosing A
  does not avoid the rig; choosing B does not avoid the question whether the rig moves well.
- **Style A keeps the game's view; style B replaces it.** The game draws on 480 x 270 in some
  9 000 lines (`main.gd`, `object_layer`, `fx_view`, `hud`, the menus). A changes sprites under
  that code. B needs all of it again at another size, with new fonts, icons and item art, or the
  game is "old and new mixed" once more.
- **The Web build has a ceiling.** Cloudflare Pages takes files up to 25 MiB; the pack is 18 MB
  now. Style B for 50 figures and 30 rooms adds an estimated 25-35 MB: the pack must be split or
  the textures made smaller.
- **Neither look is at 8 by pipeline alone.** The reviewers ask for hand work the pipeline does not
  have: for A, hand-pixelled faces, hands and attack frames that a rebuild does not overwrite; for
  B, body-type rigs, signature moves, deforming joints.

| | Style A, the whole game | Style B, the whole game |
|---|---|---|
| Motion to the bar first (one hero, one colleague at 8: torso and head that move, an arc on the swing, a fall that is not a plank, a second facing) | 1 week, shared | 1 week, shared |
| Figures: 47 types, 4 heroes, bosses; corruption stages; non-human types on their own rigs | 2 weeks | 2 weeks |
| Per-type moves (the game has 7 poses and aimed sheets per type; the slice has one attack) | 1 week | 1 week |
| Worn items (397 strips today) as rig parts | 1 week, plus clean-up at this size | 1.5 weeks |
| Clean-up by hand of faces, hands, key frames | 1-2 weeks (the reviewers' largest cost) | 0.5 week |
| Rooms: a kit per look instead of one picture (30 looks, room shapes, big halls), light | 1 week | 1.5-2 weeks |
| View layer, HUD, menus, title, fonts, item icons and shot skins at the new size | 0.5 week (sheet layout only) | 3-4 weeks |
| Web size, phone performance, readability check again | 0.5 week | 1 week |
| **Total (agent weeks, with reviews)** | **8-9** (was 5-7) | **11-13** (was 4-6) |

Both went up. The first table counted the drawing; the slices showed the motion work both need and
the view work only B needs. B is no longer the cheaper one.

**Advice.** Do not start a conversion in either look yet. Spend the shared first week: one hero
and De Klant taken to 8 in motion, with one worn item and one corruption stage, shown in both
looks from the same rig. If the rig cannot reach 8, more content will not, and the fallback is the
current sprites in the new room and light, which every reviewer called the clear gain and which
costs about 2 weeks on its own.

### Mark decides

2. **After the slices:** `MOTION` (the shared week above, then choose A or B on the result),
   `ROOM` (keep the current figures; bring only the new room and light into the game), `A` or `B`
   (start that conversion now), or `STOP`.
   Default without an answer: nothing in the game's art changes; the slices stay behind `?style=`.

## The slices again: each look after its own frame (28 Dec 2026, PR #157)

Mark on the first slices (mail, 28 Dec, 13:17): "Eerder gaf je twee stijlen. Nu zie ik er 1. En was
nog een cartooneske stijl." He was right, and the cause was the method:

- style A's sprites were style B's painted parts drawn small, so A was no pixel art;
- both looks moved on one puppet rig, so both read as the same cartoon;
- neither room was the frame's room: both were a new, plainer picture seen from the front.

The second attempt shares nothing between the looks but the Core's fight.

| | Style A | Style B |
|---|---|---|
| Open it | `--style=a`; on the Web `?style=a` | `--style=b`; `?style=b` |
| Screen | a 640 x 360 pixel grid, whole-number scaling (2x at 1280 x 720, 1x at 844 x 390) | 960 x 540 and up, the canvas scales to the window |
| Room | frame A's own room (the figures taken out by the image model, the frame as reference), on the grid, 56 colours, ordered dither on the glows | frame B's own room as painted, at its isometric angle |
| The Core's room | laid over the picture from the front; the desks along the walls are its obstacles; the way on is the violet door or the corridor below | laid over the picture at the angle of the floor tiles (a unit right goes down-right on the screen); the cubicles are its obstacles; the way on is the violet door |
| Depth | figures stand in front of the furniture behind them | the cubicles between the floor and the camera are drawn over the figures; feet can go a little behind them |
| Figures | one generated pixel sheet each, read on the sheet's own pixel grid (60 px tall, 40 colours): side, front and back; idle, four walk frames, windup, strike | four generated sheets each, frame by frame: a six-frame walk and six action frames, from the front and from the back; the freed colleague is its own drawing |
| Motion on top | none: frames step, a hit is a white frame | the body breathes, leans into the walk, sinks before a strike and stretches in it, is knocked back by a hit; possessed eyes glow |
| Light | as painted | as painted; a figure takes the colour of the light it stands in (warm under a lamp, violet at the door) |

**The same in both:** the seed, the hero with the five-kilo keyboard, De Klant, De Stagiair and De
Projectmanager with their own moves and windups, the hearts, the badge with the build in a
preview. The game itself does not change. The pipeline and the provenance: `art/slices/README.md`,
`art/slices/PROVENANCE.md` (24 generated pictures, 23 in the build).

### Does each slice match its frame?

A still of each slice next to its frame, plus eight consecutive frames, went to two reviewers who
did not play it. Asked: does it match the frame (target 8), the art's quality, the motion.

| Reviewer | A matches frame A | A quality | A motion | B matches frame B | B quality | B motion | Two styles? |
|---|---|---|---|---|---|---|---|
| Opus (independent) | 8 | 7 | 5 | 8 | 7 | 6 | yes |
| agy (Gemini) | 5 | 5 | 3 | 6 | 5 | 4 | yes |

(The first slices: Opus 6.1 and 6.1 overall, agy 3.9 and 3.3.) Both say the rooms carry the match
and the looks are two styles now. Where they agree it falls short:

1. **Effects are not in the frames' hand.** The hero's keycaps are pale dots or squares; the
   frames show pink tickets with trails everywhere. Windup lines are one pixel wide. (After the
   review: tickets leave a pink streak, fewer sparks on the pixel grid.)
2. **Style A: the door and the glows.** On the palette the server racks in the door became one
   violet, and the beam falls in bands. The figures' outlines are heavier than the room's.
3. **Style A: little motion.** A colleague that stands is one frame; a walk is four.
4. **Style B: figures sit on the room, not in it.** Brighter and more saturated than the floor;
   the hero's keyboard is dark where the frame's is beige. (After the review: figures follow the
   painted light for 80 %, a freed colleague stays solid until it goes.)
5. **Style B: a fight in a small clearing piles up**, and a figure half behind a cubicle can look
   as if it stands on the wall.

### What a slice does not have

- Style A's figures are 60 px tall on a 360 grid (17 % of the height; the frame's are 14 %): the
  image model draws its pixels one size, and a smaller sprite would have to be redrawn.
- Style B's floor is the frame's clearing: about a third of the Core's room is walkable, so the
  fight is tighter than in the game.
- No worn items, corruption stages, bosses, pickups, menus; three colleagues of 47; one room each.
- Hits are judged on the Core's body (a circle at the feet); style B's figures are about twice as
  tall as that body on screen.
- Frame-by-frame figures flicker slightly between frames (a face, a hand), as generated frames do.

### What each look would cost to finish, now

What this attempt taught: **a room is one edited picture and an hour of measuring; a figure is one
(A) or four (B) generated sheets and no rig.** The image model holds a character across a sheet
and across sheets when it gets the first sheet as reference. That removes the rig work both
earlier estimates were built on; what remains is volume, hand checks and the game's own layers.

| | Style A, the whole game | Style B, the whole game |
|---|---|---|
| Figures: 47 types, 4 heroes, bosses (A: 1 sheet each; B: 4), checked and cut | 1 week | 2 weeks |
| Per-type moves and corruption stages (extra sheets per type) | 1 week | 1.5 weeks |
| Motion to the bar (A: idle frames, 6-8 frame walks, hand-fixed frames; B: even out faces and hands between frames, in-betweens for strikes) | 1.5 weeks | 1.5 weeks |
| Worn items (397 strips today): redrawn per facing | 1.5 weeks | 2 weeks (or dropped for a few visible items) |
| Rooms: 30 looks as pictures with walk polygons, big halls, doors on all sides | 1.5 weeks | 2.5 weeks (the angle makes every room shape its own picture) |
| Effects, shots, pickups in the look's own hand | 0.5 week | 1 week |
| View layer, HUD, menus, fonts, icons at the new size | 1 week (a 640 x 360 grid, not the game's 480 x 270) | 3-4 weeks (and controls and aiming at an angle) |
| Web size, phone performance, readability again | 0.5 week | 1 week |
| **Total (agent weeks, with reviews)** | **8-9** | **14-16** |

Style A stays at its earlier total, with the risk moved from "can a script draw pixel art" (no)
to "can 50 sheets be kept in one hand" (this slice says yes). Style B went up: the isometric
angle is the frame's charm and it touches every room, the controls and the Core's rectangular
rooms, which the first estimate did not count.

### Mark decides

3. **After the second slices:** `A` (start the pixel conversion), `B` (start the illustrated,
   isometric one), `B-FRONT` (B's painted figures in rooms seen from the front, as the game's are:
   about 10-11 weeks), `ROOM` (keep the current figures, bring only painted rooms and light into
   the game), or `STOP`.
   Default without an answer: nothing in the game's art changes; the slices stay behind `?style=`.

## The conversion to style A

Mark's answer (mail, 28 Dec 2026, 19:28; issue #158): "Stijl A. 100% it's fucking awesome. If we
can do the full game like that I will be happy. Beyond that, it will be mostly tweaking difficulty
etc. but with seeded games I can tell which runs were awesome. Good job on the art renewal. I
don't care how long it takes. Quality over quantity. Always."

So the whole game goes to style A, in phases, each ending with a preview. The lock that every
asset follows is `docs/reference/style-a.md`.

### How the game gets there without stopping

- **The look is a view of the same game.** `--look=a` (the Web: `?look=a`; a preview build:
  `look=a` in `preview.cfg`) draws the game on a 640 x 360 buffer. The Core, the seeds and the
  goldens are untouched: the same seed plays the same run with the look on or off
  (`tests/unit/test_style_a.gd`).
- **The layout stays.** The view code keeps its 480 x 270 layout units; in style A the canvas is
  laid 4/3 larger over the buffer (`GameView.set_style_a`). So the HUD, the menus, the camera of
  a big hall, the touch controls and every hard-won position keep working.
- **Art is converted by path.** A picture at `themes/b_helpdesk/stylea/<path>` replaces the
  game's `<path>`: the same layout with 4/3 as many pixels, drawn pixel for pixel on the buffer
  (`ThemePack.texture`). What the look does not have yet is drawn from the game's own art, 4/3
  larger: rougher, but the game stays playable on every floor all the way through.
- **Figures have their own sheets** (`stylea/figures.json`): three facings and sixteen frames,
  drawn by the phase the Core is in (`game/stylea/figures.gd`). A type without a sheet keeps the
  game's own drawing.
- **One palette, enforced on the screen.** The last pass sends every pixel to the 96-colour
  palette, so converted and unconverted art share one set of colours from the first day.
- `--look-report` (with `--screenshot`) lists what a run showed that the look did not have: the
  list of what is left, per floor.

### Phase 1: what floor 1 has now (28-29 Dec 2026)

| | In style A | How |
|---|---|---|
| Room | three office bases, the six doors and the front strip, nine pieces of wall furniture, five template pieces, the inner walls of closets and halls, the canteen's counter, eight notes | bases drawn by the build from frame A's tile, wall and skirting on the game's geometry; furniture cut from four generated sheets (`art/stylea/room/`) |
| Light | an open door's violet beam, a cool pool at every live computer and the terminal | `game/stylea/glow_view.gd`; the game's own fluorescent pools and vignette are off in the look |
| Figures | the four characters, De Klant, De Stagiair, De Postbode, De Manager, De Dame van HR, De Kater: side, front and back, an eight-frame walk, idle, windup, strike, hit, freed or down; the canteen host and two more NPCs | two generated sheets per figure in frame A's proportions (`art/stylea/figures/`); the build locks the head, draws the bob and the breath |
| Things | the three computers with their faces and hit stages, three terminals, vending machines (generated); hearts, pickups, chests, pedestal, the way up, the player's shot, floor 1's enemy shots, bursts and dust (drawn new in code) | `art/stylea/things/` |
| Title | the frame's office at night behind the name and the menu | generated furniture, the rest painted in code |
| Screen | 640 x 360, the palette pass, text at its own pixel size, the look and the build in a preview's corner | `game/view.gd`, `game/stylea/` |

**Made twice.** The first figures followed the game's old chibi sprites and the first "things" were
the game's sprites enlarged; both were thrown out after the first look (the second on the quality
gate's word) and made again after frame A.

**Not in style A yet on floor 1** (the game's own art, drawn 4/3 larger): worn items on the
character (397 strips) and the Senior forms; the 112 item icons and 17 status icons; the HUD's
panels (the old ones, on the new grid: a one-unit line is one or two pixels); the player's
weapon-specific shots and the familiars; wall cables and cracks of the old room base are gone but
chairs and partitions of the frame are not in the kit; a boss's extra moves share one windup and
strike; no corruption stages (floor 1 has none).

### The quality gate on phase 1

Stills, eight consecutive frames, the sheets and the title next to frame A, to two reviewers who
did not make them. Target 8; a goal, not a blocker.

| Round | Reviewer | Rooms | Figures | Props, shots, effects | Motion | Overall |
|---|---|---|---|---|---|---|
| 1 (first figures, the old light) | Opus | 6.5 | 7.5 | 6.0 | 6.0 | 6.6 |
| 1 | agy | 5 | 4 | 4 | 4 | 4 |
| 2 (figures made again, the first glow light, shots and title redone) | Opus | 5.5 | 7.5 | 6.0 | 5.5 (from the sheets only) | 6.2 |
| 2 | agy | 5 | 7 | 5 | 4 | 5 |

The slices scored 8 and 5 on "matches the frame" with one room and four figures; a whole floor
with its HUD, its generated layouts and thirty moving parts is a harder exam, and it does not
pass yet. **Under the goal of 8 on every line**; by Mark's rule it ships behind the flag with its
scores. Both reviewers put it about 2 to 2.5 points above the game before the conversion.

What round 2 named, and its state:

- **Light** (both reviewers' first point: hard discs under the computers, a door beam in
  rectangles, a flat floor). Redone after the round: a light is now one palette colour thinned
  out by the ordered pattern, so the tiles show through (the beam, the pools); not reviewed
  again. Still missing: the frame's amber and cyan halos on the wall behind a screen, darker
  corners.
- **A closet's walls read as floor** (the same tile grid). Now near-black navy with a teal edge.
- **Motion** (5.5 and 4): the side walks have too few passing poses (the hero's columns 0-2 and
  5-7 are all wide strides), front and back walks move the feet only, the front strike is the
  side pose, the Manager's folder still comes and goes in the back row. This is the generated
  sheets' limit; it needs drawn in-betweens and hand-fixed frames, the 1.5 weeks of "motion to
  the bar" below. Open.
- **Shots and bursts** are cleaner but not the frame's: its tickets have long broken trails
  (an effects-layer trail, not a sprite), its bursts are pixel puffs. Open.
- The orange hitbox square over a boss, the boss bar over the wall furniture: the game's own
  HUD, not converted yet.

What round 1 named and what was done: no light from what glows (the glow view, and after round 2 again); chibi figures
(all ten made again in the frame's proportions, the hero in the frame's orange); walks highest
on the wide stride, idles caught mid-step, a folder changing hands (the bob follows the legs, the
idle is a standing pose, the folder is gone); shots as flat stickers and round soft bursts
(redrawn with a core, a rim and a short streak; bursts as shards); a title with a blotched door
and speckled tiles (repainted in clean steps).

### The preview and its frame rate

https://preview-stylea.roguelite-playtest.pages.dev/ (branch `preview/stylea`, `preview.cfg`:
`start_floor=1`, `look=a`): the game itself from the title, a normal floor-1 run in style A, the
seed and "Style A · build <commit>" in the corner. `?look=off` plays the same build in the game's
own look, `?seed=CODE` a chosen seed.

Checked in a fresh headless Chromium, memory-capped at 1.5 GB, at 844 x 390 (touch, the buffer at
1x) and 1280 x 720 (2x): the title, through the menus with the keyboard into a run, walking and
shooting for 25 seconds, no page errors. The host has no GPU (software rendering, load about 6),
so the numbers compare builds and say nothing about a phone:

| Build | 844 x 390 | 1280 x 720 |
|---|---|---|
| Style A (this preview) | 9-20 fps (mostly 13-20) | 7-12 fps |
| The same build with `?look=off` | 12-20 fps | not measured in a run (28 Dec, v017: 5-6 fps) |

The 640 x 360 buffer and the palette pass cost nothing that shows against the game's own look
here; the pass is one look-up per pixel.

### Phase 1b: floor 1 towards 8 before any other floor (29-30 Dec 2026)

After phase 1 the two reviewers gave 6.2 and 5. Mark's rule is quality first, so no other floor
was started: five pipelines worked on floor 1 alone (motion, light and rooms, effects, HUD and
icons, worn items), each answering a fresh independent review, round after round.

**What was built**

- **Motion.** Side walks on drawn legs with a constant stride, front and back walks composed
  from the standing frame, a wider ready stance as the idle, strikes towards and away from the
  viewer, in-betweens (the way out of a blow, a recover drawing, a stagger and a way back up in
  the hit), windups of three drawings, eight columns per boss move (`art/stylea/figures/`,
  sheets of 23 columns; 39 new generated drawings in the last pass alone). The engine plays
  them by the Core's phase (`game/stylea/figures.gd`, the `_a_*` functions in `game/main.gd`).
- **Light and rooms.** Light as a remap inside the palette, cached per room state; halos and
  pools at every lit screen, the door's beam, darker room edges, contact shadows; the wall in
  the frame's grey-green; chairs and partitions with the desks; closets and halls with real
  inner walls; the title built from the room kit (`game/stylea/glow_view.gd`,
  `art/stylea/room/`).
- **Effects.** Every shot drawn per direction with a core, a rim and a glow, trails by the
  engine, bursts and puffs as pixel masses, the game's vector effects on the pixel grid,
  21 weapon skins and four familiars (`game/stylea/shots.gd`, `game/stylea/fx.gd`,
  `art/stylea/things/fx.py`).
- **HUD and icons.** Every panel on whole pixels, one face, menus in a monitor bezel, banners
  in the lower third, heroes in the menus from their own sheets; 122 item icons and 17 status
  icons drawn new (`game/stylea/ui.gd`, `art/stylea/icons/`).
- **Worn items.** All 85 wear keys as one small picture per facing on the hero's anchors
  (`game/stylea/wear.gd`, `art/stylea/wear/`).

**The gate, round by round** (target 8; O = Opus, a = agy; agy scores about two points under
Opus on every line, every round)

| Round | Rooms, light | Shots, effects | HUD, menus | Icons | Worn items | Overall | Motion |
|---|---|---|---|---|---|---|---|
| 2 (end of phase 1) | O 5.5, a 5 | O 6.0, a 5 | not converted | not converted | none | O 6.2, a 5 | O 5.5, a 4 (sheets) |
| light only | O 5, a 4.5 | | | | | | |
| 3 | O 6.8, a 5 | O 6.7, a 5 | O 7.3, a 5 | O 8.0, a 7 | O 6.2, a 4 | O 6.9, a 5 | O 6, a 3 (in game) |
| 4 | O 7.4, a 6 | O 7.6, a 5 | O 7.4, a 5 | O 8.2, a 7 | O 7.1, a 4 | O 7.5, a 5 | O 6.5, a 3.5 |
| 5 | O 7.4, a 6 | O 7.8, a 6 | O 7.6, a 5 | O 8.1, a 7 | O 7.2, a 5 | O 7.6, a 6 | O 7.2, a 4 |
| motion again (a third pass of drawings) | | | | | | | O 7.0, a 4 |

Motion went 5.5, 6, 6.5, 7.2, 7.0 with Opus (the last two within a reviewer's own spread: the
fourth round saw the bosses at full size for the first time) and 4, 3, 3.5, 4, 4 with agy. The
drawing and stance of the figures against frame A: 8 with Opus in the last round.

**At 8:** the icons. **Under 8:** everything else, by 0.2 to 0.8 with Opus and by two to three
points with agy. Every round each reviewer is new and finds what the last one did not; the gain
per round has come down to a few tenths. The reviews are kept in full
(`~/.local/state/experiments/roguelite-stylea-phase1/1b-gate-*.md|txt`).

**What keeps each line under 8 now** (round 5)

- **Light:** the door's cone and the amber pools. Round 4 asked for a see-through, dithered
  beam; round 5 reads that dither as a mesh and asks for darker violet floor steps close to the
  teal. The palette has no colour between teal and violet or teal and amber (the light agent
  named them: about `#3B4664`, `#644E8E`, `#9659C0`, `#3D4A48`, `#5A5F52`, the wall's `#5B6B72`,
  a floor dark `#1B2E38`), so a soft tint is either a dot pattern or a wrong hue. **This needs a
  decision on the palette, not another round** (see below). Also: two glows that overlap leave
  a dotted ring, side doors are flat bars, the wall steps up behind the terminal.
- **Shots and effects:** the game's dashed rings read as debug circles; one beam skin is a flat
  white bar; a computer's burst reads as two stickers.
- **HUD:** the character, credits and challenges screens are not in the bezel yet; the receipt
  and minimap cover wall props; price tags and hints are faint.
- **Worn items:** the hitbox marker (a 3 x 3 orange dot drawn by the HUD over everything) reads
  as a pasted square on the hero; Hank's mask from the front; glasses in profile; mutations in
  profile; held items beside Hank's fist; too many pieces at once on one torso.
- **Motion:** the body mechanics are mostly at the bar (walks, hits, side strikes). What is
  not is continuity between drawings that were generated as separate pictures: a prop that
  vanishes or changes hands (the Manager's book, HR's folder, the Intern's cup), skin that
  changes colour between poses (HR's legs, the Manager's face, the Kater in his nap), back
  strikes without a way down, the Kater's nap without an in-between. This is hand work per
  frame now, not another generation.

**From the code review of phase 1b** (independent, Opus; fixed before the merge: a new run
cleared no figure state, so colleagues of a second run stood in their recover drawing; a boss's
phase roar showed the windup of its last attack; the hero's hit showed one drawing of three).
Known and open: Azathoth's floor warp does not show in style A (the lit room covers the node it
bends; quarter 3, not floor 1); the style A rings and sweeps are plotted pixel by pixel every
frame (`game/stylea/fx.gd`: to be cached as runs and measured on the Web); a boss's move does not
use its own recover drawing yet; trails may use more MultiMeshes than the game's shots; the test
covers one run to tick 600, not a second run, the moves, the worn pieces or the light table.

**One decision for Mark: the palette.** The lock says 96 colours. Seven more (the in-between
tones above) would let light tint the floor softly instead of by pattern, which is what both
reviewers keep asking for in different words. Default without an answer: the palette stays at
96 and the light stays as it is.

**Frame rate** (headless Chromium, software rendering, 1280 x 720, a quiet host, the same
build): the game's own look 18-30 fps; style A 11-19; style A without the palette pass 20-27.
The first light pass cost a factor four (4-6 fps); it is cached per room state now and costs
nothing that shows. What remains is the palette pass: about a quarter of the frame rate where
there is no GPU.
The pass with its look-up switched off (`?pass=copy`: it only reads the screen and writes it
back) costs the same as the whole pass (13-22 fps), so the cost is reading the screen back, not
the look-up. The way to take it out is to draw the game into its own 640 x 360 target and apply
the palette as that target is put on the window (one draw instead of a copy and a draw); that
touches the window's scaling and input and is not done yet. `?pass=0` and `?pass=copy` exist in
a Web preview only, to measure this.

### Phase 1c: floor 1, the next rounds (29 Dec 2026)

Still floor 1 alone. The palette went from 96 to 103 colours (issue #163, default yes): seven
in-between tones for the room's light, appended after the first 96, so light tints the floor
instead of a dot pattern. PR #164 holds the whole phase.

**What was built**

- **Light:** glows tint the floor in the new tones; a step's dithered seam is data per hue, a
  beam fades out and dissolves, pools begin at the furniture's foot, the amber wall halo is the
  plaster's own lighter grey, an open floor has one soft pool in its middle.
- **Effects:** danger zones, telegraphs, shields, the beam power and the floor bulge as drawn
  forms; every enemy ring and zone in the enemy pink ramp, the player's in cyan; a new enemy
  shot starts under the figures (a fan no longer covers the windup), but never under the hero.
- **HUD:** every menu screen a monitor in the title's office; no box over the hero (banners,
  prompts, panels, the level-up and the hint step under the band while he stands where they
  would be); speech bubbles at most 110 pixels, never over the hero or a colleague that acts;
  the seed off the play field in play; one face for codes; the down card as a card; statuses in
  the band; the aim stick in the corner, dithered while held.
- **Worn items and the hitbox:** the mark is the hitbox itself, only while a shot threatens,
  with an ink line, nothing drawn over it.
- **Motion:** a facing that holds (a windup locks it; a 12-pixel dead zone and at most one turn
  in 0.3 s otherwise: the Manager and the Hangover mirrored on every frame with the hero on
  them); the blink after a hit opaque (the outline turns pale, nothing is see-through); a freed
  colleague keeps its shadow and leaves through an ordered dither; the heroes throw while they
  walk (24 columns each, the arm of the windup, contact and way out on each walk frame's legs,
  `art/stylea/figures/throw.py`, op `graft`), with what the slam holds (Hank's keyboard, Vera's
  cable) in the throw too; Hank's blow a two-handed overhead slam; the Hangover's pounce a run
  of leaps (push-off, stretch, two reach drawings); the Customer's windup shakes; the Intern's
  dive has a stretch; the Mail Carrier's throw has a way out that holds.
- **Performance:** the palette pass is one draw of the window's finished picture (a second
  target on the rendering server), not a rectangle that reads the screen back.

**The gate** (target 8, a goal and not a blocker; O = Opus, a = agy; P = at play speed, F = frame by
frame; each round two fresh reviewers on in-game stills, clips and reels of one build)

| Round (build) | Rooms, light | Shots, effects | HUD, menus | Worn items, mark | Motion (cast) | Overall |
|---|---|---|---|---|---|---|
| 1 (f6df4072, the first 1c merge) | O 7.5/7, a 6.5/5.5 | O 7.5/6.5, a 6.5/6 | O 7/6.5, a 6/5.5 | O 7.5/6.5, a 4.5/3.5 | O 7/6, a 6/5 | O 7.5/6.5, a 6/5 |
| 2 (0b75e102, round 2 merged) | O 8/7, a 7/6.5 | O 8/7, a 6.5/6 | O 7.5/6.5, a 7/6.5 | O 8/7, a 5.5/4.5 | O 7/6, a 5.5/4.5 | O 7.5/6.5, a 6.5/5.5 |
| 3 (ac15c10d, the review fixes and round 3) | O 7.5/6.5, a 6.5/5.5 | O 7/6, a 6.5/5.5 | O 7.5/7, a 6.5/5.5 | O 7/6, a 5/4 | O 7/6.5, a 5.5/4.5 | O 7/6.5, a 6/5 |

Per figure (Opus P): Hank 6.5, 6.5, 7.5; the Hangover 7, 6, 7; Mike 7, 7, 7.5; the Manager 6,
6.5, 6.5; HR 8, 7.5, 6.5. The gains of round 3 on the figures it worked on (Hank, the Hangover,
Mike) are real; the lines it did not touch moved by a reviewer's own spread, both ways. **The gain
per round has flattened**: round 3 scored round 2's build no better overall, so phase 1c stops
here. Under 8 on every line except rooms and effects at play speed in round 2 (Opus).

**What keeps each line under 8 now** (round 3, both reviewers)

- **Shots:** an enemy's shot is born at its feet or chest and a fan's shots overlap for two or
  three frames; Mike's and Hank's shots have a yellow and a beige body with a cyan rim; HR's
  filled disc lies over her in the enemy pink; the familiar is dark on the dark floor.
- **Rooms:** the floor is flatter and darker than frame A's (no tile bevel); wall halos read as
  round smudges; the boss room has almost no light; a terminal desk stands over the wall top in
  halls.
- **HUD:** bubbles and the corner's dialogue plate still lie over a fight; the down card over a
  colleague; a floor banner still shows above the pause menu when it opens in the first seconds of a floor (not traced yet).
- **Worn items:** the ruler and the back keyboard by facing; the duck on yellow; the mark is drawn
  under enemy shots.
- **Motion:** bosses are a colleague's size and figures overlap each other; Vera's cable from
  the side is a rod; the Intern runs facing front while he goes sideways; the Kater's pounce has
  no crouch or landing; front walks are rare in the reels.

**Code review** (independent Opus, before the merge; `1c-code-review-2-opus.md` and `-3-`): no
HIGH. Fixed before the merge: a just-fired enemy shot drawn under the hero (rule 8), the hero
made to say a monitor's line, held pieces on Hank's face during a throw, the pounce in a
hit-stop, the dissolve's pixels, a fist cut off in a graft, boxes under the band on top of
each other, the blink paling inner pixels. Known and open: a tall text panel can still cover the
hero; the held aim stick draws its checker pixel by pixel; Azathoth's warp (quarter 3).

**Frame rate** (headless Chromium, software rendering, the same build and route; see below):
the preview at build 10ba7a9, `?seed=KANTRFGH`, through the menus into a run, then 25 s of walking
and shooting, frames counted per second (requestAnimationFrame), memory-capped at 1.5 GB, two runs each:

| Build | 844 x 390 | 1280 x 720 |
|---|---|---|
| Style A | median 42 (37-44) | median 27 (22-29) |
| The same build with `?look=off` | median 55 (49-57) | median 33-34 (30-36) |

Style A runs at about 76 % (844 x 390) and 80 % (1280 x 720) of the game's own look on this host, where
phase 1b measured about 60 %: the palette pass as one draw took out most of its cost. No page errors.

### Phase 1d: floor 1, concrete fixes (29 Dec 2026)

Not another art round: the points of the gate-3 reviews (`1c-gate3-opus.md`, `1c-gate3-agy.txt`)
that can be checked, each with a before and after still (`1d-*` in the experiment folder), no
scoring round.

| Point | What was wrong | What changed |
|---|---|---|
| Enemy shots | they appeared at the feet or the chest, a fan stacked into one chevron for 2-3 frames | a shot starts at the hand of the strike (figures.json `hand`, per row and per boss move; a ring and a wall keep the old rule, so a ring never lies over the boss) and joins its line within 0.2 s; a fan leaves the hand dealt, each shot a step out along its own line, never behind the true shot (`StyleShots.fan_levels`, `release_shift`); a test holds every floor-1 fan apart on its first three frames |
| Player shots | Mike's stress ball yellow, Hank's keyboard beige, a cyan rim only | every item shot in the cyan-white ramp, shape and details kept (`fx.py cyan_white`) |
| HR's disc | the slam's pink fill lay round her | a fill leaves every colleague standing on it bare (`StyleFx.disc` holes) |
| Familiar | the Second Shadow had the drop shadow's value | a bright violet rim |
| HUD | bubbles and the dialogue plate over the fight; the down card over a colleague; the floor banner above the pause menu; a tall panel over the hero | bubbles and the plate keep clear of every colleague, enemy shot and zone in a fight (not drawn, the plate's clock held, while nothing is clear); the down card takes a height clear of the hero and every colleague, freed ones too; the pause draws the HUD again at once (the banner was the HUD's last frame before the pause, seen in a screenshot; a test opens the pause with the HUD's clock still); a panel too tall for its places stands in a column beside the hero |
| Hitbox mark | said to be under enemy shots | it was over them already; the order is now set and held by a test |
| Bosses | a colleague's size (64-65 against 49) | 68 px, rows of legs and body doubled as the build's last step (`grow_figure`); the Core's bodies and hurtboxes unchanged; y-sorted with everyone as before |
| The Intern | ran facing the viewer while he went sideways: the image model drew his side walk front-on (and did again in a new try) | his side walk is the hunched profile of his held windup over the rig's legs (fixes `i-profile`) |
| Held stick | drawn as hundreds of one-pixel rectangles a frame | one picture, baked once, the same pixels (a test compares them) |

### Phase 2, floor 2: the open-plan office (29 Dec 2026)

Mark played floor 1 in style A (mail, 29 Dec 2026, 13:10): "Awesome. Mutaties en alles blijft? Werk
maar uit." Yes: style A stays a view; seeds, goldens and every mechanic are the game's. Floor 2 is
the first floor converted after floor 1, with every lesson of 1b-1d applied from the start, by six
pipelines side by side (figures in pairs, the room kits, the integrator's engine work).

**What was built** (PR #167)

| | In style A | How |
|---|---|---|
| Figures | the Project Manager, the Scrum Master, the Developer, the Programmer, the Printer (class "small", 40 px), the Ambitious Trainee (boss, 67-68 px; dash, networking and overtime ring as moves), the Recruiter (her summon) and the Lawyer (floor 3's, built in the same pass) | agy generate_image (walk, act, side, blow, hurt, fix pictures), the build, hand fixes as data; the Printer walks by rule (`waddle()`) so its face never flickers |
| Rooms | the kits of three departments (open plan, HR, Marketing): bases, bare bases and inner walls for closets and halls, front walls, wall decor from generated sheets, a sconce or ring light in every base, a light table per department | `art/stylea/room/`; `light.json` `looks` and `look_geo`, swapped by `glow_view.gd` with the floor's look |
| Shots | code, page, doom, toner, like, flash, KPI, objection, spore | `art/stylea/things/fx.py` |
| Engine (view only) | skins (corruption stage 1, a boss's phase) by rule; `mirror_du` (a one-hand prop is never mirrored from the front or behind); freed leave and summons arrive by flicker; a ring and a slam's ring under the figures until clear; shields thin and violet; a hurried colleague's ring violet; the white hit frame and the recoil rate-limited; a blocked figure stands instead of walking on the spot; a say box from another room ends in a fight; figure shadows on a department floor in its own flat dark | `game/stylea/figures.gd`, `game/main.gd`, `game/stylea/shots.gd`, `game/fx_view.gd`, `game/hud.gd` |

**The gate** (target: floor 1's level or better; O = Opus, a = agy, P/F as before; fresh reviewers each round)

| Round | Rooms, light | Shots, effects | Motion (cast) | Overall |
|---|---|---|---|---|
| 1 | O 6.5/6, a 6/5.5 | O 7/6, a 7/6 | O 6.5/6, a 7/6 | O 6.5/6, a 6.5/5.5 |
| 2 | O 6.5/6, a 6.5/6 | O 8/7.5, a 7.5/7.5 | O 7/7, a 6.5/5.5 | O 7/6.5, a 6.5/6 |
| 3 | O 7/6.5, a 6/5.5 | O 7/6.5, a 7.5/7 | O 7.5/7, a 7/6.5 | O 7/7, a 6.5/6 |
| 4 | O 7/6.5, a 6.5/6 | O 7.5/7, a 8/7.5 | O 7/7, a 7.5/7 | O 7/6.5, a 7.5/7 |

Floor 1 ended at Opus 7/6.5 overall (gate 3 of 1c); floor 2 is at that level, agy higher than it has
been on any floor. The gain flattened in round 4 (a fresh reviewer each round moves a line by half a
point either way), so floor 2 ships here. Reviews: `~/.local/state/experiments/roguelite-stylea-phase2/f2-r*/`.

**Left on floor 2** (round 4): the department's own floor furniture (desk islands; waits on images);
the Ambitious Trainee's flinch drawing turns her for a frame and her front head is a little wider
than her 3/4 one; long idle holds read as stopped frames (the breath is one pixel); a dealt KPI fan
thrown downwards from a low hand starts below her feet (the 1d rule keeps a shot never behind its
true place); the Programmers' narrow burst overlaps in flight (the game's own spread).

### Phase 2, floor 3: HR (29 Dec 2026)

**What was built**: the Moderator (a hammer at his side, the ban-hammer blow) and the Customer as a
boss (68 px; complaint fan, the manager she asks for, a stamp, the yell as moves; a camel coat with a
teal check, her handbag on one arm in every drawing); the Recruiter and the Lawyer came with floor 2.
HR's kit (with floor 2's PR) was reworked twice on the gate's word: the maroon carpet that ate every
light became a dark warm grey with pools in its own hue, a dark band in its own darker steps, a
sconce on the wall. Engine: a summoned colleague no longer shows its recoil while it arrives.

**The gate** (O = Opus, a = agy, P/F)

| Round | Rooms, light | Shots, effects | Motion (cast) | Overall |
|---|---|---|---|---|
| 1 | O 6.5/6, a 5.5/4.5 | O 6.5/6, a 7/6 | O 6.5/6.5, a 6/5 | O 6.5/6, a 5.5/4.5 |
| 2 | O 7/6.5, a 6.5/6 | O 7/7, a 7.5/6.5 | O 7.5/6.5, a 6.5/5.5 | O 7/6.5, a 6.5/5.5 |
| 3 | O 7/6.5, a 6.5/5.5 | O 6.5/7, a 7/6 | O 7/6.5, a 6.5/5.5 | O 7/6.5, a 6.5/5.5 |

Per figure, round 3 (Opus P / agy P): Recruiter 7.5 / 7.5, Lawyer 7.5 / 7, Moderator 7 / 7, the
Customer 7 / 5.5, the Manager (her summon, floor 1's) 6.5 / 7.5. At floor 1's level (Opus 7/6.5);
flat between rounds 2 and 3, so floor 3 ships here.

**Left on floor 3**: the tile bevel's plum on the warm floor and the side and front walls still in
floor 1's slate; the lighter middle of an open floor reads as a rounded field; the Moderator's hammer
jumps back to his hip after a blow and hangs at ankle height in the walk; the Manager's briefcase is
missing from his memo move (floor 1's figure); the summoned Manager's own fan buries him (the game's
spread); the Customer's way back up from a hit is a squatter drawing.

### Phase 2, floor 4: Marketing (29 Dec 2026)

**What was built**: the Influencer (a phone), the Engagement Farmer (a phone and the cards he
sows), the Ambassador (a branded sign on a stick, his shield), the Marketeer (a megaphone), the
Ring Light, the Notification and the Fungus (things, drawn in code by `things.py` when the image
quota ran out: a ring light on a tripod that walks on its legs, a hovering badge, the spawner with a
pulse), the Chief Purpose Officer (68 px with the tablet held overhead above that, `above`; five
moves; a grey phase by rule under half his hit points) and the Picket Line (a group: three people
built as parts and laid out under a banner drawn in code, `group.py`; four moves). Floor 4 is the
first floor of corruption stage 1: the colleagues' skin goes grey-beige by rule. The departments got
their own furniture by path (open plan's desk islands, HR's interview table and binder shelf,
Marketing's sofa, product display and mood board) and HR and Marketing a set piece in the back-wall
row. Engine: a raised shield on the floor layer in the dark pink; a slam ring's first flash in the
pink's light step; the idle plays its whole clip; a group's shadow as wide as its file.

**The gate** (O = Opus, a = agy, P/F)

| Round | Rooms, light | Shots, effects | Motion (cast) | Overall |
|---|---|---|---|---|
| 1 | O 7/6.5, a 7.5/6.5 | O 7/6.5, a 7.5/6.5 | O 6.5/6, a 6.5/5.5 | O 7/6.5, a 7/6 |
| 2 | O 7/6.5, a 7/6.5 | O 7/6.5, a 7/6.5 | O 6.5/6, a 6.5/6 | O 6.5/6.5, a 6.5/6 |
| 3 | O 7/6.5, a 7.5/7 | O 7/6.5, a 7/6.5 | O 6.5/6, a 6.5/6 | O 6.5/6, a 6.5/6 |

Per figure, round 3 (Opus P / agy P): Influencer 7 / 7, Engagement Farmer 7 / 8, Ambassador 6.5 / 6.5,
Ring Light 7 / 8, Marketeer 7.5 / 7.5, Notification 6 / 8, Moderator 7 / 7, Fungus 6 / 6.5, Purpose
6 / 5, Picket Line 6.5 / 6. Half a point under floor 1's level overall; the reviewers' spread from
round to round is that large (the Notification 7, 7, 6 with Opus; 8, 7, 8 with agy) and the rounds
did not move the total, so floor 4 ships here with the weak figures named.

**Left on floor 4**: the Purpose boss is the weakest (two pose sets that still read as two
characters in some moves, a strobing white frame during his moves, the tablet's back turning dark);
the Picket Line's march slides and its side row reads flat; the Fungus and the Notification want more
drawn motion (both are code-drawn things; agy pictures would help); the Ambassador's slam and back
row; a white impact puff covers most of a small figure on a hit; banners and barks over a boss fight.

### Phase 3, floor 4 polish, and the floor 2-3 points (30 Dec 2026)

Mark: "Werk maar uit"; "quality over quantity, always". Floor 4 was half a point under floor 1 after
phase 2, so it was taken first, by four pipelines side by side (figures, things, engine, the
Marketing kit), each answering every gate round and three independent code reviews.

**What changed**

- **The Purpose boss is one man.** The build gave the main sheet's windups and blows white eyes; they
  are possessed cyan now. His grey phase greys his skin and hair too. The chest-high, squat and dash
  drawings were generated again after his overhead row (the same slim build, head and lanyard; 4 agy
  pictures), the tablet is one size in every drawing (`prop_swap`) and reads as a tablet from the side
  (`tablet_side`), and a long held windup coils a pixel at a time (`live()` `sinks`, also on the
  long holds of floors 1-3's bosses). The viral bounce no longer strobes.
- **The Picket Line marches:** a four-beat step per protester, a beat apart, the banner rising a pixel
  per step and the drum struck on the beat, played by the engine's new `strike_cycle` (every strike
  drawing of a move in turn). The megaphone points at the hero; the shout leaves the bell.
- **The Fungus, the Notification and the Ring Light** are drawn from generated pictures now (7 agy
  pictures), with motion of their own: the Notification bounces and pings before its dash, the Fungus
  breathes, puffs spores and swells before a volley, the Ring Light hops and dims, blazes and cools on
  one drawing (no size pop, grey only when freed). Their shots differ by shape (rule 8): a heart, a
  hollow ring with flare points, a lumpy puff.
- **Floors 2-3:** the Trainee's flinch no longer turns her; the Manager keeps his briefcase in his memo
  move; every colleague and boss idles in four drawings (`idle_cycle`, the body above the hips a pixel
  over, a hanging prop moving with its hand); the Ambassador's, Influencer's and Marketeer's props stay
  in one hand through every move.
- **Engine (view only):** a big figure (boss, group, 60 px and over) and a small thing flash only a white
  outline when hit, at most every half second; a colleague hidden behind furniture or a room object
  shows a pink outline over it; a shield shows a quiet arc at rest and a bold one after a block;
  banners, toasts and bubbles take a place clear of the fight, of every shot's next 0.4 s and of the
  hero's fire line, or wait; one boss top bar for every boss; a summoned colleague rises from the floor
  in whole pixels; walls and a group's shots start under the group; trails and sparks under the
  figures; the facing holds between a boss's blows; daze stars only for a real daze.
- **Marketing's kit:** wall pieces are pictures of their own, hung only where they do not collide (lit
  pieces move along the wall instead of dropping out); sticky notes on a cork board in paper tones; a
  softbox instead of a ring light on the wall; its own double desk, computers and lore terminal; the
  play screen in blues; pools in their screen's hue.

**The gate** (O = Opus, a = agy, P/F; fresh reviewers each round)

| Round | Rooms, light | Shots, effects | Motion (cast) | Overall |
|---|---|---|---|---|
| phase 2, round 3 (before) | O 7/6.5, a 7.5/7 | O 7/6.5, a 7/6.5 | O 6.5/6, a 6.5/6 | O 6.5/6, a 6.5/6 |
| 1 | O 7.5/7, a 7/6.5 | O 7.5/7, a 7/6.5 | O 7/6.5, a 6.5/6 | O 7.5/7, a 6.5/6 |
| 2 | O 7.5/7, a 7.5/7.5 | O 7.5/6.5, a 7/6.5 | O 7/6.5, a 7/6.5 | O 7/6.5, a 7/6.5 |
| 3 | O 7/7, a 7.5/7 | O 7.5/7, a 7.5/7 | O 7/6.5, a 7/6.5 | O 7/6.5, a 7/6.5 |

Per figure, round 3 (Opus P / agy P): Influencer 7.5 / 8.5, Ambassador 8 / 7.5, Ring Light 6.5 / 8,
Marketeer 7.5 / 8.5, Notification 7 / 8.5, Fungus 7 / 8, Purpose 7 / 6, Picket Line 7.5 / 6.5. Floor 4 is
at floor 1's level with both reviewers (it was half a point under), and the last two rounds are flat, so
it ships here. Reviews: `~/.local/state/experiments/roguelite-stylea-phase3/f4-g*/`; code reviews
`f4-code-review*-opus.md` there (each HIGH and MEDIUM fixed before the merge).

**Left on floor 4:** Marketing has no floor tone of its own and no floor-standing pieces in the middle of
a room (the Core decides what stands there: new template furniture or walk-through decor); the Purpose
boss's tablet still changes hands between moves without an in-between and his side walk is thin; the
Ring Light's turn from the lit ring to its dark back is one frame; the neon heart's pink floor pool waits
on issue #170 (two pink tones appended to the palette, built on the floors 5-7 branch).

### Phase 3, floor 5 (Customer Service) (30 Dec 2026)

Floor 5 was the first new floor of phase 3. It is also the first floor of corruption stage 2, "elder": a cold grey-teal skin and two cyan tendrils drawn by rule. Its rooms, figures and effects went through three gate rounds and three independent code reviews. Every HIGH and MEDIUM finding was fixed before the merge (PR #172).

**What changed**

- **Room kits for floors 5-7:** Service, the Server room and the Board.
  - Service's light pools step out from their source in the screen's own hue, so they read as light and not as rugs.
  - A ticket kiosk throws a cyan cone and is each room's focal light. The door's violet beam stays the strongest light.
  - Wall pieces are hung only where they don't collide (corner pieces are placed first; a tall object in front hides a hanging). On floors 5-7 they slide to the nearest gap.
  - The boss room has a waiting-area carpet.
- **Figures:**
  - **The Consultant:** his held invoice is in the thrown shot's pink.
  - **The Account Manager:** one pink card in one hand in every drawing.
  - **The Plumber.**
  - **Stage 2 by rule:** a tendril pixel never lies on the figure, so a raised arm or prop sits in front of it. Paper white stays white, so teeth and eyes don't go grey.
  - **The CFO:** possessed as far as his floor (`skins.POSSESS`). He keeps one pair of scissors in one hand, flinches without dropping them (op `lean`), closes the scissors on the release and has a red late phase.
  - **The Big Printer:** one body ramp, a tell before every move (the lid rattles, op `lift`), a crouch before the bounce, and a hop in its own body on the engine's parabola with a shadow. It has a toner nozzle and an overheated late phase.
- **Engine (view only):**
  - A dealt fan of 8-11 gets one fit per volley, so its rows stay apart near the hero.
  - Crowded trails are thinned by each shot's place in its fan or wall, which stays stable for the shot's life.
  - The slam windup is a drawn pink arc that closes into the ring.
  - A shot behind a boss stays under the figures for 0.6 s at most.
  - Shockwave rings close.
  - The floor banner sits above an open south door.
- **Palette:** 105 colours. Two pink floor tones are appended (issue #170). The first 103 are unchanged.

**The gate** (O = Opus, a = agy, P/F; a fresh reviewer each round)

| Round | Rooms, light | Shots, effects | Motion (cast) | Overall |
|---|---|---|---|---|
| 1 | O 6.5/6, a 5.5/5 | O 7/6.5, a 7/6.5 | O 6/6, a 5.5/5 | O 6.5/6, a 6/5.5 |
| 2 | O 7/6.5, a 7.5/7 | O 7.5/7, a 7.5/7 | O 7.5/7, a 6.5/5.5 | O 7/6.5, a 7/6 |
| 3 | O 7/6.5, a 8/7.5 | O 7.5/7, a 8/7.5 | O 7/6, a 7.5/7 | O 7/6.5, a 7.5/7 |

Round 3, per figure (Opus P / agy P):

| Figure | Opus P | agy P |
|---|---|---|
| Consultant | 7.5 | 7.5 |
| Account Manager | 7 | 8 |
| Stage-2 colleagues | 7.5 | 8 |
| CFO | 7.5 | 7.5 |
| Big Printer | 5.5 | 6.5 |

The Printer's hop alternated two drawings of different designs; that was fixed after round 3. Floor 5 reached floor 1's level with both reviewers (Opus overall was flat over the last two rounds), so it shipped. The reviews are in `~/.local/state/experiments/roguelite-stylea-phase3/f5-g*/` and the code reviews in `f5-code-review*-opus.md`.

**Visible on floors 2-3:** a back-wall piece that stood under a poster or whiteboard note now gives way. The start rooms are pixel-identical to before.

**Left on floor 5:**
- The Printer's front and side views are two designs (they pop in height on a turn). Its toner spray reads as unanimated, and its warm late phase is saturated. These are in work for floor 6, where the Printer is a boss again.
- The Account Manager's cards come from behind his desk in the gate seed.
- Floor texture variation.

### Phase 3, floor 6 (Server room) (30 Dec 2026)

Floor 6 brings the CTO as a new boss and the Big Printer as a boss again. It went through two gate rounds and one code review, and its HIGH and MEDIUM findings were fixed before the merge.

**What changed**

- **The CTO:**
  - He is possessed as far as his floor (`skins.POSSESS`): grey-teal skin and cyan tentacles.
  - His tablet stays in his left hand in every drawing. Hits are a flinch (`lean`).
  - The migration ring spins through front, side and back.
  - The drone ride (cto_bounce) is his own stance on the drone deck, 10 px up, hopping on the engine's parabola (`strike_cycle` 7, `lift` 10). He lands with bent knees, and the drone hovers in behind his legs.
  - His late phase, "glitch", turns the hoodie violet on figure tones only. His goggles keep their grey (`PHASE_HEAD`).
- **The Big Printer** is one machine from every side: the side row is the front body turned by rule (op `turn`), with standing heights 68/68/67 (the side was 76). Its toner spray bursts with a jolt, and its hot phase is muted, one warm step per casing step.
- **Colleagues:**
  - The Developer keeps his laptop at his chest through the throw.
  - The Plumber keeps his wrench in one hand, with an in-between on the way up and into the windup.
  - The Programmer wears a dark green jumper (on every floor he appears on), so he stands off the grey floor.
- **The Server room:**
  - The raised floor is frame A's teal, one step darker.
  - Pools step out from the racks and terminals as on floor 5.
  - The console rack, its screen lit cyan, is each room's focal light; it takes the copier's place first, so the water cooler stays.
  - Vent tiles are a staggered grille, with no dot screen in the violet beam. Open cabinets are drawn by rule, and wall halos use floor 5's two steps.
  - The boss room has a cold-aisle grille.
- **Engine (view only):**
  - A ring of 5-7 shots covering 250 degrees or more leaves its thrower's drawing as a ring, so a colleague no longer vanishes behind his own burst. This also reaches the Ambassador, the Fungus (floor 4) and the Consultant (floor 5).
  - The slam windup's whole ring is 3 px, so it can't be mistaken for a resting shield.
- **Build guards:**
  - `build.py` fails on a drawn pixel on a cell's top, left or right border, and the `turn` op asserts instead of cropping.
  - A test keeps every figure sheet on palette indices 95 and below.

**The gate** (O = Opus, a = agy, P/F; a fresh reviewer each round)

| Round | Rooms, light | Shots, effects | Motion (cast) | Overall |
|---|---|---|---|---|
| 1 | O 7/6.5, a 6.5/5.5 | O 7.5/7, a 7.5/7 | O 7/6, a 6/5 | O 7/6.5, a 6/5 |
| 2 | O 7.5/7, a 8/7.5 | O 7.5/7, a 8/7.5 | O 7/6.5, a 7/6.5 | O 7/6.5, a 7.5/7 |

Round 2, per figure (Opus P / agy P):

| Figure | Opus P | agy P |
|---|---|---|
| Plumber | 7.5 | 8 |
| Developer | 7.5 | 8 |
| Little printers | 7 | 8 |
| Stage-2 colleagues | 7.5 | 8 |
| CTO | 6.5 | 6 |
| Big Printer | 7 | 8 |

Floor 6 is at floor 1's level with both reviewers, so it ships. The CTO is its weakest figure and is taken further on floor 7, where he shares the board room with the CEO. The reviews are in `~/.local/state/experiments/roguelite-stylea-phase3/f6-g*/`, and the code review in `f6-code-review-opus.md`.

**Left on floor 6:**
- The CTO's drone appears and vanishes in one frame, and he steps onto the hovering drone without a hop.
- The CTO's side walk is turned toward the viewer.
- One front-on drawing in the Plumber's side walk.
- The rooms stay sparse in the middle (the Core decides what stands there).
- Freed colleagues are not in the gate captures.

### Phase 3, floor 7 (the Board) (30 Dec 2026)

Floor 7 is the first floor with two bosses in one room: the CEO with the CFO or with the CTO. It went through three gate rounds and two code reviews, and every HIGH and MEDIUM finding was fixed before the merge.

**What changed**

- **The CEO:**
  - Possessed as far as his floor, wearing one plain suit in every drawing (op `plain`).
  - His club stays in one hand, travels through its holds and stands upright on the way back up.
  - Every move has a windup tell, and the dash's hold coils.
  - His gold late phase uses the palette's gold ramp, with a lit rim and its own glow; the club stays out of it.
- **The CTO, taken further:** the drone flies in from behind him. He hops onto it and lands crouched on the deck, so he no longer jumps 15 px in a frame. Each hop of the ride is a crouch, a stretch, a sway and a landing.
- **Colleagues:**
  - The Account Manager holds a blue phone and the Scrum Master a yellow note, so the danger pink is kept for what leaves the hand.
  - The Jurist's form is in her hand through the windup, and the Consultant's briefcase is there from the front.
- **The Board:**
  - Its pools step out from their source as on floor 5.
  - A brass standing lamp is each room's focal light, with an amber cone that meets the floor at its foot.
  - Screen halos follow their frames.
  - A red rug takes the light, and small palms stand in the front corners.
  - Closet and hall faces have wood panelling.
- **Shots and telegraphs (rule 8):**
  - The CFO's shot is three coins and the CTO's a hexagon tag, so the three bosses' shots differ by shape.
  - Each boss has its own windup mark: coins for the CFO, a double ring for the CEO, brackets for the CTO. All three also mark their rings of shots.
  - The CFO's fan stays apart at close range: only the shots whose line passes the hero are fitted, and neighbours are pushed sideways.
  - A tall figure stays under the top HUD bar.
  - The Weekend status sits over the drawn head.
- **Visible on floors 2-6:** the CFO's coins (floor 5), the CTO's tag and brackets (floor 6), the Developer's tag (floors 2 and 6), the Account Manager's phone (floor 5) and the Weekend icon over heads.

**The gate** (O = Opus, a = agy, P/F; a fresh reviewer each round)

| Round | Rooms, light | Shots, effects | Motion (cast) | Overall |
|---|---|---|---|---|
| 1 | O 7/6, a 6/5.5 | O 6.5/7, a 8/7.5 | O 7/6.5, a 6.5/5.5 | O 7/6.5, a 6.5/5.5 |
| 2 | O 7.5/6.5, a 7.5/7 | O 7/6, a 8.5/8 | O 7.5/7, a 7.5/7 | O 7.5/6.5, a 7.5/7.5 |
| 3 | O 8/7.5, a 7.5/7 | O 7/6.5, a 8/7.5 | O 7.5/7, a 7.5/6.5 | O 7.5/7, a 7.5/7 |

Round 3, per figure (Opus P / agy P):

| Figure | Opus P | agy P |
|---|---|---|
| CEO | 7 | 7 |
| Two-boss rooms | 7 | 8 |
| Account Manager | 8 | 7 |
| Scrum Master | 8 | 8.5 |
| Consultant | 7.5 | 8 |
| Jurist | 8 | 8 |
| Stage-2 colleagues | 7.5 | 8 |

Floor 7 is at floor 1's level with both reviewers, flat over the last two rounds, so it ships. The reviews are in `~/.local/state/experiments/roguelite-stylea-phase3/f7-g*/` and the code reviews in `f7-code-review*-opus.md`.

**Left on floor 7:**
- The CEO's ring windup mark isn't caught in the captures.
- Big rings of about 20 shots weld into a wreath round a boss.
- The CFO's slow coins hide the CEO in a two-boss room.
- The CEO's club stands upright for a frame between some poses.
- Some halos still read as flat ovals.
- The CTO's landing hold and fly-off need an engine change: alternate drawings while a strike_cycle move recovers.

### Mark's feedback of 30 Dec: rooms 15% smaller, and no old mechanic lost (30 Dec 2026)

Mark on floors 2-4: "Yes, ik denk de room 15% kleiner, maar zeker de goede richting. Daarna checken dat we oude mechanics niet verliezen, zoals super senior of de lunch lady (canteen) die een baas kan worden."

**The zoom.** In style A the world is drawn in its own 544x306 buffer, a SubViewport, at one buffer pixel per sprite pixel. The palette pass maps it once at that size and draws it 20/17 larger (`GameView.A_ZOOM`), unfiltered, under the HUD, which keeps its own pixel size. The room reads 15% smaller and the figures 18% bigger. No sprite is scaled and every colour stays on the palette; at 1080p an art pixel is 3 or 4 screen pixels wide.
- **Camera:** it follows the hero 60% of the way down under the band, pulls towards a boss, moves in whole buffer pixels and stops at the walls. A test checks the clamp for every room shape and door combination.
- **Off screen:** edge arrows point to enemies and open doors, and a pip marks a shot about to fly in.
- **Aim:** mouse aim goes through the camera; twin-stick and touch aim are unchanged.
- **Unchanged:** collision, room sizes, seeds and goldens.
- **Off switch:** `?zoom=0` / `--no-zoom`, or `A_ZOOM` 1.0, restores the old view exactly.
- **Cost:** on the host's software renderer the zoom costs about a third of the frame rate (49.5 fps against 78 at 1080p headless).
- **Open:** Mark's choices are in issue #175.

**The audit.** 65 mechanics with a visual side were checked in style A against `?look=off` (table: `~/.local/state/experiments/roguelite-stylea-phase3/mechanics-audit.md`).
- **Before:** 51 drawn in style A, 12 in the old art, 2 broken.
- **After:** 55 drawn in style A, 10 in the old art, 0 broken. Of the 10 still in the old art, three are on floors 1-7 (the Super Senior forms and glow, the living tentacle); the other seven are on floors 8-16, which aren't converted yet.
- **Fixed:**
  - The mood looks (Monday, Weekend, Deadline Panic) are drawn again in style A.
  - The Super Senior's blink no longer turns into a brown double exposure.
  - The canteen host's eldritch turn (tentacle, eyes, chanting by depth) has style A drawings (`host_stages.py`).
  - The performance review's envelope is drawn.
- **The Lunch Lady:** she never becomes a boss in v017; nothing in the data, code or history does it. That would be a new feature (issue #174, default: not now).
- **Still to draw in style A:** the 20 Super Senior forms (1-1.5 days) and the living tentacle's rise and lash (0.5 day).

### What is left, per floor

Counted from `floors.json` and `stylea/figures.json` after floor 4 (29 Dec 2026, late; colleagues
include a floor's elite groups; a type converted for one floor counts on every floor it appears on).

| Floor | Department | Room kit | Colleagues without a sheet | Bosses without a sheet |
|---|---|---|---|---|
| 1 | Helpdesk | done | 0 of 3 | 0 of 3 |
| 2 | Open plan | done | 0 of 8 | 0 of 4 |
| 3 | HR | done | 0 of 7 | 0 of 5 |
| 4 | Marketing | done | 0 of 7 | 0 of 2 |
| 5 | Service | open | 2 of 9 | 2 of 6 |
| 6 | Server room | open | 2 of 11 | 2 of 6 |
| 7 | Board | open | 2 of 10 | 3 of 8 |
| 8 | The Cloud | open | 2 of 14 | 1 of 2 |
| 9 | Upper floor | open | 5 of 13 | 4 of 9 |
| 10 | Roof | open | 5 of 13 | 2 of 5 |
| 11 | Stratosphere | open | 6 of 17 | 3 of 8 |
| 12 | Orbit | open | 4 of 15 | 3 of 3 |
| 13 | Deep space | open | 3 of 15 | 3 of 3 |
| 14 | Conclave | open | 3 of 16 | 5 of 5 |
| 15 | R&D | open | 3 of 5 | 2 of 2 |
| 16 | Hold queue | open | 2 of 9 | 1 of 1 |

In all: 22 of the 47 enemy types (11 colleagues: the Consultant, the Account Manager, the Plumber,
Dagon, the Researcher, the Prototype, Synergy, the Ethicist, the Piper, the Auto-piper, the Caller;
8 bosses: the Printer, the CEO, the CFO, the CTO, C.T.H.U.L.H.U., B.U.D.D.Y., Nyarlathotep, Azathoth;
3 Greats), 12 room kits and the arenas' own bases, corruption stages 2 and 3 (floor 4's stage 1 is
made by rule; elder and eldritch need drawn additions, more eyes and tentacles, not a recolour).

### The estimate, refreshed (after floor 4)

Floors 2-4 took one long day (about 10 hours) with up to eight pipelines side by side: 22 figures
and things (4 bosses, one a group of three), three department kits with their own furniture, the
shots, and the engine's fixes from 10 gate rounds. Two limits set the pace, not agent time: the image
model's quota (about 70 pictures per window of about four hours, shared by every pipeline; it ran out
once and held floor 4 for three hours) and the host's CPU (every in-game check runs one at a time).

| What | Before floor 2 | Now |
|---|---|---|
| Figures: 22 types (11 colleagues, 8 bosses with many moves, 3 Greats of 88-104 px) | 3-4 days | 2-3 long days: about 150 pictures, two quota windows a day |
| Corruption stages 2 and 3 for every type from floor 5 | 1 week | 3-4 days: drawn additions per type, on the skins path built now |
| Rooms: 12 departments, the arenas, halls | 4-5 days | 3-4 days: the kit, light tables and furniture-by-path exist; one sheet of decor and one of furniture per department |
| Motion to the bar | 1.5 weeks | ongoing: each floor needs 2-4 gate rounds to reach floor 1's level (Opus 7/6.5); 8 needs drawn in-betweens, not generated sheets |
| HUD panels, Web size, phone performance | 1 week | 1 week, unchanged |
| **Total** | about 6 agent weeks | **about 3-4 agent weeks more**, about two calendar weeks at today's pace |

### The phases

| Phase | What | Where it stands |
|---|---|---|
| 1 | The style lock; the engine path behind the flag; floor 1 (room kit, four characters, three colleagues, three bosses, objects, pickups, shots, effects, title); a preview | done 29 Dec 2026 (PRs #160 and #161); the preview: https://preview-stylea.roguelite-playtest.pages.dev/ |
| 2 | Floors 2-8: seven departments' room kits, 26 colleagues, quarter 1's bosses and C.T.H.U.L.H.U., corruption stages, worn items, item and status icons | floors 2-4 done 29 Dec 2026 (PRs #167, #168, #169); floors 5-8 open |
| 3 | Floors 9-14 and quarter 3: the space floors, the Greats, the arenas; Senior forms, NPCs, familiars, menu pictures; Mark's go and the flag goes | open |
