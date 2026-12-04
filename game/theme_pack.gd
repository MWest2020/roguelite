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
## v0.3 start: the theme's achievements (achievements.json), for game/progress.gd.
var achievements: Array = []
## Room templates (rooms.json "templates"): obstacles for the Core, props for the view.
var room_templates: Array = []
var string_keys := PackedStringArray()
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
		t.string_keys = StringTables.install(t.dir + t.meta["strings"])
	t._load_enemies()
	if t.meta.has("achievements"):
		t.achievements = _read_json(t.dir + t.meta["achievements"]).get("achievements", [])
	if t.meta.has("rooms"):
		t.room_templates = _read_json(t.dir + t.meta["rooms"]).get("templates", [])
	if t.meta.has("items"):
		t._load_items()
	return t


func _load_enemies() -> void:
	var path: String = meta.get("enemies", "")
	if path.is_empty():
		return
	var data := _read_json(dir + path)
	enemies = data.get("enemies", [])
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
		for attack_id in ids:
			var a = table.get(attack_id, null) if attack_id is String and not attack_id.begins_with("_") else null
			if not (a is Dictionary) or not a.get("kind", "shot") in ["shot", "summon"]:
				errors.append("%s: enemy %s has an unknown attack %s" % [path, def.get("id", "?"), str(attack_id)])
				continue
			if a.get("kind") == "summon":
				# The Core takes an enemy type index; the file names the enemy by id.
				a = a.duplicate()
				a["type"] = _enemy_index(str(a.get("enemy", "")))
				if a["type"] < 0:
					errors.append("%s: attack %s summons an unknown enemy" % [path, attack_id])
					continue
			resolved.append(a)
		def["attackIds"] = ids
		def["attacks"] = resolved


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
	for d in item_dicts:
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
		_textures[rel] = load(dir + rel)
	return _textures[rel]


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
