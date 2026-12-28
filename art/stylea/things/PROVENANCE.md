# Provenance of style A's things

Everything under `themes/b_helpdesk/stylea/` in `props/`, `projectiles/`, `fx/`, `hud/` and
`title/` that is no furniture (the room's). 28 Dec 2026. `build.py` builds all of it again and
checks it (sizes multiples of 4, alpha 0 or 255, palette colours only).

## Generated (4 pictures in `src/`, 61 in the game)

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
| `src/computers.jpg` | `props/screen*.png`, `props/crt*.png`, `props/tower*.png` (54: three computers on their carts, each with four screen faces and three hit stages, the suspicious monitor's two faces, the broken heap) | 2: the first sheet's computers stood turned at an angle and half again too large; made again asking for a flat front view and a small figure |
| `src/terminals.jpg` | `props/terminal.png`, `terminal-b.png`, `terminal-c.png` and their `-lit` looks | 3: turned at an angle; then front view; then asked smaller (the model drew the same number of pixels larger; the third is kept) |
| `src/vending.jpg` | `props/vending-snack.png`, `vending-coffee.png` (and `-lit`), `vending-empty.png` | 4: one call failed on the service's capacity; then two sizes, the last kept |
| `src/title.jpg` | `title/title.png` (640 x 360 by the picture's own pixels, a fifth darker, the palette with an ordered 4 x 4 dither) | 1 (an earlier call had a wrong reference path and made nothing) |

**Painted on the cut sprites by code** (so a variant differs from its base only where it should):
what a screen shows (the model leaves every screen flat magenta: the AI's teal face, the
four-paned window, the pear, the console with the bird, the browser, the spreadsheet, a
terminal's dim or lit text), the cracks and dead band of the hit stages, the unlit vending
machines (everything inside the outline a step dimmer).

## Drawn in code (`draw.py`, 35 pictures)

No model and no pixel of the game's sprites: each is drawn at its style A size from shapes and
small pixel maps in `draw.py`, with the game's sprite of the same path as the design to follow
(what the thing is, its shape family, its colour role).

- `hud/hearts.png` (12 frames), `hud/backup-break.png` (3)
- `props/uptime.png`, `firewall.png`, `coin.png`, `parcel.png`, `parcel-open.png`,
  `lunchbox.png`, `lunchbox-open.png`, `pedestal.png`, `lift.png`, `dust-0..2.png`
- `projectiles/default.png`, `trail-cable.png`, `e-circle.png`, `e-diamond.png`, `e-ticket.png`,
  `e-fish.png`, `e-crescent.png`, `e-complaint.png`, `e-parcel.png`, `e-memo.png`, `e-chat.png`,
  `e-form.png`, `e-keycap.png`, `e-coffee.png`
- `fx/boom-0..5.png`, `fx/spark.png`
