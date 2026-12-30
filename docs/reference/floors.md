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

## v0.4: the climb towards space, corruption, congregations, rivals

From Mark's playtest of v0.3 (5 December 2026, 21:36). The plan and the reasons:
`docs/explanation/v0.4-plan.md`.

**Fourteen bands, two quarters, then overtime.** `floors.json` lists 14 bands. Each names its
`quarter`: 1 for the eight office floors, 2 for the six floors towards space (`upper`, `roof`,
`strato`, `orbit`, `deep`, `conclave`; room bases by agy, `art/space/`). Floor `i < 14` uses band
`i`; after the last band the run goes on in overtime: the bands from `loop_from` (11: orbit, deep,
conclave) again, one quarter per round (`CoreSim._apply_band`, `CoreSim.quarter`). v0.3 data
without `quarter` fields still loops the whole list as before.

| New band field | What |
|---|---|
| `quarter` | 1, 2: the scaling below; the banner says "Kwartaal 2 — Naar Boven" (`QUARTER_2`) and in overtime "Overwerk %d" (`OVERTIME_BANNER`) |
| `corruption` | 0 human (floors 1-3), 1 subtle (4), 2 elder (5-8), 3 eldritch (9+): which sprite variant the game draws per enemy (`enemies.json` `variants` {stage: sprite}, the highest at or below the stage; bosses only have stage 3) |
| `drift` | 0-1: floating office equipment through the room (`game/drift_layer.gd`, `theme.json` `drift`) and furniture that bobs up to 2 px (`game/prop_layer.gd`); visual only |
| `hint` | the banner's boss-hint prefix when it is not the boss's own (`BOSS_HINT_CONCLAVE_` on floor 14) |
| `intro` | the band's own boss title card (`<intro>_NAME`, `<intro>_SUB`): floor 14's three Greats do not fit on one line; up to three boss bars show |
| `ending` | the ending's string prefix after the final boss: `END_` on floor 8, `END_Q2_` on floor 14 |
| `notes` | the band's own note kinds (no fridge on the roof); else the global list |

**Scaling** (`floors.json` `scale`): hit points `(1 + hp i) x (1 + hp_growth)^max(0, i - growth_from)
x cycle_hp^q` = `(1 + 0.1 i) x 1.15^(i - 3) x 2.0^q`; speed `min(1 + 0.025 i, 1.3) x 1.08^q`; enemy
damage `1 + q` half-hearts per hit (`CoreSim.damage_mult`, contact and shots); wave size
`min(12 + 0.75 i, 20) + 4 q`, at most 40 (`CoreSim.WAVE_MAX`); elite chance `+0.12 q` (at most 0.6). The measurements:
`docs/reference/tuning.md`.

**Congregation rooms** (from floor 9). An elite group may be a fight (`ELITE_CONGREGATION`: two
elder Greats at 0.3 of their hit points) or a calm room: a group with `lore` (`ELITE_CONCLAVE`)
holds no wave (`FloorMap.Room.congregation`), is cleared on the first visit with its chest at once
(`CoreSim.ev_lore_room`), and has a note of kind `congregation` on open floor (`NOTE_CONGREGATION_n`,
the Greats' minutes). The game shows the group's Greats standing around the note, hovering, and
now and then one murmurs (`CONGREGATION_BUBBLE_n`).

**The elder Greats** (`enemies.json`, bosses): De Eeuwige Vergadering (rings of agenda points, a
fan of minutes, invites attendees), De Diepzeedirecteur (a slow dense pressure ring, quick lure
glints, below half it calls notifications up), De Deadline (a ring of clock ticks, a fast fan of
deadlines, below 40 % a dense ring). Bosses of floors 12, 13 and, all three, 14.

**Rivals and infighting.** `enemies.json` `rivals` (ids; the theme hands the Core `rivalTypes`):
nine pairs. Two live rivals within 150 units bicker in speech bubbles (`game/hud.gd`: about half of
the bark turns, `RIVAL_<A>_VS_<B>_k`, answered 1.6 s later (the opener's bubble then makes way) by `RIVAL_<A>_VS_<B>_Rk`). Two rivals
whose bodies touch shove (`CoreSim._separate_enemies`): 14 units further apart each, stunned
0.3 s, 6 % of their maximum hit points (never the last point), then 2.5 s before that enemy shoves
again; `ev_infights` makes a spark of paper and an exchange.

## v0.5: the budget, the canteen, vending machines, the performance review, NPCs

Mark's playtest of v0.4 (mail of 6 Dec 2026): "Elke floor moet iets van een canteen hebben, een
shop waar je iets kan kopen... we moeten dus iets van geld hebben. maar maak het schaars. Kan ook
gebruikt worden voor vending machines", "Ik weet nog steeds niet wat monthly usage is", "plaats
voor een make or break room", "Her en der NPC's om mee te interacteren". Numbers in
`floors.json` `economy`; the plan's reasoning in `docs/explanation/v0.5-plan.md`.

- **The budget** (`CoreSim.budget`, whole euros) is the money of the run and replaces the HUD's
  "usage this month" slip. A cleared room pays `economy.room`, shrinking with the AI's usage in that room
  (`room_usage`: the bill of its possessed colleagues, Token Spend) until it is gone when the room
  has billed `economy.burn_seconds` worth of its full wave (`room_tokens`), so a big deep wave
  does not eat it faster than a small one; the slip shows the shrinking bonus during the fight. Champion rooms pay `champion` and the
  boss room `boss` on top. A chest's pickups may be a coin (`coin`). The AI's bill of the whole
  run (`invoice`) still grows the final boss; it runs along on the slip ("AI bill") and comes on the final bill.
- **The canteen** (room kind `canteen`, every floor: a dead end when one is left): the host (an
  NPC), and on the floor an item (price `prices.q<quality>`), an active item (`prices.active`)
  and a coffee or a firewall (`prices.heal`, `prices.shield`). The action button buys when the
  budget allows. The stock is drawn when the floor is made (loot stream).
- **Vending machines**: a normal room has one against the back wall with `vending_chance` (a band
  quirk `vending` multiplies it); `vending_price` per press, `vending_uses` presses, each drawn
  when the floor is made: an uptime, a firewall, a jackpot (`jackpot` euros back) or nothing.
- **The performance review** (room kind `review`, the make-or-break room, from floor
  `review_from + 1` with `review_chance`): a sealed envelope on a desk. Opening it is a choice:
  `review_good` of the time a promotion (an item and `review_money`), otherwise an ambush by one
  of the band's champion groups (the doors shut), a pay cut (half the budget) or a hit. Drawn
  when the floor is made, so a seed always gives the same envelope.
- **NPCs**: the canteen host; the concierge (`concierge_chance` per floor) asks you to free
  `concierge_value` colleagues on the floor and gives an item and `quest_money`; the holdout
  (`holdout_chance`) trades one heart for `holdout_value` euros (a second press confirms).
- A band's `quirk` multiplies economy numbers on its floors: `budget` (all payouts), `vending`.

## v0.9: spawners from floor 4 (#61)

Mark, 14 Dec 2026: "Moet nog moeilijker, kamers vaak minder enemies, meer champignons die enemies
spawnen vanaf floor 4". A band may carry `spawners` (floors.json): `{chance, count: [min, max],
keep, type}`. After the rest of the floor is drawn (`FloorMap._draw_spawners`, the layout stream,
only on bands that have it, so floors 1-3 generate exactly as in v0.8), each ordinary normal room
(no champions, no congregation) becomes a spawner room with `chance`: its wave keeps `keep` of
its colleagues (at least one) and `count` spawners of `type` stand at spawn points.

The spawner is **De Zwam** (`de_zwam`, enemies.json): a teal fungus out of a floor socket, speed
0 (crowd separation never moves it), 34 hit points before the floor's scaling, contact damage. Its
attack `spore_call` is a summon with `band: true`: one colleague of the floor's own types every
3.4 s (the band's fire rate applies), at most five of those types alive, at 70 % of their hit
points. Summoned colleagues give no xp, no money and never count for the Janitor. The room is clear
when the spawners and everything they called are freed: free the fungus first. De Zwam stands
after the bosses in enemies.json so the waves' type indices (and the seed goldens) stay. Numbers
per floor: docs/reference/tuning.md (v0.9).

## v0.10: floor 4 is the social-media floor; boss moves

Mark, 14 Dec 2026: "Floor 4 social media/ influences should not have the manager bosses ... Same
for boss of this floor. can't be giant printer". Marketing & Socials draws De Influencer, De
Engagementboer, De Merkambassadeur, De Ringlamp, De Marketeer, De Melding and De Moderator; its
champion rooms have no managers (Meldingenstorm, Marketing, Mods, and new: Betaalde Demonstratie,
Collab); its only boss is De Chief Purpose Officer (`phase_sprite`: grey below half, the 1 July
card `PHASE_BOSS_PURPOSE_NAME`/`_SUB`, its own lines `BARK_BOSS_PURPOSE_PHASE_n`). Why this boss
and not the one Mark first named: `docs/explanation/v0.10-plan.md`.

Boss moves (enemies.json attack kinds `dash`, `slam`, `bounce`, CoreSim.MOVE_KINDS) run only for
the floor's own boss (rank 2) and from floor `from_floor` (2 in the theme): floor 1 plays as before.
Champion managers and summoned bosses never move.

## v0.11: fewer colleagues, rooms built round a squad

Mark's mail of 15 Dec 2026 ("minder enemies ... binnen 1 seconde de kamer analyseren en een plan
formuleren"; `docs/explanation/v0.11-plan.md`).

- **Wave size** (`floors.json` `scale`): `wave_base` -8, `wave` 0.5 per floor, `wave_cap` 9,
  `cycle_wave` 2 per quarter: four colleagues in a room on floor 1, five on floor 3, six on
  floor 5, seven or eight from floor 7 (v0.10: eight on floor 1 up to twenty). Elite groups of
  ordinary colleagues hold at most six; the shield bearers' groups four.
- **Squads** (band `squads`, enemy ids; `ThemePack.floor_config` turns them into type indices):
  `RoomLayout.generate` draws one squad per wave from the layout stream and puts its colleagues
  first, then fills the wave from the band's `types` as before. Same seed, same squads (the floor
  goldens were rewritten for the extra draw).

## v0.15p: three the norm, eight the most, fewer obstacles

Mark's mail of 21 Dec 2026: "iets minder obstakels en enemies per room. Ik denk 3 de norm, 8 max."

- **Wave size** (`floors.json` `scale`): `wave_base` -9, `wave` 0.25 per floor, `wave_cap` 6,
  `cycle_wave` 1 per quarter: three colleagues in an ordinary room on floors 1-4, four on 5-8, five
  on 9-12, six on 13-14 (seven with the second quarter's step), one more per overtime quarter.
- **`room_max`** 8 (`scale`): no ordinary room starts with more, whatever comes before it (the
  balance file's `floor_wave`, a room event's extra wave; the spawner rooms keep 60 % of the wave
  and add one or two De Zwam, so they stay under it too). Bosses, champion groups (at most six)
  and congregations are not ordinary rooms and keep their own numbers. `CoreSim.room_max`.
- **Fewer obstacles**: `desks` [1, 2] desks along the walls per room (`RoomLayout.generate` opts,
  2-4 before), and every band's breakable `screens` one fewer (at least one). The template
  furniture (two or three pieces) and the lore terminal stay.

Measured over 8 seeds per floor (ordinary rooms, the probe in the PR): colleagues per room 5.0 to
3.0 on floor 1, 7.1 to 4.2 on floor 8, 9.7 to 6.3 on floor 14, the most in any room 11 to 7;
obstacles per plain room 7.1 to 4.7 on floor 1, 9.4 to 7.2 on floor 8. Test:
`tests/unit/test_v11.gd` `test_three_the_norm_eight_the_most`.

## Lore phase 2: quarter 3, floor 15 is R&D

`docs/plans/lore-q3.md` §3-4 (Mark, 26 Dec 2026: "Een office wordt overgenomen omdat de R&D
department een portal heeft opengezet. Die floor ook nog nodig."; his answer at 23:40, "Klinkt
goed!": quarter 3 comes after the Congregation). `floors.json` has a fifteenth band, `rnd`
(`quarter` 3, `corruption` 3, look `lab`, music `alt_foundry`). Floor 14's ending stays where it was;
the lift then goes down to floor 15. The overtime after floor 15 loops Orbit, Deep Space, the
Congregation and R&D (`loop_from` 11), one quarter up per round.

**Floors 1-14 do not change.** `tests/golden/floors_q12.json` was written from v017 before the band
existed (six seeds, every floor of the climb made in order, with layouts and waves), and
`tests/unit/test_rnd_floor.gd` checks it. Every new draw is made only when a band has the new keys,
and the vents are drawn last.

New band keys (the Core stays theme-free; all of it is data):

| Key | What |
|---|---|
| `computers` | the band's own computer kinds, packed like the global ones (`ThemePack`). A kind may carry `pulse` {every, charge, count, speed, shape}: it charges for `charge` s (`CoreSim.pulse_charging`; the game shows `<sprite>_charge`), then fires a ring of `count` shots from the edge of its box every `every` s while the room has colleagues, each rig on its own beat (offset by its index; no RNG); never a ring whose charge began within the first half period after entering. It still bursts and chains like any computer. R&D: the test rig. |
| `vents` | floor vents {chance, count [min, max], every, rattle, gust, push, reach, width}: placed on free floor of normal rooms (`FloorMap._draw_vents`, the layout stream, last), each with a direction and a phase. `CoreSim.vent_state` is quiet, then rattling (the tell) for `rattle` s, then gusting for `gust` s, when the player and colleagues in its strip are pushed along it; the game draws the strip faintly while it rattles and gusts. A cleared room's vents are still (no gust may carry the player out through an open door). Placed clear of the furniture. |
| `elite.fixed` {group} and a group's `fixed_only` | the group is placed once per floor in the normal room nearest the boss room (fewest steps from it; a full room before a shaped one, one no chance champion took, then the lower id; no draw), and is never drawn by chance. The room's computers are taken out (a fair room for a mid-boss). R&D: the test lab with B.U.D.D.Y. 2.0. |
| `host` | the canteen host of this band: `theme.json` `npcs.<host>` and the strings `NPC_<HOST>_NAME/HELLO/BUY/BROKE/FULL/JOKE` (R&D: the Head of R&D). |

New enemy keys: `midboss` (a boss type that plays its `pattern`, its moves and its boss bar as a
champion, rank 1: B.U.D.D.Y. 2.0); `tether` {snap, damage, width} (De Synergie: two of a type
tie together in pool order; the line hurts like contact (after a second's grace in a new room), and
pulled past `snap` it tears for good; `CoreSim.tether_pairs` holds enemy ids for the game's red
tape, drawn as wide as it hurts); `anim.phase_sheet` {below, sheet, variants} (the
sheet a type swaps to under `below` of its hit points: B.U.D.D.Y. 2.0's cracked screen).

## Lore phase 3: Nyarlathotep's mechanics (all data)

- **Attack kind `burrow`** {windup, time, to: `away`|`player`, speed, swell, radius, shots, shot_speed,
  shape, damage} (`EnemyPool.MV_BURROW`): under the carpet, untouchable (`damage_enemy` and the shots'
  hit test skip it), no contact damage. With `away`, it goes to the stage spot farthest from where it
  sank. With `player`, it follows the player until `swell`, then stops. At the end it rises; with a
  `radius`, it erupts (a hit in reach and a ring of `shots`). The game hides the sprite and draws the
  bulge (`props.bulge`: frames 1-2 moving, 3-4 swelling).
- **Pattern phase keys:** `first` (the move the phase opens with, resolved by id; its own `combo`
  follow-up chains on from it); `guard` (the damage-taken factor while anyone it summoned stands;
  the pattern needs `guarded: true`).
- **Enemy keys:** `drop` (an item id on its own pedestal in the floor boss's room, outside the
  one-item rule); `audience` (the game draws the seated audience along the bottom wall of the boss
  room, heads turned after the boss or its bulge; NYARL_MASK_<phase> on the ticker when it rises);
  `anim.phase_sheets` [{below, sheet, variants}] (the sheet of each phase).
- **Item key `rotate`** (2-8 stat blocks): one counts per floor instead of `stats`, picked by a
  hash of the seed, the item and the floor (`CoreSim.rotate_pick`), with no RNG stream drawn. Used
  by The Thousandth Mask.
- **`EnemyAnim`:** two optional move sets, D (rows 13-14) and E (rows 15-16), for types with more
  moves than three sets.

## Lore phase 4: floor 16 is the Hold Queue (Azathoth)

Floor 16 (`floors.json` band `queue`, quarter 3, `final`, ending `END_Q3_`) is the void past the portal. Overtime now starts at floor 17 (`loop_from` 11, as before). Floors 1-15 and their seeds are unchanged.

**New band keys**

| Key | Effect |
|---|---|
| `queue_sign` | every room's sign shows "You are number N", where N comes from `FloorMap.rooms_to_boss` |
| `queue_music` | the band's loop gets louder as N goes down (`music.gd` `set_extra`); in the boss room the four stems follow the pipers |
| `decor` false | no office furniture against the back wall |
| `rivals` [[id, id], ...] | cross-party rivals that apply on this band only (`CoreSim._is_rival`) |

**New enemy keys**

| Key | Effect |
|---|---|
| `blind` | aims only at `CoreSim.heard_pos`: the last shot or swing outside a pool, a chime, or after 6 s of quiet the player's spot; a `close` ring closes round that spot |
| `pool` | shots the player fires within this many units of it are drowned (not heard) |
| `hit_by_boss` | a blind boss's shots hurt it, multiplied by this value |
| `anchored` | it stays where it stood (its spot is put back every tick) |
| `spawn` [x, y] | a boss's own spawn point |
| `arena.guards` {type, spots} | stand at their spots from the start; summoned, and freed with the boss |
| `arena.tiles` {count, radius, speed, w, h} | tiles orbiting the boss that stop shots both ways; each phase's `tiles_speed` multiplies the speed |
| `pattern.guard_by` | only that type guards (half damage while one stands) |
| `pattern.phase_ticker` | the phase's name on the ticker at its roar |
| `finale` {hold, reach, pushers} | when freed, the boss leaves a power switch: hold use for `hold` seconds in reach, then `ev_power_off` and `ev_final` |

**New attack keys**

| Key | Effect |
|---|---|
| `chime` | sets the heard spot to the player |
| `zone` (on a shot) | leaves a zone where it was aimed |
