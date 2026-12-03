extends ProjModule
## onHit: a jump flies from the hit enemy to the nearest other enemy within `range` (`count`
## targets), with damageMult x the damage. Jumps are projectiles, so they chain again, split,
## home... until the depth cap turns the next jump into flat damage on its target.

var _count := 0
var _range_sq := 0.0
var _dmg := 0.0
var _speed := 1.0


func setup() -> void:
	_count = pi("count")
	_range_sq = p("range") * p("range")
	_dmg = p("damageMult")
	_speed = p("speedMult")


func on_hit(sim, i: int, hit) -> void:
	if hit.kind != CoreSim.HitCtx.ENEMY:
		return
	var pm: ProjectileManager = sim.proj
	var en: EnemyPool = sim.enemies
	var dmg: float = pm.damage[i] * _dmg
	var at: Vector2 = pm.pos[i]
	var taken := PackedInt32Array([hit.enemy_id])
	for k in _count:
		var best := -1
		var best_d := _range_sq
		for e in en.count:
			if en.alive[e] == 0 or taken.has(en.id[e]):
				continue
			var d := en.pos[e].distance_squared_to(at)
			if d < best_d:
				best_d = d
				best = e
		if best < 0:
			return
		taken.append(en.id[best])
		var dir: Vector2 = en.pos[best] - at
		if dir.length_squared() < 0.01:
			dir = pm.vel[i] if pm.vel[i].length_squared() > 0.0001 else Vector2.RIGHT
		var j: int = sim.spawn_child(pm.depth[i], at, dir.normalized(), dmg, hit.enemy_id, best)
		if j >= 0:
			pm.vel[j] *= _speed
			pm.speed0[j] *= _speed
