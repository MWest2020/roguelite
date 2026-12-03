extends ProjModule
## onFire: every shot in the volley becomes a fan of 1 + count shots, `angle` degrees apart.
## Several copies or items compound (CoreSim caps the volley, merging the rest into damage).


func on_fire(_sim, volley: Array) -> void:
	var n := pi("count")
	if n <= 0:
		return
	var step := deg_to_rad(p("angle"))
	var dmg := p("damageMult")
	var out := []
	var total := n + 1
	for shot in volley:
		for k in total:
			var off := (k - (total - 1) / 2.0) * step
			var shot_dmg: float = shot.dmg * (1.0 if is_zero_approx(off) else dmg)
			if out.size() >= CoreSim.VOLLEY_CAP:
				# Past the cap: fold the damage in instead of making more Shot objects.
				var into: CoreSim.Shot = out[(out.size() + k) % CoreSim.VOLLEY_CAP]
				into.dmg = minf(into.dmg + shot_dmg, ProjectileManager.MAX_DAMAGE)
				continue
			out.append(CoreSim.Shot.new(shot.dir.rotated(off), shot_dmg))
	volley.assign(out)
