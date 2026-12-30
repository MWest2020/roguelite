class_name RoomLayout
extends RefCounted
## One closed room of 960x540 world units (style guide §10; the game draws 2 units per game
## pixel): a top HUD band, walls on four sides with a door in the middle of each, obstacles (the
## furniture of a room template from the theme, plus a few desks along the walls), and the enemy
## waves.
## Room templates are data from the Theme Pack (an Array of {"obstacles": [{"rect": [x, y, w, h],
## "blocksShots": bool}]}, world units); the Core reads only those two fields (and `fixed`) and never
## knows what the furniture is. A template may be mirrored left-right, unless it is `fixed`. Obstacles always block movement;
## `blocksShots` false (a plant, say) lets every projectile pass.
## Everything random here comes from the layout stream, so a seed gives the same room whatever
## happens in combat. Coordinates are world units; layout values are whole units on purpose
## (platform-stable for the seed-regression goldens).

const SCREEN := Rect2i(0, 0, 960, 540)
const HUD_BAND := 44
const WALL := 24
const DOOR_WIDTH := 60
const OBSTACLE_DEPTH := 24
## The room inside the walls: x 24-936, y 68-516.
const INNER := Rect2i(WALL, HUD_BAND + WALL, 960 - 2 * WALL, 540 - HUD_BAND - 2 * WALL)
const PLAYER_START := Vector2i(480, 292)
const SPAWN_GRID := 8
const MIN_SPAWN_DISTANCE := 170

## Shot grid: cells of SHOT_CELL units, 1 where a wall or a shot-blocking obstacle is within
## reach. A point in a 0 cell needs no wall test (the fast path of the projectile pass).
const SHOT_CELL := 16
const SHOT_W := 960 / SHOT_CELL
const SHOT_H := (540 + SHOT_CELL - 1) / SHOT_CELL
## Navigation grid for enemies and the bot: cells of NAV_CELL units; a cell is blocked when its
## centre is within NAV_CLEAR of an obstacle or the wall. NAV_CLEAR is at least the largest body
## that walks the grid (Theme B's enemies have radius 13-16), so a route never leads through a gap
## that body cannot pass.
const NAV_CELL := 24
const NAV_W := 960 / NAV_CELL
const NAV_H := (540 + NAV_CELL - 1) / NAV_CELL
const NAV_CLEAR := 16
const NAV_CACHE := 16
## Passes of resolve_circle before it gives up on the spot, and the squared move that counts.
const RESOLVE_PASSES := 16
const RESOLVE_EPS := 0.000001
## How far a body may overlap a wall or obstacle and still count as fitting (float rounding).
const FIT_SLACK := 0.001

var index := 0
## Obstacles: all solid for movement; blocks_shots[k] is 1 when obstacle k also stops projectiles.
var obstacles: Array[Rect2i] = []
var blocks_shots := PackedByteArray()
## The template this room uses (index into the theme's list, -1 for none) and whether it is mirrored.
var template := -1
## Lore phase 4, round 4: the template itself (its props for the game; `template` indexes the list
## this room drew from, which on a band with its own templates is not the theme's whole list).
var template_def: Dictionary = {}
var mirrored := false
## The first `template_obstacles` obstacles are the template's; the rest are the desks along the walls.
var template_obstacles := 0
var _shot_grid := PackedByteArray()
var _nav_block := PackedByteArray()
var _flow_cache := {}
## Lore round 3 (Mark, 27 Dec 2026: "Misschien de kamer groter"): a room may be larger than the
## screen (a boss's arena `size`, set by resize()). These are the room's own measures; the
## constants above are an ordinary room's, which every room starts with.
var screen := SCREEN
var inner := INNER
var player_start := PLAYER_START
var shot_w := SHOT_W
var shot_h := SHOT_H
var nav_w := NAV_W
var nav_h := NAV_H
## Lore round 3: the obstacle indices of a boss's bulk (arena `body`; CoreSim removes them when the
## boss is freed).
var body_obstacles: Array[int] = []
## Doors: 0 top, 1 right, 2 bottom, 3 left; each the gap in the wall.
var doors: Array[Rect2i] = []
## waves[w] = Array of [enemy_type_index: int, position: Vector2i].
var waves: Array = []
## v0.2 floors: bit d set when door d leads somewhere (FloorMap); a missing door is wall. 15 (all
## four) outside a floor.
var door_mask := 15
## v0.2: the lore terminal (an obstacle index, -1 for none) and the breakable screens
## (breakable[k] is 1 for a screen; a broken screen's obstacle is moved off the map).
var terminal := -1
var breakable := PackedByteArray()
## Hit points left per damaged screen (obstacle index -> hp), kept by CoreSim.
var screen_hp := {}
## v0.13 the room's shape ("" for the whole room, else one of SHAPES), the part of INNER the
## player can walk in when it is a box or band (`open_rect`; INNER for an ordinary room), and the
## inner walls (their obstacle indices are `wall_from` .. `wall_from + wall_blocks.size() - 1`).
var shape := ""
var open_rect := INNER
var wall_blocks: Array[Rect2i] = []
var wall_from := -1
## Where screens broke (world units), for the debris the game draws.
var broken: Array[Vector2] = []
## v0.3: which computer each screen is (obstacle index -> kind index, the game picks the sprite;
## FloorMap draws it), and the kind of each broken one (parallel to `broken`).
var screen_kind := {}
## Lore phase 2: floor vents, [position (Vector2), direction 0 up 1 right 2 down 3 left, phase 0..1]
## (FloorMap._draw_vents; CoreSim.vent_state).
var vents: Array = []
## Lore phase 3 review round: the first obstacle index added by add_fixture (-1: none); the game
## draws those as the boss's own props, never as wall furniture.
var fixture_from := -1
var broken_kinds: Array[int] = []

const GONE := Rect2i(-4000, -4000, 1, 1)
## Screens: a monitor on a trolley (footprint in world units). v0.12 (Mark, 15 Dec 2026: "A
## computer you can blow up shouldn't be a small, almost indistinguishable thing"): a big cart,
## 72x28 units (30x18 before), so it reads as a thing to shoot at and is real cover.
const SCREEN_SIZE := Vector2i(72, 28)
## v0.13 room shapes (Mark, 16 Dec 2026: "Room sizing: sometimes a toilet, a hallway?"): inner
## walls (`wall_blocks`, solid obstacles that stop shots, drawn as wall) leave a smaller room.
##   closet: a box of CLOSET_SIZE in the middle, a corridor of CORRIDOR units to each door;
##   hall: a band HALL_DEPTH deep across the room (along the side doors, else from top to
##   bottom), a corridor to each door off it.
## Waves in a shaped room are SHAPE_WAVE of the normal size (FloorMap); no template furniture.
const SHAPES: Array[String] = ["closet", "hall"]
const SHAPE_WAVE := {"closet": 0.7, "hall": 0.9}
const CLOSET_SIZE := Vector2i(432, 232)
const HALL_DEPTH := 168
const CORRIDOR := 96
const SHAPE_CELL := 8
const TERMINAL_SIZE := Vector2i(44, 22)


## `enemy_types`: how many enemy types the caller has; `wave_sizes`: enemies per wave;
## `templates`: the theme's room templates (may be empty: then only desks along the walls).
## `opts` (v0.2 floors, all optional): terminal (bool: a lore terminal near a back corner),
## screens (int: breakable screens on open floor), door_mask (int, see door_mask), types (Array
## of enemy type indices the waves draw from, v0.3), desks ([min, max] desks along the walls, v0.15p).
static func generate(rng: RandomNumberGenerator, room_index: int, enemy_types: int, wave_sizes: Array,
		templates: Array = [], opts: Dictionary = {}) -> RoomLayout:
	var room := RoomLayout.new()
	room.index = room_index
	room.door_mask = int(opts.get("door_mask", 15))
	var cx := SCREEN.size.x / 2
	var cy := HUD_BAND + (SCREEN.size.y - HUD_BAND) / 2
	room.doors = [
		Rect2i(cx - DOOR_WIDTH / 2, HUD_BAND, DOOR_WIDTH, WALL),
		Rect2i(SCREEN.size.x - WALL, cy - DOOR_WIDTH / 2, WALL, DOOR_WIDTH),
		Rect2i(cx - DOOR_WIDTH / 2, SCREEN.size.y - WALL, DOOR_WIDTH, WALL),
		Rect2i(0, cy - DOOR_WIDTH / 2, WALL, DOOR_WIDTH),
	]
	# v0.13 a shaped room: its inner walls first (no template furniture, no desks along the walls).
	room.shape = str(opts.get("shape", ""))
	if not room.shape in SHAPES:
		room.shape = ""
	if not room.shape.is_empty():
		room._build_shape(cx, cy)
	var fixed := false
	# The furniture of a template, drawn from the layout stream (only when the theme has templates,
	# so a theme without them keeps its old layouts).
	if not templates.is_empty() and room.shape.is_empty():
		room.template = rng.randi_range(0, templates.size() - 1)
		room.template_def = templates[room.template]
		room.mirrored = rng.randi_range(0, 1) == 1
		# A template that goes with one painted room (`fixed`: the style slices) is never mirrored
		# and gets no desks along the walls: the picture is the room.
		fixed = bool(templates[room.template].get("fixed", false))
		if fixed:
			room.mirrored = false
		for o in templates[room.template].get("obstacles", []):
			room._add_obstacle(template_rect(o, room.mirrored), bool(o.get("blocksShots", true)))
	var template_count := room.obstacles.size()
	room.template_obstacles = template_count
	# The lore terminal stands just below the back wall, near the left or the right corner.
	if opts.get("terminal", false):
		# v0.3: flush in the corner. A 40-unit gap to the side wall was a pocket: the bot (and a
		# player who stood still) behind the terminal and the last enemy in front of it pushed
		# against it forever (the deep-floor fuzz found it).
		var left := rng.randi_range(0, 1) == 0
		var orc := room.open_rect
		var tx := orc.position.x if left else orc.end.x - TERMINAL_SIZE.x
		var box := Rect2i(tx, orc.position.y, TERMINAL_SIZE.x, TERMINAL_SIZE.y)
		var clash := false
		for other in room.obstacles:
			if other.grow(14).intersects(box):
				clash = true
		if clash:
			box.position.x = orc.end.x - TERMINAL_SIZE.x if left else orc.position.x
		room.terminal = room.obstacles.size()
		room._add_obstacle(box, true)
		template_count += 1
	# Desks against the top or bottom wall, clear of the doors and of each other.
	# v0.15p (Mark: "iets minder obstakels"): opts `desks` [min, max] (2-4 before).
	var desks: Array = [] if fixed else opts.get("desks", [2, 4])
	var obstacle_count := template_count + (0 if desks.is_empty() else rng.randi_range(int(desks[0]), int(desks[desks.size() - 1])))
	var tries := 0 if room.shape.is_empty() else 40
	while room.obstacles.size() < obstacle_count and tries < 40:
		tries += 1
		var w := 48 if rng.randi_range(0, 1) == 0 else 72
		var x := rng.randi_range(INNER.position.x + 12, INNER.end.x - 12 - w)
		x -= x % SPAWN_GRID
		var top := rng.randi_range(0, 1) == 0
		var y := INNER.position.y if top else INNER.end.y - OBSTACLE_DEPTH
		var box := Rect2i(x, y, w, OBSTACLE_DEPTH)
		if absi(box.get_center().x - cx) < DOOR_WIDTH + w / 2 + 12:
			continue
		var clash := false
		for other in room.obstacles:
			if other.grow(18).intersects(box):
				clash = true
		if not clash:
			room._add_obstacle(box, true)
	room._build_grids()
	for k in int(opts.get("screens", 0)):
		room._place_screen(rng)
	room.breakable.resize(room.obstacles.size())
	# v0.3 floors: `types` (opts) lists the enemy type indices a wave draws from (a type listed
	# twice is drawn twice as often); without it, every type below `enemy_types`.
	var types: Array = opts.get("types", [])
	# v0.11 squads (Mark, 15 Dec 2026: "binnen 1 seconde de kamer analyseren en een plan
	# formuleren"): a designed composition is the core of each wave, the rest drawn as before.
	var squads: Array = opts.get("squads", [])
	for size in wave_sizes:
		var wave := []
		var squad: Array = squads[rng.randi_range(0, squads.size() - 1)] if not squads.is_empty() else []
		for k in int(size):
			var t: int
			if k < squad.size() and int(squad[k]) >= 0:
				t = int(squad[k])
			else:
				t = rng.randi_range(0, maxi(enemy_types - 1, 0)) if types.is_empty() else int(types[rng.randi_range(0, types.size() - 1)])
			wave.append([t, room._spawn_point(rng)])
		room.waves.append(wave)
	return room


## Lore round 3: makes the room `sz` world units (the walls, the doors in the middle of each wall,
## the start spot and both grids follow). Only before anything stands in it: an arena does this
## when the floor is made, before it adds its own fixtures. The obstacles kept are the ones inside
## the new walls (the lore terminal moves along with its corner).
func resize(sz: Vector2i) -> void:
	screen = Rect2i(Vector2i.ZERO, sz)
	inner = Rect2i(WALL, HUD_BAND + WALL, sz.x - 2 * WALL, sz.y - HUD_BAND - 2 * WALL)
	player_start = Vector2i(sz.x / 2, PLAYER_START.y + (sz.y - SCREEN.size.y) / 2)
	shot_w = (sz.x + SHOT_CELL - 1) / SHOT_CELL
	shot_h = (sz.y + SHOT_CELL - 1) / SHOT_CELL
	nav_w = (sz.x + NAV_CELL - 1) / NAV_CELL
	nav_h = (sz.y + NAV_CELL - 1) / NAV_CELL
	var cx := sz.x / 2
	var cy := HUD_BAND + (sz.y - HUD_BAND) / 2
	doors = [
		Rect2i(cx - DOOR_WIDTH / 2, HUD_BAND, DOOR_WIDTH, WALL),
		Rect2i(sz.x - WALL, cy - DOOR_WIDTH / 2, WALL, DOOR_WIDTH),
		Rect2i(cx - DOOR_WIDTH / 2, sz.y - WALL, DOOR_WIDTH, WALL),
		Rect2i(0, cy - DOOR_WIDTH / 2, WALL, DOOR_WIDTH),
	]
	open_rect = inner
	var d := sz - SCREEN.size
	for k in obstacles.size():
		var o := obstacles[k]
		if o == GONE:
			continue
		# (right-hand things keep their distance to the right wall, lower ones to the bottom wall)
		if o.get_center().x > SCREEN.size.x / 2:
			o.position.x += d.x
		if o.get_center().y > SCREEN.size.y / 2:
			o.position.y += d.y
		obstacles[k] = o
	_flow_cache.clear()
	_build_grids()


## A template obstacle's rect, mirrored left-right around the room's centre line when asked.
static func template_rect(o: Dictionary, mirror: bool) -> Rect2i:
	var a: Array = o.get("rect", [0, 0, 0, 0])
	var r := Rect2i(int(a[0]), int(a[1]), int(a[2]), int(a[3]))
	if mirror:
		r.position.x = SCREEN.size.x - r.position.x - r.size.x
	return r


## v0.13 the inner walls of a closet or hall: every SHAPE_CELL cell of INNER outside the open part
## (the box or band and a corridor to each door) is wall; rows of wall cells are merged into
## rectangles, and equal runs of neighbouring rows into one.
func _build_shape(cx: int, cy: int) -> void:
	var open: Array[Rect2i] = []
	var horizontal := has_door(1) or has_door(3) or not (has_door(0) or has_door(2))
	if shape == "closet":
		open_rect = Rect2i(cx - CLOSET_SIZE.x / 2, cy - CLOSET_SIZE.y / 2, CLOSET_SIZE.x, CLOSET_SIZE.y)
	elif horizontal:
		open_rect = Rect2i(inner.position.x, cy - HALL_DEPTH / 2, inner.size.x, HALL_DEPTH)
	else:
		open_rect = Rect2i(cx - HALL_DEPTH / 2, inner.position.y, HALL_DEPTH, inner.size.y)
	open.append(open_rect)
	if has_door(0):
		open.append(Rect2i(cx - CORRIDOR / 2, inner.position.y, CORRIDOR, cy - inner.position.y))
	if has_door(2):
		open.append(Rect2i(cx - CORRIDOR / 2, cy, CORRIDOR, inner.end.y - cy))
	if has_door(3):
		open.append(Rect2i(inner.position.x, cy - CORRIDOR / 2, cx - inner.position.x, CORRIDOR))
	if has_door(1):
		open.append(Rect2i(cx, cy - CORRIDOR / 2, inner.end.x - cx, CORRIDOR))
	var cols := inner.size.x / SHAPE_CELL
	var rows := inner.size.y / SHAPE_CELL
	var runs := {}
	var rects: Array[Rect2i] = []
	for row in rows:
		var y := inner.position.y + row * SHAPE_CELL
		var row_runs := []
		var start := -1
		for col in cols + 1:
			var wall := false
			if col < cols:
				var c := Vector2i(inner.position.x + col * SHAPE_CELL + SHAPE_CELL / 2, y + SHAPE_CELL / 2)
				wall = true
				for o in open:
					if o.has_point(c):
						wall = false
						break
			if wall and start < 0:
				start = col
			elif not wall and start >= 0:
				row_runs.append(Vector2i(start, col))
				start = -1
		var next := {}
		for r in row_runs:
			if runs.has(r):
				var k: int = runs[r]
				rects[k].size.y += SHAPE_CELL
				next[r] = k
			else:
				next[r] = rects.size()
				rects.append(Rect2i(inner.position.x + r.x * SHAPE_CELL, y, (r.y - r.x) * SHAPE_CELL, SHAPE_CELL))
		runs = next
	wall_from = obstacles.size()
	for r in rects:
		wall_blocks.append(r)
		_add_obstacle(r, true)


## v0.13 true when `c` lies inside one of the inner walls of a shaped room.
func in_wall_block(c: Vector2) -> bool:
	for b in wall_blocks:
		if Rect2(b).has_point(c):
			return true
	return false


## v0.13 true when obstacle k is one of the inner walls of a shaped room.
func _is_wall(k: int) -> bool:
	return wall_from >= 0 and k >= wall_from and k < wall_from + wall_blocks.size()


func _add_obstacle(box: Rect2i, shots: bool) -> void:
	obstacles.append(box)
	blocks_shots.append(1 if shots else 0)
	breakable.append(0)


## Lore phase 3 (an enemy's `arena`, CoreSim._apply_arena): a solid piece added after the room was
## made (a pillar, the stage lip); the grids are rebuilt.
func add_fixture(box: Rect2i, shots: bool) -> void:
	if fixture_from < 0:
		fixture_from = obstacles.size()
	_add_obstacle(box, shots)
	_build_grids()


## A breakable screen on open floor, away from the doors, the player's start and the other
## furniture; kept only when every door can still be reached from the start (a few tries, then
## none).
func _place_screen(rng: RandomNumberGenerator) -> void:
	var orc := open_rect
	var mx := 90 if shape.is_empty() else 40
	var my_top := 70 if shape.is_empty() else 30
	var my_bot := 60 if shape.is_empty() else 30
	if orc.size.x - 2 * mx - SCREEN_SIZE.x < 0 or orc.size.y - my_top - my_bot - SCREEN_SIZE.y < 0:
		return
	for tries in 12:
		var x := rng.randi_range(orc.position.x + mx, orc.end.x - mx - SCREEN_SIZE.x)
		var y := rng.randi_range(orc.position.y + my_top, orc.end.y - my_bot - SCREEN_SIZE.y)
		var box := Rect2i(x - x % SPAWN_GRID, y - y % SPAWN_GRID, SCREEN_SIZE.x, SCREEN_SIZE.y)
		if Vector2(box.get_center()).distance_to(Vector2(player_start)) < 90.0:
			continue
		var clash := false
		for k in obstacles.size():
			# v0.13 the inner walls of a shaped room keep 24 units, not 36 (a corridor-wide gap).
			if obstacles[k].grow(24 if _is_wall(k) else 36).intersects(box):
				clash = true
		if clash:
			continue
		_add_obstacle(box, true)
		breakable[breakable.size() - 1] = 1
		_build_grids()
		if _doors_reachable():
			return
		obstacles.pop_back()
		blocks_shots.resize(obstacles.size())
		breakable.resize(obstacles.size())
		_build_grids()


## True when every door's approach can be walked to from the player's start.
func _doors_reachable() -> bool:
	var field := flow_field(Vector2(player_start))
	for d in 4:
		if door_mask & (1 << d) == 0:
			continue
		if field[_nav_cell(door_approach(d))] < 0:
			return false
	return true


## Takes an obstacle out of the room (a broken screen): it moves off the map, so indices stay.
func remove_obstacle(k: int) -> void:
	obstacles[k] = GONE
	if k < breakable.size():
		breakable[k] = 0
	_build_grids()


## The obstacle that contains `c` (shot-blocking ones), or -1.
func obstacle_at(c: Vector2) -> int:
	for k in obstacles.size():
		if blocks_shots[k] != 0 and Rect2(obstacles[k]).grow(0.5).has_point(c):
			return k
	return -1


func has_door(d: int) -> bool:
	return door_mask & (1 << d) != 0


func _spawn_point(rng: RandomNumberGenerator) -> Vector2i:
	# v0.13: in a shaped room, inside its box or band, nearer the middle allowed.
	var orc := open_rect
	var min_d := MIN_SPAWN_DISTANCE if shape.is_empty() else 110
	for tries in 30:
		var x := rng.randi_range(orc.position.x + 36, orc.end.x - 36)
		var y := rng.randi_range(orc.position.y + 36, orc.end.y - 36)
		var p := Vector2i(x - x % SPAWN_GRID, y - y % SPAWN_GRID)
		if Vector2(p).distance_to(Vector2(player_start)) < min_d:
			continue
		var blocked := false
		for o in obstacles:
			if o.grow(24).has_point(p):
				blocked = true
		if not blocked and not _nav_blocked(_nav_cell(Vector2(p))):
			return p
	return Vector2i(orc.position.x + 48, orc.position.y + 48)


## v0.3 notes: a spot for a readable note, or Vector2.INF when none was found in a few tries.
## `back_wall`: on the back wall's foot (a whiteboard, a fridge), clear of the top door, the
## furniture against the wall and the terminal, so the player can walk up to it; otherwise on
## open floor (a sticky note), where the player can stand.
func note_spot(rng: RandomNumberGenerator, back_wall: bool, taken: Array = []) -> Vector2:
	for tries in 12:
		if back_wall:
			# v0.13: a shaped room has no back wall to hang a note on.
			if not shape.is_empty():
				return Vector2.INF
			var x := rng.randi_range(inner.position.x + 40, inner.end.x - 40)
			x -= x % SPAWN_GRID
			if absi(x - screen.size.x / 2) < DOOR_WIDTH + 30:
				continue
			var clear := true
			for o in obstacles:
				if o.position.y < inner.position.y + 60 and x > o.position.x - 44 and x < o.end.x + 44:
					clear = false
			for t in taken:
				if absf((t as Vector2).x - x) < 60.0:
					clear = false
			for t in taken:
				if absf((t as Vector2).x - x) < 60.0:
					clear = false
			if clear:
				return Vector2(x, inner.position.y + 2)
		else:
			var p := Vector2(_spawn_point(rng))
			var clear := true
			for o in obstacles:
				if Rect2(o).grow(20).has_point(p):
					clear = false
			for t in taken:
				if (t as Vector2).distance_to(p) < 60.0:
					clear = false
			for t in taken:
				if (t as Vector2).distance_to(p) < 60.0:
					clear = false
			if clear and is_open(p):
				return p
	return Vector2.INF


## Pushes a circle out of the walls and obstacles. `open_doors` lets it into the door gaps.
## Returns the corrected centre, always a spot where the body fits (inside the walls, clear of
## every obstacle): a body pushed into a desk that stands against a wall leaves by a side that is
## in the room, never through the wall (the 10k fuzz of 4 Dec 2026 found enemies pinned inside
## the wall behind a desk, out of reach of every shot). Pushing out of one obstacle can push into
## a wall or another obstacle, so it repeats until nothing moves; a body that still does not fit
## (a gap narrower than it) moves to the nearest open navigation cell where it fits.
func resolve_circle(c: Vector2, r: float, open_doors: bool) -> Vector2:
	var lo := Vector2(inner.position.x + r, inner.position.y + r)
	var hi := Vector2(inner.end.x - r, inner.end.y - r)
	if open_doors:
		if absf(c.x - doors[0].get_center().x) < DOOR_WIDTH / 2.0 - r:
			if door_mask & 1:
				lo.y = screen.position.y + HUD_BAND - r * 4
			if door_mask & 4:
				hi.y = screen.end.y + r * 4
		if absf(c.y - doors[1].get_center().y) < DOOR_WIDTH / 2.0 - r:
			if door_mask & 8:
				lo.x = -r * 4
			if door_mask & 2:
				hi.x = screen.end.x + r * 4
	c = c.clamp(lo, hi)
	var origin := c
	var r2 := r * r
	for _k in RESOLVE_PASSES:
		var start := c
		var hit := false
		for o in obstacles:
			var box := Rect2(o)
			var q := Vector2(clampf(c.x, box.position.x, box.end.x), clampf(c.y, box.position.y, box.end.y))
			if q.distance_squared_to(c) < r2:
				hit = true
				c = _push_out(c, r, box, lo, hi)
		# Touching nothing (c is inside [lo, hi] at the start of every pass): the body fits. This is
		# the common case, one scan of the obstacles.
		if not hit:
			return c
		c = c.clamp(lo, hi)
		if c.distance_squared_to(start) <= RESOLVE_EPS:
			break
	# Settled where the body fits (a notch between two corners may take many passes, or end within
	# rounding of the spot): done. Settled where it does not (a gap narrower than the body, where
	# the wall and the obstacle push back and forth): the nearest spot where it fits.
	if _fits(c, r, lo, hi):
		return c
	return _nearest_open(origin, r, lo, hi)


## True when a body of radius r at c is inside [lo, hi] and clear of every obstacle (within
## FIT_SLACK).
func _fits(c: Vector2, r: float, lo: Vector2, hi: Vector2) -> bool:
	if c.x < lo.x - FIT_SLACK or c.x > hi.x + FIT_SLACK or c.y < lo.y - FIT_SLACK or c.y > hi.y + FIT_SLACK:
		return false
	var need := (r - FIT_SLACK) * (r - FIT_SLACK)
	for o in obstacles:
		var box := Rect2(o)
		var q := Vector2(clampf(c.x, box.position.x, box.end.x), clampf(c.y, box.position.y, box.end.y))
		if q.distance_squared_to(c) < need:
			return false
	return true


## Pushes a circle out of one box. A centre inside the box leaves by the nearest side whose exit
## lies within [lo, hi] (the walls); only when no side does, by the nearest side. A push off a
## corner that would cross a wall slides along that wall instead (the spot touching both the wall
## and the corner), so a body walking along a wall into a desk settles in one pass.
static func _push_out(c: Vector2, r: float, box: Rect2, lo: Vector2, hi: Vector2) -> Vector2:
	var q := Vector2(clampf(c.x, box.position.x, box.end.x), clampf(c.y, box.position.y, box.end.y))
	var d := c - q
	var dist2 := d.length_squared()
	if dist2 >= r * r:
		return c
	if dist2 > 0.0001:
		var n := q + d / sqrt(dist2) * r
		var m := n.clamp(lo, hi)
		var cx := m.x != n.x
		var cy := m.y != n.y
		if cx != cy:
			# One wall crossed: keep the body on that wall, at distance r from the corner.
			var axis := 0 if cx else 1
			var other := 1 - axis
			var delta: float = m[axis] - q[axis]
			var rem := r * r - delta * delta
			if rem > 0.0 and d[other] != 0.0:
				m[other] = clampf(q[other] + signf(d[other]) * sqrt(rem), lo[other], hi[other])
		return m if (cx or cy) else n
	# Centre inside the box: leave by the nearest side that keeps the body inside the walls.
	var exits: Array[Vector2] = [
		Vector2(box.position.x - r, c.y), Vector2(box.end.x + r, c.y),
		Vector2(c.x, box.position.y - r), Vector2(c.x, box.end.y + r),
	]
	var gaps := [c.x - box.position.x, box.end.x - c.x, c.y - box.position.y, box.end.y - c.y]
	var best := -1
	var best_any := 0
	for k in 4:
		if gaps[k] < gaps[best_any]:
			best_any = k
		var e := exits[k]
		if e.x >= lo.x and e.x <= hi.x and e.y >= lo.y and e.y <= hi.y and (best < 0 or gaps[k] < gaps[best]):
			best = k
	return exits[best if best >= 0 else best_any]


## The nearest spot to `c` where the body fits, searched over the open navigation cells (no
## obstacle or wall within NAV_CLEAR) ring by ring, nearest first, ties by cell index
## (deterministic). Each candidate is pushed clear once more and kept only when the body fits
## there (it matters for a body larger than NAV_CLEAR). `c` when no cell fits.
func _nearest_open(c: Vector2, r: float, lo: Vector2, hi: Vector2) -> Vector2:
	if _nav_block.size() != nav_w * nav_h:
		return c
	var start := _nav_cell(c)
	var sx := start % nav_w
	var sy := start / nav_w
	for ring in maxi(nav_w, nav_h):
		var cells: Array = []
		for y in range(sy - ring, sy + ring + 1):
			for x in range(sx - ring, sx + ring + 1):
				if maxi(absi(x - sx), absi(y - sy)) != ring or x < 0 or y < 0 or x >= nav_w or y >= nav_h:
					continue
				var cell := y * nav_w + x
				if _nav_block[cell] == 0:
					cells.append([_nav_centre(cell).distance_squared_to(c), cell])
		cells.sort_custom(func(a, b): return a[0] < b[0] or (a[0] == b[0] and a[1] < b[1]))
		for entry in cells:
			var p := _nav_centre(entry[1]).clamp(lo, hi)
			for o in obstacles:
				p = _push_out(p, r, Rect2(o), lo, hi)
			p = p.clamp(lo, hi)
			if _fits(p, r, lo, hi):
				return p
	return c


## True when the point is inside the walls and not inside any obstacle (one that blocks shots or
## not): where a body's centre may be. A centre outside this cannot be reached by projectiles.
func is_open(c: Vector2) -> bool:
	if not Rect2(inner).has_point(c):
		return false
	for o in obstacles:
		var box := Rect2(o)
		if c.x > box.position.x and c.x < box.end.x and c.y > box.position.y and c.y < box.end.y:
			return false
	return true


## For projectiles: the wall normal when the point is inside a wall or obstacle, else Vector2.ZERO.
func wall_normal(c: Vector2) -> Vector2:
	if c.x < inner.position.x:
		return Vector2.RIGHT
	if c.x > inner.end.x:
		return Vector2.LEFT
	if c.y < inner.position.y:
		return Vector2.DOWN
	if c.y > inner.end.y:
		return Vector2.UP
	for k in obstacles.size():
		var o := obstacles[k]
		if blocks_shots[k] != 0 and o.has_point(Vector2i(c)):
			var box := Rect2(o)
			var left := c.x - box.position.x
			var right := box.end.x - c.x
			var up := c.y - box.position.y
			var down := box.end.y - c.y
			var m := minf(minf(left, right), minf(up, down))
			if m == left:
				return Vector2.LEFT
			if m == right:
				return Vector2.RIGHT
			if m == up:
				return Vector2.UP
			return Vector2.DOWN
	return Vector2.ZERO


## True when a wall or a shot-blocking obstacle may be at `c` (its shot-grid cell is marked, or
## it is off the grid). False means: certainly free, no wall test needed.
func near_solid(c: Vector2) -> bool:
	var x := int(floor(c.x / SHOT_CELL))
	var y := int(floor(c.y / SHOT_CELL))
	if x < 0 or y < 0 or x >= shot_w or y >= shot_h:
		return true
	return _shot_grid[y * shot_w + x] != 0


func _build_grids() -> void:
	_shot_grid.resize(shot_w * shot_h)
	var inner := Rect2(inner)
	for y in shot_h:
		for x in shot_w:
			var cell := Rect2(x * SHOT_CELL, y * SHOT_CELL, SHOT_CELL, SHOT_CELL).grow(1.0)
			var mark := not inner.encloses(cell)
			for k in obstacles.size():
				if blocks_shots[k] != 0 and Rect2(obstacles[k]).intersects(cell):
					mark = true
			_shot_grid[y * shot_w + x] = 1 if mark else 0
	_nav_block.resize(nav_w * nav_h)
	var walk := inner.grow(-NAV_CLEAR)
	for y in nav_h:
		for x in nav_w:
			var c := Vector2((x + 0.5) * NAV_CELL, (y + 0.5) * NAV_CELL)
			var b := not walk.has_point(c)
			for o in obstacles:
				if Rect2(o).grow(NAV_CLEAR).has_point(c):
					b = true
			_nav_block[y * nav_w + x] = 1 if b else 0
	_flow_cache.clear()


func _nav_cell(c: Vector2) -> int:
	var x := clampi(int(floor(c.x / NAV_CELL)), 0, nav_w - 1)
	var y := clampi(int(floor(c.y / NAV_CELL)), 0, nav_h - 1)
	return y * nav_w + x


func _nav_blocked(cell: int) -> bool:
	return _nav_block[cell] != 0


func _nav_centre(cell: int) -> Vector2:
	return Vector2((cell % nav_w + 0.5) * NAV_CELL, (cell / nav_w + 0.5) * NAV_CELL)


## Steps on the navigation grid from every free cell to `target`'s cell (breadth first, 8 ways,
## no corner cutting); -1 where unreachable. Cached per target cell (a pure function of the room).
func flow_field(target: Vector2) -> PackedInt32Array:
	var t := _nav_cell(target)
	if _flow_cache.has(t):
		return _flow_cache[t]
	var dist := PackedInt32Array()
	dist.resize(nav_w * nav_h)
	dist.fill(-1)
	var queue := PackedInt32Array([t])
	dist[t] = 0
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		var cx := c % nav_w
		var cy := c / nav_w
		for dy in [-1, 0, 1]:
			for dx in [-1, 0, 1]:
				if dx == 0 and dy == 0:
					continue
				var nx: int = cx + dx
				var ny: int = cy + dy
				if nx < 0 or ny < 0 or nx >= nav_w or ny >= nav_h:
					continue
				var n := ny * nav_w + nx
				if dist[n] >= 0 or _nav_block[n] != 0:
					continue
				if dx != 0 and dy != 0 and (_nav_block[cy * nav_w + nx] != 0 or _nav_block[ny * nav_w + cx] != 0):
					continue
				dist[n] = dist[c] + 1
				queue.append(n)
	if _flow_cache.size() >= NAV_CACHE:
		_flow_cache.clear()
	_flow_cache[t] = dist
	return dist


## The direction to walk from `from` towards `target` around the obstacles: straight when the way
## is clear for a body of radius `r`, else towards the neighbouring cell that is closest to the
## target on the navigation grid. Vector2.ZERO when `from` is at the target.
func steer(from: Vector2, target: Vector2, r: float) -> Vector2:
	var d := target - from
	if d.length_squared() < 0.0001:
		return Vector2.ZERO
	if line_clear(from, target, r):
		return d.normalized()
	var field := flow_field(target)
	var c := _nav_cell(from)
	var cx := c % nav_w
	var cy := c / nav_w
	var best := -1
	var best_d := 1 << 30
	for dy in [-1, 0, 1]:
		for dx in [-1, 0, 1]:
			var nx: int = cx + dx
			var ny: int = cy + dy
			if nx < 0 or ny < 0 or nx >= nav_w or ny >= nav_h:
				continue
			var n := ny * nav_w + nx
			# No corner cutting, as in the flow field itself.
			if dx != 0 and dy != 0 and (_nav_block[cy * nav_w + nx] != 0 or _nav_block[ny * nav_w + cx] != 0):
				continue
			var v := field[n]
			if v >= 0 and v < best_d:
				best_d = v
				best = n
	if best < 0:
		return d.normalized()
	if best == c:
		# In the target's cell or a local minimum: head for the target.
		return d.normalized()
	var to := _nav_centre(best) - from
	return to.normalized() if to.length_squared() > 0.0001 else d.normalized()


## True when a body of radius `r` can move in a straight line from `a` to `b` without touching an
## obstacle (walls are ignored: both points are inside the room).
func line_clear(a: Vector2, b: Vector2, r: float) -> bool:
	for o in obstacles:
		if _segment_hits_rect(a, b, Rect2(o).grow(r)):
			return false
	return true


static func _segment_hits_rect(a: Vector2, b: Vector2, box: Rect2) -> bool:
	# Slab test on the segment a + t (b - a), t in [0, 1].
	var t0 := 0.0
	var t1 := 1.0
	var d := b - a
	for axis in 2:
		var p := a[axis]
		var v := d[axis]
		var lo := box.position[axis]
		var hi := box.end[axis]
		if absf(v) < 0.000001:
			if p < lo or p > hi:
				return false
			continue
		var ta := (lo - p) / v
		var tb := (hi - p) / v
		if ta > tb:
			var tmp := ta
			ta = tb
			tb = tmp
		t0 = maxf(t0, ta)
		t1 = minf(t1, tb)
		if t0 > t1:
			return false
	return true


## Moves a point that sits in a wall or obstacle back to the nearest free spot (bouncing shots).
func push_point_out(c: Vector2) -> Vector2:
	c.x = clampf(c.x, inner.position.x + 1.0, inner.end.x - 1.0)
	c.y = clampf(c.y, inner.position.y + 1.0, inner.end.y - 1.0)
	for k in obstacles.size():
		var o := obstacles[k]
		if blocks_shots[k] != 0 and o.has_point(Vector2i(c)):
			var n := wall_normal(c)
			var box := Rect2(o)
			if n == Vector2.LEFT:
				c.x = box.position.x - 1.0
			elif n == Vector2.RIGHT:
				c.x = box.end.x + 1.0
			elif n == Vector2.UP:
				c.y = box.position.y - 1.0
			else:
				c.y = box.end.y + 1.0
	return c


## The point in front of door d, inside the room, from where walking straight out is clear.
func door_approach(d: int) -> Vector2:
	var c := Vector2(doors[d].get_center())
	var inward: Vector2 = [Vector2.DOWN, Vector2.LEFT, Vector2.UP, Vector2.RIGHT][d]
	var margin := float(WALL + OBSTACLE_DEPTH + 12)
	return c + inward * margin


## Which open door a centre has walked through (0-3), or -1.
func exited_door(c: Vector2) -> int:
	if c.y < inner.position.y - 9 and has_door(0):
		return 0
	if c.x > inner.end.x + 9 and has_door(1):
		return 1
	if c.y > inner.end.y + 9 and has_door(2):
		return 2
	if c.x < inner.position.x - 9 and has_door(3):
		return 3
	return -1


func digest(ctx: HashingContext) -> void:
	var s := "%d|%d|%d|" % [index, template, 1 if mirrored else 0]
	for k in obstacles.size():
		var o := obstacles[k]
		s += "%d,%d,%d,%d,%d;" % [o.position.x, o.position.y, o.size.x, o.size.y, blocks_shots[k]]
	for wave in waves:
		s += "|"
		for e in wave:
			s += "%d@%d,%d;" % [e[0], e[1].x, e[1].y]
	ctx.update(s.to_utf8_buffer())
