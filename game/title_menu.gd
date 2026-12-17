class_name TitleMenu
extends Control
## v0.12 the start flow (Mark, 15 Dec 2026: "we should start having a proper game menu to start.
## Press start. Select 1/3 save games. Choose a character or view achievements. Maybe have some
## challenges."): the title, the three personnel files (save slots, SaveSlots), the main menu,
## the character pick and the challenges, drawn on the 480x270 game grid in the HUD's pixel faces
## and palette. The achievements page and the options are the HUD's own (the game hides this
## screen while they show). Every string comes from the string tables.
##
## The navigation is a small state machine, press(action) with action one of up, down, left,
## right, ok, back, delete, so the keys, the pad and the tests drive it the same way; a click or
## tap goes through click(p). Both return a command for the game ({} for none):
##   {"do": "slot", "slot": k}            open personnel file k (the game loads its progress)
##   {"do": "delete", "slot": k}          shred file k (after the confirmation here)
##   {"do": "achievements"} / {"do": "options"}
##   {"do": "start", "character": c, "challenge": id}   start the run ("" for no challenge)

enum S { TITLE, SLOTS, CONFIRM, MENU, CHARS, CHALLENGES, ACHIEVEMENTS }

const MENU_ITEMS: Array[String] = ["play", "challenges", "achievements", "options", "files"]
const MENU_KEYS := {"play": "UI_FRONT_PLAY", "challenges": "UI_FRONT_CHALLENGES", "achievements": "UI_FRONT_ACHIEVEMENTS",
	"options": "UI_FRONT_OPTIONS", "files": "UI_FRONT_FILES"}
const STAT_ORDER: Array[String] = ["moveSpeed", "damage", "fireRate", "range", "health"]

var state := S.TITLE
var slot_pick := 0
## The open file (0..2), -1 before one is chosen.
var slot := -1
var confirm_yes := false
var menu_pick := 0
var char_pick := 0
var chal_pick := 0
## The challenge the character pick starts ("" for a normal run).
var challenge := ""
## Per slot SaveSlots.summary() dictionaries.
var summaries: Array = [{"empty": true}, {"empty": true}, {"empty": true}]
## The theme's characters (theme.json characters.list) and challenges (Challenges.list).
var characters: Array = []
var challenges: Array = []
var touch_on := false
var pack: ThemePack
var pal := {}
## Set by the game: the seed of this week's challenge (shown with it).
var weekly_code := ""
var _font: FontFile
var _small: FontFile
var _t := 0.0
## A short line on the screen (e.g. "File 2 shredded."), for NOTICE_TIME seconds.
var _notice := ""
var _notice_t := 0.0
const NOTICE_TIME := 2.5
## The back button, top left, on the screens a touch could otherwise not leave.
const BACK_RECT := Rect2(6, 6, 24, 16)
## [Rect2, kind, index] of what can be clicked on the screen drawn last.
var _hits: Array = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(GameView.SIZE)
	var ui: Dictionary = pack.meta.get("ui", {}) if pack != null else {}
	_font = _pixel_font(ui.get("font", ""))
	_small = _pixel_font(ui.get("smallFont", ""))


func _pixel_font(rel: String) -> FontFile:
	if rel.is_empty() or pack == null:
		return null
	var f: FontFile = pack.dir_resource(rel)
	if f == null:
		return null
	f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	f.hinting = TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	return f


func _process(delta: float) -> void:
	if visible:
		_t += delta
		_notice_t = maxf(_notice_t - delta, 0.0)
		queue_redraw()


## Shows `text` on the menu for a moment (the HUD's toasts are under this screen).
func notice(text: String) -> void:
	_notice = text
	_notice_t = NOTICE_TIME


## True while a screen of this menu (not the HUD's achievements) is on.
func covering() -> bool:
	return visible and state != S.ACHIEVEMENTS


# --- navigation -------------------------------------------------------------------------------

func press(action: String) -> Dictionary:
	match state:
		S.TITLE:
			if action != "":
				state = S.SLOTS
		S.SLOTS:
			match action:
				"left", "up":
					slot_pick = posmod(slot_pick - 1, SaveSlots.COUNT)
				"right", "down":
					slot_pick = posmod(slot_pick + 1, SaveSlots.COUNT)
				"ok":
					return {"do": "slot", "slot": slot_pick}
				"delete":
					if not _summary(slot_pick).get("empty", true):
						confirm_yes = false
						state = S.CONFIRM
				"back":
					state = S.TITLE
		S.CONFIRM:
			match action:
				"left", "right", "up", "down":
					confirm_yes = not confirm_yes
				"ok":
					state = S.SLOTS
					if confirm_yes:
						confirm_yes = false
						return {"do": "delete", "slot": slot_pick}
				"back":
					confirm_yes = false
					state = S.SLOTS
		S.MENU:
			match action:
				"up", "left":
					menu_pick = posmod(menu_pick - 1, MENU_ITEMS.size())
				"down", "right":
					menu_pick = posmod(menu_pick + 1, MENU_ITEMS.size())
				"ok":
					return _menu_ok()
				"back":
					state = S.SLOTS
		S.CHARS:
			match action:
				"left", "up":
					char_pick = posmod(char_pick - 1, maxi(characters.size(), 1))
				"right", "down":
					char_pick = posmod(char_pick + 1, maxi(characters.size(), 1))
				"ok":
					return {"do": "start", "character": char_pick, "challenge": challenge}
				"back":
					state = S.CHALLENGES if not challenge.is_empty() else S.MENU
					challenge = ""
		S.CHALLENGES:
			match action:
				"up", "left":
					chal_pick = posmod(chal_pick - 1, maxi(challenges.size(), 1))
				"down", "right":
					chal_pick = posmod(chal_pick + 1, maxi(challenges.size(), 1))
				"ok":
					if not challenges.is_empty():
						challenge = str(challenges[chal_pick].get("id", ""))
						state = S.CHARS
				"back":
					state = S.MENU
		S.ACHIEVEMENTS:
			if action == "back":
				state = S.MENU
	return {}


func _menu_ok() -> Dictionary:
	match MENU_ITEMS[menu_pick]:
		"play":
			challenge = ""
			state = S.CHARS
		"challenges":
			state = S.CHALLENGES
		"achievements":
			state = S.ACHIEVEMENTS
			return {"do": "achievements"}
		"options":
			return {"do": "options"}
		"files":
			state = S.SLOTS
	return {}


## The game opened file k: on to the main menu, the file's own character picked.
func opened(k: int, summary: Dictionary) -> void:
	slot = k
	summaries[k] = summary
	char_pick = clampi(int(summary.get("character", 0)), 0, maxi(characters.size() - 1, 0))
	menu_pick = 0
	state = S.MENU


## A click or tap at `p` (game pixels): picks and activates what is there.
func click(p: Vector2) -> Dictionary:
	if state == S.TITLE:
		return press("ok")
	if has_back() and BACK_RECT.has_point(p):
		return press("back")
	for h in _hits:
		if not (h[0] as Rect2).has_point(p):
			continue
		var k: int = h[2]
		match h[1]:
			"slot":
				slot_pick = k
				return press("ok")
			"shred":
				slot_pick = k
				return press("delete")
			"confirm":
				confirm_yes = k == 1
				return press("ok")
			"menu":
				menu_pick = k
				return press("ok")
			"char":
				if char_pick == k:
					return press("ok")
				char_pick = k
				return {}
			"chal":
				if chal_pick == k:
					return press("ok")
				chal_pick = k
				return {}
			"back":
				return press("back")
	return {}


func _summary(k: int) -> Dictionary:
	return summaries[k] if k >= 0 and k < summaries.size() else {"empty": true}


# --- drawing ----------------------------------------------------------------------------------

func _c(token: String) -> Color:
	return pal.get(token, Color.MAGENTA)


func _draw() -> void:
	_hits.clear()
	if state == S.ACHIEVEMENTS:
		return
	_backdrop()
	match state:
		S.TITLE:
			_title()
		S.SLOTS, S.CONFIRM:
			_slots()
			if state == S.CONFIRM:
				_confirm()
		S.MENU:
			_main_menu()
		S.CHARS:
			_chars()
		S.CHALLENGES:
			_challenges()
	if has_back():
		_back_button()
	if _notice_t > 0.0 and not _notice.is_empty():
		var w := _w(_font, 16, _notice)
		draw_rect(Rect2(floorf((GameView.SIZE.x - w) / 2.0) - 4, 232, ceilf(w) + 8, 16), Color(_c("ink"), 0.9))
		_centred(_font, 16, _notice, 244.0, _c("paper"))
	_say(_small, 8, tr("UI_VERSION") % str(ProjectSettings.get_setting("application/config/version", "?")),
		Vector2(GameView.SIZE.x - 3, GameView.SIZE.y - 2), Color(_c("wall"), 0.8), true)


## The screens with a drawn back button.
func has_back() -> bool:
	return state in [S.SLOTS, S.CHARS, S.CHALLENGES]


## A button with a left arrow (drawn, no text): back one screen, for touch and the mouse.
func _back_button() -> void:
	var r := BACK_RECT
	draw_rect(r, _c("night"))
	draw_rect(r, _c("slate"), false, 1.0)
	var mid := r.position + Vector2(7, r.size.y / 2.0)
	for i in 5:
		draw_rect(Rect2(mid.x + i, mid.y - i, 1, 2 * i + 1), _c("paper"))
	draw_rect(Rect2(mid.x + 4, mid.y - 1, 9, 3), _c("paper"))


## An office after hours: ceiling tiles, two lit tubes, the carpet and a skirting line.
func _backdrop() -> void:
	var w := GameView.SIZE.x
	var h := GameView.SIZE.y
	draw_rect(Rect2(0, 0, w, h), _c("ink"))
	draw_rect(Rect2(0, 0, w, 150), _c("night"))
	var grid := Color(_c("slate"), 0.35)
	for x in range(0, w, 40):
		draw_rect(Rect2(x, 0, 1, 150), grid)
	for y in range(0, 150, 30):
		draw_rect(Rect2(0, y, w, 1), grid)
	# Two tubes; the right one flickers now and then (time only: no RNG).
	for k in 2:
		var x := 92.0 + k * 256.0
		var on := k == 0 or fmod(_t, 7.0) < 6.6 or int(_t * 20.0) % 3 != 0
		draw_rect(Rect2(x, 8, 40, 4), _c("fluorescent") if on else _c("slate"))
		if on:
			draw_rect(Rect2(x - 6, 12, 52, 1), Color(_c("fluorescent"), 0.25))
	draw_rect(Rect2(0, 150, w, h - 150), _c("carpet").darkened(0.55))
	draw_rect(Rect2(0, 150, w, 2), _c("slate"))
	for x in range(0, w, 16):
		draw_rect(Rect2(x, 152 + (x / 16 % 2) * 30, 8, 1), Color(_c("carpet"), 0.25))


func _title() -> void:
	var name_ := tr("THEME_NAME")
	var lines := _wrap_words(_font, 32, name_, 220.0)
	var y := 42.0
	for line in lines:
		_centred(_font, 32, line, y + 2.0, _c("ink"))
		_centred(_font, 32, line, y, _c("player"))
		y += 25.0
	_centred(_small, 8, tr("UI_FRONT_TAGLINE"), y - 6.0, _c("possessed"))
	# The three colleagues of the player, standing on the carpet.
	var n := characters.size()
	for k in n:
		_sprite(characters[k], Vector2(240.0 + (k - (n - 1) / 2.0) * 70.0, 222.0), 2)
	if fmod(_t, 1.0) < 0.62:
		_centred(_font, 20, tr("UI_FRONT_PRESS_TOUCH" if touch_on else "UI_FRONT_PRESS"), 250.0, _c("paper"))


## v0.15 a character's portrait (theme.json character `portrait`), or null.
func _portrait(ch: Dictionary) -> Texture2D:
	var rel := str(ch.get("portrait", ""))
	if pack == null or rel.is_empty() or not ResourceLoader.exists(pack.dir + rel):
		return null
	return pack.texture(rel)


func _sprite(ch: Dictionary, feet: Vector2, scale_: int) -> void:
	if pack == null:
		return
	var rel := str(ch.get("sprite", pack.meta.get("player", {}).get("sprite", "")))
	if rel.is_empty() or not ResourceLoader.exists(pack.dir + rel):
		rel = str(pack.meta.get("player", {}).get("sprite", ""))
	var tex := pack.texture(rel)
	if tex == null:
		return
	var frames := int(pack.meta.get("player", {}).get("frames", 1))
	var fw := tex.get_width() / frames
	var fh := tex.get_height()
	# A slow step on the spot.
	var frame := int(_t * 4.0) % frames if scale_ > 1 else 0
	var size_ := Vector2(fw, fh) * scale_
	var at := (feet - Vector2(size_.x / 2.0, size_.y)).floor()
	draw_rect(Rect2(feet.x - size_.x * 0.3, feet.y - 2, size_.x * 0.6, 3), Color(_c("ink"), 0.55))
	draw_texture_rect_region(tex, Rect2(at, size_), Rect2(frame * fw, 0, fw, fh))


func _header(key: String, sub := "") -> void:
	_centred(_font, 20, tr(key), 24.0, _c("player"))
	if not sub.is_empty():
		_centred(_small, 8, sub, 36.0, _c("wall"))


func _hint(key: String) -> void:
	var text := tr(key + "_TOUCH" if touch_on else key)
	_centred(_small, 8, text, 262.0, _c("wall"))


func _slots() -> void:
	_header("UI_FRONT_FILES_TITLE")
	for k in SaveSlots.COUNT:
		var s := _summary(k)
		var card := Rect2(20 + k * 150, 52, 140, 152)
		var on := k == slot_pick
		var empty: bool = s.get("empty", true)
		var paper: Color = _c("desk") if not empty else _c("slate")
		# The folder tab, then the folder.
		draw_rect(Rect2(card.position + Vector2(0, -9), Vector2(64, 10)), paper)
		draw_rect(card, paper)
		draw_rect(Rect2(card.position + Vector2(4, 4), card.size - Vector2(8, 8)), paper.lightened(0.08) if not empty else paper.darkened(0.15))
		if on:
			draw_rect(card.grow(2.0), _c("player"), false, 2.0)
		var ink: Color = _c("ink") if not empty else _c("wall")
		_say(_small, 8, tr("UI_FRONT_FILE") % (k + 1), card.position + Vector2(4, -2), ink)
		var x := card.position.x + 10
		var y := card.position.y + 22
		if empty:
			_say(_font, 20, tr("UI_FRONT_EMPTY"), Vector2(x, y + 4), _c("paper") if on else _c("wall"))
			for line in _wrap_words(_small, 8, tr("UI_FRONT_EMPTY_LINE"), card.size.x - 20):
				y += 10
				_say(_small, 8, line, Vector2(x, y + 14), _c("wall"))
		else:
			var ch: Dictionary = characters[clampi(int(s.get("character", 0)), 0, characters.size() - 1)] if not characters.is_empty() else {}
			_sprite(ch, Vector2(card.end.x - 26, card.position.y + 58), 1)
			_say(_font, 16, tr(str(ch.get("name", ""))), Vector2(x, y), _c("ink"))
			var rows := [tr("UI_FRONT_RUNS") % int(s.get("runs", 0)), tr("UI_FRONT_BEST") % int(s.get("best_floor", 0)),
				tr("UI_FRONT_ACH") % [int(s.get("earned", 0)), int(s.get("total", 0))],
				tr("UI_FRONT_CHALLENGES_DONE") % [s.get("challenges", []).size(), challenges.size()]]
			y += 52
			for r in rows:
				_say(_small, 8, r, Vector2(x, y), _c("ink"))
				y += 11
			var last := str(s.get("last_played", ""))
			if not last.is_empty():
				_say(_small, 8, tr("UI_FRONT_LAST") % last, Vector2(x, card.end.y - 8), Color(_c("ink"), 0.7))
			# The shredder button under a filled file.
			var b := Rect2(card.position.x, card.end.y + 6, card.size.x, 13)
			draw_rect(b, _c("night"))
			draw_rect(b, _c("alert") if on else _c("slate"), false, 1.0)
			_say(_small, 8, tr("UI_FRONT_SHRED"), Vector2(b.position.x + b.size.x / 2.0 - _w(_small, 8, tr("UI_FRONT_SHRED")) / 2.0, b.end.y - 3), _c("alert") if on else _c("wall"))
			_hits.append([b, "shred", k])
		_hits.append([card, "slot", k])
	if state != S.CONFIRM:
		_hint("UI_FRONT_FILES_KEYS")


func _confirm() -> void:
	_hits.clear()
	draw_rect(Rect2(Vector2.ZERO, GameView.SIZE), Color(_c("ink"), 0.7))
	var box := Rect2(70, 78, 340, 116)
	draw_rect(box.grow(1), _c("ink"))
	draw_rect(box, _c("night"))
	draw_rect(box, _c("alert"), false, 1.0)
	var s := _summary(slot_pick)
	_centred(_font, 20, tr("UI_FRONT_SHRED_Q") % (slot_pick + 1), box.position.y + 22, _c("paper"))
	var y := box.position.y + 38
	for line in _wrap_words(_small, 8, tr("UI_FRONT_SHRED_BODY") % [int(s.get("runs", 0)), int(s.get("earned", 0))], box.size.x - 24):
		_centred(_small, 8, line, y, _c("wall"))
		y += 10
	var labels := [tr("UI_FRONT_SHRED_NO"), tr("UI_FRONT_SHRED_YES")]
	for k in 2:
		var on := (k == 1) == confirm_yes
		var r := Rect2(box.position.x + 20 + k * 160, box.end.y - 34, 140, 22)
		draw_rect(r, (_c("alert") if k == 1 else _c("slate")) if on else _c("ink"))
		draw_rect(r, _c("paper") if on else _c("slate"), false, 1.0)
		var t: String = labels[k]
		_say(_font, 16, t, Vector2(r.position.x + (r.size.x - _w(_font, 16, t)) / 2.0, r.end.y - 6), _c("paper") if on else _c("wall"))
		_hits.append([r, "confirm", k])
	_hint("UI_FRONT_CONFIRM_KEYS")


func _main_menu() -> void:
	var s := _summary(slot)
	var ch: Dictionary = characters[clampi(char_pick, 0, characters.size() - 1)] if not characters.is_empty() else {}
	_header("UI_FRONT_MENU_TITLE", tr("UI_FRONT_FILE") % (slot + 1) + "  ·  " + tr(str(ch.get("name", ""))))
	for k in MENU_ITEMS.size():
		var on := k == menu_pick
		var y := 72.0 + k * 26.0
		var r := Rect2(40, y - 17, 220, 24)
		if on:
			draw_rect(r, Color(_c("player"), 0.18))
			draw_rect(Rect2(r.position, Vector2(3, r.size.y)), _c("player"))
		_say(_font, 20, tr(MENU_KEYS[MENU_ITEMS[k]]), Vector2(52, y), _c("player") if on else _c("paper"))
		_hits.append([r, "menu", k])
	# The file's memo on the right: who, how far, and the character on the carpet.
	var memo := Rect2(290, 48, 160, 70)
	draw_rect(memo, _c("paper"))
	draw_rect(Rect2(memo.position, Vector2(memo.size.x, 12)), _c("desk"))
	_say(_small, 8, tr("UI_FRONT_MEMO"), memo.position + Vector2(5, 9), _c("ink"))
	var rows := [tr("UI_FRONT_RUNS") % int(s.get("runs", 0)), tr("UI_FRONT_BEST") % int(s.get("best_floor", 0)),
		tr("UI_FRONT_ACH") % [int(s.get("earned", 0)), int(s.get("total", 0))],
		tr("UI_FRONT_CHALLENGES_DONE") % [s.get("challenges", []).size(), challenges.size()]]
	var y := memo.position.y + 24
	for r in rows:
		_say(_small, 8, r, Vector2(memo.position.x + 6, y), _c("ink"))
		y += 11
	_sprite(ch, Vector2(370, 236), 2)
	_hint("UI_FRONT_MENU_KEYS")


func _chars() -> void:
	var sub := ""
	if not challenge.is_empty():
		var c := _challenge(challenge)
		sub = tr("UI_FRONT_CHALLENGE_ON") % tr(str(c.get("name", "")))
	_header("UI_FRONT_CHARS_TITLE", sub)
	var n := maxi(characters.size(), 1)
	var col := 440.0 / n
	for k in characters.size():
		var ch: Dictionary = characters[k]
		var on := k == char_pick
		var r := Rect2(20 + k * col, 44, col - 8, 170)
		draw_rect(r, Color(_c("night"), 0.9))
		draw_rect(r, _c("player") if on else _c("slate"), false, 2.0 if on else 1.0)
		# v0.15 the portrait (the design sheet's bust) with the walking sprite beside it.
		var por := _portrait(ch)
		if por != null:
			var pw := por.get_width()
			var px := r.position.x + 6.0
			draw_texture(por, Vector2(px, r.position.y + 6.0), Color.WHITE if on else Color(0.72, 0.72, 0.78))
			_sprite(ch, Vector2(px + pw + (r.size.x - pw - 12.0) / 2.0 + 2.0, r.position.y + 70.0), 1)
		else:
			_sprite(ch, Vector2(r.position.x + r.size.x / 2.0, r.position.y + 70.0), 1)
		var nm := tr(str(ch.get("name", "")))
		_say(_font, 16, nm, Vector2(r.position.x + (r.size.x - _w(_font, 16, nm)) / 2.0, r.position.y + 86), _c("player") if on else _c("paper"))
		var role := tr(str(ch.get("role", ""))) if ch.has("role") else ""
		var y := r.position.y + 110
		if not role.is_empty():
			# A long title (The Network Engineer) wraps inside the card.
			var ry := r.position.y + 97
			for line in _wrap_words(_small, 8, role, r.size.x - 8.0):
				_say(_small, 8, line, Vector2(r.position.x + (r.size.x - _w(_small, 8, line)) / 2.0, ry), _c("desk"))
				ry += 9
			y = maxf(y, ry + 4)
		for id in STAT_ORDER:
			_say(_small, 8, _stat_abbr(id), Vector2(r.position.x + 8, y), _c("wall"))
			var pips := stat_pips(ch.get("stats", {}), id)
			for p in 6:
				draw_rect(Rect2(r.position.x + 40 + p * 7, y - 6, 5, 5), _c("uptime-on") if p < pips else _c("uptime-off"))
			y += 8
		_hits.append([r, "char", k])
	if not characters.is_empty():
		var ch: Dictionary = characters[clampi(char_pick, 0, characters.size() - 1)]
		var start := _start_text(ch)
		var y := 226.0
		for line in _wrap_words(_small, 8, tr(str(ch.get("desc", ""))) + "  " + start, 440.0):
			_say(_small, 8, line, Vector2(20, y), _c("desk"))
			y += 10
	_hint("UI_FRONT_CHARS_KEYS")


## The short name of a stat for the pick screen: the letters in brackets of the sheet's name
## ("Hallway Hustle (HUS)" gives HUS), else the whole name.
func _stat_abbr(id: String) -> String:
	var full := tr("SHEET_STAT_" + id.to_upper())
	var a := full.rfind("(")
	var b := full.rfind(")")
	return full.substr(a + 1, b - a - 1) if a >= 0 and b > a else full


## Pips out of 6 for a character's stat against the base (3 = the base value).
static func stat_pips(stats: Dictionary, id: String) -> int:
	var base: float = StatBlock.BASE.get(id, 1.0)
	var s: Dictionary = stats.get(id, {})
	var v := (base + float(s.get("flat", 0.0))) * float(s.get("mult", 1.0))
	return clampi(roundi(3.0 * v / maxf(base, 0.001)), 1, 6)


func _start_text(ch: Dictionary) -> String:
	var names := []
	for id in ch.get("start", []):
		var it := pack.item(str(id)) if pack != null else null
		if it != null:
			names.append(tr(it.name))
	if ch.get("random_active", false):
		names.append(tr("UI_FRONT_RANDOM_ITEM"))
	return tr("UI_FRONT_START_WITH") % ", ".join(names) if not names.is_empty() else ""


func _challenge(id: String) -> Dictionary:
	for c in challenges:
		if str(c.get("id", "")) == id:
			return c
	return {}


func _challenges() -> void:
	_header("UI_FRONT_CHALLENGES_TITLE")
	var done: Array = _summary(slot).get("challenges", [])
	for k in challenges.size():
		var c: Dictionary = challenges[k]
		var on := k == chal_pick
		var y := 62.0 + k * 24.0
		var r := Rect2(20, y - 16, 200, 22)
		if on:
			draw_rect(r, Color(_c("player"), 0.18))
			draw_rect(Rect2(r.position, Vector2(3, r.size.y)), _c("player"))
		# A box, ticked when the file has done it.
		var box := Rect2(28, y - 10, 8, 8)
		draw_rect(box, _c("paper"))
		draw_rect(box.grow(-1), _c("ink"))
		if done.has(str(c.get("id", ""))):
			# A tick, bigger than the box.
			for i in 3:
				draw_rect(Rect2(28 + i, y - 7 + i, 2, 2), _c("uptime-on"))
			for i in 6:
				draw_rect(Rect2(31 + i, y - 5 - i, 2, 2), _c("uptime-on"))
		_say(_font, 16, tr(str(c.get("name", ""))), Vector2(42, y - 2), _c("player") if on else _c("paper"))
		_hits.append([r, "chal", k])
	if challenges.is_empty():
		return
	var c: Dictionary = challenges[clampi(chal_pick, 0, challenges.size() - 1)]
	var panel := Rect2(232, 46, 228, 196)
	draw_rect(panel, _c("paper"))
	draw_rect(Rect2(panel.position, Vector2(panel.size.x, 14)), _c("desk"))
	_say(_small, 8, tr("UI_FRONT_BRIEF"), panel.position + Vector2(6, 10), _c("ink"))
	var x := panel.position.x + 8
	var y := panel.position.y + 30
	for line in _wrap_words(_font, 16, tr(str(c.get("name", ""))), panel.size.x - 16):
		_say(_font, 16, line, Vector2(x, y), _c("ink"))
		y += 13
	y += 3
	for line in _wrap_words(_small, 8, tr(str(c.get("desc", ""))), panel.size.x - 16):
		_say(_small, 8, line, Vector2(x, y), _c("ink"))
		y += 10
	y += 6
	for line in rule_lines(c):
		for part in _wrap_words(_small, 8, "- " + line, panel.size.x - 16):
			_say(_small, 8, part, Vector2(x, y), _c("slate"))
			y += 10
	var goal := tr("UI_FRONT_GOAL") % int(c.get("goal_floor", 1))
	if done.has(str(c.get("id", ""))):
		goal += "  " + tr("UI_FRONT_DONE")
	_say(_small, 8, goal, Vector2(x, panel.end.y - 8), _c("ink"))
	_hint("UI_FRONT_CHALLENGES_KEYS")


## What a challenge changes, one line each (string tables).
func rule_lines(c: Dictionary) -> Array:
	var out := []
	if str(c.get("seed", "")) == "weekly":
		out.append(tr("UI_FRONT_RULE_WEEKLY") % weekly_code)
	elif not str(c.get("seed", "")).is_empty():
		out.append(tr("UI_FRONT_RULE_SEED") % str(c["seed"]))
	if c.has("start_floor"):
		out.append(tr("UI_FRONT_RULE_FLOOR") % int(c["start_floor"]))
	if c.has("enemy_speed"):
		out.append(tr("UI_FRONT_RULE_SPEED") % roundi((float(c["enemy_speed"]) - 1.0) * 100.0))
	if c.has("enemy_attack_rate"):
		out.append(tr("UI_FRONT_RULE_RATE") % roundi((float(c["enemy_attack_rate"]) - 1.0) * 100.0))
	var st: Dictionary = c.get("stats", {})
	for id in st:
		var m := float(st[id].get("mult", 1.0))
		if not is_equal_approx(m, 1.0):
			out.append(tr("UI_FRONT_RULE_STAT") % [tr("SHEET_STAT_" + str(id).to_upper()), roundi(m * 100.0)])
	return out


# --- text helpers (the HUD's, on this canvas) ---------------------------------------------------

func _w(font: Font, font_size: int, text: String) -> float:
	return font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x if font != null else 0.0


func _centred(font: Font, font_size: int, text: String, y: float, colour: Color) -> void:
	if font == null or text.is_empty():
		return
	draw_string(font, Vector2(floorf((GameView.SIZE.x - _w(font, font_size, text)) / 2.0), y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, colour)


func _say(font: Font, font_size: int, text: String, at: Vector2, colour: Color, right := false) -> void:
	if font == null or text.is_empty():
		return
	var x := at.x - (_w(font, font_size, text) if right else 0.0)
	draw_string(font, Vector2(floorf(x), floorf(at.y)), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, colour)


func _wrap_words(font: Font, font_size: int, text: String, width: float) -> PackedStringArray:
	var out := PackedStringArray()
	if font == null:
		return out
	var line := ""
	for word in text.split(" ", false):
		var t: String = word if line.is_empty() else line + " " + word
		if not line.is_empty() and _w(font, font_size, t) > width:
			out.append(line)
			line = word
		else:
			line = t
	if not line.is_empty():
		out.append(line)
	return out
