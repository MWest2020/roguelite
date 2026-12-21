extends TestCase
## v0.15n item icons (Mark, 21 Dec 2026, on polish-4: "kunnen we qua items deze stijl benaderen?";
## docs/reference/item-icons.md, art/items-v15n/build.py): every item has its own icon on the 16x16
## grid, no two items share one, and the pedestal shows the item's own icon (34 items showed the
## theme's ticket before).


func test_every_item_has_its_own_icon_on_the_grid() -> void:
	var pack := ThemePack.open("b_helpdesk")
	check(pack.items.size() >= 80, "the theme's items are loaded (%d)" % pack.items.size())
	var seen := {}
	for it in pack.items:
		var rel: String = it.visual.get("sprite", "")
		check(rel.begins_with("props/icon-"), "%s has an icon of its own (%s)" % [it.id, rel])
		check(not seen.has(rel), "%s does not share its icon with %s" % [it.id, seen.get(rel, "")])
		seen[rel] = it.id
		var t: Texture2D = pack.texture(rel) if not rel.is_empty() else null
		check(t != null and t.get_size() == Vector2(16, 16), "%s: the icon is 16x16" % it.id)


func test_the_outline_is_closed() -> void:
	var pack := ThemePack.open("b_helpdesk")
	for it in pack.items:
		var t: Texture2D = pack.texture(str(it.visual.get("sprite", "")))
		check(t != null, "%s: the icon loads" % it.id)
		if t == null:
			continue
		var img := t.get_image()
		check(not img.is_invisible(), "%s: the icon is not empty" % it.id)
		var open := 0
		for y in img.get_height():
			for x in img.get_width():
				var c: Color = img.get_pixel(x, y)
				if c.a == 0.0:
					continue
				var edge := false
				for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var p: Vector2i = Vector2i(x, y) + d
					if p.x < 0 or p.y < 0 or p.x >= img.get_width() or p.y >= img.get_height() or img.get_pixelv(p).a == 0.0:
						edge = true
				if edge and c.v > 0.15:
					open += 1
		eq(open, 0, "%s: every edge pixel is ink" % it.id)
