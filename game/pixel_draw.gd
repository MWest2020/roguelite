class_name PixelDraw
extends RefCounted
## Arena pass 2 (agy's review of the town hall: "smooth vector rings clash with the pixel art"):
## telegraph rings and danger areas drawn on whole pixels of the 480x270 view. A ring is a filled
## annulus of whole pixels (dashed if asked), a danger area a checkerboard dither, so they read as
## pixel art rather than as smooth vector lines.

## Per (radius, thickness, dashes) the pixel spans of the ring: [y, x0, x1] rows, cached.
static var _rings := {}


## The horizontal pixel runs of an annulus between radius `r - thick` and `r` (whole pixels), cut
## into `dashes` dashes (every other arc kept) when `dashes` > 0. Scanline-filled: no pinholes
## on the diagonals; cached, so a closing ring costs one build per new radius.
static func ring_runs(r: int, thick: int, dashes: int) -> PackedInt32Array:
	var key := Vector3i(r, thick, dashes)
	if _rings.has(key):
		return _rings[key]
	var out := PackedInt32Array()
	var ro := float(r) + 0.5
	var ri := maxf(float(r - thick) + 0.5, 0.0)
	var step := TAU / float(maxi(dashes, 1) * 2)
	for y in range(-r, r + 1):
		var fy := float(y)
		var xo := int(floor(sqrt(maxf(ro * ro - fy * fy, 0.0))))
		var xi := int(ceil(sqrt(ri * ri - fy * fy))) if absf(fy) < ri else 0
		# The row's one or two runs (left and right of the hole), each cut into dashes.
		if xi > xo:
			continue
		var spans := [[-xo, xo]] if xi == 0 else [[-xo, -xi], [xi, xo]]
		for sp in spans:
			if dashes <= 0:
				out.append_array([y, sp[0], sp[1]])
				continue
			var run := -1
			for x in range(sp[0], sp[1] + 2):
				var on: bool = x <= sp[1] and int(fposmod(atan2(fy, float(x)), TAU) / step) % 2 == 0
				if on and run < 0:
					run = x
				elif not on and run >= 0:
					out.append_array([y, run, x - 1])
					run = -1
	if _rings.size() > 512:
		_rings.clear()
	_rings[key] = out
	return out


## A pixel ring round `c` (screen pixels): `thick` pixels inwards; `dashes` > 0 cuts it in that
## many dashes; `ink` draws a dark one-pixel row just outside first.
static func ring(ci: CanvasItem, c: Vector2, r: float, col: Color, thick := 1, dashes := 0, ink := Color(0, 0, 0, 0)) -> void:
	var o := c.round()
	var ri := maxi(int(round(r)), 1)
	if ink.a > 0.0:
		_runs(ci, o, ring_runs(ri + 1, 1, dashes), ink)
	_runs(ci, o, ring_runs(ri, maxi(thick, 1), dashes), col)


static func _runs(ci: CanvasItem, o: Vector2, runs: PackedInt32Array, col: Color) -> void:
	for k in range(0, runs.size(), 3):
		ci.draw_rect(Rect2(o.x + runs[k + 1], o.y + runs[k], runs[k + 2] - runs[k + 1] + 1, 1), col)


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
