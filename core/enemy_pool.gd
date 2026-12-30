class_name EnemyPool
extends RefCounted
## The enemies in the room, as parallel arrays, plus a uniform grid for the projectile shape
## queries. Enemy types are data handed in by the caller (the theme): the Core knows only the
## behaviours below, never a name or a sprite.
##
## Enemy type fields: behaviour (chase | ranged), hp, speed (px/s), radius, contactDamage (half
## units), keepDistance (ranged), hurtbox, boss (bool), attacks: a list of
## {kind: "shot", shape, interval, delay, speed, count, spread} or
## {kind: "summon", type (an enemy type index), count, interval, delay, max}.
## An empty or missing list: the enemy never attacks at range (only contact damage). Since v0.2
## the first ATTACKS attacks each run on their own cooldown (`delay` postpones the first one).

const MAX := 64
const CELL := 32
## Cells over the 960x540-unit room.
const GRID_W := 30
const GRID_H := 17
## Largest enemy radius the grid query allows for.
const MAX_RADIUS := 18.0
## The hurtbox (what the player's shots hit) is a vertical capsule over the sprite, larger than
## the body circle that walks the room (v0.2, Mark's playtest of 4 Dec 2026: "hitboxes moeten
## groter"). Largest half-width and reach above or below the body centre the data may ask for.
## The grid bins each enemy by its hurtbox's middle and grows a query by the largest extents of
## the live enemies (reach_x, reach_y), so big hurtboxes cost only when such an enemy is there.
const MAX_HURT_RADIUS := 40.0
const MAX_HURT_REACH := 96.0
## Lore round 3 (Mark, 27 Dec 2026: Azathoth "half scherm grootte"): a `wide` hurtbox is a
## rounded box, the rect from (-wide, -up) to (wide, 0) grown by its radius, for a body far
## larger than a colleague; radius, half-width and height may go up to MAX_WIDE.
const MAX_WIDE := 320.0

## Attacks per enemy type that run at once, each on its own cooldown (v0.2 bosses: a type may
## have several; M1 fired only the first). v0.10: 6 (the bosses' moves come on top of their shots).
const ATTACKS := 6

const B_CHASE := 0
const B_RANGED := 1
## v0.11 (Mark, 15 Dec 2026: "we missen het tactisch element"): a flanker walks round to the side
## the player is not facing (aiming or walking) before it closes in.
const B_FLANK := 2

## v0.10 boss moves (Mark, 14 Dec 2026: "bosse more difficult please, mele attack paterns,
## bouncing, dashes.... visueal ques to avoid"): an attack of kind dash, slam or bounce puts its
## enemy in a move. WINDUP: it stands still and shows where it will go (the telegraph, drawn by
## the game from mv_state, mv_t, mv_dir and the attack in mv_attack); DASH: it rushes along mv_dir;
## BOUNCE: it ricochets off the walls along mv_dir. A slam is a windup that ends in a blast.
const MV_NONE := 0
const MV_WINDUP := 1
const MV_DASH := 2
const MV_BOUNCE := 3
## v0.12 (Mark, 15 Dec 2026: "No problem if a boss is hard or erratic the first (couple of)
## times"): a boss with a `pattern` changes phase under a share of its hit points. PHASE: it
## stands and shakes for the phase's `roar` seconds (its own pose and sound), then plays the new
## phase's moves.
const MV_PHASE := 4
## Lore phase 3: under the carpet (an attack of kind `burrow`: Nyarlathotep's crawl): untouchable,
## it moves to its target, then rises (and may erupt).
const MV_BURROW := 5
## v0.17 movement patterns (docs/plans/v0.17.md §3).
const MP_NONE := 0
const MP_CHASE := 1
const MP_DART := 2
const MP_KEEP := 3
const MP_PATROL := 4
const MP_ANCHOR := 5
const MP_FLANK := 6
const MP_STALK := 7
const MOVE_PATTERNS: Array[String] = ["", "chase", "dart", "keep_distance", "patrol_charge", "anchor", "flank", "stalk"]

var count := 0
var next_id := 1
var id := PackedInt32Array()
var type := PackedInt32Array()
var behaviour := PackedInt32Array()
var pos := PackedVector2Array()
var hp := PackedFloat32Array()
var max_hp := PackedFloat32Array()
var radius := PackedFloat32Array()
## Hurtbox: a capsule from (0, -hurt_up) to (0, hurt_down) around the body centre, radius hurt_r.
var hurt_r := PackedFloat32Array()
var hurt_up := PackedFloat32Array()
var hurt_down := PackedFloat32Array()
## Lore round 3: the half-width of a rounded-box hurtbox (0: the vertical capsule above).
var hurt_w := PackedFloat32Array()
var speed := PackedFloat32Array()
var shot_cd := PackedFloat32Array()
var stun := PackedFloat32Array()
var alive := PackedByteArray()
## v0.3: 0 an ordinary enemy, 1 an elite or a summoned boss (no boss bar, no "boss freed"), 2 the
## floor's boss.
var rank := PackedByteArray()
## v0.3: 1 for an enemy a summon made (it gives no xp, so a summoning boss cannot be farmed).
var summoned := PackedByteArray()
## Last tick this enemy took damage (softlock detection, hit flash).
var hurt_tick := PackedInt32Array()
## Damage-taken multiplier from statuses (freeze), kept up to date by CoreSim.
var taken_mult := PackedFloat32Array()
## status[k * MAX + e] = seconds left of status k on enemy slot e.
var status := PackedFloat32Array()
var status_count := 0
## v0.10 boss moves: state (MV_*), seconds left in it, direction, the attack index that started
## it, the windup's full length (for the telegraph's fill) and the dashes left in a chain.
var mv_state := PackedByteArray()
var mv_t := PackedFloat32Array()
var mv_len := PackedFloat32Array()
var mv_dir := PackedVector2Array()
var mv_attack := PackedByteArray()
var mv_left := PackedByteArray()
## v0.11 tactical enemies: the way the enemy faces (a unit vector; it turns towards the player at
## its type's `shield.turn`), the cosine of half its shield's front arc (2.0: no shield), the turn
## rate in radians per second, and the seconds of a rally's haste left.
var face := PackedVector2Array()
var shield_cos := PackedFloat32Array()
var shield_turn := PackedFloat32Array()
var haste := PackedFloat32Array()
## v0.12 boss patterns (CoreSim._pattern_next): the phase it plays (index into its pattern), the
## seconds until it picks its next move, the attack a combo chains next (index + 1, 0 none), the
## attack a feint turns into half way through the windup (index + 1, 0 none) and the attack it
## played last (index + 1; a pattern never picks the same move twice in a row when it has others).
var pat_phase := PackedByteArray()
var pat_cd := PackedFloat32Array()
var combo := PackedByteArray()
var mv_feint := PackedByteArray()
var last_move := PackedByteArray()
## v0.12 the tentacle arm's lash: seconds this enemy is held (it cannot move or attack, and a
## shield bearer's shield is down).
var held := PackedFloat32Array()

## v0.16 statuses 2.0 (docs/plans/v0.16.md §5): stacks[k * MAX + e] the stacks of an intensity
## status (each stack wears off on its own: when the timer runs out one stack goes and the timer
## starts again), immune[k * MAX + e] seconds the status cannot land again (immuneAfter);
## per enemy the factors of its acting statuses this tick (CoreSim._update_enemies): its tell
## (tell_mult), its attack rate (rate_mult), degrees added to its aim (aim_add), 1 when it aims
## where the player is (no_lead) and 1 when it starts no attack (quiet); lure_hits counts hits
## taken while lured (a cake), st_tick the tick a wander (out of office) began; marked is 1 once
## the player's first hit landed (the Lanyard of Badges), near_done 1 once a proximity trigger
## fired on it (the Slippers).
var stacks := PackedByteArray()
## Bit k set while status k may be on (smask) or its immunity may run (imask): the enemy loop
## visits only those (agy's review of #110: 64 x 17 slots every tick otherwise).
var smask := PackedInt64Array()
var imask := PackedInt64Array()
var immune := PackedFloat32Array()
var tell_mult := PackedFloat32Array()
var rate_mult := PackedFloat32Array()
var aim_add := PackedFloat32Array()
var no_lead := PackedByteArray()
var quiet := PackedByteArray()
var lure_hits := PackedByteArray()
var st_tick := PackedInt32Array()
var marked := PackedByteArray()
var near_done := PackedByteArray()

## v0.17 (docs/plans/v0.17.md §2-§3): what the drawn rows need from the Core, by tick: when the
## enemy came in (born_tick: it is surprised a moment), when its last move struck (strike_tick:
## the strike frame, then the follow-through while it recovers) and when it last ran into a wall
## (daze_tick). The Core knows phases, never sprites (rule 6): EnemyPhase names them.
var born_tick := PackedInt32Array()
var strike_tick := PackedInt32Array()
var daze_tick := PackedInt32Array()
## v0.17 the tick its last move ended (the follow-through, then the recovery).
var recover_tick := PackedInt32Array()
## The sim's tick, set by CoreSim every step, so add() can stamp born_tick.
var now_tick := 0
## v0.17 movement patterns (enemies.json `move`; CoreSim._pattern_move): the pattern (MP_*), a
## timer, a small state and a vector (a burst's way, a patrol's centre).
var move_pat := PackedByteArray()
var mp_t := PackedFloat32Array()
var mp_s := PackedByteArray()
var mp_v := PackedVector2Array()

## Enemy id -> slot, rebuilt on add and compact.
var slot_by_id := {}

var reach_x := MAX_RADIUS
var reach_y := MAX_RADIUS
var grid_head := PackedInt32Array()
var grid_next := PackedInt32Array()


func _init(statuses: int) -> void:
	status_count = statuses
	id.resize(MAX)
	type.resize(MAX)
	behaviour.resize(MAX)
	pos.resize(MAX)
	hp.resize(MAX)
	max_hp.resize(MAX)
	radius.resize(MAX)
	hurt_r.resize(MAX)
	hurt_up.resize(MAX)
	hurt_down.resize(MAX)
	hurt_w.resize(MAX)
	speed.resize(MAX)
	shot_cd.resize(MAX * ATTACKS)
	stun.resize(MAX)
	alive.resize(MAX)
	rank.resize(MAX)
	summoned.resize(MAX)
	hurt_tick.resize(MAX)
	taken_mult.resize(MAX)
	status.resize(MAX * maxi(statuses, 1))
	stacks.resize(MAX * maxi(statuses, 1))
	smask.resize(MAX)
	imask.resize(MAX)
	immune.resize(MAX * maxi(statuses, 1))
	tell_mult.resize(MAX)
	rate_mult.resize(MAX)
	aim_add.resize(MAX)
	no_lead.resize(MAX)
	quiet.resize(MAX)
	lure_hits.resize(MAX)
	st_tick.resize(MAX)
	marked.resize(MAX)
	near_done.resize(MAX)
	mv_state.resize(MAX)
	mv_t.resize(MAX)
	mv_len.resize(MAX)
	mv_dir.resize(MAX)
	mv_attack.resize(MAX)
	mv_left.resize(MAX)
	face.resize(MAX)
	shield_cos.resize(MAX)
	shield_turn.resize(MAX)
	haste.resize(MAX)
	pat_phase.resize(MAX)
	pat_cd.resize(MAX)
	combo.resize(MAX)
	mv_feint.resize(MAX)
	last_move.resize(MAX)
	held.resize(MAX)
	born_tick.resize(MAX)
	strike_tick.resize(MAX)
	daze_tick.resize(MAX)
	recover_tick.resize(MAX)
	move_pat.resize(MAX)
	mp_t.resize(MAX)
	mp_s.resize(MAX)
	mp_v.resize(MAX)
	grid_head.resize(GRID_W * GRID_H)
	grid_next.resize(MAX)


func clear() -> void:
	count = 0
	slot_by_id.clear()


func add(def: Dictionary, type_index: int, p: Vector2, shot_phase: float) -> int:
	if count >= MAX:
		return -1
	var e := count
	count += 1
	id[e] = next_id
	slot_by_id[next_id] = e
	next_id += 1
	type[e] = type_index
	match str(def.get("behaviour", "chase")):
		"ranged":
			behaviour[e] = B_RANGED
		"flank":
			behaviour[e] = B_FLANK
		_:
			behaviour[e] = B_CHASE
	pos[e] = p
	hp[e] = float(def.get("hp", 10.0))
	max_hp[e] = hp[e]
	radius[e] = minf(float(def.get("radius", 10.0)), MAX_RADIUS)
	# No hurtbox in the data: the body circle is the hurtbox.
	var raw_hb = def.get("hurtbox", null)
	set_hurtbox(e, raw_hb if raw_hb is Dictionary else {})
	speed[e] = float(def.get("speed", 40.0))
	var attacks = def.get("attacks", [])
	# v0.11: a colleague's told move (a `windup`) comes within one interval of `delay` (0-1 times
	# the interval, not 0.5-1.5), so a room starts acting soon after you walk in.
	var boss: bool = def.get("boss", false)
	for a in ATTACKS:
		var at: Dictionary = attacks[a] if attacks is Array and a < attacks.size() and attacks[a] is Dictionary else {}
		var phase := shot_phase + (0.0 if not boss and at.has("windup") else 0.5)
		shot_cd[a * MAX + e] = float(at.get("interval", 2.0)) * phase + float(at.get("delay", 0.0))
	stun[e] = 0.0
	alive[e] = 1
	rank[e] = 0
	summoned[e] = 0
	hurt_tick[e] = -1
	taken_mult[e] = 1.0
	for k in status_count:
		status[k * MAX + e] = 0.0
		stacks[k * MAX + e] = 0
		immune[k * MAX + e] = 0.0
	smask[e] = 0
	imask[e] = 0
	tell_mult[e] = 1.0
	rate_mult[e] = 1.0
	aim_add[e] = 0.0
	no_lead[e] = 0
	quiet[e] = 0
	lure_hits[e] = 0
	st_tick[e] = 0
	marked[e] = 0
	near_done[e] = 0
	mv_state[e] = MV_NONE
	mv_t[e] = 0.0
	mv_len[e] = 0.0
	mv_dir[e] = Vector2.ZERO
	mv_attack[e] = 0
	mv_left[e] = 0
	face[e] = Vector2.DOWN
	var sh = def.get("shield", null)
	if sh is Dictionary:
		shield_cos[e] = cos(deg_to_rad(clampf(float(sh.get("arc", 120.0)), 10.0, 300.0) * 0.5))
		shield_turn[e] = deg_to_rad(maxf(float(sh.get("turn", 90.0)), 1.0))
	else:
		shield_cos[e] = 2.0
		shield_turn[e] = 0.0
	haste[e] = 0.0
	pat_phase[e] = 0
	# A pattern's first move comes after its first gap (the `delay` of the pattern, else 1 s).
	var pat = def.get("pattern", null)
	pat_cd[e] = float(pat.get("delay", 1.0)) * (0.6 + 0.8 * shot_phase) if pat is Dictionary else 0.0
	combo[e] = 0
	mv_feint[e] = 0
	last_move[e] = 0
	held[e] = 0.0
	born_tick[e] = now_tick
	strike_tick[e] = -100000
	daze_tick[e] = -100000
	recover_tick[e] = -100000
	var mv = def.get("move", null)
	move_pat[e] = maxi(MOVE_PATTERNS.find(str(mv.get("pattern", "")) if mv is Dictionary else ""), 0)
	mp_t[e] = 0.0
	mp_s[e] = 0
	mp_v[e] = p
	return e


## The attack an enemy type uses (the first of its `attacks`), or an empty Dictionary for none.
static func first_attack(def: Dictionary) -> Dictionary:
	var attacks = def.get("attacks", [])
	if attacks is Array and not attacks.is_empty() and attacks[0] is Dictionary:
		return attacks[0]
	return {}


func alive_count() -> int:
	var n := 0
	for e in count:
		n += alive[e]
	return n


## The slot of a live enemy by id, or -1.
func slot_of(enemy_id: int) -> int:
	var e: int = slot_by_id.get(enemy_id, -1)
	return e if e >= 0 and alive[e] != 0 else -1


## Removes defeated enemies, keeping order. Status columns move with their enemy.
func compact() -> void:
	var w := 0
	for r in count:
		if alive[r] == 0:
			continue
		if w != r:
			id[w] = id[r]
			type[w] = type[r]
			behaviour[w] = behaviour[r]
			pos[w] = pos[r]
			hp[w] = hp[r]
			max_hp[w] = max_hp[r]
			radius[w] = radius[r]
			hurt_r[w] = hurt_r[r]
			hurt_up[w] = hurt_up[r]
			hurt_down[w] = hurt_down[r]
			hurt_w[w] = hurt_w[r]
			speed[w] = speed[r]
			for a in ATTACKS:
				shot_cd[a * MAX + w] = shot_cd[a * MAX + r]
			stun[w] = stun[r]
			alive[w] = 1
			rank[w] = rank[r]
			summoned[w] = summoned[r]
			hurt_tick[w] = hurt_tick[r]
			taken_mult[w] = taken_mult[r]
			for k in status_count:
				status[k * MAX + w] = status[k * MAX + r]
				stacks[k * MAX + w] = stacks[k * MAX + r]
				immune[k * MAX + w] = immune[k * MAX + r]
			smask[w] = smask[r]
			imask[w] = imask[r]
			tell_mult[w] = tell_mult[r]
			rate_mult[w] = rate_mult[r]
			aim_add[w] = aim_add[r]
			no_lead[w] = no_lead[r]
			quiet[w] = quiet[r]
			lure_hits[w] = lure_hits[r]
			st_tick[w] = st_tick[r]
			marked[w] = marked[r]
			near_done[w] = near_done[r]
			mv_state[w] = mv_state[r]
			mv_t[w] = mv_t[r]
			mv_len[w] = mv_len[r]
			mv_dir[w] = mv_dir[r]
			mv_attack[w] = mv_attack[r]
			mv_left[w] = mv_left[r]
			face[w] = face[r]
			shield_cos[w] = shield_cos[r]
			shield_turn[w] = shield_turn[r]
			haste[w] = haste[r]
			pat_phase[w] = pat_phase[r]
			pat_cd[w] = pat_cd[r]
			combo[w] = combo[r]
			mv_feint[w] = mv_feint[r]
			last_move[w] = last_move[r]
			held[w] = held[r]
			born_tick[w] = born_tick[r]
			strike_tick[w] = strike_tick[r]
			daze_tick[w] = daze_tick[r]
			recover_tick[w] = recover_tick[r]
			move_pat[w] = move_pat[r]
			mp_t[w] = mp_t[r]
			mp_s[w] = mp_s[r]
			mp_v[w] = mp_v[r]
		w += 1
	count = w
	slot_by_id.clear()
	for e in count:
		slot_by_id[id[e]] = e


## The hurtbox of slot e from data {radius, up, down} or, lore round 3, {radius, wide} (a boss
## phase may bring its own: CoreSim._pattern_phase).
func set_hurtbox(e: int, hb: Dictionary) -> void:
	hurt_r[e] = clampf(float(hb.get("radius", radius[e])), radius[e], MAX_HURT_RADIUS)
	hurt_up[e] = clampf(float(hb.get("up", 0.0)), 0.0, MAX_HURT_REACH)
	hurt_down[e] = clampf(float(hb.get("down", 0.0)), 0.0, MAX_HURT_REACH)
	hurt_w[e] = 0.0
	if hb.has("wide"):
		hurt_w[e] = clampf(float(hb["wide"]), 0.0, MAX_WIDE)
		hurt_r[e] = clampf(float(hb.get("radius", radius[e])), radius[e], MAX_WIDE)
		hurt_up[e] = clampf(float(hb.get("up", 0.0)), 0.0, MAX_WIDE)
		hurt_down[e] = 0.0


func build_grid() -> void:
	grid_head.fill(-1)
	reach_x = MAX_RADIUS
	reach_y = MAX_RADIUS
	for e in count:
		if alive[e] == 0:
			continue
		var half := (hurt_up[e] + hurt_down[e]) * 0.5
		reach_x = maxf(reach_x, hurt_r[e] + hurt_w[e])
		reach_y = maxf(reach_y, hurt_r[e] + half)
		var c := _cell(pos[e] + Vector2(0, (hurt_down[e] - hurt_up[e]) * 0.5))
		grid_next[e] = grid_head[c]
		grid_head[c] = e


func _cell(p: Vector2) -> int:
	var cx := clampi(int(p.x) / CELL, 0, GRID_W - 1)
	var cy := clampi(int(p.y) / CELL, 0, GRID_H - 1)
	return cy * GRID_W + cx


## Appends to `out` the slots of live enemies whose hurtbox may touch the box [lo, hi].
func query_box(lo: Vector2, hi: Vector2, out: PackedInt32Array) -> void:
	out.clear()
	if count == 0:
		return
	var x0 := clampi(int(lo.x - reach_x) / CELL, 0, GRID_W - 1)
	var x1 := clampi(int(hi.x + reach_x) / CELL, 0, GRID_W - 1)
	var y0 := clampi(int(lo.y - reach_y) / CELL, 0, GRID_H - 1)
	var y1 := clampi(int(hi.y + reach_y) / CELL, 0, GRID_H - 1)
	for cy in range(y0, y1 + 1):
		for cx in range(x0, x1 + 1):
			var e := grid_head[cy * GRID_W + cx]
			while e >= 0:
				if alive[e] != 0:
					out.append(e)
				e = grid_next[e]


## The nearest live enemy within `max_dist` of `p` (skipping ids `skip_id`, `skip_id2`), or -1.
func nearest(p: Vector2, max_dist: float, skip_id: int = -1, skip_id2: int = -1) -> int:
	var best := -1
	var best_d := max_dist * max_dist
	for e in count:
		if alive[e] == 0 or id[e] == skip_id or id[e] == skip_id2:
			continue
		var d := pos[e].distance_squared_to(p)
		if d < best_d:
			best_d = d
			best = e
	return best


## v0.11: true when enemy e carries a shield (its type's `shield`), raised or not.
func has_shield(e: int) -> bool:
	return shield_cos[e] < 1.5


func has_status(e: int, k: int) -> bool:
	return status[k * MAX + e] > 0.0


func digest(ctx: HashingContext) -> void:
	var buf := StreamPeerBuffer.new()
	buf.put_32(count)
	for e in count:
		buf.put_32(id[e])
		buf.put_float(pos[e].x)
		buf.put_float(pos[e].y)
		buf.put_float(hp[e])
	ctx.update(buf.data_array)
