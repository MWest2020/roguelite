# Issue #16 previews: redrawn proportions and a closer camera

Mark on issue #16: "Previews graag". **Previews only**: no game sprite and no game setting is
changed by these images. They show what closing the two structural gaps from style guide §10.1
would look like: the characters in frame A's proportions (stocky, about 2.5 heads, big heads with
readable faces and headsets) and a closer camera with a taller back wall.

All three frames are on a **384x216** game-pixel grid (80% of today's 480x270 in each direction,
close to frame A's 344x192) and upscaled 5x with nearest neighbour to 1920x1080, which is exactly
how a 1080p screen would show that camera.

| Frame | What it shows |
|---|---|
| `frame-1-room.png` | The player and two enemies (De Klant, De Projectmanager), redrawn, in a helpdesk room. **True game scale**: the characters are 40 px plus outline, like today's sprites, so only the proportions and the camera differ. The back wall takes about 28% of the frame (today about 15%) |
| `frame-2-heroes.png` | The three playable characters side by side (the player, De Hotdesker, De Sysadmin), as agy drew the scene. A showcase: the characters are drawn much larger than game scale, so the faces and props can be judged |
| `frame-3-before-after.png` | Left: today's sprites as a 1080p screen shows them (480x270 at 4x). Right: the redraws as the closer camera would show them (384x216 at 5x). Top row the three playable characters, bottom row the two enemies |

## How they were made

- agy (generate_image, Mark's Ultra sign-in) drew two line-ups in the new proportions (the three
  heroes; De Klant and De Projectmanager) with the existing model sheets as identity references, an
  empty room with frame A as the look reference, and the showcase scene. Prompts, references and
  times: `provenance.yml`.
- `art/redraw-v09/build.py` composes the frames: the room cropped to 80% (the closer camera) and
  snapped to the grid, the line-up characters reduced to game size by the same pipeline as the
  game sprites (`art/characters/build.py`: palette reduction, ink outline, rim light, dithered
  shadow), a few enemy shots in frame A's shapes, then the 5x upscale. Rebuild:
  `uv run --with pillow --with numpy python art/redraw-v09/build.py`.

## Limits and what we learned

- Asked for a closer camera directly, agy kept copying frame A's layout with the whole room in view
  (two tries, both rejected). The closer camera in frame 1 is therefore a crop of a generated room.
- At 40 px, 2.5 heads gives a head of about 16 px: eyes, mouth, headset and the teal glow of the
  possessed stay readable, the bodies become small (hands and props are 1-3 px). De Sysadmin's
  rack rail does not survive the reduction cleanly here (the production sprite redraws it by hand).
- The room in frame 1 is emptier than a real one; furniture density is the room templates' job.
- Going this way for real means new model sheets for every character (about 40) and a camera
  change in the game: Mark's call.
