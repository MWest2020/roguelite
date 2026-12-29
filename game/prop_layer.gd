extends Node2D
## The furniture in the middle of the room (the room template's props, theme rooms.json): one
## Sprite2D per prop inside the y-sorted character root, so an enemy behind a desk is hidden by it
## and one in front of it is not. The player is drawn above every enemy (readability, style guide
## §3), so this node, drawn right after the player, repeats the part of each solid prop that
## stands in front of the player and overlaps the player's sprite: a desk in front of the player
## hides the player's legs, as in the approved style frame. "In front" is decided in world units
## against the prop's own obstacle (the template obstacle under the prop's foot): the player's
## centre is above the obstacle's middle. Screen-space feet would get it wrong right at the back
## edge of a desk. Mirrored templates mirror the positions and the sprites.

var sim: CoreSim
var pack: ThemePack
## The y-sorted node the prop sprites go into (the enemies' root).
var sort_root: Node2D
## The player's sprite (its rect decides what to repeat in front of it).
var player: Sprite2D

## v0.4 low gravity: the band's `drift` (floors.json, 0-1); the furniture bobs up to 2 game
## pixels, phased per prop, on the tick (visual only: the obstacles stay where they are).
var drift := 0.0

var _room: RoomLayout
var _sprites: Array[Sprite2D] = []
var _flipped := {}


func refresh_if_needed() -> void:
	if sim.room != _room:
		_room = sim.room
		_rebuild()
	if drift > 0.0:
		for k in _sprites.size():
			var s := _sprites[k]
			var base: Vector2 = s.get_meta("offset0", s.offset)
			s.offset = base - Vector2(0, roundf((0.5 + 0.5 * sin(sim.tick * 0.03 + k * 1.7)) * 2.0 * drift))
	queue_redraw()


func _rebuild() -> void:
	for s in _sprites:
		s.queue_free()
	_sprites.clear()
	var tdef: Dictionary = _room.template_def
	if tdef.is_empty():
		if _room.template < 0 or _room.template >= pack.room_templates.size():
			return
		tdef = pack.room_templates[_room.template]
	var kit: Dictionary = pack.meta.get("room", {})
	for p in tdef.get("props", []):
		var rel: String = kit.get(p.get("sprite", ""), "")
		if rel.is_empty():
			continue
		var flip: bool = bool(p.get("flip", false)) != _room.mirrored
		var tex := _texture(rel, flip)
		if tex == null:
			continue
		var foot_w := Vector2(float(p["foot"][0]), float(p["foot"][1]))
		if _room.mirrored:
			foot_w.x = RoomLayout.SCREEN.size.x - foot_w.x
		var s := Sprite2D.new()
		s.texture = tex
		s.centered = false
		s.offset = Vector2(-tex.get_width() / 2.0, -tex.get_height()).floor()
		s.set_meta("offset0", s.offset)
		s.position = GameView.to_screen(foot_w)
		s.set_meta("solid", bool(p.get("solid", true)))
		s.set_meta("obstacle", _obstacle_under(foot_w))
		if GameView.style_a:
			s.set_meta("a_piece", [rel, flip])
		sort_root.add_child(s)
		_sprites.append(s)


## Style A: the template's furniture in the room, [[picture, top left in layout units, mirrored]],
## for the light pass (game/stylea/glow_view.gd: their screens glow, their feet throw a shadow).
func a_pieces() -> Array:
	var out: Array = []
	for s in _sprites:
		if is_instance_valid(s) and s.has_meta("a_piece"):
			var m: Array = s.get_meta("a_piece")
			out.append([m[0], s.position + s.get_meta("offset0", s.offset), m[1]])
	return out


## The template obstacle a prop stands on: its x range holds the foot and its bottom edge is
## within 8 units of it. An empty Rect2 when there is none (decoration).
func _obstacle_under(foot: Vector2) -> Rect2:
	for k in _room.template_obstacles:
		var o := Rect2(_room.obstacles[k])
		if foot.x >= o.position.x and foot.x <= o.end.x and absf(foot.y - o.end.y) <= 8.0:
			return o
	return Rect2()


func _texture(rel: String, flip: bool) -> Texture2D:
	var tex := pack.texture(rel)
	if not flip or tex == null:
		return tex
	if not _flipped.has(rel):
		var img := tex.get_image()
		img.flip_x()
		var ft := ImageTexture.create_from_image(img)
		# (a style A picture keeps its layout size: 3/4 of its pixels)
		if tex.has_meta("native"):
			ft.set_size_override(Vector2i(tex.get_size()))
			ft.set_meta("native", true)
		_flipped[rel] = ft
	return _flipped[rel]


func _draw() -> void:
	if player == null or not player.visible or player.texture == null:
		return
	var fw := player.texture.get_width() / player.hframes
	var pr := Rect2(player.position + player.offset, Vector2(fw, player.texture.get_height()))
	# (a style A figure shows one cell of its sheet)
	if player.region_enabled:
		pr.size = player.region_rect.size
	var pp := sim.player_pos
	for s in _sprites:
		var o: Rect2 = s.get_meta("obstacle", Rect2())
		if not s.get_meta("solid", true) or not o.has_area():
			continue
		# In front of the player: the player's centre is behind (above) the obstacle's middle.
		if pp.y >= o.get_center().y:
			continue
		var r := Rect2(s.position + s.offset, s.texture.get_size())
		var cut := r.intersection(pr)
		if cut.has_area():
			draw_texture_rect_region(s.texture, cut, Rect2(cut.position - r.position, cut.size))
