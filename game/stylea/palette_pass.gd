class_name PalettePass
extends Node
## Style A's last pass (docs/reference/style-a.md §2): every screen pixel goes to its nearest
## colour of the palette, through a look-up picture (stylea/palette-lut.png, written by
## art/stylea/palette.py: 64 x 64 x 64 cells laid out 4096 x 64, x = r + 64 * b, y = g).
## A pixel that is on the palette already passes unchanged (its cell maps to itself). One that is
## not (a light, a tint, a flash, art not yet converted) gets an ordered 4 x 4 dither of about one
## cell before the look-up, so a soft glow becomes a pattern of two palette colours, not a band.
## It comes after everything, the HUD and the menus too: the screen never shows a colour that is
## not on the palette.
##
## How it reaches the screen (phase 1c). The game draws into the window's own 640 x 360 picture
## as before, but that picture no longer goes to the screen itself. A second picture of the same
## size, known to the rendering server only (no node, no part of the scene), holds one rectangle:
## the game's picture drawn through the look-up. That second picture is what the window shows, on
## the same rectangle of the screen the window worked out for the game's (whole-number or
## fractional stretch, black bars). So the pass is one textured draw; before, it was a
## rectangle on a layer above the game that read the screen back (a copy of the whole picture,
## then the draw), which cost a quarter of the frame rate where there is no GPU.
## Nothing of the scene moves: the window, its stretch, the canvas, every node and all input are
## what they were. Only what reads the finished picture (a screenshot, a recording) must ask
## shot() for it, because the window's own picture is the one before the palette.
##
## `--pass=screen` (`?pass=screen` in a Web preview) is the old way, kept to measure against;
## `--pass=copy` / `?pass=copy` draws the picture through without the look-up.

const LOOK := "
uniform sampler2D lut : filter_nearest, repeat_disable;
uniform float dither = 0.028;
uniform bool plain = false;
const float BAYER[16] = float[](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
vec3 look(vec3 c) {
	vec3 q = floor(clamp(c, 0.0, 1.0) * 63.999);
	return texture(lut, (vec2(q.r + 64.0 * q.b, q.g) + 0.5) / vec2(4096.0, 64.0)).rgb;
}
vec3 shade(vec3 c, ivec2 at) {
	if (plain) {
		return c;
	}
	vec3 p = look(c);
	vec3 d = abs(p - c);
	if (max(d.r, max(d.g, d.b)) > 0.006) {
		float b = BAYER[(at.y % 4) * 4 + (at.x % 4)] / 16.0 - 0.47;
		p = look(c + vec3(b * dither));
	}
	return p;
}
"
## The game's picture, drawn once through the look-up (the pixel's place counted from the top
## left of the picture, as the screen has it).
const SHADER := "shader_type canvas_item;
render_mode unshaded, blend_disabled;
" + LOOK + "
void fragment() {
	COLOR = vec4(shade(texture(TEXTURE, UV).rgb, ivec2(UV / TEXTURE_PIXEL_SIZE)), 1.0);
}"
## Phase 3, the world zoomed (world_zoom.gd): the window's picture is the HUD alone on a see-through
## ground (its colours premultiplied, as a see-through picture is drawn), the world's is its own
## buffer. The world goes through the look-up once at its own 544 x 306 (a picture of its own,
## `_wtarget`, drawn with SHADER: code review M2, the look-up per screen pixel cost 9x the work at
## 1080p, 36x at 4K). This draw then lays the HUD over the world shown `zoom` times as large, at the
## resolution of the target (the screen's), each screen pixel taking the world's pixel and the HUD's
## pixel at its centre: where the HUD is not, the world's finished pixel as it is (one fetch); where
## it is, the HUD (and under a see-through HUD the world before the look-up) through the look-up. The
## dither's cells are the picture's own pixels: the world's under a world pixel and wherever the world
## shows through (code review L3: one block of the world one colour under a veil too), the HUD's under
## the HUD.
const SHADER_ZOOM := "shader_type canvas_item;
render_mode unshaded, blend_disabled;
" + LOOK + "
uniform sampler2D world : filter_nearest, repeat_disable;
uniform sampler2D world_raw : filter_nearest, repeat_disable;
uniform vec2 hud_size = vec2(640.0, 360.0);
uniform vec2 world_size = vec2(544.0, 306.0);
uniform float zoom = 1.0;
void fragment() {
	vec2 h = UV * hud_size;
	vec4 top = texture(TEXTURE, UV);
	ivec2 wi = clamp(ivec2(floor(h / zoom)), ivec2(0), ivec2(world_size) - 1);
	if (top.a < 0.002) {
		COLOR = vec4(texelFetch(world, wi, 0).rgb, 1.0);
	} else {
		vec3 under = texelFetch(world_raw, wi, 0).rgb;
		vec3 c = top.rgb + under * (1.0 - top.a);
		COLOR = vec4(shade(c, top.a > 0.999 ? ivec2(floor(h)) : wi), 1.0);
	}
}"
## The old way: a rectangle over the game that reads the screen back.
const SHADER_SCREEN := "shader_type canvas_item;
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture, filter_nearest, repeat_disable;
" + LOOK + "
void fragment() {
	COLOR = vec4(shade(texture(screen, SCREEN_UV).rgb, ivec2(FRAGCOORD.xy)), 1.0);
}"

var _material: ShaderMaterial
var _old_way := false
var _win: Window
## The second picture (a viewport of the rendering server), its canvas and the one rectangle.
var _target := RID()
var _canvas := RID()
var _item := RID()
var _size := Vector2i.ZERO
var _on_screen := Rect2i()
var _web: JavaScriptObject
var _t := 0.0
## Phase 3: while the world is zoomed, its buffer (world_zoom.gd) and the draw that lays the HUD over
## it; the size the target is drawn at (the screen's pixels of the game's rectangle, or for a
## picture taken from it, comp_scale times 640 x 360: a screenshot 3, a recording 2).
var _world: ViewportTexture = null
var _zoom_material: ShaderMaterial
## The world through the look-up at its own size (a viewport of the rendering server between the
## window's picture and the target: the world's buffer, the window's picture, this, the target).
var _wtarget := RID()
var _wcanvas := RID()
var _witem := RID()
var comp_scale := 0
var _comp := Vector2i.ZERO


## `how`: "" (the pass), "copy" (no look-up), "screen" (the old way). Null when the look has no
## look-up picture.
static func make(pack: ThemePack, how: String = "") -> PalettePass:
	var path := pack.dir + (ThemePack.STYLE_DIR % pack.style) + "palette-lut.png"
	if not ResourceLoader.exists(path):
		return null
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--pass=") and how.is_empty():
			how = a.trim_prefix("--pass=")
	var p := PalettePass.new()
	p.name = "PalettePass"
	p._old_way = how == "screen"
	var sh := Shader.new()
	sh.code = SHADER_SCREEN if p._old_way else SHADER
	p._material = ShaderMaterial.new()
	p._material.shader = sh
	p._material.set_shader_parameter("lut", load(path))
	p._material.set_shader_parameter("plain", how == "copy")
	if p._old_way:
		var layer := CanvasLayer.new()
		layer.layer = 120
		var rect := ColorRect.new()
		rect.material = p._material
		rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		rect.position = Vector2(-8, -8)
		rect.size = Vector2(GameView.SIZE) + Vector2(16, 16)
		layer.add_child(rect)
		p.add_child(layer)
	return p


## The finished picture of `host`'s screen as the player sees it (the buffer's own pixels, the
## palette applied): for a screenshot or a recording, after the frame is drawn.
static func shot(host: Node) -> Image:
	var p := host.get_node_or_null("PalettePass") as PalettePass
	if p != null and p._target.is_valid():
		return RenderingServer.texture_2d_get(RenderingServer.viewport_get_texture(p._target))
	return host.get_viewport().get_texture().get_image()


## Phase 3, the world zoomed: the world's own 544 x 306 through the look-up (its pixels 1:1, as the
## screen shows them larger), null when the world is not zoomed. For a figure's reel (main.gd _record).
static func world_shot(host: Node) -> Image:
	var p := host.get_node_or_null("PalettePass") as PalettePass
	if p != null and p._wtarget.is_valid():
		return RenderingServer.texture_2d_get(RenderingServer.viewport_get_texture(p._wtarget))
	return null


## True while the window shows the second picture (not in a test without a screen, not the old way).
func on_target() -> bool:
	return _target.is_valid()


## Phase 3: the world's own buffer while it is zoomed (null: as before, the window's picture alone).
func set_world(tex: ViewportTexture) -> void:
	_world = tex
	if tex != null and _zoom_material == null:
		var sh := Shader.new()
		sh.code = SHADER_ZOOM
		_zoom_material = ShaderMaterial.new()
		_zoom_material.shader = sh
		for k in ["lut", "plain"]:
			_zoom_material.set_shader_parameter(k, _material.get_shader_parameter(k))
	if tex != null:
		_zoom_material.set_shader_parameter("world_raw", tex)
		_zoom_material.set_shader_parameter("hud_size", Vector2(GameView.A_SIZE))
		_zoom_material.set_shader_parameter("world_size", Vector2(GameView.a_view_px()))
		_zoom_material.set_shader_parameter("zoom", GameView.A_ZOOM)
	_world_pass(tex)
	if _item.is_valid():
		RenderingServer.canvas_item_set_material(_item, (_zoom_material if tex != null else _material).get_rid())
	_size = Vector2i.ZERO
	_comp = Vector2i.ZERO
	_on_screen = Rect2i()
	_place()


## The world's own look-up pass (code review M2): on while the world is zoomed and the target is on
## the screen. The window's picture draws first (and the world's buffer, its child, before it), then
## this, then the target.
func _world_pass(tex: ViewportTexture) -> void:
	if not _target.is_valid() or _win == null:
		return
	var rs := RenderingServer
	var root := _win.get_viewport_rid()
	if tex == null:
		if _wtarget.is_valid():
			rs.viewport_set_parent_viewport(root, _target)
			_free_world_pass()
		return
	if not _wtarget.is_valid():
		var px := GameView.a_view_px()
		_wtarget = rs.viewport_create()
		rs.viewport_set_disable_3d(_wtarget, true)
		rs.viewport_set_size(_wtarget, px.x, px.y)
		rs.viewport_set_clear_mode(_wtarget, RenderingServer.VIEWPORT_CLEAR_NEVER)
		rs.viewport_set_update_mode(_wtarget, RenderingServer.VIEWPORT_UPDATE_ALWAYS)
		rs.viewport_set_default_canvas_item_texture_filter(_wtarget, RenderingServer.CANVAS_ITEM_TEXTURE_FILTER_NEAREST)
		_wcanvas = rs.canvas_create()
		rs.viewport_attach_canvas(_wtarget, _wcanvas)
		_witem = rs.canvas_item_create()
		rs.canvas_item_set_parent(_witem, _wcanvas)
		rs.canvas_item_set_material(_witem, _material.get_rid())
		rs.viewport_set_parent_viewport(_wtarget, _target)
		rs.viewport_set_parent_viewport(root, _wtarget)
		rs.viewport_set_active(_wtarget, true)
	rs.canvas_item_clear(_witem)
	rs.canvas_item_add_texture_rect(_witem, Rect2(Vector2.ZERO, Vector2(GameView.a_view_px())), tex.get_rid())
	rs.material_set_param(_zoom_material.get_rid(), "world", rs.viewport_get_texture(_wtarget))


func _free_world_pass() -> void:
	if not _wtarget.is_valid():
		return
	var rs := RenderingServer
	rs.viewport_set_active(_wtarget, false)
	rs.free_rid(_witem)
	rs.free_rid(_wcanvas)
	rs.free_rid(_wtarget)
	_witem = RID()
	_wcanvas = RID()
	_wtarget = RID()


func _ready() -> void:
	if OS.has_feature("web"):
		_web = JavaScriptBridge.get_interface("window")


func _enter_tree() -> void:
	_win = get_window()
	if _old_way or _win == null or DisplayServer.get_name() == "headless":
		return
	var rs := RenderingServer
	_target = rs.viewport_create()
	rs.viewport_set_disable_3d(_target, true)
	rs.viewport_set_clear_mode(_target, RenderingServer.VIEWPORT_CLEAR_NEVER)
	rs.viewport_set_update_mode(_target, RenderingServer.VIEWPORT_UPDATE_ALWAYS)
	rs.viewport_set_default_canvas_item_texture_filter(_target, RenderingServer.CANVAS_ITEM_TEXTURE_FILTER_NEAREST)
	_canvas = rs.canvas_create()
	rs.viewport_attach_canvas(_target, _canvas)
	_item = rs.canvas_item_create()
	rs.canvas_item_set_parent(_item, _canvas)
	rs.canvas_item_set_material(_item, _material.get_rid())
	# (the window's picture is drawn before a picture it is the child of: this frame's game, not
	# the last one's, goes through the look-up)
	rs.viewport_set_parent_viewport(_win.get_viewport_rid(), _target)
	rs.viewport_set_active(_target, true)
	_size = Vector2i.ZERO
	_on_screen = Rect2i()
	rs.frame_pre_draw.connect(_place)
	_place()


func _exit_tree() -> void:
	if not _target.is_valid():
		return
	var rs := RenderingServer
	rs.frame_pre_draw.disconnect(_place)
	var root := _win.get_viewport_rid()
	rs.viewport_attach_to_screen(_target, Rect2(), DisplayServer.INVALID_WINDOW_ID)
	rs.viewport_set_parent_viewport(root, RID())
	_free_world_pass()
	rs.viewport_set_update_mode(root, RenderingServer.VIEWPORT_UPDATE_WHEN_VISIBLE)
	# The window's own picture goes to the screen again (the window sets the rectangle itself the
	# next time its size or its stretch changes; leaving the look does that at once).
	if _on_screen.has_area():
		rs.viewport_attach_to_screen(root, _on_screen, _win.get_window_id())
	rs.free_rid(_item)
	rs.free_rid(_canvas)
	rs.free_rid(_target)
	_target = RID()


## Before every frame is drawn: the second picture as large as the window's, on the rectangle of
## the screen the window gave its own picture, and the window's own picture off the screen. The
## window puts its picture back on the screen whenever its size or its stretch changes (a resize,
## full screen, the touch layout's fractional stretch): this takes it off again before the frame.
func _place() -> void:
	if not _target.is_valid() or _win == null:
		return
	var rs := RenderingServer
	var root := _win.get_viewport_rid()
	var size := Vector2i(_win.get_visible_rect().size)
	# Where the window puts its picture: its transform to the screen without the canvas's own
	# (the 4/3 of the layout). In the stretch mode the game uses ("viewport") that is the margin
	# of the black bars and the scale of the picture.
	var t := _win.get_final_transform() * _win.global_canvas_transform.affine_inverse()
	# (phase 3, the world zoomed: the target is as large as the game's rectangle on the screen, or
	# comp_scale times the buffer for a picture taken from it)
	var comp := size
	if _world != null:
		comp = Vector2i(GameView.A_SIZE) * comp_scale if comp_scale > 0 else Vector2i((t.get_scale() * Vector2(size)).round())
	if (size != _size or comp != _comp) and size.x > 0 and size.y > 0 and comp.x > 0 and comp.y > 0:
		_size = size
		_comp = comp
		rs.viewport_set_size(_target, comp.x, comp.y)
		rs.canvas_item_clear(_item)
		rs.canvas_item_add_texture_rect(_item, Rect2(Vector2.ZERO, Vector2(comp)), rs.viewport_get_texture(root))
	var rect := Rect2i(Vector2i(t.origin.round()), Vector2i((t.get_scale() * Vector2(_size)).round()))
	rs.viewport_attach_to_screen(root, Rect2(), DisplayServer.INVALID_WINDOW_ID)
	rs.viewport_set_update_mode(root, RenderingServer.VIEWPORT_UPDATE_ALWAYS)
	if rect != _on_screen and rect.has_area():
		_on_screen = rect
		rs.viewport_attach_to_screen(_target, rect, _win.get_window_id())


## For a measurement from outside (a browser probe of a preview): the frame rate, twice a second.
func _process(delta: float) -> void:
	if _web == null:
		return
	_t += delta
	if _t >= 0.5:
		_t = 0.0
		_web.styleaFps = int(Engine.get_frames_per_second())
		var ticks = get_parent().get("ticks") if get_parent() != null else null
		_web.styleaTicks = int(ticks) if ticks != null else 0


## The palette as colours, for a test or a tool (the palette's picture beside the look-up, one
## pixel a colour).
static func colours(pack: ThemePack) -> PackedColorArray:
	var out := PackedColorArray()
	var path := pack.dir + (ThemePack.STYLE_DIR % "a") + "palette.png"
	if not ResourceLoader.exists(path):
		return out
	var img: Image = (load(path) as Texture2D).get_image()
	if img.is_compressed():
		img.decompress()
	for x in img.get_width():
		out.append(img.get_pixel(x, 0))
	return out
