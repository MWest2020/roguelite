extends TestCase
## Style A as the game's own look (docs/reference/style-a.md): behind a flag, on a 640x360 buffer
## with the game's own layout, with one 105-colour palette that every style A picture keeps and
## the screen pass enforces, figure sheets that fit their table, and a run that plays the same
## with the look on or off (the look is the view only: the seeds and goldens do not change).

const MAIN := preload("res://game/main.tscn")
const DIR := "res://themes/b_helpdesk/stylea/"
const HERO_CLIPS := ["walk", "idle", "strike", "hit", "down"]
const FOE_CLIPS := ["walk", "idle", "wind", "strike", "hit", "freed"]


func test_the_look_is_behind_a_flag() -> void:
	eq(StartParams.look(""), "", "nothing asked: the game's own look")
	eq(StartParams.look("a"), "a", "--look=a")
	eq(StartParams.look("", "A"), "a", "?look=A on the address")
	eq(StartParams.look("", "", "; a preview\nstart_floor=1\nlook = a\n"), "a", "a preview build's preview.cfg")
	eq(StartParams.look("", "off", "look=a\n"), "", "?look=off plays a style A preview in the game's own look")
	eq(StartParams.look("", "b", ""), "", "only a")
	eq(StartParams.look("", "", "style=a\n"), "", "a slice's style line is not the game's look")
	check(not GameView.style_a, "the game starts in its own look")


static func _image(path: String) -> Image:
	var tex: Texture2D = load(path)
	if tex == null:
		return null
	var img := tex.get_image()
	if img != null and img.is_compressed():
		img.decompress()
	if img != null:
		img.convert(Image.FORMAT_RGBA8)
	return img


static func _pngs(dir: String, out: Array) -> void:
	var d := DirAccess.open(dir)
	if d == null:
		return
	for sub in d.get_directories():
		_pngs(dir.path_join(sub), out)
	for f in d.get_files():
		if f.get_extension() == "png":
			out.append(dir.path_join(f))


## `first` (code review f5, M1): only the palette's first colours (the sprites' 103; the two pink floor
## tones after them are the room light's only), 0 for all.
func _palette(first := 0) -> Dictionary:
	var set_ := {}
	var img := _image(DIR + "palette.png")
	if img == null:
		return set_
	for x in (img.get_width() if first <= 0 else mini(first, img.get_width())):
		set_[img.get_pixel(x, 0).to_rgba32()] = true
	return set_


func test_the_palette_has_105_colours_and_the_look_up_keeps_them() -> void:
	var pal := _palette()
	eq(pal.size(), 105, "105 colours")
	var doc = JSON.parse_string(FileAccess.get_file_as_string("res://art/stylea/palette.json"))
	check(doc is Dictionary and (doc as Dictionary).get("colors", []).size() == 105, "art/stylea/palette.json lists them")
	if doc is Dictionary:
		for c in doc["colors"]:
			check(pal.has(Color(str(c)).to_rgba32()), "%s of palette.json is in palette.png" % c)
	var lut := _image(DIR + "palette-lut.png")
	if not check(lut != null and lut.get_size() == Vector2i(4096, 64), "the look-up is 4096 x 64"):
		return
	# A colour on the palette comes out of the look-up as itself; any colour comes out on the palette.
	for key in pal:
		var c := Color.hex(key)
		var got := lut.get_pixel(c.r8 / 4 + 64 * (c.b8 / 4), c.g8 / 4)
		eq(got.to_rgba32(), c.to_rgba32(), "#%s passes unchanged" % c.to_html(false))
	var off := 0
	for i in 4096:
		var got := lut.get_pixel((i * 37) % 4096, (i * 11) % 64)
		if not pal.has(got.to_rgba32()):
			off += 1
	eq(off, 0, "every cell of the look-up holds a palette colour")


func test_every_picture_of_the_look_is_on_the_grid_and_the_palette() -> void:
	# (every picture on the sprites' 103: the pink floor tones are the light's only, a remap at run time)
	var pal := _palette(StyleFx.SPRITE_COLOURS)
	var files: Array = []
	_pngs(DIR.trim_suffix("/"), files)
	check(files.size() >= 2, "the look has pictures")
	for path in files:
		if path.get_file() in ["palette-lut.png", "palette.png"]:
			continue
		var img := _image(path)
		if not check(img != null, "%s loads" % path):
			continue
		var rel: String = path.trim_prefix(DIR)
		check(img.get_width() % 4 == 0 and img.get_height() % 4 == 0, "%s: %d x %d is a multiple of 4 each way" % [rel, img.get_width(), img.get_height()])
		var bad_alpha := 0
		var bad_colour := 0
		var data := img.get_data()
		for i in range(0, data.size(), 4):
			var a := data[i + 3]
			if a == 0:
				continue
			if a != 255:
				bad_alpha += 1
			elif not pal.has((data[i] << 24) | (data[i + 1] << 16) | (data[i + 2] << 8) | 255):
				bad_colour += 1
		eq(bad_alpha, 0, "%s: alpha is 0 or 255" % rel)
		eq(bad_colour, 0, "%s: every pixel is one of the palette's first %d colours (the pink floor tones are the light's only)" % [rel, StyleFx.SPRITE_COLOURS])


## Mechanics audit (30 Dec 2026, Mark: "check that we don't lose old mechanics"): the canteen
## host's three eldritch stages (floors 5, 9, 13: ObjectLayer.kantine_stage) and the performance
## review's envelope have a style A picture by path, in the layout of the one they replace, so the
## look never falls back to the game's own pictures for them on the converted floors.
func test_the_old_mechanics_keep_their_style_a_pictures() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var npcs: Dictionary = pack.meta.get("npcs", {})
	var host := _image(DIR + str(npcs.get("host", "")))
	if not check(host != null, "the canteen host has a style A strip"):
		return
	for k in ["host_e1", "host_e2", "host_e3"]:
		var img := _image(DIR + str(npcs.get(k, "")))
		if check(img != null, "the host's stage %s has a style A strip" % k):
			eq(img.get_size(), host.get_size(), "%s: the same four-frame strip as the host's" % k)
	var props: Dictionary = pack.meta.get("props", {})
	for k in ["envelope", "envelope_open", "envelope_lit"]:
		var img := _image(DIR + str(props.get(k, "")))
		if check(img != null, "the review's %s has a style A picture" % k):
			eq(img.get_size(), Vector2i(40, 32), "%s: the game's 30 x 22 at 4/3, to a multiple of 4" % k)


## Code review f6, H1 (phase 3 M3: and the characters' strips): the figures keep to the palette's first 96 colours (art/stylea/palette.json order,
## index 95 and below, art/stylea/figures/build.py FIGURE_COLOURS); the in-between tones after them are
## the room light's alone (the violet beam's floor tints, the pinks). Fast: per sheet, one native search
## of its pixels for each of those few colours (the test above has every pixel on the palette already).
func test_every_figure_sheet_keeps_to_the_figure_colours() -> void:
	const FIGURE_COLOURS := 96
	var doc = JSON.parse_string(FileAccess.get_file_as_string("res://art/stylea/palette.json"))
	if not check(doc is Dictionary and (doc as Dictionary).get("colors", []).size() > FIGURE_COLOURS, "palette.json has the light's own tones after the figures' 96"):
		return
	var colors: Array = doc["colors"]
	var light: Array = []      # [index, the pixel as PackedInt32Array holds it]
	for i in range(FIGURE_COLOURS, colors.size()):
		light.append([i, _opaque_int32(Color(str(colors[i])))])
	var ink := _opaque_int32(Color(str(colors[0])))
	var files: Array = []
	_pngs(DIR + "figures", files)
	check(files.size() >= 100, "the figure sheets are there (%d)" % files.size())
	# (code review M3: the characters' strips too, the canteen host's eldritch stages among them)
	var chars: Array = []
	_pngs(DIR + "characters", chars)
	check(chars.size() >= 8 and chars.has(DIR + "characters/npc-kantine-e3.png"), "the characters' strips are there (%d)" % chars.size())
	files.append_array(chars)
	var inked := 0
	for path in files:
		var img := _image(path)
		if not check(img != null, "%s loads" % path):
			continue
		var px := img.get_data().to_int32_array()
		if px.has(ink):
			inked += 1
		var found := PackedStringArray()
		for l in light:
			if px.has(l[1]):
				found.append("%d (%s)" % [l[0], colors[l[0]]])
		check(found.is_empty(), "%s: only the figures' colours (index 95 and below), not %s" % [path.trim_prefix(DIR), ", ".join(found)])
	# (the search itself works: the ink outline, index 0, is found in the sheets this way)
	check(inked >= 50, "the ink outline is found in the sheets (all but the glow sheets) by the same search (%d)" % inked)


## An opaque colour as PackedByteArray.to_int32_array() holds it: the bytes R G B A, little-endian, signed.
static func _opaque_int32(c: Color) -> int:
	var v := c.r8 | (c.g8 << 8) | (c.b8 << 16) | (255 << 24)
	return v - (1 << 32) if v >= (1 << 31) else v


func test_the_figure_sheets_fit_their_table() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var figs: Dictionary = pack.style_json("figures.json").get("figures", {})
	for id in figs:
		var m: Dictionary = figs[id]
		var rel := str(m.get("sheet", ""))
		if not check(ResourceLoader.exists(DIR + rel), "%s: its sheet %s is there" % [id, rel]):
			continue
		var img := _image(DIR + rel)
		var cell := Vector2i(int(m["cell"][0]), int(m["cell"][1]))
		var cols := int(m.get("cols", 16))
		var rows: int = (m.get("facings", []) as Array).size()
		eq(rows, 3, "%s: side, front and back" % id)
		check(cell.x % 4 == 0 and cell.y % 4 == 0, "%s: the cell is a multiple of 4 each way" % id)
		eq(img.get_size(), Vector2i(cell.x * cols, cell.y * rows), "%s: the sheet is its cells" % id)
		var foot: Array = m["foot"]
		check(int(foot[0]) > 0 and int(foot[0]) < cell.x and int(foot[1]) > cell.y / 2 and int(foot[1]) <= cell.y, "%s: the foot point is in the cell's lower half" % id)
		var hero := str(m.get("class", "")) == "hero"
		var h := int(m.get("height", 0))
		match str(m.get("class", "")):
			"hero":
				check(h >= 48 and h <= 52, "%s: a hero stands 48-52 pixels (%d)" % [id, h])
			"colleague":
				check(h >= 46 and h <= 54, "%s: a colleague stands 46-54 pixels (%d)" % [id, h])
			"boss":
				check(h >= 60 and h <= 68, "%s: a boss stands 60-68 pixels (%d)" % [id, h])
			"small":
				# (phase 2: a thing that is no person, the Printer, a notification; style-a.md §5 says 36-44,
				# a notification is smaller)
				check(h >= 20 and h <= 44, "%s: a small figure stands 20-44 pixels (%d)" % [id, h])
			_:
				fail("%s: class is hero, colleague, boss or small" % id)
		# (phase 2: what a figure holds up above its head, `above`, is not part of its height, but its cell holds it)
		var above := int(m.get("above", 0))
		check(above >= 0 and above <= 20, "%s: what it holds above its head is at most 20 pixels (%d)" % [id, above])
		check(int(m["foot"][1]) >= h + above, "%s: the cell holds the figure and what it holds above its head" % id)
		for clip in (HERO_CLIPS if hero else FOE_CLIPS):
			var fr: Array = m["clips"].get(clip, [])
			check(not fr.is_empty(), "%s: clip %s" % [id, clip])
			for c in fr:
				check(int(c) >= 0 and int(c) < cols, "%s: clip %s stays on the sheet" % [id, clip])
		eq((m["clips"].get("walk", []) as Array).size(), 8, "%s: an eight-frame walk" % id)
		# Every frame of every clip and row has something in it.
		for r in rows:
			for clip in m["clips"]:
				for c in m["clips"][clip]:
					var cellimg := img.get_region(Rect2i(int(c) * cell.x, r * cell.y, cell.x, cell.y))
					check(not cellimg.is_invisible(), "%s: row %d, clip %s, column %d is drawn" % [id, r, clip, int(c)])
	# What the game reads from it.
	var f := StyleFigures.open(pack)
	if figs.is_empty():
		check(f == null, "no figures: the game draws its own")
		return
	if not check(f != null, "the figures open"):
		return
	eq(StyleFigures.id_of("de_klant"), "de-klant", "an enemy id as a figure id")
	eq(StyleFigures.view(Vector2(1, 0.2)), "s", "to the right: the side row")
	eq(StyleFigures.view(Vector2(0.1, 1)), "d", "down the screen: the front row")
	eq(StyleFigures.view(Vector2(-0.1, -1)), "u", "up the screen: the back row")
	eq(StyleFigures.view(Vector2(1, 1.1), "s"), "s", "nearly between two rows: it keeps its row")
	# (phase 3: the game's own stage-2 sprites, enemies.json `variants` "2", say which colleagues have a stage-2 skin)
	var stage2 := {}
	for e in pack.enemy_defs():
		if not bool(e.get("boss", false)) and (e.get("variants", {}) as Dictionary).has("2"):
			stage2[StyleFigures.id_of(str(e["id"]))] = true
	for id in f.ids():
		if str(f.meta(id).get("class", "")) != "hero":
			eq((f.meta(id).get("variants", {}) as Dictionary).has("2"), stage2.has(id), "%s: a stage-2 skin exactly where the game has a stage-2 sprite" % id)
			if stage2.has(id):
				check(str(f.skin_for(id, 2, 1.0)) != "", "%s: corruption stage 2 shows a skin of its own" % id)
		var cell := Vector2(float(f.meta(id)["cell"][0]), float(f.meta(id)["cell"][1])) / GameView.A_K
		eq(f.region(id, "d", "walk", 9).size, cell, "%s: a region is one cell in layout units" % id)
		eq(f.texture(id).get_size(), Vector2(cell.x * int(f.meta(id).get("cols", 16)), cell.y * 3), "%s: the sheet's layout size is 3/4 of its pixels" % id)
		# Phase 2: a skin (corruption stage, a boss's late phase) is the figure's own layout.
		for sk in f.meta(id).get("skins", {}):
			eq(f.texture(id, sk).get_size(), f.texture(id).get_size(), "%s: skin %s has the sheet's layout" % [id, sk])
			check(f.texture(id, sk) != f.texture(id), "%s: skin %s is its own picture" % [id, sk])
		var v: Dictionary = f.meta(id).get("variants", {})
		if v.has("1"):
			eq(f.skin_for(id, 0, 1.0), "", "%s: a human floor shows its own sheet" % id)
			eq(f.skin_for(id, 1, 1.0), str(v["1"]), "%s: corruption stage 1 shows its skin" % id)
			# (phase 3: stage 2, floors 5-7, has a skin of its own where the game has a stage-2 sprite)
			if v.has("2"):
				eq(f.skin_for(id, 2, 1.0), str(v["2"]), "%s: corruption stage 2 shows its skin" % id)
			if not v.has("3"):
				var top := str(v["2"]) if v.has("2") else str(v["1"])
				eq(f.skin_for(id, 3, 1.0), top, "%s: a later stage without a skin of its own keeps the highest below it" % id)
		var ph: Dictionary = f.meta(id).get("phase", {})
		if not ph.is_empty():
			eq(f.skin_for(id, 0, 1.0), "", "%s: at full health its own sheet" % id)
			eq(f.skin_for(id, 0, float(ph["below"]) * 0.5), str(ph["skin"]), "%s: under its phase's share the phase skin" % id)


## Phase 4: corruption stage 3 ("eldritch", floors 9-16) has a skin of its own, `c3`, made by rule
## (art/stylea/figures/skins.py `abyss()`): every colleague with a stage-3 sprite in the game and every
## boss with one that meets the player on a stage-3 floor (a floor's bosses, an elite group) wears it
## there, a boss's late phase is drawn on it, and its sheets (main, moves, glow) keep the figures' colours.
func test_corruption_stage_three_has_its_own_skin() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var f := StyleFigures.open(pack)
	if not check(f != null, "the look has figures"):
		return
	var met := {}
	for fl in (JSON.parse_string(FileAccess.get_file_as_string("res://themes/b_helpdesk/floors.json"))["floors"] as Array):
		if int(fl.get("corruption", 0)) >= 3:
			for b in fl.get("bosses", []):
				met[str(b)] = true
			for gr in fl.get("elite", {}).get("groups", []):
				for t in gr.get("types", []):
					met[str(t)] = true
	var want := 0
	for e in pack.enemy_defs():
		var id := StyleFigures.id_of(str(e["id"]))
		if not f.has(id) or not (e.get("variants", {}) as Dictionary).has("3"):
			continue
		if bool(e.get("boss", false)) and not met.has(str(e["id"])):
			continue
		want += 1
		eq(f.skin_for(id, 3, 1.0), "c3", "%s: corruption stage 3 shows its stage-3 skin" % id)
		eq(f.skin_for(id, 2, 1.0), str(f.meta(id).get("variants", {}).get("2", "")), "%s: stage 2 keeps what it had" % id)
		var sk: Dictionary = f.meta(id)["skins"]["c3"]
		var sheets := [str(sk["sheet"]), str(sk.get("glow", ""))]
		for mv in sk.get("moves", {}):
			sheets.append(str(sk["moves"][mv]["sheet"]))
			sheets.append(str(sk["moves"][mv].get("glow", "")))
		eq((sk.get("moves", {}) as Dictionary).size(), (f.meta(id).get("moves", {}) as Dictionary).size(), "%s: every move has its stage-3 drawing" % id)
		for rel in sheets:
			if rel.is_empty():
				continue
			var img := _image(DIR + rel)
			if not check(img != null, "%s: %s loads" % [id, rel]):
				continue
			var data := img.get_data()
			var bad := 0
			for i in range(0, data.size(), 4):
				if data[i + 3] != 0 and data[i + 3] != 255:
					bad += 1
			eq(bad, 0, "%s: alpha 0 or 255" % rel)
		var ph: Dictionary = f.meta(id).get("phase", {})
		if not ph.is_empty():
			eq(f.skin_for(id, 3, float(ph["below"]) * 0.5), "%s-c3" % str(ph["skin"]), "%s: the late phase on stage 3 is drawn on its stage-3 skin" % id)
			eq(f.skin_for(id, 2, float(ph["below"]) * 0.5), str(ph["skin"]), "%s: the late phase below stage 3 is as it was" % id)
	check(want >= 25, "the colleagues and the floor-9+ bosses with a stage-3 skin (%d)" % want)


func _play(look: String) -> Array:
	var main = MAIN.instantiate()
	main.config = {"seed": "STYLEAAA", "bot": true, "god_mode": true, "no_settings": true, "locale": "en", "controls": "mouse"}
	if not look.is_empty():
		main.config["look"] = look
	tree.root.add_child(main)
	await tree.process_frame
	var digest := ""
	var on: bool = GameView.style_a
	var size: Vector2i = tree.root.content_scale_size
	var pass_there: bool = main.get_node_or_null("PalettePass") != null
	var native := 0
	for f in 3000:
		await tree.physics_frame
		if main.sim.tick >= 600 and digest.is_empty():
			digest = "%s %s room %d" % [main.sim.digest(), str(main.sim.player_pos), main.sim.room_index]
			break
	native = main.pack.style_found.size()
	main.queue_free()
	await tree.process_frame
	await tree.process_frame
	return [digest, on, size, pass_there, native]


## Phase 1c: the palette pass is no node over the game any more (it is one draw of the window's
## finished picture, set up with the rendering server), so nothing of it can take a click, and
## the window's own stretch and canvas still bring a pointer from the window's pixels to the
## layout's 480 x 270 units: the mouse over a line of the main menu picks that line.
func test_the_pointer_reaches_the_menu_in_layout_units() -> void:
	var main = MAIN.instantiate()
	main.config = {"seed": "STYLEAAA", "no_settings": true, "locale": "en", "controls": "mouse", "look": "a", "show_front": "menu"}
	tree.root.add_child(main)
	await tree.process_frame
	await tree.process_frame
	var pp := main.get_node_or_null("PalettePass") as PalettePass
	check(pp != null and pp.get_child_count() == 0, "the pass has nothing in the scene")
	check(pp != null and not pp.on_target(), "and without a screen (a test) it sets nothing up")
	eq(tree.root.content_scale_mode, Window.CONTENT_SCALE_MODE_VIEWPORT, "the window stretches as it did")
	var front = main._front
	var hit = null
	for h in front._hits:
		if h[1] == "menu" and h[2] != front.menu_pick:
			hit = h
	check(hit != null, "the main menu drew its lines")
	if hit != null:
		var at: Vector2 = (hit[0] as Rect2).get_center()
		check(Rect2(Vector2.ZERO, Vector2(GameView.SIZE)).has_point(at), "a line's place is in layout units")
		var ev := InputEventMouseMotion.new()
		# (where that point is in the window's own pixels, and a movement large enough to count)
		ev.position = tree.root.get_final_transform() * at
		ev.global_position = ev.position
		ev.relative = Vector2(40, 0)
		tree.root.push_input(ev)
		eq(front.menu_pick, hit[2], "the mouse over a line picks it")
	main.queue_free()
	await tree.process_frame
	await tree.process_frame
	check(not GameView.style_a, "leaving puts the game's own look back")


func test_the_look_changes_the_view_and_nothing_else() -> void:
	var own: Array = await _play("")
	var a: Array = await _play("a")
	check(not str(own[0]).is_empty(), "tick 600 was played")
	eq(a[0], own[0], "the same seed plays the same run in style A")
	check(not own[1] and own[2] == GameView.SIZE and not own[3], "the game's own look: 480 x 270, no palette pass")
	check(a[1] and a[2] == GameView.A_SIZE and a[3], "style A: a 640 x 360 buffer and the palette pass")
	check(not GameView.style_a and tree.root.content_scale_size == GameView.SIZE, "leaving puts the game's own screen back")
	check(tree.root.global_canvas_transform == Transform2D.IDENTITY, "and its own canvas")
	check(tree.root.snap_2d_transforms_to_pixel, "and the engine's own snap")
	eq(own[4], 0, "the game's own look reads no style A picture")


func test_text_keeps_its_pixels() -> void:
	var font := ThemePack.open("b_helpdesk").dir_resource("fonts/Silkscreen-Regular.ttf") as Font
	if not check(font != null, "the small face loads"):
		return
	var w := GameView.text_size(font, "FLOOR 1", 8).x
	GameView.style_a = true
	var wa := GameView.text_size(font, "FLOOR 1", 8).x
	var snapped := GameView.snap(Vector2(10.4, 3.2))
	GameView.style_a = false
	check(is_equal_approx(wa, w * 0.75), "a text is three quarters of its layout size in style A (%s of %s)" % [wa, w])
	check(is_equal_approx(snapped.x * GameView.A_K, roundf(snapped.x * GameView.A_K)), "a snapped position is a whole buffer pixel")


## Phase 3 (Mark, 30 Dec 2026: "de room 15% kleiner"): style A's world shown 20/17 as large as the
## HUD, a window of 544 x 306 of the room's 640 x 360 (world_zoom.gd). Only with a screen: a test has
## none, so it plays and draws as before. The HUD's sums: a world point to the screen and back, the
## room's window on the screen, sizes measured off a figure scaled with it.
func test_the_zoom_shows_a_window_of_the_room() -> void:
	eq(GameView.a_view_px(), Vector2i(544, 306), "the world's buffer is 85% of the room's 640 x 360, whole pixels")
	check(is_equal_approx(GameView.A_ZOOM, 20.0 / 17.0), "the zoom is 20/17")
	check(not GameView.zoom_on, "without a screen there is no zoom")
	eq(GameView.vk(), 1.0, "and the HUD measures as before")
	var was_cam := GameView.cam
	GameView.style_a = true
	GameView.zoom_on = true
	GameView.cam = Vector2(36.0, 15.0)
	var w := Vector2(500.0, 300.0)
	var v := GameView.to_view(w)
	check((GameView.view_to_l(v) - GameView.to_screen(w)).length() < 0.001, "a world point to the screen and back")
	check((v - (GameView.to_screen(w) - GameView.cam) * GameView.A_ZOOM).length() < 0.001, "the screen shows it 20/17 as far from the window's corner")
	check((GameView.view_size() * GameView.A_K - Vector2(544.0, 306.0)).length() < 0.001, "the screen shows 544 x 306 of the room's pixels")
	check(is_equal_approx(GameView.cam.x * GameView.A_K, roundf(GameView.cam.x * GameView.A_K)), "the camera stands on whole buffer pixels")
	GameView.zoom_on = false
	GameView.style_a = false
	GameView.cam = was_cam


## Code review M1: the zoomed camera's sums (StyleZoom.cam_want) for every room shape (an ordinary
## room, a closet, a hall across or down, a boss's larger arena) and every door combination: the
## camera never off the frame (its lower bound never above its upper one, the closet with a top door
## and no bottom door slid 13.5 units against the hero), the hero always in what is seen (under the
## band, a few units inside), and the camera only ever following him (down when he walks down).
func test_the_zoomed_camera_keeps_the_hero_in_view() -> void:
	var was_style := GameView.style_a
	GameView.style_a = true
	GameView.zoom_on = true
	var vs := GameView.view_size()
	var band := StyleZoom.BAND / GameView.vk()
	var rooms: Array = []
	for shape in ["", "closet", "hall"]:
		for mask in 16:
			var r := RoomLayout.generate(RandomNumberGenerator.new(), 0, 1, [1], [], {"shape": shape, "door_mask": mask})
			rooms.append(["%s/%d" % [shape if shape != "" else "room", mask], r])
	var arena := RoomLayout.generate(RandomNumberGenerator.new(), 0, 1, [1], [], {"door_mask": 1})
	arena.resize(Vector2i(1440, 810))
	rooms.append(["arena/1", arena])
	var bad := PackedStringArray()
	var cases := 0
	for pair in rooms:
		var name: String = pair[0]
		var room: RoomLayout = pair[1]
		var frame := Vector2(GameView.SIZE).max(GameView.room_px(room))
		var span := (frame - vs).max(Vector2.ZERO)
		# where the hero can stand: the open floor on an 8-unit grid, in front of each door, and its door
		# way up to where he leaves (the door's middle is the frame's own edge)
		var spots: Array[Vector2] = []
		for y in range(room.inner.position.y + 4, room.inner.end.y, 8):
			for x in range(room.inner.position.x + 4, room.inner.end.x, 8):
				var c := Vector2(x, y)
				if room.is_open(c):
					spots.append(c)
		for d in room.doors.size():
			if room.has_door(d):
				spots.append(room.door_approach(d))
				spots.append(room.door_approach(d).lerp(Vector2(room.doors[d].get_center()), 0.75))
		for c in spots:
			var f := GameView.to_screen_f(c)
			var w := StyleZoom.cam_want(room, f, frame, vs, band)
			cases += 1
			if w.x < -0.001 or w.y < -0.001 or w.x > span.x + 0.001 or w.y > span.y + 0.001:
				bad.append("%s at %s: the camera %s off the frame 0..%s" % [name, c, w, span])
			var inset := 4.0
			if f.x < w.x + inset or f.x > w.x + vs.x - inset or f.y < w.y + band + inset or f.y > w.y + vs.y - inset:
				bad.append("%s at %s: the hero %s not in what is seen from %s" % [name, c, f, w])
			# (a step down never moves the camera up, a step right never left)
			var down := StyleZoom.cam_want(room, f + Vector2(0.0, 4.0), frame, vs, band)
			var right := StyleZoom.cam_want(room, f + Vector2(4.0, 0.0), frame, vs, band)
			if down.y < w.y - 0.001 or right.x < w.x - 0.001:
				bad.append("%s at %s: the camera moves against the hero (%s, down %s, right %s)" % [name, c, w, down, right])
			if bad.size() > 12:
				break
	GameView.zoom_on = false
	GameView.style_a = was_style
	check(cases > 5000, "every room shape and door combination, the hero all over its floor (%d)" % cases)
	check(bad.is_empty(), "the camera keeps the hero in view and the frame on the screen: %s" % "; ".join(bad))
