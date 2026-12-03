# agy and the factory: who makes what

Proposal, 2 December 2026. Status (3 December 2026): agy is signed in with Mark's Google AI Ultra
subscription (see the sign-in table); the style guide (`docs/explanation/style-guide-b.md`) and
three style-frame directions (`art/style-frames/`) are made, and Mark chose direction A, crisp
pixel art, on 3 December 2026. The model sheets (`art/model-sheets/`) and the projectile sprites
(`art/projectiles/`) are the first production references.

Mark asked for two things with this spec: work *with* Google's agent CLI (agy), and art that is
visibly better than in our earlier projects ("zou beter moeten zijn"). Our earlier games were
drawn by code agents as SVG and CSS shapes. That is consistent and cheap, but it looks
programmer-made. This proposal gives the visual work to an image model and keeps the code where
our tests and reviews already work.

## 1. What agy is and how we run it

- **agy is the Antigravity CLI**, Google's terminal coding agent (the terminal side of the
  Antigravity app). It replaced the Gemini CLI, which Google has wound down; Gemini CLI
  extensions became Antigravity *plugins*. It runs Gemini models (and, on the subscription, some
  partner models), edits files, runs commands, supports skills, MCP servers and plugins, and has
  a non-interactive mode (`agy -p "..."`, `--output-format json`).
- **Google AI Studio** is the web console for the Gemini API. Its role here: it is where an API
  key is made and billed. The key works both for agy (API-key mode) and for calling the image
  models directly.
- **"Plugins"** in Mark's mail most likely means Antigravity plugins (`agy plugin install ...`,
  from the official and partner marketplaces, or a GitHub URL). Community plugins and skills for
  "Nano Banana" image generation exist; we do not need them: agy has a native `generate_image`
  tool, and every step after generation (cut-out, text, compositing) is our own reviewed script
  (`art/style-frames/compose.py` for the frames, `tools/` from M2).
- **Installed** on the agent host: version 1.5.22 by Google's installer (SHA512 checked by the
  installer) at `~/.local/opt/agy/agy`, called through the keyring wrapper `~/.local/bin/agy`
  (see the sign-in table). It updates itself; an update that reinstalls `~/.local/bin/agy`
  needs the wrapper put back.

### Sign-in on a headless host

| Way | Billed to | Works here? |
|---|---|---|
| Gemini API key (`GEMINI_API_KEY` plus `"modelProvider": "gemini"` in `~/.gemini/antigravity-cli/settings.json`) | the AI Studio project's billing (pay per use) | **yes**; meant for headless and CI |
| Google sign-in (OAuth, Mark's AI Pro/Ultra subscription) | the subscription quota | **yes, since 3 December 2026**: agy keeps the session in the OS keyring (Secret Service over D-Bus); a wrapper at `~/.local/bin/agy` starts a D-Bus session with an unlocked user-space gnome-keyring, so the Ultra login works headless. The quota refreshes every few hours |
| Application Default Credentials (`gcloud`, `AGY_ADC_AUTH=true`) | a Google Cloud project | possible, but needs gcloud and a Cloud project; no gain over the API key |

**Now in use: the Ultra sign-in**; the style frames were made with it. The original proposal
(2 December) was an API key: it was the only way that worked headless then, it is a single value
Mark can send, and the same key drives the image model. The subscription (Ultra) does not cover
API-key use; Google says there is no bring-your-own-key on the subscription either. If Mark
wants the subscription quota instead, someone with root installs `gnome-keyring` and
`libsecret-tools` on the LXC and we do one URL-and-code round trip together.

### Cost

Image output is pay-per-image on the paid tier; the free tier has no image output (AI Studio
pricing page, checked 2 Dec 2026):

| Model id | Name | Per image (1K) |
|---|---|---|
| `gemini-nano-banana-2.1` | Nano Banana 2.1 (default for exploration and sprites) | $0.034 (batch $0.017) |
| `gemini-3.1-flash-lite-image` | Nano Banana 2 Lite (cheap variations) | $0.034 |
| `gemini-3-pro-image` | Nano Banana Pro (style frames, hard compositions) | $0.134 |

A style-frame round (three directions, about 40 images, mostly Pro) costs roughly $5. The
vertical slice's art (30 item icons, 10 enemies with frames, 2 bosses, one tileset, UI pieces,
with rejects about 400 images) costs roughly $15 to $40. Text use by agy is billed per token on
top, but we use agy for art direction, not for the game code. We propose a monthly spend cap of
€25 on the AI Studio project.

## 2. Who does what

| Work | Who | Why |
|---|---|---|
| Style guide for Theme B (palette, resolution, outline, light, readability rules, prompt rules) | factory drafts, Mark approves | the rules the image model must follow; written before any asset |
| Style frames: mock gameplay screenshots of the Helpdesk floor | agy / Gemini image model | exploration is what image models do best |
| Sprites, tiles, item icons, UI frames, VFX sheets | Gemini image model, driven by our script, with the approved frames as reference images | consistency comes from reference images plus the style guide |
| Post-processing: cut-out, palette quantising, pixel-grid snap, slicing into atlases, Godot import | factory (Claude agents), scripts in `tools/` | deterministic, reviewable, in CI |
| Godot code: Core, projectile pipeline, items as data, schema, rooms, HUD | factory | our tests, reviews and CI are built around this |
| Tests: fuzzer, schema validation, seed regression, balance report | factory | spec §11 |
| Item names, flavor text, barks (NL and EN) | factory drafts, a second model may suggest, Mark approves tone | spec §2.5; the originality rule applies |
| Visual review of each asset batch against the quality bar | factory first pass, Mark the final word on frames and key art | see §4 |

agy works in its own branch and only on `assets/`, `art/` and the art docs; it does not touch
`core/`, `themes/*/data` or tests. Two coding agents in one code base produce two styles; we keep
one. Everything agy makes comes in through a PR like anything else.

## 3. The visual pipeline

1. **Style guide** (`docs/explanation/style-guide-b.md`): base resolution (proposal: 640x360,
   integer-scaled to 1280x720 and 1920x1080), palette (an office palette that drains to cold
   cyan and violet as Sanity drops), outline and light direction, sprite sizes (decided with direction A, style guide §10: player 36 high,
   adults 44-46, bosses up to 128), the readability rules of spec §2.4 and §11 (player hitbox
   always visible, enemy projectiles distinct by shape), and the prompt rules (never name a game,
   studio or artist; no text baked into images; no gore).
2. **Style frames, three directions** for the Helpdesk: for example (a) crisp pixel art with a
   limited palette, (b) clean hand-painted 2D with thick outlines, (c) flat vector with a CRT and
   glitch post-effect. Per direction: one gameplay frame with the HUD (uptime bars, the cloud
   invoice "Verbruik deze maand: € 0,00"), one enemy line-up (the Customer, the Project Manager,
   the Scrum Master, the Intern), one item-icon row, and the death screen as an error message.
3. **Mark chooses** one direction (or a mix). Only then production starts.
4. **Production** with the chosen frame as reference image: sprites and tiles in batches, each
   batch post-processed by `tools/` scripts into atlases, with a provenance file per asset
   (model id, prompt, date, reference images, who approved).
5. **In engine**: the batch is placed in a test room; a screenshot (Godot with a real renderer in
   CI under Xvfb) goes with the PR, so the review judges the asset in the game, not on a white
   background.

## 4. The quality bar and how we judge it

"Better than before" is made concrete as a checklist. A batch passes only when every line holds:

1. **Readable in motion:** at 1280x720, in a frame with 200 projectiles, the player and every
   enemy projectile are found within a second; still true in greyscale and with a
   deuteranopia/protanopia simulation.
2. **One hand:** the same palette, outline, light direction and pixel density across all sheets;
   no asset looks like it came from a different game.
3. **Silhouette first:** every enemy is recognisable as a black silhouette; the archetype (the
   Customer, the Scrum Master) reads without its label.
4. **Tone:** dry office humour with cosmic dread, made by light, distortion and UI, never by
   gore; Theme B stays PEGI 16, nothing in Theme A frightens a seven-year-old.
5. **Original:** nothing resembles a known game's character, item or UI; prompts never name one.
6. **Clean technique:** transparent background, on the pixel grid, no smeared AI artefacts (extra
   fingers, melted text, noise halos), no text baked into images (UI text is rendered by Godot).
7. **Consistent with the approved frame:** placed next to it, the asset belongs.

**Who decides:** the factory checks lines 1, 2, 6 and 7 itself (contact sheet, greyscale and
colourblind renders, a screenshot in the test room) and rejects before Mark sees anything.
**Mark approves the style frames before any production**, and after that the first batch of each
kind (enemies, items, tiles, UI) by mail with a contact sheet. Later batches of an approved kind
go through the factory review unless Mark asks to see them.

## 5. Tools on the agent host

- `agy` 1.5.22 at `~/.local/opt/agy/agy`, called through a wrapper at `~/.local/bin/agy` that
  starts a D-Bus session with an unlocked gnome-keyring, so the Ultra OAuth login works headless
  (3 December 2026). The style frames were made with agy's native `generate_image` tool on that
  subscription; no API key was needed for them.
- Godot 4.7.2-stable (official Linux x86_64 build, SHA512 checked against the release's
  `SHA512-SUMS.txt`) at `~/.local/opt/godot/`, linked as `~/.local/bin/godot`;
  `godot --headless --version` prints `4.7.2.stable.official.ed1daf0bf`.
- Export templates 4.7.2-stable (official `.tpz`, SHA512 checked, 3 December 2026): only the
  Linux x86_64, Windows x86_64 and Web templates are kept, 433 MB of the 1.3 GB set, in
  `~/.local/share/godot/export_templates/4.7.2.stable/`. CI fetches its own copy
  (`.github/workflows/export.yml`); how to export and play: `docs/how-to/playtest.md`.
- The host is shared (4 CPU, 10 GB): image generation runs remotely at Google, so it costs the
  host almost nothing; Godot rendering and screenshots run in CI, not here.

## 6. Open decisions for Mark

1. The key (issue #1). Overtaken: agy runs on Mark's Ultra sign-in since 3 December 2026 and the
   style frames were made with it. An API key is only needed if production volume outgrows the
   Ultra quota; Mark can close the issue or keep it for that case.
2. The art direction: decided by Mark on 3 December 2026, direction A (crisp pixel art), with
   item-driven object projectiles (style guide §4). Our recommendation had been B; Mark chose A.
   Next: the first batch (model sheets, projectile sprites) waits for his approval; M1 starts with
   these sprites.
