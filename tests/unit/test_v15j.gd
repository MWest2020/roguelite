extends TestCase
## v0.15j (Mark's answer of 19 Dec 2026: "Ik denk heel af en toe gewoon 1-2 woorden per enemy type"):
## every colleague type has a few lines of one or two words (text.json WORD_<ID>_n, NL and EN);
## the HUD shows one now and then in a small bubble: rare, short-lived, never over another bubble.
## And M5 of 18 Dec (default TRIM): the certificates of a run's first seconds come as one toast.

const FLOOR := preload("res://tests/unit/test_floor.gd")
const HUD := preload("res://game/hud.gd")
const MAIN := preload("res://game/main.gd")


func _words(text: String) -> int:
	return text.strip_edges().split(" ", false).size()


## The WORD_<ID> lists of text.json, wherever they are in its groups: key -> [{nl, en}].
func _word_lists(group: Dictionary, out: Dictionary) -> void:
	for k in group:
		if str(k).begins_with("WORD_") and group[k] is Array:
			out[str(k)] = group[k]
		elif group[k] is Dictionary:
			_word_lists(group[k], out)


func test_every_type_has_its_few_words() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var text = JSON.parse_string(FileAccess.get_file_as_string("res://themes/b_helpdesk/text.json"))
	var lists := {}
	_word_lists(text, lists)
	var total := 0
	for def in pack.enemy_defs():
		var key := "WORD_%s" % str(def.get("id", "")).to_upper()
		check(pack.count_keys(key + "_") >= 2, "%s has at least two short lines" % def.get("id", ""))
		for line in lists.get(key, []):
			total += 1
			for loc in ["nl", "en"]:
				var t := str(line.get(loc, ""))
				check(not t.is_empty(), "%s: a %s line" % [key, loc])
				check(_words(t) <= 2, "%s (%s) is one or two words: %s" % [key, loc, t])
				check(t.length() <= 22, "%s (%s) fits a small bubble: %s" % [key, loc, t])
	check(total >= 80, "about three lines per type (%d)" % total)


func test_words_are_rare_and_never_over_another_bubble() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var s: CoreSim = FLOOR.floor_sim("V15JWORD")
	for k in 4:
		s._add_enemy(k, s.player_pos + Vector2(120 + 40 * k, 60))
	var h = HUD.new()
	h.pack = pack
	h.sim = s
	var dt := 0.1
	var starts: Array[float] = []
	var shown := 0.0
	var was := false
	for i in 3000:  # 300 s
		h._update_barks(dt)
		var words: Array = h._barks.filter(func(b): return str(b[1]).begins_with("WORD_"))
		if not words.is_empty():
			check(h._barks.size() == 1 and h._free_bubbles.is_empty() and h._taunts.is_empty(), "a word is the only bubble up")
			shown += dt
			if not was:
				starts.append(i * dt)
		was = not words.is_empty()
	check(starts.size() >= 5 and starts.size() <= 18, "in five minutes a handful of words (%d), not a stream" % starts.size())
	for k in range(1, starts.size()):
		check(starts[k] - starts[k - 1] >= HUD.WORD_GAP.x - 0.01, "at least %.0f s between two words (%.1f)" % [HUD.WORD_GAP.x, starts[k] - starts[k - 1]])
	check(shown <= starts.size() * (HUD.WORD_TIME + 0.11), "each shows for a moment only")
	h.free()


func test_another_bubble_takes_a_words_place() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var s: CoreSim = FLOOR.floor_sim("V15JDROP")
	s._add_enemy(0, s.player_pos + Vector2(120, 60))
	var h = HUD.new()
	h.pack = pack
	h.sim = s
	h._barks.append([s.enemies.id[0], "WORD_DE_KLANT_0", HUD.WORD_TIME])
	h.free_bubble(Vector2(100, 100), "x")
	check(h._barks.filter(func(b): return str(b[1]).begins_with("WORD_")).is_empty(), "a line over the player makes the word go")
	h._free_bubbles.clear()
	h._barks.append([s.enemies.id[0], "WORD_DE_KLANT_0", HUD.WORD_TIME])
	h.taunt(0, "x")
	check(h._barks.filter(func(b): return str(b[1]).begins_with("WORD_")).is_empty(), "a boss taunt makes the word go")
	h.free()


func test_no_word_while_anything_else_is_up() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var s: CoreSim = FLOOR.floor_sim("V15JHOLD")
	s._add_enemy(0, s.player_pos + Vector2(120, 60))
	var h = HUD.new()
	h.pack = pack
	h.sim = s
	var setups := {
		"a bubble over the player": func(): h._free_bubbles = [[Vector2(10, 10), "x", 2.0]],
		"a boss taunt": func(): h._taunts = [[0, "x", 2.0]],
		"a rival's reply waiting": func(): h._reply = [s.enemies.id[0], "x", 2.0],
		"a floor banner": func(): h._banner_time = 2.0,
		"a title card": func(): h._intro_time = 2.0,
	}
	for what in setups:
		h._free_bubbles.clear()
		h._taunts.clear()
		h._reply = []
		h._banner_time = 0.0
		h._intro_time = 0.0
		h._barks.clear()
		setups[what].call()
		h._word_wait = 0.0
		check(not h._words(s.rng.visual, 0.1), "no word while %s is up" % what)
	h.free()


func test_the_first_certificates_come_as_one_toast() -> void:
	var start_end := int(ceil(MAIN.CERT_START_WINDOW / CoreSim.DT))
	check(not MAIN.cert_toast_due(60, -1.0, 3), "three certificates one second into a run: no toast yet")
	check(not MAIN.cert_toast_due(start_end - 1, -1.0, 9), "nor just before the window ends")
	check(MAIN.cert_toast_due(start_end, -1.0, 9), "then one toast for all of them")
	check(not MAIN.cert_toast_due(start_end + 600, 0.5, 1), "later in the run a new one still waits its moment")
	check(MAIN.cert_toast_due(start_end + 600, -0.1, 1), "and then has its own toast, as before")
	check(not MAIN.cert_toast_due(start_end + 600, -1.0, 0), "nothing gathered, nothing shown")
	check(MAIN.cert_toast_due(120, 0.5, 2, true), "a run that ends inside the window still shows its certificates")
