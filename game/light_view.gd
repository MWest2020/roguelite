extends Node2D
## Room lighting in the look of the approved style frame A: strong pools of fluorescent light
## under the ceiling panels (added on top of the room and the characters, so a colleague under a
## lamp is lit) and a dark vignette towards the walls (multiplied). Both are 480x270 textures made
## once from the theme's "lighting" data (theme.json), quantised to a few hard value bands with
## a 4x4 Bayer dither only in a narrow seam between two bands ("bandSeam"), so the light has crisp
## stepped edges on the pixel grid instead of a smooth gradient or an all-over screen-door dither. Enemy shots, the HUD and the hitbox are drawn above this layer
## (readability first, style guide §3). Plain CanvasItemMaterial blend modes: no shader, the same
## on the Compatibility renderer and on the Web.

const BAYER := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]

var pack: ThemePack
var pal := {}


func _ready() -> void:
	var data: Dictionary = pack.meta.get("lighting", {}) if pack != null else {}
	if data.is_empty():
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


## Light pools: under each panel a cone (a trapezoid from the panel down to the floor) ending in
## a floor ellipse; intensity falls off smoothly, then is quantised with the dither.
func _light_image(data: Dictionary) -> Image:
	var size := GameView.SIZE
	var img := Image.create(size.x, size.y, false, Image.FORMAT_RGBA8)
	var c := _colour(data.get("color", "fluorescent"), Color(0.91, 0.96, 0.78))
	var pool: Dictionary = data.get("pool", {})
	var top_y := float(pool.get("topY", 28))
	var floor_y := float(pool.get("floorY", 150))
	var top_w := float(pool.get("topHalfWidth", 26))
	var bottom_w := float(pool.get("bottomHalfWidth", 54))
	var rx := float(pool.get("rx", 62))
	var ry := float(pool.get("ry", 24))
	var strength := float(pool.get("strength", 0.3))
	var steps := int(data.get("steps", 3))
	var seam := float(data.get("bandSeam", 0.3))
	var panels: Array = data.get("panels", [])
	for y in size.y:
		for x in size.x:
			var v := 0.0
			for p in panels:
				var px := float(p[0])
				# the cone
				if y >= top_y and y <= floor_y:
					var t := (y - top_y) / maxf(floor_y - top_y, 1.0)
					var half := lerpf(top_w, bottom_w, t)
					var dx := absf(x - px) / half
					if dx < 1.0:
						v = maxf(v, (1.0 - dx * dx) * lerpf(0.75, 1.0, t))
				# the pool on the floor
				var ex := (x - px) / rx
				var ey := (y - floor_y) / ry
				var d := ex * ex + ey * ey
				if d < 1.0:
					v = maxf(v, 1.0 - d)
			if v <= 0.0:
				continue
			var q := _band(v, x, y, steps, seam)
			if q > 0.0:
				var a := q * strength
				img.set_pixel(x, y, Color(c.r * a, c.g * a, c.b * a, 1.0))
	return img


## Vignette: 1 (no change) in the middle, towards `color` near the edges, beyond `inner` (0-1 of
## the half-diagonal, measured on an ellipse that fits the room).
func _vignette_image(vig: Dictionary) -> Image:
	var size := GameView.SIZE
	var img := Image.create(size.x, size.y, false, Image.FORMAT_RGBA8)
	var c := _colour(vig.get("color", "night"), Color(0.12, 0.13, 0.19))
	var strength := float(vig.get("strength", 0.55))
	var inner := float(vig.get("inner", 0.45))
	var steps := int(vig.get("steps", 4))
	var seam := float(vig.get("bandSeam", 0.4))
	var cx := size.x / 2.0
	var cy := size.y / 2.0 + 8.0
	for y in size.y:
		for x in size.x:
			var ex := (x - cx) / (size.x / 2.0)
			var ey := (y - cy) / (size.y / 2.0)
			var d := sqrt(ex * ex + ey * ey) / sqrt(2.0)
			var v := clampf((d - inner) / maxf(1.0 - inner, 0.01), 0.0, 1.0)
			v = v * v * (3.0 - 2.0 * v)
			var q := _band(v, x, y, steps, seam) * strength
			img.set_pixel(x, y, Color(1.0, 1.0, 1.0).lerp(c, q))
	return img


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
