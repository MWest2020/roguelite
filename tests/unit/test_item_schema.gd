extends TestCase
## The item schema validator (spec §6.5, docs/reference/item-visuals.md) on synthetic items.

const GOOD := {
	"id": "x_mulder", "theme": "X", "name": "ITEM_X_MULDER_NAME", "flavor": "ITEM_X_MULDER_FLAVOR",
	"type": "passive", "quality": 2, "pools": ["treasure"], "tags": ["projectile", "pierce", "set:office"],
	"stats": {"damage": {"mult": 0.85}, "range": {"flat": 20}},
	"modules": [{"hook": "onHit", "module": "pierce", "params": {"count": 3, "countPerStack": 3}}],
	"visual": {"projectileTint": "#7fd1ff", "projectileSprite": {"skin": "projectiles/pencil.png", "fits": ["bullet"], "orient": "velocity", "trail": null}},
	"unlock": "default",
}


func _with(path: Array, value) -> Dictionary:
	var d: Dictionary = GOOD.duplicate(true)
	var node = d
	for k in path.slice(0, path.size() - 1):
		node = node[k]
	if value == null and path[-1] is String:
		node.erase(path[-1])
	else:
		node[path[-1]] = value
	return d


func test_good_item_passes() -> void:
	var errors := ItemSchema.validate(GOOD, {"theme": "X"})
	eq(errors.size(), 0, "errors: %s" % [errors])


func test_bad_items_fail() -> void:
	var cases := {
		"unknown top field": _with(["colour"], "red"),
		"missing tags": _with(["tags"], null),
		"name is text": _with(["name"], "Mulder"),
		"bad type": _with(["type"], "weapon"),
		"quality 5": _with(["quality"], 5),
		"unknown pool": _with(["pools"], ["attic"]),
		"bad tag": _with(["tags"], ["Set: Office"]),
		"unknown stat": _with(["stats", "mana"], {"flat": 1}),
		"mult 0": _with(["stats", "damage"], {"mult": 0.0}),
		"unknown module": _with(["modules"], [{"hook": "onHit", "module": "teleport"}]),
		"wrong hook": _with(["modules"], [{"hook": "onFire", "module": "pierce"}]),
		"param out of range": _with(["modules"], [{"hook": "onHit", "module": "pierce", "params": {"count": 99}}]),
		"unknown param": _with(["modules"], [{"hook": "onHit", "module": "pierce", "params": {"cuont": 3}}]),
		"bad status": _with(["modules"], [{"hook": "onHit", "module": "status", "params": {"status": "sleepy"}}]),
		"magenta tint": _with(["visual", "projectileTint"], "#FF8ADF"),
		"orange tint": _with(["visual", "projectileTint"], "#FF9F1C"),
		"dark tint": _with(["visual", "projectileTint"], "#205080"),
		"unknown render mode": _with(["visual", "projectileSprite", "fits"], ["spiral"]),
		"bad orient": _with(["visual", "projectileSprite", "orient"], "wobble"),
		"bad trail": _with(["visual", "projectileSprite", "trail"], "sparkles"),
		"absolute skin path": _with(["visual", "projectileSprite", "skin"], "/etc/pencil.png"),
		"wrong theme": _with(["theme"], "Y"),
	}
	for label in cases:
		var errors := ItemSchema.validate(cases[label], {"theme": "X", "trails": ["cable"]})
		check(not errors.is_empty(), "%s should fail" % label)


func test_context_callables() -> void:
	var ctx := {
		"theme": "X",
		"has_string": func(k: String) -> bool: return k != "ITEM_X_MULDER_FLAVOR",
		"file_exists": func(_p: String) -> bool: return true,
		"image_size": func(_p: String) -> Vector2i: return Vector2i(40, 6),
	}
	var errors := ItemSchema.validate(GOOD, ctx)
	eq(errors.size(), 2, "missing string + skin too long: %s" % [errors])


func test_duplicate_ids() -> void:
	var errors := ItemSchema.validate_all([GOOD, GOOD], {"theme": "X"})
	eq(errors.size(), 1, "one duplicate-id error: %s" % [errors])


func test_every_module_documented_with_valid_defaults() -> void:
	for mid in ModuleRegistry.ids():
		var spec := ModuleRegistry.spec(mid)
		check(not spec["hooks"].is_empty(), "%s has hooks" % mid)
		for key in spec["params"]:
			var ps: Array = spec["params"][key]
			if ps[0] != "status":
				check(ps[3] >= ps[1] and ps[3] <= ps[2], "%s.%s default inside its range" % [mid, key])
		for hook in spec["hooks"]:
			var d := {"id": "x_" + mid, "theme": "X", "name": "K", "flavor": "K", "type": "passive", "quality": 0,
				"pools": ["treasure"], "tags": [], "modules": [{"hook": hook, "module": mid}]}
			var errors := ItemSchema.validate(d, {"theme": "X"})
			eq(errors.size(), 0, "%s on %s with defaults validates: %s" % [mid, hook, errors])
