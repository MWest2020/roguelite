# Provenance of style A's icons

The item icons `themes/b_helpdesk/stylea/props/icon-*.png` (126: one per item, and the two
`-blink` and `-wide` looks of the Second Shadow and the Tentacle Arm) and the status icons
`themes/b_helpdesk/stylea/status/*.png` (17). 28 and 29 Dec 2026. `build.py` builds all of them
again from the maps and checks them (24 x 24 and 12 x 12, alpha 0 or 255, palette colours only,
a closed ink outline, one accent ramp per item and it is its category's).

## Drawn in code, nothing generated

- **Made by:** Claude (Anthropic), as letter maps in `maps_a.py`, `maps_b.py`, `maps_c.py`
  (items) and `maps_status.py` (statuses): one letter a pixel. No image model was called and no
  picture was read: there is no `src/` folder and no prompt.
- **What each icon shows** follows the item: its name and flavour in
  `themes/b_helpdesk/items/<id>.json` and `text.json`, and the idea of the game's own 16 x 16 icon
  (`art/items-v15n/`, `art/status-v16/`: also our own drawings), so an item is the same thing in
  both looks. No pixel of those icons is used and none is enlarged: every map is drawn for the
  24 x 24 (12 x 12) grid, the drawing about 20 x 20 (10 x 10).
- **Rules:** `docs/reference/style-a.md` §3, §4, §11 (ink outline, three flat steps lit from
  the top left, the master palette, no dither) and `docs/reference/item-icons.md` (one object,
  one accent ramp per category, no letters or digits). The build adds the light and shade edges
  and the outline the same way for every icon.
- **Originality:** our own drawings of office objects; no other game's icons, shapes or names.

## Hand passes

Each part was reviewed on its 6x contact sheet (`build.py --check <dir>`) and the icons a
stranger would not name were drawn again: 7 of part a, 8 of part b, 19 of part c in the first
rounds; then the hoverboard, the deadline headband, the travel mug and the steel ruler; of the
statuses the snowflake, the hook (was two chain links), the paper jam and the weekend (was a
parasol, now a drink with a straw).
