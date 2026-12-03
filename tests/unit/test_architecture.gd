extends TestCase
## Architecture guards: the engine version, the theme packs, the Core knows no themes (spec §7,
## AGENTS.md rule 6) and no code draws from the global RNG (AGENTS.md rule 5).

const REQUIRED_THEMES := ["b_helpdesk", "a_druppel"]
const CODE_EXTENSIONS := ["gd", "tscn", "tres", "json", "cfg", "gdshader", "csv"]
## Calls that use the global RNG. A method call on an RNG object (rng.randi()) is fine; a bare
## call, Array.shuffle() and Array.pick_random() are not.
const GLOBAL_RNG := "(?<![\\w.])(randi|randf|randfn|randi_range|randf_range|randomize|seed|rand_from_seed)\\s*\\(|\\.shuffle\\s*\\(|\\.pick_random\\s*\\("
const RNG_SCAN_DIRS := ["res://core", "res://game", "res://tools", "res://tests"]


func test_engine_is_godot_4() -> void:
	eq(Engine.get_version_info().major, 4, "major version")


func test_theme_packs_present() -> void:
	var themes := _theme_dirs()
	for theme in REQUIRED_THEMES:
		check(theme in themes, "res://themes/%s/ is missing" % theme)
	for theme in themes:
		var path := "res://themes/%s/theme.json" % theme
		if not check(FileAccess.file_exists(path), "%s is missing" % path):
			continue
		var data = JSON.parse_string(FileAccess.get_file_as_string(path))
		if not check(data is Dictionary, "%s is not a JSON object" % path):
			continue
		for key in ["id", "name", "rating"]:
			check(data.has(key), "%s has no \"%s\"" % [path, key])
		eq(data.get("id"), theme, "%s id" % path)


## Spec §7: "De Core weet niets van thema's." No file under res://core may name a theme folder,
## load anything from res://themes/, name a theme's stat, or name a theme's items or characters
## (item ids and the words of their ids, enemy ids).
func test_core_knows_no_themes() -> void:
	var needles: Array[String] = ["themes/", "helpdesk", "druppel", "sanity", "heat", "mulder", "ticket"]
	needles.append_array(_theme_dirs())
	for theme in _theme_dirs():
		var items_dir := "res://themes/%s/items" % theme
		if DirAccess.dir_exists_absolute(items_dir):
			for f in DirAccess.get_files_at(items_dir):
				if f.ends_with(".json"):
					needles.append(f.get_basename())
		var en = JSON.parse_string(FileAccess.get_file_as_string("res://themes/%s/enemies.json" % theme)) if FileAccess.file_exists("res://themes/%s/enemies.json" % theme) else null
		if en is Dictionary:
			for def in en.get("enemies", []):
				needles.append(String(def.get("id", "")).to_lower())
	for file in _files_under("res://core"):
		if file.get_extension() not in CODE_EXTENSIONS:
			continue
		var text := FileAccess.get_file_as_string(file).to_lower()
		for needle in needles:
			check(not text.contains(needle), "%s mentions \"%s\"" % [file, needle])


func test_no_global_rng() -> void:
	var re := RegEx.create_from_string(GLOBAL_RNG)
	var me: String = get_script().resource_path
	for root in RNG_SCAN_DIRS:
		for file in _files_under(root):
			if file.get_extension() != "gd" or file == me:
				continue
			var lines := FileAccess.get_file_as_string(file).split("\n")
			for n in lines.size():
				var line := lines[n]
				var code := line.split("#")[0]
				if re.search(code) != null:
					fail("%s:%d uses the global RNG: %s" % [file, n + 1, line.strip_edges()])


func _theme_dirs() -> Array[String]:
	var dirs: Array[String] = []
	var dir := DirAccess.open("res://themes")
	if dir != null:
		dirs.assign(dir.get_directories())
	return dirs


func _files_under(dir_path: String) -> Array[String]:
	var found: Array[String] = []
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return found
	for file in dir.get_files():
		found.append(dir_path.path_join(file))
	for sub in dir.get_directories():
		found.append_array(_files_under(dir_path.path_join(sub)))
	return found
