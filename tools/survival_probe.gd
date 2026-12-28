extends SceneTree
## Measures difficulty with the bot playing for real (docs/reference/tuning.md, "Difficulty against
## the Isaac-like curve"): no god mode, so a run ends when uptime hits zero. The bot opens chests,
## walks over hearts and firewalls when it is hurt, and (with --human) aims like a rough human
## (SimBot.human). It never buys, never uses its active item and never dodges on purpose beyond
## SimBot's sidestep of close shots, so read the numbers as a floor for a careful human, not a
## ceiling. Prints, over the seeds:
##   per floor: runs that reached it, runs that died on it (survival = cleared / reached), hits
##   and half-hearts lost per normal room, per champion room and per boss, the boss fight time,
##   the share of the player's max uptime one boss fight costs, and minutes on the floor;
##   deaths by cause: which enemy hit last (contact, or the nearest shooter when a shot hit);
##   run length: minutes to death or to the end of the last floor.
## Cause attribution is a probe heuristic (the sim does not record who hit): contact means an
## enemy body within reach on the hit tick; otherwise the nearest enemy that has an attack.
## godot --headless --path . --script res://tools/survival_probe.gd [-- --seeds=N --floors=F --human --no-chests --first=K --json=PATH --character=N --god]
## (--first: seed offset, to split a long measurement over processes; --json: raw sums to merge)

func _initialize() -> void:
	var seeds := 20
	var floors := 14
	var chests := true
	var human := false
	var first := 0
	var json_path := ""
	## v0.9 (#51): --character=N (1-based) plays that character's stats and start weapon (no
	## active items: the bot never uses one); 0 (default) plays the bare v0.8 player.
	var character := 0
	## v0.14: --god plays every floor without dying (the sim's god mode: hits still count), so
	## the hits per room compare two builds without the noise of which runs die where.
	var god := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--floors="):
			floors = int(a.substr(9))
		elif a.begins_with("--first="):
			first = int(a.substr(8))
		elif a.begins_with("--json="):
			json_path = a.substr(7)
		elif a == "--no-chests":
			chests = false
		elif a == "--human":
			human = true
		elif a == "--god":
			god = true
		elif a.begins_with("--character="):
			character = int(a.substr(12))
	var pack := ThemePack.open("b_helpdesk")
	var defs: Array = pack.enemy_defs()
	var per := []
	for f in floors:
		per.append({"reached": 0, "died": 0, "ticks": 0, "rooms": 0, "room_hits": 0, "room_lost": 0.0,
			"champs": 0, "champ_hits": 0, "champ_lost": 0.0, "boss": 0, "boss_hits": 0, "boss_lost": 0.0,
			"boss_ticks": 0, "boss_share": 0.0, "clear_ticks": 0, "max_hp": 0.0, "dmg": 0.0})
	var causes := {}
	var death_kind := {}
	var run_minutes: Array = []
	## v0.15b per run: [the floor the legendary Pin was planned for (0-based, -1: none), the floor
	## the bot took it on (-1: never), Super Senior transformations, the highest tier].
	var legend: Array = []
	for k in seeds:
		var code := RngStreams.code_from_entropy(20261211 + first + k)
		var start: Array[ItemDef] = []
		var char_stats := {}
		var chars: Array = pack.meta.get("characters", {}).get("list", [])
		if character > 0 and character <= chars.size():
			char_stats = chars[character - 1].get("stats", {})
			for id in chars[character - 1].get("start", []):
				var it := pack.item(str(id))
				if it != null and it.active.is_empty():
					start.append(it)
		var s := CoreSim.new({"seed": code, "items": start, "enemy_defs": defs, "character_stats": char_stats,
			"wave_sizes": pack.balance.waves(), "god_mode": god, "room_templates": pack.room_templates, "band_templates": pack.band_templates, "floor": true,
			"item_pool": pack.base_items(), "floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
			"levels": pack.level_config()})
		var bot := SimBot.new()
		bot.open_chests = chests
		bot.human = human
		var f := 0
		per[0]["reached"] += 1
		var floor_start := s.tick
		var room_start := s.tick
		var room_hits0 := 0
		var room_lost := 0.0
		var hp_prev := s.player_hp
		var hits_prev := 0
		var last_cause := "unknown"
		var counted_room := -1
		var planned := -1
		for pf in s.legendary_plan:
			planned = int(pf)
		var taken := -1
		var transforms := 0
		var top_tier := 0
		for t in 60 * 60 * 90:
			bot.decide(s)
			_seek_pickups(s, bot)
			s.step(bot.move, bot.aim, bot.use, false, bot.power)
			if s.ev_senior > 0:
				transforms += 1
				top_tier = maxi(top_tier, s.ev_senior)
			if taken < 0 and s.held.any(func(it): return not it.legendary.is_empty()):
				taken = f
			if s.hits_taken > hits_prev:
				hits_prev = s.hits_taken
				last_cause = _cause(s, defs)
			if s.player_hp < hp_prev:
				room_lost += hp_prev - s.player_hp
			hp_prev = s.player_hp
			var r := s.floor.room(s.room_id)
			if s.player_dead:
				per[f]["died"] += 1
				per[f]["ticks"] += s.tick - floor_start
				causes[last_cause] = causes.get(last_cause, 0) + 1
				var kind: String = "boss" if r.kind == "boss" else ("champion" if r.elite >= 0 else r.kind)
				death_kind[kind] = death_kind.get(kind, 0) + 1
				run_minutes.append(s.tick / 3600.0)
				break
			if s.room_cleared_tick == s.tick and counted_room != s.room_index:
				counted_room = s.room_index
				var hits := s.hits_taken - room_hits0
				if r.kind == "boss":
					per[f]["boss"] += 1
					per[f]["boss_hits"] += hits
					per[f]["boss_lost"] += room_lost
					per[f]["boss_ticks"] += s.tick - room_start
					per[f]["boss_share"] += room_lost / maxf(s.stats.get_stat("health"), 1.0)
				elif r.kind == "normal" and r.elite >= 0:
					per[f]["champs"] += 1
					per[f]["champ_hits"] += hits
					per[f]["champ_lost"] += room_lost
				elif r.kind == "normal":
					per[f]["rooms"] += 1
					per[f]["room_hits"] += hits
					per[f]["room_lost"] += room_lost
					per[f]["clear_ticks"] += s.tick - room_start
			if s.exit_door >= 0:
				s.next_room()
				room_start = s.tick
				room_hits0 = s.hits_taken
				room_lost = 0.0
			if s.ev_floor:
				per[f]["ticks"] += s.tick - floor_start
				per[f]["max_hp"] += s.stats.get_stat("health")
				per[f]["dmg"] += s.stats.get_stat("damage")
				floor_start = s.tick
				room_start = s.tick
				room_hits0 = s.hits_taken
				room_lost = 0.0
				f += 1
				if f >= floors:
					run_minutes.append(s.tick / 3600.0)
					break
				per[f]["reached"] += 1
		legend.append([planned, taken, transforms, top_tier])
	print("SURVIVAL seeds %d, floors %d, chests %s, human %s (bot, no god mode)" % [seeds, floors, chests, human])
	print("floor  reached  died  survive  room: hits  lost(½)  clear s | champ: hits  lost | boss: hits  lost  share  time s | min  maxhp  dmg")
	for f in floors:
		var p: Dictionary = per[f]
		if p["reached"] == 0:
			break
		var cleared: int = p["reached"] - p["died"]
		print("%5d  %7d  %4d  %6d%%  %10.2f  %7.2f  %7.1f | %11.2f  %4.2f | %10.2f  %4.2f  %4d%%  %6.1f | %3.1f  %5.1f  %4.1f" % [
			f + 1, p["reached"], p["died"], roundi(100.0 * cleared / maxf(p["reached"], 1)),
			float(p["room_hits"]) / maxf(p["rooms"], 1), p["room_lost"] / maxf(p["rooms"], 1), p["clear_ticks"] / 60.0 / maxf(p["rooms"], 1),
			float(p["champ_hits"]) / maxf(p["champs"], 1), p["champ_lost"] / maxf(p["champs"], 1),
			float(p["boss_hits"]) / maxf(p["boss"], 1), p["boss_lost"] / maxf(p["boss"], 1), roundi(100.0 * p["boss_share"] / maxf(p["boss"], 1)),
			p["boss_ticks"] / 60.0 / maxf(p["boss"], 1), p["ticks"] / 3600.0 / maxf(p["reached"], 1),
			p["max_hp"] / maxf(cleared, 1), p["dmg"] / maxf(cleared, 1)])
	var keys := causes.keys()
	keys.sort_custom(func(a, b): return causes[a] > causes[b])
	var parts := []
	for c in keys:
		parts.append("%s %d" % [c, causes[c]])
	print("DEATHS by cause: %s" % ", ".join(parts))
	print("DEATHS by room: %s" % str(death_kind))
	run_minutes.sort()
	var mean := 0.0
	for m in run_minutes:
		mean += m
	print("RUN minutes: mean %.1f, median %.1f, finished %d of %d" % [mean / maxf(run_minutes.size(), 1),
		run_minutes[run_minutes.size() / 2] if not run_minutes.is_empty() else 0.0,
		seeds - per.reduce(func(acc, p): return acc + p["died"], 0), seeds])
	if not json_path.is_empty():
		# Raw sums, so several processes (--first=K) can be merged.
		var out := FileAccess.open(json_path, FileAccess.WRITE)
		out.store_string(JSON.stringify({"per": per, "causes": causes, "death_kind": death_kind, "run_minutes": run_minutes, "seeds": seeds, "legend": legend}))
	quit()


## When hurt and the room is clear, walk over the hearts and firewalls first (a human does).
func _seek_pickups(s: CoreSim, bot: SimBot) -> void:
	if not s.doors_open or not s.floor_mode:
		return
	var max_hp := s.stats.get_stat("health")
	for p in s.pickups:
		if (p.kind == "heal" and s.player_hp < max_hp) or (p.kind == "shield" and s.player_backup < CoreSim.MAX_BACKUP) or p.kind == "coin":
			bot.move = s.room.steer(s.player_pos, p.pos, CoreSim.PLAYER_BODY)
			bot.use = false
			return


func _cause(s: CoreSim, defs: Array) -> String:
	var pp := s.player_pos
	var best := -1
	var best_d := INF
	for e in s.enemies.count:
		if s.enemies.alive[e] == 0:
			continue
		var d: float = s.enemies.pos[e].distance_to(pp)
		if d <= s.enemies.radius[e] + CoreSim.PLAYER_CONTACT + 4.0:
			return "%s (contact)" % defs[s.enemies.type[e]].get("id", "?")
		if not (defs[s.enemies.type[e]].get("attacks", []) as Array).is_empty() and d < best_d:
			best_d = d
			best = e
	if best >= 0:
		return "%s (shot)" % defs[s.enemies.type[best]].get("id", "?")
	return "unknown"
