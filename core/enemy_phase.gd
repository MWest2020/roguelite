class_name EnemyPhase
extends RefCounted
## v0.17 (docs/plans/v0.17.md §2, Mark 23 Dec 2026: "Next main milestone to focus on is enemy
## animation, movement and attacks"): the phase an enemy is in, named, so the game can pick a drawn
## row for it and stretch the frames over the sim's own timing. The Core knows phases, never
## sprites (AGENTS.md rule 6): a balance change to a `windup` never needs a new drawing.
##
##   IDLE       standing
##   MOVE       walking (it moved this tick)
##   SURPRISED  just came in (SURPRISE_S after it was added), or dazed after a dash into a wall
##   WINDUP     a move's tell (MV_WINDUP); fill() runs 0 -> 1 over it
##   STRIKE     the move itself: a dash or bounce running, or the first STRIKE_S after a shot,
##              slam, summon or rally went off
##   RECOVER    after the strike, still stunned by the move's `recover`: the opening
##   STAGGER    stunned by anything else (a status, a shove)
##   ROAR       a boss's phase change (MV_PHASE)
## The hit (a flinch over any phase) is the view's: EnemyPool.hurt_tick.

const IDLE := 0
const MOVE := 1
const SURPRISED := 2
const WINDUP := 3
const STRIKE := 4
const RECOVER := 5
const STAGGER := 6
const ROAR := 7
const NAMES: Array[String] = ["idle", "move", "surprised", "windup", "strike", "recover", "stagger", "roar"]

## Seconds a colleague is surprised when it comes in (the room's start, a summon, a split).
const SURPRISE_S := 0.4
## Seconds the strike frame shows after an instant move (a shot, a slam) before the follow-through.
const STRIKE_S := 0.15


## The phase of enemy slot e. `moved`: it moved this tick (the view knows; the sim does not keep
## the last position).
static func of(sim: CoreSim, e: int, moved := false) -> int:
	var en := sim.enemies
	match int(en.mv_state[e]):
		EnemyPool.MV_PHASE:
			return ROAR
		EnemyPool.MV_WINDUP:
			return WINDUP
		EnemyPool.MV_DASH, EnemyPool.MV_BOUNCE:
			return STRIKE
	var since_strike: int = sim.tick - en.strike_tick[e]
	if en.stun[e] > 0.0:
		if sim.tick - en.daze_tick[e] <= since_strike and sim.tick - en.daze_tick[e] < CoreSim.TICKS_PER_SECOND * 3:
			return SURPRISED
		if since_strike < int(STRIKE_S * CoreSim.TICKS_PER_SECOND) and not _ran(sim, e):
			return STRIKE
		if since_strike < CoreSim.TICKS_PER_SECOND * 3:
			return RECOVER
		return STAGGER
	if sim.tick - en.born_tick[e] < int(SURPRISE_S * CoreSim.TICKS_PER_SECOND):
		return SURPRISED
	return MOVE if moved else IDLE


## How far through its windup (or roar) enemy e is, 0..1.
static func fill(sim: CoreSim, e: int) -> float:
	var en := sim.enemies
	return clampf(1.0 - en.mv_t[e] / maxf(en.mv_len[e], 0.001), 0.0, 1.0)


## The tell kind of the move enemy e runs or last ran ("dash", "shot", "ring", "slam", "summon",
## "rally", "bounce"), or "" when it has none.
static func move_kind(sim: CoreSim, e: int) -> String:
	var t: int = sim.enemies.type[e]
	if t >= sim.enemy_defs.size():
		return ""
	var attacks: Array = sim.enemy_defs[t].get("attacks", [])
	var a := int(sim.enemies.mv_attack[e])
	if a >= attacks.size() or not attacks[a] is Dictionary:
		return ""
	return CoreSim.tell_kind(attacks[a])


## True when the last move was a run (a dash or a bounce): its strike was the run itself.
static func _ran(sim: CoreSim, e: int) -> bool:
	return move_kind(sim, e) in ["dash", "bounce"]
