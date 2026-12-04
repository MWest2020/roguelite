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
		check(a["counter"] in COUNTERS, "%s counts something the game feeds (%s)" % [a["id"], a["counter"]])
		check(a["name"] in pack.string_keys and a["desc"] in pack.string_keys, "%s has a name and a description" % a["id"])
		if a.has("unlocks"):
			var it := pack.item(a["unlocks"])
			check(it != null, "%s unlocks an item that exists" % a["id"])
			if it != null:
				eq(it.unlock, "achievement:" + a["id"], "%s's item waits for it" % a["id"])
	check(ids.has("pencil_neck"), "Pencil Neck (Mark's own) is there")
	for it in pack.items:
		if it.unlock.begins_with("achievement:"):
			check(ids.has(it.unlock.substr(12)), "%s waits for an achievement that exists" % it.id)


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
