# Playtest builds

To tweak the balance or the text yourself and run the game locally from the repository, see
[tweak-and-run.md](tweak-and-run.md) (in Dutch).

Three builds of the current game: **Web** (the easiest: a browser tab), **Windows x86_64** and
**Linux x86_64**. All three come from `export_presets.cfg` and the workflow
`.github/workflows/export.yml`.

## Play in the browser

1. Open <https://roguelite-playtest.pages.dev/>. There is no login: anyone with the link can play.
2. The game loads (about 10 MB). The first screen explains the story in three lines and shows
   the controls of your device (keyboard and mouse, or touch). Click into the page, then press
   any key or button to start.
   After a new deployment, reload the page (the same link) to get the new build.

Chrome, Edge, Firefox and Safari 16.4 or later. It runs on the GPU (WebGL 2). F11 or the
browser's own full-screen mode gives the 4x pixel grid on a 1080p screen.

**Public, but not indexed.** Until 4 December 2026 the site sat behind a Cloudflare Access login
for Mark's two addresses, because a new public site needs his explicit OK. On 4 December he gave
it ("Ja joh. gooi open makkelijker voor testers"), so the Access app was removed and anyone with
the link can play. The repository stays private. `tools/export/deploy-web.sh` adds an
`X-Robots-Tag: noindex, nofollow` header to every response (and on purpose no robots.txt
`Disallow`, which would stop crawlers from ever seeing that header), and after each deployment
checks that the site answers 200 with an `X-Robots-Tag: noindex` header.

## Play on Windows or Linux

1. Download the zip, from either source:
   - **a tagged build** (`playtest-*`): the
     [releases page](https://github.com/MWest2020/roguelite/releases) of the private repository,
     signed in to GitHub;
   - **any export run**: the [export workflow runs](https://github.com/MWest2020/roguelite/actions/workflows/export.yml),
     open a run, then the artifacts `roguelite-windows-x86_64` or `roguelite-linux-x86_64` at the
     bottom.
2. Unzip. Windows: run `roguelite.exe`. The build is not signed, so SmartScreen warns once:
   click "More info", then "Run anyway". Linux: `chmod +x roguelite.x86_64 && ./roguelite.x86_64`.

The window opens full screen. F11 switches to a window.

## The start (v0.12)

Mark, 15 Dec 2026: "we should start having a proper game menu to start. Press start. Select 1/3
save games. Choose a character or view achievements. Maybe have some challenges."

1. **Title:** the game's name over an office after hours. Any key, click, tap or pad button clocks
   in.
2. **Personnel files** (three save slots, kept on this computer or in this browser, never online):
   each file shows its character, runs, best floor, achievements, challenges done and the day of
   the last shift; an empty one says so. Left/right (or a tap) picks one, Enter (or a tap on it)
   opens it: an empty file starts a new one. **Delete** or **X** (pad: Y, touch: the SHRED button
   under a file) shreds a file, after a question whose answer starts on "No, keep it": you have to
   move to "Yes, shred" and confirm. Progress from before v0.12 is in file 1.
3. **Main menu:** Start shift, Challenges, Achievements (the achievements page of the pause menu,
   for this file), Options (the usual options panel), Other file.
4. **Start shift** shows the three characters with their stats (pips against the base: speed,
   damage, fire rate, range, uptime) and start item. Left/right picks, Enter starts. The file
   remembers the character. Then the run's first screen (the story and the controls) waits for a
   key as before.
5. **Challenges:** a run with a fixed seed or a changed rule, then the character pick. Done ones
   get a tick in this file's list.

| Challenge | What changes | Goal |
|---|---|---|
| Monday Stand-up (Maandagochtendoverleg) | everyone plays the same seed this week (from the week number; new every Monday); the code is in its briefing | clear floor 3 |
| Budget Cuts (Bezuinigingsronde) | half your uptime | clear floor 2 |
| Deadline Was Yesterday (Deadline Was Gisteren) | colleagues walk 25 % faster and attack 25 % more often | clear floor 2 |
| Reassigned (Overgeplaatst) | start on floor 4, with only what the character brings | clear floor 4 |
| Coffee on an Empty Stomach (Koffie op een Lege Maag) | damage x1.5, fire rate x1.25, a third of the uptime | clear floor 3 |

The challenges are data: `themes/b_helpdesk/theme.json` `challenges` (`game/challenges.gd` lists
every field). During a run, the options panel (O or Esc) has a last line **T: back to the main
menu** (a tap on it on touch).

| Menu action | Keyboard | Mouse / touch | Gamepad |
|---|---|---|---|
| Choose | arrow keys or WASD | click / tap a line (a character or challenge: tap again to go) | d-pad or left stick |
| OK | Enter, Space or E | click / tap | A or Start |
| Back | Esc or Backspace | right click | B or Back |
| Shred a file | Delete or X | SHRED button | Y |

Command line: `--no-title` starts straight into a run (with the file used last), as `--bot`,
`--screenshot` and the tests always do. For screenshots, `--show-title`, `--show-slots`,
`--show-confirm`, `--show-menu`, `--show-chars` and `--show-challenges` draw that screen with
example files (nothing is read or written).

## New in v0.13 (what to try)

Design: `docs/explanation/v0.13-plan.md`. Nothing new to press: everything below works with the
controls you know.

- **Quieter:** sound effects 5-7 dB softer (default 5 of 10; a saved 7 moves to 5 once), the
  intercom every two or three minutes, no level-up or mutation text. Banner lines never overlap.
- **Melee:** the sysadmin (third character) swings his Five-Kilo Keyboard at anything within reach
  in front of him, and bats enemy shots away; the **Telescopic Pointer** gives any character that
  swing. Far away you still throw.
- **The Beamer:** keep firing; a glow grows at your hands; after 4 s a wide beam burns along your
  aim (sweep it by turning).
- **Letter Opener** (active, the card button): seven seconds of blade waves with your shots.
- **Headhunt Mandate, Headhunter's Hat, Telescopic Pointer:** free colleagues quickly one after
  another and you hit harder; all three make THE HEADHUNTER.
- **Tentacle Arm:** it now lashes by itself at a colleague winding up near you ("It lashes out.").
- **C.T.H.U.L.H.U.** (floor 8): a spiral, then walls with a gap, then rings that close round you.
- **Dagon** (floors 10-14) throws fish. Every colleague throws something of its own.
- **Closets and hallways:** some fight rooms are small or a corridor.

## Controls

Two presets for keyboard and mouse (Mark's mail of 4 December 2026), chosen in the options menu
(**O** or **Esc**; the game waits while it is open). The choice is remembered on that computer or
browser. The gamepad is the same in both.

| Action | Preset 1 (default): WASD/pijltjes lopen + muis richten/schieten | Preset 2: classic | Gamepad |
|---|---|---|---|
| Move | W A S D **or** the arrow keys | W A S D | left stick |
| Shoot (8 directions) | hold the left mouse button: shoots towards the pointer (cross-hair) | arrow keys (two at once for the diagonals), or hold the left mouse button | right stick |

| Action (both presets) | Keyboard and mouse | Gamepad |
|---|---|---|
| Start the run | any key or mouse button | any button or stick |
| Options (control preset and language) | O or Esc; in the menu: up/down or 1/2 for the preset, left/right or 3/4 for the language, or a click on a line; Enter/Esc/O to go back | |
| Use (chests, notes, shops, people); v0.12 with the Tentacle Arm and nothing to use in reach: **lash** (grab a colleague out of its wind-up, yank a shield bearer, reel in a heart, swat shots) | E or space | A |
| Attack hints (v0.12, accessibility, off by default: draws the old aim lines, lanes and rings) | 7 in the options menu, or a click on its line | |
| New run, new seed | R | Start |
| Grant a random item (playtest cheat) | I | Y (Xbox) / triangle |
| Debug line (projectiles, tick time, fps, seed) | F3 | |
| Full screen on/off | F11 | |

The mouse aims in the same 8 directions as the keys and the stick (spec §2: "schieten in 4 of 8
richtingen"): the shot goes in the one of the 8 directions closest to the pointer. In a browser
in full screen, Esc leaves full screen instead of opening the menu; use O there.

### Language (v0.2.1)

The game speaks Dutch or English. The first time it follows the language of the browser (on
Windows and Linux: of the system): Dutch for a Dutch browser, English for any other. The options
menu switches it at once (3 Nederlands, 4 English, or left/right), and the choice is remembered on
that computer or browser, next to the control preset. A playtest flag `--locale=nl|en` sets it for
one run without saving it.

Why two presets and not auto-detection (arrows move when the mouse moved recently, shoot
otherwise): the same key changing meaning by itself mid-fight is hard to read, and a preset is
one line to explain. The hint line at the start shows the keys of the chosen preset.

### Phone or tablet (touch, v0.2)

On a device with a touch screen the on-screen controls appear by themselves (also after the
first touch on any device). Hold the phone sideways; held upright the game asks you to turn it.
With touch the picture scales to fill the screen (not only by whole numbers).

| Action | Touch |
|---|---|
| Start the run | tap (the menus before it: tap a line) |
| Move | put the left thumb anywhere on the left part of the screen and drag (a floating stick) |
| Aim and shoot (8 directions) | put the right thumb anywhere on the right part and drag; it shoots while held past the centre |
| Action (read a terminal, open a chest; v0.2 floors) | the USE button, right |
| Card (the active item, when there is one) | the CARD button |
| Pause menu (character sheet, bestiary, achievements) | tap UPTIME, top left |
| Options (language, control preset; v0.2.1) | tap the invoice slip, top right; tap a line to choose, tap outside the panel or the slip again to go back |

Both thumbs work at once (multi-touch). With the touch controls on, a touch never counts as a
mouse click for aiming. Checked in a phone viewport (844x390, touch only) in headless Chromium
against a local Web export: `docs/images/v0.2/mobile-touch.png`.

A defeated player restarts the same seed after one second. Cleared rooms open their doors; walk
through one for the next room and a new item. The tempo numbers are in
`docs/reference/tuning.md`.

## Music

The music starts with the first key press, click or tap, already on the first screen: a browser
only lets a page make sound after one (a gamepad button does not count there; on Windows and Linux
it does). Volume and on/off are in the options (**O** or **Esc**): **-** and **+** for the volume,
**5** or **M** for on/off, or a click on the music line; during a run **M** switches it on or off
at once. The choice is remembered on that computer or browser. A cleared room plays the music
muffled; in the browser a little quieter instead (the browser plays without Godot's bus effects).

Since v0.11 (Mark, 15 Dec 2026: "De muziek mag ook zachter") the music starts at 40 % (70 %
before; a saved 70 % moves down once, any other saved choice stays), and the **sound effects**
(every colleague's tell before an attack, its hit and its free, a shield's clank) have their own
line in the options: **6** for on/off, **9** and **0** for the volume, or a click on that line
(left third quieter, right third louder, middle on/off).

To check that a Web build is really audible (v0.8.1: v0.8 was silent in the browser), run the
probe against it, from the repository:

```sh
NODE_PATH=<a node_modules with playwright-core> node tools/export/web-audio-probe.cjs https://roguelite-playtest.pages.dev/ --chrome=<path to chrome>
```

It prints the sound level for 8 seconds after one click and exits 1 when the music is silent.
The export workflow runs it on every Web build.

## Make a build

- **By hand:** Actions → export → "Run workflow" (or
  `gh workflow run export.yml -R MWest2020/roguelite`). The three builds land as artifacts.
- **A release:** push a tag `playtest-YYYYMMDD` (or any `playtest-*`); the workflow also makes a
  prerelease with the three zips.
- **Web deployment:** on the agent host, `tools/export/deploy-web.sh [run-id]` downloads the Web
  artifact of the latest successful export run (or the given one) and deploys it to the Pages
  project with the local Cloudflare token. Without a run id it takes the latest successful run of a
  `playtest-*` tag or a manual run on `main`, never a pull request or a manual run on another
  branch. It adds the noindex header, and
  afterwards checks that the site answers 200 with `X-Robots-Tag: noindex`. No Cloudflare token
  lives in GitHub on purpose: the token on the host can do much more than deploy this site.
- **itch.io:** on the agent host, `tools/export/deploy-itch.sh [--force] [playtest-tag]` pushes a
  release to the public itch.io page (next section). Without a tag it takes the newest
  `playtest-*` release, and it pushes each tag once, so it can run from cron.
- **Locally:** export templates 4.7.2-stable (Linux, Windows, Web) are installed on the agent host;
  `godot --headless --path . --export-release Web build/web/index.html` (memory-capped, see
  AGENTS.md). `build/` is ignored by git.

## itch.io

The public page <https://mwest2020.itch.io/have-you-tried-turning-it-on-and-off-again> (itch.io
user MWest2020, project 5631635) was made in December 2026 for the Indie Fund application.
Each playtest release lands there with `tools/export/deploy-itch.sh`, which downloads the release's
three zips with `gh release download` and pushes them with itch.io's
[butler](https://itch.io/docs/butler/) to three channels, each with the tag as its version
(`--userversion`):

| Channel | From the release | On itch.io |
|---|---|---|
| `windows` | `roguelite-<tag>-windows-x86_64.zip` | download, tagged Windows |
| `linux` | `roguelite-<tag>-linux-x86_64.zip` | download, tagged Linux |
| `html5` | `roguelite-<tag>-web.zip` | played in the browser on the page |

butler sends only what changed since the last push of a channel, so a new version is quick. The
Web build goes up as it is (`index.wasm.gz` and the head shim that unpacks it): the shim works
whether itch.io's server sends the `.gz` file plain or gzip-encoded.

**Why on the agent host and not in the export workflow.** A step in `export.yml` with a
`BUTLER_API_KEY` secret would push without anyone running anything. But an itch.io API key opens
the whole itch.io account, not just this page, and the repository
keeps such keys out of GitHub on purpose, as with the Cloudflare token for `deploy-web.sh`. The
script on the host still runs by itself: it pushes each tag once (the last one pushed is kept in
`~/.local/state/roguelite/itch-pushed`), so a cron line pushes every new release within minutes.

**Set up once, on the agent host** (Mark enters the key; no agent types, prints or logs it):

1. Install butler (Linux x86_64, from itch.io's own download server; not via Homebrew on the Mac,
   where the `butler` cask is another app):

   ```sh
   mkdir -p ~/.local/share/butler && cd ~/.local/share/butler
   curl -fsSL -o butler.zip https://broth.itch.zone/butler/linux-amd64/LATEST/archive/default
   unzip -o butler.zip && chmod +x butler && ln -sf "$PWD/butler" ~/.local/bin/butler
   butler -V
   ```

2. The key: on <https://itch.io/user/settings/api-keys>, "Generate new API key". Put it in
   `~/.config/itch/butler.env` as `BUTLER_API_KEY=<key>` and `chmod 600` that file (or run
   `butler login` once, which keeps its own credentials).
3. Push the current release by hand once: `tools/export/deploy-itch.sh`.
4. On the page's edit screen (itch.io dashboard → the game → Edit game): set "Kind of project" to
   HTML, tick "This file will be played in the browser" on the `html5` upload, set the viewport
   (for instance 1280 x 720, with the fullscreen button on), and delete the old Windows zip that was
   uploaded by hand (the `windows` channel replaces it). Save.
5. Cron, so each new release follows by itself (`crontab -e`; replace `~/roguelite` with the
   host's checkout, and give cron a PATH with `butler` and a signed-in `gh`):

   ```sh
   PATH=/home/<user>/.local/bin:/usr/local/bin:/usr/bin:/bin
   */10 * * * * cd ~/roguelite && tools/export/deploy-itch.sh >> ~/.local/state/roguelite/itch.log 2>&1
   ```

## Technical choices

- **Single-threaded Web export** (`variant/thread_support=false`). The threaded build needs
  `SharedArrayBuffer`, so the page must be cross-origin isolated with COOP/COEP headers. Our host
  could set them, but the single-threaded build runs on any static host and in Safari without them,
  and the game is light (one simulation tick takes under 1 ms). Checked on 3 December 2026 in
  Chromium and Firefox (software rendering) from a local server: loads, start prompt, moves and
  shoots, `crossOriginIsolated` false. Mark has played the hosted copy since 3 December.
- **The engine file is gzipped.** Godot's `index.wasm` is 37.7 MiB; Cloudflare Pages accepts files
  up to 25 MiB. CI ships `index.wasm.gz` (about 10 MB), and a small script in the page's head
  (`html/head_include` in the Web preset) fetches the `.gz` and unpacks it with the browser's
  `DecompressionStream`. Without a `.gz` next to it, it loads the plain `index.wasm`, so a local
  export still runs from `python3 -m http.server`. CI adds a `404.html`: without one, Pages answers
  a missing file with `index.html` (single-page mode) and the fallback would never see a 404.
- **The run waits for the first input.** A browser tab loads before the player looks at it; the
  room now waits for any key, click or pad button, with the controls on screen. The bot, the tests
  and the screenshot tool start at once.
- **No full screen at start on the Web** (`window/size/mode.web=0`): browsers allow full screen
  only after a click.
- **Not signed**: the Windows build has no code signature (SmartScreen warns), the Linux build is a
  plain x86_64 binary with the game data embedded.
