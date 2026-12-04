extends TestCase
## Enemy attacks are data (Mark's mail of 4 Dec 2026): the theme's enemies do not shoot for now
## (every `attacks` list is empty), and the code path stays ready: an enemy type given one of the
## theme's designed attacks fires it.

const F := preload("res://tests/lib/fixtures.gd")
const GAME := preload("res://game/main.gd")


func test_theme_enemies_do_not_shoot() -> void:
	var pack := ThemePack.open("b_helpdesk")
	eq(pack.errors.size(), 0, "theme data has no errors: %s" % str(pack.errors))
	for def in pack.enemy_defs():
		# Ordinary enemies do not shoot (Mark, 4 Dec 2026); the v0.2 bosses have their own attacks.
		if def.get("boss", false):
			check(not def.get("attacks", []).is_empty(), "boss %s attacks" % def.get("id"))
			continue
		eq(def.get("attacks", null), [], "enemy %s has no attacks" % def.get("id"))
		check(not def.has("shot"), "enemy %s has no old-style shot" % def.get("id"))
	for code in ["ATTACK01", "ATTACK02"]:
		var s := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(),
			"wave_sizes": GAME.WAVES, "god_mode": true, "room_templates": pack.room_templates})
		var bot := SimBot.new()
		var most := 0
		for t in 1800:
			bot.decide(s)
			s.step(bot.move, bot.aim)
			most = maxi(most, s.eshots.count)
			if s.exit_door >= 0:
				s.next_room()
		eq(most, 0, "seed %s: no enemy shot in 30 s" % code)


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
