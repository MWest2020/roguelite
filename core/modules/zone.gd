extends ProjModule
## onExpire, onHit or onKill (v0.16, docs/plans/v0.16.md §2.3): a zone where the shot ended (a lob
## where it landed), hit or freed a colleague: a patch of `radius` units for `seconds` that puts
## `status` on every colleague in it every `every` s; `lure` 1 makes it a lure (Cake in the
## Canteen: colleagues with the lure status walk to it). A zone counts as a spawn (depth 3, spec
## §5.4) and at most 16 live (CoreSim.add_zone merges the rest).

var _status := ""
var _k := -2


func setup() -> void:
	_status = String(params["status"])


func _make(sim, at: Vector2, dep: int) -> void:
	if dep + 1 > ProjectileManager.MAX_DEPTH:
		return
	if _k == -2:
		_k = sim.statuses.index_of(_status)
	if _k < 0:
		return
	sim.add_zone(at, p("radius"), p("seconds"), p("every"), _k, 1, pi("lure") != 0, 0, dep + 1)


func on_expire(sim, i: int) -> void:
	_make(sim, sim.proj.pos[i], sim.proj.depth[i])


func on_hit(sim, i: int, hit) -> void:
	if hit.kind != CoreSim.HitCtx.ENEMY:
		return
	_make(sim, sim.proj.pos[i], sim.proj.depth[i])


func on_kill(sim, kill) -> void:
	_make(sim, kill.pos, kill.depth)
