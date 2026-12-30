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
	eq(bands.size(), 16, "fourteen floors (v0.4: eight offices and six towards space), R&D and the Hold Queue (lore phases 2 and 4, quarter 3)")
	var loop_from := int(s.floor_cfg.get("loop_from", 0))
	var last_hp := 0.0
	for i in [0, 2, 7, 8, 13, 14, 15, 16, 19]:
		s.start_floor(i)
		var want: int = i if i < bands.size() else loop_from + (i - bands.size()) % (bands.size() - loop_from)
		eq(s.band["id"], bands[want]["id"], "floor %d is band %s" % [i + 1, bands[want]["id"]])
		check(s.hp_mult > last_hp, "hit points grow (floor %d: x%.2f)" % [i + 1, s.hp_mult])
		last_hp = s.hp_mult
		check(s.floor.boss_type in bands[want]["boss_types"], "floor %d's boss is from its band" % (i + 1))
	s.start_floor(6)
	eq(s.floor.bosses.size(), 2, "the board floor seats two bosses")
	check(s.floor.bosses[0] != s.floor.bosses[1], "two different bosses")
	s.start_floor(13)
	eq(s.floor.bosses.size(), 3, "the congregation seats all three Greats")


## v0.4 (Mark's playtest of 5 Dec 2026: "overpowered after floor 5 ... during the 2nd run you
## one-shot every room"): the second quarter climbs towards space and is clearly harder: more hit
## points than the curve alone, more damage per hit, more enemies; overtime harder again.
func test_quarters_scale_up() -> void:
	var s: CoreSim = FLOOR.floor_sim("QUART001")
	s.start_floor(7)
	eq(s.quarter, 0, "floor 8 is the first quarter")
	eq(s.damage_mult, 1, "first quarter: a hit costs half a heart")
	var hp8 := s.hp_mult
	s.start_floor(8)
	eq(s.quarter, 1, "floor 9 starts the second quarter")
	eq(s.damage_mult, 2, "second quarter: a hit costs a whole heart")
	check(s.hp_mult > hp8 * 1.5, "the quarter step: x%.2f after x%.2f" % [s.hp_mult, hp8])
	eq(str(s.band.get("look", "")), "upper", "floor 9 is the top of the tower")
	s.start_floor(14)
	eq(s.quarter, 2, "floor 15 is quarter 3 (lore phase 2: R&D), one step up as overtime was")
	eq(s.damage_mult, 3, "quarter 3 hurts more")
	eq(str(s.band.get("id", "")), "rnd", "floor 15 is R&D")
	s.start_floor(15)
	eq(s.quarter, 2, "floor 16 is the Hold Queue, still quarter 3 (lore phase 4)")
	eq(str(s.band.get("id", "")), "queue", "floor 16 is the Hold Queue")
	s.start_floor(16)
	eq(s.quarter, 3, "floor 17 is overtime, one step up again")
	var looks := []
	for i in range(8, 14):
		s.start_floor(i)
		looks.append(str(s.band.get("look", "")))
	eq(looks, ["upper", "roof", "strato", "orbit", "deep", "conclave"], "one step closer to space per floor")


## v0.4 congregation lore rooms: no wave, cleared on the first visit, the Greats' note, a chest.
func test_congregation_lore_room() -> void:
	var found := false
	for k in 40:
		var s: CoreSim = FLOOR.floor_sim("CONG%04d" % k)
		s.start_floor(9 + k % 5)
		for r in s.floor.rooms:
			if r.congregation:
				found = true
				eq(r.layout.waves.size(), 0, "a calm room has no wave")
				eq(r.reward, "chest", "a congregation room leaves a chest")
				check(r.notes.any(func(n): return n[0] == "congregation"), "the Greats' note lies in the room")
				s.enter_room(r.id, -1)
				check(s.doors_open and r.cleared, "cleared on the first visit")
				check(s.ev_lore_room, "the game is told (banner, the Greats around the note)")
				check(s.pickups.any(func(p): return p.kind == "chest"), "its chest is there at once")
				break
		if found:
			break
	check(found, "a congregation room turns up within 40 seeds of floors 10-14")


## v0.4 rivals: two rival roles that bump into each other shove; nobody is freed by it.
func test_rivals_infight() -> void:
	var s: CoreSim = FLOOR.floor_sim("RIVAL001")
	var pm := -1
	var sm := -1
	for t in s.enemy_defs.size():
		if s.enemy_defs[t]["id"] == "de_projectmanager":
			pm = t
		elif s.enemy_defs[t]["id"] == "de_scrum_master":
			sm = t
	check(pm >= 0 and sm >= 0, "both roles exist")
	for r in s.floor.rooms:
		if r.kind == "start":
			s.enter_room(r.id, -1)
	s.enemies.clear()
	var a := s.enemies.add(s.enemy_defs[pm], pm, Vector2(300, 300), 0.0)
	var b := s.enemies.add(s.enemy_defs[sm], sm, Vector2(310, 300), 0.0)
	var hp_a: float = s.enemies.hp[a]
	s._separate_enemies()
	eq(s.infights_total, 1, "rivals that touch shove each other")
	check(s.enemies.hp[a] < hp_a and s.enemies.hp[a] >= 1.0, "it costs hit points, never the last one")
	check((s.enemies.pos[b] - s.enemies.pos[a]).length() > 30.0, "pushed well apart")
	s._separate_enemies()
	eq(s.infights_total, 1, "then a cooldown")


## v0.4 diminishing returns for familiars: each of n damage-dealing familiars hits for 1/sqrt(n)
## of its own damage, so four guards zap at half strength each (twelve: about 3.5 times one).
func test_familiars_share_damage() -> void:
	for n in [1, 4]:
		var ids := []
		for k in n:
			ids.append("b_snort")
		var s: CoreSim = FLOOR.floor_sim("FAMS0001", ids)
		for r in s.floor.rooms:
			if r.kind == "start":
				s.enter_room(r.id, -1)
		s.enemies.clear()
		var t := 0
		var e := s.enemies.add(s.enemy_defs[t], t, s.player_pos + Vector2(60, 0), 0.0)
		s.enemies.hp[e] = 1.0e6
		s.enemies.max_hp[e] = 1.0e6
		s.enemies.speed[e] = 0.0
		var zaps := 0
		for k in 90:
			s.step(Vector2.ZERO, -1)
			zaps += s.ev_zaps.size()
		check(zaps > 0, "%d guards zap" % n)
		var per_zap: float = (1.0e6 - s.enemies.hp[e]) / maxf(zaps, 1)
		var want: float = s._damage * 1.5 / sqrt(float(n))
		check(absf(per_zap - want) < 0.01 * want + 0.01, "%d guards: %.2f per zap, want %.2f" % [n, per_zap, want])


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
