class_name MusicPlayer
extends Node
## v0.8 music (Mark, 12 Dec 2026: "iets van muziek gaan maken? ... denk aan techno-like beats?"):
## the theme's own loops (theme.json "music", rendered by tools/music/render.py: no samples, our
## own licence). The floor's loop plays; a boss room switches to the boss loop (the final bands'
## to the final one), the canteen to the calm canteen loop. Loops differ in tempo, so a switch
## never overlaps two beats: the old loop fades out (equal power) under a short intercom
## stinger and the new one starts on its first beat. A cleared room muffles the music (a
## low-pass on the music bus) so a fight stands out from the walk between fights.
## Volume (0-10, a squared curve so the low steps are not too loud) and mute live in the
## settings; music only starts after the first input (browser autoplay rules). View only: it
## reads the sim and never changes it.

const BUS := "Music"
const FADE_OUT := 0.35
const START_DELAY := 0.45
const MUFFLED_HZ := 900.0

var tracks := {}
var floors := {}
var boss_track := ""
var final_track := ""
var canteen_track := ""
var stinger: AudioStream = null
var volume := 7
var muted := false
var current := ""
var _a: AudioStreamPlayer
var _stinger: AudioStreamPlayer
var _fading: AudioStreamPlayer = null
var _fade_left := 0.0
var _pending := ""
var _pending_left := 0.0
var _bus := -1


## Loads the theme's music table: {"tracks": {name: path}, "floors": {band id: name}, "boss",
## "final", "canteen", "stinger"} (paths relative to the theme folder).
func setup(pack: ThemePack) -> void:
	var m: Dictionary = pack.meta.get("music", {})
	for name in m.get("tracks", {}):
		var s = load(pack.dir + str(m["tracks"][name]))
		if s is AudioStreamOggVorbis:
			s.loop = true
		if s != null:
			tracks[name] = s
	floors = m.get("floors", {})
	boss_track = str(m.get("boss", ""))
	final_track = str(m.get("final", ""))
	canteen_track = str(m.get("canteen", ""))
	if m.has("stinger"):
		stinger = load(pack.dir + str(m["stinger"]))
	_bus = AudioServer.get_bus_index(BUS)
	if _bus < 0:
		AudioServer.add_bus()
		_bus = AudioServer.bus_count - 1
		AudioServer.set_bus_name(_bus, BUS)
		AudioServer.set_bus_send(_bus, "Master")
		var lp := AudioEffectLowPassFilter.new()
		lp.cutoff_hz = MUFFLED_HZ
		AudioServer.add_bus_effect(_bus, lp)
		AudioServer.set_bus_effect_enabled(_bus, 0, false)
	_a = AudioStreamPlayer.new()
	_a.bus = BUS
	add_child(_a)
	_stinger = AudioStreamPlayer.new()
	_stinger.bus = BUS
	_stinger.volume_db = -4.0
	add_child(_stinger)
	apply_volume()


## The loop for where the player is: the canteen, a boss room (the final band's boss: the final
## loop), else the floor's.
func track_for(sim: CoreSim) -> String:
	if sim == null:
		return ""
	if sim.floor_mode:
		var r := sim.floor.room(sim.room_id)
		if r.kind == "canteen" and tracks.has(canteen_track):
			return canteen_track
		if r.kind == "boss" and not r.cleared:
			if sim.band.get("final", false) and tracks.has(final_track):
				return final_track
			if tracks.has(boss_track):
				return boss_track
	var t := str(floors.get(str(sim.band.get("id", "")), ""))
	if tracks.has(t):
		return t
	return str(floors.get("default", ""))


func apply_volume() -> void:
	if _bus < 0:
		return
	AudioServer.set_bus_mute(_bus, muted or volume <= 0)
	var lin := pow(clampf(volume / 10.0, 0.0, 1.0), 2.0)
	AudioServer.set_bus_volume_db(_bus, linear_to_db(maxf(lin, 0.0001)))


## Called every frame by the game (after the run started): switches loops and the muffle.
func follow(sim: CoreSim, dt: float) -> void:
	if _a == null:
		return
	if AudioServer.get_bus_effect_count(_bus) > 0:
		AudioServer.set_bus_effect_enabled(_bus, 0, sim != null and sim.doors_open and not sim.player_dead)
	var want := track_for(sim)
	var heading := _pending if not _pending.is_empty() else current
	if want != heading and tracks.has(want):
		_switch(want)
	if _fading != null:
		_fade_left -= dt
		var t := clampf(_fade_left / FADE_OUT, 0.0, 1.0)
		# Equal power: cos of the way through.
		_fading.volume_db = linear_to_db(maxf(cos((1.0 - t) * PI * 0.5), 0.0001))
		if _fade_left <= 0.0:
			_drop_fading()
	if not _pending.is_empty():
		_pending_left -= dt
		if _pending_left <= 0.0:
			current = _pending
			_pending = ""
			_a.stream = tracks[current]
			_a.volume_db = 0.0
			_a.play()


func _switch(want: String) -> void:
	if not _pending.is_empty():
		# A switch is already waiting for its first beat: it just goes somewhere else.
		_pending = want
		_pending_left = START_DELAY
		return
	if current.is_empty() or not _a.playing:
		# The first loop of the session (or nothing playing): straight in.
		current = want
		_a.stream = tracks[want]
		_a.play()
		return
	_drop_fading()
	_fading = _a
	_fade_left = FADE_OUT
	if stinger != null:
		_stinger.stream = stinger
		_stinger.play()
	_pending = want
	_pending_left = START_DELAY
	# The old loop fades on its own player; the new one gets a fresh one.
	_a = AudioStreamPlayer.new()
	_a.bus = BUS
	add_child(_a)


func _drop_fading() -> void:
	if _fading != null:
		_fading.stop()
		_fading.queue_free()
		_fading = null


func stop() -> void:
	_drop_fading()
	_pending = ""
	_pending_left = 0.0
	if _stinger != null:
		_stinger.stop()
	if _a != null:
		_a.stop()
	current = ""
