class_name StartParams
extends RefCounted
## v0.17 where a new run starts, chosen from outside the game: the Web address (`?floor=N`,
## `?seed=CODE`) and a preview branch's `res://preview.cfg` (`start_floor=N`). Pure functions, so
## the tests run them headless; main.gd reads the address and the file and asks here.
##
## Why not the balance file's [debug] start_floor: Balance.debug() ignores every debug knob in an
## exported build, on purpose (god mode and one-hit kills must never ship). The start floor of a
## preview is no cheat to protect: a run that starts on a later floor this way writes no progress
## (main.gd `_keep_progress`), and the HUD says it is a preview start.
##
## The order: the address, then preview.cfg, then the fallback (the debug knob, 1 in a release).

const PREVIEW_PATH := "res://preview.cfg"
const MAX_FLOOR := 99


## The value of `name` in a query string ("?floor=16&seed=ABCD2345", with or without the "?"),
## or "" when it is not there. The first one wins; "+" and %xx are decoded.
static func query_param(query: String, name: String) -> String:
	var q := query.strip_edges()
	var hash_at := q.find("#")
	if hash_at >= 0:
		q = q.substr(0, hash_at)
	var mark := q.find("?")
	if mark >= 0:
		q = q.substr(mark + 1)
	for part in q.split("&", false):
		var eq_at := part.find("=")
		var key := part if eq_at < 0 else part.substr(0, eq_at)
		if key.uri_decode() == name:
			return "" if eq_at < 0 else part.substr(eq_at + 1).replace("+", " ").uri_decode().strip_edges()
	return ""


## A floor number 1..99 from text, or 0 when the text is no such number ("", "abc", "0", "16.5",
## "100", "-3").
static func parse_floor(text: String) -> int:
	var t := text.strip_edges()
	if t.is_empty() or not t.is_valid_int():
		return 0
	var n := int(t)
	return n if n >= 1 and n <= MAX_FLOOR else 0


## The seed code an address or a typed text asks for: normalised (RngStreams.normalize: upper
## case, characters outside the seed alphabet dropped, padded or cut to 8), or "" when the text
## holds no seed character at all.
static func parse_seed(text: String) -> String:
	var kept := 0
	for c in text.to_upper():
		if RngStreams.ALPHABET.contains(c):
			kept += 1
	return RngStreams.normalize(text) if kept > 0 else ""


## The start floor in preview.cfg's text, or 0 when it names none. One line `start_floor=N`;
## blank lines, `;` or `#` comments and a [section] line are skipped.
static func preview_floor_in(text: String) -> int:
	for raw in text.split("\n"):
		var line := raw.strip_edges()
		if line.is_empty() or line.begins_with(";") or line.begins_with("#") or line.begins_with("["):
			continue
		var eq_at := line.find("=")
		if eq_at > 0 and line.substr(0, eq_at).strip_edges() == "start_floor":
			return parse_floor(line.substr(eq_at + 1).strip_edges().trim_prefix("\"").trim_suffix("\""))
	return 0


## The start floor of the build's preview.cfg, or 0 when the file is absent (as on the release
## branches) or names none.
static func preview_floor(path := PREVIEW_PATH) -> int:
	if not FileAccess.file_exists(path):
		return 0
	return preview_floor_in(FileAccess.get_file_as_string(path))


## The floor a new run starts on: the address's `floor` when it is a floor number, else the
## preview file's, else `fallback` (at least 1).
static func start_floor(address_floor: String, preview: int, fallback := 1) -> int:
	var a := parse_floor(address_floor)
	if a > 0:
		return a
	if preview >= 1 and preview <= MAX_FLOOR:
		return preview
	return maxi(fallback, 1)


## True when the address or the preview file (not the fallback) starts runs on a later floor: such
## a session keeps no progress.
static func is_preview_start(address_floor: String, preview: int) -> bool:
	return start_floor(address_floor, preview, 1) > 1
