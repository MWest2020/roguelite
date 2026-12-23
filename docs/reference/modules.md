# Projectile modules (M1)

Spec §5.1: a projectile is a stack of behaviours. Items add modules to six fixed hooks; every
module acts on every player projectile, including the ones other modules spawn. The registry
with every module's hooks, params, ranges and defaults is `core/modules/registry.gd`; the item
schema and the synergy fuzzer both read it. Tests: `tests/unit/test_pipeline.gd`.

| Module | Hooks | What it does | Params (default) |
|---|---|---|---|
| `extra_shots` | onFire | every shot becomes a fan of 1 + count shots | count 1 (+1/copy), angle 12°, damageMult 0.8 |
| `backshot` | onFire | adds shots fired backwards | count 1 (+1/copy), damageMult 0.75 |
| `laser` | shape | fast beam segment (capsule) that pierces; render mode `laser` | speedMult 2.5, length 40, pierce 2 (+1/copy) |
| `boomerang` | shape | out for half the range, then back to the player; render mode `boomerang` | rangeMult 1.2 |
| `wave` | shape | weaves sideways around its path; render mode `wave` | amplitude 10 px, frequency 2 Hz |
| `homing` | onFlight | steers to the nearest enemy it has not just hit | turnRate 200°/s (+120/copy), radius 150 |
| `accelerate` | onFlight | speeds up to a multiple of its launch speed | rate 1.5/s, maxMult 2.5 |
| `pierce` | onHit | passes through N enemies (Mulder: 3, +3 per copy, issue #5) | count 3 (+3/copy) |
| `bounce` | onHit | bounces off walls and desks, and off enemies when out of pierce | count 2 (+1/copy) |
| `split` | onHit, onExpire | splits into splinters | count 2 (+1/copy), angle 40°, damageMult 0.5 |
| `chain` | onHit | a jump flies to the nearest other enemy in range | count 1 (+1/copy), range 100, damageMult 0.7, speedMult 2.5 |
| `status` | onHit | applies a core status (spec §5.2) with a chance | status, chance 1.0, duration (0 = status default) |
| `knockback` | onHit | pushes the enemy along the shot | force 8 px (+4/copy) |
| `kill_burst` | onKill | the freed enemy sends out a ring of projectiles | count 4 (+2/copy), damageMult 0.5 |
| `explode` | onExpire, onHit, onKill | area damage around the point | radius 32 (+8/copy), damageMult 1.0 |
| `lob` (v0.16) | shape | the shot is thrown: it flies over colleagues, desks and shields and lands on the nearest colleague within `seek` degrees of the aim (else at `rangeMult` x the range, or a wall); landing hits everyone within `landRadius` for `landDamage` x; then its onExpire modules run there (the plan's "onLand"). Only the thrown shot itself, not what it splits into | rangeMult 1, landRadius 28, landDamage 1, seek 25 |
| `zone` (v0.16) | onExpire, onHit, onKill | a zone where the shot ended, hit or freed: `status` on every colleague in `radius` every `every` s for `seconds`; `lure` 1: colleagues with the lure status walk to it (the cake). Counts as a spawn (depth 3), at most 16 (merged above) | radius 50, seconds 3, every 1 |
| `burst` (v0.16) | onFire | every `every`-th volley also fires `count` extra shots in a fan of `angle` (the Print Queue) | every 5, count 4 (+1/copy), angle 40, damageMult 0.6 |

`<param>PerStack` in an item's params adds that much per extra copy of the item.

## Rules the Core enforces (spec §5.4, AGENTS.md rule 7)

- **Recursion depth 3.** A thrown projectile has depth 0; each module spawn adds 1. A spawn that
  would reach depth 4 becomes flat damage on its target (`CoreSim.spawn_child`). Explosions
  from `onKill` count as a spawn too.
- **600 projectiles.** A spawn beyond 600 live projectiles merges into a live one (round-robin,
  never the projectile that is being hit): its damage is added and the target is drawn at 2×.
  With nothing live to merge into, the damage lands as flat damage on the nearest enemy. No
  damage is lost.
- **One hit per enemy per projectile.** Each projectile remembers the last 8 enemies it hit, so
  a piercing shot or a beam lying across a crowd hits each enemy once (a boomerang forgets them
  when it turns).
- **Swept collision, speed ≤ 1800 px/s.** Collision tests the capsule from where the projectile
  was to where it is (plus the beam behind a laser), and walls are sampled every 8 px, so stacked
  speed multipliers (laser, accelerate, chain) cannot tunnel through enemies or desks.
- **Volley cap 64** after each onFire module (extra shots merge into the first ones' damage).
- **Damage per projectile ≤ 1e30**, so merge feedback can never reach infinity.
- **12 s maximum life** per projectile; an event budget of 50 000 damage/kill/reaction/spawn
  events per tick ends a runaway tick (the fuzzer fails a run that reaches it).
- v0.3: past **128 explosions in one tick**, further explosions merge per 32-unit cell (damage
  summed, the largest radius) and go off once at the end of the projectile pass
  (`CoreSim.EXPLODE_CAP`), like the projectile merge at 600. At the 600 cap a **chain** jump lands
  as flat damage on its own target at once instead of trying to spawn.
- v0.3: past **400 enemy hits in one tick** (v0.5: 100, and wall hits and expiries count too), further hits still deal their damage and pierce,
  but skip their onHit modules (`CoreSim.HIT_MODULE_CAP`). Only a storm at the projectile cap
  reaches it; the deep-floor fuzz's worst tick had 1174 hits. v0.5, after a deep fuzz case with 34
  items spent 45-58 ms of the 33 ms CI tick in such a storm: the cap is 100 and also counts wall
  hits and expiries; at the projectile cap a **chain** looks its targets up once per hit enemy and
  tick (from that enemy's position) instead of once per hit; a wet+shock **spread** starts from
  the same enemy at most once per 0.5 s. Locally (a busy host) that case went from 45-80 ms to about 30-40 ms.

## Folding

Several items can carry the same module. Event modules (split, chain, status, kill_burst,
extra_shots, backshot) stay separate instances: two split items split twice. Since v0.3
**explode** folds per hook too: its damage multipliers add up and the largest radius counts, so
five explode items make one explosion with five times the damage instead of five explosions (a
deep-floor fuzz case spent 47 ms of a 33 ms CI tick on 1900 explosions). Per-tick
and per-spawn modules fold into one instance per hook (`ProjModule.absorb`): waves add their
offsets, homing adds turn rates and takes the widest radius, accelerate adds rates, pierce,
bounce and knockback add up, laser takes the fastest speed and longest beam and adds pierce,
boomerang takes the longest out-leg. A build with 13 wave items costs one call per projectile per
tick, and two lasers do not multiply each other's speed.

## Order

Modules run in the order of their item's first pickup, then their order inside the item. On a
hit the Core first deals the damage, then runs the onHit modules, then spends one pierce if no
module kept the projectile (bounce keeps it when it bounces).
