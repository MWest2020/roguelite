class_name SheetActor
extends Node2D
## A figure of a style slice (docs/plans/art-overhaul.md, game/slice/style_slice.gd), drawn frame
## by frame from sheets (art/slices/build.py), one set of frames per facing.
##   Style A: a pixel sheet on the 640x360 grid: side, front and back, seven poses each. Frames
##   step, nothing is scaled or turned, a hit is one white frame.
##   Style B: painted frames, seen from the front and from the back. On top of the frames the body
##   breathes, leans into its walk, squashes before a strike and stretches in it, and is knocked
##   back by a hit; the eyes of a possessed colleague glow over the room's dark.
## The clips: idle, walk, wind (the windup, held), strike, hit, freed.

const FLASH_SHADER := "shader_type canvas_item;
uniform float flash = 0.0;
void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	c.rgb = mix(c.rgb, vec3(1.0), flash);
	COLOR = c;
}"
## Seconds a clip takes at rate 1.
const LEN := {"idle": 1.0, "walk": 0.62, "wind": 0.2, "strike": 0.26, "hit": 0.26, "freed": 0.9}
static var _shader: Shader = null

## 1: as drawn (to the right); -1: mirrored.
var facing := 1:
	set(v):
		facing = v
		if _body != null:
			_body.scale.x = absf(_body.scale.x) * (1.0 if v >= 0 else -1.0)
## The figure's standing height on its look's screen.
var height := 50.0
## Style B: the body moves on top of its frames.
var smooth := false
var _view := ""
var _body: Node2D
var _sprite: Sprite2D
var _glow: Sprite2D
var _tex := {}
var _glows := {}
var _rows := {}
var _meta := {}
var _cell := Vector2i(64, 64)
var _cols := 7
var _k := 1.0
var _clip := "idle"
var _t := 0.0
var _rate := 1.0
var _base := "idle"
var _base_rate := 1.0
var _one := ""
var _hold := false
var _wind_left := -1.0
var _flash := 0.0
var _fade := -1.0
var _fade_len := 1.0
var _mat: ShaderMaterial
var _age := 0.0
var _squash := 0.0
var _squash_v := 0.0
var _push := 0.0
var _lean := 0.0
var _phase := 0.0


## `tex`: facing -> sheet; `rows`: facing -> the sheet's first row of that facing; `glows`: facing ->
## the sheet of what glows (may be empty); `meta`: the figure's entry of look.json.
func setup(tex: Dictionary, rows: Dictionary, glows: Dictionary, meta: Dictionary, pixel: bool, glow_mat: Material) -> void:
	_tex = tex
	_rows = rows
	_glows = glows
	_meta = meta
	_cell = Vector2i(int(meta["cell"][0]), int(meta["cell"][1]))
	_cols = int(meta["cols"])
	_k = float(meta.get("scale", 1.0))
	height = float(meta["height"])
	smooth = not pixel
	if _shader == null:
		_shader = Shader.new()
		_shader.code = FLASH_SHADER
	_mat = ShaderMaterial.new()
	_mat.shader = _shader
	_body = Node2D.new()
	_body.scale = Vector2(_k, _k)
	add_child(_body)
	_sprite = Sprite2D.new()
	_sprite.centered = false
	_sprite.region_enabled = true
	_sprite.offset = -Vector2(float(meta["foot"][0]), float(meta["foot"][1]))
	_sprite.material = _mat
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if pixel else CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_body.add_child(_sprite)
	if not glows.is_empty():
		_glow = Sprite2D.new()
		_glow.centered = false
		_glow.region_enabled = true
		_glow.offset = _sprite.offset
		_glow.material = glow_mat
		_glow.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		_body.add_child(_glow)
	look(Vector2(1, 1))
	_show()


## Turns the figure to a direction on the screen: which set of frames, and mirrored or not.
## A direction that is nearly between two sets keeps the set it has.
func look(dir: Vector2) -> void:
	if dir.length() < 0.01:
		return
	dir = dir.normalized()
	var want := _view
	if _rows.has("s"):
		# Side, front, back.
		if absf(dir.x) >= absf(dir.y) * (0.75 if _view == "s" else 1.35):
			want = "s"
		else:
			want = "d" if dir.y > 0.0 else "u"
		if want == "s" or absf(dir.x) > 0.5:
			facing = 1 if dir.x >= 0.0 else -1
	else:
		# Seen from the front (coming down the screen) or from the back.
		var edge := -0.12 if _view == "b" else -0.38
		want = "f" if dir.y > edge else "b"
		if absf(dir.x) > 0.12:
			facing = 1 if dir.x > 0.0 else -1
	if not _tex.has(want):
		want = _tex.keys()[0]
	if want != _view:
		_view = want
		_sprite.texture = _tex[want]
		if _glow != null:
			_glow.texture = _glows.get(want)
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
	if clip == "attack":
		# The hero's own strike: a short windup, then the swing.
		_squash_v = -3.0
		clip = "strike"
	_one = clip
	_clip = clip
	_hold = hold
	_wind_left = -1.0
	_t = 0.0
	_rate = rate
	if clip == "strike":
		_push = 1.0
		_squash_v += 5.0
	elif clip == "hit":
		_push = -1.0
		_squash = -0.12
	elif clip == "freed":
		_squash = 0.14


## A colleague winds up for `seconds`: the windup frame, held, the body sinking into it.
func windup(seconds: float) -> void:
	once("wind", 1.0, true)
	_wind_left = seconds + 0.5
	_squash_v = -2.2


func strike() -> void:
	once("strike")


func busy() -> bool:
	return not _one.is_empty()


func flash(amount := 1.0) -> void:
	_flash = amount


func fade(seconds: float) -> void:
	_fade = seconds
	_fade_len = seconds


func _process(delta: float) -> void:
	_age += delta
	if _wind_left >= 0.0:
		_wind_left -= delta
		if _wind_left < 0.0 and _one == "wind":
			_end()
	var length := float(LEN.get(_clip, 1.0))
	_t += delta * _rate
	if _clip == "walk" or _clip == "idle":
		_t = fposmod(_t, length)
	elif _t >= length:
		if _hold:
			_t = length - 0.001
		else:
			_end()
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 9.0, 0.0)
	_mat.set_shader_parameter("flash", (0.75 if _flash > 0.35 else 0.0) if not smooth else _flash * 0.38)
	if _fade >= 0.0:
		_fade -= delta
		if smooth:
			# (solid while it stands dazed, gone in the last third: no ghost in the fight)
			modulate.a = clampf(_fade / maxf(_fade_len * 0.33, 0.001), 0.0, 1.0)
		else:
			# On the pixel grid a figure does not fade: it flickers out.
			visible = _fade > 0.0 and (int(_fade * 30.0) % 2 == 0 or _fade > _fade_len * 0.5)
		if _fade <= 0.0:
			queue_free()
	_move(delta)
	_show()


## Style B: the body on top of its frames. A spring carries the squash (negative: low and wide),
## a push carries the lunge of a strike or the knock of a hit.
func _move(delta: float) -> void:
	if not smooth:
		return
	# (in steps of at most 1/60 s: on a slow frame the spring would overshoot and never come back)
	var left := minf(delta, 0.25)
	while left > 0.0:
		var h := minf(left, 1.0 / 60.0)
		_squash_v += (-_squash * 190.0 - _squash_v * 13.0) * h
		_squash += _squash_v * h
		left -= h
	_push = move_toward(_push, 0.0, delta * (3.4 if _push > 0.0 else 4.5))
	var breath := sin(_age * 2.6 + _phase) * 0.012 if _clip == "idle" else 0.0
	var s := clampf(_squash, -0.22, 0.22) + breath
	var want_lean := 0.0
	if _clip == "walk":
		want_lean = 0.045 * minf(_rate, 1.6)
	elif _clip == "wind":
		want_lean = -0.07
	elif _clip == "strike":
		want_lean = 0.09
	elif _clip == "hit":
		want_lean = -0.12
	_lean = lerpf(_lean, want_lean, 1.0 - exp(-delta * 14.0))
	_body.scale = Vector2(_k * (1.0 - s * 0.7) * (1.0 if facing >= 0 else -1.0), _k * (1.0 + s))
	_body.rotation = _lean * facing
	var ease := _push * _push * signf(_push)
	_body.position = Vector2(ease * height * (0.16 if _push > 0.0 else 0.1) * facing, 0.0)


func _end() -> void:
	_one = ""
	_wind_left = -1.0
	_clip = _base
	_rate = _base_rate
	_t = 0.0


func _show() -> void:
	# (a facing may have its own frames for a clip: `clips_<facing>`)
	var clips: Dictionary = _meta.get("clips_" + _view, _meta["clips"])
	var frames: Array = clips.get(_clip, [0])
	var n := frames.size()
	var length := float(LEN.get(_clip, 1.0))
	var k := clampi(int(_t / length * n), 0, n - 1)
	var f := int(frames[k])
	var row := int(_rows.get(_view, 0)) + f / _cols
	var r := Rect2((f % _cols) * _cell.x, row * _cell.y, _cell.x, _cell.y)
	_sprite.region_rect = r
	if _glow != null:
		_glow.region_rect = r
		# What holds a colleague flickers a little; it is gone once the colleague is freed.
		_glow.visible = _clip != "freed"
		_glow.modulate.a = 0.75 + 0.25 * sin(_age * 9.0 + _phase)
