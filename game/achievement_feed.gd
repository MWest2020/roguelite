class_name AchievementFeed
extends RefCounted
## Feeds the achievement counters (game/progress.gd) from the simulation's per-tick events
## (v0.3 start in game/main.gd; v0.8, Mark's humour sheet section D: about 1000 achievements, so
## the bookkeeping moved here). Read-only on the sim: nothing here changes the simulation or draws
## from its RNG streams, so the bot's balance numbers stay what they were. The counter names are
## the vocabulary of achievements.json and achievements_systematic.json (tests/unit/test_meta.gd
## checks that every achievement counts something fed here).

## Counters fed by name. Prefixed ones (freed_<id>, down_by_<family or id>, boss_nohit_<id>,
## boss_fast_<id>, boss_slow_<id>, floor_clean_<n>, down_on_floor_<n>, event_<ID>, reaction_<a>_<b>,
## active_<effect>, pick_<item>, win_with_<item>) are in PREFIXES.
const COUNTERS := ["freed_total", "freed_pencil", "freed_eraser", "bosses_freed", "elites_freed", "rooms_clean",
	"rooms_cleared", "weapons_one_run", "items_one_run", "items_picked", "chests_opened", "terminals_read",
	"screens_broken", "card_on_boss", "fast_floors", "down_in_room_1", "deaths", "boss_slow", "boss_streak",
	"floor_best", "floors_clean", "quarters_done", "q3_done", "runs_won", "overtime_best", "events_seen", "alarms", "rams",
	"wall_crashes", "talk_concierge", "talk_holdout", "quests_done", "trades_done", "canteen_bought",
	"canteen_broke", "vending_used", "vending_empty", "review_good", "review_bad", "multikill", "infights_room",
	"infights_total", "reactions_total", "computer_chain", "actives_used", "coins", "invoice_best", "level_best",
	"shots", "runs_started", "down_fast", "down_own_item", "down_rich", "down_boss_room", "down_full_uptime_room",
	"clock_friday_late", "clock_monday_early", "clock_night", "clock_weekend", "clock_lunch", "clock_1700",
	"clock_xmas", "clock_newyear", "clock_april1", "clock_july1", "days_played", "play_streak"]
const PREFIXES := ["freed_", "down_by_", "boss_nohit_", "boss_fast_", "boss_slow_", "floor_clean_", "down_on_floor_",
	"event_", "reaction_", "active_", "pick_", "win_with_", "self_"]
const BOSS_FAST := 30.0
const BOSS_SLOW := 180.0
const FAST_FLOOR := 180.0
const DOWN_FAST := 5.0
const RICH := 500
const MULTIKILL_WINDOW := 1.0
const CHAIN_WINDOW := 1.5

var progress: Progress
var pack: ThemePack
var _room_tick := 0
var _room_hits := 0
var _room_full := false
var _room_infights := 0
var _floor_tick := 0
var _floor_hits := 0
var _boss_tick := -1
var _boss_hits := 0
var _picks := 0
var _weapons := 0
var _read_rooms := {}
var _event_rooms := {}
var _kill_ticks: Array[int] = []
var _break_ticks: Array[int] = []
var _down := false
var _started := false


func _init(p: Progress, theme: ThemePack) -> void:
	progress = p
	pack = theme


## A counter's name is one the feed knows (for the test of the theme's achievements).
static func feeds(counter: String) -> bool:
	if counter in COUNTERS:
		return true
	for p in PREFIXES:
		if counter.begins_with(p):
			return true
	return false


## The real-clock counters of a run that starts at `t` (Time.get_datetime_dict_from_system()).
static func clock_counters(t: Dictionary) -> Array:
	var out := []
	var wd := int(t["weekday"])
	var hm := int(t["hour"]) * 60 + int(t["minute"])
	var weekday := wd >= 1 and wd <= 5
	if wd == 5 and hm >= 16 * 60 + 58:
		out.append("clock_friday_late")
	if wd == 1 and hm < 9 * 60:
		out.append("clock_monday_early")
	if int(t["hour"]) < 5:
		out.append("clock_night")
	if not weekday:
		out.append("clock_weekend")
	if int(t["hour"]) == 12:
		out.append("clock_lunch")
	if weekday and hm >= 17 * 60 and hm <= 17 * 60 + 5:
		out.append("clock_1700")
	var m := int(t["month"])
	var d := int(t["day"])
	if m == 12 and d >= 24 and d <= 26:
		out.append("clock_xmas")
	if m == 1 and d == 1:
		out.append("clock_newyear")
	if m == 4 and d == 1:
		out.append("clock_april1")
	if m == 7 and d == 1:
		out.append("clock_july1")
	return out


## A new run (the sim is new): the per-run bookkeeping starts again.
func reset(sim: CoreSim) -> void:
	_room_tick = sim.tick
	_room_hits = sim.hits_taken
	_room_full = true
	_room_infights = 0
	_floor_tick = sim.tick
	_floor_hits = sim.hits_taken
	_boss_tick = -1
	_picks = 0
	_weapons = 0
	_read_rooms.clear()
	_event_rooms.clear()
	_kill_ticks.clear()
	_break_ticks.clear()
	_down = false
	_started = false


## This tick's counters; returns the achievements earned (dictionaries).
func tick(sim: CoreSim) -> Array:
	var got := []
	var defs: Array = pack.enemy_defs()
	var tps := CoreSim.TICKS_PER_SECOND
	if not _started:
		_started = true
		got += _run_started()
	var skin: String = sim.build.skin.get("item", "")
	var room := sim.floor.room(sim.room_id) if sim.floor_mode else null
	# Freed colleagues and bosses.
	for ev in sim.ev_defeated:
		var def: Dictionary = defs[ev[1]]
		var id := str(def.get("id", ""))
		got += progress.add("freed_total")
		got += progress.add("freed_" + id)
		if skin == "b_mulder":
			got += progress.add("freed_pencil")
		elif skin == "b_vieze_bordenwisser":
			got += progress.add("freed_eraser")
		# v0.16: freed while it carried a status (freed_<status id>) and freed by a swing (freed_melee).
		if ev.size() > 4:
			for k in ev[3]:
				got += progress.add("freed_" + sim.statuses.ids[k])
			if ev[4]:
				got += progress.add("freed_melee")
		_kill_ticks.append(sim.tick)
		if ev[2] == 2:
			got += progress.add("bosses_freed")
			if _boss_tick >= 0:
				var secs := (sim.tick - _boss_tick) / float(tps)
				if sim.hits_taken == _boss_hits:
					got += progress.add("boss_nohit_" + id)
				if secs < BOSS_FAST:
					got += progress.add("boss_fast_" + id)
				if secs > BOSS_SLOW:
					got += progress.add("boss_slow_" + id)
					got += progress.add("boss_slow")
			if id == "boss_cthulhu":
				got += progress.add("quarters_done")
				for it in sim.held:
					got += progress.add("win_with_" + it.id)
	# v0.16 a status that landed on you (self_<status id>).
	for k in sim.ev_p_status:
		if k >= 0:
			got += progress.add("self_" + sim.statuses.ids[k])
	while not _kill_ticks.is_empty() and sim.tick - _kill_ticks[0] >= int(MULTIKILL_WINDOW * tps):
		_kill_ticks.pop_front()
	if not sim.ev_defeated.is_empty():
		got += progress.add("multikill", _kill_ticks.size(), true)
	if sim.ev_final and sim.floor_index == 13:
		got += progress.add("runs_won")
	# Lore phase 4: Rack 0 switched off (the quarter 3 ending; the Power Button's unlock).
	if sim.ev_power_off:
		got += progress.add("q3_done")
	# Rooms.
	if sim.ev_room:
		_room_tick = sim.tick
		_room_hits = sim.hits_taken
		_room_full = sim.player_hp >= sim.stats.get_stat("health")
		_room_infights = 0
		if room != null and room.kind == "boss" and not room.cleared:
			_boss_tick = sim.tick
			_boss_hits = sim.hits_taken
	if sim.room_cleared_tick == sim.tick and sim.floor_mode and room != null and room.kind != "start":
		got += progress.add("rooms_cleared")
		if sim.hits_taken == _room_hits:
			got += progress.add("rooms_clean")
		if room.elite >= 0 and not room.congregation:
			got += progress.add("elites_freed")
	# A room's event counts once per run (the hosts file can send you back into its room).
	if not sim.ev_event.is_empty() and not _event_rooms.has(sim.room_index):
		_event_rooms[sim.room_index] = true
		got += progress.add("event_" + sim.ev_event)
		got += progress.add("events_seen")
	got += progress.add("alarms") if sim.ev_alarm else []
	got += progress.add("rams", sim.ev_rams.size()) if not sim.ev_rams.is_empty() else []
	got += progress.add("wall_crashes") if sim.ev_crash == "wall" else []
	# Items.
	var picked: Array = []
	for ev in sim.ev_pickups:
		# v0.15b: a legendary item on its own pedestal is no weapon.
		if ev[0] == "pedestal" and (ev[1] == null or ev[1].legendary.is_empty()):
			_weapons += 1
			got += progress.add("weapons_one_run", _weapons, true)
		if ev[1] != null:
			picked.append(ev[1])
	for ev in sim.ev_opened:
		if ev[1] != null:
			picked.append(ev[1])
	for ev in sim.ev_shop:
		if ev[0] == "bought" and ev[1] != null:
			picked.append(ev[1])
	for ev in sim.ev_review:
		if ev[0] and ev.size() > 2 and ev[2] != null:
			picked.append(ev[2])
	for ev in sim.ev_npc:
		if ev[0] == "concierge" and ev[1] in ["done", "already"] and ev[2] is ItemDef:
			picked.append(ev[2])
	for it in picked:
		_picks += 1
		got += progress.add("items_picked")
		got += progress.add("pick_" + str(it.id))
	if not picked.is_empty():
		got += progress.add("items_one_run", _picks, true)
	got += progress.add("chests_opened", sim.ev_opened.size()) if not sim.ev_opened.is_empty() else []
	# A terminal counts once per room and run (reading the same one five times is not five).
	if sim.ev_read >= 0 and not _read_rooms.has(sim.room_index):
		_read_rooms[sim.room_index] = true
		got += progress.add("terminals_read")
	if not sim.ev_broken.is_empty():
		got += progress.add("screens_broken", sim.ev_broken.size())
		for k in sim.ev_broken.size():
			_break_ticks.append(sim.tick)
	while not _break_ticks.is_empty() and sim.tick - _break_ticks[0] >= int(CHAIN_WINDOW * tps):
		_break_ticks.pop_front()
	if not sim.ev_broken.is_empty():
		got += progress.add("computer_chain", _break_ticks.size(), true)
	got += progress.add("card_on_boss") if sim.ev_card_boss else []
	if not sim.ev_active.is_empty():
		got += progress.add("actives_used")
		got += progress.add("active_" + sim.ev_active)
	# Combos: rivals fighting each other, status reactions.
	if not sim.ev_infights.is_empty():
		_room_infights += sim.ev_infights.size()
		got += progress.add("infights_total", sim.ev_infights.size())
		got += progress.add("infights_room", _room_infights, true)
	for r in sim.ev_reactions:
		got += progress.add("reactions_total")
		got += progress.add("reaction_" + str(r))
	if sim.ev_fired > 0:
		got += progress.add("shots", sim.ev_fired)
	# Money, the canteen, vending machines, the envelope and the NPCs.
	for ev in sim.ev_money:
		if int(ev[0]) > 0:
			got += progress.add("coins", int(ev[0]))
	for ev in sim.ev_shop:
		if ev[0] == "bought":
			got += progress.add("canteen_bought")
		elif ev[0] == "broke":
			got += progress.add("canteen_broke")
	for ev in sim.ev_vending:
		if ev[0] == "empty":
			got += progress.add("vending_empty")
		elif ev[0] != "broke":
			got += progress.add("vending_used")
	for ev in sim.ev_review:
		if ev[0]:
			got += progress.add("review_good")
		elif str(ev[1]) != "ambush_start":
			got += progress.add("review_bad")
	for ev in sim.ev_npc:
		if ev[0] == "concierge" and ev[1] != "ready":
			got += progress.add("talk_concierge")
			if ev[1] == "done":
				got += progress.add("quests_done")
		elif ev[0] == "holdout":
			got += progress.add("talk_holdout")
			if ev[1] == "traded":
				got += progress.add("trades_done")
	if not sim.ev_level_up.is_empty():
		got += progress.add("level_best", sim.level, true)
	# Floors and quarters.
	if sim.ev_floor:
		# (Not on tick 0: a run started on a later floor with --floor= has climbed nothing.)
		if sim.floor_index > 0 and sim.tick > 0:
			if sim.tick - _floor_tick < int(FAST_FLOOR * tps):
				got += progress.add("fast_floors")
			if sim.hits_taken == _floor_hits:
				got += progress.add("floor_clean_%d" % sim.floor_index)
				got += progress.add("floors_clean")
			got += progress.add("invoice_best", int(sim.invoice), true)
		if sim.tick > 0 or sim.floor_index == 0:
			got += progress.add("floor_best", sim.floor_index + 1, true)
		# Lore phase 2: overtime is the floors past the last band (quarter 3, the R&D floor, is no
		# overtime); the count stays the overtime round as before.
		var n_bands: int = (sim.floor_cfg.get("floors", []) as Array).size()
		if n_bands > 0 and sim.floor_index >= n_bands:
			var last_q := int((sim.floor_cfg["floors"] as Array)[n_bands - 1].get("quarter", 1)) - 1
			got += progress.add("overtime_best", sim.quarter - last_q, true)
		elif n_bands == 0 and sim.quarter >= 2:
			got += progress.add("overtime_best", sim.quarter - 1, true)
		_floor_tick = sim.tick
		_floor_hits = sim.hits_taken
	if sim.ev_final:
		got += progress.add("invoice_best", int(sim.invoice), true)
	# Going down: who, where, how.
	if sim.player_dead and not _down:
		_down = true
		got += _went_down(sim, room)
	return got


func _run_started() -> Array:
	var got := []
	got += progress.add("runs_started")
	var now := Time.get_datetime_dict_from_system()
	for c in clock_counters(now):
		got += progress.add(c)
	var today := "%04d-%02d-%02d" % [int(now["year"]), int(now["month"]), int(now["day"])]
	var last := str(progress.meta.get("last_day", ""))
	if last != today:
		got += progress.add("days_played")
		# Local dates on both sides (noon, so a daylight-saving night cannot skip a day).
		var noon := Time.get_unix_time_from_datetime_dict({"year": now["year"], "month": now["month"], "day": now["day"], "hour": 12, "minute": 0, "second": 0})
		var yesterday := Time.get_date_string_from_unix_time(noon - 86400)
		var streak := int(progress.meta.get("streak", "0")) + 1 if last == yesterday else 1
		progress.meta["streak"] = str(streak)
		progress.meta["last_day"] = today
		got += progress.add("play_streak", streak, true)
	return got


func _went_down(sim: CoreSim, room) -> Array:
	var got := []
	var tps := CoreSim.TICKS_PER_SECOND
	got += progress.add("deaths")
	got += progress.add("invoice_best", int(sim.invoice), true)
	var boss_id := ""
	if sim.last_hit_by >= 0:
		var killer: Dictionary = pack.enemy_defs()[sim.last_hit_by]
		got += progress.add("down_by_" + str(killer.get("family", killer.get("id", ""))))
		if killer.get("boss", false):
			boss_id = str(killer.get("id", ""))
	# "Stop shiterating": runs in a row ended by the same boss.
	var streak := int(progress.meta.get("boss_streak", "0"))
	streak = streak + 1 if not boss_id.is_empty() and boss_id == str(progress.meta.get("last_down_boss", "")) else (1 if not boss_id.is_empty() else 0)
	progress.meta["boss_streak"] = str(streak)
	progress.meta["last_down_boss"] = boss_id
	if streak > 0:
		got += progress.add("boss_streak", streak, true)
	if sim.floor_mode:
		got += progress.add("down_on_floor_%d" % (sim.floor_index + 1))
		if sim.floor_index == 0 and sim.floor.rooms.filter(func(r): return r.visited).size() <= 2:
			got += progress.add("down_in_room_1")
		if room != null and room.kind == "boss":
			got += progress.add("down_boss_room")
	if sim.tick - _room_tick < int(DOWN_FAST * tps):
		got += progress.add("down_fast")
	if sim.crash_left > 0.0 or sim.daze > 0.0:
		got += progress.add("down_own_item")
	if sim.budget >= RICH:
		got += progress.add("down_rich")
	if _room_full:
		got += progress.add("down_full_uptime_room")
	return got
