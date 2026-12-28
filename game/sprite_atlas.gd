class_name SpriteAtlas
extends RefCounted
## Pre-rendered rotations for pixel-art sprites (style guide §10: "16 directions are pre-rendered
## by script on the grid (scale up, rotate, scale down, nearest neighbour), never rotated freely
## by the engine"). One atlas = 16 frames side by side; frame k points at k x 22.5 degrees.

const FRAMES := 16
const SUPER := 3

var texture: ImageTexture
## Size of one frame (square, even).
var frame_size := 0
## Layout units per pixel of the atlas: 1, or 3/4 for a style A picture (GameView.A_K), whose
## pixels are the 640x360 buffer's.
var unit := 1.0


## `src`: the sprite pointing right. `rotate`: false gives one frame copied 16 times.
## Odd widths and heights are padded with a transparent column (at the tail) and row first, so
## the sprite's centre falls on a pixel corner: frames 0, 4, 8 and 12 (the right angles) are then
## exact pixel copies, and 1-pixel details such as notches and torn edges survive.
static func build(src: Image, rotate: bool = true) -> SpriteAtlas:
	var img := pad_even(src)
	var w: int = img.get_width()
	var h: int = img.get_height()
	var s := int(ceil(sqrt(w * w + h * h))) + 2
	s += s % 2
	var atlas := Image.create_empty(s * FRAMES, s, false, Image.FORMAT_RGBA8)
	for k in FRAMES:
		var a := TAU * k / FRAMES if rotate else 0.0
		_draw_rotated(img, atlas, k * s, s, a)
	var out := SpriteAtlas.new()
	out.texture = ImageTexture.create_from_image(atlas)
	out.frame_size = s
	return out


static func pad_even(src: Image) -> Image:
	var img := src.duplicate()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	var w: int = img.get_width()
	var h: int = img.get_height()
	if w % 2 == 0 and h % 2 == 0:
		return img
	var out := Image.create_empty(w + w % 2, h + h % 2, false, Image.FORMAT_RGBA8)
	out.blit_rect(img, Rect2i(0, 0, w, h), Vector2i(w % 2, 0))
	return out


## Multiplies every pixel by `tint` except those of colour `keep` (the player-shot rim, a
## signal colour that never changes): style guide §4.2, the tint colours the skin, not the rim.
static func tinted(src: Image, tint: Color, keep: Color) -> Image:
	var img := src.duplicate()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	for y in img.get_height():
		for x in img.get_width():
			var c: Color = img.get_pixel(x, y)
			if c.a > 0.0 and not c.is_equal_approx(Color(keep.r, keep.g, keep.b, c.a)):
				img.set_pixel(x, y, Color(c.r * tint.r, c.g * tint.g, c.b * tint.b, c.a))
	return img


## Rotates around the sprite's centre: every output pixel takes the most common colour of its
## SUPER x SUPER sub-samples (transparent when most samples are), so lines stay one pixel wide.
static func _draw_rotated(src: Image, dst: Image, ox: int, s: int, angle: float) -> void:
	var w: int = src.get_width()
	var h: int = src.get_height()
	var c := cos(-angle)
	var sn := sin(-angle)
	var half := s / 2.0
	for y in s:
		for x in s:
			var counts := {}
			var best := Color(0, 0, 0, 0)
			var best_n := 0
			var opaque := 0
			for sy in SUPER:
				for sx in SUPER:
					var px := x + (sx + 0.5) / SUPER - half
					var py := y + (sy + 0.5) / SUPER - half
					var u := px * c - py * sn + w / 2.0
					var v := px * sn + py * c + h / 2.0
					if u < 0.0 or v < 0.0 or u >= w or v >= h:
						continue
					var col := src.get_pixel(int(u), int(v))
					if col.a < 0.5:
						continue
					opaque += 1
					var n: int = counts.get(col, 0) + 1
					counts[col] = n
					if n > best_n:
						best_n = n
						best = col
			if opaque * 2 > SUPER * SUPER:
				dst.set_pixel(ox + x, y, best)


## A beam: the sprite's left end (the flare) plus its body stretched to `length` pixels.
static func stretch_beam(src: Image, length: int) -> Image:
	var img := src.duplicate()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	var w: int = img.get_width()
	var h: int = img.get_height()
	var head := mini(w / 3, 8)
	var out := Image.create_empty(maxi(length, w), h, false, Image.FORMAT_RGBA8)
	out.blit_rect(img, Rect2i(0, 0, head, h), Vector2i.ZERO)
	var body: int = w - head
	for x in range(head, out.get_width()):
		var sx := head + (x - head) % maxi(body, 1)
		for y in h:
			out.set_pixel(x, y, img.get_pixel(sx, y))
	return out


## The frame index (0-15) for a direction.
static func frame_for(dir: Vector2) -> int:
	return posmod(roundi(dir.angle() / (TAU / FRAMES)), FRAMES)
