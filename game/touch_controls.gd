extends Control
## On-screen touch controls (v0.2, Mark's playtest of 4 Dec 2026: "Non-playable op mobile. daar de
## toetsen in beeld hebben om te bewegen"). Drawn on the 480x270 game grid over the HUD:
## - a floating move stick: touch anywhere in the left part of the screen, drag to walk;
## - a floating aim stick: touch anywhere in the right part, drag to aim; it shoots while held
##   past the dead zone (8 directions, like every other control, spec §2);
## - an action button (read a terminal, open a chest) and a card button (the active item).
## It shows itself on a device with a touch screen, or after the first touch; main.gd reads
## `move`, `aim_vec`, and the one-shot `take_action()` / `take_card()` every tick.
## Multi-touch: each finger is tracked by its index, so moving and aiming work at the same time.

const STICK_RADIUS := 26.0
const KNOB_RADIUS := 9.0
const DEAD_ZONE := 0.3
## Screen split: a touch left of LEFT_ZONE moves, right of it aims (buttons first).
const LEFT_ZONE := 0.45
## Below the HUD band only, so the band stays readable.
const TOP := 22.0
const ACTION_POS := Vector2(448, 170)
const CARD_POS := Vector2(410, 140)
const BUTTON_RADIUS := 15.0

var pal := {}
var font: Font
## Read by main.gd.
var move := Vector2.ZERO
var aim_vec := Vector2.ZERO
var active := false
var _action_queued := false
var _card_queued := false
## finger index -> "move" | "aim" | "action" | "card"
var _fingers := {}
var _move_base := Vector2.ZERO
var _move_at := Vector2.ZERO
var _aim_base := Vector2.ZERO
var _aim_at := Vector2.ZERO
var _pressed := {"action": false, "card": false}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(GameView.SIZE)
	set_active(DisplayServer.is_touchscreen_available())


func set_active(on: bool) -> void:
	active = on
	visible = on
	# A phone's screen is rarely a whole multiple of 480x270: with touch, scale by any factor so
	# the game fills the screen (a little pixel shimmer beats a game in a quarter of the screen).
	if on and is_inside_tree() and DisplayServer.get_name() != "headless":
		get_tree().root.content_scale_stretch = Window.CONTENT_SCALE_STRETCH_FRACTIONAL
	if not on:
		_fingers.clear()
		move = Vector2.ZERO
		aim_vec = Vector2.ZERO
	queue_redraw()


## True once per press of the action button.
func take_action() -> bool:
	var a := _action_queued
	_action_queued = false
	return a


func take_card() -> bool:
	var c := _card_queued
	_card_queued = false
	return c


func _process(_delta: float) -> void:
	if active:
		queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if not active:
			set_active(true)
		_touch(event.index, event.position, event.pressed)
	elif event is InputEventScreenDrag:
		_drag(event.index, event.position)


## Which control a new touch at `p` (game pixels) belongs to.
static func zone_at(p: Vector2) -> String:
	if p.distance_to(ACTION_POS) <= BUTTON_RADIUS + 4.0:
		return "action"
	if p.distance_to(CARD_POS) <= BUTTON_RADIUS + 4.0:
		return "card"
	if p.y < TOP:
		return ""
	return "move" if p.x < GameView.SIZE.x * LEFT_ZONE else "aim"


func _touch(index: int, p: Vector2, pressed: bool) -> void:
	if pressed:
		var z := zone_at(p)
		if z.is_empty():
			return
		_fingers[index] = z
		match z:
			"move":
				_move_base = _clamp_base(p)
				_move_at = p
			"aim":
				_aim_base = _clamp_base(p)
				_aim_at = p
			"action":
				_action_queued = true
				_pressed["action"] = true
			"card":
				_card_queued = true
				_pressed["card"] = true
	else:
		var z: String = _fingers.get(index, "")
		_fingers.erase(index)
		match z:
			"move":
				move = Vector2.ZERO
			"aim":
				aim_vec = Vector2.ZERO
			"action", "card":
				_pressed[z] = false
	_update()


func _drag(index: int, p: Vector2) -> void:
	match _fingers.get(index, ""):
		"move":
			_move_at = p
		"aim":
			_aim_at = p
	_update()


## A stick's base stays fully on screen and below the band.
func _clamp_base(p: Vector2) -> Vector2:
	var r := STICK_RADIUS + 2.0
	return Vector2(clampf(p.x, r, GameView.SIZE.x - r), clampf(p.y, TOP + r, GameView.SIZE.y - r))


func _update() -> void:
	if _fingers.values().has("move"):
		move = stick_value(_move_base, _move_at)
	if _fingers.values().has("aim"):
		aim_vec = stick_value(_aim_base, _aim_at)
	queue_redraw()


## The stick vector (length 0-1) from the base to the finger; zero inside the dead zone.
static func stick_value(base: Vector2, at: Vector2) -> Vector2:
	var v := (at - base) / STICK_RADIUS
	if v.length() < DEAD_ZONE:
		return Vector2.ZERO
	return v.limit_length(1.0)


func _c(token: String, a := 1.0) -> Color:
	return Color(pal.get(token, Color.WHITE), a)


func _draw() -> void:
	if not active:
		return
	var has_move := _fingers.values().has("move")
	var has_aim := _fingers.values().has("aim")
	# Idle sticks show where to put the thumbs; a held stick follows the finger.
	_stick(_move_base if has_move else Vector2(64, 206), _move_at if has_move else Vector2(64, 206), has_move, "UI_TOUCH_MOVE")
	_stick(_aim_base if has_aim else Vector2(352, 206), _aim_at if has_aim else Vector2(352, 206), has_aim, "UI_TOUCH_AIM")
	_button(ACTION_POS, _pressed["action"], "UI_TOUCH_ACTION", false)
	_button(CARD_POS, _pressed["card"], "UI_TOUCH_CARD", true)
	# Held upright, the 16:9 game is a strip: ask to turn the phone.
	var win := DisplayServer.window_get_size()
	if win.y > win.x and font != null:
		var t := tr("UI_TOUCH_ROTATE")
		var w := font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		draw_rect(Rect2(floorf((GameView.SIZE.x - w) / 2.0) - 4, 120, w + 8, 14), _c("ink", 0.9))
		draw_string(font, Vector2(floorf((GameView.SIZE.x - w) / 2.0), 130), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, _c("paper"))


func _stick(base: Vector2, at: Vector2, held: bool, label: String) -> void:
	draw_circle(base, STICK_RADIUS, _c("ink", 0.35 if held else 0.22))
	draw_arc(base, STICK_RADIUS, 0.0, TAU, 32, _c("paper", 0.55 if held else 0.3), 1.0)
	var knob := base + (at - base).limit_length(STICK_RADIUS) if held else base
	draw_circle(knob, KNOB_RADIUS, _c("paper", 0.6 if held else 0.3))
	if not held:
		_label(base + Vector2(0, STICK_RADIUS + 8), tr(label))


func _button(p: Vector2, down: bool, label: String, card: bool) -> void:
	draw_circle(p, BUTTON_RADIUS, _c("player" if down else "ink", 0.55 if down else 0.35))
	draw_arc(p, BUTTON_RADIUS, 0.0, TAU, 28, _c("paper", 0.6), 1.0)
	if card:
		# A small card: the active item.
		draw_rect(Rect2(p - Vector2(4, 6), Vector2(8, 11)), _c("paper", 0.85))
		draw_rect(Rect2(p - Vector2(4, 6), Vector2(8, 3)), _c("possessed", 0.85))
	else:
		# A hand-sized dot in a ring: "use".
		draw_circle(p, 4.0, _c("paper", 0.85))
	_label(p + Vector2(0, BUTTON_RADIUS + 8), tr(label))


func _label(p: Vector2, text: String) -> void:
	if font == null:
		return
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	draw_string(font, Vector2(floorf(p.x - w / 2.0), p.y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, _c("paper", 0.7))
