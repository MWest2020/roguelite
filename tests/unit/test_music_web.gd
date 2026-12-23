extends TestCase
## v0.8.1 (Mark, 13 Dec 2026: "Wel wat beter, maar ik hoorde geen muziek"): v0.8's music was
## silent in the browser. game/music.gd made the Music bus with AudioServer.add_bus() at run time;
## Godot 4.7.2's web sample playback then put that bus in front of Master in the browser's audio
## graph, so Master and Music sent into each other and nothing reached the speakers. These tests
## keep the fix: the bus comes from default_bus_layout.tres, nothing adds a bus at run time, and
## after the first input the music player plays on a bus that is loud enough and reaches Master.
## The browser half (the real Web Audio graph, the sound coming out) is checked on the web export
## by tools/export/web-audio-probe.cjs in the export workflow.

const FLOOR := preload("res://tests/unit/test_floor.gd")


func test_music_bus_comes_from_the_layout() -> void:
	var path := str(ProjectSettings.get_setting("audio/buses/default_bus_layout", ""))
	check(ResourceLoader.exists(path), "the default bus layout exists (%s)" % path)
	var b := AudioServer.get_bus_index(MusicPlayer.BUS)
	eq(b, 1, "the Music bus is bus 1 from start-up, before any music player")
	eq(AudioServer.get_bus_name(0), "Master", "Master stays bus 0")
	eq(str(AudioServer.get_bus_send(b)), "Master", "Music sends into Master")
	check(not AudioServer.is_bus_mute(0) and AudioServer.get_bus_volume_db(0) > -1.0, "Master is open")
	var lp := -1
	for i in AudioServer.get_bus_effect_count(b):
		if AudioServer.get_bus_effect(b, i) is AudioEffectLowPassFilter:
			lp = i
	# v0.15k: the layout still carries the old cleared-room low-pass; it is never on.
	check(lp < 0 or not AudioServer.is_bus_effect_enabled(b, lp), "the Music bus has no low-pass on")


## add_bus() is what broke the web build: no game code may call it (comments may name it).
func test_nothing_adds_a_bus_at_run_time() -> void:
	for dir in ["res://game/", "res://core/"]:
		for f in DirAccess.get_files_at(dir):
			if not f.ends_with(".gd"):
				continue
			var n := 0
			for line in FileAccess.get_file_as_string(dir + f).split("\n"):
				if not line.strip_edges().begins_with("#") and line.contains("add_bus("):
					n += 1
			eq(n, 0, "%s%s never calls AudioServer.add_bus()" % [dir, f])


func test_music_plays_after_the_first_input() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var buses := AudioServer.bus_count
	var m := MusicPlayer.new()
	Engine.get_main_loop().root.add_child(m)
	m.setup(pack)
	eq(AudioServer.bus_count, buses, "the music player adds no bus")
	var s: CoreSim = FLOOR.floor_sim("MUSIC081")
	check(not m.live and m.current.is_empty(), "silent before the first input")
	m.start(s)
	check(m.live, "the first input starts the music")
	eq(m.current, "classic_helpdesk", "the floor's loop")
	check(m._a.playing, "its player plays")
	eq(str(m._a.bus), MusicPlayer.BUS, "on the Music bus")
	var b := AudioServer.get_bus_index(MusicPlayer.BUS)
	check(not AudioServer.is_bus_mute(b), "the Music bus is not muted")
	# v0.11: the default is lower (4 of 10, about -16 dB; 7 before), still clearly audible.
	check(AudioServer.get_bus_volume_db(b) > -20.0, "at the default volume it is audible (%.1f dB)" % AudioServer.get_bus_volume_db(b))
	check(AudioServer.get_bus_volume_db(b) < -12.0, "and quieter than v0.10's default (%.1f dB)" % AudioServer.get_bus_volume_db(b))
	check(not AudioServer.is_bus_mute(0) and AudioServer.get_bus_volume_db(0) > -1.0, "Master is open")
	# v0.15k (Mark, 21 Dec 2026: "Ik wil geen dempen na een lege kamer"): a cleared room changes
	# nothing: the bus stays at the player's volume, no low-pass, every frame of the walk.
	var vol := AudioServer.get_bus_volume_db(b)
	s.doors_open = true
	var moved := 0.0
	for i in 120:
		m.follow(s, 1.0 / 60.0)
		moved = maxf(moved, absf(AudioServer.get_bus_volume_db(b) - vol))
	eq(moved, 0.0, "a cleared room leaves the music's level alone, every frame")
	check(m._a.volume_db == 0.0, "the loop plays at full level")
	var lp := -1
	for i in AudioServer.get_bus_effect_count(b):
		if AudioServer.get_bus_effect(b, i) is AudioEffectLowPassFilter:
			lp = i
	check(lp < 0 or not AudioServer.is_bus_effect_enabled(b, lp), "and no low-pass comes on")
	# Into the boss room: the loops cross at equal power (no stinger, no gap) and the new one plays.
	for r in s.floor.rooms:
		if r.kind == "boss":
			s.enter_room(r.id, -1)
	m.follow(s, 1.0 / 60.0)
	eq(m.current, "boss", "the boss room switches the loop at once")
	check(m._fading != null, "the old loop fades under the new one")
	var worst := 0.0
	var steps := 0
	while m._fading != null and steps < 120:
		var p := db_to_linear(m._fading.volume_db) ** 2 + db_to_linear(m._a.volume_db) ** 2
		worst = maxf(worst, absf(p - 1.0))
		moved = maxf(moved, absf(AudioServer.get_bus_volume_db(b) - vol))
		m.follow(s, 1.0 / 60.0)
		steps += 1
	check(steps >= 20 and steps <= 30, "the crossfade takes about 0.4 s (%d frames)" % steps)
	check(worst < 0.02, "the two together keep one power through the crossfade (%.3f off)" % worst)
	check(m._a.playing and m._a.volume_db == 0.0, "and the new loop plays at full level")
	eq(moved, 0.0, "the bus never moved")
	check(not ("stinger" in m), "no stinger any more")
	# Back out halfway through the next crossfade (in and out of a room): the two swap and carry on
	# from where they are, no jump in either direction.
	var boss_room := s.room_id
	for r in s.floor.rooms:
		if r.kind == "start" or (r.kind == "normal" and r.id != boss_room):
			s.enter_room(r.id, -1)
			break
	for i in 12:
		m.follow(s, 1.0 / 60.0)
	check(m._fading != null and m.current != "boss", "halfway into the floor loop")
	var before := db_to_linear(m._fading.volume_db) ** 2 + db_to_linear(m._a.volume_db) ** 2
	var boss_gain := db_to_linear(m._fading.volume_db)
	s.enter_room(boss_room, -1)
	m.follow(s, 0.0)
	eq(m.current, "boss", "back to the boss loop")
	check(absf(db_to_linear(m._a.volume_db) - boss_gain) < 0.05, "which goes on from its own gain (%.2f vs %.2f)" % [db_to_linear(m._a.volume_db), boss_gain])
	var after := db_to_linear(m._fading.volume_db) ** 2 + db_to_linear(m._a.volume_db) ** 2
	check(absf(after - before) < 0.05 and absf(after - 1.0) < 0.05, "one power across the turn (%.2f to %.2f)" % [before, after])
	m.stop()
	m.queue_free()
