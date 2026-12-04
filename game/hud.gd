extends Control
## The HUD band in the look of the approved style frame A (style guide §6): uptime segments,
## firewall shields, room and freed colleagues, the carried items (the seed with F3), and the
## cloud invoice as a paper slip with a torn edge, top right. Every string comes from the string
## tables through tr(); the pixel fonts (VT323 and Silkscreen, both OFL, theme.json "ui") are
## drawn without anti-aliasing on the game grid.

const BAND := 18
## Sizes at which the two faces land on whole game pixels: VT323 (the UI face, monospaced, so
## it is the tabular face too) at 16 and 20, Silkscreen (small capitals) at 8.
const FONT_SIZE := 20
const SMALL_SIZE := 8
## VT323 one step down: the invoice amount, so the slip fits the band.
const SMALL_FONT_UI := 16

var sim: CoreSim
var pal := {}
var pack: ThemePack
var show_debug := false
var tick_ms := 0.0
var _font: FontFile
var _small: FontFile
var _room_text := ""
var _items_text := ""
var _seed_text := ""
var _toast_text := ""
var _toast_time := 0.0
var _hint_time := 6.0
## True until the player starts the run: the controls hint stays up with the start prompt.
var waiting := false
## The control preset (main.gd SCHEMES): picks the hint line and the marked menu line.
var scheme := "mouse"
## The options menu (main.gd) is open: drawn over the room, the game waits.
var options_open := false
## Baselines of the menu's preset lines, in SCHEMES order (option_at hit-tests them).
const OPTION_Y: Array[float] = [130.0, 148.0]
const OPTION_KEYS := {"mouse": "UI_SCHEME_MOUSE", "classic": "UI_SCHEME_CLASSIC"}
const HINT_KEYS := {"mouse": "UI_HINT_MOUSE", "classic": "UI_HINT_CLASSIC", "touch": "UI_HINT_TOUCH"}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(GameView.SIZE)
	var ui: Dictionary = pack.meta.get("ui", {}) if pack != null else {}
	_font = _pixel_font(ui.get("font", ""))
	_small = _pixel_font(ui.get("smallFont", ""))


## A theme font set up for the pixel grid: no anti-aliasing, no hinting, whole-pixel positions.
func _pixel_font(rel: String) -> FontFile:
	if rel.is_empty() or pack == null:
		return null
	var f: FontFile = pack.dir_resource(rel)
	if f == null:
		return null
	f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	f.hinting = TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	f.generate_mipmaps = false
	return f


## Screenshots show the game, not the controls hint.
func hide_hint() -> void:
	_hint_time = 0.0


func show_hint() -> void:
	_hint_time = 6.0


## The index (in OPTION_Y order) of the menu line under `p` (game pixels), or -1.
func option_at(p: Vector2) -> int:
	for k in OPTION_Y.size():
		if p.y > OPTION_Y[k] - 13.0 and p.y <= OPTION_Y[k] + 4.0 and absf(p.x - GameView.SIZE.x / 2.0) < 200.0:
			return k
	return -1


func toast(text: String) -> void:
	_toast_text = text
	_toast_time = 2.5


func update_hud(dt: float, item_names: PackedStringArray) -> void:
	_seed_text = tr("UI_SEED") % sim.rng.code
	_room_text = "%s   %s" % [tr("UI_ROOM") % (sim.room_index + 1), tr("UI_FREED") % sim.defeated_total]
	# As many item names as fit on the line.
	_items_text = ""
	for n in item_names:
		var t := n if _items_text.is_empty() else _items_text + "  " + n
		if _small != null and _small.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL_SIZE).x > 228:
			break
		_items_text = t
	if not waiting and not options_open:
		_toast_time -= dt
		_hint_time -= dt
	queue_redraw()


func _c(token: String) -> Color:
	return pal.get(token, Color.MAGENTA)


func _draw() -> void:
	if sim == null:
		return
	draw_rect(Rect2(0, 0, GameView.SIZE.x, BAND), _c("ink"))
	draw_rect(Rect2(0, BAND - 1, GameView.SIZE.x, 1), _c("slate"))
	_text(_small, "UI_UPTIME", Vector2(5, 7), _c("wall"))
	# Uptime segments, one per health point: up = filled with a light top edge, down = dark and
	# hollow (state by value, not colour alone).
	var max_hp := int(sim.stats.get_stat("health"))
	var hp := int(ceil(sim.player_hp))
	# Segments narrow when health grows (overpowered is a feature), so the row stays 84 px wide.
	var step := clampi(84 / maxi(max_hp, 1), 2, 7)
	for k in max_hp:
		var r := Rect2(5 + k * step, 10, step - 1, 6)
		if k < hp:
			draw_rect(r, _c("uptime-on"))
			draw_rect(Rect2(r.position, Vector2(r.size.x, 1)), _c("fluorescent"))
			draw_rect(Rect2(r.position + Vector2(0, 5), Vector2(r.size.x, 1)), _c("uptime-on").darkened(0.35))
		else:
			draw_rect(r, _c("uptime-off"))
			if r.size.x > 2:
				draw_rect(r.grow(-1), _c("ink"))
	var fx := 9 + mini(maxi(max_hp, 6) * step, 84)
	_text(_small, "UI_FIREWALL", Vector2(fx, 7), _c("wall"))
	var shields := int(ceil(sim.stats.get_stat("shield")))
	for k in maxi(shields, 1):
		_shield(Vector2(fx + k * 9, 9), shields > 0)
	_invoice()
	_say(_small, SMALL_SIZE, _room_text, Vector2(122, 7), _c("paper"))
	_say(_small, SMALL_SIZE, _items_text, Vector2(122, 16), _c("wall"))
	# The build version, always visible (bottom right), so a screenshot says which build it is.
	_say(_small, SMALL_SIZE, tr("UI_VERSION") % str(ProjectSettings.get_setting("application/config/version", "?")),
		Vector2(GameView.SIZE.x - 3, GameView.SIZE.y - 2), Color(_c("wall"), 0.8), true)
	if options_open:
		_options()
		return
	# Toast and hint sit on a dark plate so they read on any floor.
	if waiting:
		_plated(_font, FONT_SIZE, tr("UI_START_TOUCH" if scheme == "touch" else "UI_START"), 140.0)
	if _toast_time > 0.0 and not _toast_text.is_empty():
		_plated(_font, FONT_SIZE, _toast_text, 66.0)
	if _hint_time > 0.0:
		var lines := _wrap(_small, SMALL_SIZE, tr(HINT_KEYS.get(scheme, "UI_HINT_MOUSE")), 440.0)
		for pass_ in 2:
			for k in lines.size():
				_plated(_small, SMALL_SIZE, lines[k], 260.0 - (lines.size() - 1 - k) * 8.0, pass_ == 0, pass_ == 1)
	if show_debug:
		_say(_small, SMALL_SIZE, _seed_text, Vector2(16, 40), _c("fluorescent"))
		_say(_small, SMALL_SIZE, tr("UI_DEBUG") % [sim.proj.count, sim.proj.merges, sim.proj.flat_conversions, tick_ms, Engine.get_frames_per_second()],
			Vector2(16, 30), _c("fluorescent"))


## The options menu: a dark panel with the title, the two control presets (the chosen one marked
## and in the player's orange) and the keys.
func _options() -> void:
	draw_rect(Rect2(0, BAND, GameView.SIZE.x, GameView.SIZE.y - BAND), Color(_c("ink"), 0.7))
	draw_rect(Rect2(40, 74, GameView.SIZE.x - 80, 116), _c("night"))
	draw_rect(Rect2(40, 74, GameView.SIZE.x - 80, 116), _c("slate"), false, 1.0)
	_plated(_font, FONT_SIZE, tr("UI_OPTIONS"), 94.0, false)
	_plated(_small, SMALL_SIZE, tr("UI_CONTROLS"), 108.0, false)
	var k := 0
	for id in OPTION_KEYS:
		var on: bool = id == scheme
		var text := "%s %d  %s" % [">" if on else " ", k + 1, tr(OPTION_KEYS[id])]
		_say_centred(_font, FONT_SIZE, text, OPTION_Y[k], _c("player") if on else _c("wall"))
		k += 1
	_plated(_small, SMALL_SIZE, tr("UI_OPTIONS_KEYS"), 178.0, false)


func _say_centred(font: Font, font_size: int, text: String, y: float, colour: Color) -> void:
	if font == null:
		return
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	draw_string(font, Vector2(floorf((GameView.SIZE.x - w) / 2.0), y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, colour)


## Text with its baseline at `at` (right-aligned to `at` when `right`).
func _say(font: Font, font_size: int, text: String, at: Vector2, colour: Color, right := false) -> void:
	if font == null or text.is_empty():
		return
	var x := at.x
	if right:
		x -= font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	draw_string(font, Vector2(floorf(x), at.y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, colour)


## Splits a hint ("a   b   c", groups separated by three spaces) into lines that fit `width`.
func _wrap(font: Font, font_size: int, text: String, width: float) -> PackedStringArray:
	var out := PackedStringArray()
	if font == null:
		return out
	var line := ""
	for part in text.split("   ", false):
		var t := part if line.is_empty() else line + "   " + part
		if not line.is_empty() and font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x > width:
			out.append(line)
			line = part
		else:
			line = t
	if not line.is_empty():
		out.append(line)
	return out


## Centred text on an ink plate, baseline at y.
func _plated(font: Font, font_size: int, text: String, y: float, plate := true, words := true) -> void:
	if font == null:
		return
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var x := floorf((GameView.SIZE.x - w) / 2.0)
	var asc := ceilf(font.get_ascent(font_size))
	if plate:
		draw_rect(Rect2(x - 3, y - asc - 1, ceilf(w) + 6, asc + 4), Color(_c("ink"), 0.85))
	if words:
		draw_string(font, Vector2(x, y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, _c("paper"))


func _text(font: Font, key: String, at: Vector2, colour: Color) -> void:
	if font != null:
		draw_string(font, at, tr(key), HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL_SIZE, colour)


## A firewall shield, 7x8 pixels: filled when up, hollow when there is none.
func _shield(at: Vector2, up: bool) -> void:
	var rows := [[0, 7], [0, 7], [0, 7], [0, 7], [1, 5], [1, 5], [2, 3], [3, 1]]
	for y in rows.size():
		var x0: int = rows[y][0]
		var w: int = rows[y][1]
		if up:
			draw_rect(Rect2(at + Vector2(x0, y), Vector2(w, 1)), _c("firewall"))
		else:
			draw_rect(Rect2(at + Vector2(x0, y), Vector2(1, 1)), _c("uptime-off"))
			draw_rect(Rect2(at + Vector2(x0 + w - 1, y), Vector2(1, 1)), _c("uptime-off"))
			if y == 0:
				draw_rect(Rect2(at, Vector2(7, 1)), _c("uptime-off"))
	if up:
		draw_rect(Rect2(at + Vector2(1, 1), Vector2(5, 1)), Color(_c("firewall")).lightened(0.4))
		draw_rect(Rect2(at + Vector2(3, 1), Vector2(1, 5)), Color(_c("firewall")).darkened(0.35))


## The cloud invoice: a paper slip in the band's right end with a torn bottom edge, the label
## and the amount in fixed-width digit cells (tabular, so digits do not jump).
func _invoice() -> void:
	var x := 361.0
	var w := 115.0
	var h := 21.0
	draw_rect(Rect2(x - 1, 0, w + 2, h + 1), _c("ink"))
	draw_rect(Rect2(x, 0, w, h), _c("paper"))
	for k in int(w / 2):
		var dy := 1 if k % 2 == 0 else 0
		draw_rect(Rect2(x + k * 2, h - dy, 2, 1 + dy), _c("ink"))
	draw_rect(Rect2(x, 0, w, 1), Color(_c("paper")).darkened(0.12))
	_text(_small, "UI_INVOICE_LABEL", Vector2(x + 4, 7), _c("ink"))
	if _font == null:
		return
	var amount := tr("UI_INVOICE_AMOUNT") % _money(0.0)
	var cell := ceilf(_font.get_string_size("0", HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL_FONT_UI).x)
	var cx := x + w - 3 - amount.length() * cell
	for ch in amount:
		var cw := _font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL_FONT_UI).x
		draw_string(_font, Vector2(cx + floorf((cell - cw) / 2.0), 18), ch, HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL_FONT_UI, _c("ink"))
		cx += cell


## Euros with two decimals and the locale's decimal mark (NL: comma), from the string table.
func _money(v: float) -> String:
	var s := "%.2f" % v
	return s.replace(".", tr("UI_DECIMAL_MARK"))
