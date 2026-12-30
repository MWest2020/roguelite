class_name GameView
extends RefCounted
## World units to game pixels (style guide §10). The Core simulates in world units: the room is
## 960x540 units (RoomLayout), speeds are units per second, radii are units. The game draws on a
## 480x270 pixel grid, scaled by whole numbers to the window (4x = 1920x1080), so one game pixel
## is two world units. Sprites are drawn at their own pixel size, never scaled: a 44 px character
## is 44 game pixels high, which gives the frame-A proportions (a character about a sixth of the
## screen high). Positions are rounded to whole game pixels, so nothing sits between pixels.

const SIZE := Vector2i(480, 270)
const SCALE := 0.5
## The room sits 6 px lower than a plain half-scale copy: the HUD band gets 18 px, the front wall
## a 6 px strip at the bottom of the screen.
const OFFSET := Vector2(0, 6)
## Lore round 3 (Mark, 27 Dec 2026: "Misschien de kamer groter"): in a room larger than the screen
## the world layers move by this much (game pixels, whole); main.gd sets it every frame. The HUD
## stays put, so a world point drawn by the HUD goes through to_view(). While style A's world is
## zoomed (A_ZOOM) it is the top left of the room's window on the screen, on whole buffer pixels, in
## every room, and the world's own buffer moves by it (world_zoom.gd), not the world's nodes.
static var cam := Vector2.ZERO


## Style A (docs/reference/style-a.md): the game drawn on a 640x360 pixel grid. The layout stays
## the game's own 480x270 (every position, size and font in the view code is in those units); the
## window's canvas is laid 4/3 larger over a 640x360 buffer. Art made for style A has 4/3 as many
## pixels as the layout says (ThemePack.texture gives it its layout size), so it lands on the
## buffer pixel for pixel; art not yet converted is drawn 4/3 larger and stays playable.
const A_SIZE := Vector2i(640, 360)
const A_K := 4.0 / 3.0
static var style_a := false

## Phase 3 (Mark, 30 Dec 2026, on floors 2-4: "de room 15% kleiner, maar zeker de goede richting"):
## style A's world is shown A_ZOOM times as large as the HUD, so the room on the screen is 1 / A_ZOOM
## of what it was (17/20 = 85%: a window of 544 x 306 of the room's 640 x 360 pixels) and every figure
## reads larger. Presentation only: the Core, its rooms, its units and the seeds are untouched.
## The world is drawn on its own buffer of A_VIEW pixels, pixel for pixel as before (game/stylea/
## world_zoom.gd), and that finished picture is laid over the HUD's 640 x 360 in the palette pass's
## one draw at the screen's own resolution (game/stylea/palette_pass.gd). 1.0 turns it off (the
## look as it was before). The one tunable number: 20/17 makes the world's window a whole 544 x 306.
const A_ZOOM := 20.0 / 17.0
## True while the world is shown zoomed (style A with the palette pass on a screen, the zoom on).
static var zoom_on := false


## The world's buffer in pixels while zoomed: the part of the 640 x 360 picture of the room that the
## screen shows (544 x 306 at 20/17).
static func a_view_px() -> Vector2i:
	return Vector2i((Vector2(A_SIZE) / A_ZOOM).round())


## How much larger the world shows than the HUD's layout (1 unless zoomed).
static func vk() -> float:
	return A_ZOOM if zoom_on else 1.0


## The room's layout units the screen shows (SIZE unless zoomed).
static func view_size() -> Vector2:
	return Vector2(SIZE) / vk()


## Where a point of the world's layout (to_screen's units, what a world layer draws at) shows on the
## screen, in the HUD's layout units.
static func l_to_view(l: Vector2) -> Vector2:
	return (l - cam) * vk()


## The point of the world's layout under a point of the screen (the HUD's layout units).
static func view_to_l(v: Vector2) -> Vector2:
	return v / vk() + cam


## Turns style A's screen on or off for `win` (the game's window). Off puts the 480x270 grid back.
static func set_style_a(win: Window, on: bool) -> void:
	style_a = on
	if win == null:
		return
	win.content_scale_size = A_SIZE if on else SIZE
	win.global_canvas_transform = Transform2D(0.0, Vector2(A_K, A_K), 0.0, Vector2.ZERO) if on else Transform2D.IDENTITY
	# The engine's own snap rounds every node to whole layout units before the canvas is laid 4/3
	# larger, which would put style A sprites back on the 480x270 grid: the view code snaps itself
	# (snap(), to_screen()), on the buffer's pixels.
	win.snap_2d_transforms_to_pixel = not on if on else bool(ProjectSettings.get_setting("rendering/2d/snap/snap_2d_transforms_to_pixel", true))


## A layout position on the pixel grid in use: whole game pixels, or in style A whole buffer
## pixels (thirds and two-thirds of a layout pixel).
static func snap(p: Vector2) -> Vector2:
	return (p * A_K).round() / A_K if style_a else p.round()


## Text in style A: the pixel faces are drawn at the size the layout names, in buffer pixels (a
## text is three quarters of its layout size, so the letters are the same whole pixels on the
## 640x360 buffer as on the game's own grid). tk() is that factor for a measure of a font.
static func tk() -> float:
	return 1.0 / A_K if style_a else 1.0


static func text(ci: CanvasItem, font: Font, at: Vector2, s: String, font_size: int, colour: Color) -> void:
	if font == null:
		return
	if not style_a:
		ci.draw_string(font, at, s, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, colour)
		return
	var f := face(font, font_size)
	ci.draw_set_transform(snap(at), 0.0, Vector2(1.0 / A_K, 1.0 / A_K))
	ci.draw_string(f[0], Vector2.ZERO, s, HORIZONTAL_ALIGNMENT_LEFT, -1, f[1], colour)
	ci.draw_set_transform(Vector2.ZERO)


static func text_size(font: Font, s: String, font_size: int) -> Vector2:
	var f := face(font, font_size)
	var size: Vector2 = f[0].get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, f[1])
	if f[0] is FontVariation and not s.is_empty():
		# (the cell face's letter spacing is not counted after the last letter: its 8 pixels are)
		size.x += CELL_SPACING * f[1] / CELL_SIZE
	return size * tk()


## Style A (phase 1b): the big pixel face on its own grid. VT323 copies a terminal whose pixels
## were not square: its dots are a twentieth of the em wide and a twenty-fifth high, so at no size
## do both land on whole pixels, and at 20 (the menus' size) a row of dots is 0.8 pixel: letters
## come out with rows of uneven weight (at 16 and 32 no better). Drawn at 25 with its outlines
## 0.8 as wide, a dot is one pixel each way: the face's own 8 x 25 cell, as wide as at 20 and a
## quarter taller; at 50, two pixels a dot. face() gives the font and size to draw with for what
## the layout asks: [font, size]. Only this face changes, and only in style A: asked at 16 or 20
## it is the 8 x 25 cell, at 32 the 16 x 50 one.
## The small caps face (Silkscreen), set by the HUD and the menu screens when they load it.
static var caps_face: Font = null
## While true the big face stays the terminal face on its own cell: for a seed's code, where the
## caps face's Z and 2 (and S and 5) are near twins and a code must be copied without doubt.
static var code_face := false
const CELL_SIZE := 25
const CELL_SPACING := -2
static var _cell_faces := {}


static func face(font: Font, font_size: int) -> Array:
	if not style_a or font == null or font_size < 16 or font.get_font_name() != "VT323":
		return [font, font_size]
	# One type family (the gate's third round: the tall terminal face beside the wide caps face
	# read as two unrelated fonts): once the HUD or a menu has named the caps face, the big face
	# is the caps face at twice its size (16 for what is asked at 16 or 20, 32 at 32).
	if caps_face != null and not code_face:
		return [caps_face, 32 if font_size >= 30 else 16]
	var k := 2 if font_size >= 30 else 1
	var key := [font.get_instance_id(), k]
	if not _cell_faces.has(key):
		var v := FontVariation.new()
		v.base_font = font
		v.variation_transform = Transform2D(Vector2(0.8, 0.0), Vector2(0.0, 1.0), Vector2.ZERO)
		v.set_spacing(TextServer.SPACING_GLYPH, CELL_SPACING * k)
		_cell_faces[key] = v
	return [_cell_faces[key], CELL_SIZE * k]


## A font's ascent and descent as text() draws it, in layout units.
static func ascent(font: Font, font_size: int) -> float:
	var f := face(font, font_size)
	return f[0].get_ascent(f[1]) * tk()


static func descent(font: Font, font_size: int) -> float:
	var f := face(font, font_size)
	return f[0].get_descent(f[1]) * tk()


static func to_screen(world: Vector2) -> Vector2:
	return snap(world * SCALE + OFFSET)


static func to_screen_f(world: Vector2) -> Vector2:
	return world * SCALE + OFFSET


## Where a world point shows on the screen (for the HUD, which does not move with the camera; while
## the world is zoomed, scaled with it: a size the HUD measures off a figure is times vk()).
static func to_view(world: Vector2) -> Vector2:
	return l_to_view(to_screen(world))


## The room's own size in game pixels (larger than SIZE in a big hall).
static func room_px(room: RoomLayout) -> Vector2:
	return Vector2(room.screen.size) * SCALE if room != null else Vector2(SIZE)


static func to_world(screen: Vector2) -> Vector2:
	return (screen - OFFSET) / SCALE


static func rect(world: Rect2) -> Rect2:
	var a := to_screen(world.position)
	var b := to_screen(world.end)
	return Rect2(a, b - a)
