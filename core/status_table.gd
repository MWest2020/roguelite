class_name StatusTable
extends RefCounted
## Status effects and their reactions as data (spec §5.2, AGENTS.md rule 4).
## Reads core/data/statuses.json and core/data/reactions.json; a theme may hand extra reaction
## rows to `add_reactions()` (theme-agnostic: the Core never loads them itself).

const CORE_IDS: Array[String] = ["slow", "freeze", "burn", "wet", "shock", "charm", "fear", "corrupt"]
const EFFECTS: Array[String] = ["area_damage", "spread_status", "bonus_damage"]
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
	for row in rows:
		defs.append(row)
		ids.append(row["id"])
	var n := ids.size()
	speed_mult.resize(n)
	dps.resize(n)
	stun.resize(n)
	damage_taken.resize(n)
	duration.resize(n)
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


## Validates the two data files; returns a list of error strings (empty = valid).
static func validate_rows(status_rows: Array, reaction_rows: Array) -> Array[String]:
	var errors: Array[String] = []
	var seen: Array[String] = []
	for row in status_rows:
		if not row is Dictionary or not row.has("id"):
			errors.append("status row without id")
			continue
		seen.append(row["id"])
		for key in ["duration", "speedMult", "dps", "stun", "damageTakenMult"]:
			if row.has(key) and (typeof(row[key]) != TYPE_FLOAT and typeof(row[key]) != TYPE_INT):
				errors.append("status %s: %s is not a number" % [row["id"], key])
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
		for key in ["to", "apply"]:
			if p.has(key) and p[key] not in seen:
				errors.append("reaction %s+%s: params.%s names an unknown status" % [row.get("a"), row.get("b"), key])
	return errors
