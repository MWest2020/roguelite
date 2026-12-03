# Item visuals: fields for the M1 item schema

Extension of the item format of `docs/spec.md` §6.5, proposed 3 December 2026 after Mark's mail
(projectiles as item-driven objects). **Status: waits for Mark's approval** (issue labelled
`waiting-on-mark`); default: M1 builds the schema with these fields. **Implemented in M1**:
`core/item_schema.gd` checks them (`docs/reference/item-schema.md`; skins 12-24 px because the
first-batch mouse sprite is 14 px) and `core/build.gd` applies the selection rule. The why and the look are in
`docs/explanation/style-guide-b.md` §4; this page is the field list the schema validator checks.

## `visual` in an item file

| Field | Type | Rule |
|---|---|---|
| `sprite` | string, theme-relative path | the item icon (spec §6.5) |
| `projectileTint` | `#RRGGBB` or absent | spec §6.5; tints only the theme's default bullet skin and the beam core; lightness >= 70 %; rejected: hue 300-360 or 0-20 degrees (enemy magenta) and the player orange `#FF9F1C` |
| `projectileSprite` | object or absent | the item's projectile skin, below |

## `visual.projectileSprite`

| Field | Type | Rule |
|---|---|---|
| `skin` | string, theme-relative path | PNG on the game grid, pointing right; the M1 sprites are 12-24 game pixels long (drawn for the old 640x360 grid; the art pass at 960x540 makes them 24-36, style guide §10); the first-batch mouse sprite is 14 px |
| `fits` | array of render modes, at least one | `bullet`, `laser`, `wave`, `boomerang`, `orbit`, `arc`, `explode-at-range` |
| `orient` | enum | `velocity`, `spin`, `tumble`, `fixed` |
| `trail` | string or `null` | an engine-drawn accent, first value `cable` |

## `projectileDefaults` in `theme.json`

An object with one skin path per render mode, at least `bullet` and `laser`. Example for Theme B:
`{"bullet": "projectiles/default.png", "laser": "projectiles/beam.png"}`.

## Player ticket and enemy bad ticket

The theme default skin is the ticket (v2, Mark's mail of 3 December 2026), and the only M1 enemy
shot is the bad ticket (theme.json `enemyShots.card`). How they stay apart (shape, edge,
colour, opacity) is in style guide §3 rule 2; the item schema rejects any `projectileTint` in the
enemy's magenta range, so no item can make the player's ticket look like the bad one.

## Selection (Core, theme-agnostic)

Render mode from the shape module of the highest-quality item (none: `bullet`); skin from the
highest-quality carried item (passive, active, trinket) whose `fits` has that mode, else the
theme default; one trail from the highest-quality item with a `trail`; every tie on quality goes
to the item picked up last. Children of modules inherit the parent's skin; a familiar uses its
own item's skin, else the player's. Full rule: style guide §4.3.
