# tools/music: procedural music for Theme B

`render.py` writes the Theme B (helpdesk) music to `themes/b_helpdesk/audio/music/`:
twenty seamless 16-bar loops (v0.17), the four stems of one of them, one short stinger and
`provenance.json`.

## What changed in v0.17, and why

Lore Q3 (`docs/plans/lore-q3.md` §5, §6.3 and §8): floor 16, the Hold Queue, and Azathoth's fight
play one loop of panpipe hold music of our own, in four stems, one per piper. In the queue the
loop gets louder per room; in the fight each silenced piper mutes its stem.

- `hold_queue.ogg` (style `hold`, 88 BPM, G major, 16 bars, 43.6 s): a panpipe lead (`panpipe()`:
  a sine with a weak third harmonic, breath round the pitch, a puff at the start, a late vibrato)
  plays our own tune, which opens on the run's motif in G; a second, lower panpipe answers; a
  round bass walks under a soft pad; under it a beating drone on G and D, a soft lounge beat
  (kick, a rim on a clave, a shaker) and tape hiss. The lead is a few cents sharp and the second
  piper a few cents flat, so they beat; two notes are a third of a semitone off; everything tonal
  is on one worn tape (`tape_warp`).
- **Stems** (`STEMS`): `hold_stem1` the lead, `hold_stem2` the counter-melody, `hold_stem3` the
  bass and the pad, `hold_stem4` the drone, the beat and the hiss. `Track.mix_stems()` mixes each
  part with its own echo and reverb send through one shared room, and `master(stems=)` puts every
  part through the mix's own chain (the EQ and the gain curves of the leveller, the loudness gain
  and the limiter computed on the full mix), so before Vorbis the four parts sum to the mix
  exactly. Each stem file is then raised to `TARGET_LUFS`, so it stands alone and passes the loop
  checks; `provenance.json` gives each stem its `mix_gain_db`, the gain that undoes the raise.
  **Play every stem at its `mix_gain_db`** (plus any fade): the four together are then the mix.
- The check decodes the mix and its stems, sums the stems at their `mix_gain_db` and fails the mix
  if the sum is more than 0.2 LU off (`STEM_SUM_LU`) or differs from it by more than -14 dB
  (`STEM_RESIDUAL_DB`; Vorbis's own noise between five separately coded files is about -18 to
  -21 dB, a stem left out shows as -10 dB or worse).
- A stem's Vorbis budget is 8.5 KB per second (`STEM_KB_PER_SECOND`), so the theme's music stays
  near 9.1 of its 9.5 MB.

## What changed in v0.15g, and why

Mark's answer of 19 Dec 2026 on preview music-2: "Muziek beter, maar het volume wisselt soms."
His other music answers stayed at their defaults (keep the classic set, the tempo is fine, keep
the alt track, and the beyond track becomes a set for floors 9-14).

- **One loudness.** Every loop (floors, boss and final, canteen and item room, the alt track) is
  rendered to -18 LUFS integrated (`TARGET_LUFS`); before, the targets ran from -15.5 to -18.5,
  and the estimate itself was 0.6-1.5 LU off a reference meter by a different amount per track.
  `lufs()` now uses the exact BS.1770 K-weighting (`k_weight()`); ffmpeg's ebur128 reads every
  file at -18.0 +- 0.1.
- **A leveller inside each loop** (`level()`, three passes, in `master()`): where the 3 s
  loudness strays more than 0.5 LU from the loop's own, the excess is turned down 4:1 by a gain
  that moves over seconds. The classic loops' quiet first half and loud second half, and the
  ambient loops' swells, were 3-9 LU apart; now 1.0-2.2 (5th to 95th percentile).
- **The checks** (`--check`, and CI since v0.15g) fail a loop more than 0.5 LU off the target
  (`LUFS_TOL`) or with a short-term spread over 5 LU (`MAX_ST_SPAN`); the table shows `span`.
- **Beyond floor 8 is a set** (`beyond()`, `BEYOND`): `beyond_upper` (floor 9, the track of the
  preview, same seed), `beyond_roof`, `beyond_strato`, `beyond_orbit`, `beyond_deep` and
  `beyond_conclave`, each with its own key, tempo (72-76 BPM, no steady beat), clusters, ghost
  motif, stutter pattern and one detail of the place (the lift's chime, wind, a radio, a
  satellite and a beacon, whispers, a gong and far drums). The v0.10 space loops (`upper` ...
  `conclave`, style `sphere`) are retired like the office loops: code kept, files gone.
- In the game (`game/music.gd`) a cleared room's muffle was a 2.5 dB dip (and on the desktop a
  low-pass at 2.4 kHz) that glided in over 1.2 s; it was a jump of 7 dB on the web. Since v0.15k
  (Mark, 21 Dec 2026: "Ik wil geen dempen na een lege kamer") there is none: one music level,
  and two different loops cross at equal power over 0.4 s.

## What changed in v0.15e, and why

Mark's mail of 18 Dec 2026: "Music maybe a tad slower? And this is what I envision: Classic
floors: melodic, emotional, heavy percussion, gothic tones. Alt level (we will need them sooner
or later): industrial, atmospheric, distorted, horror-inspired. Beyond floor 8: glitchy,
experimental, ambient horror." The plan is `docs/explanation/music-direction.md`.

- Every loop is 9 % slower (the BPM column below is the new tempo). The loops are written in
  bars and beats, so each stays exactly 16 bars and seamless.
- Floors 1-8 play the **classic** set: `classic()` with one set per floor (`CLASSIC`: key,
  progression and our own melody, lead voice, drums, one office detail), files
  `classic_<floor>.ogg`, style `classic`. New voices: `organ` (additive pipe ranks with a chiff
  and a tremulant) and `church_bell`.
- `alt_foundry.ogg` (style `alt`) for the alt levels and `beyond_static.ogg` (style `beyond`) for
  beyond floor 8 are rendered and loaded, but no band plays them yet.
- The v0.10 office loops of floors 1-8 are retired: their code stays (`RETIRED`), their files
  left the theme. `--only helpdesk` renders one again.
- Budgets: at most 500 KB per file (the slower loops run up to 53 s) and 9.5 MB in total.

Since v0.9 (Mark, 14 Dec 2026, #68: "elke floor moet een ander muziek. Kamers met items of
canteen geen muziek (of anders). Floors na 8 pas de alien-sferen muziek") every floor band has
a loop of its own. Floors 1-8 stay inside the office tower, and floors 9-14 leave it one step at
a time for space. Overtime floors replay their band's loop. Item rooms get a calm loop without
drums, and the canteen keeps its own. Boss and final-boss rooms have their own loops. Which
band plays which loop is set in `themes/b_helpdesk/theme.json` (`music`).

## What changed in v0.10, and why

Mark's mail of 14 Dec 2026: "Music more basement / primarily built around dark, cinematic, and
orchestral-rock–influenced soundscapes, blending horror atmosphere with intense boss music and
somber ambient textures. More variation. not all of the same".

v0.9 was office techno. Almost every loop was a four-on-the-floor kick between 100 and 140 BPM
with a synth bass, so the floors sounded alike. v0.10 re-renders every loop in a dark,
cinematic, orchestral-rock direction. Every floor gets its own instruments, key and tempo feel
(straight, triplet shuffle, half-time, march, double-time, or no beat at all), from 88 to 164
BPM:

- The office floors (1-8) keep their sounds (printer, clock, phone, stapler, hold music, relays)
  as horror details and get darker floor by floor, up to the orchestral rock of the cloud.
- The climb (9-14) is somber and sparse, then dark ambient horror, and ends in a ritual.
- The boss loops are orchestral rock.

For this, `render.py` got new voices (listed below). They are still synthesised from
oscillators, noise, envelopes and filters. File names, styles and the theme.json table did not
change.

## Re-render

From the repository root:

```sh
uv run --quiet --with numpy --with soundfile python tools/music/render.py
```

- `--only hold_queue` renders the Hold Queue's mix and its four stems (a stem has no name of its own).
- `--only classic_server boss` renders only those tracks (unknown names are an error; a retired name such as `helpdesk` renders that v0.10 loop) (`stinger` is a valid name too).
- `--check` renders nothing and only verifies the files that are there.
- `-v` prints the level of every bus while mixing.

A full render takes about fourteen minutes (v0.15g: the leveller's passes) and roughly 650 MB of memory. Tracks are rendered one at
a time. Each track has a fixed seed, and the Ogg stream serial number is pinned, so a re-render
with the same script gives byte-identical files. If you change the music, bump `RENDER_DATE`
(and `MUSIC_VERSION` for a new release) in the script.

At the end the script checks every file and prints a table. For each file it checks:

- the file decodes;
- the loop is exactly 16 bars long (to within 1 ms);
- there are no NaNs;
- the true peak is at most -3 dBFS;
- there is no jump at the loop point;
- no two files are the same;
- every file has a known style;
- no file is over 500 KB, and the active files together stay under 9.5 MB (v0.15e; a retired loop
  rendered on request does not count). The budget is about 86 kbit/s
  per loop. The Vorbis compression level stays at or below 0.9, because libsndfile's encoder
  can crash near 1.0.

It exits non-zero if any check fails.

## Tracks

Style is written into `provenance.json` per file: `classic` (floors 1-8, inside the tower, since
v0.15e), `sphere` (floors 9-14, out into space), `boss`, `calm` (canteen, item rooms), `alt` (the
alt levels), `beyond` (beyond floor 8), `hold` (v0.17: the Hold Queue and Azathoth, the mix and its
stems), `stinger`, and `office` for the retired v0.10 floor loops.
`tests/unit/test_music_floors.gd` reads it to prove that floors 1-8 never play a space loop.

| file | floor or room | BPM | key | style | character |
|---|---|---|---|---|---|
| `helpdesk.ogg` | 1 helpdesk | 102 | A minor | office (retired in v0.15e) | after hours: spiccato cellos and violas pulse in eighths (3+3+2), palm-muted guitar chugs creep in, low drums, trembling high violins, an impact; the fluorescent tube flickers, the printer clunks far off |
| `openplan.ogg` | 2 open-plan office | 87 | D minor | office (retired in v0.15e) | a triplet shuffle: creeping pizzicato strings, a woody mallet, low cellos, soft toms; the colleagues' murmur turns into whispering; a chair creaks, the stapler snaps like a trap |
| `corporate.ogg` | 3 HR | 120 | C# minor | office (retired in v0.15e) | a thriller: the clock ticks in eighths, staccato strings in sixteenths, a sub pulse, a half-time kick and snare, low brass swells, timpani, a braam; the phone rings low and far, somebody types |
| `marketing.ogg` | 4 marketing | 107 | E major, souring | office (retired in v0.15e) | glossy and hollow: a cold FM bell arpeggio and a glassy pad over a soft four-on-the-floor with big empty claps; then minor colours, a sagging arpeggio, an eerie high choir, low strings; camera shutters, slide swishes |
| `service.ogg` | 5 customer service | 82, half-time | G minor | office (retired in v0.15e) | on hold forever: lounge hold music (electric piano, the motif on the intercom on repeat) on a tape that warps more and more, over trembling dread strings, a slow heartbeat, ring-back tones |
| `server.ogg` | 6 server room | 127, half-time groove | E minor, phrygian stabs | office (retired in v0.15e) | industrial orchestral rock: dark double-tracked chugging guitars, a heavy half-time beat, machine percussion (struck pipes, relays, a press), a string ostinato, low brass, rack hum and fans |
| `board.ogg` | 7 boardroom | 84 | C minor | office (retired in v0.15e) | stately and heavy: a brass chorale, timpani with rolls, low strings marching in eighths, a light snare, a low choir; the wall clock, the gavel, an impact |
| `cloud.ogg` | 8 the cloud | 136 | F# minor | office (retired in v0.15e) | the most intense office floor, driving orchestral rock: rock drums with crashes and tom fills, a guitar riff, a sixteenth-note string ostinato, brass stabs, a choir, upload chirps that glitch |
| `upper.ogg` | 9 top floor | 80, half-time | E minor | sphere (retired in v0.15g) | the first step out, somber and wide: slow strings, a felted low piano, a far-off drum every four bars, the lift's chime, the shaft's hum, a little wind |
| `ascent.ogg` | 10 roof | 91 | D minor | sphere (retired in v0.15g) | wind and a long way up: violas pulse softly, wide strings swell over a pedal, toms like a heartbeat, high violins shimmer, a lone far-off horn |
| `strato.ogg` | 11 stratosphere office | 84, half-time | B minor, raised 4th | sphere (retired in v0.15g) | thin air, no drums: glassy bells in the distance, high string harmonics, a faint choir, a breathing sub, radio crackle |
| `orbit.ogg` | 12 orbit | 87 | F# whole-tone | sphere (retired in v0.15g) | weightless and lonely: bowed metal, a slow sub pulse, low strings in a bare tritone, plucked notes in threes against fours, satellites passing, a beacon, a muted horn |
| `deep.ogg` | 13 deep space | 82, no beat | D minor | sphere (retired in v0.15g) | dark ambient horror: beating drones and a rumble, bowed metal, impacts with long tails, a braam, a low choir cluster, whispers, bending tones, a slow heartbeat |
| `conclave.ogg` | 14 congregation of the elder Greats | 82 | D phrygian | sphere (retired in v0.15g) | a ritual: taiko drums gathering into an ensemble, sticks, a morphing choir, the motif chanted, a gong, a drone, a braam, low brass rising |
| `boss.ogg` | boss rooms | 142 | G minor | boss | intense orchestral rock: driving drums with a double-time middle, guitars in sixteenths with open power chords, off-beat brass stabs, a string ostinato, braams |
| `final.ogg` | final bosses (floors 8 and 14) | 149 | Bb against E | boss | the biggest and most dissonant: taiko and rock drums, guitars chugging a tritone, choir clusters, brass stabs and swells, a tremolo string cluster, impacts, crushed fills |
| `canteen.ogg` | the canteen | 80 | Eb major | calm | a breather that is slightly off: swung lo-fi, brushes, an electric piano on a worn tape with now and then a wrong note, vinyl crackle, the coffee machine, the vending hum, one low string note that should not be there |
| `supply.ogg` | item rooms (kind `treasure`) | 82, half-time | F minor | calm | no drums: a slightly out-of-tune music box on a worn spring over a dark pad of low strings, deep soft notes, the fluorescent tube far off |
| `classic_helpdesk.ogg` ... `classic_cloud.ogg` | 1-8 | 80-104 | one per floor | classic | the classic set, see `docs/explanation/music-direction.md` (key, progression, voice and drums per floor) |
| `hold_queue.ogg` | 16 the Hold Queue, and Azathoth | 88 | G major | hold | cheerful panpipe hold music of our own, slightly out of tune, over a beating drone, a soft lounge beat and tape hiss; the full mix of the four stems below |
| `hold_stem1.ogg` ... `hold_stem4.ogg` | the pipers of Azathoth's fight | 88 | G major | hold | stem 1 the lead panpipe, 2 the counter-melody, 3 the bass and the pad, 4 the drone, the beat and the tape hiss; each at -18 LUFS alone, played at its `mix_gain_db` they sum to `hold_queue.ogg` |
| `alt_foundry.ogg` | alt levels (not wired) | 84 | D phrygian | alt | industrial: struck pipes, a press, relays, a stamping kick, a gated noise snare, distorted low guitars on the half-step, a beating drone, bowed metal, a tremolo string cluster, the motif bent on a distorted lead |
| `beyond_upper.ogg` ... `beyond_conclave.ogg` | 9-14 (since v0.15g) | 72-76, no beat | one per floor | beyond | glitchy ambient horror: a beating drone and a breathing sub, bowed metal, a bending choir cluster, a heartbeat, crackle, the motif as a ghost out of tune; slices of the loop stutter, freeze and crush; one detail per floor (`BEYOND`). Floor 9's is the `beyond_static` of v0.15e (same seed) |
| `stinger.ogg` | not played since v0.15k | none | A | stinger | about 1.3 s, played between rooms whose loops differ until v0.15j: a low drum under the intercom motif; not a loop. Kept for a rollback (theme.json `music.stinger`) |

The loops must be imported with looping on (Godot import option `loop`). The stinger
must not loop.

### The voices

Everything is synthesised. These are the voices v0.10 added to `render.py`:

- `strings`: a bowed-string section. Per note there are a few players. Each is a band-limited
  saw with its own tuning, slow drift and delayed vibrato, plus bow noise, through a
  wooden-body filter. The tone opens with the bow pressure. Articulations: legato, swell,
  spiccato, pizzicato and tremolo.
- `brass`: a brass section. Saws with a little pulse, a lip scoop into the pitch and a soft
  drive. The brightness follows the envelope, and the sound goes through horn-like or
  trombone-like resonances. Sustained notes, swells and stabs.
- `guitar`: a distorted guitar. Power chords from detuned saws and a pulse, a pick transient, a
  palm mute (darker and shorter), an asymmetric waveshaper and a closed-cabinet-like band. It
  is played twice and panned apart for a double-tracked wall, or as single notes for a lead.
- `choir` and `whisper`: a wordless choir through vowel formants that morph over the chord, with
  breath. Whispering is breath noise through changing vowels.
- Cinematic percussion: `taiko` (big drums and toms), `timpani`, `rock_kit` (kick, `rock_snare`,
  hats, `crash` and toms), `metal_hit` (struck bars and pipes), `impact` (a sub drop, a drum and
  a noise burst that falls into a long dark tail), `braam` (a low brass blast) and
  `reverse_swell`.
- Dark beds: `drone` (beating and breathing, as long as the loop) and `bowed_metal`. `tape_warp`
  adds loop-safe wow and flutter to the hold music, the canteen and the music box.

### The motif

The run has one recurring motif, a four-note hold-music figure we wrote ourselves. In
semitones above the tonic it is `0, +7, +5, +10`. Its rhythm in beats is ¾, ¼, ½, 1. In A
the notes are A4, E5, D5, G5.

It plays through a tinny "intercom" voice in `helpdesk` (where the cellos answer it), in
`service` (on repeat, on a warping tape: you are on hold), in `canteen` (a little flat) and in
the stinger. Elsewhere it takes other guises:

- `openplan`: whistled, the second time bent and wrong;
- `marketing`: a glossy bell jingle, later sung slowly by the choir;
- `corporate`: on the horns, then on the violins;
- `server`: a distorted lead guitar;
- `board`: horns, then trumpets;
- `cloud`: trumpets and strings together;
- `upper`: a lone cello;
- `ascent`: a far-off horn, muted in `orbit`;
- `strato`: slow glass bells;
- `deep`: a bent ghost voice;
- `conclave`: chanted by low and high voices;
- `boss`: brass stabs and high strings;
- `supply`: the music box;
- `final`: the brass lead, shadowed a semitone higher by the choir.

## Mix rules

- Loudness: -18 LUFS integrated for every loop since v0.15g (`TARGET_LUFS`, exact BS.1770
  K-weighting), with the slow leveller inside each loop (`level()`); before v0.15g the targets
  ran from -15.5 (boss, server, cloud) to -18.5 (supply). The stinger is mastered to the same
  target and played 4 dB under the loops. The true-peak ceiling is -3 dBFS.
- The full mix has a -3 dB dip around 2-4 kHz to leave room for sound effects.
- Everything below 140 Hz is mono. Drones, hums and beds are high-passed at 45 Hz.
- Office textures are horror details now: sparse, far off (more reverb) and well under the
  music. The novelty hooks (phone, printer, stapler) play in only a few bars.
- The oscillators are band-limited (PolyBLEP saws, squares and pulses).
- Loops are built circularly. Reverb and delay tails that run past the end land on the
  start, so the loop point has no click.

## Rules for this folder

- **No samples.** Every sound is synthesised in `render.py` from oscillators, noise and
  envelopes. Nothing is downloaded or recorded.
- **No borrowed melodies.** All patterns, riffs, chords and the motif are written here.
  None are taken from existing songs, games, jingles or devices.
- **No named inspirations.** File names, comments, this README and `provenance.json` never
  name an artist, song, game, product or piece of gear as a reference.

## Licence

The output is original. It is rendered by `tools/music/render.py` and has the same licence
as the repository. `provenance.json` records the BPM, bars, length, seed, date, music version
and encoder settings for every file.
