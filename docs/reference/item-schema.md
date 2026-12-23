# Item schema (M1)

Spec §6.5 plus `docs/reference/item-visuals.md`. One JSON file per item under
`themes/<theme>/items/`. Validator: `core/item_schema.gd` (`ItemSchema`), run in CI by
`tests/unit/test_theme_items.gd` and from the command line by
`godot --headless --path . --script res://tools/validate_items.gd -- b_helpdesk`.

| Field | Required | Rule |
|---|---|---|
| `id` | yes | lower_snake_case, unique in the theme |
| `theme` | yes | the theme's `itemTheme` letter (`"B"`) |
| `name`, `flavor` | yes | **translation keys** (UPPER_SNAKE_CASE) present in the theme's string table, never text (AGENTS.md rule 9; this deviates from the literal strings in the spec's example) |
| `type` | yes | `passive`, `active`, `trinket`, `consumable`, `familiar` |
| `quality` | yes | whole number 0-4 |
| `pools` | yes | non-empty; `treasure` (v0.2: the weapons on the pedestals), `chest` (v0.2: passive, active and familiar items from chests), `shop`, `boss`, `secret`, `deal`, `challenge`, `curse`; v0.15b `legendary` (only, and only with a `legendary` block: never drawn from a pool) |
| `tags` | yes | `word` or `kind:word` (`set:bureaucracy`, `status:wet`) |
| `stats` | no | `{ "<stat>": {"flat": n, "mult": n} }`; stats from `docs/reference/stats.md`; flat within ±1000, mult 0.01-10 |
| `modules` | no | `[{"hook", "module", "params"}]`; module and hook from `docs/reference/modules.md`, params known and in range |
| `visual.sprite` | no | theme-relative `.png` that exists (item icons arrive in M2) |
| `visual.projectileTint` | no | `#RRGGBB`, lightness ≥ 70 %, hue not in 300-360 or 0-20°, not the player orange |
| `visual.projectileSprite` | no | `skin` (existing `.png`, 12-24 px long), `fits` (render modes), `orient` (`velocity`, `spin`, `tumble`, `fixed`), `trail` (`null` or a trail the theme declares under `trails` in `theme.json`; Theme B: `cable`) |
| `unlock` | no | string: `"default"`, or `"achievement:<id>"` (the item joins the pool once that achievement of the theme's `achievements.json` is earned, `game/progress.gd`) |
| `familiar` | no | only for `type: familiar`: `{"kind": "guard" or "shooter", "interval": 0.2-10 s, "damageMult": 0-10, "sprite": theme-relative .png}`; unknown keys are errors |
| `active` | no | only for `type: active` (the card button, right mouse): `{"effect", "seconds": 0-30, "charges": 1-12}` plus, since v0.5, the effect's numbers and its charge rule. Effects: `freeze_enemies` (everyone stands still `seconds`), `shockwave` (`damage` x the player's damage to every enemy within `radius`, pushed away), `nuke` (`share` of every enemy's maximum hit points, bosses and champions `boss_share`), `heal` (`heal` half-hearts; keeps its charge at full health), `charm` (ordinary enemies turn on each other `seconds`), `shield` (nothing hurts the player `seconds`). Charge rule: `rooms` (one charge per that many cleared rooms, default 1), `kills` (one per that many freed colleagues) or `per_floor: true` (all charges back on a new floor, none from rooms: the one you save for the boss). A run starts with one active item drawn from the unlocked ones (loot stream). Unknown keys are errors |
| `lash` | no | v0.12, any type (the Tentacle Arm): the use button (E, space, the touch USE) lashes out along the aim when nothing else is in reach to use. `{"reach": 40-400 units, "cooldown": 0.3-10 s, "hold": 0-3 s, "pull": 0-1, "damage": 0-10}`: it grabs the nearest colleague in a cone in front, breaks off what it winds up or runs (not a boss's phase change), holds it `hold` s (no feet, no attacks, its shield down; a boss half as long), pulls an ordinary colleague `pull` of the way in and deals `damage` x a shot's damage; with no colleague in reach it reels in the nearest heart, firewall or coin; enemy shots along the arm are swatted away. Several items: the best of each number, and every extra one reaches 50 units further (`CoreSim._lash`). Unknown keys are errors |
| `senior` | no | v0.14, any type: the Super Senior meter. `{"fill": 0.1-5 (x how fast freed colleagues fill it), "tier": 0-4 (tiers the first transformation skips), "time": 0-10 s (added to every transformation), "bar": 0-1}`; v0.15b `bar` 1: carrying the item gives the run the meter at all, when the levels config's `senior` has `needs_item` (Theme B: the Twenty-Year Service Pin) |
| `swing` (v0.16 keys) | no | the melee families of docs/plans/v0.16.md §2.2, on top of the v0.13-v0.15 keys (ItemSchema.SWING_KEYS): `status` (a core status id) on every struck colleague with `status_chance`, for `status_time` s, on every `status_every`-th swing only when set; `combo`: every n-th swing does `combo_damage` x and stuns `combo_stun` s; `pierce`: a thrust that hits the pierce + 1 nearest in its arc (`arc` may be 10-360); `parry`: for that many s after a swing, shots coming into its arc are batted back at the shooter as your shots (`parry_damage` x a shot's damage; with only `parry_damage`, a swatted shot goes back); `spin` 1: all the way round, walking at `spin_move` x meanwhile; `hold`: s of fire held with a colleague in reach before the swing (only while every carried swing holds); `twin`: two half swings, left now, right `twin` s later. Several swings: the best of each number (the most often for combo, status_every, twin, hold), each item's own status |
| `legendary` | no | v0.15b, with the one pool `legendary`: `{"chance": 0-1, "from_floor": 1-40, "to_floor": 1-40, "boss": 0-1}`. At the start of a run the Core draws, from the run's own seeded `legendary` stream (so it never moves a floor, an offer or a chest), whether the item appears (`chance`), on which floor (from_floor..to_floor, 1-based) and where: the boss room's reward with the share `boss`, else the floor's treasure room. It stands on a pedestal of its own below the weapons; taking it leaves them (`CoreSim._plan_legendaries`, `_place_legendaries`) |
| `triggers` | no | v0.16 (docs/plans/v0.16.md §2.3): a list of `{"on", "status", ...}` that set a core status off. `room_clear` (a cleared room: on you), `below_health` (`hearts`: at or below, on you, refreshed), `active` (your active item is used: on you, or with `zone` `{"radius", "seconds", "every", "ahead", "lure": 0/1}` a zone of that status `ahead` units along the aim), `streak` (`count` colleagues freed within `window` s: on you), `proximity` (`radius`: each colleague that close once, on it), `first_hit` (the first hit on each colleague, on it); `seconds` (0: the status's own duration). The Loud Shirt, the Headband, the Slippers, the Paper Crown, the Lanyard of Badges, the Four-Day Week |
| `statusMods` | no | v0.16: `immune` (status ids that never land on you), `enemyTime` / `selfTime` (status id -> duration factor 0.05-10 on colleagues you hit / on you), `zoneFire` (status id -> fire-rate factor while you stand in a zone of it). The Pyjama Top, the Dust Mask, the Four-Day Week |

Unknown fields are errors (they are usually typos). The skin length range is 12-24 px rather than
the style guide's 16-24 because the approved mouse sprite is 14 px long (game pixels on the
480x270 grid, style guide §10).

The schema is the same for every theme; checks that need the theme's files (strings, sprites,
image sizes) come in through callables, so the Core never opens a theme folder.
