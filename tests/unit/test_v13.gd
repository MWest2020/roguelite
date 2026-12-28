extends TestCase
## v0.13 (Mark's playtest of v0.12, 16 Dec 2026): the new enemy and boss states (shot forms and
## volleys, C.T.H.U.L.H.U.'s three phases, Dagon), the player's new powers (melee swing, the
## charged beam, the release, the hunt, the tentacle that lashes by itself), room shapes (closets
## and hallways), and the readability of the floor banner.

const F := preload("res://tests/lib/fixtures.gd")

const DUMMY := {"id": "t_dummy", "behaviour": "chase", "hp": 500.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}


func _sim(items: Array, defs: Array = [DUMMY], seed := "V13SEEDS") -> CoreSim:
	var typed: Array[ItemDef] = []
	typed.assign(items)
	return CoreSim.new({"seed": seed, "items": typed, "enemy_defs": defs, "wave_sizes": [0], "god_mode": true})


# ---------------------------------------------------------------- shot forms and volleys
func test_wall_has_one_gap_and_flies_one_way() -> void:
	var s := _sim([])
	var e := s._add_enemy(0, F.at(300, 0))
	s._enemy_fire(e, {"form": "wall", "count": 11, "gap": 3, "spacing": 24.0, "speed": 90.0, "shape": "card"}, s.player_pos - s.enemies.pos[e])
	eq(s.eshots.count, 8, "eleven places, a gap of three: eight shots")
	var dir: Vector2 = s.eshots.vel[0].normalized()
	for i in s.eshots.count:
		check(s.eshots.vel[i].normalized().distance_to(dir) < 0.001, "a wall flies one way")
	# The shots stand in one line across the aim; the gap is the one hole wider than the spacing.
	var ys := []
	for i in s.eshots.count:
		ys.append(s.eshots.pos[i].y)
	ys.sort()
	var holes := 0
	for k in ys.size() - 1:
		if ys[k + 1] - ys[k] > 30.0:
			holes += 1
	eq(holes, 1, "exactly one way through")


func test_closing_ring_surrounds_the_player_and_flies_in() -> void:
	var s := _sim([])
	var e := s._add_enemy(0, F.at(300, 0))
	s._enemy_fire(e, {"form": "close", "count": 20, "gap": 4, "ring": 150.0, "speed": 60.0, "shape": "circle"}, s.player_pos - s.enemies.pos[e])
	check(s.eshots.count > 8 and s.eshots.count <= 16, "a ring with a gap of four (%d shots; spots in walls skipped)" % s.eshots.count)
	for i in s.eshots.count:
		var to_player: Vector2 = (s.player_pos - s.eshots.pos[i]).normalized()
		check(absf(s.eshots.pos[i].distance_to(s.player_pos) - 150.0) < 1.0, "on the ring round the player")
		check(s.eshots.vel[i].normalized().dot(to_player) > 0.99, "flying in")


func test_a_closing_ring_in_a_corner_still_has_its_gap() -> void:
	# agy's review: a gap drawn on places the wall already took left no way out.
	for seed in ["CORNER01", "CORNER02", "CORNER03", "CORNER04", "CORNER05"]:
		var s := _sim([], [DUMMY], seed)
		s.player_pos = Vector2(RoomLayout.INNER.position) + Vector2(40, 40)
		var e := s._add_enemy(0, F.at(200, 100))
		var shot := {"form": "close", "count": 20, "gap": 4, "ring": 150.0, "speed": 60.0, "shape": "circle"}
		var open := 0
		for k in 20:
			var a := (s.player_pos - s.enemies.pos[e]).angle() + PI + TAU * k / 20.0
			if s.room.is_open(s.player_pos + Vector2.RIGHT.rotated(a) * 150.0):
				open += 1
		s._enemy_fire(e, shot, s.player_pos - s.enemies.pos[e])
		check(s.eshots.count <= open - 4 + 1, "%s: a gap of four on open floor (%d shots of %d open places)" % [seed, s.eshots.count, open])


func test_volleys_turn_and_stop_when_the_thrower_is_freed() -> void:
	var s := _sim([])
	var e := s._add_enemy(0, F.at(200, 0))
	var spiral := {"count": 4, "spread": 270.0, "speed": 80.0, "shape": "circle", "volleys": 5, "volley_gap": 0.1, "turn": 15.0}
	s._enemy_fire(e, spiral, s.player_pos - s.enemies.pos[e])
	eq(s.eshots.count, 4, "the first volley at once")
	for t in 40:
		s.step(Vector2.ZERO, -1)
	eq(s.eshots.count, 20, "then four more, a tenth of a second apart")
	var s2 := _sim([])
	var e2 := s2._add_enemy(0, F.at(200, 0))
	# A colleague far behind keeps the room going (a cleared room clears every shot anyway).
	s2._add_enemy(0, F.at(-400, 150))
	s2._enemy_fire(e2, spiral, s2.player_pos - s2.enemies.pos[e2])
	s2.enemies.hp[e2] = 0.0
	s2.damage_enemy(e2, 10.0, 0)
	for t in 40:
		s2.step(Vector2.ZERO, -1)
	eq(s2.eshots.count, 4, "a freed thrower throws no more volleys")


# ---------------------------------------------------------------- C.T.H.U.L.H.U. and Dagon
func test_cthulhu_has_three_phases_with_their_own_patterns() -> void:
	var pack := ThemePack.open("b_helpdesk")
	eq(pack.errors.size(), 0, "theme data has no errors: %s" % str(pack.errors))
	var defs := pack.enemy_defs()
	var def: Dictionary = {}
	for d in defs:
		if d.get("id") == "boss_cthulhu":
			def = d
	var phases: Array = def["pattern"]["phases"]
	eq(phases.size(), 3, "three phases")
	var forms := []
	for ph in phases:
		var f := {}
		for m in ph["moves"]:
			var at: Dictionary = def["attacks"][int(m)]
			f[str(at.get("form", "fan")) + ("+volleys" if int(at.get("volleys", 1)) > 1 else "")] = true
		forms.append(f)
	check(forms[0].has("fan+volleys"), "phase 1 spirals: %s" % str(forms[0].keys()))
	check(forms[1].has("wall+volleys"), "phase 2 sends walls with a gap: %s" % str(forms[1].keys()))
	check(forms[2].has("close+volleys"), "phase 3 closes rings round you: %s" % str(forms[2].keys()))
	for k in 3:
		for j in range(k + 1, 3):
			check(phases[k]["moves"] != phases[j]["moves"], "phases %d and %d differ" % [k + 1, j + 1])


func test_cthulhu_plays_its_phases_in_a_fight() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var defs := pack.enemy_defs()
	var t := -1
	for k in defs.size():
		if defs[k].get("id") == "boss_cthulhu":
			t = k
	var s := CoreSim.new({"seed": "CTHULHU3", "items": [] as Array[ItemDef], "enemy_defs": defs, "wave_sizes": [0], "god_mode": true})
	var e := s._add_enemy(t, F.at(0, -120), 1.0, true)
	s.enemies.rank[e] = 2
	var seen := {}
	for frac in [1.0, 0.5, 0.2]:
		s.enemies.hp[e] = s.enemies.max_hp[e] * frac
		for tick in 60 * 12:
			s.step(Vector2.ZERO, -1)
			for ev in s.ev_tells:
				seen["%d:%s" % [int(s.enemies.pat_phase[e]), str(s.enemies.mv_attack[e])]] = true
		check(s.eshots.count >= 0 and s.check_invariants().is_empty(), "invariants hold in phase at %.0f %%" % (frac * 100))
	var phases := {}
	for k in seen:
		phases[k.split(":")[0]] = true
	eq(phases.size(), 3, "it acted in all three phases: %s" % str(seen.keys()))


func test_dagon_throws_fish() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var dagon: Dictionary = {}
	for d in pack.enemy_defs():
		if d.get("id") == "de_dagon":
			dagon = d
	check(not dagon.is_empty(), "Dagon is a colleague of the theme")
	var shapes := {}
	for a in dagon.get("attacks", []):
		shapes[str(a.get("shape", ""))] = true
	check(shapes.has("arrow"), "Dagon throws arrow-family shots")
	var looks: Dictionary = pack.meta.get("enemyShotLooks", {})
	eq(str(looks.get("de_dagon", {}).get("arrow", "")), "fish", "drawn as fish")
	check(ResourceLoader.exists(pack.dir + "projectiles/e-fish.png"), "the fish sprite exists")
	check(ResourceLoader.exists(pack.dir + str(dagon.get("sprite", ""))), "Dagon has a sprite")
	var in_floors := 0
	for band in pack.floor_config({}).get("floors", []):
		if (band.get("types", []) as Array).has(pack.enemy_defs().find(dagon)):
			in_floors += 1
	check(in_floors >= 3, "Dagon walks the upper floors (%d bands)" % in_floors)
	check(pack.count_keys("BARK_DE_DAGON_") >= 5, "Dagon speaks the mythos")


func test_every_shot_look_keeps_its_family() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var shots: Dictionary = pack.meta.get("enemyShots", {})
	var looks: Dictionary = pack.meta.get("enemyShotLooks", {})
	var ids := {}
	for d in pack.enemy_defs():
		ids[str(d.get("id"))] = true
	for id in looks:
		check(ids.has(id), "a look for a known colleague (%s)" % id)
		for shape in looks[id]:
			check(shape in EnemyShotPool.SHAPES, "%s: %s is a Core shape" % [id, shape])
			var look := str(looks[id][shape])
			check(shots.has(look) and ResourceLoader.exists(pack.dir + str(shots[look]["sprite"])), "%s: the look %s is drawn" % [id, look])
	check(looks.size() >= 20, "most colleagues throw something of their own (%d)" % looks.size())


func test_eldritch_speech_is_the_mythos() -> void:
	var text: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://themes/b_helpdesk/text.json"))
	var syl: Array = []
	for group in text.values():
		if group is Dictionary and group.has("ELDRITCH_SYL"):
			syl = group["ELDRITCH_SYL"]
	var n := syl.size()
	var mythos := 0
	for k in n:
		var w := str(syl[k].get("en", ""))
		if "'" in w or w in ["fhtagn", "Cthulhu", "Iä", "Dagon", "ygnaiih", "thflthkh'ngha", "uaaah", "ehye", "hupadgh"] or "-" in w:
			mythos += 1
	check(n >= 20 and mythos * 10 >= n * 8, "the drift syllables are the mythos's (%d of %d)" % [mythos, n])


# ---------------------------------------------------------------- the player's powers
func _item(d: Dictionary) -> ItemDef:
	d["id"] = d.get("id", "t_item")
	return ItemDef.from_dict(d)


func test_swing_hits_close_and_shoots_far() -> void:
	var sw := _item({"id": "t_sw", "swing": {"reach": 70.0, "arc": 120.0, "damage": 2.0, "knockback": 30.0, "deflect": 1.0, "rate": 1.0}})
	var s := _sim([sw])
	var e := s._add_enemy(0, F.at(50, 0))
	var hp0: float = s.enemies.hp[e]
	var d0: float = s.enemies.pos[e].distance_to(s.player_pos)
	s.step(Vector2.ZERO, 0)
	eq(s.ev_swings.size(), 1, "a colleague in reach: a swing")
	eq(s.proj.count, 0, "no shot thrown")
	check(s.enemies.hp[e] < hp0, "the swing hurts")
	check(s.enemies.pos[e].distance_to(s.player_pos) > d0 + 10.0, "and knocks back")
	var s2 := _sim([sw])
	s2._add_enemy(0, F.at(300, 0))
	s2.step(Vector2.ZERO, 0)
	eq(s2.ev_swings.size(), 0, "nothing in reach: no swing")
	check(s2.proj.count > 0, "a shot instead")
	var s3 := _sim([sw])
	s3._add_enemy(0, F.at(-300, 0))
	s3.eshots.add(s3.player_pos + Vector2(40, 0), Vector2(-50, 0), 0)
	s3.step(Vector2.ZERO, 0)
	eq(s3.ev_swings.size(), 1, "an enemy shot in reach is swung at")
	eq(s3.eshots.count, 0, "and batted away")


func test_beam_charges_then_burns_along_the_aim() -> void:
	var bm := _item({"id": "t_bm", "beam": {"charge": 1.0, "length": 600.0, "width": 30.0, "time": 0.5, "damage": 10.0}})
	var s := _sim([bm])
	var e := s._add_enemy(0, F.at(400, 0))
	var started := -1
	for t in 70:
		s.step(Vector2.ZERO, 0)
		if s.ev_beam and started < 0:
			started = t
	check(started >= 55 and started <= 62, "the beam fires after a second of firing (tick %d)" % started)
	var hp0: float = s.enemies.hp[e]
	for t in 20:
		s.step(Vector2.ZERO, 0)
	check(s.enemies.hp[e] < hp0 - 1.0, "it burns the colleague on its line")
	var s2 := _sim([bm])
	s2._add_enemy(0, F.at(400, 0))
	for t in 120:
		s2.step(Vector2.ZERO, -1)
	eq(s2.beam_charge, 0.0, "it fills only while the player fires")


func test_release_throws_blade_waves() -> void:
	var rel := _item({"id": "t_rel", "type": "active", "active": {"effect": "release", "seconds": 3.0, "charges": 1, "damage": 3.0, "speed": 1.0, "radius": 30}})
	var s := _sim([])
	s.active_item = rel
	s.active_charges = 1
	var e := s._add_enemy(0, F.at(200, 0))
	s.eshots.add(s.player_pos + Vector2(120, 0), Vector2(0, 0), 0)
	var hp0: float = s.enemies.hp[e]
	s.step(Vector2.ZERO, 0, false, true)
	check(s.release_left > 2.5, "the release is on")
	var max_blades := 0
	for t in 60:
		s.step(Vector2.ZERO, 0)
		max_blades = maxi(max_blades, s.blades.size())
	check(max_blades >= 1, "every few shots a blade wave goes out")
	check(s.enemies.hp[e] < hp0, "the blades cut the colleague")
	var left := 0
	for i in s.eshots.count:
		if s.eshots.dead[i] == 0:
			left += 1
	eq(left, 0, "and the enemy shot in their path")


func test_hunt_streak_raises_damage_until_a_hit() -> void:
	var hunt := _item({"id": "t_hunt", "hunt": {"per_kill": 0.1, "max": 0.3, "window": 3.0}})
	var s := _sim([hunt])
	s._add_enemy(0, F.at(-400, 150))
	var base := s.hit_damage()
	for k in 5:
		var e := s._add_enemy(0, F.at(100 + 30 * k, 0))
		s.damage_enemy(e, 100000.0, 0)
		s.step(Vector2.ZERO, -1)
	check(absf(s.hit_damage() - base * 1.3) < 0.001, "five quick catches: +30 %% at most (%.2f vs %.2f)" % [s.hit_damage(), base])
	s.god_mode = false
	s.player_iframes = 0.0
	s._hurt_player(1.0)
	check(absf(s.hit_damage() - base) < 0.001, "a hit ends the streak")


func test_tentacle_lashes_out_by_itself() -> void:
	var def := DUMMY.duplicate(true)
	def["attacks"] = [{"kind": "dash", "windup": 1.0, "interval": 0.5, "delay": 0.0, "speed": 400.0, "time": 0.3}]
	var arm := _item({"id": "t_arm", "lash": {"reach": 170.0, "cooldown": 1.0, "hold": 0.9, "pull": 0.7, "damage": 1.5, "auto": 2.0}})
	var s := _sim([arm], [def])
	s._add_enemy(0, F.at(-130, 0))
	var lashed := false
	for t in 120:
		s.step(Vector2.ZERO, -1)
		if not s.ev_lash.is_empty():
			lashed = true
			break
	check(lashed, "a colleague winding up behind the player is lashed without a button")
	var pack := ThemePack.open("b_helpdesk")
	check(pack.item("b_tentakelarm").lash.has("auto"), "the Tentacle Arm lashes by itself")
	check(pack.string_keys.has("ITEM_B_TENTAKELARM_ACTS"), "and says so: 'It lashes out.'")


func test_new_items_validate() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for id in ["b_telescoopwijzer", "b_beamer", "b_briefopener", "b_jachtakte", "b_jagershoed", "b_de_headhunter"]:
		var it := pack.item(id)
		check(it != null, "%s loads" % id)
	check(not pack.item("b_telescoopwijzer").swing.is_empty(), "the pointer swings")
	check(not pack.item("b_vijfkilotoetsenbord").swing.is_empty(), "the sysadmin's keyboard swings (the melee character)")
	check(not pack.item("b_beamer").beam.is_empty(), "the beamer beams")
	eq(str(pack.item("b_briefopener").active.get("effect", "")), "release", "the letter opener releases")
	var hunters := 0
	for it in pack.items:
		if "set:hunter" in it.tags:
			hunters += 1
	check(hunters >= 3, "a hunter line of three (%d)" % hunters)


# ---------------------------------------------------------------- room shapes
func _shaped(shape: String, mask: int, seed := 7) -> RoomLayout:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	return RoomLayout.generate(rng, 3, 2, [6], [], {"shape": shape, "door_mask": mask, "screens": 2, "terminal": true, "types": [0, 1]})


func test_closets_and_halls_keep_every_door_reachable() -> void:
	for shape in RoomLayout.SHAPES:
		for mask in [15, 5, 10, 3, 12, 9, 6, 1, 8]:
			for seed in 6:
				var r := _shaped(shape, mask, seed)
				check(not r.wall_blocks.is_empty(), "%s %d: inner walls" % [shape, mask])
				check(r._doors_reachable(), "%s %d/%d: every door reachable" % [shape, mask, seed])
				for d in 4:
					if r.has_door(d):
						var at := r.door_approach(d)
						check(r.is_open(at), "%s %d: the way in by door %d is open" % [shape, mask, d])
				for wave in r.waves:
					for en in wave:
						check(r.is_open(Vector2(en[1])), "%s %d/%d: colleagues spawn on the floor, not in a wall (%s)" % [shape, mask, seed, str(en[1])])
				if r.terminal >= 0:
					check(r.open_rect.encloses(r.obstacles[r.terminal]), "%s: the terminal stands in the room" % shape)


func test_closet_is_small_and_hall_is_a_band() -> void:
	var closet := _shaped("closet", 15)
	var hall := _shaped("hall", 10)
	var hall_v := _shaped("hall", 5)
	var inner := float(RoomLayout.INNER.get_area())
	var open_c := 0.0
	for b in closet.wall_blocks:
		open_c += b.get_area()
	check(open_c > inner * 0.5, "a closet walls off more than half the room")
	check(hall.open_rect.size.x == RoomLayout.INNER.size.x and hall.open_rect.size.y < 200, "a hall with side doors runs left to right")
	check(hall_v.open_rect.size.y == RoomLayout.INNER.size.y and hall_v.open_rect.size.x < 200, "a hall with only top and bottom doors runs up")


func test_floors_have_some_shaped_rooms_seeded() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var counts := {}
	var digests := []
	for k in 2:
		var s := CoreSim.new({"seed": "ROOMSHAP", "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(), "wave_sizes": [12],
			"room_templates": pack.room_templates, "band_templates": pack.band_templates, "god_mode": true, "floor": true, "item_pool": pack.base_items(),
			"floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}), "levels": pack.level_config()})
		var shapes := []
		for f in 4:
			if f > 0:
				s.start_floor(f)
			for r in s.floor.rooms:
				shapes.append(r.layout.shape)
				counts[r.layout.shape] = int(counts.get(r.layout.shape, 0)) + 1
		digests.append(shapes)
	eq(digests[0], digests[1], "the same seed gives the same room shapes (rule 5)")
	check(int(counts.get("closet", 0)) + int(counts.get("hall", 0)) > 0, "four floors have closets or halls: %s" % str(counts))


# ---------------------------------------------------------------- readability
func test_banner_lines_do_not_overlap_and_the_intercom_is_rare() -> void:
	var hud := preload("res://game/hud.gd")
	check(hud.BANNER_LINE >= 10.0, "banner lines a full plate apart")
	check(hud.BANNER_MAX_LINES <= 4, "at most four banner lines")
	var main := preload("res://game/main.gd")
	check(main.PA_GAP.x >= 120.0, "the intercom speaks at most every two minutes")
	check(main.SFX_DEFAULT <= 5, "sounds start softer than the v0.12 default")
