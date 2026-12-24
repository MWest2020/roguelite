# Style preview B: late-shift noir

The office after hours with the lights off. The room is relit in two ramps only: blue-black to
fluorescent cyan-green (the one working tube on the back wall, a cone down the right half of the
floor) and blue-black to desk-lamp amber (two desks, each in its own pool on the left). The other
tube is dead and flickers. Characters are dark silhouettes that carry their own rim light (cool
for the possessed colleagues, warm for Mike) plus a dim back edge, so the shape reads on a black
floor; the possessed eyes, Mike's orange hair and whatever a hand holds stay bright. The tell
reads twice: by the pose and by the rim, which runs round the whole figure in the first wind-up
frame and gains a magenta contour in the held one. Shots are the brightest things in the room.

## Provenance

- Model: claude-fable (Claude Code), 2026-12-24. No image generator, no prompt, no outside
  reference image: everything is drawn by `build.py` (Pillow + numpy), deterministic, no random
  draws.
- Visual pass, 2026-12-24 (same model, same script), after the first in-engine frames and an
  outside critique: Mike brighter with a full warm contour; each colleague its own value (pale
  Customer, mid Intern with a bright cap, darkest PM with a bright clipboard); the freed row warm
  and human; the coffee shot a solid near-white core; the floor checker at half contrast and the
  beam a little weaker; walls a step lighter and door frames brighter; `light.png` darkest value
  raised from about 0.68 to 0.74.
- Run: `cd /tmp && uv run --quiet --with pillow --with numpy python <abs path>/art/style-previews/b/build.py`
  writes every file in `preview/styles/b/` and `check.png` here.
- Repository sprites used as a base (all our own art, `themes/b_helpdesk/`):
  `characters/speler.png` and `speler-idle.png` (Mike), `de-klant.png`, `de-stagiair.png`,
  `de-projectmanager.png`; `room/base.png`, `door-open.png`, `side-door-open.png`, `desk.png`,
  `plant.png`, `cooler.png`; `projectiles/stressball.png`. The heart glyph, the two ramps and the
  relight idea come from `art/plans-v17/mockups.py` (the still `docs/images/v0.17/art-B-noir.png`).

## Method

- Characters: each base frame is cut into head / torso / legs. A pose moves, shears (a lean) or
  scales (a crouch, a puffed chest) those bands and draws the new arms, legs and hand props (the
  Intern's cap and coffee tray, the PM's clipboard and ticket, Mike's ball) as pixel limbs with
  an ink outline. Only then comes the noir pass: darken and cool the colours, put a one-pixel rim
  on every edge that faces up or forward, a dim edge on the rest, keep the signal colours.
  Idle and walk reuse the base frames; wind-up, strike, recover, hit and the freed walk (plain
  eyes, a hand at the head or chin) are new.
- Room: the base room plus the three doorways is turned into brightness, lit by a cone (tube) and
  two pools (lamps), and mapped onto the two 8-step ramps with a light ordered dither.
- Layers: the engine draws room, props and characters, then `light.png` (multiply), then
  `glow.png` (add). `room.png` is stored pre-divided, `(look - glow) / light`, so on screen the
  room is exactly the two-ramp look, and the two layers are free to tint the characters: a blue
  dusk of about 0.74 in the dark (a rim light survives it), clear and slightly green under the
  tube, clear and warm by a lamp. Seen on its own `room.png` therefore looks a little off (a
  pinkish tube, pale lamp centres); that is intended.
- Flicker: `glow.png` is the steady light. The dead tube is a separate additive layer,
  `glow-flicker.png`, with a suggested `flicker_pattern` in `style.json` (`"flicker": false`).
- Shadow: `shadow.png` is one long soft shadow falling down-left; its feet point is
  `shadow_anchor` in `style.json`, not the bottom-centre (see the notes there).

## Check

`check.png` (2x): top left the composed scene as the engine would draw it, top right the same
with the dead tube flickered on; below, the player sheet, the HUD hearts, pickups, shots, props
and shadow, the three enemy sheets (rows idle, walk, wind-up, strike, recover, hit, freed), the
four layer files, and four characters as they come out in the dark, under the tube and by a lamp.
