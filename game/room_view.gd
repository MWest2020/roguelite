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


func refresh_if_needed() -> void:
	if sim.room_index != _room_index or sim.doors_open != _doors_open or look != _look_drawn:
		_look_drawn = look
		_room_index = sim.room_index
		_doors_open = sim.doors_open
		queue_redraw()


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
	var t := _tex(key)
	if t == null:
		return
	if key == "cooler" and not front:
		coolers.append(foot)
	var s := t.get_size()
	var at := (foot - Vector2(s.x / 2.0, s.y)).floor()
	if flip:
		_flipped(t, at)
	else:
		draw_texture(t, at)


## Draws `t` mirrored left-right with its top left at `at`.
func _flipped(t: Texture2D, at: Vector2) -> void:
	draw_set_transform(at + Vector2(t.get_width(), 0), 0.0, Vector2(-1, 1))
	draw_texture(t, Vector2.ZERO)
	draw_set_transform(Vector2.ZERO)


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
		_draw_door(2)
		return
	# Three room bases (wall decor and floor cables differ), one per room in turn.
	var variant := posmod(sim.room_index, 3)
	var base := _tex("base" if variant == 0 else "base_%d" % variant)
	# Lore phase 4 improvement round: a boss's arena may bring its own room base (`base`: Rack 0's
	# raised-floor hall instead of the floor's carpet).
	var own := _arena_base()
	if own != null:
		base = own
	if base != null:
		draw_texture(base, Vector2.ZERO)
	# Arena pass 2: the boss's hall has a stage curtain along the back wall instead of the office.
	var hall := _is_hall()
	if hall:
		_draw_curtain()
	for d in [0, 1, 3]:
		_draw_door(d)
	# v0.13 the inner walls of a closet or a hallway, under everything that stands in the room.
	_draw_inner_walls(room)
	# Art pass (lore-q3 section 25): the template's flat floor decals (the Hold Queue's lane runner).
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
			draw_texture(t, at)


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
	# Style A: the look's own wall tiles (stylea/room/inner-top.png over a block, inner-face.png
	# along a face that looks down on floor), tiled; the game's own drawn rectangles otherwise.
	var a_top: Texture2D = pack.texture("room/inner-top.png") if pack.has_style("room/inner-top.png") else null
	var a_face: Texture2D = pack.texture("room/inner-face.png") if pack.has_style("room/inner-face.png") else null
	for b in room.wall_blocks:
		var r := GameView.rect(Rect2(b))
		if a_top != null:
			# (the quality gate: a block with the floor's own tile grid read as floor; the frame's
			# solid parts are near-black navy with a lighter teal edge)
			draw_rect(r, Color("#0E1B23"))
			draw_rect(r.grow(-1), Color("#213845"), false, 1.0)
			draw_rect(r, ink, false, 1.0)
			continue
		draw_rect(r, top_c)
		# A ceiling-tile grid on the top, so it reads as built wall, not as dark floor.
		var gx := floorf(r.position.x / 8.0) * 8.0 + 8.0
		while gx < r.end.x:
			draw_rect(Rect2(gx, r.position.y, 1, r.size.y), hatch)
			gx += 8.0
		var gy := floorf(r.position.y / 8.0) * 8.0 + 8.0
		while gy < r.end.y:
			draw_rect(Rect2(r.position.x, gy, r.size.x, 1), hatch)
			gy += 8.0
		draw_rect(r.grow(-1), rim, false, 1.0)
		draw_rect(r, ink, false, 1.0)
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
				if a_face != null:
					draw_texture_rect(a_face, f, true)
					draw_rect(Rect2(f.position.x, f.end.y, f.size.x, 3), Color(ink, 0.35))
					continue
				draw_rect(f, face)
				draw_rect(Rect2(f.position.x, f.position.y, f.size.x, 1), rim)
				draw_rect(Rect2(f.position.x, f.end.y - 3, f.size.x, 3), shade)
				draw_rect(Rect2(f.position.x, f.end.y, f.size.x, 3), Color(ink, 0.35))
				draw_rect(Rect2(f.position.x, f.position.y - 1, f.size.x, f.size.y + 1), ink, false, 1.0)
			else:
				x += RoomLayout.SHAPE_CELL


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
				draw_texture(t, Vector2(r.get_center().x - t.get_width() / 2.0, wall_bottom - t.get_height()).floor())
		1, 3:
			var t := _tex("side_door_" + state)
			if t != null:
				var x: float = 0.0 if d == 3 else GameView.room_px(sim.room).x - t.get_width()
				var at := Vector2(x, r.get_center().y - t.get_height() / 2.0).floor()
				if d == 1:
					_flipped(t, at)
				else:
					draw_texture(t, at)
		2:
			var t := _tex("front_door_" + state)
			if t != null:
				draw_texture(t, Vector2(r.get_center().x - t.get_width() / 2.0, GameView.room_px(sim.room).y - t.get_height()).floor())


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
		if free:
			_put(d[0], Vector2(x, WALL_FOOT))
	for s in CORNER_DECOR:
		var foot: Vector2 = s[1]
		var free := true
		for o in taken:
			var r := GameView.rect(Rect2(o)).grow(4)
			if foot.x > r.position.x - 8 and foot.x < r.end.x + 8 and absf(foot.y - r.end.y) < 24:
				free = false
		if free:
			_put(s[0], foot, s[2])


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
		draw_texture_rect_region(t, Rect2(Vector2(x, y).floor(), Vector2(w, t.get_height())), Rect2(0, 0, w, t.get_height()))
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
