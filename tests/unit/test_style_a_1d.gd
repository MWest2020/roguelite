extends TestCase
## Style A, phase 1d (docs/reference/style-a.md; the gate-3 reviews of floor 1): concrete fixes
## that a test can hold. The pause menu draws the HUD again at once (the floor's banner stood out
## above it), the held stick is one picture, an enemy's shot leaves the hand and a fan leaves it
## apart, the hitbox mark is over the enemy's shots, the bosses stand a third taller than a
## colleague, and nothing of the HUD lies over the fight.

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


## The gate: "the floor banner peeks out above the pause menu". The HUD keeps what it drew last
## until it draws again; a pause opened after the HUD's draw of a frame (the window losing focus,
## a screenshot) showed the banner of the frame before. Opening the pause draws the HUD again
## before anything else of the next frame happens, and that draw has no banner.
func test_the_pause_menu_draws_the_hud_again_without_the_banner() -> void:
	var main = await _start({})
	var hud = main._hud
	for i in 120:
		await tree.process_frame
		if not str(hud.ticker_drawn).is_empty():
			break
	if not check(not str(hud.ticker_drawn).is_empty(), "the floor's banner is up at the start (%s)" % hud.ticker_drawn):
		await _stop(main)
		return
	# Everything that would draw the HUD anyway on the next frames stands still (the HUD's own
	# clock and the game's): as in the frame of a screenshot, only the pause itself can draw it.
	hud.set_process(false)
	main.set_process(false)
	main.set_physics_process(false)
	var drawn := [0]
	var note := func() -> void: drawn[0] += 1
	hud.draw.connect(note)
	main.set_pause_open(true)
	for i in 3:
		await tree.process_frame
	hud.draw.disconnect(note)
	check(drawn[0] >= 1, "opening the pause draws the HUD again (%d draws)" % drawn[0])
	eq(hud.ticker_drawn, "", "and with the pause open no banner is drawn")
	hud.set_process(true)
	main.set_process(true)
	main.set_physics_process(true)
	await _stop(main)


## The gate: "the hitbox mark is drawn under enemy shots". It is drawn after (over) every layer of
## enemy shots, the game's and style A's own, and under the HUD.
func test_the_hitbox_mark_is_over_the_enemy_shots() -> void:
	var main = await _start({})
	var ring: Node = main.get_node_or_null("HitboxRing")
	if check(ring != null, "style A has the mark"):
		check(ring.get_index() > main._ashots.enemy_root.get_index(), "over style A's enemy shots")
		for layer in main._eshot_layers:
			check(ring.get_index() > layer.get_index(), "over the game's enemy shot layer %d" % layer.get_index())
		check(ring.get_index() < main._hud.get_index(), "under the HUD")
		eq(ring.z_index, main._ashots.enemy_root.z_index, "on the same z as the shots, so the order decides")
	await _stop(main)


## The gate: "the held aim stick is drawn pixel by pixel". It is one picture now: the same checker
## of the same two rings as the one-pixel rectangles drew, baked once.
func test_the_held_stick_is_one_picture() -> void:
	var ink := Color("#14121C")
	var col := Color("#F4F1E8")
	var r := 37
	var tex: ImageTexture = load("res://game/touch_controls.gd").held_ring(r, ink, col)
	var again: ImageTexture = load("res://game/touch_controls.gd").held_ring(r, ink, col)
	check(tex == again, "baked once")
	var img := tex.get_image()
	var want := Image.create_empty(2 * (r + 1) + 1, 2 * (r + 1) + 1, false, Image.FORMAT_RGBA8)
	for layer in [[r + 1, 4, ink], [r, 2, col]]:
		var runs := PixelDraw.ring_runs(int(layer[0]), int(layer[1]), 0)
		for k in range(0, runs.size(), 3):
			var y := runs[k]
			var x := runs[k + 1] + posmod(runs[k + 1] + y, 2)
			while x <= runs[k + 2]:
				want.set_pixel(x + r + 1, y + r + 1, layer[2])
				x += 2
	eq(img.get_size(), want.get_size(), "its size")
	var same := true
	for y in want.get_height():
		for x in want.get_width():
			if img.get_pixel(x, y) != want.get_pixel(x, y):
				same = false
	check(same, "the same pixels as the rectangles drew")


## The gate: "enemy shots appear at the feet, a fan of five reads as one chevron for 2-3 frames".
## A shot is drawn leaving the hand of the strike, and the shots of every fan of floor 1 are apart
## (centres FAN_CLEAR buffer pixels, a keycap's 8 for the seven-key spam) on each of the first
## three frames at 20 frames a second; the picture is never behind the true shot and never moves
## back along its line.
func test_a_fan_leaves_the_hand_apart() -> void:
	var fans := {"memo_fan": [5, 60.0, 120.0], "form_burst": [3, 28.0, 125.0], "keyboard_spam": [7, 50.0, 135.0],
		"parcel_throw": [3, 26.0, 127.0], "klant_rant": [3, 18.0, 150.0]}
	# (the volley moved from the body's middle, the origin, to the hand; the Core fires a fan 9
	# layout units out from the middle)
	var hand := Vector2(29, -42) / GameView.A_K
	for id in fans:
		var n: int = fans[id][0]
		var gap: float = fans[id][1] / (n - 1)
		var speed: float = fans[id][2] * GameView.SCALE
		var levels := StyleShots.fan_levels(n, gap)
		eq(levels.size(), n, "%s: a level for every shot" % id)
		var need := 8.0 if n > 5 else StyleShots.FAN_CLEAR - 1.0
		for f in range(0, 4):
			var age := f / 20.0 + 1.0 / 60.0
			var pts := []
			for j in n:
				var dir := Vector2.RIGHT.rotated(deg_to_rad((j - (n - 1) / 2.0) * gap))
				var fired := dir * 9.0
				var true_at := fired + dir * speed * age
				var lead := StyleShots.FAN_R0 + levels[j] * StyleShots.FAN_STEP
				var drawn: Vector2 = true_at + StyleShots.release_shift(hand, dir, lead, age, speed)
				pts.append(drawn * GameView.A_K)
			var near := INF
			for a in n:
				for b in range(a + 1, n):
					near = minf(near, (pts[a] as Vector2).distance_to(pts[b]))
			check(near >= need, "%s, frame %d: the shots %.1f pixels apart (at least %.0f)" % [id, f, near, need])
	# At the throw it is at the hand (plus its step out); later on its own line, never behind it.
	var dir := Vector2.RIGHT
	var at0: Vector2 = Vector2(9, 0) + StyleShots.release_shift(hand, dir, StyleShots.FAN_R0, 0.0, 60.0)
	check(at0.distance_to(hand + Vector2(9, 0) + dir * StyleShots.FAN_R0 / GameView.A_K) < 0.01, "a shot starts at the hand (as far out as the Core fires it from the middle)")
	var last := -INF
	for f in 80:
		var age := f / 60.0
		var s := StyleShots.release_shift(Vector2.ZERO, dir, StyleShots.FAN_R0 + 2.0 * StyleShots.FAN_STEP, age, 60.0)
		check(s.x >= -0.0001, "never behind the true shot (%.2f s)" % age)
		var drawn := 60.0 * age + s.x
		check(drawn >= last - 0.0001, "never back along its line (%.2f s)" % age)
		last = drawn
	eq(StyleShots.release_shift(Vector2(3, 4), dir, 30.0, StyleShots.YOUNG, 40.0), Vector2.ZERO, "after YOUNG the true place")
	# With the real hands of floor 1's throws (the review: a hand ahead of the body along the throw
	# faded faster than the shot flies, and the picture slid back towards the body). The offset is
	# the hand from the body's middle (FEET under it: the feet), layout units.
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var figs := StyleFigures.open(pack)
	var throws := {"boss-manager": ["", 120.0], "de-klant": ["", 150.0], "de-postbode": ["", 127.0], "boss-hr": ["form_burst", 125.0], "boss-kater": ["keyboard_spam", 135.0]}
	for t in throws:
		var hv: Vector2 = figs.hand(t, throws[t][0], "s", false) / GameView.A_K + Vector2(0, 18.0)
		var sp: float = throws[t][1] * GameView.SCALE
		for deg in [-30.0, 0.0, 30.0]:
			var d := Vector2.RIGHT.rotated(deg_to_rad(deg))
			var back := -INF
			for f in 90:
				var age := f / 60.0
				var at := d * (9.0 + sp * age) + StyleShots.release_shift(hv, d, StyleShots.FAN_R0 + 2.0 * StyleShots.FAN_STEP, age, sp)
				var along := at.dot(d)
				# (and it never stands still: at least 0.4 of the shot's speed, after the first frame)
				if f > 0:
					check(along - back >= 0.4 * sp / 60.0 - 0.05, "%s at %d degrees, %.2f s: it moves on (%.2f after %.2f)" % [t, int(deg), age, along, back])
				back = along
	# Flying at a hero close by, a dealt shot keeps only as much of its step as fits (ahead_fit): its
	# picture never reaches the hero before the shot does, and never goes back. Hero 30 to 200
	# layout units from the thrower, the slowest and the fastest fan of floor 1.
	for v in [60.0, 75.0]:
		for hero_at in [30.0, 45.0, 60.0, 90.0, 120.0, 200.0]:
			var ahead := (StyleShots.FAN_R0 + 2.0 * StyleShots.FAN_STEP) / GameView.A_K
			var f := StyleShots.ahead_fit(hero_at, v, ahead)
			var prev := -INF
			for fr in 90:
				var age := fr / 60.0
				var x: float = StyleShots.FIRE_R + v * age
				var drawn: float = x + StyleShots.release_shift(Vector2.ZERO, dir, ahead * f * GameView.A_K, age, v).x
				if fr > 0:
					check(drawn - prev >= 0.4 * v / 60.0 - 0.05, "v %d, hero %d away, %.2f s: never back, never still" % [int(v), int(hero_at), age])
				if drawn > x + 0.01:
					check(drawn <= hero_at - StyleShots.HERO_CLEAR + 0.05, "v %d, hero %d away, %.2f s: the picture stays short of the hero while it is ahead (%.1f)" % [int(v), int(hero_at), age, drawn])
				prev = drawn
	check(StyleShots.ahead_fit(200.0, 60.0, 22.5) == 1.0, "far off: the whole step")
	check(StyleShots.ahead_fit(20.0, 60.0, 22.5) == 0.0, "right by the hero: none")


## The gate: "the bosses have no presence: the size of a colleague". A boss stands a third and more
## taller than a colleague (1.3 to 1.4), on the style lock's boss sizes; the Core's bodies and
## hurtboxes do not change (the sim plays the same, test_style_a).
func test_a_boss_stands_a_third_taller() -> void:
	var pack := ThemePack.open("b_helpdesk")
	pack.style = "a"
	var figs: Dictionary = pack.style_json("figures.json").get("figures", {})
	var foe := 0.0
	var n := 0
	for id in figs:
		if str(figs[id].get("class", "")) == "colleague":
			foe += float(figs[id]["height"])
			n += 1
	foe /= maxf(n, 1)
	for id in ["boss-manager", "boss-hr", "boss-kater"]:
		var h := float(figs[id]["height"])
		var k := h / foe
		check(k >= 1.3 and k <= 1.45, "%s: %d pixels, %.2f times a colleague" % [id, int(h), k])
		# the hand of its strike is on the sheet
		var f := StyleFigures.open(pack)
		var attack: String = {"boss-manager": "", "boss-hr": "form_burst", "boss-kater": "keyboard_spam"}[id]
		var p: Vector2 = f.hand(id, attack, "s", false)
		var chest := Vector2(0, -0.55 * h)
		check(p.distance_to(chest) > 4.0, "%s: its throw has a hand of its own, not the chest (%s)" % [id, str(p)])
		check(p.y < -20.0 and p.y > -h, "%s: its hand is in the body's height (%s)" % [id, str(p)])


## The gate: "a tall text panel covers the hero". The column a panel takes beside him lies clear
## of his body, on the side with more room.
func test_a_tall_panel_stands_beside_the_hero() -> void:
	for x in [40.0, 200.0, 260.0, 420.0]:
		var hero := Rect2(x, 120, 21, 39)
		var col: Rect2 = load("res://game/hud.gd").panel_column(hero, 18.0)
		check(not col.intersects(hero), "hero at x %d: the column %s is clear of him" % [int(x), str(col)])
		check(col.size.x >= 60.0, "and wide enough to read")


## The gate: "the dialogue plate covers 1/6 of the floor while enemies are active". In a fight the
## corner plate takes a bottom corner clear of every colleague, enemy shot and zone; with both
## corners taken it is not drawn and its clock stands still, and it comes back once a corner has
## been clear for a few frames.
func test_the_corner_plate_never_covers_the_fight() -> void:
	var main = await _start({"god_mode": true})
	var hud = main._hud
	var sim: CoreSim = main.sim
	# (past the run's first screen: the room runs)
	main._started = true
	hud.waiting = false
	if sim.enemies.alive_count() == 0:
		F.add_enemy(sim, sim.player_pos + Vector2(200, 0))
	hud.say("A TITLE", "A line that is said over the intercom while the room fights on.")
	await tree.process_frame
	await tree.process_frame
	# Shots that stand still along the whole bottom of the room, under both corners.
	var spots: Array[Vector2] = []
	for x in range(8, 476, 10):
		for y in [236.0, 248.0, 260.0]:
			spots.append(GameView.to_world(Vector2(x, y) + GameView.cam))
	for p in spots:
		sim.eshots.add(p, Vector2.ZERO, 0)
	var said: float = hud._say_time
	for i in 12:
		await tree.physics_frame
		check(hud.corner_drawn == Rect2() or hud._a_fight_clear(hud.corner_drawn, 0.0), "frame %d: never over the fight (%s)" % [i, str(hud.corner_drawn)])
	eq(hud.corner_drawn, Rect2(), "both corners taken: not drawn")
	check(hud._say_time >= said - 0.001, "and its clock stands still (%.2f of %.2f)" % [hud._say_time, said])
	sim.eshots.clear()
	for i in 30:
		await tree.physics_frame
	check(hud.corner_drawn != Rect2(), "a corner clear again: it is back")
	await _stop(main)
