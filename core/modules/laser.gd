extends ProjModule
## shape `laser`: the shot is a fast beam segment (a capsule of `length` px) that pierces
## `pierce` enemies. Splinters of a laser are mini-lasers: shape modules act on every projectile.
## Several lasers fold: the fastest speed and longest beam count, pierce adds up.

var _speed := 1.0
var _length := 0.0
var _pierce := 0


func _init() -> void:
	uses_spawn = true


func setup() -> void:
	mergeable = true
	_speed = p("speedMult")
	_length = p("length")
	_pierce = pi("pierce")


func absorb(other: ProjModule) -> void:
	_speed = maxf(_speed, other._speed)
	_length = maxf(_length, other._length)
	_pierce += other._pierce


func render_mode() -> String:
	return "laser"


func on_spawn(sim, i: int) -> void:
	var pm: ProjectileManager = sim.proj
	pm.speed0[i] *= _speed
	pm.vel[i] *= _speed
	pm.length[i] = maxf(pm.length[i], _length)
	pm.radius[i] = 3.0
	pm.pierce[i] += _pierce
