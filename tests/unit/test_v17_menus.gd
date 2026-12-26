extends TestCase
## v0.17 (Mark, 26 Dec 2026: "geen manier om terug te gaan naar main menu ... een vervanging
## nodig voor het godot scherm. Een titelscreen dus."): the pause menu's state machine and its
## way through the game scene (Esc, the pad's Start, the touch pause button; the question before a
## run is lost), the title screen's menu (Continue, Start, Settings, Credits, Quit) and our own
## boot splash and icon in the project settings. A test never writes a file.


func test_pause_menu_machine() -> void:
	var m := PauseMenu.new()
	m.open(true, true)
	eq(m.items, PauseMenu.ITEMS, "five lines with the main menu")
	eq(m.pick, 0, "on Resume")
	eq(m.press("ok"), {"do": "resume"}, "Resume")
	eq(m.press("back"), {"do": "resume"}, "back also goes on playing")
	m.pick = m.items.find("title")
	eq(m.press("ok"), {}, "the main menu asks first in a run")
	eq(m.confirm, "title", "the question")
	check(not m.confirm_yes, "it starts on no")
	eq(m.press("ok"), {}, "no keeps the run")
	eq(m.confirm, "", "back on the list")
	m.press("ok")
	m.press("right")
	check(m.confirm_yes, "right: yes")
	eq(m.press("back"), {}, "back is no too")
	eq(m.confirm, "", "and leaves the question")
	m.press("ok")
	m.press("left")
	eq(m.press("ok"), {"do": "title"}, "yes: back to the main menu")
	m.pick = m.items.find("restart")
	m.press("ok")
	eq(m.confirm, "restart", "a new run asks first too")
	m.press("down")
	eq(m.press("ok"), {"do": "restart"}, "yes: a new run")
	m.pick = m.items.find("sheet")
	eq(m.press("ok"), {"do": "sheet"}, "the character sheet")
	m.pick = m.items.find("options")
	eq(m.press("ok"), {"do": "options"}, "the settings")
	eq(m.items, ["resume", "sheet", "options", "restart", "title"] as Array[String], "the lines that end the run come last")
	m.press("down")
	eq(m.pick, m.items.find("restart"), "down: the next line")
	m.press("down")
	m.press("down")
	eq(m.pick, 0, "the list wraps")
	# Before the run starts nothing is lost: no question; without a title screen no main menu.
	m.open(false, false)
	check(not m.items.has("title"), "no main menu when the game started straight into a run")
	m.pick = m.items.find("restart")
	eq(m.press("ok"), {"do": "restart"}, "a new run at once when none is going")
	# A click outside the panel goes on playing; outside the question it is no.
	eq(m.click(Vector2(4, 260)), {"do": "resume"}, "a tap outside: resume")
	m.open(true, true)
	m.pick = m.items.find("title")
	m.press("ok")
	eq(m.click(Vector2(4, 260)), {}, "a tap outside the question")
	eq(m.confirm, "", "is no")
	m.free()


func test_touch_pause_zone() -> void:
	var t := preload("res://game/touch_controls.gd")
	eq(t.zone_at(Vector2(420, 8)), "options", "the invoice slip: the pause menu on touch")
	eq(t.zone_at(Vector2(470, 26), 30.0), "options", "all of it while the slip is long")
	eq(t.zone_at(Vector2(30, 8)), "menu", "the hearts still open the character sheet")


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


## Title, Continue, a run; Esc pauses (the room waits), the settings close back to the pause menu,
## the pad's Start pauses too, a new run asks first, and the main menu asks first and keeps the
## file's counters.
func test_pause_in_game() -> void:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "PAUSEMNU", "controls": "mouse", "locale": "en", "no_settings": true, "show_front": "title"}
	tree.root.add_child(main)
	await tree.physics_frame
	eq(main._front.title_items()[0], "continue", "Continue first")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._front.state, TitleMenu.S.MENU, "Continue opens the file used last")
	eq(main.slot, 0, "file 1")
	main._unhandled_input(_key(KEY_ENTER))
	main._unhandled_input(_key(KEY_ENTER))
	check(not main._front_on and main._hud.waiting, "the run's first screen")
	main._unhandled_input(_pad(JOY_BUTTON_START))
	check(main._started and not main._pause_open, "the pad's Start on the first screen starts the run, as it says")
	main._started = false
	main._hud.waiting = true
	main._unhandled_input(_key(KEY_ESCAPE))
	check(main._pause_open, "Esc on the first screen: the pause menu")
	check(not main._pause.in_run, "nothing to lose yet")
	main._unhandled_input(_key(KEY_ESCAPE))
	check(not main._pause_open, "Esc again: back")
	await tree.process_frame
	await tree.process_frame
	main._unhandled_input(_key(KEY_A))
	check(main._started, "a key starts the run")
	var runs: int = main.progress.get_count("runs_started")
	for i in 5:
		await tree.physics_frame
	main._unhandled_input(_key(KEY_ESCAPE))
	check(main._pause_open and main._pause.in_run, "Esc in the run: the pause menu")
	check(not main._hitbox.visible, "no hitbox over the menu")
	var t: int = main.sim.tick
	for i in 3:
		await tree.physics_frame
	eq(main.sim.tick, t, "the room waits")
	# The settings from the pause menu close back to it.
	main._pause.pick = main._pause.items.find("options")
	main._unhandled_input(_key(KEY_ENTER))
	check(main._options_open and main._pause_open, "the settings over the pause menu")
	await tree.physics_frame
	check(not main._pause.visible, "the pause menu hides under the settings")
	main._unhandled_input(_key(KEY_ESCAPE))
	check(not main._options_open and main._pause_open, "Esc closes the settings, the pause menu stays")
	await tree.physics_frame
	check(main._pause.visible, "and shows again")
	await tree.process_frame
	# The character sheet from the pause menu on the pad: A turns the page, B closes it back to
	# the pause menu (it took only keys before).
	main._pause.pick = main._pause.items.find("sheet")
	main._unhandled_input(_pad(JOY_BUTTON_A))
	check(main._menu_open and main._pause_open, "A on Karakterblad: the sheet over the pause menu")
	main._unhandled_input(_pad(JOY_BUTTON_A))
	eq(main._hud.menu_page, 1, "A turns the page")
	main._unhandled_input(_pad(JOY_BUTTON_B))
	check(not main._menu_open and main._pause_open, "B closes the sheet, the pause menu stays")
	# And on touch: a tap turns the pages and closes after the last.
	main._pause_do({"do": "sheet"})
	var tap := InputEventScreenTouch.new()
	tap.position = Vector2(240, 150)
	tap.pressed = true
	for i in 3:
		main._unhandled_input(tap)
	check(not main._menu_open and main._pause_open, "three taps: through the pages and back to the pause menu")
	# The character sheet the same way.
	main._unhandled_input(_key(KEY_TAB))
	check(main._menu_open and main._pause_open, "Tab: the character sheet over the pause menu")
	main._unhandled_input(_key(KEY_ESCAPE))
	check(not main._menu_open and main._pause_open, "Esc closes the sheet, the pause menu stays")
	main._unhandled_input(_key(KEY_ESCAPE))
	check(not main._pause_open, "Esc: resume")
	for i in 5:
		await tree.physics_frame
	check(main.sim.tick > t, "the room runs again (sim %d, paused at %d)" % [main.sim.tick, t])
	# The pad's Start pauses; B goes on.
	main._unhandled_input(_pad(JOY_BUTTON_START))
	check(main._pause_open, "Start: the pause menu (no longer a new run)")
	main._unhandled_input(_pad(JOY_BUTTON_B))
	check(not main._pause_open, "B: resume")
	check(main._hold_release, "a button still held from the menu is no press in the room")
	await tree.process_frame
	await tree.process_frame
	# A new run asks first; yes gives a new seed and the run goes on at once.
	var old_seed: String = main._seed
	main._unhandled_input(_key(KEY_ESCAPE))
	main._pause.pick = main._pause.items.find("restart")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._pause.confirm, "restart", "a new run asks first")
	main._unhandled_input(_key(KEY_ENTER))
	check(main._pause_open and main._pause.confirm.is_empty(), "no: still paused, same run")
	eq(main._seed, old_seed, "the same seed")
	main._unhandled_input(_key(KEY_ENTER))
	main._unhandled_input(_key(KEY_RIGHT))
	main._unhandled_input(_key(KEY_ENTER))
	check(not main._pause_open and main._started, "yes: a new run, playing")
	check(main._seed != old_seed, "on a new seed")
	await tree.process_frame
	await tree.process_frame
	# Back to the main menu: asks, then the file's menu; the counters stay.
	runs = main.progress.get_count("runs_started")
	main._unhandled_input(_key(KEY_ESCAPE))
	main._pause.pick = main._pause.items.find("title")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._pause.confirm, "title", "the main menu asks first")
	main._unhandled_input(_key(KEY_LEFT))
	main._unhandled_input(_key(KEY_ENTER))
	check(main._front_on and not main._started and not main._pause_open, "yes: the main menu")
	eq(main._front.state, TitleMenu.S.MENU, "the main menu of the same file")
	eq(main.progress.get_count("runs_started"), runs, "the file keeps its counters")
	main.queue_free()
	await tree.process_frame


## A tap on the invoice slip opens the pause menu in a run; a tap outside the panel resumes.
func test_touch_pause_in_game() -> void:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "PAUSETCH", "controls": "mouse", "locale": "en", "no_settings": true, "no_title": true}
	tree.root.add_child(main)
	await tree.physics_frame
	main._started = true
	main._hud.waiting = false
	main._touch.set_active(true)
	var slip := InputEventScreenTouch.new()
	slip.position = Vector2(468, 6)
	slip.pressed = true
	main._unhandled_input(slip)
	check(main._pause_open, "a tap on the slip's pause sign opens the pause menu")
	check(not main._pause.items.has("title"), "no title screen behind this run: no main menu line")
	var tap := InputEventScreenTouch.new()
	tap.position = Vector2(20, 250)
	tap.pressed = true
	main._unhandled_input(tap)
	check(not main._pause_open, "a tap outside the panel resumes")
	main.queue_free()
	await tree.process_frame


func test_title_menu() -> void:
	var m := TitleMenu.new()
	m.characters = [{"name": "A"}, {"name": "B"}]
	m.summaries = [{"empty": true}, {"empty": false, "runs": 3, "character": 1}, {"empty": true}]
	m.last_slot = 0
	eq(m.continue_slot(), 1, "the file used last was shredded: Continue opens the first filled one")
	m.summaries[1] = {"empty": true}
	eq(m.title_items()[0], "start", "no filled file: no Continue")
	m.summaries[1] = {"empty": false, "runs": 3, "character": 1}
	m.last_slot = 1
	eq(m.title_items(), ["continue", "start", "options", "credits"] as Array[String], "Continue with a filled file used last")
	eq(m.press("ok"), {"do": "continue", "slot": 1}, "Continue opens it")
	m.press("down")
	m.press("down")
	eq(m.press("ok"), {"do": "options"}, "Settings")
	m.press("down")
	eq(m.press("ok"), {}, "Credits")
	eq(m.state, TitleMenu.S.CREDITS, "the credits")
	m.press("back")
	eq(m.state, TitleMenu.S.TITLE, "back: the title")
	m.state = TitleMenu.S.CREDITS
	eq(m.click(Vector2(240, 135)), {}, "a tap on the credits")
	eq(m.credits_page, 1, "turns to the licences")
	m.press("back")
	eq(m.credits_page, 0, "back: the credits")
	m.credits_page = 1
	m._licence_lines = 60
	m.press("down")
	eq(m.licence_scroll, 4, "down scrolls the licences")
	m.press("ok")
	eq(m.licence_scroll, 4 + TitleMenu.LICENCE_ROWS - 2, "ok: the next screenful")
	m.press("ok")
	m.press("ok")
	eq(m.credits_page, 0, "past the end: back to the credits")
	m.click(TitleMenu.BACK_RECT.get_center())
	eq(m.state, TitleMenu.S.TITLE, "the back arrow: the title")
	check(not m.title_items().has("quit"), "no Quit unless the build can quit")
	m.can_quit = true
	m.title_pick = m.title_items().find("quit")
	eq(m.press("ok"), {"do": "quit"}, "Quit on a desktop build")
	m.press("up")
	m.press("up")
	m.press("up")
	m.press("ok")
	eq(m.state, TitleMenu.S.SLOTS, "Start: the files")
	m.press("back")
	eq(m.state, TitleMenu.S.TITLE, "back to the title")
	eq(m.title_pick, 0, "on its first line")
	m.free()


## The credits' and the title's strings are in both languages; the logo has its three lines.
func test_title_strings() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var cfg: Dictionary = pack.meta.get("title", {})
	check(pack.string_keys.has(str(cfg.get("logo", ""))), "the logo's string key")
	for c in cfg.get("cast", []):
		var found := false
		for d in pack.enemy_defs():
			if str(d.get("id", "")) == str(c.get("id", "")) and d.get("anim", null) is Dictionary:
				found = true
		check(found, "the title's colleague %s has a sheet" % c.get("id"))
	for pr in cfg.get("props", []):
		check(ResourceLoader.exists(pack.dir + str(pr.get("sprite", ""))), "the title's prop %s" % pr.get("sprite"))
	var csv := FileAccess.get_file_as_string("res://game/i18n/ui.csv")
	for key in ["UI_TITLE_CONTINUE", "UI_TITLE_START", "UI_TITLE_OPTIONS", "UI_TITLE_CREDITS", "UI_TITLE_QUIT",
			"UI_CREDITS_TITLE", "UI_CREDITS_ROLE_0", "UI_CREDITS_TEXT_0", "UI_PAUSE_RESUME", "UI_PAUSE_TITLE",
			"UI_PAUSE_Q_TITLE", "UI_PAUSE_Q_TITLE_BODY", "UI_PAUSE_Q_RESTART_BODY"]:
		check(csv.contains("\n" + key + ","), "the string %s" % key)


## Our own boot splash and icon instead of the engine's, on the game's background colour.
func test_boot_splash() -> void:
	var img := str(ProjectSettings.get_setting("application/boot_splash/image", ""))
	check(img.begins_with("res://game/brand/") and ResourceLoader.exists(img), "our splash image (%s)" % img)
	var icon := str(ProjectSettings.get_setting("application/config/icon", ""))
	check(icon.begins_with("res://game/brand/") and ResourceLoader.exists(icon), "our icon (%s)" % icon)
	var bg: Color = ProjectSettings.get_setting("application/boot_splash/bg_color", Color.BLACK)
	var clear: Color = ProjectSettings.get_setting("rendering/environment/defaults/default_clear_color", Color.WHITE)
	check(bg.is_equal_approx(clear), "the splash's background is the game's (%s, %s)" % [bg, clear])
	check(not bool(ProjectSettings.get_setting("application/boot_splash/use_filter", true)), "scaled as pixels, no blur")
	var tex: Texture2D = load(img)
	eq(Vector2i(tex.get_size()), GameView.SIZE, "the splash is drawn on the game's grid")
