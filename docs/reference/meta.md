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
- `game/progress.gd` keeps the counters and the earned achievements on the device, per save
  slot since v0.12 (`game/save_slots.gd`: `user://slot1.cfg` to `slot3.cfg`; in a browser, its
  own storage). The old single file `user://progress.cfg` is copied into slot 1 once, the first
  time v0.12 starts, and stays where it is as a backup (the settings remember the copy, so a
  shredded slot 1 does not come back). Settings (controls, language, volume) stay global in
  `user://settings.cfg`. The bot, the tests and screenshots never write a slot file.
- Each slot also keeps (`meta`) its character, the day it was last played and, as counters
  `challenge_<id>`, the challenges it has finished (`docs/how-to/playtest.md`, "The start").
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

At most 12 familiars at once (spec §5.4). They come from chests (pool `chest`). Since v0.3 (Mark:
"Can I have more than 1 familiar? (we should)") a familiar you already have can come again from a
chest, until 12 are out; every other item still comes once. Two SNORTs circle you together, three
Snorkasts line up behind you.

- **SNORT** (Mark's own name; `familiar.kind: guard`): a little router-piglet.
  - It circles the player and stops enemy shots it touches (intrusion prevention).
  - Every 1.1 s it zaps the nearest enemy within reach (detection), for 1.5 times the player's
    damage.
- **Snorkast** (`kind: shooter`; default name, the "MeinKraft" concept with an original name and
  look, issue #21): a beige nineties tower PC with a moustache. **The copier of your weapon.**
  - It trails the player.
  - v0.2: every 0.9 s one of the player's shots at the nearest enemy (within 240 units), with
    every module of the build, at 0.6 times the damage: about 15 % of the player's own output,
    in shots that look like the player's, so it was hard to see what it did.
  - v0.3: every 1.1 s a burst of three of the player's shots in a 16-degree fan, at 0.7 times the
    damage each (`burst`, `spread`): almost three times as much, and the fan reads as its own.
    Every module still applies, so Snorkast copies whatever weapon you build.
- **Bureauventilator** (v0.3, `kind: orbit`, art by agy): a desk fan that spins close around you
  (radius 46) the other way round, and every 0.25 s bumps every enemy it touches: 0.8 times your
  damage and a shove away from you. A moving shield of wind.
- **Debug-eend** (v0.3, `kind: aura`, art by agy): a rubber duck over your shoulder. Every 7 s
  the colleagues within 100 units start "explaining their problem" to it: `charm` for 2.5 s, so
  they turn on each other. A teal ring shows when it goes off.

## Levels (v0.3)

Mark (4 Dec 2026, 23:29): "stat leveling up. So it can change the pace of the game, start slow and
underpowered, by floor 3 you got a build". `themes/b_helpdesk/levels.json`, run by the Core
(`CoreSim` config `levels`; without it there are no levels, as in the fuzzer's room cases):

- **Start weaker.** `start` is a hidden item at the front of the build: damage x0.8, fire rate
  x0.85, move speed x0.95. On the character sheet the scores start at 8-9 instead of 10.
- **XP.** Every freed colleague gives its `xp` (enemies.json: 1, the printer, the influencer and
  the consultant 2, a boss 15, C.T.H.U.L.H.U. 40). Level L needs `6 + 4 (L - 1)` more.
- **A level** heals 2 and draws one **perk** by weight from the run's own `levels` stream (so when
  you level never moves the floors or the loot): +15 % damage, +0.45 shots/s, +2 uptime, +6 %
  speed, +30 range or +10 % shot speed. The perks are hidden items after the carried ones, so they
  show on the character sheet like any item.
- **On screen:** the level next to the floor in the band (*Nv 4* / *Lv 4*), the xp towards the next
  level as a teal line along the band's bottom edge, a *PROMOTIE! Niveau 4* banner with the perk
  and a ring of teal sparks around the player, and "Level 4 - xp 3/18" on the character sheet.
- Measured pace: `docs/reference/tuning.md`.

## Token Spend (v0.3)

The invoice top right ("Verbruik deze maand") counts from v0.3 (spec §9): every possessed
colleague bills tokens every second it stays possessed, the final boss grows with the bill, and
the bill is the run's score (shown when you go down and after the final boss). Details:
`docs/reference/floors.md`; Mark's question and the answer: `docs/explanation/v0.3-plan.md`.

## Levels (v0.3)

Mark (4 Dec 2026, 23:29): "stat leveling up. So it can change the pace of the game, start slow and
underpowered, by floor 3 you got a build". `themes/b_helpdesk/levels.json`, run by the Core
(`CoreSim` config `levels`; without it there are no levels, as in the fuzzer's room cases):

- **Start weaker.** `start` is a hidden item at the front of the build: damage x0.8, fire rate
  x0.85, move speed x0.95. On the character sheet the scores start at 8-9 instead of 10.
- **XP.** Every freed colleague gives its `xp` (enemies.json: 1, the printer, the influencer and
  the consultant 2, a boss 15, C.T.H.U.L.H.U. 40). Level L needs `6 + 4 (L - 1)` more.
- **A level** heals 2 and draws one **perk** by weight from the run's own `levels` stream (so when
  you level never moves the floors or the loot): +15 % damage, +0.45 shots/s, +2 uptime, +6 %
  speed, +30 range or +10 % shot speed. The perks are hidden items after the carried ones, so they
  show on the character sheet like any item.
- **On screen:** the level next to the floor in the band (*Nv 4* / *Lv 4*), the xp towards the next
  level as a teal line along the band's bottom edge, a *PROMOTIE! Niveau 4* banner with the perk
  and a ring of teal sparks around the player, and "Level 4 - xp 3/18" on the character sheet.
- Measured pace: `docs/reference/tuning.md`.

## Token Spend (v0.3)

The invoice top right ("Verbruik deze maand") counts from v0.3 (spec §9): every possessed
colleague bills tokens every second it stays possessed, the final boss grows with the bill, and
the bill is the run's score (shown when you go down and after the final boss). Details:
`docs/reference/floors.md`; Mark's question and the answer: `docs/explanation/v0.3-plan.md`.

## Still open (v0.3)

- The slow-time power-up (#28).
- The other bosses (#29).
- Familiar shots with their own skin (style guide §4.3, point 5).
- More achievements that unlock items.

## Achievements at scale, promotions, unlocks and music (v0.8)

Mark's humour sheet of 12 December 2026 (section D, about 1000 achievements; the sheet itself is
`docs/explanation/humour-bible.md`, a draft numbered per item for his tof/niet).

- **Two files.** `themes/b_helpdesk/achievements.json` holds the hand-written ones: Mark's own
  (`by: mark`), the unlocks and the headline jokes (`provisional: true` until Mark answers; they
  went through writers plus a separate harsh jury, `docs/explanation/humour-achievements-v0.8.md`).
  `achievements_systematic.json` is generated by `tools/achievements/build.py` from the enemies,
  bosses, items, floors and room events: the dry ones (free 1/50/500 of each colleague, each boss
  freed, without a hit, within 30 s, gone down to it, each item picked up and carried through
  quarter 1, each floor reached and cleared without a hit, totals, the real clock). Their names are
  templates (`name_args`, `desc_args`) in text.json (`ACH_T_*`, `ACH_D_*`).
- **The feed.** `game/achievement_feed.gd` turns the sim's per-tick events into counters; it only
  reads the sim. `AchievementFeed.COUNTERS` and `PREFIXES` are the vocabulary; the test of the
  theme's achievements fails on a counter nobody feeds.
- **Rewards.** `item` (the achievement `unlocks` an item: the item's `unlock` is
  `achievement:<id>`), `cosmetic` (a theme wearable, `wear`; pick one on the achievements page with
  C) or a certificate ("Gefeliciteerd. Je mag dit op LinkedIn zetten."). Unlocks and promotions get
  the box; certificates are gathered into one toast.
- **Promotions.** Every 50 earned achievements a new job title (`promotions` in achievements.json,
  `PROMO_0`..`PROMO_20`: Stagiair, Junior, Medior ... Ex-medewerker at 1000). Title only.
- **The unlock items of the sheet** (tag `meta:unlock`; the bot's probes and the floor goldens
  leave them out, `ThemePack.base_items()`): Lade 2 (Scale issue: a paper-jam turret, active effect
  `turret`), Container (Werkt op mijn machine: movement `immune`, no crash and no wall daze from
  your own items), Reply-All Ray (Reply All: laser plus chain weapon), Vingerwijzer (Blameless
  postmortem: hits sometimes charm), Agendablokker (Had een mail kunnen zijn: everyone Busy for 3 s,
  once per floor), Borrow Checker (Rust-evangelist: harder, immune, one item per room: rule tag
  `rule:borrow_once`), Hosts-bestand (Het was DNS: once per floor a hit that would put you down
  sends you to the last room instead: `rule:hosts`).
- **The page** (Tab, third page): the job title and the total, left/right a category, up/down a
  line, the selected line's condition, flavor and reward at the bottom.
- **The CEO's line** (Mark: "This is not improvement. Stop shiterating!"): his signature taunt as
  the fight starts (`BOSS_TAUNT_BOSS_CEO`), and his title card when he also ended your last run
  (`BOSS_INTRO_BOSS_CEO_AGAIN`). The achievement *Stop shiterating*: three runs in a row ended by
  the same boss.
- **Music** (`game/music.gd`, theme.json `music`): original loops rendered by
  `tools/music/render.py` (no samples), since v0.9 one per floor (office techno on floors 1-8,
  alien and spacey from floor 9; overtime replays the band's loop), boss, final boss, the canteen
  and a calm loop without drums for item rooms; one music level throughout (v0.15k: no muffle
  on a cleared room, no stinger, an equal-power crossfade between two loops). Options: MUZIEK line (5 or M on/off,
  -/+ volume, saved). View only: the sim never sees it.
