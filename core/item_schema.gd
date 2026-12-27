class_name ItemSchema
extends RefCounted
## The item schema (spec §6.5 plus docs/reference/item-visuals.md), as a validator.
## Field reference: docs/reference/item-schema.md. CI validates every item file with it, and
## `tools/validate_items.gd` runs it from the command line so items can be added without a
## programmer. Theme-specific checks (files exist, translation keys exist, image sizes) come in
## through callables in `ctx`, so the Core never touches a theme folder.

const TYPES: Array[String] = ["passive", "active", "trinket", "consumable", "familiar"]
## v0.9 "start": a character's start item (themes' characters), never offered in a room.
## v0.15b "legendary": never drawn from a pool; the item's `legendary` block places it (LEGENDARY_KEYS).
const POOLS: Array[String] = ["treasure", "chest", "shop", "boss", "secret", "deal", "challenge", "curse", "start", "legendary"]
const RENDER_MODES: Array[String] = ["bullet", "laser", "wave", "boomerang", "orbit", "arc", "explode-at-range"]
const ORIENTS: Array[String] = ["velocity", "spin", "tumble", "fixed"]
const TOP_KEYS: Array[String] = [
	"id", "theme", "name", "flavor", "type", "quality", "pools", "tags", "stats", "modules", "visual", "unlock",
	"active", "familiar", "movement", "lash", "swing", "beam", "hunt", "bill", "senior", "legendary",
	"triggers", "statusMods", "rotate",
]
## v0.16 (docs/plans/v0.16.md §2.3, §5) `triggers`: a list of {on, status, seconds, ...}: what
## sets a status off. room_clear (a cleared room: on the player), below_health (at or below
## `hearts` hearts: on the player, refreshed), active (the active item is used: on the player, or
## with `zone` {radius, seconds, every, ahead, lure} a zone of that status `ahead` units along the
## aim), streak (`count` colleagues freed within `window` s: on the player), proximity (a colleague
## within `radius` units of the player: on it, once each), first_hit (the first hit on each
## colleague: on it). `statusMods`: immune (status ids that never land on the player), enemyTime
## and selfTime (status id -> duration factor on colleagues the player hits / on the player),
## zoneFire (status id -> fire-rate factor while the player stands in a zone of it).
const TRIGGER_ONS: Array[String] = ["room_clear", "below_health", "active", "streak", "proximity", "first_hit"]
const TRIGGER_KEYS := [["seconds", 0.0, 60.0], ["hearts", 0.5, 20.0], ["count", 1.0, 50.0], ["window", 0.5, 30.0],
	["radius", 4.0, 300.0]]
const ZONE_KEYS := [["radius", 8.0, 300.0], ["seconds", 0.2, 30.0], ["every", 0.1, 10.0], ["ahead", 0.0, 400.0], ["lure", 0.0, 1.0]]
const STATUS_MOD_KEYS: Array[String] = ["immune", "enemyTime", "selfTime", "zoneFire"]
## v0.7 movement items (Mark's playtest of v0.6: "rollerblades, skateboards, items om sneller te
## worden, maar chaos, mayhem"): how a carried item changes the player's movement. Several items
## combine by the largest value per key. [key, min, max]:
## inertia: the share of last tick's velocity kept (0: as before, 0.95: a long slide);
## bounce: how much speed a wall gives back (0: slide along it, 1: a full bounce);
## ram: damage (x the player's damage) to an enemy run into at speed; knockback: how far it flies
## (and the chain: whoever it slams into flies on); wall_stun: seconds dazed after hitting a wall
## at speed; alarm: seconds of moving at speed in a fight that set off the fire alarm (sprinklers:
## every enemy wet and in a panic, the floor slippery). v0.8: immune (1: the player's own items
## no longer hit back: no crash after a rush, no daze from a wall; the Container, the Borrow Checker).
const MOVEMENT_KEYS := [["inertia", 0.0, 0.98], ["bounce", 0.0, 1.0], ["ram", 0.0, 50.0],
	["knockback", 0.0, 400.0], ["wall_stun", 0.0, 3.0], ["alarm", 0.0, 120.0], ["immune", 0.0, 1.0]]
## v0.12 the lash (Mark, 15 Dec 2026, of the tentacle arm: "it doesn't do anything?"): the use
## button lashes out along the aim when nothing else is in reach to use (CoreSim._lash). [key,
## min, max]: reach (units), cooldown (s), hold (s a grabbed colleague is held: no feet, no
## attacks, its shield down, its windup broken off), pull (share of the way an ordinary colleague
## is pulled in), damage (x a shot's damage).
## v0.14 (Mark, 17 Dec 2026: "Tentacle: nice, but it doesn't lash out/strike at enemies"):
## strike (s): besides the auto lash at a colleague winding up, the arm strikes the nearest
## colleague in reach every `strike` s, whatever it does (no hold, no pull: a hit and a shove),
## for `strike_damage` x a shot's damage.
const LASH_KEYS := [["reach", 40.0, 400.0], ["cooldown", 0.3, 10.0], ["hold", 0.0, 3.0], ["pull", 0.0, 1.0],
	["damage", 0.0, 10.0], ["auto", 0.5, 20.0], ["strike", 0.3, 10.0], ["strike_damage", 0.0, 10.0]]
## v0.13 melee (Mark, 16 Dec 2026: "Still missing melee options"): with a `swing` the fire button
## swings instead of shooting whenever a colleague or an enemy shot is within `reach` units in
## the `arc` (degrees) round the aim: every colleague in it takes `damage` x a shot's damage and is
## knocked `knockback` units back, every enemy shot in it is swatted away (`deflect` 1). A swing
## takes `rate` x the time of a shot (CoreSim._swing).
## v0.14 (Mark, 17 Dec 2026: "WHERE ARE MY MELEE and ANIME attacks?"): wave (every `wave`-th
## swing also sends a crescent flying along the aim for `wave_damage` x a shot's damage; 1: every
## swing), pull (a share of the way a struck colleague is pulled IN instead of knocked back: a
## lasso), lunge (units the player steps into the swing).
## v0.15 (the four starting kits, docs/design/v0.15 topic 2): dash (the swing is a hop of `dash`
## units along the aim, through colleagues: everyone the body passes is hit once, the player is
## untouchable for the hop; a desk ends it), shock (every `shock`-th swing also sends a shockwave
## round the player: `shock_radius` units, `shock_damage` x a shot's damage, knocked out, shots in
## it swatted), targets (only the `targets` nearest colleagues in the arc are hit; 0: all; an item
## without it hits all, so it never narrows another weapon), chain (the hit jumps on from the
## struck colleague to the next within `chain_range` units, `chain` times (at most the recursion
## depth, spec §5.4), for `chain_damage` x the swing's damage).
const SWING_KEYS := [["reach", 30.0, 200.0], ["arc", 10.0, 360.0], ["damage", 0.1, 20.0], ["knockback", 0.0, 200.0],
	["deflect", 0.0, 1.0], ["rate", 0.3, 4.0], ["wave", 0.0, 10.0], ["wave_damage", 0.1, 20.0], ["pull", 0.0, 1.0],
	["lunge", 0.0, 120.0], ["dash", 0.0, 160.0], ["shock", 0.0, 10.0], ["shock_radius", 20.0, 240.0],
	["shock_damage", 0.1, 20.0], ["targets", 0.0, 12.0], ["chain", 0.0, 6.0], ["chain_range", 10.0, 240.0],
	["chain_damage", 0.05, 4.0],
	# v0.16 the melee families (docs/plans/v0.16.md §2.2): status (a core status id, the one
	# non-number) on every struck colleague with `status_chance`, for `status_time` s (0: its own),
	# on every `status_every`-th swing only when set; `combo`: every n-th swing does `combo_damage` x
	# and stuns `combo_stun` s; `pierce`: a thrust that hits the pierce + 1 nearest in its arc;
	# `parry`: for that many s after a swing, shots coming into its arc are batted back at the
	# shooter as your shots (`parry_damage` x a shot's damage; a swatted shot too when set); `spin`
	# (1): the swing goes all the way round and you walk at `spin_move` x while it lasts; `hold`: s
	# of fire held with a colleague in reach before the swing (only while every carried swing holds);
	# `twin`: two half swings, left now and right `twin` s later.
	["status_chance", 0.0, 1.0], ["status_time", 0.0, 20.0], ["status_every", 0.0, 12.0], ["combo", 0.0, 12.0],
	["combo_damage", 0.1, 10.0], ["combo_stun", 0.0, 2.0], ["pierce", 0.0, 10.0], ["parry", 0.0, 3.0],
	["parry_damage", 0.0, 5.0], ["spin", 0.0, 1.0], ["spin_move", 0.2, 1.0], ["hold", 0.0, 3.0], ["twin", 0.0, 1.0]]
## v0.14 (Mark, 17 Dec 2026: "'AI Bill' boss-health mechanic is OK, but add an item like 'local
## model' that takes some off"): rate (the share of the token rate the room still bills, the
## lowest over the carried items) and boss (the share of the bill's boost to the final boss's hit
## points that stays, the lowest).
const BILL_KEYS := [["rate", 0.0, 1.0], ["boss", 0.0, 1.0]]
## v0.14 the Super Senior meter (Mark: "a super senior (and super senior 2, 3, super senior god,
## super senior god super)"): fill (x how fast freed colleagues fill it, the largest), tier (tiers
## the first transformation skips ahead, the largest), time (seconds added to every transformation).
## v0.15b (design v0.15 topic 1, option A): bar (1: carrying the item gives the run the meter at
## all, when the levels config's `senior` has `needs_item`; a theme's legendary item).
const SENIOR_KEYS := [["fill", 0.1, 5.0], ["tier", 0.0, 4.0], ["time", 0.0, 10.0], ["bar", 0.0, 1.0]]
## v0.15b a legendary item (design v0.15 topic 1, a rare find): the run draws once,
## from its own seeded stream, whether it appears (`chance`), on which floor (`from_floor` to
## `to_floor`, 1-based) and where: the boss room's reward with the share `boss`, else the floor's
## treasure room. It stands on a pedestal of its own (taking it leaves the weapons). An item with
## a `legendary` block has only the pool "legendary", so no chest, shop or offer draws it.
const LEGENDARY_KEYS := [["chance", 0.0, 1.0], ["from_floor", 1.0, 40.0], ["to_floor", 1.0, 40.0], ["boss", 0.0, 1.0]]
## v0.13 the charged beam ("a big beam special"): `charge` s of holding fire fill it, then a beam
## `length` units long and `width` wide burns along the aim for `time` s, `damage` x a shot's
## damage per second to every colleague in it, and clears the enemy shots it crosses (CoreSim._beam).
const BEAM_KEYS := [["charge", 0.5, 20.0], ["length", 100.0, 1200.0], ["width", 6.0, 120.0], ["time", 0.1, 3.0],
	["damage", 0.5, 100.0]]
## v0.13 the hunt ("a hunter must hunt", our own line): every colleague freed within `window` s of
## the last raises the damage by `per_kill` (a share), up to `max`; a hit taken ends the streak.
const HUNT_KEYS := [["per_kill", 0.01, 1.0], ["max", 0.05, 3.0], ["window", 0.5, 15.0]]
## v0.3 start familiars: how a familiar item behaves. guard: orbits the player, stops enemy shots
## and zaps the nearest intruder; shooter: follows the player and throws the player's shots.
## v0.3: orbit (circles close and bumps enemies it touches), aura (puts a status on the enemies
## around it now and then).
const FAMILIAR_KINDS: Array[String] = ["guard", "shooter", "orbit", "aura"]
## v0.2/v0.3 active items (the card button): what pressing it does. The Core knows these effects.
## v0.5 (Mark: "Rechtermuisknop is nu altijd het onboarding item? die moet breder ... shockwaves,
## iets wat je bewaart voor de floor boss of iets wat kan opladen per aantal rooms"):
## shockwave (damage and a push in `radius`), nuke (`share` of every enemy's maximum hit points,
## bosses `boss_share`), heal (`heal` half-hearts), charm (every ordinary enemy charmed `seconds`),
## shield (the player cannot be hurt for `seconds`). How a charge comes back: `rooms` (one per that
## many cleared rooms, default 1), `kills` (one per that many freed colleagues) or `per_floor`
## (all charges back on a new floor, none from rooms: the one you save for the boss).
## v0.7: rush (`seconds` of moveSpeed x `speed` and fire rate x `fire`, then `crash` seconds at
## x `crash_mult`), charge (`seconds` straight ahead at `speed` x the walking speed, ramming for
## `damage` x the player's damage and `knockback`; a wall ends it with `crash` seconds dazed).
## v0.8: turret (a paper-jam turret where the player stands, `seconds` long, throwing one of the
## player's shots at the nearest enemy every `interval` s at `damage` x the player's damage).
## `bubble`: the string key the game shows over the boss a freeze stops (default the card's).
## v0.13 release ("a sword-release style power", our own): for `seconds` every shot also throws a
## blade wave (`damage` x a shot's damage to each colleague it passes, `speed` units/s, `radius`
## units wide), which cuts through enemy shots (CoreSim._update_blades).
const ACTIVE_EFFECTS: Array[String] = ["freeze_enemies", "shockwave", "nuke", "heal", "charm", "shield", "rush", "charge", "turret", "release"]
const ACTIVE_KEYS: Array[String] = ["effect", "seconds", "charges", "rooms", "kills", "per_floor", "damage", "radius", "share", "boss_share", "heal",
	"speed", "fire", "crash", "crash_mult", "knockback", "interval", "bubble"]
const REQUIRED: Array[String] = ["id", "theme", "name", "flavor", "type", "quality", "pools", "tags"]
## v0.3 `wear`: a key of the theme's wearables (theme.json "wear"): the player wears it while the
## item is carried (Mark: "Changes in appearance on the main character").
const VISUAL_KEYS: Array[String] = ["sprite", "projectileTint", "projectileSprite", "wear"]
const SPRITE_KEYS: Array[String] = ["skin", "fits", "orient", "trail"]
## The player's signal orange (style guide §2), never a projectile tint.
const PLAYER_ORANGE := "#FF9F1C"
const FLAT_RANGE := 1000.0
const MULT_MIN := 0.01
const MULT_MAX := 10.0
## Skin length on the game grid (docs/reference/item-schema.md says why the range starts at 12).
const SKIN_MIN_LENGTH := 12
const SKIN_MAX_LENGTH := 24

static var _id_re := RegEx.create_from_string("^[a-z][a-z0-9_]*$")
static var _key_re := RegEx.create_from_string("^[A-Z][A-Z0-9_]*$")
static var _tag_re := RegEx.create_from_string("^[a-z0-9_]+(:[a-z0-9_]+)?$")
static var _color_re := RegEx.create_from_string("^#[0-9A-Fa-f]{6}$")


## Errors for one item (empty = valid). ctx keys, all optional: theme (String, the expected
## `theme` value), file_exists (Callable(rel_path) -> bool), has_string (Callable(key) -> bool),
## image_size (Callable(rel_path) -> Vector2i), trails (Array of the trail names the theme draws).
static func validate(d, ctx: Dictionary = {}) -> Array[String]:
	var e: Array[String] = []
	if not d is Dictionary:
		e.append("the item is not a JSON object")
		return e
	var where: String = str(d.get("id", "?"))
	for key in d:
		if key not in TOP_KEYS:
			e.append("%s: unknown field \"%s\"" % [where, key])
	for key in REQUIRED:
		if not d.has(key):
			e.append("%s: missing field \"%s\"" % [where, key])
	if not e.is_empty():
		return e
	if not d["id"] is String or _id_re.search(d["id"]) == null:
		e.append("%s: id must be lower_snake_case" % where)
	if not d["theme"] is String or (ctx.has("theme") and d["theme"] != ctx["theme"]):
		e.append("%s: theme must be \"%s\"" % [where, ctx.get("theme", "a string")])
	for key in ["name", "flavor"]:
		var v = d[key]
		if not v is String or _key_re.search(v) == null:
			e.append("%s: %s must be a translation key (UPPER_SNAKE_CASE), not text" % [where, key])
		elif ctx.has("has_string") and not ctx["has_string"].call(v):
			e.append("%s: %s key %s is not in the theme's string table" % [where, key, v])
	if d["type"] not in TYPES:
		e.append("%s: type must be one of %s" % [where, TYPES])
	if not _is_int(d["quality"]) or int(d["quality"]) < 0 or int(d["quality"]) > 4:
		e.append("%s: quality must be a whole number 0-4" % where)
	if not d["pools"] is Array or d["pools"].is_empty():
		e.append("%s: pools must be a non-empty array" % where)
	else:
		for pool in d["pools"]:
			if pool not in POOLS:
				e.append("%s: unknown pool \"%s\"" % [where, pool])
	if not d["tags"] is Array:
		e.append("%s: tags must be an array" % where)
	else:
		for tag in d["tags"]:
			if not tag is String or _tag_re.search(tag) == null:
				e.append("%s: tag \"%s\" must look like word or kind:word" % [where, tag])
	if d.has("unlock") and not d["unlock"] is String:
		e.append("%s: unlock must be a string" % where)
	if d.has("stats"):
		_check_stats(d["stats"], where, e)
	# Lore phase 3: `rotate`, 2-8 stat blocks; one counts per floor (The Thousandth Mask).
	if d.has("rotate"):
		if not d["rotate"] is Array or d["rotate"].size() < 2 or d["rotate"].size() > 8:
			e.append("%s: rotate must be a list of 2-8 stat blocks" % where)
		else:
			for blk in d["rotate"]:
				_check_stats(blk, where + " rotate", e)
	if d.has("modules"):
		_check_modules(d["modules"], where, e)
	if d.has("visual"):
		_check_visual(d["visual"], where, ctx, e)
	if d.has("active"):
		_check_active(d["active"], d.get("type", ""), where, e)
	if d.has("familiar"):
		_check_familiar(d["familiar"], d.get("type", ""), where, ctx, e)
	if d.has("movement"):
		_check_movement(d["movement"], where, e)
	if d.has("lash"):
		_check_keys(d["lash"], "lash", LASH_KEYS, where, e)
	if d.has("swing"):
		var sw = d["swing"]
		if sw is Dictionary and sw.has("status"):
			if str(sw["status"]) not in StatusTable.CORE_IDS:
				e.append("%s: swing.status %s is not a core status" % [where, sw["status"]])
			sw = sw.duplicate()
			sw.erase("status")
		_check_keys(sw, "swing", SWING_KEYS, where, e)
	if d.has("beam"):
		_check_keys(d["beam"], "beam", BEAM_KEYS, where, e)
	if d.has("hunt"):
		_check_keys(d["hunt"], "hunt", HUNT_KEYS, where, e)
	if d.has("bill"):
		_check_keys(d["bill"], "bill", BILL_KEYS, where, e)
	if d.has("senior"):
		_check_keys(d["senior"], "senior", SENIOR_KEYS, where, e)
	if d.has("triggers"):
		_check_triggers(d["triggers"], where, e)
	if d.has("statusMods"):
		_check_status_mods(d["statusMods"], where, e)
	if d.has("legendary"):
		_check_keys(d["legendary"], "legendary", LEGENDARY_KEYS, where, e)
		var lg = d["legendary"]
		if lg is Dictionary and float(lg.get("to_floor", 40.0)) < float(lg.get("from_floor", 1.0)):
			e.append("%s: legendary.to_floor is before from_floor" % where)
	var legend_pool: bool = d["pools"] is Array and "legendary" in d["pools"]
	if legend_pool != d.has("legendary") or (legend_pool and d["pools"].size() != 1):
		e.append("%s: a legendary item has a legendary block and the one pool \"legendary\"" % where)
	return e


## Errors for a whole set: every item, plus duplicate ids.
static func validate_all(items: Array, ctx: Dictionary = {}) -> Array[String]:
	var e: Array[String] = []
	var seen := {}
	for d in items:
		e.append_array(validate(d, ctx))
		if d is Dictionary and d.has("id"):
			if seen.has(d["id"]):
				e.append("%s: duplicate id" % d["id"])
			seen[d["id"]] = true
	return e


static func _check_stats(stats, where: String, e: Array[String]) -> void:
	if not stats is Dictionary:
		e.append("%s: stats must be an object" % where)
		return
	for stat in stats:
		if stat not in StatBlock.NAMES:
			e.append("%s: unknown stat \"%s\" (known: %s)" % [where, stat, StatBlock.NAMES])
			continue
		var s = stats[stat]
		if not s is Dictionary or s.is_empty():
			e.append("%s: stats.%s must be an object with flat and/or mult" % [where, stat])
			continue
		for k in s:
			if k not in ["flat", "mult"]:
				e.append("%s: stats.%s has unknown key \"%s\"" % [where, stat, k])
			elif not _is_number(s[k]):
				e.append("%s: stats.%s.%s must be a number" % [where, stat, k])
			elif k == "flat" and absf(s[k]) > FLAT_RANGE:
				e.append("%s: stats.%s.flat is outside +-%d" % [where, stat, FLAT_RANGE])
			elif k == "mult" and (s[k] < MULT_MIN or s[k] > MULT_MAX):
				e.append("%s: stats.%s.mult must be %s-%s" % [where, stat, MULT_MIN, MULT_MAX])


static func _check_modules(mods, where: String, e: Array[String]) -> void:
	if not mods is Array:
		e.append("%s: modules must be an array" % where)
		return
	for m in mods:
		if not m is Dictionary:
			e.append("%s: a module entry is not an object" % where)
			continue
		for k in m:
			if k not in ["hook", "module", "params"]:
				e.append("%s: module entry has unknown key \"%s\"" % [where, k])
		var mid = m.get("module", "")
		if not ModuleRegistry.has(mid):
			e.append("%s: unknown module \"%s\" (known: %s)" % [where, mid, ModuleRegistry.ids()])
			continue
		var spec := ModuleRegistry.spec(mid)
		if m.get("hook", "") not in spec["hooks"]:
			e.append("%s: module %s cannot sit on hook \"%s\" (allowed: %s)" % [where, mid, m.get("hook", ""), spec["hooks"]])
		var params = m.get("params", {})
		if not params is Dictionary:
			e.append("%s: %s.params must be an object" % [where, mid])
			continue
		var specs: Dictionary = spec["params"]
		for key in params:
			if not specs.has(key):
				e.append("%s: %s has no param \"%s\" (known: %s)" % [where, mid, key, specs.keys()])
				continue
			var ps: Array = specs[key]
			var v = params[key]
			match ps[0]:
				"int":
					if not _is_int(v) or v < ps[1] or v > ps[2]:
						e.append("%s: %s.%s must be a whole number %s-%s" % [where, mid, key, ps[1], ps[2]])
				"float":
					if not _is_number(v) or v < ps[1] or v > ps[2]:
						e.append("%s: %s.%s must be a number %s-%s" % [where, mid, key, ps[1], ps[2]])
				"status":
					if v not in StatusTable.CORE_IDS:
						e.append("%s: %s.%s must be a core status id %s" % [where, mid, key, StatusTable.CORE_IDS])


static func _check_active(a, type: String, where: String, e: Array[String]) -> void:
	if type != "active":
		e.append("%s: only an item of type active has an active effect" % where)
	if not a is Dictionary:
		e.append("%s: active must be an object" % where)
		return
	for k in a:
		if k not in ACTIVE_KEYS:
			e.append("%s: active has unknown key \"%s\"" % [where, k])
	for k in ["rooms", "kills"]:
		if a.has(k) and (not _is_int(a[k]) or int(a[k]) < 1 or int(a[k]) > 60):
			e.append("%s: active.%s must be a whole number 1-60" % [where, k])
	if a.has("per_floor") and not a["per_floor"] is bool:
		e.append("%s: active.per_floor must be true or false" % where)
	for k in ["damage", "radius", "share", "boss_share", "heal", "knockback"]:
		if a.has(k) and (not _is_number(a[k]) or is_nan(float(a[k])) or float(a[k]) < 0.0 or float(a[k]) > 1000.0):
			e.append("%s: active.%s must be a number 0-1000" % [where, k])
	# v0.7 rush and charge: speeds and the crash, in sane ranges (a charge at 5x is a teleport).
	for k in [["speed", 0.1, 4.0], ["fire", 0.1, 4.0], ["crash", 0.0, 10.0], ["crash_mult", 0.1, 1.0], ["interval", 0.2, 10.0]]:
		if a.has(k[0]) and (not _is_number(a[k[0]]) or is_nan(float(a[k[0]])) or float(a[k[0]]) < k[1] or float(a[k[0]]) > k[2]):
			e.append("%s: active.%s must be a number %s-%s" % [where, k[0], str(k[1]), str(k[2])])
	if a.has("bubble") and (not a["bubble"] is String or not str(a["bubble"]).to_upper() == str(a["bubble"])):
		e.append("%s: active.bubble must be a string key in capitals" % where)
	if a.get("effect", "") not in ACTIVE_EFFECTS:
		e.append("%s: active.effect must be one of %s" % [where, ACTIVE_EFFECTS])
	var secs = a.get("seconds", null)
	if not _is_number(secs) or is_nan(float(secs)) or float(secs) <= 0.0 or float(secs) > 30.0:
		e.append("%s: active.seconds must be a number above 0 and at most 30" % where)
	var charges = a.get("charges", null)
	if not _is_int(charges) or int(charges) < 1 or int(charges) > 12:
		e.append("%s: active.charges must be a whole number 1-12" % where)


static func _check_keys(m, name: String, keys: Array, where: String, e: Array[String]) -> void:
	if not m is Dictionary or m.is_empty():
		e.append("%s: %s must be a non-empty object" % [where, name])
		return
	var known := {}
	for k in keys:
		known[k[0]] = k
	for k in m:
		if not known.has(k):
			e.append("%s: %s has unknown key \"%s\"" % [where, name, k])
		elif not _is_number(m[k]) or float(m[k]) < known[k][1] or float(m[k]) > known[k][2]:
			e.append("%s: %s.%s must be a number %s-%s" % [where, name, k, str(known[k][1]), str(known[k][2])])


static func _check_triggers(list, where: String, e: Array[String]) -> void:
	if not list is Array:
		e.append("%s: triggers must be an array" % where)
		return
	for t in list:
		if not t is Dictionary:
			e.append("%s: a trigger must be an object" % where)
			continue
		if str(t.get("on", "")) not in TRIGGER_ONS:
			e.append("%s: trigger on must be one of %s" % [where, TRIGGER_ONS])
		if str(t.get("status", "")) not in StatusTable.CORE_IDS:
			e.append("%s: trigger status %s is not a core status" % [where, t.get("status", "")])
		for key in t:
			if key in ["on", "status"]:
				continue
			if key == "zone":
				_check_keys(t["zone"], "trigger zone", ZONE_KEYS, where, e)
				continue
			var spec = null
			for row in TRIGGER_KEYS:
				if row[0] == key:
					spec = row
			if spec == null:
				e.append("%s: unknown trigger field \"%s\"" % [where, key])
			elif not _is_number(t[key]) or float(t[key]) < spec[1] or float(t[key]) > spec[2]:
				e.append("%s: trigger %s must be a number %s-%s" % [where, key, spec[1], spec[2]])


static func _check_status_mods(m, where: String, e: Array[String]) -> void:
	if not m is Dictionary:
		e.append("%s: statusMods must be an object" % where)
		return
	for key in m:
		if key not in STATUS_MOD_KEYS:
			e.append("%s: unknown statusMods field \"%s\"" % [where, key])
			continue
		if key == "immune":
			if not m[key] is Array:
				e.append("%s: statusMods.immune must be a list of status ids" % where)
				continue
			for sid in m[key]:
				if str(sid) not in StatusTable.CORE_IDS:
					e.append("%s: statusMods.immune names an unknown status %s" % [where, sid])
			continue
		if not m[key] is Dictionary:
			e.append("%s: statusMods.%s must be an object" % [where, key])
			continue
		for sid in m[key]:
			if str(sid) not in StatusTable.CORE_IDS:
				e.append("%s: statusMods.%s names an unknown status %s" % [where, key, sid])
			elif not _is_number(m[key][sid]) or float(m[key][sid]) < 0.05 or float(m[key][sid]) > 10.0:
				e.append("%s: statusMods.%s.%s must be a number 0.05-10" % [where, key, sid])


static func _check_movement(m, where: String, e: Array[String]) -> void:
	if not m is Dictionary or m.is_empty():
		e.append("%s: movement must be a non-empty object" % where)
		return
	var known := {}
	for k in MOVEMENT_KEYS:
		known[k[0]] = k
	for k in m:
		if not known.has(k):
			e.append("%s: movement has unknown key \"%s\"" % [where, k])
		elif not _is_number(m[k]) or float(m[k]) < known[k][1] or float(m[k]) > known[k][2]:
			e.append("%s: movement.%s must be a number %s-%s" % [where, k, str(known[k][1]), str(known[k][2])])


static func _check_familiar(f, type: String, where: String, ctx: Dictionary, e: Array[String]) -> void:
	if type != "familiar":
		e.append("%s: only an item of type familiar has a familiar" % where)
	if not f is Dictionary:
		e.append("%s: familiar must be an object" % where)
		return
	for k in f:
		if k not in ["kind", "interval", "damageMult", "sprite", "burst", "spread", "radius", "status", "seconds"]:
			e.append("%s: familiar has unknown key \"%s\"" % [where, k])
	if f.get("kind", "") not in FAMILIAR_KINDS:
		e.append("%s: familiar.kind must be one of %s" % [where, FAMILIAR_KINDS])
	var iv = f.get("interval", 1.0)
	if not _is_number(iv) or is_nan(float(iv)) or float(iv) < 0.2 or float(iv) > 10.0:
		e.append("%s: familiar.interval must be 0.2-10 s" % where)
	var dm = f.get("damageMult", 1.0)
	if not _is_number(dm) or is_nan(float(dm)) or float(dm) < 0.0 or float(dm) > 10.0:
		e.append("%s: familiar.damageMult must be 0-10" % where)
	if f.has("sprite"):
		_check_png(f["sprite"], "familiar.sprite", where, ctx, e)
	# v0.3: a shooter's burst (1-5 shots, spread in degrees), an orbit's or aura's radius, an
	# aura's status and how long it lasts.
	var b = f.get("burst", 1)
	if not _is_number(b) or int(b) < 1 or int(b) > 5:
		e.append("%s: familiar.burst must be 1-5" % where)
	var sp = f.get("spread", 0.0)
	if not _is_number(sp) or is_nan(float(sp)) or float(sp) < 0.0 or float(sp) > 90.0:
		e.append("%s: familiar.spread must be 0-90 degrees" % where)
	var rad = f.get("radius", 48.0)
	if not _is_number(rad) or is_nan(float(rad)) or float(rad) < 8.0 or float(rad) > 240.0:
		e.append("%s: familiar.radius must be 8-240" % where)
	if f.get("kind", "") == "aura" and not StatusTable.CORE_IDS.has(str(f.get("status", ""))):
		e.append("%s: an aura familiar needs a status (one of %s)" % [where, StatusTable.CORE_IDS])
	var secs = f.get("seconds", 2.0)
	if not _is_number(secs) or is_nan(float(secs)) or float(secs) < 0.1 or float(secs) > 10.0:
		e.append("%s: familiar.seconds must be 0.1-10" % where)


static func _check_visual(vis, where: String, ctx: Dictionary, e: Array[String]) -> void:
	if not vis is Dictionary:
		e.append("%s: visual must be an object" % where)
		return
	for k in vis:
		if k not in VISUAL_KEYS:
			e.append("%s: visual has unknown key \"%s\"" % [where, k])
	if vis.has("sprite"):
		_check_png(vis["sprite"], "visual.sprite", where, ctx, e)
	if vis.has("wear") and not (vis["wear"] is String and _id_re.search(vis["wear"]) != null):
		e.append("%s: visual.wear must be a lower-case key" % where)
	if vis.has("projectileTint"):
		var err := tint_error(vis["projectileTint"])
		if not err.is_empty():
			e.append("%s: visual.projectileTint %s" % [where, err])
	if vis.has("projectileSprite") and vis["projectileSprite"] != null:
		var ps = vis["projectileSprite"]
		if not ps is Dictionary:
			e.append("%s: visual.projectileSprite must be an object" % where)
			return
		for k in ps:
			if k not in SPRITE_KEYS:
				e.append("%s: projectileSprite has unknown key \"%s\"" % [where, k])
		for k in ["skin", "fits", "orient"]:
			if not ps.has(k):
				e.append("%s: projectileSprite needs \"%s\"" % [where, k])
		if ps.has("skin") and _check_png(ps["skin"], "projectileSprite.skin", where, ctx, e):
			if ctx.has("image_size"):
				var size: Vector2i = ctx["image_size"].call(ps["skin"])
				if size.x < SKIN_MIN_LENGTH or size.x > SKIN_MAX_LENGTH:
					e.append("%s: projectileSprite.skin is %d px long, must be %d-%d" % [where, size.x, SKIN_MIN_LENGTH, SKIN_MAX_LENGTH])
		if ps.has("fits"):
			if not ps["fits"] is Array or ps["fits"].is_empty():
				e.append("%s: projectileSprite.fits must be a non-empty array" % where)
			else:
				for mode in ps["fits"]:
					if mode not in RENDER_MODES:
						e.append("%s: projectileSprite.fits has unknown render mode \"%s\"" % [where, mode])
		if ps.has("orient") and ps["orient"] not in ORIENTS:
			e.append("%s: projectileSprite.orient must be one of %s" % [where, ORIENTS])
		var trail = ps.get("trail", null)
		if trail != null:
			if not trail is String or _id_re.search(trail) == null:
				e.append("%s: projectileSprite.trail must be null or a lower_snake_case trail name" % where)
			elif ctx.has("trails") and trail not in ctx["trails"]:
				e.append("%s: projectileSprite.trail \"%s\" is not a trail the theme draws %s" % [where, trail, ctx["trails"]])


## Style guide §4.2: a tint is light (HSL lightness >= 70 %), never in the enemy magenta's hues
## (300-360 and 0-20 degrees) and never the player's orange.
static func tint_error(tint) -> String:
	if not tint is String or _color_re.search(tint) == null:
		return "must be #RRGGBB"
	if tint.to_upper() == PLAYER_ORANGE:
		return "is the player's signal orange"
	var c := Color(tint)
	var lightness := (maxf(c.r, maxf(c.g, c.b)) + minf(c.r, minf(c.g, c.b))) / 2.0
	if lightness < 0.7:
		return "is too dark (lightness %d %%, needs 70 %%)" % roundi(lightness * 100.0)
	var hue := c.h * 360.0
	if c.s > 0.0 and (hue >= 300.0 or hue <= 20.0):
		return "is in the enemy-shot magenta range (hue %d)" % roundi(hue)
	return ""


static func _check_png(path, field: String, where: String, ctx: Dictionary, e: Array[String]) -> bool:
	if not path is String or not path.ends_with(".png") or path.begins_with("/") or path.contains(".."):
		e.append("%s: %s must be a theme-relative .png path" % [where, field])
		return false
	if ctx.has("file_exists") and not ctx["file_exists"].call(path):
		e.append("%s: %s file %s does not exist in the theme" % [where, field, path])
		return false
	return true


static func _is_number(v) -> bool:
	return (typeof(v) == TYPE_FLOAT and is_finite(v)) or typeof(v) == TYPE_INT


static func _is_int(v) -> bool:
	return typeof(v) == TYPE_INT or (typeof(v) == TYPE_FLOAT and is_finite(v) and v == floorf(v))
