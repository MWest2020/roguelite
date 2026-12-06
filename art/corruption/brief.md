You are a pixel artist who draws with code. Work ONLY inside the directory /tmp/claude-1000/-home-agent/42913e91-0c40-438a-b8c7-3389619268e8/scratchpad/v04/corrupt (WORK). You may READ /home/agent/roguelite and /home/agent/.worktrees/roguelite-v04-ascent (an original top-down pixel-art office game, Godot) but do NOT modify anything there.

The game: possessed office colleagues chase the player. An office AI has taken them over (glowing teal eyes and a teal earpiece). The deeper the player climbs, the more the AI's cosmic master shows through them: an elder, deep-sea, cosmic horror. The designer wants: floors 1-3 the enemies look human (the current sprites), floor 4 subtle signs, floors 5-8 elder traits ("tentacles, more eyes, marine/alien characteristics"), from floor 9 fully eldritch.

The sprites: /home/agent/.worktrees/roguelite-v04-ascent/themes/b_helpdesk/characters/<name>.png. Each is a horizontal strip of 4 walk frames of equal width (frame width = image width / 4), the feet standing on the bottom rows over a small dithered shadow, 1-pixel ink outline #14121C, light rim on the top-left edges, crisp pixel art at play scale (about 40 px tall for colleagues, 60-70 for bosses). Read /home/agent/.worktrees/roguelite-v04-ascent/art/characters/build.py to see how they were made (palette, outline, rim, walk cycle).

Ordinary enemies (12): de-klant, de-stagiair, de-projectmanager, de-scrum-master, de-printer (a walking possessed office printer, not a person), de-recruiter, de-influencer, de-consultant, de-melding (a small floating notification bubble creature, not a person), de-developer, de-accountmanager, de-jurist.
Bosses (6): boss-manager, boss-hr, boss-kater, boss-ambitie, boss-klant, boss-printer.

TASK. Write WORK/build.py (Python 3, Pillow and numpy, run with /home/agent/wordsworth/.venv/bin/python) that draws, ON TOP OF each existing strip, pixel by pixel, corrupted variants:
 - out/<name>-c1.png, SUBTLE (ordinary enemies only): a faint grey-green pallor on the skin (not on the clothes), the teal eyes a little brighter with a third small teal eye or an eye-like glint on the forehead or cheek, and ONE tiny tentacle tip (2-4 px, teal-grey) peeking out of a sleeve cuff or the collar. The player should only notice it on a second look.
 - out/<name>-c2.png, ELDER (ordinary enemies only): clear marine and alien traits: pale sea-green skin with a few darker spots, three to five teal eyes, a short beard of small tentacles around the mouth or tentacles curling out of the sleeves instead of hands, fin-like frills where the ears are, a few barnacle dots on the clothes. Still clearly the same colleague in the same clothes with the same prop.
 - out/<name>-c3.png, FULLY ELDRITCH (ordinary enemies and the 6 bosses): the head turns into a cluster of many teal eyes with tentacles hanging down like a beard or hair, longer tentacles in place of hands, dark void-violet (#3A2466, #6B3FD8) patches with tiny white star pixels breaking through the clothes, a small dorsal fin or spines on the back, teal glowing seams. The silhouette and the role's clothes and prop must still say who it was (the customer's raincoat, the intern's coffee cup, the printer's paper tray ...).
 For the printer and the notification (not people): the same idea on an object: extra eyes on the panel, cable tentacles, barnacles, void patches; for c3 tentacles and many eyes.
 Animate the added tentacles: in each of the 4 frames move their tips by about one pixel, so they wriggle while walking.

Rules:
 - Same style and proportions as the source: ink outline around every added part, light from the top left, 2-3 shades per colour, NO anti-aliasing, NO gradients, NO text.
 - The canvas may grow by up to 6 px on each side and 8 px at the top for tentacles or fins; keep exactly 4 frames of equal width, keep the feet on the bottom row and the figure horizontally centred in each frame (pad every frame the same way).
 - Keep the teal possession glow (eyes). Never use the enemy-shot magenta #FF2E88 or the player orange #FF9F1C.
 - No gore: no blood, no wounds, no exposed flesh or organs, no bodily fluids, no teeth. Tentacles, eyes, fins, spots, barnacles and starry void are fine: eerie and a little absurd, not disgusting.
 - Everything original: no existing game, film or brand character.

Then write out/preview-c1.png, out/preview-c2.png and out/preview-c3.png (for every name: frame 0 of the original and of the variant side by side, at 4x, on a dark slate background #3B4558) and LOOK at them. Iterate until: c1 reads as "something is slightly off", c2 as "clearly turning into something from the deep", c3 as "an eldritch thing in office clothes", and each still reads as its role at 1x.

When done, reply with the list of files in out/ and one line per stage saying what you checked.
