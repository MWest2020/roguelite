class_name Challenges
extends RefCounted
## v0.12 (Mark, 15 Dec 2026: "Maybe have some challenges"): runs with a fixed seed or a changed
## rule, chosen from the main menu. Data in theme.json "challenges" "list"; every field is
## optional except id/name/desc/goal_floor:
##   seed: "weekly" (one seed for everybody this week, from the week number) or an 8-character code;
##   stats: player stats on top of the character's (as an item's: flat, mult);
##   enemy_speed: factor on every enemy's walking speed; enemy_attack_rate: factor on how often
##     every enemy attacks (its attacks' own `interval` and a boss pattern's `gap`s divided by
##     it; an attack without an interval keeps the Core's default);
##   start_floor: the floor the run starts on (1-based);
##   goal_floor: the floor to clear; done when the run reaches the next one (or wins).
## The game applies them when it starts the run (main.gd _new_run); the Core sees only its usual
## config (seed, character_stats, enemy_defs). Finishing one adds 1 to the slot's counter
## challenge_<id> (once per run: how often the file has done it).


static func list(meta: Dictionary) -> Array:
	return meta.get("challenges", {}).get("list", [])


static func find(meta: Dictionary, id: String) -> Dictionary:
	for c in list(meta):
		if str(c.get("id", "")) == id:
			return c
	return {}


## The Monday-based week number since 1970 (day 0 was a Thursday) for a Unix time in seconds.
static func week_index(unix: int) -> int:
	return floori((floori(unix / 86400.0) + 3) / 7.0)


## The seed everybody plays this week: the same code from Monday to Sunday.
static func weekly_seed(unix: int) -> String:
	return RngStreams.code_from_entropy(20261214 + week_index(unix) * 7919)


## v0.17 the daily seed: one code for everybody on one calendar day (UTC, as the week above), a
## new one at midnight. Drawn the same way as the week's, from the day number since 1970.
static func day_index(unix: int) -> int:
	return floori(unix / 86400.0)


static func daily_seed(unix: int) -> String:
	return RngStreams.code_from_entropy(977000000 + day_index(unix) * 104729)


## The challenge's seed code, or "" to draw a fresh one.
static func seed_for(c: Dictionary, unix: int) -> String:
	var s := str(c.get("seed", "")).strip_edges()
	if s == "weekly":
		return weekly_seed(unix)
	if s.is_empty():
		return ""
	var code := RngStreams.normalize(s)
	return code if RngStreams.is_valid(code) else ""


## The character's stats with the challenge's on top: per stat the flats add and the mults
## multiply.
static func merge_stats(char_stats: Dictionary, c: Dictionary) -> Dictionary:
	var out := char_stats.duplicate(true)
	var extra: Dictionary = c.get("stats", {})
	for id in extra:
		var base: Dictionary = out.get(id, {}).duplicate()
		var add: Dictionary = extra[id]
		if add.has("flat"):
			base["flat"] = float(base.get("flat", 0.0)) + float(add["flat"])
		if add.has("mult"):
			base["mult"] = float(base.get("mult", 1.0)) * float(add["mult"])
		out[id] = base
	return out


## The theme's enemy types with the challenge's speed and attack rate (a copy; the theme's own
## list is never changed). The same array when the challenge changes neither.
static func enemy_defs(defs: Array, c: Dictionary) -> Array:
	var speed := float(c.get("enemy_speed", 1.0))
	var rate := float(c.get("enemy_attack_rate", 1.0))
	if is_equal_approx(speed, 1.0) and is_equal_approx(rate, 1.0):
		return defs
	var out := []
	for d in defs:
		var e: Dictionary = d.duplicate(true)
		if e.has("speed"):
			e["speed"] = float(e["speed"]) * speed
		var r := maxf(rate, 0.01)
		var attacks = e.get("attacks", [])
		if attacks is Array:
			for at in attacks:
				if at is Dictionary and at.has("interval"):
					at["interval"] = float(at["interval"]) / r
		# v0.12 bosses move by pattern: the pauses between moves shrink the same way.
		var pat = e.get("pattern", null)
		if pat is Dictionary:
			_scale_gap(pat, r)
			for ph in pat.get("phases", []):
				if ph is Dictionary:
					_scale_gap(ph, r)
		out.append(e)
	return out


static func _scale_gap(d: Dictionary, rate: float) -> void:
	var gap = d.get("gap", null)
	if gap is Array:
		d["gap"] = gap.map(func(g): return float(g) / rate)
	elif gap is float or gap is int:
		d["gap"] = float(gap) / rate


## True when a run of challenge `c` that is on floor index `floor_index` (0-based) has done it.
static func done_at(c: Dictionary, floor_index: int) -> bool:
	return not c.is_empty() and floor_index >= int(c.get("goal_floor", 1))
