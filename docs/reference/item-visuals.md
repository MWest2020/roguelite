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
| `skin` | string, theme-relative path | PNG on the game grid, pointing right; 12-24 game pixels long on the 480x270 grid (style guide §10); the first-batch mouse sprite was 14 px, the v0.4 mouse is 21x16 with its cable drawn in |
| `fits` | array of render modes, at least one | `bullet`, `laser`, `wave`, `boomerang`, `orbit`, `arc`, `explode-at-range` |
| `orient` | enum | `velocity`, `spin`, `tumble`, `fixed` |
| `trail` | string or `null` | an engine-drawn accent, first value `cable` |

## `projectileDefaults` in `theme.json`

An object with one skin path per render mode, at least `bullet` and `laser`. Example for Theme B:
`{"bullet": "projectiles/default.png", "laser": "projectiles/beam.png"}`.

## Player ticket and enemy bad ticket

The theme default skin is the ticket (v2, Mark's mail of 3 December 2026), and the only designed
enemy shot is the bad ticket (theme.json `enemyShots.card`; no enemy throws it for now, style
guide §5.1). How they stay apart (shape, edge,
colour, opacity) is in style guide §3 rule 2; the item schema rejects any `projectileTint` in the
enemy's magenta range, so no item can make the player's ticket look like the bad one.

## Selection (Core, theme-agnostic)

Render mode from the shape module of the highest-quality item (none: `bullet`); skin from the
highest-quality carried item (passive, active, trinket) whose `fits` has that mode, else the
theme default; one trail from the highest-quality item with a `trail`; every tie on quality goes
to the item picked up last. Children of modules inherit the parent's skin; a familiar uses its
own item's skin, else the player's. Full rule: style guide §4.3.

## Wearables (v0.3)

Mark (4 Dec 2026): "Changes in appearance on the main character". An item may carry
`visual.wear`: a key of the theme's `wear` table (theme.json). While the item is carried the player
wears that overlay: a strip of four frames aligned to the player's walk cycle (drawn by agy,
`art/props-v03/build.py`), following the player's frame and facing, layered in the table's order.
One overlay per key, whatever the number of items that give it.

| Key | Look | Items |
|---|---|---|
| `cape` | a beige tablecloth as a hero's cape | Opgevoerde Nietmachine (unlocked by the first boss) |
| `stain` | a coffee stain on the shirt | Gemorste Koffie, Lauwe Filterkoffie |
| `tie` | a red office tie | Dikke Beleidsmap, Escalatie |
| `cable` | a network cable worn as a bandolier | Rol Netwerkkabel, Glasvezel |
| `medal` | an employee-of-the-month medal | Gel-polssteun (unlocked by Potloodnek) |
| `badge` | a second visitor badge on a blue lanyard | Inwerkkaart |
| `shades` | sunglasses | Achterdeur, Laserpointer |
| `partyhat` | a party hat | Reply All |

### v0.14 worn items (Mark, 17 Dec 2026: "Headhunter's Hat item: no hat appears on the character - missed chance. Items that are wearables should show on the character.")

Drawn by code on the player's frame and walk cycle (`art/wear-v14/build.py`). A strip keeps the
player's width (four frames) but may have rows on top (a hat, rising hair): `game/main.gd`
`_align_wear` draws every strip bottom-centred on the feet. Layer order (theme.json `wear`): the
board and the skates first, the mutations, the Super Senior tiers, then the headset, the hat and the
two carried melee weapons on top.

| Key | Look | Items |
|---|---|---|
| `board` | a white board under the feet with a glow strip, hovering a pixel on the step | Hoverboard |
| `skates` | white inline skates over the shoes, wheels below | Rollerblades |
| `headset` | big fresh white cushions and a mint band | Verse Oorkussens |
| `hat` | a brown fedora with a red band | Jagershoed, THE HEADHUNTER |
| `keyboard` | the beige keyboard carried upright in the right hand | Vijfkilotoetsenbord |
| `pointer` | the telescopic pointer drawn out from the right hand, a red tip | Telescoopwijzer |
| ~~`senior_1` .. `senior_5`~~ | retired in v0.15b (Mark: "the super senior hair is the same for all ... It looks bad"): each character now wears its own tier strip, `characters/senior/<id>-<tier>.png` (theme.json characters `senior`, `art/characters-v15/senior.py`); the game falls back to these keys only for a character without its own strips. |

### v0.10 mutations (Mark, 14 Dec 2026: "Some pickup need to (drastically) alter the character")

Drawn by code (`art/mutations-v10/build.py`), layered in this order so several stack readably. A
mutation item carries the tags `mutation` and `set:mutation`; the item tagged `transform:mutation`
(with `needs:3`) joins the build once three different ones are carried (CoreSim.transforms) and
wears `m_full` on top.

| Key | Look | Item |
|---|---|---|
| `m_shadow` | a second shadow with two eyes | Tweede Schaduw |
| `m_wings` | small membrane wings | Vliesvleugels |
| `m_crystals` | teal crystals on the shoulders | Kristalhuid |
| `m_tentacle` | a violet tentacle from the shoulder | Tentakelarm |
| `m_gills` | gills and a fin crest | Kieuwen |
| `m_eyes` | small eyes on arms and torso | Oogjes Overal |
| `m_eye3` | a third eye | Derde Oog |
| `m_halo` | a void ring with stars around the head | Leegte-aura |
| `m_full` | teal seams and a violet rim over the body | Onboarding Voltooid (the transformation) |

A pedestal shows an item's own `visual.sprite` icon when it has one (v0.10), else its projectile skin.
Since v0.15n every item has one: 16x16, one style, one accent per category (`docs/reference/item-icons.md`).

## v0.16: skin alterations, one look per body zone

Mark, 21 Dec 2026: "skins alteration (zoals de zonnebril etc.) voor vrijwel elk status-aanpassend
item" (docs/plans/v0.16.md §4). Every item that changes a stat, the movement or the swing, applies
a status or sets one off carries `visual.wear` (enforced by `tests/unit/test_v16d.gd`). Each wear
key sits in one body zone (theme.json `wear_zones`: head_top, ears, eyes, mouth, neck, torso,
right_hand, left_hand, feet, back); the game shows one look per zone (`game/wear_zones.gd`): the
item of the highest quality, a tie to the one picked up last. The mutations have no zone and always
show. Shirts (and the static hair) have a strip per character (`wear_variants`), and come off while a
Super Senior form redraws the body. Mood looks while a status is on you are drawn by the game
(Monday greyer and a pixel lower, Weekend warm, Toxic wisps, Deadline jitter). Strips:
`art/wear-v16/build.py`; sheets `docs/images/v0.16/wear-v16.png`, `skins-mockups.png`.
