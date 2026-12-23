extends TestCase
## v0.16b melee (docs/plans/v0.16.md §2.2, §3 #1-18; Mark, 21 Dec 2026: "100+ wapens, waarvan een
## hoop melee"): the swing extensions of the eight families (status, status_every, status_chance,
## combo, pierce, parry, spin, hold, twin), the 18 melee weapons in the theme, and the bot that
## closes in with a melee build.

const F := preload("res://tests/lib/fixtures.gd")

const NEW_MELEE := ["b_nietmachine", "b_perforator", "b_stalen_liniaal", "b_monitorarm", "b_gesplitst_toetsenbord",
	"b_numpad", "b_golfparaplu", "b_kantinedienblad", "b_hoorn_krulsnoer", "b_badgejojo", "b_laptoplader",
	"b_thermosbeker", "b_kantoorplant", "b_ordner", "b_klembord", "b_plakbandhouder", "b_draaistoel", "b_flipover"]


func _melee(sw: Dictionary) -> ItemDef:
	return ItemDef.from_dict({"id": "t_melee", "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR", "type": "passive",
		"quality": 1, "pools": ["treasure"], "tags": ["melee"], "swing": sw})


func _sim(items: Array) -> CoreSim:
	return F.sim(items, "MELEE16B")


## Swings (aim right) for `ticks` ticks.
func _swing_for(s: CoreSim, ticks: int, aim := 0) -> void:
	F.run(s, ticks, Vector2.ZERO, aim)


func test_the_eighteen_melee_weapons_are_in_the_theme() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var families := {}
	for id in NEW_MELEE:
		var it := pack.item(id)
		check(it != null, "%s exists" % id)
		if it == null:
			continue
		check(not it.swing.is_empty(), "%s swings" % id)
		check("melee" in it.tags, "%s is tagged melee" % id)
		for t in it.tags:
			if t.begins_with("family:"):
				families[t] = true
		check(it.pools.has("treasure"), "%s can stand on a weapon pedestal" % id)
	eq(families.size(), 8, "eight families")


func test_status_on_every_third_swing() -> void:
	var s := _sim([_melee({"reach": 60, "arc": 120, "damage": 0.01, "knockback": 0, "rate": 0.5, "status": "meeting", "status_every": 3})])
	var e := F.add_enemy(s, F.at(40, 0))
	var k := s.statuses.index_of("meeting")
	var on_at := -1
	for t in 120:
		s.step(Vector2.ZERO, 0)
		if on_at < 0 and s.enemies.has_status(e, k):
			on_at = s._swing_count
	eq(on_at, 3, "the meeting lands on the third swing")


func test_status_chance_is_seeded() -> void:
	var got := []
	for run in 2:
		var s := _sim([_melee({"reach": 60, "arc": 120, "damage": 0.01, "knockback": 0, "rate": 0.3, "status": "shock", "status_chance": 0.5})])
		F.add_enemy(s, F.at(40, 0))
		var k := s.statuses.index_of("shock")
		var swings := 0
		var landed := 0
		for t in 600:
			s.enemies.status[k * EnemyPool.MAX] = 0.0
			s.enemies.immune[k * EnemyPool.MAX] = 0.0
			s.step(Vector2.ZERO, 0)
			if s.ev_swings.size() > 0:
				swings += 1
				if s.enemies.has_status(0, k):
					landed += 1
		got.append([swings, landed])
	eq(got[0], got[1], "the same seed, the same shocks")
	var share := float(got[0][1]) / maxf(got[0][0], 1.0)
	check(share > 0.3 and share < 0.7, "about half the swings shock (%d of %d)" % [got[0][1], got[0][0]])


func test_pierce_hits_only_the_nearest_along_the_thrust() -> void:
	var s := _sim([_melee({"reach": 140, "arc": 26, "damage": 1.0, "knockback": 0, "rate": 1.0, "pierce": 2})])
	var hp := []
	for n in 4:
		F.add_enemy(s, F.at(30 + n * 25, 0))
	s.step(Vector2.ZERO, 0)
	var hit := 0
	for e in s.enemies.count:
		if s.enemies.hp[e] < F.DUMMY["hp"]:
			hit += 1
	eq(hit, 3, "a pierce of 2 hits the three nearest of four")


func test_parry_bats_shots_back() -> void:
	var s := _sim([_melee({"reach": 70, "arc": 120, "damage": 0.01, "knockback": 0, "rate": 1.0, "parry": 1.0})])
	F.add_enemy(s, F.at(40, 0))
	s.step(Vector2.ZERO, 0)
	check(s._parry_left > 0.0, "a swing opens the parry window")
	var live := s.proj.live
	s.eshots.add(s.player_pos + Vector2(60, 0), Vector2(-120, 0), 0)
	s.step(Vector2.ZERO, -1)
	eq(s.eshots.count, 0, "the shot coming in is taken")
	check(s.proj.live > live, "and flies back as the player's shot")
	var t := _sim([_melee({"reach": 70, "arc": 120, "damage": 0.01, "knockback": 0, "rate": 1.0, "parry_damage": 2.0})])
	F.add_enemy(t, F.at(30, -25))
	t.eshots.add(t.player_pos + Vector2(30, 12), Vector2(-60, 0), 0)
	t.step(Vector2.ZERO, 0)
	check(t.proj.live >= 1, "the tray sends a swatted shot back")
	if t.proj.live >= 1:
		check(absf(t.proj.damage[0] - t.hit_damage() * 2.0) < 0.01, "twice as hard")


func test_spin_hits_behind_and_slows_your_feet() -> void:
	var s := _sim([_melee({"reach": 60, "arc": 360, "damage": 1.0, "knockback": 0, "rate": 1.0, "spin": 1, "spin_move": 0.5})])
	var front := F.add_enemy(s, F.at(40, 0))
	var back := F.add_enemy(s, F.at(-40, 0))
	s.step(Vector2.ZERO, 0)
	check(s.enemies.hp[front] < F.DUMMY["hp"] and s.enemies.hp[back] < F.DUMMY["hp"], "both sides hit")
	var p0 := s.player_pos
	s.step(Vector2.DOWN, 0)
	var spun := s.player_pos.distance_to(p0)
	var t := _sim([])
	var q0 := t.player_pos
	t.step(Vector2.DOWN, -1)
	check(spun < t.player_pos.distance_to(q0) * 0.6, "walking while spinning is slower (%.2f vs %.2f)" % [spun, t.player_pos.distance_to(q0)])


func test_hold_charges_before_the_swing() -> void:
	var s := _sim([_melee({"reach": 60, "arc": 120, "damage": 1.0, "knockback": 0, "rate": 1.0, "hold": 0.5})])
	F.add_enemy(s, F.at(40, 0))
	var first := -1
	for t in 60:
		s.step(Vector2.ZERO, 0)
		if s.ev_swings.size() > 0:
			first = t
			break
	check(first >= 29, "no swing before half a second of holding (tick %d)" % first)
	# Carried with a swing that does not hold, the hold goes.
	var u := _sim([_melee({"reach": 60, "arc": 120, "damage": 1.0, "rate": 1.0, "hold": 0.5}),
		ItemDef.from_dict({"id": "t_b", "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR", "type": "passive", "quality": 1,
			"pools": ["treasure"], "tags": [], "swing": {"reach": 50, "arc": 90, "damage": 1.0, "rate": 1.0}})])
	check(not u.swing_cfg.has("hold"), "a hold only while every carried swing holds")


func test_twin_swings_left_then_right() -> void:
	var s := _sim([_melee({"reach": 60, "arc": 160, "damage": 1.0, "knockback": 0, "rate": 2.0, "twin": 0.1})])
	var up := F.add_enemy(s, F.at(30, -30))
	var down := F.add_enemy(s, F.at(30, 30))
	s.step(Vector2.ZERO, 0)
	check(s.enemies.hp[up] < F.DUMMY["hp"], "the left (upper) half first")
	eq(s.enemies.hp[down], F.DUMMY["hp"], "the right half not yet")
	F.run(s, 6, Vector2.ZERO, 0)
	check(s.enemies.hp[down] < F.DUMMY["hp"], "then the right half")


func test_combo_stuns_every_fourth() -> void:
	var s := _sim([_melee({"reach": 60, "arc": 120, "damage": 0.01, "knockback": 0, "rate": 0.5, "combo": 4, "combo_stun": 0.3})])
	var e := F.add_enemy(s, F.at(40, 0))
	var stunned_at := -1
	for t in 200:
		s.step(Vector2.ZERO, 0)
		if stunned_at < 0 and s.enemies.stun[e] > 0.1:
			stunned_at = s._swing_count
	eq(stunned_at, 4, "the fourth swing snaps shut")


func test_bot_closes_in_with_a_melee_build() -> void:
	var s := _sim([_melee({"reach": 50, "arc": 120, "damage": 1.0, "rate": 1.0})])
	F.add_enemy(s, F.at(200, 0))
	var bot := SimBot.new()
	bot.melee = true
	for t in 240:
		bot.decide(s)
		s.step(bot.move, bot.aim)
	check(s.player_pos.distance_to(s.enemies.pos[0]) < 60.0, "the melee bot stands within reach (%.0f)" % s.player_pos.distance_to(s.enemies.pos[0]))
	var plain := _sim([_melee({"reach": 50, "arc": 120, "damage": 1.0, "rate": 1.0})])
	F.add_enemy(plain, F.at(200, 0))
	var bot2 := SimBot.new()
	for t in 240:
		bot2.decide(plain)
		plain.step(bot2.move, bot2.aim)
	check(plain.player_pos.distance_to(plain.enemies.pos[0]) > 60.0, "the plain bot keeps its distance")
