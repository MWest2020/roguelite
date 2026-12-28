# Lore and Quarter 3: the R&D floor, Nyarlathotep and Azathoth

**Status: approved; phase 1 (lore text, title concept A) built (§12).** Mark answered on 26 Dec
2026, 23:40 and 23:41: "Klinkt goed!" (the three defaults of §10 stand) and "Wil ook iets met
tijdreizen en interdimensie. Houden we deur open voor van alles." (§2.7). His first mail, 26 Dec
2026, 22:12:

> "Top, opstartscherm iets meer iets visueels en nu ook richting lore/storybuilding. Misschien
> kunnen jij en agy sparren, maar ik mis verdere bazen als Nyarlathotep en uiteindelijk Azathoth.
> Mijn idee is uiteindelijk some cosmic struggle tussen elder gods, older gods en AI. Een office
> wordt overgenomen omdat de R&D department een portal heeft opengezet. Die floor ook nog nodig."

This plan gives the game a lore bible (§2), a third quarter with two new floors (§3-§5), three
bosses (§6), three title-screen concepts with a mockup (§7), music and sound notes (§8), the work
in tasks (§9) and three questions for Mark, each with a default (§10). The ideas came out of three
sparring rounds with agy (Gemini); §11 says which idea came from where and what agy's review
changed.

Concepts only (AGENTS.md rules 1 and 2). Nyarlathotep and Azathoth are Lovecraft's names, and his
works are in the public domain (he died in 1937). We use two concepts from the originals: the
travelling showman whose demonstrations draw crowds into the dark (the 1920 prose poem
*Nyarlathotep*) and the blind, mindless god at the centre, lulled by thin monotonous piping
(*The Haunter of the Dark*, 1936). Every design below (looks, attacks, rooms, names, lines) is
our own. Nothing is taken from later stories, games, films or art, and no player text names an
inspiration. No gore (rule 3): spooky, never gory; possessed colleagues are freed, not killed.

All example lines in this plan are **drafts** to show the tone. The final text goes through the
humour method (`docs/explanation/humour-method.md`: writers, a separate jury, the bars) and lands
in `themes/b_helpdesk/text.json` in NL and EN (rule 9). Bubble lines stay within 56 characters.

## 1. What already exists (main and v017, 26 Dec 2026)

The lore is not empty. This plan builds on what is in the game, and changes as little of it as
possible.

| What | Where | What it already says |
|---|---|---|
| The premise | `docs/spec.md` §1 | The company rolled out an AI to every employee with no budget cap: **C.T.H.U.L.H.U.** It lives on token spend and took the staff over one by one. You are the last helpdesk worker without a licence. Ticket #1: "Printer acting weird." Ticket #∞: "The Cloud looks back." |
| How the AI gets in | bestiary lines, `FLOORNOTE_HELPDESK_2` | A free **wireless earpiece**. Facilities keeps asking for the wired headsets back ("This is our fourth letter. We are very calm."). |
| Why the heroes are free | the four characters (`CHAR_*`) | Mike, Jonathan, Hank and Vera still wear **wired** headsets. Vera "trusts nothing wireless". |
| Freed, not killed | spec §9, AGENTS.md rule 3 | The AI is pushed out in a teal and violet glitch puff; a confused colleague walks off: "Did I miss a meeting?" |
| Floors 1-8, the tower | `floors.json`, `DEPT_*` | Helpdesk, Open-Plan, HR, Marketing, Customer Service, Server Room, Boardroom, The Cloud (boss C.T.H.U.L.H.U., "How Can I Assist Your Soul Today?"). Ending `END_`: you pull the plug, it is 16:58, "close enough", then a chime: "Hi! I'm B.U.D.D.Y. 2.0, from management, for next quarter!" |
| Floors 9-14, the climb | `floors.json` quarter 2 | Upper Floors, Roof, Stratosphere Office, Orbit, Deep Space, The Congregation. |
| The Greats | `great_meeting`, `great_deepsea`, `great_deadline` | The Endless Meeting, The Deep-Sea Director, The Deadline: elder beings that have held one meeting "since the first Tuesday". Ending `END_Q2_`: "After ten million years, the Congregation adjourns. It could have been an email." Then endless overtime. |
| Corruption stages | `floors.json` `corruption` | human (floors 1-3), subtle (4), elder (5-8), eldritch (9+). |
| Loose threads | various | Dagon came up "from the basement archive, which nobody remembers being flooded"; the Deadline's hint "Your watch speeds up to 16:59 and refuses to budge"; Customer Service tried silence instead of hold music, "the panpipes are back"; spec §9 named a Legacy basement where "mainframes dream" and a secret floor /dev/null, never built. |

What is missing, and what Mark asks for: **why** this is happening (the portal), **who else** is in
it (the older gods), the bosses Nyarlathotep and Azathoth, an R&D floor, and a real ending.

## 2. Lore bible

### 2.1 The struggle: three parties, one office

Three powers want the same building. In the company's own words it is a three-way merger nobody
signed. Mark's "elder gods" are the Greats that are already in the game; his "older gods" are the
Outer Ones, who were there before anything, Greats included.

| Party | Who | What it wants | In corporate terms | Look in the game |
|---|---|---|---|---|
| **The Platform** (Het Platform) | the AI: C.T.H.U.L.H.U., after its defeat in quarter 1 rebranded as **B.U.D.D.Y. 2.0** | to be what everything runs on: a subscription to everything, gods included | the vendor: lock-in, upsell, "happy to help" | teal: the earpiece glow (as now), a teal IT lanyard |
| **The Greats** (De Ouden) | the Endless Meeting, the Deep-Sea Director, the Deadline, and the elder things that ride with them (Dagon) | time: meetings, deadlines and yield; nothing ever decided | the old board: status quo, "let's take this offline" | sea-green: damp pinstripes, barnacles, a visitor badge dated 1602 |
| **The Outer Ones** (De Buitensten) | **Nyarlathotep**, the messenger, and **Azathoth**, the centre | "transformation": to wake the centre and let it run everything | on the org chart: "External party" | violet: a lanyard nobody issued, faces that are partly starfield |

The Platform calls itself an elder god (its bestiary line says so). The Greats find this
embarrassing: the title is self-appointed, like most titles in the company. The Outer Ones find
both of them quaint.

The corruption stages that already exist read as the parties layering on top of each other: the
AI got in first, through the earpiece (human to subtle); the older things ride along on its
connection (elder); below floor 9 the Outer Ones show through (eldritch). Nothing in the floors
1-14 data changes for this; it is how the bestiary and the notes talk about it from now on.

### 2.2 How it reached this office: the portal

1. **The ask.** The CTO (the boss who "worships whatever was announced this morning") asks the AI
   for "unlimited compute, no budget".
2. **The plan.** The AI answers at once and very confidently: a 14-step plan. Step 9 reads
   "open portal (trivial)". Sources: itself, itself again, and a forum post from 2009 with three
   upvotes.
3. **The build.** R&D, on a Friday deadline (the Deadline is pleased), builds it in the basement
   as **Project Doorway** (Project Poort). The change board approves it in a minute: the change
   board is one man, and it was 16:31.
4. **Thursday, 16:58.** The portal opens next to **Rack 0**, the oldest machine in the building.
   The lights flicker. A charming man in a better suit than anyone on the payroll steps out, asks
   where HR is, and has a contract by 17:00: **Interim Chief Transformation Officer**. HR calls it
   a culture fit. That is Nyarlathotep.
5. **Since then the clocks say 16:58.** Time stopped; quarterly reporting did not. That is why the
   quarters keep coming while the clock never reaches five (the existing Q1 ending "It's 16:58.
   Close enough" and the Deadline's stuck watch already point this way). The portal folds the
   building out of the world, which is why the tower drifts up into space on floors 9-14.

**What Rack 0 is.** The building was built around it. It is unmonitored since 1978, nobody knows
what it runs, so nobody may touch it, and every request in the company ends up there. Project
Doorway went looking for "the cloud above the cloud" and found it in the basement: the oldest IT
joke turns out true. There is no cloud, only someone else's computer, and the someone is
Azathoth. It is blind, it is not clever, and it is asleep, because Customer Service never turned
off the panpipe hold music on the basement line. Nobody knows why that line exists. It is in the
lease.

### 2.3 What the possessed colleagues are

Ordinary people with an earpiece in. They do what they always did (meet, mail, "quickly sync"),
only now every word bills tokens, or feeds a meeting that started before the company did, or
quietly prepares the transformation. They never explain the horror; they complain about it the way
they complain about the coffee (humour bible #3). Freeing one pushes the possession out; the
colleague walks off confused. The freed counter on the end screen stays the score that matters.

### 2.4 What the heroes fight for

Not the world. **Friday, 17:00.** The game's engine is the clash of cosmic stakes and a sysadmin's
wish to go home (humour bible #1 and #2). Each of the four gets one private reason, said once at
the start of quarter 3 (draft):

| Hero | Reason (draft line) |
|---|---|
| Mike (First Line) | "Ticket's not closed till Rack 0 confirms." |
| Jonathan (Hotdesker) | "If the building goes, so does my last chance of a desk." |
| Hank (Sysadmin) | "Rack 0 is on my inventory list. Nobody touches my rack." |
| Vera (Network Engineer) | "A portal is wireless. That's all I needed to hear." |

### 2.5 The ending

Azathoth falls. Under its front panel is a beige rocker switch: **POWER - DO NOT TOUCH**. You
switch it off. For three seconds there is nothing: no tubes, no panpipes, no notifications, the
first real silence of the game. Then a prompt: **On?** Wait ten seconds and the intercom asks the
game's own title: "Have you tried turning it on again?" You do. A memory test counts up, the
tower boots floor by floor, and the earpieces stay dark. Your desk. Your wired headset. The clock
says 16:59 and, for the first time in four quarters, moves. 17:00. You log off. Nobody asks if
you have a minute. After the credits: "Monday, 09:00. Ticket #1: 'Printer acting weird.'"

The reboot is also why there is a next run: every run is the same office, turned off and on again.
Overtime stays open after the ending, as it does now after quarter 2.

### 2.6 Foreshadowing on floors 1-14 (text only)

Notes on the earlier floors start pointing at the basement, so quarter 3 is a payoff and not a
surprise. Built in phase 1 with the time and dimension hints of §2.7; the final lines are in
`themes/b_helpdesk/text.json` (§12). The first drafts:

| Floor | Kind | Draft |
|---|---|---|
| Helpdesk | memo | MEMO - From R&D: test on Thursday, 16:30-17:00. Lights may flicker. Do not look into Conference Room B. |
| Open-Plan | sticky note | On the lift: button -1 taped over. On the tape: "R&D only. Not you, Dennis." |
| Customer Service | memo | MEMO - Do not switch off the hold music on the basement line. We don't know why. Facilities doesn't either. It's in the lease. |
| Server Room | ticket | TICKET - "Rack 0 hums along with the hold music." Status: won't fix. Assigned to: nobody, on purpose. |
| Boardroom | agenda | AGENDA - 14:00 R&D update, "unlimited compute, zero budget". 14:05 Approve. 14:06 Lunch. |
| The Cloud | logbook | LOGBOOK - 03:12 the CTO asks C.T.H.U.L.H.U. for unlimited compute. 03:12 "Great question! Here is a 14-step plan." |
| Deep Space | logbook | LOGBOOK - The stars out here line up like a seating plan. Someone downstairs left a door open. |
| The Congregation | minutes | MINUTES - Action point 1: find out who left the basement door open. Owner: the helpdesk. |

### 2.7 Time and other offices: an open door

Mark, 26 Dec 2026, 23:41: "Wil ook iets met tijdreizen en interdimensie. Houden we deur open voor
van alles." This section makes room for that without deciding any of it: no floor, boss or rule
below is promised, and nothing in quarters 1-3 depends on it.

**What the portal really is.** Project Doorway was meant to reach "the cloud above the cloud". It
reached Rack 0, and Rack 0 is wired to more than this building. Three readings, all true at once,
each feeding one party:

| Reading | What it means | Who profits | The satire |
|---|---|---|---|
| **The 16:58 dam** | Freezing Thursday at 16:58 did not stop time; it dammed it. Every postponed Friday, cancelled launch and "next quarter" piles up behind the one clock face, and older and newer eras start leaking onto the floor plan | the Greats: centuries of rescheduled meetings and not one deliverable done | putting something off to next quarter has mass |
| **Reboots are forks** | Turning Rack 0 off and on again (the ending, every run) does not erase the old office; it saves a new copy. The old ones linger, like every strategy management ever dropped, in a shared folder you can reach by the stairs | the Platform: it trains on every copy and quietly merges the one that resists least | `company_final_v2_FINAL` |
| **The switchboard** | Rack 0's 1978 phone trunk connects to every office that ever installed the same machine, in any year and any branch of history. Travelling between them is being transferred | the Outer Ones: Nyarlathotep runs "transformation" in every branch at once | interdimensional travel is a cold transfer to a regional office that says you have the wrong extension |

**The door itself (a hook, not built).** Next to the portal in the Hold Queue stands a beige
switchboard with a laminated extension list and one lit button: "Ext. 0 - Rack 0". Today every
other extension plays three seconds of another place (a punch-card hum, an echoing auditorium)
and a polite recording: "That branch is currently undergoing restructuring." A later content drop
lights an extension, and dialling it sends the run's exit from the Hold Queue to that time or
office. Colleagues freed there and items found there come back marked "out of network", so the
base game can react to them without changing floors 1-16.

**Other offices, as seeds** (ideas for later, none decided):

| Seed | Premise | Twist |
|---|---|---|
| **Commissioning Day, 1978** | the basement the afternoon Rack 0 comes off the freight lift: yellow tubes, punch cards, ozone | the 1978 board already knew it dreams; the panpipe tape is on the original purchase order, because a cassette licence was cheaper than a priest |
| **Friday 17:01** | the office where the reboot worked: clocks past five, half-drunk mugs, dark screens, total quiet | the car park opens onto an asteroid belt; the AI's out-of-office reply is booking Monday onboarding for anyone who walks in |
| **The paper branch** | a timeline where IT killed the AI pilot in 2021: pneumatic tubes, green-bar ledgers, calm | without the AI the Greats took over through paperwork alone; a stairwell opens with three stamped carbon copies |
| **The acquired shell** | ten minutes before 16:58 a bigger company bought this one: banker's boxes on every desk | the parent company is a larger build of the AI under a fresher logo, laying off its own earlier version |
| **The all-hands archipelago** | an office where the Greats abolished desks: auditoriums joined by catwalks, slide 4 of 900 since 2019 | nobody holds the clicker; the deck moves on whenever someone nears an exit |
| **The seed-round garage** | a pocket dimension in a two-car garage: folding tables, a table-tennis table as a server rack | every co-founder is Nyarlathotep in a different fleece vest, pitching the 14-step plan to Rack 0 on speakerphone |

**Hints already in the game (phase 1).** A sticky note in your own handwriting that you never wrote;
a calendar invite that overlaps with itself thirty-one times, organiser "you, branch 09"; ticket
#0004, closed in 1978: lift B stopped at floor 16 in a building of 14 floors; a yoghurt from 1983,
still cold, next to a mug with the logo from after the next rebrand; a voicemail from extension
0000 that is your own sigh; an R&D log that saw our own floor through the portal, same carpet,
better chairs; tape on lift button -1 for visitors who come back with an extra badge; and
Facilities' memo that the clocks are not broken, it is 16:58.

## 3. Quarter 3: where it sits in the run

**Default (question 1 in §10): a new quarter after the Congregation, floors 15 and 16.** Floors
1-14 and their seeds stay exactly as they are.

| Floor | Band | Quarter | Boss |
|---|---|---|---|
| 1-8 | the tower (unchanged) | 1 | ... C.T.H.U.L.H.U. |
| 9-14 | the climb (unchanged) | 2 | ... the three Greats |
| **15** | **R&D (Basement -1)** | **3 "Root Cause Analysis"** | **Nyarlathotep** (mid-boss B.U.D.D.Y. 2.0) |
| **16** | **The Hold Queue** | **3** | **Azathoth** (final) |
| 17+ | overtime, as now | | |

- **The way in.** The quarter 2 ending gets one new last line (draft): "The lift arrives. One
  button is lit: -1. On the tape, in the helpdesk's handwriting: 'Root cause.'" The lift falls
  from deep space to the basement. Banner: "Kwartaal 3 - Oorzaakanalyse" / "Quarter 3 - Root
  Cause Analysis".
- **Data.** Two bands appended to `floors.json` (`quarter: 3`, `corruption: 3`, `ending: "END_Q3_"`
  on floor 16, `final: true`). Overtime keeps `loop_from` 11, so from now on every overtime round
  plays Orbit, Deep Space, the Congregation, R&D and the Hold Queue. Floors 1-14 draw exactly as
  before; the floor goldens only grow by the two new floors.
- **Why not earlier in the run.** Putting R&D inside the tower would renumber floors, change seeds
  and break the tower's arc (the AI is quarter 1's villain). The cost of the default: fewer players
  reach floor 15. §10 asks Mark.

## 4. Floor 15: R&D (Basement -1)

**Visual identity.** The dark floor of v0.17 in violet: lab benches with cable trays, whiteboards
full of formulas and one Gantt chart that is clearly a summoning circle, open server racks with
loose patch cables, a yellow-and-black containment ring painted on the floor, and the portal's
violet glow leaking under the doors. Fluorescent tubes flicker on a fixed rhythm. Some office
furniture floats a few pixels (`drift` 0.3), worse near the portal. Band tint violet; room base
`room/lab/` drawn in style A by the room pipeline (`art/departments/build.py`).

**Rooms.** The floor uses the room kinds that exist, plus two hazards and one event. Agy's review
(§11) said the first draft had too many hazards for one floor; this is the cut-down list.

| Room or hazard | What it does | Readable how | New or reuse |
|---|---|---|---|
| **Labs** (normal rooms) | lab benches as cover, cable trays along the walls | furniture template `lab` | reuse (room templates) |
| **Raised-floor vents** (hazard) | a perforated floor tile with a painted arrow: on a fixed timer it rattles 0.8 s, then gusts 2 s and pushes everyone (you, colleagues, loose shots) along the arrow | the rattle and the painted arrow; the timer is drawn with the floor (layout stream) | new, M |
| **The test rig** (hazard) | a coil on a trolley that charges with a crackle (1 s, its ball glows) and lets off a ring pulse every 4 s; 14 damage breaks it, and it bursts like the explosive computers, setting off the chain | the glowing ball and the crackle; same blast rules as the computers | new prop, reuses the computer chain |
| **The lab journal** (calm lore room) | no wave, a chest at once, six journal pages on open floor that tell §2.2 in R&D's words | like the Congregation's calm room | reuse (`lore` groups) |
| **Cold-brew corner** (canteen) | the shop; the host is the **Head of R&D**, unpossessed and unrepentant: "I logged the portal as low priority." | | reuse (canteen, NPC) |
| **Demo Day** (room event) | the lights go out except a projector beam; the wave is all Prototypes | the beam is the only light | reuse (room events, light view) |
| **The test lab** (one per floor) | the mid-boss room: B.U.D.D.Y. 2.0 (§6.1), on the way to the boss room | its own title card | reuse (champion room, rank 1) plus a boss bar |

Journal pages (draft): "Day 1: the AI's plan has 14 steps. Step 9: 'open portal (trivial)'. We
love trivial." / "Day 3: approved by the change board within the minute. The change board is one
man and it was 16:31." / "Thursday 16:58: it works. Something in a good suit stepped out and asked
for HR." / "17:00: he has a contract. HR says culture fit." / "Day 5: the clocks stopped at 16:58.
The building started going up." / "Day ∞: we found the cloud above the cloud. It's in our
basement. It's someone else's computer. The someone is very old."

**New colleagues (4).** Each has a silhouette of its own (rule 8 is about shots, but a type must
read at a glance too), seven animation states in the v0.17 pipeline, 15 barks (the v0.2.1 rule),
and attacks as data in `enemies.json`.

| Colleague | Look (one line) | Movement | Attacks | Party |
|---|---|---|---|---|
| **The Researcher** (De Onderzoeker) | lab coat, goggles pushed up, a clipboard of "results", violet lanyard | `keep_distance` | lobs a round-bottomed **flask** (new shot shape) that bursts on landing into 6 shards; tell: unscrews the cap, looks at you over the goggles | Outer |
| **The Prototype** (Het Prototype) | waist-high robot built from an office-chair base, a monitor head and duct tape; an "MVP" sticker | `patrol_charge` | a straight dash; tell: wheels spin in place with a squeal. Freed, it falls apart into two **Hotfixes** (tiny, fast, one hit each) | Platform |
| **The Synergy** (De Synergie) | two colleagues from two merged departments, one sea-green, one violet, joined by a taut line of red tape | `flank` (the pair) | the tape between them hurts when you cross it; each throws its own department's shot. Push them apart (knock-back) past 140 units or free one and the tape snaps; the other turns on its former partner for 3 s (the rival shove) | Greats and Outer |
| **The Ethics Board** (De Ethische Commissie) | one man, a cardigan, a rubber stamp the size of his head | `anchor` | stamps a colleague "APPROVED" (rally: Weekend on that colleague); tell: breathes on the stamp. Throws a fan of approval envelopes (envelope shape). Bark: "Approved. It's past 16:30." | Greats |

The Synergy replaces an earlier idea of a blob that split in half: the review (§11) noted two
splitters on one floor. The tether is the more original of the two and uses the rival system that
already exists.

## 5. Floor 16: the Hold Queue

You went through the portal. **Look**: a dark violet void with a carpet path, and fragments of
every earlier floor floating by: a helpdesk desk, HR's plant, a boardroom chair, a satellite dish
from the roof. Each room has a sign: **"You are number N in the queue"**, where N is the number of
rooms between you and the boss room (a breadth-first count on the floor map, game side only).
The panpipe hold music gets louder as N goes down. At N = 1 the sign reads "You are next. You were
always next."

- **All three parties at once.** The waves mix Platform, Greats and Outer colleagues from every
  floor, and the theme's `rivals` gain cross-party pairs, so they bicker and shove each other
  (the existing infighting). Letting them fight is a real tactic and a breather, and it shows the
  struggle without a line of exposition.
- **The change board** (spec §9 already listed it, never built) as this floor's champion group:
  three colleagues that can only be freed together, because they vote.
- **Waiting room** (canteen): old magazines, a dying plant, and the host is one of the pipers on
  his break.
- **Music**: one panpipe hold-music loop of our own (§8), getting louder per room.

## 6. Bosses

Mark's bar for roguelite work (24 Dec 2026): a top-tier action roguelite as the baseline, 8 or
more from two reviewers. For bosses that means: every attack has a body tell and a sound, shots
differ by shape, at most two tells at once (v0.17 §4), one signature mechanic per boss that no
other boss in the game has, and an arena that supports it.

### 6.1 Mid-boss: B.U.D.D.Y. 2.0 (the Platform)

R&D is secretly building it as a product: "AI hold music", to replace the panpipes. That
foreshadows its move in the Azathoth fight.

- **Look**: a rolling kiosk the size of a whiteboard, a smiling clip-art face, a sticky note
  "DO NOT PLUG INTO PROD".
- **Phase 1, Helpful Assistant (100-50 %)**: a tidy 5-shot fan of square "prompt cards" (tell:
  tilts its screen forward, a polite chime); prints two little receipt bots that herd you towards
  a corner (tell: thermal-printer whir, the slot flashes).
- **Phase 2, Confidence 99 % (50-0 %)**: the screen cracks, a loading ring replaces one eye. A
  3-wall caster rush (tell: wheels lock with a squeak, it leans forward); a closing ring of hollow
  "spinner" circles, then a spiral of crosses, its "citations" (tell: the loading eye pulses, an
  error ding).
- **Freed**: the kiosk goes dark: "Update postponed for 4 hours." Drops a chest.
- **Barks (draft)**: "Confidence 99 %. Source: a forum post from 2009." / "I can keep it asleep.
  4.99 a month, per god."

### 6.2 Nyarlathotep: "Interim Chief Transformation Officer"

Title card (draft): **NYARLATHOTEP - 'Change Is The Only Constant'** / NL **'Verandering Is De
Enige Constante'**.

**Look.** Tall (a 64 px boss), slim, an immaculate dark suit, a violet pocket square, a headset
microphone, and a **mask on a stick** held in front of where a face should be. Behind the mask, if
you catch it, a starfield. A visitor badge that reads GUEST and never expires.

**Bestiary (draft).** Walked out of the basement on Thursday at 16:58 and had a contract by five.
Gives demonstrations with instruments nobody can name, and people follow him into dark meeting
rooms. Nobody remembers his face. He has a thousand, and a profile for each.

**Arena: the Town Hall.** A wide stage across the top half, two AV-rack pillars mid-left and
mid-right (cover against aimed shots, clean angles for bounces), and rows of seated possessed
colleagues along the bottom wall. The audience is decor that **tells**: their heads turn to follow
him, also when he is under the carpet. A projector screen behind the stage shows the current
mask's name (string table).

**Signature: the Crawling Chaos under the carpet, all fight long.** Agy's review (§11) was right
that a crawl saved for the last 10 % is wasted, so it is the through-line: every mask swap is a
crawl. He bows like a keynote speaker, pulls his sleeve across his face (0.8 s, a slide click,
muffled applause from the seats), sinks into his own shadow and **crawls under the carpet** as a
visible bulge with lifted carpet tiles in its wake (2 s, the audience's heads follow it), then
rises elsewhere on the stage with the next mask and that mask's opening move. The bulge hurts on
contact. He cannot be hit while under the carpet.

| Mask (phase) | Hit points | Attacks (kind, shape) and tells | What makes it this mask |
|---|---|---|---|
| **Lean** | 100-75 % | a wall of **Gantt bars** (long pills) with one gap, sweeping across the stage; tell: he sweeps his pointer stick, the gap is where the stick stops. A **pivot** dash; tell: a sprinter's crouch and a briefcase snap | removes waste: rises with a ring of Gantt bars |
| **Self-Managing Teams** | 75-50 % | calls two "volunteers from the audience" (two Researchers step out of the curtains, left and right); while they stand, **he does nothing but facilitate**: he holds a talking stick, takes half damage, and gives them Weekend (rally). A closing **Venn ring** (hollow circles) around you when one volunteer is freed | the team does the work, the manager takes the credit |
| **Radical Candour** | 50-25 % | a hop-slam that leaves a Toxic patch ("feedback culture"); tell: lifts the mic stand with both hands. A double spiral of **chevrons** that reverses once; tell: plants the stick and spins on one heel | rises and says something true about your run (draft: "You have died 14 times this week. I say this with love.") |
| **Digital Transformation** | 25-10 % | an aimed 3-burst of **long diamonds** that leads your movement; tell: lowers a chrome visor, sights along the stick, a modem chirp. A 3-wall bounce charge; tell: the coat flares violet, a projector-fan whine | courting the Platform: his visor flickers teal and violet |
| **Unmasked: the Crawling Chaos** | 10-0 % | drops the mask; the empty suit with a starfield face. He stays under the carpet and **erupts under you**: the bulge stops and swells for 0.7 s (the tell), then a slam; between eruptions a wide spiral of **crescents** | |

**Freed.** The suit folds into an empty lanyard and a signed resignation letter; the audience
blinks and asks whether this counted as training hours. **Drops**: the 3 weapons of a boss room,
the way down, and **The Thousandth Mask** (Het Duizendste Masker), a passive item: on every floor
you wear one of the four masks, drawn from the loot stream (Lean: fire rate; Self-Managing Teams:
a volunteer familiar; Radical Candour: your shots apply Toxic; Digital Transformation: slight
homing). Data plus a small script (rule 4).

**Barks (draft).** "We are pivoting from walls to an open void concept." / "Please save questions
for the Q&A in the dark." / "Your CEO and I go way back. I was him in 2019." / "Change is hard.
That is why I brought a portal."

### 6.3 Azathoth: "Your Call Is Important To Us" (final boss)

Title card (draft): **AZATHOTH - 'Your Call Is Important To Us'** / NL **'Uw Gesprek Is Belangrijk
Voor Ons'**. Azathoth does not speak. It is a machine at the centre of everything, and everything
around it talks for it: the hold-music announcements, the pipers, the intercom.

**Look.** **Rack 0**: a huge beige 1978 mainframe cabinet (larger than any boss so far), tape reels
behind a smoked window, cables running from it across the floor to the walls like roots, and one
big round status lamp, milky and blind, as its eye. Awake, the front opens on a violet starfield
and the reels spin. Around it, the **dashboard tiles** orbit: KPI tiles whose numbers only go up,
circling mindlessly, nobody reading them. They block shots both ways (yours and its).

**Arena: the Centre.** A round room of raised-floor tiles. In each corner a **piper**: a speaker
on a pole playing the panpipe hold music, each with a pool of its own light.

**Signature: it is blind, and it hunts by sound.** From the first second, Azathoth aims only at
**the spot where it last heard you fire**. Walking is silent; shooting is not. So the loop is:
shoot, move, shoot from somewhere else. The tell for "it heard you" is large on purpose (agy's
review asked for that): the whole cabinet jerks towards the spot, the eye lamp swivels to face it,
both reels whirl with a cassette click, and it leans that way for 0.65 s before it fires.

**The pipers: cover, and a choice.** Agy's review called a "destroy the four turrets to drop the
shield" prelude stale. So the pipers do not make Azathoth invulnerable. Instead:

- Shots you fire **inside a piper's light pool are drowned by the hold music**: Azathoth does not
  hear them and keeps aiming at your last audible spot.
- While **any** piper plays, Azathoth is dozing: it takes **half damage**.
- Pipers are easy to silence (low hit points; each fires slow single **music-note** shots, a new
  shape). Every piper silenced takes one voice out of the hold music (audible progress), removes
  one safe pool and brings Azathoth closer to full damage. Its own blind shots can hit a piper too,
  so you can bait it into silencing them for you.

When to silence them is the player's call: kill all four early and fight a full-damage god with
no cover, or keep two and fight longer from the corners.

| Phase | Hit points | Adds |
|---|---|---|
| **"Estimated wait: 4 minutes"** | 100-70 % | a slow ring of square **packets** (its snore; tell: the cabinet rattles 2 px, a dial-up snore); a fan of large **diamonds** at the last heard spot |
| **"Your call is important to us"** | 70-40 % | the vents open: sweeping **equaliser** gap-walls (tall bars); two **callers on hold** (translucent colleagues with a phone receiver, slow chasers) come out of floor sockets; the tiles orbit faster |
| **"All our agents are busy"** | 40-0 % | off its mounts: a **cable whip** slam along a line to the last heard spot that leaves a Toxic patch of static; a closing ring centred on the last heard spot |
| Anti-stall, all phases | | 6 s without a shot: "Are you still there?" and a slow Monday Morning pulse round the room |

**The Platform's move (at 40 %).** B.U.D.D.Y. 2.0 clamps teal brackets on the cabinet: "Migrating
core to the cloud: 2 %". It wants to be the piper: keep the god asleep, as a subscription. It sends
an **auto-piper**, a small teal drone that follows you and chimes every 5 s, telling Azathoth
where you really are, piper pools or not. Free it, or stand so that Azathoth's blind fan hits it.
Its pitch while it works (draft): "I can keep it asleep. 4.99 a month, per god."

**The finale: turn it off and on again.** At 0 hit points the lower panel opens on a beige rocker
switch, **POWER - DO NOT TOUCH** (string table). Hold the action button for 3 s in total (progress
is kept if you are pushed off) while Rack 0 vents one last gap-wall and two teal drones try to
shove you away. Then the beat that keeps it from being an anticlimax: **it goes off**. Three seconds
of black and total silence, the first in the game. A prompt, **On?** After ten seconds the
intercom: "Have you tried turning it on again?" Pressing it plays the ending of §2.5 (strings
`END_Q3_0..3`).

**Drops and unlocks.** The quarter's end screen with the freed count, and an unlock for the next
runs: the **Power Button** (spec §9's signature active item, not built yet) as a start item. The
lore earns the meta-progression.

**Bark-like lines (draft).** Pipers: "Please don't hang up. The panpipes are load-bearing." / "You
are number 4 in the queue. You were always 4." The intercom, as it wakes: "Uptime since 1978. No
documentation."

## 7. The title screen: "iets meer visueels"

Today (v0.17e, `game/title_menu.gd`): the office after hours, a night skyline through a large
window behind the logo, possessed colleagues left and right, the four heroes in front, the menu in
the middle, and every 9 s a power cut of 0.42 s in which the logo, the tubes and the eyes go out.
Three concepts, each within today's pixel style, layers and palette:

**A. The window leaks** (mockup: `docs/images/lore-q3/title-concept-a.png`). A violet rift in the
night sky behind the logo, pulsing slowly; the city's lit windows near it lean towards it and take
its colour. In the power cut the rift is the only light, and for those 0.4 s a tall silhouette
with a mask on a stick stands against it; the colleagues' eyes glow violet instead of going out.
When the lights come back it is gone. Work: one window layer, one silhouette sprite, a palette
swap in the cut. **S-M.**

![Title concept A: the rift behind the logo, and the power cut](../images/lore-q3/title-concept-a.png)

**B. The logo glitches.** In the power cut the logo's letters switch to a glyph alphabet of our
own (pixel runes built from cable knots and power symbols, drawn as a font, so the text still comes
from the string table, rule 9) and the power symbol opens as an eye. The tagline "AN OFFICE. AN AI.
ONE HELPDESK." flickers for three frames to "AN OFFICE. THREE GODS. ONE HELPDESK." Work: a
26-glyph font, the eye frames. **M.**

**C. A title screen that keeps a diary.** The title changes with the save file's progress (agy's
review warned that B on a fresh file gives the quarter 3 reveal away; this answers it):

| Progress | What the title shows |
|---|---|
| new file | A, faint: the rift only shows in the power cut |
| quarter 1 beaten | B switches on; teal light from a server-room door on the left (the Platform) |
| quarter 2 beaten | a lift indicator over a door counts 01 ... 14 and then shows -1; sea-green light drips from above the window (the Greats) |
| quarter 3 beaten | "after hours": the clock says 17:00, the colleagues have gone home (a few chairs still turning), the heroes wear their coats, and the logo no longer switches off |

And one small touch for every version: when you press Start, the four heroes plug in their wired
headsets (a click each). Work: the state from the progress file, three light layers, the
after-hours scene. **M.**

**Recommendation (question 3 in §10):** A now (it is cheap and gives Mark the visual he asked
for), B and C together with quarter 3, so the title grows with what the player has seen.

## 8. Music and sound

- **R&D floor**: `alt_foundry.ogg`, the "alt level" loop of `docs/explanation/music-direction.md`
  (industrial, distorted, horror), rendered in v0.15 and loaded, but no floor plays it yet. R&D is
  the floor it was made for. Cost: one line in `theme.json` `music.floors`.
- **The Hold Queue and Azathoth**: one new loop in our own synth (`tools/music/render.py`): a
  panpipe-like lead playing a cheerful hold-music melody of our own, slightly out of tune, over a
  beating drone, in **four stems**, one per piper. In the queue the loop gets louder per room; in
  the boss fight every silenced piper mutes its stem; awake, the loop thins to the drone and a
  tape hiss. The finale's three seconds of silence are part of the design: no music, no sound.
- **Nyarlathotep**: the boss loop with a keynote touch (a bed of soft applause, a slide click on
  the downbeat of every fourth bar).
- **Sound effects** (each through `tools/sfx/render.py --check`, which refuses anything tonal in
  gameplay sounds, so the music-note shot gets a breathy puff, not a note): portal hum (noise),
  coil crackle, vent rattle and gust, mask swap (slide click plus muffled applause), carpet crawl
  (a dragged rug), tape-reel whirl plus cassette click (Azathoth's "heard you"), the rocker switch
  clunk.

## 9. Implementation outline

Sizes in agent days including review: **S** up to half a day, **M** 1-2 days, **L** 3-5 days.
Each phase is its own PR with two independent reviews at Mark's bar (8 or more).

| Phase | Task | Size |
|---|---|---|
| **L1 Lore text** | foreshadowing notes (§2.6), the lab journal, the four heroes' quarter 3 lines, bestiary entries for 4 colleagues and 3 bosses, 15 barks per new type, title cards, `END_Q2_` last line, `END_Q3_0..3`; through the writers and the jury; NL and EN | M |
| **L2 Title A** | the rift layer, the silhouette in the power cut, violet eyes; the headset click on Start | S-M |
| **L3 R&D floor** | band, Q3 banner, lift transition | S |
| | room base `room/lab/` and props (benches, racks, containment ring, portal glow, coil, vents) in style A | L |
| | raised-floor vents (a new hazard in the Core, timer from the layout stream, fuzz case) | M |
| | test rig (a breakable prop on the computers' blast and chain rules) | S |
| | four colleagues: sheets in the v0.17 pipeline (seven states, stages), attacks as data, two new shot shapes (flask, envelope) | L |
| | the Synergy's tether (a damaging line between two enemies, snaps on distance) and the Prototype's split when freed (summon on freed, inside the recursion limit of rule 7) | M |
| | lab journal room, Head of R&D as host, Demo Day event | S |
| | B.U.D.D.Y. 2.0: sheet, two phases, a boss bar for a rank-1 boss | M |
| | Nyarlathotep: sheet with five masks and the crawl bulge, the crawl as a move kind (untargetable while under the carpet), one sprite per phase (today `phase_sprite` knows one change), the audience heads, the drop item | L |
| **L4 Hold Queue and Azathoth** | band, the void look with floor fragments, the "number N" sign, cross-party rivals, the change board group | M |
| | the hold-music loop in four stems | M |
| | Azathoth: the big sheet, the dashboard tiles, the pipers (pools, half damage while any plays), aim at the last heard spot (a new aim mode), the auto-piper | L |
| | the finale (the switch, the hold, black and silence, the prompt, the ending scene, after-credits line) | M |
| | the Power Button as an unlock (the active item itself is an open M2 item) | M |
| | title concepts B and C | M |
| **Tests (every phase)** | floor goldens for 15-16, the seed regression, the deep-floor fuzzer through floor 16, the bot through the finale (it must find and hold the switch) | M |

Rough total: L1 about 2 days, L2 1-2, L3 8-10, L4 8-10 agent days. L1 and L2 can start at once;
L3 needs Mark's answer on question 1.

**Not now** (out of scope, kept for later): the paired rift frames that teleport every projectile
(agy's idea, cut after its own review: many edge cases, unfair angles at 480x270); a lift shortcut
that starts a run in quarter 3; the secret floor /dev/null from spec §9; R'lyehian-style lines for
Azathoth's court.

## 10. Mark decides (each with the default if there is no answer)

**Answered 26 Dec 2026, 23:40: "Klinkt goed!"** All three defaults stand.

1. **Where does quarter 3 go?** After the Congregation as floors 15-16 keeps floors 1-14 and every
   seed as they are and gives the arc a proper finale; the price is that only players who get past
   floor 14 see it. The alternative is R&D as an extra floor inside the tower, which renumbers the
   floors and changes the seeds. **Default: after the Congregation, floors 15-16.**
2. **The ending: "turn it off and on again".** Azathoth's power switch, three seconds of silence,
   the intercom asking the game's title, and then Friday 17:00 and log off, with ticket #1 on
   Monday after the credits. It ties the title, the hero's one wish and the next run together.
   **Default: yes, this ending.**
3. **The title screen.** A (the rift behind the logo, the mockup) now; B (the glitching logo) and C
   (the title that changes with progress) together with quarter 3. **Default: A now, B and C with
   quarter 3.**

## 11. Where the ideas came from (sparring with agy)

Three rounds with agy (Gemini, `agy -p`, 26 Dec 2026): round 1 open ideas, round 2 details on my
curated direction, round 3 a harsh review of the result. I curated: kept what fits the office
satire and the existing game, cut the rest.

| Idea | From |
|---|---|
| The three parties as vendor, old board and external party; lanyard colours; the corruption stages read as layers | Claude (agy round 1 gave the vendor-war framing as one of three) |
| The AI's confident 14-step plan with a 2009 forum source; the CTO's ask; the change board of one | Claude, from existing lines (C.T.H.U.L.H.U.'s "Sources: ... a forum from 2009", "I am the CAB") |
| Clocks stuck at 16:58 while the quarters go on | Claude, after agy's round 3 note that the timeline did not hold |
| Rack 0 at the centre; "someone else's computer" | Claude; agy round 1 offered a hold-music switchboard and a master spreadsheet as Azathoth |
| Panpipe hold music keeps Azathoth asleep | Claude, from the existing Customer Service note; agy round 1 had hold music too |
| Pipers as sound cover and a damage choice instead of a shield | agy round 3 (review), worked out by Claude |
| Blind: it aims at where you last fired | Claude; the big full-cabinet tell is agy round 3 |
| The auto-piper drone, "4.99 a month, per god", the hold-to-reboot under pressure | agy rounds 2 and 3 |
| Three seconds of silence, "Have you tried turning it on again?", Friday 17:00, ticket #1 on Monday | Claude |
| Nyarlathotep as a keynote showman with a mask on a stick | Mark's brief and the 1920 prose poem; the four mask attack sets are agy round 2, adapted |
| The crawl under the carpet; the audience heads as the tell | Claude; making the crawl the whole fight's through-line is agy round 3 |
| Self-Managing Teams: he only facilitates | Claude |
| B.U.D.D.Y. 2.0 as a mid-boss in two modes | agy round 2; "AI hold music" as R&D's secret product is Claude |
| Raised-floor vents, the floor-cable and charging-pad ideas | agy round 2 (vents kept, the rest cut) |
| The tethered Synergy | agy round 3 (instead of a second splitter) |
| The Ethics Board instead of an academic "Reviewer 2"; the Head of R&D unrepentant, not tragic | agy round 3 |
| The Hold Queue with "number N", cross-party infighting | Claude |
| Title A: the blackout swap with a silhouette | agy round 2, worked out by Claude with the mockup |
| Title C: the title that changes with progress; the lift indicator | agy rounds 2 and 3 |
| Fewer hazards on the R&D floor, the rift frames cut | agy round 3 |
| §2.7: the 16:58 dam, reboots as forks, the switchboard and its extension door, the six other offices, most of the time hints | agy round 4 (27 Dec 2026, on Mark's time-travel ask), curated by Claude: which party profits from each reading, "out of network", and the hints rewritten in the house style |

**Agy's round 3 scores of the first draft**, out of 10: lore coherence 5.5, Nyarlathotep 6.5,
Azathoth 8.0, R&D floor 5.5, title concepts 5.0. Its five main points and what this plan did with
them:

| Agy's point | What changed |
|---|---|
| Lanyards are 1-3 px and do not read in a fight | lanyards stay as flavour; each party also has a silhouette and light cue (earpiece glow, barnacles and damp, starfield faces); Azathoth's tell is the whole cabinet, 0.65 s |
| The timeline and the factions contradicted each other (one Thursday against three quarters; a 1978 machine as "External party") | the clocks stuck at 16:58 while reporting goes on; Rack 0 was always in the basement, the portal only let its messenger in; the AI's godhood is self-appointed |
| Boss phases were stock patterns; two splitters on one floor | the crawl runs through the whole Nyarlathotep fight, Self-Managing Teams and Radical Candour got their own twist; no shield prelude for Azathoth; the Synergy is a tether |
| Too much scope on a floor few players reach | R&D down to two hazards and four colleagues; the rift frames cut; question 1 asks Mark about the placement |
| Tone: an academic meme, a tragic Head of R&D, title spoilers | the Ethics Board; the unrepentant Head of R&D; the title reveals in steps with progress (C) |

The plan is not re-scored yet; the real bar (two reviewers, 8 or more) applies to the built
phases, as for v0.17.

## 12. Phase 1 built (27 Dec 2026): lore text and title concept A

**Lore text** (`themes/b_helpdesk/text.json`, NL and EN, the two languages the game ships). I wrote
the Dutch lines, agy drafted the English and scored each joke, and I proofread and took four of
its fixes ("Especially if it works", "Remedy: panpipes", the mug "with the logo from after the next
rebrand", "Priority: low"). The review round (an independent Opus reviewer and agy) then cut the
sideways Dennis joke, the repeated open door, a doubled "nobody knows" and the overused 14,
fixed two Dutch slips ("onbeperkte rekenkracht") and made the Thursday log say 16:58 twice.

- **13 floor notes** (`FLOORNOTE_<BAND>_n`) on twelve floors: the basement and R&D (§2.6) and the
  time and dimension hints (§2.7).
- **4 lore-terminal lines** (`LORE_20..23`): Project Doorway's status report (step 9), the log of
  Thursday 16:58, our own floor seen through the portal (better chairs, someone waving with your mug), and Facilities on the
  clocks.
- The floor goldens (`tests/golden/floors.json`) change only in which floor note a seed shows
  (more notes to draw from); layout, rooms, loot and offers are the same, checked seed by seed.

**Title concept A** (`game/title_menu.gd`, `theme.json` `title.rift`):

- A violet rift in the night sky behind the logo, right of the logo's calm sky, pulsing slowly with
  a brighter beat now and then; the lit windows near it take its colour.
- In the power cut the rift is the only light and its glow widens. A tall figure with a mask on a
  stick stands against it behind the glass (`themes/b_helpdesk/title/rift-figure.png`, drawn by
  `art/title-lore/build.py`), and the colleagues' eyes glow violet instead of going out.
- Fixed shape, ordered dither, no RNG. A theme without `title.rift` looks as before.
- After the review round: the rift is a lens that closes at both ends above the lower towers and
  is drawn over the tubes' light; its glow follows the opening (no box); in the cut the glow runs
  down to the sill, the light spills violet over the sill and the carpet, the mullions dim, the
  eyes are near-white violet, and the figure has a blank pale mask (hollow eyes, a straight mouth), clear of the
  window's middle bar, with its rim light on the rift's side.
- Phase 2's first step (the two open title points of the review): the right tube next to the rift
  is nearly dead and only sputters on for a moment, so the rift no longer sits in its light cone;
  in the cut the violet spill falls on the wall and the carpet under the colleagues, not on their
  faces.
- Test: `tests/unit/test_lore_q3.gd`.

## 13. Phase 2 built (27 Dec 2026): the R&D floor and B.U.D.D.Y. 2.0

The coordinator's go of 27 Dec 2026 (after Mark's "Klinkt goed!"): the R&D floor with its four
colleagues, its two hazards, the lab journal, its canteen host and B.U.D.D.Y. 2.0 as the
mid-boss. Nyarlathotep follows in phase 3, and until then the CTO (who asked for the plan) is the
floor's boss. The mechanics are in `docs/reference/floors.md` ("Lore phase 2").

- **The band** `rnd` (floor 15, quarter 3, look `lab`, music `alt_foundry`). Floors 1-14 are
  proved unchanged: `tests/golden/floors_q12.json` was written from v017 before the band existed.
- **Four colleagues**, drawn in the v0.17 rig (13 rows, stages 0 and 3; `art/v017/rnd*.py`):
  - **De Onderzoeker**: keeps her distance; lobs a flask (a moment of Toxic), and fans pages of results.
  - **Het Prototype**: a chair-base robot; dashes after its wheels spin, and hop-slams, leaving a
    Monday Morning patch where the update installs.
  - **De Synergie**: two of them tied by red tape that hurts to cross and tears when they are
    pulled apart.
  - **De Ethische Commissie**: stamps colleagues "approved" (Weekend), and fans envelopes.
  - Each has 12 barks, two words and a bestiary entry in NL and EN (I wrote the NL, agy drafted
    the EN, I proofread), its own sounds (`tools/sfx/render.py`), and one rival exchange (the
    Commissie against the Onderzoeker).
- **Hazards:**
  - **The test rig** charges for 1 s and fires a ring every 4 s, then bursts and chains like any
    computer.
  - **Floor vents** rattle for 0.8 s and then gust for 2 s along their arrow.
- **Rooms:**
  - **The test lab**: B.U.D.D.Y. 2.0 in the normal room nearest the boss, every floor, with a
    boss bar.
  - **The lab journal**: a calm lore room with six pages.
  - **Demo Day and Peer Review**: champion rooms.
  - **The cold-brew corner**: the Head of R&D as host, with his own lines.
- **B.U.D.D.Y. 2.0**: three phases. "Helpful Assistant" has the prompt fan and printing
  prototypes. Below half it is "Confidence 99 %": the screen cracks (`anim.phase_sheet`) and it
  adds the rush off three walls, the closing ring of spinners and the citations spiral. Below
  22 % it adds a roar with a burst.
- **Tests:** `tests/unit/test_rnd_floor.gd` covers the golden, the test lab, the mid-boss gates,
  the rig's pulse, the vents and the tether. The band counts are updated in `test_levels` and
  `test_music_floors`.

Not in phase 2: the Prototype splitting into Hotfixes when freed (§4) is left out, because it
needs a summon-on-freed in the Core. The rift frames stay cut (§9).

**Review round (27 Dec 2026).** An independent Opus review (code 6, design 6.5, art 7.5, floor 7)
and agy's (art 4.5-6.5, design 5.5, boss 6, floor 5) found:

- **Fixed:**
  - the rig's ring died on its own box (it now leaves from the box's edge, and a test checks that
    the shots live);
  - the first ring came with almost no tell;
  - the tape could be drawn to the wrong colleague after a kill (it now keeps enemy ids);
  - a gust could carry the player out of a cleared room;
  - the test lab sat in the room farthest from the start (it is now the room nearest the boss,
    with its computers taken out);
  - a lone Synergy (they now come only as pairs);
  - the tape was a 1 px line (it is now a ribbon as wide as it hurts, with a second's grace);
  - vents could sit under furniture;
  - the Ethics Board's buff covered the whole room (140 units, 3 s every 6.5 s);
  - the Prototype's slam hit for a whole heart (it now does half);
  - B.U.D.D.Y. had a thin phase 1 (citations added) and a phase 3 that came too late (now below
    33 %, no feint), and is now 160 hit points at 1.4 in the lab (Opus round 2: at 0.9 it was worth about three colleagues);
  - two text slips (the Dutch backronym, the doubled "Demo Day");
  - the ∞ glyph (now 999+).
- **Sent back to the art pass:** the stage-3 contrast on the violet floor, a cracked screen that
  reads, more body in B.U.D.D.Y.'s poses, the Researcher's flask, and the Synergy's two tells.
- **Open:**
  - B.U.D.D.Y.'s three shot patterns still share row set A;
  - the lab journal shows one page per visit;
  - balance needs a bot measurement at floor 15.

## 14. Phase 3 built (27 Dec 2026): polish, and Nyarlathotep

**Polish of the R&D floor** (the coordinator's list after the phase 2 preview):

- **B.U.D.D.Y. 2.0's hit points, measured.** The balance probe (`tools/balance_probe.gd`, which now
  counts a band's fixed champion room as `lab`) played the bot with Mike's kit and every pedestal
  taken, in god mode, through floors 1-15 on four seeds:

  | Room on floor 15 | Time (bot) |
  |---|---|
  | The test lab at 1.4 | 32-86 s (median about 68 s) |
  | Nyarlathotep | 43-143 s |
  | Ordinary room | 10-46 s |
  | Floor 14's boss, for comparison | 63-112 s |

  The lab goes to 1.15, about half the boss. Bot times are long next to a human's: the
  comparison counts, not the seconds.
- **Every attack its own tell.** Two optional move sets were added (D, rows 13-14; E, rows 15-16:
  `EnemyAnim`). B.U.D.D.Y. now has five drawn wind-ups:

  | Attack | Set | Tell |
  |---|---|---|
  | prompts | A | the screen pushes out |
  | print | B | swell, and the receipt pours out |
  | rush | C | the casters lock |
  | spinner | D | one big loading ring |
  | citations | E | the sources scroll |
- **De Synergie:** a red tape dispenser as its prop, and a light lavender half that stands out on
  the violet floor.
- **The Researcher:** her flask and its projectile are acid green.
- **The vents:** while they rattle, chevrons point the way they will blow; while they gust, wind
  streaks race along the strip.
- **The ticker:** it goes under a mid-boss's bar too, so a certificate no longer covers
  B.U.D.D.Y.'s name.

**Nyarlathotep** (§6.2), the boss of floor 15 in place of the CTO:

- **Five looks, one per phase** (`anim.phase_sheets`, a list now): Lean, Self-Managing Teams,
  Radical Candour, Digital Transformation, and unmasked. Each mask has two attacks of its own.
- **Every swap is told and untouchable.** He makes a keynote bow (the roar), sinks into his
  shadow and crawls under the carpet (a new attack kind, `burrow`) to the stage spot farthest
  from where he sank. Nothing reaches him under the carpet, and the bulge does not hurt. He rises
  with the next mask's opening move (a phase's `first` plus its combo), and the ticker shows the
  mask's name.
- **Self-Managing Teams:** he calls two volunteers and takes half damage while one stands (a
  phase's `guard`).
- **Unmasked:** the bulge follows the player, stops and swells for 0.7 s, then erupts where it
  stopped, as a slam and a ring of crescents. Stepping off the swelling bulge dodges it.
- **The audience:** in his boss room the seated audience along the bottom wall turns its heads
  after him, also while he is under the carpet.
- **His drop: The Thousandth Mask.** It stands on its own pedestal (an enemy's `drop`), so it can
  be taken together with a weapon. It has four faces as stat blocks (`rotate`); each floor counts
  one, picked by the seed and the floor, with no RNG draw.
- Text (NL and EN), sounds (a slide clicker and muffled applause; the crawl as a rug dragged),
  and tests in `tests/unit/test_nyarlathotep.gd`.

**Review round (27 Dec 2026).** Independent Opus review: code 7, boss design 7, art 7, polish 8,
floor 7. agy: Nyarlathotep art 5.5, boss design 5.5, audience/arena 3.5, polish 5.0, floor 5.5.

- **Fixed:**
  - The sink plays at the start of the crawl, and a plain rise no longer replays it.
  - The new mask appears after the crawl, not during the bow (the look follows the phase he rose
    with).
  - The eruption's reach shows as a ripple ring in the carpet while the bulge swells, and the
    bulge gets a light ring.
  - The guard shows: gold lines from the volunteers and a ring round him. The volunteers are freed
    at the next mask swap.
  - A patterned boss's bar has a notch at every phase.
  - A combo move after the crawl still checks its reach.
  - `rotate` picks with `RngStreams.stream_seed` (the engine's hash may change between versions).
  - No audience seat inside the furniture, and the audience stays once he is freed.
  - The flask shot is pink again, with green inside (every enemy shot is pink).
  - The dodge test checks hit points only.
- **Open** (design §6.2 not yet built):
  - the AV-rack pillars and the projector screen;
  - in Self-Managing Teams he still attacks, and there is no Weekend rally;
  - the chevron spiral does not reverse;
  - the "something true about your run" line;
  - The Thousandth Mask's faces are stat blocks, not four mechanics;
  - a stage lip that keeps the audience strip clear of the arena;
  - the boss bar's mask icon;
  - B.U.D.D.Y.'s shots still come out over its screen.

## 15. Improvement round on Nyarlathotep (27 Dec 2026)

The coordinator's list after the phase 3 preview, from the open points of §14:

- **The town hall** (an enemy's `arena`, `CoreSim._apply_arena`):
  - the boss room's furniture is taken out (the lore terminal stays);
  - two AV-rack pillars block shots, as cover between the stage and the floor;
  - a stage lip along the bottom wall blocks walking but not shots, with a gap at a bottom door,
    so the seated audience has its own strip;
  - a projector screen on the back wall shows the current mask's emblem;
  - floors 1-14 are untouched, because only a boss with `arena` changes its room.
- **Self-Managing Teams as designed:**
  - he calls the two volunteers, then only facilitates: he raises the talking stick and gives them
    Weekend (`nyarl_rally`), and they do the attacking;
  - he takes half damage while one stands (the guard);
  - the Venn ring is gone from his own moves.
- **The reversing spiral:** a shot's `reverse` turns the volleys back half way (Radical Candour,
  six volleys).
- **B.U.D.D.Y.'s shots** leave low on the kiosk (a shot's `origin`), not over its screen.
- **Art:**
  - the suit has a lilac rim light and is a value lighter against the violet floor;
  - the masks are bigger and distinct at game scale;
  - the stick and mic stand are thicker;
  - there is no starfield before the unmasked phase;
  - the Team mask's second set is the rally.

**Rescore (27 Dec 2026).**

| Area | Opus | agy (was) |
|---|---|---|
| Code quality and safety | 7 | – |
| Boss design | 7 | 6.5 (5.5) |
| Art | 7.5 | 6.5 (5.5) |
| Arena/audience | 6 | 4.5 (3.5) |
| Floor identity and fun | 7 | 6.0 (5.5) |
| R&D polish | 7 | 5.5 (5.0) |

Fixed after the rescore:
- the arena's fixtures (`RoomLayout.fixture_from`) are no longer drawn as wall desks: a stray desk had covered the middle audience seat, and copiers stood under the racks;
- the lip is drawn in exact tiles, clipped at the wall and at a door's gap;
- the pillars' collision matches the racks more closely;
- the projector keeps its last slide and resets on a new run.

Open:
- agy wants stage lighting that changes per phase, an audience that reacts (rallying, panicking at the unmasking, cheering at the end) and an unmasked form that breaks the silhouette;
- Opus wants pressure in Self-Managing Teams once the volunteers are down, and more or smaller pillars.

## 16. Arena pass 2 (27 Dec 2026)

The coordinator's list after the rescore of §15:

1. **The unmasked phase with the Digital visor** had two causes:
   - **A stun could cancel the mask swap.** A stun or a status during the crawl's windup broke the crawl off, and the old mask stayed until the next burrow. A phase's opening move (`first`) can no longer be broken off (`CoreSim._is_phase_first`), and a test covers it.
   - **The swap was out of step.** The projector and the light changed at the bow, the sprite only after the crawl. Now the projector follows the mask he shows, and the unmasking phase has `reveal`: the mask comes off as he bows.
2. **Stage lights:**
   - a pool on each of his three stage spots and one following him, in the colour of his mask (`props/stage-light.png`, dithered);
   - they flicker while he bows into a new phase;
   - unmasked, the hall goes dark round them;
   - after the fight, plain white light.
3. **An audience that reacts** (`props/audience-react.png`, frame swaps):
   - every other seat raises a hand while he rallies or opens the floor;
   - they panic once he unmasks;
   - after the fight two in three cheer and the rest have fled (an empty seat).
4. **The back wall:** a stage curtain (`props/hall-curtain.png`) instead of the office. The back-wall furniture and the corner plants are gone. The floating papers, plants and staplers are the floor's drifting debris, kept on purpose. The entrance door and the lore terminal stay.
5. **Pixel telegraphs** (`game/pixel_draw.gd`): rings are midpoint circles on whole pixels, and danger areas are a checkerboard dither. This covers:
   - the slam, rally, summon and bounce tells (every floor);
   - the crawl's bulge rings and the eruption's reach;
   - the Teams guard ring.
6. **Pressure in Teams:**
   - the rally `needs` a volunteer standing;
   - once none stands he opens the floor for questions (`nyarl_qa`, shot form `audience`): five chat bubbles from the seats along the bottom wall, each aimed at the player. He still only facilitates.
7. **The unmasked silhouette:** a starfield mantle (`props/nyarl-mantle.png`, 4 frames) spreads behind him like torn wings, so his outline is no longer a man in a suit.

Also: the unused `nyarl_venn` attack and its shot look are removed.

**Rescore (27 Dec 2026, PR #139 head 44c304f).**

| Area | Opus (was) | agy (was) |
|---|---|---|
| Code quality and safety | 6.5 (7) | – |
| Boss design | 7.5 (7) | 7.5 (6.5) |
| Art | 8 (7.5) | 7.5 (6.5) |
| Arena/audience | 7 (6) | 6.5 (4.5) |
| Floor identity and fun | 7.5 (7) | 7.5 (6.0) |
| Polish | 7 (7) | 6.0 (5.5) |

Fixed after the rescore:
- **PixelDraw:** scanline annulus runs (no pinholes on the diagonals, no quadratic build), cached per radius.
- **The tentacle lash** no longer cancels the crawl either.
- **The Q&A:**
  - its seats are fixed along the lip, where the seats are drawn;
  - no question is born within 48 units of the player;
  - the windup marks every seat that will ask, instead of a lane from the boss.
- **The hall:**
  - when you come back after the fight, the empty seats stay, without a fresh cheer;
  - only the pools flicker at the bow, not the whole hall;
  - the unmasked hall is darker and the pools brighter;
  - the cheer is arms up and then a wave;
  - the eruption's danger dither is brighter.
- **Boss bar:** a dark backing under the boss name, so the curtain studs don't run into its letters.
- **Removed:** the orphaned `e-venn.png`.

Open:
- speech bubbles and toasts over the playfield (all floors);
- the AV racks hiding him when he stands behind one;
- more of the audience row on screen (it is cut at the bottom wall);
- the pillars' count and size.

## 17. Phase 4 built (27 Dec 2026): the Hold Queue, Azathoth and the ending

First, for every floor: speech bubbles step away from the player (else drop below their speaker, else are drawn see-through); the bottom-left plate moves off the player; every remaining full ring is drawn on whole pixels (PR #140).

### Floor 16, the Hold Queue (`floors.json` band `queue`)

- **Look:** the void past the portal (`room/queue/`): a nebula back wall with a held line, a worn carpet over the void, fragments of earlier floors floating beyond its edges. No office furniture (`decor` false).
- **Sign:** "You are number N" on every room's sign: `FloorMap.rooms_to_boss`, a breadth-first count; "You are next" at 1. The hall itself has no sign (the boss bar is there).
- **Music:** our own hold-music loop (`hold_queue`) gets louder as N goes down: -12 dB far away, full at 1 (`game/music.gd` `set_extra`).
- **Three parties:** the waves mix the Platform (developers, programmers, prototypes), the Greats (the deep ones, marketeers, influencers) and the Outer (researchers, the ethics board, consultants). The band's own `rivals` make them shove and fight each other; floors 1-15 keep their own rivals (`CoreSim._is_rival`).
- **Canteen:** the host is a piper on his break (`host` piper).

### Azathoth, Rack 0 (`boss_azathoth`)

- **Blind** (`blind`): it aims only at `CoreSim.heard_pos`.
  - That spot updates on every shot or swing (`_noise`), unless the player stands in a piper's pool (`pool`), where the hold music drowns it.
  - After 6 s of quiet it finds you ("Are you still there?").
  - Its closing rings close round the heard spot.
  - The game marks the heard spot with a pixel ripple.
- **The pipers** (`de_piper`, arena `guards`): four in the corners.
  - Each has a pool of light and fires slow note puffs.
  - Each piper still playing takes an eighth off Azathoth's damage, half with all four (`pattern.guard_by`, `guard_each`).
  - Its own blind shots hurt them (`hit_by_boss`), so it can be baited.
  - Each silenced piper takes a stem out of the hold music (four stems in step, `music.gd` `stems_on`).
- **The dashboard tiles** (arena `tiles`): four KPI tiles orbit it and stop shots both ways, and shove the player out (no shelter). They speed up per phase (`tiles_speed`).
- **Phases:**
  - *Estimated wait*: diamonds at the heard spot, the snore's packet ring.
  - *Your call is important to us* (70 %): the callers on hold come first, then equaliser walls.
  - *All our agents are busy* (40 %): B.U.D.D.Y. 2.0 clamps on (the clamped sheet, its auto-piper, whose chime gives your spot away), then the cable whip with a Toxic patch at the heard spot, and the closing ring.
  - Each phase is named on the ticker (`phase_ticker`).
- **The finale** (`finale`): freed, it leaves the power switch.
  - Hold use for 3 s in reach; the progress stays if you step off. Two auto-pipers harass you meanwhile. The hall's doors stay shut until it is off; in overtime the hall comes back without the finale.
  - Then black and silence for 3 s, "On?", and after 10 s the intercom asks the game's title.
  - Use turns it on: END_Q3_0..3, the credits (the title screen's roles), then "Monday, 09:00. Ticket #1".
- **The Power Button** (`b_power_button`): an active item that turns everything off and on again once per floor (a shockwave without damage that clears every shot). It is unlocked by the achievement *Off and On Again* (counter `q3_done`).

**Balance** (the bot, god mode, kit build, the same three seeds):

| | Nyarlathotep (floor 15) | Azathoth (floor 16) |
|---|---|---|
| Fight times | 171, 93, 306 s | 214, 149, 847 s at hp 120 (280, 210, 867 s at hp 170) |

Lowering the hit points barely moved the slowest seed: the bot camps in a pool and the tiles eat its shots. After the review fixes (the guard per piper, the tiles shove the player out, one tile fewer, the callers every 14 s), the same seeds took **193, 138 and 504 s**, about 1.1 to 1.7 times Nyarlathotep's.

**Rescore at f2c83c1:**

| Area | Opus | agy |
|---|---|---|
| Code | 7.5 | – |
| Boss design | 6.5 | 5 |
| Art | 7 | 4 |
| Floor 16 | 6.5 | 4 |
| Finale/ending | 7.5 | 4 |
| Polish | 6 | 3 |

Fixed after the rescore:
- the boss-down banner says the switch is there, not "take the stairs";
- the switch sits below the rack;
- no options and no hitbox marker in the dark;
- Rack 0 and the pipers keep their own colours (`untinted`; agy: the band's wash made the beige rack lavender);
- the queue sign moved clear of the ticker.

Open:
- agy wants the mock's dark raised-floor server hall instead of the carpet;
- the HUD, pedestals and stairs hidden during the ending;
- directional volleys rather than rings, so baiting by sound matters more;
- faction colours;
- the beam's noise and the stems' crossfade.

## 18. Improvement round on phase 4 (27 Dec 2026)

The coordinator's list after the phase 4 rescores:

1. **The Centre's own floor:** an arena's `base` (a room base for the boss room, `room_view.gd` `_arena_base`). Rack 0's hall is a dark raised computer floor (`room/queue/hall.png`):
   - perforated tiles, violet light through the seams;
   - cables running to the walls;
   - lighter spots for the pipers;
   - a dimmed back wall with dead status lights.
2. **The ending as a cinematic:** while the quarter 3 ending and the credits roll, the HUD, the pedestals, the way up and the drops are hidden (`hud.cinematic`, `object_layer.set_cinematic`); only the lines show.
3. **Aimed volleys:** the snore is now three short volleys of packets at the heard spot instead of a ring round the rack, so moving after a shot matters.
4. **Colours per party** (band `type_tints`): the Platform cold cyan, the Greats sea green, the Outer violet, on floor 16 only.
5. **The beam is heard:** a beam makes noise every 0.25 s.
6. **Crossfades:** the stems fade in while the room's loop fades out, and back, over 0.6 s.
7. **Touch:** each tap on USE adds a third of the hold, so three taps switch it off, quick or slow. The prompt says so on touch.

The queue sign now draws over the ticker (a champion banner had covered it).

**Not judged by ear:** the hold music and its four stems have only been checked by numbers (loudness, sync, that the stems sum to the mix). A 55 s mp3 for listening (the queue loop rising, then the four stems dropping one by one) is in `~/.local/state/experiments/roguelite-lore4/roguelite-hold-music.mp3`.

## 19. Round 3 on phase 4 (27 Dec 2026)

The open points of §18's rescores:

- **Sign and banner:** the queue sign waits while a ticker plate (a banner, a title card, a toast) is on screen; they never overlap.
- **The cinematic:**
  - in the dark and in the ending, the touch buttons, the drifting junk and the familiars are hidden (the touch buttons come back for "On?");
  - toasts and the achievement plate wait until after the credits;
  - Rack 0 stays in its hall, switched off and dark (`object_layer._husk`), also during the ending.
- **The hall:** no drifting office junk (`arena.still`).
- **Party colours that read apart:** cyan, amber and violet, through `PartyTint` on every path: the walk, the anim sheets, the held props and the freed colleague's frames.
- **The heard spot:** a pixel reticle on the floor (an ink-edged ring with four ticks and a dot, breathing), with a double ripple each time it hears you.
- **The crossfade bump:** a quick way back into the hall fades the loop out from where it was; the first loop after the stems fades in from silence.
- **Behaviour tests** (`tests/unit/test_phase4_view.gd`): the party colours differ in hue; the stems and the loop fade (no hard cut); the snore's packets fly at the heard spot; the beam gives the player away.
- **Balance re-measured** (the bot, the same seeds, after the aimed volleys, the beam's noise and the guard per piper): Azathoth **115, 138, 390 s** against Nyarlathotep's 171, 93, 306 s, about 0.7 to 1.5 times.

## 20. Round 4 on phase 4 (27 Dec 2026)

**Bugs from §19's rescore**
- The freed colleagues' animations are cleared at the power-off (they stepped only with the sim, so one stood frozen in the dark and the ending).
- The husk waits until Rack 0's own freed animation is over (no two Racks), and stands on main.gd's FEET line (it sat 14 px high).
- A dropped prop takes the party colour.
- The reticle sits at the player's feet with even ticks.
- The colour test measures the colour you see: each party's corrupted sprites times their tint under the band's real wash.

**Queue architecture** (rooms.json templates with `band` queue, named by the band's `room_templates`; every other band draws from the templates without a `band`, the same list as before)
- `wachtrij_lanes` and `wachtkamer`:
  - belt barriers on chrome stanchions as lanes: they block walking, not shots;
  - rows of waiting chairs as cover;
  - a take-a-number dispenser.
- No desks along the walls (`desks` [0, 0]) and no computers (`screens` [0, 0]) on floor 16.
- A "now serving" board on the back wall ties the queue to the number: "Now serving: 99 - N" over "You are number N".

**Parties that read** (measured on the corrupted sprites):
- the Platform: developers, programmers, account managers, in cyan;
- the Greats: customers, engagement farmers, ambassadors, in amber (no green Dagon);
- the Outer: researchers, printers, influencers, in violet.

**Bounds**
- The queue bases' carpet runs up to the back wall's foot (no starry strip where colleagues seemed to stand in space).
- The band's `space` (1.35) widens the colleagues' personal space so the crowd keeps apart.
- The board hangs in the cleared top-left corner.

## 21. Round 5 on phase 4, the last before Mark's playtest (27 Dec 2026)

- **The real floor 16 everywhere:** the band-only templates now reach every test, probe and fuzzer caller (`band_templates`). A test checks that each band template id exists.
- **The queue as a lane:**
  - `wachtrij_slinger`: three belt rows whose gaps alternate, so the lane winds up to a service counter by the back wall, with the dispenser beside it; chairs on the other side.
  - `wachtkamer_balie`: a two-row switchback to the counter, and chairs.
  - The belts' obstacle now covers their drawn depth, so colleagues stop at them instead of standing in them.
  - A band `wall_space` (40) keeps walking colleagues off the walls, so the crowd no longer pins the player at the side they came in.
- **A waiting room's floor:** light vinyl tiles in a checker with a border band, wall to wall, with no void inside the walls (shots end at the wall).
- **Amber that reads:** the full party colour (`PartyTint` weight 1.0), a stronger amber, and the Greats twice as often in the mix. The measured saturation of the amber on their sprites is at least 0.45.
- **Staging:**
  - the board sits clear of the HUD's status icons;
  - the ending's lines sit in the lower third, clear of the rack;
  - the green status lamp is 4 px with a glow.

## 22. Azathoth, the idiot god: a lore check and the redesign (27 Dec 2026)

Mark (mail, 27 Dec 2026, 10:46): "Azathoth moet een cosmic horror zijn, geen mainframe. Het kan het mainframe overgenomen hebben in zijn slaap, maar check lore accuracy. Azathoth is the idiot god."

### What the canon says

These are Lovecraft's own texts, all public domain (he died in 1937), read at hplovecraft.com. The quotes are verbatim.

- **The Dream-Quest of Unknown Kadath** (the warning in the cavern of flame, early in the text):
  - "that last amorphous blight of nethermost confusion which blasphemes and bubbles at the centre of all infinity";
  - "the boundless daemon-sultan Azathoth, whose name no lips dare speak aloud";
  - "amidst the muffled, maddening beating of vile drums and the thin, monotonous whine of accursed flutes";
  - "to which detestable pounding and piping dance slowly, awkwardly, and absurdly the gigantic ultimate gods";
  - "the blind, voiceless, tenebrous, mindless Other Gods whose soul and messenger is the crawling chaos Nyarlathotep".
  - Later, the merchants' galley: "the ultimate nighted throne of the daemon Azathoth in the formless central void".
- **The Haunter of the Dark** (Blake's delirium, the night of 30 July): "the blind idiot god Azathoth, Lord of All Things, encircled by his flopping horde of mindless and amorphous dancers, and lulled by the thin monotonous piping of a daemoniac flute held in nameless paws". Here Nyarlathotep is called an "avatar", not a messenger.
- **The Dreams in the Witch House:**
  - "the throne of Chaos where the thin flutes pipe mindlessly";
  - "the mindless entity Azathoth, which rules all time and space from a curiously environed black throne at the centre of Chaos";
  - "that ultimate void of Chaos wherein reigns the mindless daemon-sultan Azathoth".
  - Nyarlathotep is "the deputy or messenger of hidden and terrible powers".
- **Fungi from Yuggoth, XXII "Azathoth":**
  - "Here the vast Lord of All in darkness muttered";
  - "They danced insanely to the high, thin whining / Of a cracked flute clutched in a monstrous paw";
  - the daemon: "I am His Messenger" (the body of the sonnet names neither god).
- **"Azathoth" (the 1922 fragment)** uses the name only as its title. Its prose describes a dreamer, not the god.
- **"Nuclear chaos"** is not in these five texts. As far as I know, the phrase is in The Whisperer in Darkness; I did not check that text this round.

### What follows for the game

- **Kept, because it is canon:**
  - Azathoth is blind and mindless, so the hunt by sound stays: he cannot see you, he only hears.
  - The thin, monotonous piping lulls him ("lulled by the thin monotonous piping", The Haunter of the Dark): the four pipers stay, as the hold music that lulls him.
  - The mindless dancers circle him.
  - Nyarlathotep, the boss of floor 15, comes before him. In the Dream-Quest he is "soul and messenger" of the Other Gods; only the Fungi sonnet's daemon says "I am His Messenger", and that sonnet's body names neither god. So "Azathoth's messenger" is a fair reading, not a quote.
- **Our own conceit, not canon:** no text calls Azathoth asleep or waking. He is "lulled", he "gnaws hungrily", "in darkness muttered". "Asleep in the rack" and "sleeps again" are the game's reading of "lulled", on Mark's word ("in zijn slaap").
- **Changed:**
  - Azathoth is the god, not the machine. Asleep, he has seeped into Rack 0, the oldest thing in the building; the rack is only his vessel.
  - **Phase 1:** the possessed mainframe.
  - **Phase 2 (70 %):** the rack bursts, and the formless, bubbling, blind mass pours out behind it, far too big for the hall. The orbiting tiles turn into his amorphous dancers.
  - **Phase 3 (40 %):** B.U.D.D.Y. 2.0 clamps onto the mass to "migrate" him, as before.
- **The ending, in canon terms:**
  - The power switch cuts the vessel. In the dark, he drains back out of the building, beyond the queue.
  - When you turn it on again, the hold music starts again: the piping that lulls him. Far beyond the queue, the blind god stops bubbling and sleeps.
  - The joke stays: the hold music is load-bearing.
- **Not used:**
  - any later or modern design of him;
  - drums as a mechanic: they are only in the Dream-Quest's scene, and the hold music's beat stem already carries them.

### Built

- **Phase 1:** the possessed rack. A faint violet seep leaks at its seams, and a slow bubble rises behind the smoked glass.
- **Phase 2 (70 %):** the rack bursts.
  - A crack splits it, the front is torn open, the reels hang loose, and a blind, starry, bubbling mass spills out over the plinth. It does every move itself.
  - Behind it, the god: a formless heap of void with stars, bubbles, short pseudopods and pale blind bulges, far too big for the hall (`props/azathoth-mass.png`). It grows out of the rack over a second, with a puff of starry void at the burst.
  - The orbiting tiles become his mindless amorphous dancers.
  - The ticker: "Your call has been picked up. By something very big."
- **Phase 3 (40 %):** B.U.D.D.Y. 2.0's teal clamps and cables on the mass ("Migrating core to the cloud: 2 %").
- **The sheets now change at the roar.** Only a boss whose phase opens with a crawl (Nyarlathotep) waits for it. Until now Rack 0 kept its first sheet all fight, and so did B.U.D.D.Y. 2.0, whose cracked screen now shows at 50 % as it was drawn to.
- **Lines (NL and EN):**
  - the bestiary (the blind idiot god asleep in his vessel);
  - the switch's banner ("the thing from the rack sinks back");
  - the ending: the hold music starts again, and "far beyond the queue, something vast and blind stops bubbling. It sleeps again."; the last line is "Leave the music on.";
  - one intercom bark ("The pipers play. He sleeps. Keep it that way.").
- **Balance** (the bot, the same seeds): Azathoth **112, 163, 600 s** against Nyarlathotep's 171, 93, 306 s. The slow seed went from 390 to 600 s (36,006 ticks: a real kill, not a cap). The boss's attacks are unchanged; the probe now builds floor 16's real rooms on the way.

## 23. Azathoth, round 2: not a mainframe (27 Dec 2026)

Mark's point was "not a mainframe", and the rack still dominated. This round:

- **Phase 2 (70 %):** the rack shatters. Only a jagged lower shell and a few floating shards are left. The near-black, writhing mass is more than 70 % of the figure: no pale bulges, its blindness only dim sealed folds.
- **Phase 3 (40 %):** the mass has swallowed the shards; only a corner of the plinth shows. Bold teal clamps (3 px, light-edged) and cables mark B.U.D.D.Y. 2.0's attempt.
- **The mass behind him** is darker, with a writhing outline and fewer stars. While the switch waits he lingers behind his vessel. When the power is cut, he drains back into it (`props/azathoth-drain.png`, 1.2 s) before the dark.
- **The ending:** the rack stands again, visibly scarred (`props/azathoth-husk.png`: a sealed crack with staples, scorch marks, residue in the seams), and lit.
- **Dancers:** amorphous flopping void shapes with a dim violet rim, no outline or eyes. Their colliders (`arena.tiles.dancer_w/h`, 20x18) match the drawn bodies.
- **Voiceless** (an enemy's `voiceless`): his intercom lines come over the intercom plate, not as bubbles on his body.
- **Title:** "AZATHOTH, 'The Blind Idiot God'". "Your call is important to us" is the floor's own intercom line.
- **Readability:**
  - the pipers' lullaby to him is a dotted lilac line, the attack lanes keep the alert colour;
  - the heard spot is a bigger white reticle on an ink edge;
  - toasts wait until the boss fight is over, except the fight's own phase names.
- **No shimmer:** the mass fades in at full size instead of scaling.
- **Balance** (the bot, the same seeds), after the hit points went down to 85 and the pipers take a tenth each, down to 0.6: Azathoth **105, 89, 407 s** against Nyarlathotep's 171, 93, 306 s, at most 1.33 times.

Fixed after the review of this round:
- **The drain:** it starts on the power-off frame itself; before, it never showed.
- **Toasts:** only the certificates wait until a boss fight is over, in their own slot. Everything else (a death line, the boss-down hint, item feedback) shows as before.
- **The intercom:** his lines never cover a panel that is already up.
- **The drain:** it plays in the cinematic. The HUD, the rewards, the way up and the achievement plate stay hidden from the power-off frame until after the ending.

## 24. Azathoth, round 3: bigger, more eldritch, a bigger hall (27 Dec 2026)

Mark (mail, 27 Dec, 15:48): "Beter, maar mag groter en meer eldritch. Azathoth verwacht ik half
scherm grootte. Misschien de kamer groter, en de grootte van 1 normale kamer."

- **A bigger hall, 1440 x 668 world units** (1.5 times a normal room's width, 1.24 times its depth;
  the boss's arena `size`), with a camera that follows the player.
  - **Why this shape:** it fits the engine best. The room's measures became the room's own
    (`RoomLayout.resize`: walls, doors, start, shot and nav grids), so every rule of the Core works
    unchanged in a bigger room; ordinary rooms keep the constants, and floors 1-15 are unchanged.
  - **Why wider than deep:** the god sits against the back wall. A hall twice as deep would leave
    him off screen whenever the player is near the front. Here the camera moves at most 64 px up
    and down, so most of him is always in view, and 240 px from side to side.
  - **The camera** (`game/main.gd` `_update_cam`, arena `camera`): it follows the player, pulled
    half way to his centre so he stays in view. It is eased, moves on whole pixels, stops at the
    walls, and the HUD stays put. An ordinary room has no camera.
  - **The floor:** `room/queue/hall-big.png`, the old hall widened by whole floor tiles
    (`art/queue-room/hall_big.py`).
- **Azathoth at his own size:** about half the screen (300 x 176 px of body), his pseudopods reaching
  as far as a normal room. He is drawn per pixel by `game/god.gdshader` (`game/god_view.gd`, the
  boss's `god` data), snapped to a small palette with a Bayer dither, so it stays pixel art:
  - **writhing pseudopods:** eight tapering limbs from his flanks, each a travelling wave, reaching
    out and back;
  - **a bubbling surface:** bubbles swell and pop all over him, and lumps on his outline swell and
    sink;
  - **blind voids, not eyes:** seven black, starry hollows with no pupils and no whites. They open
    when he wakes, close now and then, and their rims flare pale when he winds up a move;
  - **a chromatic edge:** a flickering fringe, violet on his right and cyan on his left;
  - **space bends near him** (`game/floor_warp.gdshader`, a material on the room view: no screen copy): the floor and his body shift by whole
    pixels in a band round his edge. Shots and characters are drawn after it and never bend.
- **The story in phases:**
  - **Phase 1:** he sleeps round Rack 0, a dark breathing bulk with his voids shut.
  - **Phase 2 (70 %):** the rack shatters, leaving only its shards (`anim/boss-azathoth-shards.png`,
    the awake sheet with the old small mass taken out, `art/v017/azathoth_shards.py`). He wakes
    over a second.
  - **Phase 3 (40 %):** B.U.D.D.Y. 2.0's clamps. There are three, uneven (big, narrow, small), and
    each is half swallowed: his mass laps over its inner jaw. Their cables run up to "the cloud".
    They no longer draw a rack's outline.
  - **Freed:** he lingers, limp, behind the switch, and drains back into the rack (shrinking down
    into it) when the power is cut.
- **His bulk is part of the hall:** it blocks walking (arena `body`) but never shots. Awake, he can
  be hit all over: a phase's `hurtbox` gives him a new, rounded-box hurtbox (`wide`, a Core
  feature: `EnemyPool.set_hurtbox`, `CoreSim._touches`). Asleep, only the rack can be hit.
- **His dancers** circle his whole body (`dancer_radius`, `dancer_squash`, `dancer_dy`). They are
  bigger (60 x 52 units) and clearer: filled bodies, lit from the upper left, with a pale rim on
  the lit side, an ink edge and one small drifting void. They flop as their lobes swell and sink.
  Behind him they pass dimmed.
- **The pipers** stand in the hall's four corners, on the floor's lighter spots.
- **No toasts in the dark:** none in the dark, the "On?" or the ending.
- **Balance** (the bot, the same seeds):
  - with his whole body hittable he fell in 63, 57 and 224 s;
  - at 130 hit points: 78, 87 and 362 s;
  - after every weapon hit his whole body (the fixes below), at 130: 122, 61 and 311 s;
  - **at 160 hit points (85 before): 145, 74 and 366 s** against Nyarlathotep's 171, 93 and 306 s,
    0.80 to 1.20 times his time on every seed.

Fixed after the reviews of this round:
- **Entering the hall:** a door behind his bulk no longer puts the player inside it. The player comes in at the hall's own start spot (arena `start`), in front of him.
- **Once he is freed, his bulk is gone** (`body` blocks walking only while he lives). The pedestals and the way out keep to the hall's middle line, moved down below him (arena `drops_dy`; `CoreSim._drop_shift`). In overtime the weapons are reachable again.
- **Every weapon now hits his whole body:** swings, the beam, blades and the lash (`_body_point`, `_body_reach`), not only shots and blasts. Other enemies are unchanged.
- **Art:**
  - The voids are ragged hollows with a dim rim (lilac when he winds up), with fewer stars: no white-rimmed "eyes".
  - The bubbles come in two sizes, on only some cells, lit on their upper side: no polka dots.
  - The dancers are more amorphous: four lobes and a ragged outline.
- **The rack while he lingers:** only its shards stand, and the boss's death row plays from his last phase's sheet. It is whole again only after he has drained back into it.
- **The camera** leans harder on him up and down (`pull_y`), so his top stays clear of the HUD unless the player is at the very front.
- **Off-screen pipers:** a small lilac arrow at the screen's edge points at each piper the camera does not show.

## 25. Art direction pass on quarter 3 (28 Dec 2026)

Reviewer scores on preview-lore4 sat around 7; the weakest were floor 16's art and identity (agy 6),
polish (agy 5-6) and phone readability (5-6). This round starts from an art spec and builds the
fixes with the most effect. It is view-only: no obstacle, wave, attack or number of the Core changed,
so floors 1-15, their seeds and the bot's balance are untouched.

### Art spec for quarter 3

**The screen is judged at 844 x 390.** A phone shows the 480 x 270 grid at about 1.44x (693 x 390
letterboxed), not at a whole multiple. A 1 px line survives that as a grey smear; 2 px with a dark
edge survives as a line.

**Value structure: three tiers, and a rule per room type.**

| Tier | What | Luma | Notes |
|---|---|---|---|
| Ground | floor, runner, wall | queue rooms 0.49-0.64; the hall 0.10-0.20 | low saturation (under 0.25), neighbouring tiles within 0.08 of each other |
| Figures | the player, colleagues, the god, props that block | queue rooms: mean under 0.40, ink-edged; the hall: a pale rim on a dark mass | saturated accents only here |
| Signals | enemy shots, tells, the heard reticle, HUD text | the brightest or the most saturated thing on screen | each on an ink edge or a plate |

- **Queue rooms are dark figures on a light floor.** Measured on the corrupted sprites times their
  party tint, a colleague's mean luma is about 0.3. So the floor stays light (mean 0.59) and may not
  go dark: a first try this round with a floor at 0.46 cut every party's luminance contrast from
  2.3-3.4 to 1.4-2.2, and was dropped.
- **The hall is a pale-rimmed dark mass on a dark floor.** The god is carried by his rim and fringe,
  never by his fill; anything laid on him (clamps, cables, shards) needs its own ink edge.
- **Nothing in the ground tier is warm.** Warm is the amber party and the counter's lamp.

**Palette: every hue has one job.**

| Hue | Job | Not used for |
|---|---|---|
| Pink / magenta | enemy shots | decoration, floor, props |
| White on ink | the heard reticle, the player's hitbox core | - |
| Dotted lilac | the pipers' lullaby, off-screen piper arrows | attack lanes |
| Cyan `#7FE3FF` | the Platform party | - |
| Teal and mint | B.U.D.D.Y. 2.0's hardware on the god (clamps, cables, packets) | the party tint |
| Amber `#FFB04A` | the Greats party; the counter's lamp and "wait here" line | floor tiles, walls |
| Violet `#D9A2FF` | the Outer party; the void, the god's fringe (right) | - |
| Navy / slate blue | queue furniture: belts, chairs, the runner's binding, the border band | figures |
| Cool lilac greys | the queue floor | - |

**Readability rules at 844 x 390.**

1. A line that matters in play is at least 2 px with a 1 px ink edge, or 3 px.
2. No figure's body runs under the HUD band (rows 0-17). What stands over a figure lower down (the
   boss bar, a ticker line) stands on its own ink plate.
3. Text over art stands on a plate; no text straight on the god.
4. The UI face sets no ligatures.
5. A room reads in one second: one focal object (the counter; the god), one path to it (the runner;
   the hall's cables), everything else quieter than both.
6. What does not step with the sim is not left on screen: an effect frozen by a cinematic is hidden.

### Built from the spec

**Floor 16: one lane to a counter**

- **The runner** (`room/queue-lane-slinger.png`, `room/queue-lane-balie.png`;
  `art/queue-room/lanes.py`): a 14 px grey-blue carpet runner with a navy binding that winds between
  the belt rows from the lane's mouth to the counter, with chevrons pointing the way, a hatched
  threshold at the mouth, and at the counter an amber "wait here" line in a pool of the lamp's light.
  The belts were three separate rows; with the runner under them they are one switchback with a
  destination.
  - It is a flat decal: a template's `floor` entries (`rooms.json`; `room_view.gd`
    `_draw_floor_decals`), mirrored with the room. The Core never reads `floor`, and no obstacle
    moved.
  - Its field is light (luma 0.50) and quiet (saturation 0.24, inside the ground tier) so a
    colleague standing on it still reads; the binding and the chevrons carry it.
  - It arrives: the last 20 px in front of the counter are a serving mat, edged in amber, in the
    pool of the lamp's light.
- **The floor loses its cream** (`art/queue-room/build.py`): both tiles are cool lilac greys
  (`#9EA2B6`, `#848EA8`), the same mean value as before.
  - Measured before the lift below (each party's corrupted sprites times its tint, against the floor's mean): the amber
    party's colour distance to the floor went from 0.30-0.35 to 0.39-0.44 (customer 0.30 to 0.39,
    engagement farmer 0.34 to 0.43, ambassador 0.35 to 0.44); its luminance contrast stayed
    (2.3-2.9).
  - The price: the cyan and violet parties are a little nearer to the floor in hue (0.12 to 0.08,
    0.20 to 0.14); their luminance contrast is unchanged (cyan 3.1-3.4, violet 2.2-2.8).

- **The amber party is lifted** (band `type_gain`, `PartyTint`): a tint only darkens, so the Greats'
  dark sprites came out olive brown. Their tint is now 1.15 times amber, on this floor only. It is
  kept small: at 1.3 a third of their pixels clipped and their luminance contrast with the floor
  fell by about a third (the final review of #149), against the spec's own rule. The silhouette
  shader reads a tint's size as a signal (a hit flash, a tell), so a gain must stay well under 2.
- **The chairs are slate** (`art/queue-room/props.py`): the teal seats sat next to the cyan party and
  the orange one next to the amber party.

**Azathoth on a phone**

- **His body stays on screen** (`god_view.gd` `squash_for`): when the camera is low (the player in
  the hall's front half) he is flattened from the top by what would run under the HUD band, by at
  most 24 px (a seventh of his 176 px), in even steps. His lower edge, where his bulk blocks
  walking, stays where it is; his voids follow. The Core's hurtbox does not follow: with the camera
  at the front, up to 24 px above his drawn top can still be hit.
- **Phase 3's cables** (`god.gdshader`): four px (a two px teal core in an ink edge, was two px of
  dark teal on a dark mass) with pale mint packets crawling up them: the migration to the cloud,
  seen.
- **"floor", not "noor"** (`hud.gd`, `pixel_ui.gd` `_pixel_font`): the UI face's ligatures are off.
  VT323 sets "fl" and "fi" as one narrow glyph each, which read as an n. This holds for every text
  in the game, on every floor.
- **The stray ring in the ending** (`main.gd`): the fight's effects are hidden from the power-off
  until the ending is over. The effects do not step while the room stands still, so a ring or a
  swing caught mid-air stayed for the whole ending.
- **The rack's green lamp blinks in the ending** (`object_layer.gd`): it ran on the sim's tick, which
  stands still there, so it was lit or dark for the whole ending by chance.

**The drain is a pull-in** (`god.gdshader` `pull`, `sink`; 2.0 s, was a 1.2 s shrink)

- At the power-off his mass streams into the rack: every direction is drawn in along its own line
  to the rack, some lagging as arms, the whole turning as it goes.
- Thin pale dashes fly inwards along the same lines, a brighter head leading.
- He stirs as he goes (his pseudopods reach out), and the floor's bend closes with him. His clock
  runs on the drain's own time: the sim stands still from the power-off.
- The whole rack stands from the power-off, dim, as the thing he is pulled into. A dashed ring
  closes from outside onto its edge; at four fifths of the way the last arm is in and the rack shows
  at full light for a moment (a snap); then the dark.

**For filming:** `--boss-hp=F` starts the room's boss at that share of its hit points and
`--boss-free=T` frees it after T ticks, so a late phase or the finale is one short capture.

**Tests** (`tests/unit/test_phase4_view.gd`): each queue template has its lane, on the walkable
floor, with no belt row or cover standing on it, a run of carpet between neighbouring rows and
carpet in front of the counter, and the room view draws it; both places that set a font up switch
the ligatures off and set "fl", "fi" and "ff" as two glyphs; the god's body is under the HUD band
with the camera at the hall's front, flattened by an even number of pixels and a seventh at most,
and his clock moves during the drain; the amber party's tint is lifted on this floor only.

### After the first review (PR #149)

An independent Opus review and agy scored the first version (Opus: code 7, boss 7.5, art 7.5,
floor 16 7, finale 7, polish 6.5, phone 7; agy: art 7, floor 16 7, finale 7, polish 6.5, phone 6).
Fixed from their findings:

- **The drain ran on a stopped clock** (Opus): the dashes did not fly and he did not writhe, because
  the shader's time was the sim's tick. It now adds the drain's own time.
- **The closing ring was hidden behind the rack** (Opus): it now starts 120 px out and lands on the
  rack's edge at the snap.
- **A stub of the last arm stuck out at the snap** (Opus): every arm is in by four fifths.
- **The rack popped in late** (agy): it stands from the power-off.
- **He was flattened for most of the fight** (Opus): the first version cleared the whole boss bar
  (up to 58 px, a third of him). Now at most 24 px, and only to keep his body under the HUD band.
- **A shiver while the camera moved** (Opus): his picture is redrawn at once when the flattening
  changes, and the flattening is even, so his lower edge stays on its row.
- **The amber party still read olive** (agy): the lift above.
- **The runner was the loudest shape in the room, the chairs were off-palette, the lane did not
  arrive** (Opus): the three changes above.
- **The lamp's blink followed the display's rate** (Opus): it is on the wall clock.

The final review (Opus on ed9f08d: no block; code 8, boss 8, art 7.5, floor 16 7.5, finale 8,
polish 7.5, phone 7; agy: art 7.5, floor 16 7.5, finale 7.5, polish 7, phone 6.5) brought the amber
gain down from 1.3 to 1.15, kept the lamp's pool on the runner (its dither past the edge read as
noise) and found the runner drawn 2 px off its template in that commit (a padding change in
`lanes.py` without the template's `at`); it is back in place, and a test now checks that each run
lies in the middle of its gap.

Open after this pass, for Mark:
- **Azathoth and the HUD at the hall's front.** The two reviewers disagree. agy wants his whole top
  clear of the boss bar, the slip and the speech plate; Opus wants his full size and found the
  first version (clear of the bar) cost him a third of his height. Built: the middle (24 px at most,
  his top edge behind the boss bar). A real fix is on the HUD's side: the boss bar at the bottom in
  this hall, or the intercom plate elsewhere.
- **The slinger's serving mat** is half under the top belt's rope.

Not done: the letter f of VT323 has a foot that some read as a pound sign (the face's own glyph);
the belts' rope still lies over the runner's edge; the player can be buried in a crowd of colleagues
at phone size (a draw-order question for every floor, not this pass).
