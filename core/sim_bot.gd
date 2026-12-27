class_name SimBot
extends RefCounted
## A simple auto-player for the synergy fuzzer, the smoke test and screenshots. It reads only the
## simulation state (no RNG), so a seed and an item list give one replayable run.
## Strategy: pick the nearest enemy, line up with it on one of the 8 firing axes at a comfortable
## distance, keep shooting along that axis, sidestep enemy shots that come close. When no enemy
## was hurt for a few seconds it walks straight at the target (the run must not stall). When the
## room is clear it walks to the point in front of the nearest open door, then straight out
## (so it never wedges between an obstacle and the wall). It walks around furniture with the
## room's steering (RoomLayout.steer), as the enemies do.

const STUCK_SECONDS := 4.0

var move := Vector2.ZERO
var aim := -1
## v0.4 (balance probe, docs/reference/tuning.md): when true the bot also opens every chest in a
## cleared room with the action button, so its build gets the passive items a human collects.
## Off by default: the fuzzer, the tests and the seed goldens play the v0.3 bot.
var open_chests := false
var use := false
## v0.5 (docs/reference/tuning.md): a rough model of a human's aim for the pace probe. The bot
## lines up on a firing axis perfectly and never stops shooting; a person misses and stops to
## dodge. When true, in every quarter second (a fixed hash of the tick, no RNG stream: the run
## stays replayable) the bot aims one 45-degree step off 25 % of the time and holds its fire
## another 15 %. Off by default: the fuzzer, the tests and the seed goldens play the plain bot.
var human := false
## v0.14 the power button (the Super Senior): pressed when the meter is full and at least two
## colleagues are in the room (a press is a rising edge: every other tick).
var power := false
## v0.16 (docs/plans/v0.16.md §6, §7 v0.16b): with a swing the bot closes in to within the swing's
## reach instead of keeping its shooting distance, so a melee build is played as one (the forced-build
## probe, tools/melee_probe.gd). Off by default: the fuzzer, the tests and the goldens play as before.
var melee := false
## v0.16d (docs/reference/tuning.md, the 90-minute run of #120): after this many seconds of one
## fight the bot walks at the nearest spawner (De Zwam calls a colleague every few seconds, and
## the nearest-first bot could trade with its calls for an hour on floor 12 while a person walks
## to it). 0 is off, the default: the fuzzer, the tests and the goldens play as before.
var spawner_after := 0.0
var _fight_ticks := 0


func decide(sim: CoreSim) -> void:
	move = Vector2.ZERO
	aim = -1
	use = false
	power = sim.senior_ready() and sim.enemies.alive_count() >= 2 and sim.tick % 2 == 0
	var pp := sim.player_pos
	_fight_ticks = 0 if sim.doors_open else _fight_ticks + 1
	# Lore phase 4: Rack 0 is down: walk to the power switch and hold use there.
	if sim.finale_on:
		if pp.distance_to(sim.finale_pos) <= 30.0:
			use = true
		else:
			move = sim.room.steer(pp, sim.finale_pos, CoreSim.PLAYER_BODY)
		return
	if sim.doors_open and sim.floor_mode and open_chests:
		for p in sim.pickups:
			if p.kind == "chest" and not p.opened:
				if p.pos.distance_to(pp) <= CoreSim.USE_REACH - 6.0:
					# A press is a rising edge: every other tick.
					use = sim.tick % 2 == 0
				else:
					move = sim.room.steer(pp, p.pos, CoreSim.PLAYER_BODY)
				return
	if sim.doors_open and sim.floor_mode:
		# Floors (v0.2): take the first weapon on offer, then the way up; else walk on to the
		# nearest room not visited yet (the boss room last). v0.15b: a legendary item stands on a
		# pedestal of its own, so the bot takes it too, after the weapon.
		var shut: bool = sim.rules.has("borrow_once") and sim._borrowed_room == sim.room_index
		for p in sim.pickups:
			# A pedestal the one-item rule keeps shut is not walked to (it would never go away).
			if (p.kind == "pedestal" and not (shut and p.group < CoreSim.LEGENDARY_GROUP)) or p.kind == "exit":
				move = sim.room.steer(pp, p.pos, CoreSim.PLAYER_BODY)
				return
	if sim.doors_open:
		var best := -1
		var best_d := INF
		var wanted := _wanted_doors(sim)
		for d in sim.room.doors.size():
			if not sim.room.has_door(d) or (not wanted.is_empty() and not d in wanted):
				continue
			var dist := sim.room.door_approach(d).distance_to(pp)
			if dist < best_d:
				best_d = dist
				best = d
		if best < 0:
			return
		var approach := sim.room.door_approach(best)
		var door := Vector2(sim.room.doors[best].get_center())
		# Near the line from the approach point to the door: walk out; otherwise go to the line.
		var line_off := Geometry2D.get_closest_point_to_segment(pp, approach, door).distance_to(pp)
		move = (door - pp).normalized() if line_off < 6.0 else sim.room.steer(pp, approach, CoreSim.PLAYER_BODY)
		return
	var t := sim.enemies.nearest(pp, 2000.0)
	if t < 0:
		return
	# v0.11: a raised shield facing the bot is not worth the shots; the nearest colleague without
	# one, else it keeps circling the shield bearer until its shield is past or down.
	var circle := false
	if _guarded(sim, t, pp):
		var best_d := INF
		var alt := -1
		for e in sim.enemies.count:
			if sim.enemies.alive[e] == 0 or _guarded(sim, e, pp):
				continue
			var d := sim.enemies.pos[e].distance_squared_to(pp)
			if d < best_d:
				best_d = d
				alt = e
		if alt >= 0:
			t = alt
		else:
			circle = true
	var hunt := -1
	if spawner_after > 0.0 and _fight_ticks > int(spawner_after * CoreSim.TICKS_PER_SECOND):
		hunt = _nearest_spawner(sim, pp)
		if hunt >= 0:
			t = hunt
			circle = false
	var ep: Vector2 = sim.enemies.pos[t]
	var to_e := ep - pp
	aim = posmod(roundi(to_e.angle() / (PI / 4.0)), 8)
	var true_aim := aim
	var stuck := hunt >= 0 or (sim.tick - sim.last_damage_tick) > int(STUCK_SECONDS * CoreSim.TICKS_PER_SECOND)
	var want := clampf(sim.stats.get_stat("range") * 0.6, 60.0, 190.0)
	if melee and not sim.cur_swing().is_empty():
		want = maxf(float(sim.cur_swing().get("reach", 60.0)) * 0.7, 18.0)
	if stuck:
		move = sim.room.steer(pp, ep, CoreSim.PLAYER_BODY)
	else:
		# The point on the chosen axis through the enemy, at the wanted distance (around the
		# furniture when it is in the way).
		var axis := CoreSim.DIRS8[aim]
		var spot := ep - axis * want
		if sim.room.line_clear(pp, spot, CoreSim.PLAYER_BODY):
			move = (spot - pp).limit_length(24.0) / 24.0
		elif sim.room._nav_blocked(sim.room._nav_cell(spot)):
			# The spot is inside furniture: walk around towards the enemy instead.
			move = sim.room.steer(pp, ep, CoreSim.PLAYER_BODY)
		else:
			move = sim.room.steer(pp, spot, CoreSim.PLAYER_BODY)
	if circle:
		move = (move * 0.3 + to_e.normalized().orthogonal()).limit_length(1.0)
	# Sidestep the closest incoming enemy shot.
	var shots := sim.eshots
	for i in shots.count:
		var d: Vector2 = shots.pos[i] - pp
		if d.length_squared() < 30.0 * 30.0 and shots.vel[i].dot(d) < 0.0:
			move += shots.vel[i].normalized().orthogonal()
			break
	move = move.limit_length(1.0)
	if human:
		var h := ((sim.tick / 15) * 2654435761) % 100
		if h < 25:
			aim = posmod(true_aim + (1 if h % 2 == 0 else -1), 8)
		elif h < 40:
			aim = -1


## The nearest living spawner (enemies.json `spawner`), or -1.
static func _nearest_spawner(sim: CoreSim, from: Vector2) -> int:
	var best := -1
	var best_d := INF
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0 or not sim.enemy_defs[sim.enemies.type[e]].get("spawner", false):
			continue
		var d := sim.enemies.pos[e].distance_squared_to(from)
		if d < best_d:
			best_d = d
			best = e
	return best


## Floors: the door on the shortest way to the nearest unvisited room (the boss room only when
## nothing else is left; then back to the boss room, where the way up is). Empty outside a floor:
## any door.
static func _wanted_doors(sim: CoreSim) -> Array:
	if not sim.floor_mode:
		return []
	var f := sim.floor
	for pass_ in 3:
		# Breadth first from the current room; remember the first door taken.
		var first := {sim.room_id: -1}
		var queue: Array = [sim.room_id]
		while not queue.is_empty():
			var id: int = queue.pop_front()
			var r := f.room(id)
			var hit := (not r.visited and (pass_ == 1 or r.kind != "boss")) if pass_ < 2 else r.kind == "boss"
			if id != sim.room_id and hit:
				return [first[id]]
			for d in 4:
				var n := f.neighbour(id, d)
				if n >= 0 and not first.has(n):
					first[n] = d if id == sim.room_id else first[id]
					queue.append(n)
	return []


## v0.11: true when enemy e holds a shield up towards `from`.
static func _guarded(sim: CoreSim, e: int, from: Vector2) -> bool:
	if not sim.shield_up(e):
		return false
	var d: Vector2 = from - sim.enemies.pos[e]
	return d.length_squared() > 0.01 and sim.enemies.face[e].dot(d.normalized()) >= sim.enemies.shield_cos[e]
