extends TestCase
## v0.15r (Mark, 21 Dec 2026: "Death animations, hit animations etc. Dit brengt een game tot leven.
## Niet lopen, bij stilstaan.", "The shiterating joke. I still need it somewhere.", "Printer death
## scale issue"): colleagues stand still without walking, flinch on a hit, switch off when freed;
## the down toast gives the last word to the printer and the CEO.


func _main(seed_code: String):
	var tree := Engine.get_main_loop() as SceneTree
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": seed_code, "controls": "mouse", "locale": "en", "no_settings": true}
	tree.root.add_child(main)
	return main


## v0.17: a type drawn as a strip (no `anim` sheet): the v0.15r look these tests check. The drawn
## sheets have their own tests (tests/unit/test_v17.gd).
func _plain_type() -> int:
	var defs := ThemePack.open("b_helpdesk").enemy_defs()
	for t in defs.size():
		if not defs[t].has("anim") and not defs[t].get("boss", false):
			return t
	return 0


func test_the_last_word_when_you_go_down() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for key in ["DOWN_BY_PRINTER", "DOWN_BY_BOSS_CEO", "DOWN_AGAIN_0"]:
		check(pack.string_keys.has(key), "%s in the theme text" % key)
	var main = _main("DOWNBY15")
	await (Engine.get_main_loop() as SceneTree).physics_frame
	var ids: Array = pack.enemy_defs().map(func(d): return str(d["id"]))
	main.sim.last_hit_by = ids.find("de_printer")
	eq(main._down_line(), main.tr("DOWN_BY_PRINTER"), "the little printer: scale issue")
	main.sim.last_hit_by = ids.find("boss_printer")
	eq(main._down_line(), main.tr("DOWN_BY_PRINTER"), "the great printer is a printer too (its family)")
	main.sim.last_hit_by = ids.find("boss_ceo")
	check(main.tr("DOWN_BY_BOSS_CEO").contains("shiterating"), "the CEO's line is the shiterating one")
	eq(main._down_line(), main.tr("DOWN_BY_BOSS_CEO"), "the CEO has the last word")
	# Someone without a line: the plain toast the first time on a seed, the CEO's memo after that.
	main._down_seed = ""
	main.sim.last_hit_by = ids.find("de_stagiair")
	eq(main._down_line(), main.tr("UI_DOWN"), "first down on a seed: the plain toast")
	check(main._down_line().contains("shiterating"), "second down in a row on the same seed: the CEO's memo")
	main.queue_free()


func test_a_colleague_standing_still_does_not_walk() -> void:
	var main = _main("IDLE0015")
	var tree := Engine.get_main_loop() as SceneTree
	await tree.physics_frame
	var sim: CoreSim = main.sim
	var e: int = sim._add_enemy(_plain_type(), Vector2(300, 300), 1.0, false)
	sim.enemies.born_tick[e] = -1000
	main._render(false)
	var frames := {}
	var ys := {}
	for k in 80:
		sim.enemies.pos[e] = Vector2(300, 300)
		main._render(false)
		frames[main._enemy_sprites[e].frame] = true
		ys[main._enemy_sprites[e].position.y] = true
		sim.tick += 1
	eq(frames.keys(), [0], "standing: the first frame only")
	eq(ys.size(), 2, "standing: it breathes (a 1-pixel rise now and then)")
	frames.clear()
	for k in 40:
		sim.enemies.pos[e] = Vector2(300 + k * 2, 300)
		main._render(false)
		frames[main._enemy_sprites[e].frame] = true
		sim.tick += 1
	check(frames.size() >= 3, "moving: it walks (%d frames)" % frames.size())
	main.queue_free()


func test_a_hit_squashes_and_a_freed_colleague_switches_off() -> void:
	var main = _main("FLINCH15")
	var tree := Engine.get_main_loop() as SceneTree
	await tree.physics_frame
	var sim: CoreSim = main.sim
	var e: int = sim._add_enemy(_plain_type(), Vector2(400, 300), 1.0, false)
	sim.enemies.hurt_tick[e] = sim.tick
	main._render(false)
	check(main._enemy_sprites[e].scale.x > 1.05 and main._enemy_sprites[e].scale.y < 0.95, "hit: squashed (%s)" % str(main._enemy_sprites[e].scale))
	sim.tick += main.HIT_TICKS + 1
	main._render(false)
	check(main._enemy_sprites[e].scale.is_equal_approx(Vector2.ONE), "and back after the flinch")
	main._free_anim(Vector2(400, 300), _plain_type(), 0)
	var fs: Sprite2D = main._freed[0][0]
	check(fs.visible, "a freed colleague stays on screen a moment")
	var heights := []
	for k in int(main.FREED_SECONDS * 60.0) + 2:
		main._freed_step(CoreSim.DT)
		heights.append(fs.scale.y)
	check(heights[20] < 0.5, "it collapses to a line (%.2f)" % heights[20])
	check(not fs.visible and main._freed.is_empty(), "then it is gone")
	main.queue_free()


## Enemy unify pass (28 Dec 2026): a strip type stands on the same contact shadow as a sheet type,
## flat on the floor whatever its pose does to the sprite, and it is the only one: the shadow that
## was baked into the strips is gone.
func test_a_strip_type_has_a_contact_shadow() -> void:
	var main = _main("SHADOW15")
	var tree := Engine.get_main_loop() as SceneTree
	await tree.physics_frame
	var sim: CoreSim = main.sim
	var e: int = sim._add_enemy(_plain_type(), Vector2(400, 300), 1.0, false)
	sim.enemies.born_tick[e] = -1000
	main._render(false)
	var s: Sprite2D = main._enemy_sprites[e]
	var sh: Sprite2D = s.get_node_or_null("shadow")
	check(sh != null and sh.visible and sh.texture != null, "a shadow under the strip")
	if sh != null:
		check(sh.show_behind_parent, "behind the figure")
		# A pose that lifts, turns and stretches the sprite (a stomp's rise, a dash's lean).
		var feet := s.position
		var gap: float = main._strip_gap(s.texture, s.hframes)
		check(gap >= 1.0, "the strip's soles stand above the cell's bottom (%.0f rows)" % gap)
		s.position = feet + Vector2(3, -2)
		s.rotation = 0.28
		s.scale = Vector2(1.16, 0.86)
		main._strip_shadow(e, feet)
		check(is_zero_approx(s.rotation + sh.rotation) and not is_zero_approx(sh.rotation), "the turn is undone (%.2f)" % sh.rotation)
		var want := s.position + Vector2(0, feet.y - s.position.y - 2.0 - gap)
		check(sh.global_position.distance_to(s.get_parent().to_global(want) if s.get_parent() is Node2D else want) < 0.01, "flat on the floor under the soles (%s)" % str(sh.global_position))
		check(absf(s.scale.x * sh.scale.x - s.scale.y * sh.scale.y) < 0.001 and s.scale.x * sh.scale.x < 1.0, "the stretch is undone, and it shrinks while the figure is up")
	main.queue_free()


func test_a_freed_strip_colleague_keeps_its_shadow_until_it_collapses() -> void:
	var main = _main("SHADOW16")
	await (Engine.get_main_loop() as SceneTree).physics_frame
	main._free_anim(Vector2(400, 300), _plain_type(), 0)
	var fs: Sprite2D = main._freed[0][0]
	var fsh: Sprite2D = fs.get_node_or_null("shadow")
	check(fsh != null and fsh.visible, "the freed figure stands on its shadow")
	main._freed_step(CoreSim.DT)
	check(fsh.visible and (fs.scale * fsh.scale).is_equal_approx(Vector2.ONE), "whole and flat during the pop (%s)" % str(fs.scale * fsh.scale))
	for k in int(main.FREED_SECONDS * 60.0) + 2:
		main._freed_step(CoreSim.DT)
	check(not fs.visible, "gone with the figure")
	main.queue_free()


func test_no_baked_shadow_in_the_strips() -> void:
	# Exactly one shadow: every strip the game loads for a type without a sheet (its sprite, its
	# stage variants, its phase sprite, its pose frames) has clear or opaque pixels only.
	var pack := ThemePack.open("b_helpdesk")
	var rels := {}
	for def in pack.enemy_defs():
		if def.get("anim", null) is Dictionary and not str(def["anim"].get("sheet", "")).is_empty():
			continue
		rels[str(def["sprite"])] = true
		for v in (def.get("variants", {}) as Dictionary).values():
			rels[str(v)] = true
		var ph := str((def.get("phase_sprite", {}) as Dictionary).get("sprite", ""))
		if not ph.is_empty():
			rels[ph] = true
		for pose in ["yell"]:
			var prel := str(def["sprite"]).replace(".png", "-%s.png" % pose)
			if ResourceLoader.exists(pack.dir + prel):
				rels[prel] = true
	check(rels.size() >= 70, "the old strips are there (%d)" % rels.size())
	var bad: Array = []
	for rel in rels:
		var img: Image = pack.texture(rel).get_image()
		if img.is_compressed():
			img.decompress()
		var soft := 0
		for y in img.get_height():
			for x in img.get_width():
				var a := img.get_pixel(x, y).a
				if a > 0.004 and a < 0.996:
					soft += 1
		if soft > 0:
			bad.append("%s (%d)" % [rel, soft])
	check(bad.is_empty(), "no partly transparent pixel (a baked shadow) in: %s" % ", ".join(bad))
