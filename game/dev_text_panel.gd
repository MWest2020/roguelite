class_name DevTextPanel
extends CanvasLayer
## v0.9 (Mark, 14 Dec 2026, #66: "Misschien een developer optie maken, dat we in-game gelijk kunnen
## aanpassen?"): a text panel for iterating jokes live, in DEBUG BUILDS ONLY (the editor or
## `godot --path .`; the exported playtest builds never build it, main.gd checks
## OS.is_debug_build()). F10 opens it: type to search the theme's lines (by key or text), pick
## one, change it, Enter. The change shows at once (StringTables.override) and is kept in a local
## override file (OVERRIDES, applied again at the next start); Ctrl+E exports every change as a
## patch file (PATCH) that tools/text/apply_overrides.py writes into themes/<theme>/text.json, so
## the change lands in the repo as an ordinary diff. docs/how-to/tweak-and-run.md.

const OVERRIDES := "user://text_overrides.json"
const PATCH := "user://text_patch.json"
const MAX_HITS := 14

## Emitted with a short message for a toast (saved, exported).
signal said(text: String)

var keys := PackedStringArray()
## {key: {locale: {"old": text, "new": text}}}
var changes := {}
var _search: LineEdit
var _list: ItemList
var _edit: LineEdit
var _hits: Array[String] = []
var _editing := ""
var _status: Label


func setup(theme_keys: PackedStringArray) -> void:
	keys = theme_keys
	layer = 50
	visible = false
	var root := Panel.new()
	root.position = Vector2(20, 22)
	root.size = Vector2(440, 236)
	add_child(root)
	var col := VBoxContainer.new()
	col.position = Vector2(6, 4)
	col.size = Vector2(428, 228)
	root.add_child(col)
	var title := Label.new()
	title.text = tr("UI_DEV_TEXT_TITLE") + "   " + tr("UI_DEV_TEXT_HELP")
	title.add_theme_font_size_override("font_size", 8)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD
	col.add_child(title)
	_search = LineEdit.new()
	_search.add_theme_font_size_override("font_size", 8)
	_search.text_changed.connect(func(_t): _refresh())
	_search.text_submitted.connect(func(_t): _pick(0))
	col.add_child(_search)
	_list = ItemList.new()
	_list.add_theme_font_size_override("font_size", 8)
	_list.custom_minimum_size = Vector2(428, 150)
	_list.item_activated.connect(_pick)
	_list.item_clicked.connect(func(i, _p, _b): _pick(i))
	col.add_child(_list)
	_edit = LineEdit.new()
	_edit.add_theme_font_size_override("font_size", 8)
	_edit.text_submitted.connect(_save)
	col.add_child(_edit)
	# What was saved or exported shows here (the HUD's toasts are under the panel).
	_status = Label.new()
	_status.add_theme_font_size_override("font_size", 8)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD
	col.add_child(_status)
	said.connect(func(t): _status.text = t)
	_load()


func toggle() -> void:
	visible = not visible
	if visible:
		_refresh()
		_search.grab_focus()


func _unhandled_key_input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and event.ctrl_pressed and event.keycode == KEY_E:
		export_patch()
		get_viewport().set_input_as_handled()


## The theme's keys whose key or text (current language) contains the search, at most MAX_HITS.
func search(query: String) -> Array[String]:
	var q := query.strip_edges().to_lower()
	var out: Array[String] = []
	for k in keys:
		if q.is_empty() or k.to_lower().contains(q) or tr(k).to_lower().contains(q):
			out.append(k)
			if out.size() >= MAX_HITS:
				break
	return out


func _refresh() -> void:
	_hits = search(_search.text)
	_list.clear()
	for k in _hits:
		_list.add_item("%s  %s" % [k, tr(k)])


func _pick(i: int) -> void:
	if i < 0 or i >= _hits.size():
		return
	_editing = _hits[i]
	_edit.text = tr(_editing)
	_edit.grab_focus()


func _save(text: String) -> void:
	if _editing.is_empty() or text.strip_edges().is_empty():
		return
	set_text(_editing, TranslationServer.get_locale().substr(0, 2), text)
	_refresh()
	_search.grab_focus()
	said.emit(_saved(ProjectSettings.globalize_path(OVERRIDES)))


## Changes one line now and keeps it in the override file.
func set_text(key: String, locale: String, text: String) -> void:
	var old := StringTables.override(key, locale, text)
	var per: Dictionary = changes.get(key, {})
	# The first original stays the "old" of the patch, however often the line is changed.
	var first: String = per[locale]["old"] if per.has(locale) else old
	per[locale] = {"old": first, "new": text}
	changes[key] = per
	var f := FileAccess.open(OVERRIDES, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(changes, "  ", true))


## Re-applies the override file of an earlier session.
func _load() -> void:
	if not FileAccess.file_exists(OVERRIDES):
		return
	var d = JSON.parse_string(FileAccess.get_file_as_string(OVERRIDES))
	if not d is Dictionary:
		return
	changes = d
	for key in changes:
		for loc in changes[key]:
			StringTables.override(str(key), str(loc), str(changes[key][loc].get("new", "")))


## Every change as a patch: [{key, locale, old, new}], for tools/text/apply_overrides.py.
func export_patch() -> String:
	var out := []
	for key in changes:
		for loc in changes[key]:
			out.append({"key": key, "locale": loc, "old": changes[key][loc]["old"], "new": changes[key][loc]["new"]})
	var f := FileAccess.open(PATCH, FileAccess.WRITE)
	if f == null:
		return ""
	f.store_string(JSON.stringify({"theme_text": "themes/b_helpdesk/text.json", "changes": out}, "  ", true))
	f.close()
	var path := ProjectSettings.globalize_path(PATCH)
	said.emit(_saved(path))
	return path


func _saved(path: String) -> String:
	var f := tr("UI_DEV_TEXT_SAVED")
	return f % path if f.contains("%s") else path
