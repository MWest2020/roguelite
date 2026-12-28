extends TestCase
## v0.17 replayable seeds (Mark, 28 Dec 2026: "Also need replayable seeds") and the start of a
## preview build (his note that the lore preview "begint bij floor 1"):
## the menu's seed screen (typed, picked or the day's seed) starts a run on exactly that seed, and
## the same seed gives the same floor and loot; the daily seed is one code per calendar day (UTC);
## odd input is normalised or refused; the HUD always carries the seed, the end cards too;
## the Web address's ?floor=N and ?seed=CODE and a preview branch's preview.cfg choose where a
## run starts (address > preview.cfg > 1), and such a start writes no progress.
## A test never writes a file.

const RND := preload("res://tests/unit/test_rnd_floor.gd")
const HUD_SRC := "res://game/hud.gd"
const DAY := 86400


static func _key(code: int, unicode := 0) -> InputEventKey:
	var k := InputEventKey.new()
	k.keycode = code
	k.unicode = unicode
	k.pressed = true
	return k


static func _pad(button: int) -> InputEventJoypadButton:
	var b := InputEventJoypadButton.new()
	b.button_index = button
	b.pressed = true
	return b


func _game(extra := {}) -> Node:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "SEEDSAAA", "controls": "mouse", "locale": "en", "no_settings": true}
	main.config.merge(extra, true)
	if extra.get("no_seed", false):
		main.config.erase("seed")
	tree.root.add_child(main)
	return main


func test_daily_seed() -> void:
	var noon := 1798459200 + 12 * 3600      # some day, 12:00 UTC
	var day0 := noon - noon % DAY
	var a := Challenges.daily_seed(day0)
	check(RngStreams.is_valid(a), "the daily seed is a seed code: %s" % a)
	eq(Challenges.daily_seed(day0 + 1), a, "a second later: the same seed")
	eq(Challenges.daily_seed(noon), a, "at noon: the same seed")
	eq(Challenges.daily_seed(day0 + DAY - 1), a, "the day's last second: the same seed")
	check(Challenges.daily_seed(day0 + DAY) != a, "the next day: another seed")
	check(Challenges.daily_seed(day0 - 1) != a, "the day before: another seed")
	var seen := {}
	for d in 365:
		seen[Challenges.daily_seed(day0 + d * DAY)] = true
	eq(seen.size(), 365, "a year of days, a year of different seeds")
	check(Challenges.daily_seed(noon) != Challenges.weekly_seed(noon), "not the week's challenge seed")


func test_normalising() -> void:
	eq(StartParams.parse_seed("kantrfgh"), "KANTRFGH", "lower case is upper-cased")
	eq(StartParams.parse_seed("  KANT-RFGH \n"), "KANTRFGH", "spaces and dashes are dropped")
	eq(StartParams.parse_seed("KANTRFGHXYZ"), "KANTRFGH", "too long is cut to 8")
	var short := StartParams.parse_seed("AB")
	check(RngStreams.is_valid(short) and short.begins_with("AB"), "too short is padded to a valid code: %s" % short)
	eq(StartParams.parse_seed("AB"), RngStreams.normalize("AB"), "the same way RngStreams does")
	eq(StartParams.parse_seed("O0I1L"), "", "only characters a seed never has: no seed")
	eq(StartParams.parse_seed(""), "", "nothing: no seed")
	eq(StartParams.parse_seed("!!?"), "", "punctuation: no seed")
	eq(StartParams.parse_seed("K0ANT1RFGH"), "KANTRFGH", "0 and 1 are dropped, the rest kept")
	eq(RngStreams.new(StartParams.parse_seed("kantrfgh")).code, "KANTRFGH", "and the run's streams carry it")


func test_seed_screen_machine() -> void:
	StringTables.install("res://game/i18n/ui.csv")
	TranslationServer.set_locale("en")
	var m := TitleMenu.new()
	m.characters = [{"name": "A"}, {"name": "B"}]
	m.daily_code = "DAYSEED2"
	m.opened(0, {"empty": true})
	m.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	check(m.menu_pick >= 0, "the main menu has the seeded run")
	m.press("ok")
	eq(m.state, TitleMenu.S.SEED, "it opens the seed screen")
	check(m.has_back(), "with a back button (touch)")
	# Typing: lower case, the alphabet only, at most eight.
	m.seed_type("kant")
	eq(m.seed_entry, "KANT", "typed letters land upper-cased")
	m.seed_type("0")
	eq(m.seed_entry, "KANT", "a character no seed has is refused")
	check(m._notice_t > 0.0 and m._notice == tr("UI_FRONT_SEED_BAD"), "with a line that says why")
	m.press("backspace")
	eq(m.seed_entry, "KAN", "backspace erases one")
	m.press("submit")
	eq(m.state, TitleMenu.S.SEED, "a short seed does not start")
	eq(m._notice, tr("UI_FRONT_SEED_SHORT") % 8, "the line says a seed has 8 characters")
	m.seed_type("TRFGHXYZ")
	eq(m.seed_entry, "KANTRFGH", "the boxes fill to eight and no further")
	# The picker (pad, touch): the cursor walks the keyboard, ok presses the key.
	for i in 8:
		m.press("backspace")
	eq(m.seed_entry, "", "empty again")
	m.seed_cur = Vector2i.ZERO
	m.press("ok")
	m.press("right")
	m.press("ok")
	m.press("down")
	m.press("ok")
	eq(m.seed_entry, "AB" + RngStreams.ALPHABET[9], "A, B and the key under B")
	m.seed_cur = Vector2i(TitleMenu.SEED_COLS - 1, TitleMenu.SEED_ROWS - 1)
	m.press("ok")
	eq(m.seed_entry, "AB", "the last key erases")
	m.press("left")
	m.press("ok")
	eq(m.seed_entry, "AB9", "the key before it is the alphabet's last")
	# The daily seed fills the boxes and puts the pick on Start.
	m.press("daily")
	eq(m.seed_entry, "DAYSEED2", "the daily seed is in the boxes")
	m.press("ok")
	eq(m.state, TitleMenu.S.CHARS, "Start: on to the characters")
	eq(m.seed_code, "DAYSEED2", "with the seed")
	eq(m.press("ok"), {"do": "start", "character": 0, "challenge": "", "seed": "DAYSEED2"}, "the start command carries the seed")
	m.press("back")
	eq(m.state, TitleMenu.S.SEED, "back from the characters: the seed screen")
	eq(m.seed_code, "", "and no seed is carried on")
	m.press("back")
	eq(m.state, TitleMenu.S.MENU, "back: the main menu")
	m.menu_pick = TitleMenu.MENU_ITEMS.find("play")
	m.press("ok")
	eq(m.press("ok"), {"do": "start", "character": 0, "challenge": ""}, "a normal run carries no seed")
	# A click on a key (hit rects are filled by a draw; here by hand): the same path.
	m.press("back")
	m.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	m.press("ok")
	m.seed_entry = ""
	m._hits = [[Rect2(0, 0, 10, 10), "seedkey", 2], [Rect2(20, 0, 10, 10), "seeddaily", 0], [Rect2(40, 0, 10, 10), "seedgo", 0]]
	m.click(Vector2(5, 5))
	eq(m.seed_entry, "C", "a tap on the third key types C")
	m.click(Vector2(25, 5))
	eq(m.seed_entry, "DAYSEED2", "a tap on the daily seed")
	m.click(Vector2(45, 5))
	eq(m.state, TitleMenu.S.CHARS, "a tap on Start")
	m.free()


func test_seed_strings() -> void:
	StringTables.install("res://game/i18n/ui.csv")
	for key in ["UI_SEED", "UI_SEED_VERSION", "UI_SEED_REPLAY", "UI_PREVIEW_START", "UI_FRONT_SEED", "UI_FRONT_SEED_TITLE",
			"UI_FRONT_SEED_SUB", "UI_FRONT_SEED_DAILY", "UI_FRONT_SEED_GO", "UI_FRONT_SEED_HELP", "UI_FRONT_SEED_KEYS",
			"UI_FRONT_SEED_KEYS_TOUCH", "UI_FRONT_SEED_SHORT", "UI_FRONT_SEED_BAD", "UI_FRONT_SEED_ON"]:
		for lang in ["en", "nl"]:
			TranslationServer.set_locale(lang)
			check(tr(key) != key and not tr(key).is_empty(), "%s has %s text" % [key, lang])
	TranslationServer.set_locale("en")


## Through the game scene: the seed screen with a keyboard, then a run on exactly that seed, the
## same floor and loot as the Core gives that seed, and again after a restart.
func test_entered_seed_starts_that_run() -> void:
	var main = _game({"show_front": "menu"})
	await tree.physics_frame
	eq(main._front.state, TitleMenu.S.MENU, "the main menu")
	main._front.seed_entry = ""
	main._front.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._front.state, TitleMenu.S.SEED, "the seed screen")
	# W, A, S, D, E and X are menu keys elsewhere; here they type (those in the alphabet).
	for c in "wasdex22":
		main._unhandled_input(_key(OS.find_keycode_from_string(c.to_upper()), c.unicode_at(0)))
	eq(main._front.seed_entry, "WASDEX22", "the keyboard types into the boxes")
	eq(main._front.state, TitleMenu.S.SEED, "and W, A, S, D, E, X did not move the menu")
	main._unhandled_input(_key(KEY_BACKSPACE))
	main._unhandled_input(_key(KEY_BACKSPACE))
	eq(main._front.seed_entry, "WASDEX", "backspace erases (and does not leave the screen)")
	# Without a unicode (a bare key event) the key's own name types.
	main._unhandled_input(_key(KEY_7))
	main._unhandled_input(_key(KEY_K))
	eq(main._front.seed_entry, "WASDEX7K", "digits and letters")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._front.state, TitleMenu.S.CHARS, "Enter: the characters")
	main._unhandled_input(_key(KEY_ENTER))
	check(not main._front_on, "the run starts")
	eq(main._seed, "WASDEX7K", "on the entered seed")
	eq(main.sim.rng.code, "WASDEX7K", "the Core's streams carry it")
	eq(main._hud.seed_line(), "Seed WASDEX7K", "the HUD shows it")
	var first: String = RND.floor_text(main.sim)
	# The same seed in a second game: the same floor and loot.
	var again = _game({"seed": "WASDEX7K", "character": main.character + 1})
	await tree.physics_frame
	eq(RND.floor_text(again.sim), first, "the same seed gives the same floor, chests and offers")
	again.queue_free()
	# R (a new run) keeps the chosen seed, as a challenge keeps its own.
	main._started = true
	main._unhandled_input(_key(KEY_R))
	eq(main._seed, "WASDEX7K", "a restart plays the chosen seed again")
	eq(RND.floor_text(main.sim), first, "and the floor is the same again")
	# Back at the main menu the choice is dropped: the next normal run draws a fresh seed.
	main.to_title()
	eq(main._run_seed, "", "back at the menu: no chosen seed")
	check(main._seed != "WASDEX7K", "the room behind the menu has a fresh seed")
	main.queue_free()
	# Another seed gives another floor.
	var other = _game({"seed": "WASDEX7M"})
	await tree.physics_frame
	check(RND.floor_text(other.sim) != first, "another seed, another floor")
	other.queue_free()
	await tree.process_frame


## The daily seed through the game scene, with the pad: the game sets the day's code, the button
## fills it, Start and a character start that run.
func test_daily_seed_in_game() -> void:
	var main = _game({"show_front": "menu"})
	await tree.physics_frame
	var today := Challenges.daily_seed(int(Time.get_unix_time_from_system()))
	main._front.seed_entry = ""
	main._front.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	main._unhandled_input(_pad(JOY_BUTTON_A))
	eq(main._front.state, TitleMenu.S.SEED, "the seed screen")
	check(RngStreams.is_valid(main._front.daily_code), "the game set the day's seed")
	# (A day may turn between the two readings; then the code is yesterday's.)
	check(main._front.daily_code == today or main._front.daily_code == Challenges.daily_seed(int(Time.get_unix_time_from_system()) - DAY), "it is today's")
	var code: String = main._front.daily_code
	main._front.seed_cur = Vector2i(0, TitleMenu.SEED_ROWS)
	main._unhandled_input(_pad(JOY_BUTTON_A))
	eq(main._front.seed_entry, code, "A on the daily seed fills the boxes")
	main._unhandled_input(_pad(JOY_BUTTON_X))
	eq(main._front.seed_entry, code.substr(0, 7), "the pad's X erases")
	main._front.seed_type(code.substr(7))
	main._unhandled_input(_pad(JOY_BUTTON_START))
	eq(main._front.state, TitleMenu.S.CHARS, "the pad's Start: the characters")
	main._unhandled_input(_pad(JOY_BUTTON_A))
	eq(main.sim.rng.code, code, "the run plays the daily seed")
	main.queue_free()
	await tree.process_frame


func test_hud_shows_the_seed() -> void:
	var main = _game({"seed": "HUDSEED2"})
	await tree.physics_frame
	var hud = main._hud
	var version := tr("UI_VERSION") % str(ProjectSettings.get_setting("application/config/version", "?"))
	eq(hud.corner_lines(), ["Seed HUDSEED2  ·  " + version], "the corner: the seed before the version, nothing else")
	check(not hud.show_debug, "without F3")
	eq(hud.down_seed_lines(), [], "no down lines in play")
	hud.down_seed("HUDSEED2")
	eq(hud.down_seed_lines(), ["Seed HUDSEED2", tr("UI_SEED_REPLAY")], "down: the seed and how to replay it")
	hud.update_hud(hud.DOWN_SEED_TIME + 0.5, PackedStringArray())
	eq(hud.down_seed_lines(), [], "gone after a few seconds")
	# The draw code: the corner is drawn after the cinematic's early return (hidden in the quarter
	# 3 ending), the end-of-shift card and the down plate carry the seed and the hint.
	var src := FileAccess.get_file_as_string(HUD_SRC)
	var draw := src.substr(src.find("func _draw() -> void:"))
	draw = draw.substr(0, draw.find("\nfunc ", 10))
	var cine := draw.find("if cinematic:")
	var corner := draw.find("corner_lines()")
	check(cine >= 0 and corner > cine, "the HUD draws the corner lines, after the cinematic's return")
	check(draw.find("down_seed_lines()") > corner, "and the down lines")
	var card := src.substr(src.find("func _shift_card() -> void:"))
	card = card.substr(0, card.find("\nfunc ", 10))
	check(card.contains("seed_line()") and card.contains("UI_SEED_REPLAY"), "the end-of-shift card carries the seed and the hint")
	# In the game: going down sets the lines.
	main._started = true
	main.sim.player_dead = true
	main._dead_time = 0.0
	hud._down_seed_time = 0.0
	await tree.physics_frame
	await tree.physics_frame
	check(not hud.down_seed_lines().is_empty() and str(hud.down_seed_lines()[0]).contains("HUDSEED2"), "down in a run: the seed shows")
	main.queue_free()
	await tree.process_frame


func test_query_param() -> void:
	eq(StartParams.query_param("?floor=16&seed=ABCD2345", "floor"), "16", "floor")
	eq(StartParams.query_param("?floor=16&seed=ABCD2345", "seed"), "ABCD2345", "seed")
	eq(StartParams.query_param("floor=7", "floor"), "7", "without the question mark")
	eq(StartParams.query_param("?lightfx=1", "floor"), "", "absent")
	eq(StartParams.query_param("", "floor"), "", "an empty address")
	eq(StartParams.query_param("?floor", "floor"), "", "no value")
	eq(StartParams.query_param("?floor=3&floor=9", "floor"), "3", "the first wins")
	eq(StartParams.query_param("?seed=kant%20rfgh", "seed"), "kant rfgh", "percent-decoded")
	eq(StartParams.query_param("?seed=AB+CD", "seed"), "AB CD", "a plus is a space")
	eq(StartParams.query_param("?xfloor=5&floors=6", "floor"), "", "only the exact name")
	eq(StartParams.query_param("https://x.example/?floor=12#top", "floor"), "12", "a whole address")
	eq(StartParams.query_param("?floor=12#floor=3", "floor"), "12", "the fragment is no query")


func test_parse_floor() -> void:
	eq(StartParams.parse_floor("16"), 16, "16")
	eq(StartParams.parse_floor(" 1 "), 1, "1, trimmed")
	eq(StartParams.parse_floor("99"), 99, "99 is the last")
	for bad in ["", "0", "100", "-3", "abc", "16.5", "1e1", "0x10", "16; drop", "16abc"]:
		eq(StartParams.parse_floor(bad), 0, "'%s' is no floor" % bad)


func test_preview_file() -> void:
	eq(StartParams.preview_floor_in("start_floor=16\n"), 16, "one line")
	eq(StartParams.preview_floor_in("; PREVIEW ONLY\n\n[preview]\nstart_floor = 15\n"), 15, "comments, a section, spaces")
	eq(StartParams.preview_floor_in("start_floor=\"12\"\r\n"), 12, "quotes and a CR")
	eq(StartParams.preview_floor_in(""), 0, "an empty file names none")
	eq(StartParams.preview_floor_in("god_mode=true\n"), 0, "another key is ignored")
	eq(StartParams.preview_floor_in("start_floor=0\n"), 0, "0 is no floor")
	eq(StartParams.preview_floor_in("start_floor=250\n"), 0, "nor 250")
	eq(StartParams.preview_floor_in("#start_floor=9\n"), 0, "commented out")
	eq(StartParams.preview_floor("res://tests/no-such-preview.cfg"), 0, "an absent file: none")
	# v017 itself ships no preview.cfg; only a preview branch's PREVIEW ONLY commit adds one.
	check(not FileAccess.file_exists(StartParams.PREVIEW_PATH) or StartParams.preview_floor() > 0, "preview.cfg, when present, names a floor")
	# The export takes the file along when it is there.
	var presets := FileAccess.get_file_as_string("res://export_presets.cfg")
	var filters := 0
	for line in presets.split("\n"):
		if line.begins_with("include_filter="):
			filters += 1
			check(line.contains("preview.cfg"), "an export preset includes preview.cfg: %s" % line)
	check(filters >= 1, "the export presets have include filters")


func test_start_floor_precedence() -> void:
	eq(StartParams.start_floor("", 0), 1, "nothing: floor 1")
	eq(StartParams.start_floor("", 16), 16, "preview.cfg alone")
	eq(StartParams.start_floor("9", 16), 9, "the address wins over preview.cfg")
	eq(StartParams.start_floor("1", 16), 1, "also back down to floor 1")
	eq(StartParams.start_floor("9", 0), 9, "the address alone")
	eq(StartParams.start_floor("abc", 16), 16, "a bad address value falls to preview.cfg")
	eq(StartParams.start_floor("100", 0), 1, "a bad address value and no file: floor 1")
	eq(StartParams.start_floor("", 0, 4), 4, "the fallback (the debug knob) comes last")
	eq(StartParams.start_floor("", 16, 4), 16, "after preview.cfg")
	eq(StartParams.start_floor("2", 16, 4), 2, "and after the address")
	eq(StartParams.start_floor("", 0, 0), 1, "never below 1")
	check(StartParams.is_preview_start("5", 0) and StartParams.is_preview_start("", 5), "a later floor from either is a preview start")
	check(not StartParams.is_preview_start("", 0) and not StartParams.is_preview_start("1", 16), "floor 1 is not")


## In the game scene: the address starts new runs on its floor and seed, the session keeps no
## progress, the HUD says so; a challenge keeps its own start floor; --floor= still wins.
func test_preview_start_in_game() -> void:
	var main = _game({"address": "?floor=16&seed=prev-iew2", "no_seed": true})
	await tree.physics_frame
	eq(main._preview_floor, 16, "the address's floor")
	eq(main.sim.floor_index + 1, 16, "the run starts on floor 16")
	eq(main.sim.rng.code, StartParams.parse_seed("prev-iew2"), "on the address's seed")
	check(not main._keep_progress, "no progress is kept")
	eq(main._hud.preview_floor, 16, "the HUD knows it is a preview start")
	eq(main._hud.corner_lines().size(), 1, "not on the first screen (its card covers the corner)")
	main._unhandled_input(_key(KEY_T))
	check(main._started and not main._hud.waiting, "a key starts the run")
	eq(main._hud.corner_lines().size(), 2, "in play the corner says so")
	eq(main._hud.corner_lines()[1], tr("UI_PREVIEW_START") % 16, "with the line from the string table")
	main._unhandled_input(_key(KEY_R))
	eq(main.sim.floor_index + 1, 16, "a new run starts there again")
	eq(main.sim.rng.code, StartParams.parse_seed("prev-iew2"), "on the same seed")
	main.queue_free()
	# preview.cfg's floor (passed in; a test never reads the build's file), under the address.
	var cfg = _game({"preview_floor": 15})
	await tree.physics_frame
	eq(cfg.sim.floor_index + 1, 15, "preview.cfg alone: its floor")
	eq(cfg._hud.preview_floor, 15, "a preview start too")
	cfg.queue_free()
	var both = _game({"preview_floor": 15, "address": "?floor=3"})
	await tree.physics_frame
	eq(both.sim.floor_index + 1, 3, "the address wins over preview.cfg")
	both.queue_free()
	var down = _game({"preview_floor": 15, "address": "?floor=1"})
	await tree.physics_frame
	eq(down.sim.floor_index + 1, 1, "?floor=1 on a preview build: floor 1")
	eq(down._hud.preview_floor, 0, "and no preview line")
	eq(down._hud.corner_lines().size(), 1, "only the seed and the version")
	down.queue_free()
	var flag = _game({"preview_floor": 15, "floor": 2})
	await tree.physics_frame
	eq(flag.sim.floor_index + 1, 2, "--floor= (tests, screenshots) wins over both")
	eq(flag._hud.preview_floor, 0, "and is no preview start")
	flag.queue_free()
	# A normal game: floor 1, no line.
	var plain = _game()
	await tree.physics_frame
	eq(plain._preview_floor, 1, "no address, no file: no preview")
	eq(plain.sim.floor_index + 1, 1, "floor 1")
	eq(plain._hud.preview_floor, 0, "no preview line")
	plain.queue_free()
	await tree.process_frame


## The protection stays: the balance file's debug knobs are still read through Balance.debug()
## only, and the preview start does not go through it.
func test_debug_knobs_stay_debug_only() -> void:
	var src := FileAccess.get_file_as_string("res://game/balance.gd")
	var fn := src.substr(src.find("func debug(key: String)"))
	fn = fn.substr(0, fn.find("\nfunc ", 10))
	check(fn.contains("OS.is_debug_build()"), "Balance.debug() still asks for a debug build")
	var sp := ""
	for line in FileAccess.get_file_as_string("res://game/start_params.gd").split("\n"):
		if not line.strip_edges().begins_with("#"):
			sp += line + "\n"
	check(sp.contains("static func start_floor("), "start_params.gd read")
	check(not sp.contains("god_mode") and not sp.contains("one_hit_kills"), "start_params.gd reads no cheat knob")
	check(not sp.contains("balance.debug(") and not sp.contains("Balance."), "and never touches the balance file")
