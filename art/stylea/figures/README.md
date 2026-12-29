# art/stylea/figures: style A's figure sheets

The spec is `docs/reference/style-a.md` (§5 sizes, §6 sheets, §7 animation, §9 pipeline).

| File | What |
|---|---|
| `prompts.py` | the table of figures; writes `prompts/<id>-walk.txt`, `-act.txt`, `-strike.txt` (the strike seen from the front and from behind), a boss's `-move-<attack>.txt`, and `refs.json` |
| `mkrefs.py` | `ref/<id>-design.png`: the game's own sprite, enlarged, as the design reference |
| `gen.sh <name>`, `genr.sh` (retries), `genall.sh <id> ...` | ask agy's `generate_image`; the picture goes to `src/` as delivered |
| `build.py [id ...] [--check[=dir]]` | reads the pictures, writes `themes/b_helpdesk/stylea/figures/<id>.png`, `<id>-glow.png`, `stylea/figures.json` |
| `rig.py` | the walks built from parts: side legs drawn by rule on the generated bodies, front and back legs and arms redrawn per phase from the standing frame (`"rig"` in `fixes/<id>.json`) |
| `anchors.py` | the heroes' anchors (where a worn item attaches, per zone, row and column), written to `figures.json` with every build; `--check` draws them (`<id>-anchors.png`) |
| `poseguide.py` | the pose guides (grey mannequins, reference images): `ref/pose-strike.png` for a `<id>-strike` picture, `ref/pose-blow-<kind>.png`, `ref/pose-side-<kind>.png` and `ref/pose-hurt.png` for the second pass's pictures |
| `fixes/<id>.json` | hand fixes as data (frame order, mirrored frames, pixel edits, clips, cuts); `build.py` lists the keys |
| `provenance.py`, `tries.json` | write `PROVENANCE.md` |

```sh
python3 art/stylea/figures/prompts.py
art/stylea/figures/genall.sh de-klant
cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/stylea/figures/build.py de-klant --check
python3 art/stylea/figures/provenance.py
```

What the build does that a generated sheet cannot: one head for the whole walk and the idle (the
first walk frame's, laid where each frame's own head is), the bob (the body above the hips a
pixel lower on contact and down frames, a pixel higher on up frames, feet where they are), the
body's middle on one point of the cell in every frame, and the idle's breath frame.

Phase 1b: a generated sheet does not hold a walk cycle (a few wide strides, a few small steps), so
the walk is made by rule from its parts (`rig.py`): contact, down, passing, up, twice, the stance
foot moving back one stride a frame (`stride` in `figures.json` is exactly that distance), the far
leg a step darker, a one-pixel bob. Motion is judged in the game (`--record` with `--reel-of`), not
on a sheet.

Phase 1b, second pass (the blow with its in-betweens, the hit, the ready stance): three more
pictures per figure, all asked for by `prompts.py` with the figure's own walk and action sheets
and a pose guide as the three references:

| Picture | Layout | Fills |
|---|---|---|
| `<id>-blow` | 3 rows (side, front, back) x 6: ready stance, pull-back, contact, just after, recovery, way back up | front and back rows: columns 8 (and 9, its breath), 10, 11, 20, 12, 21. Its side row comes out as a flat profile and is not used |
| `<id>-side` | 2 rows x 4, all side view: ready stance, way into the pull-back, pull-back, contact; just after, recovery, way back up, ready stance | side row: columns 8, 16, 10, 11, 20, 12, 21 |
| `<id>-hurt` | 3 rows x 4: ready stance, recoil, stagger, way back up | columns 13, 22, 18 |
| `<id>-mv-<attack>` (bosses) | 3 rows x 5: windup, blow, just after, follow-through, way back up | `<id>-moves.png`, eight columns per attack |

The sheet has 23 columns: 0-7 walk, 8-9 idle (the ready stance and its breath), 10 pull-back,
11 contact, 12 recovery, 13 recoil, 14-15 freed/down, 16 the way into the pull-back, 17 the
pull-back's second hold drawing, 18 the hit's way back up, 19 the held contact's second drawing
(by rule: the body a pixel further into the blow, what has left the hand two pixels further out),
20 the drawing between contact and recovery, 21 the drawing between recovery and idle, 22 the
stagger. Clips: `strike` [11, 19, 20, 12], `recover` [21], `hit` [13, 22, 18], `wind` [10] for a
hero and [16, 10, 17] for the others. `figures.json`'s `_doc` gives the timings they are drawn for.

What the build does with these pictures: one scale per picture from its ready stances (a pixel
under the standing height); only the walk and action sheets' colours; the walk's head on the
front and back rows' blow poses and the back row's hit (the three-row pictures draw the head a
little small); hair colours above the neck brought to the walk head's (`head_recolour` in fixes
for what the rule misses); in the side row a pose stands with its rear foot where the idle's is,
so a lunge goes forward, in the other rows with the middle of its feet; a leap is lifted off the
floor as far as its picture shows. The front and back walks are still made from the first action
sheet's standing frame; only the idle is the new ready stance. Lessons: say the walk sheet's
real proportions in the prompt (the head is two fifths of the height; "lean, four heads" got a
small head); a pose guide fixes the layout and the scale; a figure whose walk sheet has eight a
row may come back with eight a row (`mv_grid` in fixes picks the poses, or ask again); what is
carried must be named in every pose's own text or it drops out when the arms fly.
