# How the jokes are made (and judged)

Mark's mail of 11 December 2026 about v0.6: *"Humor is nog steeds flauw. Misschien vraag ik te
veel. kun je een voorbeeld geven van een prompt of me uitleggen hoe je de beslissingen maakt
achter humor?"* This page is the answer, and the method every new line of Theme B goes through
from v0.7 on.

**Since v0.8 (12 Dec 2026):** Mark's humour sheet (voice, the three layers, the limits per
department, the achievement system, the way of working, his doubts) is the brief for every new
line: [humour-bible.md](humour-bible.md), a DRAFT numbered per item until he answers tof/niet.
The headline achievements of v0.8 went through this method; their review list is
[humour-achievements-v0.8.md](humour-achievements-v0.8.md) and the orange lines that wait for Mark
are in [humour-orange-v0.8.md](humour-orange-v0.8.md).

## What v0.6 did, and why it came out mild

v0.6 graded all 1,379 NL+EN pairs of `themes/b_helpdesk/text.json` as keep, sharpen or replace,
and tagged what was wrong with the weak ones: *wordy* (240), *tone* (zany exclamation marks
instead of deadpan, 155), *generic* (any office, no IT or horror angle, 134), *repeat* (104),
*explains* (a second sentence explaining the punchline, 39), *mismatch* (NL and EN telling
different jokes, 37), *pun-miss* (17), *translated* (8). The rules for the rewrite were: no
explaining, callbacks to running gags, one specific detail per line, deadpan. An independent
reviewer then scored wit, tone and Dutch (7, 7, 7).

That fixed what was *wrong* with the lines, but it did not make them *funny*. Three causes:

1. **The bar was "not bad", not "funny".** A line passed when it broke none of the rules. Most of
   the kept and sharpened lines are a polite smile (a 3 on the scale below), and a polite smile
   repeated 1,400 times reads as flat.
2. **Too safe, too clean, too corporate-friendly.** The tone was "The Office": observational,
   gentle, everyone a bit silly. Nobody was the target. The company came out as quirky rather
   than as the thing that is grinding you down. No swearing, no dark turn, no edge.
3. **The writer judged its own work.** The same model that wrote a line decided it was good
   enough; the independent review checked craft (grammar, repeats, tone consistency), not
   whether anything was laugh-out-loud.

## The method since v0.7

1. **Brief** (`voice.md`, below): the world, the voice, the targets, the hard limits, the length
   per kind of line.
2. **Writers** write about twice as many candidates as needed, rate each 1-5 on one question,
   *"would a tired sysadmin laugh out loud at this, or forward it to the team chat?"*, and keep
   only the 4s and 5s. Scale: 5 laughs out loud; 4 forwards it; 3 smiles politely (v0.6 level,
   rejected); 2 groans; 1 breaks a limit.
3. **A separate harsh judge** (another agent that wrote none of it, told to be stingy) rates
   every line again on the same scale and says in a few words why a line fails. Only lines the
   judge gives a 4 or 5 go into the game. Rejected lines go back to the writer once; what still
   fails is dropped, and a list gets shorter rather than padded.
4. **Tests** keep the mechanics honest: bubble length (56 characters), no line twice, both
   languages present, placeholders intact.

### The voice

Savage workplace satire x sysadmin gallows humour x cosmic horror filed as procedure. Crude is
allowed (Mark: *"Het mag qua humor best grof zijn"*): swearing, dark jokes, office gross-out,
mean jokes, as long as they punch **up**: at the company, management, HR as a liability shield,
marketing, consultants, tech bros, investors, and above all hypocrisy and fake virtue. The worker
is the victim; the company is the joke. Deadpan: state the horrible thing flatly. One concrete
detail per line (a ticket number, a KPI, a time, an amount, a form). Never explain.

### The hard limits

- No blood, gore, bodily fluids, excrement or mutilation (spec §0); gross-out stays office-gross.
  Whether text may go further is Mark's call (issue #62); until then §0 holds for text too.
- Sexual content suggestive at most, never explicit (#53).
- Never at protected groups as such, no slurs. On the marketing floor the target is the
  company's *fake* virtue (the rainbow logo only in June, the DEI poster next to the layoff list,
  "we're a family" before the reorg, an awareness day that donates nothing), never the people it
  pretends to support.
- No real brands or people, and no names of other games, films or series in the game (AGENTS.md
  rule 2).
- Natural Dutch and natural English; both tell the same joke.

### The prompt (use it yourself)

> Write 10 barks for **[enemy]** on **[floor]**. Voice: savage workplace satire meets office
> sitcom meets cosmic horror. Rules: under 56 characters, no explanation, one concrete IT detail
> per line, punch up at the company, crude is fine, no explicit sex, no slurs, no gore or bodily
> fluids, no real brands. Dutch and English, each natural, same joke. Then rate each 1-5 for
> "would a sysadmin laugh out loud" and keep only the 4s and 5s.

Then give the kept lines to a *different* chat with: *"You are a harsh comedy editor. Rate each
line 1-5 (5 = laughs out loud, 4 = would forward it, 3 = polite smile, 2 = groan, 1 = breaks a
rule). Be stingy: most lines are 3s. One short reason per line."* Keep only what that chat gives
a 4 or 5.

## The numbers of v0.7

Four writer agents (floors 1-5 with the marketing floor, floors 6-14, items/NPCs/canteen, the
enemies' and bosses' barks) and four separate judges, up to three rounds each:

| | Lines judged | 5 | 4 | 3 (rejected) | 2 | 1 |
|---|---|---|---|---|---|---|
| Round 1 (everything, including old lines the writers wanted to keep) | 1,167 | 12 | 386 | 700 | 67 | 2 |
| Rounds 2-3 (replacements for the rejects) | 1,100 | 4 | 447 | 633 | 15 | 1 |
| **All** | **2,267** | **16** | **833** | **1,333** | **82** | **3** |

849 lines (37 %) scored a 4 or 5, and only those went into the game; in round 1 the judge kept 34 % of what the writers had already
self-rated 4-5, which is the gap between "not bad" and "funny". The three 1s were two lines that
named a real spreadsheet program and one Dutch line one character over the limit.

Where the bar could not be met after three rounds, the game keeps what it had rather than nothing:
four champion-group subtitles and two floor banners keep their v0.6 text, two event-card titles
ship as the best 3, and four bark lists (the support barks, the Manager, the Ambitious Trainee, the
Deadline) are topped up to the test's minimum of 10 with their best 3s (one line each, four for the
support barks).

Ten of the sixteen 5s, before and after:

| Where | v0.6 | v0.7 |
|---|---|---|
| The CEO (boss) | We are a family! Now clean out your desk. | I take full responsibility. You're fired. |
| C.T.H.U.L.H.U. | As an elder god, I can't help with that. Kidding! | You're absolutely right, sorry! Devouring you anyway. |
| HR (boss) | Did you file form B-42 in triplicate? | Pay gap closed. We just stopped publishing it. |
| The Project Manager | Can we squeeze this in before lunch? | Disabled the smoke alarm. Alerts are down 100%. |
| The Influencer | Wait, let me film this coffee machine! | Crying selfie after firing twelve people. Reach +400%. |
| Marketing, a screen | A mood board of four shades of beige labelled 'Bold', 'Fearless', 'Raw' and 'Slightly Warmer Beige.' | CEO's draft post: 'Today I said goodbye to 200 colleagues. What it taught me about leadership (1/14).' Photo: him, crying, in his car. |
| Marketing, the logo (new) | - | Sign beside the logo: 'Temporarily Inclusive. Our Regular Values Resume On 1 July.' |
| Customer Service, a poster (new) | - | KPI of the week: calls under 3 minutes. Winner: Dennis, 0:04. He picks up and says 'outage'. |
| HR, a screen | An appraisal form from 'Meets Expectations' to 'Meets Expectations With A Cheerful Posture.' | A job ad for your role, posted this morning at 08:15. Salary: 20 % higher. You're still in the role. |
| Deep space, a form | The stars blink like unread notifications. | W-13 'Report of Indescribable Horror'. Field 1: describe the horror. Entered: 'indescribable'. Rejected: incomplete. |
