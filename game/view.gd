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
## stays put, so a world point drawn by the HUD goes through to_view().
static var cam := Vector2.ZERO


## Style A (docs/reference/style-a.md): the game drawn on a 640x360 pixel grid. The layout stays
## the game's own 480x270 (every position, size and font in the view code is in those units); the
## window's canvas is laid 4/3 larger over a 640x360 buffer. Art made for style A has 4/3 as many
## pixels as the layout says (ThemePack.texture gives it its layout size), so it lands on the
## buffer pixel for pixel; art not yet converted is drawn 4/3 larger and stays playable.
const A_SIZE := Vector2i(640, 360)
const A_K := 4.0 / 3.0
static var style_a := false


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
	ci.draw_set_transform(snap(at), 0.0, Vector2(1.0 / A_K, 1.0 / A_K))
	ci.draw_string(font, Vector2.ZERO, s, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, colour)
	ci.draw_set_transform(Vector2.ZERO)


static func text_size(font: Font, s: String, font_size: int) -> Vector2:
	return font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size) * tk()


static func to_screen(world: Vector2) -> Vector2:
	return snap(world * SCALE + OFFSET)


static func to_screen_f(world: Vector2) -> Vector2:
	return world * SCALE + OFFSET


## Where a world point shows on the screen (for the HUD, which does not move with the camera).
static func to_view(world: Vector2) -> Vector2:
	return to_screen(world) - cam


## The room's own size in game pixels (larger than SIZE in a big hall).
static func room_px(room: RoomLayout) -> Vector2:
	return Vector2(room.screen.size) * SCALE if room != null else Vector2(SIZE)


static func to_world(screen: Vector2) -> Vector2:
	return (screen - OFFSET) / SCALE


static func rect(world: Rect2) -> Rect2:
	var a := to_screen(world.position)
	var b := to_screen(world.end)
	return Rect2(a, b - a)
