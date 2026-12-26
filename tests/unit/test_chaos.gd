extends TestCase
## v0.3 (Mark's mail of 4 Dec 2026, 23:29): exploding computers with chain reactions, more than one
## familiar, Snorkast's burst, the fan and the duck, the suspicious monitor's note, wearables.

const FLOOR := preload("res://tests/unit/test_floor.gd")
const GAME := preload("res://game/main.gd")


static func _pack() -> ThemePack:
	return ThemePack.open("b_helpdesk")


## A floor sim in a normal room with every enemy gone, and two computers placed 120 units apart.
static func _room_with_two_computers() -> Array:
	var s: CoreSim = FLOOR.floor_sim("CHAIN001")
	var normal := -1
	for r in s.floor.rooms:
		if r.kind == "normal":
			normal = r.id
			break
	s.enter_room(normal, -1)
	s.enemies.clear()
	var room := s.room
	# Two fresh computers on open floor, as breakable obstacles.
	var a := room.obstacles.size()
	room._add_obstacle(Rect2i(300, 300, 30, 18), true)
	room.breakable[a] = 1
	room._add_obstacle(Rect2i(420, 300, 30, 18), true)
	room.breakable[a + 1] = 1
	room._build_grids()
	return [s, a, a + 1]


func test_computers_chain() -> void:
	var t := _room_with_two_computers()
	var s: CoreSim = t[0]
	s._hit_obstacle(t[1], CoreSim.SCREEN_HP)
	eq(s.room.breakable[t[1]], 0, "the first computer burst")
	check(s.room.breakable[t[2]] != 0, "the second one waits a moment")
	for k in CoreSim.CHAIN_TICKS + 1:
		s.step(Vector2.ZERO, -1)
	eq(s.room.breakable[t[2]], 0, "the second computer went off in the chain")
	eq(s.room.broken_kinds.size(), s.room.broken.size(), "every wreck knows its kind")


func test_blast_throws_enemies_back() -> void:
	var t := _room_with_two_computers()
	var s: CoreSim = t[0]
	var c := Vector2(s.room.obstacles[t[1]].get_center())
	var e := s.enemies.add(s.enemy_defs[0], 0, c + Vector2(-50, 0), 0.0)
	s.enemies.hp[e] = 1000.0
	s.enemies.max_hp[e] = 1000.0
	s._hit_obstacle(t[1], CoreSim.SCREEN_HP)
	check(s.enemies.pos[e].distance_to(c) > 50.0, "the enemy was thrown back (now %.0f from the blast)" % s.enemies.pos[e].distance_to(c))
	check(s.enemies.hp[e] < 1000.0, "and hurt")
	check(s.enemies.stun[e] > 0.0, "and stunned")


func test_familiar_can_come_again() -> void:
	var s: CoreSim = FLOOR.floor_sim("FAMILY01", ["b_snort", "b_mulder"])
	var pools: Array = s.floor_pools()
	check(pools[1].any(func(it): return it.id == "b_snort"), "a chest may hold a second SNORT")
	check(not pools[0].any(func(it): return it.id == "b_mulder"), "a held weapon is not offered again")
	var pack := _pack()
	s.give_item(pack.item("b_snort"))
	s.give_item(pack.item("b_snorkast"))
	s.give_item(pack.item("b_snorkast"))
	eq(s.familiars.size(), 4, "four familiars out (two SNORTs, two Snorkasts)")


func test_snorkast_bursts_three() -> void:
	var pack := _pack()
	var s: CoreSim = FLOOR.floor_sim("BURST001")
	s.enemies.clear()
	s.give_item(pack.item("b_snorkast"))
	var e := s.enemies.add(s.enemy_defs[0], 0, s.player_pos + Vector2(150, 0), 0.0)
	s.enemies.hp[e] = 10000.0
	s.enemies.speed[e] = 0.0
	var most := 0
	for k in 90:
		s.step(Vector2.ZERO, -1)
		most = maxi(most, s.proj.spawned_total)
	check(most >= 3, "Snorkast fired a burst (%d shots)" % most)
	eq(most % 3, 0, "in threes")


func test_fan_bumps_and_duck_charms() -> void:
	var pack := _pack()
	var s: CoreSim = FLOOR.floor_sim("FANDUCK1")
	s.enemies.clear()
	s.give_item(pack.item("b_bureauventilator"))
	s.give_item(pack.item("b_debug_eend"))
	var hurt := false
	var charmed := false
	for k in 600:
		if s.enemies.alive_count() < 3:
			var e := s.enemies.add(s.enemy_defs[0], 0, s.player_pos + Vector2(40, 0).rotated(k * 0.7), 0.0)
			s.enemies.speed[e] = 0.0
		s.step(Vector2.ZERO, -1)
		for e in s.enemies.count:
			if s.enemies.alive[e] != 0 and s.enemies.hp[e] < s.enemies.max_hp[e]:
				hurt = true
			if s.enemies.alive[e] != 0 and s.enemies.has_status(e, s.statuses.charm_index):
				charmed = true
	check(hurt, "the desk fan bumped an enemy")
	check(charmed, "the debug duck charmed an enemy")


func test_suspicious_monitor_note() -> void:
	var found := false
	for k in 30:
		var s: CoreSim = FLOOR.floor_sim(RngStreams.code_from_entropy(9300 + k))
		for r in s.floor.rooms:
			for n in r.notes:
				if n[0] != "browser":
					continue
				found = true
				eq(r.layout.breakable[n[3]], 1, "the browser note sits on a computer")
				s.enter_room(r.id, -1)
				s.enemies.clear()
				check(s.pickups.any(func(p): return p.kind == "note" and p.note == "browser"), "the note is readable in the room")
				s._hit_obstacle(n[3], CoreSim.SCREEN_HP)
				check(not s.pickups.any(func(p): return p.kind == "note" and p.obstacle == n[3]), "it goes when the computer bursts")
				return
	check(found, "a suspicious monitor in 30 seeds")


func test_wearables_exist() -> void:
	var pack := _pack()
	var table: Dictionary = pack.meta.get("wear", {})
	check(table.size() >= 8, "eight wearables")
	for key in table:
		if str(key).begins_with("_"):
			continue
		var tex := pack.texture(table[key])
		check(tex != null, "%s has a sprite" % key)
		if tex != null:
			# v0.14: same frame width as the player; a strip may have rows on top (a hat, rising
			# hair): game/main.gd _align_wear draws it bottom-centred on the feet.
			# Anim pass round 5: the player walks in six frames and a worn piece has eight (the six
			# and the idle's two breath poses, main.gd WEAR_FRAMES).
			var sp_size := Vector2i(pack.texture(pack.meta["player"]["sprite"]).get_size())
			var nf := int(pack.meta["player"].get("frames", 1))
			var fw := sp_size.x / nf
			# v0.15f: the mutations (wear_behind) grew a wider frame round the figure.
			if (pack.meta.get("wear_behind", []) as Array).has(key):
				check(int(tex.get_width()) % GAME.WEAR_FRAMES == 0 and int(tex.get_width()) / GAME.WEAR_FRAMES > fw, "%s: grown frames" % key)
			else:
				eq(int(tex.get_width()), fw * GAME.WEAR_FRAMES, "%s lines up with the player's frames" % key)
			check(int(tex.get_height()) >= sp_size.y, "%s is at least the player's height" % key)
	var worn := 0
	for it in pack.items:
		var w = it.visual.get("wear", null)
		if w is String:
			worn += 1
			check(table.has(w), "%s wears a known key (%s)" % [it.id, w])
	check(worn >= 8, "items give wearables (%d)" % worn)


func test_strings_for_chaos() -> void:
	var pack := _pack()
	check(pack.count_keys("SUS_BUBBLE_") >= 6, "suspicious-monitor excuses")
	check(pack.count_keys("NOTE_BROWSER_") >= 6, "browser histories")
	for id in ["b_bureauventilator", "b_debug_eend"]:
		check(pack.item(id) != null, "%s loads" % id)


func test_no_familiar_past_twelve() -> void:
	var pack := _pack()
	var s: CoreSim = FLOOR.floor_sim("TWELVE01")
	for k in CoreSim.MAX_FAMILIARS:
		s.give_item(pack.item("b_snort"))
	eq(s.familiars.size(), CoreSim.MAX_FAMILIARS, "twelve familiars out")
	check(not s.floor_pools()[1].any(func(it): return not it.familiar.is_empty()), "no familiar is offered once twelve are out")
	s.give_item(pack.item("b_snorkast"))
	eq(s.familiars.size(), CoreSim.MAX_FAMILIARS, "a thirteenth stays out of the room (the cap)")
