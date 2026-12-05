# Tuning: the tempo numbers

What the game's pace is made of, where each number lives, and the measurements behind the last
change. Measure again with the bot after any change to these numbers and add a row below.

## Where the numbers live

| Number | Where | Now | Before 4 Dec 2026 |
|---|---|---|---|
| Player move speed | `core/stats.gd` `MOVE_SPEED_PX` (× stat `moveSpeed`, base 1.0, hard cap 2.0) | 170 units/s | 125 |
| Player fire rate | `core/stats.gd` `BASE.fireRate` (soft cap above 8/s) | 4.0 shots/s | 2.5 |
| Player shot speed | `core/stats.gd` `SHOT_SPEED_PX` (× stat `shotSpeed`) | 300 units/s | 240 |
| Player acceleration and braking | `core/sim.gd` `_move_player` | instant (full speed on the first tick, stop on the first tick) | instant |
| Enemy chase speed | `themes/b_helpdesk/enemies.json` `speed` | De Klant 64, De Stagiair 110, De Projectmanager 54, De Scrum Master 46 units/s | 46, 80, 38, 32 |
| Enemy ranged attacks | `enemies.json` `attacks` | none (every list empty, Mark's mail of 4 Dec 2026) | De Projectmanager and De Scrum Master threw bad tickets |
| Next wave after a wave is cleared | `core/sim.gd` `NEXT_WAVE_DELAY` | 0.35 s | 0.75 s |
| Doors after the last wave | `core/sim.gd` `_update_room` | open on the same tick | same |
| Restart after "system down" | `game/main.gd` `RESTART_SECONDS` | 1.0 s | 2.0 s |
| Walk-cycle frame | `game/main.gd` `WALK_TICKS` | 6 ticks (10 steps/s) | 8 ticks |
| Invulnerability after a hit | `core/sim.gd` `IFRAMES` | 1.0 s (unchanged: a hit must stay readable) | 1.0 s |
| Wave sizes | `game/main.gd` `WAVES` | one wave of 12 (v0.2: "Rooms 1 wave. werkt beter"; the seed goldens pin it) | 6, then 8 |
| Enemy hurtbox (what the player's shots hit) | `enemies.json` `hurtbox` (capsule: `radius`, `up`, `down` around the body centre) | v0.2: radius 18-20 units from 30-36 above to 16 below the centre, about the whole sprite | the body circle (radius 13-16) on the waist |
| Enemy hit points | `enemies.json` `hp` | v0.2: De Klant 18, De Stagiair 9, De Projectmanager 24, De Scrum Master 28 (about +30 %, the bigger hurtboxes land more shots) | 14, 7, 18, 22 |
| Enemy contact reach | `core/sim.gd` `PLAYER_CONTACT` | v0.2: body radius + 10 units (touching the player's sprite hurts) | body radius + 5 (only near the hitbox core) |
| Player hitbox for enemy shots | `core/sim.gd` `PLAYER_RADIUS` (drawn by `game/hitbox_view.gd`) | v0.2: 4 units (a 4x4 game-pixel core) | 2 units (2x2) |
| Enemy hit points per floor and quarter | `floors.json` `scale` (`hp`, `hp_growth`, `growth_from`, `cycle_hp`) | v0.4: `(1 + 0.1 i) x 1.15^(i - 3) x 2.0^quarter` | v0.3: `(1 + 0.1 i) x 1.35^loop` |
| Enemy damage per hit | `floors.json` `scale.cycle_damage` (`CoreSim.damage_mult`) | v0.4: 1 half-heart in quarter 1, 2 in quarter 2, 3 in overtime | always 1 |
| Enemies per wave, speed per quarter | `floors.json` `scale.cycle_wave`, `cycle_speed` | v0.4: +4 enemies (a wave at most 40) and x1.08 speed per quarter | none |
| Diminishing returns on damage and health | `core/stats.gd` `SOFT_KNEES` | v0.4: damage above 7.0 grows with the power 0.55, health above 15 with 0.6 | none |
| Diminishing returns on weapon items | `core/sim.gd` `STACK_FREE`, `STACK_DAMP` | v0.4: every weapon item past the third: x0.92 on every player hit (shots, children, familiars, kill modules, reactions, damage over time: `CoreSim.hit_damage()`) | none |
| Child projectiles (split, chain, bursts) | `core/sim.gd` `CHILD_DAMP` | v0.4: x0.8 per generation on top of the module's own share | x1 |
| Familiar damage | `core/sim.gd` `_update_familiars` | v0.4: each of n dealers x1/sqrt(n) | full each |
| Wet + shock reaction | `core/data/reactions.json`, `core/sim.gd` `SPREAD_REACH`, `SPREAD_COOLDOWN` | v0.4: within 140 units, once per 0.5 s per enemy | every wet enemy in the room, every shocked hit |

The room is 960x540 world units (2 units per game pixel). Acceleration was already instant: the
player has no inertia, so "snappier" needed no change there; enemies also reach full speed at
once. The speed ratio of the fastest enemy to the player stays the same (De Stagiair 64 % of the
player's speed, before and after), so the player can still outrun every enemy.

## Measurements

`godot --headless --path . --script res://tools/tempo_probe.gd` (memory-capped on the shared host,
AGENTS.md): 20 seeds × 120 simulated seconds, Theme B's enemies, the game's wave sizes and room
templates, played by `SimBot` in god mode (so a run never ends), with a new item at every
cleared room as in the game. The bot is not a human, so read the numbers as relative.

| Measure | main before (5f88963) | enemies not shooting, old tempo | **after (this pass)** |
|---|---|---|---|
| Rooms cleared per minute | 1.68 | 1.70 | **2.95** |
| Room start to clear | 30.4 s | 29.3 s | **18.0 s** |
| Clear to through the door | 1.75 s | 1.61 s | **1.18 s** |
| Room start to the first hit (contact; before: also bad tickets) | 8.8 s | 12.9 s | **10.2 s** |
| Hits taken per minute | 8.2 | 3.7 | **2.6** |
| Colleagues freed per minute | 26.2 | 27.1 | **44.0** |
| Player shots per minute | 152 | 153 | **285** |

Reading: rooms go about 1.7 times as fast (18 s instead of 30 s), mostly from the fire rate.
Turning the enemy shots off halved the hits the bot takes (8.2 to 3.7 per minute); the faster
player then dodges the faster enemies a bit better again (2.6). An enemy now closes the distance
sooner, but the first hit comes after about 10 s of a room, so the room stays readable.
If the playtest feels too easy, raise the enemy speeds in `enemies.json` first (data, no code).

**Feel check** (derived numbers, plus the bot run above): crossing the room takes 5.6 s instead
of 7.7 s; a shot crosses it in 3.2 s instead of 4.0 s and reaches the end of its 280-unit range in
0.93 s; at 4 shots per second the gap between two tickets on screen is 75 units (37 game pixels),
so single shots still read as separate objects; the feet step every 6 ticks, so the faster walk
does not slide.

**Tick budget.** The 60-case fuzz slice of `tests/run_tests.gd` after this pass on the agent host
(noisy, `--frame-budget-ms=80`, docs/reference/tests.md): 60 of 60 passed, worst tick 27.8 ms,
mean 2.3 ms (the same slice measured 25-30 ms worst there on 3 Dec). On CI, the reference machine for the
33 ms budget: 60 of 60, worst tick 14.5 ms, mean 1.4 ms (PR #19's run at 2bf8d51; 10-12 ms on 3 Dec). The faster fire rate makes more projectiles per second,
but the 600 cap and the merge (spec §5.4) bound the work per tick as before.

### v0.2 (Mark's playtest of 4 Dec 2026: bigger hitboxes, one wave)

Same probe, 20 seeds x 120 s. With only the hurtboxes and one wave of 9 the bot cleared a room in
4.7 s (10.3 rooms a minute): too easy. One wave of 12 and about 30 % more enemy hit points bring
it back to a short, busy room:

| Measure | before (PR #19) | hurtboxes + one wave of 9 | **v0.2: one wave of 12, hp +30 %** |
|---|---|---|---|
| Rooms cleared per minute | 2.95 | 10.3 | **6.15** |
| Room start to clear | 18.0 s | 4.7 s | **8.5 s** |
| Room start to the first hit | 10.2 s | 4.2 s | **4.3 s** |
| Hits taken per minute | 2.6 | 1.6 | **7.3** |
| Colleagues freed per minute | 44.0 | 94.3 | **76.4** |
| Player shots per minute | 285 | 445 | **343** |

Reading: a room is about half as long as before; the enemies now hurt when they touch the
sprite, so the bot takes more hits (it stands its ground; a human sidesteps). If it is too hard,
lower `PLAYER_CONTACT` (code) or the wave size; if too easy, the enemy hit points (data).

### v0.3 (Mark's playtest to floor 19: "start slow and underpowered, by floor 3 you got a build")

New numbers: `themes/b_helpdesk/levels.json` (the start, the xp curve, the perks) and
`themes/b_helpdesk/floors.json` `scale` (hit points +10 % per floor, speed +2.5 % per floor up to
+30 %, waves +0.75 per floor up to 20, x1.35 per quarter). New probe:
`godot --headless --path . --script res://tools/floor_probe.gd -- --seeds=6 --floors=4 [--no-levels]`:
the bot climbs the game's real floors in god mode (hits are counted, not applied) and takes the
first weapon on offer; it opens no chests, so the passive items are missing and a human's build is
stronger. "Build" is damage x fire rate against the base stats (weapon modules come on top).

| Floor | levels: minutes | level when leaving | build | normal room start to clear | hits taken per minute | invoice | without levels: room clear | hits per minute |
|---|---|---|---|---|---|---|---|---|
| 1 | 2.1 | 5.0 | x0.85 | 17.1 s | 21.0 | € 2,22 | 14.3 s | 13.2 |
| 2 | 2.3 | 9.2 | x1.21 | 13.2 s | 6.6 | € 4,52 | 12.9 s | 6.1 |
| 3 | 2.5 | 12.3 | x1.46 | 9.6 s | 2.6 | € 6,84 | | |
| 4 | 2.6 | 16.3 | x2.01 | 7.9 s | 2.2 | € 10,17 | | |

Reading: floor 1 is slower and rougher than without levels (rooms 17 s instead of 14 s, the bot
takes 21 hits a minute where it took 13: it stands its ground, a human sidesteps), floor 2 is
even, and from floor 3 the levels have made a build: rooms clear in under 10 s although the
enemies have 20-30 % more hit points. A first try with a harsher start (damage x0.7, fire rate
x0.75, speed x0.92) gave 27 hits a minute on floor 1 and rooms of 68 s on the slowest seeds: too
much. If floor 1 feels too hard, raise `start` in levels.json; if the build comes too late,
lower `xp_step` (data, no code).

A run of 8 floors is about 20-25 minutes for the bot at this pace (floors grow from 7 to 16
rooms), inside the spec's 30-45 minutes for a human run with chests, terminals and notes.
