extends ProjModule
## onHit: a jump flies from the hit enemy to the nearest other enemy within `range` (`count`
## targets), with damageMult x the damage. Jumps are projectiles, so they chain again, split,
## home... until the depth cap turns the next jump into flat damage on its target.

var _count := 0
var _range_sq := 0.0
var _dmg := 0.0
var _speed := 1.0
var _near := PackedInt32Array()
var _cache := {}
var _cache_tick := -1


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
	# v0.5: at the 600 cap every jump lands as flat damage (below); in such a storm the targets
	# are looked up once per hit enemy and tick, from that enemy's position, instead of once per
	# hit (CI's deep fuzz: two thousand chain hits in one tick took most of a 33 ms tick).
	if sim.projectiles_full():
		if _cache_tick != sim.tick:
			_cache.clear()
			_cache_tick = sim.tick
		var targets = _cache.get(hit.enemy_id, null)
		if targets == null:
			targets = _nearest(sim, en.pos[hit.enemy] if hit.enemy >= 0 else at, hit.enemy_id)
			_cache[hit.enemy_id] = targets
		for best in targets:
			if en.alive[best] != 0:
				pm.flat_conversions += 1
				sim.flat_damage(best, dmg)
		return
	# The nearest `count` other enemies within range, nearest first (ties: the lower slot), from
	# one pass and a native sort instead of one pass per jump (v0.3, deep-floor fuzz).
	var cand: Array[Vector2] = []
	# v0.5: from the enemy grid around the hit when it is up to date (the candidates are the same
	# set; a scan of all 64 slots per chain item per hit was most of a deep-floor storm tick).
	var look: PackedInt32Array
	if sim.grid_dirty:
		look = PackedInt32Array(range(en.count))
	else:
		var reach := sqrt(_range_sq)
		en.query_box(at - Vector2(reach, reach), at + Vector2(reach, reach), _near)
		look = _near
	for e in look:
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


## The `count` nearest other live enemies within range of `at`, nearest first (ties: the lower
## slot), as slots.
func _nearest(sim, at: Vector2, skip_id: int) -> PackedInt32Array:
	var en: EnemyPool = sim.enemies
	var cand: Array[Vector2] = []
	var look: PackedInt32Array
	if sim.grid_dirty:
		look = PackedInt32Array(range(en.count))
	else:
		var reach := sqrt(_range_sq)
		en.query_box(at - Vector2(reach, reach), at + Vector2(reach, reach), _near)
		look = _near
	for e in look:
		if en.alive[e] == 0 or en.id[e] == skip_id:
			continue
		var d := en.pos[e].distance_squared_to(at)
		if d < _range_sq:
			cand.append(Vector2(d, e))
	cand.sort()
	var out := PackedInt32Array()
	for k in mini(_count, cand.size()):
		out.append(int(cand[k].y))
	return out
