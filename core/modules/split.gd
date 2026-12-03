extends ProjModule
## onHit or onExpire: the shot splits into `count` splinters fanned over `angle` degrees, each
## with damageMult x its damage. Splinters are projectiles like any other: every module acts on
## them (homing splinters, laser splinters). Depth 3 is the cap; beyond it the splinters'
## damage lands as flat damage (CoreSim.spawn_child).

var _count := 0
var _spread := 0.0
var _dmg := 0.0


func setup() -> void:
	_count = pi("count")
	_spread = deg_to_rad(p("angle"))
	_dmg = p("damageMult")


func on_hit(sim, i: int, hit) -> void:
	if hit.kind != CoreSim.HitCtx.ENEMY:
		return
	_split(sim, i, hit.enemy_id, hit.enemy)


func on_expire(sim, i: int) -> void:
	var near: int = sim.enemies.nearest(sim.proj.pos[i], 48.0)
	_split(sim, i, -1, near)


func _split(sim, i: int, skip_id: int, flat_target: int) -> void:
	var pm: ProjectileManager = sim.proj
	var dmg: float = pm.damage[i] * _dmg
	if pm.depth[i] >= ProjectileManager.MAX_DEPTH:
		# All splinters would be past the cap: one flat hit for their total (CoreSim.spawn_child).
		sim.spawn_child(pm.depth[i], pm.pos[i], Vector2.RIGHT, dmg * _count, skip_id, flat_target)
		return
	if sim.projectiles_full():
		sim.merge_children(_count, dmg * _count, pm.pos[i])
		return
	var v: Vector2 = pm.vel[i]
	var dir := v.normalized() if v.length_squared() > 0.0001 else Vector2.RIGHT
	for k in _count:
		var off := 0.0 if _count == 1 else (k / float(_count - 1) - 0.5) * _spread
		sim.spawn_child(pm.depth[i], pm.pos[i], dir.rotated(off), dmg, skip_id, flat_target)
