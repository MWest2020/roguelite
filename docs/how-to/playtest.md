# Playtest builds

Three builds of the current game: **Web** (the easiest: a browser tab), **Windows x86_64** and
**Linux x86_64**. All three come from `export_presets.cfg` and the workflow
`.github/workflows/export.yml`.

## Play in the browser (private)

1. Open <https://roguelite-playtest.pages.dev/>.
2. Cloudflare Access asks for an email address. Only `mark@westerweel.work` and
   `markwesterweel@gmail.com` are let in. Enter one, then type the six-digit code Cloudflare mails
   to it. The login lasts 30 days on that browser.
3. The game loads (about 10 MB). The first screen explains the story in three lines and shows
   the controls of your device (keyboard and mouse, or touch). Click into the page, then press
   any key or button to start.
   After a new deployment, reload the page (the same link) to get the new build.

Chrome, Edge, Firefox and Safari 16.4 or later. It runs on the GPU (WebGL 2). F11 or the
browser's own full-screen mode gives the 4x pixel grid on a 1080p screen.

**Why it is private, and how.** The repository is private, and a new public site needs Mark's
explicit "mag openbaar" (AGENTS.md). So the site is a Cloudflare Pages project
(`roguelite-playtest`) behind a **Cloudflare Access** application (one-time PIN by email, the two
addresses above, also on every preview hostname `*.roguelite-playtest.pages.dev`). The Access
app was made before the first deployment, so the site was never reachable without a login. An
anonymous request gets a 302 to the Access login page; `tools/export/deploy-web.sh` checks that
after each deployment and refuses to deploy when the Access app is missing.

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
| Start the run | tap |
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

## Make a build

- **By hand:** Actions → export → "Run workflow" (or
  `gh workflow run export.yml -R MWest2020/roguelite`). The three builds land as artifacts.
- **A release:** push a tag `playtest-YYYYMMDD` (or any `playtest-*`); the workflow also makes a
  prerelease with the three zips.
- **Web deployment:** on the agent host, `tools/export/deploy-web.sh [run-id]` downloads the Web
  artifact of the latest successful export run (or the given one) and deploys it to the Pages
  project with the local Cloudflare token. Without a run id it takes the latest successful run of a
  `playtest-*` tag or a manual run on `main`, never a pull request or a manual run on another
  branch. It refuses to deploy unless an Access app
  covers both hostnames with only an email allow policy for the two addresses, and afterwards
  checks that the site answers a 302 to `*.cloudflareaccess.com`. No Cloudflare token lives in GitHub on purpose: the
  token on the host can also edit Access, which is too much to hand to CI.
- **Locally:** export templates 4.7.2-stable (Linux, Windows, Web) are installed on the agent host;
  `godot --headless --path . --export-release Web build/web/index.html` (memory-capped, see
  AGENTS.md). `build/` is ignored by git.

## Technical choices

- **Single-threaded Web export** (`variant/thread_support=false`). The threaded build needs
  `SharedArrayBuffer`, so the page must be cross-origin isolated with COOP/COEP headers. Our host
  could set them, but the single-threaded build runs on any static host and in Safari without them,
  and the game is light (one simulation tick takes under 1 ms). Checked on 3 December 2026 in
  Chromium and Firefox (software rendering) from a local server: loads, start prompt, moves and
  shoots, `crossOriginIsolated` false. Through the Access login itself it has not been loaded by
  us: only Mark's two addresses can log in, so his first visit is the first check of the hosted
  copy. What was checked there: every hostname answers a 302 to the Access login.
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
