extends TestCase
## Enemy attacks are data (Mark's mail of 4 Dec 2026). Since v0.11 every colleague has moves of its
## own, each with a tell (test_v11); the code path for a plain shot stays: an enemy type given one
## of the theme's designed attacks fires it.

const F := preload("res://tests/lib/fixtures.gd")
const GAME := preload("res://game/main.gd")


func test_theme_enemies_attack_only_with_a_tell() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var floors: Array = pack.floor_config()["floors"]
	eq(pack.errors.size(), 0, "theme data (floors.json too) has no errors: %s" % str(pack.errors))
	# v0.3: every boss attacks. v0.11 (Mark, 15 Dec 2026: "minder enemies, meer eigen moves per
	# enemy"; it replaces "in het begin" of 4 Dec): the first floor's colleagues attack too, but
	# never without a tell: every attack of theirs is a move with a windup the game telegraphs.
	var first: Array = floors[0]["types"]
	var defs: Array = []
	for k in pack.enemy_defs().size():
		var def: Dictionary = pack.enemy_defs()[k]
		if def.get("boss", false):
			check(not def.get("attacks", []).is_empty(), "boss %s attacks" % def.get("id"))
			continue
		check(not def.has("shot"), "enemy %s has no old-style shot" % def.get("id"))
		if k in first:
			check(not def.get("attacks", []).is_empty(), "first-floor enemy %s has moves" % def.get("id"))
			for a in def.get("attacks", []):
				check(CoreSim.is_move_attack(a) and float(a.get("windup", 0.0)) >= 0.4, "%s: every attack has a tell of at least 0.4 s" % def.get("id"))
			defs.append(def)
	check(not defs.is_empty(), "the first floor has enemy types")
	for code in ["ATTACK01", "ATTACK02"]:
		var s := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": defs,
			"wave_sizes": GAME.WAVES, "god_mode": true, "room_templates": pack.room_templates, "band_templates": pack.band_templates})
		var bot := SimBot.new()
		var tells := 0
		var shots_untold := 0
		var told := {}
		for t in 1800:
			bot.decide(s)
			s.step(bot.move, bot.aim)
			for ev in s.ev_tells:
				tells += 1
			# A shot only ever leaves at the end of a windup (ev_moves "shot"), never on its own.
			var fired_moves := 0
			for m in s.ev_moves:
				if m[0] == "shot" or m[0] == "slam":
					fired_moves += 1
			# New shots this tick (age one tick; agy's review: a count delta misses some).
			var fresh := 0
			for i in s.eshots.count:
				if s.eshots.dead[i] == 0 and s.eshots.age[i] <= CoreSim.DT * 1.5:
					fresh += 1
			if fresh > 0 and fired_moves == 0:
				shots_untold += 1
			if s.exit_door >= 0:
				s.next_room()
		check(tells > 0, "seed %s: the colleagues tell their moves (%d tells in 30 s)" % [code, tells])
		eq(shots_untold, 0, "seed %s: no enemy shot without a windup" % code)


func test_designed_attack_still_fires() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var table: Dictionary = ThemePack._read_json(pack.dir + pack.meta["enemies"]).get("attacks", {})
	check(table.has("bad_ticket") and table.has("bad_ticket_fan"), "the bad ticket stays designed")
	var def: Dictionary = pack.enemy_defs()[0].duplicate()
	def["speed"] = 0.0
	def["attacks"] = [table["bad_ticket_fan"]]
	var s := CoreSim.new({"seed": "ATTACK03", "items": [] as Array[ItemDef], "enemy_defs": [def], "wave_sizes": [0], "god_mode": true})
	s.enemies.add(def, 0, F.at(200, 0), 0.0)
	var most := 0
	for t in 300:
		s.step(Vector2.ZERO, -1)
		most = maxi(most, s.eshots.count)
	check(most >= 3, "an enemy with the fan attack throws three bad tickets (saw %d)" % most)
	if s.eshots.count > 0:
		eq(s.eshots.shape[0], EnemyShotPool.shape_index("card"), "the shot is the card shape")


func test_first_attack_only() -> void:
	eq(EnemyPool.first_attack({}), {}, "no attacks key")
	eq(EnemyPool.first_attack({"attacks": []}), {}, "empty attacks")
	eq(EnemyPool.first_attack({"attacks": [{"shape": "card"}, {"shape": "circle"}]}).get("shape"), "card", "the first one")
