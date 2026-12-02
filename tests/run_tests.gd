extends SceneTree
## Skeleton test runner: `godot --headless --path . --script res://tests/run_tests.gd`.
## Exits 0 when every test passes, 1 otherwise, and prints "TESTS PASSED n/n" on success.
## M1 replaces this with GUT or gdUnit4 (spec §11); the architecture guard below stays.

## The packs the spec requires; any other folder under res://themes/ is checked too.
const REQUIRED_THEMES := ["b_helpdesk", "a_druppel"]
const CODE_EXTENSIONS := ["gd", "tscn", "tres", "json", "cfg", "gdshader"]

var _passed := 0
var _failed := 0


func _initialize() -> void:
	_run("engine is Godot 4", _test_engine_is_godot_4)
	_run("every theme pack has a valid theme.json", _test_theme_packs_present)
	_run("the Core knows no themes", _test_core_knows_no_themes)
	var total := _passed + _failed
	if _failed == 0:
		print("TESTS PASSED %d/%d" % [_passed, total])
		quit(0)
	else:
		printerr("TESTS FAILED %d/%d" % [_failed, total])
		quit(1)


func _run(name: String, test: Callable) -> void:
	var error: String = test.call()
	if error.is_empty():
		_passed += 1
		print("ok   - %s" % name)
	else:
		_failed += 1
		printerr("FAIL - %s: %s" % [name, error])


func _test_engine_is_godot_4() -> String:
	var major: int = Engine.get_version_info().major
	return "" if major == 4 else "major version is %d" % major


func _test_theme_packs_present() -> String:
	var themes := _theme_dirs()
	for theme in REQUIRED_THEMES:
		if theme not in themes:
			return "res://themes/%s/ is missing" % theme
	for theme in themes:
		var path := "res://themes/%s/theme.json" % theme
		if not FileAccess.file_exists(path):
			return "%s is missing" % path
		var data = JSON.parse_string(FileAccess.get_file_as_string(path))
		if typeof(data) != TYPE_DICTIONARY:
			return "%s is not a JSON object" % path
		for key in ["id", "name", "rating"]:
			if not data.has(key):
				return "%s has no \"%s\"" % [path, key]
		if data["id"] != theme:
			return "%s has id \"%s\"" % [path, data["id"]]
	return ""


## Spec §7: "De Core weet niets van thema's." No file under res://core may name a theme
## folder or load anything from res://themes/.
func _test_core_knows_no_themes() -> String:
	var needles: Array[String] = ["themes/"]
	needles.append_array(_theme_dirs())
	for file in _files_under("res://core"):
		if file.get_extension() not in CODE_EXTENSIONS:
			continue
		var text := FileAccess.get_file_as_string(file)
		for needle in needles:
			if text.contains(needle):
				return "%s mentions \"%s\"" % [file, needle]
	return ""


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
