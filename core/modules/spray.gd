extends ProjModule
## v0.14 onFire (Mark, 17 Dec 2026: "More weapon diversity"): every shot of the volley leaves
## turned by a random angle within +-`angle` degrees (a staple gun's scatter). The angle is drawn
## from the combat stream, so a seed replays the same spray.


func on_fire(sim, volley: Array) -> void:
	var a := deg_to_rad(p("angle"))
	if a <= 0.0:
		return
	for shot in volley:
		shot.dir = shot.dir.rotated(sim.rng.combat.randf_range(-a, a))
