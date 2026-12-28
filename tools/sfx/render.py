#!/usr/bin/env python3
"""Procedural sound effects for Theme B (the helpdesk theme), v0.11; office foley since v0.15l.

Mark, 15 Dec 2026: "geluidseffecten per enemy". Every enemy type gets three sounds:

  <id>-tell.ogg   the wind-up before an attack: the cue to read the room and dodge
  <id>-hit.ogg    it takes a shot: short and dry, on the type's own material
  <id>-death.ogg  it is freed: the possessing AI is pushed out (a glitchy dissolve into static,
                  then papers settle). Never gore, never a body sound.

plus the generic ones: block, player-hurt, lash, swing, beam, release, senior.

v0.15l (Mark, 21 Dec 2026: "Ik wil geen pling alsof het een flipperkast is"): every sound is a thing
heard in an office, low to mid, short, dry and not tonal; --check rejects anything tonal
(tonality()) and --list writes docs/reference/sfx-list.md (every sound, old vs new).

Every sound is synthesised in this file from oscillators, noise, envelopes and filters. There
are no samples, no downloaded sounds and nothing modelled on another game's sounds. Each file has
a fixed seed (from its name) and the Ogg stream serial is pinned, so a re-render with the same
script gives byte-identical files.

    uv run --quiet --with numpy --with soundfile python tools/sfx/render.py
    uv run --quiet --with numpy --with soundfile python tools/sfx/render.py --only de_klant block
    uv run --quiet --with numpy --with soundfile python tools/sfx/render.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 22050
RENDER_DATE = "2026-12-21"   # bump when the sounds change
SFX_VERSION = "v0.15l"
REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "themes" / "b_helpdesk" / "audio" / "sfx"
ENEMIES = REPO / "themes" / "b_helpdesk" / "enemies.json"
GENERATOR = "tools/sfx/render.py"
TRUE_PEAK_DB = -3.0          # ceiling for every file (4x oversampled estimate, after decoding)
PEAK_TARGET_DB = -4.5        # what the mix is scaled under before encoding (Vorbis overshoots a little)
# Short-term level (loudest 50 ms window, dBFS RMS) per kind: tells loudest, hits about 10 dB under.
# v0.13 (Mark, 16 Dec 2026: "Sounds need to supplement, not be in the foreground"): every kind
# 5-7 dB under v0.12's, and every file through soften() (a gentle two-pole low-pass, no edge).
LEVEL_DB = {"tell": -16.5, "move": -16.5, "death": -22.5, "hit": -31.0, "block": -26.0, "hurt": -19.0, "lash": -22.0, "power": -18.0}
SOFTEN_HZ = 4200.0
# v0.15h (Mark, 19 Dec 2026: "De sfx moet niet zo pingerig worden, werkt op de zenuwen"): the sounds
# that come most often in a fight (a bot run with --audio: the hits, the player's hurt, the shield
# block, the aimed shot's tell, the frees, the tentacle's lash) lose their high edge: a stronger
# low-pass per kind (FREQUENT_SOFTEN_HZ, on top of soften()), no bright tick on a hit, a hit's pitch
# folded down (v0.15l: hits are foley now), a slower attack, and 1-3 dB less level (not the shot tells). The rare
# sounds (the plain tells, the powers) keep v0.13's colour. --check guards it (frequent_key(),
# harsh_db(), high_share_pct()).
FREQUENT_SOFTEN_HZ = {"hit": 1700.0, "death": 2000.0, "block": 1700.0, "hurt": 1700.0, "lash": 2200.0, "shot": 2000.0}
# v0.15l (Mark, 21 Dec 2026: "Ik wil geen pling alsof het een flipperkast is"): every other sound
# (the tells, the moves, the powers) gets the same second low-pass, so nothing in the game is bright.
OTHER_SOFTEN_HZ = 2400.0
TOTAL_LIMIT = 2_200_000
VORBIS_LEVEL = 0.6
# Allowed lengths in seconds (min, max); bosses and the elder Greats are deeper and longer.
LENGTHS = {
    ("tell", False): (0.25, 0.5), ("hit", False): (0.06, 0.14), ("death", False): (0.3, 0.7),
    ("tell", True): (0.4, 0.8), ("hit", True): (0.08, 0.16), ("death", True): (0.5, 1.0),
    ("block", False): (0.06, 0.2), ("hurt", False): (0.1, 0.35),
    # v0.12 a tell per move: the type's voice with the move's own shape on top.
    ("move", False): (0.25, 0.85), ("move", True): (0.4, 1.25), ("lash", False): (0.12, 0.35),
    ("power", False): (0.3, 0.9),
}


# ---------------------------------------------------------------- building blocks
def n_of(d):
    return max(1, int(round(d * SR)))


def tt(d):
    return np.arange(n_of(d)) / SR


def phase(freq, d):
    """Running phase for a frequency (scalar or per-sample array)."""
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n_of(d),))
    return 2 * np.pi * np.cumsum(f) / SR


def sine(freq, d):
    return np.sin(phase(freq, d))








def noise(rng, d):
    return rng.uniform(-1, 1, n_of(d))


def exp_env(d, decay, attack=0.002):
    t = tt(d)
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-t / decay)


def adsr(d, a=0.005, dec=0.05, s=0.7, r=0.05):
    t = tt(d)
    env = np.empty_like(t)
    rel_start = max(d - r, a + dec)
    for i, x in enumerate(t):
        if x < a:
            env[i] = x / a
        elif x < a + dec:
            env[i] = 1 - (1 - s) * (x - a) / dec
        elif x < rel_start:
            env[i] = s
        else:
            env[i] = s * max(0.0, 1 - (x - rel_start) / max(r, 1e-4))
    return env


def glide(f0, f1, d, curve=1.0):
    t = tt(d) / max(d, 1e-6)
    return f0 * (f1 / f0) ** (t ** curve)


def svf(x, cutoff, q=0.7, mode="bp"):
    """State-variable filter with a per-sample cutoff (Hz, scalar or array)."""
    c = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    f = 2 * np.sin(np.pi * np.clip(c, 20, SR * 0.22) / SR)
    damp = 1.0 / max(q, 0.05)
    low = band = 0.0
    out = np.empty_like(x)
    for i in range(len(x)):
        high = x[i] - low - damp * band
        band += f[i] * high
        low += f[i] * band
        out[i] = band if mode == "bp" else (low if mode == "lp" else high)
    return out


def onepole_lp(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    out = np.empty_like(x)
    y = 0.0
    for i in range(len(x)):
        y = (1 - a) * x[i] + a * y
        out[i] = y
    return out


def hp(x, cutoff):
    return x - onepole_lp(x, cutoff)




def place(dst, src, at, gain=1.0):
    i = int(round(at * SR))
    if i >= len(dst):
        return dst
    m = min(len(src), len(dst) - i)
    dst[i:i + m] += gain * src[:m]
    return dst


def silence(d):
    return np.zeros(n_of(d))


def fade(x, fin=0.003, fout=0.02):
    x = x.copy()
    a, b = n_of(fin), n_of(fout)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b)
    return x


def crush(x, steps):
    return np.round(x * steps) / steps




# ---------------------------------------------------------------- v0.15l office foley
# Mark, 21 Dec 2026, on polish-3: "de SFX zijn echt major irritant. Ik wil geen pling alsof het een
# flipperkast is. Het slaat nergens op. Lore-wise is het echt gewoon bizar." Every sound is now a
# thing you would hear in an office, low to mid, short, dry and not tonal: dull thuds, paper
# slaps, stapler clacks, soft keyboard clicks, chair creaks, printer whirrs, muffled knocks. The
# building blocks below are band-passed noise (a wide band, Q at most ~2, so nothing rings) over a
# body under ~200 Hz (the "thud" of a thing landing); no bells, no beeps, no chimes, no melodies.
# --check (tonality()) rejects any sound with a sustained narrow peak above 300 Hz or a spectrum
# that is not noise-like once its slope is taken out.
def bandnoise(rng, d, center, q=0.9, mode="bp"):
    return svf(noise(rng, d), center, q, mode)


def body(f, d, decay, drop=1.6):
    """The thud's body: a low sine falling from drop*f to f (f at most ~160 Hz), short decay."""
    return sine(glide(f * drop, f, d, 0.3), d) * exp_env(d, decay, 0.002)


def thud(rng, f=95, d=0.12, decay=0.035, grit=0.5):
    """Something heavy-ish lands on a desk: a low body and a dull puff of low-passed noise."""
    return body(f, d, decay) + grit * onepole_lp(noise(rng, d), 600) * exp_env(d, 0.012, 0.001)


def slap(rng, d=0.08, center=1100, f=130):
    """A sheet or a folder slapped down: a broad mid burst on a small thud."""
    return 1.3 * bandnoise(rng, d, center, 0.8) * exp_env(d, 0.011, 0.001) + 0.5 * body(f, d, 0.02)


def click(rng, center=1300, d=0.03, decay=0.004, low=150, low_gain=0.35):
    """A soft click (a key, a pen, a latch): a tiny broad burst and a bottom-out thump."""
    return 1.2 * bandnoise(rng, d, center, 0.9) * exp_env(d, decay, 0.0008) + low_gain * body(low, d, 0.01, 1.2)


def clack(rng, center=900, gap=0.024, f=110):
    """A stapler: two hard plastic transients close together and a thud under them."""
    d = gap + 0.07
    return seq([(0.0, click(rng, center, 0.03, 0.005, f, 0.6), 1.0),
                (gap, click(rng, center * 0.8, 0.04, 0.007, f * 0.8, 0.8), 1.0),
                (gap, thud(rng, f, 0.06, 0.02, 0.3), 0.6)], d)


def knock(rng, center=450, f=120, d=0.09):
    """A knuckle or a gavel on wood: a mid burst with a short body, no ring."""
    return 1.4 * bandnoise(rng, d, center, 1.6) * exp_env(d, 0.009, 0.001) + 0.7 * body(f, d, 0.025)


def rustle(rng, d, center=1400, density=0.35):
    """Paper shuffled: grains of band-passed noise, gated at random, rising and falling."""
    gate = onepole_lp((rng.uniform(0, 1, n_of(d)) < density).astype(float), 300)
    return bandnoise(rng, d, center, 0.7) * gate * np.sin(np.pi * tt(d) / d) ** 0.7 * 2.2


def whirr(rng, d, center=450, am=32.0, center_to=None):
    """A printer or a fan: band-passed noise beating at a motor's rate (noise AM: no tone)."""
    c = center if center_to is None else glide(center, center_to, d, 0.8)
    rate = np.broadcast_to(np.asarray(am, dtype=float), (n_of(d),))
    beat = 0.55 + 0.45 * np.abs(np.sin(np.cumsum(np.pi * rate / SR)))
    return (bandnoise(rng, d, c, 0.9) * beat + 0.4 * onepole_lp(noise(rng, d), 300)) * 1.6


def rumble(rng, d, lp=160):
    return onepole_lp(onepole_lp(noise(rng, d), lp), lp) * 3.0


def creak(rng, d, rate0=35.0, rate1=70.0, center=750):
    """A chair or a floorboard: stick-slip pulses at an irregular rate (jitter keeps it from
    becoming a pitch), each a tiny mid burst."""
    out = silence(d)
    t = 0.0
    while t < d - 0.015:
        r = rate0 + (rate1 - rate0) * (t / d)
        g = 0.6 + 0.4 * np.sin(np.pi * t / d)
        place(out, bandnoise(rng, 0.012, center * rng.uniform(0.8, 1.25), 1.2) * exp_env(0.012, 0.002, 0.0005), t, g)
        t += (1.0 / r) * rng.uniform(0.55, 1.45)
    return out * 1.5


def rattle(rng, d, rate=24.0, center=520, f=120):
    """A phone buzzing on a desk, blinds, a drawer: irregular small knocks."""
    out = silence(d)
    t = 0.0
    while t < d - 0.02:
        place(out, knock(rng, center * rng.uniform(0.85, 1.2), f, 0.02), t, rng.uniform(0.5, 1.0))
        t += (1.0 / rate) * rng.uniform(0.7, 1.3)
    return out


def swish(rng, d, f0=1600, f1=500, q=1.2):
    """Air moved by a sheet, a sleeve, a flip-chart page."""
    return svf(noise(rng, d), glide(f0, f1, d, 0.7), q) * np.sin(np.pi * tt(d) / d) ** 1.5 * 2.0


def glug(rng, d=0.11, f0=240, f1=460):
    """The water cooler swallowing a bubble: a sweep of band-passed noise and a low body."""
    g = svf(noise(rng, d), glide(f0, f1, d, 0.6), 1.8) * np.sin(np.pi * tt(d) / d) * 2.0
    return g + 0.6 * body(70, d, 0.04, 1.3)


def tear(rng, d, center=1500):
    """Paper torn: crackle that gets denser, band-limited."""
    dens = np.linspace(0.15, 0.6, n_of(d))
    gate = (rng.uniform(0, 1, n_of(d)) < dens).astype(float)
    return bandnoise(rng, d, center, 0.8) * gate * np.clip(tt(d) / 0.02, 0, 1) * exp_env(d, d * 0.8) * 2.0


def pop(rng, center=900):
    """One cell of bubble wrap: a very short broad burst and a little thump."""
    return click(rng, center, 0.04, 0.003, 160, 0.5) * 1.2


def flop(rng, f=80, d=0.16):
    """A binder or a stack of reports dropped flat."""
    return body(f, d, 0.05) + 0.9 * onepole_lp(noise(rng, d), 900) * exp_env(d, 0.025, 0.002)


def mix(*xs):
    """Sounds of different lengths added, from their starts."""
    out = np.zeros(max(len(x) for x in xs))
    for x in xs:
        out[:len(x)] += x
    return out


def seq(parts, d):
    """parts: list of (time, array, gain)."""
    out = silence(d)
    for at, x, g in parts:
        place(out, x, at, g)
    return out


# ---------------------------------------------------------------- tells (the cues: who)
# Each type has its own office sound, so the ear learns who winds up; the move's shape on top
# (move_shape) says what. Rhythm and texture tell them apart, not pitch.
def tell_klant(rng):          # two fists on the counter, the second harder
    return seq([(0.0, thud(rng, 100, 0.14), 0.7), (0.16, thud(rng, 90, 0.18, 0.045), 1.0),
                (0.16, slap(rng, 0.08, 900), 0.5)], 0.4)


def tell_stagiair(rng):       # an eager pen clicked three times, fast
    return seq([(i * 0.07, click(rng, 1500, 0.03, 0.003, 180, 0.3), 1.0) for i in range(3)], 0.28)


def tell_postbode(rng):       # the mail slot's flap clacks, a parcel lands
    return seq([(0.0, clack(rng, 800, 0.03, 140), 0.8), (0.17, flop(rng, 85, 0.2), 1.0)], 0.42)


def tell_projectmanager(rng):  # two firm taps on the planning board, a binder snapped shut
    return seq([(0.0, knock(rng, 650, 150), 0.7), (0.12, knock(rng, 650, 150), 0.7),
                (0.27, clack(rng, 700, 0.018, 120), 1.0)], 0.42)


def tell_scrum_master(rng):   # sticky notes slapped on the board, quicker and quicker
    parts, at, gap = [], 0.0, 0.12
    for _ in range(5):
        parts.append((at, slap(rng, 0.05, 1300, 170), 0.8))
        at += gap
        gap *= 0.72
    return seq(parts, 0.5)


def tell_printer(rng):        # the printer whirrs up and feeds a sheet
    d = 0.45
    return seq([(0.0, whirr(rng, d, 380, 30, 520) * np.clip(tt(d) / 0.25, 0, 1), 1.0),
                (0.28, rustle(rng, 0.15, 1200, 0.6), 0.6)], d)


def tell_programmeur(rng):    # a soft typing patter and the return key
    parts, at = [], 0.0
    while at < 0.24:
        parts.append((at, click(rng, rng.uniform(1100, 1500), 0.03, 0.003, 170, 0.25), rng.uniform(0.5, 0.8)))
        at += rng.uniform(0.04, 0.06)
    parts.append((0.27, click(rng, 900, 0.06, 0.008, 120, 0.7), 1.2))
    return seq(parts, 0.36)


def tell_developer(rng):      # the laptop fan spins, the lid is shut
    return seq([(0.0, whirr(rng, 0.28, 600, 45) * np.clip(tt(0.28) / 0.28, 0, 1), 0.6),
                (0.26, thud(rng, 120, 0.12, 0.025), 0.8), (0.26, slap(rng, 0.06, 1000, 140), 0.7)], 0.45)


def tell_recruiter(rng):      # a phone buzzing on the desk, twice
    return seq([(0.0, rattle(rng, 0.17, 26, 480, 130), 1.0), (0.24, rattle(rng, 0.19, 26, 480, 130), 1.0)], 0.46)


def tell_jurist(rng):         # three dull gavel knocks
    return seq([(at, knock(rng, 420, 110, 0.1), 1.0) for at in (0.0, 0.18, 0.3)], 0.42)


def tell_moderator(rng):      # a heavy hammer on the desk over a low rumble
    return seq([(0.0, thud(rng, 58, 0.3, 0.08, 0.8), 1.4), (0.03, rumble(rng, 0.38, 140) * exp_env(0.38, 0.15), 0.7)], 0.46)


def tell_influencer(rng):     # tap tap on a phone screen, the shutter clacks twice
    return seq([(0.0, click(rng, 900, 0.03, 0.003, 200, 0.5), 0.6), (0.09, click(rng, 900, 0.03, 0.003, 200, 0.5), 0.6),
                (0.24, clack(rng, 1200, 0.045, 150), 1.0)], 0.42)


def tell_engagementboer(rng):  # bubble wrap, pop pop
    return seq([(0.0, pop(rng, 850), 1.0), (0.11, pop(rng, 1000), 1.0)], 0.3)


def tell_ambassadeur(rng):    # a megaphone picked up: two thumps on the mic and its fuzz
    fuzz = rattle(rng, 0.2, 60, 900, 200) * 0.5 + bandnoise(rng, 0.2, 800, 0.7) * exp_env(0.2, 0.09)
    return seq([(0.0, thud(rng, 140, 0.1, 0.02), 0.8), (0.1, thud(rng, 140, 0.1, 0.02), 0.8), (0.2, fuzz, 1.0)], 0.42)


def tell_ringlamp(rng):       # a fluorescent tube flickering on: crackle, then it catches
    d = 0.45
    crack = bandnoise(rng, 0.34, 700, 0.7) * (rng.uniform(0, 1, n_of(0.34)) > 0.8) * np.clip(tt(0.34) / 0.34, 0, 1) * 2
    return seq([(0.0, crack, 1.0), (0.34, thud(rng, 130, 0.1, 0.02), 0.9), (0.34, click(rng, 800), 0.8)], d)


def tell_marketeer(rng):      # a flip-chart page swung over and slapped flat
    return seq([(0.0, swish(rng, 0.2, 900, 400), 1.0), (0.19, slap(rng, 0.1, 1000, 120), 1.1)], 0.42)


def tell_melding(rng):        # the ticket printer: three dull ticks and the stub torn
    return seq([(i * 0.05, click(rng, 1000, 0.025, 0.003, 160, 0.4), 0.8) for i in range(3)] +
               [(0.16, tear(rng, 0.09, 1300), 0.9)], 0.26)


def tell_consultant(rng):     # the briefcase's two latches and a folder slapped down
    return seq([(0.0, click(rng, 1100, 0.04, 0.005, 140, 0.7), 1.0), (0.07, click(rng, 1000, 0.04, 0.005, 130, 0.7), 1.0),
                (0.2, slap(rng, 0.12, 900, 110), 1.0)], 0.45)


def tell_accountmanager(rng):  # a sleeve's whoosh and a pen set down
    return seq([(0.0, swish(rng, 0.3, 700, 1300), 1.0), (0.29, click(rng, 900, 0.05, 0.006, 140, 0.6), 1.0)], 0.36)


def tell_loodgieter(rng):     # a wrench on a pipe: two dull thunks
    return seq([(0.0, knock(rng, 300, 120, 0.15), 1.0), (0.17, knock(rng, 260, 100, 0.2), 1.0)], 0.42)


def tell_zwam(rng):           # soft dry spore puffs
    def puff(c, d):
        return onepole_lp(svf(noise(rng, d), c, 0.8), c * 1.5) * np.sin(np.pi * tt(d) / d) ** 2 * 3
    return seq([(0.0, puff(1100, 0.14), 1.0), (0.16, puff(1400, 0.18), 1.1)], 0.36)


def tell_dagon(rng):          # the water cooler: two deep gulps
    return seq([(0.0, glug(rng, 0.16, 200, 380), 1.0), (0.2, glug(rng, 0.2, 180, 330), 1.1),
                (0.0, rumble(rng, 0.47, 120) * 0.4, 1.0)], 0.47)


# Lore phase 2 (the R&D floor, docs/plans/lore-q3.md §4).
def tell_onderzoeker(rng):    # a glass stopper twisted out of a flask, a clipboard tapped
    return seq([(0.0, creak(rng, 0.14, 40, 60, 2200) * 0.6, 0.8), (0.18, knock(rng, 700, 150, 0.07), 0.8),
                (0.26, knock(rng, 650, 140, 0.07), 0.7)], 0.38)


def tell_prototype(rng):      # castors spun in place, a gas lift hisses
    d = 0.42
    return seq([(0.0, rattle(rng, 0.26, 34, 520, 140), 0.9),
                (0.24, onepole_lp(svf(noise(rng, 0.16), 2200, 0.7), 3000) * exp_env(0.16, 0.06), 0.6)], d)


def tell_synergie(rng):       # two staplers, a beat apart, never quite together
    return seq([(0.0, clack(rng, 820, 0.02, 120), 0.9), (0.06, clack(rng, 760, 0.02, 120), 0.8),
                (0.22, clack(rng, 820, 0.02, 120), 0.9), (0.29, clack(rng, 760, 0.02, 120), 0.8)], 0.38)


def tell_ethicus(rng):        # a breath on the stamp, then the stamp
    return seq([(0.0, onepole_lp(svf(noise(rng, 0.2), 900, 0.6), 1200) * np.sin(np.pi * tt(0.2) / 0.2) ** 2, 0.7),
                (0.24, thud(rng, 90, 0.12, 0.03), 1.0), (0.24, slap(rng, 0.06, 1100, 140), 0.6)], 0.4)


def tell_boss_nyarlathotep(rng):  # a keynote: a slide clicker, muffled applause, a low hum
    d = 0.7
    parts = [(0.0, click(rng, 900, 0.05, 0.006, 140, 0.7), 1.0)]
    for i in range(7):
        parts.append((0.1 + i * 0.07 + rng.uniform(0, 0.03), slap(rng, 0.04, 900, 160) * 0.5, 0.6))
    parts.append((0.0, rumble(rng, d, 150) * adsr(d, 0.2, 0.1, 0.7, 0.2) * 0.5, 1.0))
    return seq(parts, d)


# Lore phase 4 (the Hold Queue, docs/plans/lore-q3.md §5, §6.3).
def tell_piper(rng):          # a breathy puff through a speaker grille (no note: --check)
    d = 0.32
    return seq([(0.0, onepole_lp(svf(noise(rng, d), 700, 0.6), 1000) * np.sin(np.pi * tt(d) / d) ** 2, 0.9),
                (0.2, knock(rng, 420, 120, 0.06), 0.5)], d)


def tell_autopiper(rng):      # a little drone's whirr dips, then a tick
    d = 0.4
    return seq([(0.0, whirr(rng, d, 520, 24, 700) * adsr(d, 0.1, 0.05, 0.8, 0.15), 0.8),
                (0.3, click(rng, 1400, 0.03, 0.004, 160, 0.3), 0.8)], d)


def tell_caller(rng):         # a phone receiver lifted off its cradle, the cord rattles
    return seq([(0.0, clack(rng, 640, 0.03, 120), 0.9), (0.08, rattle(rng, 0.2, 30, 600, 150), 0.6)], 0.32)


def tell_boss_azathoth(rng):  # it heard you: tape reels whirl, a cassette click
    d = 0.65
    return seq([(0.0, whirr(rng, d, 300, 40, 900) * adsr(d, 0.08, 0.05, 0.9, 0.2), 1.0),
                (0.05, rumble(rng, 0.5, 110) * 0.5, 1.0), (0.5, click(rng, 900, 0.05, 0.006, 140, 0.8), 1.0)], d)


def tell_boss_buddy(rng):     # a kiosk wakes: a fan spins up, the paper slot feeds
    d = 0.65
    return seq([(0.0, whirr(rng, d, 420, 30, 640) * adsr(d, 0.25, 0.05, 0.9, 0.15), 0.9),
                (0.35, rustle(rng, 0.2, 1300, 0.6), 0.7), (0.55, click(rng, 1000, 0.05, 0.006, 140, 0.6), 0.7)], d)


# Bosses: deeper, longer, their own sound.
def tell_boss_manager(rng):   # two memo stamps and a hand flat on the desk
    return seq([(0.0, thud(rng, 70, 0.2, 0.05), 1.0), (0.0, slap(rng, 0.08, 1000, 120), 0.6),
                (0.26, thud(rng, 65, 0.2, 0.05), 1.1), (0.26, slap(rng, 0.08, 1000, 120), 0.6),
                (0.48, flop(rng, 60, 0.22), 1.2)], 0.7)


def tell_boss_hr(rng):        # a form shuffle, two stern stamps
    return seq([(0.0, rustle(rng, 0.32, 1300, 0.45), 1.0), (0.34, thud(rng, 80, 0.15, 0.04), 1.0),
                (0.34, slap(rng, 0.08, 900), 0.5), (0.5, thud(rng, 72, 0.18, 0.05), 1.1), (0.5, slap(rng, 0.08, 900), 0.5)], 0.7)


def tell_boss_kater(rng):     # the blinds let down, a head on the desk
    return seq([(0.0, rattle(rng, 0.45, 30, 600, 110) * np.linspace(1, 0.4, n_of(0.45)), 0.8),
                (0.5, flop(rng, 60, 0.26), 1.2)], 0.78)


def tell_boss_ambitie(rng):   # stapler clacks, faster and faster
    parts, at, gap = [], 0.0, 0.16
    while at < 0.5:
        parts.append((at, clack(rng, 850, 0.02, 120), 0.9))
        at += gap
        gap = max(gap * 0.75, 0.05)
    return seq(parts, 0.6)


def tell_boss_klant(rng):     # fists pounding the counter, four times
    return seq([(at, thud(rng, 80, 0.16, 0.045), 1.0 + 0.1 * i) for i, at in enumerate((0.0, 0.14, 0.28, 0.42))] +
               [(0.42, slap(rng, 0.1, 800, 100), 0.7)], 0.66)


def tell_boss_printer(rng):   # a big paper jam grinding, then the stamp
    d = 0.6
    grind = whirr(rng, d, 300, 11) + rattle(rng, d, 35, 380, 80) * 0.6
    return seq([(0.0, grind * adsr(d, 0.05, 0.05, 0.8, 0.15), 1.0), (0.55, thud(rng, 50, 0.16, 0.05, 0.9), 1.2)], 0.72)


def tell_boss_ceo(rng):       # the big leather chair creaks back, a hand slams the desk
    return seq([(0.0, creak(rng, 0.42, 22, 45, 520), 0.9), (0.46, thud(rng, 50, 0.34, 0.1, 0.9), 1.4),
                (0.46, slap(rng, 0.1, 800, 90), 0.6)], 0.8)


def tell_boss_cfo(rng):       # the adding machine runs, the receipt is torn, a thud
    parts = [(i * 0.045, click(rng, 1100, 0.025, 0.003, 150, 0.35), 0.7) for i in range(8)]
    parts += [(0.38, tear(rng, 0.14, 1300), 0.9), (0.5, thud(rng, 60, 0.16, 0.05), 1.0)]
    return seq(parts, 0.66)


def tell_boss_cto(rng):       # the server fans spin up, two relays clack
    d = 0.7
    return seq([(0.0, whirr(rng, d, 300, 25, 750) * adsr(d, 0.3, 0.05, 0.9, 0.15), 1.0),
                (0.4, clack(rng, 700, 0.02, 120), 0.8), (0.55, clack(rng, 700, 0.02, 120), 0.8)], d)


def tell_boss_cthulhu(rng):   # the whole building groans
    d = 0.8
    return seq([(0.0, rumble(rng, d, 120) * adsr(d, 0.15, 0.1, 0.8, 0.2), 1.2),
                (0.05, creak(rng, 0.7, 14, 22, 320), 0.9)], d)


def tell_great_meeting(rng):  # the wall clock ticking over the ventilation
    d = 0.8
    return seq([(0.0, rumble(rng, d, 200) * adsr(d, 0.1, 0.1, 0.8, 0.2), 0.7)] +
               [(i * 0.2, knock(rng, 900, 160, 0.04), 0.7) for i in range(4)], d)


def tell_great_deepsea(rng):  # deep pipes swallowing, a rumble below
    d = 0.8
    return seq([(0.0, glug(rng, 0.22, 140, 260), 1.0), (0.3, glug(rng, 0.25, 120, 220), 0.8),
                (0.0, rumble(rng, d, 110) * adsr(d, 0.1, 0.1, 0.8, 0.2), 0.8)], d)


def tell_great_deadline(rng):  # the clock's ticks speed up over a rumble
    parts, at, gap = [], 0.0, 0.17
    while at < 0.71:
        parts.append((at, knock(rng, 800, 150, 0.04), 0.8))
        at += gap
        gap = max(gap * 0.72, 0.035)
    parts.append((0.0, rumble(rng, 0.76, 150) * adsr(0.76, 0.05, 0.05, 0.7, 0.15), 0.8))
    return seq(parts, 0.76)


def tell_boss_purpose(rng):   # a party popper and the confetti settling
    return seq([(0.0, clack(rng, 1000, 0.012, 150), 1.2), (0.05, rustle(rng, 0.55, 1500, 0.25) * np.linspace(1, 0.3, n_of(0.55)), 0.8)], 0.66)


def tell_boss_picket(rng):    # two drum beats and a placard slapped on the floor
    return seq([(0.0, thud(rng, 70, 0.2, 0.06), 1.0), (0.18, thud(rng, 70, 0.2, 0.06), 0.9),
                (0.36, slap(rng, 0.16, 700, 90), 1.2), (0.36, flop(rng, 70, 0.2), 0.8)], 0.72)


# ---------------------------------------------------------------- v0.12 a tell per move (what)
# Mark, 15 Dec 2026: "we don't want red hints. You want the player to have to learn." The move's
# tell is the type's own sound with the move's shape on top. v0.15l: every shape is office foley
# too: a dash rolls a chair across the floor, a slam drops over a rumble and a thump, an aimed shot
# draws a breath and lets a soft "pff" go, a ring sweeps a band of air up, a summon knocks twice on
# a door, a rally claps three times, a bounce is a stress ball bouncing, a phase is the voice
# slowed under a swell of rumble.
def resample(x, ratio):
    """Plays x `ratio` times as fast (pitch up for ratio > 1)."""
    n = max(int(len(x) / ratio), 1)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def move_shape(kind, base, boss, rng):
    d0 = len(base) / SR
    if kind == "dash":
        b = resample(base, 1.25)
        db = len(b) / SR
        sw_d = 0.22
        roll = rattle(rng, sw_d, 45, 300, 90) * np.clip(tt(sw_d) / sw_d, 0, 1) * 0.6 + swish(rng, sw_d, 500, 1100) * 0.8
        return seq([(0.0, b, 1.0), (db * 0.6, roll, 1.0)], db * 0.6 + sw_d + 0.02)
    if kind == "slam":
        b = resample(base, 0.8)
        db = len(b) / SR
        d = db + 0.16
        rum = sine(glide(70, 48, d, 1.0), d) * np.clip(tt(d) / d, 0, 1) ** 1.5 * 0.9
        thump = onepole_lp(noise(rng, 0.12), 300) * exp_env(0.12, 0.03) * 2.0
        return seq([(0.0, b, 1.0), (0.0, rum, 1.0), (d - 0.12, thump, 1.0)], d)
    if kind == "shot":
        # v0.15c: no cocking clicks; a soft breath drawn in and a low round "pff" (v0.15l: air on a
        # low body under 200 Hz, nothing pitched in the band the check judges).
        dd = 0.13
        air = onepole_lp(onepole_lp(noise(rng, dd), 1100), 1100)
        air = svf(air, glide(350, 1100, dd, 0.8), 0.7, "lp") * np.sin(np.pi * tt(dd) / dd) ** 2 * 1.6
        pf_d = 0.07
        pff = mix(rumble(rng, pf_d, 380) * 0.5, sine(glide(170, 120, pf_d, 0.8), pf_d) * 0.3) * np.sin(np.pi * tt(pf_d) / pf_d)
        at = max(d0 * 0.75, d0 - dd)
        return seq([(0.0, base, 1.0), (at, air, 1.0), (at + dd - 0.02, pff, 1.0)], at + dd + pf_d)
    if kind == "ring":
        trem = 0.65 + 0.35 * np.sin(2 * np.pi * 17 * tt(d0))
        sw_d = 0.18
        sweep = swish(rng, sw_d, 400, 1500, 1.0) * 0.7
        return seq([(0.0, base * trem, 1.0), (d0 * 0.7, sweep, 1.0)], d0 * 0.7 + sw_d + 0.02)
    if kind == "summon":
        return seq([(0.0, base, 1.0), (d0 * 0.6, knock(rng, 380, 110, 0.1), 0.9), (d0 * 0.6 + 0.12, knock(rng, 380, 110, 0.1), 0.9)],
                   d0 * 0.6 + 0.25)
    if kind == "rally":
        parts = [(0.0, base, 1.0)]
        for i in range(3):
            parts.append((d0 * 0.5 + i * 0.08, slap(rng, 0.05, 1200, 200), 0.7))
        return seq(parts, d0 * 0.5 + 0.26)
    if kind == "bounce":
        parts, at, gap, g = [(0.0, base, 1.0)], d0 * 0.55, 0.1, 1.0
        for _ in range(3):
            parts.append((at, thud(rng, 150, 0.06, 0.015, 0.4), g))
            at += gap
            gap *= 0.7
            g *= 0.7
        return seq(parts, d0 * 0.55 + 0.26)
    if kind == "burrow":
        # Lore phase 3: sinking into the carpet: the voice slowed, a rug dragged, a muffled thump.
        b = resample(base, 0.85)
        db = min(len(b) / SR, 0.6)
        b = b[:n_of(db)]
        drag = onepole_lp(svf(noise(rng, 0.3), 500, 0.6), 700) * np.sin(np.pi * tt(0.3) / 0.3) ** 2 * 1.4
        thump = onepole_lp(noise(rng, 0.1), 220) * exp_env(0.1, 0.03) * 1.6
        return seq([(0.0, b, 1.0), (db * 0.5, drag, 1.0), (db * 0.5 + 0.26, thump, 1.0)], db * 0.5 + 0.38)
    if kind == "phase":
        b = resample(base, 0.62)
        db = min(len(b) / SR, 0.9)
        b = b[:n_of(db)]
        d = db + 0.15
        swell = rumble(rng, d, 220) * np.clip(tt(d) / d, 0, 1) ** 2 * 0.5 + sine(55, d) * np.clip(tt(d) / d, 0, 1) ** 2 * 0.25
        return seq([(0.0, b, 1.0), (0.0, swell, 1.0)], d)
    raise ValueError(kind)


def move_for(eid, kind, rng):
    base = norm(tell_for(eid, rng))
    return move_shape(kind, base, VOICES[eid][1], rng)


# ---------------------------------------------------------------- the player's own sounds
def swing_sfx(rng):
    """The melee swing: a short soft swish, no impact."""
    return onepole_lp(swish(rng, 0.16, 1400, 500, 1.4), 2000)


def beam_sfx(rng):
    """The beam: a projector's fan spinning up and settling (v0.15l: no hum tone)."""
    d = 0.7
    return whirr(rng, d, 280, 22, 520) * adsr(d, 0.15, 0.1, 0.8, 0.25) + rumble(rng, d, 140) * adsr(d, 0.15, 0.1, 0.6, 0.3) * 0.5


def senior_sfx(rng):
    """The Super Senior transformation: static crawling up the carpet, a swell of rumble and a
    big landing thud (v0.15l: no chord, no bright burst)."""
    d = 0.85
    crackle = bandnoise(rng, 0.5, 900, 0.7) * (rng.uniform(0, 1, n_of(0.5)) > 0.85) * np.clip(tt(0.5) / 0.5, 0, 1) * 1.5
    swell = swish(rng, 0.5, 300, 900, 1.0) + rumble(rng, 0.5, 180) * np.clip(tt(0.5) / 0.5, 0, 1)
    return seq([(0.0, crackle, 1.0), (0.0, swell, 1.0), (0.48, thud(rng, 55, 0.37, 0.11, 1.0), 1.4)], d)


def release_sfx(rng):
    """The release: a paper knife drawn from its sleeve and stuck into the desk (v0.15l: no ring)."""
    scrape = svf(noise(rng, 0.22), glide(600, 1500, 0.22, 0.6), 1.4) * np.clip(tt(0.22) / 0.22, 0, 1)
    return seq([(0.0, scrape, 1.0), (0.2, knock(rng, 500, 120, 0.12), 1.2), (0.2, thud(rng, 110, 0.2, 0.04), 0.8)], 0.5)


def lash_sfx(rng):
    """The tentacle arm: a rubbery swish and a dull slap where it lands."""
    sw = swish(rng, 0.14, 1400, 500, 1.3)
    return seq([(0.0, sw, 1.0), (0.13, slap(rng, 0.06, 700, 120), 0.9)], 0.2)


def tell_kinds(enemy):
    """The tell kinds of an enemy's attacks (CoreSim.tell_kind), plus phase for a pattern."""
    table = json.loads(ENEMIES.read_text())["attacks"]
    kinds = []
    for aid in enemy.get("attacks", []):
        a = table.get(aid, {})
        k = a.get("kind", "shot")
        if k == "shot" and float(a.get("spread", 0)) >= 300:
            k = "ring"
        if k not in kinds:
            kinds.append(k)
    if enemy.get("pattern") and any(ph.get("roar") for ph in enemy["pattern"].get("phases", [])):
        kinds.append("phase")
    return kinds


# id -> (hit: the short sound when a shot lands, in the type's own material; is_boss)
VOICES = {
    "de_klant": (lambda r: thud(r, 100, 0.09, 0.025), False),
    "de_stagiair": (lambda r: click(r, 1300, 0.06, 0.004, 170, 0.5), False),
    "de_postbode": (lambda r: flop(r, 95, 0.09), False),
    "de_projectmanager": (lambda r: knock(r, 600, 140, 0.09), False),
    "de_scrum_master": (lambda r: slap(r, 0.09, 1200, 170), False),
    "de_printer": (lambda r: mix(whirr(r, 0.09, 380, 30) * exp_env(0.09, 0.03), thud(r, 90, 0.09, 0.02)), False),
    "de_programmeur": (lambda r: click(r, 1100, 0.07, 0.006, 140, 0.7), False),
    "de_developer": (lambda r: mix(thud(r, 120, 0.09, 0.02), slap(r, 0.06, 1000, 140) * 0.5), False),
    "de_recruiter": (lambda r: rattle(r, 0.09, 40, 480, 130), False),
    "de_jurist": (lambda r: knock(r, 420, 110, 0.09), False),
    "de_moderator": (lambda r: thud(r, 60, 0.09, 0.03, 0.8), False),
    "de_influencer": (lambda r: clack(r, 1100, 0.02, 150)[:n_of(0.09)], False),
    "de_engagementboer": (lambda r: pop(r, 900), False),
    "de_ambassadeur": (lambda r: mix(thud(r, 140, 0.09, 0.02), 0.4 * bandnoise(r, 0.09, 800, 0.7) * exp_env(0.09, 0.02)), False),
    "de_ringlamp": (lambda r: click(r, 800, 0.07, 0.006, 130, 0.6), False),
    "de_marketeer": (lambda r: slap(r, 0.09, 1000, 120), False),
    "de_melding": (lambda r: click(r, 1000, 0.06, 0.004, 160, 0.6), False),
    "de_consultant": (lambda r: slap(r, 0.09, 900, 110), False),
    "de_accountmanager": (lambda r: mix(swish(r, 0.09, 700, 1100) * 0.6, click(r, 900, 0.09, 0.006, 140, 0.6)), False),
    "de_loodgieter": (lambda r: knock(r, 280, 110, 0.09), False),
    "de_zwam": (lambda r: onepole_lp(svf(noise(r, 0.09), 1100, 0.8), 1500) * np.sin(np.pi * tt(0.09) / 0.09) ** 2 * 3, False),
    "de_dagon": (lambda r: glug(r, 0.09, 200, 360), False),
    "de_onderzoeker": (lambda r: knock(r, 720, 150, 0.09), False),
    "de_prototype": (lambda r: mix(thud(r, 110, 0.09, 0.02), rattle(r, 0.06, 40, 520, 140) * 0.5), False),
    "de_synergie": (lambda r: clack(r, 800, 0.02, 130)[:n_of(0.09)], False),
    "de_ethicus": (lambda r: mix(thud(r, 95, 0.09, 0.025), slap(r, 0.05, 1100, 140) * 0.5), False),
    "boss_buddy": (lambda r: mix(whirr(r, 0.12, 420, 30) * exp_env(0.12, 0.04), thud(r, 70, 0.12, 0.035)), True),
    "boss_nyarlathotep": (lambda r: mix(thud(r, 60, 0.12, 0.035), slap(r, 0.06, 900, 140) * 0.4), True),
    "boss_azathoth": (lambda r: mix(thud(r, 55, 0.14, 0.04), whirr(r, 0.12, 300, 30) * exp_env(0.12, 0.04) * 0.6), True),
    "de_piper": (lambda r: knock(r, 420, 120, 0.09), False),
    "de_autopiper": (lambda r: mix(click(r, 1300, 0.03, 0.004, 160, 0.3), thud(r, 140, 0.08, 0.02) * 0.6), False),
    "de_caller": (lambda r: clack(r, 640, 0.03, 120)[:n_of(0.09)], False),
    "boss_manager": (lambda r: mix(thud(r, 70, 0.12, 0.035), slap(r, 0.08, 1000, 120) * 0.5), True),
    "boss_hr": (lambda r: mix(rustle(r, 0.12, 1300, 0.6), thud(r, 80, 0.12, 0.03)), True),
    "boss_kater": (lambda r: flop(r, 65, 0.12), True),
    "boss_ambitie": (lambda r: clack(r, 850, 0.02, 120)[:n_of(0.12)], True),
    "boss_klant": (lambda r: thud(r, 80, 0.12, 0.035), True),
    "boss_printer": (lambda r: mix(whirr(r, 0.12, 300, 11) * exp_env(0.12, 0.05), thud(r, 55, 0.12, 0.04)), True),
    "boss_ceo": (lambda r: thud(r, 55, 0.12, 0.04, 0.9), True),
    "boss_cfo": (lambda r: mix(click(r, 1100, 0.12, 0.005, 140, 0.6), thud(r, 60, 0.12, 0.03) * 0.6), True),
    "boss_cto": (lambda r: clack(r, 700, 0.02, 120)[:n_of(0.12)], True),
    "boss_cthulhu": (lambda r: mix(rumble(r, 0.12, 130) * exp_env(0.12, 0.05), thud(r, 50, 0.12, 0.04)), True),
    "great_meeting": (lambda r: knock(r, 850, 160, 0.12), True),
    "great_deepsea": (lambda r: glug(r, 0.12, 140, 240), True),
    "great_deadline": (lambda r: knock(r, 750, 150, 0.12), True),
    "boss_purpose": (lambda r: mix(pop(r, 1000), rustle(r, 0.12, 1500, 0.3) * 0.4), True),
    "boss_picket": (lambda r: thud(r, 70, 0.12, 0.04), True),
}
STYLE = {
    "de_klant": "two fists on the counter", "de_stagiair": "an eager pen clicked three times",
    "de_postbode": "the mail slot's flap clacks, a parcel lands", "de_projectmanager": "two taps on the planning board, a binder snapped shut",
    "de_scrum_master": "sticky notes slapped on the board, quicker and quicker", "de_printer": "the printer whirrs up and feeds a sheet",
    "de_programmeur": "soft typing and the return key", "de_developer": "a laptop fan, then the lid shut",
    "de_recruiter": "a phone buzzing on the desk, twice", "de_jurist": "three dull gavel knocks",
    "de_moderator": "a heavy hammer on the desk over a rumble", "de_influencer": "tap tap on a phone screen, a shutter clack",
    "de_engagementboer": "bubble wrap, pop pop", "de_ambassadeur": "two thumps on a megaphone's mic and its fuzz",
    "de_ringlamp": "a fluorescent tube flickering on", "de_marketeer": "a flip-chart page swung over and slapped flat",
    "de_melding": "a ticket printer's ticks and the stub torn", "de_consultant": "briefcase latches and a folder slapped down",
    "de_accountmanager": "a sleeve's whoosh and a pen set down", "de_loodgieter": "a wrench on a pipe, two dull thunks",
    "de_zwam": "soft dry spore puffs", "de_dagon": "the water cooler, two deep gulps",
    "de_onderzoeker": "a glass stopper twisted out, a clipboard tapped twice", "de_prototype": "castors spun in place, a gas lift hisses",
    "de_synergie": "two staplers a beat apart, never together", "de_ethicus": "a breath on the stamp, then the stamp",
    "boss_buddy": "a kiosk fan spins up, the paper slot feeds, a click",
    "boss_nyarlathotep": "a slide clicker, muffled applause, a low hum",
    "boss_azathoth": "tape reels whirl, a rumble, a cassette click", "de_piper": "a breathy puff through a grille, a knock",
    "de_autopiper": "a little drone's whirr dips, a tick", "de_caller": "a receiver off its cradle, the cord rattles",
    "boss_manager": "two memo stamps and a hand flat on the desk", "boss_hr": "a form shuffle and two stern stamps",
    "boss_kater": "the blinds let down, a head on the desk", "boss_ambitie": "stapler clacks, faster and faster",
    "boss_klant": "fists pounding the counter", "boss_printer": "a big paper jam grinding, then the stamp",
    "boss_ceo": "the leather chair creaks back, a hand slams the desk", "boss_cfo": "the adding machine, a receipt torn, a thud",
    "boss_cto": "server fans spinning up, two relays", "boss_cthulhu": "the whole building groans",
    "great_meeting": "the wall clock ticking over the ventilation", "great_deepsea": "deep pipes swallowing over a rumble",
    "great_deadline": "the clock's ticks speeding up over a rumble", "boss_purpose": "a party popper and the confetti settling",
    "boss_picket": "two drum beats and a placard slapped on the floor",
}
HIT_STYLE = {
    "de_klant": "a fist's thud", "de_stagiair": "a pen click", "de_postbode": "a parcel flopping down",
    "de_projectmanager": "a knock on the board", "de_scrum_master": "a sticky-note slap", "de_printer": "a whirr and a thud",
    "de_programmeur": "a key bottoming out", "de_developer": "a laptop lid's thud", "de_recruiter": "a phone's short buzz on the desk",
    "de_jurist": "a gavel knock", "de_moderator": "a low hammer thud", "de_influencer": "a shutter clack",
    "de_engagementboer": "one bubble-wrap pop", "de_ambassadeur": "a mic thump and fuzz", "de_ringlamp": "a lamp switch click",
    "de_marketeer": "a page slapped flat", "de_melding": "a ticket-printer tick", "de_consultant": "a folder slap",
    "de_accountmanager": "a sleeve swish and a click", "de_loodgieter": "a dull pipe knock", "de_zwam": "a spore puff",
    "de_dagon": "a small gulp", "de_onderzoeker": "a clipboard knock", "de_prototype": "a thud and a castor rattle",
    "de_synergie": "a stapler clack", "de_ethicus": "a stamp", "boss_buddy": "a fan whirr and a thud", "boss_nyarlathotep": "a soft thud and a slap", "boss_azathoth": "a deep thud and a reel whirr", "de_piper": "a speaker knock", "de_autopiper": "a click and a small thud", "de_caller": "a receiver clack", "boss_manager": "a stamp", "boss_hr": "a form rustle and a thud", "boss_kater": "a soft flop",
    "boss_ambitie": "a stapler clack", "boss_klant": "a heavy fist", "boss_printer": "a grind and a thud", "boss_ceo": "a deep desk thud",
    "boss_cfo": "an adding-machine key and a thud", "boss_cto": "a relay clack", "boss_cthulhu": "a rumble and a thud",
    "great_meeting": "a clock knock", "great_deepsea": "a deep gulp", "great_deadline": "a clock knock",
    "boss_purpose": "a popper pop and confetti", "boss_picket": "a drum thud",
}
# The v0.11-v0.15h character of each sound, for the old-vs-new list (docs/reference/sfx-list.md).
OLD_STYLE = {
    "de_onderzoeker": "(new in lore phase 2)", "de_prototype": "(new in lore phase 2)", "de_synergie": "(new in lore phase 2)",
    "de_ethicus": "(new in lore phase 2)", "boss_buddy": "(new in lore phase 2)", "boss_nyarlathotep": "(new in lore phase 3)", "boss_azathoth": "(new in lore phase 4)", "de_piper": "(new in lore phase 4)", "de_autopiper": "(new in lore phase 4)", "de_caller": "(new in lore phase 4)",
    "de_klant": "indignant buzzer, vowel-like formant blip", "de_stagiair": "quick eager rising chirps",
    "de_postbode": "bicycle-bell double ding", "de_projectmanager": "calendar-reminder two-tone ping",
    "de_scrum_master": "egg-timer ticks and a ding", "de_printer": "mechanical whirr and paper feed",
    "de_programmeur": "keyboard rattle and a return key", "de_developer": "laptop start chime",
    "de_recruiter": "desk-phone ring bursts", "de_jurist": "three wooden gavel knocks",
    "de_moderator": "heavy hammer thud and a low tone", "de_influencer": "flash charge whine and camera shutter",
    "de_engagementboer": "notification pop pop", "de_ambassadeur": "megaphone squawk with feedback",
    "de_ringlamp": "electric hum building to a zap", "de_marketeer": "short brass fanfare stab",
    "de_melding": "tiny triple notification blip", "de_consultant": "cash register ka-ching",
    "de_accountmanager": "whoosh and a click", "de_loodgieter": "metal pipe clanks",
    "de_zwam": "soft dry spore puffs", "de_dagon": "a low conch horn and rising bubbles",
    "boss_manager": "memo stamps and low brass", "boss_hr": "form shuffle and a stern two-note",
    "boss_kater": "tired falling synth drone", "boss_ambitie": "rising square arpeggio",
    "boss_klant": "service-bell dings, insistent", "boss_printer": "big paper-jam grind and stamp",
    "boss_ceo": "low gong swell", "boss_cfo": "coin cascade over a thud", "boss_cto": "servo whine over a drone",
    "boss_cthulhu": "deep detuned choir pad", "great_meeting": "clock ticks over an endless drone",
    "great_deepsea": "sonar ping with echo and rumble", "great_deadline": "accelerating ticks over a square drone",
    "boss_purpose": "cheery jingle that goes flat", "boss_picket": "two drum beats and a megaphone call",
}
GENERIC_STYLE = {
    "block": ("a shield block: a bell-like clank over a thud", "a plastic clipboard's dull thock"),
    "player-hurt": ("a short falling square-wave buzz", "a dull punch into a stack of paper: a thud and a slap"),
    "lash": ("a falling swish and a soft snap", "a rubbery swish and a dull slap where it lands"),
    "swing": ("a soft swish", "a soft swish (unchanged in kind, a little duller)"),
    "beam": ("a projector fan and a warm rising hum (tonal)", "a projector's fan spinning up, no hum"),
    "release": ("a paper knife drawn, a bright scrape and a ring", "a paper knife drawn and stuck into the desk: a scrape and a knock"),
    "senior": ("static, a rising power chord and a bright burst", "static on the carpet, a swell of rumble and a big landing thud"),
    "cue-body": ("(new in v0.17)", "the threat-class cue of a dash or slam: a heavy shoe scuffed into the carpet and a stamp"),
    "cue-shot": ("(new in v0.17)", "the threat-class cue of a thrown thing: a sheet pulled from a stack and a dull tick"),
    "cue-soft": ("(new in v0.17)", "the threat-class cue of a harmless move: a soft sleeve rustle"),
    "lock": ("(new in v0.17)", "the aim locks: a dull ballpoint click"),
    "rel-dash": ("(new in v0.17)", "a dash goes: an office chair kicked off, its castors rolling"),
    "rel-slam": ("(new in v0.17)", "a slam lands: a heavy binder dropped flat"),
    "rel-throw": ("(new in v0.17)", "a thing is thrown: a sheet flicked off the fingers"),
}
MOVE_STYLE = {
    "dash": ("revs up (a saw) and whooshes", "a chair rolled across the floor"),
    "slam": ("drops over a low rumble and a thump", "drops over a low rumble and a thump (unchanged)"),
    "shot": ("a breath drawn in and a low pff", "a breath drawn in and a low pff (unchanged)"),
    "ring": ("warbles and sweeps a sine up", "warbles and sweeps a band of air up"),
    "summon": ("two rising notes", "two knocks on a door"),
    "rally": ("a whistled rising triad", "three claps"),
    "bounce": ("a boing", "a stress ball bouncing"),
    "phase": ("the voice slowed under a sawtooth swell", "the voice slowed under a swell of rumble"),
    "burrow": ("(new in lore phase 3)", "a rug dragged over the floor and a muffled thump"),
}


def tell_for(eid, rng):
    return globals()["tell_" + eid.replace("de_", "", 1) if eid.startswith("de_") else "tell_" + eid](rng)


def hit_for(eid, rng):
    """v0.15l: a shot lands on the type's own material (a thud, a slap, a click, a knock), dry."""
    hit, boss = VOICES[eid]
    d = 0.12 if boss else 0.09
    x = hit(rng)[:n_of(d)]
    return np.concatenate([x, np.zeros(max(0, n_of(d) - len(x)))]) * exp_env(d, d * 0.45, 0.004)


def death_for(eid, rng):
    """The possessing AI pushed out: the type's own sound stutters and crushes into static, then
    the colleague comes to: papers settle and something soft is set down (v0.15l: no falling tone
    of relief any more)."""
    boss = VOICES[eid][1]
    d = 0.8 if boss else 0.5
    base_d = d * 0.55
    base = norm(tell_for(eid, rng))[:n_of(base_d)]
    out = []
    pos = 0
    gsize = n_of(0.022)
    while pos < len(base):
        g = base[pos:pos + gsize]
        out.append(g)
        if rng.uniform() < 0.35:
            out.append(g * 0.8)
        pos += gsize
    st = np.concatenate(out)[:n_of(base_d)]
    n = len(st)
    held = np.empty_like(st)
    i = 0
    while i < n:
        hold = 1 + int(10 * i / n)
        held[i:i + hold] = st[i]
        i += hold
    held = crush(held, 6) * np.linspace(1, 0.3, n)
    y = silence(d)
    place(y, held, 0.0, 1.0)
    sd = d * 0.7
    stat = onepole_lp(hp(noise(rng, sd) * (rng.uniform(0, 1, n_of(sd)) > 0.5), 600), 2000) * exp_env(sd, sd * 0.35, 0.01)
    place(y, stat, 0.03, 0.35)
    rd = d * 0.45
    place(y, rustle(rng, rd, 1100, 0.3) * np.linspace(1, 0.2, n_of(rd)), d * 0.45, 0.35)
    place(y, flop(rng, 75 if not boss else 55, 0.14), d - 0.17, 0.4)
    return y


# v0.17 round 4 (the sound says the threat class and the side): a cue under every tell by the
# contour's class (lemon: a thing is thrown at you; vermilion: a body comes for a whole heart;
# orchid: harmless), the same for every colleague, so the ear learns three cues, not 30 voices.
# The game pans it (and the tell) to the colleague's side. Office foley like the rest: no tone.
def cue_body_sfx(rng):
    """A body coming: a heavy shoe dug into the carpet (a low scuff dragged down) and a stamp."""
    d = 0.3
    scuff = svf(noise(rng, 0.2), glide(300, 110, 0.2, 0.8), 1.4) * np.clip(tt(0.2) / 0.05, 0, 1) * np.linspace(1, 0.5, n_of(0.2))
    scuff = onepole_lp(scuff, 700)
    return hp(seq([(0.0, scuff, 1.4), (0.03, rumble(rng, 0.2, 140), 0.8), (0.19, thud(rng, 75, 0.11, 0.03, 0.6), 1.4)], d), 60)


def cue_shot_sfx(rng):
    """A thing about to be thrown: a sheet pulled quickly from a stack and a dull tick as it is held."""
    d = 0.28
    pull = svf(noise(rng, 0.16), glide(700, 1500, 0.16, 0.7), 1.3) * np.clip(tt(0.16) / 0.12, 0, 1)
    # round 8: a sharp paper snap first (under 20 ms), so its onset differs from the soft cue's
    snap = hp(noise(rng, 0.018), 1200) * exp_env(0.018, 0.004, 0.0005)
    return hp(seq([(0.0, snap, 0.7), (0.012, pull, 0.9), (0.17, knock(rng, 1000, 170, 0.06), 0.9)], d), 140)


def cue_soft_sfx(rng):
    """Harmless: a soft cloth rustle, like a sleeve lifted (no thud, no tick)."""
    d = 0.26
    # round 9: shorter, quieter, lower-mid: the harmless cue the least energetic of the three
    return svf(rustle(rng, d, 750, 0.22), 750, 0.9) * np.sin(np.pi * np.clip(tt(d) / d, 0, 1)) * 0.55


def lock_sfx(rng):
    """The aim locks: a ballpoint pen clicked once, dull."""
    d = 0.07
    # round 9: a short 1-3 kHz click on top so the ear can place it left or right
    tick = svf(noise(rng, 0.012), 1900, 1.2) * exp_env(0.012, 0.003, 0.0005)
    body = knock(rng, 900, 160, d) * 0.9 + onepole_lp(noise(rng, d), 900) * exp_env(d, 0.006, 0.001) * 0.5
    return hp(seq([(0.0, body, 1.0), (0.0, tick, 0.6)], d), 140)


# v0.17 round 6: the release, by class, at the windup's end (the "now" to the ear).
def rel_dash_sfx(rng):
    """A dash goes: an office chair kicked off, its castors rolling away (a short low roll)."""
    d = 0.2
    roll = svf(noise(rng, d), glide(500, 260, d, 0.8), 1.2) * exp_env(d, 0.08, 0.004)
    return hp(seq([(0.0, knock(rng, 380, 110, 0.06), 0.8), (0.01, roll, 1.0)], d), 120)


def rel_slam_sfx(rng):
    """A slam lands: a heavy binder dropped flat on the floor."""
    d = 0.18
    return hp(seq([(0.0, slap(rng, 0.08, 700, 95), 1.0), (0.0, thud(rng, 70, 0.16, 0.04, 0.7), 1.2)], d), 90)


def rel_throw_sfx(rng):
    """A thing is thrown: a sheet flicked off the fingers."""
    d = 0.1
    return hp(svf(noise(rng, d), glide(1200, 1900, d, 0.7), 1.6) * exp_env(d, 0.025, 0.002), 150)


def block_sfx(rng):
    """A shot stopped by a shield: a plastic clipboard's dull thock (v0.15l: no clank)."""
    d = 0.12
    return knock(rng, 650, 130, d) * 0.9 + onepole_lp(noise(rng, d), 600) * exp_env(d, 0.014, 0.003) * 0.8


def hurt_sfx(rng):
    """The player is hit: a dull punch into a stack of paper (v0.15l: no falling buzz)."""
    d = 0.22
    return seq([(0.0, thud(rng, 85, 0.2, 0.05, 0.9), 1.2), (0.01, slap(rng, 0.1, 900, 110), 0.8),
                (0.05, rustle(rng, 0.14, 1100, 0.5), 0.35)], d)


# ---------------------------------------------------------------- levels, encode, check
def short_term_db(x):
    w = n_of(0.05)
    if len(x) <= w:
        return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
    c = np.cumsum(np.concatenate([[0.0], x ** 2]))
    rms = np.sqrt((c[w:] - c[:-w]) / w)
    return 20 * np.log10(np.max(rms) + 1e-12)


def true_peak_db(x):
    n = len(x)
    spec = np.fft.rfft(x, n)
    up = np.fft.irfft(spec, n * 4) * 4
    return 20 * np.log10(max(np.max(np.abs(up)), np.max(np.abs(x))) + 1e-12)


def soften(x):
    """v0.13: a gentle two-pole low-pass (SOFTEN_HZ) with a little of the dry signal kept, so
    every sound keeps its colour but loses the edge that put it in front of the music."""
    return 0.85 * onepole_lp(onepole_lp(x, SOFTEN_HZ), SOFTEN_HZ) + 0.15 * x


def frequent_key(name, kind):
    """v0.15h: the FREQUENT_SOFTEN_HZ key of a sound that comes often in a fight, else None."""
    if name.endswith("-tell-shot"):
        return "shot"
    return kind if kind in FREQUENT_SOFTEN_HZ else None


def level(x, kind, name=""):
    x = x - np.mean(x)
    x = soften(x)
    fk = frequent_key(name, kind)
    hz = FREQUENT_SOFTEN_HZ[fk] if fk else OTHER_SOFTEN_HZ
    x = onepole_lp(onepole_lp(x, hz), hz)
    # A sound that is bright by nature gets the same low-pass again until it sits under the
    # check's bright limit, with a margin (at most three times). v0.15l: every sound, not only
    # the frequent ones.
    for _ in range(3):
        if high_share_pct(x) <= 0.75 * HIGH_SHARE_MAX_PCT and harsh_db(x) <= HARSH_MAX_DB - 1.5:
            break
        x = onepole_lp(onepole_lp(x, hz), hz)
    x = hp(x, 40)
    x = fade(x)
    # 4 ms of silence in front: the Vorbis pre-echo of a hard transient must not click at sample 0
    x = np.concatenate([np.zeros(n_of(0.004)), x])
    x = x * 10 ** ((LEVEL_DB[kind] - short_term_db(x)) / 20)
    # Transient-heavy sounds (ticks, knocks) would be scaled far under their level by the peak
    # ceiling: a soft clip of the transients first (at most ~9 dB of it), so tells stay loudest.
    ceiling = 10 ** (PEAK_TARGET_DB / 20)
    for _ in range(4):
        if true_peak_db(x) <= PEAK_TARGET_DB + 0.5:
            break
        x = ceiling * np.tanh(x / ceiling)
        x = x * 10 ** ((LEVEL_DB[kind] - short_term_db(x)) / 20)
    tp = true_peak_db(x)
    if tp > PEAK_TARGET_DB:
        x = x * 10 ** ((PEAK_TARGET_DB - tp) / 20)
    return x


_CRC = []
for _i in range(256):
    _c = _i << 24
    for _ in range(8):
        _c = ((_c << 1) ^ 0x04C11DB7) if _c & 0x80000000 else (_c << 1)
    _CRC.append(_c & 0xFFFFFFFF)


def fix_ogg_serial(raw, serial):
    """libsndfile picks a random Ogg stream serial; pin it and redo each page CRC (as
    tools/music/render.py does) so a re-render is byte-identical."""
    out = bytearray(raw)
    pos = 0
    while pos < len(out):
        assert out[pos:pos + 4] == b"OggS", "unexpected Ogg layout"
        nseg = out[pos + 26]
        size = 27 + nseg + sum(out[pos + 27:pos + 27 + nseg])
        out[pos + 14:pos + 18] = serial.to_bytes(4, "little")
        out[pos + 22:pos + 26] = b"\0\0\0\0"
        crc = 0
        for byte in out[pos:pos + size]:
            crc = ((crc << 8) & 0xFFFFFFFF) ^ _CRC[(crc >> 24) ^ byte]
        out[pos + 22:pos + 26] = crc.to_bytes(4, "little")
        pos += size
    return bytes(out)


def encode(x):
    b = io.BytesIO()
    sf.write(b, x.astype(np.float32), SR, format="OGG", subtype="VORBIS", compression_level=VORBIS_LEVEL)
    return fix_ogg_serial(b.getvalue(), 0x5FC0011)


def seed_for(name):
    return zlib.crc32(name.encode()) & 0xFFFFFFFF


def jobs():
    enemies = json.loads(ENEMIES.read_text())["enemies"]
    ids = [e["id"] for e in enemies]
    missing = [i for i in ids if i not in VOICES]
    if missing:
        sys.exit(f"no voice for {missing}: add one to VOICES and a tell_ function")
    out = []
    for eid in ids:
        boss = VOICES[eid][1]
        out.append((f"{eid}-tell", "tell", boss, eid, lambda r, e=eid: tell_for(e, r)))
        out.append((f"{eid}-hit", "hit", boss, eid, lambda r, e=eid: hit_for(e, r)))
        out.append((f"{eid}-death", "death", boss, eid, lambda r, e=eid: death_for(e, r)))
    for en in enemies:
        eid = en["id"]
        for k in tell_kinds(en):
            out.append((f"{eid}-tell-{k}", "move", VOICES[eid][1], eid, lambda r, e=eid, kk=k: move_for(e, kk, r)))
    out.append(("block", "block", False, None, block_sfx))
    out.append(("lash", "lash", False, None, lash_sfx))
    out.append(("swing", "lash", False, None, swing_sfx))
    out.append(("beam", "power", False, None, beam_sfx))
    out.append(("release", "power", False, None, release_sfx))
    out.append(("senior", "power", False, None, senior_sfx))
    out.append(("player-hurt", "hurt", False, None, hurt_sfx))
    out.append(("cue-body", "tell", False, None, cue_body_sfx))
    out.append(("cue-shot", "tell", False, None, cue_shot_sfx))
    out.append(("cue-soft", "tell", False, None, cue_soft_sfx))
    out.append(("lock", "block", False, None, lock_sfx))
    out.append(("rel-dash", "block", False, None, rel_dash_sfx))
    out.append(("rel-slam", "block", False, None, rel_slam_sfx))
    out.append(("rel-throw", "block", False, None, rel_throw_sfx))
    return out


SHOT_HF_MARGIN_DB = 4.0
SHOT_HF_FLOOR_DB = -30.0
# v0.15h (Mark, 19 Dec 2026: "De sfx moet niet zo pingerig worden"): the sounds that come often in
# a fight (frequent_key: hits, frees, blocks, the hurt, the lash, the aimed shot's tell) may have no
# harsh high edge: their loudest 3 ms above ~3 kHz stays HARSH_MAX_DB under the sound's own level,
# and their energy above 2.5 kHz under HIGH_SHARE_MAX_PCT. v0.15c's hits reached -3.5 dB and 99.8 %
# (a cash-register ka-ching on every shot that landed).
HARSH_MAX_DB = -14.0
HIGH_SHARE_MAX_PCT = 6.0


def harsh_db(x):
    """The loudest 3 ms of the band above ~3 kHz, relative to the sound's own level (dB)."""
    h = hp(hp(x, 3000), 3000)
    w = n_of(0.003)
    return 20 * np.log10(np.max(np.convolve(np.abs(h), np.ones(w) / w, "same")) + 1e-12) - short_term_db(x)


def high_share_pct(x):
    """The share of the energy above 2.5 kHz (%)."""
    X = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return 100 * float(X[f > 2500].sum() / (X.sum() + 1e-20))


# v0.15l (Mark, 21 Dec 2026, on polish-3: "de SFX zijn echt major irritant. Ik wil geen pling alsof
# het een flipperkast is"): no gameplay sound may be tonal. tonality() looks at the spectrum in
# 46 ms frames (hop 12 ms) between TONAL_LO_HZ and TONAL_HI_HZ (the body of a thud under 300 Hz is
# allowed: that is what makes it a thud):
#   - flatness: the spectral flatness after the slope is taken out (each bin over the median of its
#     +-16 neighbours), weighted by the band's energy per frame. Noise is about 0.56, a struck bell
#     or a beep near 0. At least FLAT_MIN, unless the band holds under BAND_MIN of the energy
#     (a pure low thud has next to nothing there to judge).
#   - ring: a narrow peak (PEAK_DB over its neighbours, within 30 dB of the frame's loudest bin)
#     that stays in the same place frame after frame: a bell, a chime, a beep. At most RING_MAX_MS.
#   - ping: the same above PING_HZ, where it pierces: at most PING_MAX_MS.
# v0.15h's sounds measured: bells, pings and chimes 0.00-0.10 flat with 200-700 ms of ring; the
# frees' falling tone of relief 220-430 ms; noise-like sounds (swish, block, lash) 0.5-0.6 flat.
TONAL_LO_HZ = 300.0
TONAL_HI_HZ = 6000.0
PEAK_DB = 12.0
FLAT_MIN = 0.35
BAND_MIN = 0.05
RING_MAX_MS = 35.0
PING_HZ = 2000.0
PING_MAX_MS = 12.0
# agy's review of #103: a low bell or drone (80-300 Hz) hides from the band above; a narrow peak
# there may stay for a thud's body to die away (LOW_RING_MAX_MS), not for a held note.
LOW_HZ = 80.0
LOW_RING_MAX_MS = 150.0
LOW_DECAY_DB = 0.8   # per 11.6 ms frame: a thud's body falls 1.5-3 dB a frame, a low bell 0.3
# and a tone can hide in a loud noise burst's average: the quietest-but-audible frames (the 10th
# percentile of those within 20 dB of the loudest) must be noise-like too.
FLAT_LOW_MIN = 0.15


def _runs(peak, f, lo, hi, lvl=None):
    """The longest run of frames in which a narrow peak stays within +-2 bins, between lo and hi Hz:
    (frames, its frequency). With `lvl`, only frames where the peak holds its level (falls less
    than LOW_DECAY_DB a frame) carry a run on: a held or slowly dying note, not a thud's body."""
    sel = (f >= lo) & (f < hi)
    run = np.zeros(peak.shape[1], dtype=int)
    best, best_hz = 0, 0.0
    for t in range(peak.shape[0]):
        prev = run.copy()
        for sh in (1, 2):
            prev[sh:] = np.maximum(prev[sh:], run[:-sh])
            prev[:-sh] = np.maximum(prev[:-sh], run[sh:])
        ok = peak[t] & sel
        if lvl is not None and t > 0:
            before = lvl[t - 1].copy()
            for sh in (1, 2):
                before[sh:] = np.maximum(before[sh:], lvl[t - 1][:-sh])
                before[:-sh] = np.maximum(before[:-sh], lvl[t - 1][sh:])
            ok &= (lvl[t] - before) > -LOW_DECAY_DB
        run = np.where(ok, prev + 1, 0)
        if run.max() > best:
            best = int(run.max())
            best_hz = float(f[int(run.argmax())])
    return best, best_hz


def tonality(x):
    """The check's numbers for a mono sound at SR: flat (energy-weighted), flat_low (10th
    percentile of the audible frames), ring ms and its Hz (TONAL_LO_HZ-TONAL_HI_HZ), ping ms (over
    PING_HZ), low ring ms (LOW_HZ-TONAL_LO_HZ), the band's share of the energy."""
    nfft, hop, k = 1024, 256, 16
    # Half a window of silence in front, so a sound that starts hard is not under the Hann's edge.
    x = np.concatenate([np.zeros(nfft // 2), np.asarray(x, dtype=float), np.zeros(nfft)])
    win = np.hanning(nfft)
    starts = range(0, max(1, len(x) - nfft), hop)
    S = np.abs(np.fft.rfft(np.array([x[i:i + nfft] * win for i in starts]), axis=1)) ** 2 + 1e-14
    f = np.fft.rfftfreq(nfft, 1 / SR)
    band = (f >= TONAL_LO_HZ) & (f <= TONAL_HI_HZ)
    pad = np.pad(S, ((0, 0), (k, k)), mode="edge")
    med = np.median(np.lib.stride_tricks.sliding_window_view(pad, 2 * k + 1, axis=1), axis=2)
    ratio = S / med
    r = ratio[:, band]
    flat_t = np.exp(np.mean(np.log(r), axis=1)) / np.mean(r, axis=1)
    be = S[:, band].sum(1)
    act = be > be.max() * 1e-3
    flat = float(np.sum(flat_t[act] * be[act]) / np.sum(be[act]))
    loud = be > be.max() * 1e-2
    flat_low = float(np.percentile(flat_t[loud], 10)) if loud.any() else 1.0
    lvl = 10 * np.log10(S)
    loc = np.zeros_like(S, dtype=bool)
    loc[:, 1:-1] = (S[:, 1:-1] >= S[:, :-2]) & (S[:, 1:-1] >= S[:, 2:])
    peak = loc & (10 * np.log10(ratio) > PEAK_DB) & (lvl > lvl.max(1, keepdims=True) - 30)
    allact = S.sum(1) > S.sum(1).max() * 1e-3
    peak &= allact[:, None]
    ms = 1000.0 * hop / SR
    ring, ring_hz = _runs(peak, f, TONAL_LO_HZ, TONAL_HI_HZ + 1)
    ping, _ = _runs(peak, f, PING_HZ, TONAL_HI_HZ + 1)
    low, _ = _runs(peak, f, LOW_HZ, TONAL_LO_HZ, lvl)
    # A run of n frames spans (n - 1) hops: one frame alone is no ring at all.
    to_ms = lambda n: max(n - 1, 0) * ms  # noqa: E731
    return dict(flat=flat, flat_low=flat_low, ring=to_ms(ring), ring_hz=ring_hz, ping=to_ms(ping),
                low=to_ms(low), band=float(be.sum() / S.sum()))


def tonal_problems(x):
    """What makes a sound tonal, by the numbers of tonality(); empty when it passes."""
    t = tonality(x)
    out = []
    if t["band"] >= BAND_MIN and t["flat"] < FLAT_MIN:
        out.append(f"tonal: flatness {t['flat']:.2f} (min {FLAT_MIN})")
    if t["band"] >= BAND_MIN and t["flat_low"] < FLAT_LOW_MIN:
        out.append(f"tonal in places: flatness {t['flat_low']:.2f} in its quieter frames (min {FLAT_LOW_MIN})")
    if t["ring"] > RING_MAX_MS:
        out.append(f"rings: a tone at {t['ring_hz']:.0f} Hz for {t['ring']:.0f} ms (max {RING_MAX_MS:.0f})")
    if t["ping"] > PING_MAX_MS:
        out.append(f"pings: a tone above {PING_HZ:.0f} Hz for {t['ping']:.0f} ms (max {PING_MAX_MS:.0f})")
    if t["low"] > LOW_RING_MAX_MS:
        out.append(f"hums: a low tone ({LOW_HZ:.0f}-{TONAL_LO_HZ:.0f} Hz) for {t['low']:.0f} ms (max {LOW_RING_MAX_MS:.0f})")
    return out, t


def hf_level_db(x):
    """The loudest 3 ms of the band above ~1.8 kHz (dBFS): where a click lives."""
    h = hp(hp(x, 1800), 1800)
    w = n_of(0.003)
    return 20 * np.log10(np.max(np.convolve(np.abs(h), np.ones(w) / w, "same")) + 1e-12)


MEASURED = {}


def selftest():
    """The tonal check must still catch what it was made for and pass what it must pass; run with
    every --check, so the check cannot quietly go blind. Each bad case is built to trip one rule
    (agy's review of #103: pure sines alone tripped all of them at once)."""
    rng = np.random.default_rng(1)
    d = 0.4

    def nz(dd, lp=1500):
        return onepole_lp(noise(rng, dd), lp) * exp_env(dd, dd * 0.4)
    bell_ = sum(a * sine(880 * r, d) * exp_env(d, dc) for r, dc, a in ((1, 0.25, 1), (2.76, 0.12, 0.5), (5.4, 0.06, 0.3)))
    cases = (
        ("bell", bell_, "tonal"), ("beep", sine(1000, 0.15) * exp_env(0.15, 0.1, 0.005), "rings"),
        ("short high ping", mix(sine(2600, 0.04) * exp_env(0.04, 0.02), nz(0.3) * 0.3), "pings"),
        ("low bell", sine(200, d) * exp_env(d, 0.3), "hums"),
        ("tone in noise", mix(nz(d) * 2.0, sine(700, d) * exp_env(d, 0.5) * 0.25), "rings"),
        ("noise", nz(d), None), ("thud", thud(rng, 90, 0.2), None), ("slap", slap(rng), None),
        ("stapler", clack(rng), None), ("chair creak", creak(rng, 0.4), None))
    fails = []
    for nm, x, want in cases:
        probs, t = tonal_problems(x)
        caught = any(p.startswith(want) for p in probs) if want else False
        if want and not caught:
            fails.append(f"self-test: a {nm} passes the '{want}' rule ({probs})")
        if not want and probs:
            fails.append(f"self-test: a {nm} fails: {probs}")
    return fails


def check_all(names_kinds):
    """Decodes every file and checks it; returns (ok, rows, total bytes)."""
    ok = True
    rows = []
    total = 0
    digests = {}
    for name, kind, boss in names_kinds:
        p = OUT_DIR / f"{name}.ogg"
        problems = []
        if not p.exists():
            rows.append((name, "MISSING"))
            ok = False
            continue
        raw = p.read_bytes()
        total += len(raw)
        h = hashlib.sha256(raw).hexdigest()
        if h in digests:
            problems.append(f"identical to {digests[h]}")
        digests[h] = name
        try:
            x, sr = sf.read(io.BytesIO(raw), dtype="float64")
        except Exception as ex:  # noqa: BLE001
            rows.append((name, f"DOES NOT DECODE: {ex}"))
            ok = False
            continue
        if x.ndim > 1:
            problems.append("not mono")
            x = x[:, 0]
        if sr != SR:
            problems.append(f"rate {sr}")
        if not np.all(np.isfinite(x)):
            problems.append("NaN/inf")
        dur = len(x) / sr
        lo, hi = LENGTHS[(kind, boss)]
        if not (lo - 0.005 <= dur <= hi + 0.005):
            problems.append(f"length {dur:.3f} s outside {lo}-{hi}")
        tp = true_peak_db(x)
        if tp > TRUE_PEAK_DB:
            problems.append(f"true peak {tp:.1f} dBFS")
        if abs(x[0]) > 0.02 or abs(x[-1]) > 0.02:
            problems.append("click at an edge")
        if name.endswith("-tell-shot"):
            # v0.15c (Mark, 18 Dec 2026: "The clicking on enemies shooting must drop"): the aimed
            # shot's move may add no click on top of the type's own voice. Its loudest high band
            # (above ~1.8 kHz, 3 ms windows) stays within SHOT_HF_MARGIN_DB of the plain tell's
            # (or under SHOT_HF_FLOOR_DB, for a voice with next to no high band of its own);
            # v0.12-v0.15b's two cocking clicks were 6-40 dB over it.
            plain = OUT_DIR / f"{name[:-len('-tell-shot')]}-tell.ogg"
            if not plain.exists():
                problems.append(f"no plain tell {plain.name} to compare the shot tell with")
            else:
                hf = hf_level_db(x)
                over = hf - hf_level_db(sf.read(io.BytesIO(plain.read_bytes()), dtype="float64")[0])
                if over > SHOT_HF_MARGIN_DB and hf > SHOT_HF_FLOOR_DB:
                    problems.append(f"shot tell clicks: high band {over:.1f} dB over the plain tell")
        # v0.15l: every gameplay sound, not only the frequent ones: no harsh high edge, little
        # energy up high, and nothing tonal (tonality()).
        tp_probs, tn = tonal_problems(x)
        problems += tp_probs
        fl, ring = tn["flat"], tn["ring"]
        hd, hs = harsh_db(x), high_share_pct(x)
        if hd > HARSH_MAX_DB:
            problems.append(f"harsh: high band {hd:.1f} dB against its level (max {HARSH_MAX_DB})")
        if hs > HIGH_SHARE_MAX_PCT:
            problems.append(f"bright: {hs:.1f} % of the energy above 2.5 kHz (max {HIGH_SHARE_MAX_PCT})")
        st = short_term_db(x)
        rows.append((name, f"{dur:5.3f} s  peak {tp:5.1f}  level {st:6.1f}  flat {fl:4.2f}  ring {ring:3.0f} ms  {len(raw) / 1024:5.1f} KB" + ("  " + "; ".join(problems) if problems else "")))
        MEASURED[name] = dict(flat=round(fl, 2), ring_ms=round(ring), high_pct=round(hs, 1))
        ok = ok and not problems
    if total > TOTAL_LIMIT:
        ok = False
        rows.append(("TOTAL", f"{total} bytes > {TOTAL_LIMIT}"))
    for f in selftest():
        ok = False
        rows.append(("SELFTEST", f))
    return ok, rows, total


LIST = REPO / "docs" / "reference" / "sfx-list.md"


def write_list(js):
    """v0.15l: every sound effect with its old (v0.11-v0.15h) and new character and the check's
    numbers, for Mark (preview polish-4)."""
    old_kind = {"tell": "", "hit": "the type's timbre, short (pitch folded under 520 Hz)",
                "death": "the type's timbre stutters into static, then a soft falling tone of relief"}
    new_kind = {"tell": "", "hit": "a dry hit on the type's own material",
                "death": "the type's sound stutters into static, then papers settle and something soft is set down"}
    out = ["# Sound effects: old vs new (v0.15l)", "",
           "Mark, 21 Dec 2026, on polish-3: \"de SFX zijn echt major irritant. Ik wil geen pling alsof het een",
           "flipperkast is. Het slaat nergens op. Lore-wise is het echt gewoon bizar.\"", "",
           "Every gameplay sound is now office foley: low to mid, short, dry, not tonal. Written by",
           "`tools/sfx/render.py --list`; the numbers are the check's (`tonality()`): **flat** is the spectral",
           f"flatness with the slope taken out (noise ~0.56, a bell ~0; the check wants at least {FLAT_MIN}),",
           f"**ring** the longest narrow peak above {TONAL_LO_HZ:.0f} Hz that stays put (at most {RING_MAX_MS:.0f} ms), **high** the",
           f"share of energy above 2.5 kHz (at most {HIGH_SHARE_MAX_PCT:.0f} %). v0.15h's files under this check (21 Dec 2026): 206 of 233 fail.", "",
           "| # | File | Kind | Old character (v0.11-v0.15h) | New character (v0.15l) | flat | ring ms | high % |",
           "|---|---|---|---|---|---|---|---|"]
    for i, (name, kind, boss, eid, _) in enumerate(js, 1):
        m = MEASURED.get(name, {})
        if eid and kind == "move":
            mv = name.rsplit("-", 1)[1]
            old = f"{OLD_STYLE[eid]}; then {MOVE_STYLE[mv][0]}"
            new = f"{STYLE[eid]}; then {MOVE_STYLE[mv][1]}"
        elif eid:
            old = OLD_STYLE[eid] if kind == "tell" else old_kind[kind]
            new = STYLE[eid] if kind == "tell" else (HIT_STYLE[eid] + ", dry" if kind == "hit" else new_kind[kind])
        else:
            old, new = GENERIC_STYLE[name]
        out.append(f"| {i} | `{name}` | {kind} | {old} | {new} | {m.get('flat', '')} | {m.get('ring_ms', '')} | {m.get('high_pct', '')} |")
    LIST.write_text("\n".join(out) + "\n")
    print("wrote", LIST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="enemy ids (or block, player-hurt) to render")
    ap.add_argument("--check", action="store_true", help="render nothing, only check the files")
    ap.add_argument("--list", action="store_true", help="also write docs/reference/sfx-list.md (every sound, old vs new)")
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    js = jobs()
    prov_path = OUT_DIR / "provenance.json"
    prov = json.loads(prov_path.read_text()) if prov_path.exists() else {}
    files = prov.get("files", {})
    if not args.check:
        for name, kind, boss, eid, fn in js:
            if args.only and (eid or name) not in args.only:
                continue
            rng = np.random.default_rng(seed_for(name))
            x = level(fn(rng), kind, name)
            raw = encode(x)
            for _ in range(6):
                # Vorbis can overshoot on broadband noise: measure the decoded file, step down.
                tp = true_peak_db(sf.read(io.BytesIO(raw), dtype="float64")[0])
                if tp <= TRUE_PEAK_DB - 0.3:
                    break
                x = x * 10 ** ((TRUE_PEAK_DB - 0.5 - tp) / 20)
                raw = encode(x)
            (OUT_DIR / f"{name}.ogg").write_bytes(raw)
            files[f"{name}.ogg"] = dict(
                kind=kind, enemy=eid, boss=boss,
                style=(STYLE.get(eid, "") + "; " + name.rsplit("-", 1)[1] + " shape on top") if kind == "move" else
                STYLE.get(eid, "") if eid else GENERIC_STYLE[name][1],
                seed=seed_for(name), sample_rate=SR, sha256=hashlib.sha256(raw).hexdigest())
        prov = dict(
            _doc="v0.11-v0.15l sound effects of Theme B: tell, hit and death per enemy type, a tell per move "
                 "(v0.12: <id>-tell-<kind>), plus block, player-hurt, lash, swing, beam, release and senior. v0.15l: office "
                 "foley only (thuds, slaps, clicks, knocks, creaks, whirrs), nothing tonal (docs/reference/sfx-list.md). Synthesised by the generator from oscillators, noise, envelopes and "
                 "filters; no samples, no downloaded or third-party sounds. Licence: the repository's own.",
            generator=GENERATOR, render_date=RENDER_DATE, version=SFX_VERSION,
            command="uv run --quiet --with numpy --with soundfile python tools/sfx/render.py",
            files=dict(sorted(files.items())))
        prov_path.write_text(json.dumps(prov, indent=1, ensure_ascii=False) + "\n")
    ok, rows, total = check_all([(n, k, b) for n, k, b, _, _ in js])
    for name, info in rows:
        print(f"{name:28s} {info}")
    print(f"{len(js)} files, total {total} bytes ({total / 1024:.0f} KB, limit {TOTAL_LIMIT // 1000} KB)")
    print("CHECK OK" if ok else "CHECK FAILED")
    if args.list:
        write_list(js)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
