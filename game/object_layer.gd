extends Node2D
## The v0.2 room objects (Mark's playtest of 4 Dec 2026), drawn as sprites in the y-sorted root
## with the characters: the lore terminal in a corner (lit when the player is near), breakable
## screens and their debris, and the pickups of CoreSim (uptime, firewall, a parcel or lunchbox
## chest, weapons on pedestals, the way up). Sprites come from theme.json "props"; the Core only
## knows the pickup kinds. Rebuilt when the sim's objects change (objects_version, room_index).

var sim: CoreSim
var pack: ThemePack
## The y-sorted root the sprites live in (main.gd's enemy root).
var sort_root: Node2D
var _version := -1
var _room: RoomLayout
var _sprites: Array[Sprite2D] = []
var _terminal: Sprite2D
## [Sprite2D, base y] of the weapons floating above their pedestals (they bob).
var _floating: Array = []
var _tex := {}
## v0.3 notes: [Sprite2D, Pickup] (the lit sprite swaps in when the player can read it).
var _notes: Array = []


func _t(key: String) -> Texture2D:
	if not _tex.has(key):
		var rel: String = pack.meta.get("props", {}).get(key, "")
		_tex[key] = pack.texture(rel) if not rel.is_empty() else null
	return _tex[key]


## A sprite with its bottom centre at `foot` (game pixels), sorted by that foot; `lift` raises the
## picture without changing where it sorts. `flat`: on the floor, under every character.
func _put(tex: Texture2D, foot: Vector2, lift := 0.0, flat := false) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.offset = Vector2(-floorf(tex.get_width() / 2.0), -tex.get_height() - lift)
	s.position = foot.floor()
	(self if flat else sort_root).add_child(s)
	_sprites.append(s)
	return s


## Forces a rebuild (a new run starts with the same version numbers as the last one).
func invalidate() -> void:
	_version = -1
	_room = null


func refresh() -> void:
	if sim == null or (sim.objects_version == _version and sim.room == _room):
		_animate()
		return
	_version = sim.objects_version
	_room = sim.room
	for s in _sprites:
		s.queue_free()
	_sprites.clear()
	_floating.clear()
	_notes.clear()
	_terminal = null
	var room := sim.room
	if room.terminal >= 0 and _t("terminal") != null:
		var r := GameView.rect(Rect2(room.obstacles[room.terminal]))
		_terminal = _put(_t("terminal"), Vector2(r.get_center().x, r.end.y + 2))
	for k in room.breakable.size():
		if room.breakable[k] != 0 and _t("screen") != null:
			var r := GameView.rect(Rect2(room.obstacles[k]))
			_put(_t("screen"), Vector2(r.get_center().x, r.end.y + 1))
	for c in room.broken:
		if _t("screen_broken") != null:
			_put(_t("screen_broken"), GameView.to_screen(c) + Vector2(0, 5), 0.0, true)
	for p in sim.pickups:
		var at := GameView.to_screen(p.pos)
		match p.kind:
			"heal", "shield":
				var t := _t("uptime" if p.kind == "heal" else "firewall")
				if t != null:
					_floating.append([_put(t, at + Vector2(0, 5)), at.y + 5])
			"chest":
				var key := ("parcel" if p.variant == 0 else "lunchbox") + ("_open" if p.opened else "")
				if _t(key) != null:
					_put(_t(key), at + Vector2(0, 6))
			"note":
				# A whiteboard hangs on the back wall (drawn flat, under every character), a
				# fridge stands at its foot, a sticky note lies on the floor.
				var t := _t(p.note)
				if t != null:
					var lift := 14.0 if p.note == "whiteboard" else 0.0
					_notes.append([_put(t, at + Vector2(0, 4 if p.note != "postit" else 3), lift, p.note != "fridge"), p])
			"exit":
				if _t("lift") != null:
					_put(_t("lift"), at + Vector2(0, 12))
			"pedestal":
				if _t("pedestal") != null:
					_put(_t("pedestal"), at + Vector2(0, 8))
				var icon := _item_icon(p.item)
				if icon != null:
					# Sorted just in front of its pedestal, drawn 19 px above it.
					var s := _put(icon, at + Vector2(0, 9), 19.0)
					_floating.append([s, at.y + 9])
	_animate()


## A weapon on a pedestal shows its projectile skin, or the theme's default shot.
func _item_icon(it: ItemDef) -> Texture2D:
	if it == null:
		return null
	var ps := it.projectile_sprite()
	var rel: String = ps.get("skin", "") if not ps.is_empty() else ""
	if rel.is_empty() or ps.get("fits", []).has("laser") and not ps.get("fits", []).has("bullet"):
		rel = pack.meta["projectileDefaults"]["bullet"]
	return pack.texture(rel)


func _animate() -> void:
	if sim == null:
		return
	# Pickups and offered weapons bob one pixel (visual only, on the tick).
	for f in _floating:
		var s: Sprite2D = f[0]
		if is_instance_valid(s):
			s.position.y = f[1] - (1.0 if (sim.tick / 20) % 2 == 0 else 0.0)
	var near_note = note_near()
	for n in _notes:
		var s: Sprite2D = n[0]
		var key: String = n[1].note + ("_lit" if n[1] == near_note else "")
		if is_instance_valid(s) and _t(key) != null and s.texture != _t(key):
			s.texture = _t(key)
	if _terminal != null and is_instance_valid(_terminal):
		var near := terminal_near()
		var key := "terminal_lit" if near else "terminal"
		if _t(key) != null and _terminal.texture != _t(key):
			_terminal.texture = _t(key)


## True when the player stands close enough to read the terminal.
func terminal_near() -> bool:
	if sim.room.terminal < 0:
		return false
	var t := Rect2(sim.room.obstacles[sim.room.terminal])
	var q := Vector2(clampf(sim.player_pos.x, t.position.x, t.end.x), clampf(sim.player_pos.y, t.position.y, t.end.y))
	return q.distance_to(sim.player_pos) <= CoreSim.USE_REACH


## The closest readable note within reach (v0.3), or null.
func note_near():
	var best = null
	for p in sim.pickups:
		if p.kind == "note" and p.pos.distance_to(sim.player_pos) <= CoreSim.USE_REACH \
				and (best == null or p.pos.distance_to(sim.player_pos) < best.pos.distance_to(sim.player_pos)):
			best = p
	return best


## The closest closed chest within reach, or null.
func chest_near():
	for p in sim.pickups:
		if p.kind == "chest" and not p.opened and p.pos.distance_to(sim.player_pos) <= CoreSim.USE_REACH:
			return p
	return null


## The pedestal the player is closest to (within 70 units), or null: its weapon's name shows.
func pedestal_near():
	var best = null
	var best_d := 70.0
	for p in sim.pickups:
		if p.kind == "pedestal":
			var d: float = p.pos.distance_to(sim.player_pos)
			if d < best_d:
				best_d = d
				best = p
	return best
