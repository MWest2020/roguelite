class_name ThemePack
extends RefCounted
## A Theme Pack read from res://themes/<id>/ (spec §7): theme.json, items (JSON, validated by
## ItemSchema), enemies, string table, sprites. This is the only place that turns a theme folder
## into data for the Core; the Core itself never sees a theme path.

const ROOT := "res://themes/"

var id := ""
var dir := ""
var meta := {}
var items: Array[ItemDef] = []
var item_dicts: Array = []
var enemies: Array = []
## v0.3 start: the theme's achievements (achievements.json), for game/progress.gd. v0.8: plus the
## generated systematic ones (theme.json "achievementsSystematic"), the page's categories and the
## promotions (a job title every `every` achievements).
var achievements: Array = []
var achievement_categories: Array = []
var promotions := {}
## Room templates (rooms.json "templates"): obstacles for the Core, props for the view.
var room_templates: Array = []
var band_templates: Array = []
var string_keys := PackedStringArray()
## The balance file (game/balance.gd); the defaults when the theme has none.
var balance := Balance.defaults()
## Validation errors of the theme's data (empty when everything is valid).
var errors: Array[String] = []
var _textures := {}


static func open(theme_id: String) -> ThemePack:
	var t := ThemePack.new()
	t.id = theme_id
	t.dir = ROOT + theme_id + "/"
	t.meta = _read_json(t.dir + "theme.json")
	# A pack that is not playable yet (no strings or items declared) loads as metadata only.
	if t.meta.has("strings"):
		t._load_strings()
	t._load_enemies()
	if t.meta.has("achievements"):
		var ach := _read_json(t.dir + t.meta["achievements"])
		t.achievements = ach.get("achievements", [])
		t.achievement_categories = ach.get("categories", [])
		t.promotions = ach.get("promotions", {})
		if t.meta.has("achievementsSystematic"):
			t.achievements = t.achievements + _read_json(t.dir + t.meta["achievementsSystematic"]).get("achievements", [])
	if t.meta.has("rooms"):
		# Lore phase 4, round 4: a template with a `band` belongs to that band only (floors.json
		# room_templates): room_templates keeps the rest, in their order, so every older floor, the
		# seed goldens and the fuzzers draw from exactly the list they always had.
		var all: Array = _read_json(t.dir + t.meta["rooms"]).get("templates", [])
		t.room_templates = all.filter(func(x): return not (x as Dictionary).has("band"))
		t.band_templates = all.filter(func(x): return (x as Dictionary).has("band"))
	if t.meta.has("items"):
		t._load_items()
	return t


## v0.8: the items without the ones that only the meta progression unlocks (tag "meta:unlock":
## the seven unlocks of Mark's humour sheet). The bot's probes and the floor goldens draw from
## this pool, like a fresh player, so v0.8's new items do not move their seeds or numbers.
func base_items() -> Array[ItemDef]:
	var out: Array[ItemDef] = []
	for it in items:
		if not "meta:unlock" in it.tags:
			out.append(it)
	return out


## The theme's text (theme.json "strings": a CSV, or since 7 Dec 2026 Theme B's text.json).
func _load_strings() -> void:
	var rel: String = meta["strings"]
	if rel.get_extension() == "json":
		var problems: Array = []
		var keys := StringTables.install_json(dir + rel, problems)
		errors.append_array(problems)
		# A file that does not parse installs nothing; on a reload the previous text stays.
		if not keys.is_empty() or string_keys.is_empty():
			string_keys = keys
	else:
		string_keys = StringTables.install(dir + rel)


## Reads the text, the enemies, the items and the balance file again (the reload key of a debug
## build, docs/how-to/tweak-and-run.md). Rooms and art stay as they are; floors.json and
## levels.json are read at every new run anyway.
func reload_tweaks() -> void:
	errors.clear()
	if meta.has("strings"):
		_load_strings()
	_load_enemies()
	# v0.7: the balance file tunes items too ([item.<id>]), so they are read again.
	if meta.has("items"):
		item_dicts.clear()
		items.clear()
		_load_items()


func _load_enemies() -> void:
	var path: String = meta.get("enemies", "")
	# The balance file (theme.json "balance"; game/balance.gd) scales the enemies and hands the
	# player, drop and rarity knobs to the Core. A theme without one plays the defaults.
	var enemy_ids: Array = []
	if path.is_empty():
		balance = Balance.defaults()
		balance.apply_core()
		return
	var data := _read_json(dir + path)
	enemies = data.get("enemies", [])
	for def in enemies:
		enemy_ids.append(str(def.get("id", "")))
	balance = Balance.from_file(dir + meta["balance"], enemy_ids) if meta.has("balance") else Balance.defaults()
	# `attacks` in the file are ids into the theme's attack table; the Core gets the attack
	# dictionaries themselves (EnemyPool), the ids stay in `attackIds`.
	var table = data.get("attacks", {})
	if not table is Dictionary:
		errors.append("%s: attacks is not an object" % path)
		table = {}
	for def in enemies:
		var ids = def.get("attacks", [])
		if not ids is Array:
			errors.append("%s: enemy %s: attacks is not a list" % [path, def.get("id", "?")])
			ids = []
		var resolved: Array = []
		var index_of := {}
		for attack_id in ids:
			var a = table.get(attack_id, null) if attack_id is String and not attack_id.begins_with("_") else null
			# v0.10: the bosses' moves (dash, slam, bounce: CoreSim.MOVE_KINDS) are attacks too.
			# v0.11: and the colleagues' rally.
			if not (a is Dictionary) or not a.get("kind", "shot") in ["shot", "summon", "dash", "slam", "bounce", "rally", "burrow"]:
				errors.append("%s: enemy %s has an unknown attack %s" % [path, def.get("id", "?"), str(attack_id)])
				continue
			if a.get("kind") == "summon":
				# The Core takes an enemy type index; the file names the enemy by id (v0.3: or a
				# list of ids in `enemies`, one drawn per call).
				a = a.duplicate()
				if a.has("enemies"):
					a["types"] = (a["enemies"] as Array).map(func(i): return _enemy_index(str(i)))
					a["type"] = -1 if a["types"].is_empty() or a["types"].has(-1) else a["types"][0]
				else:
					a["type"] = _enemy_index(str(a.get("enemy", "")))
				# v0.9 spawners: `band: true` calls the floor's own colleagues (the Core picks them).
				if a["type"] < 0 and not a.get("band", false):
					errors.append("%s: attack %s summons an unknown enemy" % [path, attack_id])
					continue
			resolved.append(a)
			index_of[attack_id] = resolved.size() - 1
		def["attackIds"] = ids
		def["attacks"] = resolved
		# v0.12 boss patterns (CoreSim._pattern_tick): the file names moves by attack id, the Core
		# takes indices into the type's attacks.
		var pat = def.get("pattern", null)
		if pat is Dictionary:
			var out: Dictionary = pat.duplicate(true)
			var phases: Array = []
			for ph in pat.get("phases", []):
				if not ph is Dictionary:
					continue
				var q: Dictionary = ph.duplicate(true)
				var moves: Array = []
				for m in ph.get("moves", []):
					if not index_of.has(m):
						errors.append("%s: enemy %s: pattern move %s is not one of its attacks" % [path, def.get("id", "?"), str(m)])
						continue
					moves.append(index_of[m])
				q["moves"] = moves
				var combos := {}
				var raw_combo = ph.get("combo", {})
				for m in raw_combo if raw_combo is Dictionary else {}:
					if index_of.has(m) and index_of.has(raw_combo[m]):
						combos[index_of[m]] = index_of[raw_combo[m]]
					else:
						errors.append("%s: enemy %s: pattern combo %s is not one of its attacks" % [path, def.get("id", "?"), str(m)])
				q["combo"] = combos
				# Lore phase 3: the move a phase opens with (Nyarlathotep's crawl at each mask swap).
				if ph.has("first"):
					if index_of.has(ph["first"]):
						q["first"] = index_of[ph["first"]]
					else:
						errors.append("%s: enemy %s: pattern first %s is not one of its attacks" % [path, def.get("id", "?"), str(ph["first"])])
				phases.append(q)
			out["phases"] = phases
			def["pattern"] = out
	# v0.4 rivals: the Core takes type indices (`rivalTypes`), the file names roles by id.
	for def in enemies:
		var idx: Array = []
		for r in def.get("rivals", []):
			var k := _enemy_index(str(r))
			if k < 0:
				errors.append("%s: enemy %s has an unknown rival %s" % [path, def.get("id", "?"), str(r)])
				continue
			idx.append(k)
		def["rivalTypes"] = idx
	balance.apply_enemies(enemies)
	balance.apply_core()


func _load_items() -> void:
	var items_dir: String = dir + meta["items"]
	var files := DirAccess.get_files_at(items_dir)
	var names: Array[String] = []
	for f in files:
		if f.ends_with(".json"):
			names.append(f)
	names.sort()
	for f in names:
		var d = JSON.parse_string(FileAccess.get_file_as_string(items_dir.path_join(f)))
		if d == null:
			errors.append("%s: not valid JSON" % f)
			continue
		item_dicts.append(d)
	errors.append_array(ItemSchema.validate_all(item_dicts, schema_context()))
	# v0.7: the balance file's [item.<id>] numbers on top of the item files (copies: item_dicts
	# stay as the files say).
	var tuned: Array = item_dicts.map(func(d): return d.duplicate(true) if d is Dictionary else d)
	balance.apply_items(tuned)
	for d in tuned:
		if d is Dictionary and ItemSchema.validate(d, schema_context()).is_empty():
			items.append(ItemDef.from_dict(d))


## The callables the Core's schema validator uses for this theme's files and strings.
func schema_context() -> Dictionary:
	return {
		"theme": meta.get("itemTheme", ""),
		"has_string": func(key: String) -> bool: return key in string_keys,
		"file_exists": func(rel: String) -> bool: return ResourceLoader.exists(dir + rel) or FileAccess.file_exists(dir + rel),
		"image_size": func(rel: String) -> Vector2i: return image_size(rel),
		"trails": meta.get("trails", {}).keys(),
	}


func item(item_id: String) -> ItemDef:
	for it in items:
		if it.id == item_id:
			return it
	return null


func texture(rel: String) -> Texture2D:
	if not _textures.has(rel):
		var t: Texture2D = _style_texture(rel) if not style.is_empty() else null
		_textures[rel] = t if t != null else load(dir + rel)
	return _textures[rel]


## Style A (docs/reference/style-a.md): the look the game is drawn in ("" the game's own, "a").
## A texture asked for by its path comes from `style<look>/<path>` when the theme has it there:
## the same picture with 4/3 as many pixels, given the size the layout knows (3/4 of its own), so
## every place that draws it keeps its numbers and the picture lands pixel for pixel on the
## 640x360 buffer. A path the look does not have falls back to the game's own art.
var style := ""
## What was asked for while a look was on: the pictures it had and the ones it fell back for
## (`--look-report` prints them: what is left to convert of what a run showed).
var style_found := {}
var style_missing := {}
const STYLE_DIR := "style%s/"


func _style_texture(rel: String) -> Texture2D:
	var path := dir + (STYLE_DIR % style) + rel
	if not ResourceLoader.exists(path):
		if rel.get_extension() == "png":
			style_missing[rel] = true
		return null
	style_found[rel] = true
	var src: Texture2D = load(path)
	if src == null:
		return null
	var img := src.get_image()
	if img == null:
		return null
	if img.is_compressed():
		img.decompress()
	var t := ImageTexture.create_from_image(img)
	t.set_size_override(Vector2i((Vector2(img.get_size()) / GameView.A_K).round()))
	t.set_meta("native", true)
	return t


## Whether the look in use has its own picture for `rel`.
func has_style(rel: String) -> bool:
	return not style.is_empty() and ResourceLoader.exists(dir + (STYLE_DIR % style) + rel)


## A data file of the look in use (stylea/figures.json), {} when there is none.
func style_json(rel: String) -> Dictionary:
	if style.is_empty() or not FileAccess.file_exists(dir + (STYLE_DIR % style) + rel):
		return {}
	return _read_json(dir + (STYLE_DIR % style) + rel)


## Any other resource of the theme (a font, say), loaded once.
func dir_resource(rel: String) -> Resource:
	if not _textures.has(rel):
		_textures[rel] = load(dir + rel)
	return _textures[rel]


func image_size(rel: String) -> Vector2i:
	var tex := texture(rel)
	return Vector2i(tex.get_size()) if tex != null else Vector2i.ZERO


## Enemy definitions for the Core (behaviour numbers only, no sprite or name needed there).
func enemy_defs() -> Array:
	return enemies


## How many string keys start with `prefix` (LORE_0, LORE_1, ...): the game draws lines by index.
func count_keys(prefix: String) -> int:
	var n := 0
	while string_keys.has("%s%d" % [prefix, n]):
		n += 1
	return n


func _enemy_index(id: String) -> int:
	for k in enemies.size():
		if enemies[k].get("id", "") == id:
			return k
	return -1


## v0.3: the floor bands, scaling, Token Spend and notes for the Core (floors.json with enemy
## ids turned into type indices and note prefixes into text counts), merged into `base`. Bands
## keep their name, look and tint for the game. Errors go to `errors`.
func floor_config(base: Dictionary = {}) -> Dictionary:
	var cfg := base.duplicate()
	var rel: String = meta.get("floors", "")
	if rel.is_empty():
		return cfg
	var data := _read_json(dir + rel)
	for key in ["token_rate", "invoice_hp", "invoice_cap", "scale", "loop_from", "rooms_growth", "rooms_wobble", "rooms_max", "shapes", "room_shapes", "economy", "canteen", "review_from", "review_chance", "desks"]:
		if data.has(key):
			cfg[key] = data[key]
	# v0.3 computers: [weight, note kind, text count] for the Core; the sprite keys for the game.
	var computers: Array = []
	var sprites: Array = []
	for k in data.get("computers", []):
		var note := str(k.get("note", ""))
		# v0.5: a computer's note may count its texts under its own prefix (the band's screens,
		# SCREEN_<BAND>_n: every band has as many) and carry a note only with `note_chance`.
		var prefix := str(k.get("prefix", "NOTE_%s_" % note.to_upper()))
		computers.append([float(k.get("weight", 1.0)), note, count_keys(prefix) if not note.is_empty() else 0, float(k.get("note_chance", 1.0))])
		sprites.append(str(k.get("sprite", "screen")))
	if not computers.is_empty():
		cfg["computers"] = computers
		cfg["computer_sprites"] = sprites
	var notes := _note_kinds(data.get("notes", []))
	var bands: Array = []
	for b in data.get("floors", []):
		var band: Dictionary = b.duplicate(true)
		band["types"] = _indices(band.get("types", []), rel)
		# Lore phase 2: a band's own computer kinds (the R&D floor's test rigs), packed like the
		# global ones, plus a kind's `pulse` as the fifth field; the sprite keys for the game.
		if band.has("computers"):
			var kinds: Array = []
			var keys: Array = []
			for k in band["computers"]:
				var note := str(k.get("note", ""))
				var prefix := str(k.get("prefix", "NOTE_%s_" % note.to_upper()))
				var entry := [float(k.get("weight", 1.0)), note, count_keys(prefix) if not note.is_empty() else 0, float(k.get("note_chance", 1.0))]
				if k.has("pulse"):
					entry.append(k["pulse"])
				kinds.append(entry)
				keys.append(str(k.get("sprite", "screen")))
			band["computers"] = kinds
			band["computer_sprites"] = keys
		band["boss_types"] = _indices(band.get("bosses", []), rel)
		# v0.11 squads: designed compositions, as type indices.
		if band.has("squads"):
			band["squads"] = (band["squads"] as Array).map(func(sq): return _indices(sq, rel))
		# v0.4: a band may bring its own notes (no office fridge on the roof).
		band["notes"] = _note_kinds(band["notes"]) if band.has("notes") else notes.duplicate()
		# v0.5 per-floor identity: the band's own notes (floor_notes: FLOORNOTE_<BAND>_n) and the
		# rare easter egg, on every floor (data "extra_notes": [kind, prefix, chance, wall]).
		for extra in data.get("extra_notes", []):
			var prefix_ := str(extra[1]).replace("<BAND>", str(band.get("id", "")).to_upper())
			band["notes"] = band["notes"] + _note_kinds([[extra[0], prefix_, extra[2], extra[3] if extra.size() > 3 else false]])
		# v0.9 spawners: the spawner's enemy id as a type index.
		if band.has("spawners"):
			var sp: Array = _indices([band["spawners"].get("type", "")], rel)
			band["spawners"]["type"] = sp[0] if not sp.is_empty() else -1
		if band.has("elite"):
			for g in band["elite"].get("groups", []):
				g["types"] = _indices(g.get("types", []), rel)
				# v0.4 congregation lore rooms: the note's text count.
				if g.has("lore"):
					g["lore_count"] = count_keys("NOTE_%s_" % str(g["lore"]).to_upper())
		bands.append(band)
	cfg["floors"] = bands
	return cfg


## floors.json notes [kind, prefix, chance, wall] as the Core's [kind, text count, chance, wall].
func _note_kinds(list: Array) -> Array:
	var out: Array = []
	for n in list:
		out.append([n[0], count_keys(str(n[1])), float(n[2]), bool(n[3]) if n.size() > 3 else true])
	return out


## v0.3 levels (levels.json) for the Core, or an empty Dictionary when the theme has none.
func level_config() -> Dictionary:
	var rel: String = meta.get("levels", "")
	return _read_json(dir + rel) if not rel.is_empty() else {}


func _indices(ids: Array, rel: String) -> Array:
	var out := []
	for i in ids:
		var k := _enemy_index(str(i))
		if k < 0:
			errors.append("%s: unknown enemy %s" % [rel, str(i)])
			continue
		out.append(k)
	return out


## v0.2 floors: how many ordinary enemy types lead the list (waves draw from them), and the
## indices of the bosses (which come after them).
func ordinary_enemy_types() -> int:
	var n := 0
	while n < enemies.size() and not enemies[n].get("boss", false):
		n += 1
	return n


func boss_types() -> Array:
	var out := []
	for k in enemies.size():
		if enemies[k].get("boss", false):
			out.append(k)
	return out


static func _read_json(path: String) -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string(path))
	return d if d is Dictionary else {}
