extends ProjModule
## shape `wave`: the shot weaves sideways around its path (amplitude in px, frequency in Hz).
## The offset is added after the move, so it composes with homing and boomerang.

var _w := PackedFloat32Array()
var _amp := PackedFloat32Array()


func _init() -> void:
	uses_motion = true


func setup() -> void:
	mergeable = true
	_w = PackedFloat32Array([TAU * p("frequency")])
	_amp = PackedFloat32Array([p("amplitude")])


## Several waves add up: the offsets of every wave are summed.
func absorb(other: ProjModule) -> void:
	_w.append_array(other._w)
	_amp.append_array(other._amp)


func render_mode() -> String:
	return "wave"


func on_motion(sim, i: int, dt: float) -> void:
	var pm: ProjectileManager = sim.proj
	var v: Vector2 = pm.vel[i]
	if v.length_squared() < 0.0001:
		return
	var t: float = pm.age[i]
	var lateral := 0.0
	for k in _w.size():
		lateral += (sin(_w[k] * t) - sin(_w[k] * (t - dt))) * _amp[k]
	pm.pos[i] += v.normalized().orthogonal() * lateral
