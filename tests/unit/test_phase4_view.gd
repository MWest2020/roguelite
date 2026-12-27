extends TestCase
## Lore phase 4, round 3 (docs/plans/lore-q3.md §19): behaviour, not data: the party colours read
## apart, the stems and the room loop fade into each other, Azathoth's volleys go to the heard
## spot and the beam is heard.

const Util := preload("res://tests/lib/floor_test_util.gd")


func test_party_colours_read_apart_and_skip_untinted() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var band: Dictionary = {}
	for b in pack.floor_config({})["floors"]:
		if str(b.get("id", "")) == "queue":
			band = b
	var wash := Color("#B9A4FF")
	var hues := []
	for id in ["de_developer", "de_klant", "de_onderzoeker"]:
		var c := PartyTint.of({"id": id}, band, wash)
		hues.append(c.h)
	for i in 3:
		for j in range(i + 1, 3):
			var d := absf(hues[i] - hues[j])
			d = minf(d, 1.0 - d)
			check(d > 0.12, "parties %d and %d differ in hue (%.2f)" % [i, j, d])
	eq(PartyTint.of({"id": "boss_azathoth", "untinted": true}, band, wash), Color.WHITE, "Rack 0 keeps its own colours")
	eq(PartyTint.of({"id": "de_stagiair"}, band, wash), wash, "anyone else takes the band's wash")
	eq(PartyTint.of({"id": "de_developer"}, {}, wash), wash, "no party colours on other floors")


func test_stems_and_loop_fade_into_each_other() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := MusicPlayer.new()
	Engine.get_main_loop().root.add_child(m)
	m.setup(pack)
	m.stems_on(15, 0.1)
	check(m._stem_gain[0] > 0.0 and m._stem_gain[0] < 0.5, "the stems fade in (%.2f), no hard cut" % m._stem_gain[0])
	for k in 10:
		m.stems_on(15, 0.1)
	check(m._stem_gain[0] >= 0.99, "all the way in after the fade")
	m.stems_on(8, 0.1)
	check(m._stem_gain[0] > 0.5 and m._stem_gain[0] < 1.0, "a silenced piper's stem glides out (%.2f)" % m._stem_gain[0])
	m.stems_off()
	check(m._after_stems and m._loop_in == 0.0, "the room's loop will fade back in from silence")
	m._stems_fade_out(0.1)
	check(m._stem_gain[3] < 1.0 and m._stem_gain[3] > 0.0, "the stems fade out (%.2f)" % m._stem_gain[3])
	m.queue_free()


static func boss_sim(code: String) -> Array:
	var s := Util.sim(code)
	s.start_floor(15)
	for r in s.floor.rooms:
		if r.kind == "boss":
			s.enter_room(r.id, -1)
	var e := -1
	for k in s.enemies.count:
		if s.enemies.alive[k] != 0 and s.enemies.rank[k] == 2:
			e = k
	return [s, e]


func test_the_snore_volleys_fly_at_the_heard_spot() -> void:
	var r := boss_sim("AZATV001")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var t: int = s.enemies.type[e]
	var ids: Array = s.enemy_defs[t].get("attackIds", [])
	var snore: Dictionary = s.enemy_defs[t]["attacks"][ids.find("azat_snore")]
	s.player_pos = Vector2(200, 420)
	s.heard_pos = Vector2(760, 440)
	var aim: Vector2 = s._lead_aim(e, s.enemy_defs[t].get("ai", {}), snore, 0.5)
	var before: int = s.eshots.count
	s._enemy_fire(e, snore, aim)
	check(s.eshots.count > before, "it fires")
	var to_heard: Vector2 = (s.heard_pos - s.enemies.pos[e]).normalized()
	for k in range(before, s.eshots.count):
		check(s.eshots.vel[k].normalized().dot(to_heard) > 0.85, "packet %d flies at the heard spot" % k)


func test_the_beam_is_heard() -> void:
	var r := boss_sim("AZATV002")
	var s: CoreSim = r[0]
	s.player_pos = Vector2(300, 430)
	s.heard_pos = Vector2(700, 430)
	s.beam_left = 1.0
	s.aim = 6
	while s.tick % 15 != 0:
		s.tick += 1
	s._update_beam()
	check(s.heard_pos.distance_to(s.player_pos) < 1.0, "a beam gives the player away")



## Round 4: the colour you see, not the tint: each party's corrupted sprites (stage 3, as on floor
## 16) times their PartyTint under the band's real wash land in their own hue, saturated enough to
## read (agy: "no amber party is legible": the green lizard is out of the amber party).
func test_the_visible_party_colours() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var band: Dictionary = {}
	for b in pack.floor_config({})["floors"]:
		if str(b.get("id", "")) == "queue":
			band = b
	var wash := Color(str(band.get("tint", "#FFFFFF"))).lerp(Color(0.42, 0.25, 0.85), 0.16)
	var want := {"#7FE3FF": [0.48, 0.64, "cyan", 0.2], "#FFB04A": [0.02, 0.14, "amber", 0.45], "#D9A2FF": [0.66, 0.86, "violet", 0.2]}
	var defs := {}
	for d in pack.enemy_defs():
		defs[str(d.get("id", ""))] = d
	var tints: Dictionary = band["type_tints"]
	for id in tints:
		if str(id).begins_with("_"):
			continue
		var d: Dictionary = defs[id]
		var anim: Dictionary = d.get("anim", {})
		var rel := str(anim.get("variants", {}).get("3", anim.get("sheet", d["sprite"])))
		var img: Image = (load(pack.dir + rel) as Texture2D).get_image()
		img.decompress()
		var sum := Vector3.ZERO
		var n := 0
		for y in range(0, img.get_height(), 2):
			for x in range(0, img.get_width(), 2):
				var c := img.get_pixel(x, y)
				if c.a > 0.5:
					sum += Vector3(c.r, c.g, c.b)
					n += 1
		var m := sum / maxf(n, 1)
		var t := PartyTint.of(d, band, wash)
		var seen := Color(m.x * t.r, m.y * t.g, m.z * t.b)
		var w: Array = want[str(tints[id]).to_upper()]
		check(seen.h >= float(w[0]) and seen.h <= float(w[1]), "%s reads %s (hue %.2f)" % [id, w[2], seen.h])
		check(seen.s >= float(w[3]), "%s is coloured enough to read (saturation %.2f)" % [id, seen.s])



## Round 5: a band's room templates all exist (an unknown id would quietly give bare rooms).
func test_the_band_templates_resolve() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var have := pack.band_templates.map(func(t): return str(t.get("id", "")))
	for b in pack.floor_config({})["floors"]:
		for id in b.get("room_templates", []):
			check(have.has(str(id)), "%s: template %s exists" % [b.get("id", "?"), id])



## Art pass (docs/plans/lore-q3.md §25): the Hold Queue's lane. Each queue template has a floor
## decal that exists and lies inside the room, and the runner winds between the belt rows: no belt
## row's middle stands on it, while the floor between two neighbouring rows is carpet somewhere.
func test_the_queue_lane_winds_between_the_belts() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var kit: Dictionary = pack.meta.get("room", {})
	var lanes := 0
	for t in pack.band_templates:
		if str(t.get("band", "")) != "queue":
			continue
		var decals: Array = t.get("floor", [])
		check(decals.size() == 1, "%s has its lane" % t.get("id", "?"))
		for d in decals:
			var rel := str(kit.get(str(d.get("sprite", "")), ""))
			check(not rel.is_empty() and ResourceLoader.exists(pack.dir + rel), "%s: the decal %s exists" % [t.get("id", "?"), d.get("sprite", "?")])
			if rel.is_empty() or not ResourceLoader.exists(pack.dir + rel):
				continue
			var img: Image = (load(pack.dir + rel) as Texture2D).get_image()
			img.decompress()
			var at := Vector2(float(d["at"][0]), float(d["at"][1]))
			var end := at + Vector2(img.get_size()) / GameView.SCALE
			check(at.x >= 24.0 and at.y >= 68.0 and end.x <= 936.0 and end.y <= 516.0, "%s: the lane lies on the walkable floor" % t.get("id", "?"))
			# (a world point's pixel in the decal, or clear outside it)
			var solid := func(w: Vector2) -> bool:
				var p := Vector2i(((w - at) * GameView.SCALE).floor())
				return p.x >= 0 and p.y >= 0 and p.x < img.get_width() and p.y < img.get_height() and img.get_pixelv(p).a > 0.9
			var belts: Array[Rect2] = []
			for o in t.get("obstacles", []):
				var r := Rect2(o["rect"][0], o["rect"][1], o["rect"][2], o["rect"][3])
				if not o.get("blocksShots", true):
					belts.append(r)
					check(not solid.call(r.get_center()), "%s: no belt row stands on the runner" % t.get("id", "?"))
				else:
					check(not solid.call(r.get_center()), "%s: no cover stands on the runner" % t.get("id", "?"))
			belts.sort_custom(func(a: Rect2, b: Rect2): return a.position.y < b.position.y)
			for k in belts.size() - 1:
				var ba: Rect2 = belts[k]
				var bb: Rect2 = belts[k + 1]
				var y := (ba.end.y + bb.position.y) / 2.0
				var x0 := maxf(ba.position.x, bb.position.x)
				var x1 := minf(ba.end.x, bb.end.x)
				check(solid.call(Vector2((x0 + x1) / 2.0, y)), "%s: a run of carpet between belt rows %d and %d" % [t.get("id", "?"), k, k + 1])
				# (and it runs down the middle of the gap: 14 px of carpet in 20 px of floor, so a decal
				# placed 2 px off its template fails here)
				check(solid.call(Vector2((x0 + x1) / 2.0, y - 12.0)) and solid.call(Vector2((x0 + x1) / 2.0, y + 12.0)), "%s: the run between rows %d and %d is centred" % [t.get("id", "?"), k, k + 1])
			# the lane arrives: carpet right in front of the counter (the first cover of the template)
			var counter := Rect2(t["obstacles"][0]["rect"][0], t["obstacles"][0]["rect"][1], t["obstacles"][0]["rect"][2], t["obstacles"][0]["rect"][3])
			check(solid.call(Vector2(counter.get_center().x, counter.end.y + 18.0)), "%s: the lane ends in front of the counter" % t.get("id", "?"))
			lanes += 1
	# and the game draws them: the room view has the decal pass in its floor layer
	var rv := FileAccess.get_file_as_string("res://game/room_view.gd")
	check(rv.contains("\t_draw_floor_decals(room)"), "the room view draws a template's floor decals")
	check(lanes >= 2, "both queue templates carry a lane (%d)" % lanes)


## Art pass: the UI face sets no ligatures (VT323's "fl" is one narrow glyph that read as an n:
## "floor by floor" as "noor by noor" in the ending).
func test_the_ui_face_sets_no_ligatures() -> void:
	var pack := ThemePack.open("b_helpdesk")
	# (both places that set a theme font up: the room's HUD and the front menus' PixelUi)
	for script in ["res://game/hud.gd", "res://game/pixel_ui.gd"]:
		var ui: Object = load(script).new()
		ui.set("pack", pack)
		var f: FontFile = ui.call("_pixel_font", str(pack.meta.get("ui", {}).get("font", "")))
		check(f != null, "%s: the theme has its UI face" % script)
		if f != null:
			var feats: Dictionary = f.opentype_feature_overrides
			check(int(feats.get(TextServerManager.get_primary_interface().name_to_tag("liga"), 1)) == 0, "%s switches the ligatures off" % script)
			# (a monospaced face: a pair that could be one ligature is as wide as a pair that cannot)
			var two := f.get_string_size("lx", HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
			for pair in ["fl", "fi", "ff"]:
				eq(f.get_string_size(pair, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x, two, "'%s' is two glyphs wide" % pair)
		if ui is Node:
			(ui as Node).free()


## Art pass: Azathoth's body stays on screen. With the camera at the hall's front the top of his
## body would be above the screen; flattened (by an even number of pixels, so his lower edge stays
## on its row, and by a seventh of his height at most) it is under the HUD band; with the camera
## up he is not flattened at all. And his clock runs on through the drain, when the sim stands still.
func test_the_god_stays_on_screen_and_keeps_moving() -> void:
	for top in [-40.0, -3.0, 0.5, 7.0, 13.3, 18.9]:
		eq(fmod(GodView.squash_for(top), 2.0), 0.0, "an even flattening (top %.1f)" % top)
	check(GodView.SQUASH_MAX <= 26.0, "he keeps at least six sevenths of his height")
	check(GodView.clock(600, 1.0) > GodView.clock(600, 0.5) and GodView.clock(600, 0.5) > GodView.clock(600, -1.0), "the drain moves his clock while the sim's tick stands still")
	eq(GodView.clock(600, -1.0), 600.0 * CoreSim.DT, "outside the drain it is the sim's clock")
	var gods := 0
	eq(GodView.squash_for(60.0), 0.0, "in full view he keeps his size")
	eq(GodView.squash_for(GodView.HUD_CLEAR - 10.0), 10.0, "flattened by what would run under the bar")
	eq(GodView.squash_for(-200.0), GodView.SQUASH_MAX, "never by more than SQUASH_MAX")
	# the real hall: his top with the camera as low as it goes
	var pack := ThemePack.open("b_helpdesk")
	for d in pack.enemy_defs():
		if not d.get("god", null) is Dictionary:
			continue
		var g: Dictionary = d["god"]
		var hall: Array = d["arena"]["size"]
		var cam_max := float(hall[1]) * GameView.SCALE - float(GameView.SIZE.y)
		var top := GameView.to_screen(Vector2(float(d["spawn"][0]), float(d["spawn"][1]) + float(g["dy"]))).y - cam_max - float(g["ry"]) - GodView.LUMP
		check(top + GodView.squash_for(top) >= GodView.HUD_CLEAR - 1.0, "%s: his body's top is under the HUD band with the camera at the front (row %.0f)" % [d["id"], top + GodView.squash_for(top)])
		gods += 1
	check(gods >= 1, "the theme has its god-sized boss")



## Art pass: the amber party's tint is lifted above 1 on the Hold Queue only, so its dark sprites
## read amber (a tint alone can only darken); the other parties and other floors are as they were.
func test_the_amber_party_is_lifted() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var band: Dictionary = {}
	for b in pack.floor_config({})["floors"]:
		if str(b.get("id", "")) == "queue":
			band = b
	var wash := Color("#B9A4FF")
	var amber := PartyTint.of({"id": "de_klant"}, band, wash)
	check(amber.r > 1.05 and amber.r > amber.g and amber.g > amber.b, "the Greats' tint is a lifted amber (%s)" % amber)
	var cyan := PartyTint.of({"id": "de_developer"}, band, wash)
	check(cyan.r <= 1.0 and cyan.g <= 1.0 and cyan.b <= 1.0, "the Platform's tint is not lifted")
	eq(PartyTint.of({"id": "de_klant"}, {}, wash), wash, "nothing is lifted on other floors")
