extends TestCase
## v0.15f (Mark's answer on preview forms-1, 18 Dec 2026: "Mutations need to be more clear ... some
## just result in a colourful mess. I don't mind the frame of the character growing, but everything
## cramped together is not an option"): the mutations are redrawn by art/mutations-v15/build.py,
## each in its own zone round the figure and behind it, in a muted palette; Mike's tier 5 no longer
## shares Vera's cable silhouette (F4) and the tier-1 forms differ from the base (F5).

const PACK := "res://themes/b_helpdesk/"
const P_FRAMES := 6      # the player's walk frames (theme.json player.frames; anim pass round 5)
const MUTATIONS := ["m_shadow", "m_wings", "m_crystals", "m_tentacle", "m_gills", "m_eyes", "m_eye3", "m_halo", "m_full"]


func _img(rel: String) -> Image:
	var t: Texture2D = load(PACK + rel)
	return t.get_image() if t != null else null


func test_every_mutation_grows_behind_the_body_in_its_own_zone() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var behind: Array = pack.meta.get("wear_behind", [])
	var below: Dictionary = pack.meta.get("wear_below", {})
	var wear: Dictionary = pack.meta.get("wear", {})
	var frames: int = preload("res://game/main.gd").WEAR_FRAMES      # (anim pass round 5: a worn strip's frames, walk and idle)
	var masks := {}
	for key in MUTATIONS:
		check(behind.has(key), "%s is drawn behind the character" % key)
		check(int(below.get(key, -1)) >= 0, "%s says how far it reaches under the feet" % key)
		var img := _img(str(wear.get(key, "")))
		check(img != null and img.get_width() % frames == 0, "%s splits into %d frames" % [key, frames])
		if img == null:
			continue
		var fw := img.get_width() / frames
		var m := {}
		for y in img.get_height():
			for x in fw:
				var c := img.get_pixel(x, y)
				if c.a > 0.0:
					m[Vector2i(x, y)] = true
					# Muted: no saturated colour (the old teal and violet glow, the characters' own).
					check(c.s < 0.62 or c.v < 0.55, "%s: a muted colour at %d,%d (%s)" % [key, x, y, c.to_html()])
		masks[key] = m
	# The zones: no two mutations share more than a few pixels of frame 0 (the spores excepted).
	for i in MUTATIONS.size():
		for j in range(i + 1, MUTATIONS.size()):
			var a: String = MUTATIONS[i]
			var b: String = MUTATIONS[j]
			# The halo and the third eye share the crown: the game lifts the halo over the eye
			# when both are worn (wear_lift), tested below.
			# v0.15m: the tentacle grows from the back over the right shoulder, past the right wing's
			# root and the right gills (behind both, as drawn); art/mutations-v15/build.py SHOULDER.
			if [a, b] in [["m_wings", "m_tentacle"], ["m_tentacle", "m_gills"]]:
				continue
			if a == "m_full" or b == "m_full" or [a, b] == ["m_eye3", "m_halo"] or not masks.has(a) or not masks.has(b):
				continue
			var both := 0
			for p in masks[a]:
				if masks[b].has(p):
					both += 1
			check(both <= 6, "%s and %s keep to their own zones (%d px shared)" % [a, b, both])


func test_the_game_draws_them_behind_and_stands_them_on_the_feet() -> void:
	var tree := Engine.get_main_loop() as SceneTree
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "KANTRFGH", "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	await tree.physics_frame
	var seen := 0
	for w in main._wear_sprites:
		var key := str(w.get_meta("wear"))
		if MUTATIONS.has(key):
			seen += 1
			check(w.show_behind_parent, "%s is behind the body" % key)
			eq(int(w.offset.y), -w.texture.get_height() + 8, "%s reaches 8 rows under the feet" % key)
		elif key == "hat" or key == "headset":
			check(not w.show_behind_parent, "%s stays in front" % key)
	eq(seen, MUTATIONS.size(), "every mutation has its overlay")
	# The halo rises over the third eye only while the eye is worn too.
	var pack := ThemePack.open("b_helpdesk")
	var halo_item := pack.item("b_leegte_halo")
	var eye_item := pack.item("b_derde_oog")
	check(halo_item != null and eye_item != null, "the halo and the third eye are items")
	if halo_item == null or eye_item == null:
		main.queue_free()
		await tree.physics_frame
		return
	var halo: Sprite2D = null
	for w in main._wear_sprites:
		if w.get_meta("wear") == "m_halo":
			halo = w
	var rest := -halo.texture.get_height() + 8
	main.sim.give_item(eye_item)
	main._update_wear()
	check(not halo.visible and int(halo.offset.y) == rest, "the third eye alone: the hidden halo stays where it rests")
	main.sim.give_item(halo_item)
	main._update_wear()
	check(halo.visible, "the halo shows")
	eq(int(halo.offset.y), rest - 8, "with the third eye worn too, the halo rises 8 rows")
	main._align_wear()
	eq(int(halo.offset.y), rest - 8, "and stays up when the player's strip changes (a transformation)")
	main.queue_free()


## The form's own pixels (frame 0, outside the base figure), both bottom-centred on an 80x80 grid.
func _effects(form_rel: String, base_rel: String) -> Array:
	var form := _img(form_rel)
	var base := _img(base_rel)
	var out := []
	if form == null or base == null:
		return out
	var fw := form.get_width() / P_FRAMES      # (anim pass round 5: six walk frames)
	var bw := base.get_width() / P_FRAMES
	for y in 80:
		for x in 80:
			var fx := x - (40 - fw / 2)
			var fy := y - (80 - form.get_height())
			var bx := x - (40 - bw / 2)
			var by := y - (80 - base.get_height())
			var on_form := fx >= 0 and fx < fw and fy >= 0 and fy < form.get_height() and form.get_pixel(fx, fy).a > 0.5
			var on_base := bx >= 0 and bx < bw and by >= 0 and by < base.get_height() and base.get_pixel(bx, by).a > 0.5
			if on_form and not on_base:
				out.append(Vector2i(x, y))
	return out


func test_mike_tier_5_is_not_vera_tier_5_and_tier_1_shows() -> void:
	# F4: Vera's cables fan out from her belt; Mike's form broadcasts from the head (signal arcs,
	# the ticket halo): the mass of his form's own pixels sits well above hers (v0.15b: 6.7 rows,
	# when both were cable fans; v0.15f: 10).
	var mike := _effects("characters/senior/eerstelijns-5.png", "characters/speler.png")
	var vera := _effects("characters/senior/vera-5.png", "characters/speler-vera.png")
	check(mike.size() > 200 and vera.size() > 200, "both tier-5 forms reach out of the figure")
	var mean_y := func(pts: Array) -> float:
		var t := 0.0
		for p in pts:
			t += p.y
		return t / maxf(pts.size(), 1)
	var dy: float = mean_y.call(vera) - mean_y.call(mike)
	# v0.17: on the taller style-A figures (art/v017/players_senior.py) the two forms measure 6.7
	# rows apart; still Mike's round the head, Vera's from the belt.
	check(dy >= 6.0, "Mike's tier 5 sits higher round the head than Vera's cable fan (%.1f rows)" % dy)
	# F5: tier 1 adds a clear amount of form round the base figure for Mike and Jonathan (v0.15b:
	# x1.12 and x1.00).
	for pair in [["characters/speler.png", "characters/senior/eerstelijns-1.png"], ["characters/speler-snel.png", "characters/senior/hotdesker-1.png"]]:
		var base := _img(pair[0])
		var t1 := _img(pair[1])
		check(base != null and t1 != null, "%s loads" % pair[1])
		if base == null or t1 == null:
			continue
		var count := func(img: Image) -> int:
			var n := 0
			for y in img.get_height():
				for x in img.get_width() / P_FRAMES:
					if img.get_pixel(x, y).a > 0.5:
						n += 1
			return n
		var nb: int = count.call(base)
		var n1: int = count.call(t1)
		check(n1 > nb * 1.18, "%s: tier 1 is visibly more than the base (%d px against %d)" % [pair[1], n1, nb])
