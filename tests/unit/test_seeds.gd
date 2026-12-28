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


func test_cleaning_and_address_seed() -> void:
	eq(StartParams.clean_seed("kantrfgh"), "KANTRFGH", "lower case is upper-cased")
	eq(StartParams.clean_seed("  KANT-RFGH \n"), "KANTRFGH", "spaces and dashes are dropped")
	eq(StartParams.clean_seed("Seed KANTRFGH"), "KANTRFGH", "a leading 'Seed' label is no part of the code")
	eq(StartParams.clean_seed("seed: kant rfgh"), "KANTRFGH", "with a colon too")
	eq(StartParams.clean_seed("SEEDKANT"), "SEEDKANT", "but a code that starts with SEED stays whole")
	eq(StartParams.clean_seed("SEED"), "SEED", "and the bare word is four seed characters")
	eq(StartParams.clean_seed("K0ANT1RFGH"), "KANTRFGH", "0 and 1 are dropped, the rest kept")
	eq(StartParams.clean_seed("AB"), "AB", "never padded")
	eq(StartParams.clean_seed("O0I1L!?"), "", "nothing a seed has: empty")
	# The address: exactly a seed, or ignored.
	eq(StartParams.address_seed("kant-rfgh"), "KANTRFGH", "a seed with a dash and in lower case")
	eq(StartParams.address_seed("Seed KANTRFGH"), "KANTRFGH", "with its label")
	eq(StartParams.address_seed("AB"), "", "too short: ignored, not padded")
	eq(StartParams.address_seed("KANTRFGHXYZ"), "", "too long: ignored, not cut")
	eq(StartParams.address_seed(""), "", "nothing")
	eq(StartParams.address_seed("O0I1L"), "", "no seed characters")
	eq(RngStreams.new(StartParams.address_seed("kantrfgh")).code, "KANTRFGH", "and the run's streams carry it")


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
	m.seed_type("TRFGH")
	eq(m.seed_entry, "KANTRFGH", "the boxes fill to eight")
	m._notice_t = 0.0
	m.seed_type("X")
	eq(m.seed_entry, "KANTRFGH", "a ninth character does not go in")
	check(m._notice_t > 0.0 and m._notice == tr("UI_FRONT_SEED_FULL"), "and a line says the seed is full")
	# Pasting replaces what is there: the label and separators dropped.
	m.seed_paste("Seed wasd-ex7k")
	eq(m.seed_entry, "WASDEX7K", "a pasted 'Seed wasd-ex7k'")
	eq(m.seed_cur, Vector2i(TitleMenu.SEED_COLS / 2, TitleMenu.SEED_ROWS), "a whole seed pasted: the pick is on Start")
	m.seed_paste("abc")
	eq(m.seed_entry, "ABC", "a shorter paste replaces too")
	m.seed_paste("!!")
	eq(m.seed_entry, "ABC", "a paste without seed characters changes nothing")
	eq(m._notice, tr("UI_FRONT_SEED_BAD"), "and says why")
	m.seed_paste("KANTRFGH")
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
	eq(m.seed_entry, "DAYSEED2", "the boxes still hold it")
	m.press("back")
	eq(m.state, TitleMenu.S.MENU, "back: the main menu")
	m.menu_pick = TitleMenu.MENU_ITEMS.find("play")
	m.press("ok")
	eq(m.press("ok"), {"do": "start", "character": 0, "challenge": ""}, "a normal run carries no seed")
	# A click on a key (hit rects are filled by a draw; here by hand): the same path.
	m.press("back")
	m.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	m.press("ok")
	eq(m.seed_entry, "", "opened from the menu, the boxes are empty")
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
	for key in ["UI_SEED_REPLAY_ALL", "UI_FRONT_SEED_FULL", "UI_SHIFT_HOME_SEED", "UI_SHIFT_HOME_SEED_TOUCH", "UI_PREVIEW_NOT_SAVED", "UI_SEED_IGNORED",
			"UI_SEED", "UI_SEED_VERSION", "UI_SEED_REPLAY", "UI_PREVIEW_START", "UI_FRONT_SEED", "UI_FRONT_SEED_TITLE",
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
	main._front.seed_entry = "STALE222"
	main._front.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	main._unhandled_input(_key(KEY_ENTER))
	eq(main._front.state, TitleMenu.S.SEED, "the seed screen")
	eq(main._front.seed_entry, "", "with empty boxes")
	# W, A, S, D, E and X are menu keys elsewhere; here they type (those in the alphabet).
	for c in "wasdex22":
		main._unhandled_input(_key(OS.find_keycode_from_string(c.to_upper()), c.unicode_at(0)))
	eq(main._front.seed_entry, "WASDEX22", "the keyboard types into the boxes")
	eq(main._front.state, TitleMenu.S.SEED, "and W, A, S, D, E, X did not move the menu")
	main._unhandled_input(_key(KEY_BACKSPACE))
	var held := _key(KEY_BACKSPACE)
	held.echo = true
	main._unhandled_input(held)
	eq(main._front.seed_entry, "WASDEX", "backspace erases (and does not leave the screen), also held down")
	var held_k := _key(KEY_K, "k".unicode_at(0))
	held_k.echo = true
	main._unhandled_input(held_k)
	eq(main._front.seed_entry, "WASDEX", "a held letter does not repeat")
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
	check(main.is_seeded_run(main._seed), "it is a seeded run")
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


## The drawn keys and buttons from the keyboard (the real key path): the arrows pick, Space
## presses the picked key, Enter presses it too once the arrows moved the pick, Enter on the
## daily seed fills it in, Enter on Start starts.
func test_seed_screen_keys_and_buttons_from_the_keyboard() -> void:
	var main = _game({"show_front": "menu"})
	await tree.physics_frame
	main._front.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	main._unhandled_input(_key(KEY_ENTER))
	var f = main._front
	eq(f.state, TitleMenu.S.SEED, "the seed screen")
	eq(f.seed_cur, Vector2i.ZERO, "the pick starts on A")
	main._unhandled_input(_key(KEY_SPACE))
	eq(f.seed_entry, "A", "Space presses the picked key")
	main._unhandled_input(_key(KEY_RIGHT))
	main._unhandled_input(_key(KEY_ENTER))
	eq(f.seed_entry, "AB", "Enter presses the key the arrows went to")
	eq(f.state, TitleMenu.S.SEED, "and does not try to start")
	check(f._notice_t <= 0.0, "no 'a seed has 8 characters' line")
	main._unhandled_input(_key(KEY_DOWN))
	main._unhandled_input(_key(KEY_SPACE))
	eq(f.seed_entry, "AB" + RngStreams.ALPHABET[9], "down and Space: the key under B")
	# The erase key by the arrows.
	f.seed_cur = Vector2i(TitleMenu.SEED_COLS - 2, TitleMenu.SEED_ROWS - 1)
	main._unhandled_input(_key(KEY_RIGHT))
	main._unhandled_input(_key(KEY_ENTER))
	eq(f.seed_entry, "AB", "Enter on the erase key erases")
	# Typing gives Enter back to Start: too short, so the line.
	main._unhandled_input(_key(KEY_C, "c".unicode_at(0)))
	eq(f.seed_entry, "ABC", "typed")
	main._unhandled_input(_key(KEY_ENTER))
	eq(f.state, TitleMenu.S.SEED, "Enter after typing asks to start: too short")
	eq(f._notice, tr("UI_FRONT_SEED_SHORT") % 8, "the line says so")
	# The daily seed: down to the buttons' row, Enter fills it in (it does not start ABC).
	f.seed_cur = Vector2i(1, TitleMenu.SEED_ROWS - 1)
	main._unhandled_input(_key(KEY_DOWN))
	eq(f.seed_cur.y, TitleMenu.SEED_ROWS, "on the buttons' row, on the daily seed")
	main._unhandled_input(_key(KEY_ENTER))
	eq(f.seed_entry, f.daily_code, "Enter on the daily seed fills it in")
	eq(f.state, TitleMenu.S.SEED, "and stays on the screen")
	check(f.seed_cur.x >= TitleMenu.SEED_COLS / 2, "the pick is on Start")
	# Left again and Space: the daily seed again, over what is there.
	f.seed_entry = "ABCDEFGH"
	main._unhandled_input(_key(KEY_LEFT))
	main._unhandled_input(_key(KEY_SPACE))
	eq(f.seed_entry, f.daily_code, "Space on the daily seed replaces the boxes")
	main._unhandled_input(_key(KEY_ENTER))
	eq(f.state, TitleMenu.S.CHARS, "Enter on Start with 8 characters: the characters")
	eq(f.seed_code, f.daily_code, "with the daily seed")
	# The pick left on the daily seed by the arrows, then eight characters typed: Enter starts
	# the typed seed, it does not swap in the daily one.
	main._unhandled_input(_key(KEY_ESCAPE))
	for i in 8:
		main._unhandled_input(_key(KEY_BACKSPACE))
	f.seed_cur = Vector2i(4, TitleMenu.SEED_ROWS)
	main._unhandled_input(_key(KEY_LEFT))
	eq(f.seed_cur, Vector2i(0, TitleMenu.SEED_ROWS), "the arrows put the pick on the daily seed")
	for c in "typedab2":
		main._unhandled_input(_key(OS.find_keycode_from_string(c.to_upper()), c.unicode_at(0)))
	eq(f.seed_entry, "TYPEDAB2", "eight typed")
	eq(f.seed_cur, Vector2i(TitleMenu.SEED_COLS / 2, TitleMenu.SEED_ROWS), "the pick went to Start")
	main._unhandled_input(_key(KEY_ENTER))
	eq(f.state, TitleMenu.S.CHARS, "Enter starts")
	eq(f.seed_code, "TYPEDAB2", "the typed seed, not the daily one")
	# Eight keys picked one by one: the pick jumps to Start, Enter starts.
	main._unhandled_input(_key(KEY_ESCAPE))
	eq(f.state, TitleMenu.S.SEED, "Esc: back on the seed screen")
	for i in 8:
		main._unhandled_input(_key(KEY_BACKSPACE))
	f.seed_cur = Vector2i(2, 0)
	main._unhandled_input(_key(KEY_LEFT))
	for i in 8:
		main._unhandled_input(_key(KEY_SPACE if i < 7 else KEY_ENTER))
		if i < 7:
			eq(f.seed_cur, Vector2i(1, 0), "the pick stays on B")
	eq(f.seed_entry, "BBBBBBBB", "eight picked")
	eq(f.seed_cur, Vector2i(TitleMenu.SEED_COLS / 2, TitleMenu.SEED_ROWS), "the pick went to Start")
	main._unhandled_input(_key(KEY_ENTER))
	eq(f.state, TitleMenu.S.CHARS, "Enter starts")
	main.queue_free()
	await tree.process_frame


## The same seed with the same character is the same run for everybody: a seeded run draws from
## every item, whatever the file unlocked; a normal run still offers only what the file unlocked.
func test_seeded_run_is_the_same_for_every_file() -> void:
	var fresh = _game({"character": 2})
	var veteran = _game({"character": 2})
	await tree.physics_frame
	# The veteran's file: every achievement earned (in memory; a test writes no file).
	for it in veteran.pack.items:
		if str(it.unlock).begins_with("achievement:"):
			veteran.progress.earned[str(it.unlock).substr(12)] = true
	var all: int = fresh.pack.items.size()
	check(fresh.unlocked_items().size() < all, "a new file has locked items (%d of %d)" % [fresh.unlocked_items().size(), all])
	eq(veteran.unlocked_items().size(), all, "the veteran has them all")
	# A normal run: the file's own pool, as before.
	check(not fresh.is_seeded_run(fresh._seed), "a run on a fresh (or command-line) seed is no seeded run")
	eq(fresh.run_items(fresh._seed).size(), fresh.unlocked_items().size(), "a normal run offers only what the file unlocked")
	eq(fresh.sim.item_pool.size(), fresh.unlocked_items().size(), "and that is what the Core got")
	eq(fresh.start_actives(fresh._seed).size(), fresh.start_actives().size(), "its start items too")
	# A seeded run in both: the full pool, the same floors 1-3 and offers.
	var texts := []
	for g in [fresh, veteran]:
		g._run_seed = "SAMERVN2"
		g._seed = "SAMERVN2"
		g._new_run("SAMERVN2")
		check(g.is_seeded_run("SAMERVN2"), "a seeded run")
		eq(g.sim.item_pool.size(), all, "the Core got every item")
		var t := [RND.floor_text(g.sim)]
		for i in [1, 2]:
			g.sim.start_floor(i)
			t.append(RND.floor_text(g.sim))
		texts.append(t)
	eq(texts[0], texts[1], "a new file and a veteran: the same floors 1-3, chests and offers")
	check(str(texts[0]).contains("{"), "(the floors do carry offers)")
	eq(fresh.start_actives("SAMERVN2").size(), veteran.start_actives("SAMERVN2").size(), "and the same start items to draw from")
	# A challenge keeps its own rules: no seeded run, the file's pool.
	fresh._challenge = {"id": "x", "seed": "SAMERVN2"}
	check(not fresh.is_seeded_run("SAMERVN2"), "a challenge is no seeded run")
	fresh._challenge = {}
	# Another character on the same seed may differ (the kits differ): the texts say "and character".
	fresh.queue_free()
	veteran.queue_free()
	await tree.process_frame


## The daily seed through the game scene, with the pad: the game sets the day's code, the button
## fills it, Start and a character start that run.
func test_daily_seed_in_game() -> void:
	var main = _game({"show_front": "menu"})
	await tree.physics_frame
	var today := Challenges.daily_seed(int(Time.get_unix_time_from_system()))
	main._front.daily_code = "YESTERD2"
	main._front.menu_pick = TitleMenu.MENU_ITEMS.find("seed")
	main._unhandled_input(_pad(JOY_BUTTON_A))
	eq(main._front.state, TitleMenu.S.SEED, "the seed screen")
	check(main._front.daily_code != "YESTERD2", "opening the screen reads today's seed again (a game left open past midnight)")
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
	check(not hud.seeded, "a run on a command-line seed is a normal run")
	eq(hud.replay_line(), tr("UI_SEED_REPLAY_ALL"), "after a normal run: 'play this seed with every item', not 'replay it'")
	eq(hud.down_seed_lines(), ["Seed HUDSEED2", tr("UI_SEED_REPLAY_ALL")], "down after a normal run: the seed and that line")
	hud.update_hud(hud.DOWN_SEED_TIME + 0.5, PackedStringArray())
	eq(hud.down_seed_lines(), [], "gone after a few seconds")
	hud.down_seed("HUDSEED2")
	hud.reset_run()
	eq(hud.down_seed_lines(), [], "and gone when the next run starts")
	check(not hud.seed_kept, "a normal run: going home is a new seed")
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
	check(card.contains("seed_line()") and card.contains("replay_line()"), "the end-of-shift card carries the seed and the replay line")
	check(card.contains("UI_SHIFT_HOME_SEED") and card.contains("seed_kept"), "and says 'same seed again' on a chosen seed")
	for lang in ["en", "nl"]:
		TranslationServer.set_locale(lang)
		for key in ["UI_HINT_MOUSE", "UI_HINT_CLASSIC"]:
			check(not tr(key).to_lower().contains("new seed") and not tr(key).to_lower().contains("nieuwe seed"), "%s (%s) does not promise a new seed on R" % [key, lang])
	TranslationServer.set_locale("en")
	# A chosen seed: R within the plate's time starts the run again without the old plate.
	main._run_seed = "HUDSEED2"
	main._new_run("HUDSEED2")
	check(hud.seed_kept, "on a chosen seed the card says the same seed comes again")
	check(hud.seeded, "and it is a seeded run")
	eq(hud.replay_line(), tr("UI_SEED_REPLAY"), "after a seeded run: 'replay it'")
	hud.down_seed("HUDSEED2")
	eq(hud.down_seed_lines(), ["Seed HUDSEED2", tr("UI_SEED_REPLAY")], "down after a seeded run: the seed and 'replay it'")
	check(tr("UI_SEED_REPLAY") != tr("UI_SEED_REPLAY_ALL"), "two different lines")
	main._challenge = {"id": "x", "seed": "HUDSEED2"}
	main._new_run("HUDSEED2")
	check(not hud.seeded and hud.replay_line() == tr("UI_SEED_REPLAY_ALL"), "a challenge is no seeded run: the other line")
	main._challenge = {}
	main._new_run("HUDSEED2")
	main._run_seed = ""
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


## The decision main.gd takes its `_keep_progress` from: a normal session keeps progress, a
## preview session never does, and the old exclusions stand.
func test_keeps_progress() -> void:
	check(StartParams.keeps_progress({}, "", 0), "a normal session keeps progress")
	check(StartParams.keeps_progress({"seed": "KANTRFGH", "locale": "en"}, "", 0), "also with other settings")
	check(not StartParams.keeps_progress({}, "16", 0), "?floor=16: no progress")
	check(not StartParams.keeps_progress({}, "", 16), "preview.cfg on 16: no progress")
	check(not StartParams.keeps_progress({}, "2", 16), "both: no progress")
	check(StartParams.keeps_progress({}, "1", 16), "?floor=1 on a preview build: an ordinary session")
	check(StartParams.keeps_progress({}, "abc", 0), "a bad ?floor= is no preview")
	for key in ["bot", "no_progress", "no_settings"]:
		check(not StartParams.keeps_progress({key: true}, "", 0), "%s: no progress, as before" % key)
	check(not StartParams.keeps_progress({"screenshot": "x.png"}, "", 0), "a screenshot: none")
	check(not StartParams.keeps_progress({"show_front": "menu"}, "", 0), "a menu screenshot: none")
	# main.gd uses exactly this function (no second rule beside it).
	var src := FileAccess.get_file_as_string("res://game/main.gd")
	check(src.contains("_keep_progress = StartParams.keeps_progress(config, _web_param(\"floor\"), preview_cfg)"), "main.gd sets _keep_progress from it")
	eq(src.count("\t_keep_progress = "), 1, "and nowhere else")


## preview.cfg never reaches a release: the file may exist only in a preview build (the branch
## preview/<topic>, or ROGUELITE_PREVIEW=1 for a run by hand); the export marks such a build and
## the deploy script refuses it for the main site.
func test_preview_file_only_in_a_preview_build() -> void:
	check(StartParams.preview_file_allowed("1", []), "ROGUELITE_PREVIEW=1 allows it")
	check(StartParams.preview_file_allowed("", ["preview/lore4"]), "the branch preview/<topic> allows it")
	check(not StartParams.preview_file_allowed("", []), "nothing said: not allowed")
	check(not StartParams.preview_file_allowed("0", ["v017", "main", "154/merge", "playtest-v0.17", ""]), "v017, main, a pull request, a tag: not allowed")
	check(not StartParams.preview_file_allowed("", ["my-preview/x"]), "only a branch that starts with preview/")
	if FileAccess.file_exists(StartParams.PREVIEW_PATH):
		check(StartParams.preview_file_allowed(OS.get_environment("ROGUELITE_PREVIEW"), [OS.get_environment("GITHUB_REF_NAME")]),
			"res://preview.cfg is committed, and this is no preview build (branch '%s'): drop the PREVIEW ONLY commit, or set ROGUELITE_PREVIEW=1 on a preview branch's own worktree" % OS.get_environment("GITHUB_REF_NAME"))
	var wf := FileAccess.get_file_as_string("res://.github/workflows/export.yml")
	check(wf.contains("branch:preview/*) cp preview.cfg build/web/preview.txt"), "the export marks a preview build with preview.txt")
	check(wf.contains("only a preview/<topic> branch may carry it"), "and refuses preview.cfg on any other ref")
	var sh := FileAccess.get_file_as_string("res://tools/export/deploy-web.sh")
	var at := sh.find("[ -z \"$topic\" ] && [ -e \"$tmp/web/preview.txt\" ]")
	check(at > 0 and at < sh.find("wrangler"), "deploy-web.sh refuses a preview build for the main site, before it deploys")


## In the game scene: the address starts new runs on its floor and seed, the session keeps no
## progress, the HUD says so; a challenge keeps its own start floor; --floor= still wins.
func test_preview_start_in_game() -> void:
	var main = _game({"address": "?floor=16&seed=prev-jew2", "no_seed": true})
	await tree.physics_frame
	eq(main._preview_floor, 16, "the address's floor")
	eq(main.sim.floor_index + 1, 16, "the run starts on floor 16")
	eq(main.sim.rng.code, "PREVJEW2", "on the address's seed")
	check(not main._keep_progress, "no progress is kept")
	eq(main._hud.preview_floor, 16, "the HUD knows it is a preview start")
	eq(main._hud.corner_lines().size(), 1, "not on the first screen (its card covers the corner)")
	main._unhandled_input(_key(KEY_T))
	check(main._started and not main._hud.waiting, "a key starts the run")
	eq(main._hud.corner_lines().size(), 2, "in play the corner says so")
	eq(main._hud.corner_lines()[1], tr("UI_PREVIEW_START") % 16, "with the line from the string table")
	check(main._preview_session and main._hud.not_saved, "a preview session")
	# A challenge in a preview session keeps its own start floor, and is not saved either.
	var list: Array = Challenges.list(main.pack.meta)
	main._challenge = list[0]
	main._new_run(main._fresh_seed())
	eq(main.sim.floor_index + 1, int(list[0].get("start_floor", 1)), "a challenge starts on its own floor")
	eq(main._hud.preview_floor, 0, "no 'started on floor' line")
	main._hud.waiting = false
	eq(main._hud.corner_lines()[1], tr("UI_PREVIEW_NOT_SAVED"), "but the corner still says it is not saved")
	main._challenge = {}
	main._unhandled_input(_key(KEY_R))
	eq(main.sim.floor_index + 1, 16, "a new run starts there again")
	eq(main.sim.rng.code, "PREVJEW2", "on the same seed")
	main.queue_free()
	# A ?seed= that is no seed is ignored (a fresh seed), and the corner says so.
	var bad = _game({"address": "?seed=AB", "no_seed": true})
	await tree.physics_frame
	eq(bad._addr_seed, "", "?seed=AB is no seed")
	check(RngStreams.is_valid(bad.sim.rng.code) and bad.sim.rng.code != RngStreams.normalize("AB"), "the run is not on a padded AB")
	bad._hud.waiting = false
	eq(bad._hud.corner_lines(), [bad._hud.corner_lines()[0], tr("UI_SEED_IGNORED")], "the corner says the seed was ignored")
	bad.queue_free()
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
