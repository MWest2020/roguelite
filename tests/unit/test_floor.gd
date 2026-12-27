extends TestCase
## v0.2 floors (core/floor_map.gd, CoreSim floor mode): rooms joined into a floor with a treasure
## room and a boss room, a weapon choice of one of three, drops, chests, breakable screens, the
## way up, and manageable chaos (AGENTS.md rule 10): the same seed gives the same floor and the
## same offers, whatever happens in the fights. Goldens: tests/golden/floors.json
## (`-- --update-golden` rewrites them, like the seed goldens).

const GOLDEN := "res://tests/golden/floors.json"
const SEEDS := 20


static func floor_sim(code: String, items: Array = []) -> CoreSim:
	var pack := ThemePack.open("b_helpdesk")
	var typed: Array[ItemDef] = []
	for id in items:
		typed.append(pack.item(id))
	# v0.3: the game's own floor bands, scaling, notes and levels (floors.json, levels.json).
	return CoreSim.new({"seed": code, "items": typed, "enemy_defs": pack.enemy_defs(), "wave_sizes": [12],
		"room_templates": pack.room_templates, "band_templates": pack.band_templates, "god_mode": true, "floor": true, "item_pool": pack.base_items(),
		"floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}), "levels": pack.level_config()})


func test_floor_shape() -> void:
	for k in SEEDS:
		var s := floor_sim(RngStreams.code_from_entropy(4200 + k))
		var f := s.floor
		var kinds := {}
		for r in f.rooms:
			kinds[r.kind] = kinds.get(r.kind, 0) + 1
			for d in 4:
				var n := f.neighbour(r.id, d)
				eq(r.mask & (1 << d) != 0, n >= 0, "room %d door %d matches its neighbour" % [r.id, d])
				if n >= 0:
					check(f.room(n).mask & (1 << ((d + 2) % 4)) != 0, "the neighbour's door leads back")
			eq(r.layout.door_mask, r.mask, "the room layout knows its doors")
		eq(kinds.get("start", 0), 1, "one start room")
		eq(kinds.get("boss", 0), 1, "one boss room")
		eq(kinds.get("treasure", 0), 1, "one treasure room")
		check(f.rooms.size() >= 6, "at least 6 rooms (v0.5: 7 ± 1 on floor 1), got %d" % f.rooms.size())
		var dist := f.distances()
		var boss := -1
		for r in f.rooms:
			check(dist[r.id] >= 0, "room %d is reachable" % r.id)
			if r.kind == "boss":
				boss = r.id
		for r in f.rooms:
			if r.kind != "boss" and r.id != 0 and f._neighbours(r.cell) == 1:
				check(dist[r.id] <= dist[boss], "the boss room is the farthest dead end")
		check(f.boss_type >= 0 and s.enemy_defs[f.boss_type].get("boss", false), "the floor has a boss")


func test_offers_are_weapons_and_chests_hold_passives() -> void:
	for k in SEEDS:
		var s := floor_sim(RngStreams.code_from_entropy(5200 + k), ["b_mulder"])
		var seen := {}
		for r in s.floor.rooms:
			if r.kind == "treasure" or r.kind == "boss":
				eq(r.offer.size(), 3, "three weapons on offer in the %s room" % r.kind)
			for it in r.offer:
				check("treasure" in it.pools, "%s is a weapon" % it.id)
				check(it.id != "b_mulder", "an item the player holds is not offered")
				check(not seen.has(it.id), "%s is offered once per floor" % it.id)
				seen[it.id] = true
			if r.chest_item != null:
				check("chest" in r.chest_item.pools, "a chest holds a passive item")
			for p in r.chest_pickups:
				check(p in ["heal", "shield", "coin"], "a chest's pickups are uptime, firewall or a coin (v0.5)")


func test_same_seed_same_floor_whatever_the_play() -> void:
	for k in 4:
		var code := RngStreams.code_from_entropy(6200 + k)
		var a := floor_sim(code)
		var want := a.floor.digest_text()
		var bot := SimBot.new()
		for t in 900:
			bot.decide(a)
			a.step(bot.move, bot.aim)
			if a.exit_door >= 0:
				a.next_room()
			if a.floor_index > 0:
				break
		var b := floor_sim(code)
		eq(b.floor.digest_text(), want, "seed %s: a fresh floor 1 equals the one before the play" % code)
		if a.floor_index == 0:
			eq(a.floor.digest_text(), want, "seed %s: the played floor still is the same floor" % code)
			# Fighting draws from the combat stream only (a floor's draws all happen at its start).
			eq(a.rng.layout.randi(), b.rng.layout.randi(), "seed %s: the layout stream is untouched by the play" % code)
			eq(a.rng.loot.randi(), b.rng.loot.randi(), "seed %s: the loot stream is untouched by the play" % code)
			check(a.rng.combat.state != b.rng.combat.state, "seed %s: combat did draw" % code)


func test_floor_goldens() -> void:
	var got := {}
	for k in SEEDS:
		var code := RngStreams.code_from_entropy(20261204 + k)
		got[code] = floor_sim(code).floor.digest_text()
	if has_flag("update-golden"):
		var f := FileAccess.open(GOLDEN, FileAccess.WRITE)
		f.store_string(JSON.stringify(got, "  ", true) + "\n")
		f.close()
		print("     wrote %s" % GOLDEN)
		return
	var want = JSON.parse_string(FileAccess.get_file_as_string(GOLDEN))
	if not check(want is Dictionary, "%s is missing (run with --update-golden once)" % GOLDEN):
		return
	for code in got:
		eq(got[code], want.get(code, ""), "seed %s floor" % code)


## The bot plays a whole floor in god mode: it clears rooms, takes a weapon, frees the boss and
## takes the way up; the sim stays sane on every tick.
func test_bot_climbs_a_floor() -> void:
	for k in 3:
		var s := floor_sim(RngStreams.code_from_entropy(7200 + k))
		var bot := SimBot.new()
		var weapons_before := s.held.size()
		var boss_freed := false
		for t in 60 * 300:
			bot.decide(s)
			s.step(bot.move, bot.aim)
			for ev in s.ev_defeated:
				if ev[2] == 2:
					boss_freed = true
			if s.exit_door >= 0:
				s.next_room()
			var bad := s.check_invariants()
			if bad != "":
				fail("tick %d: %s" % [t, bad])
				return
			if s.floor_index > 0:
				break
		check(boss_freed, "seed %d: the boss was freed" % k)
		check(s.held.size() > weapons_before, "seed %d: a weapon was taken" % k)
		eq(s.floor_index, 1, "seed %d: the bot reached floor 2" % k)


func test_pickups_heal_shield_and_chests() -> void:
	var s := floor_sim("PICKUPS1")
	s.god_mode = false
	s.player_hp = 2.0
	s._add_pickup("heal", s.player_pos)
	s.step(Vector2.ZERO, -1)
	eq(s.player_hp, 4.0, "uptime heals 2")
	s._add_pickup("shield", s.player_pos)
	s.step(Vector2.ZERO, -1)
	eq(s.player_backup, 2.0, "a backup heart (two halves)")
	s._hurt_player(1.0)
	eq(s.player_hp, 4.0, "the backup heart takes the hit")
	eq(s.player_backup, 1.0, "half of it is used up")
	s.player_iframes = 0.0
	s._hurt_player(2.0)
	eq(s.player_backup, 0.0, "the rest goes")
	eq(s.player_hp, 3.0, "and what it could not take comes off the red hearts")
	s.player_hp = 4.0
	# A chest with a passive item, opened with the action button (on the press, not the hold).
	var r := s.floor.room(s.room_id)
	var pack := ThemePack.open("b_helpdesk")
	r.chest_item = pack.item("b_gel_polssteun")
	var c := s._add_pickup("chest", s.player_pos + Vector2(20, 0))
	var before := s.stats.get_stat("fireRate")
	s.step(Vector2.ZERO, -1, true)
	check(c.opened, "the chest opened")
	eq(s.ev_opened.size(), 1, "one open event")
	check(s.stats.get_stat("fireRate") > before, "the passive item raised the fire rate")
	s.step(Vector2.ZERO, -1, true)
	eq(s.ev_opened.size(), 0, "holding the button opens nothing more")


func test_weapon_choice_takes_one() -> void:
	var s := floor_sim("CHOOSE01")
	var t := -1
	for r in s.floor.rooms:
		if r.kind == "treasure":
			t = r.id
	s.enter_room(t, -1)
	var peds := s.pickups.filter(func(p): return p.kind == "pedestal")
	eq(peds.size(), 3, "three pedestals")
	var n := s.held.size()
	s.player_pos = peds[1].pos
	s.step(Vector2.ZERO, -1)
	eq(s.held.size(), n + 1, "one weapon taken")
	eq(s.pickups.filter(func(p): return p.kind == "pedestal").size(), 0, "the other two vanish")
	# Leaving and coming back: the choice is made, the room stays empty.
	s.enter_room(0, -1)
	s.enter_room(t, -1)
	eq(s.pickups.filter(func(p): return p.kind == "pedestal").size(), 0, "no second choice")


func test_screens_break_and_hurt_enemies() -> void:
	for k in 10:
		var s := floor_sim(RngStreams.code_from_entropy(8200 + k))
		for r in s.floor.rooms:
			var screens := []
			for i in r.layout.breakable.size():
				if r.layout.breakable[i] != 0:
					screens.append(i)
			if screens.is_empty():
				continue
			s.enter_room(r.id, -1)
			var i: int = screens[0]
			var c := Vector2(s.room.obstacles[i].get_center())
			var e := s.enemies.add(s.enemy_defs[0], 0, c + Vector2(0, 30), 0.0)
			var hp: float = s.enemies.hp[e]
			s._hit_obstacle(i, CoreSim.SCREEN_HP / 2.0)
			check(s.room.breakable[i] != 0, "half the hit points: still standing")
			s._hit_obstacle(i, CoreSim.SCREEN_HP)
			eq(s.room.breakable[i], 0, "broken")
			eq(s.ev_broken.size(), 1, "a burst event")
			eq(s.room.obstacle_at(c), -1, "the obstacle is gone")
			check(s.enemies.hp[e] < hp or s.enemies.alive[e] == 0, "the burst hurt the enemy next to it")
			return
	fail("no room with a screen in 10 seeds")


func test_missing_door_is_wall() -> void:
	var s := floor_sim("DOORS001")
	var r := s.floor.room(0)
	for d in 4:
		if r.mask & (1 << d) == 0:
			var out := s.room.resolve_circle(Vector2(s.room.doors[d].get_center()) + [Vector2(0, -40), Vector2(40, 0), Vector2(0, 40), Vector2(-40, 0)][d], 6.0, true)
			check(Rect2(RoomLayout.INNER).grow(1.0).has_point(out), "door %d is wall: the body stays inside" % d)


func test_strings_for_floors() -> void:
	var pack := ThemePack.open("b_helpdesk")
	check(pack.count_keys("LORE_") >= 10, "lore texts")
	check(pack.count_keys("CHEST_LINE_") >= 4, "chest lines")
	for def in pack.enemy_defs():
		check(pack.count_keys("BARK_%s_" % str(def["id"]).to_upper()) >= 4, "barks for %s" % def["id"])
		check(def["name"] in pack.string_keys, "a name for %s" % def["id"])
		if def.get("boss", false):
			check(("BOSS_INTRO_" + str(def["id"]).to_upper()) in pack.string_keys, "a title card for %s" % def["id"])


## v0.5 (Mark: "Bosses moeten meer random. floors ook"): bosses come from a pool per band and a
## run does not meet the same boss twice while the pool has others; floors grow in different
## shapes and sizes, all from the seed.
func test_bosses_and_floors_vary() -> void:
	var first_bosses := {}
	var shapes := {}
	var sizes := {}
	for k in 12:
		var s := floor_sim(RngStreams.code_from_entropy(10100 + k))
		first_bosses[s.floor.boss_type] = true
		var met: Array[int] = []
		for f in 5:
			if f > 0:
				s.start_floor(f)
			shapes[s.floor.shape] = true
			sizes[s.floor.rooms.size()] = true
			check(not s.floor.boss_type in met, "seed %d floor %d: a boss not met earlier in the run" % [k, f + 1])
			met.append_array(s.floor.bosses)
		eq(s.bosses_seen.size(), 5, "seed %d: every boss of floors 1-5 is remembered" % k)
		var again := floor_sim(RngStreams.code_from_entropy(10100 + k))
		eq(again.floor.digest_text(), floor_sim(RngStreams.code_from_entropy(10100 + k)).floor.digest_text(), "the same seed, the same floor")
	check(first_bosses.size() >= 2, "floor 1 has more than one possible boss (%d seen)" % first_bosses.size())
	eq(shapes.size(), FloorMap.SHAPES.size(), "every floor shape occurs")
	check(sizes.size() >= 4, "floor sizes vary (%d sizes)" % sizes.size())
