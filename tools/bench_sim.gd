extends SceneTree
## Measures the simulation's tick time for a heavy build (the frametime budget is 33 ms, spec §11).
## godot --headless --path . --script res://tools/bench_sim.gd [-- --ticks=N]

const F := preload("res://tests/lib/fixtures.gd")


func _initialize() -> void:
	var ticks := 1200
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--ticks="):
			ticks = int(a.substr(8))
	var items: Array[ItemDef] = [
		F.item("a", [F.mod("extra_shots", "onFire", {"count": 6, "angle": 8.0}), F.mod("homing", "onFlight")], 1, {"fireRate": {"flat": 10.0}}),
		F.item("b", [F.mod("split", "onHit", {"count": 3}), F.mod("pierce", "onHit", {"count": 3})]),
		F.item("c", [F.mod("status", "onHit", {"status": "wet"}), F.mod("chain", "onHit"), F.mod("wave", "shape")]),
		F.item("d", [F.mod("explode", "onExpire"), F.mod("bounce", "onHit", {"count": 3}), F.mod("accelerate", "onFlight")]),
	]
	var s := CoreSim.new({"seed": "BENCH001", "items": items, "enemy_defs": [F.DUMMY], "wave_sizes": [30], "god_mode": true})
	var bot := SimBot.new()
	var worst := 0
	var total := 0
	var proj_sum := 0
	for t in ticks:
		bot.decide(s)
		var t0 := Time.get_ticks_usec()
		s.step(bot.move, bot.aim if bot.aim >= 0 else t / 20 % 8)
		var dt := Time.get_ticks_usec() - t0
		total += dt
		proj_sum += s.proj.count
		if t > 60:
			worst = maxi(worst, dt)
	print("ticks %d  mean %.2f ms  worst %.2f ms  mean projectiles %d  merges %d  flat %d" % [
		ticks, total / 1000.0 / ticks, worst / 1000.0, proj_sum / ticks, s.proj.merges, s.proj.flat_conversions])
	quit()
