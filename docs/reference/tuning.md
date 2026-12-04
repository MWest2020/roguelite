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
| Wave sizes | `game/main.gd` `WAVES` | 6, then 8 (unchanged; the seed goldens pin them) | same |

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
