# Style guide, Theme B: *Have You Tried Turning It Off And On Again*

**Decided, 3 December 2026: direction A, crisp pixel art.** Mark chose it in his reply to the
style frames (mail of 3 December 2026): *"A, 100%"*, and in the same mail: the player's bullets
become themed objects that depend on the item (computer mice, keyboards, phones, pencils, lasers;
the piercing pencil item is called "Mulder"). Sections 4 and 10 carry those two decisions; B and C
are archived in `art/style-frames/` (the README keeps the comparison).

Production references: `art/model-sheets/` (one fixed look per character, against character
drift; Mark's approval of the first batch is pending) and `art/projectiles/` (the projectile sprites and the readability checks). Source of truth
for content and tone: `docs/spec.md` §0, §1, §2, §5, §9 and §11. Where this guide and the spec
disagree, the spec wins.

## 1. Mood in one paragraph

A helpdesk floor at the end of a late shift that never ends. Grey-blue carpet tiles, beige desks,
boxy monitors, a printer that is up to something. The light comes from fluorescent panels: pale,
slightly green, one of them always flickering. The horror is in the light, the sound and the UI,
never in bodies. When C.T.H.U.L.H.U. is near, colour drains towards cold cyan and violet, pixels
glitch, static crawls over surfaces, and the interface starts to lie. It stays dry and funny: the
enemies are colleagues you recognise, not monsters you pity.

**No gore, ever (spec §0).** No blood, wounds, bodily fluids, teeth, flesh or mutilation. A defeated
enemy is *freed*: a short puff of teal and violet glitch pixels and static, then a confused, ordinary
colleague walks off. Coffee is the only liquid that spills, and it is brown.

## 2. Palette

Base resolution 480x270 game pixels since the M1 art pass of 3 December 2026 (section 10 has
the grid rules and the decision, and why the 960x540 step of the same day was reverted),
integer-scaled to 1920x1080 (4x) and 3840x2160 (8x). The palette has three groups: the office (the world),
the signal colours (gameplay that must be read), and the AI (dread). Signal colours are reserved:
nothing in the world may use them at full saturation.

| Token | Hex | Use |
|---|---|---|
| `ink` | `#14121C` | outlines, HUD background, text on paper |
| `night` | `#1E2230` | darkest background, UI panels |
| `slate` | `#3B4558` | carpet tiles (dark), item slots |
| `carpet` | `#56607A` | carpet tiles (light), walls in shadow |
| `wall` | `#8C93A3` | walls, partitions |
| `desk` | `#C8B48E` | desks, cardboard, old plastic |
| `paper` | `#F4F1E8` | paper, invoices, dialog bodies, UI text on dark |
| `fluorescent` | `#E8F5C8` | light panels and their pools of light |
| **signal** `player` | `#FF9F1C` | the player's lanyard and accents; only the player wears this orange |
| **signal** `player-shot` | `#A8F0FF` | the 1-game-pixel light rim around every player projectile (an object, section 4), and the laser beam; projectiles drawn at 75 % opacity, never an `ink` outline |
| **signal** `enemy-shot` | `#FF2E88` | enemy projectiles: filled magenta body, `#FFFFFF` core, 1-game-pixel `ink` outline, 100 % opacity |
| **signal** `danger-zone` | `#FF2E88` at 35 % | floor telegraphs (deadline zones, stand-up rings) |
| `uptime-on` | `#9BE564` | uptime segments that are up |
| `uptime-off` | `#3A3F4E` | uptime segments that are down (also hollow or dark: never colour alone) |
| `firewall` | `#4DA3FF` | firewall shields |
| `alert` | `#E5484D` | error dialogs, the invoice when it climbs |
| **AI** `possessed` | `#2DE2C4` | glowing earpieces, blank eyes, freed-colleague glitch puffs |
| **AI** `void` | `#6B3FD8` | cosmic matter, forbidden-knowledge items |
| **AI** `void-deep` | `#1A1033` | the depths of the void, floor 5 backgrounds |
| **AI** `glitch-cyan` / `glitch-red` | `#00E5FF` / `#FF3B5C` | chromatic split and glitch slices only |

**Sanity grade.** As Sanity drops, a colour grade (a shader, not new sprites) pulls the office
colours towards `#5FD3E6` and `void-deep` and lowers saturation. The signal colours are exempt
from the grade: the player, the player's shots and the enemy shots keep their colours at any
Sanity.

## 3. Readability rules (spec §2.4, §11; quality bar line 1)

These are hard rules for production: from M2 on, an asset that breaks one is rejected before Mark
sees it. The exploration frames in `art/style-frames/` were made to compare directions and break
rules 2, 4 and 5 in places; their README lists where, and those findings shaped these rules.
**Direction A's known weakness** in the frames was that its hollow magenta enemy shots faded into
the mid-grey floor in greyscale; rules 2 and 4 fix it (filled shapes, white cores, a real grid).

1. **The player's hitbox is always drawn** by the engine on top of everything: a white core with
   an `ink` ring (in direction A at 480x270 the core is 4x4 game pixels since v0.2, exactly the Core's
   hitbox of radius 4 world units (2x2 and radius 2 before Mark's playtest of 4 December 2026:
   "hitboxes moeten groter"); a 12 px dot with a 22 px ring otherwise), plus a thin `player`
   orange ring and an outer `ink` ring. An enemy shot's collision is smaller than its sprite
   (generous on purpose: it hurts only when its centre is within about 4 game pixels of the player's centre, the shot's radius plus the hitbox). No effect, glitch, Sanity grade or familiar may
   cover it.
2. **Enemy projectiles differ by shape, not only colour.** Each family has its own silhouette and
   every one has a dark outline and a bright core, so it reads on any floor and in greyscale:

   Enemy shots are **simple filled geometric shapes**, never objects: that is what tells them
   apart from the player's shots (section 4). Every shape is filled `enemy-shot` magenta with a
   white core and a 1-game-pixel `ink` outline, drawn on the game grid at 100 % opacity. Sprites:
   `art/projectiles/sprites/e-*.png`.

   **M1, Mark's mail of 3 December 2026: the only enemy shot is the "bad ticket"** (below the
   table); the family shapes stay as the designed set for later floors and bosses. **Since Mark's
   mail of 4 December 2026 no enemy shoots at first:** the bad ticket stays designed (sprite,
   Core shape `card`, the attacks `bad_ticket` and `bad_ticket_fan` in the theme's
   `enemies.json`) but unused, until each enemy type's attacks are designed one by one (§5.1).

   | Shape (size in game pixels, outline included) | Family (first assignment, M2 may refine) |
   |---|---|
   | filled circle, 3x3 white core (11x11) | basic shot (De Klant, Onbeantwoorde Teams-meldingen) |
   | filled diamond, white diamond core (13x13) | tickets and requests (De Klant Met Een Verzoek, De Recruiter) |
   | filled arrowhead, white spine (13x11), points where it flies | aimed shots (De Stagiair's paper planes, De Consultant) |
   | filled spiky star, white core (13x13) | bursts and explosions (De Stakeholder, `rm -rf`) |
   | thick filled band (3 game pixels) with a white inner edge, expanding | waves and auras (De Scrum Master's stand-up) |
   | flat floor zone with a countdown ring | telegraphs (De Projectmanager's deadline zones) |
   | magenta beam with a white core and `ink` edges (`e-beam`) | enemy lasers (De Product Owner Die Alles Ziet) |
   | **bad ticket** (`e-ticket`, 13x9): a filled magenta card with torn zigzag ends, a white core and an `ink` outline, pointing where it flies | **the M1 enemy shot** (Core shape `card`) |

   **The bad ticket against the player's ticket.** Both are tickets, so they must never be
   confused. The player's ticket is paper-white with a dark header stripe and blank text lines,
   clean straight edges and a folded corner, a light `player-shot` rim and no `ink`, at 75 %
   opacity, 18x10. The bad ticket is magenta with a white core, torn zigzag ends, an `ink`
   outline, at 100 % opacity, smaller (13x9). In greyscale: a light edge is yours, a dark edge
   hurts you; in shape: a clean card is yours, a torn one hurts you. Checked with 150 player
   tickets around the player in `art/projectiles/checks/tickets-150.png`. In the game the bad
   ticket turns in right angles only (`orient: velocity4` in theme.json): those pre-rendered
   frames are exact pixel copies, so the torn ends never get smoothed away by the rotation.

3. **Player projectiles are objects, set back**: an office object chosen by the items (section
   4), with a 1-game-pixel `player-shot` rim instead of an `ink` outline, at 75 % opacity, never in
   magenta. With 600 of them on screen they must sit *behind* the enemy shots visually (draw
   order: floor, zones, player shots, enemies, player, front props, enemy shots, HUD, hitbox:
   enemy shots stay visible over the player sprite). The quick
   greyscale cue: **a dark edge is dangerous, a light edge is yours.**
4. **Greyscale and colour-blind test.** Every gameplay frame is checked in greyscale and in
   deuteranopia and protanopia simulations (`art/style-frames/*/checks-gameplay.jpg`). The test:
   the player and every enemy shot are found within a second. The style frames show that **hollow
   outline shapes fail this test on a mid-grey floor**; enemy shots must have a filled bright core.
   The load test is about 150 player shots and 60 enemy shots around the player
   (`art/projectiles/checks/`), on the empty test room and on the approved gameplay mock.
5. **Effects never cut through gameplay.** Glitch slices, static and chromatic split apply to the
   world and background layers only, never to the player, the hitbox or enemy projectiles. Flicker
   and distortion can be damped or switched off (accessibility option, spec §11); with them off,
   the frame must still carry the mood through colour and light.
6. **Silhouette first.** Every enemy is recognisable as a black silhouette: De Klant hunches and
   points, De Projectmanager is tall and upright with a clipboard and looks at her watch, De Scrum
   Master wears a green hoodie and holds up one open hand and a fan of blank sticky notes, De
   Stagiair is small and mid-stride with a coffee cup. The anchor is a pose and a prop, never a
   body type (De Scrum Master is of ordinary build). A character keeps the same look on every
   sheet and in every room: **the model sheets in `art/model-sheets/` are the fixed reference**,
   and every new sprite or animation of a character is generated with its sheet as the reference
   image and checked against it.
7. **Telegraphs** (deadline zones, stand-up rings) are floor-level, `danger-zone` magenta at low
   opacity with a crisp edge, and always show their timer as a shrinking or filling ring, not as
   a number.

## 4. Projectiles: objects for the player, shapes for the enemy

Mark's decision (mail of 3 December 2026): the player's projectiles are themed objects that
depend on the item. The enemy keeps simple filled geometric shapes per family (section 3, rule 2).
That split is the main readability cue next to colour: **an object is yours, a shape hurts you.**

| | Player projectile | Enemy projectile |
|---|---|---|
| Form | an office object (ticket, mouse, keyboard, phone, pencil) or a beam | a filled geometric shape per family |
| Edge | 1-game-pixel light `player-shot` rim, no `ink` | 1-game-pixel `ink` outline |
| Colour | the object's own office colours; never magenta, never the player's orange | `enemy-shot` magenta with a white core |
| Opacity | 75 % | 100 % |
| Draw order | under the enemies and their shots | above the enemies and the player, under the HUD and hitbox |
| Size (game pixels) | 12-24 long at the 480x270 grid (the ticket 18, the mouse a 14 body plus its cable trail) | 11-16 (the bad ticket 13x9; zones and waves larger) |

### 4.1 The skins (first set, sprites in `art/projectiles/sprites/`)

| Skin | Look | Item (names are placeholders until the M2 item design) | What the look tells |
|---|---|---|---|
| `default` | a support ticket (v2, 18x10): a paper card with a dark header stripe at the front, two blank text lines, a folded corner and a perforated tail | none: the theme's default | the plain shot; Mark's joke: every shot is a ticket you throw away, "worst case it's just ticket processing" |
| `mouse` | a mouse from above (14x9) plus a cable trail | Tentakel-muis (spec §9: homing) | the cable trail traces the homing curve |
| `keyboard` | a short beige keyboard with blank keys (22x11) | Mechanisch Toetsenbord (new: slow, heavy, knockback) | big and blocky reads as slow and heavy |
| `phone` | a phone with a blank glowing screen (17x10) | Bedrijfstelefoon (new: `onHit` bounce) | `orient: tumble`: a quarter turn on every bounce |
| `pencil` | a yellow pencil, point first (24x6) | **Mulder** (new: `onHit` pierce) | long and pointed reads as piercing |
| `beam` | a white beam with a light-cyan edge and a round flare at the emitter | Laserpointer (new: `shape` laser) | the laser shape |

### 4.2 Items carry their skin as data (spec §6.5)

Adding a skin never needs a Core change (AGENTS.md rules 4 and 6): an item names its skin in its
JSON, and the theme names its defaults in `theme.json`. The Core only knows render modes and the
selection rule below, never a theme path. This extends spec §6.5; the field list for the M1
schema is in `docs/reference/item-visuals.md`, and the extension waits for Mark's approval
(issue labelled `waiting-on-mark`).

```json
{
  "id": "b_mulder",
  "theme": "B",
  "name": "Mulder",
  "type": "passive",
  "quality": 2,
  "pools": ["treasure"],
  "tags": ["projectile", "pierce"],
  "modules": [
    { "hook": "onHit", "module": "pierce", "params": { "count": 3, "countPerStack": 3 } }
  ],
  "visual": {
    "sprite": "items/mulder.png",
    "projectileSprite": {
      "skin": "projectiles/pencil.png",
      "fits": ["bullet", "boomerang", "orbit", "arc"],
      "orient": "velocity",
      "trail": null
    }
  }
}
```

| Field of `visual.projectileSprite` | Meaning |
|---|---|
| `skin` | the sprite, drawn pointing right, on the game grid; the engine uses pre-rendered rotations |
| `fits` | the render modes this skin can dress (see the rule); a beam skin fits only `laser` |
| `orient` | `velocity` (points where it flies), `spin` (rotates in flight), `tumble` (a quarter turn per bounce), or `fixed` |
| `trail` | optional accent the engine draws behind the projectile (`cable` for the mouse), or `null` |

**`projectileTint`** (already in spec §6.5) never recolours an object skin: object skins keep their
own colours. It only tints the theme's default bullet skin and the beam core, and only with a
light colour (lightness 70 % or more) outside the signal colours: the M1 schema rejects
`enemy-shot` magenta and its neighbours (hue 300-360 and 0-20 degrees) and the player's orange.

Theme defaults (in `themes/b_helpdesk/theme.json` from M1): `"projectileDefaults": {"bullet":
"projectiles/default.png", "laser": "projectiles/beam.png", ...}`, one per render mode.

### 4.3 Which item decides the look (the priority rule)

A projectile can be shaped by many items at once. Its look is decided in this fixed order,
from the item data and the pickup order (both part of the run state), so the same run state
always gives the same picture. "The items the player holds" means every carried item: passive,
active and trinket. **Ties** on quality are always broken the same way: the item picked up last
wins (the player sees the new item at once).

1. **The shape module decides the silhouette.** The `shape` hook's module (spec §5.1) sets the
   render mode: no shape module is `bullet`; `laser` is a beam; `wave`, `boomerang`, `orbit`,
   `arc` and `explode-at-range` each have their own mode. Shape modules belong to the Core. When
   several shape modules apply (they stack in behaviour, spec §5.1), the render mode comes from
   the shape module of the highest-quality item.
2. **The highest-quality item decides the skin**, among the items the player holds whose
   `projectileSprite.fits` contains that render mode. Extra copies of the same item never change
   the skin.
3. **No fitting item:** the theme's default skin for that render mode.
4. **At most one accent from the other items:** the `trail` of the highest-quality item that has
   one, even when another item gave the skin (ties as above). Status effects show as the status's own particle
   on hit, not as a recolour of the shot. Nothing else is layered on: one skin, one trail, one rim
   keeps 600 shots readable.
5. **Projectiles made by modules inherit their parent's skin** (split splinters, chain jumps).
   A familiar's own shots use the familiar item's `projectileSprite` if it has one, otherwise
   the player's current skin. Pixel art scales by whole numbers only: splinters keep the 1x sprite, and a
   merged projectile above the 600 cap (spec §5.4) is drawn at 2x with the same skin.
6. **A look never promises behaviour the build lacks.** Each skin belongs to an item that has the
   matching module (Mulder pierces, the phone bounces), so the skin is always true about at least
   the item that set it.

Example: Mulder (quality 2) and Tentakel-muis (quality 3) together give mouse-shaped shots that
home, pierce three enemies, and trail a cable. Add the Laserpointer (shape `laser`): the shots
become beams, because no object skin fits the `laser` mode; the beams still pierce and home.

**Mulder's piercing (default until Mark says otherwise):** a pencil goes through 3 enemies and
stops at the fourth; every extra copy of Mulder adds 3. It shows as a small graphite scribble on
each enemy it passes through (no magenta, no gore).


## 5. Characters per floor depth (spec §9)

### 5.1 Enemy behaviour and abilities: M1 now, M2 and later

**M1 (Mark's mails of 3 and 4 December 2026):** the enemies are mostly zombie-like: they walk at
you and hurt on contact. **None of them shoots for now** (4 December: "enemies hoeven in het
begin nog niet te schieten, gaan we per enemy type uitwerken"). Ranged attacks are data: each
enemy type has an `attacks` list in the theme's `enemies.json`, empty for every type today; the
designed bad ticket (section 3, rule 2) waits in the file's attack table until a type's design
gives it one.

**M2 and later** (design notes from the same mail, not built in M1):
- **Tentacles at close range:** a possessed colleague who reaches you lashes out with short
  cable-tentacles (the floor 3-4 cables, style guide §5 table) instead of only touching you. Read
  as a short telegraph ring on the floor first (rule 7).
- **Black holes:** small spots of `void-deep` that pull projectiles and the player in for a few
  seconds; the player's shots bend into them.
- **Leeglicht ("void-light"):** our own name for the dark light C.T.H.U.L.H.U. gives off: cold
  violet-cyan light that drains the colour from what it touches and dims the room around a
  possessed enemy. A world-layer effect, so it never covers the player, the hitbox or enemy
  shots (rule 5).

All human enemies are archetypes taken over by C.T.H.U.L.H.U. The takeover shows in three stages;
the same character keeps its silhouette and one costume anchor (coat, blazer, hoodie, lanyard) at
every stage, so a player recognises De Klant on floor 5.

| Depth | Look | Anchors |
|---|---|---|
| Floor 1-2 (Helpdesk, Open Kantoor) | almost normal; a small glowing `possessed` earpiece and blank glowing eyes are the only signs | ordinary office clothes, readable faces |
| Floor 3-4 (Serverruimte, Legacy-kelder) | bundles of network cable creep out of sleeves and collars; the face is a flat ring of glowing dots like a loading spinner | clothes intact, posture unchanged |
| Floor 5 (De Cloud) | cosmic entities of `void` matter, starry static and many small eyes, with cable-like limbs | still wearing the tie and the clip-on badge (blank) |

Freed colleagues are the floor 1 look without earpiece or glow, a little dishevelled, walking off.
The player is a small helpdesk technician with orange-red hair, a black headset with a microphone,
a teal work shirt, the `player` orange lanyard and a screwdriver on the belt, and no bag
(`art/model-sheets/speler.png`); nobody else wears that orange.

## 6. UI

The HUD lives in a top band (18 px at 480x270, the invoice slip hangs 5 px lower, as in frame A)
and is drawn by Godot from the translation CSVs, never baked into images (spec §11). Mock values
in the style frames are placeholders. In M1 the band shows uptime, firewall, room and freed
colleagues, the carried items and the invoice (the seed always shows, small, bottom right before the version); the active item and the
pickups come with their mechanics in M2. The invoice shows `€ 0,00` until the cloud-cost
mechanic exists (M2).

- **Uptime (health):** a row of segment bars like a status monitor. Up segments are filled
  `uptime-on` with a light edge; down segments are dark (and hollow where the size allows), so the
  state reads by value, not only by colour.
- **Firewall (shield):** shield shapes, `firewall` blue, to the right of the uptime bars; at sizes
  where it stays legible, a brick line (a firewall is a wall).
- **Active item:** a slot with the item icon (the Aan/uit-knop shows the power symbol) and its
  charges as six small pips beside it.
- **Pickups:** coffee vouchers (a coffee bean), password post-its (keys), `rm -rf` floppies
  (bombs), each an icon plus a number.
- **Cloud invoice, top right:** a paper slip with a torn bottom edge, label
  `Verbruik deze maand:` and the amount below it in a larger, tabular face: `€ 0,00`. Dutch number
  format (euro sign, space, decimal comma). The slip turns `alert` red as the amount climbs, and on
  low Sanity its digits may lie (spec §9).
- **Death screen:** an operating-system style error dialog over the blurred room: title
  `C.T.H.U.L.H.U. — Systeemfout`, the cause in error style
  (`Fatal exception 0xDEADC0DE: medewerker niet langer beschikbaar.`), then the cause of death, the
  seed, colleagues freed, the invoice, the items carried, and two buttons. All strings in the
  string tables, NL and EN.

## 7. Typography

- **One UI face plus one tabular face.** The UI face carries labels and dialogs; the tabular face
  carries numbers (the invoice, seeds, counts), so digits do not jump as they change and `0` is
  never mistaken for `O` in codes like `0xDEADC0DE`.
- **Direction A (in the game since the M1 art pass):** VT323 (OFL) as the UI face and the
  tabular face (it is monospaced), at 16 and 20, plus Silkscreen (OFL, small capitals) at 8 for
  the small labels (`UPTIME`, `FIREWALL`, the invoice label, the seed, the item line). These are
  the sizes at which the two faces land on whole game pixels in Godot; drawn without
  anti-aliasing, hinting or oversampling (`game/hud.gd`). Both licences are in
  `themes/b_helpdesk/fonts/`. Jersey 10 and Micro 5 were tried and dropped: at the sizes that fit
  the band their V reads as U.
- Low Sanity may swap or scramble glyphs (spec §9) as a shader on the text layer, never by
  changing the strings in the tables.
- Fonts must have a licence that allows embedding in a commercial game (OFL is fine).

## 8. Hard "don'ts"

- **Nothing that resembles existing games' characters, logos, items, UI or art** (spec §0,
  AGENTS.md rule 1 and 2). Image prompts never name a game, studio, artist or franchise.
- **No real brand names or logos**: no operating-system logos, no real chat, cloud or office
  products, no recognisable printer, phone or laptop brands. The error dialog is a generic window,
  not a copy of a real operating system's dialog.
- **No text baked into sprites or generated images.** Badges, clipboards, screens, sticky notes and
  keycaps are blank or show symbols only (the power symbol, an undo arrow). All words come from
  the string tables (AGENTS.md rule 9).
- No gore (section 1). No real people. Archetypes are roles, not individuals, and the humour is
  recognition, not meanness (spec §9): no ethnic, gender or body-type joke is the point of a
  character.
- No signal colour (section 2) in world art at full saturation.

## 9. Prompt rules for generated art

- Every prompt states the art style block of direction A (as in `art/model-sheets/provenance.yml`), the palette in words, "no
  text, letters, numbers or logos", "no blood, no gore" and "original characters".
- Never name a game, studio, artist or franchise, not even as "in the style of".
- Every prompt for a character passes its model sheet (`art/model-sheets/`) as the reference
  image, so the character does not drift between sheets.
- Generate on a flat background for sprites and icons; cut-out, palette quantising and grid-snap
  are done by our scripts (`tools/`, from M2). Small sprites (projectiles, pickups, anything under
  about 32 game pixels) are drawn on the grid by script or by hand with the generated image as the
  design reference: reducing the model's loose "pixel art" to 16-24 px gives mush.
- Every generated file keeps its provenance next to it: model or tool, the full prompt, the date,
  reference images and who approved it (`provenance.yml` in the folder).

## 10. Direction A in production: the grid

| | Rule |
|---|---|
| Grid | **480x270 game pixels** (M1 art pass, 3 December 2026, see below); the game renders to a 480x270 viewport and scales it by whole numbers (Godot: stretch mode `viewport`, integer scale; 4x = 1920x1080, 8x = 3840x2160). Nothing is drawn between game pixels |
| World and screen | the Core simulates in world units: the room is 960x540 units, speeds are units per second, radii are units (`core/room_layout.gd`). The game draws 2 units per game pixel, the room 6 px lower (`game/view.gd`). Sprites are never scaled with the room: a 44 px character is 44 game pixels high |
| Sizes (game pixels, outline included) | player 42 high; since v0.2 the enemies are drawn in the player's stocky proportions (about 3 heads high, big heads) at 40-44, De Stagiair 40, the bosses 60-64 (plus a 2-row floor shadow; M1: adults 46-48 in realistic proportions); player projectiles 12-24 long; enemy shots 11-16; HUD band 18; back wall 38 (18-56), side walls 12, front wall strip 6 |
| Palette | quantised to the tokens of section 2 plus the object colours; room sprites are locked to frame A's own colours plus the tokens (`art/room/build.py`); no gradients, ordered dithering only for light and shading |
| Outline | 1 game pixel `ink` for characters, props and enemy shots; characters also get a 1-pixel rim of light on their top-left edges; player projectiles have the `player-shot` rim instead |
| Rotation | sprites are drawn pointing right; 16 directions are pre-rendered by script on the grid (scale up, rotate, scale down, nearest neighbour), never rotated freely by the engine |
| Light | from the top left; the fluorescent panels on the back wall throw dithered cones on the wall and the floor |
| Depth | enemies sort by their feet; the player is drawn above them; props against the front wall and the front wall strip are drawn over the characters (a character behind a desk is hidden by it), enemy shots, the HUD and the hitbox over everything |
| Animation | frame by frame on the grid; the model sheet is the reference for every frame. M1: a 4-frame walk cycle per character, made by script from the model-sheet pose (`art/characters/build.py`); hand-drawn cycles come with the M2 animation pass |
| Reference | every character has a model sheet in `art/model-sheets/` (four views and the gameplay-size sprite); it wins over any older frame once Mark approves the first batch |

**Why 480x270.** In the morning of 3 December Mark asked for "iets finer, iets meer detail" and
the grid went from 640x360 to 960x540, with the 640x360 sprites kept as they were. That made every
character and every prop a third smaller on screen, the room a grey placeholder and the frame's
look gone; Mark's verdict on the M1 screenshots (mail, 16:02): "ow nee, dit is vreselijk. de
eerdere pixel screens waren beduidend beter, alles. enemies, kamer etc. ik wilde enkel een betere
focus op de kogels." What he meant by finer is more detail *per sprite*, not smaller sprites.

Frame A is drawn on a grid of about 344x192 (4 screen pixels per pixel at 1376 wide), with
characters about 30 pixels high: a character is about a sixth of the screen high. At 480x270 the
model-sheet characters (42-48 px) keep exactly that proportion, with 1.4x the pixels of the frame
in each direction: the same look, slightly finer. 640x360 would have put the same sprites at an
eighth of the screen (smaller than the frame), 960x540 at a twelfth (the M1 mistake). 480x270 also
scales by whole numbers to 720p (2x, 960x540 with borders), 1080p (4x) and 4K (8x).

The comparison of A, B and C, and why the frames look the way they do, stay in
`art/style-frames/README.md` as history.

### 10.1 Art pass 2 (3 December 2026) and what still separates the engine from frame A

After Mark's mail of 3 December 2026 ("frame a is het enige goede ..."): furniture in the middle
of the room as real obstacles (room templates, `themes/b_helpdesk/rooms.json`), light pools under
the panels and two floor pools in three hard bands with dither only at the band seams
(`game/light_view.gd`, the only source of the floor light: the room base no longer bakes any), a
dark vignette towards the walls, a glow on the possessed teal
eyes, a real step cycle, lifted near-black suits and firmer floor shadows. Images:
`docs/images/art-pass-2/` (side-by-side with frame A, the 150-shot readability check).

A fresh-eyes review (two rounds, a reviewer that saw only the images) judged the engine shot
**not yet on par** with frame A, and the gap is structural, not tuning:

1. **Character proportions.** Frame A's people are stocky, about 2.5 heads high, with big heads
   and readable faces and headsets; the model-sheet characters are about 6 heads high and thin.
   Closing this means redrawing the characters (new model sheets in frame A's proportions).
   **v0.2 (4 December 2026):** the four enemies are redrawn in the player's stocky proportions
   (Mark: "enemies mogen meer dezelfde stijl als main character"), `art/model-sheets/raw/ms2-*`;
   the camera question of issue #16 stays open.
2. **Camera and density.** Frame A shows about 344x192 pixels; the engine shows 480x270, so the
   room looks bigger and emptier (about 60% bare carpet). Showing about 344x192 (or larger tiles
   and props) and doubling the furniture would close it. This reverses part of the grid decision
   above, so it is Mark's call.
3. **Wall depth.** Frame A has a tall three-quarter back wall with angled side walls; the room
   base has a thin back-wall strip and flat sides.

What is level with frame A or better: the furniture sprites, the floor colour, the eye glow, the
receipt HUD and a cleaner pixel grid than the mock.
