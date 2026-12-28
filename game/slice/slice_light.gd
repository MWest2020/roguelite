class_name SliceLight
extends Node2D
## The light of a style slice (game/slice/style_slice.gd): a small picture of how bright each
## spot of the room is (a dim ambient colour, plus a round light per lamp, the door, the hero,
## every screen and every shot), multiplied over the room and the figures.
##
## Why not PointLight2D: the engine pays for every light on every lit pixel. Four of them brought
## the software-rendered Web build from 12 to 2 frames a second at 1280x720, and a room with a
## light per shot was out of the question. This costs one small off-screen picture and one
## multiply over the screen, whatever the number of lights, so the shots light the floor too.
##
## Style B: the light picture is a quarter of the screen each way and smooth. Style A: it is the
## pixel grid itself and its brightness falls off in `bands` hard steps.

const SHADER := "shader_type canvas_item;
render_mode blend_mul, unshaded;
uniform float bands = 4.0;
uniform float ambient = 0.0;
void fragment() {
	vec3 l = texture(TEXTURE, UV).rgb;
	// The steps divide what a light adds above the ambient (the room itself stays as dim as set).
	float m = max(max(l.r, l.g), max(l.b, 0.001));
	float span = max(1.0 - ambient, 0.001);
	float t = clamp((m - ambient) / span, 0.0, 1.0);
	float q = ambient + (t > 0.004 ? ceil(t * bands) / bands : 0.0) * span;
	COLOR = vec4(l * (q / m), 1.0);
}"

var slice: StyleSlice
var _view: SubViewport
var _root: Node2D
var _moving: Node2D
var _tex: Texture2D
var _add: CanvasItemMaterial


## (The light picture is drawn again every frame: a few sprites on a small target.)
func setup(size: Vector2, ambient: Color, bands: int, tex: Texture2D) -> void:
	_tex = tex
	var k := 1.0 if slice.pixel else 0.25
	_view = SubViewport.new()
	_view.size = Vector2i(maxi(1, roundi(size.x * k)), maxi(1, roundi(size.y * k)))
	_view.disable_3d = true
	_view.transparent_bg = false
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR
	add_child(_view)
	var back := ColorRect.new()
	back.color = ambient
	back.size = Vector2(_view.size)
	_view.add_child(back)
	_root = Node2D.new()
	_root.scale = Vector2(_view.size) / size
	_view.add_child(_root)
	_add = CanvasItemMaterial.new()
	_add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_moving = Node2D.new()
	_moving.material = _add
	_moving.draw.connect(_draw_moving)
	_root.add_child(_moving)
	var over := Sprite2D.new()
	over.texture = _view.get_texture()
	over.centered = false
	over.scale = size / Vector2(_view.size)
	over.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if slice.pixel else CanvasItem.TEXTURE_FILTER_LINEAR
	if bands > 0:
		var sh := Shader.new()
		sh.code = SHADER
		var m := ShaderMaterial.new()
		m.shader = sh
		m.set_shader_parameter("bands", float(bands))
		m.set_shader_parameter("ambient", maxf(ambient.r, maxf(ambient.g, ambient.b)))
		over.material = m
	else:
		# Smooth light needs no shader of its own: a plain multiply.
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
		m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
		over.material = m
	add_child(over)


## A light that stays (a lamp, the door, a screen) or is moved by its owner (the hero's):
## screen pixels, the look's own.
func add(at: Vector2, radius: float, color: Color, energy: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = _tex
	s.material = _add
	s.position = at
	s.scale = Vector2(radius, radius) / (_tex.get_width() * 0.5)
	s.modulate = Color(color.r * energy, color.g * energy, color.b * energy, 1.0)
	_root.add_child(s)
	return s


## Every shot in flight lights the floor around it: the player's keycaps pale cyan, the
## colleagues' tickets pink.
func _draw_moving() -> void:
	var sim := slice.sim
	if sim == null:
		return
	var u := slice.unit
	var r := 34.0 * u
	var lift := Vector2(0, -StyleSlice.SHOT_LIFT * u * 0.5)
	for i in sim.proj.count:
		_moving.draw_texture_rect(_tex, Rect2(slice.px(sim.proj.pos[i]) + lift - Vector2(r, r), Vector2(r, r) * 2.0), false, Color(0.16, 0.34, 0.38))
	r = 44.0 * u
	for i in sim.eshots.count:
		if sim.eshots.dead[i] == 0:
			_moving.draw_texture_rect(_tex, Rect2(slice.px(sim.eshots.pos[i]) + lift - Vector2(r, r), Vector2(r, r) * 2.0), false, Color(0.55, 0.1, 0.3))


func follow() -> void:
	_moving.queue_redraw()
