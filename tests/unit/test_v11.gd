extends TestCase
## v0.11 "tactical" (Mark's mail of 15 Dec 2026: "we missen het tactisch element ... binnen 1
## seconde de kamer analyseren en een plan formuleren. Wij hebben brainless shooting"; "minder
## enemies, meer eigen moves per enemy en geluidseffecten per enemy"; "De muziek mag ook
## zachter"): the colleagues' AI states (an aimed shot's windup and locked line, dashes and slams at
## any rank, the shield and its openings, the flanker, the rally, the summon's windup), the theme's
## rule that every colleague has two or three moves with a tell and a sound for each, fewer
## colleagues per room with designed squads, and the audio bus and defaults.

const F := preload("res://tests/lib/fixtures.gd")
const FLOOR := preload("res://tests/unit/test_floor.gd")
const GAME := preload("res://game/main.gd")

const COLLEAGUE := {"id": "test_colleague", "behaviour": "chase", "hp": 5000.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}


## A sim (endless, no waves) with one ordinary colleague carrying `attacks` (and `extra` fields) at
## `at`, rank 0, on floor `floor_index` (0: floor 1).
func _sim(attacks: Array, at: Vector2, extra := {}, floor_index := 0, god := true) -> CoreSim:
	var def := COLLEAGUE.duplicate(true)
	def["attacks"] = attacks
	def.merge(extra, true)
	var s := CoreSim.new({"seed": "TACTIC11", "items": [] as Array[ItemDef], "enemy_defs": [def], "wave_sizes": [0], "god_mode": god})
	s.floor_index = floor_index
	s._add_enemy(0, at)
	return s


func test_aimed_shot_winds_up_then_fires_along_its_locked_line() -> void:
	var aimed := {"kind": "shot", "windup": 0.6, "interval": 1.0, "speed": 120.0, "count": 1, "shape": "card"}
	var s := _sim([aimed], F.at(140, 0))
	var windup_tick := -1
	var fired_tick := -1
	var told := 0
	var shots_in_windup := 0
	var line_from := Vector2.ZERO
	for t in 150:
		# The player walks down once the line is locked (the first 40 % of the windup gone): the
		# shot keeps the old line.
		var move := Vector2.ZERO
		if s.enemies.mv_state[0] == EnemyPool.MV_WINDUP and s.enemies.mv_t[0] < s.enemies.mv_len[0] * 0.6 - CoreSim.DT:
			move = Vector2.DOWN
		s.step(move, -1)
		told += s.ev_tells.size()
		if windup_tick < 0 and s.enemies.mv_state[0] == EnemyPool.MV_WINDUP:
			windup_tick = t
		if s.enemies.mv_state[0] == EnemyPool.MV_WINDUP:
			shots_in_windup += s.eshots.count
		if fired_tick < 0 and s.eshots.count > 0:
			fired_tick = t
			break
	check(windup_tick >= 0, "the colleague winds up before it shoots")
	check(told >= 1, "the windup is a tell (ev_tells: the sound and the '!')")
	eq(shots_in_windup, 0, "nothing flies during the windup")
	check(fired_tick - windup_tick >= int(0.6 * CoreSim.TICKS_PER_SECOND) - 1, "the shot leaves after its 0.6 s windup (%d ticks)" % (fired_tick - windup_tick))
	check(s.eshots.count > 0, "a shot flew")
	if s.eshots.count > 0:
		var v: Vector2 = s.eshots.vel[0]
		var to_now: Vector2 = s.player_pos - s.enemies.pos[0]
		check(absf(v.angle_to(Vector2.LEFT)) < deg_to_rad(6.0), "it flies along the locked line to where the player stood (%.1f deg off)" % rad_to_deg(absf(v.angle_to(Vector2.LEFT))))
		check(absf(v.angle_to(to_now)) > deg_to_rad(10.0), "not at where the player walked to (%.1f deg apart): the line was locked" % rad_to_deg(absf(v.angle_to(to_now))))


func test_ordinary_moves_run_on_floor_one_at_any_rank() -> void:
	var dash := {"kind": "dash", "windup": 0.5, "interval": 1.0, "speed": 380.0, "time": 0.3}
	var s := _sim([dash], F.at(-220, 0))
	eq(s.enemies.rank[0], 0, "an ordinary colleague")
	var dashed := false
	var start: Vector2 = s.enemies.pos[0]
	for t in 120:
		s.step(Vector2.ZERO, -1)
		dashed = dashed or s.enemies.mv_state[0] == EnemyPool.MV_DASH
	check(dashed, "a colleague's dash runs on floor 1 (the bosses' moves still wait for floor 2)")
	check((s.enemies.pos[0] as Vector2).x > start.x + 60.0, "and carries it at the player")
	# A summoned colleague moves too.
	var s2 := _sim([dash], F.at(-220, 0))
	s2.enemies.summoned[0] = 1
	s2.enemies.rank[0] = 1
	dashed = false
	for t in 120:
		s2.step(Vector2.ZERO, -1)
		dashed = dashed or s2.enemies.mv_state[0] == EnemyPool.MV_DASH
	check(dashed, "a summoned colleague (rank 1) dashes too")


func test_shield_stops_shots_from_the_front_only() -> void:
	var shield := {"shield": {"arc": 130.0, "turn": 90.0}}
	# No attacks: the shield stays up. The player shoots right at it (aim 0).
	var s := _sim([], F.at(200, 0), shield)
	check(s.enemies.has_shield(0), "the colleague carries a shield")
	F.run(s, 10)
	check(s.shield_up(0), "it is raised")
	var hp0: float = s.enemies.hp[0]
	var blocks := 0
	for t in 120:
		s.step(Vector2.ZERO, 0)
		blocks += s.ev_shield_blocks.size()
	eq(s.enemies.hp[0], hp0, "shots from the front do nothing")
	check(blocks > 0, "they are stopped at the shield (%d)" % blocks)
	# From behind: the bearer faces left (towards a player it cannot turn to in time).
	var s2 := _sim([], F.at(200, 0), {"shield": {"arc": 130.0, "turn": 1.0}})
	s2.enemies.face[0] = Vector2.RIGHT
	var hp1: float = s2.enemies.hp[0]
	F.run(s2, 120, Vector2.ZERO, 0)
	check(s2.enemies.hp[0] < hp1, "shots in its back hurt (%.0f -> %.0f)" % [hp1, s2.enemies.hp[0]])


func test_shield_holds_against_fast_and_high_shots() -> void:
	# agy's review of #78: a horizontal shot at head height, and a fast one, are stopped too.
	var shield := {"shield": {"arc": 120.0, "turn": 1.0}}
	for speed in [300.0, 900.0]:
		for dy in [-34.0, -12.0, 0.0, 12.0]:
			var s := _sim([], F.at(200, 0), shield)
			s.enemies.face[0] = Vector2.LEFT
			var hp0: float = s.enemies.hp[0]
			var target: Vector2 = s.enemies.pos[0] + Vector2(0, dy)
			for k in 6:
				var i := s.spawn_projectile(target + Vector2(-90 - k * 20, 0), Vector2.RIGHT, 5.0, 0, -1)
				if i >= 0:
					s.proj.vel[i] = Vector2.RIGHT * speed
			F.run(s, 90)
			eq(s.enemies.hp[0], hp0, "speed %.0f, %.0f units off the middle: the shield stops it" % [speed, dy])


func test_bounced_shot_does_not_hurt_the_bearer() -> void:
	var bounce := F.item("t_bounce", [F.mod("bounce", "onHit", {"count": 3})])
	var def := COLLEAGUE.duplicate(true)
	def["attacks"] = []
	def["shield"] = {"arc": 140.0, "turn": 1.0}
	var s := CoreSim.new({"seed": "BOUNCE11", "items": [bounce] as Array[ItemDef], "enemy_defs": [def], "wave_sizes": [0], "god_mode": true})
	s._add_enemy(0, F.at(160, 0))
	s.enemies.face[0] = Vector2.LEFT
	var hp0: float = s.enemies.hp[0]
	var blocks := 0
	for t in 120:
		s.step(Vector2.ZERO, 0)
		blocks += s.ev_shield_blocks.size()
	check(blocks > 0, "shots met the shield (%d)" % blocks)
	eq(s.enemies.hp[0], hp0, "a shot that bounces off the shield never hurts its bearer")


func test_summon_at_its_max_gives_no_tell() -> void:
	var def_s := COLLEAGUE.duplicate(true)
	var def_i := COLLEAGUE.duplicate(true)
	def_i["attacks"] = []
	def_s["attacks"] = [{"kind": "summon", "windup": 0.5, "interval": 0.8, "type": 1, "count": 1, "max": 1}]
	var s := CoreSim.new({"seed": "SUMMAX11", "items": [] as Array[ItemDef], "enemy_defs": [def_s, def_i], "wave_sizes": [0], "god_mode": true})
	s._add_enemy(0, F.at(200, 0))
	s._add_enemy(1, F.at(200, 120))
	var tells := 0
	F.run(s, 1)
	for t in 240:
		s.step(Vector2.ZERO, -1)
		tells += s.ev_tells.size()
	eq(tells, 0, "a summoner whose newcomers are all there waits without a tell")


func test_shield_comes_down_for_its_own_attack() -> void:
	var aimed := {"kind": "shot", "windup": 0.8, "interval": 1.5, "speed": 100.0, "count": 1, "shape": "card", "recover": 0.5}
	var s := _sim([aimed], F.at(200, 0), {"shield": {"arc": 130.0, "turn": 90.0}})
	var hp0: float = s.enemies.hp[0]
	var down_ticks := 0
	for t in 240:
		s.step(Vector2.ZERO, 0)
		if not s.shield_up(0):
			down_ticks += 1
	check(down_ticks >= int(0.8 * CoreSim.TICKS_PER_SECOND), "the shield is down while it winds up and recovers (%d ticks)" % down_ticks)
	check(s.enemies.hp[0] < hp0, "and the shots that land then hurt (%.0f -> %.0f)" % [hp0, s.enemies.hp[0]])


func test_shield_guards_the_colleague_behind_it() -> void:
	var def_shield := COLLEAGUE.duplicate(true)
	def_shield["attacks"] = []
	def_shield["shield"] = {"arc": 140.0, "turn": 90.0}
	var def_plain := COLLEAGUE.duplicate(true)
	def_plain["attacks"] = []
	var s := CoreSim.new({"seed": "GUARD011", "items": [] as Array[ItemDef], "enemy_defs": [def_shield, def_plain], "wave_sizes": [0], "god_mode": true})
	s._add_enemy(0, F.at(150, 0))
	s._add_enemy(1, F.at(230, 0))
	var hp_behind: float = s.enemies.hp[1]
	F.run(s, 150, Vector2.ZERO, 0)
	eq(s.enemies.hp[1], hp_behind, "the colleague behind the shield takes no straight shot")
	# Explosions go round shields (a tactical answer): an explosion at the bearer hurts it.
	var hp_bearer: float = s.enemies.hp[0]
	s.explode(s.enemies.pos[0], 40.0, 10.0, 0)
	check(s.enemies.hp[0] < hp_bearer, "an explosion hurts a shield bearer")


func test_flanker_comes_from_the_side() -> void:
	var s := _sim([], F.at(320, 0), {"behaviour": "flank", "speed": 90.0})
	var widest := 0.0
	var reached := false
	for t in 600:
		# The player faces and shoots right, at the flanker.
		s.step(Vector2.ZERO, 0)
		var d: Vector2 = s.enemies.pos[0] - s.player_pos
		widest = maxf(widest, absf(d.y))
		if d.length() < CoreSim.FLANK_CLOSE:
			reached = true
			break
	check(widest > 60.0, "it swings out beside the player's line of fire (%.0f units off it)" % widest)
	check(reached, "and closes in from the side")
	# A plain chaser walks straight down the line of fire.
	var c := _sim([], F.at(320, 0), {"speed": 90.0})
	var widest_c := 0.0
	for t in 200:
		c.step(Vector2.ZERO, 0)
		widest_c = maxf(widest_c, absf((c.enemies.pos[0] as Vector2).y - c.player_pos.y))
	check(widest_c < 10.0, "a chaser does not (%.0f)" % widest_c)


func test_rally_hurries_the_colleagues_near_it() -> void:
	var rally := {"kind": "rally", "windup": 0.6, "interval": 3.0, "radius": 200.0, "time": 2.0}
	var def_r := COLLEAGUE.duplicate(true)
	def_r["attacks"] = [rally]
	var def_w := COLLEAGUE.duplicate(true)
	def_w["attacks"] = []
	def_w["speed"] = 60.0
	var s := CoreSim.new({"seed": "RALLY011", "items": [] as Array[ItemDef], "enemy_defs": [def_r, def_w], "wave_sizes": [0], "god_mode": true})
	s._add_enemy(0, F.at(300, 100))
	s._add_enemy(1, F.at(300, -20))
	s._add_enemy(1, F.at(-380, 0))
	var rallied := -1
	for t in 200:
		s.step(Vector2.ZERO, -1)
		if rallied < 0 and s.enemies.haste[1] > 0.0:
			rallied = t
			break
	check(rallied >= int(0.6 * CoreSim.TICKS_PER_SECOND) - 1, "the rally lands after its windup (tick %d)" % rallied)
	eq(s.enemies.haste[2], 0.0, "a colleague out of its radius is not hurried")
	# Hurried feet: the near one covers more ground per tick than its plain speed.
	var p0: Vector2 = s.enemies.pos[1]
	s.step(Vector2.ZERO, -1)
	var stride := (s.enemies.pos[1] as Vector2).distance_to(p0)
	check(stride > 60.0 * CoreSim.DT * 1.2, "a hurried colleague walks faster (%.2f per tick)" % stride)


func test_summon_with_a_windup() -> void:
	var def_s := COLLEAGUE.duplicate(true)
	var def_i := COLLEAGUE.duplicate(true)
	def_i["attacks"] = []
	def_s["attacks"] = [{"kind": "summon", "windup": 0.8, "interval": 1.0, "type": 1, "count": 1, "max": 2, "hp": 0.5}]
	var s := CoreSim.new({"seed": "SUMMON11", "items": [] as Array[ItemDef], "enemy_defs": [def_s, def_i], "wave_sizes": [0], "god_mode": true})
	s._add_enemy(0, F.at(200, 0))
	var windup := -1
	var called := -1
	for t in 200:
		s.step(Vector2.ZERO, -1)
		if windup < 0 and s.enemies.mv_state[0] == EnemyPool.MV_WINDUP:
			windup = t
		if called < 0 and s.enemies.alive_count() > 1:
			called = t
	check(windup >= 0 and called - windup >= int(0.8 * CoreSim.TICKS_PER_SECOND) - 1, "the newcomer arrives after the windup (windup %d, call %d)" % [windup, called])
	check(s.enemies.alive_count() <= 3, "never more than its max")


func test_bot_gets_past_a_shield() -> void:
	# The shield never makes a softlock: the bot circles it or waits for its opening.
	var pack := ThemePack.open("b_helpdesk")
	var defs: Array = []
	for d in pack.enemy_defs():
		if d.get("id") == "de_developer" or d.get("id") == "de_jurist":
			defs.append(d)
	eq(defs.size(), 2, "the theme's shield bearers")
	var s := CoreSim.new({"seed": "SHIELDBT", "items": [] as Array[ItemDef], "enemy_defs": defs, "wave_sizes": [3], "god_mode": true,
		"room_templates": pack.room_templates, "band_templates": pack.band_templates})
	var bot := SimBot.new()
	var cleared := 0
	for t in 60 * 90:
		bot.decide(s)
		s.step(bot.move, bot.aim)
		if s.exit_door >= 0:
			cleared += 1
			s.next_room()
	check(cleared >= 2, "the bot clears rooms of shield bearers (%d in 90 s)" % cleared)


func test_every_colleague_has_moves_with_tells_and_sounds() -> void:
	var pack := ThemePack.open("b_helpdesk")
	eq(pack.errors.size(), 0, "theme data has no errors: %s" % str(pack.errors))
	var n := 0
	for def in pack.enemy_defs():
		var id := str(def.get("id", ""))
		for kind in ["tell", "hit", "death"]:
			check(ResourceLoader.exists(pack.dir + "audio/sfx/%s-%s.ogg" % [id, kind]), "%s has a %s sound" % [id, kind])
		if def.get("boss", false):
			continue
		n += 1
		var attacks: Array = def.get("attacks", [])
		var moves := attacks.size()
		if str(def.get("behaviour", "chase")) in ["flank", "ranged"]:
			moves += 1
		if def.has("shield"):
			moves += 1
		if not def.get("spawner", false):
			# v0.14: a few colleagues learn one more move on the deeper floors (`from_floor`).
			check(moves >= 2 and moves <= 5, "%s has two to four moves of its own (%d)" % [id, moves])
		check(not attacks.is_empty(), "%s attacks" % id)
		for a in attacks:
			check(CoreSim.is_move_attack(a), "%s: every attack is a move with a tell" % id)
			check(float(a.get("windup", 0.0)) >= 0.4, "%s: a tell of at least 0.4 s (%.2f)" % [id, float(a.get("windup", 0.0))])
	check(n >= 20, "the ordinary colleagues (%d)" % n)
	for g in ["block", "player-hurt"]:
		check(ResourceLoader.exists(pack.dir + "audio/sfx/%s.ogg" % g), "the %s sound" % g)


func test_fewer_colleagues_and_designed_squads() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var cfg := pack.floor_config()
	# v0.15p (Mark, 21 Dec 2026: "3 de norm, 8 max"): three on floors 1-4, four on 5-8, seven at
	# floor 14, never more than eight (v0.12: 5, 7, 9).
	var limits := {0: 3, 3: 3, 7: 4, 13: 7}
	for idx in limits:
		var s: CoreSim = FLOOR.floor_sim("SQUAD%03d" % idx)
		if idx > 0:
			s.start_floor(idx)
		var biggest := 0
		var with_squad := 0
		var normal := 0
		var squads: Array = s.band.get("squads", [])
		check(not squads.is_empty(), "floor %d has squads" % (idx + 1))
		for r in s.floor.rooms:
			# A spawner room counts its De Zwam (one or two) on top: test_three_the_norm_eight_the_most.
			if r.kind != "normal" or r.elite >= 0 or r.congregation or r.layout.waves.is_empty() or r.spawners:
				continue
			normal += 1
			var wave: Array = r.layout.waves[0]
			biggest = maxi(biggest, wave.size())
			var head: Array = wave.map(func(e): return int(e[0]))
			for sq in squads:
				if head.slice(0, mini(sq.size(), head.size())) == sq.slice(0, mini(sq.size(), head.size())):
					with_squad += 1
					break
		check(normal > 0, "floor %d has normal rooms with a wave" % (idx + 1))
		check(biggest <= int(limits[idx]), "floor %d: at most %d colleagues in a room (saw %d; v0.10 had 8-20)" % [idx + 1, limits[idx], biggest])
		check(normal == 0 or with_squad * 2 >= normal, "floor %d: the rooms are built round a squad (%d of %d)" % [idx + 1, with_squad, normal])
	for band in cfg["floors"]:
		for g in band.get("elite", {}).get("groups", []):
			check((g["types"] as Array).size() <= 6, "%s: an elite group has at most six" % band.get("id"))


func test_sfx_bus_and_quieter_music() -> void:
	var b := AudioServer.get_bus_index(SfxPlayer.BUS)
	eq(b, 2, "the Sfx bus is bus 2 from the layout (never add_bus at run time)")
	eq(str(AudioServer.get_bus_send(b)), "Master", "Sfx sends into Master")
	eq(GAME.MUSIC_DEFAULT, 4, "the music starts at 4 of 10")
	check(GAME.MUSIC_DEFAULT < GAME.MUSIC_DEFAULT_V8, "quieter than before")
	var pack := ThemePack.open("b_helpdesk")
	var buses := AudioServer.bus_count
	var fx := SfxPlayer.new()
	Engine.get_main_loop().root.add_child(fx)
	fx.setup(pack)
	eq(AudioServer.bus_count, buses, "the sfx player adds no bus")
	# v0.12: plus a tell per move (<id>-tell-<kind>) and the lash.
	var moves := 0
	for def in pack.enemy_defs():
		var kinds := {}
		for a in def.get("attacks", []):
			kinds[CoreSim.tell_kind(a)] = true
		if def.has("pattern"):
			kinds["phase"] = true
		moves += kinds.size()
	eq(fx.loaded(), pack.enemy_defs().size() * 3 + moves + 14, "every type's three sounds, a tell per move and the fourteen shared ones (v0.13: swing, beam, release; v0.14: senior; v0.17: the three threat-class cues, the lock and the three releases) load")
	check(not fx.play("de_klant-tell", "tell"), "silent before the first input (browser rule)")
	fx.live = true
	check(fx.play("de_klant-tell", "tell"), "then a tell plays")
	check(not fx.play("de_klant-tell", "tell"), "the same tell does not stack within its gap")
	fx.volume = 0
	fx.apply_volume()
	check(AudioServer.is_bus_mute(b), "volume 0 mutes the Sfx bus")
	fx.volume = 7
	fx.apply_volume()
	fx.stop()
	fx.queue_free()


## v0.15p (Mark, 21 Dec 2026: "iets minder obstakels en enemies per room. Ik denk 3 de norm, 8
## max"): the norm is three, and no ordinary room starts with more than eight, in overtime too and
## with the spawners; fewer desks along the walls than v0.15o (2-4).
func test_three_the_norm_eight_the_most() -> void:
	var sizes := {}
	var most := 0
	var desks_seen := 0
	var rooms_seen := 0
	for idx in [0, 1, 2, 3, 5, 8, 13, 17, 24, 30]:
		var s: CoreSim = FLOOR.floor_sim("DENSE%03d" % idx)
		if idx > 0:
			s.start_floor(idx)
		check(s.room_max == 8, "floor %d: room_max 8 (%d)" % [idx + 1, s.room_max])
		for r in s.floor.rooms:
			if r.kind != "normal" or r.elite >= 0 or r.congregation or r.layout.waves.is_empty():
				continue
			var n: int = (r.layout.waves[0] as Array).size()
			most = maxi(most, n)
			if idx == 0 and r.layout.shape.is_empty():
				sizes[n] = sizes.get(n, 0) + 1
			if r.layout.shape.is_empty():
				rooms_seen += 1
				desks_seen += r.layout.obstacles.size() - r.layout.template_obstacles
	check(most <= 8, "no ordinary room above eight (saw %d)" % most)
	check(sizes.keys() == [3], "floor 1: three colleagues a room (%s)" % str(sizes))
	check(rooms_seen > 0, "rooms seen")
	# Desks (1-2) and screens; the screens are placed after the desks, so count both: at most a
	# few pieces per room besides the template's own furniture and the terminal.
	check(float(desks_seen) / rooms_seen <= 6.0, "few obstacles besides the template (%.1f a room)" % (float(desks_seen) / rooms_seen))
