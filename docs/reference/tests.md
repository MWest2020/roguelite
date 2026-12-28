# Tests

`godot --headless --path . --script res://tests/run_tests.gd` (run `--import` once after adding
files). CI runs the same in `.github/workflows/ci.yml`. The runner finds every `test_*` method in
`tests/unit/test_*.gd` and fails a test on a failed check **or on any engine or script error**
while it runs (GDScript has no exceptions; a Logger counts errors).

The tests play the game's default balance, not `themes/b_helpdesk/balance.cfg`
(`Balance.force_defaults`), so a tweak by hand never turns the seed goldens red;
`-- --use-balance-file` runs them with the file instead (with the defaults in it, every test passes
the same: the proof that the file changes nothing until someone changes a value).

| Module | Covers |
|---|---|
| `test_architecture` | Godot 4; theme packs present; **theme guard**: nothing under `core/` names a theme or a theme path; **no global RNG** anywhere in code |
| `test_rng` | seeded streams: same code same draws, streams independent, stable hash |
| `test_stats` | `(base + flat) × mult` order, caps, NaN visible |
| `test_statuses` | the status and reaction tables are valid data |
| `test_item_schema` | the validator accepts the example and rejects 22 kinds of broken items |
| `test_room_templates` | room templates (theme `rooms.json`), plain and mirrored: player start and door approaches clear, every free nav cell reachable, solid props stand on their obstacle; 200 generated rooms: every spawn and door reachable; plants let shots pass, desks stop them; the shot grid agrees with `wall_normal` on every template; a radius-16 enemy walks around a desk |
| `test_movement` | v0.7 movement items: plain movement unchanged, the slide, the wall bounce, ramming with its knockback chain, no ram at walking speed and bosses never run over, computers breaking, the fire alarm, the deploy juice's rush and crash, the shopping-cart charge, the balance file's `[item.<id>]` numbers, the five items with icons, and the seeded room events (same seed, same events; none on floor 1) |
| `test_economy` | v0.5 economy (canteen, vending, the envelope, NPCs, active items); v0.7: the concierge never asks for more colleagues than the floor still holds, rewards at once on an empty floor, and a running quest settles when the floor runs out (Mark's v0.6 Janitor bug) |
| `test_theme_items` | **schema validation** of every Theme B item, the UI string table complete, sprites present, the look rule on real items, at least 10 one-liners per enemy type in each language (no upper bound since Mark adds lines himself), bubble-length and no line twice |
| `test_balance` | Mark's tweak files (`docs/how-to/tweak-and-run.md`): the balance defaults are the Core's own constants, the committed `balance.cfg` parses without a warning and lists every knob, enemy and floor, bad values fall back with a warning naming the line, each knob reaches the Core (damage both ways, floor factors, one-hit kills, player stats, drops, rarity, enemy factors, shot damage); the committed `text.json` is complete in NL and EN with no key twice, the text-file shape (series, replies, fallback, a broken file); F9's reload restarts the same seed |
| `test_pipeline` | the six hooks, one test per module, modules acting on spawned projectiles, depth cap, 600 merge, and 25 builds of **10 random modules** each |
| `test_controls` | the two control presets (mouse aims and shoots, arrows move; classic: arrows shoot), the right stick wins, NL/EN strings of the options menu and hints, and the menu in the game scene (O opens it without starting the run, 2 picks classic, the game waits, Esc closes); v0.2.1: the language order (--locale=, saved choice, browser, English), switching it in the menu (3/4, left/right), the touch options zone (a tap on the invoice slip opens and closes the menu without starting the run), and the first screen's lore and control rows for mouse, classic and touch in NL and EN |
| `test_enemy_attacks` | v0.11: every first-floor colleague has moves and every attack of theirs is a move with a windup of at least 0.4 s; in 30 s of play they tell their moves and no enemy shot leaves without a windup; the designed bad ticket still fires when an enemy type is given it (the code path for a plain shot stays ready) |
| `test_seeds` | v0.17 replayable seeds (Mark, 28 Dec 2026: "Also need replayable seeds"): the daily seed is one valid code per UTC day and another the next day (365 different ones in a year, never the week's); odd input is normalised (case, spaces, length) or gives no seed; the menu's seed screen as a state machine (typing, the refusals with their lines, the picker for pad and touch, the daily seed, Start, back) and through the game scene with key and pad events: the run plays exactly the entered seed, the same floor, chests and offers as a second game on that seed and again after a restart, and the choice is dropped back at the menu; the HUD's corner always carries the seed (after the cinematic's early return), the end-of-shift card and the down plate carry it with the replay hint; NL and EN for every new string. The preview start (`game/start_params.gd`): the address's query parsing, floor numbers 1-99, `preview.cfg`'s text, the order address > preview.cfg > fallback > 1, the export presets including the file, and in the game scene the start floor, the address's seed, no progress kept and the HUD's preview line; `Balance.debug()` still asks for a debug build; after the review of #154: the drawn keys and buttons through the real key path (arrows, Space, Enter on a key, on the daily seed and on Start), a held Backspace, a full seed and a paste; a seeded run draws from every item so a new file and a veteran get the same floors 1-3 and offers while a normal run keeps the file's pool; `StartParams.keeps_progress` (the function `main.gd` takes `_keep_progress` from); `preview.cfg` only in a preview build (the test fails when it is committed elsewhere), the export's marker and the deploy script's refusal; a bad `?seed=` ignored with a line; a challenge in a preview session not saved |
| `test_determinism` | same seed + items = same simulation state |
| `test_seed_regression` | **50 fixed seeds** give the layout and loot in `tests/golden/seeds.json`; loot independent of play; full simulation identical twice |
| `test_smoke` | the game scene loads, the bot moves and fires, modules spawn projectiles |
| `test_softlock` | the softlocks of the 10 000-case night run of 4 Dec 2026: a body pushed into a desk against a wall never ends up inside the wall, `resolve_circle` always gives a spot the body fits, knockback never pins an enemy out of reach, the enemy-in-a-wall invariant, and the **8 failing cases** replayed (today's rooms and the night run's rooms), below |
| `test_music_web` | v0.8.1 (Mark, 13 Dec 2026: no music in the browser): the Music bus comes from `default_bus_layout.tres` (bus 1, sends into Master, low-pass off), no game code calls `AudioServer.add_bus()` (on the web it wired Master and Music into each other: silence), and after the first input the floor's loop plays on an unmuted Music bus at an audible volume, switches in the boss room and keeps playing. The browser half is `tools/export/web-audio-probe.cjs` in the export workflow: the Web build in headless Chromium, the AudioContext suspended as a browser's autoplay rule does, one click, then the sound measured where it leaves for the speakers |
| `test_v09` | v0.9 (Mark's answers of 14 Dec 2026): no spawners on floors 1-3 and a fifth or more of the ordinary rooms with De Zwam from floor 4 (#61), a spawner stays put and calls only the floor's colleagues (summoned: no xp, no money); the three characters (#51: the onboarding card, faster with the random active item, the Sysadmin slower with more uptime and a range of at most 120), a start item is never offered; the held lift of the last floor (#40); the texts (Snorkast again since v0.9.1, Smelly Cat, the name, Mulder in the ceiling, petty cash, the fridge note, paired HR cards, the Overtime achievement); the developer text panel changes a line at once and exports old and new (#66); the mouse and the touch stick aim in 8 directions (#20); v0.9.1: the slip names the AI bill, the key hints show no I/Y or F3, the touch hint is whole, the bill line only in play (one line under the first screen, options, menu and end-of-run card) and the touch options zone following the slip |
| `test_v10` | v0.10 (Mark's mails of 14 Dec 2026): a boss dash winds up (standing still, at least its windup) and then rushes at the player; no boss move on floor 1 and none for a rank-1 boss, every theme move starts on floor 2 or later with a windup of at least 0.6 s; a slam hits only after its windup and only within reach; a bounce comes off the walls; floor 4 has no manager types or bosses in its champion rooms, draws De Chief Purpose Officer and has the grey 1 July look; a heart 30 units away is picked up; the rubber duck takes the first hit per floor; 6-10 mutations with an existing overlay each, three of them complete the transformation (in the build, not carried, never offered); the canteen host's 15+ jokes in NL and EN, her four stages and their sprites; ten or more chants with Lovecraft's line and Dagon. |
| `test_v11` | v0.11 (Mark's mail of 15 Dec 2026: the tactical element): a colleague's aimed shot winds up (a tell, nothing flies) and then fires along the line it locked; colleagues' dashes run on floor 1 at any rank (summoned too); a raised shield stops shots from the front, not from behind, comes down while its bearer winds up and recovers, and guards the colleague behind it (explosions go round it); a flanker swings out beside the line of fire and closes in from the side (a chaser does not); a rally hurries only the colleagues in its radius; a summon calls after its windup and keeps its max; the bot clears rooms of shield bearers (no softlock); every ordinary colleague has two or three moves, every attack a tell of at least 0.4 s, and every enemy type a tell, hit and free sound; at most 4 colleagues a room on floor 1, 6 on floor 4, 8 on floor 8, built round a squad, elite groups at most six; the Sfx bus is bus 2 from the layout, every sound loads, nothing plays before the first input, a tell does not stack, volume 0 mutes; the music starts at 4 of 10 |
| `test_music_floors` | v0.9 (Mark, 14 Dec 2026, #68: "elke floor moet een ander muziek ... Floors na 8 pas de alien-sferen muziek"): every floor band 1-14 plays a loaded loop of its own that no other band shares, floors 1-8 an `office` loop and 9-14 a `sphere` loop (the style `tools/music/render.py` writes per file into `provenance.json`), overtime floors replay their band's loop; an item room (kind `treasure`) and the canteen switch to a `calm` loop and back; boss rooms still switch to the boss loop and the final bands' (floors 8 and 14) to the final one; following the music never changes the sim's digest |
| `test_style_a` | style A as a look of the game itself (`docs/reference/style-a.md`): the look is behind a flag (`--look=a`, the address's `?look=a`, a preview build's `look=a`; `?look=off` is the game's own); the palette has 96 colours and its look-up passes each of them unchanged and holds nothing else; every picture under `stylea/` is a multiple of 4 each way, with alpha 0 or 255 and only palette colours; every figure's sheet is its cells, its class height, an eight-frame walk and every clip drawn in all three facings; the same seed is in the same simulation state at tick 600 with the look on or off, the look gives a 640 x 360 buffer and the palette pass, and leaving puts the game's own screen back; a text is three quarters of its layout size and a snapped position is a whole buffer pixel |
| `test_style_slice` | the style slices (`docs/plans/art-overhaul.md`): the game opens no slice by itself (the order is `--style`, the address's `?style=`, a preview build's `preview.cfg`; `?style=game` is the game); with `style` a or b the slice stands in the game's place, the three colleagues walk in, the bot fires and frees one, and both looks are in the same simulation state at tick 400; style B gives the window its stretch mode back; every style A picture is solid pixels from the 32-colour palette and every figure walks in eight frames; every rig has the skeleton's bones, parents and pictures, and builds and plays every clip |
| `test_fuzzer` | the **synergy fuzzer**, below, and since v0.3 the **deep-floor fuzzer**: 24 cases on the game's own floors 1-20 (every band, its bosses and elite rooms, the scaling, the loop after the final boss) with the same failure checks |

## Synergy fuzzer

`tests/lib/fuzzer.gd`. Each case: 5-40 items (half the cases only Theme B items, half mixed with
synthetic items wiring random modules and params from the registry), a 60 s simulated room
(endless waves, cleared rooms lead to the next), played by `SimBot`. A case fails on a script
error, NaN or infinite stats/damage/positions, an escaped projectile, an enemy inside a wall or an
obstacle (out of reach of every shot), the event budget, a
softlock (enemies alive and none hurt for 30 s; an open door not reached in 20 s; an empty room
that does not move on) or a simulation tick (plus room generation; no rendering) above 33 ms. A slow case is re-run
once and fails only when the re-run is slow again within 3 ticks of a slow tick of the first run,
so a busy host's scheduler hiccup does not count but a real hot spot does. Invariants are checked
every tick. Each case prints `case N` before it runs, and an engine or script error inside a case
fails that case by index (replay it with `--fuzz-case=N`). A full CI slice must cover every module
on every hook it allows.

**The full 10 000 cases of spec §11** take about 15 core-hours on the agent host (about 9
runner-hours on GitHub Actions), so CI runs a 60-case slice per change and the full run is a
separate, scheduled job: `-- --long --shard=k/n` in parallel shards.

**Only CI proves the 33 ms budget.** The CI runner is the reference machine: the 60-case slice
there had a worst tick of 10-12 ms (3 Dec 2026). The shared agent host is slower and noisy
(other agents run on it): the same slice measured 25-30 ms worst tick there, and fuzz case 261
(40 items, about 30 module instances, 600 projectiles expiring at once) 39-42 ms after #11
(55 ms before). Long runs on the agent host pass `--frame-budget-ms=80`: they check crashes,
NaN, softlocks, runaway loops and escapes at full strength, and only catch gross frametime
regressions; they do not prove the 33 ms limit. GDExtension is the way out spec §11 allows if a
real build gets close to the budget on the target laptop.

Flags after `--`: `--fuzz-runs=N` (CI: 60), `--deep-runs=N` (CI: 24; deep floors), `--long` (10 000, spec §11), `--shard=k/n`,
`--fuzz-case=N` (replay one case: every case is a pure function of its index),
`--frame-budget-ms=N` (default 33, below), `--balance`
(colleagues freed per run per item, spec §11 test 4: a signal, not a gate),
`--only=<module>`, `--update-golden`.

### Night run of 4 Dec 2026 (10 000 cases at 439ce05)

8 of 10 000 failed, all `softlock: 1 enemies alive, none hurt for 30 s` (cases 2123, 2251, 4757,
4869, 6269, 6574, 6827, 9533). Two causes:

- **A game bug, still on main until the fix:** `RoomLayout.resolve_circle` pushed a body whose
  centre had landed inside a desk standing against a wall (knockback, crowd separation) out by
  the nearest side, which could be the wall side. Every later tick clamped it back into the desk
  and pushed it into the wall again: the enemy sat inside the wall, where no shot reaches it
  (2123, 4869, 6827, 9533). On main before the fix, case 4869 still put an enemy inside the left
  wall (the new invariant caught it). The fix: a body leaves a box only by a side inside the
  walls, the push repeats until the spot is clear of every wall and obstacle, and a body stuck in
  a gap narrower than itself moves to the nearest open navigation cell.
- **Fixed by #15 already:** the player and the last enemy on either side of a wall desk, both
  walking straight into it (2251, 4757, 6269, 6574). Since #15 enemies and the bot steer around
  furniture.

`test_softlock` replays the 8 cases in every CI run, with the theme's room templates and without
them (the layout stream then draws the night run's desks along the walls).

## Why not GUT or gdUnit4

Spec §11 names GUT or gdUnit4 as the test framework, and AGENTS.md repeated it. M1 extends the
in-repo runner instead (a deviation from the spec, so Mark decides: issue labelled
`waiting-on-mark` #10, default: keep the in-repo runner): the suite
needs no editor plugin, no vendored third-party code to licence-check and keep compatible with
Godot 4.7, and the fuzzer and goldens are plain scripts. The runner is about 100 lines
(`tests/run_tests.gd`, `tests/lib/test_case.gd`). Moving to GUT later only changes the runner.

### Deep floors (v0.3)

Mark played to floor 19, so the fuzzer plays there too: `test_deep_floor_fuzzer` starts case `r`
on floor `r % 20` with the case's items, the game's floor config and levels; one case in three
starts in that floor's boss room, one in three in an elite room when the floor has one. Same
checks as the room fuzzer, with two floor-mode changes: the "open doors not reached" clock restarts
when a weapon is taken or a room entered (a treasure room is open from the start) and gives a slow
build more time (20 s / move speed); making a new floor on the stairs tick is a loading step with
its own budget (600 ms at the 33 ms tick budget, scaled with `--frame-budget-ms`). Its first run
found a real softlock (the bot and the last enemy pushing against the lore terminal from both
sides; the terminal now stands flush in the corner).
