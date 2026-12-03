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
	for shot in volley:
		var total := n + 1
		for k in total:
			var off := (k - (total - 1) / 2.0) * step
			var s := CoreSim.Shot.new(shot.dir.rotated(off), shot.dmg * (1.0 if is_zero_approx(off) else dmg))
			out.append(s)
	volley.assign(out)
