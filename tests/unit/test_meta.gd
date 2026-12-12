extends TestCase
## v0.3 start (Mark's playtest of 4 Dec 2026): achievements that unlock items (game/progress.gd,
## the theme's achievements.json) and the onboarding card, the first active item (CoreSim
## _use_card).

const F := preload("res://tests/lib/fixtures.gd")


func test_progress_earns_and_unlocks() -> void:
	var defs := [{"id": "pencil_neck", "name": "N", "desc": "D", "counter": "freed_pencil", "goal": 25, "unlocks": "x"},
		{"id": "hoarder", "name": "N", "desc": "D", "counter": "weapons_one_run", "goal": 3}]
	var p := Progress.open(defs, "")
	check(not p.is_unlocked("achievement:pencil_neck"), "locked at first")
	check(p.is_unlocked("default"), "default items are always in")
	for k in 24:
		check(p.add("freed_pencil").is_empty(), "nothing earned below the goal")
	var got := p.add("freed_pencil")
	eq(got.size(), 1, "the 25th pencil earns it")
	eq(got[0]["id"], "pencil_neck", "Pencil Neck")
	check(p.is_unlocked("achievement:pencil_neck"), "its item is unlocked")
	check(p.add("freed_pencil").is_empty(), "earned once")
	p.add("weapons_one_run", 2, true)
	p.add("weapons_one_run", 1, true)
	eq(p.get_count("weapons_one_run"), 2, "a record keeps the best, not the sum")


func test_theme_achievements() -> void:
	var pack := ThemePack.open("b_helpdesk")
	check(pack.achievements.size() >= 500, "the theme has its hand-written and systematic achievements (%d)" % pack.achievements.size())
	var ids := {}
	for a in pack.achievements:
		check(not ids.has(a["id"]), "%s is unique" % a["id"])
		ids[a["id"]] = true
		var counter: String = a["counter"]
		if counter.begins_with("down_by_"):
			# v0.6: who ended the run, by an enemy's family or id (game/achievement_feed.gd).
			var who := counter.substr(8)
			check(pack.enemies.any(func(d): return d.get("family", "") == who or d.get("id", "") == who),
				"%s counts runs ended by an enemy that exists (%s)" % [a["id"], who])
		else:
			check(AchievementFeed.feeds(counter), "%s counts something the game feeds (%s)" % [a["id"], counter])
		check(a.get("category", "") in pack.achievement_categories, "%s has a category of the page (%s)" % [a["id"], a.get("category", "")])
		for field in ["name", "desc"]:
			check(a[field] in pack.string_keys, "%s has a %s (%s)" % [a["id"], field, a[field]])
			for arg in a.get(field + "_args", []):
				if arg is String:
					check(arg in pack.string_keys, "%s's %s names a string that exists (%s)" % [a["id"], field, arg])
			# A template is filled without leftovers or errors.
			var t := Progress.text(a, field)
			check(not t.is_empty() and t.find("%s") < 0 and t.find("%d") < 0, "%s's %s reads '%s'" % [a["id"], field, t])
		if a.has("flavor"):
			check(str(a["flavor"]) in pack.string_keys, "%s has its flavor line" % a["id"])
		if a.has("unlocks"):
			var it := pack.item(a["unlocks"])
			check(it != null, "%s unlocks an item that exists" % a["id"])
			if it != null:
				eq(it.unlock, "achievement:" + a["id"], "%s's item waits for it" % a["id"])
		if Progress.reward(a) == "cosmetic":
			check(pack.meta.get("wear", {}).has(a.get("wear", "")), "%s gives a wearable the theme has" % a["id"])
	for id in ["pencil_neck", "scale_issue", "stop_shiterating", "works_on_my_machine", "reply_all", "blameless_postmortem",
			"could_have_been_an_email", "rust_evangelist", "it_was_dns"]:
		check(ids.has(id), "%s (Mark's own) is there" % id)
	for it in pack.items:
		if it.unlock.begins_with("achievement:"):
			check(ids.has(it.unlock.substr(12)), "%s waits for an achievement that exists" % it.id)
	# Promotions: a title key for every step up to the last.
	var titles: Array = pack.promotions.get("titles", [])
	check(titles.size() >= 20, "twenty job titles up to former employee")
	for t in titles:
		check(t in pack.string_keys, "the title %s has its text" % t)


## v0.6 ("gekilld worden door een printer is de achievement 'scale issue'"): the sim records which
## enemy type landed the last hit, by contact and by shot, and the printers share a family.
func test_last_hit_by_names_the_enemy() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var defs: Array = pack.enemy_defs()
	var printer := -1
	for i in defs.size():
		if defs[i].get("id", "") == "de_printer":
			printer = i
	check(printer >= 0, "the printer exists")
	eq(defs[printer].get("family", ""), "printer", "the printer's family")
	for d in defs:
		if d.get("id", "") == "boss_printer":
			eq(d.get("family", ""), "printer", "the great printer is a printer too")
	# Contact: a still printer right on top of the player.
	var def: Dictionary = defs[printer].duplicate()
	def["speed"] = 0.0
	def["attacks"] = []
	var s := CoreSim.new({"seed": "SCALE001", "items": [] as Array[ItemDef], "enemy_defs": [defs[0], def], "wave_sizes": [0]})
	eq(s.last_hit_by, -1, "nobody before the first hit")
	s.enemies.add(def, 1, s.player_pos, 0.0)
	for t in 5:
		s.step(Vector2.ZERO, -1)
	eq(s.last_hit_by, 1, "a contact hit names the enemy type")
	# A shot: the source rides along with the projectile.
	var s2 := CoreSim.new({"seed": "SCALE002", "items": [] as Array[ItemDef], "enemy_defs": [defs[0], def], "wave_sizes": [0]})
	s2.step(Vector2.ZERO, -1)
	s2.eshots.add(s2.player_pos + Vector2(20, 0), Vector2(-200, 0), 0, 1.0, 1)
	for t in 30:
		s2.step(Vector2.ZERO, -1)
	eq(s2.last_hit_by, 1, "a shot names the enemy type that fired it")


func test_card_freezes_everyone_once_per_press() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var card := pack.item("b_inwerkkaart")
	check(card != null and card.active.get("effect", "") == "freeze_enemies", "the onboarding card is an active item")
	var s := F.sim([card])
	eq(s.active_item, card, "carried from the start: it is the active item")
	var charges := s.active_charges
	var e := F.add_enemy(s, F.at(120, 0), 1)
	s.step(Vector2.ZERO, -1, false, true)
	check(s.ev_card, "the press uses the card")
	eq(s.active_charges, charges - 1, "one charge used")
	check(s.enemies.stun[e] > 3.0, "the enemy stands still")
	var p0: Vector2 = s.enemies.pos[e]
	for t in 60:
		s.step(Vector2.ZERO, -1, false, true)
	eq(s.active_charges, charges - 1, "holding the button uses no more charges")
	eq(s.enemies.pos[e], p0, "frozen for the whole second")
	s.step(Vector2.ZERO, -1, false, false)
	s.step(Vector2.ZERO, -1, false, true)
	eq(s.active_charges, charges - 2, "a second press, a second charge")
	s.step(Vector2.ZERO, -1, false, false)
	s.step(Vector2.ZERO, -1, false, true)
	eq(s.active_charges, 0, "no charges left: nothing happens")
	check(not s.ev_card, "no card event without a charge")


func test_familiars() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var snort := pack.item("b_snort")
	var snorkast := pack.item("b_snorkast")
	check(snort != null and snort.familiar.get("kind") == "guard", "SNORT guards")
	check(snorkast != null and snorkast.familiar.get("kind") == "shooter", "Snorkast shoots")
	var s := F.sim([snort, snorkast])
	eq(s.familiars.size(), 2, "two familiars out")
	var e := F.add_enemy(s, F.at(60, 0), 1)
	var hp: float = s.enemies.hp[e]
	s.god_mode = false
	var zapped := false
	var shot_fired := false
	var blocked := 0
	for t in 120:
		# An enemy shot sitting right where SNORT will be next tick, flying at the player.
		var a := (s.tick + 1) * 0.045
		var next: Vector2 = s.player_pos + Vector2(cos(a), sin(a) * 0.8) * 34.0
		if t % 10 == 1:
			s.eshots.add(next, (s.player_pos - next).normalized() * 30.0, 0)
		var hp_before := s.player_hp
		s.step(Vector2.ZERO, -1)
		blocked += s.ev_blocked
		zapped = zapped or not s.ev_zaps.is_empty()
		shot_fired = shot_fired or s.proj.count > 0
		if s.ev_blocked > 0:
			eq(s.player_hp, hp_before, "a blocked shot does not hurt")
	check(blocked > 0, "SNORT stopped enemy shots (%d)" % blocked)
	check(zapped, "SNORT zapped the intruder")
	check(shot_fired, "Snorkast threw a shot")
	check(s.enemies.alive[e] == 0 or s.enemies.hp[e] < hp, "the enemy took damage")
	var many: Array[ItemDef] = []
	for k in 20:
		many.append(snort)
	s.set_items(many)
	eq(s.familiars.size(), CoreSim.MAX_FAMILIARS, "at most 12 familiars (spec §5.4)")
