extends TestCase
## v0.15m (Mark's answer on preview polish-3, 21 Dec 2026: "Tentakel is super cool, misschien vanuit
## rug laten groeien, ipv op de grond? Het is wel de richting die ik op wil."): the tentacle grows
## out of the upper back, behind the torso, and rises over the right shoulder; the lash starts there.

const F := preload("res://tests/lib/fixtures.gd")
const DUMMY := {"id": "t_dummy", "behaviour": "chase", "hp": 500.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}


func _cfg() -> Dictionary:
	return ThemePack.open("b_helpdesk").meta.get("tentacle", {})


func _view(s: CoreSim) -> TentacleView:
	var v := TentacleView.new()
	v.setup(_cfg())
	v.sim = s
	v.worn = true
	Engine.get_main_loop().root.add_child(v)
	return v


func _arm_sim() -> CoreSim:
	var pack := ThemePack.open("b_helpdesk")
	var typed: Array[ItemDef] = []
	typed.assign([pack.item("b_tentakelarm")])
	return CoreSim.new({"seed": "V15MBACK", "items": typed, "enemy_defs": [DUMMY], "wave_sizes": [0], "god_mode": true})


func test_it_grows_from_the_back_over_the_shoulder() -> void:
	var cfg := _cfg()
	var root: Array = cfg.get("root", [])
	check(root.size() == 2 and float(root[1]) <= -16.0 and absf(float(root[0])) <= 4.0,
		"its root is in the upper back, behind the torso, not on the floor (%s)" % str(root))
	var v := TentacleView.new()
	v.setup(cfg)
	var rest := v.rest_points()
	var shoulder: Array = cfg.get("shoulder", [14, -38])
	var top := 0.0
	for p in rest:
		top = minf(top, p.y)
	check(top < float(shoulder[1]) - 10.0, "at rest it rises well over the shoulder (top at %.0f)" % top)
	check(rest[rest.size() - 1].y < -40.0, "its tip is up beside the head, not on the floor (%.0f)" % rest[rest.size() - 1].y)
	v.free()


func test_the_strip_is_the_same_curve() -> void:
	var src := FileAccess.get_file_as_string("res://art/mutations-v15/build.py")
	var cfg := _cfg()
	var r: Array = cfg["root"]
	check(src.contains("TENTACLE_ROOT = (%d, %d)" % [int(r[0]), int(r[1])]), "the strip's root is the drawn one's")
	var parts := []
	for p in cfg["rest"]:
		parts.append("(%d, %d)" % [int(p[0]), int(p[1])])
	check(src.contains("TENTACLE_REST = [%s]" % ", ".join(parts)), "the strip's curve is the drawn one's")


func test_a_lash_starts_at_the_back_and_arches_over_the_shoulder() -> void:
	var s := _arm_sim()
	var v := _view(s)
	s._add_enemy(0, s.player_pos + Vector2(150, 0))
	var root := Vector2(float(_cfg()["root"][0]), float(_cfg()["root"][1]))
	var shoulder_y := float(_cfg()["shoulder"][1])
	var arched := false
	var whipped := false
	var furthest := -1000.0
	for t in 90:
		s.step(Vector2.ZERO, -1)
		v.ingest()
		v.advance(CoreSim.DT)
		if v.whipping():
			whipped = true
			var p := v.pose()
			check(p[0].distance_to(root) < 0.5, "the whip starts at the root in the back")
			# At its furthest the whip is all reach (no rest pose blended in): it must still bow up
			# over the shoulder between the back and the colleague.
			if p[p.size() - 1].x > furthest:
				furthest = p[p.size() - 1].x
				var top := 0.0
				for q in p:
					top = minf(top, q.y)
				arched = top < shoulder_y
	check(whipped, "the strike makes it whip")
	check(arched, "on its way out it comes up over the shoulder")
	v.queue_free()
