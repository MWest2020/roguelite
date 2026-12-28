class_name SliceTouch
extends Control
## Touch controls of the style slices (game/slice/style_slice.gd): two floating sticks, as in the
## game (game/touch_controls.gd): the left half of the screen walks, the right half strikes in
## eight directions while held. Shown after the first touch; hidden again on a key or a click.

const DEAD := 0.3

var slice: StyleSlice
var move := Vector2.ZERO
var aim := Vector2.ZERO
var active := false
var _finger := {"move": -1, "aim": -1}
var _from := {"move": Vector2.ZERO, "aim": Vector2.ZERO}
var _at := {"move": Vector2.ZERO, "aim": Vector2.ZERO}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	active = DisplayServer.is_touchscreen_available()


func _radius() -> float:
	return 52.0 * slice.unit


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		active = true
		# A touch arrives in window pixels; the sticks are drawn on the look's own screen.
		var p: Vector2 = get_viewport().get_screen_transform().affine_inverse() * event.position if not slice.pixel else event.position
		var side := "move" if p.x < size.x * 0.5 else "aim"
		if event.pressed and _finger[side] < 0:
			_finger[side] = event.index
			_from[side] = p
			_at[side] = p
		elif not event.pressed:
			for s in _finger:
				if _finger[s] == event.index:
					_finger[s] = -1
		_update()
	elif event is InputEventScreenDrag:
		var p: Vector2 = get_viewport().get_screen_transform().affine_inverse() * event.position if not slice.pixel else event.position
		for s in _finger:
			if _finger[s] == event.index:
				_at[s] = p
		_update()
	elif event is InputEventKey or (event is InputEventMouseButton and event.device != InputEvent.DEVICE_ID_EMULATION):
		if active:
			active = false
			_finger = {"move": -1, "aim": -1}
			_update()


func _update() -> void:
	var r := _radius()
	for s in _finger:
		var v := Vector2.ZERO
		if _finger[s] >= 0:
			v = ((_at[s] - _from[s]) / r).limit_length(1.0)
			if v.length() < DEAD:
				v = Vector2.ZERO
		if s == "move":
			move = v
		else:
			aim = v
	queue_redraw()


func _draw() -> void:
	if not active:
		return
	var r := _radius()
	var rest := {"move": Vector2(size.x * 0.14, size.y * 0.74), "aim": Vector2(size.x * 0.86, size.y * 0.74)}
	for s in _finger:
		var held: bool = _finger[s] >= 0
		var c: Vector2 = _from[s] if held else rest[s]
		var knob: Vector2 = c + ((_at[s] - _from[s]).limit_length(r) if held else Vector2.ZERO)
		var col := Color("#FFD27A") if s == "aim" else Color("#A8F0FF")
		draw_arc(c, r, 0.0, TAU, 40, Color(col, 0.55 if held else 0.3), 1.0 if slice.pixel else 2.5, not slice.pixel)
		draw_circle(knob, r * 0.38, Color(col, 0.5 if held else 0.22))
