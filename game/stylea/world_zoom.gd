class_name StyleZoom
extends Node
## Style A, phase 3 (Mark, 30 Dec 2026: "de room 15% kleiner"): the world shown GameView.A_ZOOM
## times as large as the HUD, without a sprite drawn between pixels.
##
## How. The world's nodes stay where they are, in the game's one canvas, and draw as they always
## did: every sprite pixel on one pixel of a 640 x 360 grid. A second picture, a SubViewport on the
## same canvas (it shares the window's World2D), draws only the world (the canvas's cull masks: the
## HUD's nodes are on visibility layer HUD_LAYER, which this picture leaves out and the window's own
## picture alone shows), on a buffer of GameView.a_view_px() (544 x 306 at 20/17): the window of
## the room the camera (GameView.cam, whole buffer pixels) looks through. The window's own picture
## draws only the HUD, on a see-through ground. The palette pass (palette_pass.gd) puts the world
## through the look-up at its own size, then lays the two together in one draw, at the screen's own
## resolution: the HUD at its whole-number scale as
## before, the world's finished picture A_ZOOM times as large, each of its pixels a block of the
## screen's pixels (at 1920 x 1080 three or four across, 3.53 on average), sampled at the block's
## centre (no filtering, so no colour between two pixels and every colour still the palette's).
## Nothing is scaled before that: a figure's pixels are whole on its own buffer, and the world
## moves on that buffer in whole pixels, as before.
##
## Without a screen (a test) or without the palette pass there is no zoom: GameView.zoom_on stays
## false and everything is as before. `--no-zoom` / `?zoom=0` turns it off to compare.

## The visibility layer (bit) of the HUD's nodes while zoomed; the world keeps layer 1.
const HUD_LAYER := 2
const WORLD_LAYER := 1

## The camera's sums (main.gd `_update_zoom_cam`), here so a test runs them for every room shape and
## door (tests/unit/test_style_a.gd). The HUD's band over the top of the screen (hud.gd BAND, layout
## units, unzoomed); how far down what is seen under the band the camera keeps the hero (0.5: the
## middle); the walls round a closet's or hall's open part (layout units): each side, above (the
## back wall), below.
const BAND := 18.0
const FOCUS_Y := 0.6
const WALL := Vector3(12.0, 40.0, 6.0)

## The game's main node (its world's root, a Node2D) and whether a child of it is the HUD's
## (the HUD, the touch controls, the menus): main.gd's _zoom_hud_root.
var host: Node2D
var is_hud_root: Callable
var _vp: SubViewport
var _root: Viewport
var _root_mask := 0
var _root_clear := false


func _enter_tree() -> void:
	_root = host.get_viewport()
	_vp = SubViewport.new()
	_vp.name = "ZoomWorld"
	_vp.world_2d = _root.world_2d
	_vp.disable_3d = true
	_vp.transparent_bg = false
	_vp.size = GameView.a_view_px()
	_vp.canvas_cull_mask = WORLD_LAYER
	_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_vp.snap_2d_transforms_to_pixel = false
	_vp.snap_2d_vertices_to_pixel = _root.snap_2d_vertices_to_pixel
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_vp)
	_root_mask = _root.canvas_cull_mask
	_root_clear = _root.transparent_bg
	_root.canvas_cull_mask = HUD_LAYER
	_root.transparent_bg = true
	host.visibility_layer = WORLD_LAYER | HUD_LAYER
	for c in host.get_children():
		if is_hud_root.call(c):
			_mark(c)
	host.get_tree().node_added.connect(_added)
	GameView.zoom_on = true
	place()


func _exit_tree() -> void:
	if host.get_tree().node_added.is_connected(_added):
		host.get_tree().node_added.disconnect(_added)
	_root.canvas_cull_mask = _root_mask
	_root.transparent_bg = _root_clear
	host.visibility_layer = WORLD_LAYER
	for c in host.get_children():
		if is_hud_root.call(c):
			_mark(c, WORLD_LAYER)
	GameView.zoom_on = false
	GameView.cam = Vector2.ZERO


## The world's finished picture (544 x 306), for the palette pass.
func texture() -> ViewportTexture:
	return _vp.get_texture()


## Every frame after the camera moved: the world's buffer looks at GameView.cam (whole pixels).
func place() -> void:
	var at := (GameView.cam * GameView.A_K).round()
	_vp.global_canvas_transform = Transform2D(0.0, Vector2(GameView.A_K, GameView.A_K), 0.0, -at)


## A node of the HUD and everything under it on the HUD's layer (a CanvasLayer's items too: they
## draw on the window's picture).
func _mark(n: Node, layer := HUD_LAYER) -> void:
	if n is CanvasItem:
		(n as CanvasItem).visibility_layer = layer
	for c in n.get_children():
		_mark(c, layer)


## A node added later (a bubble's sprite, the title menu coming back) under one of the HUD's nodes.
func _added(n: Node) -> void:
	if not (n is CanvasItem or n is CanvasLayer):
		return
	var p := n
	while p != null and p != host:
		if p.get_parent() == host:
			if is_hud_root.call(p):
				_mark(n)
			return
		p = p.get_parent()


## Where the camera wants to stand (layout units, the top left of what is seen) with the hero (or a
## boss's pull) at `focus` in `room`, on a frame of `frame` layout units, the screen showing `vs` of
## them with `band` of that (from the top) under the HUD's band. The hero in the middle across and
## FOCUS_Y down under the band; never off the frame (0 .. frame - vs). In a closet or a hall the
## camera keeps to its open part and the doors, with their walls: what fits stands in the middle of
## what is seen; what does not follows the hero between its two walls (code review M1: both bounds
## inside the frame and the lower never above the upper, so the room never slides against the hero).
static func cam_want(room: RoomLayout, focus: Vector2, frame: Vector2, vs: Vector2, band: float) -> Vector2:
	var span := (frame - vs).max(Vector2.ZERO)
	var mid := Vector2(vs.x / 2.0, band + (vs.y - band) * FOCUS_Y)
	var want := (focus - mid).clamp(Vector2.ZERO, span)
	if room == null or room.shape.is_empty():
		return want
	var open := Rect2(room.open_rect)
	for d in room.doors.size():
		if room.has_door(d):
			open = open.merge(Rect2(room.doors[d]))
	var a := GameView.to_screen_f(open.position)
	var b := GameView.to_screen_f(open.end)
	var lo := Vector2(maxf(0.0, a.x - WALL.x), maxf(0.0, a.y - WALL.y))
	var hi := Vector2(minf(frame.x, b.x + WALL.x), minf(frame.y, b.y + WALL.z))
	var seen_lo := Vector2(0.0, band)
	for k in 2:
		if hi[k] - lo[k] <= vs[k] - seen_lo[k]:
			want[k] = clampf((lo[k] + hi[k]) / 2.0 - (seen_lo[k] + vs[k]) / 2.0, 0.0, span[k])
		else:
			# (a wall at the frame's top goes under the band, as in an ordinary room)
			var mn := clampf(lo[k] - seen_lo[k], 0.0, span[k])
			var mx := clampf(hi[k] - vs[k], mn, span[k])
			want[k] = clampf(focus[k] - mid[k], mn, mx)
	return want
