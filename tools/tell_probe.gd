extends SceneTree
## v0.11 debug probe: counts the colleagues' tells per room on a floor with a bot that walks but never shoots.
func _initialize() -> void:
	var s: CoreSim = preload("res://tests/unit/test_floor.gd").floor_sim("TACTIC02")
	s.start_floor(1)
	for r in s.floor.rooms:
		if r.kind == "normal":
			s.enter_room(r.id, 0)
			break
	var bot := SimBot.new()
	var tells := {}
	for t in 1200:
		bot.decide(s)
		s.step(bot.move, -1)
		for ev in s.ev_tells:
			var k := "%s/%s" % [s.enemy_defs[ev[0]]["id"], ev[2]]
			tells[k] = tells.get(k, 0) + 1
		if t % 120 == 0:
			var st := []
			for e in s.enemies.count:
				st.append("%s:%d:%.0f" % [s.enemy_defs[s.enemies.type[e]]["id"], s.enemies.mv_state[e], (s.enemies.pos[e] as Vector2).distance_to(s.player_pos)])
			print(t, " room ", s.room_id, " ", st)
	print(tells)
	quit()
