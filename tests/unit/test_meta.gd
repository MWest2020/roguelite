extends TestCase
## v0.3 start (Mark's playtest of 4 Dec 2026): achievements that unlock items (game/progress.gd,
## the theme's achievements.json) and the onboarding card, the first active item (CoreSim
## _use_card).

const F := preload("res://tests/lib/fixtures.gd")
## Counters game/main.gd feeds (_count_progress).
const COUNTERS := ["freed_total", "freed_pencil", "freed_eraser", "bosses_freed", "rooms_clean", "weapons_one_run",
	"chests_opened", "terminals_read", "screens_broken", "card_on_boss", "fast_floors", "down_in_room_1"]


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
	check(pack.achievements.size() >= 10, "the theme has achievements")
	var ids := {}
	for a in pack.achievements:
		check(not ids.has(a["id"]), "%s is unique" % a["id"])
		ids[a["id"]] = true
		var counter: String = a["counter"]
		if counter.begins_with("down_by_"):
			# v0.6: who ended the run, by an enemy's family or id (game/main.gd).
			var who := counter.substr(8)
			check(pack.enemies.any(func(d): return d.get("family", "") == who or d.get("id", "") == who),
				"%s counts runs ended by an enemy that exists (%s)" % [a["id"], who])
		else:
			check(counter in COUNTERS, "%s counts something the game feeds (%s)" % [a["id"], counter])
		check(a["name"] in pack.string_keys and a["desc"] in pack.string_keys, "%s has a name and a description" % a["id"])
		if a.has("unlocks"):
			var it := pack.item(a["unlocks"])
			check(it != null, "%s unlocks an item that exists" % a["id"])
			if it != null:
				eq(it.unlock, "achievement:" + a["id"], "%s's item waits for it" % a["id"])
	check(ids.has("pencil_neck"), "Pencil Neck (Mark's own) is there")
	check(ids.has("scale_issue"), "Scale issue (Mark's own, 10 Dec 2026) is there")
	for it in pack.items:
		if it.unlock.begins_with("achievement:"):
			check(ids.has(it.unlock.substr(12)), "%s waits for an achievement that exists" % it.id)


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
