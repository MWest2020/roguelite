class_name StyleFx
extends RefCounted
## Style A's effects (docs/reference/style-a.md §1, §3, §4), called by game/fx_view.gd where the
## look is on. The game's own effects are vector strokes, soft rings and half-transparent
## squares on the 480x270 grid; here everything is whole pixels of the 640x360 buffer in palette
## colours:
##  - nothing is blended: what the game fades with alpha thins out by the ordered 4 x 4 pattern
##    of the room's light (a pixel is drawn or it is not);
##  - a particle is a chip in three steps lit from the top left, a streak a stepped dash with a
##    white head;
##  - a ring, an arc or a line is plotted pixel by pixel (stepped, broken where it thins);
##  - a shot landing, the puff at the hand and a freed colleague's puff are small strips of
##    clustered pixel puffs (art/stylea/things/fx.py).
## View only: it reads what fx_view gathered, draws no random thing.

const K := 1.0 / GameView.A_K
const BAYER := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
const WHITE := Color("#FFFFFF")
const CYAN := [Color("#A8F0FF"), Color("#2DE2C4"), Color("#12A5B0")]
## Layout units: a hit drawn this much lower than the game's spot (which is the face of a style A figure: its chest), the flash at the hand this
## much lower and further out than the game's muzzle point (7 units from the body's middle).
const HIT_DROP := 14.0
const MUZZLE_DROP := 9.0
const MUZZLE_OUT := 5.0
## Familiars keep this far from the hero's middle and from each other (layout units).
const FAMILIAR_CLEAR := 17.0
const FAMILIAR_APART := 13.0
const PUFF_LIFE := 0.4
const PUFF_FRAMES := 5

static var hit_tex: Texture2D
static var muzzle_tex: Texture2D
static var puff_tex: Texture2D
static var _palette := PackedColorArray()
static var _ramps := {}
## A freed colleague's puffs: [where (world), age s].
static var puffs: Array = []


static func open(pack: ThemePack) -> void:
	puffs.clear()
	_ramps.clear()
	_palette.clear()
	hit_tex = pack.texture("fx/hit.png") if pack.has_style("fx/hit.png") else null
	muzzle_tex = pack.texture("fx/muzzle.png") if pack.has_style("fx/muzzle.png") else null
	puff_tex = pack.texture("fx/puff.png") if pack.has_style("fx/puff.png") else null
	if pack.has_style("palette.png"):
		var img: Image = pack.texture("palette.png").get_image()
		for x in img.get_width():
			_palette.append(img.get_pixel(x, 0))


## The palette colour nearest to `c`.
static func nearest(c: Color) -> Color:
	var best := c
	var best_d := 1e9
	for p in _palette:
		var d := (p.r - c.r) * (p.r - c.r) + (p.g - c.g) * (p.g - c.g) + (p.b - c.b) * (p.b - c.b)
		if d < best_d:
			best_d = d
			best = p
	return Color(best.r, best.g, best.b, 1.0)


## [light, base, shade] of a colour, on the palette.
static func ramp(c: Color) -> Array:
	var key := c.to_rgba32() | 255
	if not _ramps.has(key):
		var base := nearest(c)
		var light := nearest(Color(c.r, c.g, c.b).lerp(Color.WHITE, 0.55))
		var shade := nearest(Color(c.r * 0.6, c.g * 0.62, c.b * 0.7))
		_ramps[key] = [light, base, shade]
	return _ramps[key]


## Drawing in buffer pixels from here (end() puts the layout back).
static func begin(ci: CanvasItem) -> void:
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(K, K))


static func end(ci: CanvasItem) -> void:
	ci.draw_set_transform(Vector2.ZERO)


## A layout position as a buffer pixel.
static func bp(p: Vector2) -> Vector2i:
	return Vector2i((p * GameView.A_K).round())


## Whether the pixel (x, y) is drawn at coverage `alpha` (the ordered pattern).
static func keep(x: int, y: int, alpha: float) -> bool:
	return alpha * 16.0 > BAYER[(y & 3) * 4 + (x & 3)] + 0.5


static func _px(ci: CanvasItem, x: int, y: int, col: Color) -> void:
	ci.draw_rect(Rect2(x, y, 1, 1), col)


static func _solid(c: Color) -> Color:
	return Color(c.r, c.g, c.b, 1.0)


## fx_view's particles: [where, speed, seconds left, colour, size]. Size 2 a chip of 2 x 2 (a
## pixel in its last moment), size 1 a pixel; -1 a spark (the theme's), -2 a streak.
static func parts(ci: CanvasItem, list: Array, spark_tex: Texture2D) -> void:
	for p in list:
		if int(p[4]) == -1 and spark_tex != null:
			ci.draw_texture(spark_tex, GameView.snap(GameView.to_screen(p[0]) - spark_tex.get_size() / 2.0))
	begin(ci)
	for p in list:
		var kind := int(p[4])
		if kind == -1 and spark_tex != null:
			continue
		var at := bp(GameView.to_screen_f(p[0]))
		var r: Array = ramp(p[3])
		var left: float = p[2]
		if kind == -2:
			# A streak: three pixels stepped along its flight, the head white.
			var v: Vector2 = p[1]
			var d := Vector2i(signi(roundi(v.x / maxf(absf(v.x), absf(v.y)))), signi(roundi(v.y / maxf(absf(v.x), absf(v.y))))) if v.length_squared() > 1.0 else Vector2i(1, 0)
			_px(ci, at.x, at.y, WHITE)
			_px(ci, at.x - d.x, at.y - d.y, r[1])
			if left > 0.05:
				_px(ci, at.x - 2 * d.x, at.y - 2 * d.y, r[2])
			continue
		# (small: a spray of chips must not hide the face it flies past)
		var size := (2 if kind >= 2 else 1) - (1 if left < 0.07 and kind >= 2 else 0)
		if kind == -1:
			size = 2
		if size >= 3:
			ci.draw_rect(Rect2(at.x - 1, at.y - 1, 3, 3), r[1])
			ci.draw_rect(Rect2(at.x - 1, at.y - 1, 2, 1), r[0])
			_px(ci, at.x - 1, at.y, r[0])
			ci.draw_rect(Rect2(at.x, at.y + 1, 2, 1), r[2])
			_px(ci, at.x + 1, at.y, r[2])
		elif size == 2:
			ci.draw_rect(Rect2(at.x, at.y, 2, 2), r[1])
			_px(ci, at.x, at.y, r[0])
			_px(ci, at.x + 1, at.y + 1, r[2])
		else:
			_px(ci, at.x, at.y, r[1])
	end(ci)


## One chip at layout point `at`: 3 x 3 while `life` (0-1) is high, 2 x 2 under 0.6, a pixel
## under 0.3 (what the game fades, shrinks here).
static func chip(ci: CanvasItem, at: Vector2, colour: Color, life: float) -> void:
	var q := bp(at)
	var r: Array = ramp(colour)
	begin(ci)
	if life >= 0.6:
		ci.draw_rect(Rect2(q.x - 1, q.y - 1, 3, 3), r[1])
		ci.draw_rect(Rect2(q.x - 1, q.y - 1, 2, 1), r[0])
		_px(ci, q.x - 1, q.y, r[0])
		ci.draw_rect(Rect2(q.x, q.y + 1, 2, 1), r[2])
		_px(ci, q.x + 1, q.y, r[2])
	elif life >= 0.3:
		ci.draw_rect(Rect2(q.x, q.y, 2, 2), r[1])
		_px(ci, q.x, q.y, r[0])
		_px(ci, q.x + 1, q.y + 1, r[2])
	else:
		_px(ci, q.x, q.y, r[1])
	end(ci)


## Frame `f` of a strip of `n` equal frames, its middle at layout position `at`.
static func frame(ci: CanvasItem, tex: Texture2D, n: int, f: int, at: Vector2) -> void:
	if tex == null:
		return
	var size := Vector2(tex.get_width() / float(n), tex.get_height())
	ci.draw_texture_rect_region(tex, Rect2(GameView.snap(at - size / 2.0), size), Rect2(Vector2(size.x * f, 0), size))


## A shot landing (fx_view `_impacts`: [where, direction, age, variant]) and the puff at the hand
## (`_muzzles`: [where, aim, age]).
static func impacts(ci: CanvasItem, list: Array, life: float, muzzles: Array, muzzle_life: float) -> void:
	for im in list:
		# (the knot for the first third only; after it a few pixels, so a face stays readable;
		# and a little lower than the game puts it: on the chest, not on the face)
		var f := clampi(int(im[2] / life * 3.0), 0, 2)
		frame(ci, hit_tex, 6, f + 3 * (int(im[3]) & 1), GameView.to_screen_f(im[0]) + Vector2(0, HIT_DROP))
	for mz in muzzles:
		# The flash at the hand, in front of the body, for the first ticks; then three pixels.
		var a: Vector2 = mz[1]
		var late: bool = mz[2] >= muzzle_life * 0.4
		frame(ci, muzzle_tex, 2, 1 if late else 0, GameView.to_screen_f(mz[0]) + Vector2(0, MUZZLE_DROP) + a * (MUZZLE_OUT + (2.0 if late else 0.0)))


static func step(dt: float) -> void:
	var keep_p := []
	for p in puffs:
		p[1] += dt
		if p[1] < PUFF_LIFE:
			keep_p.append(p)
	puffs = keep_p


static func draw_puffs(ci: CanvasItem) -> void:
	for p in puffs:
		frame(ci, puff_tex, PUFF_FRAMES, clampi(int(p[1] / PUFF_LIFE * PUFF_FRAMES), 0, PUFF_FRAMES - 1), GameView.to_screen_f(p[0]))


## A ring of whole pixels round layout point `c`, radius `r` layout units, at least two pixels
## wide: dashes of `dash` pixels with gaps that widen as `alpha` (the game's fade, 0-1) falls,
## and gone under RING_END: a ring ends as a ring of dashes, never as loose dots. `squash`
## flattens it (a ring lying on the floor).
const RING_END := 0.3
static func ring(ci: CanvasItem, c: Vector2, r: float, col: Color, alpha: float = 1.0, thick: int = 2, dash: int = 5, gap: int = 2, squash: float = 1.0) -> void:
	if alpha < RING_END:
		return
	var o := bp(c)
	var rp := r * GameView.A_K
	if rp < 2.0:
		return
	thick = maxi(thick, 2)
	dash = maxi(dash, 4)
	gap += int((1.0 - clampf(alpha, 0.0, 1.0)) * 4.0)
	col = _solid(col)
	var shade: Color = ramp(col)[2]
	begin(ci)
	var n := int(ceil(TAU * rp * 1.2))
	for j in thick:
		var rr := rp - j
		if rr < 1.0:
			break
		var last := Vector2i(1 << 20, 0)
		for k in n:
			# (dashes by angle, so the rows of a thick ring break at the same places)
			if int(float(k) / n * TAU * rp) % (dash + gap) >= dash:
				continue
			var a := TAU * k / n
			var q := Vector2i(o.x + roundi(cos(a) * rr), o.y + roundi(sin(a) * rr * squash))
			if q == last:
				continue
			last = q
			# (lit from the top left: the lower right of the ring's outer row is a step darker)
			_px(ci, q.x, q.y, shade if j == 0 and cos(a) + sin(a) > 0.5 else col)
	end(ci)


## The sweep of a swing or a blade: an arc round layout point `c` from angle `a0` over `sweep`,
## thin at its tail and three pixels at its head, in the player's cyan with a white inner edge.
static func swoosh(ci: CanvasItem, c: Vector2, r: float, a0: float, sweep: float, alpha: float) -> void:
	var o := bp(c)
	var rp := r * GameView.A_K
	if rp < 2.0 or absf(sweep) < 0.01:
		return
	begin(ci)
	var n := int(ceil(absf(sweep) * rp * 1.3))
	for k in n + 1:
		var f := float(k) / maxf(n, 1.0)
		var a := a0 + sweep * f
		var th := 1 + int(f * 3.2)
		var cover := alpha * (0.35 + 0.65 * f)
		for j in th:
			var q := Vector2i(o.x + roundi(cos(a) * (rp - j)), o.y + roundi(sin(a) * (rp - j)))
			if keep(q.x, q.y, cover):
				_px(ci, q.x, q.y, CYAN[1] if j == 0 else (WHITE if j == th - 1 and th > 2 else CYAN[0]))
	end(ci)


## A stepped line from layout point `a` to `b`, `thick` pixels, dashes of `dash` with gaps of
## `gap` (0: whole), thinned to coverage `alpha`; `core` (alpha > 0) is its middle pixel row.
static func line(ci: CanvasItem, a: Vector2, b: Vector2, col: Color, alpha: float = 1.0, thick: int = 1, dash: int = 0, gap: int = 0, core := Color(0, 0, 0, 0)) -> void:
	var p := bp(a)
	var q := bp(b)
	var d := q - p
	var n := maxi(absi(d.x), absi(d.y))
	if n == 0:
		return
	col = _solid(col)
	var steep := absi(d.y) > absi(d.x)
	begin(ci)
	for k in n + 1:
		if dash > 0 and k % (dash + gap) >= dash:
			continue
		var x := p.x + roundi(float(d.x) * k / n)
		var y := p.y + roundi(float(d.y) * k / n)
		for j in thick:
			var off := j - thick / 2
			var xx := x + (off if steep else 0)
			var yy := y + (0 if steep else off)
			if keep(xx, yy, alpha):
				_px(ci, xx, yy, core if core.a > 0.0 and off == 0 else col)
	end(ci)


## A zap: a line from `a` to `b` that jumps a pixel or two to the side every few pixels (the
## same jumps every frame it lives: by its place, not by chance).
static func zap(ci: CanvasItem, a: Vector2, b: Vector2, col: Color) -> void:
	var p := bp(a)
	var q := bp(b)
	var d := q - p
	var n := maxi(absi(d.x), absi(d.y))
	if n == 0:
		return
	col = _solid(col)
	var steep := absi(d.y) > absi(d.x)
	begin(ci)
	for k in n + 1:
		var seg := k / 4
		var jog := ((seg * 7 + p.x + p.y) % 5) - 2 if k > 2 and k < n - 2 else 0
		var x := p.x + roundi(float(d.x) * k / n) + (jog if steep else 0)
		var y := p.y + roundi(float(d.y) * k / n) + (0 if steep else jog)
		_px(ci, x, y, WHITE)
		_px(ci, x + (1 if steep else 0), y + (0 if steep else 1), col)
	end(ci)


static var _spots: Array[Vector2] = []


## Where familiar `k` is drawn (view only; the Core's place does not change): pushed clear of
## the hero and of the familiars before it, so they stand round him and not in a heap on him.
static func familiar_spot(k: int, at: Vector2, hero: Vector2) -> Vector2:
	if k == 0:
		_spots.clear()
	var d := at - hero
	d.y *= 1.4
	if d.length() < FAMILIAR_CLEAR:
		var dir := d.normalized() if d.length() > 0.5 else Vector2.from_angle(2.4 + 1.3 * k)
		at = hero + Vector2(dir.x, dir.y / 1.4) * FAMILIAR_CLEAR
	for pass_ in 2:
		for q in _spots:
			var e := at - q
			if e.length() < FAMILIAR_APART:
				at = q + (e.normalized() if e.length() > 0.5 else Vector2.from_angle(1.0 + 2.1 * k)) * FAMILIAR_APART
	_spots.append(at)
	return at
