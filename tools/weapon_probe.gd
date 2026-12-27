extends SceneTree
## v0.16 forced-build probe (docs/plans/v0.16.md §6: "every new weapon on its own"): for every
## weapon of the theme (an item on the treasure pool that changes the shot or swings), the bot
## starts with that one weapon (the bare player, no character kit), plays floors 1..F in god mode
## (so the number is speed, not survival) and never takes another weapon; a weapon with a swing is
## played by the melee bot (SimBot.melee). Prints per weapon the mean seconds to clear an ordinary
## room and its ratio to the median weapon; the plan's band is 0.6x-1.6x (above 1.6x: a dud to buff;
## below 0.6x: fine, overpowered is a feature, but listed).
## godot --headless --path . --script res://tools/weapon_probe.gd [-- --seeds=N --floors=F --only=<id substring>
##   --character=N --first=K --jsonl=PATH]
## (--character: that character's stats, without its kit, with the one weapon; --first: seed offset;
## --jsonl: one line per weapon with the raw sums, merged by tools/balance_report.py)

const NEW_V16 := ["b_nietmachine", "b_perforator", "b_stalen_liniaal", "b_monitorarm", "b_gesplitst_toetsenbord",
	"b_numpad", "b_golfparaplu", "b_kantinedienblad", "b_hoorn_krulsnoer", "b_badgejojo", "b_laptoplader",
	"b_thermosbeker", "b_kantoorplant", "b_ordner", "b_klembord", "b_plakbandhouder", "b_draaistoel", "b_flipover",
	"b_papieren_vliegtuig", "b_labelprinter", "b_roddelcircuit", "b_maandagmail", "b_kalenderuitnodiging",
	"b_printerwachtrij", "b_webcamlampje", "b_bonnetjesrol", "b_stressbal", "b_koffiecups", "b_plakbriefjes",
	"b_lunchbakje", "b_verjaardagstaart", "b_plakbandrol"]


func _init() -> void:
	var seeds := 4
	var floors := 1
	var only := ""
	var character := 0
	var first := 0
	var jsonl := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--floors="):
			floors = int(a.substr(9))
		elif a.begins_with("--only="):
			only = a.substr(7)
		elif a.begins_with("--character="):
			character = int(a.substr(12))
		elif a.begins_with("--first="):
			first = int(a.substr(8))
		elif a.begins_with("--jsonl="):
			jsonl = a.substr(8)
	Balance.force_defaults = true
	var pack := ThemePack.open("b_helpdesk")
	var defs := pack.enemy_defs()
	var char_stats := {}
	var chars: Array = pack.meta.get("characters", {}).get("list", [])
	if character > 0 and character <= chars.size():
		char_stats = chars[character - 1].get("stats", {})
	var weapons: Array[ItemDef] = []
	for it in pack.items:
		if it.pools.has("treasure") and (not it.modules.is_empty() or not it.swing.is_empty()) and it.active.is_empty():
			if only.is_empty() or it.id.contains(only):
				weapons.append(it)
	var rows := []
	for w in weapons:
		var clear_ticks := 0
		var rooms := 0
		var frees := 0
		var ticks := 0
		for k in seeds:
			var code := RngStreams.code_from_entropy(20261223 + first + k)
			var start: Array[ItemDef] = [w]
			var s := CoreSim.new({"seed": code, "items": start, "enemy_defs": defs, "character_stats": char_stats, "wave_sizes": pack.balance.waves(),
				"god_mode": true, "room_templates": pack.room_templates, "band_templates": pack.band_templates, "floor": true, "item_pool": pack.base_items(),
				"floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}), "levels": pack.level_config()})
			var bot := SimBot.new()
			bot.melee = not w.swing.is_empty()
			var room_start := s.tick
			var counted := -1
			var f := 0
			for t in 60 * 60 * 12:
				# One weapon only: the pedestals are taken away before the bot can walk to them.
				s.pickups = s.pickups.filter(func(p): return p.kind != "pedestal")
				bot.decide(s)
				s.step(bot.move, bot.aim, false, false, false)
				frees += s.ev_defeated.size()
				var r := s.floor.room(s.room_id)
				if s.room_cleared_tick == s.tick and counted != s.room_index:
					counted = s.room_index
					if r.kind == "normal" and r.elite < 0:
						rooms += 1
						clear_ticks += s.tick - room_start
				if s.exit_door >= 0:
					s.next_room()
					room_start = s.tick
				if s.ev_floor:
					room_start = s.tick
					f += 1
					if f >= floors:
						break
			ticks += s.tick
		rows.append([w.id, clear_ticks / 60.0 / maxf(rooms, 1), rooms, frees / maxf(ticks / 3600.0, 0.001), not w.swing.is_empty(),
			clear_ticks, frees, ticks])
	var times := rows.map(func(r): return float(r[1]))
	times.sort()
	var median: float = times[times.size() / 2] if not times.is_empty() else 1.0
	if not jsonl.is_empty():
		var out := FileAccess.open(jsonl, FileAccess.WRITE)
		if out == null:
			push_error("weapon_probe: cannot write %s" % jsonl)
			quit(1)
			return
		for r in rows:
			out.store_line(JSON.stringify({"weapon": r[0], "melee": r[4], "character": character, "first": first, "seeds": seeds,
				"floors": floors, "rooms": r[2], "clear_ticks": r[5], "frees": r[6], "ticks": r[7], "new": r[0] in NEW_V16}))
	print("WEAPONS seeds %d, floors %d, god mode, one weapon each; median clear %.1f s" % [seeds, floors, median])
	print("weapon                          kind    clear s  rooms  frees/min  x median  band")
	rows.sort_custom(func(a, b): return a[1] < b[1])
	for r in rows:
		var ratio: float = r[1] / maxf(median, 0.001)
		var band := "ok"
		if ratio > 1.6:
			band = "DUD (buff)"
		elif ratio < 0.6:
			band = "strong"
		print("%-31s %-6s  %7.1f  %5d  %9.1f  %8.2f  %s%s" % [r[0], "melee" if r[4] else "shot", r[1], r[2], r[3], ratio, band,
			"  (v0.16)" if r[0] in NEW_V16 else ""])
	quit()
