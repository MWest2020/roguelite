extends Control
## On-screen touch controls (v0.2, Mark's playtest of 4 Dec 2026: "Non-playable op mobile. daar de
## toetsen in beeld hebben om te bewegen"). Drawn on the 480x270 game grid over the room:
## - a floating move stick: touch anywhere in the left part of the screen, drag to walk;
## - a floating aim stick: touch anywhere in the right part, drag to aim; it shoots while held
##   past the dead zone (8 directions, like every other control, spec §2);
## - an action button (read a terminal, open a chest) and a card button (the active item).
## It shows itself on a device with a touch screen, or after the first touch, and hides again when
## a real key, pad button or mouse button is used (a touch laptop played with keyboard and mouse).
## main.gd reads `move` and `aim_vec` every tick; `take_action()` / `take_card()` hand out one
## press each, for the action and card buttons.
## Multi-touch: each stick has one owning finger (by touch index), so moving and aiming work at
## the same time and a second finger in the same zone is ignored.

const STICK_RADIUS := 26.0
const KNOB_RADIUS := 9.0
const DEAD_ZONE := 0.3
## Screen split: a touch left of LEFT_ZONE moves, right of it aims (buttons first).
const LEFT_ZONE := 0.45
## Below the HUD band only, so the band stays readable.
const TOP := 22.0
## v0.9.1: where the invoice slip (the options zone) ends as the HUD draws it right now (hud.gd
## slip_bottom: TOP for the one-line slip, lower while the AI bill line shows in play), so a tap
## on that line opens the options too. main.gd binds it; unbound, the slip ends at TOP.
var slip_bottom_fn: Callable
const ACTION_POS := Vector2(448, 170)
const CARD_POS := Vector2(410, 140)
## v0.14 the Super Senior's button, shown only while the meter is full (`power_ready`).
const POWER_POS := Vector2(448, 112)
const BUTTON_RADIUS := 15.0

var pal := {}
var font: Font
## Read by main.gd.
var move := Vector2.ZERO
var aim_vec := Vector2.ZERO
var active := false
## main.gd sets this false while the game waits (start screen, menus): touches then only show
## the controls, they do not queue presses.
var accept_input := true
var _action_queued := false
var _card_queued := false
var _power_queued := false
## v0.14 set by the game each frame: the SENIOR button shows (and takes touches) only when true.
var power_ready := false:
	set(v):
		if v != power_ready:
			power_ready = v
			queue_redraw()
## v0.17 the preview playtest kit's GOD button (main.gd toggle_kit_god): shown only in a run with
## the kit (`god_button`), lit while god mode is on (`god_on`).
const GOD_POS := Vector2(410, 92)
var god_button := false:
	set(v):
		if v != god_button:
			god_button = v
			queue_redraw()
var god_on := false:
	set(v):
		if v != god_on:
			god_on = v
			queue_redraw()
var _god_queued := false
## A tap on the left of the HUD band (uptime): the pause menu (v0.3 start), even while waiting.
var _menu_queued := false
const MENU_ZONE := 120.0
## A tap on the right of the band (the invoice slip): the options menu (v0.2.1: language and
## controls), since v0.17 the pause menu (with the settings in it; the HUD draws a pause sign on the
## slip on touch), handled by main.gd, which also must not start the run on it.
const OPTIONS_ZONE := 340.0
## The finger (touch index) that owns each stick or button, -1 for none.
var _owner := {"move": -1, "aim": -1, "action": -1, "card": -1, "power": -1, "god": -1}
## Where the finger first touched (the stick's true centre) and where it is now.
var _move_origin := Vector2.ZERO
var _move_at := Vector2.ZERO
var _aim_origin := Vector2.ZERO
var _aim_at := Vector2.ZERO
var _last_win := Vector2i.ZERO


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	size = Vector2(GameView.SIZE)
	set_active(DisplayServer.is_touchscreen_available())


func set_active(on: bool) -> void:
	active = on
	visible = on
	_release_all()
	# A phone's screen is rarely a whole multiple of 480x270: with touch, scale by any factor so
	# the game fills the screen (a little pixel shimmer beats a game in a quarter of the screen).
	if is_inside_tree() and DisplayServer.get_name() != "headless":
		get_tree().root.content_scale_stretch = Window.CONTENT_SCALE_STRETCH_FRACTIONAL if on \
			else Window.CONTENT_SCALE_STRETCH_INTEGER
	queue_redraw()


func _release_all() -> void:
	for k in _owner:
		_owner[k] = -1
	move = Vector2.ZERO
	aim_vec = Vector2.ZERO
	_action_queued = false
	_card_queued = false
	_power_queued = false
	_god_queued = false


## True once per press of the action button.
func take_action() -> bool:
	var a := _action_queued
	_action_queued = false
	return a


func take_menu() -> bool:
	var m := _menu_queued
	_menu_queued = false
	return m


## v0.14 one press of the SENIOR button (held for one tick, like the card).
func take_power() -> bool:
	var c := _power_queued
	_power_queued = false
	return c


## v0.17 one press of the playtest kit's GOD button.
func take_god() -> bool:
	var g := _god_queued
	_god_queued = false
	return g


func take_card() -> bool:
	var c := _card_queued
	_card_queued = false
	return c


func _process(_delta: float) -> void:
	# Redraw on a turn of the phone only (the rotate hint); touches redraw by themselves.
	var win := DisplayServer.window_get_size()
	if active and win != _last_win:
		_last_win = win
		queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if not active:
			set_active(true)
		_touch(event.index, event.position, event.pressed)
	elif event is InputEventScreenDrag:
		_drag(event.index, event.position)
	elif active and _is_desktop_input(event):
		set_active(false)


## A real key, pad button or mouse button (not the mouse click a touch also sends).
static func _is_desktop_input(event: InputEvent) -> bool:
	if event is InputEventKey or event is InputEventJoypadButton:
		return event.pressed
	if event is InputEventMouseButton:
		return event.pressed and event.device != InputEvent.DEVICE_ID_EMULATION
	return false


## Which control a new touch at `p` (game pixels) belongs to.
static func zone_at(p: Vector2, slip_bottom := TOP, power := false, god := false) -> String:
	if power and p.distance_to(POWER_POS) <= BUTTON_RADIUS + 4.0:
		return "power"
	if god and p.distance_to(GOD_POS) <= BUTTON_RADIUS + 4.0:
		return "god"
	if p.distance_to(ACTION_POS) <= BUTTON_RADIUS + 4.0:
		return "action"
	if p.distance_to(CARD_POS) <= BUTTON_RADIUS + 4.0:
		return "card"
	if p.x >= OPTIONS_ZONE and p.y < maxf(slip_bottom, TOP):
		return "options"
	if p.y < TOP:
		return "menu" if p.x < MENU_ZONE else ""
	return "move" if p.x < GameView.SIZE.x * LEFT_ZONE else "aim"


func _touch(index: int, p: Vector2, pressed: bool) -> void:
	# A finger that was never released (a lost touch end) gives up what it held first.
	for k in _owner:
		if _owner[k] == index:
			_owner[k] = -1
	if pressed:
		var z := zone_at(p, slip_bottom_fn.call() if slip_bottom_fn.is_valid() else TOP, power_ready, god_button)
		if z == "menu":
			_menu_queued = true
			_update()
			return
		if z.is_empty() or z == "options" or _owner[z] >= 0:
			_update()
			return
		_owner[z] = index
		match z:
			"move":
				_move_origin = p
				_move_at = p
			"aim":
				_aim_origin = p
				_aim_at = p
			"action":
				_action_queued = accept_input
			"card":
				_card_queued = accept_input
			"power":
				_power_queued = accept_input
			"god":
				_god_queued = accept_input
	_update()


func _drag(index: int, p: Vector2) -> void:
	if _owner["move"] == index:
		_move_at = p
	elif _owner["aim"] == index:
		_aim_at = p
	_update()


func _update() -> void:
	move = stick_value(_move_origin, _move_at) if _owner["move"] >= 0 and accept_input else Vector2.ZERO
	aim_vec = stick_value(_aim_origin, _aim_at) if _owner["aim"] >= 0 and accept_input else Vector2.ZERO
	queue_redraw()


## The stick vector from where the finger landed to where it is: zero inside the dead zone, then
## 0-1 over the rest of the stick's radius.
static func stick_value(origin: Vector2, at: Vector2) -> Vector2:
	var v := (at - origin) / STICK_RADIUS
	var l := v.length()
	if l < DEAD_ZONE:
		return Vector2.ZERO
	return v / l * minf((l - DEAD_ZONE) / (1.0 - DEAD_ZONE), 1.0)


## Where a stick's ring is drawn: fully on screen and below the band (the value is measured from
## where the finger landed, so drawing it shifted never moves the player).
func _clamp_base(p: Vector2) -> Vector2:
	var r := STICK_RADIUS + 2.0
	return Vector2(clampf(p.x, r, GameView.SIZE.x - r), clampf(p.y, TOP + r, GameView.SIZE.y - r))


func _c(token: String, a := 1.0) -> Color:
	return Color(pal.get(token, Color.WHITE), a)


func _draw() -> void:
	if not active:
		return
	_stick(_owner["move"] >= 0, _move_origin, _move_at, Vector2(64, 206), "UI_TOUCH_MOVE")
	# (style A, phase 1c round 2: the idle aim stick stood over the room's right middle, on the
	# colleagues there: it sits in the bottom right corner, clear of the two buttons)
	_stick(_owner["aim"] >= 0, _aim_origin, _aim_at, Vector2(416, 208) if GameView.style_a else Vector2(352, 206), "UI_TOUCH_AIM")
	_button(ACTION_POS, _owner["action"] >= 0, "UI_TOUCH_ACTION", false)
	_button(CARD_POS, _owner["card"] >= 0, "UI_TOUCH_CARD", true)
	if power_ready and GameView.style_a:
		_a_ring(POWER_POS, BUTTON_RADIUS, _c("player"), _owner["power"] >= 0, 2)
		_label(POWER_POS + Vector2(0, 3), tr("UI_TOUCH_POWER"))
	elif power_ready:
		draw_circle(POWER_POS, BUTTON_RADIUS, _c("player", 0.7 if _owner["power"] >= 0 else 0.45))
		draw_arc(POWER_POS, BUTTON_RADIUS, 0.0, TAU, 28, _c("fluorescent", 0.9), 1.5)
		_label(POWER_POS + Vector2(0, 3), tr("UI_TOUCH_POWER"))
	if god_button and GameView.style_a:
		_a_ring(GOD_POS, BUTTON_RADIUS, _c("fluorescent" if god_on else "wall"), god_on, 1)
		_label(GOD_POS + Vector2(0, 3), tr("UI_TOUCH_GOD"))
	elif god_button:
		draw_circle(GOD_POS, BUTTON_RADIUS, _c("fluorescent" if god_on else "ink", 0.6 if god_on else 0.35))
		draw_arc(GOD_POS, BUTTON_RADIUS, 0.0, TAU, 28, _c("paper", 0.6), 1.0)
		_label(GOD_POS + Vector2(0, 3), tr("UI_TOUCH_GOD"))
	# Held upright, the 16:9 game is a strip: ask to turn the phone.
	var win := DisplayServer.window_get_size()
	if win.y > win.x and font != null:
		var t := tr("UI_TOUCH_ROTATE")
		var w := GameView.text_size(font, t, 8).x
		AUi.fill(self, Rect2(floorf((GameView.SIZE.x - w) / 2.0) - 4, 120, w + 8, 14), _c("ink", 0.9))
		if GameView.style_a:
			AUi.frame(self, Rect2(floorf((GameView.SIZE.x - w) / 2.0) - 4, 120, w + 8, 14), _c("slate"))
		GameView.text(self, font, Vector2(floorf((GameView.SIZE.x - w) / 2.0), 130), t, 8, _c("paper"))


## An idle stick shows where to put the thumb; a held one is drawn around where it landed.
func _stick(held: bool, origin: Vector2, at: Vector2, idle: Vector2, label: String) -> void:
	var base := _clamp_base(origin) if held else idle
	if GameView.style_a:
		# Style A: no see-through discs (the HUD is flat and has no blends): the stick is a
		# one-pixel ring in an ink line, its knob a small ring, so the room stays in sight.
		# (phase 1c: the ring two pixels thick with a notch at each quarter, the knob a chunky
		# ring that fills when held: drawn for the 640x360 grid, not a hairline)
		var col := _c("paper") if held else AUi.HINT
		var o := AUi.to_px(base)
		var rp := roundf(STICK_RADIUS * GameView.A_K)
		if held:
			# Round 2 (the gate: "the aim stick covers enemies"): while a thumb holds it, the big
			# ring is every other pixel of itself (a checker of ink and colour), so what stands
			# under it shows through; the knob stays whole.
			# (phase 1d: one picture, baked once, not hundreds of one-pixel rectangles a frame)
			var tex := held_ring(int(rp), _c("ink"), col)
			var half := float(tex.get_width() / 2)
			draw_texture_rect(tex, AUi.px_rect(o.x - half, o.y - half, tex.get_width(), tex.get_height()), false)
		else:
			_a_ring(base, STICK_RADIUS, col, false, 2)
		for d in ([] if held else [Vector2(0, -1), Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0)]):
			var m: Vector2 = o + d * (rp - 5.0)
			var half := Vector2(1, 2) if d.x == 0 else Vector2(2, 1)
			draw_rect(AUi.px_rect(m.x - half.x - 1, m.y - half.y - 1, half.x * 2 + 3, half.y * 2 + 3), _c("ink"))
			draw_rect(AUi.px_rect(m.x - half.x, m.y - half.y, half.x * 2 + 1, half.y * 2 + 1), col)
		var k := base + (at - origin).limit_length(STICK_RADIUS) if held else base
		_a_ring(k, KNOB_RADIUS, col, held, 2)
		if not held:
			_label(base + Vector2(0, STICK_RADIUS + 8), tr(label))
		return
	draw_circle(base, STICK_RADIUS, _c("ink", 0.35 if held else 0.22))
	draw_arc(base, STICK_RADIUS, 0.0, TAU, 32, _c("paper", 0.55 if held else 0.3), 1.0)
	var knob := base + (at - origin).limit_length(STICK_RADIUS) if held else base
	draw_circle(knob, KNOB_RADIUS, _c("paper", 0.6 if held else 0.3))
	if not held:
		_label(base + Vector2(0, STICK_RADIUS + 8), tr(label))


## Style A, phase 1d (the gate: "the held aim stick is drawn pixel by pixel"): the held stick's
## big ring as one picture: every other pixel (a checker) of a ring of radius `r` + 1 buffer
## pixels, four thick, in `ink`, and over it the same checker of the ring of radius `r`, two
## thick, in `col`; its middle pixel is the stick's. Baked once per radius and colours.
static var _held_rings := {}


static func held_ring(r: int, ink: Color, col: Color) -> ImageTexture:
	var key := "%d|%s|%s" % [r, ink.to_html(), col.to_html()]
	if _held_rings.has(key):
		return _held_rings[key]
	var size := 2 * (r + 1) + 1
	var img := Image.create_empty(size, size, false, Image.FORMAT_RGBA8)
	for layer in [[r + 1, 4, ink], [r, 2, col]]:
		var runs := PixelDraw.ring_runs(int(layer[0]), int(layer[1]), 0)
		for k in range(0, runs.size(), 3):
			var y := runs[k]
			var x := runs[k + 1] + posmod(runs[k + 1] + y, 2)
			while x <= runs[k + 2]:
				img.set_pixel(x + r + 1, y + r + 1, layer[2])
				x += 2
	var tex := ImageTexture.create_from_image(img)
	_held_rings[key] = tex
	return tex


## Style A: a ring of whole pixels round `p` in `col`, an ink line outside and inside it;
## `full` fills it with the colour (a button held down).
func _a_ring(p: Vector2, r: float, col: Color, full: bool, thick: int) -> void:
	AUi.ring(self, p, r + AUi.PX, _c("ink"), thick + 2)
	AUi.ring(self, p, r, col, thick)
	if full:
		AUi.disc(self, p, r - (thick + 1) * AUi.PX, col)


func _button(p: Vector2, down: bool, label: String, card: bool) -> void:
	if GameView.style_a:
		_a_ring(p, BUTTON_RADIUS, _c("player" if down else "paper"), false, 2)
		if card:
			# A small card: the active item (12 x 15 pixels in an ink line, a teal head).
			var o := AUi.to_px(p)
			draw_rect(AUi.px_rect(o.x - 6, o.y - 8, 12, 15), _c("ink"))
			draw_rect(AUi.px_rect(o.x - 5, o.y - 7, 10, 13), _c("paper"))
			draw_rect(AUi.px_rect(o.x - 5, o.y - 7, 10, 4), _c("possessed"))
		else:
			AUi.disc(self, p, 4.0 + AUi.PX, _c("ink"))
			AUi.disc(self, p, 4.0, _c("player" if down else "paper"))
		_label(p + Vector2(0, BUTTON_RADIUS + 8), tr(label))
		return
	draw_circle(p, BUTTON_RADIUS, _c("player" if down else "ink", 0.55 if down else 0.35))
	draw_arc(p, BUTTON_RADIUS, 0.0, TAU, 28, _c("paper", 0.6), 1.0)
	if card:
		# A small card: the active item.
		AUi.fill(self, Rect2(p - Vector2(4, 6), Vector2(8, 11)), _c("paper", 0.6))
		AUi.fill(self, Rect2(p - Vector2(4, 6), Vector2(8, 3)), _c("possessed", 0.6))
	else:
		# A dot in a ring: "use".
		draw_circle(p, 4.0, _c("paper", 0.6))
	_label(p + Vector2(0, BUTTON_RADIUS + 8), tr(label))


func _label(p: Vector2, text: String) -> void:
	if font == null:
		return
	var w := GameView.text_size(font, text, 8).x
	if GameView.style_a:
		# (phase 1c: no text without a backing: the label on an ink plate)
		var o := AUi.to_px(Vector2(floorf(p.x - w / 2.0), p.y))
		draw_rect(AUi.px_rect(o.x - 3, o.y - 7, ceilf(w * GameView.A_K - 0.01) + 6, 10), _c("ink"))
	GameView.text(self, font, Vector2(floorf(p.x - w / 2.0), p.y), text, 8, _c("desk") if GameView.style_a else _c("paper", 0.7))
