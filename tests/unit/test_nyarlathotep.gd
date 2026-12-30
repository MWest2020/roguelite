extends TestCase
## Lore phase 3 (docs/plans/lore-q3.md §6.2): Nyarlathotep, the R&D floor's boss. Four masks as
## phases and the unmasked Crawling Chaos; every swap a bow and a crawl under the carpet
## (untouchable), then the new mask's opening move; Self-Managing Teams takes half damage while
## a volunteer stands; unmasked he erupts under the player; The Thousandth Mask on its own pedestal.

const Util := preload("res://tests/lib/floor_test_util.gd")


static func type_of(s: CoreSim, id: String) -> int:
	for k in s.enemy_defs.size():
		if str(s.enemy_defs[k].get("id", "")) == id:
			return k
	return -1


static func attack_index(s: CoreSim, t: int, id: String) -> int:
	var ids: Array = s.enemy_defs[t].get("attackIds", [])
	return ids.find(id)


static func boss_sim(code: String) -> Array:
	var s := Util.sim(code)
	s.start_floor(14)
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


func test_floor_15_boss_is_nyarlathotep() -> void:
	var s := Util.sim("NYARL001")
	s.start_floor(14)
	eq(s.enemy_defs[s.floor.boss_type]["id"], "boss_nyarlathotep", "the R&D floor's boss")


## The mask swap: under 75 % he bows, sinks and crawls (nothing reaches him), rises elsewhere,
## and his next move is the new mask's opening (the volunteers).
func test_the_crawl_at_each_mask() -> void:
	var r := boss_sim("NYARL002")
	var s: CoreSim = r[0]
	var e: int = r[1]
	check(e >= 0, "the boss stands in its room")
	var t: int = s.enemies.type[e]
	s.enemies.hp[e] = s.enemies.max_hp[e] * 0.7
	var start: Vector2 = s.enemies.pos[e]
	var burrowed := false
	var untouchable := true
	var rose := false
	var next_move := -1
	for k in 60 * 8:
		s.step(Vector2.ZERO, -1)
		if s.enemies.alive[e] == 0:
			break
		if s.enemies.mv_state[e] == EnemyPool.MV_BURROW:
			burrowed = true
			var hp: float = s.enemies.hp[e]
			s.damage_enemy(e, 50.0, 0)
			untouchable = untouchable and s.enemies.hp[e] == hp
		elif burrowed and not rose:
			rose = true
		if rose and s.enemies.mv_state[e] == EnemyPool.MV_WINDUP:
			next_move = int(s.enemies.mv_attack[e])
			break
	check(burrowed, "it crawls under the carpet at the mask swap")
	check(untouchable, "under the carpet nothing reaches it")
	check(rose, "it rises again")
	check(s.enemies.pos[e].distance_to(start) > 40.0 or not rose, "it rose somewhere else")
	eq(next_move, attack_index(s, t, "nyarl_volunteers"), "then the new mask's opening move: the volunteers")


## Self-Managing Teams: while a volunteer stands, he takes half damage.
func test_self_managing_teams_guard() -> void:
	var r := boss_sim("NYARL003")
	var s: CoreSim = r[0]
	var e: int = r[1]
	s.enemies.pat_phase[e] = 1
	s._refresh_taken_mult(e)
	eq(s.enemies.taken_mult[e], 1.0, "no volunteer: full damage")
	var v := s._add_enemy(type_of(s, "de_onderzoeker"), Vector2(300, 300))
	s.enemies.summoned[v] = 1
	s._refresh_taken_mult(e)
	eq(s.enemies.taken_mult[e], 0.5, "a volunteer stands: half damage")
	s.enemies.pat_phase[e] = 2
	s._refresh_taken_mult(e)
	eq(s.enemies.taken_mult[e], 1.0, "the next mask has no guard")


## Unmasked: the bulge follows the player, stops and swells, then erupts where it stopped.
func test_the_eruption_is_told_and_dodgeable() -> void:
	for dodge in [false, true]:
		var r := boss_sim("NYARL004")
		var s: CoreSim = r[0]
		var e: int = r[1]
		s.god_mode = false
		var t: int = s.enemies.type[e]
		var a := attack_index(s, t, "nyarl_erupt")
		var at: Dictionary = s.enemy_defs[t]["attacks"][a]
		s.player_pos = Vector2(480, 380)
		s.enemies.mv_state[e] = EnemyPool.MV_BURROW
		s.enemies.mv_attack[e] = a
		s.enemies.mv_t[e] = float(at["time"])
		s.enemies.mv_len[e] = float(at["time"])
		s.enemies.mv_dir[e] = s.player_pos
		var hp: float = s.player_hp
		var moved := false
		for k in 60 * 3:
			if dodge and not moved and s.enemies.mv_t[e] <= float(at["swell"]) - 0.1:
				s.player_pos = Vector2(200, 200)
				s.player_iframes = 0.0
				moved = true
			s.player_iframes = 0.0
			s._update_move(e, s.enemy_defs[t], s.player_pos - s.enemies.pos[e], s.player_pos.distance_to(s.enemies.pos[e]), 1.0)
			if s.enemies.mv_state[e] != EnemyPool.MV_BURROW:
				break
		if dodge:
			check(s.player_hp >= hp - 0.001, "stepping out of the swelling ring dodges the eruption")
		else:
			check(s.player_hp < hp, "standing on the bulge when it erupts hurts")


## The Thousandth Mask: one of its four faces per floor, fixed by the seed and the floor; and it
## stands on its own pedestal when Nyarlathotep is freed.
func test_the_thousandth_mask() -> void:
	var s := Util.sim("MASKS001")
	var mask: ItemDef = null
	for it in s.item_pool:
		if it.id == "b_duizendste_masker":
			mask = it
	check(mask != null and mask.rotate.size() == 4, "the item with four faces")
	var picks := {}
	for i in 12:
		s.start_floor(i)
		picks[s.rotate_pick(mask)] = true
		eq(s.rotate_pick(mask), s.rotate_pick(mask), "the same floor, the same face")
	check(picks.size() >= 3, "different faces on different floors (%d)" % picks.size())
	var r := boss_sim("MASKS002")
	var b: CoreSim = r[0]
	b.enemies.alive[r[1]] = 0
	b._reward()
	var found := false
	for p in b.pickups:
		if p.kind == "pedestal" and p.item != null and p.item.id == "b_duizendste_masker":
			found = true
			check(p.group >= CoreSim.LEGENDARY_GROUP, "its own group: take it and a weapon")
	check(found, "The Thousandth Mask on a pedestal in Nyarlathotep's room")


## Review round: the town hall: the furniture out, two pillars that block shots, a stage lip that
## blocks walking (not shots) along the bottom wall, a gap at a bottom door; no other floor changes.
func test_the_town_hall_arena() -> void:
	for k in 6:
		var s := Util.sim(RngStreams.code_from_entropy(1900 + k))
		s.start_floor(14)
		var boss: FloorMap.Room = null
		for r in s.floor.rooms:
			if r.kind == "boss":
				boss = r
		var l: RoomLayout = boss.layout
		var pillars := 0
		var lip := 0
		for i in l.obstacles.size():
			var o: Rect2i = l.obstacles[i]
			if o == RoomLayout.GONE or i == l.terminal:
				continue
			if o.size == Vector2i(44, 48):
				pillars += 1
				eq(l.blocks_shots[i], 1, "a pillar is cover")
			elif o.position.y == RoomLayout.INNER.end.y - 44:
				lip += 1
				eq(l.blocks_shots[i], 0, "the lip lets shots pass")
			else:
				check(false, "seed %d: only the pillars and the lip stand in the hall (%s)" % [k, str(o)])
		eq(pillars, 2, "two pillars")
		eq(lip, 2 if l.door_mask & 4 else 1, "the lip, with a gap at a bottom door")


## Review round: the Radical Candour spiral turns back half way.
func test_the_spiral_reverses() -> void:
	var s := Util.sim("SPIRAL01")
	s.start_floor(14)
	var t := type_of(s, "boss_nyarlathotep")
	var at: Dictionary = s.enemy_defs[t]["attacks"][attack_index(s, t, "nyarl_spiral")]
	check(at.get("reverse", false), "the spiral has reverse")
	var e := s._add_enemy(t, Vector2(480, 200), 1.0, true)
	s.player_pos = Vector2(480, 400)
	var first_dirs := []
	for v in int(at["volleys"]):
		var before: int = s.eshots.count
		s._enemy_fire(e, at, s.player_pos - s.enemies.pos[e], v)
		first_dirs.append(s.eshots.vel[before].angle())
	# (each volley's aim wobbles up to 4 degrees: the combat stream's jitter)
	check(absf(angle_difference(first_dirs[1], first_dirs[int(at["volleys"]) - 1])) < 0.16, "the last volley is back where volley 1 was")
	check(absf(angle_difference(first_dirs[1], first_dirs[3])) > 0.7, "the middle volley turned away first")


## Arena pass 2: a stun during the crawl's windup does not cancel the mask swap (it had: the
## unmasked phase then kept showing the Digital visor, the game swapping masks on the crawl).
func test_a_stun_does_not_cancel_the_crawl() -> void:
	var r := boss_sim("NYARL007")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var t: int = s.enemies.type[e]
	var crawl := attack_index(s, t, "nyarl_crawl")
	s.enemies.hp[e] = s.enemies.max_hp[e] * 0.09
	var burrowed := false
	var stunned := false
	for k in 60 * 6:
		if not stunned and s.enemies.mv_state[e] == EnemyPool.MV_WINDUP and int(s.enemies.mv_attack[e]) == crawl:
			s.enemies.stun[e] = 0.5
			stunned = true
		s.step(Vector2.ZERO, -1)
		# (the crawl itself: the unmasked phase's eruption burrows too)
		if s.enemies.mv_state[e] == EnemyPool.MV_BURROW and int(s.enemies.mv_attack[e]) == crawl:
			burrowed = true
			break
	check(stunned, "stunned during the crawl's windup")
	check(burrowed, "the crawl happened despite the stun")


## Arena pass 2: Self-Managing Teams keeps the pressure on: the rally needs a volunteer standing,
## the Q&A needs none, and the Q&A's questions come from the seats along the bottom wall.
func test_teams_without_volunteers_opens_the_floor() -> void:
	var r := boss_sim("NYARL008")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var t: int = s.enemies.type[e]
	var def: Dictionary = s.enemy_defs[t]
	var rally: Dictionary = def["attacks"][attack_index(s, t, "nyarl_rally")]
	var qa: Dictionary = def["attacks"][attack_index(s, t, "nyarl_qa")]
	check(not s._pattern_fits(e, def, rally, 100.0), "no rally without volunteers")
	check(s._pattern_fits(e, def, qa, 100.0), "the Q&A without volunteers")
	var v := s._add_enemy(type_of(s, "de_onderzoeker"), Vector2(300, 300), 1.0, false)
	s.enemies.summoned[v] = 1
	check(s._pattern_fits(e, def, rally, 100.0), "a rally with a volunteer")
	check(not s._pattern_fits(e, def, qa, 100.0), "no Q&A with a volunteer")
	s.player_pos = Vector2(480, 250)
	var before: int = s.eshots.count
	s._enemy_fire(e, qa, s.player_pos - s.enemies.pos[e])
	check(s.eshots.count - before >= 3, "the seats ask (%d)" % (s.eshots.count - before))
	for k in range(before, s.eshots.count):
		check(s.eshots.pos[k].y > RoomLayout.INNER.end.y - 70, "from the bottom wall")
		check(s.eshots.vel[k].y < 0.0, "towards the player")


## Arena pass 2 (review): no question is born next to the player; the seats are fixed.
func test_the_qa_spares_the_spot_by_the_player() -> void:
	var r := boss_sim("NYARL009")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var t: int = s.enemies.type[e]
	var qa: Dictionary = s.enemy_defs[t]["attacks"][attack_index(s, t, "nyarl_qa")]
	var spots := s.audience_spots(t, int(qa["count"]))
	s.player_pos = spots[2] + Vector2(0, -20)
	var before: int = s.eshots.count
	s._enemy_fire(e, qa, s.player_pos - s.enemies.pos[e])
	eq(s.eshots.count - before, int(qa["count"]) - 1, "the seat by the player keeps quiet")
	for k in range(before, s.eshots.count):
		check(s.eshots.pos[k].distance_to(s.player_pos) >= CoreSim.AUDIENCE_CLEAR, "clear of the player")
