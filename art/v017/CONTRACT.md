# v0.17 art: the asset contract (style A, dark floor)

Mark's call (mail of 24 Dec 2026, on the style previews of #122): style **A "voor nu"**; B and C
no; "Wat wel leuk is: een dark floor, wat conceptueel in B is getoond. Hartjes leuk." So v0.17 is
drawn in A (crisp, more contrast, a 1 px ink outline `#14121c` round every character, limb and held
thing, saturation up about 30 %, the colleagues the brightest things in the room) on a **dark
floor** (B's idea, A's even readability: no silhouettes, no dark-on-dark).

The reference for the look is style A's preview on branch `preview/style-a`
(`art/style-previews/a/build.py`, `art/style-previews/a/check.png`,
`art/style-previews/CONTRACT.md`): read it with `git show preview/style-a:<path>`. Its part rig
(two-bone limbs, the old head on top, each part outlined) is the method to reuse; its sheared torso is
not (since round 8 no row or column of a body, head or prop is ever slid: poses come from hips, knees, a drawn torso and the arms).

Rules (AGENTS.md 1-3): our own art; no names of games, studios or artists anywhere (files,
prompts, comments); no gore (a colleague is *freed*: glitch pixels, then a confused plain
colleague; no blood, no bodily fluids); no text, letters or digits in any image. Deterministic
scripts (fixed seeds), run as
`cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/build.py`.
Provenance (model, date, method, repository sprites used) in `art/v017/README.md`.

## 1. Enemy sheets: eight types, seven poses

| Type (enemies.json id) | Sheet base | Its moves (tell kind -> row set) | Gait (walk row) |
|---|---|---|---|
| De Klant `de_klant` | `de-klant` | dash `klant_storm` -> A; aimed shot `klant_complaint` and the 3-card yell `klant_rant` -> B | a heavy impatient stomp |
| De Stagiair `de_stagiair` | `de-stagiair` | dash `stagiair_eager` -> A | a quick scurry, bouncing |
| De Projectmanager `de_projectmanager` | `de-projectmanager` | aimed shot `pm_ticket` -> A; rally `pm_push` -> B | a brisk, upright step |
| De Scrum Master `de_scrum_master` | `de-scrum-master` | slam `scrum_timebox` -> A; fan shot `scrum_fan` -> B | a purposeful march, arms pumping |
| De Printer `de_printer` | `de-printer` | aimed shot `printer_feed` -> A; ring `printer_toner` -> B | a printer that walks on its casters (the box stays level) |
| De Recruiter `de_recruiter` | `de-recruiter` | summon `recruit_call` -> A; dash `recruiter_pitch` -> B | a smooth, swaggering glide |
| Boss Manager `boss_manager` | `boss-manager` | fan and ring shots `memo_fan`, `memo_ring` -> A; dash `mgr_dash` -> B | a heavy, deliberate stride |
| Boss HR `boss_hr` | `boss-hr` | 3-form shot `form_burst` -> A; summon `mandatory_training` -> B; slam `hr_slam` -> C | a prim, upright glide |

Look and character come from today's strips (`themes/b_helpdesk/characters/<base>.png`) and the
preview's three (Klant, Stagiair, PM are drawn in A already: start from them, but the rows below
are the contract, not the preview's). The tells per kind are the same body language across types:
a **dash** sits back into a crouch on the back foot and digs in, a fist or the head down; an **aimed shot** raises the arm with
the thing (ticket, sheet, card) and points; a **fan** winds the arm far back with a spread of
things; a **ring** puffs up, the chest or the body swells; a **slam** goes up on the toes with the
arms (and the thing) high; a **summon** beckons, phone or hand up; a **rally** cheers, an arm
pumping. The printer says it with its body: the paper tray slides out and the lid lifts (aimed), the
whole machine swells with panels bulging and toner puffing at the seams (ring).

### Files

`themes/b_helpdesk/anim/<base>.png` (stage 0, human) and the corruption stages the old strips have:
`<base>-c1.png`, `-c2.png`, `-c3.png` for the six colleagues, `-c3.png` only for the two bosses.
A stage variant takes its head (and skin, eyes, tentacles, seams) from the old variant strip
(`characters/<base>-cN.png`) on the same new bodies and poses, so the deeper floors keep their
look. RGBA, transparent background.

### Grid

- Cell: colleagues **44 x 64**, bosses **56 x 80**. Feet on the bottom row, centred (bottom-centre
  anchored); facing **right** (the code mirrors for left). 6 columns; unused frames empty.
- Rows (row index: name, frames):

| Row | Name | Frames | Shown | Reads as |
|---|---|---|---|---|
| 0 | `idle` | 4 | standing (the code runs it at ~6 fps): a breath and a fidget of its own (the Klant taps his watch, the Stagiair bounces, the PM checks her clipboard, the Printer's status light blinks) | "not yet" |
| 1 | `walk` | 6 | moving, the gait of the table (round 3: 6 frames for all eight) | its personality |
| 2 | `windup` | 3 | move A's tell: frame 1 the start, 2 deeper, 3 the **held** tell (kept until it strikes). Frame 3 has a 1 px bright yellow contour `#ffe854` outside the ink (as in the preview) | what comes and from where |
| 3 | `attack` | 3 | move A: frame 1 the strike (the lunge, the throw, the slam's impact, a smear), frame 2 the follow-through, frame 3 the off-balance recovery: the opening to punish | "now", then "hit it now" |
| 4 | `hit` | 2 | a hit lands: 1 thrown back, eyes shut; 2 half way back | it felt that |
| 5 | `death` | 6 | freed (no gore): 1 a jolt, body stiff, eyes flare white; 2 and 3 the AI is pushed out, and the figure stays this colleague (round 10): in frame 2 only 3-4 bands of rows slip sideways by 1-2 px, the head whole and the ink outline closed, teal `#4fe3d0` and violet `#9a6bff` peeling off the edges (a fringe at the ends of the slipped bands, a few flakes drifting up; none on the face); frame 3 breaks up more (5-6 bands up to 3 px, one may pass through the chin, two dead scan lines `#5c3eb0` inside the body, more flakes) but the silhouette is still the colleague's; 4 the plain colleague (plain white eyes with dark pupils, no teal anywhere) dazed, a hand at the head; 5 and 6 two steps of a confused walk away. The printer: 4-6 a plain printer, screen dark, a sheet sliding out, a small hop | gone, harmlessly |
| 6 | `surprised` | 5 | 1 a startled recoil away from the player (feet 3 px off the ground, hands up near the face); 2 landed, leaning back, eyes wide (coming in); 3 dazed with stars (a dash into a wall); 4-5 the roar of a boss's phase change (inhale and swell, then mouth wide and arms thrown wide). No contour | "!" without a "!" |
| 7 | `windup_b` | 3 | move B's tell, as row 2 (frame 3 held, yellow contour) | |
| 8 | `attack_b` | 3 | move B, as row 3 | |
| 9 | `windup_c` | 3 | move C's tell | |
| 10 | `attack_c` | 3 | move C (Klant's rant, the Manager's memo ring, HR's slam) | |
| 11 | `turn` | 1 | round 9: frame 0 only: the body square to us, three-quarter between facing right and facing left (a drawn front head, both shoes toe-on, the thing still carried; the printer its front face). For the 3-4 ticks in which the facing flips. No contour. Corruption stages too | "it turns round", not a mirror flip |
| 11 | `prop` (frame 6 of row 11) | 1 | anim pass round 5: what the freed colleague dropped, lying on the floor where it lands in death frame 3, in the cell's own coordinates (the death frames 3-6 are drawn without it; the game lays it on the floor under the characters at the landing and leaves it there until the room changes, game/main.gd `_drop_prop`). Empty for a type that carries nothing (the Klant, the Printer) | "it left that behind" |

| 12 | `run` | 4 | round 10: every type. Two frames a step: 1 and 3 the **contact** (the front foot lands flat a little ahead of the hips, the knee gives, the other leg folded up behind with its heel high), 2 and 4 the **flight** (both feet off the floor: the leg that pushed long behind on its toe, the other knee driven forward, the body 2-3 px higher). The torso drives forward as a drawn shape (chest block ahead of the hips, round back, front shoulder down, head out in front): nothing is slid. Arms pump bent at the elbow (the near elbow out behind like a piston, the far fist punched out in front), never across the chest; what is carried is clamped tight (the tray and the hourglass to the chest, the clipboard under the arm, the Manager's pile under his arm and his mug pulled in, HR's binder hugged). The Printer: a scoot, nose up on its back caster, the box low, the casters half a turn a frame, the lid chattering, dust and streaks behind. No contour. For the Stagiair's bursts, the Scrum Master's charges, the Klant at full surge and any fast run | "it is coming fast" |

Since round 10 every sheet has thirteen rows (row 11 is `turn`, row 12 `run`): a colleague's is 264 x 832 (6 x 44 by
13 x 64), a boss's 336 x 1040; rows a type has no move for stay empty (the Stagiair's 7-10, rows
9-10 of the types without a move C).

- **Stride** (round 10): in the walk the standing foot goes back along the floor by the same whole
  number of pixels between every two frames (also from the passing frame to the next contact),
  and in the run the foot that lands in a contact frame is a fixed number of pixels further back
  in the flight frame after it. `art/v017/stride.py` measures both in the drawn sheets (by the
  shoes' sole colour), refuses a walk that is not constant, and writes them to `enemies.json` as
  `anim.stride` = [walk px per frame, run px per frame] (sheet pixels; the game converts), so the
  feet can be pinned to the floor: advance one frame per `stride` pixels of ground covered. Now:
  Klant [5, 15], Stagiair [4, 13], Projectmanager [5, 15], Scrum Master [5, 15], Recruiter
  [5, 16], Manager [8, 19], HR [5, 14]; the Printer [3, 6] is not a foot but the distance its 5 px
  casters roll (a quarter turn a walk frame, half a turn a run frame). The same script merges
  `anchors.json` into `anim.aim`.
- **No sheared bodies** (round 8, kept): `render()` refuses lean/tilt/sway/rock/tip. A tailored
  torso (`cut` + `profile` on a type: the Manager's suit, the Klant's coat) is drawn from a
  profile of half-widths, with sloping shoulders, planes in three values and fold clusters; a
  hanging arm keeps an ink line between sleeve and body, and stands off it where the pose allows.
- **Possessed eyes** (rows 0-4, 6-10 and death frames 1-3): the teal of the old strips, a pixel
  colour with g > 0.59, b > 0.51, r < 0.59 and g - r > 0.23 (the game lights those pixels with a
  glow; `game/main.gd` `_glow_texture`). No other teal on the body (the glow would light it too),
  except the glitch pixels of death frames 2-3.
- Readable at 1x on a dark floor (see §3): the figure's mid-tones well above the floor's, the ink
  outline closed all round, the held tell frame clearly bigger and different from idle in
  silhouette (judge it in greyscale too).
- Bosses read as bosses: bigger, heavier, a stronger silhouette; same rules.

## 2. Hearts and pickups (HUD)

- `themes/b_helpdesk/hud/hearts.png`: 8 frames of **11 x 10** in a row (88 x 10): red full, red
  half (left half filled), red empty (outline only, dark inside), backup full, backup half,
  overworked full, overworked half, overworked empty. Shapes differ, not only colour (AGENTS.md
  rule 8): red = a plain round heart with a highlight; **Noodstroom / backup** = battery amber
  (`#f2b13a`-ish) with two plug pins on top and a small bolt; **Overwerkt / overworked** =
  slate-violet (`#7a6c9c`-ish), cracked down the middle with a darker crack line. Each readable on
  the HUD's ink `#14121c` and in greyscale.
- `themes/b_helpdesk/props/uptime.png` (the heart pickup, about 14 x 14) and
  `themes/b_helpdesk/props/firewall.png` (now the **backup heart** pickup, about 14 x 14): redraw both
  in A (outlined, a 1 px light rim so they pop on the dark floor). Keep the file names.

## 3. The style pass over everything else (a second script)

`art/v017/style_pass.py`, idempotent from the originals (it reads the originals from git:
`git show d1c6d72:<path>`, so running it twice gives the same files):

- **Characters**: every PNG in `themes/b_helpdesk/characters/` (all colleague strips, their
  variants, `-yell` frames, bosses, greats, NPCs, the four player characters `speler*`) and every
  strip in `themes/b_helpdesk/wear/`: saturation up about 30 % and a 1 px ink outline `#14121c` on
  the transparent pixels next to the sprite, per frame (never across frame borders; a frame whose
  silhouette touches its cell edge just gets no outline on that side). Keep the possessed teal
  inside the glow rule above.
- **Props and furniture** (`themes/b_helpdesk/room/*.png` furniture, `props/` furniture-like
  sprites that stand in rooms): a little greyer and cooler (saturation down ~20 %), outlined the
  same way, so the colleagues stand out.
- **The dark floor**: the room bases `themes/b_helpdesk/room/base*.png` and every look folder's
  `room/<look>/base*.png`: the walkable floor (below the back wall, inside the side walls; read
  `game/room_view.gd` and `core/room_layout.gd` for the rectangle) becomes **dark and calm**: a
  deep blue-slate carpet (luminance roughly 12-18 % where it was 35-60 %), the washed-out checker
  and the big light cones flattened into at most a few soft, low pools of light (B's idea, but
  quiet: a pool may lift the floor by a few percent, never enough to swallow a character's
  outline). Keep each look's own colour family (the server room stays cool, HR stays warm), just
  dark. Walls, doors and the back-wall decor stay readable, a step lighter than the floor.
- The inner wall blocks are drawn by code from palette tokens (`themes/b_helpdesk/theme.json`
  `palette`, read `game/room_view.gd` `_draw_inner_walls`): you may change only those palette
  values (darker, greyer, so they sit between floor and characters). No other edits to
  `theme.json`.

Outputs only under `art/v017/`, `themes/b_helpdesk/anim/`, `themes/b_helpdesk/hud/`, and the
listed PNGs in place. No `.gd`, no other JSON. Make a `check.png` per script (a composed still at 2x:
the sheets laid out with row labels drawn as coloured bars, not text; a room base before and after;
a few outlined strips) and look at it before handing back.

## Review rounds (24 Dec 2026)

After the first independent reviews the contract grew: the held tell's contour colour says the
threat class (projectile lemon `#fff05a`, body hit vermilion `#ff4a2b`, harmless orchid `#d896ff`);
the thrown thing of a directional set is not drawn in the held tell and strike frames but in
`anim/<sheet>-aim.png` (16x16 cells A, B, C, pointing right, grip at (3, 8)), turned to the aim by
the code at the hand given in `art/v017/anchors.json` (merged into `enemies.json` `anim.aim`);
`hud/hearts.png` has 12 frames (the half containers 8-11) and `hud/backup-break.png` 3.
