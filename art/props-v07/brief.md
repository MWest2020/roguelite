You are a pixel artist who draws with code. Work ONLY inside /tmp/claude-1000/-home-agent/42913e91-0c40-438a-b8c7-3389619268e8/scratchpad/v07/props (WORK). You may READ /home/agent/roguelite (an original top-down pixel-art office game, Godot) but do NOT modify anything there.

Read /home/agent/roguelite/art/props-v05/build.py (and props-v03/build.py, props-v04/build.py) for the style, palette (themes/b_helpdesk/theme.json "palette") and helpers of the game's props. Look at these sprites for scale and finish: /home/agent/roguelite/themes/b_helpdesk/props/icon-brandalarm.png, icon-koffiepot.png, icon-noodstop.png, icon-staking.png (item icons, about 10-13 px), whiteboard.png and whiteboard-lit.png (a wall prop), postit.png, and a room base /home/agent/roguelite/themes/b_helpdesk/room/base.png.

Draw these NEW sprites as Python 3 code (WORK/build.py, Pillow and numpy, run it with /home/agent/wordsworth/.venv/bin/python), writing PNGs to WORK/out/:

Item icons (each about 11-14 px wide, 10-13 px tall, readable at 1x, like the existing icon-*.png; a 1-px ink outline, a small dithered shadow under it like the other icons):
1. icon-rollerblades.png: one inline skate seen from the side: a chunky boot (teal/white), a row of 4 small wheels underneath.
2. icon-bureaustoel.png: an office-chair seat and backrest (dark grey fabric) bolted on top of a skateboard deck with two visible wheels: a hacked "office-chair skateboard".
3. icon-hoverboard.png: a sleek two-wheel self-balancing hoverboard, glossy black with gold trim (an executive's toy), a tiny gold light strip.
4. icon-deploysap.png: a tall slim energy-drink can, electric blue and silver with a white lightning-zigzag stripe (no letters, no logo), a pull tab on top.
5. icon-winkelwagen.png: a small steel shopping cart (wire basket, handle, two visible wheels) seen at three-quarter view, with one wheel slightly crooked.

Wall props (hang on the back wall like whiteboard.png, about 16-20 px wide x 20-24 px tall, plus a -lit variant that glows brighter when the player can read it, like whiteboard-lit.png):
6. poster.png and poster-lit.png: a framed motivational office poster: a thin dark frame, a pale background with an abstract image (a mountain peak with a tiny flag, or a rising arrow), and two or three grey bars where a caption would be (NO letters, NO digits, NO text).
7. rainbow.png and rainbow-lit.png: a company logo sign on the wall (a rounded square plaque, about 20 x 18) whose logo is a rainbow arc in five stripes (red, yellow, green, blue, violet — NO orange stripe and no magenta/pink: use #D9413A-ish red, #F2D64B yellow, #4FB86A green, #3F7FD9 blue, #7A4FC8 violet) — but the right half of the rainbow has been crudely painted over in flat corporate grey with a visible brush edge, and a tiny paint roller leans against the bottom of the plaque. The joke (it is no longer June) must read visually at 1x.

Rules: transparent background; NO anti-aliasing, NO gradients, NO text, letters, digits or logos of real brands; 1-pixel ink #14121C outline; light from the top left; 2-3 shades per colour; never the enemy-shot magenta #FF2E88 or the player orange #FF9F1C (and avoid orange-ish tones near it). Everything original, no real brands.

Also write out/preview.png: every sprite at 1x and 4x, on the Helpdesk carpet (a crop of base.png) and on a dark violet floor (#241638), and LOOK at it; iterate until each reads at 1x as what it is.

Reply with the files written and one line per sprite on what you checked.
