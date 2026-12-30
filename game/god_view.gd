class_name GodView
extends Node2D
## Lore round 3 (Mark, 27 Dec 2026, on the round-2 preview: "Beter, maar mag groter en meer
## eldritch. Azathoth verwacht ik half scherm grootte"): Azathoth himself, about half the screen,
## drawn by game/god.gdshader on one quad (his mass, pseudopods, blind voids, chromatic edge, his
## dancers and phase 3's clamps), and the bending of the space round him (game/floor_warp.gdshader
## on the room view: the floor; his own edge bends in god.gdshader).
## Asleep (phase 1) the dark bulk round Rack 0 breathes slowly, its voids shut; at the burst he
## wakes over a second (voids open, pseudopods reach out, the edge splits into colours, space
## bends); freed he lingers, limp, until the power is cut, then is pulled back into the rack.
## The boss's data `god` {dy: world units from its feet to his centre, rx, ry: his half size in
## pixels}. View only: reads the sim, never changes it. Under the object layer (the heard
## reticle, the piper pools and the power switch stay on top) and every shot and character.

const SIZE := Vector2(460, 300)
const CENTRE := Vector2(230, 150)
const WAKE_TIME := 1.0
## He is drawn into his own small viewport every UPDATE_EVERY frames (30 a second at 60 fps, the
## cadence of hand-drawn pixel animation) and shown from it in between: the shader is the most
## expensive thing on screen, and a phone should not pay for it twice as often as it shows.
const UPDATE_EVERY := 2
## Art pass (lore-q3 section 25): his outline stays on screen. When the camera is low (the player
## in the hall's front half) he is flattened from the top by up to SQUASH_MAX px (an even number: a
## seventh of his height at most), his lower edge (where his bulk blocks walking) staying where it
## is, so the top of his body stays under the HUD band; only his lumps may run under it. The first
## version cleared the whole boss bar and cost him a third of his height for most of the fight
## (the review of #149); the boss bar stands on its own ink plate over him instead.
const HUD_CLEAR := 19.0
const SQUASH_MAX := 24.0
## The margin kept over his radii (0: his lumps and wobble may run under the HUD band).
const LUMP := 0.0

var sim: CoreSim
var pack: ThemePack
## Set by main.gd from the object layer's drain clock (-1: none) and the ending's cinematic.
var drain := -1.0
var drain_time := 2.0
var cinematic := false

var _quad: ColorRect
var _vp: SubViewport
var _shown: Sprite2D
var _frame := 0
## The room view (the hall's floor), whose material bends round him while he is awake.
var floor_node: CanvasItem = null
var _mat: ShaderMaterial
var _warp_mat: ShaderMaterial
var _warp_on := false
var _woke_tick := -1
var _last_hp := -1.0
var _flash := 0
var _seen_burst := false
var _squash := 0.0


## The shader's clock in seconds: the sim's, plus the drain's own from the power-off, when the sim
## stands still (on the sim's clock alone the pull-in's dashes and his writhing froze).
static func clock(tick: int, drain_t: float) -> float:
	return float(tick) * CoreSim.DT + maxf(drain_t, 0.0)


## How many pixels he is flattened by when his unflattened top would show at screen row `top_y`.
static func squash_for(top_y: float) -> float:
	return floorf(clampf(HUD_CLEAR - top_y, 0.0, SQUASH_MAX) / 2.0) * 2.0


func _ready() -> void:
	_vp = SubViewport.new()
	_vp.size = Vector2i(SIZE)
	_vp.transparent_bg = true
	_vp.disable_3d = true
	_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_vp)
	_quad = ColorRect.new()
	_quad.size = SIZE
	_quad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://game/god.gdshader")
	_mat.set_shader_parameter("size", SIZE)
	_mat.set_shader_parameter("centre", CENTRE)
	_quad.material = _mat
	_vp.add_child(_quad)
	_shown = Sprite2D.new()
	_shown.texture = _vp.get_texture()
	_shown.centered = false
	_shown.position = -CENTRE
	_shown.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(_shown)
	_warp_mat = ShaderMaterial.new()
	_warp_mat.shader = preload("res://game/floor_warp.gdshader")
	visible = false


func reset() -> void:
	_woke_tick = -1
	_last_hp = -1.0
	_flash = 0
	_seen_burst = false
	drain = -1.0
	visible = false
	_set_warp(false)


## The floor bends only while he is awake and on screen; otherwise the room view draws plainly.
func _set_warp(on: bool) -> void:
	if on == _warp_on or floor_node == null:
		return
	_warp_on = on
	floor_node.material = _warp_mat if on else null


## The boss's def when it is a god-sized one on this floor ({} otherwise).
func _def() -> Dictionary:
	if sim == null or sim.floor == null or not sim.floor_mode or sim.floor.boss_type < 0:
		return {}
	var d: Dictionary = pack.enemy_defs()[sim.floor.boss_type]
	return d if d.get("god", null) is Dictionary else {}


func is_on() -> bool:
	return not _def().is_empty() and sim.floor.room(sim.room_id).kind == "boss"


func update_view() -> void:
	var def := _def()
	if def.is_empty() or cinematic or sim.floor.room(sim.room_id).kind != "boss":
		visible = false
		_set_warp(false)
		return
	var g: Dictionary = def["god"]
	var e := -1
	for k in sim.enemies.count:
		if sim.enemies.alive[k] != 0 and sim.enemies.rank[k] == 2 and sim.enemies.type[k] == sim.floor.boss_type:
			e = k
			break
	var feet: Vector2
	var awake := 0.0
	var grow := 1.0
	var pull := 0.0
	var tell := 0.0
	var phase := 0
	if e >= 0:
		feet = sim.enemies.pos[e]
		phase = int(sim.enemies.pat_phase[e])
		if phase >= 1 and _woke_tick < 0:
			_woke_tick = sim.tick
		awake = clampf(float(sim.tick - _woke_tick) * CoreSim.DT / WAKE_TIME, 0.0, 1.0) if _woke_tick >= 0 else 0.0
		if sim.enemies.mv_state[e] == EnemyPool.MV_WINDUP:
			tell = 1.0
		var hp: float = sim.enemies.hp[e]
		if _last_hp >= 0.0 and hp < _last_hp - 0.001:
			_flash = 3
		_last_hp = hp
	else:
		# freed: he lingers, limp, while the switch waits; drains back when the power is cut
		if not (sim.finale_on or drain >= 0.0) or _woke_tick < 0:
			visible = false
			_set_warp(false)
			return
		feet = Vector2(def["spawn"][0], def["spawn"][1])
		awake = 0.45
		phase = 2
		if drain >= 0.0:
			# (art pass: a pull-in, not a shrink: he stirs, and streams into the rack; god.gdshader)
			pull = clampf(drain / drain_time, 0.0, 1.0)
			awake = 0.45 + 0.45 * pull
	visible = true
	var dy := float(g.get("dy", -170.0))
	position = GameView.to_screen(feet + Vector2(0.0, dy))
	var radii := Vector2(float(g.get("rx", 150.0)), float(g.get("ry", 88.0)))
	# his body under the HUD band: flattened from the top by what the camera hides of him
	var ry0 := radii.y
	# (code review L7: zoomed, the band hides HUD_CLEAR / vk() of the world's units)
	var top := position.y - GameView.cam.y - radii.y - LUMP
	if GameView.zoom_on:
		top += HUD_CLEAR - HUD_CLEAR / GameView.vk()
	var squash := squash_for(top)
	radii.y -= squash / 2.0
	position.y += squash / 2.0
	# (the rack's middle, 112 world units over its feet, in pixels from his centre)
	var sink := Vector2(0.0, (-112.0 - dy) * GameView.SCALE - squash / 2.0)
	var tsec := clock(sim.tick, drain)
	_mat.set_shader_parameter("t", tsec)
	_mat.set_shader_parameter("radii", radii)
	_mat.set_shader_parameter("awake", awake)
	_mat.set_shader_parameter("grow", grow)
	_mat.set_shader_parameter("pull", pull)
	_mat.set_shader_parameter("sink", sink)
	_mat.set_shader_parameter("vsq", radii.y / maxf(ry0, 1.0))
	_mat.set_shader_parameter("clamped", 1.0 if phase >= 2 and e >= 0 else 0.0)
	_mat.set_shader_parameter("tell", tell)
	_mat.set_shader_parameter("flash", 1.0 if _flash > 0 else 0.0)
	_flash = maxi(_flash - 1, 0)
	# his dancers: the sim's tiles once he is awake (the dashboard tiles before, drawn by the object
	# layer), in pixels from his centre; z: half size, w: a phase of their own
	var dn: Array = []
	if phase >= 1 and e >= 0:
		var k := 0
		for r in sim.tile_rects():
			if k >= 6:
				break
			var c := GameView.to_screen(r.get_center()) - position
			dn.append(Vector4(c.x, c.y, r.size.x * GameView.SCALE * 0.5, float(k) * 1.7))
			k += 1
	while dn.size() < 6:
		dn.append(Vector4(0, 0, 0, 0))
	_mat.set_shader_parameter("dancer_n", mini(sim.tile_rects().size(), 6) if phase >= 1 and e >= 0 else 0)
	_mat.set_shader_parameter("dancers", dn)
	# (a new picture every UPDATE_EVERY frames; the warp and the position follow every frame)
	_frame += 1
	# (and at once when the flattening changes: the picture and its place must change together)
	if _frame % UPDATE_EVERY == 0 or _flash > 0 or pull > 0.0 or squash != _squash:
		_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	_squash = squash
	_set_warp(awake > 0.05)
	if _warp_on:
		# (his centre where the floor is drawn on the screen: the world moves by the camera and the shake)
		var host := get_parent() as Node2D
		_warp_mat.set_shader_parameter("centre", position + (host.position if host != null else Vector2.ZERO))
		_warp_mat.set_shader_parameter("t", tsec)
		_warp_mat.set_shader_parameter("radii", radii * grow * (1.0 - pull))
		_warp_mat.set_shader_parameter("amp", awake)
