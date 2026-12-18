# Music direction (v0.15e)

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
| Beyond floor 8 (the climb out of the tower, 9-14) | glitchy, experimental, ambient horror | no steady beat: a beating drone and a breathing sub, bowed metal, a bending choir cluster, a heartbeat now and then, crackle, the motif as a ghost that drifts out of tune; the loop itself stutters (slices repeat, freeze and crush) | `beyond_static.ogg` | rendered and loaded, floors 9-14 keep their own loops until Mark has heard it |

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

## Next

1. Mark's verdict on the preview music-2 (a classic floor, the alt track, the beyond track):
   keep, darker, calmer, slower, or a new take per direction.
2. Beyond floor 8: once Mark likes `beyond_static`, a set per floor 9-14 in the same way as the
   classic floors (the space loops become the retired set).
3. Alt levels: a set per alt level once the levels exist (a design topic of its own).

## Rules (unchanged)

No samples: every sound is synthesised in `tools/music/render.py`. No borrowed melodies. No named
inspirations: no file, comment or doc names an artist, song, game or product as a reference.
Every file's provenance (generator, seed, date, BPM, style, loudness target) is in
`provenance.json`.
