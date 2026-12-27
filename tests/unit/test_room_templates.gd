extends TestCase
## Room templates (theme rooms.json, RoomLayout): furniture in the middle of the room must never
## trap anyone. For every template, plain and mirrored: obstacles inside the band y 120-460 (clear
## of the desks along the walls), the player start and the four door approaches free, every free
## navigation cell reachable from the player start. Then 200 generated rooms (templates plus wall
## desks, as the game builds them): every enemy spawn and every door approach reachable. Also the
## Core side of the rule: shots pass a blocksShots=false obstacle and stop at a blocking one,
## enemies walk around a desk to the player, and the sim's grid fast path agrees with wall_normal.

const BAND_TOP := 120
const BAND_BOTTOM := 460


func _templates() -> Array:
	# (lore phase 4, round 4: the band-only templates keep the same rules)
	var pack := ThemePack.open("b_helpdesk")
	return pack.room_templates + pack.band_templates


func _room_from(t: Dictionary, mirror: bool) -> RoomLayout:
	var room := RoomLayout.new()
	room.doors = RoomLayout.generate(RandomNumberGenerator.new(), 0, 0, []).doors
	for o in t.get("obstacles", []):
		room._add_obstacle(RoomLayout.template_rect(o, mirror), bool(o.get("blocksShots", true)))
	room._build_grids()
	return room


func test_theme_has_templates() -> void:
	check(_templates().size() >= 3, "Theme B has at least three room templates")


func test_templates_keep_start_and_doors_clear() -> void:
	for t in _templates():
		for mirror in [false, true]:
			var name := "%s%s" % [t.get("id", "?"), " (mirrored)" if mirror else ""]
			var room := _room_from(t, mirror)
			for o in room.obstacles:
				check(o.position.y >= BAND_TOP and o.end.y <= BAND_BOTTOM, "%s: obstacle %s inside y %d-%d" % [name, o, BAND_TOP, BAND_BOTTOM])
				check(Rect2(RoomLayout.INNER).encloses(Rect2(o)), "%s: obstacle %s inside the room" % [name, o])
				check(not Rect2(o).grow(60).has_point(Vector2(RoomLayout.PLAYER_START)), "%s: %s keeps 60 units from the player start" % [name, o])
			for d in 4:
				var a := room.door_approach(d)
				check(not room._nav_blocked(room._nav_cell(a)), "%s: door %d approach free" % [name, d])
				check(room.line_clear(a, Vector2(room.doors[d].get_center()), CoreSim.PLAYER_BODY), "%s: door %d walk-out clear" % [name, d])
			var field := room.flow_field(Vector2(RoomLayout.PLAYER_START))
			var unreachable := 0
			for c in field.size():
				if not room._nav_blocked(c) and field[c] < 0:
					unreachable += 1
			eq(unreachable, 0, "%s: free cells not reachable from the player start" % name)
			for p in t.get("props", []):
				if not check(p.has("sprite") and p.get("foot", []).size() == 2, "%s: prop has a sprite and a foot" % name):
					continue
				# A solid prop stands on its own obstacle (the view's occluder needs it): the foot
				# inside the obstacle's x range, within 8 units of its bottom edge.
				if bool(p.get("solid", true)):
					var foot := Vector2(float(p["foot"][0]), float(p["foot"][1]))
					if mirror:
						foot.x = RoomLayout.SCREEN.size.x - foot.x
					var on := false
					for o in room.obstacles:
						if foot.x >= o.position.x and foot.x <= o.end.x and absf(foot.y - o.end.y) <= 8.0:
							on = true
					check(on, "%s: solid prop %s stands on an obstacle" % [name, p["sprite"]])


func test_generated_rooms_are_connected() -> void:
	var templates := _templates()
	var used := {}
	for k in 200:
		var rng := RandomNumberGenerator.new()
		rng.seed = RngStreams.stream_seed("ROOM%04d" % k, "layout")
		var room := RoomLayout.generate(rng, k, 4, [6, 8], templates)
		used[room.template] = true
		var field := room.flow_field(Vector2(RoomLayout.PLAYER_START))
		for d in 4:
			if not check(field[room._nav_cell(room.door_approach(d))] >= 0, "room %d: door %d reachable" % [k, d]):
				return
		for wave in room.waves:
			for e in wave:
				if not check(field[room._nav_cell(Vector2(e[1]))] >= 0, "room %d: spawn %s reachable" % [k, e[1]]):
					return
	eq(used.size(), templates.size(), "every template is used in 200 rooms")


func test_shots_pass_plants_and_stop_at_desks() -> void:
	var room := _room_from({"obstacles": [{"rect": [200, 200, 60, 24], "blocksShots": true},
		{"rect": [600, 200, 22, 16], "blocksShots": false}]}, false)
	check(room.wall_normal(Vector2(230, 210)) != Vector2.ZERO, "a desk stops shots")
	eq(room.wall_normal(Vector2(610, 208)), Vector2.ZERO, "a plant lets shots pass")
	check(room.near_solid(Vector2(230, 210)), "the shot grid marks the desk")
	check(not room.near_solid(Vector2(610, 208)), "the shot grid ignores the plant")
	# Both still block walking.
	check(room.resolve_circle(Vector2(611, 208), 6.0, false).distance_to(Vector2(611, 208)) > 1.0, "a plant blocks walking")
	# The fast path never says "free" where wall_normal finds a wall: this room, every template
	# (plain and mirrored) and some generated rooms, on a 2-unit lattice with sub-unit offsets.
	var rooms: Array[RoomLayout] = [room]
	for t in _templates():
		rooms.append(_room_from(t, false))
		rooms.append(_room_from(t, true))
	for k in 6:
		var rng := RandomNumberGenerator.new()
		rng.seed = RngStreams.stream_seed("GRID%04d" % k, "layout")
		rooms.append(RoomLayout.generate(rng, k, 4, [1], _templates()))
	for r in rooms:
		for y in range(0, 540, 2):
			for x in range(0, 960, 2):
				for off in [0.0, 0.5, 0.99]:
					var p := Vector2(x + off, y + off)
					if r.wall_normal(p) != Vector2.ZERO and not r.near_solid(p):
						fail("grid says free at %s but wall_normal finds a wall (template %d)" % [p, r.template])
						return


func test_enemy_walks_around_a_desk() -> void:
	# The largest Theme B body (radius 16), so the navigation clearance is really exercised.
	var big := Fixtures.WALKER.duplicate()
	big["radius"] = 16.0
	var sim := Fixtures.sim([])
	sim.enemy_defs.append(big)
	sim.room = _room_from({"obstacles": [{"rect": [380, 150, 200, 24], "blocksShots": true}]}, false)
	sim.player_pos = Vector2(480, 120)
	var e := Fixtures.add_enemy(sim, Vector2(480, 240), sim.enemy_defs.size() - 1)
	var reached := false
	for t in 600:
		sim.step(Vector2.ZERO, -1)
		if sim.enemies.alive[e] != 0 and sim.enemies.pos[e].distance_to(sim.player_pos) < 30.0:
			reached = true
			break
	check(reached, "an enemy below a wide desk reaches the player above it (at %s)" % sim.enemies.pos[e])


## v0.12 (Mark, 15 Dec 2026: "A computer you can blow up shouldn't be a small, almost
## indistinguishable thing"): every breakable computer kind is large (at least 36 game pixels
## wide, a 72-unit footprint) and has its two damaged looks for the hit reaction.
func test_breakable_computers_are_large_with_damage_stages() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var props: Dictionary = pack.meta.get("props", {})
	check(RoomLayout.SCREEN_SIZE.x >= 72, "a computer's footprint is at least 72 units wide")
	var kinds: Array = pack.floor_config({}).get("computer_sprites", [])
	check(not kinds.is_empty(), "the theme names its computer kinds")
	for k in kinds + ["sus_hidden"]:
		var tex := pack.texture(str(props.get(k, "")))
		if not check(tex != null, "computer %s has a sprite" % k):
			continue
		check(tex.get_width() >= 36, "computer %s is large (%d px wide)" % [k, tex.get_width()])
		for stage in ["_hit1", "_hit2"]:
			check(props.has(k + stage) and pack.texture(str(props[k + stage])) != null, "computer %s has its %s look" % [k, stage])
