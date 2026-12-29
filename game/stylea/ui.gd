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
## A keys hint or another quiet line on a dark panel or the ink (phase 1c: the wall grey was
## too weak at 1x on a phone; this is two palette steps lighter, 7:1 on the night blue).
const HINT := Color("#99AFBA")
## A line that is off or not on offer (the wall grey's next step up, 4.7:1 on the night blue).
const OFF := Color("#828C91")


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


## Phase 1c, round 2 (the gate: "text on uneven lines"): a row height or a gap of `h` layout
## units as whole buffer pixels (10 units are 13 1/3 pixels: every row 13 apart, never 13 then
## 14). With the look off: `h`.
static func row(h: float) -> float:
	return roundf(h * GameView.A_K) * PX if GameView.style_a else h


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
## line outside and inside; within, `bg` in a one-pixel line of `edge`. With `inside` the bezel
## is drawn within `box` (for a panel that already fills the screen). Returns the screen's
## rectangle. (Phase 1c: no power light: one green pixel pair read as a stray pixel.)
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
	# (the two corners where light meets shade: a diagonal step, as on the furniture)
	ci.draw_rect(Rect2(out.end.x - 2.0 * PX, out.position.y, PX, PX), BEZEL_LIGHT)
	ci.draw_rect(Rect2(out.position.x, out.end.y - 2.0 * PX, PX, PX), BEZEL_LIGHT)
	ci.draw_rect(scr.grow(PX), Color("#14121C"))
	ci.draw_rect(scr, edge)
	ci.draw_rect(scr.grow(-PX), Color(bg, 1.0))
	return scr


## Phase 1c (the gate's fifth round: "two panel styles"): a card inside a screen or on the room
## in the same material as bezel(), three pixels of it: an ink line, a lit pixel along the top
## and left, a pixel of beige, a pixel of shade along the bottom and right, an ink line, then
## `bg` in a one-pixel line of `edge`. The bevel is drawn round `box` (snapped). Returns `box`.
static func card(ci: CanvasItem, box: Rect2, bg: Color, edge: Color) -> Rect2:
	var s := snap(box)
	var out := s.grow(4.0 * PX)
	ci.draw_rect(out.grow(PX), Color("#14121C"))
	ci.draw_rect(out, BEZEL)
	ci.draw_rect(Rect2(out.position, Vector2(out.size.x, PX)), BEZEL_LIGHT)
	ci.draw_rect(Rect2(out.position, Vector2(PX, out.size.y)), BEZEL_LIGHT)
	ci.draw_rect(Rect2(out.position.x + PX, out.end.y - PX, out.size.x - PX, PX), BEZEL_SHADE)
	ci.draw_rect(Rect2(out.end.x - PX, out.position.y + PX, PX, out.size.y - PX), BEZEL_SHADE)
	ci.draw_rect(s.grow(PX), Color("#14121C"))
	ci.draw_rect(s, edge)
	ci.draw_rect(s.grow(-PX), Color(bg, 1.0))
	return s


## A sheet of the office's paper (a memo, a briefing, a speech bubble, the petty-cash slip): the
## file sheet's warm beige in a one-pixel ink line, with `head` layout units of the desk beige
## along its top when asked. One paper for all of them (phase 1c: the stark white sheets read as
## a second UI). Returns the snapped sheet.
static func sheet(ci: CanvasItem, box: Rect2, head := 0.0) -> Rect2:
	var s := snap(box)
	ci.draw_rect(s.grow(PX), Color("#14121C"))
	ci.draw_rect(s, FILE_SHEET)
	if head > 0.0:
		var hh := roundf(head * GameView.A_K) * PX
		ci.draw_rect(Rect2(s.position, Vector2(s.size.x, hh)), BEZEL)
		ci.draw_rect(Rect2(s.position.x, s.position.y + hh, s.size.x, PX), BEZEL_SHADE)
	return s


## A screen with a title bar, as the pause menu's: bezel() round `box`, the bar `bar` layout
## units high in the slate with an ink line under it. Returns the screen's rectangle.
static func screen(ci: CanvasItem, box: Rect2, bg: Color, edge: Color, bar := 22.0) -> Rect2:
	var s := bezel(ci, box, bg, edge)
	if bar > 0.0:
		title_bar(ci, s, bar)
	return s


## The title bar of a screen `scr` (what bezel() returned): `h` layout units of the slate
## inside the screen's border, an ink line under it. Every screen that has a title has one.
static func title_bar(ci: CanvasItem, scr: Rect2, h: float) -> void:
	var b := snap(Rect2(scr.position.x, scr.position.y, scr.size.x, h))
	ci.draw_rect(Rect2(b.position + Vector2(PX, PX), b.size - Vector2(2.0 * PX, PX)), Color("#2B3140"))
	ci.draw_rect(Rect2(b.position.x + PX, b.end.y, b.size.x - 2.0 * PX, PX), Color("#14121C"))


## The look's figures (stylea/figures.json), opened once per theme pack, null when it has none.
static var _figs: StyleFigures = null
static var _figs_of: ThemePack = null
static func figures(pack: ThemePack) -> StyleFigures:
	if pack == null:
		return null
	if _figs_of != pack:
		_figs_of = pack
		_figs = StyleFigures.open(pack)
	return _figs


## A hero as the room draws it (the gate's fourth round: the menus showed the game's old strips):
## the style A figure of character `ch` (theme.json characters.list) with its soles at the
## layout point `feet`, `scale` times its pixels. `row` is the facing ("d" front, "s" side),
## `clip` and `k` the frame. False when the look has no figure for it (draw the old strip).
static func hero(ci: CanvasItem, pack: ThemePack, ch: Dictionary, feet: Vector2, row := "d", clip := "idle", k := 0, scale := 1) -> bool:
	var f := figures(pack)
	var id := StyleFigures.id_of(str(ch.get("id", "")))
	if f == null or not f.has(id):
		return false
	var m := f.meta(id)
	var src := f.region(id, row, clip, k)
	var foot := Vector2(float(m["foot"][0]), float(m["foot"][1])) * PX * scale
	ci.draw_texture_rect_region(f.texture(id), Rect2(GameView.snap(feet) - foot, src.size * scale), src)
	return true


## A hero's bust for a portrait: the head and shoulders of its front idle frame (28 x 26 of
## its pixels), `scale` times, in a one-pixel frame of `edge` on `bg`, its top left at `at`.
## Returns the framed size in layout units (zero when the look has no figure for it).
static func bust(ci: CanvasItem, pack: ThemePack, ch: Dictionary, at: Vector2, scale := 2, bg := Color("#2B3140"), edge := Color("#C8B48E")) -> Vector2:
	var f := figures(pack)
	var id := StyleFigures.id_of(str(ch.get("id", "")))
	if f == null or not f.has(id):
		return Vector2.ZERO
	var m := f.meta(id)
	var cell := f.region(id, "d", "idle", 0)
	var top := float(m["foot"][1]) - float(m.get("height", 50)) - 2.0
	var src := Rect2(cell.position + Vector2(float(m["foot"][0]) - 14.0, top) * PX, Vector2(28, 26) * PX)
	var o := GameView.snap(at)
	var size := src.size * scale
	ci.draw_rect(Rect2(o, size + Vector2(4, 4) * PX), Color("#14121C"))
	ci.draw_rect(Rect2(o + Vector2(PX, PX), size + Vector2(2, 2) * PX), edge)
	ci.draw_rect(Rect2(o + Vector2(2, 2) * PX, size), bg)
	ci.draw_texture_rect_region(f.texture(id), Rect2(o + Vector2(2, 2) * PX, size), src)
	return size + Vector2(4, 4) * PX


## Phase 1c, round 2 (the gate: "a second, narrow typeface appears for seeds"): a seed's code in
## the one caps face at twice its size, baseline starting at `at`. The seed alphabet has no 0,
## 1, I, L or O; what is left alike in this face (Z and 2, S and 5, B and 8) is kept apart by
## colour as well as shape: letters in `letters`, digits in DIGIT (or `digits`).
const DIGIT := Color("#A8F0FF")
static func code(ci: CanvasItem, font: Font, at: Vector2, code_text: String, font_size: int, letters: Color, digits := DIGIT) -> void:
	var was := GameView.code_face
	GameView.code_face = false
	var x := at.x
	for ch in code_text:
		GameView.text(ci, font, Vector2(x, at.y), ch, font_size, digits if ch.is_valid_int() else letters)
		x += GameView.text_size(font, ch, font_size).x
	GameView.code_face = was


## The width of code() in layout units.
static func code_w(font: Font, code_text: String, font_size: int) -> float:
	var was := GameView.code_face
	GameView.code_face = false
	var w := 0.0
	for ch in code_text:
		w += GameView.text_size(font, ch, font_size).x
	GameView.code_face = was
	return w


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
