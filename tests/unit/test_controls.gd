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
