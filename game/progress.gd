class_name Progress
extends RefCounted
## What the player has done across runs (v0.3 start, Mark's playtest of 4 Dec 2026:
## "Achievement. 25 kills with a pencil is bijv. pencil neck!", "acheivement have items unlock"):
## counters kept on the device (user://progress.cfg; the browser's storage on the Web) and the
## theme's achievements (themes/<theme>/achievements.json) computed from them. An achievement
## may unlock an item: an item whose `unlock` is "achievement:<id>" joins the pool once it is
## earned. Nothing here touches the simulation or its RNG streams.

const PATH := "user://progress.cfg"

var counters := {}
var earned := {}
## [{id, name, desc, counter, goal, unlocks}], from the theme.
var achievements: Array = []
var _path := PATH


static func open(defs: Array, path := PATH) -> Progress:
	var p := Progress.new()
	p.achievements = defs
	p._path = path
	var cfg := ConfigFile.new()
	if not path.is_empty() and cfg.load(path) == OK:
		for k in cfg.get_section_keys("counters") if cfg.has_section("counters") else []:
			p.counters[k] = int(cfg.get_value("counters", k, 0))
		for k in cfg.get_section_keys("earned") if cfg.has_section("earned") else []:
			p.earned[k] = true
	return p


func save() -> void:
	if _path.is_empty():
		return
	var cfg := ConfigFile.new()
	for k in counters:
		cfg.set_value("counters", k, counters[k])
	for k in earned:
		cfg.set_value("earned", k, true)
	if cfg.save(_path) != OK:
		push_warning("could not save %s" % _path)


func get_count(counter: String) -> int:
	return int(counters.get(counter, 0))


## Adds to a counter; `best` keeps the highest value instead of a sum (records such as "weapons
## in one run"). Returns the achievements this earned (their dictionaries), in theme order.
func add(counter: String, amount := 1, best := false) -> Array:
	if best:
		counters[counter] = maxi(get_count(counter), amount)
	else:
		counters[counter] = get_count(counter) + amount
	var out := []
	for a in achievements:
		if earned.has(a["id"]) or a.get("counter", "") != counter:
			continue
		if get_count(counter) >= int(a.get("goal", 1)):
			earned[a["id"]] = true
			out.append(a)
	return out


func is_unlocked(unlock: String) -> bool:
	if unlock.is_empty() or unlock == "default":
		return true
	if unlock.begins_with("achievement:"):
		return earned.has(unlock.substr(12))
	return false
