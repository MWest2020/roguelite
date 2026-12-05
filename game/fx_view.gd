extends Node2D
## Visual-only effects, drawn from the simulation's per-tick events with the visual RNG stream:
## a freed colleague's glitch-pixel puff (teal and violet, no gore: style guide §1), explosion
## rings, status pips over enemies. Nothing here changes the simulation. Effects live in world units
## and are drawn on the game grid through GameView.

const PUFF := 14
const PUFF_LIFE := 0.5

var sim: CoreSim
var pal := {}
var status_colors: Array[Color] = []
var _parts: Array = []
var _rings: Array = []
## v0.2: dust bursts (the eraser's chalk cloud, a bursting screen): three frames from the theme.
var dust_frames: Array[Texture2D] = []
## True while the build carries an item tagged fx:dust: its explosions are dust clouds.
var dust_on := false
var _dust: Array = []
## SNORT's zaps: [from, to, seconds left].
var _zaps: Array = []
const DUST_LIFE := 0.3
## v0.3 level-ups: [centre, seconds left] of a rising ring of teal and paper sparks.
var _levels: Array = []
const LEVEL_LIFE := 0.7


func level_up(at: Vector2) -> void:
	_levels.append([at, LEVEL_LIFE])
	var rng := sim.rng.visual
	for k in 28:
		var a := TAU * k / 28.0
		var colour: Color = [pal["possessed"], pal["paper"], pal["fluorescent"]][rng.randi_range(0, 2)]
		_parts.append([at + Vector2(cos(a), sin(a) * 0.6) * 14.0, Vector2(cos(a) * 70.0, sin(a) * 40.0 - 90.0), 0.6, colour, 2])


func ingest() -> void:
	var rng := sim.rng.visual
	for ev in sim.ev_defeated:
		var p: Vector2 = ev[0]
		for k in PUFF:
			var colour: Color = [pal["possessed"], pal["void"], pal["glitch-cyan"], pal["paper"]][rng.randi_range(0, 3)]
			_parts.append([p + Vector2(rng.randf_range(-6, 6), rng.randf_range(-14, 4)),
				Vector2(rng.randf_range(-40, 40), rng.randf_range(-60, 10)), PUFF_LIFE * rng.randf_range(0.6, 1.0), colour,
				rng.randi_range(1, 2)])
		if _parts.size() > 800:
			_parts = _parts.slice(_parts.size() - 800)
	for ev in sim.ev_explosions:
		if dust_on and not dust_frames.is_empty():
			if _dust.size() < 60:
				_dust.append([ev[0], DUST_LIFE, DUST_LIFE])
		elif _rings.size() < 40:
			_rings.append([ev[0], ev[1], 0.18])
	for z in sim.ev_zaps:
		_zaps.append([z[0], z[1], 0.12])
	for c in sim.ev_broken:
		_dust.append([c, DUST_LIFE * 1.6, DUST_LIFE * 1.6])
		for k in PUFF * 3:
			var colour: Color = [pal["glitch-cyan"], pal["paper"], pal["possessed"]][rng.randi_range(0, 2)]
			_parts.append([c + Vector2(rng.randf_range(-10, 10), rng.randf_range(-20, 4)),
				Vector2(rng.randf_range(-120, 120), rng.randf_range(-140, 30)), PUFF_LIFE * rng.randf_range(0.6, 1.2), colour, 2])


func advance(dt: float) -> void:
	var keep := []
	for p in _parts:
		p[2] -= dt
		if p[2] > 0.0:
			p[0] += p[1] * dt
			p[1] *= 0.9
			keep.append(p)
	_parts = keep
	var keep_r := []
	for r in _rings:
		r[2] -= dt
		if r[2] > 0.0:
			keep_r.append(r)
	_rings = keep_r
	var keep_d := []
	for d in _dust:
		d[1] -= dt
		if d[1] > 0.0:
			keep_d.append(d)
	_dust = keep_d
	var keep_z := []
	for z in _zaps:
		z[2] -= dt
		if z[2] > 0.0:
			keep_z.append(z)
	_zaps = keep_z
	var keep_l := []
	for l in _levels:
		l[1] -= dt
		if l[1] > 0.0:
			keep_l.append(l)
	_levels = keep_l
	queue_redraw()


func _draw() -> void:
	var ring_c: Color = pal["player-shot"]
	for r in _rings:
		var c := ring_c
		c.a = 0.35 * r[2] / 0.18
		draw_arc(GameView.to_screen(r[0]), r[1] * GameView.SCALE, 0.0, TAU, 24, c, 1.0)
	for l in _levels:
		var t: float = 1.0 - l[1] / LEVEL_LIFE
		var c: Color = pal["possessed"]
		c.a = 0.9 * (1.0 - t)
		draw_arc(GameView.to_screen(l[0]) + Vector2(0, -10 - 16 * t), 6.0 + 26.0 * t, 0.0, TAU, 28, c, 2.0)
	for z in _zaps:
		draw_line(GameView.to_screen(z[0]), GameView.to_screen(z[1]) + Vector2(0, -12), pal["firewall"], 1.0)
	for d in (_dust if not dust_frames.is_empty() else []):
		var f: int = clampi(int((1.0 - d[1] / d[2]) * dust_frames.size()), 0, dust_frames.size() - 1)
		var t := dust_frames[f]
		draw_texture(t, (GameView.to_screen(d[0]) - t.get_size() / 2.0).floor(), Color(1, 1, 1, 0.85))
	for p in _parts:
		draw_rect(Rect2(GameView.to_screen(p[0]), Vector2(p[4], p[4])), p[3])
	if sim == null:
		return
	var en := sim.enemies
	for e in en.count:
		if en.alive[e] == 0:
			continue
		var x := 0
		for k in sim.statuses.count():
			if en.has_status(e, k) and k < status_colors.size():
				var at: Vector2 = GameView.to_screen(en.pos[e]) + Vector2(-4 + x * 4, -42)
				draw_rect(Rect2(at - Vector2(1, 1), Vector2(4, 4)), pal["ink"])
				draw_rect(Rect2(at, Vector2(2, 2)), status_colors[k])
				x += 1
