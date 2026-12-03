class_name RoomLayout
extends RefCounted
## One closed room of 960x540 world units (style guide §10; the game draws 2 units per game
## pixel): a top HUD band, walls on four sides with a door in the middle of each, a few obstacles
## along the walls, and the enemy waves.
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

var index := 0
## Desks: solid for movement and projectiles.
var obstacles: Array[Rect2i] = []
## Doors: 0 top, 1 right, 2 bottom, 3 left; each the gap in the wall.
var doors: Array[Rect2i] = []
## waves[w] = Array of [enemy_type_index: int, position: Vector2i].
var waves: Array = []


## `enemy_types`: how many enemy types the caller has; `wave_sizes`: enemies per wave.
static func generate(rng: RandomNumberGenerator, room_index: int, enemy_types: int, wave_sizes: Array) -> RoomLayout:
	var room := RoomLayout.new()
	room.index = room_index
	var cx := SCREEN.size.x / 2
	var cy := HUD_BAND + (SCREEN.size.y - HUD_BAND) / 2
	room.doors = [
		Rect2i(cx - DOOR_WIDTH / 2, HUD_BAND, DOOR_WIDTH, WALL),
		Rect2i(SCREEN.size.x - WALL, cy - DOOR_WIDTH / 2, WALL, DOOR_WIDTH),
		Rect2i(cx - DOOR_WIDTH / 2, SCREEN.size.y - WALL, DOOR_WIDTH, WALL),
		Rect2i(0, cy - DOOR_WIDTH / 2, WALL, DOOR_WIDTH),
	]
	# Desks against the top or bottom wall, clear of the doors and of each other.
	var obstacle_count := rng.randi_range(2, 4)
	var tries := 0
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
			room.obstacles.append(box)
	for size in wave_sizes:
		var wave := []
		for k in int(size):
			var t := rng.randi_range(0, maxi(enemy_types - 1, 0))
			wave.append([t, room._spawn_point(rng)])
		room.waves.append(wave)
	return room


func _spawn_point(rng: RandomNumberGenerator) -> Vector2i:
	for tries in 30:
		var x := rng.randi_range(INNER.position.x + 36, INNER.end.x - 36)
		var y := rng.randi_range(INNER.position.y + 36, INNER.end.y - 36)
		var p := Vector2i(x - x % SPAWN_GRID, y - y % SPAWN_GRID)
		if Vector2(p).distance_to(Vector2(PLAYER_START)) < MIN_SPAWN_DISTANCE:
			continue
		var blocked := false
		for o in obstacles:
			if o.grow(24).has_point(p):
				blocked = true
		if not blocked:
			return p
	return Vector2i(INNER.position.x + 48, INNER.position.y + 48)


## Pushes a circle out of the walls and obstacles. `open_doors` lets it into the door gaps.
## Returns the corrected centre.
func resolve_circle(c: Vector2, r: float, open_doors: bool) -> Vector2:
	var minx := INNER.position.x + r
	var maxx := INNER.end.x - r
	var miny := INNER.position.y + r
	var maxy := INNER.end.y - r
	if open_doors:
		if absf(c.x - doors[0].get_center().x) < DOOR_WIDTH / 2.0 - r:
			miny = SCREEN.position.y + HUD_BAND - r * 4
			maxy = SCREEN.end.y + r * 4
		if absf(c.y - doors[1].get_center().y) < DOOR_WIDTH / 2.0 - r:
			minx = -r * 4
			maxx = SCREEN.end.x + r * 4
	c.x = clampf(c.x, minx, maxx)
	c.y = clampf(c.y, miny, maxy)
	for o in obstacles:
		c = _push_out(c, r, Rect2(o))
	return c


static func _push_out(c: Vector2, r: float, box: Rect2) -> Vector2:
	var q := Vector2(clampf(c.x, box.position.x, box.end.x), clampf(c.y, box.position.y, box.end.y))
	var d := c - q
	var dist2 := d.length_squared()
	if dist2 >= r * r:
		return c
	if dist2 > 0.0001:
		var dist := sqrt(dist2)
		return q + d / dist * r
	# Centre inside the box: leave by the nearest side.
	var left := c.x - box.position.x
	var right := box.end.x - c.x
	var up := c.y - box.position.y
	var down := box.end.y - c.y
	var m := minf(minf(left, right), minf(up, down))
	if m == left:
		return Vector2(box.position.x - r, c.y)
	if m == right:
		return Vector2(box.end.x + r, c.y)
	if m == up:
		return Vector2(c.x, box.position.y - r)
	return Vector2(c.x, box.end.y + r)


## For projectiles: the wall normal when the point is inside a wall or obstacle, else Vector2.ZERO.
func wall_normal(c: Vector2) -> Vector2:
	if c.x < INNER.position.x:
		return Vector2.RIGHT
	if c.x > INNER.end.x:
		return Vector2.LEFT
	if c.y < INNER.position.y:
		return Vector2.DOWN
	if c.y > INNER.end.y:
		return Vector2.UP
	for o in obstacles:
		if o.has_point(Vector2i(c)):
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


## The largest rectangle inside the walls that no obstacle overlaps (obstacles sit along the top and
## bottom walls): a point inside it needs no wall test.
func free_rect() -> Rect2:
	var top := float(INNER.position.y)
	var bottom := float(INNER.end.y)
	var mid := INNER.get_center().y
	for o in obstacles:
		if o.get_center().y < mid:
			top = maxf(top, o.end.y)
		else:
			bottom = minf(bottom, o.position.y)
	return Rect2(INNER.position.x, top, INNER.size.x, bottom - top)


## Moves a point that sits in a wall or obstacle back to the nearest free spot (bouncing shots).
func push_point_out(c: Vector2) -> Vector2:
	c.x = clampf(c.x, INNER.position.x + 1.0, INNER.end.x - 1.0)
	c.y = clampf(c.y, INNER.position.y + 1.0, INNER.end.y - 1.0)
	for o in obstacles:
		if o.has_point(Vector2i(c)):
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
	if c.y < INNER.position.y - 9:
		return 0
	if c.x > INNER.end.x + 9:
		return 1
	if c.y > INNER.end.y + 9:
		return 2
	if c.x < INNER.position.x - 9:
		return 3
	return -1


func digest(ctx: HashingContext) -> void:
	var s := "%d|" % index
	for o in obstacles:
		s += "%d,%d,%d,%d;" % [o.position.x, o.position.y, o.size.x, o.size.y]
	for wave in waves:
		s += "|"
		for e in wave:
			s += "%d@%d,%d;" % [e[0], e[1].x, e[1].y]
	ctx.update(s.to_utf8_buffer())
