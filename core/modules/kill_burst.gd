extends ProjModule
## onKill: the defeated enemy sends out `count` projectiles in a ring, each damageMult x the
## player's damage. They are module-spawned projectiles (depth + 1, every module acts on them).


func on_kill(sim, kill) -> void:
	var n := pi("count")
	var dmg: float = sim.stats.get_stat("damage") * p("damageMult")
	var start := float(kill.enemy_id % 16) * TAU / 16.0
	var near: int = sim.enemies.nearest(kill.pos, 64.0)
	if kill.depth + 1 <= ProjectileManager.MAX_DEPTH and sim.projectiles_full():
		sim.merge_children(n, dmg * n, kill.pos)
		return
	for k in n:
		var dir := Vector2.RIGHT.rotated(start + TAU * k / n)
		sim.spawn_child(kill.depth, kill.pos, dir, dmg, kill.enemy_id, near)
