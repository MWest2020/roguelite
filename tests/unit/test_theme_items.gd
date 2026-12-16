extends TestCase
## Schema validation of every item file in every Theme Pack (spec §11 test 2, AGENTS.md rule 4),
## plus the theme's own data: string tables complete in NL and EN, enemy definitions, skins.

const THEMES_WITH_ITEMS := ["b_helpdesk"]


func test_items_validate() -> void:
	for theme_id in THEMES_WITH_ITEMS:
		var pack := ThemePack.open(theme_id)
		for e in pack.errors:
			fail("%s: %s" % [theme_id, e])
		check(pack.items.size() >= 10, "%s has %d items (M1 needs about 10)" % [theme_id, pack.items.size()])
		eq(pack.items.size(), pack.item_dicts.size(), "%s: every item file became an ItemDef" % theme_id)


func test_every_module_has_an_item() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var used := {}
	for it in pack.items:
		for m in it.modules:
			used[m["module"]] = true
	for mid in ModuleRegistry.ids():
		check(used.has(mid), "no Theme B item wires module %s" % mid)


func test_string_tables_complete() -> void:
	# The theme's text is text.json since 7 Dec 2026 (test_balance.gd checks it); the UI table here.
	for path in ["res://game/i18n/ui.csv"]:
		var f := FileAccess.open(path, FileAccess.READ)
		if not check(f != null, "%s opens" % path):
			continue
		var header := f.get_csv_line()
		check("en" in header and "nl" in header, "%s has en and nl columns" % path)
		var seen := {}
		while not f.eof_reached():
			var row := f.get_csv_line()
			if row.size() < 2 or row[0].is_empty():
				continue
			check(not seen.has(row[0]), "%s: duplicate key %s" % [path, row[0]])
			seen[row[0]] = true
			for c in range(1, header.size()):
				check(c < row.size() and not row[c].strip_edges().is_empty(), "%s: %s has no %s text" % [path, row[0], header[c]])
	var pack := ThemePack.open("b_helpdesk")
	for id in StatusTable.CORE_IDS:
		check(("STATUS_" + id.to_upper()) in pack.string_keys, "status %s has a theme name" % id)
	for def in pack.enemies:
		check(def.get("name", "") in pack.string_keys, "enemy %s has a name string" % def.get("id"))


func test_theme_assets_present() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for mode in ["bullet", "laser"]:
		check(pack.meta.get("projectileDefaults", {}).has(mode), "projectileDefaults.%s" % mode)
	for mode in pack.meta.get("projectileDefaults", {}):
		check(pack.texture(pack.meta["projectileDefaults"][mode]) != null, "default skin for %s loads" % mode)
	var shots: Dictionary = pack.meta.get("enemyShots", {})
	check(not shots.is_empty(), "the theme draws at least one enemy shot")
	# v0.13: besides the Core shapes the table holds looks (theme.json enemyShotLooks).
	var looks := {}
	for id in pack.meta.get("enemyShotLooks", {}):
		for sh in pack.meta["enemyShotLooks"][id]:
			looks[str(pack.meta["enemyShotLooks"][id][sh])] = true
	for shape in shots:
		check(shape in EnemyShotPool.SHAPES or looks.has(shape), "enemy shot %s is a Core shape or a look in use" % shape)
		check(pack.texture(shots[shape]["sprite"]) != null, "enemy shot %s sprite loads" % shape)
	var table: Dictionary = ThemePack._read_json(pack.dir + pack.meta["enemies"]).get("attacks", {})
	for attack_id in table:
		if not attack_id.begins_with("_"):
			check(shots.has(table[attack_id].get("shape", "circle")), "attack %s's shot shape has a sprite" % attack_id)
	for def in pack.enemies:
		check(pack.texture(def["sprite"]) != null, "enemy %s sprite loads" % def.get("id"))
		check(def.get("behaviour") in ["chase", "ranged", "flank"], "enemy %s has a Core behaviour" % def.get("id"))


## Style guide §4.3 on the real items: Mulder + Tentakel-muis = mouse skin, no trail since v0.4
## (Mark: the mouse with its wavy cable trail "looked like sperm cells"; the cable is in the sprite);
## add the Laserpointer = beams (the theme's beam skin fits laser).
func test_theme_look_rule() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var b := Build.new([pack.item("b_mulder"), pack.item("b_tentakel_muis")] as Array[ItemDef])
	eq(b.skin.get("item"), "b_tentakel_muis", "mouse skin")
	eq(b.trail, "", "no trail behind the mouse (v0.4)")
	b = Build.new([pack.item("b_mulder"), pack.item("b_tentakel_muis"), pack.item("b_laserpointer")] as Array[ItemDef])
	eq(b.render_mode, "laser", "laser mode")
	eq(b.skin.get("item"), "b_laserpointer", "the Laserpointer's beam skin")


## Review of PR #8: the pre-rendered right-angle frames are exact pixel copies of the sprite
## (odd sizes are padded), so 1-pixel details such as the bad ticket's torn ends and the player
## ticket's perforation survive in the game, not only in the art sheet.
func test_atlas_right_angles_are_exact() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var dir := "res://themes/b_helpdesk/projectiles"
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".png"):
			continue
		var src := SpriteAtlas.pad_even(pack.texture("projectiles/" + f).get_image())
		var atlas := SpriteAtlas.build(src, true).texture.get_image()
		var s := atlas.get_height()
		var ox := (s - src.get_width()) / 2
		var oy := (s - src.get_height()) / 2
		var diff := 0
		for y in src.get_height():
			for x in src.get_width():
				var a := src.get_pixel(x, y)
				var b := atlas.get_pixel(ox + x, oy + y)
				if (a.a > 0.5) != (b.a > 0.5) or (a.a > 0.5 and not a.is_equal_approx(b)):
					diff += 1
		eq(diff, 0, "%s frame 0 differs from the sprite in %d pixels" % [f, diff])
		# Frame 8 (180 degrees) is the sprite mirrored both ways.
		var diff8 := 0
		for y in src.get_height():
			for x in src.get_width():
				var a := src.get_pixel(src.get_width() - 1 - x, src.get_height() - 1 - y)
				var b := atlas.get_pixel(8 * s + ox + x, oy + y)
				if (a.a > 0.5) != (b.a > 0.5):
					diff8 += 1
		eq(diff8, 0, "%s frame 8 differs from the rotated sprite in %d pixels" % [f, diff8])


## v0.2.1 (Mark: "more different oneliners from the roles"): every enemy type has its own voice,
## 10 to 15 lines in each language, short enough for a speech bubble, and no line twice. Since
## 7 Dec 2026 Mark adds lines himself (text.json), so there is no upper bound any more.
func test_barks_per_role() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var seen := {}
	var prefixes := ["BARK_SUPPORT_"]
	for def in pack.enemies:
		prefixes.append("BARK_%s_" % str(def.get("id", "")).to_upper())
	for prefix in prefixes:
		var n := pack.count_keys(prefix)
		check(n >= 10, "%s has at least 10 one-liners, got %d" % [prefix, n])
		for lang in ["en", "nl"]:
			TranslationServer.set_locale(lang)
			for k in n:
				var line := TranslationServer.translate("%s%d" % [prefix, k])
				check(line != "%s%d" % [prefix, k], "%s%d has %s text" % [prefix, k, lang])
				check(line.length() <= 56, "%s%d (%s) fits a bubble: %s" % [prefix, k, lang, line])
				check(not seen.has(line), "%s%d (%s) is not a repeat: %s" % [prefix, k, lang, line])
				seen[line] = true
	TranslationServer.set_locale("en")
