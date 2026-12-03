# Style guide, Theme B: *Have You Tried Turning It Off And On Again*

Draft, 3 December 2026. Status: **waiting for Mark's choice among the style frames**
(`art/style-frames/contact-sheet.png`). The rules below hold for every direction; the section
"Per direction" changes once he picks A, B, C or a mix. Source of truth for content and tone:
`docs/spec.md` §0, §1, §2, §9 and §11. Where this guide and the spec disagree, the spec wins.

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

Base resolution 640x360, integer-scaled to 1280x720 and 1920x1080 (see
`docs/explanation/agy-and-factory.md` §3). The palette has three groups: the office (the world),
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
| **signal** `player-shot` | `#A8F0FF` | player projectiles: soft, translucent (60-75 %), no outline |
| **signal** `enemy-shot` | `#FF2E88` | enemy projectiles: magenta body, `#FFFFFF` core, 2 px `ink` outline |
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

1. **The player's hitbox is always drawn** by the engine on top of everything: a white core with
   an `ink` ring (4x4 game pixels in a pixel-art direction, a 12 px dot with a 22 px ring
   otherwise), plus a thin `player` orange ring. No effect, glitch, Sanity grade or familiar may
   cover it.
2. **Enemy projectiles differ by shape, not only colour.** Each family has its own silhouette and
   every one has a dark outline and a bright core, so it reads on any floor and in greyscale:

   | Shape | Family (first assignment, M2 may refine) |
   |---|---|
   | filled circle with a white core | basic shot (De Klant, Onbeantwoorde Teams-meldingen) |
   | diamond | tickets and requests (De Klant Met Een Verzoek, De Recruiter) |
   | triangle / arrowhead | aimed shots (De Stagiair's paper planes, De Consultant) |
   | spiky star | bursts and explosions (De Stakeholder, `rm -rf`) |
   | hollow ring that expands | waves and auras (De Scrum Master's stand-up) |
   | flat floor zone with a countdown ring | telegraphs (De Projectmanager's deadline zones) |

3. **Player projectiles are soft**: elongated, translucent `player-shot`, no outline, lower
   contrast than any enemy shot. With 600 of them on screen they must sit *behind* the enemy
   shots visually (draw order: floor, zones, player shots, enemies, enemy shots, player, hitbox,
   HUD).
4. **Greyscale and colour-blind test.** Every gameplay frame is checked in greyscale and in
   deuteranopia and protanopia simulations (`art/style-frames/*/checks-gameplay.jpg`). The test:
   the player and every enemy shot are found within a second. The style frames show that **hollow
   outline shapes fail this test on a mid-grey floor**; enemy shots must have a filled bright core.
5. **Effects never cut through gameplay.** Glitch slices, static and chromatic split apply to the
   world and background layers only, never to the player, the hitbox or enemy projectiles. Flicker
   and distortion can be damped or switched off (accessibility option, spec §11); with them off,
   the frame must still carry the mood through colour and light.
6. **Silhouette first.** Every enemy is recognisable as a black silhouette: De Klant hunches and
   points, De Projectmanager is tall and upright with a clipboard, De Scrum Master wears a hoodie
   and holds up one hand and a fan of sticky notes, De Stagiair is small and mid-stride with a cup.
   The anchor is a pose and a prop, never a body type. A character keeps the same look on every
   sheet and in every room.
7. **Telegraphs** (deadline zones, stand-up rings) are floor-level, `danger-zone` magenta at low
   opacity with a crisp edge, and always show their timer as a shrinking or filling ring, not as
   a number.

## 4. Characters per floor depth (spec §9)

All human enemies are archetypes taken over by C.T.H.U.L.H.U. The takeover shows in three stages;
the same character keeps its silhouette and one costume anchor (coat, blazer, hoodie, lanyard) at
every stage, so a player recognises De Klant on floor 5.

| Depth | Look | Anchors |
|---|---|---|
| Floor 1-2 (Helpdesk, Open Kantoor) | almost normal; a small glowing `possessed` earpiece and blank glowing eyes are the only signs | ordinary office clothes, readable faces |
| Floor 3-4 (Serverruimte, Legacy-kelder) | bundles of network cable creep out of sleeves and collars; the face is a flat ring of glowing dots like a loading spinner | clothes intact, posture unchanged |
| Floor 5 (De Cloud) | cosmic entities of `void` matter, starry static and many small eyes, with cable-like limbs | still wearing the tie and the clip-on badge (blank) |

Freed colleagues are the floor 1 look without earpiece or glow, a little dishevelled, walking off.
The player is a small helpdesk technician with a headset and the `player` orange lanyard; nobody
else wears that orange.

## 5. UI

The HUD lives in a top band (about 30 px at 640x360) and is drawn by Godot from the translation
CSVs, never baked into images (spec §11). Mock values in the style frames are placeholders.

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

## 6. Typography

- **One UI face plus one tabular face.** The UI face carries labels and dialogs; the tabular face
  carries numbers (the invoice, seeds, counts), so digits do not jump as they change and `0` is
  never mistaken for `O` in codes like `0xDEADC0DE`.
- **Direction A:** a terminal-style pixel face (the frames use VT323, OFL), rendered without
  anti-aliasing at integer sizes.
- **Direction B:** a rounded, friendly sans with weight (the frames use Fredoka, OFL), white on
  dark with a thick `ink` stroke.
- **Direction C:** a geometric grotesque for labels (Space Grotesk, OFL) and a monospace for
  numbers (IBM Plex Mono, OFL).
- Low Sanity may swap or scramble glyphs (spec §9) as a shader on the text layer, never by
  changing the strings in the tables.
- Fonts must have a licence that allows embedding in a commercial game (OFL is fine). Fonts are
  chosen in M2; the frames only show a direction.

## 7. Hard "don'ts"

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

## 8. Prompt rules for generated art

- Every prompt states the art style block of the chosen direction, the palette in words, "no
  text, letters, numbers or logos", "no blood, no gore" and "original characters".
- Never name a game, studio, artist or franchise, not even as "in the style of".
- Generate on a flat background for sprites and icons; cut-out, palette quantising and grid-snap
  are done by our scripts (`tools/`, from M2).
- Every generated file keeps its provenance next to it: model or tool, the full prompt, the date,
  reference images and who approved it (`provenance.yml` in the folder).

## 9. Per direction (the three style frames)

| | A: crisp pixel art | B: hand-painted 2D, bold outlines | C: flat vector + CRT/glitch |
|---|---|---|---|
| Grid | 4x4 screen pixels per game pixel at 1376 px wide (snapped by script) | free, outlines 3-4 px at 1280x720 | free, line work 2 px |
| Palette | quantised, about 64 colours | painted, held to the palette by review | flat fills, the palette as is |
| Outline | 1 game pixel, `ink` | thick `ink` ink line, varied weight | thin, even |
| Effects | dithered light pools | painted rim light | scanlines, chromatic split, glitch slices (shader, switchable) |
| Cost in production | sprites need cleanup to a real grid; animation frame by frame | most consistent from the image model; scales to any resolution | simplest shapes; the look depends on a shader that must be switchable |

The comparison, the findings per direction and the recommendation are in the mail to Mark and in
`art/style-frames/README.md`.
