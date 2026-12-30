extends TestCase
## v0.15 part 2 (docs/design/v0.15 topic 1, option A, Mark's default): the Super Senior bar only
## with the legendary Twenty-Year Service Pin (placed in about 1 run in 4, so about 1 in 5 sees
## it), drawn from the run's own seeded
## "legendary" stream; the five tiers still climb, the Promotion Letter still boosts; and each
## character's own transformation per tier (Mark: "Need a different transformation for every
## sprite"), the hair untouched.

const F := preload("res://tests/lib/fixtures.gd")
const FLOOR := preload("res://tests/unit/test_floor.gd")
const PIN := "b_dienstjarenspeld"

const DUMMY := {"id": "t_dummy", "behaviour": "chase", "hp": 500.0, "speed": 0.0, "radius": 14.0, "contactDamage": 1.0,
	"hurtbox": {"radius": 20.0, "up": 36.0, "down": 16.0}}
const SENIOR := {"need": 3, "boss_points": 5, "shock": 150, "shock_damage": 3.0, "knock": 60, "iframes": 0.8, "needs_item": true,
	"tiers": [{"time": 1.0, "damage": 1.5}, {"time": 1.0, "damage": 1.6}, {"time": 1.0, "damage": 1.7},
		{"time": 1.0, "damage": 1.8}, {"time": 1.0, "damage": 2.0}]}


func _sim(items: Array, seed := "V15BSEED") -> CoreSim:
	var typed: Array[ItemDef] = []
	typed.assign(items)
	return CoreSim.new({"seed": seed, "items": typed, "enemy_defs": [DUMMY], "wave_sizes": [0], "god_mode": true,
		"levels": {"senior": SENIOR}})


func _free(s: CoreSim, n: int) -> void:
	for k in n:
		var e := s._add_enemy(0, F.at(300, -100 + k * 40))
		s.damage_enemy(e, 1.0e9, 0)
	s._process_kills()


func _press(s: CoreSim) -> void:
	s.step(Vector2.ZERO, -1, false, false, true)
	s.step(Vector2.ZERO, -1, false, false, false)


# ---------------------------------------------------------------- the Pin, a legendary item
func test_the_pin_is_a_legendary_item_in_data() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var pin := pack.item(PIN)
	check(pin != null, "the Twenty-Year Service Pin is an item file")
	eq(pin.quality, 4, "of the highest quality")
	eq(Array(pin.pools), ["legendary"], "in no pool but its own")
	eq(float(pin.senior.get("bar", 0.0)), 1.0, "it gives the run the Super Senior bar")
	check(float(pin.legendary.get("chance", 0.0)) > 0.15 and float(pin.legendary.get("chance", 0.0)) < 0.35, "a legendary chance near 1 in 4")
	eq(int(pin.legendary.get("from_floor", 0)), 2, "from floor 2 (the design: treasure rooms from floor 2)")
	check(float(pin.legendary.get("boss", 0.0)) > 0.0, "sometimes as the boss's drop")
	check(pin in pack.base_items(), "unlocked from the start")
	check(pack.level_config().get("senior", {}).get("needs_item", false), "the theme's meter needs the item")
	for key in [pin.name, pin.flavor]:
		check(key in pack.string_keys, "%s is in the text file" % key)
	check(ResourceLoader.exists(pack.dir + str(pin.visual.get("sprite", ""))), "it has its icon")
	# The schema: a legendary block goes with the one pool "legendary" and back.
	var bad := {"id": "t_bad", "theme": "B", "name": "A", "flavor": "B", "type": "passive", "quality": 4, "pools": ["chest"], "tags": [],
		"legendary": {"chance": 0.2}}
	check(not ItemSchema.validate(bad).is_empty(), "a legendary block in an ordinary pool is refused")
	bad["pools"] = ["legendary"]
	bad.erase("legendary")
	check(not ItemSchema.validate(bad).is_empty(), "the legendary pool without its block is refused")


func test_no_pool_ever_draws_the_pin() -> void:
	for k in 12:
		var s := FLOOR.floor_sim("NOPIN%03d" % k)
		for f in 4:
			if f > 0:
				s.start_floor(f)
			var pools := s.floor_pools()
			for list in pools:
				for it in list:
					check(it.id != PIN, "no offer or chest pool holds the Pin")
			for r in s.floor.rooms:
				for it in r.offer:
					check(it.id != PIN, "no weapon pedestal")
				check(r.chest_item == null or r.chest_item.id != PIN, "no chest")
				check(r.review_item == null or r.review_item.id != PIN, "no review envelope")
				check(r.npc_item == null or r.npc_item.id != PIN, "no NPC reward")
				for sh in r.shop:
					check(sh[1] == null or sh[1].id != PIN, "no canteen")


func test_the_legendary_draw_is_seeded_and_about_one_run_in_four() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var pool := pack.base_items()
	var planned := 0
	var kinds := {}
	var floors := {}
	const RUNS := 400
	for k in RUNS:
		var code := RngStreams.code_from_entropy(91000 + k)
		var s := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": [DUMMY], "wave_sizes": [0], "item_pool": pool})
		s._plan_legendaries()
		var again := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": [DUMMY], "wave_sizes": [0], "item_pool": pool})
		again._plan_legendaries()
		eq(str(_plan_text(s)), str(_plan_text(again)), "the same seed plans the same")
		if not s.legendary_plan.is_empty():
			planned += 1
			for f in s.legendary_plan:
				floors[f] = true
				for entry in s.legendary_plan[f]:
					kinds[entry[1]] = true
	var share := float(planned) / RUNS
	check(share > 0.19 and share < 0.31, "about one run in four places the Pin (%.2f)" % share)
	for f in floors:
		check(f >= 1 and f <= 3, "on floor 2, 3 or 4 (index %d)" % f)
	check(kinds.has("treasure") and kinds.has("boss"), "in a treasure room or as the boss's drop")


func _plan_text(s: CoreSim) -> String:
	var out := ""
	for f in s.legendary_plan:
		for entry in s.legendary_plan[f]:
			out += "%d:%s:%s " % [f, entry[0].id, entry[1]]
	return out


func test_the_pin_moves_no_floor_offer_or_chest() -> void:
	# Its own stream: the floors with the Pin in the pool are the floors without it.
	var pack := ThemePack.open("b_helpdesk")
	var without: Array[ItemDef] = []
	for it in pack.base_items():
		if it.id != PIN:
			without.append(it)
	for k in 6:
		var code := RngStreams.code_from_entropy(77000 + k)
		var a := FLOOR.floor_sim(code)
		var b := CoreSim.new({"seed": code, "items": [] as Array[ItemDef], "enemy_defs": pack.enemy_defs(), "wave_sizes": [12],
			"room_templates": pack.room_templates, "band_templates": pack.band_templates, "god_mode": true, "floor": true, "item_pool": without,
			"floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}), "levels": pack.level_config()})
		for f in 4:
			if f > 0:
				a.start_floor(f)
				b.start_floor(f)
			eq(a.floor.digest_text(), b.floor.digest_text(), "%s floor %d is the same with or without the Pin" % [code, f + 1])


func test_the_pin_stands_on_its_own_pedestal() -> void:
	var placed := false
	for k in 200:
		var code := RngStreams.code_from_entropy(55000 + k)
		var s := FLOOR.floor_sim(code)
		if s.legendary_plan.is_empty():
			continue
		var f: int = s.legendary_plan.keys()[0]
		var kind: String = s.legendary_plan[f][0][1]
		s.start_floor(f)
		var room: FloorMap.Room = null
		for r in s.floor.rooms:
			if r.legendary != null:
				room = r
		check(room != null, "%s: the planned floor holds the Pin" % code)
		if room == null:
			return
		eq(room.legendary.id, PIN, "the Pin")
		check(room.kind == kind or room.kind == "boss", "in the planned room")
		if room.kind != "treasure":
			continue
		s.enter_room(room.id, -1)
		var pin_p = null
		var weapons := 0
		for p in s.pickups:
			if p.kind == "pedestal":
				if p.item.id == PIN:
					pin_p = p
				else:
					weapons += 1
		check(pin_p != null and pin_p.group >= CoreSim.LEGENDARY_GROUP, "on a pedestal of its own")
		check(weapons > 0, "next to the weapons")
		# Taking it leaves the weapons.
		s.player_pos = pin_p.pos
		s.room_cleared_tick = -1
		s.step(Vector2.ZERO, -1, false, false)
		check(s.held.any(func(it): return it.id == PIN), "walking onto it takes it")
		eq(s.pickups.filter(func(p): return p.kind == "pedestal").size(), weapons, "and the weapons stay")
		check(s.senior_enabled(), "the run now has the Super Senior bar")
		placed = true
		break
	check(placed, "some seed puts the Pin in a treasure room")


# ---------------------------------------------------------------- the bar only with the Pin
func test_no_bar_without_the_pin() -> void:
	var s := _sim([])
	check(not s.senior_enabled(), "no Pin, no bar")
	_free(s, 10)
	eq(s.senior_meter, 0.0, "freed colleagues fill nothing")
	_press(s)
	eq(s.senior_tier, 0, "and the button does nothing")


func test_with_the_pin_five_tiers_climb_and_the_letter_boosts() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var pin := pack.item(PIN)
	var s := _sim([pin])
	check(s.senior_enabled(), "the Pin gives the bar")
	var seen: Array = []
	for k in 6:
		_free(s, 3)
		check(s.senior_ready(), "full after three")
		_press(s)
		seen.append(s.senior_tier)
		for t in 80:
			s.step(Vector2.ZERO, -1, false, false)
	eq(seen, [1, 2, 3, 4, 5, 5], "each transformation the next tier, the fifth stays the fifth")
	# The Promotion Letter boosts only a run with the bar.
	var letter := pack.item("b_promotiebrief")
	var alone := _sim([letter])
	check(not alone.senior_enabled(), "the letter alone gives no bar")
	var both := _sim([pin, letter])
	_free(both, 2)
	check(both.senior_ready(), "with the Pin the letter fills it half again as fast (2 x 1.5 >= 3)")


# ---------------------------------------------------------------- the four forms
func test_every_character_has_its_own_form_per_tier() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var list: Array = pack.meta.get("characters", {}).get("list", [])
	var frames := int(pack.meta["player"].get("frames", 1))
	var firsts := {}
	for c in list:
		var cfg: Dictionary = c.get("senior", {})
		var sprites: Array = cfg.get("sprites", [])
		eq(sprites.size(), 5, "%s: a strip per tier" % c["id"])
		eq((cfg.get("glow", []) as Array).size(), 5, "%s: a glow per tier" % c["id"])
		var base := pack.texture(str(c["sprite"]))
		var prev: Image = null
		for k in sprites.size():
			var t := pack.texture(str(sprites[k]))
			check(t != null, "%s tier %d exists" % [c["id"], k + 1])
			if t == null:
				continue
			check(t.get_width() % frames == 0, "%s tier %d: %d frames" % [c["id"], k + 1, frames])
			var fw := t.get_width() / frames
			var bw := base.get_width() / frames
			check(fw >= bw and (fw - bw) % 2 == 0 and t.get_height() >= base.get_height(), "%s tier %d: the body stays centred on the feet" % [c["id"], k + 1])
			var img := t.get_image()
			if prev != null:
				check(img.get_data() != prev.get_data(), "%s tier %d differs from tier %d" % [c["id"], k + 1, k])
			prev = img
			if k == 0:
				firsts[c["id"]] = img
	var ids := firsts.keys()
	for i in ids.size():
		for j in range(i + 1, ids.size()):
			check(firsts[ids[i]].get_data() != firsts[ids[j]].get_data(), "%s and %s transform differently" % [ids[i], ids[j]])
	check(not pack.meta.get("wear", {}).has("senior_1"), "no shared hair overlay any more")


func test_the_body_and_feet_stay_put_in_every_tier() -> void:
	# The base frame's feet (its bottom rows; only an effect passing in front, Hank's beard at
	# tier 5, covers some) sit at the same place: most of their pixels are unchanged.
	var pack := ThemePack.open("b_helpdesk")
	var frames := int(pack.meta["player"].get("frames", 1))
	for c in pack.meta.get("characters", {}).get("list", []):
		var base := pack.texture(str(c["sprite"])).get_image()
		var bw := base.get_width() / frames
		for rel in c.get("senior", {}).get("sprites", []):
			var t := pack.texture(str(rel)).get_image()
			var fw := t.get_width() / frames
			var ox := (fw - bw) / 2
			var oy := t.get_height() - base.get_height()
			var same := 0
			var total := 0
			for y in range(base.get_height() - 5, base.get_height()):
				for x in bw:
					var b := base.get_pixel(x, y)
					if b.a < 0.5:
						continue
					total += 1
					var o := t.get_pixel(ox + x, oy + y)
					if absf(o.r - b.r) + absf(o.g - b.g) + absf(o.b - b.b) + absf(o.a - b.a) < 0.03:
						same += 1
			check(total > 0 and float(same) / total > 0.5, "%s: the feet stay where they were (%d of %d)" % [rel, same, total])


func _pin_room(kind: String, base: int) -> Array:
	## [sim, room] for the first seed that plans the Pin in a room of `kind`, the floor started.
	for k in 300:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(base + k))
		for f in s.legendary_plan:
			if s.legendary_plan[f][0][1] != kind:
				continue
			s.start_floor(f)
			for r in s.floor.rooms:
				if r.legendary != null and r.kind == kind:
					return [s, r]
	return []


func _take(s: CoreSim, p) -> void:
	s.player_pos = p.pos
	s.room_cleared_tick = -1
	s.step(Vector2.ZERO, -1, false, false)


func test_the_pin_in_the_boss_room_after_the_boss_and_weapon_first() -> void:
	var found := _pin_room("boss", 31000)
	check(not found.is_empty(), "some seed drops the Pin in a boss room")
	if found.is_empty():
		return
	var s: CoreSim = found[0]
	var room: FloorMap.Room = found[1]
	s.enter_room(room.id, -1)
	check(not s.pickups.any(func(p): return p.kind == "pedestal"), "nothing on a pedestal before the boss")
	s.floor.room(room.id).cleared = true
	s._reward()
	var pin_p = null
	var weapon_p = null
	for p in s.pickups:
		if p.kind == "pedestal":
			if p.item.id == PIN:
				pin_p = p
			elif weapon_p == null:
				weapon_p = p
	check(pin_p != null and weapon_p != null, "after the boss: the weapons, the Pin and the way up")
	check(s.pickups.any(func(p): return p.kind == "exit"), "the exit is still there")
	check(pin_p.pos.distance_to(Vector2(480, 400)) > 60.0, "the Pin does not stand on the exit")
	_take(s, weapon_p)
	check(s.pickups.has(pin_p), "taking a weapon first leaves the Pin")
	_take(s, pin_p)
	check(s.holds(PIN), "then the Pin")


func test_the_one_item_rule_never_shuts_the_pin_and_the_bot_walks_on() -> void:
	var found := _pin_room("treasure", 47000)
	check(not found.is_empty(), "some seed puts the Pin in a treasure room")
	if found.is_empty():
		return
	var s: CoreSim = found[0]
	var room: FloorMap.Room = found[1]
	var pack := ThemePack.open("b_helpdesk")
	s.give_item(pack.item("b_borrow_checker"))
	check(s.rules.has("borrow_once"), "the one-item-per-room rule is on")
	s.enter_room(room.id, -1)
	var pin_p = null
	var weapon_p = null
	for p in s.pickups:
		if p.kind == "pedestal":
			if p.item.id == PIN:
				pin_p = p
			elif weapon_p == null:
				weapon_p = p
	_take(s, weapon_p)
	_take(s, pin_p)
	check(s.holds(PIN), "the Pin is not shut by the rule after a weapon")
	# The bot never stands forever on a pedestal the rule keeps shut: it leaves the room.
	var again := _pin_room("treasure", 47000)
	var s2: CoreSim = again[0]
	s2.give_item(pack.item("b_borrow_checker"))
	s2.enter_room(again[1].id, -1)
	var bot := SimBot.new()
	var start := s2.room_id
	for t in 60 * 30:
		bot.decide(s2)
		s2.step(bot.move, bot.aim, bot.use, false, bot.power)
		if s2.exit_door >= 0:
			break
	check(s2.exit_door >= 0 or s2.room_id != start, "the bot takes what it may and walks on")


func test_a_second_legendary_falls_back_to_the_other_room() -> void:
	var s := FLOOR.floor_sim("LEGTWO01")
	var a := ItemDef.from_dict({"id": "t_leg_a", "pools": ["legendary"], "legendary": {"chance": 1.0}})
	var b := ItemDef.from_dict({"id": "t_leg_b", "pools": ["legendary"], "legendary": {"chance": 1.0}})
	s.legendary_plan = {2: [[a, "boss"], [b, "boss"]]}
	s.start_floor(2)
	var kinds := {}
	for r in s.floor.rooms:
		if r.legendary != null:
			kinds[r.legendary.id] = r.kind
	eq(kinds, {"t_leg_a": "boss", "t_leg_b": "treasure"}, "both placed: the second in the treasure room")


func test_the_game_swaps_the_strip_per_tier_and_hides_redrawn_wear() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var tree := Engine.get_main_loop() as SceneTree
	var main = preload("res://game/main.tscn").instantiate()
	main.config = {"seed": "SWAPHANK", "controls": "mouse", "locale": "en", "no_settings": true, "character": 3}
	tree.root.add_child(main)
	await tree.physics_frame
	eq(str(main.current_character().get("id")), "sysadmin", "Hank")
	check(main.start_actives().all(func(it): return it.legendary.is_empty()), "no legendary among the start actives")
	eq(main._touch.power_ready, false, "no SENIOR button without the Pin")
	var base: String = main._player.texture.resource_path
	main.sim.give_item(pack.item(PIN))
	main.sim.senior_meter = main.sim.senior_need()
	main.sim._transform()
	main._update_wear()
	main._update_senior_look()
	check(main._player.texture.resource_path.ends_with("characters/senior/sysadmin-1.png"), "tier 1 wears Hank's own strip")
	for w in main._wear_sprites:
		if w.get_meta("wear") == "keyboard":
			check(not w.visible, "the shoulder keyboard hides: the form holds it as a staff")
	main.sim.senior_tier = 0
	main._update_wear()
	main._update_senior_look()
	eq(main._player.texture.resource_path, base, "back to the walk strip after the transformation")
	main.queue_free()
	await tree.physics_frame
