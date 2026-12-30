extends SceneTree
## v0.16 balance probe (docs/plans/v0.16.md §6, docs/reference/tuning-v016-measured.md): the
## survival probe's run loop (the bot plays for real, no god mode unless --god), with one JSON line
## per run so seeds, characters and builds can be split over processes and merged by
## tools/balance_report.py. Per run it records, per floor: normal, champion and boss rooms with the
## hits, half-hearts lost and seconds each took; whether the run died there, in which room kind and
## to which colleague (the survival probe's heuristic: contact, else the nearest shooter); and for
## the nine v0.16 statuses and the eight older ones:
##   on colleagues: how often each lands (a status going from off to on on a colleague), and the
##   share of colleague-time in combat it is on;
##   on the player: how often it lands and the share of combat time it is on (per floor);
##   damage: the hit points the colleagues lose (all sources) and the part Toxic's ticks deal
##   (dps x stacks x damage x the colleague's damage-taken factor, capped at what the colleague
##   lost that tick; a boundary estimate: the sim does not record damage by source).
## Per run also: shots_leaked (melee build: player projectiles spawned anyway; a swing's own wave
## or shockwave counts too, so only a kit without those should read ~0) and
## timed_out (the 90-minute cap hit without a death or the last floor).
## Builds (--build):
##   kit     the character's start items, every pedestal taken (the survival probe's bot);
##   melee   only the kit's swing items, pedestals with a shot weapon left, the melee bot (it closes
##           in) and it holds fire unless a swing is in reach, so it never shoots;
##   ranged  the kit without swing items, pedestals with a swing left, the ranged bot.
## v0.16d (the §6 test as Mark took it, 24 Dec 2026: every character carries a swing):
##   kitmelee the whole kit, pedestals with a shot weapon left (the kit plus melee weapons);
##   kitshot  the whole kit, pedestals with a swing left (the kit plus shot weapons).
## --items=a,b adds start items (a forced build, e.g. a full Toxic build). --melee-bot plays any build
## with the melee bot (it closes in to swing reach; with the kit it still shoots out of reach).
## godot --headless --path . --script res://tools/balance_probe.gd -- --character=N [--seeds=N
##   --first=K --floors=F --build=kit|melee|ranged|kitmelee|kitshot --items=id,id --god --no-human --jsonl=PATH]

func _initialize() -> void:
	var seeds := 24
	var floors := 4
	var first := 0
	var character := 0
	var build := "kit"
	var extra: Array = []
	var god := false
	var human := true
	var jsonl := ""
	var melee_bot := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--floors="):
			floors = int(a.substr(9))
		elif a.begins_with("--first="):
			first = int(a.substr(8))
		elif a.begins_with("--character="):
			character = int(a.substr(12))
		elif a.begins_with("--build="):
			build = a.substr(8)
		elif a.begins_with("--items="):
			extra = a.substr(8).split(",", false)
		elif a.begins_with("--jsonl="):
			jsonl = a.substr(8)
		elif a == "--god":
			god = true
		elif a == "--no-human":
			human = false
		elif a == "--melee-bot":
			melee_bot = true
	var pack := ThemePack.open("b_helpdesk")
	var defs: Array = pack.enemy_defs()
	var out: FileAccess = null
	if not jsonl.is_empty():
		out = FileAccess.open(jsonl, FileAccess.WRITE)
	var chars: Array = pack.meta.get("characters", {}).get("list", [])
	var died_n := 0
	for k in seeds:
		var code := RngStreams.code_from_entropy(20261211 + first + k)
		var start: Array[ItemDef] = []
		var char_stats := {}
		if character > 0 and character <= chars.size():
			char_stats = chars[character - 1].get("stats", {})
			for id in chars[character - 1].get("start", []):
				var it := pack.item(str(id))
				if it == null or not it.active.is_empty():
					continue
				if build == "melee" and it.swing.is_empty():
					continue
				if build == "ranged" and not it.swing.is_empty():
					continue
				start.append(it)
		for id in extra:
			var it := pack.item(str(id))
			if it != null:
				start.append(it)
		var s := CoreSim.new({"seed": code, "items": start, "enemy_defs": defs, "character_stats": char_stats,
			"wave_sizes": pack.balance.waves(), "god_mode": god, "room_templates": pack.room_templates, "band_templates": pack.band_templates, "floor": true,
			"item_pool": pack.base_items(), "floor_cfg": pack.floor_config({"lore_count": pack.count_keys("LORE_"), "rooms": 7}),
			"levels": pack.level_config()})
		var rec := _run(s, defs, floors, build, human, melee_bot)
		rec["seed"] = first + k
		rec["code"] = code
		rec["character"] = character
		rec["build"] = build + ("+closein" if melee_bot and build != "melee" else "")
		rec["items"] = extra
		rec["god"] = god
		if rec["died_floor"] > 0:
			died_n += 1
		if out != null:
			out.store_line(JSON.stringify(rec))
	print("BALANCE character %d build %s seeds %d (first %d) floors %d: died %d" % [character, build, seeds, first, floors, died_n])
	quit()


func _run(s: CoreSim, defs: Array, floors: int, build: String, human: bool, melee_bot: bool) -> Dictionary:
	var bot := SimBot.new()
	bot.open_chests = true
	bot.human = human
	bot.melee = build == "melee" or melee_bot
	# v0.16d: after a minute of one fight it goes for the spawner (the 90-minute run of #120).
	bot.spawner_after = 60.0
	var n_st := s.statuses.count()
	var ids: Array = []
	for k in n_st:
		ids.append(s.statuses.ids[k])
	var toxic := s.statuses.index_of("toxic")
	var per: Array = []
	for f in floors:
		per.append(_floor_rec(n_st))
	var en_on := PackedInt64Array()
	en_on.resize(n_st)
	var en_apply := PackedInt32Array()
	en_apply.resize(n_st)
	var en_ticks := 0
	# Keyed by enemy id, not slot: the sim compacts its enemy pool inside step(), so a slot can
	# hold another colleague after the tick (agy's review of #120).
	var prev_mask := {}
	var p_prev := PackedByteArray()
	p_prev.resize(n_st)
	var dmg_all := 0.0
	var dmg_toxic := 0.0
	var shots_leaked := 0
	var f := 0
	var room_start := s.tick
	var room_hits0 := 0
	var room_lost := 0.0
	var hp_prev := s.player_hp
	var hits_prev := 0
	var last_cause := "unknown"
	var counted_room := -1
	var died_floor := 0
	var died_room := ""
	var cause := ""
	var rooms_cleared := 0
	for t in 60 * 60 * 90:
		# One build only: the pedestals of the other kind are taken away before the bot walks to them.
		if build != "kit":
			s.pickups = s.pickups.filter(func(p): return p.kind != "pedestal" or p.item == null or _allowed(p.item, build))
		bot.decide(s)
		_seek_pickups(s, bot)
		if build == "melee" and bot.aim >= 0 and not s.doors_open:
			# Never shoot: fire only when a swing is in reach (the sim swings then, else it would
			# shoot). Checked before the tick's move; a shot that still slips out is counted.
			var keep := s.aim
			s.aim = bot.aim
			if s.cur_swing().is_empty() or not s._swing_in_reach():
				bot.aim = -1
			s.aim = keep
		var combat := not s.doors_open
		# Hit points and Toxic's tick per colleague before the tick, by enemy id.
		var hp0 := {}
		var tox0 := {}
		if combat:
			for e in s.enemies.count:
				if s.enemies.alive[e] == 0:
					continue
				var eid: int = s.enemies.id[e]
				hp0[eid] = maxf(s.enemies.hp[e], 0.0)
				if toxic >= 0 and s.enemies.smask[e] & (1 << toxic) != 0:
					var slot := toxic * EnemyPool.MAX + e
					if s.enemies.status[slot] > 0.0:
						tox0[eid] = s.statuses.dps[toxic] * maxi(s.enemies.stacks[slot], 1) * s._damage * CoreSim.DT \
							* s.enemies.taken_mult[e] * Tuning.player_damage_mult
		var shots0: int = s.proj.spawned_total
		s.step(bot.move, bot.aim, bot.use, false, bot.power)
		if build == "melee":
			shots_leaked += s.proj.spawned_total - shots0
		if combat:
			var hp1 := {}
			for e in s.enemies.count:
				if s.enemies.alive[e] != 0:
					hp1[s.enemies.id[e]] = maxf(s.enemies.hp[e], 0.0)
			for eid in hp0:
				var lost := maxf(float(hp0[eid]) - float(hp1.get(eid, 0.0)), 0.0)
				dmg_all += lost
				# Toxic's share: its tick, never more than the colleague lost this tick.
				if tox0.has(eid):
					dmg_toxic += minf(float(tox0[eid]), lost)
			# Statuses on colleagues: time on, and landings (off -> on on the same colleague).
			var next_mask := {}
			for e in s.enemies.count:
				if s.enemies.alive[e] == 0:
					continue
				en_ticks += 1
				var mask: int = s.enemies.smask[e]
				var on := 0
				var kk := 0
				while mask != 0 and kk < n_st:
					if mask & (1 << kk) != 0 and s.enemies.status[kk * EnemyPool.MAX + e] > 0.0:
						on |= 1 << kk
						en_on[kk] += 1
					mask &= ~(1 << kk)
					kk += 1
				var eid: int = s.enemies.id[e]
				var fresh: int = on & ~int(prev_mask.get(eid, 0))
				kk = 0
				while fresh != 0:
					if fresh & 1:
						en_apply[kk] += 1
					fresh >>= 1
					kk += 1
				next_mask[eid] = on
			prev_mask = next_mask
			# Statuses on the player; "without counters": ticks where nothing you carry makes you
			# immune to that status or shortens it on you (status_mods immune / self_time).
			var pf: Dictionary = per[f]
			pf["combat_ticks"] += 1
			var immune: Dictionary = s.status_mods.get("immune", {})
			var self_time: Dictionary = s.status_mods.get("self_time", {})
			for kk in n_st:
				var pon := s.p_status[kk] > 0.0
				var countered: bool = immune.has(kk) or float(self_time.get(kk, 1.0)) < 1.0
				if pon:
					pf["p_on"][kk] += 1
					if p_prev[kk] == 0:
						pf["p_apply"][kk] += 1
				if not countered:
					pf["p_ct_nc"][kk] += 1
					if pon:
						pf["p_on_nc"][kk] += 1
		else:
			prev_mask = {}
		for kk in n_st:
			p_prev[kk] = 1 if s.p_status[kk] > 0.0 else 0
		if s.hits_taken > hits_prev:
			hits_prev = s.hits_taken
			last_cause = _cause(s, defs)
		if s.player_hp < hp_prev:
			room_lost += hp_prev - s.player_hp
		hp_prev = s.player_hp
		var r := s.floor.room(s.room_id)
		if s.player_dead:
			died_floor = f + 1
			died_room = "boss" if r.kind == "boss" else ("champion" if r.elite >= 0 else r.kind)
			cause = last_cause
			per[f]["died"] = 1
			break
		if s.room_cleared_tick == s.tick and counted_room != s.room_index:
			counted_room = s.room_index
			rooms_cleared += 1
			var hits := s.hits_taken - room_hits0
			var kind: String = "boss" if r.kind == "boss" else ("champ" if (r.kind == "normal" and r.elite >= 0) else ("normal" if r.kind == "normal" else ""))
			# Lore phase 3: a band's fixed champion room (the test lab with B.U.D.D.Y. 2.0) on its own.
			if kind == "champ" and r.elite == int(s.band.get("elite", {}).get("fixed", {}).get("group", -1)):
				kind = "lab"
			if not kind.is_empty():
				var pf2: Dictionary = per[f]
				pf2[kind + "_n"] += 1
				pf2[kind + "_hits"] += hits
				pf2[kind + "_lost"] += room_lost
				pf2[kind + "_ticks"] += s.tick - room_start
		if s.exit_door >= 0:
			s.next_room()
			room_start = s.tick
			room_hits0 = s.hits_taken
			room_lost = 0.0
		if s.ev_floor:
			per[f]["max_hp"] = s.stats.get_stat("health")
			per[f]["cleared"] = 1
			room_start = s.tick
			room_hits0 = s.hits_taken
			room_lost = 0.0
			f += 1
			if f >= floors:
				break
	var held_ids: Array = []
	for it in s.held:
		held_ids.append(it.id)
	return {"floors": floors, "died_floor": died_floor, "died_room": died_room, "cause": cause,
		"floors_cleared": f, "rooms_cleared": rooms_cleared, "minutes": s.tick / 3600.0, "per": per,
		"statuses": ids, "en_on": Array(en_on), "en_apply": Array(en_apply), "en_ticks": en_ticks,
		"dmg_all": dmg_all, "dmg_toxic": dmg_toxic, "held": held_ids, "shots_leaked": shots_leaked,
		"timed_out": died_floor == 0 and f < floors}


func _floor_rec(n_st: int) -> Dictionary:
	var p_on: Array = []
	p_on.resize(n_st)
	p_on.fill(0)
	var p_apply: Array = []
	p_apply.resize(n_st)
	p_apply.fill(0)
	var p_on_nc: Array = p_on.duplicate()
	var p_ct_nc: Array = p_on.duplicate()
	var d := {"died": 0, "cleared": 0, "max_hp": 0.0, "combat_ticks": 0, "p_on": p_on, "p_apply": p_apply,
		"p_on_nc": p_on_nc, "p_ct_nc": p_ct_nc}
	for kind in ["normal", "champ", "boss", "lab"]:
		d[kind + "_n"] = 0
		d[kind + "_hits"] = 0
		d[kind + "_lost"] = 0.0
		d[kind + "_ticks"] = 0
	return d


## A weapon of the other build is not taken (a shot weapon: modules and no swing).
static func _allowed(it: ItemDef, build: String) -> bool:
	if build == "melee" or build == "kitmelee":
		return not (it.swing.is_empty() and not it.modules.is_empty())
	if build == "ranged" or build == "kitshot":
		return it.swing.is_empty()
	return true


## When hurt and the room is clear, walk over the hearts and firewalls first (as the survival probe).
func _seek_pickups(s: CoreSim, bot: SimBot) -> void:
	if not s.doors_open or not s.floor_mode:
		return
	var max_hp := s.stats.get_stat("health")
	for p in s.pickups:
		if (p.kind == "heal" and s.player_hp < max_hp) or (p.kind == "shield" and s.player_backup < CoreSim.MAX_BACKUP) or p.kind == "coin":
			bot.move = s.room.steer(s.player_pos, p.pos, CoreSim.PLAYER_BODY)
			bot.use = false
			return


func _cause(s: CoreSim, defs: Array) -> String:
	var pp := s.player_pos
	var best := -1
	var best_d := INF
	for e in s.enemies.count:
		if s.enemies.alive[e] == 0:
			continue
		var d: float = s.enemies.pos[e].distance_to(pp)
		if d <= s.enemies.radius[e] + CoreSim.PLAYER_CONTACT + 4.0:
			return "%s (contact)" % defs[s.enemies.type[e]].get("id", "?")
		if not (defs[s.enemies.type[e]].get("attacks", []) as Array).is_empty() and d < best_d:
			best_d = d
			best = e
	if best >= 0:
		return "%s (shot)" % defs[s.enemies.type[best]].get("id", "?")
	return "unknown"
