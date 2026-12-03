class_name ProjectileManager
extends RefCounted
## Central player-projectile manager (spec §11): no Node per bullet. Every projectile is one
## index into parallel packed arrays; the renderer reads them into a MultiMeshInstance2D.
## Collisions with enemies go through the Core's uniform grid (EnemyPool.grid_*), a shape query
## of circles and capsules that is deterministic and runs headless.
##
## Stability limits (spec §5.4, AGENTS.md rule 7):
##   - MAX_ACTIVE live projectiles; a spawn beyond it merges into a live projectile instead
##     (its damage is added, the target is drawn at 2x), so damage is never lost;
##   - MAX_DEPTH generations of module-spawned projectiles (split/chain/burst); a spawn beyond
##     it becomes flat damage (see CoreSim.spawn_child);
##   - MAX_AGE seconds of life, so nothing flies forever whatever the shape modules do.

const MAX_ACTIVE := 600
const MAX_DEPTH := 3
const MAX_AGE := 12.0
## Damage per projectile stays finite: merging and splitting can feed damage back into itself
## (a merged shot's splinters merge again), and an infinite value breaks the arithmetic. 1e30
## frees anything; it is a stability limit, not a balance cap.
const MAX_DAMAGE := 1e30
const BASE_RADIUS := 4.0
## Module-spawned projectiles fly this share of the player's range.
const CHILD_RANGE := 0.6

## Projectile flags.
const F_MERGED := 1
const F_RETURNING := 2

var count := 0
var pos := PackedVector2Array()
var vel := PackedVector2Array()
## Unit direction the shape was launched in (wave keeps oscillating around it).
var dir0 := PackedVector2Array()
var speed0 := PackedFloat32Array()
var damage := PackedFloat32Array()
var radius := PackedFloat32Array()
## Range left, in game pixels.
var travel := PackedFloat32Array()
var age := PackedFloat32Array()
var depth := PackedInt32Array()
var pierce := PackedInt32Array()
var bounce := PackedInt32Array()
var bounces := PackedInt32Array()
var flags := PackedInt32Array()
## Capsule length for beams (0 = a circle).
var length := PackedFloat32Array()
## The last two enemy ids this projectile hit, so a piercing shot does not hit one enemy every tick.
var hit_a := PackedInt32Array()
var hit_b := PackedInt32Array()
## Homing target (enemy id, -1 none).
var target := PackedInt32Array()
var dead := PackedByteArray()

## Counters for tests, the fuzzer and the HUD.
var merges := 0
var flat_conversions := 0
var spawned_total := 0
var _merge_cursor := 0


func _init() -> void:
	# Packed arrays are values in GDScript: each one is resized by name, not through a loop.
	pos.resize(MAX_ACTIVE)
	vel.resize(MAX_ACTIVE)
	dir0.resize(MAX_ACTIVE)
	speed0.resize(MAX_ACTIVE)
	damage.resize(MAX_ACTIVE)
	radius.resize(MAX_ACTIVE)
	travel.resize(MAX_ACTIVE)
	age.resize(MAX_ACTIVE)
	length.resize(MAX_ACTIVE)
	depth.resize(MAX_ACTIVE)
	pierce.resize(MAX_ACTIVE)
	bounce.resize(MAX_ACTIVE)
	bounces.resize(MAX_ACTIVE)
	flags.resize(MAX_ACTIVE)
	hit_a.resize(MAX_ACTIVE)
	hit_b.resize(MAX_ACTIVE)
	target.resize(MAX_ACTIVE)
	dead.resize(MAX_ACTIVE)



func clear() -> void:
	count = 0


## Adds a projectile, or merges it into a live one when MAX_ACTIVE are flying. Returns the index,
## or -1 when it merged. The caller (CoreSim) runs the spawn modules on a new index.
func add(p: Vector2, direction: Vector2, speed: float, dmg: float, range_px: float, dep: int) -> int:
	spawned_total += 1
	if count >= MAX_ACTIVE:
		_merge(dmg)
		return -1
	var i := count
	count += 1
	pos[i] = p
	dir0[i] = direction
	speed0[i] = speed
	vel[i] = direction * speed
	damage[i] = minf(dmg, MAX_DAMAGE)
	radius[i] = BASE_RADIUS
	travel[i] = range_px
	age[i] = 0.0
	depth[i] = dep
	pierce[i] = 0
	bounce[i] = 0
	bounces[i] = 0
	flags[i] = 0
	length[i] = 0.0
	hit_a[i] = -1
	hit_b[i] = -1
	target[i] = -1
	dead[i] = 0
	return i


## Spec §5.4: above the cap, projectiles merge (more damage per projectile, not more of them).
## The target is chosen round-robin over the live ones, which is deterministic.
func _merge(dmg: float) -> void:
	merges += 1
	for tries in count:
		var j := _merge_cursor % count
		_merge_cursor += 1
		if dead[j] == 0:
			damage[j] = minf(damage[j] + dmg, MAX_DAMAGE)
			flags[j] |= F_MERGED
			return


func live_count() -> int:
	var n := 0
	for i in count:
		if dead[i] == 0:
			n += 1
	return n


## Drops dead projectiles, keeping the order of the live ones (stable for rendering and replay).
func compact() -> void:
	var w := 0
	for r in count:
		if dead[r] != 0:
			continue
		if w != r:
			pos[w] = pos[r]
			vel[w] = vel[r]
			dir0[w] = dir0[r]
			speed0[w] = speed0[r]
			damage[w] = damage[r]
			radius[w] = radius[r]
			travel[w] = travel[r]
			age[w] = age[r]
			depth[w] = depth[r]
			pierce[w] = pierce[r]
			bounce[w] = bounce[r]
			bounces[w] = bounces[r]
			flags[w] = flags[r]
			length[w] = length[r]
			hit_a[w] = hit_a[r]
			hit_b[w] = hit_b[r]
			target[w] = target[r]
			dead[w] = 0
		w += 1
	count = w


## A stable digest of every live projectile, for the seed-regression test.
func digest(ctx: HashingContext) -> void:
	var buf := StreamPeerBuffer.new()
	buf.put_32(count)
	for i in count:
		buf.put_float(pos[i].x)
		buf.put_float(pos[i].y)
		buf.put_float(damage[i])
		buf.put_32(depth[i])
	ctx.update(buf.data_array)
