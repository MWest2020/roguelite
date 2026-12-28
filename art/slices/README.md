# art/slices: the art of the two style slices

Mark (mail, 28 Dec 2026, on the style frames of `docs/plans/art-overhaul.md`): "A en B zijn
geweldig. Kun je van beide 1 level maken en previewen?" This folder is the pipeline behind those
two playable rooms (`game/slice/`, `docs/plans/art-overhaul.md` §"The two slices").

| File | What |
|---|---|
| `prompts/*.txt` | one prompt per generated sheet (the provenance: `PROVENANCE.md`) |
| `gen.sh <name>` | asks agy's `generate_image` for `prompts/<name>.txt`, saves `src/<name>.jpg` |
| `src/*.jpg` | the sheets as the model delivered them, not edited |
| `cut.py` | keys the flat ground out of a sheet and cuts it into its pieces |
| `palette-a.json` | style A's 32 colours |
| `build.py` | cuts, builds the rigs, bakes style A's sheets, writes `themes/b_helpdesk/slice/` |

```sh
art/slices/gen.sh hero-parts          # one sheet again (needs agy, Mark's Ultra login)
cd /tmp && uv run --quiet --with pillow --with numpy --with scipy python <repo>/art/slices/build.py
godot --headless --path <repo> --import
```

## One figure, two looks

A figure is generated once, as a **parts sheet**: head, torso, upper arm, forearm with hand, thigh,
lower leg with shoe (and the hero's keyboard), apart from each other on flat magenta. `cut.py`
finds the pieces; `build.py` gives each its size, its joint and its place on its parent
(`FIGURES`: fractions of the piece's picture, tuned by eye on `themes/b_helpdesk/slice/check/`)
and writes a rig. The far arm and leg are the near ones again, darker.

The clips (`themes/b_helpdesk/slice/anims.json`: idle, an eight-pose walk, attack, hit, freed) are
written once for one skeleton and shared by every figure, with a few overrides (the hero carries a
keyboard; a possessed colleague reaches forward; De Klant stomps).

- **Style B** plays the clips on a `Skeleton2D` of `Bone2D`s with an `AnimationPlayer`
  (`game/slice/rig_actor.gd`): cubic interpolation, blended changes, any frame rate, any size.
- **Style A** is the same poses sampled as frames (walk: 8), drawn at half size on the 480x270
  grid, snapped to the palette, with a one-pixel ink outline (`pixelize`). Two choices are style
  A's own: the head is drawn 18 % larger (a face needs its pixels) and the hero's keyboard is a
  lighter slate. The keycap shot is drawn by hand in the script.

Rooms and props: one generated room per style (the same prompt but for the style line), props from
one sheet per style. Style A's are brought to the grid and the palette the same way (lone pixels
of a colour are folded into their neighbours).

What this pipeline does not do yet is listed in `docs/plans/art-overhaul.md`: one facing (mirrored
for left), no worn items, no corruption stages, one room.
