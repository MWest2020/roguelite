class_name StyleGlow
extends Node2D
## Style A's room light (docs/reference/style-a.md §4: "rooms are dark and cool, things that
## matter glow"): what gives light in the frame gives light here. The open way on throws its
## violet beam across the floor and a halo on the wall round its frame, an open side or front door
## a short wedge, every live screen (a breakable computer, the lore terminal, the monitors on the
## room kit's desks) a halo round it and a pool on the floor in front of its desk; the floor is
## darker along its walls and a touch lighter in its middle, and furniture stands on a shadow.
##
## The lit room is one picture, between the room's base and everything that stands in it (the
## furniture, the doors, the inner walls and the figures are drawn after it and do not take the
## room's light).
## The screen's last pass sends every pixel to the nearest palette colour, so a light blended in
## would come out as a wrong hue. The light does not blend: it REMAPS. Per pixel it works out the
## strength of the dark and of the strongest hue of light, brings each to a step, and looks up
## what the pixel's palette colour becomes at that step in a table (stylea/room/light.json,
## written by art/stylea/room/light.py: ramps picked by hand for the floor's and the wall's
## colours; since phase 1c the palette has in-between tones, so a light tints the floor: the
## tiles and their joints show under it). A step goes over into the next through a seam of an
## ordered 4 x 4 dither whose width is data (light.json `geo.seams`): six to twelve pixels between
## two tones close in value, a few between tones far apart, and a beam's last stretch dissolves
## into the floor. A beam's falloff along its length and across its edge are lists of points
## that lie on those seams, so every band's width in pixels is written down in light.py. A
## screen's pool begins at the foot of its furniture. Where lights of two hues overlap the
## stronger wins the pixel; a screen that is not on the picture, or whose back we see, gives no light.
## The light's own numbers (sizes, strengths, a beam's falloff, the seams) are light.json's
## `geo`; art/stylea/room/light_check.py does the same sums in numpy (the check pictures, the title).
##
## Cost: the lit room is drawn ONCE, into a picture of the room's size (a SubViewport: the room's
## base, then one rectangle with the shader, which loops over at most 24 lights and 32 shadows
## given as numbers), and drawn again only when what it shows changes: another room, the doors
## open, a computer breaks, the terminal lights up. Every frame the game draws that picture, one
## sprite; per frame GDScript only collects the lights (some forty numbers) and compares them
## with the last ones. No engine lights, nothing per pixel per frame.
## (STYLEA_NO_LIGHT_CACHE in the environment draws the shader over the screen every frame
## instead, to compare the two: they must give the same picture.)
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
uniform float lift = 0.0;
// (four hues of six steps: violet, amber, cyan and, since phase 3, pink)
uniform vec2 seams[24];
uniform vec2 wall_seams[24];
uniform float dark_seam = 0.3;
uniform float shade_hard = 0.0;
uniform float dark_tile = 0.0;
uniform float fall_t[14];
uniform float fall_v[14];
uniform float edge_x[7];
uniform float edge_v[7];
uniform float edge_near = 0.3;
uniform vec4 dark_geo = vec4(44.0, 40.0, 0.8, 0.14);
uniform vec3 lift_geo = vec3(14.0, 0.085, 0.34);
varying vec2 px;
const float BAYER[16] = float[](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);

void vertex() {
	px = VERTEX * 4.0 / 3.0;
}

// A beam's level `u` pixels from its sill (light.py GEO falloff, or falloff_side from `o` = 7):
// straight between the points, which lie on the seams; nothing after the last.
float falloff(float u, int o) {
	if (u < fall_t[o]) {
		return fall_v[o];
	}
	for (int k = o; k < o + 6; k++) {
		if (u >= fall_t[k] && u <= fall_t[k + 1]) {
			return mix(fall_v[k], fall_v[k + 1], (u - fall_t[k]) / max(fall_t[k + 1] - fall_t[k], 0.0001));
		}
	}
	return 0.0;
}

// The most a beam's level can be `x` pixels inside its outline (light.py GEO edge): the same
// seams across the edge as along the beam; whole after the last point.
float edge(float x) {
	if (x >= edge_x[6]) {
		return edge_v[6];
	}
	for (int k = 0; k < 6; k++) {
		if (x >= edge_x[k] && x < edge_x[k + 1]) {
			return mix(edge_v[k], edge_v[k + 1], (x - edge_x[k]) / max(edge_x[k + 1] - edge_x[k], 0.0001));
		}
	}
	return edge_v[0];
}

// The floor tile a pixel lies on (the base's tiles: 32 x 28 from the left wall and the back
// wall's foot) and a number 0-1 per tile (whole numbers only: light_check.py tile_hash).
ivec2 tile_of() {
	return ivec2(int(floor((px.x - room.x) / 32.0)), int(floor((px.y - wall_foot) / 28.0)));
}

float tile_hash(ivec2 t) {
	return (float((t.x * t.x * 31 + t.y * t.y * 17 + t.x * t.y * 7 + t.x * 5 + t.y * 3) % 16) + 0.5) / 16.0;
}

float glow(vec4 a, vec4 b, vec4 c) {
	if (px.y < c.x || px.y >= c.y) {
		return 0.0;
	}
	if (b.x < 0.5) {
		// An ellipse: `a` its middle and radii, b.w its power (0: 1.5).
		float d = length((px - a.xy) / a.zw);
		return d < 1.0 ? b.z * pow(1.0 - d, b.w > 0.0 ? b.w : 1.5) : 0.0;
	}
	if (b.x < 1.5) {
		// A beam: `a` the threshold's middle, half its width there and its length; b.w the side
		// it comes from (0 the back wall, 1 the right, 2 the front, 3 the left); c.z its spread,
		// c.w which falloff (0 the way on's, 1 a side door's).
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
		float in_px = wide - abs(v);
		if (in_px <= 0.0) {
			return 0.0;
		}
		float scale = edge_near + (1.0 - edge_near) * smoothstep(0.0, 1.0, u / a.w);
		return b.z * min(falloff(t * a.w, c.w < 0.5 ? 0 : 7), edge(in_px / scale));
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
	float under = px.y - wall_foot;
	// The dark of the floor: a band along the walls, darker towards the wall and more so in a
	// corner, its edge a little further in or out per tile; flat along the back wall's foot and
	// the side and front walls; under furniture a shadow whose ends and lower edge thin out (a
	// box), under a chair an oval. The back wall takes none (its shading is in its picture).
	int kd = 0;
	float th = 0.0;
	ivec2 tile = ivec2(0);
	if (under >= 0.0) {
		tile = tile_of();
		th = tile_hash(tile);
		// (phase 2, floor 3's gate: in a department the band's level is its tile's, taken at the
		// tile's middle, so its edge runs along the joints, never an arc through tiles)
		vec2 q = px;
		float uq = under;
		if (dark_tile > 0.0) {
			q = vec2(room.x, wall_foot) + (vec2(tile) + 0.5) * vec2(32.0, 28.0);
			q = clamp(q, room.xy, room.zw);
			uq = max(q.y - wall_foot, 0.0);
		}
		float da = clamp(1.0 - min(q.x - room.x, room.z - q.x) / dark_geo.x, 0.0, 1.0);
		float db = clamp(1.0 - min(uq, room.w - q.y) / dark_geo.y, 0.0, 1.0);
		float dark = (dark_tile > 0.0 ? max(da, db) : min(sqrt(da * da + db * db), 1.0)) * dark_geo.z;
		if (dark > 0.02) {
			dark += (th - 0.5) * dark_geo.w;
		}
		float prev = 0.0;
		for (int k = 0; k < 4; k++) {
			float t = dsteps[k];
			float w = (t - prev) * dark_seam;
			if ((dark - (t - w)) / (2.0 * w) > bayer) {
				kd++;
			}
			prev = t;
		}
		if (under < 3.0) {
			kd = max(kd, 3);
		} else if (under < 6.0) {
			kd = max(kd, 2);
		}
		if (min(min(px.x - room.x, room.z - px.x), room.w - px.y) < 3.0) {
			kd = max(kd, 2);
		}
		for (int k = 0; k < n_shades; k++) {
			vec4 s = shades[k];
			float cover = 0.0;
			if (s.x > s.z) {
				float e = length((px - vec2((s.x + s.z) * 0.5, (s.y + s.w) * 0.5)) / vec2((s.x - s.z) * 0.5, (s.w - s.y) * 0.5));
				cover = clamp((1.0 - e) * 3.0, 0.0, 1.0);
			} else if (px.y >= s.y) {
				float dx = max(max(s.x + 2.0 - px.x, px.x - (s.z - 2.0)), 0.0);
				float dy = max(px.y - (s.w - 2.0), 0.0);
				cover = clamp(1.0 - length(vec2(dx, dy)) / 3.0, 0.0, 1.0);
			}
			// (phase 2: a department's contact shadow has a hard edge, no ordered fringe)
			if (cover > mix(bayer, 0.5, shade_hard)) {
				kd = 4;
			}
		}
	}
	// The light: lights of one hue add up, the strongest hue wins the pixel.
	vec4 lv = vec4(0.0);
	for (int k = 0; k < n_lights; k++) {
		float v = glow(la[k], lb[k], lc[k]);
		int h = int(lb[k].y + 0.5);
		if (h == 0) {
			lv.x += v;
		} else if (h == 1) {
			lv.y += v;
		} else if (h == 2) {
			lv.z += v;
		} else {
			lv.w += v;
		}
	}
	lv = min(lv, vec4(1.0));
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
	if (lv.w > best) {
		hue = 3;
		best = lv.w;
	}
	// A step shows from its seam's first level and is whole from its second (light.py SEAMS,
	// per hue, the floor's and the wall's): between them the ordered pattern picks.
	int kl = 0;
	for (int k = 0; k < 6; k++) {
		vec2 sm = under >= 0.0 ? seams[hue * 6 + k] : wall_seams[hue * 6 + k];
		if ((best - sm.x) / (sm.y - sm.x) > bayer) {
			kl++;
		}
	}
	// The middle of an open floor: a very soft pool of the tile's own lighter tone, only where
	// no light falls (it never eats a beam's far end).
	if (kl == 0 && lift > 0.0 && under >= 0.0) {
		vec2 rad = vec2((room.z - room.x) * lift_geo.z, (room.w - wall_foot) * lift_geo.z);
		float d = length((px - vec2((room.x + room.z) * 0.5, (wall_foot + room.w) * 0.5)) / rad);
		if (d < 1.0) {
			float v = min((1.0 - d) * min(rad.x, rad.y) / lift_geo.x * lift_geo.y, lift_geo.y);
			hue = 2;
			for (int k = 0; k < 6; k++) {
				vec2 sm = seams[12 + k];
				if ((v - sm.x) / (sm.y - sm.x) > bayer) {
					kl++;
				}
			}
		}
	}
	// (light takes the dark away step for step: a beam is not dimmed by the wall's shadow)
	// (phase 2: in a department the dark under a piece of furniture wins, the pool starts in
	// front of it, floor 3's gate)
	if (shade_hard > 0.0 && kd >= 4) {
		kl = 0;
	}
	kd = max(kd - kl, 0);
	// (the pass's rectangle is the whole room's picture; the light keeps between the side walls)
	bool outside = px.x < room.x || px.x >= room.z || px.y < room.y || px.y >= room.w;
	if (outside || (kd == 0 && kl == 0)) {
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

## Phase 3: the room's focal cone (the Service kiosk) while the way on is open, a share of its strength.
const A_CONE_WAY_ON := 0.65
## Whether the way on (the back wall's open door) throws its beam in this room (set by `_collect`).
var _way_on := false

## The game scene (main.gd): its `sim` and its layers are read every frame.
var host: Node
var pack: ThemePack
var _data := {}
var _mat: ShaderMaterial
var _hues := {}
## The table as a picture per department ("" the Helpdesk's), and the one in use.
var _remaps := {}
var _remap_look := ""
## The light's numbers of the Helpdesk (light.json `geo`); `_geo` is the department's in use.
var _geo0 := {}
## Phase 2: the look's `no_pool` pieces (light.json look_geo), as a set.
var _no_pool := {}
## The light's own numbers (light.json `geo`, art/stylea/room/light.py GEO).
var _geo := {}
## The pass's rectangle in buffer pixels (the room between its side walls).
var _rect := Rect2()
## The room kit's pieces of the room on screen (they do not change while the doors stay as they are).
var _kit: Array = []
var _kit_key := []
## The lit room's picture: a viewport of the room's size (buffer pixels) with the room's base
## (`_under`, drawn by the room view) and the pass's rectangle (`_pass`) in it, drawn once per
## change of `_state` (what the picture shows, as numbers).
var _vp: SubViewport
var _under: StyleRoomOver
var _pass: ColorRect
var _state := []
var _cached := true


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
	g._cached = not OS.has_environment("STYLEA_NO_LIGHT_CACHE")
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
	var hues: Array = _data.get("hues", [])
	for h in hues.size():
		_hues[str(hues[h])] = float(h)
	var remap := _remap_of(_data["rows"], hues, n)
	# Phase 2: a department (floors.json `look`) may have its own table (light.json `looks`): its
	# floor and wall are other palette colours, and a colour can have another part to play there
	# (the Helpdesk's joint is Marketing's tile).
	for lk in _data.get("looks", {}):
		_remaps[str(lk)] = ImageTexture.create_from_image(_remap_of(_data["looks"][lk], hues, n))
	_remaps[""] = ImageTexture.create_from_image(remap)
	var sh := Shader.new()
	sh.code = SHADER
	_mat = ShaderMaterial.new()
	_mat.shader = sh
	_mat.set_shader_parameter("lut", lut)
	_mat.set_shader_parameter("idx", ImageTexture.create_from_image(idx))
	_mat.set_shader_parameter("remap", _remaps[""])
	_mat.set_shader_parameter("pal", ImageTexture.create_from_image(pal))
	_mat.set_shader_parameter("lsteps", PackedFloat32Array(_data["light_steps"]))
	_mat.set_shader_parameter("dsteps", PackedFloat32Array(_data["dark_steps"]))
	_geo = _data.get("geo", {})
	_geo0 = _geo
	_apply_geo(hues)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if not _cached:
		material = _mat
		return
	_vp = SubViewport.new()
	_vp.name = "LitRoom"
	_vp.disable_3d = true
	_vp.transparent_bg = false
	_vp.snap_2d_transforms_to_pixel = false
	_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_vp.size = GameView.A_SIZE
	add_child(_vp)
	_under = StyleRoomOver.new()
	_under.under = true
	_under.view = host.get("_room_view")
	_under.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_vp.add_child(_under)
	_pass = ColorRect.new()
	_pass.material = _mat
	_pass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vp.add_child(_pass)


## The light's own numbers as the shader's uniforms (geo: light.json `geo`, a department's
## `look_geo` over it).
func _apply_geo(hues: Array) -> void:
	# (the pieces whose screens throw no pool on this look's floor, as a set: looked up per piece)
	_no_pool.clear()
	for r in _geo.get("no_pool", []):
		_no_pool[str(r)] = true
	# (the shader's falloffs and its edge have seven points each: a shorter list ends at nothing)
	var ft := PackedFloat32Array()
	var fv := PackedFloat32Array()
	for name in ["falloff", "falloff_side", "edge"]:
		var pts: Array = _geo.get(name, [])
		for k in 7:
			ft.append(float(pts[k][0]) if k < pts.size() else 100000.0 + k)
			fv.append(float(pts[k][1]) if k < pts.size() else (1.0 if name == "edge" else 0.0))
	_mat.set_shader_parameter("fall_t", ft.slice(0, 14))
	_mat.set_shader_parameter("fall_v", fv.slice(0, 14))
	_mat.set_shader_parameter("edge_x", ft.slice(14, 21))
	_mat.set_shader_parameter("edge_v", fv.slice(14, 21))
	_mat.set_shader_parameter("edge_near", float(_geo.get("edge_near", 0.3)))
	for name in ["seams", "wall_seams"]:
		var sm := PackedVector2Array()
		for h in hues:
			for pair in _geo.get(name, {}).get(str(h), []):
				sm.append(Vector2(float(pair[0]), float(pair[1])))
		_mat.set_shader_parameter(name, sm)
	_mat.set_shader_parameter("dark_seam", float(_geo.get("dark_seam", 0.3)))
	_mat.set_shader_parameter("shade_hard", float(_geo.get("shade_hard", 0.0)))
	_mat.set_shader_parameter("dark_tile", float(_geo.get("dark_tile", 0.0)))
	var dg: Array = _geo.get("dark", [44.0, 40.0, 0.8, 0.14])
	_mat.set_shader_parameter("dark_geo", Vector4(dg[0], dg[1], dg[2], dg[3]))
	var lg: Array = _geo.get("lift", [14.0, 0.085, 0.34])
	_mat.set_shader_parameter("lift_geo", Vector3(lg[0], lg[1], lg[2]))


## The table's rows (dark, then each hue) as one picture: (palette index, row) -> palette index.
static func _remap_of(rows_by: Dictionary, hues: Array, n: int) -> Image:
	var rows: Array = []
	rows.append_array(rows_by["dark"])
	for h in hues:
		rows.append_array(rows_by[h])
	var remap := Image.create_empty(n, rows.size(), false, Image.FORMAT_R8)
	for y in rows.size():
		for x in n:
			remap.set_pixel(x, y, Color8(int(rows[y][x]), 0, 0))
	return remap


## The lit room's picture is laid out as the window is: layout units, 4/3 buffer pixels each
## (a viewport takes its canvas transform only once it is in the tree).
func _ready() -> void:
	if _vp != null:
		_vp.canvas_transform = Transform2D(0.0, Vector2(GameView.A_K, GameView.A_K), 0.0, Vector2.ZERO)


func _process(_delta: float) -> void:
	var sim: CoreSim = host.sim if host != null else null
	if sim == null or sim.room == null or _mat == null:
		return
	var room := sim.room
	# The pass covers the room between its side walls, from the back wall's top to the front strip
	# (buffer pixels: 16 from each side, 4 from the top, 8 from the bottom).
	var size := GameView.room_px(room) * GameView.A_K
	var r := Rect2(16, 4, size.x - 32, size.y - 12)
	# A department's own table and numbers (light.json `looks`, `look_geo`), before its lights
	# are collected: a pool's size and a seam's width are its own.
	var view0 = host.get("_room_view")
	var look0 := str(view0.get("look")) if view0 != null else ""
	var lk := look0 if _remaps.has(look0) else ""
	if lk != _remap_look:
		_remap_look = lk
		_mat.set_shader_parameter("remap", _remaps[lk])
		_geo = _geo0.duplicate()
		_geo.merge(_data.get("look_geo", {}).get(lk, {}), true)
		_apply_geo(_data.get("hues", []))
		_state = []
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
	# The middle of the floor is lifted only where the room is one open floor.
	var lift := 1.0 if room.wall_blocks.is_empty() and not off else 0.0
	var view = host.get("_room_view")
	# (code review 4 L3: and whether the room's wall pieces are decided yet, so a picture drawn before
	# the objects and the furniture were built is drawn again once they are)
	var state := [room, sim.room_index, sim.doors_open, r, la, lb, lc, ss, lift, view.get("look") if view != null else "", view.get("_hang_room") if view != null else -1]
	if state == _state:
		return
	_state = state
	_rect = r
	_mat.set_shader_parameter("room", Vector4(r.position.x, r.position.y, r.end.x, r.end.y))
	_mat.set_shader_parameter("lift", lift)
	_mat.set_shader_parameter("n_lights", mini(lights.size(), MAX_LIGHTS))
	_mat.set_shader_parameter("la", la)
	_mat.set_shader_parameter("lb", lb)
	_mat.set_shader_parameter("lc", lc)
	_mat.set_shader_parameter("n_shades", mini(shades.size(), MAX_SHADES))
	_mat.set_shader_parameter("shades", ss)
	queue_redraw()
	if _vp != null:
		# The lit room is drawn again, once: its base by the room view, the pass over it.
		_vp.size = Vector2i(size.round())
		_pass.position = Vector2.ZERO
		_pass.size = size / GameView.A_K
		_under.queue_redraw()
		_vp.render_target_update_mode = SubViewport.UPDATE_ONCE


func _draw() -> void:
	if not _rect.has_area():
		return
	if _vp != null:
		draw_texture_rect(_vp.get_texture(), Rect2(Vector2.ZERO, Vector2(_vp.size) / GameView.A_K), false)
	else:
		draw_rect(Rect2(Vector2.ZERO, (_rect.size + Vector2(32, 12)) / GameView.A_K), Color.WHITE)


## Everything that glows and everything that stands, as the shader's numbers (buffer pixels).
func _collect(sim: CoreSim, objects, lights: Array, shades: Array) -> void:
	var room := sim.room
	var size := GameView.room_px(room) * GameView.A_K
	var floor_end := size.y - 8.0
	var violet: float = _hues.get("violet", 0.0)
	_way_on = sim.doors_open and room.has_door(0) and not _solid_under(room, room.doors[0])
	# The doors: the way on through the back wall (its beam, and a halo on the wall round its
	# frame), and a short spill of the same light from an open side or front door.
	if sim.doors_open:
		var bb: Array = _geo.get("beam_back", [20.0, 132.0, 0.9, 0.5])
		var bs: Array = _geo.get("beam_side", [18.0, 40.0, 0.5, 0.45])
		var dh: Array = _geo.get("door_halo", [22.0, 24.0, 22.0, 0.3])
		for d in 4:
			if not room.has_door(d):
				continue
			var dr := GameView.rect(Rect2(room.doors[d]))
			var c := dr.get_center() * GameView.A_K
			if d == 0:
				if _solid_under(room, room.doors[d]):
					continue
				lights.append([Vector4(c.x, FLOOR_Y, bb[0], bb[1]), Vector4(BEAM, violet, bb[2], 0.0), Vector4(FLOOR_Y, floor_end, bb[3], 0.0)])
				lights.append([Vector4(c.x, FLOOR_Y - 24.0, dh[0], dh[1]), Vector4(BOX, violet, dh[3], 0.0), Vector4(0.0, FLOOR_Y, dh[2], 0.0)])
				continue
			var from: Vector2 = [Vector2(size.x - 16.0, c.y), Vector2(c.x, floor_end), Vector2(16.0, c.y)][d - 1]
			lights.append([Vector4(from.x, from.y, bs[0], bs[1]), Vector4(BEAM, violet, bs[2], float(d)), Vector4(FLOOR_Y, floor_end, bs[3], 1.0)])
	# Phase 2: what glows on a department's back wall (a wall screen, a lamp, a neon sign: baked
	# in its room base, build.py; light.json look_geo `base_lights` per base [x, y, hue, strength,
	# half width]) throws a pool on the floor at the wall's foot; its halo on the wall is in the base.
	var bl: Dictionary = _geo.get("base_lights", {})
	if not bl.is_empty() and room.wall_blocks.is_empty():
		var pool_geo: Dictionary = _geo.get("pool", {})
		for l in bl.get(str(posmod(sim.room_index, 3)), []):
			var hue_l: float = _hues.get(str(l[2]), 0.0)
			var pg: Array = pool_geo.get(str(l[2]), [40.0, 18.0, 0.3, 1.0])
			var rx := minf(float(pg[0]), float(l[4]) + float(_geo.get("pool_past", 6.0)))
			# (its middle a third of its depth out from the wall's foot: it still begins at the wall,
			# never loose on the floor (style-a.md section 4), but the skirting meets its dimmer outer
			# steps, not its brightest one: floor 3's gate saw a pool cut by the skirting)
			lights.append(_wall_pool(float(l[0]), rx, pg, hue_l, float(l[3]), floor_end))
	# Phase 3: a department's wall pieces are hung by the room view where nothing stands in front
	# of them (room_view.gd a_hangings); each that glows throws its pool as a base light does.
	var rv = host.get("_room_view")
	if rv != null and rv.has_method("a_hangings"):
		var pool_h: Dictionary = _geo.get("pool", {})
		for h in rv.a_hangings():
			var l = h.get("light", null)
			if not l is Array:
				continue
			var pg: Array = pool_h.get(str(l[2]), [40.0, 18.0, 0.3, 1.0])
			var rx := minf(float(pg[0]), float(l[4]) + float(_geo.get("pool_past", 6.0)))
			lights.append(_wall_pool(float(l[0]), rx, pg, _hues.get(str(l[2]), 0.0), float(l[3]), floor_end))
	# The room kit's furniture along the walls and the template's furniture in the room.
	for p in _kit_pieces(sim):
		_piece(str(p[0]), p[1], bool(p[2]), 1.0, lights, shades, size)
	var props = host.get("_props")
	if props != null:
		for p in props.a_pieces():
			_piece(str(p[0]), p[1], bool(p[2]), 1.0, lights, shades, size)
	# The room's objects: the computers that still stand, the lore terminal, what else stands.
	if objects != null:
		for p in objects.a_pieces():
			_piece(str(p[0]), p[1], false, float(p[2]), lights, shades, size)


## The pool on the floor under something that glows on the back wall (a base's or a hung wall
## piece), `x` its middle, `rx` its half width, `pg` the look's pool [radii, peak, power].
## Phase 3 (floor 5's gate round 2: "the wall dashboard casts a detached cyan half-disc at the
## skirting"): with look_geo `hang_pool` the pool's light begins that many pixels up, on the
## skirting right under the piece's halo, its brightest step there, and falls off onto the floor in
## its steps; without it its middle lies a third of its depth out on the floor.
func _wall_pool(x: float, rx: float, pg: Array, hue: float, strength: float, floor_end: float) -> Array:
	var top := FLOOR_Y
	var mid := FLOOR_Y + float(pg[1]) * 0.35
	if _geo.has("hang_pool"):
		top = FLOOR_Y - float(_geo["hang_pool"])
		mid = top
	return [Vector4(x, mid, rx, pg[1]), Vector4(ELLIPSE, hue, float(pg[2]) * strength, pg[3]), Vector4(top, floor_end, 0.0, 0.0)]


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


## One standing picture `rel` with its top left at `at` (layout units) in a room of `size`
## buffer pixels: its shadow (a box whose ends thin out; an oval under a chair), and for each of
## its screens its light. Against the back wall: a wide flat halo on the wall behind the monitor
## and a pool on the floor at the desk's foot. In the room: a pool in front of the screen's own
## foot (two screens of one desk: two pools side by side, each its own hue), and round a prop that
## stands on its own (a computer, the terminal, the counter) a halo on the floor. A screen that is
## not on the picture gives none (the kit's pieces whose back we see have no screen in light.json).
func _piece(rel: String, at: Vector2, flip: bool, strength: float, lights: Array, shades: Array, size: Vector2) -> void:
	var e: Dictionary = _data.get("pieces", {}).get(rel, {})
	if e.is_empty():
		return
	var floor_end := size.y - 8.0
	var p := (at * GameView.A_K).round()
	var w := float(e["size"][0])
	var h := float(e["size"][1])
	var f: Array = e["foot"]
	var foot_y: float = p.y + h - float(f[2])
	var x0: float = p.x + (w - float(f[1]) if flip else float(f[0]))
	var x1: float = p.x + (w - float(f[0]) if flip else float(f[1]))
	if foot_y >= FLOOR_Y - 2.0 and foot_y < floor_end + 2.0:
		if "chair" in rel:
			shades.append(Vector4(x1 + 1.0, foot_y - 3.0, x0 - 1.0, foot_y + 3.0))
		else:
			shades.append(Vector4(x0 - 1.0, maxf(foot_y - 1.0, FLOOR_Y), x1 + 1.0, minf(foot_y + 3.0, floor_end)))
	var on_floor := Vector4(FLOOR_Y, floor_end, 0.0, 0.0)
	var wh: Array = _geo.get("wall_halo", [44.0, 24.0, 0.62, 1.0])
	# (phase 2: a department may give a screen no pool on its floor, light.json look_geo `no_pool`:
	# a white and red screen threw a tan pool on HR's carpet; its wall and prop halos stay)
	var pool_ok: bool = not _no_pool.has(rel)
	for s in e.get("screens", []):
		var sx: float = p.x + (w - float(s[0]) if flip else float(s[0]))
		var sy: float = p.y + float(s[1])
		if sx < 16.0 or sx >= size.x - 16.0 or sy < 4.0 or sy >= floor_end:
			continue
		var hue: float = _hues.get(str(s[2]), 0.0)
		var k: float = float(s[3]) * strength
		var pool: Array = _geo.get("pool", {}).get(str(s[2]), [40.0, 18.0, 0.3, 1.0])
		# The pool begins at the foot of the furniture: half an ellipse from the foot's line down,
		# its middle under the screen but inside the foot, no wider than the foot.
		var past := float(_geo.get("pool_past", 6.0))
		var rx := minf(float(pool[0]), (x1 - x0) / 2.0 + past)
		var px := minf(maxf(sx, x0 + rx - past), x1 - rx + past)
		# (phase 3, floor 5's gate round 2: "normal rooms lack one strong glowing source": a room's
		# focal light, the Service kiosk, has a fifth number, the length of the cone it throws on the
		# floor in front of its foot, as the way on throws its beam: the look's falloff along it,
		# its edge across, as wide as the foot at the foot and a third wider every pixel; and a
		# halo on the wall a third larger than a desk screen's)
		var cone: float = float(s[4]) if s.size() > 4 else 0.0
		# (floor 7's gate round 2: "the desk lamp drops an olive stain in front of the desk with no
		# source in sight": a desk lamp, a fifth number below 0, lights the desk top, not the floor)
		if cone < 0.0:
			pass
		elif pool_ok and cone > 0.0:
			# (once the way on is open its violet beam is the room's strongest light; the kiosk's cone
			# steps back to a third less: two beams alike read as two ways on, the treasure room)
			var kc := k * (A_CONE_WAY_ON if _way_on else 1.0)
			# (floor 7's gate round 2: "the lamp's cone starts at its base, a spotlight in the
			# pedestal": a sixth number is the cone's half width at its start, the light of a shade
			# high up already wide where it meets the floor round the foot)
			var half0: float = maxf((x1 - x0) / 2.0, float(s[5])) if s.size() > 5 else (x1 - x0) / 2.0
			lights.append([Vector4((x0 + x1) / 2.0, foot_y, half0, cone), Vector4(BEAM, hue, kc, 0.0), Vector4(maxf(foot_y, FLOOR_Y), floor_end, 0.33, 0.0)])
		elif pool_ok:
			lights.append([Vector4(px, foot_y, rx, pool[1]), Vector4(ELLIPSE, hue, float(pool[2]) * k, pool[3]), Vector4(maxf(foot_y, FLOOR_Y), floor_end, 0.0, 0.0)])
		var big := 1.0
		if sy < FLOOR_Y and _geo.get("wall_halo_box", {}).has(str(s[2])):
			# (floor 7's gate round 2: "screen halos are opaque flat ovals that read as plates behind
			# the screens": on the board's panelling a screen's halo follows its frame, a glow round a
			# box [half width, half height, reach, peak] per hue, its two steps a band each round the
			# screen; a lamp's stays an oval)
			var hb: Array = _geo["wall_halo_box"][str(s[2])]
			lights.append([Vector4(sx, sy, float(hb[0]), float(hb[1])), Vector4(BOX, hue, float(hb[3]) * k, 0.0), Vector4(0.0, FLOOR_Y, float(hb[2]), 0.0)])
		elif sy < FLOOR_Y:
			lights.append([Vector4(sx, sy + 2.0, float(wh[0]) * big, float(wh[1]) * big), Vector4(ELLIPSE, hue, float(wh[2]) * k, wh[3]), Vector4(0.0, FLOOR_Y, 0.0, 0.0)])
		elif rel.begins_with("props/"):
			var ph: Array = _geo.get("prop_halo", {}).get(str(s[2]), [36.0, 26.0, 0.42, 1.0])
			# (in a department only in front of the prop's foot: no light under its bottom shelf)
			var halo_floor := on_floor if _remap_look.is_empty() else Vector4(maxf(foot_y, FLOOR_Y), floor_end, 0.0, 0.0)
			lights.append([Vector4(sx, sy + 4.0, ph[0], ph[1]), Vector4(ELLIPSE, hue, float(ph[2]) * k, ph[3]), halo_floor])
