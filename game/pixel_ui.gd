class_name PixelUi
extends Control
## v0.17 the shared drawing of the menu screens that are their own Control (the title and menu
## screens, game/title_menu.gd; the pause menu, game/pause_menu.gd): the theme's two pixel faces
## set up for the 480x270 grid, the palette, and the HUD's text and list helpers on this canvas.
## A screen sets `pack` and `pal` before it enters the tree.

var pack: ThemePack
var pal := {}
var touch_on := false
var _font: FontFile
var _small: FontFile
## [Rect2, kind, index] of what can be clicked on the screen drawn last.
var _hits: Array = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(GameView.SIZE)
	var ui: Dictionary = pack.meta.get("ui", {}) if pack != null else {}
	_font = _pixel_font(ui.get("font", ""))
	_small = _pixel_font(ui.get("smallFont", ""))
	if _small != null:
		GameView.caps_face = _small


func _pixel_font(rel: String) -> FontFile:
	if rel.is_empty() or pack == null:
		return null
	var f: FontFile = pack.dir_resource(rel)
	if f == null:
		return null
	f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	f.hinting = TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	# Art pass (lore-q3 section 25): no ligatures. VT323 sets "fl" and "fi" as one narrow glyph
	# each, which read as an n at this size ("floor by floor" as "noor by noor").
	var ts := TextServerManager.get_primary_interface()
	f.opentype_feature_overrides = {ts.name_to_tag("liga"): 0, ts.name_to_tag("dlig"): 0, ts.name_to_tag("clig"): 0}
	return f


func _c(token: String) -> Color:
	return pal.get(token, Color.MAGENTA)


## The colour of a keys hint or another quiet line: the wall grey, in style A two palette steps
## lighter (phase 1c: the grey was too weak at 1x on a phone).
func _dim() -> Color:
	return AUi.HINT if GameView.style_a else _c("wall")


## The kind and index of the first hit rect under `p`, or ["", -1].
func hit_at(p: Vector2) -> Array:
	for h in _hits:
		if (h[0] as Rect2).has_point(p):
			return [h[1], h[2]]
	return ["", -1]


## A vertical list of menu lines in the main menu's look: the picked one on a faint orange bar
## with a bar at its left edge, in the player's orange; the bar is centred on the text's ascent
## and descent. Each line is a hit rect of `kind`, its index counted from `first`; `pick` is
## compared to that index. `subs` (optional, per line) is a small grey line at the right.
## Style A: a small sign per menu line (7 x 7 pixels, drawn in the line's colour), by the line's id.
const LINE_ICONS := {
	"resume": ["o......", "ooo....", "ooooo..", "ooooooo", "ooooo..", "ooo....", "o......"],
	"continue": ["o......", "ooo....", "ooooo..", "ooooooo", "ooooo..", "ooo....", "o......"],
	"start": ["...o...", "...oo..", "oooooo.", "ooooooo", "oooooo.", "...oo..", "...o..."],
	"sheet": ["ooooooo", "o.....o", "o.ooo.o", "o.....o", "o.ooo.o", "o.....o", "ooooooo"],
	"options": ["..o....", "ooooooo", "..o....", ".......", "....o..", "ooooooo", "....o.."],
	"restart": [".ooooo.", "o.....o", "o...ooo", "o....o.", "o......", "o.....o", ".ooooo."],
	"title": ["oooo...", "o..o.o.", "o..o.oo", "o.ooooo", "o..o.oo", "o..o.o.", "oooo..."],
	"credits": ["...o...", "...o...", "ooooooo", ".ooooo.", "..ooo..", ".oo.oo.", "o.....o"],
	"quit": ["...o...", ".o.o.o.", "o..o..o", "o.....o", "o.....o", ".o...o.", "..ooo.."],
}


func _menu_list(labels: Array, pick: int, x: float, y0: float, step: float, width: float, kind: String, subs: Array = [], font_size := 20, first := 0, icons: Array = []) -> void:
	var asc := roundf(GameView.ascent(_font, font_size)) if _font != null else font_size * 0.8
	var desc := roundf(GameView.descent(_font, font_size)) if _font != null else font_size * 0.2
	if GameView.style_a:
		# (whole buffer pixels from one line to the next)
		step = roundf(step * GameView.A_K) * AUi.PX
	for k in labels.size():
		var idx := first + k
		var on := idx == pick
		var y := y0 + k * step
		var r := Rect2(x, y - asc, width, asc + desc + 1)
		if on and GameView.style_a:
			# Style A: the bar on the buffer's pixels, flat; its orange edge three pixels.
			r = AUi.snap(r)
			draw_rect(r, AUi.PICK)
			draw_rect(Rect2(r.position, Vector2(3.0 * AUi.PX, r.size.y)), _c("player"))
		elif on:
			draw_rect(r, Color(_c("player"), 0.18))
			draw_rect(Rect2(r.position, Vector2(3, r.size.y)), _c("player"))
		var tx := x + 10
		if GameView.style_a and k < icons.size() and LINE_ICONS.has(icons[k]):
			AUi.stamp(self, Vector2(x + 10, y - asc * 0.5 + 0.25), PackedStringArray(LINE_ICONS[icons[k]]), {"o": _c("player") if on else _c("desk")})
			tx = x + 22
		_say(_font, font_size, str(labels[k]), Vector2(tx, y), _c("player") if on else _c("paper"))
		if k < subs.size() and not str(subs[k]).is_empty():
			_say(_small, 8, str(subs[k]), Vector2(r.end.x - 6, y - 4), _dim() if not on else _c("desk"), true)
		# The hit rect reaches half way to the next line, so a tap between two lines is never lost.
		_hits.append([Rect2(x, y - asc - (step - asc - desc) / 2.0, width, step), kind, idx])


## A keys hint ("UP/DOWN: CHOOSE   ENTER: OK"): its parts (three spaces apart) are kept whole and
## the three spaces kept, wrapped at `width`.
func _wrap_hint(text: String, width: float) -> PackedStringArray:
	var out := PackedStringArray()
	var line := ""
	for part in text.split("   ", false):
		var t: String = part.strip_edges() if line.is_empty() else line + "   " + part.strip_edges()
		if not line.is_empty() and _w(_small, 8, t) > width:
			out.append(line)
			line = part.strip_edges()
		else:
			line = t
	if not line.is_empty():
		out.append(line)
	return out


## A dark panel with a 1 px frame (the confirmations and the pause menu).
func _panel(box: Rect2, frame: Color) -> void:
	if GameView.style_a:
		AUi.bezel(self, box, _c("night"), frame)
		return
	draw_rect(box.grow(1), _c("ink"))
	draw_rect(box, _c("night"))
	draw_rect(box, frame, false, 1.0)


## Two answer buttons side by side in `box` (no on the left, yes on the right); `yes_on` marks
## the picked one. Hit kind "confirm", index 0 (no) or 1 (yes).
func _answer_buttons(box: Rect2, labels: Array, yes_on: bool, danger: Color) -> void:
	var w := (box.size.x - 60.0) / 2.0
	for k in 2:
		var on := (k == 1) == yes_on
		var r := Rect2(box.position.x + 20 + k * (w + 20), box.end.y - 34, w, 22)
		var own: Color = danger if k == 1 else _c("slate")
		# The picked one filled; the other in its own colour's outline, still clearly a button.
		AUi.fill(self, r, own if on else _c("ink"))
		AUi.frame(self, r, _c("paper") if on else (own if GameView.style_a else own.lightened(0.15)))
		var t: String = labels[k]
		if GameView.style_a and _w(_font, 16, t) > r.size.x - 8.0:
			# (a long answer in the caps face at its own size, so it stays inside its button)
			_say(_small, 8, t, Vector2(r.position.x + (r.size.x - _w(_small, 8, t)) / 2.0, r.end.y - 8), _c("paper") if on else _c("desk"))
			_hits.append([r, "confirm", k])
			continue
		_say(_font, 16, t, Vector2(r.position.x + (r.size.x - _w(_font, 16, t)) / 2.0, r.end.y - 6), _c("paper") if on else (_c("desk") if GameView.style_a else Color(_c("paper"), 0.8)))
		_hits.append([r, "confirm", k])


# --- text helpers (the HUD's, on this canvas) ---------------------------------------------------

func _w(font: Font, font_size: int, text: String) -> float:
	return GameView.text_size(font, text, font_size).x if font != null else 0.0


func _centred(font: Font, font_size: int, text: String, y: float, colour: Color, cx := -1.0) -> void:
	if font == null or text.is_empty():
		return
	var mid := GameView.SIZE.x / 2.0 if cx < 0.0 else cx
	GameView.text(self, font, Vector2(floorf(mid - _w(font, font_size, text) / 2.0), y), text, font_size, colour)


func _say(font: Font, font_size: int, text: String, at: Vector2, colour: Color, right := false) -> void:
	if font == null or text.is_empty():
		return
	var x := at.x - (_w(font, font_size, text) if right else 0.0)
	# (style A: GameView.text snaps to the buffer's pixels itself, thirds of a layout unit)
	GameView.text(self, font, Vector2(x, at.y) if GameView.style_a else Vector2(floorf(x), floorf(at.y)), text, font_size, colour)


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
