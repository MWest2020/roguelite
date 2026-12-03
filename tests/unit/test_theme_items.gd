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
	for path in ["res://themes/b_helpdesk/i18n/strings.csv", "res://game/i18n/ui.csv"]:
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
	for shape in shots:
		check(shape in EnemyShotPool.SHAPES, "enemy shot %s is a Core shape" % shape)
		check(pack.texture(shots[shape]["sprite"]) != null, "enemy shot %s sprite loads" % shape)
	for def in pack.enemies:
		if def.has("shot"):
			check(shots.has(def["shot"].get("shape", "circle")), "enemy %s's shot shape has a sprite" % def.get("id"))
	for def in pack.enemies:
		check(pack.texture(def["sprite"]) != null, "enemy %s sprite loads" % def.get("id"))
		check(def.get("behaviour") in ["chase", "ranged"], "enemy %s has a Core behaviour" % def.get("id"))


## Style guide §4.3 on the real items: Mulder + Tentakel-muis = mouse skin with the cable trail;
## add the Laserpointer = beams (the theme's beam skin fits laser).
func test_theme_look_rule() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var b := Build.new([pack.item("b_mulder"), pack.item("b_tentakel_muis")] as Array[ItemDef])
	eq(b.skin.get("item"), "b_tentakel_muis", "mouse skin")
	eq(b.trail, "cable", "cable trail")
	b = Build.new([pack.item("b_mulder"), pack.item("b_tentakel_muis"), pack.item("b_laserpointer")] as Array[ItemDef])
	eq(b.render_mode, "laser", "laser mode")
	eq(b.skin.get("item"), "b_laserpointer", "the Laserpointer's beam skin")
