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
