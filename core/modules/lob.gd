extends ProjModule
## shape `lob` (v0.16, docs/plans/v0.16.md §2.3, the thrown weapons): the shot is lobbed. It flies
## over colleagues, desks and shields and lands at the end of its flight: on the nearest colleague
## within `seek` degrees of the aim and within range (else at `rangeMult` x the range), or where a
## wall stops it. Landing hits every colleague within `landRadius` for `landDamage` x its damage,
## then the shot ends, so its onExpire modules run where it landed (a zone, a split, an explosion):
## onExpire is the "onLand" of the plan, the six hooks of spec §5.1 stay six.

var _range := 1.0
var _radius := 28.0
var _land := 1.0
var _seek := 25.0

## The shortest throw (units): a lob lands at least this far out.
const MIN_LAND := 24.0


func _init() -> void:
	uses_spawn = true
	uses_range_end = true


func setup() -> void:
	mergeable = true
	_range = p("rangeMult")
	_radius = p("landRadius")
	_land = p("landDamage")
	_seek = p("seek")


## Several lobs fold into one: the widest landing, the largest share of damage and range.
func absorb(other: ProjModule) -> void:
	_range = maxf(_range, other._range)
	_radius = maxf(_radius, other._radius)
	_land = maxf(_land, other._land)
	_seek = maxf(_seek, other._seek)


func render_mode() -> String:
	return "arc"


func on_spawn(sim, i: int) -> void:
	var pm: ProjectileManager = sim.proj
	# Only the thrown shot itself is lobbed: what it splits into or sets off flies on the ground
	# (a field of 600 shots in the air that hit nothing was a fuzz case's 100 ms tick).
	if pm.depth[i] > 0:
		return
	var full: float = pm.travel[i] * _range
	var to := full
	if _seek > 0.0:
		var cosv := cos(deg_to_rad(_seek))
		var en: EnemyPool = sim.enemies
		var best := INF
		var best_dir := Vector2.ZERO
		# v0.16d point blank (docs/reference/tuning.md): a colleague this close is a target
		# whatever the aim, so one standing on you can be hit (it was never picked: a stalled room,
		# a softlock risk for every lob weapon, rule 7).
		var near := MIN_LAND + _radius
		for e in en.count:
			if en.alive[e] == 0:
				continue
			var d: Vector2 = en.pos[e] - pm.pos[i]
			var l := d.length()
			if l > full or l >= best:
				continue
			if l < 1.0:
				# On top of you: throw along the aim.
				best = l
				best_dir = pm.dir0[i]
			elif l <= near or d.dot(pm.dir0[i]) / l >= cosv:
				best = l
				best_dir = d / l
		if best < INF:
			# Thrown at the colleague it picked (the aim has 8 directions; agy's review). It lands at
			# least MIN_LAND out; closer than that it lands on the colleague when its blast would not
			# reach back to it.
			var at := maxf(best, MIN_LAND)
			if at - best >= _radius:
				at = maxf(best, 1.0)
			to = minf(at, maxf(full, MIN_LAND))
			pm.dir0[i] = best_dir
			pm.vel[i] = best_dir * pm.vel[i].length()
	pm.travel[i] = to
	pm.arc0[i] = to
	pm.flags[i] |= ProjectileManager.F_AIRBORNE


func on_range_end(sim, i: int) -> bool:
	var pm: ProjectileManager = sim.proj
	if not (pm.flags[i] & ProjectileManager.F_AIRBORNE):
		return false
	pm.flags[i] &= ~ProjectileManager.F_AIRBORNE
	sim.explode(pm.pos[i], _radius, pm.damage[i] * _land, pm.depth[i])
	return false
