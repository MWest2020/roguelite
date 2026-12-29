class_name StyleShots
extends RefCounted
## Style A's shots and their trails (docs/reference/style-a.md §3, §5; the pictures and the table
## `stylea/shots.json` are written by art/stylea/things/fx.py).
##
## A style A shot is drawn once per direction by the art build (sixteen pictures, each with its
## own closed rim and its light from the top left), so nothing is turned here: a shot is one
## quad of its sheet, on the buffer's pixels (GameView.snap), alpha 0 or 1.
## Behind every shot a trail: a broken, stepped streak of its hue from a sheet of its own
## (16 directions x 4 rows: short and long, each in two phases that alternate), laid under the
## shots at the shot's own position, so shot and trail never part by a pixel and the trail never
## covers a shot's face. A young or slow shot has the short one, a shot that stands still none.
## Cheap: MultiMeshes, one per (row, direction) of a sheet that is in use, made when first needed.
## View only: reads the Core's pools, draws no random thing.

## A sheet of `cols` x `rows` equal frames drawn with MultiMeshes.
class Layer extends Node2D:
	var tex: Texture2D
	var frame := 0
	var cols := 1
	var rows := 1
	var capacity := 0
	var _mm: Array[MultiMesh] = []
	var _counts := PackedInt32Array()

	func setup(t: Texture2D, frame_px: int, cols_: int, rows_: int, cap: int) -> void:
		tex = t
		frame = frame_px
		cols = cols_
		rows = rows_
		capacity = cap
		_mm.resize(cols * rows)
		_counts.resize(cols * rows)
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	func _make(k: int) -> MultiMesh:
		# (a frame's pixels are the buffer's: 3/4 of a layout unit each)
		var s := float(frame) / GameView.A_K
		var u0 := float(k % cols) / cols
		var u1 := float(k % cols + 1) / cols
		var v0 := float(k / cols) / rows
		var v1 := float(k / cols + 1) / rows
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = PackedVector2Array([Vector2(-s / 2, -s / 2), Vector2(s / 2, -s / 2), Vector2(s / 2, s / 2), Vector2(-s / 2, s / 2)])
		arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(u0, v0), Vector2(u1, v0), Vector2(u1, v1), Vector2(u0, v1)])
		arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
		var quad := ArrayMesh.new()
		quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_2D
		mm.mesh = quad
		mm.instance_count = capacity
		mm.visible_instance_count = 0
		var mmi := MultiMeshInstance2D.new()
		mmi.multimesh = mm
		mmi.texture = tex
		mmi.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(mmi)
		_mm[k] = mm
		return mm

	func begin() -> void:
		_counts.fill(0)

	## One frame at layout position `pos` (already on the buffer's grid), `scale_` a whole number.
	func put(pos: Vector2, col: int, row: int = 0, scale_: int = 1) -> void:
		var k := row * cols + col
		var n := _counts[k]
		if n >= capacity:
			return
		var mm := _mm[k]
		if mm == null:
			mm = _make(k)
		mm.set_instance_transform_2d(n, Transform2D(0.0, Vector2(scale_, scale_), 0.0, pos))
		_counts[k] = n + 1

	func finish() -> void:
		for k in _mm.size():
			if _mm[k] != null:
				_mm[k].visible_instance_count = _counts[k]


## Seconds a shot flies before it has a trail.
const TRAIL_FROM := 0.05
## World units a second: under the first no trail, under the second the short one.
const TRAIL_MIN_SPEED := 24.0
const TRAIL_LONG_SPEED := 64.0
## The hand below the body's middle (layout units) and how long a shot takes to rise from it.
const HAND := 6.0
const HAND_TIME := 0.16
## Ticks a trail's phase is held.
const PHASE_TICKS := 4

var pack: ThemePack
var table := {}
## The player's shots and their trails (under the figures), the enemy's (over them).
var player_root := Node2D.new()
var enemy_root := Node2D.new()
var _p_trails := Node2D.new()
var _p_faces := Node2D.new()
var _e_trails := Node2D.new()
var _e_faces := Node2D.new()
var _layers := {}
var _all: Array[Layer] = []
## The player's skin in use: its key (main.gd's), its sheet (null: the game draws it), its trail.
var _p_key := ""
var _p_face: Layer
var _p_trail: Layer
var _p_reach := 24.0
## Per enemy-shot drawing layer of the game (main.gd `_eshot_layers`): [face, trail, reach] or null.
var _e_looks: Array = []
var _palette := PackedColorArray()


static func open(p: ThemePack) -> StyleShots:
	var doc := p.style_json("shots.json")
	if doc.get("shots", {}).is_empty():
		return null
	var out := StyleShots.new()
	out.pack = p
	out.table = doc
	out.player_root.name = "StyleShotsPlayer"
	out.enemy_root.name = "StyleShotsEnemy"
	out.player_root.add_child(out._p_trails)
	out.player_root.add_child(out._p_faces)
	out.enemy_root.add_child(out._e_trails)
	out.enemy_root.add_child(out._e_faces)
	return out


func has(rel: String) -> bool:
	return table["shots"].has(rel)


func _sheet(rel: String, frame: int, cols: int, rows: int, cap: int, under: Node2D, tint := Color.WHITE) -> Layer:
	var key := "%s|%s|%d" % [rel, tint.to_html(), under.get_instance_id()]
	if _layers.has(key):
		return _layers[key]
	var tex: Texture2D = pack.texture(rel)
	if tint != Color.WHITE and tex != null:
		tex = _tinted(tex, tint)
	var l := Layer.new()
	l.setup(tex, frame, cols, rows, cap)
	under.add_child(l)
	_layers[key] = l
	_all.append(l)
	return l


func _trail_of(entry: Dictionary, cap: int, under: Node2D) -> Layer:
	var rel := str(entry.get("trail", ""))
	var t: Dictionary = table.get("trails", {}).get(rel, {})
	if rel.is_empty() or t.is_empty():
		return null
	return _sheet(rel, int(t["frame"]), SpriteAtlas.FRAMES, int(t.get("rows", 4)), cap, under)


## A build's tint on the default skin (an item's `projectileTint`): every colour but the cyan of
## the rim and the glow is multiplied by it and sent back to the palette (no 97th colour, and no
## dither from the screen pass).
func _tinted(tex: Texture2D, tint: Color) -> Texture2D:
	if _palette.is_empty():
		var pt: Texture2D = pack.texture("palette.png")
		var pimg: Image = pt.get_image() if pt != null else null
		if pimg != null:
			for x in pimg.get_width():
				_palette.append(pimg.get_pixel(x, 0))
	var img := tex.get_image()
	img.convert(Image.FORMAT_RGBA8)
	var keep := [Color("#2DE2C4").to_rgba32(), Color("#12A5B0").to_rgba32(), Color("#0C5F6B").to_rgba32()]
	var map := {}
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			if c.a < 0.5:
				continue
			var k := c.to_rgba32()
			if not map.has(k):
				var want := c if keep.has(k) else Color(c.r * tint.r, c.g * tint.g, c.b * tint.b)
				var best := want
				var best_d := 1e9
				for p in _palette:
					var d := (p.r - want.r) * (p.r - want.r) + (p.g - want.g) * (p.g - want.g) + (p.b - want.b) * (p.b - want.b)
					if d < best_d:
						best_d = d
						best = p
				map[k] = best
			img.set_pixel(x, y, map[k])
	return ImageTexture.create_from_image(img)


## The enemy's looks: `rels[k]` is the shot picture of the game's drawing layer k ("" unknown).
func set_enemy_looks(rels: Array) -> void:
	_e_looks.clear()
	for rel in rels:
		var e: Dictionary = table["shots"].get(str(rel), {})
		if e.is_empty():
			_e_looks.append(null)
			continue
		var face := _sheet(str(e["atlas"]), int(e["frame"]), int(e["cols"]), 1, EnemyShotPool.MAX, _e_faces)
		_e_looks.append([face, _trail_of(e, EnemyShotPool.MAX, _e_trails), float(e.get("reach", 24.0))])


## The player's skin: `rel` its picture, `tint` the build's. True when style A draws the shot
## itself (false: the game's own layer draws it, style A only its trail).
func player_skin(key: String, rel: String, tint: Color) -> bool:
	if key != _p_key:
		_p_key = key
		var e: Dictionary = table["shots"].get(rel, {})
		_p_face = null
		if not e.is_empty():
			_p_face = _sheet(str(e["atlas"]), int(e["frame"]), int(e["cols"]), 1, ProjectileManager.MAX_ACTIVE, _p_faces, tint)
		# (a skin the look does not have yet still gets the player's trail)
		var te: Dictionary = e if not e.is_empty() else table["shots"].get("projectiles/default.png", {})
		_p_trail = _trail_of(te, ProjectileManager.MAX_ACTIVE, _p_trails)
		_p_reach = float(te.get("reach", 24.0))
	return _p_face != null


func begin() -> void:
	for l in _all:
		l.begin()


func finish() -> void:
	for l in _all:
		l.finish()


## The trail's row for a shot `age` seconds old at `speed` world units a second, -1 for none.
## `reach`: buffer pixels the long trail reaches behind the shot. A trail is never longer than
## the way the shot has flown (it would run back through the one who threw it): none until the
## short one fits, the short one until the long one fits.
static func _row(age: float, speed: float, reach: float, i: int, tick: int) -> int:
	if age < TRAIL_FROM or speed < TRAIL_MIN_SPEED:
		return -1
	var flown := age * speed * GameView.SCALE * GameView.A_K
	if flown < reach * 0.6:
		return -1
	var phase := ((tick / PHASE_TICKS) + i) & 1
	return (2 if flown >= reach + 4.0 and speed >= TRAIL_LONG_SPEED else 0) + phase


## One of the player's shots at layout position `at`: its face (when style A has the skin) and,
## with `trail`, its streak along `dir`.
func player(at: Vector2, dir: Vector2, frame: int, scale_: int, age: float, speed: float, i: int, tick: int, trail: bool) -> void:
	# A shot leaves the hand, not the chest: the Core fires from the body's middle, the picture
	# starts HAND layout units lower and joins its true line within HAND_TIME (view only).
	if age < HAND_TIME:
		at.y += HAND * (1.0 - age / HAND_TIME)
	var p := GameView.snap(at)
	if _p_face != null:
		_p_face.put(p, frame % _p_face.cols, 0, scale_)
	if trail and _p_trail != null:
		var row := _row(age, speed, _p_reach, i, tick)
		if row >= 0:
			_p_trail.put(p, SpriteAtlas.frame_for(dir), row, scale_)


## One enemy shot of the game's drawing layer `look`. False when style A has no picture for it
## (the game draws it).
func enemy(look: int, at: Vector2, vel: Vector2, age: float, i: int, tick: int) -> bool:
	if look < 0 or look >= _e_looks.size() or _e_looks[look] == null:
		return false
	var e: Array = _e_looks[look]
	var p := GameView.snap(at)
	var col := SpriteAtlas.frame_for(vel)
	var face: Layer = e[0]
	face.put(p, col % face.cols)
	if e[1] != null:
		var row := _row(age, vel.length(), e[2], i, tick)
		if row >= 0:
			(e[1] as Layer).put(p, col, row)
	return true
