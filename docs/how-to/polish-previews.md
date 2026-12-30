# Polish previews: one aspect, one exact preview, one word back

Mark's mail of 18 Dec 2026: "I think we need to polish a lot, work on good jokes and play test a
lot. Music, small animations, transformation/mutation visual harmony. Do we have mechanisms for
it? Otherwise start sending very exact previews for me to judge."

The tests, the bot and the fuzzer tell us the game works and is balanced. They cannot tell us
whether a joke lands, a loop gets on your nerves or a transformation looks like it belongs. That
is Mark's call, so every polish topic goes to him as a **preview**: small, exact, and answerable
in one word from a phone.

## What one preview is

| Part | What | Where |
|---|---|---|
| Topic | one aspect only: jokes, music, one animation set, the forms and mutations. Never two at once | the name, e.g. `jokes-1` |
| Build | the playable web build of the branch `preview/<topic>` | `https://preview-<topic>.roguelite-playtest.pages.dev/` (noindex, never the main site) |
| Clip | 20-40 s, mp4 (H.264 + AAC, sound on), the bot playing exactly the case to judge | `roguelite-<topic>.mp4` |
| Sheet | one PNG screen: the thing itself, readable without the game (lines in a table, stills side by side) | `roguelite-<topic>-sheet.png` |
| Judge list | 3-6 numbered points, each with what to look or listen for and the answer words | in the mail |
| Default | what happens without an answer | in the mail (the safe quality step; `waiting-on-mark` issue) |

A preview never changes `main` by itself: the branch merges only after his answer (or the default),
through the usual PR, review and green CI.

## Make one

1. Branch from `main`: `git switch -c preview/<topic>` (a worktree under `~/.worktrees`). Make the
   change. A preview may carry one extra commit marked `PREVIEW ONLY` that makes the topic show up
   at once (for example the new lines as the only lines in their pools, or the intercom early);
   that commit is dropped (reverted) before the merge.
2. **Clip**, on the agent host (Xvfb, memory-capped, no real-time capture, so the software renderer
   still gives a smooth 30 fps):

   ```sh
   tools/preview/capture.sh ~/.local/state/experiments/<dir>/roguelite-<topic>.mp4 30 --seed=KANTRFGH --god
   ```

   Every game flag works after the seconds (`--floor=N`, `--room=boss`, `--items=...`,
   `--character=...`, `--senior=T --transform`, `--hold-fire`, `--light-fx`: the light-and-particle overlay trial of v0.17's anim pass, off by default; on the Web `?lightfx=1`). `--audio` (set by the script)
   plays the music and the sound effects at their defaults with the bot; the player's settings are
   never read or written, and the character's own lines show (the bot's runs are quiet otherwise).
   The clip is the 480x270 grid at 3x (1440x810) with the sound brought to a normal level as a
   whole. ffmpeg comes from the `imageio-ffmpeg` wheel through `uv`. Several parts in one clip,
   each with the number Mark answers with:

   ```sh
   tools/preview/join.sh out.mp4 "1 Mike: 8 mutations" a.mp4 "2 Mike: Senior 5" b.mp4
   ```
3. **Stills** for the sheet: `--screenshot=path.png --frames=N` (4x, 1920x1080; under Xvfb as in
   `tools/art/screenshots.sh`).
4. **Outside eye** (cheap, before Mark sees it): `agy -p` from `/tmp` on the sheet and the lines
   (jokes: which fall flat, which explain themselves; visuals: what clashes). Fix what is clearly
   right, list the rest as "agy says" in the judge list.
5. **Start where the topic is.** A preview of floor 16 must not make Mark play fifteen floors
   first (his note on the lore preview, 28 Dec 2026: it "begint bij floor 1"). Do **not** use the
   balance file's `[debug] start_floor` for this: `Balance.debug()` ignores every debug knob in an
   exported build on purpose (god mode and one-hit kills must never ship), so the web build would
   still start on floor 1. Two ways that work in any build (`game/start_params.gd`):

   - **The address** (the Web build): `?floor=N` (1-99) starts every new run on floor N,
     `?seed=CODE` starts it on that seed, e.g.
     `https://preview-<topic>.roguelite-playtest.pages.dev/?floor=16&seed=KANTRFGH`. On a desktop
     the same goes as `--address=?floor=16`.
   - **`res://preview.cfg`** (the build's default, when the link must work without a parameter):
     one line `start_floor=16` in a file `preview.cfg` in the repository root, added in the
     branch's `PREVIEW ONLY` commit and dropped with it before the merge. The file is absent on
     the release branches; the export presets take it along when it is there.

   `?floor=16&seed=X` is **not** floor 16 of a full run on seed X: floors 2-15 are skipped, so the
   player arrives without the items, levels and money of those floors, and the seed's draws for
   them are never made. It is the same floor 16 for everyone who opens that link, which is what a
   preview needs. A `?seed=` that is not 8 seed characters is ignored and the HUD says so.

   A style slice (`docs/plans/art-overhaul.md`, one room in art style A or B, each after its own
   style frame) opens the same two ways: `?style=a` on the address, or a line `style=a` in
   `preview.cfg` next to `start_floor=1`.

   `preview.cfg` cannot reach a release: the tests fail when the file is committed on a branch
   that is not `preview/<topic>` (set `ROGUELITE_PREVIEW=1` to run them by hand on such a branch's
   worktree), the export refuses it on a tag or on `main`, and it marks a preview build with
   `preview.txt`, which `deploy-web.sh` refuses for the main site.

   The order is address, then `preview.cfg`, then floor 1 (`?floor=1` plays a preview build from
   the start). A session that starts on a later floor this way **writes no progress** (no file, no
   achievements) and the HUD says so in the bottom right corner ("Preview: started on floor 16,
   not saved"). A challenge keeps its own start floor (and is not saved either). Put the full link, parameters and all, in
   the mail.

   **Playtest kit** (Mark, 28 Dec 2026, on preview-lore4: "we zijn zo zwak dat we geen enkele
   enemy aankunnen. Kun je floor 16 seeden met overpowered stats en items?"). A later start skips
   the items and levels of the floors before it, so the hero arrives with a floor-1 build and
   dies in the first room. A line `kit=op` in `preview.cfg` (or `?kit=op` on the address; `?kit=off`
   switches the file's kit off) gives a run that starts on a later floor the kit of
   `game/playtest_kit.gd`: sixteen good items of floors 1-15 (more shots, homing, pierce, a
   blast, two helpers, the Onboarding transformation, stat items) and a boost as a perk, about a
   strong late run plus a margin. God mode is off; **G** or the touch button **GOD** switches it
   on and off. The HUD's corner names the kit and the god mode. Both the line and the address
   count **only in a build that carries `preview.cfg`** (`StartParams.kit`), so the guard above
   is the kit's guard too: a release has no such file and never opens the kit
   (`tests/unit/test_playtest_kit.gd`). A kit session writes no progress.

   Measure it with the bot: `godot --headless --path . --script res://tools/kit_probe.gd --
   --measure --seeds=6` (a full run in god mode: stats and items at floor 16) and `-- --seeds=8
   --human` (floor 16 from the kit, no god mode: cleared or died, health lost, the boss's
   seconds). 28 Dec 2026, 6 seeds: a full run reaches floor 16 at level 28 with ~30 items, max
   uptime ~16 (8 hearts), damage ~8, fire rate ~5, range ~440. The kit: uptime 24 (12 hearts),
   damage 8.1, fire rate 6.0, range 567, speed at its cap. The bot (`--human`) clears floor 16 and
   Azathoth on 8 of 8 seeds and loses about a sixth of its uptime per floor (boss ~60 s); without
   the kit it dies in the first room on 4 of 4.

   A preview build also carries its commit: the export adds `build=<sha>` to the workspace's
   `preview.cfg` on a `preview/<topic>` branch only, and the corner shows "Preview build <sha>"
   (the style slices: a badge "STIJL A · build <sha>" bottom left). An old build still open in a
   browser shows its old id.
6. **Build and deploy** the playable preview:

   ```sh
   gh workflow run export.yml --ref preview/<topic>
   tools/export/deploy-web.sh --preview=<topic>
   ```

   The script takes only a manual export run of the branch `preview/<topic>` and deploys it to
   the Pages branch `preview-<topic>`, never to `main`; the same noindex header as the main site.
7. **Mail** (the daily digest, or at once when it blocks a release): per preview the link, the
   clip, the sheet, the judge list and the default. Numbered, with the literal answer words.

## The judge list

One screen. Each point names exactly what to look at and when, so the answer is about the thing,
not about everything else in the clip:

```text
Preview jokes-1 (clip 0:00-0:32, sheet roguelite-jokes-1-sheet.png)
1. Lines 1-8 (the four characters): keep / cut per number, e.g. "keep 1-6, cut 7 8"
2. Lines 9-12 (intercom): keep / cut
3. Tone overall: SHARPER / OK / SOFTER
Default (no answer by <date>): the lines agy and I both rate keep go in; the rest are cut.
```

**Answer format** for Mark: one word per point, in order, e.g. `1 keep 2 cut7 3 ok`, or a single
word for the whole preview:

| Word | Means |
|---|---|
| `SHIP` | merge as it is |
| `TWEAK <what>` | merge after the named change, no new preview |
| `AGAIN` | a new preview of the same topic (what bothered him in a few words, if he has them) |
| `DROP` | throw it away |

## What we have, and what is missing

| Have | Checks | Says nothing about |
|---|---|---|
| Unit tests, schema, seed regression, theme guard (`tests/run_tests.gd`, CI) | it works, it is deterministic | feel |
| Synergy fuzzer (CI, 10 000 runs with `--long`) | no crash, no softlock, stability caps hold | whether a build is fun |
| Bot balance runs (`tools/tempo_probe.gd`, `floor_probe.gd`, `survival_probe.gd`; `docs/reference/tuning.md`) | pace, damage curve, death rates over 48 seeds x 4 characters | how it feels to a human hand |
| Sound checks (`tools/sfx/render.py --check` in CI, `tools/music/render.py`) | levels, lengths, edge clicks, the shot tells' clicks (v0.15c) | whether a loop annoys after ten minutes |
| Screenshots and art checks (`tools/art/screenshots.sh`, `compare.py`: greyscale, colour-blind) | readability, contrast | harmony between forms and mutations |
| agy reviews (code, text, images) | an outside eye, cheap | Mark's taste |
| Web audio probe (export CI) | the web build makes sound after a click | what it sounds like |
| **Previews** (this how-to) | Mark judges one aspect exactly | - |

**Missing, for feel:**

1. **Human playtests** beyond Mark: nobody else plays it. A playtest note template (what you did,
   where you died, what annoyed you, what made you laugh) and two or three outside players per
   playtest tag would give more than any probe.
2. **Joke review**: lines go in on our own judgement plus agy. No record of which lines landed.
   Previews of jokes in batches of ~20 with keep/cut per line, and a `cut` list in the text file's
   history so the same kind of line does not come back.
3. **Music review**: the loops pass level checks, but no one has judged them over a long session.
   A music preview per floor band (one clip each, 30 s of play with the loop) and a "skip" answer
   per loop.
4. **Animation and form review in motion**: stills exist; clips did not. The capture script fixes
   the tool; the review itself is the preview.
5. **Session-length annoyance**: sounds and lines that are fine once and grating the twentieth
   time (Mark's clicks were that). A 10-minute bot capture with sound, sped up, is a cheap check to
   add to a preview when the topic is audio.
