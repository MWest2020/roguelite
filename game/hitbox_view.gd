extends Node2D
## The player's hitbox, drawn on top of everything (style guide §3 rule 1): a 4x4 white core
## (the Core's hitbox: radius CoreSim.PLAYER_RADIUS = 4 world units = 2 game pixels, since v0.2)
## in a player-orange ring and an ink ring, so it reads on any floor (v0.17: the outer rings only
## while an enemy shot is near). Style A: nothing at rest, the hitbox itself (7 pixels) under the
## HUD while an enemy shot is a threat (ARing).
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
## Style A (ARing): a shot counts as a threat within A_RANGE units while it comes closer and its
## path passes within A_PASS units of the hitbox, or anywhere within A_TOUCH units.
const A_RANGE := 72.0
const A_PASS := 24.0
const A_TOUCH := 12.0
## Ticks the mark stays after the last threat, so it does not flicker between two shots.
const A_HOLD := 6
## Ticks one step of the mark's two-step pulse lasts.
const A_PULSE := 6
const REST_ALPHA := 0.6


func _shot_near(near := NEAR) -> bool:
	var es := sim.eshots
	for i in es.count:
		if es.dead[i] == 0 and es.pos[i].distance_squared_to(sim.player_pos) < near * near:
			return true
	return false


## Style A: an enemy SHOT (never an enemy's body) that is about to matter: close and coming
## closer on a path that passes the hitbox, or all but touching it.
func a_threat() -> bool:
	var es := sim.eshots
	var at := sim.player_pos
	for i in es.count:
		if es.dead[i] != 0:
			continue
		var rel := at - es.pos[i]
		var d2 := rel.length_squared()
		if d2 < A_TOUCH * A_TOUCH:
			return true
		if d2 > A_RANGE * A_RANGE:
			continue
		var v := es.vel[i]
		var speed := v.length()
		if speed < 0.01 or rel.dot(v) <= 0.0:
			continue
		if absf(rel.cross(v)) / speed < A_PASS:
			return true
	return false


## Style A: puts the hitbox's mark in the tree right under `hud` (main.gd `_a_setup`), so it
## lies over the room, every figure and every shot, and under the HUD's text and banners.
## `wear`: the hero's worn items (StyleWear), whose hand pieces are drawn over the mark.
func a_under(hud: Node, wear = null) -> void:
	var ring := ARing.new()
	ring.name = "HitboxRing"
	ring.view = self
	ring.wear = wear
	hud.get_parent().add_child(ring)
	hud.get_parent().move_child(ring, hud.get_index())


## Style A's hitbox (phase 1c, second pass). At rest NOTHING is drawn: the hero's own figure
## shows where it is, and any mark on its chest was what the reviewers took for a debug square
## (the first pass's ring, 13 pixels across and on through whole fights, read as a target).
## The mark is the hitbox itself and nothing more: the Core's hitbox as a white 3 x 3 core in a
## one-pixel ink line, round that a one-pixel line in the palette's player-shot cyan that pulses
## in two steps, and (round 2 of phase 1c) an ink line round it all, 9 pixels across (cyan, not the player's orange: orange vanishes on Mike's vest and on Vera's
## jacket; cyan reads on all four and on Hank's green). It shows only while an enemy SHOT is a
## threat (a_threat: not an enemy's body, and never from the tick of a hit on, through the
## whole blink: the hero flashes already): AGENTS.md rule 8, readable when it matters. It comes in two ticks (the core, then
## the line) and goes the same way A_HOLD ticks after the last threat, so it does not flicker.
## Whole buffer pixels, opaque, under the HUD; nothing is drawn over it, not even what a hand holds.
class ARing:
	extends Node2D

	var view: Node2D
	var wear = null
	var _level := 0
	var _hold := 0
	var _tick := -1

	func _process(_dt: float) -> void:
		if view == null or not is_instance_valid(view) or view.sim == null:
			return
		var sim: CoreSim = view.sim
		if sim.tick != _tick:
			# (a new run starts its ticks again)
			if sim.tick < _tick:
				_level = 0
				_hold = 0
			_tick = sim.tick
			if sim.player_iframes > 0.0:
				# (gate 1 of phase 1c: the mark lay on the white, already-hit hero and stayed a
				# frame or two into the blink. From the tick of the hit it is gone at once.)
				_level = 0
				_hold = 0
			elif not sim.player_dead and view.a_threat():
				_hold = A_HOLD
				_level = mini(_level + 1, 2)
			else:
				_hold = maxi(_hold - 1, 0)
				if _hold == 0:
					_level = maxi(_level - 1, 0)
		queue_redraw()

	func _draw() -> void:
		if _level <= 0 or view == null or not is_instance_valid(view) or not view.visible or view.sim == null or not GameView.style_a:
			return
		var o := AUi.to_px(GameView.to_screen(view.sim.player_pos))
		var ink: Color = view.pal["ink"]
		if _level >= 2:
			# (an ink line all round, 9 x 9 without its corners: the mark reads on a white shirt
			# and beside a pink shot; in it the 7 x 7 cyan line, which pulses between the shot's
			# pale cyan and the deeper one every A_PULSE ticks)
			draw_rect(AUi.px_rect(o.x - 3, o.y - 4, 7, 9), ink)
			draw_rect(AUi.px_rect(o.x - 4, o.y - 3, 9, 7), ink)
			var line: Color = view.pal.get("player-shot", Color("#A8F0FF")) if (view.sim.tick / A_PULSE) % 2 == 0 else Color("#2DE2C4")
			draw_rect(AUi.px_rect(o.x - 2, o.y - 3, 5, 7), line)
			draw_rect(AUi.px_rect(o.x - 3, o.y - 2, 7, 5), line)
		draw_rect(AUi.px_rect(o.x - 2, o.y - 2, 5, 5), ink)
		draw_rect(AUi.px_rect(o.x - 1, o.y - 1, 3, 3), Color.WHITE)
		# (Nothing is drawn over the mark, not even what a hand holds: rule 8, the hitbox reads.)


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
