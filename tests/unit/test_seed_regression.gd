extends TestCase
## Spec §11 test 3: 50 fixed seeds give an identical layout and loot after every build.
## The goldens in tests/golden/seeds.json pin them across builds and machines (layout and loot
## draws are integer or exact-float work, so they are platform-stable). An intended change to
## room generation or loot rewrites them with `-- --update-golden`, in its own reviewed commit.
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


static func layout_and_loot(seed_code: String, items: Array[ItemDef], enemy_types: int) -> String:
	var rng := RngStreams.new(seed_code)
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	for r in ROOMS:
		RoomLayout.generate(rng.layout, r, enemy_types, [5, 6]).digest(ctx)
	var held := []
	for k in LOOT_DRAWS:
		var it := LootTable.draw(rng.loot, items, "treasure", held)
		held.append(it.id if it != null else "-")
	ctx.update(",".join(held).to_utf8_buffer())
	return ctx.finish().hex_encode().substr(0, 16)


func test_fixed_seeds_match_goldens() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var got := {}
	for code in seed_codes():
		got[code] = layout_and_loot(code, pack.items, pack.enemies.size())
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
		eq(got[code], want.get(code, ""), "seed %s layout+loot" % code)


func test_same_seed_twice_identical() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for code in seed_codes():
		eq(layout_and_loot(code, pack.items, pack.enemies.size()), layout_and_loot(code, pack.items, pack.enemies.size()), "seed %s twice" % code)


## Spec §3: "zodat de loot niet verandert als je anders speelt". Fighting draws from the combat
## stream only; the layout and loot streams are untouched.
func test_loot_independent_of_play() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for code in seed_codes().slice(0, 5):
		var played := CoreSim.new({"seed": code, "items": [pack.item("b_gemorste_koffie"), pack.item("b_stroompiek")] as Array[ItemDef],
			"enemy_defs": pack.enemy_defs(), "wave_sizes": [5, 6], "god_mode": true})
		var bot := SimBot.new()
		for t in 900:
			bot.decide(played)
			played.step(bot.move, bot.aim)
		var fresh := RngStreams.new(code)
		RoomLayout.generate(fresh.layout, 0, pack.enemies.size(), [5, 6])
		for k in 5:
			eq(played.rng.loot.randi(), fresh.loot.randi(), "seed %s loot draw %d after 15 s of combat" % [code, k])
		check(played.rng.combat.state != fresh.combat.state, "seed %s: combat did draw" % code)


func test_full_sim_identical() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for code in seed_codes().slice(0, 4):
		var digests := []
		for rep in 2:
			var items: Array[ItemDef] = [pack.item("b_recursief_ticket"), pack.item("b_reply_all"), pack.item("b_tentakel_muis"), pack.item("b_stroompiek")]
			var s := CoreSim.new({"seed": code, "items": items, "enemy_defs": pack.enemy_defs(), "wave_sizes": [6, 6], "god_mode": true})
			var bot := SimBot.new()
			for t in 900:
				bot.decide(s)
				s.step(bot.move, bot.aim)
				if s.exit_door >= 0:
					s.next_room()
			digests.append(s.digest())
		eq(digests[0], digests[1], "seed %s: two runs, same state" % code)
