class_name StringTables
extends RefCounted
## Loads string tables into TranslationServer (spec §11: NL and EN from day one, all text in
## string tables). Two formats:
## - a CSV (keys,en,nl,...), imported with the "keep" importer so the game reads the same file in
##   the editor, headless and in an export (the game's UI: game/i18n/ui.csv);
## - since 7 Dec 2026 a theme's text file (Theme B: themes/b_helpdesk/text.json), grouped for
##   people who edit the lines by hand (Mark: "kan ik ergens in de repo de onelines aanpassen";
##   docs/how-to/tweak-and-run.md). See install_json for its shape.
## Installing a file again (the reload key, a test opening the theme twice) replaces what the
## same file installed before.

## Locales of the JSON text file (a line may give one; the other falls back to it).
const LOCALES: Array[String] = ["en", "nl"]
## path -> the Translation objects that file installed.
static var _installed := {}


## Adds every locale column of `csv_path` to TranslationServer. Returns the keys it found.
static func install(csv_path: String) -> PackedStringArray:
	if csv_path.get_extension() == "json":
		return install_json(csv_path, [])
	var keys := PackedStringArray()
	var f := FileAccess.open(csv_path, FileAccess.READ)
	if f == null:
		push_error("string table %s not found" % csv_path)
		return keys
	var header := f.get_csv_line()
	var translations: Array[Translation] = []
	for c in range(1, header.size()):
		var t := Translation.new()
		t.locale = header[c]
		translations.append(t)
	while not f.eof_reached():
		var row := f.get_csv_line()
		if row.size() < 2 or row[0].is_empty():
			continue
		keys.append(row[0])
		for c in range(1, mini(row.size(), header.size())):
			translations[c - 1].add_message(row[0], row[c])
	_replace(csv_path, translations)
	return keys


## A theme's text file: a JSON object of groups, read top to bottom.
## - A key starting with "_" is a comment and skipped.
## - {"nl": "...", "en": "..."} is one line under that key (ENEMY_DE_KLANT).
## - A list is a numbered series: element i becomes KEY_i (BARK_DE_KLANT_0, _1, ...), so adding
##   a line to the list is all it takes. An element may carry "antwoord" (a reply line, KEY_Ri:
##   the rivals' exchanges). A plain string is the same text in both languages.
## - Any other object is a heading (an enemy, a floor): its keys are read the same way.
## A line missing one language uses the other; problems go to `errors`, never a crash. Returns
## the keys it installed (none when the file does not parse).
static func install_json(json_path: String, errors: Array) -> PackedStringArray:
	var keys := PackedStringArray()
	if not FileAccess.file_exists(json_path):
		errors.append("%s not found" % json_path)
		return keys
	var json := JSON.new()
	# Notepad may save a byte-order mark in front of the first line.
	if json.parse(FileAccess.get_file_as_string(json_path).trim_prefix("\uFEFF")) != OK:
		errors.append("%s: not valid JSON at line %d: %s" % [json_path, json.get_error_line() + 1, json.get_error_message()])
		return keys
	if not json.data is Dictionary:
		errors.append("%s: the file must be one JSON object { ... }" % json_path)
		return keys
	var messages := {}
	for loc in LOCALES:
		messages[loc] = {}
	_walk(json.data, "", messages, keys, errors, json_path.get_file())
	var translations: Array[Translation] = []
	for loc in LOCALES:
		var t := Translation.new()
		t.locale = loc
		for k in messages[loc]:
			t.add_message(k, messages[loc][k])
		translations.append(t)
	_replace(json_path, translations)
	return keys


static func _walk(group: Dictionary, where: String, messages: Dictionary, keys: PackedStringArray, errors: Array, file: String) -> void:
	for key in group:
		var k := str(key)
		if k.begins_with("_"):
			continue
		var v = group[key]
		var at := (where + " > " + k) if not where.is_empty() else k
		if v is Array:
			for i in v.size():
				_line("%s_%d" % [k, i], v[i], "%s[%d]" % [at, i], messages, keys, errors, file)
				if v[i] is Dictionary and v[i].has("antwoord"):
					_line("%s_R%d" % [k, i], v[i]["antwoord"], "%s[%d] antwoord" % [at, i], messages, keys, errors, file)
		elif v is Dictionary and _is_line(v):
			_line(k, v, at, messages, keys, errors, file)
		elif v is Dictionary:
			_walk(v, at, messages, keys, errors, file)
		else:
			errors.append("%s: %s is neither a line {\"nl\": ..., \"en\": ...}, a list nor a group" % [file, at])


static func _is_line(v: Dictionary) -> bool:
	for loc in LOCALES:
		if v.has(loc):
			return true
	return false


static func _line(key: String, v, at: String, messages: Dictionary, keys: PackedStringArray, errors: Array, file: String) -> void:
	var texts := {}
	if v is String and not (v as String).strip_edges().is_empty():
		for loc in LOCALES:
			texts[loc] = v
	elif v is Dictionary:
		for loc in LOCALES:
			if v.get(loc) is String and not (v[loc] as String).strip_edges().is_empty():
				texts[loc] = v[loc]
	if texts.is_empty():
		errors.append("%s: %s has no text (expected \"nl\" and \"en\")" % [file, at])
		return
	if messages[LOCALES[0]].has(key):
		errors.append("%s: %s: the key %s appears twice; the second one wins" % [file, at, key])
	else:
		keys.append(key)
	for loc in LOCALES:
		if not texts.has(loc):
			errors.append("%s: %s has no \"%s\" text; the other language is used" % [file, at, loc])
		messages[loc][key] = texts.get(loc, texts.values()[0])


static func _replace(path: String, translations: Array[Translation]) -> void:
	for t in _installed.get(path, []):
		TranslationServer.remove_translation(t)
	for t in translations:
		TranslationServer.add_translation(t)
	_installed[path] = translations


## v0.9 (#66, the developer text panel): sets `key` in `locale` to `text` in every table that has
## the key (the theme's text file, the UI table), at run time only. Returns the text it replaced
## ("" when no table had the key).
static func override(key: String, locale: String, text: String) -> String:
	var old := ""
	for path in _installed:
		for t in _installed[path]:
			if t.locale == locale and t.get_message(key) != StringName():
				if old.is_empty():
					old = str(t.get_message(key))
				t.add_message(key, text)
	return old
