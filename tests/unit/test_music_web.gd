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
	check(lp >= 0, "the Music bus has the low-pass for a cleared room")
	check(lp >= 0 and not AudioServer.is_bus_effect_enabled(b, lp), "and it starts off")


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
	# Into the boss room: the loop switches after the stinger and keeps playing.
	for r in s.floor.rooms:
		if r.kind == "boss":
			s.enter_room(r.id, -1)
	for i in 60:
		m.follow(s, 1.0 / 60.0)
	eq(m.current, "boss", "the boss room switches the loop")
	check(m._a.playing, "and the new loop plays")
	# v0.15g (Mark, 19 Dec 2026: "het volume wisselt soms"): a cleared room muffles by a small dip
	# (and the top off on the desktop) that glides in, never a jump.
	var vol := AudioServer.get_bus_volume_db(b)
	m.set_muffled(true)
	eq(AudioServer.get_bus_volume_db(b), vol, "the muffle does not jump in at once")
	var last := vol
	var steps := 0
	while m.muffle < 1.0 and steps < 600:
		m.glide_muffle(1.0 / 60.0)
		var now := AudioServer.get_bus_volume_db(b)
		check(last - now < 0.25, "the dip glides (%.2f dB in one frame)" % (last - now))
		last = now
		steps += 1
	eq(m.muffle, 1.0, "the glide ends fully in")
	check(steps >= 60 and steps <= 90, "over about a second, not a frame (%d frames)" % steps)
	check(not AudioServer.is_bus_mute(b), "muffled is not muted")
	check(vol - AudioServer.get_bus_volume_db(b) <= 3.0 + 0.01, "a small dip, at most 3 dB (%.1f)" % (vol - AudioServer.get_bus_volume_db(b)))
	m.set_muffled(false)
	for i in 120:
		m.glide_muffle(1.0 / 75.0)
	eq(m.muffle, 0.0, "the glide ends fully out")
	eq(AudioServer.get_bus_volume_db(b), vol, "and back to the volume when the next fight starts")
	check(m._lowpass < 0 or not AudioServer.is_bus_effect_enabled(b, m._lowpass), "and the low-pass is off again")
	m.stop()
	m.queue_free()
