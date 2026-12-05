extends TestCase
## v0.3 levels and bands (Mark: "start slow and underpowered, by floor 3 you got a build"; "broken
## after 5 floors"): xp and perks, the weaker start, summons give no xp, the bands, scaling and the
## loop, the final boss's ending waits for the last boss.

const FLOOR := preload("res://tests/unit/test_floor.gd")


func test_start_is_weaker_and_levels_make_it_stronger() -> void:
	var s: CoreSim = FLOOR.floor_sim("LEVELS01")
	check(s.stats.get_stat("damage") < StatBlock.BASE["damage"], "the run starts below the sheet's base damage")
	eq(s.level, 1, "level 1")
	var before := s.stats.get_stat("damage") * s.stats.get_stat("fireRate") * s.stats.get_stat("health")
	s.xp = 400
	s._check_level()
	check(s.level > 5, "400 xp is several levels (%d)" % s.level)
	eq(s.perks.size(), s.level - 1, "one perk per level")
	check(s.stats.get_stat("damage") * s.stats.get_stat("fireRate") * s.stats.get_stat("health") > before, "the perks made the build stronger")
	# The same seed draws the same perks, whatever happened before (their own stream).
	var t: CoreSim = FLOOR.floor_sim("LEVELS01")
	t.xp = 400
	t._check_level()
	eq(t.perks.map(func(p): return p.id), s.perks.map(func(p): return p.id), "same seed, same perks")


func test_summons_give_no_xp() -> void:
	var s: CoreSim = FLOOR.floor_sim("LEVELS02")
	s.enemies.clear()
	var a := s.enemies.add(s.enemy_defs[0], 0, s.player_pos + Vector2(100, 0), 0.0)
	var b := s.enemies.add(s.enemy_defs[0], 0, s.player_pos + Vector2(-100, 0), 0.0)
	s.enemies.summoned[b] = 1
	var xp0 := s.xp
	s.damage_enemy(b, 10000.0, 0)
	s._process_kills()
	eq(s.xp, xp0, "a summoned enemy gives no xp")
	s.damage_enemy(a, 10000.0, 0)
	s._process_kills()
	eq(s.xp, xp0 + 1, "an ordinary one gives its xp")


func test_bands_scale_and_loop() -> void:
	var s: CoreSim = FLOOR.floor_sim("BANDS001")
	var bands: Array = s.floor_cfg["floors"]
	eq(bands.size(), 8, "eight departments")
	var last_hp := 0.0
	for i in [0, 2, 7, 8, 18]:
		s.start_floor(i)
		eq(s.band["id"], bands[i % 8]["id"], "floor %d is band %s" % [i + 1, bands[i % 8]["id"]])
		check(s.hp_mult > last_hp, "hit points grow (floor %d: x%.2f)" % [i + 1, s.hp_mult])
		last_hp = s.hp_mult
		check(s.floor.boss_type in bands[i % 8]["boss_types"], "floor %d's boss is from its band" % (i + 1))
	s.start_floor(6)
	eq(s.floor.bosses.size(), 2, "the board floor seats two bosses")
	check(s.floor.bosses[0] != s.floor.bosses[1], "two different bosses")


func test_final_ending_waits_for_the_last_boss() -> void:
	var s: CoreSim = FLOOR.floor_sim("FINAL001")
	s.start_floor(7)
	check(s.band.get("final", false), "floor 8 is the final band")
	s.enemies.clear()
	var a := s.enemies.add(s.enemy_defs[s.floor.boss_type], s.floor.boss_type, Vector2(300, 200), 0.0)
	var b := s.enemies.add(s.enemy_defs[s.floor.boss_type], s.floor.boss_type, Vector2(600, 200), 0.0)
	s.enemies.rank[a] = 2
	s.enemies.rank[b] = 2
	s.damage_enemy(a, 1.0e6, 0)
	s._process_kills()
	check(not s.ev_final, "one boss left: no ending yet")
	s.damage_enemy(b, 1.0e6, 0)
	s._process_kills()
	check(s.ev_final, "the last boss freed: the ending")


func test_invoice_bills_possessed_colleagues() -> void:
	var s: CoreSim = FLOOR.floor_sim("BILL0001")
	for r in s.floor.rooms:
		if r.kind == "normal":
			s.enter_room(r.id, -1)
			break
	var n := s.enemies.alive_count()
	check(n > 0, "a room with enemies")
	for k in 60:
		s.step(Vector2.ZERO, -1)
	check(s.invoice > 0.0, "a second of possessed colleagues is billed (%.3f)" % s.invoice)
	var before := s.invoice
	s.enemies.clear()
	s.doors_open = true
	for k in 60:
		s.step(Vector2.ZERO, -1)
	eq(s.invoice, before, "a cleared room bills nothing")
