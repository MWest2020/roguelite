extends TestCase
## The balance file and the text file (Mark's mail of 7 Dec 2026: "kan ik ergens in de repo de
## onelines aanpassen en game balance variabelen aanzetten? zoals damage doen on both sides?";
## docs/how-to/tweak-and-run.md): the defaults are the game's own numbers, the committed files
## are valid, a bad value falls back with a warning, and each knob reaches the Core.

const GAME := preload("res://game/main.gd")
const FLOOR := preload("res://tests/unit/test_floor.gd")
const BALANCE := "res://themes/b_helpdesk/balance.cfg"
const TEXT := "res://themes/b_helpdesk/text.json"
const TMP_CFG := "user://test_balance.cfg"
const TMP_TEXT := "user://test_text.json"


## With the defaults the Core reads exactly its own constants, so a run is unchanged.
func test_defaults_are_the_game_numbers() -> void:
	Balance.defaults().apply_core()
	eq(Tuning.player_base, StatBlock.BASE, "player base stats")
	eq(Tuning.move_speed_px, StatBlock.MOVE_SPEED_PX, "move speed")
	eq(Tuning.shot_speed_px, StatBlock.SHOT_SPEED_PX, "shot speed")
	eq(Tuning.reward_odds, FloorMap.REWARD_ODDS, "room reward odds (exactly, float for float)")
	eq(Tuning.quality_weight, LootTable.QUALITY_WEIGHT, "item quality weights")
	eq(Tuning.player_damage_mult, 1.0, "player damage factor")
	eq(Tuning.enemy_damage_mult, 1.0, "enemy damage factor")
	check(Tuning.floor_hp.is_empty() and Tuning.floor_damage.is_empty(), "no floor factors")
	for t in [Tuning.floor_speed, Tuning.floor_shot_speed, Tuning.floor_fire_rate, Tuning.floor_wave, Tuning.floor_heal]:
		check(t.is_empty(), "no tempo or heal factors per floor")
	eq(Tuning.stack_free, CoreSim.STACK_FREE, "free weapon items")
	eq(Tuning.stack_damp, CoreSim.STACK_DAMP, "weapon stacking factor")
	eq(Tuning.one_hit_kills, false, "one-hit kills off")
	eq(Balance.defaults().waves(), GAME.WAVES, "wave size")
	var defs: Array = [Fixtures.WALKER.duplicate(true), Fixtures.SHOOTER.duplicate(true)]
	var before := str(defs)
	Balance.defaults().apply_enemies(defs)
	eq(str(defs), before, "the defaults leave enemy definitions untouched")
	Tuning.reset()


## The committed file parses, names only known knobs and enemies, and every value is in range.
func test_committed_balance_file_is_valid() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var ids: Array = pack.enemies.map(func(d): return str(d["id"]))
	var b := Balance.from_file(BALANCE, ids, false)
	check(b.warnings.is_empty(), "balance.cfg: %s" % "; ".join(b.warnings))
	# Every enemy and every floor band has its line, so the file shows every knob there is.
	var listed := {}
	for entry in Balance.parse_lines(FileAccess.get_file_as_string(BALANCE)):
		listed["%s/%s" % [entry[1], entry[2]]] = true
	for id in ids:
		check(listed.has("enemy_hp/" + id) and listed.has("enemy_damage/" + id), "balance.cfg lists %s" % id)
	var bands: int = pack.floor_config().get("floors", []).size()
	for n in range(1, bands + 1):
		for sec in Balance.PER_FLOOR:
			check(listed.has("%s/floor_%d" % [sec, n]), "balance.cfg lists [%s] floor %d" % [sec, n])
	for k in Balance.KNOBS:
		check(listed.has("%s/%s" % [k[0], k[1]]), "balance.cfg lists [%s] %s" % [k[0], k[1]])
	Tuning.reset()


func test_bad_values_fall_back_with_a_warning() -> void:
	_write(TMP_CFG, "\n".join([
		"; a comment", "[player]", "damage=veel", "fire_rate=999.0", "health=8  ; three hearts and one",
		"[damage]", "enemy_damage_mult=0,5", "player_damage_mult 2",
		"[rooms]", "wave_size=10.5",
		"[enemy_hp]", "de_klant=2.0", "de_niemand=3.0",
		"[floor_hp]", "floor_3=1.5", "verdieping_4=2.0",
		"[drops]", "health=0.6", "firewall=0.6",
		"[debug]", "god_mode=1",
		"[spelr]", "health=10",
	]))
	var b := Balance.from_file(TMP_CFG, ["de_klant"], false)
	eq(Balance.from_file(TMP_CFG, ["de_klant"], false).warnings.size(), b.warnings.size(), "same file, same warnings")
	eq(b.get_value("player", "damage"), 3.5, "text instead of a number: the default")
	eq(b.get_value("player", "fire_rate"), 4.0, "out of range: the default")
	eq(b.get_value("player", "health"), 8.0, "a whole number for a decimal knob is fine")
	eq(b.get_value("damage", "enemy_damage_mult"), 0.5, "a good value is used (a Dutch comma too)")
	eq(b.get_value("rooms", "wave_size"), 12, "not a whole number: the default")
	eq(b.enemy_hp, {"de_klant": 2.0}, "only known enemies")
	eq(b.floor_hp, {3: 1.5}, "only floor_N keys")
	eq(b.get_value("drops", "health"), 0.28, "drops over 1 together: the defaults")
	eq(b.get_value("debug", "god_mode"), false, "not true or false: the default")
	eq(b.warnings.size(), 9, "one warning per problem: %s" % "; ".join(b.warnings))
	check("line 3" in b.warnings[0], "a warning names its line: %s" % b.warnings[0])
	# A byte-order mark (Notepad) in front of the first line, and a huge number for a whole knob.
	_write(TMP_CFG, "\uFEFF[rooms]\nwave_size=1e309\n[debug]\nstart_floor=4.0\n")
	var bom := Balance.from_file(TMP_CFG, [], false)
	eq(bom.get_value("debug", "start_floor"), 4, "the first section after a BOM counts; 4.0 is 4")
	eq(bom.get_value("rooms", "wave_size"), 12, "an infinite wave size: the default")
	eq(bom.warnings.size(), 1, "only the wave size warns: %s" % "; ".join(bom.warnings))
	var missing := Balance.from_file("user://no_such_balance.cfg", [], false)
	eq(missing.warnings.size(), 1, "a missing file: one warning")
	eq(missing.values, Balance.defaults().values, "a missing file: every default")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TMP_CFG))


## Balance.force_defaults (the test runner) ignores the file unless asked not to.
func test_tests_play_the_defaults() -> void:
	check(Balance.force_defaults or "--use-balance-file" in args, "the runner forces the defaults")
	_write(TMP_CFG, "[player]\ndamage=50.0\n")
	var was := Balance.force_defaults
	Balance.force_defaults = true
	eq(Balance.from_file(TMP_CFG, []).get_value("player", "damage"), 3.5, "forced: the default")
	eq(Balance.from_file(TMP_CFG, [], false).get_value("player", "damage"), 50.0, "the file when asked")
	Balance.force_defaults = was
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TMP_CFG))


## "Damage both sides": the two global factors, the floor factors and one-hit kills in the Core.
func test_damage_both_sides() -> void:
	var s := Fixtures.sim([])
	var e := Fixtures.add_enemy(s, Fixtures.at(200, 0), 1)
	var hp0: float = s.enemies.hp[e]
	Tuning.player_damage_mult = 2.0
	s.damage_enemy(e, 3.0, 0)
	eq(s.enemies.hp[e], hp0 - 6.0, "player damage x2")
	Tuning.reset()
	s.god_mode = false
	s.player_hp = 6.0
	Tuning.enemy_damage_mult = 0.5
	s._hurt_player(2.0)
	eq(s.player_hp, 5.0, "enemy damage x0.5")
	s.player_iframes = 0.0
	Tuning.floor_damage = {1: 2.0}
	s._hurt_player(2.0)
	eq(s.player_hp, 3.0, "enemy damage x0.5 x2 on floor 1")
	Tuning.reset()
	# A hit the file turns into nothing keeps the firewall too.
	s.player_iframes = 0.0
	s.player_backup = 2.0
	Tuning.enemy_damage_mult = 0.0
	s._hurt_player(2.0)
	eq(s.player_backup, 2.0, "zero damage keeps the backup hearts")
	Tuning.reset()
	Tuning.one_hit_kills = true
	check(s.damage_enemy(e, 0.1, 0), "one-hit kills: the first hit defeats")
	Tuning.reset()


func test_player_and_drop_knobs_reach_the_core() -> void:
	_write(TMP_CFG, "[player]\nhealth=10.0\ndamage=7.0\nmove_speed=200.0\n[drops]\nhealth=0.5\nfirewall=0.0\nchest=0.5\n[item_rarity]\nquality_4=100.0\n")
	var b := Balance.from_file(TMP_CFG, [], false)
	b.apply_core()
	var s := Fixtures.sim([])
	eq(s.stats.get_stat("health"), 10.0, "player health")
	eq(s.player_hp, 10.0, "the run starts with it")
	eq(s.stats.get_stat("damage"), 7.0, "player damage")
	eq(Tuning.move_speed_px, 200.0, "move speed")
	eq(Tuning.reward_odds, [["heal", 0.5], ["shield", 0.5], ["chest", 1.0]], "drops, cumulative")
	eq(Tuning.quality_weight[4], 100.0, "quality 4 weight")
	# A weight of 0: that quality is never drawn, and a pool of only that quality is empty.
	Tuning.quality_weight[1] = 0.0
	var rng := RandomNumberGenerator.new()
	var q1: Array[ItemDef] = [Fixtures.item("q1a", [], 1), Fixtures.item("q1b", [], 1)]
	check(LootTable.draw(rng, q1, "", []) == null, "only weight-0 items: nothing")
	var mixed: Array[ItemDef] = [Fixtures.item("q1", [], 1), Fixtures.item("q2", [], 2)]
	for k in 20:
		eq(LootTable.draw(rng, mixed, "", []).id, "q2", "weight 0 never drawn")
	Tuning.reset()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TMP_CFG))


## v0.7 tempo per floor: enemy speed, their shots' speed and rate, the wave size, the hearts, and
## the weapon-stacking knobs reach the Core.
func test_tempo_knobs_reach_the_core() -> void:
	_write(TMP_CFG, "[floor_speed]\nfloor_2=1.5\n[floor_shot_speed]\nfloor_2=2.0\n[floor_fire_rate]\nfloor_2=2.0\n[floor_wave]\nfloor_2=1.5\n[floor_heal]\nfloor_2=0.0\n[items]\nstack_free=1\nstack_damp=0.5\n")
	var b := Balance.from_file(TMP_CFG, [], false)
	check(b.warnings.is_empty(), "no warnings: %s" % "; ".join(b.warnings))
	var plain := FLOOR.floor_sim("TEMPO777")
	Tuning.reset()
	plain.start_floor(1)
	var speed0 := plain.speed_mult
	var wave0: int = plain.floor.rooms.filter(func(r): return r.kind == "normal" and r.elite < 0 and not r.layout.waves.is_empty())[0].layout.waves[0].size()
	# floor_sim opens the theme, which applies its (default) balance: the file's knobs go on after.
	var s := FLOOR.floor_sim("TEMPO777")
	b.apply_core()
	s.start_floor(1)
	check(is_equal_approx(s.speed_mult, speed0 * 1.5), "enemy speed x1.5 on floor 2")
	eq(s.shot_speed_mult, 2.0, "shot speed x2")
	eq(s.fire_rate_mult, 2.0, "fire rate x2")
	var wave1: int = s.floor.rooms.filter(func(r): return r.kind == "normal" and r.elite < 0 and not r.layout.waves.is_empty())[0].layout.waves[0].size()
	check(wave1 > wave0, "bigger waves on floor 2 (%d > %d)" % [wave1, wave0])
	eq(Tuning.reward_odds_on(1)[0][1], 0.0, "no hearts on floor 2")
	eq(Tuning.reward_odds_on(0), Tuning.reward_odds, "floor 1 unchanged")
	check(s.floor.rooms.all(func(r): return r.reward != "heal"), "no room on floor 2 leaves a heart")
	eq(Tuning.stack_free, 1, "stack_free")
	eq(Tuning.stack_damp, 0.5, "stack_damp")
	s.set_items(s.held)
	check(s.stack_factor == 1.0, "no weapons, no stacking loss")
	Tuning.reset()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TMP_CFG))


## Per-enemy, all-enemy and boss factors scale the definitions; the shared attack table is not
## changed for the other enemies.
func test_enemy_factors() -> void:
	var shared := {"kind": "shot", "shape": "circle", "interval": 1.6, "speed": 90.0}
	var defs: Array = [
		{"id": "a", "hp": 10.0, "contactDamage": 1.0, "attacks": [shared]},
		{"id": "b", "hp": 10.0, "contactDamage": 1.0, "attacks": [shared]},
		{"id": "boss", "boss": true, "hp": 100.0, "contactDamage": 1.0, "attacks": []},
	]
	_write(TMP_CFG, "[enemies]\nhp_mult=2.0\nboss_hp_mult=3.0\n[enemy_hp]\na=0.5\n[enemy_damage]\na=2.0\n")
	var b := Balance.from_file(TMP_CFG, ["a", "b", "boss"], false)
	b.apply_enemies(defs)
	eq(defs[0]["hp"], 10.0, "a: x2 x0.5")
	eq(defs[1]["hp"], 20.0, "b: x2")
	eq(defs[2]["hp"], 600.0, "boss: x2 x3")
	eq(defs[0]["contactDamage"], 2.0, "a: contact x2")
	eq(defs[0]["attacks"][0]["damage"], 2.0, "a: shots x2")
	check(not shared.has("damage") and not defs[1]["attacks"][0].has("damage"), "b's shots unchanged")
	# A shot carries its damage to the player.
	var s := Fixtures.sim([])
	s.god_mode = false
	s.player_hp = 6.0
	s.eshots.add(s.player_pos, Vector2.ZERO, 0, 2.0)
	s._update_enemy_shots()
	eq(s.player_hp, 4.0, "a shot of damage 2 takes 2 half-hearts")
	Tuning.reset()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TMP_CFG))


## The committed text file: every line in both languages, no key twice, no key shared with the
## game's UI table.
func test_committed_text_file_is_valid() -> void:
	var errors := []
	var keys := StringTables.install_json(TEXT, errors)
	check(errors.is_empty(), "text.json: %s" % "; ".join(errors.slice(0, 10)))
	check(keys.size() > 1000, "text.json has the theme's text (%d keys)" % keys.size())
	var ui := StringTables.install("res://game/i18n/ui.csv")
	for k in keys:
		check(not k in ui, "%s is in text.json and in ui.csv" % k)


func test_text_file_shape() -> void:
	_write(TMP_TEXT, JSON.stringify({
		"_lees_mij": ["skipped"],
		"Group": {
			"T_NAME": {"nl": "Naam", "en": "Name"},
			"T_BARK": [{"nl": "een", "en": "one"}, "beide", {"nl": "alleen nl"}],
			"T_RIVAL": [{"nl": "vraag", "en": "question", "antwoord": {"nl": "antwoord", "en": "answer"}}],
		},
		"T_BAD": 5,
	}, "", false))
	var errors := []
	var keys := StringTables.install_json(TMP_TEXT, errors)
	eq(Array(keys), ["T_NAME", "T_BARK_0", "T_BARK_1", "T_BARK_2", "T_RIVAL_0", "T_RIVAL_R0"], "keys in file order")
	eq(errors.size(), 2, "the missing en text and the number: %s" % str(errors))
	TranslationServer.set_locale("en")
	eq(String(TranslationServer.translate("T_BARK_1")), "beide", "a plain string is both languages")
	eq(String(TranslationServer.translate("T_BARK_2")), "alleen nl", "a missing language falls back")
	eq(String(TranslationServer.translate("T_RIVAL_R0")), "answer", "the reply")
	TranslationServer.set_locale("nl")
	eq(String(TranslationServer.translate("T_NAME")), "Naam", "Dutch")
	# Installing the same file again replaces it (the reload key).
	_write(TMP_TEXT, JSON.stringify({"T_NAME": {"nl": "Nieuw", "en": "New"}}))
	StringTables.install_json(TMP_TEXT, [])
	eq(String(TranslationServer.translate("T_NAME")), "Nieuw", "reloaded")
	eq(String(TranslationServer.translate("T_BARK_0")), "T_BARK_0", "the old lines are gone")
	# A broken file: an error with its line, no keys, no crash.
	_write(TMP_TEXT, "{\n  \"T_NAME\": {\"nl\": \"x\" \"en\": \"y\"}\n}")
	errors.clear()
	eq(StringTables.install_json(TMP_TEXT, errors).size(), 0, "a broken file installs nothing")
	check(errors.size() == 1 and "line 2" in str(errors[0]), "the error names the line: %s" % str(errors))
	TranslationServer.set_locale("en")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TMP_TEXT))


## The reload key (F9 in a debug build): text, enemies and balance read again, the same seed
## restarted, no error.
func test_reload_restarts_the_same_seed() -> void:
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "TWEAK001", "bot": true, "god_mode": true}
	tree.root.add_child(main)
	for f in 30:
		await tree.physics_frame
	var keys: int = main.pack.string_keys.size()
	var code: String = main.sim.rng.code
	main.reload_tweaks()
	check(main.sim.tick < 5, "a new run (tick %d)" % main.sim.tick)
	eq(main.sim.rng.code, code, "the same seed")
	eq(main.pack.string_keys.size(), keys, "the same text")
	main.queue_free()
	await tree.process_frame


func _write(p: String, text: String) -> void:
	var f := FileAccess.open(p, FileAccess.WRITE)
	f.store_string(text)
	f.close()
