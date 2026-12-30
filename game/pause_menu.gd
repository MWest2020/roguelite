class_name PauseMenu
extends PixelUi
## v0.17 the pause menu (Mark, 26 Dec 2026: "Wat opvalt is geen manier om terug te gaan naar main
## menu"): Esc, the pad's Start or a tap on the invoice slip (touch; a pause sign on it) opens it over the
## frozen room. Five lines: go on, the character sheet (the Tab pages), the settings, and under a
## divider the two that end the run: a new run and back to the main menu. Those ask first while a run is going ("this
## run is lost"); the file, the achievements and the unlocks are saved as they are earned, so
## nothing else is lost (game/main.gd `to_title`).
##
## Like TitleMenu a small state machine, press(action) with action one of up, down, left, right,
## ok, back, and click(p) for a click or tap; both return a command for the game ({} for none):
##   {"do": "resume"} / {"do": "restart"} / {"do": "sheet"} / {"do": "options"} / {"do": "title"}

const ITEMS: Array[String] = ["resume", "sheet", "options", "restart", "title"]
## The lines that end the run stand under a divider, away from Resume.
const ENDS_RUN: Array[String] = ["restart", "title"]
const STEP := 22.0
const DIVIDER := 10.0
const ITEM_KEYS := {"resume": "UI_PAUSE_RESUME", "restart": "UI_PAUSE_RESTART", "sheet": "UI_PAUSE_SHEET",
	"options": "UI_PAUSE_OPTIONS", "title": "UI_PAUSE_TITLE"}
const PANEL := Rect2(110, 30, 260, 210)
const CONFIRM_BOX := Rect2(70, 76, 340, 112)

## The lines on offer: no main menu when the game started straight into a run (--no-title).
var items: Array[String] = ITEMS.duplicate()
var pick := 0
## "" on the list; "restart" or "title" while that asks for a yes.
var confirm := ""
var confirm_yes := false
## Set by the game: true while a run is going (then a new run and the main menu ask first).
var in_run := false
## Set by the game: the floor and the run's seed (a small line under the title, in the language
## of the moment).
var floor_no := 1
var seed_code := ""
var _t := 0.0


## Opens on the first line, with the main menu on offer or not.
func open(can_title: bool, running: bool) -> void:
	items = ITEMS.duplicate()
	if not can_title:
		items.erase("title")
	in_run = running
	pick = 0
	confirm = ""
	confirm_yes = false
	_t = 0.0
	queue_redraw()


func _process(delta: float) -> void:
	if visible:
		_t += delta
		queue_redraw()


func press(action: String) -> Dictionary:
	if not confirm.is_empty():
		match action:
			"left", "right", "up", "down":
				confirm_yes = not confirm_yes
			"ok":
				var what := confirm
				var yes := confirm_yes
				confirm = ""
				confirm_yes = false
				if yes:
					return {"do": what}
			"back":
				confirm = ""
				confirm_yes = false
		return {}
	match action:
		"up", "left":
			pick = posmod(pick - 1, items.size())
		"down", "right":
			pick = posmod(pick + 1, items.size())
		"ok":
			var id: String = items[pick]
			if id in ["restart", "title"] and in_run:
				confirm = id
				confirm_yes = false
				return {}
			return {"do": id}
		"back":
			return {"do": "resume"}
	return {}


## A click or tap at `p` (game pixels): picks and works the line there; outside the panel it is
## "back" (go on playing, or no to the question).
func click(p: Vector2) -> Dictionary:
	var h := hit_at(p)
	match h[0]:
		"item":
			pick = h[1]
			return press("ok")
		"confirm":
			confirm_yes = h[1] == 1
			return press("ok")
	var box := CONFIRM_BOX if not confirm.is_empty() else _panel_rect()
	if not box.has_point(p):
		return press("back")
	return {}


## The mouse over a line picks it (no click needed to see where you are).
func hover(p: Vector2) -> void:
	if not confirm.is_empty():
		return
	var h := hit_at(p)
	if h[0] == "item" and h[1] != pick:
		pick = h[1]
		queue_redraw()


## The menu's panel: in style A as tall as its lines need (the gate's third round: a dead gap
## under the last line).
func _panel_rect() -> Rect2:
	if not GameView.style_a:
		return PANEL
	# (phase 1c: and ten units of air and a rule between the last line and the keys hint)
	return Rect2(PANEL.position.x, PANEL.position.y + 6.0, PANEL.size.x, 72.0 + items.size() * STEP + DIVIDER)


func _draw() -> void:
	_hits.clear()
	if GameView.style_a:
		# Phase 1c: the band's map, active item and slip are left out under this menu (a
		# dimmed sheet of paper comes out as a pattern). The HUD leaves them out itself from its
		# next drawing (game/hud.gd `covered`); this covers the one frame before that.
		draw_rect(AUi.px_rect(396, 0, 244, 23), _c("ink"))
	AUi.veil(self, Rect2(Vector2.ZERO, GameView.SIZE), Color(_c("ink"), 0.72))
	var box := _panel_rect()
	_panel(box, _c("slate"))
	# The title on a plate (lighter than the ink outlines, so the cups read), then the run's line.
	var plate := _c("slate").darkened(0.3)
	if GameView.style_a:
		# Style A: the title bar in the slate itself, inside the border, a pixel line under it.
		var s := AUi.snap(box)
		var bar := AUi.snap(Rect2(s.position.x, s.position.y, s.size.x, 26))
		draw_rect(Rect2(bar.position + Vector2(AUi.PX, AUi.PX), bar.size - Vector2(2.0 * AUi.PX, AUi.PX)), _c("slate"))
	else:
		draw_rect(Rect2(box.position.x, box.position.y, box.size.x, 26), plate)
	_centred(_font, 20, tr("UI_PAUSE_TITLE_BAR"), box.position.y + 19, _c("player"))
	_draw_cup(Vector2(box.position.x + 16, box.position.y + 6))
	_draw_cup(Vector2(box.end.x - 26, box.position.y + 6))
	if not seed_code.is_empty():
		_centred(_small, 8, tr("UI_PAUSE_SUB") % [floor_no, seed_code], box.position.y + 38, _dim())
	var safe := []
	var ends := []
	var safe_ids := []
	var end_ids := []
	for id in items:
		(ends if id in ENDS_RUN else safe).append(tr(ITEM_KEYS[id]))
		(end_ids if id in ENDS_RUN else safe_ids).append(id)
	var x := box.position.x + 14
	var w := box.size.x - 28
	var y := box.position.y + 64
	var shown := pick if confirm.is_empty() else -1
	_menu_list(safe, shown, x, y, STEP, w, "item", [], 20, 0, safe_ids)
	if not ends.is_empty():
		var dy := y + safe.size() * STEP - 16 + DIVIDER / 2.0
		AUi.fill(self, Rect2(x + 8, dy, w - 16, 1), _c("slate") if GameView.style_a else Color(_c("slate"), 0.9))
		_menu_list(ends, shown, x, y + safe.size() * STEP + DIVIDER, STEP, w, "item", [], 20, safe.size(), end_ids)
	if not confirm.is_empty():
		_confirm()
		return
	var keys := _wrap_hint(tr("UI_PAUSE_KEYS_TOUCH" if touch_on else "UI_PAUSE_KEYS"), box.size.x - 16)
	if GameView.style_a:
		AUi.fill(self, Rect2(x + 8, box.end.y - 6 - keys.size() * 10, w - 16, 1), _c("slate"))
	for j in keys.size():
		_centred(_small, 8, keys[j], box.end.y - 6 - (keys.size() - 1 - j) * 10, _dim())


## A paper cup with a wisp of steam (the coffee break), 10x14, the steam drifting slowly.
func _draw_cup(at: Vector2) -> void:
	if GameView.style_a:
		# Style A: the cup drawn pixel for pixel (13 x 18): an ink line, paper lit from the top
		# left, a coffee-brown sleeve, and two steam pixels that change places.
		var legend := {"k": _c("ink"), "p": _c("paper"), "w": Color.WHITE, "s": AUi.PAPER_EDGE, "c": _c("coffee"), "d": Color("#5C3626"), "v": _c("wall")}
		var steam := ["....v........", ".....v.......", "....v........"] if int(_t * 2.0) % 2 == 0 else [".....v.......", "....v........", ".....v......."]
		AUi.stamp(self, at, PackedStringArray(steam + [
			".............",
			".kkkkkkkkkkk.",
			"kwwwwwwwwwppk",
			"kpppppppppsk.",
			".kwppppppsk..",
			".kwppppppsk..",
			".kccccccdk...",
			".kccccccdk...",
			".kccccccdk...",
			".kwpppppsk...",
			"..kppppsk....",
			"..kssssssk...",
			"...kkkkkk....",
		]), legend)
		return
	var cup := _c("paper")
	AUi.fill(self, Rect2(at + Vector2(1, 6), Vector2(8, 8)), _c("ink"))
	AUi.fill(self, Rect2(at + Vector2(2, 6), Vector2(6, 7)), cup)
	AUi.fill(self, Rect2(at + Vector2(1, 6), Vector2(8, 1)), cup.darkened(0.2))
	AUi.fill(self, Rect2(at + Vector2(3, 9), Vector2(4, 2)), _c("coffee"))
	var s := int(_t * 2.0) % 2
	for k in 3:
		var sx := 3.0 + float((k + s) % 2) * 2.0
		AUi.fill(self, Rect2(at + Vector2(sx, 4 - k * 2), Vector2(2, 2)), Color(_c("paper"), 0.75 - k * 0.2))


func _confirm() -> void:
	_hits.clear()
	AUi.veil(self, Rect2(Vector2.ZERO, GameView.SIZE), Color(_c("ink"), 0.75))
	var box := CONFIRM_BOX
	_panel(box, _c("alert"))
	var q := "UI_PAUSE_Q_TITLE" if confirm == "title" else "UI_PAUSE_Q_RESTART"
	_centred(_font, 20, tr(q), box.position.y + 22, _c("paper"))
	var y := box.position.y + 40
	for line in _wrap_words(_small, 8, tr(q + "_BODY"), box.size.x - 24):
		_centred(_small, 8, line, y, _c("desk"))
		y += AUi.row(10)
	_answer_buttons(box, [tr("UI_PAUSE_NO"), tr("UI_PAUSE_YES_TITLE" if confirm == "title" else "UI_PAUSE_YES_RESTART")], confirm_yes, _c("alert"))
	var keys := _wrap_hint(tr("UI_PAUSE_Q_KEYS_TOUCH" if touch_on else "UI_PAUSE_Q_KEYS"), GameView.SIZE.x - 40)
	AUi.fill(self, Rect2(box.position.x - 1, box.end.y + 1, box.size.x + 2, 5 + keys.size() * 10), _c("ink"))
	for j in keys.size():
		_centred(_small, 8, keys[j], box.end.y + 10 + j * AUi.row(10), _dim())
