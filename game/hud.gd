extends Control
## The HUD band (style guide §6): uptime segments, room, freed colleagues, seed, the carried
## items, a toast for a new item, and an optional debug line. Every string comes from the string
## tables through tr().

var sim: CoreSim
var pal := {}
var _seed: Label
var _room: Label
var _items: Label
var _toast: Label
var _hint: Label
var _debug: Label
var _toast_time := 0.0
var _hint_time := 8.0
var show_debug := false
var tick_ms := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(RoomLayout.SCREEN.size)
	_seed = _label(Vector2(760, 3), 16, HORIZONTAL_ALIGNMENT_RIGHT, Vector2(192, 20))
	_room = _label(Vector2(360, 3), 16, HORIZONTAL_ALIGNMENT_CENTER, Vector2(240, 20))
	_items = _label(Vector2(9, 23), 13, HORIZONTAL_ALIGNMENT_LEFT, Vector2(942, 18))
	_toast = _label(Vector2(180, 78), 18, HORIZONTAL_ALIGNMENT_CENTER, Vector2(600, 24))
	_hint = _label(Vector2(15, 496), 13, HORIZONTAL_ALIGNMENT_CENTER, Vector2(930, 18))
	_debug = _label(Vector2(30, 74), 13, HORIZONTAL_ALIGNMENT_LEFT, Vector2(600, 18))
	_hint.text = tr("UI_HINT")


func _label(pos: Vector2, font_size: int, align: int, box: Vector2) -> Label:
	var l := Label.new()
	l.position = pos
	l.size = box
	l.horizontal_alignment = align
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", pal.get("paper", Color.WHITE))
	l.add_theme_color_override("font_outline_color", pal.get("ink", Color.BLACK))
	l.add_theme_constant_override("outline_size", 3)
	l.clip_text = true
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l


func toast(text: String) -> void:
	_toast.text = text
	_toast_time = 2.5


func update_hud(dt: float, item_names: PackedStringArray) -> void:
	_seed.text = tr("UI_SEED") % sim.rng.code
	_room.text = "%s   %s" % [tr("UI_ROOM") % (sim.room_index + 1), tr("UI_FREED") % sim.defeated_total]
	_items.text = "  ".join(item_names)
	_toast_time -= dt
	_toast.visible = _toast_time > 0.0
	_hint_time -= dt
	_hint.visible = _hint_time > 0.0
	_debug.visible = show_debug
	if show_debug:
		_debug.text = tr("UI_DEBUG") % [sim.proj.count, sim.proj.merges, sim.proj.flat_conversions, tick_ms, Engine.get_frames_per_second()]
	queue_redraw()


func _draw() -> void:
	if sim == null:
		return
	# Uptime segments: one per half unit; up = filled, down = dark and hollow (not colour alone).
	var max_hp := int(sim.stats.get_stat("health"))
	var hp := int(ceil(sim.player_hp))
	for k in max_hp:
		var r := Rect2(9 + k * 10, 5, 7, 13)
		if k < hp:
			draw_rect(r, pal["uptime-on"])
			draw_rect(r, pal["paper"], false, 1.0)
		else:
			draw_rect(r, pal["uptime-off"], false, 1.0)
