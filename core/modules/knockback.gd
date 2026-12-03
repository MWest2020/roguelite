extends ProjModule
## onHit: pushes the enemy `force` px along the shot's direction (walls stop it). Several
## knockback items add up.

var _force := 0.0


func setup() -> void:
	mergeable = true
	_force = p("force")


func absorb(other: ProjModule) -> void:
	_force += other._force


func on_hit(sim, i: int, hit) -> void:
	if hit.kind != CoreSim.HitCtx.ENEMY or hit.killed:
		return
	var en: EnemyPool = sim.enemies
	var v: Vector2 = sim.proj.vel[i]
	if v.length_squared() < 0.0001:
		return
	var e: int = hit.enemy
	en.pos[e] = sim.room.resolve_circle(en.pos[e] + v.normalized() * _force, en.radius[e], false)
	sim.grid_dirty = true
