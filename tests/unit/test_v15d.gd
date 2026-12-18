extends TestCase
## v0.15d (Mark's answer on preview jokes-1, 18 Dec 2026: "the top banner blocks talk balloons. I
## think it should be the reverse"): the speech bubbles are the room's top layer, over the floor
## banner and the ticker, and no ticker runs under the petty-cash slip (J4).

const HUD := preload("res://game/hud.gd")


func test_a_ticker_never_slides_under_the_petty_cash_slip() -> void:
	for w in [40.0, 200.0, 250.0, 300.0, HUD.TICKER_WRAP]:
		var box: Rect2 = HUD.ticker_box(w, 20.0, 23.0)
		check(box.end.x <= HUD.SLIP_X - 2.0, "a %d px ticker ends left of the slip (%d)" % [w, box.end.x])
		check(box.position.x >= 2.0, "a %d px ticker stays on screen" % w)
		check(box.size.x >= w, "the plate holds its %d px of text" % w)
	var small: Rect2 = HUD.ticker_box(60.0, 20.0, 13.0)
	eq(int(small.position.x + small.size.x / 2.0), int(GameView.SIZE.x / 2), "a short ticker stays centred")


func test_bubbles_are_drawn_after_the_banner_and_the_ticker() -> void:
	var src := FileAccess.get_file_as_string("res://game/hud.gd")
	var ui := src.find("func _floor_ui()")
	var ui_end := src.find("\nfunc ", ui + 10)
	check(ui > 0 and ui_end > ui, "the room's HUD is in game/hud.gd")
	var body := src.substr(ui, ui_end - ui)
	check(body.find("\t_bubble(") < 0, "the room's HUD queues its bubbles instead of drawing them under the ticker")
	var draw := src.find("func _draw()")
	var flush := src.find("\t_flush_bubbles()\n\tif _hr_time", draw)
	var toast := src.find("_ticker(tl[0]", draw)
	check(flush > toast and toast > draw, "the bubbles are flushed after the toast ticker")


func _find(node, key: String):
	if node is Dictionary:
		if node.has(key):
			return node[key]
		for k in node:
			var hit = _find(node[k], key)
			if hit != null:
				return hit
	return null


func test_intercom_line_9_of_jokes_1_is_the_short_one() -> void:
	var t = JSON.parse_string(FileAccess.get_file_as_string("res://themes/b_helpdesk/text.json"))
	var pool = _find(t, "PA_HELPDESK")
	check(pool is Array, "the helpdesk's intercom pool is in the text file")
	var found := false
	for line in (pool if pool is Array else []):
		if str(line["en"]).contains("spare mouse"):
			found = true
			eq(str(line["en"]), "PA: Return the spare mouse. Its cable leads to you.", "line 9, shortened")
	check(found, "intercom line 9 (the spare mouse) is in the helpdesk's intercom pool")
