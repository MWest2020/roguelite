extends TestCase
## v0.9 (Mark's answers of 14 Dec 2026): the spawners from floor 4 (#61), the three characters
## (#51), the end of the run with Overwerk by choice (#40), the texts (#5 Mulder, #21 Snorkast,
## #22 Smelly Cat, #38 the fridge note, #41 petty cash, #60 the name, #69 the HR card) and the
## developer text panel (#66).

const FLOORS := preload("res://tests/unit/test_floor.gd")


func _zwam(pack: ThemePack) -> int:
	for k in pack.enemy_defs().size():
		if pack.enemy_defs()[k].get("id", "") == "de_zwam":
			return k
	return -1


## Floors 1-3 have no spawners; from floor 4 a share of the ordinary rooms does, with a thinner wave.
func test_spawners_from_floor_four() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var z := _zwam(pack)
	check(z >= pack.ordinary_enemy_types(), "De Zwam stands after the ordinary types (the goldens' indices stay)")
	check(pack.enemy_defs()[z].get("speed", 1) == 0, "De Zwam never walks")
	var rooms_with := 0
	var rooms_4plus := 0
	for k in 6:
		var s := FLOORS.floor_sim(RngStreams.code_from_entropy(9000 + k))
		for f in 8:
			if f > 0:
				s.start_floor(f)
			for r in s.floor.rooms:
				var has := false
				for w in r.layout.waves:
					for e in w:
						if int(e[0]) == z:
							has = true
				eq(has, r.spawners, "floor %d room %d: the flag matches the wave" % [f + 1, r.id])
				if f < 3:
					check(not has, "floor %d has no spawner" % (f + 1))
				elif r.kind == "normal" and r.elite < 0 and not r.congregation:
					rooms_4plus += 1
					if has:
						rooms_with += 1
						check(r.layout.waves[0].size() >= 2, "a spawner room keeps at least one colleague")
	check(rooms_4plus > 0 and rooms_with * 5 >= rooms_4plus, "from floor 4 at least a fifth of the rooms have spawners (%d of %d)" % [rooms_with, rooms_4plus])


## A spawner calls the floor's own colleagues and stays where it stands.
func test_spawner_calls_the_floor() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var z := _zwam(pack)
	var s := FLOORS.floor_sim("SPAWN009")
	s.start_floor(4)
	s.enemies.clear()
	var at := Vector2(RoomLayout.PLAYER_START) + Vector2(260, -60)
	var e := s._add_enemy(z, at)
	var types: Array = s.band.get("types", [])
	for t in 60 * 12:
		s.step(Vector2.ZERO, -1)
	check(s.enemies.pos[e].distance_to(at) < 0.5, "the spawner did not move")
	var called := 0
	for o in s.enemies.count:
		if s.enemies.alive[o] != 0 and o != e:
			check(s.enemies.summoned[o] == 1, "a called colleague is marked summoned (no xp, no money)")
			check(s.enemies.type[o] in types, "a called colleague is one of the floor's types")
			called += 1
	check(called >= 2 and called <= 5, "in 12 s it called 2-5 colleagues (got %d)" % called)


## Three characters: as now, faster, and the heavy one in melee (v0.15: a fourth, Vera, test_v15).
func test_three_characters() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var list: Array = pack.meta.get("characters", {}).get("list", [])
	eq(list.size(), 4, "four playable characters (v0.15: Vera)")
	var sims := []
	for c in list:
		for key in ["name", "desc"]:
			check(str(c[key]) in pack.string_keys, "%s has its %s string" % [c["id"], key])
		var start: Array[ItemDef] = []
		for id in c.get("start", []):
			var it := pack.item(str(id))
			check(it != null, "%s's start item %s exists" % [c["id"], id])
			start.append(it)
		sims.append(CoreSim.new({"seed": "CHARS001", "items": start, "enemy_defs": pack.enemy_defs(), "wave_sizes": [0],
			"god_mode": true, "levels": pack.level_config(), "character_stats": c.get("stats", {})}))
	var one: CoreSim = sims[0]
	var fast: CoreSim = sims[1]
	var heavy: CoreSim = sims[2]
	# v0.16b (Mark, 23 Dec 2026: "Mike should have the stress ball as beginning item"): the Stress Ball, no card.
	check(one.items.any(func(it): return it.id == "b_stressbal") and one.active_item == null, "the first starts with the stress ball")
	check(fast.stats.get_stat("moveSpeed") > one.stats.get_stat("moveSpeed") * 1.15, "the Hotdesker is faster")
	check(list[1].get("random_active", false) and not list[0].get("random_active", false), "the random start item belongs to the second")
	check(heavy.stats.get_stat("moveSpeed") < one.stats.get_stat("moveSpeed"), "the Sysadmin is slower")
	check(heavy.stats.get_stat("health") > one.stats.get_stat("health"), "the Sysadmin has more uptime")
	check(heavy.stats.get_stat("range") <= 120.0, "the Sysadmin hits up close (range %.0f)" % heavy.stats.get_stat("range"))
	# The start pool is never offered.
	var kb := pack.item("b_vijfkilotoetsenbord")
	check(kb != null and Array(kb.pools) == ["start"], "the five-kilo keyboard is a start item")
	var s := FLOORS.floor_sim("CHARS002")
	for pool in s.floor_pools():
		check(not pool.has(kb), "a start item is never offered on a floor")


## The last floor's lift waits for the game: no next floor until it lets go.
func test_exit_hold() -> void:
	var s := FLOORS.floor_sim("EXITHOLD")
	s.exit_hold = s.floor_index
	var p := CoreSim.Pickup.new()
	p.kind = "exit"
	p.pos = s.player_pos
	s.pickups.append(p)
	s.step(Vector2.ZERO, -1)
	check(s.ev_exit_held, "the held exit says so")
	eq(s.floor_index, 0, "still on the same floor")
	s.exit_hold = -1
	for t in 3:
		s.step(Vector2.ZERO, -1)
	eq(s.floor_index, 1, "let go: the next floor")


func test_v09_texts() -> void:
	var pack := ThemePack.open("b_helpdesk")
	StringTables.install("res://game/i18n/ui.csv")
	for loc in ["nl", "en"]:
		TranslationServer.set_locale(loc)
		eq(tr("ITEM_B_SNORKAST_NAME"), "MeinKraft", "%s: the familiar is MeinKraft again (#21, Mark 14 Dec: \"Meinkraft. Geen haast\")" % loc)
		check(tr("UI_AI_BILL") != "UI_AI_BILL", "%s: the slip names the AI bill" % loc)
		for key in ["UI_HINT_MOUSE", "UI_HINT_CLASSIC"]:
			check(not tr(key).contains("F3") and not tr(key).contains("I/Y"), "%s: %s shows no test keys" % [loc, key])
		check(tr("UI_HINT_TOUCH").contains("UPTIME"), "%s: the touch hint is whole (commas quoted)" % loc)
		eq(tr("ENEMY_BOSS_KATER"), "Smelly Cat", "%s: Smelly Cat keeps its name (#22)" % loc)
		eq(tr("THEME_NAME"), "Have You Tried Turning It On and Off Again?", "%s: the game's name (#60)" % loc)
		check(tr("ITEM_B_MULDER_FLAVOR").to_lower().contains("plafond") or tr("ITEM_B_MULDER_FLAVOR").to_lower().contains("ceiling"), "%s: Mulder is stuck in the ceiling (#5)" % loc)
		check(tr("UI_BUDGET_LABEL").to_lower().contains("petty") or tr("UI_BUDGET_LABEL").contains("$$$"), "%s: the money is petty cash (#41)" % loc)
	TranslationServer.set_locale("en")
	var fridge := pack.count_keys("NOTE_FRIDGE_")
	var found := false
	for k in fridge:
		found = found or tr("NOTE_FRIDGE_%d" % k).contains("BREAST MILK")
	check(found, "the fridge note of #38 is in")
	var n := pack.count_keys("HRCARD_SETUP_")
	check(n >= 8, "HR has at least eight two-beat cards (#69)")
	eq(pack.count_keys("HRCARD_PUNCH_"), n, "every HR setup has its punch")
	var ach := false
	for a in pack.achievements:
		if a["id"] == "h_overtime":
			ach = a.get("counter") == "runs_won" and int(a.get("goal", 0)) == 1
	check(ach, "the Overtime achievement comes with the first finish (#40)")


## The developer text panel changes a line at once and exports it as a patch.
func test_dev_text_panel() -> void:
	var pack := ThemePack.open("b_helpdesk")
	TranslationServer.set_locale("en")
	var before := tr("ITEM_B_MULDER_NAME")
	var panel := DevTextPanel.new()
	panel.keys = pack.string_keys
	check(panel.search("mulder").has("ITEM_B_MULDER_NAME"), "search finds a key")
	panel.set_text("ITEM_B_MULDER_NAME", "en", "Mulder II")
	eq(tr("ITEM_B_MULDER_NAME"), "Mulder II", "the change shows at once")
	var path := panel.export_patch()
	var d = JSON.parse_string(FileAccess.get_file_as_string(DevTextPanel.PATCH))
	check(not path.is_empty() and d is Dictionary, "the patch is written")
	var ch: Array = d.get("changes", []) if d is Dictionary else []
	check(ch.any(func(c): return c["key"] == "ITEM_B_MULDER_NAME" and c["old"] == before and c["new"] == "Mulder II"), "the patch holds old and new")
	StringTables.override("ITEM_B_MULDER_NAME", "en", before)
	DirAccess.remove_absolute(DevTextPanel.OVERRIDES)
	DirAccess.remove_absolute(DevTextPanel.PATCH)
	panel.free()


## #20 (Mark: "8 richtingen, ook beter op mobiel"): the mouse and the touch aim stick both snap to
## the nearest of eight directions, like the arrows and the right stick.
func test_aim_snaps_to_eight_directions() -> void:
	var game := preload("res://game/main.gd")
	for deg in [0, 20, 25, 70, 100, 180, 200, 250, 290, 340]:
		var v := Vector2.RIGHT.rotated(deg_to_rad(deg)) * 100.0
		var want := posmod(roundi(deg / 45.0), 8)
		eq(game.read_controls("mouse", Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, true, v)[1], want, "mouse at %d degrees aims %d" % [deg, want])
		# Touch: main.gd passes the aim stick as the stick vector (normalised).
		eq(game.read_controls("mouse", Vector2.ZERO, Vector2.ZERO, v.normalized(), false, Vector2.ZERO)[1], want, "touch at %d degrees aims %d" % [deg, want])


## v0.9.1 (the pitch build): the AI bill line makes the slip 31 px tall in play only. Under the
## first screen, the options, the menu and the end-of-run card it keeps its one-line height, and
## the touch options zone follows the slip: a tap on the bill line opens the options in play, and
## the same spot is the panel or the room again when the slip is short.
func test_bill_line_layout() -> void:
	var touch := preload("res://game/touch_controls.gd")
	eq(touch.zone_at(Vector2(420, 10)), "options", "petty cash opens the options")
	eq(touch.zone_at(Vector2(420, 28), 32.0), "options", "with the bill line, a tap on it opens the options")
	check(touch.zone_at(Vector2(420, 28)) != "options", "with a one-line slip that spot is not the slip")
	check(touch.zone_at(Vector2(420, 40), 32.0) != "options", "below the slip is play again")
	eq(touch.zone_at(Vector2(60, 10), 32.0), "menu", "the left of the band stays the menu")
	eq(touch.zone_at(Vector2(300, 28), 32.0), "aim", "left of the slip, under the band, aims")
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "BILLLINE", "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	await tree.physics_frame
	var hud = main._hud
	var at := Vector2(420, 28)
	check(hud.sim.token_rate > 0.0, "the game's floors bill the AI")
	check(hud.waiting, "the first screen waits")
	eq(hud._slip_height(), 21.0, "under the first screen the slip has one line")
	check(not main._in_options_zone(_tap(at)), "under the first screen the bill line's spot is not the slip")
	hud.waiting = false
	eq(hud._slip_height(), 31.0, "in play the slip shows the AI bill line")
	check(main._in_options_zone(_tap(at)), "in play a tap on the AI bill line is the options zone")
	eq(main._touch.slip_bottom_fn.call(), 32.0, "the touch sticks see the same slip")
	hud.options_open = true
	eq(hud._slip_height(), 21.0, "under the options the slip has one line")
	check(not main._in_options_zone(_tap(at)), "under the options that spot is the panel")
	hud.options_open = false
	hud.menu_page = 0
	eq(hud._slip_height(), 21.0, "under the menu the slip has one line")
	hud.menu_page = -1
	hud.shift_over(true)
	eq(hud._slip_height(), 21.0, "under the end-of-run card the slip has one line")
	main.queue_free()
	await tree.process_frame


static func _tap(p: Vector2) -> InputEventScreenTouch:
	var t := InputEventScreenTouch.new()
	t.position = p
	t.pressed = true
	return t
