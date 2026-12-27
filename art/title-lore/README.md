# Title concept A: the figure in the rift

The sprite for title concept A of `docs/plans/lore-q3.md` §7 ("the window leaks"): in the title's
power cut a tall figure with a mask on a stick stands against the violet rift, behind the glass.
The rift itself is drawn in code (`game/title_menu.gd`, `_build_rift`), not from an image.

| File | What |
|---|---|
| `themes/b_helpdesk/title/rift-figure.png` | 36x66, transparent: the figure from the chest up, ink with a 1-pixel violet rim on the rift side (backlit), lapels and a tie knot, a tall pale mask with a tapering jaw, two narrow horizontal eye slits in shadowed sockets and no mouth on a stick |

## Provenance

- **Made by:** `art/title-lore/build.py` (Pillow), written by Claude (model `claude-opus-5-5`) on
  2026-12-27. Drawn pixel by pixel from primitives on the theme palette (ink, void, paper); no image
  model, no prompt, no reference images.
- **Run:** `uv run --quiet --with pillow python art/title-lore/build.py` (deterministic).
