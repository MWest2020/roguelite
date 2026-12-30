extends Node2D
## Draws the room from the theme's room kit (theme.json "room", sprites in the theme folder) on the
## 480x270 game grid (GameView). Two instances: the back layer (`front = false`: the baked room
## base with floor, walls, light and floor cables, the doors, the props against the back wall and
## the decoration) under the characters, and the front layer (`front = true`: the props against
## the front wall and the front wall strip) over them, so a character behind a desk is hidden by
## it, as in the approved style frame. Which prop stands on which desk-sized obstacle is chosen
## from the obstacle's position, never from an RNG: the same seed gives the same room.

var sim: CoreSim
var pal := {}
var pack: ThemePack
var front := false
var _doors_open := false
var _room_index := -1
var _kit := {}
## v0.3: the department of the floor (floors.json `look`): its room bases and front wall come from
## room/<look>/ when the theme has them; "" is the Helpdesk.
var look := ""
var _look_drawn := ""
const LOOK_KEYS := ["base", "base_1", "base_2", "front_wall"]
## Where back-wall furniture stands (just below the wall's skirting).
const WALL_FOOT := 59.0
## Style A: the layer the back layer's doors, inner walls and furniture are drawn on, in front of
## the room's light (game/stylea/room_over.gd; main.gd sets it). Without it everything is drawn
## on this node, as the game's own look does.
var over: Node2D
## The canvas item the drawing functions draw on (this node, or `over` while it draws).
var _ci: CanvasItem = self
## Style A: `_put` only notes what it would draw ([picture, top left in layout units, mirrored]).
var _dry := false
var _dry_out: Array = []


func refresh_if_needed() -> void:
	if sim.room_index != _room_index or sim.doors_open != _doors_open or look != _look_drawn:
		_look_drawn = look
		_room_index = sim.room_index
		_doors_open = sim.doors_open
		queue_redraw()
		if over != null:
			over.queue_redraw()


func _tex(key: String) -> Texture2D:
	var ck := key if look.is_empty() or not key in LOOK_KEYS else look + "/" + key
	if not _kit.has(ck):
		var rel: String = pack.meta.get("room", {}).get(key, "")
		if ck != key and not rel.is_empty():
			var alt := rel.get_base_dir().path_join(look).path_join(rel.get_file())
			if ResourceLoader.exists(pack.dir + alt):
				rel = alt
		_kit[ck] = pack.texture(rel) if not rel.is_empty() else null
	return _kit[ck]


## Draws `key` with its bottom centre at `foot` (screen pixels).
## v0.14 (Mark, 17 Dec 2026: "Watercoolers: facts or jokes"): where the water coolers stand in
## this room (their feet, game pixels), filled while the room is drawn; main.gd lets the player
## read one with the action button.
var coolers: Array[Vector2] = []


func _put(key: String, foot: Vector2, flip := false) -> void:
	var rel := str(pack.meta.get("room", {}).get(key, ""))
	# Style A, phase 2: a department's own piece of furniture (stylea/room/<look>/<piece>.png, the
	# same size and footprint), else the Helpdesk's.
	if GameView.style_a and not look.is_empty() and not key in LOOK_KEYS and not rel.is_empty():
		var alt := _a_look_rel(rel)
		if alt != rel:
			_put_tex(pack.texture(alt), alt, foot, flip, key == "cooler")
			return
	_put_tex(_tex(key), rel, foot, flip, key == "cooler")


## Draws picture `t` (its path `rel`) with its bottom centre at `foot`.
func _put_tex(t: Texture2D, rel: String, foot: Vector2, flip := false, cooler := false) -> void:
	if t == null:
		return
	var s := t.get_size()
	var at := (foot - Vector2(s.x / 2.0, s.y)).floor()
	if GameView.style_a:
		# (the quality gate of 29 Dec: furniture in a corner stood over the side wall: three
		# layout units, four pixels, inside it)
		var room_w := GameView.room_px(sim.room).x
		if s.x < room_w - 30.0:
			at.x = clampf(at.x, 15.0, room_w - 15.0 - s.x)
		at = GameView.snap(at)
	if _dry:
		_dry_out.append([rel, at, flip])
		return
	if cooler and not front:
		coolers.append(foot)
	if flip:
		_flipped(t, at)
	else:
		_ci.draw_texture(t, at)


## Draws `t` mirrored left-right with its top left at `at`.
func _flipped(t: Texture2D, at: Vector2) -> void:
	_ci.draw_set_transform(at + Vector2(t.get_width(), 0), 0.0, Vector2(-1, 1))
	_ci.draw_texture(t, Vector2.ZERO)
	_ci.draw_set_transform(Vector2.ZERO)


## The desks along the walls (the room template's furniture is drawn by prop_layer.gd).
func _wall_obstacles(room: RoomLayout) -> Array[Rect2i]:
	# v0.2: the lore terminal and the screens are drawn by object_layer.gd; a broken screen's
	# obstacle sits off the map.
	var out: Array[Rect2i] = []
	for k in range(room.template_obstacles, room.obstacles.size()):
		var o := room.obstacles[k]
		# Lore phase 3 review round: an arena's fixtures (pillars, stage lip) are not wall desks.
		if room.fixture_from >= 0 and k >= room.fixture_from:
			continue
		if k == room.terminal or o == RoomLayout.GONE or (k < room.breakable.size() and room.breakable[k] != 0) or room.screen_hp.has(k):
			continue
		out.append(o)
	return out


func _pick(options: Array, o: Rect2i) -> String:
	return options[posmod(o.position.x / 8 + sim.room_index * 3, options.size())]


func _draw() -> void:
	if sim == null or pack == null:
		return
	var room := sim.room
	var mid := sim.room.inner.get_center().y
	if not front:
		coolers.clear()
	if front:
		for o in _wall_obstacles(room):
			if o.get_center().y > mid:
				_draw_prop(o, false)
		var strip := _tex("front_wall")
		if strip != null:
			# (lore round 3: along the whole front of a big hall)
			var rp := GameView.room_px(room)
			var x := 0.0
			while x < rp.x:
				draw_texture(strip, Vector2(x, rp.y - strip.get_height()))
				x += strip.get_width()
		# Style A: where a closet's or a hall's wall reaches the front of the room, its dark mass
		# takes the front strip too.
		if GameView.style_a and pack.has_style("room/inner-top.png"):
			for b in room.wall_blocks:
				if b.end.y >= room.inner.end.y:
					var mr := _a_mass_rect(room, b, GameView.room_px(room))
					draw_rect(Rect2(mr.position.x, mr.end.y - 8.0, mr.size.x, 8.0), Color("#0E1B23"))
		_draw_door(2)
		return
	var hall := _a_draw_base(room)
	# Style A: the floor's decals lie under the room's light; the rest stands in front of it.
	if GameView.style_a and over != null:
		_draw_floor_decals(room)
		return
	_draw_back(room, hall, mid)


## The room's base (one of three in turn, a boss arena's own, style A's bare one for a closet or
## a hall) and a hall's curtain. Returns whether this is the boss's hall.
func _a_draw_base(room: RoomLayout) -> bool:
	# Three room bases (wall decor and floor cables differ), one per room in turn.
	var variant := posmod(sim.room_index, 3)
	var base := _tex("base" if variant == 0 else "base_%d" % variant)
	# Lore phase 4 improvement round: a boss's arena may bring its own room base (`base`: Rack 0's
	# raised-floor hall instead of the floor's carpet).
	var own := _arena_base()
	if own != null:
		base = own
	elif GameView.style_a and not room.wall_blocks.is_empty() and pack.has_style("room/base-bare.png"):
		# Style A: a closet's or a hall's own walls stand where the base's wall pieces would hang.
		base = pack.texture(_a_look_rel("room/base-bare.png"))
	if base != null:
		_ci.draw_texture(base, Vector2.ZERO)
	# Arena pass 2: the boss's hall has a stage curtain along the back wall instead of the office.
	var hall := _is_hall()
	if hall:
		_draw_curtain()
	return hall


## Style A: what lies under the room's light (the base, the curtain, the floor's decals), drawn
## on `ci` inside the lit room's own picture (game/stylea/glow_view.gd).
func draw_under(ci: CanvasItem) -> void:
	if sim == null or pack == null or front:
		return
	_ci = ci
	_a_draw_base(sim.room)
	_a_draw_runner()
	_a_draw_rug()
	for h in a_hangings():
		var ht := pack.texture(str(h["pic"]))
		if ht != null:
			_ci.draw_texture(ht, Vector2(float(h["at"][0]), float(h["at"][1])) / GameView.A_K)
	_draw_floor_decals(sim.room)
	_ci = self


## Style A: the back layer's standing part, drawn on `ci` (game/stylea/room_over.gd) after the light.
func draw_over(ci: CanvasItem) -> void:
	if sim == null or pack == null or front:
		return
	_ci = ci
	_draw_back(sim.room, _is_hall(), sim.room.inner.get_center().y, false)
	_ci = self


## Style A: the kit's pieces this layer stands in the room, [[picture, top left in layout units,
## mirrored]], for the light pass (their screens glow, their feet throw a contact shadow).
func a_pieces() -> Array:
	if sim == null or pack == null:
		return []
	var room := sim.room
	var mid := room.inner.get_center().y
	_dry = true
	_dry_out = []
	if front:
		for o in _wall_obstacles(room):
			if o.get_center().y > mid:
				_draw_prop(o, false)
	else:
		if not _is_hall() and sim.band.get("decor", true):
			_draw_decor(room)
		for o in _wall_obstacles(room):
			if o.get_center().y <= mid:
				_draw_prop(o, true)
	_dry = false
	return _dry_out


func _draw_back(room: RoomLayout, hall: bool, mid: float, decals := true) -> void:
	for d in [0, 1, 3]:
		_draw_door(d)
	# v0.13 the inner walls of a closet or a hallway, under everything that stands in the room.
	_draw_inner_walls(room)
	# Art pass (lore-q3 section 25): the template's flat floor decals (the Hold Queue's lane runner).
	if decals:
		_draw_floor_decals(room)
	# v0.12 (Mark, 15 Dec 2026: "fewer, more quality"): no loose papers or chairs on the floor.
	# (lore phase 4: a band with `decor` false, the Hold Queue's void, has no office furniture)
	if not hall and sim.band.get("decor", true):
		_draw_decor(room)
	for o in _wall_obstacles(room):
		if o.get_center().y <= mid:
			_draw_prop(o, true)


## Art pass, 28 Dec 2026 (docs/plans/lore-q3.md section 25): a room template's `floor` entries
## [{sprite: a key of theme.json "room", at: [x, y] the decal's top left in world units}] are flat
## decals on the floor, under the doors' light, the furniture and everyone: the Hold Queue's carpet
## runner, which makes its belt rows one lane up to the counter. Mirrored with the room. View only:
## the Core never reads `floor`.
func _draw_floor_decals(room: RoomLayout) -> void:
	var tdef: Dictionary = room.template_def
	if tdef.is_empty():
		if room.template < 0 or room.template >= pack.room_templates.size():
			return
		tdef = pack.room_templates[room.template]
	for d in tdef.get("floor", []):
		var t := _tex(str(d.get("sprite", "")))
		if t == null or not d.get("at", null) is Array:
			continue
		var at := GameView.to_screen(Vector2(float(d["at"][0]), float(d["at"][1]))).floor()
		if room.mirrored:
			_flipped(t, Vector2(GameView.room_px(room).x - at.x - t.get_width(), at.y))
		else:
			_ci.draw_texture(t, at)


## v0.13 (Mark, 16 Dec 2026: "Room sizing: sometimes a toilet, a hallway?"): the inner walls of a
## shaped room (RoomLayout.wall_blocks), in the colours of the outer wall: a dark top with a
## lighter rim, and a front face along every edge that looks down onto the floor, with skirting.
const INNER_FACE := 12.0
func _draw_inner_walls(room: RoomLayout) -> void:
	if room.wall_blocks.is_empty():
		return
	var top_c: Color = pal.get("slate", Color(0.23, 0.27, 0.35))
	var hatch: Color = pal.get("night", Color(0.12, 0.13, 0.19))
	var face: Color = pal.get("wall", Color(0.55, 0.58, 0.64))
	var ink: Color = pal.get("ink", Color(0.08, 0.07, 0.11))
	var rim := top_c.lightened(0.25)
	var shade := face.darkened(0.3)
	# Style A: the look's own inner walls (the dark mass with the frame's band round it, and the
	# back wall's own face along every edge that looks down on floor).
	if pack.has_style("room/inner-top.png") and pack.has_style("room/inner-face.png"):
		_a_inner_walls(room, pack.texture(_a_look_rel("room/inner-face.png")))
		return
	for b in room.wall_blocks:
		var r := GameView.rect(Rect2(b))
		_ci.draw_rect(r, top_c)
		# A ceiling-tile grid on the top, so it reads as built wall, not as dark floor.
		var gx := floorf(r.position.x / 8.0) * 8.0 + 8.0
		while gx < r.end.x:
			_ci.draw_rect(Rect2(gx, r.position.y, 1, r.size.y), hatch)
			gx += 8.0
		var gy := floorf(r.position.y / 8.0) * 8.0 + 8.0
		while gy < r.end.y:
			_ci.draw_rect(Rect2(r.position.x, gy, r.size.x, 1), hatch)
			gy += 8.0
		_ci.draw_rect(r.grow(-1), rim, false, 1.0)
		_ci.draw_rect(r, ink, false, 1.0)
	# The front faces: along every stretch of a block's bottom edge where floor lies below, a wall
	# face with a skirting board and a soft shadow on the floor.
	for b in room.wall_blocks:
		if b.end.y >= sim.room.inner.end.y:
			continue
		var x := b.position.x
		while x < b.end.x:
			if not room.in_wall_block(Vector2(x + 4, b.end.y + 4)):
				var x0 := x
				while x < b.end.x and not room.in_wall_block(Vector2(x + 4, b.end.y + 4)):
					x += RoomLayout.SHAPE_CELL
				var seg := GameView.rect(Rect2(x0, b.end.y, x - x0, 0))
				var f := Rect2(seg.position.x, seg.position.y - INNER_FACE, seg.size.x, INNER_FACE)
				_ci.draw_rect(f, face)
				_ci.draw_rect(Rect2(f.position.x, f.position.y, f.size.x, 1), rim)
				_ci.draw_rect(Rect2(f.position.x, f.end.y - 3, f.size.x, 3), shade)
				_ci.draw_rect(Rect2(f.position.x, f.end.y, f.size.x, 3), Color(ink, 0.35))
				_ci.draw_rect(Rect2(f.position.x, f.position.y - 1, f.size.x, f.size.y + 1), ink, false, 1.0)
			else:
				x += RoomLayout.SHAPE_CELL


## Style A's inner walls (the quality gate of 29 Dec 2026: "black blocks with a hairline outline
## read as missing tiles; the faces are too low; a strip of back wall belongs to no room").
## - Every block is one dark mass with its neighbours; a block under the back wall takes the wall
##   above it too, so the back wall's face stands only above floor.
## - Round the mass, wherever floor lies beside or above it, the frame's wall-top band: six
##   pixels, a dark outer line, a lighter inner one.
## - Along every edge that looks down on floor a wall face 32 pixels high (lower only where the
##   block itself is lower): the back wall's plaster, shade and skirting, and its shadow's line.
const A_FACE := 24.0
## Phase 2: the band's colours per department [band, its light line, its dark edge] (the
## Helpdesk's teal band is Marketing's floor tile and joint: there it melted into the floor).
const A_BAND := {"": ["#213845", "#2D4A54", "#15242D"], "marketing": ["#2B3140", "#3A3F4E", "#1E2230"],
	"hr": ["#302A2F", "#4B3F3A", "#14121C"],
	# (phase 3: never the floor's own tile; the board's band in its panelling's dark wood)
	# (code review L5: never the floor's bevel either; service's and the server room's band in
	# their wall's own tones, a step apart from the floor)
	"service": ["#415161", "#5B6D74", "#14121C"], "server": ["#415161", "#56607A", "#14121C"],
	"board": ["#3A2218", "#5C3626", "#14121C"],
	# (phase 4: the Cloud's band in its cladding's slate, the upper floor's in the plaster's shade,
	# the roof's in the parapet's concrete; never the floor's tile nor its bevel)
	"cloud": ["#3A3F4E", "#56607A", "#14121C"], "upper": ["#53595E", "#85A2AB", "#14121C"],
	"roof": ["#415161", "#53595E", "#14121C"],
	# (floors 11-12: the cabin's panels, the module's white panels; never the floor's tile nor its bevel)
	"strato": ["#415161", "#5B6D74", "#14121C"], "orbit": ["#53595E", "#677072", "#0B0E14"]}
func _a_inner_walls(room: RoomLayout, face: Texture2D) -> void:
	var mass := Color("#0E1B23")
	var clocked := false
	var a_faces := 0
	var bc: Array = A_BAND.get(look, A_BAND[""])
	var band := Color(bc[0])
	var line := Color(bc[1])
	var edge := Color(bc[2])
	var px := 1.0 / GameView.A_K
	var cell := float(RoomLayout.SHAPE_CELL)
	var inner := Rect2(room.inner)
	var wall_top := 3.0
	# (a block against a side of the room takes the room's own wall there too: in a small room
	# the outer frame would stand apart in the dark)
	var size := GameView.room_px(room)
	for b in room.wall_blocks:
		_ci.draw_rect(_a_mass_rect(room, b, size), mass)
	for b in room.wall_blocks:
		var r := GameView.rect(Rect2(b))
		var tops := b.position.y <= room.inner.position.y
		# The top edge: runs of cells with floor above them.
		var x := float(b.position.x)
		while x < b.end.x:
			var x0 := x
			while x < b.end.x and _a_floor(room, inner, Vector2(x + cell / 2.0, b.position.y - cell / 2.0)):
				x += cell
			if x > x0:
				var seg := GameView.rect(Rect2(x0, b.position.y, x - x0, 0))
				_ci.draw_rect(Rect2(seg.position.x, r.position.y, seg.size.x, 6.0 * px), band)
				_ci.draw_rect(Rect2(seg.position.x, r.position.y, seg.size.x, px), edge)
				_ci.draw_rect(Rect2(seg.position.x, r.position.y + 5.0 * px, seg.size.x, px), line)
			else:
				x += cell
		# The left and right edges: runs of cells with floor beside them (a block under the back
		# wall: up to the wall's top where the back wall's face stands beside it).
		for side in 2:
			var out_x: float = b.position.x - cell / 2.0 if side == 0 else b.end.x + cell / 2.0
			var y := float(b.position.y)
			while y < b.end.y:
				var y0 := y
				while y < b.end.y and _a_floor(room, inner, Vector2(out_x, y + cell / 2.0)):
					y += cell
				if y > y0:
					var seg := GameView.rect(Rect2(b.position.x, y0, b.size.x, y - y0))
					var top := seg.position.y
					if tops and y0 <= b.position.y:
						top = wall_top
					var h := seg.end.y - top
					var bx: float = r.position.x if side == 0 else r.end.x - 6.0 * px
					_ci.draw_rect(Rect2(bx, top, 6.0 * px, h), band)
					_ci.draw_rect(Rect2(r.position.x if side == 0 else r.end.x - px, top, px, h), edge)
					_ci.draw_rect(Rect2(r.position.x + 5.0 * px if side == 0 else r.end.x - 6.0 * px, top, px, h), line)
				else:
					y += cell
	# The faces, after every mass and band (a face stands in front of the block above its foot).
	var fw := face.get_width()
	var fh := face.get_height()
	for b in room.wall_blocks:
		if b.end.y >= room.inner.end.y:
			continue
		var tops := b.position.y <= room.inner.position.y
		var x := float(b.position.x)
		while x < b.end.x:
			var x0 := x
			while x < b.end.x and _a_floor(room, inner, Vector2(x + cell / 2.0, b.end.y + cell / 2.0)):
				x += cell
			if x > x0:
				var seg := GameView.rect(Rect2(x0, b.end.y, x - x0, 0))
				var high := minf(A_FACE, fh)
				if not tops:
					high = minf(high, _a_mass_above(room, Vector2(x0 + cell / 2.0, b.end.y - cell / 2.0)) * GameView.SCALE)
				high = floorf(high * GameView.A_K) / GameView.A_K
				var fx := seg.position.x
				while fx < seg.end.x:
					var w := minf(fw, seg.end.x - fx)
					_ci.draw_texture_rect_region(face, Rect2(fx, seg.position.y - high, w, high), Rect2(0, fh - high, w, high))
					fx += fw
				_ci.draw_rect(Rect2(seg.position.x, seg.position.y - high, seg.size.x, px), edge)
				_ci.draw_rect(Rect2(seg.position.x, seg.position.y, seg.size.x, 3.0 * px), edge)
				# The face's two ends: a cap in the band's colours where the wall's mass goes on
				# beside it (a face that ends on floor has its block's own band there).
				for side in 2:
					var beside := Vector2(x0 - cell / 2.0 if side == 0 else x + cell / 2.0, b.end.y - cell / 2.0)
					if not room.in_wall_block(beside) and inner.has_point(beside):
						continue
					var cx: float = seg.position.x if side == 0 else seg.end.x - 3.0 * px
					_ci.draw_rect(Rect2(cx, seg.position.y - high, 3.0 * px, high), band)
					_ci.draw_rect(Rect2(seg.position.x if side == 0 else seg.end.x - px, seg.position.y - high, px, high), edge)
					_ci.draw_rect(Rect2(seg.position.x + 2.0 * px if side == 0 else seg.end.x - 3.0 * px, seg.position.y - high, px, high), line)
				# (the gate's round 5: the wall's top stays straight behind a tall thing that stands
				# against this face, the lore terminal: the thing overlaps the wall's top, the wall
				# is not raised a block behind it)
				# A long face carries what a wall carries: a clock, and a vent when there is room.
				if high >= A_FACE - 0.5 and seg.size.x >= 60.0:
					# (phase 2, the gate of floor 2: three clocks side by side in a closet; in a
					# department a room has one clock, on its first long face)
					var hang := [] if not look.is_empty() and clocked else [["room/wall-clock.png", 0.3]]
					clocked = true
					# (in a department its own wall piece where there is room, else on a face
					# that has no clock: floor 4's gate saw halls carry only a clock and a vent)
					var own_w := "room/%s/wall-a.png" % look if not look.is_empty() else ""
					# (phase 3, floor 4's gate: one picture on every face read as a stamp; a
					# department's other wall pieces, wall-a-1, wall-a-2, in turn)
					if not own_w.is_empty() and a_faces > 0:
						var alt_w := "room/%s/wall-a-%d.png" % [look, a_faces % 3]
						if pack.has_style(alt_w):
							own_w = alt_w
					a_faces += 1
					if not own_w.is_empty() and pack.has_style(own_w) and (hang.is_empty() or seg.size.x >= 130.0):
						hang.append([own_w, 0.5 if hang.is_empty() else 0.7])
					elif seg.size.x >= 130.0:
						hang.append(["room/wall-vent.png", 0.7])
					for h in hang:
						if pack.has_style(h[0]):
							var wt := pack.texture(h[0])
							var at_f := float(h[1])
							# (floor 6's gate round 1, agy: "the patch panel hangs directly behind the crash-cart
							# laptop in a closet": on floors 5-7 a face's piece moves along the face to where the
							# lore terminal does not stand in front of it, else it is not hung)
							if GameView.style_a and look in A_SLIDE_LOOKS:
								at_f = _a_face_free(room, seg, wt.get_width(), [at_f, 0.25, 0.75, 0.5, 0.85, 0.15])
								if at_f < 0.0:
									continue
							_ci.draw_texture(wt, GameView.snap(Vector2(seg.position.x + seg.size.x * at_f - wt.get_width() / 2.0, seg.position.y - high + 4.0)))
			else:
				x += cell


## Style A, floors 5-7 (floor 6's gate round 1): the first of `places` (shares of face `seg`, layout
## units) where a piece `w` layout units wide hangs clear of the lore terminal standing in front of the
## face (its columns, with two units of air, when its foot is within a cell and a half of the face);
## -1 when there is none.
func _a_face_free(room: RoomLayout, seg: Rect2, w: float, places: Array) -> float:
	if room.terminal < 0:
		return float(places[0])
	# (the terminal's drawing is wider than its obstacle: a crash cart of 40 pixels on 22 units)
	var tr := GameView.rect(Rect2(room.obstacles[room.terminal])).grow_individual(6.0, 0.0, 6.0, 0.0)
	if tr.end.y < seg.position.y or tr.position.y > seg.position.y + 36.0:
		return float(places[0])
	var half := w / 2.0 + 2.0
	for f in places:
		var cx: float = seg.position.x + seg.size.x * float(f)
		if cx - half < seg.position.x or cx + half > seg.end.x:
			continue
		if cx + half <= tr.position.x or cx - half >= tr.end.x:
			return float(f)
	return -1.0


## The layout rectangle of block `b`'s dark mass: the block, and the room's own wall beyond it on
## every side of the room it touches (the back wall up to its top).
func _a_mass_rect(room: RoomLayout, b: Rect2i, size: Vector2) -> Rect2:
	var r := GameView.rect(Rect2(b))
	var x0 := r.position.x
	var y0 := r.position.y
	var x1 := r.end.x
	var y1 := r.end.y
	if b.position.y <= room.inner.position.y:
		y0 = 0.0
	if b.position.x <= room.inner.position.x:
		x0 = 0.0
	if b.end.x >= room.inner.end.x:
		x1 = size.x
	if b.end.y >= room.inner.end.y:
		y1 = size.y
	return Rect2(x0, y0, x1 - x0, y1 - y0)


## Whether world point `p` is floor of this room (inside, and in no inner wall).
func _a_floor(room: RoomLayout, inner: Rect2, p: Vector2) -> bool:
	return inner.has_point(p) and not room.in_wall_block(p)


## How far the wall's mass goes up from world point `p` (world units, at most the face's height).
func _a_mass_above(room: RoomLayout, p: Vector2, most := A_FACE / GameView.SCALE) -> float:
	var cell := float(RoomLayout.SHAPE_CELL)
	var n := 0.0
	while n < most and (room.in_wall_block(p - Vector2(0, n)) or p.y - n < room.inner.position.y):
		n += cell
	return n


## Doors: 0 top (in the back wall), 1 right, 2 bottom (in the front strip), 3 left.
func _draw_door(d: int) -> void:
	# v0.2 floors: a side without a neighbouring room has no door, only wall.
	if not sim.room.has_door(d):
		return
	var r := GameView.rect(Rect2(sim.room.doors[d]))
	var state := "open" if sim.doors_open else "locked"
	match d:
		0:
			var t := _tex("door_" + state)
			if t != null:
				var wall_bottom := float(pack.meta.get("room", {}).get("wallBottom", 48))
				_ci.draw_texture(t, Vector2(r.get_center().x - t.get_width() / 2.0, wall_bottom - t.get_height()).floor())
		1, 3:
			var t := _tex("side_door_" + state)
			if t != null:
				var x: float = 0.0 if d == 3 else GameView.room_px(sim.room).x - t.get_width()
				var at := Vector2(x, r.get_center().y - t.get_height() / 2.0).floor()
				if d == 1:
					_flipped(t, at)
				else:
					_ci.draw_texture(t, at)
		2:
			var t := _tex("front_door_" + state)
			if t != null:
				_ci.draw_texture(t, Vector2(r.get_center().x - t.get_width() / 2.0, GameView.room_px(sim.room).y - t.get_height()).floor())


## A prop on a desk-sized obstacle: the sprite's bottom centre on the bottom centre of the
## obstacle's footprint. Props against the back wall face the room; against the front wall we see
## their backs.
func _prop_key(o: Rect2i, back_wall: bool) -> String:
	var wide := o.size.x > 56
	if back_wall:
		return _pick(["desk", "desk_b"], o) if wide else _pick(["copier", "printer", "cabinet", "cooler"], o)
	return "desk_back" if wide else "cabinet"


func _draw_prop(o: Rect2i, back_wall: bool) -> void:
	var r := GameView.rect(Rect2(o))
	var key := _prop_key(o, back_wall)
	# Against the back wall the footprint (the Core's obstacle) ends a few pixels above the wall's
	# foot; the sprite stands on the floor line so it does not float on the wall.
	var foot_y := maxf(r.end.y + 1, WALL_FOOT) if back_wall else r.end.y + 1
	_put(key, Vector2(r.get_center().x, foot_y))
	if GameView.style_a and back_wall and key in ["desk", "desk_b"]:
		_a_companions(Vector2(r.get_center().x, foot_y))


## Style A: what stands with a desk against the back wall, as in the frame: an office chair
## pushed in under the monitor (we see its back) and a partition post at the desk's end. View
## only, no obstacle: the Core's room does not know them. A chair is left out where it would
## stand in the way to a door or over another piece of furniture; a post where there is no room.
func _a_companions(foot: Vector2) -> void:
	var room := sim.room
	var chair := "room/chair-back.png"
	if pack.has_style(chair):
		var t := pack.texture(chair)
		var cf := foot + Vector2(-8.0, 13.0)
		var cr := Rect2(cf - Vector2(t.get_width() / 2.0, t.get_height() * 0.4), Vector2(t.get_width(), t.get_height() * 0.4))
		if _a_free(room, cr, foot):
			_put_tex(t, chair, cf)
	var post := "room/post.png"
	# (floor 7's gate round 1: "a stray floor-1 cubicle post beside the mahogany desk": the board has
	# no cubicles, A_NO_POST)
	if pack.has_style(post) and not (look in A_NO_POST):
		var t := pack.texture(post)
		for side in [1.0, -1.0]:
			var pf: Vector2 = foot + Vector2(side * 25.0, 0.0)
			var pr := Rect2(pf - Vector2(t.get_width() / 2.0 + 1.0, 30.0), Vector2(t.get_width() + 2.0, 30.0))
			if _a_free(room, pr, foot):
				_put_tex(t, post, pf)
				break


## Style A, phase 3: the departments whose desks stand without the Helpdesk's partition post.
const A_NO_POST := ["board", "cloud", "upper", "roof", "strato", "orbit"]


## Whether layout rectangle `r` is free for a companion of the piece at `own` (its foot): inside
## the room, on floor, clear of every door's approach and of every other obstacle.
func _a_free(room: RoomLayout, r: Rect2, own: Vector2) -> bool:
	var size := GameView.room_px(room)
	if r.position.x < 14.0 or r.end.x > size.x - 14.0 or r.end.y > size.y - 8.0:
		return false
	for d in 4:
		if room.has_door(d) and GameView.rect(Rect2(room.doors[d])).grow(22.0).intersects(r):
			return false
	for o in room.obstacles:
		if o == RoomLayout.GONE:
			continue
		var orr := GameView.rect(Rect2(o))
		if orr.grow(1.0).intersects(r) and not orr.grow_individual(2, 12, 2, 12).has_point(own):
			return false
	for b in room.wall_blocks:
		if GameView.rect(Rect2(b)).intersects(r):
			return false
	return true


## Decoration (not solid): furniture standing against the back wall and plants in the corners,
## as in the style frame, wherever no obstacle stands. Characters can only reach the wall with
## their feet in front of this furniture, so they are always drawn in front of it.
const BACK_WALL_DECOR := [
	["cabinet", 42], ["copier", 74], ["cooler", 160], ["desk", 300], ["printer", 412],
]
const CORNER_DECOR := [
	["plant", Vector2(22, 62), false], ["plant", Vector2(458, 62), true],
	["plant_small", Vector2(22, 262), false], ["plant_small", Vector2(458, 262), true],
]


func _draw_decor(room: RoomLayout) -> void:
	# v0.13: a closet or hallway has its inner walls where the back-wall furniture would stand.
	if not room.wall_blocks.is_empty():
		return
	var mid := sim.room.inner.get_center().y
	# The lore terminal (object_layer.gd) takes its corner too.
	var taken := _wall_obstacles(room)
	if room.terminal >= 0:
		taken.append(room.obstacles[room.terminal])
	# Furniture an obstacle already shows is not repeated as decoration.
	var used := {}
	for o in _wall_obstacles(room):
		if o.get_center().y <= mid:
			var k := _prop_key(o, true)
			used[k.replace("desk_b", "desk")] = true
	# Style A, phase 2 (floor 4's gate: "boss rooms bare, the back-wall row repeats"): in a
	# department one of its own pieces stands in this row in two rooms of three and in the boss
	# room, A_SET; view only, as all of this row.
	# (floor 5's gate round 1: a framed print hung over the ticket kiosk) A note on the back wall
	# (the whiteboard, a poster, the rainbow) keeps its place free of the row's furniture in style A.
	# (code review f5-2 L2: on every floor in style A, checked on floors 1-4: without it floor 4's
	# copier and printer stood behind the whiteboard and the poster)
	var notes := _a_note_spans()
	# Style A (floor 5's gate round 2: "the smiley kiosk overlaps the back-wall locker"): in a
	# department the corner pieces are decided first, and every piece of the row keeps clear of what
	# already stands there (a piece is placed only where it does not collide, as a wall piece is
	# hung); the Helpdesk's plants stand in front of its cabinets as before, the game's own look too.
	var corner_ok := _a_corner_free(taken)
	# (floors 2-4 passed their gates with their rows as they were: the rule is floors 5-7's, A_SLIDE_LOOKS)
	var keep_clear := GameView.style_a and look in A_SLIDE_LOOKS
	if keep_clear:
		for k in CORNER_DECOR.size():
			var cs: Array = CORNER_DECOR[k]
			var ct := _tex(cs[0])
			if corner_ok[k] and ct != null and (cs[1] as Vector2).y < mid:
				notes.append(_a_span(ct, cs[1]))
	var set_rel := _a_set_piece()
	if not set_rel.is_empty():
		# (at the first of the row's places that is free, the cooler's first; that place then
		# shows nothing else)
		var st := pack.texture(set_rel)
		for x in A_SET_SLOTS.get(look, [160.0, 74.0, 412.0, 300.0, 42.0]):
			var half := st.get_width() / 2.0 + 2.0
			var ok := true
			for o in taken:
				var r := GameView.rect(Rect2(o))
				if o.get_center().y <= mid and x + half > r.position.x and x - half < r.end.x:
					ok = false
			for sp in notes:
				if x + half > sp.x and x - half < sp.y:
					ok = false
			if ok:
				_put_tex(st, set_rel, Vector2(x, WALL_FOOT))
				used[{160.0: "cooler", 74.0: "copier", 412.0: "printer", 300.0: "desk", 42.0: "cabinet"}[x]] = true
				if keep_clear:
					notes.append(_a_span(st, Vector2(x, WALL_FOOT)))
				break
	for d in BACK_WALL_DECOR:
		var t := _tex(d[0])
		if t == null or used.has(d[0]):
			continue
		var x: float = d[1]
		var half := t.get_width() / 2.0 + 2.0
		var free := true
		for o in taken:
			var r := GameView.rect(Rect2(o))
			if o.get_center().y <= mid and x + half > r.position.x and x - half < r.end.x:
				free = false
		for sp in notes:
			if x + half > sp.x and x - half < sp.y:
				free = false
		if free:
			_put(d[0], Vector2(x, WALL_FOOT))
			if keep_clear:
				notes.append(_a_span(t, Vector2(x, WALL_FOOT)))
	for k in CORNER_DECOR.size():
		if corner_ok[k]:
			_put(CORNER_DECOR[k][0], CORNER_DECOR[k][1], CORNER_DECOR[k][2])


## Which of CORNER_DECOR's places are free of the room's wall obstacles (`taken`).
func _a_corner_free(taken: Array) -> Array:
	var out := []
	for s in CORNER_DECOR:
		var foot: Vector2 = s[1]
		var free := true
		for o in taken:
			var r := GameView.rect(Rect2(o)).grow(4)
			if foot.x > r.position.x - 8 and foot.x < r.end.x + 8 and absf(foot.y - r.end.y) < 24:
				free = false
		out.append(free)
	return out


## Style A: the columns (layout units) picture `t` takes with its bottom centre at `foot`, as
## `_put_tex` places it (kept inside the side walls), with a unit of air each side.
func _a_span(t: Texture2D, foot: Vector2) -> Vector2:
	var w := t.get_width()
	var x0 := clampf(floorf(foot.x - w / 2.0), 15.0, GameView.room_px(sim.room).x - 15.0 - w)
	return Vector2(x0 - 1.0, x0 + w + 1.0)


## Style A, phase 3 (floor 4's gate: "back-wall hangings collide with and draw over wall
## furniture"): a department's wall pieces are pictures of their own (room/<look>/hangings.json,
## art/stylea/room/build.py), each hung only where nothing stands in front of it in the back-wall
## row (furniture, a desk, the set piece, a corner plant) and no note hangs (the whiteboard, a
## poster, the rainbow); none in a closet, a hall or an arena. glow_view.gd lights the floor under
## the ones hung. Worked out once per room.
var _hang_room := -1
var _hang_look := ""
var _hang_vis: Array = []
## Phase 3: what else stands in the room (main.gd sets it): the drawn rectangles of the room objects
## and the template furniture, layout units.
var a_more: Callable = Callable()
const A_HANG_NOTES := ["whiteboard", "poster", "rainbow"]
func a_hangings() -> Array:
	if not GameView.style_a or look.is_empty() or front or sim == null or sim.room == null:
		return []
	# (code review 3, L2/L3: decided once per room, from what stands in it when the room's objects and
	# furniture are built; the key is cheap and nothing is gathered while it holds. A computer that
	# bursts in the fight does not hang the wall again)
	if sim.room_index == _hang_room and look == _hang_look:
		return _hang_vis
	var got = a_more.call() if a_more.is_valid() else []
	if got == null:
		return []
	var more: Array = got
	_hang_room = sim.room_index
	_hang_look = look
	_hang_vis = []
	var rows: Array = pack.style_json("room/%s/hangings.json" % look).get(str(posmod(sim.room_index, 3)), [])
	if rows.is_empty() or not sim.room.wall_blocks.is_empty() or _arena_base() != null or _is_hall():
		return _hang_vis
	# What stands in the back-wall row, as column ranges in layout units (its foot near the wall's).
	var spans: Array[Vector2] = []
	for pc in a_pieces():
		var t := pack.texture(str(pc[0]))
		var at: Vector2 = pc[1]
		if t != null and at.y + t.get_height() <= WALL_FOOT + 12.0:
			spans.append(Vector2(at.x, at.x + t.get_width()))
	# (code review 2, L5: the room's objects, a computer or the lore terminal, and the template's
	# furniture that stand in the back-wall row: their drawn rectangles, layout units)
	# (floor 5's gate round 2: "the pedestal computer blocks the wall SLA monitor": one that stands
	# further out but reaches up in front of a piece's own height hides it too, `tall`)
	var tall: Array[Rect2] = []
	for r in more:
		var rr: Rect2 = r
		if rr.end.y <= WALL_FOOT + 12.0:
			spans.append(Vector2(rr.position.x, rr.end.x))
		elif look in A_SLIDE_LOOKS:
			# (floors 5-7 only: floors 2-4 kept their hangings as their gates saw them)
			tall.append(rr)
	spans.append_array(_a_note_spans())
	# (the back door and its frame: nothing hangs over it)
	if sim.room.has_door(0):
		var dr := GameView.rect(Rect2(sim.room.doors[0]))
		spans.append(Vector2(dr.position.x - 4.0, dr.end.x + 4.0))
	var wall_x := Vector2(GameView.rect(Rect2(sim.room.inner)).position.x + 12.0, GameView.rect(Rect2(sim.room.inner)).end.x - 12.0)
	for h in rows:
		# (four layout units of air: a hanging that nearly touched an easel read as pressed flat to it)
		var x0 := float(h["span"][0]) / GameView.A_K - 4.0
		var x1 := float(h["span"][1]) / GameView.A_K + 4.0
		# (the piece's lower edge, layout units: what stands in front and reaches above it hides it)
		var ht := pack.texture(str(h["pic"]))
		var hang_foot: float = float(h["at"][1]) / GameView.A_K + (float(ht.get_height()) if ht != null else 0.0) - 4.0
		# (floor 4's gate round 2: a piece that lights the room, the softbox, a wall screen, moves
		# along the wall to the nearest free place, up to 48 pixels, rather than go dark)
		# (floor 5's gate round 2, "under-dressed": on floors 5-7 every piece moves so, the small ones
		# find the gaps between the row's furniture)
		var slides: bool = h.get("light", null) != null or look in A_SLIDE_LOOKS
		var tries: Array = [0] if not slides else [0, -8, 8, -16, 16, -24, 24, -32, 32, -40, 40, -48, 48]
		for dx_px in tries:
			var dx := float(dx_px) / GameView.A_K
			if x0 + dx < wall_x.x or x1 + dx > wall_x.y:
				continue
			var free := true
			for sp in spans:
				if sp.y > x0 + dx and sp.x < x1 + dx:
					free = false
					break
			for tr in tall:
				if tr.end.x > x0 + dx and tr.position.x < x1 + dx and tr.position.y < hang_foot:
					free = false
					break
			if free:
				var hv: Dictionary = h if dx_px == 0 else h.duplicate(true)
				if dx_px != 0:
					hv["at"][0] = int(hv["at"][0]) + int(dx_px)
					if hv.get("light", null) is Array:
						hv["light"][0] = float(hv["light"][0]) + float(dx_px)
				_hang_vis.append(hv)
				# (and what hangs takes its place: the next piece keeps clear of it)
				spans.append(Vector2(x0 + dx, x1 + dx))
				break
	# (the ones with a halo first: a piece beside one hangs over the halo's plaster, never under it)
	var lit: Array = _hang_vis.filter(func(v): return v.get("light", null) != null)
	_hang_vis = lit + _hang_vis.filter(func(v): return v.get("light", null) == null)
	return _hang_vis


## Style A, phase 3 (floor 5's gate round 1): a department's carpet runner (room/<look>/runner.png)
## from the back door to the front door, only in a room that has both, no closet, hall or boss room:
## a runner with no door at its end read as a beam with no source.
func _a_draw_runner() -> void:
	if look.is_empty() or not sim.room.has_door(0) or not sim.room.has_door(2) or not sim.room.wall_blocks.is_empty():
		return
	if sim.floor_mode and sim.floor != null and sim.floor.room(sim.room_id).kind == "boss":
		return
	var rel := "room/%s/runner.png" % look
	if not pack.has_style(rel):
		return
	var t := pack.texture(rel)
	_ci.draw_texture(t, Vector2(320.0 - 28.0, 76.0) / GameView.A_K)


## Style A, phase 3 (floor 5's gate round 2: "the boss room is nearly bare"): a department's
## waiting-area carpet (room/<look>/rug.png, seven tiles by three) in the lower middle of its boss
## room, on the floor's joints; not in a closet, a hall or an arena with a base of its own.
func _a_draw_rug() -> void:
	if look.is_empty() or not sim.room.wall_blocks.is_empty() or _arena_base() != null or _is_hall():
		return
	if not sim.floor_mode or sim.floor == null or sim.floor.room(sim.room_id).kind != "boss":
		return
	var rel := "room/%s/rug.png" % look
	if not pack.has_style(rel):
		return
	var t := pack.texture(rel)
	_ci.draw_texture(t, Vector2(208.0, 216.0) / GameView.A_K)


## Phase 3: the departments whose wall pieces all move along the wall to a free place (floors 5-7).
const A_SLIDE_LOOKS := ["service", "server", "board", "cloud", "upper", "roof", "strato", "orbit"]
## Style A: the column ranges (layout units) of the notes that hang on the back wall (the
## whiteboard, a poster, the rainbow; object_layer.gd draws them flat on the wall), [] outside style A.
func _a_note_spans() -> Array[Vector2]:
	var out: Array[Vector2] = []
	if not GameView.style_a or sim == null:
		return out
	for p in sim.pickups:
		if p.kind == "note" and str(p.note) in A_HANG_NOTES:
			var nt := pack.texture(str(pack.meta.get("props", {}).get(str(p.note), "")))
			if nt != null:
				var nx := GameView.to_screen(p.pos).x
				out.append(Vector2(nx - nt.get_width() / 2.0 - 2.0, nx + nt.get_width() / 2.0 + 2.0))
	return out


## Style A, phase 2: the department's own piece that stands in the back-wall row, per room in
## turn ("" none); a boss room the last of its list. Pictures of the department's own furniture.
const A_SET := {"hr": ["", "room/hr/planter.png", "room/hr/planter.png"],
	"marketing": ["", "room/marketing/planter.png", "room/marketing/planter.png"],
	# (phase 3: the self-service pillar, the half-height rack, the fig tree)
	# (floor 5's gate round 1: the planter pieces stood into the HUD band; set.png is the same piece
	# at most 48 pixels tall)
	# (floor 5's gate round 2: "normal rooms lack one strong glowing source": the ticket kiosk, the
	# room's focal light (light.json: its screen's reach), stands in every Service room)
	"service": ["room/service/set.png", "room/service/set.png", "room/service/set.png"],
	# (floor 6's gate round 1: "the server room barely glows": its set piece, the rack with the lit
	# console, is the room's focal light as Service's kiosk is, light.json; in every room)
	"server": ["room/server/set.png", "room/server/set.png", "room/server/set.png"],
	# (floor 7's gate round 1: "give the room a focal light": the standing brass lamp, whose warm cone
	# is the room's strong light, in every board room, as Service's kiosk)
	"board": ["room/board/lamp.png", "room/board/lamp.png", "room/board/lamp.png"],
	# (phase 4: the Cloud's immersion tank of glowing coolant, the penthouse's aquarium, the roof's
	# patio heater by the smoking corner: each room's focal light, light.json)
	"cloud": ["room/cloud/set.png", "room/cloud/set.png", "room/cloud/set.png"],
	"upper": ["room/upper/set.png", "room/upper/set.png", "room/upper/set.png"],
	"roof": ["room/roof/set.png", "room/roof/set.png", "room/roof/set.png"],
	# (floors 11-12: the stratosphere's flight radar console, the orbit's plant growth chamber)
	"strato": ["room/strato/set.png", "room/strato/set.png", "room/strato/set.png"],
	"orbit": ["room/orbit/set.png", "room/orbit/set.png", "room/orbit/set.png"]}
## (floor 6's gate round 2: the server room's console rack stands in every room, so it takes the
## copier's place first and leaves the water cooler, frame A's, where it was)
const A_SET_SLOTS := {"server": [74.0, 412.0, 300.0, 160.0, 42.0],
	# (phase 4: floors 8-10 as the server room: the water cooler, read by the player, stays)
	"cloud": [74.0, 412.0, 300.0, 160.0, 42.0], "upper": [74.0, 412.0, 300.0, 160.0, 42.0], "roof": [74.0, 412.0, 300.0, 160.0, 42.0],
	"strato": [74.0, 412.0, 300.0, 160.0, 42.0], "orbit": [74.0, 412.0, 300.0, 160.0, 42.0]}
func _a_set_piece() -> String:
	if not GameView.style_a or not A_SET.has(look):
		return ""
	var l: Array = A_SET[look]
	var boss: bool = sim.floor_mode and sim.floor != null and sim.floor.room(sim.room_id).kind == "boss"
	var rel := str(l[-1] if boss else l[posmod(sim.room_index, l.size())])
	return rel if not rel.is_empty() and pack.has_style(rel) else ""


## Style A, phase 2: a department's own picture of a style A room piece (stylea/room/<look>/), else
## the Helpdesk's (a closet's bare base and the inner walls' face carry the department's floor and wall).
func _a_look_rel(rel: String) -> String:
	if look.is_empty():
		return rel
	var alt := rel.get_base_dir().path_join(look).path_join(rel.get_file())
	return alt if pack.has_style(alt) else rel


## Arena pass 2: this is the floor boss's room and the boss has an `arena` (the town hall).
func _is_hall() -> bool:
	if not sim.floor_mode or sim.floor == null or sim.floor.room(sim.room_id).kind != "boss":
		return false
	var bt: int = sim.floor.boss_type
	# (lore phase 4: only a hall with a `curtain`: Nyarlathotep's town hall, not Azathoth's Centre)
	return bt >= 0 and bt < pack.enemy_defs().size() and pack.enemy_defs()[bt].get("arena", null) is Dictionary \
		and bool(pack.enemy_defs()[bt]["arena"].get("curtain", false))


## Arena pass 2: the hall's curtain (props.hall_curtain, tiled) over the back wall's face.
func _draw_curtain() -> void:
	var rel: String = pack.meta.get("props", {}).get("hall_curtain", "")
	if rel.is_empty() or not ResourceLoader.exists(pack.dir + rel):
		return
	var t := pack.texture(rel)
	var x0 := GameView.to_screen(Vector2(sim.room.inner.position.x, 0)).x
	var x1 := GameView.to_screen(Vector2(sim.room.inner.end.x, 0)).x
	var y := WALL_FOOT - 2.0 - t.get_height()
	var x := x0
	while x < x1:
		var w := minf(t.get_width(), x1 - x)
		_ci.draw_texture_rect_region(t, Rect2(Vector2(x, y).floor(), Vector2(w, t.get_height())), Rect2(0, 0, w, t.get_height()))
		x += t.get_width()


## Lore phase 4 improvement round: the boss room's own base (its boss's `arena.base`), or null.
func _arena_base() -> Texture2D:
	if not sim.floor_mode or sim.floor == null or sim.floor.room(sim.room_id).kind != "boss":
		return null
	var bt: int = sim.floor.boss_type
	if bt < 0 or bt >= pack.enemy_defs().size():
		return null
	var ar = pack.enemy_defs()[bt].get("arena", null)
	if not ar is Dictionary or str(ar.get("base", "")).is_empty():
		return null
	var rel := str(ar["base"])
	return pack.texture(rel) if ResourceLoader.exists(pack.dir + rel) else null
