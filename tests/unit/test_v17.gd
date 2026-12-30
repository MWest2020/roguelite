extends TestCase
## v0.17 (docs/plans/v0.17.md; Mark 23-24 Dec 2026: "Next main milestone to focus on is enemy
## animation, movement and attacks", "Uptime should just be health and hearts", "Ja je mag
## bouwen"): health as hearts (backup hearts instead of the firewall, overworked hearts held by
## every bad status), the phases the drawn rows follow, the eight sheets of the first batch, each
## type its own way of moving, readable tell timings and no pile-up of tells.

const F := preload("res://tests/lib/fixtures.gd")

## The first batch (docs/plans/v0.17.md §2; Mark's default EERST-8).
const FIRST_EIGHT := ["de_klant", "de_stagiair", "de_projectmanager", "de_scrum_master", "de_printer",
	"de_recruiter", "boss_manager", "boss_hr"]
## Readable tell minimums per tell kind, seconds (§4.2).
const MIN_WINDUP := {"shot": 0.45, "dash": 0.5, "slam": 0.6, "ring": 0.7, "summon": 0.7, "rally": 0.35, "bounce": 0.5}
const MIN_RECOVER := 0.3


func _pack() -> ThemePack:
	return ThemePack.open("b_helpdesk")


func _def(id: String) -> Dictionary:
	for d in _pack().enemy_defs():
		if d.get("id", "") == id:
			return d
	return {}


func _hurt_sim() -> CoreSim:
	var s := F.sim([], "HEARTS17")
	s.god_mode = false
	s.player_iframes = 0.0
	return s


# ---------------------------------------------------------------- hearts
func test_backup_hearts_take_damage_first_and_never_heal_back() -> void:
	var s := _hurt_sim()
	var full := s.player_hp
	check(s.add_backup(CoreSim.BACKUP_PER), "a backup heart comes in")
	eq(s.player_backup, 2.0, "two halves")
	s._hurt_player(1.0)
	eq(s.player_hp, full, "the hit took the backup heart's half, not a red one")
	eq(s.player_backup, 1.0, "half a backup heart left")
	s.player_iframes = 0.0
	s._hurt_player(2.0)
	eq(s.player_backup, 0.0, "the rest of the backup heart goes")
	eq(s.player_hp, full - 1.0, "and the red hearts take what was left")
	s.heal_player(4.0)
	eq(s.player_backup, 0.0, "a heal never brings backup hearts back")


func test_backup_hearts_cap_and_toxic_takes_them_first() -> void:
	var s := _hurt_sim()
	for k in 5:
		s.add_backup(CoreSim.BACKUP_PER)
	eq(s.player_backup, CoreSim.MAX_BACKUP, "at most three backup hearts")
	check(not s.add_backup(CoreSim.BACKUP_PER), "a full row takes no more")
	var hp := s.player_hp
	s._status_hurt()
	eq(s.player_hp, hp, "Toxic's half-heart comes off the backup")
	eq(s.player_backup, CoreSim.MAX_BACKUP - 1.0, "half a backup heart")


func test_the_umbrella_shield_stat_gives_a_backup_heart() -> void:
	var umbrella := _pack().item("b_paraplu")
	check(umbrella != null, "the umbrella exists")
	var s := F.sim([umbrella], "UMBRELLA")
	eq(s.player_backup, 2.0, "its shield point is one backup heart")
	s.set_items(s.held)
	eq(s.player_backup, 2.0, "a rebuild of the build gives no second one")


func test_a_bad_status_holds_the_rightmost_heart_and_never_costs_health() -> void:
	var s := _hurt_sim()
	var mk := s.statuses.index_of("monday")
	var max_hp := s.stats.get_stat("health")
	s.player_hp = max_hp
	s.apply_player_status(mk, 5.0)
	eq(s.locked_hearts(), 1, "Monday holds one heart")
	eq(s.player_hp, max_hp, "a held heart keeps its fill: the status costs nothing by itself")
	s._hurt_player(2.0)
	var after_hit := s.player_hp
	# A heal that does not clear Monday cannot reach the held heart.
	s.heal_player(4.0, false)
	check(s.player_hp <= maxf(after_hit, max_hp - 2.0), "no heal reaches the held heart")
	check(s.player_hp >= after_hit, "and a heal never takes health")
	# Coffee clears Monday first, so the freed heart heals too.
	s.heal_player(4.0)
	eq(s.locked_hearts(), 0, "coffee clears Monday")
	eq(s.player_hp, max_hp, "and the freed heart is healed")


func test_every_bad_status_holds_a_heart_of_its_own() -> void:
	var s := _hurt_sim()
	s.player_hp = s.stats.get_stat("health")
	s.apply_player_status(s.statuses.index_of("monday"), 5.0)
	s.apply_player_status(s.statuses.index_of("toxic"), 5.0)
	eq(s.locked_hearts(), 2, "two bad statuses hold two hearts")
	s.apply_player_status(s.statuses.index_of("weekend"), 5.0)
	check(s.locked_hearts() <= 2, "a buff holds none")


func test_all_bad_player_statuses_lock_a_heart() -> void:
	# Mark's default ALLE-SLECHTE: every status that hurts you on you holds a heart.
	var t := StatusTable.load_default()
	for k in t.count():
		if t.on_player[k] == 0:
			continue
		var bad := t.player_value(k, "moveMult", 1.0) < 1.0 or t.player_value(k, "fireRateMult", 1.0) < 1.0 \
			or t.player_value(k, "swingMult", 1.0) < 1.0 or t.player_value(k, "heartEvery", 0.0) > 0.0
		var good := t.player_value(k, "moveMult", 1.0) > 1.0 or t.player_value(k, "fireRateMult", 1.0) > 1.0
		if bad and not good:
			check(t.player_value(k, "locksHeart", 0.0) > 0.0, "%s is bad and holds a heart" % t.ids[k])
		elif good:
			check(t.player_value(k, "locksHeart", 0.0) <= 0.0, "%s is a buff and holds none" % t.ids[k])


func test_the_heal_pickup_respects_a_held_heart() -> void:
	var s := _hurt_sim()
	var max_hp := s.stats.get_stat("health")
	s.apply_player_status(s.statuses.index_of("toxic"), 5.0)
	s.player_hp = max_hp - 2.0
	check(not s.can_heal(), "Toxic holds the only empty heart: nothing to heal")
	s.player_hp = max_hp - 3.0
	check(s.can_heal(), "half a free heart can still be filled")
	s.heal_player(2.0, false)
	eq(s.player_hp, max_hp - 2.0, "only up to the held heart")


# ---------------------------------------------------------------- phases
func _mover(at: Dictionary) -> Dictionary:
	return {"id": "t_mover", "behaviour": "chase", "hp": 100000.0, "speed": 0.0, "radius": 10.0, "contactDamage": 0.0,
		"attacks": [at]}


func test_phases_follow_the_windup_the_strike_and_the_recovery() -> void:
	var at := {"kind": "shot", "shape": "card", "speed": 80.0, "count": 1, "interval": 9.0, "delay": 0.0, "windup": 0.5, "recover": 0.4}
	var s := CoreSim.new({"seed": "PHASES17", "items": [], "enemy_defs": [_mover(at)], "wave_sizes": [0], "god_mode": true})
	var e := s._add_enemy(0, F.at(0, -150))
	s.enemies.shot_cd[e] = 0.6
	var seen := []
	var windup := 0
	var strike := 0
	var recover := 0
	for t in 150:
		s.step(Vector2.ZERO, -1)
		var p := EnemyPhase.of(s, e)
		if seen.is_empty() or seen[-1] != p:
			seen.append(p)
		match p:
			EnemyPhase.WINDUP: windup += 1
			EnemyPhase.STRIKE: strike += 1
			EnemyPhase.RECOVER: recover += 1
	check(seen.has(EnemyPhase.SURPRISED), "it is surprised when it comes in")
	var w := seen.find(EnemyPhase.WINDUP)
	check(w >= 0 and seen.slice(w, w + 3) == [EnemyPhase.WINDUP, EnemyPhase.STRIKE, EnemyPhase.RECOVER],
		"windup, then the strike, then the recovery: %s" % str(seen))
	check(absi(windup - 30) <= 1, "the windup lasts its 0.5 s (%d ticks)" % windup)
	check(absi(strike - int(EnemyPhase.STRIKE_S * 60)) <= 1, "the strike frame shows %d ticks" % strike)
	check(absi(strike + recover - 24) <= 2, "strike and recovery span the move's recover (%d ticks)" % (strike + recover))


func test_a_dash_strikes_while_it_runs_and_a_wall_dazes_it() -> void:
	var at := {"kind": "dash", "interval": 1.0, "delay": 0.0, "windup": 0.5, "speed": 400.0, "time": 0.4, "recover": 0.5, "dazed": 0.8}
	var s := CoreSim.new({"seed": "DASHES17", "items": [], "enemy_defs": [_mover(at)], "wave_sizes": [0], "god_mode": true})
	_bare(s)
	var e := s._add_enemy(0, F.at(0, -60))
	var phases := {}
	var seen := []
	for t in 120:
		s.step(Vector2.ZERO, -1)
		if s.enemies.mv_state[e] == EnemyPool.MV_DASH:
			eq(EnemyPhase.of(s, e), EnemyPhase.STRIKE, "a running dash is its strike")
		phases[EnemyPhase.of(s, e)] = true
		if seen.is_empty() or seen[-1] != EnemyPhase.of(s, e):
			seen.append(EnemyPhase.of(s, e))
	check(phases.has(EnemyPhase.WINDUP) and phases.has(EnemyPhase.STRIKE), "it told and ran: %s" % str(seen))
	check(phases.has(EnemyPhase.RECOVER) or phases.has(EnemyPhase.SURPRISED), "then recovered or was dazed by a wall")


func test_the_windup_frames_hold_the_tell_to_the_end() -> void:
	var at := {"kind": "shot", "shape": "card", "speed": 80.0, "count": 1, "interval": 9.0, "delay": 0.0, "windup": 0.8}
	var s := CoreSim.new({"seed": "HOLDS17A", "items": [], "enemy_defs": [_mover(at)], "wave_sizes": [0], "god_mode": true})
	var e := s._add_enemy(0, F.at(0, -150))
	s.enemies.shot_cd[e] = 0.2
	var anim := {"sheet": "x.png", "moves": {"shot": ""}}
	var frames := []
	for t in 120:
		s.step(Vector2.ZERO, -1)
		if s.enemies.mv_state[e] == EnemyPool.MV_WINDUP:
			var got := EnemyAnim.pick(s, e, anim, false)
			eq(got[0], "windup", "the windup row")
			frames.append(int(got[1]))
	check(frames.size() >= 47, "the whole windup was seen (%d ticks)" % frames.size())
	eq(frames[0], 0, "it starts on the first frame")
	var held := frames.count(2)
	check(held >= int(frames.size() * 0.4), "the held tell shows the last ~45 %% (%d of %d ticks)" % [held, frames.size()])
	eq(frames[-1], 2, "and is still held when it strikes")
	var sorted := frames.duplicate()
	sorted.sort()
	eq(frames, sorted, "the frames only go forward")


# ---------------------------------------------------------------- the eight sheets
func test_the_first_eight_have_sheets_with_the_seven_poses() -> void:
	var pack := _pack()
	for id in FIRST_EIGHT:
		var def := _def(id)
		var anim: Dictionary = def.get("anim", {})
		check(not anim.is_empty(), "%s has an anim block" % id)
		var problems := EnemyAnim.validate(def)
		check(problems.is_empty(), "%s: %s" % [id, str(problems)])
		var cell: Vector2i = Vector2i(int(anim["cell"][0]), int(anim["cell"][1]))
		var sheets := [str(anim["sheet"])]
		for k in anim.get("variants", {}):
			sheets.append(str(anim["variants"][k]))
		for rel in sheets:
			if not check(ResourceLoader.exists(pack.dir + rel), "%s: %s exists" % [id, rel]):
				continue
			var img := pack.texture(rel).get_image()
			img.decompress()
			eq(img.get_width(), EnemyAnim.COLS * cell.x, "%s is six cells wide" % rel)
			var rows := ["idle", "walk", "windup", "attack", "hit", "death", "surprised"]
			for kind in anim.get("moves", {}):
				var rs := str(anim["moves"][kind])
				for r in ["windup" + rs, "attack" + rs]:
					if not rows.has(r):
						rows.append(r)
			for r in rows:
				var row: Array = EnemyAnim.ROWS[r]
				for f in int(row[1]):
					var rect := Rect2i(f * cell.x, int(row[0]) * cell.y, cell.x, cell.y)
					var drawn := rect.end.y <= img.get_height() and not img.get_region(rect).is_invisible()
					check(drawn, "%s: row %s frame %d is drawn" % [rel, r, f + 1])


func test_poses_differ_from_idle() -> void:
	# The held tell, the strike and the surprise must read apart from standing (rule 8: the body
	# tells it): their silhouettes differ from the idle frame by a fair share of pixels.
	var pack := _pack()
	for id in FIRST_EIGHT:
		var anim: Dictionary = _def(id).get("anim", {})
		if anim.is_empty() or not ResourceLoader.exists(pack.dir + str(anim["sheet"])):
			continue
		var img := pack.texture(str(anim["sheet"])).get_image()
		img.decompress()
		var cell := Vector2i(int(anim["cell"][0]), int(anim["cell"][1]))
		var idle := _mask(img, Rect2i(0, 0, cell.x, cell.y))
		for r in [["windup", 2], ["attack", 0], ["surprised", 0], ["hit", 0]]:
			var row: Array = EnemyAnim.ROWS[r[0]]
			var other := _mask(img, Rect2i(int(r[1]) * cell.x, int(row[0]) * cell.y, cell.x, cell.y))
			var diff := 0
			var area := 0
			for i in idle.size():
				diff += 1 if idle[i] != other[i] else 0
				area += 1 if idle[i] or other[i] else 0
			check(area > 0 and float(diff) / area >= 0.15, "%s: %s frame %d differs from idle (%d of %d px)" % [id, r[0], int(r[1]) + 1, diff, area])


func _mask(img: Image, r: Rect2i) -> Array:
	var out := []
	for y in r.size.y:
		for x in r.size.x:
			out.append(img.get_pixel(r.position.x + x, r.position.y + y).a > 0.5)
	return out


func test_the_hearts_sheet_is_there() -> void:
	var pack := _pack()
	check(ResourceLoader.exists(pack.dir + "hud/hearts.png"), "hud/hearts.png exists")
	if ResourceLoader.exists(pack.dir + "hud/hearts.png"):
		var img := pack.texture("hud/hearts.png").get_image()
		eq(img.get_width(), 12 * 11, "twelve hearts of 11 px (v0.17 round 2: the half containers)")
		eq(img.get_height(), 10, "10 px high")


# ---------------------------------------------------------------- attacks
func test_the_first_eights_tells_meet_the_readable_minimums() -> void:
	for id in FIRST_EIGHT:
		for at in _def(id).get("attacks", []):
			if not at is Dictionary:
				continue
			var kind := CoreSim.tell_kind(at)
			check(float(at.get("windup", 0.0)) >= float(MIN_WINDUP.get(kind, 0.35)) - 0.001,
				"%s: a %s tells at least %.2f s (has %.2f)" % [id, kind, MIN_WINDUP.get(kind, 0.35), float(at.get("windup", 0.0))])
			check(float(at.get("recover", 0.35)) >= MIN_RECOVER, "%s: a %s leaves an opening of %.2f s" % [id, kind, MIN_RECOVER])


func test_no_more_than_two_tells_start_at_once() -> void:
	var at := {"kind": "shot", "shape": "card", "speed": 80.0, "count": 1, "interval": 1.0, "delay": 0.0, "windup": 0.5}
	var s := CoreSim.new({"seed": "TELLCAP7", "items": [], "enemy_defs": [_mover(at)], "wave_sizes": [0], "god_mode": true})
	for k in 6:
		s._add_enemy(0, F.at(-150 + 60 * k, -160))
	var starts: Array[int] = []
	for t in 240:
		s.step(Vector2.ZERO, -1)
		for ev in s.ev_tells:
			starts.append(s.tick)
	check(starts.size() >= 6, "they all told (%d tells)" % starts.size())
	for i in starts.size():
		var n := 0
		for j in starts.size():
			if starts[j] >= starts[i] and starts[j] - starts[i] < int(CoreSim.TELL_WINDOW * 60):
				n += 1
		check(n <= 2, "at most two tells start within 0.3 s (from tick %d: %d)" % [starts[i], n])
	# And none waited longer than the window: the six all went within the first second and a half.
	check(starts.size() >= 6 and starts[5] - starts[0] <= 60, "the held ones waited at most 0.3 s each")


# ---------------------------------------------------------------- movement
func _walker(move: Dictionary, speed := 60.0) -> Dictionary:
	return {"id": "t_walker", "behaviour": "chase", "hp": 100000.0, "speed": speed, "radius": 10.0, "contactDamage": 0.0, "move": move}


func _bare(s: CoreSim) -> void:
	s.room.obstacles.clear()
	s.room.blocks_shots = PackedByteArray()
	s.room.breakable = PackedByteArray()
	s.room._build_grids()


func _track(move: Dictionary, from: Vector2, ticks := 360, speed := 60.0) -> Array:
	var s := CoreSim.new({"seed": "MOVES17A", "items": [], "enemy_defs": [_walker(move, speed)], "wave_sizes": [0], "god_mode": true})
	s.room.obstacles.clear()
	s.room.blocks_shots = PackedByteArray()
	s.room.breakable = PackedByteArray()
	s.room._build_grids()
	var e := s._add_enemy(0, from)
	var out := []
	for t in ticks:
		s.step(Vector2.ZERO, -1)
		out.append([s.enemies.pos[e], s.player_pos])
	return out


func test_dart_bursts_and_stops() -> void:
	var tr := _track({"pattern": "dart", "burst": 0.35, "burst_mult": 2.0, "pause": [0.3, 0.5]}, F.at(-250, 0))
	var still := 0
	var fast := 0
	for i in range(30, tr.size()):
		var d: float = (tr[i][0] as Vector2).distance_to(tr[i - 1][0])
		if d < 0.05:
			still += 1
		elif d > 60.0 * 1.6 / 60.0:
			fast += 1
	check(still > 60, "it stands between bursts (%d ticks)" % still)
	check(fast > 40, "and bursts faster than it walks (%d ticks)" % fast)


func test_keep_distance_holds_its_band() -> void:
	var tr := _track({"pattern": "keep_distance", "min": 140, "max": 200, "flip": 2.0}, F.at(-60, 0), 600)
	var inside := 0
	var sideways := 0.0
	for i in range(240, tr.size()):
		var d: float = (tr[i][0] as Vector2).distance_to(tr[i][1])
		if d >= 120.0 and d <= 220.0:
			inside += 1
		sideways += (tr[i][0] as Vector2).distance_to(tr[i - 1][0])
	check(inside > 300, "it keeps 140-200 away (%d of 360 ticks)" % inside)
	check(sideways > 100.0, "and strafes round (%.0f units)" % sideways)


func test_anchor_mostly_stands_still() -> void:
	var tr := _track({"pattern": "anchor", "every": 2.0, "hop": 0.3, "hop_mult": 1.6}, F.at(-120, 0), 600)
	var still := 0
	for i in range(1, tr.size()):
		if (tr[i][0] as Vector2).distance_to(tr[i - 1][0]) < 0.05:
			still += 1
	check(still > 420, "it stands most of the time (%d of 599 ticks)" % still)
	check(still < 599, "but it does hop")


func test_patrol_charges_when_the_player_is_in_line() -> void:
	var tr := _track({"pattern": "patrol_charge", "side": 50, "sight": 300, "line": 24, "charge": 1.0, "charge_mult": 2.0}, F.at(-200, 0), 240)
	var best := 0.0
	for i in range(1, tr.size()):
		best = maxf(best, (tr[i][0] as Vector2).distance_to(tr[i - 1][0]))
	check(best > 60.0 * 1.8 / 60.0, "in line, it charges at about twice its speed (%.2f units a tick)" % best)


func test_patterns_are_deterministic() -> void:
	var a := _track({"pattern": "dart"}, F.at(-200, 40), 200)
	var b := _track({"pattern": "dart"}, F.at(-200, 40), 200)
	eq(str(a[-1][0]), str(b[-1][0]), "the same seed, the same path")


func test_the_first_eight_each_move_their_own_way() -> void:
	var seen := {}
	for id in FIRST_EIGHT:
		var mv: Dictionary = _def(id).get("move", {})
		check(str(mv.get("pattern", "")) in EnemyPool.MOVE_PATTERNS and str(mv.get("pattern", "")) != "", "%s has a movement pattern" % id)
		seen[str(mv.get("pattern", ""))] = true
	check(seen.size() >= 6, "at least six different patterns among the eight (%d)" % seen.size())


func test_movement_patterns_fuzz() -> void:
	# Rule 7 (stability): every pattern in real furnished rooms, a player who keeps moving, a
	# crowd: positions stay finite and inside the room, and nobody walks through a desk for good.
	var patterns := ["chase", "dart", "keep_distance", "patrol_charge", "anchor", "flank", "stalk"]
	var seeds := ["FUZZMOV1", "FUZZMOV2", "FUZZMOV3"]
	for pat in patterns:
		for sd in seeds:
			var s := CoreSim.new({"seed": sd, "items": [], "enemy_defs": [_walker({"pattern": pat}, 80.0)], "wave_sizes": [0], "god_mode": true})
			var ids := []
			for k in 6:
				ids.append(s.enemies.id[s._add_enemy(0, F.at(-200 + 80 * k, -120 + 50 * (k % 3)))])
			var bounds := Rect2(Vector2.ZERO, Vector2(EnemyPool.GRID_W * EnemyPool.CELL, EnemyPool.GRID_H * EnemyPool.CELL))
			var ok := true
			for t in 900:
				var ang := float(t) * 0.02
				s.step(Vector2(cos(ang), sin(ang)), -1)
				for e in s.enemies.count:
					var p: Vector2 = s.enemies.pos[e]
					if not (is_finite(p.x) and is_finite(p.y)) or not bounds.has_point(p):
						ok = false
			check(ok, "%s on %s: every colleague stays in the room" % [pat, sd])


# ---------------------------------------------------------------- the view
func _main(seed_code: String):
	var tree := Engine.get_main_loop() as SceneTree
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": seed_code, "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	return main


func test_a_drawn_colleague_stands_walks_and_is_freed_in_its_rows() -> void:
	var main = _main("VIEW0017")
	await (Engine.get_main_loop() as SceneTree).physics_frame
	var sim: CoreSim = main.sim
	var ids: Array = main.pack.enemy_defs().map(func(d): return str(d["id"]))
	var t := ids.find("de_klant")
	var e: int = sim._add_enemy(t, Vector2(300, 300), 1.0, false)
	var cols := EnemyAnim.COLS
	var rows := {}
	for k in 120:
		sim.enemies.pos[e] = Vector2(300, 300)
		main._render(false)
		rows[main._enemy_sprites[e].frame / cols] = true
		sim.tick += 1
	check(rows.has(6), "it is surprised when it comes in (rows %s)" % str(rows.keys()))
	check(rows.has(0), "then it stands in its idle row")
	rows.clear()
	for k in 40:
		# (v0.17 round 10: at its own walking pace; much faster is the run row)
		sim.enemies.pos[e] = Vector2(300 + (k + 1) * sim.enemies.speed[e] / 60.0, 300)
		main._render(false)
		rows[main._enemy_sprites[e].frame / cols] = true
		sim.tick += 1
	eq(rows.keys(), [1], "moving, it walks in its walk row")
	sim.enemies.hurt_tick[e] = sim.tick
	sim.enemies.pos[e] = Vector2(380, 300)
	main._render(false)
	eq(main._enemy_sprites[e].frame / cols, 4, "a hit shows the hit row")
	main._free_anim(Vector2(400, 300), t, 0)
	var fs: Sprite2D = main._freed[-1][0]
	var seen := {}
	for k in int(EnemyAnim.death_span() * 60.0) + 3:
		main._freed_step(CoreSim.DT)
		if fs.visible:
			seen[fs.frame] = true
	for f in 6:
		check(seen.has(5 * cols + f), "the death row's frame %d shows" % (f + 1))
	check(not fs.visible, "then the freed colleague is gone")
	main.queue_free()
