class_name RigActor
extends Node2D
## Style B's figure (docs/plans/art-overhaul.md): painted parts on a Bone2D rig, moved by
## AnimationPlayer clips. The rig (which part hangs where) is a JSON file made by
## art/slices/build.py from one generated parts sheet; the clips are the theme's slice/anims.json,
## shared by every figure and by style A's sheets.
##
## The pictures are not children of their bones: a bone's children draw after it, and a figure
## needs its own draw order (far arm, far leg, near leg, torso, head, near arm). So the pictures
## sit side by side under `_skin` in that order and each bone moves its picture through a
## RemoteTransform2D.

const BLEND := 0.09

var facing := 1:
	set(v):
		facing = v
		if _flip != null:
			_flip.scale.x = float(v)
## The figure's height in pixels at 960x540 (the head's top above the feet).
var height := 100.0
var _flip: Node2D
var _skin: Node2D
var _player: AnimationPlayer
var _base := "idle"
var _base_rate := 1.0
var _one := ""
var _flash := 0.0
var _mat: ShaderMaterial
var _fade := -1.0

const FLASH_SHADER := "shader_type canvas_item;
uniform float flash = 0.0;
uniform vec3 tint = vec3(1.0);
void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	c.rgb = mix(c.rgb * tint, vec3(1.0), flash * 0.6);
	COLOR = c;
}"
static var _shader: Shader = null
static var _glow_tex: Texture2D = null
static var _glow_mat: CanvasItemMaterial = null
var _eyes: Sprite2D
var _eyes_t := 0.0


## A soft round glow, 48 pixels, made once.
static func _glow_texture() -> Texture2D:
	if _glow_tex == null:
		var n := 48
		var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
		for y in n:
			for x in n:
				var d := Vector2(x + 0.5 - n * 0.5, y + 0.5 - n * 0.5).length() / (n * 0.5)
				var v := clampf(1.0 - d, 0.0, 1.0)
				img.set_pixel(x, y, Color(1, 1, 1, v * v))
		_glow_tex = ImageTexture.create_from_image(img)
	return _glow_tex


static func _glow_material() -> CanvasItemMaterial:
	if _glow_mat == null:
		_glow_mat = CanvasItemMaterial.new()
		_glow_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		_glow_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	return _glow_mat


## `rig`: the figure's JSON; `anims`: slice/anims.json; `figure`: its name (for the clip
## overrides); `tex`: a callable from a part's name to its texture.
func setup(rig: Dictionary, anims: Dictionary, figure: String, tex: Callable) -> void:
	height = float(rig.get("height", 100.0))
	if _shader == null:
		_shader = Shader.new()
		_shader.code = FLASH_SHADER
	_mat = ShaderMaterial.new()
	_mat.shader = _shader
	_flip = Node2D.new()
	add_child(_flip)
	_skin = Node2D.new()
	_flip.add_child(_skin)
	var skeleton := Skeleton2D.new()
	skeleton.name = "Skeleton"
	_flip.add_child(skeleton)
	var bones: Dictionary = rig["bones"]
	var far: Array = rig.get("far", [0.75, 0.75, 0.8])
	var scale_tex := 1.0 / float(rig.get("tex", 2.0))
	var nodes := {}
	# Parents before children.
	var todo: Array = bones.keys()
	while not todo.is_empty():
		var left: Array = []
		for name in todo:
			var b: Dictionary = bones[name]
			var parent: String = b["parent"]
			if not parent.is_empty() and not nodes.has(parent):
				left.append(name)
				continue
			var bone := Bone2D.new()
			bone.name = name
			bone.position = Vector2(b["at"][0], b["at"][1])
			bone.set_autocalculate_length_and_angle(false)
			bone.set_length(8.0)
			bone.rest = Transform2D(0.0, bone.position)
			(nodes[parent] if not parent.is_empty() else skeleton).add_child(bone)
			nodes[name] = bone
		if left.size() == todo.size():
			break
		todo = left
	for name in anims.get("order", []):
		if not bones.has(name) or not bones[name].has("img"):
			continue
		var b: Dictionary = bones[name]
		# The bone moves a slot (its whole transform, so a mirrored figure stays whole); the picture
		# hangs in the slot at its own size, with the joint at the slot's origin.
		var slot := Node2D.new()
		slot.name = name
		_skin.add_child(slot)
		var s := Sprite2D.new()
		s.texture = tex.call(str(b["img"]))
		s.centered = false
		s.scale = Vector2(scale_tex, scale_tex)
		s.offset = -Vector2(b["pivot"][0], b["pivot"][1]) / scale_tex
		s.material = _mat
		if b.get("far", false):
			s.modulate = Color(far[0], far[1], far[2])
		slot.add_child(s)
		var rt := RemoteTransform2D.new()
		nodes[name].add_child(rt)
		rt.remote_path = rt.get_path_to(slot)
		# A possessed colleague's eyes glow: an added light on the head, breathing (_process).
		if b.has("eyes"):
			_eyes = Sprite2D.new()
			_eyes.texture = _glow_texture()
			_eyes.material = _glow_material()
			_eyes.position = Vector2(b["eyes"][0], b["eyes"][1])
			_eyes.modulate = Color(0.35, 1.0, 0.95, 0.7)
			slot.add_child(_eyes)
	_player = AnimationPlayer.new()
	_flip.add_child(_player)
	_player.root_node = _player.get_path_to(skeleton)
	var lib := AnimationLibrary.new()
	var group := str(rig.get("group", ""))
	for clip in anims["clips"]:
		lib.add_animation(clip, _clip(anims, clip, [group, figure], bones, nodes, skeleton))
	_player.add_animation_library("", lib)
	_player.animation_finished.connect(_done)
	_player.play("idle")
	_player.advance(0.0)


## One clip as an Animation: a cubic rotation track per bone, and the hip's position.
static func _clip(anims: Dictionary, clip: String, who: Array, bones: Dictionary, nodes: Dictionary, skeleton: Node) -> Animation:
	var def: Dictionary = anims["clips"][clip]
	var keys: Dictionary = def["keys"].duplicate()
	for w in who:
		var over: Dictionary = anims.get("overrides", {}).get(w, {}).get(clip, {})
		for bone in over:
			keys[bone] = over[bone]
	var a := Animation.new()
	var length := float(def["len"])
	a.length = length
	var loop: bool = def["loop"]
	a.loop_mode = Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
	for bone in keys:
		if not nodes.has(bone):
			continue
		var ks = keys[bone]
		if ks is Dictionary:
			# The other side's keys, half a cycle later.
			var src: Array = keys[ks["phase"]]
			var shifted: Array = []
			for k in src:
				var c: Array = k.duplicate()
				c[0] = fposmod(float(k[0]) + 0.5, 1.0)
				shifted.append(c)
			shifted.sort_custom(func(x, y): return x[0] < y[0])
			ks = shifted
		var path := str(skeleton.get_path_to(nodes[bone]))
		var rot := a.add_track(Animation.TYPE_VALUE)
		a.track_set_path(rot, path + ":rotation")
		a.track_set_interpolation_type(rot, Animation.INTERPOLATION_CUBIC)
		a.track_set_interpolation_loop_wrap(rot, loop)
		for k in ks:
			a.track_insert_key(rot, float(k[0]) * length, deg_to_rad(float(k[1])))
		if bone == "hip":
			var at := Vector2(bones[bone]["at"][0], bones[bone]["at"][1])
			var pos := a.add_track(Animation.TYPE_VALUE)
			a.track_set_path(pos, path + ":position")
			a.track_set_interpolation_type(pos, Animation.INTERPOLATION_CUBIC)
			a.track_set_interpolation_loop_wrap(pos, loop)
			for k in ks:
				a.track_insert_key(pos, float(k[0]) * length, at + Vector2(float(k[2]) if k.size() > 2 else 0.0, float(k[3]) if k.size() > 3 else 0.0))
	return a


## The clip the figure is in when nothing else plays (idle, walk), at `rate` times its speed.
## The rate is always the player's speed_scale (play() gets 1): the two multiply.
func base(clip: String, rate := 1.0) -> void:
	_base = clip
	_base_rate = rate
	if _one.is_empty():
		if _player.current_animation != clip:
			_player.play(clip, BLEND, 1.0)
		_player.speed_scale = rate


## Plays `clip` once, then goes back to the base clip. `hold`: stop on the last pose.
func once(clip: String, rate := 1.0, hold := false) -> void:
	_one = clip
	_hold = hold
	_wind = false
	_player.speed_scale = rate
	if _player.current_animation == clip:
		_player.seek(0.0, true)
	_player.play(clip, BLEND * 0.5, 1.0)
var _hold := false


## The first part of the attack held over `seconds` (a windup the player reads), until strike().
func windup(seconds: float) -> void:
	once("attack", WIND_PART * _player.get_animation("attack").length / maxf(seconds, 0.05))
	_wind = true
	_wind_left = seconds + 0.5
var _wind := false
var _wind_left := 0.0
## The share of the attack clip that is its windup.
const WIND_PART := 0.3


func strike() -> void:
	var from := WIND_PART if _one == "attack" and _wind else 0.25
	if not (_one == "attack" and _wind):
		once("attack")
	_wind = false
	_player.speed_scale = 1.0
	_player.seek(from * _player.get_animation("attack").length, true)


func busy() -> bool:
	return not _one.is_empty()


func flash(amount := 1.0) -> void:
	_flash = amount
	_mat.set_shader_parameter("flash", _flash)


## Fades the figure out over `seconds` (a freed colleague: the glow leaves its eyes at once),
## then frees the node.
func fade(seconds: float) -> void:
	_fade = seconds
	_fade_len = seconds
	if _eyes != null:
		_eyes.visible = false
var _fade_len := 1.0


func tint(c: Color) -> void:
	_mat.set_shader_parameter("tint", Vector3(c.r, c.g, c.b))


func _done(_name: StringName) -> void:
	if _hold:
		return
	_one = ""
	_wind = false
	_player.speed_scale = _base_rate
	_player.play(_base, BLEND, 1.0)


func _process(delta: float) -> void:
	if _wind:
		# A windup that reached its held pose waits there for the strike.
		if _player.current_animation == "attack" and _player.current_animation_position >= WIND_PART * _player.current_animation_length:
			_player.speed_scale = 0.0
		# A strike that never came (the colleague was stunned or freed in the windup): let go.
		_wind_left -= delta
		if _wind_left <= 0.0:
			_done(&"attack")
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 6.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	if _eyes != null:
		_eyes_t += delta
		var s := 0.42 + 0.07 * sin(_eyes_t * 5.0) + (0.3 if _wind else 0.0)
		_eyes.scale = Vector2(s, s * 0.7)
	if _fade >= 0.0:
		_fade -= delta
		modulate.a = clampf(_fade / _fade_len, 0.0, 1.0)
		if _fade <= 0.0:
			queue_free()
