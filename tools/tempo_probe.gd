extends SceneTree
## Measures the game's tempo with the bot (docs/reference/tuning.md): Theme B's enemies, the
## game's wave sizes and room templates, a new item at every cleared room (as the game does),
## god mode so a run never ends. Prints one line per measure, averaged over the seeds.
## godot --headless --path . --script res://tools/tempo_probe.gd [-- --seeds=N --seconds=S]

const GAME := preload("res://game/main.gd")


func _initialize() -> void:
	var seeds := 20
	var seconds := 120
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--seconds="):
			seconds = int(a.substr(10))
	var pack := ThemePack.open("b_helpdesk")
	var rooms := 0
	var clear_ticks := 0
	var door_ticks := 0
	var doors := 0
	var first_hit_ticks := 0
	var first_hits := 0
	var hits := 0
	var freed := 0
	var shots := 0
	for k in seeds:
		var code := RngStreams.code_from_entropy(20261204 + k)
		var s := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(),
			"wave_sizes": pack.balance.waves(), "god_mode": true, "room_templates": pack.room_templates, "band_templates": pack.band_templates})
		var bot := SimBot.new()
		var held: Array[ItemDef] = []
		var held_ids := []
		var room_start := s.tick
		var hit_seen := false
		var given := false
		for t in seconds * CoreSim.TICKS_PER_SECOND:
			bot.decide(s)
			var before := s.hits_taken
			s.step(bot.move, bot.aim)
			shots += s.ev_fired
			if s.hits_taken > before and not hit_seen:
				hit_seen = true
				first_hit_ticks += s.tick - room_start
				first_hits += 1
			if s.doors_open and not given:
				given = true
				rooms += 1
				clear_ticks += s.room_cleared_tick - room_start
				var it := LootTable.draw(s.rng.loot, pack.items, "treasure", held_ids)
				if it != null:
					held.append(it)
					held_ids.append(it.id)
					s.set_items(held)
			if s.exit_door >= 0:
				doors += 1
				door_ticks += s.tick - s.room_cleared_tick
				s.next_room()
				room_start = s.tick
				hit_seen = false
				given = false
		hits += s.hits_taken
		freed += s.defeated_total
	var minutes := seeds * seconds / 60.0
	var tps := float(CoreSim.TICKS_PER_SECOND)
	print("TEMPO seeds %d x %d s (bot, god mode, an item per cleared room)" % [seeds, seconds])
	print("TEMPO player move %.0f u/s  fire rate %.2f /s  shot speed %.0f u/s" % [
		StatBlock.BASE["moveSpeed"] * StatBlock.MOVE_SPEED_PX, StatBlock.BASE["fireRate"], StatBlock.BASE["shotSpeed"] * StatBlock.SHOT_SPEED_PX])
	print("TEMPO rooms cleared per minute %.2f" % (rooms / minutes))
	print("TEMPO room start to clear %.1f s (mean of %d rooms)" % [clear_ticks / tps / maxi(rooms, 1), rooms])
	print("TEMPO clear to through the door %.2f s (mean of %d)" % [door_ticks / tps / maxi(doors, 1), doors])
	print("TEMPO room start to the first hit (contact or shot) %.1f s (%d rooms with a hit)" % [first_hit_ticks / tps / maxi(first_hits, 1), first_hits])
	print("TEMPO hits taken per minute %.1f" % (hits / minutes))
	print("TEMPO colleagues freed per minute %.1f" % (freed / minutes))
	print("TEMPO player shots per minute %.0f" % (shots / minutes))
	quit()
