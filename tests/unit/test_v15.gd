extends TestCase
## v0.15 part 1 (docs/design/v0.15 topic 2; Mark's mail of 17 Dec 2026 on the design sheets): the
## four characters with names, roles, personalities and their own lines, Vera as the fourth, and
## the four starting kits: Mike's classic arc, Jonathan's Desk Hop (a dash through colleagues),
## Hank's slam all round him with a shockwave every third, Vera's Patch Cable (a whip that pulls
## one colleague in; the hit chains on).

const F := preload("res://tests/lib/fixtures.gd")

const DUMMY := {"id": "t_dummy", "behaviour": "chase", "hp": 500.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}


func _sim(items: Array, seed := "V15KITSS") -> CoreSim:
	var typed: Array[ItemDef] = []
	typed.assign(items)
	return CoreSim.new({"seed": seed, "items": typed, "enemy_defs": [DUMMY], "wave_sizes": [0], "god_mode": true})


func _item(d: Dictionary) -> ItemDef:
	d["id"] = d.get("id", "t_item")
	return ItemDef.from_dict(d)


func _pack_item(id: String) -> ItemDef:
	return ThemePack.open("b_helpdesk").item(id)


# ---------------------------------------------------------------- the four characters
func test_four_characters_with_names_roles_portraits_and_lines() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var list: Array = pack.meta.get("characters", {}).get("list", [])
	eq(list.map(func(c): return c["id"]), ["eerstelijns", "hotdesker", "sysadmin", "vera"], "Mike, Jonathan, Hank and Vera, in that order")
	var names := {"eerstelijns": "Mike", "hotdesker": "Jonathan", "sysadmin": "Hank", "vera": "Vera"}
	for c in list:
		for key in ["name", "role", "desc"]:
			check(str(c.get(key, "")) in pack.string_keys, "%s has its %s string" % [c["id"], key])
		check(ResourceLoader.exists(pack.dir + str(c.get("sprite", ""))), "%s has a walk strip" % c["id"])
		check(ResourceLoader.exists(pack.dir + str(c.get("portrait", ""))), "%s has a portrait" % c["id"])
		var prefix := str(c.get("lines", ""))
		for kind in ["START_", "HURT_", "BOSS_", "SENIOR_"]:
			check(pack.count_keys(prefix + kind) >= 2, "%s has at least two %s lines" % [c["id"], kind])
		var t := pack.texture(str(c["portrait"]))
		check(t != null and t.get_width() == 48 and t.get_height() == 64, "%s's portrait is 48x64" % c["id"])
	TranslationServer.set_locale("en")
	for c in list:
		eq(tr(str(c["name"])), names[c["id"]], "%s is called %s" % [c["id"], names[c["id"]]])
	eq(tr("CHAR_HOTDESKER_ROLE"), "The Hotdesker", "Jonathan is the Hotdesker (question 2, the default)")
	eq(tr("CHAR_VERA_ROLE"), "The Network Engineer", "Vera is the network engineer")


func test_vera_is_on_the_pick_screen_and_key_4_picks_her() -> void:
	var menu = preload("res://game/title_menu.gd").new()
	menu.pack = ThemePack.open("b_helpdesk")
	menu.characters = menu.pack.meta["characters"]["list"]
	eq(menu.characters.size(), 4, "the pick screen lists four")
	check(menu._portrait(menu.characters[3]) != null, "with Vera's portrait")
	menu.free()
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "PICKVERA", "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	await tree.physics_frame
	var key := InputEventKey.new()
	key.keycode = KEY_4
	key.pressed = true
	main._unhandled_input(key)
	eq(main.character, 3, "4 picks the fourth character")
	eq(str(main.current_character().get("id")), "vera", "Vera")
	main.queue_free()
	await tree.physics_frame


func test_vera_starts_with_the_patch_cable_and_her_stats() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var list: Array = pack.meta["characters"]["list"]
	var mike: Dictionary = list[0]
	var vera: Dictionary = list[3]
	eq(vera["start"], ["b_patchkabel"], "Vera starts with the Patch Cable")
	var start: Array[ItemDef] = [pack.item("b_patchkabel")]
	var s := CoreSim.new({"seed": "VERASTAT", "items": start, "enemy_defs": pack.enemy_defs(), "wave_sizes": [0],
		"god_mode": true, "levels": pack.level_config(), "character_stats": vera["stats"]})
	var m := CoreSim.new({"seed": "VERASTAT", "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(), "wave_sizes": [0],
		"god_mode": true, "levels": pack.level_config(), "character_stats": mike["stats"]})
	# v0.16c (Mark, 24 Dec 2026: "Vera 3 hartjes"): +1 on the base, so 6 half-hearts after the start's -1.
	check(s.stats.get_stat("health") > m.stats.get_stat("health"), "+1 health")
	eq(s.stats.get_stat("health"), 6.0, "Vera's health is three hearts")
	eq(s.player_hp, 6.0, "and the run starts her on three full hearts")
	check(s.stats.get_stat("range") > m.stats.get_stat("range"), "+ reach")
	eq(list[1]["start"], ["b_bureauhop"], "Jonathan starts with the Desk Hop")
	check(list[1].get("random_active", false), "and a random active item")
	eq(list[0]["start"], ["b_stressbal", "b_bedrade_headset"], "Mike keeps the classic swing and starts with the Stress Ball (v0.16b)")


# ---------------------------------------------------------------- Jonathan: the Desk Hop
func test_desk_hop_dashes_through_and_hurts_every_colleague_it_passes() -> void:
	var hop := _pack_item("b_bureauhop")
	check(float(hop.swing.get("dash", 0.0)) > 0.0, "the Desk Hop is a dash")
	var s := _sim([hop])
	var near := s._add_enemy(0, F.at(30, 0))
	var far := s._add_enemy(0, F.at(56, 2))
	var aside := s._add_enemy(0, F.at(30, 80))
	var hp: Array = [s.enemies.hp[near], s.enemies.hp[far], s.enemies.hp[aside]]
	var p0 := s.player_pos
	s.player_iframes = 0.0
	s.step(Vector2.ZERO, 0)
	var dash: Array = s.ev_kit.filter(func(k): return k[0] == "dash")
	eq(dash.size(), 1, "the fire button hops")
	eq(s.ev_swings.size(), 0, "no swing arc")
	check(s.player_pos.x > p0.x + 40.0, "the player went through (%.0f units)" % (s.player_pos.x - p0.x))
	check(s.enemies.hp[near] < hp[0] and s.enemies.hp[far] < hp[1], "both colleagues in the way are hurt")
	eq(s.enemies.hp[aside], hp[2], "the one off the path is not")
	check(s.player_iframes > 0.0, "untouchable for the hop")


func test_desk_hop_stops_at_a_wall() -> void:
	var s := _sim([_pack_item("b_bureauhop")])
	# Far right in the room, a colleague touching him: the hop still lands, the wall ends it.
	s.player_pos = Vector2(RoomLayout.INNER.end.x - CoreSim.PLAYER_BODY, s.player_pos.y)
	var e := s._add_enemy(0, s.player_pos + Vector2(10, 0))
	var hp0: float = s.enemies.hp[e]
	s.step(Vector2.ZERO, 0)
	eq(s.ev_kit.filter(func(k): return k[0] == "dash").size(), 1, "the hop fires")
	check(s.player_pos.x <= RoomLayout.INNER.end.x - CoreSim.PLAYER_BODY + 0.5, "never through the wall")
	check(s.enemies.hp[e] < hp0, "the colleague touching him is still hit")


func test_desk_hop_is_no_permanent_shield() -> void:
	# At any fire rate the untouchable moment is at most half the time between two hops.
	for fr in [1.0, 4.4, 12.0, 40.0]:
		var s := CoreSim.new({"seed": "V15HOPSS", "items": [_pack_item("b_bureauhop")] as Array[ItemDef], "enemy_defs": [DUMMY],
			"wave_sizes": [0], "god_mode": true, "character_stats": {"fireRate": {"mult": fr / 4.0}}})
		s._add_enemy(0, F.at(30, 0))
		s.player_iframes = 0.0
		s.step(Vector2.ZERO, 0)
		var cd := float(_pack_item("b_bureauhop").swing["rate"]) / (s.stats.get_stat("fireRate") * s._fire_tempo())
		check(s.player_iframes > 0.0 and s.player_iframes <= cd * 0.5 + 0.0001,
			"fire rate %.1f: untouchable %.3f s, hop every %.3f s" % [s.stats.get_stat("fireRate"), s.player_iframes, cd])


func test_kits_give_way_to_a_carried_weapon_and_the_super_senior() -> void:
	var chop := _item({"id": "t_chop", "swing": {"reach": 82.0, "arc": 170.0, "damage": 1.0, "rate": 1.0}})
	var s := _sim([_pack_item("b_bureauhop"), chop])
	check(not s.swing_cfg.has("dash"), "the Desk Hop with an ordinary weapon: the weapon swings")
	s._add_enemy(0, F.at(40, 30))
	s.step(Vector2.ZERO, 0)
	eq(s.ev_swings.size(), 1, "an arc, not a hop")
	var t := _sim([_pack_item("b_bureauhop")])
	t.senior_tier = 1
	t.senior_cfg = {"tiers": [{"time": 5.0, "swing": {"reach": 80, "arc": 160, "damage": 2.0, "rate": 0.9}}]}
	check(not t.cur_swing().has("dash"), "transformed, Jonathan swings the tier's big arc")
	var v := _sim([_pack_item("b_patchkabel")])
	v.senior_tier = 1
	v.senior_cfg = t.senior_cfg
	check(not v.cur_swing().has("targets"), "transformed, Vera's swing hits everyone in the arc")


# ---------------------------------------------------------------- Hank: the slam
func test_slam_is_a_circle_and_every_third_sends_a_shockwave() -> void:
	var kb := _pack_item("b_vijfkilotoetsenbord")
	eq(float(kb.swing.get("arc", 0.0)), 360.0, "the slam hits all round him")
	eq(int(kb.swing.get("shock", 0.0)), 3, "a shockwave every third slam")
	check(float(kb.swing.get("reach", 0.0)) < 60.0, "short reach")
	var s := _sim([kb])
	var behind := s._add_enemy(0, F.at(-30, 0))
	var hp_behind: float = s.enemies.hp[behind]
	var cadence := []
	var swings := 0
	for t in 400:
		s.step(Vector2.ZERO, 0)
		if not s.ev_swings.is_empty():
			swings += 1
			cadence.append(s.ev_kit.filter(func(k): return k[0] == "shock").size())
			if swings == 1:
				check(s.enemies.hp[behind] < hp_behind, "the slam hits a colleague behind him too")
		if swings >= 6:
			break
		# Keep the colleague close (no knockback drift out of reach).
		s.enemies.pos[behind] = s.player_pos + Vector2(-30, 0)
	eq(cadence, [0, 0, 1, 0, 0, 1], "the shockwave comes with every third slam")


func test_shockwave_reaches_beyond_the_slam_and_knocks_out() -> void:
	var s := _sim([_pack_item("b_vijfkilotoetsenbord")])
	s._add_enemy(0, F.at(30, 0))
	var outer := s._add_enemy(0, F.at(0, 80))
	var hp0: float = s.enemies.hp[outer]
	var d0: float = s.enemies.pos[outer].distance_to(s.player_pos)
	s._swing_count = 2
	s.step(Vector2.ZERO, 0)
	check(not s.ev_kit.filter(func(k): return k[0] == "shock").is_empty(), "the third slam sends the wave")
	check(s.enemies.hp[outer] < hp0, "the wave hurts a colleague out of the slam's reach")
	check(s.enemies.pos[outer].distance_to(s.player_pos) > d0 + 10.0, "and knocks it out")


# ---------------------------------------------------------------- Vera: the whip
func test_whip_pulls_one_colleague_in_and_the_hit_chains_to_the_next() -> void:
	var cable := _pack_item("b_patchkabel")
	eq(int(cable.swing.get("targets", 0)), 1, "the cable strikes one")
	eq(int(cable.swing.get("chain", 0)), 2, "and the hit jumps on twice")
	var s := _sim([cable])
	var first := s._add_enemy(0, F.at(100, 0))
	var second := s._add_enemy(0, F.at(118, 4))
	var third := s._add_enemy(0, F.at(150, 40))
	var fourth := s._add_enemy(0, F.at(190, 60))
	var lonely := s._add_enemy(0, F.at(-150, 0))
	var hp := {}
	for e in [first, second, third, fourth, lonely]:
		hp[e] = s.enemies.hp[e]
	var d0: float = s.enemies.pos[first].distance_to(s.player_pos)
	s.step(Vector2.ZERO, 0)
	eq(s.ev_kit.filter(func(k): return k[0] == "whip").size(), 1, "the fire button whips")
	check(s.enemies.pos[first].distance_to(s.player_pos) < d0 - 20.0, "the nearest is pulled in")
	check(s.enemies.hp[first] < hp[first], "and hurt")
	check(s.enemies.hp[second] < hp[second] and s.enemies.hp[third] < hp[third], "the hit jumps to the next, then the one after")
	eq(s.enemies.hp[fourth], hp[fourth], "and stops there (a third colleague in range is spared)")
	eq(s.ev_kit.filter(func(k): return k[0] == "chain").size(), 2, "a spark per jump")
	eq(s.enemies.hp[lonely], hp[lonely], "one far away is not hit")
	check(s.enemies.pos[second].distance_to(F.at(118, 4)) < 1.0, "the others are not pulled")


func test_whip_swats_shots_in_its_line() -> void:
	var s := _sim([_pack_item("b_patchkabel")])
	s._add_enemy(0, F.at(110, 0))
	var i: int = s.eshots.count
	s.eshots.add(s.player_pos + Vector2(60, 0), Vector2(-60, 0), 0, 1.0)
	s.step(Vector2.ZERO, 0)
	eq(s.eshots.dead[i], 1, "a shot in the cable's line is swatted")


func test_chain_stays_within_the_recursion_depth() -> void:
	var cable := _item({"id": "t_cable", "swing": {"reach": 124.0, "arc": 30.0, "damage": 1.0, "rate": 1.0, "targets": 1,
		"chain": 6, "chain_range": 60.0, "chain_damage": 0.5}})
	var s := _sim([cable])
	for k in 8:
		s._add_enemy(0, F.at(60 + k * 30, 0))
	s.step(Vector2.ZERO, 0)
	eq(s.ev_kit.filter(func(k): return k[0] == "chain").size(), ProjectileManager.MAX_DEPTH, "at most depth-3 jumps (spec §5.4)")


func test_targets_never_narrow_a_wide_weapon_carried_with_the_whip() -> void:
	var chop := _item({"id": "t_chop", "swing": {"reach": 82.0, "arc": 170.0, "damage": 1.0, "rate": 1.0}})
	var s := _sim([_pack_item("b_patchkabel"), chop])
	check(not s.swing_cfg.has("targets"), "a wide chop carried with the cable hits everyone in its arc")
	var a := s._add_enemy(0, F.at(40, -30))
	var b := s._add_enemy(0, F.at(40, 30))
	var c := s._add_enemy(0, F.at(100, 40))
	var hp := [s.enemies.hp[a], s.enemies.hp[b], s.enemies.hp[c]]
	s.step(Vector2.ZERO, 0)
	check(s.enemies.hp[a] < hp[0] and s.enemies.hp[b] < hp[1], "both in the arc are hit")
	check(s.enemies.hp[c] < hp[2], "and the cable's chain still jumps on to the next")
	var t := _sim([_pack_item("b_patchkabel")])
	eq(int(t.swing_cfg.get("targets", 0)), 1, "the cable alone strikes one")


func test_kits_are_deterministic() -> void:
	var runs := []
	for r in 2:
		var s := _sim([_pack_item("b_patchkabel")], "V15DETER")
		for k in 5:
			s._add_enemy(0, F.at(50 + k * 25, (k % 2) * 20))
		for t in 120:
			s.step(Vector2.ZERO, 0)
		var out := []
		for e in s.enemies.count:
			out.append([snappedf(s.enemies.pos[e].x, 0.01), snappedf(s.enemies.hp[e], 0.01)])
		runs.append(out)
	eq(runs[0], runs[1], "the same seed plays the same whips")
