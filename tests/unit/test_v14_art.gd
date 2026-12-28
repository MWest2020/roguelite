extends TestCase
## v0.14 art (Mark, 17 Dec 2026, on v0.13): everything still in the old format gets the v0.13
## detail pass (NPCs, bosses, the Greats, C.T.H.U.L.H.U., De Melding, the familiars), wearable
## items show on the character (the Headhunter's Hat first), and the new sprites the content uses:
## The Picket Line, Karen's yell pose, the Super Senior tiers, the new item icons and shot skins.

const DETAILED := [
	"npc-collega", "npc-concierge", "npc-kantine", "boss-manager", "boss-hr", "boss-kater", "boss-ambitie",
	"boss-klant", "boss-ceo", "boss-cfo", "boss-cto", "boss-purpose", "boss-purpose-grijs", "boss-printer",
	"great-meeting", "great-deepsea", "great-deadline", "boss-cthulhu", "snort", "snorkast", "de-melding",
]
const ICONS := ["lanyard", "papiersnijder", "paraplu", "nietpistool", "elastiek", "mok", "versnipperaar",
	"lokaal-model", "promotiebrief"]
const SHOTS := ["staple", "rubberband", "mug", "confetti", "crescent"]


func test_old_format_sprites_got_the_detail_pass() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for n in DETAILED:
		var t := pack.texture("characters/%s.png" % n)
		check(t != null, "%s exists" % n)
		if t == null:
			continue
		check(t.get_width() % 4 == 0, "%s splits into four frames" % n)
	# The NPCs stand at the colleagues' height now (they were a head shorter).
	var klant := pack.texture("characters/de-klant.png")
	for n in ["npc-collega", "npc-concierge", "npc-kantine"]:
		var t := pack.texture("characters/%s.png" % n)
		check(t != null, "%s exists" % n)
		if t != null:
			check(absi(t.get_height() - klant.get_height()) <= 3, "%s as tall as a colleague (%d / %d)" % [n, t.get_height(), klant.get_height()])
	# Same footprint for the bosses: within two pixels of v0.13 (the hitboxes are the Core's).
	var before := {"boss-manager": Vector2i(200, 76), "boss-hr": Vector2i(200, 72), "boss-klant": Vector2i(192, 77),
		"boss-printer": Vector2i(264, 90), "boss-cthulhu": Vector2i(244, 108), "boss-purpose": Vector2i(224, 80)}
	for n in before:
		var t := pack.texture("characters/%s.png" % n)
		check(t != null, "%s exists" % n)
		if t != null:
			check(absi(t.get_height() - before[n].y) <= 2 and absi(t.get_width() - before[n].x) <= 32,
				"%s keeps its footprint (%dx%d)" % [n, t.get_width(), t.get_height()])
	# The canteen host's eldritch stages and the bosses' third stage came along.
	for n in ["npc-kantine-e1", "npc-kantine-e2", "npc-kantine-e3", "boss-klant-c3", "boss-printer-c3", "de-melding-c3"]:
		check(pack.texture("characters/%s.png" % n) != null, "%s exists" % n)


func test_wearable_items_show_on_the_character() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var wear: Dictionary = pack.meta.get("wear", {})
	var sp := pack.texture(str(pack.meta["player"]["sprite"]))
	var want := {"b_jagershoed": "hat", "b_de_headhunter": "hat", "b_verse_oorkussens": "headset",
		"b_rollerblades": "skates", "b_hoverboard": "board", "b_vijfkilotoetsenbord": "keyboard",
		"b_telescoopwijzer": "pointer"}
	var by_id := {}
	for it in pack.items:
		by_id[it.id] = it
	for id in want:
		var it: ItemDef = by_id.get(id, null)
		check(it != null and str(it.visual.get("wear", "")) == want[id], "%s is worn as %s" % [id, want[id]])
	# Every item's wear key resolves to a strip on the player's frame width.
	for it in pack.items:
		var w = it.visual.get("wear", null)
		if w == null:
			continue
		check(wear.has(str(w)), "%s: wear key %s is in theme.json" % [it.id, w])
		var t := pack.texture(str(wear.get(str(w), "")))
		# v0.15f: the mutations' strips are wider (their frame grew round the figure, theme.json
		# wear_behind); every strip still splits into the player's frames.
		var grown: bool = (pack.meta.get("wear_behind", []) as Array).has(str(w))
		# (anim pass round 5: a worn strip has the player's walk frames and two idle frames, main.gd WEAR_FRAMES)
		var wf := preload("res://game/main.gd").WEAR_FRAMES
		var pf := int(pack.meta["player"].get("frames", 1))
		check(t != null and (t.get_width() == sp.get_width() / pf * wf or (grown and t.get_width() % wf == 0 and t.get_width() / wf > sp.get_width() / pf)) \
			and t.get_height() >= sp.get_height(), "%s: the %s strip fits the player's frame" % [it.id, w])
	# The hat really sits on the head, in every frame: opaque pixels above the player's top row.
	var hat_tex := pack.texture(str(wear.get("hat", "")))
	check(hat_tex != null, "the hat strip exists")
	if hat_tex != null:
		var hat := hat_tex.get_image()
		var top := hat.get_height() - sp.get_height()
		var fw := hat.get_width() / preload("res://game/main.gd").WEAR_FRAMES
		var spi := sp.get_image()
		var pfr := int(pack.meta["player"].get("frames", 1))
		var pw := spi.get_width() / pfr
		for k in pfr:
			# v0.15q: the player's own top row in this frame (the chibi's head starts lower in its
			# frame than the old figure's, so the hat strip no longer needs extra rows on top).
			var head := spi.get_height()
			for y in spi.get_height():
				for x in pw:
					if spi.get_pixel(k * pw + x, y).a > 0.5:
						head = mini(head, y)
			var above := 0
			for y in top + head + 2:
				for x in fw:
					if hat.get_pixel(k * fw + x, y).a > 0.5:
						above += 1
			check(above > 10, "the hat rises above the head in frame %d (%d px)" % [k, above])


func test_new_sprites_for_the_content() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var picket := pack.texture("characters/boss-picket.png")
	check(picket != null and picket.get_width() % 4 == 0, "The Picket Line has a four-frame strip")
	if picket != null:
		var fw := picket.get_width() / 4
		check(fw >= 70 and fw <= 100 and picket.get_height() >= 70, "The Picket Line at boss scale (%dx%d)" % [fw, picket.get_height()])
		var c3 := pack.texture("characters/boss-picket-c3.png")
		check(c3 != null and c3.get_size() == picket.get_size(), "its third stage at the same size")
	for n in ["boss-klant", "de-klant"]:
		var base := pack.texture("characters/%s.png" % n)
		var yell := pack.texture("characters/%s-yell.png" % n)
		check(yell != null and base != null and yell.get_width() == base.get_width() / 4 and yell.get_height() == base.get_height(),
			"%s-yell.png is one frame of %s" % [n, n])
	# v0.15b: the Super Senior tiers are per character now (test_v15b checks the strips).
	check(not pack.meta.get("wear", {}).has("senior_1"), "the shared hair overlays are retired")
	for n in ICONS:
		var t := pack.texture("props/icon-%s.png" % n)
		check(t != null and t.get_size() == Vector2(16, 16), "icon-%s.png at the pedestal size (16x16 since v0.15n)" % n)
	for n in SHOTS:
		check(pack.texture("projectiles/%s.png" % n) != null, "projectiles/%s.png exists" % n)


func test_silhouette_rim_is_strongest_on_the_dark_floors() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var sil: Dictionary = pack.meta.get("silhouette", {})
	var by_look: Dictionary = sil.get("alpha", {})
	var dflt := float(sil.get("default", 0.0))
	check(dflt > 0.0 and dflt < 0.5, "a subtle rim on every floor (%s)" % dflt)
	for look in ["deep", "cloud", "conclave"]:
		check(float(by_look.get(look, 0.0)) > dflt, "a stronger rim on the dark %s floor" % look)
	var shader := load("res://game/silhouette.gdshader") as Shader
	check(shader != null and shader.code.contains("rim_alpha"), "the rim shader loads")


func test_frames_have_empty_edges_for_the_rim() -> void:
	# game/silhouette.gdshader samples the four neighbours of a transparent pixel; a strip whose
	# frame touches its own left or right edge would leak a rim pixel into the next frame.
	var pack := ThemePack.open("b_helpdesk")
	var dir := DirAccess.open(pack.dir + "characters")
	check(dir != null, "the characters folder opens")
	if dir == null:
		return
	for f in dir.get_files():
		if not f.ends_with(".png") or f.begins_with("preview") or f.ends_with("-yell.png"):
			continue
		var t := pack.texture("characters/" + f)
		if t == null:
			continue
		var img := t.get_image()
		# (the players' walk strips have player.frames frames: eight since 28 Dec 2026)
		var nf := int(pack.meta["player"].get("frames", 4)) if f.begins_with("speler") and not f.contains("-idle") else 4
		var fw := img.get_width() / nf
		var touching := 0
		for k in nf:
			for y in img.get_height():
				if img.get_pixel(k * fw, y).a > 0.99 or img.get_pixel(k * fw + fw - 1, y).a > 0.99:
					touching += 1
		check(touching == 0, "%s: no frame touches its side edges" % f)


func test_rim_material_follows_the_floor() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://game/silhouette.gdshader")
	var pack := ThemePack.open("b_helpdesk")
	var sil: Dictionary = pack.meta.get("silhouette", {})
	# what main.gd _apply_rim does for a look
	for look in ["", "deep"]:
		mat.set_shader_parameter("rim_alpha", float((sil.get("alpha", {}) as Dictionary).get(look, sil.get("default", 0.3))))
		var a := float(mat.get_shader_parameter("rim_alpha"))
		check(a > 0.0, "the rim is on for look '%s' (%s)" % [look, a])
	# v0.17 round 5: on style A's own outlines the rim is a faint lift; the deep floor still gets
	# about twice the default.
	check(float(mat.get_shader_parameter("rim_alpha")) >= 2.0 * float(sil.get("default", 0.3)) - 0.001, "the deep floor gets the stronger rim")
