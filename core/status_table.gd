class_name StatusTable
extends RefCounted
## Status effects and their reactions as data (spec §5.2, AGENTS.md rule 4).
## Reads core/data/statuses.json and core/data/reactions.json; a theme may hand extra reaction
## rows to `add_reactions()` (theme-agnostic: the Core never loads them itself).

const CORE_IDS: Array[String] = ["slow", "freeze", "burn", "wet", "shock", "charm", "fear", "corrupt",
	"monday", "weekend", "toxic", "deadline", "meeting", "cc", "ooo", "cake", "jam"]
const EFFECTS: Array[String] = ["area_damage", "spread_status", "bonus_damage", "cancel"]
## v0.16 (docs/plans/v0.16.md §5): the behaviours the Core knows, the stacking modes and targets.
const BEHAVIOURS: Array[String] = ["charm", "flee", "root", "wander", "lure", "jam", "mark"]
const STACK_MODES: Array[String] = ["refresh", "extend", "intensity"]
const TARGETS: Array[String] = ["enemy", "player", "both"]
const PLAYER_KEYS: Array[String] = ["duration", "moveMult", "fireRateMult", "swingMult", "damageTakenMult", "aimSpread", "heartEvery", "locksHeart"]
const STACK_REFRESH := 0
const STACK_EXTEND := 1
const STACK_INTENSITY := 2
const STATUS_PATH := "res://core/data/statuses.json"
const REACTION_PATH := "res://core/data/reactions.json"

## Per status index: the data row.
var defs: Array[Dictionary] = []
var ids: Array[String] = []
## Packed per-status fields, indexed like `ids`.
var speed_mult := PackedFloat32Array()
var dps := PackedFloat32Array()
var stun := PackedFloat32Array()
var damage_taken := PackedFloat32Array()
var duration := PackedFloat32Array()
var charm_index := -1
var flee_index := -1
## v0.16 per status: the stacking (STACK_*, the extend step and the cap: seconds for extend, stacks
## for intensity), whether it lands on enemies and on the player, the enemy side's tell, attack
## rate and aim, the behaviour (index into BEHAVIOURS, -1 none), immunity after, the boss factor,
## the statuses it cancels and the zone it leaves when its enemy is freed.
var stack_mode := PackedInt32Array()
var stack_add := PackedFloat32Array()
var stack_max := PackedFloat32Array()
var on_enemy := PackedByteArray()
var on_player := PackedByteArray()
var windup_mult := PackedFloat32Array()
var attack_rate := PackedFloat32Array()
var aim_spread := PackedFloat32Array()
var no_lead := PackedByteArray()
var no_attack := PackedByteArray()
var behaviour := PackedInt32Array()
var immune_after := PackedFloat32Array()
var boss_mult := PackedFloat32Array()
var cancels: Array[PackedInt32Array] = []
var on_freed: Array[Dictionary] = []
## The player side (PLAYER_KEYS) per status, empty for an enemy-only status.
var player: Array[Dictionary] = []
## Statuses that change how an enemy acts (windup, rate, aim, no attack, a behaviour): the enemy
## loop checks only these for its per-tick factors.
var acting := PackedInt32Array()
var root_index := -1
var wander_index := -1
var lure_index := -1
var jam_index := -1
var mark_index := -1
## Key a * 64 + b (both orders) -> reaction row.
var reactions := {}
## v0.3: per incoming status, the present statuses that react with it, in ascending order (the
## order CoreSim.apply_status checks them in), so a hit checks two or three, not every status.
var partners := {}


static func load_default() -> StatusTable:
	var t := StatusTable.new()
	var s = JSON.parse_string(FileAccess.get_file_as_string(STATUS_PATH))
	var r = JSON.parse_string(FileAccess.get_file_as_string(REACTION_PATH))
	t.set_statuses(s["statuses"])
	t.add_reactions(r["reactions"])
	return t


func set_statuses(rows: Array) -> void:
	defs.clear()
	ids.clear()
	charm_index = -1
	flee_index = -1
	root_index = -1
	wander_index = -1
	lure_index = -1
	jam_index = -1
	mark_index = -1
	for row in rows:
		defs.append(row)
		ids.append(row["id"])
	var n := ids.size()
	speed_mult.resize(n)
	dps.resize(n)
	stun.resize(n)
	damage_taken.resize(n)
	duration.resize(n)
	# (Packed arrays copy on write: each one resized by name, not in a loop over a list.)
	stack_mode.resize(n)
	behaviour.resize(n)
	stack_add.resize(n)
	stack_max.resize(n)
	windup_mult.resize(n)
	attack_rate.resize(n)
	aim_spread.resize(n)
	immune_after.resize(n)
	boss_mult.resize(n)
	on_enemy.resize(n)
	on_player.resize(n)
	no_lead.resize(n)
	no_attack.resize(n)
	cancels.clear()
	on_freed.clear()
	player.clear()
	acting = PackedInt32Array()
	for k in n:
		var row: Dictionary = defs[k]
		speed_mult[k] = float(row.get("speedMult", 1.0))
		dps[k] = float(row.get("dps", 0.0))
		stun[k] = float(row.get("stun", 0.0))
		damage_taken[k] = float(row.get("damageTakenMult", 1.0))
		duration[k] = float(row.get("duration", 1.0))
		match row.get("behaviour", ""):
			"charm":
				charm_index = k
			"flee":
				flee_index = k
			"root":
				root_index = k
			"wander":
				wander_index = k
			"lure":
				lure_index = k
			"jam":
				jam_index = k
			"mark":
				mark_index = k
		behaviour[k] = BEHAVIOURS.find(str(row.get("behaviour", "")))
		var st: Dictionary = row.get("stack", {}) if row.get("stack", {}) is Dictionary else {}
		stack_mode[k] = maxi(STACK_MODES.find(str(st.get("mode", "refresh"))), 0)
		stack_add[k] = float(st.get("add", 1.0))
		stack_max[k] = float(st.get("max", 1.0 if stack_mode[k] == STACK_INTENSITY else duration[k]))
		var target := str(row.get("target", "enemy"))
		on_enemy[k] = 1 if target != "player" else 0
		on_player[k] = 1 if target != "enemy" else 0
		windup_mult[k] = float(row.get("windupMult", 1.0))
		attack_rate[k] = float(row.get("attackRateMult", 1.0))
		aim_spread[k] = float(row.get("aimSpread", 0.0))
		no_lead[k] = 1 if row.get("noLead", false) else 0
		no_attack[k] = 1 if row.get("noAttack", false) else 0
		immune_after[k] = float(row.get("immuneAfter", 0.0))
		boss_mult[k] = float(row.get("boss", 1.0))
		on_freed.append(row.get("onFreed", {}) if row.get("onFreed", {}) is Dictionary else {})
		player.append(row.get("player", {}) if on_player[k] != 0 and row.get("player", {}) is Dictionary else {})
		if windup_mult[k] != 1.0 or attack_rate[k] != 1.0 or aim_spread[k] != 0.0 or no_lead[k] != 0 or no_attack[k] != 0:
			acting.append(k)
	for k in n:
		var c := PackedInt32Array()
		for other in defs[k].get("cancels", []):
			var o := ids.find(str(other))
			if o >= 0:
				c.append(o)
		cancels.append(c)


func add_reactions(rows: Array) -> void:
	for row in rows:
		var a := index_of(row["a"])
		var b := index_of(row["b"])
		if a < 0 or b < 0:
			continue
		var entry := {
			"effect": row["effect"],
			"params": row.get("params", {}),
			"consume": PackedInt32Array(),
			# v0.8 bookkeeping: the table's own order ("wet_shock"), whichever status came first.
			"key": "%s_%s" % [row["a"], row["b"]],
		}
		for c in row.get("consume", []):
			var ci := index_of(c)
			if ci >= 0:
				entry["consume"].append(ci)
		var p: Dictionary = entry["params"]
		if p.has("to"):
			p["to_index"] = index_of(p["to"])
		if p.has("apply"):
			p["apply_index"] = index_of(p["apply"])
		p["stacks_n"] = maxi(int(p.get("stacks", 1)), 1)
		reactions[a * 64 + b] = entry
		reactions[b * 64 + a] = entry
	partners.clear()
	for incoming in count():
		var list := PackedInt32Array()
		for present in count():
			if present != incoming and reactions.has(present * 64 + incoming):
				list.append(present)
		partners[incoming] = list


func index_of(status_id: String) -> int:
	return ids.find(status_id)


func count() -> int:
	return ids.size()


## The reaction when status `incoming` lands on an enemy that has `present`, or null.
func reaction(present: int, incoming: int):
	return reactions.get(present * 64 + incoming, null)


## v0.16 the player side of status k: `key` of its `player` block, or `default`.
func player_value(k: int, key: String, default: float) -> float:
	if k < 0 or k >= player.size():
		return default
	var v = player[k].get(key, default)
	return (1.0 if v else 0.0) if v is bool else float(v)


## Validates the two data files; returns a list of error strings (empty = valid).
static func validate_rows(status_rows: Array, reaction_rows: Array) -> Array[String]:
	var errors: Array[String] = []
	var seen: Array[String] = []
	for row in status_rows:
		if not row is Dictionary or not row.has("id"):
			errors.append("status row without id")
			continue
		seen.append(row["id"])
		for key in ["duration", "speedMult", "dps", "stun", "damageTakenMult", "windupMult", "attackRateMult",
				"aimSpread", "immuneAfter", "boss", "jamChance", "endHits", "endAfter"]:
			if row.has(key) and (typeof(row[key]) != TYPE_FLOAT and typeof(row[key]) != TYPE_INT):
				errors.append("status %s: %s is not a number" % [row["id"], key])
		# v0.16 fields.
		if row.has("behaviour") and str(row["behaviour"]) not in BEHAVIOURS:
			errors.append("status %s: unknown behaviour %s" % [row["id"], row["behaviour"]])
		if row.has("target") and str(row["target"]) not in TARGETS:
			errors.append("status %s: target must be one of %s" % [row["id"], TARGETS])
		var st = row.get("stack", {})
		if not st is Dictionary or (st.has("mode") and str(st["mode"]) not in STACK_MODES):
			errors.append("status %s: stack.mode must be one of %s" % [row["id"], STACK_MODES])
		var pl = row.get("player", {})
		if not pl is Dictionary:
			errors.append("status %s: player must be an object" % row["id"])
		else:
			for key in pl:
				var t := typeof(pl[key])
				if key not in PLAYER_KEYS or (t != TYPE_FLOAT and t != TYPE_INT and not (key == "locksHeart" and t == TYPE_BOOL)):
					errors.append("status %s: player.%s is unknown or not a number" % [row["id"], key])
			if not pl.is_empty() and str(row.get("target", "enemy")) == "enemy":
				errors.append("status %s: a player block needs target player or both" % row["id"])
		var b = row.get("boss", 1.0)
		if (typeof(b) == TYPE_FLOAT or typeof(b) == TYPE_INT) and float(b) < 0.0:
			errors.append("status %s: boss must be 0 or more" % row["id"])
		if row.has("cancels") and not row["cancels"] is Array:
			errors.append("status %s: cancels must be a list" % row["id"])
	for row in status_rows:
		if not row is Dictionary or not row.has("id"):
			continue
		var cl = row.get("cancels", [])
		for c in (cl if cl is Array else []):
			if c not in seen:
				errors.append("status %s: cancels an unknown status %s" % [row["id"], c])
		var fr = row.get("onFreed", {})
		if fr is Dictionary and fr.has("status") and fr["status"] not in seen:
			errors.append("status %s: onFreed names an unknown status" % row["id"])
	for core_id in CORE_IDS:
		if core_id not in seen:
			errors.append("core status %s is missing" % core_id)
	for row in reaction_rows:
		if not row is Dictionary:
			errors.append("reaction row is not an object")
			continue
		for key in ["a", "b", "effect"]:
			if not row.has(key):
				errors.append("reaction without %s" % key)
		if row.get("a", "") not in seen or row.get("b", "") not in seen:
			errors.append("reaction %s+%s names an unknown status" % [row.get("a"), row.get("b")])
		if row.get("effect", "") not in EFFECTS:
			errors.append("reaction %s+%s: unknown effect %s" % [row.get("a"), row.get("b"), row.get("effect")])
		var p: Dictionary = row.get("params", {})
		for c in row.get("consume", []):
			if c not in seen:
				errors.append("reaction %s+%s: consume names an unknown status" % [row.get("a"), row.get("b")])
		for key in ["to", "apply"]:
			if p.has(key) and p[key] not in seen:
				errors.append("reaction %s+%s: params.%s names an unknown status" % [row.get("a"), row.get("b"), key])
	return errors
