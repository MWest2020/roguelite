extends ProjModule
## onFire (v0.16, the Print Queue): every `every`-th volley also fires `count` extra shots in a fan
## of `angle` degrees round the aim, each for `damageMult` x a shot's damage. Copies of the item add
## to the count (`countPerStack`).

var _n := 0


func on_fire(_sim, volley: Array) -> void:
	_n += 1
	if _n % maxi(pi("every"), 1) != 0 or volley.is_empty():
		return
	var n := pi("count")
	var spread := deg_to_rad(p("angle"))
	var base: Vector2 = volley[0].dir
	for k in n:
		if volley.size() >= CoreSim.VOLLEY_CAP:
			volley[k % CoreSim.VOLLEY_CAP].dmg = minf(volley[k % CoreSim.VOLLEY_CAP].dmg + p("damageMult"), ProjectileManager.MAX_DAMAGE)
			continue
		var off := 0.0 if n == 1 else (k / float(n - 1) - 0.5) * spread
		volley.append(CoreSim.Shot.new(base.rotated(off), p("damageMult")))
