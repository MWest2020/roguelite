class_name SliceHud
extends Control
## The style slices' HUD (game/slice/style_slice.gd): hearts, the room and how many colleagues
## were freed, the look's name, a line of help. In style A it is the game's own pixel hearts and
## pixel font on the 480x270 grid; in style B painted hearts on a soft plate and a smooth font.
## All text comes from the string table (game/i18n/ui.csv).

const HEART_FRAME := Vector2(11, 10)

var slice: StyleSlice
var _hearts: Texture2D
var _full: Texture2D
var _empty: Texture2D
var _font: Font
var _plate: StyleBoxFlat
## v0.17 (Mark, 28 Dec 2026: "Stijl A en B in preview zijn hetzelfde. Zo kan ik niet
## vergelijken."): in a preview build (one that carries preview.cfg) a badge in the bottom left
## corner names the look and the build, so two phones or two tabs can be told apart at a glance
## and an old build left in a browser shows its old id. Never in a release (no preview.cfg).
var badge := ""


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pack := slice.pack
	if slice.pixel:
		_hearts = pack.texture("hud/hearts.png")
		_font = pack.dir_resource("fonts/Silkscreen-Regular.ttf")
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	else:
		_full = slice._tex("fx/heart.png")
		_empty = slice._tex("fx/heart_empty.png")
		_font = ThemeDB.fallback_font
		_plate = StyleBoxFlat.new()
		_plate.bg_color = Color(0.06, 0.07, 0.12, 0.72)
		_plate.set_corner_radius_all(10)
		_plate.border_color = Color(1, 1, 1, 0.1)
		_plate.set_border_width_all(1)
		_plate.anti_aliasing = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## The badge's text for a preview build: "STIJL A · build 1a2b3c4" ("" outside a preview build).
static func badge_text(style: String, preview_present: bool, build: String) -> String:
	if not preview_present or StartParams.slice_style(style).is_empty():
		return ""
	var out := "STIJL " + style.to_upper()
	return out if build.is_empty() else out + " · build " + build


func _draw() -> void:
	var sim := slice.sim
	if sim == null:
		return
	_draw_badge()
	var max_hp := int(sim.stats.get_stat("health"))
	var hp := int(ceil(sim.player_hp))
	var hearts := int(ceil(max_hp / 2.0))
	var right := "%s   %s" % [tr("UI_ROOM") % slice.room_no, tr("UI_FREED") % slice.freed]
	if slice.fps_shown:
		right += "   " + tr("SLICE_FPS") % int(Engine.get_frames_per_second())
	var title := tr("SLICE_STYLE_" + slice.style.to_upper())
	var help := ""
	if sim.player_dead:
		help = tr("SLICE_DOWN")
	elif sim.doors_open:
		help = tr("SLICE_CLEAR")
	elif slice.ticks < 420:
		help = tr("SLICE_HELP_TOUCH" if slice._touch.active else "SLICE_HELP_KEYS")
	if slice.pixel:
		draw_rect(Rect2(0, 0, size.x, 18), Color("#14121C"))
		draw_rect(Rect2(0, 18, size.x, 1), Color("#2B3140"))
		for k in hearts:
			var frame := 0 if hp >= (k + 1) * 2 else (1 if hp == k * 2 + 1 else 2)
			draw_texture_rect_region(_hearts, Rect2(Vector2(5 + k * 12, 4), HEART_FRAME), Rect2(Vector2(frame * HEART_FRAME.x, 0), HEART_FRAME))
		draw_string(_font, Vector2(0, 12), title, HORIZONTAL_ALIGNMENT_CENTER, size.x, 8, Color("#FFD27A"))
		draw_string(_font, Vector2(0, 12), right, HORIZONTAL_ALIGNMENT_RIGHT, size.x - 5, 8, Color("#9AA3B5"))
		if not help.is_empty():
			var w := _font.get_string_size(help, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
			draw_rect(Rect2(roundf((size.x - w) * 0.5) - 4, size.y - 15, w + 8, 12), Color(Color("#14121C"), 0.85))
			draw_string(_font, Vector2(0, size.y - 6), help, HORIZONTAL_ALIGNMENT_CENTER, size.x, 8, Color("#F4F1E8"))
		return
	var hw := 26.0
	draw_style_box(_plate, Rect2(12, 10, 16 + hearts * (hw + 3), 38))
	for k in hearts:
		var at := Vector2(20 + k * (hw + 3), 17)
		var hs := Vector2(hw, hw * _full.get_height() / _full.get_width())
		draw_texture_rect(_empty, Rect2(at, hs), false)
		if hp >= (k + 1) * 2:
			draw_texture_rect(_full, Rect2(at, hs), false)
		elif hp == k * 2 + 1:
			draw_texture_rect_region(_full, Rect2(at, Vector2(hs.x * 0.5, hs.y)), Rect2(Vector2.ZERO, Vector2(_full.get_width() * 0.5, _full.get_height())))
	var rw := _font.get_string_size(right, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	draw_style_box(_plate, Rect2(size.x - rw - 36, 10, rw + 24, 30))
	draw_string(_font, Vector2(size.x - rw - 24, 31), right, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color("#D9DEEA"))
	var tw := _font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	draw_style_box(_plate, Rect2((size.x - tw) * 0.5 - 12, 10, tw + 24, 30))
	draw_string(_font, Vector2((size.x - tw) * 0.5, 31), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color("#FFD9A0"))
	if not help.is_empty():
		var w := _font.get_string_size(help, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
		draw_style_box(_plate, Rect2((size.x - w) * 0.5 - 14, size.y - 40, w + 28, 30))
		draw_string(_font, Vector2((size.x - w) * 0.5, size.y - 19), help, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("#F4F1E8"))


func _draw_badge() -> void:
	if badge.is_empty():
		return
	if slice.pixel:
		var w := _font.get_string_size(badge, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		draw_rect(Rect2(4, size.y - 31, w + 8, 12), Color("#FFD27A"))
		draw_string(_font, Vector2(8, size.y - 22), badge, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("#14121C"))
		return
	var bw := _font.get_string_size(badge, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
	var box := StyleBoxFlat.new()
	box.bg_color = Color("#FFD9A0")
	box.set_corner_radius_all(8)
	box.anti_aliasing = true
	draw_style_box(box, Rect2(12, size.y - 84, bw + 24, 30))
	draw_string(_font, Vector2(24, size.y - 63), badge, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("#14121C"))
