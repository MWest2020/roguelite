extends TestCase
## Quarter 3, floor 15: R&D (docs/plans/lore-q3.md §3-4; Mark, 26 Dec 2026: "Een office wordt
## overgenomen omdat de R&D department een portal heeft opengezet. Die floor ook nog nodig."). The
## first test is the promise that came with it: floors 1-14 and their seeds stay exactly as they
## were. tests/golden/floors_q12.json was written from v017 before floor 15 existed (37664e0):
## for six seeds, every floor of the climb made in order, with its rooms, offers, notes, layouts
## and waves. `-- --update-golden --only=test_rnd_floor` rewrites it, which this change must never need.

const GOLDEN := "res://tests/golden/floors_q12.json"
const SEEDS := 6
const Util := preload("res://tests/lib/floor_test_util.gd")
const FLOORS := 14


## One floor as text: the floor digest plus every room's layout (template, obstacles, screens and
## their kinds) and its waves.
static func floor_text(s: CoreSim) -> String:
	var t := s.floor.digest_text()
	for r in s.floor.rooms:
		var l: RoomLayout = r.layout
		t += " |%d t%d%s o%d b%s k%s w%s" % [r.id, l.template, "m" if l.mirrored else "", l.obstacles.size(),
			str(Array(l.breakable)), str(l.screen_kind), str(l.waves)]
	return t


static func climb(code: String, floors: int) -> Array:
	var s := Util.sim(code)
	var out := [floor_text(s)]
	for i in range(1, floors):
		s.start_floor(i)
		out.append(floor_text(s))
	return out


func test_floors_1_to_14_unchanged() -> void:
	var got := {}
	for k in SEEDS:
		var code := RngStreams.code_from_entropy(20261227 + k)
		got[code] = climb(code, FLOORS)
	if has_flag("update-golden"):
		var f := FileAccess.open(GOLDEN, FileAccess.WRITE)
		f.store_string(JSON.stringify(got, "  ", true) + "\n")
		f.close()
		print("     wrote %s" % GOLDEN)
		return
	var want = JSON.parse_string(FileAccess.get_file_as_string(GOLDEN))
	if not check(want is Dictionary, "%s is missing" % GOLDEN):
		return
	for code in got:
		for i in FLOORS:
			eq(got[code][i], want[code][i], "seed %s floor %d is the same floor as before quarter 3" % [code, i + 1])


static func type_of(s: CoreSim, id: String) -> int:
	for k in s.enemy_defs.size():
		if str(s.enemy_defs[k].get("id", "")) == id:
			return k
	return -1


## Floor 15 is R&D, quarter 3, with the test lab on every floor: B.U.D.D.Y. 2.0 in the normal room
## nearest the boss, never twice, never in a chance-drawn champion room.
func test_floor_15_is_rnd_with_the_test_lab() -> void:
	for k in 8:
		var s := Util.sim(RngStreams.code_from_entropy(1500 + k))
		s.start_floor(14)
		eq(str(s.band.get("id", "")), "rnd", "floor 15 is R&D")
		eq(s.quarter, 2, "quarter 3")
		var buddy := type_of(s, "boss_buddy")
		var labs := 0
		for r in s.floor.rooms:
			for w in r.layout.waves:
				for entry in w:
					if int(entry[0]) == buddy:
						labs += 1
						eq(r.kind, "normal", "the test lab is a normal room")
		eq(labs, 1, "seed %d: one test lab with B.U.D.D.Y. 2.0" % k)
		# The lab is the normal room nearest the boss, and holds no computers.
		var boss_id := -1
		for r in s.floor.rooms:
			if r.kind == "boss":
				boss_id = r.id
		var dist := s.floor.distances_from(boss_id)
		var lab: FloorMap.Room = null
		var nearest := 999
		for r in s.floor.rooms:
			if r.kind == "normal" and not r.congregation:
				nearest = mini(nearest, dist[r.id])
				for w in r.layout.waves:
					for entry in w:
						if int(entry[0]) == buddy:
							lab = r
		eq(dist[lab.id], nearest, "seed %d: the lab is the nearest normal room to the boss" % k)
		eq(Array(lab.layout.breakable).count(1), 0, "seed %d: no computers in the lab" % k)


## B.U.D.D.Y. 2.0 is a champion (rank 1) that still plays its pattern and moves.
func test_midboss_plays_as_a_boss() -> void:
	var s := Util.sim("BUDDY001")
	s.start_floor(14)
	var t := type_of(s, "boss_buddy")
	var e := s._add_enemy(t, Vector2(480, 200), 1.0, true)
	s.enemies.rank[e] = 1
	var def: Dictionary = s.enemy_defs[t]
	check(s._pattern_on(e, def), "its pattern runs at rank 1")
	var rush: Dictionary = {}
	for a in def["attacks"]:
		if str(a.get("kind", "")) == "bounce":
			rush = a
	check(not rush.is_empty() and s._moves_on(e, def, rush), "its rush is allowed at rank 1")
	var cto := type_of(s, "boss_cto")
	var c := s._add_enemy(cto, Vector2(300, 200), 1.0, true)
	s.enemies.rank[c] = 1
	check(not s._pattern_on(c, s.enemy_defs[cto]), "an ordinary champion boss still plays no pattern")


## The test rig: charges (pulse_charging) and lets off a ring of shots on its own beat; nothing
## when the kind has no pulse.
func test_test_rig_pulses() -> void:
	var found := false
	for k in 12:
		var s := Util.sim(RngStreams.code_from_entropy(1600 + k))
		s.start_floor(14)
		var rig := -1
		for i in s.lab_kinds.size():
			if (s.lab_kinds[i] as Array).size() > 4:
				rig = i
		check(rig >= 0, "the band brings a computer kind with a pulse")
		for r in s.floor.rooms:
			var has := false
			for o in r.layout.screen_kind:
				if int(r.layout.screen_kind[o]) == rig and r.layout.breakable[o] != 0:
					has = true
			if not has or r.layout.waves.is_empty():
				continue
			s.enter_room(r.id, -1)
			s.doors_open = false
			var charged := false
			var fired := false
			for t in 60 * 9:
				var before: int = s.eshots.count
				s._update_pulses()
				charged = charged or not s.pulse_charging.is_empty()
				s.tick += 1
				if s.eshots.count >= before + 8 and not fired:
					# Review of #136: the ring must leave the rig, not die on its own obstacle.
					s._update_enemy_shots()
					var alive := 0
					for i in s.eshots.count:
						alive += 1 if s.eshots.dead[i] == 0 else 0
					check(alive >= before + 8, "seed %d room %d: the ring leaves the rig (%d alive)" % [k, r.id, alive - before])
					fired = true
			check(charged and fired, "seed %d room %d: the rig charges and fires" % [k, r.id])
			found = true
			break
		if found:
			break
	check(found, "a room with a test rig")


## Floor vents: drawn on some R&D rooms (never on floors 1-14), they rattle, then gust and push.
func test_vents_rattle_and_push() -> void:
	var s := Util.sim("VENTS001")
	for i in 14:
		s.start_floor(i)
		for r in s.floor.rooms:
			eq(r.layout.vents.size(), 0, "no vents on floor %d" % (i + 1))
	var seen := false
	for k in 10:
		s = Util.sim(RngStreams.code_from_entropy(1700 + k))
		s.start_floor(14)
		for r in s.floor.rooms:
			if r.layout.vents.is_empty():
				continue
			seen = true
			s.enter_room(r.id, -1)
			var v: Array = r.layout.vents[0]
			var states := {}
			for t in 60 * 6:
				states[s.vent_state(v)] = true
				s.tick += 1
			eq(states.size(), 3, "a vent is quiet, rattles and gusts")
			while s.vent_state(v) != 2:
				s.tick += 1
			var z := s.vent_zone(v)
			s.player_pos = z.get_center()
			var p0 := s.player_pos
			s._update_vents()
			check(s.player_pos != p0, "the gust moves the player")
			break
		if seen:
			break
	check(seen, "R&D rooms have vents")


## De Synergie: two of them tie together; the tape hurts the player who stands on it; pulled
## apart past `snap` it tears for good.
func test_synergy_tether() -> void:
	var s := Util.sim("TETHER01")
	s.god_mode = false
	s.start_floor(14)
	s.enter_room(s.floor.start_id(), -1)
	var t := type_of(s, "de_synergie")
	var a := s._add_enemy(t, Vector2(300, 300))
	var b := s._add_enemy(t, Vector2(500, 300))
	s.player_pos = Vector2(700, 450)
	s._update_tethers()
	eq(s.tether_pairs.size(), 1, "the two tie together")
	var hp: float = s.player_hp
	s.tick += 61
	s.player_iframes = 0.0
	s.player_pos = Vector2(400, 300)
	s._update_tethers()
	check(s.player_hp < hp, "standing on the tape hurts")
	s.enemies.pos[b] = Vector2(900, 300)
	s.enemies.pos[a] = Vector2(100, 300)
	s._update_tethers()
	eq(s.tether_pairs.size(), 0, "pulled apart, the tape tears")
	s.enemies.pos[b] = Vector2(320, 300)
	s.enemies.pos[a] = Vector2(300, 300)
	s._update_tethers()
	eq(s.tether_pairs.size(), 0, "and stays torn")
