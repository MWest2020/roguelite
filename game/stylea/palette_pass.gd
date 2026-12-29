class_name PalettePass
extends CanvasLayer
## Style A's last pass (docs/reference/style-a.md §2): every screen pixel goes to its nearest
## colour of the 103-colour palette, through a look-up picture (stylea/palette-lut.png, written by
## art/stylea/palette.py: 64 x 64 x 64 cells laid out 4096 x 64, x = r + 64 * b, y = g).
## A pixel that is on the palette already passes unchanged (its cell maps to itself). One that is
## not (a light, a tint, a flash, art not yet converted) gets an ordered 4 x 4 dither of about one
## cell before the look-up, so a soft glow becomes a pattern of two palette colours, not a band.
## It sits above everything, the HUD and the menus too: the screen never shows a colour off the palette.

const SHADER := "shader_type canvas_item;
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture, filter_nearest, repeat_disable;
uniform sampler2D lut : filter_nearest, repeat_disable;
uniform float dither = 0.028;
uniform bool plain = false;
const float BAYER[16] = float[](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
vec3 look(vec3 c) {
	vec3 q = floor(clamp(c, 0.0, 1.0) * 63.999);
	return texture(lut, (vec2(q.r + 64.0 * q.b, q.g) + 0.5) / vec2(4096.0, 64.0)).rgb;
}
void fragment() {
	vec3 c = texture(screen, SCREEN_UV).rgb;
	if (plain) {
		COLOR = vec4(c, 1.0);
	} else {
	vec3 p = look(c);
	vec3 d = abs(p - c);
	if (max(d.r, max(d.g, d.b)) > 0.006) {
		ivec2 at = ivec2(FRAGCOORD.xy);
		float b = BAYER[(at.y % 4) * 4 + (at.x % 4)] / 16.0 - 0.47;
		p = look(c + vec3(b * dither));
	}
	COLOR = vec4(p, 1.0);
	}
}"

var _rect: ColorRect
var _web: JavaScriptObject
var _t := 0.0


func _ready() -> void:
	if OS.has_feature("web"):
		_web = JavaScriptBridge.get_interface("window")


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


static func make(pack: ThemePack) -> PalettePass:
	var path := pack.dir + (ThemePack.STYLE_DIR % pack.style) + "palette-lut.png"
	if not ResourceLoader.exists(path):
		return null
	var p := PalettePass.new()
	p.name = "PalettePass"
	p.layer = 120
	var sh := Shader.new()
	sh.code = SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("lut", load(path))
	# (a measurement only: `?pass=copy` in a Web preview reads the screen and writes it back as it is)
	if OS.has_feature("web") and str(JavaScriptBridge.eval("new URLSearchParams(window.location.search).get('pass') || ''", true)) == "copy":
		m.set_shader_parameter("plain", true)
	p._rect = ColorRect.new()
	p._rect.material = m
	p._rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p._rect.position = Vector2(-8, -8)
	p._rect.size = Vector2(GameView.SIZE) + Vector2(16, 16)
	p.add_child(p._rect)
	return p


## The palette as colours, for a test or a tool (the 103 x 1 picture beside the look-up).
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
