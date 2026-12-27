class_name SfxPlayer
extends Node
## v0.11 sound effects (Mark, 15 Dec 2026: "geluidseffecten per enemy"): every enemy type has a
## tell (it starts a windup: the cue to read and dodge), a hit (a player shot lands) and a death
## (it is freed), rendered by tools/sfx/render.py (our own synthesis, no samples) into the theme's
## `sfx.dir` as <enemy id>-tell.ogg, -hit.ogg and -death.ogg, plus the generic block.ogg (a shot
## stopped by a shield) and player-hurt.ogg. View only: it reads the sim's per-tick events and
## never changes it.
##
## The Sfx bus comes from default_bus_layout.tres (bus 2, into Master), never from
## AudioServer.add_bus() at run time: on the web that wired the new bus in front of Master and
## nothing reached the speakers (v0.8.1, game/music.gd). Volume 0-10 on a squared curve and mute
## live in the settings, apart from the music's.
##
## v0.12 (Mark, 15 Dec 2026: "we don't want red hints. You want the player to have to learn"):
## a tell has a sound per move, <enemy id>-tell-<kind>.ogg (kind: CoreSim.tell_kind, so dash,
## slam, shot, ring, summon, rally, bounce, phase), each a variation on the type's own voice, so
## the ear learns the move with the pose; the type's plain tell is the fallback. Plus lash.ogg
## (the tentacle arm). v0.13: swing.ogg, beam.ogg and release.ogg (the player's new powers).

const BUS := "Sfx"
const VOICES := 10
## A sound of the same key never starts twice within this many milliseconds (a fan of hits is
## one hit to the ear; a room of tells stays readable).
## v0.13 (Mark, 16 Dec 2026: "Sounds need to supplement, not be in the foreground"): longer gaps.
## v0.15h (Mark, 19 Dec 2026: "De sfx moet niet zo pingerig worden, werkt op de zenuwen"): the hits,
## blocks and the hurt, the sounds a fight repeats most, wait longer.
const MIN_GAP_MS := {"tell": 220, "hit": 240, "death": 110, "block": 300, "hurt": 400, "power": 120, "cue": 40, "lock": 140, "release": 120}
## v0.13: and across all keys of a kind (twelve colleagues taking a fan of shots are one hit to the
## ear, not twelve).
const KIND_GAP_MS := {"tell": 40, "hit": 120, "death": 60, "block": 200, "hurt": 0, "power": 0, "cue": 40, "lock": 60, "release": 50}
## v0.15h: a repeated sound never comes back at exactly the same pitch: each start is tuned a
## little up or down (at most PITCH_SPREAD), by a fixed sequence (no RNG, nothing random to seed).
const PITCH_SPREAD := 0.04
var _starts := 0
## v0.15h: the gaps count in game time (CoreSim.DT per tick, follow()), not the wall clock: the same
## in a live game and in a preview clip that renders slower than real time.
var _now_ms := 0.0
## The level differences are rendered into the files (tools/sfx/README.md): tells loudest, hits
## about 10 dB under them.
## v0.13: hits and blocks a further 3 dB under in the mix (they come in crowds).
const LEVEL_DB := {"tell": 0.0, "hit": -3.0, "death": -1.5, "block": -4.0, "hurt": 0.0, "power": 0.0, "cue": -2.0, "lock": -1.0, "release": -1.0}
## v0.17 round 4 (the sound says the threat class and the side): under every tell a cue by the
## held contour's class (CUE_OF: tell kind -> cue sound): a thrown thing, a body for a whole heart,
## something harmless; the same three for every colleague. Every sound is panned to where it
## happens on screen (the voices are AudioStreamPlayer2D, no fall-off with distance).
## Round 6: the release by class (the windup's end): a chair kicked off for a dash, a binder
## dropped for a slam, a sheet flicked for a thrown thing.
const RELEASE_OF := {"dash": "rel-dash", "bounce": "rel-dash", "slam": "rel-slam", "shot": "rel-throw", "ring": "rel-throw", "burrow": "rel-slam"}
const CUE_OF := {"shot": "cue-shot", "ring": "cue-shot", "dash": "cue-body", "slam": "cue-body", "bounce": "cue-body",
	"summon": "cue-soft", "rally": "cue-soft", "phase": "cue-soft", "burrow": "cue-body"}
## How far a sound pans at the screen's edge (times the project's 2D panning strength, 0.5).
const PAN := 1.6
## Round 9: a few keys under their kind's level (the harmless cue the quietest of the three).
const KEY_DB := {"cue-soft": -5.0}
## Round 8: ticks the type's tell voice follows its class cue; sounds waiting their turn.
const TELL_LAG := 4
var _later: Array = []
const CENTRE := Vector2(240, 135)

var volume := 5
var muted := false
var live := false
var _bus := -1
var _players: Array[AudioStreamPlayer2D] = []
var _next := 0
var _streams := {}
var _ids: Array[String] = []
var _last := {}
var _hits_taken := -1
## At most this many sounds start in one tick (a piercing shot through a crowd is a few sounds,
## not a wall of them; agy's review of #78).
const MAX_PER_TICK := 4
## v0.12 the moves with a tell sound of their own (CoreSim.tell_kind).
const TELL_KINDS: Array[String] = ["dash", "slam", "shot", "ring", "summon", "rally", "bounce", "phase", "burrow"]
var _this_tick := 0
## When each voice last started (msec), for the voice that gives way.
var _started: Array[int] = []


func setup(pack: ThemePack) -> void:
	var m: Dictionary = pack.meta.get("sfx", {})
	var dir := str(m.get("dir", "audio/sfx/"))
	for def in pack.enemy_defs():
		_ids.append(str(def.get("id", "")))
	for id in _ids:
		for kind in ["tell", "hit", "death"]:
			_load(pack, "%s-%s" % [id, kind], dir)
		for kind in TELL_KINDS:
			_load(pack, "%s-tell-%s" % [id, kind], dir)
	for g in ["block", "player-hurt", "lash", "swing", "beam", "release", "senior", "cue-body", "cue-shot", "cue-soft", "lock", "rel-dash", "rel-slam", "rel-throw"]:
		_load(pack, g, dir)
	_bus = ensure_bus()
	for k in VOICES:
		var a := AudioStreamPlayer2D.new()
		a.bus = BUS
		a.attenuation = 0.0
		a.max_distance = 100000.0
		a.panning_strength = PAN
		a.position = CENTRE
		add_child(a)
		_players.append(a)
		_started.append(0)
	apply_volume()


func _load(pack: ThemePack, key: String, dir: String) -> void:
	var path := pack.dir + dir + key + ".ogg"
	if ResourceLoader.exists(path):
		var s = load(path)
		if s is AudioStream:
			if s is AudioStreamOggVorbis:
				s.loop = false
			_streams[key] = s


## How many sounds were loaded (tests).
func loaded() -> int:
	return _streams.size()


func has_sound(key: String) -> bool:
	return _streams.has(key)


## The Sfx bus of default_bus_layout.tres; only if it is missing, added by growing the bus count
## (appends in the browser's graph too, unlike add_bus(); see game/music.gd).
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
	AudioServer.set_bus_volume_db(_bus, linear_to_db(maxf(lin, 0.0001)))


## Plays `key` (a loaded sound) unless the same key played less than its gap ago. Returns true
## when it started (tests).
func play(key: String, kind: String, at := CENTRE) -> bool:
	if not live or not _streams.has(key) or _players.is_empty():
		return false
	if _this_tick >= MAX_PER_TICK:
		return false
	var now := int(_now_ms)
	if now - int(_last.get(key, -100000)) < int(MIN_GAP_MS.get(kind, 80)):
		return false
	if now - int(_last.get("@" + kind, -100000)) < int(KIND_GAP_MS.get(kind, 0)):
		return false
	_last[key] = now
	_last["@" + kind] = now
	_this_tick += 1
	# An idle voice first; only when all ten play does the oldest started one give way.
	var a: AudioStreamPlayer2D = null
	for k in _players.size():
		var c := _players[(_next + k) % _players.size()]
		if not c.playing:
			a = c
			_next = (_next + k + 1) % _players.size()
			break
	if a == null:
		# All busy: the voice that started longest ago gives way.
		var oldest := 0
		for k in _players.size():
			if _started[k] < _started[oldest]:
				oldest = k
		a = _players[oldest]
	_started[_players.find(a)] = now
	a.stream = _streams[key]
	a.position = at
	a.volume_db = float(LEVEL_DB.get(kind, 0.0)) + float(KEY_DB.get(key, 0.0))
	a.pitch_scale = pitch_for(_starts)
	_starts += 1
	a.play()
	return true


## Called once per simulated tick by the game: the tick's tells, hits, frees, shield blocks and
## the player's hurt.
func follow(sim: CoreSim) -> void:
	if sim == null:
		return
	_this_tick = 0
	_now_ms += CoreSim.DT * 1000.0
	var still: Array = []
	for l in _later:
		l[3] = int(l[3]) - 1
		if int(l[3]) <= 0:
			play(str(l[0]), str(l[1]), l[2])
		else:
			still.append(l)
	_later = still
	# The player's hurt and the tells first: they carry information.
	if _hits_taken >= 0 and sim.hits_taken > _hits_taken:
		play("player-hurt", "hurt", _screen(sim.player_pos))
	_hits_taken = sim.hits_taken
	for ev in sim.ev_tells:
		var move := _key(int(ev[0]), "tell-" + str(ev[2]))
		var at := _screen(ev[1])
		# Round 8: the class cue leads, the type's voice follows TELL_LAG ticks later (they no
		# longer start on the same tick in the same band).
		if CUE_OF.has(str(ev[2])):
			play(str(CUE_OF[str(ev[2])]), "cue", at)
			_later.append([move if _streams.has(move) else _key(int(ev[0]), "tell"), "tell", at, TELL_LAG])
		else:
			play(move if _streams.has(move) else _key(int(ev[0]), "tell"), "tell", at)
	for ev in sim.ev_strikes:
		if RELEASE_OF.has(str(ev[2])):
			play(str(RELEASE_OF[str(ev[2])]), "release", _screen(ev[1]))
	if not sim.ev_lash.is_empty():
		play("lash", "block", _screen(sim.player_pos))
	# v0.13 the player's powers: the swing, the beam firing, the release.
	if not sim.ev_swings.is_empty():
		play("swing", "power", _screen(sim.player_pos))
	if sim.ev_beam:
		play("beam", "power", _screen(sim.player_pos))
	# v0.14 the Super Senior transformation.
	if sim.ev_senior > 0:
		play("senior", "power", _screen(sim.player_pos))
	if sim.ev_card and sim.ev_active == "release":
		play("release", "power", _screen(sim.player_pos))
	for ev in sim.ev_defeated:
		play(_key(int(ev[1]), "death"), "death", _screen(ev[0]))
	for ev in sim.ev_hits:
		play(_key(int(ev[0]), "hit"), "hit", _screen(ev[1]))
	if not sim.ev_shield_blocks.is_empty():
		play("block", "block", _screen(sim.player_pos))


## v0.15h: the pitch of the n-th start: the golden-ratio sequence over +-PITCH_SPREAD, so the
## pitches spread evenly and two starts in a row are always at least a third of the range apart
## (agy's review of #98: a sine of the golden angle let neighbours coincide).
static func pitch_for(n: int) -> float:
	return 1.0 + PITCH_SPREAD * (2.0 * fposmod(float(n) * 0.6180339887498949 + 0.5, 1.0) - 1.0)


## v0.17 a world position on the 480x270 screen (where the voice stands, for the pan).
static func _screen(world) -> Vector2:
	return GameView.to_screen(world) if world is Vector2 else CENTRE


## v0.17 the aim of a thrown thing locks (game/main.gd, the glint): a dull click from that side.
func lock_at(world: Vector2) -> void:
	play("lock", "lock", _screen(world))


func _key(t: int, kind: String) -> String:
	return "%s-%s" % [_ids[t] if t >= 0 and t < _ids.size() else "", kind]


func stop() -> void:
	for a in _players:
		a.stop()
