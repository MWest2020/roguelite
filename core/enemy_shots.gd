class_name EnemyShotPool
extends RefCounted
## Enemy projectiles: simple filled shapes per family (style guide §3 rule 2). The Core knows the
## shape ids below (collision size and family); the theme maps each one it uses to a sprite.
## `card` is a small oriented rectangle. No modules act on enemy shots.

const MAX := 400
const SHAPES: Array[String] = ["circle", "diamond", "arrow", "star", "card"]
const RADIUS := [4.0, 5.0, 4.0, 5.0, 4.0]
const MAX_AGE := 8.0

var count := 0
var pos := PackedVector2Array()
var vel := PackedVector2Array()
var shape := PackedInt32Array()
var age := PackedFloat32Array()
var dead := PackedByteArray()
## Half-hearts a shot takes on a hit (its attack's `damage`, 1 by default; the balance file's
## per-enemy damage scales it).
var dmg := PackedFloat32Array()
## The enemy type (index into the sim's enemy_defs) that fired it, -1 when unknown: bookkeeping
## only (CoreSim.last_hit_by, the game's "who got you" achievements).
var src := PackedInt32Array()
## v0.16 the status a hit puts on the player (a StatusTable index, -1 none) and for how long
## (0: the status's own player duration): the attack's `status` and `status_time`.
var status := PackedInt32Array()
var status_time := PackedFloat32Array()


func _init() -> void:
	pos.resize(MAX)
	vel.resize(MAX)
	shape.resize(MAX)
	age.resize(MAX)
	dead.resize(MAX)
	dmg.resize(MAX)
	src.resize(MAX)
	status.resize(MAX)
	status_time.resize(MAX)


func clear() -> void:
	count = 0


static func shape_index(shape_id: String) -> int:
	return maxi(SHAPES.find(shape_id), 0)


func add(p: Vector2, v: Vector2, shape_i: int, damage := 1.0, source := -1, status_i := -1, status_s := 0.0) -> void:
	if count >= MAX:
		return
	var i := count
	count += 1
	pos[i] = p
	vel[i] = v
	shape[i] = shape_i
	age[i] = 0.0
	dead[i] = 0
	dmg[i] = damage
	src[i] = source
	status[i] = status_i
	status_time[i] = status_s


func compact() -> void:
	var w := 0
	for r in count:
		if dead[r] != 0:
			continue
		if w != r:
			pos[w] = pos[r]
			vel[w] = vel[r]
			shape[w] = shape[r]
			age[w] = age[r]
			dmg[w] = dmg[r]
			src[w] = src[r]
			status[w] = status[r]
			status_time[w] = status_time[r]
			dead[w] = 0
		w += 1
	count = w
