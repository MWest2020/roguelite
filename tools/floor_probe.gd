extends SceneTree
## Measures the v0.3 pace with the bot (docs/reference/tuning.md): the game's floors, levels and
## Token Spend, the bot taking the first weapon on offer, god mode so a run never ends (hits are
## counted, not applied). Prints one line per floor, averaged over the seeds: minutes on the floor,
## the level and the build (damage x fire rate) when the floor is left, room clear time, hits taken
## per minute and the invoice.
## godot --headless --path . --script res://tools/floor_probe.gd [-- --seeds=N --floors=F --no-levels]

const GAME := preload("res://game/main.gd")


func _initialize() -> void:
	var seeds := 8
	var floors := 4
	var levels := true
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--floors="):
			floors = int(a.substr(9))
		elif a == "--no-levels":
			levels = false
	var pack := ThemePack.open("b_helpdesk")
	var per := []
	for f in floors:
		per.append({"ticks": 0, "level": 0.0, "dps": 0.0, "rooms": 0, "clear": 0, "hits": 0, "bill": 0.0, "n": 0})
	var base_dps := StatBlock.BASE["damage"] * StatBlock.BASE["fireRate"]
	for k in seeds:
		var code := RngStreams.code_from_entropy(20261205 + k)
		var s := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(),
			"wave_sizes": GAME.WAVES, "god_mode": true, "room_templates": pack.room_templates, "floor": true,
			"item_pool": pack.items, "floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
			"levels": pack.level_config() if levels else {}})
		var bot := SimBot.new()
		var floor_start := s.tick
		var hits_start := 0
		var room_start := s.tick
		var f := 0
		for t in 60 * 60 * 25:
			bot.decide(s)
			s.step(bot.move, bot.aim)
			if s.room_cleared_tick == s.tick and s.floor.room(s.room_id).kind == "normal":
				per[f]["rooms"] += 1
				per[f]["clear"] += s.tick - room_start
			if s.exit_door >= 0:
				s.next_room()
				room_start = s.tick
			if s.ev_floor:
				per[f]["ticks"] += s.tick - floor_start
				per[f]["level"] += s.level
				per[f]["dps"] += s.stats.get_stat("damage") * s.stats.get_stat("fireRate") / base_dps
				per[f]["hits"] += s.hits_taken - hits_start
				per[f]["bill"] += s.invoice
				per[f]["n"] += 1
				floor_start = s.tick
				hits_start = s.hits_taken
				f += 1
				if f >= floors:
					break
	print("FLOORS seeds %d, levels %s (bot, god mode, first weapon on offer)" % [seeds, levels])
	for f in floors:
		var p: Dictionary = per[f]
		var n := maxi(int(p["n"]), 1)
		var minutes: float = p["ticks"] / 3600.0 / n
		print("FLOOR %d  n=%d  %.1f min  level %.1f  build x%.2f  room clear %.1f s  hits/min %.1f  bill %.2f" % [
			f + 1, p["n"], minutes, p["level"] / n, p["dps"] / n, p["clear"] / 60.0 / maxi(int(p["rooms"]), 1),
			p["hits"] / maxf(minutes * n, 0.01), p["bill"] / n])
	quit()
