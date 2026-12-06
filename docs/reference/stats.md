# Stats: the fixed computation order

Spec §4: stats are `(base + flat) × mult`, in a fixed, documented order, so stacking is
predictable. Implemented in `core/stats.gd` (`StatBlock`), tested in `tests/unit/test_stats.gd`.

## Order

1. **base**: the character's base value (until characters exist in M2, the table below).
2. **+ flat**: the sum of every carried item's `stats.<stat>.flat`, one term per copy.
3. **× mult**: the product of every carried item's `stats.<stat>.mult`, one factor per copy.
4. **limits**: floors that keep the simulation meaningful, the fire-rate soft cap and the
   move-speed hard cap. Damage has no hard cap (spec §2.3: overpowered is a feature).
5. **v0.4 diminishing returns** (`SOFT_KNEES`; Mark's playtest of 5 Dec 2026: "overpowered after
   floor 5, during the 2nd run you one-shot every room"): above a knee a stat keeps growing, but
   slower: `knee x (v / knee)^power`. Damage: knee 2 x base (7.0), power 0.55; health: knee 2.5 x
   base (15 half-hearts), power 0.6, rounded down to whole half-hearts. Every item and perk still
   adds; the measurements are in `docs/reference/tuning.md`.

Flat always comes before mult, whatever the pickup order: base damage 3.5, an item with `mult 2`
picked up before an item with `flat 1` gives (3.5 + 1) × 2 = 9.

NaN is never clamped away: a NaN stat is a bug and the synergy fuzzer must see it.

## Stats, base values and limits

| Stat (JSON key) | Base | Unit | Floor | Cap |
|---|---|---|---|---|
| `health` | 6 | half units (uptime segments) | 1 | 48 (stability); v0.4 soft knee above 15 |
| `shield` | 0 | half units (firewall) | 0 | none |
| `damage` | 3.5 | per projectile | 0.1 | v0.4 soft knee above 7.0 (no hard cap) |
| `fireRate` | 4.0 (2.5 before the tempo pass) | shots per second | 0.25 | soft: above 8, `8 + sqrt(v - 8)` |
| `range` | 280 | world units (the room is 960x540 units, 2 per game pixel) | 60 | 2000 (stability) |
| `shotSpeed` | 1.0 | × 300 units/s (240 before) | 0.3 | 4.0 (tunnelling at the fixed tick) |
| `moveSpeed` | 1.0 | × 170 units/s (125 before) | 0.3 | 2.0 hard cap (readability, spec §4) |
| `luck` | 0 | +2 % per point on "chance" effects | -10 | none |
| `themeStat` | 100 | the theme's stat (Sanity, Heat), 0-100 | 0 | 100 |

Module-spawned projectiles (splinters, chain jumps, kill bursts) fly 60 % of the range.
