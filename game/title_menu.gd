class_name TitleMenu
extends PixelUi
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
##   {"do": "start", "character": c, "challenge": id}   start the run ("" for no challenge);
##                                        v0.17 with "seed": code when the player chose a seed
##   {"do": "continue", "slot": k}        v0.17 the title's Continue: open the file used last
##   {"do": "quit"}                       v0.17 the title's Quit (desktop builds only)
##
## v0.17 the title screen (Mark, 26 Dec 2026: "een vervanging nodig voor het godot scherm. Een
## titelscreen dus. De artstyle wat er allemaal in de game zit."): the office after hours with the
## city through the window, the possessed colleagues and the four player characters breathing in
## their idle poses, the name as a logo that now and then switches off and on again, and a menu:
## Continue (the file used last), Start (the files), Settings, Credits (and Quit on a desktop).
## What stands where is the theme's (theme.json `title`); every string is in the string tables.
##
## Lore phase 1 (docs/plans/lore-q3.md §7, concept A "the window leaks"; Mark, 26 Dec 2026:
## "opstartscherm iets meer iets visueels"): when the theme's `title` has a `rift`, a violet rift
## stands in the night sky behind the logo, pulsing slowly, and the city's lit windows near it take
## its colour. In the power cut the rift is the only light: its glow widens, a tall figure with a
## mask on a stick (`rift.figure`) stands against it, and the colleagues' eyes glow violet instead
## of going out. No RNG: the rift's shape and the dither are fixed.

enum S { TITLE, SLOTS, CONFIRM, MENU, CHARS, CHALLENGES, ACHIEVEMENTS, CREDITS, SEED }

const TITLE_KEYS := {"continue": "UI_TITLE_CONTINUE", "start": "UI_TITLE_START", "options": "UI_TITLE_OPTIONS",
	"credits": "UI_TITLE_CREDITS", "quit": "UI_TITLE_QUIT"}
## The title's menu plate (the lines hit-test inside it).
const TITLE_MENU_X := 170.0
const TITLE_MENU_Y := 146.0
const TITLE_MENU_W := 140.0
const TITLE_STEP := 19.0
## Seconds between the logo's switch-offs, and how long it stays off.
## The office's power cut: the logo, the tubes and the colleagues' eyes go out for LOGO_OFF s,
## first LOGO_FIRST s after the title shows, then every LOGO_CYCLE s, and come back with a flash.
const LOGO_CYCLE := 9.0
const LOGO_OFF := 0.42
const LOGO_FIRST := 3.6
## The window onto the city (the logo stands in front of it).
const WINDOW := Rect2(64, 18, 352, 74)

const MENU_ITEMS: Array[String] = ["play", "seed", "challenges", "achievements", "options", "files"]
const MENU_KEYS := {"play": "UI_FRONT_PLAY", "seed": "UI_FRONT_SEED", "challenges": "UI_FRONT_CHALLENGES", "achievements": "UI_FRONT_ACHIEVEMENTS",
	"options": "UI_FRONT_OPTIONS", "files": "UI_FRONT_FILES"}
const STAT_ORDER: Array[String] = ["moveSpeed", "damage", "fireRate", "range", "health"]

var state := S.TITLE
var title_pick := 0
## Set by the game: the file used last (settings slots/last; -1 for none) for Continue, and
## whether this build may quit (a desktop build, not the Web).
var last_slot := -1
var can_quit := false
## Set by the game: f(texture) -> the possessed eyes' glow texture (main.gd _glow_texture), or null.
var glow_fn: Callable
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
## Set by the game: the seed of this week's challenge (shown with it).
var weekly_code := ""
## v0.17 replayable seeds (Mark, 28 Dec 2026: "Also need replayable seeds"): the main menu's
## "Seeded run" opens the seed screen (S.SEED): eight boxes and a small keyboard of the seed
## alphabet (RngStreams.ALPHABET, 31 characters, and an erase key), a "daily seed" button (the
## game sets `daily_code`: the same seed for everybody that day) and Start. A keyboard types
## straight into the boxes (seed_type); the pad and touch pick the keys. `seed_code` is the seed
## the character pick then starts with ("" for a fresh one).
var seed_entry := ""
var seed_code := ""
var daily_code := ""
## The picked key: x 0..7, y 0..3 on the keyboard (the last cell erases); y 4 the buttons' row
## (x 0..3 the daily seed, 4..7 Start).
var seed_cur := Vector2i.ZERO
## True once the arrows (or the stick) moved the pick: Enter then presses the picked key, as it
## does on every other menu. While the player only types, Enter starts.
var seed_nav := false
const SEED_COLS := 8
const SEED_ROWS := 4
var _t := 0.0
## The title scene, built on first draw from theme.json `title`: [texture, glow or null, cell
## size, position of the feet, flipped, phase] per colleague; [texture, position] per prop.
var _cast: Array = []
var _props: Array = []
var _scene_built := false
## The skyline drawn once (the window's static pixels) and its few windows that switch on and
## off: [position, lit colour, dark colour, id, lit at first].
var _skyline: ImageTexture
var _blinkers: Array = []
## Concept A: the rift's two looks (lit office, power cut), the figure, the rift's x in the window
## (-1: no rift), and per colleague its eyes' glow recoloured violet (null without a glow).
var _rift_tex: ImageTexture
var _rift_cut_tex: ImageTexture
var _rift_figure: Texture2D
var _rift_x := -1
var _violet_glow: Array = []
## The ordered dither of the rift's glow (style guide §10: no gradients).
const BAYER4 := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
## The rift's sideways wobble per 4 rows of the window (a fixed jagged crack).
const RIFT_WOBBLE := [0, 1, 1, 2, 1, 0, -1, -1, 0, 1, 2, 2, 1, 0, -1, -2, -1, 0, 1, 1]
## The credits' page: 0 the people and tools, 1 the engine's licence text.
var credits_page := 0
## The licence page's first line shown (it is longer than a screen), and how many lines it has.
var licence_scroll := 0
var _licence_lines := 0
const LICENCE_ROWS := 22
## A short line on the screen (e.g. "File 2 shredded."), for NOTICE_TIME seconds.
var _notice := ""
var _notice_t := 0.0
const NOTICE_TIME := 2.5
## The back button, top left, on the screens a touch could otherwise not leave.
const BACK_RECT := Rect2(6, 6, 24, 16)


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

## The title menu's lines: Continue only with a file used last that is on disk, Quit only where
## a build can quit.
func title_items() -> Array[String]:
	var out: Array[String] = []
	if continue_slot() >= 0:
		out.append("continue")
	out.append_array(["start", "options", "credits"])
	if can_quit:
		out.append("quit")
	return out


## The file Continue opens: the one used last, or (shredded since) the first filled one; -1 none.
func continue_slot() -> int:
	if last_slot >= 0 and not _summary(last_slot).get("empty", true):
		return last_slot
	if last_slot < 0:
		return -1
	for k in SaveSlots.COUNT:
		if not _summary(k).get("empty", true):
			return k
	return -1


func _title_ok() -> Dictionary:
	var items := title_items()
	match items[clampi(title_pick, 0, items.size() - 1)]:
		"continue":
			return {"do": "continue", "slot": continue_slot()}
		"start":
			state = S.SLOTS
		"options":
			return {"do": "options"}
		"credits":
			state = S.CREDITS
			credits_page = 0
		"quit":
			return {"do": "quit"}
	return {}


func press(action: String) -> Dictionary:
	match state:
		S.TITLE:
			var n := title_items().size()
			match action:
				"up", "left":
					title_pick = posmod(title_pick - 1, n)
				"down", "right":
					title_pick = posmod(title_pick + 1, n)
				"ok":
					return _title_ok()
		S.CREDITS:
			match action:
				"ok":
					# On the licences: on through the text, then back to the credits.
					if credits_page == 1 and licence_scroll + LICENCE_ROWS < _licence_lines:
						licence_scroll += LICENCE_ROWS - 2
					else:
						credits_page = 1 - credits_page
						licence_scroll = 0
				"down", "right":
					if credits_page == 1:
						licence_scroll = clampi(licence_scroll + 4, 0, maxi(_licence_lines - LICENCE_ROWS, 0))
				"up", "left":
					if credits_page == 1:
						licence_scroll = maxi(licence_scroll - 4, 0)
				"back":
					if credits_page == 1:
						credits_page = 0
						licence_scroll = 0
					else:
						state = S.TITLE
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
					title_pick = 0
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
					var cmd := {"do": "start", "character": char_pick, "challenge": challenge}
					if not seed_code.is_empty():
						cmd["seed"] = seed_code
					return cmd
				"back":
					state = S.CHALLENGES if not challenge.is_empty() else (S.SEED if not seed_code.is_empty() else S.MENU)
					challenge = ""
					seed_code = ""
		S.SEED:
			match action:
				"left":
					seed_cur.x = posmod(seed_cur.x - (4 if seed_cur.y == SEED_ROWS else 1), SEED_COLS)
					seed_nav = true
				"right":
					seed_cur.x = posmod(seed_cur.x + (4 if seed_cur.y == SEED_ROWS else 1), SEED_COLS)
					seed_nav = true
				"up":
					seed_cur.y = posmod(seed_cur.y - 1, SEED_ROWS + 1)
					seed_nav = true
				"down":
					seed_cur.y = posmod(seed_cur.y + 1, SEED_ROWS + 1)
					seed_nav = true
				"ok":
					_seed_key()
				"enter":
					# The keyboard's Enter: the picked key or button once the arrows moved the
					# pick; straight to Start while the player only typed.
					if seed_nav or seed_cur.y >= SEED_ROWS:
						_seed_key()
					else:
						_seed_submit()
				"submit":
					_seed_submit()
				"delete", "backspace":
					seed_entry = seed_entry.substr(0, maxi(seed_entry.length() - 1, 0))
				"daily":
					_seed_daily()
				"back":
					state = S.MENU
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
			seed_code = ""
			state = S.CHARS
		"seed":
			challenge = ""
			seed_code = ""
			seed_entry = ""
			seed_cur = Vector2i.ZERO
			seed_nav = false
			state = S.SEED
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


## The seed screen's picked key or button, pressed.
func _seed_key() -> void:
	if seed_cur.y >= SEED_ROWS:
		if seed_cur.x < SEED_COLS / 2:
			_seed_daily()
		else:
			_seed_submit()
		return
	var k := seed_cur.y * SEED_COLS + seed_cur.x
	if k < RngStreams.ALPHABET.length():
		_seed_add(RngStreams.ALPHABET[k])
		# The eighth character picked: the pick goes to Start.
		if seed_entry.length() == RngStreams.CODE_LENGTH:
			seed_cur = Vector2i(SEED_COLS / 2, SEED_ROWS)
	else:
		press("backspace")


## The day's seed in the boxes, the pick on Start.
func _seed_daily() -> void:
	seed_entry = daily_code if RngStreams.is_valid(daily_code) else seed_entry
	seed_cur = Vector2i(SEED_COLS / 2, SEED_ROWS)


## Start: on to the character pick with the seed in the boxes; a seed is 8 characters, a shorter
## one is refused with a line (never padded behind the player's back).
func _seed_submit() -> void:
	if not RngStreams.is_valid(seed_entry):
		notice(tr("UI_FRONT_SEED_SHORT") % RngStreams.CODE_LENGTH)
		return
	seed_code = seed_entry
	challenge = ""
	state = S.CHARS


## One seed character into the next box; with the boxes full a line says so (nothing is dropped
## silently).
func _seed_add(c: String) -> void:
	if seed_entry.length() >= RngStreams.CODE_LENGTH:
		notice(tr("UI_FRONT_SEED_FULL"))
	else:
		seed_entry += c


## Typed text on the seed screen: the seed alphabet's characters go into the boxes (lower case
## too); anything else is refused with a line that says why (the alphabet has no 0/O or 1/I/L, so
## a seed read aloud is unambiguous). Typing takes Enter back to "start" (seed_nav).
func seed_type(text: String) -> void:
	if state != S.SEED:
		return
	var refused := false
	for c in text.to_upper():
		if c == " " or c == "-":
			continue
		if not RngStreams.ALPHABET.contains(c):
			refused = true
		else:
			_seed_add(c)
			seed_nav = false
	# The boxes typed full: the pick goes to Start (as after a paste), so Enter starts this seed
	# wherever the arrows left the pick (on the daily seed, say).
	if seed_entry.length() == RngStreams.CODE_LENGTH:
		seed_cur = Vector2i(SEED_COLS / 2, SEED_ROWS)
	if refused:
		notice(tr("UI_FRONT_SEED_BAD"))


## Pasted text replaces what is in the boxes: its seed characters, a leading "seed" label and
## separators dropped (StartParams.clean_seed), cut to eight. Text without any is refused.
func seed_paste(text: String) -> void:
	if state != S.SEED:
		return
	var code := StartParams.clean_seed(text)
	if code.is_empty():
		notice(tr("UI_FRONT_SEED_BAD"))
		return
	seed_entry = code.substr(0, RngStreams.CODE_LENGTH)
	seed_nav = false
	if seed_entry.length() == RngStreams.CODE_LENGTH:
		seed_cur = Vector2i(SEED_COLS / 2, SEED_ROWS)


## The game opened file k: on to the main menu, the file's own character picked.
func opened(k: int, summary: Dictionary) -> void:
	slot = k
	summaries[k] = summary
	char_pick = clampi(int(summary.get("character", 0)), 0, maxi(characters.size() - 1, 0))
	menu_pick = 0
	state = S.MENU


## The mouse over a line of the title or the main menu picks it.
func hover(p: Vector2) -> void:
	for h in _hits:
		if not (h[0] as Rect2).has_point(p):
			continue
		match h[1]:
			"title":
				title_pick = h[2]
			"menu":
				menu_pick = h[2]
		return


## A click or tap at `p` (game pixels): picks and activates what is there.
func click(p: Vector2) -> Dictionary:
	if state == S.CREDITS and not back_rect().has_point(p):
		return press("ok")
	if has_back() and back_rect().has_point(p):
		return press("back")
	for h in _hits:
		if not (h[0] as Rect2).has_point(p):
			continue
		var k: int = h[2]
		match h[1]:
			"title":
				title_pick = k
				return press("ok")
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
			"seedkey":
				seed_cur = Vector2i(k % SEED_COLS, k / SEED_COLS)
				return press("ok")
			"seeddaily":
				return press("daily")
			"seedgo":
				return press("submit")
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

func _draw() -> void:
	_hits.clear()
	if state == S.ACHIEVEMENTS:
		return
	if state != S.TITLE:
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
		S.SEED:
			_seed_screen()
		S.CREDITS:
			_credits()
	if has_back():
		_back_button()
	if _notice_t > 0.0 and not _notice.is_empty():
		var w := _w(_font, 16, _notice)
		if GameView.style_a:
			AUi.panel(self, Rect2(floorf((GameView.SIZE.x - w) / 2.0) - 6, 232, ceilf(w) + 12, 16), _c("ink"), _c("slate"), _c("ink"))
		else:
			draw_rect(Rect2(floorf((GameView.SIZE.x - w) / 2.0) - 4, 232, ceilf(w) + 8, 16), Color(_c("ink"), 0.9))
		_centred(_font, 16, _notice, 244.0, _c("paper"))
	var version := tr("UI_VERSION") % str(ProjectSettings.get_setting("application/config/version", "?"))
	if GameView.style_a:
		# (phase 1c: no text without a backing: the version on an ink plate, as in the HUD)
		var vp := AUi.to_px(Vector2(GameView.SIZE.x - 3 - _w(_small, 8, version), GameView.SIZE.y - 2))
		draw_rect(AUi.px_rect(vp.x - 4, vp.y - 8, 640 - vp.x + 4, 11), _c("ink"))
	_say(_small, 8, version, Vector2(GameView.SIZE.x - 3, GameView.SIZE.y - 2), AUi.HINT if GameView.style_a else Color(_c("wall"), 0.8), true)


## The screens with a drawn back button.
func has_back() -> bool:
	return state in [S.SLOTS, S.CHARS, S.CHALLENGES, S.CREDITS, S.SEED]


## Style A, phase 1c (the gate's fifth round: "two panel styles"): every menu screen is the
## screen of one of the office's beige monitors, as the pause menu, on the title's picture of
## the office (dimmed). The screen has a title bar: the back button, the title, and at the right
## a small line about it; a rule and the keys hint along its bottom (_hint).
const SCREEN_A := Rect2(16, 12, 448, 244)
const BAR_A := 22.0
## The screen drawn last by _screen_a (for the back button and the hint).
var _scr := SCREEN_A


func _screen_a(key: String, sub := "", box := SCREEN_A) -> Rect2:
	_scr = AUi.screen(self, box, _c("night"), _c("slate"), BAR_A)
	var tx := _scr.position.x + (36.0 if has_back() else 10.0)
	_say(_font, 20, tr(key), Vector2(tx, _scr.position.y + 16.5), _c("player"))
	if not sub.is_empty():
		# (the line about it at the right of the bar; what does not fit beside the title is cut)
		var room := _scr.end.x - 8.0 - (tx + _w(_font, 20, tr(key)) + 12.0)
		var t := sub.to_upper()
		while t.length() > 4 and _w(_small, 8, t) > room:
			t = t.substr(0, t.length() - 2) + "."
		_say(_small, 8, t, Vector2(_scr.end.x - 8.0, _scr.position.y + 14.0), AUi.HINT, true)
	return _scr


## The back button's rectangle: the top left corner, in style A inside the screen's title bar.
func back_rect() -> Rect2:
	if not GameView.style_a:
		return BACK_RECT
	var box := CREDITS_SCREEN_A if state == S.CREDITS and credits_page == 0 else SCREEN_A
	return Rect2(box.position.x + 4.0, box.position.y + 3.0, 24.0, 16.5)


## A button with a left arrow (drawn, no text): back one screen, for touch and the mouse.
func _back_button() -> void:
	var r := back_rect()
	if GameView.style_a:
		# Style A: a flat plate in a one-pixel border, the arrow drawn pixel for pixel.
		var s := AUi.panel(self, r, _c("night"), AUi.HINT, _c("ink"))
		AUi.stamp(self, s.position + Vector2(8, 5) * AUi.PX, PackedStringArray([
			".....p..........",
			"....pp..........",
			"...ppp..........",
			"..pppppppppppppp",
			".ppppppppppppppp",
			"pppppppppppppppp",
			".ppppppppppppppp",
			"..pppppppppppppp",
			"...ppp..........",
			"....pp..........",
			".....p..........",
		]), {"p": _c("paper")})
		return
	AUi.fill(self, r, _c("night"))
	AUi.frame(self, r, _c("slate"))
	var mid := r.position + Vector2(7, r.size.y / 2.0)
	for i in 5:
		AUi.fill(self, Rect2(mid.x + i, mid.y - i, 1, 2 * i + 1), _c("paper"))
	AUi.fill(self, Rect2(mid.x + 4, mid.y - 1, 9, 3), _c("paper"))


## Style A's menu backdrop, in buffer pixels: the office of the style frame after hours. A dark
## wall with a skirting board, two tubes on it (the right one flickers), and the floor's tiles
## (32 x 28 with a dark joint, as the room's). Flat colours only.
func _backdrop_a() -> void:
	# Phase 1c: the title's picture of the office, dimmed as the room is under the pause menu
	# (the gate's fifth round: the drawn wall and tubes were a second backdrop).
	if pack != null and pack.has_style("title/title.png"):
		draw_texture(pack.texture("title/title.png"), Vector2.ZERO)
		AUi.veil(self, Rect2(Vector2.ZERO, Vector2(GameView.SIZE)), Color(_c("ink"), 0.5))
		return
	var skirt := 200.0
	draw_rect(AUi.px_rect(0, 0, 640, skirt), _c("night"))
	draw_rect(AUi.px_rect(0, skirt, 640, 360 - skirt), AUi.FLOOR_TILE)
	for x in range(16, 640, 32):
		draw_rect(AUi.px_rect(x, skirt, 1, 360 - skirt), AUi.FLOOR_JOINT)
	for y in range(int(skirt) + 28, 360, 28):
		draw_rect(AUi.px_rect(0, y, 640, 1), AUi.FLOOR_JOINT)
	draw_rect(AUi.px_rect(0, skirt - 5, 640, 4), _c("slate"))
	draw_rect(AUi.px_rect(0, skirt - 6, 640, 1), _c("uptime-off"))
	draw_rect(AUi.px_rect(0, skirt - 1, 640, 1), _c("ink"))
	for k in 2:
		var x := 122.0 + k * 342.0
		var on := k == 0 or fmod(_t, 7.0) < 6.6 or int(_t * 20.0) % 3 != 0
		draw_rect(AUi.px_rect(x - 1, 9, 56, 7), _c("ink"))
		draw_rect(AUi.px_rect(x, 10, 54, 5), _c("fluorescent") if on else _c("slate"))
		if on:
			draw_rect(AUi.px_rect(x, 10, 54, 1), Color.WHITE)
			draw_rect(AUi.px_rect(x, 14, 54, 1), _c("toxic-olive"))


## An office after hours: ceiling tiles, two lit tubes, the carpet and a skirting line.
func _backdrop() -> void:
	if GameView.style_a:
		_backdrop_a()
		return
	var w := GameView.SIZE.x
	var h := GameView.SIZE.y
	AUi.fill(self, Rect2(0, 0, w, h), _c("ink"))
	AUi.fill(self, Rect2(0, 0, w, 150), _c("night"))
	var grid := Color(_c("slate"), 0.35)
	for x in range(0, w, 40):
		AUi.fill(self, Rect2(x, 0, 1, 150), grid)
	for y in range(0, 150, 30):
		AUi.fill(self, Rect2(0, y, w, 1), grid)
	# Two tubes; the right one flickers now and then (time only: no RNG).
	for k in 2:
		var x := 92.0 + k * 256.0
		var on := k == 0 or fmod(_t, 7.0) < 6.6 or int(_t * 20.0) % 3 != 0
		AUi.fill(self, Rect2(x, 8, 40, 4), _c("fluorescent") if on else _c("slate"))
		if on:
			AUi.fill(self, Rect2(x - 6, 12, 52, 1), Color(_c("fluorescent"), 0.25))
	AUi.fill(self, Rect2(0, 150, w, h - 150), _c("carpet").darkened(0.55))
	AUi.fill(self, Rect2(0, 150, w, 2), _c("slate"))
	for x in range(0, w, 16):
		AUi.fill(self, Rect2(x, 152 + (x / 16 % 2) * 30, 8, 1), Color(_c("carpet"), 0.25))


## v0.17 the title screen: the office after hours (the window, the props and the colleagues of
## theme.json `title`), the light of its two tubes, the logo, the menu plate and a line about the
## picked line.
func _title() -> void:
	# Style A has its own title picture (docs/reference/style-a.md): the frame's office at night;
	# the name and the menu are drawn over it as always.
	if pack != null and pack.has_style("title/title.png"):
		draw_texture(pack.texture("title/title.png"), Vector2.ZERO)
		_logo()
		_title_menu()
		return
	_build_scene()
	_title_scene()
	_logo()
	_title_menu()


func _title_cfg() -> Dictionary:
	return pack.meta.get("title", {}) if pack != null else {}


## A small integer hash for the scene's fixed "random" layout (no RNG: it is the same every time).
static func _hash(a: int, b: int) -> int:
	var h := (a * 73856093) ^ (b * 19349663) ^ 0x5bd1e995
	h = (h ^ (h >> 13)) * 1274126177
	return (h ^ (h >> 16)) & 0x7fffffff


## True during the office's power cut (the logo's joke).
func power_cut() -> bool:
	if _t < LOGO_FIRST:
		return false
	return fmod(_t - LOGO_FIRST, LOGO_CYCLE) < LOGO_OFF


## True for the bright flash just after the power comes back.
func _power_flash() -> bool:
	if _t < LOGO_FIRST + LOGO_OFF:
		return false
	var ph := fmod(_t - LOGO_FIRST, LOGO_CYCLE)
	return ph >= LOGO_OFF and ph < LOGO_OFF + 0.1


## Reads the scene once: each colleague's idle row (row 0 of its v0.17 sheet) as its own texture,
## with the glow of its possessed eyes (as the game draws it), the props and the skyline.
func _build_scene() -> void:
	if _scene_built or pack == null:
		return
	_scene_built = true
	var cfg := _title_cfg()
	var defs := {}
	for d in pack.enemy_defs():
		defs[str(d.get("id", ""))] = d
	for c in cfg.get("cast", []):
		var d: Dictionary = defs.get(str(c.get("id", "")), {})
		var anim = d.get("anim", null)
		if not anim is Dictionary or not ResourceLoader.exists(pack.dir + str(anim.get("sheet", ""))):
			continue
		var cell := Vector2i(int(anim.get("cell", [44, 64])[0]), int(anim.get("cell", [44, 64])[1]))
		var img := pack.texture(str(anim["sheet"])).get_image()
		img.decompress()
		var row := ImageTexture.create_from_image(img.get_region(Rect2i(0, 0, cell.x * 4, cell.y)))
		var glow: Texture2D = glow_fn.call(row) if glow_fn.is_valid() else null
		_cast.append([row, glow, cell, Vector2(float(c.get("x", 0)), float(c.get("feet", 160))), bool(c.get("flip", false)),
			float(_hash(_cast.size(), 7) % 100) / 100.0])
	for pr in cfg.get("props", []):
		var rel := str(pr.get("sprite", ""))
		if rel.is_empty() or not ResourceLoader.exists(pack.dir + rel):
			continue
		_props.append([pack.texture(rel), Vector2(float(pr.get("x", 0)), float(pr.get("bottom", 134))), bool(pr.get("flip", false))])
	# Back to front: who stands higher is drawn first.
	_cast.sort_custom(func(a, b): return a[3].y < b[3].y)
	_rift_x = -1
	_rift_figure = null
	_rift_tex = null
	_rift_cut_tex = null
	_violet_glow.clear()
	var rift = cfg.get("rift", {})
	if rift is Dictionary and not rift.is_empty():
		_rift_x = int(rift.get("x", int(WINDOW.size.x) - 52))
		var frel := str(rift.get("figure", ""))
		if not frel.is_empty() and ResourceLoader.exists(pack.dir + frel):
			_rift_figure = pack.texture(frel)
		# Bright, near-white violet: the eyes must read in a 0.42 s cut.
		for c in _cast:
			_violet_glow.append(_recolour(c[1], _c("paper").lerp(_c("void"), 0.4)))
	_build_skyline()
	if _rift_x >= 0:
		_rift_tex = _build_rift(0.8, 9.0)
		_rift_cut_tex = _build_rift(1.0, 30.0, true)


## A glow texture with its colour swapped (its alpha kept), or null.
static func _recolour(glow: Texture2D, col: Color) -> Texture2D:
	if glow == null:
		return null
	var img := glow.get_image()
	if img == null:
		return null
	img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	for y in img.get_height():
		for x in img.get_width():
			var a := img.get_pixel(x, y).a
			if a > 0.0:
				img.set_pixel(x, y, Color(col, a))
	return ImageTexture.create_from_image(img)


## The rift's rows in the window: a tear in the sky, ending above the lower towers.
const RIFT_TOP := 3
const RIFT_BOTTOM := 50


## The rift's centre x (in the window) on row y of the window.
func _rift_centre(y: int) -> int:
	return _rift_x + int(RIFT_WOBBLE[(y >> 2) % RIFT_WOBBLE.size()])


## How open the rift is on row y, 0..1: a lens, widest a little above its middle, closed at
## both ends.
func _rift_open(y: int) -> float:
	if y < RIFT_TOP or y > RIFT_BOTTOM:
		return 0.0
	var t := float(y - RIFT_TOP) / float(RIFT_BOTTOM - RIFT_TOP)
	return sin(PI * pow(t, 0.8))


## The rift's half-width on row y (0: only the hairline).
func _rift_half(y: int) -> int:
	return int(round(2.0 * _rift_open(y)))


## The rift drawn once into a window-sized texture: a pale core, a violet edge, and a glow that
## fades out over `reach` pixels (wider where the rift is open, tapering at its ends) in the
## ordered dither; `strength` scales how dense the glow is. `full` (the power cut) lets the glow
## run on down to the sill below the crack, so the whole figure stands against light.
func _build_rift(strength: float, reach: float, full := false) -> ImageTexture:
	var w := int(WINDOW.size.x)
	var h := int(WINDOW.size.y)
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var core := _c("paper").lerp(_c("void"), 0.22)
	var edge := _c("void").lightened(0.35)
	var deep := _c("void").darkened(0.2)
	var dim := _c("void").darkened(0.55)
	for y in range(maxi(RIFT_TOP - 6, 0), h if full else mini(RIFT_BOTTOM + 7, h)):
		var cx := _rift_centre(clampi(y, RIFT_TOP, RIFT_BOTTOM))
		var open := _rift_open(y)
		var hw := _rift_half(y)
		# The glow's reach follows the opening, with a little left past the ends.
		var ends := 1.0 - clampf(maxf(RIFT_TOP - y, y - RIFT_BOTTOM) / 6.0, 0.0, 1.0)
		var r := reach * (0.3 * ends + 0.7 * open)
		if full and y > RIFT_BOTTOM:
			# Widening with depth from where the tip left off: the light falls down behind the
			# figure, no box and no step.
			r = reach * (0.3 + 0.75 * float(y - RIFT_BOTTOM) / float(maxi(h - RIFT_BOTTOM, 1)))
		if r < 1.0:
			continue
		for x in range(maxi(cx - int(r) - hw - 1, 0), mini(cx + int(r) + hw + 2, w)):
			var d := absi(x - cx)
			if open > 0.0 and d <= hw - 1:
				img.set_pixel(x, y, core)
			elif open > 0.0 and d <= hw:
				img.set_pixel(x, y, edge)
			else:
				var glow := clampf((1.0 - float(d - hw) / r) * strength, 0.0, 1.0)
				if glow > float(BAYER4[(y % 4) * 4 + x % 4]) / 16.0:
					img.set_pixel(x, y, deep if glow > 0.55 else dim)
	return ImageTexture.create_from_image(img)


## The night skyline through the window, drawn once into a texture: two rows of towers and their
## windows, a few of which switch on and off slowly (drawn over it each frame). Behind the logo
## (the middle of the window) the towers are darker and their windows stay dark, so the name
## reads against a calm sky.
func _build_skyline() -> void:
	var r := WINDOW
	var w := int(r.size.x)
	var h := int(r.size.y)
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var sky := _c("night").darkened(0.45)
	img.fill(sky)
	img.fill_rect(Rect2i(0, h - 30, w, 30), sky.lerp(_c("void"), 0.1))
	var calm := Rect2(r.size.x / 2.0 - 112.0, 0, 224.0, r.size.y - 6.0)
	# Concept A: lit windows near the rift take its colour (the city leans towards it).
	var pulled := _c("void").lightened(0.45)
	for layer in 2:
		var bld := _c("slate").darkened(0.35) if layer == 0 else _c("slate").darkened(0.1)
		var lit := bld.lerp(_c("fluorescent"), 0.35) if layer == 0 else bld.lerp(_c("weekend-warm"), 0.6)
		var x := -float(_hash(layer, 9) % 10)
		var i := 0
		while x < w:
			var bw := 12 + _hash(i, 11 + layer) % (18 if layer == 0 else 26)
			var bh := mini((30 if layer == 0 else 12) + _hash(i, 21 + layer) % (36 if layer == 0 else 30), h - 4)
			var top := h - bh
			var x0 := maxi(int(x), 0)
			var x1 := mini(int(x) + bw, w)
			if x1 > x0:
				var mid := (x0 + x1) / 2.0
				var col := bld.darkened(0.3) if calm.has_point(Vector2(mid, top)) or calm.has_point(Vector2(mid, h - 8)) else bld
				img.fill_rect(Rect2i(x0, top, x1 - x0, bh), col)
				for wy in range(top + 3, h - 2, 5):
					for wx in range(int(x) + 2, int(x) + bw - 2, 4):
						if wx < x0 or wx + 2 > x1 or calm.has_point(Vector2(wx, wy)):
							continue
						var id := i * 7919 + wy * 31 + wx + layer * 104729
						var on := _hash(id, 3) % (11 if layer == 0 else 7) == 0
						var lit_here := lit
						if _rift_x >= 0 and absi(wx - _rift_x) < 26:
							lit_here = pulled if absi(wx - _rift_x) < 14 else lit.lerp(pulled, 0.6)
						if _hash(id, 4) % 17 == 0:
							_blinkers.append([r.position + Vector2(wx, wy), lit_here, col, id, on])
						elif on:
							img.fill_rect(Rect2i(wx, wy, 2, 2), lit_here)
			x += bw + 1 + _hash(i, 31 + layer) % (4 if layer == 0 else 7)
			i += 1
	_skyline = ImageTexture.create_from_image(img)


func _title_scene() -> void:
	var w := float(GameView.SIZE.x)
	var floor_y := float(_title_cfg().get("floor_y", 132))
	var cut := power_cut()
	AUi.fill(self, Rect2(0, 0, w, floor_y), _c("night"))
	# The wall's panels.
	var grid := Color(_c("slate"), 0.35)
	for x in range(0, int(w), 40):
		AUi.fill(self, Rect2(x, 0, 1, floor_y), grid)
	AUi.fill(self, Rect2(0, 14, w, 1), grid)
	_window(WINDOW)
	# The carpet and the skirting.
	AUi.fill(self, Rect2(0, floor_y, w, GameView.SIZE.y - floor_y), _c("carpet").darkened(0.62))
	AUi.fill(self, Rect2(0, floor_y, w, 2), _c("slate"))
	for x in range(0, int(w), 16):
		AUi.fill(self, Rect2(x, floor_y + 22 + (x / 16 % 2) * 34, 8, 1), Color(_c("carpet"), 0.18))
	# The tubes' light: a stepped cone down the wall and a pool on the carpet (as the rooms'
	# light, game/light_view.gd), and two pools where the four stand. Off during the power cut.
	var xs: Array = _title_cfg().get("players_x", [44, 108, 372, 436])
	var py := float(_title_cfg().get("players_feet", 244))
	if not cut:
		for k in 2:
			var cx := 112.0 + k * 256.0
			# The right tube's flicker takes its light with it.
			if k == 1 and not _right_tube_on():
				continue
			for step in 3:
				var bot := floor_y + 40.0
				var a := 0.035 + step * 0.012
				var tw := 20.0 - step * 5.0
				var bw := 70.0 - step * 18.0
				draw_colored_polygon(PackedVector2Array([Vector2(cx - tw, 8), Vector2(cx + tw, 8), Vector2(cx + bw, bot), Vector2(cx - bw, bot)]),
					Color(_c("fluorescent"), a))
			_pool(Vector2(cx, floor_y + 40.0), Vector2(78, 18), _c("fluorescent"), 0.05)
		for side in 2:
			var px := (float(xs[0]) + float(xs[1])) / 2.0 if side == 0 else (float(xs[2]) + float(xs[3])) / 2.0
			_pool(Vector2(px, py), Vector2(66, 14), _c("weekend-warm"), 0.05)
		if _rift_tex != null:
			_rift_spill(0.3)
		_rift_lit()
	elif _rift_cut_tex != null:
		_rift_spill()
	for pr in _props:
		var tex: Texture2D = pr[0]
		var at: Vector2 = pr[1]
		draw_texture_rect(tex, Rect2(Vector2(at.x - tex.get_width() / 2.0, at.y - tex.get_height()).floor(), tex.get_size() * Vector2(-1 if pr[2] else 1, 1)), false)
	# The colleagues, possessed, each breathing on its own beat (the idle row at ~6 fps).
	for c in _cast:
		var row: Texture2D = c[0]
		var cell: Vector2i = c[2]
		var feet: Vector2 = c[3]
		var frame := int((_t + float(c[5]) * 4.0) * 6.0) % 4
		var at := Vector2(feet.x - cell.x / 2.0, feet.y - cell.y).floor()
		var src := Rect2(frame * cell.x, 0, cell.x, cell.y)
		var dst := Rect2(at, Vector2(cell) * Vector2(-1 if c[4] else 1, 1))
		_shadow(feet, cell.x * 0.56)
		draw_texture_rect_region(row, dst, src)
		if c[1] != null and not cut:
			# The eyes' glow, breathing slowly; out in the power cut.
			var a := 0.65 + 0.35 * sin(_t * 2.1 + float(c[5]) * TAU)
			draw_texture_rect_region(c[1], dst, src, Color(1, 1, 1, a))
	# The four players in front, two a side, facing the middle: the idle breath and a blink.
	for k in mini(characters.size(), xs.size()):
		_idle_player(characters[k], Vector2(float(xs[k]), py), float(xs[k]) > w / 2.0, k)
	# The tubes themselves (the right one flickers now and then), drawn last over the wall.
	for k in 2:
		var x := 92.0 + k * 256.0
		var on := not cut and (k == 0 or _right_tube_on())
		AUi.fill(self, Rect2(x, 4, 40, 4), _c("fluorescent") if on else _c("slate"))
		if on:
			AUi.fill(self, Rect2(x - 6, 8, 52, 1), Color(_c("fluorescent"), 0.25))
	_vignette()
	if cut:
		# The power cut darkens the whole office (the city outside stays lit); the menu stays.
		AUi.fill(self, Rect2(Vector2.ZERO, GameView.SIZE), Color(_c("ink"), 0.62))
		if _skyline != null:
			draw_texture_rect(_skyline, WINDOW, false, Color(1, 1, 1, 0.75))
		if _rift_cut_tex != null:
			_rift_in_cut()


## The right tube: it flickers now and then; next to the rift (concept A) it is nearly dead and
## only sputters on for a moment, so the rift never sits in its light cone (review of #134).
func _right_tube_on() -> bool:
	if _rift_x >= 0:
		return fmod(_t, 4.3) < 0.3 and int(_t * 20.0) % 3 != 0
	return fmod(_t, 7.0) < 6.6 or int(_t * 20.0) % 3 != 0


## Concept A in the power cut: the rift's light spills over the sill and onto the carpet below
## the window, in flat steps. Drawn under the colleagues (the light falls on the wall and the
## floor, not on their faces) and before the cut's dark overlay, so it is drawn brighter; with
## the lights on a faint `k` of it balances the dark right half.
func _rift_spill(k := 1.0) -> void:
	var spill_x := WINDOW.position.x + _rift_x
	var floor_y := float(_title_cfg().get("floor_y", 132))
	for step in 3:
		var a := (0.13 + step * 0.08) * k
		var tw := 26.0 - step * 7.0
		var bw := 60.0 - step * 16.0
		draw_colored_polygon(PackedVector2Array([Vector2(spill_x - tw, WINDOW.end.y + 3), Vector2(spill_x + tw, WINDOW.end.y + 3),
			Vector2(spill_x + bw, floor_y + 30.0), Vector2(spill_x - bw, floor_y + 30.0)]), Color(_c("void"), a))
	_pool(Vector2(spill_x, floor_y + 30.0), Vector2(62, 12), _c("void"), 0.18 * k)


## Concept A in the power cut: the rift the only light, wide; the figure against it, behind the
## glass (the mullions over it); the colleagues' eyes violet.
func _rift_in_cut() -> void:
	draw_texture(_rift_cut_tex, WINDOW.position)
	if _rift_figure != null:
		# The crack runs between its head and the mask; the rim light is on the rift's side.
		var at := Vector2(WINDOW.position.x + _rift_x - 20.0, WINDOW.end.y - _rift_figure.get_height()).floor()
		draw_texture(_rift_figure, at)
	_mullions(WINDOW, 0.45)
	for k in _cast.size():
		var c: Array = _cast[k]
		var glow: Texture2D = _violet_glow[k] if k < _violet_glow.size() else null
		if glow == null:
			continue
		var cell: Vector2i = c[2]
		var feet: Vector2 = c[3]
		var frame := int((_t + float(c[5]) * 4.0) * 6.0) % 4
		var at := Vector2(feet.x - cell.x / 2.0, feet.y - cell.y).floor()
		var dst := Rect2(at, Vector2(cell) * Vector2(-1 if c[4] else 1, 1))
		var src := Rect2(frame * cell.x, 0, cell.x, cell.y)
		# Twice: a soft glow alone is too dim to read in the cut.
		draw_texture_rect_region(glow, dst, src)
		draw_texture_rect_region(glow, dst, src)


## A light pool on the floor: three flat stepped ellipses (pixel art: no gradient).
func _pool(at: Vector2, radius: Vector2, col: Color, alpha: float) -> void:
	for step in 3:
		var f := 1.0 - step * 0.3
		var pts := PackedVector2Array()
		for i in 20:
			var a := TAU * i / 20.0
			pts.append((at + Vector2(cos(a) * radius.x * f, sin(a) * radius.y * f)).round())
		draw_colored_polygon(pts, Color(col, alpha))


## A contact shadow: a small pixel ellipse of three rows under the feet.
func _shadow(feet: Vector2, width: float) -> void:
	var w := roundf(width)
	var c := Color(_c("ink"), 0.5)
	AUi.fill(self, Rect2(roundf(feet.x - w / 2.0) + 3, feet.y - 2, w - 6, 1), c)
	AUi.fill(self, Rect2(roundf(feet.x - w / 2.0), feet.y - 1, w, 2), c)
	AUi.fill(self, Rect2(roundf(feet.x - w / 2.0) + 3, feet.y + 1, w - 6, 1), c)


## The dark edges of the rooms' light (light_view.gd's vignette), in four flat bands.
func _vignette() -> void:
	var w := float(GameView.SIZE.x)
	var h := float(GameView.SIZE.y)
	for k in 4:
		var a := 0.16 - k * 0.04
		var d := 6.0 * k
		AUi.fill(self, Rect2(d, 0, 6, h), Color(_c("ink"), a))
		AUi.fill(self, Rect2(w - d - 6, 0, 6, h), Color(_c("ink"), a))
		AUi.fill(self, Rect2(0, h - d - 6, w, 6), Color(_c("ink"), a))


func _window(r: Rect2) -> void:
	AUi.fill(self, r.grow(3), _c("slate"))
	AUi.fill(self, r.grow(1), _c("ink"))
	if _skyline != null:
		draw_texture(_skyline, r.position)
	for b in _blinkers:
		var on: bool = b[4]
		if int((_t + float(_hash(int(b[3]), 5) % 9)) / 5.0) % 2 == 1:
			on = not on
		if on:
			AUi.fill(self, Rect2(b[0], Vector2(2, 2)), b[1])
	_mullions(r)


## Concept A, lit: the rift over the tubes' light (it is light itself, and the cone must not wash
## it out), breathing in three flat steps with a brighter beat every few seconds; the mullions
## over it again, so it stays behind the glass.
func _rift_lit() -> void:
	if _rift_tex == null:
		return
	var steps := [0.7, 0.85, 1.0]
	var k := int(floor((sin(_t * 1.6) + 1.0) * 1.5)) % 3
	if fmod(_t, 5.3) < 0.25:
		k = 2
	draw_texture(_rift_tex, WINDOW.position, Color(1, 1, 1, steps[k]))
	_mullions(WINDOW)


## The window's mullions, its middle bar and the sill; `a` dims them (the power cut).
func _mullions(r: Rect2, a := 1.0) -> void:
	for k in range(1, 4):
		AUi.fill(self, Rect2(r.position.x + k * r.size.x / 4.0 - 1, r.position.y, 2, r.size.y), Color(_c("slate"), a))
	AUi.fill(self, Rect2(r.position.x, r.position.y + 26, r.size.x, 1), Color(_c("slate"), 0.6 * a))
	AUi.fill(self, Rect2(r.position.x - 6, r.end.y + 3, r.size.x + 12, 3), Color(_c("wall").darkened(0.45), a))
	AUi.fill(self, Rect2(r.position.x - 6, r.end.y + 6, r.size.x + 12, 1), Color(_c("ink"), a))


## The on-the-spot step of a character in the menus: one whole walk cycle in this many seconds
## (the pace of the six-frame walk at 4 frames a second).
const STEP_CYCLE := 1.5


## A player character standing: its `-idle` strip (0-3 the breath, 4-7 the same with the eyes
## shut), each on its own beat; the walk strip's first frame when it has none.
func _idle_player(ch: Dictionary, feet: Vector2, flip: bool, k: int) -> void:
	if pack == null:
		return
	var rel := str(ch.get("sprite", pack.meta.get("player", {}).get("sprite", "")))
	var irel := rel.get_basename() + "-idle.png"
	var frames := 8
	var idle := true      # (the walk strip has eight frames too since 28 Dec 2026: say which this is)
	if not ResourceLoader.exists(pack.dir + irel):
		irel = rel
		idle = false
		frames = int(pack.meta.get("player", {}).get("frames", 1))
	if not ResourceLoader.exists(pack.dir + irel):
		return
	var tex := pack.texture(irel)
	var fw := tex.get_width() / frames
	var fh := tex.get_height()
	var frame := 0
	if idle:
		var t := _t + k * 0.83
		frame = int(t * 4.3) % 4 + (4 if fmod(t + k * 1.7, 3.3) < 0.12 else 0)
	var at := Vector2(feet.x - fw / 2.0, feet.y - fh).floor()
	_shadow(feet, fw * 0.64)
	draw_texture_rect_region(tex, Rect2(at, Vector2(fw * (-1 if flip else 1), fh)), Rect2(frame * fw, 0, fw, fh))


## The theme's name as a logo: the first line small and pale with a power symbol before it (the
## two centred together), the rest big in the player's orange with an ink outline and a dark
## extrusion. In the office's power cut (power_cut) it goes dark, with the symbol red, and it
## comes back with a short bright flash: the name's joke as the title's idle.
func _logo() -> void:
	var key := str(_title_cfg().get("logo", "THEME_NAME"))
	var raw := tr(key)
	var lines := raw.split("\n", false) if raw.contains("\n") else _wrap_words(_font, 32, raw, 300.0)
	var off := power_cut()
	var flash := _power_flash()
	if GameView.style_a and not lines.is_empty():
		# Style A (the gate's fourth round: the letters crossed the furniture): the name on a
		# dark plate, as wide as its longest line.
		var widest := 0.0
		for k in lines.size():
			widest = maxf(widest, _w(_font, 32 if (k > 0 or lines.size() == 1) else 20, lines[k]) + (16.0 if k == 0 and lines.size() > 1 else 0.0))
		# Phase 1c: the plate is a screen in the menus' bezel, and the tagline stands inside it
		# (it lay across the rift's light).
		widest = maxf(widest, _w(_small, 8, tr("UI_FRONT_TAGLINE")))
		AUi.bezel(self, Rect2(floorf((GameView.SIZE.x - widest) / 2.0) - 12.0, 17.0, widest + 24.0, 24.0 + (lines.size() - 1) * 27.0 + 14.0), _c("ink"), _c("slate"))
	var y := 34.0
	# (style A: the outline and the depth step by buffer pixels)
	var u := AUi.PX if GameView.style_a else 1.0
	for k in lines.size():
		var big := k > 0 or lines.size() == 1
		var size_ := 32 if big else 20
		var text: String = lines[k]
		var tw := _w(_font, size_, text)
		var icon := 16.0 if (k == 0 and not big) else 0.0
		var x := floorf((GameView.SIZE.x - tw - icon) / 2.0) + icon
		if off:
			_say(_font, size_, text, Vector2(x, y), _c("slate") if GameView.style_a else Color(_c("slate"), 0.9))
		else:
			var face: Color = (_c("player") if big else _c("paper"))
			if flash:
				face = _c("fluorescent")
			var depth := 2 if big else 1
			for dx in range(-1, depth + 2):
				for dy in range(-1, depth + 2):
					if absi(dx - depth / 2) + absi(dy - depth / 2) <= depth + 1:
						_say(_font, size_, text, Vector2(x + dx * u, y + dy * u), _c("ink"))
			for d in range(depth, 0, -1):
				_say(_font, size_, text, Vector2(x + d * u, y + d * u), ((AUi.PLAYER_DEEP if GameView.style_a else _c("player").darkened(0.55)) if big else _c("slate")))
			_say(_font, size_, text, Vector2(x, y), face)
		if icon > 0.0:
			# The power symbol before the small line: teal while on, red in the power cut.
			_power_icon(Vector2(x - icon, y - 11), _c("alert") if off else _c("possessed"))
		y += (27.0 if GameView.style_a else 24.0) if big else 24.0
	# The tagline under the window's sill, on the wall.
	if GameView.style_a:
		_centred(_small, 8, tr("UI_FRONT_TAGLINE"), y - 11.0, _c("possessed") if not off else _c("slate"))
		return
	_centred(_small, 8, tr("UI_FRONT_TAGLINE"), WINDOW.end.y + 18.0, _c("possessed") if not off else _c("slate"))


## A 11x11 power symbol (a ring open at the top with a bar through the gap), ink-outlined.
func _power_icon(at: Vector2, col: Color) -> void:
	var ring := [Vector2i(3, 2), Vector2i(2, 3), Vector2i(1, 4), Vector2i(1, 5), Vector2i(1, 6), Vector2i(2, 7), Vector2i(3, 8),
		Vector2i(4, 9), Vector2i(5, 9), Vector2i(6, 9), Vector2i(7, 8), Vector2i(8, 7), Vector2i(9, 6), Vector2i(9, 5),
		Vector2i(9, 4), Vector2i(8, 3), Vector2i(7, 2), Vector2i(5, 0), Vector2i(5, 1), Vector2i(5, 2), Vector2i(5, 3), Vector2i(5, 4)]
	if GameView.style_a:
		# (pixel for pixel on the buffer, three pixels lower: the icon is 11 pixels there)
		var o := AUi.to_px(at) + Vector2(2, 3)
		for p in ring:
			draw_rect(AUi.px_rect(o.x + p.x - 1, o.y + p.y - 1, 3, 3), _c("ink"))
		for p in ring:
			draw_rect(AUi.px_rect(o.x + p.x, o.y + p.y, 1, 1), col)
		return
	for p in ring:
		AUi.fill(self, Rect2(at + Vector2(p) - Vector2(1, 1), Vector2(3, 3)), _c("ink"))
	for p in ring:
		AUi.fill(self, Rect2(at + Vector2(p), Vector2(1, 1)), col)


func _title_menu() -> void:
	var items := title_items()
	title_pick = clampi(title_pick, 0, items.size() - 1)
	var plate := Rect2(TITLE_MENU_X, TITLE_MENU_Y, TITLE_MENU_W, items.size() * TITLE_STEP + 8)
	if GameView.style_a:
		# Phase 1c: the line about the picked entry is the screen's last row, under a rule (it
		# touched the frame from outside); the screen is wide enough for it and stands higher.
		plate = Rect2(TITLE_MENU_X - 30.0, TITLE_MENU_Y - 12.0 + (5 - items.size()) * TITLE_STEP / 2.0, TITLE_MENU_W + 60.0, items.size() * TITLE_STEP + 8)
		AUi.bezel(self, Rect2(plate.position, plate.size + Vector2(0, 14.0)), _c("night"), _c("slate"))
	else:
		draw_rect(plate.grow(1), Color(_c("ink"), 0.92))
		draw_rect(plate, Color(_c("night"), 0.94))
		draw_rect(plate, _c("slate"), false, 1.0)
	var labels := []
	for id in items:
		labels.append(tr(TITLE_KEYS[id]))
	_menu_list(labels, title_pick, plate.position.x + 4, plate.position.y + 17, TITLE_STEP, plate.size.x - 8, "title", [], 16, 0, items)
	# One line under the plate about the picked line (Continue: which file).
	var id: String = items[title_pick]
	var line := tr(TITLE_KEYS[id] + "_SUB")
	if id == "continue":
		var cs := continue_slot()
		var s := _summary(cs)
		var ch: Dictionary = characters[clampi(int(s.get("character", 0)), 0, characters.size() - 1)] if not characters.is_empty() else {}
		line = line % [cs + 1, tr(str(ch.get("name", ""))).to_upper()]
	if GameView.style_a:
		AUi.fill(self, Rect2(plate.position.x + 6.0, plate.end.y + 1.5, plate.size.x - 12.0, 1), _c("slate"))
		_centred(_small, 8, line, plate.end.y + 10.5, _c("desk"))
		return
	_centred(_small, 8, line, plate.end.y + 10, _c("desk"))


## v0.17 the credits: who and what made the game (the string tables' UI_CREDITS_ROLE_n and
## UI_CREDITS_TEXT_n) on a plate, the four player characters walking across the carpet below;
## page 2 the engine's licence text (Engine.get_license_text, as the MIT licence asks).
func _credits() -> void:
	if credits_page == 1:
		_licences()
		return
	if GameView.style_a:
		_screen_a("UI_CREDITS_TITLE", "", CREDITS_SCREEN_A)
	else:
		_header("UI_CREDITS_TITLE")
		draw_rect(Rect2(36, 40, 408, 152), Color(_c("ink"), 0.82))
	var y := 48.0 if GameView.style_a else 54.0
	var k := 0
	while true:
		var rk := "UI_CREDITS_ROLE_%d" % k
		var role := tr(rk)
		if role == rk:
			break
		_centred(_small, 8, role, y, _c("desk"))
		var text := tr("UI_CREDITS_TEXT_%d" % k)
		# A long line (the licences) in the small face, so the page stays one screen.
		var long := text.length() > 40
		y += AUi.row(13 if not long else 11)
		for line in _wrap_words(_small if long else _font, 8 if long else 16, text, 390.0):
			_centred(_small if long else _font, 8 if long else 16, line, y, _c("paper"))
			y += AUi.row(12 if not long else 10)
		y += AUi.row(7)
		k += 1
	_centred(_font, 16, tr("UI_CREDITS_THANKS"), 184 if GameView.style_a else 198, _c("player"))
	# The four walking left to right, one after another, their feet on the carpet.
	var n := characters.size()
	for j in n:
		var ch: Dictionary = characters[j]
		var x := fmod(_t * 26.0 + j * 64.0, 480.0 + 64.0 * n) - 40.0
		_walker(ch, Vector2(x, 254), x + 40.0)
	if GameView.style_a:
		_hint("UI_CREDITS_KEYS")
		return
	_centred(_small, 8, tr("UI_CREDITS_KEYS_TOUCH" if touch_on else "UI_CREDITS_KEYS"), 267.0, _c("wall"))


## Style A: the credits' screen is lower, so the four walk over the office's floor under it.
const CREDITS_SCREEN_A := Rect2(36, 12, 408, 192)


func _licences() -> void:
	if GameView.style_a:
		_screen_a("UI_CREDITS_LICENCES")
	else:
		_header("UI_CREDITS_LICENCES")
	if GameView.style_a:
		pass
	else:
		draw_rect(Rect2(16, 34, 448, 222), Color(_c("ink"), 0.85))
	var parts := []
	for info in Engine.get_copyright_info():
		var nm := str(info.get("name", ""))
		if not nm.is_empty() and nm != "Godot Engine":
			parts.append(nm)
	var text := Engine.get_license_text() + "\n\n" + tr("UI_CREDITS_THIRD_PARTY") % ", ".join(parts)
	# All of it as lines ("" for a paragraph gap), then the rows from licence_scroll.
	var lines := []
	for para in text.split("\n"):
		if para.strip_edges().is_empty():
			if not lines.is_empty() and lines[-1] != "":
				lines.append("")
			continue
		lines.append_array(_wrap_words(_small, 8, para, 432.0))
	_licence_lines = lines.size()
	licence_scroll = clampi(licence_scroll, 0, maxi(lines.size() - LICENCE_ROWS, 0))
	var y := 46.0
	if GameView.style_a:
		y = 44.0
	for k in range(licence_scroll, mini(licence_scroll + LICENCE_ROWS, lines.size())):
		_say(_small, 8, str(lines[k]), Vector2(24, y), _c("paper"))
		y += 9
	# More below (or above): a small arrow at the right edge.
	if GameView.style_a:
		var legend := {"o": _c("player")}
		if licence_scroll + LICENCE_ROWS < lines.size():
			AUi.stamp(self, Vector2(448, 232), PackedStringArray(["ooooooooo", ".ooooooo.", "..ooooo..", "...ooo...", "....o...."]), legend)
		if licence_scroll > 0:
			AUi.stamp(self, Vector2(448, 40), PackedStringArray(["....o....", "...ooo...", "..ooooo..", ".ooooooo.", "ooooooooo"]), legend)
	elif licence_scroll + LICENCE_ROWS < lines.size():
		for i in 4:
			draw_rect(Rect2(452 - (3 - i), 242 + i, 1 + 2 * (3 - i), 1), _c("player"))
	if licence_scroll > 0 and not GameView.style_a:
		for i in 4:
			draw_rect(Rect2(452 - i, 40 + i, 1 + 2 * i, 1), _c("player"))
	_hint("UI_CREDITS_LICENCE_KEYS")


func _walker(ch: Dictionary, feet: Vector2, dist: float) -> void:
	if pack == null:
		return
	if GameView.style_a and AUi.figures(pack) != null:
		# Style A: the hero's own side walk, a frame every six pixels of the way.
		_shadow(feet, 22.0)
		if AUi.hero(self, pack, ch, feet, "s", "walk", int(dist / 4.5)):
			return
	var rel := str(ch.get("sprite", pack.meta.get("player", {}).get("sprite", "")))
	if not ResourceLoader.exists(pack.dir + rel):
		return
	var tex := pack.texture(rel)
	var frames := int(pack.meta.get("player", {}).get("frames", 1))
	var fw := tex.get_width() / frames
	var fh := tex.get_height()
	var frame := posmod(int(dist / maxf(float(ch.get("stride", 4)), 1.0)), frames)
	var at := Vector2(feet.x - fw / 2.0, feet.y - fh).floor()
	if GameView.style_a:
		at = GameView.snap(at)
	_shadow(feet, fw * 0.6)
	draw_texture_rect_region(tex, Rect2(at, Vector2(fw, fh)), Rect2(frame * fw, 0, fw, fh))


## v0.15 a character's portrait (theme.json character `portrait`), or null.
func _portrait(ch: Dictionary) -> Texture2D:
	var rel := str(ch.get("portrait", ""))
	if pack == null or rel.is_empty() or not ResourceLoader.exists(pack.dir + rel):
		return null
	return pack.texture(rel)


func _sprite(ch: Dictionary, feet: Vector2, scale_: int) -> void:
	if pack == null:
		return
	if GameView.style_a and AUi.figures(pack) != null:
		# Style A: the hero as the room draws it, front idle (breathing when drawn large).
		_shadow(feet, 22.0 * scale_)
		if AUi.hero(self, pack, ch, feet, "d", "idle", int(_t / 0.6) if scale_ > 1 else 0, scale_):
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
	# A slow step on the spot: STEP_CYCLE seconds for the whole walk, however many frames it has.
	var frame := int(_t * frames / STEP_CYCLE) % frames if scale_ > 1 else 0
	var size_ := Vector2(fw, fh) * scale_
	var at := (feet - Vector2(size_.x / 2.0, size_.y)).floor()
	if GameView.style_a:
		at = GameView.snap(at)
	AUi.fill(self, Rect2(feet.x - size_.x * 0.3, feet.y - 2, size_.x * 0.6, 3), Color(_c("ink"), 0.55))
	draw_texture_rect_region(tex, Rect2(at, size_), Rect2(frame * fw, 0, fw, fh))


func _header(key: String, sub := "") -> void:
	if GameView.style_a:
		_screen_a(key, sub)
		return
	_centred(_font, 20, tr(key), 24.0, _c("player"))
	if not sub.is_empty():
		_centred(_small, 8, sub, 36.0, _c("wall"))


func _hint(key: String) -> void:
	var text := tr(key + "_TOUCH" if touch_on else key)
	if GameView.style_a:
		# (inside the screen, under a rule; a long hint in Dutch wraps to a second line)
		var lines := _wrap_hint(text, _scr.size.x - 16.0)
		AUi.fill(self, Rect2(_scr.position.x + 8.0, _scr.end.y - 5.0 - lines.size() * 9.0, _scr.size.x - 16.0, 1), _c("slate"))
		for k in lines.size():
			_centred(_small, 8, lines[k], _scr.end.y - 5.0 - (lines.size() - 1 - k) * 9.0, AUi.HINT)
		return
	_centred(_small, 8, text, 262.0, _c("wall"))


func _slots() -> void:
	_header("UI_FRONT_FILES_TITLE")
	for k in SaveSlots.COUNT:
		var s := _summary(k)
		var card := Rect2(20 + k * 150, 52, 140, 152)
		if GameView.style_a:
			# (inside the screen: 136 wide, 142 from one to the next)
			card = Rect2(30 + k * 142, 56, 136, 138)
		var on := k == slot_pick
		var empty: bool = s.get("empty", true)
		var paper: Color = _c("desk") if not empty else _c("slate")
		# The folder tab, then the folder.
		if GameView.style_a:
			# Style A: the folder flat in a one-pixel ink line, its sheet a lighter step; the
			# picked one in a two-pixel orange frame, one pixel clear of the folder.
			card = AUi.snap(card)
			var tab := AUi.snap(Rect2(card.position + Vector2(0, -9), Vector2(64, 10)))
			if on:
				draw_rect(Rect2(tab.position, Vector2(tab.size.x, 9)).grow(4.0 * AUi.PX), _c("player"))
				draw_rect(card.grow(4.0 * AUi.PX), _c("player"))
				draw_rect(Rect2(tab.position, Vector2(tab.size.x, 9)).grow(2.0 * AUi.PX), _c("ink"))
				draw_rect(card.grow(2.0 * AUi.PX), _c("ink"))
			else:
				draw_rect(tab.grow(AUi.PX), _c("ink"))
				draw_rect(card.grow(AUi.PX), _c("ink"))
			draw_rect(tab, paper)
			draw_rect(card, paper)
			# (the folder's lit top and left edge and its shaded bottom and right, as the bezel's)
			if not empty:
				draw_rect(Rect2(tab.position, Vector2(tab.size.x, AUi.PX)), AUi.BEZEL_LIGHT)
				draw_rect(Rect2(card.position.x + tab.size.x, card.position.y, card.size.x - tab.size.x, AUi.PX), AUi.BEZEL_LIGHT)
				draw_rect(Rect2(tab.position, Vector2(AUi.PX, card.end.y - tab.position.y)), AUi.BEZEL_LIGHT)
				draw_rect(Rect2(card.position.x, card.end.y - AUi.PX, card.size.x, AUi.PX), AUi.BEZEL_SHADE)
				draw_rect(Rect2(card.end.x - AUi.PX, card.position.y, AUi.PX, card.size.y), AUi.BEZEL_SHADE)
			AUi.fill(self, Rect2(card.position + Vector2(4, 4), card.size - Vector2(8, 8)), AUi.FILE_SHEET if not empty else _c("ink"))
		else:
			draw_rect(Rect2(card.position + Vector2(0, -9), Vector2(64, 10)), paper)
			draw_rect(card, paper)
			draw_rect(Rect2(card.position + Vector2(4, 4), card.size - Vector2(8, 8)), paper.lightened(0.08) if not empty else paper.darkened(0.15))
			if on:
				draw_rect(card.grow(2.0), _c("player"), false, 2.0)
		var ink: Color = _c("ink") if not empty else (_c("paper") if GameView.style_a else _c("wall"))
		_say(_small, 8, tr("UI_FRONT_FILE") % (k + 1), card.position + Vector2(4, -2), ink)
		var x := card.position.x + 10
		var y := card.position.y + 22
		if empty:
			_say(_font, 20, tr("UI_FRONT_EMPTY"), Vector2(x, y + 4), _c("paper") if on else _dim())
			for line in _wrap_words(_small, 8, tr("UI_FRONT_EMPTY_LINE"), card.size.x - 20):
				y += AUi.row(10)
				_say(_small, 8, line, Vector2(x, y + 14), _dim())
		else:
			var ch: Dictionary = characters[clampi(int(s.get("character", 0)), 0, characters.size() - 1)] if not characters.is_empty() else {}
			_sprite(ch, Vector2(card.end.x - 26, card.position.y + 58), 1)
			_say(_font, 16, tr(str(ch.get("name", ""))), Vector2(x, y), _c("ink"))
			var rows := [tr("UI_FRONT_RUNS") % int(s.get("runs", 0)), tr("UI_FRONT_BEST") % int(s.get("best_floor", 0)),
				tr("UI_FRONT_ACH") % [int(s.get("earned", 0)), int(s.get("total", 0))],
				tr("UI_FRONT_CHALLENGES_DONE") % [s.get("challenges", []).size(), challenges.size()]]
			y += AUi.row(48 if GameView.style_a else 52)
			for r in rows:
				_say(_small, 8, r, Vector2(x, y), _c("ink"))
				y += AUi.row(11)
			var last := str(s.get("last_played", ""))
			if not last.is_empty():
				_say(_small, 8, tr("UI_FRONT_LAST") % last, Vector2(x, card.end.y - 8), _c("coffee") if GameView.style_a else Color(_c("ink"), 0.7))
			# The shredder button under a filled file.
			var b := Rect2(card.position.x, card.end.y + 6, card.size.x, 13)
			AUi.fill(self, b, _c("ink") if GameView.style_a else _c("night"))
			AUi.frame(self, b, _c("alert") if on else _c("slate"))
			_say(_small, 8, tr("UI_FRONT_SHRED"), Vector2(b.position.x + b.size.x / 2.0 - _w(_small, 8, tr("UI_FRONT_SHRED")) / 2.0, b.end.y - (4.5 if GameView.style_a else 3.0)), _c("alert") if on else _dim())
			_hits.append([b, "shred", k])
		_hits.append([card, "slot", k])
	if state != S.CONFIRM:
		_hint("UI_FRONT_FILES_KEYS")


func _confirm() -> void:
	_hits.clear()
	AUi.veil(self, Rect2(Vector2.ZERO, GameView.SIZE), Color(_c("ink"), 0.7))
	var box := Rect2(70, 78, 340, 116)
	_panel(box, _c("alert"))
	var s := _summary(slot_pick)
	_centred(_font, 20, tr("UI_FRONT_SHRED_Q") % (slot_pick + 1), box.position.y + 22, _c("paper"))
	var y := box.position.y + 38
	for line in _wrap_words(_small, 8, tr("UI_FRONT_SHRED_BODY") % [int(s.get("runs", 0)), int(s.get("earned", 0))], box.size.x - 24):
		_centred(_small, 8, line, y, _c("desk") if GameView.style_a else _c("wall"))
		y += AUi.row(10)
	var labels := [tr("UI_FRONT_SHRED_NO"), tr("UI_FRONT_SHRED_YES")]
	for k in 2:
		var on := (k == 1) == confirm_yes
		var r := Rect2(box.position.x + 20 + k * 160, box.end.y - 34, 140, 22)
		AUi.fill(self, r, (_c("alert") if k == 1 else _c("slate")) if on else _c("ink"))
		AUi.frame(self, r, _c("paper") if on else _c("slate"))
		var t: String = labels[k]
		_say(_font, 16, t, Vector2(r.position.x + (r.size.x - _w(_font, 16, t)) / 2.0, r.end.y - 6), _c("paper") if on else _dim())
		_hits.append([r, "confirm", k])
	if GameView.style_a:
		# (the question's own keys on an ink plate under its box: the screen behind is dimmed)
		var keys := _wrap_hint(tr("UI_FRONT_CONFIRM_KEYS_TOUCH" if touch_on else "UI_FRONT_CONFIRM_KEYS"), GameView.SIZE.x - 40)
		for j in keys.size():
			var kw := _w(_small, 8, keys[j])
			var kp := AUi.to_px(Vector2(floorf((GameView.SIZE.x - kw) / 2.0), box.end.y + 20.0 + j * AUi.row(10.0)))
			draw_rect(AUi.px_rect(kp.x - 5, kp.y - 9, ceilf(kw * GameView.A_K) + 10, 13), _c("ink"))
			_centred(_small, 8, keys[j], box.end.y + 20.0 + j * AUi.row(10.0), AUi.HINT)
		return
	_hint("UI_FRONT_CONFIRM_KEYS")


func _main_menu() -> void:
	var s := _summary(slot)
	var ch: Dictionary = characters[clampi(char_pick, 0, characters.size() - 1)] if not characters.is_empty() else {}
	_header("UI_FRONT_MENU_TITLE", tr("UI_FRONT_FILE") % (slot + 1) + "  ·  " + tr(str(ch.get("name", ""))))
	for k in MENU_ITEMS.size():
		var on := k == menu_pick
		var y := (69.0 if GameView.style_a else 72.0) + k * (30.0 if GameView.style_a else 26.0)
		var r := Rect2(40, y - 17, 220, 24)
		if GameView.style_a:
			r = Rect2(30, y - 17.25, 236, 24)
		if on and GameView.style_a:
			var bar := AUi.snap(r)
			draw_rect(bar, AUi.PICK)
			draw_rect(Rect2(bar.position, Vector2(3.0 * AUi.PX, bar.size.y)), _c("player"))
		elif on:
			draw_rect(r, Color(_c("player"), 0.18))
			draw_rect(Rect2(r.position, Vector2(3, r.size.y)), _c("player"))
		_say(_font, 20, tr(MENU_KEYS[MENU_ITEMS[k]]), Vector2(52, y), _c("player") if on else _c("paper"))
		_hits.append([r, "menu", k])
	# The file's memo on the right: who, how far, and the character on the carpet.
	var memo := Rect2(290, 48, 160, 70)
	if GameView.style_a:
		# (phase 1c: the memo is a sheet of the office's paper, as the files and the briefing)
		memo = AUi.sheet(self, Rect2(290, 46, 160, 70), 12.0)
	else:
		AUi.fill(self, memo, _c("paper"))
		AUi.fill(self, Rect2(memo.position, Vector2(memo.size.x, 12)), _c("desk"))
	_say(_small, 8, tr("UI_FRONT_MEMO"), memo.position + Vector2(5, 9), _c("ink"))
	var rows := [tr("UI_FRONT_RUNS") % int(s.get("runs", 0)), tr("UI_FRONT_BEST") % int(s.get("best_floor", 0)),
		tr("UI_FRONT_ACH") % [int(s.get("earned", 0)), int(s.get("total", 0))],
		tr("UI_FRONT_CHALLENGES_DONE") % [s.get("challenges", []).size(), challenges.size()]]
	var y := memo.position.y + 24
	for r in rows:
		_say(_small, 8, r, Vector2(memo.position.x + 6, y), _c("ink"))
		y += AUi.row(11)
	if GameView.style_a:
		# (the hero stands on a strip of the office's floor inside the screen)
		var fl := AUi.snap(Rect2(290, 122, 160, 110))
		draw_rect(fl.grow(AUi.PX), _c("ink"))
		draw_rect(fl, AUi.WALL_DARK)
		var skirt := AUi.snap(Rect2(fl.position.x, fl.position.y + 62.0, fl.size.x, 48.0))
		draw_rect(Rect2(fl.position.x, skirt.position.y, fl.size.x, fl.end.y - skirt.position.y), AUi.FLOOR_TILE)
		draw_rect(Rect2(fl.position.x, skirt.position.y - 3.0 * AUi.PX, fl.size.x, 3.0 * AUi.PX), _c("slate"))
		for j in 7:
			if (20.0 + j * 32.0) * AUi.PX < fl.size.x:
				draw_rect(Rect2(fl.position.x + (20.0 + j * 32.0) * AUi.PX, skirt.position.y, AUi.PX, fl.end.y - skirt.position.y), AUi.FLOOR_JOINT)
		draw_rect(Rect2(fl.position.x, skirt.position.y + 28.0 * AUi.PX, fl.size.x, AUi.PX), AUi.FLOOR_JOINT)
		_sprite(ch, Vector2(370, 222), 2)
		_hint("UI_FRONT_MENU_KEYS")
		return
	_sprite(ch, Vector2(370, 236), 2)
	_hint("UI_FRONT_MENU_KEYS")


func _chars() -> void:
	var sub := ""
	if not challenge.is_empty():
		var c := _challenge(challenge)
		sub = tr("UI_FRONT_CHALLENGE_ON") % tr(str(c.get("name", "")))
	elif not seed_code.is_empty():
		sub = tr("UI_SEED") % seed_code
	_header("UI_FRONT_CHARS_TITLE", sub)
	var n := maxi(characters.size(), 1)
	var col := 440.0 / n
	if GameView.style_a:
		# (a column is whole buffer pixels wide, so every card is the same)
		col = floorf(col * GameView.A_K) * AUi.PX
	for k in characters.size():
		var ch: Dictionary = characters[k]
		var on := k == char_pick
		var r := Rect2(20 + k * col, 44, col - (9.0 if GameView.style_a else 8.0), 170)
		if GameView.style_a:
			# Phase 1c: a card in the bezel's bevel, the picked one's screen in an orange line
			# two pixels wide.
			r = AUi.card(self, Rect2(30.0 + k * (col - 2.25), 42, col - 12.0, 157.5), _c("ink"), _c("player") if on else _c("slate"))
			if on:
				draw_rect(r.grow(-AUi.PX), _c("player"))
				draw_rect(r.grow(-2.0 * AUi.PX), _c("ink"))
		else:
			AUi.fill(self, r, Color(_c("night"), 0.9))
			AUi.frame(self, r, _c("player") if on else _c("slate"), 2.0 if on else 1.0)
		# v0.15 the portrait (the design sheet's bust) with the walking sprite beside it.
		var por := _portrait(ch)
		if GameView.style_a and AUi.figures(pack) != null:
			# Style A: a bust cut from the hero's own figure, at twice its pixels, and the
			# figure beside it.
			var bs := AUi.bust(self, pack, ch, Vector2(r.position.x + 6.0, r.position.y + 8.0), 2, _c("slate") if on else _c("ink"), _c("player") if on else _c("slate"))
			_sprite(ch, Vector2(r.position.x + 6.0 + bs.x + (r.size.x - bs.x - 12.0) / 2.0 + 2.0, r.position.y + 62.0), 1)
		elif por != null:
			var pw := por.get_width()
			var px := r.position.x + 6.0
			AUi.tex(self, por, Vector2(px, r.position.y + 6.0), Color.WHITE if on else Color(0.72, 0.72, 0.78))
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
			_say(_small, 8, _stat_abbr(id), Vector2(r.position.x + 8, y), _dim())
			var pips := stat_pips(ch.get("stats", {}), id)
			if GameView.style_a:
				# (pips of 6 x 6 pixels, 9 from one to the next)
				# (round 2: the squares' middle on the label's: they stood a pixel above it)
				var o := AUi.to_px(Vector2(r.position.x + 40, y)) - Vector2(0, 6)
				for p in 6:
					draw_rect(AUi.px_rect(o.x + p * 9, o.y, 6, 6), _c("uptime-on") if p < pips else _c("uptime-off"))
				y += 8.25
				continue
			for p in 6:
				draw_rect(Rect2(r.position.x + 40 + p * 7, y - 6, 5, 5), _c("uptime-on") if p < pips else _c("uptime-off"))
			y += AUi.row(8)
		_hits.append([r, "char", k])
	if not characters.is_empty():
		var ch: Dictionary = characters[clampi(char_pick, 0, characters.size() - 1)]
		var start := _start_text(ch)
		var y := 226.0
		if GameView.style_a:
			# Phase 1c (the gate's fifth round: the description lay over the floor's lines): in
			# a panel of its own inside the screen, three lines at most.
			var dp := AUi.panel(self, Rect2(25.5, 207, 429, 30.75), _c("ink"), _c("slate"), _c("ink"))
			y = dp.position.y + 9.0
			var dl := _wrap_words(_small, 8, tr(str(ch.get("desc", ""))) + "  " + start, dp.size.x - 12.0)
			for j in mini(dl.size(), 3):
				_say(_small, 8, dl[j], Vector2(dp.position.x + 6.0, y), _c("paper"))
				y += 9.0
			_hint("UI_FRONT_CHARS_KEYS")
			return
		for line in _wrap_words(_small, 8, tr(str(ch.get("desc", ""))) + "  " + start, 440.0):
			_say(_small, 8, line, Vector2(20, y), _c("desk"))
			y += AUi.row(10)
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


## v0.17 the seed screen: the eight boxes, the keyboard of the seed alphabet, the day's seed and
## Start. Hit kinds: "seedkey" (0..31, the last erases), "seeddaily", "seedgo".
func _seed_screen() -> void:
	_header("UI_FRONT_SEED_TITLE", tr("UI_FRONT_SEED_SUB"))
	var n := RngStreams.CODE_LENGTH
	var bx := floorf((GameView.SIZE.x - (n * 24.0 - 4.0)) / 2.0)
	for k in n:
		var r := Rect2(bx + k * 24.0, 41.25 if GameView.style_a else 46.0, 20, 24)
		var here := k == seed_entry.length()
		AUi.fill(self, r, _c("ink") if GameView.style_a else _c("night"))
		AUi.frame(self, r, _c("player") if here else _c("slate"))
		if k < seed_entry.length():
			if GameView.style_a:
				# (round 2: one face; a digit has its own colour, AUi.code)
				AUi.code(self, _font, Vector2(floorf(r.get_center().x - AUi.code_w(_font, seed_entry[k], 20) / 2.0), r.end.y - 8.25), seed_entry[k], 20, _c("paper"))
				continue
			GameView.code_face = true
			_centred(_font, 20, seed_entry[k], r.end.y - 6.0, _c("paper"), r.get_center().x)
			GameView.code_face = false
		elif here and fmod(_t, 1.0) < 0.5:
			AUi.fill(self, Rect2(r.position.x + 5, r.end.y - 5, 10, 2), _c("player"))
	# The keyboard: 8 by 4, the last cell erases.
	# (style A: a key is 32 x 28 buffer pixels, 36 and 34 from one to the next, so all are alike)
	var a := GameView.style_a
	var pitch := Vector2(27.0, 25.5) if a else Vector2(28.0, 26.0)
	var key := Vector2(24, 21) if a else Vector2(24, 22)
	var kx := floorf((GameView.SIZE.x - (SEED_COLS * pitch.x - (pitch.x - key.x))) / 2.0)
	var ky := 82.0
	if a:
		ky = 73.5
	if a:
		kx = GameView.snap(Vector2(kx, ky)).x
		ky = GameView.snap(Vector2(kx, ky)).y
	for k in SEED_COLS * SEED_ROWS:
		var cell := Vector2i(k % SEED_COLS, k / SEED_COLS)
		var r := Rect2(kx + cell.x * pitch.x, ky + cell.y * pitch.y, key.x, key.y)
		var on := cell == seed_cur
		var erase := k >= RngStreams.ALPHABET.length()
		AUi.fill(self, r, (AUi.PICK if a else Color(_c("player"), 0.25)) if on else (_c("ink") if a else Color(_c("night"), 0.9)))
		AUi.frame(self, r, _c("player") if on else _c("slate"), 2.0 if on else 1.0)
		if erase and a:
			AUi.stamp(self, r.position + Vector2(8, 9) * AUi.PX, PackedStringArray([
				".....r..........",
				"....rr..........",
				"...rrr..........",
				"..rrrrrrrrrrrrrr",
				".rrrrrrrrrrrrrrr",
				"rrrrrrrrrrrrrrrr",
				".rrrrrrrrrrrrrrr",
				"..rrrrrrrrrrrrrr",
				"...rrr..........",
				"....rr..........",
				".....r..........",
			]), {"r": _c("alert")})
		elif erase:
			# An erase sign (drawn, no text): an arrow to the left.
			var mid := r.get_center()
			for i in 5:
				AUi.fill(self, Rect2(mid.x - 7 + i, mid.y - i, 1, 2 * i + 1), _c("alert"))
			AUi.fill(self, Rect2(mid.x - 3, mid.y - 1, 10, 3), _c("alert"))
		else:
			# The big face at 20: there M and N, Z and 2, S and 5 stay apart (at 16 its M reads as
			# an N; in the small face Z and 2 are near twins).
			if a:
				var ch: String = RngStreams.ALPHABET[k]
				AUi.code(self, _font, Vector2(floorf(mid_x(r) - AUi.code_w(_font, ch, 20) / 2.0), r.end.y - 6.75), ch, 20, _c("player") if on else _c("paper"), _c("player") if on else AUi.DIGIT)
			else:
				GameView.code_face = true
				_centred(_font, 20, RngStreams.ALPHABET[k], r.end.y - 5.0, _c("player") if on else _c("paper"), mid_x(r))
				GameView.code_face = false
		# The hit rect closes the gaps, so a tap between two keys is never lost.
		_hits.append([r.grow_individual(2, 2, 2, 2), "seedkey", k])
	var by := ky + SEED_ROWS * pitch.y + (3.0 if a else 4.0)
	var gap := 6.0 if a else 8.0
	var widths := [150.0, SEED_COLS * pitch.x - (pitch.x - key.x) - gap - 150.0]
	for k in 2:
		var r := Rect2(kx + k * (widths[0] + gap), by, widths[k], key.y)
		var on := seed_cur.y == SEED_ROWS and (seed_cur.x >= SEED_COLS / 2) == (k == 1)
		var ready := k == 0 or RngStreams.is_valid(seed_entry)
		AUi.fill(self, r, (AUi.PICK if a else Color(_c("player"), 0.25)) if on else (_c("ink") if a else Color(_c("night"), 0.9)))
		AUi.frame(self, r, _c("player") if on else _c("slate"), 2.0 if on else 1.0)
		# (Start before the boxes are full: dimmer than ready, still plainly a button.)
		var col: Color = _c("player") if on else (_c("paper") if ready else _c("desk"))
		if k == 1:
			_centred(_font, 16, tr("UI_FRONT_SEED_GO"), r.end.y - 6.0, col, mid_x(r))
		else:
			# The label small, the day's code in the big face (as the boxes: no look-alikes).
			var label := tr("UI_FRONT_SEED_DAILY")
			var lw := _w(_small, 8, label)
			if a:
				var dx := r.position.x + floorf((r.size.x - lw - 6.0 - AUi.code_w(_font, daily_code, 20)) / 2.0)
				AUi.code(self, _font, Vector2(dx + lw + 6.0, r.end.y - 6.75), daily_code, 20, col, col if on else AUi.DIGIT)
				_say(_small, 8, label, Vector2(dx, r.end.y - 6.75), col)
			else:
				GameView.code_face = true
				var x := r.position.x + floorf((r.size.x - lw - 6.0 - _w(_font, 20, daily_code)) / 2.0)
				_say(_font, 20, daily_code, Vector2(x + lw + 6.0, r.end.y - 5.0), col)
				GameView.code_face = false
				_say(_small, 8, label, Vector2(x, r.end.y - 8.0), col)
		_hits.append([r.grow_individual(2, 2, 2, 2), "seeddaily" if k == 0 else "seedgo", 0])
	# The help lines; a notice ("A seed has 8 characters.") takes their place while it shows.
	var y := by + (31.5 if a else 34.0)
	if _notice_t <= 0.0 or _notice.is_empty():
		for line in _wrap_words(_small, 8, tr("UI_FRONT_SEED_HELP"), 440.0):
			_centred(_small, 8, line, y, _c("desk"))
			y += AUi.row(10)
	_hint("UI_FRONT_SEED_KEYS")


static func mid_x(r: Rect2) -> float:
	return r.position.x + r.size.x / 2.0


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
		var y := 63.0 + k * (36.0 if GameView.style_a else 24.0)
		# (style A: the caps face is wider, so the list takes more of the width and the briefing less)
		var r := Rect2(20, y - 16, 238 if GameView.style_a else 200, 22)
		if GameView.style_a:
			r = Rect2(26, y - 18.0, 250, 25.5)
		if on and GameView.style_a:
			var bar := AUi.snap(r)
			draw_rect(bar, AUi.PICK)
			draw_rect(Rect2(bar.position, Vector2(3.0 * AUi.PX, bar.size.y)), _c("player"))
		elif on:
			draw_rect(r, Color(_c("player"), 0.18))
			draw_rect(Rect2(r.position, Vector2(3, r.size.y)), _c("player"))
		# A box, ticked when the file has done it.
		var box := Rect2(28, y - 10, 8, 8)
		if GameView.style_a:
			box = Rect2(34, y - 10, 8, 8)
		if GameView.style_a:
			# (an 11 x 11 pixel box, its tick drawn pixel for pixel and bigger than the box)
			var legend := {"p": _c("paper"), "k": _c("ink"), "g": _c("uptime-on")}
			var rows := ["ppppppppppp", "pkkkkkkkkkp", "pkkkkkkkkkp", "pkkkkkkkkkp", "pkkkkkkkkkp", "pkkkkkkkkkp", "pkkkkkkkkkp", "pkkkkkkkkkp", "pkkkkkkkkkp", "pkkkkkkkkkp", "ppppppppppp"]
			AUi.stamp(self, box.position, PackedStringArray(rows), legend)
			if done.has(str(c.get("id", ""))):
				AUi.stamp(self, box.position + Vector2(1, -4) * AUi.PX, PackedStringArray([
					"..........gg",
					".........ggg",
					"........ggg.",
					".......ggg..",
					"......ggg...",
					"gg...ggg....",
					"ggg.ggg.....",
					".ggggg......",
					"..ggg.......",
					"...g........",
				]), legend)
		else:
			draw_rect(box, _c("paper"))
			draw_rect(box.grow(-1), _c("ink"))
		if done.has(str(c.get("id", ""))) and not GameView.style_a:
			# A tick, bigger than the box.
			for i in 3:
				AUi.fill(self, Rect2(28 + i, y - 7 + i, 2, 2), _c("uptime-on"))
			for i in 6:
				AUi.fill(self, Rect2(31 + i, y - 5 - i, 2, 2), _c("uptime-on"))
		if GameView.style_a:
			# (a name wider than the list is set in the small face: it never runs into the briefing)
			var nm := tr(str(c.get("name", "")))
			var wide := _w(_font, 16, nm) > r.end.x - 48.0 - 4.0
			_say(_small if wide else _font, 8 if wide else 16, nm, Vector2(48, y - (3.0 if wide else 1.5)), _c("player") if on else _c("paper"))
			_hits.append([r, "chal", k])
			continue
		_say(_font, 16, tr(str(c.get("name", ""))), Vector2(42, y - 2), _c("player") if on else _c("paper"))
		_hits.append([r, "chal", k])
	if challenges.is_empty():
		return
	var c: Dictionary = challenges[clampi(chal_pick, 0, challenges.size() - 1)]
	var panel := Rect2(264, 46, 196, 196) if GameView.style_a else Rect2(232, 46, 228, 196)
	if GameView.style_a:
		# (as tall as its text: a title, the lines, the rules and the goal; never a blank sheet)
		var ph := 30.0 + _wrap_words(_font, 16, tr(str(c.get("name", ""))), 156.0).size() * 13.0 + 3.0 + _wrap_words(_small, 8, tr(str(c.get("desc", ""))), 156.0).size() * 10.0 + 6.0
		for line in rule_lines(c):
			ph += _wrap_words(_small, 8, "- " + line, 156.0).size() * 10.0
		panel = AUi.sheet(self, Rect2(283.5, 42, 171, clampf(ph + 22.0, 150.0, 192.0)), 14.0)
	else:
		AUi.fill(self, panel, _c("paper"))
		AUi.fill(self, Rect2(panel.position, Vector2(panel.size.x, 14)), _c("desk"))
	_say(_small, 8, tr("UI_FRONT_BRIEF"), panel.position + Vector2(6, 10), _c("ink"))
	var x := panel.position.x + 8
	var y := panel.position.y + 30
	for line in _wrap_words(_font, 16, tr(str(c.get("name", ""))), panel.size.x - 16):
		_say(_font, 16, line, Vector2(x, y), _c("ink"))
		y += AUi.row(13)
	y += 3
	for line in _wrap_words(_small, 8, tr(str(c.get("desc", ""))), panel.size.x - 16):
		_say(_small, 8, line, Vector2(x, y), _c("ink"))
		y += AUi.row(10)
	y += 6
	for line in rule_lines(c):
		for part in _wrap_words(_small, 8, "- " + line, panel.size.x - 16):
			_say(_small, 8, part, Vector2(x, y), _c("slate"))
			y += AUi.row(10)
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
