extends TestCase
## v0.12 "learn" (Mark, 15 Dec 2026: "we don't want red hints. You want the player to have to
## learn. No problem if a boss is hard or erratic the first (couple of) times ... it's too easy
## still ... I love the tentacle arm, but it doesn't do anything?"): no drawn telegraph by
## default but a pose and a sound per move, bosses that play phased, random patterns with combos
## and feints, and the tentacle arm's lash.

const F := preload("res://tests/lib/fixtures.gd")

const BOSS := {"id": "test_boss", "behaviour": "chase", "hp": 300.0, "speed": 0.0, "radius": 16.0, "contactDamage": 1.0, "boss": true,
	"hurtbox": {"radius": 24.0, "up": 40.0, "down": 16.0}}
const COLLEAGUE := {"id": "test_colleague", "behaviour": "chase", "hp": 50.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}
const FAN := {"kind": "shot", "shape": "card", "speed": 120.0, "count": 3, "spread": 30.0, "interval": 2.0}
const RING := {"kind": "shot", "shape": "circle", "speed": 90.0, "count": 12, "spread": 330.0, "interval": 3.0, "windup": 0.7}
const SLAM := {"kind": "slam", "windup": 0.6, "radius": 80.0, "reach": 2000.0, "recover": 0.2}


func _boss_sim(attacks: Array, pattern: Dictionary, seed := "LEARN012") -> CoreSim:
	var def := BOSS.duplicate(true)
	def["attacks"] = attacks
	def["pattern"] = pattern
	var s := CoreSim.new({"seed": seed, "items": [] as Array[ItemDef], "enemy_defs": [def], "wave_sizes": [0], "god_mode": true})
	var e := s._add_enemy(0, F.at(150, 0), 1.0, true)
	s.enemies.rank[e] = 2
	return s


func test_pattern_boss_plays_one_told_move_at_a_time() -> void:
	var s := _boss_sim([FAN, RING, SLAM], {"delay": 0.2, "windup": 0.5, "phases": [{"moves": [0, 1, 2], "gap": [0.2, 0.4]}]})
	var starts := 0
	var kinds := {}
	var untold_shots := 0
	var prev := -1
	var repeats := 0
	for t in 60 * 20:
		var before := s.eshots.count
		var state: int = s.enemies.mv_state[0]
		s.step(Vector2.ZERO, -1)
		for ev in s.ev_tells:
			starts += 1
			kinds[ev[2]] = true
			var a := int(s.enemies.mv_attack[0])
			if a == prev:
				repeats += 1
			prev = a
		# A shot leaves only at the end of a windup (the tick it ends), never out of the blue.
		if s.eshots.count > before and state != EnemyPool.MV_WINDUP:
			untold_shots += 1
	check(starts >= 10, "a pattern boss keeps acting (%d moves in 20 s)" % starts)
	check(kinds.has("shot") and kinds.has("ring") and kinds.has("slam"), "it draws every move of its phase: %s" % str(kinds.keys()))
	eq(untold_shots, 0, "every shot of a pattern boss comes out of a windup (its pose and sound)")
	eq(repeats, 0, "never the same move twice in a row when the phase has others")


func test_pattern_is_erratic_but_seeded() -> void:
	var seqs := []
	for seed in ["LEARN012", "LEARN012", "OTHER012"]:
		var s := _boss_sim([FAN, RING, SLAM], {"delay": 0.2, "phases": [{"moves": [0, 1, 2], "gap": [0.2, 0.9]}]}, seed)
		var seq := []
		for t in 60 * 15:
			s.step(Vector2.ZERO, -1)
			for ev in s.ev_tells:
				seq.append([t, s.enemies.mv_attack[0]])
		seqs.append(seq)
	eq(seqs[0], seqs[1], "the same seed gives the same boss (rule 5)")
	check(seqs[0] != seqs[2], "another seed gives another order and rhythm")


func test_phases_roar_then_change_the_moves() -> void:
	var pattern := {"delay": 0.2, "phases": [{"moves": [0], "gap": [0.3, 0.3]},
		{"below": 0.6, "roar": 0.8, "burst": 8, "haste": 999.0, "moves": [1], "gap": [0.3, 0.3]}]}
	var s := _boss_sim([FAN, RING], pattern)
	for t in 60 * 3:
		s.step(Vector2.ZERO, -1)
	eq(int(s.enemies.pat_phase[0]), 0, "phase 1 above 60 %")
	s.enemies.hp[0] = s.enemies.max_hp[0] * 0.5
	var phase_tell := false
	var roared := false
	var burst := 0
	var ring_after := false
	for t in 60 * 4:
		var before := s.eshots.count
		s.step(Vector2.ZERO, -1)
		for ev in s.ev_tells:
			if ev[2] == "phase":
				phase_tell = true
			elif roared and ev[2] == "ring":
				ring_after = true
		for m in s.ev_moves:
			if m[0] == "roar":
				roared = true
				burst = s.eshots.count - before
	eq(int(s.enemies.pat_phase[0]), 1, "phase 2 under 60 %")
	check(phase_tell, "the phase change is told (its pose: rage; its sound: <id>-tell-phase)")
	check(roared, "the roar ends")
	eq(burst, 8, "the roar ends in its burst ring")
	check(ring_after, "phase 2 plays its own moves")
	check(s.enemies.haste[0] > 100.0, "phase 2 leaves it hurried for good")


func test_combo_chains_and_feint_switches_mid_windup() -> void:
	var s := _boss_sim([SLAM, RING], {"delay": 0.2, "phases": [{"moves": [0], "gap": [5.0, 5.0], "combo": {0: 1}}]})
	var order := []
	for t in 60 * 3:
		s.step(Vector2.ZERO, -1)
		for ev in s.ev_tells:
			order.append(ev[2])
	check(order.size() >= 2 and order[0] == "slam" and order[1] == "ring", "a slam is always followed by its ring at once: %s" % str(order))
	var f := _boss_sim([SLAM, RING], {"delay": 0.2, "phases": [{"moves": [0, 1], "gap": [5.0, 5.0], "feint": 1.0}]})
	var feints := 0
	var tells := []
	for t in 60 * 3:
		f.step(Vector2.ZERO, -1)
		for m in f.ev_moves:
			if m[0] == "feint":
				feints += 1
		for ev in f.ev_tells:
			tells.append(ev[2])
	eq(feints, 1, "a feint turns the windup into the other move half way")
	check(tells.size() >= 2 and tells[0] != tells[1], "the feint is told: a second, different tell (%s)" % str(tells))


func test_theme_bosses_have_patterns_and_every_move_a_pose_and_a_sound() -> void:
	var pack := ThemePack.open("b_helpdesk")
	eq(pack.errors.size(), 0, "theme data has no errors: %s" % str(pack.errors))
	var dir := pack.dir + str(pack.meta.get("sfx", {}).get("dir", "audio/sfx/"))
	for def in pack.enemy_defs():
		var id := str(def.get("id"))
		if def.get("boss", false):
			var pat: Dictionary = def.get("pattern", {})
			check(pat.get("phases", []).size() >= 3, "boss %s plays three phases" % id)
			for ph in pat.get("phases", []):
				check(not ph.get("moves", []).is_empty(), "%s: every phase has moves" % id)
			check(ResourceLoader.exists(dir + "%s-tell-phase.ogg" % id), "%s has a phase sound" % id)
		for a in def.get("attacks", []):
			var kind := CoreSim.tell_kind(a)
			check(EnemyPose.pose_of(a) in EnemyPose.POSES, "%s: a pose for %s" % [id, kind])
			check(ResourceLoader.exists(dir + "%s-tell-%s.ogg" % [id, kind]), "%s has a %s tell sound" % [id, kind])
	check(ResourceLoader.exists(dir + "lash.ogg"), "the lash has a sound")


func test_poses_differ_per_move_and_no_red() -> void:
	# Each move kind's default pose moves the sprite differently half way through its windup.
	var seen := {}
	for kind in EnemyPose.KIND_POSES:
		var p := EnemyPose.act(EnemyPose.KIND_POSES[kind], 0.6, Vector2.RIGHT, 12)
		var key := "%s|%s|%.2f|%d" % [str(p["off"]), str(p["scale"]), p["rot"], p["flip"]]
		check(not seen.has(key), "the %s pose is its own (%s)" % [kind, key])
		seen[key] = true
	var fx := preload("res://game/fx_view.gd").new()
	check(not fx.hints, "the drawn attack hints are off by default (accessibility option)")
	fx.free()


func _lash_item() -> ItemDef:
	return ItemDef.from_dict({"id": "t_lash", "lash": {"reach": 170.0, "cooldown": 1.0, "hold": 0.9, "pull": 0.7, "damage": 1.5}})


func test_lash_breaks_a_windup_pulls_and_holds() -> void:
	var def := COLLEAGUE.duplicate(true)
	def["attacks"] = [{"kind": "dash", "windup": 0.8, "interval": 0.5, "delay": 0.0, "speed": 400.0, "time": 0.3}]
	var s := CoreSim.new({"seed": "LASHLASH", "items": [_lash_item()] as Array[ItemDef], "enemy_defs": [def], "wave_sizes": [0], "god_mode": true})
	s.floor_mode = true
	s._add_enemy(0, F.at(140, 0))
	var guard := 0
	while s.enemies.mv_state[0] != EnemyPool.MV_WINDUP and guard < 120:
		s.step(Vector2.ZERO, -1)
		guard += 1
	eq(int(s.enemies.mv_state[0]), EnemyPool.MV_WINDUP, "the colleague winds up a dash")
	var hp0: float = s.enemies.hp[0]
	var d0: float = s.enemies.pos[0].distance_to(s.player_pos)
	s.step(Vector2.ZERO, 0, true)
	eq(s.ev_lash.size(), 1, "use with nothing to use lashes")
	eq(str(s.ev_lash[0][2]), "enemy", "the lash grabs the colleague in front")
	eq(int(s.enemies.mv_state[0]), EnemyPool.MV_NONE, "its windup is broken off")
	check(s.enemies.stun[0] > 0.5 and s.enemies.held[0] > 0.5, "it is held")
	check(s.enemies.pos[0].distance_to(s.player_pos) < d0 * 0.6, "it is pulled in (%.0f -> %.0f)" % [d0, s.enemies.pos[0].distance_to(s.player_pos)])
	check(s.enemies.hp[0] < hp0, "the lash hurts")
	s.step(Vector2.ZERO, 0, false)
	s.step(Vector2.ZERO, 0, true)
	eq(s.ev_lash.size(), 0, "then it needs its cooldown")


func test_lash_reels_in_a_heart_and_swats_shots() -> void:
	var s := CoreSim.new({"seed": "LASHLASH", "items": [_lash_item()] as Array[ItemDef], "enemy_defs": [COLLEAGUE.duplicate(true)], "wave_sizes": [0], "god_mode": true})
	s.floor_mode = true
	# A colleague behind the player (out of the lash's cone) keeps the room going.
	s._add_enemy(0, F.at(-250, 0))
	var heart := s._add_pickup("heal", s.player_pos + Vector2(150, 0))
	s.eshots.add(s.player_pos + Vector2(60, 0), Vector2(-10, 0), 0)
	s.step(Vector2.ZERO, 0, true)
	eq(s.ev_lash.size(), 1, "the lash goes out")
	eq(str(s.ev_lash[0][2]), "pickup", "with no colleague in reach it grabs the heart")
	check(heart.pos.distance_to(s.player_pos) < 1.0, "the heart is pulled to the player")
	eq(s.eshots.count, 0, "an enemy shot along the arm is swatted away")


func test_no_lash_without_the_arm() -> void:
	var s := CoreSim.new({"seed": "LASHLASH", "items": [] as Array[ItemDef], "enemy_defs": [COLLEAGUE.duplicate(true)], "wave_sizes": [0], "god_mode": true})
	s.floor_mode = true
	s._add_enemy(0, F.at(100, 0))
	s.step(Vector2.ZERO, 0, true)
	eq(s.ev_lash.size(), 0, "no arm, no lash")
	var pack := ThemePack.open("b_helpdesk")
	var arm := pack.item("b_tentakelarm")
	check(arm != null and not arm.lash.is_empty(), "the Tentacle Arm carries the lash")
