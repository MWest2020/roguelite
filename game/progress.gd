class_name Progress
extends RefCounted
## What the player has done across runs (v0.3 start, Mark's playtest of 4 Dec 2026:
## "Achievement. 25 kills with a pencil is bijv. pencil neck!", "acheivement have items unlock"):
## counters kept on the device (user://progress.cfg; the browser's storage on the Web) and the
## theme's achievements (themes/<theme>/achievements.json) computed from them. An achievement
## may unlock an item: an item whose `unlock` is "achievement:<id>" joins the pool once it is
## earned. Nothing here touches the simulation or its RNG streams.
##
## v0.8 (Mark's humour sheet, 12 Dec 2026, section D, about 1000 achievements): the achievements
## are indexed by counter (a tick may add to dozens of counters, and there are hundreds of
## achievements), a few strings are kept besides the counters (`meta`: the last boss that ended
## a run, the last day played, the outfit), names and descriptions may be templates with
## arguments (`name_args`, `desc_args`), and every `promotions.every` earned achievements give a
## new job title.

const PATH := "user://progress.cfg"

var counters := {}
var earned := {}
## Strings kept with the counters (v0.8): last_down_boss, last_day, outfit.
var meta := {}
## [{id, name, desc, counter, goal, unlocks, category, reward, ...}], from the theme.
var achievements: Array = []
## {"every": 50, "titles": [string keys]} (achievements.json "promotions").
var promotions := {}
var _by_counter := {}
var _path := PATH


static func open(defs: Array, path := PATH, promos := {}) -> Progress:
	var p := Progress.new()
	p.achievements = defs
	p.promotions = promos
	for a in defs:
		var c: String = a.get("counter", "")
		if not p._by_counter.has(c):
			p._by_counter[c] = []
		p._by_counter[c].append(a)
	p._path = path
	var cfg := ConfigFile.new()
	if not path.is_empty() and cfg.load(path) == OK:
		for k in cfg.get_section_keys("counters") if cfg.has_section("counters") else []:
			p.counters[k] = int(cfg.get_value("counters", k, 0))
		var known := {}
		for a in defs:
			known[a["id"]] = true
		# Only achievements the theme still has (a renamed one must not inflate the count).
		for k in cfg.get_section_keys("earned") if cfg.has_section("earned") else []:
			if known.has(k):
				p.earned[k] = true
		for k in cfg.get_section_keys("meta") if cfg.has_section("meta") else []:
			p.meta[k] = str(cfg.get_value("meta", k, ""))
	# Achievements added since the counters were saved (v0.8: hundreds at once) are earned at
	# once when the counter already holds the goal, without a box for each.
	for a in defs:
		if not p.earned.has(a["id"]) and p.counters.has(a.get("counter", "")) and p.get_count(a["counter"]) >= int(a.get("goal", 1)):
			p.earned[a["id"]] = true
	return p


func save() -> void:
	if _path.is_empty():
		return
	var cfg := ConfigFile.new()
	for k in counters:
		cfg.set_value("counters", k, counters[k])
	for k in earned:
		cfg.set_value("earned", k, true)
	for k in meta:
		cfg.set_value("meta", k, meta[k])
	if cfg.save(_path) != OK:
		push_warning("could not save %s" % _path)


func get_count(counter: String) -> int:
	return int(counters.get(counter, 0))


## Adds to a counter; `best` keeps the highest value instead of a sum (records such as "weapons
## in one run"). Returns the achievements this earned (their dictionaries), in theme order.
func add(counter: String, amount := 1, best := false) -> Array:
	if best:
		if amount <= get_count(counter):
			return []
		counters[counter] = amount
	else:
		counters[counter] = get_count(counter) + amount
	var out := []
	for a in _by_counter.get(counter, []):
		if earned.has(a["id"]):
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


## An achievement's name or description (`field` "name" or "desc") in the current language: the
## string key, filled with `<field>_args` when it is a template (a string argument is a key and
## is translated too, a number stays a number).
static func text(a: Dictionary, field: String) -> String:
	var key := str(a.get(field, ""))
	var args: Array = a.get(field + "_args", [])
	if args.is_empty():
		return TranslationServer.translate(key)
	var vals := []
	for v in args:
		vals.append(TranslationServer.translate(v) if v is String else int(v))
	return TranslationServer.translate(key) % vals


## What earning it gives: "item" (it unlocks an item), "cosmetic" (a wearable) or "certificate".
static func reward(a: Dictionary) -> String:
	if a.has("unlocks"):
		return "item"
	return str(a.get("reward", "certificate"))


## The job title for this many earned achievements (a string key; "" without promotions).
func title_key(count := -1) -> String:
	var titles: Array = promotions.get("titles", [])
	if titles.is_empty():
		return ""
	var n := earned.size() if count < 0 else count
	return str(titles[clampi(floori(float(n) / maxi(int(promotions.get("every", 50)), 1)), 0, titles.size() - 1)])


## The wearables earned as cosmetics (theme wear keys), in theme order.
func outfits() -> Array:
	var out := []
	for a in achievements:
		if reward(a) == "cosmetic" and earned.has(a["id"]) and a.has("wear") and not out.has(a["wear"]):
			out.append(a["wear"])
	return out


## Earned out of the total, per category (for the page's tabs).
func category_counts(category: String) -> Vector2i:
	var n := 0
	var got := 0
	for a in achievements:
		if category == "" or a.get("category", "") == category:
			n += 1
			if earned.has(a["id"]):
				got += 1
	return Vector2i(got, n)
