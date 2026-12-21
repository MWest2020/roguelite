# Item icons: the style (v0.15n)

Mark's mail of 21 Dec 2026, on preview polish-4: "Yes, goed werk. Wel, voordat we echt verder
ontwikkelen: kunnen we qua items deze stijl benaderen? Characters in terms of clarity: die zijn
crisp. ... denk beter nu nog eens goed kijken dan later." He sent two reference sheets (item icons
and character portraits) from a commercial game.

**Concepts only** (AGENTS.md rule 2): we took the general qualities of those sheets, never a shape,
an item, a name or a character. Nothing in the repository names the reference.

## What we had (v0.15m)

| Finding | Detail |
|---|---|
| 35 of 80 items had no icon | the pedestal showed the theme's default shot (the ticket) for all of them: 35 identical pedestals |
| 6 more showed their shot skin | a projectile skin with the shots' light-cyan glow rim, not an object |
| three outline systems | ink outline (the drawn icons), a light glow rim (the shot skins), none (some v0.10 mutation icons) |
| sizes 10x13 to 14x13 | each batch drew to its own box |
| no palette rule | per icon whatever colours the object had; several icons with three or four saturated colours |
| noise | 1-pixel grain inside the mutation icons (gills, wings, eyes), dark details on dark bodies |

Sheet: `docs/images/v0.15n/item-icons-before-after.png` (every item, before and after, 4x).

## The rules

| Rule | Value | Checked by |
|---|---|---|
| Grid | every icon 16x16 game pixels; the object at most 14x14 inside its outline, centred | `art/items-v15n/build.py`, `tests/unit/test_v15n_icons.gd` |
| One object | one thing per icon, recognisable from its silhouette alone; no text, no numbers (rule 9) | review (agy, Mark) |
| Outline | 1 px ink `#14121C` all round the silhouette, 8-neighbour (as thick on a diagonal as on a straight); every edge pixel is ink | build check, test |
| Inner lines | ink only where two parts must separate (a lid, a handle gap); no 1-px dot patterns | review |
| Light | from the top left: a colour area's top edge takes its ramp's light tone, its bottom and right edges the dark tone (areas 1 px thin stay flat); one white glint at most | the build does it, the same way for every icon |
| Shadow | the form shadow only (the dark tone); the pedestal casts the floor shadow | - |
| Palette | 7 neutral ramps (charcoal, metal, paper, office beige, wood, coffee, skin) and 6 accent ramps, 3 tones each, plus ink and white | build check: no other colour |
| One accent | exactly one saturated ramp per icon, covering at least 15 % of the object, so the category reads at a glance | build check |

### One accent colour per category

| Category | Accent | Which items |
|---|---|---|
| Shots: changes what you fire | orange `#FF9F1C` | tags `projectile`, `beam`, `laser` |
| Melee | red `#E5484D` | tags `melee`, `lash`, or a `swing` |
| Active (a button press) | cyan `#36C3F2` | `type: active` |
| Mutation, transformation | violet `#9B5CFF` | tags `mutation`, `transformation`, `transform:*` |
| Companion (familiar) | yellow `#F2CE36` | `type: familiar` |
| Passive (stats, movement, defence) | green `#47C774` | everything else |

The order decides a tie: mutation, active, melee, companion, shots, passive (`category()` in the
build). An object whose colour *is* the object keeps it instead (still one accent): the fire alarm
and the emergency stop are red, the rubber ducks yellow with an orange beak, the service pin gold
(`OWN_COLOUR`).

## Making or changing an icon

1. Draw the map in `art/items-v15n/icons.py`: flat colour letters (lowercase = a ramp's base,
   uppercase = its dark tone, `k` ink, `w` the glint, `.` empty). The build adds light, shadow
   and outline.
2. `uv run --quiet --with pillow python art/items-v15n/build.py` writes the icon to the item's
   `visual.sprite` (or `props/icon-<id>.png` for a new item; set that path in the item file),
   the eye looks of the blinking icons (`LOOKS`, theme.json `blink`) and the sheet
   `docs/images/v0.15n/item-icons.png`; it fails on any broken rule.
3. A new PNG needs its `.import` (`godot --headless --path . --import`).

The older icon scripts (`art/items-v13`, `art/items-v14`, the `props-v*` icon parts) are
superseded: running one of them again overwrites a v0.15n icon with its old look.

## Review

agy (`agy -p` on the before/after sheet), three passes: 6/10 (accents of 1-3 pixels, dark on dark,
look-alikes, 1-px noise), 7.5/10, 8.2/10. What it still names: the rubber band ball, the spilled
coffee, the spaghetti and the shredder read less well than the rest; a few icons are flat
front views next to 3/4 views. Those go to Mark in the judge list rather than another round.

## Characters

The four playable characters were already in this direction (1 px ink outline, big heads, a floor
shadow). `art/crisp-v15n/build.py` is a small, shape-neutral clean-up of the walk strips: single-pixel
specks inside an area take the area's colour (the model-sheet reduction left grain in hair, shirts
and trousers; eyes, mouth and highlights are kept), loose 1-4 pixel bits go, and every edge pixel is
ink. No frame, pose or size changes, so the worn pieces, the Super Senior strips and the hitbox stay
aligned; the Super Senior strips keep their designed sparks. Sheet:
`docs/images/v0.15n/characters-before-after.png`.

A deeper character pass (bigger heads, a redraw at game size) would be a design change of its own;
it is a question in the judge list, not part of this change.
