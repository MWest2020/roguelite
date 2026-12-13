// Web audio probe (v0.8.1; Mark, 13 Dec 2026: "ik hoorde geen muziek"). Loads the Web export in
// headless Chromium and checks that the music is really audible after one click, the way a
// player starts the game. Every Web Audio node that connects to the speakers also feeds an
// analyser, so the probe measures what comes out, not what the game thinks it plays.
// The AudioContext is suspended as it is made, as a desktop browser's autoplay rule does before
// the first click (headless Chromium does not enforce that rule itself); the click must resume it.
//
// usage: node tools/export/web-audio-probe.cjs <url> [--chrome=<path>] [--first=<key>]
//   needs playwright-core (NODE_PATH) and a Chrome or Chromium; exits 1 when the music is silent.
// In CI: .github/workflows/export.yml ("probe the Web build's music"). By hand against the live
// site: docs/how-to/playtest.md.
const { chromium } = require('playwright-core');

const url = process.argv[2];
const arg = (name) => (process.argv.find((a) => a.startsWith(`--${name}=`)) || '').slice(name.length + 3);
const chrome = arg('chrome') || process.env.CHROME || undefined;
const first = arg('first');
// The RMS a playing loop gives at the default volume is about 0.02-0.07; silence is 0.
const AUDIBLE = 0.003;

const hook = () => {
  window.__ctxs = [];
  window.__taps = [];
  const Orig = window.AudioContext;
  class Probed extends Orig {
    constructor(...a) {
      super(...a);
      window.__ctxs.push(this);
      this.suspend();
    }
  }
  window.AudioContext = Probed;
  window.webkitAudioContext = Probed;
  const connect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (dest, ...rest) {
    const r = connect.call(this, dest, ...rest);
    if (dest instanceof AudioDestinationNode) {
      const ctx = this.context;
      if (!ctx.__tap) {
        ctx.__tap = ctx.createAnalyser();
        ctx.__tap.fftSize = 2048;
        window.__taps.push(ctx.__tap);
      }
      connect.call(this, ctx.__tap);
    }
    return r;
  };
  window.__probe = () => ({
    states: window.__ctxs.map((c) => c.state),
    rms: Math.max(0, ...window.__taps.map((a) => {
      const b = new Float32Array(a.fftSize);
      a.getFloatTimeDomainData(b);
      let s = 0;
      for (const v of b) s += v * v;
      return Math.sqrt(s / b.length);
    })),
  });
};

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: chrome,
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=user-gesture-required'],
  });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const logs = [];
  page.on('console', (m) => logs.push(`${m.type()}: ${m.text()}`));
  page.on('pageerror', (e) => logs.push(`pageerror: ${e.message}`));
  await page.addInitScript(hook);
  await page.goto(url, { waitUntil: 'load' });
  const probe = async (label) => {
    const p = await page.evaluate(() => window.__probe());
    console.log(`${label.padEnd(24)} context: ${p.states.join(',') || 'none'}  rms: ${p.rms.toFixed(4)}`);
    return p;
  };
  let booted = false;
  for (let i = 0; i < 90 && !booted; i++) {
    await page.waitForTimeout(1000);
    // Booted: the AudioContext exists and the loading overlay (#status, which would take the
    // click instead of the canvas) is gone or hidden.
    booted = await page.evaluate(() => {
      const st = document.getElementById('status');
      const hidden = !st || getComputedStyle(st).display === 'none' || getComputedStyle(st).visibility === 'hidden';
      return window.__ctxs.length > 0 && !!document.querySelector('canvas') && hidden;
    });
  }
  const fail = async (why) => {
    console.log(`FAIL: ${why}`);
    for (const l of logs) console.log(`  ${l.slice(0, 300)}`);
    await browser.close();
    process.exit(1);
  };
  if (!booted) await fail('the game did not boot (no AudioContext, no canvas or the loading overlay still up after 90 s)');
  // Let the first screen settle.
  await page.waitForTimeout(4000);
  const before = await probe('first screen, no input');
  if (!before.states.length || before.states.some((st) => st !== 'suspended')) await fail('the AudioContext is not suspended before the first input: the autoplay emulation did not hold');
  if (before.rms > AUDIBLE) await fail('sound before any input');
  if (first) await page.keyboard.press(first);
  else await page.mouse.click(640, 360);
  let heard = 0;
  for (let t = 1; t <= 8; t++) {
    await page.waitForTimeout(1000);
    const p = await probe(`${first || 'click'} +${t}s`);
    if (p.rms > AUDIBLE && p.states.every((s) => s === 'running')) heard++;
  }
  if (heard < 6) await fail(`the music was audible in only ${heard} of 8 seconds after the first input`);
  console.log(`OK: music audible in ${heard} of 8 seconds after the first input`);
  await browser.close();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
