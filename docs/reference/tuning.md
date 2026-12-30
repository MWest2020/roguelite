# Tuning: the tempo numbers

What the game's pace is made of, where each number lives, and the measurements behind the last
change. Measure again with the bot after any change to these numbers and add a row below.

**Since 7 December 2026** (Mark: "kan ik ergens in de repo ... game balance variabelen
aanzetten?") the knobs Mark tweaks himself sit in one file, `themes/b_helpdesk/balance.cfg`, on
top of the numbers below: the player's base stats, damage both ways, hit points and damage per
enemy and per floor, drops, item rarity, the wave size, bosses and debug switches. Its defaults are
the numbers in this table, so a measurement below holds as long as the file has its defaults.
How to use it: `docs/how-to/tweak-and-run.md`.

## Where the numbers live

| Number | Where | Now | Before 4 Dec 2026 |
|---|---|---|---|
| Player move speed | `core/stats.gd` `MOVE_SPEED_PX` (× stat `moveSpeed`, base 1.0, hard cap 2.0) | 170 units/s | 125 |
| Player fire rate | `core/stats.gd` `BASE.fireRate` (soft cap above 8/s) | 4.0 shots/s | 2.5 |
| Player shot speed | `core/stats.gd` `SHOT_SPEED_PX` (× stat `shotSpeed`) | v0.5: 360 units/s (300 from the tempo pass) | 240 |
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
| Enemy hit points per floor and quarter | `floors.json` `scale` (`hp_base`, `hp`, `hp_growth`, `growth_from`, `cycle_hp`) | v0.5: `0.45 x (1 + 0.2 i) x 1.15^(i - 3) x 2.0^quarter` (v0.4: `(1 + 0.1 i) x 1.15^(i - 3) x 2.0^quarter`) | v0.3: `(1 + 0.1 i) x 1.35^loop` |
| Enemy damage per hit | `floors.json` `scale.cycle_damage` (`CoreSim.damage_mult`) | v0.4: 1 half-heart in quarter 1, 2 in quarter 2, 3 in overtime | always 1 |
| Enemies per wave, speed per quarter | `floors.json` `scale.cycle_wave`, `cycle_speed` | v0.4: +4 enemies (a wave at most 40) and x1.08 speed per quarter | none |
| Diminishing returns on damage and health | `core/stats.gd` `SOFT_KNEES` | v0.4: damage above 7.0 grows with the power 0.55, health above 15 with 0.6 | none |
| Diminishing returns on weapon items | `core/sim.gd` `STACK_FREE`, `STACK_DAMP` | v0.4: every weapon item past the third: x0.92 on every player hit (shots, children, familiars, kill modules, reactions, damage over time: `CoreSim.hit_damage()`) | none |
| Child projectiles (split, chain, bursts) | `core/sim.gd` `CHILD_DAMP` | v0.4: x0.8 per generation on top of the module's own share | x1 |
| Familiar damage | `core/sim.gd` `_update_familiars` | v0.4: each of n dealers x1/sqrt(n) | full each |
| Every enemy's hit points | `floors.json` `scale.hp_base` | v0.5: x0.45 | x1 |
| Hit points per floor | `floors.json` `scale.hp` | v0.5: +20 % of the base per floor (`(1 + 0.2 i)`) | +10 % |
| Bosses and boss-type champions per depth | `floors.json` `scale.big_hp` (`CoreSim.big_hp`) | v0.5: they grow with the floor factor to the power 0.85 (a boss on floor 13 has about 63 % of the hit points the floor factor alone would give) | the full floor factor |
| First waves | `floors.json` `scale.wave_base`, `scale.wave` | v0.5: 8 enemies on floor 1, +1 per floor (12 on floor 5, at most 20, +4 per quarter) | 12, +0.75 per floor |
| Floor size | `floors.json` `rooms_growth`, `rooms_wobble`, `rooms_max` | v0.5: 7 + floor ± 1, at most 12 rooms | 7 + 2 x floor, at most 16 |
| The start | `levels.json` `start` | v0.5: damage x0.9, full fire rate | damage x0.8, fire rate x0.85 |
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

### v0.4 (Mark's playtest of v0.3: "overpowered after floor 5 ... tijdens de 2de run one shot je elke room")

`godot --headless --path . --script res://tools/floor_probe.gd -- --seeds=3 --floors=20`. Since
v0.4 the bot opens every chest (`SimBot.open_chests`), so its build gets the passive items and
familiars a human collects (41 items and 12 familiars by floor 10), and the probe reports per
floor: room clear (normal rooms, entry to clear; mean and median), the share of normal rooms
cleared within 2 s of entering (the "one volley" rooms), the boss room, and hits taken per minute
(god mode: counted, not applied). The v0.3 columns are the same probe on main before this pass
(4 seeds; its floors 9-20 were the Helpdesk loop).

**What was found.** In v0.3 a room on floor 8 cleared in 2.2 s, from floor 9 in 1-1.6 s with
69-100 % of the rooms gone within 2 s, and the bot took no hits at all: the run was over at floor
6. Two causes, measured by tagging every point of damage with its source:
- the build outgrew the enemies: damage x fire rate x6 by floor 8 and x24 by floor 20 (items,
  levels, weapon modules multiplying each other, twelve familiars), against hit points that grew
  linearly (x1.7 on floor 8) and x1.35 per loop;
- one reaction: wet + shock spread to every wet enemy in the room on every shocked hit, with the
  player's undamped damage. From floor 9, with a wet and a shock item, it was 84 % of all damage.

**What changed** (the table at the top): hit points `(1 + 0.1 i) x 1.15^(i - 3) x 2^quarter`
(floors 1-4 as before), enemy damage per hit +1 half-heart per quarter, +4 enemies per wave and
x1.08 speed per quarter; soft knees on damage and health; every weapon item past the third x0.92
on player hits; children x0.8 per generation; familiars 1/sqrt(n) each; the spread reaction within
140 units and once per 0.5 s per enemy.

| Floor | quarter | v0.3: room clear | v0.3: under 2 s | v0.3: hits/min | **v0.4: minutes** | **level** | **build** | **room clear (median)** | **under 2 s** | **boss** | **hits/min** | **damage per hit** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 17.7 s | 0 % | 20.8 | 2.2 | 5.0 | x0.85 | 17.5 s (18.0 s) | 0 % | 17.1 s | 21.7 | ½ heart |
| 2 | 1 | 15.8 s | 0 % | 7.2 | 2.6 | 9.0 | x1.31 | 14.8 s (13.4 s) | 0 % | 17.9 s | 6.8 | ½ heart |
| 3 | 1 | 10.3 s | 0 % | 2.7 | 2.8 | 12.0 | x1.74 | 12.7 s (11.0 s) | 0 % | 11.5 s | 3.1 | ½ heart |
| 4 | 1 | 6.8 s | 0 % | 2.2 | 2.5 | 15.7 | x2.13 | 8.0 s (7.7 s) | 0 % | 11.8 s | 2.4 | ½ heart |
| 5 | 1 | 5.3 s | 2 % | 1.3 | 3.0 | 20.0 | x2.55 | 8.6 s (7.9 s) | 0 % | 7.8 s | 2.7 | ½ heart |
| 6 | 1 | 4.0 s | 4 % | 0.0 | 2.7 | 22.7 | x2.87 | 6.7 s (6.8 s) | 0 % | 6.1 s | 0.4 | ½ heart |
| 7 | 1 | 3.0 s | 17 % | 0.3 | 2.6 | 26.0 | x3.35 | 6.9 s (6.2 s) | 0 % | 5.8 s | 1.7 | ½ heart |
| 8 | 1 | 2.2 s | 44 % | 0.0 | 2.4 | 29.7 | x3.85 | 5.3 s (4.6 s) | 0 % | 20.0 s | 3.1 | ½ heart |
| 9 | 2 | 1.6 s | 69 % | 0.0 | 2.4 | 32.3 | x4.73 | 7.9 s (7.5 s) | 3 % | 6.6 s | 4.6 | 1 heart |
| 10 | 2 | 1.4 s | 85 % | 0.0 | 2.2 | 34.7 | x4.97 | 6.7 s (5.7 s) | 3 % | 4.7 s | 4.4 | 1 heart |
| 11 | 2 | 1.3 s | 94 % | 0.0 | 1.9 | 38.3 | x5.56 | 5.0 s (4.4 s) | 6 % | 3.7 s | 10.5 | 1 heart |
| 12 | 2 | 1.2 s | 96 % | 0.0 | 1.7 | 40.3 | x6.02 | 4.5 s (3.6 s) | 8 % | 11.4 s | 11.1 | 1 heart |
| 13 | 2 | 1.1 s | 94 % | 0.0 | 2.2 | 43.3 | x6.58 | 5.9 s (5.4 s) | 6 % | 14.2 s | 14.0 | 1 heart |
| 14 | 2 | 1.3 s | 90 % | 0.0 | 2.3 | 46.7 | x7.49 | 7.0 s (6.2 s) | 0 % | 4.3 s | 12.7 | 1 heart |
| 15 | overtime 1 | 1.3 s | 96 % | 0.0 | 3.1 | 48.7 | x7.80 | 12.1 s (8.0 s) | 4 % | 26.8 s | 15.4 | 1½ heart |
| 16 | overtime 1 | 1.1 s | 96 % | 0.0 | 4.5 | 51.7 | x8.72 | 11.8 s (7.3 s) | 3 % | 83.7 s | 12.0 | 1½ heart |
| 17 | overtime 1 | 0.9 s | 100 % | 0.0 | 3.9 | 54.3 | x9.66 | 10.5 s (9.5 s) | 0 % | 57.6 s | 13.1 | 1½ heart |
| 18 | overtime 2 | 1.0 s | 100 % | 0.0 | 5.1 | 56.7 | x10.17 | 16.1 s (11.6 s) | 3 % | 86.5 s | 21.3 | 2 heart |
| 19 | overtime 2 | 0.9 s | 100 % | 0.0 | 5.2 | 58.3 | x10.98 | 18.1 s (15.3 s) | 0 % | 92.9 s | 22.5 | 2 heart |
| 20 | overtime 2 | 0.9 s | 100 % | 0.0 | 5.2 | 61.0 | x12.19 | 19.0 s (15.1 s) | 0 % | 53.3 s | 24.9 | 2 heart |

Reading:
- **Floors 1-4 are unchanged** within the noise (the curve only starts on floor 4).
- **After floor 5 no room dies in one volley in quarter 1** (0 % under 2 s, was 2-44 %): rooms
  take 5-9 s on floors 5-8 while the build still roughly doubles (x2.55 to x3.85): a strong build
  still clears a room clearly faster than on floor 2, and the boss of floor 8 (C.T.H.U.L.H.U.,
  with the invoice) takes 20 s.
- **Quarter 2 is clearly harder than quarter 1**: rooms 4.5-8 s with a much stronger build, and the
  bot is hit 4-14 times a minute (quarter 1 after floor 3: 0.4-3) for a whole heart per hit
  instead of half a heart: about 6-8 times the damage taken per minute. 0-8 % of the rooms still
  go within 2 s (v0.3 at the same depth: 69-96 %); not traced room by room yet, most likely small
  groups (an elite pair of Greats at a third of their hit points, a notification swarm) caught by
  a chain of exploding computers. An open point for the next pass.
- **Overtime** (15+) is the endurance test: rooms 10-19 s, bosses up to 1.5 minutes, 12-25 hits a
  minute at 1½-2 hearts. The bot in god mode gets through; a human with the same build would not
  for long, which is the point of overtime.
- A run of 14 floors is about 33 minutes for the bot (2.2-3 minutes a floor), a human longer.

If quarter 2 feels too hard, lower `cycle_damage` to 0 first (enemy hits back to half a heart);
if rooms there feel too quick, raise `cycle_hp` (data, no code). If a strong build feels weak,
raise `STACK_DAMP` towards 1 or the damage knee in `SOFT_KNEES` (code).

### v0.5 (Mark's playtest of v0.4: "een room met enemies in 5 seconden klaar ... een champion (zoals de duo's) in een max 20 seconden en een baas max 30 ... Over run in een gameplay: 20-40 minuten")

The bot aims perfectly and never stops shooting, so its v0.4 numbers (bosses in 4-14 s) said
nothing about what Mark felt (bosses and duos "veel te HP-rich" from floor 10). v0.5 adds a rough
human model to the probe (`--human`, `SimBot.human`: a quarter of the time aimed one 45-degree
step off, 15 % of the time not shooting; a fixed hash of the tick, so still replayable) and a
champion column (the elite rooms: the Greats' duos, the managers, the new groups). The targets are
read with it. A real player is slower still (dodging, reading, shopping), so the bot should be at
or under the targets, not on them.

`godot --headless --path . --script res://tools/floor_probe.gd -- --seeds=3 --floors=14 --human`
(and `--no-chests` for a weak build: no passive items, no familiars).

| Floor | v0.4 (human model): room | champion (max) | boss | **v0.5: minutes** | **build** | **room (median)** | **champion (max)** | **boss** | hits/min | weak build (no chests): room | champion (max) | boss |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 19.8 s | - | 19.5 s | 1.3 | x1.24 | 7.7 s (7.8 s) | - | 11.0 s | 2.5 | 7.8 s | - | 11.4 s |
| 2 | 17.0 s | - | 19.1 s | 1.9 | x1.40 | 10.3 s (10.2 s) | 9.6 s (9.6 s) | 10.7 s | 2.9 | 10.4 s | 8.7 s (8.7 s) | 10.1 s |
| 3 | 12.9 s | 7.9 s (7.9 s) | 15.1 s | 1.8 | x1.58 | 9.2 s (7.7 s) | 6.5 s (7.5 s) | 8.7 s | 1.9 | 8.7 s | 5.9 s (6.6 s) | 8.6 s |
| 4 | 11.3 s | 7.9 s (15.5 s) | 13.8 s | 1.6 | x1.98 | 5.9 s (5.8 s) | - | 6.0 s | 0.4 | 6.4 s | - | 7.6 s |
| 5 | 8.8 s | 8.2 s (22.6 s) | 7.9 s | 1.2 | x2.20 | 5.2 s (5.1 s) | 4.2 s (6.3 s) | 5.1 s | 1.1 | 5.9 s | 4.6 s (7.5 s) | 5.9 s |
| 6 | 6.5 s | 7.5 s (11.4 s) | 8.3 s | 1.7 | x2.79 | 4.9 s (4.6 s) | 5.3 s (8.2 s) | 4.5 s | 0.8 | 5.1 s | 6.2 s (10.5 s) | 6.5 s |
| 7 | 6.0 s | 8.1 s (9.9 s) | 7.9 s | 1.5 | x3.46 | 4.4 s (4.3 s) | 4.5 s (7.5 s) | 6.0 s | 1.8 | 4.7 s | 5.2 s (11.2 s) | 6.2 s |
| 8 | 5.6 s | 6.4 s (10.2 s) | 23.0 s | 1.2 | x4.08 | 4.0 s (3.8 s) | 5.0 s (8.3 s) | 4.0 s | 0.3 | 4.2 s | 5.5 s (8.0 s) | 5.2 s |
| 9 | 6.4 s | 12.1 s (22.2 s) | 6.2 s | 1.4 | x4.71 | 4.6 s (4.5 s) | 4.2 s (6.2 s) | 2.9 s | 6.6 | 5.6 s | 6.0 s (10.4 s) | 3.1 s |
| 10 | 5.2 s | 6.9 s (16.9 s) | 5.8 s | 1.2 | x4.90 | 4.0 s (3.9 s) | 3.6 s (5.3 s) | 3.1 s | 6.0 | 4.8 s | 3.8 s (5.1 s) | 3.6 s |
| 11 | 5.5 s | 5.6 s (13.3 s) | 4.6 s | 1.1 | x5.66 | 3.3 s (3.4 s) | 5.3 s (14.9 s) | 2.9 s | 7.4 | 4.9 s | 4.8 s (9.0 s) | 3.6 s |
| 12 | 5.1 s | 6.7 s (15.8 s) | 19.5 s | 1.4 | x6.23 | 3.6 s (3.2 s) | 7.0 s (25.1 s) | 6.0 s | 11.8 | 5.6 s | 6.9 s (10.4 s) | 7.4 s |
| 13 | 5.3 s | 6.5 s (12.8 s) | 46.9 s | 1.5 | x6.35 | 4.8 s (4.7 s) | 8.1 s (22.3 s) | 6.6 s | 8.9 | 6.0 s | 7.2 s (18.1 s) | 8.0 s |
| 14 | 5.7 s | 8.8 s (28.6 s) | 6.1 s | 1.6 | x7.42 | 4.7 s (4.2 s) | 5.7 s (12.4 s) | 3.2 s | 11.3 | 4.6 s | 9.7 s (44.9 s) | 2.6 s |
| **run** | 36.0 min | | | **20.4 min** | | | | | | 24.4 min | | |

Reading:
- **Rooms**: about 5 s from floor 4 on (4-5 s), 8-10 s on floors 1-3 where the build is still
  small (v0.4 with the same human model: 20 s on floor 1, 17 s on floor 2). The first waves are
  smaller (8 enemies on floor 1) and every enemy has less than half its hit points, growing faster
  per floor, so the deep floors keep a room at about 4-5 s with a strong build.
- **Champions** (elite rooms, the duos): 4-8 s on average with a full build, at most 25 s (a duo
  of Greats on floor 12); with the weak build 4-10 s, at most 18 s for the duos, but one all-hands
  swarm on floor 14 took 45 s: the ordinary elite swarms of quarter 2 (14 colleagues at 1.6x) are
  lightened in the content PR. v0.4 with the same model: up to 29 s with a full build.
- **Bosses**: 3-11 s with a full build, 3-11 s with the weak one (v0.4 human model: 6-47 s,
  floor 13's Great 47 s). Read against Mark's "max 30 s" with a margin: he was far slower than
  the v0.4 bot. Floor 14's 2 s (three Greats at once) looks too quick for what it is and is an
  open point: the probe may be counting the fight from the wrong moment; checked by hand next.
- **A run of 14 floors** is about 20 minutes for the bot (v0.4: 36 minutes with the human model,
  33 for the plain bot): floors have 7 + floor ± 1 rooms (at most 12) instead of 7 + 2 x floor (at
  most 16), and the rooms are quicker. With chests, notes, the canteen and the NPCs a person
  should land in Mark's 20-40 minutes.

If bosses feel too quick, raise `big_hp` towards 1 (data); if early rooms still drag, lower
`wave_base` or raise `levels.json` `start`; if late rooms are too quick, raise `scale.hp`.

#### v0.5 with the new roles, bosses and quirks (the content PR)

The same probe after the content of v0.5: five new roles and the C-suite in the pools, the floor
quirks (faster colleagues on the open floor, slower ones on customer service, longer range above
the clouds ...) and the ordinary champion swarms of quarter 2 at 0.7 of their factor (one all-hands
room took 45 s for the weak build before).

| Floor | room (median) | champion (max) | boss | weak build: room | champion (max) | boss |
|---|---|---|---|---|---|---|
| 1 | 7.6 s (7.9 s) | - | 11.2 s | 7.8 s | - | 11.2 s |
| 2 | 10.3 s (10.5 s) | - | 9.2 s | 10.6 s | - | 9.1 s |
| 3 | 9.0 s (8.3 s) | 7.6 s (8.3 s) | 7.3 s | 9.1 s | 8.0 s (9.6 s) | 8.6 s |
| 4 | 6.4 s (6.8 s) | 4.5 s (6.2 s) | 6.2 s | 7.0 s | 5.0 s (6.4 s) | 7.9 s |
| 5 | 6.2 s (6.2 s) | 7.8 s (10.4 s) | 7.4 s | 6.8 s | 8.6 s (12.4 s) | 8.1 s |
| 6 | 6.0 s (6.3 s) | 5.2 s (7.0 s) | 5.4 s | 6.4 s | 6.7 s (9.2 s) | 7.7 s |
| 7 | 6.3 s (6.2 s) | 5.0 s (6.7 s) | 4.7 s | 6.7 s | 5.4 s (8.3 s) | 5.9 s |
| 8 | 4.1 s (4.1 s) | 5.0 s (8.1 s) | 4.6 s | 4.6 s | 5.5 s (8.0 s) | 5.2 s |
| 9 | 6.0 s (4.4 s) | 4.0 s (6.6 s) | 3.2 s | 6.4 s | 6.1 s (17.3 s) | 3.5 s |
| 10 | 4.1 s (3.9 s) | 5.2 s (7.7 s) | 3.4 s | 4.5 s | 4.8 s (8.8 s) | 3.8 s |
| 11 | 4.2 s (4.0 s) | 3.8 s (5.8 s) | 3.5 s | 5.1 s | 4.2 s (6.6 s) | 3.8 s |
| 12 | 5.8 s (4.5 s) | 5.8 s (8.2 s) | 7.8 s | 5.5 s | 7.1 s (9.5 s) | 8.8 s |
| 13 | 5.1 s (5.4 s) | 5.7 s (8.1 s) | 7.0 s | 6.4 s | 6.3 s (9.2 s) | 8.6 s |
| 14 | 4.9 s (5.0 s) | 4.1 s (6.1 s) | 4.3 s | 7.1 s | 5.1 s (9.6 s) | 4.4 s |
| **run** | **20.2 min** | | | 23.1 min | | |

Rooms 4-7 s from floor 4 (floors 1-3: 8-11 s), champions 4-9 s on average and at most 17 s even
for the weak build, bosses 3-11 s, a run 20-23 minutes for the bot. Inside Mark's targets with room
for a slower human.

### v0.6: difficulty against an Isaac-like curve (Mark's mail of 10 Dec 2026: "de difficulty moet overeenkomen met The Binding of Isaac. Kun je überhaupt playtesten?")

Until v0.5 every probe ran in god mode, so it measured pace, not danger. v0.6 adds
`tools/survival_probe.gd`: the bot plays for real (a run ends when uptime hits zero) with the
human aim model and chests, walks over hearts and firewalls when hurt, and reports per floor the
survival, hits and half-hearts lost per normal room, per champion room and per boss, the share of
max uptime a boss fight costs, the boss time, and the deaths by cause (who landed the last hit).

`godot --headless --path . --script res://tools/survival_probe.gd -- --seeds=12 --first=K --human --json=PATH`,
four processes of 12 seeds (48 seeds, the same seeds for every column), merged.

**The target curve.** Isaac's structure as public knowledge (concepts only): you start with three
hearts; hits cost half a heart in the first three chapters (floors 1-6) and a whole heart from the
fourth (floor 7 on); a new player clears floor 1 almost always; the first boss costs a new player
about one or two of the three hearts; the danger rises chapter by chapter, with the middle floors
and the floor-6 boss as the usual first walls; finishing the whole climb is an achievement, not the
norm; a full run takes 30-45 minutes for a person. For our bot, which aims better than a new
player but never dodges on purpose, never buys and never uses its active item:

| Measure | Isaac-like target for the bot | v0.5 (balance.cfg all 1.0) | **v0.6** |
|---|---|---|---|
| Floor 1 cleared | 95-100 % | 100 % | **100 %** |
| Floor 2 cleared | 90-100 % | 98 % | **98 %** |
| Floors 3-6, survival per floor | 92-97 % (rising pressure) | 100 % each | **95-100 %** |
| Still alive after floor 6 | 75-90 % | 98 % | **88 %** |
| Still alive after floor 8 (end of quarter 1) | 60-75 % | 96 % | **71 %** |
| Quarter 2, survival per floor | 75-90 %, falling | 87, 72, 69, 30, 0 % | **97, 100, 82, 78, 81, 65 %** |
| Whole run (14 floors) finished | 15-30 % | 0 of 48 | **11 of 48 (23 %)** |
| Half-hearts lost per normal room, floor 1 / floors 3-6 / quarter 2 | 0.3 / 0.2-0.4 / 1-2 | 0.25 / 0.05-0.16 / 1.4-2.8 | **0.25 / 0.13-0.32 / 0.7-1.9** |
| Max uptime one boss fight costs, floor 1-2 / 3-8 | 20-35 % / 10-25 % | 28-19 % / 2-8 % | **28-19 % / 5-18 %** |
| Boss fight (bot) | at most 30 s (Mark, v0.5) | 3-16 s | **3-17 s** |
| Deaths: normal / champion / boss rooms | bosses a real share | 28 / 11 / 9 | **13 / 12 / 12** |
| Minutes on floors 1-14 for the bot | a person 30-45 | (nobody finished) | **22** |

What changed (balance.cfg only; the code defaults and the tests are untouched):
- `[floor_hp]`: floors 3-8 at 1.2, 1.25, 1.3, 1.35, 1.35, 1.35 (the middle was a walk: rooms
  cost 0.05-0.16 half-hearts and a boss 2-8 % of uptime); quarter 2 at 0.85, floors 13-14 at 0.75.
- `[floor_damage]`: floors 5-6 at 1.5 (a hit costs three quarters of a heart), floors 7-8 at 2.0
  (a whole heart, Isaac's rule from floor 7); quarter 2 at 0.75 (its `cycle_damage` doubled every
  hit to a heart; with the bigger and faster waves of quarter 2 that made floor 9 a wall: 0 of 48
  finished, deaths piling up on floors 10-13).

Two variants measured on the way (24 seeds each): the middle harder plus quarter 2 at hit points
0.8 finished 1 of 24; plus quarter 2 at damage 0.75 instead finished 2 of 24. Both together, with
floors 13-14 lighter, gave the table above.

Deaths by cause (v0.6, 37 deaths): De Consultant 7, De Ambitieuze Trainee 3, C.T.H.U.L.H.U. 3,
De Diepzeedirecteur 3, then 1-2 each spread over 15 others. The printers took 3 (two De Printer, one
De Grote Printer): 'Scale issue' is rare, as an achievement should be.

**What the bot can and cannot tell.** It measures whether the numbers rise in the right shape:
survival per floor, damage per room, boss share and time, who kills. It cannot tell whether a hit
felt fair, whether a death felt earned, whether a room reads well, or whether a floor drags; it
also plays differently from a person (perfect tracking with a scripted miss rate, no deliberate
dodging, no canteen, no active item). Read the bot as a lower bound for a careful player on
damage taken and an upper bound on speed. The feel needs Mark's own playtest; if quarter 2 feels
too hard, raise its `[floor_damage]` lines towards 0.5, if the middle feels too easy, raise floors
3-6 in `[floor_hp]`.

### v0.7: faster and harder from floor 2 (Mark's playtest of v0.6, 11 Dec 2026: "tempo ligt nog te laag. eerste floor was goed, vanaf floor 2 in principe overpowered")

Same probe and the same 48 seeds as the v0.6 column (`tools/survival_probe.gd -- --seeds=16 --first=0/16/32 --human`, three processes, merged; the v0.6 column is main at 3548af9 measured on these seeds, so it differs a little from the 48 seeds of the v0.6 section).

New knobs, all per floor in `balance.cfg` with code defaults of 1.0 (the tests and goldens play the v0.6 game): `[floor_speed]` (enemy walking speed), `[floor_shot_speed]`, `[floor_fire_rate]` (shots and boss summons), `[floor_wave]` (colleagues per room), `[floor_heal]` (the chance a cleared room leaves an uptime; capped by what firewalls and chests leave), and `[items] stack_free` / `stack_damp` (weapon stacking, unchanged). Set for v0.7:

| Floor | 1 | 2 | 3 | 4 | 5 | 6 | 7-8 | 9-11 | 12-14 |
|---|---|---|---|---|---|---|---|---|---|
| enemy speed | 1.0 | 1.1 | 1.12 | 1.15 | 1.18 | 1.2 | 1.18 | 1.05 | 1.0 |
| shot speed | 1.0 | 1.2 | 1.2 | 1.2 | 1.2 | 1.2 | 1.2 | 1.05 | 1.0 |
| fire rate | 1.0 | 1.15 | 1.15 | 1.15 | 1.15 | 1.15 | 1.15 | 1.0 | 1.0 |
| wave size | 1.0 | 1.05 | 1.15 | 1.15 | 1.15 | 1.15 | 1.15 | 1.0 | 1.0 |
| hearts from rooms | 1.0 | 0.7 | 0.7 | 0.7 | 0.7 | 0.7 | 0.7 | 1.0 | 1.0 |
| hit points (`[floor_hp]`, v0.6 in brackets) | 1.0 | 1.0 | 1.2 | 1.25 | 1.35 (1.3) | 1.4 (1.35) | 1.35 | 0.85 | 0.85, 0.75, 0.75 |

On top of that, from floor 2 a normal room has a 30 % chance of a room event (floors.json `events`: faster colleagues, more of them, the sprinklers, or a bigger pay-out), and the five movement items join the chest and shop pools (the bot picks them up like any item; it never uses an active item).

| Floor | v0.6: survive | v0.6: alive after | **v0.7: survive** | **v0.7: alive after** | v0.6: half-hearts per room | **v0.7** | v0.6: room clear | **v0.7** | v0.6: boss share | **v0.7** |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 % | 100 % | **100 %** | **100 %** | 0.25 | **0.25** | 7.5 s | **7.5 s** | 28 % | **27 %** |
| 2 | 100 % | 100 % | **94 %** | **94 %** | 0.46 | **0.57** | 9.6 s | **9.9 s** | 15 % | **23 %** |
| 3 | 96 % | 96 % | **96 %** | **90 %** | 0.38 | **0.71** | 8.5 s | **9.4 s** | 12 % | **12 %** |
| 4 | 100 % | 96 % | **98 %** | **88 %** | 0.29 | **0.41** | 7.9 s | **7.9 s** | 7 % | **10 %** |
| 5 | 91 % | 88 % | **93 %** | **81 %** | 0.29 | **0.35** | 7.5 s | **7.6 s** | 10 % | **7 %** |
| 6 | 100 % | 88 % | **95 %** | **77 %** | 0.16 | **0.27** | 7.6 s | **7.7 s** | 7 % | **5 %** |
| 7 | 88 % | 77 % | **86 %** | **67 %** | 0.43 | **0.57** | 7.6 s | **7.2 s** | 13 % | **16 %** |
| 8 | 89 % | 69 % | **91 %** | **60 %** | 0.23 | **0.32** | 5.7 s | **5.3 s** | 18 % | **20 %** |
| 9 | 97 % | 67 % | **97 %** | **58 %** | 0.76 | **0.82** | 5.8 s | **5.9 s** | 5 % | **3 %** |
| 10 | 100 % | 67 % | **96 %** | **56 %** | 1.03 | **0.86** | 5.3 s | **5.0 s** | 3 % | **4 %** |
| 11 | 81 % | 54 % | **89 %** | **50 %** | 1.55 | **1.35** | 4.5 s | **4.1 s** | 1 % | **2 %** |
| 12 | 81 % | 44 % | **83 %** | **42 %** | 1.80 | **1.81** | 4.8 s | **5.0 s** | 20 % | **21 %** |
| 13 | 57 % | 25 % | **60 %** | **25 %** | 1.75 | **2.00** | 4.8 s | **4.6 s** | 18 % | **21 %** |
| 14 | 75 % | 19 % | **67 %** | **17 %** | 1.99 | **1.94** | 5.1 s | **4.5 s** | 17 % | **18 %** |

| Measure | target (brief) | v0.6 | **v0.7** |
|---|---|---|---|
| Floor 1 | as it was | 100 %, rooms 7.5 s | **100 %, rooms 7.5 s** (identical) |
| Alive after floor 8 | about 55-65 % | 69 % | **60 %** |
| Floors 2-8, deaths | steeper than v0.6 | 15 | **19** (floor 2: 0 to 3) |
| Whole run (14 floors) finished | (v0.6 target 15-30 %) | 9 of 48 (19 %) | **8 of 48 (17 %)** |
| Minutes for the bot (median run) | | 18.3 | **18.0** |

Reading:
- **Floor 2 is no longer a walk**: 3 of 48 runs end there (v0.6: none), the bot loses 0.57 half-hearts per room (0.46) and a room takes 9.9 s instead of 9.6 s although the build is the same: the colleagues come faster and there are more of them, so the pressure is up without dragging.
- **The middle (3-8) is steeper**: survival per floor 86-98 % where v0.6 had 88-100 %, and every floor costs something (no 100 % floor between 2 and 8). The boss of floor 8 is the wall it should be (20 % of uptime).
- **Quarter 2** is kept close to v0.6 (its tempo knobs at 1.0-1.05): with the first measurement (t1: quarter 2 also x1.08 speed and x1.1 shots) floor 12 became a wall (36 % survival) and only 8 % finished.
- Measured on the way (48 seeds each): t1 (floor 2 also +10 % hit points) floor 2 at 88 %, alive after 8 56 %; t2 (floor 2 softer) 65 %; t3 (floors 5-6 at 1.4/1.45 hit points) 54 %; t4 (between) 60 % but quarter 2 with less damage finished 31 %; v0.7 (t5) puts quarter 2's damage back to v0.6.

What the bot cannot tell is in the v0.6 section; it also never steers a slide or uses the deploy juice and the shopping cart, so the movement items count here only as speed and ramming.

### v0.9: spawners from floor 4 (Mark's answers of 14 Dec 2026, #61: "Moet nog moeilijker, kamers vaak minder enemies, meer champignons die enemies spawnen vanaf floor 4")

Same probe and the same 48 seeds as v0.7 (`tools/survival_probe.gd -- --seeds=16 --first=0/16/32 --human`, three processes, merged). Before: main at b05869b (v0.8.1; identical to the v0.7 column: v0.8 changed no balance). After: v0.9 with floors.json `spawners` (`docs/reference/floors.md`, v0.9): from floor 4 a share of the ordinary rooms keeps 60 % of its colleagues and gets one or two De Zwam spawners; balance.cfg is unchanged.

| Band | 4 Marketing | 5 Service | 6 Server | 7 Board | 8 Cloud | 9-10 | 11-14 |
|---|---|---|---|---|---|---|---|
| spawner rooms (chance per ordinary room) | 35 % | 40 % | 40 % | 45 % | 45 % | 40 % | 45 % |
| spawners per room | 1 | 1-2 | 1-2 | 1-2 | 1-2 | 1-2 | 1-2 |

| Floor | before: survive | before: alive after | **after: survive** | **after: alive after** | before: ½-hearts per room | **after** | before: room clear | **after** |
|---|---|---|---|---|---|---|---|---|
| 1 | 100 % | 100 % | **100 %** | **100 %** | 0.25 | **0.25** | 7.5 s | **7.5 s** |
| 2 | 94 % | 94 % | **94 %** | **94 %** | 0.57 | **0.57** | 9.9 s | **9.9 s** |
| 3 | 96 % | 90 % | **96 %** | **90 %** | 0.71 | **0.71** | 9.4 s | **9.4 s** |
| 4 | 98 % | 88 % | **98 %** | **88 %** | 0.41 | **0.34** | 7.9 s | **8.7 s** |
| 5 | 93 % | 81 % | **90 %** | **79 %** | 0.35 | **0.42** | 7.6 s | **9.2 s** |
| 6 | 95 % | 77 % | **100 %** | **79 %** | 0.27 | **0.19** | 7.7 s | **9.4 s** |
| 7 | 86 % | 67 % | **84 %** | **67 %** | 0.57 | **0.37** | 7.2 s | **8.1 s** |
| 8 | 91 % | 60 % | **81 %** | **54 %** | 0.32 | **0.21** | 5.3 s | **6.6 s** |
| 9 | 97 % | 58 % | **100 %** | **54 %** | 0.82 | **0.71** | 5.9 s | **7.2 s** |
| 10 | 96 % | 56 % | **96 %** | **52 %** | 0.86 | **1.24** | 5.0 s | **5.7 s** |
| 11 | 89 % | 50 % | **80 %** | **42 %** | 1.35 | **1.60** | 4.1 s | **5.3 s** |
| 12 | 83 % | 42 % | **75 %** | **31 %** | 1.81 | **1.89** | 5.0 s | **5.7 s** |
| 13 | 60 % | 25 % | **60 %** | **19 %** | 2.00 | **1.78** | 4.6 s | **4.9 s** |
| 14 | 67 % | 17 % | **33 %** | **6 %** | 1.94 | **2.12** | 4.5 s | **4.7 s** |

| Measure | before | **after** |
|---|---|---|
| Floors 1-3 | as they were | **identical** (no spawners; same rooms, same numbers) |
| Alive after floor 8 | 60 % | **54 %** |
| Whole run (14 floors) finished | 8 of 48 (17 %) | **3 of 48 (6 %)** |
| Deaths: normal / champion / boss rooms | 14 / 9 / 17 | **18 / 12 / 15** |
| Minutes for the bot (median run) | 18.0 | **18.2** |

Measured before agy's review moved a second spawner in a room at least 80 units from the first (two on one spot were one body with twice the calls); that only changes where the second fungus stands.

Reading: rooms from floor 4 take 1-2 s longer (the fungus keeps calling until it is freed) and the deaths move from the bosses to the ordinary and champion rooms, the pressure Mark asked for. Per room the bot loses about the same or less on floors 6-9 (fewer colleagues at once), more on 10-14. The second quarter is now steep: 6 % finish. If that is too hard in Mark's playtest, lower `spawners.chance` of the bands 12-14 (orbit, deep, conclave) in floors.json, or set their `count` to [1, 1].

### v0.10: boss moves from floor 2, mutations, floor 4's own colleagues (Mark's mail of 14 Dec 2026)

Same probe and the same 48 seeds as v0.9 (`tools/survival_probe.gd -- --seeds=16 --first=0/16/32 --human`, three processes, merged). Before: main at 8b16687 (v0.9.1, measured again: from floor 5 on a little different from the v0.9 "after" column, which was measured before the review moved a second spawner away from the first). After: v0.10 as merged. Besides the ½-hearts per room the table now shows the bosses (½-hearts lost per boss fight and its length), because the moves are the point.

| Floor | before: survive | before: alive after | **after: survive** | **after: alive after** | before: ½-hearts per room | **after** | before: ½-hearts per boss | **after** | before: boss fight | **after** |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 % | 100 % | **100 %** | **100 %** | 0.25 | **0.25** | 1.88 | **1.85** | 10.3 s | **10.2 s** |
| 2 | 94 % | 94 % | **90 %** | **90 %** | 0.57 | **0.56** | 1.84 | **1.74** | 8.4 s | **8.6 s** |
| 3 | 96 % | 90 % | **98 %** | **88 %** | 0.71 | **0.58** | 1.26 | **1.24** | 10.0 s | **10.8 s** |
| 4 | 98 % | 88 % | **95 %** | **83 %** | 0.34 | **0.50** | 1.17 | **1.07** | 9.7 s | **10.3 s** |
| 5 | 90 % | 79 % | **92 %** | **77 %** | 0.42 | **0.42** | 0.91 | **1.01** | 9.6 s | **10.7 s** |
| 6 | 100 % | 79 % | **100 %** | **77 %** | 0.18 | **0.31** | 1.18 | **1.82** | 9.4 s | **10.8 s** |
| 7 | 84 % | 67 % | **76 %** | **58 %** | 0.32 | **0.56** | 3.25 | **2.00** | 10.7 s | **10.7 s** |
| 8 | 84 % | 56 % | **86 %** | **50 %** | 0.14 | **0.26** | 2.44 | **3.50** | 21.9 s | **23.2 s** |
| 9 | 100 % | 56 % | **96 %** | **48 %** | 0.62 | **0.68** | 0.72 | **1.11** | 7.0 s | **10.5 s** |
| 10 | 93 % | 52 % | **87 %** | **42 %** | 1.22 | **0.96** | 0.84 | **0.82** | 4.9 s | **6.5 s** |
| 11 | 96 % | 50 % | **90 %** | **38 %** | 1.41 | **1.09** | 0.44 | **0.75** | 3.2 s | **7.3 s** |
| 12 | 67 % | 33 % | **94 %** | **35 %** | 1.84 | **1.29** | 4.69 | **3.71** | 6.6 s | **15.0 s** |
| 13 | 62 % | 21 % | **71 %** | **25 %** | 1.65 | **1.58** | 4.20 | **2.00** | 6.7 s | **4.8 s** |
| 14 | 30 % | 6 % | **100 %** | **25 %** | 2.47 | **1.75** | 3.00 | **2.88** | 3.4 s | **3.1 s** |

| Measure | before | **after** |
|---|---|---|
| Alive after floor 8 | 56 % | **50 %** |
| Whole run (14 floors) finished | 3 of 48 | **12 of 48** |
| Deaths: normal / champion / boss rooms | 18 / 10 / 17 | **18 / 6 / 12** |
| Minutes for the bot (median run) | 18.5 | **15.8** |

What moved it, measured on the way (48 seeds each):

| Version | Finished | Alive after floor 8 |
|---|---|---|
| v0.9.1 (before) | 3 of 48 | 56 % |
| v0.10, first mutation numbers (+25 % damage, homing, side shots, a transformation with +35 % damage and jumping hits) | 37 of 48 | 81 % |
| v0.10, mutations with a price | 20 of 48 | 54 % |
| v0.10, mutations with a price, taken out of the pools | 7 of 48 | 67 % |
| v0.10, mutations with a price, boss moves switched off | 19 of 48 | 58 % |
| v0.10 as merged (no homing or side shots, a lighter transformation; dashes only close a gap of 120 units or more) | 12 of 48 | 50 % |

Reading: floors 1-3 are as they were (the boss on floor 1 runs no moves; small differences come from the new items in the draws). The first quarter is harder: the bosses of floors 6 and 8 and the rooms of floors 6-8 cost more, and fewer runs get past floor 8 (50 % against 56 %). The bot never dodges, so for it a boss that stands still to wind up and recovers after a move is partly a pause: the elder Greats of floors 12-14, whose contact killed most v0.9 runs, now spend time in moves and kill fewer bots, and the mutations (with the transformation after three) make the late build stronger. That is why more bots finish (12 of 48 against 3). A human who reads the telegraphs gets the opposite trade: a dodged dash is free damage, a missed one costs a hit. If Mark finds the second quarter too easy in his playtest, the levers are the mutations' numbers (items/b_*.json with the tag `mutation`) and `from_floor`/`windup` per move in enemies.json.

### v0.11: fewer colleagues with told moves (Mark's mail of 15 Dec 2026, "we missen het tactisch element")

Same probe and the same 48 seeds as v0.10 (`tools/survival_probe.gd -- --seeds=16 --first=0/16/32 --human`, three processes, merged), measured on the v0.11 branch before agy's review tightened the shields (16ff078; the review fixes only make a raised shield stop the few shots that slipped past its edge). "Before" is the v0.10 "after" column above. Clear time is the mean seconds to clear a normal room.

| Floor | v0.10: survive | v0.10: alive after | **v0.11: survive** | **v0.11: alive after** | v0.10: ½-hearts per room | **v0.11** | v0.10: ½-hearts per boss | **v0.11** | **v0.11: clear time** |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 % | 100 % | **98 %** | **98 %** | 0.25 | **0.14** | 1.85 | **1.64** | **5.1 s** |
| 2 | 90 % | 90 % | **85 %** | **83 %** | 0.56 | **0.66** | 1.74 | **1.68** | **6.7 s** |
| 3 | 98 % | 88 % | **95 %** | **79 %** | 0.58 | **0.34** | 1.24 | **1.18** | **8.4 s** |
| 4 | 95 % | 83 % | **100 %** | **79 %** | 0.50 | **0.29** | 1.07 | **0.92** | **6.9 s** |
| 5 | 92 % | 77 % | **89 %** | **71 %** | 0.42 | **0.53** | 1.01 | **1.32** | **10.3 s** |
| 6 | 100 % | 77 % | **91 %** | **65 %** | 0.31 | **0.55** | 1.82 | **1.60** | **8.4 s** |
| 7 | 76 % | 58 % | **87 %** | **56 %** | 0.56 | **0.71** | 2.00 | **3.85** | **8.9 s** |
| 8 | 86 % | 50 % | **74 %** | **42 %** | 0.26 | **0.43** | 3.50 | **3.90** | **7.9 s** |
| 9 | 96 % | 48 % | **80 %** | **33 %** | 0.68 | **1.69** | 1.11 | **1.50** | **10.7 s** |
| 10 | 87 % | 42 % | **94 %** | **31 %** | 0.96 | **1.02** | 0.82 | **1.60** | **6.0 s** |
| 11 | 90 % | 38 % | **67 %** | **21 %** | 1.09 | **1.26** | 0.75 | **0.75** | **6.6 s** |
| 12 | 94 % | 35 % | **60 %** | **12 %** | 1.29 | **1.21** | 3.71 | **4.50** | **8.7 s** |
| 13 | 71 % | 25 % | **100 %** | **12 %** | 1.58 | **1.44** | 2.00 | **3.00** | **4.8 s** |
| 14 | 100 % | 25 % | **100 %** | **12 %** | 1.75 | **1.00** | 2.88 | **3.00** | **3.9 s** |

| Measure | v0.10 | **v0.11** |
|---|---|---|
| Alive after floor 8 | 50 % | **42 %** |
| Whole run (14 floors) finished | 12 of 48 | **6 of 48** |
| Deaths: normal / champion / boss rooms | 18 / 6 / 12 | **18 / 4 / 20** |
| Minutes for the bot (median run) | 15.8 | **14.6** |

Reading: half the colleagues, each with moves, cost the bot about as much on floors 1-4 as twice as many walkers did (floors 3-4 even less: a told move is a pause in which it shoots). From floor 5 the rooms cost more, and from floor 9 clearly more (aimed fans, shields and rallies together); the floor-8 boss and the second quarter end more runs, so fewer bots finish (6 of 48 against 12). The bot reads no telegraph: it never sidesteps a charge lane or leaves a slam ring, it only sidesteps shots that are already close and circles a raised shield. A human who reads the tells dodges most of what hits the bot here, so these numbers are a floor for a human. Rooms take 5-10 s to clear, as the v0.5 target asked.

Levers, if Mark's playtest finds it too hard or too easy: the wave size (`floors.json` `scale` `wave_base`, `wave`, `wave_cap`; `balance.cfg` `[floor_wave]`), per attack its `windup` (the time to read it), `interval` and `delay` (`enemies.json`), per shield `arc` and `turn`, and the rally's `time` and `radius`.

### v0.12: learn the tells, harder (Mark's feedback of 15 Dec 2026, "it's too easy still")

Same probe and the same 48 seeds as v0.10 and v0.11 (`tools/survival_probe.gd -- --seeds=16 --first=0/16/32 --floors=14 --human --json=...`, three processes, merged), measured on the v0.12 branch with the art merged (bigger heads, so taller hurtboxes, and fewer, larger obstacles). "v0.11" is the v0.11 column above. The bot reads no tell: it neither saw v0.11's drawn telegraphs nor sees v0.12's poses, so these numbers move only with the numbers below, not with the change from drawn hints to poses and sounds. ½-hearts are the half-hearts lost.

| Floor | v0.11: survive | v0.11: alive after | **v0.12: survive** | **v0.12: alive after** | v0.11: ½-hearts per room | **v0.12** | v0.11: ½-hearts per boss | **v0.12** | **v0.12: clear time** |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 98 % | 98 % | **100 %** | **100 %** | 0.14 | **0.35** | 1.64 | **1.33** | **5.8 s** |
| 2 | 85 % | 83 % | **88 %** | **88 %** | 0.66 | **0.83** | 1.68 | **0.81** | **7.7 s** |
| 3 | 95 % | 79 % | **76 %** | **67 %** | 0.34 | **1.22** | 1.18 | **1.64** | **10.6 s** |
| 4 | 100 % | 79 % | **72 %** | **48 %** | 0.29 | **0.81** | 0.92 | **1.30** | **8.6 s** |
| 5 | 89 % | 71 % | **83 %** | **40 %** | 0.53 | **0.60** | 1.32 | **0.95** | **9.6 s** |
| 6 | 91 % | 65 % | **58 %** | **23 %** | 0.55 | **1.11** | 1.60 | **0.00** | **8.6 s** |
| 7 | 87 % | 56 % | **100 %** | **23 %** | 0.71 | **0.96** | 3.85 | **1.27** | **10.0 s** |
| 8 | 74 % | 42 % | **91 %** | **21 %** | 0.43 | **0.51** | 3.90 | **1.20** | **10.3 s** |
| 9 | 80 % | 33 % | **100 %** | **21 %** | 1.69 | **0.43** | 1.50 | **0.30** | **11.9 s** |
| 10 | 94 % | 31 % | **100 %** | **21 %** | 1.02 | **0.66** | 1.60 | **1.20** | **12.4 s** |
| 11 | 67 % | 21 % | **100 %** | **21 %** | 1.26 | **1.05** | 0.75 | **0.75** | **10.7 s** |
| 12 | 60 % | 12 % | **70 %** | **15 %** | 1.21 | **1.33** | 4.50 | **1.29** | **8.0 s** |
| 13 | 100 % | 12 % | **86 %** | **12 %** | 1.44 | **0.94** | 3.00 | **2.25** | **3.6 s** |
| 14 | 100 % | 12 % | **67 %** | **8 %** | 1.00 | **1.41** | 3.00 | **2.62** | **9.3 s** |

| Measure | v0.11 | **v0.12** |
|---|---|---|
| Alive after floor 8 | 42 % | **21 %** |
| Whole run (14 floors) finished | 6 of 48 | **4 of 48** |
| Deaths: normal / champion / boss rooms | 18 / 4 / 20 | **20 / 6 / 18** |
| Minutes for the bot (median run) | 14.6 | **6.2** |

What moved it, each pass measured on the same 48 seeds (alive after floor 8):

| Pass | Alive after floor 8 |
|---|---|
| v0.11 (before) | 42 % |
| colleagues: tells x0.85 (at least 0.4 s), attacks every x0.8, aimed moves track 55 % of the windup (`CoreSim.TRACK`, 40 % before), shots x1.1, feet x1.08, ranged keep x0.85 the distance, a colleague's dash and slam cost a whole heart; bosses on patterns from floor 1 (without the art) | 44 % |
| + one more colleague per room (`floors.json` `scale.wave_base` -8 to -7), every enemy +11 % hit points (`hp_base` 0.45 to 0.5), attacks every x0.9 again, boss gaps shorter (art merged from here) | 35 % |
| + a boss's dash, slam and bounce cost a whole heart | 35 % |
| + boss gaps shorter again (phase 1 0.3-0.8 s, 2 0.2-0.6 s, 3 0.1-0.4 s), bosses +6 % hit points (`big_hp` 0.85 to 0.9) | 33 % |
| + **as merged**: `balance.cfg` `[floor_damage]` floors 3-4 x1.5 (three quarters of a heart a hit) and floor 6 x2.0 (a whole heart) | **21 %** |

Reading: floors 1 and 2 cost the bot more than twice as much per room as in v0.11 (0.35 and 0.83 half-hearts against 0.14 and 0.66), but with three hearts it still clears floor 1 every time; the first deaths come on floor 2 and the wall is floors 3-6, where three quarters of a heart a hit and the heavier moves end half the runs. The bosses cost the bot less per fight than in v0.11 (one move at a time instead of every attack on its own cooldown), and are harder for a human the first times: the moves are drawn at random, the phases change the set, combos chain a move into the next and feints turn the pose half way. A human who learns the poses and sounds dodges the dashes and slams that cost a whole heart, so these numbers are a floor for a careful human, not a ceiling. Rooms take 6-12 s.

Levers, if Mark's playtest finds it too hard or too easy: `balance.cfg` `[floor_damage]` (the steepest: floors 3-6), the wave size (`floors.json` `scale.wave_base`), per attack its `windup`, `interval`, `track` and `damage` (`enemies.json`), per boss its `pattern` (`gap` per phase, `feint`, `combo`, `roar`, `burst`).

### v0.13: feel and content (Mark's playtest of v0.12, 16 Dec 2026)

Same probe and the same 48 seeds as v0.10-v0.12 (`tools/survival_probe.gd -- --seeds=16 --first=0/16/32 --floors=14 --human --json=...`, three processes, merged), on the v0.13 branch with the art of #80 merged. Mark did not ask for another difficulty step this time, so the aim was v0.12's curve with the new content in. What moves the bot: the new items in the pools (the bot takes the first weapon on a boss pedestal: the Beamer and the Headhunt Mandate are there now), closets and hallways (fewer colleagues), Dagon on floors 10-14, C.T.H.U.L.H.U.'s new patterns. The loot of a seed differs from v0.12 (more items in the pools), so a seed is not the same run as before; read the trend, not a single floor.

| Floor | v0.12: survive | v0.12: alive after | **v0.13: survive** | **v0.13: alive after** | v0.12: ½-hearts per room | **v0.13** | v0.12: ½-hearts per boss | **v0.13** | **v0.13: clear time** |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 % | 100 % | **96 %** | **96 %** | 0.35 | **0.43** | 1.33 | **1.39** | **5.9 s** |
| 2 | 88 % | 88 % | **83 %** | **79 %** | 0.83 | **0.96** | 0.81 | **0.55** | **8.2 s** |
| 3 | 76 % | 67 % | **79 %** | **62 %** | 1.22 | **1.04** | 1.64 | **1.20** | **9.3 s** |
| 4 | 72 % | 48 % | **87 %** | **54 %** | 0.81 | **0.58** | 1.30 | **1.04** | **7.8 s** |
| 5 | 83 % | 40 % | **81 %** | **44 %** | 0.60 | **0.73** | 0.95 | **0.43** | **11.0 s** |
| 6 | 58 % | 23 % | **76 %** | **33 %** | 1.11 | **0.54** | 0.00 | **2.00** | **10.3 s** |
| 7 | 100 % | 23 % | **75 %** | **25 %** | 0.96 | **0.83** | 1.27 | **1.33** | **11.1 s** |
| 8 | 91 % | 21 % | **92 %** | **23 %** | 0.51 | **0.15** | 1.20 | **0.18** | **7.9 s** |
| 9 | 100 % | 21 % | **100 %** | **23 %** | 0.43 | **0.51** | 0.30 | **0.27** | **12.7 s** |
| 10 | 100 % | 21 % | **100 %** | **23 %** | 0.66 | **0.33** | 1.20 | **0.27** | **12.3 s** |
| 11 | 100 % | 21 % | **100 %** | **23 %** | 1.05 | **0.31** | 0.75 | **0.27** | **13.1 s** |
| 12 | 70 % | 15 % | **91 %** | **21 %** | 1.33 | **0.55** | 1.29 | **4.65** | **11.4 s** |
| 13 | 86 % | 12 % | **80 %** | **17 %** | 0.94 | **0.72** | 2.25 | **2.25** | **7.0 s** |
| 14 | 67 % | 8 % | **100 %** | **17 %** | 1.41 | **0.60** | 2.62 | **8.44** | **6.9 s** |

| Measure | v0.12 | **v0.13** |
|---|---|---|
| Alive after floor 8 | 21 % | **23 %** |
| Whole run (14 floors) finished | 4 of 48 | **8 of 48** |
| Deaths: normal / champion / boss rooms | 20 / 6 / 18 | **19 / 4 / 17** |
| Minutes for the bot (median run) | 6.2 | **7.1** |

The passes (alive after floor 8, same seeds):

| Pass | Alive after floor 8 |
|---|---|
| v0.12 | 21 % |
| v0.13 first cut: the Beamer at 9x a shot per second for 0.7 s every 3 s, closets 55 % and hallways 80 % of a room's colleagues, the Headhunt Mandate up to +60 % | 31 % |
| + the Beamer 5x for 0.6 s every 4 s, closets 70 %, hallways 90 % | 33 % |
| + **as merged**: the Headhunt Mandate +8 % a catch up to +40 %; C.T.H.U.L.H.U. a little faster (spiral 88 and 102, tide 100, closing ring 70 units/s; gaps between moves 0.4-0.8, 0.3-0.7, 0.2-0.5 s); agy's review fixes (a wall or ring's gap always on open floor, volleys keep their aim) | **23 %** |

Reading: back on v0.12's curve (one in five alive after floor 8); the bot dies on floors 2-7 as before, quarter 2 stays lighter for the bot than quarter 1 (issue #76). The bot reads no tell and never uses the Letter Opener, and it does not dodge C.T.H.U.L.H.U.'s gaps on purpose (it sidesteps close shots), so the boss numbers say little about how the new phases feel to a human.

Levers: `b_beamer.json` `beam` (charge, time, damage), `b_jachtakte.json` `hunt`, `RoomLayout.SHAPE_WAVE` and `floors.json` `room_shapes` (how many closets and hallways), per C.T.H.U.L.H.U. move `speed`, `count`, `gap`, `volleys` (`enemies.json`), and as before `balance.cfg` `[floor_damage]`.

### v0.14: smarter colleagues (Mark's playtest of v0.13, 17 Dec 2026)

Mark: "Game is still too easy. Do bot runs again ... Don't solve it with more enemies - make
enemies smarter (flanking, leading shots, dodging, cover use, coordinated attacks)." The
colleagues per room are unchanged. What they do now (CoreSim's AI section, per type an `ai` block
in `enemies.json`, a switch or factor for each in `balance.cfg` `[ai]`; tests:
`tests/unit/test_v14_ai.gd`):

| Behaviour | What it does | Data |
|---|---|---|
| Leading shots | an aimed shot (a fan or a single, not a ring, wall or closing ring) aims that share of the way to where you will be when it arrives, from how you are actually walking; a told shot counts the rest of its windup too; a dash leads 0.8 as much; at most 1.1 s ahead | `lead` 0.6-1.0 (bosses 0.6); `[ai] lead` |
| Bracketing | from floor 2 a single aimed shot of a sharp shooter goes as two, 24 units either side of the aim: a step aside walks into one, standing still lets both pass | `bracket`; `CoreSim.BRACKET` |
| Dodging | a shot of yours that will hit within 0.35 s: on a roll of its chance the colleague hops aside (48 units, a quick low hop in the view), then 1 s before the next; never while winding up, stunned, charmed, afraid, frozen, or in a storm of more than 300 of your shots | `dodge` 0.2-0.6; `[ai] dodge` |
| Cover | a ranged colleague waits behind furniture that stops shots, on the far side from you, steps out 1.5 s before its next shot and holds the shot until it has a line of fire; hidden 2.5 s without a shot, it comes out until it has fired | `cover`; `[ai] cover` |
| Off the firing lines | you shoot in eight directions: a ranged colleague at its distance steps off the nearest line and stands between two, one walking in veers off the line you shoot along | `weave`; `[ai] weave` |
| Surround | the colleagues walking at you share the circle round you, each walking round to its own side (a pincer, never a queue); flankers take their slot's side | `surround`; `[ai] surround` |
| Coordinated attacks | when a colleague starts a told shot or dash, two squad mates on other sides of you (at least 40 degrees away) with one due within 2.5 s start theirs 0.18 and 0.36 s later: crossfire; from floor 2 | `squad`; `[ai] squad` |
| Falling back (off) | while you are Super Senior, ordinary colleagues keep 190 units away (ranged ones still shoot); measured, it made the transformation safer, so it is off by default | every type with an `ai` block; `[ai] fall_back` |
| New moves | De Postbode's express delivery (three parcels in a row where you are heading, floor 3+), De Moderator's locked thread (a wall with one gap, floor 5+), De Jurist's fine print (a ring closing round you with one way out, floor 6+), De Programmeur's infinite loop (a slow spiral, floor 7+) | `enemies.json` attacks |

Lead and dodge are softer on the first floors (x0.5 on floor 1, x0.8 on floor 2:
`CoreSim.AI_RAMP`), squads and bracketing start on floor 2.

Same probe and the same 48 seeds as v0.10-v0.13 (`tools/survival_probe.gd -- --seeds=16
--first=0/16/32 --floors=14 --human --json=...`, merged), on the v0.14 AI branch with the art (#84)
and the content (#85) merged. The bot now presses the Super Senior button when the bar is full
(#85). "v0.13" is the v0.13 column above (re-measured on main before v0.14: the same numbers).

| Floor | v0.13: survive | v0.13: alive after | **v0.14: survive** | **v0.14: alive after** | v0.13: ½-hearts per room | **v0.14** | v0.13: ½-hearts per boss | **v0.14** | **v0.14: clear time** |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 96 % | 96 % | **94 %** | **94 %** | 0.43 | **0.61** | 1.39 | **1.47** | **6.3 s** |
| 2 | 83 % | 79 % | **73 %** | **69 %** | 0.96 | **1.29** | 0.55 | **0.86** | **7.9 s** |
| 3 | 79 % | 62 % | **64 %** | **44 %** | 1.04 | **0.94** | 1.20 | **0.48** | **10.1 s** |
| 4 | 87 % | 54 % | **86 %** | **38 %** | 0.58 | **0.52** | 1.04 | **0.67** | **9.0 s** |
| 5 | 81 % | 44 % | **78 %** | **29 %** | 0.73 | **0.61** | 0.43 | **1.57** | **11.9 s** |
| 6 | 76 % | 33 % | **64 %** | **19 %** | 0.54 | **0.83** | 2.00 | **0.56** | **11.7 s** |
| 7 | 75 % | 25 % | **89 %** | **17 %** | 0.83 | **0.64** | 1.33 | **0.62** | **13.8 s** |
| 8 | 92 % | 23 % | **88 %** | **15 %** | 0.15 | **0.47** | 0.18 | **0.71** | **10.0 s** |
| 9 | 100 % | 23 % | **100 %** | **15 %** | 0.51 | **0.48** | 0.27 | **0.00** | **12.2 s** |
| 10 | 100 % | 23 % | **86 %** | **12 %** | 0.33 | **0.50** | 0.27 | **0.75** | **12.7 s** |
| 11 | 100 % | 23 % | **100 %** | **12 %** | 0.31 | **0.71** | 0.27 | **1.00** | **14.2 s** |
| 12 | 91 % | 21 % | **83 %** | **10 %** | 0.55 | **0.68** | 4.65 | **0.90** | **12.7 s** |
| 13 | 80 % | 17 % | **80 %** | **8 %** | 0.72 | **0.00** | 2.25 | **2.62** | **9.7 s** |
| 14 | 100 % | 17 % | **75 %** | **6 %** | 0.60 | **0.15** | 8.44 | **0.00** | **9.8 s** |

| Measure | v0.13 | **v0.14** |
|---|---|---|
| Alive after floor 8 | 23 % | **15 %** |
| Whole run (14 floors) finished | 8 of 48 | **3 of 48** |
| Deaths: normal / champion / boss rooms | 19 / 4 / 17 | **21 / 9 / 15** |
| Minutes for the bot (median run) | 7.1 | **4.0** |

The passes (alive after floor 8, same 48 seeds; the numbers move about 7 points from noise alone):

| Pass | Alive after floor 8 |
|---|---|
| v0.13 | 23 % |
| the AI alone, before the content merge: lead, dodge, cover, surround, squads / + weave, stronger lead and squads (9 floors) / + bracketing | 21 % / 17 % / 23 % |
| main after #85 (melee for everyone, the Super Senior, new weapons), no AI | 35 % |
| + the AI, agy's first review fixed, falling back | 42 % |
| + squads of two from floor 2, more dodging, bracketing from floor 2 | 48 % |
| + `[floor_damage]` floor 2 x1.25, floors 3-5 x1.75, 6-8 x2.25; the Super Senior bar 30 | 12 % |
| + agy's second review fixed (step checks, falling back holds its band) | 33 % |
| falling back off | 25 % |
| + `[floor_damage]` floor 2 x1.5, floors 3-5 x2.0, 6-8 x2.5 | 23 % |
| + the Super Senior bar 40 | 19 % |
| + **as merged**: `[floor_hp]` floors 3-8 +0.25 | **15 %** |

Reading: against this bot the smart behaviours are not what makes the difference. The bot sidesteps
every shot that comes within 30 units, perpendicular to it, whether it was aimed at it or ahead of
it, so a led shot costs it no more than a plain one, and a colleague that hides or weaves also
shoots at it less. A god-mode comparison (`--god`: no deaths, hits per room; 16 seeds, floors 1-6,
before the content merge) put the AI's rooms within the noise of v0.13's (0.96 against 0.94 hits
per room), with cover lowering the hits and squads, weaving and surround raising them a little.
What the bot does show is the content's power: melee for everyone and the Super Senior halved the
half-hearts it loses per room (main after #85: 35 % alive after floor 8). So the difficulty step
comes from three numbers on top of the AI: hits on floors 2-8 half a heart harder than in v0.13
(`[floor_damage]` floor 2 x1.5, floors 3-5 x2.0, floors 6-8 x2.5), a quarter more hit points on
floors 3-8 (`[floor_hp]` +0.25), and the Super Senior every 40 freed colleagues instead of 20
(`levels.json` `senior.need`). Falling back stays in the code but off: it made the transformation
safer. Floor 1 stays (94 %); the wall is now floors 2-3 (73 % and 64 % survive, v0.13: 83 % and
79 %), which is why the median bot run is shorter (4.0 minutes). A human does not sidestep like
the bot: the leading, bracketed and crossed shots and the colleagues that step off the firing
lines, take cover and come from several sides are what Mark's playtest should feel, so read these
numbers as a floor for a careful human, as before.

Levers: per type the `ai` block (`lead`, `dodge`, `cover`, `weave`, `surround`, `squad`,
`bracket`), `balance.cfg` `[ai]` (factors on lead and dodge, the five behaviours on or off),
`CoreSim.AI_RAMP` (the first floors), `SQUAD_PULL`, `SQUAD_CD`, `DODGE_CD`, `BRACKET`,
`COVER_PEEK`; the steepest: `balance.cfg` `[floor_damage]` (floors 2-3 first), `[floor_hp]`, and
`levels.json` `senior.need` (how often the Super Senior comes).

### v0.15a: four characters, four kits

Part 1 of the v0.15 design (PR #87, topic 2). The kits (item files, `swing` block; Core keys in
`ItemSchema.SWING_KEYS`):

| Character | Kit | Numbers | Stats |
|---|---|---|---|
| Mike | Wired Headset (`b_bedrade_headset`), the classic arc | unchanged: reach 66, arc 110, 1.6x, rate 1.0 | base |
| Jonathan | Desk Hop (`b_bureauhop`): a dash through colleagues | `dash` 64 units (trigger: reach 78, arc 50), 2.0x to everyone passed (once each), knocked 22 aside, rate 1.2, untouchable `CoreSim.DASH_IFRAMES` 0.15 s (at most half the hop's cooldown) only for a hop that moved | speed x1.22, fire x1.1, damage x0.9, -1 health, a random active item |
| Hank | Five-Kilo Keyboard (`b_vijfkilotoetsenbord`) as a slam | reach 46, arc 360, 2.2x, knockback 36, rate 1.25; `shock` 3: every third slam a 96-unit shockwave for 1.6x, `CoreSim.SHOCK_KNOCK` 30 | as v0.9 (+6 health, short range) |
| Vera | Patch Cable (`b_patchkabel`): a whip | reach 124, arc 30, `targets` 1 (the nearest), 2.4x, `pull` 0.35, `chain` 2 within 90 units, each for 0.8 of the whip's hit (1.92x) (capped at depth 3), swats shots in its line, rate 1.0 | -1 health, range x1.25 |

How the numbers were found (bot, `tools/survival_probe.gd -- --seeds=16 --first=0/16/32
--floors=14 --human --character=N`, 48 seeds per character, v0.14 = main at 72abf53 with the same
command; merged by `table15.py` in the experiment folder):

- First try (Desk Hop 56 units, 1.6x, rate 0.8, 0.3 s untouchable; Patch Cable 1.6x, pull 0.75,
  one chain jump): Jonathan alive after floor 4 48 % (v0.14: 71 %), Vera 25 %: the hop put him in
  the middle of the crowd and the cable pulled every colleague onto Vera.
- agy's review: 0.3 s untouchable on a 0.18 s cooldown was a permanent shield; now 0.15 s on 0.27 s.
- Second try (hop 64 units, 2.0x; cable pull 0.45, two jumps, 2.0x): Jonathan 58 %, Vera 42 %.
- Third (cable 2.4x, pull 0.35, swats shots in its line; after agy's second look the hop's
  untouchable moment is capped at half its cooldown, Jonathan re-run): the table below.

| Character | Build | seeds | alive after floor 2 | after 4 | after 8 | finished 14 | ½-hearts lost per room, floors 1-4 | clear time per room, floors 1-4 | median run (min) |
|---|---|---|---|---|---|---|---|---|---|
| Mike (arc) | v0.14 | 48 | 92 % | 69 % | 33 % | 3 | 0.36 | 8.8 s | 12.4 |
| Mike (arc) | **v0.15a** | 48 | 92 % | 69 % | 33 % | 3 | 0.36 | 8.8 s | 12.4 |
| Jonathan (v0.14: Laptop Bash) | v0.14 | 48 | 96 % | 71 % | 29 % | 1 | 0.42 | 8.1 s | 10.2 |
| Jonathan (Desk Hop) | **v0.15a** | 48 | 88 % | 54 % | 21 % | 2 | 0.63 | 8.4 s | 7.0 |
| Hank (v0.14: keyboard arc + crescent) | v0.14 | 48 | 100 % | 75 % | 12 % | 0 | 0.57 | 5.6 s | 8.9 |
| Hank (slam + shockwave) | **v0.15a** | 48 | 100 % | 77 % | 23 % | 0 | 0.75 | 5.9 s | 7.7 |
| Vera (Patch Cable, new) | **v0.15a** | 48 | 92 % | 69 % | 23 % | 3 | 0.43 | 7.6 s | 8.9 |

Mike's row is identical to v0.14 on all 48 seeds (his kit did not change; the sim is
deterministic), which also shows the other rows differ only by their kits. Hank gained the most
(the shockwave clears crowds round him: alive after floor 8 doubles), Jonathan stays the fragile
fast one (more hits taken per room, the hop goes into the crowd; 54 % alive after floor 4 against
71 % with v0.14's Laptop Bash), and Vera, new, lands level with Mike. The bot fires along its
eight directions and never lines up Vera's cable or Jonathan's hop on purpose; read the rows as a
floor for a human.

Levers: the item files above; `CoreSim.DASH_IFRAMES`, `DASH_PAD` (how close the hop must pass),
`SHOCK_KNOCK`; the characters' `stats` in `theme.json`.

### v0.15b: the Super Senior only with the Pin

Part 2 of the v0.15 design (PR #87, topic 1, option A). The Super Senior bar exists only in a run
that carries the legendary Twenty-Year Service Pin (`b_dienstjarenspeld`: `legendary` chance 0.25,
floors 2-4, 30 % as the boss's drop; `levels.json` `senior.needs_item`). The tiers and their
numbers are unchanged.

How it was measured (bot, `tools/survival_probe.gd -- --seeds=16 --first=0/16/32 --floors=14
--human --character=N`, 48 seeds per character, on 11c1d1f; `table15b.py` in the experiment
folder). v0.15a = the published v0.15a rows (main at 65e1c2a; one shard re-run on main gave the
identical numbers, so the sim is deterministic across both). The probe now also records per run
the floor the Pin was planned for, the floor the bot took it on, and the transformations. The bot
takes every pedestal (the weapon first, then the Pin) and transforms whenever the bar is full
with two colleagues about.

| Character | Build | seeds | alive after floor 2 | after 4 | after 8 | finished 14 | ½-hearts lost per room, floors 1-4 | clear time per room, floors 1-4 | median run (min) | Pin planned / taken | transformations (runs with one) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Mike | v0.15a | 48 | 92 % | 69 % | 33 % | 3 | 0.36 | 8.8 s | 12.4 | - (every run has the bar) | (the bar in every run) |
| Mike | **v0.15b** | 48 | 88 % | 58 % | 21 % | 3 | 0.42 | 9.1 s | 10.4 | 12 / 10 | 66 (8 runs) |
| Jonathan | v0.15a | 48 | 88 % | 54 % | 21 % | 2 | 0.63 | 8.4 s | 7.0 | - (every run has the bar) | (the bar in every run) |
| Jonathan | **v0.15b** | 48 | 83 % | 48 % | 15 % | 2 | 0.73 | 8.6 s | 5.7 | 12 / 9 | 29 (6 runs) |
| Hank | v0.15a | 48 | 100 % | 77 % | 23 % | 0 | 0.75 | 5.9 s | 7.7 | - (every run has the bar) | (the bar in every run) |
| Hank | **v0.15b** | 48 | 100 % | 77 % | 8 % | 0 | 0.77 | 6.1 s | 7.8 | 12 / 12 | 54 (10 runs) |
| Vera | v0.15a | 48 | 92 % | 69 % | 23 % | 3 | 0.43 | 7.6 s | 8.9 | - (every run has the bar) | (the bar in every run) |
| Vera | **v0.15b** | 48 | 92 % | 58 % | 19 % | 3 | 0.52 | 7.9 s | 7.7 | 12 / 10 | 37 (7 runs) |

Pin over all 192 v0.15b runs: planned 48 (25 %), taken 41 (21 %), runs with a transformation 31 (16 %).

Read: the Pin is seen and taken in about one run in five (41 of 192), as the design asked. Without
it the run has no Super Senior, so the runs get harder: alive after floor 4 drops 5 to 11 points
for Mike, Jonathan and Vera (Hank holds at 77 %), and alive after floor 8 drops most for Hank
(23 % to 8 %: his slam cleared crowds best with the tier swings behind it). Mark asked for a
harder game in v0.14; nothing is retuned here.

Levers: the Pin's `legendary` block (`chance`, `from_floor`, `to_floor`, `boss`); `levels.json`
`senior.need` (how fast the bar fills once you have it) and the tiers; the Promotion Letter
(`senior.fill`, `time`).


### v0.15p: three colleagues the norm, eight the most (Mark, 21 Dec 2026)

Mark: "iets minder obstakels en enemies per room. Ik denk 3 de norm, 8 max." (`docs/reference/floors.md`,
v0.15p.) Measured with the bot (`tools/survival_probe.gd -- --seeds=16 --first=0 --floors=14 --human
--character=N`, 16 seeds per character, one process at a time on the shared host). v0.15o = main at
d3e4e8c, v0.15p = this change on top of it; same seeds.

| Character | Build | alive after floor 2 | after 4 | after 8 | finished 14 | ½-hearts lost per room, floors 1-4 | clear time per room, floors 1-4 | ½-hearts per room, floors 5-8 | median run (min) |
|---|---|---|---|---|---|---|---|---|---|
| Mike | v0.15o | 94% | 56% | 25% | 2 | 0.34 | 8.5 s | 0.63 | 9.1 |
| Mike | **v0.15p** | 100% | 69% | 38% | 1 | 0.18 | 6.2 s | 0.05 | 9.8 |
| Jonathan | v0.15o | 88% | 62% | 19% | 1 | 0.65 | 8.0 s | 0.71 | 7.3 |
| Jonathan | **v0.15p** | 100% | 50% | 31% | 0 | 0.22 | 5.9 s | 0.27 | 8.8 |
| Hank | v0.15o | 100% | 75% | 19% | 0 | 0.70 | 6.1 s | 0.97 | 10.7 |
| Hank | **v0.15p** | 100% | 69% | 6% | 0 | 0.39 | 4.7 s | 0.61 | 6.8 |
| Vera | v0.15o | 94% | 62% | 25% | 2 | 0.48 | 7.8 s | 0.66 | 8.0 |
| Vera | **v0.15p** | 94% | 56% | 31% | 0 | 0.25 | 5.9 s | 0.11 | 8.0 |

Deaths by room over the 64 runs: v0.15o normal 25, champion 13, boss 21; v0.15p normal 23,
champion 13, boss 27.

Read: an ordinary room costs about half the half-hearts it did and is cleared about a quarter
faster (three colleagues instead of five on floors 1-4). The run is not easier in the same
measure: survival after floor 4 and floor 8 moves within the noise of 16 seeds (up for Mike and
Jonathan to floor 8, down for Hank), the median run is about as long, and more runs end at a boss
(fewer colleagues also means less experience and money before the boss). The difficulty now sits
in the bosses and the champion groups, which this change leaves alone. Levers if Mark wants rooms
harder again without more colleagues: `[enemies] hp_mult` or the per-floor `[floor_hp]`, or
`levels.json` experience per colleague for the boss curve.

### v0.16: one weapon each (the forced-build probe)

`tools/weapon_probe.gd` (docs/plans/v0.16.md §6): every weapon of the theme on its own (the bare
player, no character kit, the pedestals taken away), floor 1, god mode, three seeds; a weapon with
a swing is played by the melee bot (`SimBot.melee`). Mean seconds to clear an ordinary room, over
the median weapon (4.0 s); the plan's band is 0.6x-1.6x. Measured 23 Dec 2026 on the agent host:

| Range | New weapons |
|---|---|
| 0.81x-0.92x | Sticky Note Pad, Charger Brick, Golf Umbrella, Steel Ruler, Handset, Heavy Hole Punch, Tape Dispenser, Webcam Light, Monitor Arm, Desk Stapler, Badge Reel, Travel Mug, Clipboard, Lever-Arch File, Canteen Tray, Swivel Chair, Label Printer, Loose Numpad, Split Keyboard, Office Plant |
| 0.95x-1.13x | Print Queue, Paper Plane, Stress Ball, Receipt Roll, Gossip Mill, Monday Mail, Calendar Invite, Tape Roll, Flip-Chart Stand |
| 1.15x-1.50x | Forgotten Lunchbox 1.15, Coffee Pods 1.20, Birthday Cake 1.50 (a lure, not damage) |

No dud above 1.6x, nothing under 0.6x. Not yet measured (the plan's longer list): 24 seeds x
four characters x floors 1-4 per weapon, a melee-only against a ranged-only run to floor 4, the
status uptimes and the 48-seed survival curve before and after; on the shared host (load 15-19
during this build) those runs did not fit, they come with v0.16e's balance pass.

**Measured on 24 Dec 2026** (v0.16b, main at `83f013f`): every measure above, with proposals and
their defaults, in `docs/reference/tuning-v016-measured.md` (tools `balance_probe.gd` and
`balance_report.py`).

### v0.17: hearts, movement per type, readable tells (24 Dec 2026)

What changes the numbers: a backup heart (the old firewall pickup, the shop's offer, the Umbrella)
is two half-hearts that take damage first (a firewall point took one hit of any size); a bad status
holds a red heart from heals; each of the first eight colleagues moves its own way
(`enemies.json` `move`); the Stagiair's and the Recruiter's dash tell 0.50 s (0.40 and 0.47); feints
keep the minimum of their kind; at most two tells start within 0.3 s; colleagues keep a little
personal space. Measured with the bot as v0.16c (`tools/survival_probe.gd -- --seeds=12 --first=0
--floors=8 --human --character=N`), main at v0.16d against v0.17 (raw output on the agent host,
`~/.local/state/experiments/roguelite-v017/balance/`):

| Character | build | alive after floor 2 | after 4 | after 8 | ½-hearts lost per room, floors 1-4 | clear s per room, floors 1-4 |
|---|---|---|---|---|---|---|
| Mike | v0.16d | 11/12 | 7/12 | 4/12 | 0.11 | 5.6 |
| Mike | v0.17 | 11/12 | 7/12 | 3/12 | 0.06 | 5.7 |
| Jonathan | v0.16d | 11/12 | 9/12 | 3/12 | 0.07 | 6.0 |
| Jonathan | v0.17 | 12/12 | 10/12 | 6/12 | 0.09 | 6.2 |
| Hank | v0.16d | 10/12 | 10/12 | 5/12 | 0.41 | 4.7 |
| Hank | v0.17 | 11/12 | 11/12 | 6/12 | 0.27 | 4.4 |
| Vera | v0.16d | 11/12 | 10/12 | 5/12 | 0.12 | 5.3 |
| Vera | v0.17 | 11/12 | 11/12 | 7/12 | 0.05 | 5.4 |
| all four | v0.16d | 90 % | 75 % | 35 % | | |
| all four | v0.17 | 94 % | 81 % | 46 % | | |

Read: not harder for the bot; easier to floor 8 by about 11 points (12 seeds a character, so a
run or two either way is noise), mostly from the backup heart counting twice on floors 1-6 where a
hit costs half a heart. The bot reads no tells, so the readable tells do not show here; a human
should feel them. If Mark wants the old weight back: `balance.cfg` `[drops] shield` (fewer backup
pickups) or a backup heart of one half.

After the quality rounds (24 Dec 2026, evening): a landed shot pushes a colleague 5 units
(`balance.cfg` `[ai] shot_knock`), a contact hit shoves the colleague off you, the dart's plant and
the charge's spot are told (0.45 s) and obey the tell cap, a boss's ring starts clear of his body,
headings ease, a walking colleague (a boss too) stops at arm's length, the player is depth-sorted
in the crowd, walks and runs follow each type's stride. Measured again (round 10) on 24 seeds a character
(seeds 0-23, `--seeds=12 --first=0` and `--first=12`, both builds):

| Character | build | alive after floor 2 | after 4 | after 8 | ½-hearts lost per room, floors 1-4 |
|---|---|---|---|---|---|
| Mike | v0.16d | 19/24 | 14/24 | 9/24 | 0.08 |
| Mike | v0.17 | 21/24 | 16/24 | 8/24 | 0.14 |
| Jonathan | v0.16d | 21/24 | 16/24 | 7/24 | 0.07 |
| Jonathan | v0.17 | 21/24 | 14/24 | 10/24 | 0.12 |
| Hank | v0.16d | 22/24 | 20/24 | 10/24 | 0.33 |
| Hank | v0.17 | 22/24 | 19/24 | 6/24 | 0.34 |
| Vera | v0.16d | 22/24 | 19/24 | 12/24 | 0.09 |
| Vera | v0.17 | 24/24 | 21/24 | 12/24 | 0.07 |
| all four | v0.16d | 88 % | 72 % | 40 % | |
| all four | v0.17 | 92 % | 73 % | 38 % | |

Read: within the noise of v0.16d at every depth (the earlier +11 points at floor 8 came back down
with the told dashes and the shove). Measured on the way: exempting the bosses from the arm's-length
keep-out cost 8 points at floor 8 (32 %), so a walking boss keeps it too.

### v0.16d: the balance proposals of the v0.16 measurement (Mark, 24 Dec 2026)

Mark's mail of 24 Dec 2026 on `tuning-v016-measured.md` (#120): "ja, go. en balancing qua
moeilijkheidsgraad zal wel vaker voorkomen voordat we echt klaar zijn". Taken, each as its default
in §8 of that file:

| # | Change | Where |
|---|---|---|
| 1 | Bosses 1.3x their hit points; C.T.H.U.L.H.U. 0.75 of its own (x1.3 = 0.98) | `balance.cfg [enemies] boss_hp_mult`, `[enemy_hp] boss_cthulhu` |
| 2 | The Great ones at 0.5 of their own hit points, so 0.65 of before with the bosses' 1.3x (as #120 measured it) | `[enemy_hp] great_meeting`, `great_deepsea`, `great_deadline` 0.5 |
| 3 | A lob hits point blank: a colleague within 24 + `landRadius` units is a target whatever the aim, one closer than 1 unit takes the aim's direction, and a lob whose blast could not reach back from 24 units lands on the colleague | `core/modules/lob.gd`; `tests/unit/test_v16c.gd` `test_a_lob_at_point_blank_hits` (red on the old code) |
| 4 | Birthday Cake `landDamage` 0.6 → 1.0 | `b_verjaardagstaart.json` |
| 5 | No numbers; the §6 test is now the kit plus melee weapons against the kit plus shot weapons | `docs/plans/v0.16.md` §6; `balance_probe.gd --build=kitmelee / kitshot` |
| 7 | Toxic `dps` 0.12 → 0.18 | `core/data/statuses.json`, `docs/reference/statuses.md` |
| 8 | Deadline Headband at 2½ hearts or less (was 2) | `b_deadline_hoofdband.json`, its text (NL/EN) |
| 9 | The survival table gets the closing-in bot (`--melee-bot`) as a second row | `balance_report.py` (`survclose_c*` files) |

The code defaults and the tests are untouched (the knobs are in `balance.cfg`, as `[floor_hp]`
since v0.6); the status, item and lob changes are data and Core and the tests play them.

**The 90-minute run** (Jonathan, seed `U64AY3X4`, #120 §9): not a softlock. On floor 12 a room
held De Zwam (a spawner: it stands still and calls a colleague every 2.45 s, at most five alive)
at the far wall; the bot always aims at the nearest colleague, so it traded with the calls for
over an hour while the Zwam's 278 hit points never moved. A person walks to it. The probe's bot now
does too: `SimBot.spawner_after` (off by default, so the fuzzer, the tests and the goldens play as
before; `balance_probe.gd` sets 60 s) walks at the nearest spawner once a fight has lasted a
minute. The same seed then clears floor 12 and dies on floor 13 at 52 minutes, and no run of the
re-measurement hit the cap.

Measured on 48 seeds per character (`balance_probe.gd -- --character=N --seeds=24 --first=0/24
--floors=14`, the same seeds as #120, merged with `balance_report.py`; raw output in the agent
host's `~/.local/state/experiments/roguelite-v016d/`). Before: #120's 48-seed curve (v0.16b) for
Mike, Jonathan and Hank, and for Vera the same 48 seeds on main at v0.16c (three hearts), with the
new bot:

| Character | before: alive after 4 / 8 / whole run (of 48) | **v0.16d: after 4 / 8 / whole run** | change after 4 / 8 |
|---|---|---|---|
| Mike | 75 % / 44 % / 13 | **56 % / 35 % / 11** | -19 / -9 |
| Jonathan | 75 % / 52 % / 9 (+1 at the cap) | **67 % / 38 % / 12** | -8 / -14 |
| Hank | 85 % / 42 % / 12 | **85 % / 40 % / 12** | 0 / -2 |
| Vera | 94 % / 56 % / 14 (v0.16c) | **81 % / 54 % / 18** | -13 / -2 |
| v0.15b band (48 seeds) | 58 / 48 / 77 / 58 % after 4; 21 / 15 / 8 / 19 % after 8 | | |

The whole curve, with the closing-in bot (`--melee-bot`, proposal 9) as the second row:

| Character | bot | runs | timed out | rooms cleared to floor 4 (mean) | after 1 | after 2 | after 3 | after 4 | after 6 | after 8 | after 10 | after 12 | after 14 | median run (min) | deaths boss / champion / normal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mike | kit | 48 | 0 | 16.7 | 92 % | 79 % | 65 % | 56 % | 52 % | 35 % | 31 % | 31 % | 23 % | 11.2 | 27 / 6 / 4 |
| Mike | closes in | 48 | 0 | 13.8 | 94 % | 67 % | 38 % | 33 % | 25 % | 21 % | 19 % | 17 % | 17 % | 2.7 | 29 / 3 / 8 |
| Jonathan | kit | 48 | 0 | 17.9 | 98 % | 85 % | 75 % | 67 % | 48 % | 38 % | 33 % | 33 % | 25 % | 11.0 | 23 / 4 / 9 |
| Jonathan | closes in | 48 | 0 | 15.6 | 92 % | 75 % | 58 % | 50 % | 35 % | 23 % | 23 % | 19 % | 8 % | 4.5 | 23 / 6 / 15 |
| Hank | kit | 48 | 0 | 20.1 | 100 % | 96 % | 92 % | 85 % | 69 % | 40 % | 38 % | 35 % | 25 % | 12.5 | 22 / 7 / 7 |
| Hank | closes in | 48 | 0 | 18.8 | 98 % | 94 % | 79 % | 71 % | 60 % | 42 % | 38 % | 33 % | 27 % | 12.4 | 17 / 11 / 7 |
| Vera | kit | 48 | 0 | 20.1 | 100 % | 96 % | 90 % | 81 % | 69 % | 54 % | 54 % | 50 % | 38 % | 23.7 | 16 / 9 / 5 |
| Vera | closes in | 48 | 0 | 20.0 | 100 % | 100 % | 85 % | 79 % | 65 % | 46 % | 46 % | 40 % | 25 % | 10.9 | 23 / 9 / 4 |

The closing-in bot does worse than the kit bot for Mike and Jonathan (33 and 50 % after floor 4,
against 71 and 58 % in #120's floors 1-4 runs): with the bosses at 1.3x it stands in reach of
them for longer, and most of its deaths are bosses (29 and 23 of 48). For Hank and Vera the two
bots stay within about 10 points of each other.

Against what #120 expected (24 seeds):

- **Alive after floor 4: -10 points on average** (expected about -10), after floor 8 -7
  (expected about -5). Mike drops most (-19, the proposal measured -17 for him): he is back at his
  v0.15b band (58 %) after floor 4; the others stay above theirs. After floor 8 all four are still
  20-30 points above the v0.15b band; the playtest says whether floors 5-8 need `[floor_hp]` too.
- **Floor 8**: 13 of the 192 runs die there (21 in v0.16b), 11 of them to De Cthulhu (16); its
  fight 20 s median (23 s).
- **The bosses of floors 1-7** take 8-14 s at the median (7-13 s), within Mark's 30 s.
- **The Great ones** (boss fights, median / mean): floor 12 27 / 34 s (41 / 48 s), floor 13
  33 / 39 s (48 / 56 s), floor 14 71 / 99 s (94 / 108 s). Floors 12-13 land as expected; floor 14
  (all three Greats at once, `boss_count` 3) sits at the top of the expected 35-70 s at the median,
  and its mean stays high from a tail of long fights (a quarter over 2 minutes, the longest 8). Not
  turned further: 0.3 would bring floor 14 to about 30 s and make the end the easiest part of the
  run (#120 §8.2); a lever of its own if Mark wants it, `[floor_hp] floor_14` or the Greats again.
- **Whole runs finished: 53 of 192** (48 + 1 at the cap before). Floors 12-14 got easier with the
  Greats at 0.65, which makes up for the harder bosses earlier; #120's 24-seed try had them
  unchanged too (21 against 22 of 96).

Weapons (`weapon_probe.gd --only=<id> --character=N --seeds=12 --floors=4`, god mode, x the
character's median weapon of #120, the other 63 weapons unchanged from #120):

| Weapon | Mike | Jonathan | Hank | Vera | mean | #120 |
|---|---|---|---|---|---|---|
| Coffee Pods (lob fix) | 1.04 | 1.01 | 1.07 | 1.01 | 1.03 | 1.74 / 1.03 / 1.07 / 1.04, mean 1.22 |
| Birthday Cake (landDamage 1.0) | 1.11 | 1.10 | 1.19 | 1.09 | 1.12 | 1.58 / 1.57 / 1.57 / 1.60, mean 1.58 |
| Forgotten Lunchbox (lob fix, Toxic) | 0.94 | 0.91 | 0.98 | 0.91 | 0.93 | 0.94 / 0.93 / 0.99 / 0.95, mean 0.95 |

No weapon above 1.4x any more; the three fastest melee weapons are unchanged (0.68-0.70x, proposal
6: left).

Toxic (the full Toxic build of #120, floors 1-8, 24 seeds): Toxic's share of all damage 11.8 % for
Mike (8.3 %) and 12.1 % for the bare player in god mode (13.2 %); the limit is 35 %. The god-mode
share did not rise: with the lob fix the Lunchbox's landings hit colleagues it used to miss, so
the direct damage grew too. Mike's Toxic build alive after floor 4 / 8: 42 / 21 % (58 / 25 % in
v0.16b, now with the bosses at 1.3x).

The Deadline Headband at 2½ hearts: on you 2.2 % of combat time in the 31 runs that carry it
(2.1 % in the 37 of #120). The bot finds it late, when it has more hearts, so the change is for a
person low on health more than for the bot.

**The §6 test as changed** (`--build=kitmelee`: the kit, pedestals with a shot weapon left;
`--build=kitshot`: the kit, pedestals with a swing left; both the kit bot, 48 seeds, floors 1-4):

| Character | kit | kit + melee weapons | kit + shot weapons | gap (melee - shot) |
|---|---|---|---|---|
| Mike | 56 % | 58 % | 31 % | 27 |
| Jonathan | 67 % | 69 % | 44 % | 25 |
| Hank | 85 % | 98 % | 50 % | 48 |
| Vera | 81 % | 88 % | 50 % | 38 |

It fails too, by 25-48 points (the old test: 45-79). The kit plus shot weapons is worse than the
bare kit: a shot weapon's trade (Birthday Cake fire rate x0.6, Staple Gun damage x0.55, the
Lunchbox x0.75) is a stat, and the kit's swing follows the same stats, so picking up shot weapons
weakens the swing that does most of the work. The lever is the one #120 named and did not measure:
a shot weapon's trade on its shots only (or `[player] shot_damage_mult`), a small Core change;
not taken here (Mark took "no number changes").

### v0.16c: Vera starts with three hearts (Mark, 24 Dec 2026)

Mark's mail of 24 Dec 2026: "Vera 3 hartjes". Vera's `stats.health` in `theme.json` is **+1**
(it was -1), so after the start's half-heart (`levels.json` `start`, v0.16b) she begins on
**6 half-hearts = 3 hearts**, half a heart more than Mike (2½). Nothing else changes: her reach
(x1.25), the Patch Cable, the other characters and the health knee.

Measured with the bot the same way as v0.16b (`tools/survival_probe.gd -- --seeds=12 --first=0
--floors=8 --human --character=4`, raw output in the agent host's
`~/.local/state/experiments/roguelite-v016c/vera-6.txt`):

| Character | start health (½-hearts) | alive after floor 2 | after 4 | after 8 | ½-hearts lost per room, floors 1-4 | clear time per room, floors 1-4 | deaths: boss / champion / normal |
|---|---|---|---|---|---|---|---|
| Vera | 4 (v0.16b) | 12/12 | 11/12 | 6/12 | 0.03 | 5.2 s | 2 / 2 / 2 |
| Vera | **6 (v0.16c)** | 12/12 | 12/12 | 6/12 | 0.07 | 5.3 s | 3 / 2 / 1 |

Read: as with v0.16b, the bot barely feels a heart at the start (it loses well under half a heart
per ordinary room on floors 1-4 and dies late, at bosses and champions), so survival to floor 8
stays at 6 of 12; by floor 4 all twelve runs are alive. The change is for a human's first rooms:
Vera now has room for one more dash or slam before her first heart pickup.

### v0.16b: Mike's Stress Ball, half a heart less at the start (Mark, 23 Dec 2026)

Mark's mail on `playtest-v0.16`: "Mike should have the stress ball as beginning item ... Much
better than a jira-ticket" and "Main character should start with less health". Mike's start is now
the Stress Ball (`b_stressbal`: his shots are stress balls that bounce four times and shove) and
the Wired Headset; the Onboarding Pass is no longer his start item (it stays in chests and the
shop). The start of a run takes half a heart off (`levels.json` `start`, `health` flat -1, next to
its damage x0.9), so everyone starts on **5 half-hearts** instead of 6: Mike 2½ hearts, Jonathan
and Vera 2 (their -1 stays), Hank 5½ (+6). The base in `core/stats.gd` and `balance.cfg [player]
health` stays 6, so the soft knee on health (2.5x the base, `docs/reference/stats.md`) does not
move.

Measured with the bot (`tools/survival_probe.gd -- --seeds=12 --first=0 --floors=8 --human
--character=N`, 12 seeds per row, Mike with the Stress Ball in every row, one process at a time on
the shared host; the start health set per row through `balance.cfg [player] health`, which also
moves the health knee a little (it matters only above 12½ half-hearts); raw output in the agent host's
`~/.local/state/experiments/roguelite-v016b/`):

| Character | start health (½-hearts) | alive after floor 2 | after 4 | after 8 | ½-hearts lost per room, floors 1-4 | clear time per room, floors 1-4 | deaths: boss / champion / normal |
|---|---|---|---|---|---|---|---|
| Mike | 6 (v0.16) | 11/12 | 9/12 | 5/12 | 0.13 | 5.7 s | 5 / 2 / 0 |
| Mike | **5 (v0.16b)** | 10/12 | 9/12 | 6/12 | 0.14 | 5.7 s | 5 / 1 / 0 |
| Mike | 4 (not taken) | 10/12 | 8/12 | 5/12 | 0.14 | 5.7 s | 5 / 1 / 1 |
| Jonathan | 5 (v0.16) | 12/12 | 12/12 | 8/12 | 0.09 | 6.0 s | 3 / 1 / 0 |
| Jonathan | **4 (v0.16b)** | 11/12 | 11/12 | 8/12 | 0.08 | 6.1 s | 4 / 0 / 0 |
| Hank | 12 (v0.16) | 11/12 | 10/12 | 3/12 | 0.33 | 4.7 s | 6 / 1 / 2 |
| Hank | **11 (v0.16b)** | 11/12 | 9/12 | 3/12 | 0.33 | 4.7 s | 5 / 2 / 2 |
| Vera | 5 (v0.16) | 12/12 | 11/12 | 6/12 | 0.03 | 5.2 s | 3 / 2 / 1 |
| Vera | **4 (v0.16b)** | 12/12 | 11/12 | 6/12 | 0.03 | 5.2 s | 2 / 2 / 2 |

Read: the bot hardly notices half a heart. It loses 0.03-0.33 half-hearts in an ordinary room on
floors 1-4 and dies at the bosses, so one half-heart less moves survival by at most one run in
twelve (within the noise). Two less for Mike (4, two hearts) costs one more run by floor 4. The
change is for a human, who takes more hits than the bot in the first rooms: 2½ hearts make the
first floors tense without a wall. Why not 4: Jonathan and Vera would start on 1½ hearts, and a
dash or slam of a colleague costs a whole heart since v0.12. Levers: `levels.json` `start` `health`
(the half-heart off), `balance.cfg [player] health` (Mark's file; the start takes its half-heart off
whatever the number), the characters' `stats.health` in `theme.json`.
