extends TestCase
## The style slices (docs/plans/art-overhaul.md, game/slice/): one room in two looks, each after
## its own style frame. They open only when asked for, each plays its fight without an error and
## the same way twice, style A keeps its palette, every figure's sheets and clips fit together,
## and a painted room's template is never mirrored or given extra desks.

const MAIN := preload("res://game/main.tscn")
const DIR := "res://themes/b_helpdesk/slice/"
const FIGURES := ["hero", "klant", "stagiair", "pm"]
const CLIPS := ["idle", "walk", "wind", "strike", "hit", "freed"]


static func _json(path: String) -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string(path))
	return d if d is Dictionary else {}


func test_the_game_does_not_open_a_slice_by_itself() -> void:
	eq(StyleSlice.wanted({}), "", "no style asked: the game")
	eq(StyleSlice.wanted({"style": "b"}), "b", "--style=b")
	eq(StyleSlice.wanted({"style": "c"}), "", "an unknown style is the game")
	eq(StyleSlice.wanted({}, "A"), "a", "?style=A on the address")
	eq(StyleSlice.wanted({}, "", "b"), "b", "a preview build's preview.cfg")
	eq(StyleSlice.wanted({}, "a", "b"), "a", "the address goes before the preview file")
	eq(StyleSlice.wanted({}, "game", "b"), "", "?style=game opens the game in a preview build")
	eq(StartParams.preview_style_in("; a slice preview\nstart_floor=1\nstyle = \"b\"\n"), "b", "preview.cfg names a style")
	eq(StartParams.preview_style_in("start_floor=16\n"), "", "a floor preview names none")
	eq(StartParams.preview_style_in("style=c\n"), "", "only a or b")
	# v017 itself carries no preview.cfg (tests/unit/test_seeds.gd), so the game opens as the game.
	check(FileAccess.file_exists(StartParams.PREVIEW_PATH) or StartParams.preview_style() == "", "no preview file: no style")


func _play(style: String) -> String:
	var main = MAIN.instantiate()
	main.config = {"style": style, "bot": true, "god_mode": true, "no_settings": true}
	tree.root.add_child(main)
	await tree.process_frame
	await tree.process_frame
	var slice: StyleSlice = tree.root.get_node_or_null("StyleSlice")
	check(slice != null, "style %s: the slice stands in the game's place" % style)
	if slice == null:
		return ""
	check(not is_instance_valid(main) or main.is_queued_for_deletion(), "style %s: the game scene is gone" % style)
	var seen := {}
	var shots := 0
	var digest := ""
	var inside := true
	for f in 640:
		await tree.physics_frame
		for id in slice._actors:
			seen[int(slice._actors[id].get_meta("type"))] = true
		shots = maxi(shots, slice.sim.proj.count)
		inside = inside and slice.sim.room.is_open(slice.sim.player_pos)
		# The state at one fixed tick (a frame more or less before the first step is not the look's doing).
		if slice.sim.tick == 600 and digest.is_empty():
			var ctx := HashingContext.new()
			ctx.start(HashingContext.HASH_SHA256)
			slice.sim.enemies.digest(ctx)
			digest = ctx.finish().hex_encode() + str(slice.sim.player_pos)
	eq(seen.size(), 3, "style %s: the three colleagues walked in" % style)
	check(shots > 0, "style %s: the hero fired" % style)
	check(slice.freed > 0, "style %s: the bot freed a colleague (%d)" % [style, slice.freed])
	check(slice._hero != null and slice._hero.height > 20.0, "style %s: the hero stands" % style)
	check(inside, "style %s: the hero stays on the floor one can walk on" % style)
	check(not slice.sim.room.mirrored and slice.sim.room.obstacles.size() == slice.sim.room.template_obstacles, "style %s: the room is the picture's (not mirrored, no extra desks)" % style)
	check(not digest.is_empty(), "style %s: tick 600 was played" % style)
	slice.queue_free()
	await tree.process_frame
	return digest


func test_each_style_plays_its_room() -> void:
	var mode_before := tree.root.content_scale_mode
	var size_before := tree.root.content_scale_size
	for style in ["a", "b"]:
		var first: String = await _play(style)
		var second: String = await _play(style)
		eq(first, second, "style %s: the same fight twice" % style)
	eq(tree.root.content_scale_mode, mode_before, "a slice gives the window its own stretch mode back")
	eq(tree.root.content_scale_size, size_before, "and its own size")


func test_style_a_keeps_its_palette() -> void:
	var palette := {}
	for h in _json("res://art/slices/palette-a.json").get("colors", []):
		palette[Color(str(h)).to_rgba32()] = true
	check(palette.size() >= 16 and palette.size() <= 80, "a fixed palette of at most 80 colours (%d)" % palette.size())
	var files := ["room.png", "fx/key.png"]
	for f in FIGURES:
		files.append(f + ".png")
	for rel in files:
		var tex: Texture2D = load(DIR + "a/" + rel)
		check(tex != null, "a/%s loads" % rel)
		if tex == null:
			continue
		var img := tex.get_image()
		var off := 0
		for y in img.get_height():
			for x in img.get_width():
				var c := img.get_pixel(x, y)
				if c.a > 0.0 and (c.a < 1.0 or not palette.has(c.to_rgba32())):
					off += 1
		eq(off, 0, "a/%s: every pixel is solid and from the palette" % rel)


func test_sheets_and_clips_fit() -> void:
	var walk := {"a": 4, "b": 6}
	var views := {"a": ["s", "d", "u"], "b": ["f", "b"]}
	for style in ["a", "b"]:
		var look := _json(DIR + style + "/look.json")
		eq((look["template"]["obstacles"] as Array).is_empty(), false, "style %s: the room has its obstacles" % style)
		check(bool(look["template"].get("fixed", false)), "style %s: the room's template is fixed" % style)
		for f in FIGURES:
			var m: Dictionary = look["figures"][f]
			eq(m["facings"], views[style], "style %s: %s is drawn from every side" % [style, f])
			var cols := int(m["cols"])
			var cell := Vector2i(int(m["cell"][0]), int(m["cell"][1]))
			for k in (m["facings"] as Array).size():
				var path: String = DIR + style + "/" + (f + ".png" if style == "a" else "%s_%s.png" % [f, m["facings"][k]])
				var tex: Texture2D = load(path)
				check(tex != null, "%s loads" % path)
				if tex == null:
					continue
				eq(tex.get_width(), cols * cell.x, "%s: %d frames across" % [path, cols])
				var rows := tex.get_height() / cell.y
				for clip in CLIPS:
					check(m["clips"].has(clip), "style %s: %s has a %s" % [style, f, clip])
					for frame in m["clips"].get(clip, []):
						var row := (k if style == "a" else 0) + int(frame) / cols
						check(row < rows, "style %s: %s's %s frame %d is on the sheet" % [style, f, clip, int(frame)])
			eq((m["clips"]["walk"] as Array).size(), walk[style], "style %s: %s walks in %d frames" % [style, f, walk[style]])


func test_a_fixed_template_is_the_room() -> void:
	var tpl := {"id": "t", "fixed": true, "obstacles": [{"rect": [100, 100, 48, 32], "blocksShots": true}]}
	for n in 12:
		var rng := RandomNumberGenerator.new()
		rng.seed = 100 + n
		var room := RoomLayout.generate(rng, n, 3, [2], [tpl])
		check(not room.mirrored, "a fixed template is not mirrored (%d)" % n)
		eq(room.obstacles.size(), 1, "and gets no desks along the walls (%d)" % n)
		eq(room.obstacles[0], Rect2i(100, 100, 48, 32), "its furniture stands where it was drawn (%d)" % n)
