extends TestCase
## The style slices (docs/plans/art-overhaul.md, game/slice/): one room in two looks. They open
## only when asked for, both play the same fight without an error, style A keeps its palette and
## its eight-frame walk, and every figure's rig and clips fit together.

const MAIN := preload("res://game/main.tscn")
const DIR := "res://themes/b_helpdesk/slice/"
const FIGURES := ["hero", "klant", "stagiair", "pm"]
const BONES := ["hip", "torso", "head", "arm_f", "forearm_f", "arm_b", "forearm_b", "thigh_f", "shin_f", "thigh_b", "shin_b"]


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


func test_both_styles_play_the_same_room() -> void:
	var digests := []
	var _mode_before := tree.root.content_scale_mode
	for style in ["a", "b"]:
		var main = MAIN.instantiate()
		main.config = {"style": style, "bot": true, "god_mode": true, "no_settings": true}
		tree.root.add_child(main)
		await tree.process_frame
		await tree.process_frame
		var slice: StyleSlice = tree.root.get_node_or_null("StyleSlice")
		check(slice != null, "style %s: the slice stands in the game's place" % style)
		if slice == null:
			continue
		check(not is_instance_valid(main) or main.is_queued_for_deletion(), "style %s: the game scene is gone" % style)
		var seen := {}
		var shots := 0
		var digest := ""
		for f in 440:
			await tree.physics_frame
			for id in slice._actors:
				seen[int(slice._actors[id].get_meta("type"))] = true
			shots = maxi(shots, slice.sim.proj.count)
			# The state at one fixed tick (a frame more or less before the first step is not the look's doing).
			if slice.sim.tick == 400 and digest.is_empty():
				var ctx := HashingContext.new()
				ctx.start(HashingContext.HASH_SHA256)
				slice.sim.enemies.digest(ctx)
				digest = ctx.finish().hex_encode() + str(slice.sim.player_pos)
		eq(seen.size(), 3, "style %s: the three colleagues walked in" % style)
		check(shots > 0, "style %s: the hero fired" % style)
		check(slice.freed > 0, "style %s: the bot freed a colleague (%d)" % [style, slice.freed])
		check(slice._hero != null and slice._hero.height > 20.0, "style %s: the hero stands" % style)
		check(not slice._prop_nodes.is_empty(), "style %s: the furniture is drawn" % style)
		check(not digest.is_empty(), "style %s: tick 400 was played" % style)
		digests.append(digest)
		slice.queue_free()
		await tree.process_frame
	if digests.size() == 2:
		eq(digests[0], digests[1], "the look changes nothing in the fight")
	eq(tree.root.content_scale_mode, _mode_before, "style B gives the window its own stretch mode back")


func test_style_a_keeps_its_palette_and_walk() -> void:
	var palette := {}
	for h in _json("res://art/slices/palette-a.json").get("colors", []):
		palette[Color(str(h)).to_rgba32()] = true
	eq(palette.size(), 32, "32 colours")
	var sheets := _json(DIR + "a/sheets.json")
	eq(int(sheets["figures"]["hero"]["walk"]["frames"]), 8, "the walk has eight frames")
	var files := ["room.png", "fx/key.png"]
	for f in FIGURES:
		files.append(f + ".png")
		eq(int(sheets["figures"][f]["walk"]["frames"]), 8, "%s walks in eight frames" % f)
	for p in _json(DIR + "props.json")["a"]:
		files.append("props/%s.png" % p)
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


func test_rigs_and_clips_fit() -> void:
	var anims := _json(DIR + "anims.json")
	for clip in ["idle", "walk", "attack", "hit", "freed"]:
		check(anims["clips"].has(clip), "clip %s" % clip)
		for bone in BONES:
			check(anims["clips"][clip]["keys"].has(bone), "%s moves %s" % [clip, bone])
	for f in FIGURES:
		var rig := _json(DIR + "b/%s.json" % f)
		for bone in BONES:
			check(rig["bones"].has(bone), "%s has a %s" % [f, bone])
		for bone in rig["bones"]:
			var b: Dictionary = rig["bones"][bone]
			check(str(b["parent"]).is_empty() or rig["bones"].has(b["parent"]), "%s: %s hangs on a bone" % [f, bone])
			if b.has("img"):
				check(ResourceLoader.exists(DIR + "b/%s/%s.png" % [f, b["img"]]), "%s: the picture of %s" % [f, bone])
		check(float(rig["height"]) > 80.0 and float(rig["height"]) < 130.0, "%s is a person's height on a 540 screen (%.0f)" % [f, float(rig["height"])])
	# A rig builds and plays every clip.
	var pack := ThemePack.open("b_helpdesk")
	var a := RigActor.new()
	tree.root.add_child(a)
	a.setup(_json(DIR + "b/hero.json"), anims, "hero", func(part: String) -> Texture2D: return pack.texture("slice/b/hero/%s.png" % part))
	for clip in anims["clips"]:
		a.once(clip)
		await tree.process_frame
		check(a.busy(), "the hero plays %s" % clip)
	a.queue_free()
	await tree.process_frame
