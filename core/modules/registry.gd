class_name ModuleRegistry
extends RefCounted
## Every projectile module the Core offers: its script, the hooks it may sit on, and its params
## with type, range and default. Items name a module and a hook in JSON (spec §6.5); the schema
## validator checks them against this table, and the synergy fuzzer draws random params from the
## same ranges. Adding a module = a script + one row here; adding an item never touches code.
##
## Param spec: [type, min, max, default]; type is "int", "float" or "status" (a core status id).

const MODULES := {
	"extra_shots": {
		"script": preload("res://core/modules/extra_shots.gd"),
		"hooks": ["onFire"],
		"params": {
			"count": ["int", 1, 8, 1], "countPerStack": ["int", 0, 8, 1],
			"angle": ["float", 0.0, 60.0, 12.0], "damageMult": ["float", 0.05, 2.0, 0.8],
		},
	},
	"backshot": {
		"script": preload("res://core/modules/backshot.gd"),
		"hooks": ["onFire"],
		"params": {
			"count": ["int", 1, 4, 1], "countPerStack": ["int", 0, 4, 1],
			"damageMult": ["float", 0.05, 2.0, 0.75],
		},
	},
	"laser": {
		"script": preload("res://core/modules/laser.gd"),
		"hooks": ["shape"],
		"params": {
			"speedMult": ["float", 1.0, 4.0, 2.5], "length": ["float", 8.0, 64.0, 40.0],
			"pierce": ["int", 0, 10, 2], "piercePerStack": ["int", 0, 10, 1],
		},
	},
	"boomerang": {
		"script": preload("res://core/modules/boomerang.gd"),
		"hooks": ["shape"],
		"params": {"rangeMult": ["float", 0.5, 2.5, 1.2]},
	},
	"wave": {
		"script": preload("res://core/modules/wave.gd"),
		"hooks": ["shape"],
		"params": {"amplitude": ["float", 1.0, 32.0, 10.0], "frequency": ["float", 0.25, 6.0, 2.0]},
	},
	"homing": {
		"script": preload("res://core/modules/homing.gd"),
		"hooks": ["onFlight"],
		"params": {
			"turnRate": ["float", 10.0, 1080.0, 200.0], "turnRatePerStack": ["float", 0.0, 720.0, 120.0],
			"radius": ["float", 16.0, 400.0, 150.0],
		},
	},
	"accelerate": {
		"script": preload("res://core/modules/accelerate.gd"),
		"hooks": ["onFlight"],
		"params": {"rate": ["float", 0.1, 6.0, 1.5], "maxMult": ["float", 1.0, 4.0, 2.5]},
	},
	"pierce": {
		"script": preload("res://core/modules/pierce.gd"),
		"hooks": ["onHit"],
		"params": {"count": ["int", 1, 20, 3], "countPerStack": ["int", 0, 20, 3]},
	},
	"bounce": {
		"script": preload("res://core/modules/bounce.gd"),
		"hooks": ["onHit"],
		"params": {"count": ["int", 1, 12, 2], "countPerStack": ["int", 0, 12, 1]},
	},
	"split": {
		"script": preload("res://core/modules/split.gd"),
		"hooks": ["onHit", "onExpire"],
		"params": {
			"count": ["int", 1, 8, 2], "countPerStack": ["int", 0, 8, 1],
			"angle": ["float", 0.0, 360.0, 40.0], "damageMult": ["float", 0.05, 2.0, 0.5],
		},
	},
	"chain": {
		"script": preload("res://core/modules/chain.gd"),
		"hooks": ["onHit"],
		"params": {
			"count": ["int", 1, 6, 1], "countPerStack": ["int", 0, 6, 1],
			"range": ["float", 16.0, 400.0, 100.0], "damageMult": ["float", 0.05, 2.0, 0.7],
			"speedMult": ["float", 1.0, 4.0, 2.5],
		},
	},
	"status": {
		"script": preload("res://core/modules/status.gd"),
		"hooks": ["onHit"],
		"params": {
			"status": ["status", null, null, "slow"], "chance": ["float", 0.0, 1.0, 1.0],
			"duration": ["float", 0.0, 20.0, 0.0],
		},
	},
	"knockback": {
		"script": preload("res://core/modules/knockback.gd"),
		"hooks": ["onHit"],
		"params": {"force": ["float", 0.0, 48.0, 8.0], "forcePerStack": ["float", 0.0, 48.0, 4.0]},
	},
	"kill_burst": {
		"script": preload("res://core/modules/kill_burst.gd"),
		"hooks": ["onKill"],
		"params": {
			"count": ["int", 1, 16, 4], "countPerStack": ["int", 0, 16, 2],
			"damageMult": ["float", 0.05, 2.0, 0.5],
		},
	},
	"explode": {
		"script": preload("res://core/modules/explode.gd"),
		"hooks": ["onExpire", "onHit", "onKill"],
		"params": {
			"radius": ["float", 8.0, 120.0, 32.0], "radiusPerStack": ["float", 0.0, 60.0, 8.0],
			"damageMult": ["float", 0.05, 3.0, 1.0],
		},
	},
	# v0.14 last in the table: the fuzzer draws modules by index, so the older cases (and the
	# night run's recorded seeds) stay the same.
	"spray": {
		"script": preload("res://core/modules/spray.gd"),
		"hooks": ["onFire"],
		"params": {"angle": ["float", 0.0, 30.0, 8.0]},
	},
	# v0.16 (docs/plans/v0.16.md §2.3): the thrown weapons' lob, the zone a shot leaves, the Print
	# Queue's burst. Last in the table, so older fuzz cases stay the same.
	"lob": {
		"script": preload("res://core/modules/lob.gd"),
		"hooks": ["shape"],
		"params": {
			"rangeMult": ["float", 0.4, 1.6, 1.0], "landRadius": ["float", 8.0, 120.0, 28.0],
			"landDamage": ["float", 0.1, 4.0, 1.0], "seek": ["float", 0.0, 60.0, 25.0],
		},
	},
	"zone": {
		"script": preload("res://core/modules/zone.gd"),
		"hooks": ["onExpire", "onHit", "onKill"],
		"params": {
			"status": ["status", null, null, "slow"], "radius": ["float", 16.0, 200.0, 50.0],
			"seconds": ["float", 0.5, 10.0, 3.0], "every": ["float", 0.2, 5.0, 1.0], "lure": ["int", 0, 1, 0],
		},
	},
	"burst": {
		"script": preload("res://core/modules/burst.gd"),
		"hooks": ["onFire"],
		"params": {
			"every": ["int", 2, 12, 5], "count": ["int", 1, 8, 4], "countPerStack": ["int", 0, 8, 1],
			"angle": ["float", 0.0, 120.0, 40.0], "damageMult": ["float", 0.05, 2.0, 0.6],
		},
	},
}


static func has(module_id: String) -> bool:
	return MODULES.has(module_id)


static func ids() -> Array:
	return MODULES.keys()


static func spec(module_id: String) -> Dictionary:
	return MODULES[module_id]


## Defaults filled in, then `pPerStack` folded into `p` for `stacks` copies.
static func resolve_params(module_id: String, given: Dictionary, stacks: int) -> Dictionary:
	var specs: Dictionary = MODULES[module_id]["params"]
	var out := {}
	for key in specs:
		out[key] = given.get(key, specs[key][3])
	for key in specs:
		var per: String = key + "PerStack"
		if specs.has(per):
			out[key] = out[key] + out[per] * (stacks - 1)
	return out


static func create(module_id: String, hook_name: String, given: Dictionary, stacks: int) -> ProjModule:
	var m: ProjModule = MODULES[module_id]["script"].new()
	m.id = module_id
	m.hook = ProjModule.hook_from_name(hook_name)
	m.stacks = stacks
	m.params = resolve_params(module_id, given, stacks)
	m.setup()
	return m


## Random valid params for the fuzzer (from the given RNG, never the global one).
static func random_params(module_id: String, rng: RandomNumberGenerator, status_ids: Array) -> Dictionary:
	var specs: Dictionary = MODULES[module_id]["params"]
	var out := {}
	for key in specs:
		var s: Array = specs[key]
		match s[0]:
			"int":
				out[key] = rng.randi_range(s[1], s[2])
			"float":
				out[key] = snappedf(rng.randf_range(s[1], s[2]), 0.01)
			"status":
				out[key] = status_ids[rng.randi_range(0, status_ids.size() - 1)]
	return out
