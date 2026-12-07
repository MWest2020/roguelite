# core/

The gameplay engine shared by every Theme Pack (spec §5, §11). How it is built and why:
`docs/explanation/core-architecture.md`.

| File | What |
|---|---|
| `sim.gd` (`CoreSim`) | the fixed-tick simulation of one room: player, enemies, shots, statuses, waves, doors |
| `projectiles.gd` (`ProjectileManager`) | up to 600 player projectiles in packed arrays; merge above the cap |
| `modules/` | the projectile modules on six hooks and their registry (`docs/reference/modules.md`) |
| `build.gd` (`Build`) | carried items → stats, module lists per hook, projectile look (style guide §4.3) |
| `stats.gd` (`StatBlock`) | `(base + flat) × mult` in a fixed order (`docs/reference/stats.md`) |
| `status_table.gd`, `data/` | statuses and reactions as data (`docs/reference/statuses.md`) |
| `item_def.gd`, `item_schema.gd` | typed item Resource and the schema validator (`docs/reference/item-schema.md`) |
| `rng_streams.gd` | seeded layout, loot, combat and visual streams |
| `tuning.gd` (`Tuning`) | the balance knobs the Core reads at run time (player base stats, damage both ways, floor factors, drops, rarity); the game fills them from the theme's balance file (`game/balance.gd`, `docs/how-to/tweak-and-run.md`) |
| `room_layout.gd` | the room: doors, template furniture and wall desks (data from the theme), shot grid, steering around obstacles |
| `enemy_pool.gd`, `enemy_shots.gd`, `loot.gd`, `sim_bot.gd` | enemies, enemy shots, loot draws, the auto-player |

The Core knows no themes (spec §7). Nothing in this folder names a theme, loads a path under
`res://themes/`, or contains theme text, sprites or audio. A theme is handed to the Core as data
(item definitions, enemy definitions). `tests/unit/test_architecture.gd` fails the build if code
here mentions a theme.
