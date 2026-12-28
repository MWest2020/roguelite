class_name SheetActor
extends Node2D
## Style A's figure (docs/plans/art-overhaul.md): a pixel sheet on the 480x270 grid, one row per
## clip (idle, walk in eight frames, attack, hit, freed), every pixel from the 32-colour palette
## with a one-pixel ink outline (art/slices/build.py). It answers the same calls as RigActor, so
## the slice drives both styles with one piece of code.

var facing := 1:
	set(v):
		facing = v
		if _sprite != null:
			_sprite.flip_h = v < 0
var height := 50.0
var _sprite: Sprite2D
var _meta := {}
var _cell := Vector2i(64, 64)
var _clip := "idle"
var _t := 0.0
var _rate := 1.0
var _base := "idle"
var _base_rate := 1.0
var _one := ""
var _hold := false
var _wind := false
var _wind_left := 0.0
var _flash := 0.0
var _fade := -1.0
var _fade_len := 1.0
var _mat: ShaderMaterial

const FLASH_SHADER := "shader_type canvas_item;
uniform float flash = 0.0;
void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	c.rgb = mix(c.rgb, vec3(1.0), step(0.5, flash) * 0.6);
	COLOR = c;
}"
static var _shader: Shader = null


## `meta`: this figure's entry of a/sheets.json; `cell`, `foot`: the sheet's cell and where the
## feet stand in it.
func setup(sheet: Texture2D, meta: Dictionary, cell: Vector2i, foot: Vector2i) -> void:
	_meta = meta
	_cell = cell
	if _shader == null:
		_shader = Shader.new()
		_shader.code = FLASH_SHADER
	_mat = ShaderMaterial.new()
	_mat.shader = _shader
	_sprite = Sprite2D.new()
	_sprite.texture = sheet
	_sprite.centered = false
	_sprite.region_enabled = true
	_sprite.offset = -Vector2(foot)
	_sprite.material = _mat
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(_sprite)
	_show()


func base(clip: String, rate := 1.0) -> void:
	_base = clip
	_base_rate = rate
	if _one.is_empty():
		if _clip != clip:
			_clip = clip
			_t = 0.0
		_rate = rate


func once(clip: String, rate := 1.0, hold := false) -> void:
	_one = clip
	_clip = clip
	_hold = hold
	_wind = false
	_t = 0.0
	_rate = rate


func windup(seconds: float) -> void:
	once("attack", 0.3 * float(_meta["attack"]["len"]) / maxf(seconds, 0.05))
	_wind = true
	_wind_left = seconds + 0.5


func strike() -> void:
	var was := _one == "attack" and _wind
	if not was:
		once("attack")
	_wind = false
	_t = 0.3 * float(_meta["attack"]["len"])
	_rate = 1.0


func busy() -> bool:
	return not _one.is_empty()


func flash(amount := 1.0) -> void:
	_flash = amount
	_mat.set_shader_parameter("flash", _flash)


func fade(seconds: float) -> void:
	_fade = seconds
	_fade_len = seconds


func tint(_c: Color) -> void:
	pass


func _process(delta: float) -> void:
	if _wind:
		_wind_left -= delta
		if _t >= 0.3 * float(_meta[_clip]["len"]):
			_rate = 0.0
		if _wind_left <= 0.0:
			_end()
	# (read after a windup may have ended: the clip can have changed)
	var m: Dictionary = _meta[_clip]
	var length := float(m["len"])
	_t += delta * _rate
	if bool(m["loop"]):
		_t = fposmod(_t, length)
	elif _t >= length:
		if _hold:
			_t = length - 0.001
		else:
			_end()
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 6.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	if _fade >= 0.0:
		_fade -= delta
		# On the pixel grid a figure does not fade: it flickers out.
		visible = _fade > 0.0 and (int(_fade * 30.0) % 2 == 0 or _fade > _fade_len * 0.5)
		if _fade <= 0.0:
			queue_free()
	_show()


func _end() -> void:
	_one = ""
	_wind = false
	_clip = _base
	_rate = _base_rate
	_t = 0.0


func _show() -> void:
	var m: Dictionary = _meta[_clip]
	var n := int(m["frames"])
	var length := float(m["len"])
	var f: int
	if bool(m["loop"]):
		f = int(_t / length * n) % n
	else:
		f = clampi(int(roundf(_t / length * (n - 1))), 0, n - 1)
	_sprite.region_rect = Rect2(f * _cell.x, int(m["row"]) * _cell.y, _cell.x, _cell.y)
