# Music direction (v0.15e, v0.15g, v0.15k)

Mark's mail of 18 Dec 2026, on preview music-anim-1 (issue #93):

> Music maybe a tad slower? And this is what I envision: Classic floors: melodic, emotional,
> heavy percussion, gothic tones. Alt level (we will need them sooner or later): industrial,
> atmospheric, distorted, horror-inspired. Beyond floor 8: glitchy, experimental, ambient horror.

This page is the plan for the run's music from here on. The how (voices, mix rules, the render
and its checks) is in `tools/music/README.md`; the files and their provenance are in
`themes/b_helpdesk/audio/music/`.

## The three directions

| Where | Direction | What that means in our synth | Track(s) | Status |
|---|---|---|---|---|
| Classic floors (1-8, the office tower) | melodic, emotional, heavy percussion, gothic tones | a sung melody that comes back (soft and low in bars 1-8, an octave up over the full ensemble in bars 9-16); harmonic minor with a major dominant; a pipe organ, a low choir, a church bell at the top of each half; heavy drums (big taiko, timpani and snare as a march, or a rock kit), tom fills into each half; low brass swells, spiccato strings; one office sound per floor stays as a far-off horror detail | `classic_<floor>.ogg`, one per floor | in the game since v0.15e |
| Alt levels (do not exist yet) | industrial, atmospheric, distorted, horror-inspired | a machine pulse (struck pipes, a press, relays), a kick that stamps, a gated noise snare, distorted low guitars on a phrygian half-step, a beating drone and bowed metal as the room, a tremolo string cluster, the run's motif bent on a distorted lead | `alt_foundry.ogg` | rendered and loaded, no band plays it |
| Beyond floor 8 (the climb out of the tower, 9-14) | glitchy, experimental, ambient horror | no steady beat: a beating drone and a breathing sub, bowed metal, a bending choir cluster, a heartbeat now and then, crackle, the motif as a ghost that drifts out of tune; the loop itself stutters (slices repeat, freeze and crush) | `beyond_<floor>.ogg`, one per floor 9-14 | in the game since v0.15g (Mark's default on music-2: KEEP, then a set per floor) |

Boss rooms, the final bosses, the canteen and the item rooms keep their v0.10 loops (9 % slower).

## Tempo

"A tad slower": every loop is 9 % slower than in v0.10 (helpdesk 112 to 102 BPM, boss 156 to 142,
and so on). The loops are written in bars and beats, so a loop stays exactly 16 bars and stays
seamless; `render.py` checks length and seam for every file. The classic set sits between 80 and
104 BPM, the alt track at 84 and the beyond track at 72 (its pulse is felt, not played).

## One loop per floor

Mark's rule of 14 Dec 2026 (#68: "elke floor moet een ander muziek") stays: the classic direction
is one composer (`classic()` in `tools/music/render.py`) with a set per floor, so no two floors
sound alike:

| Floor | File | Key | BPM | Progression | Melody voice | Drums | Office detail |
|---|---|---|---|---|---|---|---|
| 1 Helpdesk | `classic_helpdesk.ogg` | A minor | 92 | i VI III VII i iv V V | choir | taiko | the fluorescent tube |
| 2 Open-plan | `classic_openplan.ogg` | D minor | 84 | i iv VI V i VII VI V | solo violin | taiko | whispering |
| 3 HR | `classic_corporate.ogg` | C minor | 100 | i VII VI VII i III iv V | horn | timpani march | the clock |
| 4 Marketing | `classic_marketing.ogg` | E minor | 88 | i i VI VI iv iv V V | bells | taiko | a camera shutter |
| 5 Customer service | `classic_service.ogg` | G minor | 80 | i VI III VII i iv V V | organ | taiko | the ring-back tone |
| 6 Server room | `classic_server.ogg` | B minor | 104 | i iv VI V i VII VI V | distorted lead guitar | rock kit | relays |
| 7 Boardroom | `classic_board.ogg` | F minor | 86 | i VII VI VII i III iv V | organ | timpani march | the gavel |
| 8 The cloud | `classic_cloud.ogg` | F# minor | 100 | i i VI VI iv iv V V | strings | rock kit | upload chirps |

The four melodies are our own (`MELODIES` in `render.py`), one per progression, written for this
direction; none is taken from an existing piece.

## Retired, not deleted

The v0.10 office loops of floors 1-8 (`helpdesk`, `openplan`, ... `cloud`) left the theme folder:
the classic set took their floors, and keeping both would have grown the web download by about
3 MB for files no floor plays. Their code stays in `render.py` (`RETIRED`);
`--only helpdesk` renders one into the theme folder again; to play it, add it to `theme.json`
`music.tracks`, point the floor at it in `music.floors`, and import it with `loop=true`. Rolling the whole change back is the revert of the
v0.15e PR, or the web build of v0.15d.

## v0.15g: one loudness, and the beyond set

Mark's answer on preview music-2 (19 Dec 2026): "Muziek beter, maar het volume wisselt soms."
M1-M4 stayed at their defaults: KEEP the classic set, the tempo is OK, KEEP the alt track, KEEP
the beyond track and make it a set for floors 9-14.

Where the volume changed, and what was done:

| Cause | Measured (ffmpeg ebur128) | Now |
|---|---|---|
| Different loudness per loop: floor -17.4, boss -16.7, item room -19.4, beyond -18.9 LUFS | 2.7 LU between loops | every loop -18.0 +- 0.1 LUFS (`TARGET_LUFS`, exact K-weighting) |
| Inside a loop: the classic floors' soft first half and full second half; the ambient swells | 3-9 LU (3 s loudness, 5th-95th percentile) | 1.3-1.5 LU classic, 1.6-2.2 beyond, 1.0-1.4 the rest (`level()`, checked in CI) |
| A cleared room: the music stepped down 7 dB on the web (900 Hz low-pass on the desktop) at the moment the doors opened, and back up at the next fight | a 7 dB jump | a 2.5 dB dip (and a 2.4 kHz low-pass on the desktop) that glides over 1.2 s (`game/music.gd`); since v0.15k none at all |

The beyond set (`beyond()` in `render.py`, `BEYOND`): one loop per floor 9-14, 72-76 BPM with no
steady beat, each in its own key with its own clusters, ghost motif and stutter pattern, and one
detail of the place: the lift's chime (9, the track of the preview), wind (10), a radio cutting in
and out (11), a satellite passing and a beacon (12), whispers (13), a gong and far drums that never
become a beat (14). The v0.10 space loops are retired like the office loops (code kept,
`--only upper` renders one again).

## v0.15k: one level, nothing between rooms

Mark's answer on polish-3 (21 Dec 2026): "Ik wil geen dempen na een lege kamer. Wanneer heb ik dat
gevraagd? Zodra een lege kamer gedempt is, krijg je een verschil met de volgende kamer."

He never asked for it: the muffle came in with v0.8 as our own idea and v0.15g only made it
smaller. It is gone, with everything else that moved the music's level between rooms:

| Was | Now |
|---|---|
| a cleared room: a 2.5 dB dip and (desktop) a 2.4 kHz low-pass, gliding over 1.2 s | nothing: the music stays where it was |
| a switch of loops (item room, canteen, boss): the old loop fades over 0.35 s, a 1.3 s stinger on top, the new loop after 0.45 s | an equal-power crossfade of 0.4 s, no stinger, no gap (`CROSSFADE`) |

Only the player's volume and mute in the settings move the Music bus. `stinger.ogg` stays on disk
for a rollback (theme.json `music.stinger` and the v0.15j `game/music.gd`).
`tests/unit/test_music_web.gd` checks that a cleared room leaves the bus alone and that the two loops
keep one power through the crossfade.

## Next

1. Alt levels: a set per alt level once the levels exist (a design topic of its own).
2. Mark's ear on the beyond set over a longer climb (floors 9-14), and on the even loudness.

## Rules (unchanged)

No samples: every sound is synthesised in `tools/music/render.py`. No borrowed melodies. No named
inspirations: no file, comment or doc names an artist, song, game or product as a reference.
Every file's provenance (generator, seed, date, BPM, style, loudness target) is in
`provenance.json`.
