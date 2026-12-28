# Provenance of the style slices' art

Every picture under `themes/b_helpdesk/slice/` comes from one of the sheets below (or is drawn by
`build.py` itself: style A's keycap `a/fx/key.png`, the light and shadow textures in the engine).

- **Model:** agy `generate_image` (Google's image model through the Antigravity CLI, Mark's Ultra
  login), called by `gen.sh` with the prompt file as the description.
- **Date:** 28 Dec 2026.
- **Reference images:** none (text prompts only). The designs follow our own style frames of the
  same day (`docs/images/art-overhaul/`).
- **Edits:** none on the sheets in `src/` (saved as delivered, JPEG, 1344 x 756). Everything after
  that is done by `cut.py` and `build.py` and can be run again.
- **Tries:** one per sheet, except the props. The first `props-b` drew the furniture at an
  isometric angle; the prompt was changed to ask for a front view and the sheet made again.
  `props-a` was made again with the same change, so that its prompt file is certainly the wording
  behind the kept sheet. The prompt files hold the wording that made each kept sheet.
- No prompt names a game, a studio or an artist (AGENTS.md rule 2).

## src/hero-parts.jpg

Used for: style B: `themes/b_helpdesk/slice/b/hero/*.png` and the rig `b/hero.json`; style A: `a/hero.png` (the same parts, posed and brought to the pixel grid).

Prompt (`prompts/hero-parts.txt`):

> A cut-out puppet parts sheet for a 2D game character, for bone rigging. The character: a friendly young helpdesk worker with messy orange hair, round glasses, a wired headset with a small microphone, a short-sleeved cream shirt with an orange lanyard and badge, dark slate-purple trousers and grey-teal sneakers. Seen in three-quarter side view facing right. The body is taken apart into seven separate pieces laid out in one row with wide empty gaps between them, none touching or overlapping, each drawn complete with rounded ends where it would join the body: (1) the head with hair, glasses and headset, with a short neck; (2) the torso in the cream shirt with the lanyard, no arms, no head, ending at the belt; (3) one upper arm with the short shirt sleeve, hanging straight down; (4) one forearm with a closed fist hand, hanging straight down; (5) one thigh in dark trousers, straight vertical; (6) one lower leg in dark trousers with a sneaker pointing right, straight vertical; (7) a black mechanical computer keyboard seen flat from above, drawn vertically. All pieces at the same scale as if from one character about as tall as the image. Background: one perfectly flat solid pure magenta colour (#FF00FF) with no shadows, no gradients and no floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients, limited palette of slate, teal, violet, warm amber. No text, no letters, no logos, no user interface.

## src/klant-parts.jpg

Used for: style B: `b/klant/*.png`, `b/klant.json`; style A: `a/klant.png`.

Prompt (`prompts/klant-parts.txt`):

> A cut-out puppet parts sheet for a 2D game character, for bone rigging. The character: 'the Customer', a stocky, furious middle-aged balding office visitor in a mustard-yellow coat over a beige shirt, dark grey trousers and brown shoes, possessed by an eldritch office AI: glowing cyan eyes, an angry open mouth, a few small dark violet tentacles curling out of the collar. Seen in three-quarter side view facing right. The body is taken apart into six separate pieces laid out in one row with wide empty gaps between them, none touching or overlapping, each drawn complete with rounded ends where it would join the body: (1) the head with a short thick neck and the small tentacles at the collar; (2) the wide torso in the mustard coat, no arms, no head, ending below the coat hem; (3) one upper arm in a mustard coat sleeve, hanging straight down; (4) one forearm in a mustard sleeve with a fist clutching a crumpled white receipt, hanging straight down; (5) one short thick thigh in dark grey trousers, straight vertical; (6) one lower leg in dark grey trousers with a brown shoe pointing right, straight vertical. All pieces at the same scale as if from one character about as tall as the image. Background: one perfectly flat solid pure magenta colour (#FF00FF) with no shadows, no gradients and no floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients, limited palette of slate, teal, violet, warm amber. No text, no letters, no logos, no user interface.

## src/stagiair-parts.jpg

Used for: style B: `b/stagiair/*.png`, `b/stagiair.json`; style A: `a/stagiair.png`.

Prompt (`prompts/stagiair-parts.txt`):

> A cut-out puppet parts sheet for a 2D game character, for bone rigging. The character: 'the Intern', a skinny, over-eager young office intern with neat dark hair, a pale blue shirt that is too big, a loose violet tie, beige chinos and white sneakers, possessed by an eldritch office AI: glowing cyan eyes, a wide fixed grin, a few small dark violet tentacles curling out of the collar. Seen in three-quarter front view facing slightly right. The body is taken apart into six separate pieces laid out in one row from left to right with wide empty gaps between them, none touching or overlapping, each drawn complete with rounded ends where it would join the body: (1) the head with a thin neck and the small tentacles at the collar; (2) the narrow torso in the pale blue shirt with the violet tie, no arms, no head, ending at the belt; (3) one thin upper arm in a pale blue shirt sleeve, hanging straight down; (4) one thin forearm in a rolled-up pale blue sleeve with a hand holding a paper coffee cup, hanging straight down; (5) one thin thigh in beige chinos, straight vertical; (6) one lower leg in beige chinos with a white sneaker pointing right, straight vertical. All pieces at the same scale, as if from one character about as tall as the image. Background: one perfectly flat solid pure magenta colour (#FF00FF) with no shadows, no gradients and no floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients, limited palette of slate, teal, violet, warm amber. No text, no letters, no logos, no user interface.

## src/pm-parts.jpg

Used for: style B: `b/pm/*.png`, `b/pm.json`; style A: `a/pm.png`.

Prompt (`prompts/pm-parts.txt`):

> A cut-out puppet parts sheet for a 2D game character, for bone rigging. The character: 'the Project Manager', a tall, smug office project manager with slicked-back dark hair, a slate-blue suit jacket over a white shirt with a hot pink tie, slate-blue suit trousers and black shoes, possessed by an eldritch office AI: glowing cyan eyes, a thin cold smile, a few small dark violet tentacles curling out of the collar. Seen in three-quarter front view facing slightly right. The body is taken apart into six separate pieces laid out in one row from left to right with wide empty gaps between them, none touching or overlapping, each drawn complete with rounded ends where it would join the body: (1) the head with a neck and the small tentacles at the collar; (2) the torso in the slate-blue suit jacket with the hot pink tie, no arms, no head, ending below the jacket hem; (3) one upper arm in a slate-blue suit sleeve, hanging straight down; (4) one forearm in a slate-blue suit sleeve with a white cuff and a hand holding a hot pink paper ticket, hanging straight down; (5) one long thigh in slate-blue suit trousers, straight vertical; (6) one lower leg in slate-blue suit trousers with a black shoe pointing right, straight vertical. All pieces at the same scale, as if from one character about as tall as the image. Background: one perfectly flat solid pure magenta colour (#FF00FF) with no shadows, no gradients and no floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients, limited palette of slate, teal, violet, warm amber. No text, no letters, no logos, no user interface.

## src/room-b.jpg

Used for: style B: `b/room.jpg` (as delivered).

Prompt (`prompts/room-b.txt`):

> A background for an original top-down action game: one empty rectangular helpdesk office room at night, seen from a high top-down three-quarter game camera looking straight at the back wall, so the room is a perfect rectangle that fills the whole 16:9 image and nothing is at an angle. The back wall runs along the top fifth of the image, seen from the front: dark slate wall panels, two tall dark windows with a night city and blinds, a noticeboard, a wall clock without numbers, and in the exact middle a closed double door with a small window that leaks a violet eldritch glow onto the floor. The left wall, the right wall and the bottom wall are thin dark strips seen from above, each with an open doorway in its middle. The floor fills the rest: dark teal-slate carpet tiles in a regular grid, slightly worn, with two soft hard-edged pools of warm light from ceiling lamps and a violet glow spilling from the door. The floor is completely empty: no furniture, no desks, no chairs, no plants, no people, no objects. Strong value separation: a dark calm floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients, limited palette of slate, teal, violet, warm amber. No text, no letters, no logos, no user interface.

## src/props-b.jpg

Used for: style B: `b/props/*.png` (cut, resized).

Prompt (`prompts/props-b.txt`):

> A prop sheet for an original top-down three-quarter view action game set in a helpdesk office at night: eight separate office objects laid out in two rows of four with wide empty gaps between them, none touching or overlapping, each seen straight from the front and a little from above (a flat front elevation with the top surface visible, the front edge exactly horizontal, never rotated, never isometric, never at an angle), each complete: (1) a long beige office desk seen from the front with two old CRT monitors glowing cyan, keyboards and a stack of paper; (2) a short beige office desk seen from the front with one old CRT monitor glowing cyan and a mug; (3) a water cooler with a blue bottle; (4) a dying potted office plant in a grey pot; (5) a grey metal filing cabinet with three drawers; (6) a black swivel office chair; (7) a beige old CRT monitor on a small grey trolley, screen glowing cyan; (8) a hanging rectangular ceiling lamp, glowing warm. Background: one perfectly flat solid pure magenta colour (#FF00FF) with no shadows, no gradients and no floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients, limited palette of slate, teal, violet, warm amber. No text, no letters, no logos, no user interface.

## src/fx-b.jpg

Used for: style B: `b/fx/*.png` (hearts and shots; cut on green, resized).

Prompt (`prompts/fx-b.txt`):

> A sheet of small game sprites for an original action game set in a haunted helpdesk office: eight separate items laid out in two rows of four with wide empty gaps between them, none touching or overlapping, each seen flat from the front, each complete and centred in its place: (1) a glossy red heart icon; (2) the same heart shape as an empty dark slate socket with a thin lighter rim; (3) a hot pink paper ticket stub with a notch cut from each short end, lying horizontally; (4) a hot pink glowing round orb with a bright core; (5) a hot pink diamond-shaped sticky note; (6) a hot pink folded paper plane pointing right; (7) a hot pink five-pointed star-shaped rubber stamp mark; (8) one single square pale cyan keyboard keycap, glowing, seen from above at a slight angle. Background: one perfectly flat solid pure green colour (#00FF00) with no shadows, no gradients and no floor. Hand-painted 2D game illustration with clean confident dark linework and cel-shaded flat colour with soft gradients. No text, no letters, no logos, no user interface.

## src/room-a.jpg

Used for: style A: `a/room.png` (resized to 480x270, snapped to the palette).

Prompt (`prompts/room-a.txt`):

> A background for an original top-down action game: one empty rectangular helpdesk office room at night, seen from a high top-down three-quarter game camera looking straight at the back wall, so the room is a perfect rectangle that fills the whole 16:9 image and nothing is at an angle. The back wall runs along the top fifth of the image, seen from the front: dark slate wall panels, two dark windows with blinds, a noticeboard, and in the exact middle a closed double door with a small window that leaks a violet glow onto the floor. The left wall, the right wall and the bottom wall are thin dark strips seen from above, each with an open doorway in its middle. The floor fills the rest: dark teal carpet tiles in a regular square grid, with a violet glow spilling from the door. The floor is completely empty: no furniture, no desks, no chairs, no plants, no people, no objects. High-fidelity pixel art for a 480x270 pixel game screen, crisp large square pixels, no anti-aliasing, no blur, no gradients, a strict 32-colour palette of slate, teal, violet, warm amber and hot pink, every object with a one pixel dark outline and three-step shading lit from the top left. No text, no letters, no logos, no user interface.

## src/props-a.jpg

Used for: style A: `a/props/*.png` (cut, resized to the grid, palette, outline).

Prompt (`prompts/props-a.txt`):

> A sprite sheet of props for an original top-down three-quarter view action game set in a helpdesk office at night: eight separate office objects laid out in two rows of four with wide empty gaps between them, none touching or overlapping, each seen straight from the front and a little from above (a flat front elevation with the top surface visible, the front edge exactly horizontal, never rotated, never isometric, never at an angle), each complete: (1) a long beige office desk seen from the front with two old CRT monitors glowing cyan, keyboards and a stack of paper; (2) a short beige office desk seen from the front with one old CRT monitor glowing cyan and a mug; (3) a water cooler with a blue bottle; (4) a dying potted office plant in a grey pot; (5) a grey metal filing cabinet with three drawers; (6) a black swivel office chair; (7) a beige old CRT monitor on a small grey trolley, screen glowing cyan; (8) a hanging rectangular ceiling lamp, glowing warm. Background: one perfectly flat solid pure magenta colour (#FF00FF) with no shadows and no floor. High-fidelity pixel art for a 480x270 pixel game screen, crisp large square pixels, no anti-aliasing, no blur, no gradients, a strict 32-colour palette of slate, teal, violet, warm amber and hot pink, every object with a one pixel dark outline and three-step shading lit from the top left. No text, no letters, no logos, no user interface.

