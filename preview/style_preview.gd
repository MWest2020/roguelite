extends Node2D
## PREVIEW ONLY, never merged (Mark, 24 Dec 2026: "En previews nieuwe stijl?"). One office room in
## one of the three art directions of the v0.17 plan (docs/plans/v0.17.md §6), in motion: Mike
## throws stress balls, four colleagues of three types idle, walk, wind up, strike, recover, flinch
## and are freed; two pickups; the HUD band with the v0.17 hearts (red, backup, overworked).
## Everything it draws comes from res://preview/styles/<style>/ (art/style-previews/CONTRACT.md).
## It is a stand-in for judging the look only: none of the game's Core, items or balance runs here.
##
## Starts in attract mode (a bot plays) until the first key, click, touch or pad input.
## Controls: WASD / left stick / drag on the left half of a touch screen to move; arrow keys /
## right stick / hold the mouse / touch the right half to throw.
## Command line (after --): --style=a|b|c, --demo (the bot plays, never hands over), --seed=N.

const DEFAULT_STYLE := "b"
const HUD_H := 18
const STATES := {"idle": 0, "walk": 1, "windup": 2, "strike": 3, "recover": 4, "hit": 5, "freed": 6}
const KINDS := {
	"klant": {"hp": 8, "speed": 52.0, "windup": 0.70, "strike": 0.36, "recover": 0.60, "cd": 1.8},
	"stagiair": {"hp": 4, "speed": 120.0, "windup": 0.75, "strike": 0.30, "recover": 0.55, "cd": 2.6},
	"pm": {"hp": 6, "speed": 46.0, "windup": 0.55, "strike": 0.25, "recover": 0.45, "cd": 2.2},
}
const ROSTER := ["klant", "stagiair", "pm", "stagiair"]

var style_id := DEFAULT_STYLE
var S: Dictionary = {}
var cell := Vector2(36, 62)
var heart := Vector2(9, 8)
var tex: Dictionary = {}
var props: Array = []
var rng := RandomNumberGenerator.new()
var demo := true
var demo_forced := false
var t := 0.0

var p_pos := Vector2(240, 200)
var p_face := 1
var p_moving := false
var p_throw := 9.0
var p_cool := 0.0
var p_inv := 0.0
var red_max := 6
var red := 5
var backup := 2
var over_t := 0.0
const OVER_LEN := 6.0

var enemies: Array = []
var balls: Array = []
var shots: Array = []
var puffs: Array = []
var pickups: Array = []

var _world: Node2D
var _hud: Node2D
var _flicker: Sprite2D = null
var _touch_move := -1
var _touch_move_from := Vector2.ZERO
var _touch_move_at := Vector2.ZERO
var _touch_fire := -1
var _bot_goal := Vector2(240, 180)
var _bot_goal_t := 0.0


func _ready() -> void:
	var seed_ := 20261224
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--style="):
			style_id = a.trim_prefix("--style=")
		elif a == "--demo":
			demo_forced = true
		elif a.begins_with("--seed="):
			seed_ = int(a.trim_prefix("--seed="))
	rng.seed = seed_
	var dir := "res://preview/styles/%s/" % style_id
	S = JSON.parse_string(FileAccess.get_file_as_string(dir + "style.json"))
	cell = Vector2(S["cell"][0], S["cell"][1])
	heart = Vector2(S["heart"][0], S["heart"][1])
	for n in ["room", "player", "enemy-klant", "enemy-stagiair", "enemy-pm", "ball", "shot-stagiair", "shot-pm",
			"pickup-heart", "pickup-backup", "hearts", "shadow", "light", "glow", "glow-flicker"]:
		var path: String = dir + n + ".png"
		if ResourceLoader.exists(path):
			tex[n] = load(path)
	for pr in S.get("props", []):
		props.append({"tex": load(dir + str(pr["file"])), "pos": Vector2(pr["pos"][0], pr["pos"][1]),
			"solid": Vector2(pr.get("solid", [0, 0])[0], pr.get("solid", [0, 0])[1])})
	RenderingServer.set_default_clear_color(Color(S.get("clear", "#14121c")))
	_world = Node2D.new()
	add_child(_world)
	_world.draw.connect(_draw_world)
	if tex.has("light"):
		add_child(_overlay(tex["light"], CanvasItemMaterial.BLEND_MODE_MUL))
	if tex.has("glow"):
		var g := _overlay(tex["glow"], CanvasItemMaterial.BLEND_MODE_ADD)
		add_child(g)
		if S.get("flicker", false):
			_flicker = g
	if tex.has("glow-flicker"):
		_flicker = _overlay(tex["glow-flicker"], CanvasItemMaterial.BLEND_MODE_ADD)
		add_child(_flicker)
	# The floor-1 loop of the game, the same for all three styles (and the export's audio probe).
	var music := AudioStreamPlayer.new()
	var ogg = load("res://themes/b_helpdesk/audio/music/classic_helpdesk.ogg")
	if ogg != null:
		if "loop" in ogg:
			ogg.loop = true
		music.stream = ogg
		music.volume_db = -6.0
		add_child(music)
		music.play()
	_hud = Node2D.new()
	add_child(_hud)
	_hud.draw.connect(_draw_hud)
	p_pos = _v(S.get("player_start", [240, 200]))
	for i in ROSTER.size():
		enemies.append(_new_enemy(ROSTER[i], _spawn_point(i)))
	var kinds := ["heart", "backup"]
	var spots: Array = S.get("pickups", [[110, 210], [370, 210]])
	for i in mini(2, spots.size()):
		pickups.append({"kind": kinds[i], "pos": _v(spots[i]), "away": 0.0})


func _overlay(tx: Texture2D, mode: int) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tx
	s.centered = false
	var m := CanvasItemMaterial.new()
	m.blend_mode = mode
	s.material = m
	return s


func _v(a) -> Vector2:
	return Vector2(float(a[0]), float(a[1]))


func _walk_rect() -> Rect2:
	var w: Array = S.get("walk", [24, 56, 456, 258])
	return Rect2(w[0], w[1], w[2] - w[0], w[3] - w[1])


func _spawn_point(i: int) -> Vector2:
	var r := _walk_rect()
	var pts := [Vector2(r.position.x + r.size.x * 0.2, r.position.y + r.size.y * 0.35),
		Vector2(r.end.x - r.size.x * 0.18, r.position.y + r.size.y * 0.3),
		Vector2(r.end.x - r.size.x * 0.25, r.end.y - r.size.y * 0.2),
		Vector2(r.position.x + r.size.x * 0.25, r.end.y - r.size.y * 0.15)]
	return pts[i % pts.size()]


func _new_enemy(kind: String, at: Vector2) -> Dictionary:
	return {"kind": kind, "pos": at, "state": "idle", "st": rng.randf_range(0.3, 1.0), "hp": KINDS[kind]["hp"],
		"face": 1, "dir": Vector2.RIGHT, "cd": rng.randf_range(0.6, 1.6), "flash": 0.0, "hit": 0.0, "anim": rng.randf() * 4.0,
		"goal": at, "fired": false, "alpha": 1.0, "id": rng.randi_range(0, 99)}


# ------------------------------------------------------------------ input

func _unhandled_input(ev: InputEvent) -> void:
	if demo_forced:
		return
	if ev is InputEventKey and ev.pressed or ev is InputEventMouseButton and ev.pressed \
			or ev is InputEventJoypadButton and ev.pressed or ev is InputEventScreenTouch and ev.pressed \
			or ev is InputEventJoypadMotion and absf(ev.axis_value) > 0.5:
		demo = false
	var half := get_viewport_rect().size.x / 2.0
	if ev is InputEventScreenTouch:
		if ev.pressed:
			if ev.position.x < half and _touch_move < 0:
				_touch_move = ev.index
				_touch_move_from = ev.position
				_touch_move_at = ev.position
			elif ev.position.x >= half and _touch_fire < 0:
				_touch_fire = ev.index
		else:
			if ev.index == _touch_move:
				_touch_move = -1
			if ev.index == _touch_fire:
				_touch_fire = -1
	elif ev is InputEventScreenDrag and ev.index == _touch_move:
		_touch_move_at = ev.position


func _key(k: Key) -> float:
	return 1.0 if Input.is_physical_key_pressed(k) else 0.0


func _move_input() -> Vector2:
	var v := Vector2(_key(KEY_D) - _key(KEY_A), _key(KEY_S) - _key(KEY_W))
	var pad := Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if pad.length() > 0.25:
		v += pad
	if _touch_move >= 0:
		var d := _touch_move_at - _touch_move_from
		if d.length() > 8.0:
			v += d.normalized()
	return v.limit_length(1.0)


func _aim_input() -> Vector2:
	var v := Vector2(_key(KEY_RIGHT) - _key(KEY_LEFT), _key(KEY_DOWN) - _key(KEY_UP))
	var pad := Vector2(Input.get_joy_axis(0, JOY_AXIS_RIGHT_X), Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y))
	if pad.length() > 0.35:
		v = pad
	if _touch_fire >= 0:
		var n = _nearest_enemy(p_pos)
		if n != null:
			v = n["pos"] - p_pos
	elif Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and _touch_move < 0:
		v = get_global_mouse_position() - (p_pos + Vector2(0, -cell.y * 0.45))
	return v.normalized() if v.length() > 0.1 else Vector2.ZERO


func _nearest_enemy(from: Vector2):
	var best = null
	var bd := INF
	for e in enemies:
		if e["state"] in ["freed", "gone"]:
			continue
		var d: float = from.distance_squared_to(e["pos"])
		if d < bd:
			bd = d
			best = e
	return best


# ------------------------------------------------------------------ the bot (attract mode, clips)

func _bot() -> Array:
	_bot_goal_t -= get_physics_process_delta_time()
	var r := _walk_rect()
	var hurt := red <= 3 or backup == 0
	if hurt:
		for pk in pickups:
			if pk["away"] <= 0.0 and (pk["kind"] == "heart" and red <= 3 or pk["kind"] == "backup" and backup == 0):
				_bot_goal = pk["pos"]
	if _bot_goal_t <= 0.0 or p_pos.distance_to(_bot_goal) < 10.0:
		_bot_goal = Vector2(rng.randf_range(r.position.x + 70, r.end.x - 70), rng.randf_range(r.position.y + 50, r.end.y - 30))
		_bot_goal_t = rng.randf_range(1.2, 2.4)
	var mv := (_bot_goal - p_pos).normalized()
	# Step away from a colleague that winds up or charges close by.
	for e in enemies:
		var d: Vector2 = p_pos - e["pos"]
		if e["state"] in ["windup", "strike"] and d.length() < 110.0:
			mv += d.normalized().orthogonal() * 1.2
	for s in shots:
		var d: Vector2 = p_pos - s["pos"]
		if d.length() < 40.0:
			mv += d.normalized() * 0.8
	var aim := Vector2.ZERO
	var n = _nearest_enemy(p_pos)
	if n != null and p_pos.distance_to(n["pos"]) < 230.0:
		aim = (n["pos"] - p_pos).normalized()
	return [mv.limit_length(1.0), aim]


# ------------------------------------------------------------------ simulation

func _physics_process(dt: float) -> void:
	t += dt
	var mv := Vector2.ZERO
	var aim := Vector2.ZERO
	if demo or demo_forced:
		var b := _bot()
		mv = b[0]
		aim = b[1]
	else:
		mv = _move_input()
		aim = _aim_input()
	p_moving = mv.length() > 0.1
	p_pos = _collide(p_pos + mv * 92.0 * dt, 8.0)
	if absf(mv.x) > 0.1:
		p_face = 1 if mv.x > 0 else -1
	p_cool -= dt
	p_throw += dt
	p_inv = maxf(0.0, p_inv - dt)
	over_t = maxf(0.0, over_t - dt)
	if aim != Vector2.ZERO:
		if absf(aim.x) > 0.2:
			p_face = 1 if aim.x > 0 else -1
		if p_cool <= 0.0:
			p_cool = 0.34
			p_throw = 0.0
			balls.append({"pos": p_pos + aim * 6.0, "vel": aim * 230.0, "life": 0.95, "spin": 0.0})
	_step_balls(dt)
	_step_enemies(dt)
	_step_shots(dt)
	_step_pickups(dt)
	for i in range(puffs.size() - 1, -1, -1):
		var q: Dictionary = puffs[i]
		q["life"] -= dt
		q["pos"] += q["vel"] * dt
		q["vel"] *= 0.94
		if q["life"] <= 0.0:
			puffs.remove_at(i)
	if _flicker != null:
		_flicker.modulate.a = _flicker_alpha()
	_world.queue_redraw()
	_hud.queue_redraw()


## The dead tube: the style's own loop of [seconds, alpha] steps, else a fixed stutter (no RNG).
func _flicker_alpha() -> float:
	var pat: Array = S.get("flicker_pattern", [])
	if pat.is_empty():
		var ph := fmod(t, 3.7)
		var on := (ph > 0.20 and ph < 0.26) or (ph > 0.34 and ph < 0.37) or (ph > 1.90 and ph < 2.30) or (ph > 2.36 and ph < 2.39)
		return 1.0 if on else 0.12
	var total := 0.0
	for st in pat:
		total += float(st[0])
	var ph2 := fmod(t, total)
	for st in pat:
		if ph2 < float(st[0]):
			return float(st[1])
		ph2 -= float(st[0])
	return 0.0


func _collide(at: Vector2, rad: float) -> Vector2:
	var r := _walk_rect()
	at.x = clampf(at.x, r.position.x + rad, r.end.x - rad)
	at.y = clampf(at.y, r.position.y + 2.0, r.end.y)
	for pr in props:
		var sz: Vector2 = pr["solid"]
		if sz == Vector2.ZERO:
			continue
		var box := Rect2(pr["pos"] - sz / 2.0 - Vector2(rad, 3.0), sz + Vector2(rad * 2.0, 6.0))
		if box.has_point(at):
			var dl := at.x - box.position.x
			var dr := box.end.x - at.x
			var du := at.y - box.position.y
			var dd := box.end.y - at.y
			var m := minf(minf(dl, dr), minf(du, dd))
			if m == dl: at.x = box.position.x
			elif m == dr: at.x = box.end.x
			elif m == du: at.y = box.position.y
			else: at.y = box.end.y
	return at


func _step_balls(dt: float) -> void:
	for i in range(balls.size() - 1, -1, -1):
		var b: Dictionary = balls[i]
		b["pos"] += b["vel"] * dt
		b["life"] -= dt
		b["spin"] += dt
		var gone: bool = b["life"] <= 0.0 or not _walk_rect().grow(20).has_point(b["pos"])
		for pr in props:
			var sz: Vector2 = pr["solid"]
			if sz != Vector2.ZERO and Rect2(pr["pos"] - sz / 2.0, sz).has_point(b["pos"]):
				gone = true
		if not gone:
			for e in enemies:
				if e["state"] in ["freed", "gone"]:
					continue
				if b["pos"].distance_to(e["pos"]) < cell.x * 0.45:
					_hurt_enemy(e, b["vel"].normalized())
					gone = true
					break
		if gone:
			balls.remove_at(i)


func _hurt_enemy(e: Dictionary, push: Vector2) -> void:
	e["hp"] -= 1
	e["flash"] = 0.07
	e["pos"] = _collide(e["pos"] + push * 5.0, 8.0)
	if e["hp"] <= 0:
		e["state"] = "freed"
		e["st"] = 0.0
		e["fired"] = false
		var doors: Array = S.get("spawn_doors", [[16, 150], [464, 150]])
		var best: Vector2 = _v(doors[0])
		for d in doors:
			if _v(d).distance_to(e["pos"]) < best.distance_to(e["pos"]):
				best = _v(d)
		e["goal"] = best
		var cols: Array = S.get("glitch", ["#4fe3d0", "#9a6bff"])
		for k in 34:
			var a := rng.randf() * TAU
			puffs.append({"pos": e["pos"] + Vector2(rng.randf_range(-8, 8), -rng.randf_range(4, cell.y * 0.9)),
				"vel": Vector2(cos(a), sin(a) - 0.6) * rng.randf_range(10, 45), "life": rng.randf_range(0.35, 0.8),
				"col": Color(cols[k % cols.size()]), "size": 1 + rng.randi_range(0, 1)})
	elif e["state"] in ["idle", "walk", "recover"]:
		e["hit"] = 0.18


func _set_state(e: Dictionary, s: String, length: float) -> void:
	e["state"] = s
	e["st"] = length
	e["anim"] = 0.0


func _step_enemies(dt: float) -> void:
	var r := _walk_rect()
	for e in enemies:
		var k: Dictionary = KINDS[e["kind"]]
		e["anim"] += dt
		e["flash"] = maxf(0.0, e["flash"] - dt)
		e["hit"] = maxf(0.0, e["hit"] - dt)
		e["cd"] -= dt
		var to_p: Vector2 = p_pos - e["pos"]
		var dist := to_p.length()
		match e["state"]:
			"gone":
				e["st"] -= dt
				if e["st"] <= 0.0:
					var doors: Array = S.get("spawn_doors", [[16, 150], [464, 150]])
					var at := _v(doors[rng.randi_range(0, doors.size() - 1)])
					var fresh := _new_enemy(e["kind"], at)
					fresh["state"] = "walk"
					fresh["st"] = 1.5
					e.merge(fresh, true)
				continue
			"freed":
				e["st"] += dt
				if e["st"] > 0.45:
					var d: Vector2 = e["goal"] - e["pos"]
					e["face"] = 1 if d.x > 0 else -1
					e["pos"] += d.normalized() * 34.0 * dt
					if d.length() < 6.0 or e["st"] > 6.0:
						e["alpha"] -= dt * 3.0
						if e["alpha"] <= 0.0:
							e["state"] = "gone"
							e["st"] = 1.2
				continue
			"idle":
				e["st"] -= dt
				e["face"] = 1 if to_p.x > 0 else -1
				if e["st"] <= 0.0:
					_set_state(e, "walk", rng.randf_range(1.0, 2.2))
					_pick_goal(e)
			"walk":
				e["st"] -= dt
				var spd: float = k["speed"]
				if e["kind"] == "stagiair":
					# Darts: a burst, a stop, a burst.
					spd = spd if fmod(e["anim"], 0.7) < 0.38 else 0.0
				if e["kind"] == "klant" or e["kind"] == "stagiair" and fmod(e["anim"], 1.4) < 0.7:
					e["goal"] = p_pos + Vector2(-to_p.y, to_p.x).normalized() * (40.0 if e["kind"] == "stagiair" else 0.0)
				var d: Vector2 = e["goal"] - e["pos"]
				if d.length() > 4.0 and spd > 0.0:
					e["pos"] += d.normalized() * spd * dt
					e["face"] = 1 if d.x > 0 else -1
				var reach := {"klant": 140.0, "stagiair": 120.0, "pm": 260.0}[e["kind"]] as float
				if e["cd"] <= 0.0 and dist < reach and _tells_now() < 2:
					_set_state(e, "windup", k["windup"])
					e["dir"] = to_p.normalized()
					e["face"] = 1 if to_p.x > 0 else -1
					e["fired"] = false
				elif e["st"] <= 0.0:
					_set_state(e, "idle", rng.randf_range(0.4, 0.9))
			"windup":
				e["st"] -= dt
				if e["kind"] == "pm":
					e["dir"] = to_p.normalized()
					e["face"] = 1 if to_p.x > 0 else -1
				if e["st"] <= 0.0:
					_set_state(e, "strike", k["strike"])
			"strike":
				e["st"] -= dt
				match e["kind"]:
					"klant":
						e["pos"] += e["dir"] * 290.0 * dt
						if dist < 18.0:
							_hurt_player(false)
					"stagiair":
						if not e["fired"]:
							e["fired"] = true
							for i in 8:
								var a := TAU * i / 8.0 + 0.2
								shots.append({"kind": "stagiair", "pos": e["pos"], "vel": Vector2(cos(a), sin(a)) * 92.0, "life": 2.2})
					"pm":
						if not e["fired"]:
							e["fired"] = true
							shots.append({"kind": "pm", "pos": e["pos"] + e["dir"] * 10.0, "vel": e["dir"] * 150.0, "life": 2.4})
				if e["st"] <= 0.0:
					_set_state(e, "recover", k["recover"])
			"recover":
				e["st"] -= dt
				if e["st"] <= 0.0:
					e["cd"] = k["cd"] + rng.randf_range(0.0, 0.8)
					_set_state(e, "walk", rng.randf_range(0.8, 1.6))
					_pick_goal(e)
		e["pos"] = _collide(e["pos"], 8.0)
	# Colleagues keep a little room between them.
	for i in enemies.size():
		for j in range(i + 1, enemies.size()):
			var a: Dictionary = enemies[i]
			var b: Dictionary = enemies[j]
			if a["state"] in ["gone", "freed"] or b["state"] in ["gone", "freed"]:
				continue
			var d: Vector2 = b["pos"] - a["pos"]
			if d.length() < 22.0 and d.length() > 0.01:
				var push := d.normalized() * (22.0 - d.length()) * 0.5
				a["pos"] -= push
				b["pos"] += push


func _tells_now() -> int:
	var n := 0
	for e in enemies:
		if e["state"] == "windup":
			n += 1
	return n


func _pick_goal(e: Dictionary) -> void:
	var r := _walk_rect()
	match e["kind"]:
		"pm":
			# Keeps her distance: a point about 170 px from Mike, on her side.
			var away: Vector2 = (e["pos"] - p_pos).normalized().rotated(rng.randf_range(-0.7, 0.7))
			e["goal"] = p_pos + away * 170.0
		_:
			e["goal"] = p_pos
	e["goal"] = Vector2(clampf(e["goal"].x, r.position.x + 20, r.end.x - 20), clampf(e["goal"].y, r.position.y + 10, r.end.y - 6))


func _step_shots(dt: float) -> void:
	for i in range(shots.size() - 1, -1, -1):
		var s: Dictionary = shots[i]
		s["pos"] += s["vel"] * dt
		s["life"] -= dt
		var gone: bool = s["life"] <= 0.0 or not _walk_rect().grow(16).has_point(s["pos"])
		if not gone and s["pos"].distance_to(p_pos) < 9.0:
			_hurt_player(s["kind"] == "pm")
			gone = true
		if gone:
			shots.remove_at(i)


func _hurt_player(overwork: bool) -> void:
	if p_inv > 0.0:
		return
	p_inv = 1.1
	if backup > 0:
		backup -= 1
	else:
		red -= 1
	if overwork:
		over_t = OVER_LEN
	if red <= 0:
		# A preview never ends: the hearts come back.
		red = red_max - 1
		backup = 2


func _step_pickups(dt: float) -> void:
	for pk in pickups:
		if pk["away"] > 0.0:
			pk["away"] -= dt
			continue
		if pk["pos"].distance_to(p_pos) < 12.0:
			if pk["kind"] == "heart" and red < red_max:
				red = mini(red_max, red + 2)
				over_t = 0.0
				pk["away"] = 7.0
			elif pk["kind"] == "backup" and backup < 6:
				backup = mini(6, backup + 2)
				pk["away"] = 7.0


# ------------------------------------------------------------------ drawing

func _frame(sheet: Texture2D, row: int, col: int, at: Vector2, face: int, mod := Color.WHITE, sc := Vector2.ONE) -> void:
	var src := Rect2(col * cell.x, row * cell.y, cell.x, cell.y)
	_world.draw_set_transform(at.round(), 0.0, Vector2(face * sc.x, sc.y))
	_world.draw_texture_rect_region(sheet, Rect2(-cell.x / 2.0, -cell.y, cell.x, cell.y).abs(), src, mod)
	_world.draw_set_transform(Vector2.ZERO)


func _shadow(at: Vector2, w: float, small := false) -> void:
	if tex.has("shadow") and not small:
		# A long shadow (B) has its own anchor on the feet and is never mirrored.
		var st: Texture2D = tex["shadow"]
		var anc: Vector2 = _v(S["shadow_anchor"]) if S.has("shadow_anchor") else Vector2(st.get_width() / 2.0, st.get_height() / 2.0)
		_world.draw_texture(st, (at - anc).round())
	else:
		_world.draw_set_transform(at.round(), 0.0, Vector2(1.0, 0.38))
		_world.draw_circle(Vector2.ZERO, w / 2.0, Color(S.get("shadow", "#00000066")))
		_world.draw_set_transform(Vector2.ZERO)


func _draw_world() -> void:
	_world.draw_texture(tex["room"], Vector2.ZERO)
	var items: Array = []
	for pr in props:
		items.append({"y": pr["pos"].y, "kind": "prop", "p": pr})
	for pk in pickups:
		if pk["away"] <= 0.0:
			items.append({"y": pk["pos"].y, "kind": "pickup", "p": pk})
	for e in enemies:
		if e["state"] != "gone":
			items.append({"y": e["pos"].y, "kind": "enemy", "p": e})
	items.append({"y": p_pos.y, "kind": "player"})
	items.sort_custom(func(a, b): return a["y"] < b["y"])
	# Shadows first, under everything that stands.
	for it in items:
		if it["kind"] == "enemy" and it["p"]["alpha"] > 0.5:
			_shadow(it["p"]["pos"], cell.x * 0.62)
		elif it["kind"] == "player":
			_shadow(p_pos, cell.x * 0.62)
	for it in items:
		match it["kind"]:
			"prop":
				var pt: Texture2D = it["p"]["tex"]
				_world.draw_texture(pt, (it["p"]["pos"] - Vector2(pt.get_width() / 2.0, pt.get_height())).round())
			"pickup":
				var name := "pickup-" + str(it["p"]["kind"])
				if tex.has(name):
					var tx: Texture2D = tex[name]
					var bob := roundf(sin(t * 3.0 + it["p"]["pos"].x) * 1.5)
					_shadow(it["p"]["pos"], tx.get_width() * 0.8, true)
					_world.draw_texture(tx, (it["p"]["pos"] - Vector2(tx.get_width() / 2.0, tx.get_height() + 3.0 - bob)).round())
			"enemy":
				_draw_enemy(it["p"])
			"player":
				_draw_player()
	var h := cell.y * 0.45
	for b in balls:
		var bt: Texture2D = tex["ball"]
		_world.draw_set_transform((b["pos"] - Vector2(0, h)).round(), roundf(b["spin"] * 8.0) * PI / 2.0, Vector2.ONE)
		_world.draw_texture(bt, -Vector2(bt.get_width(), bt.get_height()) / 2.0)
	_world.draw_set_transform(Vector2.ZERO)
	for s in shots:
		var stx: Texture2D = tex["shot-" + str(s["kind"])]
		var rot: float = s["vel"].angle() if s["kind"] == "pm" else 0.0
		_world.draw_set_transform((s["pos"] - Vector2(0, h)).round(), rot, Vector2.ONE)
		_world.draw_texture(stx, -(Vector2(stx.get_width(), stx.get_height()) / 2.0).round())
	_world.draw_set_transform(Vector2.ZERO)
	for q in puffs:
		if int(q["life"] * 30.0) % 3 != 0:
			_world.draw_rect(Rect2(q["pos"].round(), Vector2(q["size"], q["size"])), q["col"])


func _draw_player() -> void:
	var sheet: Texture2D = tex["player"]
	var row := 0
	var col := int(t * 3.0) % 4
	if p_throw < 0.18:
		row = 2
		col = 0 if p_throw < 0.07 else 1
	elif p_moving:
		row = 1
		col = int(t * 9.0) % 4
	var mod := Color.WHITE
	if p_inv > 0.0 and int(p_inv * 14.0) % 2 == 0:
		mod.a = 0.35
	_frame(sheet, row, col, p_pos, p_face, mod)


func _draw_enemy(e: Dictionary) -> void:
	var sheet: Texture2D = tex["enemy-" + str(e["kind"])]
	var k: Dictionary = KINDS[e["kind"]]
	var row: int = STATES[e["state"]]
	var col := 0
	var off := Vector2.ZERO
	match e["state"]:
		"idle":
			col = int(e["anim"] * 4.0 + e["id"]) % 4
		"walk":
			col = int(e["anim"] * 9.0 + e["id"]) % 4
		"windup":
			var f: float = 1.0 - e["st"] / float(k["windup"])
			col = 0 if f < 0.45 else 1
			if f > 0.7:
				off.x = 1.0 if int(t * 30.0) % 2 == 0 else -1.0
		"strike":
			var f2: float = 1.0 - e["st"] / float(k["strike"])
			col = 0 if f2 < 0.4 else 1
		"recover":
			col = 0
		"freed":
			if e["st"] < 0.45:
				return
			col = int(e["anim"] * 7.0) % 4
	if e["hit"] > 0.0:
		row = STATES["hit"]
		col = 0
		off.x += -e["face"] * 1.0
	var mod := Color(1, 1, 1, e["alpha"])
	if e["flash"] > 0.0:
		mod = Color(2.6, 2.6, 2.6, 1.0)
	_frame(sheet, row, col, e["pos"] + off, e["face"], mod)


func _draw_hud() -> void:
	var hud: Dictionary = S.get("hud", {})
	_hud.draw_rect(Rect2(0, 0, 480, HUD_H), Color(hud.get("color", "#14121c")))
	_hud.draw_rect(Rect2(0, HUD_H - 1, 480, 1), Color(hud.get("line", "#2a2638")))
	var ht: Texture2D = tex["hearts"]
	var x := 6.0
	var y := floorf((HUD_H - heart.y) / 2.0)
	var containers := red_max / 2
	for i in containers:
		var fill := clampi(red - 2 * i, 0, 2)
		var idx: int = [2, 1, 0][fill]
		if over_t > 0.0 and i == containers - 1:
			idx = [7, 6, 5][fill]
		_hud.draw_texture_rect_region(ht, Rect2(x, y, heart.x, heart.y), Rect2(idx * heart.x, 0, heart.x, heart.y))
		if over_t > 0.0 and i == containers - 1:
			var w := roundf(heart.x * over_t / OVER_LEN)
			_hud.draw_rect(Rect2(x, y + heart.y + 1, w, 1), Color(S.get("glitch", ["#4fe3d0", "#9a6bff"])[1]))
		x += heart.x + 1
	x += 3
	var b := backup
	while b > 0:
		var idx2 := 3 if b >= 2 else 4
		_hud.draw_texture_rect_region(ht, Rect2(x, y, heart.x, heart.y), Rect2(idx2 * heart.x, 0, heart.x, heart.y))
		x += heart.x + 1
		b -= 2
	# The held item's slot, on the right: the stress ball.
	var slot := Color(hud.get("slot", "#3a3550"))
	var sz := HUD_H - 4.0
	var r := Rect2(480 - sz - 5, 2, sz, sz)
	_hud.draw_rect(r, slot, false, 1.0)
	var bt: Texture2D = tex["ball"]
	_hud.draw_texture(bt, (r.get_center() - Vector2(bt.get_width(), bt.get_height()) / 2.0).round())
