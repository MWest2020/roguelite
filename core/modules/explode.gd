extends ProjModule
## onExpire, onHit or onKill: an explosion of `radius` px deals damageMult x the damage to every
## enemy in it. On onKill it counts as a spawn for the depth cap (explosion chains end in flat
## damage at depth 3).

var _radius := 0.0
var _dmg := 0.0


func setup() -> void:
	_radius = p("radius")
	_dmg = p("damageMult")


func on_expire(sim, i: int) -> void:
	var pm: ProjectileManager = sim.proj
	sim.explode(pm.pos[i], _radius, pm.damage[i] * _dmg, pm.depth[i])


func on_hit(sim, i: int, hit) -> void:
	if hit.kind != CoreSim.HitCtx.ENEMY:
		return
	var pm: ProjectileManager = sim.proj
	sim.explode(pm.pos[i], _radius, pm.damage[i] * _dmg, pm.depth[i], hit.enemy_id)


func on_kill(sim, kill) -> void:
	var dmg: float = sim.stats.get_stat("damage") * _dmg
	if kill.depth + 1 > ProjectileManager.MAX_DEPTH:
		var near: int = sim.enemies.nearest(kill.pos, _radius)
		if near >= 0:
			sim.flat_damage(near, dmg)
		return
	sim.explode(kill.pos, _radius, dmg, kill.depth + 1)
