extends Node2D
## The furniture in the middle of the room (the room template's props, theme rooms.json): one
## Sprite2D per prop inside the y-sorted character root, so an enemy behind a desk is hidden by it
## and one in front of it is not. The player is drawn above every enemy (readability, style guide
## §3), so this node, drawn right after the player, repeats the part of each prop that stands in
## front of the player's feet and overlaps the player's sprite: a desk in front of the player hides
## the player's legs, as in the approved style frame. Mirrored templates mirror the positions and
## the sprites.

var sim: CoreSim
var pack: ThemePack
## The y-sorted node the prop sprites go into (the enemies' root).
var sort_root: Node2D
## The player's sprite (its rect decides what to repeat in front of it).
var player: Sprite2D

var _room: RoomLayout
var _sprites: Array[Sprite2D] = []
var _flipped := {}


func refresh_if_needed() -> void:
	if sim.room != _room:
		_room = sim.room
		_rebuild()
	queue_redraw()


func _rebuild() -> void:
	for s in _sprites:
		s.queue_free()
	_sprites.clear()
	if _room.template < 0 or _room.template >= pack.room_templates.size():
		return
	var kit: Dictionary = pack.meta.get("room", {})
	for p in pack.room_templates[_room.template].get("props", []):
		var rel: String = kit.get(p.get("sprite", ""), "")
		if rel.is_empty():
			continue
		var flip: bool = bool(p.get("flip", false)) != _room.mirrored
		var tex := _texture(rel, flip)
		var foot_w := Vector2(float(p["foot"][0]), float(p["foot"][1]))
		if _room.mirrored:
			foot_w.x = RoomLayout.SCREEN.size.x - foot_w.x
		var s := Sprite2D.new()
		s.texture = tex
		s.centered = false
		s.offset = Vector2(-tex.get_width() / 2.0, -tex.get_height()).floor()
		s.position = GameView.to_screen(foot_w)
		s.set_meta("solid", bool(p.get("solid", true)))
		sort_root.add_child(s)
		_sprites.append(s)


func _texture(rel: String, flip: bool) -> Texture2D:
	var tex := pack.texture(rel)
	if not flip or tex == null:
		return tex
	if not _flipped.has(rel):
		var img := tex.get_image()
		img.flip_x()
		_flipped[rel] = ImageTexture.create_from_image(img)
	return _flipped[rel]


func _draw() -> void:
	if player == null or not player.visible or player.texture == null:
		return
	var fw := player.texture.get_width() / player.hframes
	var pr := Rect2(player.position + player.offset, Vector2(fw, player.texture.get_height()))
	for s in _sprites:
		if not s.get_meta("solid", true) or s.position.y <= player.position.y:
			continue
		var r := Rect2(s.position + s.offset, s.texture.get_size())
		var cut := r.intersection(pr)
		if cut.has_area():
			draw_texture_rect_region(s.texture, cut, Rect2(cut.position - r.position, cut.size))
