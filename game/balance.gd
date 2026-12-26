class_name Balance
extends RefCounted
## The theme's balance file (theme.json "balance", Theme B: themes/b_helpdesk/balance.cfg): one
## place for the knobs Mark asked for in his mail of 7 December 2026 ("kan ik ergens in de repo
## ... game balance variabelen aanzetten? zoals damage doen on both sides?"). How to use it:
## docs/how-to/tweak-and-run.md.
##
## The file has sections, `key=value` lines and `;` comments (the shape of a Godot ConfigFile), so
## every knob carries its explanation in the file itself. It is read line by line (parse_lines):
## a value that is missing, of the wrong type or outside its range falls back to the default
## below with a warning naming its line, and the other lines still count. Nothing here crashes
## the game.
##
## The defaults are the game's own numbers, so a file with the defaults plays exactly as before
## (tests/unit/test_balance.gd). The tests ignore the file (`force_defaults`, set by
## tests/run_tests.gd) so a tweak never turns the seed goldens red; test_balance.gd checks the
## file itself parses without warnings.

## [section, key, default, min, max]. A bool knob has min and max null; an int knob has int
## bounds.
const KNOBS := [
	["player", "health", 6.0, 1.0, 40.0],
	["player", "damage", 3.5, 0.1, 100.0],
	["player", "fire_rate", 4.0, 0.25, 30.0],
	["player", "move_speed", 170.0, 40.0, 400.0],
	["player", "range", 280.0, 60.0, 2000.0],
	["damage", "player_damage_mult", 1.0, 0.0, 100.0],
	["damage", "enemy_damage_mult", 1.0, 0.0, 20.0],
	["enemies", "hp_mult", 1.0, 0.01, 50.0],
	["enemies", "boss_hp_mult", 1.0, 0.01, 50.0],
	["drops", "health", 0.28, 0.0, 1.0],
	["drops", "firewall", 0.18, 0.0, 1.0],
	["drops", "chest", 0.26, 0.0, 1.0],
	["item_rarity", "quality_0", 10.0, 0.0, 1000.0],
	["item_rarity", "quality_1", 8.0, 0.0, 1000.0],
	["item_rarity", "quality_2", 5.0, 0.0, 1000.0],
	["item_rarity", "quality_3", 3.0, 0.0, 1000.0],
	["item_rarity", "quality_4", 1.5, 0.0, 1000.0],
	["rooms", "wave_size", 12, 1, 40],
	["items", "stack_free", 3, 0, 40],
	["items", "stack_damp", 0.92, 0.1, 1.0],
	["ai", "lead", 1.0, 0.0, 3.0],
	["ai", "dodge", 1.0, 0.0, 3.0],
	["ai", "cover", true, null, null],
	["ai", "surround", true, null, null],
	["ai", "squad", true, null, null],
	["ai", "weave", true, null, null],
	["ai", "fall_back", false, null, null],
	["ai", "move_patterns", true, null, null],
	["ai", "tell_cap", 2, 0, 12],
	["ai", "shot_knock", 5.0, 0.0, 40.0],
	["humour", "hr_card", false, null, null],
	["debug", "god_mode", false, null, null],
	["debug", "one_hit_kills", false, null, null],
	["debug", "show_hitboxes", false, null, null],
	["debug", "start_floor", 1, 1, 99],
]
## Sections with one key per enemy id (a factor, 1.0 by default).
const PER_ENEMY := {"enemy_hp": [0.01, 50.0], "enemy_damage": [0.0, 20.0]}
## Sections with one key per floor, floor_1, floor_2, ... (a factor, 1.0 by default).
## v0.7: tempo per floor (enemy speed, their shots' speed and rate, the wave size) and the hearts.
const PER_FLOOR := {"floor_hp": [0.01, 50.0], "floor_damage": [0.0, 20.0], "floor_speed": [0.1, 5.0],
	"floor_shot_speed": [0.1, 5.0], "floor_fire_rate": [0.1, 5.0], "floor_wave": [0.1, 5.0], "floor_heal": [0.0, 5.0]}
const MAX_FLOOR := 99
## v0.7: sections [item.<item id>] set an item's numbers (its JSON is the default): the speed
## factor, the movement block and the active effect's numbers. [key, min, max]; an int key has int
## bounds. Ranges are the item schema's.
const ITEM_KEYS := {
	"move_speed": [0.1, 3.0], "inertia": [0.0, 0.98], "bounce": [0.0, 1.0], "ram": [0.0, 50.0],
	"knockback": [0.0, 400.0], "wall_stun": [0.0, 3.0], "alarm": [0.0, 120.0], "seconds": [0.1, 30.0],
	"speed": [0.1, 4.0], "fire": [0.1, 4.0], "crash": [0.0, 10.0], "crash_mult": [0.1, 1.0],
	"damage": [0.0, 1000.0], "charges": [1, 12], "rooms": [1, 60],
}
const ITEM_MOVEMENT := ["inertia", "bounce", "ram", "knockback", "wall_stun", "alarm"]

## Set by the test runner: every Balance is the defaults, whatever the file says.
static var force_defaults := false

## "section/key" -> value, every knob of KNOBS.
var values := {}
## Per enemy id and per floor number (1-based): only the factors the file sets.
var enemy_hp := {}
var enemy_damage := {}
var floor_hp := {}
var floor_damage := {}
## v0.7: [section] -> {floor number: factor} for the tempo and heal sections.
var per_floor := {}
## v0.7: item id -> {key: value} from the [item.<id>] sections.
var items := {}
var warnings: Array[String] = []
var path := ""


static func defaults() -> Balance:
	var b := Balance.new()
	for k in KNOBS:
		b.values[k[0] + "/" + k[1]] = k[2]
	return b


## Reads `file` (res:// path). `enemy_ids`: the theme's enemy ids (the keys of the per-enemy
## sections). With `force_defaults` set the file is not read, unless `honour_force` is false.
static func from_file(file: String, enemy_ids: Array, honour_force := true) -> Balance:
	var b := defaults()
	b.path = file
	if force_defaults and honour_force:
		return b
	if not FileAccess.file_exists(file):
		b.warnings.append("%s not found: the default balance is used" % file)
		return b
	# Notepad may save a byte-order mark in front of the first line.
	b._read(FileAccess.get_file_as_string(file).trim_prefix("\uFEFF"), enemy_ids)
	return b


## The file's `key=value` lines: [line number, section, key, value]. One line at a time, so a
## typo spoils only its own line, never the file: `[section]` starts a section, `;` or `#` starts
## a comment (also after a value), a value is true, false, a number (0.5, or 0,5 as typed in
## Dutch) or anything else (kept as text, so the check says what is wrong with it).
static func parse_lines(text: String) -> Array:
	var out: Array = []
	var section := ""
	var n := 0
	for raw in text.split("\n"):
		n += 1
		var line := raw.strip_edges()
		for c in [";", "#"]:
			var at := line.find(c)
			if at >= 0:
				line = line.substr(0, at).strip_edges()
		if line.is_empty():
			continue
		if line.begins_with("[") and line.ends_with("]"):
			section = line.substr(1, line.length() - 2).strip_edges()
			continue
		var eq := line.find("=")
		if eq < 0:
			out.append([n, section, line, null])
			continue
		out.append([n, section, line.substr(0, eq).strip_edges(), _value(line.substr(eq + 1).strip_edges())])
	return out


static func _value(t: String):
	if t == "true" or t == "false":
		return t == "true"
	var dot := t.replace(",", ".") if t.count(",") == 1 and not t.contains(".") else t
	if dot.is_valid_int():
		return dot.to_int()
	if dot.is_valid_float():
		return dot.to_float()
	return t.trim_prefix("\"").trim_suffix("\"")


func _read(text: String, enemy_ids: Array) -> void:
	var known := {}
	for k in KNOBS:
		known[k[0] + "/" + k[1]] = k
	for entry in parse_lines(text):
		var line: int = entry[0]
		var section: String = entry[1]
		var key: String = entry[2]
		var v = entry[3]
		var knob: String = "%s/%s" % [section, key]
		var where := "line %d: [%s] %s" % [line, section, key]
		if v == null:
			warnings.append("line %d: \"%s\" is not key=value; ignored" % [line, key])
		elif known.has(knob):
			var k: Array = known[knob]
			var ok = _checked(where, v, k[2], k[3], k[4])
			if ok != null:
				values[knob] = ok
		elif PER_ENEMY.has(section):
			if not key in enemy_ids:
				warnings.append("%s: no enemy has that id (see enemies.json); ignored" % where)
				continue
			var f = _checked(where, v, 1.0, PER_ENEMY[section][0], PER_ENEMY[section][1])
			if f != null:
				(enemy_hp if section == "enemy_hp" else enemy_damage)[key] = f
		elif PER_FLOOR.has(section):
			var num := key.trim_prefix("floor_")
			var n := num.to_int() if key.begins_with("floor_") and num.is_valid_int() else 0
			if n < 1 or n > MAX_FLOOR:
				warnings.append("%s: expected floor_1 ... floor_%d; ignored" % [where, MAX_FLOOR])
				continue
			var f = _checked(where, v, 1.0, PER_FLOOR[section][0], PER_FLOOR[section][1])
			if f != null:
				if section == "floor_hp":
					floor_hp[n] = f
				elif section == "floor_damage":
					floor_damage[n] = f
				else:
					if not per_floor.has(section):
						per_floor[section] = {}
					per_floor[section][n] = f
		elif section.begins_with("item."):
			var id := section.substr(5)
			if not ITEM_KEYS.has(key):
				warnings.append("%s: an item has no such number (%s); ignored" % [where, ", ".join(ITEM_KEYS.keys())])
				continue
			var r: Array = ITEM_KEYS[key]
			var f = _checked(where, v, r[0], r[0], r[1])
			if f != null:
				if not items.has(id):
					items[id] = {}
				items[id][key] = f
		else:
			warnings.append("%s: unknown knob (a typo?); ignored" % where)
	# The three drop chances share one roll: together at most 1 (the rest is "nothing").
	var drops: float = values["drops/health"] + values["drops/firewall"] + values["drops/chest"]
	if drops > 1.0 + 1e-9:
		warnings.append("[drops] health + firewall + chest = %s, more than 1: the default drops are used" % str(drops))
		for k in ["health", "firewall", "chest"]:
			values["drops/" + k] = _default("drops", k)
	var weights := 0.0
	for q in 5:
		weights += float(values["item_rarity/quality_%d" % q])
	if weights <= 0.0:
		warnings.append("[item_rarity] every weight is 0: the default weights are used")
		for q in 5:
			values["item_rarity/quality_%d" % q] = _default("item_rarity", "quality_%d" % q)


## `v` as the knob's type within [lo, hi], or null (with a warning) when it is not.
func _checked(name: String, v, default, lo, hi):
	var bad := ""
	var out = v
	if default is bool:
		if not v is bool:
			bad = "is not true or false"
	elif default is int:
		if v is float and is_finite(v) and absf(v) < 1.0e9 and is_equal_approx(v, roundf(v)):
			out = roundi(v)
		elif not v is int:
			bad = "is not a whole number"
	else:
		if v is int:
			out = float(v)
		elif not v is float:
			bad = "is not a number"
	if bad.is_empty() and lo != null and (out < lo or out > hi or (out is float and not is_finite(out))):
		bad = "is outside %s ... %s" % [str(lo), str(hi)]
	if bad.is_empty():
		return out
	warnings.append("%s = %s %s; the default %s is used" % [name, str(v), bad, str(default)])
	return null


static func _default(section: String, key: String):
	for k in KNOBS:
		if k[0] == section and k[1] == key:
			return k[2]
	return null


func get_value(section: String, key: String):
	return values[section + "/" + key]


## A debug knob: only in a debug build (the editor, `godot --path .`), never in the exported
## playtest builds, so a forgotten `god_mode=true` cannot reach the testers.
func debug(key: String):
	var v = values["debug/" + key]
	if OS.is_debug_build():
		return v
	return _default("debug", key)


## The wave sizes for CoreSim (one wave per room since v0.2).
func waves() -> Array:
	return [int(values["rooms/wave_size"])]


## Scales the theme's enemy definitions in place: hit points (all, bosses, per enemy) and the
## damage of contact and shots (per enemy). Factors of exactly 1.0 leave a definition untouched.
func apply_enemies(defs: Array) -> void:
	var hp_all: float = values["enemies/hp_mult"]
	var hp_boss: float = values["enemies/boss_hp_mult"]
	for def in defs:
		var id := str(def.get("id", ""))
		var hp: float = hp_all * float(enemy_hp.get(id, 1.0)) * (hp_boss if def.get("boss", false) else 1.0)
		if hp != 1.0:
			def["hp"] = float(def.get("hp", 10.0)) * hp
		var dmg: float = enemy_damage.get(id, 1.0)
		if dmg != 1.0:
			def["contactDamage"] = float(def.get("contactDamage", 1.0)) * dmg
			var attacks: Array = []
			for a in def.get("attacks", []):
				# The attack table's dictionaries are shared between enemies: scale a copy.
				var c: Dictionary = a.duplicate()
				# v0.10: a boss slam's blast and ring follow the enemy's damage too.
				if c.get("kind", "shot") in ["shot", "slam"]:
					c["damage"] = float(c.get("damage", 1.0)) * dmg
				attacks.append(c)
			def["attacks"] = attacks


## v0.7: the [item.<id>] numbers on the theme's item dictionaries (before they become ItemDefs).
## An unknown item id, or an active number on an item without an active effect, is a warning.
func apply_items(dicts: Array) -> void:
	for id in items:
		var d = null
		for x in dicts:
			if x is Dictionary and str(x.get("id", "")) == id:
				d = x
		if d == null:
			warnings.append("[item.%s]: no item has that id (see the items folder); ignored" % id)
			continue
		for key in items[id]:
			var v = items[id][key]
			if key == "move_speed":
				var st: Dictionary = d.get("stats", {})
				var ms: Dictionary = st.get("moveSpeed", {})
				ms["mult"] = v
				st["moveSpeed"] = ms
				d["stats"] = st
			elif key in ITEM_MOVEMENT:
				var mv: Dictionary = d.get("movement", {})
				mv[key] = v
				d["movement"] = mv
			elif d.has("active"):
				d["active"][key] = v
			else:
				warnings.append("[item.%s] %s: the item has no active effect; ignored" % [id, key])


## Hands the player, damage, floor, drop and rarity knobs to the Core (Tuning).
func apply_core() -> void:
	Tuning.reset()
	Tuning.player_base["health"] = float(values["player/health"])
	Tuning.player_base["damage"] = float(values["player/damage"])
	Tuning.player_base["fireRate"] = float(values["player/fire_rate"])
	Tuning.player_base["range"] = float(values["player/range"])
	Tuning.move_speed_px = float(values["player/move_speed"])
	Tuning.player_damage_mult = float(values["damage/player_damage_mult"])
	Tuning.enemy_damage_mult = float(values["damage/enemy_damage_mult"])
	Tuning.floor_hp = floor_hp.duplicate()
	Tuning.floor_damage = floor_damage.duplicate()
	Tuning.floor_speed = per_floor.get("floor_speed", {}).duplicate()
	Tuning.floor_shot_speed = per_floor.get("floor_shot_speed", {}).duplicate()
	Tuning.floor_fire_rate = per_floor.get("floor_fire_rate", {}).duplicate()
	Tuning.floor_wave = per_floor.get("floor_wave", {}).duplicate()
	Tuning.floor_heal = per_floor.get("floor_heal", {}).duplicate()
	Tuning.stack_free = int(values["items/stack_free"])
	Tuning.stack_damp = float(values["items/stack_damp"])
	var heal: float = values["drops/health"]
	var shield: float = heal + float(values["drops/firewall"])
	Tuning.reward_odds = [["heal", heal], ["shield", shield], ["chest", shield + float(values["drops/chest"])]]
	for q in 5:
		Tuning.quality_weight[q] = float(values["item_rarity/quality_%d" % q])
	Tuning.one_hit_kills = bool(debug("one_hit_kills"))
	Tuning.ai_lead = float(values["ai/lead"])
	Tuning.ai_dodge = float(values["ai/dodge"])
	Tuning.ai_cover = bool(values["ai/cover"])
	Tuning.ai_surround = bool(values["ai/surround"])
	Tuning.ai_squad = bool(values["ai/squad"])
	Tuning.ai_weave = bool(values["ai/weave"])
	Tuning.ai_fall_back = bool(values["ai/fall_back"])
	Tuning.move_patterns = bool(values["ai/move_patterns"])
	Tuning.tell_cap = int(values["ai/tell_cap"])
	Tuning.shot_knock = float(values["ai/shot_knock"])
