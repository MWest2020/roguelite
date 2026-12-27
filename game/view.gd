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


static func to_screen(world: Vector2) -> Vector2:
	return (world * SCALE + OFFSET).round()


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
