extends TestCase
## v0.8 (Mark's mails of 12 Dec 2026): the achievement framework (templates, promotions, the
## feed's counters, the real clock, the unlock items of his humour sheet), the CEO's line and the
## music table.

const F := preload("res://tests/lib/fixtures.gd")


func _item(d: Dictionary) -> ItemDef:
	var base := {"id": "x", "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR", "type": "passive", "quality": 1,
		"pools": ["chest"], "tags": []}
	base.merge(d, true)
	return ItemDef.from_dict(base)


func test_progress_index_best_and_catch_up() -> void:
	var defs := [{"id": "a", "name": "N", "desc": "D", "counter": "c", "goal": 3},
		{"id": "b", "name": "N", "desc": "D", "counter": "c", "goal": 5},
		{"id": "r", "name": "N", "desc": "D", "counter": "rec", "goal": 4}]
	var p := Progress.open(defs, "", {"every": 2, "titles": ["T0", "T1", "T2"]})
	eq(p.add("c", 3).size(), 1, "three earns a")
	eq(p.add("c", 2).size(), 1, "five earns b")
	check(p.add("rec", 3, true).is_empty(), "a record below the goal earns nothing")
	eq(p.add("rec", 4, true).size(), 1, "the record reaches it")
	check(p.add("rec", 2, true).is_empty(), "a lower value changes nothing")
	eq(p.get_count("rec"), 4, "the best stays")
	eq(p.title_key(), "T1", "three earned, every two a title: the second")
	eq(p.title_key(100), "T2", "the last title stays the last")
	# A new achievement whose counter already holds its goal is earned at once on open.
	var path := "user://test_progress_v08.cfg"
	p._path = path
	p.save()
	var q := Progress.open(defs + [{"id": "new", "name": "N", "desc": "D", "counter": "c", "goal": 4}], path)
	check(q.earned.has("new"), "caught up on open")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


func test_templates_fill() -> void:
	var pack := ThemePack.open("b_helpdesk")
	TranslationServer.set_locale("en")
	var a := {"name": "ACH_T_ENEMY_50", "name_args": ["ENEMY_DE_PRINTER"], "desc": "ACH_D_FREE_N", "desc_args": ["ENEMY_DE_PRINTER", 50]}
	eq(Progress.text(a, "name"), "Key Account: The Printer", "the name template")
	eq(Progress.text(a, "desc"), "The Printer: freed 50 times.", "the description template")
	check(pack.string_keys.has("ACH_T_CLOCK_FRIDAY_LATE"), "Vrijdagdeploy is there")


func test_clock_counters() -> void:
	var fri := {"weekday": 5, "hour": 16, "minute": 59, "month": 12, "day": 11}
	check("clock_friday_late" in AchievementFeed.clock_counters(fri), "Friday 16:59 is a Friday deploy")
	check(not "clock_friday_late" in AchievementFeed.clock_counters({"weekday": 5, "hour": 16, "minute": 57, "month": 12, "day": 11}), "16:57 is not")
	var mon := AchievementFeed.clock_counters({"weekday": 1, "hour": 8, "minute": 30, "month": 4, "day": 1})
	check("clock_monday_early" in mon and "clock_april1" in mon, "Monday 08:30 on 1 April")
	check("clock_weekend" in AchievementFeed.clock_counters({"weekday": 0, "hour": 12, "minute": 0, "month": 12, "day": 25}), "Sunday is weekend")


func test_feed_counts_a_floor_run() -> void:
	# The bot plays floor 1; the feed only reads, so the sim's digest is the same with or without it.
	var pack := ThemePack.open("b_helpdesk")
	var p := Progress.open(pack.achievements, "", pack.promotions)
	var feed := AchievementFeed.new(p, pack)
	var a: CoreSim = load("res://tests/unit/test_floor.gd").floor_sim("FEED0001")
	var b: CoreSim = load("res://tests/unit/test_floor.gd").floor_sim("FEED0001")
	feed.reset(a)
	var bot_a := SimBot.new()
	var bot_b := SimBot.new()
	for t in 6000:
		bot_a.decide(a)
		a.step(bot_a.move, bot_a.aim)
		feed.tick(a)
		if a.exit_door >= 0:
			a.next_room()
		bot_b.decide(b)
		b.step(bot_b.move, bot_b.aim)
		if b.exit_door >= 0:
			b.next_room()
	eq(a.digest(), b.digest(), "the feed never changes the sim")
	eq(p.get_count("runs_started"), 1, "one run")
	eq(p.get_count("freed_total"), a.defeated_total, "every freed colleague counted")
	check(p.get_count("shots") > 0, "shots counted")
	check(p.get_count("rooms_cleared") > 0, "rooms counted")


func test_turret_fires() -> void:
	var s := F.sim([_item({"type": "active", "active": {"effect": "turret", "seconds": 2.0, "interval": 0.3, "damage": 0.5, "charges": 1}})])
	F.add_enemy(s, F.at(150, 0))
	s.step(Vector2.ZERO, -1, false, true)
	eq(s.turrets.size(), 1, "the paper jam stands")
	var fired := 0
	for t in 60:
		s.step(Vector2.ZERO, -1)
		fired += s.proj.live
	check(fired > 0, "it throws shots")
	F.run(s, 120)
	eq(s.turrets.size(), 0, "and clears after its seconds")


func test_container_skips_the_crash() -> void:
	var rush := {"effect": "rush", "seconds": 1.0, "speed": 1.5, "fire": 2.0, "crash": 1.0, "crash_mult": 0.5, "charges": 1}
	var s := F.sim([_item({"type": "active", "active": rush}), _item({"id": "c", "movement": {"immune": 1.0}})])
	s.step(Vector2.ZERO, -1, false, true)
	F.run(s, 70, Vector2.RIGHT)
	eq(s.crash_left, 0.0, "no crash with the container")
	eq(s.tempo(), 1.0, "straight back to normal")


func test_hosts_file_saves_once_per_floor() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var s: CoreSim = load("res://tests/unit/test_floor.gd").floor_sim("HOSTS001")
	s.god_mode = false
	s.give_item(pack.item("b_hosts_bestand"))
	check(s.rules.has("hosts"), "the rule is on")
	# Walk into a neighbouring room: the start room is the last one visited.
	var start := s.room_id
	var next := -1
	for r in s.floor.rooms:
		if r.id != start and r.kind == "normal":
			next = r.id
			break
	s.enter_room(next, -1)
	s.player_hp = 1.0
	s.player_iframes = 0.0
	s._hurt_player(2.0, 0)
	check(not s.player_dead, "the hosts file catches the hit")
	s.step(Vector2.ZERO, -1)
	eq(s.room_id, start, "back in the last room")
	s.player_hp = 1.0
	s.player_iframes = 0.0
	s._hurt_player(2.0, 0)
	check(s.player_dead, "only once per floor")


func test_borrow_checker_one_item_per_room() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var s: CoreSim = load("res://tests/unit/test_floor.gd").floor_sim("BORROW01")
	s.give_item(pack.item("b_borrow_checker"))
	check(s.rules.has("borrow_once"), "the rule is on")
	s._borrowed_room = s.room_index
	var p := CoreSim.Pickup.new()
	p.kind = "pedestal"
	p.item = pack.item("b_mulder")
	p.pos = s.player_pos
	s.pickups.append(p)
	var before := s.held.size()
	s.step(Vector2.ZERO, -1)
	eq(s.held.size(), before, "a second item in the same room stays")
	check(s.ev_borrow, "and says so")


func test_ceo_line_and_music_table() -> void:
	var pack := ThemePack.open("b_helpdesk")
	TranslationServer.set_locale("en")
	eq(str(TranslationServer.translate("BOSS_TAUNT_BOSS_CEO")), "This is not improvement. Stop shiterating!", "Mark's line, verbatim")
	check(TranslationServer.translate("BOSS_TAUNT_BOSS_CEO").length() <= 56, "fits a bubble")
	check(pack.string_keys.has("BOSS_INTRO_BOSS_CEO_AGAIN"), "the title card after a CEO loss")
	var m: Dictionary = pack.meta.get("music", {})
	for name in m.get("tracks", {}):
		check(FileAccess.file_exists(pack.dir + str(m["tracks"][name])), "the %s loop exists" % name)
	for band in pack.floor_config({}).get("floors", []):
		check(m["tracks"].has(str(m["floors"].get(str(band.get("id", "")), ""))), "floor %s has a loop" % band.get("id", ""))


## The music player loads every loop and picks the floor's, the boss room's and the canteen's.
func test_music_picks_the_loop() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var m := MusicPlayer.new()
	Engine.get_main_loop().root.add_child(m)
	m.setup(pack)
	eq(m.tracks.size(), 24, "twenty-four loops load (v0.9: one per floor, boss, final, canteen, item room; v0.15e: and the alt track, ready to wire; v0.15g: the beyond set took floors 9-14; lore phase 4: the hold music and its four stems)")
	check(not ("stinger" in m), "v0.15k: no stinger between loops (Mark, 21 Dec 2026: one music level)")
	for t in m.tracks.values():
		check((t as AudioStreamOggVorbis).loop, "a loop loops")
	var s: CoreSim = load("res://tests/unit/test_floor.gd").floor_sim("MUSIC001")
	eq(m.track_for(s), "classic_helpdesk", "floor 1: the helpdesk loop")
	for r in s.floor.rooms:
		if r.kind == "boss":
			s.enter_room(r.id, -1)
			eq(m.track_for(s), "boss", "a boss room: the boss loop")
		elif r.kind == "canteen":
			s.enter_room(r.id, -1)
			eq(m.track_for(s), "canteen", "the canteen: the calm loop")
	m.volume = 0
	m.apply_volume()
	check(AudioServer.is_bus_mute(AudioServer.get_bus_index(MusicPlayer.BUS)), "volume 0 is silent")
	m.queue_free()
