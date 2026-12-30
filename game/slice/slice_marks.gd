class_name SliceMarks
extends Node2D
## What lies on the floor of a style slice (game/slice/style_slice.gd), under the figures: their
## shadows, and the marks at the doors once the room is clear.

var slice: StyleSlice
var _shadow: Texture2D


func _ready() -> void:
	var n := 64
	var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n:
		for x in n:
			var d := Vector2(x + 0.5 - n * 0.5, y + 0.5 - n * 0.5).length() / (n * 0.5)
			var v := clampf(1.0 - d, 0.0, 1.0)
			# A hard-edged shadow on the pixel grid, a soft one on the painted floor.
			img.set_pixel(x, y, Color(0.03, 0.03, 0.08, (0.6 if d < 1.0 else 0.0) if slice.pixel else smoothstep(0.0, 0.6, v) * 0.8))
	_shadow = ImageTexture.create_from_image(img)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if slice.pixel else CanvasItem.TEXTURE_FILTER_LINEAR


func _draw() -> void:
	if slice.sim == null:
		return
	var u := slice.unit
	if slice._hero != null:
		_blob(slice._hero.position, Vector2(17, 6.5) * u * slice._hero.modulate.a)
	for id in slice._actors:
		_blob(slice._actors[id].position, Vector2(18, 7) * u)
	if not slice.sim.doors_open:
		return
	# The way on: a chevron at every door that leads somewhere, breathing.
	var room := slice.sim.room
	var beat := 0.5 + 0.5 * sin(slice.ticks * 0.1)
	var c := Color(Color("#9BE564"), 0.55 + 0.45 * beat)
	var out: Array[Vector2] = [Vector2(0, -1), Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0)]
	for d in room.doors.size():
		if room.has_door(d):
			_chevron(slice.px(Vector2(room.doors[d].get_center()) - out[d] * 34.0), slice.to_screen(out[d]).normalized(), beat, c)
	if slice.look.has("exit"):
		var e: Array = slice.look["exit"]
		_chevron(slice.px(Vector2(e[0], e[1]) + Vector2(0, 30)), slice.to_screen(Vector2(0, -1)).normalized(), beat, c)


func _chevron(at: Vector2, out: Vector2, beat: float, c: Color) -> void:
	var u := slice.unit
	at += out * (3.0 * beat * u)
	var side := Vector2(-out.y, out.x)
	var s := 9.0 * u
	for k in 2:
		var tip := at + out * (k * 7.0 * u)
		var pts := PackedVector2Array([tip - out * s * 0.6 + side * s, tip + out * s * 0.4, tip - out * s * 0.6 - side * s])
		draw_polyline(pts, c, 1.0 if slice.pixel else 3.0, not slice.pixel)


func _blob(at: Vector2, half: Vector2) -> void:
	if slice.pixel:
		at = at.round()
		half = half.round()
	draw_texture_rect(_shadow, Rect2(at - half, half * 2.0), false)
