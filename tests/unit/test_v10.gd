extends TestCase
## v0.10 (Mark's mails of 14 Dec 2026, 15:16 and "Meinkraft. Geen haast"): the bosses' moves with
## their telegraphs (dash, slam, bounce; floor 1 untouched), floor 4 as the social-media floor with
## its own boss, bigger pickup reach, the rubber duck, the mutations and their transformation, the
## canteen host's jokes and stages, and the R'lyehian chants.

const F := preload("res://tests/lib/fixtures.gd")
const FLOOR := preload("res://tests/unit/test_floor.gd")

const BOSS := {"id": "test_boss", "behaviour": "chase", "hp": 5000.0, "speed": 0.0, "radius": 18.0, "contactDamage": 1.0, "boss": true}


## A sim with one boss of `attack` at `at`, rank 2 (the floor's own), on floor `floor_index`.
func _boss_sim(attack: Dictionary, at: Vector2, floor_index := 1, god := true) -> CoreSim:
	var def := BOSS.duplicate()
	def["attacks"] = [attack]
	var s := CoreSim.new({"seed": "MOVES010", "items": [] as Array[ItemDef], "enemy_defs": [def], "wave_sizes": [0], "god_mode": god})
	s.floor_index = floor_index
	var e := s.enemies.add(def, 0, at, 0.0)
	s.enemies.rank[e] = 2
	return s


func test_dash_telegraphs_then_rushes() -> void:
	var dash := {"kind": "dash", "interval": 1.0, "windup": 0.6, "speed": 400.0, "time": 0.3, "from_floor": 2}
	var s := _boss_sim(dash, F.at(-200, 0))
	var saw_windup := -1
	var saw_dash := -1
	var start: Vector2 = s.enemies.pos[0]
	var at_windup_end := Vector2.ZERO
	for t in 120:
		s.step(Vector2.ZERO, -1)
		if s.enemies.mv_state[0] == EnemyPool.MV_WINDUP and saw_windup < 0:
			saw_windup = t
		if s.enemies.mv_state[0] == EnemyPool.MV_WINDUP:
			at_windup_end = s.enemies.pos[0]
		if s.enemies.mv_state[0] == EnemyPool.MV_DASH and saw_dash < 0:
			saw_dash = t
	check(saw_windup >= 0, "the boss winds up (the telegraph)")
	check(saw_dash > saw_windup, "then dashes")
	check(saw_dash - saw_windup >= int(0.6 * CoreSim.TICKS_PER_SECOND) - 1, "the windup lasts its 0.6 s (%d ticks)" % (saw_dash - saw_windup))
	eq(at_windup_end, start, "it stands still while it winds up")
	check((s.enemies.pos[0] as Vector2).x > start.x + 60.0, "the dash carried it towards the player (%.0f -> %.0f)" % [start.x, (s.enemies.pos[0] as Vector2).x])


func test_from_floor_and_rank_gate_boss_moves() -> void:
	var dash := {"kind": "dash", "interval": 1.0, "windup": 0.6, "speed": 400.0, "time": 0.3, "from_floor": 2}
	var s := _boss_sim(dash, F.at(-200, 0), 0)
	var moved := false
	for t in 240:
		s.step(Vector2.ZERO, -1)
		moved = moved or s.enemies.mv_state[0] != EnemyPool.MV_NONE
	check(not moved, "on floor 1 no boss move runs")
	# And only the floor's own boss moves: a champion or summoned boss (rank 1) does not.
	var s2 := _boss_sim(dash, F.at(-200, 0), 3)
	s2.enemies.rank[0] = 1
	for t in 240:
		s2.step(Vector2.ZERO, -1)
		moved = moved or s2.enemies.mv_state[0] != EnemyPool.MV_NONE
	check(not moved, "a rank-1 boss never moves")
	# The theme: v0.10-v0.11 kept floor 1's boss still; since v0.12 (Mark, 15 Dec 2026: "it's too
	# easy still") its moves run from floor 1 too, each with at least 0.6 s of windup to read.
	var data := ThemePack._read_json("res://themes/b_helpdesk/enemies.json")
	var table: Dictionary = data.get("attacks", {})
	var boss_attacks := {}
	for def in data.get("enemies", []):
		if def.get("boss", false):
			for id in def.get("attacks", []):
				boss_attacks[id] = true
	var moves := 0
	for id in table:
		var a = table[id]
		if a is Dictionary and boss_attacks.has(id) and str(a.get("kind", "")) in CoreSim.MOVE_KINDS:
			moves += 1
			check(int(a.get("from_floor", 1)) == 1, "%s runs from floor 1 (v0.12)" % id)
			check(float(a.get("windup", 0.0)) >= 0.6, "%s gives at least 0.6 s to see it coming" % id)
	check(moves >= 10, "the bosses have moves (%d)" % moves)


func test_slam_hits_only_in_its_ring_after_the_windup() -> void:
	var slam := {"kind": "slam", "interval": 1.0, "windup": 0.8, "radius": 90.0, "reach": 150.0, "from_floor": 2}
	var s := _boss_sim(slam, F.at(-60, 0), 1, false)
	var hp0 := s.player_hp
	var hit_tick := -1
	var windup_tick := -1
	for t in 150:
		s.step(Vector2.ZERO, -1)
		if windup_tick < 0 and s.enemies.mv_state[0] == EnemyPool.MV_WINDUP:
			windup_tick = t
		if hit_tick < 0 and s.player_hp < hp0:
			hit_tick = t
	check(windup_tick >= 0 and hit_tick > windup_tick + int(0.8 * CoreSim.TICKS_PER_SECOND) - 2, "the slam lands after its windup (windup %d, hit %d)" % [windup_tick, hit_tick])
	# Out of reach it waits, ready, and never slams.
	var far := _boss_sim(slam, F.at(-300, 0), 1, false)
	for t in 240:
		far.step(Vector2.ZERO, -1)
	eq(far.enemies.mv_state[0], EnemyPool.MV_NONE, "a slam waits until the player is in reach")
	eq(far.player_hp, far.stats.get_stat("health"), "and hurts nobody")


func test_bounce_ricochets() -> void:
	var bounce := {"kind": "bounce", "interval": 1.0, "windup": 0.5, "speed": 600.0, "time": 3.0, "from_floor": 2}
	var s := _boss_sim(bounce, F.at(-100, -40))
	var flips := 0
	var last := Vector2.ZERO
	for t in 300:
		s.step(Vector2.ZERO, -1)
		if s.enemies.mv_state[0] == EnemyPool.MV_BOUNCE:
			var d: Vector2 = s.enemies.mv_dir[0]
			if last != Vector2.ZERO and (signf(d.x) != signf(last.x) or signf(d.y) != signf(last.y)):
				flips += 1
			last = d
	check(flips >= 2, "a bounce comes off the walls (%d)" % flips)


func test_floor_four_is_social_media() -> void:
	var pack := ThemePack.open("b_helpdesk")
	eq(pack.errors.size(), 0, "theme data has no errors: %s" % str(pack.errors))
	var data := ThemePack._read_json("res://themes/b_helpdesk/floors.json")
	var band: Dictionary = {}
	for b in data["floors"]:
		if b["id"] == "marketing":
			band = b
	# v0.14 (Mark, 17 Dec 2026): "keep the Chief Purpose Officer, add an alternative boss".
	eq(band.get("bosses", []), ["boss_purpose", "boss_picket"], "floor 4's boss is De Chief Purpose Officer or The Picket Line")
	for id in band.get("types", []):
		check(not "manager" in str(id) and str(id) != "de_scrum_master", "no manager types on floor 4 (%s)" % id)
	for g in band.get("elite", {}).get("groups", []):
		for id in g["types"]:
			check(not str(id).begins_with("boss_"), "no bosses in floor 4's champion rooms (%s in %s)" % [id, g["name"]])
	for id in ["de_engagementboer", "de_ambassadeur", "de_ringlamp"]:
		check(id in band.get("types", []), "%s walks floor 4" % id)
	# The new types stand after De Zwam: every older type index stays (the seed goldens).
	var ids: Array = pack.enemy_defs().map(func(d): return d["id"])
	check(ids.find("de_engagementboer") > ids.find("de_zwam"), "new types come after De Zwam")
	var boss: Dictionary = pack.enemy_defs()[ids.find("boss_purpose")]
	check(boss.has("phase_sprite") and ResourceLoader.exists(pack.dir + str(boss["phase_sprite"]["sprite"])), "the boss has its grey 1 July look")
	StringTables.install("res://game/i18n/ui.csv")
	for loc in ["nl", "en"]:
		TranslationServer.set_locale(loc)
		check(tr("BARK_BOSS_PURPOSE_0") != "BARK_BOSS_PURPOSE_0", "%s: the boss talks" % loc)
		check(tr("PHASE_BOSS_PURPOSE_NAME") != "PHASE_BOSS_PURPOSE_NAME", "%s: the 1 July card" % loc)
	# Floor-4 sims draw that boss (or the alternative), and De Chief Purpose Officer within a few
	# seeds (v0.15p: the layout stream draws fewer desks, so one fixed seed's boss moved).
	var seen := {}
	for code in ["FLOOR410", "FLOOR411", "FLOOR412", "FLOOR413", "FLOOR414", "FLOOR415"]:
		var s: CoreSim = FLOOR.floor_sim(code)
		s.start_floor(3)
		seen[str(pack.enemy_defs()[s.floor.boss_type]["id"])] = true
	check(seen.keys().all(func(b): return b in ["boss_purpose", "boss_picket"]), "floor 4 draws only its own bosses (%s)" % str(seen.keys()))
	check(seen.has("boss_purpose"), "floor 4 draws De Chief Purpose Officer")


func test_pickups_reach_further() -> void:
	var s: CoreSim = FLOOR.floor_sim("PICKUP10")
	s.player_hp = 2.0
	var p := CoreSim.Pickup.new()
	p.kind = "heal"
	p.pos = s.player_pos + Vector2(30, 0)
	s.pickups.append(p)
	s.step(Vector2.ZERO, -1)
	check(not s.pickups.has(p), "a heart 30 units away is picked up (16 + body before)")


func test_rubber_duck_listens_once_per_floor() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var duck := pack.item("b_badeend")
	check(duck != null and "rule:duck" in duck.tags, "the rubber duck exists")
	var s := CoreSim.new({"seed": "DUCK0010", "items": [duck] as Array[ItemDef], "enemy_defs": [F.DUMMY], "wave_sizes": [0], "god_mode": false})
	var hp0 := s.player_hp
	s._hurt_player(1.0)
	check(s.ev_duck, "the first hit goes to the duck")
	eq(s.player_hp, hp0, "and costs nothing")
	s.player_iframes = 0.0
	s._hurt_player(1.0)
	eq(s.player_hp, hp0 - 1.0, "the second hit on the floor counts")
	s.player_iframes = 0.0
	s.floor_index = 1
	s._hurt_player(1.0)
	eq(s.player_hp, hp0 - 1.0, "on the next floor he listens again")


func test_mutations_stack_into_a_transformation() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var muts: Array[ItemDef] = []
	for it in pack.items:
		if "mutation" in it.tags:
			muts.append(it)
	check(muts.size() >= 6 and muts.size() <= 10, "6-10 mutation items (%d)" % muts.size())
	var wear: Dictionary = pack.meta.get("wear", {})
	for it in muts:
		var w := str(it.visual.get("wear", ""))
		check(wear.has(w) and ResourceLoader.exists(pack.dir + str(wear[w])), "%s changes the look (%s)" % [it.id, w])
		check("set:mutation" in it.tags, "%s counts for the transformation" % it.id)
	var s: CoreSim = FLOOR.floor_sim("MUTATE10")
	var dmg0 := s.stats.get_stat("damage")
	s.give_item(muts[0])
	s.give_item(muts[1])
	eq(s.transforms.size(), 0, "two mutations: not yet")
	s.give_item(muts[2])
	eq(s.transforms.size(), 1, "three different mutations complete the transformation")
	check(s.build.items.has(s.transforms[0]), "and it joins the build")
	check(not s.held.has(s.transforms[0]), "without being carried")
	check(s.stats.get_stat("damage") > dmg0, "it hits harder")
	for k in 3:
		check(not s.floor_pools()[0].has(s.transforms[0]) and not s.floor_pools()[1].has(s.transforms[0]), "the transformation is never offered")


func test_canteen_host_and_the_deep() -> void:
	var pack := ThemePack.open("b_helpdesk")
	check(pack.count_keys("NPC_KANTINE_JOKE_") >= 15, "the host has at least 15 jokes (%d)" % pack.count_keys("NPC_KANTINE_JOKE_"))
	eq(ObjectLayer.kantine_stage(0), 0, "floor 1: just her")
	eq(ObjectLayer.kantine_stage(3), 0, "floor 4: just her")
	eq(ObjectLayer.kantine_stage(4), 1, "floor 5: a tentacle")
	eq(ObjectLayer.kantine_stage(8), 2, "floor 9: eyes and words from the deep")
	eq(ObjectLayer.kantine_stage(12), 3, "floor 13: she chants")
	for k in [1, 2, 3]:
		var rel := str(pack.meta["npcs"].get("host_e%d" % k, ""))
		check(ResourceLoader.exists(pack.dir + rel), "her stage %d sprite exists (%s)" % [k, rel])
	StringTables.install("res://game/i18n/ui.csv")
	TranslationServer.set_locale("nl")
	var chants := pack.count_keys("ELDRITCH_CHANT_")
	check(chants >= 10, "at least ten chants (%d)" % chants)
	var lines := []
	for k in chants:
		lines.append(tr("ELDRITCH_CHANT_%d" % k))
	check(lines.has("Ph'nglui mglw'nafh Cthulhu R'lyeh wgah'nagl fhtagn."), "the line from the deep itself")
	check(lines.any(func(l): return "Dagon" in l), "and Dagon")
	for k in pack.count_keys("NPC_KANTINE_JOKE_"):
		for loc in ["nl", "en"]:
			TranslationServer.set_locale(loc)
			check(tr("NPC_KANTINE_JOKE_%d" % k) != "NPC_KANTINE_JOKE_%d" % k, "%s joke %d" % [loc, k])
