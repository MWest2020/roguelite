extends TestCase
## v0.12 the start flow (Mark, 15 Dec 2026: "Press start. Select 1/3 save games. Choose a
## character or view achievements. Maybe have some challenges."): the save slots on disk, the
## challenges' rules, the menu's state machine and the flow through the game scene.

const ROOT := "user://test_v12_slots/"


func _clean() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(ROOT))
	for f in ["progress.cfg", "slot1.cfg", "slot2.cfg", "slot3.cfg", "settings.cfg"]:
		if FileAccess.file_exists(ROOT + f):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(ROOT + f))


func _defs() -> Array:
	return [{"id": "a", "counter": "runs_started", "goal": 2}, {"id": "b", "counter": "floor_best", "goal": 9}]


func test_slots_save_load_delete() -> void:
	_clean()
	for k in SaveSlots.COUNT:
		check(SaveSlots.summary(k, _defs(), ROOT).get("empty", false), "slot %d starts empty" % (k + 1))
	var p := Progress.open(_defs(), SaveSlots.path(1, ROOT))
	p.add("runs_started", 3)
	p.add("floor_best", 5, true)
	p.add("challenge_deadline")
	p.meta["character"] = "2"
	p.meta["last_played"] = "2026-12-15"
	p.save()
	var s := SaveSlots.summary(1, _defs(), ROOT)
	check(not s["empty"], "a saved slot is not empty")
	eq(s["runs"], 3, "runs")
	eq(s["best_floor"], 5, "best floor")
	eq(s["earned"], 1, "achievements earned")
	eq(s["total"], 2, "achievements in all")
	eq(s["character"], 2, "the slot's character")
	eq(s["last_played"], "2026-12-15", "last played")
	eq(s["challenges"], ["deadline"], "challenges done")
	check(SaveSlots.summary(0, _defs(), ROOT)["empty"] and SaveSlots.summary(2, _defs(), ROOT)["empty"], "the other slots stay empty")
	# A slot is its own file: progress in slot 2 is not in slot 1.
	var q := Progress.open(_defs(), SaveSlots.path(0, ROOT))
	eq(q.get_count("runs_started"), 0, "slot 1 does not see slot 2's runs")
	check(SaveSlots.delete(1, ROOT), "delete")
	check(SaveSlots.summary(1, _defs(), ROOT)["empty"], "a deleted slot is empty")
	check(SaveSlots.delete(1, ROOT), "deleting an empty slot is fine")
	_clean()


func test_slots_migrate_once() -> void:
	_clean()
	var settings := ROOT + "settings.cfg"
	check(not SaveSlots.migrate(ROOT, settings), "nothing to migrate without an old file")
	_clean()
	var old := Progress.open(_defs(), ROOT + SaveSlots.LEGACY)
	old.add("runs_started", 7)
	old.save()
	check(SaveSlots.migrate(ROOT, settings), "the old progress is copied")
	eq(SaveSlots.summary(0, _defs(), ROOT)["runs"], 7, "into slot 1, unchanged")
	check(FileAccess.file_exists(ROOT + SaveSlots.LEGACY), "the old file stays as a backup")
	check(not SaveSlots.migrate(ROOT, settings), "only once")
	SaveSlots.delete(0, ROOT)
	check(not SaveSlots.migrate(ROOT, settings), "a shredded slot 1 does not come back from the old file")
	check(not SaveSlots.exists(0, ROOT), "slot 1 stays empty")
	# Without the settings mark, an existing slot 1 is never overwritten.
	var mine := Progress.open(_defs(), SaveSlots.path(0, ROOT))
	mine.add("runs_started", 1)
	mine.save()
	check(not SaveSlots.migrate(ROOT, ""), "slot 1 in use: no copy")
	eq(SaveSlots.summary(0, _defs(), ROOT)["runs"], 1, "slot 1 kept its own progress")
	_clean()


func test_challenge_rules() -> void:
	# 14 Dec 2026 was a Monday.
	var monday := int(Time.get_unix_time_from_datetime_string("2026-12-14T00:00:00"))
	var sunday := int(Time.get_unix_time_from_datetime_string("2026-12-20T23:59:00"))
	var next := int(Time.get_unix_time_from_datetime_string("2026-12-21T00:00:00"))
	eq(Challenges.weekly_seed(monday), Challenges.weekly_seed(sunday), "one seed from Monday to Sunday")
	check(Challenges.weekly_seed(next) != Challenges.weekly_seed(sunday), "a new seed on the next Monday")
	eq(Challenges.weekly_seed(monday).length(), RngStreams.CODE_LENGTH, "a seed code")
	eq(Challenges.seed_for({"seed": "weekly"}, monday), Challenges.weekly_seed(monday), "weekly")
	eq(Challenges.seed_for({}, monday), "", "no seed: a fresh one")
	var st := Challenges.merge_stats({"health": {"flat": 6}, "damage": {"mult": 1.6}}, {"stats": {"health": {"mult": 0.5}, "damage": {"mult": 1.5}}})
	eq(st["health"], {"flat": 6, "mult": 0.5}, "the challenge's mult on the character's flat")
	check(is_equal_approx(float(st["damage"]["mult"]), 2.4), "mults multiply")
	var defs := [{"id": "x", "speed": 100.0, "attacks": [{"kind": "shot", "interval": 2.0}]}]
	var fast := Challenges.enemy_defs(defs, {"enemy_speed": 1.25, "enemy_attack_rate": 2.0})
	check(is_equal_approx(float(fast[0]["speed"]), 125.0), "faster feet")
	check(is_equal_approx(float(fast[0]["attacks"][0]["interval"]), 1.0), "attacks twice as often")
	eq(defs[0]["speed"], 100.0, "the theme's own list is untouched")
	eq(defs[0]["attacks"][0]["interval"], 2.0, "its attacks too")
	check(Challenges.enemy_defs(defs, {}) == defs, "no change: the same list")
	# Only intervals that are there are scaled; a boss pattern's gaps shrink the same way.
	var boss := [{"id": "b", "attacks": [{"kind": "dash"}], "pattern": {"gap": [1.0, 2.0], "phases": [{"moves": [0], "gap": [0.8, 1.6]}]}}]
	var hurried := Challenges.enemy_defs(boss, {"enemy_attack_rate": 2.0})
	check(not hurried[0]["attacks"][0].has("interval"), "no interval is made up")
	eq(hurried[0]["pattern"]["gap"], [0.5, 1.0], "the pattern's gap halves")
	eq(hurried[0]["pattern"]["phases"][0]["gap"], [0.4, 0.8], "each phase's gap halves")
	eq(boss[0]["pattern"]["phases"][0]["gap"], [0.8, 1.6], "the theme's pattern is untouched")
	eq(Challenges.seed_for({"seed": "abcdefgh"}, monday), RngStreams.normalize("ABCDEFGH"), "a lower-case code is normalised first")
	check(not Challenges.done_at({"goal_floor": 2}, 1), "on floor 2 the goal is not cleared yet")
	check(Challenges.done_at({"goal_floor": 2}, 2), "floor 3 reached: done")
	check(not Challenges.done_at({}, 9), "no challenge, never done")
	# The theme's list: five, each with its strings in both languages and a goal.
	var pack := ThemePack.open("b_helpdesk")
	var list := Challenges.list(pack.meta)
	check(list.size() >= 4 and list.size() <= 6, "a small set of challenges (%d)" % list.size())
	for c in list:
		for key in [c.get("name", ""), c.get("desc", "")]:
			check(pack.string_keys.has(str(key)), "string %s" % key)
		check(int(c.get("goal_floor", 0)) >= 1, "%s has a goal" % c.get("id"))


func test_menu_navigation() -> void:
	var m := TitleMenu.new()
	m.characters = [{"name": "A"}, {"name": "B"}, {"name": "C"}]
	m.challenges = [{"id": "one", "name": "N", "desc": "D", "goal_floor": 2}, {"id": "two", "name": "N", "desc": "D", "goal_floor": 2}]
	m.summaries = [{"empty": false, "runs": 3, "character": 1}, {"empty": true}, {"empty": true}]
	eq(m.state, TitleMenu.S.TITLE, "starts on the title")
	eq(m.title_items(), ["start", "options", "credits"] as Array[String], "no file used last: no Continue")
	m.press("left")
	eq(m.state, TitleMenu.S.TITLE, "v0.17 a key that is no ok stays on the title (it has a menu now)")
	m.title_pick = 0
	m.press("ok")
	eq(m.state, TitleMenu.S.SLOTS, "Start goes to the files")
	m.press("right")
	eq(m.slot_pick, 1, "right: the next file")
	m.press("delete")
	eq(m.state, TitleMenu.S.SLOTS, "an empty file cannot be shredded")
	m.press("left")
	m.press("delete")
	eq(m.state, TitleMenu.S.CONFIRM, "a filled one asks first")
	check(not m.confirm_yes, "the answer starts on no")
	eq(m.press("ok"), {}, "ok on no keeps it")
	eq(m.state, TitleMenu.S.SLOTS, "back to the files")
	m.press("delete")
	m.press("right")
	check(m.confirm_yes, "right: yes")
	eq(m.press("back"), {}, "back keeps it too")
	m.press("delete")
	m.press("right")
	eq(m.press("ok"), {"do": "delete", "slot": 0}, "yes and ok: shred file 1")
	eq(m.press("ok"), {"do": "slot", "slot": 0}, "ok opens a file")
	m.opened(0, {"empty": false, "character": 2})
	eq(m.state, TitleMenu.S.MENU, "then the main menu")
	eq(m.char_pick, 2, "with the file's character")
	eq(m.press("ok"), {}, "play")
	eq(m.state, TitleMenu.S.CHARS, "goes to the characters")
	m.press("right")
	eq(m.char_pick, 0, "the pick wraps")
	eq(m.press("ok"), {"do": "start", "character": 0, "challenge": ""}, "ok starts a normal run")
	m.click(TitleMenu.BACK_RECT.get_center())
	eq(m.state, TitleMenu.S.MENU, "the drawn back button leaves the characters (touch)")
	m.press("ok")
	m.press("back")
	eq(m.state, TitleMenu.S.MENU, "back from the characters: the menu")
	# (v0.17: the seeded run stands between Start shift and Challenges; tests/unit/test_seeds.gd.)
	m.menu_pick = TitleMenu.MENU_ITEMS.find("challenges")
	m.press("ok")
	eq(m.state, TitleMenu.S.CHALLENGES, "challenges")
	m.press("down")
	m.press("ok")
	eq(m.state, TitleMenu.S.CHARS, "a challenge goes to the characters")
	eq(m.press("ok"), {"do": "start", "character": 0, "challenge": "two"}, "and starts with it")
	m.press("back")
	eq(m.state, TitleMenu.S.CHALLENGES, "back: the challenges")
	m.press("back")
	m.menu_pick = TitleMenu.MENU_ITEMS.find("achievements")
	eq(m.press("ok"), {"do": "achievements"}, "achievements")
	m.press("back")
	m.menu_pick = TitleMenu.MENU_ITEMS.find("options")
	eq(m.press("ok"), {"do": "options"}, "options")
	m.menu_pick = TitleMenu.MENU_ITEMS.find("files")
	m.press("ok")
	eq(m.state, TitleMenu.S.SLOTS, "other file")
	m.press("back")
	eq(m.state, TitleMenu.S.TITLE, "back to the title")
	eq(TitleMenu.stat_pips({}, "damage"), 3, "the base is three pips")
	eq(TitleMenu.stat_pips({"health": {"flat": 6}}, "health"), 6, "double uptime: six")
	m.free()


static func _key(code: int) -> InputEventKey:
	var k := InputEventKey.new()
	k.keycode = code
	k.pressed = true
	return k


static func _pad(button: int) -> InputEventJoypadButton:
	var b := InputEventJoypadButton.new()
	b.button_index = button
	b.pressed = true
	return b


## The flow in the game scene: title, file, character, the run's first screen, a key starts it;
## a challenge sets its rules; the options lead back to the menu. A test never writes a file.
func test_front_in_game() -> void:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "FRONTEND", "controls": "mouse", "locale": "en", "no_settings": true, "show_front": "title"}
	tree.root.add_child(main)
	await tree.physics_frame
	check(main._front != null and main._front_on, "the title shows")
	check(not main._started and not main._hud.waiting, "no run and no first screen yet")
	check(not main._keep_progress, "a test keeps no progress file")
	var t: int = main.sim.tick
	await tree.physics_frame
	eq(main.sim.tick, t, "the room waits behind the menus")
	eq(main._front.title_items()[0], "continue", "the example file 1 was used last: Continue first")
	main._unhandled_input(_key(KEY_DOWN))
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._front.state, TitleMenu.S.SLOTS, "Start: the files")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._front.state, TitleMenu.S.MENU, "enter opens file 1")
	eq(main.slot, 0, "file 1 is open")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._front.state, TitleMenu.S.CHARS, "start shift: the characters")
	main._unhandled_input(_key(KEY_RIGHT))
	main._unhandled_input(_key(KEY_ENTER))
	check(not main._front_on and not main._front.visible, "the menus are gone")
	check(main._hud.waiting and not main._started, "the run's first screen waits")
	check(not main._hud.pick_on_intro, "without the old character pick")
	eq(main.progress.meta.get("character", ""), str(main.character), "the file keeps the character")
	main._unhandled_input(_key(KEY_A))
	check(main._started, "a key starts the run")
	# Options, then back to the main menu.
	main._unhandled_input(_key(KEY_O))
	check(main._options_open and main._hud.title_line, "the options offer the main menu")
	# The pad works the options: down to the hints row, A toggles it, B closes... not yet.
	var hints_before: bool = main._hud.hints
	for i in 7:
		main._unhandled_input(_pad(JOY_BUTTON_DPAD_DOWN))
	eq(main._hud.option_focus, 6, "the pad's focus on the hints row")
	main._unhandled_input(_pad(JOY_BUTTON_A))
	eq(main._hud.hints, not hints_before, "A toggles the hints")
	main._unhandled_input(_pad(JOY_BUTTON_A))
	eq(main._hud.hints, hints_before, "and back")
	check(main._options_open, "A on a row does not close the options")
	main._unhandled_input(_key(KEY_T))
	check(main._pause_open and main._pause.confirm == "title" and not main._options_open, "v0.17 T in a run: the pause menu asks first")
	# (The rest of the closing press's frame is swallowed, as for the options.)
	await tree.process_frame
	await tree.process_frame
	main._unhandled_input(_key(KEY_RIGHT))
	main._unhandled_input(_key(KEY_ENTER))
	check(main._front_on and not main._started and not main._options_open and not main._pause_open, "yes: back to the menu")
	eq(main._front.state, TitleMenu.S.MENU, "the main menu of the same file")
	# The rest of the closing press's frame is swallowed (as for the options).
	await tree.process_frame
	await tree.process_frame
	# A challenge: Reassigned starts on floor 4.
	main._front.menu_pick = TitleMenu.MENU_ITEMS.find("challenges")
	main._unhandled_input(_key(KEY_ENTER))
	var list: Array = Challenges.list(main.pack.meta)
	var k := -1
	for j in list.size():
		if list[j].has("start_floor"):
			k = j
	check(k >= 0, "a challenge with a start floor")
	main._front.chal_pick = k
	main._unhandled_input(_key(KEY_ENTER))
	main._unhandled_input(_key(KEY_ENTER))
	eq(main.sim.floor_index + 1, int(list[k]["start_floor"]), "the run starts on the challenge's floor")
	eq(str(main._challenge.get("id", "")), str(list[k]["id"]), "the challenge runs")
	# Its goal: the next floor after the goal floor counts it once.
	main._started = true
	main.sim.start_floor(int(list[k]["goal_floor"]))
	main._check_challenge()
	eq(main.progress.get_count("challenge_" + str(list[k]["id"])), 1, "done, kept in the file")
	main._check_challenge()
	eq(main.progress.get_count("challenge_" + str(list[k]["id"])), 1, "counted once")
	main.queue_free()
	await tree.process_frame
