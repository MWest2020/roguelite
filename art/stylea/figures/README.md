# art/stylea/figures: style A's figure sheets

The spec is `docs/reference/style-a.md` (§5 sizes, §6 sheets, §7 animation, §9 pipeline).

| File | What |
|---|---|
| `prompts.py` | the table of figures; writes `prompts/<id>-walk.txt`, `-act.txt`, `-strike.txt` (the strike seen from the front and from behind), a boss's `-move-<attack>.txt`, and `refs.json` |
| `mkrefs.py` | `ref/<id>-design.png`: the game's own sprite, enlarged, as the design reference |
| `gen.sh <name>`, `genr.sh` (retries), `genall.sh <id> ...` | ask agy's `generate_image`; the picture goes to `src/` as delivered |
| `build.py [id ...] [--check[=dir]]` | reads the pictures, writes `themes/b_helpdesk/stylea/figures/<id>.png`, `<id>-glow.png`, `stylea/figures.json` |
| `rig.py` | the walks built from parts: side legs drawn by rule on the generated bodies, front and back legs and arms redrawn per phase from the standing frame (`"rig"` in `fixes/<id>.json`) |
| `anchors.py` | the heroes' anchors (where a worn item attaches, per zone, row and column), written to `figures.json` with every build; `--check` draws them (`<id>-anchors.png`) |
| `poseguide.py` | the pose guides (grey mannequins, reference images): `ref/pose-strike.png` for a `<id>-strike` picture, `ref/pose-blow-<kind>.png`, `ref/pose-side-<kind>.png` and `ref/pose-hurt.png` for the second pass's pictures |
| `group.py` | phase 2: a boss that is several people (the Picket Line): its parts are built as figures of their own, then laid out under a banner drawn in code; `GROUPS`, `MOVES` say who does what in each column |
| `skins.py` | phase 2: other drawings of a figure by rule (corruption stage 1, a boss's late phase), run at the end of every build |
| `fixes/<id>.json` | hand fixes as data (frame order, mirrored frames, pixel edits, clips, cuts, where a pose comes from, `ops` on the finished sheet); `build.py` lists the keys |
| `drift.py [id ...] [-v]` | the check on one palette and one skin ramp per figure, across all its sheets; `build.py --check` runs it and fails on drift (see "Phase 1c") |
| `provenance.py`, `tries.json` | write `PROVENANCE.md` |

```sh
python3 art/stylea/figures/prompts.py
art/stylea/figures/genall.sh de-klant
cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/figures/build.py de-klant --check
python3 art/stylea/figures/provenance.py
```

What the build does that a generated sheet cannot: one head for the whole walk and the idle (the
first walk frame's, laid where each frame's own head is), the bob (the body above the hips a
pixel lower on contact and down frames, a pixel higher on up frames, feet where they are), the
body's middle on one point of the cell in every frame, and the idle's breath frame.

Phase 1b: a generated sheet does not hold a walk cycle (a few wide strides, a few small steps), so
the walk is made by rule from its parts (`rig.py`): contact, down, passing, up, twice, the stance
foot moving back one stride a frame (`stride` in `figures.json` is exactly that distance), the far
leg a step darker, a one-pixel bob. Motion is judged in the game (`--record` with `--reel-of`), not
on a sheet.

Phase 1b, second pass (the blow with its in-betweens, the hit, the ready stance): three more
pictures per figure, all asked for by `prompts.py` with the figure's own walk and action sheets
and a pose guide as the three references:

| Picture | Layout | Fills |
|---|---|---|
| `<id>-blow` | 3 rows (side, front, back) x 6: ready stance, pull-back, contact, just after, recovery, way back up | front and back rows: columns 8 (and 9, its breath), 10, 11, 20, 12, 21. Its side row comes out as a flat profile and is not used |
| `<id>-side` | 2 rows x 4, all side view: ready stance, way into the pull-back, pull-back, contact; just after, recovery, way back up, ready stance | side row: columns 8, 16, 10, 11, 20, 12, 21 |
| `<id>-hurt` | 3 rows x 4: ready stance, recoil, stagger, way back up | columns 13, 22, 18 |
| `<id>-mv-<attack>` (bosses) | 3 rows x 5: windup, blow, just after, follow-through, way back up | `<id>-moves.png`, eight columns per attack |

The sheet has 23 columns: 0-7 walk, 8-9 idle (the ready stance and its breath), 10 pull-back,
11 contact, 12 recovery, 13 recoil, 14-15 freed/down, 16 the way into the pull-back, 17 the
pull-back's second hold drawing, 18 the hit's way back up, 19 the held contact's second drawing
(by rule: the body a pixel further into the blow, what has left the hand two pixels further out),
20 the drawing between contact and recovery, 21 the drawing between recovery and idle, 22 the
stagger. Clips: `strike` [11, 19, 20, 12], `recover` [21], `hit` [13, 22, 18], `wind` [10] for a
hero and [16, 10, 17] for the others. `figures.json`'s `_doc` gives the timings they are drawn for.

What the build does with these pictures: one scale per picture from its ready stances (a pixel
under the standing height); only the walk and action sheets' colours; the walk's head on the
front and back rows' blow poses and the back row's hit (the three-row pictures draw the head a
little small); hair colours above the neck brought to the walk head's (`head_recolour` in fixes
for what the rule misses); in the side row a pose stands with its rear foot where the idle's is,
so a lunge goes forward, in the other rows with the middle of its feet; a leap is lifted off the
floor as far as its picture shows. The front and back walks are still made from the first action
sheet's standing frame; only the idle is the new ready stance. Lessons: say the walk sheet's
real proportions in the prompt (the head is two fifths of the height; "lean, four heads" got a
small head); a pose guide fixes the layout and the scale; a figure whose walk sheet has eight a
row may come back with eight a row (`mv_grid` in fixes picks the poses, or ask again); what is
carried must be named in every pose's own text or it drops out when the arms fly.

Phase 1b, third pass (motion gate 3: props, strikes from the front and from behind, held windups):

- **Sheets of 25 columns.** 23 and 24 are the held pull-back's third and fourth drawings. Clips: `wind` is
  [16, 10, 17, 23, 24] for what is possessed (the way in, then the four hold drawings, six ticks each, in a
  loop) and [16, 10] for a hero (the way in, the pull-back). A boss's move has ten columns: `wind` five,
  `strike` four, `recover` one.
- **The hold drawings are made by rule** (`live()` in `build.py`), from the pull-back: a pixel of breath on
  every other drawing, the violet tentacles a pixel up or out, and the raised limb with what it holds a
  pixel, then two, further into the pull-back. What is thinner than a disc of radius four and not joined
  to the body's bulk counts as a limb. fixes `"live": {"s": {"limb": false}}` (or `"dir"`, `"r"`, `"tent"`)
  sets it per row, `"mv_live"` per move.
- **Single poses drawn again**: `<id>-fix` (and `<id>-fix2`), rows of four, each row with its own view and
  starting with the ready stance (the picture's scale is read from those). `FIX` in `prompts.py` holds the
  texts. fixes `"src": {"u": {"10": "fix:2"}}` puts pose 2 (counted through the picture in reading order,
  from 0) in column 10 of the back row; `"fix_rows": 3` for a picture of three rows; a boss's
  `"mv_src": {attack: {row: {pose: "fix:n"}}}` does the same for a move's five poses (windup, blow, just
  after, follow-through, way back up), and pose 5 there is the drawing between windup and blow: it becomes
  the move's first strike drawing, the blow its second.
- **Props are put right on the finished sheet** with fixes `"ops"` (`sheet_ops()` in `build.py` lists
  them): a piece of one drawing laid in another (`paste`), a piece taken out (`erase`, `loose` for what
  has left the hand), colours replaced in a box, a drawing mirrored in a move (`"mv_mirror"`). Boxes and
  points count from the cell's foot point, so they hold when a cell grows. Only the figure's own pixels
  are used. Scratch tools for writing them (zoom with coordinates, a box as letters) are not in the
  repository; any image viewer that shows pixel coordinates does.
- **One parcel.** The Mail Carrier holds one parcel: under the arm, in the throwing hand through the
  windup, leaving the hand in the first contact drawing (column 11) and gone from the second (19): the
  game's projectile is the parcel from there.
- `"src"` may say `"keep"` for columns 18, 20, 21 and 22: the column is then made by rule from the ready
  stance or the drawing beside it (a way back up that came out wrong).
- The front and back walks: a little more arm swing (`"arm"`, 2.5), the lifted foot's sole through the
  whole lift from behind, and for dark legs on the dark floor a lighter edge on each leg's lit side and a
  lighter shoe top (`"edge"`, `"toe"` in `"rig"`).

Phase 1c (motion gate 4: continuity; hand work per frame, all of it data in `fixes/<id>.json`):

- **`drift.py`.** A figure's reference frames are its ready stance in the three rows. Their colours, grouped
  into material classes (skin: the palette's skin ramps; hair: the class mostly above the neck; a garment per
  hue family; props named in fixes `"drift": {"props": [...]}`), are the figure's own set. Every drawn frame
  of the main sheet and of a boss's moves sheet is compared with it, per row: `out` (share of pixels in
  colours outside the set, flag above 3 %), `skin` (share of skin pixels in tones the stance's skin does not
  have, above 12 %), `tone` (side and front rows: the lit skin of the face, the lightest 40 % of the skin in
  the upper 45 % of the drawing, more than 4 L* from the same row's stance) and `legs` (in a standing frame's
  lowest 22 %: more than 18 % of pixels further than 16 CIE76 from every colour of the stance's own lowest
  band). It prints a line per figure and per flagged frame and exits 1 on drift; `-v` lists the classes.
  `"drift": {"low": [[row, column]]}` names a frame in which a fist comes down to the shins. The freed / down
  columns are skipped (another drawing of the colleague). It is not in `tests/unit/test_style_a.gd`: the
  classes and the CIE distances need the reference frames read pixel by pixel for 934 frames, which is cheap
  in numpy and slow in GDScript; the check lives in the Python build.
- **One palette per figure.** A moves sheet uses the main sheet's colours and no others (`build_moves`;
  fixes `"move_colours"` names what only a move shows: the mug's white, the coffee). `"head_from_idle":
  ["s"]` gives a row's walk and moves the ready stance's head where the walk's was another drawing (the
  Manager's and the System Administrator's side face).
- **New ops** (`sheet_ops`): `flip` (a drawing mirrored about the foot point: what is carried changes
  hands; a walk row flipped as a whole is still a walk), `art` (pixels drawn by hand as rows of letters),
  `shade` (the lit patch of a face a ring smaller or larger), and a `paste` on a moves sheet may take its
  piece from the main sheet (`"from_sheet": "main"`). Ops carry a `"tag"` that says what they are for.
- **Props, one hand each**: the Manager's book in his left hand (the viewer's left from behind), HR's folder
  in her right, the Intern's and the Hotdesker's cup in the left. Back rows that had it on the wrong side are
  flipped; drawings that lacked it get it from a drawing that has it.
- **The Kater's nap**: the way into the blow is the main sheet's landing on all fours (`"mv_src"` pose 5:
  "main:12"), the way back up the main sheet's column 21, so it ends at stance height. His front walk:
  `"mirror_leg_d"` (the planted foot on one line). The mug is one size, tucked behind the body in the
  windup's way in and in the recover drawing (a drawing-out and a putting-away); the keyboard has no
  drawing-out yet.
- **Side walks**: the Manager's and the Kater's near arm is forward at [4] (`rig.upper.s`), HR steps wider
  (`"A_s": 7`).

Phase 3 (floor 4 polish; no new pictures, all by rule or as fixes data):

- **The idle is four drawings** (`idle_cycle()` in `build.py`, the build's last step after `grow_figure`): every
  colleague and boss whose idle is the ready stance and its breath gets two more columns, the same two with the body
  above the hips (`SWAY_HIP`, 0.42 of the height) a pixel over, so the idle plays rest, breath, rest shifted, breath
  shifted in 1.2 s (the engine plays every drawing of the idle clip). Heroes keep two (their worn items have anchors
  per column); a thing with its own idle keeps it, and so do the things of `things.py` (`SWAY_SKIP`); fixes
  `"idle_sway": false` opts out. Below the hips only the legs stay (`sway()`: the pieces of colour inside the ink that
  reach the feet); a hand that hangs lower and what it holds (the Moderator's hammer, the parcel) move with the arm, and
  so do colours fixes `"sway_loose"` names (the Picket Line's poles). The glow sheet's new columns are the cyan of the
  main sheet's new drawings (never `sway()` on a glow sheet: its outline step would put ink in the glow).
- **The Picket Line marches** (`group.Part.march`): from the front and behind, the ready stance with one lower leg
  lifted four pixels and the body a pixel up on that beat (the banner in the fists rises with it), the drummer's arms
  from his blow on the beats (`DRUM_BEAT`: the stick on the drum, raised); from the side the walk's own drawings. The
  march's windup is a four-beat step with each marcher a beat after the one beside him; its blow is the whole cycle
  (`MOVE_META`: `"strike_cycle": true` on the move, so the engine plays its four strike drawings in turn), the speaker
  on the other foot from the two bearers, all feet down in the last drawing, which the recovery holds. The speaker walks at the head of the file in the side row and
  holds the megaphone at the viewer from the front (`picket-mega` op `aim`), so it never points into a teammate.
- **The Chief Purpose Officer is one man**: the main sheet's windups, blows and hits have the possessed cyan eyes
  (op `eyes-act`; they came white), the grey phase greys his skin too (`skins.PHASE_SICK`), and the long viral bounce
  holds one drawing (op `bounce-hold`) instead of flipping between the two sides of the spin every four ticks. From the
  side his tablet over his head is drawn again by rule (op `tablet_side` in `sheet_ops`: the tall slab and its bezel go,
  the landscape tablet of the front view is laid three-quarter from below, leaning back, its screen and heart glowing,
  in front of the hand that holds it), in every side drawing that holds it overhead but repost_ring's blow; his
  overhead faces are lit as the chest-high ones (op `one-face`: the lit patch a ring larger, the tablet's cast shadow
  the face's mid tone).
- **A hold that coils** (phase 3, gate g2: the Purpose boss's squat windup stood still for 1.5 s): `live()` takes
  `"sinks": [l1, l2, l3]`, each hold drawing's drop (default a pixel on the odd ones). A crouched hold whose arms and prop
  are part of the body's bulk has no limb for the rule to push; fixes `"mv_live": {attack: {"all": {"sinks": [1, 2, 1]}}}`
  makes it coil and ease instead. Given to the boss moves whose hold barely moved by rule (the Purpose boss's five, the
  Kater's keyboard and coffee, the Customer's call and slam, HR's form burst, the Manager's memo ring and dash).

Phase 3, floor 5 gate round 2 (the two floor-5 bosses; no new pictures, all by rule or as fixes data):

- **A boss's hit is a flinch** (op `lean`): the ready stance with the body above the hips knocked back two pixels
  and down (the head a pixel further back), then one pixel; the legs stand, and what hangs from the hand (the CFO's
  scissors) moves with the arm (`sway()` with `by`). The CFO's arms-flung-up recoil and his visor clutch without the
  scissors are gone, and the Big Printer's hit no longer is its paper_storm blow.
- **Possessed as far as his floor** (`skins.POSSESS`): the CFO's own sheets take the stage-2 skin in place before his
  red phase is drawn from them (SEA, the darker ramp's patches that touch the skin, his scissor fist among them, by the
  grow map), and his tentacles the possession's cyan. A colour map only, so a second run of `skins.py` changes nothing.
- **The CFO's snip**: budget_cut's contact drawings (11, 19) close the scissors (ops `p3g2-snip`, the closed blade
  drawn by rule); audit_ring's crossed-arms windup is mirrored so the blades stay on his right-hand side; cfo_slam's
  overhead hold coils deeper and pushes the raised arms up against it (`mv_live` `r` 3, `dir` up).
- **The Big Printer**: a figure without second-pass pictures now gets its hold drawings by rule too when fixes name
  `live` (its 17, 23, 24 were one copy); paper_storm's windup lifts the lid over a band of paper, rattling 1-3 px
  (op `lift`); every move's windup and way back up is the main sheet's ready stance (one body ramp; `mv_src` pose 0
  `main:8`, a `paste` `from_sheet` for the recovery); printer_bounce crouches before the hop and lands in the crouch
  (op `stretch`); toner_spray opens a hatch with a nozzle and bursts pink toner from it (ops `p3g2-toner`), and its
  shots leave the nozzle (`hand`); the hot phase is one warm step per casing step, its light greys included.
- **The Big Printer, one machine from every side** (floor 6, after the f5 gate round 3): the side row is the front row turned by
  rule (op `turn` in `sheet_ops`, every column of the main and the moves sheet): a few flat face columns out (`drop`), a flank of
  `flank` pixels on the trailing side whose rows are the face's own left edge (`flank_map`, a step darker; `seam` for the corner;
  `top` names the lid's top surface, which runs on round the corner), the ear and cable moved out, the far foot where the front's left
  foot stands, `dx` so the box keeps its middle. Heights, lid line and feet are the front's, so a turn changes no height (it was 8 px
  and another chassis). toner_spray's burst is twice the size and three drawings, the lid kicks two pixels then one (`lift`), the box
  jolts back; from the side the burst goes forward from a nozzle, from behind it shows at both sides of the base. The hot phase is
  scorched, not lit: muted warm steps (peach, terracotta, rust, burnt brown), one per casing step, the paper and the lid top white.

- **The CTO** (floors 6 and 7; `fixes/boss-cto.json`): his tablet in his left hand in every drawing (the back hit, its
  stagger and the way back up mirrored or made by rule; its edge laid into the back in-between and recovery). The recoil
  and the stagger take the walk's head (possessed, the goggles on the forehead). `cto_bounce` rides the drone for the
  whole bounce: its strike drawings are the two riding drawings in turn (`mv_meta` `strike_cycle` 5, `lift` 4: the
  engine's hop, one leg a round), the landing is the recovery, and the drone hovers in behind his legs through the
  windup (op `drone-come`), so it never comes from nowhere. The side walk's drawn legs are the stance's jeans and
  sneakers (`rig` `leg`, `shoe`). His late phase (`skins.PHASE` "glitch") turns the hoodie violet only above
  `PHASE_ABOVE` (0.26 of his height over each cell's foot point): the hoodie's slate greys also shade his jeans and the
  drone, which keep theirs.

- **Stage 2 by rule, behind the figure** (phase 3, floor-5 gate round 2, `skins.py`): a tendril pixel is never laid on any
  pixel of the figure, so a raised arm or a raised prop (the Consultant's invoice, the Customer's fist) is in front of it and
  the tendril shows again beyond it (drawn over clothes, it lay across them). Paper white `#F4F1E8` is not in `SEA_GROW`
  (the c2 sheets come from the base sheets, where it is real white: teeth and eye whites went grey, and the Account Manager's
  grin flickered from white to grey with the frame). `SEA_FIG` per figure: `hair` keeps a head of hair drawn with skin-ramp
  browns brown (the colours joined to the hair's main colour, from a patch of it of 12 pixels and more), `grow` remaps more
  warm specks (the Consultant).
- **One card** (the Account Manager): the white contract was his card's drawing in white; it is drawn in the card's pink and
  he throws with the hand that holds it (front and back windups and throws mirrored, the other hand's prop taken out; from the
  side the card stays in the front hand, at the chest in the windup).

Phase 3, floors 6 and 7 pre-gate (the CTO and the CEO; no new pictures, all by rule or as fixes data):

- **Possessed as far as their floors** (`skins.POSSESS`, as the CFO): both are stage-2 floors' bosses (floors.json
  `corruption` 2 on floors 6 and 7), so their own sheets take the drowned skin and cyan tentacles. The CTO's brown hair is
  drawn in the skin ramp's browns (from behind mostly `#7A4A3A`): `"hair_top"` keeps, per drawing, the patches of those
  colours that reach the drawing's top rows, down to `HAIR_DEPTH` (0.3) of the height; `"specks"` is a second pass for brown
  specks of at most `specks_most` pixels touching the new skin (his fingers), so his beard stays brown.
- **A late phase that spares a thin prop** (`skins.PHASE_THIN`, the CEO's gold): the map works on the bulk of the mapped
  colours only (an opening by a 3 x 3 square, grown back two pixels inside them), so his club's grip and shaft and the
  tentacles, drawn in the suit's navy, keep their colours; under `below` (0.3 of the height) the whole map works, the legs
  drawn by rule being thin too. The front drive's club head, drawn in navy as a block, is in the club's greys (op recolour).
- **New ops**: `tendril` (the thin pixels of some colours in a box recoloured: tentacles drawn in a suit's navy go to the
  tentacles' colours, so the possession's cyan reaches them), `dome` (a round head of hair from behind in two flat steps:
  the speckled light pixels of its largest patch to the base colour, one lit patch at its top left), and `paste` takes
  `"colours"` (only the piece's pixels of those colours). drift `tone_ok` may name `[row, column, "moves"]`.
- **The CTO**: hits are leans of the ready stance (the tablet stays in his left hand); the side walk's frames 4 and 5 swung
  the near hand empty and get frame 3's tablet; migration_ring's spin turns through the views (front, side, back from the
  front; back, side, front from behind; side, back, front from the side), three distinct blow drawings; the tablet's screen
  is its own blue-grey everywhere, never the player shots' cyan-white `#A8F0FF` (a glow too); side and front 18 and 21 by
  rule (the pictures drew their tentacles in the hoodie's greys); his tentacles, drawn mostly in the hoodie's greys (the
  crouches in the T-shirt's), take the tentacles' colours by `tendril`, so the possession's cyan reaches them (in the game
  they read dark); the tablet's edge from behind never glows the possession's cyan either.
- **The CEO**: hits are leans; keynote_ring's blow from behind mirrored (the club in his right hand), its follow-through
  (a smaller, stooped man on a cane) is the windup's cane pose; reorg's follow-through is the picture's own again (the club
  planted, both hands), possessed by the stage-2 skin, its tentacles laid in from the way back up; the back in-between
  without the club is made by rule; ceo_dash's crouched hold coils (`mv_live` sinks).

Phase 3, floor 6 gate round 2 (the floor-6 colleagues; no new pictures, all by rule or as fixes data):

- **The Developer's laptop stays at his chest** through the side blow: the contact drawings (11, 19) hold it under the
  throwing arm where the windup and the recovery hold it (at the hip it jumped 6 px down and back for two drawings). The
  side blow, its in-betweens and the way back up take the walk's head (`swap_head` s: the hair flattened to a cap in 20 and
  12); the front walk lifts its foot less and swings the free arm more (`rig` `raise_d` 1.8, `arm_d` 2.5).
- **The Plumber keeps his wrench hand and eases up**: the way back up (21) is an in-between by rule, the stance's body a
  pixel forward on the windup's wider legs (op `graft`), the wrench in the same hand swung down to his side (drawn by
  hand, `art`); its head is 2 px over the crouch's and 2 under the walk's (it was at walk height, a 4 px pop from the
  crouch, and the wrench went from in front of him to behind in one drawing). Front and back, 21 is a 2 px crouch of its
  own drawing (op `lean`, `by` [0, 2]). The side way into the windup (16) is the in-between the snap lacked: the arm
  straight back at shoulder height, the wrench up (drawn by hand on the pull-back's body). The violet tentacle over the
  raised arm's shoulder is the sleeve's grey (in the stage-2 skin it stayed a violet stripe), and a yellow speck on one
  walk frame's nose is gone.
- **The Programmer's jumper is green** (op `garment` in `sheet_ops`): grey hair, a grey-teal stage-2 face, a grey jumper
  and grey trousers on the server room's slate floor read only by the outline. The jumper takes the plants' ramp (light,
  base, shade), between the collar and the hips by shares of the figure's height, so a crouch has its hips lower; the
  trousers keep the charcoal-blue. The keyboard is drawn in the jumper's own greys: from the side and the front it is kept by
  its own lighter greys (`keep`), from behind by a box per drawing (`keep_box`); four drawings put back what the rule took
  (an open mouth, a nape, the keyboard's edge in one stagger).

Phase 3, floor 6 gate round 2 (the CTO; no new pictures, all by rule or as fixes data):

- **The drone ride hops.** The engine's hop worked, but at `lift` 4 over a 20-tick leg it sat at 3-4 px most of the
  time: a hover with the shadow at one distance. Now `strike_cycle` 7 and `lift` 10 (a 28-tick leg, about five hops
  in the bounce). The ride is his own ready stance, the main sheet's with every fix in it (a `paste` `from_sheet`), standing
  on the drone's deck 10 px up, so he keeps his standing height (he crouched to 1.13 a colleague's height on the
  picture's drawing). The drone is drawn by rule (op `art`, both blur drawings of its rotors). Four drawings a hop: the push-off
  crouch, stretched, a pixel's sway, the knees giving for the landing, which the landing holds on the floor (`lean` with
  `feet`). In the windup the drone hovers in behind his legs, beside him (never between his legs, where he
  straddled it). The way back is the stance four pixels up with soft knees (half the drop) and the drone rising away
  behind his legs. The ops are tagged `p3g2-ride`, `p3g2-drone` and `p3g2-dismount`.
- **New keys**: fixes `"mv_lift": {attack: {row or "all": {column: px}}}` stands a move's drawing that many pixels off the
  floor (the cell grows to hold it); op `art` takes `"under"`; op `lean` takes `"feet"` (the
  soles' row of a drawing that stands off the floor, so its legs are found).
- **Nothing cut by its cell** (f6 code review M1/L1): fixes `"mv_pad": n` or `[sides, top]` gives a moves cell that many more
  pixels left and right of the foot point and above it, for what the sheet ops draw past the read drawings (the ops count from
  the foot point, so they keep their places). The CTO's is `[6, 4]`: his moves cell is 84 x 84 (it was 72 x 80, and the ride's
  head top and the drone's left rotor arm were cut). The Big Printer's `turn` has `dx` -2 (at -3 its side hit's tray was cut;
  the side row now sits one pixel right of the front's middle). The build fails when a cell of a figure's main or moves sheet
  has a pixel other than the ink outline on its top, left or right border (`CUT` lines; the bottom border, the foot line, is
  reported only), and `turn` raises when `dx` or the flank would push a drawing past its cell.
- **The side blow's in-between** (column 20) has the held contact's tablet at his chest (it dropped out for a frame).
- **The goggles stay grey in the late phase** (`skins.PHASE_HEAD`): a patch of the mapped colours that lies wholly within
  17 rows of the drawing's top keeps its colours.

Phase 3, floor 7 gate round 2 (the CEO and the Board's colleagues; no new pictures, all by rule or as fixes data):

- **The CEO's swing travels.** From the side the follow-through (12) replayed the backswing: the way into the pull-back's
  drawing (arms high, the club up over his front) is now the follow-through, stood up to the stance's height (`stretch`), and
  the way in (16) is the pull-back a pixel lower in the knees (it had the club on the other side). The drawing after contact
  (20) has the club rising forward, the way back up (21) has it standing in his hands, so the club goes down, forward, up over
  his front, up, onto his shoulder. The side contact drawings take the tentacles of the drawing after. From the front the
  contact's club head is the club's own (a block twice his fist before), the club down between his feet, and the way back up
  stands the club up at his right before it lies across his shoulders; the follow-through shows the shirt's V and the tie
  below his crossed arms. The club planted like a cane in keynote_ring was a two-pixel ink stick (black in the gold phase): a
  light shaft inside its ink (ops `f7g2-*`; the clubs are drawn with `art`, their pixels written by a scratch script).
- **A late phase that glows** (`skins.PHASE_RIM`): the gold is the palette's gold ramp, one step per suit step (the two top
  steps were a dusty tan and an ochre of one lightness); the pixels the phase changed that have ink or nothing above them or
  to their left take a lit gold, and the phase has its own glow sheets (`<sheet>-gold-glow.png`: the figure's glow plus those
  edges, drawn additively), so the gilt rim lights.
- **The Account Manager**: one shirt tone (the front drawings' greys are the side's shirt ramp, step for step); from the side
  the card is in the hand drawn back through the windup's holds (the contract at his chest that became a pink box is gone into
  his shirt); from the front the throw's pink fan is the card he walks with, and the drawing after is the follow-through.
- **The Consultant's case** under his left hand in the front walk (made from a standing frame without it). **The Jurist**
  throws the form from the hand that comes forward (it is in that hand in the first contact drawing, gone in the second;
  `strike_loop` false so the two do not alternate). **The Scrum Master**: the side way in and the hold take the walk's head,
  the card sits in his fingers, and from behind his hair stays brown and his hands go grey (`skins.SEA_FIG`).

Phase 3, floor 7 (the CTO after the floor-6 gate round 2; no new pictures, all by rule or as fixes data):

- **The windup is the mount.** The drone came and went in one frame five times and he popped 15 px from the floor crouch onto
  the hovering deck. cto_bounce's windup now plays a list (`mv_meta` `wind`): the crouch (0), the drone coming down from
  behind him with its wake above it (0, 1: from his upper left, 17 px a drawing), hovering behind his legs beside him with
  its shadow, the rotors' blur alternating with a pixel of bob (2, 3), the hop (4: the crouch 8 px up, the drone sliding in
  under his soles), landed crouched on the deck (5: the crouch 10 px up). The list goes by the windup's fill, not by ticks
  (`mv_meta` `"wind_fill": true`, code review f7-2 M4): entry floor(fill x 16) of the 16 entries [0, 1, 1, 2, 2, 3, 3, 2, 2,
  3, 3, 2, 2, 4, 4, 5], three ticks each in the 0.8 s windup, the timing it had (the mount lands in its last 9 ticks); a
  feint into the move (its windup x 0.6, phase 3's `feint` 0.3), a tell multiplier or a phase's haste runs the whole mount
  faster or slower, never pops onto the deck. The bounce is four drawings a hop: the deck crouch (5, the push-off, the landing's squash), stretched (6,
  the main sheet's ready stance on the deck), a pixel's sway (7), the knees giving (8, two pixels), which the landing holds;
  every ride drawing has the drone's cyan jet under it, in the glow sheet, so it breathes with the glow's pulse through the
  hold. The way back (9) steps down four pixels up with soft knees while the drone rises away up behind him, its wake below
  it. Ops tagged `p3g3-ride`, `p3g3-drone` (they replace `p3g2-*`).
- **The main wind clip is the boss's own five again** ([16, 10, 17, 23, 24]) and hire_devs and migration_ring their own five:
  the earlier workaround (the main clip four times round, so a longer move list was not clamped) is gone with `wind_fill`.
  Every other move still counts its windup drawings by the main clip (`wind_frame`).
- **Measured tops** (`mv_meta` `"top": true`, code review f7-2 M3/L2): build.py measures each of cto_bounce's ten drawings'
  top per row (buffer pixels above the foot point, after the grow; figures.json `top`, `top_from`), for the push under the
  top bar at the back wall and the status icon over his head: 61-64 in the crouch and the drone's coming, 68-72 on the hop
  and the deck, 79-82 in the ride. A taller moves cell alone says nothing (the Printer's bounce stands on no deck).
- **The moves cell is 140 x 84** (`mv_pad` [34, 4]): the drone comes in and leaves from 68 px left of the foot point, inside the cell.
- **migration_ring's hold coils** (`mv_live` sinks 1, 2, 1): it held one static pose about 8 frames.
- **The side blow's front tentacle** (11, 19, 20; op tag `p3g3-tentacle`): the pull-back's, laid where his collar moved with
  the lunge, behind the arm (only the rear one showed through the strike).
- **Still engine-bound** (game/main.gd, not touched here): the landing hold is the strike's last drawing for the whole
  recovery (0.4 s), and the way back is one `recover` drawing for six ticks, after which the drone is gone; in a combo
  (cto_bounce, then migration_ring or drone_strafe) the next windup starts straight from the hold, so he drops off the deck
  and the drone vanishes in one frame.

Phase 3, floor 7 gate round 3 (the CEO and three of the Board's colleagues; no new pictures, all by rule or as fixes data):

- **One plain suit** (op `plain`): the CEO's suit was plain in the walks and the dash and pinstriped in the stance and the
  swing, so it flickered on every swing, the gold phase too. The stripe colour (`#56607A`) takes the commonest cloth colour
  round it, and with `"lines"` a one-pixel vertical line of one cloth step between two of another (with its own step above
  or below: never a diagonal fold or a dot) takes the rarer-to-commoner cloth, so alternate columns never swap. `keep_edge`
  keeps the drawn legs' lit edge (rig `edge`). Every drawing of the main and the moves sheet; the gold follows by its map.
- **The CEO's way back up** (21, and the dash's, which is the same drawing) lost the shoulder club's grip under the fist
  and the stub of its shaft behind his neck (one club, standing up in his fist). reorg's follow-through is the drawing
  before it settling a pixel (the club stays on his shoulder; planted like a cane it vanished at the south wall and
  jumped shoulder-floor-shoulder). The dash's crouched hold coils deeper (`mv_live` sinks 1, 3, 2).
- **Held props out of the shots' pink** (op `prop`: the pieces of some colours that hold a seed colour, so a prop that
  shares two pinks with a tie is found by the pink only it has; where a drawing has no seed pink, a box per cell): the
  Account Manager's card is a blue phone (light screen, dark blue case) in every drawing, the KPI shot that leaves it stays
  pink; the Scrum Master's note is a yellow sticky note while held and becomes the pink ticket as it leaves.
- **The Account Manager**: the contract taken into his shirt still read as a pale sheet at his belly through the windup
  and the throw: it is the near forearm in the sleeve's shade, three pixels wide, the fist at its end; a pale sliver off
  his back shoulder in the way into the windup is gone.
- **The Scrum Master** throws the note from the hand that comes over: it is in the cocked back fist through the hold (in
  the back hand at his side in the way in), the front hand is empty; his chest badge is the stance's lanyard and card in
  the windup (it smeared into a wide pale V).
- **The Jurist**: the form is in her back hand in the way into the windup (it popped in a drawing later).

Phase 4, floor 8 (the Cloud): C.T.H.U.L.H.U., quarter 1's final boss (`fixes/boss-cthulhu.json`):

- **The Great class, 90 px** (build.py `FIGURES` "great", `HEIGHT` 90; figures.json `class` "great", `size_doc`). His hurtbox
  (radius 40, up 96) is a third taller than a 68-px boss's (up 70-78), as a boss is a third over a colleague; an elder one,
  larger than a floor boss and at the low end of style-a.md §5's 88-104, below quarter 2's Greats. A great is a boss to the
  build (moves, the idle's sway, a boss's stride). His pictures ask for him filling his row (prompts.py `CTH_BIG`, the
  standard texts with the size said again): at a boss's quarter of the picture he came at a colleague's pixel count.
  Read at pitch 3 he is 68 px and is brought to 90 by doubling rows and columns where he changes least.
- **Not a colleague.** A violet giant in a suit with a head of white chat bubbles round a hollow of cyan eyes, cloud wings and
  four tentacles at the hips; nothing possesses him (no `skins.POSSESS`). `skip` keeps the green screen's fringe and the navy
  his suit's shade snapped to out; what of the fringe came out in his eyes' cyan below the head (it glows) is his violet
  (ops `p4-cyan`). His hits are leans of the ready stance (ops `p4-hit`; the action sheet's flinch drew his freed face).
- **Moves share drawings** (fixes `"mv_same": {attack: attack drawn}`, build_moves: the alias gets the drawn move's entry, its
  own `mv_meta` and `hand`): the swell (chat_ring; doomscroll, cth_stars), the spin (cth_spiral; cth_spiral_fast), the rise
  and slam (cthulhu_slam; cth_tide), the beckon (possess), the lunge (cthulhu_dash); feed_fan is the main sheet's blow (the
  open claw deals the posts, `hand`). Possess and roar came as three rows of eight (`mv_grid`).
- **Three phases** (skins.py `PHASES`, figures.json `phases` [{below, skin}], `phase` the last; game/stylea/figures.gd picks
  the lowest share at or over his hit points): the tide (under 0.6) a deep blue suit and storm-dark wings, the stars (under
  0.3) a violet suit, starry night-blue wings, lilac bubble shades, and a light violet rim that glows (`PHASE_RIM`'s rule).
- **The roar** (moves `roar`, game/main.gd `A_ROAR_WIND`): at a phase change the hunch for 18 ticks, then the roar's two
  strike drawings in turn, the move's way back up after it; a boss without a `roar` move keeps its main windup.
- **His windup mark** (game/fx_view.gd `A_TELL_STYLE` "dots"): typing dots, twelve groups of a chat's three dots round him,
  one group at a time from the top, whole in the pink in the windup's last quarter (his rings and his slam).
- **A move of several volleys holds its blow** (figures.json `volley_strike`, game/main.gd `_a_volleys_out`): while the Core
  still has volleys of his move to fire (`CoreSim._volleys`, read only), he shows the move's strike, not his idle: the typing
  spirals spin the whole spiral (`mv_meta` `strike_cycle` 4 and 3), the tide's walls keep his claws on the floor.
- **The swell puffs up** (ops `p4-swell`): his crossed arms are dark on his dark suit, so through the hold of chat_ring,
  doomscroll and cth_stars the bubble head grows a row, two, three, two (op `stretch` in the head).
- The side picture came three-quarter, turned to the viewer, and is not used (`no_side_sheet`): the side row's blow is the
  action sheet's profile, so he does not turn when he winds up; the side windup's cloud wing is laid in (ops `p4-wing`).
