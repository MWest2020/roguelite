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
		if _rings.size() < 40:
			_rings.append([ev[0], ev[1], 0.18])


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
	queue_redraw()


func _draw() -> void:
	var ring_c: Color = pal["player-shot"]
	for r in _rings:
		var c := ring_c
		c.a = 0.35 * r[2] / 0.18
		draw_arc(GameView.to_screen(r[0]), r[1] * GameView.SCALE, 0.0, TAU, 24, c, 1.0)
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
