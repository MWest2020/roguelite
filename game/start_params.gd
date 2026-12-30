class_name StartParams
extends RefCounted
## v0.17 where a new run starts, chosen from outside the game: the Web address (`?floor=N`,
## `?seed=CODE`, `?style=a|b` for a style slice) and a preview branch's `res://preview.cfg`
## (`start_floor=N`, `style=a|b`). Pure functions, so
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


## The seed characters in a pasted or addressed text, upper-cased, in order, never padded:
## "Seed KANTRFGH", "seed: kant-rfgh" and " KANTRFGH\n" all give KANTRFGH (a leading word "seed"
## before a separator is a label, not part of the code; spaces, dashes and other characters
## outside the seed alphabet are dropped).
static func clean_seed(text: String) -> String:
	var t := text.strip_edges().to_upper()
	if t.begins_with("SEED") and t.length() > 4 and not RngStreams.ALPHABET.contains(t[4]):
		t = t.substr(4)
	var out := ""
	for c in t:
		if RngStreams.ALPHABET.contains(c):
			out += c
	return out


## The seed the address's `?seed=` asks for: exactly 8 seed characters once cleaned
## (clean_seed), else "" (the game then ignores it and says so; it is never padded or cut into
## some other seed behind the player's back).
static func address_seed(text: String) -> String:
	var code := clean_seed(text)
	return code if RngStreams.is_valid(code) else ""


## The style slice in preview.cfg's text ("a" or "b"; docs/plans/art-overhaul.md), or "" when it
## names none: one line `style=a`. A preview of a look opens in that look without a parameter.
static func preview_style_in(text: String) -> String:
	for raw in text.split("\n"):
		var line := raw.strip_edges()
		if line.is_empty() or line.begins_with(";") or line.begins_with("#") or line.begins_with("["):
			continue
		var eq_at := line.find("=")
		if eq_at > 0 and line.substr(0, eq_at).strip_edges() == "style":
			return slice_style(line.substr(eq_at + 1).strip_edges().trim_prefix("\"").trim_suffix("\""))
	return ""


## The style of the build's preview.cfg, "" when the file is absent or names none.
static func preview_style(path := PREVIEW_PATH) -> String:
	if not FileAccess.file_exists(path):
		return ""
	return preview_style_in(FileAccess.get_file_as_string(path))


## The value of `key` in preview.cfg's text ("" when it names none): one line `key=value`; blank
## lines, `;` or `#` comments and a [section] line are skipped; quotes around the value dropped.
static func preview_value_in(text: String, key: String) -> String:
	for raw in text.split("\n"):
		var line := raw.strip_edges()
		if line.is_empty() or line.begins_with(";") or line.begins_with("#") or line.begins_with("["):
			continue
		var eq_at := line.find("=")
		if eq_at > 0 and line.substr(0, eq_at).strip_edges() == key:
			return line.substr(eq_at + 1).strip_edges().trim_prefix("\"").trim_suffix("\"")
	return ""


## The text of the build's preview.cfg, "" when the build carries none (every release).
static func preview_text(path := PREVIEW_PATH) -> String:
	return FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""


## v0.17 the preview playtest kit (game/playtest_kit.gd) this session plays with, "" for none.
## The address's `?kit=` wins over preview.cfg's `kit=` ("off", "0" or "none" switch a
## preview.cfg kit off), but both count ONLY in a build that carries preview.cfg
## (`preview_present`): a release has no such file, so neither `?kit=op` nor anything else opens
## the kit there. A kit name the game does not know is no kit.
static func kit(address_kit: String, preview_cfg_text: String, preview_present: bool) -> String:
	if not preview_present:
		return ""
	var a := address_kit.strip_edges().to_lower()
	if a in ["off", "0", "none", "no"]:
		return ""
	if a in PlaytestKit.KITS:
		return a
	var c := preview_value_in(preview_cfg_text, "kit").to_lower()
	return c if c in PlaytestKit.KITS else ""


## The build id the export wrote into a preview build's preview.cfg (`build=<commit>`), "" when
## absent; the preview's corner shows it, so a phone that still runs an older build shows that.
static func preview_build(preview_cfg_text: String) -> String:
	return preview_value_in(preview_cfg_text, "build").substr(0, 12)


## The look the game itself is drawn in (docs/reference/style-a.md): "a" (style A, the pixel look
## on a 640x360 grid) or "" (the game's own). The first that says something wins: the command line
## (`--look=a`), the address (`?look=a`), a preview build's preview.cfg (`look=a`); `off` or `game`
## names the game's own look (so `?look=off` plays a style A preview in the old look). Behind this
## flag until Mark says style A is the game's look. Pure, so the tests run it.
static func look(conf: String, address := "", preview_cfg_text := "") -> String:
	for s in [conf, address, preview_value_in(preview_cfg_text, "look")]:
		var v: String = s.strip_edges().to_lower()
		if v in ["off", "game", "0"]:
			return ""
		if v == "a":
			return "a"
	return ""


## "a" or "b" from text (any case), "" for anything else.
static func slice_style(text: String) -> String:
	var s := text.strip_edges().to_lower()
	return s if s in ["a", "b"] else ""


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


## True when the address or the preview file (not the fallback) starts runs on a later floor.
static func is_preview_start(address_floor: String, preview: int) -> bool:
	return start_floor(address_floor, preview, 1) > 1


## Does this session read and write the player's progress files? Never for the bot, a
## screenshot, a test (no_settings, no_progress) or a menu screenshot (show_front), as before;
## and (v0.17) never in a preview session, one whose runs start on a later floor through the
## address or preview.cfg: a preview is no career. main.gd sets `_keep_progress` from this.
static func keeps_progress(config: Dictionary, address_floor: String, preview: int) -> bool:
	if config.get("bot", false) or config.has("screenshot") or config.get("no_progress", false) \
			or config.get("no_settings", false) or config.has("show_front"):
		return false
	return not is_preview_start(address_floor, preview)


## May this build carry a preview.cfg? Only a preview build: the environment says so
## (ROGUELITE_PREVIEW=1) or the branch is `preview/<topic>`. tests/unit/test_seeds.gd fails the
## build when the file is committed anywhere else, so it never reaches a release.
static func preview_file_allowed(env_flag: String, branches: Array) -> bool:
	if env_flag.strip_edges() in ["1", "true", "yes"]:
		return true
	for b in branches:
		if str(b).begins_with("preview/"):
			return true
	return false
