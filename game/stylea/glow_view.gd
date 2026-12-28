class_name StyleGlow
extends Node2D
## Style A's room light (docs/reference/style-a.md §4: "rooms are dark and cool, things that
## matter glow"): what gives light in the frame gives light here. An open door throws its violet
## beam across the floor, a live computer and the lore terminal a cool pool in front of them.
## Laid over the room and under the figures (a figure does not take the room's light), added in
## flat steps; the palette pass turns each step's edge into the ordered dither of §4.
## View only: it reads the room, draws no random thing and changes nothing.

const BEAM := Color("#6B3FD8")
const SCREEN := Color("#2DE2C4")
const TERMINAL := Color("#4DA3FF")
## Alpha of one step; a glow is STEPS steps laid over each other, each smaller.
const STEP := 0.1
const STEPS := 3

## The game scene (main.gd): its `sim` is read every frame.
var host: Node


func _ready() -> void:
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	material = add


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var sim: CoreSim = host.sim if host != null else null
	if sim == null or sim.room == null:
		return
	var room := sim.room
	# The way on: the back door's beam falls into the room, wider the further it gets.
	if sim.doors_open and room.doors.size() > 0 and room.door_mask & 1:
		var d := Rect2(room.doors[0])
		var top := Vector2(d.get_center().x, d.end.y)
		for k in STEPS:
			var reach := 150.0 - k * 36.0
			var half0 := d.size.x * 0.5 - 2.0 - k * 4.0
			var half1 := half0 + reach * 0.42
			draw_colored_polygon(PackedVector2Array([
				GameView.to_screen(top + Vector2(-half0, 0)), GameView.to_screen(top + Vector2(half0, 0)),
				GameView.to_screen(top + Vector2(half1, reach)), GameView.to_screen(top + Vector2(-half1, reach))]), Color(BEAM, STEP))
	# A computer that still stands lights the floor in front of it; the lore terminal too.
	for k in mini(room.breakable.size(), room.obstacles.size()):
		if room.breakable[k] != 0 and room.obstacles[k] != RoomLayout.GONE:
			_pool(Rect2(room.obstacles[k]), SCREEN)
	if room.terminal >= 0 and room.terminal < room.obstacles.size():
		_pool(Rect2(room.obstacles[room.terminal]), TERMINAL)


## A pool on the floor at the foot of obstacle `o` (world units), in flat steps.
func _pool(o: Rect2, colour: Color) -> void:
	var c := GameView.to_screen(Vector2(o.get_center().x, o.end.y + 6.0))
	for k in STEPS:
		var rx := (o.size.x * 0.5 + 26.0 - k * 10.0) * GameView.SCALE
		var ry := (20.0 - k * 5.0) * GameView.SCALE
		var pts := PackedVector2Array()
		for i in 20:
			var a := TAU * i / 20.0
			pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
		draw_colored_polygon(pts, Color(colour, STEP))
