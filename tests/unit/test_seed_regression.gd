extends TestCase
## Spec §11 test 3: 50 fixed seeds give an identical layout and loot after every build.
## The goldens in tests/golden/seeds.json pin them across builds and machines, readable: per
## seed the obstacles and enemy spawns of the first rooms (with the game's own wave sizes) and
## the first loot draws from the theme's treasure pool. Layout and loot draws are integer or
## exact-float work, so they are platform-stable.
## When the goldens must change, rewrite them with `-- --update-golden` in the same PR and let
## the diff show what moved: a change to room generation changes `rooms`; a content PR that adds
## or removes treasure items (or enemy types) changes `loot` (or the enemy indices in `rooms`),
## and nothing else should move.
## The full simulation (floats) is checked for run-to-run identity, not against goldens.

const GOLDEN := "res://tests/golden/seeds.json"
const SEEDS := 50
const ROOMS := 3
const LOOT_DRAWS := 10


static func seed_codes() -> Array[String]:
	var out: Array[String] = []
	for k in SEEDS:
		out.append(RngStreams.code_from_entropy(20261203 + k))
	return out


## The game's wave sizes, so the goldens pin rooms the game actually builds.
const GAME := preload("res://game/main.gd")


static func layout_and_loot(seed_code: String, items: Array[ItemDef], enemy_types: int, templates: Array = []) -> Dictionary:
	var rng := RngStreams.new(seed_code)
	var rooms := []
	for r in ROOMS:
		var room := RoomLayout.generate(rng.layout, r, enemy_types, GAME.WAVES, templates)
		var obstacles := []
		for o in room.obstacles:
			obstacles.append("%d,%d %dx%d" % [o.position.x, o.position.y, o.size.x, o.size.y])
		var waves := []
		for wave in room.waves:
			var spawns := []
			for e in wave:
				spawns.append("%d@%d,%d" % [e[0], e[1].x, e[1].y])
			waves.append(" ".join(spawns))
		rooms.append({"template": "%d%s" % [room.template, "m" if room.mirrored else ""], "obstacles": " | ".join(obstacles), "waves": waves})
	var held := []
	for k in LOOT_DRAWS:
		var it := LootTable.draw(rng.loot, items, "treasure", held)
		held.append(it.id if it != null else "-")
	return {"rooms": rooms, "loot": " ".join(held)}


func test_fixed_seeds_match_goldens() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var got := {}
	for code in seed_codes():
		got[code] = layout_and_loot(code, pack.base_items(), pack.ordinary_enemy_types(), pack.room_templates)
	if has_flag("update-golden"):
		var f := FileAccess.open(GOLDEN, FileAccess.WRITE)
		f.store_string(JSON.stringify(got, "  ", true) + "\n")
		f.close()
		print("     wrote %s" % GOLDEN)
		return
	var want = JSON.parse_string(FileAccess.get_file_as_string(GOLDEN))
	if not check(want is Dictionary, "%s is missing or not JSON (run with --update-golden once)" % GOLDEN):
		return
	eq(want.size(), SEEDS, "golden count")
	for code in got:
		var w: Dictionary = want.get(code, {})
		if not check(not w.is_empty(), "seed %s has no golden" % code):
			continue
		eq(got[code]["loot"], w.get("loot", ""), "seed %s loot" % code)
		for r in ROOMS:
			eq(got[code]["rooms"][r]["template"], w["rooms"][r].get("template", ""), "seed %s room %d template" % [code, r])
			eq(got[code]["rooms"][r]["obstacles"], w["rooms"][r]["obstacles"], "seed %s room %d obstacles" % [code, r])
			eq(got[code]["rooms"][r]["waves"], w["rooms"][r]["waves"], "seed %s room %d enemy spawns" % [code, r])


func test_same_seed_twice_identical() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for code in seed_codes():
		eq(layout_and_loot(code, pack.items, pack.ordinary_enemy_types(), pack.room_templates), layout_and_loot(code, pack.items, pack.ordinary_enemy_types(), pack.room_templates), "seed %s twice" % code)


## Spec §3: "zodat de loot niet verandert als je anders speelt". Fighting draws from the combat
## stream only; the layout and loot streams are untouched.
func test_loot_independent_of_play() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for code in seed_codes().slice(0, 5):
		var played := CoreSim.new({"seed": code, "items": [pack.item("b_gemorste_koffie"), pack.item("b_stroompiek")] as Array[ItemDef],
			"enemy_defs": pack.enemy_defs(), "wave_sizes": [5, 6], "god_mode": true, "room_templates": pack.room_templates, "band_templates": pack.band_templates})
		var bot := SimBot.new()
		for t in 900:
			bot.decide(played)
			played.step(bot.move, bot.aim)
		var fresh := RngStreams.new(code)
		RoomLayout.generate(fresh.layout, 0, pack.ordinary_enemy_types(), [5, 6], pack.room_templates)
		for k in 5:
			eq(played.rng.loot.randi(), fresh.loot.randi(), "seed %s loot draw %d after 15 s of combat" % [code, k])
		check(played.rng.combat.state != fresh.combat.state, "seed %s: combat did draw" % code)


func test_full_sim_identical() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for code in seed_codes().slice(0, 4):
		var digests := []
		for rep in 2:
			var items: Array[ItemDef] = [pack.item("b_recursief_ticket"), pack.item("b_reply_all"), pack.item("b_tentakel_muis"), pack.item("b_stroompiek")]
			var s := CoreSim.new({"seed": code, "items": items, "enemy_defs": pack.enemy_defs(), "wave_sizes": [6, 6], "god_mode": true,
				"room_templates": pack.room_templates, "band_templates": pack.band_templates})
			var bot := SimBot.new()
			for t in 900:
				bot.decide(s)
				s.step(bot.move, bot.aim)
				if s.exit_door >= 0:
					s.next_room()
			digests.append(s.digest())
		eq(digests[0], digests[1], "seed %s: two runs, same state" % code)
