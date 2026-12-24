class_name EnemyAnim
extends RefCounted
## v0.17 (docs/plans/v0.17.md §2, art/v017/CONTRACT.md): a colleague drawn in rows, one per state,
## instead of one walk strip and a procedural pose. The theme gives a type a sheet (enemies.json
## `anim` {sheet, cell, variants by corruption stage, moves: tell kind -> row set}); the Core says
## which phase it is in (EnemyPhase) and how far through its windup; this picks the row and the
## frame and stretches the frames over the sim's own timing. A type without a sheet keeps the
## v0.12 procedural poses (EnemyPose), so the work lands type by type. View only.

## Row index and frame count per row name (the contract's grid: 6 columns).
const COLS := 6
const ROWS := {
	"idle": [0, 4], "walk": [1, 4], "windup": [2, 3], "attack": [3, 2], "hit": [4, 2],
	"death": [5, 6], "surprised": [6, 2], "windup_b": [7, 3], "attack_b": [8, 2],
	"windup_c": [9, 3], "attack_c": [10, 2],
}
## The rows every sheet must have (the seven poses; move rows per `moves`).
const POSES: Array[String] = ["idle", "walk", "windup", "attack", "hit", "death", "surprised"]
## Ticks per idle frame (~6 fps at 60 ticks) and per walk frame.
const IDLE_TICKS := 10
const WALK_TICKS := 6
## A hit shows the hit row this long (the first half frame 1, then frame 2), when nothing with a
## promise runs (a hit never hides a tell: AGENTS.md rule 8, docs/plans/v0.17.md §4.4).
const HIT_TICKS := 12
## The windup's frames: frame 1 until WINDUP_F1 of the windup, frame 2 until WINDUP_HELD, then the
## held tell (frame 3) until it strikes.
const WINDUP_F1 := 0.25
const WINDUP_HELD := 0.55
## The freed colleague (the death row): the jolt and the glitch (frames 1-4) over DEATH_GLITCH s,
## then it walks off (frames 5-6) for DEATH_WALK s, fading in the last half.
const DEATH_GLITCH := 0.5
const DEATH_WALK := 0.7


## The row (name) and frame of enemy slot e this tick. `anim`: the type's `anim` block; `moved`:
## it moved this tick.
static func pick(sim: CoreSim, e: int, anim: Dictionary, moved: bool) -> Array:
	var en := sim.enemies
	var phase := EnemyPhase.of(sim, e, moved)
	var rs := str(anim.get("moves", {}).get(EnemyPhase.move_kind(sim, e), ""))
	if not ROWS.has("windup" + rs):
		rs = ""
	var since_hit: int = sim.tick - en.hurt_tick[e]
	var hit := en.hurt_tick[e] >= 0 and since_hit >= 0 and since_hit < HIT_TICKS
	match phase:
		EnemyPhase.WINDUP:
			var f := EnemyPhase.fill(sim, e)
			return ["windup" + rs, 0 if f < WINDUP_F1 else (1 if f < WINDUP_HELD else 2)]
		EnemyPhase.ROAR:
			return ["windup", 2]
		EnemyPhase.STRIKE:
			return ["attack" + rs, 0]
		EnemyPhase.RECOVER:
			return ["hit", 0] if hit else ["attack" + rs, 1]
		EnemyPhase.SURPRISED:
			var since: int = sim.tick - maxi(en.born_tick[e], en.daze_tick[e])
			return ["surprised", 0 if since < int(EnemyPhase.SURPRISE_S * 0.5 * CoreSim.TICKS_PER_SECOND) else 1]
		EnemyPhase.STAGGER:
			return ["hit", 0 if hit and since_hit < HIT_TICKS / 2 else 1]
	if hit:
		return ["hit", 0 if since_hit < HIT_TICKS / 2 else 1]
	if phase == EnemyPhase.MOVE:
		return ["walk", (sim.tick / WALK_TICKS + en.id[e]) % int(ROWS["walk"][1])]
	return ["idle", (sim.tick / IDLE_TICKS + en.id[e]) % int(ROWS["idle"][1])]


## The frame index in a COLS-wide sheet of row `name`, frame `k`.
static func frame_index(name: String, k: int) -> int:
	var row: Array = ROWS.get(name, ROWS["idle"])
	return int(row[0]) * COLS + clampi(k, 0, int(row[1]) - 1)


## The death row's frame and alpha at `age` s after the free; frame -1 when it is over.
static func death_frame(age: float) -> Array:
	if age < DEATH_GLITCH:
		return [mini(int(age / DEATH_GLITCH * 4.0), 3), 1.0]
	var w := age - DEATH_GLITCH
	if w >= DEATH_WALK:
		return [-1, 0.0]
	var fade := clampf((w / DEATH_WALK - 0.5) * 2.0, 0.0, 1.0)
	return [4 + int(w / 0.12) % 2, 1.0 - fade]


## The sheet of `anim` for corruption stage `stage` (the highest variant at or below it).
static func sheet_for(anim: Dictionary, stage: int) -> String:
	var rel := str(anim.get("sheet", ""))
	var variants: Dictionary = anim.get("variants", {})
	for k in range(stage, 0, -1):
		if variants.has(str(k)):
			return str(variants[str(k)])
	return rel


## Checks one type's `anim` block against the rows: empty when fine, else the problems.
static func validate(def: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var anim = def.get("anim", null)
	if anim == null:
		return out
	if not anim is Dictionary or str(anim.get("sheet", "")).is_empty():
		out.append("%s: anim needs a sheet" % def.get("id", "?"))
		return out
	var cell = anim.get("cell", null)
	if not cell is Array or cell.size() != 2:
		out.append("%s: anim.cell must be [w, h]" % def.get("id", "?"))
	var moves: Dictionary = anim.get("moves", {})
	for kind in moves:
		if not ROWS.has("windup" + str(moves[kind])):
			out.append("%s: anim.moves.%s names no row set" % [def.get("id", "?"), kind])
	for at in def.get("attacks", []):
		if at is Dictionary and CoreSim.is_move_attack(at) and not moves.has(CoreSim.tell_kind(at)):
			out.append("%s: attack kind %s has no windup row (anim.moves)" % [def.get("id", "?"), CoreSim.tell_kind(at)])
	return out
