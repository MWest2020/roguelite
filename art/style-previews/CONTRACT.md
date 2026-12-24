# Style previews A / B / C: the asset contract (PREVIEW ONLY)

Mark (24 Dec 2026): "En previews nieuwe stijl?" The v0.17 plan (`docs/plans/v0.17.md` §6) offers
three art directions as still mockups (`docs/images/v0.17/art-A-crisp.png`, `art-B-noir.png`,
`art-C-cartoon.png`, made by `art/plans-v17/mockups.py`). These previews put each direction in
motion: one playable office room (`preview/style_preview.tscn`) that loads everything it draws
from `preview/styles/<s>/` (s = `a`, `b`, `c`). Nothing outside `preview/` and
`art/style-previews/` changes; the game on `main` stays as it is.

Rules (AGENTS.md 1-3): our own art only, no franchise looks, no names of games/studios/artists
in prompts or files; no gore (a colleague is *freed*: glitch pixels, then a confused plain
colleague walks off). No text baked into images (no letters, digits or words anywhere).

## How the art is made

- One script per style: `art/style-previews/<s>/build.py`, run with
  `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/build.py`
  (deterministic: fixed seeds). It writes every file below into `preview/styles/<s>/`.
- `art/style-previews/<s>/README.md`: provenance (model, date, method, any repository sprites
  used as a base), and a one-paragraph description of the direction.
- A and B may start from the repository's own sprites (`themes/b_helpdesk/characters/speler.png`,
  `de-klant.png`, `de-stagiair.png`, `de-projectmanager.png`, `room/*.png`; all our own art) and
  recolour / re-outline / extend them with new frames. C is drawn fresh (from primitives).

## Coordinates

The game canvas is 480x270 pixels, shown at an integer scale with hard pixel edges. The top 18
pixels are the HUD band (drawn over the room). Characters are drawn **bottom-centre anchored**:
the feet touch the bottom row of the cell, centred horizontally. Everything faces **right**; the
code mirrors for left. Transparent background (RGBA PNG) for every sprite.

## Files in `preview/styles/<s>/`

| File | Size | What |
|---|---|---|
| `style.json` | | the numbers below |
| `room.png` | 480x270 | the whole room background: floor, back wall (top), side walls, a door in the back wall (centre top) and doorways left and right where the colleagues come in and the freed ones leave; no furniture that should stand in front of characters (that goes in props). The top 18 px may stay plain: the HUD band covers it |
| `player.png` | 4 x cell_w by 3 x cell_h | Mike (orange hair, headset, a blue polo, a lanyard): row 0 idle (4 frames: breath, a blink), row 1 walk (4), row 2 throw (2: the arm back, the arm forward releasing; frames 3-4 empty) |
| `enemy-klant.png` | 4 x cell_w by 7 x cell_h | the Customer (an older man in a tan raincoat, glasses, grey hair; loud, impatient): rows below. His attack is a **dash** (he storms at you) |
| `enemy-stagiair.png` | same | the Intern (young, eager, a cap, carries a cardboard box or a coffee tray): attack a **ring** (throws a burst of coffee in all directions) |
| `enemy-pm.png` | same | the Project Manager (neat, a clipboard or tablet, a headset or lanyard): attack an **aimed shot** (flings a ticket at you); keeps her distance |
| `ball.png` | about 10x10 | the player's stress ball (a squeezable foam ball with a face) |
| `shot-stagiair.png` | about 9x9 | one coffee splash of the intern's ring (round) |
| `shot-pm.png` | about 13x9 | the PM's ticket, pointing right (the code rotates it) |
| `pickup-heart.png` | about 14x14 | a heart pickup (heals one red heart) |
| `pickup-backup.png` | about 14x14 | a backup-power pickup (one amber backup heart) |
| `hearts.png` | 8 x heart_w by heart_h | the HUD hearts, left to right: red full, red half (left half filled), red empty, backup full, backup half, overworked full, overworked half, overworked empty. Shapes must differ, not only colour (rule 8): red = a plain heart; backup = an amber heart with two plug pins on top and a small bolt; overworked = slate-violet, cracked |
| `prop-*.png` | free | 2-3 props that stand in the room and are y-sorted with the characters: a desk with a monitor, a plant, and one more (a water cooler or a copier) |
| `light.png` | 480x270, optional | B (and any style that wants it): a **multiply** layer over the room and the characters (white = unchanged, dark = darker) |
| `glow.png` | 480x270, optional | an **additive** layer over everything but the HUD (light pools, the cone of a tube) |
| `shadow.png` | optional | a character's shadow, bottom-centre anchored under the feet; else the code draws an ellipse in `shadow` colour |

### Enemy sheet rows (each row: frames left to right, unused frames empty)

| Row | State | Frames | Reads as |
|---|---|---|---|
| 0 | idle | 4 | standing, possessed (the AI's glow in the eyes), a breath and a fidget of its own (the Customer taps his watch, the Intern bounces, the PM checks her clipboard) |
| 1 | walk | 4 | its own gait (a stomp, a scurry, a brisk step) |
| 2 | wind-up | 2 | the tell, frame 2 is held until it strikes. Dash: leans back and digs in. Ring: hugs the coffee tray, puffs up. Aimed shot: raises the arm with the ticket, points |
| 3 | strike | 2 | the attack itself (the dash lunge, the tray flung up, the arm thrown forward) |
| 4 | recover | 1 | the opening: off balance, slumped, out of breath |
| 5 | hit | 1 | it felt that (the code also flashes it white for 2 frames) |
| 6 | freed | 4 | the plain colleague after the AI is pushed out: no eye glow, confused, walking away (the code shows a glitch puff first) |

## `style.json`

```json
{
  "name": "A",
  "cell": [36, 62],
  "heart": [9, 8],
  "hud": {"color": "#14121c", "line": "#2a2638", "slot": "#3a3550"},
  "clear": "#14121c",
  "shadow": "#00000066",
  "walk": [24, 56, 456, 258],
  "spawn_doors": [[16, 150], [464, 150]],
  "props": [
    {"file": "prop-desk.png", "pos": [150, 120], "solid": [40, 10]},
    {"file": "prop-plant.png", "pos": [420, 90], "solid": [14, 6]}
  ],
  "player_start": [240, 200],
  "pickups": [[110, 210], [370, 210]],
  "glitch": ["#4fe3d0", "#9a6bff"],
  "light": "light.png",
  "glow": "glow.png"
}
```

- `cell`: one character frame (all four sheets share it). A and B about today's size
  (35x60 to 40x64); C bigger (about 1.5x, e.g. 52x84, drawn with 2x2 chunky pixels).
- `walk`: the floor rectangle the feet may stand in (x0, y0, x1, y1), below the back wall.
- `props[].pos`: the prop's bottom-centre in room pixels; `solid`: its footprint (w, h) centred
  on `pos`, which nobody walks through. Keep props off the line between the doors and the centre.
- `spawn_doors`: where colleagues walk in from (left and right doorways, at floor level).
- `light`/`glow`: omit when the style has none.
- `shadow`: RGBA hex of the drawn ellipse when there is no `shadow.png`.

## Check before handing back

`art/style-previews/<s>/check.png`: a composed still at 2x (room, props, the HUD band with one of
each heart, the player in each row, each enemy's 7 rows laid out, pickups and shots), made by the
same script, so the whole set can be judged at once.
