class_name TentacleView
extends Node2D
## v0.15i (Mark, 19 Dec 2026, on preview forms-2: "Super werk op de sprites. Tentacles beweegt ook
## als er een enemy komt? (it lashed out)"): the worn tentacle itself moves. Since v0.15f it lies on
## the floor behind the right foot (art/mutations-v15/build.py), while the lash was drawn from the
## chest as a separate teal line (game/fx_view.gd); now
##   - when a colleague comes within `alert` world units, the tentacle rises off the floor and
##     points at it, swaying a little (the sprite makes way for this drawn one);
##   - when the arm lashes (CoreSim ev_lash: the strike every 0.9 s, the auto lash, the use button)
##     this same tentacle whips out from its root to the colleague (or the pickup, or into the air)
##     and curls back, in its own plum, with its suckers and its eye at the tip.
## What the lash does is unchanged (v0.14, docs/explanation/v0.14-plan.md: a strike of 1x a shot's
## damage and a shove of CoreSim.LASH_SHOVE; the lash proper holds and pulls), so the balance is the
## same. View only: it reads the sim and never changes it. Theme data: theme.json `tentacle`.
##
## v0.15m (Mark, 21 Dec 2026, on polish-3: "Tentakel is super cool, misschien vanuit rug laten
## groeien, ipv op de grond?"): it grows out of the upper back instead of the floor. The root sits
## behind the torso (hidden by the body, this node draws behind its parent), the resting curve rises
## past the right shoulder beside the head; risen, it points from the shoulder at the colleague; a
## lash starts at the back, arches over the shoulder and comes down on the colleague.
## A child of the player sprite, drawn behind it like the mutation strips (show_behind_parent);
## (0, 0) is the player's feet.

const WHIP_LIFE := 0.28
## The share of a whip spent going out (the rest is the curl back).
const WHIP_OUT := 0.32
const ALERT_GLIDE := 0.18
const POINTS := 26

var sim: CoreSim = null
## theme.json `tentacle`: wear (the wearable it replaces), alert (world units), root and rest
## (the sprite's own curve, pixels from the feet, facing right), colours.
var cfg := {}
var worn := false
var flip := false
## [target (local pixels from the feet, as on screen), seconds left]
var _whips: Array = []
var _alert := 0.0
## v0.15m: the direction (on screen) to the nearest colleague; the tip points from the shoulder.
var _alert_dir := Vector2.RIGHT
var _sway := 0.0


func setup(tentacle_cfg: Dictionary) -> void:
	cfg = tentacle_cfg
	show_behind_parent = true


## True while the drawn tentacle stands in for the worn sprite (an alert or a whip).
func active() -> bool:
	return worn and (not _whips.is_empty() or _alert > 0.02)


func whipping() -> bool:
	return worn and not _whips.is_empty()


## A new run: nothing of the last one's whips or alert carries over.
func reset() -> void:
	_whips.clear()
	_alert = 0.0
	_alert_dir = Vector2.RIGHT
	_sway = 0.0
	worn = false
	queue_redraw()


## Once per simulated tick: the tick's lashes and the nearest colleague.
func ingest() -> void:
	if sim == null or not worn or cfg.is_empty():
		_whips.clear()
		_alert = 0.0
		return
	var feet := GameView.to_screen_f(sim.player_pos)
	for l in sim.ev_lash:
		if str(l[2]) == "whip":
			continue  # Vera's Patch Cable: its own cable from the hand (fx_view)
		# Where fx_view puts the sparks of the hit (10 world units up), from the feet.
		var to: Vector2 = GameView.to_screen_f(l[1] + Vector2(0, -10)) - feet - Vector2(0, float(cfg.get("feet", 16)))
		_whips = [[to, WHIP_LIFE]]
	var near := -1
	var best := float(cfg.get("alert", 110.0))
	for e in sim.enemies.count:
		if sim.enemies.alive[e] == 0:
			continue
		var d: float = sim.enemies.pos[e].distance_to(sim.player_pos)
		if d < best:
			best = d
			near = e
	if near >= 0:
		_alert_dir = (sim.enemies.pos[near] - sim.player_pos).normalized()


## Per tick, after ingest: the whips run down, the alert glides in or out.
func advance(dt: float) -> void:
	var near := false
	if sim != null and worn:
		var reach := float(cfg.get("alert", 110.0))
		for e in sim.enemies.count:
			if sim.enemies.alive[e] != 0 and sim.enemies.pos[e].distance_to(sim.player_pos) < reach:
				near = true
				break
	_alert = move_toward(_alert, 1.0 if near and not sim.player_dead else 0.0, dt / ALERT_GLIDE)
	_sway += dt
	for w in _whips:
		w[1] -= dt
	_whips = _whips.filter(func(w): return w[1] > 0.0)
	queue_redraw()


## Facing right is the sprite's own side; facing left mirrors x (the strip is mirrored too).
func _mirror(v: Vector2) -> Vector2:
	return Vector2(-v.x, v.y) if flip else v


func _pt(a: Array) -> Vector2:
	return Vector2(float(a[0]), float(a[1]))


static func _bez(p0: Vector2, p1: Vector2, p2: Vector2, t: float) -> Vector2:
	return p0.lerp(p1, t).lerp(p1.lerp(p2, t), t)


## The resting curve of the sprite (theme.json `rest`: two quadratic segments), POINTS points.
func rest_points() -> PackedVector2Array:
	var root := _pt(cfg.get("root", [1, -22]))
	var r: Array = cfg.get("rest", [[12, -27], [14, -40], [15, -56], [22, -53]])
	var a := _pt(r[0])
	var b := _pt(r[1])
	var c := _pt(r[2])
	var d := _pt(r[3])
	var out := PackedVector2Array()
	for i in POINTS:
		var t := float(i) / (POINTS - 1)
		out.append(_bez(root, a, b, t / 0.6) if t < 0.6 else _bez(b, c, d, (t - 0.6) / 0.4))
	return out


## v0.15m: where the risen tip points, local and facing right: from the shoulder towards the
## colleague (mirrored when the player faces left), never below the hip.
func alert_tip() -> Vector2:
	var tip := _pt(cfg.get("shoulder", [14, -38])) + _mirror(_alert_dir) * float(cfg.get("point", 26))
	tip.y = minf(tip.y, -12.0)
	return tip


## The tentacle risen and pointing at `tip` (local, facing right): a bow of `sway` pixels, and an
## S-wave of `wave` pixels travelling along it (`phase`), zero at the root and the tip.
## v0.15m: out of the back, its bend stays at least `arch` pixels above the shoulder, so it comes
## up over the shoulder before it goes anywhere.
func reach_points(tip: Vector2, sway: float, wave := 0.0, phase := 0.0) -> PackedVector2Array:
	var root := _pt(cfg.get("root", [1, -22]))
	var dv := tip - root
	var n := Vector2(-dv.y, dv.x).normalized() if dv.length() > 0.1 else Vector2.UP
	var ctrl := root.lerp(tip, 0.45) + Vector2(0, -4)
	if cfg.has("shoulder"):
		# A colleague lower than the root pulls the curve down: the bend rises by half that drop
		# too, so a lash at someone below still comes up over the shoulder first (agy's review).
		ctrl.y = minf(ctrl.y, _pt(cfg["shoulder"]).y - float(cfg.get("arch", 26)) - 0.5 * maxf(tip.y - root.y, 0.0))
	ctrl += n * sway
	var out := PackedVector2Array()
	for i in POINTS:
		var t := float(i) / (POINTS - 1)
		out.append(_bez(root, ctrl, tip, t) + n * wave * sin(t * TAU - phase) * sin(t * PI))
	return out


## The curve this frame, facing right (mirrored when drawn): the rest, blended towards the alert
## pose, blended towards the whip.
func pose() -> PackedVector2Array:
	var pts := rest_points()
	if _alert > 0.0:
		var a := reach_points(alert_tip(), 3.0 * sin(_sway * 5.0))
		var k := smoothstep(0.0, 1.0, _alert)
		for i in POINTS:
			pts[i] = pts[i].lerp(a[i], k)
	if not _whips.is_empty():
		var w: Array = _whips[0]
		var u := 1.0 - float(w[1]) / WHIP_LIFE
		var ext := ease(u / WHIP_OUT, 0.4) if u < WHIP_OUT else 1.0 - ease((u - WHIP_OUT) / (1.0 - WHIP_OUT), 2.2)
		var target: Vector2 = _mirror(w[0])
		var max_len := float(cfg.get("max_reach", 110.0))
		var root := _pt(cfg.get("root", [1, -22]))
		if (target - root).length() > max_len:
			target = root + (target - root).normalized() * max_len
		# The whip: an S-wave runs along it on the way out and dies down as it lands, then it curls back.
		var wv := reach_points(pts[POINTS - 1].lerp(target, ext), 6.0 * (1.0 - u), 7.0 * (1.0 - ext * 0.7), u * TAU * 1.5)
		for i in POINTS:
			pts[i] = pts[i].lerp(wv[i], clampf(ext * 1.6, 0.0, 1.0))
	return pts


## The pose resampled every ~1.2 pixels along its length, so a long whip stays one body (agy's
## review: 26 discs over 90 pixels came apart into dots).
static func dense(pts: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in pts.size() - 1:
		var a := pts[i]
		var b := pts[i + 1]
		var steps := maxi(1, int(ceilf(a.distance_to(b) / 1.2)))
		for k in steps:
			out.append(a.lerp(b, float(k) / steps))
	out.append(pts[pts.size() - 1])
	return out


func _draw() -> void:
	if not active():
		return
	var pts := dense(pose())
	var col: Dictionary = cfg.get("colors", {})
	var light := Color.html(str(col.get("light", "#a47c96")))
	var mid := Color.html(str(col.get("mid", "#745470")))
	var dark := Color.html(str(col.get("dark", "#48324c")))
	var ink := Color.html(str(col.get("ink", "#14121c")))
	var bone := Color.html(str(col.get("bone", "#ece4d2")))
	var sclera := Color.html(str(col.get("sclera", "#e8dec4")))
	var iris := Color.html(str(col.get("iris", "#802c34")))
	var s := -1.0 if flip else 1.0
	var n := pts.size()
	var at := PackedVector2Array()
	var normal := PackedVector2Array()  # the underside: the normal that points down the screen
	for i in n:
		at.append(Vector2(pts[i].x * s, pts[i].y).round())
		var tan := (pts[mini(i + 1, n - 1)] - pts[maxi(i - 1, 0)]) * Vector2(s, 1)
		var nv := Vector2(-tan.y, tan.x).normalized() if tan.length() > 0.01 else Vector2.DOWN
		normal.append(nv if nv.y >= 0.0 else -nv)
	var radius := func(i: int) -> float: return 3.2 * (1.0 - float(i) / n) + 0.8
	# Ink outline, the dark underside, the body, a light top.
	for i in n:
		draw_circle(at[i], radius.call(i) + 1.0, ink, true, -1.0, false)
	for i in n:
		draw_circle(at[i] + normal[i] * 0.5, radius.call(i), dark, true, -1.0, false)
	for i in n:
		draw_circle(at[i] - normal[i] * 0.3, maxf(radius.call(i) - 0.6, 0.5), mid, true, -1.0, false)
	for i in range(0, n - 6):
		draw_circle((at[i] - normal[i] * radius.call(i) * 0.45).round(), maxf(radius.call(i) * 0.3, 0.5), light, true, -1.0, false)
	# Pale suckers on the underside, every few pixels, not too near the tip.
	for i in range(3, n - 8, 4):
		draw_rect(Rect2((at[i] + normal[i] * (radius.call(i) - 0.8)).round(), Vector2(1, 1)), bone)
	# Its eye, a few pixels from the tip on a small swelling, looking where the tip goes.
	var ke := maxi(n - 6, 0)
	var e := at[ke]
	var look := (at[n - 1] - at[maxi(n - 3, 0)]).normalized()
	draw_circle(e, 3.0, ink, true, -1.0, false)
	draw_circle(e, 2.2, mid, true, -1.0, false)
	draw_rect(Rect2(e - Vector2(1, 1), Vector2(2, 2)), sclera)
	draw_rect(Rect2((e - Vector2(0.5, 0.5) + look * 0.6).floor(), Vector2(1, 1)), iris)
