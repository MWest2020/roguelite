class_name ProjectileManager
extends RefCounted
## Central player-projectile manager (spec §11): no Node per bullet. Every projectile is one
## index into parallel packed arrays; the renderer reads them into a MultiMeshInstance2D.
## Collisions with enemies go through the Core's uniform grid (EnemyPool.grid_*), a shape query
## of circles and capsules that is deterministic and runs headless.
##
## Stability limits (spec §5.4, AGENTS.md rule 7):
##   - MAX_ACTIVE live projectiles; a spawn beyond it merges into a live projectile instead
##     (its damage is added, the target is drawn at 2x); when nothing is left to merge into,
##     CoreSim turns the damage into flat damage, so damage is never lost. Slots are not reused
##     inside a tick, so the arrays hold CAPACITY slots and dead ones are compacted per tick;
##   - MAX_DEPTH generations of module-spawned projectiles (split/chain/burst); a spawn beyond
##     it becomes flat damage (see CoreSim.spawn_child);
##   - MAX_AGE seconds of life, so nothing flies forever whatever the shape modules do;
##   - MAX_SPEED_PX, so stacked speed multipliers cannot outrun the swept collision test.

const MAX_ACTIVE := 600
const CAPACITY := MAX_ACTIVE * 2
## Enemies one projectile remembers having hit (a ring), so a piercing shot or a long beam over a
## crowd hits each enemy once, not every tick.
const HIT_MEMORY := 8
## Game pixels per second; 30 px per tick.
const MAX_SPEED_PX := 1800.0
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
## v0.16 a lobbed shot in the air: it passes over colleagues, desks and shields and lands at the
## end of its flight (the `lob` shape; docs/plans/v0.16.md §2.3).
const F_AIRBORNE := 4

var count := 0
var pos := PackedVector2Array()
var vel := PackedVector2Array()
## Unit direction the shape was launched in (wave keeps oscillating around it).
var dir0 := PackedVector2Array()
var speed0 := PackedFloat32Array()
var damage := PackedFloat32Array()
var radius := PackedFloat32Array()
## Range left, in world units.
var travel := PackedFloat32Array()
var age := PackedFloat32Array()
var depth := PackedInt32Array()
var pierce := PackedInt32Array()
var bounce := PackedInt32Array()
var bounces := PackedInt32Array()
var flags := PackedInt32Array()
## Capsule length for beams (0 = a circle).
var length := PackedFloat32Array()
## v0.16 a lob's whole flight in world units (0 for every other shot): the view draws its arc.
var arc0 := PackedFloat32Array()
## hits[i * HIT_MEMORY + k]: enemy ids this projectile hit (ring, -1 empty); hit_next[i] the
## ring's write position.
var hits := PackedInt32Array()
var hit_next := PackedInt32Array()
## Homing target (enemy id; -1 never searched, -2 searched and none in range).
var target := PackedInt32Array()
var dead := PackedByteArray()
## Live (not dead) projectiles; the cap counts these.
var live := 0
## The projectile being hit right now: merging never picks it (it may be about to die).
var merge_exclude := -1

## Counters for tests, the fuzzer and the HUD.
var merges := 0
var flat_conversions := 0
var spawned_total := 0
var _merge_cursor := 0


func _init() -> void:
	# Packed arrays are values in GDScript: each one is resized by name, not through a loop.
	pos.resize(CAPACITY)
	vel.resize(CAPACITY)
	dir0.resize(CAPACITY)
	speed0.resize(CAPACITY)
	damage.resize(CAPACITY)
	radius.resize(CAPACITY)
	travel.resize(CAPACITY)
	age.resize(CAPACITY)
	length.resize(CAPACITY)
	arc0.resize(CAPACITY)
	depth.resize(CAPACITY)
	pierce.resize(CAPACITY)
	bounce.resize(CAPACITY)
	bounces.resize(CAPACITY)
	flags.resize(CAPACITY)
	hits.resize(CAPACITY * HIT_MEMORY)
	hit_next.resize(CAPACITY)
	target.resize(CAPACITY)
	dead.resize(CAPACITY)

func clear() -> void:
	count = 0
	live = 0
	merge_exclude = -1


## Marks projectile i dead (it is compacted away at the end of the tick).
func kill(i: int) -> void:
	if dead[i] == 0:
		dead[i] = 1
		live -= 1


func clear_hits(i: int) -> void:
	var b := i * HIT_MEMORY
	for k in HIT_MEMORY:
		hits[b + k] = -1
	hit_next[i] = 0


func add_hit(i: int, enemy_id: int) -> void:
	hits[i * HIT_MEMORY + hit_next[i]] = enemy_id
	hit_next[i] = (hit_next[i] + 1) % HIT_MEMORY


func has_hit(i: int, enemy_id: int) -> bool:
	var b := i * HIT_MEMORY
	for k in HIT_MEMORY:
		if hits[b + k] == enemy_id:
			return true
	return false


## The k-th most recent enemy id this projectile hit (k = 0 the last), or -1.
func last_hit(i: int, k: int) -> int:
	return hits[i * HIT_MEMORY + posmod(hit_next[i] - 1 - k, HIT_MEMORY)]


## Adds a projectile, or merges it into a live one when MAX_ACTIVE are flying. Returns the index,
## -1 when it merged, or -2 when there was nothing live to merge into (the caller turns the
## damage into flat damage). The caller (CoreSim) runs the spawn modules on a new index.
func add(p: Vector2, direction: Vector2, speed: float, dmg: float, range_px: float, dep: int) -> int:
	spawned_total += 1
	if live >= MAX_ACTIVE or count >= CAPACITY:
		return -1 if merge(dmg) else -2
	var i := count
	count += 1
	live += 1
	speed = minf(speed, MAX_SPEED_PX)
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
	arc0[i] = 0.0
	clear_hits(i)
	target[i] = -1
	dead[i] = 0
	return i


## Spec §5.4: above the cap, projectiles merge (more damage per projectile, not more of them).
## The target is chosen round-robin over the 64 most recently added slots (never the one being
## hit), scanning down to the next live one: deterministic, and O(1) in practice. A round-robin
## over all slots had to step over every slot that died this tick (after a mass expiry, hundreds
## per merge).
func merge(dmg: float) -> bool:
	merges += 1
	if count == 0:
		return false
	var j := count - 1 - (_merge_cursor % mini(count, 64))
	_merge_cursor += 1
	for tries in count:
		if dead[j] == 0 and j != merge_exclude:
			damage[j] = minf(damage[j] + dmg, MAX_DAMAGE)
			flags[j] |= F_MERGED
			return true
		j = j - 1 if j > 0 else count - 1
	return false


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
			arc0[w] = arc0[r]
			for k in HIT_MEMORY:
				hits[w * HIT_MEMORY + k] = hits[r * HIT_MEMORY + k]
			hit_next[w] = hit_next[r]
			target[w] = target[r]
			dead[w] = 0
		w += 1
	count = w
	live = w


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
