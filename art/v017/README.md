
## Style pass

`style_pass.py` (CONTRACT.md section 3): style A's crisp, readable figures on a dark, calm floor.

- **Provenance.** Model: claude-fable (Claude Code session), 2026-12-24. No image model, no
  prompt-to-image step, no reference images from outside this repository. One deterministic
  script (Pillow + numpy, no random draws); it reads every original from git commit `d1c6d72`
  and writes the processed file in place, so a second run gives the same bytes. Run:
  `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/style_pass.py`
- **Inputs** (all our own art, `themes/b_helpdesk/` at `d1c6d72`): every PNG in `characters/`
  (not the three `preview-c*.png` contact sheets) and `wear/`; `room/` (the furniture, the doors,
  the front walls and the 42 room bases of the 14 looks); the furniture-like sprites of `props/`
  and `props/drift/` (not the item icons, coin, card and dust, which keep their colour; not
  `uptime.png` and `firewall.png`, which `build.py` draws). Frame counts come from where the game
  reads them: `enemies.json` `frames`, `theme.json` `player.frames`, `game/main.gd`
  `IDLE_FRAMES`, the familiars' 4 and the NPC rule of `game/object_layer.gd`. The look follows
  `art/style-previews/a/` on branch `preview/style-a`, with the dark floor Mark picked.
- **Characters and wearables.** Chroma up 30 % round each pixel's own luma (less where a channel
  would clip, so no hue shifts), the darkest tones lifted a little so a dark suit is not dark on
  dark, and the 1 px ink outline `#14121c` closed per frame: the strips carry that outline
  already on about 95 % of their edge, so only a transparent pixel next to an opaque, not-dark
  one becomes ink (never across a frame border; soft shadows and auras are left alone; a
  wearable gets no ink where it lies on the body). A pixel is possessed teal after the pass
  exactly when it was before (the glow rule of `game/main.gd` `_glow_texture`).
- **Furniture and props.** Chroma down 20 %, a little cooler, 7 % darker, the outline closed the
  same way.
- **The floor.** Inside the walkable floor (the shell geometry of `art/departments/build.py`):
  one flat tone in the look's own hue at luma 0.14 (a look that was darker keeps its level), the
  old checker found as a model (tile size and offset) and redrawn as faint tiles with a 1 px
  seam, the old lines (cables, grid lines) a step darker, the old specks (carpet grain, stars,
  the dashed line, the ring) a step lighter in their own hue, and one low two-band pool of light
  under each ceiling panel (+0.016 luma per band). The old dither and baked shade are gone.
  Mean floor luma over the 42 bases: 0.168 before, 0.131 after (Helpdesk 0.223 to 0.142).
- **Walls, doors, front walls.** Chroma down 15 %, a touch cooler, and luma above 0.22 keeps
  40 % of its rise, so a white wall no longer outshines the colleagues; the lamps' glass stays.
- **Palette.** `slate` `#3B4558` to `#2B3140` and `wall` `#8C93A3` to `#6A7182` (the inner wall
  blocks' top and face, `game/room_view.gd` `_draw_inner_walls`); `night` and `ink` are used
  there too but stay (the vignette and every outline use them). Nothing else in `theme.json`.
- **Check.** `style-check.png`: Helpdesk, HR (warm) and the server room (cool), before and
  after at 2x with furniture, an inner wall block, seven colleagues and two player characters;
  on the right both in greyscale at 1x. The game's own light layer (`theme.json` `lighting`) is
  not in the sheet.

## Enemy sheets and hearts

`build.py` (CONTRACT.md sections 1 and 2): the animation sheets of the first eight types, the
HUD hearts and the two heart pickups.

- **Provenance.** Model: claude-fable (Claude Code session), 2026-12-24. No image model, no
  prompt-to-image step, no reference images from outside this repository. One deterministic
  script (Pillow + numpy); the only random draws, the glitch of the death row, use fixed seeds
  (a CRC of sheet name, stage and frame). Run:
  `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/build.py`
- **Repository sprites used as a base** (all our own art, read with `git show` from commit
  `d1c6d72`, never from the working tree, so the style pass can not double-outline them):
  - frame 1 of `characters/de-klant.png`, `de-stagiair.png`, `de-projectmanager.png`,
    `de-scrum-master.png`, `de-recruiter.png`, `boss-manager.png`, `boss-hr.png`: the **heads**
    only; `de-klant-yell.png`: his open mouth only;
  - frame 1 of their `-c1`, `-c2`, `-c3` strips (bosses `-c3`): the head as it is there, plus
    every pixel that differs from the human strip and is tentacle, seam or void coloured
    (found by laying the human frame over the variant frame at the best pixel match). Loose
    specks that do not hang from the head are dropped; the hands take the stage's skin tone;
  - frame 1 of `characters/de-printer.png` and its three variants: the whole body as a skin
    (the two legs cut, three flat columns of the side panel taken out for room, the side
    tentacles of c2 and c3 squeezed to three columns so they fit the 44 px cell).
- **Drawn new in the script, from primitives:** every body, arm, leg and shoe and every pose
  (a small part rig, the method of style A's preview: two-bone limbs, a torso that leans by
  shearing rows, the head on top, each part with its own ink outline `#14121c`), the Intern's
  cap, all held things (coffee tray and cups, clipboard, ticket, till slip, hourglass, sticky
  notes, phone, business card, mug, memos, binder, forms, hand bell), the printer's casters,
  tray, lifting lid, swelling and toner puffs, all dust, sweat, sparks and motion lines, the
  hearts and the pickups. Eye variants (glowing, shut, wide, flaring white, plain) are pixel
  edits of the old eyes.
- **Rules kept.** No text, letter or digit anywhere; no gore (the death row is a glitch, then
  the plain colleague walks off; the freed frames use the human head and skin on every stage).
  The script checks every frame: a pixel inside the game's glow rule may only come from the
  head layer (the possessed eyes and the old tentacles) or the death glitch, and anything that
  falls outside a cell is cut, inked at the cut and reported on the console.
- **The held tell** (third frame of each wind-up row) carries the 1 px contour `#ffe854`
  outside the ink.

### Files

| File | Size | Grid |
|---|---|---|
| `themes/b_helpdesk/anim/de-klant.png`, `de-stagiair.png`, `de-projectmanager.png`, `de-scrum-master.png`, `de-printer.png`, `de-recruiter.png`, each with `-c1`, `-c2`, `-c3` | 264 x 576 | 6 x 9 cells of 44 x 64 |
| `themes/b_helpdesk/anim/boss-manager.png`, `boss-manager-c3.png` | 336 x 720 | 6 x 9 cells of 56 x 80 |
| `themes/b_helpdesk/anim/boss-hr.png`, `boss-hr-c3.png` | 336 x 880 | 6 x 11 cells of 56 x 80 |
| `themes/b_helpdesk/hud/hearts.png` | 88 x 10 | 8 frames of 11 x 10 |
| `themes/b_helpdesk/props/uptime.png`, `props/firewall.png` | 15 x 14 | the heart and the backup-heart pickup |
| `art/v017/check.png` | 4736 x 6488 | see below |

Rows in every sheet: 0 `idle` (4 frames), 1 `walk` (4), 2 `windup` (3), 3 `attack` (2), 4 `hit`
(2), 5 `death` (6), 6 `surprised` (2), 7 `windup_b` (3), 8 `attack_b` (2), and for HR 9
`windup_c` (3), 10 `attack_c` (2). The Intern has one move: his rows 7 and 8 are empty.

### What each row shows

Shared by the seven human types: **hit** 1 thrown back, eyes shut, arms out, what he held in
the air; 2 half way back. **death** 1 a jolt, stiff, eyes flaring white; 2 rows slipping
sideways, teal and violet pixels peeling off; 3 the possessed and the plain picture in bands
of one bad signal; 4 the plain colleague, dazed, a hand at the head, stars over it; 5 and 6
two confused steps away. **surprised** 1 a hop (feet 3 px up), arms out, eyes wide, mouth an
O; 2 landed, leaning back, hands up.

| Type | idle | walk | windup / attack (move A) | windup_b / attack_b (move B) | its own touch in hit, surprised, death |
|---|---|---|---|---|---|
| De Klant | looks at and taps his watch, a foot tapping | a stomp, one foot lifted high, dust | **dash**: drops low and leans far back, heel dug in, a fist raised, shouting, dust; the lunge with coat tails flying; then bent over, hands at the knees, panting | **aimed shot and rant**: a long till slip held high over the head, the other hand pointing, shouting; the arm thrown forward, the slip leaving; then bent forward, off balance | coat tails fly up in the hop |
| De Stagiair | bounces with the coffee tray, a blink | a scurry, the back foot kicked up, the cups jiggling | **dash**: a sprinter's start, head down, cheeks puffed, the tray clutched, coffee slopping, dust; headlong with the tray trailing and a cup flying off; then skidding on his heels, arms flailing, tray and cups in the air | none | the cap jumps off his head; freed, he holds the empty tray on edge |
| De Projectmanager | lifts and checks her clipboard, a blink | a brisk, upright step | **aimed shot**: a large ticket held high behind the head, the other hand pointing; the arm thrown forward, the ticket leaving; then bent forward, off balance | **rally**: a crouch, then up on the toes, the clipboard raised like a flag and a fist pumping high; a jump with both arms up and sparks; then landed, hands hanging, puffing | the clipboard in the air; freed, it dangles from her hand |
| De Scrum Master | holds his hourglass, looks at it, turns it over, a foot tapping | a march, knees high, arms pumping | **slam** (the timebox): the hourglass lifted, then up on the toes with it high in both hands; down on the floor with dust and impact lines; then crouched over it, eyes shut, stars round the head, the hourglass on its side | **fan**: the arm wound far back with a spread of sticky notes, the other palm forward; the arm swept forward, three notes leaving in a fan; then bent over, off balance | the hourglass tumbles; freed, it hangs from his hand |
| De Printer | the status light blinks, the body hums, a sheet peeks out | scoots and rocks on its casters, tipping front and back, a small hop between | **aimed shot** (the feed): the tray slides out with a sheet, the lid lifts wide, the scanner bar lit; the lid slams shut, the body lunges and the sheet flies; then tipped forward, tray drooping, lid ajar, a puff of smoke, the light red | **ring** (the toner): the whole machine swells in three steps, lid ajar, toner puffing at the seams; flattened wide with a ring of toner clouds, the lid blown open; then shrunk and sagging, clouds settling | hit: rocked back, the lid popped, a sheet jolted out; surprised: a hop, lid and tray fly open, sheets in the air; death 4-6: a plain printer, screen dark, a sheet sliding out, a small hop |
| De Recruiter | scrolls his phone, taps it, a hand through the quiff with a grin | a swagger: leaning back, long sliding steps, the free arm swinging | **summon**: the phone held high with signal lines, the other arm beckoning, on his toes; the arm swept forward, pointing; then looking at his phone | **dash** (the pitch): leans back and digs in, a business card held out front with a glint; the lunge with the card; then bent over, panting, the card in the air | the phone fumbled into the air |
| Boss Manager | sips his mug, a foot tapping | a heavy stride, a deep dip and dust on each landing | **fan and ring** (the memos): the chest swells in three steps while the arm winds back and up with a spread of five sheets; the arm swept forward, four sheets leaving in a fan, the tie flying; then bent over, off balance | **dash**: head down like a bull, a fist cocked high, steam at the ears, a heel scraping; the lunge, tie flying; then bent over, panting | the mug in the air, tipping |
| Boss HR | the binder clasped to the chest, adjusts her glasses, taps the binder | prim: tiny steps under the skirt, the body hardly moving, the nose up | **3-form shot**: four forms fanned high over the head, the other hand pointing; the arm thrown forward, three forms leaving; then bent forward, off balance | **summon** (the training): a hand bell lifted, then rung high on her toes, the other arm beckoning; the arm swept forward, pointing; then lowered | **slam** (rows 9, 10): the binder lifted, then up on the toes with it high in both hands; flat on the floor with dust and impact lines; then crouched over it, eyes shut, stars. Hit and surprised: the binder and loose sheets in the air |

### Hearts

`hearts.png`, left to right: red full, red half (left half filled), red empty; backup full,
backup half; overworked full, overworked half, overworked empty. The shapes differ, not only
the colour: red is a plain round heart with a highlight; backup is amber with two metal plug
pins on top and a dark bolt (the right pin goes dull on the half); overworked is slate-violet,
cracked down the middle, its right half dropped one pixel. Every heart has a rim of its own
hue, so it reads on the HUD ink and in greyscale; an empty one is rim and a dark inside.
`uptime.png` and `firewall.png` are the red and the backup heart with a 1 px ink outline and
a 1 px light rim for the dark floor (15 x 14; they were 11 x 13 and 11 x 12).

### check.png

Top band: the hearts at 1x on `#14121c`, the same in greyscale, both again at 4x; the two
pickups on the floor colour at 1x and 4x. Below it, per type: the first idle frame next to the
held tell of each move, on the floor colour `#1b1f2e`, at 1x (colour and greyscale), then at 2x
in colour and at 2x in greyscale. Then every sheet at 2x, a column per type and a row per
stage (bosses: human, then c3), each row of a sheet marked by a coloured bar on its left.

### Known limits

- The cell is the limit of every pose: a few effect pixels (a sweat drop, the tip of a card)
  and, on c2 and c3, tentacle tips are cut at the cell edge in the widest frames; the script
  lists them when it runs.
- The corruption stages change the head, the skin and the hanging tentacles; the clothes and
  the held things are the same on every stage.
- The printer's tell contour is clipped by one pixel at the cell's sides on c2 and c3.
