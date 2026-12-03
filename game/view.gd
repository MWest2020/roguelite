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


static func to_screen(world: Vector2) -> Vector2:
	return (world * SCALE + OFFSET).round()


static func to_screen_f(world: Vector2) -> Vector2:
	return world * SCALE + OFFSET


static func to_world(screen: Vector2) -> Vector2:
	return (screen - OFFSET) / SCALE


static func rect(world: Rect2) -> Rect2:
	var a := to_screen(world.position)
	var b := to_screen(world.end)
	return Rect2(a, b - a)
