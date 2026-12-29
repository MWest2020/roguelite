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
var _tex := {}
var _glow := {}
var _moves := {}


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
				f._moves["%s|%s" % [id, attack]] = e
	return f if not f._meta.is_empty() else null


## The figure id of an enemy or character id ("de_klant" -> "de-klant").
static func id_of(game_id: String) -> String:
	return game_id.replace("_", "-")


func has(id: String) -> bool:
	return _meta.has(id)


func ids() -> Array:
	return _meta.keys()


func texture(id: String) -> Texture2D:
	return _tex[id]


func glow(id: String) -> Texture2D:
	return _glow.get(id)


func meta(id: String) -> Dictionary:
	return _meta[id]


## Layout pixels the body travels per walk frame.
func stride(id: String) -> float:
	return maxf(float(_meta[id].get("stride", 3.0)) / GameView.A_K, 0.5)


## The figure's standing height in layout pixels.
func height(id: String) -> float:
	return float(_meta[id].get("height", 50)) / GameView.A_K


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
static func strike_frame(n: int, recovering: bool, ticks: int) -> int:
	if n <= 1:
		return 0
	if n == 2:
		return 1 if recovering else 0
	if n == 3:
		return (1 if ticks < 3 else 2) if recovering else 0
	if not recovering:
		return (ticks / 4) % 2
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
func show(s: Sprite2D, id: String, row: String, clip: String, k: int, left: bool) -> void:
	var t: Texture2D = _tex[id]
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


## The glow sheet of a move (may be null).
func move_glow(id: String, attack: String) -> Texture2D:
	return _moves["%s|%s" % [id, attack]]["glow_tex"]


## Sets `s` to a frame of one of a boss's extra moves: `clip` "wind" or "strike", frame `k`.
func show_move(s: Sprite2D, id: String, attack: String, row: String, clip: String, k: int, left: bool) -> void:
	var d: Dictionary = _moves["%s|%s" % [id, attack]]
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
