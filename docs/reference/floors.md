# Floors, rooms and rewards (v0.2)

From Mark's playtest of 4 December 2026: "Rooms connected to a floor. Floor has a Boss before
going up", "We moeten niet automatisch wapens krijgen ... Je moet 1 van de wapens kunnen
kiezen", "health & firewall drops?", "Items moeten echt RANDOM ... Manageble Chaos!". The
plan is in `docs/explanation/v0.2-plan.md`.

## The floor

`core/floor_map.gd` (`FloorMap`) makes a floor when it starts. All the draws happen then, in a
fixed order, from the run's seeded streams (layout for the shape and the rooms, loot for the
rewards). The same seed gives the same floor and the same offers, whichever order the player
walks the rooms in (AGENTS.md rule 10; `tests/unit/test_floor.gd`, goldens in
`tests/golden/floors.json`).

| Step | What happens |
|---|---|
| Shape | The floor grows from the start cell of a 9x9 grid. Each new room touches exactly one room, so the floor is a tree with dead ends: 7 rooms on floor 1, 2 more per floor, at most 16. The start room has at most three doors. |
| Kinds | The **boss room** is the dead end farthest from the start. The **treasure room** is a random other dead end. The rest are **normal** rooms with one wave. The **start** room has no enemies. |
| Rooms | Each room is a `RoomLayout` with its own doors (`door_mask`; a side with no neighbour is wall), a **lore terminal** near a back corner, and in normal rooms 1-2 **breakable screens**. A screen is kept only when every door can still be reached. Treasure and boss rooms have no furniture template, so the middle stays free. |
| Boss | One boss type per floor (types with `boss: true` in the theme's `enemies.json`; v0.2 has De Manager and De Dame van HR). |
| Offers | The treasure room and the boss room each offer **3 weapons** (pool `treasure`). They are drawn by quality weight, never an item the player holds, and never twice on one floor. |
| Rewards | Each normal room's reward is drawn with the floor and dropped when the room is cleared: uptime 28 %, firewall 18 %, a chest 26 %, nothing 28 %. A chest holds a **passive item** (pool `chest`) 60 % of the time, or two pickups. |

## In the room (CoreSim floor mode)

`CoreSim` with `"floor": true` (the game's default; `--endless` gives the M1 endless rooms, which
the fuzzer and the older tests use).

- Doors lock while enemies are in the room and open when it is cleared. A cleared room stays
  cleared. What is left on its floor stays there until the player comes back.
- **Pickups** are walked onto:
  - uptime heals 2, and stays on the floor at full health;
  - firewall adds a shield point (at most 6). A shield point takes one hit instead of uptime.
- **Weapons** on pedestals: walking onto one takes it, and the other two vanish.
- **Action button** (E, Space, pad A, the touch USE button), on the press:
  - opens a chest (a parcel or a lunchbox): a passive item, or two pickups;
  - reads the terminal: a lore text from the theme's string table.
- **Screens** stop the player's shots. After 24 damage they burst (a glitch-and-dust cloud).
  The burst hurts the enemies within 64 units for three times the player's damage.
- **The boss room**: the boss's attacks each run on their own cooldown. De Dame van HR also
  calls interns (attack kind `summon`). Freeing the boss puts its 3 weapons on pedestals and
  the way up (`exit`) in the room; they can be taken after 0.6 s. Walking onto the exit makes the next floor.
- **The bot** (`SimBot`) takes the first weapon on offer, walks to the nearest unvisited room
  (the boss room last), and takes the way up.

## On screen (game)

- `game/object_layer.gd` draws the terminal (lit when the player is near), the screens and their
  debris, the pickups, the pedestals with the weapon's projectile skin floating above them, and
  the way up. All of them come from `theme.json` `props` (sprites by `art/props/build.py`).
- `game/hud.gd` draws:
  - the floor number;
  - the minimap (visited rooms and their neighbours; the boss room in red once seen, the
    treasure room in desk beige);
  - the boss's bar and title card;
  - the terminal panel and the chest box;
  - the weapon's name and flavour text when the player stands near a pedestal;
  - the "E: open / read" prompts;
  - the enemies' **speech bubbles**: every 3-6 s a random enemy says a line of its type, or 30 %
    of the time a helpdesk classic (`BARK_SUPPORT_*`), drawn from the visual stream. Since
    v0.2.1 each type has 15 lines (`BARK_<TYPE>_0..14`) with its own running gags (the
    customer's nephew, the intern's internship report, the project manager's green charts, the
    scrum master's timeboxes, the manager's borrowed ideas, HR's form numbers that count up from
    B-42), and the same type never says the same line twice in a row. Adding lines is data only:
    the count comes from the string table.
- `--room=treasure|boss` starts a run in that room (screenshots).

## v0.3: departments, scaling, elite rooms, notes, the loop

From Mark's playtest to floor 19 (4 December 2026, 23:29: "broken after 5 floors. no new
enemies, no new bosses"). The plan and the reasons: `docs/explanation/v0.3-plan.md`.

**Bands.** `themes/b_helpdesk/floors.json` lists 8 bands, one per floor; `ThemePack.floor_config()`
turns enemy ids into type indices for the Core (the Core still names nothing). Floor `i` uses band
`i % 8`; after the eighth (De Cloud, `final: true`) the cycle starts again as the next quarter.
A band gives the floor:

| Field | What |
|---|---|
| `name`, `look`, `tint` | the banner's department, the room bases under `room/<look>/` (`art/departments/build.py`), a colour the enemies take on (game only) |
| `types` | the enemy types its waves draw from (a type listed twice comes twice as often) |
| `bosses`, `boss_count` | the boss pool; one boss per floor, two on the board floor (`FloorMap.bosses`) |
| `elite` | `chance` per normal room and `groups` (`name`, `types`, `hp` factor): an elite room's wave is one group, drawn after every room's layout (layout stream), and it always leaves a chest |
| `screens` | `[min, max]` breakable computers per normal room |

**Scaling** (`floors.json` `scale`, applied in `CoreSim._apply_band`): enemy hit points
`(1 + 0.1 i) x 1.35^quarter`, speed `1 + 0.025 i` (at most 1.3), wave size `12 + 0.75 i` (at most
20), elite chance `+0.12` per quarter (at most 0.6).

**Boss phases.** An attack may carry `below` / `above` (a share of the boss's hit points): it runs
only in that phase. A summon may name `enemies` (one drawn per call, combat stream) and `hp` (a
factor on the summoned enemy). A summoned boss (the customer's managers) and elite bosses are
`rank 1`: no boss bar, no "boss freed"; the floor's own bosses are `rank 2`.

**Notes.** `floors.json` `notes`: whiteboards (on the back wall), the pantry fridge (at its foot)
and sticky notes (on the floor), each with a chance per normal or start room, a spot from
`RoomLayout.note_spot` and a text index, all drawn with the floor (layout stream). The action
button reads the nearest one within reach (`CoreSim.ev_note`); the text is `NOTE_<KIND>_<n>`.

**Token Spend** (spec §9): `CoreSim.invoice` grows every tick by `token_rate` x the `tokens` of
every enemy alive in an uncleared room (enemies.json; default 1, consultants 3, bosses 5,
C.T.H.U.L.H.U. 8). The final band's boss gets `1 + min(invoice x invoice_hp, invoice_cap)` times
its hit points.

**The floor banner** (`game/main.gd` `_floor_banner`): "Floor 3 · HR-afdeling" (and the quarter
from floor 9) with one of the three `BOSS_HINT_<boss>_n` lines of that floor's boss
(`BOSS_HINT_BOARD_n` on the board floor). An elite room shows its group's `ELITE_<NAME>_NAME` and
`_SUB` on entry.

**The lore terminal** stands flush in a back corner since v0.3: the 40-unit gap to the side wall
was a pocket where the bot and the last enemy pushed against it from both sides forever (found by
the deep-floor fuzzer).

**Making a floor** happens on the tick the player takes the stairs (up to 16 rooms, about 0.3 s
on the agent host): a loading step with its own budget in the fuzzer, not a frame of play.

`--floor=N` starts a run on floor N (screenshots, tests).

## v0.3: explosive computers

Mark (4 Dec 2026, 23:29): "I am still lacking on explosive computers". v0.2 had one or two flat
screens per room that took 24 damage and burst in a dust puff. v0.3:

- **More of them**: 2-3 per normal room on the Helpdesk up to 4-6 in the server room (band
  `screens`), each a kind drawn with the floor (floors.json `computers`: a flat screen, a beige CRT,
  a tower PC, or the suspicious monitor), each with its own wreck.
- **Quicker to break**: 14 damage (`CoreSim.SCREEN_HP`).
- **A real blast**: radius 92 units (was 64), 4 times the player's damage (was 3), every enemy in
  reach thrown back up to 40 units and stunned for 0.35 s.
- **Chain reactions**: every other computer within 170 units goes off 9 ticks later (0.15 s),
  and sets off the ones near it in turn. The order is fixed by the tick and the obstacle index, so
  a replay is the same.
- **On screen**: six burst frames by agy (white core, cyan arcs, a violet edge, keys and shards
  flying, smoke), three bursts per computer, 26 sparks, a short white flash, a few pixels of
  screen shake (never the HUD band) and a scorch mark under the wreck that stays in the room.

## v0.3: the suspicious monitor

Mark: "Have some computer hint at NSFW content". A wink only (PEGI 16, AGENTS.md rule 3, nothing
explicit): about one computer in eight shows a pink wallpaper with three hearts and a black censor
bar. When the player comes within 110 units it minimises to a spreadsheet, once, and its absent
owner's excuse pops up in a bubble ("Just researching ergonomics! Very dry stuff!",
`SUS_BUBBLE_n`). Reading it with the action button shows the browser history (`NOTE_BROWSER_n`:
"how to clear history fast" -> "does IT see private mode" ...). It still explodes like any other
computer, and its note goes with it.
