class_name StyleSlice
extends Node2D
## The style slices (docs/plans/art-overhaul.md; Mark, 28 Dec 2026: "Kun je van beide 1 level maken
## en previewen?"): one office room of the Core, playable, drawn in one of two looks.
##   a  unified pixel art on the 480x270 grid (sheets, 32 colours, eight-frame walks)
##   b  illustrated 2D at 960x540 and up (painted parts on a bone rig, smooth at any size)
## The room, the three colleagues, the weapon and the seed are the same in both: the Core runs the
## fight (CoreSim in endless mode with the slice's one template) and this scene only draws it. The
## game itself is untouched: the slice opens only on `--style=a|b` (after `--`), on the Web with
## `?style=a|b`, or in a preview build whose preview.cfg names a style (game/start_params.gd).
##
## Data: themes/b_helpdesk/slice/ (slice.json: the room and the two looks; anims.json: the clips;
## a/, b/: the art, built by art/slices/build.py from generated sheets, art/slices/PROVENANCE.md).

const DIR := "slice/"
const DIRS8: Array[Vector2] = [Vector2(1, 0), Vector2(1, 1), Vector2(0, 1), Vector2(-1, 1), Vector2(-1, 0), Vector2(-1, -1), Vector2(0, -1), Vector2(1, -1)]
## Screen pixels a second (at 960x540) a walk clip covers at rate 1: the stride the clip draws.
const STRIDE_SPEED := 128.0
## The Core's positions are body centres: the soles are FEET world units below (the hurtboxes'
## `down`), and a body is hit from there up to about 68 units. A slice's figure is taller on
## screen than that band, so the shots are drawn SHOT_LIFT pixels (at 960x540) above their floor
## point: what hits, hits between the thighs and the neck.
const FEET := 16.0
const SHOT_LIFT := 30.0
const SHOT_NAMES := {"circle": "orb", "diamond": "diamond", "arrow": "plane", "star": "star", "card": "ticket"}

var style := "b"
var config := {}
var pack: ThemePack
var sim: CoreSim
var bot := SimBot.new()
var cfg := {}
var look := {}
var anims := {}
var sheets := {}
var props := {}
## This look's pixels per pixel at 960x540 (a: 0.5, b: 1).
var unit := 1.0
## Where RoomLayout.INNER lies on this look's screen.
var floor_rect := Rect2()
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
var _hero_light: Sprite2D
var _lights: SliceLight
var _actors := {}
var _figure_of := {}
var _types: Array[int] = []
var _prop_nodes: Array = []
var _room_seen := -1
var _hits := 0
var _dead_t := 0.0
var _shake := 0.0
var _started_at := 0
var _sfx: SfxPlayer
var _music: MusicPlayer
var _glow_tex: Texture2D
var _fps_t := 0.0
var _hero_face := 1
var _window_was: Array = []
var _input_seen := false
var _glows: Node2D
var _web: JavaScriptObject
var _rigs := {}
var _fading: Array = []
var _glow_mat: CanvasItemMaterial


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
	anims = _json("anims.json")
	props = _json("props.json").get(style, {})
	look = cfg["styles"][style]
	pixel = style == "a"
	unit = float(look["unit"])
	var f: Array = look["floor"]
	floor_rect = Rect2(f[0], f[1], f[2], f[3])
	if pixel:
		sheets = _json("a/sheets.json")
	else:
		# Style B is drawn for any window: the canvas itself scales (the game's own 480x270
		# viewport stays as it is for style A and for the game; _exit_tree puts it back).
		var win := get_window()
		_window_was = [win.content_scale_mode, win.content_scale_aspect, win.content_scale_stretch, win.content_scale_size,
			get_viewport().snap_2d_transforms_to_pixel, get_viewport().canvas_item_default_texture_filter]
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
		win.content_scale_stretch = Window.CONTENT_SCALE_STRETCH_FRACTIONAL
		win.content_scale_size = Vector2i(int(look["size"][0]), int(look["size"][1]))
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
	var inner := Rect2(RoomLayout.INNER)
	var p := floor_rect.position + (world - inner.position) / inner.size * floor_rect.size
	return p.round() if pixel else p


func scale_x() -> float:
	return floor_rect.size.x / float(RoomLayout.INNER.size.x)


func _build() -> void:
	_room = Sprite2D.new()
	_room.texture = _tex(str(look["room"]).get_file())
	_room.centered = false
	var size := Vector2(look["size"][0], look["size"][1])
	_room.scale = size / _room.texture.get_size()
	_room.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if pixel else CanvasItem.TEXTURE_FILTER_LINEAR
	add_child(_room)
	_marks = SliceMarks.new()
	_marks.slice = self
	add_child(_marks)
	_world = Node2D.new()
	_world.y_sort_enabled = true
	add_child(_world)
	# The light (game/slice/slice_light.gd): a dim room, warm pools under the lamps, the violet
	# door, a soft light on the hero, the screens and every shot; multiplied over the room and the
	# figures. In style A it falls off in hard bands, as the pixels do. Above it, unlit: the
	# screens' glow, the shots, the HUD.
	# (`?light=0`, `--no-light`: without it, the painted room as it is)
	if not config.get("no_light", false):
		_lights = SliceLight.new()
		_lights.slice = self
		add_child(_lights)
		_lights.setup(size, Color(str(look["ambient"])), int(look.get("bands", 0)), _glow_tex)
		for l in look["lights"]:
			_lights.add(Vector2(l[0], l[1]) * unit, float(l[2]) * unit, Color(str(l[3])), float(l[4]))
		_hero_light = _lights.add(Vector2.ZERO, 130.0 * unit, Color("#FFF1DC"), 0.5)
	_glows = Node2D.new()
	add_child(_glows)
	_glow_mat = CanvasItemMaterial.new()
	_glow_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_glow_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	# A lamp's pool also glows a little (the light itself can only bring the painting back to
	# what was painted, never past it).
	var bloom := float(look.get("bloom", 0.0))
	if bloom > 0.0 and _lights != null:
		for l in look["lights"]:
			var g := Sprite2D.new()
			g.texture = _glow_tex
			g.material = _glow_mat
			g.modulate = Color(Color(str(l[3])), bloom * float(l[4]))
			g.position = Vector2(l[0], l[1]) * unit
			g.scale = Vector2(float(l[2]), float(l[2]) * 0.7) * unit / (_glow_tex.get_width() * 0.5)
			_glows.add_child(g)
	_shots = SliceShots.new()
	_shots.slice = self
	add_child(_shots)
	var layer := CanvasLayer.new()
	add_child(layer)
	_hud = SliceHud.new()
	_hud.slice = self
	if not config.get("no_settings", false):
		_hud.badge = SliceHud.badge_text(style, FileAccess.file_exists(StartParams.PREVIEW_PATH), StartParams.preview_build(StartParams.preview_text()))
	_hud.size = size
	layer.add_child(_hud)
	_touch = SliceTouch.new()
	_touch.slice = self
	_touch.size = size
	layer.add_child(_touch)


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
		"wave_sizes": cfg["waves"], "room_templates": [cfg["template"]], "god_mode": config.get("god_mode", false), "floor": false})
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
	_clear_actors()
	if _hero != null:
		_hero.queue_free()
	_hero = _figure("hero")
	_hero.position = px(sim.player_pos + Vector2(0, FEET))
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


func _figure(fig: String) -> Node2D:
	if pixel:
		var a := SheetActor.new()
		a.setup(_tex(fig + ".png"), sheets["figures"][fig], Vector2i(sheets["cell"][0], sheets["cell"][1]), Vector2i(sheets["foot"][0], sheets["foot"][1]))
		return a
	var r := RigActor.new()
	r.glow_tex = _glow_tex
	r.glow_mat = _glow_mat
	if not _rigs.has(fig):
		_rigs[fig] = _json("b/%s.json" % fig)
	r.setup(_rigs[fig], anims, fig, func(part: String) -> Texture2D: return _tex("%s/%s.png" % [fig, part]))
	var s := float(look.get("figure_scale", 1.0))
	r.scale = Vector2(s, s)
	return r


## The room's furniture as props, when the Core has made a new room.
func _build_props() -> void:
	for n in _prop_nodes:
		n.queue_free()
	_prop_nodes.clear()
	var room := sim.room
	var tpl: Array = cfg["template"]["obstacles"]
	for k in room.obstacles.size():
		var box := room.obstacles[k]
		var kind := ""
		if k < room.template_obstacles and k < tpl.size():
			kind = str(tpl[k].get("prop", ""))
		else:
			kind = str(cfg["wall_desks"].get(str(box.size.x), "desk"))
		if not props.has(kind):
			continue
		var s := Sprite2D.new()
		s.texture = _tex("props/%s.png" % kind)
		s.centered = false
		var w := float(props[kind][0]) * unit
		var k_scale := w / s.texture.get_width()
		if not pixel:
			k_scale *= scale_x()
		s.scale = Vector2(k_scale, k_scale)
		s.offset = Vector2(-s.texture.get_width() * 0.5, -s.texture.get_height())
		s.flip_h = room.mirrored and k < room.template_obstacles
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if pixel else CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		s.position = px(Vector2(box.get_center().x, box.end.y))
		_world.add_child(s)
		_prop_nodes.append(s)
		# A screen glows and lights its desk.
		# (On the pixel grid only the banded light: a smooth glow over it would not be pixel art.)
		if kind in ["desk", "desk_long", "trolley"] and _lights != null and pixel:
			_prop_nodes.append(_lights.add(s.position + Vector2(0, -s.texture.get_height() * k_scale * 0.62), 80.0 * unit, Color("#7FF3F0"), 0.45))
		elif kind in ["desk", "desk_long", "trolley"]:
			var g := Sprite2D.new()
			g.texture = _glow_tex
			g.material = _glow_mat
			g.modulate = Color(Color("#7FF3F0"), 0.3)
			var r := 62.0 * unit
			g.scale = Vector2(r, r * 0.8) / (_glow_tex.get_width() * 0.5)
			g.position = s.position + Vector2(0, -s.texture.get_height() * k_scale * 0.62)
			g.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if pixel else CanvasItem.TEXTURE_FILTER_LINEAR
			_glows.add_child(g)
			_prop_nodes.append(g)
			if _lights != null:
				_prop_nodes.append(_lights.add(g.position, 80.0 * unit, Color("#7FF3F0"), 0.32))


func _physics_process(delta: float) -> void:
	var move := Vector2.ZERO
	var aim := -1
	if config.get("bot", false):
		bot.decide(sim)
		move = bot.move
		aim = bot.aim
	else:
		move = Input.get_vector("move_left", "move_right", "move_up", "move_down") + _touch.move
		var shoot := Input.get_vector("arrow_left", "arrow_right", "arrow_up", "arrow_down")
		if shoot.length() < 0.5:
			shoot = Input.get_vector("shoot_left", "shoot_right", "shoot_up", "shoot_down")
		# (the touch stick has its own dead zone: any push it reports strikes)
		if shoot.length() < 0.5 and _touch.aim != Vector2.ZERO:
			shoot = _touch.aim.normalized()
		if shoot.length() < 0.5 and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and not _touch.active:
			shoot = get_local_mouse_position() - (px(sim.player_pos) + Vector2(0, -SHOT_LIFT * unit))
		aim = -1 if shoot.length() < 0.5 else posmod(roundi(shoot.angle() / (PI / 4.0)), 8)
		move = move.limit_length(1.0)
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
	if sim.exit_door >= 0:
		sim.next_room()
		room_no += 1
	if sim.room_index != _room_seen:
		_room_seen = sim.room_index
		_build_props()
		_shots.clear()
		_clear_actors()
	_sync_hero(move, aim)
	_sync_enemies()
	_shots.follow(sim)
	if _lights != null:
		_lights.follow()
	_shake = maxf(_shake - delta * 5.0, 0.0)
	var amp := _shake * 5.0 * unit
	position = Vector2(sin(ticks * 1.9), cos(ticks * 2.3)) * amp
	if pixel:
		position = position.round()
	_marks.queue_redraw()
	_shots.queue_redraw()
	_hud.queue_redraw()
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


func _sync_hero(move: Vector2, aim: int) -> void:
	var at := px(sim.player_pos + Vector2(0, FEET))
	_hero.position = at
	if _hero_light != null:
		_hero_light.position = at + Vector2(0, -40.0 * unit)
	if aim >= 0 and absf(DIRS8[aim].x) > 0.1:
		_hero_face = 1 if DIRS8[aim].x > 0.0 else -1
	elif aim < 0 and absf(move.x) > 0.2:
		_hero_face = 1 if move.x > 0.0 else -1
	_hero.facing = _hero_face
	if sim.player_dead:
		if _dead_t == 0.0:
			_hero.once("freed", 1.0, true)
		return
	var speed := sim.player_vel.length() if sim.player_vel.length() > 1.0 else move.length() * sim.stats.get_stat("moveSpeed")
	if move.length() > 0.15:
		_hero.base("walk", clampf(speed * scale_x() / (STRIDE_SPEED * unit), 0.7, 1.9))
	else:
		_hero.base("idle")
	if sim.hits_taken > _hits:
		_hero.once("hit")
		_hero.flash()
		_shake = 1.0
	elif (sim.ev_fired > 0 or not sim.ev_swings.is_empty()) and not _hero.busy():
		_hero.once("attack", 1.5)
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
		var at := px(en.pos[e] + Vector2(0, FEET))
		var a: Node2D = _actors.get(id)
		if a == null:
			a = _figure(str(_figure_of.get(t, "klant")))
			a.position = at
			a.set_meta("at", en.pos[e])
			a.set_meta("type", t)
			_world.add_child(a)
			_actors[id] = a
			_shots.puff(at + Vector2(0, -a.height * 0.5 * (1.0 if pixel else a.scale.y)), Color("#6B3FD8"), 10)
		var was: Vector2 = a.get_meta("at")
		var step := en.pos[e] - was
		a.set_meta("at", en.pos[e])
		a.position = at
		var to_hero := sim.player_pos.x - en.pos[e].x
		if absf(step.x) > 0.25:
			a.facing = 1 if step.x > 0.0 else -1
		elif step.length() < 0.1 and absf(to_hero) > 6.0:
			a.facing = 1 if to_hero > 0.0 else -1
		var speed := step.length() * CoreSim.TICKS_PER_SECOND
		if speed > 12.0:
			a.base("walk", clampf(speed * scale_x() / (STRIDE_SPEED * unit), 0.6, 2.4))
		else:
			a.base("idle")
		if en.hurt_tick[e] == sim.tick:
			a.flash()
			if not a.busy():
				a.once("hit")
	for ev in sim.ev_tells:
		var a: Node2D = _actors.get(int(ev[3]))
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
		var best: Node2D = null
		var best_d := 60.0
		for id in _actors:
			var a: Node2D = _actors[id]
			if int(a.get_meta("type")) != int(ev[0]):
				continue
			var d := (a.get_meta("at") as Vector2).distance_to(ev[1])
			if d < best_d:
				best_d = d
				best = a
		if best != null:
			best.strike()
	# A colleague that is gone was freed: it falls back, the thing that held it leaves as sparks.
	for id in _actors.keys():
		if seen.has(id):
			continue
		var a: Node2D = _actors[id]
		_actors.erase(id)
		a.once("freed", 1.0, true)
		a.fade(0.75)
		_fading = _fading.filter(func(x): return is_instance_valid(x))
		_fading.append(a)
		freed += 1
		var h: float = a.height * (1.0 if pixel else a.scale.y)
		_shots.puff(a.position + Vector2(0, -h * 0.6), Color("#2DE2C4"), 14)
		_shots.puff(a.position + Vector2(0, -h * 0.4), Color("#B58CFF"), 10)


func _capture(path: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if pixel:
		img.resize(img.get_width() * 4, img.get_height() * 4, Image.INTERPOLATE_NEAREST)
	img.save_png(path)
	print("slice screenshot saved: %s (style %s, tick %d, %d enemies, %d fps)" % [path, style, sim.tick, sim.enemies.alive_count(), int(Engine.get_frames_per_second())])
	get_tree().quit()
