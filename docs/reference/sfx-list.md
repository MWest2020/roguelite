# Sound effects: old vs new (v0.15l)

Mark, 21 Dec 2026, on polish-3: "de SFX zijn echt major irritant. Ik wil geen pling alsof het een
flipperkast is. Het slaat nergens op. Lore-wise is het echt gewoon bizar."

Every gameplay sound is now office foley: low to mid, short, dry, not tonal. Written by
`tools/sfx/render.py --list`; the numbers are the check's (`tonality()`): **flat** is the spectral
flatness with the slope taken out (noise ~0.56, a bell ~0; the check wants at least 0.35),
**ring** the longest narrow peak above 300 Hz that stays put (at most 35 ms), **high** the
share of energy above 2.5 kHz (at most 6 %). v0.15h's files under this check (21 Dec 2026): 206 of 233 fail.

| # | File | Kind | Old character (v0.11-v0.15h) | New character (v0.15l) | flat | ring ms | high % |
|---|---|---|---|---|---|---|---|
| 1 | `de_klant-tell` | tell | indignant buzzer, vowel-like formant blip | two fists on the counter | 0.61 | 0 | 0.0 |
| 2 | `de_klant-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a fist's thud, dry | 0.56 | 0 | 0.0 |
| 3 | `de_klant-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.5 | 12 | 0.1 |
| 4 | `de_stagiair-tell` | tell | quick eager rising chirps | an eager pen clicked three times | 0.68 | 0 | 0.9 |
| 5 | `de_stagiair-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a pen click, dry | 0.58 | 0 | 0.2 |
| 6 | `de_stagiair-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.58 | 0 | 0.4 |
| 7 | `de_projectmanager-tell` | tell | calendar-reminder two-tone ping | two taps on the planning board, a binder snapped shut | 0.6 | 0 | 0.1 |
| 8 | `de_projectmanager-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a knock on the board, dry | 0.59 | 0 | 0.0 |
| 9 | `de_projectmanager-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.56 | 0 | 0.2 |
| 10 | `de_scrum_master-tell` | tell | egg-timer ticks and a ding | sticky notes slapped on the board, quicker and quicker | 0.57 | 0 | 1.0 |
| 11 | `de_scrum_master-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a sticky-note slap, dry | 0.61 | 0 | 0.4 |
| 12 | `de_scrum_master-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.58 | 0 | 0.4 |
| 13 | `de_printer-tell` | tell | mechanical whirr and paper feed | the printer whirrs up and feeds a sheet | 0.53 | 0 | 1.9 |
| 14 | `de_printer-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a whirr and a thud, dry | 0.57 | 0 | 0.0 |
| 15 | `de_printer-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.51 | 0 | 0.3 |
| 16 | `de_recruiter-tell` | tell | desk-phone ring bursts | a phone buzzing on the desk, twice | 0.6 | 0 | 0.1 |
| 17 | `de_recruiter-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a phone's short buzz on the desk, dry | 0.56 | 0 | 0.0 |
| 18 | `de_recruiter-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.57 | 0 | 0.1 |
| 19 | `de_influencer-tell` | tell | flash charge whine and camera shutter | tap tap on a phone screen, a shutter clack | 0.56 | 0 | 0.2 |
| 20 | `de_influencer-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a shutter clack, dry | 0.62 | 0 | 0.1 |
| 21 | `de_influencer-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 0 | 0.3 |
| 22 | `de_consultant-tell` | tell | cash register ka-ching | briefcase latches and a folder slapped down | 0.61 | 0 | 0.4 |
| 23 | `de_consultant-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a folder slap, dry | 0.58 | 0 | 0.1 |
| 24 | `de_consultant-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.56 | 0 | 0.2 |
| 25 | `de_melding-tell` | tell | tiny triple notification blip | a ticket printer's ticks and the stub torn | 0.58 | 0 | 4.3 |
| 26 | `de_melding-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a ticket-printer tick, dry | 0.55 | 0 | 0.1 |
| 27 | `de_melding-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 0 | 0.3 |
| 28 | `de_developer-tell` | tell | laptop start chime | a laptop fan, then the lid shut | 0.54 | 0 | 0.3 |
| 29 | `de_developer-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a laptop lid's thud, dry | 0.6 | 0 | 0.0 |
| 30 | `de_developer-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.53 | 0 | 0.3 |
| 31 | `de_accountmanager-tell` | tell | whoosh and a click | a sleeve's whoosh and a pen set down | 0.52 | 0 | 3.0 |
| 32 | `de_accountmanager-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a sleeve swish and a click, dry | 0.51 | 12 | 0.4 |
| 33 | `de_accountmanager-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.51 | 12 | 0.6 |
| 34 | `de_jurist-tell` | tell | three wooden gavel knocks | three dull gavel knocks | 0.54 | 0 | 0.0 |
| 35 | `de_jurist-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a gavel knock, dry | 0.64 | 0 | 0.0 |
| 36 | `de_jurist-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.55 | 0 | 0.1 |
| 37 | `de_moderator-tell` | tell | heavy hammer thud and a low tone | a heavy hammer on the desk over a rumble | 0.4 | 0 | 0.0 |
| 38 | `de_moderator-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a low hammer thud, dry | 0.57 | 0 | 0.0 |
| 39 | `de_moderator-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.54 | 0 | 0.1 |
| 40 | `de_marketeer-tell` | tell | short brass fanfare stab | a flip-chart page swung over and slapped flat | 0.5 | 0 | 0.9 |
| 41 | `de_marketeer-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a page slapped flat, dry | 0.56 | 0 | 0.2 |
| 42 | `de_marketeer-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.5 | 12 | 0.6 |
| 43 | `de_postbode-tell` | tell | bicycle-bell double ding | the mail slot's flap clacks, a parcel lands | 0.58 | 0 | 0.0 |
| 44 | `de_postbode-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a parcel flopping down, dry | 0.56 | 0 | 0.0 |
| 45 | `de_postbode-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.56 | 0 | 0.2 |
| 46 | `de_programmeur-tell` | tell | keyboard rattle and a return key | soft typing and the return key | 0.64 | 0 | 0.7 |
| 47 | `de_programmeur-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a key bottoming out, dry | 0.65 | 0 | 0.2 |
| 48 | `de_programmeur-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 0 | 0.3 |
| 49 | `de_loodgieter-tell` | tell | metal pipe clanks | a wrench on a pipe, two dull thunks | 0.61 | 0 | 0.0 |
| 50 | `de_loodgieter-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a dull pipe knock, dry | 0.63 | 0 | 0.0 |
| 51 | `de_loodgieter-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.56 | 0 | 0.1 |
| 52 | `boss_manager-tell` | tell | memo stamps and low brass | two memo stamps and a hand flat on the desk | 0.61 | 0 | 0.0 |
| 53 | `boss_manager-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a stamp, dry | 0.57 | 0 | 0.0 |
| 54 | `boss_manager-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.54 | 12 | 0.1 |
| 55 | `boss_hr-tell` | tell | form shuffle and a stern two-note | a form shuffle and two stern stamps | 0.54 | 0 | 1.2 |
| 56 | `boss_hr-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a form rustle and a thud, dry | 0.52 | 0 | 0.4 |
| 57 | `boss_hr-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 0 | 1.4 |
| 58 | `boss_kater-tell` | tell | tired falling synth drone | the blinds let down, a head on the desk | 0.57 | 0 | 0.0 |
| 59 | `boss_kater-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a soft flop, dry | 0.58 | 0 | 0.0 |
| 60 | `boss_kater-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.53 | 0 | 0.3 |
| 61 | `boss_ambitie-tell` | tell | rising square arpeggio | stapler clacks, faster and faster | 0.59 | 0 | 0.1 |
| 62 | `boss_ambitie-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a stapler clack, dry | 0.6 | 0 | 0.0 |
| 63 | `boss_ambitie-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 0 | 0.2 |
| 64 | `boss_klant-tell` | tell | service-bell dings, insistent | fists pounding the counter | 0.58 | 0 | 0.0 |
| 65 | `boss_klant-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a heavy fist, dry | 0.51 | 0 | 0.0 |
| 66 | `boss_klant-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 12 | 0.1 |
| 67 | `boss_printer-tell` | tell | big paper-jam grind and stamp | a big paper jam grinding, then the stamp | 0.53 | 0 | 0.2 |
| 68 | `boss_printer-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a grind and a thud, dry | 0.51 | 0 | 0.0 |
| 69 | `boss_printer-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.5 | 0 | 0.4 |
| 70 | `boss_ceo-tell` | tell | low gong swell | the leather chair creaks back, a hand slams the desk | 0.68 | 0 | 0.0 |
| 71 | `boss_ceo-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a deep desk thud, dry | 0.58 | 0 | 0.0 |
| 72 | `boss_ceo-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.53 | 12 | 0.5 |
| 73 | `boss_cfo-tell` | tell | coin cascade over a thud | the adding machine, a receipt torn, a thud | 0.58 | 0 | 0.5 |
| 74 | `boss_cfo-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | an adding-machine key and a thud, dry | 0.65 | 0 | 0.0 |
| 75 | `boss_cfo-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 0 | 0.5 |
| 76 | `boss_cto-tell` | tell | servo whine over a drone | server fans spinning up, two relays | 0.52 | 0 | 1.0 |
| 77 | `boss_cto-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a relay clack, dry | 0.63 | 0 | 0.0 |
| 78 | `boss_cto-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.49 | 0 | 0.5 |
| 79 | `boss_cthulhu-tell` | tell | deep detuned choir pad | the whole building groans | 0.65 | 0 | 0.0 |
| 80 | `boss_cthulhu-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a rumble and a thud, dry | 0.63 | 0 | 0.0 |
| 81 | `boss_cthulhu-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.54 | 12 | 0.1 |
| 82 | `great_meeting-tell` | tell | clock ticks over an endless drone | the wall clock ticking over the ventilation | 0.57 | 0 | 0.1 |
| 83 | `great_meeting-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a clock knock, dry | 0.59 | 0 | 0.1 |
| 84 | `great_meeting-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.51 | 0 | 0.2 |
| 85 | `great_deepsea-tell` | tell | sonar ping with echo and rumble | deep pipes swallowing over a rumble | 0.52 | 0 | 0.1 |
| 86 | `great_deepsea-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a deep gulp, dry | 0.52 | 0 | 0.0 |
| 87 | `great_deepsea-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.5 | 0 | 0.1 |
| 88 | `great_deadline-tell` | tell | accelerating ticks over a square drone | the clock's ticks speeding up over a rumble | 0.59 | 0 | 0.1 |
| 89 | `great_deadline-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a clock knock, dry | 0.57 | 0 | 0.1 |
| 90 | `great_deadline-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.52 | 0 | 0.2 |
| 91 | `de_zwam-tell` | tell | soft dry spore puffs | soft dry spore puffs | 0.52 | 0 | 4.3 |
| 92 | `de_zwam-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a spore puff, dry | 0.5 | 0 | 1.4 |
| 93 | `de_zwam-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.51 | 0 | 0.8 |
| 94 | `de_engagementboer-tell` | tell | notification pop pop | bubble wrap, pop pop | 0.67 | 0 | 0.3 |
| 95 | `de_engagementboer-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | one bubble-wrap pop, dry | 0.69 | 0 | 0.0 |
| 96 | `de_engagementboer-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.61 | 0 | 0.2 |
| 97 | `de_ambassadeur-tell` | tell | megaphone squawk with feedback | two thumps on a megaphone's mic and its fuzz | 0.52 | 12 | 0.3 |
| 98 | `de_ambassadeur-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a mic thump and fuzz, dry | 0.61 | 0 | 0.0 |
| 99 | `de_ambassadeur-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.5 | 0 | 0.1 |
| 100 | `de_ringlamp-tell` | tell | electric hum building to a zap | a fluorescent tube flickering on | 0.48 | 0 | 0.7 |
| 101 | `de_ringlamp-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a lamp switch click, dry | 0.63 | 0 | 0.1 |
| 102 | `de_ringlamp-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.53 | 12 | 0.3 |
| 103 | `boss_purpose-tell` | tell | cheery jingle that goes flat | a party popper and the confetti settling | 0.53 | 0 | 1.5 |
| 104 | `boss_purpose-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a popper pop and confetti, dry | 0.61 | 0 | 0.3 |
| 105 | `boss_purpose-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.55 | 0 | 0.3 |
| 106 | `de_dagon-tell` | tell | a low conch horn and rising bubbles | the water cooler, two deep gulps | 0.5 | 12 | 0.2 |
| 107 | `de_dagon-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a small gulp, dry | 0.47 | 0 | 0.0 |
| 108 | `de_dagon-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.53 | 0 | 0.2 |
| 109 | `boss_picket-tell` | tell | two drum beats and a megaphone call | two drum beats and a placard slapped on the floor | 0.62 | 0 | 0.0 |
| 110 | `boss_picket-hit` | hit | the type's timbre, short (pitch folded under 520 Hz) | a drum thud, dry | 0.59 | 0 | 0.0 |
| 111 | `boss_picket-death` | death | the type's timbre stutters into static, then a soft falling tone of relief | the type's sound stutters into static, then papers settle and something soft is set down | 0.5 | 12 | 0.1 |
| 112 | `de_klant-tell-dash` | move | indignant buzzer, vowel-like formant blip; then revs up (a saw) and whooshes | two fists on the counter; then a chair rolled across the floor | 0.53 | 0 | 0.9 |
| 113 | `de_klant-tell-shot` | move | indignant buzzer, vowel-like formant blip; then a breath drawn in and a low pff | two fists on the counter; then a breath drawn in and a low pff (unchanged) | 0.46 | 0 | 0.0 |
| 114 | `de_stagiair-tell-dash` | move | quick eager rising chirps; then revs up (a saw) and whooshes | an eager pen clicked three times; then a chair rolled across the floor | 0.55 | 12 | 1.8 |
| 115 | `de_projectmanager-tell-rally` | move | calendar-reminder two-tone ping; then a whistled rising triad | two taps on the planning board, a binder snapped shut; then three claps | 0.58 | 0 | 0.2 |
| 116 | `de_projectmanager-tell-shot` | move | calendar-reminder two-tone ping; then a breath drawn in and a low pff | two taps on the planning board, a binder snapped shut; then a breath drawn in and a low pff (unchanged) | 0.52 | 0 | 0.0 |
| 117 | `de_scrum_master-tell-slam` | move | egg-timer ticks and a ding; then drops over a low rumble and a thump | sticky notes slapped on the board, quicker and quicker; then drops over a low rumble and a thump (unchanged) | 0.57 | 0 | 0.1 |
| 118 | `de_scrum_master-tell-shot` | move | egg-timer ticks and a ding; then a breath drawn in and a low pff | sticky notes slapped on the board, quicker and quicker; then a breath drawn in and a low pff (unchanged) | 0.53 | 0 | 0.5 |
| 119 | `de_printer-tell-shot` | move | mechanical whirr and paper feed; then a breath drawn in and a low pff | the printer whirrs up and feeds a sheet; then a breath drawn in and a low pff (unchanged) | 0.54 | 0 | 0.7 |
| 120 | `de_printer-tell-ring` | move | mechanical whirr and paper feed; then warbles and sweeps a sine up | the printer whirrs up and feeds a sheet; then warbles and sweeps a band of air up | 0.52 | 0 | 2.6 |
| 121 | `de_recruiter-tell-summon` | move | desk-phone ring bursts; then two rising notes | a phone buzzing on the desk, twice; then two knocks on a door | 0.58 | 0 | 0.0 |
| 122 | `de_recruiter-tell-dash` | move | desk-phone ring bursts; then revs up (a saw) and whooshes | a phone buzzing on the desk, twice; then a chair rolled across the floor | 0.54 | 0 | 0.8 |
| 123 | `de_influencer-tell-shot` | move | flash charge whine and camera shutter; then a breath drawn in and a low pff | tap tap on a phone screen, a shutter clack; then a breath drawn in and a low pff (unchanged) | 0.52 | 0 | 0.0 |
| 124 | `de_influencer-tell-rally` | move | flash charge whine and camera shutter; then a whistled rising triad | tap tap on a phone screen, a shutter clack; then three claps | 0.57 | 0 | 0.5 |
| 125 | `de_consultant-tell-shot` | move | cash register ka-ching; then a breath drawn in and a low pff | briefcase latches and a folder slapped down; then a breath drawn in and a low pff (unchanged) | 0.46 | 0 | 0.1 |
| 126 | `de_consultant-tell-slam` | move | cash register ka-ching; then drops over a low rumble and a thump | briefcase latches and a folder slapped down; then drops over a low rumble and a thump (unchanged) | 0.57 | 0 | 0.0 |
| 127 | `de_melding-tell-dash` | move | tiny triple notification blip; then revs up (a saw) and whooshes | a ticket printer's ticks and the stub torn; then a chair rolled across the floor | 0.51 | 0 | 1.7 |
| 128 | `de_developer-tell-shot` | move | laptop start chime; then a breath drawn in and a low pff | a laptop fan, then the lid shut; then a breath drawn in and a low pff (unchanged) | 0.48 | 0 | 0.1 |
| 129 | `de_developer-tell-dash` | move | laptop start chime; then revs up (a saw) and whooshes | a laptop fan, then the lid shut; then a chair rolled across the floor | 0.53 | 0 | 1.2 |
| 130 | `de_accountmanager-tell-dash` | move | whoosh and a click; then revs up (a saw) and whooshes | a sleeve's whoosh and a pen set down; then a chair rolled across the floor | 0.53 | 0 | 2.5 |
| 131 | `de_accountmanager-tell-shot` | move | whoosh and a click; then a breath drawn in and a low pff | a sleeve's whoosh and a pen set down; then a breath drawn in and a low pff (unchanged) | 0.53 | 12 | 1.4 |
| 132 | `de_jurist-tell-shot` | move | three wooden gavel knocks; then a breath drawn in and a low pff | three dull gavel knocks; then a breath drawn in and a low pff (unchanged) | 0.48 | 0 | 0.0 |
| 133 | `de_jurist-tell-slam` | move | three wooden gavel knocks; then drops over a low rumble and a thump | three dull gavel knocks; then drops over a low rumble and a thump (unchanged) | 0.56 | 0 | 0.0 |
| 134 | `de_moderator-tell-shot` | move | heavy hammer thud and a low tone; then a breath drawn in and a low pff | a heavy hammer on the desk over a rumble; then a breath drawn in and a low pff (unchanged) | 0.42 | 0 | 0.0 |
| 135 | `de_moderator-tell-dash` | move | heavy hammer thud and a low tone; then revs up (a saw) and whooshes | a heavy hammer on the desk over a rumble; then a chair rolled across the floor | 0.52 | 0 | 0.7 |
| 136 | `de_marketeer-tell-shot` | move | short brass fanfare stab; then a breath drawn in and a low pff | a flip-chart page swung over and slapped flat; then a breath drawn in and a low pff (unchanged) | 0.53 | 0 | 0.5 |
| 137 | `de_marketeer-tell-rally` | move | short brass fanfare stab; then a whistled rising triad | a flip-chart page swung over and slapped flat; then three claps | 0.51 | 0 | 0.8 |
| 138 | `de_postbode-tell-shot` | move | bicycle-bell double ding; then a breath drawn in and a low pff | the mail slot's flap clacks, a parcel lands; then a breath drawn in and a low pff (unchanged) | 0.5 | 0 | 0.0 |
| 139 | `de_postbode-tell-dash` | move | bicycle-bell double ding; then revs up (a saw) and whooshes | the mail slot's flap clacks, a parcel lands; then a chair rolled across the floor | 0.54 | 0 | 0.9 |
| 140 | `de_programmeur-tell-shot` | move | keyboard rattle and a return key; then a breath drawn in and a low pff | soft typing and the return key; then a breath drawn in and a low pff (unchanged) | 0.52 | 0 | 0.1 |
| 141 | `de_programmeur-tell-slam` | move | keyboard rattle and a return key; then drops over a low rumble and a thump | soft typing and the return key; then drops over a low rumble and a thump (unchanged) | 0.58 | 0 | 0.0 |
| 142 | `de_loodgieter-tell-slam` | move | metal pipe clanks; then drops over a low rumble and a thump | a wrench on a pipe, two dull thunks; then drops over a low rumble and a thump (unchanged) | 0.57 | 0 | 0.0 |
| 143 | `de_loodgieter-tell-shot` | move | metal pipe clanks; then a breath drawn in and a low pff | a wrench on a pipe, two dull thunks; then a breath drawn in and a low pff (unchanged) | 0.48 | 0 | 0.0 |
| 144 | `boss_manager-tell-shot` | move | memo stamps and low brass; then a breath drawn in and a low pff | two memo stamps and a hand flat on the desk; then a breath drawn in and a low pff (unchanged) | 0.44 | 0 | 0.0 |
| 145 | `boss_manager-tell-ring` | move | memo stamps and low brass; then warbles and sweeps a sine up | two memo stamps and a hand flat on the desk; then warbles and sweeps a band of air up | 0.52 | 0 | 0.9 |
| 146 | `boss_manager-tell-dash` | move | memo stamps and low brass; then revs up (a saw) and whooshes | two memo stamps and a hand flat on the desk; then a chair rolled across the floor | 0.54 | 0 | 0.6 |
| 147 | `boss_manager-tell-phase` | move | memo stamps and low brass; then the voice slowed under a sawtooth swell | two memo stamps and a hand flat on the desk; then the voice slowed under a swell of rumble | 0.54 | 0 | 0.0 |
| 148 | `boss_hr-tell-shot` | move | form shuffle and a stern two-note; then a breath drawn in and a low pff | a form shuffle and two stern stamps; then a breath drawn in and a low pff (unchanged) | 0.47 | 0 | 0.6 |
| 149 | `boss_hr-tell-summon` | move | form shuffle and a stern two-note; then two rising notes | a form shuffle and two stern stamps; then two knocks on a door | 0.52 | 0 | 0.9 |
| 150 | `boss_hr-tell-slam` | move | form shuffle and a stern two-note; then drops over a low rumble and a thump | a form shuffle and two stern stamps; then drops over a low rumble and a thump (unchanged) | 0.53 | 0 | 0.2 |
| 151 | `boss_hr-tell-phase` | move | form shuffle and a stern two-note; then the voice slowed under a sawtooth swell | a form shuffle and two stern stamps; then the voice slowed under a swell of rumble | 0.52 | 0 | 0.6 |
| 152 | `boss_kater-tell-shot` | move | tired falling synth drone; then a breath drawn in and a low pff | the blinds let down, a head on the desk; then a breath drawn in and a low pff (unchanged) | 0.47 | 0 | 0.0 |
| 153 | `boss_kater-tell-ring` | move | tired falling synth drone; then warbles and sweeps a sine up | the blinds let down, a head on the desk; then warbles and sweeps a band of air up | 0.51 | 0 | 1.6 |
| 154 | `boss_kater-tell-bounce` | move | tired falling synth drone; then a boing | the blinds let down, a head on the desk; then a stress ball bouncing | 0.58 | 0 | 0.0 |
| 155 | `boss_kater-tell-phase` | move | tired falling synth drone; then the voice slowed under a sawtooth swell | the blinds let down, a head on the desk; then the voice slowed under a swell of rumble | 0.56 | 0 | 0.0 |
| 156 | `boss_ambitie-tell-shot` | move | rising square arpeggio; then a breath drawn in and a low pff | stapler clacks, faster and faster; then a breath drawn in and a low pff (unchanged) | 0.56 | 0 | 0.0 |
| 157 | `boss_ambitie-tell-summon` | move | rising square arpeggio; then two rising notes | stapler clacks, faster and faster; then two knocks on a door | 0.63 | 0 | 0.1 |
| 158 | `boss_ambitie-tell-ring` | move | rising square arpeggio; then warbles and sweeps a sine up | stapler clacks, faster and faster; then warbles and sweeps a band of air up | 0.53 | 0 | 1.5 |
| 159 | `boss_ambitie-tell-dash` | move | rising square arpeggio; then revs up (a saw) and whooshes | stapler clacks, faster and faster; then a chair rolled across the floor | 0.53 | 0 | 1.0 |
| 160 | `boss_ambitie-tell-phase` | move | rising square arpeggio; then the voice slowed under a sawtooth swell | stapler clacks, faster and faster; then the voice slowed under a swell of rumble | 0.59 | 0 | 0.0 |
| 161 | `boss_klant-tell-shot` | move | service-bell dings, insistent; then a breath drawn in and a low pff | fists pounding the counter; then a breath drawn in and a low pff (unchanged) | 0.53 | 0 | 0.0 |
| 162 | `boss_klant-tell-summon` | move | service-bell dings, insistent; then two rising notes | fists pounding the counter; then two knocks on a door | 0.6 | 0 | 0.0 |
| 163 | `boss_klant-tell-slam` | move | service-bell dings, insistent; then drops over a low rumble and a thump | fists pounding the counter; then drops over a low rumble and a thump (unchanged) | 0.56 | 0 | 0.0 |
| 164 | `boss_klant-tell-phase` | move | service-bell dings, insistent; then the voice slowed under a sawtooth swell | fists pounding the counter; then the voice slowed under a swell of rumble | 0.5 | 0 | 0.0 |
| 165 | `boss_printer-tell-ring` | move | big paper-jam grind and stamp; then warbles and sweeps a sine up | a big paper jam grinding, then the stamp; then warbles and sweeps a band of air up | 0.54 | 0 | 1.3 |
| 166 | `boss_printer-tell-summon` | move | big paper-jam grind and stamp; then two rising notes | a big paper jam grinding, then the stamp; then two knocks on a door | 0.53 | 0 | 0.1 |
| 167 | `boss_printer-tell-shot` | move | big paper-jam grind and stamp; then a breath drawn in and a low pff | a big paper jam grinding, then the stamp; then a breath drawn in and a low pff (unchanged) | 0.5 | 0 | 0.1 |
| 168 | `boss_printer-tell-bounce` | move | big paper-jam grind and stamp; then a boing | a big paper jam grinding, then the stamp; then a stress ball bouncing | 0.52 | 0 | 0.1 |
| 169 | `boss_printer-tell-phase` | move | big paper-jam grind and stamp; then the voice slowed under a sawtooth swell | a big paper jam grinding, then the stamp; then the voice slowed under a swell of rumble | 0.52 | 0 | 0.1 |
| 170 | `boss_ceo-tell-ring` | move | low gong swell; then warbles and sweeps a sine up | the leather chair creaks back, a hand slams the desk; then warbles and sweeps a band of air up | 0.52 | 0 | 1.2 |
| 171 | `boss_ceo-tell-shot` | move | low gong swell; then a breath drawn in and a low pff | the leather chair creaks back, a hand slams the desk; then a breath drawn in and a low pff (unchanged) | 0.5 | 0 | 0.0 |
| 172 | `boss_ceo-tell-summon` | move | low gong swell; then two rising notes | the leather chair creaks back, a hand slams the desk; then two knocks on a door | 0.64 | 0 | 0.0 |
| 173 | `boss_ceo-tell-dash` | move | low gong swell; then revs up (a saw) and whooshes | the leather chair creaks back, a hand slams the desk; then a chair rolled across the floor | 0.49 | 0 | 0.7 |
| 174 | `boss_ceo-tell-phase` | move | low gong swell; then the voice slowed under a sawtooth swell | the leather chair creaks back, a hand slams the desk; then the voice slowed under a swell of rumble | 0.58 | 0 | 0.0 |
| 175 | `boss_cfo-tell-shot` | move | coin cascade over a thud; then a breath drawn in and a low pff | the adding machine, a receipt torn, a thud; then a breath drawn in and a low pff (unchanged) | 0.49 | 0 | 0.3 |
| 176 | `boss_cfo-tell-ring` | move | coin cascade over a thud; then warbles and sweeps a sine up | the adding machine, a receipt torn, a thud; then warbles and sweeps a band of air up | 0.57 | 12 | 1.9 |
| 177 | `boss_cfo-tell-slam` | move | coin cascade over a thud; then drops over a low rumble and a thump | the adding machine, a receipt torn, a thud; then drops over a low rumble and a thump (unchanged) | 0.56 | 0 | 0.1 |
| 178 | `boss_cfo-tell-phase` | move | coin cascade over a thud; then the voice slowed under a sawtooth swell | the adding machine, a receipt torn, a thud; then the voice slowed under a swell of rumble | 0.55 | 0 | 0.4 |
| 179 | `boss_cto-tell-shot` | move | servo whine over a drone; then a breath drawn in and a low pff | server fans spinning up, two relays; then a breath drawn in and a low pff (unchanged) | 0.52 | 0 | 0.4 |
| 180 | `boss_cto-tell-ring` | move | servo whine over a drone; then warbles and sweeps a sine up | server fans spinning up, two relays; then warbles and sweeps a band of air up | 0.51 | 0 | 2.1 |
| 181 | `boss_cto-tell-summon` | move | servo whine over a drone; then two rising notes | server fans spinning up, two relays; then two knocks on a door | 0.52 | 0 | 0.7 |
| 182 | `boss_cto-tell-bounce` | move | servo whine over a drone; then a boing | server fans spinning up, two relays; then a stress ball bouncing | 0.53 | 12 | 0.5 |
| 183 | `boss_cto-tell-phase` | move | servo whine over a drone; then the voice slowed under a sawtooth swell | server fans spinning up, two relays; then the voice slowed under a swell of rumble | 0.53 | 12 | 0.3 |
| 184 | `boss_cthulhu-tell-ring` | move | deep detuned choir pad; then warbles and sweeps a sine up | the whole building groans; then warbles and sweeps a band of air up | 0.53 | 0 | 0.5 |
| 185 | `boss_cthulhu-tell-summon` | move | deep detuned choir pad; then two rising notes | the whole building groans; then two knocks on a door | 0.64 | 0 | 0.0 |
| 186 | `boss_cthulhu-tell-shot` | move | deep detuned choir pad; then a breath drawn in and a low pff | the whole building groans; then a breath drawn in and a low pff (unchanged) | 0.58 | 0 | 0.0 |
| 187 | `boss_cthulhu-tell-slam` | move | deep detuned choir pad; then drops over a low rumble and a thump | the whole building groans; then drops over a low rumble and a thump (unchanged) | 0.59 | 0 | 0.0 |
| 188 | `boss_cthulhu-tell-dash` | move | deep detuned choir pad; then revs up (a saw) and whooshes | the whole building groans; then a chair rolled across the floor | 0.55 | 0 | 0.4 |
| 189 | `boss_cthulhu-tell-phase` | move | deep detuned choir pad; then the voice slowed under a sawtooth swell | the whole building groans; then the voice slowed under a swell of rumble | 0.59 | 0 | 0.0 |
| 190 | `great_meeting-tell-ring` | move | clock ticks over an endless drone; then warbles and sweeps a sine up | the wall clock ticking over the ventilation; then warbles and sweeps a band of air up | 0.56 | 0 | 0.9 |
| 191 | `great_meeting-tell-shot` | move | clock ticks over an endless drone; then a breath drawn in and a low pff | the wall clock ticking over the ventilation; then a breath drawn in and a low pff (unchanged) | 0.53 | 0 | 0.0 |
| 192 | `great_meeting-tell-summon` | move | clock ticks over an endless drone; then two rising notes | the wall clock ticking over the ventilation; then two knocks on a door | 0.58 | 0 | 0.1 |
| 193 | `great_meeting-tell-slam` | move | clock ticks over an endless drone; then drops over a low rumble and a thump | the wall clock ticking over the ventilation; then drops over a low rumble and a thump (unchanged) | 0.54 | 0 | 0.0 |
| 194 | `great_meeting-tell-phase` | move | clock ticks over an endless drone; then the voice slowed under a sawtooth swell | the wall clock ticking over the ventilation; then the voice slowed under a swell of rumble | 0.57 | 0 | 0.0 |
| 195 | `great_deepsea-tell-ring` | move | sonar ping with echo and rumble; then warbles and sweeps a sine up | deep pipes swallowing over a rumble; then warbles and sweeps a band of air up | 0.52 | 0 | 0.8 |
| 196 | `great_deepsea-tell-shot` | move | sonar ping with echo and rumble; then a breath drawn in and a low pff | deep pipes swallowing over a rumble; then a breath drawn in and a low pff (unchanged) | 0.51 | 0 | 0.1 |
| 197 | `great_deepsea-tell-summon` | move | sonar ping with echo and rumble; then two rising notes | deep pipes swallowing over a rumble; then two knocks on a door | 0.51 | 0 | 0.1 |
| 198 | `great_deepsea-tell-dash` | move | sonar ping with echo and rumble; then revs up (a saw) and whooshes | deep pipes swallowing over a rumble; then a chair rolled across the floor | 0.53 | 0 | 0.5 |
| 199 | `great_deepsea-tell-phase` | move | sonar ping with echo and rumble; then the voice slowed under a sawtooth swell | deep pipes swallowing over a rumble; then the voice slowed under a swell of rumble | 0.52 | 0 | 0.0 |
| 200 | `great_deadline-tell-ring` | move | accelerating ticks over a square drone; then warbles and sweeps a sine up | the clock's ticks speeding up over a rumble; then warbles and sweeps a band of air up | 0.53 | 0 | 0.9 |
| 201 | `great_deadline-tell-shot` | move | accelerating ticks over a square drone; then a breath drawn in and a low pff | the clock's ticks speeding up over a rumble; then a breath drawn in and a low pff (unchanged) | 0.6 | 0 | 0.1 |
| 202 | `great_deadline-tell-bounce` | move | accelerating ticks over a square drone; then a boing | the clock's ticks speeding up over a rumble; then a stress ball bouncing | 0.61 | 0 | 0.1 |
| 203 | `great_deadline-tell-dash` | move | accelerating ticks over a square drone; then revs up (a saw) and whooshes | the clock's ticks speeding up over a rumble; then a chair rolled across the floor | 0.53 | 0 | 0.6 |
| 204 | `great_deadline-tell-phase` | move | accelerating ticks over a square drone; then the voice slowed under a sawtooth swell | the clock's ticks speeding up over a rumble; then the voice slowed under a swell of rumble | 0.57 | 0 | 0.0 |
| 205 | `de_zwam-tell-summon` | move | soft dry spore puffs; then two rising notes | soft dry spore puffs; then two knocks on a door | 0.54 | 0 | 2.8 |
| 206 | `de_zwam-tell-ring` | move | soft dry spore puffs; then warbles and sweeps a sine up | soft dry spore puffs; then warbles and sweeps a band of air up | 0.52 | 12 | 4.0 |
| 207 | `de_engagementboer-tell-shot` | move | notification pop pop; then a breath drawn in and a low pff | bubble wrap, pop pop; then a breath drawn in and a low pff (unchanged) | 0.44 | 0 | 0.0 |
| 208 | `de_engagementboer-tell-summon` | move | notification pop pop; then two rising notes | bubble wrap, pop pop; then two knocks on a door | 0.64 | 0 | 0.1 |
| 209 | `de_ambassadeur-tell-dash` | move | megaphone squawk with feedback; then revs up (a saw) and whooshes | two thumps on a megaphone's mic and its fuzz; then a chair rolled across the floor | 0.54 | 12 | 0.9 |
| 210 | `de_ambassadeur-tell-slam` | move | megaphone squawk with feedback; then drops over a low rumble and a thump | two thumps on a megaphone's mic and its fuzz; then drops over a low rumble and a thump (unchanged) | 0.53 | 0 | 0.1 |
| 211 | `de_ringlamp-tell-ring` | move | electric hum building to a zap; then warbles and sweeps a sine up | a fluorescent tube flickering on; then warbles and sweeps a band of air up | 0.53 | 12 | 2.5 |
| 212 | `de_ringlamp-tell-shot` | move | electric hum building to a zap; then a breath drawn in and a low pff | a fluorescent tube flickering on; then a breath drawn in and a low pff (unchanged) | 0.51 | 0 | 0.3 |
| 213 | `boss_purpose-tell-shot` | move | cheery jingle that goes flat; then a breath drawn in and a low pff | a party popper and the confetti settling; then a breath drawn in and a low pff (unchanged) | 0.48 | 0 | 0.3 |
| 214 | `boss_purpose-tell-summon` | move | cheery jingle that goes flat; then two rising notes | a party popper and the confetti settling; then two knocks on a door | 0.53 | 0 | 0.4 |
| 215 | `boss_purpose-tell-dash` | move | cheery jingle that goes flat; then revs up (a saw) and whooshes | a party popper and the confetti settling; then a chair rolled across the floor | 0.53 | 0 | 1.6 |
| 216 | `boss_purpose-tell-ring` | move | cheery jingle that goes flat; then warbles and sweeps a sine up | a party popper and the confetti settling; then warbles and sweeps a band of air up | 0.55 | 0 | 2.4 |
| 217 | `boss_purpose-tell-slam` | move | cheery jingle that goes flat; then drops over a low rumble and a thump | a party popper and the confetti settling; then drops over a low rumble and a thump (unchanged) | 0.55 | 0 | 0.0 |
| 218 | `boss_purpose-tell-bounce` | move | cheery jingle that goes flat; then a boing | a party popper and the confetti settling; then a stress ball bouncing | 0.53 | 12 | 0.4 |
| 219 | `boss_purpose-tell-phase` | move | cheery jingle that goes flat; then the voice slowed under a sawtooth swell | a party popper and the confetti settling; then the voice slowed under a swell of rumble | 0.53 | 0 | 0.3 |
| 220 | `de_dagon-tell-shot` | move | a low conch horn and rising bubbles; then a breath drawn in and a low pff | the water cooler, two deep gulps; then a breath drawn in and a low pff (unchanged) | 0.5 | 12 | 0.1 |
| 221 | `de_dagon-tell-slam` | move | a low conch horn and rising bubbles; then drops over a low rumble and a thump | the water cooler, two deep gulps; then drops over a low rumble and a thump (unchanged) | 0.52 | 12 | 0.1 |
| 222 | `boss_picket-tell-shot` | move | two drum beats and a megaphone call; then a breath drawn in and a low pff | two drum beats and a placard slapped on the floor; then a breath drawn in and a low pff (unchanged) | 0.47 | 0 | 0.0 |
| 223 | `boss_picket-tell-dash` | move | two drum beats and a megaphone call; then revs up (a saw) and whooshes | two drum beats and a placard slapped on the floor; then a chair rolled across the floor | 0.52 | 0 | 0.7 |
| 224 | `boss_picket-tell-slam` | move | two drum beats and a megaphone call; then drops over a low rumble and a thump | two drum beats and a placard slapped on the floor; then drops over a low rumble and a thump (unchanged) | 0.56 | 0 | 0.0 |
| 225 | `boss_picket-tell-summon` | move | two drum beats and a megaphone call; then two rising notes | two drum beats and a placard slapped on the floor; then two knocks on a door | 0.6 | 0 | 0.0 |
| 226 | `boss_picket-tell-phase` | move | two drum beats and a megaphone call; then the voice slowed under a sawtooth swell | two drum beats and a placard slapped on the floor; then the voice slowed under a swell of rumble | 0.54 | 0 | 0.0 |
| 227 | `block` | block | a shield block: a bell-like clank over a thud | a plastic clipboard's dull thock | 0.57 | 0 | 0.0 |
| 228 | `lash` | lash | a falling swish and a soft snap | a rubbery swish and a dull slap where it lands | 0.53 | 0 | 1.1 |
| 229 | `swing` | lash | a soft swish | a soft swish (unchanged in kind, a little duller) | 0.49 | 0 | 0.5 |
| 230 | `beam` | power | a projector fan and a warm rising hum (tonal) | a projector's fan spinning up, no hum | 0.51 | 0 | 0.6 |
| 231 | `release` | power | a paper knife drawn, a bright scrape and a ring | a paper knife drawn and stuck into the desk: a scrape and a knock | 0.55 | 0 | 0.8 |
| 232 | `senior` | power | static, a rising power chord and a bright burst | static on the carpet, a swell of rumble and a big landing thud | 0.53 | 0 | 0.5 |
| 233 | `player-hurt` | hurt | a short falling square-wave buzz | a dull punch into a stack of paper: a thud and a slap | 0.57 | 0 | 0.0 |
| 234 | `cue-body` | tell | (new in v0.17) | the threat-class cue of a dash or slam: a heavy shoe scuffed into the carpet and a stamp | 0.5 | 0 | 0.0 |
| 235 | `cue-shot` | tell | (new in v0.17) | the threat-class cue of a thrown thing: a sheet pulled from a stack and a dull tick | 0.56 | 12 | 3.2 |
| 236 | `cue-soft` | tell | (new in v0.17) | the threat-class cue of a harmless move: a soft sleeve rustle | 0.53 | 0 | 2.6 |
| 237 | `lock` | block | (new in v0.17) | the aim locks: a dull ballpoint click | 0.64 | 0 | 0.1 |
| 238 | `rel-dash` | block | (new in v0.17) | a dash goes: an office chair kicked off, its castors rolling | 0.56 | 23 | 0.1 |
| 239 | `rel-slam` | block | (new in v0.17) | a slam lands: a heavy binder dropped flat | 0.54 | 0 | 0.0 |
| 240 | `rel-throw` | block | (new in v0.17) | a thing is thrown: a sheet flicked off the fingers | 0.57 | 0 | 3.6 |
