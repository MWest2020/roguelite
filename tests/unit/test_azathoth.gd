extends TestCase
## Lore phase 4 (docs/plans/lore-q3.md §5, §6.3): floor 16, the Hold Queue, and Azathoth (Rack 0):
## blind, it aims at the last spot it heard; the pipers' pools drown shots and halve its damage
## while any plays; the dashboard tiles stop shots; the auto-piper's chime; the power switch.

const Util := preload("res://tests/lib/floor_test_util.gd")


static func type_of(s: CoreSim, id: String) -> int:
	for k in s.enemy_defs.size():
		if str(s.enemy_defs[k].get("id", "")) == id:
			return k
	return -1


static func boss_sim(code: String) -> Array:
	var s := Util.sim(code)
	s.start_floor(15)
	var boss_room := -1
	for r in s.floor.rooms:
		if r.kind == "boss":
			boss_room = r.id
	s.enter_room(boss_room, -1)
	var e := -1
	for k in s.enemies.count:
		if s.enemies.alive[k] != 0 and s.enemies.rank[k] == 2:
			e = k
	return [s, e]


static func pipers(s: CoreSim) -> Array[int]:
	var out: Array[int] = []
	var t := type_of(s, "de_piper")
	for k in s.enemies.count:
		if s.enemies.alive[k] != 0 and s.enemies.type[k] == t:
			out.append(k)
	return out


func test_floor_16_is_the_hold_queue() -> void:
	var s := Util.sim("QUEUE001")
	s.start_floor(15)
	eq(str(s.band.get("id", "")), "queue", "floor 16's band")
	check(s.band.get("final", false), "a final band")
	eq(str(s.band.get("ending", "")), "END_Q3_", "the quarter 3 ending")
	eq(s.enemy_defs[s.floor.boss_type]["id"], "boss_azathoth", "Rack 0 at the end of the queue")


## "You are number N": the rooms between a room and the boss room.
func test_the_queue_number_counts_down_to_the_boss() -> void:
	var s := Util.sim("QUEUE002")
	s.start_floor(15)
	var boss := -1
	for r in s.floor.rooms:
		if r.kind == "boss":
			boss = r.id
	eq(s.floor.rooms_to_boss(boss), 0, "in the boss room")
	for nb in s.floor.neighbours_of(boss):
		eq(s.floor.rooms_to_boss(nb), 1, "next to it: you are next")
	check(s.floor.rooms_to_boss(s.room_id) >= 1, "the start is further")


func test_the_hall_has_four_pipers_and_tiles() -> void:
	var r := boss_sim("AZAT0001")
	var s: CoreSim = r[0]
	check(r[1] >= 0, "Azathoth stands in its hall")
	eq(pipers(s).size(), 4, "a piper in every corner")
	eq(s.tile_rects().size(), 4, "four dashboard tiles")


## Blind: it aims where it last heard a shot; a shot in a piper's pool is drowned.
func test_it_hears_shots_not_steps() -> void:
	var r := boss_sim("AZAT0002")
	var s: CoreSim = r[0]
	s.player_pos = Vector2(480, 420)
	var before := s.heard_pos
	for k in 20:
		s.step(Vector2(1, 0), -1)
	eq(s.heard_pos, before, "walking is silent")
	s.player_pos = Vector2(600, 420)
	for k in 30:
		s.step(Vector2.ZERO, 0)
	check(s.heard_pos.distance_to(s.player_pos) < 40.0, "a shot is heard (%s)" % str(s.heard_pos))
	var heard := s.heard_pos
	var p: int = pipers(s)[0]
	s.player_pos = s.enemies.pos[p] + Vector2(30, 20)
	s.heard_tick = s.tick
	for k in 30:
		s.step(Vector2.ZERO, 0)
	eq(s.heard_pos, heard, "inside a piper's pool the music drowns it")


func test_it_aims_at_the_spot_it_heard() -> void:
	var r := boss_sim("AZAT0003")
	var s: CoreSim = r[0]
	var e: int = r[1]
	s.player_pos = Vector2(200, 400)
	s.heard_pos = Vector2(760, 420)
	var aim: Vector2 = s._lead_aim(e, {}, {"kind": "shot"}, 0.5)
	check(aim.normalized().dot((s.heard_pos - s.enemies.pos[e]).normalized()) > 0.99, "at the heard spot, not the player")


func test_quiet_too_long_and_it_finds_you() -> void:
	var r := boss_sim("AZAT0004")
	var s: CoreSim = r[0]
	s.player_pos = Vector2(300, 430)
	s.heard_tick = s.tick
	for k in int((CoreSim.STILL_THERE + 0.5) * CoreSim.TICKS_PER_SECOND):
		s.step(Vector2.ZERO, -1)
	check(s.heard_pos.distance_to(s.player_pos) < 30.0, "\"Are you still there?\"")


## While the four pipers play it takes 0.6 of its damage (a tenth off each); with all silent, full.
func test_the_pipers_halve_its_damage() -> void:
	var r := boss_sim("AZAT0005")
	var s: CoreSim = r[0]
	var e: int = r[1]
	s._refresh_taken_mult(e)
	check(absf(s.enemies.taken_mult[e] - 0.6) < 0.01, "lulled: 0.6 of the damage (%.2f)" % s.enemies.taken_mult[e])
	for p in pipers(s):
		s.enemies.hp[p] = 0.0
		s.damage_enemy(p, 0.001, 0)
	s.step(Vector2.ZERO, -1)
	s._refresh_taken_mult(e)
	check(absf(s.enemies.taken_mult[e] - 1.0) < 0.01, "all silent: full damage (%.2f)" % s.enemies.taken_mult[e])


## Its own blind shots hurt a piper they meet (it can be baited into silencing them).
func test_its_shots_can_silence_a_piper() -> void:
	var r := boss_sim("AZAT0006")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var p: int = pipers(s)[0]
	var hp0: float = s.enemies.hp[p]
	var t: int = s.enemies.type[e]
	s.eshots.add(s.enemies.pos[p] + Vector2(-20, 0), Vector2(200, 0), EnemyShotPool.shape_index("diamond"), 1.0, t)
	for k in 10:
		s.step(Vector2.ZERO, -1)
	check(s.enemies.hp[p] < hp0, "the piper took the hit")


func test_a_tile_stops_shots_both_ways() -> void:
	var r := boss_sim("AZAT0007")
	var s: CoreSim = r[0]
	var tiles := s.tile_rects()
	var c: Vector2 = tiles[0].get_center()
	s.eshots.add(c, Vector2.ZERO, 0, 1.0, -1)
	var n0: int = s.eshots.count
	s.step(Vector2.ZERO, -1)
	check(s.eshots.dead[n0 - 1] != 0, "an enemy shot inside a tile is stopped")


## B.U.D.D.Y.'s auto-piper: a chime tells it where the player really is, pool or not.
func test_the_chime_gives_you_away() -> void:
	var r := boss_sim("AZAT0008")
	var s: CoreSim = r[0]
	var t := type_of(s, "de_autopiper")
	var d := s._add_enemy(t, Vector2(400, 300), 1.0, false)
	s.player_pos = Vector2(150, 160)
	var at: Dictionary = s.enemy_defs[t]["attacks"][0]
	s._rally(d, at)
	check(s.heard_pos.distance_to(s.player_pos) < 1.0, "the chime reports the player")


## The finale: freed, it leaves the switch; holding use in reach for 3 s switches it off.
func test_the_power_switch() -> void:
	var r := boss_sim("AZAT0009")
	var s: CoreSim = r[0]
	var e: int = r[1]
	for p in pipers(s):
		s.enemies.hp[p] = 0.0
		s.damage_enemy(p, 0.001, 0)
	s.enemies.hp[e] = 0.0
	s.damage_enemy(e, 0.001, 0)
	var final_seen := false
	for k in 5:
		s.step(Vector2.ZERO, -1)
		final_seen = final_seen or s.ev_final
	check(s.finale_on, "the switch is there")
	check(not final_seen, "no ending before the switch")
	s.player_pos = s.finale_pos
	var off := false
	var ticks := 0
	for k in int(4.0 * CoreSim.TICKS_PER_SECOND):
		s.player_pos = s.finale_pos
		s.step(Vector2.ZERO, -1, true)
		ticks += 1
		if s.ev_power_off:
			off = true
			check(s.ev_final, "the ending follows")
			break
	check(off, "switched off")
	check(ticks >= int(2.9 * CoreSim.TICKS_PER_SECOND), "after about 3 s of holding (%d ticks)" % ticks)


## The Hold Queue's three parties fight each other (band rivals), and only on that band.
func test_cross_party_rivals_only_in_the_queue() -> void:
	var s := Util.sim("QUEUE003")
	s.start_floor(15)
	var a := type_of(s, "de_developer")
	var b := type_of(s, "de_klant")
	check(s._is_rival(a, b), "the Platform and the Greats shove in the queue")
	var s2 := Util.sim("QUEUE004")
	s2.start_floor(12)
	check(not s2._is_rival(a, b), "not on the deep floor")


## Review of #141: the hall stays shut until the switch is thrown (no way out past the ending),
## and in overtime the hall comes back without its finale.
func test_the_hall_stays_shut_until_the_switch() -> void:
	var r := boss_sim("AZAT0010")
	var s: CoreSim = r[0]
	var e: int = r[1]
	s.enemies.hp[e] = 0.0
	s.damage_enemy(e, 0.001, 0)
	for k in 30:
		s.step(Vector2.ZERO, -1)
	for o in s.enemies.count:
		if s.enemies.alive[o] != 0:
			s.enemies.hp[o] = 0.0
			s.damage_enemy(o, 0.001, 0)
	for k in 60:
		s.step(Vector2.ZERO, -1)
	check(s.finale_on, "the switch waits")
	check(not s.doors_open, "the doors stay shut while it waits")


func test_no_finale_in_overtime() -> void:
	var s := Util.sim("AZAT0011")
	var n: int = (s.floor_cfg.get("floors", []) as Array).size()
	s.start_floor(n + 4)
	eq(str(s.band.get("id", "")), "queue", "overtime comes back to the Hold Queue")
	for rr in s.floor.rooms:
		if rr.kind == "boss":
			s.enter_room(rr.id, -1)
	var e := -1
	for k in s.enemies.count:
		if s.enemies.alive[k] != 0 and s.enemies.rank[k] == 2:
			e = k
	s.enemies.hp[e] = 0.0
	s.damage_enemy(e, 0.001, 0)
	for k in 5:
		s.step(Vector2.ZERO, -1)
	check(not s.finale_on, "no switch in overtime")


## Improvement round: its packets are aimed volleys at the heard spot, not a ring; its hall has
## its own floor.
func test_aimed_volleys_and_its_own_hall() -> void:
	var s := Util.sim("AZAT0012")
	var t := type_of(s, "boss_azathoth")
	var ids: Array = s.enemy_defs[t].get("attackIds", [])
	var snore: Dictionary = s.enemy_defs[t]["attacks"][ids.find("azat_snore")]
	check(float(snore.get("spread", 0.0)) < 90.0 and int(snore.get("volleys", 1)) >= 2, "aimed volleys")
	var ar: Dictionary = s.enemy_defs[t]["arena"]
	check(ResourceLoader.exists("res://themes/b_helpdesk/" + str(ar.get("base", ""))), "the hall's own base")


## Round 5 review: the band's wall_space nudges walking colleagues off the walls of a plain room,
## and leaves a shaped room's corridors alone.
func test_wall_space_only_in_plain_rooms() -> void:
	var s := Util.sim("QUEUE005")
	s.start_floor(15)
	var t := type_of(s, "de_developer")
	var plain := -1
	for r in s.floor.rooms:
		if r.kind == "normal" and r.layout.shape.is_empty():
			plain = r.id
			break
	s.enter_room(plain, -1)
	s.enemies.clear()
	var e := s._add_enemy(t, Vector2(RoomLayout.INNER.position.x + 18, 300), 1.0, false)
	var x0: float = s.enemies.pos[e].x
	s._separate_enemies()
	check(s.enemies.pos[e].x > x0, "pushed off the left wall (%.1f -> %.1f)" % [x0, s.enemies.pos[e].x])
	s.room.shape = "hall"
	var x1: float = s.enemies.pos[e].x
	s._separate_enemies()
	eq(s.enemies.pos[e].x, x1, "a shaped room is left alone")


## Lore round 3 (Mark, 27 Dec 2026: "half scherm grootte ... misschien de kamer groter"): his hall is
## larger than the screen, his bulk blocks walking, and awake he can be hit all over.
func test_the_hall_is_larger_than_the_screen() -> void:
	var r := boss_sim("AZAT0101")
	var s: CoreSim = r[0]
	eq(s.room.screen.size, Vector2i(1440, 668), "the hall's size")
	eq(s.room.inner.end, Vector2i(1440 - RoomLayout.WALL, 668 - RoomLayout.WALL), "its walls")
	eq(s.room.nav_w, 60, "the nav grid covers it")
	check(s.room.is_open(Vector2(1380, 600)), "the far corner is floor")
	check(not s.room.is_open(Vector2(720, 200)), "his bulk blocks walking")
	eq(s.room.blocks_shots[s.room.obstacles.size() - 1], 0, "the body is walk-only")
	var field := s.room.flow_field(Vector2(1380, 600))
	check(field[s.room._nav_cell(Vector2(80, 600))] >= 0, "the far side is reachable round him")


func test_an_ordinary_room_keeps_its_size() -> void:
	var s := Util.sim("AZAT0102")
	s.start_floor(15)
	eq(s.room.screen, RoomLayout.SCREEN, "the start room of the floor")
	eq(s.room.nav_w, RoomLayout.NAV_W, "its nav grid")


func test_awake_he_is_hit_all_over() -> void:
	var r := boss_sim("AZAT0103")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var feet: Vector2 = s.enemies.pos[e]
	# asleep: only the rack can be hit (a shot at his flank misses)
	check(not s._touches(e, feet + Vector2(-250, -150), feet + Vector2(-250, -140), 4.0), "asleep: his flank is not the rack")
	check(s._touches(e, feet + Vector2(0, -60), feet + Vector2(0, -50), 4.0), "the rack is")
	s.enemies.hp[e] = s.enemies.max_hp[e] * 0.6
	s._pattern_phase(e, s.enemy_defs[s.enemies.type[e]])
	eq(int(s.enemies.pat_phase[e]), 1, "awake")
	check(s.enemies.hurt_w[e] > 0.0, "a wide hurtbox")
	check(s._touches(e, feet + Vector2(-250, -150), feet + Vector2(-250, -140), 4.0), "awake: his flank is hit")
	check(not s._touches(e, feet + Vector2(-400, -150), feet + Vector2(-400, -140), 4.0), "beyond his body: a miss")


func test_his_dancers_circle_his_whole_body() -> void:
	var r := boss_sim("AZAT0104")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var feet: Vector2 = s.enemies.pos[e]
	var before := s.tile_rects()
	s.enemies.hp[e] = s.enemies.max_hp[e] * 0.6
	s._pattern_phase(e, s.enemy_defs[s.enemies.type[e]])
	var after := s.tile_rects()
	var far := 0.0
	for t in after:
		far = maxf(far, absf(t.get_center().x - feet.x))
	check(far > 250.0, "the ring reaches round his body (%.0f)" % far)
	check(after[0].size.x > before[0].size.x, "the dancers are bigger than the tiles")


## The review of round 3: a door behind his bulk never puts the player inside it; freed, his bulk
## is gone (the pedestals and the way out stand clear of it, inside the hall).
func test_a_door_behind_him_lets_you_in_in_front() -> void:
	var s := Util.sim("AZAT0105")
	s.start_floor(15)
	var boss := -1
	for r in s.floor.rooms:
		if r.kind == "boss":
			boss = r.id
	s.enter_room(boss, 2)
	check(s.room.is_open(s.player_pos), "the player stands on open floor (%s)" % s.player_pos)
	check(s.player_pos.y > 450.0, "in front of him")


func test_freed_his_bulk_is_gone() -> void:
	var r := boss_sim("AZAT0106")
	var s: CoreSim = r[0]
	var e: int = r[1]
	check(not s.room.body_obstacles.is_empty(), "his bulk stands")
	check(not s.room.is_open(Vector2(720, 200)), "and blocks walking")
	s.enemies.hp[e] = 0.0
	s.flat_damage(e, 0.001)
	for k in 5:
		s.step(Vector2.ZERO, -1)
	check(s.room.is_open(Vector2(720, 200)), "freed: open floor")
	check(s._drop_shift().x == 240.0, "the drops keep to the hall's middle line")
