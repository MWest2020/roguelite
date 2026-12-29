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
## The order of the keys is the order they are drawn in. Everything is in buffer pixels and is
## divided by GameView.A_K here: the positions land on whole buffer pixels.

## Where the pictures are, under the look's folder. Not `wear/` itself: a picture at
## stylea/wear/<key>.png would replace the game's own strip of that path (ThemePack.texture),
## which a Senior form still wears, and a strip has ten frames of one facing.
const DIR := "wear/pieces/"
const ROWS := ["s", "d", "u"]
## A hand's anchor lies at most HAND_LOW pixels under the chest's; one that lies lower is taken
## to hang at HAND_REST (_anchors_of).
const HAND_LOW := 14.0
const HAND_REST := 8.0
## The side walk's hands: the root mean square distance (pixels) between the read points and
## their smooth swing above which the hand is held still.
const SWING_MISS := 2.5
const HAND_APART := 3.0

var pack: ThemePack
var _defs := {}
var _order: Array = []
var _tex := {}
## Columns of a figure's sheet in which nothing is worn (the hero lies on the floor).
var _bare: Array = []
## Per figure id, its anchors with the hands put right (_anchors_of).
var _fixed := {}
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


## A figure's anchors as the pieces use them: the sheet's own (figures.json), with the hands put
## right where the sheet's reading of them cannot be trusted.
## - A hand that was read off a shoe (a frame where the build found no hand): no hand hangs lower
##   than HAND_LOW under the chest, so it is taken to hang at HAND_REST.
## - The side row's walk: the far hand is hidden behind the body in half the frames and the read
##   points hop. An arm swings once per walk cycle, so each hand's path over the walk's columns
##   is replaced by its mean and first harmonic (the smooth swing that fits the read points
##   best): a held piece swings with the arm and never jumps.
func _anchors_of(fig: Dictionary, fid: String) -> Dictionary:
	if _fixed.has(fid):
		return _fixed[fid]
	var src: Dictionary = fig.get("anchors", {})
	var out: Dictionary = src.duplicate(true)
	var still := {}
	for hand in ["left_hand", "right_hand"]:
		for row in ROWS:
			var pts: Array = out.get(hand, {}).get(row, [])
			var chest: Array = src.get("torso", {}).get(row, [])
			for c in mini(pts.size(), chest.size()):
				if float(pts[c][1]) - float(chest[c][1]) > HAND_LOW:
					pts[c] = [pts[c][0], float(chest[c][1]) + HAND_REST]
		var side: Array = out.get(hand, {}).get("s", [])
		var walk: Array = fig.get("clips_s", fig.get("clips", {})).get("walk", [])
		var chest_s: Array = src.get("torso", {}).get("s", [])
		var n := walk.size()
		if n < 4 or side.is_empty() or chest_s.is_empty():
			continue
		# (relative to the chest, so the body's bob stays in)
		var mean := Vector2.ZERO
		var a := Vector2.ZERO
		var b := Vector2.ZERO
		for k in n:
			var c := int(walk[k])
			var rel := Vector2(float(side[c][0]) - float(chest_s[c][0]), float(side[c][1]) - float(chest_s[c][1]))
			mean += rel / n
			a += rel * cos(TAU * k / n) * 2.0 / n
			b += rel * sin(TAU * k / n) * 2.0 / n
		# (where the read points lie far from any smooth swing, the hand is not swinging but
		# was read off two different things, a hand and what it holds: it is held at the mean)
		var miss := 0.0
		for k in n:
			var c := int(walk[k])
			var rel := Vector2(float(side[c][0]) - float(chest_s[c][0]), float(side[c][1]) - float(chest_s[c][1]))
			miss += (rel - (mean + a * cos(TAU * k / n) + b * sin(TAU * k / n))).length_squared() / n
		if miss > SWING_MISS * SWING_MISS:
			a = Vector2.ZERO
			b = Vector2.ZERO
			still[hand] = mean
		for k in n:
			var c := int(walk[k])
			var rel := mean + a * cos(TAU * k / n) + b * sin(TAU * k / n)
			side[c] = [roundf(float(chest_s[c][0]) + rel.x), roundf(float(chest_s[c][1]) + rel.y)]
	# Two hands held still at nearly the same place would lay their pieces on each other: the
	# far (left) hand goes HAND_APART pixels forward, the near one as far back.
	if still.size() == 2 and absf(still["left_hand"].x - still["right_hand"].x) < 2.0 * HAND_APART:
		for c in fig.get("clips_s", fig.get("clips", {})).get("walk", []):
			out["left_hand"]["s"][int(c)][0] += HAND_APART
			out["right_hand"]["s"][int(c)][0] -= HAND_APART
	_fixed[fid] = out
	return out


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
	for key in _order:
		if not worn.has(key):
			continue
		var def: Dictionary = _defs[key]
		if (def.get("baked", []) as Array).has(fid):
			continue
		var over: Dictionary = def.get("at", {}).get(str(col), {})
		if bool(def.get("sheet", false)):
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
		var layers: Array = [over]
		if not over.has("row"):
			layers.append_array(def.get("also", []))
		for layer in layers:
			if (layer.get("hide", def.get("hide", [])) as Array).has(row):
				continue
			var p = _point(anchors, layer.get("anchor", def.get("anchor", def.get("zone", ""))), row, col, foot, steady)
			if p == null:
				continue
			var at := Vector2(p.x - foot.x + float(nudge[0]) - origin.x, p.y - foot.y + float(nudge[1]) - origin.y - lift)
			if steady:
				at.x = foot.x - 1.0 - p.x - float(nudge[0]) - origin.x
			elif left:
				# (the figure turns about its foot point, pixel for pixel as StyleFigures.show)
				at.x = -at.x - cell.x
			out.append({"key": key, "texture": t, "flip": left and not steady,
				"behind": (layer.get("behind", def.get("behind", [])) as Array).has(row),
				"region": Rect2(Vector2(ri * cell.x, float(layer.get("row", 0)) * cell.y) / GameView.A_K, cell / GameView.A_K),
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
