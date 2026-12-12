extends TestCase
## v0.7 movement items (Mark's playtest of v0.6: "rollerblades, skateboards, items om sneller te
## worden, maar chaos, mayhem"): the slide, the bounce, ramming with its knockback chain, breaking
## computers, the fire alarm, the deploy juice's rush and crash, the shopping-cart charge, the
## balance file's [item.<id>] numbers, and the seeded room events.

const FLOOR := preload("res://tests/unit/test_floor.gd")


func _mover(movement: Dictionary, speed := 1.0) -> ItemDef:
	return ItemDef.from_dict({"id": "mover", "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR",
		"type": "passive", "quality": 1, "pools": ["chest"], "tags": [], "stats": {"moveSpeed": {"mult": speed}},
		"movement": movement})


func _active(effect: Dictionary) -> ItemDef:
	return ItemDef.from_dict({"id": "act", "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR",
		"type": "active", "quality": 1, "pools": ["chest"], "tags": [], "active": effect})


## Without a movement item the player stops on the first tick, as before.
func test_plain_movement_is_unchanged() -> void:
	var s := Fixtures.sim([])
	Fixtures.run(s, 10, Vector2.RIGHT)
	var p: Vector2 = s.player_pos
	s.step(Vector2.ZERO, -1)
	eq(s.player_pos, p, "no slide without an item")


func test_rollerblades_slide() -> void:
	var s := Fixtures.sim([_mover({"inertia": 0.95}, 1.4)])
	Fixtures.run(s, 60, Vector2.RIGHT)
	var p: Vector2 = s.player_pos
	Fixtures.run(s, 10)
	check(s.player_pos.x > p.x + 20.0, "the skates roll on after letting go (%.1f)" % (s.player_pos.x - p.x))
	Fixtures.run(s, 120)
	check(s.player_vel.length() < 1.0, "and come to a stop in the end")


func test_chair_bounces_off_walls() -> void:
	var s := Fixtures.sim([_mover({"inertia": 0.9, "bounce": 0.9})])
	var bounced := false
	for t in 600:
		s.step(Vector2.LEFT if not bounced else Vector2.ZERO, -1)
		if s.player_vel.x > 30.0:
			bounced = true
			break
	check(bounced, "running into the left wall sends the chair back to the right")
	check(s.check_invariants().is_empty(), s.check_invariants())


func test_ram_knocks_enemies_into_each_other() -> void:
	var s := Fixtures.sim([_mover({"inertia": 0.5, "ram": 2.0, "knockback": 120.0}, 1.5)])
	var a := Fixtures.add_enemy(s, Fixtures.at(60, 0), 0)
	var b := Fixtures.add_enemy(s, Fixtures.at(100, 0), 0)
	var a_id: int = s.enemies.id[a]
	var b_id: int = s.enemies.id[b]
	var b0: Vector2 = s.enemies.pos[b]
	var hp0: float = s.enemies.hp[a]
	var rammed := false
	for t in 60:
		s.step(Vector2.RIGHT, -1)
		rammed = rammed or not s.ev_rams.is_empty()
	check(rammed, "the player ran into them")
	var sa := s.enemies.slot_of(a_id)
	var sb := s.enemies.slot_of(b_id)
	check(sa >= 0 and s.enemies.hp[sa] < hp0, "the rammed one is hurt")
	check(sb >= 0 and (s.enemies.pos[sb] as Vector2).x > b0.x + 20.0, "and the one behind it flies on (the chain)")


func test_ramming_a_colleague_is_safe() -> void:
	var s := Fixtures.sim([_mover({"ram": 1.0, "knockback": 60.0}, 1.5)])
	s.god_mode = false
	s.player_hp = 6.0
	var defs: Array = s.enemy_defs
	defs.append({"behaviour": "chase", "hp": 1000.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0})
	Fixtures.add_enemy(s, Fixtures.at(50, 0), 1)
	Fixtures.run(s, 40, Vector2.RIGHT)
	eq(s.hits_taken, 0, "running a colleague over at speed does not hurt")


## Walking (not racing) into a colleague still hurts, and a boss is never run over: the player
## bounces off and gets hit (the reviewer's probe: 165 rams and no hits before this rule).
func test_no_ram_at_walking_speed_and_bosses_still_hurt() -> void:
	var s := Fixtures.sim([_mover({"ram": 1.0, "knockback": 60.0})])
	s.god_mode = false
	s.player_hp = 6.0
	Fixtures.add_enemy(s, Fixtures.at(40, 0), 1)
	s.enemies.speed[0] = 0.0
	var rams := 0
	for t in 120:
		s.step(Vector2.RIGHT, -1)
		rams += s.ev_rams.size()
	eq(rams, 0, "walking speed is no ram")
	check(s.hits_taken > 0, "so the colleague hurts")
	var b := Fixtures.sim([_mover({"ram": 1.0, "knockback": 60.0}, 1.5)])
	b.god_mode = false
	b.player_hp = 6.0
	var e := Fixtures.add_enemy(b, Fixtures.at(60, 0), 0)
	b.enemies.rank[e] = 2
	b.enemy_defs[0] = Fixtures.DUMMY.duplicate()
	b.enemy_defs[0]["contactDamage"] = 1.0
	var e0: Vector2 = b.enemies.pos[e]
	Fixtures.run(b, 60, Vector2.RIGHT)
	check(b.hits_taken >= 1, "a boss hurts however hard you ram it")
	eq(b.enemies.pos[e], e0, "and does not budge")


func test_ram_breaks_computers() -> void:
	var s := FLOOR.floor_sim("RAMSCRN1", [])
	s.set_items([_mover({"ram": 1.0, "knockback": 60.0}, 1.5)] as Array[ItemDef])
	for r in s.floor.rooms:
		if r.kind != "normal" or r.layout.breakable.count(1) == 0:
			continue
		s.enter_room(r.id, -1)
		s.enemies.clear()
		var k := Array(s.room.breakable).find(1)
		var c := Vector2(s.room.obstacles[k].get_center())
		s.player_pos = s.room.resolve_circle(c + Vector2(-40, 0), CoreSim.PLAYER_BODY, false)
		var broke := false
		for t in 90:
			s.step((c - s.player_pos).normalized(), -1)
			broke = broke or not s.ev_broken.is_empty()
		check(broke, "a computer in the way bursts")
		return
	fail("no room with a computer")


func test_hoverboard_sets_off_the_fire_alarm() -> void:
	var s := Fixtures.sim([_mover({"alarm": 2.0}, 1.4)])
	for k in 3:
		Fixtures.add_enemy(s, Fixtures.at(-200 + 200 * k, -150), 0)
	s.doors_open = false
	var went := false
	var dir := Vector2.RIGHT
	for t in 300:
		if t % 60 == 0:
			dir = -dir
		s.step(dir, -1)
		went = went or s.ev_alarm
	check(went, "two seconds of racing through a fight set it off")
	var wet := s.statuses.index_of("wet")
	check(s.enemies.has_status(0, wet), "the sprinklers wet everyone")
	check(s.alarm_left > 0.0, "the floor is slippery for a while")


func test_deploy_juice_rush_and_crash() -> void:
	var s := Fixtures.sim([_active({"effect": "rush", "seconds": 1.0, "speed": 1.5, "fire": 2.0, "crash": 1.0, "crash_mult": 0.5, "charges": 1})])
	s.step(Vector2.ZERO, -1, false, true)
	check(s.ev_active == "rush", "the can opens")
	s.step(Vector2.RIGHT, -1)
	eq(s.tempo(), 1.5, "fast")
	Fixtures.run(s, 60, Vector2.RIGHT)
	eq(s.tempo(), 0.5, "then the crash")
	Fixtures.run(s, 70, Vector2.RIGHT)
	eq(s.tempo(), 1.0, "and back to normal")


func test_shopping_cart_charge() -> void:
	var s := Fixtures.sim([_active({"effect": "charge", "seconds": 3.0, "speed": 2.5, "damage": 2.0, "knockback": 100.0, "crash": 0.5, "charges": 1})])
	s.step(Vector2.LEFT, -1)
	var p: Vector2 = s.player_pos
	s.step(Vector2.ZERO, -1, false, true)
	s.step(Vector2.ZERO, -1)
	s.step(Vector2.ZERO, -1)
	check(s.player_pos.x < p.x - 10.0, "the cart goes on by itself, the way you last went")
	var crashed := false
	for t in 240:
		s.step(Vector2.ZERO, -1)
		crashed = crashed or s.ev_crash == "wall"
	check(crashed, "until the wall wins")
	check(s.charge_left <= 0.0, "the charge is over")


## Mark's balance file sets an item's numbers: [item.<id>] key=value.
func test_item_numbers_from_the_balance_file() -> void:
	var tmp := "user://test_items.cfg"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	f.store_string("[item.b_rollerblades]\nmove_speed=2.0\ninertia=0.5\n[item.b_deploysap]\nseconds=9.0\n[item.b_nothing]\nram=1.0\n[item.b_rollerblades]\nbanana=3\n")
	f.close()
	var b := Balance.from_file(tmp, [], false)
	eq(b.warnings.size(), 1, "an unknown key warns: %s" % "; ".join(b.warnings))
	var pack := ThemePack.open("b_helpdesk")
	var tuned: Array = pack.item_dicts.map(func(d): return d.duplicate(true))
	b.apply_items(tuned)
	eq(b.warnings.size(), 2, "and an unknown item")
	for d in tuned:
		match str(d["id"]):
			"b_rollerblades":
				eq(d["stats"]["moveSpeed"]["mult"], 2.0, "speed")
				eq(d["movement"]["inertia"], 0.5, "slide")
				eq(d["movement"]["ram"], 0.5, "the rest as the file says")
			"b_deploysap":
				eq(d["active"]["seconds"], 9.0, "rush length")
	eq(pack.item("b_rollerblades").movement["inertia"], 0.955, "the defaults are the item files")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(tmp))


## The five items are in the pool, valid, with their icons.
func test_the_five_movement_items() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for id in ["b_rollerblades", "b_bureaustoel", "b_hoverboard", "b_deploysap", "b_winkelwagen"]:
		var it := pack.item(id)
		if not check(it != null, "%s loads" % id):
			continue
		check(not it.movement.is_empty() or str(it.active.get("effect", "")) in ["rush", "charge"], "%s moves you" % id)
		check(pack.texture(it.visual["sprite"]) != null, "%s has an icon" % id)


## Room events: drawn from their own seeded generator (same seed, same events), never on floor 1,
## and "wave" brings more colleagues.
func test_room_events() -> void:
	var seen := {}
	for k in 30:
		var code := RngStreams.code_from_entropy(4400 + k)
		var a := FLOOR.floor_sim(code)
		var b := FLOOR.floor_sim(code)
		for r in a.floor.rooms:
			if r.kind == "normal" and r.elite < 0 and not r.congregation:
				a.enter_room(r.id, -1)
				check(a.room_event.is_empty(), "no events on floor 1")
		for f in [1, 3]:
			a.start_floor(f)
			b.start_floor(f)
			for r in a.floor.rooms:
				if r.kind != "normal" or r.elite >= 0 or r.congregation:
					continue
				a.enter_room(r.id, -1)
				b.enter_room(r.id, -1)
				eq(a.room_event, b.room_event, "same seed, same event")
				if a.room_event.has("wave"):
					var want: int = r.layout.waves[0].size()
					check(a.enemies.alive_count() > want, "a crowd: %d > %d" % [a.enemies.alive_count(), want])
				if not a.room_event.is_empty():
					seen[a.room_event["id"]] = true
	check(seen.size() >= 4, "several kinds of event in 30 seeds: %s" % str(seen.keys()))
