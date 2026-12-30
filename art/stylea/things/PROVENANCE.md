# Provenance of style A's things

Everything under `themes/b_helpdesk/stylea/` in `props/`, `projectiles/`, `fx/`, `hud/` and
`title/` that is no furniture (the room's). 28 Dec 2026. `build.py` builds all of it again and
checks it (sizes multiples of 4, alpha 0 or 255, palette colours only).

## Generated (4 pictures in `src/`, 57 in the game)

- **Model:** agy `generate_image` (Google's image model through the Antigravity CLI, Mark's Ultra
  login), called by `gen.sh`. **Date:** 28 Dec 2026.
- **Reference:** `docs/images/art-overhaul/frame-a-pixel-office.jpg` (our own style frame A),
  for every picture (`refs.json`).
- **Prompts:** `prompts/<name>.txt`, the wording behind the kept picture. None names a game, a
  studio or an artist; none asks for text.
- **Edits:** none on `src/` (as delivered). Everything after is `build.py`: read on the sheet's
  own pixel grid, brought to the footprint by dropping whole rows and columns (`sizes.json` has
  the size read and the size kept per piece), master palette, ink outline.

| Source | Used for | Tries |
|---|---|---|
| `src/computers.jpg` | `props/screen*.png`, `props/crt*.png`, `props/tower*.png` (45: three computers on their carts, each with four screen faces and three hit stages, the suspicious monitor's two faces, the broken heap) | 2: the first sheet's computers stood turned at an angle and half again too large; made again asking for a flat front view and a small figure |
| `src/terminals.jpg` | `props/terminal.png`, `terminal-b.png`, `terminal-c.png` and their `-lit` looks | 3: turned at an angle; then front view; then asked smaller (the model drew the same number of pixels larger; the third is kept) |
| `src/vending.jpg` | `props/vending-snack.png`, `vending-coffee.png` (and `-lit`), `vending-empty.png` | 4: one call failed on the service's capacity; then two sizes, the last kept |
| `src/title.jpg` | `title/title.png`: only the furniture along the wall is the generated picture (640 x 360 by its own pixels, the palette, no dither); the wall, the floor's tiles, the doorway, its beam and the screens' light are painted in code in flat steps (`build.py` `title`) | 1 (an earlier call had a wrong reference path and made nothing) |

**Painted on the cut sprites by code** (so a variant differs from its base only where it should):
what a screen shows (the model leaves every screen flat magenta: the AI's teal face, the
four-paned window, the pear, the console with the bird, the browser, the spreadsheet, a
terminal's dim or lit text), the cracks and dead band of the hit stages, the unlit vending
machines (everything inside the outline a step dimmer).

## Drawn in code (`draw.py`: 15 pictures; `fx.py`: shots, trails, bursts, dust)

No model and no pixel of the game's sprites: each is drawn at its style A size from shapes and
small pixel maps, with the game's sprite of the same path as the design to follow (what the
thing is, its shape family, its colour role).

`draw.py`:

- `hud/hearts.png` (12 frames), `hud/backup-break.png` (3)
- `props/uptime.png`, `firewall.png`, `coin.png`, `parcel.png`, `parcel-open.png`,
  `lunchbox.png`, `lunchbox-open.png`, `pedestal.png`, `lift.png`
- `props/envelope.png`, `envelope-open.png`, `envelope-lit.png` (mechanics audit, 30 Dec 2026:
  the performance review's envelope on its side table; the look had fallen back to the game's own)

`fx.py` (phase 1b, 28 Dec 2026, drawn a third time after the second gate: "shots are small
saturated icons with a stub tail", "bursts are flat vector-like stars, smoke is grey triangles"):

- **Shots**, each a small scene of shapes drawn once per direction (16, or 1 for a shot the game
  never turns), so every direction has its own closed rim and its light from the top left, and
  a face or a keyboard is never upside down: a pale face, a rim of the hue, one pixel of glow.
  `projectiles/<name>.png` is the shot pointing right, `projectiles/a16/<name>.png` its
  directions. The enemy's (pink, after frame A's ticket): `e-ticket`, `e-complaint`, `e-parcel`,
  `e-keycap`, `e-circle`, `e-chat`, `e-coffee`, `e-diamond`, `e-memo`, `e-form`, `e-fish`,
  `e-crescent`. The player's (cyan rim and glow): `default` and the item skins `stressball`,
  `keyboard`, `phone`, `mug`, `receipt`, `rubberband`, `invite`, `coffee-pod`, `lunchbox`,
  `monday-mail`, `pencil`, `staple`, `paper-plane`, `tape-roll`, `sticky-note`, `page`,
  `gossip`, `mouse`, `eraser`, `cake`, `confetti`; the two beams the game stretches (`beam`,
  `label-strip`) and `trail-cable` are single pictures.
- **Trails** `projectiles/a16/trail-<hue>-<back>.png`: frame A's streak (a wedge that thins in
  steps, single pixels with gaps, loose dashes beside it, the hue going darker), 16 directions
  x 4 rows (short and long, two phases each). The baked stub tails of the first two rounds are
  gone. `stylea/shots.json` is the table the game reads (`game/stylea/shots.gd`).
- **Bursts** `fx/boom-0..5.png`, **dust** `props/dust-0..2.png`, `fx/spark.png`, and new
  `fx/hit.png` (a shot landing, 2 x 3 frames), `fx/muzzle.png` (2), `fx/puff.png` (a freed
  colleague's puff, 5), `fx/scorch.png`: clusters of round pixel puffs in three flat steps lit
  from the top left with a rim of their own dark hue, sparks as stepped dashes with a white
  head; the spots come from fixed seeds (numpy's generator), so a build gives the same pixels.

**After the third gate (29 Dec 2026)**, all in `fx.py`: a direction between the eight main ones
is drawn on the slope of one in two, so edges are regular stairs; the card family has one bold
mark each and its own outline (the ticket's notches two pixels deep); a trail leaves its shot at
two thirds of the shot's height and tapers over 1.35 of its length in three tones, then loose
pixels (`trail-<hue>-<back>-<height>-<length>.png`); bursts, smoke and dust are single irregular
masses in three flat tones with one light for the whole mass, no rim on smoke and dust, late
frames ragged pieces and square sparks; a hit is a knot for its first frame and a few pixels
after it.

**The familiars** (`characters/duck.png`, `fan.png`, `snort.png`, `snorkast.png`, 4 x 16 x 16
each) are drawn in code in `fx.py` since that gate: 13-14 pixels high (two thirds of a hero's
head), one ink outline, a flat shadow, no model. The larger strips of the round before (three
of them generated) are no longer in the game; how they were made stays in
`PROVENANCE-familiars.md`, with `familiars.py`, its prompts and its sources, as a record.

**Phase 1c (after the fifth gate, 7.8 and 6 against a goal of 8)**, all drawn in code in `fx.py`
(no model, nothing generated):

- **Trails**: no longer one solid wedge ("an icicle") but frame A's streaks: three thin lines of
  light that leave the shot at different heights and lengths, the middle one two pixels high by
  the shot, each breaking into dashes, and two loose sparks. Same sheets (16 directions x 4 rows).
- **Shots**: the four-pane parcel is 10 x 8 (was 12 x 10) with the short streaks; the keycap's
  top is a solid block (its thin frame broke on the slanted directions); the keyboard has two
  rows of keys in three long blocks; the stress ball is never turned: its face stays upright and
  it looks where it flies (two pictures, `"face": "mirror"` in the table).
- **Beams** (`beam`, `label-strip`): the picture is the beam pointing right; the game draws its
  sixteen directions itself from the bands in `shots.json` `beams` (`game/stylea/shots.gd`
  `beam_atlas`, the same rule as `beam_colour` here): a pale core, the light cyan, the cyan rim,
  a row of glow, a rounded head, a tail that narrows, darkens and breaks into dashes.
- **The computer's burst** (`fx/boom-0..5.png`): ONE mass that grows out of the wreck (its foot
  stays on the screen): a white knot with crackles, the screen's cyan, smoke in the wreck's grey
  closing round the light, pieces of the beige case and the grey frame thrown out and falling,
  the smoke lifting off in ragged pieces. No violet. `fx/boom-floor.png` (3 x 96 x 48) is the
  step of light it throws on the floor for its first third.
- **The freed pop** (`fx/puff.png`): a knot that tears open upwards into a leaning wisp and
  three uneven pieces (it was a round pop opening into eight even beads).
- **Familiars**: the figures' solid oval shadow (three whole rows; it was a comb of every other
  pixel).
- **Who throws what** (`SWAP`, `SIDES`): every shot is built a second time with the sides
  swapped to match frame A (the player pink with a pale core, the enemy amber with a white
  core) under `projectiles/a16/swap/`, with `fx/hit-swap.png` and `fx/muzzle-swap.png`;
  `"sides"` in `shots.json` picks the set (`"game"`: as it is, the default; `"frame-a"`).
  Change `SIDES` here and rebuild, or edit the one word in `shots.json`.
- A trail sheet no shot asks for any more is removed by the build (with its `.import`).

## Phase 3: a department's own computers and lore terminal (30 Dec 2026)

`build.py` `computers_look`: one sheet per department (`src/computers-<look>.*`): three computers and the broken heap on the department's own stand, and its low lore terminal, under `props/<look>/` with the Helpdesk's names, faces, cracks and lit look; `game/object_layer.gd` takes a department's own file on its floors. Style A shows only the low terminal (`terminal-c`), so that is the one a department has. The screens' middles go to `screens-looks.json` for the room's light.

- **Marketing** (`src/computers-marketing.jpg`): a white display plinth with a muted violet band under a white monitor, a white all-in-one, a tablet beside a small monitor; the heap on the plinth; a white laptop on a slim standing table with a succulent. Floor 4's gate saw the halls and closets carry only the Helpdesk's hazard carts and beige monitors. Two tries (the first failed at the service, no capacity).
- **Floors 5-7** (`src/computers-service.jpg`, `computers-server.jpg`, `computers-board.jpg`): the same three computers on a grey drawer pedestal, a black server cart and a dark wood side table, their heaps, and a laptop on a grey standing table, a rugged laptop on a black metal table, a silver laptop on a wood lectern. Server and board one try each, service two (the first failed at the service, no picture).
- **Model:** agy `generate_image`, `gen.sh` (phase-3 quota logger); 30 Dec 2026; reference `frames/frame-a-pixel-office.jpg`. **Prompts:** `prompts/computers-<look>.txt` (magenta screens, no hazard stripes, no beige, no bright pink, no text or logos).
- **Edits:** none on the pictures. An all-in-one's maker's mark on its chin takes the chin's colour (`_plain_chin`); a second, smaller screen (Marketing's tablet, the server room's drawer) is dark glass and the face goes on the largest (`_one_screen`); a department's heap stays on its whole stand (56 x 48); `fit` takes up to three passes where one cannot reach the size (no two touching lines go in one pass).

## Phase 4: floors 8-10's computers and lore terminal (30 Dec 2026)

- **Floors 8-10** (`src/computers-cloud.jpg`, `computers-upper.jpg`, `computers-roof.jpg`): the three computers on a low black equipment rack with a vent grille (the Cloud), on a white marble side table with brass legs (the penthouse), on a grey flight case with black corners and a yellow stripe (the roof); their heaps; a laptop on a white pedestal, a silver laptop on a marble plinth, a rugged laptop on a tripod stand. Built by `computers_look` as floors 5-7's (`props/<look>/`; `screens-looks.json`, `sizes.json` gain their entries).
- **Model:** agy `generate_image`, `gen.sh` (phase-3 quota logger, pipeline `p4-rooms810`); 30 Dec 2026; reference `frames/frame-a-pixel-office.jpg`. **Tries:** upper and roof one each; the Cloud two (the first call returned the reference picture itself, discarded). **Prompts:** `prompts/computers-<look>.txt`.
- **Edits:** none on the pictures.

### Phase 4, floors 11-12 (30 Dec 2026)

- `src/computers-strato.jpg` (one try), `src/computers-orbit.jpg` (two tries, the first failed): agy `generate_image` via `gen.sh`, reference `frames/frame-a-pixel-office.jpg`, prompts `prompts/computers-strato.txt`, `computers-orbit.txt`; built by `computers_look` into `props/strato/`, `props/orbit/` with no hand edits.
