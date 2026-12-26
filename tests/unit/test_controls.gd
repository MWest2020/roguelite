extends TestCase
## The two control presets of main.gd (docs/how-to/playtest.md): "mouse" (default) moves with
## WASD and the arrows and shoots at the pointer while the left button is held; "classic" moves
## with WASD and shoots with the arrows. The right stick shoots in both.

const GAME := preload("res://game/main.gd")
const Z := Vector2.ZERO


func test_mouse_preset() -> void:
	eq(GAME.SCHEMES[0], "mouse", "the mouse preset is the default")
	var r := GAME.read_controls("mouse", Z, Vector2(-1, 0), Z, false, Vector2(100, 0))
	eq(r, [Vector2(-1, 0), -1], "arrows move, no shot without the button")
	r = GAME.read_controls("mouse", Vector2(1, 0), Vector2(1, 0), Z, true, Vector2(0, 80))
	eq(r, [Vector2(1, 0), 2], "WASD and arrows together stay at full speed; the held button shoots down at the pointer")
	r = GAME.read_controls("mouse", Z, Z, Z, true, Vector2(-50, -50))
	eq(r[1], 5, "pointer up-left: direction 5")
	r = GAME.read_controls("mouse", Z, Z, Vector2(0, -1), true, Vector2(100, 0))
	eq(r[1], 6, "the right stick wins over the mouse")


func test_classic_preset() -> void:
	var r := GAME.read_controls("classic", Vector2(0, 1), Vector2(1, -1).normalized(), Z, false, Z)
	eq(r, [Vector2(0, 1), 7], "WASD moves, the arrows shoot (up-right)")
	r = GAME.read_controls("classic", Z, Z, Z, true, Vector2(-30, 0))
	eq(r, [Z, 4], "the held left button shoots at the pointer in the classic preset too")


func test_options_strings() -> void:
	StringTables.install(GAME.UI_STRINGS)
	for key in ["UI_HINT_MOUSE", "UI_HINT_CLASSIC", "UI_OPTIONS", "UI_CONTROLS", "UI_SCHEME_MOUSE", "UI_SCHEME_CLASSIC", "UI_OPTIONS_KEYS"]:
		for lang in ["en", "nl"]:
			TranslationServer.set_locale(lang)
			check(tr(key) != key, "%s has %s text" % [key, lang])
	TranslationServer.set_locale("en")


static func _key(code: int) -> InputEventKey:
	var k := InputEventKey.new()
	k.keycode = code
	k.pressed = true
	return k


## The options menu in the game scene: O opens it on the start screen without starting the run,
## 2 picks the classic preset, the game waits while it is open, Esc closes it, and only then
## does a key start the run.
func test_options_menu_flow() -> void:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "OPTIONS1", "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	await tree.physics_frame
	main._unhandled_input(_key(KEY_O))
	check(main._options_open and not main._started, "O opens the menu and does not start the run")
	main._unhandled_input(_key(KEY_2))
	eq(main.scheme, "classic", "2 picks the classic preset")
	eq(main._hud.scheme, "classic", "the hint follows the preset")
	var t: int = main.sim.tick
	await tree.physics_frame
	eq(main.sim.tick, t, "the game waits while the menu is open")
	main._unhandled_input(_key(KEY_ESCAPE))
	check(not main._options_open and not main._started, "Esc closes the menu, the run still waits")
	# The rest of the closing press's frame is swallowed (a touch sends two events).
	await tree.process_frame
	await tree.process_frame
	main._unhandled_input(_key(KEY_A))
	check(main._started, "a key starts the run")
	main._unhandled_input(_key(KEY_UP))
	check(not main._options_open, "arrow keys do not open the menu")
	main.queue_free()
	await tree.process_frame


## v0.2 touch controls (game/touch_controls.gd): the screen zones and the stick values.
const TOUCH := preload("res://game/touch_controls.gd")


func test_touch_zones() -> void:
	eq(TOUCH.zone_at(Vector2(60, 200)), "move", "left part: the move stick")
	eq(TOUCH.zone_at(Vector2(330, 220)), "aim", "right part: the aim stick")
	eq(TOUCH.zone_at(TOUCH.ACTION_POS), "action", "the action button")
	eq(TOUCH.zone_at(TOUCH.CARD_POS + Vector2(3, 3)), "card", "the card button")
	eq(TOUCH.zone_at(Vector2(200, 10)), "", "the middle of the HUD band is no control")
	eq(TOUCH.zone_at(Vector2(30, 10)), "menu", "the uptime corner opens the pause menu")


func test_touch_sticks_feed_read_controls() -> void:
	var base := Vector2(100, 200)
	eq(TOUCH.stick_value(base, base + Vector2(3, 0)), Z, "inside the dead zone: nothing")
	var v: Vector2 = TOUCH.stick_value(base, base + Vector2(0, 80))
	check(v.is_equal_approx(Vector2(0, 1)), "past the rim: full length, got %s" % v)
	var half: Vector2 = TOUCH.stick_value(base, base + Vector2(TOUCH.STICK_RADIUS * 0.65, 0))
	check(absf(half.length() - 0.5) < 0.01, "half way between the dead zone and the rim: 0.5, got %s" % half)
	var aim: Vector2 = TOUCH.stick_value(base, base + Vector2(-20, -20))
	var r := GAME.read_controls("mouse", Z, Z, aim, false, Z)
	eq(r[1], 5, "the aim stick up-left shoots in direction 5 (it feeds the right-stick input)")


func test_touch_strings() -> void:
	StringTables.install(GAME.UI_STRINGS)
	for lang in ["en", "nl"]:
		TranslationServer.set_locale(lang)
		for key in ["UI_TOUCH_MOVE", "UI_TOUCH_AIM", "UI_TOUCH_ACTION", "UI_TOUCH_CARD", "UI_TOUCH_ROTATE", "UI_HINT_TOUCH", "UI_START_TOUCH"]:
			check(TranslationServer.translate(key) != key, "%s has a %s text" % [key, lang])
	TranslationServer.set_locale("en")


## Fingers: one owner per stick, a second finger in the same zone is ignored, a lost touch end
## never leaves a stick stuck, real keys hide the controls.
func test_touch_fingers() -> void:
	var t = TOUCH.new()
	t.active = true
	t._touch(0, Vector2(60, 200), true)
	t._drag(0, Vector2(100, 200))
	check(t.move.x > 0.9, "finger 0 moves right")
	t._touch(1, Vector2(80, 230), true)
	t._drag(1, Vector2(20, 230))
	check(t.move.x > 0.9, "a second finger in the move zone is ignored")
	t._touch(0, Vector2(330, 220), true)
	eq(t.move, Z, "finger 0 pressed again elsewhere (its end was lost): the move stick lets go")
	t._touch(0, Vector2(330, 220), false)
	eq(t.aim_vec, Z, "released: no aim")
	t.accept_input = false
	t._touch(2, TOUCH.ACTION_POS, true)
	check(not t.take_action(), "while the game waits, a press is not queued")
	var key := InputEventKey.new()
	key.pressed = true
	check(TOUCH._is_desktop_input(key), "a real key counts as desktop input")
	var click := InputEventMouseButton.new()
	click.pressed = true
	click.device = InputEvent.DEVICE_ID_EMULATION
	check(not TOUCH._is_desktop_input(click), "the click a touch sends does not")
	t.free()


## v0.2.1 language (Mark's mail of 4 Dec 2026: "language afhankelijk van browser? en
## aanpasbaar?"): --locale= wins, then the saved choice, then the system (browser) language,
## English for anything else.
func test_pick_locale() -> void:
	eq(GAME.pick_locale("", "", "nl"), "nl", "a Dutch browser gets Dutch")
	eq(GAME.pick_locale("", "", "de"), "en", "any other browser language gets English")
	eq(GAME.pick_locale("", "en", "nl"), "en", "the saved choice wins over the browser")
	eq(GAME.pick_locale("nl", "en", "en"), "nl", "--locale= wins over everything")
	eq(GAME.pick_locale("", "fr", "nl"), "nl", "an unknown saved value is ignored")


static func _touch_at(p: Vector2, pressed := true) -> InputEventScreenTouch:
	var t := InputEventScreenTouch.new()
	t.position = p
	t.pressed = pressed
	return t


## The options menu switches the language at once (3/4, left/right, a click on the line); the
## game keeps waiting; a test run never writes the settings file.
func test_language_in_options_menu() -> void:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "LANGUAGE", "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	await tree.physics_frame
	eq(TranslationServer.get_locale(), "en", "--locale=en")
	main._unhandled_input(_key(KEY_O))
	main._unhandled_input(_key(KEY_3))
	eq(main.locale, "nl", "3 picks Dutch")
	eq(TranslationServer.get_locale(), "nl", "the game speaks Dutch at once")
	eq(tr("UI_OPTIONS"), "Instellingen", "the menu title follows (v0.17: Instellingen, Mark's word)")
	main._unhandled_input(_key(KEY_RIGHT))
	eq(main.locale, "en", "right toggles back to English")
	main._unhandled_input(_key(KEY_4))
	eq(main.locale, "en", "4 keeps English")
	eq(main.scheme, "mouse", "the language keys leave the control preset alone")
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = Vector2(240, main._hud.OPTION_Y[2] - 4)
	main._unhandled_input(click)
	eq(main.locale, "nl", "a click on the Dutch line picks Dutch")
	main._unhandled_input(_key(KEY_4))
	eq(main.locale, "en", "4 picks English again")
	main._unhandled_input(_key(KEY_ESCAPE))
	check(not main._options_open and not main._started, "Esc closes, the run still waits")
	main.set_locale("en")
	main.queue_free()
	await tree.process_frame


## Touch: a tap on the invoice slip opens the options on the first screen without starting the
## run (the emulated click it sends first is ignored); a second tap closes them.
func test_touch_opens_options() -> void:
	eq(TOUCH.zone_at(Vector2(420, 10)), "options", "the invoice slip is the options zone (v0.17: the pause menu, the settings in it)")
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "TOUCHOPT", "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	await tree.physics_frame
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.device = InputEvent.DEVICE_ID_EMULATION
	click.position = Vector2(420, 10)
	main._unhandled_input(click)
	check(not main._started and not main._pause_open, "the emulated click on the slip neither starts nor opens")
	main._unhandled_input(_touch_at(Vector2(420, 10)))
	check(main._pause_open and not main._started, "the tap opens the pause menu, the run waits")
	main._unhandled_input(click)
	check(main._pause_open, "the emulated click of the closing tap does not close twice")
	main._unhandled_input(_touch_at(Vector2(420, 10)))
	check(not main._pause_open and not main._started, "a second tap on the slip closes them")
	# A tap outside the panel closes too, and neither of its two events starts the run.
	await tree.process_frame
	await tree.process_frame
	main._unhandled_input(_touch_at(Vector2(420, 10)))
	check(main._pause_open, "open again")
	var outside := click.duplicate()
	outside.position = Vector2(10, 250)
	main._unhandled_input(outside)
	main._unhandled_input(_touch_at(Vector2(10, 250)))
	check(not main._pause_open and not main._started, "a tap outside the panel closes without starting the run")
	await tree.process_frame
	await tree.process_frame
	main._unhandled_input(_touch_at(Vector2(200, 150)))
	check(main._started, "a later tap starts the run")
	main.queue_free()
	await tree.process_frame


## The first screen's explainer: two or three lines of lore from the theme, and control rows
## ("KEY: action") for keyboard and mouse in both presets and for touch, in NL and EN.
func test_intro_strings() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var lore := pack.count_keys("INTRO_LORE_")
	check(lore >= 2 and lore <= 3, "two or three lore lines, got %d" % lore)
	StringTables.install(GAME.UI_STRINGS)
	const HUD := preload("res://game/hud.gd")
	for lang in ["en", "nl"]:
		TranslationServer.set_locale(lang)
		for key in ["UI_LANGUAGE", "UI_LANG_NL", "UI_LANG_EN", "UI_OPTIONS_KEYS_TOUCH"]:
			check(tr(key) != key, "%s has %s text" % [key, lang])
		for device in ["mouse", "classic", "touch"]:
			var rows: Array = HUD.intro_rows(device)
			check(rows.size() >= 5, "%s %s: at least 5 control rows, got %d" % [lang, device, rows.size()])
			for r in rows:
				check(not r[0].is_empty() and not r[1].is_empty(), "%s %s: row '%s' is KEY: action" % [lang, device, r])
	TranslationServer.set_locale("en")
