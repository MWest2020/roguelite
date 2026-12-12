extends TestCase
## v0.5 (Mark's playtest of v0.4): the budget and where it goes (the canteen on every floor,
## vending machines, the make-or-break room, the NPCs), and the pool of active items (shockwave,
## the emergency stop saved for the boss, coffee, the team outing, the out-of-office reply, the
## strike) with their charge rules. Floors come from test_floor.gd's game setup.

const FLOOR := preload("res://tests/unit/test_floor.gd")


func _room_of(s: CoreSim, kind: String) -> int:
	for r in s.floor.rooms:
		if r.kind == kind:
			return r.id
	return -1


func test_every_floor_has_a_canteen() -> void:
	for k in 12:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(9100 + k))
		for f in 4:
			if f > 0:
				s.start_floor(f)
			var c := _room_of(s, "canteen")
			if not check(c >= 0, "seed %d floor %d has a canteen" % [k, f + 1]):
				continue
			var r := s.floor.room(c)
			check(r.shop.size() >= 1 and r.shop.size() <= 3, "the canteen has stock")
			for it in r.shop:
				check(int(it[2]) > 0, "everything has a price")
			check(s.floor.room(c).layout.waves.is_empty(), "no fight in the canteen")
			eq(s.floor.rooms.filter(func(x): return x.kind == "boss").size(), 1, "still one boss room")


func test_buying_costs_budget() -> void:
	var s := FLOOR.floor_sim("SHOPPING")
	var c := _room_of(s, "canteen")
	s.enter_room(c, -1)
	check(s.room_clear(), "the canteen is open")
	var stock := s.pickups.filter(func(p): return p.kind == "shop")
	check(stock.size() >= 1, "stock on the floor")
	check(s.pickups.any(func(p): return p.kind == "npc" and p.note == "host"), "the host is there")
	var p = stock[0]
	s.player_pos = p.pos
	s.budget = 0
	s.step(Vector2.ZERO, -1, true)
	eq(s.ev_shop.size(), 1, "the host answers")
	eq(s.ev_shop[0][0], "broke", "no money, no sale")
	check(s.pickups.has(p), "the item stays")
	s.step(Vector2.ZERO, -1, false)
	s.budget = 50
	var held := s.held.size()
	s.step(Vector2.ZERO, -1, true)
	eq(s.ev_shop[0][0], "bought", "sold")
	eq(s.budget, 50 - p.text, "the price is paid")
	check(not s.pickups.has(p), "the item is gone from the counter")
	if p.item != null:
		eq(s.held.size(), held + 1, "the item is carried")


func test_room_bonus_shrinks_with_usage() -> void:
	var s := FLOOR.floor_sim("BONUS001")
	var eco := s.economy()
	check(not eco.is_empty(), "the theme has an economy")
	s.room_usage = 0.0
	eq(s.room_bonus(), int(eco["room"]), "a fresh room pays the full bonus")
	s.room_tokens = 10.0
	s.room_usage = 10.0 * s.token_rate * float(eco["burn_seconds"])
	eq(s.room_bonus(), 0, "a fight as long as burn_seconds of the full wave eats it all")
	s.room_usage /= 2.0
	eq(s.room_bonus(), ceili(float(eco["room"]) / 2.0), "half as long: half the bonus")
	# Clearing a normal room pays it.
	for r in s.floor.rooms:
		if r.kind == "normal" and r.elite < 0 and not r.layout.waves.is_empty():
			s.enter_room(r.id, -1)
			break
	var before := s.budget
	var bot := SimBot.new()
	for t in 60 * 60:
		bot.decide(s)
		s.step(bot.move, bot.aim)
		if s.room_clear():
			break
	check(s.room_clear(), "the bot cleared the room")
	check(s.budget >= before, "the budget never shrinks from a clear")
	check(s.budget - before >= 0 and s.budget - before <= int(eco["room"]), "the clear paid at most the full bonus (%d)" % (s.budget - before))


func test_vending_machine() -> void:
	for k in 30:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(9300 + k))
		for r in s.floor.rooms:
			if r.vending_at == Vector2.INF:
				continue
			s.enter_room(r.id, -1)
			var m = s.pickups.filter(func(p): return p.kind == "vending")[0]
			var uses := r.vending.size()
			s.player_pos = s.room.resolve_circle(m.pos + Vector2(0, 30), CoreSim.PLAYER_BODY, false)
			s.budget = 0
			s.step(Vector2.ZERO, -1, true)
			eq(s.ev_vending[0][0], "broke", "no money: a beep")
			s.budget = 20
			for u in uses:
				s.step(Vector2.ZERO, -1, false)
				s.step(Vector2.ZERO, -1, true)
				check(s.ev_vending.size() == 1 and s.ev_vending[0][0] in ["heal", "shield", "coins", "dud"], "a drop")
			s.step(Vector2.ZERO, -1, false)
			s.step(Vector2.ZERO, -1, true)
			eq(s.ev_vending[0][0], "empty", "sold out after %d uses" % uses)
			return
	fail("no vending machine in 30 seeds")


func test_review_envelope() -> void:
	var seen := {}
	for k in 40:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(9500 + k))
		s.start_floor(1)
		var id := _room_of(s, "review")
		if id < 0:
			continue
		var r := s.floor.room(id)
		s.enter_room(id, -1)
		var env = s.pickups.filter(func(p): return p.kind == "envelope")[0]
		s.player_pos = env.pos + Vector2(0, 20)
		s.budget = 10
		var held := s.held.size()
		s.step(Vector2.ZERO, -1, true)
		check(env.opened, "the envelope is opened")
		var what := "good" if r.review_good else r.review_bad
		seen[what] = true
		match what:
			"good":
				check(s.budget > 10, "a promotion pays")
				if r.review_item != null:
					eq(s.held.size(), held + 1, "and gives an item")
			"paycut":
				eq(s.budget, 5, "half the budget")
			"ambush":
				check(s.enemies.alive_count() > 0, "a champion group appears")
				check(not s.doors_open, "the doors shut")
			"hurt":
				eq(s.hits_taken, 1, "a hit")
		s.step(Vector2.ZERO, -1, false)
		s.step(Vector2.ZERO, -1, true)
		eq(s.ev_review.size(), 0, "an envelope opens once")
	check(seen.has("good"), "a promotion in 40 seeds")
	check(seen.size() >= 3, "most outcomes in 40 seeds: %s" % str(seen.keys()))


func test_concierge_quest_and_holdout_trade() -> void:
	var quest := false
	var trade := false
	for k in 40:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(9700 + k))
		for r in s.floor.rooms:
			if r.npc.is_empty():
				continue
			s.enter_room(r.id, -1)
			var npc = s.pickups.filter(func(p): return p.kind == "npc" and p.note == r.npc)[0]
			s.player_pos = s.room.resolve_circle(npc.pos + Vector2(0, 24), CoreSim.PLAYER_BODY, false)
			if npc.pos.distance_to(s.player_pos) > CoreSim.USE_REACH or s.interactable_near() != npc:
				continue
			# Release the button first (a press is a rising edge; the last room may have ended on one).
			s.step(Vector2.ZERO, -1, false)
			if r.npc == "concierge" and not quest:
				s.step(Vector2.ZERO, -1, true)
				eq(s.ev_npc[0][1], "quest", "he asks")
				eq(s.quest_left, r.npc_value, "the quest's size")
				s.quest_left = 0
				var before := s.budget
				s.step(Vector2.ZERO, -1, false)
				s.step(Vector2.ZERO, -1, true)
				eq(s.ev_npc[0][1], "done", "he rewards")
				check(s.budget > before, "with money")
				quest = true
			elif r.npc == "holdout" and not trade:
				s.player_hp = 6.0
				s.step(Vector2.ZERO, -1, true)
				eq(s.ev_npc[0][1], "offer", "first the offer")
				var before := s.budget
				s.step(Vector2.ZERO, -1, false)
				s.step(Vector2.ZERO, -1, true)
				eq(s.ev_npc[0][1], "traded", "then the trade")
				eq(s.player_hp, 4.0, "a heart less")
				eq(s.budget, before + r.npc_value, "for the money")
				trade = true
		if quest and trade:
			return
	check(quest, "a concierge in 40 seeds")
	check(trade, "a holdout in 40 seeds")


## v0.7 regression (Mark's playtest of v0.6: "Janitor is broken. soms vraagt hij om x aantal
## enemies, terwijl de floor leeg is"): met after the rest of the floor is cleared, the concierge
## asked for the 8-14 colleagues drawn with the floor although only the boss was left. Now he asks
## at most for what is left, hands the reward over at once on an empty floor, and a running quest
## settles when the floor runs out.
func test_concierge_never_asks_more_than_the_floor_holds() -> void:
	var late := 0
	var empty := 0
	for k in 60:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(9800 + k))
		var c := -1
		for r in s.floor.rooms:
			if r.npc == "concierge":
				c = r.id
		if c < 0:
			continue
		# Every other fight on the floor is done; on odd seeds the boss too.
		for r in s.floor.rooms:
			if r.id != c and (r.kind != "boss" or k % 2 == 1):
				r.cleared = true
		s.enter_room(c, -1)
		s.enemies.clear()
		s.step(Vector2.ZERO, -1, false)
		s.step(Vector2.ZERO, -1, false)
		if not check(s.room_clear(), "seed %d: the concierge's room is clear" % k):
			continue
		var left := s.floor_colleagues_left()
		eq(left, s.floor.bosses.size() if k % 2 == 0 else 0, "seed %d: only the boss is left, or nobody" % k)
		var npc = s.pickups.filter(func(p): return p.kind == "npc" and p.note == "concierge")[0]
		s.player_pos = s.room.resolve_circle(npc.pos + Vector2(0, 24), CoreSim.PLAYER_BODY, true)
		if s.interactable_near() != npc:
			continue
		var before := s.budget
		s.step(Vector2.ZERO, -1, true)
		if not check(not s.ev_npc.is_empty(), "seed %d: he answers" % k):
			continue
		check(s.quest_left <= left, "seed %d: asks %d with %d left" % [k, s.quest_left, left])
		if left == 0:
			eq(s.ev_npc[0][1], "already", "seed %d: nobody left, so the reward at once" % k)
			check(s.quest_rewarded and s.budget > before, "seed %d: paid" % k)
			empty += 1
		else:
			eq(s.ev_npc[0][1], "quest", "seed %d: a quest the floor can still fill" % k)
			eq(s.quest_left, mini(s.floor.room(c).npc_value, left), "seed %d: its size" % k)
			late += 1
	check(late >= 3 and empty >= 3, "late and empty-floor concierges in 60 seeds (%d, %d)" % [late, empty])


func test_concierge_quest_settles_when_the_floor_runs_out() -> void:
	for k in 60:
		var s := FLOOR.floor_sim(RngStreams.code_from_entropy(9900 + k))
		var normal := -1
		for r in s.floor.rooms:
			if r.kind == "normal" and r.elite < 0 and not r.congregation and not r.layout.waves.is_empty():
				normal = r.id
		if normal < 0:
			continue
		# A quest of 9 running, and this room is the floor's last fight.
		s.quest_left = 9
		for r in s.floor.rooms:
			if r.id != normal:
				r.cleared = true
		s.enter_room(normal, -1)
		eq(s.floor_colleagues_left(), s.enemies.alive_count(), "the room's colleagues are all that is left")
		s.enemies.clear()
		s.step(Vector2.ZERO, -1, false)
		s.step(Vector2.ZERO, -1, false)
		check(s.room_clear(), "the last room is clear")
		eq(s.quest_left, 0, "the quest is done with the floor")
		return
	fail("no plain normal room in 60 seeds")


func _with_active(id: String) -> CoreSim:
	var s := FLOOR.floor_sim("ACTIVE01", [id])
	return s


func _crowd(s: CoreSim, n: int) -> void:
	s.enemies.clear()
	for k in n:
		s._add_enemy(0, s.room.resolve_circle(s.player_pos + Vector2(60 + 20 * k, 10), 12.0, false))


func test_active_items_do_what_they_say() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var actives := pack.items.filter(func(it): return not it.active.is_empty())
	check(actives.size() >= 7, "a pool of active items (%d)" % actives.size())
	var effects := {}
	for it in actives:
		effects[it.active["effect"]] = true
	for e in ItemSchema.ACTIVE_EFFECTS:
		check(effects.has(e), "an item uses %s" % e)
	# Shockwave: hurts and pushes.
	var s := _with_active("b_brandalarm")
	_crowd(s, 3)
	var p0: Vector2 = s.enemies.pos[0]
	var hp0: float = s.enemies.hp[0]
	s.step(Vector2.ZERO, -1, false, true)
	check(s.ev_card and s.ev_active == "shockwave", "the fire alarm goes off")
	check(s.enemies.alive[0] == 0 or s.enemies.hp[0] < hp0, "it hurts")
	check(s.enemies.alive[0] == 0 or (s.enemies.pos[0] as Vector2).distance_to(s.player_pos) > p0.distance_to(s.player_pos), "and pushes away")
	eq(s.active_charges, 0, "the charge is used")
	# Emergency stop: a share of every enemy's hit points; back only on a new floor.
	s = _with_active("b_noodstop")
	_crowd(s, 2)
	s.step(Vector2.ZERO, -1, false, true)
	eq(s.enemies.alive_count(), 0, "ordinary colleagues are freed at once")
	s._charge_active(5, 50)
	eq(s.active_charges, 0, "rooms and kills do not bring it back")
	s.start_floor(1)
	eq(s.active_charges, 1, "a new floor does")
	# Coffee: heals, and keeps its charge at full health.
	s = _with_active("b_koffiepot")
	s.god_mode = false
	s.step(Vector2.ZERO, -1, false, true)
	eq(s.active_charges, 1, "no coffee at full health")
	s.step(Vector2.ZERO, -1, false, false)
	s.player_hp = 2.0
	s.step(Vector2.ZERO, -1, false, true)
	eq(s.player_hp, 4.0, "coffee heals")
	s._charge_active(2, 0)
	eq(s.active_charges, 0, "two rooms are not enough")
	s._charge_active(1, 0)
	eq(s.active_charges, 1, "three rooms bring a charge")
	# Team outing: ordinary enemies are charmed.
	s = _with_active("b_teamuitje")
	_crowd(s, 2)
	s.step(Vector2.ZERO, -1, false, true)
	check(s.enemies.has_status(0, s.statuses.charm_index), "they turn on each other")
	# Out of office: no hurt for a while.
	s = _with_active("b_afwezigheidsmelding")
	s.god_mode = false
	s.step(Vector2.ZERO, -1, false, true)
	var hp := s.player_hp
	for t in 60:
		s._hurt_player(1.0)
		s.step(Vector2.ZERO, -1)
	eq(s.player_hp, hp, "untouchable for its seconds")
	# Strike: freezes, and charges by freed colleagues.
	s = _with_active("b_staking")
	_crowd(s, 1)
	s.step(Vector2.ZERO, -1, false, true)
	check(s.enemies.stun[0] > 1.0, "everyone stops working")
	s._charge_active(0, 11)
	eq(s.active_charges, 0, "eleven freed: not yet")
	s._charge_active(0, 1)
	eq(s.active_charges, 1, "twelve: a charge")


func test_a_run_starts_with_an_active_item() -> void:
	var pack := ThemePack.open("b_helpdesk")
	var actives: Array = pack.items.filter(func(it): return not it.active.is_empty())
	var got := {}
	for k in 30:
		var s := CoreSim.new({"seed": RngStreams.code_from_entropy(9900 + k), "enemy_defs": pack.enemy_defs(), "start_actives": actives})
		check(s.active_item != null and s.active_charges > 0, "an active item from the start")
		got[s.active_item.id] = true
		var again := CoreSim.new({"seed": RngStreams.code_from_entropy(9900 + k), "enemy_defs": pack.enemy_defs(), "start_actives": actives})
		eq(again.active_item.id, s.active_item.id, "the same seed, the same item")
	check(got.size() >= 4, "different runs start with different items (%d kinds in 30)" % got.size())
