class_name StyleFigures
extends RefCounted
## Style A's figures (docs/reference/style-a.md §6, §7): one sheet per hero, colleague or boss
## (themes/<theme>/stylea/figures/<id>.png, listed in stylea/figures.json), three rows (side,
## front, back) of sixteen frames. This class knows the sheets and which frame a clip shows; the
## game (main.gd) says what a figure is doing, from the Core's own state.
## A sheet is a style A picture: its layout size is 3/4 of its pixels (ThemePack.texture), so the
## regions and offsets here are in layout units (GameView).

## Seconds a clip takes at rate 1 (a walk runs on the ground covered, a windup is held).
const LEN := {"idle": 1.2, "strike": 0.24, "hit": 0.2, "freed": 0.9, "down": 0.7}
## Ticks the white frame of a hit shows, and ticks the flinch frame shows.
const FLASH_TICKS := 2
const HIT_TICKS := 8

var pack: ThemePack
var _meta := {}
## Phase 3: per figure id whether it is big (worked out when the figures open, `big`).
var _big := {}
## Phase 3: per figure id whether it is a small thing (class "small" or 44 pixels and under).
var _small := {}
var _tex := {}
var _glow := {}
var _moves := {}
## Phase 2: other drawings of a figure (figures.json `skins`: name -> {sheet, glow, moves: {attack:
## {sheet, glow}}}), keyed "id|skin"; the same layout as the figure's own sheet. `variants` (corruption
## stage -> skin, the highest at or below the floor's stage) and `phase` ({below, skin}: under that
## share of its hit points) say which one an enemy wears.
var _skin_tex := {}
var _skin_glow := {}
## (worked out when the figures open, so the frame's lookup builds no strings: per id the skin of
## corruption stages 0..3, and a boss's [below, skin])
var _stage_skin := {}
var _phase := {}


## The look's figures, or null when the look has none.
static func open(theme: ThemePack) -> StyleFigures:
	var d: Dictionary = theme.style_json("figures.json").get("figures", {})
	if d.is_empty():
		return null
	var f := StyleFigures.new()
	f.pack = theme
	for id in d:
		var m: Dictionary = d[id]
		var rel := str(m.get("sheet", "figures/%s.png" % id))
		if not theme.has_style(rel):
			continue
		f._meta[id] = m
		f._big[id] = str(m.get("class", "")) in ["boss", "group", "great"] or float(m.get("shadow", 1.0)) > 1.0 or int(m.get("height", 0)) >= 60
		f._small[id] = str(m.get("class", "")) == "small" or int(m.get("height", 50)) <= 44
		f._tex[id] = theme.texture(rel)
		var g := str(m.get("glow", ""))
		if not g.is_empty() and theme.has_style(g):
			f._glow[id] = theme.texture(g)
		# A boss's extra moves: per attack id its own sheet, cell and foot (figures.json `moves`).
		var mv: Dictionary = m.get("moves", {})
		for attack in mv:
			var md: Dictionary = mv[attack]
			if theme.has_style(str(md.get("sheet", ""))):
				var e := md.duplicate()
				e["tex"] = theme.texture(str(md["sheet"]))
				e["glow_tex"] = theme.texture(str(md["glow"])) if theme.has_style(str(md.get("glow", ""))) else null
				# (code review f7-2 M3: build.py's measured tops, per row by the sheet's column)
				if md.get("top") is Array:
					var fac: Array = m.get("facings", ["s", "d", "u"])
					var from := int(md.get("top_from", 0))
					var by := {}
					for r in mini(fac.size(), (md["top"] as Array).size()):
						var row_t: Array = md["top"][r]
						var pa := PackedInt32Array()
						pa.resize(from + row_t.size())
						pa.fill(0)
						for c in row_t.size():
							pa[from + c] = int(row_t[c])
						by[str(fac[r])] = pa
					e["top_by"] = by
				f._moves["%s|%s" % [id, attack]] = e
		var skins: Dictionary = m.get("skins", {})
		for sk in skins:
			var sd: Dictionary = skins[sk]
			if not theme.has_style(str(sd.get("sheet", ""))):
				continue
			var key := "%s|%s" % [id, sk]
			f._skin_tex[key] = theme.texture(str(sd["sheet"]))
			if theme.has_style(str(sd.get("glow", ""))):
				f._skin_glow[key] = theme.texture(str(sd["glow"]))
			var smv: Dictionary = sd.get("moves", {})
			for attack in smv:
				var base_key := "%s|%s" % [id, attack]
				if not f._moves.has(base_key) or not theme.has_style(str(smv[attack].get("sheet", ""))):
					continue
				var e2: Dictionary = f._moves[base_key].duplicate()
				e2["tex"] = theme.texture(str(smv[attack]["sheet"]))
				var g2 := str(smv[attack].get("glow", ""))
				e2["glow_tex"] = theme.texture(g2) if theme.has_style(g2) else null
				f._moves["%s|%s" % [base_key, sk]] = e2
		var v: Dictionary = m.get("variants", {})
		if not v.is_empty():
			var by := ["", "", "", ""]
			for st in 4:
				var best := -1
				for k in v:
					if int(k) <= st and int(k) > best and f._skin_tex.has("%s|%s" % [id, str(v[k])]):
						best = int(k)
						by[st] = str(v[k])
			f._stage_skin[id] = by
		var ph: Dictionary = m.get("phase", {})
		if not ph.is_empty() and f._skin_tex.has("%s|%s" % [id, str(ph.get("skin", ""))]):
			f._phase[id] = [float(ph.get("below", 0.5)), str(ph["skin"])]
		# (phase 4: a boss of three phases, figures.json `phases` [{below, skin}, ...], C.T.H.U.L.H.U.'s tide and stars:
		# [below, skin] pairs from the lowest share up, the first at or over the hit points wins)
		var phs: Array = m.get("phases", [])
		if not phs.is_empty():
			var pairs := []
			for p in phs:
				if p is Dictionary and f._skin_tex.has("%s|%s" % [id, str(p.get("skin", ""))]):
					pairs.append([float(p.get("below", 0.5)), str(p["skin"])])
			pairs.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
			var flat := []
			for p in pairs:
				flat.append_array(p)
			if not flat.is_empty():
				f._phase[id] = flat
	return f if not f._meta.is_empty() else null


## The figure id of an enemy or character id ("de_klant" -> "de-klant").
static func id_of(game_id: String) -> String:
	return game_id.replace("_", "-")


func has(id: String) -> bool:
	return _meta.has(id)


func ids() -> Array:
	return _meta.keys()


func texture(id: String, skin := "") -> Texture2D:
	return _skin_tex.get("%s|%s" % [id, skin], _tex[id]) if not skin.is_empty() else _tex[id]


func glow(id: String, skin := "") -> Texture2D:
	if not skin.is_empty() and _skin_tex.has("%s|%s" % [id, skin]):
		return _skin_glow.get("%s|%s" % [id, skin])
	return _glow.get(id)


## Phase 2: which of its skins a figure wears ("" its own sheet) on a floor of corruption `stage`
## (figures.json `variants`: the highest stage at or below it) and at `hp_share` of its hit points
## (`phase`: {below, skin}, which wins under its share).
func skin_for(id: String, stage: int, hp_share: float) -> String:
	var ph: Array = _phase.get(id, [])
	# (the game's own rule for a phase sprite: at or under its share, main.gd; phase 4: pairs from the
	# lowest share up, `phases`)
	for i in range(0, ph.size() - 1, 2):
		if hp_share <= float(ph[i]):
			return str(ph[i + 1])
	var by: Array = _stage_skin.get(id, [])
	return "" if by.is_empty() else str(by[clampi(stage, 0, by.size() - 1)])


func meta(id: String) -> Dictionary:
	return _meta[id]


## Whether the front and back drawings may be mirrored (figures.json `mirror_du`, default true;
## false for a figure that carries something in one hand: mirrored, it would change hands).
func mirrors_du(id: String) -> bool:
	return bool(_meta[id].get("mirror_du", true))


## Phase 3: a figure that is big on the screen (a boss's class, a group, or 60 pixels and taller):
## its hit shows as a white outline, not a white figure (main.gd `_a_rim`).
func big(id: String) -> bool:
	return bool(_big.get(id, false))


## Phase 3: a small thing (the Fungus, the Notification, the Printer): its hit shows as a white
## outline too, a white figure that size was gone for the frame (f4 gate 2).
func small(id: String) -> bool:
	return bool(_small.get(id, false))


## Layout pixels the body travels per walk frame.
func stride(id: String) -> float:
	return maxf(float(_meta[id].get("stride", 3.0)) / GameView.A_K, 0.5)


## The figure's standing height in layout pixels.
func height(id: String) -> float:
	return float(_meta[id].get("height", 50)) / GameView.A_K


## Phase 1d: where a shot leaves the figure in its strike (figures.json `hand`, per row, and a
## boss's move's own under `moves`), in buffer pixels from the foot point, the side row facing
## right; mirrored (`left`) it is turned about the foot point. Without one: the middle of the
## chest.
func hand(id: String, attack: String, row: String, left: bool) -> Vector2:
	var m: Dictionary = _meta[id]
	var h: Dictionary = {}
	if not attack.is_empty() and m.get("moves", {}).has(attack):
		h = m["moves"][attack].get("hand", {})
	if h.is_empty() and (attack.is_empty() or not m.get("moves", {}).has(attack)):
		h = m.get("hand", {})
	var p := Vector2(0, -0.55 * float(m.get("height", 50)))
	if h.has(row):
		p = Vector2(float(h[row][0]), float(h[row][1]))
	if left:
		p.x = -p.x
	return p


## The sprite offset that puts the figure's foot point on the sprite's position.
func offset(id: String) -> Vector2:
	var foot: Array = _meta[id]["foot"]
	return -Vector2(float(foot[0]), float(foot[1])) / GameView.A_K


## Which row shows a figure that looks along `dir` on the screen ("s", "d" or "u"); `was` is the
## row it shows now: a direction nearly between two rows keeps it.
static func view(dir: Vector2, was := "") -> String:
	if dir.length_squared() < 0.0001:
		return was if not was.is_empty() else "d"
	dir = dir.normalized()
	if absf(dir.x) >= absf(dir.y) * (0.75 if was == "s" else 1.35):
		return "s"
	return "d" if dir.y > 0.0 else "u"


## Turning (phase 1c round 2: the Manager mirrored on every frame with the hero on top of him).
## A figure's facing is a small state of its own, `[row, mirrored, tick of its last turn, row it
## is turning to ("" when none), tick that turn began]`, moved only by `face`.
## TURN_DEAD: buffer pixels round the figure's axis in which the hero does not turn it.
## TURN_TICKS: the least ticks between two turns (0.3 s). TURN_VIA: ticks a figure shows its
## side on the way from its back to its front (a half turn is never one frame).
const TURN_DEAD := 12.0
const TURN_TICKS := 18
const TURN_VIA := 4


static func facing(row := "d", left := false) -> Array:
	return [row, left, -100000, "", 0]


## Turns the facing `f` towards `dir`. `dead`: how far `dir` must reach along an axis before
## that axis counts (buffer pixels when `dir` is the way to the hero; 0 for a direction of
## travel, which only has its angle). `gap`: the least ticks since the last turn. Between the
## side and the front/back rows the angle has its hysteresis (`view`); a turn from the back to
## the front goes through the side row for TURN_VIA ticks. True when the facing changed.
static func face(f: Array, dir: Vector2, tick: int, dead := 0.0, gap := 0) -> bool:
	if not str(f[3]).is_empty():
		if tick - int(f[4]) < TURN_VIA and tick >= int(f[4]):
			return false
		f[0] = f[3]
		f[3] = ""
		f[2] = tick
		return true
	if tick < int(f[2]):
		f[2] = -100000
	if tick - int(f[2]) < gap:
		return false
	var ax := absf(dir.x)
	var ay := absf(dir.y)
	if maxf(ax, ay) < maxf(dead, 0.01):
		return false
	var row := str(f[0])
	var left := bool(f[1])
	var want := view(dir, row)
	if want != row and (ax if want == "s" else ay) < dead:
		want = row
	if ax >= maxf(dead, 0.01) and ax > ay * 0.3:
		left = dir.x < 0.0
	if want == row and left == bool(f[1]):
		return false
	f[1] = left
	f[2] = tick
	if want != "s" and row != "s" and want != row:
		f[0] = "s"
		f[3] = want
		f[4] = tick
	else:
		f[0] = want
	return true


## Ends a turn that is under way at once (a windup begins: the figure faces where it was going).
static func settle(f: Array) -> void:
	if not str(f[3]).is_empty():
		f[0] = f[3]
		f[3] = ""


## The 4 x 4 ordered dither a freed colleague leaves through (`level` 0: whole, 16: gone), in
## the sheet's own pixels: a pixel is there or it is not, nothing is see-through.
const DISSOLVE := "shader_type canvas_item;
uniform int level = 0;
const int BAYER[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
void fragment() {
	ivec2 p = ivec2(floor(UV * vec2(textureSize(TEXTURE, 0))));
	if (BAYER[(p.y % 4) * 4 + (p.x % 4)] < level) {
		COLOR.a = 0.0;
	}
}"
## The hero's blink while nothing can hit it: the same drawing with a pale outline in place of
## its ink, never see-through.
const LIT := "shader_type canvas_item;
void fragment() {
	// (round 3: every colour stays as it is, only the dark outline turns pale: a lit colour went to
	// the palette's skin tones and the hero read as a bare figure; the outline alone is a clear blink)
	float lum = dot(COLOR.rgb, vec3(0.3, 0.59, 0.11));
	vec2 px = 1.0 / vec2(textureSize(TEXTURE, 0));
	float open = min(min(texture(TEXTURE, UV + vec2(px.x, 0.0)).a, texture(TEXTURE, UV - vec2(px.x, 0.0)).a),
		min(texture(TEXTURE, UV + vec2(0.0, px.y)).a, texture(TEXTURE, UV - vec2(0.0, px.y)).a));
	if (lum < 0.16 && open < 0.5) {
		COLOR.rgb = vec3(1.0, 0.97, 0.9);
	}
}"
## Seconds a freed colleague takes to dissolve after its `freed` clip.
const DISSOLVE_SECS := 0.4


## The columns a clip plays in a row.
func frames(id: String, row: String, clip: String) -> Array:
	var m: Dictionary = _meta[id]
	var clips: Dictionary = m.get("clips_" + row, m["clips"])
	if not clips.has(clip):
		clips = m["clips"]
	return clips.get(clip, clips.get("idle", [0]))


## The region (layout units) of a clip's frame number `k` in a row; `k` wraps.
func region(id: String, row: String, clip: String, k: int) -> Rect2:
	var m: Dictionary = _meta[id]
	var fr := frames(id, row, clip)
	var col := int(fr[posmod(k, fr.size())])
	var r := maxi((m.get("facings", ["s", "d", "u"]) as Array).find(row), 0)
	var cell := Vector2(float(m["cell"][0]), float(m["cell"][1])) / GameView.A_K
	return Rect2(col * cell.x, r * cell.y, cell.x, cell.y)


## The frame of a timed clip after `t` seconds (the last frame once it is over).
func frame_at(id: String, row: String, clip: String, t: float) -> int:
	var n := frames(id, row, clip).size()
	return clampi(int(t / float(LEN.get(clip, 1.0)) * n), 0, n - 1)


## Which of a windup's `n` drawings shows `ticks` after it began: one drawing is held; two
## alternate; with three or more the first is the way in (three ticks) and the rest alternate.
static func wind_frame(n: int, ticks: int) -> int:
	if n <= 1:
		return 0
	if n == 2:
		return (ticks / 6) % 2
	if ticks < 3:
		return 0
	return 1 + ((ticks - 3) / 6) % (n - 1)


## Which of a strike's `n` drawings shows. `ticks`: since the blow began, or, once the Core's
## recovery began (`recovering`), since that. Two drawings: the contact, then the follow-through.
## Three: the contact, the way out (the recovery's first three ticks), the recovery. Four: the
## contact and a second contact that alternate every four ticks while the blow lasts, the way
## out, the recovery.
## `loops` false (figures.json `strike_loop`): the contact shows for four ticks, then the second
## drawing holds until the recovery (a throw that is over does not keep coming back).
static func strike_frame(n: int, recovering: bool, ticks: int, loops := true) -> int:
	if n <= 1:
		return 0
	if n == 2:
		return 1 if recovering else 0
	if n == 3:
		return (1 if ticks < 3 else 2) if recovering else 0
	if not recovering:
		return (ticks / 4) % 2 if loops else (0 if ticks < 4 else 1)
	return 2 if ticks < 3 else 3


## The hero's swing of `total` ticks over `n` drawings: contact, (second contact,) way out, recovery.
static func swing_frame(n: int, t: int, total: int) -> int:
	if n <= 1:
		return 0
	if n == 2:
		return 0 if t * 2 < total else 1
	if n == 3:
		return 0 if t < 4 else (1 if t < 6 else 2)
	return 0 if t < 3 else (1 if t < 5 else (2 if t < 7 else 3))


## Which of a hit's `n` drawings shows `since` ticks into a hit that lasts `total`.
static func hit_frame(n: int, since: int, total: int) -> int:
	if n <= 1:
		return 0
	if n == 2:
		return 0 if since * 5 < total * 3 else 1
	return clampi(since * n / maxi(total, 1), 0, n - 1)


## Sets `s` (a pooled sprite of the game) to show a figure's frame; `left`: mirrored.
func show(s: Sprite2D, id: String, row: String, clip: String, k: int, left: bool, skin := "") -> void:
	var t: Texture2D = texture(id, skin)
	if s.texture != t or not s.region_enabled:
		s.texture = t
		s.hframes = 1
		s.vframes = 1
		s.frame = 0
		s.region_enabled = true
		s.offset = offset(id)
	s.region_rect = region(id, row, clip, k)
	s.flip_h = left
	# (a mirrored sprite turns about its position: the cell's other half hangs left of the foot)
	if left:
		s.offset = Vector2(-(s.region_rect.size.x + offset(id).x), offset(id).y)
	else:
		s.offset = offset(id)
	s.scale = Vector2.ONE
	s.rotation = 0.0


func has_move(id: String, attack: String) -> bool:
	return _moves.has("%s|%s" % [id, attack])


## Whether a move has drawings for `clip` ("wind", "strike", "recover").
func move_has(id: String, attack: String, clip: String) -> bool:
	return (_moves.get("%s|%s" % [id, attack], {}) as Dictionary).has(clip)


## Phase 3: a move's entry in figures.json (`moves.<attack>`), {} when it has none.
func move_meta(id: String, attack: String) -> Dictionary:
	return _moves.get("%s|%s" % [id, attack], {})


## Code review f7-2 M3/L2: buffer pixels from the foot point up to the top of the drawing a move
## shows for `clip` frame `k` in `row` (figures.json moves.<attack>.`top`, measured by build.py:
## the CTO's ride on his drone's deck), 0 when the move has no measured tops.
func move_top(id: String, attack: String, row: String, clip: String, k: int) -> int:
	var d: Dictionary = _moves.get("%s|%s" % [id, attack], _NONE)
	if not d.has("top_by") or not (d["top_by"] as Dictionary).has(row):
		return 0
	var pa: PackedInt32Array = d["top_by"][row]
	var cols: Array = d[clip] if d.has(clip) else d["wind"]
	var col := int(cols[clampi(k, 0, cols.size() - 1)])
	return pa[col] if col >= 0 and col < pa.size() else 0


## Code review f7-2 M4: whether a move's windup drawings go by how far the windup has gone
## (figures.json moves.<attack>.`wind_fill`), not by ticks: a feint's or a tell's shorter or
## longer windup still runs through all of them.
func move_fill(id: String, attack: String) -> bool:
	return bool((_moves.get("%s|%s" % [id, attack], _NONE) as Dictionary).get("wind_fill", false))


const _NONE := {}


## Phase 3: how many drawings a move's clip has (its columns in figures.json).
func move_count(id: String, attack: String, clip: String) -> int:
	var d: Dictionary = _moves.get("%s|%s" % [id, attack], {})
	return maxi((d.get(clip, d.get("wind", [0])) as Array).size(), 1)


## Phase 3: buffer pixels a bouncing figure is lifted `ticks` into its bounce: one parabola per leg of
## `leg` ticks, `height` at its top, whole pixels, on the floor at each leg's start and end.
static func bounce_lift(ticks: int, leg: int, height: int) -> int:
	if leg <= 0 or height <= 0 or ticks < 0:
		return 0
	var u := float(ticks % leg) / float(leg)
	return int(round(4.0 * float(height) * u * (1.0 - u)))


## Phase 3: `strike_cycle` in figures.json as ticks a drawing (true: 4, a number: that, else 0: off).
static func cycle_ticks(v) -> int:
	if v is bool:
		return 4 if v else 0
	if v is float or v is int:
		return maxi(int(v), 0)
	return 0


## The glow sheet of a move (may be null).
func move_glow(id: String, attack: String, skin := "") -> Texture2D:
	return _move(id, attack, skin)["glow_tex"]


## A move's entry in the skin, else the figure's own.
func _move(id: String, attack: String, skin: String) -> Dictionary:
	if not skin.is_empty() and _moves.has("%s|%s|%s" % [id, attack, skin]):
		return _moves["%s|%s|%s" % [id, attack, skin]]
	return _moves["%s|%s" % [id, attack]]


## Sets `s` to a frame of one of a boss's extra moves: `clip` "wind" or "strike", frame `k`.
func show_move(s: Sprite2D, id: String, attack: String, row: String, clip: String, k: int, left: bool, skin := "") -> void:
	var d: Dictionary = _move(id, attack, skin)
	var cols: Array = d.get(clip, d.get("wind", [0]))
	var col := int(cols[clampi(k, 0, cols.size() - 1)])
	var r := maxi((_meta[id].get("facings", ["s", "d", "u"]) as Array).find(row), 0)
	var cell := Vector2(float(d["cell"][0]), float(d["cell"][1])) / GameView.A_K
	var foot := Vector2(float(d["foot"][0]), float(d["foot"][1])) / GameView.A_K
	s.texture = d["tex"]
	s.hframes = 1
	s.vframes = 1
	s.frame = 0
	s.region_enabled = true
	s.region_rect = Rect2(col * cell.x, r * cell.y, cell.x, cell.y)
	s.flip_h = left
	s.offset = Vector2(-(cell.x - foot.x), -foot.y) if left else -foot
	s.scale = Vector2.ONE
	s.rotation = 0.0


## Puts a pooled sprite back for the game's own strips.
static func release(s: Sprite2D) -> void:
	if s.region_enabled:
		s.region_enabled = false
		s.texture = null
