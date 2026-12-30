# Provenance of style A's room kit (floor 1, the Helpdesk)

Every picture under `themes/b_helpdesk/stylea/room/` and the furniture and notes under `stylea/props/` (whiteboard, poster, fridge, postit) is made by `build.py` from the pictures below, or drawn by `build.py` itself.

- **Model:** agy `generate_image` (Google's image model through the Antigravity CLI, Mark's Ultra login), called by `gen.sh`.
- **Date:** 28 Dec 2026.
- **Reference images:** per picture below (`refs.json`): `frames/` is `docs/images/art-overhaul/` (style frame A), `slices/` is `art/slices/` (`src/room-a.jpg`: frame A's room without its figures, generated for the slice).
- **Edits:** none on the pictures in `src/` (saved as delivered, JPEG, 1344 x 756). `build.py` does the rest and can be run again: the green keyed out, each object read on the sheet's own pixel grid (about 2.98 picture pixels a pixel), brought to its size by dropping whole rows and columns where the piece changes least, to the master palette (`art/stylea/palette.json`), the one-pixel ink outline on furniture, doors and notes (not on what hangs on the base's wall).
- **Tries:** one per picture. (`furniture-wall` was first sent with a broken reference path and no picture came back; the kept one is the first that was made.)
- **Drawn by `build.py`, no model:** the three room bases (`base.png`, `base-1.png`, `base-2.png`: the game's geometry; the floor tile's size, joint and bevel, the wall, the skirting and the border measured on `art/slices/src/room-a.jpg` and brought to the palette; the wall pieces from `doors-decor`), the side doors and front doors (slabs; open ones glow violet as the frame's door does), `front-wall.png`, the `-lit` looks (the outline turned light).
- `ref/canteen-designs.jpg`: the game's own sprites of the canteen host, the holdout, the concierge and the counter (first frames, enlarged eight times on grey), as the design reference for `canteen`.
- `canteen` came back at 1152 x 864 with larger pixels (4.5 picture pixels a pixel) and a ground line under each row; the build drops the lines. Each NPC is one generated standing figure; its four-frame idle strip (rest, rest, breath, breath) is drawn by `build.py`.
- Also drawn by `build.py`: `room/inner-top.png` and `room/inner-face.png` (tiles for a closet's or hallway's inner walls; not used by the game until `game/room_view.gd` draws them).
- **Phase 1b, 29 Dec 2026 (the quality gate's 14 points on rooms and light; no new generated picture):** `build.py` draws the bases again: the wall in the frame's blue-grey with a flat darker step under the ceiling and a two-row seam (no dither band), a few worn patches of plaster, a low skirting with a light line; the floor even with a fine grain (no flat darker tiles), short cracks inside a tile in place of the cables; no ceiling panels (the frame has none; the `panel` piece of `doors-decor` is no longer used); a fourth base `base-bare.png` without wall pieces for a closet or a hall. What hangs on the wall gets its outer pixels in the room's joint colour (the cut left a green edge). The open back door's inside is drawn by `build.py` on the generated frame and leaves (two racks, an aisle, a floor from deep to light violet, a violet line on the jambs); the open side and front doors are flat steps. `inner-face.png` is the back wall's own face, 32 high; `inner-top.png` only marks that the look has inner walls (the game draws the mass and its band).
- **`light.py`** (no model, no picture): writes `stylea/room/light.json`, the table of the room's light (per hue and step, the palette colour every palette colour becomes) and, per kit picture, its screens and the span of its feet. `light.py --check` draws the table's swatches and a lit room by the game's rules (`light_check.py`).
- **Phase 3, floor 7's gate round 1 (30 Dec 2026; no new generated picture):** `build.py` draws the board's rug again (a woven pattern on the joints), its standing lamp (`room/board/lamp.png`, drawn, no model), its two-step halos, the panelling on its inner faces and its closet painting at 20 x 16; `room/board/plant-small.png` is now cut from the palm of `src/wall-board.jpg` (its orchid came out garbled).
- **Phase 3, floor 7's gate round 2 (30 Dec 2026; no new generated picture):** the pie-chart screen's halo follows its frame (`halo_rect`, `room/board/hang-1-2.png`); the carpet has half the grain (`base*.png`); the board's back-wall row stands its brass lamp in every room, so `room/board/set.png` (the fig tree at 48 pixels) is no longer built or kept (code review f7 L6).
- No prompt names a game, a studio or an artist (AGENTS.md rule 2).

## src/furniture-room.jpg

Used for: `room/workstation.png`, `workstation-back.png`, `copier-station.png` (the cabinet, the copier and the printer's cupboard pushed together), `planter.png` (the long box with its middle taken out), `meeting-table.png`.

References: `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`.

Prompt (`prompts/furniture-room.txt`):

> A pixel art sheet of large office furniture for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the furniture inside the first reference image (a game screenshot of a dark office seen from a high three-quarter top-down camera; the second image is the same room without people): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline around every object, three-step shading lit from the top left, the same limited palette of slate, teal, desk beige, warm amber and grey. FIVE separate large objects in three rows. TOP row: 1 a long beige double office desk seen from the front, twice as wide as a single desk, with TWO CRT monitors (one glowing blue-teal, one glowing amber), two keyboards and a drawer unit; 2 the same long double desk seen from BEHIND: we see the grey backs of the two CRT monitors and cables, no screens. MIDDLE row: 3 a copy corner as one object: a grey filing cabinet, a big grey office copier and a small cupboard with a printer on top, standing shoulder to shoulder; 4 a wide low wooden planter box with a row of dense green bushes. BOTTOM row: 5 a long beige meeting table seen from the front with four dark grey office chairs behind it (we see the chair backs above the table top), a conference phone and a few papers on the table. All objects stand on one ground line, widely and evenly spaced, never touching, all at the same scale as in the screenshot (a desk is about one eighth of the image width). Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no wall, no grid lines, no frames. No people. No text, no numbers, no labels.

## src/furniture-wall.jpg

Used for: `room/desk.png`, `desk-b.png`, `desk-back.png`, `cabinet.png`, `cooler.png`, `copier.png`, `printer.png`, `plant.png`, `plant-small.png`.

References: `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`.

Prompt (`prompts/furniture-wall.txt`):

> A pixel art sheet of office furniture for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the furniture inside the first reference image (a game screenshot of a dark office seen from a high three-quarter top-down camera; the second image is the same room without people): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline around every object, three-step shading lit from the top left, the same limited palette of slate, teal, desk beige, warm amber and grey. NINE separate objects in two rows. TOP row, five objects, each seen from the front: 1 a beige office desk with a beige CRT monitor glowing blue-teal, a keyboard and a mouse on it and a drawer unit under it; 2 the same kind of desk with a CRT monitor glowing warm amber and a row of coloured books; 3 a beige office desk seen from BEHIND: we see the grey back of a CRT monitor and its cables, no screen; 4 a grey three-drawer filing cabinet; 5 a water cooler with a blue bottle on a white stand. BOTTOM row, four objects: 6 a big grey office copier with a paper tray and a small green display; 7 a small beige cupboard with a dark grey desktop printer on top; 8 a tall potted office plant in a terracotta pot, about as tall as the water cooler; 9 a small potted plant, half as tall. All objects stand on one ground line, widely and evenly spaced, never touching, all at the same scale as in the screenshot (a desk is about one eighth of the image width). Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no wall, no grid lines, no frames. No people. No text, no numbers, no labels.

## src/doors-decor.jpg

Used for: `room/door-locked.png`, `door-open.png`; the whiteboard, cork board, clock, ceiling panel, poster, vent and window on the three room bases; `props/whiteboard.png`, `props/poster.png` and their `-lit` looks.

References: `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`.

Prompt (`prompts/doors-decor.txt`):

> A pixel art sheet of office wall pieces for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the furniture inside the first reference image (a game screenshot of a dark office seen from a high three-quarter top-down camera; the second image is the same room without people): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline around every object, three-step shading lit from the top left, the same limited palette of slate, teal, desk beige, warm amber and grey. NINE separate objects in two rows, each seen flat from the front. TOP row: 1 a closed dark grey double door in a door frame with a small red lock light in the middle; 2 the same door frame with the doors OPEN, showing a dark server room with purple server racks and a strong violet glow, like the door in the screenshot; 3 a white whiteboard with a few scribbled coloured lines and a marker tray; 4 a brown cork board with coloured pinned notes; 5 a round wall clock. BOTTOM row: 6 a rectangular ceiling fluorescent light panel glowing pale green-white, seen from below at an angle (a wide flat trapezoid); 7 a framed office poster with a simple mountain picture; 8 a metal air vent grille; 9 a dark window with half-closed blinds showing a night city. Each object about as tall as the door or smaller, as in the screenshot (the door is about one seventh of the image height). The objects are widely and evenly spaced, never touching. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no wall, no grid lines. No people. No text, no numbers, no labels.

## src/notes.jpg

Used for: `props/fridge.png`, `props/postit.png` and their `-lit` looks.

References: `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`.

Prompt (`prompts/notes.txt`):

> A pixel art sheet of two office objects for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the furniture inside the first reference image (a game screenshot of a dark office seen from a high three-quarter top-down camera; the second image is the same room without people): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline around every object, three-step shading lit from the top left, the same limited palette of slate, teal, desk beige, warm amber and grey. TWO separate objects side by side, far apart, each seen from the front: 1 a grey office kitchen fridge with a freezer door on top and a larger door below, a yellow sticky note with scribbled lines stuck on the lower door and two small coloured magnets, about as tall as a filing cabinet in the screenshot; 2 a single yellow sticky note with three scribbled dark lines and a curled corner, small, about a quarter as tall as the fridge. Both stand on one ground line. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no wall, no grid lines, no frames. No people. No text, no numbers, no labels.

## src/canteen.jpg

Used for: `props/counter.png`, `characters/npc-kantine.png`, `characters/npc-collega.png`, `characters/npc-concierge.png`.

References: `frames/frame-a-pixel-office.jpg`, `ref/canteen-designs.jpg`.

Prompt (`prompts/canteen.txt`):

> A pixel art sheet for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the characters and furniture inside the first reference image (a game screenshot of a dark office seen from a high three-quarter top-down camera): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline around every figure and object, three-step shading lit from the top left, realistic body proportions like the people in the screenshot (a head about one fifth of the body height, NOT big-headed). The second reference image shows the DESIGNS only (older, chunkier sprites of the same four things): keep who they are, their clothes and colours, but redraw them in the screenshot's style and proportions. FOUR separate things, far apart, in two rows. TOP row, three standing people, each facing the viewer and turned slightly to the right, standing still, all the same height as the people in the screenshot: 1 a friendly stout canteen lady with ginger hair under a pale hairnet, a mint-green dress with a white apron, white shoes, holding a small tray with a cup in one hand; 2 a nervous office worker with messy dark hair wearing a pointed tinfoil hat, a white shirt with a dark red tie, dark trousers, hands on his hips; 3 an old bald concierge with round glasses and a grey moustache, a beige dust coat over a shirt and tie, brown shoes, hands behind his back. BOTTOM row: 4 a long low grey canteen serving counter seen from the front, about three times as wide as a person, with a small cash register at the left end, a strip of food trays in the middle, a coffee pump thermos and a tiny potted plant at the right end. Each row stands on its own ground line. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no wall, no grid lines, no frames. No text, no numbers, no labels.

## src/chairs.jpg

Used for: `room/chair-back.png`, `chair-front.png`, `chair-side.png`, `post.png`, `panel.png` (what stands with the kit's desks in style A: view only, no obstacle; `game/room_view.gd` and `game/prop_layer.gd` place them). The sixth object, a wire waste bin, is not used (the key shows through its mesh). `chair-side.png` is cut but not placed yet.

Model, date: agy `generate_image`, 29 Dec 2026, one try, saved as delivered (1344 x 756; the sheet's pixels are about 3.9 picture pixels wide).

References: `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`.

Prompt (`prompts/chairs.txt`):

> A pixel art sheet of office chairs and cubicle partitions for a 2D game, drawn in exactly the same pixel style and with the same coarse pixel size as the furniture inside the first reference image (a game screenshot of a dark office seen from a high three-quarter top-down camera; the second image is the same room without people): crisp square pixels, no anti-aliasing, no blur, a one-pixel dark outline around every object, three-step shading lit from the top left, the same limited palette of slate, dark grey, teal and grey. SIX separate objects in one row, all standing on one ground line, widely and evenly spaced, never touching, at the same scale as in the screenshot (an office chair is about as tall as a desk). From left to right: 1 a dark grey swivel office chair on a five-star wheel base seen from BEHIND (we see the back of the backrest), exactly like the chairs in front of the desks along the top wall of the screenshot; 2 the same office chair seen from the FRONT (we see the seat and the front of the backrest); 3 the same office chair seen from the SIDE, facing right; 4 a thin upright light grey metal partition post on a small round foot, as tall as a desk and a half, like the posts between the desks in the screenshot; 5 a low grey-blue fabric cubicle partition panel seen from the front, in a thin light grey metal frame with two small feet, as wide as a desk and as tall as a chair; 6 a small grey wire waste bin. Background: one perfectly flat solid pure green colour (#00FF00) everywhere, no shadows, no floor, no wall, no grid lines, no frames. No people. No text, no numbers, no labels.

Phase 1b, second pass (round 3 of the gate, 29 Dec 2026), drawn by `build.py`, no model: the wall in grey-green with ragged worn corners (no straight tone break, no patch); one tile in four without its bevel's light; the desk top under a lit screen takes the screen's hue (`spill`); `wall-clock.png` and `wall-vent.png` (the base's wall pieces on their own, for a closet's inner wall faces).

Phase 1b, third pass (round 4 of the gate, 29 Dec 2026), no model: `title.py` builds `stylea/title/title.png` from the room kit and lights it by the game's rules (`light_check.py`); it replaces the generated title scene of `art/stylea/things/` (that pipeline's `title()` still writes the same path when it is run: run `title.py` after it, or drop its call). The floor's joints are one step lighter (`#213845`).

## Phase 2 (29 Dec 2026): the departments of floors 2-4

`build.py` `LOOKS` draws three more sets of bases on the Helpdesk's geometry and measures (the tile, the wall, the skirting, the border, the void): `room/open/`, `room/hr/`, `room/marketing/`, each `base.png`, `base-1.png`, `base-2.png`, `base-bare.png` (a closet or a hall), `front-wall.png` (the Helpdesk's border; without it the game would draw its own department strip) and `inner-face.png` (the department's plaster on a closet's or hall's inner walls). Only the materials differ, all of them palette colours (no colour added):

- **Open plan** (floor 2): a slate carpet tile `#3A3F4E` with a `#415161` bevel on every tile and `#2B3140` joints; light grey plaster `#828C91`. On the wall: night-city windows (wide and narrow), a hanging plant, a wall screen with a chart (its halo on the plaster), a planning board, the Helpdesk's clock.
- **HR** (floor 3): a dark warm-grey carpet tile `#4B3F3A` with a `#5A5C50` bevel on every tile and `#302A2F` joints (until the gate of floor 3 a burgundy `#5A1A26`); warm grey-brown plaster `#6C5949`. On the wall: staff lockers and a glass-door cabinet (standing on the floor line), a sunset and a hills picture, a fire alarm, a framed portrait, a notice board, a first-aid box, the clock.
- **Marketing** (floor 4): a deep teal tile `#213845` (the Helpdesk's joint colour; the light table per look gives it a tile's ramps) with `#284350` bevel, `#15242D` joints and a diagonal accent: faint stripes of `#284350` every 40 pixels and a pair of brand-teal `#0C5F6B` stripes every 224, never on a joint; blue-grey plaster `#6A7182`. On the wall: a pink neon heart and a violet video screen (each with a flat muted-purple halo on the plaster, `#75617F`), a ring light on its tripod (standing), a sticky-note wall, a star award, colour swatches, a rising chart. `props/rainbow.png` and `-lit` (the floor's rainbow note, 28 x 28) come from the same sheet.

The light: `light.py` `LOOK_RAMPS` gives each department its own table (`light.json` `looks`; `game/stylea/glow_view.gd` swaps it in by the floor's look): the floor tints close to the tile's value, joints a step darker, the plaster lighter in its own family under a screen, the dark in close steps of the material's own hue. The Helpdesk's rows and every floor-1 picture are unchanged (compared byte for byte).

### src/decor-open.jpg, src/decor-hr.jpg, src/decor-marketing.jpg

- **Model:** agy `generate_image`, called by `gen.sh`. **Date:** 29 Dec 2026. **References:** `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`.
- **Tries:** `decor-open` one; `decor-hr` and `decor-marketing` two each (the first calls of each failed at the service with "no capacity", no picture).
- **Edits:** none on the pictures (saved as delivered, JPEG 1344 x 756). Cut by `build.py` `look_pieces` (reading order by the sheet's halves: its pieces hang at different heights), each to its width by dropping whole rows and columns, to the palette, the wall pieces' edge in the joint colour (no ink, as the Helpdesk's wall pieces).
- **Prompts:** `prompts/decor-open.txt`, `prompts/decor-hr.txt`, `prompts/decor-marketing.txt` (eight wall pieces each, in two rows, on flat green; no text, letters or logos; no game, studio or artist named).

### After the gate of floor 2, round 1 (29 Dec 2026)

- The open floor's first tile `#3F4D4A` and bevel `#5A5C50` were the amber pool's own tones (the pools vanished); it is a slate carpet now, `#3A3F4E` / `#415161` / `#2B3140`, the pool `#3F4D4A` then `#5A5C50` on it.
- A department's tiles are all alike: every tile has its bevel, no whole lighter tile, no grain (random bevels and dots read as scratches). The Helpdesk keeps its own.
- The dark band along a department's walls is flat steps of the floor's own hue with a seam of a pixel or two (`light.json` `look_geo` `dark_seam` 0.05; the Helpdesk's 0.3).
- The beam's far stretch on the open floor is the violet-grey `#483B58` (the Helpdesk's `#3D4768` read as an indigo tongue); on HR's carpet `#483B58` too (a deep violet read as a purple rug, the wine `#7A1848` as a pink one).
- HR's amber pool is `#7A4A3A`, `#86523A`, `#AE7450`: not the carpet's own bevel.
- The wall halos on a department's plaster have one colour on both sides of every wide seam (no grain), and amber is warm on the light plaster (`#C8B48E`, `#E0CBA3`).
- What hangs on a department's wall stands in the Helpdesk's three slots only (x 262, 358, 480): the game's wall furniture, the corner plants and the lore terminal take the rest. The felt panel and the shelf are no longer hung (the felt read as an empty frame).
- Marketing's frame border is slate (`#2B3140`, `#3A3F4E`): the Helpdesk's teal trim is its floor tile. The band round inner walls follows (`game/room_view.gd` `A_BAND`), and a department's closet hangs one clock.

### After the gates of floor 2 (round 2) and floor 3 (round 1), 29 Dec 2026

- Open plan: one tile in five a step lighter (`#415161`, its bevel `#56607A`), and the middle of an open floor lifted to `#415161` (the floor was one flat colour). Its amber pool is warm (`#4B3F3A`, `#6C5949`, `#937A5D`; the Helpdesk's `#3F4D4A` read olive on the slate).
- HR: a dark warm-grey carpet in floor 1's value range (the burgundy made amber orange-brown, cyan grey and violet dull, and swallowed the cast). Its amber pool is ochre (`#6C5949`, `#8A6A10`, `#C89440`), cyan teal (`#2D4A54`, `#315E70`), the beam violet (`#483B58`, `#624C8C`, `#9558C0`); its dark band goes cool first (`#3A3F4E`), then `#302A2F`.
- Marketing: one tile in six a step lighter (`#284350`, bevel `#2D4A54`).
- Every seam of a department's light is a pixel or two (`look_geo` `seams`, `wall_seams`), the dark band's nearly none (`dark_seam` 0.02), a contact shadow has a hard edge (`shade_hard`), the screens' pools are stronger (`pool`, `prop_halo`). Halos on a department's wall are one flat step.
- A brass wall lamp (`sconce`, drawn by `build.py`) hangs in every base of the open plan and of HR, Marketing's ring light in every base of its own; what glows on a department's back wall (a wall screen, the lamp, the ring light, a neon sign, a window faintly) throws a pool on the floor at the wall's foot (`lights-<look>.json`, read into `light.json` `look_geo` `base_lights`, `game/stylea/glow_view.gd`), so every boss room has a warm pool and a cool or violet one.
- A figure's shadow on a department's floor is a flat tone of that floor (`game/main.gd` `A_SHADOW`; a translucent black came out of the palette pass as a dot mesh there).

### After the gate of floor 2, round 3 (29 Dec 2026)

- No lifted oval in the middle of a department's floor (its rim cut through tiles like a stage light; `look_geo` `lift` level 0): the middle is lighter by whole tiles instead (one in three in the middle, one in eight elsewhere; the open floor's lighter tile `#3D4768`, a touch over the slate, its bevel `#415161`).
- The open floor's amber pool only in dark steps, never lighter than its lighter tile: `#4B3F3A`, and right at the screen `#5A5C50` (`#6C5949`, `#937A5D` read as a beige rug). HR's: `#5A5C50` near the screen only; HR's bevel is the plum `#483B58` of the carpet's own value (low contrast; `#5A5C50` is its pool now).
- The lamp is a wall sconce, an up-light (back plate, arm, cup), with a small pale wash over its cup and a one-pixel fringe (it was a pendant with a beige disc).

### After the gate of floor 3, round 2 (29 Dec 2026)

- HR's pools keep the carpet's warm hue and lift its value: `#6C5949`, at the source `#937A5D` (no `#8A6A10` ochre, no `#5A5C50` olive on the floor); its dark band is the carpet's own darker steps, `#302A2F` then `#14121C` (a cool slate band read as a blue border).
- In a department the dark under furniture wins over a screen's pool, and a prop's floor halo starts at its foot (no light under a cart's bottom shelf); a lamp's or wall screen's pool has its middle a third of its depth out from the wall's foot, so the skirting meets its dimmer outer steps (it still begins at the wall, never loose on the floor); every seam of a department's light is two or three pixels.
- Not done: HR's carpet a hue cooler (mauve-grey, brown-slate). The palette has no tone between the warm `#4B3F3A`, the plum `#483B58` (the violet beam's own far tone) and the open plan's slate `#3A3F4E`, and colours are not added.

### After the gate of floor 3, round 3 (29 Dec 2026)

- HR's bevel is the warm `#6C5949` (the plum `#483B58` read as a lavender grid with no violet source); its frame border, front strip and inner walls' band are dark warm (`#302A2F`, `#4B3F3A`, `#14121C`), not the Helpdesk's teal.
- HR's amber pool is one smaller flat step of warm ochre `#8A6A10` from the light's third step on (the warm grey-brown steps read as tan stains); the white and red screen gives no pool on the carpet (`look_geo` `no_pool`).
- In every department the dark band along the walls is whole tiles, about one deep, its level taken at each tile's middle (`look_geo` `dark_tile`, `dark`): its edge runs along the joints, no arc through tiles, no dither.

### A department's own furniture (29 Dec 2026, evening)

`build.py` `LOOK_FURNITURE` cuts one generated sheet per department into pieces at the size of the Helpdesk piece each replaces, under `room/<look>/` (`game/prop_layer.gd` and `game/room_view.gd` look there first; the same size and footprint, so the Core's obstacles do not change; a department's own piece brings no Helpdesk chairs or panels).

- **Open plan** (`src/furniture-open.jpg`): a bench desk island of three places with a low teal divider and three monitors (`workstation.png`, with its three screens in `light.json`), the same island from behind (`workstation-back.png`), a row of four hot-desk places with dividers and laptops (`meeting-table.png`, four dimmer screens).
- **HR** (`src/furniture-hr.jpg`): an interview table with two chairs facing (`planter.png`: it came too narrow for the meeting table's 124 pixels), a binder shelf and trolley (`copier-station.png`). The sheet's waiting bench is not used.
- **Marketing** (`src/furniture-marketing.jpg`): a violet lounge sofa with a coffee table (`meeting-table.png`), a product display with a roll-up banner (`copier-station.png`), a mood board on an easel (`planter.png`).
- **Model:** agy `generate_image`, `gen.sh`; 29 Dec 2026; references `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`. **Tries:** open one; HR and Marketing two each (the first of each failed at the service, no capacity). **Prompts:** `prompts/furniture-<look>.txt` (no text, letters or logos; no game, studio or artist named).
- **Edits:** none on the pictures. The build reads them with a median of five picture pixels away from the key (JPEG noise in the flat desk tops came out as blotches of two beiges), without the peach beiges (and on Marketing's, the desk beiges: its white plinth came speckled), the ink outline as for all furniture.

### After the gate of floor 4, round 1 (29 Dec 2026)

- Marketing's floor has no diagonal stripes any more (one-pixel cyan lines read as the hero's shot trails); its identity is the whole-tile variation, the walls and its own furniture.
- The ring light throws a faint cool pool, not an amber one (it read olive on the teal); the violet screen's halo is the violet `#9558C0`, not the pink-grey `#75617F`.
- A beam's end and edge in a department fall off steeply (`look_geo` `falloff`, `falloff_side`, `edge`), so they end in a seam of two or three pixels, not a fringe of dither.
- HR and Marketing put one of their own pieces (the interview table; the mood board) in the back-wall row in two rooms of three and always in the boss room, at the first free place (`game/room_view.gd` `A_SET`); a closet's or a hall's inner walls carry a piece of the department's wall besides the clock (`room/<look>/wall-a.png`: a night-city window, the sunset, the sticky notes).

### Phase 3, Marketing after floor 4's gate round 1 (30 Dec 2026)

- **Wall pieces are hung where nothing stands in front of them.** A department's base is drawn without its wall pieces; `build.py` `hangings` cuts each (with its halo on the plaster) into a picture of its own, `room/<look>/hang-<base>-<n>.png`, and writes where it goes and the pool it throws (`room/<look>/hangings.json`, which replaces `lights-<look>.json`). `game/room_view.gd` `a_hangings` hangs one only where nothing of the back-wall row (furniture, a desk, the set piece) and no note on the wall (the whiteboard, a poster, the rainbow) stands within four layout units of it; `game/stylea/glow_view.gd` lights the floor under the ones hung. The gate saw a desk over half the video screen and an easel flush against it.
- **The sticky notes** are drawn here on a cork board (`sticky_board`, three layouts) in paper tones (cream, pale yellow, a grey-blue, one pale pink), each with its curled edge a step darker and no outline; the generated cluster had ink outlines and the pink and cyan kept for enemy shots and possession.
- **A closet's or a hall's walls take Marketing's pieces in turn** (`wall-a.png` a small board, `wall-a-1.png` the chart, `wall-a-2.png` another board; `WALL_A_MORE`), no longer one picture stamped on every face, and short enough to stay above the skirting.
- **The studio light is a softbox on a stand** (`softbox`, drawn here), not a ring on a tripod: the gate read the wall's ring light as the enemy Ring Light.

### Phase 3, Marketing before floor 4's gate round 2 (30 Dec 2026)

- **Marketing's own double desk** (`src/workstation-marketing.jpg`, `build.py` `look_workstation`): a white hot desk with a pale grey felt divider and a muted violet stripe, two slim monitors, a succulent and a mug, and the same desk from behind; `room/marketing/workstation.png` and `workstation-back.png` at the Helpdesk's 116 x 56, so no template room on floor 4 stands the Helpdesk's desk with beige monitors; the back-wall row's single desks by rule from its halves (`desk.png`, `desk-b.png` with the mug, `desk-back.png`), 56 x 52, outlined again. Model agy `generate_image`, `gen.sh` (phase-3 quota logger), 30 Dec 2026, references `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`; one try; prompt `prompts/workstation-marketing.txt`; no edits (read with a median of five picture pixels).
- **Lit wall pieces keep their light where they fit:** a piece that throws light (the softbox, a wall screen, a window) moves along the wall to the nearest free place, up to 48 pixels each way, instead of being left out; the back door and what is already hung count as taken; lit pieces are drawn first, so a piece beside one hangs over its halo (`game/room_view.gd` `a_hangings`).

### Phase 3, Marketing after floor 4's gate round 2 (30 Dec 2026)

- The softbox's halo is round its lamp head, one flat step of pale cyan (`#85A2AB`, the hue of its pool) with a dithered fringe, no longer a grey egg round the whole stand; Marketing's other halos have the dithered fringe too (`halo_fringe`).
- The video screen is in the blues (`recolour`, one palette colour for one) with a cyan halo and pool: its violet competed with the way on's.
- A department's computer with the white-and-red browser face throws a cool pool (cyan, 0.6; things `computers_look`), not an amber one that read olive on the teal floor.
- light.json no longer lists the wall pieces' pictures (`hang-*`, `wall-a*`): they are lit through `hangings.json` (code review 2, L9).

### Phase 3: the departments of floors 5-7 (30 Dec 2026)

Three new looks (`floors.json` `look`): `service` (floor 5), `server` (floor 6), `board` (floor 7). Each has its bases, bare base, inner wall face, front strip and light table (`build.py` `LOOKS`, `light.py` `LOOK_RAMPS`), its wall pieces (`decor-<look>`), every one of the room templates' five pieces (`furniture-<look>`) and, new in phase 3, its own back-wall row and corner pieces (`wall-<look>`: the desks, desk from behind, cabinet, copier, printer and the two corner plants, by path under `room/<look>/`; the water cooler stays the Helpdesk's because it is read). Floor 4's gate called its rooms thin because two thirds of every room was floor 1's furniture; on floors 5-7 none of it is.

- **Service:** a navy carpet (`#18305C`, a slate bevel, dark joints; a weave of lines on the tiles read as a grid of glyphs and was dropped) and a cool blue-grey plaster; a queue display with three glowing amber blocks in every base's middle (its warm pool), a dashboard screen, a window with blinds, a cork board, a star rating poster, a wall clock. Furniture: call-centre double desks with headsets and a fabric divider (front and back), a row of waiting chairs with a ticket kiosk, a self-service pillar, a long service counter with a bell; along the wall single desks with a headset stand or an amber desk lamp, a locker, a leaflet rack, a receipt printer, a feedback pillar with three faces, a stack of return boxes.
- **Server room:** the darkest floor (raised panels `#2B3140` with a pedestal pixel at each corner, two cold aisles of perforated panels, two cable cut-outs per base), metal walls; a patch panel, a monitoring screen, a status board, a cable tray, a vent. Furniture: a pair of racks (their fronts drawn by rule, `rack_fronts`: units, vent slots and cyan, green and amber status lights; the generated glass was a speckle of greys), the same pair from behind with its cables, a cooling unit with a battery cabinet, a half-height rack with a pulled-out keyboard, a three-screen operations console; along the wall console desks, a narrow rack, a tape library, a switch on a cart, a fire extinguisher, a cable reel. Racks are taller than the Helpdesk's desks: a piece keeps its footprint's whole width and is brought to at most `LOOK_TALL` rows by dropping the rows that change least (a narrow picture on a wide obstacle would leave an invisible wall beside it).
- **Board:** dark wood panelling (a joint every 48 pixels with its lit edge) over a near-black navy carpet with a deep red rug under the end of the door's beam; a brass two-arm wall lamp in every base's middle, a gold-framed abstract painting, a portrait, a window with red curtains, a pie-chart screen, a trophy shelf. Furniture: an executive double desk with a brass lamp and a monitor (front and back), a sideboard with a decanter and a globe, a fig tree in a black pot (the set piece of the back-wall row and the boss room), a long boardroom table with leather chairs; along the wall executive desks (a monitor; a banker's lamp), a bookcase, a drinks cabinet, a bronze bust on a marble pedestal, a palm in a brass pot, an orchid on a stand.
- Light: each look's own ramps (the carpet's or panel's own darker steps in the dark; cyan tints towards teal, amber towards a warm dark on the carpets and to the wood's own lighter browns on the board's panelling, violet to the beam's tones); no tone of a floor is a tone a light tints it to. Shadows (`game/main.gd` `A_SHADOW`) and the inner walls' band (`game/room_view.gd` `A_BAND`) per look; the set piece in the back-wall row (`A_SET`): the self-service pillar, the half rack, the fig tree. The screens and lamps of the new pieces are in `light.py` `SCREENS`.
- **Model:** agy `generate_image` through `gen.sh` (logged by the phase-3 quota logger); 30 Dec 2026; references `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`. **Tries:** one each for all nine sheets (`furniture-server` failed twice at the service before, quota exhausted, no picture). **Prompts:** `prompts/decor-<look>.txt`, `furniture-<look>.txt`, `wall-<look>.txt` (no text, digits, letters or logos; no game, studio or artist named).
- **Edits:** none on the pictures. The build reads the wall-row sheets with a median of three picture pixels; the desk lamps' pale green light cones are dropped (`LOOK_PIECE_DROP`); the headset rack (too fine at 32 pixels) and the ticket dispenser, thermostat, power-off box, fire alarm, gold chart and wooden clock are cut but not hung yet.

### Phase 3, follow-ups (30 Dec 2026)

- **The racks blink:** `room/server/workstation-blink.png` is the rack pair with other lights (one in three off, the activity lights another colour); `game/prop_layer.gd` shows it one beat in three (`BLINK_TICKS`, 20 ticks), each piece on its own phase, a texture swap and nothing allocated.
- **Pink light (issue #170, default yes):** the palette has 105 colours (`#5B3556`, `#75345E` appended, `art/stylea/palette.py`); the light has a fourth hue, `pink` (`light.py` `HUES`, its ramps for the Helpdesk's and Marketing's floor and wall, its seams and pools; `game/stylea/glow_view.gd` four hues). Marketing's neon heart throws a pink pool, not the violet beam's tones.
- **The board's rug** is no longer on the bare base of closets and halls, where inner walls cut it into stray red corners.
- **Floors 5-7 since the merge with floor 4's Marketing work:** their wall pieces are hung the same way (`hangings.json` per department, no `lights-<look>.json`), the board's, the service desk's and the server room's included; the neon heart's pool stays pink (#170).

### Phase 3, after floor 5's gate round 1 and its code review (30 Dec 2026)

- **Service's floor** is a muted slate-blue carpet tile `#3A3F4E` with frame A's light bevel `#56607A` (top and left) and a shade step `#2B3140` (bottom and right, `tile_shade`), joints `#1E2230`; the flat saturated navy left frame A's key and matched the blue screens.
- **The runner** is a navy carpet of its own (`#18305C`, dark edges, a dashed slate line inside each), not the violet beam's `#3D4768`, and a picture (`room/service/runner.png`) that `game/room_view.gd` lays between the back and the front door only in a room with both, no closet, hall or boss room.
- **Service's light table:** the beam's far end is the cool violet `#3D4768` close to the tile's value (`#483B58` read as muddy mauve); the dark band goes down in close slate steps; the queue display's amber pool is the muted warm `#5A5C50`, at the source `#6C5949` (`#4B3F3A` read as a stain, `#53595E` as a grey disc). On floors 5-7 the dark band's peak is lower (`look_geo` `dark`), a step or two along the walls, not a near-black frame.
- **Back-wall row:** service's and the server room's wall-row pieces drawn again square to the viewer (`src/wall-service-front.jpg`, `src/wall-server-front.jpg`; the first sheets were at 45 degrees), service's corner boxes now a grey waste bin; the row's pieces at most 48 pixels so the HUD band cuts none; the set piece is `set.png`, the department's planter piece at most 48 tall; a note on the back wall (whiteboard, poster, rainbow) keeps its place free of the row's furniture (the framed print hung over the ticket kiosk). Model agy `generate_image`, `gen.sh` (phase-3 quota logger), 30 Dec 2026, references `frames/frame-a-pixel-office.jpg`, `slices/src/room-a.jpg`, one try each; prompts `prompts/wall-<look>-front.txt`.
- **The blinds and the curtains throw no light** (a night window is no source in sight).
- **Code review:** H1, every light row but pink blends to the first 103 colours, so floors 1-4 have v017's light exactly (checked cell by cell) and the board's rug stays red under the beam; L5, service's and the server room's inner-wall bands are their wall's tones, not the floor's bevel; L6, a department whose sheet is missing fails the build.

### Phase 3, after floor 5's gate round 2 (30 Dec 2026; no new generated picture)

- **Service's light table:** a pool is stepped in its own screen's hue: cyan `#284350` (the slate's own value in teal), `#2D4A54`, `#315E70`, `#3B6379` towards the screen; amber in warm greys `#4B3F3A`, `#6C5949`, `#937A5D` (the olive `#5A5C50` read as khaki, an orange brown as rust), the skirting and the runner with them; `look_geo` service: deeper, narrower, stronger pools, three-pixel seams for cyan and amber, `hang_pool` (a wall piece's pool begins on the skirting under its halo).
- **The kiosk** (`room/service/set.png`) has a screen in `light.json` with a fifth number, the length of the cyan cone it throws on the floor (the room's focal light).
- **Wall pieces:** a halo on Service's wall is two steps (`halo_in` round the piece, `halo` wider, with a fringe); the queue display's is warm (`#C8B48E`, `#937A5D`), no longer grey. Three more pieces per base from `src/decor-service.jpg` (the take-a-number dispenser, the rating board, the big clock): `hang-<base>-3.png` to `-5.png`.
- **Drawn by `build.py`:** `room/service/rug.png`, the boss room's waiting-area carpet (seven tiles by three, the runner's navy woven with a lattice of the joint's dark in a slate band); Service's bases with a flat step under the ceiling (`flat_top`, no checker row).
