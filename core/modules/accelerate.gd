extends ProjModule
## onFlight: the shot speeds up by `rate` (x per second) up to `maxMult` x its launch speed.

var _rate := 0.0
var _max := 1.0


func setup() -> void:
	mergeable = true
	_rate = p("rate")
	_max = p("maxMult")


## Rates add up; the highest top speed counts.
func absorb(other: ProjModule) -> void:
	_rate += other._rate
	_max = maxf(_max, other._max)


func on_flight(sim, i: int, dt: float) -> void:
	var pm: ProjectileManager = sim.proj
	var v: Vector2 = pm.vel[i]
	var len_sq := v.length_squared()
	var cap: float = pm.speed0[i] * _max
	if len_sq < 0.0001 or len_sq >= cap * cap:
		return
	pm.vel[i] = v * minf(1.0 + _rate * dt, cap / sqrt(len_sq))
