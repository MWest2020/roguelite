extends ProjModule
## onFire: adds `count` shots fired backwards (fanned 20 degrees apart) for every shot.


func on_fire(_sim, volley: Array) -> void:
	var n := pi("count")
	var dmg := p("damageMult")
	var extra := []
	for shot in volley:
		for k in n:
			var off := deg_to_rad((k - (n - 1) / 2.0) * 20.0)
			extra.append(CoreSim.Shot.new((-shot.dir).rotated(off), shot.dmg * dmg))
	volley.append_array(extra)
