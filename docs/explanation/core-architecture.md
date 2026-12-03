# The Core in M1: how the synergy engine is built

Why the M1 prototype looks the way it does. The rules are in `docs/spec.md` §5 and §11 and
AGENTS.md; the references are in `docs/reference/` (stats, modules, statuses, item schema, tests).

## One simulation object, no nodes

`CoreSim` (`core/sim.gd`) is the whole room: player, enemies, enemy shots, player projectiles,
statuses, waves and doors, as packed arrays. `step(move, aim)` advances one fixed tick of 1/60 s
in a fixed order (documented at the top of the file). Nothing in it is a Node, nothing renders,
and nothing names a theme. That gives three things at once: the game scene (`game/main.gd`) only
reads the arrays to draw; the fuzzer and the tests run thousands of rooms headless; and a seed
plus an input sequence replays exactly.

## Determinism

Four RNG streams per run (`RngStreams`): layout, loot, combat, visual, each seeded from the
8-character seed and the stream's name. Rooms come from layout, item drops from loot, shot
jitter and status chances from combat, puffs and particles from visual. Fighting differently
draws more combat numbers but never shifts layout or loot (tested). The global RNG is banned by a
test that scans the code. Dictionary iteration, compaction and merging are order-stable, so the
same inputs give the same state hash.

## Projectiles: arrays, a grid, MultiMeshes

`ProjectileManager` keeps up to 600 projectiles in parallel packed arrays (position, velocity,
damage, range left, depth, pierce and bounce counters, last two enemies hit, homing target...).
Dead ones are compacted in order at the end of the tick. Collisions are shape queries against a
uniform 32 px grid of enemies: every projectile is a swept capsule from where it was to where it
is (plus the beam behind a laser), so fast shots do not tunnel; walls and obstacles are
axis-aligned boxes sampled along the move. A 16-unit shot grid marks the cells near a wall or a
shot-blocking obstacle, so a shot in an unmarked cell skips the wall test. Each projectile remembers the last 8 enemies it hit. PhysicsServer2D was not needed: the grid is deterministic, runs headless
without a physics step and costs a few microseconds per projectile.

Rendering (`game/projectile_layer.gd`): one atlas per skin with 16 rotations pre-rendered at
load (style guide §10: scale up, rotate, scale down, nearest neighbour), and one
MultiMeshInstance2D per rotation frame. No custom shader, so it behaves the same on the
Compatibility renderer and on web.

## Rooms and furniture

`RoomLayout` builds a room from the layout stream: the four doors, the furniture of one of the
theme's **room templates** (data, `themes/<id>/rooms.json`; plain or mirrored left-right), a few
desks along the walls and the enemy waves. The Core reads only each template obstacle's rect and
`blocksShots`; what the furniture looks like (`props`) is the view's business
(`game/prop_layer.gd`), so the Core stays theme-agnostic. Every obstacle blocks walking;
`blocksShots: false` (a plant) lets player and enemy shots pass, `true` (desks, copier) is cover
for both sides.

Enemies and the bot walk around the furniture with `RoomLayout.steer()`: straight at the target
when the line is clear for their radius, otherwise one step down a breadth-first flow field on a
24-unit navigation grid (cached per target cell; a pure function of the room, so seeds stay
deterministic). `tests/unit/test_room_templates.gd` keeps every template honest: the player start
and door approaches clear, every free cell reachable, every spawn reachable in 200 generated
rooms.

## The pipeline

Items become a `Build`: the stats, module instances sorted per hook, and the projectile look
(style guide §4.3 priority rule). Every projectile, thrown or spawned, runs the same module lists:
that is what makes "homing + split = homing splinters" and "laser + split = mini-lasers" work
without anyone designing the pair. Spawns go through one function that applies the depth cap
(flat damage beyond depth 3) and the 600 merge. Kills are queued and processed after the
projectile pass, so onKill effects that kill again are a loop, not recursion.

## Performance

GDScript, no GDExtension. Measured on the agent host (shared 4-core LXC): a heavy build at the
600 cap with merging ticks in about 5 ms on average and below 22 ms at worst; ordinary builds
tick in well under a millisecond. Two things made the difference: modules cache their params in
typed fields at build time, and per-tick modules of the same kind fold into one instance (the
fuzzer found a build with 13 wave items and 6 boomerangs that took 25 calls per projectile per
tick before folding).
