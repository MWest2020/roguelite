extends ProjModule
## onFire (v0.16, the Print Queue): every `every`-th volley also fires `count` extra shots in a fan
## of `angle` degrees round the aim, each for `damageMult` x a shot's damage. Several copies fold
## into one burst (`countPerStack` more shots per copy, the most often `every`).

var _n := 0
var _count := 0
var _every := 5
var _angle := 0.0
var _dmg := 0.6


func setup() -> void:
	mergeable = true
	_count = pi("count")
	_every = maxi(pi("every"), 1)
	_angle = deg_to_rad(p("angle"))
	_dmg = p("damageMult")


func absorb(other: ProjModule) -> void:
	_count += other.pi("countPerStack")
	_every = mini(_every, other._every)
	_angle = maxf(_angle, other._angle)
	_dmg = maxf(_dmg, other._dmg)


func on_fire(_sim, volley: Array) -> void:
	if volley.is_empty():
		return
	_n += 1
	if _n % _every != 0:
		return
	var base: Vector2 = volley[0].dir
	for k in _count:
		if volley.size() >= CoreSim.VOLLEY_CAP:
			volley[k % CoreSim.VOLLEY_CAP].dmg = minf(volley[k % CoreSim.VOLLEY_CAP].dmg + _dmg, ProjectileManager.MAX_DAMAGE)
			continue
		var off := 0.0 if _count == 1 else (k / float(_count - 1) - 0.5) * _angle
		volley.append(CoreSim.Shot.new(base.rotated(off), _dmg))
