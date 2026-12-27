#!/usr/bin/env python3
"""Procedural music renderer for Theme B (the helpdesk theme).

Every sound in the output is synthesised in this file from oscillators, noise and
envelopes. There are no samples, no downloaded sounds and no borrowed melodies.
Each track has a fixed seed, so a re-render gives the same music.

    uv run --quiet --with numpy --with soundfile python tools/music/render.py
    uv run --quiet --with numpy --with soundfile python tools/music/render.py --only server boss
    uv run --quiet --with numpy --with soundfile python tools/music/render.py --check

Loops are built circularly: every event, reverb and delay is written modulo the loop
length, so tails that run past the end land on the start and the loop is seamless.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
BARS = 16
RENDER_DATE = "2026-12-27"  # bump when the music changes
MUSIC_VERSION = "v0.17"      # v0.17: the Hold Queue's loop in four stems (lore Q3); v0.15o: the boss engine under the floors (drive()); v0.15g: one loudness, a leveller per loop (Mark, 19 and 21 Dec 2026)
REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "themes" / "b_helpdesk" / "audio" / "music"
GENERATOR = "tools/music/render.py"
TRUE_PEAK_DB = -3.0          # ceiling for every file (4x oversampled estimate)
KB_PER_SECOND = 10.8         # Vorbis budget per second of loop (about 86 kbit/s)
STEM_KB_PER_SECOND = 8.5     # v0.17: a stem's (about 68 kbit/s), so the four stems leave the music budget room
MAX_FILE_KB = 500            # and never more than this per file (v0.15e: the slower loops run up to 53 s)
MAX_VORBIS_LEVEL = 0.9       # libsndfile's Vorbis encoder can crash (SIGSEGV) at levels near 1.0
TOTAL_LIMIT = 9_500_000      # all files together (v0.15e: 20 loops and the stinger; v0.9 had 7 MB for 18)
# v0.15g (Mark, 19 Dec 2026: "Muziek beter, maar het volume wisselt soms"): one loudness for every
# loop, the boss loops and the calm ones included, measured as a reference meter does (exact
# K-weighting), and a slow leveller inside each loop (level()). The checks hold every loop to
# TARGET_LUFS +- LUFS_TOL and its short-term spread (3 s windows, 5th to 95th percentile) to
# MAX_ST_SPAN.
TARGET_LUFS = -18.0
LUFS_TOL = 0.5
MAX_ST_SPAN = 5.0
LEVEL_KNEE = 0.5
LEVEL_RATIO = 4.0
LEVEL_BOOST = 8.0
LEVEL_CUT = 6.0
LEVEL_PASSES = 3

# The run's identity: our own four-note hold-music figure, written for this game.
# (semitones above the tonic, start in beats, length in beats)
MOTIF = ((0, 0.0, 0.75), (7, 0.75, 0.25), (5, 1.0, 0.5), (10, 1.5, 1.0))

# ---------------------------------------------------------------- pitch helpers
_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """'A1', 'C#3', 'Bb2' -> Hz (A4 = 440)."""
    if not isinstance(name, str):
        return float(name)
    pc, i = _PC[name[0]], 1
    while name[i] in "#b":
        pc += 1 if name[i] == "#" else -1
        i += 1
    midi = 12 * (int(name[i:]) + 1) + pc
    return 440.0 * 2 ** ((midi - 69) / 12)


def semi(f, s):
    return f * 2 ** (s / 12)


def motif_notes(tonic, beat_scale=1.0):
    return [(semi(tonic, iv), s * beat_scale, d * beat_scale) for iv, s, d in MOTIF]


# ---------------------------------------------------------------- filters (FFT, zero phase)
def _resp(f, lp=None, hp=None, order=2, peaks=()):
    fz = np.maximum(f, 1e-3)
    h = np.ones_like(fz)
    if lp:
        h /= np.sqrt(1.0 + (fz / lp) ** (2 * order))
    if hp:
        h /= np.sqrt(1.0 + (hp / fz) ** (2 * order))
    for f0, gdb, q in peaks:
        g = 10 ** (gdb / 20)
        h *= 1.0 + (g - 1.0) / (1.0 + (q * (fz / f0 - f0 / fz)) ** 2)
    return h


def fast_len(n):
    """Smallest 2^a 3^b 5^c 7^d >= n (FFTs of prime lengths are slow)."""
    best = 1 << int(np.ceil(np.log2(n)))
    p7 = 1
    while p7 < best:
        p5 = p7
        while p5 < best:
            p3 = p5
            while p3 < best:
                v = p3 << max(0, int(np.ceil(np.log2(n / p3))))
                best = min(best, v)
                p3 *= 3
            p5 *= 5
        p7 *= 7
    return best


def circ_op(x, op, pad=SR):
    """Apply a spectral operation op(X, f, nf) to one period of a loop, as if it repeated forever.

    The period is padded on both sides with its own wrap-around and transformed at a fast
    FFT length, so responses shorter than `pad` are exact."""
    N = x.shape[0]
    P = min(pad, N)
    xp = np.concatenate([x[-P:], x, x[:P]])
    nf = fast_len(len(xp))
    X = np.fft.rfft(xp, nf, axis=0)
    y = np.fft.irfft(op(X, np.fft.rfftfreq(nf, 1 / SR), nf), nf, axis=0)
    return y[P:P + N]


def filt(x, lp=None, hp=None, order=2, peaks=(), circular=False):
    """Magnitude-only (zero-phase) filter. circular=True treats x as one period of a loop."""
    x = np.asarray(x, dtype=np.float64)

    def op(X, f, nf):
        h = _resp(f, lp, hp, order, peaks)
        return X * (h[:, None] if X.ndim == 2 else h)

    if circular:
        return circ_op(x, op)
    n = x.shape[0]
    nf = fast_len(n + 8192)
    return np.fft.irfft(op(np.fft.rfft(x, nf, axis=0), np.fft.rfftfreq(nf, 1 / SR), nf), nf, axis=0)[:n]


def svf(x, cutoff, q):
    """Resonant low-pass (trapezoidal state-variable filter), vectorised across voices.

    x and cutoff are (voices, samples); the Python loop runs over the samples of one
    short note while every voice is processed at once."""
    n, L = x.shape
    g = np.tan(np.pi * np.clip(cutoff, 20.0, 0.45 * SR) / SR)
    k = 1.0 / np.broadcast_to(np.asarray(q, dtype=float), (n, 1))
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    a1 = np.ascontiguousarray(np.broadcast_to(a1, (n, L)).T)
    a2 = np.ascontiguousarray(np.broadcast_to(a2, (n, L)).T)
    a3 = np.ascontiguousarray(np.broadcast_to(a3, (n, L)).T)
    xs = np.ascontiguousarray(x.T)
    out = np.empty_like(xs)
    ic1 = np.zeros(n)
    ic2 = np.zeros(n)
    for i in range(L):
        v3 = xs[i] - ic2
        v1 = a1[i] * ic1 + a2[i] * v3
        v2 = ic2 + a2[i] * ic1 + a3[i] * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        out[i] = v2
    return out.T


# ---------------------------------------------------------------- oscillators and envelopes
def phase(f, n=None):
    """Phase in cycles, starting at 0. f is a scalar (give n) or an array (..., L)."""
    if np.ndim(f) == 0:
        return np.arange(n) * (f / SR)
    c = np.cumsum(f, axis=-1) / SR
    return c - c[..., :1]


def _blep(t, dt):
    a = t / dt
    b = (t - 1.0) / dt
    return np.where(t < dt, 2 * a - a * a - 1.0, 0.0) + np.where(t > 1.0 - dt, b * b + 2 * b + 1.0, 0.0)


def saw(ph, dt):
    """Band-limited (PolyBLEP) sawtooth."""
    dt = np.maximum(dt, 1e-7)
    t = ph % 1.0
    return 2.0 * t - 1.0 - _blep(t, dt)


def square(ph, dt):
    """Band-limited square from two PolyBLEP saws."""
    return saw(ph, dt) - saw(ph + 0.5, dt)


def sine(ph):
    return np.sin(2 * np.pi * ph)


def adsr(t, a, d, s, r, gate):
    a = max(a, 1e-4)

    def on(x):
        return np.where(x < a, x / a, s + (1 - s) * np.exp(-np.maximum(x - a, 0) / d))

    return np.where(t < gate, on(t), on(gate) * np.exp(-np.maximum(t - gate, 0) / r))


def fade(x, fin=0.0, fout=0.005):
    x = np.array(x, dtype=np.float64)
    n = x.shape[0]
    for secs, head in ((fin, True), (fout, False)):
        k = min(n, int(secs * SR))
        if k <= 0:
            continue
        r = np.linspace(0.0, 1.0, k, endpoint=False) if head else np.linspace(1.0, 0.0, k)
        r = r if x.ndim == 1 else r[:, None]
        if head:
            x[:k] *= r
        else:
            x[n - k:] *= r
    return x


def norm(x):
    p = np.max(np.abs(x))
    return x / p if p > 0 else x


def _cadd(buf, pos, sig):
    """Add sig into buf at pos, wrapping around the end (circular loop buffer)."""
    n = buf.shape[0]
    sig = sig[:n]
    p = int(pos) % n
    first = min(len(sig), n - p)
    buf[p:p + first] += sig[:first]
    if len(sig) > first:
        buf[:len(sig) - first] += sig[first:]


# ---------------------------------------------------------------- drums
def kick(rng, f0=150.0, f1=48.0, ptau=0.03, atau=0.2, hold=0.02, length=0.5, click=0.2, drive=1.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / ptau)
    body = sine(phase(f)) * np.exp(-np.maximum(t - hold, 0) / atau)  # starts at sin(0) = 0
    if click > 0:
        c = filt(rng.standard_normal(n) * np.exp(-t / 0.004), hp=1000, lp=4500)
        body = body + click * norm(fade(c, fin=0.001, fout=0.0))
    if drive > 1:
        body = np.tanh(drive * body) / np.tanh(drive)
    return fade(body, fout=0.03)


HAT_RATIOS = np.array([1.0, 1.471, 1.703, 1.962, 2.558, 3.177])


def hat(rng, decay=0.035, base=330.0, metal=0.5, hp=6000, lp=9500, length=None):
    n = int((length or max(0.08, decay * 7)) * SR)
    t = np.arange(n) / SR
    m = sum(square(phase(base * r, n) + rng.random(), base * r / SR) for r in HAT_RATIOS) / len(HAT_RATIOS)
    x = filt(metal * m + (1 - metal) * rng.standard_normal(n), hp=hp, lp=lp)
    x *= np.exp(-t / decay) * np.minimum(t / 0.0007, 1)
    return fade(norm(x), fout=0.004)


def brush(rng, length=0.14, att=0.014, decay=0.05):
    n = int(length * SR)
    t = np.arange(n) / SR
    x = filt(rng.standard_normal(n), hp=2200, lp=6500)
    x *= np.minimum(t / att, 1) ** 2 * np.exp(-np.maximum(t - att, 0) / decay)
    return fade(norm(x), fout=0.01)


def clap(rng, tail=0.12, lo=900, hi=2600):
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for dt in (0.0, 0.008, 0.017):
        tt = t - dt
        env += np.where(tt >= 0, np.exp(-np.maximum(tt, 0) / 0.005), 0)
    env += np.where(t >= 0.026, 0.7 * np.exp(-np.maximum(t - 0.026, 0) / tail), 0)
    x = filt(rng.standard_normal(n), hp=lo, lp=hi) * env
    return fade(norm(x), fin=0.0005, fout=0.02)


def snare(rng, tone=185.0, decay=0.11):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = tone * (1 + 0.5 * np.exp(-t / 0.008))
    body = sine(phase(f)) * np.exp(-t / 0.05)
    nz = filt(rng.standard_normal(n), hp=1200, lp=6500) * np.exp(-t / decay)
    return fade(norm(0.7 * body + norm(nz)), fin=0.0005, fout=0.02)


def relay_click(rng, ping=3100.0):
    """A small relay closing: two tight ticks, a tiny metallic ping, a soft thump."""
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for dt, a in ((0.0, 1.0), (0.007, 0.6)):
        tt = np.maximum(t - dt, 0)
        on = t >= dt
        tick = filt(rng.standard_normal(n), hp=2000, lp=7000) * np.exp(-tt / 0.0008)
        x += on * a * (0.6 * norm(tick) + 0.35 * np.sin(2 * np.pi * ping * tt) * np.exp(-tt / 0.004)
                       + 0.4 * np.sin(2 * np.pi * 160 * tt) * np.exp(-tt / 0.006))
    return fade(norm(x), fin=0.0003, fout=0.005)


# ---------------------------------------------------------------- office textures
def printer_clunk(rng, big=False):
    """Paper-feed clunk: a short low thud, a cardboard-ish body, a small latch click."""
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    thud = sine(phase(70 + 30 * np.exp(-t / 0.02))) * np.exp(-t / (0.045 if big else 0.03))
    body = filt(rng.standard_normal(n), hp=250, lp=900) * np.exp(-t / 0.022)
    latch = filt(rng.standard_normal(n), hp=1800, lp=5000) * np.exp(-np.maximum(t - 0.012, 0) / 0.002) * (t >= 0.012)
    x = 0.9 * thud + 0.6 * norm(body) + 0.25 * norm(latch)
    return fade(norm(x), fin=0.0008, fout=0.01)


def stepper_whine(rng, dur, f0, f1, step_rate=180.0):
    """Stepper motor: a gliding buzzy tone chopped by the motor steps."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    x = 0.6 * square(phase(f), f / SR) + 0.4 * saw(phase(f * 0.5), f * 0.5 / SR)
    steps = 0.65 + 0.35 * np.tanh(4 * np.sin(2 * np.pi * step_rate * t))
    x = filt(x * steps, hp=300, lp=2500)
    env = np.minimum(t / 0.006, 1) * np.minimum((dur - t) / 0.02, 1)
    return fade(norm(x) * np.clip(env, 0, 1), fout=0.003)


def warble(f_a, f_b, dur, rate=17.0):
    """A short synthetic two-tone warble (a desk phone, but nobody's actual phone)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    sel = 0.5 + 0.5 * np.tanh(6 * np.sin(2 * np.pi * rate * t))
    ph = phase(f_b + (f_a - f_b) * sel)
    x = sine(ph) + 0.25 * sine(2 * ph) + 0.08 * sine(3 * ph)
    env = np.clip(np.minimum(t / 0.004, (dur - t) / 0.03), 0, 1)
    return fade(filt(x, lp=3500) * env, fout=0.002)


def key_tick(rng):
    """One keyboard key: a click on the way down, a softer one on the way up."""
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    up = 0.012 + 0.01 * rng.random()
    x = filt(rng.standard_normal(n), hp=1800, lp=5500) * np.exp(-t / 0.003)
    x += 0.6 * filt(rng.standard_normal(n), hp=400, lp=1200) * np.exp(-t / 0.007)
    x += 0.35 * filt(rng.standard_normal(n), hp=1500, lp=5000) * np.exp(-np.maximum(t - up, 0) / 0.002) * (t >= up)
    return fade(norm(x), fin=0.0003, fout=0.005)


def bleep(f, dur=0.06):
    n = int((dur + 0.03) * SR)
    t = np.arange(n) / SR
    x = sine(phase(f, n)) + 0.15 * sine(phase(2 * f, n))
    env = np.minimum(t / 0.002, 1) * np.where(t < dur, 1.0, np.exp(-np.maximum(t - dur, 0) / 0.008))
    return fade(x * env, fout=0.004)


def gurgle(rng, dur, density=22.0):
    """Coffee machine: random rising bubbles over a low, wobbling water noise."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    count = rng.poisson(density * dur)
    for p in np.sort(rng.integers(0, max(1, n - int(0.06 * SR)), count)):
        ln = int((0.02 + 0.03 * rng.random()) * SR)
        tt = np.arange(ln) / SR
        f0 = 260 + 260 * rng.random()
        b = sine(phase(f0 * (1 + 0.7 * tt / tt[-1]))) * np.exp(-tt / 0.012) * np.minimum(tt / 0.002, 1)
        x[p:p + ln] += (0.4 + 0.6 * rng.random()) * b
    water = filt(rng.standard_normal(n), hp=150, lp=600)
    wob = 0.5 + 0.5 * np.sin(2 * np.pi * (3.1 * t + rng.random())) * np.sin(2 * np.pi * (0.7 * t + rng.random()))
    x += 0.5 * norm(water) * wob
    env = np.clip(np.minimum(t / 0.4, (dur - t) / 0.6), 0, 1)
    return fade(norm(x) * env, fout=0.02)


def hiss(rng, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = filt(rng.standard_normal(n), hp=1800, lp=6000)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return fade(norm(x) * env, fout=0.02)


def riser(rng, dur, f_from=500.0, f_to=5000.0, bands=9):
    """Noise sweeping upwards: band-passed layers cross-faded along a rising centre."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    logc = np.log(f_from) + (np.log(f_to) - np.log(f_from)) * (t / dur)
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    for fc in np.geomspace(f_from, f_to, bands):
        w = np.exp(-0.5 * ((logc - np.log(fc)) / 0.35) ** 2)
        out += filt(noise, hp=fc / 1.4, lp=fc * 1.4) * w
    return fade(norm(out) * (t / dur) ** 2, fin=0.01, fout=0.006)


# ---------------------------------------------------------------- tonal voices
def synth(events, length, *, wave="saw", detune=(0.0,), sub=0.0, amp=(0.002, 0.2, 0.6, 0.05),
          fenv=(0.001, 0.15, 0.0, 0.1), cutoff=400.0, env_oct=3.0, q=0.9, drive=1.0, post_drive=0.0,
          glide=0.025, rng=None, chunk=48):
    """Subtractive voice (PolyBLEP oscillators into a resonant low-pass), rendered for a list of
    events at once. Each event: dict(f=[Hz,...], gate=s, vel=, cut=mult, acc=mult, q=, frm=Hz)."""
    out = []
    for c0 in range(0, len(events), chunk):
        out.append(_synth_chunk(events[c0:c0 + chunk], length, wave, detune, sub, amp, fenv, cutoff,
                                env_oct, q, drive, post_drive, glide, rng))
    return np.concatenate(out, 0)


def _synth_chunk(events, length, wave, detune, sub, amp, fenv, cutoff, env_oct, q, drive, post_drive, glide, rng):
    n = len(events)
    L = int(length * SR)
    t = (np.arange(L) / SR)[None, :]
    m = max(len(e["f"]) for e in events)
    frm = np.array([e.get("frm") or 0.0 for e in events])[:, None]
    osc = np.zeros((n, L))
    for j in range(m):
        fj = np.array([e["f"][j] if j < len(e["f"]) else 0.0 for e in events])[:, None]
        on = (fj > 0).astype(float)
        fj = np.where(fj > 0, fj, 100.0)
        ratio = np.where(frm > 0, np.log2(np.where(frm > 0, frm, 1.0) / fj), 0.0)
        f = fj * 2 ** (ratio * np.exp(-t / max(glide, 1e-4)))
        for dc in detune:
            fd = f * 2 ** (dc / 1200)
            ph = phase(fd) + (rng.random((n, 1)) if rng is not None else 0.0)
            o = saw(ph, fd / SR) if wave == "saw" else square(ph, fd / SR) * 0.5
            osc += on * o
        if sub and j == 0:
            osc += sub * sine(phase(f * 0.5))
    osc /= np.sqrt(m * len(detune))
    if drive != 1.0:
        osc = np.tanh(drive * osc) / np.tanh(drive)
    gate = np.array([e["gate"] for e in events])[:, None]
    vel = np.array([e.get("vel", 1.0) for e in events])[:, None]
    cutm = np.array([e.get("cut", 1.0) for e in events])[:, None]
    acc = np.array([e.get("acc", 1.0) for e in events])[:, None]
    qq = np.array([e.get("q", q) for e in events])[:, None]
    fe = adsr(t, fenv[0], fenv[1], fenv[2], fenv[3], gate)
    y = svf(osc, cutoff * cutm * 2 ** (env_oct * acc * fe), qq)
    if post_drive:
        y = np.tanh(post_drive * y / np.sqrt(qq)) / post_drive
    y *= adsr(t, amp[0], amp[1], amp[2], amp[3], gate) * vel
    k = int(0.005 * SR)
    y[:, -k:] *= np.linspace(1, 0, k)
    return y


def pad(rng, freqs, dur, rel=1.5, att=1.0, detune=(-11, -4, 4, 11), cut=(700, 2200)):
    """Stereo saw pad: detuned voices, filter that opens and closes over the note."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    m = 0.5 - 0.5 * np.cos(2 * np.pi * np.minimum(t / (dur + rel), 1))
    for ch in range(2):
        acc = np.zeros(n)
        for f in freqs:
            for dc in detune:
                fd = f * 2 ** ((dc + (2.5 if ch else -2.5) * rng.random()) / 1200)
                acc += saw(phase(fd, n) + rng.random(), fd / SR)
        out[:, ch] = filt(acc, lp=cut[0]) * (1 - m) + filt(acc, lp=cut[1]) * m
    env = adsr(t, att, 1.0, 1.0, rel / 4.6, dur)
    return fade(norm(out * env[:, None]), fout=0.03)


def epiano(rng, freqs, dur, vel=1.0, rel=0.5):
    """Two-operator FM electric piano with a little tine, slightly detuned per channel."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    env = np.minimum(t / 0.003, 1) * np.exp(-t / 1.6) * np.exp(-np.maximum(t - dur, 0) / (rel / 4.6))
    idx = 1.5 * vel * np.exp(-t / 0.35) + 0.25
    for ch, cents in ((0, -0.9), (1, 0.9)):
        for f in freqs:
            fc = f * 2 ** (cents / 1200)
            ph = phase(fc, n) + rng.random()
            car = np.sin(2 * np.pi * ph + idx * sine(ph))
            tine = 0.06 * vel * sine(phase(fc * 7.0, n)) * np.exp(-t / 0.015)
            out[:, ch] += (car + tine) * env
    return fade(filt(out, lp=4000), fout=0.01)


def voice_line(notes, beat_s, *, tinny=True, detune=0.0, wow=0.0, bend=0.0, glide=0.012, lead=False, tail=0.35,
               whistle=False, rng=None):
    """A monophonic line with one continuous phase: notes = [(Hz, start_beats, len_beats)].

    tinny: square-ish tone squeezed into an intercom band; lead: brighter saw lead; whistle: a
    pure tone with a little breath (give rng). detune/wow (cents) and bend (semitones down per
    note) warp it further."""
    total = max(s + d for _, s, d in notes) * beat_s + tail
    n = int(total * SR)
    t = np.arange(n) / SR
    logf = np.full(n, np.log2(notes[0][0]))
    amp = np.zeros(n)
    for f, s, d in notes:
        i0 = int(s * beat_s * SR)
        seg = t[i0:] - t[i0]
        dd = d * beat_s
        logf[i0:] = np.log2(f) - (bend / 12) * np.clip(seg / dd, 0, 1) ** 1.5
        on = np.minimum(seg / 0.006, 1) * (0.75 + 0.25 * np.exp(-seg / 0.08))
        amp[i0:] += np.where(seg < dd, on, (0.75 + 0.25 * np.exp(-dd / 0.08)) * np.exp(-np.maximum(seg - dd, 0) / 0.035))
    g = max(1, int(glide * SR))
    cs = np.concatenate([[0.0], np.cumsum(np.concatenate([np.full(g, logf[0]), logf]))])
    logf = (cs[g:g + n] - cs[:n]) / g  # linear portamento
    f = 2 ** logf * 2 ** (wow / 1200 * np.sin(2 * np.pi * 0.9 * t))
    dets = (0.0, detune, -detune) if detune else (0.0,)
    osc = np.zeros(n)
    for dc in dets:
        fd = f * 2 ** (dc / 1200)
        ph = phase(fd)
        osc += (0.55 * saw(ph, fd / SR) + 0.45 * square(ph, fd / SR) * 0.5) if not lead else saw(ph, fd / SR)
    osc /= len(dets)
    if whistle:
        ph = phase(f * 2 ** (6 / 1200 * np.sin(2 * np.pi * 5.2 * t)))
        breath = filt(rng.standard_normal(n), hp=1500, lp=6000)
        osc = filt(sine(ph) + 0.04 * sine(2 * ph) + 0.06 * norm(breath), hp=400, lp=7000)
    elif tinny:
        osc = filt(np.tanh(1.8 * osc), hp=550, lp=2800, peaks=((1250, 4.0, 1.5),))
    else:
        osc = filt(osc, hp=150, lp=2600 if lead else 3500)
    return fade(osc * amp, fin=0.002, fout=0.01)


def eerie(rng, f0, f1, dur):
    """A slow, bent sine-ish tone with growing vibrato."""
    n = int((dur + 1.0) * SR)
    t = np.arange(n) / SR
    s = np.clip((t - 0.3 * dur) / (0.6 * dur), 0, 1)
    s = s * s * (3 - 2 * s)
    vib = (4 + 14 * np.clip(t / dur, 0, 1)) / 1200 * np.sin(2 * np.pi * 4.6 * t + rng.random() * 6)
    f = f0 * (f1 / f0) ** s * 2 ** vib
    ph = phase(f)
    x = sine(ph) + 0.25 * (2 * np.abs(2 * (ph % 1.0) - 1) - 1)
    env = np.minimum(t / 0.35, 1) * np.where(t < dur, 1.0, np.exp(-np.maximum(t - dur, 0) / 0.2))
    return fade(x * env, fout=0.02)




# ---------------------------------------------------------------- v0.9 voices and textures
# Vowel formants (Hz) for the wordless voices: textbook averages, not anybody's recorded voice.
VOWELS = {"a": (730, 1090, 2440), "e": (530, 1840, 2480), "i": (300, 2200, 2950),
          "o": (570, 840, 2410), "u": (440, 1020, 2240)}


def vowel(x, v, lp=3200.0, gain=16.0, q=5.0):
    """Shape a buzzy source into a vowel: three formant peaks over a band-limited body."""
    f1, f2, f3 = VOWELS[str(v)]
    return filt(x, hp=120, lp=lp, peaks=((f1, gain, q), (f2, gain - 4, q), (f3, gain - 8, q)))


def fm_bell(rng, f, dur, ratio=3.5, index=2.0, decay=1.0, idecay=None):
    """Two-operator FM bell, mallet or music box: the modulator's index dies away faster than the
    tone, so the strike is bright and the tail pure. Stereo by a small detune."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    idx = index * np.exp(-t / (idecay or decay * 0.3))
    env = np.minimum(t / 0.0015, 1) * np.exp(-t / decay)
    out = np.zeros((n, 2))
    for ch, cents in ((0, -1.5), (1, 1.5)):
        fc = f * 2 ** (cents / 1200)
        out[:, ch] = np.sin(2 * np.pi * (phase(fc, n) + rng.random()) + idx * sine(phase(fc * ratio, n)))
    return fade(out * env[:, None], fout=0.01)


def subnote(f, dur, att=0.01, rel=0.15):
    """A plain sine sub note."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    env = np.minimum(t / att, 1) * np.where(t < dur, 1.0, np.exp(-np.maximum(t - dur, 0) / (rel / 4.6)))
    return fade(sine(phase(f, n)) * env, fout=0.005)


def chatter(rng, dur, pitch=140.0, muffle=1100.0):
    """Colleagues talking behind a partition: a buzzy tone and breath through a new vowel every
    syllable, muffled. No words and no recorded voices."""
    n = int(dur * SR)
    out = np.zeros(n)
    pos = int(0.02 * SR)
    while pos < n - int(0.1 * SR):
        ln = min(int(rng.uniform(0.08, 0.2) * SR), n - pos)
        t = np.arange(ln) / SR
        f = pitch * (1 + 0.12 * rng.standard_normal()) * (1 - 0.1 * t / (ln / SR))
        src = 0.7 * saw(phase(f), f / SR) + 0.3 * rng.standard_normal(ln)
        seg = vowel(src, rng.choice(list("aeiou")))
        out[pos:pos + ln] += norm(seg) * np.sin(np.pi * t / (ln / SR)) ** 1.5 * (0.6 + 0.4 * rng.random())
        pos += ln + int(rng.uniform(0.01, 0.1) * SR) + (int(0.3 * SR) if rng.random() < 0.15 else 0)
    t = np.arange(n) / SR
    env = np.clip(np.minimum(t / 0.05, (dur - t) / 0.1), 0, 1)
    return fade(norm(filt(out, hp=150, lp=muffle)) * env, fout=0.02)


def squeak(rng, dur=0.22, f0=950.0, f1=1350.0):
    """An office chair (or a marker on a whiteboard): a gliding tone with a stick-slip rasp."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** np.sin(np.pi * 0.5 * t / dur) * (1 + 0.015 * np.sin(2 * np.pi * 31 * t))
    ph = phase(f)
    x = sine(ph) + 0.35 * sine(2 * ph) + 0.12 * sine(3 * ph)
    slip = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 42 * t + 6 * rng.random()))
    env = np.clip(np.minimum(t / 0.02, (dur - t) / 0.05), 0, 1)
    return fade(filt(x * slip, hp=500, lp=4500) * env, fout=0.005)


def stapler(rng):
    """Press, then the staple goes through: a click, a small metallic chunk and a thump."""
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    press = filt(rng.standard_normal(n), hp=1500, lp=6000) * np.exp(-t / 0.0015)
    t2, on = np.maximum(t - 0.018, 0), t >= 0.018
    chunk = on * (np.sin(2 * np.pi * 2300 * t2) + 0.6 * np.sin(2 * np.pi * 3650 * t2)) * np.exp(-t2 / 0.012)
    thump = on * np.sin(2 * np.pi * 130 * t2) * np.exp(-t2 / 0.02)
    return fade(norm(0.5 * norm(press) + 0.4 * chunk + 0.6 * thump), fin=0.0003, fout=0.01)


def shutter(rng):
    """A camera shutter: two clicks a moment apart and a tiny winder."""
    n = int(0.2 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for dt, a in ((0.0, 1.0), (0.055, 0.7)):
        tt = np.maximum(t - dt, 0)
        x += (t >= dt) * a * filt(rng.standard_normal(n), hp=2500, lp=8000) * np.exp(-tt / 0.003)
    w = stepper_whine(rng, 0.07, 1800, 2300, step_rate=300)
    p = int(0.09 * SR)
    x[p:p + len(w)] += 0.25 * w[:n - p]
    return fade(norm(x), fin=0.0002, fout=0.01)


def woodblock(rng, f=1600.0, decay=0.018, thud=0.0):
    """A wooden knock (a clock's tick, a rim, the gavel when f is low and thud is up)."""
    n = int(max(0.08, decay * 8) * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / decay) + 0.5 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / (decay * 0.5))
    x += 0.3 * filt(rng.standard_normal(n), hp=f * 0.8, lp=min(f * 4, 9000)) * np.exp(-t / 0.002)
    if thud:
        x += thud * np.sin(2 * np.pi * f * 0.25 * t) * np.exp(-t / (decay * 2))
    return fade(norm(x), fin=0.0002, fout=0.005)


def swish(rng, dur, f_from=7000.0, f_to=900.0, bands=8):
    """A slide changing on the big screen: a band of noise sweeping past."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    logc = np.log(f_from) + (np.log(f_to) - np.log(f_from)) * (t / dur)
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    for fc in np.geomspace(min(f_from, f_to), max(f_from, f_to), bands):
        out += filt(noise, hp=fc / 1.4, lp=fc * 1.4) * np.exp(-0.5 * ((logc - np.log(fc)) / 0.35) ** 2)
    return fade(norm(out) * np.sin(np.pi * t / dur) ** 2, fout=0.005)


def keytone(fa, fb, dur=0.085):
    """A keypad beep: two sines of our own choosing (not a telephone standard's pairs)."""
    n = int((dur + 0.01) * SR)
    t = np.arange(n) / SR
    env = np.clip(np.minimum(t / 0.003, (dur - t) / 0.004), 0, 1)
    return fade(0.5 * (sine(phase(fa, n)) + sine(phase(fb, n))) * env, fout=0.002)


def sweep_bleep(f0, f1, dur=0.07):
    """A short chirp gliding from f0 to f1 (data going up)."""
    n = int((dur + 0.02) * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** np.clip(t / dur, 0, 1)
    env = np.minimum(t / 0.002, 1) * np.where(t < dur, 1.0, np.exp(-np.maximum(t - dur, 0) / 0.006))
    ph = phase(f)
    return fade((sine(ph) + 0.2 * sine(2 * ph)) * env, fout=0.003)




def ringback(dur=0.9):
    """A soft ring-back burst: two close sines that beat against each other."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.clip(np.minimum(t / 0.01, (dur - t) / 0.02), 0, 1)
    return fade(0.5 * (sine(phase(400.0, n)) + sine(phase(450.0, n))) * env, fout=0.003)




def gong(rng, f, dur=8.0):
    """An inharmonic metal plate: partials that swell in one after the other and beat slowly."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for ratio, a, dec in ((1.0, 1.0, 3.5), (1.47, 0.7, 2.8), (2.09, 0.55, 2.2), (2.56, 0.45, 1.8),
                          (3.24, 0.35, 1.4), (4.13, 0.25, 1.0), (5.4, 0.15, 0.7)):
        bloom = 1 - np.exp(-t / (0.05 + 0.12 * ratio))
        for ch in (0, 1):
            fr = f * ratio * 2 ** (rng.uniform(-6, 6) / 1200)
            out[:, ch] += a * np.sin(2 * np.pi * (phase(fr, n) + rng.random())) * np.exp(-t / dec) * bloom
    return fade(norm(out * np.minimum(t / 0.004, 1)[:, None]), fout=0.2)


def doppler(rng, f, dur, drop=5.0):
    """Something passing by in the dark: a tone that falls as it crosses from left to right."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = t / dur
    fr = f * 2 ** (-(drop / 12) * np.tanh(6 * (s - 0.5)) / 2)
    ph = phase(fr)
    x = filt(sine(ph) + 0.3 * saw(ph, fr / SR) + 0.15 * rng.standard_normal(n), lp=3000, hp=120)
    x *= np.exp(-((s - 0.5) / 0.22) ** 2)
    a = (np.clip(-0.8 + 1.6 * s, -1, 1) + 1) * np.pi / 4
    return fade(norm(np.stack([x * np.cos(a), x * np.sin(a)], 1)), fin=0.01, fout=0.01)


# ---------------------------------------------------------------- v0.10 voices (Mark, 14 Dec 2026)
# "Dark, cinematic, and orchestral-rock-influenced soundscapes, blending horror atmosphere with
# intense boss music and somber ambient textures": a bowed-string section, a brass section,
# distorted guitars, a choir, big drums and impacts, and dark ambient beds. Like everything else
# in this file they are built from oscillators, noise, envelopes and filters only.

def pulse(ph, dt, pw=0.5):
    """Band-limited pulse of width pw, from two PolyBLEP saws."""
    return 0.5 * (saw(ph, dt) - saw(ph + pw, dt))


def wander(rng, n, rate=0.8):
    """Slow random wander (about unit size): control noise eased from point to point."""
    m = max(4, int(n / SR * rate) + 4)
    pts = rng.standard_normal(m)
    x = np.linspace(0, m - 3, n)
    i = x.astype(int)
    w = 0.5 - 0.5 * np.cos(np.pi * (x - i))
    return pts[i] * (1 - w) + pts[i + 1] * w


def notes(s):
    """'A2 C3 E3' -> [Hz, ...]."""
    return [hz(x) for x in s.split()]


def _env(t, dur, att, rel, kind="sustain", decay=0.2):
    """Note envelope. sustain: eased attack, hold, release; swell: grows to the end of the note;
    decay: fast attack, exponential decay (spiccato, pizzicato, stabs)."""
    a = max(att, 1e-4)
    s = np.clip(t / a, 0, 1)
    rise = 0.5 - 0.5 * np.cos(np.pi * s)
    if kind == "decay":
        on = np.minimum(t / a, 1) * np.exp(-np.maximum(t - a, 0) / decay)
    elif kind == "swell":
        on = rise * (0.12 + 0.88 * np.clip(t / max(dur, 1e-3), 0, 1) ** 2)
    else:
        on = rise
    k = min(len(t) - 1, int(dur * SR))
    return np.where(t < dur, on, on[k] * np.exp(-np.maximum(t - dur, 0) / max(rel / 4.6, 1e-3)))


def _spread(sig_list, width):
    """Pan a list of mono players across the stereo field (equal power) and sum."""
    n = len(sig_list)
    out = np.zeros((len(sig_list[0]), 2))
    for p, s in enumerate(sig_list):
        a = (width * (2 * p / (n - 1) - 1 if n > 1 else 0.0) + 1) * np.pi / 4
        out[:, 0] += s * np.cos(a)
        out[:, 1] += s * np.sin(a)
    return out


# A wooden body: resonances near 280, 540 and 1100 Hz and a dip near 2.9 kHz (textbook-style
# averages for a bowed instrument's body, not a measurement of any instrument).
STRING_BODY = ((280, 5.0, 1.8), (540, 3.0, 2.0), (1100, 3.5, 2.2), (2900, -4.0, 1.2))


def strings(rng, freqs, dur, *, att=0.35, rel=0.8, players=5, spread=8.0, vib=10.0, bright=1.0, trem=0.0,
            kind="legato", decay=0.12, width=0.7, bow=0.05):
    """A bowed-string section. Per note a few players, each a band-limited saw with its own
    tuning, slow drift and delayed vibrato, plus bow noise; a wooden-body filter; the tone opens
    with the bow pressure (the envelope). kind: legato (slow bow), swell (crescendo), spiccato
    (short bounced bow), pizz (plucked). trem > 0 adds a fast bowed tremolo."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    short = kind in ("spiccato", "pizz")
    if short:
        env = _env(t, dur, 0.004 if kind == "spiccato" else 0.0015, rel, "decay", decay)
    else:
        env = _env(t, dur, att, rel, "swell" if kind == "swell" else "sustain")
    vd = 0.0 if short else vib * np.clip((t - 0.25) / 0.6, 0, 1)
    sigs = []
    for f in freqs:
        for p in range(players):
            cents = rng.uniform(-spread, spread) + (0.0 if short else 3.0 * wander(rng, n, 0.6))
            if not short:
                cents = cents + vd * np.sin(2 * np.pi * rng.uniform(4.8, 5.9) * t + 6.3 * rng.random())
            fp = f * 2 ** (cents / 1200) * np.ones(n)
            o = saw(phase(fp) + rng.random(), fp / SR)
            if trem:
                o = o * (1 - trem * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(11, 15) * t + 6.3 * rng.random())))
            sigs.append(o)
    x = _spread(sigs, width) / np.sqrt(len(sigs))
    if kind == "pizz":
        x += 0.3 * filt(rng.standard_normal(n), hp=900, lp=5000)[:, None] * np.exp(-t / 0.004)[:, None]
    elif bow:
        nz = filt(rng.standard_normal(n), hp=min(max(freqs) * 2, 6000), lp=7500)
        x += bow * (nz * (1 + 0.5 * wander(rng, n, 9.0)))[:, None]
    hp = max(35.0, 0.6 * min(freqs))
    dark = filt(x, hp=hp, lp=700 * bright + 2 * min(freqs), peaks=STRING_BODY)
    lit = filt(x, hp=hp, lp=5200 * bright, peaks=STRING_BODY)
    e = np.exp(-t / 0.07) if kind == "pizz" else env ** 0.8
    y = (dark * (1 - e)[:, None] + lit * e[:, None]) * env[:, None]
    return fade(norm(y), fout=0.02)


def brass(rng, freqs, dur, *, att=0.06, rel=0.3, kind="sustain", decay=0.2, players=3, spread=6.0,
          bright=1.0, drive=1.6, low=False, width=0.5, vib=4.0):
    """A brass section: per note a few players, saws with a little pulse, a lip scoop into the
    pitch, a soft drive, and a brightness that follows the envelope (a loud note is a bright
    note), through horn-like (or, low=True, trombone-like) resonances. kind: sustain, swell
    (crescendo) or stab (short accent)."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    if kind == "stab":
        env = _env(t, dur, 0.008, rel, "decay", decay)
    else:
        env = _env(t, dur, att, rel, "swell" if kind == "swell" else "sustain")
    vd = vib * np.clip((t - 0.35) / 0.5, 0, 1)
    sigs = []
    for f in freqs:
        for p in range(players):
            cents = (rng.uniform(-spread, spread) + 2.0 * wander(rng, n, 0.7) - 35.0 * np.exp(-t / 0.035)
                     + vd * np.sin(2 * np.pi * rng.uniform(4.6, 5.4) * t + 6.3 * rng.random()))
            fp = f * 2 ** (cents / 1200)
            ph = phase(fp) + rng.random()
            sigs.append(0.75 * saw(ph, fp / SR) + 0.5 * pulse(ph, fp / SR, 0.3))
    x = _spread(sigs, width) / np.sqrt(len(sigs))
    x = np.tanh(drive * x) / np.tanh(drive)
    peaks = ((320, 5.0, 1.3), (850, 3.0, 1.5)) if low else ((520, 4.0, 1.4), (1250, 4.0, 1.6), (2600, 1.5, 1.5))
    sc = 0.55 if low else 1.0
    f0 = min(freqs)
    bands = [filt(x, hp=max(30.0, 0.5 * f0), lp=c * bright * sc + 1.5 * f0, peaks=peaks) for c in (350, 1300, 4200)]
    e = np.clip(env, 0, 1)
    y = (bands[0] * ((1 - e) ** 2)[:, None] + bands[1] * (2 * e * (1 - e))[:, None] + bands[2] * (e ** 2)[:, None])
    return fade(norm(y * env[:, None]), fout=0.02)


def guitar(rng, root, dur, *, chord=(0, 7, 12), mute=0.0, gain=10.0, bias=0.3, tone=1.0, rel=0.06, decay=None,
           vib=0.0):
    """A distorted guitar (power chords by default): per string two detuned saws and a pulse, a
    pick transient, the palm mute (mute 0..1: darker, shorter, punchier), an asymmetric
    waveshaper, then a closed-cabinet-like band (high-pass ~85 Hz, a low thump, roll-off above
    ~4 kHz). Mono; play it twice, panned apart, for a double-tracked wall."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for c in chord:
        f = semi(root, c)
        cents = 10 * np.exp(-t / 0.025) + 1.5 * wander(rng, n, 2.0)
        if vib:
            cents = cents + vib * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - 0.2) / 0.3, 0, 1)
        fb = f * 2 ** (cents / 1200)
        for dc in (-5.0, 5.0):
            fd = fb * 2 ** ((dc + rng.uniform(-2, 2)) / 1200)
            x += saw(phase(fd) + rng.random(), fd / SR)
        x += 0.6 * pulse(phase(fb) + rng.random(), fb / SR, 0.32)
    x /= len(chord)
    tau = decay or ((0.08 + 0.25 * (1 - mute)) if mute else 2.5)
    x = filt(x, hp=70, lp=5500 - 4300 * mute) * np.exp(-t / tau)
    x += 0.25 * filt(rng.standard_normal(n), hp=1500, lp=6000) * np.exp(-t / 0.003)
    y = np.tanh(gain * (x + bias)) - np.tanh(gain * bias)
    y = filt(y, hp=85, lp=4300 * tone, order=3, peaks=((115, 3.5 + 3 * mute, 1.4), (1700, 2.0, 1.0), (3400, -5.0, 1.6)))
    y *= np.where(t < dur, 1.0, np.exp(-np.maximum(t - dur, 0) / max(rel / 4.6, 1e-3))) * np.minimum(t / 0.001, 1)
    return fade(norm(y), fout=0.004)


def choir(rng, freqs, dur, v_from="o", v_to="a", rel=2.0, att=1.5, detune=(-14, -6, 0, 6, 14), vowels=None,
          breath=0.06, vib=6.0, lp=3200.0):
    """A wordless choir (synthesised, no recorded voices): detuned saws, each with its own slow
    vibrato, and a little breath, through vowel formants that morph along `vowels` (or from
    v_from to v_to) over the chord."""
    vowels = list(vowels or (v_from, v_to))
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    m = 0.5 - 0.5 * np.cos(np.pi * np.minimum(t / (dur + rel), 1))
    s = m * (len(vowels) - 1)
    for ch in range(2):
        acc = np.zeros(n)
        for f in freqs:
            for dc in detune:
                cents = dc + 3 * rng.uniform(-1, 1) + vib * np.sin(2 * np.pi * (4.8 + 0.6 * rng.random()) * t + 6 * rng.random())
                fd = f * 2 ** (cents / 1200)
                acc += saw(phase(fd) + rng.random(), fd / SR)
        acc += breath * np.sqrt(len(freqs) * len(detune)) * rng.standard_normal(n)
        for i, v in enumerate(vowels):
            w = np.clip(1 - np.abs(s - i), 0, 1)
            if w.max() > 0:
                out[:, ch] += vowel(acc, v, lp=lp) * w
    env = adsr(t, att, 1.0, 1.0, rel / 4.6, dur)
    return fade(norm(out * env[:, None]), fout=0.05)


def whisper(rng, dur, lp=6500.0):
    """Whispering: breath noise through a new vowel every syllable, now and then a hiss. No words
    and no recorded voices."""
    n = int(dur * SR)
    out = np.zeros(n)
    pos = int(0.02 * SR)
    while pos < n - int(0.12 * SR):
        ln = min(int(rng.uniform(0.09, 0.22) * SR), n - pos)
        t = np.arange(ln) / SR
        if rng.random() < 0.2:
            seg = filt(rng.standard_normal(ln), hp=4000, lp=lp)
        else:
            seg = vowel(rng.standard_normal(ln), rng.choice(list("aeiou")), lp=lp, gain=20.0, q=7.0)
        out[pos:pos + ln] += norm(seg) * np.sin(np.pi * t / (ln / SR)) ** 2 * (0.5 + 0.5 * rng.random())
        pos += ln + int(rng.uniform(0.02, 0.12) * SR) + (int(0.4 * SR) if rng.random() < 0.2 else 0)
    t = np.arange(n) / SR
    env = np.clip(np.minimum(t / 0.1, (dur - t) / 0.2), 0, 1)
    return fade(norm(filt(out, hp=500)) * env, fout=0.02)


# ---- cinematic percussion
def taiko(rng, f=70.0, decay=0.8, slap=0.3, length=2.4):
    """A big low drum (a tom when tuned up and short): a body that drops into pitch, two higher
    drum modes, the skin and the stick."""
    n = int(length * SR)
    t = np.arange(n) / SR
    ft = f * (1 + 0.6 * np.exp(-t / 0.018))
    body = (sine(phase(ft)) * np.exp(-t / decay) + 0.35 * sine(phase(ft * 1.59)) * np.exp(-t / (decay * 0.4))
            + 0.2 * sine(phase(ft * 2.13)) * np.exp(-t / (decay * 0.25)))
    skin = filt(rng.standard_normal(n), hp=90, lp=700) * np.exp(-t / 0.06)
    stick = filt(rng.standard_normal(n), hp=1200, lp=5000) * np.exp(-t / 0.005)
    x = np.tanh(1.4 * (body + 0.5 * norm(skin) + slap * norm(stick)))
    return fade(norm(x) * np.minimum(t / 0.0008, 1), fout=0.05)


def timpani(rng, f, decay=1.4, length=3.0, soft=False):
    """A kettle drum: inharmonic modes over a tuned principal, a felt mallet's thump."""
    n = int(length * SR)
    t = np.arange(n) / SR
    ft = f * (1 + 0.02 * np.exp(-t / 0.05))
    x = np.zeros(n)
    for r, a, dk in ((1.0, 1.0, 1.0), (1.5, 0.55, 0.7), (1.98, 0.35, 0.5), (2.44, 0.2, 0.35), (2.9, 0.12, 0.25)):
        x += a * sine(phase(ft * r) + rng.random()) * np.exp(-t / (decay * dk))
    x *= np.minimum(t / 0.002, 1)
    x += (0.3 if soft else 0.6) * norm(filt(rng.standard_normal(n), lp=500, hp=40)) * np.exp(-t / 0.025)
    return fade(norm(np.tanh(1.2 * x)), fout=0.05)


def rock_snare(rng, tone=180.0, decay=0.16, length=0.6):
    """A rock snare: two shell modes, the wires, a crack, saturated a little."""
    n = int(length * SR)
    t = np.arange(n) / SR
    ft = tone * (1 + 0.4 * np.exp(-t / 0.01))
    body = sine(phase(ft)) * np.exp(-t / 0.06) + 0.5 * sine(phase(ft * 1.62)) * np.exp(-t / 0.04)
    wires = filt(rng.standard_normal(n), hp=1800, lp=8000) * np.exp(-t / decay)
    crack = filt(rng.standard_normal(n), hp=900, lp=3000) * np.exp(-t / 0.012)
    x = np.tanh(1.5 * (0.9 * body + 0.8 * norm(wires) + 0.6 * norm(crack)))
    return fade(norm(x) * np.minimum(t / 0.0005, 1), fout=0.03)


def crash(rng, decay=1.6, base=420.0, length=None):
    """A crash or ride cymbal: many inharmonic square partials and noise, high-passed, stereo."""
    n = int((length or decay * 3.0) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    ratios = np.sort(rng.uniform(1.0, 9.0, 14))
    for ch in range(2):
        m = sum(square(phase(base * r * 2 ** (rng.uniform(-20, 20) / 1200), n) + rng.random(), base * r / SR) for r in ratios)
        x = filt(0.5 * m / len(ratios) + 0.6 * rng.standard_normal(n), hp=3000, lp=11000)
        out[:, ch] = x * (np.exp(-t / decay) * 0.8 + 0.2 * np.exp(-t / (decay * 0.15)))
    return fade(norm(out * np.minimum(t / 0.0007, 1)[:, None]), fout=0.1)


def metal_hit(rng, f=420.0, decay=1.2, length=None, ratios=(1.0, 2.76, 5.40, 8.93, 13.34), noise=0.3):
    """A struck metal bar or pipe: inharmonic modes (free-bar ratios) that die faster the higher
    they are, a strike click; slightly different tuning per channel."""
    n = int((length or decay * 3.5) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for ch in range(2):
        for k, r in enumerate(ratios):
            fr = f * r * 2 ** (rng.uniform(-8, 8) / 1200)
            if fr > 15000:
                continue
            out[:, ch] += (0.8 ** k) * sine(phase(fr, n) + rng.random()) * np.exp(-t / (decay / (1 + 0.6 * k)))
        out[:, ch] += noise * norm(filt(rng.standard_normal(n), hp=2000, lp=9000)) * np.exp(-t / 0.004)
    return fade(norm(out * np.minimum(t / 0.0005, 1)[:, None]), fout=0.05)


def impact(rng, f0=55.0, tail=1.8, length=5.0, crack=0.5):
    """A cinematic hit: a sub that drops, a low drum, a burst of noise whose brightness falls into
    a long dark tail, and a faint metallic ring. Stereo."""
    n = int(length * SR)
    t = np.arange(n) / SR
    sub = sine(phase(f0 * 2 * (0.25 + 0.75 * np.exp(-t / 0.35)))) * np.exp(-t / (tail * 0.7))
    drum = taiko(rng, f=f0 * 1.2, decay=0.9, slap=0.4, length=length)
    out = np.zeros((n, 2))
    for ch in range(2):
        nz = rng.standard_normal(n)
        bright = filt(nz, hp=200, lp=5000) * np.exp(-t / 0.05)
        dark = filt(nz, hp=40, lp=500) * np.exp(-t / tail)
        out[:, ch] = 0.9 * sub + 0.8 * drum + crack * norm(bright) + 0.5 * norm(dark) * np.minimum(t / 0.01, 1)
    out += 0.12 * metal_hit(rng, f=f0 * 7.1, decay=tail * 0.8, length=length)
    return fade(norm(np.tanh(1.3 * out)), fin=0.0005, fout=0.2)


def braam(rng, f, dur, rel=1.5):
    """A huge low brass blast: a low brass section in octaves, driven hard, with a sub under it."""
    b = brass(rng, [f, 2 * f, 3 * f], dur, att=0.05, rel=rel, players=4, spread=14.0, bright=1.4, drive=3.0, low=True,
              width=0.9)
    n = len(b)
    t = np.arange(n) / SR
    s = sine(phase(f, n)) * np.minimum(t / 0.03, 1) * np.where(t < dur, 1.0, np.exp(-np.maximum(t - dur, 0) / (rel / 4.6)))
    env = 0.6 + 0.4 * np.exp(-t / (0.4 * dur))
    return fade(norm((b + 0.5 * s[:, None]) * env[:, None]), fout=0.1)


def reverse_swell(rng, dur, decay=2.0):
    """A cymbal played backwards: noise that swells up to a cut (put its end on the downbeat)."""
    c = crash(rng, decay=decay, length=max(dur, decay * 2))
    n = int(dur * SR)
    return fade(c[:n][::-1], fin=0.05, fout=0.003)


# ---- dark ambient beds
def drone(rng, N, f, harm=(1.0, 0.6, 0.4, 0.25, 0.15, 0.1), beat=0.25, cuts=(250, 1400), cycles=2, ph=0.0):
    """A loop-long drone: two copies a fraction of a hertz apart beat slowly, and its brightness
    breathes with an LFO (offset between the channels). Whole cycles per loop: seamless."""
    x = circ_tone(N, f, harm) + 0.8 * circ_tone(N, f + beat, harm)
    lo = filt(x, lp=cuts[0], circular=True)
    hi = filt(x, lp=cuts[1], circular=True)
    out = np.zeros((N, 2))
    for ch, off in ((0, 0.0), (1, 1.3)):
        m = 0.5 + 0.5 * lfo(N, cycles, ph + off)
        out[:, ch] = lo * (1 - m) + hi * m
    return out


def bowed_metal(rng, f, dur, rel=2.5, ratios=((1.0, 1.0), (2.32, 0.6), (4.25, 0.4), (6.63, 0.25), (9.38, 0.12))):
    """A bowed metal plate or saw: inharmonic partials that swell in, each excited by a narrow
    band of bow noise, with a slow rough waver. Stereo."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    env = _env(t, dur, 0.45 * dur, rel, "sustain")
    out = np.zeros((n, 2))
    for ch in range(2):
        for r, a in ratios:
            fr = f * r * 2 ** ((rng.uniform(-6, 6) + 4 * wander(rng, n, 0.5)) / 1200)
            if np.max(fr) > 14000:
                continue
            tone = sine(phase(fr) + rng.random())
            band = norm(filt(rng.standard_normal(n), hp=f * r * 0.985, lp=f * r * 1.015, order=4))
            out[:, ch] += a * (0.7 * tone + 0.5 * band) * (1 + 0.25 * wander(rng, n, 6.0))
    return fade(norm(out * env[:, None]), fout=0.05)


def tape_warp(x, depth=0.002, cycles=20, flutter=0.0002, fcycles=None, swell=0.0):
    """Wow and flutter over a whole loop: read the loop through a periodic delay line, so the
    seam stays clean. depth and flutter are delay swings in seconds; swell > 0 lets the wow grow
    and shrink once per loop (deepest in the middle)."""
    N = len(x)
    n = np.arange(N)
    amt = 1.0 + swell * (0.5 - 0.5 * np.cos(2 * np.pi * n / N)) if swell else 1.0
    fc = fcycles or cycles * 13 + 1
    d = depth * SR * amt * (1 + np.sin(2 * np.pi * cycles * n / N)) + flutter * SR * (1 + np.sin(2 * np.pi * fc * n / N))
    pos = (n - d) % N
    i = np.floor(pos).astype(np.int64)
    fr = (pos - i)[:, None]
    return x[i % N] * (1 - fr) + x[(i + 1) % N] * fr


def piano(rng, f, dur, vel=1.0):
    """A low, felted piano-ish note (FM): a soft hammer, a long fading tone."""
    return fm_bell(rng, f, dur, ratio=1.0, index=1.1 * vel, decay=min(dur, 2.6), idecay=0.12) * vel


def motif_on(T, bus, pos, tonic, voice, scale=1.0, pan=0.0, gain=1.0):
    """Play the motif with any voice: voice(Hz, seconds) -> signal."""
    for f, s, d in motif_notes(tonic, scale):
        T.add(bus, pos + int(round(s * T.spb)), voice(f, d * T.beat_s), pan=pan, gain=gain)


def memo(store, key, make):
    """Render a sound once per key (a cache of repeated notes; same order, so still deterministic)."""
    if key not in store:
        store[key] = make()
    return store[key]


# ---------------------------------------------------------------- loop-length (circular) layers
def circ_tone(N, f, harm=(1.0,)):
    """A buzz whose fundamental is nudged to a whole number of cycles per loop."""
    k = max(1, int(round(f * N / SR)))
    n = np.arange(N, dtype=np.int64)
    x = np.zeros(N)
    for h, a in enumerate(harm, 1):
        x += a * np.sin(2 * np.pi * ((h * k * n) % N) / N)
    return x


def lfo(N, cycles, ph=0.0):
    return np.sin(2 * np.pi * cycles * np.arange(N) / N + ph)


def circ_noise(rng, N, ch=1, **kw):
    x = filt(rng.standard_normal((N, ch)), circular=True, **kw)
    x /= np.sqrt(np.mean(x ** 2)) + 1e-12
    return x[:, 0] if ch == 1 else x


def moving_noise(rng, N, centre, fmin, fmax, bands=8, width=0.45, ch=2):
    """Noise whose band centre follows `centre` (Hz per sample, periodic over the loop)."""
    noise = rng.standard_normal((N, ch))
    logc = np.log(centre)
    out = np.zeros((N, ch))
    for fc in np.geomspace(fmin, fmax, bands):
        b = filt(noise, hp=fc / 1.5, lp=fc * 1.5, circular=True)
        out += b * np.exp(-0.5 * ((logc - np.log(fc)) / width) ** 2)[:, None]
    return out / (np.sqrt(np.mean(out ** 2)) + 1e-12)


def crackle(rng, N, rate=9.0):
    """Radio static over the loop: sparse filtered crackles on a faint hiss."""
    x = np.zeros(N)
    count = rng.poisson(rate * N / SR)
    x[rng.integers(0, N, count)] = rng.uniform(-1, 1, count)
    x = filt(x, hp=1500, lp=7000, circular=True)
    return x / (np.max(np.abs(x)) + 1e-12) + 0.05 * circ_noise(rng, N, hp=2000, lp=6000)


def glitch(buf, start, length, rng):
    """Replace a slice of the loop with a stuttered, sample-held, bit-crushed copy of its head."""
    N = len(buf)
    idx = (start + np.arange(length)) % N
    seg = buf[idx].copy()
    sl = max(256, length // int(rng.choice([4, 6, 8])))
    half = length // 2
    parts = []
    for size, ln in ((sl, half), (max(128, sl // 2), length - half)):
        w = np.ones(size)
        f = int(0.001 * SR)
        w[:f] = np.linspace(0, 1, f)
        w[-f:] = np.linspace(1, 0, f)
        reps = int(np.ceil(ln / size))
        parts.append(np.tile(seg[:size] * w[:, None], (reps, 1))[:ln])
    out = np.concatenate(parts, 0)
    hold = int(rng.choice([3, 4, 6]))
    out = out[(np.arange(length) // hold) * hold]
    q = 2 ** (int(rng.choice([4, 5])) - 1)
    pk = np.max(np.abs(out)) + 1e-12
    out = filt(np.round(out / pk * q) / q * pk, lp=6000, hp=50)
    x = int(0.003 * SR)
    mw = np.ones(length)
    mw[:x] = np.linspace(0, 1, x)
    mw[-x:] = np.linspace(1, 0, x)
    buf[idx] = buf[idx] * (1 - mw)[:, None] + out * mw[:, None]


# ---------------------------------------------------------------- effects
def reverb_ir(rng, t60=1.8, lp=5500, predelay=0.015):
    L = int(min(t60 * 1.15, 4.0) * SR)
    t = np.arange(L) / SR
    nz = rng.standard_normal((L, 2))

    def dec(T):
        return np.exp(-6.91 * t / T)[:, None]

    ir = filt(nz, lp=700) * dec(t60) + filt(nz, hp=700, lp=3000) * dec(t60 * 0.8) + filt(nz, hp=3000, lp=lp) * dec(t60 * 0.5)
    ir *= np.minimum(t / 0.02, 1)[:, None]
    ir = np.concatenate([np.zeros((int(predelay * SR), 2)), fade(ir, fout=0.05)])
    return ir / np.sqrt(np.sum(ir ** 2) / 2)


def conv_circ(x, ir):
    """Circular convolution: the reverb tail past the loop end lands on the start."""
    return circ_op(x, lambda X, f, nf: X * np.fft.rfft(ir, nf, axis=0), pad=len(ir) + 1)


def delay(x, d, fb=0.4, taps=6, lp=3500, hp=250):
    """Ping-pong echo, circular over the loop."""
    m = x.mean(1)
    out = np.zeros_like(x)
    for k in range(1, taps + 1):
        out[:, (k + 1) % 2] += fb ** (k - 1) * np.roll(m, k * d)
    return filt(out, lp=lp, hp=hp, circular=True)


# ---------------------------------------------------------------- metering
def active_rms(x, frame=2048, floor_db=30):
    p = (x ** 2).mean(1) if x.ndim == 2 else x ** 2
    nf = len(p) // frame
    fr = p[:nf * frame].reshape(nf, frame).mean(1)
    if fr.max() <= 0:
        return 0.0
    return float(np.sqrt(fr[fr > fr.max() * 10 ** (-floor_db / 10)].mean()))


def _biquad_mag(f, b, a):
    """|H(e^jw)| of one biquad at the frequencies f (Hz)."""
    z = np.exp(-1j * 2 * np.pi * np.asarray(f) / SR)
    return np.abs((b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z))


def k_weight(f):
    """v0.15g: the exact BS.1770 K-weighting (its high shelf and its high pass, the bilinear
    coefficients derived for this sample rate, as in the standard's 48 kHz table) as a magnitude
    response. v0.15e's shelf was an approximation that put the estimate 0.6 to 1.5 LU above what a
    reference meter (ffmpeg ebur128) reads, by a different amount per track; that difference was
    part of "het volume wisselt" (Mark, 19 Dec 2026). agy's review: the shelf's corner is
    the pole frequency, not a cookbook shelf's midpoint, and the high pass is not normalised."""
    K = np.tan(np.pi * 1681.974450955533 / SR)
    Q = 0.7071752369554196
    Vh = 10 ** (3.999843853973347 / 20)
    Vb = Vh ** 0.4996667741545416
    shelf = _biquad_mag(f, (Vh + Vb * K / Q + K * K, 2 * (K * K - Vh), Vh - Vb * K / Q + K * K),
                        (1 + K / Q + K * K, 2 * (K * K - 1), 1 - K / Q + K * K))
    K = np.tan(np.pi * 38.13547087602444 / SR)
    Q = 0.5003270373238773
    a0 = 1 + K / Q + K * K
    hp = _biquad_mag(f, (a0, -2 * a0, a0), (a0, 2 * (K * K - 1), 1 - K / Q + K * K))
    return shelf * hp


def _k_power(x):
    """Per 100 ms hop, the K-weighted power summed over the channels (circular: one loop period)."""
    y = circ_op(x, lambda X, f, nf: X * k_weight(f)[:, None])
    hop = int(0.1 * SR)
    n = len(y) // hop * hop
    return (y[:n] ** 2).sum(1).reshape(-1, hop).mean(1)


def lufs(x):
    """Integrated loudness (BS.1770: K-weighting, 400 ms blocks every 100 ms, absolute and relative
    gating), the loop read as one period of itself."""
    p = _k_power(x)
    if len(p) < 4:
        return -99.0
    z = np.convolve(np.concatenate([p, p[:3]]), np.ones(4) / 4, "valid")[:len(p)]
    lk = -0.691 + 10 * np.log10(z + 1e-20)
    g1 = lk > -70
    if not g1.any():
        return -99.0
    rel = -0.691 + 10 * np.log10(z[g1].mean()) - 10
    return float(-0.691 + 10 * np.log10(z[g1 & (lk > rel)].mean()))


def short_term(x):
    """BS.1770 short-term loudness (3 s windows) every 100 ms over one loop period, circular, so
    the windows across the loop point count too."""
    p = _k_power(x)
    w = min(30, len(p))
    z = np.convolve(np.concatenate([p, p[:w - 1]]), np.ones(w) / w, "valid")[:len(p)]
    # Centred on its hop (agy's review: a forward window put the leveller's gain 1.5 s early).
    z = np.roll(z, w // 2)
    return -0.691 + 10 * np.log10(z + 1e-20)


def st_span(x):
    """The spread of the short-term loudness inside a loop: 95th minus 5th percentile (LU)."""
    s = short_term(x)
    s = s[s > -70]
    return float(np.percentile(s, 95) - np.percentile(s, 5)) if len(s) else 0.0


def level(x, knee=LEVEL_KNEE, ratio=LEVEL_RATIO, boost=LEVEL_BOOST, cut=LEVEL_CUT, passes=LEVEL_PASSES, gains=None):
    """v0.15g (Mark, 19 Dec 2026: "Muziek beter, maar het volume wisselt soms"): a slow leveller
    for the inside of a loop. Where the 3 s loudness strays more than `knee` LU from the loop's
    own integrated loudness, the excess is turned down by `ratio`, with at most `boost` dB up and
    `cut` dB down per pass; the gain moves over seconds (a smoothed curve, circular), so beats and
    accents keep their shape and only the long swells and dips are evened out. A few passes, each
    on the result of the one before. Near-silence (more than 20 LU under) is left alone, so a
    pause stays a pause. gains: a list that receives each pass's gain curve (v0.17, for stems)."""
    N = len(x)
    w = 8
    for _ in range(passes):
        dev = short_term(x) - lufs(x)
        over = np.sign(dev) * np.maximum(np.abs(dev) - knee, 0.0)
        g = np.clip(-over * (1 - 1 / ratio), -cut, boost)
        g[dev < -20] = 0.0
        for _ in range(3):
            g = np.convolve(np.concatenate([g[-w:], g, g[:w]]), np.ones(2 * w + 1) / (2 * w + 1), "valid")
        # Over the loop's true period N (agy's review: the hops cover only whole 100 ms, and
        # a shorter period made the gain jump at the loop point).
        step = N / len(g)
        gs = np.interp(np.arange(N) + 0.5, (np.arange(len(g)) + 0.5) * step, g, period=N)
        if gains is not None:
            gains.append(10 ** (gs / 20))
        x = x * (10 ** (gs / 20))[:, None]
    return x


def true_peak_db(x, os=4, taps=32):
    """Peak of the 4x oversampled signal (windowed-sinc interpolation, circular)."""
    pk = float(np.max(np.abs(x)))
    m = np.arange(-taps, taps)
    win = np.hanning(2 * taps + 2)[1:-1]
    xp = np.concatenate([x[-taps:], x, x[:taps]])
    for k in range(1, os):
        h = np.sinc(m + k / os) * win
        h /= h.sum()
        for ch in range(x.shape[1]):
            pk = max(pk, float(np.max(np.abs(np.convolve(xp[:, ch], h, "valid")))))
    return 20 * np.log10(pk + 1e-12)


def db(v):
    return 20 * np.log10(max(v, 1e-12))


# ---------------------------------------------------------------- master
def limiter(x, ceiling, block=256, gain_out=None):
    """Circular look-ahead peak limiter: block peaks -> held minimum gain -> smooth curve.
    gain_out: a list that receives the gain curve (v0.17, for stems)."""
    N = len(x)
    a = np.max(np.abs(x), axis=1)
    nb = int(np.ceil(N / block))
    a = np.concatenate([a, a[:nb * block - N]])
    g = np.minimum(1.0, ceiling / np.maximum(a.reshape(nb, block).max(1), 1e-9))
    gm = np.minimum.reduce([np.roll(g, k) for k in range(-2, 7)])
    gs = np.interp(np.arange(N) + 0.5, (np.arange(nb) + 0.5) * block, gm, period=nb * block)
    w = block
    cs = np.concatenate([[0.0], np.cumsum(np.concatenate([gs[-w // 2:], gs, gs[:w // 2]]))])
    gs = np.minimum(gs, (cs[w:w + N] - cs[:N]) / w)
    if gain_out is not None:
        gain_out.append(gs)
    y = x * gs[:, None]
    return np.clip(y, -ceiling, ceiling), float(-db(gs.min()))


def master(x, target, lp=13000, lp_order=1, loop=True, stems=None):
    """EQ (25 Hz high-pass, gentle top roll-off, -3 dB dip around 2-4 kHz for SFX room, mono below
    140 Hz), the slow leveller (a loop only, v0.15g), then gain to the loudness target through the
    limiter, under the true-peak ceiling.

    stems (v0.17): parts that sum to x. Each gets the very same chain, the EQ and the gain curves
    that the leveller, the loudness gain and the limiter computed on the full mix, so the mastered
    parts still sum to the mastered mix (up to the limiter's last clip). Returns them third."""
    def eq(X, f, nf):
        h = _resp(f, hp=25, order=2) * _resp(f, lp=lp, order=lp_order) * _resp(f, peaks=((3000, -3.0, 0.8),))
        Y = X * h[:, None]
        M = (Y[:, 0] + Y[:, 1]) / 2
        S = (Y[:, 0] - Y[:, 1]) / 2 * _resp(f, hp=140, order=4)
        return np.stack([M + S, M - S], 1)

    y = circ_op(x, eq)
    lev = [] if stems is not None else None
    if loop:
        y = level(y, gains=lev)
    ceiling = 10 ** ((TRUE_PEAK_DB - 0.7) / 20)
    g = 10 ** ((target - lufs(y)) / 20)
    for _ in range(5):
        z, gr = limiter(y * g, ceiling)
        cur = lufs(z)
        if abs(cur - target) < 0.05:
            break
        g *= 10 ** ((target - cur) / 20)
    lim = [] if stems is not None else None
    z, gr = limiter(y * g, ceiling, gain_out=lim)
    tp = true_peak_db(z)
    k = 1.0
    if tp > TRUE_PEAK_DB - 0.35:
        k = 10 ** ((TRUE_PEAK_DB - 0.35 - tp) / 20)
        z *= k
    if stems is None:
        return z, gr
    out = []
    for s in stems:
        s = circ_op(s, eq)
        for f in lev:
            s = s * f[:, None]
        out.append(s * g * lim[0][:, None] * k)
    return z, gr, out


# ---------------------------------------------------------------- track container
class Track:
    def __init__(self, name, bpm, seed):
        self.name, self.bpm, self.seed = name, bpm, seed
        self.rng = np.random.default_rng(seed)
        self.beat_s = 60.0 / bpm
        self.step_s = self.beat_s / 4
        self.spb = self.beat_s * SR
        self.N = int(round(BARS * 4 * self.spb))
        self.buses: dict[str, np.ndarray] = {}
        self.kicks: list[int] = []
        self.swing = 0.0  # fraction of a 16th that odd 16ths are pushed late

    def t(self, bar, step=0.0):
        s = step
        if self.swing and float(step).is_integer() and int(step) % 2 == 1:
            s += self.swing
        return int(round((bar * 16 + s) * self.spb / 4))

    def add(self, bus, pos, sig, pan=0.0, gain=1.0):
        b = self.buses.get(bus)
        if b is None:
            b = self.buses[bus] = np.zeros((self.N, 2))
        sig = np.asarray(sig, dtype=np.float64)
        if sig.ndim == 1:
            a = (pan + 1) * np.pi / 4
            sig = np.stack([sig * np.cos(a), sig * np.sin(a)], 1) * np.sqrt(2)
        _cadd(b, pos, sig * gain)

    def add_loop(self, bus, sig):
        """Add a full-length (N) circular layer."""
        self.add(bus, 0, sig)

    def kick_at(self, pos, sig, gain=1.0, duck=True):
        if duck:
            self.kicks.append(pos)
        self.add("kick", pos, sig, gain=gain)

    def gate(self, hits, att=0.004, rel=0.03):
        """Envelope over the loop: hits = [(pos, seconds)] with smooth edges."""
        env = np.zeros(self.N)
        a, r = max(1, int(att * SR)), max(1, int(rel * SR))
        for pos, secs in hits:
            L = max(a, int(secs * SR))
            shape = np.ones(L + r)
            shape[:a] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
            shape[L:] = 0.5 + 0.5 * np.cos(np.pi * np.arange(r) / r)
            _cadd(env, pos, shape)
        return np.clip(env, 0, 1)

    def duck_env(self, rel_beats=0.55):
        L = int(rel_beats * self.spb)
        tt = np.arange(L) / L
        shape = np.minimum(np.arange(L) / (0.003 * SR), 1) * (1 - tt) ** 2
        d = np.zeros(self.N)
        for p in self.kicks:
            _cadd(d, p, shape)
        return np.clip(d, 0, 1)

    def mix(self, spec, t60=1.6, verb_lp=5000, dly_beats=0.75, dly_fb=0.4, pre_fx=None, verbose=False):
        N = self.N
        out = np.zeros((N, 2))
        vin = np.zeros((N, 2))
        din = np.zeros((N, 2))
        duck = None
        for name, c in spec.items():
            b = self.buses.pop(name, None)
            if b is None:
                raise SystemExit(f"{self.name}: bus {name!r} in the mix spec was never written")
            if c.get("hp"):
                b = filt(b, hp=c["hp"], order=2, circular=True)
            r = active_rms(b)
            if r <= 0:
                continue
            b *= 10 ** (c["lvl"] / 20) / r
            if c.get("duck"):
                duck = self.duck_env() if duck is None else duck
                b *= (1 - c["duck"] * duck)[:, None]
            if verbose:
                print(f"    {name:8s} active {db(active_rms(b)):6.1f} dB  overall {db(np.sqrt(np.mean(b**2))):6.1f} dB")
            out += b
            vin += c.get("verb", 0.0) * b
            din += c.get("dly", 0.0) * b
        if self.buses:
            raise SystemExit(f"{self.name}: buses not in the mix spec: {sorted(self.buses)}")
        if pre_fx:
            pre_fx(out)
        if np.any(din):
            d = delay(din, int(round(dly_beats * self.spb)), dly_fb)
            out += d
            vin += 0.35 * d
        if np.any(vin):
            out += conv_circ(vin, reverb_ir(self.rng, t60, verb_lp))
        return out

    def mix_stems(self, spec, stems, t60=1.6, verb_lp=5000, dly_beats=0.75, dly_fb=0.4, verbose=False):
        """v0.17: mix in parts. stems = [(name, purpose, buses)], every bus of the spec in exactly one
        part. Each part gets its own echo and its own reverb send through one shared room, so the
        parts sum to the full mix (the same as mix() of all the buses) and each also stands alone.
        Returns (mix, [part, ...])."""
        owner = {}
        for i, (name, _, buses) in enumerate(stems):
            for b in buses:
                if b in owner or b not in spec:
                    raise SystemExit(f"{self.name}: bus {b!r} of stem {name} is in no mix spec or in two stems")
                owner[b] = i
        if set(spec) != set(owner):
            raise SystemExit(f"{self.name}: buses in no stem: {sorted(set(spec) - set(owner))}")
        N = self.N
        ir = reverb_ir(self.rng, t60, verb_lp)
        parts = []
        for i, (name, _, buses) in enumerate(stems):
            out = np.zeros((N, 2))
            vin = np.zeros((N, 2))
            din = np.zeros((N, 2))
            for bus in buses:
                c = spec[bus]
                b = self.buses.pop(bus, None)
                if b is None:
                    raise SystemExit(f"{self.name}: bus {bus!r} in the mix spec was never written")
                if c.get("hp"):
                    b = filt(b, hp=c["hp"], order=2, circular=True)
                r = active_rms(b)
                if r <= 0:
                    continue
                b *= 10 ** (c["lvl"] / 20) / r
                if verbose:
                    print(f"    {name} {bus:8s} active {db(active_rms(b)):6.1f} dB  overall {db(np.sqrt(np.mean(b**2))):6.1f} dB")
                out += b
                vin += c.get("verb", 0.0) * b
                din += c.get("dly", 0.0) * b
            if np.any(din):
                d = delay(din, int(round(dly_beats * self.spb)), dly_fb)
                out += d
                vin += 0.35 * d
            if np.any(vin):
                out += conv_circ(vin, ir)
            parts.append(out)
        if self.buses:
            raise SystemExit(f"{self.name}: buses not in the mix spec: {sorted(self.buses)}")
        return np.sum(parts, axis=0), parts


# ================================================================ tracks (v0.10)
# Mark, 14 Dec 2026: "Music more basement / primarily built around dark, cinematic, and
# orchestral-rock-influenced soundscapes, blending horror atmosphere with intense boss music and
# somber ambient textures. More variation. not all of the same". Every floor has its own
# instruments, tempo feel and key. Floors 1-8 stay inside the office tower and keep its sounds
# as horror details; floors 9-14 climb out of it into space; boss rooms are orchestral rock.

def four_floor(T, k, skip=(), gain=None):
    for bar in range(BARS):
        for b in range(4):
            if (bar, b) in skip:
                continue
            T.kick_at(T.t(bar, 4 * b), k, gain=(gain(bar, b) if gain else 1.0))


def rock_kit(rng, kick_f=(130.0, 48.0), snare_tone=185.0, hat_base=380.0):
    """A rock drum kit: a punchy kick, two snares, closed and open hats, a crash and four toms."""
    return dict(
        k=kick(rng, f0=kick_f[0], f1=kick_f[1], ptau=0.022, atau=0.22, hold=0.01, length=0.5, click=0.45, drive=2.4),
        s=[rock_snare(rng, tone=snare_tone) for _ in range(2)],
        h=[hat(rng, decay=0.035, base=hat_base) for _ in range(3)],
        oh=hat(rng, decay=0.18, base=hat_base, length=0.6),
        cr=crash(rng, decay=1.6),
        toms=[taiko(rng, f=f, decay=0.32, slap=0.5, length=1.0) for f in (185.0, 145.0, 110.0, 84.0)])


def tom_fill(T, kit, bar, start=12, step=1.0, bus="tom", gain=0.85):
    """Toms from high to low, from `start` to the end of the bar."""
    toms = kit["toms"]
    st, span = start, 16 - start
    while st < 16 - 1e-9:
        i = min(len(toms) - 1, int((st - start) / span * len(toms)))
        T.add(bus, T.t(bar, st), toms[i], pan=0.45 - 0.3 * i, gain=gain * (0.85 + 0.15 * ((st - start) / span)))
        st += step


def fold(f, lo, hi):
    """Move a pitch by octaves into [lo, hi)."""
    while f < lo:
        f *= 2
    while f >= hi:
        f /= 2
    return f


def helpdesk(T):
    """112 BPM in A minor: the helpdesk after hours. Spiccato cellos and violas pulse in eighths
    (accents 3+3+2), palm-muted guitar chugs creep in, low drums, the violins tremble high up;
    the fluorescent tube flickers, the printer clunks far off. The motif on the intercom, then
    answered by the cellos."""
    rng = T.rng
    prog = "AAFFDDEE" * 2
    figs = {"A": "A2 A2 C3 A2 E3 A2 C3 B2", "F": "F2 F2 A2 F2 C3 F2 A2 G2",
            "D": "D2 D2 F2 D2 A2 D2 F2 E2", "E": "E2 E2 G#2 E2 B2 E2 G#2 F2"}
    acc = (1.0, 0.55, 0.6, 0.95, 0.55, 0.6, 0.9, 0.6)
    sc, gc = {}, {}

    def spic(f, v):
        return memo(sc, (round(f, 2), v), lambda: strings(rng, [f], 1.5 * T.step_s, kind="spiccato", rel=0.15, players=4,
                                                            spread=7, decay=0.11, width=0.5))
    for bar in range(BARS):
        for i, f in enumerate(notes(figs[prog[bar]])):
            if bar in (7, 15) and i >= 6:
                continue
            T.add("spic", T.t(bar, 2 * i), spic(f, (bar + i) % 3), pan=-0.2, gain=acc[i])
            if bar >= 4:
                T.add("spic", T.t(bar, 2 * i), spic(2 * f, (bar + i) % 3), pan=0.3, gain=0.55 * acc[i])

    groot = {"A": "A1", "F": "F1", "D": "D2", "E": "E1"}
    for bar in range(4, BARS):
        sec = bar // 4
        r = hz(groot[prog[bar]])
        steps = (0, 3, 6, 8, 11, 14) if sec < 2 else (0, 1, 3, 4, 6, 8, 9, 11, 12, 14)
        for st in steps:
            if bar in (7, 15) and st >= 12:
                continue
            for side, pan in ((0, -0.75), (1, 0.75)):
                ch = memo(gc, (round(r, 2), side), lambda: guitar(rng, r, 0.8 * T.step_s, mute=0.85, rel=0.04))
                T.add("gtr", T.t(bar, st), ch, pan=pan, gain=1.0 if st in (0, 6, 12) else 0.7)
        if sec == 3 and bar % 2 == 0:
            for side, pan in ((0, -0.8), (1, 0.8)):
                T.add("gtr", T.t(bar, 0), guitar(rng, r, 1.5 * T.beat_s, rel=0.3), pan=pan, gain=0.8)

    tk = taiko(rng, f=58, decay=0.7, slap=0.25, length=2.0)
    tk2 = taiko(rng, f=82, decay=0.4, slap=0.35, length=1.2)
    sn = rock_snare(rng, tone=170, decay=0.2)
    ticks = [hat(rng, decay=0.018, base=440, metal=0.7) for _ in range(2)]
    toms = [taiko(rng, f=f, decay=0.3, slap=0.5, length=1.0) for f in (160, 125, 96)]
    for bar in range(BARS):
        sec = bar // 4
        T.kick_at(T.t(bar, 0), tk)
        if sec >= 1:
            T.kick_at(T.t(bar, 10), tk2, gain=0.7, duck=False)
        if sec >= 2:
            T.kick_at(T.t(bar, 6), tk2, gain=0.55, duck=False)
            if bar not in (7, 15):
                T.add("perc", T.t(bar, 12), sn, pan=0.1, gain=0.8)
            for st in range(0, 16, 2):
                T.add("perc", T.t(bar, st), ticks[st // 2 % 2], pan=0.35, gain=0.25 + 0.1 * (st % 4 == 0))
    for bar in (7, 15):
        for i, st in enumerate((12, 13, 14, 14.5, 15, 15.5)):
            T.add("perc", T.t(bar, st), toms[min(2, i // 2)], pan=0.3 - 0.2 * i, gain=0.6 + 0.08 * i)

    for bar, lo in ((0, "A1"), (2, "F1"), (4, "D2"), (6, "E1"), (8, "A1"), (10, "F1"), (12, "D2"), (14, "E1")):
        T.add("low", T.t(bar), strings(rng, [hz(lo), 2 * hz(lo)], 8 * T.beat_s - 0.1, kind="swell", att=0.6, rel=1.0,
                                        players=4, bright=0.6, vib=6))
    T.add("hi", T.t(8), strings(rng, notes("E5 F5"), 16 * T.beat_s, kind="swell", att=1.0, rel=1.5, trem=0.6, vib=4,
                                 bright=1.2, players=5, width=0.9))
    T.add("hi", T.t(12), strings(rng, notes("D#5 E5"), 16 * T.beat_s - 0.2, kind="swell", att=1.0, rel=1.0, trem=0.6,
                                  vib=4, bright=1.2, players=5, width=0.9))

    T.add("impact", T.t(8), impact(rng, f0=50, tail=2.2, length=6.0))
    for bar in (0, 8):
        rs = reverse_swell(rng, 2 * T.beat_s)
        T.add("fx", T.t(bar) - len(rs), rs)

    buzz = circ_tone(T.N, 100.0, (1.0, 0.6, 0.45, 0.3, 0.22, 0.15, 0.1, 0.07))
    hits = []
    for bar in list(range(4, 8)) + list(range(12, 16)):
        for st in rng.choice(16, 5, replace=False):
            hits.append((T.t(bar, st), rng.uniform(0.5, 2.5) * T.step_s))
    T.add_loop("hum", buzz * (0.25 + 0.75 * T.gate(hits, att=0.004, rel=0.02)))

    clunks = [printer_clunk(rng, big=True) for _ in range(2)]
    for bar, st in ((5, 7), (5, 9), (10, 3), (13, 13), (13, 15)):
        T.add("printer", T.t(bar, st), clunks[st % 2], pan=0.5)
    T.add("printer", T.t(10, 5), stepper_whine(rng, 6 * T.step_s, 330, 190, step_rate=90), pan=0.5, gain=0.6)

    T.add("motif", T.t(4, 4), voice_line(motif_notes(hz("A4")), T.beat_s, detune=6, wow=10), pan=-0.3, gain=0.8)
    motif_on(T, "motif", T.t(12), hz("A2"), lambda f, d: strings(rng, [f], d, att=0.08, rel=0.5, players=3, spread=5,
                                                                vib=12, bright=0.9, width=0.3), pan=-0.1)

    return dict(spec={
        "kick": dict(lvl=-10, verb=0.15), "perc": dict(lvl=-23, verb=0.3), "spic": dict(lvl=-14, verb=0.25, duck=0.1),
        "gtr": dict(lvl=-17, duck=0.2), "low": dict(lvl=-18, verb=0.2, hp=35), "hi": dict(lvl=-23, verb=0.4),
        "impact": dict(lvl=-16, verb=0.3), "fx": dict(lvl=-25, verb=0.2), "hum": dict(lvl=-30, hp=45),
        "printer": dict(lvl=-26, verb=0.5), "motif": dict(lvl=-19, verb=0.35, dly=0.2),
    }, t60=2.2, verb_lp=4500, dly_beats=0.75, dly_fb=0.35)


def openplan(T):
    """96 BPM in D minor, a triplet shuffle: the open-plan office with something under the floor.
    Creeping pizzicato strings, a woody mallet, low cellos, soft toms; the colleagues' murmur
    behind the partitions turns into whispering; a chair creaks, the stapler snaps like a trap.
    The motif whistled, then whistled again, bent and wrong."""
    rng = T.rng

    def trip(bar, beat, k):
        return T.t(bar, 4 * beat + 4 * k / 3)
    prog = ["Dm", "Dm", "Bb", "Bb", "Gm", "Gm", "A", "A"] * 2
    roots = {"Dm": "D3", "Bb": "Bb2", "Gm": "G2", "A": "A2"}
    third = {"Dm": 3, "Bb": 4, "Gm": 3, "A": 4}
    pc, mc = {}, {}
    for bar in range(BARS):
        c = prog[bar]
        r, t3 = hz(roots[c]), third[c]
        figs = ([[0, t3, 7], [0, t3, 7], [12, 7, t3], [0, 1, 0]] if bar % 2 == 0 else
                [[0, t3, 7], [12, t3 + 12, 7], [0, t3, 7], [-1, 0, -2]])
        for beat in range(4):
            if bar in (7, 15) and beat == 3:
                continue
            for k, s in enumerate(figs[beat]):
                f = semi(r, s)
                p = memo(pc, round(f, 2), lambda: strings(rng, [f], 0.25, kind="pizz", rel=0.35, players=3, spread=6,
                                                         decay=0.28, width=0.4))
                T.add("pizz", trip(bar, beat, k), p, pan=-0.3 + 0.3 * k, gain=1.0 if k == 0 else 0.7)
                if bar >= 8 and k == 0:
                    m = memo(mc, round(f, 2), lambda: fm_bell(rng, 4 * f, 0.9, ratio=1.0, index=1.2, decay=0.35, idecay=0.03))
                    T.add("mallet", trip(bar, beat, k), m, pan=0.35, gain=0.8 if beat % 2 == 0 else 0.6)
    for bar in range(0, BARS, 2):
        T.add("low", T.t(bar), strings(rng, [hz(roots[prog[bar]]) / 2], 8 * T.beat_s - 0.1, kind="swell", att=0.8, rel=1.2,
                                        players=4, bright=0.7, vib=7, width=0.5))

    k = kick(rng, f0=95, f1=45, atau=0.25, click=0.05, drive=1.2)
    tom = taiko(rng, f=150, decay=0.3, slap=0.3, length=1.0)
    br = [brush(rng) for _ in range(3)]
    rim = woodblock(rng, f=700, decay=0.03)
    for bar in range(BARS):
        sec = bar // 4
        if bar >= 2:
            T.kick_at(trip(bar, 0, 0), k)
            T.kick_at(trip(bar, 1, 2), k, gain=0.6, duck=False)
        if sec >= 1:
            T.add("tom", trip(bar, 2, 0), tom, pan=0.2, gain=0.8)
            for beat in range(4):
                for kk in range(3):
                    T.add("shaker", trip(bar, beat, kk), br[rng.integers(3)], pan=-0.3, gain=(0.7, 0.3, 0.5)[kk])
        if sec >= 2 and bar not in (7, 15):
            T.add("rim", trip(bar, 3, 0), rim, pan=-0.2)
    for bar in (7, 15):
        for i, (beat, kk) in enumerate(((3, 0), (3, 1), (3, 2))):
            T.add("tom", trip(bar, beat, kk), tom, pan=0.3 - 0.3 * i, gain=0.6 + 0.2 * i)

    for bar, bars, pitch, pan in ((0, 3, 130, -0.4), (2, 2, 185, 0.35), (5, 2, 150, 0.4)):
        T.add("voices", T.t(bar, 2), chatter(rng, bars * 4 * T.beat_s, pitch=pitch, muffle=900), pan=pan)
    for bar, bars, pan in ((8, 3, -0.5), (11, 2, 0.5), (13, 3, 0.0)):
        T.add("voices", T.t(bar, 4), whisper(rng, bars * 4 * T.beat_s), pan=pan, gain=0.8)
    for bar in (3, 11):
        T.add("chair", T.t(bar, 12), squeak(rng, 0.5, 600 + 100 * rng.random(), 900), pan=0.45)
    stp = stapler(rng)
    for bar in (6, 14):
        T.add("stapler", T.t(bar, 12), stp, pan=-0.4)

    T.add("motif", trip(4, 0, 0), voice_line(motif_notes(hz("D5")), T.beat_s, whistle=True, rng=rng, glide=0.03), pan=0.3)
    T.add("motif", trip(12, 0, 0), voice_line(motif_notes(hz("D5")), T.beat_s * 1.1, whistle=True, rng=rng, glide=0.05,
                                              bend=0.7, wow=25), pan=-0.3)

    return dict(spec={
        "kick": dict(lvl=-11), "tom": dict(lvl=-19, verb=0.3), "shaker": dict(lvl=-27), "rim": dict(lvl=-24, verb=0.3),
        "pizz": dict(lvl=-14, verb=0.25, dly=0.1), "mallet": dict(lvl=-20, verb=0.3, dly=0.25),
        "low": dict(lvl=-17, verb=0.2, hp=35), "voices": dict(lvl=-25, verb=0.25), "chair": dict(lvl=-26, verb=0.4),
        "stapler": dict(lvl=-23, verb=0.5), "motif": dict(lvl=-20, verb=0.3, dly=0.2),
    }, t60=2.0, verb_lp=4500, dly_beats=2 / 3, dly_fb=0.35)


def corporate(T):
    """132 BPM in C# minor: HR, a thriller. The clock ticks in eighths, staccato strings run in
    sixteenths, a sub pulse, a half-time kick and snare, low brass swells, timpani, a braam at
    the turn; the desk phone rings low and far away, somebody types. The motif on the horns,
    then on the violins."""
    rng = T.rng
    prog = ["C#m", "C#m", "A", "A", "F#m", "F#m", "G#", "G#"] * 2
    tri = {"C#m": ("C#4", 3), "A": ("A3", 4), "F#m": ("F#3", 3), "G#": ("G#3", 4)}
    tick, tock = woodblock(rng, f=2100, decay=0.01), woodblock(rng, f=1600, decay=0.012)
    for bar in range(BARS):
        for st in range(0, 16, 2):
            T.add("clock", T.t(bar, st), tick if st % 4 == 0 else tock, pan=0.45, gain=0.7 + 0.3 * (st % 4 == 0))
    sc = {}
    for bar in range(2, BARS):
        base, t3 = tri[prog[bar]]
        r = hz(base)
        tones = [r, semi(r, t3), semi(r, 7), semi(r, 12)]
        for st in range(16):
            if bar in (7, 15) and st >= 12:
                continue
            f = tones[((0, 1, 2, 1) if bar % 2 == 0 else (0, 2, 3, 2))[st % 4]]
            s = memo(sc, (round(f, 2), st % 2), lambda: strings(rng, [f], 0.7 * T.step_s, kind="spiccato", rel=0.1, players=4,
                                                                 spread=6, decay=0.07, width=0.6, bright=1.2))
            T.add("spic", T.t(bar, st), s, pan=0.25 if st % 2 else -0.15, gain=1.0 if st % 3 == 0 else 0.6)
    proots = {"C#m": "C#2", "A": "A1", "F#m": "F#1", "G#": "G#1"}
    ev = []
    for bar in range(BARS):
        r = hz(proots[prog[bar]])
        for st in range(0, 16, 2 if bar >= 2 else 4):
            if bar in (7, 15) and st >= 12:
                continue
            ev.append(dict(t=T.t(bar, st), f=[r], gate=T.step_s * 1.2, vel=1.0 if st % 4 == 0 else 0.75))
    for e, y in zip(ev, synth(ev, 0.35, wave="saw", sub=0.8, amp=(0.003, 0.15, 0.6, 0.04), fenv=(0.001, 0.08, 0.0, 0.05),
                              cutoff=150, env_oct=1.6, q=1.0, rng=rng)):
        T.add("pulse", e["t"], y)

    k = kick(rng, f0=120, f1=45, atau=0.28, click=0.3, drive=2.0)
    sn = rock_snare(rng, tone=170, decay=0.22)
    for bar in range(4, BARS):
        T.kick_at(T.t(bar, 0), k)
        if bar >= 8:
            T.kick_at(T.t(bar, 10), k, gain=0.7)
        if bar not in (7, 15):
            T.add("snare", T.t(bar, 8), sn)
    tp = [timpani(rng, hz("C#2")) for _ in range(2)]
    for bar in (0, 4, 8, 12):
        T.add("timp", T.t(bar), tp[0])
    for i, st in enumerate(np.arange(8, 16, 0.5)):
        T.add("timp", T.t(15, st), tp[i % 2], gain=0.3 + 0.045 * i)
    for i, st in enumerate((12, 13, 14, 15)):
        T.add("timp", T.t(7, st), tp[i % 2], gain=0.45 + 0.1 * i)
    for bar, ch in ((4, "C#2 G#2 C#3 E3"), (8, "A1 E2 A2 C#3"), (12, "G#1 D#2 G#2 B#2")):
        T.add("brass", T.t(bar), brass(rng, notes(ch), 16 * T.beat_s - 0.2, kind="swell", att=0.5, rel=0.8, low=True,
                                       players=3, bright=0.9))
    T.add("braam", T.t(8), braam(rng, hz("C#2"), 4 * T.beat_s))
    rs = reverse_swell(rng, 2 * T.beat_s)
    T.add("braam", T.t(8) - len(rs), 0.4 * rs[:, 0])

    for bar, st in ((6, 8), (6, 12), (13, 4)):
        T.add("phone", T.t(bar, st), warble(hz("E4"), hz("G4"), 0.5, rate=13.0), pan=-0.5)
    ticks = [key_tick(rng) for _ in range(5)]
    for bar in (9, 10, 13, 14):
        for p in rng.choice(32, 6, replace=False):
            T.add("keys", T.t(bar, p / 2), ticks[rng.integers(5)], pan=0.5 * rng.uniform(-1, 1), gain=0.5 + 0.5 * rng.random())

    motif_on(T, "motif", T.t(5), hz("C#3"), lambda f, d: brass(rng, [f], d, att=0.06, rel=0.5, players=2, bright=0.8),
             pan=-0.15)
    motif_on(T, "motif", T.t(13), hz("C#5"), lambda f, d: strings(rng, [f], d, att=0.05, rel=0.4, players=6, vib=9,
                                                                  bright=1.1), pan=0.15, gain=0.8)

    return dict(spec={
        "kick": dict(lvl=-10), "snare": dict(lvl=-18, verb=0.35), "clock": dict(lvl=-25, verb=0.15),
        "spic": dict(lvl=-14, verb=0.2, duck=0.1), "pulse": dict(lvl=-15, duck=0.3), "timp": dict(lvl=-15, verb=0.3),
        "brass": dict(lvl=-17, verb=0.3, hp=35), "braam": dict(lvl=-15, verb=0.3), "phone": dict(lvl=-27, verb=0.6),
        "keys": dict(lvl=-28), "motif": dict(lvl=-18, verb=0.3, dly=0.15),
    }, t60=2.0, verb_lp=4500, dly_beats=0.75, dly_fb=0.3)


def marketing(T):
    """118 BPM in E major turning sour: marketing's glossy cheer, hollow underneath. A cold FM
    bell arpeggio and a glassy pad over a soft four-on-the-floor with big empty claps; then the
    chords slip into minor colours and the arpeggio sags out of tune, an eerie high choir swells
    in, the beat thins out, low strings creep up. Camera shutters, slide swishes. The motif as a
    bright jingle, later sung slowly by the choir."""
    rng = T.rng
    bright = [("E3 G#3 B3 D#4", "E2"), ("C#3 E3 G#3 B3", "C#2"), ("A2 C#3 E3 G#3", "A1"), ("B2 D#3 F#3 G#3", "B1")]
    sour = [("E3 G3 B3 C4", "E2"), ("C3 E3 G3 B3", "C2"), ("A2 C3 E3 F3", "A1"), ("B2 D#3 F#3 C4", "B1")]

    def chord(bar):
        return (bright if bar < 8 else sour)[(bar // 2) % 4]
    k = kick(rng, f0=140, f1=50, atau=0.2, click=0.15, drive=1.3)
    four_floor(T, k, skip={(b, x) for b in range(12, 16) for x in (1, 2, 3)} | {(7, 3), (11, 3)})
    cl = clap(rng, tail=0.2)
    sh = [hat(rng, decay=0.02, metal=0.2, hp=5000, lp=9000) for _ in range(3)]
    for bar in range(BARS):
        if 2 <= bar < 12:
            for st in (4, 12):
                T.add("clap", T.t(bar, st), cl)
        if 4 <= bar < 12:
            for st in range(2, 16, 4):
                T.add("shaker", T.t(bar, st), sh[rng.integers(3)], pan=0.3)
                T.add("shaker", T.t(bar, st + 1), sh[rng.integers(3)], pan=-0.3, gain=0.4)

    order = (0, 1, 2, 3, 2, 1, 3, 2)
    bc = {}
    for bar in range(BARS):
        tones = notes(chord(bar)[0])
        sag = 2 ** (-25 / 1200) if bar >= 12 else 1.0
        for st in range(16):
            if bar in (7, 15) and st >= 12:
                continue
            f = tones[order[st % 8]] * (4 if st % 8 < 4 else 2) * sag
            b = memo(bc, round(f, 2), lambda: fm_bell(rng, f, 0.5, ratio=3.5, index=1.4, decay=0.25))
            T.add("arp", T.t(bar, st), b, pan=0.4 * np.sin(st * 0.8), gain=0.9 if st % 4 == 0 else 0.6)
    for bar in range(0, BARS, 2):
        T.add("pad", T.t(bar), pad(rng, notes(chord(bar)[0]), 8 * T.beat_s - 0.1, rel=1.2, att=0.6,
                                   cut=(1200, 3500) if bar < 8 else (500, 1400)))
    ev = []
    for bar in range(2, 12):
        r = hz(chord(bar)[1])
        for st in (2, 6, 10, 14):
            if bar in (7, 11) and st >= 12:
                continue
            ev.append(dict(t=T.t(bar, st), f=[r], gate=T.step_s * 1.3, vel=1.0))
    for e, y in zip(ev, synth(ev, 0.35, wave="square", sub=0.6, amp=(0.002, 0.12, 0.5, 0.03), fenv=(0.001, 0.08, 0.0, 0.05),
                              cutoff=320, env_oct=2.0, q=1.2, rng=rng)):
        T.add("bass", e["t"], y)
    T.add("choir", T.t(8), choir(rng, notes("E5 F5 B5"), 16 * T.beat_s, vowels=("i", "e"), att=3.0, rel=1.5))
    T.add("choir", T.t(12), choir(rng, notes("D#5 E5 B5 C6"), 16 * T.beat_s - 0.3, vowels=("e", "i", "u"), att=1.5, rel=1.0))
    T.add("low", T.t(12), strings(rng, notes("E2 C3"), 16 * T.beat_s - 0.2, kind="swell", att=1.0, rel=1.0, players=4,
                                   bright=0.6))

    for bar, st, g in ((2, 6, 1.0), (6, 6, 1.0), (10, 14, 0.9), (14, 6, 1.0)):
        T.add("shutter", T.t(bar, st), shutter(rng), pan=0.5 * rng.uniform(-1, 1), gain=g)
    for bar in (3, 7, 11):
        T.add("swish", T.t(bar, 12), swish(rng, 0.5), pan=-0.4)
    T.add("swish", T.t(5, 2), squeak(rng, 0.3, 1100, 1500), pan=0.5, gain=0.5)

    motif_on(T, "motif", T.t(4), hz("E5"), lambda f, d: fm_bell(rng, f, d + 0.6, ratio=2.0, index=1.5, decay=0.6),
             pan=0.2)
    motif_on(T, "motif", T.t(12), hz("E4"), lambda f, d: choir(rng, [f], d, vowels=("o", "u"), att=0.25, rel=0.8,
                                                               detune=(-9, 0, 9)), scale=2.0, pan=-0.15)

    return dict(spec={
        "kick": dict(lvl=-10), "clap": dict(lvl=-19, verb=0.45), "shaker": dict(lvl=-26),
        "arp": dict(lvl=-17, verb=0.25, dly=0.35, duck=0.15), "pad": dict(lvl=-19, verb=0.3, hp=45, duck=0.2),
        "bass": dict(lvl=-15, duck=0.3), "choir": dict(lvl=-18, verb=0.45, hp=45), "low": dict(lvl=-18, verb=0.2),
        "shutter": dict(lvl=-24, verb=0.4), "swish": dict(lvl=-26, verb=0.3), "motif": dict(lvl=-18, verb=0.3, dly=0.25),
    }, t60=2.4, verb_lp=6000, dly_beats=0.75, dly_fb=0.4)


def service(T):
    """90 BPM in G minor, half-time: customer service, on hold forever. The hold music (a lounge
    electric piano, a soft bass, the motif on the intercom over and over, the queue's pip) plays
    from a worn tape that warps more and more towards the middle of the loop; under it dread
    strings tremble and swell, a slow heartbeat, ring-back tones in the dark."""
    rng = T.rng
    chords = ["G3 Bb3 D4 F4", "C3 Eb3 G3 Bb3 D4", "F3 A3 C4 Eb4", "Bb2 D3 F3 A3"]
    roots = ["G1", "C2", "F1", "Bb1"]
    ev = []
    for bar in range(BARS):
        fs = notes(chords[bar % 4])
        for st, beats, v in ((0, 1.5, 1.0), (6, 0.5, 0.7), (10, 1.25, 0.8)):
            T.add("hold", T.t(bar, st), epiano(rng, fs, beats * T.beat_s, vel=v), gain=v)
        r = hz(roots[bar % 4])
        for st, mult in ((0, 1), (8, 1.5)):
            ev.append(dict(t=T.t(bar, st), f=[r * mult * 2], gate=1.5 * T.beat_s, vel=0.9))
        T.add("hold", T.t(bar, 14), bleep(hz("D6"), 0.05), gain=0.25)
    for e, y in zip(ev, synth(ev, 1.2, wave="saw", sub=0.8, amp=(0.004, 0.3, 0.6, 0.06), fenv=(0.002, 0.15, 0.0, 0.08),
                              cutoff=220, env_oct=1.2, q=0.8, rng=rng)):
        T.add("hold", e["t"], 0.5 * y)
    for bar in range(0, BARS, 2):
        T.add("hold", T.t(bar, 4), voice_line(motif_notes(hz("G4")), T.beat_s, bend=0.4 * (bar >= 8)), gain=0.9)

    for bar, ch in ((0, "G1 D2"), (4, "Eb1 Bb1"), (8, "C2 G2"), (12, "D2 A2")):
        T.add("low", T.t(bar), strings(rng, notes(ch), 16 * T.beat_s - 0.2, kind="swell", att=1.5, rel=1.0, trem=0.5,
                                        players=4, bright=0.6, vib=5))
    for bar, ch in ((4, "G3 Ab3"), (8, "F#3 G3 Ab3"), (12, "D4 Eb4 A4")):
        T.add("clus", T.t(bar), strings(rng, notes(ch), 16 * T.beat_s - 0.2, kind="swell", att=2.0, rel=1.2, trem=0.7,
                                         players=4, bright=0.9, vib=3, width=0.9))
    T.add("high", T.t(8), strings(rng, notes("D6 Eb6"), 32 * T.beat_s - 0.4, att=4.0, rel=2.0, trem=0.3, players=4,
                                   bright=1.3, vib=2, width=1.0))

    heart = taiko(rng, f=50, decay=0.3, slap=0.05, length=1.0)
    for bar in range(2, BARS):
        T.kick_at(T.t(bar, 0), heart)
        T.kick_at(T.t(bar, 3), heart, gain=0.7, duck=False)
        if bar >= 8:
            T.kick_at(T.t(bar, 8), heart, gain=0.8, duck=False)
            T.kick_at(T.t(bar, 11), heart, gain=0.55, duck=False)
    rb = ringback(0.9)
    for bar in (3, 11):
        T.add("ring", T.t(bar, 0), rb, pan=-0.45)
        T.add("ring", T.t(bar, 8), rb, pan=-0.45, gain=0.8)
    pairs = ((650, 1170), (720, 1300), (800, 1430), (880, 1570))
    for st in range(8, 14):
        fa, fb = pairs[rng.integers(4)]
        T.add("ring", T.t(7, st), keytone(fa, fb), pan=0.4, gain=0.7)
    T.add("impact", T.t(8), impact(rng, f0=48, tail=2.5, length=6.0))
    rs = reverse_swell(rng, 3 * T.beat_s)
    T.add("impact", T.t(8) - len(rs), 0.3 * rs)
    motif_on(T, "motif", T.t(12), hz("G2"), lambda f, d: strings(rng, [f], d, att=0.2, rel=0.8, players=4, vib=10,
                                                                bright=0.8), scale=2.0)

    hold = filt(T.buses["hold"], hp=280, lp=3400, circular=True)
    T.buses["hold"] = tape_warp(hold, depth=0.004, cycles=9, flutter=0.0004, swell=2.0)

    return dict(spec={
        "hold": dict(lvl=-17, verb=0.2, dly=0.15), "low": dict(lvl=-17, verb=0.25, hp=35), "clus": dict(lvl=-20, verb=0.35),
        "high": dict(lvl=-25, verb=0.4), "kick": dict(lvl=-12), "ring": dict(lvl=-26, verb=0.5),
        "impact": dict(lvl=-15, verb=0.3), "motif": dict(lvl=-19, verb=0.3),
    }, t60=2.8, verb_lp=4000, dly_beats=0.75, dly_fb=0.35)


def server(T):
    """140 BPM in E minor, a half-time industrial groove: the server room as industrial
    orchestral rock. Dark, double-tracked palm-muted guitars chug a sixteenth-note riff with
    phrygian stabs, a heavy kick and a snare only on three (on two and four in the third
    section), machine percussion up front (struck pipes, relays, a press), a spiccato string
    ostinato, low brass, the rack hum and the fans. The motif on a distorted lead guitar."""
    rng = T.rng
    kit = rock_kit(rng, kick_f=(135, 46), snare_tone=200, hat_base=420)
    for bar in range(BARS):
        sec = bar // 4
        kicks = (0, 8) if sec == 0 else (0, 3, 6, 8, 10, 11)
        for st in kicks:
            T.kick_at(T.t(bar, st), kit["k"], gain=1.0 if st in (0, 8) else 0.8)
        if bar in (10, 11):
            for st in (13, 14, 15):
                T.kick_at(T.t(bar, st), kit["k"], gain=0.7, duck=False)
        if sec >= 1:
            for st in ((4, 12) if sec == 2 else (8,)):
                if bar in (7, 15) and st >= 8:
                    continue
                T.add("snare", T.t(bar, st), kit["s"][st // 12])
        for st in range(0, 16, 2):
            T.add("hat", T.t(bar, st), kit["h"][rng.integers(3)], pan=0.25, gain=(0.5 if sec == 0 else 0.8) * (1 if st % 4 == 0 else 0.7))
    for bar in (4, 8, 12):
        T.add("crash", T.t(bar), kit["cr"])
    for bar in (7, 15):
        tom_fill(T, kit, bar, 12, 0.5)

    gc = {}

    def chug(f, side):
        return memo(gc, ("m", round(f, 2), side), lambda: guitar(rng, f, 0.8 * T.step_s, mute=0.9, rel=0.03, gain=12.0, tone=0.75))

    def hit(f, steps, side):
        return memo(gc, ("o", round(f, 2), steps, side), lambda: guitar(rng, f, steps * T.step_s, rel=0.08, gain=12.0, tone=0.75))
    E = hz("E1")
    riff_a = [(s, "m", 0) for s in (0, 2, 3, 4, 6, 7, 8, 10, 11)] + [(12, "o2", 1), (14, "m", 0), (15, "m", 0)]
    riff_b = [(s, "m", 0) for s in (0, 2, 3, 4, 6)] + [(8, "o3", 3), (11, "m", 0), (12, "o4", -2)]
    for bar in range(2, BARS):
        if bar < 4:
            riff = [(0, "m", 0), (8, "m", 0)]
        else:
            riff = riff_a if bar % 2 == 0 else riff_b
        for st, kind, s in riff:
            if bar in (7, 15) and st >= 12:
                continue
            f = semi(E, s)
            for side, pan in ((0, -0.8), (1, 0.8)):
                sig = chug(f, side) if kind == "m" else hit(f, int(kind[1]), side)
                T.add("gtr", T.t(bar, st), sig, pan=pan, gain=1.0 if kind != "m" or st % 4 == 0 else 0.75)

    sc = {}
    fig = notes("E4 B4 G4 B4 F#4 B4 G4 B4")
    for bar in range(4, BARS):
        for i, f in enumerate(fig):
            if bar in (7, 15) and i >= 6:
                continue
            for mult, g, pan in ((1, 1.0, -0.3), (2, 0.6, 0.3)) if bar >= 8 else ((1, 1.0, -0.3),):
                ff = f * mult
                s = memo(sc, (round(ff, 2), i % 2), lambda: strings(rng, [ff], 1.4 * T.step_s, kind="spiccato", rel=0.1,
                                                                    players=4, decay=0.09, bright=1.2))
                T.add("spic", T.t(bar, 2 * i), s, pan=pan, gain=g * (1.0 if i % 4 == 0 else 0.7))
    for bar, ch in ((4, "E2 B2 E3"), (8, "E2 B2 E3 G3"), (12, "C2 G2 C3 E3"), (14, "D2 A2 D3 F#3")):
        T.add("brass", T.t(bar), brass(rng, notes(ch), 2 * T.beat_s, kind="stab", decay=0.5, rel=0.5, low=True, bright=1.2))

    pipes = [metal_hit(rng, f=f, decay=0.45) for f in (310.0, 465.0)]
    for bar in range(BARS):
        for i, st in enumerate((2, 14) if bar % 2 == 0 else (6, 14)):
            T.add("metal", T.t(bar, st), pipes[(bar + i) % 2], pan=0.5 * (-1) ** i, gain=0.8)
    rc = [relay_click(rng, ping=2600 + 700 * rng.random()) for _ in range(3)]
    for bar in range(BARS):
        for st in rng.choice(16, 4, replace=False):
            T.add("relay", T.t(bar, st), rc[rng.integers(3)], pan=rng.uniform(-0.6, 0.6), gain=0.5 + 0.5 * rng.random())
    press = printer_clunk(rng, big=True)
    for bar in range(1, BARS, 2):
        T.add("relay", T.t(bar, 7), press, pan=-0.4, gain=1.4)

    hum = circ_tone(T.N, 50.0, (1.0, 0.7, 0.45, 0.25, 0.12))
    T.add_loop("hum", hum)
    fan = moving_noise(rng, T.N, 650 * 2 ** (0.8 * lfo(T.N, 2) + 0.3 * lfo(T.N, 5, 1.0)), 250, 2500, bands=7)
    T.add_loop("fan", fan)

    for bar, tonic in ((8, "E3"), (12, "B3")):
        motif_on(T, "motif", T.t(bar), hz(tonic), lambda f, d: guitar(rng, f, d, chord=(0,), gain=7.0, rel=0.25, vib=14,
                                                                     tone=1.15), pan=0.1)

    return dict(spec={
        "kick": dict(lvl=-9), "snare": dict(lvl=-15, verb=0.2), "hat": dict(lvl=-24), "crash": dict(lvl=-22, verb=0.1),
        "tom": dict(lvl=-17, verb=0.2), "gtr": dict(lvl=-15, duck=0.2), "spic": dict(lvl=-18, verb=0.2),
        "brass": dict(lvl=-17, verb=0.25), "metal": dict(lvl=-18, verb=0.3), "relay": dict(lvl=-22, verb=0.1),
        "hum": dict(lvl=-24, hp=45, duck=0.5), "fan": dict(lvl=-27), "motif": dict(lvl=-16, verb=0.25, dly=0.2),
    }, t60=1.6, verb_lp=4500, dly_beats=0.75, dly_fb=0.3)


def board(T):
    """92 BPM in C minor, stately and heavy: the boardroom. A brass chorale, timpani on one and
    three with rolls into each phrase, low strings marching in eighths, a light snare, a low
    choir under the second half; the wall clock, the gavel and a great impact. The motif on the
    horns, then on the trumpets."""
    rng = T.rng
    chords = ["C3 G3 C4 Eb4", "Ab2 Eb3 Ab3 C4", "F2 C3 F3 Ab3", "G2 D3 G3 B3",
              "C3 G3 C4 Eb4", "Db3 Ab3 Db4 F4", "Bb2 F3 Bb3 Db4", "G2 D3 F3 B3",
              "C3 Eb3 G3 C4 Eb4", "Ab2 C3 Eb3 Ab3 C4", "Db3 F3 Ab3 Db4 F4", "G2 B2 D3 G3 D4",
              "F2 C3 F3 Ab3 C4", "Db3 Ab3 Db4 F4", "G2 D3 G3 B3 F4", "G2 D3 Ab3 B3"]
    for bar, ch in enumerate(chords):
        fs = notes(ch)
        d = 4 * T.beat_s - 0.05
        T.add("brass", T.t(bar), brass(rng, fs[:2], d, att=0.12, rel=0.6, low=True, players=3, bright=0.8 + 0.3 * (bar >= 4)),
              gain=0.8 if bar < 4 else 1.0)
        if bar >= 4:
            T.add("brass", T.t(bar), brass(rng, fs[2:], d, att=0.15, rel=0.6, players=3, bright=0.9), gain=0.85)
        if bar >= 8:
            T.add("brass", T.t(bar), brass(rng, [2 * fs[-1]], d, att=0.2, rel=0.6, players=2, bright=1.1), gain=0.6)
        r = fs[0] / 2
        for i in range(8):
            if bar in (7, 15) and i >= 6:
                continue
            T.add("low", T.t(bar, 2 * i), strings(rng, [r, 2 * r], 1.6 * T.step_s, kind="spiccato", decay=0.18, rel=0.12,
                                                   players=3, bright=0.8), gain=1.0 if i % 2 == 0 else 0.7)

    tc = {}
    for bar, ch in enumerate(chords):
        root = fold(notes(ch)[0], hz("D2"), hz("D3"))
        for st, f, g in ((0, root, 1.0), (8, fold(semi(root, 7), hz("D2"), hz("D3")), 0.7)):
            if bar in (7, 15) and st == 8:
                continue
            tp = memo(tc, round(f, 2), lambda: timpani(rng, f, decay=1.2))
            T.add("timp", T.t(bar, st), tp, gain=g)
    rolls = [timpani(rng, hz("G2"), decay=0.6, length=1.5, soft=True) for _ in range(2)]
    for bar, start in ((3, 12), (7, 8), (11, 12), (15, 8)):
        sts = np.arange(start, 16, 0.5)
        for i, st in enumerate(sts):
            T.add("timp", T.t(bar, st), rolls[i % 2], gain=0.25 + 0.6 * i / len(sts))
    sn = rock_snare(rng, tone=230, decay=0.1)
    for bar in range(8, BARS):
        for st, g in ((12, 0.6), (14, 0.8), (15, 0.5)):
            T.add("snare", T.t(bar, st), sn, pan=0.2, gain=g)
    tick = woodblock(rng, f=1300, decay=0.012)
    for bar in range(BARS):
        for st in (0, 4, 8, 12):
            T.add("clock", T.t(bar, st), tick, pan=-0.5, gain=0.8 if st else 1.0)
    gavel = woodblock(rng, f=180, decay=0.05, thud=1.0)
    for bar in (0, 8):
        T.add("gavel", T.t(bar), gavel)
    T.add("impact", T.t(8), impact(rng, f0=45, tail=2.5, length=6.0))
    for bar, ch, vv in ((8, "C3 G3 Eb4", ("o", "u")), (12, "F2 C3 Ab3", ("u", "o"))):
        T.add("choir", T.t(bar), choir(rng, notes(ch), 16 * T.beat_s - 0.3, vowels=vv, att=2.0, rel=1.5))

    motif_on(T, "motif", T.t(4), hz("C4"), lambda f, d: brass(rng, [f], d, att=0.08, rel=0.5, players=3, bright=1.0),
             scale=2.0, pan=-0.15)
    motif_on(T, "motif", T.t(12), hz("C5"), lambda f, d: brass(rng, [f], d, att=0.05, rel=0.5, players=3, bright=1.3,
                                                               spread=4), scale=2.0, pan=0.15)

    return dict(spec={
        "brass": dict(lvl=-14, verb=0.35, hp=35), "low": dict(lvl=-15, verb=0.2), "timp": dict(lvl=-12, verb=0.3),
        "snare": dict(lvl=-22, verb=0.35), "clock": dict(lvl=-26, verb=0.2), "gavel": dict(lvl=-18, verb=0.4),
        "impact": dict(lvl=-15, verb=0.3), "choir": dict(lvl=-20, verb=0.4, hp=45), "motif": dict(lvl=-15, verb=0.35),
    }, t60=2.8, verb_lp=4200, dly_beats=0.75, dly_fb=0.3)


def cloud(T):
    """150 BPM in F# minor: the cloud, the most intense office floor, driving orchestral rock.
    Rock drums with crashes and tom fills, a double-tracked guitar riff, a sixteenth-note string
    ostinato, brass stabs, a choir on the climax, upload chirps that glitch; the motif on
    trumpets and strings together."""
    rng = T.rng
    kit = rock_kit(rng, kick_f=(140, 50), snare_tone=190, hat_base=400)
    prog = ["F#m", "F#m", "D", "D", "A", "A", "E", "E", "F#m", "F#m", "D", "D", "Bm", "Bm", "C#", "C#"]
    groot = {"F#m": "F#1", "D": "D2", "A": "A1", "E": "E1", "Bm": "B1", "C#": "C#2"}
    upper = {"F#m": ("F#4", 3), "D": ("D4", 4), "A": ("A3", 4), "E": ("E4", 4), "Bm": ("B3", 3), "C#": ("C#4", 4)}
    for bar in range(BARS):
        sec = bar // 4
        if sec == 0:
            kicks, snares = (0, 6), (8,)
        else:
            kicks, snares = ((0, 6, 8, 11, 14) if sec != 2 else (0, 3, 6, 8, 10, 11, 14)), (4, 12)
        for st in kicks:
            T.kick_at(T.t(bar, st), kit["k"], gain=1.0 if st in (0, 8) else 0.8)
        for st in snares:
            if bar in (7, 15) and st >= 8:
                continue
            T.add("snare", T.t(bar, st), kit["s"][st % 2])
        for st in range(0, 16, 2):
            T.add("hat", T.t(bar, st), kit["oh"] if st == 14 and sec >= 1 else kit["h"][rng.integers(3)], pan=0.3,
                  gain=0.9 if st % 4 == 0 else 0.6)
    for bar in (0, 4, 8, 10, 12):
        T.add("crash", T.t(bar), kit["cr"], pan=-0.2 if bar % 8 else 0.2)
    tom_fill(T, kit, 7, 8, 1.0)
    tom_fill(T, kit, 15, 12, 0.5)

    gc = {}
    for bar in range(BARS):
        r = hz(groot[prog[bar]])
        for st in (0, 1, 3, 6, 7, 9, 12, 14) if bar >= 2 else (0, 6, 8, 14):
            if bar in (7, 15) and st >= 8:
                continue
            opened = st == 0 and bar % 2 == 0 and bar >= 2
            for side, pan in ((0, -0.85), (1, 0.85)):
                key = ("o" if opened else "m", round(r, 2), side)
                sig = memo(gc, key, lambda: guitar(rng, r, (3 if opened else 0.8) * T.step_s, mute=0.0 if opened else 0.85,
                                                   rel=0.06 if opened else 0.03, gain=11.0))
                T.add("gtr", T.t(bar, st), sig, pan=pan, gain=1.0 if (opened or st in (6, 12)) else 0.75)
        if bar >= 4 and bar % 2 == 1:
            for side, pan in ((0, -0.85), (1, 0.85)):
                key = ("s", round(r, 2), side)
                sig = memo(gc, key, lambda: guitar(rng, semi(r, 3), 2 * T.step_s, rel=0.05, gain=11.0))
                T.add("gtr", T.t(bar, 10), sig, pan=pan)

    sc = {}
    for bar in range(2, BARS):
        base, t3 = upper[prog[bar]]
        r = hz(base)
        tones = [r, semi(r, 7), semi(r, 12), semi(r, t3 + 12)]
        pat = (0, 1, 2, 1) if bar % 2 == 0 else (0, 1, 3, 2)
        for st in range(16):
            if bar in (7, 15) and st >= 12:
                continue
            f = tones[pat[st % 4]]
            for mult, g, pan in ((1, 1.0, -0.3), (2, 0.55, 0.35)) if bar >= 8 else ((1, 1.0, -0.3),):
                ff = f * mult
                s = memo(sc, (round(ff, 2), st % 2), lambda: strings(rng, [ff], 0.7 * T.step_s, kind="spiccato", rel=0.08,
                                                                     players=4, decay=0.06, bright=1.25))
                T.add("spic", T.t(bar, st), s, pan=pan, gain=g * (1.0 if st % 4 == 0 else 0.65))
    bc = {}
    for bar in range(4, BARS):
        base, t3 = upper[prog[bar]]
        r = hz(base) / 2
        ch = [r, semi(r, 7), semi(r, 12), semi(r, 12 + t3)]
        for st in ((10, 14) if bar < 8 else (0, 6, 10, 14)):
            if bar in (7, 15) and st >= 8:
                continue
            b = memo(bc, (round(r, 2), st), lambda: brass(rng, ch, 1.2 * T.step_s, kind="stab", decay=0.16, rel=0.2,
                                                          bright=1.3, players=3))
            T.add("brass", T.t(bar, st), b, gain=1.0 if st in (0, 10) else 0.8)
    for bar in range(8, BARS, 2):
        base, t3 = upper[prog[bar]]
        r = hz(base) / 2
        T.add("choir", T.t(bar), choir(rng, [r, semi(r, 7), semi(r, 12 + t3), semi(r, 19)], 8 * T.beat_s - 0.1,
                                       vowels=("a", "o"), att=0.4, rel=0.8))
    for bar in (0, 8):
        rs = reverse_swell(rng, 2 * T.beat_s)
        T.add("fx", T.t(bar) - len(rs), rs)
    for bar in (2, 5, 9, 13):
        for st in rng.choice(16, 3, replace=False):
            f0 = rng.uniform(600, 1400)
            T.add("data", T.t(bar, st), sweep_bleep(f0, f0 * 2.5, 0.06), pan=rng.uniform(-0.7, 0.7))
    ev = []
    for bar in range(BARS):
        ev.append(dict(t=T.t(bar), f=[hz(groot[prog[bar]])], gate=4 * T.beat_s - 0.05, vel=1.0))
    for e, y in zip(ev, synth(ev, 4 * T.beat_s + 0.1, wave="saw", sub=1.0, amp=(0.01, 0.4, 0.8, 0.05),
                              fenv=(0.001, 0.2, 0.0, 0.05), cutoff=90, env_oct=1.0, q=0.7, rng=rng)):
        T.add("sub", e["t"], y)

    for bar, tonic in ((8, "F#4"), (12, "C#5")):
        motif_on(T, "motif", T.t(bar), hz(tonic), lambda f, d: brass(rng, [f], d, att=0.04, rel=0.4, players=3, bright=1.3),
                 scale=2.0, pan=-0.1)
        motif_on(T, "motif", T.t(bar), hz(tonic), lambda f, d: strings(rng, [f], d, att=0.04, rel=0.4, players=5, vib=10,
                                                                       bright=1.2), scale=2.0, pan=0.2, gain=0.7)

    def crush(out):
        for bar, beats in ((7, 1), (15, 2)):
            glitch(out, T.t(bar, 16 - 4 * beats), int(beats * T.spb), rng)

    return dict(spec={
        "kick": dict(lvl=-8), "snare": dict(lvl=-14, verb=0.2), "hat": dict(lvl=-23), "crash": dict(lvl=-20, verb=0.1),
        "tom": dict(lvl=-16, verb=0.2), "gtr": dict(lvl=-12, duck=0.15), "spic": dict(lvl=-17, verb=0.2),
        "brass": dict(lvl=-16, verb=0.25), "choir": dict(lvl=-18, verb=0.35, hp=45), "data": dict(lvl=-26, dly=0.3),
        "sub": dict(lvl=-19, duck=0.4), "fx": dict(lvl=-23), "motif": dict(lvl=-14, verb=0.3),
    }, t60=1.8, verb_lp=4500, dly_beats=0.75, dly_fb=0.3, pre_fx=crush)


def upper(T):
    """88 BPM in E minor, half-time: the top floor, the first step out of the office. Somber and
    wide: slow strings, a felted low piano note now and then, a far-off drum every four bars, the
    lift's chime, the shaft humming, a little wind. The motif on a lone cello."""
    rng = T.rng
    chords = ["E2 B2 G3 D4 F#4", "C2 G2 E3 B3 D4", "A1 E2 C3 G3 B3", "B1 F#2 D#3 A3 E4",
              "G2 D3 B3 F#4", "C2 G2 E3 B3", "A1 E2 C3 G3 D4", "B1 F#2 D#3 F#3 B3"]
    for i, ch in enumerate(chords):
        T.add("str", T.t(2 * i), strings(rng, notes(ch), 8 * T.beat_s, att=1.8, rel=3.0, players=5, spread=9, vib=8,
                                          bright=0.75, width=0.95))
    line = [(0, 0, "E3"), (1, 8, "B2"), (2, 0, "C3"), (3, 4, "G2"), (4, 0, "A2"), (5, 8, "E2"), (6, 0, "B2"),
            (7, 10, "F#2"), (8, 0, "G2"), (9, 6, "D3"), (10, 0, "C3"), (11, 8, "G2"), (12, 0, "A2"), (13, 4, "C3"),
            (14, 0, "B2"), (15, 6, "D#3")]
    for bar, st, n in line:
        T.add("piano", T.t(bar, st), piano(rng, hz(n), 3.0, vel=0.8 + 0.2 * (st == 0)), pan=-0.2)
    dr = taiko(rng, f=55, decay=1.0, slap=0.1, length=3.0)
    for bar, st in ((0, 0), (4, 0), (8, 0), (12, 0), (12, 10)):
        T.add("drum", T.t(bar, st), dr, gain=1.0 if st == 0 else 0.6)
    for bar in (6, 14):
        T.add("chime", T.t(bar, 0), fm_bell(rng, hz("B5"), 3.0, ratio=3.5, index=1.2, decay=1.2), pan=0.5)
        T.add("chime", T.t(bar, 4), fm_bell(rng, hz("G5"), 3.5, ratio=3.5, index=1.2, decay=1.4), pan=0.5)
    T.add_loop("hum", drone(rng, T.N, hz("E2"), beat=0.3, cuts=(160, 600), cycles=2))
    centre = 600 * 2 ** (1.0 * lfo(T.N, 3) + 0.4 * lfo(T.N, 7, 2.0))
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 3 * np.arange(T.N) / T.N)) ** 1.5
    T.add_loop("wind", moving_noise(rng, T.N, centre, 250, 2000, bands=7) * swell[:, None])
    for bar, tonic in ((4, "E3"), (12, "B2")):
        motif_on(T, "motif", T.t(bar), hz(tonic), lambda f, d: strings(rng, [f], d, att=0.15, rel=1.0, players=2, spread=4,
                                                                      vib=14, bright=0.9, width=0.2), scale=2.0, pan=0.15)

    return dict(spec={
        "str": dict(lvl=-14, verb=0.4, hp=35), "piano": dict(lvl=-18, verb=0.45), "drum": dict(lvl=-16, verb=0.6),
        "chime": dict(lvl=-23, verb=0.55, dly=0.3), "hum": dict(lvl=-25, hp=45), "wind": dict(lvl=-28, hp=45),
        "motif": dict(lvl=-16, verb=0.4),
    }, t60=3.5, verb_lp=4000, dly_beats=1.5, dly_fb=0.35)


def ascent(T):
    """100 BPM in D minor: the roof, wind and a long way up. Violas pulse softly in eighths, wide
    strings swell over a low pedal, toms beat like a heart, high violins shimmer; far away a
    lone horn calls the motif."""
    rng = T.rng
    chords = [("D2 A2 F3 C4 E4", "F3 A3"), ("Bb1 F2 D3 A3 E4", "D3 F3"), ("G1 D2 Bb2 F3 A3", "Bb3 D4"),
              ("A1 E2 C#3 G3 E4", "C#4 E4")]
    for ci, (ch, _) in enumerate(chords):
        T.add("str", T.t(4 * ci), strings(rng, notes(ch), 16 * T.beat_s, kind="swell", att=2.0, rel=2.5, players=5,
                                           bright=0.8, width=0.9, vib=7))
    vc = {}
    for bar in range(4, BARS):
        a, b = notes(chords[bar // 4][1])
        for i in range(8):
            if bar == 15 and i >= 4:
                continue
            f = (a, b)[i % 2]
            s = memo(vc, round(f, 2), lambda: strings(rng, [f], 1.5 * T.step_s, kind="spiccato", decay=0.1, rel=0.12,
                                                     players=3, bright=0.8))
            T.add("viola", T.t(bar, 2 * i), s, pan=0.3, gain=0.8 if i % 4 == 0 else 0.55)
    heart = taiko(rng, f=110, decay=0.35, slap=0.15, length=1.2)
    for bar in range(8, BARS):
        for st, g in ((0, 1.0), (3, 0.7)) + (((8, 0.8), (11, 0.55)) if bar >= 12 else ()):
            T.add("heart", T.t(bar, st), heart, gain=g)
    T.add("shimmer", T.t(8), strings(rng, notes("A5 E6"), 32 * T.beat_s - 0.4, att=3.0, rel=2.5, trem=0.2, vib=4,
                                      bright=1.3, players=6, width=1.0))
    T.add_loop("pedal", drone(rng, T.N, hz("D2"), beat=0.2, cuts=(200, 800), cycles=1))
    centre = 900 * 2 ** (1.3 * lfo(T.N, 2) + 0.5 * lfo(T.N, 5, 1.0))
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 4 * np.arange(T.N) / T.N)) ** 1.5
    T.add_loop("wind", moving_noise(rng, T.N, centre, 250, 3000, bands=8) * (0.3 + 0.7 * swell)[:, None])
    for bar, tonic in ((4, "D4"), (12, "A4")):
        motif_on(T, "horn", T.t(bar, 2), hz(tonic), lambda f, d: brass(rng, [f], d, att=0.12, rel=0.9, players=2, spread=3,
                                                                     bright=0.6), scale=2.0, pan=-0.35)

    return dict(spec={
        "str": dict(lvl=-15, verb=0.35, hp=35), "viola": dict(lvl=-19, verb=0.25, dly=0.15), "heart": dict(lvl=-14, verb=0.3),
        "shimmer": dict(lvl=-24, verb=0.5), "pedal": dict(lvl=-24, hp=45), "wind": dict(lvl=-23, hp=45),
        "horn": dict(lvl=-18, verb=0.55, dly=0.3),
    }, t60=3.0, verb_lp=4500, dly_beats=0.75, dly_fb=0.4)


def strato(T):
    """92 BPM, half-time, in B minor with a raised fourth: the stratosphere office, thin air.
    Glassy bells in the distance, high string harmonics, a faint choir, a sub that breathes,
    radio crackle; no drums. The motif on the glass bells, slowed down."""
    rng = T.rng
    scale = notes("B4 C#5 D5 E#5 F#5 A5 B5 C#6")
    bc = {}

    def glass(f, d=3.0):
        return memo(bc, (round(f, 2), round(d, 2)), lambda: fm_bell(rng, f, d, ratio=5.04, index=1.3, decay=1.8, idecay=0.2))
    for bar in range(BARS):
        if bar in (4, 5, 12, 13):
            continue
        for st in sorted(rng.choice(8, int(rng.integers(2, 4)), replace=False)):
            T.add("bell", T.t(bar, 2 * st), glass(scale[rng.integers(len(scale))]), pan=rng.uniform(-0.7, 0.7),
                  gain=0.6 + 0.4 * rng.random())
    for bar, ch in ((0, "B5 F#6"), (8, "C#6 F#6")):
        T.add("high", T.t(bar), strings(rng, notes(ch), 32 * T.beat_s - 0.4, att=3.0, rel=4.0, players=6, spread=5, vib=3,
                                         bright=1.5, trem=0.15, width=1.0))
    for bar, ch, vv in ((0, "B2 F#3 D4", ("u", "o")), (8, "G2 D3 B3 C#4", ("o", "u"))):
        T.add("choir", T.t(bar), choir(rng, notes(ch), 32 * T.beat_s - 0.5, vowels=vv, att=4.0, rel=3.0, breath=0.12))
    for bar in range(0, BARS, 2):
        T.add("sub", T.t(bar), subnote(hz("B1") if bar % 8 < 4 else hz("G1"), 8 * T.beat_s - 0.8, att=1.5, rel=1.5))
    radio = crackle(rng, T.N, rate=12.0)
    T.add_loop("radio", radio * T.gate([(T.t(b), 4 * T.beat_s) for b in (2, 3, 6, 10, 11, 14)], att=0.3, rel=0.5))
    T.add("metal", T.t(8), metal_hit(rng, f=620, decay=3.0), pan=-0.3)
    for bar, tonic in ((4, "B5"), (12, "F#5")):
        motif_on(T, "motif", T.t(bar), hz(tonic), lambda f, d: glass(f, d + 2.5), scale=2.0, pan=0.25)

    return dict(spec={
        "bell": dict(lvl=-19, verb=0.6, dly=0.35), "high": dict(lvl=-20, verb=0.5), "choir": dict(lvl=-20, verb=0.5, hp=45),
        "sub": dict(lvl=-19), "radio": dict(lvl=-30), "metal": dict(lvl=-24, verb=0.6),
        "motif": dict(lvl=-17, verb=0.55, dly=0.3),
    }, t60=4.0, verb_lp=6000, dly_beats=1.5, dly_fb=0.4, lp=10000, lp_order=2)


def orbit(T):
    """96 BPM around F#, whole-tone: the orbit, weightless and lonely. Bowed metal swells, a sub
    that pulses slowly, low strings in a bare tritone, plucked notes in threes against fours,
    satellites passing, a beacon; a muted horn calls the motif across the dark."""
    rng = T.rng
    for bar, n in ((0, "F#3"), (4, "C4"), (8, "E4"), (12, "A#3")):
        T.add("metal", T.t(bar), bowed_metal(rng, hz(n), 16 * T.beat_s - 1.0, rel=3.0), pan=0.3 * (-1) ** (bar // 4))
    for bar in range(4, BARS):
        for st in (0, 8):
            T.add("sub", T.t(bar, st), subnote(hz("F#1"), 0.45, att=0.08, rel=0.6), gain=1.0 if st == 0 else 0.7)
    for bar in (0, 8):
        T.add("low", T.t(bar), strings(rng, notes("F#1 C2"), 32 * T.beat_s - 0.5, kind="swell", att=3.0, rel=2.0,
                                        players=4, bright=0.5, vib=5))
    wt = notes("F#3 G#3 A#3 C4 D4 E4")
    pc = {}
    i = 0
    for step in range(8 * 16, 16 * 16, 3):
        f = wt[i % 6] * (2 if (i // 6) % 2 else 1)
        p = memo(pc, round(f, 2), lambda: strings(rng, [f], 0.25, kind="pizz", rel=0.4, players=2, decay=0.3, width=0.3))
        T.add("pizz", T.t(0, step), p, pan=0.5 * np.sin(i * 0.7), gain=0.6 + 0.4 * (i % 4 == 0))
        i += 1
    for bar, f in ((3, 1800.0), (10, 1400.0)):
        T.add("sat", T.t(bar), doppler(rng, f, 12 * T.beat_s, drop=4.0))
    for bar in range(0, BARS, 2):
        T.add("beacon", T.t(bar), bleep(hz("A#5"), 0.06), pan=0.4)
    for bar, st in ((5, 6), (13, 10)):
        T.add("hit", T.t(bar, st), metal_hit(rng, f=880, decay=2.0), pan=-0.4)
    for bar, tonic in ((6, "F#3"), (14, "C4")):
        motif_on(T, "horn", T.t(bar), hz(tonic), lambda f, d: brass(rng, [f], d, att=0.15, rel=1.0, players=2, spread=3,
                                                                  bright=0.45), scale=2.0, pan=0.2)

    return dict(spec={
        "metal": dict(lvl=-17, verb=0.45, hp=45), "sub": dict(lvl=-16), "low": dict(lvl=-19, verb=0.3),
        "pizz": dict(lvl=-21, verb=0.4, dly=0.4), "sat": dict(lvl=-25, verb=0.3), "beacon": dict(lvl=-26, dly=0.5),
        "hit": dict(lvl=-24, verb=0.6), "horn": dict(lvl=-18, verb=0.55, dly=0.3),
    }, t60=4.0, verb_lp=4500, dly_beats=1.5, dly_fb=0.45)


def deep(T):
    """90 BPM in D minor, mostly without a beat: deep space, dark ambient horror. Beating
    drones and a rumble, bowed metal, impacts with long tails, a braam, a low choir cluster,
    whispers, tones that bend away, a slow heartbeat; the motif slowed down and bent downwards
    like a ghost of itself."""
    rng = T.rng
    T.add_loop("drone", drone(rng, T.N, hz("D2"), beat=0.2, cuts=(140, 700), cycles=2)
               + 0.5 * drone(rng, T.N, hz("A2"), beat=0.35, cuts=(220, 900), cycles=3, ph=1.0))
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 2 * np.arange(T.N) / T.N + 0.6)) ** 2
    T.add_loop("rumble", circ_noise(rng, T.N, ch=2, lp=150, hp=30, order=3, peaks=((55, 8.0, 3.0),)) * (0.3 + 0.7 * swell)[:, None])
    for bar in (0, 8):
        T.add("impact", T.t(bar), impact(rng, f0=42, tail=3.0, length=8.0))
    T.add("impact", T.t(12), braam(rng, hz("D1"), 4 * T.beat_s, rel=2.5), gain=0.9)
    for bar, n in ((2, "Eb4"), (10, "A3")):
        T.add("metal", T.t(bar), bowed_metal(rng, hz(n), 12 * T.beat_s, rel=3.0), pan=0.4 * (-1) ** (bar // 8))
    for bar, (a, b) in ((5, ("D5", "C#5")), (13, ("Bb4", "A4"))):
        T.add("eerie", T.t(bar, 2), eerie(rng, hz(a), hz(b), 8 * T.beat_s), pan=rng.uniform(-0.6, 0.6))
    T.add("choir", T.t(4), choir(rng, notes("D3 Eb3 A3"), 32 * T.beat_s - 0.5, vowels=("u", "o", "u"), att=3.0, rel=3.0,
                                 breath=0.1))
    for bar, bars, pan in ((9, 3, -0.6), (13, 2, 0.6)):
        T.add("whisper", T.t(bar), whisper(rng, bars * 4 * T.beat_s), pan=pan)
    heart = taiko(rng, f=44, decay=0.4, slap=0.0, length=1.4)
    for bar in range(4, BARS, 2):
        T.add("heart", T.t(bar), heart)
        T.add("heart", T.t(bar, 3), heart, gain=0.7)
    for bar, tonic in ((6, "D4"), (14, "A3")):
        ghost = voice_line(motif_notes(hz(tonic), 2.0), T.beat_s, tinny=False, detune=32, wow=30, bend=1.2, glide=0.1, tail=1.2)
        T.add("motif", T.t(bar), vowel(ghost, "u"), pan=0.25)

    return dict(spec={
        "drone": dict(lvl=-18, hp=45), "rumble": dict(lvl=-22, hp=45), "impact": dict(lvl=-14, verb=0.4),
        "metal": dict(lvl=-19, verb=0.5), "eerie": dict(lvl=-22, verb=0.6, dly=0.3), "choir": dict(lvl=-19, verb=0.5, hp=45),
        "whisper": dict(lvl=-25, verb=0.5), "heart": dict(lvl=-15, verb=0.3), "motif": dict(lvl=-20, verb=0.55, dly=0.3),
    }, t60=4.0, verb_lp=3500, dly_beats=1.5, dly_fb=0.45, lp=10000, lp_order=2)


def conclave(T):
    """90 BPM in D phrygian: the congregation of the elder Greats, a ritual. Taiko drums that
    gather from one big drum into an ensemble, sticks on the rims, a choir morphing between
    vowels, the motif chanted by low and high voices (with a fifth the last time), a gong, a
    beating drone, a braam, low brass rising at the end."""
    rng = T.rng
    big = taiko(rng, f=60, decay=1.0, slap=0.35, length=2.5)
    mids = [taiko(rng, f=f, decay=0.45, slap=0.5, length=1.2) for f in (92.0, 108.0, 128.0)]
    pats = {0: (6,), 1: (3, 6, 8, 11, 14), 2: (2, 3, 6, 7, 8, 10, 11, 12, 14, 15), 3: tuple(range(16))}
    for bar in range(BARS):
        sec = bar // 4
        T.kick_at(T.t(bar, 0), big)
        if sec >= 1:
            T.kick_at(T.t(bar, 10), big, gain=0.7, duck=False)
        for st in pats[sec]:
            if bar == 15 and st >= 8:
                continue
            T.add("taiko", T.t(bar, st), mids[(st + bar) % 3], pan=0.5 * np.sin(st * 1.3),
                  gain=(1.0 if st % 4 == 0 else 0.6) * (0.75 if sec == 3 and st % 2 else 1.0))
    for i, st in enumerate(np.arange(8, 16, 0.5)):
        T.add("taiko", T.t(15, st), mids[i % 3], pan=0.3 * (-1) ** i, gain=0.35 + 0.04 * i)
    stick = woodblock(rng, f=2000, decay=0.008)
    for bar in range(4, BARS):
        for st in range(0, 16, 2):
            T.add("stick", T.t(bar, st), stick, pan=-0.4 + 0.8 * rng.random(), gain=0.3 + 0.4 * rng.random())
    for bar in (0, 8):
        T.add("gong", T.t(bar), gong(rng, hz("A2"), 9.0), pan=-0.1)
    chords = [(["D3", "A3", "D4", "F4"], ("o", "a", "o")), (["Eb3", "G3", "Bb3", "Eb4"], ("a", "e")),
              (["C3", "G3", "C4", "Eb4"], ("u", "o", "a")), (["D3", "A3", "C#4", "F4"], ("o", "u"))]
    for ci, (ns, vv) in enumerate(chords):
        T.add("choir", T.t(4 * ci), choir(rng, notes(" ".join(ns)), 16 * T.beat_s, vowels=vv, rel=3.0, att=2.0))
    T.add_loop("drone", drone(rng, T.N, hz("D2"), harm=(1.0, 0.5, 0.35, 0.2, 0.12), beat=0.35, cuts=(300, 900), cycles=2))
    for bar in (4, 8, 12):
        for tonic, vv, pan, g in (("D4", "o", 0.15, 1.0), ("D3", "u", -0.15, 0.7)) + ((("A3", "a", 0.4, 0.6),) if bar == 12 else ()):
            chant = voice_line(motif_notes(hz(tonic), 2.0), T.beat_s, tinny=False, detune=18, wow=25, bend=1.5 if bar == 12 else 0.5,
                               glide=0.12, tail=1.2)
            T.add("chant", T.t(bar), vowel(chant, vv), pan=pan, gain=g)
    T.add("braam", T.t(8), braam(rng, hz("D1"), 4 * T.beat_s, rel=2.0))
    T.add("brass", T.t(12), brass(rng, notes("D2 Eb2 A2"), 16 * T.beat_s - 0.3, kind="swell", att=1.0, rel=0.6, low=True,
                                  players=3, bright=1.0))

    return dict(spec={
        "kick": dict(lvl=-10, verb=0.3), "taiko": dict(lvl=-14, verb=0.3), "stick": dict(lvl=-25, verb=0.3),
        "gong": dict(lvl=-20, verb=0.4), "choir": dict(lvl=-15, verb=0.4, hp=45, duck=0.1), "drone": dict(lvl=-22, hp=45, duck=0.3),
        "chant": dict(lvl=-17, verb=0.5, dly=0.2), "braam": dict(lvl=-16, verb=0.4), "brass": dict(lvl=-19, verb=0.4),
    }, t60=4.0, verb_lp=3500, dly_beats=0.75, dly_fb=0.45, lp=9000, lp_order=2)


def boss(T):
    """156 BPM in G minor: boss rooms, intense orchestral rock. Driving drums with a double-time
    section in the middle, double-tracked guitars in sixteenths with open power-chord hits, brass
    stabs on the off-beats, a sixteenth-note string ostinato, braams on the big downbeats. The
    motif as a figure of brass stabs, and high on the strings."""
    rng = T.rng
    kit = rock_kit(rng, kick_f=(150, 50), snare_tone=195, hat_base=430)
    roots = ["G1", "G1", "Ab1", "G1", "G1", "Bb1", "Ab1", "G1", "C2", "C2", "Bb1", "Ab1", "G1", "G1", "Ab1", "F#1"]
    for bar in range(BARS):
        sec = bar // 4
        if sec == 2:
            kicks, snares = (0, 2, 4, 6, 8, 10, 12, 14), (2, 6, 10, 14)
        else:
            kicks, snares = (0, 3, 6, 8, 10, 14), (4, 12)
        for st in kicks:
            T.kick_at(T.t(bar, st), kit["k"], gain=1.0 if st % 8 == 0 else 0.8)
        for st in snares:
            if bar in (7, 15) and st >= 12:
                continue
            T.add("snare", T.t(bar, st), kit["s"][st // 4 % 2], gain=1.0 if sec != 2 else 0.85)
        for st in range(0, 16, 2 if sec != 2 else 1):
            T.add("hat", T.t(bar, st), kit["h"][rng.integers(3)], pan=0.3, gain=0.85 if st % 4 == 0 else 0.5)
    for bar in (0, 4, 8, 12):
        T.add("crash", T.t(bar), kit["cr"], pan=0.25 * (-1) ** (bar // 4))
    tom_fill(T, kit, 7, 12, 0.5)
    tom_fill(T, kit, 15, 12, 0.5)

    gc = {}
    for bar in range(BARS):
        sec = bar // 4
        r = hz(roots[bar])
        opens = {} if sec == 2 else {0: 3, 6: 2, 10: 2}
        st = 0
        while st < 16:
            if bar in (7, 15) and st >= 12:
                break
            if st in opens:
                ln = opens[st]
                for side, pan in ((0, -0.85), (1, 0.85)):
                    sig = memo(gc, ("o", round(r, 2), ln, side), lambda: guitar(rng, r, ln * T.step_s, rel=0.05, gain=12.0))
                    T.add("gtr", T.t(bar, st), sig, pan=pan)
                st += ln
                continue
            for side, pan in ((0, -0.85), (1, 0.85)):
                sig = memo(gc, ("m", round(r, 2), side), lambda: guitar(rng, r, 0.8 * T.step_s, mute=0.9, rel=0.03, gain=12.0))
                T.add("gtr", T.t(bar, st), sig, pan=pan, gain=0.9 if st % 4 == 0 else 0.7)
            st += 1

    sc = {}
    fig = (0, 3, 7, 3, 8, 7, 3, 2)
    for bar in range(2, BARS):
        off = round(12 * np.log2(hz(roots[bar]) / hz("G1")))
        for st in range(16):
            if bar in (7, 15) and st >= 12:
                continue
            f = semi(hz("G4"), fig[st % 8] + off)
            s = memo(sc, (round(f, 2), st % 2), lambda: strings(rng, [f], 0.7 * T.step_s, kind="spiccato", rel=0.08, players=4,
                                                                 decay=0.06, bright=1.3))
            T.add("spic", T.t(bar, st), s, pan=-0.3 if st % 2 else 0.1, gain=1.0 if st % 4 == 0 else 0.65)
    bc = {}
    for bar in range(4, BARS):
        r = hz(roots[bar]) * 4
        for st in (6, 10) if bar // 4 != 2 else (0, 6, 10):
            if bar in (7, 15) and st >= 12:
                continue
            ch = [r, semi(r, 3), semi(r, 7)]
            b = memo(bc, (round(r, 2), *(round(c, 2) for c in chs)), lambda: brass(rng, ch, 1.5 * T.step_s, kind="stab", decay=0.18, rel=0.2, bright=1.3, players=3))
            T.add("brass", T.t(bar, st), b)
    for bar in (0, 8):
        T.add("braam", T.t(bar), braam(rng, hz("G1"), 3 * T.beat_s))
        rs = reverse_swell(rng, 2 * T.beat_s)
        T.add("fx", T.t(bar) - len(rs), rs)

    for bar, tonic in ((4, "G4"), (12, "D5")):
        motif_on(T, "motif", T.t(bar), hz(tonic), lambda f, d: brass(rng, [f, f / 2], max(d, 0.15), kind="stab", decay=0.3,
                                                                     rel=0.25, bright=1.4, players=3))
    motif_on(T, "motif", T.t(9), hz("G5"), lambda f, d: strings(rng, [f], d, att=0.03, rel=0.3, players=6, vib=10,
                                                               bright=1.3), pan=0.2, gain=0.7)

    return dict(spec={
        "kick": dict(lvl=-8), "snare": dict(lvl=-14, verb=0.2), "hat": dict(lvl=-23), "crash": dict(lvl=-20, verb=0.1),
        "tom": dict(lvl=-16, verb=0.2), "gtr": dict(lvl=-12, duck=0.15), "spic": dict(lvl=-17, verb=0.15),
        "brass": dict(lvl=-15, verb=0.25), "braam": dict(lvl=-15, verb=0.3), "fx": dict(lvl=-22),
        "motif": dict(lvl=-15, verb=0.25, dly=0.15),
    }, t60=1.6, verb_lp=4500, dly_beats=0.75, dly_fb=0.3)


def final(T):
    """164 BPM around Bb against E: the final bosses, the biggest and most dissonant loop. Taiko
    and rock drums together, guitars chugging a tritone, choir clusters, brass stabs and swells,
    a high tremolo string cluster, impacts, crushed fills every four bars; the motif is the lead,
    on brass, shadowed a semitone higher by the choir."""
    rng = T.rng
    kit = rock_kit(rng, kick_f=(155, 50), snare_tone=205, hat_base=440)
    big = taiko(rng, f=58, decay=0.8, slap=0.4, length=2.0)
    mids = [taiko(rng, f=f, decay=0.35, slap=0.5, length=1.0) for f in (100.0, 125.0)]
    for bar in range(BARS):
        sec = bar // 4
        for st in (0, 2, 6, 8, 10, 14):
            T.kick_at(T.t(bar, st), kit["k"], gain=1.0 if st % 8 == 0 else 0.75)
        for st in ((4, 12) if sec < 2 else (4, 7, 12, 15)):
            if bar in (3, 7, 11, 15) and st >= 12:
                continue
            T.add("snare", T.t(bar, st), kit["s"][st % 2], gain=1.0 if st in (4, 12) else 0.6)
        for st in range(16):
            T.add("hat", T.t(bar, st), kit["h"][rng.integers(3)], pan=0.3, gain=0.7 if st % 2 == 0 else 0.35)
        T.add("taiko", T.t(bar, 0), big)
        T.add("taiko", T.t(bar, 8), big, gain=0.8)
        if sec >= 2:
            for st in (3, 6, 11, 14):
                T.add("taiko", T.t(bar, st), mids[st % 2], pan=0.4 * (-1) ** st, gain=0.6)
    for bar in (0, 4, 8, 12):
        T.add("crash", T.t(bar), kit["cr"])

    roots = ["Bb1", "Bb1", "Bb1", "B1", "Bb1", "Bb1", "E2", "B1", "Bb1", "Bb1", "Gb1", "F1", "Bb1", "B1", "E2", "Bb1"]
    gc = {}
    for bar in range(BARS):
        r = hz(roots[bar])
        for st in range(16):
            if (bar in (3, 7, 11, 15) and st >= 12) or st in (1, 9):
                continue
            opened = st in (0, 8)
            for side, pan in ((0, -0.85), (1, 0.85)):
                key = ("o" if opened else "m", round(r, 2), side)
                sig = memo(gc, key, lambda: guitar(rng, r, (2 if opened else 0.8) * T.step_s, chord=(0, 6, 12),
                                                   mute=0.0 if opened else 0.9, rel=0.04, gain=13.0))
                T.add("gtr", T.t(bar, st), sig, pan=pan, gain=1.0 if opened else (0.8 if st % 2 == 0 else 0.6))

    for sec, (ch, vv) in enumerate((("Bb3 B3 E4 F4", ("a", "o")), ("Gb3 G3 C4 Db4", ("e", "a")),
                                    ("Bb3 B3 E4 F4", ("o", "a")), ("E3 F3 Bb3 B3 E4", ("a", "u")))):
        T.add("choir", T.t(4 * sec), choir(rng, notes(ch), 16 * T.beat_s - 0.2, vowels=vv, att=0.6, rel=1.0),
              gain=0.7 if sec < 2 else 1.0)
    bc = {}
    for bar in range(4, BARS):
        for st in (3, 11) if bar % 2 == 0 else (6, 14):
            if bar in (7, 15) and st >= 12:
                continue
            b = memo(bc, st % 2, lambda: brass(rng, notes("Bb2 E3 B3 F4") if st % 2 else notes("E3 Bb3 F4 B4"), 1.5 * T.step_s,
                                               kind="stab", decay=0.16, rel=0.2, bright=1.4, players=3, drive=2.2))
            T.add("brass", T.t(bar, st), b)
    for bar in (3, 7, 11):
        T.add("swell", T.t(bar), brass(rng, notes("Bb1 E2 Bb2"), 4 * T.beat_s, kind="swell", att=0.3, rel=0.15, low=True,
                                       bright=1.3, drive=2.5))
    T.add("tstr", T.t(4), strings(rng, notes("B5 C6 F6"), 48 * T.beat_s - 0.4, att=2.0, rel=1.0, trem=0.8, vib=5, bright=1.3,
                                   players=4, width=1.0))
    for bar in (0, 8):
        T.add("impact", T.t(bar), impact(rng, f0=46, tail=2.0, length=5.0))

    lead = motif_notes(hz("Bb4"))
    for bar in (8, 10, 12, 14):
        up = 12 if bar >= 12 else 0
        for f, s, d in lead:
            p = T.t(bar) + int(round(s * T.spb))
            T.add("lead", p, brass(rng, [semi(f, up)], d * T.beat_s, att=0.03, rel=0.3, players=3, bright=1.4, drive=2.0),
                  pan=-0.1)
            T.add("shadow", p, choir(rng, [semi(f, up + 1)], d * T.beat_s, vowels=("a", "o"), att=0.05, rel=0.4,
                                     detune=(-10, 0, 10)), pan=0.3)

    def crush(out):
        for bar in (3, 7, 11, 15):
            beats = 2 if bar == 15 else 1
            glitch(out, T.t(bar, 16 - 4 * beats), int(beats * T.spb), rng)

    return dict(spec={
        "kick": dict(lvl=-8), "snare": dict(lvl=-15, verb=0.2), "hat": dict(lvl=-25), "taiko": dict(lvl=-12, verb=0.25),
        "crash": dict(lvl=-21, verb=0.1), "gtr": dict(lvl=-12, duck=0.15), "choir": dict(lvl=-15, verb=0.3, hp=45),
        "brass": dict(lvl=-15, verb=0.25), "swell": dict(lvl=-18, verb=0.3), "tstr": dict(lvl=-21, verb=0.3),
        "impact": dict(lvl=-14, verb=0.3), "lead": dict(lvl=-14, verb=0.25, dly=0.15), "shadow": dict(lvl=-19, verb=0.25),
    }, t60=1.8, verb_lp=4500, dly_beats=0.75, dly_fb=0.3, pre_fx=crush)


def canteen(T):
    """88 BPM in Eb major, a breather that is slightly off: lo-fi in the canteen. A soft swung
    kick, brushes, an electric piano on a worn tape (a little wow, now and then a wrong note),
    vinyl crackle, the coffee machine, the vending machine's hum; once, far under it, a low
    string note that should not be there. The motif on the intercom, a little flat."""
    rng = T.rng
    T.swing = 0.16
    four_floor(T, kick(rng, f0=100, f1=50, atau=0.15, click=0.04, drive=1.0), skip={(15, 3)},
               gain=lambda bar, b: 1.0 if b % 2 == 0 else 0.75)
    br = [brush(rng) for _ in range(4)]
    snap = clap(rng, tail=0.07, lo=700, hi=2200)
    vel = (0.5, 0.25, 0.8, 0.3)
    for bar in range(BARS):
        for st in range(16):
            if bar == 15 and st >= 12:
                continue
            T.add("brush", T.t(bar, st), br[rng.integers(4)], pan=0.2, gain=vel[st % 4] * (0.85 + 0.3 * rng.random()))
        if bar >= 2:
            for st in (4, 12):
                T.add("snap", T.t(bar, st), snap, pan=-0.1, gain=0.8)
    chords = [["Eb3", "G3", "Bb3", "D4", "F4"], ["C3", "Eb3", "G3", "Bb3", "D4"], ["Ab2", "C3", "Eb3", "G3"], ["Bb2", "Eb3", "F3", "Ab3"]]
    roots = ["Eb2", "C2", "Ab1", "Bb1"]
    bev = []
    for bar in range(BARS):
        ci = (bar // 2) % 4
        fs = [hz(n) for n in chords[ci]]
        if bar in (5, 13):
            fs = fs + [semi(fs[0], 13)]  # the wrong note
        hits = ((0, 1.5, 1.0), (6, 0.5, 0.7), (10, 1.25, 0.8)) if bar % 2 == 0 else ((0, 2.0, 0.9), (11, 1.0, 0.65))
        for st, beats, v in hits:
            T.add("ep", T.t(bar, st), epiano(rng, fs, beats * T.beat_s, vel=v), gain=v)
        r = hz(roots[ci])
        for st, mult, beats, v in ((0, 1, 1.5, 1.0), (7, 1.5, 0.4, 0.7), (10, 1, 0.5, 0.85), (14, 2, 0.3, 0.6)):
            if bar == 15 and st == 14:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r * mult], gate=beats * T.beat_s, vel=v))
    for e, y in zip(bev, synth(bev, 0.9, wave="saw", sub=1.0, amp=(0.004, 0.3, 0.6, 0.06), fenv=(0.002, 0.15, 0.0, 0.08),
                               cutoff=180, env_oct=1.2, q=0.8, rng=rng)):
        T.add("bass", e["t"], y)
    for bar in (6, 14):
        T.add("ep", T.t(bar, 4), voice_line([(semi(f, -0.3), s, d) for f, s, d in motif_notes(hz("Bb4"))], T.beat_s, wow=12),
              pan=0.25, gain=0.8)
    T.buses["ep"] = tape_warp(T.buses["ep"], depth=0.0025, cycles=11, flutter=0.0003, swell=1.0)

    T.add_loop("vinyl", crackle(rng, T.N, rate=14.0)[:, None] * np.ones((1, 2)))
    for bar in (4, 12):
        T.add("coffee", T.t(bar, 2), gurgle(rng, 6 * T.beat_s), pan=-0.4)
        T.add("coffee", T.t(bar + 1, 8), hiss(rng, 3 * T.beat_s), pan=-0.4, gain=0.35)
    vend = circ_tone(T.N, 58.0, (0.6, 1.0, 0.5, 0.3, 0.15)) + 0.3 * circ_noise(rng, T.N, hp=350, lp=600)
    T.add_loop("vend", vend * T.gate([(T.t(b), 4 * T.beat_s) for b in (1, 2, 9, 10)], att=0.6, rel=0.8))
    T.add("odd", T.t(12), strings(rng, [hz("A1"), hz("Eb2")], 12 * T.beat_s, kind="swell", att=3.0, rel=2.0, players=3,
                                   bright=0.5, vib=4))

    return dict(spec={
        "kick": dict(lvl=-12), "brush": dict(lvl=-25), "snap": dict(lvl=-21, verb=0.2),
        "ep": dict(lvl=-16, verb=0.25, dly=0.12, duck=0.1), "bass": dict(lvl=-16, duck=0.25), "vinyl": dict(lvl=-31),
        "coffee": dict(lvl=-25, verb=0.15), "vend": dict(lvl=-28, hp=45), "odd": dict(lvl=-26, verb=0.4, hp=45),
    }, t60=1.8, verb_lp=4500, dly_beats=0.75, dly_fb=0.3, lp=8000, lp_order=2)


def supply(T):
    """90 BPM in F minor, half-time and calm, without drums: the supply room where the items
    wait. A slightly out-of-tune music box on a worn spring plays over a dark pad of low strings,
    deep soft notes underneath, the fluorescent tube far away; the motif slowly on the music box."""
    rng = T.rng
    chords = ["F2 C3 Ab3 C4", "Db2 Ab2 F3 C4", "Bb1 F2 Db3 F3", "C2 G2 E3 Bb3"]
    roots = ["F1", "Db2", "Bb1", "C2"]
    for ci, ch in enumerate(chords):
        T.add("pad", T.t(4 * ci), strings(rng, notes(ch), 16 * T.beat_s, att=2.5, rel=3.0, players=4, bright=0.55, vib=6,
                                           width=0.9))
        T.add("pad", T.t(4 * ci), pad(rng, notes(ch), 16 * T.beat_s, rel=3.0, att=2.5, detune=(-9, -3, 3, 9), cut=(300, 700)),
              gain=0.5)
    for bar in range(BARS):
        r = hz(roots[bar // 4])
        T.add("low", T.t(bar), fm_bell(rng, r, 3.0, ratio=1.0, index=0.5, decay=1.5))
        if bar % 2:
            T.add("low", T.t(bar, 8), fm_bell(rng, r * 1.5, 2.0, ratio=1.0, index=0.4, decay=1.0), gain=0.5)

    def box(f, dur=1.6):
        return fm_bell(rng, f * 2 ** (rng.uniform(-14, 14) / 1200), dur, ratio=4.0, index=0.9, decay=0.9, idecay=0.08)
    phrase_a = ((0, "C6"), (4, "Ab5"), (8, "F5"), (12, "G5"), (16, "Ab5"), (24, "C6"), (28, "Db6"), (32, "C6"), (40, "Bb5"),
                (44, "G5"), (48, "F5"))
    phrase_b = ((0, "Ab5"), (4, "Bb5"), (8, "C6"), (16, "Eb6"), (20, "Db6"), (24, "C6"), (32, "Bb5"), (36, "Ab5"), (40, "G5"),
                (48, "E5"))
    for bar, phrase in ((0, phrase_a), (8, phrase_b)):
        for st, n in phrase:
            T.add("box", T.t(bar, st), box(hz(n)), pan=0.25 if st % 8 else -0.15, gain=0.7 + 0.3 * (st % 16 == 0))
    for bar in (4, 12):
        motif_on(T, "box", T.t(bar), hz("F5"), lambda f, d: box(f, 1.6 + d), scale=2.0, pan=0.1)
    T.buses["box"] = tape_warp(T.buses["box"], depth=0.003, cycles=7, flutter=0.0002, swell=1.5)
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 2 * np.arange(T.N) / T.N)) ** 2
    T.add_loop("hum", circ_tone(T.N, 100.0, (1.0, 0.5, 0.3, 0.2)) * swell)

    return dict(spec={
        "pad": dict(lvl=-16, verb=0.35, hp=45), "low": dict(lvl=-19, verb=0.25), "box": dict(lvl=-17, verb=0.4, dly=0.25),
        "hum": dict(lvl=-32, hp=45),
    }, t60=3.0, verb_lp=4500, dly_beats=1.5, dly_fb=0.35, lp=9000, lp_order=2)


# ================================================================ v0.15e: the new direction
# Mark's mail of 18 Dec 2026: "Music maybe a tad slower? And this is what I envision: Classic
# floors: melodic, emotional, heavy percussion, gothic tones. Alt level (we will need them sooner
# or later): industrial, atmospheric, distorted, horror-inspired. Beyond floor 8: glitchy,
# experimental, ambient horror." docs/explanation/music-direction.md has the plan. The classic
# floors are one composer (classic) with a set per floor: its own key, tempo, progression,
# melody, lead voice, percussion and one quiet office detail, so every floor keeps a loop of its
# own (#68). All voices are synthesised here; no samples, no borrowed melodies.

def organ(rng, freqs, dur, *, att=0.05, rel=0.7, stops=((1, 1.0), (2, 0.55), (3, 0.22), (4, 0.3), (6, 0.1), (8, 0.12)),
          chiff=0.12, trem=0.0, width=0.6, lp=5200.0):
    """A pipe organ (additive): per note a few ranks of sine pipes at harmonic footages with a
    small mistuning each, a breathy chiff as the pipe speaks, an optional tremulant. Stereo by
    spreading the ranks."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    env = _env(t, dur, att, rel, "sustain")
    sigs = []
    for f in freqs:
        for r, a in stops:
            fr = f * r * 2 ** (rng.uniform(-4, 4) / 1200)
            if fr > 11000:
                continue
            sigs.append(a * sine(phase(fr, n) + rng.random()))
    x = _spread(sigs, width) / np.sqrt(max(1, len(sigs)) / 2)
    if chiff:
        nz = filt(rng.standard_normal(n), hp=min(freqs) * 3, lp=6000)
        x += chiff * norm(nz)[:, None] * (np.exp(-t / 0.04) * np.minimum(t / 0.005, 1))[:, None]
    if trem:
        x *= (1 - trem * (0.5 + 0.5 * np.sin(2 * np.pi * 5.6 * t)))[:, None]
    return fade(norm(filt(x, hp=30, lp=lp)) * env[:, None], fout=0.02)


def church_bell(rng, f, decay=4.0):
    """A big bell: a struck metal body tuned with a minor third in its partials (hum, prime,
    tierce, quint, nominal), long and slightly beating. Stereo."""
    return metal_hit(rng, f=f, decay=decay, length=decay * 1.6, ratios=(0.5, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0), noise=0.15)


MINOR = (0, 2, 3, 5, 7, 8, 10)
# Chord per bar for the four progressions (root as semitones above the tonic; the chord is built
# from the minor scale, the dominant (7) major, gothic harmonic minor).
PROGS = {
    "P1": (0, 8, 3, 10, 0, 5, 7, 7),       # i VI III VII i iv V V
    "P2": (0, 5, 8, 7, 0, 10, 8, 7),       # i iv VI V i VII VI V
    "P3": (0, 10, 8, 10, 0, 3, 5, 7),      # i VII VI VII i III iv V
    "P4": (0, 0, 8, 8, 5, 5, 7, 7),        # i i VI VI iv iv V V
}
# Our own melodies, one per progression: per bar [(semitones above the tonic, start beat, beats)].
MELODIES = {
    "P1": [[(7, 0, 2), (5, 2, 1), (3, 3, 1)], [(0, 0, 3), (3, 3, 1)], [(7, 0, 1.5), (10, 1.5, 0.5), (12, 2, 2)],
           [(10, 0, 2), (7, 2, 1), (8, 3, 1)], [(7, 0, 3), (3, 3, 1)], [(5, 0, 1), (8, 1, 1), (12, 2, 1.5), (10, 3.5, 0.5)],
           [(8, 0, 1), (7, 1, 1), (11, 2, 2)], [(11, 0, 2), (7, 2, 2)]],
    "P2": [[(0, 0, 1), (3, 1, 1), (7, 2, 2)], [(8, 0, 1), (7, 1, 1), (5, 2, 2)], [(3, 0, 1), (5, 1, 1), (8, 2, 1), (12, 3, 1)],
           [(11, 0, 3), (8, 3, 1)], [(7, 0, 1.5), (12, 1.5, 0.5), (15, 2, 2)], [(14, 0, 1), (12, 1, 1), (10, 2, 2)],
           [(8, 0, 1), (12, 1, 1), (10, 2, 1), (8, 3, 1)], [(7, 0, 2), (11, 2, 2)]],
    "P3": [[(12, 0, 3), (10, 3, 1)], [(7, 0, 2), (10, 2, 1), (14, 3, 1)], [(12, 0, 2), (8, 2, 2)],
           [(10, 0, 1), (7, 1, 1), (5, 2, 2)], [(3, 0, 1), (7, 1, 1), (12, 2, 2)],
           [(15, 0, 1.5), (14, 1.5, 0.5), (12, 2, 1), (10, 3, 1)], [(8, 0, 2), (5, 2, 1), (8, 3, 1)],
           [(11, 0, 2), (12, 2, 1), (11, 3, 1)]],
    "P4": [[(7, 0, 4)], [(8, 0, 2), (7, 2, 2)], [(12, 0, 3), (10, 3, 1)], [(8, 0, 4)], [(5, 0, 2), (8, 2, 2)],
           [(12, 0, 2), (10, 2, 1), (8, 3, 1)], [(7, 0, 2), (11, 2, 2)], [(14, 0, 2), (11, 2, 2)]],
}


def chord_of(tonic, root):
    """The triad on `root` (semitones above the tonic) in harmonic minor: the dominant is major."""
    assert root % 12 in MINOR, f"chord root {root} is not in the minor scale"
    octave = root - root % 12
    deg = MINOR.index(root % 12)
    third = octave + MINOR[(deg + 2) % 7] + (12 if deg + 2 >= 7 else 0)
    fifth = octave + MINOR[(deg + 4) % 7] + (12 if deg + 4 >= 7 else 0)
    if root % 12 == 7:
        third = octave + 11
    return [semi(tonic, root), semi(tonic, third), semi(tonic, fifth)]


# One set per classic floor: its key, progression (and melody), lead voice, percussion, detail.
CLASSIC = {
    "helpdesk": dict(key="A3", prog="P1", lead="choir", perc="taiko", detail="tube"),
    "openplan": dict(key="D3", prog="P2", lead="violin", perc="taiko", detail="whisper"),
    "corporate": dict(key="C3", prog="P3", lead="horn", perc="march", detail="clock"),
    "marketing": dict(key="E3", prog="P4", lead="bells", perc="taiko", detail="shutter"),
    "service": dict(key="G3", prog="P1", lead="organ", perc="taiko", detail="ringback"),
    "server": dict(key="B2", prog="P2", lead="guitar", perc="rock", detail="relay"),
    "board": dict(key="F3", prog="P3", lead="organ", perc="march", detail="gavel"),
    "cloud": dict(key="F#3", prog="P4", lead="strings", perc="rock", detail="chirp"),
}


# v0.15o (Mark, 21 Dec 2026, on polish-4: "Muziek: boss music is meer wat ik zoek. Floor is meh."):
# what the boss loop does, under every floor. The boss loop (boss(), 142 BPM) drives because of five
# things the floors lacked: a fast tempo, a palm-muted guitar chug in sixteenths (double-tracked,
# open power chords on the strong beats), a rock kit with a syncopated kick and a backbeat, a
# sixteenth-note spiccato string ostinato, and brass stabs on the off-beats; a crash every four
# bars and tom fills into each half. The floors keep their own key, progression, melody, lead
# voice, colour percussion and office detail, and stay a step below the boss in tempo and weight
# (no double-time section, no braams), so the boss room is still the peak.
def drive(T, roots, chords, *, half_time=False, chug_from=0, stabs_from=8, kick_f=(140.0, 48.0), snare=188.0,
          string_fig=(0, 2, 1, 2), string_oct=1.0):
    """The boss engine under a floor loop. roots: per bar the bass root (Hz); chords: per bar three
    chord tones folded into one octave (Hz). half_time: the snare on beat 3 only (the beyond floors:
    heavy, a slower feel at the same pulse). Buses: kick, dsnare, dhat, dcrash, dtom, gtr, ostin, stab."""
    rng = T.rng
    kit = rock_kit(rng, kick_f=kick_f, snare_tone=snare, hat_base=420)
    for bar in range(BARS):
        full = bar >= 8
        fill = bar in (7, 15)
        if half_time:
            kicks, snares = ((0, 3, 6, 10, 11) if full else (0, 6, 10)), (8,)
        else:
            kicks, snares = ((0, 3, 6, 8, 10, 14) if full else (0, 6, 8, 11)), (4, 12)
        for st in kicks:
            if fill and st >= 12:
                continue
            T.kick_at(T.t(bar, st), kit["k"], gain=1.0 if st % 8 == 0 else 0.8)
        for st in snares:
            if fill and st >= 12:
                continue
            T.add("dsnare", T.t(bar, st), kit["s"][bar % 2], gain=1.0)
        for st in range(0, 16, 1 if full else 2):
            if fill and st >= 12:
                continue
            T.add("dhat", T.t(bar, st), kit["h"][int(rng.integers(3))], pan=0.3, gain=0.85 if st % 4 == 0 else 0.5)
    for bar in (0, 4, 8, 12):
        T.add("dcrash", T.t(bar), kit["cr"], pan=0.25 * (-1) ** (bar // 4))
    tom_fill(T, kit, 7, 12, 0.5, bus="dtom")
    tom_fill(T, kit, 15, 12, 0.5, bus="dtom")

    gc = {}
    for bar in range(chug_from, BARS):
        r = roots[bar]
        full = bar >= 8
        opens = {0: 3, 8: 2} if full else {0: 4}
        st = 0
        while st < 16:
            if bar in (7, 15) and st >= 12:
                break
            if st in opens:
                ln = opens[st]
                for side, pan in ((0, -0.85), (1, 0.85)):
                    sig = memo(gc, ("o", round(r, 2), ln, side), lambda: guitar(rng, r, ln * T.step_s, rel=0.05, gain=11.0))
                    T.add("gtr", T.t(bar, st), sig, pan=pan)
                st += ln
                continue
            for side, pan in ((0, -0.85), (1, 0.85)):
                sig = memo(gc, ("m", round(r, 2), side), lambda: guitar(rng, r, 0.8 * T.step_s, mute=0.9, rel=0.03, gain=11.0))
                T.add("gtr", T.t(bar, st), sig, pan=pan, gain=0.9 if st % 4 == 0 else 0.7)
            st += 1 if full else 2

    sc = {}
    for bar in range(BARS):
        ch = chords[bar]
        for st in range(16):
            if bar in (7, 15) and st >= 12:
                continue
            i = string_fig[st % len(string_fig)]
            f = ch[i] * string_oct * (2 if st % 8 >= 4 and i == 0 else 1)
            sig = memo(sc, (round(f, 2), st % 2), lambda: strings(rng, [f], 0.7 * T.step_s, kind="spiccato", rel=0.08,
                                                                 players=4, decay=0.06, bright=1.25))
            T.add("ostin", T.t(bar, st), sig, pan=-0.3 if st % 2 else 0.1, gain=1.0 if st % 4 == 0 else 0.65)
    bc = {}
    for bar in range(stabs_from, BARS):
        r = roots[bar] * 4
        for st in (6, 10):
            if bar in (7, 15) and st >= 12:
                continue
            chs = [r, *(fold(c, r * 1.01, r * 2.02) for c in chords[bar][1:])]
            b = memo(bc, (round(r, 2), *(round(c, 2) for c in chs)), lambda: brass(rng, chs, 1.5 * T.step_s, kind="stab", decay=0.18, rel=0.2, bright=1.3,
                                                    players=3))
            T.add("stab", T.t(bar, st), b)


DRIVE_SPEC = {
    "kick": dict(lvl=-8), "dsnare": dict(lvl=-14, verb=0.2), "dhat": dict(lvl=-24), "dcrash": dict(lvl=-21, verb=0.1),
    "dtom": dict(lvl=-17, verb=0.2), "gtr": dict(lvl=-13, duck=0.15), "ostin": dict(lvl=-18, verb=0.15),
    "stab": dict(lvl=-17, verb=0.25),
}


def classic(T, cfg):
    """The classic floors (Mark, 18 Dec 2026: "melodic, emotional, heavy percussion, gothic
    tones"): an organ and a low choir hold the harmonic-minor progression, a church bell marks
    the top of each half, the melody sings softly in the first eight bars and an octave up over
    the full ensemble in the second (spiccato strings, low brass), over heavy drums (taiko, or a
    march on timpani and snare, or a rock kit) with fills into each half. One quiet office
    detail per floor stays as a horror detail. v0.15o: the boss engine runs under it (drive():
    rock kit, guitar chug, string ostinato, brass stabs); the taiko or timpani is the floor's colour."""
    rng = T.rng
    tonic = hz(cfg["key"])
    prog = PROGS[cfg["prog"]]
    mel = MELODIES[cfg["prog"]]
    lead = cfg["lead"]

    # Organ chords and a low choir, one chord per bar, the progression twice.
    for bar in range(BARS):
        ch = chord_of(tonic, prog[bar % 8])
        voicing = [fold(f, 130.0, 262.0) for f in ch]
        T.add("organ", T.t(bar), organ(rng, sorted(voicing), 4 * T.beat_s - 0.02, att=0.08, rel=0.25,
                                       trem=0.15 if bar < 8 else 0.0), gain=0.8 if bar < 8 else 1.0)
        T.add("bass", T.t(bar), organ(rng, [fold(ch[0], 41.0, 82.0)], 4 * T.beat_s - 0.02, att=0.03, rel=0.2,
                                      stops=((1, 1.0), (2, 0.6), (4, 0.2)), chiff=0.05, width=0.1, lp=900))
    # The choir holds a chord as long as the progression does (one bar, or two when the chord
    # repeats), so it never sustains into the next chord (agy's review of #95).
    bar = 0
    while bar < BARS:
        span = 2 if bar + 1 < BARS and prog[bar % 8] == prog[(bar + 1) % 8] else 1
        ch = chord_of(tonic, prog[bar % 8])
        T.add("choir", T.t(bar), choir(rng, [fold(f, 110.0, 220.0) for f in ch], 4 * span * T.beat_s - 0.25,
                                       v_from="o", v_to="a" if bar >= 8 else "u", att=0.5 * span, rel=0.6),
              gain=0.7 if bar < 8 else 1.0)
        bar += span

    # The melody: soft and low in bars 0-7, the lead an octave up in bars 8-15.
    def voice(f, d, loud):
        if lead == "choir":
            return choir(rng, [f], d + 0.05, v_from="a", v_to="o", att=0.06, rel=0.5, detune=(-8, 0, 8), vib=10)
        if lead == "violin":
            return strings(rng, [f], d, att=0.08, rel=0.5, players=2, spread=4, vib=14, bright=1.2, width=0.2)
        if lead == "horn":
            return brass(rng, [f], d, att=0.05, rel=0.35, players=2, spread=4, bright=0.8 + 0.4 * loud, vib=5)
        if lead == "bells":
            return fm_bell(rng, f, d + 1.2, ratio=2.0, index=1.6, decay=1.0)
        if lead == "organ":
            return organ(rng, [f], d, att=0.03, rel=0.3, stops=((1, 1.0), (2, 0.4), (4, 0.25), (8, 0.1)), trem=0.2)
        if lead == "guitar":
            return guitar(rng, f, d, chord=(0,), mute=0.0, gain=6.0, rel=0.2, vib=18.0, decay=1.6)
        return strings(rng, [f, 2 * f], d, att=0.06, rel=0.5, players=4, spread=6, vib=12, bright=1.1, width=0.5)

    soft = {}
    for half, (octave, loud) in enumerate(((1.0, 0.0), (2.0, 1.0))):
        for b, notes_ in enumerate(mel):
            for semis, st, ln in notes_:
                f = semi(tonic, semis) * octave
                d = ln * T.beat_s * 0.96
                if half == 0:
                    sig = memo(soft, (semis, ln), lambda: strings(rng, [semi(tonic, semis)], d, att=0.1, rel=0.6, players=3,
                                                                   spread=5, vib=9, bright=0.8, width=0.3))
                    T.add("mel_lo", T.t(half * 8 + b, 4 * st), sig, pan=-0.15)
                else:
                    T.add("lead", T.t(half * 8 + b, 4 * st), voice(f, d, loud), pan=0.1)

    # Low brass swells into the second half (v0.15o: the eighth-note spiccato is now drive()'s ostinato).
    for bar in (8, 12):
        ch = chord_of(tonic, prog[bar % 8])
        bars = 2 if prog[bar % 8] == prog[(bar + 1) % 8] else 1  # never swell into another chord
        T.add("brass", T.t(bar), brass(rng, [fold(ch[0], 65.0, 130.0), fold(ch[0], 130.0, 260.0)], 4 * bars * T.beat_s - 0.2,
                                       kind="swell", att=0.6, rel=0.5, low=True, players=3), gain=0.9)

    # v0.15o: the boss engine under the floor (drive()), plus the floor's own colour percussion.
    roots = [fold(chord_of(tonic, prog[bar % 8])[0], 41.0, 82.0) for bar in range(BARS)]
    # root, third, fifth in that order (drive()'s stabs take [0] as the root; agy's review of #105)
    chords = [[fold(f, 196.0, 392.0) for f in chord_of(tonic, prog[bar % 8])] for bar in range(BARS)]
    drive(T, roots, chords, chug_from=cfg.get("chug_from", 0), snare=cfg.get("snare", 188.0))
    big = taiko(rng, f=52, decay=0.9, slap=0.3, length=2.4)
    mid = taiko(rng, f=78, decay=0.45, slap=0.4, length=1.4)
    timp = {}
    for bar in range(BARS):
        if cfg["perc"] == "taiko":
            T.add("perc", T.t(bar, 0), big, gain=0.9)
            T.add("perc", T.t(bar, 10), mid, pan=-0.3, gain=0.6)
        elif cfg["perc"] == "march":
            f = fold(semi(tonic, prog[bar % 8]), 70.0, 140.0)
            tp = memo(timp, round(f, 2), lambda: timpani(rng, f, decay=1.2))
            T.add("perc", T.t(bar, 0), tp, pan=-0.2, gain=0.9)
            if bar % 2:
                T.add("perc", T.t(bar, 8), tp, pan=-0.2, gain=0.6)
        else:  # rock: the kit is the colour; a taiko on the downbeat of every half
            if bar in (0, 8):
                T.add("perc", T.t(bar, 0), big)
    T.add("bell", T.t(0), church_bell(rng, fold(tonic, 98.0, 196.0)), pan=-0.3)
    T.add("bell", T.t(8), church_bell(rng, fold(tonic, 98.0, 196.0)), pan=0.3)
    T.add("impact", T.t(8), impact(rng, f0=48, tail=2.0, length=5.0))
    rs = reverse_swell(rng, 2 * T.beat_s)
    T.add("fx", T.t(8) - len(rs), rs)

    # One office detail per floor, far off.
    d = cfg["detail"]
    if d == "tube":
        buzz = circ_tone(T.N, 100.0, (1.0, 0.6, 0.45, 0.3, 0.22, 0.15))
        hits = [(T.t(bar, int(st)), rng.uniform(0.5, 2.0) * T.step_s) for bar in range(4, 8) for st in rng.choice(16, 4, replace=False)]
        T.add_loop("detail", buzz[:, None] * (0.2 + 0.8 * T.gate(hits))[:, None] * np.ones((1, 2)))
    elif d == "whisper":
        for bar in (3, 11):
            T.add("detail", T.t(bar), whisper(rng, 4 * T.beat_s), pan=0.6)
    elif d == "clock":
        tk = hat(rng, decay=0.02, base=900, metal=0.8)
        for bar in range(0, 8):
            for b in range(4):
                T.add("detail", T.t(bar, 4 * b), tk, pan=0.5, gain=0.7 if b % 2 == 0 else 0.5)
    elif d == "shutter":
        for bar, st in ((5, 6), (13, 10)):
            T.add("detail", T.t(bar, st), shutter(rng), pan=0.5)
    elif d == "ringback":
        for bar in (2, 10):
            T.add("detail", T.t(bar), ringback(1.2), pan=-0.5)
    elif d == "relay":
        for bar in range(4, 8):
            for st in rng.choice(16, 3, replace=False):
                T.add("detail", T.t(bar, int(st)), relay_click(rng), pan=0.6)
    elif d == "gavel":
        g = woodblock(rng, f=520, decay=0.05, thud=0.8)
        for st in (0, 2):
            T.add("detail", T.t(6, st), g, pan=-0.4)
    elif d == "chirp":
        for bar, st in ((5, 4), (13, 12)):
            T.add("detail", T.t(bar, st), sweep_bleep(900, 2400, 0.09), pan=0.55)

    return dict(spec={
        **DRIVE_SPEC, "perc": dict(lvl=-17, verb=0.3), "organ": dict(lvl=-21, verb=0.4, duck=0.15, hp=60),
        "bass": dict(lvl=-18, duck=0.25, hp=30), "choir": dict(lvl=-23, verb=0.5, hp=90),
        "mel_lo": dict(lvl=-16, verb=0.3), "lead": dict(lvl=-14, verb=0.3, dly=0.12),
        "brass": dict(lvl=-21, verb=0.3, hp=40),
        "bell": dict(lvl=-20, verb=0.6), "impact": dict(lvl=-17, verb=0.3), "fx": dict(lvl=-25, verb=0.2),
        "detail": dict(lvl=-29, verb=0.5, hp=200),
    }, t60=1.8, verb_lp=4500, dly_beats=0.75, dly_fb=0.3)


def classic_track(band):
    return lambda T: classic(T, CLASSIC[band])


def alt_foundry(T):
    """Alt levels (Mark, 18 Dec 2026: "industrial, atmospheric, distorted, horror-inspired"), in
    D phrygian: a machine pulse of struck pipes and a press, a distorted low guitar drone that
    swells and chokes, a kick that stamps like a forge, a gated noise snare, relays in sixteenths,
    a cold bed of bowed metal and a beating drone, a tremolo string cluster, the run's motif bent
    on a distorted lead; far-off groans of a building settling."""
    rng = T.rng
    D = hz("D2")
    N = T.N
    T.add_loop("bed", drone(rng, N, D, beat=0.3, cuts=(180, 900), cycles=2))
    for bar in (0, 8):
        T.add("metal", T.t(bar), bowed_metal(rng, hz("D4") * 1.06, 8 * T.beat_s * 4 - 1.0, rel=2.0), pan=-0.4)
        T.add("metal", T.t(bar + 4), bowed_metal(rng, hz("G#3"), 4 * T.beat_s * 4 - 1.0, rel=2.0), pan=0.4)
    k = kick(rng, f0=130.0, f1=42.0, ptau=0.02, atau=0.3, hold=0.02, length=0.6, click=0.5, drive=4.0)
    press = impact(rng, f0=60, tail=0.6, length=1.5, crack=0.8)
    pipes = [metal_hit(rng, f=f, decay=0.5) for f in (310.0, 465.0, 233.0)]
    relay = [relay_click(rng, ping=p) for p in (2600.0, 3400.0)]
    nz = filt(rng.standard_normal(int(0.25 * SR)), hp=600, lp=5000) * np.exp(-np.arange(int(0.25 * SR)) / SR / 0.06)
    nz = fade(norm(np.tanh(3 * nz)), fout=0.01)
    for bar in range(BARS):
        full = bar >= 4
        T.kick_at(T.t(bar, 0), k)
        T.kick_at(T.t(bar, 7), k, gain=0.6)
        if full:
            T.kick_at(T.t(bar, 10), k, gain=0.85)
            T.add("snare", T.t(bar, 8), nz, pan=0.05)
            for st in range(16):
                if rng.random() < 0.6:
                    T.add("relay", T.t(bar, st), relay[st % 2], pan=0.6 - 1.2 * (st % 2), gain=0.4 + 0.3 * (st % 4 == 0))
        for st in (3, 6, 11, 14):
            T.add("pipes", T.t(bar, st), pipes[(bar + st) % 3], pan=-0.5 + (st % 3) * 0.5, gain=0.7)
        if bar % 4 == 3:
            T.add("press", T.t(bar, 12), press, gain=0.9)
    gc = {}
    roots = ("D2", "D2", "D#2", "D2", "D2", "D2", "C2", "D#2") * 2
    for bar in range(4, BARS):
        r = hz(roots[bar])
        for st in (0, 3, 6, 10, 12):
            for side, pan in ((0, -0.8), (1, 0.8)):
                ch = memo(gc, (round(r, 2), side), lambda: guitar(rng, r, 0.9 * T.step_s, mute=0.9, gain=16.0, rel=0.03))
                T.add("gtr", T.t(bar, st), ch, pan=pan, gain=1.0 if st == 0 else 0.75)
    for bar in (0, 8):
        g = guitar(rng, hz("D2"), 7 * T.beat_s, chord=(0, 1, 7), gain=18.0, rel=1.0, decay=6.0)
        T.add("drone_gtr", T.t(bar), g, pan=-0.3)
        T.add("drone_gtr", T.t(bar), guitar(rng, hz("D2"), 7 * T.beat_s, chord=(0, 1, 7), gain=18.0, rel=1.0, decay=6.0), pan=0.3)
    T.add("strings", T.t(8), strings(rng, notes("D4 D#4 A4"), 16 * T.beat_s - 0.5, kind="swell", att=1.5, rel=1.5, trem=0.7,
                                     vib=5, bright=1.1, players=5, width=0.9))
    T.add("strings", T.t(0), strings(rng, notes("D3 G#3"), 16 * T.beat_s - 0.5, kind="swell", att=2.0, rel=1.5, players=4,
                                     bright=0.6, vib=4, width=0.6))
    motif_on(T, "lead", T.t(12), hz("D4"), lambda f, d: guitar(rng, f * 2 ** (-30 / 1200), d, chord=(0,), gain=9.0, rel=0.25,
                                                                vib=25.0, decay=1.2), pan=0.2)
    for bar in (5, 13):
        T.add("fx", T.t(bar, 8), bowed_metal(rng, hz("A1"), 2.0, rel=2.0, ratios=((1.0, 1.0), (1.41, 0.7), (2.83, 0.4))), pan=0.7)
    T.add("impact", T.t(4), impact(rng, f0=45, tail=2.5, length=6.0))
    rs = reverse_swell(rng, 2 * T.beat_s)
    T.add("impact", T.t(8) - len(rs), rs, gain=0.4)

    def grit(out):
        out[:] = np.tanh(1.3 * out / (np.max(np.abs(out)) + 1e-12)) * np.max(np.abs(out))

    return dict(spec={
        "kick": dict(lvl=-10, verb=0.1), "snare": dict(lvl=-19, verb=0.35), "relay": dict(lvl=-28, verb=0.2),
        "pipes": dict(lvl=-22, verb=0.5, dly=0.15), "press": dict(lvl=-18, verb=0.3), "gtr": dict(lvl=-17, duck=0.3),
        "drone_gtr": dict(lvl=-21, duck=0.2, hp=40), "bed": dict(lvl=-21, hp=40), "metal": dict(lvl=-21, verb=0.5),
        "strings": dict(lvl=-22, verb=0.4), "lead": dict(lvl=-19, verb=0.35, dly=0.25), "fx": dict(lvl=-24, verb=0.6),
        "impact": dict(lvl=-17, verb=0.3),
    }, t60=2.4, verb_lp=3800, dly_beats=0.75, dly_fb=0.4, pre_fx=grit)


# v0.15g (Mark's answer of 19 Dec 2026 on preview music-2, M4 default KEEP: "the beyond track
# becomes a set for floors 9-14"): one composer, beyond(), with a set per floor in the climb out of
# the tower, the way the classic floors have theirs. The top floor is the track Mark heard
# (beyond_static, now beyond_upper); every other floor has its own key, tempo, clusters, ghost
# motif, stutter pattern and one detail of where it is. No steady beat on any of them.
BEYOND = {
    "upper": dict(  # floor 9, the top floor: the track of the music-2 preview, plus the lift's chime far off
        root="C#2", metal=((0, "G#3", -0.5), (4, "D4", 0.5), (8, "C#4", -0.3), (12, "G3", 0.4)), metal_detune=(1.0, 1.0, 1.03, 1.0),
        choir=((2, "C#4 D4 G#4"), (10, "C4 C#4 G4")), heart=(1, 3, 6, 9, 11, 14),
        ghost=((5, "C#5", 25, 40, 0.8, False, -0.4), (13, "D5", 40, 60, 1.5, True, 0.5)),
        stutter=((3, 1.0), (7, 2.0), (10, 0.5), (12, 1.0), (15, 1.5)), impact=40, detail="chime", riff=(0, 0, 1, 0, 0, 0, -2, 1)),
    "roof": dict(  # floor 10, the roof: wind that comes and goes over the cluster
        root="E2", metal=((0, "B3", 0.4), (4, "F4", -0.5), (8, "E4", 0.3), (12, "Bb3", -0.4)), metal_detune=(1.0, 1.0, 0.98, 1.0),
        choir=((2, "E4 F4 B4"), (10, "D#4 E4 Bb4")), heart=(2, 5, 9, 13),
        ghost=((6, "E5", 30, 45, 1.0, False, 0.4), (14, "F5", 45, 70, 1.8, True, -0.5)),
        stutter=((4, 0.5), (7, 1.5), (11, 1.0), (15, 2.0)), impact=44, detail="wind", riff=(0, 0, 0, 1, 0, 0, 3, 1)),
    "strato": dict(  # floor 11, the stratosphere office: thin air, a radio that cuts in and out
        root="B1", metal=((0, "F#4", -0.3), (4, "C5", 0.5), (8, "B4", -0.5), (12, "F4", 0.3)), metal_detune=(1.0, 1.02, 1.0, 1.0),
        choir=((2, "B4 C5 F#5"), (10, "A#4 B4 F5")), heart=(3, 7, 12),
        ghost=((5, "B5", 20, 35, 0.6, True, 0.3), (13, "C6", 35, 55, 1.2, True, -0.3)),
        stutter=((2, 0.5), (5, 0.5), (9, 1.0), (13, 0.5), (15, 1.0)), impact=46, detail="radio", riff=(0, 1, 0, -2, 0, 1, 3, 1)),
    "orbit": dict(  # floor 12, the orbit: a satellite passing, a beacon, whole-tone clusters
        root="F#1", metal=((0, "C4", 0.5), (4, "E4", -0.4), (8, "A#3", 0.4), (12, "D4", -0.5)), metal_detune=(1.0, 1.0, 1.0, 0.97),
        choir=((2, "F#4 G#4 C5"), (10, "E4 F#4 A#4")), heart=(1, 6, 10, 14),
        ghost=((6, "F#5", 30, 50, 1.0, False, -0.5), (14, "G#5", 40, 65, 1.6, False, 0.5)),
        stutter=((3, 2.0), (8, 0.5), (12, 1.5), (15, 1.0)), impact=38, detail="satellite", riff=(0, 0, 2, 0, 0, 0, 4, 2), mode="whole"),
    "deep": dict(  # floor 13, deep space: the heartbeat comes closer, whispers, a braam
        root="D2", metal=((0, "Ab3", -0.4), (4, "Eb4", 0.4), (8, "D4", -0.3), (12, "A3", 0.5)), metal_detune=(1.0, 0.97, 1.0, 1.0),
        choir=((2, "D3 Eb3 A3"), (10, "C#3 D3 Ab3")), heart=(0, 2, 4, 6, 8, 10, 12, 14),
        ghost=((5, "D4", 35, 40, 1.2, False, 0.3), (13, "Eb4", 50, 70, 2.0, False, -0.3)),
        stutter=((3, 1.0), (6, 0.5), (10, 2.0), (14, 1.0)), impact=36, detail="whisper", riff=(0, 0, 0, 1, 0, 0, -1, 1)),
    "conclave": dict(  # floor 14, the congregation: a gong, far drums that never become a beat, the motif chanted
        root="A1", metal=((0, "E3", 0.3), (4, "Bb3", -0.4), (8, "A3", 0.5), (12, "Eb3", -0.3)), metal_detune=(1.0, 1.0, 1.0, 1.02),
        choir=((2, "A3 Bb3 E4"), (10, "G#3 A3 Eb4")), heart=(1, 4, 7, 9, 12, 15),
        ghost=((4, "A4", 18, 25, 0.5, False, 0.15), (12, "Bb4", 30, 45, 1.5, False, -0.15)),
        stutter=((5, 1.0), (9, 0.5), (11, 1.5), (15, 2.0)), impact=34, detail="ritual", riff=(0, 1, 0, 0, 0, 1, 5, 6)),
}


PHRYGIAN = (0, 1, 3, 5, 7, 8, 10)


def beyond_triad(offset, mode):
    """The triad on a riff step (semitones above the floor's root), in the floor's mode (agy's review
    of #105): phrygian = stacked scale thirds (the flat II and III major); a step outside the
    scale is a diminished triad; whole = the augmented triad of the whole-tone scale."""
    if mode == "whole":
        return (0, 4, 8)
    deg = offset % 12
    if deg not in PHRYGIAN:
        return (0, 3, 6)
    i = PHRYGIAN.index(deg)
    third = PHRYGIAN[(i + 2) % 7] + (12 if i + 2 >= 7 else 0) - deg
    fifth = PHRYGIAN[(i + 4) % 7] + (12 if i + 4 >= 7 else 0) - deg
    return (0, third, fifth)


def beyond(T, cfg):
    """Beyond floor 8 (Mark, 18 Dec 2026: "glitchy, experimental, ambient horror"; v0.15o: with
    drive()'s half-time beat under it, no longer beatless). A beating drone and a breathing sub, bowed metal swelling in and out, a choir cluster
    that bends, a heartbeat now and then, crackle, and the motif as a ghost that drifts out of
    tune; then the loop itself stutters: slices of it repeat, freeze, and fall apart into crushed
    bits before the room comes back. One detail per floor of where the climb is."""
    rng = T.rng
    N = T.N
    root = hz(cfg["root"])
    T.add_loop("bed", drone(rng, N, root, beat=0.18, cuts=(160, 1100), cycles=3))
    T.add_loop("sub", np.stack([circ_tone(N, root / 2, (1.0,)) * (0.6 + 0.4 * lfo(N, 4))] * 2, 1))
    T.add_loop("air", 0.6 * crackle(rng, N, rate=6.0)[:, None] * np.ones((1, 2)) + 0.4 * moving_noise(rng, N, np.exp(np.log(900) + 0.9 * lfo(N, 2)), 300, 4000))
    for (bar, n, pan), k in zip(cfg["metal"], cfg["metal_detune"]):
        T.add("metal", T.t(bar), bowed_metal(rng, hz(n) * k, 9 * T.beat_s, rel=3.0), pan=pan)
    for i, (bar, ch) in enumerate(cfg["choir"]):
        c = choir(rng, notes(ch), 6 * T.beat_s, vowels=("u", "o", "a", "i"), att=2.0, rel=2.5, detune=(-30, -12, 0, 14, 33), vib=9)
        T.add("choir", T.t(bar), c, pan=0.0)
    hb = [taiko(rng, f=48, decay=0.25, slap=0.05, length=0.8), taiko(rng, f=44, decay=0.3, slap=0.05, length=0.8)]
    for bar in cfg["heart"]:
        T.add("heart", T.t(bar, 0), hb[0], gain=0.9)
        T.add("heart", T.t(bar, 1.5), hb[1], gain=0.7)
    clicks = [relay_click(rng, ping=p) for p in (1800.0, 4100.0, 6200.0)]
    for _ in range(40):
        bar, st = int(rng.integers(0, BARS)), float(rng.integers(0, 64)) / 4
        T.add("clicks", T.t(bar, st), clicks[int(rng.integers(0, 3))], pan=float(rng.uniform(-0.9, 0.9)), gain=float(rng.uniform(0.3, 1.0)))
    for bar, tonic, det, wow, bend, tinny, pan in cfg["ghost"]:
        T.add("ghost", T.t(bar), voice_line(motif_notes(hz(tonic), 2.0), T.beat_s, detune=det, wow=wow, bend=bend, tinny=tinny,
                                            tail=1.2), pan=pan)
    for bar in (7, 15):
        rs = reverse_swell(rng, 3 * T.beat_s, decay=3.0)
        T.add("fx", T.t(bar + 1) - len(rs), rs)
    T.add("fx", T.t(8), impact(rng, f0=cfg["impact"], tail=3.0, length=7.0, crack=0.2), gain=0.8)

    # The floor's detail, far off.
    d = cfg["detail"]
    tonic = fold(root, 523.0, 1046.0)
    if d == "chime":  # the lift arriving at the top floor
        for bar in (6, 14):
            T.add("detail", T.t(bar, 0), fm_bell(rng, semi(tonic, 7), 3.0, ratio=3.5, index=1.2, decay=1.2), pan=0.5)
            T.add("detail", T.t(bar, 4), fm_bell(rng, semi(tonic, 3), 3.5, ratio=3.5, index=1.2, decay=1.4), pan=0.5)
    elif d == "wind":  # the roof
        centre = 700 * 2 ** (1.2 * lfo(N, 2) + 0.5 * lfo(N, 5, 1.0))
        swell = (0.5 - 0.5 * np.cos(2 * np.pi * 2 * np.arange(N) / N)) ** 1.5
        T.add_loop("detail", moving_noise(rng, N, centre, 250, 2500, bands=7) * (0.2 + 0.8 * swell)[:, None])
    elif d == "radio":  # a radio that cuts in and out
        radio = crackle(rng, N, rate=14.0)
        T.add_loop("detail", radio * T.gate([(T.t(b), 2 * T.beat_s) for b in (2, 5, 9, 12)], att=0.2, rel=0.4))
    elif d == "satellite":  # a satellite passing, and a beacon
        T.add("detail", T.t(3), doppler(rng, 1600.0, 12 * T.beat_s, drop=4.0))
        for bar in range(0, BARS, 4):
            T.add("detail", T.t(bar, 8), bleep(semi(tonic, 12), 0.05), pan=0.4, gain=0.6)
    elif d == "whisper":  # whispers from the dark
        for bar, bars, pan in ((3, 2, -0.6), (11, 3, 0.6)):
            T.add("detail", T.t(bar), whisper(rng, bars * 4 * T.beat_s), pan=pan)
    elif d == "ritual":  # a gong, and far drums that gather and fall apart again
        T.add("detail", T.t(0), gong(rng, fold(root, 98.0, 196.0), 9.0), pan=-0.1)
        far = taiko(rng, f=70, decay=0.6, slap=0.2, length=1.6)
        for i, (bar, st) in enumerate(((9, 0), (9, 7), (10, 2), (10, 11), (11, 0), (11, 5), (11, 13))):
            T.add("detail", T.t(bar, st), far, pan=0.4 * (-1) ** i, gain=0.4 + 0.08 * i)

    # v0.15o (Mark, 21 Dec 2026: "boss music is meer wat ik zoek. Floor is meh."): the boss engine
    # under the horror, half-time (the snare on beat 3) on a phrygian riff of the floor's root, the
    # stutter cuts through all of it.
    rr = fold(root, 41.0, 82.0)
    riff = cfg.get("riff", (0, 0, 1, 0, 0, 0, -2, 1))
    roots = [semi(rr, riff[bar % len(riff)]) for bar in range(BARS)]
    chords = [[fold(semi(rr, o + c), 196.0, 392.0) for c in beyond_triad(o, cfg.get("mode", "phrygian"))]
              for o in (riff[bar % len(riff)] for bar in range(BARS))]
    drive(T, roots, chords, half_time=True, stabs_from=BARS, kick_f=(130.0, 44.0), snare=170.0, string_fig=(0, 1, 2, 1))

    def stutter(out):
        for bar, beats in cfg["stutter"]:
            glitch(out, T.t(bar, 16 - 4 * beats), int(beats * T.spb), rng)

    spec = {k: v for k, v in DRIVE_SPEC.items() if k != "stab"}  # no brass stabs beyond floor 8
    return dict(spec={
        **spec, "bed": dict(lvl=-22, hp=45, duck=0.2), "sub": dict(lvl=-27), "air": dict(lvl=-31, hp=200),
        "metal": dict(lvl=-21, verb=0.5), "choir": dict(lvl=-22, verb=0.5), "heart": dict(lvl=-22, verb=0.2),
        "clicks": dict(lvl=-27, verb=0.3, dly=0.3), "ghost": dict(lvl=-18, verb=0.5, dly=0.3), "fx": dict(lvl=-21, verb=0.4),
        "detail": dict(lvl=-27, verb=0.6, hp=150),
    }, t60=2.4, verb_lp=3800, dly_beats=0.75, dly_fb=0.4, pre_fx=stutter)


def beyond_track(floor):
    return lambda T: beyond(T, BEYOND[floor])


# ================================================================ v0.17: the Hold Queue (lore Q3)
# docs/plans/lore-q3.md sections 5, 6.3 and 8: floor 16 (the Hold Queue) and Azathoth's fight play
# one loop of panpipe hold music of our own, in four stems, one per piper. In the queue the loop
# gets louder per room; in the fight each silenced piper mutes its stem; awake, it thins to the
# fourth stem (the drone, the beat and the tape hiss). Written here: melody, counter-line,
# chords and beat are ours, no borrowed tune.

def panpipe(rng, f, dur, *, cents=0.0, vib=14.0, rate=5.2, breath=1.0, bright=1.0, att=0.035, rel=0.14):
    """A panpipe-like voice: a stopped pipe's tone (a sine, a weak third harmonic, a trace of the
    second), breath in a narrow band round the pitch, a puff of air at the start, a small scoop up
    into the pitch and a vibrato that comes in late. cents puts the note out of tune."""
    n = int((dur + rel + 0.02) * SR)
    t = np.arange(n) / SR
    vd = np.clip((t - 0.12) / 0.35, 0, 1) ** 2
    vph = 2 * np.pi * rate * t + rng.uniform(0, 2 * np.pi)
    c = cents - 28 * np.exp(-t / 0.035) + vib * vd * np.sin(vph) + 2.5 * wander(rng, n, 4.0)
    ph = phase(f * 2 ** (c / 1200)) + rng.random()
    tone = sine(ph) + bright * (0.035 * sine(2 * ph) + 0.10 * sine(3 * ph) + 0.02 * sine(5 * ph))
    tone *= 1 + 0.06 * vd * np.sin(vph)
    band = filt(rng.standard_normal(n), hp=f * 0.93, lp=f * 1.07, order=4)
    band /= np.sqrt(np.mean(band ** 2)) + 1e-12
    air = filt(rng.standard_normal(n), hp=1600, lp=7500)
    air /= np.sqrt(np.mean(air ** 2)) + 1e-12
    env = _env(t, dur, att, rel) * (0.88 + 0.12 * np.exp(-t / 0.18))
    puff = np.exp(-t / 0.03) * np.minimum(t / 0.004, 1)
    y = env * (tone + breath * (0.16 * band + 0.035 * air)) + breath * 0.2 * puff * air
    return fade(y, fout=0.01)


def bar_line(s):
    """'G4:.75 D5:.25 r:1 ...' -> [(Hz or None, start_beats, len_beats)] for one 4/4 bar."""
    out, pos = [], 0.0
    for tok in s.split():
        name, ln = tok.split(":")
        if name != "r":
            out.append((hz(name), pos, float(ln)))
        pos += float(ln)
    assert abs(pos - 4.0) < 1e-9, f"bar of {pos} beats: {s}"
    return out


# Our own hold-music tune in G major (bars 1 and 5 open on the run's motif, MOTIF, in G).
HOLD_LEAD = (
    "G4:.75 D5:.25 C5:.5 F5:1 E5:.5 D5:1", "E5:1.5 D5:.5 B4:1 G4:1",
    "C5:.75 G5:.25 F5:.5 E5:1 D5:.5 C5:1", "D5:1 A4:.5 B4:.5 C5:.5 B4:.5 A4:1",
    "G4:.75 D5:.25 C5:.5 F5:1 E5:.5 D5:1", "G5:1.5 F#5:.5 E5:1 B4:1",
    "C5:1 E5:.5 A5:1.5 G5:.5 E5:.5", "F#5:1 E5:.5 D5:.5 C5:1 A4:1",
    "E5:.5 G5:.5 C6:1 B5:.5 A5:.5 G5:1", "F#5:.5 A5:.5 D6:1 C6:.5 A5:.5 F#5:1",
    "B4:.5 D5:.5 F#5:1 A5:.5 F#5:.5 D5:1", "E5:.75 B5:.25 A5:.5 D6:1 C6:.5 B5:1",
    "G5:1 E5:.5 C5:.5 E5:.5 G5:.5 A5:1", "F#5:1.5 E5:.5 D5:1 A4:1",
    "C5:.5 E5:.5 G5:.5 E5:.5 A5:1 G5:1", "F#5:1 E5:.5 D5:.5 C5:.5 B4:.5 A4:1",
)
HOLD_COUNTER = (
    "B3:2 D4:2", "G4:2 E4:1 B3:1", "E4:2 G4:2", "F#4:2 A4:1 F#4:1",
    "D4:2 B3:2", "B3:1 E4:1 G4:2", "A4:2 E4:2", "D4:1 F#4:1 A4:1 C5:1",
    "G4:2 E4:2", "A4:2 F#4:2", "F#4:2 D4:2", "G4:2 B4:2",
    "E4:1.5 G4:.5 C5:2", "A4:2 F#4:1 D4:1", "E4:2 A4:2", "C5:1 A4:1 F#4:1 D4:1",
)
HOLD_CHORDS = ("B3 D4 E4 G4", "B3 E4 G4", "C4 E4 G4 B4", "A3 D4 F#4", "B3 D4 E4 G4", "B3 E4 G4", "A3 C4 E4 G4",
               "A3 C4 D4 F#4", "C4 E4 G4 B4", "A3 D4 F#4", "A3 B3 D4 F#4", "D4 E4 G4 B4", "C4 E4 G4 B4", "A3 D4 F#4",
               "A3 C4 E4 G4", "A3 C4 D4 F#4")
HOLD_ROOTS = ("G2", "E2", "C2", "D2", "G2", "E2", "A2", "D2", "C2", "D2", "B1", "E2", "C2", "D2", "A1", "D2")
# The four stems, one per piper (each in its own file, the four together are hold_queue.ogg).
STEMS = {"hold_queue": (
    ("hold_stem1", "piper 1: the lead melody (panpipe)", ("lead",)),
    ("hold_stem2", "piper 2: the counter-melody and harmony (a second, lower panpipe)", ("counter",)),
    ("hold_stem3", "piper 3: the bass and the pad", ("bass", "pad")),
    ("hold_stem4", "piper 4: the beating drone, the beat and the tape hiss", ("drone", "kick", "rim", "shaker", "hiss")),
)}


def hold_queue(T):
    """88 BPM in G major, cheerful and slightly out of tune: the hold music of the Hold Queue and
    of Azathoth's court. A panpipe lead plays our own tune (a few cents sharp, a note or two
    further off), a second, lower panpipe answers in thirds and sixths (a few cents flat, so the
    two pipers beat against each other), a round bass walks under a soft pad, and under it all a
    beating drone on G and D, a light lounge beat (soft kick, a rim on a clave, a shaker) and tape
    hiss. Everything tonal is on one worn tape (wow and flutter). Four stems, STEMS."""
    rng = T.rng
    sharp, flat = 7.0, -8.0
    for bar, line in enumerate(HOLD_LEAD):
        for i, (f, st, ln) in enumerate(bar_line(line)):
            off = -32.0 if (bar, i) in ((6, 3), (13, 2)) else 0.0  # the pipe that is off
            d = ln * T.beat_s * (0.95 if ln >= 1 else 0.85)
            T.add("lead", T.t(bar) + int(round(st * T.spb)),
                  panpipe(rng, f, d, cents=sharp + off + rng.uniform(-5, 5)), pan=-0.15,
                  gain=(1.0 if st % 1 == 0 else 0.85) * (0.9 + 0.1 * rng.random()))
    for bar, line in enumerate(HOLD_COUNTER):
        for f, st, ln in bar_line(line):
            T.add("counter", T.t(bar) + int(round(st * T.spb)),
                  panpipe(rng, f, ln * T.beat_s * 0.97, cents=flat + rng.uniform(-4, 4), vib=9.0, rate=4.7,
                          breath=1.3, bright=0.6, att=0.06, rel=0.2), pan=0.3, gain=0.9 + 0.1 * rng.random())
    for bar, ch in enumerate(HOLD_CHORDS):
        T.add("pad", T.t(bar), pad(rng, notes(ch), 4 * T.beat_s, rel=1.2, att=0.35, detune=(-7, -2, 2, 7), cut=(450, 1200)))
    bev = []
    for bar in range(BARS):
        r = hz(HOLD_ROOTS[bar])
        nxt = hz(HOLD_ROOTS[(bar + 1) % BARS])
        walk = ((0, r, 1.5, 1.0), (8, r * 1.5, 1.0, 0.8), (14, semi(nxt, -1 if bar % 2 else 2), 0.45, 0.6))
        for st, f, beats, v in walk:
            bev.append(dict(t=T.t(bar, st), f=[f], gate=beats * T.beat_s, vel=v))
    for e, y in zip(bev, synth(bev, 1.0, wave="saw", sub=1.2, amp=(0.006, 0.4, 0.7, 0.07), fenv=(0.003, 0.12, 0.0, 0.08),
                               cutoff=150, env_oct=1.0, q=0.7, rng=rng)):
        T.add("bass", e["t"], y)
    T.add_loop("drone", drone(rng, T.N, hz("G2"), beat=0.31, cuts=(220, 900), cycles=2)
               + 0.6 * drone(rng, T.N, hz("D3"), beat=0.23, cuts=(300, 1100), cycles=3, ph=1.0))
    for bus in ("lead", "counter", "pad", "bass", "drone"):
        T.buses[bus] = tape_warp(T.buses[bus], depth=0.0025, cycles=9, flutter=0.00025, swell=1.0)

    k = kick(rng, f0=120, f1=58, atau=0.12, click=0.03)
    rim = [woodblock(rng, f=1850 + 60 * i, decay=0.011) for i in range(3)]
    shk = [brush(rng, length=0.09, att=0.008, decay=0.028) for _ in range(4)]
    for bar in range(BARS):
        turn = bar in (7, 15)
        for st, v in ((0, 1.0), (6, 0.45), (8, 0.8), (14, 0.4)):
            if not (turn and st == 14):
                T.add("kick", T.t(bar, st), k, gain=v)
        for st in ((0, 6, 12) if bar % 2 == 0 else (4, 8)):
            T.add("rim", T.t(bar, st), rim[rng.integers(3)], pan=0.2, gain=0.8 + 0.2 * rng.random())
        for st in range(16):
            if turn and st >= 12 and st % 2:
                continue
            T.add("shaker", T.t(bar, st), shk[rng.integers(4)], pan=-0.25,
                  gain=(0.35, 0.2, 0.7, 0.25)[st % 4] * (0.85 + 0.3 * rng.random()))
    T.add_loop("hiss", circ_noise(rng, T.N, ch=2, hp=2800, lp=10000) * (1 + 0.15 * lfo(T.N, 23))[:, None])

    return dict(spec={
        "lead": dict(lvl=-14, verb=0.25, dly=0.12), "counter": dict(lvl=-18.5, verb=0.3, dly=0.06),
        "pad": dict(lvl=-22, verb=0.3), "bass": dict(lvl=-16.5),
        # Stem 4 soft enough on its transients (rim, shaker) to reach TARGET_LUFS alone under the
        # true-peak ceiling.
        "drone": dict(lvl=-22.5, hp=45), "kick": dict(lvl=-21), "rim": dict(lvl=-28, verb=0.15),
        "shaker": dict(lvl=-30), "hiss": dict(lvl=-36),
    }, stems=STEMS["hold_queue"], t60=1.6, verb_lp=5000, dly_beats=0.75, dly_fb=0.3, lp=8500, lp_order=2)


# name, bpm, seed, builder, loudness target (LUFS), style, purpose. Style: "classic" (floors 1-8,
# inside the tower, since v0.15e), "sphere" (floors 9-14, out into space), "boss", "calm" (canteen,
# item rooms), "alt" (the alt levels), "beyond" (beyond floor 8), "office" (the retired v0.10 floors
# 1-8), "hold" (v0.17: the Hold Queue and Azathoth, the mix and its stems). tests/unit/test_music_floors.gd
# reads the style from provenance.json. The BPM in the older
# builders' docstrings is their v0.10 tempo; the table below has the current one (9 % slower).
# v0.15e: the v0.10 office loops of floors 1-8 are retired: the classic set below took their
# floors (Mark, 18 Dec 2026). Their code stays; `--only helpdesk` (any retired name) still renders
# one into the theme folder, for a comparison or to bring it back (wire it in theme.json `music`).
RETIRED = [
    ("helpdesk", 102, 1301, helpdesk, TARGET_LUFS, "office", "floor 1: the helpdesk"),
    ("openplan", 87, 1310, openplan, TARGET_LUFS, "office", "floor 2: the open-plan office"),
    ("corporate", 120, 1302, corporate, TARGET_LUFS, "office", "floor 3: HR"),
    ("marketing", 107, 1311, marketing, TARGET_LUFS, "office", "floor 4: marketing"),
    ("service", 82, 1312, service, TARGET_LUFS, "office", "floor 5: customer service"),
    ("server", 127, 1303, server, TARGET_LUFS, "office", "floor 6: the server room"),
    ("board", 84, 1313, board, TARGET_LUFS, "office", "floor 7: the boardroom"),
    ("cloud", 136, 1314, cloud, TARGET_LUFS, "office", "floor 8: the cloud"),
    # v0.15g: the v0.10 space loops of floors 9-14 are retired too: the beyond set took their floors
    # (Mark's default on preview music-2, M4 KEEP).
    ("upper", 80, 1315, upper, TARGET_LUFS, "sphere", "floor 9: the top floor"),
    ("ascent", 91, 1304, ascent, TARGET_LUFS, "sphere", "floor 10: the roof"),
    ("strato", 84, 1316, strato, TARGET_LUFS, "sphere", "floor 11: the stratosphere office"),
    ("orbit", 87, 1317, orbit, TARGET_LUFS, "sphere", "floor 12: the orbit"),
    ("deep", 82, 1305, deep, TARGET_LUFS, "sphere", "floor 13: deep space"),
    ("conclave", 82, 1318, conclave, TARGET_LUFS, "sphere", "floor 14: the congregation of the elder Greats"),
]
# v0.15g: one loudness for every loop (TARGET_LUFS; Mark, 19 Dec 2026: "het volume wisselt soms").
TRACKS = [
    ("boss", 142, 1306, boss, TARGET_LUFS, "boss", "boss rooms"),
    ("final", 149, 1307, final, TARGET_LUFS, "boss", "final bosses"),
    ("canteen", 80, 1308, canteen, TARGET_LUFS, "calm", "the canteen"),
    ("supply", 82, 1319, supply, TARGET_LUFS, "calm", "item rooms (the treasure room): calm, no drums"),
    # v0.15e (Mark, 18 Dec 2026): the classic floors, one set per floor (classic(), CLASSIC), and
    # the track for the alt levels, in the repository and ready to wire.
    ("classic_helpdesk", 120, 1401, classic_track("helpdesk"), TARGET_LUFS, "classic", "floor 1: the helpdesk (classic)"),
    ("classic_openplan", 116, 1402, classic_track("openplan"), TARGET_LUFS, "classic", "floor 2: the open-plan office (classic)"),
    ("classic_corporate", 126, 1403, classic_track("corporate"), TARGET_LUFS, "classic", "floor 3: HR (classic)"),
    ("classic_marketing", 118, 1404, classic_track("marketing"), TARGET_LUFS, "classic", "floor 4: marketing (classic)"),
    ("classic_service", 114, 1405, classic_track("service"), TARGET_LUFS, "classic", "floor 5: customer service (classic)"),
    ("classic_server", 132, 1406, classic_track("server"), TARGET_LUFS, "classic", "floor 6: the server room (classic)"),
    ("classic_board", 122, 1407, classic_track("board"), TARGET_LUFS, "classic", "floor 7: the boardroom (classic)"),
    ("classic_cloud", 128, 1408, classic_track("cloud"), TARGET_LUFS, "classic", "floor 8: the cloud (classic)"),
    ("alt_foundry", 84, 1409, alt_foundry, TARGET_LUFS, "alt", "alt levels (not in the game yet): industrial, distorted"),
    # v0.15g: beyond floor 8, a set per floor 9-14 (beyond(), BEYOND); the top floor's is the track
    # of the music-2 preview (beyond_static until v0.15f, same seed).
    ("beyond_upper", 110, 1410, beyond_track("upper"), TARGET_LUFS, "beyond", "floor 9: the top floor (beyond)"),
    ("beyond_roof", 114, 1411, beyond_track("roof"), TARGET_LUFS, "beyond", "floor 10: the roof (beyond)"),
    ("beyond_strato", 108, 1412, beyond_track("strato"), TARGET_LUFS, "beyond", "floor 11: the stratosphere office (beyond)"),
    ("beyond_orbit", 112, 1413, beyond_track("orbit"), TARGET_LUFS, "beyond", "floor 12: the orbit (beyond)"),
    ("beyond_deep", 104, 1414, beyond_track("deep"), TARGET_LUFS, "beyond", "floor 13: deep space (beyond)"),
    ("beyond_conclave", 116, 1415, beyond_track("conclave"), TARGET_LUFS, "beyond", "floor 14: the congregation (beyond)"),
    # v0.17 (lore Q3, docs/plans/lore-q3.md 5, 6.3, 8): floor 16 and Azathoth, with four stems (STEMS).
    ("hold_queue", 88, 1501, hold_queue, TARGET_LUFS, "hold", "floor 16: the Hold Queue, and Azathoth (the full mix of its four stems)"),
]
STINGER = ("stinger", 1309, "between rooms whose loops differ")


def render_stinger(seed):
    """~1.3 s: a low drum under a short riser, then the motif through the intercom, in a dark room."""
    rng = np.random.default_rng(seed)
    n = int(1.32 * SR)
    x = np.zeros((n, 2))
    r = riser(rng, 0.3, 700, 3500)
    x[:len(r)] += 0.3 * r[:, None]
    d = taiko(rng, f=55, decay=0.5, slap=0.2, length=1.0)
    p = int(0.28 * SR)
    x[p:p + len(d)] += 0.55 * d[:n - p, None]
    m = voice_line(motif_notes(hz("A4")), 0.22, tail=0.3, detune=6)
    m = m[:n - p]
    x[p:p + len(m)] += m[:, None]
    ir = reverb_ir(rng, t60=0.6, lp=3500, predelay=0.008)
    wet = np.zeros_like(x)
    for ch in range(2):
        wet[:, ch] = np.convolve(x[:, ch], ir[:, ch])[:n]
    x = fade(x + 0.3 * wet, fout=0.12)
    y, gr = master(np.concatenate([x, np.zeros((int(0.2 * SR), 2))]), TARGET_LUFS, lp=9000, loop=False)
    return fade(y[:n], fout=0.02), gr


# ---------------------------------------------------------------- encode and check
_CRC = []
for _i in range(256):
    _c = _i << 24
    for _ in range(8):
        _c = ((_c << 1) ^ 0x04C11DB7) if _c & 0x80000000 else (_c << 1)
    _CRC.append(_c & 0xFFFFFFFF)


def fix_ogg_serial(raw, serial):
    """libsndfile picks a random Ogg stream serial number; pin it (and redo each page CRC) so a
    re-render is byte-identical, not only sample-identical."""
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


OGG_BLOCK = 1 << 20  # frames


def _ogg(data, lvl, serial=0x0B5E55ED):
    """Encode to Ogg Vorbis. libsndfile 1.2.2 crashes (SIGSEGV) on one Vorbis write of 2^21 frames
    or more (16 MiB of stereo float), so longer loops (v0.9's slow ones) are written in blocks;
    shorter ones keep the single write, so their bytes stay the same as before."""
    b = io.BytesIO()
    if len(data) < 2 * OGG_BLOCK:
        sf.write(b, data, SR, format="OGG", subtype="VORBIS", compression_level=float(lvl))
    else:
        with sf.SoundFile(b, "w", SR, data.shape[1], format="OGG", subtype="VORBIS", compression_level=float(lvl)) as f:
            for i in range(0, len(data), OGG_BLOCK):
                f.write(data[i:i + OGG_BLOCK])
    return fix_ogg_serial(b.getvalue(), serial)


def encode(x, max_kb):
    """Best Vorbis quality (lowest compression level, 0.025 grid) that fits max_kb; then re-scale
    if the decoded signal overshoots the true-peak ceiling."""
    data = x.astype(np.float32)
    grid = np.round(np.arange(0.0, MAX_VORBIS_LEVEL + 0.0001, 0.025), 3)  # if even the top level is too big,
    # the file may run over max_kb; the total budget below still holds the line
    lo, hi = 0, len(grid) - 1          # binary search: size falls as the level rises
    while lo < hi:
        mid = (lo + hi) // 2
        if len(_ogg(data, grid[mid])) / 1024 <= max_kb:
            hi = mid
        else:
            lo = mid + 1
    lvl = float(grid[lo])
    for _ in range(4):
        raw = _ogg(data, lvl)
        tp = true_peak_db(sf.read(io.BytesIO(raw))[0])
        if tp <= TRUE_PEAK_DB - 0.05:
            break
        data = (data * 10 ** ((TRUE_PEAK_DB - 0.2 - tp) / 20)).astype(np.float32)
    return raw, lvl


def check_file(path, expected_frames=None, bpm=None):
    x, sr = sf.read(str(path))
    assert sr == SR and x.ndim == 2 and x.shape[1] == 2, f"{path.name}: not 44.1 kHz stereo"
    d = np.abs(np.diff(x, axis=0)).max(1)
    seam = float(np.abs(x[0] - x[-1]).max())
    w = int(0.05 * SR)
    rms = float(np.sqrt(np.mean(x ** 2)))
    head, tail = np.sqrt(np.mean(x[:w] ** 2)), np.sqrt(np.mean(x[-w:] ** 2))
    ref = 0.0
    if bpm:  # the same head/tail measure across the internal bar 8 -> 9 line, for comparison
        b9 = int(round(8 * 4 * 60 / bpm * SR))
        ref = db(np.sqrt(np.mean(x[b9:b9 + w] ** 2))) - db(np.sqrt(np.mean(x[b9 - w:b9] ** 2)))
    nf = fast_len(len(x))
    X = np.abs(np.fft.rfft(x.mean(1), nf)) ** 2
    f = np.fft.rfftfreq(nf, 1 / SR)
    return dict(
        file=path.name, frames=len(x), seconds=len(x) / SR, kb=path.stat().st_size / 1024,
        nan=bool(np.isnan(x).any()), peak_db=db(np.abs(x).max()), true_peak_db=true_peak_db(x),
        rms_db=db(rms), lufs=lufs(x), st_span=st_span(x), head_tail_db=db(head) - db(tail), bar9_db=ref,
        seam_ratio=seam / (np.percentile(d, 99.9) + 1e-12),
        hf_pct=100 * float(X[f > 8000].sum() / X.sum()),
        len_err_ms=(abs(len(x) - expected_frames) / SR * 1000) if expected_frames else 0.0,
    )


ACTIVE = ({f"{t[0]}.ogg" for t in TRACKS} | {"stinger.ogg"}
          | {f"{st[0]}.ogg" for t in TRACKS for st in STEMS.get(t[0], ())})
# v0.17: the stems at their mix_gain_db, summed, read as loud as the decoded mix (to STEM_SUM_LU), and
# the difference stays STEM_RESIDUAL_DB under it. Before Vorbis the sum is exact (the render prints it);
# after, five separately coded files differ by the codec's own noise (about -21 dB, most of it in the
# breath, the shaker and the hiss above 3 kHz). A stem left out or a wrong gain shows as -10 dB or worse.
STEM_SUM_LU = 0.2
STEM_RESIDUAL_DB = -14.0


def check_stems(mix_name, files):
    """v0.17: decode a mix and its stems, play each stem at its mix_gain_db and sum: the sum must be
    the mix (its loudness within STEM_SUM_LU, the difference at least STEM_RESIDUAL_DB under it),
    and every stem as long as the mix. Returns (flags, loudness difference, residual dB)."""
    stems = sorted((f, m) for f, m in files.items() if m.get("stem_of") == mix_name)
    mix = sf.read(str(OUT_DIR / mix_name))[0]
    if len(stems) != len(STEMS.get(mix_name[:-4], ())):
        return ["stems missing"], 0.0, 0.0
    acc = np.zeros_like(mix)
    for f, m in stems:
        x = sf.read(str(OUT_DIR / f))[0]
        if x.shape != mix.shape:
            return [f"{f} length"], 0.0, 0.0
        acc += x * 10 ** (m["mix_gain_db"] / 20)
    dl = lufs(acc) - lufs(mix)
    res = db(np.sqrt(np.mean((acc - mix) ** 2))) - db(np.sqrt(np.mean(mix ** 2)))
    flags = []
    if abs(dl) > STEM_SUM_LU:
        flags.append("stem sum loudness")
    if res > STEM_RESIDUAL_DB:
        flags.append("stem sum")
    return flags, dl, res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", help="render only these tracks (names, a retired one, or 'stinger')")
    ap.add_argument("--check", action="store_true", help="only verify the files that are already there")
    ap.add_argument("-v", "--verbose", action="store_true", help="print per-bus levels")
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prov_path = OUT_DIR / "provenance.json"
    prov = json.loads(prov_path.read_text()) if prov_path.exists() else {}
    files = prov.setdefault("files", {})
    wanted = set(args.only) if args.only else None
    known = {t[0] for t in TRACKS + RETIRED} | {"stinger"}
    if wanted and wanted - known:
        raise SystemExit(f"unknown track(s): {sorted(wanted - known)}")
    if not wanted and not args.check:
        files.clear()  # a full render writes the active set only: no stale (retired) entries

    if not args.check:
        for name, bpm, seed, fn, target, style, purpose in TRACKS + RETIRED:
            if (wanted and name not in wanted) or (not wanted and any(name == r[0] for r in RETIRED)):
                continue
            t0 = time.time()
            T = Track(name, bpm, seed)
            cfg = fn(T)
            parts = None
            if cfg.get("stems"):
                mx, parts = T.mix_stems(cfg["spec"], cfg["stems"], cfg["t60"], cfg["verb_lp"], cfg["dly_beats"],
                                        cfg["dly_fb"], args.verbose)
            else:
                mx = T.mix(cfg["spec"], cfg["t60"], cfg["verb_lp"], cfg["dly_beats"], cfg["dly_fb"], cfg.get("pre_fx"), args.verbose)
            del T.buses
            y, gr, *rest = master(mx, target, lp=cfg.get("lp", 13000), lp_order=cfg.get("lp_order", 1), stems=parts)
            raw, lvl = encode(y, min(MAX_FILE_KB, KB_PER_SECOND * T.N / SR))
            (OUT_DIR / f"{name}.ogg").write_bytes(raw)
            base = dict(bpm=bpm, bars=BARS, beats_per_bar=4, frames=T.N, seconds=round(T.N / SR, 4),
                        loop=True, generator=GENERATOR, seed=seed, date=RENDER_DATE, samples="none",
                        licence="original; same licence as the repository", loudness_target_lufs=target)
            files[f"{name}.ogg"] = dict(purpose=purpose, style=style, **base, vorbis_compression_level=lvl,
                                        music_version=MUSIC_VERSION)
            if parts:
                files[f"{name}.ogg"]["stems"] = [f"{st[0]}.ogg" for st in cfg["stems"]]
            print(f"  rendered {name:10s} {time.time() - t0:5.1f} s  limiter GR max {gr:4.1f} dB  vorbis level {lvl}")
            # v0.17: each stem is the mix's own part through the mix's master chain (master(stems=)),
            # then raised to TARGET_LUFS so that it also stands alone and passes the loop checks;
            # mix_gain_db is the gain that undoes the raise: the four stems played at their
            # mix_gain_db sum to the mix (check_stems proves it on the decoded files).
            if rest:
                res = db(np.sqrt(np.mean((np.sum(rest[0], axis=0) - y) ** 2))) - db(np.sqrt(np.mean(y ** 2)))
                print(f"  {name}: its mastered stems summed differ from the mix by {res:.1f} dB (before Vorbis)")
            for (sname, spurpose, _), part in zip(cfg.get("stems") or (), rest[0] if rest else ()):
                rise = TARGET_LUFS - lufs(part)
                ceiling = TRUE_PEAK_DB - 0.35
                tp = true_peak_db(part) + rise
                if tp > ceiling:
                    print(f"  {sname}: true peak {tp:.2f} dBFS at the loudness target; turned down to the ceiling")
                    rise -= tp - ceiling
                sy = part * 10 ** (rise / 20)
                sraw, slvl = encode(sy, min(MAX_FILE_KB, STEM_KB_PER_SECOND * T.N / SR))
                (OUT_DIR / f"{sname}.ogg").write_bytes(sraw)
                dec = sf.read(io.BytesIO(sraw))[0]
                gain = db(float(np.sum(dec * part) / np.sum(dec * dec)))  # least squares: file -> its part of the mix
                files[f"{sname}.ogg"] = dict(
                    purpose=f"{spurpose}; a stem of {name}.ogg", style=style, stem_of=f"{name}.ogg", **base,
                    mix_gain_db=round(gain, 3), lufs_in_mix=round(lufs(part), 2), vorbis_compression_level=slvl,
                    music_version=MUSIC_VERSION)
                print(f"  rendered {sname:10s} in the mix at {lufs(part):6.2f} LUFS, file +{rise:5.2f} dB, "
                      f"mix_gain_db {gain:6.2f}, vorbis level {slvl}")
        if not wanted or "stinger" in wanted:
            name, seed, purpose = STINGER
            y, gr = render_stinger(seed)
            raw, lvl = encode(y, 40)
            (OUT_DIR / f"{name}.ogg").write_bytes(raw)
            files[f"{name}.ogg"] = dict(
                purpose=purpose, style="stinger", bpm=None, bars=None, frames=len(y), seconds=round(len(y) / SR, 4), loop=False,
                generator=GENERATOR, seed=seed, date=RENDER_DATE, samples="none",
                licence="original; same licence as the repository", loudness_target_lufs=TARGET_LUFS,
                vorbis_compression_level=lvl, music_version=MUSIC_VERSION)
            print("  rendered stinger")
        prov.update({
            "note": "original, rendered by tools/music/render.py, same licence as the repo",
            "samples": "none: every sound is synthesised from oscillators, noise and envelopes",
            "render_command": "uv run --quiet --with numpy --with soundfile python tools/music/render.py",
            "motif": {"intervals_semitones": [m[0] for m in MOTIF], "rhythm_beats": [[m[1], m[2]] for m in MOTIF],
                      "in_A": "A4 E5 D5 G5", "description": "our own four-note hold-music figure, the run's identity"},
            "true_peak_ceiling_dbfs": TRUE_PEAK_DB,
        })
        prov["files"] = dict(sorted(files.items()))
        prov_path.write_text(json.dumps(prov, indent=2) + "\n")

    # Self-check every file in provenance.
    print(f"\n{'file':15s} {'sec':>7s} {'KB':>6s} {'peak':>6s} {'TP':>6s} {'RMS':>6s} {'LUFS':>6s} "
          f"{'span':>5s} {'hd-tl':>6s} {'bar9':>5s} {'seam':>5s} {'>8k%':>5s}")
    ok, total, seen = True, 0, {}
    for fname, meta in sorted(files.items()):
        p = OUT_DIR / fname
        if not p.exists():
            print(f"{fname}: MISSING")
            ok = False
            continue
        r = check_file(p, meta.get("frames"), meta.get("bpm"))
        if fname in ACTIVE:  # the budget is the theme's own set; a retired one rendered on request is extra
            total += p.stat().st_size
        flags = []
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        if digest in seen:  # v0.9: every floor has its own loop, so no two files may be the same
            flags.append(f"same as {seen[digest]}")
        seen[digest] = fname
        if meta.get("style") not in ("office", "sphere", "boss", "calm", "stinger", "classic", "alt", "beyond", "hold"):
            flags.append("style")
        if r["nan"]:
            flags.append("NaN")
        if r["kb"] > MAX_FILE_KB:
            flags.append("size")
        if r["true_peak_db"] > TRUE_PEAK_DB + 0.05:
            flags.append("true peak")
        if meta.get("loop"):
            if r["len_err_ms"] > 1.0 or abs(r["seconds"] - BARS * 4 * 60 / meta["bpm"]) > 0.001:
                flags.append("length")
            if r["seam_ratio"] > 1.0:
                flags.append("seam")
            # v0.15g (Mark, 19 Dec 2026: "het volume wisselt soms"): one loudness for every loop,
            # and no long swells or dips inside one.
            if abs(r["lufs"] - TARGET_LUFS) > LUFS_TOL:
                flags.append("loudness")
            if r["st_span"] > MAX_ST_SPAN:
                flags.append("span")
        stem_note = ""
        if meta.get("stems"):
            sflags, dl, res = check_stems(fname, files)
            flags += sflags
            stem_note = f"  stems summed: {dl:+.2f} LU, difference {res:.1f} dB"
        ok &= not flags
        print(f"{fname:15s} {r['seconds']:7.3f} {r['kb']:6.1f} {r['peak_db']:6.2f} {r['true_peak_db']:6.2f} "
              f"{r['rms_db']:6.1f} {r['lufs']:6.1f} {r['st_span']:5.1f} {r['head_tail_db']:6.1f} {r['bar9_db']:5.1f} {r['seam_ratio']:5.2f} {r['hf_pct']:5.2f} "
              f"{' '.join(flags)}{stem_note}")
    print("peak/TP in dBFS (TP = 4x oversampled), LUFS = integrated (BS.1770), span = 3 s loudness, 95th - 5th percentile (LU);\n"
          "hd-tl = RMS of the first 50 ms\n"
          "minus the last 50 ms (dB), bar9 = the same across the internal bar 8 -> 9 line for comparison;\n"
          "seam = jump at the loop point / 99.9th percentile of sample steps (< 1: no click); >8k% = energy share")
    for name in sorted(ACTIVE - set(files)):
        print(f"{name}: an active track without provenance (render it)")
        ok = False
    print(f"total {total / 1024:.1f} KB ({total} bytes, the active tracks)")
    if total >= TOTAL_LIMIT:
        print("total size over budget")
        ok = False
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
