extends TestCase
## v0.13 art (Mark, 16 Dec 2026, on v0.12): the blowable computers' screens vary by department
## ("Mac-like on marketing, Windows-like on most, Linux-like on server/tech" as our own generic
## parodies), the lore terminal and the vending machines at the new scale (the terminal with
## skins), the mutations with eyes blink and go wide at an explosion, the player at the
## colleagues' size with every wearable on the same frame.


func _sim() -> CoreSim:
	return CoreSim.new({"seed": "ARTV0013", "items": [] as Array[ItemDef], "enemy_defs": [], "wave_sizes": [0], "god_mode": true})


func _layer(pack: ThemePack, sim: CoreSim) -> ObjectLayer:
	var l := ObjectLayer.new()
	l.pack = pack
	l.sim = sim
	return l


func test_every_screen_face_has_its_kinds_and_damage_stages() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var sim := _sim()
	var l := _layer(pack, sim)
	var faces := {}
	var table: Dictionary = pack.meta.get("screenOs", {})
	check(table.has("default"), "screenOs has a default")
	for band in table:
		if str(band).begins_with("_"):
			continue
		for f in table[band]:
			faces[f] = true
	for f in faces:
		for kind in ["screen", "crt", "tower"]:
			var key: String = l._face_key(kind, f)
			check(f == "grin" or key == kind + "@" + f, "computer %s has the %s face" % [kind, f])
			var base := l._t(key)
			check(base != null, "%s has a sprite" % key)
			for stage in ["_hit1", "_hit2"]:
				var t := l._t(key + stage)
				check(t != null and base != null and t.get_size() == base.get_size(), "%s%s exists at the same size" % [key, stage])
	# The suspicious monitor keeps its browser whatever the department.
	check(l._face_key("sus", "pane") == "sus", "the suspicious monitor keeps its own face")
	l.free()


func test_screen_faces_follow_the_department_and_are_stable() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var sim := _sim()
	var l := _layer(pack, sim)
	var count := func(band: String) -> Dictionary:
		sim.band = {"id": band}
		var got := {}
		for f in 12:
			sim.floor_index = f
			for r in 10:
				sim.room_index = r
				for k in 4:
					var face: String = l.screen_face(k)
					got[face] = int(got.get(face, 0)) + 1
		return got
	var mkt: Dictionary = count.call("marketing")
	var srv: Dictionary = count.call("server")
	var help: Dictionary = count.call("helpdesk")
	check(int(mkt.get("fruit", 0)) > int(mkt.get("pane", 0)) and int(mkt.get("fruit", 0)) > int(mkt.get("penguin", 0)), "marketing shows mostly the fruit (%s)" % mkt)
	check(int(srv.get("penguin", 0)) > int(srv.get("pane", 0)) and int(srv.get("penguin", 0)) > int(srv.get("fruit", 0)), "the server room shows mostly the penguin (%s)" % srv)
	check(int(help.get("pane", 0)) > int(help.get("grin", 0)) and int(help.get("grin", 0)) > 0, "most departments: mostly the window, the grin now and then (%s)" % help)
	sim.band = {"id": "server"}
	sim.floor_index = 3
	sim.room_index = 2
	check(l.screen_face(1) == l.screen_face(1), "the same computer keeps its face")
	l.free()


func test_terminal_skins_and_vending_at_the_new_scale() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var props: Dictionary = pack.meta.get("props", {})
	var skins: Array = props.get("terminal_skins", [])
	check(skins.size() >= 3, "three lore terminal skins")
	for k in skins:
		var t := pack.texture(str(props.get(k, "")))
		var lit := pack.texture(str(props.get(str(k) + "_lit", "")))
		check(t != null and lit != null and t.get_size() == lit.get_size(), "terminal skin %s has its lit look" % k)
		if t != null:
			check(t.get_height() >= 40, "terminal %s stands at the v0.12 scale (%d px tall)" % [k, t.get_height()])
			# The Core's corner footprint is 44 units = 22 px wide: the sprite stays close to it.
			check(t.get_width() <= RoomLayout.TERMINAL_SIZE.x / 2 + 8, "terminal %s is not wider than its footprint allows" % k)
	var sim := _sim()
	var l := _layer(pack, sim)
	var seen := {}
	for f in 8:
		sim.floor_index = f
		for r in 6:
			sim.room_index = r
			seen[l.terminal_skin()] = true
	check(seen.size() >= 3, "every skin shows up somewhere (%s)" % str(seen.keys()))
	l.free()
	for k in ["vending_snack", "vending_snack_lit", "vending_coffee", "vending_coffee_lit", "vending_empty"]:
		var t := pack.texture(str(props.get(k, "")))
		check(t != null and t.get_height() >= 54, "%s is about a colleague's height" % k)


func test_eyes_blink_now_and_then_and_go_wide_at_an_explosion() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var table: Dictionary = pack.meta.get("blink", {})
	for rel in ["wear/m-shadow.png", "wear/m-tentacle.png", "wear/m-eye3.png", "wear/m-eyes.png", "props/icon-schaduw.png", "props/icon-tentakel.png"]:
		check(table.has(rel), "%s has eye looks" % rel)
		var base := pack.texture(rel)
		for look in ["blink", "wide"]:
			var t := pack.texture(str(table.get(rel, {}).get(look, "")))
			check(t != null and base != null and t.get_size() == base.get_size(), "%s %s look at the same size" % [rel, look])
	# Shut a few ticks every few seconds; two salts do not blink in step; a replay is the same.
	var shut := 0
	var together := 0
	for t in 60 * 30:
		var a := Blink.look(t, 17)
		var b := Blink.look(t, 523)
		if a == "blink":
			shut += 1
			if b == "blink":
				together += 1
		check(a == Blink.look(t, 17), "the same tick gives the same look")
	check(shut >= 30 * Blink.SHUT / 5 and shut <= 60 * 30 / 8, "blinks now and then (%d shut ticks in 30 s)" % shut)
	check(together < shut, "two sprites do not blink in step")
	var until := Blink.startle([[Vector2(100, 100), 40.0]], Vector2(150, 120), 500, -1)
	check(until == 500 + Blink.WIDE and Blink.look(510, 17, until) == "wide", "an explosion nearby: wide eyes")
	check(Blink.startle([[Vector2(900, 500), 40.0]], Vector2(50, 50), 500, -1) == -1, "an explosion far away: nothing")


func test_player_at_the_colleagues_size_with_wearables_on_its_frame() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var sp := pack.texture(str(pack.meta["player"]["sprite"]))
	var frames := int(pack.meta["player"].get("frames", 1))
	var klant := pack.texture("characters/de-klant.png")
	check(sp.get_height() >= klant.get_height(), "the player is as tall as a colleague (%d / %d px)" % [sp.get_height(), klant.get_height()])
	for key in pack.meta.get("wear", {}):
		if str(key).begins_with("_"):
			continue
		var w := pack.texture(str(pack.meta["wear"][key]))
		# v0.14: a strip may have rows on top (a hat, rising hair); main.gd draws it bottom-centred.
		# v0.15f: the mutations (wear_behind) grew a wider frame round the figure.
		var grown: bool = (pack.meta.get("wear_behind", []) as Array).has(key)
		# Anim pass round 5: a worn piece has the player's walk frames and two idle frames
		# (main.gd WEAR_FRAMES), each the player's frame width (a mutation's wider).
		var wf := preload("res://game/main.gd").WEAR_FRAMES
		check(w != null and (w.get_width() == sp.get_width() / frames * wf or (grown and w.get_width() % wf == 0)) and w.get_height() >= sp.get_height(), "wearable %s is drawn on the player's frame" % key)
	for c in pack.meta.get("characters", {}).get("list", []):
		var t := pack.texture(str(c.get("sprite", "")))
		check(t != null and absi(t.get_height() - sp.get_height()) <= 4, "character %s at the same height" % c.get("id"))
		check(t.get_width() % frames == 0, "character %s strip splits into %d frames" % [c.get("id"), frames])
	var dagon := pack.texture("characters/de-dagon.png")
	check(dagon != null and dagon.get_height() >= klant.get_height(), "Dagon is big")
