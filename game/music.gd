class_name MusicPlayer
extends Node
## v0.8 music (Mark, 12 Dec 2026: "iets van muziek gaan maken? ... denk aan techno-like beats?"):
## the theme's own loops (theme.json "music", rendered by tools/music/render.py: no samples, our
## own licence). The floor's loop plays; a boss room switches to the boss loop (the final bands'
## to the final one), the canteen to the calm canteen loop (v0.15k: a short equal-power crossfade
## between two loops; until v0.15j a stinger, a gap, and a muffle on a cleared room).
## Volume (0-10, a squared curve so the low steps are not too loud) and mute live in the
## settings; music starts at the first key, click or tap (browser autoplay rules: the browser
## only lets sound out after one), already on the first screen. View only: it reads the sim and
## never changes it.
##
## v0.8.1 (Mark, 13 Dec 2026: "ik hoorde geen muziek"): the Music bus comes from
## default_bus_layout.tres, never from AudioServer.add_bus() at run time. On the web (Godot 4.7.2,
## sample playback) add_bus() puts the new bus in front of Master in the browser's audio graph,
## so Master sent into Music and Music into Master: a loop with no way out to the speakers, and
## silence.
##
## v0.9 (Mark, 14 Dec 2026, #68: "elke floor moet een ander muziek. Kamers met items of canteen
## geen muziek (of anders). Floors na 8 pas de alien-sferen muziek"): every band has its own loop
## (office techno on floors 1-8, alien and spacey from floor 9; overtime floors play their band's
## loop), and theme.json "rooms" gives a room kind its own loop: the canteen keeps the canteen
## loop, an item room (kind "treasure") gets the calm supply-room loop.

const BUS := "Music"
## v0.15k (Mark, 21 Dec 2026, on polish-3: "Ik wil geen dempen na een lege kamer. Wanneer heb ik dat
## gevraagd? Zodra een lege kamer gedempt is, krijg je een verschil met de volgende kamer."): the
## music has one level. Nothing between rooms changes it: no dip or low-pass on a cleared room (v0.8
## to v0.15j), no stinger on top of a switch, no gap. Where two rooms have different loops (the
## item room, the canteen, a boss room) the old loop and the new one cross over CROSSFADE seconds at
## equal power, so the sum stays at the loops' one loudness (tools/music/render.py TARGET_LUFS).
## Only the player's own volume and mute (the settings) move the Music bus.
const CROSSFADE := 0.4

var tracks := {}
var floors := {}
var boss_track := ""
var final_track := ""
## v0.9: room kind -> loop (theme.json "rooms"; v0.8's "canteen" key still counts).
var rooms := {}
## v0.11: 4 (was 7; Mark, 15 Dec 2026: "De muziek mag ook zachter").
var volume := 4
var muted := false
var current := ""
var _a: AudioStreamPlayer
var _fading: AudioStreamPlayer = null
## v0.15k: how far the crossfade is, 0 (all old loop) to 1 (all new loop, done).
var _u := 1.0
var _bus := -1
## True once the first input started the music (before the run itself starts).
var live := false


## Loads the theme's music table: {"tracks": {name: path}, "floors": {band id: name}, "rooms":
## {room kind: name}, "boss", "final"} (paths relative to the theme folder).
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
	_bus = ensure_bus()
	# v0.15k: the layout's low-pass (the old cleared-room muffle) stays off for good.
	for i in AudioServer.get_bus_effect_count(_bus):
		if AudioServer.get_bus_effect(_bus, i) is AudioEffectLowPassFilter:
			AudioServer.set_bus_effect_enabled(_bus, i, false)
	_a = AudioStreamPlayer.new()
	_a.bus = BUS
	add_child(_a)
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


## Lore phase 4: a gain on top of the player's volume (the Hold Queue: louder as the queue number
## goes down), and the finale's silence (`silent`: the bus muted).
var extra_db := 0.0
var silent := false


func set_extra(db: float) -> void:
	if absf(db - extra_db) > 0.01:
		extra_db = db
		apply_volume()


func set_silent(on: bool) -> void:
	if on != silent:
		silent = on
		apply_volume()


func apply_volume() -> void:
	if _bus < 0:
		return
	AudioServer.set_bus_mute(_bus, muted or volume <= 0 or silent)
	var lin := pow(clampf(volume / 10.0, 0.0, 1.0), 2.0) * db_to_linear(extra_db)
	AudioServer.set_bus_volume_db(_bus, linear_to_db(maxf(lin, 0.0001)))


## The first key, click or tap (the game calls it before the run starts): the loop of where the
## player stands starts now, so the first screen has music too.
func start(sim: CoreSim) -> void:
	if _a == null or live:
		return
	live = true
	var want := track_for(sim)
	if tracks.has(want) and current.is_empty():
		_switch(want)


## Called every frame by the game once the music started: switches loops (v0.15k: nothing else).
## Lore phase 4: Azathoth's hold music as four stems in step (hold_stem1..4: lead, counter, bass,
## drone), one per piper; stems_on(mask) plays them with the stems of `mask` (bit k: stem k+1)
## audible, gliding; stems_off() goes back to the ordinary loop.
var _stems: Array[AudioStreamPlayer] = []
var _stem_gain: Array[float] = [0.0, 0.0, 0.0, 0.0]
## Each stem file is mastered to the loops' loudness on its own; in the mix it plays this much
## lower (audio/music/provenance.json mix_gain_db; the four at these gains sum to hold_queue).
const STEM_DB: Array[float] = [-2.56, -7.08, -8.14, -10.47]
var stems_live := false


func stems_on(mask: int, dt: float) -> void:
	if not tracks.has("hold_stem1"):
		return
	if _stems.is_empty():
		for k in 4:
			var pl := AudioStreamPlayer.new()
			pl.bus = BUS
			pl.stream = tracks.get("hold_stem%d" % (k + 1), null)
			add_child(pl)
			_stems.append(pl)
	if not stems_live:
		# Improvement round: the stems fade in over STEM_FADE while the room's loop fades out.
		stems_live = true
		_stems_out = false
		_drop_fading()
		# (from wherever the loop's own fade-in had got to: no bump on a quick way back in)
		_loop_out = _loop_in if _a != null and _a.playing else 0.0
		current = ""
		if not _stems[0].playing:
			for k in 4:
				_stem_gain[k] = 0.0
				_stems[k].volume_db = linear_to_db(0.0001)
				_stems[k].play()
	if _loop_out > 0.0 and _a != null:
		_loop_out = maxf(_loop_out - dt / STEM_FADE, 0.0)
		_a.volume_db = linear_to_db(maxf(_loop_out, 0.0001))
		if _loop_out <= 0.0:
			_a.stop()
	for k in 4:
		var want := 1.0 if mask & (1 << k) else 0.0
		_stem_gain[k] = move_toward(_stem_gain[k], want, dt / STEM_FADE)
		_stems[k].volume_db = STEM_DB[k] + linear_to_db(maxf(_stem_gain[k], 0.0001))


const STEM_FADE := 0.6
var _loop_out := 0.0
var _stems_out := false
var _loop_in := 1.0
var _after_stems := false


func stems_off() -> void:
	if not stems_live:
		return
	# Improvement round: the stems fade out (in follow) and the room's loop fades back in.
	stems_live = false
	_stems_out = true
	_loop_in = 0.0
	_after_stems = true


func _stems_fade_out(dt: float) -> void:
	if not _stems_out:
		return
	var any := false
	for k in 4:
		_stem_gain[k] = move_toward(_stem_gain[k], 0.0, dt / STEM_FADE)
		_stems[k].volume_db = STEM_DB[k] + linear_to_db(maxf(_stem_gain[k], 0.0001))
		any = any or _stem_gain[k] > 0.0
	if not any:
		_stems_out = false
		for pl in _stems:
			pl.stop()


func follow(sim: CoreSim, dt: float) -> void:
	if _a == null:
		return
	live = true
	if stems_live:
		return
	_stems_fade_out(dt)
	var want := track_for(sim)
	if want != current and tracks.has(want):
		# (a crossfade takes over the level, except the first loop after the stems: that one fades
		# in from silence while they fade out)
		if not _after_stems:
			_loop_in = 1.0
		_after_stems = false
		_switch(want)
	elif not _a.playing and tracks.has(want):
		# The loop stopped on its own (a loop flag lost, the browser dropped the sample): back in.
		current = ""
		_switch(want)
	if _loop_in < 1.0 and _a.playing and _fading == null:
		_loop_in = minf(_loop_in + dt / STEM_FADE, 1.0)
		_a.volume_db = linear_to_db(maxf(_loop_in, 0.0001))
	if _fading != null:
		_u = minf(_u + dt / CROSSFADE, 1.0)
		_crossfade(_u)
		if _u >= 1.0:
			_drop_fading()
			_a.volume_db = 0.0


## v0.15k: equal power, so the two loops together stay at one loudness: the old one at cos, the new
## one at sin of the way through (cos^2 + sin^2 = 1).
func _crossfade(u: float) -> void:
	if _fading != null:
		_fading.volume_db = linear_to_db(maxf(cos(u * PI * 0.5), 0.0001))
	_a.volume_db = linear_to_db(maxf(sin(u * PI * 0.5), 0.0001))


func _switch(want: String) -> void:
	if current.is_empty() or not _a.playing:
		# The first loop of the session (or nothing playing): straight in, at full level.
		_drop_fading()
		_u = 1.0
		current = want
		_a.stream = tracks[want]
		_a.volume_db = 0.0
		_a.play()
		return
	if _fading != null and _fading.stream == tracks[want]:
		# Back to the loop that is still fading out (in and out of a room): the two swap roles and
		# carry on from the gains they have now (agy's review of #101).
		var t := _a
		_a = _fading
		_fading = t
		_u = 1.0 - _u
		current = want
		_crossfade(_u)
		return
	var u := 0.0
	if _fading != null:
		# A third loop while two still cross: the quieter one goes; the louder one fades on from
		# its own gain and the new one starts where the sum stays one power.
		if _u < 0.5:
			_a.stop()
			_a.queue_free()
			u = _u
		else:
			_drop_fading()
			_fading = _a
			u = 1.0 - _u
	else:
		_fading = _a
	_u = u
	current = want
	_a = AudioStreamPlayer.new()
	_a.bus = BUS
	add_child(_a)
	_a.stream = tracks[want]
	# Its gain first, then play (agy's review: a fresh player starts at 0 dB).
	_crossfade(_u)
	_a.play()


func _drop_fading() -> void:
	if _fading != null:
		_fading.stop()
		_fading.queue_free()
		_fading = null


func stop() -> void:
	stems_off()
	_stems_out = false
	_loop_in = 1.0
	_after_stems = false
	for pl in _stems:
		pl.stop()
	_drop_fading()
	_u = 1.0
	if _a != null:
		_a.stop()
		_a.volume_db = 0.0
	current = ""
	live = false
