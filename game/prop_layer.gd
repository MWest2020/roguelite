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
## Style A, phase 3: pieces with a second picture (`<file>-blink.png`: the server racks' status
## lights), [Sprite2D, picture, its blink, phase]; swapped on the tick, view only.
var _blinks: Array = []
const BLINK_TICKS := 20


func refresh_if_needed() -> void:
	if sim.room != _room:
		_room = sim.room
		_rebuild()
	if drift > 0.0:
		for k in _sprites.size():
			var s := _sprites[k]
			var base: Vector2 = s.get_meta("offset0", s.offset)
			s.offset = base - Vector2(0, roundf((0.5 + 0.5 * sin(sim.tick * 0.03 + k * 1.7)) * 2.0 * drift))
	# (the blink: its other picture one beat in three, each piece on its own phase)
	for b in _blinks:
		var t: Texture2D = b[2] if posmod(floori(sim.tick / float(BLINK_TICKS)) + int(b[3]), 3) == 0 else b[1]
		if b[0].texture != t:
			b[0].texture = t
	queue_redraw()


func _rebuild() -> void:
	for s in _sprites:
		s.queue_free()
	_sprites.clear()
	_blinks.clear()
	var tdef: Dictionary = _room.template_def
	if tdef.is_empty():
		if _room.template < 0 or _room.template >= pack.room_templates.size():
			return
		tdef = pack.room_templates[_room.template]
	var kit: Dictionary = pack.meta.get("room", {})
	# Style A, phase 2: a department's own piece of furniture by path (stylea/room/<look>/<piece>.png,
	# the same size and footprint as the Helpdesk's: the Core's obstacles do not change).
	var look := str(sim.band.get("look", "")) if GameView.style_a and sim.floor_mode else ""
	for p in tdef.get("props", []):
		var rel: String = kit.get(p.get("sprite", ""), "")
		if rel.is_empty():
			continue
		var own := false
		if not look.is_empty():
			var alt := rel.get_base_dir().path_join(look).path_join(rel.get_file())
			if pack.has_style(alt):
				rel = alt
				own = true
		var flip: bool = bool(p.get("flip", false)) != _room.mirrored
		var tex := _texture(rel, flip)
		if tex == null:
			continue
		var blink_rel := rel.get_basename() + "-blink.png"
		var blink_tex: Texture2D = _texture(blink_rel, flip) if own and pack.has_style(blink_rel) else null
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
			# (a department's own piece brings its own chairs and dividers)
			if not own:
				_a_companions(str(p.get("sprite", "")), s, flip)
		sort_root.add_child(s)
		_sprites.append(s)
		if blink_tex != null:
			_blinks.append([s, tex, blink_tex, _sprites.size() * 2])


## Style A: what stands with a piece of the template's furniture, as in the frame: office chairs
## at a double desk (in front of it where its screens face us, behind it where we see their
## backs) and partition panels behind the desk whose screens face us. [picture, x from the foot,
## "front" (y from the foot) or "back" (y from the obstacle's far edge), mirrored]; layout units.
## View only: no obstacle, the Core's room does not know them. One is left out where it would
## stand in the way to a door, over other furniture or outside the floor.
const A_COMPANIONS := {
	"workstation": [["room/panel.png", -20.0, "back", 0.0], ["room/panel.png", 20.0, "back", 0.0],
		["room/chair-back.png", -27.0, "front", 12.0], ["room/chair-back.png", 21.0, "front", 12.0]],
	"workstation_back": [["room/chair-front.png", -19.0, "back", -1.0], ["room/chair-front.png", 25.0, "back", -1.0]],
}
func _a_companions(key: String, of: Sprite2D, flip: bool) -> void:
	var o: Rect2 = of.get_meta("obstacle", Rect2())
	if not A_COMPANIONS.has(key) or not o.has_area():
		return
	for c in A_COMPANIONS[key]:
		var rel := str(c[0])
		if not pack.has_style(rel):
			continue
		var tex := pack.texture(rel)
		var foot := of.position + Vector2(-float(c[1]) if flip else float(c[1]), float(c[3]))
		if str(c[2]) == "back":
			foot.y = GameView.to_screen(o.position).y + float(c[3])
		var r := Rect2(foot - Vector2(tex.get_width() / 2.0, tex.get_height() * 0.4), Vector2(tex.get_width(), tex.get_height() * 0.4))
		if not _a_free(r, o):
			continue
		var s := Sprite2D.new()
		s.texture = tex
		s.centered = false
		s.offset = Vector2(-tex.get_width() / 2.0, -tex.get_height()).floor()
		s.set_meta("offset0", s.offset)
		s.position = GameView.snap(foot)
		s.set_meta("solid", false)
		s.set_meta("obstacle", Rect2())
		s.set_meta("a_piece", [rel, false])
		sort_root.add_child(s)
		_sprites.append(s)


## Whether layout rectangle `r` is free for a companion of the piece on obstacle `own`.
func _a_free(r: Rect2, own: Rect2) -> bool:
	var size := GameView.room_px(_room)
	if r.position.x < 14.0 or r.end.x > size.x - 14.0 or r.end.y > size.y - 8.0 or r.position.y < 44.0:
		return false
	for d in 4:
		if _room.has_door(d) and GameView.rect(Rect2(_room.doors[d])).grow(22.0).intersects(r):
			return false
	for o in _room.obstacles:
		if o == RoomLayout.GONE or Rect2(o) == own:
			continue
		if GameView.rect(Rect2(o)).grow(1.0).intersects(r):
			return false
	for b in _room.wall_blocks:
		if GameView.rect(Rect2(b)).intersects(r):
			return false
	return true


## Style A: the template's furniture in the room, [[picture, top left in layout units, mirrored]],
## for the light pass (game/stylea/glow_view.gd: their screens glow, their feet throw a shadow).
func a_pieces() -> Array:
	var out: Array = []
	for s in _sprites:
		if is_instance_valid(s) and s.has_meta("a_piece"):
			var m: Array = s.get_meta("a_piece")
			out.append([m[0], s.position + s.get_meta("offset0", s.offset), m[1]])
	return out


## Phase 3 (style A): the solid piece that stands in front of a figure whose feet are at layout y
## `feet` and hides at least `share` of its body box `body` (layout units), the one that hides most;
## null when none does (main.gd `_a_ghost` draws the figure's outline over it).
## `extra` (phase 3): more solid pieces to look at, the room objects (ObjectLayer.a_solid: the
## computers and the terminal), every one of them solid.
func a_cover(body: Rect2, feet: float, share: float, extra: Array = []) -> Sprite2D:
	var best: Sprite2D = null
	var most := share * body.get_area()
	# (code review 3 L8: the two lists one after the other, nothing allocated)
	for s in _sprites:
		if not is_instance_valid(s) or not s.get_meta("solid", true) or not (s.get_meta("obstacle", Rect2()) as Rect2).has_area():
			continue
		var a := _a_hides(s, body, feet)
		if a >= most:
			most = a
			best = s
	for s in extra:
		var a := _a_hides(s, body, feet)
		if a >= most:
			most = a
			best = s
	return best


## Phase 3: how much of `body` sprite `s` hides when it stands in front of feet at `feet` (0: none).
func _a_hides(s: Sprite2D, body: Rect2, feet: float) -> float:
	if not is_instance_valid(s) or not s.visible or s.texture == null:
		return 0.0
	# (in front: its foot line is lower on the screen than the figure's feet)
	if s.position.y <= feet:
		return 0.0
	var cut := Rect2(s.position + s.offset, s.texture.get_size()).intersection(body)
	return cut.get_area() if cut.has_area() else 0.0


## Phase 3: built for the room the sim is in.
func ready_for(room: RoomLayout) -> bool:
	return _room == room


## Phase 3: the template's pieces standing in the room (for the wall pieces, room_view.a_hangings).
func a_standing() -> Array:
	var out: Array = []
	for s in _sprites:
		if is_instance_valid(s) and s.visible and s.texture != null:
			out.append(s)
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
