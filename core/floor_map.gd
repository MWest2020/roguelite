class_name FloorMap
extends RefCounted
## One floor of the run (v0.2, Mark's playtest of 4 Dec 2026: "Rooms connected to a floor. Floor
## has a Boss before going up"): rooms on a grid, joined by doors where two rooms touch. Kinds:
## "start" (no enemies), "normal" (one wave), "treasure" (pick 1 of 3 weapons, no enemies) and
## "boss" (the floor's boss; the way up appears when it is freed).
##
## Manageable chaos (AGENTS.md rule 10): the floor's shape, which dead end is the treasure room
## and which the boss room, every room's furniture and wave, the boss, the weapons on offer, the
## reward of each room and what each chest holds are all drawn here, when the floor is made, from
## the layout and loot streams, in a fixed order. So the same seed gives the same floor and the
## same offers, whatever order the player walks the rooms in or how the fights go.
## The Core never knows what an item or an enemy is called; items are ItemDefs (data) and the
## boss is an index into the caller's enemy types.

const GRID := 9
const START := Vector2i(4, 4)
## Door d of a room leads to the room at cell + STEP[d] (0 top, 1 right, 2 bottom, 3 left, as in
## RoomLayout.doors).
const STEP: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
const OFFER := 3
## Room reward odds (loot stream), cumulative: uptime (heal), firewall (shield), chest, else nothing.
## The defaults; the run reads Tuning.reward_odds (the balance file can change them).
const REWARD_ODDS := [["heal", 0.28], ["shield", 0.46], ["chest", 0.72]]
## A chest holds a passive item with this chance (when the pool has one left), else two pickups.
const CHEST_ITEM_CHANCE := 0.6


class Room:
	var id := 0
	var cell := Vector2i.ZERO
	var kind := "normal"
	## Bit d set: door d leads to a neighbour.
	var mask := 0
	var layout: RoomLayout
	var visited := false
	var cleared := false
	## What clearing the room gives (normal rooms): "", "heal", "shield" or "chest".
	var reward := ""
	## A chest's content: an ItemDef, or null for two pickups (chest_pickups).
	var chest_item: ItemDef = null
	var chest_pickups: Array[String] = []
	## Weapons on the pedestals (treasure room, and the boss room after the boss).
	var offer: Array[ItemDef] = []
	## v0.15b a legendary item on a pedestal of its own (CoreSim places it after generate).
	var legendary: ItemDef = null
	## Which lore text the room's terminal shows (an index the game maps to its strings).
	var lore := 0
	## The pickups left in the room (CoreSim.Pickup), kept while the player is elsewhere.
	var pickups: Array = []
	## v0.3 elite rooms: the index of the band's elite group this room holds (-1: an ordinary
	## room), and the hit-point factor of that group.
	var elite := -1
	var elite_hp := 1.0
	## v0.9: the room holds spawners (_draw_spawners) and a thinner wave.
	var spawners := false
	## v0.4 congregation lore rooms: an elite group with `lore` holds no wave; the room is calm, has
	## the Greats' note in its middle and leaves a chest.
	var congregation := false
	## v0.3 notes: [kind, position (Vector2), text index, obstacle index or -1] the player can read.
	var notes: Array = []
	## v0.5 economy (Mark: "Elke floor moet iets van een canteen hebben, een shop ... geld ... maar
	## maak het schaars. Kan ook gebruikt worden voor vending machines"): the canteen's stock
	## ([kind "item"|"heal"|"shield", ItemDef or null, price]); a vending machine (its spot, or
	## Vector2.INF: none) and what it gives, in order ("heal", "shield", "coins", "dud").
	var shop: Array = []
	var vending_at := Vector2.INF
	var vending: Array[String] = []
	## v0.5 the make-or-break room (kind "review"): the envelope's outcome, drawn now: good (an
	## item and money) or bad ("ambush": a champion group, "paycut": half the budget, "hurt").
	var review_good := false
	var review_bad := ""
	var review_item: ItemDef = null
	## v0.5 NPCs: "" or "concierge" (a small quest) or "holdout" (a trade), where they stand, the
	## quest's size or the trade's price, and the concierge's reward.
	var npc := ""
	var npc_at := Vector2.INF
	var npc_value := 0
	var npc_item: ItemDef = null


## v0.5 floor shapes: "sprawl" (a new room may grow from any room: the v0.4 floors), "corridor"
## (mostly from the newest rooms: long winding halls with side rooms) and "hub" (mostly from the
## rooms near the start: a bushy floor of short branches).
const SHAPES: Array[String] = ["sprawl", "corridor", "hub"]

var index := 0
var shape := "sprawl"
var rooms: Array[Room] = []
var boss_type := -1
## v0.3: every boss of the floor (the board floor has two); boss_type is the first.
var bosses: Array[int] = []
var _by_cell := {}


## rng: the run's streams. `enemy_types`: how many ordinary (non-boss) enemy types there are;
## `boss_types`: indices of the boss types in the caller's list. `weapons` and `passives`: the item
## pools to draw offers and chest items from (already without the items the player holds).
## `lore_count`: how many lore texts the theme has.
static func generate(rng: RngStreams, floor_index: int, cfg: Dictionary) -> FloorMap:
	var f := FloorMap.new()
	f.index = floor_index
	# v0.5 (Mark: "floors ook [meer random]"; a run of 20-40 minutes): the size wobbles per floor
	# and grows slower (7 + i, at most 12; v0.4: 7 + 2i up to 16), and each floor grows in one of
	# three shapes (SHAPES), all from the layout stream.
	var want: int = int(cfg.get("rooms", 7)) + int(floor_index * float(cfg.get("rooms_growth", 2.0)))
	var wobble := int(cfg.get("rooms_wobble", 0))
	if wobble > 0:
		want += rng.layout.randi_range(-wobble, wobble)
	want = clampi(want, 5, int(cfg.get("rooms_max", 16)))
	if cfg.get("shapes", false):
		f.shape = SHAPES[rng.layout.randi_range(0, SHAPES.size() - 1)]
	f._grow(rng.layout, want, 2 + (1 if cfg.get("canteen", false) else 0))
	f._assign_kinds(rng.layout)
	f._assign_extra_kinds(rng.layout, cfg, floor_index)
	var templates: Array = cfg.get("room_templates", [])
	var waves: Array = cfg.get("wave_sizes", [9])
	var enemy_types: int = cfg.get("enemy_types", 1)
	var lore_count: int = maxi(1, int(cfg.get("lore_count", 1)))
	var boss_types: Array = cfg.get("boss_types", [])
	if not boss_types.is_empty():
		# v0.5 (Mark: "Bosses moeten meer random"): a band names a pool of bosses (a boss listed
		# twice is twice as likely); each seat draws one the run has not met (`avoid_bosses`) and
		# this floor has not seated yet, then one this floor has not seated, then any (agy's review
		# of #49: count distinct bosses, not weighted entries).
		var avoid: Array = cfg.get("avoid_bosses", [])
		for k in maxi(int(cfg.get("boss_count", 1)), 1):
			var left := boss_types.filter(func(b): return not b in avoid and not b in f.bosses)
			if left.is_empty():
				left = boss_types.filter(func(b): return not b in f.bosses)
			if left.is_empty():
				left = boss_types
			f.bosses.append(int(left[rng.layout.randi_range(0, left.size() - 1)]))
		f.boss_type = f.bosses[0]
	var screens: Array = cfg.get("screens", [1, 2])
	# v0.13 (Mark, 16 Dec 2026: "Room sizing: sometimes a toilet, a hallway?"): `room_shapes`
	# {shape: chance} turns an ordinary fight room into a small one (closet) or a hallway (hall),
	# RoomLayout.SHAPES; drawn from the layout stream only when the theme asks for it.
	var shapes: Dictionary = cfg.get("room_shapes", {})
	for r in f.rooms:
		var w: Array = waves if r.kind == "normal" else []
		var shape := ""
		if r.kind == "normal" and not shapes.is_empty():
			var roll := rng.layout.randf()
			for sh in RoomLayout.SHAPES:
				var ch := float(shapes.get(sh, 0.0))
				if roll < ch:
					shape = sh
					break
				roll -= ch
		if not shape.is_empty():
			var scaled: Array = []
			for n in w:
				scaled.append(maxi(int(round(int(n) * float(RoomLayout.SHAPE_WAVE[shape]))), 2))
			w = scaled
		var opts := {"terminal": true, "screens": rng.layout.randi_range(int(screens[0]), int(screens[1])) if r.kind == "normal" else 0,
			"door_mask": r.mask, "clear_centre": r.kind != "normal", "types": cfg.get("types", []), "squads": cfg.get("squads", []),
			"shape": shape, "desks": cfg.get("desks", [2, 4])}
		# The treasure and boss rooms keep their middle free (pedestals, the boss fight).
		var t: Array = templates if (r.kind == "normal" or r.kind == "start") and shape.is_empty() else []
		if r.kind == "review":
			w = []
		r.layout = RoomLayout.generate(rng.layout, floor_index * 64 + r.id, enemy_types, w, t, opts)
		r.lore = rng.layout.randi_range(0, lore_count - 1)
	f._draw_elites(rng.layout, cfg.get("elite", {}))
	f._draw_notes(rng.layout, cfg.get("notes", []))
	f._draw_computers(rng.layout, cfg.get("computers", []))
	f._draw_loot(rng.loot, cfg.get("weapons", []), cfg.get("passives", []))
	f._draw_economy(rng, cfg)
	f._draw_spawners(rng.layout, cfg.get("spawners", {}))
	# Lore phase 2: drawn last, so a band without vents draws exactly as before.
	f._draw_vents(rng.layout, cfg.get("vents", {}))
	return f


## v0.9 (Mark's playtest, 14 Dec 2026, #61: "Moet nog moeilijker, kamers vaak minder enemies, meer
## champignons die enemies spawnen vanaf floor 4"): a band's `spawners` {chance, count [min, max],
## keep, type} turn an ordinary normal room (no champions, no congregation) into a thinner room
## with one or more spawners: the wave keeps `keep` of its colleagues (at least one), and `count`
## spawners of `type` stand at spawn points, calling colleagues of the floor until they are gone.
## Drawn last, from the layout stream, and only on bands that have it: floors without spawners
## (1-3) generate exactly as before.
func _draw_spawners(rng: RandomNumberGenerator, cfg: Dictionary) -> void:
	var chance := float(cfg.get("chance", 0.0))
	var t := int(cfg.get("type", -1))
	if chance <= 0.0 or t < 0:
		return
	var count: Array = cfg.get("count", [1, 1])
	var keep := float(cfg.get("keep", 1.0))
	for r in rooms:
		if r.kind != "normal" or r.elite >= 0 or r.congregation or r.layout.waves.is_empty():
			continue
		if rng.randf() >= chance:
			continue
		var wave: Array = r.layout.waves[0]
		var kept := wave.slice(0, maxi(int(ceil(wave.size() * keep)), 1))
		var placed: Array[Vector2i] = []
		for k in rng.randi_range(int(count[0]), int(count[maxi(count.size() - 1, 0)])):
			# Two spawners never share a spot (agy's review: speed-0 bodies are never pushed apart,
			# two on one point would read as one with twice the calls).
			var at := r.layout._spawn_point(rng)
			for tries in 6:
				if placed.all(func(q): return Vector2(q).distance_to(Vector2(at)) >= 80.0):
					break
				at = r.layout._spawn_point(rng)
			placed.append(at)
			kept.append([t, at])
		r.layout.waves[0] = kept
		r.spawners = true


## v0.3 elite rooms (Mark's playtest: "rooms with 3 managers on floor 10ish"): each normal room
## becomes one with the chance `elite.chance`; its wave is then one of `elite.groups` ({types:
## [type indices], hp: factor}) at spawn points of the room. Drawn after every room's layout (the
## layout stream), so the rooms themselves do not change.
## Where a congregation's lectern stands: the middle of the room, below the Greats around it.
const LORE_SPOT := Vector2(480, 330)


func _draw_elites(rng: RandomNumberGenerator, elite: Dictionary) -> void:
	var groups: Array = elite.get("groups", [])
	var chance := float(elite.get("chance", 0.0))
	if groups.is_empty() or chance <= 0.0:
		return
	# Lore phase 2: a group marked `fixed_only` is never drawn by chance; elite.fixed {group}
	# places it once per floor in the normal room nearest the boss (the test lab on the way).
	var drawable: Array = []
	for k in groups.size():
		if not groups[k].get("fixed_only", false):
			drawable.append(k)
	for r in rooms:
		if r.kind != "normal" or rng.randf() >= chance:
			continue
		if drawable.size() == groups.size():
			r.elite = rng.randi_range(0, groups.size() - 1)
		else:
			r.elite = int(drawable[rng.randi_range(0, drawable.size() - 1)])
		var g: Dictionary = groups[r.elite]
		r.elite_hp = float(g.get("hp", 1.0))
		if g.has("lore"):
			r.congregation = true
			r.layout.waves = []
			# The lectern stands in the middle when the furniture leaves room for it (the Greats
			# gather around it), else on a free spot of open floor.
			var at := LORE_SPOT
			for o in r.layout.obstacles:
				if Rect2(o).grow(40).has_point(LORE_SPOT):
					at = r.layout.note_spot(rng, false, [])
					break
			r.notes.append([str(g["lore"]), LORE_SPOT if at == Vector2.INF else at, rng.randi_range(0, maxi(int(g.get("lore_count", 1)) - 1, 0)), -1])
			continue
		var wave := []
		for t in g.get("types", []):
			wave.append([int(t), r.layout._spawn_point(rng)])
		r.layout.waves = [wave]
	var fixed: Dictionary = elite.get("fixed", {})
	if fixed.has("group") and int(fixed["group"]) < groups.size():
		var boss_id := -1
		for r in rooms:
			if r.kind == "boss":
				boss_id = r.id
		# The normal room nearest the boss room (steps from it), a full room rather than a closet,
		# one no chance champion took, then the lower id. No draw.
		var dist := distances_from(boss_id if boss_id >= 0 else 0)
		var pick: Room = null
		var best := []
		for r in rooms:
			if r.kind != "normal" or r.congregation:
				continue
			var key := [dist[r.id] if r.id < dist.size() and dist[r.id] >= 0 else 999,
				0 if r.layout.shape.is_empty() else 1, 0 if r.elite < 0 else 1, r.id]
			if pick == null or key < best:
				pick = r
				best = key
		if pick != null:
			# The lab is cleared of its computers: the mid-boss's rush and rings need a fair room.
			for i in pick.layout.breakable.size():
				if pick.layout.breakable[i] != 0:
					pick.layout.remove_obstacle(i)
			pick.elite = int(fixed["group"])
			var g: Dictionary = groups[pick.elite]
			pick.elite_hp = float(g.get("hp", 1.0))
			var wave := []
			for t in g.get("types", []):
				wave.append([int(t), pick.layout._spawn_point(rng)])
			pick.layout.waves = [wave]


## v0.3 computers: `kinds` is [[weight, note kind or "", text count], ...]; every breakable
## screen gets a kind by weight (the game draws a flat screen, a CRT, a tower PC or a suspicious
## monitor). A kind with a note kind carries a readable note on it that goes when it bursts.
func _draw_computers(rng: RandomNumberGenerator, kinds: Array) -> void:
	if kinds.is_empty():
		return
	var total := 0.0
	for k in kinds:
		total += float(k[0])
	for r in rooms:
		for i in r.layout.breakable.size():
			if r.layout.breakable[i] == 0:
				continue
			var roll := rng.randf() * total
			var pick := kinds.size() - 1
			for j in kinds.size():
				roll -= float(kinds[j][0])
				if roll < 0.0:
					pick = j
					break
			r.layout.screen_kind[i] = pick
			# v0.5: a kind may carry its note only now and then (kinds[pick][3], default always).
			if str(kinds[pick][1]) != "" and kinds[pick].size() > 3 and rng.randf() >= float(kinds[pick][3]):
				continue
			if str(kinds[pick][1]) != "":
				r.notes.append([str(kinds[pick][1]), Vector2(r.layout.obstacles[i].get_center()) + Vector2(0, 20), rng.randi_range(0, maxi(int(kinds[pick][2]) - 1, 0)), i])


## v0.3 notes (whiteboards, the pantry fridge, sticky notes): `kinds` is [[kind name, text count,
## chance, on the back wall], ...]; each normal or start room may get one of each kind with its
## chance, at a free spot (against the back wall or on open floor, never on another note), with a
## text index drawn here. A kind without texts is skipped.
func _draw_notes(rng: RandomNumberGenerator, kinds: Array) -> void:
	for r in rooms:
		if r.kind != "normal" and r.kind != "start":
			continue
		for k in kinds:
			if rng.randf() >= float(k[2]) or int(k[1]) <= 0:
				continue
			var taken: Array = r.notes.map(func(n): return n[1])
			var at := r.layout.note_spot(rng, bool(k[3]) if k.size() > 3 else true, taken)
			if at == Vector2.INF:
				continue
			r.notes.append([str(k[0]), at, rng.randi_range(0, maxi(int(k[1]) - 1, 0)), -1])


func room(id: int) -> Room:
	return rooms[id]


func room_at(cell: Vector2i) -> int:
	return _by_cell.get(cell, -1)


## The room behind door d of room `id`, or -1.
func neighbour(id: int, d: int) -> int:
	return room_at(rooms[id].cell + STEP[d])


func start_id() -> int:
	return 0


func _add(cell: Vector2i) -> Room:
	var r := Room.new()
	r.id = rooms.size()
	r.cell = cell
	rooms.append(r)
	_by_cell[cell] = r.id
	return r


func _neighbours(cell: Vector2i) -> int:
	var n := 0
	for s in STEP:
		if _by_cell.has(cell + s):
			n += 1
	return n


## Grows the floor from the start cell: each new room touches exactly one existing room, so the
## floor is a tree of corridors with dead ends (where the treasure and boss rooms go).
func _grow(rng: RandomNumberGenerator, want: int, ends := 2) -> void:
	_add(START)
	var tries := 0
	while (rooms.size() < want or _dead_ends().size() < ends) and tries < 2000:
		tries += 1
		var pick := rng.randi_range(0, rooms.size() - 1)
		# The shape biases where the next room grows from (three tries in four).
		# (Only while the floor is still short of its size: a corridor that has its rooms but not yet
		# its second dead end grows a side branch, never a longer snake; agy's review of #49.)
		if shape != "sprawl" and rooms.size() < want and rng.randf() < 0.75:
			var n := rooms.size()
			pick = rng.randi_range(maxi(n - 3, 0), n - 1) if shape == "corridor" else rng.randi_range(0, mini(2, n - 1))
		var from := rooms[pick]
		var cell := from.cell + STEP[rng.randi_range(0, 3)]
		if cell.x < 0 or cell.y < 0 or cell.x >= GRID or cell.y >= GRID or _by_cell.has(cell):
			continue
		if _neighbours(cell) != 1:
			continue
		# The start room keeps at most three doors, so it is never a crossroads of four.
		if from.id == 0 and _neighbours(START) >= 3:
			continue
		_add(cell)
	for r in rooms:
		r.mask = 0
		for d in 4:
			if _by_cell.has(r.cell + STEP[d]):
				r.mask |= 1 << d


func _dead_ends() -> Array[int]:
	var out: Array[int] = []
	for r in rooms:
		if r.id != 0 and _neighbours(r.cell) == 1:
			out.append(r.id)
	return out


## Steps from the start room to every room (breadth first over the doors).
func distances() -> PackedInt32Array:
	return distances_from(0)


## Steps from room `from` to every room (breadth first over the doors).
func distances_from(from: int) -> PackedInt32Array:
	var dist := PackedInt32Array()
	dist.resize(rooms.size())
	dist.fill(-1)
	dist[from] = 0
	var queue: Array[int] = [from]
	while not queue.is_empty():
		var id: int = queue.pop_front()
		for d in 4:
			var n := neighbour(id, d)
			if n >= 0 and dist[n] < 0:
				dist[n] = dist[id] + 1
				queue.append(n)
	return dist


## The boss room is the dead end farthest from the start (ties: the lower id); the treasure room
## a random other dead end.
func _assign_kinds(rng: RandomNumberGenerator) -> void:
	rooms[0].kind = "start"
	var ends := _dead_ends()
	var dist := distances()
	var boss := ends[0]
	for id in ends:
		if dist[id] > dist[boss]:
			boss = id
	rooms[boss].kind = "boss"
	ends.erase(boss)
	if not ends.is_empty():
		rooms[ends[rng.randi_range(0, ends.size() - 1)]].kind = "treasure"


## v0.5: a canteen on every floor (cfg "canteen"), from floor `review_from` on a make-or-break
## room with the chance `review_chance`. Each takes a dead end that is neither the boss nor the
## treasure room when one is left, else a normal room that is not next to the start.
func _assign_extra_kinds(rng: RandomNumberGenerator, cfg: Dictionary, floor_index: int) -> void:
	var want: Array[String] = []
	if cfg.get("canteen", false):
		want.append("canteen")
	if floor_index >= int(cfg.get("review_from", 1)) and rng.randf() < float(cfg.get("review_chance", 0.0)):
		want.append("review")
	for kind in want:
		var ends := _dead_ends().filter(func(id): return rooms[id].kind == "normal")
		if ends.is_empty():
			ends = range(1, rooms.size()).filter(func(id): return rooms[id].kind == "normal" and _neighbours(rooms[id].cell) <= 2 \
				and not (rooms[id].cell - START).abs().x + (rooms[id].cell - START).abs().y <= 1)
		if ends.is_empty():
			continue
		rooms[ends[rng.randi_range(0, ends.size() - 1)]].kind = kind


## v0.5 economy, drawn when the floor is made (layout stream for spots, loot stream for stock and
## outcomes), so a floor's shop, machines, envelope and NPCs are the same for a seed whatever the
## play. cfg "economy": prices, chances and amounts (floors.json, docs/reference/floors.md); a band
## `quirk` may raise the vending chance.
func _draw_economy(rng: RngStreams, cfg: Dictionary) -> void:
	var eco: Dictionary = cfg.get("economy", {})
	if eco.is_empty():
		return
	var prices: Dictionary = eco.get("prices", {})
	var quirk: Dictionary = cfg.get("quirk", {})
	var passives: Array[ItemDef] = []
	for it in cfg.get("passives", []):
		var taken := false
		for r in rooms:
			if r.chest_item == it:
				taken = true
		if not taken:
			passives.append(it)
	var actives := passives.filter(func(it): return not it.active.is_empty())
	var plain: Array[ItemDef] = []
	plain.assign(passives.filter(func(it): return it.active.is_empty()))
	var vend_chance := float(eco.get("vending_chance", 0.0)) * float(quirk.get("vending", 1.0))
	for r in rooms:
		match r.kind:
			"canteen":
				var it := _take(rng.loot, plain)
				if it != null:
					r.shop.append(["item", it, int(prices.get("q%d" % clampi(it.quality, 0, 4), 8))])
				if not actives.is_empty():
					var a: ItemDef = actives[rng.loot.randi_range(0, actives.size() - 1)]
					r.shop.append(["item", a, int(prices.get("active", 8))])
				var c := "heal" if rng.loot.randf() < 0.6 else "shield"
				r.shop.append([c, null, int(prices.get(c, 3))])
			"review":
				r.review_good = rng.loot.randf() < float(eco.get("review_good", 0.5))
				if r.review_good:
					r.review_item = _take(rng.loot, plain)
				else:
					var roll := rng.loot.randf()
					r.review_bad = "ambush" if roll < 0.5 else ("paycut" if roll < 0.75 else "hurt")
			"normal":
				if r.congregation or r.elite >= 0:
					continue
				# Where things stand comes from the layout stream, what they hold from the loot
				# stream (agy's review: a loot roll must never decide a layout draw).
				if rng.layout.randf() < vend_chance:
					var taken: Array = r.notes.map(func(n): return n[1])
					r.vending_at = r.layout.note_spot(rng.layout, true, taken)
					if r.vending_at != Vector2.INF:
						for k in int(eco.get("vending_uses", 2)):
							var v := rng.loot.randf()
							r.vending.append("heal" if v < 0.4 else ("shield" if v < 0.65 else ("coins" if v < 0.75 else "dud")))
	# NPCs: each kind at most once per floor, in a normal room that is no champion room.
	var spots := range(rooms.size()).filter(func(id): return rooms[id].kind == "normal" and rooms[id].elite < 0 and not rooms[id].congregation)
	for kind in ["concierge", "holdout"]:
		if spots.is_empty() or rng.layout.randf() >= float(eco.get(kind + "_chance", 0.0)):
			continue
		var id: int = spots[rng.layout.randi_range(0, spots.size() - 1)]
		spots.erase(id)
		var r := rooms[id]
		var taken: Array = r.notes.map(func(n): return n[1])
		if r.vending_at != Vector2.INF:
			taken.append(r.vending_at)
		r.npc_at = r.layout.note_spot(rng.layout, false, taken)
		if r.npc_at == Vector2.INF:
			continue
		r.npc = kind
		var span: Array = eco.get(kind + "_value", [3, 5])
		r.npc_value = rng.loot.randi_range(int(span[0]), int(span[1]))
		if kind == "concierge":
			# The quest never asks for more colleagues than the floor's other fights hold (agy's
			# review: a small floor 1 has two or three normal rooms).
			var others := 0
			for o in rooms:
				if o.id != id and o.kind == "normal" and not o.congregation:
					for w in o.layout.waves:
						others += w.size()
			r.npc_value = clampi(r.npc_value, 1, maxi(others / 2, 1))
			r.npc_item = _take(rng.loot, plain)


func _draw_loot(rng: RandomNumberGenerator, weapons: Array, passives: Array) -> void:
	var w_left: Array[ItemDef] = []
	w_left.assign(weapons)
	var p_left: Array[ItemDef] = []
	p_left.assign(passives)
	for r in rooms:
		match r.kind:
			"treasure", "boss":
				for k in OFFER:
					var it := _take(rng, w_left)
					if it != null:
						r.offer.append(it)
			"normal":
				var roll := rng.randf()
				for o in Tuning.reward_odds_on(index):
					if roll < o[1]:
						r.reward = o[0]
						break
				# v0.3: an elite room always leaves a chest.
				if r.elite >= 0:
					r.reward = "chest"
				if r.reward == "chest":
					if not p_left.is_empty() and rng.randf() < CHEST_ITEM_CHANCE:
						r.chest_item = _take(rng, p_left)
					else:
						for k in 2:
							# v0.5: a chest's two pickups may be money (a coin) too.
							var c := rng.randf()
							r.chest_pickups.append("heal" if c < 0.4 else ("shield" if c < 0.75 else "coin"))


## Draws one item by quality weight (LootTable's odds) and removes it from `left`.
static func _take(rng: RandomNumberGenerator, left: Array[ItemDef]) -> ItemDef:
	if left.is_empty():
		return null
	var held := []
	var it := LootTable.draw(rng, left, "", held)
	if it != null:
		left.erase(it)
	return it


func digest_text() -> String:
	var s := "floor %d %s boss %d:" % [index, shape, boss_type]
	if bosses.size() > 1:
		s += " bosses %s" % str(bosses)
	for r in rooms:
		var offer := []
		for it in r.offer:
			offer.append(it.id)
		s += " %d@%d,%d %s m%d %s%s%s;" % [r.id, r.cell.x, r.cell.y, r.kind, r.mask, r.reward,
			("[" + r.chest_item.id + "]") if r.chest_item != null else ("[" + ",".join(r.chest_pickups) + "]" if not r.chest_pickups.is_empty() else ""),
			("{" + ",".join(offer) + "}") if not offer.is_empty() else ""]
		if r.elite >= 0:
			s += " elite%d" % r.elite
		if r.congregation:
			s += " lore"
		for it in r.shop:
			s += " shop:%s%s@%d" % [it[0], ("[" + it[1].id + "]") if it[1] != null else "", it[2]]
		if not r.vending.is_empty():
			s += " vending:" + ",".join(r.vending)
		if r.kind == "review":
			s += " review:" + (("good[" + (r.review_item.id if r.review_item != null else "-") + "]") if r.review_good else r.review_bad)
		if not r.npc.is_empty():
			s += " npc:%s%d" % [r.npc, r.npc_value]
		for n in r.notes:
			s += " note:%s%d" % [n[0], n[2]]
	return s


## Lore phase 2: the rooms next to room `id`.
## Lore phase 4 ("You are number N in the queue"): the rooms between room `from` and the boss
## room, a breadth-first count over the doors (0 in the boss room, -1 without one).
func rooms_to_boss(from: int) -> int:
	var dist := {from: 0}
	var todo := [from]
	while not todo.is_empty():
		var id: int = todo.pop_front()
		if room(id).kind == "boss":
			return dist[id]
		for nb in neighbours_of(id):
			if not dist.has(nb):
				dist[nb] = dist[id] + 1
				todo.append(nb)
	return -1


func neighbours_of(id: int) -> Array:
	var out := []
	for d in 4:
		var n := neighbour(id, d)
		if n >= 0:
			out.append(n)
	return out


## Lore phase 2 (the R&D floor): a band's floor vents {chance, count [min, max]}: each normal room
## gets them with `chance`, on free floor (RoomLayout.note_spot), each pointing a drawn way, with
## a drawn phase so two vents rarely blow together. The layout stream; drawn after everything else.
func _draw_vents(rng: RandomNumberGenerator, cfg: Dictionary) -> void:
	var chance := float(cfg.get("chance", 0.0))
	if chance <= 0.0:
		return
	var count: Array = cfg.get("count", [1, 1])
	for r in rooms:
		if r.kind != "normal" or r.congregation or rng.randf() >= chance:
			continue
		var taken: Array = []
		for n in r.notes:
			taken.append(n[1])
		for k in rng.randi_range(int(count[0]), int(count[1])):
			# Clear of the furniture, so the vent and its arrow are never hidden under a desk.
			var at := Vector2.INF
			for tries in 6:
				var spot := r.layout.note_spot(rng, false, taken)
				if spot == Vector2.INF:
					break
				var clear := true
				for o in r.layout.obstacles:
					if Rect2(o).grow(34.0).has_point(spot):
						clear = false
						break
				if clear:
					at = spot
					break
			if at == Vector2.INF:
				break
			taken.append(at)
			r.layout.vents.append([at, rng.randi_range(0, 3), rng.randf()])
