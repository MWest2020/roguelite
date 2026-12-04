# themes/

One folder per Theme Pack: data (items, enemies, floors, reactions' names), sprites, audio and
translations (CSV for `TranslationServer`). No code that changes Core behaviour; a theme that
needs new behaviour asks for a generic Core extension instead (spec §12, M4).

- `b_helpdesk/`: "Have You Tried Turning It Off And On Again" (16+), the vertical slice, first.
- `a_druppel/`: "Druppel" (all ages), after M3, on the same Core.

Each pack has a `theme.json` with at least `id`, `name` and `rating`. A playable pack also has:
`itemTheme` (the items' `theme` letter), `strings` (CSV with `keys,en,nl`), `items` (folder of
item JSON, schema in `docs/reference/item-schema.md`), `enemies`, `player`, `palette`,
`projectileDefaults` (one skin per render mode, at least `bullet` and `laser`), `trails` and
`enemyShots` (a sprite per Core shot shape the theme's enemies use: circle, diamond, arrow,
star, card). Optional: `rooms` (room templates: the furniture in the middle of a room, obstacles
for the Core and props for the view; format and rules in the file's `_doc`, checked by
`tests/unit/test_room_templates.gd`).

Theme B in M1: 17 items wiring all 15 modules, the four enemies of the approved model sheets as
zombie-like chasers that hurt on contact (no enemy shoots for now, Mark's mail of 4 Dec 2026: the
bad ticket stays designed in `enemies.json` `attacks`, unused until each enemy type's design), the ticket as the
default player shot, and the first-batch projectile sprites and model sheets (Mark's approval
pending, issue #6; default: M1 uses them). The sprites are copies of `art/projectiles/sprites/`
and `art/model-sheets/sprites/` (provenance there: `provenance.yml`). `enemyShots` orient
`velocity4` turns a shot in right angles only, whose pre-rendered frames are exact pixel copies
(the bad ticket keeps its torn ends).
