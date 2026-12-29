extends Node2D
## The player's hitbox, drawn on top of everything (style guide §3 rule 1): a 4x4 white core
## (the Core's hitbox: radius CoreSim.PLAYER_RADIUS = 4 world units = 2 game pixels, since v0.2)
## in a player-orange ring and an ink ring, so it reads on any floor (v0.17: the outer rings only
## while an enemy shot is near). Style A: nothing at rest, a ring under the HUD when it matters
## (ARing).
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
		# Style A draws no hitbox here: this node lies over the HUD, and a mark drawn over
		# everything read as a pasted square on the hero's chest in every review round. The
		# ring is drawn by ARing, under the HUD, and only when it matters (a_under).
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
## Style A: the ring comes a little earlier (it is all there is: at rest nothing is drawn).
const A_NEAR := 72.0
const REST_ALPHA := 0.6


func _shot_near(near := NEAR) -> bool:
	var es := sim.eshots
	for i in es.count:
		if es.dead[i] == 0 and es.pos[i].distance_squared_to(sim.player_pos) < near * near:
			return true
	return false


## Style A: puts the hitbox's ring in the tree right under `hud` (main.gd `_a_setup`), so it
## lies over the room, every figure and every shot, and under the HUD's text and banners.
func a_under(hud: Node) -> void:
	var ring := ARing.new()
	ring.name = "HitboxRing"
	ring.view = self
	hud.get_parent().add_child(ring)
	hud.get_parent().move_child(ring, hud.get_index())


## Style A's hitbox (phase 1c). At rest NOTHING is drawn: the hero's own figure shows where it
## is, and the mark on its chest was what both reviewers took for a debug square. While an
## enemy shot is within A_NEAR units, or the hero blinks after a hit (AGENTS.md rule 8: the
## hitbox is readable when it matters), the hitbox itself shows: a white 3 x 3 core in an ink
## line (the Core's hitbox, radius 4 world units), and round it an open ring in the player's
## orange between two ink lines, 13 pixels across, through which the hero stays visible. Whole
## buffer pixels, opaque, under the HUD.
class ARing:
	extends Node2D

	var view: Node2D
	## The ring's pixels: a circle of radius 6 about the middle, one pixel wide.
	const RING := [
		[-2, -6], [-1, -6], [0, -6], [1, -6], [2, -6], [-4, -5], [-3, -5], [3, -5], [4, -5], [-5, -4], [5, -4],
		[-5, -3], [5, -3], [-6, -2], [6, -2], [-6, -1], [6, -1], [-6, 0], [6, 0], [-6, 1], [6, 1], [-6, 2], [6, 2],
		[-5, 3], [5, 3], [-5, 4], [5, 4], [-4, 5], [-3, 5], [3, 5], [4, 5], [-2, 6], [-1, 6], [0, 6], [1, 6], [2, 6]]

	func _process(_dt: float) -> void:
		queue_redraw()

	func _draw() -> void:
		if view == null or not is_instance_valid(view) or not view.visible or view.sim == null or not GameView.style_a:
			return
		var sim: CoreSim = view.sim
		if sim.player_dead or not (view._shot_near(A_NEAR) or sim.player_iframes > 0.0):
			return
		var o := AUi.to_px(GameView.to_screen(sim.player_pos))
		var ink: Color = view.pal["ink"]
		# (the ink first, one pixel round every ring pixel, then the orange on it)
		for q in RING:
			draw_rect(AUi.px_rect(o.x + q[0] - 1, o.y + q[1] - 1, 3, 3), ink)
		for q in RING:
			draw_rect(AUi.px_rect(o.x + q[0], o.y + q[1], 1, 1), view.pal["player"])
		draw_rect(AUi.px_rect(o.x - 2, o.y - 2, 5, 5), ink)
		draw_rect(AUi.px_rect(o.x - 1, o.y - 1, 3, 3), Color.WHITE)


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
