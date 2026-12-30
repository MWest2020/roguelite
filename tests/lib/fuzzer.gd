class_name SynergyFuzzer
extends RefCounted
## The synergy fuzzer (spec §11 test 1): random sets of 5-40 items, each run a simulated 60 s
## room (endless waves; a cleared room leads to the next) played by SimBot. A run fails on a
## script error (the runner counts them), a broken invariant (NaN stats, NaN or escaped
## projectiles), the event budget (a runaway loop inside a tick), a softlock (enemies alive but
## nothing hurt for 30 s; an open door not reached in 20 s; an empty room that does not move
## on), or a tick slower than 33 ms. A slow case is re-run once: the simulation is
## deterministic, so a real hot spot is slow again at the same tick, and a scheduler hiccup on a
## busy host is not. The case fails only when the re-run is over budget within 3 ticks of a slow
## tick of the first run.
##
## Half of the runs draw only the theme's real items; the other half mix in synthetic items that
## wire random modules with random params from the registry's ranges (so every module and hook
## is combined with every other, not only the ones the content uses).

const ROOM_SECONDS := 60
## Spec §11: 33 ms. The CI runner is the reference machine; a slower host passes a scaled budget
## (--frame-budget-ms, see docs/reference/tests.md).
var frame_budget_ms := 33.0
const WARMUP_TICKS := 30
const SOFTLOCK_NO_DAMAGE_S := 30
const SOFTLOCK_DOOR_S := 20
const SOFTLOCK_EMPTY_S := 5
## v0.3 deep floors: making a new floor (up to 16 rooms, on the stairs tick) is a loading step,
## not a frame of play. It has its own budget, scaled like the tick budget (33 ms -> 600 ms).
const FLOOR_GEN_BUDGET_MS := 600.0
const INVARIANT_EVERY := 1
const WAVES := [6, 8, 8]

var pack_items: Array[ItemDef] = []
## Ticks of the current case slower than the budget.
var _slow := PackedInt32Array()
var enemy_defs: Array = []
## The theme's room templates, so every case also plays rooms with furniture in the middle.
var room_templates: Array = []
## Lore phase 4: the band-only room templates (ThemePack.band_templates), so the deep runs build
## floor 16 the way the game does.
var band_templates: Array = []
## v0.3 deep floors (Mark's playtest reached floor 19 and found it "broken after 5 floors"): the
## game's floor config, levels and item pool, for run_case(r, true, floor).
var floor_cfg := {}
var levels := {}
var item_pool: Array[ItemDef] = []
## Floors a deep case may start on: 0 .. DEEP_FLOORS - 1 (two and a half cycles of 8).
const DEEP_FLOORS := 20


## v0.14 theme items added after the v0.13 cases were pinned: drawn from a stream of their own
## (below), so every older case keeps its item mix and its seed (the night run's seeds, the
## frame-time history of each case); a new item joins a case on top of that mix.
const LATE_ITEMS: Array[String] = ["b_bedrade_headset", "b_laptopklap", "b_lanyard_lasso", "b_papiersnijder", "b_paraplu",
	"b_nietpistool", "b_elastiekjes", "b_boemerangmok", "b_versnipperaar", "b_lokaal_model", "b_promotiebrief",
	"b_dienstjarenspeld"]
var late_items: Array[ItemDef] = []


func _init(items: Array[ItemDef], enemies: Array, templates: Array = [], bands: Array = []) -> void:
	band_templates = bands
	for it in items:
		if it.id in LATE_ITEMS:
			late_items.append(it)
		else:
			pack_items.append(it)
	enemy_defs = enemies
	room_templates = templates


## The item list and seed of run `r` (pure function of r, so any failure can be replayed).
func case_for(r: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = RngStreams.stream_seed("FUZZ%06d" % r, "fuzz")
	var n := rng.randi_range(5, 40)
	var synthetic := r % 2 == 1
	var items: Array[ItemDef] = []
	var dicts: Array = []
	for k in n:
		if synthetic and rng.randf() < 0.5:
			var d := synthetic_item(rng, "fuzz_%d_%d" % [r, k])
			dicts.append(d)
			items.append(ItemDef.from_dict(d))
		else:
			items.append(pack_items[rng.randi_range(0, pack_items.size() - 1)])
	var seed_code := RngStreams.code_from_entropy(rng.randi())
	if not late_items.is_empty():
		var lr := RandomNumberGenerator.new()
		lr.seed = RngStreams.stream_seed("FUZZ%06d" % r, "late")
		for k in lr.randi_range(0, 2):
			items.append(late_items[lr.randi_range(0, late_items.size() - 1)])
	return {"seed": seed_code, "items": items, "synthetic": dicts}


## v0.14 modules added after the night run of 4 Dec 2026: drawn from the item's own generator
## (below), never from the case's, so the recorded cases keep their seeds.
## v0.16: the lob, the zone and the burst too (docs/plans/v0.16.md §2.3).
const LATE_MODULES: Array[String] = ["spray", "lob", "zone", "burst"]


static func synthetic_item(rng: RandomNumberGenerator, id: String) -> Dictionary:
	var ids := ModuleRegistry.ids().filter(func(m): return not m in LATE_MODULES)
	var mods := []
	for k in rng.randi_range(1, 3):
		var mid: String = ids[rng.randi_range(0, ids.size() - 1)]
		var hooks: Array = ModuleRegistry.spec(mid)["hooks"]
		mods.append({"hook": hooks[rng.randi_range(0, hooks.size() - 1)], "module": mid,
			"params": ModuleRegistry.random_params(mid, rng, StatusTable.CORE_IDS)})
	var stats := {}
	for k in rng.randi_range(0, 2):
		var stat: String = StatBlock.NAMES[rng.randi_range(0, StatBlock.NAMES.size() - 1)]
		stats[stat] = {"flat": snappedf(rng.randf_range(-2.0, 4.0), 0.01), "mult": snappedf(rng.randf_range(0.5, 2.0), 0.01)}
	var d := {"id": id, "theme": "F", "name": "FUZZ_NAME", "flavor": "FUZZ_FLAVOR", "type": "passive",
		"quality": rng.randi_range(0, 4), "pools": ["treasure"], "tags": [], "stats": stats, "modules": mods}
	# v0.7: a quarter of the synthetic items move the player (slide, bounce, ram, knockback, wall
	# stun, the fire alarm), across the schema's whole range, low inertia with a ram included. From
	# their own generator (seeded by the item id), so the case's other draws and its seed stay the
	# same (test_softlock replays the night run's cases by seed).
	var mr := RandomNumberGenerator.new()
	mr.seed = RngStreams.fnv1a32(id, 2166136261)
	if mr.randf() < 0.25:
		var mv := {}
		for k in ItemSchema.MOVEMENT_KEYS:
			if mr.randf() < 0.5:
				mv[k[0]] = snappedf(mr.randf_range(float(k[1]), float(k[2])), 0.01)
		if not mv.is_empty():
			d["movement"] = mv
	# v0.14 a fifth of the synthetic items also carry a late module (the staple gun's spray).
	if mr.randf() < 0.2:
		var late: String = LATE_MODULES[mr.randi_range(0, LATE_MODULES.size() - 1)]
		var hooks: Array = ModuleRegistry.spec(late)["hooks"]
		var hk: String = hooks[0] if hooks.size() == 1 else hooks[mr.randi_range(0, hooks.size() - 1)]
		mods.append({"hook": hk, "module": late, "params": ModuleRegistry.random_params(late, mr, StatusTable.CORE_IDS)})
	return d


## Runs case r; returns {ok, error, ...stats}. `recheck` is false on the re-run of a slow tick.
## `deep`: the case plays the game's floors instead of endless rooms, starting on floor r % 20;
## one case in three starts in that floor's boss room, one in three in an elite room when the
## floor has one (so every band's bosses, elites and scaling are played).
func run_case(r: int, recheck: bool = true, deep: bool = false) -> Dictionary:
	var c := case_for(r)
	for d in c["synthetic"]:
		var errs := ItemSchema.validate(d, {"theme": "F"})
		if not errs.is_empty():
			return _result(r, c, null, "synthetic item invalid: %s" % errs[0], 0.0, 0.0)
	var sim: CoreSim
	if deep:
		sim = CoreSim.new({"seed": c["seed"], "items": c["items"], "enemy_defs": enemy_defs, "wave_sizes": [12], "god_mode": true,
			"room_templates": room_templates, "band_templates": band_templates, "floor": true, "floor_cfg": floor_cfg, "levels": levels, "item_pool": item_pool})
		sim.start_floor(r % DEEP_FLOORS)
		var want: String = ["", "boss", "elite"][r % 3]
		for room in sim.floor.rooms:
			if (want == "boss" and room.kind == "boss") or (want == "elite" and room.elite >= 0):
				sim.enter_room(room.id, -1)
				break
		c["floor"] = sim.floor_index
	else:
		sim = CoreSim.new({"seed": c["seed"], "items": c["items"], "enemy_defs": enemy_defs, "wave_sizes": WAVES, "god_mode": true,
			"room_templates": room_templates, "band_templates": band_templates})
	var err := sim.check_invariants()
	if not err.is_empty():
		return _result(r, c, sim, err, 0.0, 0.0)
	var bot := SimBot.new()
	_slow = PackedInt32Array()
	var worst := 0.0
	var worst_tick := -1
	var total := 0.0
	var doors_since := -1
	var empty_since := -1
	var rooms := 0
	var ticks := ROOM_SECONDS * CoreSim.TICKS_PER_SECOND
	for t in ticks:
		bot.decide(sim)
		var t0 := Time.get_ticks_usec()
		sim.step(bot.move, bot.aim, false, false, bot.power)
		var ms := (Time.get_ticks_usec() - t0) / 1000.0
		if deep and sim.ev_floor:
			if ms > FLOOR_GEN_BUDGET_MS * frame_budget_ms / 33.0:
				return _result(r, c, sim, "making floor %d took %.0f ms" % [sim.floor_index + 1, ms], worst, total / (t + 1))
			ms = 0.0
		total += ms
		if t >= WARMUP_TICKS and ms > frame_budget_ms:
			_slow.append(t)
		if t >= WARMUP_TICKS and ms > worst:
			worst = ms
			worst_tick = t
		if sim.budget_exceeded:
			return _result(r, c, sim, "event budget exceeded at tick %d (runaway effect loop)" % t, worst, total / (t + 1))
		if t % INVARIANT_EVERY == 0 or t == ticks - 1:
			err = sim.check_invariants()
			if not err.is_empty():
				return _result(r, c, sim, "tick %d: %s" % [t, err], worst, total / (t + 1))
		var alive := sim.enemies.alive_count()
		if alive > 0 and sim.tick - sim.last_damage_tick > SOFTLOCK_NO_DAMAGE_S * CoreSim.TICKS_PER_SECOND:
			return _result(r, c, sim, "softlock: %d enemies alive, none hurt for %d s" % [alive, SOFTLOCK_NO_DAMAGE_S], worst, total / (t + 1))
		# Floors: taking a weapon or entering a room restarts the clock (a treasure room's doors are
		# open from the start), and a slow build gets more time (the check is for a bot that cannot
		# get out, not one that walks at 0.3 x speed).
		if deep and (not sim.ev_pickups.is_empty() or sim.ev_room):
			doors_since = -1
		var door_s := SOFTLOCK_DOOR_S / clampf(sim.stats.get_stat("moveSpeed"), 0.3, 1.0) if deep else float(SOFTLOCK_DOOR_S)
		if sim.doors_open:
			doors_since = t if doors_since < 0 else doors_since
			if t - doors_since > door_s * CoreSim.TICKS_PER_SECOND:
				return _result(r, c, sim, "softlock: open doors not reached in %d s" % SOFTLOCK_DOOR_S, worst, total / (t + 1))
		else:
			doors_since = -1
		if alive == 0 and not sim.doors_open:
			empty_since = t if empty_since < 0 else empty_since
			if t - empty_since > SOFTLOCK_EMPTY_S * CoreSim.TICKS_PER_SECOND:
				return _result(r, c, sim, "softlock: empty room, no next wave and no open door", worst, total / (t + 1))
		else:
			empty_since = -1
		if sim.exit_door >= 0:
			var r0 := Time.get_ticks_usec()
			sim.next_room()
			rooms += 1
			# Walking into the next room restarts the door clock (v0.5: the room's ev_room is set
			# here, between ticks, and cleared again at the start of the next step, so the check
			# above never saw it; a run of calm rooms in a row, a canteen, a performance review and
			# two congregations, then counted as one 20 s softlock).
			doors_since = -1
			# Room generation happens between ticks in the game; it counts toward the frame too.
			var room_ms := (Time.get_ticks_usec() - r0) / 1000.0
			if room_ms + ms > worst:
				worst = room_ms + ms
				worst_tick = t
	var res := _result(r, c, sim, "", worst, total / ticks)
	res["rooms"] = rooms
	res["slow_ticks"] = _slow
	if worst > frame_budget_ms and recheck:
		var first_slow: PackedInt32Array = _slow.duplicate()
		var again := run_case(r, false, deep)
		again["rechecked"] = true
		if not again["ok"]:
			return again
		for t in again["slow_ticks"]:
			for f in first_slow:
				if absi(t - f) <= 3:
					again["ok"] = false
					again["error"] = "frametime %.1f ms above %.0f ms at tick %d, again on re-run" % [worst, frame_budget_ms, worst_tick]
					return again
		return again
	return res


func _result(r: int, c: Dictionary, sim, error: String, worst: float, mean: float) -> Dictionary:
	var ids := PackedStringArray()
	for it in c["items"]:
		ids.append(it.id)
	var res := {"run": r, "ok": error.is_empty(), "error": error, "seed": c["seed"], "items": ids,
		"worst_ms": worst, "mean_ms": mean, "rooms": 0, "floor": c.get("floor", -1)}
	if sim != null:
		res["freed"] = sim.defeated_total
		res["max_projectiles"] = sim.max_live_projectiles
		res["merges"] = sim.proj.merges
		res["flat"] = sim.proj.flat_conversions
		res["modules"] = sim.build.module_ids()
	return res
