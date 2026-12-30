class_name StyleShots
extends RefCounted
## Style A's shots and their trails (docs/reference/style-a.md §3, §5; the pictures and the table
## `stylea/shots.json` are written by art/stylea/things/fx.py).
##
## A style A shot is drawn once per direction by the art build (sixteen pictures, each with its
## own closed rim and its light from the top left), so nothing is turned here: a shot is one
## quad of its sheet, on the buffer's pixels (GameView.snap), alpha 0 or 1.
## Behind every shot a trail: a broken, stepped streak of its hue from a sheet of its own
## (16 directions x 4 rows: short and long, each in two phases that alternate), laid under the
## shots at the shot's own position, so shot and trail never part by a pixel and the trail never
## covers a shot's face. A young or slow shot has the short one, a shot that stands still none.
## Cheap: MultiMeshes, one per (row, direction) of a sheet that is in use, made when first needed.
## View only: reads the Core's pools, draws no random thing.

## A sheet of `cols` x `rows` equal frames drawn with ONE MultiMesh: every shot is an instance
## whose custom data says which frame of the sheet it shows (the shader below moves the quad's
## UV to it). One draw call and one buffer a sheet, whatever the directions in flight (phase 1c;
## before it a sheet had a MultiMesh per (row, direction), up to 64, each with room for the
## whole pool). The buffer starts at 32 shots and doubles when a frame needs more, up to the
## pool's size; it is written once a frame.
class Layer extends Node2D:
	const FRAME_SHADER := "shader_type canvas_item;
uniform vec2 cells = vec2(1.0, 1.0);
void vertex() {
	UV = (UV + INSTANCE_CUSTOM.xy) / cells;
}"
	const FLOATS := 12
	const START := 32
	static var _shader: Shader = null

	var tex: Texture2D
	var frame := 0
	var cols := 1
	var rows := 1
	var capacity := 0
	var _mm: MultiMesh = null
	var _buf := PackedFloat32Array()
	var _n := 0
	var _shown := 0

	func setup(t: Texture2D, frame_px: int, cols_: int, rows_: int, cap: int) -> void:
		tex = t
		frame = frame_px
		cols = cols_
		rows = rows_
		capacity = cap
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	func _make() -> void:
		# (a frame's pixels are the buffer's: 3/4 of a layout unit each)
		var s := float(frame) / GameView.A_K
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = PackedVector2Array([Vector2(-s / 2, -s / 2), Vector2(s / 2, -s / 2), Vector2(s / 2, s / 2), Vector2(-s / 2, s / 2)])
		arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
		arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
		var quad := ArrayMesh.new()
		quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		_mm = MultiMesh.new()
		_mm.transform_format = MultiMesh.TRANSFORM_2D
		_mm.use_custom_data = true
		_mm.mesh = quad
		# (never smaller than what this frame has already put in the buffer)
		_mm.instance_count = maxi(mini(START, capacity), _buf.size() / FLOATS)
		_mm.visible_instance_count = 0
		if _buf.size() < _mm.instance_count * FLOATS:
			_buf.resize(_mm.instance_count * FLOATS)
		if _shader == null:
			_shader = Shader.new()
			_shader.code = FRAME_SHADER
		var mat := ShaderMaterial.new()
		mat.shader = _shader
		mat.set_shader_parameter("cells", Vector2(cols, rows))
		var mmi := MultiMeshInstance2D.new()
		mmi.multimesh = _mm
		mmi.texture = tex
		mmi.material = mat
		mmi.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(mmi)

	func begin() -> void:
		_n = 0

	## One frame at layout position `pos` (already on the buffer's grid), `scale_` a whole number.
	func put(pos: Vector2, col: int, row: int = 0, scale_: int = 1) -> void:
		if _n >= capacity:
			return
		var o := _n * FLOATS
		if o >= _buf.size():
			_buf.resize(mini(_buf.size() * 2, capacity * FLOATS) if _buf.size() > 0 else mini(START, capacity) * FLOATS)
		_buf[o] = scale_
		_buf[o + 1] = 0.0
		_buf[o + 2] = 0.0
		_buf[o + 3] = pos.x
		_buf[o + 4] = 0.0
		_buf[o + 5] = scale_
		_buf[o + 6] = 0.0
		_buf[o + 7] = pos.y
		_buf[o + 8] = col
		_buf[o + 9] = row
		_buf[o + 10] = 0.0
		_buf[o + 11] = 0.0
		_n += 1

	func finish() -> void:
		if _n == 0 and _shown == 0:
			return
		if _mm == null:
			_make()
		if _n > 0:
			if _mm.instance_count * FLOATS != _buf.size():
				_mm.instance_count = _buf.size() / FLOATS
			_mm.buffer = _buf
		_mm.visible_instance_count = _n
		_shown = _n

	func made() -> int:
		return 1 if _mm != null else 0

	func room() -> int:
		return _mm.instance_count if _mm != null else 0


## Seconds a shot flies before it has a trail.
const TRAIL_FROM := 0.05
## World units a second: under the first no trail, under the second the short one.
const TRAIL_MIN_SPEED := 24.0
const TRAIL_LONG_SPEED := 64.0
## The hand below the body's middle (layout units) and how long a shot takes to rise from it.
const HAND := 6.0
const HAND_TIME := 0.16
const E_HAND := 10.0
const E_HAND_TIME := 0.2
## Layout units a new enemy shot is drawn further out along its flight (gone within E_HAND_TIME).
const E_OUT := 8.0
## Phase 1d (the gate: "enemy shots appear at the feet, a fan stacked into one chevron for 2-3
## frames"): an enemy's shot is drawn leaving the hand of the strike that threw it (figures.json
## `hand`, StyleFigures.hand) and joins its true line within E_HAND_TIME. A fan leaves the hand
## dealt: each shot a step further out along its own line (FAN_R0 + level x FAN_STEP buffer pixels,
## the levels fan_levels picks so no two shots of the fan touch), held for FAN_HOLD and then let go
## over at least FAN_FADE so its picture never moves back: always ahead of the true shot, never
## behind it, so a shot is never shown later than it is. View only.
const FAN_R0 := 4.0
const FAN_STEP := 13.0
const FAN_HOLD := 0.15
const FAN_FADE := 0.2
## Seconds after its throw until a shot is drawn on its own line in every case (see release_shift).
const YOUNG := 1.4
## A fan's shots, centre to centre, at least this far apart (buffer pixels) while dealt.
const FAN_CLEAR := 13.0
## Phase 3: per fan of three dealt by _three_r, its outer shots' lead (buffer pixels), by fan_levels' key.
static var _three := {}
## Phase 3: per fan of eight to eleven (fan_levels' key) its near row's lead (buffer pixels).
static var _wide := {}
static var _levels := {}


## The levels (0, 1, 2) of the `n` shots of a fan `gap` degrees apart, in their order across the
## fan: the pattern whose closest two shots are furthest apart at the hand (up to FAN_CLEAR), a
## symmetric one on a tie, then the fewest steps out. One shot or a wide fan: all 0. Cached.
static func fan_levels(n: int, gap: float) -> PackedInt32Array:
	var key := "%d|%d" % [n, int(round(gap))]
	if _levels.has(key):
		return _levels[key]
	_three.erase(key)
	var best := PackedInt32Array()
	best.resize(maxi(n, 0))
	best.fill(0)
	# (floor 5 gate 1: a fan of eight to eleven, the CFO's budget cut of nine, is dealt too: in two
	# rows, every other shot a step further out, the near row as far out as keeps every other shot
	# FAN_CLEAR apart (fan_lead), so no two shots of the fan touch; the search is for seven and fewer)
	if n > 7 and n <= 11 and FAN_R0 * deg_to_rad(gap) < FAN_CLEAR:
		for j in n:
			best[j] = j % 2
		_wide[key] = maxf(FAN_R0, ceilf(FAN_CLEAR / maxf(2.0 * sin(deg_to_rad(gap)), 0.001)))
		_levels[key] = best
		return best
	if n >= 2 and n <= 7 and FAN_R0 * deg_to_rad(gap) < FAN_CLEAR:
		var best_score := [-1.0, 0, 1 << 30]
		for code in int(pow(3, n)):
			var lv := PackedInt32Array()
			lv.resize(n)
			var c := code
			var sum := 0
			for j in n:
				lv[j] = c % 3
				sum += lv[j]
				c /= 3
			var sym := 1
			for j in n:
				if lv[j] != lv[n - 1 - j]:
					sym = 0
			var d := 1e9
			for a in n:
				for b in range(a + 1, n):
					var ra := FAN_R0 + lv[a] * FAN_STEP
					var rb := FAN_R0 + lv[b] * FAN_STEP
					var ang := deg_to_rad(gap * (b - a))
					d = minf(d, sqrt(ra * ra + rb * rb - 2.0 * ra * rb * cos(ang)))
			d = snappedf(minf(d, FAN_CLEAR), 0.1)
			if d > best_score[0] or (d == best_score[0] and (sym > best_score[1] or (sym == best_score[1] and sum < best_score[2]))):
				best_score = [d, sym, sum]
				best = lv
	# (phase 3, f4 gate 1: "the Marketeer's shout starts 10 px ahead of the megaphone": in a fan of
	# three the middle shot, the one aimed at the hero, leaves at the hand and the two outer ones are
	# dealt out only as far as keeps them FAN_CLEAR apart, fan_lead; code review 2 L2: never closer,
	# so no two shots of the fan touch at the hand)
	if n == 3 and best.size() == 3 and best[1] == 0 and best[0] == best[2] and best[0] > 0:
		var r := _three_r(gap)
		if r < FAN_R0 + best[0] * FAN_STEP:
			best = PackedInt32Array([1, 0, 1])
			_three[key] = r
	_levels[key] = best
	return best


## Phase 3: buffer pixels out for the outer two shots of a fan of three `gap` degrees apart with its
## middle at FAN_R0: the least that keeps every pair of the three FAN_CLEAR apart.
static func _three_r(gap: float) -> float:
	var ang := deg_to_rad(gap)
	var r := ceilf(FAN_CLEAR / maxf(2.0 * sin(ang), 0.001))
	while sqrt(FAN_R0 * FAN_R0 + r * r - 2.0 * FAN_R0 * r * cos(ang)) < FAN_CLEAR:
		r += 1.0
	return r


## Phase 3: how far out (buffer pixels) shot `j`'s level `level` puts it in a fan of `n` shots `gap`
## degrees apart: FAN_R0 + level steps, or a fan of three's own lead (_three_r).
static func fan_lead(n: int, gap: float, level: int) -> float:
	if n > 7:
		var wkey := "%d|%d" % [n, int(round(gap))]
		if _wide.has(wkey):
			return float(_wide[wkey]) + level * FAN_STEP
	if n == 3 and level == 1:
		var key := "%d|%d" % [n, int(round(gap))]
		if _three.has(key):
			return float(_three[key])
	return FAN_R0 + level * FAN_STEP


## The levels of every fan the theme's attacks throw (enemies.json `attacks`: a shot of 2 to 11
## spread under 250 degrees; eight and more are dealt in two rows, fan_lead), worked out once at
## the start: the search is not done in the frame of a throw.
static func warm(p: ThemePack) -> void:
	var raw = JSON.parse_string(FileAccess.get_file_as_string(p.dir + str(p.meta.get("enemies", "enemies.json"))))
	if not raw is Dictionary:
		return
	for a in (raw.get("attacks", {}) as Dictionary).values():
		if not a is Dictionary:
			continue
		var n := int(a.get("count", 1))
		var spread := float(a.get("spread", 0.0))
		if n >= 2 and n <= 11 and spread > 0.0 and spread < 250.0:
			fan_levels(n, spread / (n - 1))


## Where an enemy's shot `age` seconds old is drawn, relative to its true place (layout units):
## `hand` is the way from its true place at the throw to the hand that threw it (it fades out
## over E_HAND_TIME), `dir` its flight, `lead` the buffer pixels it is dealt ahead (fan_levels),
## `speed` its speed in layout units a second (the lead is let go no faster than half of it).
static func release_shift(hand: Vector2, dir: Vector2, lead: float, age: float, speed: float, side := Vector2.ZERO) -> Vector2:
	# (the hand's part across the flight fades over E_HAND_TIME, a hand behind the body along it
	# too; what is ahead of the true shot, the lead and the hand's part along the flight when the
	# hand is ahead of the body, is one amount: held FAN_HOLD, then let go no faster than half the
	# shot's speed, so the picture never stops and never slides back towards the body)
	var along := hand.dot(dir) if dir.length_squared() > 0.0001 else 0.0
	var across := hand - dir * along
	var out := across * maxf(0.0, 1.0 - age / E_HAND_TIME)
	var ahead := lead / GameView.A_K
	if along > 0.0:
		ahead += along
	else:
		out += dir * along * maxf(0.0, 1.0 - age / E_HAND_TIME)
	var fade := clampf(2.0 * ahead / maxf(speed, 1.0), FAN_FADE, YOUNG - FAN_HOLD)
	var g := 1.0 if age <= FAN_HOLD else maxf(0.0, 1.0 - (age - FAN_HOLD) / fade)
	if ahead > 0.0:
		out += dir * ahead * g
	# (floor 7's gate round 2: a dealt fan's spread across its flight, `side`, layout units, held and
	# let go with the lead, so two neighbours stay apart as long as they are dealt; never along the
	# flight, so it changes nothing of when the picture lands on the true shot)
	out += side * g
	return out


## Phase 1d, round 2 (the stills check: "a fan thrown at a hero close by is still one stack"; before
## it the whole shift faded as the shot neared the hero): how much of what a shot is drawn ahead of
## itself (`ahead`, layout units: its lead and the part of the hand along its flight) it may keep,
## the hero `d` layout units from the thrower when it throws, the shot flying `speed` layout units a
## second. Drawn ahead, let go at half its speed after FAN_HOLD, the picture is furthest out
## FIRE_R + speed x (FAN_HOLD + its fade, 2 x ahead / speed and FAN_FADE at least) from the
## thrower when it lands on the true shot; that must
## stay HERO_CLEAR short of the hero, so its picture never reaches him before the shot does.
## Decided at the throw (main.gd caches it): nothing jumps or goes back later.
const FIRE_R := 9.0
const HERO_CLEAR := 12.0


static func ahead_fit(d: float, speed: float, ahead: float) -> float:
	if ahead <= 0.0:
		return 1.0
	var room := d - HERO_CLEAR - FIRE_R - speed * FAN_HOLD
	# (it is let go over FAN_FADE at least: in less room than that flight it keeps none)
	if room < speed * FAN_FADE:
		return 0.0
	return clampf(room / 2.0 / ahead, 0.0, 1.0)


## Buffer pixels across from a shot's line (a fan's band, deal_fan) within which the hero is in its
## way (his half width and the shot's, with air): only such a shot's lead is fitted short of him.
const HERO_SIDE := 22.0
## Floor 7's gate round 2: buffer pixels a fitted fan shot is spread across at most beyond the one
## inside it (code review f7-2 M5: by order from the anchor, not one cap for all).
const FAN_SPREAD_MAX := 16.0
## Buffer pixels two dealt pictures of a fitted fan keep apart across their flight, or along it (a
## coin shot is about 20 long and 7 wide).
const FAN_LAT := 11.0
const FAN_LONG := 22.0


## Floor 7's gate round 2: whether two dealt pictures `d` apart (buffer pixels), the shot flying
## along `dir`, lie clear of each other: FAN_LAT across its flight or FAN_LONG along it.
static func fan_clear(d: Vector2, dir: Vector2) -> bool:
	return absf(d.dot(Vector2(-dir.y, dir.x))) >= FAN_LAT or absf(d.dot(dir)) >= FAN_LONG


## How a fan is dealt from the hand (main.gd _a_release; floor 7's gate round 2 and code review
## f7-2), decided at the throw, pure: `at` and `vel` the shots' true places at the throw and their
## velocities (world units), in their order across the fan; `reach` each shot's hit reach (its
## radius and the hero's, world units); `hero` where the hero is and `hero_vel` how he walks (world
## units, a second); `hand` the way from the body's middle to the hand (layout units,
## release_shift); `gap` and `levels` as fan_levels. Returns [hand per shot (layout units,
## release_shift `hand`), lead (buffer pixels), side (layout units)].
## Only a shot that passes the hero is fitted short of him (ahead_fit), one cut for all of those:
## he is within HERO_SIDE across of the band its picture is drawn in while it is dealt (between its
## true line and the line through the hand), where he is or where he walks to before its lead has
## landed. Every other shot keeps its whole lead. Where a cut picture comes close to a neighbour,
## the shots are spread across, outwards from the fitted shot whose line passes closest to the hero
## and never towards him, until two neighbours lie clear (fan_clear), FAN_SPREAD_MAX beyond the one
## inside it at most; a shot whose line passes within its hit reach of the hero (2 px of air) is
## never spread.
static func deal_fan(at: PackedVector2Array, vel: PackedVector2Array, reach: PackedFloat32Array, hero: Vector2, hero_vel: Vector2, hand: Vector2, gap: float, levels: PackedInt32Array) -> Array:
	var n := at.size()
	var dirs := PackedVector2Array()
	var lead_full := PackedFloat32Array()
	var along_full := PackedFloat32Array()
	var in_way := PackedByteArray()
	var near := PackedByteArray()
	var cut := 0.0
	for j in n:
		var dj := vel[j].normalized()
		dirs.append(dj)
		var lj := fan_lead(n, gap, levels[j])
		var aj := maxf(hand.dot(dj), 0.0)
		lead_full.append(lj)
		along_full.append(aj)
		var sl := vel[j].length() * GameView.SCALE
		var ahead := lj / GameView.A_K + aj
		# (code review f7-2: where the hero is now and where he walks to before the shot's whole lead
		# has landed, release_shift's hold and fade; a hero walking into a fan's band is in its way)
		var t_land := FAN_HOLD + clampf(2.0 * ahead / maxf(sl, 1.0), FAN_FADE, YOUNG - FAN_HOLD)
		var to0 := hero - at[j]
		var to1 := hero + hero_vel * t_land - at[j]
		var perp_f := Vector2(-dj.y, dj.x)
		var a0 := to0.dot(perp_f) * GameView.SCALE
		var a1 := to1.dot(perp_f) * GameView.SCALE
		var lo_h := minf(a0, a1)
		var hi_h := maxf(a0, a1)
		# (code review f7-2 H1: the picture is dealt at the hand, not on the true line: while it is
		# dealt it lies across the flight between the true line and the line through the hand (the
		# hand's part across, release_shift), so the hero is in its way when he is within HERO_SIDE
		# of that band, not only of the true line; a shot whose band passes him further out keeps its
		# lead and is drawn at least that far from him)
		var ac := hand.dot(perp_f)
		var band := maxf(maxf(minf(0.0, ac) - hi_h, lo_h - maxf(0.0, ac)), 0.0) * GameView.A_K
		var way := band < HERO_SIDE
		in_way.append(1 if way else 0)
		# (code review f7-2 M1: its line within its hit reach, with 2 px of air, of the hero's way)
		var lat := 0.0 if lo_h <= 0.0 and hi_h >= 0.0 else minf(absf(lo_h), absf(hi_h))
		near.append(1 if lat * GameView.A_K < reach[j] * GameView.SCALE * GameView.A_K + 2.0 else 0)
		if way:
			var al_h := minf(to0.dot(dj), to1.dot(dj))
			var keep := ahead * ahead_fit(al_h * GameView.SCALE, sl, ahead)
			cut = maxf(cut, (ahead - keep) * GameView.A_K)
	var lead_of := PackedFloat32Array()
	var hands := PackedVector2Array()
	for j in n:
		lead_of.append(maxf(lead_full[j] - cut, 0.0) if in_way[j] != 0 else lead_full[j])
		var along := along_full[j]
		if in_way[j] != 0 and cut > 0.0:
			# (what the cut takes beyond the lead comes off the hand's part along the flight)
			along = maxf(along - maxf(cut - lead_full[j], 0.0) / GameView.A_K, 0.0)
		hands.append(hand - dirs[j] * (maxf(hand.dot(dirs[j]), 0.0) - along))
	# (the fitted shot whose line passes closest to the hero stays on its line; the others of the
	# fitted few are spread away from it, so away from the hero too)
	var anchor := -1
	var anchor_side := INF
	for j in n:
		if in_way[j] != 0:
			var sd := absf((hero - at[j]).dot(Vector2(-dirs[j].y, dirs[j].x)))
			if sd < anchor_side:
				anchor_side = sd
				anchor = j
	# (how far each shot is spread across, buffer pixels: from the anchor outwards each is moved away
	# from it, a pixel at a time, until its picture is clear (fan_clear) of every one placed before it,
	# where they are dealt at the throw and at the end of the hold (release_shift holds a spread whole
	# until then; code review f7-2 M5: the hand's part across the flight moves them in between, so
	# where they really are, not on a circle round the middle), FAN_SPREAD_MAX beyond the one inside it
	# at most and never less than that one once it must move)
	var side_px := PackedFloat32Array()
	side_px.resize(n)
	side_px.fill(0.0)
	if anchor >= 0 and cut > 0.0:
		var da := dirs[anchor]
		var snap0 := PackedVector2Array()
		var snap1 := PackedVector2Array()
		for j in n:
			var sl := vel[j].length() * GameView.SCALE
			snap0.append((at[j] * GameView.SCALE + release_shift(hands[j], dirs[j], lead_of[j], 0.0, sl)) * GameView.A_K)
			snap1.append((at[j] * GameView.SCALE + vel[j] * (FAN_HOLD * GameView.SCALE) + release_shift(hands[j], dirs[j], lead_of[j], FAN_HOLD, sl)) * GameView.A_K)
		var done := PackedInt32Array([anchor])
		for pass_s in [1, -1]:
			var j: int = anchor + pass_s
			while j >= 0 and j < n:
				var dir := dirs[j]
				var sgn := signf(da.cross(dir))
				var perp := Vector2(-dir.y, dir.x) * sgn
				if sgn != 0.0 and perp.dot(hero - at[j]) <= 0.0 and near[j] == 0:
					var inner := side_px[j - pass_s]
					# (code review f7-2 M5: with the hero close the whole fan is cut to the hand, and one
					# cap for all piled the outer three of a side at it; each shot may go FAN_SPREAD_MAX
					# further than the one inside it, so every neighbour can come clear)
					var cap := FAN_SPREAD_MAX + inner
					var sp := 0.0
					while true:
						var ok := true
						var q0 := snap0[j] + perp * sp
						var q1 := snap1[j] + perp * sp
						for k in done:
							if not fan_clear(q0 - snap0[k], dir) or not fan_clear(q1 - snap1[k], dir):
								ok = false
								break
						if ok or sp >= cap:
							break
						sp = maxf(sp + 1.0, inner) if sp == 0.0 else sp + 1.0
					# (code review f7-2: away from its true line is not always away from the hero: a
					# picture dealt at a hand beyond him was pushed onto him. Less, down to none, until
					# the pushed picture comes no nearer him than the unpushed one or stays HERO_CLEAR
					# from him, where he is and where he walks to, until its lead has landed)
					while sp > 0.0 and not _push_ok(at[j], vel[j], hands[j], lead_of[j], perp * (sp / GameView.A_K), hero, hero_vel):
						sp -= 1.0
					side_px[j] = sp
					snap0[j] = snap0[j] + perp * sp
					snap1[j] = snap1[j] + perp * sp
				done.append(j)
				j += pass_s
	var sides := PackedVector2Array()
	for j in n:
		var dir := dirs[j]
		var side := Vector2.ZERO
		if side_px[j] > 0.0:
			side = Vector2(-dir.y, dir.x) * signf(dirs[anchor].cross(dir)) * side_px[j] / GameView.A_K
		sides.append(side)
	return [hands, lead_of, sides]


## Seconds between the moments _push_ok looks at.
const PUSH_DT := 1.0 / 30.0


## Code review f7-2: whether a dealt picture spread `side` (layout units) across its flight comes no
## nearer the hero than unspread, or stays HERO_CLEAR from him (layout units), from the throw until its
## lead has landed (release_shift's hold and fade); the hero `hero` walking on at `hero_vel` (world).
static func _push_ok(at: Vector2, vel: Vector2, hand: Vector2, lead: float, side: Vector2, hero: Vector2, hero_vel: Vector2) -> bool:
	var d := vel.normalized()
	var sl := vel.length() * GameView.SCALE
	var ahead := lead / GameView.A_K + maxf(hand.dot(d), 0.0)
	var t_end := FAN_HOLD + clampf(2.0 * ahead / maxf(sl, 1.0), FAN_FADE, YOUNG - FAN_HOLD)
	var t := 0.0
	while t <= t_end + 0.000001:
		var base := (at + vel * t - hero - hero_vel * t) * GameView.SCALE
		var d0 := (base + release_shift(hand, d, lead, t, sl)).length()
		var d1 := (base + release_shift(hand, d, lead, t, sl, side)).length()
		if d1 < d0 and d1 < HERO_CLEAR:
			return false
		t += PUSH_DT
	return true


## Seconds an enemy's shot is drawn under the figures after it is fired.
const E_UNDER_TIME := 0.15
const E_UNDER_UP := 0.24
## Phase 2: buffer pixels a shot that leaves the body flies under the figures (at most E_UNDER_MAX s).
const E_UNDER_PX := 34.0
const E_UNDER_MAX := 0.6
## Ticks a trail's phase is held.
const PHASE_TICKS := 4

var pack: ThemePack
var table := {}
## The player's shots and their trails (under the figures), the enemy's (over them).
var player_root := Node2D.new()
var enemy_root := Node2D.new()
var _p_trails := Node2D.new()
var _p_faces := Node2D.new()
var _e_trails := Node2D.new()
var _e_faces := Node2D.new()
## The enemy's shots of the first moments: under the figures (in the player's root).
var _e_young := Node2D.new()
var _layers := {}
var _all: Array[Layer] = []
## The player's skin in use: its key (main.gd's), its sheet (null: the game draws it), its trail.
var _p_key := ""
var _p_face: Layer
var _p_trail: Layer
var _p_reach := 24.0
## Per enemy-shot drawing layer of the game (main.gd `_eshot_layers`): [face, trail, reach] or null.
var _e_looks: Array = []
var _palette := PackedColorArray()
## The player's skin never turns but looks where it flies (shots.json `face`: "mirror").
var _p_mirror := false
## Where the enemy's shots flew a frame ago, on a coarse grid (32 x 32 cells that wrap): one
## that has company in its cell shows the short streaks, so shots side by side do not hide a face.
const CROWD_CELL := 22.0
var _crowd := PackedInt32Array()
var _crowd_prev := PackedInt32Array()
## STYLEA_STATS=1 in the environment: prints what the shots and the effects cost, every two
## seconds (the measurement of phase 1c; `_old` is what the layout before it would have made).
var _stats := OS.get_environment("STYLEA_STATS") == "1"
var _old := {}
var _frames := 0


static func open(p: ThemePack) -> StyleShots:
	var doc := p.style_json("shots.json")
	if doc.get("shots", {}).is_empty():
		return null
	# Who throws what is data (art/stylea/things/fx.py SIDES): with "frame-a" the swapped set
	# replaces the game's (the player pink, the enemy amber); the code is the same.
	if str(doc.get("sides", "game")) == "frame-a":
		var shots: Dictionary = doc["shots"]
		for rel in doc.get("swap", {}):
			shots[rel] = doc["swap"][rel]
	var out := StyleShots.new()
	out.pack = p
	out.table = doc
	out.player_root.name = "StyleShotsPlayer"
	out.enemy_root.name = "StyleShotsEnemy"
	out.player_root.add_child(out._p_trails)
	out.player_root.add_child(out._p_faces)
	# (phase 3, f4 gate 2: "the pink spark trails paint over his face": an enemy shot's trail and its
	# sparks are under the figures, always; the shot itself is over them, rule 8)
	out.player_root.add_child(out._e_trails)
	out.player_root.add_child(out._e_young)
	out.enemy_root.add_child(out._e_faces)
	out._crowd.resize(1024)
	out._crowd_prev.resize(1024)
	return out


func has(rel: String) -> bool:
	return table["shots"].has(rel)


func _sheet(rel: String, frame: int, cols: int, rows: int, cap: int, under: Node2D, tint := Color.WHITE) -> Layer:
	var key := "%s|%s|%d" % [rel, tint.to_html(), under.get_instance_id()]
	if _layers.has(key):
		return _layers[key]
	var tex: Texture2D = pack.texture(rel)
	if tint != Color.WHITE and tex != null:
		tex = _tinted(tex, tint)
	var l := Layer.new()
	l.setup(tex, frame, cols, rows, cap)
	under.add_child(l)
	_layers[key] = l
	_all.append(l)
	return l


func _trail_of(entry: Dictionary, cap: int, under: Node2D) -> Layer:
	var rel := str(entry.get("trail", ""))
	var t: Dictionary = table.get("trails", {}).get(rel, {})
	if rel.is_empty() or t.is_empty():
		return null
	return _sheet(rel, int(t["frame"]), SpriteAtlas.FRAMES, int(t.get("rows", 4)), cap, under)


## A build's tint on the default skin (an item's `projectileTint`): every colour but the cyan of
## the rim and the glow is multiplied by it and sent back to the palette (no 97th colour, and no
## dither from the screen pass).
func _tinted(tex: Texture2D, tint: Color) -> Texture2D:
	if _palette.is_empty():
		var pt: Texture2D = pack.texture("palette.png")
		var pimg: Image = pt.get_image() if pt != null else null
		if pimg != null:
			# (code review f5, M2: the sprites' colours only; the two pink floor tones are the light's)
			for x in mini(pimg.get_width(), StyleFx.SPRITE_COLOURS):
				_palette.append(pimg.get_pixel(x, 0))
	var img := tex.get_image()
	img.convert(Image.FORMAT_RGBA8)
	var keep := [Color("#2DE2C4").to_rgba32(), Color("#12A5B0").to_rgba32(), Color("#0C5F6B").to_rgba32()]
	var map := {}
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			if c.a < 0.5:
				continue
			var k := c.to_rgba32()
			if not map.has(k):
				var want := c if keep.has(k) else Color(c.r * tint.r, c.g * tint.g, c.b * tint.b)
				var best := want
				var best_d := 1e9
				for p in _palette:
					var d := (p.r - want.r) * (p.r - want.r) + (p.g - want.g) * (p.g - want.g) + (p.b - want.b) * (p.b - want.b)
					if d < best_d:
						best_d = d
						best = p
				map[k] = best
			img.set_pixel(x, y, map[k])
	return ImageTexture.create_from_image(img)


## The enemy's looks: `rels[k]` is the shot picture of the game's drawing layer k ("" unknown).
func set_enemy_looks(rels: Array) -> void:
	_e_looks.clear()
	for rel in rels:
		var e: Dictionary = table["shots"].get(str(rel), {})
		if e.is_empty():
			_e_looks.append(null)
			continue
		var face := _sheet(str(e["atlas"]), int(e["frame"]), int(e["cols"]), 1, EnemyShotPool.MAX, _e_faces)
		# (the same sheet once more under the figures, for a shot that has only just been fired)
		var young := _sheet(str(e["atlas"]), int(e["frame"]), int(e["cols"]), 1, EnemyShotPool.MAX, _e_young)
		_e_looks.append([face, _trail_of(e, EnemyShotPool.MAX, _e_trails), float(e.get("reach", 24.0)), young])


## The player's skin: `rel` its picture, `tint` the build's. True when style A draws the shot
## itself (false: the game's own layer draws it, style A only its trail).
func player_skin(key: String, rel: String, tint: Color) -> bool:
	if key != _p_key:
		_p_key = key
		var e: Dictionary = table["shots"].get(rel, {})
		_p_face = null
		_p_mirror = str(e.get("face", "")) == "mirror"
		if not e.is_empty():
			_p_face = _sheet(str(e["atlas"]), int(e["frame"]), int(e["cols"]), 1, ProjectileManager.MAX_ACTIVE, _p_faces, tint)
		# (a skin the look does not have yet still gets the player's trail)
		var te: Dictionary = e if not e.is_empty() else table["shots"].get("projectiles/default.png", {})
		_p_trail = _trail_of(te, ProjectileManager.MAX_ACTIVE, _p_trails)
		_p_reach = float(te.get("reach", 24.0))
	return _p_face != null


func begin() -> void:
	for l in _all:
		l.begin()
	var t := _crowd_prev
	_crowd_prev = _crowd
	_crowd = t
	_crowd.fill(0)


func finish() -> void:
	for l in _all:
		l.finish()
	if _stats:
		_frames += 1
		if _frames % 120 == 0:
			var made := 0
			var room := 0
			var shown := 0
			for l in _all:
				made += l.made()
				room += l.room()
				shown += l._n
			print("STYLEA_STATS shots: sheets=%d multimeshes=%d instance_room=%d shown=%d | before: multimeshes=%d instance_room=%d | fx: baked=%d cached=%d quads_last_2s=%d" % [_all.size(), made, room, shown, _old.size(), _old_room(), StyleFx.bakes, StyleFx._baked.size(), StyleFx.quads])
			StyleFx.quads = 0


func _old_room() -> int:
	var n := 0
	for k in _old:
		n += int(_old[k])
	return n


func _note(l: Layer, col: int, row: int) -> void:
	if _stats:
		_old["%d|%d|%d" % [l.get_instance_id(), col, row]] = l.capacity


## Whether a shot at layout position `at` has company (counted a frame ago); it is counted for
## the next frame.
func _crowded(at: Vector2) -> bool:
	var k := (int(at.x / CROWD_CELL) & 31) + (int(at.y / CROWD_CELL) & 31) * 32
	_crowd[k] += 1
	return _crowd_prev[k] >= 2


## The trail's row for a shot `age` seconds old at `speed` world units a second, -1 for none.
## `reach`: buffer pixels the long trail reaches behind the shot. A trail is never longer than
## the way the shot has flown (it would run back through the one who threw it): none until the
## short one fits, the short one until the long one fits.
static func _row(age: float, speed: float, reach: float, i: int, tick: int, ahead := 0.0) -> int:
	if speed < TRAIL_MIN_SPEED or (age < TRAIL_FROM and ahead <= 0.0):
		return -1
	# (`ahead`, phase 3: buffer pixels the picture is dealt out ahead of the true shot, from the
	# hand; it has come that far from the hand, so its streak may show from the first frame,
	# pointing back at the thrower: floor 5's gate round 2 saw the budget cut's fan as a row of
	# cards loose under the CFO's feet)
	var flown := age * speed * GameView.SCALE * GameView.A_K + ahead
	if flown < reach * 0.6:
		return -1
	var phase := ((tick / PHASE_TICKS) + i) & 1
	return (2 if flown >= reach + 4.0 and speed >= TRAIL_LONG_SPEED else 0) + phase


## One of the player's shots at layout position `at`: its face (when style A has the skin) and,
## with `trail`, its streak along `dir`.
func player(at: Vector2, dir: Vector2, frame: int, scale_: int, age: float, speed: float, i: int, tick: int, trail: bool) -> void:
	# A shot leaves the hand, not the chest: the Core fires from the body's middle, the picture
	# starts HAND layout units lower and joins its true line within HAND_TIME (view only).
	if age < HAND_TIME:
		at.y += HAND * (1.0 - age / HAND_TIME)
	var p := GameView.snap(at)
	if _p_face != null:
		var col := (0 if dir.x >= 0.0 else 1) if _p_mirror else frame % _p_face.cols
		_p_face.put(p, col, 0, scale_)
		_note(_p_face, col, 0)
	if trail and _p_trail != null:
		var row := _row(age, speed, _p_reach, i, tick)
		if row >= 0:
			_p_trail.put(p, SpriteAtlas.frame_for(dir), row, scale_)
			_note(_p_trail, SpriteAtlas.frame_for(dir), row)


## One enemy shot of the game's drawing layer `look`. False when style A has no picture for it
## (the game draws it).
## `shift` (phase 1d, release_shift): where it is drawn relative to its true place while it
## leaves the hand; null: the old rule (a figure the look has no hand for).
## `under` (phase 3): a wall's shot still inside its thrower's drawing, under the figures whatever its age.
## `over` (code review 4): over the figures from its first frame (a wall's shot born near the hero).
## `parity` (code review f5-2 M2): 0 or 1, stable for the shot's life; which of crowded shots show a streak.
## `behind` (floor 5's gate round 2): drawn inside a boss's drawing and behind its body: under the
## figures for E_UNDER_MAX at most (code review f5-3 M2, rule 8), never near the hero.
func enemy(look: int, at: Vector2, vel: Vector2, age: float, i: int, tick: int, near_hero := false, shift = null, under := false, over := false, parity := -1, behind := false) -> bool:
	if look < 0 or look >= _e_looks.size() or _e_looks[look] == null:
		return false
	var e: Array = _e_looks[look]
	var ahead := 0.0
	if shift is Vector2:
		at += shift
		if vel.length_squared() > 1.0:
			ahead = maxf((shift as Vector2).dot(vel.normalized()), 0.0) * GameView.A_K
	# (an enemy's shot leaves its hands too, not its face: the Core fires from the body's middle,
	# which on a style A figure is the face; the picture starts E_HAND layout units lower and is
	# on its true line within E_HAND_TIME, long before it can reach anyone. View only.)
	elif age < E_HAND_TIME:
		at.y += E_HAND * (1.0 - age / E_HAND_TIME)
		# (and a little way out along its own flight, at the hand that threw it: the shots of a
		# fan start apart on a small circle, not as one slab on the thrower's chest)
		if vel.length_squared() > 1.0:
			at += vel.normalized() * E_OUT * (1.0 - age / E_HAND_TIME)
	var p := GameView.snap(at)
	var col := SpriteAtlas.frame_for(vel)
	# A shot that has only just been fired is drawn UNDER the figures (gate 1 of phase 1c, Q2: "new
	# enemy fans hide the boss's wind-up"): a fan comes out from behind the one who threw it, and
	# his pose stays readable; from E_UNDER_TIME on it is over everything, as danger must be.
	# (one that flies up the screen is behind its thrower's head a little longer: E_UNDER_UP)
	var up := vel.y < -0.5 * absf(vel.x)
	# (never under the hero: a shot fired at him from close by is over everything at once, rule 8)
	# (phase 1d: a shot that leaves the hand is over the figures from the start: the hand is the
	# front of the drawing, and under it the body hid half a fan)
	# (phase 2: a ring leaves the body, so it stays under the figures until it has flown clear of a
	# boss, E_UNDER_PX, not only E_UNDER_TIME: a ring of a slow boss lay over her for a moment)
	var under_t := E_UNDER_UP if up else E_UNDER_TIME
	var px_speed := vel.length() * GameView.SCALE * GameView.A_K
	if px_speed > 1.0:
		under_t = clampf(E_UNDER_PX / px_speed, under_t, E_UNDER_MAX)
	# (a slam's ring, drawn where it is (a shift of zero), leaves the body too: under the figures as well)
	var from_body: bool = shift == null or (shift is Vector2 and (shift as Vector2).is_zero_approx() and age < E_UNDER_TIME)
	# (code review 2 M3: a wall's shot inside its thrower stays under for E_UNDER_MAX at most, rule 8)
	var young: bool = ((from_body and age < under_t) or (under and age < E_UNDER_MAX) or (behind and age < E_UNDER_MAX)) and not near_hero and not over
	var face: Layer = e[3] if young else e[0]
	var crowd := _crowded(at)
	face.put(p, col % face.cols)
	_note(face, col % face.cols, 0)
	# (its streak is over the figures: while the shot itself is under them it has none, or the
	# sparks lay over the one who threw it)
	if e[1] != null and not young:
		var row := _row(age, vel.length(), e[2], i, tick, ahead)
		# (floor 5 gate 1: "side-by-side trails dissolve into pixel dust": shots side by side show the
		# short streak, one phase, and only every other one of them: the streaks stay lines)
		# (code review f5-2 M2: every other by the shot's own `parity`, stable for its life; the pool
		# index shifts each time a shot before it dies, and the streaks blinked between neighbours)
		if crowd and (parity if parity >= 0 else i & 1) == 1:
			row = -1
		if row >= 0:
			# (enemy shots side by side: the short streaks)
			if crowd:
				row = 0
			(e[1] as Layer).put(p, col, row)
			_note(e[1], col, row)
	return true


# ---------------------------------------------------------------------------- the beam
## A beam (the laser shapes: the game stretches a picture along the beam's length and turns it
## to sixteen directions; turned like that a style A beam lost its rim and its tail). Style A
## draws the sixteen itself, once per (picture, length, tint), from the bands in shots.json
## `beams`: a pale core, the light cyan, the cyan rim and a row of glow, a rounded head, and a
## tail that narrows, darkens and breaks into dashes like the other shots' streaks. A slanted
## direction is drawn on the slope of one in two, as the shots are. null when the look has no
## bands for `rel`. `tint` (an item's) colours the core only, on the palette.
static func beam_atlas(p: ThemePack, rel: String, length: int, tint: Color) -> SpriteAtlas:
	var spec: Dictionary = p.style_json("shots.json").get("beams", {}).get(rel, {})
	if spec.is_empty() or length < 8:
		return null
	var bands: Array[Color] = []
	for h in spec["bands"]:
		bands.append(Color(str(h)))
	if tint != Color.WHITE:
		bands[0] = StyleFx.nearest(Color(bands[0].r * tint.r, bands[0].g * tint.g, bands[0].b * tint.b))
	var mark := Color(str(spec["mark"])) if spec.has("mark") else Color(0, 0, 0, 0)
	var every := int(spec.get("every", 7))
	var head := float(spec.get("head", 5))
	var tail := minf(float(spec.get("tail", 30)), length * 0.45)
	var s := length + 12
	s += s % 2
	var img := Image.create_empty(s * SpriteAtlas.FRAMES, s, false, Image.FORMAT_RGBA8)
	var c := s / 2.0
	for k in SpriteAtlas.FRAMES:
		var ang := TAU * k / SpriteAtlas.FRAMES
		if k % 2 == 1:
			ang = (k / 4) * PI / 2.0 + (atan(0.5) if k % 4 == 1 else atan(2.0))
		var dir := Vector2.from_angle(ang)
		var flat := absf(dir.x) >= absf(dir.y)
		var span := int(ceil(5.0 / maxf(absf(dir.x), absf(dir.y)))) + 1
		for u in s:
			# (the pixels of this column, or row, that the beam can touch)
			var mid := c + (u + 0.5 - c) * (dir.y / dir.x if flat else dir.x / dir.y)
			for v in range(maxi(0, int(mid) - span), mini(s, int(mid) + span + 1)):
				var q := Vector2(u + 0.5 - c, v + 0.5 - c) if flat else Vector2(v + 0.5 - c, u + 0.5 - c)
				var t := length / 2.0 - q.dot(dir)
				if t < 0.0 or t > length:
					continue
				var off := q.dot(dir.orthogonal())
				var col := _beam_colour(t, absf(off), float(length), bands, tail, head, mark, every, off > 0.0)
				if col.a > 0.0:
					img.set_pixel(k * s + (u if flat else v), v if flat else u, col)
	var out := SpriteAtlas.new()
	out.texture = ImageTexture.create_from_image(img)
	out.frame_size = s
	out.unit = 1.0 / GameView.A_K
	return out


## The colour of a beam `t` pixels behind its head and `d` off its middle line (alpha 0: none).
## The same rule as art/stylea/things/fx.py `beam_colour`.
## `low`: on the lower (or right) side of the middle line. A SHORT beam (a bolt, under BOLT
## pixels) has no room for the marks along it: it gets a one-pixel line of the mark's colour
## down one side of its core instead, from behind its head into its tail (gate 1 of phase 1c:
## "the beam item's bolts are plain capsules with no motif").
const BOLT := 48.0
static func _beam_colour(t: float, d: float, length: float, bands: Array[Color], tail: float, head: float, mark: Color, every: int, low: bool = false) -> Color:
	var none := Color(0, 0, 0, 0)
	var half := 4.0
	var back := length - t
	if t < head:
		half = 4.0 * sqrt(maxf(0.0, 1.0 - pow((head - t) / head, 2.0))) + 0.4
		if d >= half:
			return none
		var hb := mini(3, int(d / half * 4.0))
		return Color.WHITE if hb == 0 else bands[hb]
	if back < tail:
		var f := back / tail
		half = 1.0 + 3.0 * f
		if f < 0.6 and (int(back) % 7) >= (2 + int(f * 7.0)):
			return none
		if d >= half:
			return none
		if length < BOLT and low and d < 1.0 and f >= 0.3 and mark.a > 0.0:
			return mark
		return bands[mini(3, int(d / half * 4.0) + (2 if f < 0.3 else (1 if f < 0.65 else 0)))]
	if d >= half:
		return none
	var band := mini(3, int(d))
	if length < BOLT:
		if band == 0 and low and mark.a > 0.0 and t >= head + 1.0:
			return mark
	elif band == 0 and mark.a > 0.0 and every > 0 and t >= head + 4.0 and back >= tail + 3.0 and int(t) % every == 0:
		return mark
	if band == 0 and t < head + 3.0:
		return Color.WHITE
	return bands[band]
