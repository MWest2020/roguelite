extends ProjModule
## onFlight: steers towards the nearest enemy within `radius`, turning at most `turnRate`
## degrees per second, skipping the enemies it just hit. Targets are re-picked every few ticks
## (staggered per projectile) or when the target is gone.

const RETARGET_TICKS := 10

var _radius := 0.0
var _turn := 0.0


func setup() -> void:
	mergeable = true
	_radius = p("radius")
	_turn = deg_to_rad(p("turnRate"))


## Two homing items steer twice as hard and see as far as the widest.
func absorb(other: ProjModule) -> void:
	_turn += other._turn
	_radius = maxf(_radius, other._radius)


func on_flight(sim, i: int, dt: float) -> void:
	var pm: ProjectileManager = sim.proj
	var en: EnemyPool = sim.enemies
	var tid: int = pm.target[i]
	var t := en.slot_of(tid) if tid >= 0 else -1
	# Search when never searched, when the target is gone, and on the staggered retarget tick
	# (not every tick while nothing is in range: that would be 600 x 64 checks per tick).
	if tid == -1 or (tid >= 0 and t < 0) or (sim.tick + i) % RETARGET_TICKS == 0:
		# Not the enemies it just hit (a piercing shot or a splinter flies on to the next one).
		t = en.nearest(pm.pos[i], _radius, pm.last_hit(i, 0), pm.last_hit(i, 1))
		pm.target[i] = en.id[t] if t >= 0 else -2
	if t < 0:
		return
	var v: Vector2 = pm.vel[i]
	var diff := wrapf((en.pos[t] - pm.pos[i]).angle() - v.angle(), -PI, PI)
	var max_turn := _turn * dt
	pm.vel[i] = v.rotated(clampf(diff, -max_turn, max_turn))
