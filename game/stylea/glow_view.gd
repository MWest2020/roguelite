class_name StyleGlow
extends Node2D
## Style A's room light (docs/reference/style-a.md §4: "rooms are dark and cool, things that
## matter glow"): what gives light in the frame gives light here. The open way on throws its
## violet beam across the floor and a halo on the wall round its frame, an open side or front door
## a short spill, every live screen (a breakable computer, the lore terminal, the monitors on the
## room kit's desks) a halo round it and a pool on the floor in front of its desk; the room falls
## dark towards its walls and corners, and furniture stands on a contact shadow.
##
## One pass, between the room's base and everything that stands in it (the furniture, the doors,
## the inner walls and the figures are drawn after it and do not take the room's light).
## The screen's last pass sends every pixel to the nearest palette colour, so a light blended in
## would come out as a dither mesh or a wrong hue. This pass does not blend: it REMAPS. Per pixel
## it works out the strength of the dark and of the strongest hue of light, brings each to a
## step, and looks up what the pixel's palette colour becomes at that step in a table
## (stylea/room/light.json, written by art/stylea/room/light.py: ramps picked by hand for the
## floor's and the wall's colours). A step is flat; the tiles and their joints stay apart in
## every step; only a seam of about four pixels between two steps is dithered (ordered 4 x 4).
## The floor's dark is worked out per tile, so its edge follows the joints.
##
## Cost: one rectangle the size of the room with a shader that reads the screen once and four
## small look-up pictures, and loops over at most 24 lights and 32 shadow rectangles given as
## numbers. No engine lights, no pictures built per room, nothing per pixel in GDScript.
## View only: it reads the room, draws no random thing and changes nothing.

const MAX_LIGHTS := 24
const MAX_SHADES := 32
## A light's kinds (the shader's): an ellipse, a beam out of a door, a glow round a box.
const ELLIPSE := 0.0
const BEAM := 1.0
const BOX := 2.0
## Where the floor begins under the back wall (buffer pixels; art/stylea/room/build.py WALL_FOOT + 1).
const FLOOR_Y := 76.0

const SHADER := "shader_type canvas_item;
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture, filter_nearest, repeat_disable;
uniform sampler2D lut : filter_nearest, repeat_disable;
uniform sampler2D idx : filter_nearest, repeat_disable;
uniform sampler2D remap : filter_nearest, repeat_disable;
uniform sampler2D pal : filter_nearest, repeat_disable;
uniform int n_lights = 0;
uniform vec4 la[24];
uniform vec4 lb[24];
uniform vec4 lc[24];
uniform int n_shades = 0;
uniform vec4 shades[32];
uniform vec4 room = vec4(16.0, 4.0, 624.0, 352.0);
uniform float wall_foot = 76.0;
uniform float lsteps[6];
uniform float dsteps[4];
uniform float seam = 2.0;
uniform float dim = 1.0;
varying vec2 px;
const float BAYER[16] = float[](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);

void vertex() {
	px = VERTEX * 4.0 / 3.0;
}

float falloff(float t) {
	return t < 0.25 ? 1.0 - 1.6 * t : (t < 0.5 ? 0.6 - (t - 0.25) * 1.332 : 0.267 * (1.0 - (t - 0.5) * 2.0));
}

float glow(vec4 a, vec4 b, vec4 c) {
	if (px.y < c.x || px.y >= c.y) {
		return 0.0;
	}
	if (b.x < 0.5) {
		float d = length((px - a.xy) / a.zw);
		return d < 1.0 ? b.z * pow(1.0 - d, 1.5) : 0.0;
	}
	if (b.x < 1.5) {
		// A beam: `a` the threshold's middle, half its width there and its length; b.w the side.
		vec2 r = px - a.xy;
		float u = b.w < 0.5 ? r.y : (b.w < 1.5 ? -r.x : (b.w < 2.5 ? -r.y : r.x));
		float v = (b.w < 0.5 || (b.w > 1.5 && b.w < 2.5)) ? r.x : r.y;
		if (u < 0.0) {
			return 0.0;
		}
		float wide = a.z + u * c.z;
		float off = clamp(abs(v) / max(wide, 1.0), 0.0, 1.0);
		float t = u / a.w * (1.0 + 0.28 * off * off);
		if (t > 1.0) {
			return 0.0;
		}
		float soft = 2.5 + 3.5 * smoothstep(0.33, 1.0, u / a.w);
		return b.z * falloff(t) * clamp((wide - abs(v)) / soft, 0.0, 1.0);
	}
	vec2 q = max(abs(px - a.xy) - a.zw, vec2(0.0));
	float d = length(q) / c.z;
	return d < 1.0 ? b.z * pow(1.0 - d, 1.5) : 0.0;
}

int index_of(vec3 c) {
	vec3 q = floor(clamp(c, 0.0, 1.0) * 63.999);
	ivec2 cell = ivec2(int(q.r + 64.0 * q.b), int(q.g));
	vec3 p = texelFetch(lut, cell, 0).rgb;
	q = floor(p * 63.999);
	return int(texelFetch(idx, ivec2(int(q.r + 64.0 * q.b), int(q.g)), 0).r * 255.0 + 0.5);
}

int to(int i, int row) {
	return int(texelFetch(remap, ivec2(i, row), 0).r * 255.0 + 0.5);
}

void fragment() {
	vec3 src = texture(screen, SCREEN_UV).rgb;
	ivec2 at = ivec2(FRAGCOORD.xy);
	float bayer = (BAYER[(at.y % 4) * 4 + (at.x % 4)] + 0.5) / 16.0;
	// The dark of the floor: one value per tile (32 x 28 from the floor's corner), so no edge of
	// it crosses a tile: a rounded rectangle that hugs the walls, a little uneven from tile to
	// tile. The back wall takes none (its worn corners are in its picture). Over it, flat: the
	// shadow along the back wall's foot and the side and front walls, and under furniture.
	float under = px.y - wall_foot;
	float dark = 0.0;
	if (under >= 0.0) {
		vec2 tile = floor(vec2(px.x - room.x, under) / vec2(32.0, 28.0));
		vec2 tc = vec2(room.x, wall_foot) + (tile + 0.5) * vec2(32.0, 28.0);
		vec2 e = abs(tc - vec2((room.x + room.z) * 0.5, (wall_foot + room.w) * 0.5)) / vec2((room.z - room.x) * 0.5, (room.w - wall_foot) * 0.5);
		float jit = fract(abs(sin(tile.x * 12.9898 + tile.y * 78.233) * 43758.5453)) - 0.5;
		e *= e;
		dark = clamp((sqrt(sqrt(e.x * e.x + e.y * e.y)) - 0.62) / 0.65 + jit * 0.12, 0.0, 0.85);
		if (under < 3.0) {
			dark = max(dark, 0.75);
		} else if (under < 6.0) {
			dark = max(dark, 0.5);
		}
		if (min(min(px.x - room.x, room.z - px.x), room.w - px.y) < 3.0) {
			dark = max(dark, 0.5);
		}
		for (int k = 0; k < n_shades; k++) {
			vec4 s = shades[k];
			if (px.x >= s.x && px.x < s.z && px.y >= s.y && px.y < s.w) {
				dark = 0.95;
			}
		}
	}
	int kd = 0;
	for (int k = 0; k < 4; k++) {
		if (dark >= dsteps[k]) {
			kd++;
		}
	}
	// The light: the strongest hue wins.
	vec3 lv = vec3(0.0);
	for (int k = 0; k < n_lights; k++) {
		float v = glow(la[k], lb[k], lc[k]);
		int h = int(lb[k].y + 0.5);
		if (h == 0) {
			lv.x += v;
		} else if (h == 1) {
			lv.y += v;
		} else {
			lv.z += v;
		}
	}
	lv = min(lv * dim, vec3(1.0));
	int hue = 0;
	float best = lv.x;
	if (lv.y > best) {
		hue = 1;
		best = lv.y;
	}
	if (lv.z > best) {
		hue = 2;
		best = lv.z;
	}
	float lw = fwidth(best) * seam;
	int kl = 0;
	for (int k = 0; k < 6; k++) {
		float t = lsteps[k];
		float w = max(min(lw, t * 0.5), 0.00001);
		if ((best - (t - w)) / (2.0 * w) > bayer) {
			kl++;
		}
	}
	if (kd == 0 && kl == 0) {
		COLOR = vec4(src, 1.0);
	} else {
		int i = index_of(src);
		if (kd > 0) {
			i = to(i, kd - 1);
		}
		if (kl > 0) {
			i = to(i, 4 + hue * 6 + kl - 1);
		}
		COLOR = vec4(texelFetch(pal, ivec2(i, 0), 0).rgb, 1.0);
	}
}"

## The game scene (main.gd): its `sim` and its layers are read every frame.
var host: Node
var pack: ThemePack
var _data := {}
var _mat: ShaderMaterial
var _hues := {}
var _rect := Rect2()
## The room kit's pieces of the room on screen (they do not change while the doors stay as they are).
var _kit: Array = []
var _kit_key := []


static func make(p: ThemePack, game: Node) -> StyleGlow:
	var data := p.style_json("room/light.json")
	var lut_path := p.dir + (ThemePack.STYLE_DIR % p.style) + "palette-lut.png"
	var colours := PalettePass.colours(p)
	if data.is_empty() or colours.is_empty() or not ResourceLoader.exists(lut_path):
		return null
	var g := StyleGlow.new()
	g.name = "StyleGlow"
	g.host = game
	g.pack = p
	g._data = data
	g._build(colours, load(lut_path))
	return g


## The look-up pictures: palette colour -> its index (a cell of the palette's own look-up cube),
## (index, row) -> index for every row of the table, and index -> colour.
func _build(colours: PackedColorArray, lut: Texture2D) -> void:
	var n := colours.size()
	var idx := Image.create_empty(4096, 64, false, Image.FORMAT_R8)
	var pal := Image.create_empty(n, 1, false, Image.FORMAT_RGBA8)
	for i in n:
		var c := colours[i]
		idx.set_pixel(c.r8 / 4 + 64 * (c.b8 / 4), c.g8 / 4, Color8(i, 0, 0))
		pal.set_pixel(i, 0, c)
	var rows: Array = []
	rows.append_array(_data["rows"]["dark"])
	var hues: Array = _data.get("hues", [])
	for h in hues.size():
		_hues[str(hues[h])] = float(h)
		rows.append_array(_data["rows"][hues[h]])
	var remap := Image.create_empty(n, rows.size(), false, Image.FORMAT_R8)
	for y in rows.size():
		for x in n:
			remap.set_pixel(x, y, Color8(int(rows[y][x]), 0, 0))
	var sh := Shader.new()
	sh.code = SHADER
	_mat = ShaderMaterial.new()
	_mat.shader = sh
	_mat.set_shader_parameter("lut", lut)
	_mat.set_shader_parameter("idx", ImageTexture.create_from_image(idx))
	_mat.set_shader_parameter("remap", ImageTexture.create_from_image(remap))
	_mat.set_shader_parameter("pal", ImageTexture.create_from_image(pal))
	_mat.set_shader_parameter("lsteps", PackedFloat32Array(_data["light_steps"]))
	_mat.set_shader_parameter("dsteps", PackedFloat32Array(_data["dark_steps"]))
	material = _mat
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST


func _process(_delta: float) -> void:
	var sim: CoreSim = host.sim if host != null else null
	if sim == null or sim.room == null or _mat == null:
		return
	var room := sim.room
	# The pass covers the room between its side walls, from the back wall's top to the front strip
	# (buffer pixels: 16 from each side, 4 from the top, 8 from the bottom).
	var size := GameView.room_px(room) * GameView.A_K
	var r := Rect2(16, 4, size.x - 32, size.y - 12)
	if r != _rect:
		_rect = r
		queue_redraw()
	_mat.set_shader_parameter("room", Vector4(r.position.x, r.position.y, r.end.x, r.end.y))
	var lights: Array = []
	var shades: Array = []
	# (the ending's dark: the room objects are off, so is their light)
	var objects = host.get("_objects")
	var off: bool = objects != null and objects.get("cinematic")
	if not off:
		_collect(sim, objects, lights, shades)
	var la: Array = []
	var lb: Array = []
	var lc: Array = []
	for k in MAX_LIGHTS:
		var l: Array = lights[k] if k < lights.size() else [Vector4.ZERO, Vector4.ZERO, Vector4.ZERO]
		la.append(l[0])
		lb.append(l[1])
		lc.append(l[2])
	var ss: Array = []
	for k in MAX_SHADES:
		ss.append(shades[k] if k < shades.size() else Vector4.ZERO)
	_mat.set_shader_parameter("n_lights", mini(lights.size(), MAX_LIGHTS))
	_mat.set_shader_parameter("la", la)
	_mat.set_shader_parameter("lb", lb)
	_mat.set_shader_parameter("lc", lc)
	_mat.set_shader_parameter("n_shades", mini(shades.size(), MAX_SHADES))
	_mat.set_shader_parameter("shades", ss)


func _draw() -> void:
	if _rect.has_area():
		draw_rect(Rect2(_rect.position / GameView.A_K, _rect.size / GameView.A_K), Color.WHITE)


## Everything that glows and everything that stands, as the shader's numbers (buffer pixels).
func _collect(sim: CoreSim, objects, lights: Array, shades: Array) -> void:
	var room := sim.room
	var size := GameView.room_px(room) * GameView.A_K
	var floor_end := size.y - 8.0
	var violet: float = _hues.get("violet", 0.0)
	# The doors: the way on through the back wall, and a short spill from an open side or front door.
	if sim.doors_open:
		for d in 4:
			if not room.has_door(d):
				continue
			var dr := GameView.rect(Rect2(room.doors[d]))
			var c := dr.get_center() * GameView.A_K
			match d:
				0:
					if _solid_under(room, room.doors[d]):
						continue
					lights.append([Vector4(c.x, FLOOR_Y, 18.5, 128.0), Vector4(BEAM, violet, 0.85, 0.0), Vector4(FLOOR_Y, floor_end, 0.733, 0.0)])
					lights.append([Vector4(c.x, FLOOR_Y - 20.0, 9.0, 10.0), Vector4(BOX, violet, 0.46, 0.0), Vector4(0.0, FLOOR_Y, 36.0, 0.0)])
				1:
					lights.append([Vector4(size.x - 14.0, c.y, 40.0, 34.0), Vector4(ELLIPSE, violet, 0.5, 0.0), Vector4(FLOOR_Y, floor_end, 0.0, 0.0)])
				2:
					lights.append([Vector4(c.x, floor_end + 2.0, 38.0, 36.0), Vector4(ELLIPSE, violet, 0.5, 0.0), Vector4(FLOOR_Y, floor_end, 0.0, 0.0)])
				3:
					lights.append([Vector4(14.0, c.y, 40.0, 34.0), Vector4(ELLIPSE, violet, 0.5, 0.0), Vector4(FLOOR_Y, floor_end, 0.0, 0.0)])
	# The room kit's furniture along the walls and the template's furniture in the room.
	for p in _kit_pieces(sim):
		_piece(str(p[0]), p[1], bool(p[2]), 1.0, lights, shades, floor_end)
	var props = host.get("_props")
	if props != null:
		for p in props.a_pieces():
			_piece(str(p[0]), p[1], bool(p[2]), 1.0, lights, shades, floor_end)
	# The room's objects: the computers that still stand, the lore terminal, what else stands.
	if objects != null:
		for p in objects.a_pieces():
			_piece(str(p[0]), p[1], false, float(p[2]), lights, shades, floor_end)


## The kit's pieces of both room layers (game/room_view.gd), worked out once per room and door state.
func _kit_pieces(sim: CoreSim) -> Array:
	var key := [sim.room, sim.room_index, sim.doors_open]
	if key != _kit_key:
		_kit_key = key
		_kit = []
		for n in ["_room_view", "_room_front"]:
			var v = host.get(n)
			if v != null:
				_kit.append_array(v.a_pieces())
	return _kit


## Whether the floor right under door `d` of the back wall is wall (a closet's or a hall's block).
func _solid_under(room: RoomLayout, d: Rect2i) -> bool:
	return room.in_wall_block(Vector2(d.get_center().x, room.inner.position.y + 8.0))


## One standing picture `rel` with its top left at `at` (layout units): its contact shadow, and
## for each of its screens a halo round the screen and a pool on the floor in front of its foot.
func _piece(rel: String, at: Vector2, flip: bool, strength: float, lights: Array, shades: Array, floor_end: float) -> void:
	var e: Dictionary = _data.get("pieces", {}).get(rel, {})
	if e.is_empty():
		return
	var p := at * GameView.A_K
	var w := float(e["size"][0])
	var h := float(e["size"][1])
	var f: Array = e["foot"]
	var foot_y: float = p.y + h - float(f[2])
	var x0: float = p.x + (w - float(f[1]) if flip else float(f[0]))
	var x1: float = p.x + (w - float(f[0]) if flip else float(f[1]))
	if foot_y >= FLOOR_Y - 2.0 and foot_y < floor_end + 2.0:
		shades.append(Vector4(x0 - 1.0, maxf(foot_y - 1.0, FLOOR_Y), x1 + 1.0, minf(foot_y + 3.0, floor_end)))
	for s in e.get("screens", []):
		var sx: float = p.x + (w - float(s[0]) if flip else float(s[0]))
		var sy: float = p.y + float(s[1])
		var hue: float = _hues.get(str(s[2]), 0.0)
		var k: float = float(s[3]) * strength
		if sy < FLOOR_Y:
			# Against the back wall: the halo on the wall behind the monitor, the pool at the desk's foot.
			lights.append([Vector4(sx, sy, 36.0, 32.0), Vector4(ELLIPSE, hue, 0.6 * k, 0.0), Vector4(0.0, FLOOR_Y, 0.0, 0.0)])
			lights.append([Vector4(sx, foot_y + 4.0, 34.0, 15.0), Vector4(ELLIPSE, hue, 0.26 * k, 0.0), Vector4(FLOOR_Y, floor_end, 0.0, 0.0)])
		else:
			# In the room: the halo on the floor round the screen, the pool under and in front.
			lights.append([Vector4(sx, sy + 4.0, 46.0, 36.0), Vector4(ELLIPSE, hue, 0.62 * k, 0.0), Vector4(FLOOR_Y, floor_end, 0.0, 0.0)])
			lights.append([Vector4((x0 + x1) / 2.0, foot_y + 4.0, 36.0, 15.0), Vector4(ELLIPSE, hue, 0.3 * k, 0.0), Vector4(FLOOR_Y, floor_end, 0.0, 0.0)])
