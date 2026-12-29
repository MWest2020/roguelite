class_name AUi
extends RefCounted
## Style A's HUD and menu drawing (docs/reference/style-a.md §11): everything a HUD or menu
## canvas draws lands on whole pixels of the 640x360 buffer. The view code keeps its 480x270
## layout units (one unit is 4/3 pixel), so a rectangle given in layout units is snapped corner by
## corner, a line one unit thin is one pixel, and a border is drawn as four one-pixel rectangles
## (never `draw_rect(..., false, 1.0)`, which lies between pixels). Colours are flat: a plate
## that the game's own look draws half see-through is opaque here (the palette pass would turn a
## blend into a pattern, and the HUD has no dither).
##
## With the look off every function here draws exactly what the game drew before (the same
## draw_rect call), so the HUD's own tests see no change.

## One buffer pixel in layout units.
const PX := 0.75
## Palette colours the theme's 22 tokens do not name (art/stylea/palette.json).
const TERMINAL_BG := Color("#16382B")
const DEEP := Color("#0B0E14")
const PAPER_SHADE := Color("#C4C8CC")
const PAPER_EDGE := Color("#C8B48E")
const PLAYER_DARK := Color("#8A3A0C")
const PLAYER_DEEP := Color("#72301A")
const VIOLET_LIGHT := Color("#D9B0FF")
const VIOLET_DARK := Color("#3F2578")
const RED_DARK := Color("#5A1A26")
const TEAL_DARK := Color("#0C5F6B")
## The inside of a personnel file (a lighter step of the desk beige).
const FILE_SHEET := Color("#E0CBA3")
## The menu screens' office after hours: the wall, the floor's tiles and their joints.
const WALL_DARK := Color("#15242D")
const FLOOR_TILE := Color("#213845")
const FLOOR_JOINT := Color("#15242D")
## A label on a dark panel (7:1 on the night blue).
const LABEL := Color("#99AFBA")
## The bar under a menu's picked line (the player's orange, a fifth of it over the panel).
const PICK := Color("#4B3F3A")


static func on() -> bool:
	return GameView.style_a


## `r` on the buffer's pixels: each corner to its nearest pixel, never thinner than one pixel
## where the rectangle has a size.
static func snap(r: Rect2) -> Rect2:
	var a := (r.position * GameView.A_K).round()
	var b := (r.end * GameView.A_K).round()
	if r.size.x > 0.0 and b.x <= a.x:
		b.x = a.x + 1.0
	if r.size.y > 0.0 and b.y <= a.y:
		b.y = a.y + 1.0
	return Rect2(a / GameView.A_K, (b - a) / GameView.A_K)


## A rectangle given in buffer pixels, as layout units.
static func px_rect(x: float, y: float, w: float, h: float) -> Rect2:
	return Rect2(x * PX, y * PX, w * PX, h * PX)


## A layout point as whole buffer pixels.
static func to_px(p: Vector2) -> Vector2:
	return (p * GameView.A_K).round()


## A colour as the HUD shows it in style A: opaque (a plate at half or more), or not at all.
static func flat(col: Color) -> Color:
	return Color(col, 1.0 if col.a >= 0.4 else 0.0)


## A filled rectangle.
static func fill(ci: CanvasItem, r: Rect2, col: Color) -> void:
	if not GameView.style_a:
		ci.draw_rect(r, col)
		return
	var c := flat(col)
	if c.a > 0.0:
		ci.draw_rect(snap(r), c)


## A filled rectangle that keeps its alpha in style A too (a dim over the room, a flash).
static func veil(ci: CanvasItem, r: Rect2, col: Color) -> void:
	ci.draw_rect(snap(r) if GameView.style_a else r, col)


## A border: one pixel wide, inside `r`.
static func frame(ci: CanvasItem, r: Rect2, col: Color, width := 1.0) -> void:
	if not GameView.style_a:
		ci.draw_rect(r, col, false, width)
		return
	var s := snap(r)
	var c := flat(col)
	if c.a <= 0.0:
		return
	# (a width of 2 is two pixels, anything thinner one)
	var t := maxf(roundf(width), 1.0) * PX
	ci.draw_rect(Rect2(s.position, Vector2(s.size.x, t)), c)
	ci.draw_rect(Rect2(s.position.x, s.end.y - t, s.size.x, t), c)
	ci.draw_rect(Rect2(s.position.x, s.position.y + t, t, s.size.y - 2.0 * t), c)
	ci.draw_rect(Rect2(s.end.x - t, s.position.y + t, t, s.size.y - 2.0 * t), c)


## Style A's panel: `box` snapped, a one-pixel ink line outside it, a one-pixel border of `edge`
## inside it, flat `bg` within. Returns the snapped box.
static func panel(ci: CanvasItem, box: Rect2, bg: Color, edge: Color, ink := Color("#14121C")) -> Rect2:
	var s := snap(box)
	ci.draw_rect(s.grow(PX), ink)
	ci.draw_rect(s, edge)
	ci.draw_rect(s.grow(-PX), Color(bg, 1.0))
	return s


## Style A's menu frame (the gate's third round: "menus lack material"): the screen of one of
## the office's beige monitors. Round `box` a bezel of six pixels in the furniture's beige, two
## pixels of it lit along the top and left and two in shade along the bottom and right, an ink
## line outside and inside, a green power light at the bottom right; within, `bg` in a
## one-pixel line of `edge`. With `inside` the bezel is drawn within `box` (for a panel that
## already fills the screen). Returns the screen's rectangle.
const BEZEL := Color("#C8B48E")
const BEZEL_LIGHT := Color("#E0CBA3")
const BEZEL_SHADE := Color("#937A5D")
static func bezel(ci: CanvasItem, box: Rect2, bg: Color, edge: Color, inside := false) -> Rect2:
	var s := snap(box)
	var out := s if inside else s.grow(7.0 * PX)
	var scr := s.grow(-7.0 * PX) if inside else s
	ci.draw_rect(out.grow(PX), Color("#14121C"))
	ci.draw_rect(out, BEZEL)
	ci.draw_rect(Rect2(out.position, Vector2(out.size.x, 2.0 * PX)), BEZEL_LIGHT)
	ci.draw_rect(Rect2(out.position, Vector2(2.0 * PX, out.size.y)), BEZEL_LIGHT)
	ci.draw_rect(Rect2(out.position.x, out.end.y - 2.0 * PX, out.size.x, 2.0 * PX), BEZEL_SHADE)
	ci.draw_rect(Rect2(out.end.x - 2.0 * PX, out.position.y, 2.0 * PX, out.size.y), BEZEL_SHADE)
	ci.draw_rect(Rect2(out.position, Vector2(2.0 * PX, PX)), BEZEL_LIGHT)
	ci.draw_rect(Rect2(out.end.x - 7.0 * PX, out.end.y - 5.0 * PX, 3.0 * PX, 2.0 * PX), Color("#9BE564"))
	ci.draw_rect(scr.grow(PX), Color("#14121C"))
	ci.draw_rect(scr, edge)
	ci.draw_rect(scr.grow(-PX), Color(bg, 1.0))
	return scr


## A texture with its top left corner on a buffer pixel.
static func tex(ci: CanvasItem, t: Texture2D, at: Vector2, tint := Color.WHITE) -> void:
	if t == null:
		return
	ci.draw_texture(t, GameView.snap(at) if GameView.style_a else at, tint)


## A one-pixel ring of whole buffer pixels round the layout point `c`, radius `r` layout units
## (`thick` pixels inwards).
static func ring(ci: CanvasItem, c: Vector2, r: float, col: Color, thick := 1) -> void:
	var o := to_px(c)
	var runs := PixelDraw.ring_runs(maxi(int(round(r * GameView.A_K)), 1), maxi(thick, 1), 0)
	for k in range(0, runs.size(), 3):
		ci.draw_rect(Rect2((o.x + runs[k + 1]) * PX, (o.y + runs[k]) * PX, (runs[k + 2] - runs[k + 1] + 1) * PX, PX), col)


## A filled disc of whole buffer pixels round the layout point `c`, radius `r` layout units.
static func disc(ci: CanvasItem, c: Vector2, r: float, col: Color) -> void:
	var o := to_px(c)
	var ri := maxi(int(round(r * GameView.A_K)), 1)
	var rr := (float(ri) + 0.5) * (float(ri) + 0.5)
	for y in range(-ri, ri + 1):
		var w := int(floor(sqrt(maxf(rr - float(y * y), 0.0))))
		ci.draw_rect(Rect2((o.x - w) * PX, (o.y + y) * PX, (2 * w + 1) * PX, PX), col)


## A small picture from rows of letters (`legend`: letter -> colour), one letter a buffer pixel,
## its top left at the layout point `at`.
static func stamp(ci: CanvasItem, at: Vector2, rows: PackedStringArray, legend: Dictionary) -> void:
	var o := to_px(at)
	for y in rows.size():
		var row := rows[y]
		var x := 0
		while x < row.length():
			var ch := row[x]
			var x1 := x + 1
			while x1 < row.length() and row[x1] == ch:
				x1 += 1
			if legend.has(ch):
				ci.draw_rect(Rect2((o.x + x) * PX, (o.y + y) * PX, (x1 - x) * PX, PX), legend[ch])
			x = x1
