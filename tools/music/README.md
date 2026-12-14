# tools/music: procedural music for Theme B

`render.py` writes the Theme B (helpdesk) music to `themes/b_helpdesk/audio/music/`:
eighteen seamless 16-bar loops, one short stinger and `provenance.json`.

Since v0.9 (Mark, 14 Dec 2026, #68: "elke floor moet een ander muziek. Kamers met items of
canteen geen muziek (of anders). Floors na 8 pas de alien-sferen muziek") every floor band has
a loop of its own. Floors 1-8 are office techno, each with its own tempo, key, texture and the
sounds of that department. Floors 9-14 leave the building one step at a time and get the alien,
spacey music. Overtime floors replay their band's loop. Item rooms get a calm loop without
drums, and the canteen keeps its own. Boss and final-boss rooms keep their loops. Which band
plays which loop is set in `themes/b_helpdesk/theme.json` (`music`).

## Re-render

From the repository root:

```sh
uv run --quiet --with numpy --with soundfile python tools/music/render.py
```

- `--only server boss` renders only those tracks (`stinger` is a valid name too).
- `--check` renders nothing and only verifies the files that are there.
- `-v` prints the level of every bus while mixing.

A full render takes about seven minutes and roughly 600 MB of memory. Tracks are rendered
one at a time. Each track has a fixed seed, and the Ogg stream serial number is pinned, so
a re-render with the same script gives byte-identical files. If you change the music, bump
`RENDER_DATE` in the script.

At the end the script checks every file and prints a table. For each file it checks that
the file decodes, that the loop is exactly 16 bars long (to within 1 ms), that there are no
NaNs, that the true peak is at most -3 dBFS, that there is no jump at the loop point, and
that no two files are the same, that every file has a known style, and that all files together
stay under 7 MB (about 86 kbit/s per loop, at most 400 KB per file; the Vorbis compression level stays at or
below 0.9, because libsndfile's encoder can crash near 1.0). It exits non-zero if any
check fails.

## Tracks

Style is written into `provenance.json` per file: `office` (techno, floors 1-8), `sphere`
(alien and spacey, floors 9-14), `boss`, `calm` (canteen, item rooms) and `stinger`.
`tests/unit/test_music_floors.gd` reads it to prove that floors 1-8 never play a sphere loop.

| file | floor or room | BPM | key | style | character |
|---|---|---|---|---|---|
| `helpdesk.ogg` | 1 helpdesk | 122 | A minor | office | minimal techno, rolling bass, printer as percussion, fluorescent flicker |
| `openplan.ogg` | 2 open-plan office | 120 | D dorian | office | bouncy shuffle, mallet riff, colleagues murmuring behind the partitions, a squeaky chair, the stapler; somebody whistles the motif |
| `corporate.ogg` | 3 HR | 124 | A minor | office | chord stabs, clap on 2 and 4, desk-phone warble, typing ghosts |
| `marketing.ogg` | 4 marketing | 126 | E major | office | bright and upbeat: off-beat major-seventh stabs, bell arpeggio, slide-change swishes, a camera shutter, a marker on the board |
| `service.ogg` | 5 customer service | 123 | G minor | office | hold music turned techno: the motif on the intercom on repeat, the queue's pip, keypad beeps, ring-back tones, headset clicks |
| `server.ogg` | 6 server room | 126 | E minor | office | pumped rack hum, fan noise, squelchy resonant bassline, relays, LEDs |
| `board.ogg` | 7 boardroom | 118 | C minor | office | heavy and stately: driving eighth-note bass, brass-like chords, toms, the wall clock, the gavel, pen clicks; a dry room |
| `cloud.ogg` | 8 the cloud | 128 | F# minor | office | the busiest office floor: rolling bass, pumped saw stabs, upload chirps, a modem-like handshake, crushed data fills |
| `upper.ogg` | 9 top floor | 112 | E lydian | sphere | the first step out: softer kick, the lift's chime, lift-shaft hum, wide pads, slow bell arpeggio |
| `ascent.ogg` | 10 roof | 124 | D major | sphere | wide pads, filtered arpeggio, wind swells, softer kick |
| `strato.ogg` | 11 stratosphere office | 108 | B lydian | sphere | thin air: glassy bells, shimmering pad with tremolo, half-time kick, sub pulse, radio crackle |
| `orbit.ogg` | 12 orbit | 100 | F# whole-tone | sphere | weightless: broken kick, pulsing sub, arpeggio in threes against fours, a beacon, satellites passing (Doppler) |
| `deep.ogg` | 13 deep space | 118 | D minor | sphere | dark detuned pads, sub kick, bent tones, duct rumble |
| `conclave.ogg` | 14 congregation of the elder Greats | 84 | D phrygian | sphere | ritual drum, a wordless choir morphing between vowels, a beating drone, a gong, the motif as a slow chant |
| `boss.ogg` | boss rooms | 134 | G minor | boss | driven kick, 16th hats, pumping bass, rising siren pad, fast printer |
| `final.ogg` | final bosses (floors 8 and 14) | 140 | Bb | boss | double-time backbeat, dissonant stabs, droning cluster, bit-crushed fills every 4 bars |
| `canteen.ogg` | the canteen | 96 | Eb major | calm | lo-fi house, brushes, FM electric piano, coffee machine, vending hum |
| `supply.ogg` | item rooms (kind `treasure`) | 80 | F major | calm | no drums: a music box over a warm pad, soft low notes, the fluorescent tube far off |
| `stinger.ogg` | between loops | none | A | stinger | about 1.3 s, played between rooms whose loops differ; not a loop |

The eighteen loops must be imported with looping on (Godot import option `loop`). The stinger
must not loop.

### The motif

The run has one recurring motif, a four-note hold-music figure we wrote ourselves. In
semitones above the tonic it is `0, +7, +5, +10`. Its rhythm in beats is ¾, ¼, ½, 1. In A
the notes are A4, E5, D5, G5. It plays plainly through a tinny "intercom" voice in
`helpdesk`, `canteen`, `service` (on repeat: you are on hold) and the stinger. It is whistled in
`openplan`, a bright lead in `marketing`, a brass line in `board`, a clean square lead in
`cloud`, detuned and warped in `server`, given a gentle vibrato in `upper`, slowed and detuned
further in `ascent` and `orbit`, played on glass bells in `strato`, slowed and bent downwards in
`deep`, a slow vowel chant in `conclave`, a music box in `supply`, and in `final` it is the lead,
shadowed a semitone higher.

## Mix rules

- Loudness is about -16 LUFS integrated (`upper` -16.5; `strato`, `orbit`, `deep`, `conclave`
  -17; `canteen` -17.5; `supply` -18). The true-peak
  ceiling is -3 dBFS.
- The full mix has a -3 dB dip around 2-4 kHz to leave room for sound effects.
- Everything below 140 Hz is mono. Drones, hums and beds are high-passed at 45 Hz.
- Office textures are gated rhythmically and sit about 15 dB under the kick. The novelty
  hooks (phone, printer) play in at most about half of the bars.
- The oscillators are band-limited (PolyBLEP saws and squares).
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
as the repository. `provenance.json` records the BPM, bars, length, seed, date and encoder
settings for every file.
