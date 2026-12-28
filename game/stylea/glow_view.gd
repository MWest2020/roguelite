class_name StyleGlow
extends Node2D
## Style A's room light (docs/reference/style-a.md §4: "rooms are dark and cool, things that
## matter glow"): what gives light in the frame gives light here. An open door throws its violet
## beam across the floor, a live computer and the lore terminal a cool pool in front of them.
## Laid over the room and under the figures (a figure does not take the room's light).
## A light is a picture of one palette colour whose pixels thin out with distance by the ordered
## 4 x 4 pattern of §4 (a pixel is the light's colour or the floor's own: nothing is blended, so
## the tiles show through and no colour off the palette is asked for). Made once, on the buffer's
## pixels. View only: it reads the room, draws no random thing and changes nothing.

const BAYER := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
const BEAM := Color("#6B3FD8")
const SCREEN := Color("#12A5B0")
const TERMINAL := Color("#2458A6")
## The beam: buffer pixels long, half as wide at the door and at its end.
const BEAM_LEN := 104
const BEAM_HALF := Vector2(18, 58)
## A pool's half sizes in buffer pixels.
const POOL := Vector2i(34, 12)

## The game scene (main.gd): its `sim` is read every frame.
var host: Node
var _beam: ImageTexture
var _pools := {}


func _process(_delta: float) -> void:
	queue_redraw()


## A picture of `colour` where `cover.call(x, y)` (0-1) beats the ordered pattern.
static func _dithered(size: Vector2i, colour: Color, cover: Callable) -> ImageTexture:
	var img := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	for y in size.y:
		for x in size.x:
			var c: float = cover.call(x, y)
			if c > (BAYER[(y % 4) * 4 + (x % 4)] + 0.5) / 16.0:
				img.set_pixel(x, y, colour)
	var t := ImageTexture.create_from_image(img)
	t.set_size_override(Vector2i((Vector2(size) / GameView.A_K).round()))
	return t


func _beam_texture() -> ImageTexture:
	if _beam == null:
		var w := int(BEAM_HALF.y) * 2
		_beam = _dithered(Vector2i(w, BEAM_LEN), BEAM, func(x: int, y: int) -> float:
			var t := float(y) / BEAM_LEN
			var half := lerpf(BEAM_HALF.x, BEAM_HALF.y, t)
			var d := absf(x + 0.5 - w / 2.0) / half
			if d >= 1.0:
				return 0.0
			# Brightest at the threshold, thinning to nothing at the end and towards the sides.
			return (1.0 - t) * 0.8 * (1.0 - d * d * 0.6))
	return _beam


func _pool_texture(colour: Color) -> ImageTexture:
	if not _pools.has(colour):
		_pools[colour] = _dithered(POOL * 2, colour, func(x: int, y: int) -> float:
			var e := Vector2((x + 0.5 - POOL.x) / POOL.x, (y + 0.5 - POOL.y) / POOL.y).length()
			return clampf(1.0 - e, 0.0, 1.0) * 0.55)
	return _pools[colour]


func _draw() -> void:
	var sim: CoreSim = host.sim if host != null else null
	if sim == null or sim.room == null:
		return
	# (the ending's dark: the room objects are off, so is their light)
	var objects = host.get("_objects")
	if objects != null and objects.get("cinematic"):
		return
	var room := sim.room
	var floor_rect := GameView.rect(Rect2(room.inner))
	# A room with inner walls (a closet, a hall) keeps its light off them: no beam, no terminal pool.
	var plain := room.wall_blocks.is_empty()
	# The way on through the back wall: its beam falls into the room, wider the further it gets.
	if plain and sim.doors_open and room.doors.size() > 0 and room.door_mask & 1:
		var d := Rect2(room.doors[0])
		var t := _beam_texture()
		_clipped(t, GameView.to_screen(Vector2(d.get_center().x, d.end.y)) - Vector2(t.get_width() / 2.0, 0), floor_rect)
	# A computer that still stands lights the floor in front of it; the lore terminal too.
	for k in mini(room.breakable.size(), room.obstacles.size()):
		if room.breakable[k] != 0 and room.obstacles[k] != RoomLayout.GONE:
			_pool(Rect2(room.obstacles[k]), SCREEN, floor_rect)
	if plain and room.terminal >= 0 and room.terminal < room.obstacles.size() and room.obstacles[room.terminal] != RoomLayout.GONE:
		_pool(Rect2(room.obstacles[room.terminal]), TERMINAL, floor_rect)


## A pool on the floor at the foot of obstacle `o` (world units), only where the floor is.
func _pool(o: Rect2, colour: Color, floor_rect: Rect2) -> void:
	var t := _pool_texture(colour)
	_clipped(t, GameView.to_screen(Vector2(o.get_center().x, o.end.y + 4.0)) - t.get_size() / 2.0, floor_rect)


## Draws `t` with its top left at `at`, cut to `clip` (layout units).
func _clipped(t: Texture2D, at: Vector2, clip: Rect2) -> void:
	var r := Rect2(at, t.get_size()).intersection(clip)
	if r.has_area():
		draw_texture_rect_region(t, r, Rect2(r.position - at, r.size))
