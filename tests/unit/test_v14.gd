extends TestCase
## v0.14 (Mark's playtest of v0.13, 17 Dec 2026): the Super Senior transformation and its tiers,
## melee for every character (waves, the lasso's pull, the lunge), the tentacle's own strikes, the
## Local Model on the AI bill, the new weapons, Karen's yell and The Picket Line on floor 4, the
## attack lines (HR's safe space), the water coolers, and the small, brief ticker instead of the
## room banners.

const F := preload("res://tests/lib/fixtures.gd")
const FLOOR := preload("res://tests/unit/test_floor.gd")

const DUMMY := {"id": "t_dummy", "behaviour": "chase", "hp": 500.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}
const SENIOR := {"need": 3, "boss_points": 5, "shock": 150, "shock_damage": 3.0, "knock": 60, "iframes": 0.8,
	"tiers": [
		{"time": 1.0, "damage": 1.5, "fire": 1.2, "speed": 1.1, "swing": {"reach": 80, "arc": 160, "damage": 2.0, "rate": 0.9, "wave": 1, "wave_damage": 2.0}},
		{"time": 1.0, "damage": 1.8, "fire": 1.3, "speed": 1.2},
		{"time": 1.0, "damage": 2.0, "fire": 1.4, "speed": 1.2, "aura": 2.0, "aura_reach": 90},
	]}


func _sim(items: Array, defs: Array = [DUMMY], seed := "V14SEEDS", levels := {}) -> CoreSim:
	var typed: Array[ItemDef] = []
	typed.assign(items)
	return CoreSim.new({"seed": seed, "items": typed, "enemy_defs": defs, "wave_sizes": [0], "god_mode": true, "levels": levels})


func _item(d: Dictionary) -> ItemDef:
	d["id"] = d.get("id", "t_item")
	return ItemDef.from_dict(d)


func _free(s: CoreSim, n: int) -> void:
	for k in n:
		var e := s._add_enemy(0, F.at(300, -100 + k * 40))
		s.damage_enemy(e, 1.0e9, 0)
	s._process_kills()


# ---------------------------------------------------------------- the Super Senior
func test_senior_meter_fills_with_freed_colleagues_and_the_button_transforms() -> void:
	var s := _sim([], [DUMMY], "V14SENIO", {"senior": SENIOR})
	check(not s.senior_ready(), "an empty meter is not ready")
	s.step(Vector2.ZERO, -1, false, false, true)
	eq(s.senior_tier, 0, "the button does nothing on an empty meter")
	_free(s, 3)
	check(s.senior_ready(), "three freed colleagues fill a meter of three")
	var id: int = s.enemies.id[s._add_enemy(0, F.at(80, 0))]
	var hp0: float = s.enemies.hp[s.enemies.slot_of(id)]
	s.step(Vector2.ZERO, -1, false, false, false)
	s.step(Vector2.ZERO, -1, false, false, true)
	var e := s.enemies.slot_of(id)
	eq(s.ev_senior, 1, "the press transforms: tier 1")
	eq(s.senior_tier, 1, "the first transformation is SUPER SENIOR")
	eq(s.senior_meter, 0.0, "the meter is spent")
	check(s.enemies.hp[e] < hp0, "the shockwave hurts a colleague close by")
	check(s.enemies.pos[e].distance_to(s.player_pos) > 100.0, "and knocks it back")
	check(s.player_iframes > 0.5, "the transformation is untouchable for a moment")
	check(is_equal_approx(s.senior_mult("damage"), 1.5), "the tier's damage factor holds while transformed")
	# It runs out after the tier's time.
	for t in 70:
		s.step(Vector2.ZERO, -1)
	eq(s.senior_tier, 0, "after its time the transformation ends")
	check(is_equal_approx(s.senior_mult("damage"), 1.0), "and the factors go back to 1")


func test_each_transformation_reaches_the_next_tier_up_to_the_last() -> void:
	var s := _sim([], [DUMMY], "V14TIERS", {"senior": SENIOR})
	var seen := []
	for round_ in 5:
		_free(s, 3)
		s.step(Vector2.ZERO, -1, false, false, false)
		s.step(Vector2.ZERO, -1, false, false, true)
		seen.append(s.senior_tier)
		for t in 70:
			s.step(Vector2.ZERO, -1)
	eq(seen, [1, 2, 3, 3, 3], "1, 2, 3, then the last tier stays")


func test_no_meter_fill_while_transformed_and_the_aura_burns_close_colleagues() -> void:
	var s := _sim([], [DUMMY], "V14AURAS", {"senior": SENIOR})
	s.senior_count = 2
	_free(s, 3)
	s.step(Vector2.ZERO, -1, false, false, true)
	eq(s.senior_tier, 3, "tier three (an aura)")
	_free(s, 2)
	eq(s.senior_meter, 0.0, "freeing while transformed does not fill the meter")
	var e := s._add_enemy(0, F.at(60, 0))
	var hp0: float = s.enemies.hp[e]
	s.step(Vector2.ZERO, -1)
	check(s.enemies.hp[e] < hp0, "the aura burns a colleague in reach")


func test_transformed_swing_sends_crescents_and_the_promotion_letter_helps() -> void:
	var s := _sim([], [DUMMY], "V14SWING", {"senior": SENIOR})
	_free(s, 3)
	s.step(Vector2.ZERO, -1, false, false, true)
	s._add_enemy(0, F.at(60, 0))
	s.step(Vector2.ZERO, 0)
	eq(s.ev_swings.size(), 1, "transformed, a close colleague is swung at (no melee item carried)")
	check(s.blades.size() >= 1, "and the swing sends a crescent along the aim")
	var letter := _item({"id": "t_letter", "senior": {"fill": 1.5, "tier": 1, "time": 2.0}})
	var s2 := _sim([letter], [DUMMY], "V14LETTR", {"senior": SENIOR})
	_free(s2, 2)
	check(s2.senior_ready(), "the letter fills the meter half again as fast (2 x 1.5 >= 3)")
	s2.step(Vector2.ZERO, -1, false, false, true)
	eq(s2.senior_tier, 2, "and the first transformation skips a tier")
	check(s2.senior_left > 2.5, "and lasts longer")


func test_the_theme_has_five_tiers_with_names_and_looks() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var cfg: Dictionary = pack.level_config().get("senior", {})
	eq((cfg.get("tiers", []) as Array).size(), 5, "five tiers: Super Senior, 2, 3, God, God Super")
	StringTables.install("res://game/i18n/ui.csv")
	for loc in ["nl", "en"]:
		TranslationServer.set_locale(loc)
		for k in 5:
			var key := "SENIOR_TIER_%d" % (k + 1)
			check(tr(key) != key and tr(key + "_SUB") != key + "_SUB", "%s: %s has a name and a line" % [loc, key])
		check(tr("UI_SENIOR_READY") != "UI_SENIOR_READY", "%s: the meter's prompt" % loc)
	eq(tr("SENIOR_TIER_5"), "SUPER SENIOR GOD SUPER", "Mark's names")
	check(pack.count_keys("SENIOR_SHOUT_") >= 5, "the player shouts")
	# v0.15b: each character has its own look per tier (test_v15b), not the hair overlays.
	for c in pack.meta.get("characters", {}).get("list", []):
		eq((c.get("senior", {}).get("sprites", []) as Array).size(), 5, "%s has a look for each tier" % c["id"])
	check(ResourceLoader.exists(pack.dir + "audio/sfx/senior.ogg"), "and its sound")


func test_bot_presses_the_power_button_when_ready() -> void:
	var s := _sim([], [DUMMY], "V14BOTPW", {"senior": SENIOR})
	_free(s, 3)
	s._add_enemy(0, F.at(200, 0))
	s._add_enemy(0, F.at(-200, 0))
	var bot := SimBot.new()
	var used := false
	for t in 4:
		bot.decide(s)
		s.step(bot.move, bot.aim, false, false, bot.power)
		used = used or s.ev_senior > 0
	check(used, "the bot transforms when the meter is full and colleagues are about (the probe measures it)")


# ---------------------------------------------------------------- melee
func test_every_character_starts_with_a_melee_swing() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for ch in pack.meta.get("characters", {}).get("list", []):
		var swings := false
		for id in ch.get("start", []):
			var it := pack.item(str(id))
			if it != null and not it.swing.is_empty():
				swings = true
		check(swings, "%s starts with a melee swing" % ch.get("id"))
	# v0.15 the keyboard became Hank's slam: a shockwave every third (test_v15).
	eq(int(pack.item("b_vijfkilotoetsenbord").swing.get("shock", 0)), 3, "the keyboard sends a shockwave every third slam")


func test_lasso_pulls_in_and_the_umbrella_lunges() -> void:
	var lasso := _item({"id": "t_lasso", "swing": {"reach": 124.0, "arc": 40.0, "damage": 1.0, "knockback": 0.0, "deflect": 0.0, "rate": 1.0, "pull": 0.6}})
	var s := _sim([lasso])
	var e := s._add_enemy(0, F.at(110, 0))
	var d0: float = s.enemies.pos[e].distance_to(s.player_pos)
	s.step(Vector2.ZERO, 0)
	eq(s.ev_swings.size(), 1, "the lasso reaches far")
	check(s.enemies.pos[e].distance_to(s.player_pos) < d0 - 30.0, "and pulls the colleague in")
	var umbrella := _item({"id": "t_umb", "swing": {"reach": 86.0, "arc": 70.0, "damage": 1.0, "knockback": 0.0, "deflect": 1.0, "rate": 1.0, "lunge": 30.0}})
	var s2 := _sim([umbrella])
	s2._add_enemy(0, F.at(80, 0))
	var p0 := s2.player_pos
	s2.step(Vector2.ZERO, 0)
	check(s2.player_pos.x > p0.x + 20.0, "the umbrella lunges the player into the swing")


func test_every_second_cutter_swing_throws_a_crescent() -> void:
	var cutter := _item({"id": "t_cut", "swing": {"reach": 82.0, "arc": 170.0, "damage": 1.0, "knockback": 0.0, "deflect": 1.0, "rate": 0.3, "wave": 2, "wave_damage": 2.5}})
	var s := _sim([cutter])
	s._add_enemy(0, F.at(60, 0))
	var swings := 0
	var first_blades := -1
	for t in 120:
		s.step(Vector2.ZERO, 0)
		swings += s.ev_swings.size()
		if swings == 1 and first_blades < 0:
			first_blades = s.blades.size()
		if swings >= 2:
			break
	eq(first_blades, 0, "the first swing throws no crescent")
	check(s.blades.size() >= 1, "the second one does")
	var b: Array = s.blades[0]
	check(b.size() > 6 and b[4] > 0.0, "a crescent carries its own damage")


# ---------------------------------------------------------------- the tentacle strikes
func test_tentacle_strikes_a_colleague_that_is_not_winding_up() -> void:
	var arm := _item({"id": "t_arm", "lash": {"reach": 170.0, "cooldown": 1.0, "hold": 0.9, "pull": 0.7, "damage": 1.5, "auto": 2.0, "strike": 0.5, "strike_damage": 1.0}})
	var s := _sim([arm])
	var e := s._add_enemy(0, F.at(150, 0))
	var hp0: float = s.enemies.hp[e]
	var strikes := 0
	for t in 80:
		s.step(Vector2.ZERO, -1)
		for l in s.ev_lash:
			if str(l[2]) == "strike":
				strikes += 1
	check(strikes >= 2, "the arm strikes a walking colleague by itself, again and again (%d)" % strikes)
	check(s.enemies.hp[e] < hp0, "and hurts it")
	var pack := ThemePack.open("b_helpdesk")
	check(pack.item("b_tentakelarm").lash.has("strike"), "the Tentacle Arm strikes")


# ---------------------------------------------------------------- the Local Model
func test_local_model_slows_the_bill_and_halves_the_boss_boost() -> void:
	var lm := _item({"id": "t_lm", "bill": {"rate": 0.6, "boss": 0.5}})
	var a := _sim([], [DUMMY], "V14BILLS")
	var b := _sim([lm], [DUMMY], "V14BILLS")
	for s in [a, b]:
		s.token_rate = 0.01
		s.floor_cfg = {"invoice_hp": 1.0, "invoice_cap": 2.0}
		s._add_enemy(0, F.at(300, 0))
		s.doors_open = false
		for t in 60:
			s._bill()
	check(b.invoice < a.invoice * 0.65 and b.invoice > a.invoice * 0.55, "the bill grows at 60 %")
	b.invoice = a.invoice
	check(is_equal_approx(b._final_boss_hp() - 1.0, (a._final_boss_hp() - 1.0) * 0.5), "the final boss gets half the boost")


# ---------------------------------------------------------------- weapons
func test_new_weapons_and_items_validate() -> void:
	var pack := ThemePack.open("b_helpdesk")
	eq(pack.errors.size(), 0, "theme data has no errors: %s" % str(pack.errors))
	for id in ["b_bedrade_headset", "b_laptopklap", "b_lanyard_lasso", "b_papiersnijder", "b_paraplu", "b_nietpistool",
			"b_elastiekjes", "b_boemerangmok", "b_versnipperaar", "b_lokaal_model", "b_promotiebrief"]:
		var it := pack.item(id)
		check(it != null, "%s loads" % id)
		if it != null:
			check(pack.string_keys.has(it.name) and pack.string_keys.has(it.flavor), "%s has its text" % id)
	check(not pack.item("b_lokaal_model").bill.is_empty(), "the Local Model takes some off the bill")
	check(not pack.item("b_promotiebrief").senior.is_empty(), "the Promotion Letter feeds the Super Senior")
	var mods := {}
	for id in ["b_nietpistool", "b_elastiekjes", "b_boemerangmok", "b_versnipperaar"]:
		for m in pack.item(id).modules:
			mods[str(m["module"])] = true
	for m in ["spray", "bounce", "boomerang", "extra_shots"]:
		check(mods.has(m), "a new weapon fires %s" % m)


func test_spray_scatters_from_the_combat_stream() -> void:
	var gun := _item({"id": "t_gun", "modules": [{"hook": "onFire", "module": "spray", "params": {"angle": 9}}]})
	var dirs := []
	for run in 2:
		var s := _sim([gun], [DUMMY], "V14SPRAY")
		s._add_enemy(0, F.at(300, 0))
		var out := []
		for t in 60:
			s.step(Vector2.ZERO, 2)
		for i in s.proj.count:
			out.append(snappedf(s.proj.vel[i].angle(), 0.0001))
		dirs.append(out)
	eq(dirs[0], dirs[1], "the same seed sprays the same way")
	var spread := false
	for a in dirs[0]:
		if absf(a - dirs[0][0]) > 0.01:
			spread = true
	check(spread, "and the shots scatter")


# ---------------------------------------------------------------- Karen, The Picket Line, HR
func test_karen_goes_ballistic_with_her_hand_in_the_air() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var ids: Array = pack.enemy_defs().map(func(d): return d["id"])
	var karen: Dictionary = pack.enemy_defs()[ids.find("boss_klant")]
	var yell := {}
	for a in karen.get("attacks", []):
		if str(a.get("pose", "")) == "yell":
			yell = a
	check(not yell.is_empty(), "Karen has a yell")
	check(int(yell.get("volleys", 1)) >= 3 and float(yell.get("spread", 0)) >= 60.0, "three volleys in a wide cone")
	check("klant_yell" in karen["attackIds"], "by id")
	var in_pattern := 0
	for ph in karen["pattern"]["phases"]:
		if (ph["moves"] as Array).has(karen["attackIds"].find("klant_yell")):
			in_pattern += 1
	eq(in_pattern, 3, "in every phase of her fight")
	check(ResourceLoader.exists(pack.dir + "characters/boss-klant-yell.png"), "the hand-in-the-air frame exists")
	check("yell" in EnemyPose.FRAME_POSES, "and the pose swaps it in")
	check(pack.count_keys("BARK_BOSS_KLANT_KLANT_YELL_") >= 5, "she yells her lines with it")
	var pose := EnemyPose.act("yell", 0.9, Vector2.RIGHT, 10)
	check(pose["off"].y < 0.0, "the yell rises onto her toes")


func test_picket_line_is_floor_4s_other_boss() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var ids: Array = pack.enemy_defs().map(func(d): return d["id"])
	check(ids.find("boss_picket") > ids.find("de_dagon"), "a new type after the old ones (the goldens' indices stay)")
	var picket: Dictionary = pack.enemy_defs()[ids.find("boss_picket")]
	check(picket.get("boss", false) and picket.has("pattern"), "a boss with a pattern")
	check(ResourceLoader.exists(pack.dir + str(picket["sprite"])), "with a sprite")
	var data := ThemePack._read_json("res://themes/b_helpdesk/floors.json")
	for b in data["floors"]:
		if b["id"] == "marketing":
			eq(b["bosses"], ["boss_purpose", "boss_picket"], "floor 4: the Chief Purpose Officer or The Picket Line")
	var forms := {}
	for a in picket["attacks"]:
		forms[str(a.get("form", a.get("kind", "")))] = true
	check(forms.has("wall") and forms.has("dash") and forms.has("slam") and forms.has("summon"), "the banner wall, the march, the chant and the drum")
	check(pack.count_keys("BARK_BOSS_PICKET_") >= 6, "it chants slogans")
	# Over seeds, floor 4 draws both bosses.
	var seen := {}
	for k in 12:
		var s: CoreSim = FLOOR.floor_sim("PICKT%03d" % k)
		s.start_floor(3)
		seen[str(pack.enemy_defs()[s.floor.boss_type]["id"])] = true
	check(seen.has("boss_purpose") and seen.has("boss_picket"), "both bosses turn up on floor 4 (%s)" % str(seen.keys()))


func test_hr_says_it_is_a_safe_space_while_attacking() -> void:
	var pack := ThemePack.open("b_helpdesk")
	check(pack.count_keys("BARK_BOSS_HR_ATTACK_") >= 5, "HR has attack lines")
	StringTables.install("res://game/i18n/ui.csv")
	TranslationServer.set_locale("en")
	check(tr("BARK_BOSS_HR_ATTACK_0").to_lower().contains("safe space"), "'This is a safe space.'")
	# A move's tell carries who and which attack, so the game can put the line in its mouth.
	var s: CoreSim = FLOOR.floor_sim("HRSAFE01")
	var ids: Array = pack.enemy_defs().map(func(d): return d["id"])
	var e := s._add_enemy(ids.find("boss_hr"), F.at(200, 0))
	s.enemies.rank[e] = 2
	var told := []
	for t in 600:
		s.step(Vector2.ZERO, -1)
		for ev in s.ev_tells:
			told.append(ev)
		if not told.is_empty():
			break
	check(not told.is_empty(), "HR winds up a move")
	if not told.is_empty():
		eq((told[0] as Array).size(), 5, "a tell is [type, position, kind, enemy id, attack index]")
		eq(int(told[0][3]), int(s.enemies.id[e]), "with the attacker's id")


# ---------------------------------------------------------------- messages and coolers
func test_no_room_banners_only_a_brief_ticker() -> void:
	var hud := preload("res://game/hud.gd")
	check(hud.TICKER_CARD <= 2.0, "a title card is a ticker of at most two seconds")
	check(hud.TICKER_FLOOR <= 3.0, "the floor's line at most three")
	check(hud.TICKER_LINES <= 2, "at most two lines under the title")
	var cfg := ConfigFile.new()
	cfg.load("res://themes/b_helpdesk/balance.cfg")
	eq(cfg.get_value("humour", "hr_card"), false, "HR's memo card no longer drops on room entry")
	var src := FileAccess.get_file_as_string("res://game/main.gd")
	check(not src.contains('_line("ROOM_%s_"'), "an ordinary room no longer says its name")
	check(not src.contains('ROOM_CANTEEN_NAME"), tr("ROOM_CANTEEN_SUB'), "the canteen has no title card")


func test_water_coolers_tell_facts_and_jokes() -> void:
	var pack := ThemePack.open("b_helpdesk")
	check(pack.count_keys("COOLER_") >= 16, "a pool of cooler lines")
	var facts := 0
	StringTables.install("res://game/i18n/ui.csv")
	TranslationServer.set_locale("en")
	for k in pack.count_keys("COOLER_"):
		if tr("COOLER_%d" % k).begins_with("FACT:"):
			facts += 1
	check(facts >= 6 and facts < pack.count_keys("COOLER_"), "facts and jokes (%d facts)" % facts)
	check(tr("UI_USE_COOLER") != "UI_USE_COOLER", "the prompt")
