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


func _body(src: String, header: String) -> String:
	var at := src.find(header)
	if at < 0:
		return ""
	var end := src.find("\nfunc ", at + header.length())
	return src.substr(at, (end if end > at else src.length()) - at)


func test_bubbles_are_drawn_after_the_banner_and_the_ticker() -> void:
	var src := FileAccess.get_file_as_string("res://game/hud.gd")
	var ui := _body(src, "func _floor_ui()")
	check(not ui.is_empty(), "the room's HUD is in game/hud.gd")
	check(ui.find("\t_bubble(") < 0 and ui.find("_queue_bubble(") >= 0, "the room's HUD queues its bubbles instead of drawing them")
	var draw := _body(src, "func _draw()")
	var floor_ui := draw.find("_floor_ui()")
	var toast := draw.find("_ticker(tl[0]")
	var flush := draw.rfind("_flush_bubbles()")
	var hr := draw.find("_hr_card()")
	check(floor_ui >= 0 and toast > floor_ui and flush > toast, "the bubbles are flushed after the room's HUD and the toast ticker")
	check(hr > flush, "a card (the HR card) still covers them")
	for card in ["_intro()", "_shift_card()"]:
		var at := draw.find(card)
		check(at > 0 and draw.rfind("_flush_bubbles()", at) > floor_ui, "the bubbles are drawn before %s covers them" % card)


func test_a_long_ticker_title_wraps_clear_of_the_slip() -> void:
	var box: Rect2 = HUD.ticker_box(420.0, 20.0, 13.0)
	check(box.end.x <= HUD.SLIP_X - 2.0, "even an overlong row's plate stops before the slip (%d)" % box.end.x)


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
