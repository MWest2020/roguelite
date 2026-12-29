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
	var at: Vector2 = sim.player_pos + Vector2(0, -170)
	var a := F.add_enemy(sim, at)
	var b := F.add_enemy(sim, at + Vector2(12, 0))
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
	check(seen >= 1, "the bubbles were drawn (%d at most)" % seen)
	await _stop(main)


## Phase 3: figures.json `strike_cycle` (the Picket Line's march: four drawings in turn while the
## blow lasts): true is four ticks a drawing, a number that many, anything else off.
func test_strike_cycle_ticks() -> void:
	eq(StyleFigures.cycle_ticks(true), 4, "true: four ticks a drawing")
	eq(StyleFigures.cycle_ticks(false), 0, "false: off")
	eq(StyleFigures.cycle_ticks(6), 6, "a number: that many")
	eq(StyleFigures.cycle_ticks(5.0), 5, "a JSON number: that many")
	eq(StyleFigures.cycle_ticks(null), 0, "none: off")
