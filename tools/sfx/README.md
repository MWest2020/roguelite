# tools/sfx: procedural sound effects for Theme B (v0.11)

Mark's mail of 15 Dec 2026 asked for "geluidseffecten per enemy". `render.py` writes three
sounds per enemy type in `themes/b_helpdesk/enemies.json` to `themes/b_helpdesk/audio/sfx/`:

| File | When | Shape |
|---|---|---|
| `<id>-tell.ogg` | the wind-up before an attack: the cue to read and dodge | the loudest; 0.25-0.5 s (bosses 0.4-0.8 s), a pitch and rhythm of its own per type |
| `<id>-hit.ogg` | the enemy takes a shot | short and dry, about 10 dB under the tell; 60-140 ms (bosses up to 160 ms) |
| `<id>-death.ogg` | the enemy is freed | the type's timbre stutters and crushes into static, then a soft falling tone of relief; 0.3-0.7 s (bosses 0.5-1.0 s) |

Plus `block.ogg` (a player shot stopped by a shield) and `player-hurt.ogg`. `<id>` is the id
from `enemies.json` with its underscores (`de_klant-tell.ogg`).

Every sound is made in the script from oscillators, noise, envelopes and filters: no samples, no
downloaded sounds, nothing modelled on another game. No gore and no body sounds: a freed
colleague dissolves into glitch and static. The character of each type (a bicycle bell for the
mail carrier, gavel knocks for the lawyer, a gong for the CEO, ...) is in `STYLE` in the script
and in `provenance.json` next to the files.

## Render

From the repository root:

```sh
uv run --quiet --with numpy --with soundfile python tools/sfx/render.py
```

- `--only de_klant block` renders only those (enemy ids, `block`, `player-hurt`).
- `--check` renders nothing and only checks the files that are there.

A new enemy type needs an entry in `VOICES` and a `tell_<name>` function; the script stops and
says so otherwise. Each file has a fixed seed (from its name) and a pinned Ogg serial, so a
re-render gives byte-identical files. Bump `RENDER_DATE` when the sounds change.

The check at the end decodes every file and fails on: no decode, not mono, NaN, a length
outside the range above, a true peak above -3 dBFS, a click at either edge, two identical files,
or more than 1.5 MB for all files together. Format: mono Ogg Vorbis, 22.05 kHz; every file starts
with 4 ms of silence (so the codec cannot click on a hard first transient).
