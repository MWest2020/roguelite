#!/usr/bin/env python3
"""Procedural sound effects for Theme B (the helpdesk theme), v0.11.

Mark, 15 Dec 2026: "geluidseffecten per enemy". Every enemy type gets three sounds:

  <id>-tell.ogg   the wind-up before an attack: the cue to read the room and dodge
  <id>-hit.ogg    it takes a shot: short and dry, in the type's own timbre
  <id>-death.ogg  it is freed: the possessing AI is pushed out (a glitchy dissolve into static,
                  then a soft falling tone of relief). Never gore, never a body sound.

plus two generic ones: block.ogg (a player shot stopped by a shield) and player-hurt.ogg.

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
SFX_VERSION = "v0.15h"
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
# folded down under HIT_MAX_HZ, a slower attack, and 1-3 dB less level (not the shot tells). The rare
# sounds (the plain tells, the powers) keep v0.13's colour. --check guards it (frequent_key(),
# harsh_db(), high_share_pct()).
FREQUENT_SOFTEN_HZ = {"hit": 1700.0, "death": 2000.0, "block": 1700.0, "hurt": 1700.0, "lash": 2200.0, "shot": 2000.0}
HIT_MAX_HZ = 520.0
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


def saw(freq, d, harmonics=24):
    """Band-limited saw: harmonics only below Nyquist."""
    ph = phase(freq, d)
    f = np.broadcast_to(np.asarray(freq, dtype=float), ph.shape)
    out = np.zeros_like(ph)
    for k in range(1, harmonics + 1):
        mask = (f * k) < SR * 0.45
        out += mask * np.sin(k * ph) / k
    return out * 0.6


def square(freq, d, hardness=4.0):
    return np.tanh(hardness * sine(freq, d)) / np.tanh(hardness)


def tri(freq, d):
    return 2 / np.pi * np.arcsin(sine(freq, d))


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


def bell(freq, d, ratios=(1.0, 2.76, 5.4, 8.93), decays=(0.6, 0.3, 0.15, 0.08), amps=(1.0, 0.5, 0.3, 0.2)):
    out = np.zeros(n_of(d))
    for r, dc, a in zip(ratios, decays, amps):
        if freq * r < SR * 0.45:
            out += a * sine(freq * r, d) * exp_env(d, dc * d / 0.6 if d < 0.6 else dc)
    return out


def formant(x, f1, f2, q=6.0):
    return svf(x, f1, q) + 0.6 * svf(x, f2, q)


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


def soft(x, drive=1.0):
    return np.tanh(drive * x) / np.tanh(drive)


# ---------------------------------------------------------------- timbres
# timbre(f0, d, rng): a short sound in a type's own colour; the hit is one, the death dissolves one.
def t_buzz(f0, d, rng):
    x = square(glide(f0, f0 * 1.25, d), d, 3)
    return formant(x, glide(500, 900, d), 1400, 4) * exp_env(d, d * 0.5, 0.004)


def t_chirp(f0, d, rng):
    return sine(glide(f0, f0 * 1.9, d, 0.6), d) * exp_env(d, d * 0.45)


def t_bell(f0, d, rng):
    return bell(f0, d) + 0.3 * noise(rng, d) * exp_env(d, 0.004)


def t_ping(f0, d, rng):
    return (sine(f0, d) + 0.25 * sine(f0 * 2.01, d)) * exp_env(d, d * 0.4)


def t_tick(f0, d, rng):
    click = svf(noise(rng, d), f0, 8) * exp_env(d, 0.006)
    return click * 3 + 0.4 * sine(f0 * 0.5, d) * exp_env(d, 0.02)


def t_motor(f0, d, rng):
    # v0.13 (Mark: "The printer enemy sounds are too annoying"): a rounded hum (triangle and a
    # soft fifth, low-passed at 700 Hz, shallow wobble) instead of v0.12's buzzing saw at 1.8 kHz.
    am = 0.85 + 0.15 * sine(f0 * 0.31, d)
    x = tri(glide(f0, f0 * 1.08, d), d) + 0.35 * sine(glide(f0, f0 * 1.08, d) * 1.5, d)
    return onepole_lp(x, 700) * am * adsr(d, 0.03, 0.05, 0.8, d * 0.4) * 1.3


def t_keys(f0, d, rng):
    # v0.13 (Mark: "... or it's the senior programmer"): a soft typing patter, the clicks an
    # octave lower and wider apart, low-passed; v0.12's was a bright rattle every 18-30 ms.
    out = silence(d)
    k = 0.0
    while k < d - 0.01:
        c = svf(noise(rng, 0.015), f0 * 0.5 * rng.uniform(0.85, 1.2), 3) * exp_env(0.015, 0.004)
        place(out, onepole_lp(c, 2200), k, 1.6)
        k += rng.uniform(0.04, 0.06)
    return out


def t_ring(f0, d, rng):
    gate = (sine(20.0, d) > 0).astype(float)
    x = sine(f0, d) * gate + sine(f0 * 1.2, d) * (1 - gate)
    return onepole_lp(square(f0, d, 2) * 0.2 + x, 4000) * exp_env(d, d * 0.7, 0.003)


def t_wood(f0, d, rng):
    knock = svf(noise(rng, d), f0, 10) * exp_env(d, 0.018) * 4
    return knock + 0.6 * sine(glide(f0 * 0.3, f0 * 0.2, d), d) * exp_env(d, 0.03)


def t_thud(f0, d, rng):
    body = sine(glide(f0 * 2.2, f0, d, 0.3), d) * exp_env(d, d * 0.35)
    return body + 0.5 * onepole_lp(noise(rng, d), 900) * exp_env(d, 0.015)


def t_shutter(f0, d, rng):
    out = silence(d)
    for at in (0.0, min(0.045, d * 0.45)):
        c = hp(noise(rng, 0.03), f0) * exp_env(0.03, 0.006)
        place(out, c, at, 1.4)
    return out + 0.2 * sine(f0 * 0.5, d) * exp_env(d, 0.01)


def t_pop(f0, d, rng):
    return sine(glide(f0 * 0.6, f0 * 1.6, d, 0.4), d) * exp_env(d, d * 0.3, 0.001)


def t_squawk(f0, d, rng):
    wob = f0 * (1 + 0.04 * sine(7.0, d))
    x = soft(saw(wob, d, 12) * 3, 2.5)
    return svf(x, 1300, 2.5) * exp_env(d, d * 0.6, 0.004) * 2


def t_zap(f0, d, rng):
    hum = square(f0, d, 6) * 0.4
    crack = hp(noise(rng, d), 2500) * (rng.uniform(0, 1, n_of(d)) > 0.85)
    return (hum + crack + 0.6 * sine(glide(f0 * 20, f0 * 4, d), d) * exp_env(d, 0.03)) * exp_env(d, d * 0.5)


def t_brass(f0, d, rng):
    x = saw(f0, d, 20) + 0.7 * saw(f0 * 1.5, d, 20) + 0.5 * saw(f0 * 2.0, d, 20)
    return svf(x, glide(400, 2600, d, 0.3), 1.2, "lp") * adsr(d, 0.01, 0.05, 0.7, d * 0.3)


def t_blip(f0, d, rng):
    return sine(f0, d) * adsr(d, 0.002, 0.02, 0.6, d * 0.5)


def t_whoosh(f0, d, rng):
    return svf(noise(rng, d), glide(f0, f0 * 4, d, 0.7), 2.0) * np.sin(np.pi * tt(d) / d) * 2.5


def t_metal(f0, d, rng):
    return bell(f0, d, ratios=(1.0, 1.59, 2.14, 3.9), decays=(0.25, 0.15, 0.12, 0.05)) + 0.5 * noise(rng, d) * exp_env(d, 0.003)


def t_puff(f0, d, rng):
    return onepole_lp(svf(noise(rng, d), f0, 0.8), f0 * 1.5) * np.sin(np.pi * tt(d) / d) ** 2 * 3


def t_stamp(f0, d, rng):
    return t_thud(f0, d, rng) + 0.7 * hp(noise(rng, d), 1500) * exp_env(d, 0.01)


def t_paper(f0, d, rng):
    gr = (rng.uniform(0, 1, n_of(d)) > 0.6).astype(float)
    return svf(noise(rng, d) * gr, f0, 1.5) * exp_env(d, d * 0.5, 0.01) * 2


def t_drone(f0, d, rng):
    x = saw(f0, d, 16) + saw(f0 * 1.007, d, 16)
    return formant(x, glide(700, 350, d), 1100, 5) * adsr(d, 0.02, 0.05, 0.8, d * 0.3)


def t_arp(f0, d, rng):
    out = silence(d)
    steps = (1, 1.26, 1.5, 2.0, 2.52, 3.0)
    n = max(2, int(d / 0.05))
    for i in range(n):
        s = square(f0 * steps[i % len(steps)] * (2 if i >= len(steps) else 1), 0.05, 2) * exp_env(0.05, 0.03)
        place(out, s, i * d / n, 0.8)
    return out


def t_grind(f0, d, rng):
    # v0.13: the big printer's grind without the hard 23 Hz gate and the drive (softer chug).
    x = soft(saw(f0 * (1 + 0.05 * noise(rng, d)), d, 8) * 1.5, 1.5)
    am = 0.7 + 0.3 * np.clip(sine(11.0, d) * 2, -1, 1)
    return onepole_lp(x * am, 900) * adsr(d, 0.02, 0.05, 0.8, d * 0.3)


def t_gong(f0, d, rng):
    return bell(f0, d, ratios=(1.0, 1.48, 2.1, 2.9, 4.1), decays=(1.2, 0.8, 0.5, 0.3, 0.2), amps=(1, 0.7, 0.5, 0.35, 0.2)) \
        * np.clip(tt(d) / 0.03, 0, 1)


def t_coins(f0, d, rng):
    out = silence(d)
    k = 0.0
    while k < d - 0.03:
        place(out, bell(f0 * rng.uniform(0.9, 1.4), 0.05, decays=(0.04, 0.02, 0.01, 0.01)), k, 0.6)
        k += rng.uniform(0.012, 0.03)
    return out


def t_servo(f0, d, rng):
    f = glide(f0, f0 * 1.6, d, 0.8) * (1 + 0.01 * sine(31, d))
    return (0.6 * square(f, d, 1.5) + 0.4 * saw(f0 * 0.25, d, 10)) * adsr(d, 0.02, 0.05, 0.8, d * 0.3)


def t_choir(f0, d, rng):
    x = sum(saw(f0 * r, d, 14) for r in (1.0, 1.006, 0.994, 1.5, 1.497))
    return formant(x, glide(600, 400, d), 1000, 6) * adsr(d, 0.06, 0.1, 0.8, d * 0.3) * 0.6


def t_sonar(f0, d, rng):
    return sine(f0, d) * exp_env(d, d * 0.35, 0.002) + 0.3 * sine(f0 * 0.25, d) * exp_env(d, d * 0.6)


def t_jingle(f0, d, rng):
    out = silence(d)
    notes = (1.0, 1.26, 1.5, 2.0)
    for i, r in enumerate(notes):
        sl = d / len(notes)
        flat = 1.0 - 0.06 * max(0, i - 1)          # the cheer goes flat
        place(out, tri(f0 * r * flat, sl) * exp_env(sl, sl * 0.6), i * sl, 0.9)
    return out


# ---------------------------------------------------------------- tells (the cues)
def seq(parts, d):
    """parts: list of (time, array, gain)."""
    out = silence(d)
    for at, x, g in parts:
        place(out, x, at, g)
    return out


def tell_klant(rng):
    d = 0.4
    return seq([(0.0, t_buzz(170, 0.1, rng), 1.0), (0.14, t_buzz(190, 0.24, rng), 1.2)], d)


def tell_stagiair(rng):
    d = 0.28
    return seq([(i * 0.08, t_chirp(1300 + 250 * i, 0.07, rng), 1.0) for i in range(3)], d)


def tell_postbode(rng):
    d = 0.42
    return seq([(0.0, bell(2350, 0.2), 0.9), (0.11, bell(2350, 0.3), 1.0)], d)


def tell_projectmanager(rng):
    d = 0.42
    return seq([(0.0, t_ping(880, 0.2, rng), 1.0), (0.16, t_ping(1320, 0.26, rng), 1.0)], d)


def tell_scrum_master(rng):
    d = 0.5
    parts = [(i * 0.055, t_tick(3200, 0.02, rng), 0.8) for i in range(5)]
    parts.append((0.3, bell(1760, 0.2, decays=(0.3, 0.15, 0.08, 0.05)), 1.0))
    return seq(parts, d)


def tell_printer(rng):
    d = 0.45
    x = t_motor(85, d, rng) * np.clip(tt(d) / 0.3, 0, 1)
    # v0.13: two soft paper-feed ticks (three bright ones before)
    parts = [(0.0, x, 1.0)] + [(0.14 + i * 0.14, onepole_lp(t_tick(900, 0.02, rng), 1500), 0.35) for i in range(2)]
    return seq(parts, d)


def tell_programmeur(rng):
    d = 0.36
    return seq([(0.0, t_keys(2600, 0.26, rng), 1.0), (0.28, t_wood(900, 0.06, rng), 1.2)], d)


def tell_developer(rng):
    d = 0.45
    return seq([(i * 0.06, t_ping(f, 0.3, rng), 0.7) for i, f in enumerate((523, 659, 784))], d)


def tell_recruiter(rng):
    d = 0.46
    return seq([(0.0, t_ring(1000, 0.18, rng), 1.0), (0.24, t_ring(1000, 0.2, rng), 1.0)], d)


def tell_jurist(rng):
    d = 0.42
    return seq([(at, t_wood(620, 0.08, rng), 1.0) for at in (0.0, 0.18, 0.3)], d)


def tell_moderator(rng):
    d = 0.46
    low = square(110, 0.4, 2) * adsr(0.4, 0.08, 0.05, 0.8, 0.1)
    return seq([(0.0, t_thud(55, 0.25, rng), 1.4), (0.05, onepole_lp(low, 700), 0.6)], d)


def tell_influencer(rng):
    d = 0.42
    whine = sine(glide(1800, 5200, 0.3, 0.8), 0.3) * np.clip(tt(0.3) / 0.3, 0, 1) * 0.5
    return seq([(0.0, whine, 1.0), (0.3, t_shutter(3000, 0.1, rng), 1.0)], d)


def tell_engagementboer(rng):
    d = 0.3
    return seq([(0.0, t_pop(700, 0.08, rng), 1.0), (0.11, t_pop(1050, 0.1, rng), 1.0)], d)


def tell_ambassadeur(rng):
    d = 0.42
    return seq([(0.0, t_squawk(330, 0.38, rng), 1.0), (0.0, sine(2900, 0.38) * exp_env(0.38, 0.15) * 0.12, 1.0)], d)


def tell_ringlamp(rng):
    d = 0.45
    hum = t_zap(100, 0.34, rng) * np.clip(tt(0.34) / 0.34, 0, 1)
    zap = (hp(noise(rng, 0.09), 1800) + sine(glide(2400, 300, 0.09), 0.09)) * exp_env(0.09, 0.03)
    return seq([(0.0, hum, 1.0), (0.34, zap, 1.2)], d)


def tell_marketeer(rng):
    d = 0.42
    return seq([(0.0, t_brass(233, 0.1, rng), 0.9), (0.13, t_brass(349, 0.27, rng), 1.0)], d)


def tell_melding(rng):
    d = 0.26
    return seq([(i * 0.07, t_blip(2093, 0.04, rng), 1.0) for i in range(3)], d)


def tell_consultant(rng):
    d = 0.45
    clack = svf(noise(rng, 0.03), 1200, 4) * exp_env(0.03, 0.008) * 3
    ching = bell(3100, 0.35, ratios=(1.0, 1.34, 2.01, 2.7), decays=(0.3, 0.25, 0.12, 0.08))
    return seq([(0.0, clack, 1.0), (0.04, clack, 0.8), (0.09, ching, 1.0), (0.09, t_coins(2400, 0.15, rng), 0.4)], d)


def tell_accountmanager(rng):
    d = 0.36
    return seq([(0.0, t_whoosh(500, 0.3, rng), 1.0), (0.29, t_wood(1800, 0.05, rng), 1.0)], d)


def tell_loodgieter(rng):
    d = 0.42
    return seq([(0.0, t_metal(310, 0.2, rng), 1.0), (0.17, t_metal(260, 0.25, rng), 1.0)], d)


def tell_zwam(rng):
    d = 0.36
    return seq([(0.0, t_puff(1100, 0.14, rng), 1.0), (0.16, t_puff(1500, 0.18, rng), 1.1)], d)


# Bosses: deeper, longer, their own motif.
def tell_boss_manager(rng):
    d = 0.7
    parts = [(0.0, t_stamp(60, 0.25, rng), 1.2), (0.28, t_stamp(55, 0.3, rng), 1.3),
             (0.3, t_brass(87, 0.38, rng), 0.6)]
    return seq(parts, d)


def tell_boss_hr(rng):
    d = 0.7
    return seq([(0.0, t_paper(2500, 0.35, rng), 1.0), (0.3, t_brass(110, 0.18, rng), 0.7),
                (0.48, t_brass(98, 0.22, rng), 0.8)], d)


def tell_boss_kater(rng):
    d = 0.78
    return t_drone(glide(98, 70, d), d, rng)


def tell_boss_ambitie(rng):
    d = 0.6
    return t_arp(220, d, rng)


def tell_boss_klant(rng):
    d = 0.66
    return seq([(at, bell(1900, 0.3, decays=(0.25, 0.12, 0.08, 0.05)), 1.0) for at in (0.0, 0.12, 0.24, 0.36)], d)


def tell_boss_printer(rng):
    d = 0.72
    return seq([(0.0, t_grind(55, 0.6, rng), 1.0), (0.55, t_stamp(45, 0.16, rng), 1.0)], d)


def tell_boss_ceo(rng):
    d = 0.8
    return t_gong(73, d, rng)


def tell_boss_cfo(rng):
    d = 0.66
    return seq([(0.0, t_coins(1800, 0.6, rng), 1.0), (0.0, t_thud(50, 0.3, rng), 0.8)], d)


def tell_boss_cto(rng):
    d = 0.7
    return t_servo(140, d, rng)


def tell_boss_cthulhu(rng):
    d = 0.8
    return t_choir(55, d, rng) + 0.3 * onepole_lp(noise(rng, d), 200) * adsr(d, 0.1, 0.1, 0.7, 0.2)


def tell_great_meeting(rng):
    d = 0.8
    drone = t_drone(65, d, rng) * 0.6
    return seq([(0.0, drone, 1.0)] + [(i * 0.2, t_tick(2200, 0.02, rng), 0.8) for i in range(4)], d)


def tell_great_deepsea(rng):
    d = 0.8
    return seq([(0.0, t_sonar(1250, 0.5, rng), 1.0), (0.3, t_sonar(1250, 0.45, rng), 0.35),
                (0.0, onepole_lp(noise(rng, d), 120) * adsr(d, 0.1, 0.1, 0.8, 0.2), 0.6)], d)


def tell_dagon(rng):
    # v0.13 Dagon: a low conch horn from the deep, two notes falling, with rising bubbles.
    d = 0.47
    parts = [(0.0, t_brass(98, 0.2, rng), 1.0), (0.18, t_brass(82, 0.27, rng), 1.0)]
    for i in range(4):
        parts.append((0.06 + i * 0.09, sine(glide(500 + 120 * i, 900 + 150 * i, 0.05), 0.05) * exp_env(0.05, 0.02), 0.35))
    return seq(parts, d)


def tell_great_deadline(rng):
    d = 0.76
    parts, at, gap = [], 0.0, 0.17
    while at < d - 0.05:
        parts.append((at, t_tick(2600, 0.03, rng), 0.9))
        at += gap
        gap = max(gap * 0.72, 0.035)
    parts.append((0.0, square(55, d, 2) * adsr(d, 0.05, 0.05, 0.6, 0.15) * 0.4, 1.0))
    return seq(parts, d)


def tell_boss_purpose(rng):
    d = 0.66
    return t_jingle(523, d, rng)


def tell_boss_picket(rng):
    """v0.14 The Picket Line: two drum beats and a megaphone call on the third."""
    d = 0.72
    return seq([(0.0, t_thud(70, 0.2, rng), 1.0), (0.18, t_thud(70, 0.2, rng), 0.9),
                (0.34, t_squawk(300, 0.36, rng), 0.8)], d)


# ---------------------------------------------------------------- v0.12 a tell per move
# Mark, 15 Dec 2026: "we don't want red hints. You want the player to have to learn." The tell of
# a move is the type's own tell (its voice) with the move's shape on top, so the ear learns both
# who and what: a dash revs up and whooshes, a slam drops in pitch over a rumble, an aimed shot
# ends in a soft breath drawn in (v0.15c; two dry cocking clicks before), a ring warbles and sweeps up, a summon rings two rising notes, a
# rally whistles a rising triad, a bounce boings, and a boss's phase change is its voice slowed
# under a long swell.
def resample(x, ratio):
    """Plays x `ratio` times as fast (pitch up for ratio > 1)."""
    n = max(int(len(x) / ratio), 1)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def move_shape(kind, base, f0, boss, rng):
    d0 = len(base) / SR
    if kind == "dash":
        b = resample(base, 1.25)
        db = len(b) / SR
        sw_d = 0.22
        sweep = svf(noise(rng, sw_d), 900, 3) * np.clip(tt(sw_d) / sw_d, 0, 1) ** 2
        rev = saw(glide(f0 * 0.5 if f0 < 400 else 110, 330, sw_d, 0.7), sw_d, 10) * np.clip(tt(sw_d) / sw_d, 0, 1) * 0.35
        return seq([(0.0, b, 1.0), (db * 0.6, sweep * 1.4 + rev, 1.0)], db * 0.6 + sw_d + 0.02)
    if kind == "slam":
        b = resample(base, 0.8)
        db = len(b) / SR
        d = db + 0.16
        rumble = sine(glide(70, 48, d, 1.0), d) * np.clip(tt(d) / d, 0, 1) ** 1.5 * 0.9
        thump = onepole_lp(noise(rng, 0.12), 300) * exp_env(0.12, 0.03) * 2.0
        return seq([(0.0, b, 1.0), (0.0, rumble, 1.0), (d - 0.12, thump, 1.0)], d)
    if kind == "shot":
        # v0.15c (Mark, 18 Dec 2026: "The clicking on enemies shooting must drop. It's
        # annoying."): no more cocking clicks after the voice. The aimed shot now ends in a soft
        # breath drawn in (low-passed air, its cutoff rising 350 -> 1100 Hz, no transient) and a
        # low round "pff" as it lets go: still its own shape, but nothing above ~1.5 kHz.
        dd = 0.13
        air = onepole_lp(onepole_lp(noise(rng, dd), 1100), 1100)
        air = svf(air, glide(350, 1100, dd, 0.8), 1.2, "lp") * np.sin(np.pi * tt(dd) / dd) ** 2 * 1.6
        pf_d = 0.07
        pff = sine(glide(240, 150, pf_d, 0.8), pf_d) * np.sin(np.pi * tt(pf_d) / pf_d) * 0.5
        at = max(d0 * 0.75, d0 - dd)
        return seq([(0.0, base, 1.0), (at, air, 1.0), (at + dd - 0.02, pff, 1.0)], at + dd + pf_d)
    if kind == "ring":
        trem = 0.65 + 0.35 * np.sin(2 * np.pi * 17 * tt(d0))
        sw_d = 0.18
        sweep = sine(glide(400, 1600, sw_d, 1.2), sw_d) * np.sin(np.pi * tt(sw_d) / sw_d) * 0.6
        return seq([(0.0, base * trem, 1.0), (d0 * 0.7, sweep, 1.0)], d0 * 0.7 + sw_d + 0.02)
    if kind == "summon":
        f = min(max(f0, 330), 1200)
        n1 = tri(f * 1.5, 0.1) * exp_env(0.1, 0.05)
        n2 = tri(f * 2.0, 0.14) * exp_env(0.14, 0.07)
        return seq([(0.0, base, 1.0), (d0 * 0.6, n1, 0.9), (d0 * 0.6 + 0.09, n2, 0.9)], d0 * 0.6 + 0.25)
    if kind == "rally":
        parts = [(0.0, base, 1.0)]
        for i, r in enumerate((1.0, 1.26, 1.5)):
            parts.append((d0 * 0.5 + i * 0.07, sine(1320 * r, 0.08) * exp_env(0.08, 0.05), 0.7))
        return seq(parts, d0 * 0.5 + 0.26)
    if kind == "bounce":
        bd = 0.24
        f = glide(520, 180, bd, 0.6) * (1 + 0.08 * np.sin(2 * np.pi * 28 * tt(bd)))
        boing = sine(f, bd) * exp_env(bd, 0.12)
        return seq([(0.0, base, 1.0), (d0 * 0.55, boing, 1.0)], d0 * 0.55 + bd + 0.02)
    if kind == "phase":
        b = resample(base, 0.62)
        db = min(len(b) / SR, 0.9)
        b = b[:n_of(db)]
        d = db + 0.15
        swell = (saw(55, d, 12) + saw(55.7, d, 12)) * np.clip(tt(d) / d, 0, 1) ** 2 * 0.3
        return seq([(0.0, b, 1.0), (0.0, onepole_lp(swell, 900), 1.0)], d)
    raise ValueError(kind)


def move_for(eid, kind, rng):
    timbre, f0, boss = VOICES[eid]
    base = norm(tell_for(eid, rng))
    return move_shape(kind, base, f0, boss, rng)


def swing_sfx(rng):
    """v0.13 the melee swing: a short soft swish, low-passed, no impact."""
    d = 0.16
    sw = svf(noise(rng, d), glide(1800, 600, d, 0.7), 2.0) * np.sin(np.pi * tt(d) / d) ** 2
    return onepole_lp(sw, 2500)


def beam_sfx(rng):
    """v0.13 the beam: a projector fan spinning up and a warm hum that swells and fades."""
    d = 0.7
    hum = (sine(glide(110, 220, d, 0.4), d) + 0.4 * sine(glide(220, 440, d, 0.4), d)) * adsr(d, 0.08, 0.1, 0.8, 0.25)
    air = onepole_lp(noise(rng, d), 900) * adsr(d, 0.15, 0.1, 0.6, 0.3) * 0.5
    return hum + air


def senior_sfx(rng):
    """v0.14 the Super Senior transformation: static crackling up the carpet into a rising power
    chord and a bright burst (our own synthesis, no sampled or modelled sound)."""
    d = 0.85
    crackle = hp(noise(rng, 0.5), 2500) * (rng.uniform(0, 1, n_of(0.5)) > 0.85) * np.clip(tt(0.5) / 0.5, 0, 1) * 0.8
    rise = (saw(glide(110, 330, 0.55, 0.5), 0.55, 8) + 0.6 * saw(glide(165, 495, 0.55, 0.5), 0.55, 8)) * adsr(0.55, 0.3, 0.1, 0.8, 0.15) * 0.35
    burst = bell(880, 0.35, decays=(0.3, 0.15, 0.08, 0.05)) * 0.7 + onepole_lp(noise(rng, 0.35), 3000) * exp_env(0.35, 0.06) * 0.5
    return seq([(0.0, crackle, 1.0), (0.0, svf(rise, 1400, 1.2), 1.0), (0.48, burst, 1.0)], d)


def release_sfx(rng):
    """v0.13 the release: a paper-knife drawn from its sleeve (a bright rising scrape) and a ring."""
    d = 0.5
    scrape = svf(noise(rng, 0.22), glide(900, 3000, 0.22, 0.6), 4.0) * np.clip(tt(0.22) / 0.22, 0, 1)
    ring = bell(1320, 0.3, decays=(0.25, 0.12, 0.06, 0.04)) * 0.6
    return seq([(0.0, scrape, 1.0), (0.2, ring, 1.0)], d)


def lash_sfx(rng):
    """The tentacle arm: a wet-free rubbery whip, a fast falling swish and a soft snap."""
    d = 0.2
    swish = svf(noise(rng, 0.14), glide(3200, 700, 0.14, 0.8), 2.5) * np.sin(np.pi * tt(0.14) / 0.14) ** 1.5
    snap = svf(noise(rng, 0.03), 1100, 3) * exp_env(0.03, 0.008, 0.002) * 2  # v0.15h: lower, less ringing
    return seq([(0.0, swish, 1.0), (0.13, snap, 1.0)], d)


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


# id -> (timbre, f0 for hit/death, is_boss)
VOICES = {
    "de_klant": (t_buzz, 180, False),
    "de_stagiair": (t_chirp, 1500, False),
    "de_postbode": (t_bell, 2350, False),
    "de_projectmanager": (t_ping, 1000, False),
    "de_scrum_master": (t_tick, 2800, False),
    "de_printer": (t_motor, 90, False),
    "de_programmeur": (t_keys, 2400, False),
    "de_developer": (t_ping, 620, False),
    "de_recruiter": (t_ring, 1000, False),
    "de_jurist": (t_wood, 620, False),
    "de_moderator": (t_thud, 60, False),
    "de_influencer": (t_shutter, 3000, False),
    "de_engagementboer": (t_pop, 800, False),
    "de_ambassadeur": (t_squawk, 330, False),
    "de_ringlamp": (t_zap, 100, False),
    "de_marketeer": (t_brass, 262, False),
    "de_melding": (t_blip, 2093, False),
    "de_consultant": (t_bell, 3100, False),
    "de_accountmanager": (t_whoosh, 700, False),
    "de_loodgieter": (t_metal, 300, False),
    "de_zwam": (t_puff, 1200, False),
    "de_dagon": (t_brass, 110, False),
    "boss_manager": (t_stamp, 55, True),
    "boss_hr": (t_paper, 2200, True),
    "boss_kater": (t_drone, 82, True),
    "boss_ambitie": (t_arp, 260, True),
    "boss_klant": (t_bell, 1900, True),
    "boss_printer": (t_grind, 55, True),
    "boss_ceo": (t_gong, 73, True),
    "boss_cfo": (t_coins, 1800, True),
    "boss_cto": (t_servo, 140, True),
    "boss_cthulhu": (t_choir, 55, True),
    "great_meeting": (t_tick, 2200, True),
    "great_deepsea": (t_sonar, 1250, True),
    "great_deadline": (t_tick, 2600, True),
    "boss_purpose": (t_jingle, 523, True),
    "boss_picket": (t_thud, 70, True),
}
STYLE = {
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
    "de_zwam": "soft dry spore puffs",
    "de_dagon": "a low conch horn and rising bubbles (v0.13)",
    "boss_manager": "memo stamps and low brass", "boss_hr": "form shuffle and a stern two-note",
    "boss_kater": "tired falling synth drone", "boss_ambitie": "rising square arpeggio",
    "boss_klant": "service-bell dings, insistent", "boss_printer": "big paper-jam grind and stamp",
    "boss_ceo": "low gong swell", "boss_cfo": "coin cascade over a thud", "boss_cto": "servo whine over a drone",
    "boss_cthulhu": "deep detuned choir pad", "great_meeting": "clock ticks over an endless drone",
    "great_deepsea": "sonar ping with echo and rumble", "great_deadline": "accelerating ticks",
    "boss_purpose": "cheery jingle that goes flat",
    "boss_picket": "two drum beats and a megaphone call (v0.14)",
}


def tell_for(eid, rng):
    return globals()["tell_" + eid.replace("de_", "", 1) if eid.startswith("de_") else "tell_" + eid](rng)


def hit_for(eid, rng):
    """v0.15h: the type's timbre, its pitch folded down by octaves under HIT_MAX_HZ (a hit is a
    knock, not a ping), a 6 ms attack, and a soft low thump on the front where v0.11-v0.15c had a
    bright noise tick (the brightest thing in a fight, dozens of times a minute)."""
    timbre, f0, boss = VOICES[eid]
    d = 0.12 if boss else 0.09
    while f0 > HIT_MAX_HZ:
        f0 /= 2
    x = timbre(f0, d, rng) * exp_env(d, d * 0.35, 0.006)
    x = x / (np.max(np.abs(x)) + 1e-9) + 0.35 * onepole_lp(noise(rng, d), 700) * exp_env(d, 0.008, 0.003)
    return x


def death_for(eid, rng):
    """The possessing AI pushed out: the type's timbre stutters, crushes and drops into static,
    then a soft falling tone of relief."""
    timbre, f0, boss = VOICES[eid]
    d = 0.8 if boss else 0.5
    base_d = d * 0.55
    base = timbre(f0, base_d, rng)
    base = base / (np.max(np.abs(base)) + 1e-9)
    # stutter: grains of 15-30 ms, some repeated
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
    # sample-and-hold decimation growing over the sound, coarser amplitude steps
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
    # static that fades out
    sd = d * 0.7
    # gated first, then band-limited (agy's review of #98: a gate after the filter spread it out again)
    stat = onepole_lp(hp(noise(rng, sd) * (rng.uniform(0, 1, n_of(sd)) > 0.5), 600), 2400) * exp_env(sd, sd * 0.35, 0.01)
    place(y, stat, 0.03, 0.35)
    # relief: a soft falling tone (a fifth down)
    rf = f0 if f0 > 200 else f0 * 6
    rf = min(rf, 900)
    rd = d * 0.5
    relief = sine(glide(rf, rf * 0.667, rd, 0.7), rd) * np.sin(np.pi * tt(rd) / rd) ** 1.5
    place(y, relief, d * 0.45, 0.35)
    return y


def block_sfx(rng):
    d = 0.12
    # v0.15h: the clank an octave lower and shorter, under a fuller thud (it was a bright ping).
    clank = bell(410, d, ratios=(1.0, 1.7, 2.6), decays=(0.035, 0.02, 0.012), amps=(1, 0.5, 0.2))
    thud = onepole_lp(noise(rng, d), 600) * exp_env(d, 0.014, 0.003)
    return clank * 0.45 + thud * 1.3


def hurt_sfx(rng):
    d = 0.22
    x = square(glide(520, 210, d, 0.5), d, 2.5) * exp_env(d, 0.08, 0.004)
    return onepole_lp(x, 1800) + 0.25 * onepole_lp(crush(noise(rng, d), 3), 1500) * exp_env(d, 0.02, 0.003)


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
    if fk:
        x = onepole_lp(onepole_lp(x, FREQUENT_SOFTEN_HZ[fk]), FREQUENT_SOFTEN_HZ[fk])
        # A voice that is bright by nature (a flash whine, a till's ring) gets the same low-pass
        # again until it sits under the check's bright limit, with a margin (at most three times).
        for _ in range(3):
            if high_share_pct(x) <= 0.75 * HIGH_SHARE_MAX_PCT and harsh_db(x) <= HARSH_MAX_DB - 1.5:
                break
            x = onepole_lp(onepole_lp(x, FREQUENT_SOFTEN_HZ[fk]), FREQUENT_SOFTEN_HZ[fk])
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
        boss = VOICES[eid][2]
        out.append((f"{eid}-tell", "tell", boss, eid, lambda r, e=eid: tell_for(e, r)))
        out.append((f"{eid}-hit", "hit", boss, eid, lambda r, e=eid: hit_for(e, r)))
        out.append((f"{eid}-death", "death", boss, eid, lambda r, e=eid: death_for(e, r)))
    for en in enemies:
        eid = en["id"]
        for k in tell_kinds(en):
            out.append((f"{eid}-tell-{k}", "move", VOICES[eid][2], eid, lambda r, e=eid, kk=k: move_for(e, kk, r)))
    out.append(("block", "block", False, None, block_sfx))
    out.append(("lash", "lash", False, None, lash_sfx))
    out.append(("swing", "lash", False, None, swing_sfx))
    out.append(("beam", "power", False, None, beam_sfx))
    out.append(("release", "power", False, None, release_sfx))
    out.append(("senior", "power", False, None, senior_sfx))
    out.append(("player-hurt", "hurt", False, None, hurt_sfx))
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


def hf_level_db(x):
    """The loudest 3 ms of the band above ~1.8 kHz (dBFS): where a click lives."""
    h = hp(hp(x, 1800), 1800)
    w = n_of(0.003)
    return 20 * np.log10(np.max(np.convolve(np.abs(h), np.ones(w) / w, "same")) + 1e-12)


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
        if frequent_key(name, kind):
            hd, hs = harsh_db(x), high_share_pct(x)
            if hd > HARSH_MAX_DB:
                problems.append(f"harsh: high band {hd:.1f} dB against its level (max {HARSH_MAX_DB})")
            if hs > HIGH_SHARE_MAX_PCT:
                problems.append(f"bright: {hs:.1f} % of the energy above 2.5 kHz (max {HIGH_SHARE_MAX_PCT})")
        st = short_term_db(x)
        rows.append((name, f"{dur:5.3f} s  peak {tp:5.1f}  level {st:6.1f}  {len(raw) / 1024:5.1f} KB" + ("  " + "; ".join(problems) if problems else "")))
        ok = ok and not problems
    if total > TOTAL_LIMIT:
        ok = False
        rows.append(("TOTAL", f"{total} bytes > {TOTAL_LIMIT}"))
    return ok, rows, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="enemy ids (or block, player-hurt) to render")
    ap.add_argument("--check", action="store_true", help="render nothing, only check the files")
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
                STYLE.get(eid, {"block": "shield block: dull plastic and metal clank", "lash": "tentacle lash: a falling swish and a soft snap",
                                "swing": "melee swing: a soft swish (v0.13)", "beam": "the beam: a projector spinning up, a warm hum (v0.13)",
                                "release": "the release: a paper-knife drawn and a ring (v0.13)"}.get(name, "player hurt: short falling buzz")),
                seed=seed_for(name), sample_rate=SR, sha256=hashlib.sha256(raw).hexdigest())
        prov = dict(
            _doc="v0.11-v0.13 sound effects of Theme B: tell, hit and death per enemy type, a tell per move "
                 "(v0.12: <id>-tell-<kind>), plus block, player-hurt and lash. Synthesised by the generator from oscillators, noise, envelopes and "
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
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
