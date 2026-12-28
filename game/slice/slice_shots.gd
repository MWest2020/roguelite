class_name SliceShots
extends Node2D
## The style slices' shots and effects (game/slice/style_slice.gd): the player's keycaps, the
## colleagues' tickets, the windup marks, hit sparks, the swing's arc and the sparks of a freed
## colleague. Drawn unshaded above the room, so a shot reads at any light; in style B a glow is
## added under each shot, in style A the theme's own pixel sprites are used as they are.
## Enemy shots differ by shape (AGENTS.md rule 8): one picture per Core shape.

var slice: StyleSlice
var _glow: Node2D
var _tex := {}
var _player_tex: Texture2D
## [position, velocity, colour, age, life, size]
var _bits: Array = []
## [position, angle, reach, arc, age]
var _arcs: Array = []
## enemy id -> [seconds left, seconds, kind, target]
var _tells := {}
var _spin := 0.0


func _ready() -> void:
	var m := CanvasItemMaterial.new()
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	material = m
	_glow = Node2D.new()
	var g := CanvasItemMaterial.new()
	g.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	g.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_glow.material = g
	_glow.show_behind_parent = true
	add_child(_glow)
	_glow.draw.connect(_draw_glow)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if slice.pixel else CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var pack := slice.pack
	if slice.pixel:
		var shots: Dictionary = pack.meta.get("enemyShots", {})
		for shape in EnemyShotPool.SHAPES:
			if shots.has(shape):
				_tex[shape] = pack.texture(str(shots[shape]["sprite"]))
		_player_tex = slice._tex("fx/key.png")
	else:
		for shape in EnemyShotPool.SHAPES:
			_tex[shape] = slice._tex("fx/%s.png" % StyleSlice.SHOT_NAMES[shape])
		_player_tex = slice._tex("fx/key.png")


func clear() -> void:
	_bits.clear()
	_arcs.clear()
	_tells.clear()


func tell(id: int, seconds: float, kind: String) -> void:
	_tells[id] = [seconds, seconds, kind, slice.sim.player_pos]


## A burst of small sparks at a screen point.
func puff(at: Vector2, color: Color, count: int) -> void:
	for k in count:
		# A fixed fan (nothing random to seed: the view draws no RNG).
		var a := TAU * (float(k) / count) + at.x * 0.37
		var v := Vector2(cos(a), sin(a) * 0.6 - 0.9) * (26.0 + 17.0 * (k % 3)) * slice.unit
		_bits.append([at, v, color, 0.0, 0.45 + 0.08 * (k % 4), (3.0 + (k % 2)) * slice.unit])


func follow(sim: CoreSim) -> void:
	var dt := CoreSim.DT
	_spin += dt
	for ev in sim.ev_hits:
		# (on the pixel grid a spark is a whole pixel block: one hit in four shows, or a stream of
		# hits paints a patch over a face)
		if slice.pixel and (slice.ticks + _bits.size()) % 4 != 0:
			continue
		var at := slice.px(ev[1]) + Vector2(0, -StyleSlice.SHOT_LIFT * slice.unit)
		for k in 4:
			var v := (slice.to_screen(Vector2(ev[2])).normalized().rotated((k - 1.5) * 0.7) * -70.0 + Vector2(0, -20)) * slice.unit
			_bits.append([at, v, Color("#A8F0FF"), 0.0, 0.22, 2.5 * slice.unit])
	for ev in sim.ev_swings:
		_arcs.append([slice.px(ev[0]) + Vector2(0, -30.0 * slice.unit), float(ev[1]), float(ev[2]), float(ev[3]), 0.0])
	var keep: Array = []
	for b in _bits:
		b[3] += dt
		if b[3] < b[4]:
			b[0] += b[1] * dt
			b[1] *= 0.92
			keep.append(b)
	_bits = keep
	keep = []
	for a in _arcs:
		a[4] += dt
		if a[4] < 0.16:
			keep.append(a)
	_arcs = keep
	for id in _tells.keys():
		_tells[id][0] -= dt
		if _tells[id][0] <= -0.1 or not slice._actors.has(id):
			_tells.erase(id)
	if not slice.pixel:
		_glow.queue_redraw()


func _draw_glow() -> void:
	if slice.pixel or slice.sim == null:
		return
	var sim := slice.sim
	var glow := slice._glow_tex
	var r := 26.0
	# (the player's own shots glow little: they must not hide a face or pass for a ticket)
	for i in sim.proj.count:
		_glow.draw_texture_rect(glow, Rect2(_shot_px(sim.proj.pos[i]) - Vector2(r, r) * 0.45, Vector2(r, r) * 0.9), false, Color(0.45, 0.9, 1.0, 0.3))
	for i in sim.eshots.count:
		if sim.eshots.dead[i] == 0:
			_glow.draw_texture_rect(glow, Rect2(_shot_px(sim.eshots.pos[i]) - Vector2(r, r), Vector2(r, r) * 2.0), false, Color(1.0, 0.2, 0.55, 0.6))
	for b in _bits:
		var k := 1.0 - float(b[3]) / float(b[4])
		var s := float(b[5]) * 3.0
		_glow.draw_texture_rect(glow, Rect2(Vector2(b[0]) - Vector2(s, s), Vector2(s, s) * 2.0), false, Color(b[2], k * 0.8))


## A shot flies at chest height: its place on the floor, lifted (StyleSlice.SHOT_LIFT).
func _shot_px(world: Vector2) -> Vector2:
	return slice.px(world) + Vector2(0, -StyleSlice.SHOT_LIFT * slice.unit)


func _draw() -> void:
	if slice.sim == null:
		return
	var sim := slice.sim
	var u := slice.unit
	var pixel := slice.pixel
	# The windups: a thin line to where the colleague aims, a mark over its head.
	for id in _tells:
		var a: Node2D = slice._actors.get(id)
		if a == null:
			continue
		var t: Array = _tells[id]
		var k := clampf(1.0 - float(t[0]) / maxf(float(t[1]), 0.01), 0.0, 1.0)
		var h: float = a.height
		var from := a.position + Vector2(0, -h * 0.55)
		var to := slice.px(t[3]) + Vector2(0, -StyleSlice.SHOT_LIFT * u)
		var c := Color("#FF2E88")
		if str(t[2]) in ["shot", "ring", "dash"]:
			var reach := from + (to - from) * k
			if pixel:
				_dotted(from, reach, Color(c, 0.9))
			else:
				draw_line(from, reach, Color(c, 0.25 + 0.45 * k), 2.0, true)
		var top := a.position + Vector2(0, -h - 8.0 * u)
		var s := (3.0 + 3.0 * k) * u
		draw_colored_polygon(PackedVector2Array([top + Vector2(0, -s), top + Vector2(s, 0), top + Vector2(0, s), top + Vector2(-s, 0)]), Color(c.lerp(Color.WHITE, k * 0.6), 1.0))
	# The swing: an arc that opens and fades.
	for arc in _arcs:
		var k := float(arc[4]) / 0.16
		var half := minf(float(arc[3]) * 0.5, PI) * (0.4 + 0.6 * k)
		var reach := float(arc[2]) * (0.7 + 0.3 * k)
		var col := Color(1, 1, 1, 0.8 * (1.0 - k))
		# (the arc lies on the floor: a circle in the room, drawn at the room's own angle)
		var pts := PackedVector2Array()
		var steps := 14 if pixel else 24
		for n in steps + 1:
			var ang := float(arc[1]) - half + 2.0 * half * n / steps
			pts.append(Vector2(arc[0]) + slice.to_screen(Vector2(cos(ang), sin(ang)) * reach))
		draw_polyline(pts, col, 1.0 if pixel else 5.0 * (1.0 - k) + 1.0, not pixel)
	# The player's shots.
	var ps := _player_tex.get_size() if pixel else Vector2(11, 11) * (_player_tex.get_size() / _player_tex.get_width())
	for i in sim.proj.count:
		var at := _shot_px(sim.proj.pos[i])
		# A keycap tumbles in the painted look; on the grid it stays square to the pixels.
		draw_set_transform(at.round() if pixel else at, 0.0 if pixel else _spin * 9.0 + i)
		draw_texture_rect(_player_tex, Rect2(-ps * 0.5, ps), false)
	# The colleagues' shots, one picture per shape.
	for i in sim.eshots.count:
		if sim.eshots.dead[i] != 0:
			continue
		var shape: String = EnemyShotPool.SHAPES[sim.eshots.shape[i]]
		var tex: Texture2D = _tex.get(shape)
		if tex == null:
			continue
		var at := _shot_px(sim.eshots.pos[i])
		var size := tex.get_size() if pixel else Vector2(26, 26) * (tex.get_size() / tex.get_width())
		# A ticket in flight leaves a short pink streak (as in both style frames).
		var back := -slice.to_screen(sim.eshots.vel[i]).normalized()
		if pixel:
			for n in 3:
				draw_rect(Rect2((at + back * (7.0 + n * 3.0) + Vector2(0, n - 1)).round(), Vector2(2, 1)), Color(Color("#FF2E88"), 0.8 - n * 0.22))
		else:
			for n in 3:
				var off := Vector2(-back.y, back.x) * ((n - 1) * 5.0)
				draw_line(at + back * 12.0 + off, at + back * (30.0 - absf(n - 1.0) * 8.0) + off, Color(Color("#FF5AA8"), 0.55), 2.0, true)
		var ang := 0.0
		if shape in ["card", "arrow"]:
			ang = slice.to_screen(sim.eshots.vel[i]).angle()
			if pixel:
				ang = roundf(ang / (PI / 2.0)) * (PI / 2.0)
		elif not pixel:
			ang = sin(_spin * 5.0 + i) * 0.3
		draw_set_transform(at, ang)
		draw_texture_rect(tex, Rect2(-size * 0.5, size), false)
	draw_set_transform(Vector2.ZERO)
	# Sparks.
	for b in _bits:
		var k := 1.0 - float(b[3]) / float(b[4])
		var s := float(b[5]) * (k if not pixel else 1.0)
		var at: Vector2 = b[0]
		if pixel:
			draw_rect(Rect2(at.round(), Vector2(maxf(roundf(s), 1.0), maxf(roundf(s), 1.0))), Color(b[2], 1.0 if k > 0.3 else 0.5))
		else:
			draw_circle(at, s, Color(Color(b[2]).lerp(Color.WHITE, 0.4), k))


func _dotted(from: Vector2, to: Vector2, c: Color) -> void:
	var n := int(from.distance_to(to) / 4.0)
	for k in n:
		if k % 2 == 0:
			draw_rect(Rect2(from.lerp(to, float(k) / maxf(n, 1)).round(), Vector2.ONE), c)
