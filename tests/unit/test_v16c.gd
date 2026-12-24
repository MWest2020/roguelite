extends TestCase
## v0.16c thrown and ranged (docs/plans/v0.16.md §2.3, §3 #19-32): the lob shape (flies over
## colleagues, lands on the nearest one along the aim or at its range, its onExpire modules run
## where it lands), the zone module, the Print Queue's burst, and the 14 new weapons in the theme.

const F := preload("res://tests/lib/fixtures.gd")

const NEW := ["b_papieren_vliegtuig", "b_labelprinter", "b_roddelcircuit", "b_maandagmail", "b_kalenderuitnodiging",
	"b_printerwachtrij", "b_webcamlampje", "b_bonnetjesrol", "b_stressbal", "b_koffiecups", "b_plakbriefjes",
	"b_lunchbakje", "b_verjaardagstaart", "b_plakbandrol"]


func test_the_fourteen_new_weapons_are_in_the_theme() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var thrown := 0
	for id in NEW:
		var it := pack.item(id)
		check(it != null, "%s exists" % id)
		if it == null:
			continue
		check(not it.modules.is_empty(), "%s changes the shot" % id)
		check(it.pools.has("treasure"), "%s can stand on a weapon pedestal" % id)
		if "thrown" in it.tags:
			thrown += 1
	eq(thrown, 6, "six thrown weapons")


func test_a_lob_flies_over_colleagues_and_lands_on_the_one_aimed_at() -> void:
	var lob := F.item("t_lob", [F.mod("lob", "shape", {"landRadius": 20.0, "landDamage": 1.0})])
	var s := F.sim([lob], "LOBLOB16")
	var near := F.add_enemy(s, F.at(40, 0))
	var far := F.add_enemy(s, F.at(160, 0))
	var hp_near: float = s.enemies.hp[near]
	var hp_far: float = s.enemies.hp[far]
	s.step(Vector2.ZERO, 0)
	check(s.proj.live == 1 and s.proj.flags[0] & ProjectileManager.F_AIRBORNE, "the shot is in the air")
	check(absf(s.proj.arc0[0] - 40.0) < 8.0, "it lands on the nearest colleague along the aim (%.0f)" % s.proj.arc0[0])
	# Move the near one away: the lob in the air passes over nothing, then lands where it was aimed.
	s.enemies.pos[near] = F.at(40, 120)
	F.run(s, 30)
	eq(s.enemies.hp[near], hp_near, "nothing is hit on the way")
	eq(s.enemies.hp[far], hp_far, "nor past the landing")
	check(not s.ev_explosions.is_empty() or s.proj.live == 0, "it landed")


func test_a_lob_lands_on_its_target_and_leaves_a_zone() -> void:
	var lob := F.item("t_lob", [F.mod("lob", "shape", {"landRadius": 24.0, "landDamage": 1.0}),
		F.mod("zone", "onExpire", {"status": "wet", "radius": 40.0, "seconds": 2.0, "every": 0.5})])
	var s := F.sim([lob], "LOBZONE6")
	var e := F.add_enemy(s, F.at(120, 0))
	var hp0: float = s.enemies.hp[e]
	var zoned := false
	for t in 60:
		s.step(Vector2.ZERO, 0 if t == 0 else -1)
		if not s.zones.is_empty():
			zoned = true
			break
	check(zoned, "a zone where it landed")
	check(s.enemies.hp[e] < hp0, "the landing hit the colleague")
	F.run(s, 3)
	check(s.enemies.has_status(e, s.statuses.index_of("wet")), "the puddle makes it wet")


## v0.16d (docs/reference/tuning.md, proposal 3 of #120): a colleague standing on you, or right
## next to you off the aim, is hit by a lob (it was never picked: the Coffee Pods' stalled room).
func test_a_lob_at_point_blank_hits() -> void:
	# A shot starts 6 units ahead of you (CoreSim._fire; agy's review): F.at(6, 0) is exactly on its
	# start (the aim's direction, then it lands on the colleague), F.at(9, 0) with a small landing
	# lands on the colleague instead of 24 units out, the other two are behind the start, off the aim.
	for case in [[F.at(6, 0), 20.0, "exactly where the shot starts"], [F.at(9, 0), 6.0, "on you, with a small landing"],
			[F.at(0.5, 0), 20.0, "standing on you"], [F.at(-12, 6), 30.0, "behind you, off the aim"]]:
		var lob := F.item("t_lob", [F.mod("lob", "shape", {"landRadius": case[1], "landDamage": 1.0})])
		var s := F.sim([lob], "LOBNEAR1")
		var e := F.add_enemy(s, case[0])
		var hp0: float = s.enemies.hp[e]
		s.step(Vector2.ZERO, 0)
		for t in 90:
			if s.enemies.hp[e] < hp0 or s.proj.live == 0:
				break
			s.step(Vector2.ZERO, -1)
		check(s.enemies.hp[e] < hp0, "a lob hits a colleague %s" % case[2])


func test_a_lob_flies_over_a_desk() -> void:
	var lob := F.item("t_lob", [F.mod("lob", "shape", {"seek": 0.0})])
	var s := F.sim([lob], "LOBDESK1")
	s.room._add_obstacle(Rect2i(Vector2i(F.at(30, -20)), Vector2i(20, 40)), true)
	s.room._build_grids()
	s.step(Vector2.ZERO, 0)
	var reach := 0.0
	for t in 120:
		if s.proj.live == 0:
			break
		reach = maxf(reach, s.proj.pos[0].x - s.player_pos.x)
		s.step(Vector2.ZERO, -1)
	check(reach > 60.0, "it went past the desk (%.0f)" % reach)


func test_burst_every_fifth_volley() -> void:
	var q := F.item("t_q", [F.mod("burst", "onFire", {"every": 5, "count": 5, "angle": 40.0, "damageMult": 0.6})])
	var s := F.sim([q], "BURST516")
	var sizes := []
	for t in 400:
		s.step(Vector2.ZERO, 0)
		if s.ev_fired > 0:
			sizes.append(s.ev_fired)
		if sizes.size() >= 10:
			break
	eq(sizes.slice(0, 5), [1, 1, 1, 1, 6], "the fifth volley is a burst of five pages more")
	eq(sizes[9], 6, "and the tenth")
