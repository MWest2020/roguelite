class_name Fixtures
extends RefCounted
## Helpers for tests: synthetic items and enemies that need no theme.

const DUMMY := {"behaviour": "chase", "hp": 1000000.0, "speed": 0.0, "radius": 10.0, "contactDamage": 0.0}
const WALKER := {"behaviour": "chase", "hp": 30.0, "speed": 40.0, "radius": 10.0, "contactDamage": 1.0}
const SHOOTER := {
	"behaviour": "ranged", "hp": 25.0, "speed": 35.0, "radius": 10.0, "contactDamage": 1.0, "keepDistance": 110.0,
	"attacks": [{"kind": "shot", "shape": "circle", "interval": 1.6, "speed": 90.0, "count": 3, "spread": 30.0}],
}


static func item(id: String, modules: Array = [], quality: int = 1, stats: Dictionary = {}, visual: Dictionary = {}) -> ItemDef:
	return ItemDef.from_dict({
		"id": id, "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR", "type": "passive",
		"quality": quality, "pools": ["treasure"], "tags": [], "stats": stats, "modules": modules, "visual": visual,
	})


static func mod(module_id: String, hook: String, params: Dictionary = {}) -> Dictionary:
	return {"module": module_id, "hook": hook, "params": params}


## A sim in an empty room (no waves), so the test places its own enemies.
static func sim(items: Array, seed_code: String = "TESTSEED") -> CoreSim:
	var typed: Array[ItemDef] = []
	typed.assign(items)
	return CoreSim.new({"seed": seed_code, "items": typed, "enemy_defs": [DUMMY, WALKER, SHOOTER], "wave_sizes": [0], "god_mode": true})


## A point relative to the player's start (tests are written as offsets, independent of the grid).
static func at(dx: float, dy: float) -> Vector2:
	return Vector2(RoomLayout.PLAYER_START) + Vector2(dx, dy)


static func add_enemy(s: CoreSim, p: Vector2, def_index: int = 0) -> int:
	return s.enemies.add(s.enemy_defs[def_index], def_index, p, 0.0)


static func run(s: CoreSim, ticks: int, move: Vector2 = Vector2.ZERO, aim: int = -1) -> void:
	for t in ticks:
		s.step(move, aim)
