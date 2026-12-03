extends ProjModule
## onHit: applies a status (spec §5.2 core id) with `chance` (+2 % per point of luck) for
## `duration` seconds (0 = the status's default). Reactions come from the data table.

var _status_id := ""
var _status_index := -1
var _chance := 1.0
var _duration := 0.0


func setup() -> void:
	_status_id = String(params["status"])
	_chance = p("chance")
	_duration = p("duration")


func on_hit(sim, i: int, hit) -> void:
	if hit.kind != CoreSim.HitCtx.ENEMY or hit.killed:
		return
	if _status_index < 0:
		_status_index = sim.statuses.index_of(_status_id)
		if _status_index < 0:
			return
	var chance: float = _chance + sim.stats.get_stat("luck") * 0.02
	if chance < 1.0 and sim.rng.combat.randf() >= chance:
		return
	sim.apply_status(hit.enemy, _status_index, _duration, sim.proj.depth[i])
