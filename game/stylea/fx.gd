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
## Danger has one colour: what an enemy marks on the floor is in the enemy pink ramp (TONES
## "ff2e88"), whatever the game's own look uses; the player's own rings are in OWN.
const DANGER := Color("#FF2E88")
const DANGER_DARK := Color("#C22670")
const OWN := Color("#2DE2C4")
## Layout units: a hit drawn this much lower than the game's spot (which is the face of a style A figure: its chest), the flash at the hand this
## much lower and further out than the game's muzzle point (7 units from the body's middle).
const HIT_DROP := 14.0
const MUZZLE_DROP := 9.0
const MUZZLE_OUT := 5.0
## Familiars keep this far from the hero's middle and from each other (layout units).
const FAMILIAR_APART := 13.0
const PUFF_LIFE := 0.4
const PUFF_FRAMES := 5
## Phase 3: world units from a pop's middle to its edge (its frame is 40 pixels).
const PUFF_HALF := 30.0

static var hit_tex: Texture2D
static var muzzle_tex: Texture2D
static var puff_tex: Texture2D
static var floor_tex: Texture2D
const FLOOR_FRAMES := 3
## The layer of what lies on the floor (rings, a burst's light), under the figures; main.gd's
## `_a_setup` makes it and puts it in the tree.
static var floor: FloorLayer = null


## Draws fx_view's floor effects (`a_floor_draw`) where the game's draw order has the floor.
class FloorLayer extends Node2D:
	var view: Node2D

	func _draw() -> void:
		if view != null and is_instance_valid(view):
			# (cut at the floor's edge: a ring does not climb the wall or the furniture on it)
			RenderingServer.canvas_item_set_custom_rect(get_canvas_item(), true, view.a_floor_rect())
			RenderingServer.canvas_item_set_clip(get_canvas_item(), true)
			view.a_floor_draw(self)

	func _exit_tree() -> void:
		if StyleFx.floor == self:
			StyleFx.floor = null
static var _palette := PackedColorArray()
## The palette's first colours that sprites, shots and effects may use (art/stylea/palette.py: the
## two after them are the room light's pink floor tones).
const SPRITE_COLOURS := 103
static var _ramps := {}
## A freed colleague's puffs: [where (world), age s].
static var puffs: Array = []


static func open(pack: ThemePack) -> void:
	puffs.clear()
	_ramps.clear()
	_palette.clear()
	hit_tex = pack.texture("fx/hit.png") if pack.has_style("fx/hit.png") else null
	muzzle_tex = pack.texture("fx/muzzle.png") if pack.has_style("fx/muzzle.png") else null
	# (who throws what, stylea/shots.json `sides`: with the sides swapped the player's hit and
	# the flash at his hand are pink too)
	if str(pack.style_json("shots.json").get("sides", "game")) == "frame-a":
		if pack.has_style("fx/hit-swap.png"):
			hit_tex = pack.texture("fx/hit-swap.png")
		if pack.has_style("fx/muzzle-swap.png"):
			muzzle_tex = pack.texture("fx/muzzle-swap.png")
	puff_tex = pack.texture("fx/puff.png") if pack.has_style("fx/puff.png") else null
	floor_tex = pack.texture("fx/boom-floor.png") if pack.has_style("fx/boom-floor.png") else null
	_baked.clear()
	_baked_used.clear()
	_baked_bytes = 0
	if pack.has_style("palette.png"):
		var img: Image = pack.texture("palette.png").get_image()
		# (code review f5, M2: a tint or an effect ramp snaps to the sprites' colours only, never to
		# the two pink floor tones of the room's light)
		for x in mini(img.get_width(), SPRITE_COLOURS):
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
		# (phase 3: on a small thing the knot is skipped, only its sparks, and they sit on its edge
		# towards the shot, fx_view: the thing stays in sight)
		var small: bool = im.size() > 4 and bool(im[4])
		if small:
			f = maxi(f, 1)
		frame(ci, hit_tex, 6, f + 3 * (int(im[3]) & 1), GameView.to_screen_f(im[0]) + Vector2(0, 0.0 if small else HIT_DROP))
	for mz in muzzles:
		# The flash at the hand, in front of the body, for the first ticks; then three pixels.
		var a: Vector2 = mz[1]
		var late: bool = mz[2] >= muzzle_life * 0.4
		frame(ci, muzzle_tex, 2, 1 if late else 0, GameView.to_screen_f(mz[0]) + Vector2(0, MUZZLE_DROP) + a * (MUZZLE_OUT + (2.0 if late else 0.0)))


## The light a bursting computer throws on the floor round its wreck, for the burst's first
## third: a step of cyan that shrinks in three drawings (`t`: 0-1 of the burst).
static func floor_light(ci: CanvasItem, at: Vector2, t: float) -> void:
	if floor_tex == null or t >= 0.36:
		return
	frame(ci, floor_tex, FLOOR_FRAMES, clampi(int(t / 0.12), 0, FLOOR_FRAMES - 1), at)


static func step(dt: float) -> void:
	var keep_p := []
	for p in puffs:
		p[1] += dt
		if p[1] < PUFF_LIFE:
			keep_p.append(p)
	puffs = keep_p


## `avoid` (phase 3): world rectangles of colleagues still arriving; a pop over one is not drawn.
static func draw_puffs(ci: CanvasItem, avoid: Array[Rect2] = []) -> void:
	for p in puffs:
		var hide := false
		for r in avoid:
			if r.grow(PUFF_HALF).has_point(p[0]):
				hide = true
				break
		if hide:
			continue
		frame(ci, puff_tex, PUFF_FRAMES, clampi(int(p[1] / PUFF_LIFE * PUFF_FRAMES), 0, PUFF_FRAMES - 1), GameView.to_screen_f(p[0]))


## ---------------------------------------------------------------- rings, sweeps, lines
## Nothing below plots pixels while the game runs. A ring or a sweep is baked once into a small
## texture (per radius step, colour, width and stage of its fade) and after that it is ONE
## textured quad a frame; a line is a few rectangles (one per run of pixels on a row or column).
## The baked textures sit in a small cache, oldest out first.
const BAKE_MAX := 320
static var _baked := {}
static var _baked_used := {}
static var _baked_bytes := 0
## The cache's size in texture bytes (a ring of radius 120 is about 0.25 MB).
const BAKE_BYTES := 16 * 1024 * 1024
## A ring wider than this (buffer pixels) is not baked: it is larger than the screen, lives a
## few frames and would cost megabytes a step. It is drawn as a plain arc.
const RING_BAKE_MAX := 200
## Counters for the measurement (STYLEA_STATS=1 prints them, game/stylea/shots.gd).
static var bakes := 0
static var quads := 0


static func _hash(a: int, b: int) -> int:
	var h := (a * 73856093) ^ (b * 19349663) ^ 0x5bd1e995
	h = (h ^ (h >> 13)) * 1274126177
	return (h ^ (h >> 16)) & 0x7fffffff


static func _cached(key: String) -> ImageTexture:
	var tex: ImageTexture = _baked.get(key)
	if tex != null:
		_baked_used[key] = Engine.get_process_frames()
	return tex


## Keeps what was baked: the least recently used goes first, by count and by size, and never one
## that this frame has drawn (its texture is still in the frame's draw list).
static func _store(key: String, img: Image) -> ImageTexture:
	var tex := ImageTexture.create_from_image(img)
	var now := Engine.get_process_frames()
	_baked[key] = tex
	_baked_used[key] = now
	_baked_bytes += img.get_width() * img.get_height() * 4
	bakes += 1
	while _baked.size() > BAKE_MAX or _baked_bytes > BAKE_BYTES:
		var oldest := ""
		var at := now
		for k in _baked_used:
			if _baked_used[k] < at:
				at = _baked_used[k]
				oldest = k
		if oldest == "":
			break
		var gone: ImageTexture = _baked[oldest]
		_baked_bytes -= gone.get_width() * gone.get_height() * 4
		_baked.erase(oldest)
		_baked_used.erase(oldest)
	return tex


## A ring's radius in buffer pixels, on the steps it is baked at: every pixel while it is small,
## every second, third and fourth as it grows (a drawn ring grows in steps too).
static func ring_step(rp: float) -> int:
	var r := roundi(rp)
	if r <= 12:
		return r
	if r <= 32:
		return r - (r & 1)
	if r <= 60:
		return r - r % 3
	return r - (r & 3)


## The stage of a ring's fade: 0 whole, 1 torn into long arcs, 2 short arcs with sparks thrown
## ahead of them, 3 only sparks; -1 gone.
static func ring_stage(alpha: float) -> int:
	if alpha >= 0.72:
		return 0
	if alpha >= 0.48:
		return 1
	if alpha >= 0.26:
		return 2
	if alpha >= 0.1:
		return 3
	return -1


## A ring round layout point `c`, radius `r` layout units: an arc of `thick` (2 to 4) pixels with
## a light leading edge (its outside: a ring grows) and a dark trailing edge, its ends tapered;
## as `alpha` (the game's fade, 0-1) falls it tears into arcs and ends as sparks flung ahead.
## `squash` flattens it (a ring lying on the floor). One quad; baked on first use.
static func ring(ci: CanvasItem, c: Vector2, r: float, col: Color, alpha: float = 1.0, thick: int = 2, squash: float = 1.0) -> void:
	var stage := ring_stage(alpha)
	var rp := ring_step(r * GameView.A_K)
	if stage < 0 or rp < 3:
		return
	thick = clampi(thick, 2, 4)
	if rp > RING_BAKE_MAX:
		var t3: Array = tones_of(col)
		var o2 := bp(c)
		ci.draw_set_transform(Vector2(o2) * K, 0.0, Vector2(K, K * squash))
		ci.draw_arc(Vector2.ZERO, float(rp), 0.0, TAU, 96, t3[1] if stage < 2 else t3[2], float(thick), false)
		end(ci)
		quads += 1
		return
	if rp < 8:
		thick = 2
	elif rp < 24:
		thick = mini(thick, 3)
	var key := "r|%d|%d|%d|%d|%s" % [rp, thick, stage, roundi(squash * 20.0), col.to_html(false)]
	var tex := _cached(key)
	if tex == null:
		tex = _store(key, _bake_ring(rp, thick, stage, squash, col))
	var o := bp(c)
	begin(ci)
	ci.draw_texture(tex, Vector2(o.x - tex.get_width() / 2, o.y - tex.get_height() / 2))
	end(ci)
	quads += 1


## [light, base, shade] of what is drawn on the floor in colour `col`: the side's own ramp for the
## colours the game marks things with (a ring in the player's cyan is cyan to its dark edge, not
## white and grey), the palette's nearest steps for any other.
const TONES := {
	"a8f0ff": ["#DCE6EC", "#A8F0FF", "#2DE2C4"],
	"2de2c4": ["#A8F0FF", "#2DE2C4", "#12A5B0"],
	"00e5ff": ["#A8F0FF", "#2DE2C4", "#12A5B0"],
	"e8f5c8": ["#FFFFFF", "#E8F5C8", "#A8B34A"],
	"f4f1e8": ["#FFFFFF", "#DCE6EC", "#85A2AB"],
	"e5484d": ["#FF8A7A", "#E5484D", "#9E2A36"],
	"ff2e88": ["#FF8CC0", "#FF2E88", "#C22670"],
	"ff9f1c": ["#FFC56B", "#FF9F1C", "#D9621A"],
	"a8b34a": ["#D6F5A0", "#A8B34A", "#4A5220"],
	"4da3ff": ["#A8D8FF", "#4DA3FF", "#2458A6"],
}
static func tones_of(col: Color) -> Array:
	var t = TONES.get(col.to_html(false))
	if t != null:
		return [Color(t[0]), Color(t[1]), Color(t[2])]
	var r: Array = ramp(col)
	return [WHITE if r[0] == r[1] else r[0], r[1], r[2]]


static func _bake_ring(rp: int, thick: int, stage: int, squash: float, col: Color) -> Image:
	var tones: Array = tones_of(col)
	var rows := [tones[0], tones[1], tones[1], tones[2]] if thick == 4 else ([tones[0], tones[1], tones[2]] if thick == 3 else [tones[0], tones[2]])
	var pad := 6
	var w := 2 * (rp + pad) + 1
	var h := 2 * (int(ceil(rp * squash)) + pad) + 1
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	var cx := w / 2
	var cy := h / 2
	var circ := int(ceil(TAU * rp))
	var n := int(ceil(circ * 1.6))
	var seed_ := rp * 31 + thick * 7 + int(col.to_rgba32() >> 8)
	# Pieces along the ring: [from, length] in pixels of its circumference. Their lengths and
	# the gaps between them come from the ring's own numbers (the same ring, the same pixels).
	var pieces := []
	var s := _hash(seed_, 1) % 9
	# (floor 5 gate 2: "the shockwave rings show a seam notch at 3 o'clock": the pieces run once
	# round from where the first begins, so the last closes on the first and the stretch before
	# the first piece, angle 0, is drawn too)
	var s_end := s + circ
	var i := 0
	while s < s_end:
		var q := _hash(seed_, 100 + i)
		var length := circ
		var gap := 0
		# (by share of the ring, not by a pixel count: torn into three to five uneven arcs, then
		# into a handful of crescents; never an even row of dashes)
		match stage:
			0:
				length = maxi(circ * (17 + q % 22) / 100, 10)
				gap = 0
			1:
				length = maxi(circ * (15 + q % 19) / 100, 7)
				gap = maxi(circ * (3 + (q >> 8) % 5) / 100, 3)
			2:
				length = maxi(circ * (4 + q % 6) / 100, 4)
				gap = maxi(circ * (6 + (q >> 8) % 9) / 100, 5)
			3:
				length = 0
				gap = maxi(circ * (5 + (q >> 8) % 6) / 100, 6)
		length = mini(length, s_end - s)
		pieces.append([s, length, q])
		s += length + gap
		i += 1
	for pc in pieces:
		var from: int = pc[0]
		var length: int = pc[1]
		var q: int = pc[2]
		var steps := int(ceil(length * 1.6))
		for k in steps:
			var u := float(k) / 1.6
			var a := (from + u) / rp
			var ca := cos(a)
			var sa := sin(a)
			# (tapered: the light edge runs the whole piece, each row behind it starts later
			# and stops sooner; a whole ring only thins where two pieces meet)
			var edge := minf(u, length - u)
			for j in rows.size():
				if stage == 0:
					if j == rows.size() - 1 and edge < 2.0:
						continue
				elif edge < 2.0 * j:
					continue
				if stage == 2 and j >= 2:
					continue
				img.set_pixel(cx + roundi(ca * (rp - j)), cy + roundi(sa * (rp - j) * squash), rows[j])
		if stage >= 2:
			# A spark ahead of the piece's end (outside the ring), and one behind it.
			var a2 := (from + length + 2 + (q >> 4) % 4) / float(rp)
			var out := 2 + (q >> 12) % 3 + (2 if stage == 3 else 0)
			var sx := cx + roundi(cos(a2) * (rp + out))
			var sy := cy + roundi(sin(a2) * (rp + out) * squash)
			img.set_pixel(sx, sy, rows[0])
			if (q >> 16) % 2 == 0:
				img.set_pixel(sx + (1 if cos(a2) < 0.0 else -1), sy, rows[1])
			if stage == 3 or (q >> 18) % 3 == 0:
				var a3 := (from + length + 5 + (q >> 20) % 5) / float(rp)
				img.set_pixel(cx + roundi(cos(a3) * (rp - 1)), cy + roundi(sin(a3) * (rp - 1) * squash), rows[rows.size() - 1])
	return img


## A drawn arc round layout point `c` (a raised shield, the hold on a caught colleague): `thick`
## pixels in `col`'s light and base tones, with a dark row outside and inside and closed ends,
## from angle `a0` to `a1`. Its middle is baked on 32 directions, its span in sixteenths; one quad.
## `flat` (phase 3, a shield at rest): every row in `col` itself, no light tone and no dark rows.
## `exact` (code review f5-3 M1): the arc starts at `a0` and ends at `a1`, both on steps of TAU/48,
## at ring()'s radius steps (ring_step), so an arc that grows from one start never shifts and meets
## the whole ring at the same radius; otherwise its middle and length are rounded (TAU/32, 1/16 rad).
static func arc(ci: CanvasItem, c: Vector2, r: float, a0: float, a1: float, col: Color, thick: int = 2, edge := Color("#14121C"), flat := false, exact := false) -> void:
	var rp := ring_step(r * GameView.A_K) if exact else roundi(r * GameView.A_K)
	if rp < 3 or a1 <= a0:
		return
	var mk: int
	var hk: int
	if exact:
		var s0 := roundi(a0 / (TAU / 48.0))
		var s1 := maxi(roundi(a1 / (TAU / 48.0)), s0 + 1)
		mk = posmod(s0, 48)
		hk = s1 - s0
	else:
		mk = posmod(roundi((a0 + a1) * 0.5 / (TAU / 32.0)), 32)
		hk = maxi(roundi((a1 - a0) * 0.5 * 16.0), 1)
	var key := "a|%d|%d|%d|%d|%s|%s|%d|%d" % [rp, mk, hk, thick, col.to_html(false), edge.to_html(false), int(flat), int(exact)]
	var tex := _cached(key)
	if tex == null:
		var w := 2 * (rp + 3) + 1
		var img := Image.create_empty(w, w, false, Image.FORMAT_RGBA8)
		var o := w / 2
		var t: Array = tones_of(col)
		var half := hk / 16.0
		var mid := mk * TAU / 32.0
		if exact:
			half = hk * TAU / 96.0
			mid = mk * TAU / 48.0 + half
		var n := int(ceil(2.0 * half * rp * 1.6))
		for k in n + 1:
			var a := mid - half + 2.0 * half * k / maxf(n, 1.0)
			var cap := k < 2 or k > n - 2
			for j in range(-1, thick + 1):
				var px := o + roundi(cos(a) * (rp - j))
				var py := o + roundi(sin(a) * (rp - j))
				if flat:
					if j >= 0 and j < thick:
						img.set_pixel(px, py, col)
					continue
				img.set_pixel(px, py, edge if cap or j < 0 or j == thick else (t[0] if j == 0 else t[1]))
		tex = _store(key, img)
	var q := bp(c)
	begin(ci)
	ci.draw_texture(tex, Vector2(q.x - tex.get_width() / 2, q.y - tex.get_height() / 2))
	end(ci)
	quads += 1


## The soft fill of a marked area on the floor (a danger zone filling up as its fuse runs down, a
## patch of spilt something): every other pixel of every other row (`level` 1) or every other
## pixel (`level` 2) of the disc of radius `r` layout units round `c`, in `col`'s dark tone.
## Baked per radius step; one quad. `holes` (phase 1d, the gate: "HR's filled pink disc lies over
## her"): rectangles in layout units (the bodies of the figures that stand on it) whose inscribed
## ellipse the fill leaves bare, so the fill never touches a figure; the ring stays whole.
static func disc(ci: CanvasItem, c: Vector2, r: float, col: Color, level: int = 1, holes: Array = []) -> void:
	var rp := ring_step(r * GameView.A_K)
	if rp < 3:
		return
	var key := "d|%d|%d|%s" % [rp, level, col.to_html(false)]
	var tex := _cached(key)
	if tex == null:
		var w := 2 * rp + 1
		var img := Image.create_empty(w, w, false, Image.FORMAT_RGBA8)
		var tone: Color = tones_of(col)[2]
		for y in range(-rp, rp + 1):
			if level == 1 and (y & 1) != 0:
				continue
			var half := int(sqrt(float(rp * rp - y * y)))
			var x0 := -half
			if level == 1:
				x0 += (x0 + (y >> 1)) & 1
				for x in range(x0, half + 1, 2):
					img.set_pixel(x + rp, y + rp, tone)
			else:
				x0 += (x0 + y) & 1
				for x in range(x0, half + 1, 2):
					img.set_pixel(x + rp, y + rp, tone)
		tex = _store(key, img)
	var q := bp(c)
	var o := Vector2i(q.x - tex.get_width() / 2, q.y - tex.get_height() / 2)
	begin(ci)
	var cut := disc_holes(o, tex.get_width(), holes)
	if cut.is_empty():
		ci.draw_texture(tex, Vector2(o))
		quads += 1
	else:
		for seg in disc_segments(tex.get_width(), cut):
			ci.draw_texture_rect_region(tex, Rect2(o.x + seg.position.x, o.y + seg.position.y, seg.size.x, seg.size.y), seg)
			quads += 1
	end(ci)


## The holes of a disc whose texture (`w` pixels square) has its top left at buffer pixel `o`:
## per hole that reaches it [centre x, centre y, half width, half height] in the texture's pixels.
static func disc_holes(o: Vector2i, w: int, holes: Array) -> Array:
	var out := []
	for h in holes:
		var a := bp((h as Rect2).position) - o
		var b := bp((h as Rect2).end) - o
		if b.x <= 0 or b.y <= 0 or a.x >= w or a.y >= w:
			continue
		out.append([(a.x + b.x) / 2.0, (a.y + b.y) / 2.0, (b.x - a.x) / 2.0, (b.y - a.y) / 2.0])
	return out


## The pieces of a `w`-pixel square that lie outside the ellipses `cut` (disc_holes), as source
## rectangles: two-pixel bands, each split where it crosses a hole.
static func disc_segments(w: int, cut: Array) -> Array[Rect2]:
	var out: Array[Rect2] = []
	for y0 in range(0, w, 2):
		var yc := y0 + 1.0
		var gaps := []
		for h in cut:
			var dy := (yc - float(h[1])) / maxf(float(h[3]), 0.5)
			if absf(dy) >= 1.0:
				continue
			var hw := float(h[2]) * sqrt(1.0 - dy * dy)
			gaps.append([floorf(float(h[0]) - hw), ceilf(float(h[0]) + hw)])
		gaps.sort_custom(func(a, b): return a[0] < b[0])
		var x := 0.0
		for g in gaps:
			if g[0] > x:
				out.append(Rect2(x, y0, minf(g[0], w) - x, mini(2, w - y0)))
			x = maxf(x, g[1])
		if x < w:
			out.append(Rect2(x, y0, w - x, mini(2, w - y0)))
	return out


## A filled dot of whole pixels (a charge gathering, the wake of a dash): radius `r` layout units,
## `col`'s base tone with a light upper left. A few rectangles.
static func dot(ci: CanvasItem, c: Vector2, r: float, col: Color) -> void:
	var rp := maxi(roundi(r * GameView.A_K), 1)
	var q := bp(c)
	var t: Array = tones_of(col)
	begin(ci)
	for y in range(-rp, rp + 1):
		var half := int(sqrt(float(rp * rp - y * y)) + 0.5)
		ci.draw_rect(Rect2(q.x - half, q.y + y, 2 * half + 1, 1), t[1] if y > -rp / 2 else t[0])
	end(ci)
	quads += 1


## The sweep of a swing or a blade: an arc round layout point `c` from angle `a0` over `sweep`,
## thin at its tail and three pixels at its head, in the player's cyan with a white inner edge.
## Baked per (radius, start on 32 directions, sweep, stage of its fade); one quad.
static func swoosh(ci: CanvasItem, c: Vector2, r: float, a0: float, sweep: float, alpha: float) -> void:
	var rp := roundi(r * GameView.A_K)
	if rp < 2 or absf(sweep) < 0.01:
		return
	var ak := posmod(roundi(a0 / (TAU / 32.0)), 32)
	var sk := roundi(sweep * 8.0)
	var st := clampi(int(alpha * 4.0), 0, 3)
	var key := "s|%d|%d|%d|%d" % [rp, ak, sk, st]
	var tex := _cached(key)
	if tex == null:
		tex = _store(key, _bake_swoosh(rp, ak * TAU / 32.0, sk / 8.0, (st + 0.5) / 4.0))
	var o := bp(c)
	begin(ci)
	ci.draw_texture(tex, Vector2(o.x - tex.get_width() / 2, o.y - tex.get_height() / 2))
	end(ci)
	quads += 1


static func _bake_swoosh(rp: int, a0: float, sweep: float, alpha: float) -> Image:
	var w := 2 * (rp + 2) + 1
	var img := Image.create_empty(w, w, false, Image.FORMAT_RGBA8)
	var o := w / 2
	var n := int(ceil(absf(sweep) * rp * 1.3))
	for k in n + 1:
		var f := float(k) / maxf(n, 1.0)
		var a := a0 + sweep * f
		var th := 1 + int(f * 3.2)
		var cover := alpha * (0.35 + 0.65 * f)
		for j in th:
			var q := Vector2i(o + roundi(cos(a) * (rp - j)), o + roundi(sin(a) * (rp - j)))
			if keep(q.x, q.y, cover):
				img.set_pixel(q.x, q.y, CYAN[1] if j == 0 else (WHITE if j == th - 1 and th > 2 else CYAN[0]))
	return img


## A stepped line from layout point `a` to `b`, `thick` pixels, dashes of `dash` with gaps of
## `gap` (0: whole); `core` (alpha > 0) is its middle pixel row. What the game fades (`alpha`)
## gets wider gaps and, under a half, a thinner line: never a pattern of loose pixels.
## Rectangles: one per run of pixels in a row (or a column), so a level line is one.
static func line(ci: CanvasItem, a: Vector2, b: Vector2, col: Color, alpha: float = 1.0, thick: int = 1, dash: int = 0, gap: int = 0, core := Color(0, 0, 0, 0)) -> void:
	var p := bp(a)
	var q := bp(b)
	var d := q - p
	var steep := absi(d.y) > absi(d.x)
	var n := absi(d.y) if steep else absi(d.x)
	var m := d.x if steep else d.y
	if n == 0 or alpha < 0.12:
		return
	col = _solid(col)
	if dash > 0:
		gap += int((1.0 - clampf(alpha, 0.0, 1.0)) * 4.0)
	if alpha < 0.5 and thick > 2:
		thick -= 2
	var sgn := 1 if (d.y if steep else d.x) >= 0 else -1
	var period := dash + gap if dash > 0 else n + 1
	var on := dash if dash > 0 else n + 1
	begin(ci)
	var k0 := 0
	while k0 <= n:
		var k1 := mini(k0 + on - 1, n)
		# (this dash, cut where the line steps a pixel sideways)
		var k := k0
		while k <= k1:
			var off := roundi(float(m) * k / n)
			var e := k1
			if m != 0:
				# (the last step with the same sideways pixel)
				e = clampi(int(ceil((absi(off) + 0.5) * n / absf(m))) - 1, k, k1)
			_run(ci, p, steep, sgn, k, e, off, thick, col, core)
			k = e + 1
		k0 += period
	end(ci)


static func _run(ci: CanvasItem, p: Vector2i, steep: bool, sgn: int, k0: int, k1: int, off: int, thick: int, col: Color, core: Color) -> void:
	var along0 := (p.y if steep else p.x) + sgn * k0
	var along1 := (p.y if steep else p.x) + sgn * k1
	var lo := mini(along0, along1)
	var len_ := absi(along1 - along0) + 1
	var side := (p.x if steep else p.y) + off - thick / 2
	if steep:
		ci.draw_rect(Rect2(side, lo, thick, len_), col)
		if core.a > 0.0:
			ci.draw_rect(Rect2(side + thick / 2, lo, 1, len_), core)
	else:
		ci.draw_rect(Rect2(lo, side, len_, thick), col)
		if core.a > 0.0:
			ci.draw_rect(Rect2(lo, side + thick / 2, len_, 1), core)
	quads += 1


## A zap: a line from `a` to `b` in pieces of four pixels that jump a pixel or two to the side
## (the same jumps every frame it lives: by its place, not by chance): white with the colour
## under it. Two rectangles a piece.
static func zap(ci: CanvasItem, a: Vector2, b: Vector2, col: Color) -> void:
	var p := bp(a)
	var q := bp(b)
	var d := q - p
	var steep := absi(d.y) > absi(d.x)
	var n := absi(d.y) if steep else absi(d.x)
	var m := d.x if steep else d.y
	if n == 0:
		return
	col = _solid(col)
	var sgn := 1 if (d.y if steep else d.x) >= 0 else -1
	begin(ci)
	var k := 0
	while k <= n:
		var e := mini(k + 3, n)
		var seg := k / 4
		var jog := ((seg * 7 + p.x + p.y) % 5) - 2 if k > 0 and e < n else 0
		var off := roundi(float(m) * (k + e) / (2.0 * n)) + jog
		_run(ci, p, steep, sgn, k, e, off, 1, WHITE, Color(0, 0, 0, 0))
		_run(ci, p, steep, sgn, k, e, off + 1, 1, col, Color(0, 0, 0, 0))
		k = e + 1
	end(ci)


static var _spots: Array[Vector2] = []


## Where familiar `k` is drawn (view only; the Core's place does not change): beside the hero,
## never in front of or behind his figure (a small thing there is lost against him: it is moved
## sideways out of the column he stands in), and clear of the familiars before it.
const FAMILIAR_SIDE := 16.0
static func familiar_spot(k: int, at: Vector2, hero: Vector2) -> Vector2:
	if k == 0:
		_spots.clear()
	var d := at - hero
	if absf(d.x) < FAMILIAR_SIDE and d.y > -36.0 and d.y < 16.0:
		var side := signf(d.x) if absf(d.x) > 1.0 else (1.0 if k % 2 == 0 else -1.0)
		at.x = hero.x + side * FAMILIAR_SIDE
	for pass_ in 2:
		for q in _spots:
			var e := at - q
			if e.length() < FAMILIAR_APART:
				# (apart, and still out of the hero's column)
				var dir := e.normalized() if e.length() > 0.5 else Vector2.from_angle(1.0 + 2.1 * k)
				if absf(at.x - hero.x) <= FAMILIAR_SIDE + 0.5:
					dir = Vector2(0.0, 1.0 if dir.y >= 0.0 else -1.0) if absf(dir.y) > 0.3 else Vector2(signf(at.x - hero.x), 0.0)
				at = q + dir * FAMILIAR_APART
	_spots.append(at)
	return at
