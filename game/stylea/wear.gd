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
##   baked    figures whose own sheet draws the piece (Mike's headset): not drawn again
##   nudge    figure id -> facing -> [dx, dy]: where one hero's head or hand asks for it
##   sheet    true: no cells but one picture per hero (<key>-<figure id>.png) laid out as
##            the figure's own sheet and drawn over the same frame (what recolours the figure
##            itself: shoes, a shirt; the build makes it from the figure's sheet)
## The order of the keys is the order they are drawn in. Everything is in buffer pixels and is
## divided by GameView.A_K here: the positions land on whole buffer pixels.

## Where the pictures are, under the look's folder. Not `wear/` itself: a picture at
## stylea/wear/<key>.png would replace the game's own strip of that path (ThemePack.texture),
## which a Senior form still wears, and a strip has ten frames of one facing.
const DIR := "wear/pieces/"
const ROWS := ["s", "d", "u"]
## A hand's anchor lies at most HAND_LOW pixels under the chest's; one that lies lower is taken
## to hang at HAND_REST.
const HAND_LOW := 14.0
const HAND_REST := 8.0

var pack: ThemePack
var _defs := {}
var _order: Array = []
var _tex := {}
## Columns of a figure's sheet in which nothing is worn (the hero lies on the floor).
var _bare: Array = []
var _back: Node2D = null
var _front: Node2D = null
var _host: Sprite2D = null


## The look's worn items, or null when the look has none.
static func open(theme: ThemePack) -> StyleWear:
	var d: Dictionary = theme.style_json("wear.json")
	var pieces: Dictionary = d.get("pieces", {})
	if pieces.is_empty():
		return null
	var w := StyleWear.new()
	w.pack = theme
	w._bare = d.get("bare_columns", [])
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


static func _point(anchors: Dictionary, name, row: String, col: int, foot := Vector2.ZERO) -> Variant:
	if name is Array:
		var sum := Vector2.ZERO
		for n in name:
			var p = _point(anchors, n, row, col, foot)
			if p == null:
				return null
			sum += p
		return (sum / maxf(float(name.size()), 1.0)).floor()
	# ("foot": the figure's foot point itself, the same in every frame: a board under the soles)
	if str(name) == "foot":
		return foot
	var z: Dictionary = anchors.get(str(name), {})
	var pts: Array = z.get(row, [])
	if col < 0 or col >= pts.size():
		return null
	var p := Vector2(float(pts[col][0]), float(pts[col][1]))
	# A hand that was read off a shoe (a frame where the build found no hand): no hand hangs
	# lower than HAND_LOW under the chest, so the piece stays at the hip and not on the floor.
	if str(name).ends_with("_hand"):
		var chest: Array = anchors.get("torso", {}).get(row, [])
		if col < chest.size() and p.y - float(chest[col][1]) > HAND_LOW:
			p.y = float(chest[col][1]) + HAND_REST
	return p


## What a figure wears in one frame: per piece {key, texture, region, offset, flip, behind}, in
## drawing order. `fig`: the figure's entry of figures.json; `row` "s", "d" or "u"; `col` the
## column of its sheet; `left`: mirrored; `worn`: the wear keys shown now (main.gd `_worn_now`);
## `lifts`: theme.json `wear_lift`. Regions and offsets are in layout units, relative to the
## figure's foot point (a Sprite2D that is not centred, at the figure's position).
func pieces(fig: Dictionary, fid: String, row: String, col: int, left: bool, worn: Dictionary, lifts := {}) -> Array:
	var out: Array = []
	if _bare.has(col):
		return out
	var anchors: Dictionary = fig.get("anchors", {})
	var foot := Vector2(float(fig["foot"][0]), float(fig["foot"][1]))
	var fcell := Vector2(float(fig["cell"][0]), float(fig["cell"][1]))
	var ri := maxi(ROWS.find(row), 0)
	for key in _order:
		if not worn.has(key):
			continue
		var def: Dictionary = _defs[key]
		if (def.get("baked", []) as Array).has(fid):
			continue
		var over: Dictionary = def.get("at", {}).get(str(col), {})
		if (over.get("hide", def.get("hide", [])) as Array).has(row):
			continue
		var behind: bool = (over.get("behind", def.get("behind", [])) as Array).has(row)
		if bool(def.get("sheet", false)):
			# The figure's own frame in other colours: the same cell, the same place.
			var st := _texture(DIR + "%s-%s.png" % [key, fid])
			if st == null:
				continue
			var x0 := -(fcell.x - foot.x) if left else -foot.x
			out.append({"key": key, "texture": st, "behind": behind, "flip": left,
				"region": Rect2(Vector2(col * fcell.x, ri * fcell.y) / GameView.A_K, fcell / GameView.A_K),
				"offset": Vector2(x0, -foot.y) / GameView.A_K})
			continue
		var p = _point(anchors, over.get("anchor", def.get("anchor", def.get("zone", ""))), row, col, foot)
		if p == null:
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
		var at: Vector2 = p - foot + Vector2(float(nudge[0]), float(nudge[1])) - origin
		var lift: Array = lifts.get(key, [])
		if lift.size() == 2 and worn.has(str(lift[0])):
			at.y -= roundf(float(lift[1]) * GameView.A_K)
		# (mirrored: the figure turns about its foot point, pixel for pixel as StyleFigures.show)
		if left:
			at.x = -at.x - cell.x
		out.append({"key": key, "texture": t, "behind": behind, "flip": left,
			"region": Rect2(Vector2(ri * cell.x, float(over.get("row", 0)) * cell.y) / GameView.A_K, cell / GameView.A_K),
			"offset": at / GameView.A_K})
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
	for p in list:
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
	for i in range(nb, _back.get_child_count()):
		(_back.get_child(i) as Sprite2D).visible = false
	for i in range(nf, _front.get_child_count()):
		(_front.get_child(i) as Sprite2D).visible = false
	_back.visible = true
	_front.visible = true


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
