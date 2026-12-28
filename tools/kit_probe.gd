extends SceneTree
## The preview playtest kit (game/playtest_kit.gd; Mark, 28 Dec 2026: "Kun je floor 16 seeden met
## overpowered stats en items?"), measured with the bot. Two modes:
##   --measure   a full run, god mode (hits counted, not applied), floors 1-15 on N seeds: at the
##               entry of floor `--floor` (default 16) it prints the player's stats, level and the
##               items carried, averaged, and how often each item was carried. That is "a strong
##               late run"; the kit is that plus a margin.
##   (default)   a run that starts on floor `--floor` with the kit (as a preview build with
##               `kit=op` does), no god mode: the bot plays that floor until the boss falls or the
##               player goes down. Prints, per seed and in total: cleared or died, half-hearts lost
##               in the rooms and against the boss, the boss fight's seconds, hits taken.
## The kit should leave the floor beatable but not trivial: the bot survives most seeds and
## still loses a fair share of its health to the boss.
## godot --headless --path . --script res://tools/kit_probe.gd [-- --measure --seeds=N --floor=F --kit=op --human --character=N --first=K]

func _initialize() -> void:
	var seeds := 6
	var target := 16
	var measure := false
	var human := false
	var kit := PlaytestKit.OP
	var character := 0
	var first := 0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--floor="):
			target = int(a.substr(8))
		elif a.begins_with("--kit="):
			kit = a.substr(6)
		elif a.begins_with("--first="):
			first = int(a.substr(8))
		elif a.begins_with("--character="):
			character = int(a.substr(12))
		elif a == "--measure":
			measure = true
		elif a == "--human":
			human = true
	var pack := ThemePack.open("b_helpdesk")
	if measure:
		_measure(pack, seeds, target, human, character, first)
	else:
		_kit_run(pack, seeds, target, human, character, kit, first)
	quit()


func _sim(pack: ThemePack, code: String, items: Array[ItemDef], god: bool, character: int) -> CoreSim:
	var char_stats := {}
	var chars: Array = pack.meta.get("characters", {}).get("list", [])
	if character > 0 and character <= chars.size():
		char_stats = chars[character - 1].get("stats", {})
		for id in chars[character - 1].get("start", []):
			var it := pack.item(str(id))
			if it != null and it.active.is_empty():
				items.append(it)
	return CoreSim.new({"seed": code, "items": items, "enemy_defs": pack.enemy_defs(), "character_stats": char_stats,
		"wave_sizes": pack.balance.waves(), "god_mode": god, "room_templates": pack.room_templates, "band_templates": pack.band_templates, "floor": true,
		"item_pool": pack.base_items(), "floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
		"levels": pack.level_config()})


func _stats_line(s: CoreSim) -> Dictionary:
	var out := {"level": s.level, "items": s.held.size()}
	for n in ["health", "damage", "fireRate", "range", "shotSpeed", "moveSpeed", "luck"]:
		out[n] = s.stats.get_stat(n)
	return out


func _measure(pack: ThemePack, seeds: int, target: int, human: bool, character: int, first: int) -> void:
	var sums := {}
	var counts := {}
	var reached := 0
	for k in seeds:
		var code := RngStreams.code_from_entropy(20261228 + first + k)
		var s := _sim(pack, code, [] as Array[ItemDef], true, character)
		var bot := SimBot.new()
		bot.human = human
		var f := 0
		for t in 60 * 60 * 120:
			bot.decide(s)
			_seek_pickups(s, bot)
			s.step(bot.move, bot.aim, bot.use, false, bot.power)
			if s.exit_door >= 0:
				s.next_room()
			if s.ev_floor:
				f += 1
				if f >= target - 1:
					break
		if f < target - 1:
			print("seed %s: stopped on floor %d" % [code, f + 1])
			continue
		reached += 1
		var line := _stats_line(s)
		var ids: Array = s.held.map(func(it): return it.id)
		print("seed %s at floor %d: %s items %s" % [code, target, JSON.stringify(line), ",".join(ids)])
		for key in line:
			sums[key] = sums.get(key, 0.0) + float(line[key])
		for id in ids:
			counts[id] = counts.get(id, 0) + 1
	print("MEASURE %d of %d seeds reached floor %d (god mode, human %s)" % [reached, seeds, target, human])
	for key in sums:
		print("  %-10s %.2f" % [key, sums[key] / maxf(reached, 1)])
	var keys := counts.keys()
	keys.sort_custom(func(a, b): return counts[a] > counts[b])
	print("  carried: " + ", ".join(keys.map(func(id): return "%s %d" % [id, counts[id]])))


func _kit_run(pack: ThemePack, seeds: int, target: int, human: bool, character: int, kit: String, first: int) -> void:
	var cleared := 0
	var room_lost := 0.0
	var boss_lost := 0.0
	var boss_secs := 0.0
	var bosses := 0
	var hits := 0
	var shown := false
	for k in seeds:
		var code := RngStreams.code_from_entropy(20261228 + first + k)
		var s := _sim(pack, code, [] as Array[ItemDef], false, character)
		if s.floor_mode and target > 1:
			s.start_floor(target - 1)
		PlaytestKit.apply(s, pack, kit)
		if not shown:
			shown = true
			print("KIT %s on floor %d: %s" % [kit, target, JSON.stringify(_stats_line(s))])
		var bot := SimBot.new()
		bot.human = human
		var hp_prev := s.player_hp
		var lost_rooms := 0.0
		var lost_boss := 0.0
		var boss_start := -1
		var result := "timeout"
		for t in 60 * 60 * 30:
			bot.decide(s)
			_seek_pickups(s, bot)
			s.step(bot.move, bot.aim, bot.use, false, bot.power)
			var r := s.floor.room(s.room_id)
			if r.kind == "boss" and boss_start < 0:
				boss_start = s.tick
			if s.player_hp < hp_prev:
				if r.kind == "boss":
					lost_boss += hp_prev - s.player_hp
				else:
					lost_rooms += hp_prev - s.player_hp
			hp_prev = s.player_hp
			if s.player_dead:
				result = "DIED in the %s room" % r.kind
				break
			if r.kind == "boss" and s.room_cleared_tick == s.tick:
				result = "cleared"
				cleared += 1
				bosses += 1
				boss_secs += (s.tick - boss_start) / 60.0
				break
			if s.exit_door >= 0:
				s.next_room()
			if s.ev_floor:
				result = "cleared"
				cleared += 1
				break
		room_lost += lost_rooms
		boss_lost += lost_boss
		hits += s.hits_taken
		print("seed %s: %s; lost %.1f half-hearts in rooms, %.1f to the boss (max %.0f), boss %.1f s, hits %d" % [
			code, result, lost_rooms, lost_boss, s.stats.get_stat("health"), (s.tick - boss_start) / 60.0 if boss_start >= 0 else 0.0, s.hits_taken])
	print("KIT %s floor %d: cleared %d of %d; per run: lost %.1f in rooms, %.1f to the boss; boss %.1f s; hits %.1f" % [
		kit, target, cleared, seeds, room_lost / maxf(seeds, 1), boss_lost / maxf(seeds, 1), boss_secs / maxf(bosses, 1), float(hits) / maxf(seeds, 1)])


## When hurt and the room is clear, walk over the hearts and firewalls first (as survival_probe).
func _seek_pickups(s: CoreSim, bot: SimBot) -> void:
	if not s.doors_open or not s.floor_mode:
		return
	var max_hp := s.stats.get_stat("health")
	for p in s.pickups:
		if (p.kind == "heal" and s.player_hp < max_hp) or (p.kind == "shield" and s.player_backup < CoreSim.MAX_BACKUP) or p.kind == "coin":
			bot.move = s.room.steer(s.player_pos, p.pos, CoreSim.PLAYER_BODY)
			bot.use = false
			return
