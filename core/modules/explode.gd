extends ProjModule
## onExpire, onHit or onKill: an explosion of `radius` px deals damageMult x the damage to every
## enemy in it. On onKill it counts as a spawn for the depth cap (explosion chains end in flat
## damage at depth 3).
## v0.3: several explode items on one hook fold into one explosion (damage multipliers add up, the
## largest radius counts). Five separate explosions per hit made one deep-floor fuzz case spend
## 47 ms of a 33 ms tick on 1900 explosions; one explosion with the summed damage costs a fifth.

var _radius := 0.0
var _dmg := 0.0


func setup() -> void:
	mergeable = true
	_radius = p("radius")
	_dmg = p("damageMult")


func absorb(other: ProjModule) -> void:
	_dmg += other._dmg
	_radius = maxf(_radius, other._radius)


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
