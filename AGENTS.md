# AGENTS.md

Rules for every agent (Claude, agy/Gemini or any other) working in this repository. The full
assignment is `docs/spec.md`; when this file and the spec disagree, the spec wins and this file
gets fixed. How the work is split between agy and the Claude factory:
`docs/explanation/agy-and-factory.md`. Phases and what "done" means: `docs/reference/roadmap.yml`.

## Hard rules

1. **Originality (spec §0).** No names, characters, items, art, music, levels or UI taken from
   existing games. Everything is original.
2. **Concepts only, never content (Mark's general rule).** We may borrow *concepts* from other
   games (a mechanic, a structure, a genre convention). We never take their names, art, levels or
   text, and **player-facing text never names an inspiration**: no "like game X", no references
   to other games or studios in item names, flavor text, barks, tips, store pages or credits.
   Image prompts never name an existing game, studio or artist either.
3. **No gore (spec §0).** No blood, gore, bodily fluids, excrement or mutilation, in either
   theme. Enemies vanish in glitch pixels, static, sand or water vapour. In Theme B a defeated
   enemy is *freed*, not killed: the AI is pushed out and a confused colleague walks away.
   Text too (Mark, 14 Dec 2026, #62: "Nee, shit kan als curse word"): no bodily-fluid or poop
   humour in player text; swearing ("shit") is fine. One exception by Mark's own call (#38): the
   fridge note about stolen breast milk, written by us (concept only, no quoted line).
4. **Items are data (spec §6.5).** An item is a JSON file (plus, only when needed, a small
   script). Adding an item never requires a code change in the Core. Every item file is
   validated by the schema in CI. Status reactions are a data table too (spec §5.2).
5. **Deterministic seeds (spec §3, §11).** Every random draw goes through a seeded RNG stream
   (layout, loot, combat and visual are separate streams). Never call `randi()`, `randf()` or
   `randomize()` on the global RNG. The simulation runs on a fixed tick. The same 8-character seed
   gives the same layout and loot; the seed-regression test proves it.
6. **The Core knows no themes (spec §7).** Nothing under `core/` names a theme, loads a path
   under `res://themes/`, or holds theme text, sprites or audio. A theme is a folder of data,
   sprites, audio and translations. `tests/run_tests.gd` enforces the path part of this rule.
7. **Stability limits only (spec §5.4).** Overpowered is a feature. We cap only crashes,
   performance and softlocks: ~600 player projectiles (merge above that), recursion depth 3 for
   split/chain/spawn, 12 visible familiars. Every module passes the fuzzer. Diminishing returns
   are not caps: since v0.4 (Mark, 5 Dec 2026: "overpowered after floor 5 ... one shot je elke
   room") damage and health grow slower above a soft knee and familiars share their damage
   (`docs/reference/stats.md`), so the enemies' curve can keep up; every item still adds.
8. **Readability (spec §2.4, §11).** The player's hitbox and enemy projectiles stay readable at
   any chaos level. Enemy projectiles differ by *shape*, not only colour.
9. **Text in string tables, NL and EN from day one (spec §11).** No player-facing string in code
   or baked into images; text is rendered by Godot from the string tables: the game's UI in
   `game/i18n/ui.csv`, a theme's text in its text file (Theme B: `themes/b_helpdesk/text.json`,
   grouped so Mark can edit it by hand).
10. **Manageable chaos (Mark, 4 Dec 2026: "Items moeten echt RANDOM ... Manageble Chaos!").**
    Replayability is a code value: everything that makes one run differ from the next (the floor
    layout, which room is the treasure room, the weapons offered, drops, chest contents) is drawn
    from the run's seeded streams, never from a fixed list or a fixed order. Random, but
    reproducible: the same seed gives the same floor and the same offers (rule 5), so a run can
    be shared and a bug replayed. `docs/explanation/v0.2-plan.md` has the background.

## Working agreements

- **Engine:** Godot 4, version pinned in `.godot-version` (4.7.2-stable). GDScript first.
- **Tests:** `godot --headless --path . --script res://tests/run_tests.gd` locally and in CI
  (`.github/workflows/ci.yml`): the in-repo runner with the synergy fuzzer, schema validation,
  seed regression, theme guard and smoke test (`docs/reference/tests.md`, which also says why
  not GUT or gdUnit4). Keep Godot runs on the shared host memory-capped
  (`systemd-run --user --scope -p MemoryMax=2G -p MemorySwapMax=0 godot ...`).
- **One PR per change**, an independent review, merge on green. Update
  `docs/reference/roadmap.yml` in the same PR when a done-means item changes; an item is done
  only with evidence (a PR, a CI run, a doc).
- **Generated art** goes through the style guide and Mark's approval of the style frames before
  production (see `docs/explanation/agy-and-factory.md`). Every generated asset records its
  provenance (model, prompt, date, reference images) next to the file.
- **Mark's tweak files** (his mail of 7 Dec 2026): `themes/b_helpdesk/balance.cfg` (the balance
  knobs) and `themes/b_helpdesk/text.json` (all theme text), `docs/how-to/tweak-and-run.md`.
  Change a default in code (`Balance.KNOBS`, the constants in `core/`) only together with the
  same value in `balance.cfg`. The tests play the defaults, not the file.
- **Repository visibility:** public since 18 Dec 2026 (Mark: "Die repo moet public", #90). Any other new public place (a site, a store page) still needs his explicit "mag openbaar".
- **Secrets:** API keys live in the environment or OpenBao, never in the repo or in logs.
