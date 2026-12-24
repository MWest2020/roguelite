# Tuning: v0.16b measured (the balance pass of docs/plans/v0.16.md §6)

Measured 24 Dec 2026 on main at `83f013f` (v0.16b: Mike starts with the Stress Ball, every run
starts half a heart lower; the v0.17 plan on top changes no code). These are the open v0.16
measurements of `docs/reference/tuning.md` ("Not yet measured" under v0.16). **Measurements and
proposals only: nothing here changes a number in the game.** Mark decides per version; every
proposal below has its default.

How (all bot, deterministic, same seeds as the earlier tables: seed `20261211 + k` for runs,
`20261223 + k` for the weapon probe):

| What | Tool and arguments | Runs |
|---|---|---|
| Survival curve, floors 1-14, per character (kit) | `tools/balance_probe.gd -- --character=N --seeds=24 --first=0/24 --floors=14` | 48 x 4 |
| Floors 1-4 per character | the same runs, seeds 0-23 | 24 x 4 |
| Melee-only, ranged-only, kit with the bot closing in | `balance_probe.gd -- --character=N --seeds=24 --floors=4 --build=melee/ranged` and `--melee-bot` | 24 x 4 each |
| A full Toxic build (Gossip Mill, Forgotten Lunchbox, Neglected Office Plant) | `balance_probe.gd -- --items=b_roddelcircuit,b_lunchbakje,b_kantoorplant --floors=8` (Mike; and the bare player in god mode) | 24 + 24 |
| Every weapon on its own, per character | `tools/weapon_probe.gd -- --character=N --seeds=6 --first=0/6 --floors=4` (god mode, the character's stats without its kit) | 66 weapons x 12 x 4 |
| Proposals tried (not merged) | the same tools in scratch worktrees with the one change | see §8 |

The status landings, the Toxic share and the melee-only rows were measured again after agy's
review of the first version of this PR (it counted by enemy slot; the sim compacts its pool inside a
tick). Survival, uptimes and the weapon table did not depend on that and are unchanged.

Merged with `python3 tools/balance_report.py RAW_DIR` (this PR adds both `balance_probe.gd`
and the report; `weapon_probe.gd` gains `--character`, `--first` and `--jsonl`). The bot is the
survival probe's: it aims like a rough human (`--human`), opens chests, takes every pedestal,
walks over hearts when hurt, never buys and never uses an active item; the kit bot keeps its
shooting distance and swings when a colleague comes into reach. Read every number as a floor for a
careful human, as before. Noise: two runs of 24 seeds that differ in one number move by up to
about 10 points from the butterfly effect alone (the sim is deterministic, but one changed hit
changes everything after it); 48 seeds about 7.

## Key numbers

| | Mike | Jonathan | Hank | Vera | v0.15 band (v0.15b, 48 seeds) |
|---|---|---|---|---|---|
| Alive after floor 4 | 75 % | 75 % | 85 % | 88 % | 58 / 48 / 77 / 58 % |
| Alive after floor 8 | 44 % | 52 % | 42 % | 52 % | 21 / 15 / 8 / 19 % |
| Whole run (14 floors) finished | 13 of 48 | 9 of 48 (+1 at the time cap) | 12 of 48 | 13 of 48 | 3 / 2 / 0 / 3 of 48 |
| ½-hearts lost per ordinary room, floors 1-4 | 0.09 | 0.11 | 0.34 | 0.06 | 0.42 / 0.73 / 0.77 / 0.52 |
| Seconds per ordinary room, floors 1-4 | 5.8 | 6.0 | 4.7 | 5.3 | 9.1 / 8.6 / 6.1 / 7.9 |
| Median run (min) | 15.7 | 21.6 | 13.4 | 18.3 | 10.4 / 5.7 / 7.8 / 7.7 |
| Melee-only / ranged-only alive after floor 4 | 92 / 25 % | 88 / 21 % | 96 / 17 % | 83 / 38 % | plan: within 10 points |

- **The game got much easier for the bot since v0.15.** Survival after floor 8 is 23-37 points
  above the v0.15b band for every character and five times as many runs finish. The plan's rule
  ("a shift of more than 5 points is a balance PR of its own") is broken by every character. Part
  of it is v0.15p (three colleagues the norm, Mark's call: 16 seeds then gave 6-38 % after floor
  8), the rest is v0.16's weapons: the 18 melee weapons clear rooms in 0.67-0.80x the median time
  and the bot takes them.
- **Deaths are at the bosses**: 79 of 144 deaths in boss rooms, 33 champion, 32 ordinary. One
  wall stands out: floor 8 (De Cthulhu: 16 of the 21 deaths on that floor, the fight 30.5 s).
  Floors 12-14 have the Great ones at 48-108 s a fight, far over Mark's v0.5 limit of 30 s.
- **Melee beats ranged by 45-79 points to floor 4**, not within 10. A swing deals 1.5-2.2x a shot's
  damage per second (`swing.damage / swing.rate`, both on the same `fireRate`), hits everyone in
  its arc, never misses and swats shots; a melee-only bot kills a boss in 3.4-4.1 s, a ranged-only one in 9-13 s.
- **Weapons**: one dud above 1.4x (Birthday Cake, 1.58x), one bug that looks like a dud (Coffee
  Pods 1.74x for Mike only: a colleague standing on you cannot be hit by a lob), three melee
  weapons under 0.7x (Golf Umbrella 0.67, Guillotine Paper Cutter 0.68, Charger Brick 0.69).
  Melee weapons median 0.76x, shot weapons median 1.10x.
- **Statuses**: all nine new ones land; Deadline Panic almost never on colleagues (0.2-0.4 % of
  their time; only the Great Deadline gives it), Cake in 11 % of runs (a rare item). Monday on you
  0.1-0.4 % of combat time (cap 20 %); Toxic 8-13 % of all damage in a full Toxic build (cap 35 %).
  Two old statuses never land: Frozen Screen and Overheated (no Theme B item applies them, so the
  steam reaction is dead data).

## 1. Floors 1-4 per character (24 seeds, the kit)

The plan's grid: 24 seeds x 4 characters x floors 1-4. "c" a contact hit, "s" a shot (the
probe's attribution: the colleague touching you, else the nearest one with an attack).

| Character | Floor | reached | died | survive | ½-hearts per normal room | hits per normal room | s per normal room | ½-hearts per champion room | ½-hearts per boss | boss s | deaths there (room: cause) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Mike | 1 | 24 | 1 | 96 % | 0.10 | 0.10 | 4.3 | - | 0.70 | 9.5 | boss: boss_manager c 1 |
| Mike | 2 | 23 | 3 | 87 % | 0.12 | 0.18 | 5.4 | 0.56 | 0.30 | 8.3 | boss: boss_manager c 1, boss: boss_hr s 1, normal: de_developer c 1 |
| Mike | 3 | 20 | 2 | 90 % | 0.14 | 0.12 | 7.0 | 0.18 | 0.44 | 10.6 | boss: boss_ambitie c 2 |
| Mike | 4 | 18 | 0 | 100 % | 0.02 | 0.06 | 6.5 | 0.10 | 0.89 | 10.9 | - |
| Jonathan | 1 | 24 | 1 | 96 % | 0.12 | 0.15 | 4.3 | - | 0.17 | 12.9 | boss: boss_kater s 1 |
| Jonathan | 2 | 23 | 1 | 96 % | 0.24 | 0.23 | 5.6 | 1.12 | 0.20 | 11.9 | normal: de_developer c 1 |
| Jonathan | 3 | 22 | 3 | 86 % | 0.05 | 0.18 | 7.5 | 0.00 | 0.21 | 15.4 | normal: de_recruiter c 1, champion: de_recruiter c 1, boss: boss_klant s 1 |
| Jonathan | 4 | 19 | 0 | 100 % | 0.05 | 0.12 | 6.7 | 0.00 | 0.63 | 8.0 | - |
| Hank | 1 | 24 | 0 | 100 % | 0.10 | 0.16 | 3.8 | - | 0.58 | 5.5 | - |
| Hank | 2 | 24 | 1 | 96 % | 0.44 | 0.38 | 4.4 | 0.83 | 0.33 | 4.7 | boss: boss_hr s 1 |
| Hank | 3 | 23 | 1 | 96 % | 0.65 | 0.37 | 5.2 | 0.31 | 1.18 | 6.0 | boss: boss_klant s 1 |
| Hank | 4 | 22 | 3 | 86 % | 0.17 | 0.18 | 5.3 | 0.35 | 1.16 | 6.9 | normal: de_ambassadeur c 1, champion: de_ambassadeur c 1, boss: boss_purpose s 1 |
| Vera | 1 | 24 | 0 | 100 % | 0.06 | 0.09 | 4.5 | - | 0.46 | 12.0 | - |
| Vera | 2 | 24 | 2 | 92 % | 0.12 | 0.14 | 5.0 | 0.94 | 0.34 | 9.6 | boss: boss_ambitie c 1, normal: de_developer c 1 |
| Vera | 3 | 22 | 3 | 86 % | 0.03 | 0.13 | 6.0 | 0.36 | 0.00 | 8.9 | normal: de_jurist c 1, champion: de_postbode c 1, boss: boss_ambitie c 1 |
| Vera | 4 | 19 | 0 | 100 % | 0.02 | 0.14 | 5.8 | 0.08 | 0.32 | 9.3 | - |

Read: an ordinary room costs the bot almost nothing (0.02-0.65 half-hearts, Hank the most, he
fights at arm's length) and takes 4-7.5 s, inside Mark's "a room in about 5 s" from floor 1-2 and
a little over it on floors 3-4. Deaths on floors 1-4 are mostly bosses: De Manager on floors 1-3,
Ambitie on floor 3, Purpose on floor 4; the only ordinary colleague that kills more than once is
De Developer on floor 2 (contact).

## 2. The survival curve (48 seeds per character)

| Character | runs | timed out | rooms cleared to floor 4 (mean) | after 1 | after 2 | after 3 | after 4 | after 6 | after 8 | after 10 | after 12 | after 14 | median run (min) | deaths boss / champion / normal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mike | 48 | 0 | 18.6 | 96 % | 90 % | 77 % | 75 % | 67 % | 44 % | 42 % | 40 % | 27 % | 15.7 | 22 / 9 / 4 |
| Jonathan | 48 | 1 | 18.6 | 96 % | 92 % | 79 % | 75 % | 67 % | 52 % | 52 % | 38 % | 19 % | 21.6 | 25 / 6 / 7 |
| Hank | 48 | 0 | 20.5 | 100 % | 98 % | 96 % | 85 % | 65 % | 42 % | 42 % | 38 % | 25 % | 13.4 | 17 / 8 / 11 |
| Vera | 48 | 0 | 20.0 | 100 % | 96 % | 90 % | 88 % | 67 % | 52 % | 50 % | 44 % | 27 % | 18.3 | 15 / 10 / 10 |

Against the v0.15 bands in `tuning.md`:

| Character | v0.15b after 4 / 8 / finished (48 seeds) | v0.15p after 4 / 8 / finished (16 seeds) | **v0.16b after 4 / 8 / finished (48 seeds)** |
|---|---|---|---|
| Mike | 58 % / 21 % / 3 | 69 % / 38 % / 1 | **75 % / 44 % / 13** |
| Jonathan | 48 % / 15 % / 2 | 50 % / 31 % / 0 | **75 % / 52 % / 10** |
| Hank | 77 % / 8 % / 0 | 69 % / 6 % / 0 | **85 % / 42 % / 12** |
| Vera | 58 % / 19 % / 3 | 56 % / 31 % / 0 | **88 % / 52 % / 13** |

No character's curve is much steeper than the others any more: the four lie within 13 points of
each other at every floor (Hank and Vera hold best to floor 4, Jonathan and Vera to floor 8).
v0.15's outlier, Hank falling to 6-8 % after floor 8, is gone (42 %). Every character is far
above the v0.15 band, which is the main finding of this pass (§8, proposal 1).

## 3. Per floor and the causes of death

| Floor | reached | died | survive | ½-hearts per normal room | s per normal room | ½-hearts per boss | boss s | main causes |
|---|---|---|---|---|---|---|---|---|
| 1 | 192 | 4 | 98 % | 0.13 | 4.2 | 0.46 | 10.3 | boss_manager (contact) 3, boss_kater (shot) 1 |
| 2 | 188 | 8 | 96 % | 0.24 | 5.3 | 0.37 | 8.6 | de_developer (contact) 4, boss_hr (shot) 2, boss_manager (contact) 1 |
| 3 | 180 | 16 | 91 % | 0.21 | 6.3 | 0.67 | 10.6 | boss_ambitie (contact) 5, de_postbode (contact) 2, boss_manager (contact) 2 |
| 4 | 164 | 9 | 95 % | 0.11 | 5.8 | 0.67 | 9.2 | boss_purpose (contact) 4, de_ambassadeur (contact) 3, boss_purpose (shot) 2 |
| 5 | 155 | 7 | 95 % | 0.17 | 8.4 | 0.30 | 12.7 | boss_klant (shot) 1, de_printer (contact) 1, boss_manager (contact) 1 |
| 6 | 148 | 21 | 86 % | 0.20 | 9.3 | 0.41 | 12.2 | de_developer (shot) 2, boss_printer (contact) 2, boss_ambitie (contact) 2 |
| 7 | 127 | 15 | 88 % | 0.11 | 9.3 | 1.23 | 17.5 | boss_manager (contact) 4, boss_cto (contact) 2, de_consultant (shot) 2 |
| 8 | 112 | 21 | 81 % | 0.21 | 9.6 | 0.85 | 30.5 | boss_cthulhu (contact) 12, boss_cthulhu (shot) 4, de_stagiair (contact) 2 |
| 9 | 91 | 0 | 100 % | 0.12 | 11.0 | 0.33 | 12.9 | - |
| 10 | 91 | 2 | 98 % | 0.10 | 10.9 | 0.44 | 14.8 | great_meeting (contact) 1, de_recruiter (contact) 1 |
| 11 | 89 | 4 | 96 % | 0.07 | 13.0 | 0.30 | 13.5 | de_jurist (shot) 1, great_deepsea (contact) 1, de_jurist (contact) 1 |
| 12 | 85 | 8 | 89 % | 0.09 | 21.1 | 0.91 | 48.4 | great_deadline (contact) 4, de_jurist (shot) 1, great_deepsea (contact) 1 |
| 13 | 76 | 8 | 89 % | 0.29 | 15.9 | 1.43 | 55.9 | great_deadline (contact) 4, great_deepsea (contact) 2, great_deadline (shot) 1 |
| 14 | 68 | 21 | 69 % | 0.12 | 13.4 | 3.26 | 108.3 | great_deepsea (contact) 7, great_deadline (contact) 3, great_deadline (shot) 2 |

| Cause (last hit) | deaths | Mike | Jonathan | Hank | Vera | floors |
|---|---|---|---|---|---|---|
| boss_manager (contact) | 12 | 4 | 3 | 3 | 2 | 1:3, 2:1, 3:2, 5:1, 7:4, 8:1 |
| boss_cthulhu (contact) | 12 | 3 | 3 | 4 | 2 | 8:12 |
| great_deepsea (contact) | 11 | 3 | 6 | 1 | 1 | 11:1, 12:1, 13:2, 14:7 |
| great_deadline (contact) | 11 | 1 | 4 | 1 | 5 | 12:4, 13:4, 14:3 |
| boss_ambitie (contact) | 8 | 4 | 1 | 0 | 3 | 2:1, 3:5, 6:2 |
| de_consultant (shot) | 5 | 2 | 0 | 2 | 1 | 6:2, 7:2, 8:1 |
| de_developer (contact) | 5 | 1 | 2 | 1 | 1 | 2:4, 6:1 |
| de_consultant (contact) | 5 | 1 | 0 | 0 | 4 | 5:1, 6:2, 7:2 |
| boss_hr (shot) | 4 | 1 | 1 | 2 | 0 | 2:2, 3:1, 6:1 |
| great_meeting (contact) | 4 | 1 | 0 | 0 | 3 | 10:1, 13:1, 14:2 |
| boss_cthulhu (shot) | 4 | 1 | 1 | 1 | 1 | 8:4 |
| boss_purpose (contact) | 4 | 1 | 1 | 1 | 1 | 4:4 |

Read: floors 1-7 lose 2-14 % each, floor 8 19 % (De Cthulhu: 16 of its 21 deaths, a 30.5 s fight
against 9-17 s for the bosses before it), floor 9 nobody, and the Great ones on floors 12-14 take
48-108 s a fight; floors 12-14 end 37 runs. Ordinary rooms stay cheap everywhere (0.07-0.29 half-hearts);
they get slower with depth (4 s on floor 1 to 11-21 s on floors 9-12). The champion rooms kill 33
runs over all floors, ordinary rooms 32, bosses 79.

## 4. Melee-only against ranged-only (floors 1-4, 24 seeds)

`--build=melee`: only the kit's swing, pedestals with a shot weapon left on the floor, the bot
closes in and never fires unless a swing is in reach (so it never shoots). `--build=ranged`: the
kit without its swing, swing pedestals left, the shooting bot. `kit+closein`: the normal kit
played by the bot that closes in (SimBot `melee`), shooting when nothing is in reach.

| Character | Build | runs | alive after 1 | after 2 | after 3 | after 4 | ½-hearts per normal room, 1-4 | s per normal room, 1-4 | ½-hearts per boss | boss s | deaths on floors 1-4: boss / champion / normal | player projectiles (melee build) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mike | kit | 24 | 96 % | 83 % | 75 % | 75 % | 0.09 | 5.8 | 0.58 | 9.8 | 5 / 0 / 1 |  |
| Mike | kit+closein | 24 | 100 % | 92 % | 79 % | 71 % | 0.30 | 3.8 | 0.49 | 5.4 | 4 / 1 / 2 |  |
| Mike | melee | 24 | 100 % | 92 % | 92 % | 92 % | 0.12 | 3.7 | 0.42 | 4.1 | 0 / 1 / 1 | 760 |
| Mike | ranged | 24 | 83 % | 67 % | 33 % | 25 % | 0.34 | 5.0 | 1.41 | 11.0 | 12 / 1 / 5 |  |
| Jonathan | kit | 24 | 96 % | 92 % | 79 % | 79 % | 0.11 | 6.0 | 0.30 | 12.1 | 2 / 1 / 2 |  |
| Jonathan | kit+closein | 24 | 88 % | 83 % | 58 % | 58 % | 0.20 | 3.5 | 0.39 | 5.2 | 4 / 1 / 5 |  |
| Jonathan | melee | 24 | 96 % | 96 % | 92 % | 88 % | 0.07 | 3.4 | 0.19 | 4.1 | 1 / 1 / 1 | 673 |
| Jonathan | ranged | 24 | 96 % | 58 % | 42 % | 21 % | 0.49 | 5.2 | 0.83 | 11.9 | 8 / 3 / 8 |  |
| Hank | kit | 24 | 100 % | 96 % | 92 % | 79 % | 0.34 | 4.7 | 0.79 | 5.7 | 3 / 1 / 1 |  |
| Hank | kit+closein | 24 | 100 % | 96 % | 79 % | 71 % | 0.54 | 4.3 | 0.87 | 4.3 | 5 / 0 / 2 |  |
| Hank | melee | 24 | 100 % | 96 % | 96 % | 96 % | 0.19 | 3.6 | 0.40 | 3.4 | 1 / 0 / 0 | 706 |
| Hank | ranged | 24 | 100 % | 75 % | 25 % | 17 % | 1.17 | 5.1 | 2.88 | 9.1 | 9 / 2 / 9 |  |
| Vera | kit | 24 | 100 % | 92 % | 79 % | 79 % | 0.06 | 5.3 | 0.29 | 10.1 | 2 / 1 / 2 |  |
| Vera | kit+closein | 24 | 100 % | 96 % | 79 % | 79 % | 0.05 | 3.2 | 0.24 | 4.6 | 1 / 1 / 3 |  |
| Vera | melee | 24 | 100 % | 92 % | 92 % | 83 % | 0.11 | 3.0 | 0.13 | 3.8 | 0 / 2 / 2 | 573 |
| Vera | ranged | 24 | 100 % | 79 % | 42 % | 38 % | 0.41 | 5.3 | 1.05 | 12.6 | 7 / 3 / 5 |  |

"Player projectiles (melee build)": every projectile the player spawned in the melee-only runs. The
bot holds fire unless a swing is in reach, checked before the tick's move, so a shot can slip out
when the move takes the colleague out of reach; a swing's own wave or shockwave (Hank's keyboard,
the Office Plant) is a projectile too. The melee rows are the re-measured ones (agy's review).

Read: the plan's test ("a melee-only run reaches floor 4 as often as a ranged-only run, within 10
points") fails by 45-79 points. Melee-only reaches floor 4 in 83-96 % of runs, ranged-only in
17-38 %. The difference is the bosses: 3.4-4.1 s a boss with the swing, 9-13 s with shots, and
the ranged runs lose 0.8-2.9 half-hearts per boss against 0.1-0.4. Hank's ranged row is his kit's
stats (range x0.38, fire rate x0.62): a ranged Hank is not a build anyone plays. Two side results:

- The normal kit (the survival curve's bot) keeps its distance and only swings what walks into
  reach; it is not the strongest way to play these kits. Played by the bot that closes in, the
  rooms are 0.4-2.5 s faster and the bosses about twice as fast (Hank 1.3x), but it takes more hits on the way in, so
  survival to floor 4 stays within the noise of the kit's (58-79 % against 75-79 %).
- Melee-only survives better than the kit that also takes shot weapons (83-96 % against 75-79 %).
  Likely reason (not isolated): several shot weapons trade damage or fire rate for their effect
  (Staple Gun damage x0.55, Birthday Cake fire rate x0.6) and a swing's damage and tempo follow the
  same stats, so taking them weakens the swing.

Every character starts with a swing, so a ranged-only run does not happen in normal play; the
test measures forced builds only.

## 5. Statuses: how often each lands and how long it is on

(Re-measured after agy's review of #120: the first version counted by enemy slot, and the sim
compacts its enemy pool inside a tick, so landings and the damage total were inflated. Uptimes
were right then too.)

Over the 192 kit runs (all floors; combat time only, doors shut). "Landings" counts a status going
from off to on on one colleague (a refresh of one already on is not a landing). Weekend and
Deadline on colleagues are mostly the colleagues' own (the Influencer's and Marketeer's rally, the
Great Deadline), not the player's.

| Status | Mike: landings / min, on % of colleague-time | Jonathan: landings / min, on % of colleague-time | Hank: landings / min, on % of colleague-time | Vera: landings / min, on % of colleague-time | runs with at least one landing |
|---|---|---|---|---|---|
| slow | 9.1, 14.2 % | 9.1, 15.8 % | 7.1, 9.8 % | 9.8, 17.1 % | 60 % |
| freeze | 0.0, 0.0 % | 0.0, 0.0 % | 0.0, 0.0 % | 0.0, 0.0 % | 0 % |
| burn | 0.0, 0.0 % | 0.0, 0.0 % | 0.0, 0.0 % | 0.0, 0.0 % | 0 % |
| wet | 12.4, 38.1 % | 9.6, 20.6 % | 14.0, 27.3 % | 10.1, 23.2 % | 79 % |
| shock | 5.1, 6.9 % | 7.5, 10.3 % | 9.6, 10.2 % | 6.8, 9.5 % | 36 % |
| charm | 2.4, 2.6 % | 2.4, 2.2 % | 5.4, 5.9 % | 3.0, 2.7 % | 51 % |
| fear | 4.2, 5.7 % | 4.0, 6.8 % | 1.3, 1.1 % | 1.5, 3.1 % | 11 % |
| corrupt | 3.4, 5.8 % | 1.4, 2.0 % | 0.4, 0.7 % | 0.7, 1.2 % | 11 % |
| monday (v0.16) | 5.7, 13.9 % | 2.9, 9.3 % | 3.3, 4.5 % | 3.0, 7.7 % | 30 % |
| weekend (v0.16) | 1.1, 2.4 % | 1.2, 2.5 % | 0.8, 1.4 % | 0.9, 1.8 % | 79 % |
| toxic (v0.16) | 4.4, 11.2 % | 6.0, 19.0 % | 6.2, 8.6 % | 6.6, 12.7 % | 48 % |
| deadline (v0.16) | 0.1, 0.3 % | 0.1, 0.2 % | 0.3, 0.4 % | 0.1, 0.2 % | 29 % |
| meeting (v0.16) | 8.8, 6.7 % | 2.9, 2.0 % | 7.3, 4.5 % | 5.7, 3.6 % | 40 % |
| cc (v0.16) | 13.5, 34.6 % | 11.0, 25.5 % | 20.5, 30.3 % | 11.9, 21.6 % | 74 % |
| ooo (v0.16) | 2.0, 0.9 % | 2.2, 0.8 % | 5.6, 2.6 % | 1.9, 0.8 % | 32 % |
| cake (v0.16) | 4.8, 2.0 % | 23.9, 13.9 % | 9.5, 4.9 % | 18.2, 11.7 % | 11 % |
| jam (v0.16) | 7.8, 11.0 % | 7.0, 12.1 % | 6.2, 7.3 % | 7.4, 10.2 % | 49 % |

| Status on you (floors 1-4) | Mike: on % of combat time, landings / min | Jonathan: on % of combat time, landings / min | Hank: on % of combat time, landings / min | Vera: on % of combat time, landings / min |
|---|---|---|---|---|
| monday | 0.2 % (0.2 % w/o counters), 0.06 / min | 0.1 % (0.1 % w/o counters), 0.03 / min | 0.4 % (0.5 % w/o counters), 0.15 / min | 0.1 % (0.1 % w/o counters), 0.03 / min |
| weekend | 1.7 % (1.7 % w/o counters), 0.40 / min | 0.6 % (0.6 % w/o counters), 0.15 / min | 1.5 % (1.5 % w/o counters), 0.21 / min | 0.8 % (0.8 % w/o counters), 0.19 / min |
| toxic | 0.0 % (0.0 % w/o counters), 0.02 / min | 0.0 % (0.0 % w/o counters), 0.01 / min | 0.4 % (0.4 % w/o counters), 0.13 / min | 0.0 % (0.0 % w/o counters), 0.00 / min |
| deadline | 0.0 % (0.0 % w/o counters), 0.01 / min | 0.0 % (0.0 % w/o counters), 0.00 / min | 0.0 % (0.0 % w/o counters), 0.00 / min | 0.3 % (0.3 % w/o counters), 0.00 / min |

| Status on you (floors 1-8) | Mike: on % of combat time, landings / min | Jonathan: on % of combat time, landings / min | Hank: on % of combat time, landings / min | Vera: on % of combat time, landings / min |
|---|---|---|---|---|
| monday | 0.2 % (0.2 % w/o counters), 0.04 / min | 0.2 % (0.1 % w/o counters), 0.03 / min | 0.3 % (0.4 % w/o counters), 0.09 / min | 0.1 % (0.1 % w/o counters), 0.01 / min |
| weekend | 3.0 % (3.0 % w/o counters), 0.41 / min | 1.0 % (1.0 % w/o counters), 0.18 / min | 2.5 % (2.5 % w/o counters), 0.37 / min | 2.0 % (2.0 % w/o counters), 0.32 / min |
| toxic | 0.0 % (0.0 % w/o counters), 0.01 / min | 0.2 % (0.2 % w/o counters), 0.03 / min | 0.2 % (0.2 % w/o counters), 0.07 / min | 0.0 % (0.0 % w/o counters), 0.00 / min |
| deadline | 0.4 % (0.4 % w/o counters), 0.03 / min | 0.3 % (0.3 % w/o counters), 0.01 / min | 0.0 % (0.0 % w/o counters), 0.01 / min | 0.4 % (0.4 % w/o counters), 0.00 / min |

"w/o counters": per status, the combat time in which nothing carried makes you immune to it or
shortens it on you (`status_mods` immune / self_time: the Pyjama Top, the Dust Mask, the Four-Day
Week); the Coffee Pot is an active item and the bot never uses one.

Read:

- All nine v0.16 statuses land. CC'd (on 22-35 % of colleague time) and Paper Jam (7-12 %) are
  the busiest new ones, with the old Coffee Spilled (wet, 21-38 %). Monday Morning is on
  colleagues 5-14 % of their time, Toxic 9-19 %.
- Deadline Panic almost never: 0.2-0.4 % of colleague time, and on you 0-0.4 %: the Great Deadline
  only appears from floor 12 and the Deadline Headband (rare) only works below two hearts.
- Cake in the Canteen lands in 11 % of runs (the Birthday Cake and the Paper Crown are rare: the
  cake is a treasure, boss and shop item), but when it is there it is on colleagues up to 14 % of
  their time.
- Out of Office is short by design (a hit ends it): 0.8-2.6 % of colleague time.
- Frozen Screen and Overheated never land: no Theme B item applies `freeze` or `burn`, so the
  burn + wet reaction (steam) never fires.
- On you: Monday Morning 0.1-0.4 % of combat time on floors 1-8 (the plan's limit: 20 %), Toxic
  0-0.3 %, Weekend 1-3.6 %. The bot sidesteps every shot that comes within 30 units, so it is hit
  by few Monday tickets and coffee rings; a human will see more. The limit holds with a wide margin.

## 6. Toxic in a full Toxic build

The plan's limit: Toxic at most 35 % of all damage in a full Toxic build. The build: Gossip Mill,
Forgotten Lunchbox and the Neglected Office Plant from the start (Mike with his kit, and the bare
player in god mode so every run goes the whole way). Toxic's share is the damage its ticks deal
(dps x stacks x damage x the colleague's damage-taken factor, capped at its hit points).

| Run | runs | damage dealt | of which Toxic ticks | share | alive after 4 / 8 |
|---|---|---|---|---|---|
| toxic_c0 | 24 | 745811 | 98757 | 13.2 % | 100 % / 92 % |
| toxic_c1 | 24 | 216021 | 17977 | 8.3 % | 58 % / 25 % |

Read: 8-13 %, far under the limit. Mike's Toxic build is weaker than his normal one (58 % alive
after floor 4 against 75 %): the two Toxic shot weapons are 0.95-1.10x the median and the Office
Plant only adds to his swing (carried swings merge number by number, the best wins, and every
swing's status is kept), but the Lunchbox slows fire and swing alike to 0.75x.

## 7. Every weapon on its own (66 weapons, 12 seeds per character, floors 1-4)

The forced-build probe of v0.16d with more seeds (12 per character instead of 3, floors 1-4
instead of 1) and per character (that character's stats, without its kit). Seconds to clear an
ordinary room in god mode, and the ratio to that character's median weapon (5.2-5.3 s). The flag
uses this pass's band, 0.7x-1.4x; the plan's own band is 0.6x-1.6x.

| Weapon | kind | v0.16 | Mike s (x median) | Jonathan s (x median) | Hank s (x median) | Vera s (x median) | mean x | flag |
|---|---|---|---|---|---|---|---|---|
| Golf Umbrella | melee | yes | 3.5 (0.67) | 3.3 (0.63) | 3.9 (0.73) | 3.4 (0.66) | 0.67 | FAST <0.7 |
| Guillotine Paper Cutter | melee |  | 3.5 (0.68) | 3.2 (0.62) | 3.9 (0.74) | 3.5 (0.67) | 0.68 | FAST <0.7 |
| Charger Brick | melee | yes | 3.6 (0.69) | 3.3 (0.64) | 4.0 (0.76) | 3.6 (0.69) | 0.69 | FAST <0.7 |
| Lost-and-Found Umbrella | melee |  | 3.7 (0.71) | 3.4 (0.65) | 4.1 (0.78) | 3.7 (0.70) | 0.71 | outside for 1 character(s) |
| Steel Ruler | melee | yes | 3.7 (0.70) | 3.4 (0.66) | 4.2 (0.79) | 3.7 (0.70) | 0.71 | outside for 1 character(s) |
| Monitor Arm | melee | yes | 3.7 (0.71) | 3.5 (0.66) | 4.1 (0.78) | 3.7 (0.72) | 0.72 | outside for 1 character(s) |
| Telescopic Pointer | melee |  | 3.8 (0.73) | 3.5 (0.67) | 4.3 (0.80) | 3.8 (0.73) | 0.73 | outside for 1 character(s) |
| Badge Reel | melee | yes | 3.8 (0.73) | 3.5 (0.67) | 4.4 (0.83) | 3.7 (0.72) | 0.74 | outside for 1 character(s) |
| CC: Everyone | shot |  | 3.9 (0.75) | 3.7 (0.72) | 4.1 (0.77) | 3.8 (0.73) | 0.74 |  |
| Split Keyboard | melee | yes | 3.9 (0.75) | 3.6 (0.69) | 4.5 (0.84) | 3.9 (0.74) | 0.75 | outside for 1 character(s) |
| Lanyard Lasso | melee |  | 3.9 (0.75) | 3.6 (0.70) | 4.4 (0.83) | 3.9 (0.75) | 0.76 | outside for 1 character(s) |
| Neglected Office Plant | melee | yes | 3.9 (0.75) | 3.6 (0.69) | 4.5 (0.85) | 3.9 (0.75) | 0.76 | outside for 1 character(s) |
| Canteen Tray | melee | yes | 3.9 (0.75) | 3.6 (0.70) | 4.5 (0.85) | 3.9 (0.75) | 0.76 | outside for 1 character(s) |
| Handset on a Coiled Cord | melee | yes | 4.0 (0.76) | 3.7 (0.71) | 4.4 (0.83) | 3.9 (0.75) | 0.76 |  |
| Clipboard | melee | yes | 3.9 (0.76) | 3.6 (0.70) | 4.7 (0.88) | 3.9 (0.75) | 0.77 | outside for 1 character(s) |
| Sticky Note Pad | shot | yes | 4.1 (0.79) | 3.9 (0.76) | 4.1 (0.77) | 4.0 (0.77) | 0.77 |  |
| Reply-All Ray | shot |  | 4.1 (0.78) | 3.7 (0.71) | 4.6 (0.87) | 3.9 (0.75) | 0.78 |  |
| Travel Mug | melee | yes | 4.0 (0.77) | 3.7 (0.71) | 4.6 (0.87) | 3.9 (0.76) | 0.78 |  |
| Tape Dispenser | melee | yes | 4.1 (0.78) | 3.7 (0.71) | 4.6 (0.87) | 4.0 (0.77) | 0.78 |  |
| Heavy Hole Punch | melee | yes | 4.1 (0.78) | 3.7 (0.71) | 4.6 (0.87) | 4.0 (0.77) | 0.78 |  |
| Loose Numpad | melee | yes | 4.0 (0.77) | 3.7 (0.71) | 4.7 (0.88) | 4.0 (0.77) | 0.78 |  |
| Lever-Arch File | melee | yes | 4.1 (0.78) | 3.7 (0.71) | 4.6 (0.86) | 4.0 (0.78) | 0.78 |  |
| Swivel Chair | melee | yes | 4.1 (0.79) | 3.8 (0.72) | 4.7 (0.88) | 4.1 (0.78) | 0.79 |  |
| Desk Stapler | melee | yes | 4.1 (0.78) | 3.8 (0.74) | 4.7 (0.89) | 4.1 (0.80) | 0.80 |  |
| Label Printer | shot | yes | 4.3 (0.82) | 4.0 (0.77) | 4.8 (0.90) | 4.2 (0.82) | 0.83 |  |
| Tentacle Arm | shot |  | 4.5 (0.86) | 4.3 (0.82) | 3.9 (0.74) | 4.7 (0.90) | 0.83 |  |
| Laser Pointer | shot |  | 4.5 (0.87) | 4.3 (0.83) | 5.0 (0.94) | 4.5 (0.86) | 0.87 |  |
| Webcam Light | shot | yes | 4.5 (0.85) | 4.3 (0.82) | 5.1 (0.97) | 4.5 (0.87) | 0.88 |  |
| Print Queue | shot | yes | 4.9 (0.93) | 4.7 (0.91) | 5.0 (0.93) | 4.7 (0.91) | 0.92 |  |
| Shredder Blunderbuss | shot |  | 4.5 (0.87) | 4.3 (0.82) | 6.0 (1.14) | 4.6 (0.88) | 0.93 |  |
| Boomerang Mug | shot |  | 5.0 (0.96) | 4.7 (0.91) | 4.9 (0.93) | 4.9 (0.94) | 0.94 |  |
| Forgotten Lunchbox | shot | yes | 4.9 (0.94) | 4.9 (0.93) | 5.3 (0.99) | 4.9 (0.95) | 0.95 |  |
| Escalation | shot |  | 5.2 (1.00) | 5.2 (1.00) | 5.1 (0.97) | 5.3 (1.02) | 1.00 |  |
| Tentacle Mouse | shot |  | 5.2 (1.00) | 5.4 (1.03) | 5.5 (1.03) | 5.2 (1.00) | 1.01 |  |
| Stress Ball | shot | yes | 5.4 (1.03) | 5.2 (1.00) | 5.5 (1.04) | 5.2 (1.00) | 1.02 |  |
| Flip-Chart Stand | melee | yes | 5.4 (1.04) | 5.2 (1.00) | 5.5 (1.04) | 5.2 (1.01) | 1.02 |  |
| Reply All | shot |  | 5.5 (1.05) | 5.3 (1.02) | 5.2 (0.98) | 5.5 (1.06) | 1.03 |  |
| Box of Rubber Bands | shot |  | 5.4 (1.03) | 5.3 (1.02) | 5.5 (1.03) | 5.4 (1.03) | 1.03 |  |
| Spaghetti Code | shot |  | 5.7 (1.08) | 5.4 (1.04) | 5.4 (1.02) | 5.6 (1.07) | 1.05 |  |
| Paper Plane | shot | yes | 5.5 (1.06) | 5.5 (1.05) | 5.7 (1.07) | 5.4 (1.04) | 1.06 |  |
| Mulder | shot |  | 5.7 (1.08) | 5.5 (1.06) | 5.4 (1.01) | 5.6 (1.07) | 1.06 |  |
| Company Phone | shot |  | 5.6 (1.08) | 5.5 (1.06) | 5.5 (1.04) | 5.6 (1.07) | 1.06 |  |
| Mechanical Keyboard | shot |  | 5.7 (1.08) | 5.4 (1.04) | 5.5 (1.04) | 5.7 (1.09) | 1.07 |  |
| Gossip Mill | shot | yes | 5.9 (1.14) | 5.7 (1.09) | 5.7 (1.06) | 5.8 (1.11) | 1.10 |  |
| Filthy Board Eraser | shot |  | 5.8 (1.11) | 5.8 (1.11) | 5.5 (1.04) | 6.0 (1.16) | 1.11 |  |
| Finger Pointer | shot |  | 5.8 (1.10) | 5.9 (1.13) | 5.7 (1.07) | 5.9 (1.13) | 1.11 |  |
| Automatic Reply | shot |  | 5.9 (1.13) | 5.9 (1.13) | 5.6 (1.05) | 6.0 (1.15) | 1.11 |  |
| Fibre Optic | shot |  | 5.9 (1.12) | 5.8 (1.12) | 5.7 (1.07) | 5.9 (1.14) | 1.11 |  |
| Staple Gun | shot |  | 5.8 (1.12) | 6.0 (1.15) | 5.4 (1.02) | 6.2 (1.18) | 1.12 |  |
| Receipt Roll | shot | yes | 5.8 (1.10) | 5.6 (1.08) | 6.3 (1.18) | 5.9 (1.13) | 1.13 |  |
| Backdoor | shot |  | 6.0 (1.15) | 5.8 (1.12) | 5.6 (1.05) | 6.2 (1.18) | 1.13 |  |
| Third Eye | shot |  | 5.9 (1.14) | 5.8 (1.11) | 5.7 (1.08) | 6.2 (1.19) | 1.13 |  |
| Void Halo | shot |  | 5.9 (1.14) | 6.0 (1.15) | 5.8 (1.09) | 6.0 (1.14) | 1.13 |  |
| Gills | shot |  | 6.1 (1.17) | 6.0 (1.15) | 5.6 (1.06) | 6.1 (1.18) | 1.14 |  |
| Hold Music | shot |  | 6.1 (1.17) | 5.9 (1.14) | 5.7 (1.08) | 6.2 (1.19) | 1.14 |  |
| Monday Mail | shot | yes | 6.0 (1.15) | 5.9 (1.14) | 5.8 (1.10) | 6.2 (1.19) | 1.14 |  |
| Spilled Coffee | shot |  | 6.1 (1.18) | 5.9 (1.14) | 5.8 (1.10) | 6.0 (1.16) | 1.14 |  |
| Second Shadow | shot |  | 6.1 (1.16) | 6.1 (1.17) | 5.9 (1.11) | 6.1 (1.18) | 1.15 |  |
| Power Surge | shot |  | 6.1 (1.17) | 6.2 (1.19) | 5.8 (1.09) | 6.3 (1.21) | 1.17 |  |
| Callback Request | shot |  | 6.2 (1.19) | 6.1 (1.17) | 6.1 (1.14) | 6.1 (1.16) | 1.17 |  |
| Recursive Ticket | shot |  | 6.1 (1.17) | 6.2 (1.19) | 5.9 (1.11) | 6.2 (1.20) | 1.17 |  |
| Calendar Invite | shot | yes | 6.3 (1.21) | 6.3 (1.20) | 5.8 (1.09) | 6.2 (1.19) | 1.17 |  |
| Eyes Everywhere | shot |  | 6.3 (1.21) | 6.2 (1.18) | 5.8 (1.10) | 6.3 (1.22) | 1.18 |  |
| Tape Roll | shot | yes | 6.3 (1.20) | 6.4 (1.22) | 6.1 (1.15) | 6.2 (1.19) | 1.19 |  |
| Coffee Pods | shot | yes | 9.1 (1.74) | 5.4 (1.03) | 5.7 (1.07) | 5.4 (1.04) | 1.22 | outside for 1 character(s) |
| Birthday Cake | shot | yes | 8.2 (1.58) | 8.2 (1.57) | 8.3 (1.57) | 8.3 (1.60) | 1.58 | SLOW >1.4 |
| **median** | | | 5.2 | 5.2 | 5.3 | 5.2 | | |

Read:

- The two kinds sit apart: the 22 melee weapons median 0.76x (0.67-1.02), the 44 shot weapons
  median 1.10x (0.74-1.58). Only the Flip-Chart Stand (a held swing, 1.02x) is a melee weapon at
  the shot weapons' pace.
- Inside the plan's band (0.6-1.6x) every weapon passes; the Birthday Cake (1.58x) is at its edge.
- Above 1.4x: the **Birthday Cake** (1.57-1.60x for every character; its lob lures, deals 0.6 of
  a hit and the item slows your fire to 0.6).
- **Coffee Pods** are 1.03-1.07x for Jonathan, Hank and Vera but 1.74x for Mike: on one seed
  (20261228) a De Scrum Master with 2 of its 17 hit points stood on the bot for the rest of the
  12 minutes. A lob picks its colleague in a 25-degree cone at least 1 unit away and lands at least
  24 units out, so a colleague standing on you is never hit by a lob (`core/modules/lob.gd`
  `on_spawn`). In god mode that is a stall; in a real run that colleague's contact hits make the
  player step away, but it is a softlock risk for every lob weapon (rule 7).
- Under 0.7x: Golf Umbrella 0.67, Guillotine Paper Cutter 0.68, Charger Brick 0.69 (the three
  longest reaches, 82-100 units).

## 8. Proposals (none merged; Mark decides, each with its default)

**Taken in v0.16d** (Mark, 24 Dec 2026: "ja, go"): 1, 2, 3, 4, 5 (the test, no numbers), 7, 8 and
9 as their defaults; 6 left as its default says. Re-measured on 48 seeds per character in
`docs/reference/tuning.md` (v0.16d), which also explains the 90-minute run of §9.

Each tried change ran in a scratch worktree with only that change, on the same seeds as the
baseline above; "measured" means these runs, 24 seeds per character unless said.

1. **Back towards the v0.15 band: `balance.cfg [enemies] boss_hp_mult` 1.0 → 1.3, with
   `[enemy_hp] boss_cthulhu` 1.0 → 0.75.** Most deaths are at bosses and the bosses of floors
   1-7 die in 9-18 s, well under Mark's 30 s, so there is room. Measured (floors 1-14, 24 seeds x
   4, the Great Deep and the Great Deadline at 0.5 in the same run):

   | Character | v0.16b after 2 / 4 / 8 / 14 | boss x1.3 after 2 / 4 / 8 / 14 |
   |---|---|---|
   | Mike | 83 / 75 / 46 / 33 % | 79 / 58 / 33 / 17 % |
   | Jonathan | 92 / 79 / 58 / 21 % | 88 / 67 / 42 / 21 % |
   | Hank | 96 / 79 / 25 / 8 % | 92 / 83 / 38 / 17 % |
   | Vera | 92 / 79 / 46 / 25 % | 88 / 62 / 42 / 38 % |

   Effect: alive after floor 4 about 10 points lower on average (Mike and Vera -17, Hank +4:
   noise), after floor 8 about 5 lower; bosses on floors 1-6 take 10-13 s instead of 9-13 s; the
   floor-8 deaths fall from 11 to 7 of 96 (De Cthulhu at 0.75 x 1.3 = 0.98 of its hit points, the
   wall softer); whole runs finished unchanged (21 against 22 of 96). That closes about half the
   gap to v0.15b after floor 4, less after floor 8. **Default: take it** (boss x1.3, De Cthulhu
   0.75), and let Mark's playtest say whether floors 5-8 need `[floor_hp]` too.

2. **The Great ones' length (floors 12-14: 48-108 s a fight, limit 30 s).** Tried: `[enemy_hp]
   great_deepsea` and `great_deadline` 0.5 (on top of x1.3 above). Floor 13 went from 54 to 37 s;
   floor 14 did not get shorter (124 → 142 s; its fights include the Great Meeting, left at 1.0
   x1.3). **Default: `great_deepsea`, `great_deadline` and `great_meeting` 0.5** (expected: floors
   12-14 at roughly 35-70 s, still above 30 s; to reach 30 s they need about 0.3, which makes the
   final floors the easiest; Mark's call).

3. **Lob point-blank fix (code, `core/modules/lob.gd`):** a colleague within 24 + `landRadius`
   units counts as a target whatever the angle, and one closer than 1 unit takes the aim's
   direction. Measured (weapon probe, 12 seeds x 4): Coffee Pods 1.74 / 1.03 / 1.07 / 1.04x →
   1.04 / 1.01 / 1.06 / 1.01x, the stall gone; the other lob weapons unchanged in that run.
   **Default: take it** (a bug fix; it also removes the softlock risk).

4. **Birthday Cake: `landDamage` 0.6 → 1.0** (`themes/b_helpdesk/items/b_verjaardagstaart.json`).
   Measured: 1.57-1.60x → 1.09-1.18x (mean 1.58 → 1.12x); it stays the slowest lob, its lure
   unchanged. **Default: take it.**

5. **Melee against ranged (the plan's 10-point test):** neither side's obvious knob closes a
   45-79 point gap. Measured: every swing's `damage` x0.75 (27 items) took melee-only to floor 4
   from 92 / 88 / 96 / 83 % to 75 / 79 / 96 / 75 % (about -8 points) and moved the kit's curve only
   within the noise; `[player] range` 280 → 340 moved ranged-only from 25 / 21 / 17 / 38 % to
   42 / 33 / 17 / 25 % (about +4, noise). The gap is the swing's defence (it swats shots, and a
   colleague in reach dies before it hits back), not its numbers. **Default: no number changes;
   change the §6 test** to what a run can be (every character carries a swing): the kit plus a
   melee weapon against the kit plus a shot weapon, within 10 points. If Mark wants pure shot
   builds to be viable, the lever is a shot-only damage factor (`[player] shot_damage_mult`,
   about 1.3 to bring the shot weapons from 1.10x towards 0.9x the median), which needs a small
   Core change and was not measured.

6. **The three fastest melee weapons (under 0.7x):** Golf Umbrella `swing.damage` 2.0 → 1.8,
   Guillotine Paper Cutter 3.0 → 2.7, Charger Brick 2.6 → 2.35 (each x0.9). Measured: 0.67 →
   0.69, 0.68 → 0.69, 0.69 → 0.71x: almost nothing, because an ordinary colleague dies to a few
   swings either way and the time is the walk in. Reach would move them, damage does not; they
   are inside the plan's band and rule 7 says overpowered is a feature. **Default: leave them.**

7. **Toxic: `core/data/statuses.json` toxic `dps` 0.12 → 0.18** (per stack, x your damage).
   Measured (the full Toxic build, floors 1-8): Toxic's share 8.3 → 10.0 % of all damage for Mike,
   13.2 → 14.5 % for the bare player in god mode; Mike alive after floor 4 58 → 62 %, after 8
   25 → 29 % (both within the noise). The 35 % limit is far away; this makes the Toxic items pull
   a little more weight. **Default: take it** (0.18); 0.25 would be the next step (expected about
   12-17 %, not measured).

8. **Deadline Panic and the two statuses that never land:** Deadline is almost never on (0.2-0.4
   % of colleague time). The Deadline Headband (`b_deadline_hoofdband`, trigger
   `below_health` `hearts` 2.0) is a treasure and shop item behind an achievement, and the bot is
   rarely under two hearts. Proposal: `hearts` 2.0 → 2.5, so it is on for Mike from his start
   (2½ hearts) until he finds health, and one hit sooner for the others; expected: on you a few
   percent of combat time in runs that carry it, not measured. Frozen Screen and Overheated: no number to turn,
   it needs an item (content, v0.16e). **Default: Headband at 2.5 hearts; freeze/burn noted for
   v0.16e.**

9. **The survival probe's bot:** the kit bot keeps its distance with a melee kit. Proposal: keep
   the curve on the kit bot (so it stays comparable with every table since v0.6) and add the
   closing-in row (`--melee-bot`) next to it in each new balance table. **Default: both rows.**

## 9. Gaps

- Hank's and every other character's weapon rows are 12 seeds (the plan asked 24); the ratios
  move by about 0.02x between the two halves of 6 seeds, so the ranking is stable, the third
  decimal is not.
- The proposals were measured on 24 seeds, where two runs differing in one number move by up to
  10 points from noise alone; proposal 1's -10 after floor 4 is at that edge. A 48-seed rerun of
  the chosen set is the check before it ships.
- Monday on you, Toxic on you and the Weekend on you are bot numbers: the bot sidesteps every shot
  within 30 units. A human playtest says more about Monday than this table.
- Three runs hit the probe's 90-minute cap without dying: Jonathan on seed `U64AY3X4` (index 36)
  stuck on floor 12 after 86 rooms, and two god-mode Toxic runs of the bare player (seeds 4 and 20)
  on floors 7-8. They count as alive up to the floor they cleared, not as finished. The Toxic ones
  carry the Forgotten Lunchbox, a lob: most likely the point-blank lob stall of §7; Jonathan's was
  not looked into. (v0.16d: Jonathan's was the bot trading with a spawner's calls, not a softlock;
  `docs/reference/tuning.md`, v0.16d.)
- The Toxic share is an estimate at the tick boundary: a colleague freed earlier in the same tick
  by a swing still credits Toxic with its tick (capped at what it lost), and the first tick of a
  fresh Toxic stack is missed. The sim does not record damage by source.
- Not measured: the per-floor split of a weapon's clear time (the probe sums floors 1-4), the
  Pin/Super Senior runs separately (they are inside the curve), and the shop (the bot never buys).
- The damage of statuses other than Toxic (burn, shock, corrupt) is not split out of "all damage".

Raw output: the agent host's `~/.local/state/experiments/roguelite-v016-balance/` (`raw/`,
`exp/<change>/`, `tables.md`).
