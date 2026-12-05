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
	# The nearest `count` other enemies within range, nearest first (ties: the lower slot), from
	# one pass and a native sort instead of one pass per jump (v0.3, deep-floor fuzz).
	var cand: Array[Vector2] = []
	for e in en.count:
		if en.alive[e] == 0 or en.id[e] == hit.enemy_id:
			continue
		var d := en.pos[e].distance_squared_to(at)
		if d < _range_sq:
			cand.append(Vector2(d, e))
	if cand.is_empty():
		return
	cand.sort()
	for k in mini(_count, cand.size()):
		var best := int(cand[k].y)
		if en.alive[best] == 0:
			continue
		# v0.3: at the 600 cap a jump cannot fly; it lands as flat damage on its own target at
		# once (before: a spawn attempt, a second search and flat damage near the hit point, often
		# on the enemy just hit). Cheaper in a storm (a deep-floor fuzz case spent 33 ms here).
		if sim.projectiles_full():
			pm.flat_conversions += 1
			sim.flat_damage(best, dmg)
			continue
		var dir: Vector2 = en.pos[best] - at
		if dir.length_squared() < 0.01:
			dir = pm.vel[i] if pm.vel[i].length_squared() > 0.0001 else Vector2.RIGHT
		var j: int = sim.spawn_child(pm.depth[i], at, dir.normalized(), dmg, hit.enemy_id, best)
		if j >= 0:
			pm.vel[j] *= _speed
			pm.speed0[j] *= _speed
