# Playtest builds

To tweak the balance or the text yourself and run the game locally from the repository, see
[tweak-and-run.md](tweak-and-run.md) (in Dutch).

Three builds of the current game: **Web** (the easiest: a browser tab), **Windows x86_64** and
**Linux x86_64**. All three come from `export_presets.cfg` and the workflow
`.github/workflows/export.yml`.

## Play in the browser

1. Open <https://roguelite-playtest.pages.dev/>. There is no login: anyone with the link can play.
2. The game loads (about 10 MB). The first screen explains the story in three lines and shows
   the controls of your device (keyboard and mouse, or touch). Click into the page, then press
   any key or button to start.
   After a new deployment, reload the page (the same link) to get the new build.

Chrome, Edge, Firefox and Safari 16.4 or later. It runs on the GPU (WebGL 2). F11 or the
browser's own full-screen mode gives the 4x pixel grid on a 1080p screen.

**Public, but not indexed.** Until 4 December 2026 the site sat behind a Cloudflare Access login
for Mark's two addresses, because a new public site needs his explicit OK. On 4 December he gave
it ("Ja joh. gooi open makkelijker voor testers"), so the Access app was removed and anyone with
the link can play. The repository stays private. `tools/export/deploy-web.sh` adds an
`X-Robots-Tag: noindex, nofollow` header to every response (and on purpose no robots.txt
`Disallow`, which would stop crawlers from ever seeing that header), and after each deployment
checks that the site answers 200 with an `X-Robots-Tag: noindex` header.

## Play on Windows or Linux

1. Download the zip, from either source:
   - **a tagged build** (`playtest-*`): the
     [releases page](https://github.com/MWest2020/roguelite/releases) of the private repository,
     signed in to GitHub;
   - **any export run**: the [export workflow runs](https://github.com/MWest2020/roguelite/actions/workflows/export.yml),
     open a run, then the artifacts `roguelite-windows-x86_64` or `roguelite-linux-x86_64` at the
     bottom.
2. Unzip. Windows: run `roguelite.exe`. The build is not signed, so SmartScreen warns once:
   click "More info", then "Run anyway". Linux: `chmod +x roguelite.x86_64 && ./roguelite.x86_64`.

The window opens full screen. F11 switches to a window.

## The start (v0.12)

Mark, 15 Dec 2026: "we should start having a proper game menu to start. Press start. Select 1/3
save games. Choose a character or view achievements. Maybe have some challenges."

1. **Title:** the game's name over an office after hours. Any key, click, tap or pad button clocks
   in.
2. **Personnel files** (three save slots, kept on this computer or in this browser, never online):
   each file shows its character, runs, best floor, achievements, challenges done and the day of
   the last shift; an empty one says so. Left/right (or a tap) picks one, Enter (or a tap on it)
   opens it: an empty file starts a new one. **Delete** or **X** (pad: Y, touch: the SHRED button
   under a file) shreds a file, after a question whose answer starts on "No, keep it": you have to
   move to "Yes, shred" and confirm. Progress from before v0.12 is in file 1.
3. **Main menu:** Start shift, Seeded run, Challenges, Achievements (the achievements page of the pause menu,
   for this file), Options (the usual options panel), Other file.
4. **Start shift** shows the three characters with their stats (pips against the base: speed,
   damage, fire rate, range, uptime) and start item. Left/right picks, Enter starts. The file
   remembers the character. Then the run's first screen (the story and the controls) waits for a
   key as before.
   **Seeded run** (v0.17, Mark: "Also need replayable seeds") plays a seed again. A run's seed is
   always on screen, small, bottom right before the version; it is also on the end-of-shift card,
   on the pause menu and on the plate that shows when you go down. After a seeded run those say
   "Replay it"; after a normal run they say "Play this seed with every item", because a normal run
   drew from what the file has unlocked and the same code as a seeded run offers every item, so
   the floors' layout comes back but weapons, chests and offers can differ. On the seed screen: type the 8
   characters (lower case is fine; a seed uses A-Z and 2-9 without I, L and O, so a seed read
   aloud is unambiguous; Ctrl+V pastes one on a desktop, "Seed KANTRFGH" works too), or pick them
   on the drawn keyboard: the arrows and Space (or Enter once the arrows moved), the pad's A, or a
   tap. Backspace (pad: X) erases; **Daily seed** fills in the seed everybody gets that day (it
   changes at midnight UTC); Enter (pad: Start) or the Start button goes on to the character
   pick. **The same seed with the same character is the same run for everybody**: the same
   floors, chests and offers. For that a seeded run draws from every item, also the ones the file
   has not unlocked yet (a normal run offers only what the file unlocked, so there one seed could
   give two files different offers); the character matters because the kits differ and the
   Hotdesker's random active item is one more draw; and from floor 2 on an offer leaves out
   items the player already holds, so "the same run" holds for the same picks. R and the restart keep the chosen seed until
   you are back at the main menu. A seeded run counts like any other run (achievements, the
   file's totals). Fewer than 8 characters, a character no seed has, or a ninth character is
   refused with a line that says why.
5. **Challenges:** a run with a fixed seed or a changed rule, then the character pick. Done ones
   get a tick in this file's list.

| Challenge | What changes | Goal |
|---|---|---|
| Monday Stand-up (Maandagochtendoverleg) | everyone plays the same seed this week (from the week number; new every Monday); the code is in its briefing | clear floor 3 |
| Budget Cuts (Bezuinigingsronde) | half your uptime | clear floor 2 |
| Deadline Was Yesterday (Deadline Was Gisteren) | colleagues walk 25 % faster and attack 25 % more often | clear floor 2 |
| Reassigned (Overgeplaatst) | start on floor 4, with only what the character brings | clear floor 4 |
| Coffee on an Empty Stomach (Koffie op een Lege Maag) | damage x1.5, fire rate x1.25, a third of the uptime | clear floor 3 |

The challenges are data: `themes/b_helpdesk/theme.json` `challenges` (`game/challenges.gd` lists
every field). During a run, the options panel (O or Esc) has a last line **T: back to the main
menu** (a tap on it on touch).

| Menu action | Keyboard | Mouse / touch | Gamepad |
|---|---|---|---|
| Choose | arrow keys or WASD | click / tap a line (a character or challenge: tap again to go) | d-pad or left stick |
| OK | Enter, Space or E | click / tap | A or Start |
| Back | Esc or Backspace | right click | B or Back |
| Shred a file | Delete or X | SHRED button | Y |

Command line: `--no-title` starts straight into a run (with the file used last), as `--bot`,
`--screenshot` and the tests always do. For screenshots, `--show-title`, `--show-slots`,
`--show-confirm`, `--show-menu`, `--show-chars` and `--show-challenges` draw that screen with
example files (nothing is read or written).

## New in v0.17 (what to try)

Mark's mails of 23 and 24 Dec 2026: "Next main milestone to focus on is enemy animation, movement
and attacks", "Uptime should just be health and hearts", style A "voor nu" with "een dark floor,
wat conceptueel in B is getoond", "Ja je mag bouwen". Built on branch `v017`, **not released
yet**: Mark's bar is a score of 8 from two independent reviewers and after three rounds it stands at
6.4-7.1 (`docs/plans/v0.17.md` §11). The plan and what was built: `docs/plans/v0.17.md` (§11).

- **Health is hearts.** The band's left shows red hearts (two halves each; 2½ for Mike). The
  firewall is gone: its pickup, the shop's offer and the Umbrella give a **backup heart**
  (Noodstroom: amber with plug pins), which takes damage before the red ones and never comes
  back. A **bad status on you** (Monday Morning, Toxic Environment) holds your rightmost free red
  heart: it turns **overworked** (slate-violet, cracked; its icon and timer hang under it) and no
  heal reaches it until the status ends; it never costs health by itself. Coffee clears Monday
  first, so that heart heals too.
- **Eight colleagues drawn anew, in motion**: De Klant, De Stagiair, De Projectmanager, De Scrum
  Master, De Printer, De Recruiter and the bosses Manager and HR stand, walk, wind up, strike,
  flinch, are surprised and are freed in drawn frames. Watch the **wind-up**: the last frame is
  held with a yellow edge until the move goes off, and each move has its sound. After a strike
  they are off balance a moment: hit them then. The other colleagues keep their v0.16 look.
- **Each of them moves its own way**: the Klant gets impatient and faster, the Stagiair darts and
  stops, the Projectmanager keeps her distance and circles, the Scrum Master walks his round and
  charges when you stand in line with him, the Printer stays put and scoots now and then, the
  Recruiter comes round your back, the Manager paces in front of you, HR keeps her distance.
- **Never more than two tells at once** from ordinary colleagues; bosses are outside that rule.
- **A darker floor**: every room is darker and calmer, the lights softer, the characters crisper
  (an ink outline and a little more colour).

## New in v0.16d (what to try)

Mark's mail of 24 Dec 2026 on the balance measurement (#120): "ja, go. en balancing qua
moeilijkheidsgraad zal wel vaker voorkomen voordat we echt klaar zijn". Released as
`playtest-v0.16d`. The proposals of `docs/reference/tuning-v016-measured.md` §8, re-measured on
48 seeds per character in `docs/reference/tuning.md` (v0.16d):

- **Bosses are tougher**: every boss has 1.3x its hit points (`balance.cfg [enemies]
  boss_hp_mult`). C.T.H.U.L.H.U. on floor 8 is at 0.75 of its own, so it stays about where it was
  (0.98x) and the wall at the end of quarter 1 is a little softer.
- **The Great ones (the bosses of floors 12-14, also in some champion rooms of quarter 2) at about two thirds of their hit points** (`[enemy_hp]` `great_meeting`,
  `great_deepsea`, `great_deadline` 0.5, on top of the bosses' 1.3x: 0.65): their fights took
  one to two minutes.
- **Thrown weapons hit point blank**: a colleague standing on you, or right next to you off your
  aim, is hit by the Coffee Pods, the Forgotten Lunchbox and the Birthday Cake (before, nothing
  could hit it and the room did not end).
- **Birthday Cake** lands for a full hit (was 0.6).
- **Toxic Environment** ticks harder (0.18 x your damage per second per stack, was 0.12).
- **Deadline Headband** starts at 2½ hearts or less (was two), so Mike has it from his start.

## New in v0.16c (what to try)

Mark's mail of 24 Dec 2026: "Vera 3 hartjes". Released as `playtest-v0.16c`.

- **Vera starts with three hearts** (6 half-hearts; she had 2 since v0.16b): her `stats.health` in
  `theme.json` is +1 instead of -1, so after the start's half-heart she is on 3 hearts, half a
  heart more than Mike (2½). Her reach stays. Jonathan (2), Mike (2½) and Hank (5½) are unchanged.
  Bot measurement: `docs/reference/tuning.md`, v0.16c.

## New in v0.16b (what to try)

Mark's mail of 23 Dec 2026 on `playtest-v0.16`: "Mike should have the stress ball as beginning
item. I love it." and "Main character should start with less health." Released as
`playtest-v0.16b`.

- **Mike starts with the Stress Ball** (and his Wired Headset): his shots are stress balls that
  bounce and shove instead of tickets. The Onboarding Pass is no longer his start item; it can
  still turn up in a chest or the shop.
- **Half a heart less for everyone at the start**: Mike 2½ hearts, Jonathan and Vera 2, Hank 5½
  (`levels.json` `start` takes half a heart off; `balance.cfg` `[player] health` stays 6). The bot
  measurement is in `docs/reference/tuning.md`, v0.16b.
- Next: the v0.17 plan (`docs/plans/v0.17.md`): colleagues that move, wind up and strike readably,
  health as hearts with backup and overworked hearts, and three art directions to choose from.

## New in v0.16 (what to try)

Mark's mail of 21 Dec 2026 ("100+ wapens, waarvan een hoop melee ... skins alteration (zoals de
zonnebril etc.) voor vrijwel elk status-aanpassend item ... status effects ... Monday morning ...
Weekend ... Toxic environment"); the plan `docs/plans/v0.16.md`, approved 23 Dec 2026 ("Ja akkoord
v0.16"), every question at its default. This is v0.16a-d (#110, #111-#116), released as `playtest-v0.16`; batch 2 (to 105 weapons)
waits for Mark's full run.

- **Nine new statuses** (an 8-pixel icon over a colleague, the two longest; on you under the uptime
  row with a bar that drains): **Monday Morning** (slow, slower tells; on you: slower, coffee or a
  heal clears it), **Weekend** (hyped: faster; on you up to three stacks, but you take a little
  more), **Toxic Environment** (poison that stacks; a toxic colleague freed leaves a cloud),
  **Deadline Panic** (fast but wild aim), **Stuck in a Meeting** (rooted, no attacks), **CC'd**
  (takes more, a hit jumps once to the next CC'd), **Out of Office** (wanders off), **Cake in the
  Canteen** (walks to the cake), **Paper Jam** (60 % of its attacks fail in a paper puff).
- **Statuses on you from colleagues:** the Project Manager's ticket and the Hangover's coffee ring
  give you Monday; De Zwam's spores and HR's slam (a toxic patch) Toxic; the Influencer and the
  Marketeer hype their colleagues; the Great Deadline panics its own.
- **18 melee weapons in eight families:** staplers (every third staples into a meeting), rulers
  (a thrust that pierces), keyboards (twin half swings, a crescent of digits), umbrellas and trays
  (bat shots back at the shooter), cords (whips with a status), mugs (a splash), folders (big
  knockback, a snap that stuns), chairs (hold to spin all the way round, slower feet).
- **6 thrown and 8 ranged weapons:** lobbed coffee pods, a lunchbox (a toxic cloud) and a birthday
  cake (everyone goes for it) fly over colleagues and desks and land on the one you aim at; a
  stress ball, sticky notes, a tape roll; a paper plane that homes, a label printer, a gossip mill,
  Monday Mail, a calendar invite, a print queue, a webcam light, a receipt roll.
- **8 status passives:** Loud Shirt, Pyjama Top, Dust Mask, Deadline Headband, Slippers, Paper
  Crown, Lanyard of Badges, Four-Day Week.
- **Every status-changing item shows on you**, one look per body zone (head, ears, eyes, mouth,
  neck, torso, each hand, feet, back): the better item of a zone shows, a tie goes to the last one
  picked up. The melee weapon is in your right hand; Monday makes you greyer, Weekend warm, Toxic
  sends wisps up.
- **Unlocks:** 16 of the 40 are there from the start; the rest unlock with achievements (20 new
  ones, e.g. "free 50 colleagues with a melee weapon"). The I key (cheat) grants a random item.

## New since v0.15f (what to try)

Mark's answers of 19 Dec 2026 on the previews forms-2 and music-2 (issue #93).

- **v0.15g, the music holds its volume:** every loop is equally loud now (floor, boss, item room,
  canteen), without long swells inside a loop, and a cleared room only dips the music a little,
  gliding. Floors 9-14 each play their own beyond-floor-8 loop (glitchy ambient horror).
- **v0.15h, softer sound effects:** the sounds a fight repeats most (a shot landing, your hurt,
  a shield block, a colleague taking aim, a colleague freed) are rounder and lower, a little quieter,
  and a repeat is never at exactly the same pitch.
- **v0.15i, the tentacle moves:** pick up the Tentacle Arm and let a colleague come close: the
  tentacle rises off the floor and points at it, and on every strike it whips out to the colleague
  and curls back.
- **v0.15j, a word now and then:** every so often (every half minute or so) a colleague says one
  or two words of its type in a small bubble. And a new run shows its first certificates as one
  toast, about ten seconds in, instead of several.

## New in v0.15p-r (what to try)

- **Rooms** (v0.15p): three colleagues in an ordinary room on floors 1-4, never more than eight
  anywhere; fewer desks and screens.
- **Characters** (v0.15q): bigger heads, smaller bodies, in the item icons' clarity; stand still and
  they breathe and blink. Every Super Senior form, worn piece and mutation on the new figure.
- **Alive** (v0.15r): colleagues stop walking when they stand, breathe, flinch when hit and switch
  off like an old screen when freed; go down to a printer, or twice in a row on one seed.

## New in v0.15c (what to try)

- **No more clicks when colleagues shoot** (Mark, 18 Dec 2026: "The clicking on enemies shooting
  must drop. It's annoying."): the sound before an aimed shot ended in two dry cocking clicks, for
  nearly every colleague and boss that shoots. It now ends in a soft breath drawn in and a low
  "pff": the ear still hears that a shot is coming, without the ticking. The other tells, the hits
  and the frees are unchanged (`tools/sfx/README.md`, v0.15c).

## New in v0.15b (what to try)

Design: topic 1 of the v0.15 design preview (PR #87, option A, the default); the art:
`art/characters-v15/senior.py`; the balance: `docs/reference/tuning.md`, v0.15b.

- **The Super Senior is rare now:** no bar by default. The legendary **Twenty-Year Service Pin**
  gives the run the bar; it turns up in about one run in four (the seed decides: a treasure room
  on floor 2, 3 or 4, or the boss's drop there), on a pedestal of its own below the weapons
  (take both). With the Pin every freed colleague fills the bar as before, and the five tiers
  still climb, one per transformation. The **Promotion Letter** still boosts the bar, once you
  have the Pin.
- **Each character transforms in their own way** (the hair stays):
  - Mike, **Escalated**: the headset glows, the cord whips loose like lightning, tickets orbit his
    head, cable-wings with plugs grow from his back.
  - Jonathan, **Overclocked**: cyan afterimages trail him, the coffee steams harder (at the top
    tier it burns white), speed streaks at his feet, laptops float at his shoulders.
  - Hank, **Greybeard**: the beard greys and grows from his chin to his boots, the glasses glint
    green, the keyboard becomes a staff in his hand and keycaps orbit him. Still Hank: hoodie,
    lanyard, khakis, glasses.
  - Vera, **Full Duplex**: the safety glasses come down over her eyes and glow, patch cables rise
    from her belt (two to eight), link lights blink on her sleeves and ring her feet.
- To see a form without finding the Pin: `--senior=T --transform` puts you in tier T for good
  (with `--screenshot` the bot stands still for the still frame).

## New in v0.15 (what to try)

Design: the v0.15 design preview (PR #87, `docs/design/v0.15/`; Mark did not answer its questions, so the defaults hold); the art:
`art/characters-v15/build.py`; the balance: `docs/reference/tuning.md`, v0.15.

- **Four characters with a name and a temper:** **Mike** (First Line, earnest), **Jonathan** (the
  Hotdesker, sarcastic), **Hank** (the Sysadmin, deadpan) and new **Vera** (the Network Engineer,
  dry and practical). The pick screen shows their portraits; 1-4 picks on the first screen. Each
  says a line when a run starts, now and then when hit, when a boss fight opens, and shouts their
  own line when they turn Super Senior.
- **Four different kits** (hold fire with a colleague in reach):
  - Mike: the headset cord, the classic arc swing (unchanged).
  - Jonathan: the **Desk Hop**: no swing; he dashes through the colleagues in front of him and
    hurts every one he passes, untouchable for the hop (a desk stops it). Plus a random active item.
  - Hank: the five-kilo keyboard as an **overhead slam** all round him (short reach), every third
    slam a shockwave that hurts and pushes back everything close and swats shots.
  - Vera: the **Patch Cable**: a long thin whip that strikes the nearest colleague in front of
    her, pulls it part of the way in, swats shots in its line, and the hit jumps on to the next
    colleague and the one after. Half a heart less, longer shots.
- **Mike's headset** is a slim one-ear headset now (no big white cushions).

## New in v0.14 (what to try)

Design: `docs/explanation/v0.14-plan.md` (the art: `v0.14-art.md`; the enemies and the balance:
`docs/reference/tuning.md`, v0.14).

- **No room banners:** rooms no longer announce themselves. A champion group (the All-Hands
  Meeting, the three managers), a boss and a room event show one small line under the top bar for
  under two seconds.
- **Melee for everyone:** hold fire with a colleague close in front and you swing (the headset
  cord, the laptop, the keyboard). New melee items: the Lanyard Lasso (pulls in), the Guillotine
  Paper Cutter (sends paper crescents), the Lost-and-Found Umbrella (lunges).
- **Super Senior:** freeing colleagues fills the bar top right. When it blinks, press **F** (middle
  mouse, the pad's right bumper, or the SENIOR touch button): you transform. Every transformation
  in a run goes one tier up: Super Senior, 2, 3, God, God Super.
- **New weapons:** the Staple Gun, the Box of Rubber Bands, the Boomerang Mug, the Shredder
  Blunderbuss; and the Local Model, which slows the AI bill.
- **Wearables show:** the Headhunter's Hat, headset, skates, hoverboard, the keyboard and pointer.
- **Karen goes ballistic** (hand in the air, then a cone of complaints); HR tells you it is a
  safe space while she attacks; floor 4 may now be **The Picket Line** instead of the Chief Purpose
  Officer.
- **The tentacle strikes** the nearest colleague by itself, visibly.
- **Water coolers:** in a cleared room, E at a water cooler: a fact or a joke.
- **Smarter colleagues** (no more of them than before): they aim where you are heading, hop aside
  from a shot about to hit, hide behind furniture and step out to shoot, stay off your eight
  firing lines, come at you from several sides, fire two at once from different sides, and from
  floor 2 a single shot can come as a pair either side of you (stand still and both pass). Harder:
  hits on floors 2-8 and the colleagues there a little tougher, and the Super Senior bar takes 40
  colleagues (`docs/reference/tuning.md`, v0.14).

## New in v0.13 (what to try)

Design: `docs/explanation/v0.13-plan.md`. Nothing new to press: everything below works with the
controls you know.

- **Quieter:** sound effects 5-7 dB softer (default 5 of 10; a saved 7 moves to 5 once), the
  intercom every two or three minutes, no level-up or mutation text. Banner lines never overlap.
- **Melee:** the sysadmin (third character) swings his Five-Kilo Keyboard at anything within reach
  in front of him, and bats enemy shots away; the **Telescopic Pointer** gives any character that
  swing. Far away you still throw.
- **The Beamer:** keep firing; a glow grows at your hands; after 4 s a wide beam burns along your
  aim (sweep it by turning).
- **Letter Opener** (active, the card button): seven seconds of blade waves with your shots.
- **Headhunt Mandate, Headhunter's Hat, Telescopic Pointer:** free colleagues quickly one after
  another and you hit harder; all three make THE HEADHUNTER.
- **Tentacle Arm:** it now lashes by itself at a colleague winding up near you ("It lashes out.").
- **C.T.H.U.L.H.U.** (floor 8): a spiral, then walls with a gap, then rings that close round you.
- **Dagon** (floors 10-14) throws fish. Every colleague throws something of its own.
- **Closets and hallways:** some fight rooms are small or a corridor.

## Controls

Two presets for keyboard and mouse (Mark's mail of 4 December 2026), chosen in the options menu
(**O** or **Esc**; the game waits while it is open). The choice is remembered on that computer or
browser. The gamepad is the same in both.

| Action | Preset 1 (default): WASD/pijltjes lopen + muis richten/schieten | Preset 2: classic | Gamepad |
|---|---|---|---|
| Move | W A S D **or** the arrow keys | W A S D | left stick |
| Shoot (8 directions) | hold the left mouse button: shoots towards the pointer (cross-hair) | arrow keys (two at once for the diagonals), or hold the left mouse button | right stick |

| Action (both presets) | Keyboard and mouse | Gamepad |
|---|---|---|
| Super Senior (v0.14, when the bar top right is full) | F or the middle mouse button | right bumper |
| Start the run | any key or mouse button | any button or stick |
| Options (control preset and language) | O or Esc; in the menu: up/down or 1/2 for the preset, left/right or 3/4 for the language, or a click on a line; Enter/Esc/O to go back | |
| Use (chests, notes, shops, people); v0.12 with the Tentacle Arm and nothing to use in reach: **lash** (grab a colleague out of its wind-up, yank a shield bearer, reel in a heart, swat shots) | E or space | A |
| Attack hints (v0.12, accessibility, off by default: draws the old aim lines, lanes and rings) | 7 in the options menu, or a click on its line | |
| New run (a new seed; on a chosen seed, see Seeded run, the same seed again) | R | Start |
| Grant a random item (playtest cheat) | I | Y (Xbox) / triangle |
| Debug line (projectiles, tick time, fps) | F3 | |
| Full screen on/off | F11 | |

The mouse aims in the same 8 directions as the keys and the stick (spec §2: "schieten in 4 of 8
richtingen"): the shot goes in the one of the 8 directions closest to the pointer. In a browser
in full screen, Esc leaves full screen instead of opening the menu; use O there.

### Language (v0.2.1)

The game speaks Dutch or English. The first time it follows the language of the browser (on
Windows and Linux: of the system): Dutch for a Dutch browser, English for any other. The options
menu switches it at once (3 Nederlands, 4 English, or left/right), and the choice is remembered on
that computer or browser, next to the control preset. A playtest flag `--locale=nl|en` sets it for
one run without saving it.

Why two presets and not auto-detection (arrows move when the mouse moved recently, shoot
otherwise): the same key changing meaning by itself mid-fight is hard to read, and a preset is
one line to explain. The hint line at the start shows the keys of the chosen preset.

### Phone or tablet (touch, v0.2)

On a device with a touch screen the on-screen controls appear by themselves (also after the
first touch on any device). Hold the phone sideways; held upright the game asks you to turn it.
With touch the picture scales to fill the screen (not only by whole numbers).

| Action | Touch |
|---|---|
| Start the run | tap (the menus before it: tap a line) |
| Move | put the left thumb anywhere on the left part of the screen and drag (a floating stick) |
| Aim and shoot (8 directions) | put the right thumb anywhere on the right part and drag; it shoots while held past the centre |
| Action (read a terminal, open a chest; v0.2 floors) | the USE button, right |
| Card (the active item, when there is one) | the CARD button |
| Pause menu (character sheet, bestiary, achievements) | tap UPTIME, top left |
| Options (language, control preset; v0.2.1) | tap the invoice slip, top right; tap a line to choose, tap outside the panel or the slip again to go back |

Both thumbs work at once (multi-touch). With the touch controls on, a touch never counts as a
mouse click for aiming. Checked in a phone viewport (844x390, touch only) in headless Chromium
against a local Web export: `docs/images/v0.2/mobile-touch.png`.

A defeated player restarts the same seed after one second. Cleared rooms open their doors; walk
through one for the next room and a new item. The tempo numbers are in
`docs/reference/tuning.md`.

## Music

The music starts with the first key press, click or tap, already on the first screen: a browser
only lets a page make sound after one (a gamepad button does not count there; on Windows and Linux
it does). Volume and on/off are in the options (**O** or **Esc**): **-** and **+** for the volume,
**5** or **M** for on/off, or a click on the music line; during a run **M** switches it on or off
at once. The choice is remembered on that computer or browser. The music keeps one level all
the time (v0.15k): a cleared room does not muffle it, and two different loops cross over smoothly.

Since v0.11 (Mark, 15 Dec 2026: "De muziek mag ook zachter") the music starts at 40 % (70 %
before; a saved 70 % moves down once, any other saved choice stays), and the **sound effects**
(every colleague's tell before an attack, its hit and its free, a shield's clank) have their own
line in the options: **6** for on/off, **9** and **0** for the volume, or a click on that line
(left third quieter, right third louder, middle on/off).

To check that a Web build is really audible (v0.8.1: v0.8 was silent in the browser), run the
probe against it, from the repository:

```sh
NODE_PATH=<a node_modules with playwright-core> node tools/export/web-audio-probe.cjs https://roguelite-playtest.pages.dev/ --chrome=<path to chrome>
```

It prints the sound level for 8 seconds after one click and exits 1 when the music is silent.
The export workflow runs it on every Web build.

## Make a build

- **By hand:** Actions → export → "Run workflow" (or
  `gh workflow run export.yml -R MWest2020/roguelite`). The three builds land as artifacts.
- **A release:** push a tag `playtest-YYYYMMDD` (or any `playtest-*`); the workflow also makes a
  prerelease with the three zips.
- **Web deployment:** on the agent host, `tools/export/deploy-web.sh [run-id]` downloads the Web
  artifact of the latest successful export run (or the given one) and deploys it to the Pages
  project with the local Cloudflare token. Without a run id it takes the latest successful run of a
  `playtest-*` tag or a manual run on `main`, never a pull request or a manual run on another
  branch. It adds the noindex header, and
  afterwards checks that the site answers 200 with `X-Robots-Tag: noindex`. No Cloudflare token
  lives in GitHub on purpose: the token on the host can do much more than deploy this site.
- **itch.io:** a `playtest-*` tag also pushes the three builds to the public itch.io page
  (next section), from the export workflow.
- **Locally:** export templates 4.7.2-stable (Linux, Windows, Web) are installed on the agent host;
  `godot --headless --path . --export-release Web build/web/index.html` (memory-capped, see
  AGENTS.md). `build/` is ignored by git.

## itch.io

The public page <https://mwest2020.itch.io/have-you-tried-turning-it-on-and-off-again> (itch.io
user MWest2020, project 5631635) was made in December 2026 for the Indie Fund application. Every
`playtest-*` tag lands there by itself. After the release, the export workflow's step "itch.io"
installs itch.io's [butler](https://itch.io/docs/butler/) (from itch.io's own download server) and
pushes the builds to three channels, each with the tag as its version (`--userversion`):

| Channel | Build | On itch.io |
|---|---|---|
| `windows` | `roguelite.exe` | download, tagged Windows |
| `linux` | `roguelite.x86_64` | download, tagged Linux |
| `html5` | the Web build | played in the browser on the page |

butler sends only what changed since the last push of a channel. The Web build goes up as it is
(`index.wasm.gz` and the head shim that unpacks it): the shim works whether itch.io's server sends
the `.gz` file plain or gzip-encoded.

**The key lives in GitHub, on purpose.** The Cloudflare token stays on the agent host
(`deploy-web.sh`) because it can do much more than deploy this site. An itch.io API key also
opens the whole itch.io account, but in December 2026 Mark chose to keep it as the repository
secret `BUTLER_API_KEY` anyway, so that releases reach itch.io without any machine of his own.
Only tag runs read it. Pull requests never do, and GitHub gives no secrets to forks. Without the
secret the step only warns, and the release itself still succeeds.

**Set up once** (Mark only; no agent types, sets or prints the key):

1. On <https://itch.io/user/settings/api-keys>, "Generate new API key", then:

   ```sh
   gh secret set BUTLER_API_KEY --repo MWest2020/roguelite
   ```

   (it asks for the value; paste it there).
2. After the first tag with this step: on the page's edit screen (itch.io dashboard → the game →
   Edit game), set "Kind of project" to HTML, tick "This file will be played in the browser" on the
   `html5` upload, set the viewport (for instance 1280 x 720, with the fullscreen button on), and
   delete the Windows zip that was uploaded by hand. Save.

Tags made before this step have no itch.io step in their own workflow file, so a manual run on an
old tag does not push it: the first push comes with the next `playtest-*` tag.

## Technical choices

- **Single-threaded Web export** (`variant/thread_support=false`). The threaded build needs
  `SharedArrayBuffer`, so the page must be cross-origin isolated with COOP/COEP headers. Our host
  could set them, but the single-threaded build runs on any static host and in Safari without them,
  and the game is light (one simulation tick takes under 1 ms). Checked on 3 December 2026 in
  Chromium and Firefox (software rendering) from a local server: loads, start prompt, moves and
  shoots, `crossOriginIsolated` false. Mark has played the hosted copy since 3 December.
- **The engine file is gzipped.** Godot's `index.wasm` is 37.7 MiB; Cloudflare Pages accepts files
  up to 25 MiB. CI ships `index.wasm.gz` (about 10 MB), and a small script in the page's head
  (`html/head_include` in the Web preset) fetches the `.gz` and unpacks it with the browser's
  `DecompressionStream`. Without a `.gz` next to it, it loads the plain `index.wasm`, so a local
  export still runs from `python3 -m http.server`. CI adds a `404.html`: without one, Pages answers
  a missing file with `index.html` (single-page mode) and the fallback would never see a 404.
- **The run waits for the first input.** A browser tab loads before the player looks at it; the
  room now waits for any key, click or pad button, with the controls on screen. The bot, the tests
  and the screenshot tool start at once.
- **No full screen at start on the Web** (`window/size/mode.web=0`): browsers allow full screen
  only after a click.
- **Not signed**: the Windows build has no code signature (SmartScreen warns), the Linux build is a
  plain x86_64 binary with the game data embedded.
