# v0.15 design preview (nothing built)

For Mark, on his v0.14 feedback (mail 17 Dec 2026, 20:25: "Before you implement stuff, show me
designs"). Design only: no game code changed. One page per topic; each ends with what we
recommend. All questions are collected at the end, each with a default.

**How to read the images.** `overview.png` is everything in one picture; `sheets/1..5-*.png` are
the same per topic. A yellow tag **CONCEPT ONLY** = art by the image model (agy), generated from
our own model sheets as the style reference; it shows the idea, not a sprite. A green tag
**IN-GAME-SCALE MOCK** = that art cut out and reduced by code to the game's sprite size and pasted
into a real 480x270 frame (shown 3x). It is a rough reduction, not a production sprite, and the
room is an older screenshot (its banner and hat player are not part of the design). The enemy
sheet uses the real v0.14 sprites; its diagrams are drawn by code.

Rules kept: our own names and looks only, no franchise names in text, art or prompts; no gore;
no text in images; PG-13.

---

## 1. Super Senior: rare, and a different transformation per character

![1](sheets/1-super-senior.png)

**Today:** every character fills the same bar (40 freed colleagues) and gets the same spiky hair
in five colours (`wear/senior-1..5.png`). That is the look you called bad.

**Rarity, two options**

| | A. Legendary item (recommended) | B. One-shot voucher |
|---|---|---|
| How | No bar by default. The legendary **Twenty-Year Service Pin** gives that run the bar. About 1 run in 5 sees it (treasure rooms from floor 2, boss drops). | No bar at all. A rare **Seniority Voucher** (boss drop, the Caretaker's quest) is one transformation, used when you like. |
| Tiers | Still climb 1 to 5 per use in that run. Promotion Letter stays its booster. | Each voucher used is the next tier; tier 3+ would almost never be seen. |
| Cost | Small: the meter exists, it only gets gated by an item. | Small too, but the bar code and the tier art go mostly unused. |

Recommendation: **A**. It makes runs differ, keeps your five-tier idea alive, and a run with the
Pin feels like a find.

**One transformation per character (the hair stays as it is)**

| Character | Form | Motif | Tier 1 → tier 5 |
|---|---|---|---|
| Mike | Escalated | the headset | headset glows, cord loose as a lightning tail, 3 tickets orbit → six cable-wings, full ticket halo |
| Jonathan | Overclocked | caffeine and speed | afterimages, steaming cup → three afterimages, two laptops as wings, cup burns white |
| Hank | Greybeard | the beard | long silver beard, green glasses, keyboard as staff → "Root": beard in the wind, keycaps in orbit, cardigan cape |
| Vera | Full Duplex | cables | goggles down, four patch cables rise → eight cables in a fan, link lights at her feet |

Tiers 2 to 4 are steps between the two drawn ends (more cables, more beard, more afterimages).
This also retires Mike's current transformed headphones: his headset is now the centre of his form.
Known weak spot: Hank's tier 5 reads as a generic wizard; the production pass keeps his own face
and polo.

---

## 2. Names, personalities, starting kits, and Vera

![2](sheets/2-characters.png)

| | Role today | Personality | Starting kit (no two alike) |
|---|---|---|---|
| **Mike** | First Line (headset, orange hair) | Earnest, over-friendly, believes the script. Says sorry to furniture. | **Headset Cord**: the classic arc swing. The one swing that stays as it is. + onboarding card. |
| **Jonathan** | The Hotdesker (assumed, see question 2) | Restless, sarcastic, no desk since 2022 and it is everyone's problem. | **Desk Hop**: no swing; a short dash through colleagues that hurts what he passes. + a random active item. |
| **Hank** | The Sysadmin | Deadpan, unimpressed since 2009. Answers in one word: "no". | **Five-Kilo Keyboard** as an overhead **slam**: a slow circle around him, a shockwave every third. |
| **Vera** (new) | The Network Engineer | Dry, practical, unflappable. Labelled every cable in the building; trusts nothing wireless. | **Patch Cable**: a long thin whip that pulls one colleague in; the hit jumps to the next colleague nearby. Medium speed, -1 health, + reach. |

**Vera's look:** plum bob with an undercut, safety glasses pushed up, pencil behind the ear,
mustard cardigan, tool belt with a coil of blue cable, crimping tool, the player's orange lanyard,
no headset. She reads at sprite size by plum + mustard, which no other character or colleague uses.
Other names if Vera does not land: Dana, Ines, Robin.

Each gets three or four lines of their own (start of run, hurt, boss, Super Senior shout), in the
string tables, NL and EN.

---

## 3. Enemy behaviour catalogue: never the same cookie

![3](sheets/3-enemies.png)

**Today (from `themes/b_helpdesk/enemies.json`):** 22 ordinary types, and every one moves by one
of three behaviours: chase, flank or ranged. The attacks differ; the walking does not. That is the
"same cookie".

**Design:** one movement pattern per type, none shared. Attacks and tells stay as in v0.14.

| Colleague | Movement | Attack (tell) | Line |
|---|---|---|---|
| The Client | **Beeline**: dead straight at you, never dodges | dash (crouch), complaint (draw), rant (hand up) | "I pay your salary." |
| The Intern | **Overshoot**: sprints, cannot brake, skids past, loops back | eager dash (paws the floor) | "Sorry! Sorry! Coffee?" |
| The Project Manager | **On the clock**: sidesteps 1 s, stands 1 s, at a fixed distance | rally (cheer), ticket (draw) | "We are 40 seconds behind." |
| The Scrum Master | **Stand-up circle**: circles you, tighter every lap | timebox stomp, note fan (wind) | "Let's take that offline. Here." |
| The Printer | **Carriage**: only left-right or up-down, in jerks | paper feed (draw), toner (inflate) | *grinding* |
| The Recruiter | **Behind your back**: moves only while you look away | call-in (beckon), pitch dash (paw) | "Quick call? Two minutes." |
| The Influencer | **Find the angle**: backs off, strafes, freezes to pose | like (draw), goes live (cheer) | "Don't hit record yet." |
| The Consultant | **The long way round**: a wide billable detour, with pauses | invoice (wind), billable stomp | "I'll scope that for you." |
| The Notification | **Ping**: pops from spot to spot, hovers, pops | ping dash (crouch) | *ding* |
| The Developer | **Sprint, then compile**: straight burst, then stands 2 s | merge shot (wind), rush (paw) | "Works on my machine." |
| The Account Manager | **Slalom**: smooth zigzag in | closing dash (crouch), offer (draw) | "Let me circle back. And back." |
| The Lawyer | **Mirror**: moves only when you do, the other way, desk between | objection (wind), injunction stomp, fine print (draw) | "Objection. To you." |
| The Moderator | **Perimeter patrol**: walks the walls, shoots inward | warning (draw), ban dash (crouch), lock wall (inflate) | "This thread is closed." |
| The Marketeer | **The funnel**: wide waves that narrow as she nears | megaphone (wind), campaign (cheer) | "You are now in my funnel." |
| The Mail Carrier | **Delivery round**: door to door, ignores you; you are on the route | parcel (draw), run (crouch), express (wind) | "Sign here. Or don't." |
| The Programmer | **Desk-chair glide**: sits; when hit the chair rolls off and bounces | syntax burst (wind), refactor stomp, loop (spin) | "Not now. In the zone." |
| The Plumber | **Through the pipes**: into one wall, out of another, lunges | wrench slam (rise), throw (draw) | "Found your leak. It's you." |
| The Fungus | **Rooted**: never moves; its patch grows in rings | spore call (beckon), spore ring (inflate) | *breathes* |
| The Engagement Farmer | **Ploughing rows**: back and forth across the room, sowing | bait (wind), sowing (beckon) | "Comment YES to survive." |
| The Brand Ambassador | **March in step**: abreast with the others, turning together | march (crouch), chant stomp (rise) | "We LOVE this brand!" |
| The Ring Light | **Tripod hop**: three hops, a pause; only to keep you lit | light ring (spin), flash (wind) | *click* |
| Dagon | **Wade and sway**: slow and heavy from the wet edge | fish throw (wind), school (draw), tide stomp | "Ph'nglui. Fish?" |
| **Flopping Fish** (new) | **Flop**: a thrown fish that misses flops about at random for 5 s and ignores you | none; hurts only if you step on it | *flop* |

**Bosses** keep their v0.14 moves and get one movement signature each:

| Boss | Signature |
|---|---|
| The Manager | paces a fixed line in front of his door; charges off it and walks back |
| The Lady from HR | keeps exactly "an appropriate distance": you step in, she glides out |
| Smelly Cat | darts from corner to corner and naps there; ignores you until you come near his keyboard |
| Overly Attached Trainee | follows at exactly three steps (topic 4) |
| Karen | straight at you, faster for every second she has not been hit |
| The Great Printer | sweeps along the top wall like a print head, then drops a line |
| The CEO | strolls between three tee spots; never runs |
| The CFO | always walks to the spot furthest from you; the room is the budget |
| The CTO | flies a figure of eight on his drone |
| Chief Purpose Officer | pivots: a hard 90-degree turn every three seconds |
| The Picket Line | marches wall to wall as one line |
| C.T.H.U.L.H.U. | stays in the middle; the room's edges close in instead |
| The Endless Meeting | the table stands still; the chairs orbit |
| The Deep-Sea Director | under the floor as a shadow; surfaces where you stand |
| The Deadline | one constant pace that nothing slows; faster as its clock runs out |

Recommendation: build in three batches of about seven types with a playtest build after each,
floor 1-2 types first, because every pattern needs the balance bot run again.

---

## 4. Bosses

![4](sheets/4-bosses.png)

### The Canteen Lady, "Last Orders"

- **Trigger:** hit her three times. Two warnings first ("Don't, love." / "Last warning, love."),
  so it never happens by accident. The third hit locks the canteen doors.
- **Look:** horns through the torn hairnet, bat wings, a tail, ember eyes; dress and apron stay
  on; a ladle forged into a trident, a tray of flaming croquettes. A pantomime devil: dramatic,
  funny, not sexualised.
- **Tough:** 1100 hit points (the elder Greats have 850 to 1000). Three phases:
  1. *Service*: croquette meteors (shadow first), a tray thrown as a boomerang.
  2. *Rush hour*: walls of tomato soup with one gap; ladle slam.
  3. *Closing time*: the shutters come down, the room shrinks; she flies and dives.
- **Reward:** every price (canteen and vending machines) is zero for the rest of the run. She is
  back in her hairnet behind the counter: "On the house, love. All of it."
- Her existing eldritch stages (deep floors) stay; the demon is a separate set of sprites.

### Smelly Cat: two alternate versions, drawn from the seed

- **Original** stays the default (half of the runs).
- **Oxide Cat**, the rewrite-everything programmer: rust-flaked onesie, round glasses, one finger
  up. Moves: *the Borrow* (takes your current weapon for 4 s; you get it back), *Lifetimes* (rings
  that vanish at a marked distance), *the Rewrite* (at 50 % he starts over with full armour and no
  new moves, and says so). "It would be safe if you had written it properly."
- **Freshly Washed**, the cat-boy version: the same tired adult developer in a pastel hoodie with
  ears, striped socks, a bell, a pastel keyboard. He smells of lavender and it made him fast:
  pounces (three short dashes), a yarn ball that bounces, a nap that heals unless interrupted.
  "I showered. Fear me." Fully dressed; the joke is the contrast. (The first try came out looking
  too young; the version on the sheet is the second, with his stubble and eye-bags.)

### The Overly Attached Trainee (was: The Ambitious Trainee)

Same blazer and ponytail; new face: eyes that never blink, a smile that never moves. She no longer
wants your job. She wants you as her mentor, for ever.

- **Movement:** follows at exactly three steps; stand still and she stands still, smiling.
- **Moves:** *Matching Lanyards* (a leash: you cannot go beyond its length until you cut it with
  a melee hit), *Checked Your Calendar* (she is already where you were heading), *Heart Notes* (a
  slow spiral of heart-shaped sticky notes), *Two Coffees* (a puddle that slows), *the Hug* (a
  wide lunge, the one that really hurts).
- **Lines:** "I made us matching lanyards!" / "I saw you were online at 03:12." / "I put a
  recurring 1-on-1 in your calendar. Until 2061."
- Our own cartoon face; no real person or existing picture was used or named.

---

## 5. Six legendary melee weapons

![5](sheets/5-melee.png)

| Name | What it is | How it plays | Flavour |
|---|---|---|---|
| **Cable Management** | a desk leg wrapped in cable, zip ties and staples | wide, heavy, slow; every hit *tangles* (slow + a tick of damage, 3 s); tangled colleagues pull each other | "Nobody labelled anything. Now it is your problem." |
| **The Golden Rule** | a one-metre steel ruler with a brass guard | long, fast, thin; double at the very tip; every fifth swing a straight edge flies the room | "Do unto others. First." |
| **The Flicker** | a ceiling tube light, the cord as its grip | fast, light, bats every shot back; one swing in five it is dark, the next is double | "Facilities said it would be fixed by Q3." |
| **Chain of Command** | an employee-of-the-month cup on a chain of lanyard clips | hold to spin a growing circle; release to throw and pull back | "It rolls downhill." |
| **The Rubber Stamp** | a giant approval stamp | very slow slam; knockback circle; stuns 1.5 s; deletes shots it hits | "Approved. Denied. Same motion." |
| **The Mop of Ages** | the Caretaker's mop | the longest reach; leaves a wet floor colleagues slide on | "Outlasted three CEOs. Will outlast you." |

At most one legendary melee per run, drawn from the seed (treasure rooms from floor 3, boss
drops; the Mop only as the Caretaker's quest reward). Each shows on the character (wearables
rule). The Flicker is an ordinary office tube with end caps and a power cord, on purpose not a
hilt with a beam.

---

## Effort (agent-days in the factory, each topic its own PRs with a preview build)

| Topic | Estimate | What drives it |
|---|---|---|
| 1. Super Senior as an item + four looks | about 2 days | gating is small; 4 characters x 5 tier strips of art |
| 2. Names, kits, Vera | about 3 days | Vera's sprite and walk cycle; dash-through and chain-on-hit are new in the Core |
| 3. Enemy behaviours (22 + fish, 15 boss signatures) | about 6 days, in 3 batches | about 20 new movement primitives, all seeded; the bot's balance run after every batch |
| 4. Bosses | about 6.5 days | Canteen Lady 3 (NPC becomes a boss, shrinking room, free prices, sprites), cat alternates 2, Trainee 1.5 |
| 5. Six melee weapons | about 3 days | new swing features: tangle, tip hit, flicker, hold-to-spin, stun, wet floor; icons and worn looks |
| **Total** | **about 20 days** | |

Proposed order: 2 → 1 → 4 → 5 → 3 (characters first because 1 and 5 are drawn on them; 3 last
and in batches because it moves the balance most).

---

## Questions for Mark (each has a default; no answer = the default)

1. **Super Senior rarity: A (legendary item, 1 run in 5) or B (one-shot voucher)?** Default: A.
2. **Is Jonathan the Hotdesker?** You wrote "the Helpdesk"; Mike is the First Line with the
   headset and Hank the Sysadmin, so the Hotdesker is the one left. Default: yes.
3. **The new character: Vera, the network engineer, as drawn?** Default: yes (other names: Dana,
   Ines, Robin).
4. **The four starting kits** (Mike keeps the classic swing, Jonathan dashes, Hank slams, Vera
   whips)? Default: yes.
5. **The four transformations** (headset / caffeine / beard / cables), hair untouched? Default:
   yes, and Hank's top tier gets a pass so he stays Hank, not a stock wizard.
6. **Enemy movement: all 23 patterns, in three batches with a build each, plus the flopping
   fish?** Default: yes.
7. **Canteen Lady: three hits with two warnings, 1100 hit points, everything free for the rest
   of the run, she returns as the shop afterwards?** Default: yes.
8. **Smelly Cat: both alternates, drawn by the seed (original 50 %, each alternate 25 %)?**
   Default: yes.
9. **May Oxide Cat's lines say "rewrite it in Rust"?** It is a programming language, not a game;
   his name stays "Oxide Cat". Default: yes, in lines only.
10. **"Freshly Washed" as the player-facing name of the cat-boy version, in this tone (adult,
    fully dressed, comic)?** Default: yes.
11. **Trainee: Dutch name "De Aanhankelijke Trainee", and her new moves replace the KPI fan and
    the networking call** (the dash becomes the Hug)? Default: yes.
12. **The six weapon names, and The Flicker as our energy blade?** Default: yes to all six.
13. **Build order 2 → 1 → 4 → 5 → 3?** Default: yes.

## Record

Prompts, dates and reference sheets of every generated image: `raw/provenance.yml`. Tool: agy
(Antigravity CLI, print mode, its own image tool), 17 Dec 2026, references: our own model sheets
(`art/model-sheets/raw/ms-player-v2.jpg`, `ms9-hotdesker.jpg`, `ms9-sysadmin.jpg`,
`ms5-npc-kantine.jpg`, `ms3-boss-kater.jpg`, `ms3-boss-ambitie.jpg`) and Vera's new sheet. 11
generations, 1 superseded (the first pastel cat, replaced by `cat-pastel-v2.jpg`). Sheets are
composed by the scripts in `work/`.
