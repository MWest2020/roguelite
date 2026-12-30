# Provenance: style A's worn items

All pictures under `themes/b_helpdesk/stylea/wear/pieces/` are **drawn by hand in code** (letter grids
in `pieces_*.py`, 29 Dec 2026, Claude) and built by `build.py`. No image model was used, no
reference picture other than the game's own art:

- the designs follow the game's own worn strips (`themes/b_helpdesk/wear/`, drawn by code in
  v0.14-v0.17) for what each piece is and its colours; no pixel of them is used;
- sizes were read off the heroes' style A sheets (`stylea/figures/*.png`: a head is about 20
  pixels wide, a hand 4);
- the `sheet` pieces (`sneakers`, `skates`, `slippers`, `castors`, `wobblewheel`, `loudshirt`,
  `pyjama`, each `-<hero>.png`) are made by `pieces_sheet.py` from the hero's own sheet (the
  figures' provenance: `art/stylea/figures/PROVENANCE.md`): the shoe or shirt pixels in another
  ramp, a print added.

Hand fixes: none outside the grids (the grids are the hand work). To change a piece, edit its
grid and run `build.py`.

Phase 1c (30 Dec 2026): no picture was generated. Redrawn by hand as grids: the wings, gills,
crystals and eye-stalks (`pieces_mutations.py`), the dark glasses (`pieces_head.py`), the
keyboards seen from the side (`pieces_start.side_board`). Made from the heroes' own sheets by
the build: `shades-sysadmin.png` (Hank's lens pixels recoloured) and
`hotdesker-without-left_hand.png` (Jonathan's sheet, the cup cleared or recoloured to his shirt
and a 3 x 3 fist drawn on the hand's point: `without.py`). The hand points of `hands.py` were
read off the sheets by eye on a 5 px grid.
