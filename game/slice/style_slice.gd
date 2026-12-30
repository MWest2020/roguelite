class_name StyleSlice
extends Node2D
## The style slices (docs/plans/art-overhaul.md; Mark, 28 Dec 2026: "Kun je van beide 1 level maken
## en previewen?"): one office room of the Core, playable, drawn in one of two looks, each made
## after its own style frame (docs/images/art-overhaul/).
##   a  pixel art on a 640x360 grid: the frame's room seen from the front, pixel sheets with a
##      side, a front and a back view, a fixed palette
##   b  illustrated 2D at 960x540 and up: the frame's room at its isometric angle, painted figures
##      drawn frame by frame from the front and from the back, the cubicles in front over them
## The three colleagues, the weapon and the seed are the same in both; each look has its own room
## (the Core's obstacles follow the picture). The Core runs the fight (CoreSim in endless mode with
## the look's one template) and this scene only draws it. The game itself is untouched: the slice
## opens only on `--style=a|b` (after `--`), on the Web with `?style=a|b`, or in a preview build
## whose preview.cfg names a style (game/start_params.gd).
##
## Data: themes/b_helpdesk/slice/ (slice.json: what both share; a/look.json, b/look.json and the
## art beside them: built by art/slices/build.py from generated pictures, art/slices/PROVENANCE.md).

const DIR := "slice/"
const DIRS8: Array[Vector2] = [Vector2(1, 0), Vector2(1, 1), Vector2(0, 1), Vector2(-1, 1), Vector2(-1, 0), Vector2(-1, -1), Vector2(0, -1), Vector2(1, -1)]
## World units a second a walk clip covers at rate 1: the stride the clip draws.
const STRIDE_SPEED := 96.0
## The Core's positions are body centres. Seen from the front (style A) the soles are `feet` world
## units below them (the hurtboxes' `down`); at style B's angle a body stands on its point. A
## slice's figure is taller on screen than the Core's body, so the shots are drawn SHOT_LIFT
## pixels (at 960x540) above their floor point: what hits, hits between the thighs and the neck.
const SHOT_LIFT := 30.0
## The room's picture where `mask` is white: what stands in front of the floor.
const FRONT_SHADER := "shader_type canvas_item;
uniform sampler2D mask : filter_linear;
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	COLOR = vec4(c.rgb, texture(mask, UV).r);
}"
const SHOT_NAMES := {"circle": "orb", "diamond": "diamond", "arrow": "plane", "star": "star", "card": "ticket"}

var style := "b"
var config := {}
var pack: ThemePack
var sim: CoreSim
var bot := SimBot.new()
var cfg := {}
var look := {}
## This look's pixels per pixel at 960x540 (a: 2/3, b: 1).
var unit := 1.0
## Where the room lies on this look's screen: a world point (x, y) is drawn at
## origin + (x - INNER.x) * axis_u + (y - INNER.y) * axis_v.
var origin := Vector2.ZERO
var axis_u := Vector2.RIGHT
var axis_v := Vector2.DOWN
var feet := 0.0
var pixel := false
var ticks := 0
var room_no := 1
var freed := 0
var fps_shown := false

var _room: Sprite2D
var _marks: Node2D
var _world: Node2D
var _shots: SliceShots
var _hud: SliceHud
var _touch: SliceTouch
var _hero: Node2D
var _front: Sprite2D
var _light_img: Image
var _veil: ColorRect
var _veil_t := 0.0
var _actors := {}
var _figure_of := {}
var _types: Array[int] = []
var _room_seen := -1
var _hits := 0
var _dead_t := 0.0
var _shake := 0.0
var _started_at := 0
var _sfx: SfxPlayer
var _music: MusicPlayer
var _glow_tex: Texture2D
var _fps_t := 0.0
var _window_was: Array = []
var _input_seen := false
var _glows: Node2D
var _door_glow: Sprite2D
var _web: JavaScriptObject
var _fading: Array = []
var _glow_mat: CanvasItemMaterial
var _aim_screen := Vector2.RIGHT


## The style asked for ("a", "b" or "" for the game): the command line (`--style=`), then the
## address (`?style=`), then a preview build's preview.cfg (`style=`); `game` names one of them the
## game itself (`?style=game` in a preview build opens the game). Pure, so the tests run it.
static func wanted(conf: Dictionary, address := "", preview := "") -> String:
	for s in [str(conf.get("style", "")), address, preview]:
		if s.strip_edges().to_lower() == "game":
			return ""
		if not StartParams.slice_style(s).is_empty():
			return StartParams.slice_style(s)
	return ""


## Replaces the game scene `host` (which has not built anything yet) by the slice.
static func open(host: Node, which: String, conf: Dictionary, theme: ThemePack) -> void:
	var s := StyleSlice.new()
	s.name = "StyleSlice"
	s.style = which
	s.config = conf
	s.pack = theme
	host.set_process(false)
	host.set_physics_process(false)
	host.set_process_unhandled_key_input(false)
	host.set_process_input(false)
	host.set_process_unhandled_input(false)
	host.get_tree().root.add_child.call_deferred(s)
	host.queue_free()


func _ready() -> void:
	cfg = _json("slice.json")
	look = _json(style + "/look.json")
	pixel = style == "a"
	var size := Vector2i(int(look["size"][0]), int(look["size"][1]))
	unit = size.x / 960.0
	origin = Vector2(look["origin"][0], look["origin"][1])
	axis_u = Vector2(look["u"][0], look["u"][1])
	axis_v = Vector2(look["v"][0], look["v"][1])
	feet = float(cfg["styles"][style].get("feet", 0.0))
	# Each look has its own screen: style A a 640x360 pixel grid (whole-number scaling, as the
	# game's own 480x270), style B a canvas that scales smoothly to any window. _exit_tree puts
	# the game's own back.
	var win := get_window()
	_window_was = [win.content_scale_mode, win.content_scale_aspect, win.content_scale_stretch, win.content_scale_size,
		get_viewport().snap_2d_transforms_to_pixel, get_viewport().canvas_item_default_texture_filter]
	win.content_scale_size = size
	if not pixel:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
		win.content_scale_stretch = Window.CONTENT_SCALE_STRETCH_FRACTIONAL
		get_viewport().snap_2d_transforms_to_pixel = false
		get_viewport().canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	fps_shown = bool(config.get("fps", false))
	_glow_tex = _radial()
	_build()
	_new_run()
	_started_at = Time.get_ticks_msec()
	if not config.get("bot", false) and DisplayServer.get_name() != "headless":
		_sfx = SfxPlayer.new()
		add_child(_sfx)
		_sfx.setup(pack)
		_sfx.apply_volume()
		_music = MusicPlayer.new()
		add_child(_music)
		_music.setup(pack)
		_music.apply_volume()
		DisplayServer.window_set_title("%s: %s" % [tr("THEME_NAME"), tr("SLICE_STYLE_" + style.to_upper())])
	if OS.has_feature("web"):
		_web = JavaScriptBridge.get_interface("window")


func _exit_tree() -> void:
	if _window_was.is_empty():
		return
	var win := get_window()
	if win == null:
		return
	win.content_scale_mode = _window_was[0]
	win.content_scale_aspect = _window_was[1]
	win.content_scale_stretch = _window_was[2]
	win.content_scale_size = _window_was[3]
	get_viewport().snap_2d_transforms_to_pixel = _window_was[4]
	get_viewport().canvas_item_default_texture_filter = _window_was[5]


func _json(rel: String) -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string(pack.dir + DIR + rel))
	return d if d is Dictionary else {}


func _tex(rel: String) -> Texture2D:
	return pack.texture(DIR + style + "/" + rel)


## A world point (the Core's 960x540 units) on this look's screen.
func px(world: Vector2) -> Vector2:
	var w := world - Vector2(RoomLayout.INNER.position)
	var p := origin + axis_u * w.x + axis_v * w.y
	return p.round() if pixel else p


## A direction on the screen as a direction in the room (not normalised).
func to_world(screen_dir: Vector2) -> Vector2:
	var det := axis_u.x * axis_v.y - axis_u.y * axis_v.x
	return Vector2(screen_dir.x * axis_v.y - screen_dir.y * axis_v.x, axis_u.x * screen_dir.y - axis_u.y * screen_dir.x) / det


## A direction in the room as a direction on the screen (not normalised).
func to_screen(world_dir: Vector2) -> Vector2:
	return axis_u * world_dir.x + axis_v * world_dir.y


## Screen pixels per world unit, across the room.
func scale_x() -> float:
	return (axis_u.length() + axis_v.length()) * 0.5


## Where a body's soles are on the screen.
func feet_px(world: Vector2) -> Vector2:
	return px(world + Vector2(0, feet))


func _build() -> void:
	var size := Vector2(look["size"][0], look["size"][1])
	# Black outside the room's picture (a window wider than 16:9).
	var back := ColorRect.new()
	back.color = Color("#0B0E14")
	back.position = -size
	back.size = size * 3.0
	add_child(back)
	_room = Sprite2D.new()
	_room.texture = _tex(str(look["room"]))
	_room.centered = false
	_room.scale = size / _room.texture.get_size()
	_room.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if pixel else CanvasItem.TEXTURE_FILTER_LINEAR
	add_child(_room)
	_glow_mat = CanvasItemMaterial.new()
	_glow_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_glow_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	# The room breathes a little: the violet at the door swells and sinks (style B; on the pixel
	# grid the picture stays as it is).
	_glows = Node2D.new()
	add_child(_glows)
	if not pixel and look.has("exit"):
		_door_glow = Sprite2D.new()
		_door_glow.texture = _glow_tex
		_door_glow.material = _glow_mat
		_door_glow.modulate = Color(Color("#B14DFF"), 0.3)
		_door_glow.position = px(Vector2(look["exit"][0], look["exit"][1])) + Vector2(0, -10)
		_door_glow.scale = Vector2(150, 110) / (_glow_tex.get_width() * 0.5)
		_glows.add_child(_door_glow)
	_marks = SliceMarks.new()
	_marks.slice = self
	add_child(_marks)
	_world = Node2D.new()
	_world.y_sort_enabled = true
	add_child(_world)
	# What stands between the floor and the camera (style B's cubicles in front): the room's own
	# picture again, over the figures.
	if look.has("front"):
		_front = Sprite2D.new()
		_front.texture = _room.texture
		_front.centered = false
		_front.scale = _room.scale
		_front.texture_filter = _room.texture_filter
		var sh := Shader.new()
		sh.code = FRONT_SHADER
		var m := ShaderMaterial.new()
		m.shader = sh
		m.set_shader_parameter("mask", _tex(str(look["front"])))
		_front.material = m
		add_child(_front)
	# The painted light on whoever stands in it (a small picture, read per figure).
	if look.has("light") and not config.get("no_light", false):
		_light_img = _tex(str(look["light"])).get_image()
	_shots = SliceShots.new()
	_shots.slice = self
	add_child(_shots)
	var layer := CanvasLayer.new()
	add_child(layer)
	_hud = SliceHud.new()
	_hud.slice = self
	# A preview build names its look and its commit in the corner (never read in a test).
	if not config.get("no_settings", false):
		_hud.badge = SliceHud.badge_text(style, FileAccess.file_exists(StartParams.PREVIEW_PATH), StartParams.preview_build(StartParams.preview_text()))
	_hud.size = size
	layer.add_child(_hud)
	_touch = SliceTouch.new()
	_touch.slice = self
	_touch.size = size
	layer.add_child(_touch)
	_veil = ColorRect.new()
	_veil.color = Color(0.03, 0.04, 0.07, 0.0)
	_veil.size = size
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_veil)


## The colour the room's painted light gives a figure whose soles are at `at` (screen pixels):
## warm under a lamp, violet at the door, dim between. White when the look has no light picture.
func light_at(at: Vector2) -> Color:
	if _light_img == null:
		return Color.WHITE
	var size := Vector2(look["size"][0], look["size"][1])
	var x := clampi(int(at.x / size.x * _light_img.get_width()), 0, _light_img.get_width() - 1)
	var y := clampi(int(at.y / size.y * _light_img.get_height()), 0, _light_img.get_height() - 1)
	var c := _light_img.get_pixel(x, y)
	# 128 in the picture is "as painted"; a figure follows the light for 80 % (it must stay readable).
	var l := Color(c.r * 2.0, c.g * 2.0, c.b * 2.0)
	# (and sits a little under the room's own brightest: a figure is in the room, not on it)
	return Color(lerpf(0.94, clampf(l.r * 1.2, 0.5, 1.45), 0.8), lerpf(0.94, clampf(l.g * 1.2, 0.5, 1.45), 0.8), lerpf(0.96, clampf(l.b * 1.2, 0.5, 1.45), 0.8))


## A round light, smooth (style A's hard steps are made where the light is laid over the room).
static func _radial() -> Texture2D:
	var n := 128
	var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n:
		for x in n:
			var d := Vector2(x + 0.5 - n * 0.5, y + 0.5 - n * 0.5).length() / (n * 0.5)
			var v := clampf(1.0 - d, 0.0, 1.0)
			v = v * v * (3.0 - 2.0 * v)
			img.set_pixel(x, y, Color(1, 1, 1, v))
	return ImageTexture.create_from_image(img)


func _new_run() -> void:
	var items: Array[ItemDef] = []
	for id in cfg["items"]:
		var it := pack.item(str(id))
		if it != null:
			items.append(it)
	var defs := pack.enemy_defs()
	sim = CoreSim.new({"seed": RngStreams.normalize(str(config.get("seed", cfg["seed"]))), "items": items, "enemy_defs": defs,
		"wave_sizes": cfg["waves"], "room_templates": [look["template"]], "god_mode": config.get("god_mode", false), "floor": false})
	_types.clear()
	_figure_of.clear()
	for t in defs.size():
		var id := str(defs[t].get("id", ""))
		if cfg["enemies"].has(id):
			_types.append(t)
			_figure_of[t] = str(cfg["enemies"][id])
	# Only the slice's three colleagues, in turn; the first room is drawn again with them.
	sim.force_types = _types.duplicate()
	sim.start_room(0)
	sim.room.door_mask = int(cfg["styles"][style].get("doors", 15))
	_clear_actors()
	if _hero != null:
		_hero.queue_free()
	_hero = _figure("hero")
	_hero.position = feet_px(sim.player_pos)
	_world.add_child(_hero)
	_hits = sim.hits_taken
	_dead_t = 0.0
	_room_seen = -1
	room_no = 1
	freed = 0
	_shots.clear()


## Every colleague of the room goes, also the ones still fading out.
func _clear_actors() -> void:
	for id in _actors:
		_actors[id].queue_free()
	_actors.clear()
	for a in _fading:
		if is_instance_valid(a):
			a.queue_free()
	_fading.clear()


func _figure(fig: String) -> SheetActor:
	var meta: Dictionary = look["figures"][fig]
	var tex := {}
	var rows := {}
	var glows := {}
	var facings: Array = meta["facings"]
	for k in facings.size():
		var f := str(facings[k])
		if pixel:
			# One sheet, a band of rows per facing.
			tex[f] = _tex(fig + ".png")
			rows[f] = k
		else:
			tex[f] = _tex("%s_%s.png" % [fig, f])
			rows[f] = 0
			if bool(meta.get("glow", false)):
				glows[f] = _tex("%s_%s_glow.png" % [fig, f])
	var a := SheetActor.new()
	a.setup(tex, rows, glows, meta, pixel, _glow_mat)
	a._phase = float(_world.get_child_count()) * 1.7
	return a


func _physics_process(delta: float) -> void:
	var move := Vector2.ZERO
	var aim := -1
	if config.get("bot", false):
		bot.decide(sim)
		move = bot.move
		aim = bot.aim
	else:
		# The keys and the sticks say where on the screen; the room may lie at an angle to it.
		move = _screen_move(Input.get_vector("move_left", "move_right", "move_up", "move_down") + _touch.move)
		var shoot := Input.get_vector("arrow_left", "arrow_right", "arrow_up", "arrow_down")
		if shoot.length() < 0.5:
			shoot = Input.get_vector("shoot_left", "shoot_right", "shoot_up", "shoot_down")
		# (the touch stick has its own dead zone: any push it reports strikes)
		if shoot.length() < 0.5 and _touch.aim != Vector2.ZERO:
			shoot = _touch.aim.normalized()
		if shoot.length() < 0.5 and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and not _touch.active:
			shoot = get_local_mouse_position() - (px(sim.player_pos) + Vector2(0, -SHOT_LIFT * unit))
		aim = -1 if shoot.length() < 0.5 else posmod(roundi(to_world(shoot).angle() / (PI / 4.0)), 8)
		# Sound starts on the first input of any kind, as in the game: nothing plays before it
		# (a browser would not let it; the export's audio probe clicks once and listens).
		if _music != null and not _music.live and (_input_seen or move != Vector2.ZERO or aim >= 0):
			_music.start(sim)
			_sfx.live = true
	if _music != null and _music.live:
		_music.follow(sim, delta)
	if sim.player_dead:
		_dead_t += delta
		if _dead_t > 2.6:
			_new_run()
			return
	sim.step(move, aim)
	ticks += 1
	if _sfx != null:
		_sfx.follow(sim)
	# The way on: one of the Core's own doors (style A: the corridor below, the server room above),
	# or the look's own door (style B: the violet one, which is not in the middle of a wall).
	if sim.exit_door >= 0:
		sim.next_room()
		sim.room.door_mask = int(cfg["styles"][style].get("doors", 15))
		room_no += 1
	elif sim.doors_open and look.has("exit") and sim.player_pos.distance_to(Vector2(look["exit"][0], look["exit"][1])) < float(look["exit"][2]):
		sim.start_room(sim.room_index + 1)
		sim.room.door_mask = int(cfg["styles"][style].get("doors", 15))
		room_no += 1
	if sim.room_index != _room_seen:
		if _room_seen >= 0:
			_veil_t = 1.0
		_room_seen = sim.room_index
		_shots.clear()
		_clear_actors()
	_veil_t = maxf(_veil_t - delta * 2.2, 0.0)
	_veil.color.a = _veil_t
	if _door_glow != null:
		_door_glow.modulate.a = (0.42 if sim.doors_open else 0.24) + 0.1 * sin(ticks * 0.05)
	_sync_hero(move, aim)
	_sync_enemies()
	_shots.follow(sim)
	_shake = maxf(_shake - delta * 5.0, 0.0)
	var amp := _shake * 5.0 * unit
	position = Vector2(sin(ticks * 1.9), cos(ticks * 2.3)) * amp
	if pixel:
		position = position.round()
	_marks.queue_redraw()
	_shots.queue_redraw()
	_hud.queue_redraw()
	# `--record=<folder>` (with `--fixed-fps 60`): every third tick as a picture, for a clip of the
	# look at its own size (the movie writer only knows the game's 480x270).
	if config.has("record"):
		if ticks % 3 == 0:
			_record.call_deferred("%s/f%05d.png" % [str(config["record"]), ticks / 3], ticks >= int(config.get("frames", 300)))
	if config.has("screenshot") and ticks == int(config.get("frames", 300)):
		_capture.call_deferred(str(config["screenshot"]))


func _input(event: InputEvent) -> void:
	if (event is InputEventKey or event is InputEventMouseButton or event is InputEventScreenTouch or event is InputEventJoypadButton) and event.is_pressed():
		_input_seen = true


func _process(delta: float) -> void:
	_fps_t += delta
	if _fps_t >= 0.5:
		_fps_t = 0.0
		# For a measurement from outside (a browser probe): the frame rate and how far the fight is.
		if _web != null:
			_web.sliceFps = int(Engine.get_frames_per_second())
			_web.sliceTicks = ticks


## What the player pushes on the screen as a direction in the room, as hard as pushed.
func _screen_move(v: Vector2) -> Vector2:
	if v.length() < 0.01:
		return Vector2.ZERO
	return to_world(v).normalized() * minf(v.length(), 1.0)


func _sync_hero(move: Vector2, aim: int) -> void:
	var at := feet_px(sim.player_pos)
	_hero.position = at
	_hero.self_modulate = Color.WHITE
	var a := _hero.modulate.a
	_hero.modulate = light_at(at)
	_hero.modulate.a = a
	# He looks where he strikes, else where he walks.
	if aim >= 0:
		_aim_screen = to_screen(DIRS8[aim])
		_hero.look(_aim_screen)
	elif move.length() > 0.2:
		_hero.look(to_screen(move))
	if sim.player_dead:
		if _dead_t == 0.0:
			_hero.once("hit", 0.5, true)
		return
	var speed := sim.player_vel.length() if sim.player_vel.length() > 1.0 else move.length() * sim.stats.get_stat("moveSpeed")
	if move.length() > 0.15:
		_hero.base("walk", clampf(speed / STRIDE_SPEED, 0.7, 1.9))
	else:
		_hero.base("idle")
	if sim.hits_taken > _hits:
		_hero.once("hit")
		_hero.flash()
		_shake = 1.0
	elif (sim.ev_fired > 0 or not sim.ev_swings.is_empty()) and not _hero.busy():
		_hero.once("attack", 1.2)
	_hits = sim.hits_taken
	# Untouchable for a moment after a hit: the figure blinks.
	_hero.modulate.a = 0.55 if sim.player_iframes > 0.0 and (ticks / 4) % 2 == 0 else 1.0


func _sync_enemies() -> void:
	var en := sim.enemies
	var seen := {}
	for e in en.count:
		if en.alive[e] == 0:
			continue
		var id := en.id[e]
		var t := en.type[e]
		seen[id] = true
		var at := feet_px(en.pos[e])
		var a: SheetActor = _actors.get(id)
		if a == null:
			a = _figure(str(_figure_of.get(t, "klant")))
			a.position = at
			a.set_meta("at", en.pos[e])
			a.set_meta("type", t)
			a.look(to_screen(sim.player_pos - en.pos[e]))
			_world.add_child(a)
			_actors[id] = a
			_shots.puff(at + Vector2(0, -a.height * 0.5), Color("#6B3FD8"), 10)
		var was: Vector2 = a.get_meta("at")
		var step := en.pos[e] - was
		a.set_meta("at", en.pos[e])
		a.position = at
		a.modulate = light_at(at)
		var speed := step.length() * CoreSim.TICKS_PER_SECOND
		# A colleague looks where it walks; standing or striking, at the hero.
		if speed > 20.0 and not a.busy():
			a.look(to_screen(step))
		elif speed < 6.0 or a.busy():
			a.look(to_screen(sim.player_pos - en.pos[e]))
		if speed > 12.0:
			a.base("walk", clampf(speed / STRIDE_SPEED, 0.6, 2.4))
		else:
			a.base("idle")
		if en.hurt_tick[e] == sim.tick:
			a.flash()
			if not a.busy():
				a.once("hit")
	for ev in sim.ev_tells:
		var a: SheetActor = _actors.get(int(ev[3]))
		if a != null:
			var secs := 0.5
			var atks: Array = sim.enemy_defs[int(ev[0])].get("attacks", [])
			if int(ev[4]) >= 0 and int(ev[4]) < atks.size():
				secs = float(atks[int(ev[4])].get("windup", 0.5))
			a.windup(secs)
			a.set_meta("wind", true)
			_shots.tell(int(ev[3]), secs, str(ev[2]))
	for ev in sim.ev_strikes:
		# A strike names the type and the place: the colleague of that type nearest to it.
		var best: SheetActor = null
		var best_d := 60.0
		for id in _actors:
			var a: SheetActor = _actors[id]
			if int(a.get_meta("type")) != int(ev[0]):
				continue
			var d := (a.get_meta("at") as Vector2).distance_to(ev[1])
			if d < best_d:
				best_d = d
				best = a
		if best != null:
			best.strike()
	# A colleague that is gone was freed: what held it leaves as sparks, the colleague stands
	# dazed for a moment and is gone.
	for id in _actors.keys():
		if seen.has(id):
			continue
		var a: SheetActor = _actors[id]
		_actors.erase(id)
		a.once("freed", 1.0, true)
		a.fade(0.9)
		_fading = _fading.filter(func(x): return is_instance_valid(x))
		_fading.append(a)
		freed += 1
		_shots.puff(a.position + Vector2(0, -a.height * 0.6), Color("#2DE2C4"), 14)
		_shots.puff(a.position + Vector2(0, -a.height * 0.4), Color("#B58CFF"), 10)


func _record(path: String, last: bool) -> void:
	await RenderingServer.frame_post_draw
	if not is_inside_tree():
		return
	get_viewport().get_texture().get_image().save_png(path)
	if last:
		get_tree().quit()


func _capture(path: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if pixel:
		img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png(path)
	print("slice screenshot saved: %s (style %s, tick %d, %d enemies, %d fps)" % [path, style, sim.tick, sim.enemies.alive_count(), int(Engine.get_frames_per_second())])
	get_tree().quit()
