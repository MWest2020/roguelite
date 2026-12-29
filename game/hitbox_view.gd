extends Node2D
## The player's hitbox, drawn on top of everything (style guide §3 rule 1): a 4x4 white core
## (the Core's hitbox: radius CoreSim.PLAYER_RADIUS = 4 world units = 2 game pixels, since v0.2)
## in a player-orange ring and an ink ring, so it reads on any floor (v0.17: the outer rings only
## while an enemy shot is near).
## Debug (balance file [debug] show_hitboxes, debug builds only): every live enemy's hurtbox
## (yellow capsule: where the player's shots hit) and its body reach (red circle: touching the
## player there hurts, the body radius + CoreSim.PLAYER_CONTACT).

var sim: CoreSim
var pal := {}
var show_enemies := false

const HURT_COLOR := Color(1.0, 0.85, 0.1, 0.9)
const BODY_COLOR := Color(1.0, 0.25, 0.2, 0.9)


func _draw() -> void:
	if sim == null:
		return
	if show_enemies:
		_draw_enemies()
	var p := GameView.to_screen(sim.player_pos)
	# v0.17 round 4 (the 12 px target hid the redrawn figure): 8 px at rest, an ink square, a
	# player-orange ring and the white core; the full 12 px target comes back while an enemy shot
	# is within NEAR units, when it matters.
	var alert := _shot_near() or sim.player_iframes > 0.0
	if GameView.style_a:
		# Style A (both reviewers of phase 1: the orange square covered a figure's lower body):
		# on the buffer's pixels and small. At rest the hitbox itself, a white 3 x 3 core in a
		# one-pixel ink line; while a shot is near or the player blinks after a hit, a one-pixel
		# ring in the player's orange round it and ink round that (9 x 9 in all). Opaque, so it
		# reads on any floor (AGENTS.md rule 8).
		# (third gate round: the white core read as a debug block on the chest. At rest it is a
		# dot in the player's own orange in an ink edge; the white core and the ring only come
		# when it matters.)
		var o := AUi.to_px(p)
		if alert:
			draw_rect(AUi.px_rect(o.x - 4, o.y - 4, 9, 9), pal["ink"])
			draw_rect(AUi.px_rect(o.x - 3, o.y - 3, 7, 7), pal["player"])
			draw_rect(AUi.px_rect(o.x - 2, o.y - 2, 5, 5), pal["ink"])
			draw_rect(AUi.px_rect(o.x - 1, o.y - 1, 3, 3), Color.WHITE)
		else:
			draw_rect(AUi.px_rect(o.x - 2, o.y - 2, 5, 5), pal["ink"])
			draw_rect(AUi.px_rect(o.x - 1, o.y - 1, 3, 3), pal["player"])
			draw_rect(AUi.px_rect(o.x - 1, o.y - 1, 1, 1), Color("#FFC56B"))
		return
	if alert:
		draw_rect(Rect2(p - Vector2(6, 6), Vector2(12, 12)), pal["ink"])
		draw_rect(Rect2(p - Vector2(5, 5), Vector2(10, 10)), pal["player"])
	# Round 10 (both reviewers: a sticker on the chest): at rest only the white core in a thin ink
	# ring, half see-through; the orange target while a threat is near.
	var ink: Color = pal["ink"]
	if alert:
		draw_rect(Rect2(p - Vector2(4, 4), Vector2(8, 8)), ink)
		draw_rect(Rect2(p - Vector2(3, 3), Vector2(6, 6)), pal["player"])
		draw_rect(Rect2(p - Vector2(2, 2), Vector2(4, 4)), Color.WHITE)
	else:
		draw_rect(Rect2(p - Vector2(3, 3), Vector2(6, 6)), Color(ink, REST_ALPHA))
		draw_rect(Rect2(p - Vector2(2, 2), Vector2(4, 4)), Color(1, 1, 1, REST_ALPHA + 0.2))


const NEAR := 56.0
const REST_ALPHA := 0.6


func _shot_near() -> bool:
	var es := sim.eshots
	for i in es.count:
		if es.dead[i] == 0 and es.pos[i].distance_squared_to(sim.player_pos) < NEAR * NEAR:
			return true
	return false


func _draw_enemies() -> void:
	var en := sim.enemies
	var s := GameView.SCALE
	for e in en.count:
		if en.alive[e] == 0:
			continue
		var c := GameView.to_screen_f(en.pos[e])
		var r: float = en.hurt_r[e] * s
		# Lore round 3: a wide hurtbox, the rounded box (c.x +- w, c.y - up .. c.y) grown by r.
		if en.hurt_w[e] > 0.0:
			var box := Rect2(c + Vector2(-en.hurt_w[e], -en.hurt_up[e]) * s, Vector2(en.hurt_w[e] * 2.0, en.hurt_up[e]) * s)
			draw_rect(box.grow(r), HURT_COLOR, false, 1.0)
			draw_arc(c, (en.radius[e] + CoreSim.PLAYER_CONTACT) * s, 0.0, TAU, 24, BODY_COLOR, 1.0)
			continue
		var top := c - Vector2(0, en.hurt_up[e] * s)
		var bottom := c + Vector2(0, en.hurt_down[e] * s)
		draw_arc(top, r, PI, TAU, 16, HURT_COLOR, 1.0)
		draw_arc(bottom, r, 0.0, PI, 16, HURT_COLOR, 1.0)
		draw_line(top + Vector2(-r, 0), bottom + Vector2(-r, 0), HURT_COLOR, 1.0)
		draw_line(top + Vector2(r, 0), bottom + Vector2(r, 0), HURT_COLOR, 1.0)
		draw_arc(c, (en.radius[e] + CoreSim.PLAYER_CONTACT) * s, 0.0, TAU, 24, BODY_COLOR, 1.0)
