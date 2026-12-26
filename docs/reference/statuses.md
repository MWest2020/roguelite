# Status effects and reactions (data)

Spec §5.2: at least 8 statuses shared by the Core, named per theme, reacting with each other
through a data table. The tables are `core/data/statuses.json` and `core/data/reactions.json`
(`StatusTable`); the theme names each status with a `STATUS_<ID>` key in its string table.

## Statuses

| Core id | Theme B name (NL) | Effect in M1 |
|---|---|---|
| `slow` | Lag | speed × 0.5, 2 s |
| `freeze` | Bevroren scherm | stands still, takes × 1.25 damage, 1.2 s |
| `burn` | Oververhit | 0.35 × the player's damage per second, 3 s |
| `wet` | Koffie gemorst | speed × 0.85, 4 s |
| `shock` | Stroompiek | 0.2 × damage per second, 0.15 s stun, 1 s |
| `charm` | Social engineered | walks to the nearest other enemy and hurts it, 3 s |
| `fear` | Paniek | runs from the player, does not shoot, 2 s |
| `corrupt` | Gecorrumpeerd | 0.25 × damage per second, 4 s |

### v0.16: nine more, and statuses on the player

Mark, 21 Dec 2026: "Er moeten ook status effects komen, zoals een Monday morning (demotivation is
slow), Weekend (hyped) etc. Toxic environment (poison effects) die gebruikt kunnen worden op
enemies." Design: `docs/plans/v0.16.md` §5 (approved 23 Dec 2026, every question at its default).

| Core id | NL / EN | On colleagues | On you | Duration, stacking | Bosses |
|---|---|---|---|---|---|
| `monday` | Maandagochtend / Monday Morning | speed × 0.7, tells 1.4× slower | move × 0.8, fire × 0.85, swing × 0.85 | 4 s (you 5 s); extend +1 s to 8 s; cancels Weekend | yes |
| `weekend` | Weekend | speed × 1.25, attacks 1.2× faster, per stack | move × 1.2, fire × 1.25, swing × 1.2 per stack; damage taken × 1.15 once | 5 s; intensity, 3 stacks; cancels Monday | yes |
| `toxic` | Giftige werksfeer / Toxic Environment | 0.18 × damage per second per stack (v0.16d; was 0.12); freed: a cloud (radius 50, 2.5 s, a stack per s) | half a heart every 4 s at most (the firewall first) | 4 s (you 1.2 s, refreshed in a cloud, no stacks on you); intensity, 5 stacks | yes |
| `deadline` | Deadlinepaniek / Deadline Panic | speed × 1.3, aim +25°, no leading shots | move × 1.15, fire × 1.3, aim +8° | 3 s (you 4 s); refresh | yes |
| `meeting` | Vastgezet in een overleg / Stuck in a Meeting | rooted, starts no attack | - | 1.2 s; refresh; 3 s immune after | half as long |
| `cc` | In de CC / CC'd | damage taken × 1.2; a hit jumps once to the nearest other CC'd within 160 for 30 % | - | 6 s; refresh | yes |
| `ooo` | Afwezig / Out of Office | wanders off, ignores you, no attacks; a hit after 0.3 s ends it | - | 2 s; refresh | immune |
| `cake` | Taart in de kantine / Cake in the Canteen | walks to the nearest cake (a lure zone), no attacks; three hits end it | - | 3 s; refresh | immune |
| `jam` | Papierstoring / Paper Jam | 60 % of its attacks fail: the tell plays and ends in a paper puff (the combat stream) | - | 5 s; refresh | 30 % as long |

New fields (all optional; `core/data/statuses.json` `_doc` lists them): `target` (enemy, player,
both), `player` (the player side: `duration`, `moveMult`, `fireRateMult`, `swingMult`,
`damageTakenMult`, `aimSpread`, `heartEvery`, and since v0.17 `locksHeart`: a bad status that holds
the rightmost free red heart container while it is on you, docs/plans/v0.17.md §5.3), `stack` (`mode` refresh, extend or intensity; `add`;
`max`), `cancels`, `windupMult`, `attackRateMult`, `aimSpread`, `noLead`, `noAttack`, the behaviours
`root`, `wander`, `lure`, `jam`, `mark` with their numbers (`jamChance`, `endHits`, `endAfter`,
`jump`), `immuneAfter`, `boss` (duration factor on bosses, 0 immune), `onFreed` (a zone) and
`icon`. An intensity status keeps one timer: when it runs out one stack goes and the timer starts
again, so stacks wear off one by one.

**On the player** the statuses live in their own block (`CoreSim.p_status`, `p_stacks`); their
factors (`p_move`, `p_fire`, `p_swing`, `p_taken`, `p_spread`) are the last factor, after the
soft knees of `docs/reference/stats.md`. Counterplay: a heal or the Coffee Pot clears Monday, each
Desk Hop takes a second off it, Weekend and Monday cancel each other, step out of a toxic cloud
(it stops after 1 s). No status stuns the player.

**Zones** (`CoreSim.zones`, `add_zone`): a patch that puts its status on whoever stands in it
every `every` s. The player's zones touch colleagues (a toxic colleague's cloud, the Paper
Crown's cake), an enemy's zone touches the player (HR's slam). At most 16; above that a new one
merges into the nearest of its status. A cloud from a freed colleague counts as a spawn: one
level deeper, none past the recursion depth (spec §5.4).

**Who applies them** (v0.16a): the Project Manager's ticket and the Hangover's coffee ring give
you Monday; De Zwam's spores and HR's slam (a toxic patch) Toxic; the Influencer and the
Marketeer hype their colleagues (Weekend); the Great Deadline's ticks panic its own. Items: the
eight passives of `docs/plans/v0.16.md` §3 (#33-40) and the weapons of v0.16b-c.

**Seen**: an icon per status (`themes/b_helpdesk/status/<id>.png`, 8 px, a shape each); over a
colleague the two that last longest, on you under the uptime row with a bar that drains. Mood
looks on you: Monday greyer and a pixel lower, Weekend a warm glow, Toxic olive wisps, Deadline a
jitter.

Fields: `duration`, `speedMult`, `dps` (× the player's damage stat), `stun`, `damageTakenMult`,
`behaviour` (`charm` or `flee`).

## Reactions

When status `b` lands on an enemy that has status `a` (either order), the effect runs, then the
`consume` statuses are removed. A reaction never triggers another reaction.

| a + b | Effect | Params |
|---|---|---|
| burn + wet | `area_damage` (steam / short circuit) | radius 40, damageMult 1.5; consumes both |
| wet + shock | `spread_status`: every wet enemy within `radius` (140 units) gets shock and damage, each enemy at most once per 0.5 s (v0.4; before: every wet enemy in the room on every shocked hit, the room-wide nuke of quarter 2) | damageMult 0.75 |
| freeze + shock | `bonus_damage` | damageMult 2.0; consumes freeze |
| corrupt + fear | `bonus_damage` | damageMult 1.0; consumes fear |
| monday + weekend | `cancel` (v0.16) | both removed |
| toxic + wet | `spread_status`: slow to every toxic colleague within 80 (diluted) | consumes toxic |
| cc + shock | `spread_status`: shock to every CC'd colleague within 160 | damageMult 0.5 |
| cake + toxic | `spread_status`: two toxic stacks to everyone at the cake ("bad cake") | radius 120 |
| meeting + jam | `bonus_damage` | damageMult 1.5; consumes jam |

Effects the Core knows: `area_damage`, `spread_status` (v0.16: `stacks`), `bonus_damage`, `cancel` (v0.16). Since v0.4 reactions, damage over time and charm hits use the player's hit damage including the item-stacking factor (`CoreSim.stack_factor`, `docs/reference/tuning.md`). A new row needs no code;
a new effect kind is a generic Core extension. M1 keeps the reactions minimal; M2 adds the
spec's `shatter` damage tag and the corrupt-minion rule.
