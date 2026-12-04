# Meta: character sheet, achievements, bestiary, the card, familiars (v0.3 start)

From Mark's playtest of 4 December 2026 (plan: `docs/explanation/v0.2-plan.md`, points 14, 17,
18, 19, 23, 26 and 27). What landed with v0.2 and what is still open.

## The pause menu (Tab)

Tab opens the menu and turns its pages. Esc closes it. Up and down pick a bestiary entry. The
game waits while the menu is open. On touch, a tap on the uptime corner of the HUD band opens
the menu, turns the pages and closes it after the last one.

| Page | What it shows |
|---|---|
| Character sheet | The six stats as tabletop ability scores, where 10 is the run's starting value. Each score has a modifier `floor((score - 10) / 2)`, green or red. Items move the scores up or down (the passive items with a trade-off lower one). Below them is a dice-and-office quip. Stat names and quips: `SHEET_*` in the theme's strings (drafted by agy, edited). |
| Bestiary | Every enemy and boss with how many you have freed. The short field-guide entry (`BESTIARY_*`) appears once you have freed one. |
| Achievements | All of the theme's achievements with their progress. Earned ones are in the player's orange. |

## Achievements and unlocks

- `themes/b_helpdesk/achievements.json`: 12 achievements. Each one names a counter, a goal and
  optionally the item it unlocks. Mark's own *Potloodnek* / *Pencil Neck* is there: 25
  colleagues freed with pencil shots.
- `game/progress.gd` keeps the counters and the earned achievements on the device
  (`user://progress.cfg`; in a browser, its own storage). The bot, the tests and screenshots
  never write the file.
- The counters are fed by `game/main.gd` (`_count_progress`) from the sim's events. A kill
  counts for the pencil or the eraser when that is the build's projectile skin at the moment.
- **Unlocks:** an item with `"unlock": "achievement:<id>"` only joins the run's pool once that
  achievement is earned:
  - *Potloodnek* unlocks the gel wrist rest;
  - *Eindgesprek* (the first boss freed) unlocks the overwound stapler.
- An earned achievement shows as a toast, and as a box when it unlocks something.

## The onboarding card (active item)

- *Inwerkkaart* (EN *Onboarding Pass*): Mark's "summoning sickness" concept with our own
  naming.
- An `active` item (`effect: freeze_enemies`, 3.5 s, 2 charges), found in chests.
- Pressing the card button (Q, the right mouse button, pad X, the touch CARD button) freezes
  every enemy in the room, the boss too. A bubble over the boss says *INWERKTRAJECT*.
- One charge comes back per cleared room. The HUD band shows the card and its charges.

## Familiars

At most 12 familiars at once (spec §5.4). They come from chests (pool `chest`).

- **SNORT** (Mark's own name; `familiar.kind: guard`): a little router-piglet.
  - It circles the player and stops enemy shots it touches (intrusion prevention).
  - Every 1.1 s it zaps the nearest enemy within reach (detection), for 1.5 times the player's
    damage.
- **Snorkast** (`kind: shooter`; default name, the "MeinKraft" concept with an original name and
  look, issue #21): a beige nineties tower PC with a moustache.
  - It trails the player.
  - Every 0.9 s it throws one of the player's shots at the nearest enemy, with every module of
    the build, so synergies apply.

## Still open (v0.3)

- The slow-time power-up (#28).
- The other bosses (#29).
- Familiar shots with their own skin (style guide §4.3, point 5).
- More achievements that unlock items.
