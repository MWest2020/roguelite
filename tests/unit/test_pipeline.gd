extends TestCase
## The projectile pipeline (spec §5.1, §5.4): six hooks, modules acting on every projectile
## (also module-spawned ones), the depth cap and the 600 merge. One test per module at least.

const F := preload("res://tests/lib/fixtures.gd")


func test_six_hooks_sorted() -> void:
	var it := F.item("all", [
		F.mod("extra_shots", "onFire"), F.mod("laser", "shape"), F.mod("homing", "onFlight"),
		F.mod("split", "onHit"), F.mod("kill_burst", "onKill"), F.mod("explode", "onExpire"),
	])
	var b := Build.new([it] as Array[ItemDef])
	eq(b.fire.size(), 1, "onFire")
	eq(b.shapes.size(), 1, "shape")
	eq(b.flight.size(), 1, "onFlight")
	eq(b.hit.size(), 1, "onHit")
	eq(b.kill.size(), 1, "onKill")
	eq(b.expire.size(), 1, "onExpire")
	eq(b.render_mode, "laser", "render mode from the shape module")


func test_extra_shots_on_fire() -> void:
	var s := F.sim([F.item("cc", [F.mod("extra_shots", "onFire", {"count": 2, "angle": 10.0})])])
	s.step(Vector2.ZERO, 0)
	eq(s.proj.count, 3, "1 + 2 shots")
	var s2 := F.sim([F.item("cc", [F.mod("extra_shots", "onFire", {"count": 2, "countPerStack": 2})]),
		F.item("cc", [F.mod("extra_shots", "onFire", {"count": 2, "countPerStack": 2})])])
	s2.step(Vector2.ZERO, 0)
	eq(s2.proj.count, 5, "two copies: count 2 + 2 per extra copy")


func test_backshot() -> void:
	var s := F.sim([F.item("b", [F.mod("backshot", "onFire")])])
	s.step(Vector2.ZERO, 0)
	eq(s.proj.count, 2, "one forward, one backward")
	check(s.proj.vel[1].x < 0.0, "second shot flies left")


## Mulder (issue #5 default): through 3 enemies, stops at the 4th; +3 per extra copy.
func test_pierce_counts() -> void:
	var mulder := F.mod("pierce", "onHit", {"count": 3, "countPerStack": 3})
	for copies in [1, 2]:
		var items := []
		for c in copies:
			items.append(F.item("mulder", [mulder]))
		var s := F.sim(items)
		for k in 10:
			F.add_enemy(s, F.at(360 + 24 * k - 320, 195 - 195))
		s.step(Vector2.ZERO, 0)
		F.run(s, 120)
		var hit := 0
		for e in s.enemies.count:
			if s.enemies.hp[e] < s.enemies.max_hp[e]:
				hit += 1
		eq(hit, 3 * copies + 1, "%d cop%s of Mulder: enemies hit" % [copies, "y" if copies == 1 else "ies"])


func test_modules_act_on_children() -> void:
	# Split + pierce + laser: the splinters get the pierce counter and the laser shape too.
	var s := F.sim([F.item("x", [F.mod("split", "onHit", {"count": 3}), F.mod("pierce", "onHit", {"count": 2}),
		F.mod("laser", "shape", {"pierce": 0})])])
	var e := F.add_enemy(s, F.at(400 - 320, 195 - 195))
	s.step(Vector2.ZERO, 0)
	var found_child := false
	for t in 60:
		s.step(Vector2.ZERO, -1)
		for i in s.proj.count:
			if s.proj.depth[i] == 1:
				found_child = true
				eq(s.proj.length[i], 40.0, "splinter is a mini-laser")
				check(s.proj.pierce[i] <= 2, "splinter has its own pierce counter")
		if found_child:
			break
	check(found_child, "split spawned splinters")
	check(s.enemies.hp[e] < s.enemies.max_hp[e], "the parent hit the enemy")


func test_homing_children() -> void:
	# Homing + split: the splinters home as well.
	var s := F.sim([F.item("x", [F.mod("split", "onHit", {"count": 2, "angle": 170.0}), F.mod("homing", "onFlight", {"turnRate": 720.0, "radius": 300.0})])])
	F.add_enemy(s, F.at(400 - 320, 195 - 195))
	var other := F.add_enemy(s, F.at(420 - 320, 120 - 195))
	s.step(Vector2.ZERO, 0)
	F.run(s, 120)
	check(s.enemies.hp[other] < s.enemies.max_hp[other], "a homing splinter found the second enemy")


func test_depth_cap_becomes_flat_damage() -> void:
	var s := F.sim([])
	var e := F.add_enemy(s, F.at(400 - 320, 195 - 195))
	var before: float = s.enemies.hp[e]
	var j := s.spawn_child(ProjectileManager.MAX_DEPTH, Vector2(300, 195), Vector2.RIGHT, 7.0, -1, e)
	eq(j, -1, "no projectile beyond depth 3")
	eq(s.proj.flat_conversions, 1, "counted as a flat conversion")
	check(absf(s.enemies.hp[e] - (before - 7.0 * CoreSim.CHILD_DAMP)) < 0.1, "its damage landed as flat damage (v0.4: a child carries CHILD_DAMP)")
	var k := s.spawn_child(ProjectileManager.MAX_DEPTH - 1, Vector2(300, 195), Vector2.RIGHT, 7.0, -1, e)
	check(k >= 0, "depth 3 itself is allowed")
	eq(s.proj.depth[k], 3, "child depth")


func test_depth_never_exceeds_cap() -> void:
	var s := F.sim([F.item("x", [F.mod("split", "onHit", {"count": 4, "angle": 360.0}), F.mod("chain", "onHit", {"count": 3}),
		F.mod("kill_burst", "onKill", {"count": 8}), F.mod("split", "onExpire", {"count": 3})])])
	for k in 12:
		F.add_enemy(s, Vector2(300 + 20 * (k % 6), 120 + 40 * (k / 6)), 0)
	var max_depth := 0
	for t in 600:
		s.step(Vector2.ZERO, t / 30 % 8)
		for i in s.proj.count:
			max_depth = maxi(max_depth, s.proj.depth[i])
	check(max_depth <= ProjectileManager.MAX_DEPTH, "max depth %d" % max_depth)
	check(max_depth >= 2, "the build does recurse (depth %d)" % max_depth)
	check(s.proj.flat_conversions > 0, "the cap was reached and converted")


func test_merge_above_cap() -> void:
	var s := F.sim([])
	var total := 0.0
	for k in 700:
		s.spawn_projectile(Vector2(320, 195), Vector2.RIGHT, 1.0, 0, -1)
		total += 1.0
	eq(s.proj.count, ProjectileManager.MAX_ACTIVE, "never more than the cap")
	eq(s.proj.merges, 100, "100 merged")
	var sum := 0.0
	var merged := 0
	for i in s.proj.count:
		sum += s.proj.damage[i]
		if s.proj.flags[i] & ProjectileManager.F_MERGED:
			merged += 1
	eq(sum, total, "no damage lost in merging")
	eq(merged, 64, "the merges spread over the 64 most recent projectiles")


func test_bounce_off_walls() -> void:
	var s := F.sim([F.item("phone", [F.mod("bounce", "onHit", {"count": 1})], 1, {"range": {"mult": 5.0}})])
	s.step(Vector2.ZERO, 0)
	var bounced := false
	for t in 420:
		s.step(Vector2.ZERO, -1)
		if s.proj.count == 1 and s.proj.vel[0].x < 0.0:
			bounced = true
		if s.proj.count == 0:
			break
	check(bounced, "the shot came back from the right wall")
	eq(s.proj.count, 0, "the second wall ended it (one bounce)")


func test_chain_jumps() -> void:
	var s := F.sim([F.item("reply", [F.mod("chain", "onHit", {"count": 1, "range": 200.0})])])
	var a := F.add_enemy(s, F.at(380 - 320, 195 - 195))
	var b := F.add_enemy(s, F.at(380 - 320, 280 - 195))
	s.step(Vector2.ZERO, 0)
	F.run(s, 90)
	check(s.enemies.hp[a] < s.enemies.max_hp[a], "first enemy hit")
	check(s.enemies.hp[b] < s.enemies.max_hp[b], "the chain jumped to the second enemy")


func test_explode_on_expire() -> void:
	var s := F.sim([F.item("esc", [F.mod("explode", "onExpire", {"radius": 40.0})], 1, {"range": {"flat": -150.0}})])
	var e := F.add_enemy(s, F.at(6 + 130 + 20, 0))
	s.step(Vector2.ZERO, 0)
	F.run(s, 60)
	check(s.enemies.hp[e] < s.enemies.max_hp[e], "the explosion at range end reached the enemy")


func test_kill_burst() -> void:
	var s := F.sim([F.item("auto", [F.mod("kill_burst", "onKill", {"count": 6})], 1, {"damage": {"flat": 100.0}})])
	F.add_enemy(s, F.at(360 - 320, 195 - 195), 1)
	s.step(Vector2.ZERO, 0)
	var burst := 0
	for t in 60:
		s.step(Vector2.ZERO, -1)
		for i in s.proj.count:
			if s.proj.depth[i] == 1:
				burst += 1
		if burst > 0:
			break
	eq(burst, 6, "six projectiles burst from the freed enemy")
	eq(s.defeated_total, 1, "the enemy was freed")


func test_boomerang_returns() -> void:
	var s := F.sim([F.item("cb", [F.mod("boomerang", "shape")])])
	s.step(Vector2.ZERO, 0)
	var max_x := 0.0
	var came_back := false
	for t in 400:
		s.step(Vector2.ZERO, -1)
		if s.proj.count == 0:
			came_back = true
			break
		max_x = maxf(max_x, s.proj.pos[0].x)
	check(max_x > RoomLayout.PLAYER_START.x + 60.0, "it flew out (to x %d)" % max_x)
	check(came_back, "it came back and ended at the player")


func test_homing_turns() -> void:
	# 540 degrees/s at 360 units/s (v0.5): the same turning circle (about 38 units) as 360 at the
	# 240 units/s before the tempo pass, so the enemy above is inside the shot's reach.
	var s := F.sim([F.item("mouse", [F.mod("homing", "onFlight", {"turnRate": 540.0})])])
	var e := F.add_enemy(s, F.at(330 - 320, 120 - 195))
	s.step(Vector2.ZERO, 0)
	F.run(s, 90)
	check(s.enemies.hp[e] < s.enemies.max_hp[e], "a shot fired right hit an enemy above")


func test_wave_weaves() -> void:
	var s := F.sim([F.item("w", [F.mod("wave", "shape", {"amplitude": 12.0, "frequency": 2.0})])])
	s.step(Vector2.ZERO, 0)
	var min_y := INF
	var max_y := -INF
	for t in 40:
		s.step(Vector2.ZERO, -1)
		if s.proj.count > 0:
			min_y = minf(min_y, s.proj.pos[0].y)
			max_y = maxf(max_y, s.proj.pos[0].y)
	check(max_y - min_y > 12.0, "the shot weaves (%.1f px)" % (max_y - min_y))


func test_accelerate() -> void:
	var s := F.sim([F.item("a", [F.mod("accelerate", "onFlight", {"rate": 3.0, "maxMult": 2.0})])])
	s.step(Vector2.ZERO, 0)
	var v0: float = s.proj.vel[0].length()
	F.run(s, 30)
	var v1: float = s.proj.vel[0].length()
	check(v1 > v0 * 1.5, "faster after half a second")
	check(v1 <= v0 * 2.0 + 0.01, "but not beyond maxMult")


func test_knockback() -> void:
	var s := F.sim([F.item("kb", [F.mod("knockback", "onHit", {"force": 20.0})])])
	var e := F.add_enemy(s, F.at(380 - 320, 195 - 195))
	s.step(Vector2.ZERO, 0)
	F.run(s, 40)
	check(s.enemies.pos[e].x > F.at(75, 0).x, "the enemy was pushed right (x %.1f)" % s.enemies.pos[e].x)


func test_status_and_reaction_from_data() -> void:
	# wet + shock -> shock spreads to every wet enemy within the row's radius (data row in
	# core/data/reactions.json; v0.4: 140 units, before: the whole room).
	var s := F.sim([])
	var wet := s.statuses.index_of("wet")
	var shock := s.statuses.index_of("shock")
	var a := F.add_enemy(s, F.at(400 - 320, 100 - 195))
	var b := F.add_enemy(s, F.at(480 - 320, 160 - 195))
	var c := F.add_enemy(s, F.at(200 - 320, 300 - 195))
	var far := F.add_enemy(s, F.at(800 - 320, 300 - 195))
	s.apply_status(a, wet, 0.0, 0)
	s.apply_status(b, wet, 0.0, 0)
	s.apply_status(far, wet, 0.0, 0)
	s.apply_status(a, shock, 0.0, 0)
	check(s.enemies.has_status(b, shock), "shock spread to the wet enemy nearby")
	check(not s.enemies.has_status(far, shock), "a wet enemy across the room was not shocked (v0.4)")
	check(not s.enemies.has_status(c, shock), "a dry enemy was not shocked")
	check(s.enemies.hp[b] < s.enemies.max_hp[b], "the spread did damage")
	var hp_b: float = s.enemies.hp[b]
	s.apply_status(a, shock, 0.0, 0)
	eq(s.enemies.hp[b], hp_b, "a second spread within 0.5 s does no damage again (v0.4)")
	# burn + wet -> area damage, both consumed.
	s.apply_status(c, s.statuses.index_of("burn"), 0.0, 0)
	s.apply_status(c, wet, 0.0, 0)
	check(not s.enemies.has_status(c, wet), "wet consumed by the reaction")
	check(s.enemies.hp[c] < s.enemies.max_hp[c], "area damage hit the enemy")


func test_status_module() -> void:
	var s := F.sim([F.item("coffee", [F.mod("status", "onHit", {"status": "slow", "chance": 1.0})])])
	var e := F.add_enemy(s, F.at(380 - 320, 195 - 195))
	s.step(Vector2.ZERO, 0)
	F.run(s, 40)
	check(s.enemies.has_status(e, s.statuses.index_of("slow")), "the hit applied slow")


func test_look_priority_rule() -> void:
	var pencil := {"projectileSprite": {"skin": "p/pencil.png", "fits": ["bullet", "boomerang"], "orient": "velocity", "trail": null}}
	var mouse := {"projectileSprite": {"skin": "p/mouse.png", "fits": ["bullet"], "orient": "velocity", "trail": "cable"}}
	var mulder := F.item("mulder", [F.mod("pierce", "onHit")], 2, {}, pencil)
	var muis := F.item("muis", [F.mod("homing", "onFlight")], 3, {}, mouse)
	var laser := F.item("laser", [F.mod("laser", "shape")], 3)
	var b := Build.new([mulder, muis] as Array[ItemDef])
	eq(b.skin.get("item"), "muis", "the higher quality item sets the skin")
	eq(b.trail, "cable", "the mouse's trail")
	b = Build.new([mulder, muis, laser] as Array[ItemDef])
	eq(b.render_mode, "laser", "the laser shape sets the render mode")
	eq(b.skin.get("default"), "laser", "no object skin fits a laser: theme default")
	eq(b.trail, "cable", "the trail stays as the one accent")
	var mulder3 := F.item("mulder3", [F.mod("pierce", "onHit")], 3, {}, pencil)
	b = Build.new([muis, mulder3] as Array[ItemDef])
	eq(b.skin.get("item"), "mulder3", "tie on quality: picked up last wins")
	b = Build.new([muis, mulder3, muis] as Array[ItemDef])
	eq(b.skin.get("item"), "mulder3", "an extra copy never changes the skin")
	var boom := F.item("boom", [F.mod("boomerang", "shape")], 1)
	b = Build.new([muis, mulder, boom] as Array[ItemDef])
	eq(b.render_mode, "boomerang", "boomerang mode")
	eq(b.skin.get("item"), "mulder", "only the pencil fits boomerang")


## Spec §12, M1: any 10 random modules combine. 25 random builds of 10 modules (random hooks
## and params from the registry ranges) each run 10 s against walking and shooting enemies.
func test_ten_random_modules_combine() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261203
	var ids := ModuleRegistry.ids()
	for run in 25:
		var mods := []
		for k in 10:
			var mid: String = ids[rng.randi_range(0, ids.size() - 1)]
			var hooks: Array = ModuleRegistry.spec(mid)["hooks"]
			mods.append(F.mod(mid, hooks[rng.randi_range(0, hooks.size() - 1)], ModuleRegistry.random_params(mid, rng, StatusTable.CORE_IDS)))
		var typed: Array[ItemDef] = [F.item("combo%d" % run, mods, 2)]
		var s := CoreSim.new({"seed": "RUN%05d" % run, "items": typed, "enemy_defs": [F.WALKER, F.SHOOTER], "wave_sizes": [6, 6], "god_mode": true})
		var bot := SimBot.new()
		for t in 600:
			bot.decide(s)
			s.step(bot.move, bot.aim)
			var err := s.check_invariants()
			if not err.is_empty():
				fail("run %d tick %d (%s): %s" % [run, t, ", ".join(s.build.module_ids()), err])
				break
			if s.doors_open:
				s.next_room()
		check(not s.budget_exceeded, "run %d hit the event budget" % run)


## Review of PR #7: a long piercing beam over a crowd hits each enemy once, not every tick.
func test_each_enemy_hit_once() -> void:
	var s := F.sim([F.item("beam", [F.mod("laser", "shape", {"pierce": 10, "length": 64.0})])])
	var es := []
	for k in 4:
		es.append(F.add_enemy(s, F.at(70 + 6 * k, 0)))
	s.step(Vector2.ZERO, 0)
	F.run(s, 60)
	var dmg: float = s.stats.get_stat("damage")
	for e in es:
		eq(snappedf(s.enemies.max_hp[e] - s.enemies.hp[e], 0.001), snappedf(dmg, 0.001), "enemy %d took exactly one hit" % e)


## Review of PR #7: shots sped up by modules (accelerate, laser) still hit (swept collision).
func test_fast_shots_do_not_tunnel() -> void:
	var builds := [
		[F.mod("accelerate", "onFlight", {"rate": 6.0, "maxMult": 4.0})],
		[F.mod("laser", "shape", {"speedMult": 4.0, "length": 8.0, "pierce": 0})],
	]
	for mods in builds:
		var hits := 0
		var tries := 0
		for dist in range(100, 441, 40):
			var s := F.sim([F.item("fast", mods, 1, {"shotSpeed": {"mult": 4.0}, "range": {"flat": 600.0}})])
			var e := F.add_enemy(s, F.at(dist, 0))
			s.step(Vector2.ZERO, 0)
			F.run(s, 90)
			tries += 1
			if s.enemies.hp[e] < s.enemies.max_hp[e]:
				hits += 1
		eq(hits, tries, "%s: every enemy in the line of fire was hit" % mods[0]["module"])


## Review of PR #7: the event-budget flag is per tick, not sticky for the rest of the run.
func test_budget_flag_resets() -> void:
	var s := F.sim([])
	s.budget_exceeded = true
	s.step(Vector2.ZERO, -1)
	check(not s.budget_exceeded, "a new tick starts with the flag cleared")


## PR #11: at the 600 cap, split and kill_burst merge all their children in one step; damage is
## conserved and counted, and a split at depth 3 still turns into flat damage.
func _full_sim(items: Array) -> CoreSim:
	var s := F.sim(items)
	for k in ProjectileManager.MAX_ACTIVE:
		s.spawn_projectile(F.at(-200, -100), Vector2.UP, 1.0, 0, -1)
	return s


func _proj_damage(s: CoreSim) -> float:
	var sum := 0.0
	for i in s.proj.count:
		if s.proj.dead[i] == 0:
			sum += s.proj.damage[i]
	return sum


func test_split_at_cap_merges_in_one_step() -> void:
	var s := _full_sim([F.item("x", [F.mod("split", "onHit", {"count": 5, "damageMult": 0.5})])])
	check(s.projectiles_full(), "the fixture fills the cap")
	var e := F.add_enemy(s, F.at(100, 0))
	var i := s.proj.count - 1
	s.proj.pos[i] = F.at(100, 0)
	s.proj.damage[i] = 10.0
	var before := _proj_damage(s)
	var spawned0 := s.proj.spawned_total
	var merges0 := s.proj.merges
	s.enemies.build_grid()
	s._collide(i, F.at(99, 0))
	eq(s.proj.spawned_total - spawned0, 5, "five children counted as spawned")
	eq(s.proj.merges - merges0, 5, "five children counted as merged")
	# The hit projectile died (no pierce): its 10 left, 5 x 0.5 x 10 = 25 arrived as merges.
	eq(snappedf(_proj_damage(s) - before, 0.001), snappedf(-10.0 + 25.0 * CoreSim.CHILD_DAMP, 0.001), "damage conserved (v0.4: children x CHILD_DAMP)")
	check(s.enemies.hp[e] < s.enemies.max_hp[e], "the hit landed")


func test_split_at_depth_cap_is_flat_even_when_full() -> void:
	var s := _full_sim([F.item("x", [F.mod("split", "onHit", {"count": 4, "damageMult": 0.5})])])
	var e := F.add_enemy(s, F.at(100, 0))
	var i := s.proj.count - 1
	s.proj.pos[i] = F.at(100, 0)
	s.proj.damage[i] = 10.0
	s.proj.depth[i] = ProjectileManager.MAX_DEPTH
	var merges0 := s.proj.merges
	s.enemies.build_grid()
	s._collide(i, F.at(99, 0))
	eq(s.proj.merges - merges0, 0, "no merges at the depth cap")
	eq(snappedf(s.enemies.max_hp[e] - s.enemies.hp[e], 0.001), snappedf(10.0 + 4 * 0.5 * 10.0 * CoreSim.CHILD_DAMP, 0.001), "hit + flat splinter damage (v0.4: x CHILD_DAMP)")


func test_kill_burst_at_cap_merges_in_one_step() -> void:
	var s := _full_sim([F.item("auto", [F.mod("kill_burst", "onKill", {"count": 6, "damageMult": 0.5})])])
	var e := F.add_enemy(s, F.at(100, 0), 1)
	var before := _proj_damage(s)
	var merges0 := s.proj.merges
	s.damage_enemy(e, 1000.0, 0)
	s._process_kills()
	eq(s.proj.merges - merges0, 6, "six burst projectiles merged")
	eq(snappedf(_proj_damage(s) - before, 0.001), snappedf(6 * 0.5 * s.hit_damage() * CoreSim.CHILD_DAMP, 0.001), "burst damage conserved (v0.4: hit damage x CHILD_DAMP)")


## v0.2 hurtboxes: a capsule over the sprite (head to feet) takes the hits; outside it, a miss;
## compact() keeps the hurtbox with its enemy; explosions use it too.
func test_hurtbox_capsule() -> void:
	var tall := {"behaviour": "chase", "hp": 1000.0, "speed": 0.0, "radius": 10.0, "contactDamage": 0.0,
		"hurtbox": {"radius": 16.0, "up": 40.0, "down": 16.0}}
	var s := F.sim([])
	s.enemy_defs = [tall, F.DUMMY]
	var c := F.at(0, -120)
	var e := s.enemies.add(tall, 0, c, 0.0)
	s.enemies.build_grid()
	check(s._touches(e, c + Vector2(-60, -45), c + Vector2(60, -45), 2.0), "a shot across the head hits")
	check(s._touches(e, c + Vector2(-60, 20), c + Vector2(60, 20), 2.0), "a shot across the feet hits")
	check(not s._touches(e, c + Vector2(-60, -70), c + Vector2(60, -70), 2.0), "a shot above the head misses")
	check(not s._touches(e, c + Vector2(30, -60), c + Vector2(30, 30), 2.0), "a shot past the side misses")
	var out := PackedInt32Array()
	s.enemies.query_box(c + Vector2(-4, -50), c + Vector2(4, -46), out)
	check(e in out, "the grid query finds the enemy from its head")
	# A dead enemy before it: compact() moves the tall one down a slot with its hurtbox.
	var s2 := F.sim([])
	s2.enemy_defs = [F.DUMMY, tall]
	s2.enemies.add(F.DUMMY, 0, F.at(200, 0), 0.0)
	s2.enemies.add(tall, 1, c, 0.0)
	s2.enemies.alive[0] = 0
	s2.enemies.compact()
	eq([s2.enemies.hurt_r[0], s2.enemies.hurt_up[0], s2.enemies.hurt_down[0]], [16.0, 40.0, 16.0], "compact keeps the hurtbox")
	var hp: float = s.enemies.hp[e]
	s.explode(c + Vector2(0, -60), 10.0, 5.0, 0)
	check(s.enemies.hp[e] < hp, "an explosion at the head hurts")
	var bad := tall.duplicate()
	bad["hurtbox"] = null
	check(s.enemies.add(bad, 0, F.at(100, 0), 0.0) >= 0, "a null hurtbox falls back to the body circle")
