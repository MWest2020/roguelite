extends ProjModule
## shape `boomerang`: flies out for half of its range, then turns and flies back to the player,
## hitting enemies again on the way back. It ends when it reaches the player (or MAX_AGE).


var _range := 1.0


func _init() -> void:
	uses_spawn = true
	uses_motion = true
	uses_range_end = true


func setup() -> void:
	mergeable = true
	_range = p("rangeMult")


## Several boomerangs fold into one return; the longest out-leg counts.
func absorb(other: ProjModule) -> void:
	_range = maxf(_range, other._range)


func render_mode() -> String:
	return "boomerang"


func on_spawn(sim, i: int) -> void:
	sim.proj.travel[i] *= 0.5 * _range


func on_range_end(sim, i: int) -> bool:
	var pm: ProjectileManager = sim.proj
	if pm.flags[i] & ProjectileManager.F_RETURNING:
		return false
	pm.flags[i] |= ProjectileManager.F_RETURNING
	pm.travel[i] = 2000.0
	pm.hit_a[i] = -1
	pm.hit_b[i] = -1
	return true


func on_motion(sim, i: int, _dt: float) -> void:
	var pm: ProjectileManager = sim.proj
	if not (pm.flags[i] & ProjectileManager.F_RETURNING):
		return
	var to_player: Vector2 = sim.player_pos - pm.pos[i]
	var d := to_player.length()
	if d < 10.0:
		pm.travel[i] = 0.0
		return
	pm.vel[i] = to_player / d * maxf(pm.speed0[i], 60.0)
