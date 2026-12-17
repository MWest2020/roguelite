extends TestCase
## v0.14 smarter colleagues (Mark, 17 Dec 2026: "Game is still too easy ... Don't solve it with
## more enemies - make enemies smarter (flanking, leading shots, dodging, cover use, coordinated
## attacks)"): CoreSim's AI section and the `ai` blocks of enemies.json.

const F := preload("res://tests/lib/fixtures.gd")

const SHOT := {"kind": "shot", "shape": "card", "speed": 120.0, "count": 1, "interval": 9.0, "delay": 9.0}
const TOLD := {"kind": "shot", "shape": "card", "speed": 120.0, "count": 1, "interval": 3.0, "delay": 0.0, "windup": 0.5}


func _def(ai: Dictionary, behaviour := "chase", attacks: Array = [], speed := 0.0) -> Dictionary:
	return {"id": "t_ai", "behaviour": behaviour, "hp": 100000.0, "speed": speed, "radius": 12.0, "contactDamage": 0.0,
		"keepDistance": 150.0, "hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}, "attacks": attacks, "ai": ai}


func _sim(defs: Array, seed := "V14AISED", floor_index := 5) -> CoreSim:
	var s := CoreSim.new({"seed": seed, "items": [], "enemy_defs": defs, "wave_sizes": [0], "god_mode": true})
	s.floor_index = floor_index
	return s


## An empty room (no furniture), optionally with one shot-blocking box.
func _bare(s: CoreSim, box := Rect2i()) -> void:
	s.room.obstacles.clear()
	s.room.blocks_shots = PackedByteArray()
	s.room.breakable = PackedByteArray()
	if box.size != Vector2i.ZERO:
		s.room.obstacles.append(box)
		s.room.blocks_shots.append(1)
		s.room.breakable.append(0)
	s.room._build_grids()


# ---------------------------------------------------------------- leading shots
func test_lead_aims_at_the_intercept() -> void:
	var s := _sim([_def({"lead": 1.0})])
	_bare(s)
	var e := s._add_enemy(0, F.at(0, -200))
	s._ai_pvel = Vector2(170, 0)
	var at := {"kind": "shot", "speed": 300.0}
	var aim := s._lead_aim(e, {"lead": 1.0}, at, 0.0)
	var from: Vector2 = s.enemies.pos[e]
	var hit := from + aim
	# The shot needs as long to reach the point as the player needs to walk there.
	var t_shot := aim.length() / 300.0
	var t_walk := (hit - s.player_pos).length() / 170.0
	check(absf(t_shot - t_walk) < 0.02, "an intercept: shot %.3f s, player %.3f s" % [t_shot, t_walk])
	check(hit.x > s.player_pos.x + 80.0, "aims well ahead of a player walking right (%.0f)" % (hit.x - s.player_pos.x))
	var none := s._lead_aim(e, {}, at, 0.0)
	check(none.distance_to(s.player_pos - from) < 0.01, "without `lead` it aims at the player, as in v0.13")
	var still := _sim([_def({"lead": 1.0})])
	_bare(still)
	var e2 := still._add_enemy(0, F.at(0, -200))
	check(still._lead_aim(e2, {"lead": 1.0}, at, 0.0).distance_to(still.player_pos - still.enemies.pos[e2]) < 0.01,
		"a player standing still is aimed at")
	var ring := s._lead_aim(e, {"lead": 1.0}, {"kind": "shot", "speed": 120.0, "spread": 330.0}, 0.0)
	check(ring.distance_to(s.player_pos - from) < 0.01, "a ring is not led")


func test_lead_is_softer_on_the_first_floors_and_counts_the_windup() -> void:
	var at := {"kind": "shot", "speed": 120.0}
	var ahead := []
	for f in [0, 1, 5]:
		var s := _sim([_def({"lead": 1.0})], "V14AISED", f)
		_bare(s)
		var e := s._add_enemy(0, F.at(0, -200))
		s._ai_pvel = Vector2(170, 0)
		ahead.append((s.enemies.pos[e] + s._lead_aim(e, {"lead": 1.0}, at, 0.0)).x - s.player_pos.x)
	check(ahead[0] < ahead[1] and ahead[1] < ahead[2], "floor 1 < floor 2 < floor 6 (%s)" % str(ahead))
	var s := _sim([_def({"lead": 1.0})])
	_bare(s)
	var e := s._add_enemy(0, F.at(0, -200))
	at = {"kind": "shot", "speed": 300.0}
	s._ai_pvel = Vector2(100, 0)
	var now := (s.enemies.pos[e] + s._lead_aim(e, {"lead": 1.0}, at, 0.0)).x
	var later := (s.enemies.pos[e] + s._lead_aim(e, {"lead": 1.0}, at, 0.3)).x
	check(later > now + 20.0, "with 0.3 s of windup left it aims further ahead (%.0f -> %.0f)" % [now, later])


func test_the_player_drift_is_read_from_movement() -> void:
	var s := _sim([_def({})])
	_bare(s)
	s._add_enemy(0, F.at(300, 200))
	for t in 30:
		s.step(Vector2.RIGHT, -1)
	check(s.player_drift().x > 120.0 and absf(s.player_drift().y) < 5.0, "walking right reads as right (%s)" % str(s.player_drift()))
	for t in 30:
		s.step(Vector2.ZERO, -1)
	check(s.player_drift().length() < 5.0, "standing still reads as still")


func test_a_told_shot_is_fired_ahead_of_a_walking_player() -> void:
	var s := _sim([_def({"lead": 1.0}, "chase", [TOLD])])
	_bare(s)
	var e := s._add_enemy(0, F.at(0, -220))
	s.enemies.shot_cd[e] = 0.05
	var fired := false
	for t in 120:
		s.step(Vector2.RIGHT, -1)
		if s.eshots.count > 0:
			fired = true
			break
	check(fired, "it fired")
	if fired:
		var v: Vector2 = s.eshots.vel[0].normalized()
		var straight := (s.player_pos - s.enemies.pos[e]).normalized()
		check(v.x > straight.x + 0.05, "the shot goes ahead of the player, not at it (%s vs %s)" % [str(v), str(straight)])


# ---------------------------------------------------------------- dodging
func _dodge_run(seed: String, chance: float) -> Array:
	var s := _sim([_def({"dodge": chance}, "chase", [], 20.0)], seed)
	_bare(s)
	var e := s._add_enemy(0, F.at(160, 0))
	var start: Vector2 = s.enemies.pos[e]
	s.spawn_projectile(s.player_pos + Vector2(10, 0), Vector2.RIGHT, 1.0, 0, -1)
	var dodged := 0
	for t in 40:
		s.step(Vector2.ZERO, -1)
		dodged += s.ev_dodges.size()
	return [dodged, s.enemies.pos[e], start, s.enemies.hp[e], s.enemies.max_hp[e]]


func test_a_dodge_hops_aside_and_the_shot_misses() -> void:
	var r := _dodge_run("V14AISED", 1.0)
	eq(r[0], 1, "one sidestep")
	var moved: Vector2 = r[1] - r[2]
	check(absf(moved.y) > 30.0 and absf(moved.y) > 2.0 * absf(moved.x), "aside, across the shot's line (%s)" % str(moved))
	eq(r[3], r[4], "the shot missed")
	var none := _dodge_run("V14AISED", 0.0)
	eq(none[0], 0, "without `dodge` it never sidesteps")
	check(none[3] < none[4], "and the shot hits")


func test_dodges_are_deterministic_per_seed() -> void:
	for seed in ["DODGE001", "DODGE002", "DODGE003"]:
		var a := _dodge_run(seed, 0.5)
		var b := _dodge_run(seed, 0.5)
		eq(a[0], b[0], "%s: the same dodges" % seed)
		check((a[1] as Vector2).distance_to(b[1]) < 0.001, "%s: the same place" % seed)


# ---------------------------------------------------------------- cover
func test_cover_spot_is_behind_an_obstacle() -> void:
	var s := _sim([_def({"cover": true}, "ranged", [SHOT], 60.0)])
	var box := Rect2i(Vector2i(F.at(160, -40)), Vector2i(60, 80))
	_bare(s, box)
	var e := s._add_enemy(0, F.at(320, 80))
	var spot := s.cover_spot(e, 150.0)
	check(spot != Vector2.INF, "a spot is found")
	if spot == Vector2.INF:
		return
	check(spot.x > Rect2(box).end.x, "on the far side of the box from the player (%s)" % str(spot))
	check(s.room.is_open(spot), "on open floor")
	check(not s._fire_line(spot), "the box stands between it and the player")
	for t in 150:
		s.step(Vector2.ZERO, -1)
	check(s.enemies.pos[e].distance_to(spot) < 12.0, "it goes there and waits (%.0f away)" % s.enemies.pos[e].distance_to(spot))


func test_a_covering_colleague_steps_out_to_fire() -> void:
	var s := _sim([_def({"cover": true}, "ranged", [{"kind": "shot", "shape": "card", "speed": 120.0, "count": 1, "interval": 3.0, "delay": 2.5}], 60.0)])
	var box := Rect2i(Vector2i(F.at(160, -40)), Vector2i(60, 80))
	_bare(s, box)
	var e := s._add_enemy(0, F.at(320, 0))
	var fired_at := Vector2.INF
	for t in 600:
		s.step(Vector2.ZERO, -1)
		if s.eshots.count > 0:
			fired_at = s.enemies.pos[e]
			break
	check(fired_at != Vector2.INF, "it fired within ten seconds")
	if fired_at != Vector2.INF:
		check(s._fire_line(fired_at), "from a place with a line of fire, not into the box")


# ---------------------------------------------------------------- surround
func test_slots_spread_the_chasers_round_the_player() -> void:
	var defs := [_def({"surround": true}, "chase", [], 70.0)]
	var s := _sim(defs)
	_bare(s)
	for k in 4:
		s._add_enemy(0, F.at(260, -45 + 30 * k))
	s._assign_slots()
	eq(s._ai_slot.size(), 4, "four slots")
	var angles := []
	for id in s._ai_slot:
		angles.append((s._ai_slot[id] as Vector2).angle())
	angles.sort()
	for k in 3:
		check(absf(angles[k + 1] - angles[k] - PI / 2.0) < 0.01, "a quarter turn apart")
	for t in 300:
		s.step(Vector2.ZERO, -1)
	var spread := _spread(s)
	check(spread > 2.4, "they come at the player from different sides (%.2f rad apart)" % spread)
	Tuning.ai_surround = false
	var plain := _sim(defs)
	_bare(plain)
	for k in 4:
		plain._add_enemy(0, F.at(260, -45 + 30 * k))
	plain._assign_slots()
	eq(plain._ai_slot.size(), 0, "switched off in balance.cfg: no slots")
	Tuning.reset()


## The widest angle between two live enemies, seen from the player.
func _spread(s: CoreSim) -> float:
	var best := 0.0
	for a in s.enemies.count:
		for b in s.enemies.count:
			if a < b and s.enemies.alive[a] != 0 and s.enemies.alive[b] != 0:
				best = maxf(best, absf((s.enemies.pos[a] - s.player_pos).angle_to(s.enemies.pos[b] - s.player_pos)))
	return best


func test_one_chaser_has_no_slot() -> void:
	var s := _sim([_def({"surround": true}, "chase", [], 70.0)])
	_bare(s)
	s._add_enemy(0, F.at(260, 0))
	s._assign_slots()
	eq(s._ai_slot.size(), 0, "alone it walks straight in")


# ---------------------------------------------------------------- squads
func _windup_starts(s: CoreSim, a: int, b: int, ticks: int) -> Array:
	var ta := -1
	var tb := -1
	for t in ticks:
		s.step(Vector2.ZERO, -1)
		if ta < 0 and s.enemies.mv_state[a] == EnemyPool.MV_WINDUP:
			ta = s.tick
		if tb < 0 and s.enemies.mv_state[b] == EnemyPool.MV_WINDUP:
			tb = s.tick
	return [ta, tb]


func _squad_sim(other_side: bool) -> Array:
	var s := _sim([_def({"squad": true}, "chase", [TOLD])], "V14AISED", 2)
	_bare(s)
	var a := s._add_enemy(0, F.at(-200, 0))
	var b := s._add_enemy(0, F.at(200 if other_side else -200, 60 if other_side else -60))
	s.enemies.shot_cd[0 * EnemyPool.MAX + a] = 0.05
	s.enemies.shot_cd[0 * EnemyPool.MAX + b] = 1.0
	return _windup_starts(s, a, b, 90)


func test_coordinated_windups_line_up() -> void:
	var r := _squad_sim(true)
	check(r[0] > 0 and r[1] > 0, "both wound up")
	var gap: int = r[1] - r[0]
	check(gap >= 0 and gap <= int(CoreSim.SQUAD_STAGGER * 60.0) + 2, "the mate on the other side follows %d ticks later" % gap)
	var same := _squad_sim(false)
	check(same[1] - same[0] > 40, "a mate on the same side keeps its own time (%d ticks)" % (same[1] - same[0]))
	Tuning.ai_squad = false
	var off := _squad_sim(true)
	check(off[1] - off[0] > 40, "switched off: its own time (%d ticks)" % (off[1] - off[0]))
	Tuning.reset()


func test_no_squads_on_the_first_floor() -> void:
	var s := _sim([_def({"squad": true}, "chase", [TOLD])], "V14AISED", 0)
	_bare(s)
	var a := s._add_enemy(0, F.at(-200, 0))
	var b := s._add_enemy(0, F.at(200, 60))
	s.enemies.shot_cd[a] = 0.05
	s.enemies.shot_cd[b] = 1.0
	var r := _windup_starts(s, a, b, 90)
	check(r[1] - r[0] > 40, "floor 1 learns one colleague at a time (%d ticks)" % (r[1] - r[0]))


# ---------------------------------------------------------------- the theme's data
func test_theme_types_have_ai_blocks_and_no_extra_enemies() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var with_ai := 0
	for d in pack.enemy_defs():
		var ai: Dictionary = d.get("ai", {})
		if ai.is_empty():
			continue
		with_ai += 1
		check(float(ai.get("lead", 0.0)) >= 0.0 and float(ai.get("lead", 0.0)) <= 1.0, "%s: lead in 0..1" % d.get("id"))
		check(float(ai.get("dodge", 0.0)) >= 0.0 and float(ai.get("dodge", 0.0)) <= 0.6, "%s: dodge a chance" % d.get("id"))
		if ai.get("cover", false):
			eq(str(d.get("behaviour")), "ranged", "%s: cover is for ranged colleagues" % d.get("id"))
	check(with_ai >= 20, "most colleagues think (%d)" % with_ai)


# ---------------------------------------------------------------- weaving off the firing lines
func test_a_weaving_shooter_leaves_the_firing_line_and_stands_between_lines() -> void:
	var s := _sim([_def({"weave": true}, "ranged", [SHOT], 60.0)])
	_bare(s)
	var e := s._add_enemy(0, F.at(150, 0))
	for t in 90:
		s.step(Vector2.ZERO, -1)
	var a := (s.enemies.pos[e] - s.player_pos).angle()
	var off := absf(a - roundf(a / (PI / 4.0)) * (PI / 4.0))
	check(off >= CoreSim.WEAVE_BAND - 0.02, "off the firing line (%.2f rad from the nearest)" % off)
	var at: Vector2 = s.enemies.pos[e]
	for t in 30:
		s.step(Vector2.ZERO, -1)
	check(s.enemies.pos[e].distance_to(at) < 2.0, "then it stands its ground")


func test_a_weaving_walker_veers_off_the_line_being_shot_along() -> void:
	var s := _sim([_def({"weave": true}, "chase", [], 70.0)])
	_bare(s)
	var e := s._add_enemy(0, F.at(300, 0))
	for t in 40:
		s.step(Vector2.ZERO, 0)
	check(absf(s.enemies.pos[e].y - s.player_pos.y) > 15.0, "it leaves the line the player shoots along (%.0f off)" % absf(s.enemies.pos[e].y - s.player_pos.y))


func test_a_bracketed_shot_straddles_the_aim() -> void:
	for seed in ["V14AISED", "BRACKET1", "BRACKET2", "BRACKET3", "BRACKET4"]:
		var s := _sim([_def({"bracket": true})], seed, 3)
		_bare(s)
		var e := s._add_enemy(0, F.at(-260, 0))
		var shot := s._bracket(e, {"bracket": true}, {"kind": "shot", "count": 1, "speed": 120.0})
		eq(int(shot["count"]), 2, "two shots")
		s._enemy_fire(e, shot, s.player_pos - s.enemies.pos[e])
		eq(s.eshots.count, 2, "fired as two")
		var sides := 0
		for i in s.eshots.count:
			var v: Vector2 = s.eshots.vel[i].normalized()
			# Where it crosses the player's x: beside the player, one above and one below.
			var t := (s.player_pos.x - s.eshots.pos[i].x) / v.x
			var off: float = s.eshots.pos[i].y + v.y * t - s.player_pos.y
			check(absf(off) > 14.0 and absf(off) < 34.0, "%s: passes beside the player (%.0f units)" % [seed, off])
			sides += 1 if off > 0.0 else -1
		eq(sides, 0, "%s: one either side" % seed)
	var s2 := _sim([_def({"bracket": true})], "V14AISED", 3)
	_bare(s2)
	var e2 := s2._add_enemy(0, F.at(-200, 0))
	eq(int(s2._bracket(e2, {"bracket": true}, {"kind": "shot", "count": 3, "spread": 20.0})["count"]), 3, "a fan stays a fan")
	var early := _sim([_def({"bracket": true})], "V14AISED", 0)
	_bare(early)
	var e3 := early._add_enemy(0, F.at(-200, 0))
	eq(int(early._bracket(e3, {"bracket": true}, {"kind": "shot", "count": 1})["count"]), 1, "not on floor 1")


# ---------------------------------------------------------------- agy's review of v0.14
func test_a_stun_ends_a_sidestep_and_a_frozen_colleague_does_not_hop() -> void:
	var s := _sim([_def({"dodge": 1.0}, "chase", [], 20.0)])
	_bare(s)
	var e := s._add_enemy(0, F.at(160, 0))
	s.spawn_projectile(s.player_pos + Vector2(10, 0), Vector2.RIGHT, 1.0, 0, -1)
	var started := false
	for t in 40:
		s.step(Vector2.ZERO, -1)
		if not s.ev_dodges.is_empty():
			started = true
			break
	check(started, "it started a sidestep")
	s.enemies.stun[e] = 0.3
	s.step(Vector2.ZERO, -1)
	check(s.dodge_fill(e) < 0.0, "a stun ends it")
	var at: Vector2 = s.enemies.pos[e]
	for t in 50:
		s.step(Vector2.ZERO, -1)
	# After the stun it walks on (20 units/s for about half a second), it does not hop on.
	check(s.enemies.pos[e].distance_to(at) < 15.0, "and it does not hop on afterwards (%.0f)" % s.enemies.pos[e].distance_to(at))
	var f := _sim([_def({"dodge": 1.0}, "chase", [], 20.0)])
	_bare(f)
	var e2 := f._add_enemy(0, F.at(160, 0))
	var frozen := f.statuses.index_of("freeze")
	if frozen >= 0:
		f.apply_status(e2, frozen, 2.0, 0, false)
		f.spawn_projectile(f.player_pos + Vector2(10, 0), Vector2.RIGHT, 1.0, 0, -1)
		var hops := 0
		for t in 40:
			f.step(Vector2.ZERO, -1)
			hops += f.ev_dodges.size()
		eq(hops, 0, "a frozen colleague takes the hit")


func test_a_new_room_forgets_the_colleagues_plans() -> void:
	var s := _sim([_def({"dodge": 1.0, "surround": true}, "chase", [], 70.0)])
	_bare(s)
	s._add_enemy(0, F.at(200, -40))
	s._add_enemy(0, F.at(200, 40))
	s._ai_tick()
	s._ai_dodge[999] = [0.1, Vector2.RIGHT]
	s._ai_cover[999] = Vector2.ONE
	check(not s._ai_slot.is_empty(), "slots dealt")
	s.start_room(1)
	check(s._ai_slot.is_empty() and s._ai_dodge.is_empty() and s._ai_cover.is_empty(), "all cleared in the next room")
	eq(s.player_drift(), Vector2.ZERO, "the walk is read anew")


func test_lead_when_the_player_is_as_fast_as_the_shot() -> void:
	var s := _sim([_def({"lead": 1.0})])
	_bare(s)
	var e := s._add_enemy(0, F.at(300, 0))
	# The player walks straight at the shooter as fast as the shot: they meet half way.
	s._ai_pvel = Vector2(150, 0)
	var at := s.lead_point(s.enemies.pos[e], 150.0, 1.0)
	check(absf(at.x - (s.player_pos.x + 150.0)) < 1.0, "half way (%.0f from the player)" % (at.x - s.player_pos.x))


func test_colleagues_fall_back_from_a_transformed_player() -> void:
	Tuning.ai_fall_back = true
	var s := _sim([_def({"surround": true}, "chase", [], 70.0)])
	_bare(s)
	var e := s._add_enemy(0, F.at(120, 0))
	s.senior_tier = 1
	s.senior_left = 5.0
	s.senior_cfg = {"tiers": [{"time": 5.0}]}
	for t in 60:
		s.step(Vector2.ZERO, -1)
	check(s.enemies.pos[e].distance_to(s.player_pos) > 150.0, "it backs off (%.0f away)" % s.enemies.pos[e].distance_to(s.player_pos))
	var plain := _sim([_def({"surround": true}, "chase", [], 70.0)])
	_bare(plain)
	var e2 := plain._add_enemy(0, F.at(120, 0))
	for t in 60:
		plain.step(Vector2.ZERO, -1)
	check(plain.enemies.pos[e2].distance_to(plain.player_pos) < 60.0, "untransformed, it comes in")
	Tuning.reset()



func _transformed(s: CoreSim) -> void:
	s.senior_tier = 1
	s.senior_left = 5.0
	s.senior_cfg = {"tiers": [{"time": 5.0}]}


func test_falling_back_slides_along_a_wall_and_holds_its_distance() -> void:
	Tuning.ai_fall_back = true
	var s := _sim([_def({"surround": true}, "chase", [], 70.0)])
	_bare(s)
	var right := float(RoomLayout.INNER.end.x) - 12.0
	s.player_pos = Vector2(right - 100.0, s.player_pos.y)
	var e := s._add_enemy(0, Vector2(right, s.player_pos.y + 10.0))
	s.enemies.pos[e] = s.room.resolve_circle(s.enemies.pos[e], 12.0, false)
	check(s._can_step(e, s.enemies.pos[e], Vector2.UP, 20.0), "flush on the right wall it can still step along it")
	_transformed(s)
	var at: Vector2 = s.enemies.pos[e]
	for t in 40:
		s.step(Vector2.ZERO, -1)
	check(s.enemies.pos[e].distance_to(at) > 20.0, "it slides along the wall away from the player (%.0f)" % s.enemies.pos[e].distance_to(at))
	var far := _sim([_def({"surround": true}, "chase", [], 70.0)])
	_bare(far)
	var e2 := far._add_enemy(0, F.at(175, 0))
	_transformed(far)
	var p0: Vector2 = far.enemies.pos[e2]
	for t in 30:
		far.step(Vector2.ZERO, -1)
	check(far.enemies.pos[e2].distance_to(p0) < 1.0, "between FALL_BACK - HOLD and FALL_BACK it holds still")
	Tuning.ai_fall_back = false
	var off := _sim([_def({"surround": true}, "chase", [], 70.0)])
	_bare(off)
	var e3 := off._add_enemy(0, F.at(120, 0))
	_transformed(off)
	for t in 60:
		off.step(Vector2.ZERO, -1)
	check(off.enemies.pos[e3].distance_to(off.player_pos) < 60.0, "switched off: it comes in")
	Tuning.reset()


func test_a_squad_of_two_from_floor_two() -> void:
	var s := _sim([_def({"squad": true}, "chase", [TOLD])], "V14AISED", 1)
	_bare(s)
	var a := s._add_enemy(0, F.at(-200, 0))
	var b := s._add_enemy(0, F.at(200, 60))
	var c := s._add_enemy(0, F.at(0, 200))
	s.enemies.shot_cd[a] = 0.05
	s.enemies.shot_cd[b] = 2.0
	s.enemies.shot_cd[c] = 2.0
	var ta := -1
	var tb := -1
	var tc := -1
	for t in 90:
		s.step(Vector2.ZERO, -1)
		if ta < 0 and s.enemies.mv_state[a] == EnemyPool.MV_WINDUP:
			ta = s.tick
		if tb < 0 and s.enemies.mv_state[b] == EnemyPool.MV_WINDUP:
			tb = s.tick
		if tc < 0 and s.enemies.mv_state[c] == EnemyPool.MV_WINDUP:
			tc = s.tick
	check(ta > 0 and tb > 0 and tc > 0, "all three wound up")
	check(maxi(tb, tc) - ta <= int(CoreSim.SQUAD_STAGGER * 2.0 * 60.0) + 2, "both mates follow within two staggers (%d, %d ticks)" % [tb - ta, tc - ta])
	check(tb != tc, "one after the other, not at once")
