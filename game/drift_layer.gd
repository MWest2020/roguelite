extends Node2D
## v0.4 low gravity (Mark's playtest of 5 Dec 2026: "telkens een stap dichterbij actual space
## (thinking floating office equipment)"): on floors whose band has `drift` (floors.json, 0-1),
## loose office equipment floats slowly through the room: a chair, a monitor, papers, a mug ...
## (theme.json `drift`, sprites by agy, art/space/). Drawn over the room and under the shots and
## characters, so it never hides a gameplay signal. Visual only: the positions and drift come from
## the visual stream when a room is entered, the bob from the tick.

var sim: CoreSim
var pack: ThemePack
## The band's drift strength (0: none).
var drift := 0.0

var _room_index := -1
var _items: Array = []


## A new run: the next refresh spawns the room's objects again.
func reset() -> void:
	_room_index = -1
	_items.clear()


## `stepped`: the simulation stepped this frame (a menu or the first screen holds the drift).
func refresh(stepped := true) -> void:
	if sim == null:
		return
	if sim.room_index != _room_index:
		_room_index = sim.room_index
		_spawn()
	if _items.is_empty() or not stepped:
		return
	var room := Rect2(16, 60, 448, 196)
	for it in _items:
		var p: Vector2 = it[1] + it[2] * CoreSim.DT
		# Wrap around the room, so the drift never empties it.
		if p.x < room.position.x - 12:
			p.x = room.end.x + 10
		elif p.x > room.end.x + 12:
			p.x = room.position.x - 10
		if p.y < room.position.y:
			p.y = room.end.y
		elif p.y > room.end.y:
			p.y = room.position.y
		it[1] = p
	queue_redraw()


func _spawn() -> void:
	_items.clear()
	if drift <= 0.0 or pack == null:
		queue_redraw()
		return
	var rels: Array = pack.meta.get("drift", [])
	if rels.is_empty():
		return
	var rng := sim.rng.visual
	var n := int(round(3.0 + 6.0 * drift))
	for k in n:
		var tex := pack.texture(str(rels[rng.randi_range(0, rels.size() - 1)]))
		if tex == null:
			continue
		var at := Vector2(rng.randf_range(24.0, 456.0), rng.randf_range(64.0, 250.0))
		var vel := Vector2(rng.randf_range(-7.0, 7.0), rng.randf_range(-3.0, 3.0)) * (0.5 + drift)
		_items.append([tex, at, vel, rng.randf_range(0.0, TAU), rng.randi_range(0, 1) == 1])
	queue_redraw()


func _draw() -> void:
	for it in _items:
		var tex: Texture2D = it[0]
		var bob := roundf(sin(sim.tick * 0.035 + float(it[3])) * 2.0)
		var at: Vector2 = (it[1] as Vector2) + Vector2(0, bob)
		var size := tex.get_size()
		# A faint shadow on the floor far below, then the object; mirrored for variety.
		draw_rect(Rect2((at + Vector2(-size.x * 0.3, size.y * 0.5 + 6 - bob)).floor(), Vector2(size.x * 0.6, 2).floor()), Color(0.03, 0.03, 0.08, 0.35))
		var top_left := at.floor() - (size / 2.0).floor()
		var r := Rect2(top_left + Vector2(size.x, 0), Vector2(-size.x, size.y)) if it[4] else Rect2(top_left, size)
		draw_texture_rect(tex, r, false, Color(1, 1, 1, 0.92))
