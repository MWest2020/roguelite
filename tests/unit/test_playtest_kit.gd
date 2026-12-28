extends TestCase
## v0.17 the preview playtest kit (game/playtest_kit.gd; Mark, 28 Dec 2026, on preview-lore4:
## "we zijn zo zwak dat we geen enkele enemy aankunnen. Kun je floor 16 seeden met overpowered
## stats en items?") and the preview badge of the style slices ("Stijl A en B in preview zijn
## hetzelfde"). The kit must never open in a normal build: it counts only in a build that carries
## preview.cfg, the same guard as the preview file itself (test_seeds.gd). A test never writes a
## file.


func _game(extra := {}) -> Node:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "SEEDSAAA", "controls": "mouse", "locale": "en", "no_settings": true}
	main.config.merge(extra, true)
	tree.root.add_child(main)
	return main


static func _key(code: int) -> InputEventKey:
	var k := InputEventKey.new()
	k.keycode = code
	k.pressed = true
	return k


## The guard: no preview.cfg in the build, no kit, whatever the address or a text says.
func test_kit_only_in_a_preview_build() -> void:
	eq(StartParams.kit("op", "", false), "", "?kit=op without preview.cfg (a release): no kit")
	eq(StartParams.kit("", "kit=op\n", false), "", "a kit line counts only from the build's own preview.cfg")
	eq(StartParams.kit("OP", "kit=op\n", false), "", "nor both")
	eq(StartParams.kit("op", "start_floor=16\n", true), "op", "?kit=op in a preview build")
	eq(StartParams.kit("", "; PREVIEW ONLY\nstart_floor=16\nkit = op\n", true), "op", "preview.cfg's kit line")
	eq(StartParams.kit("", "start_floor=16\n", true), "", "a preview build without a kit line: none")
	eq(StartParams.kit("off", "kit=op\n", true), "", "?kit=off switches preview.cfg's kit off")
	eq(StartParams.kit("0", "kit=op\n", true), "", "and so does ?kit=0")
	eq(StartParams.kit("god", "", true), "", "an unknown kit is none")
	eq(StartParams.kit("", "kit=everything\n", true), "", "also in the file")
	eq(StartParams.kit("", "#kit=op\n", true), "", "commented out")
	# This branch is a release branch: it carries no preview.cfg, so the build's own reading is none.
	if not FileAccess.file_exists(StartParams.PREVIEW_PATH):
		eq(StartParams.kit("op", StartParams.preview_text(), FileAccess.file_exists(StartParams.PREVIEW_PATH)), "", "this build: no kit")
	# main.gd reads the kit through StartParams.kit and nothing else; its test key is no flag.
	var src := FileAccess.get_file_as_string("res://game/main.gd")
	eq(src.count("_kit = "), 1, "main.gd sets _kit in one place")
	check(src.contains("_kit = StartParams.kit(_web_param(\"kit\"), preview_text, present)"), "from StartParams.kit")
	check(not src.contains("\"--kit"), "no command-line flag opens the kit")
	check(not src.contains("c[\"preview_text\"]"), "nor sets the test's preview text")
	# The build id goes into preview.cfg only on a preview branch, in the export's workspace.
	var wf := FileAccess.get_file_as_string("res://.github/workflows/export.yml")
	check(wf.contains("[[ \"${GITHUB_REF_NAME}\" == preview/* ]]; then\n            printf '\\nbuild=%s\\n'"), "the export stamps the build only on preview/<topic>")


func test_preview_build_line() -> void:
	eq(StartParams.preview_build("start_floor=1\nstyle=a\n\nbuild=713f560\n"), "713f560", "the export's build line")
	eq(StartParams.preview_build("start_floor=1\n"), "", "none")
	eq(StartParams.preview_value_in("[x]\n; c\nstyle = \"b\"\n", "style"), "b", "quotes, spaces, a section")
	eq(SliceHud.badge_text("a", true, "713f560"), "STIJL A · build 713f560", "the slice's badge in a preview build")
	eq(SliceHud.badge_text("b", true, ""), "STIJL B", "without a build id")
	eq(SliceHud.badge_text("a", false, "713f560"), "", "never without preview.cfg")
	eq(SliceHud.badge_text("game", true, ""), "", "only for a look")


## The kit's items exist, are no active items (the card button stays the run's own), and the
## kit leaves the hero clearly stronger than a floor-1 start.
func test_kit_contents() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for kit in PlaytestKit.KITS:
		var ids: Array = PlaytestKit.ITEMS[kit]
		check(ids.size() >= 8, "%s: a full late-run kit (%d items)" % [kit, ids.size()])
		var seen := {}
		for id in ids:
			var it := pack.item(str(id))
			check(it != null, "%s: item %s exists" % [kit, id])
			if it != null:
				check(it.active.is_empty(), "%s: %s is no active item" % [kit, id])
				check(it.legendary.is_empty(), "%s: %s is no legendary (floor 16's own reward)" % [kit, id])
			check(not seen.has(id), "%s: %s once" % [kit, id])
			seen[id] = true
		eq(PlaytestKit.items(pack, kit).size(), ids.size(), "%s: items() gives them all" % kit)
	eq(PlaytestKit.items(pack, "nope").size(), 0, "an unknown kit gives nothing")


func _sim(pack: ThemePack) -> CoreSim:
	return CoreSim.new({"seed": "KANTRFGH", "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(),
		"wave_sizes": pack.balance.waves(), "room_templates": pack.room_templates, "band_templates": pack.band_templates, "floor": true,
		"item_pool": pack.base_items(), "floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
		"levels": pack.level_config()})


func test_kit_apply() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var bare := _sim(pack)
	bare.start_floor(15)
	var s := _sim(pack)
	s.start_floor(15)
	PlaytestKit.apply(s, pack, PlaytestKit.OP)
	eq(s.floor_index, 15, "still on floor 16")
	check(s.stats.get_stat("health") >= bare.stats.get_stat("health") * 2.5, "max uptime at least 2.5x (%.0f vs %.0f)" % [s.stats.get_stat("health"), bare.stats.get_stat("health")])
	eq(s.player_hp, s.stats.get_stat("health"), "a full bar")
	var dps := func(x: CoreSim) -> float: return x.stats.get_stat("damage") * x.stats.get_stat("fireRate")
	check(dps.call(s) >= dps.call(bare) * 3.0, "damage x fire rate at least 3x (%.1f vs %.1f)" % [dps.call(s), dps.call(bare)])
	check(s.stats.get_stat("range") > bare.stats.get_stat("range"), "a longer range")
	check(not s.god_mode, "god mode starts off")
	check(s.stats.all_finite(), "finite stats")
	eq(s.held.size(), PlaytestKit.ITEMS[PlaytestKit.OP].size(), "the hero carries the kit (the boost is a perk, no item)")
	PlaytestKit.apply(bare, pack, "")
	eq(bare.held.size(), 0, "no kit: nothing changes")


## In the game: a preview build with `start_floor=16` and `kit=op` starts on floor 16 with the kit,
## god mode off, G switches it; the corner says so; nothing is saved.
func test_kit_in_game() -> void:
	var main = _game({"preview_text": "start_floor=16\nkit=op\nbuild=abc1234\n", "preview_floor": 16})
	await tree.physics_frame
	eq(main._kit, "op", "the kit from preview.cfg")
	eq(main.sim.floor_index + 1, 16, "floor 16")
	var held: Array = main.sim.held.map(func(it): return it.id)
	check(PlaytestKit.ITEMS["op"].all(func(id): return held.has(id)), "with the kit's items")
	check(not main.sim.god_mode, "god mode off")
	check(not main._keep_progress, "nothing saved")
	main._unhandled_input(_key(KEY_T))
	check(main._started, "a key starts the run")
	main._unhandled_input(_key(KEY_G))
	check(main.sim.god_mode and main._hud.kit_god, "G: god mode on")
	var lines: Array = main._hud.corner_lines()
	check(lines.has(tr("UI_KIT_LINE") % ["OP", tr("UI_KIT_GOD_STATE_ON")]), "the corner names the kit and god mode: %s" % str(lines))
	check(lines.has(tr("UI_PREVIEW_BUILD") % "abc1234"), "and the build")
	main._unhandled_input(_key(KEY_G))
	check(not main.sim.god_mode, "G again: off")
	main.queue_free()
	await tree.process_frame
	# The same address on a build without preview.cfg (a release): no kit, no god key.
	var rel = _game({"address": "?floor=16&kit=op"})
	await tree.physics_frame
	eq(rel._kit, "", "no kit without preview.cfg")
	check(not rel.sim.perks.any(func(p): return p.id.begins_with("perk_playtest_kit")), "no kit boost")
	check(not rel._hud.corner_lines().any(func(l): return l.begins_with("Playtest kit")), "no kit line")
	rel._unhandled_input(_key(KEY_T))
	rel._unhandled_input(_key(KEY_G))
	check(not rel.sim.god_mode, "G does nothing")
	rel.queue_free()
	await tree.process_frame
