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


func decide(sim: CoreSim) -> void:
	move = Vector2.ZERO
	aim = -1
	var pp := sim.player_pos
	if sim.doors_open:
		var best := 0
		var best_d := INF
		for d in sim.room.doors.size():
			var dist := sim.room.door_approach(d).distance_to(pp)
			if dist < best_d:
				best_d = dist
				best = d
		var approach := sim.room.door_approach(best)
		var door := Vector2(sim.room.doors[best].get_center())
		# Near the line from the approach point to the door: walk out; otherwise go to the line.
		var line_off := Geometry2D.get_closest_point_to_segment(pp, approach, door).distance_to(pp)
		move = (door - pp).normalized() if line_off < 6.0 else sim.room.steer(pp, approach, CoreSim.PLAYER_BODY)
		return
	var t := sim.enemies.nearest(pp, 2000.0)
	if t < 0:
		return
	var ep: Vector2 = sim.enemies.pos[t]
	var to_e := ep - pp
	aim = posmod(roundi(to_e.angle() / (PI / 4.0)), 8)
	var stuck := (sim.tick - sim.last_damage_tick) > int(STUCK_SECONDS * CoreSim.TICKS_PER_SECOND)
	var want := clampf(sim.stats.get_stat("range") * 0.6, 60.0, 190.0)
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
	# Sidestep the closest incoming enemy shot.
	var shots := sim.eshots
	for i in shots.count:
		var d: Vector2 = shots.pos[i] - pp
		if d.length_squared() < 30.0 * 30.0 and shots.vel[i].dot(d) < 0.0:
			move += shots.vel[i].normalized().orthogonal()
			break
	move = move.limit_length(1.0)
