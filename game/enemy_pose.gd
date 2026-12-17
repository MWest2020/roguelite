class_name EnemyPose
extends RefCounted
## v0.12 (Mark, 15 Dec 2026: "we don't want red hints. You want the player to have to learn ...
## better you have to learn something than mindless avoiding same crappy projectiles"): an enemy
## tells its next move with its body, not with a drawn telegraph. While it winds up (CoreSim
## MV_WINDUP) the game acts out the attack's pose on its sprite: a squash, a lean, a hop, a
## tremble. Each move kind has a pose of its own, and the theme may pick another per attack
## (enemies.json `pose`), so a dash, a slam, an aimed shot, a ring, a summon and a rally each look
## different, and each colleague says it in its own voice (game/sfx.gd). The running move has a
## pose too (a dash leans into its run, a bounce spins), a boss changing phase shakes and swells.
## View only: reads the sim, never changes it, draws nothing from an RNG.
##
## Poses (`fill` runs 0 -> 1 over the windup; `dir` is where the move goes, `tick` the sim tick):
##   crouch  (dash)   sinks low and wide and leans back, away from where it will run; the feet
##                    shuffle in the last half
##   paw     (dash)   bobs twice on the spot, leaning back, then holds
##   draw    (shot)   leans back from the aim and grows a little taller; steady, then trembles
##                    in the last quarter; a glint in the last fifth
##   wind    (shot)   rocks back and forth, faster and smaller towards the release
##   inflate (ring)   puffs up on both axes; trembles at the end
##   spin    (ring, bounce) turns round on the spot, faster and faster, sinking a little
##   coil    (bounce) squashes down while it turns, like a spring
##   rise    (slam)   rises off the floor and stretches up, highest just before the blow
##   stomp   (slam)   two heavy hops, squashing on each landing
##   beckon  (summon) sways side to side and hops once
##   cheer   (rally)  three quick jumps, stretching up
##   rage    (a boss's phase change) shakes hard and swells
##   yell    (v0.14, Karen goes ballistic) rises onto her toes, leans in and trembles harder
##           towards the release; the game also swaps in the sprite's `-yell` frame (the hand in
##           the air) when the theme has one (`name` in `frame`)
##   (v0.14) a sidestep (CoreSim dodge_fill): a quick low hop aside

const KIND_POSES := {
	"dash": "crouch", "shot": "draw", "ring": "inflate", "slam": "rise", "summon": "beckon",
	"rally": "cheer", "bounce": "spin", "phase": "rage",
}
const POSES: Array[String] = ["crouch", "paw", "draw", "wind", "inflate", "spin", "coil", "rise", "stomp",
	"beckon", "cheer", "rage", "yell"]
## v0.14 poses with a drawn frame of their own (<sprite base>-<pose>.png, one frame).
const FRAME_POSES: Array[String] = ["yell"]


## The pose of attack `at` (its `pose`, else its tell kind's).
static func pose_of(at: Dictionary) -> String:
	var p := str(at.get("pose", ""))
	if p in POSES:
		return p
	return KIND_POSES.get(CoreSim.tell_kind(at), "draw")


## The sprite's transform for enemy slot e this tick: {off: Vector2 (game pixels), scale: Vector2,
## rot: float (radians, about the feet), flip: -1 (leave it) / 0 / 1, glint: bool}.
static func of(sim: CoreSim, e: int) -> Dictionary:
	var out := {"off": Vector2.ZERO, "scale": Vector2.ONE, "rot": 0.0, "flip": -1, "glint": false, "frame": ""}
	var en := sim.enemies
	var state: int = en.mv_state[e]
	# v0.14 a sidestep (CoreSim ai `dodge`): a quick low hop, squashed on take-off and landing.
	var hop := sim.dodge_fill(e)
	if hop >= 0.0 and state == EnemyPool.MV_NONE:
		var up := sin(hop * PI)
		out["off"] = Vector2(0.0, -5.0 * up)
		out["scale"] = Vector2(1.0 + 0.12 * (1.0 - up), 1.0 - 0.12 * (1.0 - up))
		return out
	if state == EnemyPool.MV_NONE:
		return out
	var tick := sim.tick + en.id[e] * 7
	if state == EnemyPool.MV_PHASE:
		var f := clampf(1.0 - en.mv_t[e] / maxf(en.mv_len[e], 0.001), 0.0, 1.0)
		return act("rage", f, Vector2.RIGHT, tick)
	var t: int = en.type[e]
	if t >= sim.enemy_defs.size():
		return out
	var attacks: Array = sim.enemy_defs[t].get("attacks", [])
	var a := int(en.mv_attack[e])
	if a >= attacks.size():
		return out
	var at: Dictionary = attacks[a]
	var dir: Vector2 = en.mv_dir[e]
	match state:
		EnemyPool.MV_WINDUP:
			var f := clampf(1.0 - en.mv_t[e] / maxf(en.mv_len[e], 0.001), 0.0, 1.0)
			var pose := pose_of(at)
			var acted := act(pose, f, dir, tick)
			acted["frame"] = pose if pose in FRAME_POSES else ""
			return acted
		EnemyPool.MV_DASH:
			# Leaning into the run, stretched along it.
			var side := 1.0 if dir.x >= 0.0 else -1.0
			out["rot"] = 0.28 * side
			out["scale"] = Vector2(1.15, 0.9)
			out["flip"] = 1 if dir.x < 0.0 else 0
		EnemyPool.MV_BOUNCE:
			out["flip"] = (tick / 3) % 2
			out["scale"] = Vector2(1.0, 0.88)
	return out


## The pose `name` at windup share `f` (0..1), towards `dir`, on tick `tick`.
static func act(name: String, f: float, dir: Vector2, tick: int) -> Dictionary:
	var out := {"off": Vector2.ZERO, "scale": Vector2.ONE, "rot": 0.0, "flip": -1, "glint": false, "frame": ""}
	var side := 1.0 if dir.x >= 0.0 else -1.0
	var sm := f * f * (3.0 - 2.0 * f)
	match name:
		"crouch":
			out["scale"] = Vector2(1.0 + 0.16 * sm, 1.0 - 0.2 * sm)
			out["rot"] = -0.22 * side * sm
			out["off"] = Vector2(-2.0 * side * sm, 0.0)
			if f > 0.5 and (tick / 4) % 2 == 0:
				out["off"].x += side
			out["flip"] = 1 if dir.x < 0.0 else 0
		"paw":
			out["off"] = Vector2(-side * 2.0 * sm, -3.0 * absf(sin(minf(f, 0.75) * 4.0 * PI / 0.75 * 0.5)))
			out["rot"] = -0.16 * side * sm
			out["scale"] = Vector2(1.0 + 0.08 * sm, 1.0 - 0.1 * sm)
			out["flip"] = 1 if dir.x < 0.0 else 0
		"draw":
			out["rot"] = -0.18 * side * sm
			out["scale"] = Vector2(1.0 - 0.04 * sm, 1.0 + 0.07 * sm)
			if f > 0.75:
				out["off"] = Vector2(float((tick % 3) - 1), 0.0)
			out["glint"] = f > 0.8 and f < 0.97
			out["flip"] = 1 if dir.x < 0.0 else 0
		"wind":
			var swing := sin(f * f * 7.0 * PI)
			out["rot"] = 0.24 * swing * (1.0 - 0.6 * f)
			out["off"] = Vector2(-side * 1.5 * sm, 0.0)
			out["glint"] = f > 0.85 and f < 0.98
			out["flip"] = 1 if dir.x < 0.0 else 0
		"inflate":
			var puff := 1.0 + 0.24 * sm
			out["scale"] = Vector2(puff, puff)
			if f > 0.8:
				out["off"] = Vector2(float((tick % 3) - 1), float((tick / 2) % 2))
		"spin":
			var rate := maxi(int(round(9.0 - 7.0 * f)), 2)
			out["flip"] = (tick / rate) % 2
			out["scale"] = Vector2(1.0, 1.0 - 0.1 * sm)
		"coil":
			var rate := maxi(int(round(8.0 - 6.0 * f)), 2)
			out["flip"] = (tick / rate) % 2
			out["scale"] = Vector2(1.0 + 0.18 * sm, 1.0 - 0.26 * sm)
		"rise":
			out["off"] = Vector2(0.0, -7.0 * sm)
			out["scale"] = Vector2(1.0 - 0.1 * sm, 1.0 + 0.22 * sm)
			if f > 0.85:
				out["off"].x = float((tick % 3) - 1)
		"stomp":
			var hop := absf(sin(f * 2.0 * PI))
			out["off"] = Vector2(0.0, -6.0 * hop)
			var land := 1.0 - hop
			out["scale"] = Vector2(1.0 + 0.14 * land * sm, 1.0 - 0.16 * land * sm)
		"beckon":
			out["rot"] = 0.14 * sin(f * 4.0 * PI)
			out["off"] = Vector2(0.0, -3.0 * maxf(sin(f * PI), 0.0) if f > 0.5 else 0.0)
		"cheer":
			var jump := absf(sin(f * 3.0 * PI))
			out["off"] = Vector2(0.0, -5.0 * jump)
			out["scale"] = Vector2(1.0 - 0.06 * jump, 1.0 + 0.12 * jump)
		"yell":
			out["off"] = Vector2(side * 1.5 * sm, -3.0 * sm)
			out["scale"] = Vector2(1.0 - 0.05 * sm, 1.0 + 0.1 * sm)
			out["rot"] = 0.1 * side * sm
			if f > 0.4:
				var amp := 1 + int(f * 2.0)
				out["off"] += Vector2(float((tick % (2 * amp + 1)) - amp), 0.0)
			out["flip"] = 1 if dir.x < 0.0 else 0
		"rage":
			out["off"] = Vector2(float((tick % 5) - 2), float((tick / 2) % 3 - 1))
			var grow := 1.0 + 0.16 * sm
			out["scale"] = Vector2(grow, grow)
	return out
