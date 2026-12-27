extends TestCase
## Lore phase 1 (docs/plans/lore-q3.md; Mark, 26 Dec 2026: "opstartscherm iets meer iets
## visueels en nu ook richting lore/storybuilding"): title concept A (the violet rift in the window,
## the figure in the power cut) and the lore lines that point at the basement, in every language
## the theme ships. A test never writes a file.


func test_title_rift() -> void:
	var m := TitleMenu.new()
	m.pack = ThemePack.open("b_helpdesk")
	m._build_scene()
	eq(m._rift_x, 302, "the rift's x from theme.json title.rift")
	check(m._rift_tex != null and m._rift_cut_tex != null, "both looks of the rift are built")
	check(m._rift_figure != null, "the figure of the power cut is loaded")
	# The rift stays out of the calm sky behind the logo (the name must read).
	check(absf(m._rift_x - TitleMenu.WINDOW.size.x / 2.0) > 112.0 + 4.0, "the rift is outside the logo's calm sky")
	# A pale core on every row but the ends, and the power cut's glow reaches further.
	var lit := m._rift_tex.get_image()
	var cut := m._rift_cut_tex.get_image()
	for y in range(TitleMenu.RIFT_TOP + 3, TitleMenu.RIFT_BOTTOM - 2, 6):
		check(lit.get_pixel(m._rift_centre(y), y).a > 0.9, "the core on row %d" % y)
	var reach_lit := 0
	var reach_cut := 0
	for x in lit.get_width():
		reach_lit += 1 if lit.get_pixel(x, 30).a > 0.0 else 0
		reach_cut += 1 if cut.get_pixel(x, 30).a > 0.0 else 0
	check(reach_cut > reach_lit, "the glow widens in the power cut (%d > %d)" % [reach_cut, reach_lit])
	# The same every time: no RNG in the scene.
	var again := TitleMenu.new()
	again.pack = m.pack
	again._build_scene()
	eq(again._rift_tex.get_image().get_data(), lit.get_data(), "the rift is drawn the same every time")
	# Without a rift in the theme (or with a broken one), nothing changes.
	for bad in [null, true]:
		var plain := TitleMenu.new()
		plain.pack = ThemePack.open("b_helpdesk")
		var title: Dictionary = plain.pack.meta["title"].duplicate()
		if bad == null:
			title.erase("rift")
		else:
			title["rift"] = bad
		plain.pack.meta["title"] = title
		plain._build_scene()
		eq(plain._rift_x, -1, "no rift in the theme (%s): none drawn" % str(bad))
		check(plain._rift_tex == null and plain._rift_figure == null and plain._violet_glow.is_empty(), "nothing built for it")
		check(plain._skyline != null, "the rest of the scene still builds")
		plain.free()
	m.free()
	again.free()


func test_lore_lines_in_every_language() -> void:
	var f := FileAccess.open("res://themes/b_helpdesk/text.json", FileAccess.READ)
	var data = JSON.parse_string(f.get_as_text())
	var floors: Dictionary = data["Verdiepingen"]
	var found := {}
	for sec in floors.values():
		for key in sec:
			if str(key).begins_with("FLOORNOTE_"):
				for line in sec[key]:
					check(str(line.get("nl", "")) != "" and str(line.get("en", "")) != "", "%s: NL and EN" % key)
					if "Rack 0" in str(line["en"]) or "basement" in str(line["en"]) or "R&D" in str(line["en"]):
						found[key] = true
	for band in ["HELPDESK", "OPEN", "SERVICE", "SERVER", "BOARD", "CONCLAVE"]:
		check(found.has("FLOORNOTE_" + band), "a basement note on %s" % band)
	var lore: Array = data["Computers en notities"]["LORE"]
	var doorway := 0
	for line in lore:
		check(str(line.get("nl", "")) != "" and str(line.get("en", "")) != "", "terminal line: NL and EN")
		doorway += 1 if "project doorway" in str(line["en"]).to_lower() else 0
	eq(doorway, 2, "two terminal lines about Project Doorway")
