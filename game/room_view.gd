extends Node2D
## Draws the room on the 960x540 grid: HUD band, carpet tiles, walls, doors (locked until the
## room is clear), desks and the fluorescent light pools. Colours come from the theme palette.

var sim: CoreSim
var pal := {}
var _doors_open := false
var _room_index := -1


func refresh_if_needed() -> void:
	if sim.room_index != _room_index or sim.doors_open != _doors_open:
		_room_index = sim.room_index
		_doors_open = sim.doors_open
		queue_redraw()


func _c(token: String) -> Color:
	return pal.get(token, Color.MAGENTA)


func _draw() -> void:
	if sim == null:
		return
	var room := sim.room
	var inner := Rect2(RoomLayout.INNER)
	var sw := float(RoomLayout.SCREEN.size.x)
	var sh := float(RoomLayout.SCREEN.size.y)
	draw_rect(Rect2(0, 0, sw, sh), _c("night"))
	# Carpet tiles, 24x24 checker.
	for ty in range(int(inner.position.y), int(inner.end.y), 24):
		for tx in range(int(inner.position.x), int(inner.end.x), 24):
			var dark := ((tx / 24) + (ty / 24)) % 2 == 0
			draw_rect(Rect2(tx, ty, 24, 24), _c("slate") if dark else _c("carpet").darkened(0.18))
	# Fluorescent pools: ordered-dither dots, light from above.
	for pool in [Vector2(300, 180), Vector2(660, 180), Vector2(300, 405), Vector2(660, 405)]:
		for y in range(-54, 55, 2):
			for x in range(-90, 91, 2):
				var d := Vector2(x / 90.0, y / 54.0).length()
				if d < 1.0 and ((x / 2 + y / 2) % 2 == 0 or d < 0.55):
					var c := _c("fluorescent")
					c.a = 0.07 if d < 0.55 else 0.05
					draw_rect(Rect2(pool.x + x, pool.y + y, 2, 2), c)
	# Walls.
	var band := float(RoomLayout.HUD_BAND)
	var wall := float(RoomLayout.WALL)
	draw_rect(Rect2(0, band, sw, wall), _c("wall"))
	draw_rect(Rect2(0, sh - wall, sw, wall), _c("wall").darkened(0.15))
	draw_rect(Rect2(0, band, wall, sh - band), _c("wall").darkened(0.08))
	draw_rect(Rect2(sw - wall, band, wall, sh - band), _c("wall").darkened(0.08))
	draw_rect(Rect2(0, band + wall - 4, sw, 4), _c("carpet"))
	draw_rect(inner.grow(1), _c("ink"), false, 1.0)
	# Doors.
	for k in room.doors.size():
		var d := Rect2(room.doors[k])
		if sim.doors_open:
			draw_rect(d, _c("ink"))
			var sill := d.grow(-2)
			draw_rect(sill, _c("night"))
		else:
			draw_rect(d, _c("slate"))
			draw_rect(d, _c("ink"), false, 1.0)
			var lock := Rect2(d.get_center() - Vector2(3, 3), Vector2(6, 6))
			draw_rect(lock, _c("alert"))
	# Desks with a boxy monitor.
	for o in room.obstacles:
		var r := Rect2(o)
		draw_rect(r, _c("desk"))
		draw_rect(Rect2(r.position.x, r.end.y - 4, r.size.x, 4), _c("desk").darkened(0.3))
		draw_rect(r, _c("ink"), false, 1.0)
		var mon := Rect2(r.position.x + 9, r.position.y + 4, 18, 12)
		draw_rect(mon, _c("night"))
		draw_rect(mon.grow(-2), _c("possessed").darkened(0.55))
		draw_rect(mon, _c("ink"), false, 1.0)
