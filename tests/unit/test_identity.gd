extends TestCase
## v0.5 per-floor identity (Mark's playtest of v0.4: "Elke floor moet specifieke humor / notes /
## quirks hebben die passen bij die floor"; "Speech van de enemies moet naarmate ze veranderen in
## Eldritch wezen verzinken in eldritch speech... enkel kreten overhouden"): every band has its own
## notes, screens, intercom lines and quirk; quirks change the floor; the colleagues' speech sinks
## into eldritch syllables and, on the deepest floors, cries.

const FLOOR := preload("res://tests/unit/test_floor.gd")


func test_every_band_has_its_own_texts() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var cfg := pack.floor_config({})
	for band in cfg["floors"]:
		var id := str(band["id"]).to_upper()
		# v0.7: at least four (was six): only lines a separate judge rated 4-5 ship, and a floor
		# with four funny notes beats one with six polite ones (docs/explanation/humour-method.md).
		check(pack.count_keys("FLOORNOTE_%s_" % id) >= 4, "%s: four floor notes" % id)
		# Every band has as many screens as the Helpdesk: the computers' note counts them there.
		eq(pack.count_keys("SCREEN_%s_" % id), pack.count_keys("SCREEN_HELPDESK_"), "%s: as many screens as the Helpdesk" % id)
		check(pack.count_keys("PA_%s_" % id) >= 3, "%s: three intercom lines" % id)
		check(("QUIRK_" + id) in pack.string_keys, "%s: a quirk banner" % id)
		check(band.has("speech"), "%s: a speech level" % id)
		var kinds: Array = band["notes"].map(func(n): return n[0])
		check("floor" in kinds and "egg" in kinds, "%s: its own notes and the easter egg can appear" % id)
	check(pack.count_keys("NOTE_EGG_") >= 6, "easter eggs")
	check(pack.count_keys("ELDRITCH_SYL_") >= 12 and pack.count_keys("ELDRITCH_CRY_") >= 12, "eldritch syllables and cries")


func test_floor_notes_turn_up() -> void:
	# v0.12: twenty first floors (the larger furniture changed the layout draws, and six floors
	# happened to roll few of the 45 % notes; about 0.42 a normal room over 30 seeds).
	var seen := 0
	for k in 20:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(10300 + k))
		for r in s.floor.rooms:
			for n in r.notes:
				if n[0] == "floor":
					seen += 1
	check(seen >= 12, "floor notes in twenty floors (%d)" % seen)


func test_quirks_change_the_floor() -> void:
	var s := FLOOR.floor_sim("QUIRKS01")
	var plain := s.speed_mult
	s.start_floor(1)
	# The open-plan office (floor 2) is noisier: its enemies are a little faster than the scaling
	# alone would make them.
	var sc: Dictionary = s.floor_cfg["scale"]
	check(s.speed_mult > (1.0 + float(sc["speed"]) * 1) * 1.05, "the open office's quirk speeds up the enemies (%.3f, floor 1 %.3f)" % [s.speed_mult, plain])
	s.start_floor(4)
	check(s.speed_mult < (1.0 + float(sc["speed"]) * 4) * 0.95, "the hold music slows them on customer service")
	s.start_floor(5)
	eq(s.quirk("screen_hp"), 0.6, "computers burst sooner in the server room")
	s.start_floor(8)
	check(s._range_px > s.stats.get_stat("range") * 1.1, "the shots fly further above the clouds")


func test_speech_sinks_into_cries() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var hud: Control = preload("res://game/hud.gd").new()
	hud.pack = pack
	var s := FLOOR.floor_sim("SPEECH01")
	hud.sim = s
	var line := "This was supposed to go live yesterday and nobody told me"
	eq(hud.speak(line, 7), line, "floor 1: the colleagues talk as written")
	s.band = s.band.duplicate()
	s.band["speech"] = 2
	var half: String = hud.speak(line, 7)
	check(half != line and half.ends_with("..."), "deeper: half the words are eldritch")
	eq(hud.speak(line, 7), half, "the same speaker, the same words")
	s.band["speech"] = 3
	var cry: String = hud.speak(line, 7)
	var cries := []
	for k in pack.count_keys("ELDRITCH_CRY_"):
		cries.append(tr("ELDRITCH_CRY_%d" % k))
	check(cry in cries, "the deepest floors: only a cry (%s)" % cry)
	hud.free()
