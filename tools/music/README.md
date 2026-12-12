# tools/music: procedural music for Theme B

`render.py` writes the Theme B (helpdesk) music to `themes/b_helpdesk/audio/music/`:
eight seamless 16-bar loops, one short stinger and `provenance.json`.

## Re-render

From the repository root:

```sh
uv run --quiet --with numpy --with soundfile python tools/music/render.py
```

- `--only server boss` renders only those tracks (`stinger` is a valid name too).
- `--check` renders nothing and only verifies the files that are there.
- `-v` prints the level of every bus while mixing.

A full render takes about two minutes and roughly 600 MB of memory. Tracks are rendered
one at a time. Each track has a fixed seed, and the Ogg stream serial number is pinned, so
a re-render with the same script gives byte-identical files. If you change the music, bump
`RENDER_DATE` in the script.

At the end the script checks every file and prints a table. For each file it checks that
the file decodes, that the loop is exactly 16 bars long (to within 1 ms), that there are no
NaNs, that the true peak is at most -3 dBFS, that there is no jump at the loop point, and
that all files together stay under 3 MB. It exits non-zero if any check fails.

## Tracks

| file | BPM | used for |
|---|---|---|
| `helpdesk.ogg` | 122 | first office floors: minimal techno, rolling bass, printer as percussion, fluorescent flicker |
| `corporate.ogg` | 124 | HR / marketing / customer service: chord stabs, clap on 2 and 4, desk-phone warble, typing ghosts |
| `server.ogg` | 126 | server room / boardroom / cloud: pumped rack hum, fan noise, squelchy resonant bassline, relays, LEDs |
| `ascent.ogg` | 124 | quarter 2 (roof, stratosphere, orbit): wide pads, filtered arpeggio, wind swells, softer kick |
| `deep.ogg` | 118 | deep space / final congregation: dark detuned pads, sub kick, bent tones, duct rumble |
| `boss.ogg` | 134 | boss rooms: driven kick, 16th hats, pumping bass, rising siren pad, fast printer |
| `final.ogg` | 140 | final bosses: double-time backbeat, dissonant stabs, droning cluster, bit-crushed fills every 4 bars |
| `canteen.ogg` | 96 | canteen and shop: lo-fi house, brushes, FM electric piano, coffee machine, vending hum |
| `stinger.ogg` | none | about 1.3 s, played between rooms whose tempos differ; not a loop |

The eight loops must be imported with looping on (Godot import option `loop`). The stinger
must not loop.

### The motif

The run has one recurring motif, a four-note hold-music figure we wrote ourselves. In
semitones above the tonic it is `0, +7, +5, +10`. Its rhythm in beats is ¾, ¼, ½, 1. In A
the notes are A4, E5, D5, G5. It plays plainly through a tinny "intercom" voice in
`helpdesk`, `canteen` and the stinger. It is detuned and warped in `server`, slowed and
detuned further in `ascent`, slowed and bent downwards in `deep`, and in `final` it is the
lead, shadowed a semitone higher.

## Mix rules

- Loudness is about -16 LUFS integrated (`deep` -17, `canteen` -17.5). The true-peak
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
