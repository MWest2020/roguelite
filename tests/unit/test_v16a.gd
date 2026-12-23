extends TestCase
## v0.16a statuses 2.0 (docs/plans/v0.16.md §5, Mark's mail of 21 Dec 2026: "status effects ...
## zoals een Monday morning (demotivation is slow), Weekend (hyped) etc. Toxic environment
## (poison effects) die gebruikt kunnen worden op enemies"; approved 23 Dec 2026): the nine new
## statuses on colleagues and on the player, stacks, cancels, zones, the new behaviours, enemy
## attacks that carry a status, item triggers and status rules.

const F := preload("res://tests/lib/fixtures.gd")

const BOSS := {"behaviour": "chase", "hp": 1000000.0, "speed": 0.0, "radius": 14.0, "contactDamage": 0.0, "boss": true}
const MOVER := {"behaviour": "chase", "hp": 1000000.0, "speed": 60.0, "radius": 10.0, "contactDamage": 0.0}


func _k(s: CoreSim, id: String) -> int:
	return s.statuses.index_of(id)


func _sim(items: Array = [], defs: Array = []) -> CoreSim:
	var typed: Array[ItemDef] = []
	typed.assign(items)
	var all: Array = [F.DUMMY, F.WALKER, F.SHOOTER, BOSS, MOVER]
	all.append_array(defs)
	return CoreSim.new({"seed": "STATUS16", "items": typed, "enemy_defs": all, "wave_sizes": [0], "god_mode": false})


func _item(id: String, extra: Dictionary) -> ItemDef:
	var d := {"id": id, "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR", "type": "passive", "quality": 1,
		"pools": ["treasure"], "tags": []}
	d.merge(extra, true)
	return ItemDef.from_dict(d)


func test_the_table_has_the_nine_new_statuses() -> void:
	var t := StatusTable.load_default()
	for id in ["monday", "weekend", "toxic", "deadline", "meeting", "cc", "ooo", "cake", "jam"]:
		var k := t.index_of(id)
		check(k >= 0, "status %s" % id)
		check(t.defs[k].get("icon", false), "%s has an icon (a shape, rule 8)" % id)
	eq(t.count(), 17, "8 + 9 statuses")
	check(t.on_player[t.index_of("monday")] == 1 and t.on_player[t.index_of("meeting")] == 0, "Monday reaches the player, a meeting does not")
	check(t.cancels[t.index_of("monday")].has(t.index_of("weekend")), "Monday cancels Weekend")
	eq(t.stack_mode[t.index_of("toxic")], StatusTable.STACK_INTENSITY, "Toxic stacks")


func test_monday_slows_a_colleague_and_its_tell() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(200, 0), 4)
	s.apply_status(e, _k(s, "monday"), 0.0, 0)
	F.run(s, 2)
	check(absf(s.enemies.tell_mult[e] - 1.4) < 0.001, "its tell takes 1.4x longer")
	var before: Vector2 = s.enemies.pos[e]
	F.run(s, 30)
	var slow := before.distance_to(s.enemies.pos[e])
	var s2 := _sim()
	var e2 := F.add_enemy(s2, F.at(200, 0), 4)
	F.run(s2, 2)
	var before2: Vector2 = s2.enemies.pos[e2]
	F.run(s2, 30)
	var plain := before2.distance_to(s2.enemies.pos[e2])
	check(slow < plain * 0.8, "Monday walks slower (%.1f vs %.1f)" % [slow, plain])


func test_monday_and_weekend_cancel_on_both_sides() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(200, 0))
	s.apply_status(e, _k(s, "weekend"), 0.0, 0)
	s.apply_status(e, _k(s, "monday"), 0.0, 0)
	check(not s.enemies.has_status(e, _k(s, "weekend")) and not s.enemies.has_status(e, _k(s, "monday")), "on a colleague both go")
	s.apply_player_status(_k(s, "weekend"))
	check(s.player_status_left("weekend") > 0.0, "Weekend on you")
	s.apply_player_status(_k(s, "monday"))
	eq(s.player_status_left("weekend"), 0.0, "Monday takes Weekend away")
	eq(s.player_status_left("monday"), 0.0, "and does not land itself")


func test_toxic_stacks_and_leaves_a_cloud_when_freed() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(200, 0), 1)
	var k := _k(s, "toxic")
	for n in 7:
		s.apply_status(e, k, 0.0, 0)
	eq(int(s.enemies.stacks[k * EnemyPool.MAX + e]), 5, "at most five stacks")
	var hp0: float = s.enemies.hp[e]
	F.run(s, 30)
	check(s.enemies.alive[e] == 0 or s.enemies.hp[e] < hp0, "Toxic hurts over time")
	# A walker (30 hp) with toxic, freed by a hit, leaves a cloud that poisons the one next to it.
	var s2 := _sim()
	var a := F.add_enemy(s2, F.at(200, 0), 1)
	var b := F.add_enemy(s2, F.at(220, 0), 0)
	s2.apply_status(a, k, 0.0, 0)
	s2.damage_enemy(a, 1000.0, 0)
	eq(s2.zones.size(), 1, "a toxic colleague freed leaves a cloud")
	F.run(s2, 3)
	check(s2.enemies.count > 0 and s2.enemies.has_status(0, k), "the cloud poisons the colleague standing in it")
	F.run(s2, 200)
	eq(s2.zones.size(), 0, "the cloud is gone after its seconds")


func test_zones_merge_above_the_cap() -> void:
	var s := _sim()
	for n in CoreSim.MAX_ZONES + 5:
		s.add_zone(F.at(n * 10, 0), 40.0, 3.0, 1.0, _k(s, "toxic"))
	eq(s.zones.size(), CoreSim.MAX_ZONES, "at most 16 zones")
	eq(s.merged_zones, 5, "the rest merged")


func test_player_statuses_change_the_player() -> void:
	var s := _sim()
	s.apply_player_status(_k(s, "monday"))
	F.run(s, 1)
	check(absf(s.p_move - 0.8) < 0.001 and absf(s.p_fire - 0.85) < 0.001, "Monday: move x0.8, fire x0.85")
	s._coffee()
	eq(s.player_status_left("monday"), 0.0, "coffee clears Monday")
	var wk := _k(s, "weekend")
	for n in 4:
		s.apply_player_status(wk)
	eq(int(s.p_stacks[wk]), 3, "Weekend stacks to three")
	F.run(s, 1)
	check(absf(s.p_move - 1.6) < 0.001, "three stacks: move x1.6 (%.3f)" % s.p_move)
	check(absf(s.p_taken - 1.15) < 0.001, "damage taken x1.15 once, not per stack")
	var hp0 := s.player_hp
	s._hurt_player(2.0)
	check(absf((hp0 - s.player_hp) - 2.3) < 0.001, "a hit of 2 takes 2.3 (%.2f)" % (hp0 - s.player_hp))


func test_toxic_cloud_hurts_the_player_half_a_heart_every_four_seconds() -> void:
	var s := _sim()
	var hp0 := s.player_hp
	s.add_zone(s.player_pos, 40.0, 20.0, 1.0, _k(s, "toxic"), 1, false, 1)
	F.run(s, 60 * 9)
	eq(hp0 - s.player_hp, 2.0, "two half-hearts in 9 s")
	var mask := _item("t_mask", {"statusMods": {"immune": ["toxic"]}})
	var s2 := _sim([mask])
	var hp1 := s2.player_hp
	s2.add_zone(s2.player_pos, 40.0, 20.0, 1.0, _k(s2, "toxic"), 1, false, 1)
	F.run(s2, 60 * 9)
	eq(s2.player_hp, hp1, "the Dust Mask: Toxic never lands on you")


func test_meeting_roots_and_then_cannot_come_back_at_once() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(200, 0), 4)
	var k := _k(s, "meeting")
	s.apply_status(e, k, 0.0, 0)
	var p0: Vector2 = s.enemies.pos[e]
	F.run(s, 30)
	eq(s.enemies.pos[e], p0, "rooted: it does not move")
	check(s.enemies.quiet[e] == 1, "it starts no attack")
	F.run(s, 60)
	check(not s.enemies.has_status(e, k), "the meeting ends after 1.2 s")
	s.apply_status(e, k, 0.0, 0)
	check(not s.enemies.has_status(e, k), "3 s immune afterwards (no chain-locking)")


func test_out_of_office_and_cake_spare_bosses_and_end_on_hits() -> void:
	var s := _sim()
	var boss := F.add_enemy(s, F.at(200, 0), 3)
	s.apply_status(boss, _k(s, "ooo"), 0.0, 0)
	s.apply_status(boss, _k(s, "cake"), 0.0, 0)
	check(not s.enemies.has_status(boss, _k(s, "ooo")) and not s.enemies.has_status(boss, _k(s, "cake")), "bosses are immune to both")
	var e := F.add_enemy(s, F.at(-200, 0), 0)
	var ooo := _k(s, "ooo")
	s.apply_status(e, ooo, 0.0, 0)
	s.damage_enemy(e, 1.0, 0)
	check(s.enemies.has_status(e, ooo), "a hit inside the 0.3 s grace keeps it out of office")
	F.run(s, 30)
	s.damage_enemy(e, 1.0, 0)
	check(not s.enemies.has_status(e, ooo), "a hit after it ends it")
	var cake := _k(s, "cake")
	s.apply_status(e, cake, 0.0, 0)
	for n in 2:
		s.damage_enemy(e, 1.0, 0)
	check(s.enemies.has_status(e, cake), "two hits: still at the cake")
	s.damage_enemy(e, 1.0, 0)
	check(not s.enemies.has_status(e, cake), "the third ends it")


func test_a_lured_colleague_walks_to_the_cake() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(-150, 0), 4)
	var cake := _k(s, "cake")
	s.add_zone(F.at(-150, 120), 60.0, 3.0, 0.5, cake, 1, true)
	s.apply_status(e, cake, 3.0, 0)
	var d0: float = s.enemies.pos[e].distance_to(F.at(-150, 120))
	F.run(s, 60)
	check(s.enemies.pos[e].distance_to(F.at(-150, 120)) < d0 - 20.0, "it walks to the cake, not to the player")


func test_paper_jam_fails_about_sixty_percent_of_attacks() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(200, 0), 2)
	var jam := _k(s, "jam")
	var failed := 0
	for n in 400:
		s.enemies.status[jam * EnemyPool.MAX + e] = 5.0
		s.ev_jams.clear()
		s._enemy_fire(e, {"count": 1, "speed": 90.0}, Vector2.LEFT)
		failed += s.ev_jams.size()
	check(failed > 200 and failed < 280, "about 60 %% jam (%d of 400)" % failed)


func test_cc_hit_jumps_once_to_the_nearest_other_cc() -> void:
	var s := _sim()
	var a := F.add_enemy(s, F.at(200, 0))
	var b := F.add_enemy(s, F.at(260, 0))
	var c := F.add_enemy(s, F.at(-200, 0))
	var cc := _k(s, "cc")
	for e in [a, b, c]:
		s.apply_status(e, cc, 0.0, 0)
	var hb: float = s.enemies.hp[b]
	var hc: float = s.enemies.hp[c]
	s.damage_enemy(a, 100.0, 0)
	check(hb - s.enemies.hp[b] > 30.0 and hb - s.enemies.hp[b] < 40.0, "the nearest CC'd takes 30 %% (x1.2 marked): %.1f" % (hb - s.enemies.hp[b]))
	eq(s.enemies.hp[c], hc, "one jump, not a chain, and only within 160")


func test_triggers_on_items() -> void:
	var shirt := _item("t_shirt", {"triggers": [{"on": "room_clear", "status": "weekend", "seconds": 6.0}]})
	var s := _sim([shirt])
	F.add_enemy(s, F.at(200, 0), 1)
	s.damage_enemy(0, 1000.0, 0)
	F.run(s, 3)
	check(s.player_status_left("weekend") > 5.0, "the Loud Shirt: a cleared room gives Weekend")
	var band := _item("t_band", {"triggers": [{"on": "below_health", "hearts": 2.0, "status": "deadline"}]})
	var s2 := _sim([band])
	F.run(s2, 2)
	eq(s2.player_status_left("deadline"), 0.0, "full health: no panic")
	s2.player_hp = 3.0
	F.run(s2, 40)
	check(s2.player_status_left("deadline") > 0.0, "below two hearts: Deadline Panic")
	var slippers := _item("t_slip", {"triggers": [{"on": "proximity", "radius": 30.0, "status": "ooo"}]})
	var s3 := _sim([slippers])
	var e := F.add_enemy(s3, s3.player_pos + Vector2(20, 0))
	F.run(s3, 2)
	check(s3.enemies.has_status(e, _k(s3, "ooo")), "the Slippers: a colleague close by goes out of office")
	var lanyard := _item("t_lan", {"triggers": [{"on": "first_hit", "status": "cc"}]})
	var s4 := _sim([lanyard])
	var f := F.add_enemy(s4, F.at(200, 0))
	s4.damage_enemy(f, 1.0, 0)
	check(s4.enemies.has_status(f, _k(s4, "cc")), "the Lanyard of Badges: the first hit puts it in the CC")
	var week := _item("t_week", {"triggers": [{"on": "streak", "count": 3, "window": 3.0, "status": "weekend"}],
		"statusMods": {"selfTime": {"weekend": 1.5}}})
	var s5 := _sim([week])
	for n in 3:
		var w := F.add_enemy(s5, F.at(200 + n * 30, 0), 1)
		s5.damage_enemy(w, 1000.0, 0)
		F.run(s5, 10)
	check(s5.player_status_left("weekend") > 6.0, "a streak of frees gives Weekend, 1.5x longer (%.2f)" % s5.player_status_left("weekend"))


func test_crown_drops_a_cake_where_you_aim() -> void:
	var card := ItemDef.from_dict({"id": "t_card", "theme": "T", "name": "ITEM_X_NAME", "flavor": "ITEM_X_FLAVOR", "type": "active",
		"quality": 1, "pools": ["shop"], "tags": [], "active": {"effect": "shield", "seconds": 1.0, "charges": 2}})
	var crown := _item("t_crown", {"triggers": [{"on": "active", "status": "cake", "zone": {"radius": 120.0, "seconds": 3.0, "every": 0.5, "lure": 1}}]})
	var s := _sim([card, crown])
	var e := F.add_enemy(s, F.at(150, 0), 4)
	s.step(Vector2.ZERO, 0, false, true)
	eq(s.zones.size(), 1, "the active drops a cake")
	F.run(s, 40, Vector2.ZERO, 0)
	check(s.enemies.has_status(e, _k(s, "cake")), "the colleague near it goes for the cake")


func test_enemy_attacks_carry_statuses() -> void:
	var shooter := {"behaviour": "ranged", "hp": 1000.0, "speed": 0.0, "radius": 10.0, "contactDamage": 0.0, "keepDistance": 400.0,
		"attacks": [{"kind": "shot", "shape": "card", "interval": 0.5, "speed": 200.0, "count": 1, "status": "monday"}]}
	var s := _sim([], [shooter])
	F.add_enemy(s, F.at(100, 0), 5)
	var got := false
	for t in 240:
		s.step(Vector2.ZERO, -1)
		if s.player_status_left("monday") > 0.0:
			got = true
			break
	check(got, "a ticket that lands gives you Monday")
	var pyj := _item("t_pyj", {"statusMods": {"immune": ["monday"]}})
	var s2 := _sim([pyj], [shooter])
	F.add_enemy(s2, F.at(100, 0), 5)
	F.run(s2, 240)
	eq(s2.player_status_left("monday"), 0.0, "the Pyjama Top: Monday never lands on you")
	# The theme's data: the Project Manager's ticket and De Zwam's spores.
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://themes/b_helpdesk/enemies.json"))
	eq(str(data["attacks"]["pm_ticket"].get("status", "")), "monday", "the stand-up invite gives Monday")
	eq(str(data["attacks"]["spore_ring"].get("status", "")), "toxic", "De Zwam's spores are toxic")
	eq(str(data["attacks"]["influencer_live"]["allyStatus"]["status"]), "weekend", "going live hypes the room")


func test_ally_status_from_a_rally() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(200, 0))
	var o := F.add_enemy(s, F.at(240, 0))
	s._rally(e, {"radius": 100.0, "time": 2.0, "allyStatus": {"status": "weekend", "radius": 100, "seconds": 5.0}})
	check(s.enemies.has_status(o, _k(s, "weekend")), "the rally gives its colleagues Weekend")
	check(not s.enemies.has_status(e, _k(s, "weekend")), "not itself")


func test_statuses_stay_deterministic() -> void:
	var a := _sim()
	var b := _sim()
	for s in [a, b]:
		for n in 6:
			var e := F.add_enemy(s, F.at(120 + n * 40, -80 + n * 30), 1 + n % 4)
			s.apply_status(e, s.statuses.index_of(["toxic", "jam", "monday", "weekend", "deadline", "cc"][n]), 0.0, 0)
		s.apply_player_status(s.statuses.index_of("deadline"))
		F.run(s, 300, Vector2(0.3, 0.2), 2)
	eq(a.digest(), b.digest(), "same seed, same statuses: same state")


## agy's review of #110: a rally's Weekend still takes Monday away; a full zone list never merges a
## zone into one of another status; two proximity items both fire.
func test_review_fixes() -> void:
	var s := _sim()
	var e := F.add_enemy(s, F.at(200, 0))
	var o := F.add_enemy(s, F.at(230, 0))
	s.apply_status(o, _k(s, "monday"), 0.0, 0)
	s._ally_status(e, {"status": "weekend", "radius": 100, "seconds": 5.0})
	check(not s.enemies.has_status(o, _k(s, "monday")) and not s.enemies.has_status(o, _k(s, "weekend")), "Weekend from a rally cancels Monday too")
	var z := _sim()
	for n in CoreSim.MAX_ZONES:
		z.add_zone(F.at(n * 10, 0), 40.0, 3.0, 1.0, _k(z, "toxic"), 1, false, 1)
	z.add_zone(F.at(0, 100), 120.0, 3.0, 0.5, _k(z, "cake"), 1, true)
	var biggest := 0.0
	for zz in z.zones:
		biggest = maxf(biggest, float(zz[1]))
	eq(biggest, 40.0, "the cake did not swell an enemy's toxic cloud")
	var a := _item("t_a", {"triggers": [{"on": "proximity", "radius": 30.0, "status": "ooo"}]})
	var b := _item("t_b", {"triggers": [{"on": "proximity", "radius": 30.0, "status": "cc"}]})
	var p := _sim([a, b])
	var f := F.add_enemy(p, p.player_pos + Vector2(20, 0))
	F.run(p, 2)
	check(p.enemies.has_status(f, _k(p, "ooo")) and p.enemies.has_status(f, _k(p, "cc")), "both proximity items fire on the same colleague")
