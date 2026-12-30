class_name ObjectLayer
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
## v0.14 the characters' rim light (game/silhouette.gdshader), set by main.gd: the NPCs wear it too.
var rim_mat: Material
var _version := -1
var _room: RoomLayout
var _sprites: Array[Sprite2D] = []
var _terminal: Sprite2D
## [Sprite2D, base y] of the weapons floating above their pedestals (they bob).
var _floating: Array = []
var _tex := {}
## v0.3 notes: [Sprite2D, Pickup] (the lit sprite swaps in when the player can read it).
var _notes: Array = []
## v0.3 computers: the sprite key of each computer kind (floors.json `computers`), the suspicious
## monitors on screen ([Sprite2D, obstacle index]), the ones that already minimised ((floor, room,
## obstacle), for this run) and the positions that minimised this frame (main.gd shows the
## owner's excuse in a bubble).
var computer_sprites: Array = []
var _sus: Array = []
var _hidden := {}
## v0.12 the computers' hit reaction: [Sprite2D, obstacle index, base key, base position] per
## computer on screen, and per obstacle the hit points seen last frame and the tick of the last
## hit (a white flash and a one-pixel shake; the cracked look as the hit points drop).
var _computers: Array = []
## Lore phase 2: the room's floor vents as [sprite, vent] (CoreSim.vent_state).
var _vents: Array = []
var _hp_seen := {}
var _hit_tick := {}
const FLASH_TICKS := 4
const SHAKE_TICKS := 8
var sus_events: Array = []
const SUS_REACH := 110.0
## v0.5: usable props ([Sprite2D, Pickup, base key]: the lit sprite swaps in when in reach) and the
## NPC sprites (they idle on the tick).
var _uses: Array = []
var _npcs: Array[Sprite2D] = []
## v0.13 pickups with eyes (theme.json `blink`): [Sprite2D, sprite path, world position, salt,
## wide-until tick]; they blink now and then and go wide-eyed at an explosion nearby.
var _blinkers: Array = []
## Wide-until ticks of the pickups by position, kept over a rebuild of the room's sprites (a
## pickup taken mid-startle must not cut the others' wide eyes short; agy's review of #80).
var _blink_wide := {}
## v0.13 the lore terminal's skin key this room (theme.json props terminal_skins).
var _terminal_key := "terminal"


func _t(key: String) -> Texture2D:
	# Style A, phase 3: a department's own picture of a prop (stylea/props/<look>/<file>: the
	# computers in their hit stages and faces, the lore terminal), else the Helpdesk's; the cache
	# holds one look at a time.
	var look := _a_look()
	if look != _tex_look:
		_tex.clear()
		_a_keys.clear()
		_a_keys_built = false
		_tex_look = look
	if not _tex.has(key):
		var rel: String = pack.meta.get("props", {}).get(key, "")
		# v0.13 a computer's other screen face, "<kind>@<face>[_hit1|_hit2]": the file next to the
		# kind's own sprite, props/<kind>-<face>[-hit1|-hit2].png.
		if rel.is_empty() and "@" in key:
			var kind := key.get_slice("@", 0)
			var rest := key.get_slice("@", 1)
			var base: String = pack.meta.get("props", {}).get(kind, "")
			if not base.is_empty():
				rel = base.get_basename() + "-" + rest.replace("_", "-") + "." + base.get_extension()
				if not ResourceLoader.exists(pack.dir + rel):
					rel = ""
		_tex[key] = pack.texture(_look_rel(rel)) if not rel.is_empty() else null
	return _tex[key]


var _tex_look := ""
## Style A: the floor's department look (floors.json `look`), "" outside style A or a floor run.
func _a_look() -> String:
	if not GameView.style_a or sim == null or not sim.floor_mode:
		return ""
	return str(sim.band.get("look", ""))


## A prop's picture in the department's own folder when style A has one (props/<look>/<file>).
func _look_rel(rel: String) -> String:
	var look := _a_look()
	if look.is_empty() or rel.is_empty():
		return rel
	var alt := rel.get_base_dir().path_join(look).path_join(rel.get_file())
	return alt if pack.has_style(alt) else rel


## v0.13 (Mark, 16 Dec 2026: "All blowable computers now have a smile. Need variation"): the screen
## face of computer `k` in this room, by the band's weights in theme.json `screenOs` (else its
## `default`); "grin" is the kind's own sprite. View only: a hash of floor, room and computer.
func screen_face(k: int) -> String:
	var table: Dictionary = pack.meta.get("screenOs", {})
	if sim == null:
		return "grin"
	var band := str(sim.band.get("id", ""))
	var w: Dictionary = table.get(band, table.get("default", {}))
	var total := 0.0
	for f in w:
		total += float(w[f])
	if total <= 0.0:
		return "grin"
	var roll := float(Blink.salt(sim.floor_index + 1, sim.room_index + 1, k + 1) % 10007) / 10007.0 * total
	for f in w:
		roll -= float(w[f])
		if roll < 0.0:
			return str(f)
	return "grin"


## The sprite key of a computer of kind `key` with screen face `face` (falls back to the kind's
## own sprite when the theme has no such face).
func _face_key(key: String, face: String) -> String:
	if face == "grin" or face.is_empty() or key in ["sus", "sus_hidden"]:
		return key
	var fk := key + "@" + face
	return fk if _t(fk) != null and _t(fk + "_hit1") != null and _t(fk + "_hit2") != null else key


## v0.13 the lore terminal's skin in this room (theme.json props terminal_skins, a hash of floor
## and room): not every floor's terminal looks the same.
func terminal_skin() -> String:
	var skins: Array = pack.meta.get("props", {}).get("terminal_skins", ["terminal"])
	if skins.is_empty():
		return "terminal"
	var key := str(skins[Blink.salt(sim.floor_index + 7, sim.room_index + 3) % skins.size()])
	# Style A (view only): the tall skins do not fit under the top bar or in front of a closet's
	# low wall; where the terminal stands against a wall the low one (the laptop on its table)
	# is taken when the theme has it.
	if GameView.style_a and "terminal_c" in skins and _t("terminal_c") != null:
		key = "terminal_c"
	return key if _t(key) != null else "terminal"


## A texture for a pickup's eye look ("blink", "wide"), or null.
func _look_tex(rel: String, look: String) -> Texture2D:
	var alt: Dictionary = pack.meta.get("blink", {}).get(rel, {})
	var key := "look:%s:%s" % [rel, look]
	if not _tex.has(key):
		var r := str(alt.get(look, ""))
		_tex[key] = pack.texture(r) if not r.is_empty() else null
	return _tex[key]


## Style A: the back wall's foot and the highest a picture on that wall may reach (layout units).
const A_WALL_FOOT := 57.0
const A_TOP := 21.0


## A sprite with its bottom centre at `foot` (game pixels), sorted by that foot; `lift` raises the
## picture without changing where it sorts. `flat`: on the floor, under every character.
func _put(tex: Texture2D, foot: Vector2, lift := 0.0, flat := false) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	if GameView.style_a and foot.y < A_WALL_FOOT + 8.0:
		# Style A (gate 1 of phase 1c: "the HUD cuts wall objects in half"): what hangs on or
		# stands against the back wall has its top under the top bar, A_TOP layout units down
		# (28 buffer pixels). The picture is lowered; where it sorts does not change.
		var top := foot.floor().y - tex.get_height() - lift
		if top < A_TOP:
			lift -= minf(A_TOP - top, 8.0)
	s.offset = Vector2(-floorf(tex.get_width() / 2.0), -tex.get_height() - lift)
	s.position = foot.floor()
	(self if flat else sort_root).add_child(s)
	_sprites.append(s)
	return s


## Forces a rebuild (a new run starts with the same version numbers as the last one).
func invalidate() -> void:
	_version = -1
	_room = null
	_slide = 0
	_hidden.clear()
	_blink_wide.clear()
	_hp_seen.clear()
	_hit_tick.clear()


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
	_sus.clear()
	_computers.clear()
	_vents.clear()
	_terminal = null
	_blinkers.clear()
	var room := sim.room
	_terminal_key = terminal_skin()
	if room.terminal >= 0 and _t(_terminal_key) != null:
		var r := GameView.rect(Rect2(room.obstacles[room.terminal]))
		var tfoot := Vector2(r.get_center().x, r.end.y + 2)
		if GameView.style_a:
			# (the quality gate of 29 Dec: the terminal in a corner stood over the side wall and
			# on the skirting: four pixels inside the wall, its foot on the floor)
			var half := _t(_terminal_key).get_width() / 2.0
			tfoot.x = clampf(tfoot.x, 15.0 + half, GameView.room_px(room).x - 15.0 - half)
			tfoot.y = maxf(tfoot.y, 59.0)
			# (round 3: in a closet it stood over the end of an inner wall: four pixels inside
			# the floor on both sides, moved sideways as little as that takes)
			if not room.wall_blocks.is_empty():
				var best := 0.0
				for step in 25:
					var found := false
					for dir in [1.0, -1.0]:
						var x: float = tfoot.x + dir * step
						var ok := true
						for edge in [-(half + 3.0), half + 3.0]:
							if room.in_wall_block(GameView.to_world(Vector2(x + edge, tfoot.y - 2.0))):
								ok = false
						if ok:
							best = dir * step
							found = true
							break
					if found:
						break
				tfoot.x += best
		_terminal = _put(_t(_terminal_key), tfoot)
	for k in room.breakable.size():
		if room.breakable[k] == 0:
			continue
		var key := _face_key(_computer_key(int(room.screen_kind.get(k, 0))), screen_face(k))
		if key == "sus" and _hidden.has(Vector3i(sim.floor_index, sim.room_index, k)):
			key = "sus_hidden"
		if _t(key) != null:
			var r := GameView.rect(Rect2(room.obstacles[k]))
			var sp := _put(_t(key), Vector2(r.get_center().x, r.end.y + 1))
			if key == "sus":
				_sus.append([sp, k])
			_computers.append([sp, k, key, sp.position])
	# Lore phase 3 review round: the boss's hall (its `arena`): an AV rack on every pillar.
	var arena := _arena()
	if not arena.is_empty() and _t("av_rack") != null:
		for pr in arena.get("pillars", []):
			var pb := Rect2(float(pr[0]), float(pr[1]), float(pr[2]), float(pr[3]))
			_put(_t("av_rack"), GameView.to_screen(Vector2(pb.get_center().x, pb.end.y)))
	# Lore phase 2: the floor vents, flat on the floor, turned the way they blow.
	for v in room.vents:
		if _t("vent") == null:
			break
		var sp := _put(_t("vent"), GameView.to_screen(v[0]), 0.0, true)
		sp.centered = true
		sp.offset = Vector2.ZERO
		sp.position = GameView.to_screen(v[0])
		sp.rotation = int(v[1]) * PI / 2.0
		_vents.append([sp, v, sp.position])
	for i in room.broken.size():
		var c: Vector2 = room.broken[i]
		# v0.3: a scorch mark under the wreck of the computer that burst there.
		if _t("scorch") != null:
			_put(_t("scorch"), GameView.to_screen(c) + Vector2(0, 8), 0.0, true)
		var bkey := _computer_key(room.broken_kinds[i] if i < room.broken_kinds.size() else 0) + "_broken"
		if _t(bkey) == null:
			bkey = "screen_broken"
		if _t(bkey) != null:
			_put(_t(bkey), GameView.to_screen(c) + Vector2(0, 5), 0.0, true)
	_uses.clear()
	_npcs.clear()
	# v0.5: the canteen counter stands behind its host.
	if sim.floor_mode and sim.floor.room(sim.room_id).kind == "canteen" and _t("counter") != null:
		_put(_t("counter"), GameView.to_screen(Vector2(480, 196)))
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
				# A whiteboard (v0.7: a poster, the rainbow logo) hangs on the back wall (drawn
				# flat, under every character), a fridge stands at its foot, a sticky note lies on
				# the floor.
				var t := _t(p.note)
				if t != null:
					var lift := 14.0 if p.note in ["whiteboard", "poster", "rainbow"] else 0.0
					_notes.append([_put(t, at + Vector2(0, 4 if p.note != "postit" else 3), lift, not p.note in ["fridge", "congregation"]), p])
			"exit":
				if _t("lift") != null:
					_put(_t("lift"), at + Vector2(0, 12))
			# v0.5 economy: coins, the canteen's stock, vending machines, the envelope, NPCs.
			"coin":
				if _t("coin") != null:
					_floating.append([_put(_t("coin"), at + Vector2(0, 4)), at.y + 4])
			"shop":
				if _t("pedestal") != null:
					_put(_t("pedestal"), at + Vector2(0, 8))
				var icon: Texture2D = _shop_icon(p)
				if icon != null:
					var ss := _put(icon, at + Vector2(0, 9), 19.0)
					_floating.append([ss, at.y + 9])
					_add_blinker(ss, p)
			"vending":
				var vkey := _vending_key(p)
				if _t(vkey) != null:
					_uses.append([_put(_t(vkey), at + Vector2(0, 2)), p, vkey])
			"envelope":
				var ekey := "envelope_open" if p.opened else "envelope"
				if _t(ekey) != null:
					_uses.append([_put(_t(ekey), at + Vector2(0, 10)), p, ekey])
			"npc":
				var npc_id: String = p.note
				# v0.10: later in the run the canteen host shows the deep (npcs host_e1..host_e3).
				# Lore phase 2: a band's own host (the Head of R&D in the cold-brew corner).
				if npc_id == "host" and sim.floor_mode and sim.band.has("host"):
					npc_id = str(sim.band["host"])
				elif npc_id == "host" and sim.floor_mode:
					var st := kantine_stage(sim.floor_index)
					if st > 0 and pack.meta.get("npcs", {}).has("host_e%d" % st):
						npc_id = "host_e%d" % st
				var tex := _npc_tex(npc_id)
				if tex != null:
					var frames := 4 if tex.get_width() >= tex.get_height() * 2 else 1
					var sp := _put(tex, at + Vector2(0, 16))
					sp.hframes = frames
					sp.offset = Vector2(-floorf(tex.get_width() / frames / 2.0), -tex.get_height())
					sp.material = rim_mat
					_npcs.append(sp)
			"pedestal":
				if _t("pedestal") != null:
					_put(_t("pedestal"), at + Vector2(0, 8))
				# v0.10: an item with its own icon (the mutations, the rubber duck) shows it.
				var rel: String = p.item.visual.get("sprite", "") if p.item != null else ""
				var icon := pack.texture(rel) if not rel.is_empty() else _item_icon(p.item)
				if icon != null:
					# Sorted just in front of its pedestal, drawn 19 px above it.
					var s := _put(icon, at + Vector2(0, 9), 19.0)
					_floating.append([s, at.y + 9])
					_add_blinker(s, p)
	_animate()


## Style A: what of the room's objects stands in the room, [[picture, top left in layout units,
## strength]], for the light pass (game/stylea/glow_view.gd): every standing sprite throws a
## contact shadow, and one whose picture has a screen (stylea/room/light.json: the computers as
## the face each shows, the lore terminal, stronger while it is lit, the canteen's counter) glows.
## Not what floats (a pickup, a weapon above its pedestal) and not what lies flat on the floor.
var _a_keys := {}
var _a_keys_n := -1
var _a_keys_built := false
func a_pieces() -> Array:
	var out: Array = []
	if not GameView.style_a or sim == null:
		return out
	# (rebuilt when the cache has grown or a new look cleared it; textures that two keys share or
	# keys without a picture made a size compare redo this every call)
	# (code review 2, L6: a flag, not "is the map empty": a room whose cache holds only empty or
	# `look:` entries rebuilt it every call)
	if _a_keys_n != _tex.size() or not _a_keys_built:
		_a_keys_built = true
		_a_keys_n = _tex.size()
		_a_keys.clear()
		for key in _tex:
			if _tex[key] != null and not str(key).begins_with("look:"):
				# (the picture's path, worked out once: a department's own file when it has one)
				_a_keys[_tex[key]] = _a_rel(str(key))
	var floating := {}
	for f in _floating:
		floating[f[0]] = true
	# (a computer that is hit shakes by a pixel: its light stays where it stands)
	var rest := {}
	for c in _computers:
		rest[c[0]] = c[3]
	for sp in _sprites:
		if not is_instance_valid(sp) or not sp.visible or sp.get_parent() != sort_root or floating.has(sp) or not _a_keys.has(sp.texture):
			continue
		var rel := str(_a_keys[sp.texture]).replace("-hit1", "").replace("-hit2", "")
		if not rel.is_empty():
			out.append([rel, Vector2(rest.get(sp, sp.position)) + sp.offset, 1.4 if sp == _terminal and terminal_near() else 1.0])
	return out


## Phase 3 (f4 gate 2: "the Notification hides wholly behind the room's computers"): the solid room
## objects standing in the room, the computers on their pedestals and the lore terminal, for the
## outline of a colleague hidden behind one (main.gd `_a_ghost`, PropLayer.a_cover).
## `out` (code review 3 L8): an array to fill, kept by the caller from frame to frame.
func a_solid(out: Array = []) -> Array:
	for c in _computers:
		var sp: Sprite2D = c[0]
		if is_instance_valid(sp) and sp.visible and sp.get_parent() == sort_root:
			out.append(sp)
	if _terminal != null and is_instance_valid(_terminal) and _terminal.visible and _terminal.get_parent() == sort_root:
		out.append(_terminal)
	return out


## Phase 3 (code review 3 L3): everything of the room's objects that stands in the room, not what
## floats over a pedestal: the computers, the terminal, vending machines, pedestals, the way up, the
## canteen's counter and the NPCs, for the wall pieces (room_view.a_hangings). `ready()`: built for
## the room the sim is in.
func a_standing() -> Array:
	var out: Array = []
	var floating := {}
	for f in _floating:
		floating[f[0]] = true
	for sp in _sprites:
		if is_instance_valid(sp) and sp.visible and sp.texture != null and sp.get_parent() == sort_root and not floating.has(sp):
			out.append(sp)
	return out


func ready_for(room: RoomLayout) -> bool:
	return sim != null and _room == room and _version == sim.objects_version


## The picture path of sprite key `key` (theme.json props, or a computer's other face beside it).
func _a_rel(key: String) -> String:
	var props: Dictionary = pack.meta.get("props", {})
	if props.has(key):
		return _look_rel(str(props[key]))
	if "@" in key:
		var base := str(props.get(key.get_slice("@", 0), ""))
		if not base.is_empty():
			return _look_rel(base.get_basename() + "-" + key.get_slice("@", 1).replace("_", "-") + "." + base.get_extension())
	return ""


## v0.13 an item icon with eyes (theme.json `blink`) joins the blinkers.
func _add_blinker(s: Sprite2D, p) -> void:
	var rel: String = p.item.visual.get("sprite", "") if p.item != null else ""
	if not rel.is_empty() and pack.meta.get("blink", {}).has(rel):
		var wide := int(_blink_wide.get(Vector2i(p.pos), -1))
		_blinkers.append([s, rel, p.pos, Blink.salt(int(p.pos.x), int(p.pos.y)), wide if wide <= sim.tick + Blink.WIDE else -1])


## v0.5: a shop item's icon: the item's own sprite, a weapon's skin, or the pickup's sprite.
func _shop_icon(p) -> Texture2D:
	if p.item == null:
		return _t("uptime" if p.note == "heal" else "firewall")
	var rel: String = p.item.visual.get("sprite", "")
	return pack.texture(rel) if not rel.is_empty() else _item_icon(p.item)


func _vending_key(p) -> String:
	if p.text <= 0:
		return "vending_empty"
	return "vending_coffee" if int(p.pos.x) % 3 == 0 else "vending_snack"


func _npc_tex(id: String) -> Texture2D:
	var key := "npc:" + id
	if not _tex.has(key):
		var rel: String = pack.meta.get("npcs", {}).get(id, "")
		_tex[key] = pack.texture(rel) if not rel.is_empty() else null
	return _tex[key]


## v0.10 the canteen host's stage on floor `floor_index` (0-based): 0 human (floors 1-4), 1 a
## tentacle under the apron (5-8), 2 extra eyes and words from the deep (9-12), 3 she chants (13 on).
static func kantine_stage(floor_index: int) -> int:
	if floor_index < 4:
		return 0
	if floor_index < 8:
		return 1
	if floor_index < 12:
		return 2
	return 3


## A weapon on a pedestal shows its projectile skin, or the theme's default shot.
func _item_icon(it: ItemDef) -> Texture2D:
	if it == null:
		return null
	var ps := it.projectile_sprite()
	var rel: String = ps.get("skin", "") if not ps.is_empty() else ""
	if rel.is_empty() or ps.get("fits", []).has("laser") and not ps.get("fits", []).has("bullet"):
		rel = pack.meta["projectileDefaults"]["bullet"]
	return pack.texture(rel)


func _computer_key(kind: int) -> String:
	# Lore phase 2: a band may bring its own computer kinds (the R&D floor's test rigs).
	var list: Array = computer_sprites
	if sim != null and sim.band.has("computer_sprites"):
		list = sim.band["computer_sprites"]
	return str(list[kind]) if kind >= 0 and kind < list.size() else "screen"


func _animate() -> void:
	if sim == null:
		return
	# Lore phase 2: the vents rattle (the tell) and open (the gust); the tethers redraw.
	for vv in _vents:
		var vsp: Sprite2D = vv[0]
		if not is_instance_valid(vsp):
			continue
		var st := sim.vent_state(vv[1])
		var vkey := "vent_on" if st == 2 else "vent"
		if _t(vkey) != null and vsp.texture != _t(vkey):
			vsp.texture = _t(vkey)
		vsp.position = vv[2] + (Vector2(1 if sim.tick % 4 < 2 else -1, 0) if st == 1 else Vector2.ZERO)
	_burrowing = false
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0 and sim.enemies.mv_state[e] == EnemyPool.MV_BURROW:
			_burrowing = true
			break
	if not sim.tether_pairs.is_empty() or _tethers_drawn or not _vents.is_empty() or _burrowing \
			or (sim.floor_mode and sim.floor != null and sim.floor.room(sim.room_id).kind == "boss"):
		queue_redraw()
	# v0.3: a suspicious monitor minimises the moment the player comes near ("nothing to see").
	sus_events.clear()
	for s in _sus:
		var sp: Sprite2D = s[0]
		var k: int = s[1]
		if not is_instance_valid(sp) or _hidden.has(Vector3i(sim.floor_index, sim.room_index, k)) or k >= sim.room.obstacles.size():
			continue
		var c := Vector2(sim.room.obstacles[k].get_center())
		if c.distance_to(sim.player_pos) <= SUS_REACH and _t("sus_hidden") != null:
			_hidden[Vector3i(sim.floor_index, sim.room_index, k)] = true
			sp.texture = _t("sus_hidden")
			sus_events.append(c)
			for cp in _computers:
				if cp[0] == sp:
					cp[2] = "sus_hidden"
	_react_computers()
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
	var near_use = sim.interactable_near() if sim.floor_mode else null
	for u in _uses:
		var s: Sprite2D = u[0]
		var key: String = u[2] + ("_lit" if u[1] == near_use and not u[1].opened else "")
		if is_instance_valid(s) and _t(key) != null and s.texture != _t(key):
			s.texture = _t(key)
	for s in _npcs:
		if is_instance_valid(s) and s.hframes > 1:
			s.frame = 0 if (sim.tick / 30) % 4 != 3 else 2
	if _terminal != null and is_instance_valid(_terminal):
		var near := terminal_near()
		var key := _terminal_key + ("_lit" if near else "")
		if _t(key) != null and _terminal.texture != _t(key):
			_terminal.texture = _t(key)
	# v0.13 eyes on pickups: a blink now and then, wide at an explosion nearby.
	for b in _blinkers:
		var s: Sprite2D = b[0]
		if not is_instance_valid(s):
			continue
		b[4] = Blink.startle(sim.ev_explosions, b[2], sim.tick, int(b[4]))
		_blink_wide[Vector2i(b[2])] = b[4]
		var look := Blink.look(sim.tick, int(b[3]), int(b[4]))
		var tex: Texture2D = _look_tex(b[1], look) if not look.is_empty() else null
		if tex == null:
			tex = pack.texture(b[1])
		if s.texture != tex:
			s.texture = tex


## v0.12 a computer that takes a hit flashes white and shakes a pixel; below two thirds of its
## hit points its screen cracks (<key>_hit1), below one third it cracks through (<key>_hit2).
## Read from the room's screen_hp (the Core keeps it); visual only.
func _react_computers() -> void:
	var full := CoreSim.SCREEN_HP * (sim.quirk("screen_hp") if sim.floor_mode else 1.0)
	for cp in _computers:
		var sp: Sprite2D = cp[0]
		var k: int = cp[1]
		if not is_instance_valid(sp):
			continue
		var id := Vector3i(sim.floor_index, sim.room_index, k)
		var hp: float = sim.room.screen_hp.get(k, full)
		if hp < float(_hp_seen.get(id, full)) - 0.001:
			_hit_tick[id] = sim.tick
		_hp_seen[id] = hp
		var frac := hp / maxf(full, 0.001)
		var key: String = cp[2]
		var want := key + ("_hit2" if frac <= 0.34 else "_hit1" if frac <= 0.67 else "")
		# Lore phase 2: a test rig charging its pulse shows its bright coil (the tell).
		if sim.pulse_charging.has(k) and _t(key + "_charge") != null:
			want = key + "_charge"
		if _t(want) != null and sp.texture != _t(want):
			sp.texture = _t(want)
		var since: int = sim.tick - int(_hit_tick.get(id, -1000))
		sp.modulate = Color(2.2, 2.2, 2.2) if since < FLASH_TICKS else Color.WHITE
		var base: Vector2 = cp[3]
		sp.position = base + (Vector2(1 if since % 2 == 0 else -1, 0) if since < SHAKE_TICKS else Vector2.ZERO)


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


## Lore phase 2: whether tethers were drawn last frame (one more redraw clears them).
var _tethers_drawn := false
## Lore phase 3: someone is under the carpet this frame (Nyarlathotep's crawl).
var _burrowing := false
## Lore phase 3 review round: the projector's slide shown last (it stays when the boss is freed).
var _slide := 0


## Lore phase 2: the red tape between two tied colleagues (De Synergie), at waist height: a dark
## edge and a bright core, so it reads on any floor.
func _draw() -> void:
	_tethers_drawn = false
	if sim == null:
		return
	# Round 3: Rack 0 stays in its hall, switched off; in the ending's cinematic it is all there is.
	# (drawn after the court, so the god's mass stays behind his vessel)
	if cinematic:
		# (sprites made after the cinematic began, the pedestals and the way up the room-clear
		# brings, are hidden as well, and come back with the rest)
		for sp in _sprites:
			if is_instance_valid(sp) and sp.visible:
				sp.set_meta("cin_vis", true)
				sp.visible = false
		if drain_t >= 0.0 and not _god_sized():
			_azathoth_mass()
		_husk()
		return
	_hall_light()
	_husk()
	# The vents' strips, faint, while they rattle and gust (where the push will go).
	for vv in _vents:
		var st := sim.vent_state(vv[1])
		if st == 0:
			continue
		var z: Rect2 = sim.vent_zone(vv[1])
		var r := Rect2(GameView.to_screen(z.position), z.size * GameView.SCALE)
		draw_rect(r, Color("#C9B2FF", 0.05 if st == 1 else 0.08))
		draw_rect(r, Color("#C9B2FF", 0.18 if st == 1 else 0.3), false, 1.0)
		# Review of #136 ("clearer vent wind"): while it rattles, chevrons pointing the way it will
		# blow; while it gusts, bright wind streaks racing along the strip. Fixed lanes, no RNG.
		var d: Vector2 = CoreSim.VENT_DIRS[int(vv[1][1]) % 4]
		var across := Vector2(-d.y, d.x)
		var length: float = maxf(r.size.x, r.size.y)
		var width: float = minf(r.size.x, r.size.y)
		var start := GameView.to_screen(vv[1][0])
		if st == 1:
			for k in 3:
				var c := start + d * (14.0 + k * 22.0 + float(sim.tick % 20) * 0.4)
				var tip := c + d * 4.0
				draw_polyline(PackedVector2Array([tip - d * 5.0 + across * 5.0, tip, tip - d * 5.0 - across * 5.0]), Color("#E9DDFF", 0.7), 2.0)
		else:
			for lane in 4:
				var off := (float(lane) - 1.5) / 1.5 * (width / 2.0 - 3.0)
				var phase := fmod(float(sim.tick) * 3.0 + lane * 23.0, length)
				var p0 := start + across * off + d * phase
				draw_line(p0, p0 + d * 12.0, Color("#F4ECFF", 0.85), 1.0)
				draw_line(p0 - d * 8.0, p0 - d * 2.0, Color("#C9B2FF", 0.5), 1.0)
		_tethers_drawn = true
	# Lore phase 3 review round: the hall's projector screen on the back wall with the current
	# mask's slide (props projector, projector_<phase>), and the stage lip along the bottom wall.
	var arena_d := _arena()
	if arena_d.get("stage", false):
		var scr := _t("projector")
		if scr != null:
			# On the back wall at the left (the boss bar covers the middle, the petty-cash slip the right).
			var top := GameView.to_screen(Vector2(sim.room.screen.size.x * 0.14, sim.room.inner.position.y))
			# Hung on the back wall, under the HUD band (its foot a little onto the wall's foot).
			var at := Vector2(top.x - scr.get_width() / 2.0, maxf(top.y - scr.get_height() + 14.0, 19.0)).floor()
			draw_texture(scr, at)
			# The slide of the mask he shows (arena pass 2: it changes with the mask, after the
			# crawl, not at the bow); after he is freed, the last one stays up.
			var slide := _t("projector_%d" % _slide)
			if slide != null:
				draw_texture(slide, at)
		var lip := _t("stage_lip")
		var lh := int(arena_d.get("lip", 0))
		if lip != null and lh > 0:
			var y := GameView.to_screen(Vector2(0, sim.room.inner.end.y - lh)).y - lip.get_height() / 2.0
			var x := GameView.to_screen(Vector2(sim.room.inner.position.x, 0)).x
			var x_end := GameView.to_screen(Vector2(sim.room.inner.end.x, 0)).x
			var gap0 := -1.0
			var gap1 := -1.0
			if sim.room.door_mask & 4:
				var cx := GameView.to_screen(Vector2(sim.room.screen.size.x / 2.0, 0)).x
				gap0 = cx - (RoomLayout.DOOR_WIDTH / 2.0 + 40.0) * GameView.SCALE
				gap1 = cx + (RoomLayout.DOOR_WIDTH / 2.0 + 40.0) * GameView.SCALE
			# Exact tiles: clipped at the right wall and at the gap's edges.
			while x < x_end:
				var w := minf(lip.get_width(), x_end - x)
				var a0 := x
				var a1 := x + w
				if gap0 >= 0.0 and a1 > gap0 and a0 < gap1:
					if a0 < gap0:
						draw_texture_rect_region(lip, Rect2(Vector2(a0, y).floor(), Vector2(gap0 - a0, lip.get_height())), Rect2(0, 0, gap0 - a0, lip.get_height()))
					if a1 > gap1:
						draw_texture_rect_region(lip, Rect2(Vector2(gap1, y).floor(), Vector2(a1 - gap1, lip.get_height())), Rect2(gap1 - a0, 0, a1 - gap1, lip.get_height()))
				else:
					draw_texture_rect_region(lip, Rect2(Vector2(a0, y).floor(), Vector2(w, lip.get_height())), Rect2(0, 0, w, lip.get_height()))
				x += lip.get_width()
	# Lore phase 3: the boss's audience (an `audience` boss: Nyarlathotep's town hall): seated
	# colleagues seen from behind along the bottom wall, every head turned after the boss, also
	# after its bulge under the carpet (props.audience: 3 colleagues x 3 heads, left/centre/right).
	var aud := _t("audience")
	if aud != null and sim.floor_mode and sim.floor != null and sim.floor.room(sim.room_id).kind == "boss":
		# The floor's boss decides whether the hall has an audience; it stays after he is freed,
		# heads to the middle.
		var bt: int = sim.floor.boss_type
		var has_aud: bool = bt >= 0 and bt < pack.enemy_defs().size() and bool(pack.enemy_defs()[bt].get("audience", false))
		var boss_x := GameView.SIZE.x / 2.0
		for e in sim.enemies.count:
			if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2 and pack.enemy_defs()[sim.enemies.type[e]].get("audience", false):
				boss_x = GameView.to_screen(sim.enemies.pos[e]).x
				break
		if has_aud:
			var cw := aud.get_width() / 3
			var ch := aud.get_height() / 3
			var seats := 13
			var x0 := (GameView.SIZE.x - seats * cw) / 2.0
			var foot := GameView.to_screen(Vector2(0, sim.room.inner.end.y)).y + 16.0
			for k in seats:
				var cx := x0 + k * cw + cw / 2.0
				# No seat inside the furniture along the bottom wall.
				var blocked := false
				var lip_y := sim.room.inner.end.y - int(_arena().get("lip", -1000))
				for o in sim.room.obstacles:
					# (the stage lip itself is in front of the seats, not under them)
					if o.position.y == lip_y:
						continue
					var orc := GameView.rect(Rect2(o))
					if orc.end.y > foot - ch and orc.position.x < cx + cw / 2.0 and orc.end.x > cx - cw / 2.0:
						blocked = true
						break
				if blocked:
					continue
				var col := 0 if boss_x < cx - 24.0 else (2 if boss_x > cx + 24.0 else 1)
				var row := (k * 7 + 1) % 3
				# Arena pass 2: the audience reacts (props.audience_react: hand up, panic, cheer,
				# an empty seat), each seat a little out of step with its neighbours.
				var react := _seat_reaction(k)
				var rx := _t("audience_react")
				if react >= 0 and rx != null:
					draw_texture_rect_region(rx, Rect2(Vector2(cx - cw / 2.0, foot - ch).floor(), Vector2(cw, ch)),
						Rect2(react * cw, row * ch, cw, ch))
					continue
				draw_texture_rect_region(aud, Rect2(Vector2(cx - cw / 2.0, foot - ch).floor(), Vector2(cw, ch)),
					Rect2(col * cw, row * ch, cw, ch))
			_tethers_drawn = true
	# Lore phase 3: the crawl under the carpet: the bulge moving (frames 1-2), then swelling before
	# it rises or erupts (frames 3-4): props/nyarl-bulge.png (or a plain shape without it).
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0 or sim.enemies.mv_state[e] != EnemyPool.MV_BURROW:
			continue
		var def: Dictionary = pack.enemy_defs()[sim.enemies.type[e]]
		var a_i := int(sim.enemies.mv_attack[e])
		var at: Dictionary = def["attacks"][a_i] if a_i < def["attacks"].size() else {}
		var swelling: bool = sim.enemies.mv_t[e] <= float(at.get("swell", 0.0))
		var c := GameView.to_screen(sim.enemies.pos[e])
		# Review of phase 3 ("the bulge disappears into the floor"): a light ring round it, and
		# while it swells a pulsing wider one and specks of carpet: the tell reads on the dark floor.
		var pulse := 0.5 + 0.5 * sin(float(sim.tick) * 0.6)
		# Arena pass 2: on whole pixels (PixelDraw), the eruption's reach a dithered danger area.
		if GameView.style_a:
			# Style A: drawn rings (game/stylea/fx.gd), the eruption's reach a soft fill in a bold
			# ring; the pulse steps, it does not fade. An enemy's danger: the enemy pink.
			StyleFx.ring(self, c + Vector2(0, 4), 14.0, StyleFx.DANGER, 0.6, 2, 0.6)
			if swelling:
				StyleFx.ring(self, c + Vector2(0, 4), 18.0 + (6.0 if pulse > 0.5 else 2.0), StyleFx.DANGER, 1.0, 2, 0.6)
				var a_reach := float(at.get("radius", 0.0)) * GameView.SCALE
				if a_reach > 0.0:
					StyleFx.disc(self, c + Vector2(0, 4), a_reach - 1.0, StyleFx.DANGER, 2 if pulse > 0.5 else 1)
					StyleFx.ring(self, c + Vector2(0, 4), a_reach, StyleFx.DANGER, 1.0, 3)
		else:
			PixelDraw.ring(self, c + Vector2(0, 4), 14.0, Color("#E9DDFF", 0.55), 1, 8)
		if swelling:
			if not GameView.style_a:
				PixelDraw.ring(self, c + Vector2(0, 4), 18.0 + 6.0 * pulse, Color("#F4ECFF", 0.5 + 0.4 * pulse), 2)
			# Review of phase 3: the reach of the eruption, as a ripple in the carpet, so stepping
			# off the bulge means stepping out of this ring.
			var reach := float(at.get("radius", 0.0)) * GameView.SCALE
			if reach > 0.0 and not GameView.style_a:
				PixelDraw.dither_disc(self, c + Vector2(0, 4), reach, Color("#E9DDFF", 0.4 + 0.25 * pulse))
				PixelDraw.ring(self, c + Vector2(0, 4), reach, Color("#E9DDFF", 0.5 + 0.4 * pulse), 2, 0, Color("#14121C", 0.6))
			for k in 6:
				var a := TAU * k / 6.0 + float(sim.tick) * 0.15
				if GameView.style_a:
					StyleFx.chip(self, c + Vector2(cos(a), sin(a) * 0.5) * (16.0 + 4.0 * pulse), Color("#D9B0FF"), 0.5)
					continue
				draw_rect(Rect2(c + Vector2(cos(a), sin(a) * 0.5) * (16.0 + 4.0 * pulse) - Vector2(1, 1), Vector2(2, 2)), Color("#C9B2FF", 0.8))
		var tex := _t("bulge")
		if tex != null:
			var fw := tex.get_width() / 4
			var f := (2 + (sim.tick / 6) % 2) if swelling else (sim.tick / 8) % 2
			draw_texture_rect_region(tex, Rect2(c - Vector2(fw / 2.0, tex.get_height() / 2.0), Vector2(fw, tex.get_height())),
				Rect2(f * fw, 0, fw, tex.get_height()))
		else:
			var r := 10.0 + (3.0 * sin(sim.tick * 0.5) if swelling else 0.0)
			draw_circle(c, r + 2.0, Color("#14121C", 0.6))
			draw_circle(c, r, Color("#6B3FD8", 0.7))
		_tethers_drawn = true
	# Lore phase 3: a guard (Self-Managing Teams) shows: a thin gold line from every volunteer to
	# the boss, and a ring round the boss while it takes less.
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0 or sim.enemies.rank[e] != 2 or sim.enemies.taken_mult[e] >= 0.99:
			continue
		var gdef: Dictionary = pack.enemy_defs()[sim.enemies.type[e]]
		if not gdef.get("pattern", null) is Dictionary or not gdef["pattern"].has("guarded"):
			continue
		var bp := GameView.to_screen(sim.enemies.pos[e]) + Vector2(0, -24)
		# Azathoth round 3: the pipers' lullaby is a dotted lilac line (the attack lanes are the
		# alert colour; the two never read alike); Nyarlathotep's volunteers keep the gold one.
		var lull: bool = gdef.get("blind", false)
		var gc := Color("#C9B2FF", 0.8) if lull else Color("#E9C46A", 0.85)
		for o in sim.enemies.count:
			if o != e and sim.enemies.alive[o] != 0 and sim.enemies.summoned[o] != 0:
				var vp := GameView.to_screen(sim.enemies.pos[o]) + Vector2(0, -16)
				if lull:
					var n := int(vp.distance_to(bp) / 6.0)
					for k in n:
						if (k + sim.tick / 6) % 2 == 0:
							draw_rect(Rect2(vp.lerp(bp, float(k) / maxf(n, 1)).floor(), Vector2(2, 2)), gc)
				else:
					draw_line(vp, bp, Color("#14121C", 0.6), 3.0)
					draw_line(vp, bp, gc, 1.0)
		# The guard: a dashed pixel ring with a dark edge (less damage while it shows).
		PixelDraw.ring(self, bp + Vector2(0, 10), 26.0, gc, 2, 10, Color("#14121C", 0.6))
		_tethers_drawn = true
	for pr in sim.tether_pairs:
		var a: int = sim.enemies.slot_of(int(pr[0]))
		var b: int = sim.enemies.slot_of(int(pr[1]))
		if a < 0 or b < 0:
			continue
		var pa := GameView.to_screen(sim.enemies.pos[a]) + Vector2(0, -16)
		var pb := GameView.to_screen(sim.enemies.pos[b]) + Vector2(0, -16)
		var sag := Vector2(0, 2)
		var mid := (pa + pb) / 2.0 + sag
		# A taut ribbon as wide as it hurts: an ink edge, the red tape, a light stripe.
		draw_polyline(PackedVector2Array([pa, mid, pb]), Color("#14121C"), 5.0)
		draw_polyline(PackedVector2Array([pa, mid, pb]), Color("#E5484D"), 3.0)
		draw_polyline(PackedVector2Array([pa + Vector2(0, -1), mid + Vector2(0, -1), pb + Vector2(0, -1)]), Color("#FF9AA0"), 1.0)
		_tethers_drawn = true


## Lore phase 3 review round: the floor boss's `arena` when this is its room, else {}.
func _arena() -> Dictionary:
	if sim == null or not sim.floor_mode or sim.floor == null or sim.floor.room(sim.room_id).kind != "boss":
		return {}
	var bt: int = sim.floor.boss_type
	if bt < 0 or bt >= pack.enemy_defs().size():
		return {}
	var a = pack.enemy_defs()[bt].get("arena", null)
	return a if a is Dictionary else {}


## Arena pass 2: the hall's boss this frame (its slot, or -1 when he is freed or elsewhere), and
## the mask he shows (`_slide`: it changes as he crawls, or at once for a `reveal` phase, like the
## sprite in main.gd), and when he was freed (`_hall_freed`: the tick, -1 while he stands).
var _hall_boss := -1
var _hall_seen := false
var _hall_freed := -1
const PHASE_LIGHT := ["#8DFFB8", "#FFD36A", "#FF9F6E", "#6AE8FF", "#B98CFF"]


func _hall_track() -> void:
	_hall_boss = -1
	if _arena().is_empty():
		_hall_seen = false
		_hall_freed = -1
		return
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
			_hall_boss = e
			break
	if _hall_boss < 0:
		# Freed: now (the cheer plays) or on an earlier visit (the room is cleared: only the empty
		# seats of those who fled are left).
		if _hall_freed < 0:
			_hall_freed = sim.tick if _hall_seen else sim.tick - 60 * 60
		return
	_hall_seen = true
	_hall_freed = -1
	var e := _hall_boss
	var def: Dictionary = pack.enemy_defs()[sim.enemies.type[e]]
	var phases: Array = def.get("pattern", {}).get("phases", []) if def.get("pattern", null) is Dictionary else []
	var cur := int(sim.enemies.pat_phase[e])
	var ph: Dictionary = phases[clampi(cur, 0, phases.size() - 1)] if not phases.is_empty() else {}
	if sim.enemies.mv_state[e] == EnemyPool.MV_BURROW or ph.get("reveal", false) or cur < _slide:
		_slide = cur


## Arena pass 2: the stage lights, in the colour of the mask he shows: a pool on each of his
## three stage spots and a brighter one following him; they flicker while he bows into a new
## phase; unmasked, the hall goes dark round them; once he is freed, plain white work light.
func _hall_light() -> void:
	_hall_track()
	_court()
	if not _arena().get("stage", false):
		return
	var pool := _t("stage_light")
	var inner := Rect2(sim.room.inner)
	var col := Color(PHASE_LIGHT[clampi(_slide, 0, PHASE_LIGHT.size() - 1)])
	if _hall_boss < 0:
		col = Color("#F4ECFF")
	var e := _hall_boss
	var bowing: bool = e >= 0 and sim.enemies.mv_state[e] == EnemyPool.MV_PHASE
	if e >= 0 and _slide >= PHASE_LIGHT.size() - 1:
		draw_rect(Rect2(GameView.to_screen(inner.position), inner.size * GameView.SCALE), Color("#07040E", 0.55))
	# (only the pools flicker at the bow, not the whole hall)
	if pool == null or (bowing and (sim.tick / 4) % 2 == 0):
		_hall_mantle()
		return
	for fx in [0.18, 0.5, 0.82]:
		var c := GameView.to_screen(Vector2(inner.position.x + inner.size.x * fx, inner.position.y + inner.size.y * 0.28 + 20.0))
		draw_texture(pool, (c - pool.get_size() / 2.0).floor(), Color(col, 0.75))
	if e >= 0 and sim.enemies.mv_state[e] != EnemyPool.MV_BURROW:
		var f := GameView.to_screen(sim.enemies.pos[e]) + Vector2(0, 8)
		draw_texture(pool, (f - pool.get_size() / 2.0).floor(), Color(col, 1.0))
	_hall_mantle()


## Arena pass 2: unmasked, a starfield mantle spreads behind him (props.nyarl_mantle, 4 frames):
## his outline is no longer a man in a suit.
func _hall_mantle() -> void:
	var e := _hall_boss
	var tex := _t("nyarl_mantle")
	if e < 0 or tex == null or _slide < PHASE_LIGHT.size() - 1 or sim.enemies.mv_state[e] == EnemyPool.MV_BURROW:
		return
	var fw := tex.get_width() / 4
	var f := (sim.tick / 7) % 4
	var foot := GameView.to_screen(sim.enemies.pos[e]) + Vector2(0, 9)
	draw_texture_rect_region(tex, Rect2(Vector2(foot.x - fw / 2.0, foot.y - tex.get_height()).floor(), Vector2(fw, tex.get_height())),
		Rect2(f * fw, 0, fw, tex.get_height()))


## Arena pass 2: seat `k`'s reaction (a column of props.audience_react), or -1 for the plain look
## after him: a hand up while he rallies or opens the floor, panic once he unmasks, and after he
## is freed some cheer and some have fled (an empty seat).
func _seat_reaction(k: int) -> int:
	var beat := ((sim.tick + k * 5) / 9) % 2
	if _hall_boss < 0:
		if _hall_freed < 0:
			return -1
		if (k * 5 + 2) % 3 == 0:
			return 6
		# (cheer: arms up, then a wave; the clapping frame read as grief at game scale)
		return (4 if beat == 0 else 0) if sim.tick - _hall_freed < 60 * 8 else -1
	var e := _hall_boss
	if _slide >= PHASE_LIGHT.size() - 1 or (sim.enemies.mv_state[e] == EnemyPool.MV_PHASE and int(sim.enemies.pat_phase[e]) >= PHASE_LIGHT.size() - 1):
		return 2 + beat
	var st := int(sim.enemies.mv_state[e])
	if st == EnemyPool.MV_NONE or st == EnemyPool.MV_PHASE or st == EnemyPool.MV_BURROW:
		return -1
	var def: Dictionary = pack.enemy_defs()[sim.enemies.type[e]]
	var a := int(sim.enemies.mv_attack[e])
	var at: Dictionary = def["attacks"][a] if a < def["attacks"].size() else {}
	if at.get("kind", "") == "rally" or at.get("form", "") == "audience":
		# Every other seat raises a hand (the Q&A's askers, the rally's cheerleaders).
		return beat if k % 2 == 0 else -1
	return -1



## Lore phase 4 (docs/plans/lore-q3.md §6.3): Azathoth's court on the floor: each piper's pool of
## light (a dither where shots are drowned), the dashboard tiles orbiting it, the spot it last
## heard (a pixel ripple, bigger when it just heard you), and after it falls the power switch
## with the hold's progress.
var _heard_flash := 0
## main.gd PLAYER_FEET: the player's feet, screen pixels below its position.
const RETICLE_FEET := 21.0
func _court() -> void:
	# Lore redesign (§22): the god himself behind his burst vessel, under everything else (lore
	# round 3: a boss with `god` data is drawn at his own size by game/god_view.gd).
	if not _god_sized():
		_azathoth_mass()
	for o in sim.enemies.count:
		if sim.enemies.alive[o] == 0:
			continue
		var pr := float(pack.enemy_defs()[sim.enemies.type[o]].get("pool", 0.0))
		if pr > 0.0:
			var c := GameView.to_screen(sim.enemies.pos[o]) + Vector2(0, 4)
			PixelDraw.dither_disc(self, c, pr * GameView.SCALE, Color("#FFE7A8", 0.16))
			PixelDraw.ring(self, c, pr * GameView.SCALE, Color("#FFE7A8", 0.45), 1, 12)
	# Lore redesign (§22): once the rack has burst the tiles are his mindless amorphous dancers.
	var tiles := sim.tile_rects()
	var tt := _t("azathoth_dancers") if _god_phase() >= 1 and _t("azathoth_dancers") != null else _t("kpi_tile")
	# (lore round 3: his dancers are drawn with him by game/god_view.gd)
	if _god_phase() >= 1 and _god_sized():
		tiles = []
	for r in tiles:
		var sr := Rect2(GameView.to_screen(r.position), r.size * GameView.SCALE)
		if tt != null:
			var fw := tt.get_width() / 4
			var f := (sim.tick / (8 if _god_phase() >= 1 else 20) + int(sr.position.x) / 7) % 4
			var at := (sr.get_center() - Vector2(fw, tt.get_height()) / 2.0).floor()
			draw_texture_rect_region(tt, Rect2(at, Vector2(fw, tt.get_height())), Rect2(f * fw, 0, fw, tt.get_height()))
		else:
			draw_rect(sr, Color("#1B1630"))
			draw_rect(sr, Color("#6AE8FF"), false, 1.0)
	var blind_up := false
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0 and pack.enemy_defs()[sim.enemies.type[e]].get("blind", false):
			blind_up = true
			break
	if not sim.ev_heard.is_empty():
		_heard_flash = 24
	if blind_up:
		# Round 3: the heard spot as a clear pixel reticle on the floor (an ink-edged ring, four
		# ticks and a dot, breathing), and a double ripple each time it hears you.
		# (at the feet where the shot was fired: the player's position plus its feet offset)
		var hc := (GameView.to_screen(sim.heard_pos) + Vector2(0, RETICLE_FEET)).round()
		if _heard_flash > 0:
			_heard_flash -= 1
			var f := (24 - _heard_flash) / 24.0
			PixelDraw.ring(self, hc, 8.0 + f * 16.0, Color("#F4ECFF", 1.0 - f), 1)
			PixelDraw.ring(self, hc, 4.0 + f * 12.0, Color("#C9B2FF", (1.0 - f) * 0.8), 1)
		var pulse := 0.65 + 0.35 * sin(float(sim.tick) * 0.15)
		# (round 3 of Azathoth: bigger and bolder, white on an ink edge)
		var rc := Color("#FFFFFF", 0.75 + 0.25 * pulse)
		var ink := Color("#14121C", 0.9)
		PixelDraw.ring(self, hc, 10.0, rc, 2, 0, ink)
		for tk in [Rect2(12, 0, 5, 1), Rect2(-16, 0, 5, 1), Rect2(0, 12, 1, 5), Rect2(0, -16, 1, 5)]:
			var r: Rect2 = Rect2(hc + tk.position, tk.size)
			draw_rect(r.grow(1.0), ink)
			draw_rect(r, rc)
		draw_rect(Rect2(hc - Vector2(1, 1), Vector2(3, 3)), ink)
		draw_rect(Rect2(hc, Vector2.ONE), rc)
	if sim.finale_on:
		var sw := _t("power_switch")
		var fc := GameView.to_screen(sim.finale_pos)
		if sw != null:
			var fw2 := sw.get_width() / 2
			draw_texture_rect_region(sw, Rect2((fc - Vector2(fw2 / 2.0, sw.get_height())).floor(), Vector2(fw2, sw.get_height())), Rect2(0, 0, fw2, sw.get_height()))
		var fin: Dictionary = pack.enemy_defs()[sim.floor.boss_type].get("finale", {}) if sim.floor != null and sim.floor.boss_type >= 0 else {}
		var hold := float(fin.get("hold", 3.0))
		var done := clampf(1.0 - sim.finale_left / maxf(hold, 0.01), 0.0, 1.0)
		var bw := 30.0
		draw_rect(Rect2(fc + Vector2(-bw / 2.0 - 1, 4), Vector2(bw + 2, 5)), Color("#14121C"))
		draw_rect(Rect2(fc + Vector2(-bw / 2.0, 5), Vector2(bw * done, 3)), Color("#F4ECFF"))
		PixelDraw.ring(self, fc + Vector2(0, -8), float(fin.get("reach", 48.0)) * GameView.SCALE, Color("#F4ECFF", 0.4), 1, 10)


## Lore phase 4 improvement round: the quarter 3 ending hides the room's objects (pedestals, the
## way up, notes) and restores what was shown when it ends.
var cinematic := false
func set_cinematic(on: bool) -> void:
	if on == cinematic:
		return
	cinematic = on
	queue_redraw()
	for sp in _sprites:
		if not is_instance_valid(sp):
			continue
		if on:
			sp.set_meta("cin_vis", sp.visible)
			sp.visible = false
		else:
			sp.visible = bool(sp.get_meta("cin_vis", true))



var _husk_room := -1
var _husk_alive := false
var _husk_t := -1
## Ticks the freed animation of a boss lasts (EnemyAnim's glitch, daze and walk-off, about 1.8 s).
const HUSK_WAIT := 110
## main.gd FEET: a colleague's sprite stands that many screen pixels below its position.
const HUSK_FEET := 18.0


## Round 3: a boss with a `finale` stays where it stood once freed (Rack 0, switched off): its walk
## strip's first frame, dark, on its spawn spot, in its own hall.
func _husk() -> void:
	if sim.floor == null or not sim.floor_mode or sim.floor.room(sim.room_id).kind != "boss" or sim.floor.boss_type < 0:
		return
	var def: Dictionary = pack.enemy_defs()[sim.floor.boss_type]
	if not def.get("finale", null) is Dictionary or not def.get("spawn", null) is Array:
		return
	if _husk_room != sim.room_id:
		_husk_room = sim.room_id
		_husk_alive = false
		_husk_t = -1
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2:
			_husk_alive = true
			_husk_t = -1
			return
	if not (sim.finale_on or sim.floor.room(sim.room_id).cleared or cinematic):
		return
	# Round 4: freed here and now, the husk waits until the boss's own freed animation is over
	# (no two Racks at once); on a later visit it is simply there.
	if _husk_alive and not cinematic:
		if _husk_t < 0:
			_husk_t = sim.tick
		if sim.tick - _husk_t < HUSK_WAIT:
			return
	# Lore round 3 (agy's review: "the shattered rack magically reassembles"): while a god-sized boss
	# lingers, freed, only the rack's shards stand (its last phase sheet's first cell); it is whole
	# again only once he has drained back into it at the power-off.
	# (art pass: from the power-off the whole rack stands, dim, as the thing he is pulled into;
	# it lights for a moment as the last of him goes in)
	if _god_sized() and sim.finale_on and drain_t < 0.0 and not cinematic:
		var ps: Array = def.get("anim", {}).get("phase_sheets", [])
		var cell: Array = def.get("anim", {}).get("cell", [96, 112])
		if not ps.is_empty() and ResourceLoader.exists(pack.dir + str(ps[ps.size() - 1].get("sheet", ""))):
			var sh := pack.texture(str(ps[ps.size() - 1]["sheet"]))
			var cw := float(cell[0])
			var chh := float(cell[1])
			var ft := GameView.to_screen(Vector2(def["spawn"][0], def["spawn"][1])) + Vector2(0, HUSK_FEET)
			draw_texture_rect_region(sh, Rect2(Vector2(ft.x - cw / 2.0, ft.y - chh).floor(), Vector2(cw, chh)), Rect2(0, 0, cw, chh), Color(0.8, 0.78, 0.86, 1.0))
			return
	# (round 3: the scarred husk when the theme has it, else the walk strip's first frame)
	var husk := _t("azathoth_husk")
	var rel := str(def.get("sprite", ""))
	if husk == null and (rel.is_empty() or not ResourceLoader.exists(pack.dir + rel)):
		return
	var tex: Texture2D = husk if husk != null else pack.texture(rel)
	var fw := tex.get_width() if husk != null else tex.get_width() / maxi(int(def.get("frames", 4)), 1)
	# (art pass: for a moment as it closes on him, the rack shows at full light: a snap)
	var snap := _god_sized() and drain_t >= DRAIN_TIME * HUSK_AT and drain_t < DRAIN_TIME * HUSK_AT + 0.16
	# (the feet where main.gd stands a colleague's sprite: its position plus FEET screen pixels)
	var foot := GameView.to_screen(Vector2(def["spawn"][0], def["spawn"][1])) + Vector2(0, HUSK_FEET)
	draw_texture_rect_region(tex, Rect2(Vector2(foot.x - fw / 2.0, foot.y - tex.get_height()).floor(), Vector2(fw, tex.get_height())),
		Rect2(0, 0, fw, tex.get_height()), (Color(0.75, 0.72, 0.8, 1.0) if husk != null else Color(0.42, 0.40, 0.48, 1.0)) if (not cinematic or drain_t >= 0.0) and not snap else Color(1, 1, 1, 1))
	# (in the ending it is on again: lit, with one green status light)
	if cinematic and drain_t < 0.0:
		# (round 5: a 4 px lamp with a soft glow round it, blinking slowly)
		var led := Vector2(foot.x - 2.0, foot.y - tex.get_height() * 0.55).floor()
		# (art pass: on the wall clock: the sim stands still in the ending, so on its tick the lamp
		# never blinked, and was dark for the whole ending on an odd half second)
		var on := (Time.get_ticks_msec() / 500) % 2 == 0
		if on:
			draw_rect(Rect2(led - Vector2(3, 3), Vector2(10, 10)), Color("#6BFF8E", 0.18))
			draw_rect(Rect2(led - Vector2(2, 2), Vector2(8, 8)), Color("#6BFF8E", 0.3))
		draw_rect(Rect2(led - Vector2.ONE, Vector2(6, 6)), Color("#14121C"))
		draw_rect(Rect2(led, Vector2(4, 4)), Color("#8DFFAA") if on else Color("#2F8F4A"))



## Lore redesign (§22): the phase the blind god's boss shows (0 the possessed rack, 1 burst, 2 the
## migration), -1 when none stands; it changes at the phase's roar, with the rack bursting.
var _god_seen_phase := -1
var _god_burst_t := -1
func _god_phase() -> int:
	for e in sim.enemies.count:
		if sim.enemies.alive[e] != 0 and sim.enemies.rank[e] == 2 and pack.enemy_defs()[sim.enemies.type[e]].get("blind", false):
			return int(sim.enemies.pat_phase[e])
	return -1


## The god behind his burst vessel: props.azathoth_mass (4 frames, bubbling) round the rack's feet,
## growing out of it over the first second after the burst; the burst's puff (props.azathoth_burst,
## 3 frames) over the rack at that moment.
const MASS_FOOT := Vector2(160, 150)
func _azathoth_mass() -> void:
	var ph := _god_phase()
	var e := -1
	for k in sim.enemies.count:
		if sim.enemies.alive[k] != 0 and sim.enemies.rank[k] == 2 and pack.enemy_defs()[sim.enemies.type[k]].get("blind", false):
			e = k
	var foot := Vector2.ZERO
	if e >= 0:
		if ph >= 1 and _god_seen_phase < 1:
			_god_burst_t = sim.tick
		_god_seen_phase = ph
		if ph < 1:
			return
		foot = GameView.to_screen(sim.enemies.pos[e]) + Vector2(0, HUSK_FEET)
	else:
		# Round 3: freed, the god lingers behind his vessel while the switch waits, and drains back
		# into it when the power is cut (drain_t: set by main.gd at the power-off).
		var def := _blind_boss_def()
		if def.is_empty():
			return
		if drain_t < 0.0 and not sim.finale_on:
			_god_seen_phase = -1
			return
		# (the lingering god needs the burst to have happened; the drain always shows)
		if drain_t < 0.0 and _god_seen_phase < 1:
			return
		foot = GameView.to_screen(Vector2(def["spawn"][0], def["spawn"][1])) + Vector2(0, HUSK_FEET)
	if drain_t >= 0.0:
		var dr := _t("azathoth_drain")
		if dr != null:
			var dw := dr.get_width() / 4
			var df := clampi(int(drain_t / DRAIN_TIME * 4.0), 0, 3)
			draw_texture_rect_region(dr, Rect2((foot - MASS_FOOT).floor(), Vector2(dw, dr.get_height())), Rect2(df * dw, 0, dw, dr.get_height()))
		return
	var mass := _t("azathoth_mass")
	# (it seeps out over the first second: fading in at full size, whole pixels, no shimmer)
	var a := clampf(float(sim.tick - _god_burst_t) / 60.0, 0.0, 1.0) if _god_burst_t >= 0 and e >= 0 else 1.0
	if mass != null:
		var fw := mass.get_width() / 4
		var f := (sim.tick / 9) % 4
		draw_texture_rect_region(mass, Rect2((foot - MASS_FOOT).floor(), Vector2(fw, mass.get_height())), Rect2(f * fw, 0, fw, mass.get_height()), Color(1, 1, 1, a))
	var burst := _t("azathoth_burst")
	if e >= 0 and burst != null and _god_burst_t >= 0 and sim.tick - _god_burst_t < 36:
		var bw := burst.get_width() / 3
		var bf := clampi((sim.tick - _god_burst_t) / 12, 0, 2)
		draw_texture_rect_region(burst, Rect2((foot - Vector2(bw / 2.0, burst.get_height() * 0.85)).floor(), Vector2(bw, burst.get_height())),
			Rect2(bf * bw, 0, bw, burst.get_height()))


## Round 3: the drain's clock (-1: none), advanced by main.gd from the power-off.
var drain_t := -1.0
const DRAIN_TIME := 2.0
## Art pass: the share of the drain at which the last of him is in and the rack lights.
const HUSK_AT := 0.8


## Lore round 3: the floor's boss is drawn at his own size by game/god_view.gd (data `god`).
func _god_sized() -> bool:
	return sim.floor != null and sim.floor_mode and sim.floor.boss_type >= 0 and pack.enemy_defs()[sim.floor.boss_type].get("god", null) is Dictionary


func _blind_boss_def() -> Dictionary:
	if sim.floor == null or not sim.floor_mode or sim.floor.boss_type < 0:
		return {}
	var d: Dictionary = pack.enemy_defs()[sim.floor.boss_type]
	return d if d.get("blind", false) and d.get("spawn", null) is Array else {}