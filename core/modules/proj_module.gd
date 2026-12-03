class_name ProjModule
extends RefCounted
## Base class of a projectile module (spec §5.1).
##
## A projectile is a stack of behaviours: items add modules to six fixed hooks, and every module
## acts on every player projectile, including the ones other modules spawn (split splinters,
## chain jumps, kill bursts). A module never replaces another unless it is designed to.
##
## Hooks and the callback a module overrides for them:
##   onFire   -> on_fire(sim, volley)        changes the volley when the player fires
##   shape    -> on_spawn(), on_motion(), on_range_end(); render_mode() names the silhouette
##   onFlight -> on_flight(sim, i, dt)       every tick, for every live projectile
##   onHit    -> on_hit(sim, i, hit)         a projectile touched an enemy or a wall
##   onKill   -> on_kill(sim, kill)          an enemy was defeated by player damage
##   onExpire -> on_expire(sim, i)           a projectile ended (range, wall, return), not by a hit
## on_spawn() is also called for non-shape modules that set per-projectile counters (pierce,
## bounce); Build lists those in `spawn_mods`.
##
## Params arrive resolved: for every param `p` with a `pPerStack` sibling, the value is
## p + pPerStack x (copies - 1); setup() runs once after that. Spawning goes through
## sim.spawn_child(), which enforces the recursion cap (depth 3; beyond it the effect becomes
## flat damage) and the 600-projectile merge.

enum Hook { ON_FIRE, SHAPE, ON_FLIGHT, ON_HIT, ON_KILL, ON_EXPIRE }
const HOOK_NAMES: Array[String] = ["onFire", "shape", "onFlight", "onHit", "onKill", "onExpire"]

var id := ""
var hook := Hook.ON_HIT
var params := {}
var stacks := 1
var quality := 0
## Index of the item's first copy in the pickup order.
var order := 0
var item_id := ""
## True when the module overrides on_spawn and must run for every new projectile.
var uses_spawn := false
var uses_motion := false
var uses_range_end := false
## True when several instances of this module on one hook fold into one (absorb()): the
## per-tick and per-spawn modules, so a build with 13 wave items still makes one call per
## projectile per tick, and two lasers do not multiply each other's speed.
var mergeable := false
## False for a module that only acts through on_spawn (pierce): Build keeps it off the hook's
## per-event list.
var uses_hook := true


static func hook_from_name(hook_name: String) -> int:
	return HOOK_NAMES.find(hook_name)


## Called once after `params` are resolved: modules copy their params into typed fields here,
## because the per-tick callbacks run for up to 600 projectiles.
func setup() -> void:
	pass


## Folds another instance of the same module (same hook) into this one. Only called when
## `mergeable`; each module documents how it combines (sum, max, or a list).
func absorb(_other: ProjModule) -> void:
	pass


func p(key: String) -> float:
	return float(params[key])


func pi(key: String) -> int:
	return int(params[key])


## Shape modules return a render mode: bullet, laser, wave, boomerang, orbit, arc, explode-at-range.
func render_mode() -> String:
	return ""


func on_fire(_sim, _volley: Array) -> void:
	pass


func on_spawn(_sim, _i: int) -> void:
	pass


func on_motion(_sim, _i: int, _dt: float) -> void:
	pass


## Called when a projectile's range runs out. Return true to keep it alive (boomerang).
func on_range_end(_sim, _i: int) -> bool:
	return false


func on_flight(_sim, _i: int, _dt: float) -> void:
	pass


func on_hit(_sim, _i: int, _hit) -> void:
	pass


func on_kill(_sim, _kill) -> void:
	pass


func on_expire(_sim, _i: int) -> void:
	pass
