extends Node2D
## M1 game scene: one room of the Core with Theme B's data and art. Twin-stick input (WASD or
## the left stick to move; arrows, the right stick or the mouse to shoot in 8 directions) feeds
## CoreSim one fixed tick per physics frame; this script only reads its arrays to draw.
##
## Command line (after `--`): --seed=XXXXXXXX --items=id,id,... --bot --locale=nl|en
## --waves=5,6 --god --frames=N --screenshot=path.png (render N ticks with the bot, save a frame at 2x, quit).
## `config` can be set by a test before the node enters the tree instead.

const THEME_ID := "b_helpdesk"
const UI_STRINGS := "res://game/i18n/ui.csv"
const WAVES := [6, 8]
const RESTART_SECONDS := 2.0

var config := {}
var pack: ThemePack
var sim: CoreSim
var bot := SimBot.new()
var held: Array[ItemDef] = []
var pal := {}
var ticks := 0
var tick_ms := 0.0

var _room_view: Node2D
var _shots: ProjectileLayer
var _trails: ProjectileLayer
var _enemy_root: Node2D
var _enemy_sprites: Array[Sprite2D] = []
var _enemy_textures: Array[Texture2D] = []
var _fx: Node2D
var _eshot_layers: Array[ProjectileLayer] = []
var _eshot_orient: Array[String] = []
var _player: Sprite2D
var _hitbox: Node2D
var _hud: Control
var _atlas_cache := {}
var _skin_key := ""
var _skin_orient := "velocity"
var _laser_offset := 0.0
var _trail_on := false
var _loot_given := false
var _dead_time := 0.0
var _seed := ""


func _ready() -> void:
	if config.is_empty():
		config = _parse_args(OS.get_cmdline_user_args())
	# The OS language (NL or EN), English for anything else; --locale= overrides.
	var lang := OS.get_locale_language()
	TranslationServer.set_locale(config.get("locale", lang if lang in ["nl", "en"] else "en"))
	StringTables.install(UI_STRINGS)
	_setup_input()
	pack = ThemePack.open(THEME_ID)
	for e in pack.errors:
		push_warning("theme data: " + e)
	for key in pack.meta.get("palette", {}):
		pal[key] = Color(pack.meta["palette"][key])
	_build_nodes()
	_prebuild_atlases()
	_seed = config.get("seed", RngStreams.code_from_entropy(Time.get_ticks_usec()))
	_new_run(_seed)
	if not pack.errors.is_empty():
		_hud.toast(tr("UI_THEME_ERRORS") % pack.errors.size())


func _new_run(seed_code: String) -> void:
	held.clear()
	sim = CoreSim.new({"seed": seed_code, "items": held, "enemy_defs": pack.enemy_defs(), "wave_sizes": config.get("waves", WAVES),
		"god_mode": config.get("god_mode", false)})
	_loot_given = false
	_dead_time = 0.0
	for n in [_room_view, _fx, _hitbox, _hud]:
		n.sim = sim
	_room_view._room_index = -1
	# Items from the command line, also after a restart.
	for id in config.get("items", []):
		var it := pack.item(id)
		if it != null:
			held.append(it)
	sim.set_items(held)
	sim.player_hp = sim.stats.get_stat("health")
	_apply_look()


## Builds every skin's rotation atlas up front (GDScript rotation takes 50-100 ms per skin, a
## visible hitch if it happened at pickup).
func _prebuild_atlases() -> void:
	for it in pack.items:
		var ps := it.projectile_sprite()
		if not ps.is_empty() and not ps.get("fits", []).has("laser"):
			_atlas(ps["skin"], ps.get("orient", "velocity") != "fixed")
	var defaults: Dictionary = pack.meta["projectileDefaults"]
	for mode in defaults:
		if mode != "laser":
			_atlas(defaults[mode], true)
	for tr_name in pack.meta.get("trails", {}):
		_atlas(pack.meta["trails"][tr_name], true)


func _build_nodes() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_room_view = preload("res://game/room_view.gd").new()
	_room_view.pal = pal
	add_child(_room_view)
	_trails = ProjectileLayer.new()
	add_child(_trails)
	_shots = ProjectileLayer.new()
	add_child(_shots)
	_enemy_root = Node2D.new()
	add_child(_enemy_root)
	for def in pack.enemy_defs():
		_enemy_textures.append(pack.texture(def["sprite"]))
	for k in EnemyPool.MAX:
		var s := Sprite2D.new()
		s.visible = false
		_enemy_root.add_child(s)
		_enemy_sprites.append(s)
	_fx = preload("res://game/fx_view.gd").new()
	_fx.pal = pal
	var status_colors: Array[Color] = []
	var sc: Dictionary = pack.meta.get("statusColors", {})
	for id in StatusTable.CORE_IDS:
		status_colors.append(pal.get(sc.get(id, "paper"), Color.WHITE))
	_fx.status_colors = status_colors
	add_child(_fx)
	var shots: Dictionary = pack.meta.get("enemyShots", {})
	# A shape the theme does not draw falls back to its first enemy-shot sprite.
	var fallback: Dictionary = shots.values()[0] if not shots.is_empty() else {"sprite": pack.meta["projectileDefaults"]["bullet"], "orient": "fixed"}
	for shape in EnemyShotPool.SHAPES:
		var spec: Dictionary = shots.get(shape, fallback)
		var layer := ProjectileLayer.new()
		var orient: String = spec.get("orient", "fixed")
		layer.setup(_atlas(spec["sprite"], orient != "fixed"), EnemyShotPool.MAX)
		add_child(layer)
		_eshot_layers.append(layer)
		_eshot_orient.append(orient)
	_player = Sprite2D.new()
	_player.texture = pack.texture(pack.meta["player"]["sprite"])
	add_child(_player)
	_hud = preload("res://game/hud.gd").new()
	_hud.pal = pal
	add_child(_hud)
	# The hitbox is drawn last, on top of everything including HUD text (style guide §3 rule 1).
	_hitbox = preload("res://game/hitbox_view.gd").new()
	_hitbox.pal = pal
	add_child(_hitbox)


func _atlas(rel: String, rotate: bool, beam_length: int = 0, tint: Color = Color.WHITE) -> SpriteAtlas:
	var key := "%s|%s|%d|%s" % [rel, rotate, beam_length, tint.to_html()]
	if not _atlas_cache.has(key):
		var img := pack.texture(rel).get_image()
		if beam_length > 0:
			img = SpriteAtlas.stretch_beam(img, beam_length)
		if tint != Color.WHITE:
			img = SpriteAtlas.tinted(img, tint, pal.get("player-shot", Color(0.66, 0.94, 1.0)))
		_atlas_cache[key] = SpriteAtlas.build(img, rotate)
	return _atlas_cache[key]


## The projectile look from the build (style guide §4.3): skin, orientation, trail, tint.
func _apply_look() -> void:
	if sim == null or _shots == null:
		return
	var b := sim.build
	var rel := ""
	if b.skin.has("item"):
		rel = b.skin["skin"]
		_skin_orient = b.skin.get("orient", "velocity")
	else:
		rel = pack.meta["projectileDefaults"].get(b.render_mode, pack.meta["projectileDefaults"]["bullet"])
		_skin_orient = "velocity"
	var beam_len := 0
	if b.render_mode == "laser":
		for m in b.shape_sources:
			if m.id == "laser":
				beam_len = maxi(beam_len, int(m.params["length"]))
	_laser_offset = beam_len / 2.0
	# projectileTint only tints the theme default skin and the beam, never the rim and never an
	# object skin (style guide §4.2); highest quality wins, ties to the item picked up last.
	var tint := Color.WHITE
	if not b.skin.has("item") or b.render_mode == "laser":
		var best_q := -1
		for it in b.items:
			var t = it.visual.get("projectileTint", null)
			if t is String and it.quality >= best_q:
				best_q = it.quality
				tint = Color(t)
	var key := "%s|%d|%s|%s|%s" % [rel, beam_len, _skin_orient, b.trail, tint.to_html()]
	if key == _skin_key:
		return
	_skin_key = key
	_shots.setup(_atlas(rel, _skin_orient != "fixed", beam_len, tint), ProjectileManager.MAX_ACTIVE, 0.75)
	_trail_on = not b.trail.is_empty() and pack.meta.get("trails", {}).has(b.trail)
	if _trail_on:
		_trails.setup(_atlas(pack.meta["trails"][b.trail], true), ProjectileManager.MAX_ACTIVE, 0.75)
	_trails.visible = _trail_on


func _physics_process(_delta: float) -> void:
	var move := Vector2.ZERO
	var aim := -1
	if config.get("bot", false):
		bot.decide(sim)
		move = bot.move
		aim = bot.aim
	else:
		move = Input.get_vector("move_left", "move_right", "move_up", "move_down")
		aim = _read_aim()
	var t0 := Time.get_ticks_usec()
	sim.step(move, aim)
	tick_ms = lerpf(tick_ms, (Time.get_ticks_usec() - t0) / 1000.0, 0.1)
	ticks += 1
	_after_step()
	_render()
	if config.has("screenshot") and ticks == int(config.get("frames", 300)):
		_capture.call_deferred(config["screenshot"])


func _after_step() -> void:
	if sim.doors_open and not _loot_given:
		_loot_given = true
		_grant_item()
	if sim.exit_door >= 0:
		sim.next_room()
		_loot_given = false
	if sim.player_dead:
		_dead_time += CoreSim.DT
		if _dead_time >= RESTART_SECONDS:
			_new_run(_seed)
		elif _dead_time <= CoreSim.DT:
			_hud.toast(tr("UI_DOWN"))


func _grant_item() -> void:
	var held_ids := []
	for it in held:
		held_ids.append(it.id)
	var it := LootTable.draw(sim.rng.loot, pack.items, "treasure", held_ids)
	if it == null:
		return
	held.append(it)
	sim.set_items(held)
	_apply_look()
	_hud.toast(tr("UI_NEW_ITEM") % tr(it.name))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_I:
				_grant_item()
			KEY_R:
				_seed = RngStreams.code_from_entropy(Time.get_ticks_usec())
				_new_run(_seed)
			KEY_F3:
				_hud.show_debug = not _hud.show_debug
			KEY_F11:
				var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)


func _read_aim() -> int:
	var v := Vector2.ZERO
	v.x = Input.get_action_strength("shoot_right") - Input.get_action_strength("shoot_left")
	v.y = Input.get_action_strength("shoot_down") - Input.get_action_strength("shoot_up")
	if v.length() < 0.5 and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		v = get_global_mouse_position() - sim.player_pos
	if v.length() < 0.5:
		return -1
	return posmod(roundi(v.angle() / (PI / 4.0)), 8)


func _render() -> void:
	_room_view.refresh_if_needed()
	var pm := sim.proj
	_shots.begin()
	_trails.begin()
	for i in pm.count:
		var v: Vector2 = pm.vel[i]
		var dir := v.normalized() if v.length_squared() > 0.0001 else pm.dir0[i]
		var frame := 0
		match _skin_orient:
			"velocity":
				frame = SpriteAtlas.frame_for(dir)
			"spin":
				frame = int(pm.age[i] * 32.0) % SpriteAtlas.FRAMES
			"tumble":
				frame = (SpriteAtlas.frame_for(pm.dir0[i]) + 4 * pm.bounces[i]) % SpriteAtlas.FRAMES
		var scale_ := 2 if pm.flags[i] & ProjectileManager.F_MERGED else 1
		var at: Vector2 = pm.pos[i]
		if pm.length[i] > 0.0:
			at -= dir * _laser_offset
		_shots.put(at, frame, scale_)
		if _trail_on:
			_trails.put(at - dir * 14.0 * scale_, SpriteAtlas.frame_for(dir), scale_)
	_shots.finish()
	_trails.finish()
	var en := sim.enemies
	for k in _enemy_sprites.size():
		var s := _enemy_sprites[k]
		if k >= en.count or en.alive[k] == 0:
			s.visible = false
			continue
		s.visible = true
		s.texture = _enemy_textures[en.type[k]]
		var tex_h: int = s.texture.get_height()
		s.position = (en.pos[k] + Vector2(0, -tex_h / 2.0 + en.radius[k])).round()
		s.flip_h = sim.player_pos.x < en.pos[k].x
		s.modulate = Color(1.8, 1.8, 1.8) if sim.tick - en.hurt_tick[k] < 3 else Color.WHITE
	for layer in _eshot_layers:
		layer.begin()
	var es := sim.eshots
	for i in es.count:
		var sh: int = es.shape[i]
		var frame := 0
		match _eshot_orient[sh]:
			"velocity":
				frame = SpriteAtlas.frame_for(es.vel[i])
			"velocity4":
				# Right angles only: the pre-rendered right-angle frames are exact pixel copies,
				# so 1-pixel details (the bad ticket's torn ends) always survive.
				frame = (int(round(SpriteAtlas.frame_for(es.vel[i]) / 4.0)) * 4) % SpriteAtlas.FRAMES
		_eshot_layers[sh].put(es.pos[i], frame)
	for layer in _eshot_layers:
		layer.finish()
	_player.position = (sim.player_pos + Vector2(0, -6)).round()
	_player.visible = sim.player_iframes <= 0.0 or int(sim.player_iframes * 20.0) % 2 == 0
	_fx.ingest()
	_fx.advance(CoreSim.DT)
	_hitbox.queue_redraw()
	var names := PackedStringArray()
	var counted := {}
	for it in held:
		counted[it.id] = counted.get(it.id, 0) + 1
	for it in held:
		if counted.has(it.id):
			var n: int = counted[it.id]
			names.append(tr(it.name) if n == 1 else tr("UI_ITEM_COPIES") % [tr(it.name), n])
			counted.erase(it.id)
	_hud.tick_ms = tick_ms
	_hud.update_hud(CoreSim.DT, names)


func _capture(path: String) -> void:
	# The invulnerability blink may hide the player sprite on the captured tick; a screenshot
	# shows the player (the hitbox is drawn either way).
	_player.visible = true
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.resize(img.get_width() * 2, img.get_height() * 2, Image.INTERPOLATE_NEAREST)
	img.save_png(path)
	print("screenshot saved: %s (tick %d, %d projectiles, %d enemies, modules: %s)" % [
		path, sim.tick, sim.proj.count, sim.enemies.alive_count(), ", ".join(sim.build.module_ids())])
	get_tree().quit()


static func _parse_args(args: PackedStringArray) -> Dictionary:
	var c := {}
	for a in args:
		if a == "--bot":
			c["bot"] = true
		elif a == "--god":
			c["god_mode"] = true
		elif a.begins_with("--seed="):
			c["seed"] = RngStreams.normalize(a.substr(7))
		elif a.begins_with("--items="):
			c["items"] = a.substr(8).split(",", false)
		elif a.begins_with("--locale="):
			c["locale"] = a.substr(9)
		elif a.begins_with("--waves="):
			c["waves"] = Array(a.substr(8).split(",", false)).map(func(x): return int(x))
		elif a.begins_with("--frames="):
			c["frames"] = int(a.substr(9))
		elif a.begins_with("--screenshot="):
			c["screenshot"] = a.substr(13)
			c["bot"] = true
	return c


## Twin-stick bindings, made in code so they are readable here (keyboard, mouse, controller).
static func _setup_input() -> void:
	var binds := {
		"move_left": [KEY_A, JOY_AXIS_LEFT_X, -1.0], "move_right": [KEY_D, JOY_AXIS_LEFT_X, 1.0],
		"move_up": [KEY_W, JOY_AXIS_LEFT_Y, -1.0], "move_down": [KEY_S, JOY_AXIS_LEFT_Y, 1.0],
		"shoot_left": [KEY_LEFT, JOY_AXIS_RIGHT_X, -1.0], "shoot_right": [KEY_RIGHT, JOY_AXIS_RIGHT_X, 1.0],
		"shoot_up": [KEY_UP, JOY_AXIS_RIGHT_Y, -1.0], "shoot_down": [KEY_DOWN, JOY_AXIS_RIGHT_Y, 1.0],
	}
	for action in binds:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action, 0.25)
		var key := InputEventKey.new()
		key.physical_keycode = binds[action][0]
		InputMap.action_add_event(action, key)
		var joy := InputEventJoypadMotion.new()
		joy.device = -1
		joy.axis = binds[action][1]
		joy.axis_value = binds[action][2]
		InputMap.action_add_event(action, joy)
