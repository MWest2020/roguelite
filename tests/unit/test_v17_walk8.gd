extends TestCase
## v0.17, 28 Dec 2026 (Mark, 27 Dec: "Main characters still walk awkward"): the four characters
## walk in eight frames (contact, down, passing, up, per leg; art/v017/players.py). What must stay
## true: the strips, the worn pieces and the Super Senior forms all have the walk's frames, the
## planted foot goes back by the character's `stride` every frame (so the game, which advances a
## frame per `stride` pixels of ground, never slides a foot), the body bobs low on `down` and high
## on `up`, and the head is moved whole (no row or column of it changes between frames).

const GAME := preload("res://game/main.gd")
const WALK := 8
const CELL := Vector2i(40, 61)
const ANCHORS := "res://art/v017/players-anchors.json"


func _anchors() -> Dictionary:
	var doc = JSON.parse_string(FileAccess.get_file_as_string(ANCHORS))
	return doc if doc is Dictionary else {}


func test_the_walk_has_eight_frames_and_the_worn_pieces_follow() -> void:
	var pack := ThemePack.open("b_helpdesk")
	eq(int(pack.meta["player"].get("frames", 0)), WALK, "theme.json player.frames")
	eq(GAME.WEAR_FRAMES, WALK + 2, "a worn strip: the walk's frames and the idle's two breath poses")
	eq(GAME.IDLE_WEAR, [WALK, WALK + 1, WALK + 1, WALK], "the breath shows the worn strip's last two frames")
	for c in pack.meta.get("characters", {}).get("list", []):
		var walk := pack.texture(str(c["sprite"]))
		eq(Vector2i(walk.get_width(), walk.get_height()), Vector2i(CELL.x * WALK, CELL.y), "%s: the walk strip" % c["id"])
		var idle := pack.texture(str(c["sprite"]).get_basename() + "-idle.png")
		eq(Vector2i(idle.get_width(), idle.get_height()), Vector2i(CELL.x * GAME.IDLE_FRAMES, CELL.y), "%s: the idle strip" % c["id"])
		for rel in c.get("senior", {}).get("sprites", []):
			var t := pack.texture(str(rel))
			check(t != null and t.get_width() % WALK == 0 and (t.get_width() / WALK - CELL.x) % 2 == 0, "%s: %d frames, centred on the walk's cell" % [rel, WALK])
	var n := 0
	var behind: Array = pack.meta.get("wear_behind", [])
	for key in pack.meta.get("wear_variants", {}):
		if str(key).begins_with("_"):
			continue
		for cid in pack.meta["wear_variants"][key]:
			var t := pack.texture(str(pack.meta["wear_variants"][key][cid]))
			# (a piece worn behind the body, a pack or a cape, has a wider frame round the figure)
			var fits: bool = t != null and (t.get_width() == CELL.x * GAME.WEAR_FRAMES \
				or (behind.has(key) and t.get_width() % GAME.WEAR_FRAMES == 0 and t.get_width() / GAME.WEAR_FRAMES > CELL.x))
			check(fits, "%s for %s: %d frames on the player's cell" % [key, cid, GAME.WEAR_FRAMES])
			n += 1
	check(n >= 100, "the per-character worn strips are there (%d)" % n)


func _main(cfg: Dictionary):
	var main = preload("res://game/main.tscn").instantiate()
	cfg.merge({"controls": "mouse", "locale": "en", "no_settings": true})
	main.config = cfg
	tree.root.add_child(main)
	return main


func test_the_idle_is_told_by_the_strip_not_by_its_frame_count() -> void:
	# The walk and the idle strip both have eight frames now: the frame count cannot say which shows.
	eq(WALK, GAME.IDLE_FRAMES, "walk and idle have the same number of frames (this test's reason)")
	var pack := ThemePack.open("b_helpdesk")
	var walk_tex := pack.texture(str(pack.meta["player"]["sprite"]))
	# Standing: the idle strip, the worn pieces on their two idle frames.
	var main = _main({"seed": "WALK0008"})
	var stood := 0
	for _i in 40:
		await tree.physics_frame
		await tree.process_frame
		if main._player == null or main.sim == null or main._player_walk > 0.0:
			continue
		if main._player_idle_strip:
			stood += 1
			check(main._player.texture != walk_tex, "standing: the idle strip shows")
			check(GAME.IDLE_WEAR.has(main._wear_frame), "standing: the worn pieces show an idle frame (%d)" % main._wear_frame)
	check(stood >= 10, "the standing player shows the idle strip (%d frames seen)" % stood)
	main.queue_free()
	await tree.process_frame
	# Walking (the bot plays): the walk strip, all eight frames, the worn pieces on the same frame.
	main = _main({"seed": "WALK0008", "bot": true, "god_mode": true})
	var seen := {}
	for _i in 600:
		await tree.physics_frame
		await tree.process_frame
		if main._player == null or main.sim == null or main._player_walk <= 0.0:
			continue
		check(not main._player_idle_strip, "walking: not taken for the idle")
		eq(main._player.hframes, WALK, "walking: the strip is cut in the walk's frames")
		eq(main._wear_frame, main._player.frame, "walking: the worn pieces are on the player's frame")
		seen[main._player.frame] = true
		if failures.size() > 0 or seen.size() == WALK:
			break
	eq(seen.size(), WALK, "walking shows every one of the eight frames")
	main.queue_free()
	await tree.process_frame


func test_the_menus_keep_their_pace_and_know_the_idle_strip() -> void:
	var src := FileAccess.get_file_as_string("res://game/title_menu.gd")
	check(not src.contains("if frames == 8"), "title_menu.gd does not take an eight-frame strip for the idle")
	var menu := preload("res://game/title_menu.gd")
	eq(menu.STEP_CYCLE, 1.5, "the on-the-spot step in the menus: a whole cycle in 1.5 s, as with six frames")


func test_the_planted_foot_goes_back_by_the_stride_every_frame() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var doc := _anchors()
	check(not doc.is_empty(), "players-anchors.json reads")
	var floor_row := int(doc.get("feet_row", 0)) - 1
	for c in pack.meta.get("characters", {}).get("list", []):
		var a: Dictionary = doc.get("characters", {}).get(c["id"], {})
		var walk: Array = a.get("walk", [])
		if not eq(walk.size(), WALK, "%s: anchors for every walk frame" % c["id"]):
			continue
		var stride := int(c.get("stride", 0))
		check(stride >= 4, "%s: a stride of 4 px or more (a beat of about five steps a second or slower at the walking speed)" % c["id"])
		# A foot is on the floor for five frames in a row: its heel strike (0 / 4) to its toe-off.
		for leg in [["near", 0], ["far", 4]]:
			var toes := []
			for j in 5:
				var box: Array = walk[(int(leg[1]) + j) % WALK]["feet"][leg[0]]["box"]
				toes.append(int(box[2]))
				eq(int(box[3]), floor_row, "%s %s foot, frame %d: on the floor" % [c["id"], leg[0], (int(leg[1]) + j) % WALK])
			for j in 4:
				eq(toes[j] - toes[j + 1], stride, "%s %s foot: back by the stride from frame %d" % [c["id"], leg[0], (int(leg[1]) + j) % WALK])
		# The free foot swings without a flick: its travel in the cell in one frame is never more
		# than twice that of the frame before or after (it was +1, +3, +7, +1 in the first draft).
		for leg in [["far", 0], ["near", 4]]:
			var xs := []
			for j in 5:
				xs.append(int(walk[(int(leg[1]) + j) % WALK]["feet"][leg[0]]["box"][2]))
			for j in 3:
				var p := int(xs[j + 1]) - int(xs[j])
				var q := int(xs[j + 2]) - int(xs[j + 1])
				check(p > 0 and q > 0 and maxi(p, q) <= 2 * mini(p, q), "%s %s foot: an even swing (%d then %d px, from frame %d)" % [c["id"], leg[0], p, q, (int(leg[1]) + j) % WALK])
		# and the free foot is off the floor at the passing, clear of the planted shoe
		for leg in [["far", 2, "near"], ["near", 6, "far"]]:
			var up: Array = walk[int(leg[1])]["feet"][leg[0]]["box"]
			var down: Array = walk[int(leg[1])]["feet"][leg[2]]["box"]
			check(int(up[3]) < int(down[1]), "%s frame %d: the lifted shoe is above the planted one" % [c["id"], int(leg[1])])
		for leg in [["far", 2], ["near", 6]]:
			var box: Array = walk[int(leg[1])]["feet"][leg[0]]["box"]
			check(int(box[3]) <= floor_row - 2, "%s %s foot: lifted at the passing" % [c["id"], leg[0]])


func test_the_body_bobs_and_the_head_stays_whole() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var doc := _anchors()
	for c in pack.meta.get("characters", {}).get("list", []):
		var walk: Array = doc.get("characters", {}).get(c["id"], {}).get("walk", [])
		if walk.size() != WALK:
			fail("%s: no anchors" % c["id"])
			continue
		var img := pack.texture(str(c["sprite"])).get_image()
		var h0: Array = walk[0]["head"]
		for k in WALK:
			var h: Array = walk[k]["head"]
			# contact, down, passing, up: the head's top row at 0, +1, 0, -1 (y grows downwards)
			eq(int(h[1]) - int(h0[1]), [0, 1, 0, -1][k % 4], "%s frame %d: the bob" % [c["id"], k])
			eq(int(h[0]), int(h0[0]), "%s frame %d: the head does not move sideways" % [c["id"], k])
			eq(int(h[2]) - int(h[0]), int(h0[2]) - int(h0[0]), "%s frame %d: the head's width" % [c["id"], k])
			# the head's pixels (without the two rows at the neck) are frame 0's, moved by the bob
			var diff := 0
			for y in range(int(h0[1]), int(h0[3]) - 1):
				for x in range(int(h0[0]), int(h0[2]) + 1):
					if img.get_pixel(x, y) != img.get_pixel(k * CELL.x + x, y + int(h[1]) - int(h0[1])):
						diff += 1
			# (Jonathan carries his cup level while the body drops: its lid crosses the chin's corner)
			check(diff <= (6 if c["id"] == "hotdesker" else 0), "%s frame %d: the head is the same drawing (%d pixels differ)" % [c["id"], k, diff])


func test_the_hands_counter_swing() -> void:
	# The near hand is furthest back when its own (near) leg is furthest forward, and the other way round.
	var doc := _anchors()
	for cid in doc.get("characters", {}):
		var walk: Array = doc["characters"][cid].get("walk", [])
		if walk.size() != WALK:
			continue
		var xs := []
		for f in walk:
			xs.append(int(f["hand_r"][0]))
		eq(xs.min(), xs[0], "%s: the near hand is back at the near leg's contact" % cid)
		eq(xs.max(), xs[4], "%s: and forward at the far leg's contact" % cid)
		check(xs.max() - xs.min() >= 4, "%s: the arm swings (%d px)" % [cid, xs.max() - xs.min()])



func test_no_held_piece_blinks_for_one_frame() -> void:
	# A piece in a hand may go behind the body with its arm, but for a run of frames, never for
	# one: no walk frame has less than half the opaque pixels of both its neighbours.
	var pack := ThemePack.open("b_helpdesk")
	var zones: Dictionary = pack.meta.get("wear_zones", {})
	var n := 0
	for key in pack.meta.get("wear_variants", {}):
		if not ["right_hand", "left_hand"].has(str(zones.get(key, ""))):
			continue
		for cid in pack.meta["wear_variants"][key]:
			var t := pack.texture(str(pack.meta["wear_variants"][key][cid]))
			if t == null:
				continue
			var img := t.get_image()
			img.convert(Image.FORMAT_RGBA8)
			var data := img.get_data()
			var w := img.get_width()
			var fw := w / GAME.WEAR_FRAMES
			var count := []
			count.resize(WALK)
			count.fill(0)
			for y in img.get_height():
				var row := y * w * 4
				for x in fw * WALK:
					if data[row + x * 4 + 3] > 127:
						count[x / fw] += 1
			for k in WALK:
				var a := int(count[(k + WALK - 1) % WALK])
				var b := int(count[(k + 1) % WALK])
				check(int(count[k]) * 2 >= mini(a, b), "%s for %s, frame %d: %d opaque pixels between %d and %d" % [key, cid, k, count[k], a, b])
			n += 1
	check(n >= 100, "the held pieces were looked at (%d strips)" % n)
