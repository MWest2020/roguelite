extends Node2D
## v0.17 anim pass, round 2: a TRIAL light-and-particle overlay, off by default (Mark, 25 Dec:
## "Three.js erbij?"; the coordinator: only as an optional lighting/particle overlay, never in
## place of the pixel style). Plain canvas drawing in Godot instead of a three.js layer: the game is
## one Godot canvas on the Web, so a second WebGL context on top would double the GPU cost on a
## phone and could not follow the camera, the y-sort or the hit-stop. Everything here is a handful
## of additive sprites and 1 px rects on the 480x270 grid, so it stays pixel art.
##
## On with the game flag `--light-fx`, or on the Web with `?lightfx=1` in the address. Only in one
## room: the floor's start room (in a `--room=` test room: that room). Three things:
## - the ceiling panels' pools hum: a slow breath of their brightness, and now and then one panel
##   stutters for a few frames (a tired tube), in whole bands so the light keeps its stepped edges;
## - dust motes drift down through the light cones (seen only inside a cone, brighter near its
##   middle), a fixed set of 56 placed by a hash of their index (no random draws: AGENTS.md rule 5);
## - a small, banded pool of light walks with the player.
## Cost: 3-4 sprites and at most 56 rects a frame; no shader, no texture uploads after start-up.

var pack: ThemePack
var pal := {}
## The game (main.gd): its `sim` is read every frame (a new run makes a new one).
var host: Node
var sim: CoreSim

const MOTES := 56
const PLAYER_R := 34.0

var _panels: Array = []
var _pool := {}
var _panel_sprites: Array[Sprite2D] = []
var _player_glow: Sprite2D
var _active := false
var _mote_col := Color(1.0, 0.97, 0.86)


func _ready() -> void:
	var data: Dictionary = pack.meta.get("lighting", {}) if pack != null else {}
	_panels = data.get("panels", [])
	_pool = data.get("pool", {})
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	for p in _panels:
		var s := Sprite2D.new()
		s.texture = ImageTexture.create_from_image(_cone_image())
		s.centered = false
		s.material = add
		s.position = Vector2(float(p[0]) - s.texture.get_width() / 2.0, float(_pool.get("topY", 28)))
		add_child(s)
		_panel_sprites.append(s)
	_player_glow = Sprite2D.new()
	_player_glow.texture = ImageTexture.create_from_image(_disc_image(PLAYER_R))
	_player_glow.material = add
	add_child(_player_glow)
	visible = false


## A cone under a panel, three bands, its own brightness 0..1 (the sprite's modulate scales it).
func _cone_image() -> Image:
	var top_w := float(_pool.get("topHalfWidth", 26))
	var bottom_w := float(_pool.get("bottomHalfWidth", 56))
	var h := int(float(_pool.get("floorY", 150)) - float(_pool.get("topY", 28)))
	var w := int(bottom_w * 2.0) + 2
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in h:
		var t := float(y) / maxf(h - 1.0, 1.0)
		var half := lerpf(top_w, bottom_w, t)
		for x in w:
			var dx := absf(x - w / 2.0) / half
			if dx >= 1.0:
				continue
			var v := (1.0 - dx * dx) * lerpf(1.0, 0.55, t)
			var band := floorf(v * 3.0) / 3.0
			if band <= 0.0:
				continue
			img.set_pixel(x, y, Color(band, band * 0.98, band * 0.9, 1.0))
	return img


func _disc_image(r: float) -> Image:
	var n := int(r * 2.0) + 1
	var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n:
		for x in n:
			var ex := (x - r) / r
			var ey := (y - r) / (r * 0.6)
			var d := ex * ex + ey * ey
			if d >= 1.0:
				continue
			var band := floorf((1.0 - d) * 3.0) / 3.0
			if band > 0.0:
				img.set_pixel(x, y, Color(band, band * 0.96, band * 0.86, 1.0))
	return img


func _room_wants() -> bool:
	if not sim.floor_mode:
		return true
	return sim.floor.room(sim.room_id).kind == "start"


static func _hash(i: int, salt: int) -> float:
	var h := (i * 73856093) ^ (salt * 19349663)
	h = (h ^ (h >> 13)) * 1274126177
	return float((h ^ (h >> 16)) & 0xFFFF) / 65535.0


func _process(_delta: float) -> void:
	sim = host.get("sim") if host != null else null
	_active = sim != null and _room_wants()
	visible = _active
	if not _active:
		return
	var t := sim.tick
	for i in _panel_sprites.size():
		# A slow hum, and now and then (every ~7 s, each panel at its own time) a 6-tick stutter.
		var hum := 0.075 + 0.012 * sin(float(t) * 0.05 + i * 2.1)
		var cyc := (t + i * 197) % 420
		if cyc < 6 and cyc % 3 != 2:
			hum *= 0.35
		_panel_sprites[i].modulate = Color(hum, hum, hum, 1.0)
	var pp := GameView.to_screen(sim.player_pos)
	_player_glow.position = pp + Vector2(0, -6)
	_player_glow.modulate = Color(0.06, 0.06, 0.06, 1.0)
	queue_redraw()


func _draw() -> void:
	if not _active or _panels.is_empty():
		return
	var top_y := float(_pool.get("topY", 28))
	var floor_y := float(_pool.get("floorY", 150))
	var top_w := float(_pool.get("topHalfWidth", 26))
	var bottom_w := float(_pool.get("bottomHalfWidth", 56))
	var span := floor_y - top_y
	for i in MOTES:
		var p: Array = _panels[i % _panels.size()]
		# Each mote falls slowly through its cone and sways a pixel or two; its cycle is its own.
		var speed := 4.0 + 6.0 * _hash(i, 1)
		var y := fposmod(_hash(i, 2) * span + float(sim.tick) / 60.0 * speed, span)
		var tt := y / span
		var half := lerpf(top_w, bottom_w, tt)
		var x := float(p[0]) + (_hash(i, 3) * 2.0 - 1.0) * half * 0.85 + roundf(1.5 * sin(float(sim.tick) * 0.03 + i))
		var inside := 1.0 - absf(x - float(p[0])) / half
		if inside <= 0.0:
			continue
		var a := clampf(inside * 1.4, 0.0, 1.0) * (0.35 + 0.4 * _hash(i, 4)) * (1.0 - tt * 0.5)
		draw_rect(Rect2(Vector2(roundf(x), roundf(top_y + y)), Vector2.ONE), Color(_mote_col, a))
