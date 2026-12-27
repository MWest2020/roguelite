extends TestCase
## Lore phase 4, round 3 (docs/plans/lore-q3.md §19): behaviour, not data: the party colours read
## apart, the stems and the room loop fade into each other, Azathoth's volleys go to the heard
## spot and the beam is heard.

const Util := preload("res://tests/lib/floor_test_util.gd")


func test_party_colours_read_apart_and_skip_untinted() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var band: Dictionary = {}
	for b in pack.floor_config({})["floors"]:
		if str(b.get("id", "")) == "queue":
			band = b
	var wash := Color("#B9A4FF")
	var hues := []
	for id in ["de_developer", "de_dagon", "de_onderzoeker"]:
		var c := PartyTint.of({"id": id}, band, wash)
		hues.append(c.h)
	for i in 3:
		for j in range(i + 1, 3):
			var d := absf(hues[i] - hues[j])
			d = minf(d, 1.0 - d)
			check(d > 0.12, "parties %d and %d differ in hue (%.2f)" % [i, j, d])
	eq(PartyTint.of({"id": "boss_azathoth", "untinted": true}, band, wash), Color.WHITE, "Rack 0 keeps its own colours")
	eq(PartyTint.of({"id": "de_klant"}, band, wash), wash, "anyone else takes the band's wash")
	eq(PartyTint.of({"id": "de_developer"}, {}, wash), wash, "no party colours on other floors")


func test_stems_and_loop_fade_into_each_other() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := MusicPlayer.new()
	Engine.get_main_loop().root.add_child(m)
	m.setup(pack)
	m.stems_on(15, 0.1)
	check(m._stem_gain[0] > 0.0 and m._stem_gain[0] < 0.5, "the stems fade in (%.2f), no hard cut" % m._stem_gain[0])
	for k in 10:
		m.stems_on(15, 0.1)
	check(m._stem_gain[0] >= 0.99, "all the way in after the fade")
	m.stems_on(8, 0.1)
	check(m._stem_gain[0] > 0.5 and m._stem_gain[0] < 1.0, "a silenced piper's stem glides out (%.2f)" % m._stem_gain[0])
	m.stems_off()
	check(m._after_stems and m._loop_in == 0.0, "the room's loop will fade back in from silence")
	m._stems_fade_out(0.1)
	check(m._stem_gain[3] < 1.0 and m._stem_gain[3] > 0.0, "the stems fade out (%.2f)" % m._stem_gain[3])
	m.queue_free()


static func boss_sim(code: String) -> Array:
	var s := Util.sim(code)
	s.start_floor(15)
	for r in s.floor.rooms:
		if r.kind == "boss":
			s.enter_room(r.id, -1)
	var e := -1
	for k in s.enemies.count:
		if s.enemies.alive[k] != 0 and s.enemies.rank[k] == 2:
			e = k
	return [s, e]


func test_the_snore_volleys_fly_at_the_heard_spot() -> void:
	var r := boss_sim("AZATV001")
	var s: CoreSim = r[0]
	var e: int = r[1]
	var t: int = s.enemies.type[e]
	var ids: Array = s.enemy_defs[t].get("attackIds", [])
	var snore: Dictionary = s.enemy_defs[t]["attacks"][ids.find("azat_snore")]
	s.player_pos = Vector2(200, 420)
	s.heard_pos = Vector2(760, 440)
	var aim: Vector2 = s._lead_aim(e, s.enemy_defs[t].get("ai", {}), snore, 0.5)
	var before: int = s.eshots.count
	s._enemy_fire(e, snore, aim)
	check(s.eshots.count > before, "it fires")
	var to_heard: Vector2 = (s.heard_pos - s.enemies.pos[e]).normalized()
	for k in range(before, s.eshots.count):
		check(s.eshots.vel[k].normalized().dot(to_heard) > 0.85, "packet %d flies at the heard spot" % k)


func test_the_beam_is_heard() -> void:
	var r := boss_sim("AZATV002")
	var s: CoreSim = r[0]
	s.player_pos = Vector2(300, 430)
	s.heard_pos = Vector2(700, 430)
	s.beam_left = 1.0
	s.aim = 6
	while s.tick % 15 != 0:
		s.tick += 1
	s._update_beam()
	check(s.heard_pos.distance_to(s.player_pos) < 1.0, "a beam gives the player away")
