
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
- **Furniture and props.** Chroma down 40 %, a little cooler, 32 % darker, and luma above 0.36
  keeps 40 % of its rise (third pass after the reviews: no desk top, cabinet or screen is
  brighter than a colleague's face, also in greyscale). The outline is closed the same way.
  Furniture nobody can use (everything in `room/` but the water cooler, and `props/drift/`)
  has its line in dark slate `#222534` instead of ink; what the player can use or break
  (`props/`: terminals, vending machines, computers, parcels, notes) keeps true ink, like the
  fighters and the pickups.
- **The floor.** Inside the walkable floor (the shell geometry of `art/departments/build.py`):
  one flat tone in the look's own hue at luma 0.14 (a look that was darker keeps its level), the
  old checker found as a model (tile size and offset) and redrawn as faint tiles with a 1 px
  seam, the old lines (cables, grid lines) a step darker, the old specks (carpet grain, stars,
  the dashed line, the ring) a step lighter in their own hue, and one low two-band pool of light
  under each ceiling panel (+0.016 luma per band). The old dither and baked shade are gone.
  The open-plan look leaves its olive brown for a cool grey-teal (it read warm and light).
  Per look and per base variant two or three quiet details: a worn path between the four doors
  (+0.010 luma, a ragged dithered edge), cable covers from a wall to a floor box (darker than
  the floor), and on the carpet looks a rug (a border line, the field a touch darker). Pools
  and details together never lift the tone by more than 0.032.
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

`build.py` (CONTRACT.md sections 1 and 2, third pass after two review rounds): the
animation sheets of the first eight types, the aimed objects and their hand anchors, the HUD
hearts and the two heart pickups.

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
  cap, all held things, the printer's casters, tray, lifting lid, swelling and toner puffs, all
  dust, sweat, sparks, smears and motion lines, the aimed objects, the hearts and the pickups.
- **Proportions.** The colleagues are chunky chibis with a body of their own each, so the
  greyscale silhouettes differ: the Klant wide and heavy (a 22 px coat with a belly), the
  Stagiair thin and small, the Projectmanager tall and upright, the Scrum Master stocky, the
  Recruiter lanky, the Printer a box. The two bosses fill their 56 x 80 cell: about 72 px tall,
  shoulders 30 px wide, 5 px arms, 5 to 7 px legs, a darker block of value, and one oversized
  thing each: the Manager a stack of memos from hip to chin under his arm, HR a huge binder and
  a mass of hair drawn behind her old head.
- **Ink.** `#14121c` is on the outer silhouette only. Inside a figure the seam between two
  overlapping parts (an arm over the coat, a clipboard over a jacket) is a dark shade of the
  colours next to it, so limbs and props make no black clumps. The head leans a little with
  the body.
- **Colour per type.** Klant tan raincoat, Stagiair pale hoodie and green cap, Projectmanager
  blue with a big cream clipboard, Scrum Master green hoodie, Recruiter mustard blazer,
  Manager charcoal, HR plum. Dark trousers and jackets are lifted so nobody is dark on dark.
- **Eyes.** The possessed teal is one or two pixels per eye (plus the old glow at the ear), in
  an eye shape of the type's own: the Klant squints behind his glasses, the Stagiair's are
  wide, the Projectmanager's a level line, the Scrum Master's small and round, the Recruiter's
  half-lidded, the Manager's under a heavy brow, HR's round behind hers. Wide (startled), shut,
  flaring white (the death jolt) and plain (freed) are pixel edits of the same boxes. The
  deeper stages (c2, c3) keep the eyes of the old strips.
- **The held tell** (third frame of each wind-up row) carries a 1 px contour by threat class:
  a projectile move (aimed shot, fan, ring) lemon `#fff05a`, a body move that hits for two
  (dash, slam) vermilion `#ff4a2b`, a harmless move (summon, rally) orchid `#d896ff`. The held
  frame of a dash or slam also has dust puffs at the feet (a shape cue, outside the contour).
  The first wind-up frame already breaks the idle silhouette (a lean, an arm off the body). The contour
  is one closed line round the body and what it holds; dust, sparks, toner puffs, loose specks
  and the printer's casters get none. No frame of the surprised row has a contour.
- **Rules kept.** No text, letter or digit anywhere; no gore (the death row is a glitch, then
  the plain colleague walks off; the freed frames use the human head and skin on every stage).
  The script checks every frame: a pixel inside the game's glow rule may only come from the
  head layer (the possessed eyes and the old tentacles) or the death glitch, and anything that
  falls outside a cell is cut, inked at the cut and reported on the console.

### Files

| File | Size | Grid |
|---|---|---|
| `themes/b_helpdesk/anim/de-klant.png` and `-c1`, `-c2`, `-c3` | 264 x 704 | 6 x 11 cells of 44 x 64 |
| `themes/b_helpdesk/anim/de-stagiair.png`, `de-projectmanager.png`, `de-scrum-master.png`, `de-printer.png`, `de-recruiter.png`, each with `-c1`, `-c2`, `-c3` | 264 x 576 | 6 x 9 cells of 44 x 64 |
| `themes/b_helpdesk/anim/boss-manager.png`, `boss-hr.png`, each with `-c3` | 336 x 880 | 6 x 11 cells of 56 x 80 |
| `themes/b_helpdesk/anim/<sheet>-aim.png` for de-klant, de-projectmanager, de-scrum-master, de-printer, boss-manager, boss-hr and their stage sheets | 48 x 16 | 3 cells of 16 x 16: sets A, B, C |
| `art/v017/anchors.json` | | the hand's grip point per directional set |
| `themes/b_helpdesk/hud/hearts.png` | 132 x 10 | 12 frames of 11 x 10 |
| `themes/b_helpdesk/hud/backup-break.png` | 33 x 10 | 3 frames of 11 x 10 |
| `themes/b_helpdesk/props/uptime.png`, `props/firewall.png` | 15 x 14 | the heart and the backup-heart pickup |
| `art/v017/check.png` | 4736 x 7904 | see below |

Rows in every sheet: 0 `idle` (4 frames), 1 `walk` (**6 on all eight**), 2 `windup` (3),
3 `attack` (**3**: strike, follow-through, off-balance recovery), 4 `hit` (2), 5 `death` (6),
6 `surprised` (**5**: startle, landed, dazed, roar inhale, roar), 7 `windup_b` (3),
8 `attack_b` (3), 9 `windup_c` (3), 10 `attack_c` (3). Rows 9 and 10 exist for De Klant, Boss
Manager and Boss HR. The Intern has one move: his rows 7 and 8 are empty.

### Aimed objects and anchors

For the directional projectile sets the thrown thing is **not** in the held tell frame nor in
the strike frame (an open hand is); the game draws it at the hand, turned to the aim. The first
two wind-up frames still show it being drawn. `<sheet>-aim.png` has one 16 x 16 cell per set
(A, B, C; an empty cell for a set without one): the thing pointing right (every one tapers to
a coloured tip at the right; the stacked ones form an arrowhead), its grip point at cell
pixel (3, 8). `anchors.json` gives, per sheet name (the stage sheets repeat their base)
and set, `tell` and `strike`: the grip point in the held tell frame and in the strike frame, as
`[x, y]` from the cell's bottom-centre (x = pixel column minus half the cell width, y = pixel
row minus the cell height, so up is negative), facing right.

| Sheet | Set | Thing |
|---|---|---|
| de-klant | B | a complaint card with a red stamp |
| de-klant | C | three cards, fanned (in his front hand) |
| de-projectmanager | A | the ticket |
| de-scrum-master | B | three sticky notes, fanned |
| de-printer | A | a sheet (the anchor is the tray's mouth) |
| boss-manager | A | a spread of memos |
| boss-hr | A | three forms |

### What each row shows

Shared by the seven human types. **hit**: 1 a real recoil away from the player (to the left):
the torso squashed and thrown back, the head snapped back, both arms flung out, eyes shut, an
impact spark on the struck side; 2 half way back. **death**: 1 a jolt, stiff, eyes flaring white; 2 rows slipping sideways, teal
and violet pixels peeling off; 3 the possessed and the plain picture in bands of one bad signal;
4 the plain colleague, dazed, a hand at the head, a swirl over it; 5 and 6 two confused steps
away. **surprised**: 1 the startle, a recoil away from the player, hands up at the chest, feet
3 px off the floor, eyes wide, mouth an O; 2 landed, still leaning back, wide-eyed; 3 dazed
(after a dash into a wall): slumped, the head lolling, eyes shut, a swirl and stars over it;
4 the roar's inhale: leaning back, the chest swelled, cheeks puffed; 5 the roar: the mouth wide,
the arms thrown wide, a burst of static. **Attack rows** have three frames: the strike (a white
smear in front of the arm, the arm clear of the body at full reach), the follow-through (hunched
far forward, an arm dropped to the floor, a foot in the air) and the recovery (bent over, hands
at the knees, eyes shut, panting; after a slam: wobbling up with a swirl over the head). The
per-type cells below name the wind-up and the strike; walks are six frames (contact, dip,
passing, twice).

| Type | idle | walk | A (rows 2, 3) | B (rows 7, 8) | C (rows 9, 10) | its own touch |
|---|---|---|---|---|---|---|
| De Klant | taps his watch, looks up with a sigh, a foot tapping | 6 frames: a heavy stomp far forward, fists swinging, dust on each stomp | **dash** (orange): drops low and leans far back, heel dug in, a fist raised, shouting; the lunge, coat tails flying; then stumbling, hunched | **aimed card** (yellow): one hand high behind the head, the other pointing; the throw; then hunched forward | **rant** (yellow): the chest swells, a huge yell, both hands flung up; both arms flung forward; then bent over, hands at the knees, panting | startled with a hand at his chest; his rage shakes a fist |
| De Stagiair | bounces with the coffee tray, a real hop, a blink | 6 frames: a high bouncy scurry, off the floor between steps, cap and cups jumping | **dash** (orange): a sprinter's start, head down, cheeks puffed, the tray clutched, dust; headlong, the tray trailing, a cup flying; then skidding on his heels, tray and cups in the air | none | none | the cap jumps off his head; freed, he holds the empty tray on edge |
| De Projectmanager | checks her big clipboard, taps it, a blink and a foot tap | brisk and upright, the clipboard swinging like a pendulum | **aimed shot** (yellow): one hand high behind the head, the other pointing, the clipboard tucked; the throw; then hunched, the clipboard dropped low | **rally** (lilac): a crouch, then up on the toes, the clipboard raised like a flag, a fist pumping; a jump, both arms up, sparks; then landed, puffing | none | hit and startled: the clipboard clutched to the chest or in the air |
| De Scrum Master | looks at his hourglass, turns it over, a foot tapping | a march: knees high, fists pumping to the chin | **slam** (orange): the hourglass lifted, then up on the toes with it high in both hands; down on the floor, dust and impact lines; then kneeling over it, eyes shut, a swirl, the hourglass on its side | **fan** (yellow): the arm wound far back and flat, the other palm forward; the arm swept forward; then hunched | none | the hourglass tumbles over his head; in his rage he shakes it |
| De Printer | the status light blinks, the body hums up and down, a sheet peeks out | scoots and rocks on its casters, tipping front and back, a hop between, the tray bouncing | **aimed shot** (yellow): the tray slides out, the lid lifts wide, the scanner bar lit; the lid slams, the body lunges; then tipped forward, tray drooping, lid ajar, smoke, the light red | **ring** (yellow): the whole machine swells in three steps, toner puffing at the seams; flattened wide in a ring of toner clouds, the lid blown open; then shrunk and sagging | none | hit: crunched flat and shoved back; startled: lid and tray jump open, sheets in the air; dazed: tipped, a sheet hanging out; rage: swollen, sparks and smoke; death 4-6: a plain printer, screen dark, a sheet sliding out, a small hop |
| De Recruiter | scrolls his phone, taps it, a hand through the quiff with a grin | a swagger: leaning back, the hips leading, the free arm swinging wide | **summon** (lilac): the phone held high with signal lines, the other arm beckoning, on his toes; the arm swept forward, pointing; then slumped over his phone | **dash** (orange): leans back and digs in, a business card held out with a glint; the lunge with the card; then stumbling, the card in the air | none | the phone fumbled into the air |
| Boss Manager | a stack of memos under one arm, sips his mug, a foot tapping | heavy and deliberate: long strides, a deep dip and dust on each landing | **memo fan** (yellow): the arm wound far back and flat, the other palm forward; the arm swept forward, tie flying; then hunched | **dash** (orange): head down like a bull, a fist cocked high, steam at the ears; the lunge, tie flying; then stumbling | **memo ring** (yellow): the chest swells in three steps, arms spread, five memos circling him; a stomp, arms flung wide, the memos flying out all round; then deflated and slumped, one memo fluttering | mug and memos in the air when startled; his rage swells the chest, steam at the ears |
| Boss HR | the binder clasped to the chest, adjusts her glasses, taps the binder | prim: tiny quick steps under the skirt, the nose up, the free hand flicking | **3-form shot** (yellow): the forms drawn low at the hip like a blade, crouched, the other hand pointing; a low sweep forward; then hunched | **summon** (lilac): the hand bell lifted, then rung high on her toes, the other arm beckoning; the arm swept forward, pointing; then lowered | **slam** (orange): the binder lifted, then up on the toes with it high in both hands; flat on the floor, dust and impact lines; then kneeling over it, a swirl | startled with a hand at her chest, binder and sheets in the air; in her rage forms fly round her |

### Hearts

`hearts.png`, 12 frames: 0 red full, 1 red half (left half filled), 2 red empty, 3 backup full,
4 backup half, 5 overworked full, 6 overworked half, 7 overworked empty, 8 red half container
full (the left half of a heart, closed on its straight edge), 9 red half container empty,
10 overworked half container full, 11 overworked half container empty. The shapes differ, not
only the colour: red is a plain round heart with a highlight; backup is amber with two light
metal plug pins on a dark base and a cream-white bolt `#fff8d6` (the right pin goes dull and
the right half is a dark void on the half frame); overworked is slate-violet, cracked down the
middle, its right half dropped one pixel, with a strip of pale plaster over the left lobe (the
crack and the plaster stay on the empty frame, so it differs from red in greyscale too).
An empty container, and the empty half of a half-full one, is filled with a mid slate (about
`#403a50`), so it does not vanish on the HUD ink. A half container (8 to 11) is the left half
only with a thick closed straight edge and nothing drawn to its right; a damaged half heart
(1, 6) keeps its slate right half.
`backup-break.png`: a backup heart used up, in 3 frames: sparking with a crack, split in two
with sparks, dark halves falling apart. `uptime.png` and `firewall.png` are the red and the
backup heart with a 1 px ink outline and a 1 px light rim for the dark floor (15 x 14).

### check.png

Top band: the hearts and the break strip at 1x on `#14121c`, in greyscale, both again at 4x
with the HUD's gap between them; the two pickups on the floor colour at 1x and 4x. Then, per
type, the first idle frame next to the held tell of each move on the floor colour `#1b1f2e`
(the aimed object put in the hand at its anchor, pointing right, as the game will): at 1x in
colour and greyscale, at 2x in colour, at 2x in greyscale. Then the eight human-stage sheets
side by side at 1x, in colour and greyscale. Then every sheet at 2x, a column per type and a
row per stage (bosses: human, then c3), each row marked by a coloured bar on its left.

### Known limits

- The cell is the limit of every pose: on the human-stage sheets a few effect pixels (the end
  of a smear, a sweat drop) and on c1 to c3 tentacle tips are cut at the cell edge in the
  widest frames; the script lists them when it runs.
- The corruption stages change the head, the skin and the hanging tentacles; the clothes and
  the held things are the same on every stage, and c2 and c3 keep the eyes of the old strips.
- The printer moves by hop, squash and stretch of its body and by its casters (round 8: no shear); its
  tell contour is clipped by a pixel at the cell's sides on c2 and c3.
- The aimed object appears in the first two wind-up frames (drawn in the sprite, not turned to
  the aim) and is absent from the third on, where the game takes over.

## The four players (`players.py`)

Provenance: drawn by Claude (Anthropic, model claude-fable-5-2) on 2026-12-24, as code. No
image model and no prompt: the heads are hand-written colour maps in the script (one letter a
colour), the bodies come from this folder's part rig (`build.py` is imported, not changed:
`draw_leg`, `two_bone`, `thick`, `outline`, `sel_out`, `shear_rows`, `fit`). Inputs: the
contract above, the colleagues' sheets in `themes/b_helpdesk/anim/` (for proportion and
saturation, by eye) and the identity list of the v0.15q figures (`art/chibi-v15q/figures.py`:
who wears what). No repository sprite is copied into the strips; nothing from outside the
repository. Deterministic (no random numbers). Run:
`cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/players.py`
(an optional first argument writes a 6x working sheet; a second one picks a character).

It replaces the front-view chibi players by figures in the colleagues' family: a 3/4 view
facing right, a head of 23 to 24 by 20 to 21 px with its outline, 47 to 48 rows tall, feet's
outline on row 57 of the 40 x 61 cell, 1 px ink on the outer silhouette, seams inside as a
dark local hue, a three-step ramp per part lit from the top left, the far arm and leg a step
darker. Each keeps what made it itself (Mike: orange spikes, slate headset with a mic, teal
polo with bare forearms; Jonathan: blue-black quiff, headphones round the neck, grey shirt,
the white cup; Hank: beard, rectangular glasses, green hoodie, khakis, olive boots, the widest
body; Vera: plum bob, safety glasses pushed up, mustard cardigan over a white top, maroon
boots) and the orange lanyard with a card.

Writes `characters/speler.png`, `speler-snel.png`, `speler-zwaar.png`, `speler-vera.png` (the
walk: contact, passing, contact, passing; the body a row up on the passing frames) and their
`-idle.png` (frames 0 to 3 the breath, 4 to 7 the same with the eyes shut),
`art/v017/players-anchors.json` (per frame: head box, eye centres, mouth, both hands, the
shirt's box and colours, each shoe's heel and toe) and `docs/images/v0.17/players-before-after.png`
(red bar: before, from git HEAD; green: after; at 1x and 5x beside four colleagues; blue: every
new frame at 3x, walk then idle). The script asserts the rule the worn items need: the head and
hands of idle frames 0 and 3 are those of walk frame 0, of idle frames 1 and 2 those of walk
frame 1.

(Since 28 Dec 2026 the walk is eight frames: see "The players' eight-frame walk" at the end.)

Known limits: the worn-item strips in `themes/b_helpdesk/wear/` are still drawn for the old
figures and must be re-aligned with the
anchors; the head does not turn or tilt during the walk; the blink is one frame shape.

## The Super Senior forms (`players_senior.py`)

Provenance: drawn by Claude (Anthropic, model claude-fable-5-2) on 2026-12-24, as code; no
image model, no prompt. It imports `players.py` (the figures and their per-frame anchors) and
the helpers, ramps and small stamps of `art/characters-v15/senior.py` (ticket, keycap, laptop,
connector), and ports the five tiers of `art/chibi-v15q/senior.py` to the new figures: the
form's colours go into the head's palette (Mike's headset gold, Hank's beard and from tier 3
his hair grey, his lenses green; Vera's head map with the safety glasses down), every effect
hangs on that frame's anchors. Writes `characters/senior/<id>-<tier>.png` (4 walk frames of
76 x 77, the 40 x 61 cell padded 18 px each side and 16 px on top, feet where the walk has
them) and `docs/images/v0.17/players-senior.png` (per character: red bar the old tiers 1 to 5,
green bar the new plain figure and its tiers, frame 0 at 3x). Deterministic. Run:
`cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/players_senior.py`
(after `players.py`, whenever the base figures change).

## The worn pieces on the new players (`wear_remap.py`, 24 Dec 2026)

- Method: no new drawing. Every wear strip as it was at commit 703b0db (drawn by code in
  `art/wear-v14`, `art/wear-v16`, `art/chibi-v15q/wear.py`, `art/mutations-v15`) is moved, frame by
  frame, from the v0.15q chibi figure's anchors to the new figure's (`players-anchors.json`), by its
  zone (`theme.json` `wear_zones`): head pieces scaled to the narrower head, eye pieces through the
  eye centres, neck and torso pieces box to box (the torso patterns sampled into each figure's own
  shirt pixels), held pieces with their hand, shoes with their foot, back pieces and mutations with
  the torso and the head. One strip per piece and character (`wear/<key>-<character id>.png`,
  `theme.json` `wear_variants`); the plain `wear/<key>.png` is Mike's fit (the headset's is
  Jonathan's: Mike's own headset is on his figure, his variant is empty). The mutations stay one
  strip each (their blink frames swap by path), fitted to Mike.
- Tool: `art/v017/wear_remap.py` (deterministic, numpy + pillow), by Claude Opus 5.5; check sheet
  `docs/images/v0.17/wear-v17.png`.

## Round 5: the colleagues' finish (`build.py`, `contact_r5.py`)

Changed by Claude (Anthropic, model claude-fable-5-2) on 2026-12-24, in code; no image model.
Inputs: the reviewers' list of round 4 and the sheets as they were at commit 51e2937.
- Shading: every limb gets a three-step ramp from a rim pass (`rim`, `tone`: lit on the top
  left, shaded on the right and below); the torso is lit from the top left too (it was shaded
  on the left).
- Seams: the head's own dark line where it lies on HR's big hair becomes the hair's shade (no
  second outline inside the hair); her skirt has a lit edge, a shaded far side and pleats.
- A small head tilt moves the head a pixel instead of shearing it (no stair steps in the cap or
  the hair); only a real snap (3 or more) still shears.
- Strike frame 1: the striking arm leaves a smear (`smear` in an arm's pose: the limb stretched
  15 % along the path it came, in two lighter tones, behind the head so the face stays clear),
  one arc instead of two, the brows down (`eyes="angry"`) in the held tell and the strike.
- Hit frame 1 squashes (wide stance, chest out, arms pulled in); startled frame 1 jumps 4 px
  with the hands above the shoulders; the dizzy stars are bigger, white-cored and outlined.
- The Manager has about a quarter more mass (shoulders, belly, arms, legs) and keeps his
  things in the memo fan: the pile stands behind him, the mug stays in the off hand. The
  Stagiair's tray leads his dash in the forward hand. The slam's impact keeps the legs under
  the body.
- `anchors.json` moved by a pixel where the strike hand now reaches further: merge it into
  `enemies.json` again.
`contact_r5.py` writes `docs/images/v0.17/colleagues-r5.png`: per type, left the sheets of
commit 51e2937 (red bar), right the sheets on disk (green bar); poses idle, walk, held tell,
strike, recovery, hit, startled; 3x on the floor colour.

### Round 5, second pass: new heads, turned torsos (`heads.py`, `build.py`)

By Claude (Anthropic, model claude-fable-5-2), 2026-12-24, in code; no image model, no prompt.
- **Heads** (`heads.py`): the seven human types no longer take their head from the old strips.
  Each is a hand-written colour map in a 3/4 view with a skull and a face of its own (Klant:
  jowls under a bald crown, glasses, a scowl; Stagiair: a round face, big eyes, the cap as its
  own layer; Projectmanager: long and narrow, a bun; Scrum Master: a square bearded jaw, a
  headset with a boom; Recruiter: a quiff and a grin; Manager: a broad block of a jaw, slicked
  hair, a size up via `grown`; HR: glasses in red curls). `build.py`'s `Head` reads the map;
  the eye of the pose (the type's possessed eye, angry, shut, wide, flare, plain) and the
  mouths are drawn into the map's eye boxes and mouth point as before.
- **Corruption stages** come from the same map, no longer from the old variant strips: c1 the
  paler skin and a first crack of light down the brow; c2 the grey-green skin, seams across
  the face, the eyes filled with light, short drips from the jaw; c3 the face a violet void
  with six small eyes and long teal and violet tentacles. The old `HEADSPEC`, `align` and the
  strip helpers stay only for the Printer.
- **Torso**: a lean now turns the torso (rows slide, then columns slide about the hips), so
  hems, belts and lapels tilt with the body and the shoulders rise and fall with it; the near
  arm is a touch lighter than the body it lies on.
- `anchors.json` is merged into `themes/b_helpdesk/enemies.json` (`anim.aim` per type).
Not done: the Printer's face panel, per-type strike frames 2 and 3, new idle fidgets.

### Round 5, third pass: bodies with weight, a drawn printer, tells by silhouette (`build.py`, `heads.py`)

By Claude (Anthropic, model claude-fable-5-2), 2026-12-24, in code; no image model, no prompt.
Inputs: the two reviewers' notes on the second pass and the sheets at commit 51e2937.
- **Proportions**: one band per class. Colleagues stand about 2.3 to 2.7 heads tall (heads of
  15 to 19 rows on figures of 40 to 49), the bosses about 2.8 (the Manager's head 24 rows of a
  66 px figure; the `grown` step is no longer used): bigger bodies, not bigger heads.
- **Heads** (`heads.py`): all seven maps redrawn smaller with a third and fourth skin value (`T`
  light, `s` shade, `n` deep under the jaw and in the ear), brows, a lit clump in the hair. The
  Manager has jowls, bags under a heavy lid and a down-turned mouth; HR's hair is six lobes of
  curl with an arc of light each, drawn in the map (the dithered volume behind the head is
  gone). Eye styles fit the smaller boxes; the bosses' open mouths are a size up.
- **Torso** (`torso_shape`, `bend_rows`): rounded shoulders and hem corners, an optional waist
  (`ww`), form light in three values plus one deep edge; a lean now bends the spine over level
  hips (rows slide along a curve, no turn of the columns), scaled per type (`lean_k`). A seat
  block joins the legs; HR's legs leave the hem of her skirt (`leg_top`, `stride_k`); shirt
  cuffs (`cuff`). New details: the Klant's trench coat (belt, two fold shadows), the Scrum
  Master's hoodie (hood, pouch, ribbed hem), the Recruiter's blazer, the Manager's suit (lapels
  with a notch, closed front, pocket, the belly's own shadow, lifted trouser tone), HR's
  cardigan (three values, a fold at the waist) and skirt.
- **Printer**: no longer cut from the old strip. `printer_art` draws it: a dark lid on a light
  body with a shaded side panel and one dark screen with a face (two eyes of light, a crooked
  mouth); the stages are a crack in the glass, a grey-green cast with drips, a violet void with
  eyes and hanging tendrils. The lid swings up as a dark wedge with the scanner's light in the
  gap, the tray is the lid's colour and slides out further; the walk rocks harder on its casters.
- **Animation**: strike smears are crescents 1 to 3 px wide in a light tint of the type's own
  colour (`smear_arc`, `t_arc`); the white star is gone from hit frame 1 (the game draws the
  impact); the recovery frame is a stumble (back heel up, torso over the front foot, one arm
  flailing behind, eyes wide; the Projectmanager's clipboard dropped); slams lift the thing over
  the head with the arms behind it; longer strides, hip shift and hem sway for the
  Projectmanager, the Scrum Master, the Manager and HR. Held tells differ from idle in
  greyscale: the Klant crouches 7 px with his head down and feet wide, the Projectmanager's arm
  is at full stretch overhead, the fan arm is raised behind the shoulder, the Manager's ring
  stance is wider than his fan, the Printer's lid and tray. The Manager's roar throws the head
  back, drops the jaw and flings both arms out; his ring's top memo clears his head.
- A lit edge of the body can no longer fall under the game's glow rule (the Scrum Master's
  sleeve did). `anchors.json` regenerated and merged into `themes/b_helpdesk/enemies.json`.
Not done: per-type follow-through frames, new idle fidgets, tapered limbs (arms are still
straight bars when fully extended).

### Round 8: no shear anywhere, posed bodies (`build.py`, `players.py`, `contact_r5.py`, 24 Dec 2026)

Why: the owner on the round-7 GIFs: the direction is right, but the enemies' slanted "italic"
bodies make no sense. The rig leaned a torso by sliding its rows (`bend_rows`), snapped a head by
shearing it (`tilt`), swung a skirt by sliding its rows (`sway`), rocked the printer by shearing
rows (`rock`) and tipped it by sliding columns (`tip`). All of that is removed; `shear_rows` and
`bend_rows` no longer exist, and `render` / `printer_frame` refuse the old keys.

Method (code only, no image model, no outside reference; concepts only):
- A pose is a body. The feet are placed from the cell's centre and stay planted; the hips travel
  over them (`hipx`) and sink (`bob`, the knees bend by the two-bone legs); the torso is always
  the upright drawn shape on the hips, shorter when it stoops (`drop`) and with a rounded back
  (`hunch`: the top line is drawn as a curve from the high back down to the front shoulder, the
  sides stay upright and the hem level; negative = chest out); `shift` puts the whole torso one
  or two pixels off the hips; the head is placed whole on its neck (`head`), and a neck is drawn
  when the head lifts or reaches. Floor things (`"f"`) stand on the cell's floor, not under the hips.
- The shared moves were redrawn on that: the dash tell sits back into a crouch on the back foot
  with the fists up, the strike drives the hips over a bent front knee with the back leg long on
  its toe; throws step through from the back foot; the slam folds over bent knees with the seat
  going back; the recovery is a stumble (hips past the front foot, back heel up, round back, arms
  out); the hit knocks the hips back over buckling knees with the head thrown back on the neck.
- `gait`: six frames, three a step (contact with the heel striking and the back foot on its toe,
  down with the head a beat behind, passing with the free knee through); the standing foot goes
  back the same distance every frame, the near arm swings against the near leg.
- The printer is a box and stays a box: it walks on its casters (the body comes up, the caster it
  stands on stays on the floor on a longer stem: `plant`), lands with a squash and dust, rebounds.
- Props: the clipboard is upright or drawn lying on its long side (`flat`), the cap has no leaning
  variant; the tray is level in a hand and only a thrown tray is drawn as a sloping board (`pitch`).
- Players: `players.py` used `shear_rows` for a fixed one-pixel chest offset (Mike, Jonathan); it
  now composes two upright blocks (waist on the hips, chest a pixel forward). The output is
  pixel-identical, so the strips and `players-anchors.json` were not rewritten (note: running
  `players.py` today would change some foot anchors, because `build.py`'s leg drawing changed
  after round 4; that drift predates this round and was left alone).
- `anchors.json` regenerated (hands moved) and merged into `themes/b_helpdesk/enemies.json`
  (`anim.aim`, six types). Cells, rows, frame counts and contour colours unchanged.
- `contact_r5.py`: before = commit 9bc2519, nine poses per type (with the walk's three phases)
  -> `docs/images/v0.17/colleagues-r5.png`.
Not done: the legs under the Klant's coat and HR's skirt show little of the walk; arms are still
straight bars at full stretch; the head has no turned or tipped drawing, it only moves on the neck.

### Round 9: readable hits, a recoil, feet, a turn row (`build.py`, `heads.py`, `contact_r5.py`, 24 Dec 2026)

Why: two reviewers on the round-8 build (art about 7.2, animation readability 6.9-7.5, movement
believability about 6.5) with seven sheet-level asks. Method as before: code only (Claude, model
claude-fable-5-2), no image model, no outside reference, concepts only; still no shear anywhere
(`render` and `printer_frame` refuse lean, tilt, sway, rock, tip).

- **Hit (row 4)**: frame 1 is a silhouette of its own: hips knocked back, chest out, the head three
  pixels back past the hips on its neck, both arms flung up and out, the front foot off the floor,
  the carried thing in the flung hand (`hit1` per type). The printer: up on its back caster (`rear`:
  the box keeps upright sides, its floor line is drawn climbing to the front in level steps and
  the casters hang under it), the lid jolted open, a paper scrap flying.
- **Printer strike (rows 3 and 8, frame 1)**: a recoil (two pixels further back than the held tell,
  reared, tray snapped in, lid shut, a puff of paper dust and scraps at the slot); the toner burst
  blows the box flat, wide and off the floor. The feed wind-up rolls back 1, 2, 3 px (was 2, 4, 6)
  so the recoil fits the cell.
- **Walks**: the Klant's coat ends at mid-thigh (skirt 6 -> 3) over darker trousers, so his shoes
  alternate in sight; HR's hem is 2 px shorter and her steps longer (`stride_k` 0.6 -> 0.85, lift 4).
- **Continuity**: the slam's strike frame stays tall (knees giving, arms half way down, the thing
  at the chest, a smear from overhead); the squash, the impact lines and the thing on the floor
  are the follow-through (Scrum Master, HR). The Manager's charge (attack_b 1-2) is a bow: a
  round back whose high point lies behind the shoulders, the head dropped ahead of the hips,
  the arms coming down.
- **Idle**: the Klant's watch arm comes up and out in front of his face and he taps it; the
  Projectmanager raises her clipboard beside her face to read.
- **Clusters**: an inner seam is one dark tone of the part beside it, the same along its run (it
  was a blend, a new colour per pixel); `tidy` gives a lone pixel of shading (rim light, form
  shade, seam) the colour of its neighbours, placed accents stay; a stage-0 idle frame went from
  about 100-160 lone pixels to 50-70 and from 80-110 colours to 40-50. Redrawn by hand: the Manager's lower face, HR's
  curls (lobes with a light and a shade cluster each), the Klant's crown (no spots) and coat
  (lapels, a two-pixel belt, one front edge; no button line).
- **Turn (row 11, 1 frame, frame 0)**: new. Seven front heads drawn as maps (`*_T` in `heads.py`,
  keys `<name>_turn`), a front shoe, the shirt front centred, the printer's front face
  (`printer_art(front=True)`). All stages. Every sheet is now 12 rows high.
- `anchors.json` regenerated; merged into `themes/b_helpdesk/enemies.json` `anim.aim` (only the
  printer's changed). `contact_r5.py`: before = febbbfb, eleven poses (with the fidget and the turn).
Not done: the game does not use row 11 yet (`game/enemy_anim.gd` ROWS has no `turn`); the turn is
one symmetric front pose, not a pair of three-quarter drawings; arms are still straight bars at
full stretch; the head never tips; HR's and the Manager's hit keep a prop near the cell's edge.

### Round 10 (24 Dec 2026, after review rounds 8-9: what blocks an 8)

Model: Claude Fable 5.2 (Claude Code agent), 24 Dec 2026. Method: the same deterministic part rig
(`build.py`, `heads.py`; no image model, no reference images, no repository sprites beyond the
heads already in the rig); every row looked at at 1x, in greyscale and as 4x strips. Nothing is
sheared: `render()` still refuses lean/tilt/sway/rock/tip.

- **Run (row 12, 4 frames, every type; all stages)**: new, `sprint()`. Contact, flight, contact,
  flight: the landing foot flat a little ahead of the hips with the other leg folded up behind;
  then both feet off the floor, the pushing leg long behind on its toe, the other knee driven
  forward, the body 2-3 px higher. The forward drive is drawn (chest block 2 px ahead of the hips,
  round back, front shoulder down, head out in front). Arms bent at the elbow, the near elbow out
  behind and the far fist out in front in the second step; the things clamped tight (tray,
  hourglass, clipboard, phone, the Manager's pile and mug, HR's binder). The Printer scoots nose-up
  on its back caster. Every sheet is now 13 rows high (264 x 832, bosses 336 x 1040).
- **Stride**: `gait()` takes `step`: the standing foot goes back by exactly that many pixels every
  frame (it was 5, 4, 5 for most types); the Stagiair's hand-made scurry likewise (6, 2, -2, -6).
  The bosses' feet are given in sheet pixels (`feet_px`). New `stride.py` measures the feet in the
  drawn sheets by sole colour, refuses a walk that is not constant, and writes `anim.stride` =
  [walk, run] px per frame into `themes/b_helpdesk/enemies.json`: Klant [5, 15], Stagiair [4, 13],
  Projectmanager [5, 15], Scrum Master [5, 15], Printer [3, 6] (caster roll, not measured),
  Recruiter [5, 16], Manager [8, 19], HR [5, 14]. It also merges `anchors.json` into `anim.aim`
  (changed: the Manager's A strike, [22, -43] -> [19, -38]).
- **Death frames 2-3 (row 5)**: `glitch()` rewritten. Frame 2: 3-4 bands of rows slipped 1-2 px,
  the head whole, the outline closed again after the slip, a teal/violet fringe at the ends of
  the slipped bands and a few flakes off the edges. Frame 3: 5-6 bands up to 3 px, two dead scan
  lines inside the body, the plain colleague (same pose, own eyes) in some bands, more flakes.
  `mix_rows` is no longer used for it. Bosses and the printer too (its lid and screen are kept).
- **Volume**: `torso_cut()` draws a tailored torso from a per-type profile (the Manager's suit,
  the Klant's coat): sloping shoulders, the back in under the arm, the belly forward; planes in
  three values. Manager: lit near lapel and shaded far one with notches, the chin's shadow on the
  collar, a pull fold from the button, light on the round of the belly, the belly's shadow,
  sleeve creases in the elbow, the fronts cut away at the hem, a vent. Klant: a leather belt that
  pulls the coat in with gathers above it and its shadow below, a flared skirt, a pocket flap, a
  fold on the near panel that swings with the near leg, a notch where the front laps over, a
  vent; his fists hang bowed out at his sides (a real gap between arm and coat in idle and walk).
  A hanging arm of these two keeps an ink line against the body. The Manager's `attack` frame 0:
  the arm leaves the shoulder swung round to the front and points down the line (arm key `sx`),
  no slab across the chest.
- `contact_r5.py`: before = 3c0988c (round 9), poses with death 2-3 and run contact/flight.

Not done: the game does not use row 12 or `anim.stride` yet (`game/enemy_anim.gd` ROWS has no
`run`); the two steps of a run differ only in which arm and leg is near (with 4 frames there is
no passing pose); short-legged types (Klant, Stagiair, Scrum Master) have a cramped contact
frame; the Manager's left side has the pile where a gap would be; the other five types still
have the plain rounded torso; at full stretch arms are still straight bars.

## Animation pass, round 1 (25-26 Dec 2026, `build.py`, `game/main.gd`)

A pass on motion only, after review round 10 named animation as what held the scores under 8
(walks with weight, costume overlap, hit and death frames). Same cells, rows, frame counts and
contours; still no shear anywhere (no row or column is slid; cloth is added, not moved).

- **Walk** (`gait`, `weight=True`): squash and stretch in whole pixels: the down frame's torso a row
  shorter (`drop` +1), the passing frame's neck a row longer (the head rides up a beat after the
  hips). Overlap: the hands and what the torso carries trail the bob by a pixel (`lag`: up as the
  body drops, down as it rises). A coat's, a jacket's or a skirt's hem swings out at the back
  (`flare`: added cloth pixels at the back edge of the bottom rows, the edge colour and a fold
  shade; most when the body drops; `cloth=1` for the Klant's coat, the Manager's jacket and HR's
  skirt). Only figures with a skirt of 2 rows or more get the flare.
- **Run** (`sprint`): the landing squashes a row, the flight stretches the neck a row, the hem
  flies out behind (2, 3 in the flight), the carried things trail a pixel.
- **Hit** (`HIT`, row 4): redrawn so it no longer reads as the startle: the body is knocked back
  away from the player and folds round the blow (seat back behind the heels, the torso doubled
  over and shorter, the head dropped forward, eyes shut) while the arms trail forward toward the
  blow; the front foot skids; frame 2 half way back with a wince.
- **Death** (row 5, frames 2-3, the human types): the body gives as the AI is pushed out: frame 2
  the knees buckle and the arms drop, frame 3 it sags over bent knees with the head hanging, each
  glitched as before (the head whole, the outline closed); then the plain colleague comes back up.
- **Game** (`game/main.gd`): the walk cycle is a fraction of a whole cycle, so switching between
  the 6-frame walk and the 4-frame run keeps the forward foot, and a colleague that stood, wound up
  or was hit starts again from the contact frame; the drawn turn frame also shows on a run's
  reversal; the player's walk frame follows the ground covered (`PLAYER_STRIDE` px a frame, not
  ticks) and runs backwards while walking away from the aim (a backpedal).
- **Not changed:** the players' drawn walk stays 4 frames: every worn piece, mutation overlay and
  Super Senior strip is a 4-frame strip aligned to it.

## Animation pass, round 2 (26 Dec 2026, after the round-1 reviews: Opus 7.2/7.3/7.0, agy 6.6/7.3/6.9)

- **Hem**: the flare settles on the contact frame and kicks out on the down frame (`0, 2, 1`, the
  coats `0, 2, 2`); HR's pencil skirt has no extra cloth; the Klant's run uses his own coat tails,
  not both; a type that lifts its own chin on the passing frame gets no second lift (HR's neck).
- **The Stagiair's scurry** (his own six frames, not `gait`): the landing squashes a row, the push-off
  stretches the neck, the tray trails the bounce.
- **Death**: what was flung up in the jolt falls in frames 2-3 (+4, then +9 px); the printer sinks
  on its casters with the lid dropping open; frame 4 (the dazed, plain colleague) is half risen out
  of the slump (knees still bent, back round), so it comes back up instead of popping upright;
  frame 6 has a step's bob.
- **Hit**: the Manager's hit no longer flings his near arm up (both trail toward the blow).
- **Players** (`players.py`, then `players_senior.py` and `wear_remap.py` so every worn piece and
  Super Senior strip follows): the arms swing through; on the second contact the far arm is back
  behind the body and the near one hangs forward, the second passing frame has its own arms. Still
  4 frames (the wear rule: idle frames 0-3 reuse walk frames 0 and 1, whose head and hands are
  unchanged). Note: a re-run of `players.py` also takes up the rig's later fixes (a foot a pixel
  off in a few frames); that drift was there before this pass.
- **Game**: a colleague in its hit row faces the shot that landed (the fold and the knock agree);
  the hit's white flash is one tick and the folded key pose 7 ticks (`HIT_F1`, was 4); a walk
  restarts from the contact frame only after 6 ticks standing (no stutter from a tick's push in a
  crowd); the idle is a calm breath with the type's fidget as a beat now and then
  (`IDLE_SEQ`, 12 ticks a step), not the four frames in a loop; the player's first step is the
  contact frame.
- **Trial, off by default** (`game/light_fx.gd`; `--light-fx` or `?lightfx=1` on the Web): in the
  floor's start room the ceiling pools hum and now and then stutter, dust motes drift down through
  the light cones, a small banded pool of light walks with the player. Plain canvas in Godot, not a
  three.js layer (one WebGL context, follows the y-sort and the hit-stop); a few additive sprites
  and at most 56 one-pixel rects a frame. Not measured on a phone yet.

## Animation pass, round 3 (26 Dec 2026, after the round-2 reviews: Opus 7.2/7.0/7.0, agy 6.8/7.3/7.0)

- **The freed colleague was never seen** (Opus): `game/main.gd` `_freed_step` set `z_index = -1`
  once the glitch was over, which put death frames 4-6 (the plain colleague dazed, then walking
  off) under the room floor. It stays at 0 in the y-sorted crowd now, lighter (0.8 grey, 85 %),
  dazed 0.45 s and walking off 0.9 s, fading over the last 0.4 s (`game/enemy_anim.gd`).
- **Death timing**: the glitch frames uneven (`DEATH_GLITCH_AT`: the jolt 0.08 s, the sag to 0.20 s,
  the slump to 0.42 s) so the slump is seen; the flung prop is at the top of its arc in frame 2
  and lies on the floor by the front foot in frame 3.
- **Idle**: idle frame 1 is frame 0 with the chest a row up (`make_sheet`), so the slow breath
  (36 ticks a frame) never pumps an arm; the type's fidget (frames 2-3) runs on a timer of its own
  per colleague, every 4-8 s.
- **HR** (`fitted=True`): the pencil skirt never flares.
- **Players**: on the second contact the near arm swings forward past the body and the far arm
  back behind it.
- **The player seen through a colleague** (`game/ghost.gdshader`): a 1 px outline in the player's
  colour with a 12 % fill, not a flat 45 % body over the colleague's pose and contour.

## Animation pass, round 4 (26 Dec 2026, after the round-3 reviews: Opus 7.1/7.3/7.1, agy 7.3/7.5/7.4)

- **Death**: the flung prop rises 9 px in frame 2 (the top of its arc, clear of the sagging head);
  only the main prop lands, on the floor by the front foot, in frame 3 (a binder or a stack a bit
  higher so it stays in the cell), with a dust tick; frame 4 is a lower dazed crouch, so 3 -> 4
  is a rise.
- **The freed colleague** (`game/main.gd`): lifted and see-through (1.12, 72 %), not a grey
  multiply that made it a dim live colleague; it walks off at 45 units/s (was 70) with a step every
  0.22 s (`game/enemy_anim.gd`).
- **Idle**: a long exhale (frame 0, 80 ticks) and a shorter in-breath (frame 1, 40 ticks).
- **Walk**: the down frame is a pixel wider as it squashes (`puff` +1).
- **Hit**: the Manager's near arm back (it lay across his chest as a flat bar).
- **Contact shadows** under the colleagues 0.62 alpha (was 0.45): the feet plant on the dark floor.
- **The see-through outline** (`game/ghost.gdshader`) only takes opaque pixels: the player's baked
  floor shadow is not outlined.

## Animation pass, round 5 (26 Dec 2026, after the round-4 reviews: Opus 7.5/7.3/7.2, agy 7.2/7.6/7.4, and Mark on the preview)

- **The dropped prop is a thing of the room**: the freed colleague walks off empty-handed (death
  frames 4-6 have no prop in the hand); what it dropped is drawn alone in the sheet's `prop` cell
  (row 11, frame 6; `CONTRACT.md`), flat where it can lie flat (HR's binder on its back, the
  Manager's mug on its side, the tray level), beside the front foot. Death frame 3 no longer has
  it baked in (it was glitched with the body): the game lays the prop on the floor at the landing
  (`game/main.gd` `_drop_prop`), under every character, steady, a little dimmer than the
  colleagues, until the room changes (at most 16 at once). The landing's dust tick is drawn over
  the glitch.
- **No pop where the glitch ends**: each freed sprite has its own rim material; the rim, the
  brightness and the alpha ease from the glitch's look to the calm one over 0.2 s (`CALM_RAMP`).
- **A calmer walk**: every colleague's head travels 3-4 px a cycle (was 5-8): shallower dips, no
  nod on top of the squash (measured from the sheets: Klant 4, Stagiair 3, Scrum Master 4,
  Printer 4, Recruiter 3, Manager 5, HR 3). The Stagiair's scurry is grounded: one foot always on
  the floor, a lean into it, the cups jiggling instead of the body hopping. The Manager's pile and
  HR's binder lost a hand-set bounce that cancelled gait's trailing lag (agy).
- **One stiff walk, on purpose** (Mark, 26 Dec: "Wel kan dit stijf lopen bij 1 character grappig
  zijn"): the Projectmanager walks by the book: knees locked (`stiff`: the legs drawn as straight
  bars, `draw_leg(straight=True)`), the legs swinging like a pair of compasses low over the floor,
  heel striking toe-up, a two-pixel vault over each straight leg; above the belt nothing moves:
  the chest out, the chin up, the near arm flat to her side, the clipboard held square in front
  like a shield. The only figure without overlap, so it reads as her character.
- **Tells over the crowd**: a colleague in its held tell with a colleague or the player standing in
  front of it gets its threat contour drawn again over the crowd (`game/tellghost.gdshader`: only
  the contour pixels, the pulse white as on the sprite; under the front furniture and the effects).
  No z lift (round 3 showed that drew the whole body over the player and the front walls).
- **The see-through player** is ice cyan (`GHOST_TINT`), apart from all six tell colours and the
  warm-white hit flash, with a 6 % fill (was the player's orange and 12 %).
- **The players walk in six frames** (contact, down, passing, twice; `players.py`): the standing
  foot goes back a whole number of pixels every frame (Mike 4, Jonathan 5, Hank 3, Vera 3:
  theme.json characters `stride`, so `main.gd` keeps the feet on the floor per character), the
  body a row down on the down frame and a row up on the passing (2 px of head travel), the arms a
  pendulum widest at the contacts; the near arm stays at the hip going forward (it hangs from the
  back of the torso and lay across the chest as a bar), the far arm swings behind the body. The
  Super Senior strips follow (`players_senior.py`, six frames). The worn pieces have eight frames
  (`wear_remap.py`): the six walk frames and the idle's two breath poses (`IDLE_WEAR` 6, 7, 7, 6),
  so the walk no longer has to keep the idle's hands; a hand keeps its piece through the swing
  (by identity: sorting by x swapped them mid-stride), and a piece in the far hand is cut behind
  the body while that arm is back.
- **After the round-5 reviews** (Opus 7.4/7.0/7.1, agy 7.4/7.6/7.5): the Projectmanager's clipboard
  held square in front of her chest like a shield (both hands under it), a 3 px vault, the locked
  free leg higher at the passing; a contact shadow under every dropped prop, which is brighter
  (0.94, was 0.84); the Stagiair's dropped tray has its two cups lying beside it; a freed colleague
  still walking off no longer carries over into the next room; the see-through player also shows
  behind a boss (bounds by the colleague's cell).
- **Light overlay**: unchanged, off.

## Round 6: a pause menu, a title screen, our own boot splash (26 Dec 2026, Mark's mail 11:17: "geen manier om terug te gaan naar main menu ... een vervanging nodig voor het godot scherm. Een titelscreen dus. De artstyle wat er allemaal in de game zit.")

- **Pause menu** (`game/pause_menu.gd`): Esc, the pad's Start or Back, or on touch a tap on the
  invoice slip (it opened the settings; now it carries a pause sign in its top right corner, and the
  settings are a line of the pause menu: a separate button under the band collided with the floor's
  ticker) open a "Koffiepauze" panel over the frozen room: Verder spelen, Nieuwe run, Karakterblad,
  Instellingen, Terug naar hoofdmenu. A new run and the main menu ask first while a run is going
  ("Deze run gaat verloren. Je dossier, prestaties en ontgrendelingen blijven bewaard."); before
  the run starts they go at once. The settings and the character sheet open over the pause menu and
  close back to it. The settings' old "back to the main menu" line goes through the same question.
  O still opens the settings directly, Tab the sheet, R a new run; the pad's Start no longer starts
  a new run (that is the pause menu's Nieuwe run now). Nothing is lost that was saved: the file's
  counters, achievements and unlocks are written as they are earned (`to_title` saves once more).
- **Title screen** (`game/title_menu.gd` `_title`, theme.json `title`): the office after hours,
  drawn from the game's own sprites: the night skyline through a window (towers and lit windows
  from a fixed hash, a few switching on and off), the coffee machine, cooler, plant and copier of
  the rooms, the six colleagues and the two bosses possessed (their v0.17 idle rows at ~6 fps, each
  on its own beat, the eyes' glow breathing), the four player characters in front in their idle
  breath with a blink, two a side facing the middle. The name is a logo (`THEME_LOGO`, three lines
  in the string tables): the first line small, the rest in the player's orange with an ink outline
  and a two-pixel extrusion, a teal power symbol beside it; every 9 s it switches off for a blink
  (the symbol red) and comes back with a short bright flash: the game's name as its idle
  animation. The menu: Doorgaan (the file used last, with its number and character under the
  plate), Start (the three files), Instellingen, Credits, and Uitklokken (quit) on a desktop
  build only. Any key no longer starts; the menu has the focus. Credits list the maker, the fonts
  (SIL OFL 1.1) and the engine's MIT notice, with the four players walking across the carpet.
  Concepts only: our own composition from the repository's sprites, nothing generated for it.
- **Boot splash and icon** (`art/brand/build.py` -> `game/brand/splash.png`, `icon.png`;
  project.godot `application/boot_splash/*`, `config/icon`): an office CRT with the power symbol
  on its screen (style A: ink outline, three-value planes, no text), centred on the game's own
  background colour `#14121C` (= the clear colour, so splash, loading page and first frame are one
  colour), 480x270 scaled by whole pixels without filtering; the Web build's loading bar in the
  player's orange (export_presets.cfg head_include). The icon (32x32, saved at 128) is the
  emblem's screen alone so it reads as a favicon. No engine logo anywhere.
- Tests: `tests/unit/test_v17_menus.gd` (the pause machine, Esc/Start/touch in the game, the
  question, the settings and the sheet over the pause menu, the room waiting, the counters kept;
  the title's lines; the splash settings), `test_v12_menu.gd` updated for the title's menu.
- Screenshots: `--show-title`, `--show-credits`, `--show-pause[=title|restart|touch|touch-button]`.
- **After the reviews** (agy 6/5/5/5 overall 5, Opus 6.5/5/6/5 overall 5.5 for title/pause/splash/code):
  the character sheet opened from the pause menu now works on touch (a tap turns the page, closes
  after the last), the pad (A/RB/right next, LB/left back, B/Back/Start close) and the mouse (it took
  keys only: a soft-lock); a button still held when a menu closes is no press in the room (A on
  Verder spelen bought a shop item); the pad's Start on the run's first screen starts the run; Esc,
  P and the pad open the pause, the left stick steps through it, F11 works in it, Tab/O wait for the
  question; the main menu gets a fresh floor-1 room behind it (no boss music, no shake carried
  over); a hit-stop or shake is cleared when the pause opens; the banners, notes and barks wait
  while paused; the run pauses itself on focus loss; a new run saves first; no question once the
  player is down. The pause menu: the two lines that end the run under a divider, mouse hover,
  "Annuleren" instead of "Nee, verder", a readable unpicked answer, its own keys line, a lighter
  header, the floor line in the language of the moment, the keys hint with its three-space gaps.
  The title: the window lower so the tagline stands on the wall, the sky behind the logo calm
  (darker towers, no lit windows there; the skyline drawn once into a texture), the power symbol
  centred with its line, the tubes' stepped light cones and pools (two warm pools where the four
  stand), a vignette, pixel-ellipse contact shadows, the cast spaced in a back and a front row
  (cooler and copier gone), a wider menu plate with 19 px lines, the bar centred on the text, hover;
  the logo's joke is now an office power cut: 0.42 s with the logo, the tubes and the colleagues'
  eyes out, first after 3.6 s, then every 9 s. Continue falls back to the first filled file when the
  last one was shredded. Credits on a plate, the licence lines bright, a keys line, a second page
  with the engine's licence text (Engine.get_license_text). The splash's emblem at 2x.
- **After the round-2 reviews** (Opus 7.5/7.5/6.5/7.5, overall 7.5; agy 8/7.5/6.5/7.5, overall 7.5): the
  left stick held while walking no longer steps the pause cursor (a step needs neutral first); a
  finger resting on the screen no longer keeps the room's controls latched after resume, and a
  finger that slid on the menu owns no stick; the tap on the hearts that closes the sheet does not
  reopen it; the pad's left/right change the achievements' category on page 3; the cooler cannot
  take a press held from the menu; the settings' main-menu line goes straight back once the player
  is down; the mouse picks a line only when it really moves. The question's unpicked answer is an
  outline only; its keys line sits flush under it and the pause hint behind it is gone. The power
  cut darkens the whole office (the city stays lit), the right tube's flicker takes its light
  cone with it. Credits: the thanks line clear of the walkers, the licence page with the engine's
  third-party parts (Engine.get_copyright_info) and real paragraph gaps. Splash: no floating bar
  under the foot; the Web splash drawn pixelated.
- **After the round-3 review** (Opus 8/8/6.5/8, overall 8): the licence page scrolls (up/down, Enter
  a screenful on, arrows mark more above or below), so the engine's third-party list is no longer
  cut off; the credits' keys line under the walkers. `--show-licences` for screenshots.

## The R&D floor (floor 15, 27 Dec 2026): five new types, a room look, props, shots, an NPC

- **Provenance.** Model: Claude (claude-opus-5-5, Claude Code session), 2026-12-27. No image model,
  no prompt-to-image step, no reference images: everything is drawn by deterministic code (Pillow +
  numpy; the only random draws use fixed seeds). The design is `docs/plans/lore-q3.md` sections 4
  and 6.1. Repository art used as a base: the server look's room shell (`room/server/*.png`, as it
  is after the style pass) for `room/lab/`, the hazard cart of `props/tower.png` (its rows 30-47)
  under the test rig, and the drawing function of `art/projectiles-v13/build.py`.
- **Run** (in this order; each from `/tmp`):
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/build.py` (all sheets; or
  `build.py --only de-onderzoeker,de-synergie,de-ethicus,de-prototype,boss-buddy,boss-buddy-cracked`),
  then `uv run --quiet --with pillow --with numpy python <repo>/art/v017/rnd_extras.py [summary.json]`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/rnd_check.py <out dir>` (check images),
  `uv run --quiet --with pillow python <repo>/art/projectiles-rnd/build.py`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/rnd-room/build.py`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/rnd-props/build.py`.
- **How it joins the rig.** `rnd.py` (the three humans, their held things and aimed objects) and
  `rnd_machines.py` (the Prototype and B.U.D.D.Y.) import `build` and are imported at the end of
  `build.py`, which adds their entries to `TYPES` after `CHECK_TYPES` (so `check.png` still shows
  the first eight, byte for byte). `build.py` got four hooks that change nothing for the first
  eight: `arm_hook` / `leg_hook` on a `Char` (the Synergy's two-coloured sleeves and legs, its two
  shoes), a `frame` method on a machine type (drawn like the printer, with two `sag` poses for its
  death), `AIM_EXTRA` for new aimed objects, and `--only`. A full run leaves every existing PNG
  byte-identical (checked with `git status`).
- **The types** (stages 0 and 3, like the bosses; every sheet 13 rows):
  - `de-onderzoeker` (The Researcher, 44 x 64): slim, a knee-length lab coat over a violet shirt,
    violet cuffs, safety goggles pushed up on the forehead, a violet lanyard and badge, a clipboard.
    A = an underarm lob of a round-bottomed flask (aim cell `flask`), B = a fan of results pages
    (`pages3`). Idle: pushes the goggles up, writes on the board.
  - `de-synergie` (The Synergy, 44 x 64): one jacket of two departments, the near half sea-green,
    the far half violet with a seam between; the hair dark behind and bleached in front; two
    lanyards and badges; a green trouser leg with a white sneaker, a violet one with a loafer (the
    soles one colour, so stride.py can measure); red tape trailing from the near wrist (snapped
    short once freed). A = a fan of memos (`memos`), B = an aimed slide (`slide`). Idle: shakes
    its own hand, points both ways at once.
  - `de-ethicus` (The Ethics Board, 44 x 64): a bald older man with grey sides and round glasses,
    a burgundy cardigan over a cream shirt and green tie, a rubber stamp the size of his head.
    A = rally: breathes on the stamp, holds it high, stamps the air (a green tick, a pictogram);
    B = a fan of envelopes (`envelopes3`).
  - `de-prototype` (the Prototype, 44 x 64): an office-chair base on its casters, a gas-lift column
    with duct tape, the seat as its body, a beige monitor head with a face of light, a yellow
    sticker with a rocket pictogram, two clamp arms. A = dash (the wheels spin in place with dust
    and squeal lines, it sits back, then leans hard forward), B = slam (it squats on its gas lift,
    springs up with the casters dangling, lands with the monitor jolting down).
  - `boss-buddy` (B.U.D.D.Y. 2.0, 56 x 80): a rolling kiosk with a blue header, a big screen with
    a yellow clip-art smiley, a paper slot, a speaker grille, a blank yellow sticky note. A = the
    prompt-card fan (the screen tips forward on its hinge; aim cell `prompts5` at the screen's front
    edge), B = summon (the slot flashes, a receipt rolls out, two receipt bots hop off), C = the
    rush (red lock tabs on the casters, it tips forward, then goes). On stage 3 the smiley stays
    (the screen behind it a violet void, a third eye on its brow), so the boss reads as itself on
    the floor that uses stage 3. `boss-buddy-cracked` (stages 0 and 3): the same animation with a
    cracked screen, a lopsided smile, a loading ring for one eye and a thin smoke wisp.
- **Extras** (`rnd_extras.py`): the 4-frame fallback walk strips `characters/<base>.png` and
  `-c3.png` (walk frames 0, 2, 3, 5 of the sheet, the sheet's cell size), the NPC strip
  `characters/npc-hoofd-rnd.png` (the Head of R&D: grey hair, a lab coat over a turtleneck, a
  coffee mug, a guilty glance; 4 frames of 43 x 61 like `npc-kantine.png`, drawn by the same part
  rig with a head a size up, never possessed), and the strides: Researcher [5, 14], Synergy
  [5, 15], Ethics Board [4, 13], the two machines [3, 6] (they roll, as the printer).
- **Other files**: `art/projectiles-rnd/build.py` (shots `e-flask` circle, `e-results`,
  `e-envelope`, `e-prompt` card; the Synergy reuses `e-memo` and `e-results`), `art/rnd-room/build.py`
  (`room/lab/`: the server shell in violet, cable trays, whiteboards of scribbles and a Gantt chart
  bending into a circle, the containment stripe ring on base-2, violet glow under the doors),
  `art/rnd-props/build.py` (`testrig*`, `vent*`, `journal*`). Each script's docstring repeats its
  provenance.
- **Known limits.** B.U.D.D.Y.'s phase-2 shots (`buddy_spinner`, `buddy_citations`) are tell kind
  `shot` and play row set A; the lean of a rigid box is drawn as the printer's is (the floor line
  climbs, casters lift), never by rotating it. The NPC is in the rig's style (the other canteen
  hosts are older strips), a little shorter than `npc-kantine.png`'s figure.

### R&D fix round (27 Dec 2026, after agy's review of the in-game screenshots)

Same provenance (claude-opus-5-5, no image model, no reference images); same run commands.
- **Stage 3 on the violet lab floor**: every new type's c3 sheet gets a finishing pass (`rnd.finish`,
  called through a `post` hook in `build.main()` that no older type has): dark midtones lifted a step
  and a 1 px light rim on the top-left edges, ink, tell contours and possessed teal left alone, no
  pixel crossing the glow rule. The c3 heads of the three humans keep their identity: three short
  tentacles instead of six long ones (`tent_n`, `tent_len` in heads.py), the Researcher's goggles
  and the Ethics Board's glasses (now gold wire) kept out of the void (`face_letters`). The
  Prototype keeps its own expressive screen face on c3 (a violet void behind it, a third eye).
- **B.U.D.D.Y. phase 2** (`boss-buddy-cracked`): a red warning screen, a burst of double-line cracks
  from an impact with a ring and a shard knocked darker, the clip-art face amber with a scowl, a
  frown and a big loading ring for one eye, the side panel hanging open on coloured wires with
  sparks, a thick smoke wisp, the sticky note half off.
- **B.U.D.D.Y. poses**: the kiosk stays upright and level, as the printer does (Mark's round-8 call:
  nothing leans or slants; a whole-box rotation was tried and taken out). The prompt fan squats it onto
  its casters and pushes the screen forward out of its housing (the cards come out of the screen); the
  print swells it a pixel or two and pours the receipt down the front and out along the floor; the
  rush locks the wheels with sparks, drops the box two pixels into a squat, then shoves it forward
  with speed lines and dust.
- **Strips' rim rule** (tests/unit/test_v14_art.gd): no frame of a new characters/ strip touches its
  side edges; the Synergy's tape is 7 px and never comes closer than 2 px to a cell side, and
  `rnd_extras.py` refuses to write a strip that breaks the rule.
- **Researcher**: a glowing flask (violet specks round it) in her near hand in idle, walk and run.
- **Synergy**: A (`syn_memo`) spreads both arms wide with two memos in each hand (aim cell `memos4`,
  four memos); B (`syn_aimed`) is a tight one-handed point and a flick off a straight arm.

### Art fix round 2 and Nyarlathotep (27 Dec 2026)

- **Provenance.** Model: Claude (claude-opus-5-5, Claude Code session), 2026-12-27. No image model, no
  reference images: everything is drawn by deterministic code (Pillow + numpy; the only random draws are
  the death glitch's fixed seeds). Design: `docs/plans/lore-q3.md` 6.1 and 6.2. Repository code reused:
  the v0.17 rig (`build.py`), `rnd.finish` for stage 3, `art/items-v15n/build.py`'s icon render and check.
- **Run** (each from `/tmp`, one at a time):
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/build.py` (or `--only boss-buddy,boss-buddy-cracked,de-synergie,de-onderzoeker,boss-nyarl-lean,boss-nyarl-team,boss-nyarl-candour,boss-nyarl-digital,boss-nyarl-unmasked`),
  then `uv run --quiet --with pillow --with numpy python <repo>/art/v017/rnd_extras.py`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/nyarl_extras.py [summary.json]`,
  `uv run --quiet --with pillow python <repo>/art/projectiles-rnd/build.py`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/nyarl_check.py <out dir>` (check images).
- **B.U.D.D.Y. 2.0**: both sheets have 17 rows (0-12 as before; 13-14 set D, 15-16 set E). D, the loading
  spinner: the face gives way to one big ring of twelve dashes with a bright head running round it and the
  teal eye in its hub (backed by a dark disc on the cracked glass), the kiosk gathers, stretches tall and
  hums, upright; then hollow rings fly off the screen. E, the citations: the screen scrolls a column of
  source documents past a scroll bar, a sidebar of reference cards slides out of its front edge, the kiosk
  swells; then the references leave as crosses.
- **De Synergie**: its violet half is a light lavender (each violet lifted 45 % to white; the sea-green
  half maps back through the old violet, so the green is unchanged), and it holds a chunky red tape
  dispenser in both hands (a weighted base, the roll proud on top, a chrome cutter), the red tape
  trailing off the roll; in its two moves the far hand keeps it. The dropped prop is the dispenser.
  (This also ends a leak: the old tape was appended to the shared `RECOVER` pose, so the Ethics Board's
  two recovery frames showed 66 px of stray red tape; `de-ethicus*.png` changed by exactly that.)
- **De Onderzoeker**: the held flask, its aim cell and `projectiles/e-flask.png` are acid green with a
  light core (still the circle family, 11 x 11, ink outline, white core).
- **Nyarlathotep** (`nyarl.py`, `nyarl_extras.py`): five 13-row sheets of 56 x 80, stages 0 and 3
  (`boss-nyarl-lean|team|candour|digital|unmasked`), `boss-nyarl-digital-aim.png` (aim cell `ldiamond3`),
  walk strips `characters/boss-nyarl*.png`, `props/nyarl-bulge.png` (4 x 40 x 24), `props/audience.png`
  (3 x 3 cells of 32 x 36), `props/icon-duizendste-masker.png`, shots `e-gantt`, `e-venn`, `e-chevron`,
  `e-ldiamond`, `e-crescent`. Stride [8, 19] on every sheet. Hooks added to `build.py`, inert for every
  older type: `hand_skin`, `head_name`, `nohead`, `frame_hook` (his sinking and rising), `GLOW_THINGS`
  (a mask's eyeholes keep the possessed teal), `death_poses` / `prop_pose`, rows 13-16 in `ROWS`/`SETS`.
- **Known limits.** Stage 0 and stage 3 differ only by `rnd.finish` (he is the same thing on every floor).
  The Lean A sweep has no aim cell (the Gantt wall is not thrown from the hand). Some tells take the mask
  away from the face (the clap, the spread arms, the stand overhead) and show the starfield.

### Art round 4: Nyarlathotep readable, the Town Hall's furniture (27 Dec 2026)

- **Provenance.** Model: Claude (claude-opus-5-5, Claude Code session), 2026-12-27. No image model, no
  reference images: deterministic code (Pillow + numpy; the starfield slide's specks use a fixed seed). After the
  in-game review ("dark-indigo suit melting into dark-purple carpet", "tiny masks that fail to differentiate
  phases", "unreadable stick/mic-stand props", "premature starfield reveal during Phase 2 summon", arena 3.5/10).
- **Run** (each from `/tmp`, one at a time):
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/build.py --only boss-nyarl-lean,boss-nyarl-team,boss-nyarl-candour,boss-nyarl-digital,boss-nyarl-unmasked`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/nyarl-props/build.py`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/nyarl_extras.py [summary.json]`,
  `uv run --quiet --with pillow --with numpy python <repo>/art/v017/nyarl_check.py <out dir> [--all]` (writes
  `art4-check-*.png` and counts any starfield pixel shown before the unmasked phase: none).
- **Suit**: a value step lighter (jacket `#545482`, trousers `#4e4e78`) and a 1 px cool lilac rim inside the outer
  ink (`#c4b8fa` on the top and left edges, `#867cc4` on the right ones) on jacket, sleeves, trousers, hair and
  headset (`nyarl.rim_pass`, the sheets' `post`; stage 3 gets `rnd.finish` first). Ink line kept.
- **Masks** (15-21 px, each its own silhouette and colour block, held before the face on a 2 px brass stick): Lean a
  white oval with a big green up-arrow; Team a round gold disc in six wedges with dark seams; Candour an angular
  terracotta shield, cracked, with a keyhole mouth; Digital a wide chrome visor-mask with a teal and violet band
  (a scan runs along it). Unmasked: the starfield face.
- **No early starfield**: before the unmasked phase the mask stays on the face in every frame (the clap, the mic
  stand overhead, the roar, the bow, hits); under a mask the head has no starfield at all (`nyarl_m` heads: a
  shadow under the hair). Only the death's jolt (the mask flies) and the unmasked sheet show the stars.
- **Props in hand**: the mic stand's pole is 2 px chrome with a dark foot and mic; the pointer is 2 px with a dark
  grip; the talking stick a lighter wood with brighter bands.
- **Team B is the rally** (moves now `nyarl_volunteers` "", `nyarl_rally` "_b", `nyarl_crawl` "_c"; tell
  `soft`): the talking stick raised high in the near hand, the far hand out in front, palm forward, the mask still
  on its stick before the face; then the stick pumped with a burst of gold. A is the two-clap summon as before.
- **Arena** (`art/nyarl-props/build.py`, drawn in plain colours and put through `style_pass.furniture` with the
  slate line; only the small lights and the slides are added after it; no text anywhere): `props/av-rack.png`
  (22 x 52: patch panel and leads, switch and server with status lights, an amplifier with knobs and a meter, a
  vent grille, a cable loop, on a plinth), `props/projector.png` (96 x 40, a pull-down screen: housing, black
  border, bottom bar and pull tab; lit, empty) and `props/projector-0.png` to `-4.png` (the same screen with a
  slide: Lean's green arrow over rising bars, Team's gold pie, Candour's cracked keyhole shield, Digital's visor
  band on scan lines, Unmasked's starfield), `props/stage-lip.png` (32 x 12, tileable: the stage's top edge with
  a lilac nosing, the front face in panels with an amber step light every 32 px, a half-transparent shadow row).
- **Hall, art round 5** (`art/nyarl-props/hall.py`; drawn by Claude claude-opus-5-5, 27 Dec 2026, as code: no image
  model, no reference images, one fixed seed; run `cd /tmp && uv run --quiet --with pillow --with numpy python
  <abs path>/art/nyarl-props/hall.py [check dir]`, which also writes `art5-check-*.png`): `props/audience-react.png`
  (224 x 108, the audience's 3 rows in 32 x 36 cells, chair pixel for pixel as in `audience.png`; columns 0-1 a hand
  up waving, 2-3 panic with a 1 px jolt in B, 4-5 cheer and clap, 6 the empty seat with desk, laptop, mug and a
  fallen sheet), `props/nyarl-mantle.png` (4 frames of 104 x 72, behind the unmasked sprite, bottom row at his feet:
  a torn starfield cloak with a ragged collar and tendrils, only their tips move), `props/stage-light.png` (80 x 28,
  white, alpha 0.45 / 0.30 / 0.15 / 0 in Bayer-dithered bands, tinted by the game), `props/hall-curtain.png`
  (32 x 42, tileable: plum velvet folds, a valance with swags and gold tassels, gold trim on top, a 2-row shadow).
- **Unchanged**: anchors, strides ([8, 19] on every sheet), the aim strip, the bulge, the audience, the icon.
- **Known limits.** Stage 0 and 3 still differ only by `rnd.finish`. The digital charge frames hold the visor 3 px
  back so it stays in the cell. The rack's lights are one still image (a blink would need frames or a shader).

### The Hold Queue (floor 16, 27 Dec 2026): a room look, the queue sign, the waiting room, the host

- **Hold Queue art** (`art/queue-room/build.py`; drawn by Claude claude-opus-5-5, 27 Dec 2026, as code: no image
  model, no prompt-to-image step, no reference images, fixed seeds, a second run gives the same bytes; run
  `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/build.py [check dir]`,
  which also writes `floor-check-base*.png` and `q16-check-*.png`). Design: `docs/plans/lore-q3.md` sections 5 and 2.2-2.4. Repository art
  used as a base: the per-pixel median of `room/lab/base*.png` for the shell (HUD band, side walls, the dark rows
  under the floor; the median drops the floor cables that ran into the side walls) and the layout of
  `room/lab/front-wall.png`. `room/queue/base.png`, `base-1.png`, `base-2.png` (480 x 270): the back wall band a
  dark nebula wall (dithered violet, magenta and blue clouds, stars, a faint dotted grid, one flat "held line"
  with a small blip every 64 px); the floor institutional waiting-room vinyl (re-floored 27 Dec 2026 after review:
  the first version, a dark rust carpet over the void with torn gaps, "reads like a cave rather than a waiting
  room"): wall to wall over the whole walkable rectangle, no void and no gaps inside the walls (the void shows only
  in the back wall band and beyond the walls), large 24 px tiles in a cool cream and grey-blue checker (field luma
  ~0.59 against the carpet's ~0.165) with fine chips, a one pixel seam and a slight per-tile tone, a slate border
  band 8 px wide along every wall with a darker cove and a light inlay stripe, heel scuffs, and worn paths between
  the doors where the wax is walked off (duller, lower contrast); pink 8 px enemy dots stay clear on it by hue
  and saturation (pink luma ~0.46), checked in `floor-check-mock*.png`; fragments of
  earlier floors float in front of the nebula wall, each on a broken slab of its own floor (the helpdesk desk and
  monitor on grey-blue tile, HR's plant on wood, a boardroom chair on parquet, the roof's dish on gravel) with a
  violet halo, never behind the back door. Per base other fragments and places and more wear: base two faint
  paths and a few scuffs; base-1 two worn paths, more scuffs, two dried cup rings, one chipped tile corner; base-2
  three paths, the most scuffs, two rings, two chipped corners and one replaced tile in a newer, yellower cream. `room/queue/front-wall.png`
  (480 x 6, the file name the game loads for a look). `props/queue-sign.png` (72 x 22: a dark LCD in a thin beige
  frame on two short chains, a small power LED; the clear area for the game's text is x 4-67, y 7-18, 64 x 12, one
  flat colour), `props/queue-magazines.png` (20 x 10, four faded magazines, no letters), `props/queue-plant.png`
  (16 x 22, a dying plant in a beige pot, two fallen leaves), `characters/npc-piper.png` (172 x 61, 4 frames of
  43 x 61 like `npc-hoofd-rnd.png`: a hold-music speaker on a tripod with a face on its grille, a paper cup on a
  gooseneck arm, panpipes hung on the pole, his own plug pulled; idle, a sideways look, a sip, a hum with a small
  note pictogram; no possessed-teal pixels).
- **Queue architecture** (`art/queue-room/props.py`; drawn by Claude claude-opus-5-5, 27 Dec 2026, as code: no
  image model, no prompt-to-image step, no reference images, no random draws, a second run gives the same bytes; run
  `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/props.py [check dir]`,
  which also writes `arch-check-*.png`). It imports `build.py` for the helpers and the ink; the frame, chains and
  LCD colours are `props/queue-sign.png`'s. Reviewers read the Hold Queue as a generic office; these give it queue
  architecture. Template props at screen scale (half of world units, bottom centre on the foot point), like
  `room/workstation.png`: `room/queue-belt.png` (124 x 22: three chrome stanchions on round bases at the two ends
  and the centre, a retractable dark blue belt with a lighter top edge between their heads, sagging 1 px mid-span;
  for a 248 world-unit wide obstacle; the foot, bottom centre (62, 22), is the bottom of the centre post's base,
  16 px under the belt's lower edge, the belt rows y 3-6), `room/queue-chairs.png` (84 x 30: four joined plastic
  chairs on one steel beam with T-legs, faded teal shells and one replaced in faded orange, armrests between them),
  `room/queue-dispenser.png` (18 x 34: a take-a-number dispenser on a chrome pole, a red housing, a paper ticket
  hanging from its slot, no digits). `props/now-serving.png` (104 x 31: queue-sign's beige frame and two chains,
  two blank dark LCD panels stacked; their clear areas, one flat colour each for the game's text, are x 4-99,
  y 6-15 and x 4-99, y 19-28, both 96 x 10). `room/queue-counter.png` (72 x 34, added 27 Dec 2026 with the vinyl
  floor: the service window at the head of the queue, 3/4 from the front: a beige desk front in three panels over
  a dark plinth, its top with a stack of forms and a small brass bell, a two-pane glass window in an aluminium
  frame on the top's back edge with a narrow dark slot at its foot, an unlit round "next" lamp on the frame, no
  text; foot bottom centre (36, 34)). The belt was checked on the light floor and kept unchanged (the dark blue
  belt reads more strongly on it). `floor-check-mock*.png`: a switchback of three belt rows leading up to the
  counter, chairs, enemies, pink dots and real enemy shots on base and base-2.
- **The Centre's hall** (`art/queue-room/hall.py`; drawn by Claude claude-opus-5-5, 27 Dec 2026, as code: no image
  model, no reference images, fixed seeds, a second run gives the same bytes; run
  `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/hall.py [check dir]`, which
  also writes `hall-check-*.png`). It imports `build.py` for the shell (the same lab-base median), the nebula wall
  and the helpers, so the HUD band, side walls, back wall foot and playable rectangle are pixel-identical to
  `room/queue/base.png` outside the floor and the wall band. `room/queue/hall.png` (480 x 270, the arena base for
  Rack 0): the nebula wall (seed 3) dimmed to ~60 %, no fragments, a rail along its foot with a row of 2 x 2 dead
  status LEDs (none behind the back door); the floor a dark raised computer-room floor (16 px grey-blue tiles on the
  carpet grid with a bevel and dark seams, ~10 % perforated vent tiles, five lifted corners leaking violet, dithered
  violet void light in the seams, luma ~0.14 against the carpet's ~0.165); six root-like cable trunks with branches
  from under Rack 0 (screen ~240, 130) to the side walls, the back wall and the front, dark and low in contrast;
  four soft lighter round spots at the pipers' places (screen 60/420 x 75/220); the void along the sides and the
  front (ragged, now and then a whole edge tile gone), the tiles' 2 px cut edge and their pedestals going down into
  it; tongues to the four doors.

## Azathoth's room (lore phase, 27 Dec 2026)

Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code: no image model, no reference images, no repository sprites
used except the v0.17 rig (build.py: `make_sheet`, `render`, `glitch`, `contour`, `fit`), `rnd.finish` for stage 3,
the v13 projectile palette and drawer (`art/projectiles-v13/build.py`) and, in the check mock only, the server-room
floor (`room/server/base.png`, `front-wall.png`) and the player strip `characters/speler.png`. Deterministic (the
only random draws are build.py's seeded death glitch and a fixed-seed starfield). No text, letter or digit in any
image; nothing sheared, leaned, tilted or turned: every move is a frame swap or a small translation.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/azathoth.py [boss.json]
    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/azathoth_adds.py [adds.json]
    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/azathoth_check.py <out dir>
      (the check wants boss.json and adds.json in <out dir> as azat-boss.json / azat-adds.json; writes
       azat-check-*.png, a 480 x 270 room mock and azat-art.json with cells, anchors, sets and sizes)

- **Azathoth, "Rack 0"** (`azathoth.py`), cell **96 x 112**, 17 rows (576 x 1904): a beige 1978 mainframe cabinet
  seen three-quarter (its left side a darker strip with vent slits), a big round milky status lamp as its blind eye
  between two banks of indicator lamps, a 70s orange stripe, two tape reels behind smoked glass, a middle door with
  vents, a lower door, a kick plinth with a floor-socket hatch, cables from its foot to holes in the floor on the left
  and a loose cable with a plug on the right. `boss-azathoth` dozing (lamp dim, reels slow), `-awake` (the middle
  door swung open on a violet starfield, reels fast, lamp bright), `-clamped` (awake plus B.U.D.D.Y. 2.0's teal
  brackets on the four corners and a small teal progress bar on top, no digits; the teal kept under the game's glow
  rule). Sets: A "heard you" (a 2-3 px jerk sideways with streaks behind, the lamp's glow slides to the side, the
  reels whirl, a cassette-click flash; attack: the lamp flares), B the snore (a 1-2 px rattle, the vents glow, packets
  puff out), C callers (the hatch opens, a coiled phone cord comes up ringing), D the cable whip (the loose cable
  rises from its foot, slams along the floor), E the closing ring (the lamp pulses in rings). Walk = idle with a hum;
  no run. Death: all lamps flash, the lower door drops open on a beige rocker switch (a drawn power pictogram, no
  letters, its pilot lit), the lamp goes out. Stage 3: a cooler grey-violet beige, a void behind the glass, violet in
  the seams and cables, a possessed teal glow in the lamp. `characters/boss-azathoth(-c3).png`: the 4 idle frames.
- **Adds** (`azathoth_adds.py`), 13 rows, each with -c3 and a 4-frame `characters/` strip: `de-piper` 32 x 56 (a beige
  speaker on a chrome pole with a tripod, a faint face on the grille; the cone pulses, swells, puffs; death: it sags
  2 px, the face goes dark, a spark), `de-autopiper` 32 x 32 (a teal drone with rotors, a screen face and a gold chime
  bell; it bobs; the chime rings in pixel arcs inside the cell), `de-caller` 44 x 64 (a pale colleague on the rig, its
  own head map, a violet phone receiver at its ear, a slow weary walk, A lunges the receiver; the sheet then made
  translucent: body alpha 0.6, ink 0.9, eyes and receiver solid). Measured caller stride [3, 12].
- **Props**: `props/kpi-tile.png` (4 x 24 x 18, the sparkline climbs), `props/power-switch.png` (2 x 32 x 28, ON lit
  / OFF dark), `props/icon-power-button.png` (16 x 16). **Shots**: `projectiles/e-note` 9 x 9, `e-packet` 8 x 8,
  `e-bigdiamond` 13 x 13 (a pink ring round a white core, unlike e-diamond and e-ldiamond), `e-eqbar` 6 x 14,
  `e-static` 9 x 9.

### Azathoth as the blind idiot god (lore §22, 27 Dec 2026)

Mark's call: "Azathoth must be a cosmic horror, not a mainframe. It may have taken over the mainframe in its sleep.
Azathoth is the idiot god." Drawn by Claude (claude-opus-5-5), 27 Dec 2026, as code in the same scripts
(`azathoth.py`: the phase sheets; `azathoth_adds.py`: the props); no image model, no reference images, no later or
modern design of the god used or imitated. The concept comes from H. P. Lovecraft's public-domain texts only: "the
blind idiot god Azathoth, Lord of All Things, encircled by his flopping horde of mindless and amorphous dancers, and
lulled by the thin monotonous piping of a daemoniac flute held in nameless paws" (*The Haunter of the Dark*) and "that
last amorphous blight of nethermost confusion which blasphemes and bubbles at the centre of all infinity" (*The
Dream-Quest of Unknown Kadath*). So the god is a formless, bubbling, blind mass of void and stars; Rack 0 is only the
vessel he seeped into in his sleep. All-ages: no gore, no teeth, no eyes
(blind: since the second pass nothing pale, only dim sealed folds). No text or
digits; nothing tilted or turned. Deterministic: the textures are integer hashes and fixed-seed value noise, a second
run gives the same bytes. Cells and row layouts unchanged (96 x 112, 17 rows, 576 x 1904), so the game data holds.

    cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/azathoth_check.py <out dir> --cosmic
      (cosmic-check-<sheet>.png, cosmic-check-props.png, cosmic-check-hall.png and -2x: the phase-2 hall mock)

- **Phase 1** `boss-azathoth(-c3)` (and the `characters/` idle strips): the dozing rack as before, plus short runs of
  faint violet seeping out of the panel seams (a bead creeping out now and then, a dot down the lower door's edge) and
  a slow violet bubble rising behind the smoked glass between the reels, a step a frame.
- **Second pass, 27 Dec 2026 ("not a mainframe").** The reviews: the beige rack still dominated every phase, the mass
  read as pretty starry goo, the pale bulges as pebbles, the dancers as jellybeans with white outlines and eye dots. So
  the rack now shatters, the mass is near-black violet and writhes, nothing on the god is pale, and the dancers lost
  their faces. Same concept sources, same rules (no gore, no text or digits, nothing tilted or turned: every change
  between frames is a new drawing or a small translation). Check images:

      cd /tmp && uv run --quiet --with pillow --with numpy python <repo>/art/v017/azathoth_check.py <out dir> --cosmic2
        (cosmic2-check-<sheet>.png, cosmic2-check-props.png, cosmic2-check-hall-p2.png / -p3.png and -2x: the hall in
         phase 2 and 3; cosmic2-check-ending.png: the drain's frames round the husk)

- **Phase 2, "the rack shatters"** `boss-azathoth-awake(-c3)` (`burst_frame`, `burst_rows`): of the cabinet only a
  jagged lower shell is left (the lower door with the power switch, the plinth with its hatch, a stub of the side; its
  top edge a few long torn breaks with a light lip) and four shards cut out of the cabinet floating apart, each bobbing
  a pixel on its own beat (the header's two halves with their indicator lamps, a stripe piece with a tape reel hanging
  off it on its tape, a piece of the vented door). The god's mass stands in the shell and is the body: in every live
  frame 71-73 % of the figure's pixels (the shell, shards, reel and floor cables the rest). Metaball lobes in four
  dithered near-black violet tones (`G_T`, darkest (8, 5, 15)), lit only along their upper-left outline with a 1 px dim
  violet rim, deep creases where lobes meet, heaving surface lobes (a dark dome, a dim lit arc, a crease under it), two
  bulbous pseudopods, a ring of outer lobes that each shift, swell and shrink on their own beat (4 frames to a loop), so
  the outline changes every frame; drips over the shell's torn lip; a few dim stars and dim bubbles. Blind: no eyes and
  nothing pale on it, only three dim sealed folds (never a pair). The tells are the mass's: A it jerks and its crown lobe
  rears up 3-8 px, the shards jolt, dim bubbles burst; B it swells and rattles, throws packets; C the hatch in the
  shell's plinth opens and a coiled cord rises; D a pseudopod lifts up the right side and slams along the floor (at
  rest a lobe on the floor); E it swells and rings go out of its upper half. Death: it flares, then sinks into the
  shell; the shards drop to the floor beside it; the lower door drops open on the whole rocker switch.
- **Phase 3, "migration"** `boss-azathoth-clamped(-c3)`: the mass has swallowed the shards (only a corner of the plinth
  pokes out at its foot; 77-78 % of the figure is mass), a little narrower so the clamps fit. B.U.D.D.Y. 2.0's bold teal
  C-clamps bite its left and right sides and its crown: 3 px spines and jaws with a light top-left edge (`BR_HI`) and a
  dark lower-right one, bolts, screw handles; the mass bulges out between the jaws. 3 px teal cables with a light ridge
  run from the side clamps down into floor plugs, a third from the crown clamp to a small teal progress bar (no
  digits) in the cell's top left, filling frame by frame. The body teal is (50, 150, 146), under the game's glow rule.
  Death as phase 2 (it lets the shards go, the clamps fall away).
- **Anchors** (anchors.json style, from the cell's bottom-centre): every set's aim is the crown of the mass,
  A tell (2, -96) / strike (2, -86), B (-3, -88) / (0, -88), C (-1, -88), D (-2, -88) / (0, -88), E (-1, -90), the same
  in both sheets. The cells, row layout (17 rows, 576 x 1904) and feet (row 110) are unchanged.
- **`props/azathoth-mass.png`** 1280 x 180 (4 frames of 320 x 180): the god himself under the rack, now near-black
  violet (`M_TONES`, five tones from (7, 4, 13)): the lumps only faintly lit, creased where they meet; the rim of
  outer lumps writhes (each shifts 4-6 px and swells or shrinks on its own beat) and the pseudopods reach, draw back
  and curl one way then the other, so the outer silhouette changes every frame; about a third of the old stars,
  dimmer; dim bubbles; no pale bulges. The dithered falloff stays (a 9 px halo, alpha only 0 or 255).
  **Anchor: frame pixel (160, 150) sits on the rack's feet** (object_layer.gd `MASS_FOOT`). Mean luma of its opaque
  pixels 16.2 (was 28.7), max 119 (a rare star), opaque share 0.72: the pink shots are by far the brightest thing on it.
- **`props/azathoth-dancers.png`** 104 x 26 (4 frames of 26 x 26): a mindless amorphous dancer, a shape of void (body
  (30, 20, 52), a step lighter than the mass so it reads in front of it) with a dim violet rim (lighter, (118, 90, 190),
  on its top-left edge; never white) and an ink edge; no face, no eyes, no dots, no stars. It flops: slumped, stretched
  up off the floor (a dithered shadow), flopped over to one side, splatted wide. The body (without the ink) stays inside
  columns 3-22 and rows 4-21 in every frame, the central 20 x 18 (its collider).
- **`props/azathoth-burst.png`** 420 x 140 (3 frames of 140 x 140), the rack's feet at (70, 119) (object_layer.gd draws
  it at 0.85 of its height): 1 the dozing rack shaken, its lamp flaring, violet cracks with white cores across the
  front, light leaking from the seams, a wisp of void over the cap; 2 the rack shattered, a puff of the mass's own
  near-black void bursting out with rays, dim bubbles and square bits of the beige panel; 3 the puff thinned
  (dithered) and spread round the shattered rack, the bits further out and falling. (Redrawn with the second pass:
  frames 2 and 3 use the new phase-2 look and the dark puff.)
- **`props/azathoth-drain.png`** 1280 x 180 (4 frames of 320 x 180), **the mass's frame and anchor (160, 150)**: the
  ending, the god draining back into the rack's feet. Each frame is the mass's lumps drawn in towards the feet and
  round them on a spiral (the outer ones further round), with two thin spiral arms trailing in: 70 %, 44 %, 22 % of
  his size, then only a small puddle at the feet and a few last drops (opaque pixels 24960, 11199, 4281, 238).
- **`props/azathoth-husk.png`** 96 x 112, one frame, the boss sheet's cell: **bottom-centre anchored, the feet on row
  110** like every boss-azathoth cell (the cabinet seen three-quarter, standing left of centre as in the sheets). Rack 0
  standing again for the ending, scarred: the dozing cabinet with its lamp dim and the tape reels back behind the
  glass, a sealed crack zig-zagging down the front where it split (a dark seam, a light filler ridge, three teal
  staples; the lamp left whole), soft dithered scorch marks (the window's corner, the side, the middle door, the cap),
  a dent in the lower door with its corner bent in, dark violet residue in the panel seams and down the side seam.

## Azathoth, round 3: at his own size (27 Dec 2026)

Mark (27 Dec): "Beter, maar mag groter en meer eldritch. Azathoth verwacht ik half scherm grootte."

- **Provenance.** Made by Claude (claude-opus-5-5), 27 Dec 2026, as code from our own art. No image
  model and no reference images.
- **The god himself is not a sprite.** He is drawn per game pixel by `game/god.gdshader` (palette
  snap, 4x4 Bayer dither; see `docs/plans/lore-q3.md` §24). The old mass, dancers and drain props
  stay in the theme but are not drawn for a boss with `god` data.
- **`anim/boss-azathoth-shards(-c3).png`** (`art/v017/azathoth_shards.py`): the phase 2 and 3
  sheets.
  - Made from `anim/boss-azathoth-awake(-c3).png` with the old, small mass taken out: dark violet
    pixels, the mass's ink, and the yellow, white, red and pale lilac flash outlines some rows draw
    round it.
  - What stays are the cabinet's shards (the plinth with its broken teeth, the reel, the lamp, the
    corner shards), floating in front of his body. Same cells and rows, so the moves' poses still
    play.
  - Run: `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/azathoth_shards.py`.
- **`room/queue/hall-big.png`** (720 x 334, `art/queue-room/hall_big.py`): the big hall's floor.
  - Made from `room/queue/hall.png` by inserting copies of floor bands, each a whole number of 16 px
    tiles: 128 + 112 px of columns and 64 px of rows.
  - The corners keep the HUD band, the back wall, the four piper spots and the front edge.
  - Run: `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/hall_big.py`.

## Art direction pass on quarter 3 (28 Dec 2026)

The spec (value structure, palette, readability rules at 844 x 390) and what was built from it are
in `docs/plans/lore-q3.md` §25.

- **Provenance.** Made by Claude (claude-fable-5-2), 28 Dec 2026, as code from our own art. No image
  model and no reference images.
- **`room/queue-lane-slinger.png`** (210 x 141) and **`room/queue-lane-balie.png`** (188 x 111),
  `art/queue-room/lanes.py`: the Hold Queue's lane runners, one flat floor decal per queue room
  template.
  - A 14 px grey-blue carpet runner (a two-tone weave, luma about 0.50, saturation 0.24) with a soft dark edge and a
    navy binding, winding between the belt rows from the lane's mouth to the service counter.
  - Navy chevrons every 18 px point the way; a hatched threshold marks the mouth; at the counter an
    amber-edged serving mat (the last 20 px) lies in a dithered pool of the counter lamp's light.
  - No letters or digits; nothing rotated; no random draws.
  - The game draws each at its template's `floor` entry (`rooms.json`: `at`, the top left in world
    units) and mirrors it with the room.
  - Run: `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/queue-room/lanes.py [check dir]`.
- **`room/queue/base.png`, `base-1.png`, `base-2.png`** (`art/queue-room/build.py`): the vinyl
  floor's colours only. The cream and grey-blue checker became two cool lilac greys (`#9EA2B6`,
  `#848EA8`) at the same mean value; the border band, the inlay stripe, the worn paths' grime, the
  cup rings, the chipped corners and base-2's replaced tile follow. The back wall, the fragments,
  the layout and every seed are as they were.
- **`room/queue-chairs.png`** (`art/queue-room/props.py`): the seats' colours only: slate, the
  replaced seat a paler grey (were teal and orange, the cyan and amber parties' hues).
- **The god's pull-in, cables and flattening** are code, not sprites: `game/god.gdshader` (`pull`,
  `sink`, `vsq`, the cables in `clamps`) and `game/god_view.gd` (`squash_for`).

## The players' eight-frame walk (`players.py`, `wear_remap.py`, `players_senior.py`, 28 Dec 2026)

Mark, 27 Dec 2026: "Main characters still walk awkward."

Provenance: drawn by Claude (Anthropic, model claude-fable-5-2) on 2026-12-28, as code. No image
model, no prompt, nothing from outside the repository: the same part rig and colour-map heads as
the six-frame walk, posed again. Deterministic. Run, in this order (each from `/tmp` with
`uv run --quiet --with pillow --with numpy python <abs path>`): `players.py`, `players_senior.py`,
`wear_remap.py`, then `walk_check.py <out dir>` for the check sheets.

What was awkward in the six frames, and what replaced it:

- **Four key poses a step instead of three**: contact (the front heel strikes with the toe turned
  up, the back foot on its toe), down (the weight lands: the body a row low, the front knee gives,
  the back foot has left the floor with its heel high), passing (the free foot under the hips,
  lifted by a shoe's height so it clears the planted shoe, knee ahead), up (the high point: the body a row up, the standing heel coming off
  the floor, the free leg reaching with the toe up). The six-frame walk had no high point and its
  free foot went straight from the toe-off to the passing.
- **A foot that rolls** (`walk_leg`, `foot_rows`): the shoe is drawn column by column, so it turns
  over the heel at the strike and pivots on the ball at the toe-off; the old toe-off was a
  three-pixel stub. The hips stand closer while walking (`hips=1`), so the legs no longer cross to
  an X on one contact and open to an A on the other.
- **The arms keep to their own side.** Before, the near hand swung across the belly and the far
  hand went all the way behind the back, so the two crossed over the shirt and the torso seemed to
  turn. Now the near arm swings from behind the back to just onto the hip, in front of the shirt;
  the far arm hangs from behind the chest and swings from its front edge forward (at the back of
  its swing only the hand shows). The elbow always points back (`ELBOW`), a little more bent on
  the forward swing; before, the far elbow bulged forward. Jonathan's cup hand stays level on the
  screen while the body bobs.
- **Nothing on the body changes with the pose**: no squash on the landing (the old `puff` widened
  the shirt for one frame), the head and the torso are moved whole by the bob (contact 0, down
  -1, passing 0, up +1: two rows in all). `build_char()` asserts the head's box and the test
  compares its pixels frame by frame.
- **The stride is measured, not assumed**: `build_char()` reads the planted foot's toe in the
  drawn shoe for the five frames it is on the floor and refuses a walk in which it does not go
  back by `STEP[name]` every frame, or in which the free foot flicks (travels more than twice
  as far in one frame as in the frame before or after). Mike 4, Jonathan 5, Hank 4, Vera 4 px a
  frame (`theme.json` characters `stride`; it was 4, 5, 3, 3 with six frames), so a step is 16,
  20, 16, 16 px (was 12, 15, 9, 9). At the walking speeds (about 81, 98, 71 and 81 px a second on
  screen) that is a beat of about 5.0, 4.9, 4.4 and 5.0 steps a second, where the six-frame walk
  ran at 6.7, 6.6, 7.9 and 9.0: the legs no longer scurry under a body that crosses the room at
  the same speed. (The first draft of this pass had 3, 4, 3, 3: Mike's beat unchanged at 6.7; the
  review asked for the longer strides.)
- Each keeps a gait of its own: Mike a springy step with the widest arm swing and the fists
  coming up; Jonathan the longest stride and the highest foot, one arm swinging, the coffee
  level; Hank short arms held out from the body that hardly swing, a heavy flat boot; Vera
  upright with a measured swing.

What followed:

- `wear_remap.py`: a worn strip is ten frames (the walk's eight, then the idle's two breath
  poses); each takes its pixels from the old chibi frame of the same moment (`OLD_OF`) and its
  place from the new frame's anchors. A piece in the far hand is cut behind the body while that
  arm is on the back half of its swing (`hand_l_behind` in the anchors: frames 3 to 5 for Mike,
  Hank and Vera, never for Jonathan's cup arm), so no piece blinks for a single frame. All 397
  strips regenerated.
- `players_senior.py`: the 20 Super Senior strips share the walk's code path and have eight
  frames too.
- `game/main.gd`: `WEAR_FRAMES` 10, `IDLE_WEAR` 8, 9, 9, 8; the idle is recognised by the strip
  that is shown (`_player_idle_strip`), no longer by "a strip of eight frames", which the walk now
  is as well. `game/title_menu.gd`: the same for its standing characters, and the on-the-spot
  step in the menus keeps its pace (`STEP_CYCLE`, 1.5 s a cycle). `theme.json`: `player.frames` 8
  and the strides.
- `tests/unit/test_v17_walk8.gd`: the frame counts of the walk, the worn pieces and the forms; the
  planted foot's travel against `stride`; the free foot's even swing and the lifted shoe clear of
  the planted one; the bob; the head's pixels; the counter-swing; the game scene standing (idle
  strip, idle wear frames) and walking (all eight frames, wear on the same frame); no held piece
  losing more than half its pixels for one frame.
- `walk_check.py`: per character the six old frames (from git a9a1f43) above the eight new ones
  at 4x on the dark floor with a mark under the planted toe, and a GIF of old beside new at the
  game's own rate over a floor that scrolls at the character's speed.

Known limits: the head does not turn or tilt; the far arm disappears behind the chest for three
frames of the eight (by design, but a piece held in that hand goes with it); the worn pieces are
still the chibi-era drawings moved by anchor, so a shoe piece on a rolling foot is moved, not
rolled; nobody has a run cycle (the game has one walking speed per character).

## Enemy unify pass (28 Dec 2026)

The audit behind it, with the table of all 47 types, is `docs/plans/enemy-art-audit.md`.

- **Provenance.** Made by Claude (claude-fable-5-2), 28 Dec 2026, as code from our own art. No image
  model, no prompt-to-image step, no reference images from outside this repository. Two
  deterministic scripts (Pillow + numpy, no random draws).
- **`unify.py`**: the 75 walk strips of the 29 types without an animated sheet (their `sprite`,
  corruption `variants`, `boss-klant-yell.png`, `boss-purpose-grijs.png`), read from git commit
  `89291a4` (the strips as `style_pass.py` left them) and written in place, so a second run gives
  the same bytes. Run it after `style_pass.py` if that one is ever run again.
  - The baked contact shadow goes (`shadow_pad` of `art/chibi-v12` and `art/detail-v14`: navy
    (21, 24, 34) at alpha 175 in the bottom rows, ink at alpha 110 under De Zwam): 15 318 pixels,
    of which 10 (where the shadow stood in for the line under a shoe) become opaque ink and the
    rest clear. These are the only alpha changes; the script refuses a strip with any other
    partly transparent pixel. The game draws the shadow instead (below).
  - The dark neutral ramp (luma 0.11-0.50, saturation under 0.30, fading to nothing at 0.45:
    slate suits, hair, trousers) rises by a tent that peaks at +0.085 at luma 0.19, hue kept, so
    dark clothes stand off the floor. Saturated darks and the lines inside the figure stay.
  - The outline is not changed: on the opaque pixels it was ink already. Cells and frame counts
    are as they were. A pixel is possessed teal after the pass exactly when it was before.
  - Run: `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/v017/unify.py [check dir]`
    (with a check dir: before / after sheets at 4x and 1x).
- **`enemy_audit.py`**: measures every type (cell, figure height, share of the silhouette edge
  that is ink, colours, luma, walk frames, where it appears) into `docs/images/enemy-audit.json`
  and draws `docs/images/enemy-generations.png` (frame 0 of every type at 4x on four of the
  game's floors, grouped by generation under coloured bars; no text).
- **In the game, not in the sprites** (`game/main.gd`): the one contact shadow under a strip type
  (`_strip_shadow`, the same ellipse as under a sheet, in place of the baked one) and the strips'
  eye glow at the sheets' strength.
