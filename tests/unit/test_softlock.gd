extends TestCase
## Softlocks of the 10 000-case fuzz of 4 Dec 2026 (pinned at 439ce05): 8 cases ended with
## "1 enemies alive, none hurt for 30 s". Two causes:
## - RoomLayout pushed a body whose centre landed inside a desk standing against a wall (knockback
##   or crowd separation) out through the nearest side, which could be the wall side. The enemy
##   then sat inside the wall behind the desk, every tick clamped back into the desk and pushed
##   into the wall again, where no shot can reach it (cases 2123, 4869, 6827, 9533).
## - The player and the last enemy on either side of a wall desk, both walking straight into it
##   (before #15 nobody walked around furniture; cases 2251, 4757, 6269, 6574).
## These tests pin the fix of the first cause, the invariant that catches it, and replay all 8
## cases through the fuzzer, both in today's rooms (with templates) and in the rooms of the night
## run (no templates: the layout stream then draws the desks along the walls of 439ce05).

const FUZZ_CASES := [2123, 2251, 4757, 4869, 6269, 6574, 6827, 9533]
## The seeds the night run printed for those cases (case_for must still give them).
const FUZZ_SEEDS := ["ZKKHQ5GY", "2J4K2NV9", "PNKY6EUG", "MFP76KRN", "U7V9AGCU", "UZHEMMVE", "83QUQTKN", "7WVXQWM8"]
## Bodies of the pinned enemies (8, 9), of today's Theme B (13-16), the largest the Core allows
## (EnemyPool.MAX_RADIUS, above the navigation clearance) and the player (6).
const RADII := [6.0, 8.0, 9.0, 13.0, 16.0, EnemyPool.MAX_RADIUS]


func _room(rects: Array) -> RoomLayout:
	var room := RoomLayout.new()
	room.doors = RoomLayout.generate(RandomNumberGenerator.new(), 0, 0, []).doors
	for a in rects:
		room._add_obstacle(Rect2i(a[0], a[1], a[2], a[3]), true)
	room._build_grids()
	return room


## Where a body of radius r may stand: inside the walls and clear of every obstacle.
func _fits(room: RoomLayout, c: Vector2, r: float) -> bool:
	if not Rect2(RoomLayout.INNER).grow(-r + 0.01).has_point(c):
		return false
	for o in room.obstacles:
		var box := Rect2(o)
		var q := Vector2(clampf(c.x, box.position.x, box.end.x), clampf(c.y, box.position.y, box.end.y))
		if q.distance_to(c) < r - 0.01:
			return false
	return true


func test_body_pushed_into_a_wall_desk_stays_in_the_room() -> void:
	# The desks of the failing rooms: against the top wall (2123, 4869) and the bottom wall (6827,
	# 9533), plus one 12 units from the side wall (a gap narrower than any enemy).
	var room := _room([[320, 68, 72, 24], [600, 492, 72, 24], [36, 68, 48, 24], [736, 68, 72, 24]])
	for o in room.obstacles:
		for r in RADII:
			for fy in [0.05, 0.3, 0.5, 0.7, 0.95]:
				for fx in [0.05, 0.25, 0.5, 0.75, 0.95]:
					var c := Vector2(o.position.x + o.size.x * fx, o.position.y + o.size.y * fy)
					var got := room.resolve_circle(c, r, false)
					if not check(_fits(room, got, r) and room.is_open(got), "a body of radius %.0f at %s inside desk %s ends at %s, not in the room" % [r, c, o, got]):
						return
	# The exact state of case 2123: knocked up from just below the desk.
	var hit := room.resolve_circle(Vector2(372.5, 100.0) + Vector2.UP * 30.0, 8.0, false)
	check(hit.y > 92.0 and _fits(room, hit, 8.0), "knockback into the desk leaves below it, got %s" % hit)
	# A 33-unit gap between a wall desk and furniture below it: too narrow for the largest body
	# (36), wide enough that the navigation grid calls the cell in it open.
	var gap := _room([[320, 68, 72, 24], [320, 125, 72, 24]])
	var big := gap.resolve_circle(Vector2(348, 108), EnemyPool.MAX_RADIUS, false)
	check(_fits(gap, big, EnemyPool.MAX_RADIUS), "the largest body in a 33-unit gap moves to where it fits, got %s" % big)


func test_resolve_circle_always_gives_a_spot_the_body_fits() -> void:
	# Generated rooms as the game builds them (templates plus wall desks), any point, any body.
	var templates := ThemePack.open("b_helpdesk").room_templates
	for k in 40:
		var rng := RandomNumberGenerator.new()
		rng.seed = RngStreams.stream_seed("SOFT%04d" % k, "layout")
		var room := RoomLayout.generate(rng, k, 4, [1], templates if k % 4 != 0 else [])
		var pts := RandomNumberGenerator.new()
		pts.seed = k
		for n in 400:
			var c := Vector2(pts.randf_range(0.0, 960.0), pts.randf_range(0.0, 540.0))
			var r: float = RADII[n % RADII.size()]
			var got := room.resolve_circle(c, r, false)
			if not check(_fits(room, got, r), "room %d: radius %.0f from %s ends at %s, overlapping a wall or obstacle" % [k, r, c, got]):
				return
			check(room.resolve_circle(got, r, false).distance_to(got) < 0.001, "room %d: a spot that fits stays put (%s)" % [k, got])


func test_walking_into_a_desk_corner_slides_without_a_jump() -> void:
	# Desks the generator really places: 8 units from a side wall (x 32, x 880) and 24 from it
	# (x 48), and two desks 24 units apart. A body walking along the wall or into the notch settles next to
	# where it was (a few units), never jumps to a navigation cell.
	var room := _room([[32, 68, 48, 24], [200, 68, 48, 24], [272, 68, 48, 24], [48, 492, 48, 24], [880, 492, 48, 24]])
	var walks := [
		# Along the left wall up into the corner of the desk 8 units from it (the player).
		[Vector2(30, 120), Vector2.UP, 6.0],
		# Along the left wall down into the corner of the desk 24 units from it (enemies).
		[Vector2(37, 470), Vector2.DOWN, 13.0], [Vector2(40, 470), Vector2.DOWN, 16.0],
		[Vector2(42, 470), Vector2.DOWN, EnemyPool.MAX_RADIUS],
		# Along the right wall down into the corner of the desk 8 units from it.
		[Vector2(930, 470), Vector2.DOWN, 6.0],
		# Into the 24-unit notch between two desks, straight and at an angle.
		[Vector2(260, 130), Vector2.UP, 13.0], [Vector2(260, 130), Vector2.UP, 16.0],
		[Vector2(254, 120), Vector2(0.5, -1).normalized(), 9.0],
	]
	for w in walks:
		var r: float = w[2]
		var p := room.resolve_circle(w[0], r, false)
		for step in 40:
			var want: Vector2 = p + w[1] * 2.0
			var got := room.resolve_circle(want, r, false)
			if not check(_fits(room, got, r), "radius %.0f walking %s: %s does not fit" % [r, w[1], got]):
				return
			if not check(got.distance_to(want) <= 4.0, "radius %.0f walking %s: from %s to %s, a jump of %.1f" % [r, w[1], p, got, got.distance_to(want)]):
				return
			p = got
		check(room.resolve_circle(p, r, false).distance_to(p) < 0.001, "radius %.0f: the resting spot %s stays put" % [r, p])


func test_small_steps_never_jump() -> void:
	# From spots that fit, a step of up to 4 units (more than a tick of walking) in any direction
	# ends within twice the step of where it aimed, in rooms as the game builds them.
	var templates := ThemePack.open("b_helpdesk").room_templates
	for k in 30:
		var rng := RandomNumberGenerator.new()
		rng.seed = RngStreams.stream_seed("STEP%04d" % k, "layout")
		var room := RoomLayout.generate(rng, k, 4, [1], templates if k % 3 != 0 else [])
		var pts := RandomNumberGenerator.new()
		pts.seed = 1000 + k
		for n in 400:
			var r: float = RADII[n % RADII.size()]
			var p := room.resolve_circle(Vector2(pts.randf_range(0.0, 960.0), pts.randf_range(0.0, 540.0)), r, false)
			var stepv := Vector2.RIGHT.rotated(pts.randf_range(0.0, TAU)) * pts.randf_range(0.5, 4.0)
			var got := room.resolve_circle(p + stepv, r, false)
			if not check(_fits(room, got, r) and got.distance_to(p + stepv) <= 2.0 * stepv.length() + 0.05,
					"room %d radius %.0f: step %s from %s ends at %s" % [k, r, stepv, p, got]):
				return


func test_knockback_never_pins_an_enemy_in_the_wall() -> void:
	# A tough enemy right below a desk against the top wall, shot from below with strong knockback:
	# before the fix the first hit pushed it into the wall, out of reach for good.
	var kb := Fixtures.item("kb", [Fixtures.mod("knockback", "onHit", {"force": 30.0})])
	var sim := Fixtures.sim([kb])
	sim.room = _room([[320, 68, 72, 24]])
	sim.player_pos = Vector2(356, 220)
	var e := Fixtures.add_enemy(sim, Vector2(356, 102), 0)
	for t in 600:
		sim.step(Vector2.ZERO, 6)
		if not check(sim.room.is_open(sim.enemies.pos[e]), "tick %d: enemy pushed into the wall at %s" % [t, sim.enemies.pos[e]]):
			return
		var err := sim.check_invariants()
		if not check(err.is_empty(), "tick %d: %s" % [t, err]):
			return
	check(sim.tick - sim.last_damage_tick < 60, "the enemy is still being hit after 10 s (last hit %d ticks ago)" % (sim.tick - sim.last_damage_tick))


func test_invariant_catches_an_enemy_inside_a_wall() -> void:
	var sim := Fixtures.sim([])
	sim.room = _room([[320, 68, 72, 24]])
	var e := Fixtures.add_enemy(sim, Vector2(356, 200), 0)
	eq(sim.check_invariants(), "", "an enemy in the open is fine")
	sim.enemies.pos[e] = Vector2(356, 60)
	check(sim.check_invariants().contains("inside a wall"), "an enemy inside the wall is reported")
	sim.enemies.pos[e] = Vector2(356, 80)
	check(sim.check_invariants().contains("inside a wall"), "an enemy inside a desk is reported")


func test_fuzz_10k_softlock_cases_are_clear() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for with_templates in [true, false]:
		var fz := SynergyFuzzer.new(pack.items, pack.enemy_defs(), pack.room_templates if with_templates else [], pack.band_templates if with_templates else [])
		# These cases are about softlocks, not frame time (CI's fuzz slice checks the budget).
		fz.frame_budget_ms = 1000.0
		for k in FUZZ_CASES.size():
			var r: int = FUZZ_CASES[k]
			eq(fz.case_for(r)["seed"], FUZZ_SEEDS[k], "case %d still has the night run's seed" % r)
			var res := fz.run_case(r)
			check(res["ok"], "case %d seed %s (%s): %s" % [r, res["seed"], "templates" if with_templates else "night-run rooms", res["error"]])
