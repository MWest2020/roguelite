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
	"idle": [0, 4], "walk": [1, 6], "windup": [2, 3], "attack": [3, 3], "hit": [4, 2],
	"death": [5, 6], "surprised": [6, 5], "windup_b": [7, 3], "attack_b": [8, 3],
	"windup_c": [9, 3], "attack_c": [10, 3],
	# Round 9: a drawn turn (three-quarter, between the facings), shown a few ticks after a flip;
	# optional (a sheet without the row keeps the plain flip).
	"turn": [11, 1],
	# Round 10: a run (4 frames) for bursts, charges and anything much faster than its walk;
	# optional like the turn.
	"run": [12, 4],
	# Lore phase 3 (review of #136: every boss move its own tell): two more optional move sets,
	# D and E, for a type with more moves than three sets (B.U.D.D.Y. 2.0's spinner and citations).
	"windup_d": [13, 3], "attack_d": [14, 3],
	"windup_e": [15, 3], "attack_e": [16, 3],
}
## The rows every sheet must have (the seven poses; move rows per `moves`).
const POSES: Array[String] = ["idle", "walk", "windup", "attack", "hit", "death", "surprised"]
## The surprised row: 1-2 the startle (coming in, a charge spotted), 3 dazed (a dash into a wall),
## 4 the roar (a boss's phase change).
const SURPRISE_DAZED := 2
const SURPRISE_ROAR := 3
## Ticks per frame of the roar's two frames (4 and 5).
const ROAR_TICKS := 6
## The attack row: 1 the strike, 2 the follow-through for FOLLOW_S after the move ended, 3 the
## off-balance recovery (the punish window) for the rest of its `recover`.
const FOLLOW_S := 0.12
## Ticks per idle frame (~6 fps at 60 ticks) and per walk frame.
const IDLE_TICKS := 10
const IDLE_STEP := 14
const IDLE_BREATH := 40
const WALK_TICKS := 6
## A hit shows the hit row this long (the first half frame 1, then frame 2), when nothing with a
## promise runs (a hit never hides a tell: AGENTS.md rule 8, docs/plans/v0.17.md §4.4).
const HIT_TICKS := 12
const WALK_MIN := 14.0
const SHUFFLE_MIN := 3.0
## Round 4: the squash (frame 1) only HIT_F1 ticks, the recoil (frame 2) the rest, so under steady
## fire the second frame is seen too.
## Anim pass round 2: 7 (was 4), so the folded key pose is seen in colour after the one white tick.
const HIT_F1 := 7
## The windup's frames: frame 1 until WINDUP_F1 of the windup, frame 2 until WINDUP_HELD, then the
## held tell (frame 3) until it strikes.
## Round 4 (both reviewers): the motion into the pose gets half the windup, the held tell the rest.
const WINDUP_F1 := 0.22
const WINDUP_HELD := 0.52
const MOTION_TICKS := 6.0
## The freed colleague (the death row): the jolt and the glitch (frames 1-3) over DEATH_GLITCH s,
## the plain colleague dazed (frame 4) for DEATH_DAZED s, then it walks off (frames 5-6) for
## DEATH_WALK s, fading over the last DEATH_FADE s of it.
## Anim pass round 3: the glitch frames uneven (DEATH_GLITCH_AT: the jolt short, the slump held,
## so the sag is seen), the dazed and walk-off beats longer (the freed colleague was drawn under the
## floor until this round, so nobody saw them; main.gd _freed_step).
const DEATH_GLITCH := 0.42
const DEATH_GLITCH_AT := [0.08, 0.20]
const DEATH_DAZED := 0.45
const DEATH_WALK := 0.9
## Round 4: it fades over the whole walk (a freed colleague lingering at full strength was clutter).
const DEATH_FADE := 0.4


## The row (name) and frame of enemy slot e this tick. `anim`: the type's `anim` block; `moved`:
## it moved this tick.
static func pick(sim: CoreSim, e: int, anim: Dictionary, moved: bool, speed := 0.0, attack_ids: Array = [], walk_phase := -1.0, has_run := false) -> Array:
	var en := sim.enemies
	var phase := EnemyPhase.of(sim, e, moved)
	var rs := row_set(anim, EnemyPhase.move_kind(sim, e), str(attack_ids[en.mv_attack[e]]) if en.mv_attack[e] < attack_ids.size() else "")
	var since_hit: int = sim.tick - en.hurt_tick[e]
	var hit := en.hurt_tick[e] >= 0 and since_hit >= 0 and since_hit < HIT_TICKS
	match phase:
		EnemyPhase.WINDUP:
			# Round 5: the two motion frames get at least MOTION_TICKS each, even in a short windup
			# (never more than a third of it each); the held tell takes the rest.
			var f := EnemyPhase.fill(sim, e)
			var w := maxf(en.mv_len[e] * CoreSim.TICKS_PER_SECOND, 1.0)
			var f1 := maxf(WINDUP_F1, minf(MOTION_TICKS, w / 3.0) / w)
			var f2 := maxf(WINDUP_HELD, f1 + minf(MOTION_TICKS, w / 3.0) / w)
			return ["windup" + rs, 0 if f < f1 else (1 if f < f2 else 2)]
		EnemyPhase.ROAR:
			return ["surprised", SURPRISE_ROAR + (sim.tick / ROAR_TICKS) % 2]
		EnemyPhase.STRIKE:
			return ["attack" + rs, 0]
		EnemyPhase.RECOVER:
			# A hit flinches over the recovery (main.gd), it never hides the opening.
			var from := maxi(en.recover_tick[e], en.strike_tick[e] + int(EnemyPhase.STRIKE_S * CoreSim.TICKS_PER_SECOND))
			var follow := sim.tick - from < int(FOLLOW_S * CoreSim.TICKS_PER_SECOND)
			return ["attack" + rs, 1 if follow else 2]
		EnemyPhase.SURPRISED:
			if en.daze_tick[e] > en.born_tick[e]:
				return ["surprised", SURPRISE_DAZED]
			var since: int = sim.tick - en.born_tick[e]
			return ["surprised", 0 if since < int(EnemyPhase.SURPRISE_S * 0.5 * CoreSim.TICKS_PER_SECOND) else 1]
		EnemyPhase.STAGGER:
			return ["hit", 0 if hit and since_hit < HIT_F1 else 1]
	if hit:
		return ["hit", 0 if since_hit < HIT_F1 else 1]
	# v0.17 the Stagiair plants its feet before a burst, the Scrum Master spots you before a charge
	# (CoreSim._pattern_move's ready state): the startle frame (round 4: never a wind-up frame, so
	# every burst does not teach the player to ignore the start of the real tell).
	# Round 6: the Stagiair's plant is a told dash now (CoreSim emits its tell): his dash's held
	# pose with the vermilion contour; the Scrum Master's spot stays the startle (his own held pose
	# is the slam's).
	if en.mp_s[e] == 2 and en.move_pat[e] == EnemyPool.MP_DART:
		return ["windup" + row_set(anim, "dash", ""), 2]
	if en.mp_s[e] == 2 and en.move_pat[e] == EnemyPool.MP_PATROL:
		return ["surprised", 0]
	# Round 8: a push from the crowd or a knock is no step: below WALK_MIN units/s it stands.
	# Round 9: a small push is a shuffle (the slowest cadence), not a slide.
	var nw := int(anim.get("frames", {}).get("walk", ROWS["walk"][1]))
	# Round 9 (agy): the walk frame from the distance walked (main.gd), so the feet never jump
	# frames when the speed changes.
	# Round 10: a burst, a charge or a pace well over its walk is a run (when the sheet has one).
	if has_run and phase == EnemyPhase.MOVE and walk_phase >= 0.0 and running(sim, e, speed):
		return ["run", int(walk_phase) % int(ROWS["run"][1])]
	if phase == EnemyPhase.MOVE and speed >= SHUFFLE_MIN and walk_phase >= 0.0:
		return ["walk", int(walk_phase) % nw]
	if phase == EnemyPhase.MOVE and speed >= SHUFFLE_MIN and speed < WALK_MIN:
		return ["walk", (sim.tick / 10 + en.id[e]) % nw]
	if phase == EnemyPhase.MOVE and speed >= WALK_MIN:
		# The cadence follows the feet: a dart or a charge pumps the legs faster.
		var n := int(anim.get("frames", {}).get("walk", ROWS["walk"][1]))
		var per := clampi(roundi(float(WALK_TICKS) * 70.0 / maxf(speed, 1.0)), 3, 10)
		return ["walk", (sim.tick / per + en.id[e]) % n]
	# Anim pass round 2: a calm breath with the type's fidget as a beat now and then, not a loop of
	# gestures every 0.7 s.
	# Round 3 (the reviews of round 2: it panted): the breath holds each frame IDLE_BREATH ticks;
	# the fidget (frames 2, 3) comes on a timer of its own per colleague, every 4-8 s.
	var period := 240 + (en.id[e] * 97) % 240
	var ph := (sim.tick + en.id[e] * 53) % period
	if ph < 2 * IDLE_STEP:
		return ["idle", 2 + ph / IDLE_STEP]
	# Round 4: a long exhale (frame 0, 2 x IDLE_BREATH), a shorter in-breath (frame 1).
	var br := (sim.tick + en.id[e] * 29) % (IDLE_BREATH * 3)
	return ["idle", 0 if br < IDLE_BREATH * 2 else 1]


## Round 10: true while colleague slot e runs: a dart's burst, a charge, or RUN_OVER x its walk.
static func running(sim: CoreSim, e: int, speed: float) -> bool:
	var en := sim.enemies
	if en.mp_s[e] == 1 and en.move_pat[e] in [EnemyPool.MP_DART, EnemyPool.MP_PATROL]:
		return true
	return en.speed[e] > 0.0 and speed > en.speed[e] * RUN_OVER


const RUN_OVER := 1.45


## The row set ("", "_b", "_c", "_d", "_e") of a move: by its attack id in `anim.moves`, else by its tell kind.
static func row_set(anim: Dictionary, kind: String, attack_id: String) -> String:
	var moves: Dictionary = anim.get("moves", {})
	var rs := str(moves.get(attack_id, moves.get(kind, ""))) if not attack_id.is_empty() else str(moves.get(kind, ""))
	return rs if ROWS.has("windup" + rs) else ""


## The frame index in a COLS-wide sheet of row `name`, frame `k`.
static func frame_index(name: String, k: int) -> int:
	var row: Array = ROWS.get(name, ROWS["idle"])
	return int(row[0]) * COLS + clampi(k, 0, int(row[1]) - 1)


## The death row's frame and alpha at `age` s after the free; frame -1 when it is over.
static func death_frame(age: float) -> Array:
	if age < DEATH_GLITCH:
		return [0 if age < DEATH_GLITCH_AT[0] else (1 if age < DEATH_GLITCH_AT[1] else 2), 1.0]
	if age < DEATH_GLITCH + DEATH_DAZED:
		return [3, 1.0]
	var w := age - DEATH_GLITCH - DEATH_DAZED
	if w >= DEATH_WALK:
		return [-1, 0.0]
	var fade := clampf((w - (DEATH_WALK - DEATH_FADE)) / DEATH_FADE, 0.0, 1.0)
	return [4 + int(w / 0.22) % 2, 1.0 - fade]      # (round 4: steps that match the slower walk-off)


## Seconds the death row plays in all.
static func death_span() -> float:
	return DEATH_GLITCH + DEATH_DAZED + DEATH_WALK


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
	var ids: Array = def.get("attackIds", [])
	var by_kind := {}
	for i in def.get("attacks", []).size():
		var at = def["attacks"][i]
		var aid := str(ids[i]) if i < ids.size() else ""
		if not at is Dictionary or not CoreSim.is_move_attack(at):
			continue
		var kind := CoreSim.tell_kind(at)
		if not moves.has(kind) and not moves.has(aid):
			out.append("%s: attack %s (%s) has no windup row (anim.moves)" % [def.get("id", "?"), aid, kind])
			continue
		# Two kinds of move never share a drawing (a feint between them would show nothing).
		# Lore phase 3: a type with a sheet per phase (anim.phase_sheets) is checked per phase of
		# its pattern: only moves of the same phase meet.
		var rs := row_set(anim, kind, aid)
		var phase_of := _phases_of(def, i)
		for other in by_kind:
			if other != kind and by_kind[other][0] == rs and (phase_of.is_empty() or _meet(phase_of, by_kind[other][1])):
				out.append("%s: %s and %s share the row set '%s'" % [def.get("id", "?"), other, kind, rs])
		if not by_kind.has(kind):
			by_kind[kind] = [rs, phase_of]
		else:
			by_kind[kind] = [rs, by_kind[kind][1] + phase_of]
	return out


## Lore phase 3: the pattern phases attack i plays in, for a type with anim.phase_sheets (empty:
## every phase, the old one-sheet rule).
static func _phases_of(def: Dictionary, i: int) -> Array:
	var anim = def.get("anim", {})
	if not anim is Dictionary or not anim.has("phase_sheets") or not def.get("pattern", null) is Dictionary:
		return []
	var out := []
	var phases: Array = def["pattern"].get("phases", [])
	for k in phases.size():
		var ph: Dictionary = phases[k]
		if i in ph.get("moves", []) or int(ph.get("first", -1)) == i:
			out.append(k)
	return out


static func _meet(a: Array, b: Array) -> bool:
	if a.is_empty() or b.is_empty():
		return true
	for x in a:
		if x in b:
			return true
	return false
