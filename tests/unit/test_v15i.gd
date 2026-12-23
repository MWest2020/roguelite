extends TestCase
## v0.15i (Mark's answer on preview forms-2, 19 Dec 2026: "Tentacles beweegt ook als er een enemy
## komt? (it lashed out)"): the worn tentacle itself moves (game/tentacle_view.gd): it rises and
## points at a colleague that comes near, and every lash or strike of the Tentacle Arm whips out
## from its root to the colleague and curls back; the strip on the floor makes way while it does.
## What the strike does stays v0.14's (a shot's damage and a shove), so the balance is unchanged.

const F := preload("res://tests/lib/fixtures.gd")
const DUMMY := {"id": "t_dummy", "behaviour": "chase", "hp": 500.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}


func _arm_sim() -> CoreSim:
	var pack := ThemePack.open("b_helpdesk")
	var typed: Array[ItemDef] = []
	typed.assign([pack.item("b_tentakelarm")])
	return CoreSim.new({"seed": "V15ITENT", "items": typed, "enemy_defs": [DUMMY], "wave_sizes": [0], "god_mode": true})


func _view(s: CoreSim) -> TentacleView:
	var v := TentacleView.new()
	v.setup(ThemePack.open("b_helpdesk").meta.get("tentacle", {}))
	v.sim = s
	v.worn = true
	Engine.get_main_loop().root.add_child(v)
	return v


func test_the_theme_says_which_wearable_moves() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var cfg: Dictionary = pack.meta.get("tentacle", {})
	eq(str(cfg.get("wear", "")), str(pack.item("b_tentakelarm").visual.get("wear", "")), "the Tentacle Arm's own wearable moves")
	check(float(cfg.get("alert", 0)) > 0.0 and float(cfg.get("alert", 0)) < float(pack.item("b_tentakelarm").lash.get("reach", 0)),
		"it rises at a colleague closer than the arm's reach")
	check((cfg.get("rest", []) as Array).size() == 4, "its resting curve is the strip's")


func test_it_rests_until_a_colleague_comes_near() -> void:
	var s := _arm_sim()
	var v := _view(s)
	for t in 10:
		v.ingest()
		v.advance(CoreSim.DT)
	check(not v.active(), "no colleague: the strip on the floor shows")
	var e := s._add_enemy(0, s.player_pos + Vector2(80, 0))
	for t in 20:
		v.ingest()
		v.advance(CoreSim.DT)
	check(v.active(), "a colleague 80 units away: the tentacle rises")
	var rest := v.rest_points()
	var now := v.pose()
	# v0.15m: it rests over the shoulder now, so risen means leaning out towards the colleague.
	check(now[now.size() - 1].x > rest[rest.size() - 1].x + 4.0, "its tip leans out (%.1f vs %.1f)" % [now[now.size() - 1].x, rest[rest.size() - 1].x])
	check(now[now.size() - 1].x > 0.0, "and points at the colleague (to the right)")
	v.flip = true
	var mirrored := v.pose()
	check(mirrored[mirrored.size() - 1].x < 0.0, "facing left, it still points at the colleague on the right (in the sprite's mirrored frame)")
	s.enemies.alive[e] = 0
	for t in 30:
		v.ingest()
		v.advance(CoreSim.DT)
	check(not v.active(), "the colleague gone: it lies down again")
	v.queue_free()


func test_a_strike_whips_out_to_the_colleague_and_back() -> void:
	var s := _arm_sim()
	var v := _view(s)
	var e := s._add_enemy(0, s.player_pos + Vector2(150, 0))
	var hp0: float = s.enemies.hp[e]
	var whipped := false
	var furthest := 0.0
	for t in 90:
		s.step(Vector2.ZERO, -1)
		v.ingest()
		v.advance(CoreSim.DT)
		if v.whipping():
			whipped = true
			var p := v.pose()
			furthest = maxf(furthest, p[p.size() - 1].x)
	check(whipped, "the strike makes the tentacle whip")
	var to_enemy: float = (s.enemies.pos[e].x - s.player_pos.x) * GameView.SCALE
	check(furthest > to_enemy * 0.7, "its tip reaches the colleague (%.0f of %.0f px)" % [furthest, to_enemy])
	check(s.enemies.hp[e] < hp0, "and the strike still hurts (v0.14, unchanged)")
	# The whip ends: no strike for a while, so it curls back.
	s.enemies.alive[e] = 0
	for t in 40:
		v.ingest()
		v.advance(CoreSim.DT)
	check(not v.whipping(), "after the whip it curls back")
	v.queue_free()


func test_without_the_tentacle_nothing_is_drawn() -> void:
	var s := _arm_sim()
	var v := _view(s)
	v.worn = false
	s._add_enemy(0, s.player_pos + Vector2(60, 0))
	for t in 20:
		s.step(Vector2.ZERO, -1)
		v.ingest()
		v.advance(CoreSim.DT)
	check(not v.active(), "not worn (a Senior form that hides it, or not carried): nothing drawn, fx_view keeps the plain lash")
	v.queue_free()


## agy's review: the cable whip of another item is not the tentacle's, a colleague straight below
## still has it rise off the floor, and a new run starts clean.
func test_cable_whips_south_alerts_and_a_new_run() -> void:
	var s := _arm_sim()
	var v := _view(s)
	s.ev_lash.append([s.player_pos, s.player_pos + Vector2(100, 0), "whip", -1])
	v.ingest()
	check(not v.whipping(), "a Patch Cable whip is not the tentacle's")
	s.ev_lash.clear()
	s._add_enemy(0, s.player_pos + Vector2(0, 70))
	for t in 20:
		v.ingest()
		v.advance(CoreSim.DT)
	var p := v.pose()
	check(p[p.size() - 1].y < -3.0, "at a colleague straight below its tip stays off the floor (tip at %.1f)" % p[p.size() - 1].y)
	v.reset()
	check(not v.active() and not v.worn, "a new run: nothing carried over")
	v.queue_free()


func test_fx_draws_the_plain_lash_only_without_the_tentacle() -> void:
	var s := _arm_sim()
	var fx = preload("res://game/fx_view.gd").new()
	fx.pal = {"glitch-cyan": Color.CYAN, "paper": Color.WHITE, "possessed": Color.RED, "void": Color.BLACK, "fluorescent": Color.YELLOW}
	fx.sim = s
	s.ev_lash.append([s.player_pos, s.player_pos + Vector2(100, 0), "strike", 1])
	s.ev_lash.append([s.player_pos, s.player_pos + Vector2(80, 0), "whip", -1])
	fx.tentacle_worn = true
	fx.ingest()
	eq(fx._lashes.size(), 1, "worn: only the cable whip is drawn by fx_view")
	fx._lashes.clear()
	fx.tentacle_worn = false
	fx.ingest()
	eq(fx._lashes.size(), 2, "not worn: fx_view draws both")
	fx.free()
