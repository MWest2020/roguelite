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
stranger would not name were drawn again (34 in the first rounds). Then an independent strict
review of the whole set (29 Dec 2026: items 7 out of 10, statuses 6) named what cost points:
the accent colour replacing the material, bevel-only shading, a glint on cloth and paper, key
grids of single pixels, 18 icons under 5 for recognisability, and the Second Shadow's shape too
near a well-known arcade ghost. After it 88 item icons were drawn again (32 of part a, 30 of
part b, 26 of part c: real materials with the accent on one part, a top and a side plane on
boxes, the look-alike groups parted by silhouette, the Second Shadow now a slanted human shadow)
and 12 of the 17 statuses (Lag a snail, Overheated a flame, CC'd two envelopes, Paper Jam a
sheet stuck in a slot, Kernel Panic a blue screen, a hook through a heart, two heads at a
table, and smaller fixes). That second set has not been through a second independent review.

## Phase 1c hand pass (29 Dec 2026)

After the fifth gate round (icons 8.1 and 7) these were drawn again, in the maps only, by the
same rules and with no generated picture: the Split Keyboard (two keyed halves tented apart on
a cable), the Dirty Whiteboard Eraser (a felt block with a grip, dust behind it), the Handset on
a Curly Cord (two cups and a coil), Gills (a face with feathered gills at both sides), the
Second Shadow and its two looks (a dark far side), the three look-alike keyboards (Clicky: one
key popping up; Five-Kilo: a thick slab with a cast carrying handle; Mechanical: two tall caps,
a bare switch with its cross stem and the third cap in the air), the Limp Castor (one wheel in its fork, no chair), Rubber Bands (no
box), Eyes Everywhere (one cluster), the Steel Ruler (diagonal, with ticks), the Hoverboard and
the Hole Punch (simpler), Fibre (its sparks joined to their strands); and the statuses Paper Jam
(a zigzag sheet in the slot, a red light), Stuck in a Meeting (two people at a table), Corrupted
(a screen torn in two), Social Engineered (a plain heart), CC'd and Frozen Screen (a dark
step). Coffee Spilled stays a brown drop: its colour is coffee (theme.json `statusColors`).
Not changed: the Membrane Wings' bottom outline (the build draws every outline one pixel).
