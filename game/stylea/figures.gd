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


## Puts a pooled sprite back for the game's own strips.
static func release(s: Sprite2D) -> void:
	if s.region_enabled:
		s.region_enabled = false
		s.texture = null
