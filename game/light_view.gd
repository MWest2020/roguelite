extends Node2D
## Room lighting in the look of the approved style frame A: strong pools of fluorescent light
## under the ceiling panels and on the floor (added on top of the room, the player shots and the
## characters, so a colleague under a lamp is lit) and a dark vignette towards the walls
## (multiplied). This layer is the only source of the floor light (the room base bakes none).
## Both are 480x270 textures made once from the theme's "lighting" data (theme.json), quantised
## to a few hard value bands with a 4x4 Bayer dither only in a narrow seam between two bands
## ("bandSeam"), so the light has crisp stepped edges on the pixel grid instead of a smooth
## gradient or an all-over screen-door dither. Enemy shots, effects, the HUD and the hitbox are
## drawn above this layer (readability first, style guide §3). Plain CanvasItemMaterial blend
## modes: no shader, the same on the Compatibility renderer and on the Web.
## Built in byte arrays, only inside each light's bounding box, the vignette computed for one half
## and mirrored, to keep the start-up cost low, also on the Web.

const BAYER := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]

var pack: ThemePack
var pal := {}


func _ready() -> void:
	var data: Dictionary = pack.meta.get("lighting", {}) if pack != null else {}
	if data.is_empty():
		return
	# Style A lights its rooms from what glows (game/stylea/glow_view.gd); the fluorescent pools
	# and the vignette of the game's own look came out of the palette as dirt on the tiles.
	if GameView.style_a:
		return
	var light := Sprite2D.new()
	light.centered = false
	light.texture = ImageTexture.create_from_image(_light_image(data))
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	light.material = add
	add_child(light)
	var vig: Dictionary = data.get("vignette", {})
	if not vig.is_empty():
		var dark := Sprite2D.new()
		dark.centered = false
		dark.texture = ImageTexture.create_from_image(_vignette_image(vig))
		var mul := CanvasItemMaterial.new()
		mul.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
		dark.material = mul
		add_child(dark)


func _colour(token: String, fallback: Color) -> Color:
	return pal.get(token, fallback)


## Light: under each panel a cone (a trapezoid from the panel down to the floor) ending in a floor
## ellipse, plus free floor pools ("floorPools": [x, y, rx, ry, weight]); intensity falls off
## smoothly, then is banded. Each light only touches its own bounding box.
func _light_image(data: Dictionary) -> Image:
	var size := GameView.SIZE
	var level := PackedFloat32Array()
	level.resize(size.x * size.y)
	var pool: Dictionary = data.get("pool", {})
	var top_y := float(pool.get("topY", 28))
	var floor_y := float(pool.get("floorY", 150))
	var top_w := float(pool.get("topHalfWidth", 26))
	var bottom_w := float(pool.get("bottomHalfWidth", 54))
	var rx := float(pool.get("rx", 62))
	var ry := float(pool.get("ry", 24))
	for p in data.get("panels", []):
		var px := float(p[0])
		var x0 := maxi(0, int(px - maxf(bottom_w, rx)) - 1)
		var x1 := mini(size.x, int(px + maxf(bottom_w, rx)) + 2)
		var y1 := mini(size.y, int(floor_y + ry) + 2)
		for y in range(maxi(0, int(top_y)), y1):
			for x in range(x0, x1):
				var v := 0.0
				if y <= floor_y:
					var t := (y - top_y) / maxf(floor_y - top_y, 1.0)
					var dx := absf(x - px) / lerpf(top_w, bottom_w, t)
					if dx < 1.0:
						v = (1.0 - dx * dx) * lerpf(0.75, 1.0, t)
				var ex := (x - px) / rx
				var ey := (y - floor_y) / ry
				var d := ex * ex + ey * ey
				if d < 1.0:
					v = maxf(v, 1.0 - d)
				var i := y * size.x + x
				level[i] = maxf(level[i], v)
	for fp in data.get("floorPools", []):
		var cx := float(fp[0])
		var cy := float(fp[1])
		var prx := float(fp[2])
		var pry := float(fp[3])
		var weight := float(fp[4]) if fp.size() > 4 else 0.5
		for y in range(maxi(0, int(cy - pry)), mini(size.y, int(cy + pry) + 2)):
			for x in range(maxi(0, int(cx - prx)), mini(size.x, int(cx + prx) + 2)):
				var ex := (x - cx) / prx
				var ey := (y - cy) / pry
				var d := ex * ex + ey * ey
				if d < 1.0:
					var i := y * size.x + x
					level[i] = maxf(level[i], (1.0 - d) * weight)
	var c := _colour(data.get("color", "fluorescent"), Color(0.91, 0.96, 0.78))
	var strength := float(pool.get("strength", 0.3))
	var steps := int(data.get("steps", 3))
	var seam := float(data.get("bandSeam", 0.3))
	var bytes := PackedByteArray()
	bytes.resize(size.x * size.y * 4)
	for i in level.size():
		var v := level[i]
		if v <= 0.0:
			continue
		var q := _band(v, i % size.x, i / size.x, steps, seam) * strength
		if q <= 0.0:
			continue
		var o := i * 4
		bytes[o] = int(c.r * q * 255.0)
		bytes[o + 1] = int(c.g * q * 255.0)
		bytes[o + 2] = int(c.b * q * 255.0)
		bytes[o + 3] = 255
	return Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, bytes)


## Vignette: 1 (no change) in the middle, towards `color` near the edges, beyond `inner` (0-1 of
## the half-diagonal, on an ellipse that fits the room). Symmetric left-right: the left half is
## computed and mirrored (the Bayer pattern mirrors with it, which does not show).
func _vignette_image(vig: Dictionary) -> Image:
	var size := GameView.SIZE
	var c := _colour(vig.get("color", "night"), Color(0.12, 0.13, 0.19))
	var strength := float(vig.get("strength", 0.55))
	var inner := float(vig.get("inner", 0.45))
	var steps := int(vig.get("steps", 4))
	var seam := float(vig.get("bandSeam", 0.4))
	var cx := size.x / 2.0
	var cy := size.y / 2.0 + 8.0
	var bytes := PackedByteArray()
	bytes.resize(size.x * size.y * 4)
	bytes.fill(255)
	var half := size.x / 2
	for y in size.y:
		var ey := (y - cy) / (size.y / 2.0)
		for x in half:
			var ex := (x + 0.5 - cx) / (size.x / 2.0)
			var d := sqrt(ex * ex + ey * ey) / sqrt(2.0)
			var v := clampf((d - inner) / maxf(1.0 - inner, 0.01), 0.0, 1.0)
			if v <= 0.0:
				continue
			v = v * v * (3.0 - 2.0 * v)
			var q := _band(v, x, y, steps, seam) * strength
			if q <= 0.0:
				continue
			var col := Color(1.0, 1.0, 1.0).lerp(c, q)
			for xx in [x, size.x - 1 - x]:
				var o: int = (y * size.x + xx) * 4
				bytes[o] = int(col.r * 255.0)
				bytes[o + 1] = int(col.g * 255.0)
				bytes[o + 2] = int(col.b * 255.0)
	return Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, bytes)


## `v` (0-1) quantised to `steps` hard bands; only inside a seam of width `seam` (0-1 of a band)
## around each band edge does an ordered 4x4 dither mix the two neighbouring bands.
static func _band(v: float, x: int, y: int, steps: int, seam: float) -> float:
	var scaled := v * steps
	var lo := floorf(scaled)
	var frac := scaled - lo
	var a := 0.5 - seam / 2.0
	var up := 0.0
	if frac >= a + seam:
		up = 1.0
	elif frac > a:
		var threshold: float = (BAYER[(y % 4) * 4 + (x % 4)] + 0.5) / 16.0
		up = 1.0 if (frac - a) / seam > threshold else 0.0
	return minf((lo + up) / steps, 1.0)
