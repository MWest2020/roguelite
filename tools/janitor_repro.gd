extends SceneTree
## Repro for Mark's v0.6 bug: the concierge asks for "free X colleagues" on a floor that has fewer
## left. The bot plays floor 1 for real; whenever it stands in the concierge's room after the room
## is clear, it talks to him. Prints the cases where the quest is bigger than what is left.

func _initialize() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var defs: Array = pack.enemy_defs()
	var bad := 0
	var asked := 0
	for k in 200:
		var code := RngStreams.code_from_entropy(7700 + k)
		var s := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": defs,
			"wave_sizes": pack.balance.waves(), "god_mode": true, "room_templates": pack.room_templates, "band_templates": pack.band_templates, "floor": true,
			"item_pool": pack.base_items(), "floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
			"levels": pack.level_config()})
		var bot := SimBot.new()
		var talked := false
		for t in 60 * 60 * 6:
			bot.decide(s)
			var r := s.floor.room(s.room_id)
			if not talked and r.npc == "concierge" and s.doors_open:
				var npc = s.pickups.filter(func(p): return p.kind == "npc")[0]
				s.player_pos = s.room.resolve_circle(npc.pos + Vector2(0, 24), CoreSim.PLAYER_BODY, false)
				s.step(Vector2.ZERO, -1, false)
				s.step(Vector2.ZERO, -1, true)
				talked = true
				asked += 1
				var left := 0
				for o in s.floor.rooms:
					if not o.cleared:
						left += floor_left(s, o)
				if s.quest_left > left:
					bad += 1
					print("%s: quest %d, colleagues left on the floor %d (room %d of %d visited)" % [code, s.quest_left, left,
						s.floor.rooms.filter(func(x): return x.visited).size(), s.floor.rooms.size()])
				continue
			s.step(bot.move, bot.aim, bot.use)
			if s.exit_door >= 0:
				s.next_room()
			if s.ev_floor and s.floor_index > 0:
				break
	print("JANITOR asked %d times, impossible %d" % [asked, bad])
	quit()


func floor_left(s: CoreSim, o) -> int:
	if o.kind == "boss":
		return s.floor.bosses.size()
	var n := 0
	for w in o.layout.waves:
		n += w.size()
	return n
