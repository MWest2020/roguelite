# Room kit, Theme B, direction A

The office room of the M1 art pass, on the 480x270 game grid (style guide §10), made to match the
approved style frame A (`art/style-frames/a/gameplay.png`).

- `build.py` writes `themes/b_helpdesk/room/` (the sprites the game draws) and `preview.png`.
  Run: `python3 art/room/build.py` (Pillow, numpy).
- `raw/`: the three generated sheets (props, wall pieces, a floor colour reference), made with agy
  with frame A as the reference image; `provenance.yml` has the prompts (4 generations, one a
  failed attempt).
- What is generated and what is drawn: the props (desks from the front and from behind, copier,
  printer, filing cabinets, water cooler, boxes, plants) and the wall pieces (door leaf, light
  panels, whiteboard, clock, notice board) come from the generated sheets, cut out, reduced to
  the grid with a palette-mode filter and locked to frame A's colours, plus the chair (floor
  clutter). The floor (frame A's carpet checker), the walls in perspective, the dithered light,
  the floor cables, loose papers and the side and front doors are drawn by `build.py` on the grid.
  Three room bases (`base.png`, `base-1.png`, `base-2.png`) differ in wall decor and cables; the
  game takes one per room in turn.

How the game uses it (`game/room_view.gd`): `base.png` is the room without doors and props; the
doors swap between locked (red light) and open when the room is cleared; each obstacle of the
Core (`RoomLayout`, solid for movement and shots) gets a prop: against the back wall a desk with a
monitor, a copier, a printer, cabinets or the water cooler, against the front wall a desk seen
from behind, boxes or cabinets. Back-wall furniture, corner plants, a chair in front of each
back-wall desk and loose papers (spots per room) are decoration (not solid). The furniture in the
middle of the room comes from the theme's room templates (`themes/b_helpdesk/rooms.json`): each
template places these same sprites (desk rows, a copier corner, plants, boxes, chairs) and gives
the Core their footprints; `game/prop_layer.gd` draws them y-sorted with the characters. Props against the front wall and the front wall strip are drawn over the
characters.
