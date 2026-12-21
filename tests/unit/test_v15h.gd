extends TestCase
## v0.15h (Mark's answer on preview music-2, 19 Dec 2026: "De sfx moet niet zo pingerig worden, werkt
## op de zenuwen"): the sounds a fight repeats most (hits, blocks, the hurt, the aimed shot's tell,
## the frees, the lash) are re-rendered softer by tools/sfx/render.py (its --check, in CI, guards
## the high band of every one of them); here the player's side: a repeated sound never starts twice
## at the same pitch, the gaps between repeats are longer, and they count in game time, so a preview
## clip (rendered slower than real time) sounds like the game.

const FLOOR := preload("res://tests/unit/test_floor.gd")


func _fx() -> SfxPlayer:
	var fx := SfxPlayer.new()
	Engine.get_main_loop().root.add_child(fx)
	fx.setup(ThemePack.open("b_helpdesk"))
	fx.live = true
	return fx


func test_repeats_vary_in_pitch_a_little() -> void:
	var seen := {}
	var last := -1.0
	for n in 64:
		var p := SfxPlayer.pitch_for(n)
		check(absf(p - 1.0) <= SfxPlayer.PITCH_SPREAD + 0.0001, "start %d stays within the spread (%.3f)" % [n, p])
		check(not is_equal_approx(p, last), "start %d is not at the pitch of the one before" % n)
		seen[snappedf(p, 0.005)] = true
		last = p
	check(seen.size() >= 12, "the pitches spread over the range (%d steps)" % seen.size())


func test_a_hit_waits_longer_and_counts_game_time() -> void:
	var fx := _fx()
	var s: CoreSim = FLOOR.floor_sim("SFX015H")
	check(int(SfxPlayer.MIN_GAP_MS["hit"]) >= 240 and int(SfxPlayer.KIND_GAP_MS["hit"]) >= 120, "hits wait longer than v0.15c (160 and 70 ms)")
	check(fx.play("de_klant-hit", "hit"), "a hit plays")
	# However long the wall clock takes, only game ticks open the gap again.
	var ticks_in_gap := int(floor(float(SfxPlayer.MIN_GAP_MS["hit"]) / (CoreSim.DT * 1000.0))) - 1
	for i in ticks_in_gap:
		fx.follow(s)
	check(not fx.play("de_klant-hit", "hit"), "still within its gap after %d ticks" % ticks_in_gap)
	for i in 3:
		fx.follow(s)
	check(fx.play("de_klant-hit", "hit"), "free again once the game time of the gap has passed")
	var a: Array = fx._players.filter(func(p: AudioStreamPlayer) -> bool: return p.playing)
	check(a.size() >= 1, "it plays on a voice")
	fx.stop()
	fx.queue_free()


func test_the_frequent_sounds_were_rendered_soft() -> void:
	var prov = JSON.parse_string(FileAccess.get_file_as_string("res://themes/b_helpdesk/audio/sfx/provenance.json"))
	check(prov is Dictionary, "provenance.json reads")
	if not prov is Dictionary:
		return
	eq(str(prov.get("version", "")), "v0.15h", "the sound effects were rendered with v0.15h's soft frequent sounds")
	var hits := 0
	for f in (prov.get("files", {}) as Dictionary):
		if str(f).ends_with("-hit.ogg"):
			hits += 1
	check(hits >= 30, "every type's hit is in it (%d)" % hits)
