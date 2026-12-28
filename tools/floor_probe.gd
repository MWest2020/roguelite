extends SceneTree
## Measures the pace over the game's floors with the bot (docs/reference/tuning.md): the game's
## floors, levels and Token Spend, the bot taking the first weapon on offer and (v0.4, default)
## opening every chest, god mode so a run never ends (hits are counted, not applied). Prints one
## line per floor, averaged over the seeds:
##   min       minutes on the floor
##   lvl       the level when the floor is left
##   build     damage x fire rate against the base stats (weapon modules and familiars on top)
##   items     items carried (weapons and passives), fam: familiars out
##   clear     normal room (not a champion room), entry to clear (mean and median, seconds)
##   champ     v0.5: a champion room (an elite group: the duos, the managers ...), entry to clear
##   <2s       share of normal rooms cleared within 2 s of entering: the "one volley" rooms
##   shots     hit points of an average enemy in the floor's rooms / the player's damage per shot
##   boss      the boss room, entry to clear (seconds)
##   hits/min  hits taken per minute (god mode: counted, not applied)
##   bill      the invoice when the floor is left
## The last line is the whole run: minutes to the end of the last floor measured.
## --human (v0.5): the bot aims like a rough human (SimBot.human: a quarter of the time one step
## off, 15 % not shooting); the pace targets of v0.5 are read with it.
## godot --headless --path . --script res://tools/floor_probe.gd [-- --seeds=N --floors=F --no-levels --no-chests --human]

const GAME := preload("res://game/main.gd")


func _initialize() -> void:
	var seeds := 8
	var floors := 4
	var levels := true
	var chests := true
	var human := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--floors="):
			floors = int(a.substr(9))
		elif a == "--no-levels":
			levels = false
		elif a == "--no-chests":
			chests = false
		elif a == "--human":
			human = true
	var pack := ThemePack.open("b_helpdesk")
	var per := []
	for f in floors:
		per.append({"ticks": 0, "level": 0.0, "dps": 0.0, "items": 0.0, "fam": 0.0, "clears": [], "hits": 0,
			"bill": 0.0, "n": 0, "shots": 0.0, "shots_n": 0, "boss": 0, "boss_n": 0, "dmg": 0.0, "champ": []})
	var base_dps := StatBlock.BASE["damage"] * StatBlock.BASE["fireRate"]
	for k in seeds:
		var code := RngStreams.code_from_entropy(20261205 + k)
		var s := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(),
			"wave_sizes": pack.balance.waves(), "god_mode": true, "room_templates": pack.room_templates, "band_templates": pack.band_templates, "floor": true,
			"item_pool": pack.base_items(), "floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
			"levels": pack.level_config() if levels else {}})
		var bot := SimBot.new()
		bot.open_chests = chests
		bot.human = human
		var floor_start := s.tick
		var hits_start := 0
		var room_start := s.tick
		var f := 0
		var measured_room := -1
		for t in 60 * 60 * 120:
			bot.decide(s)
			s.step(bot.move, bot.aim, bot.use)
			var r := s.floor.room(s.room_id)
			if measured_room != s.room_index and s.enemies.alive_count() > 0 and r.kind == "normal":
				# The room's enemies as they spawned: their hit points against one shot.
				measured_room = s.room_index
				var hp := 0.0
				var n := 0
				for e in s.enemies.count:
					if s.enemies.alive[e] != 0:
						hp += s.enemies.max_hp[e]
						n += 1
				per[f]["shots"] += hp / maxf(n, 1) / maxf(s._damage, 0.01)
				per[f]["shots_n"] += 1
			if s.room_cleared_tick == s.tick:
				if r.kind == "normal" and r.elite >= 0:
					per[f]["champ"].append((s.tick - room_start) / 60.0)
				elif r.kind == "normal":
					per[f]["clears"].append((s.tick - room_start) / 60.0)
				elif r.kind == "boss":
					per[f]["boss"] += s.tick - room_start
					per[f]["boss_n"] += 1
			if s.exit_door >= 0:
				s.next_room()
				room_start = s.tick
			if s.ev_floor:
				per[f]["ticks"] += s.tick - floor_start
				per[f]["level"] += s.level
				per[f]["dps"] += s.stats.get_stat("damage") * s.stats.get_stat("fireRate") / base_dps
				per[f]["dmg"] += s.stats.get_stat("damage")
				per[f]["items"] += s.held.size()
				per[f]["fam"] += s.familiars.size()
				per[f]["hits"] += s.hits_taken - hits_start
				per[f]["bill"] += s.invoice
				per[f]["n"] += 1
				floor_start = s.tick
				hits_start = s.hits_taken
				room_start = s.tick
				f += 1
				if f >= floors:
					break
	print("FLOORS seeds %d, levels %s, chests %s, human %s (bot, god mode, first weapon on offer)" % [seeds, levels, chests, human])
	var run_minutes := 0.0
	for f in floors:
		var p: Dictionary = per[f]
		var n := maxi(int(p["n"]), 1)
		var minutes: float = p["ticks"] / 3600.0 / n
		var clears: Array = p["clears"]
		clears.sort()
		var mean := 0.0
		var quick := 0
		for c in clears:
			mean += c
			if c < 2.0:
				quick += 1
		mean /= maxf(clears.size(), 1)
		var median: float = clears[clears.size() / 2] if not clears.is_empty() else 0.0
		var champ: Array = p["champ"]
		var champ_mean := 0.0
		var champ_max := 0.0
		for c in champ:
			champ_mean += c
			champ_max = maxf(champ_max, c)
		champ_mean /= maxf(champ.size(), 1)
		run_minutes += minutes
		print("FLOOR %2d  n=%d  min %.1f  lvl %.1f  build x%.2f  dmg %.1f  items %.1f  fam %.1f  clear %.1f s (median %.1f)  champ %.1f s (max %.1f, n %d)  <2s %d%%  shots %.1f  boss %.1f s  hits/min %.1f  bill %.2f" % [
			f + 1, p["n"], minutes, p["level"] / n, p["dps"] / n, p["dmg"] / n, p["items"] / n, p["fam"] / n, mean, median, champ_mean, champ_max, champ.size(),
			roundi(100.0 * quick / maxf(clears.size(), 1)), p["shots"] / maxf(p["shots_n"], 1),
			p["boss"] / 60.0 / maxf(p["boss_n"], 1), p["hits"] / maxf(minutes * n, 0.01), p["bill"] / n])
	print("RUN %d floors: %.1f minutes" % [floors, run_minutes])
	quit()
