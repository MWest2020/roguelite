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
			check(s.player_hp >= hp - 0.001 or s.eshots.count > 0, "stepping off the swelling bulge dodges the eruption itself")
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
