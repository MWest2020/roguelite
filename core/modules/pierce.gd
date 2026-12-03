extends ProjModule
## onHit: the shot passes through `count` enemies before it stops (Mulder: 3, +3 per copy;
## issue #5's default). It sets the projectile's pierce counter at spawn; the Core spends it
## after the onHit modules ran, so it has no per-hit callback.

var _count := 0


func _init() -> void:
	uses_spawn = true
	uses_hook = false


func setup() -> void:
	mergeable = true
	_count = pi("count")


## Pierce counts add up.
func absorb(other: ProjModule) -> void:
	_count += other._count


func on_spawn(sim, i: int) -> void:
	sim.proj.pierce[i] += _count
