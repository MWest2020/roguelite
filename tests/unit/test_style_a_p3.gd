extends TestCase
## Style A, phase 3 (the floor-4 gate's points that a test can hold, docs/reference/style-a.md): a
## big figure's hit is a white outline, not a white figure, and at most twice a second; the ticker
## (the floor's banner, a boss's card, a toast) never lies over a fight; two speech bubbles never
## lie over each other; a shield shows only where it stops a shot.

const MAIN := preload("res://game/main.tscn")
const F := preload("res://tests/lib/fixtures.gd")


func _start(cfg: Dictionary) -> Node:
	var main = MAIN.instantiate()
	main.config = {"seed": "STYLEAAA", "no_settings": true, "locale": "en", "controls": "mouse", "look": "a"}
	main.config.merge(cfg, true)
	tree.root.add_child(main)
	await tree.process_frame
	return main


func _stop(main: Node) -> void:
	main.queue_free()
	await tree.process_frame
	await tree.process_frame


func _def(main: Node, id: String) -> int:
	var defs: Array = main.pack.enemy_defs()
	for t in defs.size():
		if str(defs[t].get("id", "")) == id:
			return t
	return -1


## Which figures count as big: the bosses and the group, not a colleague or a small thing.
func test_big_figures() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var f := StyleFigures.open(pack)
	for id in ["boss-picket", "boss-purpose", "boss-manager"]:
		check(f.big(id), "%s is big" % id)
	for id in ["de-klant", "de-melding", "de-printer", "de-ambassadeur"]:
		check(not f.big(id), "%s is not big" % id)


## The gate: "the whole picket group strobes white, a block of 100 x 100 pixels every 5-7 frames".
## Under steady fire a big figure shows the outline flash (never the white figure), and a new flash
## waits A_FLASH_GAP_BIG ticks; a colleague keeps its white frame.
func test_a_big_figure_flashes_its_outline_at_most_twice_a_second() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var tb := _def(main, "boss_picket")
	var tc := _def(main, "de_klant")
	if not check(tb >= 0 and tc >= 0, "the types are there"):
		await _stop(main)
		return
	var b := F.add_enemy(sim, sim.player_pos + Vector2(0, -160), tb)
	var c := F.add_enemy(sim, sim.player_pos + Vector2(160, -60), tc)
	await tree.process_frame
	var flashes := {b: [], c: []}
	for i in 90:
		# (a hit every third tick on both: steady fire)
		if sim.tick % 3 == 0:
			for e in [b, c]:
				if sim.enemies.alive[e] != 0:
					sim.enemies.hurt_tick[e] = sim.tick
		await tree.physics_frame
		for e in [b, c]:
			var s: Sprite2D = main._enemy_sprites[e]
			if s.material == main._a_white or s.material == main._a_rim:
				flashes[e].append([sim.tick, s.material])
	check(not flashes[b].is_empty(), "the boss does flash")
	for f in flashes[b]:
		check(f[1] == main._a_rim, "tick %d: the boss's flash is its outline, not a white figure" % f[0])
	var starts := []
	for f in flashes[b]:
		if starts.is_empty() or int(f[0]) - int(starts[-1]) > 2:
			starts.append(int(f[0]))
	for j in range(1, starts.size()):
		check(starts[j] - starts[j - 1] >= main.A_FLASH_GAP_BIG, "boss flashes %d and %d ticks apart" % [starts[j - 1], starts[j]])
	check(not flashes[c].is_empty() and flashes[c][0][1] == main._a_white, "a colleague keeps its white frame")
	await _stop(main)


## The gate: "the floor's toast stays over the bottom of the room while enemies are active; the
## Fungus is hidden under it for 50 frames". In a fight the ticker takes a place clear of the whole
## fight; with none clear it is not drawn and its clock stands still; it comes back once a place
## is clear.
func test_the_ticker_never_covers_the_fight() -> void:
	var main = await _start({"god_mode": true})
	var hud = main._hud
	var sim: CoreSim = main.sim
	main._started = true
	hud.waiting = false
	hud._banner_time = 0.0
	hud._intro_time = 0.0
	if sim.enemies.alive_count() == 0:
		F.add_enemy(sim, sim.player_pos + Vector2(200, -100))
	hud.toast("AN ITEM: a line about the item that was just picked up")
	# Shots that stand still along the bottom of the room and right under the band: both places.
	for x in range(8, 476, 10):
		for y in [236.0, 248.0, 260.0, 40.0, 52.0, 64.0]:
			sim.eshots.add(GameView.to_world(Vector2(x, y) + GameView.cam), Vector2.ZERO, 0)
	await tree.process_frame
	var t0: float = hud._toast_time
	for i in 20:
		await tree.physics_frame
		check(hud._a_ticker_box == Rect2() or hud._a_fight_clear(hud._a_ticker_box, 0.0), "frame %d: never over the fight (%s)" % [i, str(hud._a_ticker_box)])
	eq(hud._a_ticker_box, Rect2(), "both places taken: not drawn")
	check(hud._toast_time >= t0 - 0.05, "and its clock stands still (%.2f of %.2f)" % [hud._toast_time, t0])
	sim.eshots.clear()
	for i in 20:
		await tree.physics_frame
	check(hud._a_ticker_box != Rect2(), "a place clear again: it is back")
	await _stop(main)


## The gate: "two barks overlap each other, the first covers the boss's card". Bubbles drawn in one
## frame never lie over each other nor over the ticker.
func test_bubbles_never_cover_each_other() -> void:
	var main = await _start({"god_mode": true})
	var hud = main._hud
	var sim: CoreSim = main.sim
	main._started = true
	hud.waiting = false
	var at: Vector2 = sim.player_pos + Vector2(-60, -170)
	var a := F.add_enemy(sim, at)
	var b := F.add_enemy(sim, at + Vector2(48, 0))
	var seen := 0
	for i in 40:
		hud._barks = [[sim.enemies.id[a], "a first line said by one of them, long enough to wrap", 2.0], [sim.enemies.id[b], "and a second one at the same time, as long", 2.0]]
		await tree.physics_frame
		await tree.process_frame
		var boxes: Array = hud._a_bubbles_drawn
		seen = maxi(seen, boxes.size())
		for j in boxes.size():
			for k in range(j + 1, boxes.size()):
				check(not (boxes[j] as Rect2).intersects(boxes[k]), "frame %d: bubbles %d and %d apart" % [i, j, k])
			if hud._a_ticker_box.has_area():
				check(not (boxes[j] as Rect2).intersects(hud._a_ticker_box), "frame %d: bubble %d clear of the ticker" % [i, j])
	check(seen >= 2, "both bubbles were drawn in one frame at least once (%d at most)" % seen)
	await _stop(main)


## Phase 3: figures.json `strike_cycle` (the Picket Line's march: four drawings in turn while the
## blow lasts): true is four ticks a drawing, a number that many, anything else off.
func test_strike_cycle_ticks() -> void:
	eq(StyleFigures.cycle_ticks(true), 4, "true: four ticks a drawing")
	eq(StyleFigures.cycle_ticks(false), 0, "false: off")
	eq(StyleFigures.cycle_ticks(6), 6, "a number: that many")
	eq(StyleFigures.cycle_ticks(5.0), 5, "a JSON number: that many")
	eq(StyleFigures.cycle_ticks(null), 0, "none: off")


## Phase 3 (an enemy hidden behind furniture is a readability bug, rule 8): the furniture layer
## names the solid piece in front of a figure that hides at least half its body; a piece behind the
## figure, a piece that is not solid, or one that hides only its legs names none (main.gd then
## draws the figure's outline over the piece, `_a_ghost`).
func test_furniture_in_front_of_a_hidden_figure() -> void:
	var layer = load("res://game/prop_layer.gd").new()
	var img := Image.create_empty(40, 42, false, Image.FORMAT_RGBA8)
	img.fill(Color.WHITE)
	var piece := Sprite2D.new()
	piece.texture = ImageTexture.create_from_image(img)
	piece.centered = false
	piece.offset = Vector2(-20, -42)
	piece.position = Vector2(200, 150)
	piece.set_meta("solid", true)
	piece.set_meta("obstacle", Rect2(180, 140, 40, 10))
	layer._sprites.append(piece)
	# a figure 20 units tall, feet 6 units behind the piece's foot line, right behind it
	var body := Rect2(195, 124, 12, 20)
	check(layer.a_cover(body, 144.0, 0.5) == piece, "a small figure right behind the piece: hidden, the piece is named")
	check(layer.a_cover(body, 151.0, 0.5) == null, "feet in front of the foot line: none")
	check(layer.a_cover(Rect2(230, 124, 12, 20), 144.0, 0.5) == null, "beside the piece: none")
	check(layer.a_cover(Rect2(195, 34, 12, 110), 144.0, 0.5) == null, "a tall figure with only its legs behind it: none")
	piece.set_meta("solid", false)
	check(layer.a_cover(body, 144.0, 0.5) == null, "a piece that is not solid: none")
	piece.free()
	layer.free()


## In the game: a Notification (25 pixels) put right behind a solid piece of furniture shows its
## outline over the piece; moved in front of it, the outline goes.
func test_a_hidden_colleague_shows_its_outline_in_the_game() -> void:
	var main = await _start({"god_mode": true, "floor": 4})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var piece: Sprite2D = null
	for r in sim.floor.rooms:
		sim.enter_room(r.id, -1)
		await tree.process_frame
		await tree.process_frame
		for s in main._props._sprites:
			if s.get_meta("solid", true) and (s.get_meta("obstacle", Rect2()) as Rect2).has_area():
				piece = s
				break
		if piece != null:
			break
	if not check(piece != null, "a room of the floor has a solid piece"):
		await _stop(main)
		return
	var t := _def(main, "de_melding")
	if not check(t >= 0, "the Notification is there"):
		await _stop(main)
		return
	var o: Rect2 = piece.get_meta("obstacle")
	for e in sim.enemies.count:
		sim.enemies.alive[e] = 0
	var k := F.add_enemy(sim, Vector2(o.get_center().x, o.position.y - 16.0), t)
	sim.enemies.speed[k] = 0.0
	var seen := false
	for i in 6:
		sim.enemies.pos[k] = Vector2(o.get_center().x, o.position.y - 16.0)
		await tree.process_frame
		if k < main._a_ghosts.size() and main._a_ghosts[k] != null and main._a_ghosts[k].visible:
			seen = true
			# (the mask is in the ghost's own space: the piece where it stands, whatever the camera
			# and the shake do, code review M1)
			var g: Sprite2D = main._a_ghosts[k]
			var gm := g.material as ShaderMaterial
			eq(g.position + (gm.get_shader_parameter("piece_at") as Vector2), piece.position + piece.offset, "the mask lies on the piece")
			eq(g.position, main._enemy_sprites[k].position, "the outline on the figure")
	check(seen, "behind the piece: its outline shows over it")
	var gone := true
	for i in 6:
		sim.enemies.pos[k] = Vector2(o.get_center().x, o.end.y + 30.0)
		await tree.process_frame
		if i > 1 and k < main._a_ghosts.size() and main._a_ghosts[k] != null and main._a_ghosts[k].visible:
			gone = false
	check(gone, "in front of it: no outline")
	await _stop(main)


## Phase 3 (f4 gate 2: "the white puff still covers the Fungus"): the small things flash their
## outline too; a colleague keeps its white frame.
func test_small_things_flash_their_outline() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var f := StyleFigures.open(pack)
	for id in ["de-zwam", "de-melding", "de-printer"]:
		check(f.small(id), "%s is a small thing" % id)
	for id in ["de-klant", "de-marketeer", "boss-purpose"]:
		check(not f.small(id), "%s is not" % id)


## Phase 3 (f4 gate 1: the Marketeer's shout started 10 px ahead of the megaphone): a fan of three
## wide enough keeps its aimed middle shot at the hand; the narrow fans of floor 1 keep theirs.
func test_a_fan_of_three_keeps_its_aimed_shot_at_the_hand() -> void:
	StyleShots._levels.clear()
	eq(Array(StyleShots.fan_levels(3, 18.0)), [1, 0, 1], "the Marketeer's fan (36 degrees): the middle shot at the hand, the outer two dealt out")
	var r := StyleShots.fan_lead(3, 18.0, 1)
	check(r < StyleShots.FAN_R0 + 2.0 * StyleShots.FAN_STEP, "the outer two less far out than two steps (%.0f px)" % r)
	# (code review 2 L2: and no two of the three touch at the hand: FAN_CLEAR apart, the shots' size)
	var ang := deg_to_rad(18.0)
	check(2.0 * r * sin(ang) >= StyleShots.FAN_CLEAR - 0.01, "the outer two FAN_CLEAR apart")
	check(sqrt(StyleShots.FAN_R0 * StyleShots.FAN_R0 + r * r - 2.0 * StyleShots.FAN_R0 * r * cos(ang)) >= StyleShots.FAN_CLEAR - 0.01, "the middle and an outer one FAN_CLEAR apart")
	for g in [9.0, 13.0, 14.0, 18.0, 20.0]:
		var lv := StyleShots.fan_levels(3, g)
		var rr := []
		for j in 3:
			rr.append(StyleShots.fan_lead(3, g, lv[j]))
		var a := deg_to_rad(g)
		var dmin := INF
		for p in [[0, 1], [1, 2], [0, 2]]:
			var ra: float = rr[p[0]]
			var rb: float = rr[p[1]]
			dmin = minf(dmin, sqrt(ra * ra + rb * rb - 2.0 * ra * rb * cos(a * (p[1] - p[0]))))
		check(dmin >= StyleShots.FAN_CLEAR - 0.01, "a fan of three, %d degrees a gap (%s): no two shots touch at the hand (%.1f)" % [int(g), str(lv), dmin])


## Phase 3 (f4 gate 1: "the banner walls draw over the boss"): a point inside a figure's drawing.
func test_a_point_inside_a_drawing() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var t := _def(main, "boss_picket")
	if not check(t >= 0, "the Picket Line is there"):
		await _stop(main)
		return
	var k := F.add_enemy(sim, sim.player_pos + Vector2(0, -150), t)
	await tree.process_frame
	await tree.process_frame
	var fid: String = main._afig_ids[t]
	# (code review 3 L4: against the sprite as drawn, not the code's own formula)
	var s: Sprite2D = main._enemy_sprites[k]
	var drawn := Rect2(s.position + s.offset, s.region_rect.size)
	var mid := GameView.to_world(drawn.get_center())
	check(main._a_inside(k, mid, fid), "the middle of its drawing: inside")
	check(main._a_inside(k, GameView.to_world(Vector2(drawn.position.x + 4.0, drawn.end.y - 4.0)), fid), "its drawing's lower corner: inside")
	check(not main._a_inside(k, GameView.to_world(Vector2(drawn.get_center().x, drawn.end.y + 12.0)), fid), "under its drawing: outside")
	check(not main._a_inside(k, GameView.to_world(Vector2(drawn.end.x + 30.0, drawn.get_center().y)), fid), "beside its drawing: outside")
	await _stop(main)


## Code review 2, H1: a summoned colleague rising out of the floor is cut at its foot line, in whole
## pixels, from its first ticks (it was cut above the floor and gone for six ticks).
func test_a_summoned_colleague_rises_from_its_feet() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var t := _def(main, "de_klant")
	if not check(t >= 0, "the Customer is there"):
		await _stop(main)
		return
	var k := F.add_enemy(sim, sim.player_pos + Vector2(160, -80), t)
	sim.enemies.summoned[k] = 1
	for age in [3, 8, 12, 18]:
		sim.enemies.born_tick[k] = sim.tick - age
		await tree.process_frame
		var s: Sprite2D = main._enemy_sprites[k]
		var a: int = sim.tick - sim.enemies.born_tick[k]
		if a >= main.A_ARRIVE:
			continue
		check(s.modulate.a > 0.5, "age %d: something of it shows" % a)
		var bottom := s.position.y + s.offset.y + s.region_rect.size.y
		check(absf(bottom - s.position.y) < 0.01, "age %d: cut at its foot line (%.2f against %.2f)" % [a, bottom, s.position.y])
		var px := s.region_rect.size.y * GameView.A_K
		check(absf(px - roundf(px)) < 0.01, "age %d: in whole pixels (%.2f)" % [a, px])
	await _stop(main)


## Code review 2, M2: the stars of a daze stay for a stun the player causes; only a colleague's own
## recovery after its blow goes without them.
func test_daze_stars_only_hide_a_colleagues_own_recovery() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	var fx = main._fx
	var k := F.add_enemy(sim, sim.player_pos + Vector2(160, -80))
	sim.enemies.recover_tick[k] = sim.tick
	sim.enemies.stun[k] = 0.35
	check(fx._a_own_recover(k), "right after its own blow, a stun of its recovery: its own")
	sim.enemies.stun[k] = 2.0
	check(not fx._a_own_recover(k), "a stun longer than the recovery: the player's, the stars show")
	sim.enemies.recover_tick[k] = sim.tick - 600
	sim.enemies.stun[k] = 0.5
	check(not fx._a_own_recover(k), "long after its blow: the player's")
	await _stop(main)


## Code review 2, L7: the small things' outline flash is the material chosen in the game.
func test_a_small_thing_flashes_its_outline_in_the_game() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var t := _def(main, "de_zwam")
	if not check(t >= 0, "the Fungus is there"):
		await _stop(main)
		return
	var k := F.add_enemy(sim, sim.player_pos + Vector2(160, -80), t)
	await tree.process_frame
	var seen := false
	for i in 6:
		sim.enemies.hurt_tick[k] = sim.tick
		await tree.physics_frame
		var m = main._enemy_sprites[k].material
		check(m != main._a_white, "frame %d: never the white figure" % i)
		if m == main._a_rim:
			seen = true
	check(seen, "its outline flashes")
	await _stop(main)


## Code review 2, L7: on floor 4 (Marketing) a wall piece never hangs behind what stands in the
## back-wall row: furniture, the room's objects, the template's pieces.
func test_wall_pieces_keep_clear_of_what_stands_at_the_wall() -> void:
	var main = await _start({"god_mode": true, "floor": 4})
	var sim: CoreSim = main.sim
	main._started = true
	var rooms := 0
	var checked := 0
	for r in sim.floor.rooms:
		sim.enter_room(r.id, -1)
		await tree.process_frame
		await tree.process_frame
		var hang: Array = main._room_view.a_hangings()
		var stand: Array = []
		for pc in main._room_view.a_pieces():
			var tx: Texture2D = main.pack.texture(str(pc[0]))
			if tx != null and (pc[1] as Vector2).y + tx.get_height() <= main._room_view.WALL_FOOT + 12.0:
				stand.append(Vector2((pc[1] as Vector2).x, (pc[1] as Vector2).x + tx.get_width()))
		var more = main._room_view.a_more.call()
		for rr in (more if more != null else []):
			if (rr as Rect2).end.y <= main._room_view.WALL_FOOT + 12.0:
				stand.append(Vector2((rr as Rect2).position.x, (rr as Rect2).end.x))
		var rows: Array = main.pack.style_json("room/%s/hangings.json" % main._room_view.look).get(str(posmod(sim.room_index, 3)), [])
		for h in hang:
			# (a lit piece may have moved along the wall: its span moves with it, by its `at` against
			# the row's own; code review 3 L4)
			var dx := 0.0
			for row in rows:
				if row["span"] == h["span"] and int(row["at"][1]) == int(h["at"][1]):
					dx = float(int(h["at"][0]) - int(row["at"][0])) / GameView.A_K
			var hx0: float = float(h["span"][0]) / GameView.A_K + dx
			var hx1: float = float(h["span"][1]) / GameView.A_K + dx
			checked += 1
			for sp in stand:
				check(not (sp.y > hx0 and sp.x < hx1), "room %d: a wall piece %s clear of %s" % [rooms, str(h.get("at")), str(sp)])
		rooms += 1
		if rooms >= 6:
			break
	check(rooms > 0, "rooms looked at")
	check(checked > 0, "and wall pieces checked (%d)" % checked)
	await _stop(main)


## Code review 3 M1: a boss's shot thrown down the screen at the hero is over the figures from its
## first frame (phase 1d); one flying up the screen inside its thrower's drawing is under them.
func test_a_boss_shot_down_the_screen_is_over_the_figures() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var t := _def(main, "boss_purpose")
	if not check(t >= 0, "the Purpose boss is there"):
		await _stop(main)
		return
	for e in sim.enemies.count:
		sim.enemies.alive[e] = 0
	var k := F.add_enemy(sim, sim.player_pos + Vector2(0, -200), t)
	await tree.process_frame
	await tree.process_frame
	var at: Vector2 = sim.enemies.pos[k] + Vector2(0, -20)
	sim.eshots.clear()
	sim.eshots.add(at, Vector2(0, 150), 0, 1.0, t)
	sim.eshots.add(at + Vector2(30, 0), Vector2(0, -150), 0, 1.0, t)
	main._a_release()
	check(not main._a_wall_under.has(0), "thrown down at the hero: over the figures")
	check(main._a_wall_under.has(1), "flying up the screen inside the boss: under them")
	await _stop(main)


## Floor 6's gate round 2 ("bursts spawn as a clump over the thrower's body"): a slam's ring of six
## leaves its thrower's body as a ring, every shot dealt out along its own flight, not a knot at the
## hand; next to the hero the shot flying at him keeps less of its lead than the one flying away.
func test_a_ring_of_six_leaves_the_body_as_a_ring() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var t := _def(main, "de_consultant")
	if not check(t >= 0, "the Consultant is there"):
		await _stop(main)
		return
	for e in sim.enemies.count:
		sim.enemies.alive[e] = 0
	var k := F.add_enemy(sim, sim.player_pos + Vector2(0, -200), t)
	await tree.process_frame
	await tree.process_frame
	var at: Vector2 = sim.enemies.pos[k]
	sim.eshots.clear()
	for j in 6:
		sim.eshots.add(at + Vector2.DOWN.rotated(TAU * j / 6.0) * 9.0, Vector2.DOWN.rotated(TAU * j / 6.0) * 90.0, 0, 1.0, t)
	var out: Dictionary = main._a_release()
	var dealt := 0
	for j in 6:
		var s: Vector2 = out.get(j, Vector2.ZERO)
		if s.dot((sim.eshots.vel[j] as Vector2).normalized()) * GameView.A_K >= 6.0:
			dealt += 1
	check(dealt == 6, "every shot of the ring dealt out along its own flight (%d of 6)" % dealt)
	# (the hero right in front of him: the shot thrown down at him keeps less than the one going up)
	# (each shot fired a step out along its own line, as the Core fires a ring: its own key)
	sim.enemies.pos[k] = sim.player_pos + Vector2(0, -36)
	at = sim.enemies.pos[k]
	sim.eshots.clear()
	for j in 6:
		sim.eshots.add(at + Vector2.DOWN.rotated(TAU * j / 6.0) * 9.0, Vector2.DOWN.rotated(TAU * j / 6.0) * 90.0, 0, 1.0, t)
	out = main._a_release()
	var down: Vector2 = out.get(0, Vector2.ZERO)
	var up: Vector2 = out.get(3, Vector2.ZERO)
	check(up.length() * GameView.A_K >= 6.0 and down.length() < up.length(), "at the hero %.1f, away from him %.1f (alive %d)" % [down.length(), up.length(), sim.enemies.alive[k]])
	await _stop(main)


## Code review 4, M1: the Picket Line's shot thrown down at a hero in front is over the figures from
## its first frame; one flying sideways through the file, inside the group, is under them.
func test_the_picket_lines_shots_down_are_over_the_figures() -> void:
	var main = await _start({"god_mode": true})
	var sim: CoreSim = main.sim
	main._started = true
	main._hud.waiting = false
	var t := _def(main, "boss_picket")
	if not check(t >= 0, "the Picket Line is there"):
		await _stop(main)
		return
	for e in sim.enemies.count:
		sim.enemies.alive[e] = 0
	var k := F.add_enemy(sim, sim.player_pos + Vector2(0, -200), t)
	await tree.process_frame
	await tree.process_frame
	var at: Vector2 = sim.enemies.pos[k] + Vector2(0, -20)
	sim.eshots.clear()
	sim.eshots.add(at, Vector2(0, 130), 0, 1.0, t)
	sim.eshots.add(at + Vector2(10, 0), Vector2(130, 0), 0, 1.0, t)
	main._a_release()
	check(not main._a_wall_under.has(0), "thrown down at the hero: over the figures")
	check(main._a_wall_under.has(1), "flying sideways through the file: under them")
	await _stop(main)


## Code review 4, M2: in a closet or a hall the floor rings are cut at the Core's open box (its back
## wall too, a door there or not).
func test_floor_rings_are_cut_at_a_closets_box() -> void:
	var main = await _start({"god_mode": true, "floor": 4})
	var sim: CoreSim = main.sim
	main._started = true
	var seen := 0
	for r in sim.floor.rooms:
		if r.layout == null or r.layout.wall_blocks.is_empty():
			continue
		sim.enter_room(r.id, -1)
		await tree.process_frame
		var box := GameView.rect(Rect2(sim.room.open_rect))
		var cut: Rect2 = main._fx.a_floor_rect()
		check(cut.position.y >= box.position.y - 0.01 and cut.end.y <= box.end.y + 0.01, "room %d: cut within the open box's height (%s in %s)" % [r.id, str(cut), str(box)])
		check(cut.position.x >= box.position.x - 0.01 and cut.end.x <= box.end.x + 0.01, "room %d: and its width" % r.id)
		seen += 1
	check(seen > 0, "a closet or a hall on the floor (%d)" % seen)
	await _stop(main)


## Code review f5, M3: the style-only shot pictures (the Plumber's fitting) change nothing with the
## look off; with it on, the fitting is there and only the Plumber's diamond row changes.
func test_the_style_only_shots_leave_the_game_look_alone() -> void:
	var off := ThemePack.open("b_helpdesk")
	var on := ThemePack.open("b_helpdesk")
	on.style = "a"
	var m_off = load("res://game/main.gd").new()
	m_off.pack = off
	var m_on = load("res://game/main.gd").new()
	m_on.pack = on
	eq(m_off._enemy_shot_specs(), off.meta.get("enemyShots", {}), "look off: the theme's shot pictures, unchanged")
	eq(m_off._enemy_shot_looks(), off.meta.get("enemyShotLooks", {}), "look off: who throws what, unchanged")
	var specs: Dictionary = m_on._enemy_shot_specs()
	check(specs.has("fitting"), "look on: the fitting is there")
	for k in off.meta.get("enemyShots", {}):
		eq(specs.get(k), off.meta["enemyShots"][k], "look on: the theme's %s unchanged" % k)
	var looks: Dictionary = m_on._enemy_shot_looks()
	var theirs: Dictionary = off.meta.get("enemyShotLooks", {})
	eq(str((looks.get("de_loodgieter", {}) as Dictionary).get("diamond", "")), "fitting", "look on: the Plumber throws the fitting")
	# (phase 4: the Greats throw style A's own shapes too; every shape the style does not name stays the game's)
	var mine: Dictionary = on.style_json("shots.json").get("looks", {})
	eq(str((looks.get("great_deadline", {}) as Dictionary).get("diamond", "")), "hourglass", "look on: the Deadline throws hourglasses")
	for id in theirs:
		if id == "de_loodgieter":
			continue
		if mine.has(id):
			var want: Dictionary = (theirs[id] as Dictionary).duplicate()
			want.merge(mine[id], true)
			eq(looks.get(id), want, "look on: %s throws what it did, but what the look names" % id)
			continue
		eq(looks.get(id), theirs[id], "look on: %s throws what it did" % id)
	m_off.free()
	m_on.free()


## Phase 3, floor 5: a bounce's hop is a parabola of whole pixels, on the floor at each leg's ends,
## its height at the middle.
func test_a_bounce_hops_in_whole_pixels() -> void:
	eq(StyleFigures.bounce_lift(0, 24, 6), 0, "on the floor as a leg starts")
	eq(StyleFigures.bounce_lift(12, 24, 6), 6, "its height at the middle of the leg")
	eq(StyleFigures.bounce_lift(24, 24, 6), 0, "on the floor again as the next leg starts")
	var prev := -1
	for t in 13:
		var h := StyleFigures.bounce_lift(t, 24, 6)
		check(h >= prev, "rising through the first half (%d at %d)" % [h, t])
		prev = h
	eq(StyleFigures.bounce_lift(5, 0, 6), 0, "no leg: no lift")


## Floor 5's gate round 2: "the shockwave rings show a seam notch at three o'clock". A whole ring
## (stage 0) has a pixel at every angle of its circle, the start of its first piece included.
func test_a_whole_ring_has_no_gap() -> void:
	for rp in [10, 24, 45, 73, 120]:
		for thick in [2, 3, 4]:
			var img: Image = StyleFx._bake_ring(rp, thick, 0, 1.0, StyleFx.DANGER)
			var cx := img.get_width() / 2
			var cy := img.get_height() / 2
			var gaps := 0
			for k in 360:
				var a := deg_to_rad(float(k))
				var hit := false
				for j in thick:
					var q := Vector2i(cx + roundi(cos(a) * (rp - j)), cy + roundi(sin(a) * (rp - j)))
					# (a pixel's own neighbours count: the circle is plotted, not sampled at whole degrees)
					for dq in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
						if img.get_pixelv(q + dq).a > 0.0:
							hit = true
				if not hit:
					gaps += 1
			eq(gaps, 0, "a whole ring of radius %d, %d pixels thick, has no gap" % [rp, thick])



## Code review f7-2 L4: one dealt fan of `n` shots `spread` degrees wide at `speed` (world units a
## second), aimed `jit` degrees off the hero at `hero` (world, from the thrower's middle), thrown
## from `hand` (layout units from the middle), as the Core fires it (one body radius, 18, out).
func _fan(n: int, spread: float, speed: float, hero: Vector2, jit: float) -> Array:
	var at := PackedVector2Array()
	var vel := PackedVector2Array()
	var reach := PackedFloat32Array()
	var base := hero.angle() + deg_to_rad(jit)
	for k in n:
		var d := Vector2.RIGHT.rotated(base + (k / float(n - 1) - 0.5) * deg_to_rad(spread))
		at.append(d * 18.0)
		vel.append(d * speed)
		reach.append(4.0 + CoreSim.PLAYER_RADIUS)
	return [at, vel, reach]


## Code review f7-2 H1, M1 and L4: the CFO's budget cut (nine cards over 80 degrees) from her real
## hands (the row she shows for the throw, figures.json `hand`), the hero standing 40-100 units off on
## the aim line and off it: no picture of a card that misses him comes nearer him than both its card
## ever does and HERO_CLEAR; a card whose line passes within its hit reach is never spread; no spread
## points towards him; and with the hero far off every card keeps its whole lead.
func test_a_dealt_fan_never_reaches_the_hero_before_its_shot() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var figs := StyleFigures.open(pack)
	var n := 9
	var gap := 80.0 / (n - 1)
	var levels := StyleShots.fan_levels(n, gap)
	var bad := 0
	var spread_hit := 0
	var towards := 0
	var worst := INF
	for dist in range(40, 101, 10):
		for deg in range(0, 360, 15):
			var aim := Vector2.RIGHT.rotated(deg_to_rad(float(deg)))
			var row := StyleFigures.view(aim)
			# (the main.gd hand: buffer pixels from the foot point, the foot FEET = 18 layout units under the middle)
			var hand := figs.hand("boss-cfo", "budget_cut", row, row == "s" and aim.x < 0.0) / GameView.A_K + Vector2(0, 18)
			var hero := aim * dist / GameView.SCALE
			for jit in [-4.0, 0.0, 4.0]:
				var f := _fan(n, 80.0, 128.0, hero, jit)
				var dealt := StyleShots.deal_fan(f[0], f[1], f[2], hero, Vector2.ZERO, hand, gap, levels)
				for j in n:
					var at: Vector2 = (f[0] as PackedVector2Array)[j]
					var v: Vector2 = (f[1] as PackedVector2Array)[j]
					var c0: Vector2 = (dealt[0] as PackedVector2Array)[j]
					var lead: float = (dealt[1] as PackedFloat32Array)[j]
					var side: Vector2 = (dealt[2] as PackedVector2Array)[j]
					var d := v.normalized()
					if side.dot(hero - at) > 0.0001:
						towards += 1
					if absf((hero - at).dot(Vector2(-d.y, d.x))) * GameView.SCALE * GameView.A_K < 8.0 * GameView.SCALE * GameView.A_K + 2.0 and side.length() > 0.0:
						spread_hit += 1
					var hit := false
					var near_pic := INF
					var near_true := INF
					var t := 0.0
					while t <= StyleShots.YOUNG:
						var tru := at + v * t
						if tru.distance_to(hero) <= 8.0:
							hit = true
							break
						var pic := tru + StyleShots.release_shift(c0, d, lead, t, v.length() * GameView.SCALE, side) / GameView.SCALE
						near_pic = minf(near_pic, pic.distance_to(hero) * GameView.SCALE)
						near_true = minf(near_true, tru.distance_to(hero) * GameView.SCALE)
						t += 1.0 / 60.0
					if not hit:
						var ex := near_pic - minf(near_true, StyleShots.HERO_CLEAR)
						worst = minf(worst, ex)
						if ex < -0.01:
							bad += 1
	eq(bad, 0, "no missing card's picture comes nearer the hero than its card and HERO_CLEAR (worst %.2f)" % worst)
	eq(spread_hit, 0, "a card that hits the hero is drawn on its line")
	eq(towards, 0, "no card is spread towards the hero")
	# (the hero far off: every shot of a fan of two to eleven keeps its whole lead, none spread)
	for m in range(2, 12):
		var g := 60.0 / (m - 1)
		var lv := StyleShots.fan_levels(m, g)
		var hero := Vector2(0, 800)
		var f := _fan(m, 60.0, 128.0, hero, 0.0)
		var dealt := StyleShots.deal_fan(f[0], f[1], f[2], hero, Vector2.ZERO, Vector2(-20, 6), g, lv)
		for j in m:
			eq((dealt[1] as PackedFloat32Array)[j], StyleShots.fan_lead(m, g, lv[j]), "fan of %d, far hero: shot %d keeps its lead" % [m, j])
			eq((dealt[2] as PackedVector2Array)[j], Vector2.ZERO, "fan of %d, far hero: shot %d not spread" % [m, j])


## Code review f7-2 M5: the budget cut with the hero 30-45 units off on the aim line, her front hand:
## the cards that do not hit him are dealt apart, at least 9 buffer pixels between any two while they
## are held (one cap for all piled three of a side 2.8 px apart).
func test_a_close_fan_is_dealt_apart() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var figs := StyleFigures.open(pack)
	var n := 9
	var gap := 10.0
	var levels := StyleShots.fan_levels(n, gap)
	var hand := figs.hand("boss-cfo", "budget_cut", "d", false) / GameView.A_K + Vector2(0, 18)
	for dist in [30, 35, 40, 45]:
		var hero := Vector2(0, dist) / GameView.SCALE
		var f := _fan(n, 80.0, 128.0, hero, 0.0)
		var dealt := StyleShots.deal_fan(f[0], f[1], f[2], hero, Vector2.ZERO, hand, gap, levels)
		var closest := INF
		for t in [0.0, 0.05, 0.1, StyleShots.FAN_HOLD]:
			var pics := []
			var hits := []
			for j in n:
				var at: Vector2 = (f[0] as PackedVector2Array)[j]
				var v: Vector2 = (f[1] as PackedVector2Array)[j]
				var d := v.normalized()
				var o := StyleShots.release_shift((dealt[0] as PackedVector2Array)[j], d, (dealt[1] as PackedFloat32Array)[j], t, v.length() * GameView.SCALE, (dealt[2] as PackedVector2Array)[j])
				pics.append((at * GameView.SCALE + v * t * GameView.SCALE + o) * GameView.A_K)
				hits.append(absf((hero - at).dot(Vector2(-d.y, d.x))) * GameView.SCALE * GameView.A_K < 8.0 * GameView.SCALE * GameView.A_K + 2.0)
			for j in n:
				for i in j:
					if not (hits[j] and hits[i]):
						closest = minf(closest, (pics[j] as Vector2).distance_to(pics[i]))
		check(closest >= 9.0, "hero %d units off: the cards %.1f px apart at least (9)" % [dist, closest])


## Code review f7-2 M4: the CTO's mount goes by the windup's fill (figures.json cto_bounce
## `wind_fill`): his own windup is the five drawings it always was, and a windup of any length, a
## feint's 0.48 s or a slow tell's, starts on the crouch, ends landed on the deck and never goes back
## to the drone coming in once he is on it.
func test_the_ctos_mount_goes_by_the_windups_fill() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var figs := StyleFigures.open(pack)
	var own := []
	for c in figs.frames("boss-cto", "s", "wind"):
		own.append(int(c))
	eq(str(own), str([16, 10, 17, 23, 24]), "his own windup: five drawings")
	check(figs.move_fill("boss-cto", "cto_bounce"), "the mount goes by the fill")
	check(not figs.move_fill("boss-cto", "hire_devs") and not figs.move_fill("boss-cfo", "cfo_slam"), "other moves go by ticks")
	var cols: Array = figs.move_meta("boss-cto", "cto_bounce")["wind"]
	var wn := figs.move_count("boss-cto", "cto_bounce", "wind")
	for ticks in [29, 48, 72]:
		var seq := []
		for tk in ticks:
			var fill := float(tk + 1) / float(ticks)
			seq.append(int(cols[clampi(floori(fill * wn), 0, wn - 1)]))
		eq(seq[0], 0, "%d ticks: starts on the crouch" % ticks)
		eq(seq[ticks - 1], 5, "%d ticks: ends on the deck" % ticks)
		var on := seq.find(4)
		check(on > 0 and not seq.slice(on).has(1) and not seq.slice(on).has(2), "%d ticks: once up, never back to the drone coming in" % ticks)
	# (code review f7-2 M3: the ride's measured top, over his height; the Printer's bounce has none)
	check(figs.move_top("boss-cto", "cto_bounce", "s", "strike", 1) >= 79, "the ride stands on the deck, its top measured")
	eq(figs.move_top("boss-printer", "printer_bounce", "s", "strike", 0), 0, "the Printer's bounce: no deck")
