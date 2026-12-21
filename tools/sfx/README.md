# tools/sfx: procedural sound effects for Theme B (v0.11; office foley since v0.15l)

Mark's mail of 15 Dec 2026 asked for "geluidseffecten per enemy". `render.py` writes three
sounds per enemy type in `themes/b_helpdesk/enemies.json` to `themes/b_helpdesk/audio/sfx/`:

| File | When | Shape |
|---|---|---|
| `<id>-tell.ogg` | the wind-up before an attack: the cue to read and dodge | the loudest; 0.25-0.5 s (bosses 0.4-0.8 s), a material and rhythm of its own per type (v0.15l: no pitch) |
| `<id>-hit.ogg` | the enemy takes a shot | short and dry, about 10 dB under the tell; 60-140 ms (bosses up to 160 ms) |
| `<id>-death.ogg` | the enemy is freed | the type's sound stutters and crushes into static, then papers settle (v0.15h: a soft falling tone of relief); 0.3-0.7 s (bosses 0.5-1.0 s) |

Plus `block.ogg` (a player shot stopped by a shield), `player-hurt.ogg` and (v0.12) `lash.ogg` (the
tentacle arm: a falling swish and a soft snap).

**v0.12, a tell per move** (Mark, 15 Dec 2026: "we don't want red hints. You want the player to
have to learn"): `<id>-tell-<kind>.ogg` for every move an enemy type has (`kind` is
`CoreSim.tell_kind`: dash, slam, shot, ring, summon, rally, bounce, and phase for a boss with a
pattern). Each is the type's own tell (its voice: who) with the move's shape on top (what): a dash
revs and whooshes, a slam drops in pitch over a rumble and a thump, an aimed shot ends in a soft
breath drawn in and a low round "pff" (v0.15c; two dry cocking clicks before), a ring warbles and sweeps up, a summon rings two rising notes, a rally whistles a
rising triad, a bounce boings, a phase change is the voice slowed under a long swell. 0.25-0.85 s
(bosses 0.4-1.25 s), at the tell's level. `game/sfx.gd` plays the move's file and falls back to
the plain tell. `<id>` is the id
from `enemies.json` with its underscores (`de_klant-tell.ogg`).

**v0.13, softer** (Mark, 16 Dec 2026: "The printer enemy sounds are too annoying; tone down (or
it's the senior programmer). Sounds need to supplement, not be in the foreground"): every kind is
rendered 5-7 dB under v0.12 (`LEVEL_DB`: tells and moves -16.5 dBFS short-term, deaths -21, hits
-28, blocks -23, hurt -18) and through `soften()`, a gentle two-pole low-pass at 4.2 kHz with a
little of the dry sound kept. The printer (`t_motor`) is a rounded triangle hum low-passed at 700
Hz with two soft paper ticks (it was a buzzing saw at 1.8 kHz with three bright ticks), the
programmer (`t_keys`) a soft typing patter an octave lower and wider apart, the big printer
(`t_grind`) a chug without the hard 23 Hz gate. New: `de_dagon-*` (a low conch horn and rising
bubbles), `swing.ogg` (the melee swing), `beam.ogg` (the beam) and `release.ogg` (the release).
`game/sfx.gd` plays them with longer gaps per sound and a gap per kind across all colleagues.

Every sound is made in the script from oscillators, noise, envelopes and filters: no samples, no
downloaded sounds, nothing modelled on another game. No gore and no body sounds: a freed
colleague dissolves into glitch and static. The character of each type (a bicycle bell for the
mail carrier, gavel knocks for the lawyer, a gong for the CEO, ...) is in `STYLE` in the script
and in `provenance.json` next to the files.

**v0.15c, no clicks on a shot** (Mark, 18 Dec 2026: "The clicking on enemies shooting must drop.
It's annoying."): the aimed shot's tell (`<id>-tell-shot.ogg`, nearly every type has one) ended in
two dry cocking clicks, the brightest thing in the mix (the high band 6-40 dB over the type's own
voice). Now it ends in a soft breath drawn in (low-passed air, cutoff rising 350 to 1100 Hz) and a
low round "pff", nothing above about 1.5 kHz. `--check` (and CI) fails when a shot tell's high band
(above ~1.8 kHz, loudest 3 ms) is more than 4 dB over its plain tell's and above -30 dBFS. Only the
32 shot tells changed; every other file is byte-identical.

**v0.15h, less "pingerig"** (Mark, 19 Dec 2026: "De sfx moet niet zo pingerig worden, werkt op de
zenuwen"): a bot run with `--audio` (90 s each on floors 1, 4 and 10) counted which sounds start
most often: the hits (up to 48 of one type), the player's hurt (46), the shield block (40), the
aimed shot's tells (34) and the frees. Those, plus the tentacle's lash, are the **frequent** sounds
(`frequent_key()`), and they lost their edge:

- a hit has no bright noise tick on its front any more (a soft low thump instead), a 6 ms attack
  instead of 1 ms, and its pitch folded down by octaves under 520 Hz (`HIT_MAX_HZ`): a knock, not
  a ping;
- every frequent sound goes through a second, stronger low-pass per kind (`FREQUENT_SOFTEN_HZ`,
  1.7-2.2 kHz), repeated (at most three times) for a voice that is bright by nature (the flash
  whine, the till's ring) until it sits under the check's limit;
- the free's static is band-limited (600-2400 Hz), the block's clank an octave lower and shorter
  under a fuller thud, the hurt's buzz darker, the lash's snap lower;
- levels: hits -31 (was -28), frees -22.5 (-21), blocks -26 (-23), the hurt -19 (-18), the lash
  -22 (-20) dBFS short-term. The plain tells and the powers keep v0.13's sound.

`--check` (and CI) now fails when a frequent sound has a harsh high edge: its loudest 3 ms above
~3 kHz less than 14 dB under its own level (`HARSH_MAX_DB`), or more than 6 % of its energy above
2.5 kHz (`HIGH_SHARE_MAX_PCT`). v0.15c's hits reached -3.5 dB
and 99.8 %. In the game (`game/sfx.gd`) a repeated sound starts at a slightly different pitch each
time (at most 4 % up or down, a fixed sequence), hits, blocks and the hurt wait longer before they
repeat, and the gaps count in game time, so a preview clip sounds like the game.

**v0.15l, office foley, nothing tonal** (Mark, 21 Dec 2026, on polish-3: "de SFX zijn echt major
irritant. Ik wil geen pling alsof het een flipperkast is. Het slaat nergens op. Lore-wise is het echt
gewoon bizar."): every sound is redesigned as a thing you hear in an office: dull thuds, paper
slaps, stapler clacks, soft key clicks, knocks, chair creaks, printer and fan whirrs, a water
cooler's gulp. The building blocks (`thud`, `slap`, `click`, `clack`, `knock`, `rustle`, `whirr`,
`creak`, `rattle`, `swish`, `glug`, `tear`, `pop`, `flop`) are band-passed noise with a wide band
(Q at most ~2, so nothing rings) over a body under ~200 Hz. Gone: every bell, chime, beep, gong,
jingle, brass stab, choir and sine sweep, the frees' falling tone of relief (now papers settle and
something soft is set down), the hurt's falling buzz, the summon's two notes, the rally's whistle,
the bounce's boing. Who winds up is told by rhythm and material, not pitch (`STYLE`); every
sound, not only the frequent ones, gets the second low-pass (`OTHER_SOFTEN_HZ` 2.4 kHz).

`--check` (and CI) now fails any gameplay sound that is tonal (`tonality()`, 46 ms frames between
300 Hz and 6 kHz): a spectral flatness under 0.35 once the slope is taken out (each bin over the
median of its neighbours; noise is about 0.56, a bell about 0), a narrow peak that stays put for
more than 35 ms (a ring), for more than 12 ms above 2 kHz (a ping), or between 80 and 300 Hz for more
than 150 ms (a low bell or a drone; a thud's body dies sooner); its quieter frames must be noise-like
too (a tone hidden under a burst); and, for every sound now, the harsh-edge and bright-share limits
of v0.15h. A self-test in the same run proves each rule still catches its case (a bell, a beep, a
short high ping, a low bell, a tone in noise) and passes noise, a thud, a slap, a stapler and a creak. v0.15h's files under this check:
206 of 233 fail; the v0.15l render: 233 of 233 pass. `--list` writes
`docs/reference/sfx-list.md`: every sound with its old and new character and the check's numbers.

## Render

From the repository root:

```sh
uv run --quiet --with numpy --with soundfile python tools/sfx/render.py
```

- `--only de_klant block` renders only those (enemy ids, `block`, `player-hurt`).
- `--check` renders nothing and only checks the files that are there.
- `--list` also writes `docs/reference/sfx-list.md` (every sound, old vs new, with the numbers).

A new enemy type needs an entry in `VOICES` and a `tell_<name>` function; the script stops and
says so otherwise. Each file has a fixed seed (from its name) and a pinned Ogg serial, so a
re-render gives byte-identical files. Bump `RENDER_DATE` when the sounds change.

The check at the end decodes every file and fails on: no decode, not mono, NaN, a length
outside the range above, a true peak above -3 dBFS, a click at either edge, two identical files,
or more than 1.5 MB for all files together. Format: mono Ogg Vorbis, 22.05 kHz; every file starts
with 4 ms of silence (so the codec cannot click on a hard first transient).
