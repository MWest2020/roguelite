extends TestCase
## Fixed tick + seeded streams: the same seed and items give the same simulation, tick for tick.

const F := preload("res://tests/lib/fixtures.gd")


func _run(seed_code: String) -> String:
	var items: Array[ItemDef] = [
		F.item("a", [F.mod("split", "onHit"), F.mod("homing", "onFlight")]),
		F.item("b", [F.mod("status", "onHit", {"status": "wet", "chance": 0.5}), F.mod("chain", "onHit")]),
		F.item("c", [F.mod("extra_shots", "onFire", {"count": 2})]),
	]
	var s := CoreSim.new({"seed": seed_code, "items": items, "enemy_defs": [F.WALKER, F.SHOOTER], "wave_sizes": [5, 5], "god_mode": true})
	var bot := SimBot.new()
	for t in 900:
		bot.decide(s)
		s.step(bot.move, bot.aim)
		if s.doors_open:
			s.next_room()
	return s.digest()


func test_same_seed_same_state() -> void:
	eq(_run("DET00001"), _run("DET00001"), "two runs of one seed")


func test_other_seed_other_state() -> void:
	check(_run("DET00001") != _run("DET00002"), "two seeds differ")
