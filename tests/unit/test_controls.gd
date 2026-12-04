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
	main.config = {"seed": "OPTIONS1", "controls": "mouse"}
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
	eq(TOUCH.zone_at(Vector2(200, 10)), "", "the HUD band is no control")


func test_touch_sticks_feed_read_controls() -> void:
	var base := Vector2(100, 200)
	eq(TOUCH.stick_value(base, base + Vector2(3, 0)), Z, "inside the dead zone: nothing")
	var v: Vector2 = TOUCH.stick_value(base, base + Vector2(0, 80))
	check(v.is_equal_approx(Vector2(0, 1)), "past the rim: full length, got %s" % v)
	var aim: Vector2 = TOUCH.stick_value(base, base + Vector2(-20, -20))
	var r := GAME.read_controls("mouse", Z, Z, aim, false, Z)
	eq(r[1], 5, "the aim stick up-left shoots in direction 5 (it feeds the right-stick input)")


func test_touch_strings() -> void:
	StringTables.install(GAME.UI_STRINGS)
	for key in ["UI_TOUCH_MOVE", "UI_TOUCH_AIM", "UI_TOUCH_ACTION", "UI_TOUCH_CARD", "UI_TOUCH_ROTATE", "UI_HINT_TOUCH", "UI_START_TOUCH"]:
		check(TranslationServer.translate(key) != key, "%s has a text" % key)
