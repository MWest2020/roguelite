class_name StyleWear
extends RefCounted
## Style A's worn items (docs/reference/style-a.md §6; Mark, 17 Dec 2026: "Items that are
## wearables should show on the character"). The game's own look has a strip per piece drawn on
## one facing; a style A hero has three facings and sixteen frames, so a piece here is ONE small
## picture per facing (themes/<theme>/stylea/wear/pieces/<key>.png: cells s, d, u side by side) that is
## laid on an anchor of the figure (stylea/figures.json `anchors`: zone -> facing -> a point per
## column), so a hat follows the head's bob and a held thing the hand, frame by frame.
##
## stylea/wear.json (art/stylea/wear/build.py writes it), per wear key:
##   zone     the game's zone (theme.json `wear_zones`; which piece of a zone shows is decided by
##            WearZones before this class sees the keys), "" for what has none
##   anchor   the figure's anchor the piece sits on (default: the zone); two names in a list:
##            the middle of the two; "foot": the figure's foot point, the same in every frame
##   cell     [w, h] of one cell (buffer pixels)
##   origin   [x, y]: the point of a cell that lies on the anchor
##   behind   facings in which it is drawn behind the figure
##   hide     facings in which it is not drawn (a tie from behind)
##   at       column -> {row, anchor, behind, hide}: what differs in that column of the figure's
##            sheet (a weapon carried on the shoulder is in the hands in the strike's columns;
##            `row` is a second or third row of cells in the picture)
##   also     [{row, anchor, behind, hide}]: more rows of cells drawn with the piece (not in a
##            column that `at` gives its own row): the strap over the chest of a pack
##   baked    figures whose own sheet draws the piece (Mike's headset): not drawn again
##   nudge    figure id -> facing -> [dx, dy]: where one hero's head or hand asks for it
##   sheet    true: no cells but one picture per hero (<key>-<figure id>.png) laid out as
##            the figure's own sheet and drawn over the same frame (what recolours the figure
##            itself: shoes, a shirt; the build makes it from the figure's sheet)
##   sheet_for  figure ids for which the piece is such a sheet picture and not its cells (dark
##            glasses on a hero who wears glasses: his own lenses darkened, not a second pair)
##   slot, rank  the cap across zones (phase 1c, both reviewers: "too many items on one torso").
##            The game's WearZones shows one piece per zone; pieces of different zones still
##            meet on the same part of the body. Of the pieces (and `also` rows) of one slot
##            that would be drawn in a frame, only the one with the lowest rank is: slot "chest"
##            (what hangs from the neck, before a bandolier, before the strap of what is on the
##            back, before a stain), slot "back" (the back zone's piece, before a carried
##            keyboard, before wings, a tentacle, crystals). An `at` entry may give another slot
##            ("" when the keyboard is in the hands: the back is free again).
##   at.hands   true: the piece is in both hands in that column; what a hand holds is not drawn
## Beside `pieces`:
##   hands    figure id -> left_hand|right_hand -> row -> a point per column: the hands as the
##            pieces use them (art/stylea/wear/hands.py: the figure's own anchors, the wrong
##            ones put right by hand, frame by frame)
##   without  figure id -> zone -> picture: the figure's own sheet without what it has drawn in
##            that hand (Jonathan's paper cup), shown while a piece is held there
## The order of the keys is the order they are drawn in. Everything is in buffer pixels and is
## divided by GameView.A_K here: the positions land on whole buffer pixels.

## Where the pictures are, under the look's folder. Not `wear/` itself: a picture at
## stylea/wear/<key>.png would replace the game's own strip of that path (ThemePack.texture),
## which a Senior form still wears, and a strip has ten frames of one facing.
const DIR := "wear/pieces/"
const ROWS := ["s", "d", "u"]

var pack: ThemePack
var _defs := {}
var _order: Array = []
var _tex := {}
## Columns of a figure's sheet in which nothing is worn (the hero lies on the floor).
var _bare: Array = []
## Per figure id, its hands (wear.json `hands`) and its sheets without what a hand holds.
var _hands := {}
var _without := {}
## Per figure id, its anchors with those hands (_anchors_of).
var _fixed := {}
var _back: Node2D = null
var _front: Node2D = null
var _host: Sprite2D = null
var _held_front: Array = []


## The look's worn items, or null when the look has none.
static func open(theme: ThemePack) -> StyleWear:
	var d: Dictionary = theme.style_json("wear.json")
	var pieces: Dictionary = d.get("pieces", {})
	if pieces.is_empty():
		return null
	var w := StyleWear.new()
	w.pack = theme
	w._bare = d.get("bare_columns", [])
	w._hands = d.get("hands", {})
	w._without = d.get("without", {})
	for key in pieces:
		var def: Dictionary = pieces[key]
		if bool(def.get("sheet", false)) or theme.has_style(DIR + "%s.png" % key):
			w._defs[key] = def
			w._order.append(key)
	return w if not w._defs.is_empty() else null


func has(key: String) -> bool:
	return _defs.has(key)


func keys() -> Array:
	return _order


func _texture(rel: String) -> Texture2D:
	if not _tex.has(rel):
		_tex[rel] = pack.texture(rel) if pack.has_style(rel) else null
	return _tex[rel]


func _point(anchors: Dictionary, name, row: String, col: int, foot: Vector2, swap := false) -> Variant:
	if name is Array:
		var sum := Vector2.ZERO
		for n in name:
			var p = _point(anchors, n, row, col, foot, swap)
			if p == null:
				return null
			sum += p
		return (sum / maxf(float(name.size()), 1.0)).floor()
	var zone := str(name)
	# ("foot": the figure's foot point itself, the same in every frame: a board under the soles)
	if zone == "foot":
		return foot
	# (a figure that is mirrored in its front or back row: what its left hand held is now drawn
	# where the sheet's right hand is, so the piece stays in the same hand)
	if swap and zone.ends_with("_hand"):
		zone = "right_hand" if zone == "left_hand" else "left_hand"
	var z: Dictionary = anchors.get(zone, {})
	var pts: Array = z.get(row, [])
	if col < 0 or col >= pts.size():
		return null
	return Vector2(float(pts[col][0]), float(pts[col][1]))


## A figure's anchors as the pieces use them: the sheet's own (figures.json), the hands from
## wear.json `hands` (every frame looked at; phase 1b's smooth swing froze a held piece while
## the arm moved).
func _anchors_of(fig: Dictionary, fid: String) -> Dictionary:
	if _fixed.has(fid):
		return _fixed[fid]
	var out: Dictionary = (fig.get("anchors", {}) as Dictionary).duplicate()
	var hands: Dictionary = _hands.get(fid, {})
	for hand in hands:
		out[hand] = hands[hand]
	_fixed[fid] = out
	return out


## The layers of a piece in a column: what `at` gives there, then its `also` rows (not where
## `at` gives the piece another row of cells).
func _layers(def: Dictionary, col: int) -> Array:
	var over: Dictionary = def.get("at", {}).get(str(col), {})
	var layers: Array = [over]
	if not over.has("row"):
		layers.append_array(def.get("also", []))
	return layers


## A layer's slot of the cap across zones ("" when it has none).
func _slot(def: Dictionary, layer: Dictionary, i: int) -> String:
	return str(layer.get("slot", def.get("slot", "") if i == 0 else ""))


## The cap across zones: slot -> [rank, key, layer] of what is drawn there in this frame, and
## under "hands" the key of a piece that is in both hands. View only: the game's own rule
## (WearZones: one piece per zone) decided `worn` before.
func shown(fid: String, row: String, col: int, worn: Dictionary) -> Dictionary:
	var best := {}
	# The pieces themselves first, then their `also` rows: a piece that lost its slot shows no
	# strap either.
	for pass_no in 2:
		for key in _order:
			if not worn.has(key):
				continue
			var def: Dictionary = _defs[key]
			if (def.get("baked", []) as Array).has(fid) or _is_sheet(def, fid):
				continue
			var layers := _layers(def, col)
			if pass_no == 0 and bool(layers[0].get("hands", false)) and not (layers[0].get("hide", def.get("hide", [])) as Array).has(row):
				best["hands"] = [0, key, 0]
			if pass_no == 1 and _lost(best, def, layers, key):
				continue
			for i in layers.size():
				if (i == 0) != (pass_no == 0):
					continue
				var layer: Dictionary = layers[i]
				if (layer.get("hide", def.get("hide", [])) as Array).has(row):
					continue
				var slot := _slot(def, layer, i)
				if slot.is_empty():
					continue
				var rank := int(layer.get("rank", def.get("rank", 9)))
				if not best.has(slot) or rank < int(best[slot][0]):
					best[slot] = [rank, key, i]
	return best


## A piece whose own slot went to another piece in this frame.
func _lost(best: Dictionary, def: Dictionary, layers: Array, key: String) -> bool:
	var slot := _slot(def, layers[0], 0)
	return not slot.is_empty() and best.has(slot) and str(best[slot][1]) != key


func _is_sheet(def: Dictionary, fid: String) -> bool:
	return bool(def.get("sheet", false)) or (def.get("sheet_for", []) as Array).has(fid)


## What a figure wears in one frame: per piece {key, texture, region, offset, flip, behind}, in
## drawing order. `fig`: the figure's entry of figures.json; `row` "s", "d" or "u"; `col` the
## column of its sheet; `left`: mirrored; `worn`: the wear keys shown now (main.gd `_worn_now`);
## `lifts`: theme.json `wear_lift`. Regions and offsets are in layout units, relative to the
## figure's foot point (a Sprite2D that is not centred, at the figure's position).
func pieces(fig: Dictionary, fid: String, row: String, col: int, left: bool, worn: Dictionary, lifts := {}) -> Array:
	var out: Array = []
	if _bare.has(col):
		return out
	var anchors := _anchors_of(fig, fid)
	var foot := Vector2(float(fig["foot"][0]), float(fig["foot"][1]))
	var fcell := Vector2(float(fig["cell"][0]), float(fig["cell"][1]))
	var ri := maxi(ROWS.find(row), 0)
	# Mirrored from the side a piece turns with the figure. Mirrored from the front or from
	# behind it does not: the figure's mirror image there is the same pose with the arms
	# swapped, and a keyboard that changed shoulders or a mug that changed hands with every
	# turn of the walk would read as a glitch. The piece keeps its side of the screen and its
	# light from the top left; only its anchor goes to the mirrored place.
	var steady := left and row != "s"
	var best := shown(fid, row, col, worn)
	var both: String = str(best["hands"][1]) if best.has("hands") else ""
	var held := {}
	for key in _order:
		if not worn.has(key):
			continue
		var def: Dictionary = _defs[key]
		if (def.get("baked", []) as Array).has(fid):
			continue
		if _is_sheet(def, fid):
			if (def.get("hide", []) as Array).has(row):
				continue
			# The figure's own frame in other colours: the same cell, the same place.
			var st := _texture(DIR + "%s-%s.png" % [key, fid])
			if st == null:
				continue
			var x0 := -(fcell.x - foot.x) if left else -foot.x
			out.append({"key": key, "texture": st, "behind": false, "flip": left,
				"region": Rect2(Vector2(col * fcell.x, ri * fcell.y) / GameView.A_K, fcell / GameView.A_K),
				"offset": Vector2(x0, -foot.y) / GameView.A_K})
			continue
		# A picture drawn for this figure alone (<key>-<figure id>.png) goes first.
		var t := _texture(DIR + "%s-%s.png" % [key, fid])
		if t == null:
			t = _texture(DIR + "%s.png" % key)
		if t == null:
			continue
		var cell := Vector2(float(def["cell"][0]), float(def["cell"][1]))
		var origin := Vector2(float(def["origin"][0]), float(def["origin"][1]))
		var nudge: Array = def.get("nudge", {}).get(fid, {}).get(row, [0, 0])
		var lift := 0.0
		var lf: Array = lifts.get(key, [])
		if lf.size() == 2 and worn.has(str(lf[0])):
			lift = roundf(float(lf[1]) * GameView.A_K)
		# The piece itself, then what it has besides (`also`: a strap over the chest of what is
		# carried on the back), each a row of cells with its own anchor and depth.
		var layers := _layers(def, col)
		if _lost(best, def, layers, key):
			continue
		for i in layers.size():
			var layer: Dictionary = layers[i]
			if (layer.get("hide", def.get("hide", [])) as Array).has(row):
				continue
			# (the cap across zones: one piece per slot)
			var slot := _slot(def, layer, i)
			if not slot.is_empty() and best.has(slot) and (str(best[slot][1]) != key or int(best[slot][2]) != i):
				continue
			var name = layer.get("anchor", def.get("anchor", def.get("zone", "")))
			var in_hand: bool = name is String and str(name).ends_with("_hand")
			# (a piece in both hands: what one hand holds is put away for the blow)
			if in_hand and not both.is_empty() and both != key:
				continue
			var p = _point(anchors, name, row, col, foot, steady)
			if p == null:
				continue
			if in_hand or bool(layer.get("hands", false)):
				held[str(def.get("zone", ""))] = true
			var at := Vector2(p.x - foot.x + float(nudge[0]) - origin.x, p.y - foot.y + float(nudge[1]) - origin.y - lift)
			if steady:
				at.x = foot.x - 1.0 - p.x - float(nudge[0]) - origin.x
			elif left:
				# (the figure turns about its foot point, pixel for pixel as StyleFigures.show)
				at.x = -at.x - cell.x
			out.append({"key": key, "texture": t, "flip": left and not steady, "hand": in_hand or bool(layer.get("hands", false)),
				"behind": (layer.get("behind", def.get("behind", [])) as Array).has(row),
				"region": Rect2(Vector2(ri * cell.x, float(layer.get("row", 0)) * cell.y) / GameView.A_K, cell / GameView.A_K),
				"offset": at / GameView.A_K})
	# What the figure's own sheet draws in a hand that now holds a piece (Jonathan's cup): the
	# figure shows its sheet without it.
	var wo: Dictionary = _without.get(fid, {})
	for zone in wo:
		if held.has(zone):
			var bt := _texture(str(wo[zone]))
			if bt != null:
				out.append({"key": "", "body": bt})
	return out


## Draws the pieces on the hero's sprite: pooled sprites under two layers of their own (behind
## and in front of the figure), so the game's own wear sprites are never changed. The layers
## watch the host: when it stops showing a figure frame (the hero falls back to the game's own
## strips: a Senior form), they hide in the same frame, with nothing to restore.
func show(host: Sprite2D, list: Array) -> void:
	if _host != host or _back == null or not is_instance_valid(_back):
		_host = host
		_back = Layer.new()
		_back.name = "StyleWearBack"
		_back.show_behind_parent = true
		_front = Layer.new()
		_front.name = "StyleWearFront"
		for l in [_back, _front]:
			l.use_parent_material = true
			host.add_child(l)
	var nb := 0
	var nf := 0
	_held_front.clear()
	for p in list:
		# (the figure's own sheet without what a full hand held: same layout, so only the picture)
		if p.has("body"):
			host.texture = p["body"]
			continue
		var layer: Node2D = _back if p["behind"] else _front
		var i := nb if p["behind"] else nf
		if p["behind"]:
			nb += 1
		else:
			nf += 1
		var s: Sprite2D
		if i < layer.get_child_count():
			s = layer.get_child(i)
		else:
			s = Sprite2D.new()
			s.centered = false
			s.region_enabled = true
			# (the white frame of a hit is the host's material)
			s.use_parent_material = true
			layer.add_child(s)
		s.texture = p["texture"]
		s.region_rect = p["region"]
		s.offset = p["offset"]
		s.flip_h = p["flip"]
		s.visible = true
		if bool(p.get("hand", false)) and not p["behind"]:
			_held_front.append({"host": host, "texture": p["texture"], "region": p["region"], "offset": p["offset"], "flip": p["flip"]})
	for i in range(nb, _back.get_child_count()):
		(_back.get_child(i) as Sprite2D).visible = false
	for i in range(nf, _front.get_child_count()):
		(_front.get_child(i) as Sprite2D).visible = false
	_back.visible = true
	_front.visible = true


## What the hero holds in a hand in front of the body in this frame: per piece {host, texture,
## region, offset, flip} as its sprite has them (hitbox_view.gd draws these over its mark).
func held_now() -> Array:
	if _front == null or not is_instance_valid(_front) or not _front.visible:
		return []
	return _held_front


## Nothing worn shows (the hero left the figure sheet).
func clear() -> void:
	if _back != null and is_instance_valid(_back):
		_back.visible = false
		_front.visible = false


## A layer of worn pieces. It hides itself when its host no longer shows a figure frame.
class Layer:
	extends Node2D

	func _process(_dt: float) -> void:
		var host := get_parent() as Sprite2D
		if visible and (host == null or not host.region_enabled):
			visible = false
