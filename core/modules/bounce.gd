extends ProjModule
## onHit: the shot bounces off walls and obstacles `count` times, and off an enemy when it has no
## pierce left. Each bounce is a quarter turn for a `tumble` skin (the Core counts bounces).

var _count := 0


func _init() -> void:
	uses_spawn = true


func setup() -> void:
	mergeable = true
	_count = pi("count")


## Bounce counts add up.
func absorb(other: ProjModule) -> void:
	_count += other._count


func on_spawn(sim, i: int) -> void:
	sim.proj.bounce[i] += _count


func on_hit(sim, i: int, hit) -> void:
	var pm: ProjectileManager = sim.proj
	if hit.keep or pm.bounce[i] <= 0:
		return
	var v: Vector2 = pm.vel[i]
	if hit.kind == CoreSim.HitCtx.WALL:
		if v.dot(hit.normal) < 0.0:
			v = v.bounce(hit.normal)
	else:
		if pm.pierce[i] > 0:
			return
		var away: Vector2 = (pm.pos[i] - sim.enemies.pos[hit.enemy])
		if away.length_squared() < 0.0001:
			away = -v
		v = v.bounce(away.normalized()) if v.dot(away) < 0.0 else v
	pm.vel[i] = v
	pm.bounce[i] -= 1
	pm.bounces[i] += 1
	hit.keep = true
