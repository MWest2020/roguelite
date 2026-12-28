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
| `poseguide.py` | `ref/pose-strike.png`: grey mannequins in the poses a `<id>-strike` picture is asked for (a reference image) |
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
