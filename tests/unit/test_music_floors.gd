extends TestCase
## v0.9 (Mark, 14 Dec 2026, #68: "elke floor moet een ander muziek. Kamers met items of canteen
## geen muziek (of anders). Floors na 8 pas de alien-sferen muziek"): every floor band 1-14 has a
## loop of its own, loaded, shared with no other band; floors 1-8 play the classic loops (v0.15e;
## the office loops before) and 9-14 the
## alien, spacey loops (the style render.py writes per file into provenance.json; v0.10, Mark's mail
## of 14 Dec 2026, made them dark and cinematic, but the styles did not change); overtime floors
## replay their band's loop; an item room (kind "treasure") and the canteen switch to a calm loop;
## boss rooms still switch to the boss loop, a final band's boss room to the final one. The music
## only reads the sim: following it never changes the sim's digest.

const FLOOR := preload("res://tests/unit/test_floor.gd")
const OFFICE_FLOORS := 8
const BANDS := 14


func _player(pack: ThemePack) -> MusicPlayer:
	var m := MusicPlayer.new()
	Engine.get_main_loop().root.add_child(m)
	m.setup(pack)
	return m


## Track name -> style ("classic", "sphere", "boss", "calm", "alt", "beyond") from the renderer's
## provenance.json (v0.15e: "classic" replaced the retired "office" loops on floors 1-8).
func _styles(pack: ThemePack) -> Dictionary:
	var prov = JSON.parse_string(FileAccess.get_file_as_string(pack.dir + "audio/music/provenance.json"))
	check(prov is Dictionary and prov.has("files"), "provenance.json is readable")
	var out := {}
	if not prov is Dictionary:
		return out
	var tracks: Dictionary = pack.meta.get("music", {}).get("tracks", {})
	for name in tracks:
		var meta: Dictionary = prov["files"].get(str(tracks[name]).get_file(), {})
		out[name] = str(meta.get("style", ""))
	return out


func test_every_floor_has_its_own_loop() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := _player(pack)
	var styles := _styles(pack)
	var s: CoreSim = FLOOR.floor_sim("MUSIC090")
	var bands: Array = s.floor_cfg.get("floors", [])
	eq(bands.size(), BANDS, "a run has 14 floor bands")
	var used := {}
	var paths := {}
	for i in bands.size():
		s.start_floor(i)
		var id := str(s.band.get("id", ""))
		var want := m.track_for(s)
		eq(want, str(m.floors.get(id, "")), "floor %d (%s) plays its band's own loop" % [i + 1, id])
		check(m.tracks.get(want) is AudioStreamOggVorbis, "floor %d: the loop %s is loaded" % [i + 1, want])
		check(not used.has(want), "floor %d: %s is no other floor's loop (floor %s)" % [i + 1, want, used.get(want, "-")])
		used[want] = i + 1
		if m.tracks.get(want) is AudioStream:
			var path: String = m.tracks[want].resource_path
			check(not paths.has(path), "floor %d: its file %s is no other floor's" % [i + 1, path])
			paths[path] = true
		if i < OFFICE_FLOORS:
			eq(styles.get(want, ""), "classic", "floor %d (%s): a classic-floor loop, not the alien/sphere music" % [i + 1, want])
		else:
			eq(styles.get(want, ""), "sphere", "floor %d (%s): the alien/sphere music" % [i + 1, want])
	eq(used.size(), BANDS, "14 floors, 14 different loops")
	# Overtime: the bands from loop_from again, each with its band's loop.
	var loop_from := int(s.floor_cfg.get("loop_from", 0))
	var span := bands.size() - loop_from
	for k in span + 1:
		s.start_floor(bands.size() + k)
		var band_id := str(bands[loop_from + k % span]["id"])
		eq(m.track_for(s), str(m.floors[band_id]), "overtime floor %d replays %s's loop" % [bands.size() + k + 1, band_id])
	m.queue_free()


func test_item_rooms_and_the_canteen_are_calm() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := _player(pack)
	var styles := _styles(pack)
	var item_loop := str(m.rooms.get("treasure", ""))
	var canteen_loop := str(m.rooms.get("canteen", ""))
	check(m.tracks.get(item_loop) is AudioStreamOggVorbis, "the item room has a loop of its own (%s)" % item_loop)
	check(m.tracks.get(canteen_loop) is AudioStreamOggVorbis, "and the canteen (%s)" % canteen_loop)
	eq(styles.get(item_loop, ""), "calm", "the item room's loop is calm, not a floor or boss loop")
	eq(styles.get(canteen_loop, ""), "calm", "the canteen's loop is calm")
	check(not m.floors.values().has(item_loop) and not m.floors.values().has(canteen_loop), "no floor plays a calm loop")
	var s: CoreSim = FLOOR.floor_sim("MUSIC091")
	var seen := {"treasure": 0, "canteen": 0}
	for i in BANDS:
		s.start_floor(i)
		var floor_loop := m.track_for(s)
		for r in s.floor.rooms:
			if seen.has(r.kind):
				s.enter_room(r.id, -1)
				seen[r.kind] += 1
				eq(m.track_for(s), str(m.rooms[r.kind]), "floor %d: the %s room plays %s" % [i + 1, r.kind, m.rooms[r.kind]])
				check(m.track_for(s) != floor_loop, "floor %d: not the floor's loop in the %s room" % [i + 1, r.kind])
		s.enter_room(0, -1)
		eq(m.track_for(s), floor_loop, "floor %d: back in the start room, the floor's loop again" % [i + 1])
	check(seen["treasure"] >= BANDS, "an item room on every floor (%d)" % seen["treasure"])
	check(seen["canteen"] > 0, "canteens were visited (%d)" % seen["canteen"])
	m.queue_free()


func test_the_player_switches_to_the_calm_loop_and_back() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := _player(pack)
	var s: CoreSim = FLOOR.floor_sim("MUSIC092")
	m.start(s)
	eq(m.current, "classic_helpdesk", "floor 1 starts with its loop")
	var before := s.digest()
	var treasure := -1
	for r in s.floor.rooms:
		if r.kind == "treasure":
			treasure = r.id
	s.enter_room(treasure, -1)
	var entered := s.digest()
	for i in 60:
		m.follow(s, 1.0 / 60.0)
	eq(m.current, str(m.rooms["treasure"]), "the item room switches to the calm loop")
	check(m._a.playing, "and it plays")
	eq(s.digest(), entered, "following the music never changes the sim")
	s.enter_room(0, -1)
	for i in 60:
		m.follow(s, 1.0 / 60.0)
	eq(m.current, "classic_helpdesk", "out of the item room: the floor's loop again")
	check(m._a.playing, "and it plays")
	check(before != "", "the sim has a digest")
	m.stop()
	m.queue_free()


func test_boss_rooms_still_switch_to_boss_and_final() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := _player(pack)
	var styles := _styles(pack)
	var s: CoreSim = FLOOR.floor_sim("MUSIC093")
	var finals := 0
	for i in BANDS:
		s.start_floor(i)
		for r in s.floor.rooms:
			if r.kind == "boss":
				s.enter_room(r.id, -1)
				var final_band: bool = s.band.get("final", false)
				var want := m.final_track if final_band else m.boss_track
				eq(m.track_for(s), want, "floor %d: the boss room plays %s" % [i + 1, want])
				eq(styles.get(want, ""), "boss", "floor %d: %s is a boss loop" % [i + 1, want])
				if final_band:
					finals += 1
	eq(finals, 2, "the final loop on floor 8 and floor 14")
	m.queue_free()


## v0.15e (Mark's mail of 18 Dec 2026): the alt levels' track (industrial, distorted) and the
## beyond-floor-8 track (glitchy ambient horror) are in the theme and load, ready to wire; no band
## plays them yet, and no floor plays a retired v0.10 office loop.
func test_the_alt_and_beyond_tracks_are_ready_but_not_wired() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := _player(pack)
	var styles := _styles(pack)
	for want in [["alt_foundry", "alt"], ["beyond_static", "beyond"]]:
		check(m.tracks.get(want[0]) is AudioStreamOggVorbis, "%s is loaded" % want[0])
		eq(styles.get(want[0], ""), want[1], "%s has the style %s" % [want[0], want[1]])
		check(not m.floors.values().has(want[0]) and not m.rooms.values().has(want[0]) \
			and m.boss_track != want[0] and m.final_track != want[0], "no band or room plays %s yet" % want[0])
	for name in m.tracks:
		check(styles.get(name, "") in ["classic", "sphere", "boss", "calm", "alt", "beyond"],
			"%s has a current style (%s), no retired office loop" % [name, styles.get(name, "")])
	# The theme folder holds no retired loop either (the web download stays lean).
	var prov = JSON.parse_string(FileAccess.get_file_as_string(pack.dir + "audio/music/provenance.json"))
	for f in (prov.get("files", {}) as Dictionary):
		check(str(prov["files"][f].get("style", "")) != "office", "%s: no retired office loop in provenance" % f)
	for f in DirAccess.get_files_at(pack.dir + "audio/music"):
		if f.ends_with(".ogg"):
			check((prov.get("files", {}) as Dictionary).has(f), "%s is in provenance" % f)
	m.queue_free()
