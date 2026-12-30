# Style A: the style lock

28 Dec 2026. Mark chose style A for the whole game (mail, 28 Dec 2026, 19:28, issue #158):
"Stijl A. 100% it's fucking awesome. If we can do the full game like that I will be happy. [...]
I don't care how long it takes. Quality over quantity. Always."

This page is the lock: what every style A picture has in common, how big things are, how a sheet
is laid out, and how a picture gets from the image model into the game. The reference is style
frame A (`docs/images/art-overhaul/frame-a-pixel-office.jpg`) and the slice that was made after it
(`art/slices/`, PRs #157 and #159). A new asset that follows this page does not need a new
decision; a change to this page does.

The conversion runs in phases (`docs/plans/art-overhaul.md`, "The conversion"). Until Mark's go
style A is behind a flag: `--look=a` on the command line, `?look=a` on the Web, `look=a` in a
preview build's `preview.cfg`. Without the flag nothing changes.

## 1. The grid

| | |
|---|---|
| Screen | **640 x 360 pixels**, scaled to the window by whole numbers only (1x at 844 x 390, 2x at 1280 x 720, 3x at 1920 x 1080); black bars for the rest |
| World | the Core's room is 960 x 540 units: **1.5 units a pixel**, the same in x and y (the room is seen from the front, as the game's rooms are; the slice's lower camera is gone, see §8) |
| Layout | the view code keeps its 480 x 270 layout units; one layout unit is 4/3 pixel (`GameView.A_K`). Style A art has 4/3 as many pixels as the layout size of what it replaces |
| Pixels | every sprite pixel is one screen pixel. Nothing is scaled, turned or drawn between pixels; a sprite moves in whole pixels |
| Sizes | a picture's width and height are multiples of 4 (so its layout size is whole) |
| Zoom | phase 3: the world is shown **20/17 as large as the HUD** (`GameView.A_ZOOM`, about 1.18): the screen shows a window of **544 x 306** of the room's 640 x 360 pixels, so the room on the screen is 85% as large and every figure reads larger (Mark, 30 Dec 2026: "de room 15% kleiner"). The HUD keeps its pixel size. See "The zoom" below |

**The zoom** (phase 3). Presentation only: the Core, its rooms (960 x 540 units), its bodies, its
units and the seeds do not change, and the room's pictures are the same 1.5 units a pixel. The
world's nodes draw as before, every sprite pixel on one pixel of the 640 x 360 grid, but on a
buffer of their own: a SubViewport that shares the game's canvas and draws only the world (the
HUD's nodes are on visibility layer 2, which it leaves out and the window's own picture alone
shows; `game/stylea/world_zoom.gd`), 544 x 306 pixels, the window of the room the camera looks
through. The window's own picture is the HUD alone on a see-through ground. The palette pass puts
the world through the look-up once at its own 544 x 306 (a small picture of its own) and then lays
the two together in one draw at the screen's own resolution (`palette_pass.gd` `SHADER_ZOOM`):
the HUD at its whole-number scale as before, the world's finished picture 20/17 as large, each
screen pixel taking the world pixel at its centre, unfiltered. Where the HUD is not, that is the
world's finished pixel as it is; only the HUD's pixels, and the world under a see-through HUD (with
the world's own dither cells there, so a block stays one colour under a menu's veil), go through the
look-up at the screen's size (code review M2: the look-up per screen pixel was 9x the work at 1080p;
under llvmpipe at 1920 x 1080 the frame rate went from about 43 to 49, unzoomed is about 78). So no sprite is
ever scaled or drawn between pixels on its buffer, no colour comes between two pixels, and every
world pixel is one block of the screen's pixels: at 1920 x 1080 three or four across (3.53 on
average), at 1280 x 720 two or three. Which blocks are three and which four is fixed to the
screen, so what moves over the screen (a figure walking, the world under a camera move) shows a
column or a row one screen pixel wider or narrower as it goes: at 1080p one screen pixel in 3.5,
never a pixel of the art lost or doubled. At 1x (a window under 1280 x 720) a world pixel is one
or two screen pixels: there the zoom costs evenness, as the touch layout's fractional stretch
already does. A screenshot is made at 1920 x
1080 and a recording at 1280 x 720, whatever the window (as the player sees it: `gate.sh` makes its
GIF at 1x); a figure's reel (`--reel-of`) is cut from the world's own 544 x 306 after the look-up,
128 x 128 whole world pixels as before the zoom (code review M4). Without a screen (the tests) or without
the palette pass there is no zoom; `--no-zoom` / `?zoom=0` turns it off to compare, and
`A_ZOOM = 1.0` turns it off for good (the one number to tune: 20/17 keeps the window whole
pixels; 8/7 would be 560 x 315, 7/6 is not whole).

The camera (`main.gd` `_update_zoom_cam`) keeps the hero in the middle of what is seen across and
60% of the way down under the HUD's band (`StyleZoom.FOCUS_Y`: the back wall, the room's face and its
doors, stays in sight longer than the front strip), pulled towards a boss as the hall camera is
(arena `camera`), eased (0.12 a frame at 60 fps, as fast per second at any frame rate), on whole
buffer pixels, and stops at the edges of the
room's frame (an ordinary room's 640 x 360, a hall's own larger picture): a wall, and a door in
it, is on the screen whenever the hero is near it. In a closet or a hall it keeps to the open part
and its doors with their walls, and what of that fits on the screen stands in the middle of it (a
corridor from top to bottom stays centred); what does not fit follows the hero between its walls,
both bounds inside the frame (`StyleZoom.cam_want`; code review M1: a closet with a top door and no
bottom door had them crossed, and the room slid against the hero; a test runs every shape and door
combination). The pointer aims through it, less the screen shake (`main.gd` `_mouse_world`). What the screen does not show is marked on its edge (§11).

Motion on top of the frames is allowed only in whole pixels: a one-pixel drop, a two-pixel
knock-back, a white frame for a hit, flicker for leaving. No squash, no lean, no rotation, no
fade through half-transparent pixels (alpha is 0 or 255 in every sprite).

A big figure shows no recoil drawing in a move, while dazed after one or within 24 ticks of a blow:
its outline flashes on the drawing it shows. Through a gap of a tick or two inside a move (between
two dashes, a windup and its blow) it holds the move's last drawing (four ticks at most). Only a
blow that carries the figure (a dash, a bounce) turns it the way it flies.

The hit's white frame (phase 3): two ticks, at most one every 15 ticks for a colleague or a small
thing. A big figure (a boss, a group, anything 60 pixels and taller: `StyleFigures.big`) shows only
its outline in white, the drawing unchanged, at most one every 30 ticks: a whole white boss, or a
banner of three people, strobed as a block under steady fire. On a small thing (a hurtbox under a
colleague's height) a shot's impact sparks sit on its edge towards the shot, without the knot, so the
thing stays in sight.

A mood on the hero (v0.16's mood looks; mechanics audit, 30 Dec 2026) is never a tint, which the
palette pass would dither on the figure: Monday drops the hero a pixel and turns its outline a cool
grey (`#99AFBA`), Weekend turns the outline amber (`#D9A51E`, a step brighter by turns), Deadline
Panic jitters it a pixel (main.gd `_a_mood`). A Senior form, still the game's own strip, blinks
with the same pale outline as the hero's sheet, never half-transparent.

## 2. The palette

**105 colours, one palette for the whole game**: `art/stylea/palette.json`, written by
`art/stylea/palette.py` (run it again and nothing changes). Five parts:

1. the theme's 22 colour tokens (`theme.json` `palette`: the HUD, the statuses and the effects
   are written in them);
2. hand-picked ramps for what the frame does not show but the game needs: green (plants,
   uptime), red (hearts, alerts), blue (screens, firewall), yellow, cyan (what possesses), pink
   (tickets), violet (the void, the door), orange (the hero), two skin ramps, olive, white, ink,
   and the frame's own slate-to-teal floor ramp;
3. the rest from style frame A and the slice's figures (k-means in Lab, no RNG), at least 5.5
   Delta-E away from every colour already in;
4. seven in-between tones for the room's light, appended in phase 1c (issue #163) and measured
   on the frame: the floor under the violet of the way on (`#3D4768`, `#624C8C`, `#9558C0`),
   the floor under an amber screen (`#3F4D4A`, `#5A5C50`), the back wall's mid tone (`#5B6D74`)
   and a floor dark between the two darkest teals (`#1B2E38`).
5. two pink floor tones, appended in phase 3 (issue #170): a pink sign's pool on a teal floor
   (`#5B3556`, `#75345E`), dark tints and never the shots' pink; the light has a fourth hue,
   `pink`, used by Marketing's neon heart.

The first 96 (parts 1 to 3) and their order never change, and a new colour is only ever
appended: a picture made on the palette stays on it.

The slice's own palette (`art/slices/palette-a.json`) had 49 of its 96 colours in one dark teal
corner and no green, red, cyan or white; it stays with the slice and is not used by the game.

**Enforced twice.**

- **In the files:** every picture under `themes/b_helpdesk/stylea/` holds only palette colours
  and alpha 0 or 255 (`tests/unit/test_style_a.gd`, in CI).
- **On the screen:** the game's last pass (`game/stylea/palette_pass.gd`) sends every screen
  pixel to its nearest palette colour through a look-up picture
  (`stylea/palette-lut.png`, 64 x 64 x 64 cells). A pixel that is on the palette passes
  unchanged. A pixel that is not (a light, a tint, a flash, art not yet converted) gets an
  ordered 4 x 4 dither of one cell before the look-up, so a soft glow becomes a pattern of two
  palette colours and not a band. So the screen never shows a colour off the palette, converted or not.
  The pass does not read the screen back: the game draws into the window's own 640 x 360
  picture, and a second 640 x 360 target holding one rectangle (that picture through the
  look-up) is what is put on the screen, on the rectangle the window worked out for itself
  (`PalettePass`, through the rendering server). Nothing in the scene moves, so scaling and
  input are the window's own. Whoever reads the picture in style A asks `PalettePass.shot()`;
  the root's own texture is the picture before the palette. (`?pass=screen` in a preview is the
  old way, a layer that reads the screen, kept to measure against; `?pass=0`, `?pass=copy`.)

## 3. Outline

- Every figure, prop and pickup has a **one-pixel outline** in the ink colour (`#14121C`), closed,
  also along the bottom. The build adds it where a sheet has a light edge.
- The room (walls, floor, what hangs on a wall) has **no ink outline**: it is separated by
  value. That is what keeps figures in front of the room (review of the slice: "the figures'
  outlines are heavier than the room's" is the wanted direction, kept on purpose).
- Inner lines are one pixel, a darker step of the colour they part, never ink (ink inside reads
  as a hole), except eyes and mouths.
- Shots and effects have no ink outline but a one-pixel dark rim of their own hue, so a pink
  ticket over a pink glow still has an edge (AGENTS.md rule 8: enemy shots differ by shape).

## 4. Light and dither

- **Light comes from the top left**, three steps per material: light, base, shade. A fourth,
  darker step only where one thing stands in front of another.
- **Rooms are dark and cool, things that matter glow.** The floor and walls stay in the slate
  and teal ramp; screens glow blue or teal, lamps amber, the way on violet, what is possessed
  cyan, enemy shots pink. A glow is never the same hue as the floor under it.
- **Dither only in the room's light, and only in a seam**: the two or three pixels between two
  flat steps of a glow or of the door's beam, and the soft fringe of a halo on the back wall;
  an ordered 4 x 4 pattern of two neighbouring ramp colours. Never a field of it over the floor.
  **Never on a figure, a prop, a shot or the HUD**: those are flat steps.
- A figure does not take the room's light. It reads by its outline. (The slice's style B did; A
  never.)
- **Light is a remap inside the palette, never a blend** (`game/stylea/glow_view.gd`, one pass
  over the room's base, under the furniture and the figures). Per pixel it finds the dark
  (towards walls and corners, per tile; under furniture) and the strongest hue of light (violet
  from an open door, amber or cyan from a lit screen), brings each to a flat step and looks up
  what that palette colour becomes at that step (`stylea/room/light.json`, picked by hand in
  `art/stylea/room/light.py`). So tiles and joints stay apart at every strength and no colour
  off the palette is asked for. A blended tint came out of the palette pass as a mesh or as a
  wrong hue (violet added to teal is blue), twice; this is why.
- **A light tints the floor** (phase 1c, the palette's seven light tones). The way on's beam is
  three flat stretches: `#9558C0` in the first half tile at the sill, `#624C8C` over its middle,
  `#3D4768` (close to the teal in value) to its end; joints a darker step, so the tiles show.
  An amber screen's pool is `#3F4D4A` and, right at the screen, `#5A5C50`: no orange, brown or
  grey on the floor. A halo on the back wall is one wide flat step with a dithered fringe.
- **One light wins per pixel** (the strongest hue; lights of one hue add up); a desk with two
  screens has two pools side by side. **No glow without a source in sight**: a monitor seen
  from behind gives none, nor a screen outside the picture.
- **A pool is light falling on the floor, not a decal** (phase 3, floor 5's gate round 2: "flat
  one-tone hard-edged pools read as rugs; the one under the queue sign is muddy khaki"). On
  Service's floor a pool is three or four steps of its own screen's hue: its outer band a tint of
  the slate's own value (teal `#284350`, warm `#4B3F3A`), so its rim is a change of hue and not an
  edge, then a step or two towards its source (cyan `#2D4A54`, `#315E70`, `#3B6379`; amber, warm
  greys, `#6C5949`, `#937A5D`, never the olive `#5A5C50` or an orange brown), with a seam of three
  pixels between two steps; about a screen and a half wide, from the furniture's foot. A wall
  piece's pool begins on the skirting right under its halo (look_geo `hang_pool`), so the light
  runs from the halo over the skirting onto the floor, never a half-disc loose at the skirting. A
  glowing wall piece's halo is two steps: a band of the light right round the piece and a wider one
  of the plaster's own value in the light's hue (the amber sign's warm, `#C8B48E` and `#937A5D`),
  with a dithered fringe. The Server room (floor 6's gate round 2) has the same pools, seams and
  `hang_pool` on its teal raised floor: a cyan pool's outer band is the bevel's `#284350`, then
  `#2D4A54`, `#315E70`, `#3B6379` towards the screen; its metal wall's halo `#5F828D` round the piece
  and `#3B6379` beyond it. Each server rack's front of status lights throws a faint strip, two pools
  side by side in front of its foot (an open cabinet a fainter one): the LEDs are sources in sight.
  Its amber desk screen's light stays warm in every step (the metal wall `#6C5949`, `#937A5D`, the
  cream `#C8B48E` at the monitor; the floor's outer band `#4B3F3A`): its halo had turned cooler
  towards the screen. Its step under the ceiling is flat, as Service's, and its dark band's two
  darkest steps are one tone, so the band's shifted edge never checkers the south wall.
- **Every room has one strong source** (phase 3, as frame A's violet door): in Service the ticket
  kiosk of the back-wall row (in every room, `A_SET`) throws a cone of cyan on the floor in front of
  its foot, the way on's beam in its own hue (light.json: a screen's fifth number, the cone's length;
  the look's falloff along it and its edge across), and its halo on the wall. The desks' pools are
  the secondary light. In the Server room the console rack of the back-wall row (its screen lit
  cyan, `room/server/set.png`, in every room, on the copier's place first so the water cooler stays)
  throws the same cone (floor 6's gate round 2: "the server room barely glows on the floor").
  On the Board (floor 7) it is a brass standing lamp in every room (drawn by
  `build.py`, `room/board/lamp.png`), its cone amber.
- **The Board's light** (floor 7's gate round 1: "sconce and lamp pools are flat brown-grey stains;
  the halos behind screens opaque grey discs with a checkered edge; the red carpet one flat colour no
  light touches"): its pools step out from their source as Service's (the same pool sizes, `hang_pool`
  and floor seams): amber from a warm dark `#282419` through the warm greys `#4B3F3A`, `#6C5949` to
  `#937A5D`, cyan from `#1B2E38` through the teals to `#3B6379`. On the wood every halo is two flat
  steps with no seam and no fringe: amber the lit wood `#86523A` and `#AE7450` (a wall piece's band
  round it `#C89440`), cyan the teal `#2D4A54` and `#3B6379` (round 2: "hard cyan wall halos"; the outer band near the wood's
  value, a joint a step under it), never the grey `#677072`. The rug takes
  the light: amber warms it to rust and a brighter crimson (its gold thread to brass), cyan washes it
  to warm and cool greys, never the way on's violet.
  Floor 7's gate round 2 ("screen halos are opaque flat ovals that read as plates behind the screens;
  a hard grey-violet rectangle on the skirting; the cyan pool turns the rug's border into a grey
  strip; the desk lamp drops an olive stain; the band along the south wall drops tiles to ink"): a
  screen's halo on the panelling follows its frame, a rounded rectangle (a hung screen: a band of 2
  pixels and one of 5 round the screen's own rows, `build.py` `halo_rect`; a desk's screen: a glow
  round a box, look_geo `wall_halo_box`), the joints showing through both steps. Under a wall piece's
  pool the skirting keeps its own colours in the pool's two outer steps and the rug in its three, so
  only the pool's rounder middle washes them (the skirting to the teal's darks, the rug's gold to a pale
  brass, never olive). A desk lamp lights the desk top, not the floor: its screen entry's fifth
  number is -1, no pool. The amber pool's outer band is the warm grey `#302A2F`, not the olive
  `#282419`, a fleck or joint in it a step under its tile, and its seams are thin; the standing
  lamp's cone meets the floor 22 pixels wide round its foot (a sixth number), a little stronger. The
  dark band's two darkest steps on the carpet are `#0E1B23`, a step above the joints' ink (they go
  to `#0B0E14`), and the carpet has half the grain.
- **The dark** is a narrow band along the walls in close steps (`#213845`, `#1B2E38`,
  `#15242D`), its edge shifted per tile; in the middle of an open floor whole tiles are a touch
  lighter. The back wall is shaded in flat steps towards its corners with a regular two-pixel
  seam (`#5B6D74` is its mid tone); on Service the step under the ceiling is flat, no checker row
  (floor 5's gate round 2: the one place the no-dot-mesh rule slipped).
- The light's numbers (sizes, strengths, the beam's falloff, the seams) are `light.json` `geo`,
  written by `light.py` `GEO` and read by the game's pass and by `light_check.py` alike.
- **Who shoots what:** the player's shots are cyan-white, an enemy's pink, always (face, rim,
  glow, trail, hit). The frame shows its hero throwing pink tickets; the game's rule is older
  and readability goes first (AGENTS.md rule 8), so here the frame is not followed.
- **A shot leaves the hand** (phase 1d). The Core fires from the body's middle; style A draws an
  enemy's shot starting at the hand of the drawing that throws it (figures.json `hand`, per row,
  a boss's move its own; without one the middle of the chest) and
  joining its true line within 0.2 s. A fan leaves the hand dealt: each shot a step out along its
  own line (4 + 13 x level pixels, levels 0-2 picked so no two shots of the fan touch), held three
  frames, then let go no faster than half its speed: the picture is ahead of the true shot, never
  behind it, so a shot is never shown later than it is (`StyleShots.fan_levels`, `release_shift`).
  A ring (eight shots and more spread over 250 degrees or more) and a wall keep the older rule: they
  leave the body, under the figures for their first moments, and a ring stays under its thrower
  while it is inside her drawing (0.6 s at most), so a ring round a boss never lies over her. A fan
  of eight to eleven is dealt in two rows. In every dealt fan only a shot that passes the hero (22 pixels across,
  as a small ring's) is fitted short of him, one cut for all of those, so their rows stay 13 pixels
  apart while room allows; every other shot of the fan keeps its whole lead. "Passes the hero" is
  judged on the band the picture is drawn in while it is dealt, between the true line and the line
  through the hand, where the hero is and where he walks to before its lead has landed (code review
  f7-2 H1: judged on the true line alone, a picture dealt at the CFO's side hand landed on a hero its
  shot never hit). Where a cut picture comes close to another, the shots are spread across instead,
  outwards from the fitted shot whose line passes closest to the hero (that one stays on its line) and
  away from their own lines' side of him, until each picture is 11 pixels across their flight or 22
  along it from every one placed before it (a coin shot is about 20 long), where they really are at
  the throw and at the end of the hold (the hand's part across moves them in between), each at most 16
  pixels further than the one inside it (code review f7-2 M5: one cap of 16 for all piled the outer
  three of a side 3 pixels apart with the hero close). A spread is made smaller, down to none, until
  the picture comes no nearer the hero than unspread or stays 12 units (HERO_CLEAR) from him, and a
  shot whose line passes within its hit reach of the hero (with 2 pixels of air) is never spread (M1:
  the shot that hits him is drawn on its line). The spread is held and let go with the lead, across
  the flight only, so nothing is shown later than it is (`release_shift` `side`;
  `StyleShots.deal_fan`, tested in `test_style_a_p3.gd`). It shows on every dealt fan of floors 1-7 (the Marketeer,
  the Klant, the Printer's toner spray, the CFO's budget cut, the CTO's drone strafe). Floor 7's
  gate round 2: one fit for the whole volley cut the near row's lead to nothing when the hero was
  close, and the CFO's fan of nine left as one pink pile at her feet for 4-8 frames. A dealt shot's streak shows
  from its first frame, pointing back at the hand: the picture has come that far from the hand
  (phase 3, floor 5's gate round 2: the budget cut's fan read as a row of cards loose under the
  CFO's feet). A small ring (five to seven shots over 250 degrees or more: a slam's ring of six)
  leaves the body as a ring, not as a fan from the hand: each shot is dealt out along its own flight
  to the edge of its thrower's drawing (24 pixels at most, `_a_ring_lead`), held and let go as a
  fan's lead (a shot whose line passes the hero fitted short of him, `ahead_fit`; one flying away
  or past him keeps it all), and under the figures while it is still drawn inside
  the drawing, never near the hero (floor 6's gate round 2: the six were dealt from the hand as a
  knot on the chest, and the colleague vanished behind his own burst for three or four frames).
  A young shot drawn inside the drawing of a boss or a big figure and behind its body, its own
  or another's (the little printers' toner beside the Great Printer, its own paper storm up the
  screen), is under the figures too, 0.6 s at most, never near the hero.
  Who threw it, the hand and the step are decided once, when it is fired. A shot thrown at a
  hero close by keeps only as much of its step and of its hand's lead as lets its picture land on
  the true shot short of where he stood (`ahead_fit`, decided at the throw, so nothing jumps or
  goes back; a hero who runs at the shot may see it reach him a moment early, never late).
- **A player's item shot** is the thing itself in its shape and details, drawn in the cyan-white
  ramp (a light thing white, a dark one pale cyan, small dark parts deep cyan) with the cyan rim
  and glow (phase 1d: the stress ball was yellow, the keyboard beige).
- **A shot's trail** is drawn by the engine, not baked: three thin streaks with dashes and
  sparks behind the shot, never longer than the shot has flown, shorter when shots fly side by
  side (`game/stylea/shots.gd`; one MultiMesh per sheet, the frame picked in its shader). A
  shot with a face is mirrored, never turned upside down.
- **Rings, zones and telegraphs are drawn, not plotted.** A ring is a 2 to 4 pixel arc in its
  side's own ramp with a light outer and a dark inner edge; fading tears it into uneven arcs,
  then crescents, then sparks, never into even dashes. A whole ring has no gap: its pieces run once
  round from where the first begins and the last closes on it (floor 5's gate round 2 saw a notch
  at three o'clock on every shockwave). It is baked once per radius step into a
  texture and drawn as one quad (`game/stylea/fx.gd`: `ring`, `arc`, `disc`). What lies on the
  floor (shockwaves, slam and danger zones with their fill, lanes, auras) is drawn on the floor
  layer under shots and figures and cut at the floor's edge. A danger zone stays loud (rule 8):
  a fill that grows with the fuse inside a bold ring. A fill leaves the colleagues that stand on
  it bare, with a pixel of air (phase 1d: HR's slam fill lay round her like a pink disc); the
  ring stays whole, and the hero is not cut out.
- **A boss's windup mark differs by shape** (phase 3, floor 7's gate round 1: "the two bosses' ring
  telegraphs are identical"; rule 8): the CFO's is twelve coins that come one at a time round the ring,
  the CEO's a double ring (a second, thinner arc five units inside the first: whole, three pixels
  outside and one inside), the CTO's four brackets
  (quarters with their ends turned in); the same dark pink closing from the top and the pink for the
  last quarter (`fx_view.gd` `A_TELL_STYLE`). The CFO's coins are coins (floor 7's gate round 2: "tiny
  dots in shot pink, far from her, stray pellets"; code review f7 M1: "a slam's zone outlined by
  twelve sparse dots"): a disc nine pixels across lying on the floor with a rim, flat in the dark
  pink with the darkest rim `#7A1848` while the mark closes, the pink with a light top in its last
  quarter; round a ring of shots twelve at 24 units, round a slam's reach one every 18 pixels (twelve
  at least) and, whole, the reach's two-pixel ring under them. These three bosses also mark a ring of shots (eight and
  more over 250 degrees) round their feet while they wind up, at 30 layout units; every other figure
  keeps the single arc below, and a ring of shots stays unmarked.
- **The bosses' shots differ by outline, not by glyph** (floor 7, where two of them share a room): the
  CFO's budget cut is three coins in a row (a scalloped edge), the CTO's (and the Developer's) code a
  long hexagon pointed at both ends, the ticket a notched oblong; all three still turn with their
  flight and keep the card family's size (`art/stylea/things/fx.py`).
- **A slam's windup** (phase 3) marks where it will land without the red hints: a two-pixel arc in
  the enemy's dark pink at the slam's reach that closes round its thrower a twelfth at a time from
  the top as the fuse runs down, then the whole ring in the pink, three pixels (floor 6's gate round
  2: two read as the quiet shield's arc), for its last quarter; under the
  figures, nothing white, nothing that blinks (floor 5's gate round 2: a ring of paper-white chips
  read as snow). With the hints on the danger zone and its fill take its place. A colleague's slam
  the same, at its own reach; no chips circle its feet.
- **A raised shield** (phase 2) is a two-pixel arc in the enemy's dark pink with a darker rim, on
  the floor layer under the figures; a slam ring's first flash is the pink's light step, not white.
  Phase 3: at rest the arc is quiet, one pixel of `#7A1848` with no rim (where the shield is stays
  readable, rule 8); for 18 ticks after it stops a shot it is the bold two-pixel arc (a bold arc
  that was always up read as a swing that never came).
- **A wall of shots** (phase 3; side by side, one flight, CoreSim form "wall") starts drawn across
  its thrower's own width and spreads to its true places within 0.15 s, across its flight only, so
  no shot is shown later than it is (a row of thirteen appeared at full width in one frame). While
  a wall's shot is drawn inside its thrower's drawing it stays under the figures, 0.6 s at most (the
  banner wall lay across the protesters' faces). So does a boss's or a group's other shot flying up
  the screen, away from the viewer, inside its thrower's drawing; one thrown down the screen, at a
  hero in front, is over the figures from its first frame (phase 1d); a group's shot (the Picket
  Line's slogans) also when it flies mostly sideways, through the file. A wall's shot is drawn where
  it is (no lead along its flight); one born near the hero is over the figures from the start.
- **An enemy shot's trail and sparks** are under the figures, always; the shot itself is over them.
- **A fan of three** keeps its aimed middle shot at the hand and deals the outer two only as far out
  as keeps every pair of the three 13 pixels (FAN_CLEAR) apart (the Marketeer's shout started well
  ahead of the megaphone).
- **A burst is one mass** that grows from the wreck: a white knot, cyan, then grey smoke, with
  shards in the prop's own colours; a brief light on the floor. No full-screen flash.
- **A tall figure at the back wall** (floor 7's gate round 2: "the CTO's head clips into the top HUD
  box"): a big figure whose drawing would reach above the top bar (`object_layer.gd` `A_TOP`, as what
  stands against the wall) first loses its hop, its shadow staying on the floor, then is drawn lower
  with its shadow, 10 pixels at most, by the sprite's offset (code review f7-2 M2), so where it sorts,
  is hit and stands does not change; the shot-under tests follow the lowered drawing. How tall the
  drawing is: the figure's height, or a move's own measured tops (figures.json `moves.<attack>.top`,
  build.py, fixes `mv_meta` `"top": true`: the CTO's mount and ride on his drone's deck, up to 15 px
  over his height); a move's taller cell alone says nothing (M3: the Printer's bounce kept its hop).
  It shows on every boss at the back wall (4-6 px on the 67 px bosses).
- **A status icon over a colleague** sits right over the top of its drawing (floor 7's gate round 2:
  the Weekend cocktail, 52 units over the middle, floated two tiles above a colleague's head and read
  as a loose pickup).
- **A figure hidden behind furniture** (phase 3): a colleague that stands behind a solid piece of the
  room's furniture with at least half of its body behind it shows its outline over the piece, a pixel
  of `#C22670` on its edge and a pixel of ink outside it, only on the piece's own pixels (a
  Notification behind the mood board was gone entirely; rule 8). The room's computers on their
  pedestals and the lore terminal count as solid pieces too. `prop_layer.gd` `a_cover`, main.gd
  `_a_ghost`, `object_layer.gd` `a_solid`.
- **A windup that follows a blow at once** (the second of two dashes) holds the pose: it skips the
  way into it, which is drawn from the standing pose (Purpose showed his standing drawing for a
  frame between his two dashes).
- **Floor rings** are cut at the floor's edge: in a closet or a hall at the Core's open box or band
  (`RoomLayout.open_rect`, read only).
- **A bounce hops** (move kind "bounce": the Printer rattling across the room, Purpose going viral):
  each leg a parabola of whole pixels, 6 at its top (figures.json moves.<attack>.`lift`), a leg one
  round of the move's strike drawings when it has a `strike_cycle`, else 24 ticks; the shadow stays
  on the floor and is narrower at the top.
- **A colleague that walks while it holds a windup** (a ranged one weaving) hops on its way: its
  drawing a pixel or two up per step, by the ground covered, its shadow on the floor; the windup's
  drawing, the tell, stays (the Ring Light slid for 18 frames on one drawing).
- Shadows: a flat ellipse of the darkest floor colour under a figure, two pixels high for a
  colleague, three for a boss. No soft shadows.

## 5. Sprite sizes

Heights are the standing figure, soles to the top of the head or hair, in screen pixels. The
frame's figures are 14 % of the screen: 50 pixels. (The slice's were 60, 17 %: the image model
draws its pixels three picture pixels wide and was asked for a fifth of the picture. Fixed in the
pipeline, §9: the sheet is asked smaller and the build brings a figure to its class height.)

| Class | Height | Cell (w x h) | Who |
|---|---|---|---|
| Hero | 50 (48-52) | 44 to 64 wide, 56 high | the four characters |
| Colleague | 50 (46-54); a build's own range is fine (the Intern 48) | 36 to 48 wide, 52 or 56 high | every possessed colleague |
| Small | 20-44 (a printer 40) | its own, multiple of 4 | things that are no person: a printer, a familiar, a turret, a notification. Phase 2: the build's class "small"; one that walks on stubby feet walks by rule from its standing pose (`waddle()`: one foot, the other, the body a pixel lower when both are down), so a box's face and details never flicker |
| Boss | 68 (60-68), a third taller than a colleague (1.3-1.4) | 48 to 68 wide, 76 to 88 high | a floor's boss |
| Great | 88-104 | 128 x 112 | the elder ones of quarter 2 |
| Pickup, small prop | 12-20 | its own, multiple of 4 | hearts, coins, keys, chests |
| Shot | 8-16 | 16 x 16 or 24 x 24 | everything that flies |

Phase 1d: floor 1's bosses came out of the build at 64-65 and read as a colleague's size; the
build's last step (`grow_figure`, fixes `grow`) doubles three or four rows of their legs and body,
never the head, in every sheet, after the hand fixes, so they stand 68. Nothing is resampled and
the Core's bodies and hurtboxes do not change.

**A group** (phase 2: the Picket Line, floor 4's three protesters under one banner) is one figure
to the engine and several people to the build (`art/stylea/figures/group.py`): each person is a
part, made and checked as a figure of its own (64 px, grown with the group to a boss's 68), and the
build lays the parts side by side in the front and back rows and in single file in the side row,
under a banner on two poles drawn in code through the bearers' raised fists. Its cell is as wide as
the file needs (wider than a boss's: three people stand in it), and `shadow` in `figures.json` widens
its one shadow to the file.
Phase 2: what a figure holds up above its head (the Chief Purpose Officer's tablet) is not part of
its height: fixes `above` (pixels) brings the picture to the class height plus that, `height` stays
the body's (soles to the top of the head) and figures.json says `above`; the cell holds both.

A cell is as large as its figure's widest pose needs, in multiples of 4 (`figures.json` `cell`);
the table gives what floor 1's ten figures came to. The Core's body (a circle at the feet) and hurtbox (`enemies.json` `hurtbox`) do not
change: a 50-pixel colleague is 75 units tall, its hurtbox 68.

## 6. Sheets and names

Everything of style A lives under `themes/b_helpdesk/stylea/`.

**A picture that replaces one of the game's** has the same path under `stylea/`
(`room/cabinet.png` -> `stylea/room/cabinet.png`), the same layout (the same number of frames in
a strip, the same anchor) and 4/3 as many pixels. `ThemePack.texture()` then gives the style A
picture; nothing else needs to know. A picture the look does not have yet falls back to the
game's own.

Not by path: the game's character strips and sheets (`characters/`, `anim/`, `wear/`). Code
reads their pixels by cell (eye glows, aim sets, the title's cast), so a figure is converted
with a sheet of its own, below, and worn items wait for their own style A strips.

**A figure** has its own sheet, because the game's strips have no back view:

- `stylea/figures/<id>.png`, `<id>` the enemy id or character id with dashes
  (`de-klant`, `boss-manager`, `eerstelijns`).
- **Three rows, one per facing:** `s` side (facing right; left is mirrored), `d` down (to the
  viewer), `u` up (from behind).
- **Sixteen columns:**

| Columns | Clip | Frames |
|---|---|---|
| 0-7 | `walk` | contact, down, passing, up, contact (other foot), down, passing, up |
| 8-9 | `idle` | rest, breath (the build draws the breath from the rest frame: the chest and head one pixel lower) |
| 10 | `wind` | the windup, held for as long as the tell lasts |
| 11-12 | `strike` | the blow, the follow-through |
| 13 | `hit` | flinch |
| 14-15 | `freed` (colleague, boss): dazed with nothing possessing it, then relieved. `down` (hero): falling, on the floor |

- A sheet may carry more columns (`cols`): floor 1's have nineteen: 16 the way into the windup,
  17 a second drawing of the held windup, 18 the hit's way back up. `clips.wind` lists the way
  in and then the drawings that alternate while the windup is held; `clips.hit` the recoil and
  the way back.
- A hero's entry has `anchors`: per zone (head_top, eyes, mouth, neck, torso, left_hand,
  right_hand, back, feet), facing and column the point where a worn piece attaches.
- A boss's extra moves: `moves` per attack id, with their own sheet
  (`stylea/figures/<id>-moves.png`), cell and foot, three windup columns and two strike columns.
- `stylea/figures.json` says per figure: `sheet`, `cell`, `foot` (where the soles' middle is in
  a cell), `height`, `facings`, `clips` (clip -> the columns it plays, so a figure may repeat or
  skip a frame), and optionally `clips_s|d|u` when one facing differs, `glow` (a second sheet
  with only what glows, drawn additively), `class`.
- A boss's extra moves go on a second sheet `stylea/figures/<id>-moves.png` with the same rows
  and its own clips.
- **Skins** (phase 2): other drawings of a figure in its own layout, made by rule from its
  finished sheets (`art/stylea/figures/skins.py`, run at the end of every build): `skins` (name ->
  sheet, glow and moves), `variants` (corruption stage -> skin: stage 1, "subtle", floor 4, turns
  the skin ramps a sickly grey-beige, one palette colour for one palette colour) and `phase`
  (`{below, skin}`: a boss's look under that share of its hit points, as the game's
  `phase_sprite`, at or under its `below`). `StyleFigures.skin_for` picks one per enemy; the Core
  does not know. A freed colleague is a person again and leaves in its own colours.
- **`strike_cycle`** (phase 3; on a figure, or on one of its `moves`): ticks a drawing (true: 4).
  While the blow lasts every strike drawing plays in turn, the last one in the recovery, in place
  of the two contact drawings alternating: a blow that is a walk of a kind (the Picket Line's march).
- **`mirror_du`** (phase 2, fixes `meta`): false for a figure that carries something in one hand.
  Its front and back drawings are then never mirrored (a mirrored front drawing put the prop in the
  other hand whenever the hero crossed its middle); the side row still faces the way it goes, and a
  shot's hand follows the drawing shown.

**Clip timing** (seconds for the whole clip at rate 1; `game/stylea/figure.gd`): walk 0.64 (its
rate follows the ground covered: one cycle is two steps of the figure's `stride`), idle 1.2, wind
held, strike 0.24, hit 0.2, freed 0.9, down 0.7.

## 7. Animation set

| Who | Clips | Frames drawn |
|---|---|---|
| Hero | walk 8 x 3 facings, idle 2 x 3, attack (wind 1 + strike 2) x 3, hit 1 x 3, down 2 x 3 | 48 |
| Colleague | walk 8 x 3, idle 2 x 3, wind 1 x 3, strike 2 x 3, hit 1 x 3, freed 2 x 3 | 48 |
| Boss | the colleague's set, plus one windup and two strike frames per extra move on the moves sheet | 48 + 9 per move |

Motion is the weak spot of generated frames (the slice's reviews: 5 and 3 out of 10), so the
build does three things a generated sheet cannot:

1. **Head lock.** In a walk the head of every frame is the head of the first frame, moved to
   where that frame's head is. A face does not change between frames.
2. **The bob is drawn by the build**, not by the model: contact frames sit one pixel lower, up
   frames one pixel higher than passing frames, the same for every figure.
3. **Feet on the ground line, the body on the foot point.** Every frame stands on its cell's
   foot line, and the middle of the head and chest is on the foot point's x in every frame: the
   torso stays still and the legs move under it (the game moves the figure). Walk frames are
   brought to one height in the legs, so a "sinking" frame the model drew shorter does not pump.

4. **Walks are built on drawn legs** (`art/stylea/figures/rig.py`): the side walk's body comes
   from the generated frames, its legs are drawn by rule in eight phases with the stance foot
   travelling exactly one stride a frame and the far leg a step darker; front and back walks are
   composed from the standing frame's own legs and arms. Strikes towards and away from the
   viewer are generated with a pose guide drawn in code as a reference.

A frame the model drew wrong (an arm missing, a foot turned) is fixed by hand in the cut sheet
and listed in the provenance; a sheet that needs more than six hand-fixed frames is made again.

## 8. Rooms

The slice's room was one picture: the frame itself with its figures taken out. The game cannot
do that: the Core lays every room out from the seed (which doors, which template, mirrored or
not, where the screens and the terminal stand, a closet or a hall), and the seeds do not change.
So a style A room is **built from a kit, by the same code and the same data as today**
(`game/room_view.gd`, `game/prop_layer.gd`, `game/object_layer.gd`, `rooms.json`):

| Layer | Picture | Size |
|---|---|---|
| Base: floor, walls, what hangs on the back wall, the floor's cables | `stylea/room/base.png`, `base-1.png`, `base-2.png` (three per department: `stylea/room/<look>/base.png`) | 640 x 360 |
| Front wall strip | `stylea/room/front-wall.png` | 640 x 8 |
| Doors, per side, locked and open | `stylea/room/door-*.png`, `side-door-*.png`, `front-door-*.png` | 4/3 of the game's |
| Wall furniture and template furniture | `stylea/room/<piece>.png` | 4/3 of the game's: a piece covers the same obstacle |
| Room objects (terminal, computers and their hit stages, pedestals, chests, pickups, the way up) | `stylea/props/<piece>.png` | 4/3 of the game's |

**Departments** (phase 2): every floor look (`floors.json` `look`: open, hr, marketing, ...) has
its own kit under `stylea/room/<look>/`: three bases, `base-bare.png` and `inner-face.png` for closets
and halls (`room_view.gd` `_a_look_rel`), the front wall, and its own light table (`light.json`
`looks.<look>`: the dark and the violet, amber and cyan rows for that floor's materials), which
`glow_view.gd` swaps in when the floor's look changes. A department's floor tones are never the
tones another light tints a floor to (a floor in the amber pool's own colours loses its pools).

**What stands in a department's room** (phase 3):

- The back-wall row is placed in a department only where it does not collide: the corner pieces
  first, then the set piece and the row's furniture, each clear of what already stands (floor 5's
  gate round 2: the smiley pillar overlapped a locker). The Helpdesk's plants stand in front of its
  cabinets as gated. The row also keeps clear of the notes on the back wall (the whiteboard, a
  poster, the rainbow), with two layout units of air, on every floor (checked on floors 1-4: without
  it floor 4's copier and printer stood behind the whiteboard and the poster).
- A wall piece hangs only where nothing stands in front of it: the row's furniture by its columns,
  and a room object or a piece of the template that stands further out but reaches up in front of
  the piece's own height (the pedestal computer in front of the SLA dashboard).
- Service hangs up to six pieces a base (the take-a-number dispenser, the rating board and the big
  clock besides the three that glow), each where it is free: on floors 5-7 every wall piece moves
  along the wall to the nearest free place, up to 48 pixels (a lit one does so on every floor), so
  the small ones find the gaps between the row's furniture. Its runner lies between a back and a
  front door; its boss room, which has no door pair, has the waiting area's carpet in the lower
  middle of the floor (`room/service/rug.png`, seven tiles by three on the joints: the runner's navy
  woven with a lattice of the joint's dark inside a slate band; a flat navy field read as a tarp).
- The Server room (floor 6's gate round 2): raised floor panels of frame A's teal a step darker
  (`#213845`, bevel `#284350`, joints `#15242D`); the cold aisles' vent panels one tile in two, a
  staggered grille of four-pixel slots in `#1B2E38`, which the violet beam takes flat with the tile
  (a hole every third pixel printed as a violet dot screen in the beam). Its open cabinets' insides
  are drawn by rule (`build.py cabinet_inside`: rails, four rack units in flat bands, three patch
  cables of one pixel and its shade). Its wall hangs up to six pieces a base (the thermostat, the
  emergency power-off and the red alarm besides the three that glow). Its boss room has the cold
  aisle (`room/server/rug.png`, seven tiles by three, walk-through): a steel frame round floor
  grilles a step under the tile, a dashed amber safety line along its long sides.
- On floors 5-7 a closet's or a hall's wall piece (wall-a) moves along its face, or is not hung,
  where the lore terminal stands in front of it (agy, floor 6's round 1: the patch panel hung right
  behind the crash cart's laptop).
- The Board (floor 7) has a red rug in every room but a closet or a hall, baked in its bases: seven
  tiles by three on the joints in the lower middle (clear of what stands against the front wall), a
  crimson field woven with a dark lattice and a rose at every crossing, a lit crimson band with a gold
  thread whose lower and right side is a step darker; no medallion (a template desk cut it into an
  arrow head); no crack over it. Its desks stand without the Helpdesk's partition post (`A_NO_POST`);
  its front corners hold the sheet's palm small (the orchid on its thin stand came out of the cut as a
  ghost); its closet and hall faces carry the panelling, and their piece is the painting at 20 x 16 (a
  face is 32 high: the 36-high painting hung over the skirting).

- Floors 8-10 (phase 4; `art/stylea/room/kits_p4.py`, `light_p4.py`) keep floors 5-7's rules (the row
  placed without collisions, wall pieces sliding to gaps, stepped pools, `hang_pool`, two-step halos that
  follow their frame, one strong source per room). **The Cloud** (`cloud`): pale slate cladding over a
  black-glass raised floor (`#15242D`, bevel `#213845`, joints `#0E1B23`) with aisle guide lights at the
  joint crossings, cooling tiles, puddles from the leaking ceiling and a lifted tile with its cables; its
  source the immersion tank of glowing coolant (cyan cone); its boss room the inference stage. **The upper
  floor** (`upper`, quarter 2, corruption stage 3): pale blue-grey plaster with a brass skirting, grey stone
  slabs two tiles by two with pale veins, one crack per room glowing the possessed cyan (the stage shows in
  the room only so sparingly), a putting mat; its source the aquarium with a many-eyed thing in it (cyan
  cone); its boss room a charcoal rug with a brass lattice. **The roof** (`roof`): the back wall is the
  parapet under the storm sky (drawn: night bands, torn clouds lit on their upper edge, stars; the moon,
  far lightning, or a tentacle rising behind the parapet), wet concrete pavers with gravel, a walkway line,
  puddles, a drain; the wall pieces stand on the roof against the parapet; its source the smoking corner's
  patio heater (amber cone); its boss room the helipad. Their computers stand on a black equipment rack, a
  marble side table and a flight case (`props/<look>/`); the congregation's lectern of floors 9-14 is drawn.

The camera is the game's (from the front, a unit is as long down the screen as across), not the
slice's lower one (phase 3: it follows the hero in every room, the world zoomed 20/17, §1): the Core's bodies are circles, its rooms rectangles, and a hall is larger
than the screen. What the frame has that the game's room base lacked is kept: desks with glowing
screens along the walls, the amber and teal pools on the floor, the violet door.

A room base is drawn by the build on the game's geometry from what was measured on frame A
(its 32 x 28 tile with a dark joint and a light bevel, its wall, skirting and border), on the
palette; the furniture, the back doors and what hangs on the wall are cut from generated sheets
(`art/stylea/room/`). Small things (hearts, pickups, shots, bursts) are drawn new in code at
their style A size by the rules of §3 and §4; medium props (computers, terminals, vending
machines) are generated (`art/stylea/things/`). A picture made by enlarging one of the game's
is not a conversion and does not go under `stylea/`. The walkable inside must be the Core's:
x 16 to 624, y 53 to 352 on the 640 x 360 grid (`RoomLayout.INNER` at 1.5 units a pixel plus the
8-pixel offset of the HUD band); the build checks it and writes a check picture.

## 9. The asset pipeline

```text
prompt + reference frames  ->  agy generate_image  ->  src/<name>.jpg (as delivered)
   ->  build.py: key, cut, read on the sheet's own pixel grid, class height, palette, outline,
       head lock, bob, foot line  ->  stylea/...png + figures.json  ->  check sheets and GIFs
   ->  hand-fix pass (listed)  ->  quality gate (agy and Opus, next to frame A)  ->  PR
```

Three pipelines, one per kind, each a folder with its own `gen.sh`, `prompts/`, `refs.json`,
`src/`, `build.py` and `PROVENANCE.md`: `art/stylea/figures/`, `art/stylea/room/`,
`art/stylea/things/`. The palette is shared (`art/stylea/palette.json`).

1. **Generate.** `gen.sh <name>` asks agy's `generate_image` (Mark's Ultra login) for
   `prompts/<name>.txt` with the references `refs.json` names: always style frame A first, then
   an approved sheet of the same class (the slice's hero for heroes, the slice's Customer for
   colleagues), so the hand stays one hand. The picture is saved as delivered in `src/`. No
   prompt names a game, a studio or an artist (AGENTS.md rule 2).
2. **Read on the sheet's own grid.** The model draws pixel art about three picture pixels a
   pixel. The build finds that pitch and phase and reads one colour per cell (the median of its
   middle): the sprite is the model's own pixel art, never a reduced painting.
3. **Class height.** A figure that is not within its class's range is brought to it by dropping
   or doubling whole rows and columns where the sprite changes least (never by resampling), and
   then outlined again; a sheet more than a fifth off is made again with a smaller or larger
   figure in the prompt.
4. **Palette and outline.** Every pixel to its nearest palette colour in Lab; alpha to 0 or 255;
   the ink outline of §3.
5. **Motion.** Head lock, bob and foot line of §7.
6. **Check.** `build.py --check` writes contact sheets (4x) and a GIF per clip and facing (not
   in git).
7. **Hand fixes** are made on the cut sheet with `fixes/<id>.json` (pixel edits, frame swaps,
   a frame taken from another): data, so a build can be run again.
8. **Provenance.** Each pipeline's `PROVENANCE.md` lists per picture: model, date, prompt, references,
   tries, hand fixes.

## 10. Quality gate

Per batch of assets, before its PR: the sheets and an in-engine still next to frame A go to agy
and to an independent Opus reviewer who did not make them. Two questions, each out of 10: does it
match the style, and (for anything that moves) the motion. The target is 8 on both. It is a goal,
not a blocker (Mark, 24 and 25 Dec 2026): a batch under 8 ships behind the flag with its scores
and what the reviewers named, and the next batch starts with those points.

## 10a. Worn items

A worn piece is one small picture per facing (side, front, back), not a strip per frame:
`stylea/wear/pieces/<key>.png` and `stylea/wear.json` (zone, cell, the point that sits on the
hero's anchor, in which facings it goes behind the figure, an `also` row for what shows of a
back piece from the front). `game/stylea/wear.gd` places it on the anchor of the hero's frame.
Shoes and shirts are the hero's own pixels recoloured, one picture per hero (`sheet` pieces):
after a hero's sheet changes, run `art/stylea/wear/build.py` and `check.py`. The Senior forms
still wear the game's own strips.

Phase 1c rules:

- **The hand moves with the arm.** `art/stylea/wear/hands.py` gives a hand point per hero, row
  and column: the figure's own anchor, corrected by hand where the sheet says otherwise.
  `check.py` fails when a hand point no longer lies on its frame, so after a hero's sheet
  changes: `build.py`, `check.py`, and look at `hands.py` again.
- **At most one piece per slot on the torso** (view only; the game's zones are unchanged). Chest:
  a neck piece hides the bandolier, which hides a back piece's strap, which hides the stain.
  Back: the back zone's piece hides the carried keyboard, which hides wings, the tentacle, the
  crystals. Hands: a keyboard held in both hands hides the right hand's piece. Shirts, shoes,
  hats, glasses, mask, gills, stalks, halo and shadow are never capped.
- **A piece replaces what it covers.** Dark glasses replace a hero's own (Hank's lenses go dark
  on his sheet); a hero whose sheet draws a prop in a hand has a copy of the sheet without it
  (`without` in `wear.json`), shown while that hand holds a piece.

## 11. The HUD and menus

- One face: Silkscreen at 8, 16 and 32 pixels on the 640 x 360 grid (`GameView.face()`), so
  every letter is whole pixels and no two faces meet in a panel. The one exception is a seed's
  code, which stays in the terminal face (VT323): in Silkscreen Z and 2 are near twins and a
  code is copied by hand.
- Every rectangle, border and bar lands on whole buffer pixels with one-pixel borders
  (`game/stylea/ui.gd`). Menus are screens in a monitor bezel; in-run panels are flat slate.
- Phase 3: in a fight the ticker (the floor's banner, a boss's card, a toast) takes the first of its
  two places (the bottom of the room, under the band) that is clear of the whole fight, as a bubble
  does; with neither clear it is not drawn and its clock stands still (three seconds at most).
  A figure's box for this counts its shadow too (eight pixels under a boss's feet, six under a
  colleague's), and so do every enemy shot's lane (where it flies in the next 0.4 s) and the hero's
  line of fire (160 world units along his aim), each a row of small boxes along the line. Speech bubbles keep clear of each other and of the ticker, and stay where they were put while
  their speaker stays within 20 layout units of where it spoke. In a boss fight the room line makes
  way: every boss's name stands centred over its bar, one layout for one boss or three.
- Banners, toasts, prompts and the boss card sit in the lower third, the boss bar in the HUD
  band: nothing covers the back wall or the door. With a door in the front wall the ticker's low
  place stands above its sill and its spill of light (20 layout units; floor 5's gate round 2: the
  start room's banner sat over the open south door). A speech bubble stays under the back wall's
  foot (`A_WALL_FOOT`), never on the wall's pieces.
- **Nothing of the HUD lies over the fight** (phase 1d). While a colleague is possessed, a speech
  bubble and the corner dialogue plate take a place clear of the hero, every colleague, every
  enemy shot (where it is and where it is drawn) and every enemy zone or slam area, with three
  layout units of air; with none clear they are not drawn (the plate's clock stands still, three
  seconds at most), and they come back once a place has been clear for six ticks. The down card takes the
  first of five heights clear of the hero and the colleagues. A text panel too tall to clear the
  hero in its two places stands in a column beside him. Opening the pause draws the HUD again at
  once (the floor's banner stood out above the pause menu in a screenshot).
- The hitbox marker is not drawn at rest. While an enemy's shot is a threat (near, coming
  closer and on a path past the hitbox) it is the hitbox itself: a white 3 x 3 core in an ink
  line with a one-pixel line in the player's cyan, 7 pixels across, over every enemy shot (phase
  1d, a test holds the order) and under the HUD. An enemy's body or the hero's own flashing does not show it.
- Every menu screen is a monitor in the beige bezel with a slate title bar (`AUi.screen`,
  `title_bar`, `card`, `sheet`), on the dimmed title picture or the room. No text without a
  backing.
- Phase 3, the world zoomed (§1): the HUD keeps its pixel size and its places on the screen; what
  it measures off a figure (the boxes it keeps clear of the fight, a bubble's height over a
  speaker, a door's spill) is 20/17 as large, as the screen shows it. Every colleague the screen does
  not show has an arrow on the screen's edge (a piper lilac, the others the alert red), and an
  enemy shot off the screen that flies into it within half a second a small red pip on the edge
  where it comes in (AGENTS.md rule 8); once the doors are open, a door the screen does not show
  has an arrow in the way on's violet (`#9558C0`).
- The receipt and the minimap are docked in the HUD band, so nothing hangs over the back wall;
  under a full-screen menu both are hidden. A banner, an introduction or a toast waits while a
  dialogue or a text panel is open.
- Hints and price tags are the `HINT` grey (#99AFBA), legible at 1x.
- HUD colours are palette tokens; panels are flat with a one-pixel border, no gradients.
- Icons (hearts, coins, statuses, item icons) follow §3 and §5 and replace the game's by path.
