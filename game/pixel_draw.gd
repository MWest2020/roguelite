class_name PixelDraw
extends RefCounted
## Arena pass 2 (agy's review of the town hall: "smooth vector rings clash with the pixel art"):
## telegraph rings and danger areas drawn on whole pixels of the 480x270 view. A ring is a
## midpoint circle (dashed if asked), a danger area a checkerboard dither, so they read as pixel
## art rather than as smooth vector lines.

static var _rings := {}


## The pixel offsets of a midpoint circle of radius `r` (cached per radius), in angle order.
static func ring_points(r: int) -> PackedVector2Array:
	if _rings.has(r):
		return _rings[r]
	var pts: Array[Vector2] = []
	var x := r
	var y := 0
	var err := 1 - r
	while x >= y:
		for p in [Vector2(x, y), Vector2(y, x), Vector2(-y, x), Vector2(-x, y), Vector2(-x, -y), Vector2(-y, -x), Vector2(y, -x), Vector2(x, -y)]:
			if not pts.has(p):
				pts.append(p)
		y += 1
		if err < 0:
			err += 2 * y + 1
		else:
			x -= 1
			err += 2 * (y - x) + 1
	pts.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.angle() < b.angle())
	var out := PackedVector2Array(pts)
	if _rings.size() > 256:
		_rings.clear()
	_rings[r] = out
	return out


## A pixel ring round `c` (screen pixels): `thick` rows inwards; `dashes` > 0 cuts it in that many
## dashes (every other arc drawn); `ink` draws a dark row just outside first.
static func ring(ci: CanvasItem, c: Vector2, r: float, col: Color, thick := 1, dashes := 0, ink := Color(0, 0, 0, 0)) -> void:
	var o := c.round()
	var ri := maxi(int(round(r)), 1)
	if ink.a > 0.0:
		for p in ring_points(ri + 1):
			if dashes <= 0 or _on(p, dashes):
				ci.draw_rect(Rect2(o + p, Vector2.ONE), ink)
	for t in thick:
		if ri - t < 1:
			break
		for p in ring_points(ri - t):
			if dashes <= 0 or _on(p, dashes):
				ci.draw_rect(Rect2(o + p, Vector2.ONE), col)


static func _on(p: Vector2, dashes: int) -> bool:
	var a := fposmod(p.angle(), TAU)
	return int(a / (TAU / float(dashes * 2))) % 2 == 0


## A danger area: a checkerboard dither filling the circle of radius `r` round `c`.
static func dither_disc(ci: CanvasItem, c: Vector2, r: float, col: Color) -> void:
	var o := c.round()
	var ri := int(round(r))
	for y in range(-ri, ri + 1):
		var w := int(floor(sqrt(maxf(float(ri * ri - y * y), 0.0))))
		var x := -w + (posmod(-w + y + int(o.x) + int(o.y), 2))
		while x <= w:
			ci.draw_rect(Rect2(o + Vector2(x, y), Vector2.ONE), col)
			x += 2
