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
## settings; music starts at the first key, click or tap (browser autoplay rules: the browser
## only lets sound out after one), already on the first screen. View only: it reads the sim and
## never changes it.
##
## v0.8.1 (Mark, 13 Dec 2026: "ik hoorde geen muziek"): the Music bus comes from
## default_bus_layout.tres, never from AudioServer.add_bus() at run time. On the web (Godot 4.7.2,
## sample playback) add_bus() puts the new bus in front of Master in the browser's audio graph,
## so Master sent into Music and Music into Master: a loop with no way out to the speakers, and
## silence. The browser also plays samples without bus effects, so on the web a cleared room is
## quieter (MUFFLED_WEB_DB) instead of low-passed.
##
## v0.9 (Mark, 14 Dec 2026, #68: "elke floor moet een ander muziek. Kamers met items of canteen
## geen muziek (of anders). Floors na 8 pas de alien-sferen muziek"): every band has its own loop
## (office techno on floors 1-8, alien and spacey from floor 9; overtime floors play their band's
## loop), and theme.json "rooms" gives a room kind its own loop: the canteen keeps the canteen
## loop, an item room (kind "treasure") gets the calm supply-room loop.

const BUS := "Music"
const FADE_OUT := 0.35
const START_DELAY := 0.45
## v0.15g (Mark, 19 Dec 2026: "Muziek beter, maar het volume wisselt soms"): a cleared room was a
## step of -7 dB on the web (and a 900 Hz low-pass on the desktop) at the moment the doors opened,
## and back at the next fight. Now the muffle is a small dip (MUFFLED_DB, the same everywhere) plus,
## on the desktop, a low-pass that only takes the top off (MUFFLED_HZ), and both glide in over
## MUFFLE_GLIDE seconds instead of jumping. The loops themselves have one loudness since v0.15g
## (tools/music/render.py TARGET_LUFS and its leveller).
const MUFFLED_HZ := 2400.0
const OPEN_HZ := 20000.0
const MUFFLED_DB := -2.5
const MUFFLE_GLIDE := 1.2

var tracks := {}
var floors := {}
var boss_track := ""
var final_track := ""
## v0.9: room kind -> loop (theme.json "rooms"; v0.8's "canteen" key still counts).
var rooms := {}
var stinger: AudioStream = null
## v0.11: 4 (was 7; Mark, 15 Dec 2026: "De muziek mag ook zachter").
var volume := 4
var muted := false
var current := ""
var _a: AudioStreamPlayer
var _stinger: AudioStreamPlayer
var _fading: AudioStreamPlayer = null
var _fade_left := 0.0
var _pending := ""
var _pending_left := 0.0
var _bus := -1
var _lowpass := -1
var _muffled := false
## v0.15g: how far the muffle is in, 0 (open) to 1 (muffled), gliding towards _muffled.
var muffle := 0.0
## True once the first input started the music (before the run itself starts).
var live := false


## Loads the theme's music table: {"tracks": {name: path}, "floors": {band id: name}, "rooms":
## {room kind: name}, "boss", "final", "stinger"} (paths relative to the theme folder).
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
	rooms = m.get("rooms", {}).duplicate()
	if m.has("canteen") and not rooms.has("canteen"):
		rooms["canteen"] = str(m["canteen"])
	if m.has("stinger"):
		stinger = load(pack.dir + str(m["stinger"]))
	_bus = ensure_bus()
	_lowpass = -1
	for i in AudioServer.get_bus_effect_count(_bus):
		if AudioServer.get_bus_effect(_bus, i) is AudioEffectLowPassFilter:
			_lowpass = i
	if _lowpass < 0:
		var lp := AudioEffectLowPassFilter.new()
		lp.cutoff_hz = MUFFLED_HZ
		AudioServer.add_bus_effect(_bus, lp)
		_lowpass = AudioServer.get_bus_effect_count(_bus) - 1
	AudioServer.set_bus_effect_enabled(_bus, _lowpass, false)
	muffle = 0.0
	_a = AudioStreamPlayer.new()
	_a.bus = BUS
	add_child(_a)
	_stinger = AudioStreamPlayer.new()
	_stinger.bus = BUS
	_stinger.volume_db = -4.0
	add_child(_stinger)
	apply_volume()


## The loop for where the player is: a room kind with its own loop (the canteen, an item room),
## a boss room (the final band's boss: the final loop), else the floor's band's.
func track_for(sim: CoreSim) -> String:
	if sim == null:
		return ""
	if sim.floor_mode:
		var r := sim.floor.room(sim.room_id)
		var own := str(rooms.get(r.kind, ""))
		if tracks.has(own):
			return own
		if r.kind == "boss" and not r.cleared:
			if sim.band.get("final", false) and tracks.has(final_track):
				return final_track
			if tracks.has(boss_track):
				return boss_track
	var t := str(floors.get(str(sim.band.get("id", "")), ""))
	if tracks.has(t):
		return t
	return str(floors.get("default", ""))


## The Music bus: the one default_bus_layout.tres made at start-up. Only if it is missing (a
## layout file gone) is it added here, by growing the bus count: set_bus_count appends in the
## browser's graph too, unlike add_bus() (see the top of this file).
static func ensure_bus() -> int:
	var b := AudioServer.get_bus_index(BUS)
	if b < 0:
		AudioServer.bus_count += 1
		b = AudioServer.bus_count - 1
		AudioServer.set_bus_name(b, BUS)
		AudioServer.set_bus_send(b, "Master")
	return b


func apply_volume() -> void:
	if _bus < 0:
		return
	AudioServer.set_bus_mute(_bus, muted or volume <= 0)
	var lin := pow(clampf(volume / 10.0, 0.0, 1.0), 2.0)
	AudioServer.set_bus_volume_db(_bus, linear_to_db(maxf(lin, 0.0001)) + muffled_db())


## v0.15g: the dip of the muffle as it glides (0 dB open, MUFFLED_DB in).
func muffled_db() -> float:
	return MUFFLED_DB * smoothstep(0.0, 1.0, muffle)


## The first key, click or tap (the game calls it before the run starts): the loop of where the
## player stands starts now, so the first screen has music too.
func start(sim: CoreSim) -> void:
	if _a == null or live:
		return
	live = true
	var want := track_for(sim)
	if tracks.has(want) and current.is_empty():
		_switch(want)


## A cleared room: a small dip, and on the desktop a low-pass that takes the top off; the
## browser plays samples without bus effects, so on the web it is the dip alone. Both glide
## (glide_muffle, every frame) instead of jumping (v0.15g).
func set_muffled(on: bool) -> void:
	_muffled = on


## v0.15g: moves the muffle towards where it should be, over MUFFLE_GLIDE seconds.
func glide_muffle(dt: float) -> void:
	if _bus < 0:
		return
	var want := 1.0 if _muffled else 0.0
	# Exact: move_toward lands on `want` on its last step (agy's review: is_equal_approx
	# stopped a hair short and left the desktop low-pass on).
	if muffle == want:
		return
	muffle = move_toward(muffle, want, dt / MUFFLE_GLIDE)
	if _lowpass >= 0 and _lowpass < AudioServer.get_bus_effect_count(_bus) and not OS.has_feature("web"):
		var lp := AudioServer.get_bus_effect(_bus, _lowpass) as AudioEffectLowPassFilter
		if lp != null:
			# Exponential in frequency, so the glide sounds even.
			lp.cutoff_hz = OPEN_HZ * pow(MUFFLED_HZ / OPEN_HZ, smoothstep(0.0, 1.0, muffle))
		AudioServer.set_bus_effect_enabled(_bus, _lowpass, muffle > 0.0)
	apply_volume()


## Called every frame by the game once the music started: switches loops and the muffle.
func follow(sim: CoreSim, dt: float) -> void:
	if _a == null:
		return
	live = true
	set_muffled(sim != null and sim.doors_open and not sim.player_dead)
	glide_muffle(dt)
	var want := track_for(sim)
	var heading := _pending if not _pending.is_empty() else current
	if want != heading and tracks.has(want):
		_switch(want)
	elif _pending.is_empty() and _fading == null and not _a.playing and tracks.has(want):
		# The loop stopped on its own (a loop flag lost, the browser dropped the sample): back in.
		current = ""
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
	live = false
