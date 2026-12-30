# Lore and Quarter 3 mockups

A mockup for `docs/plans/lore-q3.md` §7, so Mark can see title concept A. Not production art.

| File | What |
|---|---|
| `docs/images/lore-q3/title-concept-a.png` | Title concept A, "the window leaks", two frames at 2x: A1 the violet rift in the night sky behind the logo, the city lights pulled towards it; A2 the same moment in the 9-second power cut: the room dark, the rift the only light, the silhouette of a tall figure with a mask on a stick, the colleagues' eyes violet |

## Provenance

- **Made by:** the script `art/plans-lore-q3/mockups.py` (Pillow and numpy), written by Claude
  (model `claude-opus-5-5`) on 2026-12-26. No image model, no prompt, no external reference images.
- **Base:** a 4x screenshot of today's title screen (v0.17, `game/title_menu.gd`), made with
  `godot --path . -- --screenshot=title.png --show-title --frames=240` and scaled back to the
  480x270 grid. Everything added (the rift, the glow, the silhouette, the violet eyes) is drawn
  from primitives in the script with ordered dithering only; nothing else is loaded.
- **Run:** `uv run --quiet --with numpy --with pillow python art/plans-lore-q3/mockups.py title.png`
  (deterministic: no random draws).
- **Font:** the A1/A2 labels use `themes/b_helpdesk/fonts/Silkscreen-Regular.ttf` (OFL, already in
  the repository). The labels are for this document only; in the game no text is baked into an
  image (rule 9).
