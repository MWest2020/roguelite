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

Effects the Core knows: `area_damage`, `spread_status`, `bonus_damage`. Since v0.4 reactions, damage over time and charm hits use the player's hit damage including the item-stacking factor (`CoreSim.stack_factor`, `docs/reference/tuning.md`). A new row needs no code;
a new effect kind is a generic Core extension. M1 keeps the reactions minimal; M2 adds the
spec's `shatter` damage tag and the corrupt-minion rule.
