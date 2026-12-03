class_name StringTables
extends RefCounted
## Loads translation CSVs (keys,en,nl,...) into TranslationServer (spec §11: NL and EN from day
## one, all text in string tables). The CSVs are imported with the "keep" importer, so the game
## reads the same file in the editor, headless and in an export.


## Adds every locale column of `csv_path` to TranslationServer. Returns the keys it found.
static func install(csv_path: String) -> PackedStringArray:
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
	for t in translations:
		TranslationServer.add_translation(t)
	return keys
