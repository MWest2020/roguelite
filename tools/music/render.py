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
RENDER_DATE = "2026-12-14"  # bump when the music changes
REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "themes" / "b_helpdesk" / "audio" / "music"
GENERATOR = "tools/music/render.py"
TRUE_PEAK_DB = -3.0          # ceiling for every file (4x oversampled estimate)
KB_PER_SECOND = 10.8         # Vorbis budget per second of loop (about 86 kbit/s)
MAX_FILE_KB = 400            # and never more than this per file (the long, slow loops)
MAX_VORBIS_LEVEL = 0.9       # libsndfile's Vorbis encoder can crash (SIGSEGV) at levels near 1.0
TOTAL_LIMIT = 7_000_000      # all files together (v0.9: 18 loops and the stinger; v0.8 had 3 MB for 8)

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


def siren(rng, f_from, f_to, dur, wobble_hz=2.0):
    """A synthetic rising alarm-ish pad: root and fifth, pitch climbing with a wobble."""
    n = int((dur + 0.3) * SR)
    t = np.arange(n) / SR
    f = f_from * (f_to / f_from) ** np.clip(t / dur, 0, 1) * 2 ** (35 / 1200 * np.sin(2 * np.pi * wobble_hz * t))
    out = np.zeros((n, 2))
    for ch, dc in ((0, -9), (1, 9)):
        x = np.zeros(n)
        for mult in (1.0, 1.5):
            fd = f * mult * 2 ** (dc / 1200)
            x += saw(phase(fd) + rng.random(), fd / SR)
        out[:, ch] = filt(x, lp=1800, hp=150)
    env = np.clip(t / dur, 0, 1) ** 1.5 * np.where(t < dur, 1.0, np.exp(-np.maximum(t - dur, 0) / 0.06))
    return fade(norm(out) * env[:, None], fout=0.01)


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


def handshake(rng, dur=1.1):
    """Two machines agreeing to talk: a tone, a sweep, a fast two-tone trill and a burst of
    chattering noise, squeezed into a telephone band. Our own sequence."""
    parts = [sine(phase(1150.0, int(0.14 * SR)))]
    m = int(0.18 * SR)
    tt = np.arange(m) / SR
    parts.append(sine(phase(650 * (2400 / 650) ** (tt / tt[-1]))))
    m = int(0.3 * SR)
    tt = np.arange(m) / SR
    parts.append(sine(phase(1500 + 700 * np.sign(np.sin(2 * np.pi * 38 * tt)))))
    rest = int(dur * SR) - sum(len(p) for p in parts)
    nz = filt(rng.standard_normal(rest), hp=700, lp=3000) * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * np.arange(rest) / SR))
    parts.append(0.7 * norm(nz))
    x = filt(np.concatenate(parts), hp=320, lp=3300)
    t = np.arange(len(x)) / SR
    env = np.clip(np.minimum(t / 0.005, (dur - t) / 0.03), 0, 1)
    return fade(norm(x) * env, fout=0.003)


def ringback(dur=0.9):
    """A soft ring-back burst: two close sines that beat against each other."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.clip(np.minimum(t / 0.01, (dur - t) / 0.02), 0, 1)
    return fade(0.5 * (sine(phase(400.0, n)) + sine(phase(450.0, n))) * env, fout=0.003)


def boom(rng, f0=95.0, f1=42.0, decay=0.7, skin=0.25, length=1.8):
    """A big ritual drum (or a tom when tuned up and short): a pitched body and a skin."""
    b = kick(rng, f0=f0, f1=f1, ptau=0.05, atau=decay, hold=0.04, length=length, click=0.0, drive=1.3)
    t = np.arange(len(b)) / SR
    s = filt(rng.standard_normal(len(b)), hp=180, lp=1100) * np.exp(-t / 0.09)
    return fade(norm(b + skin * norm(s)), fout=0.05)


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


def choir(rng, freqs, dur, v_from="o", v_to="a", rel=2.0, att=1.5, detune=(-14, -6, 0, 6, 14)):
    """A wordless choir (synthesised, no recorded voices): detuned saws with their own slow
    vibrato through vowel formants that morph from one vowel to the next over the chord."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    m = 0.5 - 0.5 * np.cos(np.pi * np.minimum(t / (dur + rel), 1))
    for ch in range(2):
        acc = np.zeros(n)
        for f in freqs:
            for dc in detune:
                vib = 2 ** ((dc + 6 * np.sin(2 * np.pi * (4.8 + 0.6 * rng.random()) * t + 6 * rng.random())) / 1200)
                fd = f * vib
                acc += saw(phase(fd) + rng.random(), fd / SR)
        out[:, ch] = vowel(acc, v_from) * (1 - m) + vowel(acc, v_to) * m
    env = adsr(t, att, 1.0, 1.0, rel / 4.6, dur)
    return fade(norm(out * env[:, None]), fout=0.05)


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


def lufs(x):
    """Integrated loudness estimate (K-weighting by FFT, 400 ms blocks, BS.1770 gating)."""
    n = len(x)

    def kw(X, f, nf):
        f = np.maximum(f, 1e-3)
        g = 10 ** (4 / 20)
        k = np.sqrt((1 + (g * f / 1500) ** 2) / (1 + (f / 1500) ** 2)) / np.sqrt(1 + (38 / f) ** 4)
        return X * k[:, None]

    y = circ_op(x, kw)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    cs = np.concatenate([np.zeros((1, 2)), np.cumsum(y ** 2, 0)])
    st = np.arange(0, max(1, n - blk + 1), hop)
    end = np.minimum(st + blk, n)
    z = ((cs[end] - cs[st]) / blk).sum(1)
    lk = -0.691 + 10 * np.log10(z + 1e-20)
    g1 = lk > -70
    if not g1.any():
        return -99.0
    rel = -0.691 + 10 * np.log10(z[g1].mean()) - 10
    return float(-0.691 + 10 * np.log10(z[g1 & (lk > rel)].mean()))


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
def limiter(x, ceiling, block=256):
    """Circular look-ahead peak limiter: block peaks -> held minimum gain -> smooth curve."""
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
    y = x * gs[:, None]
    return np.clip(y, -ceiling, ceiling), float(-db(gs.min()))


def master(x, target, lp=13000, lp_order=1):
    """EQ (25 Hz high-pass, gentle top roll-off, -3 dB dip around 2-4 kHz for SFX room, mono below
    140 Hz), then gain to the loudness target through the limiter, under the true-peak ceiling."""
    def eq(X, f, nf):
        h = _resp(f, hp=25, order=2) * _resp(f, lp=lp, order=lp_order) * _resp(f, peaks=((3000, -3.0, 0.8),))
        Y = X * h[:, None]
        M = (Y[:, 0] + Y[:, 1]) / 2
        S = (Y[:, 0] - Y[:, 1]) / 2 * _resp(f, hp=140, order=4)
        return np.stack([M + S, M - S], 1)

    y = circ_op(x, eq)
    ceiling = 10 ** ((TRUE_PEAK_DB - 0.7) / 20)
    g = 10 ** ((target - lufs(y)) / 20)
    for _ in range(5):
        z, gr = limiter(y * g, ceiling)
        cur = lufs(z)
        if abs(cur - target) < 0.05:
            break
        g *= 10 ** ((target - cur) / 20)
    z, gr = limiter(y * g, ceiling)
    tp = true_peak_db(z)
    if tp > TRUE_PEAK_DB - 0.35:
        z *= 10 ** ((TRUE_PEAK_DB - 0.35 - tp) / 20)
    return z, gr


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


# ================================================================ tracks
def four_floor(T, k, skip=(), gain=None):
    for bar in range(BARS):
        for b in range(4):
            if (bar, b) in skip:
                continue
            T.kick_at(T.t(bar, 4 * b), k, gain=(gain(bar, b) if gain else 1.0))


def helpdesk(T):
    """122 BPM: minimal, kick/off-beat hats/rolling bass, printer as percussion."""
    rng = T.rng
    four_floor(T, kick(rng, f0=155, f1=50, atau=0.19, click=0.22, drive=1.4), skip={(7, 3), (15, 3)})
    hats = [hat(rng, decay=0.032) for _ in range(4)]
    for bar in range(BARS):
        sec = bar // 4
        for b in range(4):
            T.add("hat", T.t(bar, 4 * b + 2), hats[rng.integers(4)], pan=0.12, gain=0.85 + 0.15 * rng.random())
            if sec >= 1 and b in (0, 2):
                T.add("hat", T.t(bar, 4 * b + 3), hats[rng.integers(4)], pan=-0.12, gain=0.3)
            if sec == 3 and b == 3:
                T.add("hat", T.t(bar, 15), hats[rng.integers(4)], pan=-0.2, gain=0.35)
    for st in range(12, 16):
        T.add("hat", T.t(7, st), hats[st % 4], gain=0.45 + 0.15 * (st - 12))
    sn = snare(rng, tone=190, decay=0.09)
    for i, st in enumerate((8, 10, 12, 13, 14, 14.5, 15, 15.5)):
        T.add("perc", T.t(15, st), sn, gain=0.35 + 0.09 * i)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 500, 4500))

    roots = ["A1"] * 8 + ["F1", "F1", "G1", "G1"] + ["A1", "A1", "A1", "E1"]
    ev = []
    for bar in range(2, BARS):
        r = hz(roots[bar])
        curve = np.sin(np.pi * bar / BARS) ** 2
        for b in range(4):
            if bar in (7, 15) and b == 3:
                continue
            for st, vel in ((1, 0.7), (2, 1.0), (3, 0.75)):
                mult = 2.0 if (st == 3 and b == 3 and bar % 2) else 1.0
                ev.append(dict(t=T.t(bar, 4 * b + st), f=[r * mult], vel=vel, gate=T.step_s * 0.55,
                               cut=1.0 + 0.8 * curve, acc=vel))
    for e, y in zip(ev, synth(ev, 0.3, wave="saw", sub=0.6, amp=(0.002, 0.12, 0.5, 0.025),
                              fenv=(0.001, 0.07, 0.0, 0.05), cutoff=260, env_oct=2.2, q=1.1, rng=rng)):
        T.add("bass", e["t"], y)

    chords = {"A": ["A3", "C4", "E4", "G4"], "F": ["F3", "A3", "C4", "E4"], "G": ["G3", "B3", "D4", "E4"],
              "E": ["E3", "G3", "B3", "D4"]}
    ev = []
    for bar in range(4, BARS):
        sec = bar // 4
        steps = {1: [6] if bar % 2 == 0 else [], 2: [6] + ([13] if bar % 2 else []), 3: [3, 6] if bar % 2 == 0 else [6, 14]}[sec]
        for st in steps:
            ev.append(dict(t=T.t(bar, st), f=[hz(n) for n in chords[roots[bar][0]]], gate=0.08, vel=0.8 + 0.2 * rng.random()))
    for e, y in zip(ev, synth(ev, 0.45, wave="saw", detune=(-8, 8), amp=(0.001, 0.09, 0.0, 0.08),
                              fenv=(0.001, 0.06, 0.0, 0.06), cutoff=600, env_oct=2.6, q=2.0, rng=rng)):
        T.add("stab", e["t"], y, pan=-0.15)

    # Printer: in half of the bars, two alternating syncopated figures; a page eject at the fill.
    clunks = [printer_clunk(rng) for _ in range(3)]
    for i, bar in enumerate((3, 5, 6, 9, 10, 12, 13, 14)):
        if i % 2 == 0:
            for st in (3, 10):
                T.add("printer", T.t(bar, st), clunks[rng.integers(3)], pan=0.3)
            T.add("printer", T.t(bar, 11), stepper_whine(rng, 3 * T.step_s, 700, 1050), pan=0.3, gain=0.5)
        else:
            for st in (6, 13):
                T.add("printer", T.t(bar, st), clunks[rng.integers(3)], pan=0.3, gain=0.9)
            T.add("printer", T.t(bar, 1), stepper_whine(rng, 2 * T.step_s, 900, 640), pan=0.3, gain=0.5)
    T.add("printer", T.t(7, 13), stepper_whine(rng, 3 * T.step_s, 600, 1400), pan=0.3, gain=0.6)
    T.add("printer", T.t(7, 15), printer_clunk(rng, big=True), pan=0.3)

    # Fluorescent buzz, gated into a flicker on the off-beats in half the loop.
    buzz = circ_tone(T.N, 100.0, (1.0, 0.6, 0.45, 0.3, 0.22, 0.15, 0.1, 0.07))
    hits = [(T.t(bar, st), 1.6 * T.step_s) for bar in list(range(4, 8)) + list(range(12, 16)) for st in (2, 6, 10, 14)]
    T.add_loop("hum", buzz * T.gate(hits, att=0.01, rel=0.04))

    tonic = hz("A4")
    for bar in (4, 12):
        T.add("motif", T.t(bar, 4), voice_line(motif_notes(tonic), T.beat_s), pan=-0.25)

    return dict(spec={
        "kick": dict(lvl=-9), "hat": dict(lvl=-25), "perc": dict(lvl=-22, verb=0.2),
        "bass": dict(lvl=-14, duck=0.25), "stab": dict(lvl=-20, verb=0.25, dly=0.3, duck=0.2),
        "printer": dict(lvl=-24, verb=0.08), "hum": dict(lvl=-27, hp=45),
        "motif": dict(lvl=-21, verb=0.15, dly=0.2), "fx": dict(lvl=-25, verb=0.3),
    }, t60=1.4, verb_lp=5000, dly_beats=0.75, dly_fb=0.38)


def corporate(T):
    """124 BPM: tighter and brighter; chord stabs, clap on 2 and 4, phone warble, typing."""
    rng = T.rng
    four_floor(T, kick(rng, f0=165, f1=52, atau=0.17, click=0.25, drive=1.5), skip={(15, 3)})
    cl = clap(rng)
    hats = [hat(rng, decay=0.03, base=360) for _ in range(4)]
    shaker = [hat(rng, decay=0.018, metal=0.2, hp=5000, lp=9000) for _ in range(3)]
    ohat = hat(rng, decay=0.16, base=360, length=0.5)
    for bar in range(BARS):
        sec = bar // 4
        for st in (4, 12):
            T.add("clap", T.t(bar, st), cl, gain=0.95)
        for b in range(4):
            T.add("hat", T.t(bar, 4 * b + 2), hats[rng.integers(4)], pan=0.15, gain=0.9)
            if sec >= 1:
                for s in (1, 3):
                    T.add("hat", T.t(bar, 4 * b + s), shaker[rng.integers(3)], pan=-0.25, gain=0.35)
        if sec >= 2:
            T.add("hat", T.t(bar, 14), ohat, pan=0.1, gain=0.6)
    for st in (13, 14, 15, 15.5):
        T.add("clap", T.t(7, st), cl, gain=0.4 + 0.1 * (st - 13))
    for i, st in enumerate(np.arange(8, 16, 0.5)):
        T.add("clap", T.t(15, st), cl, gain=0.2 + 0.04 * i)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 600, 5000))

    chords = [["F3", "A3", "C4", "E4"], ["G3", "B3", "D4", "A4"], ["A3", "C4", "E4", "B4"], ["E3", "G3", "B3", "D4"]]
    roots = ["F2", "G2", "A2", "E2"]
    rhythms = {0: (2, 10), 1: (2, 7, 10), 2: (2, 5, 10, 13), 3: (2, 6, 7, 10, 14)}
    ev, bev = [], []
    for bar in range(BARS):
        sec, ci = bar // 4, (bar // 2) % 4
        for st in rhythms[sec]:
            if bar == 15 and st >= 12:
                continue
            ev.append(dict(t=T.t(bar, st), f=[hz(n) for n in chords[ci]], gate=0.07, vel=0.85 + 0.15 * rng.random()))
        r = hz(roots[ci])
        for st in (2, 6, 10, 14):
            if bar == 15 and st == 14:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r * (2 if (st == 14 and sec >= 2) else 1)], gate=T.step_s * 1.3, vel=1.0))
        if bar % 2 and bar != 15:
            bev.append(dict(t=T.t(bar, 15), f=[r * 1.5], gate=T.step_s * 0.6, vel=0.7))
    for e, y in zip(ev, synth(ev, 0.4, wave="saw", detune=(-7, 7), amp=(0.001, 0.08, 0.0, 0.06),
                              fenv=(0.001, 0.08, 0.1, 0.05), cutoff=1400, env_oct=2.0, q=1.4, rng=rng)):
        T.add("stab", e["t"], y, pan=0.1)
    for e, y in zip(bev, synth(bev, 0.4, wave="square", sub=0.5, amp=(0.002, 0.15, 0.6, 0.03),
                               fenv=(0.001, 0.08, 0.0, 0.05), cutoff=320, env_oct=2.0, q=1.2, rng=rng)):
        T.add("bass", e["t"], y)

    # Phone: a two-tone warble in three of the sixteen bars.
    for bar, (fa, fb_) in ((3, ("E5", "G5")), (7, ("E5", "G5")), (11, ("A5", "C6"))):
        ring = warble(hz(fa), hz(fb_), 0.42)
        T.add("phone", T.t(bar, 8 if bar != 7 else 12), ring, pan=0.35)
        if bar != 7:
            T.add("phone", T.t(bar, 12), ring, pan=0.35)

    # Keyboard clatter as ghost percussion in half the bars; a burst before the drop.
    ticks = [key_tick(rng) for _ in range(6)]
    for bar in (2, 5, 6, 9, 10, 13, 14, 15):
        count = {0: 4, 1: 6, 2: 8, 3: 10}[bar // 4] + (6 if bar == 15 else 0)
        for p in rng.choice(32, count, replace=False):
            T.add("keys", T.t(bar, p / 2) + int(rng.normal(0, 0.004) * SR), ticks[rng.integers(6)],
                  pan=-0.4 + 0.3 * rng.random(), gain=0.5 + 0.5 * rng.random())

    return dict(spec={
        "kick": dict(lvl=-9), "clap": dict(lvl=-18, verb=0.15), "hat": dict(lvl=-25),
        "bass": dict(lvl=-15, duck=0.3), "stab": dict(lvl=-19, verb=0.2, dly=0.25, duck=0.25),
        "phone": dict(lvl=-24, verb=0.15, dly=0.25), "keys": dict(lvl=-26), "fx": dict(lvl=-25, verb=0.3),
    }, t60=1.1, verb_lp=5500, dly_beats=0.5, dly_fb=0.3)


ACID = (  # (semitones or None, accent, slide into next) - our own 16-step figure
    (0, 1, 0), (None, 0, 0), (12, 0, 1), (0, 0, 0), (3, 0, 0), (0, 1, 0), (None, 0, 0), (10, 0, 1),
    (0, 0, 0), (0, 1, 0), (7, 0, 0), (None, 0, 0), (0, 0, 0), (5, 0, 1), (3, 0, 0), (12, 1, 0))


def server(T):
    """126 BPM: rack hum and fan, a squelchy resonant bassline, relay clicks, LED bleeps."""
    rng = T.rng
    four_floor(T, kick(rng, f0=160, f1=48, atau=0.2, click=0.2, drive=1.6), skip={(7, 3), (15, 2), (15, 3)})
    hats = [hat(rng, decay=0.03, base=300) for _ in range(4)]
    cl = clap(rng, tail=0.1)
    for bar in range(BARS):
        sec = bar // 4
        for b in range(4):
            T.add("hat", T.t(bar, 4 * b + 2), hats[rng.integers(4)], pan=0.15)
            if sec >= 1:
                for s in (1, 3):
                    T.add("hat", T.t(bar, 4 * b + s), hats[rng.integers(4)], pan=-0.2, gain=0.25 + 0.1 * (s == 3))
        if sec >= 2:
            for st in (4, 12):
                T.add("clap", T.t(bar, st), cl)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 400, 4000))

    tonic = hz("E2")
    ev = []
    for bar in range(2, BARS):
        sec = bar // 4
        pat = list(ACID)
        if sec == 2 and bar % 4 < 2:
            pat = pat[3:] + pat[:3]
        curve = np.sin(np.pi * (bar + 0.5) / BARS) ** 2
        prev = None
        for st, (s, accent, slide) in enumerate(pat):
            if s is None or (bar in (7, 15) and st >= 12):
                prev = None
                continue
            if sec >= 1 and bar % 2 and st >= 12:
                s += 5
            f = semi(tonic, s)
            ev.append(dict(t=T.t(bar, st), f=[f], frm=prev, vel=0.8 + 0.2 * accent,
                           gate=T.step_s * (1.02 if slide else 0.55), cut=1.0 + 2.0 * curve,
                           acc=1.0 + 0.6 * accent, q=6.0 + 5.0 * accent))
            prev = f if slide else None
    for e, y in zip(ev, synth(ev, 2.2 * T.step_s, wave="saw", amp=(0.002, 0.25, 0.7, 0.02),
                              fenv=(0.001, 0.12, 0.0, 0.05), cutoff=170, env_oct=2.0, post_drive=1.4,
                              glide=0.03, rng=rng)):
        T.add("acid", e["t"], y)

    rc = [relay_click(rng, ping=2800 + 600 * rng.random()) for _ in range(3)]
    for bar in (1, 2, 5, 6, 9, 10, 13, 14):
        for st in (3, 11) + ((14,) if bar >= 8 else ()):
            T.add("relay", T.t(bar, st), rc[rng.integers(3)], pan=-0.35)
    for st in np.arange(12, 16, 0.5):
        T.add("relay", T.t(7, st), rc[rng.integers(3)], pan=-0.35 + 0.1 * (st - 12), gain=0.6)

    leds = [hz(n) for n in ("B5", "D6", "E6", "G6")]
    for bar in (2, 3, 6, 7, 10, 11, 14, 15):
        for st in rng.choice(16, int(rng.integers(2, 5)), replace=False):
            T.add("led", T.t(bar, st), bleep(leds[rng.integers(4)], 0.04 + 0.04 * rng.random()),
                  pan=rng.uniform(-0.6, 0.6), gain=0.6 + 0.4 * rng.random())

    # Rack hum: pumped by the kick and gated out of every fourth bar, high-passed at 45 Hz.
    hum = circ_tone(T.N, 50.0, (1.0, 0.7, 0.45, 0.25, 0.12))
    T.add_loop("hum", hum * T.gate([(T.t(b), 4 * T.beat_s - 0.06) for b in range(BARS) if b % 4 != 3], att=0.05, rel=0.06))
    # Fan: slowly moving band of noise, chopped on the off-beats.
    fan = moving_noise(rng, T.N, 650 * 2 ** (0.8 * lfo(T.N, 2) + 0.3 * lfo(T.N, 5, 1.0)), 250, 2500, bands=7)
    fan_hits = [(T.t(bar, st), 1.5 * T.step_s) for bar in range(BARS) for st in (2, 6, 10, 14) if bar % 8 not in (0, 7)]
    T.add_loop("fan", fan * T.gate(fan_hits, att=0.01, rel=0.05)[:, None])

    for bar in (5, 13):
        T.add("motif", T.t(bar, 4), voice_line(motif_notes(hz("E4")), T.beat_s * 1.15, detune=14, wow=22, bend=0.35), pan=0.2)

    return dict(spec={
        "kick": dict(lvl=-9), "hat": dict(lvl=-25), "clap": dict(lvl=-20, verb=0.15),
        "acid": dict(lvl=-14, duck=0.2, dly=0.12), "relay": dict(lvl=-24, verb=0.1),
        "led": dict(lvl=-26, verb=0.2, dly=0.35), "hum": dict(lvl=-25, hp=45, duck=0.85),
        "fan": dict(lvl=-27), "motif": dict(lvl=-22, verb=0.3, dly=0.3), "fx": dict(lvl=-25, verb=0.3),
    }, t60=1.2, verb_lp=4500, dly_beats=0.75, dly_fb=0.4)


def ascent(T):
    """124 BPM: airy; wide pads, filtered arpeggio, wind swells, softer kick."""
    rng = T.rng
    four_floor(T, kick(rng, f0=120, f1=50, atau=0.17, click=0.1, drive=1.0), skip={(7, 3), (15, 2), (15, 3)})
    hats = [hat(rng, decay=0.028, base=380, lp=9000) for _ in range(3)]
    shaker = [hat(rng, decay=0.02, metal=0.15, hp=4500, lp=8500) for _ in range(3)]
    for bar in range(BARS):
        sec = bar // 4
        for b in range(4):
            if sec >= 1:
                T.add("hat", T.t(bar, 4 * b + 2), hats[rng.integers(3)], pan=0.2, gain=0.8)
            if sec >= 2:
                for s in (1, 3):
                    T.add("hat", T.t(bar, 4 * b + s), shaker[rng.integers(3)], pan=-0.3, gain=0.3)
    T.add("fx", T.t(7, 12), riser(rng, T.beat_s, 1500, 6000), gain=0.6)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 400, 5000))

    chords = [["D3", "F#3", "A3", "C#4", "E4"], ["B2", "D3", "F#3", "A3", "C#4"],
              ["G2", "B2", "F#3", "A3", "D4"], ["A2", "E3", "F#3", "B3"]]
    roots = ["D2", "B1", "G1", "A1"]
    for ci in range(4):
        T.add("pad", T.t(4 * ci), pad(rng, [hz(n) for n in chords[ci]], 16 * T.beat_s, rel=2.0, att=1.2,
                                       detune=(-14, -5, 5, 14), cut=(900, 3000)))
    order = (0, 2, 1, 3, 2, 4, 3, 1)
    ev, bev = [], []
    for bar in range(4, BARS):
        ci = bar // 4
        tones = [semi(hz(n), 12) for n in chords[ci]]
        curve = np.sin(np.pi * (bar - 4) / 12) ** 2 if bar < 16 else 0
        for st in range(16):
            if bar == 15 and st >= 8:
                break
            ev.append(dict(t=T.t(bar, st), f=[tones[order[(bar * 16 + st) % 8] % len(tones)]],
                           gate=T.step_s * 0.5, vel=0.7 + 0.3 * (st % 4 == 0), cut=1.0 + 3.0 * curve))
    for bar in range(BARS):
        r = hz(roots[bar // 4])
        for st in (2, 6, 10, 14):
            if bar == 15 and st >= 10:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r], gate=T.step_s * 1.4, vel=1.0))
    for e, y in zip(ev, synth(ev, 0.35, wave="square", detune=(0, 7), amp=(0.002, 0.12, 0.2, 0.08),
                              fenv=(0.001, 0.09, 0.0, 0.08), cutoff=500, env_oct=2.2, q=2.5, rng=rng)):
        T.add("arp", e["t"], y, pan=0.3 * np.sin(e["t"] / T.spb * 0.9))
    for e, y in zip(bev, synth(bev, 0.4, wave="saw", sub=0.9, amp=(0.003, 0.2, 0.7, 0.04),
                               fenv=(0.001, 0.1, 0.0, 0.05), cutoff=200, env_oct=1.2, q=0.9, rng=rng)):
        T.add("bass", e["t"], y)

    centre = 700 * 2 ** (1.2 * lfo(T.N, 3) + 0.4 * lfo(T.N, 7, 2.0))
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 4 * np.arange(T.N) / T.N)) ** 1.5
    T.add_loop("wind", moving_noise(rng, T.N, centre, 250, 2500, bands=8) * swell[:, None])

    for bar, tonic in ((4, "B4"), (12, "E5")):
        T.add("motif", T.t(bar, 8), voice_line(motif_notes(hz(tonic), 2.0), T.beat_s, tinny=False, detune=24,
                                                wow=15, bend=0.5, glide=0.06), pan=-0.3)

    return dict(spec={
        "kick": dict(lvl=-11), "hat": dict(lvl=-26), "bass": dict(lvl=-15, duck=0.3),
        "pad": dict(lvl=-18, duck=0.15, verb=0.2, hp=45), "arp": dict(lvl=-20, dly=0.4, verb=0.25),
        "wind": dict(lvl=-27, hp=45), "motif": dict(lvl=-22, verb=0.4, dly=0.3), "fx": dict(lvl=-25, verb=0.4),
    }, t60=2.6, verb_lp=6000, dly_beats=0.75, dly_fb=0.45)


def deep(T):
    """118 BPM: dark detuned pads, heavy sub kick, bent tones, duct rumble swells."""
    rng = T.rng
    four_floor(T, kick(rng, f0=110, f1=40, ptau=0.04, atau=0.32, hold=0.03, length=0.75, click=0.08, drive=1.2),
               skip={(7, 3), (15, 2), (15, 3)})
    hats = [hat(rng, decay=0.03, base=280, hp=4500, lp=7000) for _ in range(3)]
    rim = relay_click(rng, ping=1700)
    for bar in range(BARS):
        sec = bar // 4
        for b in range(4):
            if sec >= 1:
                T.add("hat", T.t(bar, 4 * b + 2), hats[rng.integers(3)], pan=0.25, gain=0.8)
        if sec >= 2 and bar % 2:
            T.add("rim", T.t(bar, 14), rim, pan=-0.3)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 250, 2500))

    chords = [["D2", "A2", "E3", "F3"], ["Bb1", "F2", "A2", "E3"], ["G1", "D2", "Bb2", "A3"], ["A1", "E2", "G2", "C#3", "Bb3"]]
    roots = ["D2", "Bb1", "G1", "A1"]
    for ci in range(4):
        T.add("pad", T.t(4 * ci), pad(rng, [hz(n) for n in chords[ci]], 16 * T.beat_s, rel=3.0, att=2.0,
                                       detune=(-20, -7, 7, 20), cut=(500, 1400)))
    bev = []
    for bar in range(8, BARS):
        r = hz(roots[bar // 4])
        for st in (2, 6, 10, 14):
            if bar == 15 and st >= 6:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r], gate=T.step_s * 1.5, vel=1.0))
    for e, y in zip(bev, synth(bev, 0.45, wave="saw", sub=1.0, amp=(0.004, 0.2, 0.7, 0.05),
                               fenv=(0.001, 0.1, 0.0, 0.05), cutoff=130, env_oct=1.0, q=0.8, rng=rng)):
        T.add("bass", e["t"], y)
    for bar, (a, b) in zip((1, 3, 5, 9, 11, 13), (("D5", "C#5"), ("A4", "Bb4"), ("F5", "E5"),
                                                   ("E5", "Eb5"), ("Bb4", "A4"), ("C#5", "D5"))):
        T.add("eerie", T.t(bar, 2), eerie(rng, hz(a), hz(b), 6 * T.beat_s), pan=rng.uniform(-0.5, 0.5))

    rumble = circ_noise(rng, T.N, ch=2, lp=170, hp=45, order=3, peaks=((62, 8.0, 3.0),))
    whoosh = circ_noise(rng, T.N, ch=2, hp=300, lp=900)
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 2 * np.arange(T.N) / T.N + 0.6)) ** 2
    T.add_loop("vent", (rumble + 0.25 * whoosh * (0.5 + 0.5 * lfo(T.N, 6))[:, None]) * swell[:, None])

    for bar in (2, 10):
        T.add("motif", T.t(bar, 0), voice_line(motif_notes(hz("D5"), 2.0), T.beat_s, detune=32, wow=30, bend=1.0,
                                                glide=0.08, tail=0.6), pan=0.25)

    return dict(spec={
        "kick": dict(lvl=-9), "hat": dict(lvl=-27), "rim": dict(lvl=-25, verb=0.3),
        "bass": dict(lvl=-16, duck=0.4), "pad": dict(lvl=-17, duck=0.2, verb=0.3, hp=45),
        "eerie": dict(lvl=-22, verb=0.6, dly=0.3), "vent": dict(lvl=-25), "motif": dict(lvl=-23, verb=0.5, dly=0.25),
        "fx": dict(lvl=-26, verb=0.4),
    }, t60=3.5, verb_lp=3800, dly_beats=0.75, dly_fb=0.5)


def boss(T):
    """134 BPM: driven kick, 16th hats, open hats, pumping bass, rising siren pad, fast printer."""
    rng = T.rng
    four_floor(T, kick(rng, f0=180, f1=52, atau=0.16, click=0.3, drive=3.5), skip={(15, 3)})
    hats = [hat(rng, decay=0.022, base=340) for _ in range(4)]
    ohat = hat(rng, decay=0.12, base=340, length=0.4)
    cl, sn = clap(rng), snare(rng, tone=200, decay=0.1)
    for bar in range(BARS):
        sec = bar // 4
        for st in range(16):
            if st % 4 == 2:
                T.add("ohat", T.t(bar, st), ohat, pan=0.15, gain=0.8)
            elif st % 4:
                T.add("hat", T.t(bar, st), hats[rng.integers(4)], pan=-0.15, gain=0.35 + 0.15 * (st % 2))
        for st in (4, 12):
            T.add("clap", T.t(bar, st), cl)
            if sec >= 1:
                T.add("clap", T.t(bar, st), sn, gain=0.6)
    for st in (12, 13, 14, 15):
        T.add("clap", T.t(7, st), sn, gain=0.4 + 0.12 * (st - 12))
    for i, st in enumerate(np.arange(8, 16, 0.5)):
        T.add("clap", T.t(15, st), sn, gain=0.25 + 0.045 * i)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 600, 5500))

    roots = ["G1", "G1", "Ab1", "G1", "G1", "Bb1", "Ab1", "G1", "C2", "C2", "Bb1", "Ab1", "G1", "G1", "Ab1", "G1"]
    bev = []
    for bar in range(BARS):
        for b in range(4):
            if bar == 15 and b == 3:
                continue
            for half in (0, 2):
                bev.append(dict(t=T.t(bar, 4 * b + half), f=[hz(roots[bar]) * (2 if (half and b == 3) else 1)],
                                gate=T.step_s * 1.8, vel=1.0 if half else 0.85))
    for e, y in zip(bev, synth(bev, 0.35, wave="saw", detune=(-6, 6), sub=0.7, amp=(0.002, 0.2, 0.8, 0.03),
                               fenv=(0.001, 0.1, 0.2, 0.05), cutoff=380, env_oct=1.6, q=1.3, rng=rng)):
        T.add("bass", e["t"], y)

    for bar in (4, 12):
        T.add("siren", T.t(bar), siren(rng, hz("G3"), hz("C4"), 16 * T.beat_s - 0.25, wobble_hz=T.bpm / 60), gain=1.0)

    clunks = [printer_clunk(rng) for _ in range(3)]
    for bar in (2, 3, 6, 7, 10, 11, 14, 15):
        for st in (1, 3, 6, 9, 11, 14):
            if bar == 15 and st > 11:
                continue
            T.add("printer", T.t(bar, st), clunks[rng.integers(3)], pan=0.35, gain=0.7 + 0.3 * (st in (3, 11)))
        T.add("printer", T.t(bar, 7), stepper_whine(rng, 2 * T.step_s, 900, 1400, step_rate=260), pan=0.35, gain=0.5)

    return dict(spec={
        "kick": dict(lvl=-8), "hat": dict(lvl=-25), "ohat": dict(lvl=-25), "clap": dict(lvl=-18, verb=0.15),
        "bass": dict(lvl=-13, duck=0.8), "siren": dict(lvl=-21, verb=0.3, duck=0.3), "printer": dict(lvl=-23),
        "fx": dict(lvl=-24, verb=0.3),
    }, t60=1.3, verb_lp=5000, dly_beats=0.75, dly_fb=0.35)


def final(T):
    """140 BPM: double-time backbeat, dissonant stabs, a droning cluster, crushed fills every 4 bars."""
    rng = T.rng
    k = kick(rng, f0=185, f1=50, atau=0.16, click=0.3, drive=3.0)
    four_floor(T, k, skip={(15, 2), (15, 3)})
    for bar in range(12, 15):
        T.kick_at(T.t(bar, 14), k, gain=0.6, duck=False)
    hats = [hat(rng, decay=0.02, base=350) for _ in range(4)]
    ohat = hat(rng, decay=0.11, base=350, length=0.4)
    cl, sn = clap(rng, tail=0.09), snare(rng, tone=210, decay=0.09)
    for bar in range(BARS):
        sec = bar // 4
        for st in range(16):
            if st % 4:
                T.add("hat", T.t(bar, st), hats[rng.integers(4)], pan=0.15, gain=0.3 + 0.2 * (st % 2 == 0))
            if sec >= 2 and st % 4 == 2:
                T.add("ohat", T.t(bar, st), ohat, pan=-0.1, gain=0.7)
        for st in ((4, 12) if sec == 0 else (2, 6, 10, 14)):
            if bar == 15 and st >= 8:
                continue
            T.add("clap", T.t(bar, st), cl, gain=0.9 if st in (4, 12) else 0.75)
            if sec >= 1:
                T.add("clap", T.t(bar, st), sn, gain=0.5)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 400, 5000))

    roots = ["Bb1", "Bb1", "Bb1", "B1", "Bb1", "Bb1", "E2", "B1", "Bb1", "Bb1", "Gb1", "F1", "Bb1", "B1", "E2", "Bb1"]
    bev = []
    for bar in range(BARS):
        for b in range(4):
            for st, v in ((1, 0.7), (2, 1.0), (3, 0.8)):
                bev.append(dict(t=T.t(bar, 4 * b + st), f=[hz(roots[bar])], gate=T.step_s * 0.6, vel=v, acc=v))
    for e, y in zip(bev, synth(bev, 0.25, wave="saw", sub=0.6, amp=(0.002, 0.1, 0.5, 0.02),
                               fenv=(0.001, 0.06, 0.0, 0.04), cutoff=280, env_oct=2.4, q=1.6, rng=rng)):
        T.add("bass", e["t"], y)

    clusters = [["Bb3", "B3", "E4", "F4"], ["Gb3", "G3", "C4", "Db4"]]
    ev = []
    for bar in range(4, BARS):
        for st in ((0, 3, 6, 10) if bar % 2 == 0 else (2, 7, 11, 14)):
            ev.append(dict(t=T.t(bar, st), f=[hz(n) for n in clusters[(bar // 2) % 2]], gate=0.06, vel=0.8 + 0.2 * rng.random()))
    for e, y in zip(ev, synth(ev, 0.4, wave="saw", detune=(-12, 12), amp=(0.001, 0.07, 0.0, 0.07),
                              fenv=(0.001, 0.05, 0.0, 0.05), cutoff=700, env_oct=2.8, q=3.0, drive=1.6, rng=rng)):
        T.add("stab", e["t"], y, pan=-0.2)

    drones = [["Bb1", "F2", "B2", "E3"], ["Gb1", "Db2", "G2", "C3"]]
    for sec in range(4):
        T.add("drone", T.t(4 * sec), pad(rng, [hz(n) for n in drones[sec % 2]], 16 * T.beat_s - 0.4, rel=1.0, att=0.8,
                                         detune=(-16, -5, 5, 16), cut=(300, 900)))

    lead = [(semi(f, 0), s, d) for f, s, d in motif_notes(hz("Bb4"))]
    shadow = [(semi(f, 1), s, d) for f, s, d in lead]
    for bar in (8, 10, 12, 14):
        up = 12 if bar >= 12 else 0
        T.add("lead", T.t(bar, 0), voice_line([(semi(f, up), s, d) for f, s, d in lead], T.beat_s, tinny=False, lead=True, detune=8), pan=-0.1)
        T.add("lead", T.t(bar, 0), voice_line([(semi(f, up), s, d) for f, s, d in shadow], T.beat_s, tinny=False, lead=True), pan=0.3, gain=0.45)

    def crush(out):
        for bar in (3, 7, 11, 15):
            beats = 2 if bar == 15 else 1
            glitch(out, T.t(bar, 16 - 4 * beats), int(beats * T.spb), rng)

    return dict(spec={
        "kick": dict(lvl=-8), "hat": dict(lvl=-24), "ohat": dict(lvl=-25), "clap": dict(lvl=-18, verb=0.12),
        "bass": dict(lvl=-14, duck=0.5), "stab": dict(lvl=-18, verb=0.2, dly=0.2, duck=0.2),
        "drone": dict(lvl=-19, duck=0.5, hp=45), "lead": dict(lvl=-19, verb=0.2, dly=0.2), "fx": dict(lvl=-24, verb=0.3),
    }, t60=1.6, verb_lp=4500, dly_beats=0.75, dly_fb=0.4, pre_fx=crush)


def canteen(T):
    """96 BPM: lo-fi house; soft kick, brushes, FM piano, coffee machine, vending hum."""
    rng = T.rng
    T.swing = 0.16
    four_floor(T, kick(rng, f0=105, f1=52, atau=0.15, click=0.05, drive=1.0), skip={(15, 3)},
               gain=lambda bar, b: 1.0 if b % 2 == 0 else 0.8)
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
    for st in (12, 13, 14, 15, 15.5):
        T.add("brush", T.t(7, st), br[int(st) % 4], gain=0.7)
    T.add("fx", T.t(15, 8), riser(rng, 2 * T.beat_s, 300, 2500), gain=0.6)

    chords = [["Eb3", "G3", "Bb3", "D4", "F4"], ["C3", "Eb3", "G3", "Bb3", "D4"],
              ["Ab2", "C3", "Eb3", "G3"], ["Bb2", "Eb3", "F3", "Ab3"]]
    roots = ["Eb2", "C2", "Ab1", "Bb1"]
    bev = []
    for bar in range(BARS):
        ci = (bar // 2) % 4
        fs = [hz(n) for n in chords[ci]]
        hits = ((0, 1.5, 1.0), (6, 0.5, 0.7), (10, 1.25, 0.8)) if bar % 2 == 0 else ((0, 2.0, 0.9), (11, 1.0, 0.65))
        for st, beats, v in hits:
            T.add("ep", T.t(bar, st), epiano(rng, fs, beats * T.beat_s, vel=v), gain=v)
        r = hz(roots[ci])
        for st, mult, beats, v in ((0, 1, 1.5, 1.0), (7, 1.5, 0.4, 0.7), (10, 1, 0.5, 0.85), (14, 2, 0.3, 0.6)):
            if bar == 15 and st == 14:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r * mult], gate=beats * T.beat_s, vel=v))
    for e, y in zip(bev, synth(bev, 0.9, wave="saw", sub=1.0, amp=(0.004, 0.3, 0.6, 0.06),
                               fenv=(0.002, 0.15, 0.0, 0.08), cutoff=180, env_oct=1.2, q=0.8, rng=rng)):
        T.add("bass", e["t"], y)

    for bar in (4, 12):
        T.add("coffee", T.t(bar, 2), gurgle(rng, 6 * T.beat_s), pan=-0.4)
        T.add("coffee", T.t(bar + 1, 8), hiss(rng, 3 * T.beat_s), pan=-0.4, gain=0.35)
    vend = circ_tone(T.N, 58.0, (0.6, 1.0, 0.5, 0.3, 0.15)) + 0.3 * circ_noise(rng, T.N, hp=350, lp=600)
    T.add_loop("vend", vend * T.gate([(T.t(b), 4 * T.beat_s) for b in (1, 2, 9, 10)], att=0.6, rel=0.8))

    for bar in (6, 14):
        T.add("motif", T.t(bar, 4), voice_line(motif_notes(hz("Bb4")), T.beat_s), pan=0.25)

    return dict(spec={
        "kick": dict(lvl=-11), "brush": dict(lvl=-25), "snap": dict(lvl=-21, verb=0.2),
        "ep": dict(lvl=-16, verb=0.25, dly=0.12, duck=0.1), "bass": dict(lvl=-15, duck=0.25),
        "coffee": dict(lvl=-25, verb=0.15), "vend": dict(lvl=-28, hp=45), "motif": dict(lvl=-21, verb=0.2, dly=0.15),
        "fx": dict(lvl=-27, verb=0.3),
    }, t60=1.8, verb_lp=4500, dly_beats=0.75, dly_fb=0.3, lp=8500, lp_order=2)


# ================================================================ v0.9 tracks (Mark, 14 Dec 2026, #68)
# "elke floor moet een ander muziek ... Floors na 8 pas de alien-sferen muziek": floors 1-8 are
# office techno, each its own; floors 9-14 climb out of the building into space; item rooms get
# a calm loop without drums.

def openplan(T):
    """120 BPM in D dorian: bouncy and shuffled; colleagues talking behind the partitions, a
    squeaky chair, the stapler, a mallet riff; somebody whistles the motif."""
    rng = T.rng
    T.swing = 0.1
    four_floor(T, kick(rng, f0=150, f1=50, atau=0.18, click=0.18, drive=1.3), skip={(7, 3), (15, 3)})
    hats = [hat(rng, decay=0.04, base=345, metal=0.45) for _ in range(3)]
    ohat = hat(rng, decay=0.1, base=345, length=0.35)
    rim = woodblock(rng, f=1250, decay=0.012)
    cl = clap(rng, tail=0.1)
    for bar in range(BARS):
        sec = bar // 4
        for b in range(4):
            T.add("hat", T.t(bar, 4 * b + 2), ohat if sec >= 2 else hats[rng.integers(3)], pan=0.15, gain=0.8)
            if sec >= 1:
                for s in (1, 3):
                    T.add("hat", T.t(bar, 4 * b + s), hats[rng.integers(3)], pan=-0.2, gain=0.28)
        for st in ((3, 6, 11) if bar % 2 == 0 else (3, 9, 14)):
            T.add("rim", T.t(bar, st), rim, pan=-0.3, gain=0.7 + 0.3 * rng.random())
        if sec >= 1 and bar != 15:
            for st in (4, 12):
                T.add("clap", T.t(bar, st), cl)
    for st in (12, 13, 14, 15):
        T.add("rim", T.t(7, st), rim, pan=0.3, gain=0.5 + 0.15 * (st - 12))
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 500, 4500))

    roots = ["D2"] * 4 + ["G1", "G1", "A1", "A1"] + ["D2", "D2", "F1", "F1", "G1", "G1", "A1", "C2"]
    bev = []
    for bar in range(1, BARS):
        r = hz(roots[bar])
        for st, mult, v in ((0, 1, 1.0), (3, 2, 0.7), (6, 1, 0.85), (10, 2, 0.75), (11, 1.5, 0.6), (14, 1, 0.8)):
            if bar in (7, 15) and st >= 12:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r * mult], gate=T.step_s * 0.8, vel=v, acc=v))
    for e, y in zip(bev, synth(bev, 0.35, wave="square", sub=0.7, amp=(0.002, 0.12, 0.5, 0.03),
                               fenv=(0.001, 0.08, 0.0, 0.05), cutoff=300, env_oct=2.0, q=1.3, rng=rng)):
        T.add("bass", e["t"], y)

    # The mallet riff (two bars), out for the whistled motif in bars 10-11.
    riff = ((0, "D5"), (3, "A4"), (6, "C5"), (8, "D5"), (11, "F5"), (14, "E5"),
            (16, "D5"), (19, "A4"), (22, "B4"), (24, "C5"), (27, "A4"), (30, "G4"))
    for bar in (4, 6, 8, 12, 14):
        for st, note in riff:
            if bar in (8, 14) and st >= 16:
                continue
            T.add("mallet", T.t(bar, st), fm_bell(rng, hz(note), 0.5, ratio=4.0, index=1.6, decay=0.22),
                  pan=0.25 if st % 2 else -0.05, gain=0.75 + 0.25 * (st % 8 == 0))

    for bar, bars, pitch, pan in ((0, 2, 125, -0.4), (0, 2, 190, 0.35), (5, 1, 150, 0.4), (8, 2, 120, -0.35),
                                  (8, 2, 180, 0.3), (13, 1, 165, -0.3)):
        T.add("chatter", T.t(bar, 2 if pitch > 160 else 0), chatter(rng, bars * 4 * T.beat_s, pitch=pitch), pan=pan)
    for bar, st in ((3, 12), (7, 4), (11, 12)):
        T.add("chair", T.t(bar, st), squeak(rng, 0.26, 900 + 200 * rng.random(), 1400), pan=0.45)
    stp = [stapler(rng) for _ in range(2)]
    for bar in (2, 6, 10, 14):
        T.add("stapler", T.t(bar, 6), stp[0], pan=-0.4)
        if bar >= 10:
            T.add("stapler", T.t(bar, 14), stp[1], pan=-0.4, gain=0.8)

    for bar in (2, 10):
        T.add("motif", T.t(bar, 4), voice_line(motif_notes(hz("A5")), T.beat_s, whistle=True, rng=rng, glide=0.03), pan=0.3)

    return dict(spec={
        "kick": dict(lvl=-9), "hat": dict(lvl=-25), "rim": dict(lvl=-24, verb=0.15), "clap": dict(lvl=-19, verb=0.15),
        "bass": dict(lvl=-14, duck=0.3), "mallet": dict(lvl=-19, verb=0.2, dly=0.3, duck=0.15),
        "chatter": dict(lvl=-26, duck=0.5), "chair": dict(lvl=-25, verb=0.1), "stapler": dict(lvl=-24, verb=0.08),
        "motif": dict(lvl=-21, verb=0.2, dly=0.2), "fx": dict(lvl=-25, verb=0.3),
    }, t60=1.2, verb_lp=5000, dly_beats=0.75, dly_fb=0.35)


def marketing(T):
    """126 BPM in E major: bright and upbeat; off-beat major-seventh stabs, claps, a sparkling
    bell arpeggio, slides changing on the big screen, a camera shutter, a marker on the board."""
    rng = T.rng
    four_floor(T, kick(rng, f0=160, f1=54, atau=0.16, click=0.28, drive=1.5), skip={(15, 3)})
    cl = clap(rng, tail=0.14, lo=1000, hi=3000)
    sn = snare(rng, tone=220, decay=0.08)
    shaker = [hat(rng, decay=0.016, metal=0.1, hp=6000, lp=10000) for _ in range(4)]
    ohat = hat(rng, decay=0.13, base=370, length=0.45)
    for bar in range(BARS):
        sec = bar // 4
        for st in range(16):
            if st % 4 == 2 and sec >= 1:
                T.add("hat", T.t(bar, st), ohat, pan=0.1, gain=0.75)
            elif st % 4 != 0 or sec >= 2:
                T.add("hat", T.t(bar, st), shaker[rng.integers(4)], pan=-0.25, gain=0.25 + 0.15 * (st % 2 == 0))
        for st in (4, 12):
            if bar == 15 and st == 12:
                continue
            T.add("clap", T.t(bar, st), cl)
            if sec >= 2:
                T.add("clap", T.t(bar, st), sn, gain=0.5)
    for st in (14, 15):
        T.add("clap", T.t(7, st), cl, gain=0.6)
    for i, st in enumerate(np.arange(8, 16, 0.5)):
        T.add("clap", T.t(15, st), sn, gain=0.25 + 0.045 * i)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 700, 6000))

    chords = [["E3", "G#3", "B3", "D#4"], ["C#3", "E3", "G#3", "B3"], ["A2", "C#3", "E3", "G#3", "B3"],
              ["B2", "D#3", "F#3", "A3", "C#4"]]
    roots = ["E2", "C#2", "A1", "B1"]
    ev, bev = [], []
    for bar in range(BARS):
        sec, ci = bar // 4, (bar // 2) % 4
        if bar >= 2:
            for st in (2, 6, 10, 14) + ((7, 15) if sec == 3 else ()):
                if bar == 15 and st >= 12:
                    continue
                ev.append(dict(t=T.t(bar, st), f=[hz(n) for n in chords[ci]], gate=0.1, vel=0.85 + 0.15 * rng.random()))
        if bar >= 1:
            r = hz(roots[ci])
            for st in range(0, 16, 2):
                if bar == 15 and st >= 12:
                    continue
                bev.append(dict(t=T.t(bar, st), f=[r * (2 if st % 4 == 2 else 1)], gate=T.step_s * 1.2,
                                vel=1.0 if st % 4 == 2 else 0.8))
    for e, y in zip(ev, synth(ev, 0.45, wave="saw", detune=(-12, 0, 12), amp=(0.001, 0.12, 0.0, 0.08),
                              fenv=(0.001, 0.1, 0.1, 0.06), cutoff=1600, env_oct=1.5, q=1.0, rng=rng)):
        T.add("stab", e["t"], y, pan=-0.1)
    for e, y in zip(bev, synth(bev, 0.35, wave="saw", sub=0.5, amp=(0.002, 0.15, 0.6, 0.03),
                               fenv=(0.001, 0.08, 0.0, 0.05), cutoff=350, env_oct=1.8, q=1.1, rng=rng)):
        T.add("bass", e["t"], y)

    penta = [hz(n) for n in ("E5", "F#5", "G#5", "B5", "C#6", "E6")]
    order = (0, 2, 4, 5, 3, 1, 2, 4)
    for bar in range(8, BARS):
        for st in range(16):
            if bar == 15 and st >= 8:
                break
            T.add("arp", T.t(bar, st), fm_bell(rng, penta[order[st % 8]] * (2 if (bar % 4 == 3 and st >= 8) else 1), 0.4,
                                                ratio=2.0, index=1.2, decay=0.18),
                  pan=0.35 * np.sin(st * 0.8), gain=0.6 + 0.4 * (st % 4 == 0))
    for bar in (3, 7, 11):
        T.add("swish", T.t(bar, 12), swish(rng, 0.5, 7000, 900), pan=-0.3)
    for bar in (5, 13):
        T.add("shutter", T.t(bar, 6), shutter(rng), pan=0.4)
    for bar in (9, 10):
        for st in (1, 3, 5):
            T.add("marker", T.t(bar, st), squeak(rng, 0.09, 2100, 2500 + 200 * rng.random()), pan=0.3)
        T.add("marker", T.t(bar, 9), squeak(rng, 0.3, 1900, 2700), pan=0.3)

    for bar in (4, 12):
        T.add("motif", T.t(bar, 0), voice_line(motif_notes(hz("E5")), T.beat_s, tinny=False, lead=True, detune=6), pan=0.15)

    return dict(spec={
        "kick": dict(lvl=-9), "clap": dict(lvl=-18, verb=0.2), "hat": dict(lvl=-25),
        "stab": dict(lvl=-18, verb=0.2, dly=0.2, duck=0.3), "bass": dict(lvl=-15, duck=0.3),
        "arp": dict(lvl=-21, dly=0.35, verb=0.2), "swish": dict(lvl=-25, verb=0.2), "shutter": dict(lvl=-24),
        "marker": dict(lvl=-26), "motif": dict(lvl=-20, verb=0.2, dly=0.25), "fx": dict(lvl=-25, verb=0.3),
    }, t60=1.3, verb_lp=6000, dly_beats=0.75, dly_fb=0.35)


def service(T):
    """123 BPM in G minor: hold music turned techno; the motif plainly through the intercom on
    repeat, the queue's pip, keypad beeps, ring-back tones, headset clicks, a bouncing square bass."""
    rng = T.rng
    four_floor(T, kick(rng, f0=158, f1=51, atau=0.18, click=0.2, drive=1.4), skip={(7, 3), (15, 2), (15, 3)})
    hats = [hat(rng, decay=0.026, base=320) for _ in range(4)]
    cl = clap(rng, tail=0.1, lo=800, hi=2400)
    click = relay_click(rng, ping=2100)
    for bar in range(BARS):
        sec = bar // 4
        for st in range(0, 16, 2):
            if st % 4 == 0 and sec == 0:
                continue
            T.add("hat", T.t(bar, st), hats[rng.integers(4)], pan=0.15, gain=0.9 if st % 4 == 2 else 0.4)
        if sec >= 1 and bar != 15:
            T.add("clap", T.t(bar, 12), cl)
            if sec >= 2:
                T.add("clap", T.t(bar, 4), cl, gain=0.7)
        if bar % 2:
            for st in (7, 15):
                T.add("click", T.t(bar, st), click, pan=-0.4, gain=0.7 + 0.3 * (st == 15))
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 500, 4500))

    chords = [["G3", "Bb3", "D4", "F4", "A4"], ["Eb3", "G3", "Bb3", "D4"], ["C3", "Eb3", "G3", "Bb3", "D4"],
              ["D3", "G3", "A3", "C4"]]
    roots = ["G1", "Eb2", "C2", "D2"]
    ev, bev = [], []
    for bar in range(BARS):
        sec, ci = bar // 4, (bar // 2) % 4
        r = hz(roots[ci])
        if bar >= 1:
            for st, mult, v in ((0, 1, 1.0), (3, 1, 0.7), (6, 2, 0.8), (8, 1, 0.9), (11, 1.5, 0.7), (14, 1, 0.8)):
                if bar in (7, 15) and st >= 12:
                    continue
                bev.append(dict(t=T.t(bar, st), f=[r * mult], gate=T.step_s * 0.9, vel=v, acc=v))
        steps = () if sec == 0 else ((6, 14) if sec == 1 else (2, 6, 10, 14))
        for st in steps:
            if bar == 15 and st >= 12:
                continue
            ev.append(dict(t=T.t(bar, st), f=[hz(n) for n in chords[ci]], gate=0.09, vel=0.8 + 0.2 * rng.random()))
    for e, y in zip(bev, synth(bev, 0.35, wave="square", sub=0.6, amp=(0.002, 0.12, 0.5, 0.03),
                               fenv=(0.001, 0.07, 0.0, 0.05), cutoff=260, env_oct=2.4, q=1.6, rng=rng)):
        T.add("bass", e["t"], y)
    for e, y in zip(ev, synth(ev, 0.4, wave="square", detune=(-6, 6), amp=(0.002, 0.15, 0.0, 0.06),
                              fenv=(0.001, 0.1, 0.1, 0.06), cutoff=900, env_oct=1.8, q=1.0, rng=rng)):
        T.add("organ", e["t"], y, pan=0.1)

    for bar in (2, 6, 10, 14):
        T.add("motif", T.t(bar, 0), voice_line(motif_notes(hz("G4")), T.beat_s), pan=-0.2)
    pip = bleep(hz("D6"), 0.05)
    for bar in (4, 8, 12):
        for st in (0, 1):
            T.add("pip", T.t(bar, st), pip, pan=0.3)
    pairs = ((650, 1170), (720, 1300), (800, 1430), (880, 1570), (720, 1430), (650, 1300))
    for bar, sts in ((3, range(8, 14)), (7, (12, 13, 14)), (11, range(8, 14))):
        for st in sts:
            fa, fb = pairs[rng.integers(len(pairs))]
            T.add("keypad", T.t(bar, st), keytone(fa, fb), pan=0.35)
    rb = ringback(0.9)
    for bar in (1, 9):
        T.add("ring", T.t(bar, 0), rb, pan=-0.35)
        T.add("ring", T.t(bar, 8), rb, pan=-0.35, gain=0.8)

    return dict(spec={
        "kick": dict(lvl=-9), "hat": dict(lvl=-25), "clap": dict(lvl=-19, verb=0.15), "click": dict(lvl=-26),
        "bass": dict(lvl=-14, duck=0.3), "organ": dict(lvl=-20, verb=0.2, dly=0.2, duck=0.2),
        "motif": dict(lvl=-20, verb=0.15, dly=0.15), "pip": dict(lvl=-25, dly=0.3), "keypad": dict(lvl=-25),
        "ring": dict(lvl=-26, verb=0.1), "fx": dict(lvl=-25, verb=0.3),
    }, t60=1.2, verb_lp=5000, dly_beats=0.75, dly_fb=0.33)


def board(T):
    """118 BPM in C minor: heavy and stately; a driving eighth-note bass, brass-like chords, a
    snare on two and four, toms, the wall clock ticking, the gavel calling to order, pen clicks;
    a short dry room."""
    rng = T.rng
    four_floor(T, kick(rng, f0=140, f1=46, atau=0.22, click=0.22, drive=2.2), skip={(15, 2), (15, 3)})
    sn = snare(rng, tone=170, decay=0.13)
    hats = [hat(rng, decay=0.03, base=290, lp=8000) for _ in range(3)]
    toms = [boom(rng, f0=f, f1=f * 0.62, decay=0.18, skin=0.4, length=0.6) for f in (190, 150, 120)]
    for bar in range(BARS):
        sec = bar // 4
        if sec >= 1:
            for st in (4, 12):
                if bar == 15 and st == 12:
                    continue
                T.add("snare", T.t(bar, st), sn)
        for b in range(4):
            T.add("hat", T.t(bar, 4 * b + 2), hats[rng.integers(3)], pan=0.15, gain=0.7)
    for i, st in enumerate((12, 13, 14)):
        T.add("tom", T.t(7, st), toms[i], pan=0.3 - 0.3 * i)
    for i, st in enumerate((8, 10, 12, 13, 14, 15)):
        T.add("tom", T.t(15, st), toms[i % 3], pan=0.3 - 0.3 * (i % 3), gain=0.7 + 0.05 * i)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 300, 3500))

    tick, tock = woodblock(rng, f=2300, decay=0.006), woodblock(rng, f=1900, decay=0.006)
    for bar in list(range(0, 4)) + list(range(8, 12)):
        for st in (0, 4, 8, 12):
            T.add("clock", T.t(bar, st), tick if st % 8 == 0 else tock, pan=0.5)
    gavel = woodblock(rng, f=380, decay=0.035, thud=1.0)
    for bar, st in ((0, 0), (8, 0), (15, 8), (15, 10), (15, 12)):
        T.add("gavel", T.t(bar, st), gavel, pan=-0.1)
    pens = [key_tick(rng) for _ in range(2)]
    for bar in (5, 13):
        T.add("pen", T.t(bar, 7), pens[0], pan=-0.45)
        T.add("pen", T.t(bar, 7.5), pens[1], pan=-0.45, gain=0.7)

    prog = ["C2", "C2", "Ab1", "Ab1", "F1", "F1", "G1", "G1"]
    chords = {"C2": ["C3", "Eb3", "G3", "C4"], "Ab1": ["Ab2", "C3", "Eb3", "Ab3"], "F1": ["F2", "Ab2", "C3", "F3"],
              "G1": ["G2", "B2", "D3", "G3"]}
    bev, ev = [], []
    for bar in range(BARS):
        sec, root = bar // 4, prog[bar % 8]
        r = hz(root)
        if bar >= 2:
            for st in range(0, 16, 2):
                if bar == 15 and st >= 8:
                    continue
                bev.append(dict(t=T.t(bar, st), f=[r * (2 if (st == 14 and bar % 2) else 1)], gate=T.step_s * 1.5,
                                vel=1.0 if st % 4 == 0 else 0.75, acc=1.0 if st % 4 == 0 else 0.7))
        if bar >= 4:
            for st, g in ((0, 0.45), (6, 0.2)) + (((10, 0.2),) if sec == 3 else ()):
                if bar == 15 and st >= 8:
                    continue
                ev.append(dict(t=T.t(bar, st), f=[hz(n) for n in chords[root]], gate=g, vel=0.9 + 0.1 * rng.random()))
    for e, y in zip(bev, synth(bev, 0.35, wave="saw", sub=0.5, amp=(0.002, 0.12, 0.6, 0.03), fenv=(0.001, 0.09, 0.0, 0.05),
                               cutoff=240, env_oct=2.2, q=1.4, drive=1.4, post_drive=1.2, rng=rng)):
        T.add("bass", e["t"], y)
    for e, y in zip(ev, synth(ev, 0.8, wave="saw", detune=(-9, 0, 9), amp=(0.02, 0.3, 0.7, 0.12),
                              fenv=(0.05, 0.25, 0.3, 0.1), cutoff=420, env_oct=2.4, q=1.0, drive=1.3, rng=rng)):
        T.add("brass", e["t"], y, pan=-0.1)

    for bar in (8, 12):
        line = motif_notes(hz("C4"))
        T.add("motif", T.t(bar, 0), voice_line(line, T.beat_s, tinny=False, lead=True, detune=6), pan=0.1)
        T.add("motif", T.t(bar, 0), voice_line([(f / 2, s, d) for f, s, d in line], T.beat_s, tinny=False, lead=True),
              pan=-0.1, gain=0.5)

    return dict(spec={
        "kick": dict(lvl=-8), "snare": dict(lvl=-18, verb=0.12), "hat": dict(lvl=-26), "tom": dict(lvl=-19, verb=0.15),
        "clock": dict(lvl=-26), "gavel": dict(lvl=-22, verb=0.15), "pen": dict(lvl=-27),
        "bass": dict(lvl=-14, duck=0.35), "brass": dict(lvl=-18, verb=0.15, duck=0.2),
        "motif": dict(lvl=-20, verb=0.15, dly=0.1), "fx": dict(lvl=-25, verb=0.25),
    }, t60=0.8, verb_lp=4000, dly_beats=0.5, dly_fb=0.25)


def cloud(T):
    """128 BPM in F# minor: the busiest office floor; a rolling bass, pumped saw stabs, upload
    chirps, a modem-like handshake, crushed data fills every eight bars. Dry and digital."""
    rng = T.rng
    four_floor(T, kick(rng, f0=170, f1=50, atau=0.17, click=0.28, drive=2.4), skip={(15, 3)})
    cl = clap(rng, tail=0.11)
    hats = [hat(rng, decay=0.02, base=360) for _ in range(4)]
    ohat = hat(rng, decay=0.1, base=360, length=0.35)
    for bar in range(BARS):
        sec = bar // 4
        for st in range(16):
            if st % 4 == 2 and sec >= 1:
                T.add("hat", T.t(bar, st), ohat, pan=-0.1, gain=0.7)
            elif st % 4:
                T.add("hat", T.t(bar, st), hats[rng.integers(4)], pan=0.15, gain=0.3 + 0.2 * (st % 2 == 0))
        if bar >= 1 and bar != 15:
            for st in (4, 12):
                T.add("clap", T.t(bar, st), cl)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 500, 6000))

    roots = ["F#1", "D2", "E2", "C#2"]
    chords = [["F#3", "A3", "C#4", "E4"], ["D3", "F#3", "A3", "C#4"], ["E3", "G#3", "B3", "D4"], ["C#3", "E3", "G#3", "B3"]]
    bev, ev = [], []
    for bar in range(BARS):
        sec, ci = bar // 4, (bar // 2) % 4
        r = hz(roots[ci])
        swell = 1.0 + 1.2 * (0.5 - 0.5 * np.cos(2 * np.pi * bar / 8))
        for b in range(4):
            if bar == 15 and b == 3:
                continue
            for st, mult, v in ((1, 1, 0.7), (2, 2, 1.0), (3, 1, 0.8)):
                bev.append(dict(t=T.t(bar, 4 * b + st), f=[r * mult], gate=T.step_s * 0.6, vel=v, acc=v, cut=swell))
        if sec >= 1:
            for st in (2, 6, 10, 14) + ((3, 11) if sec == 3 else ()):
                if bar == 15 and st >= 12:
                    continue
                ev.append(dict(t=T.t(bar, st), f=[hz(n) for n in chords[ci]], gate=0.08, vel=0.85 + 0.15 * rng.random()))
    for e, y in zip(bev, synth(bev, 0.25, wave="saw", detune=(-5, 5), sub=0.5, amp=(0.002, 0.1, 0.5, 0.02),
                               fenv=(0.001, 0.06, 0.0, 0.04), cutoff=300, env_oct=2.2, q=1.5, rng=rng)):
        T.add("bass", e["t"], y)
    for e, y in zip(ev, synth(ev, 0.35, wave="saw", detune=(-15, -5, 5, 15), amp=(0.001, 0.08, 0.0, 0.06),
                              fenv=(0.001, 0.07, 0.1, 0.05), cutoff=1100, env_oct=2.0, q=1.2, rng=rng)):
        T.add("stab", e["t"], y, pan=0.1)

    ups = [hz(n) for n in ("C#6", "E6", "F#6", "A6")]
    for bar in (2, 5, 6, 9, 10, 13):
        start = 8 if bar % 2 == 0 else 12
        for i, f in enumerate(ups):
            T.add("chirp", T.t(bar, start + i), sweep_bleep(f, semi(f, 3), 0.06), pan=-0.4 + 0.25 * i, gain=0.6 + 0.1 * i)
    T.add("modem", T.t(0, 0), handshake(rng, 1.1), pan=-0.3)
    T.add("modem", T.t(8, 8), handshake(rng, 1.1), pan=0.3)

    for bar in (4, 12):
        T.add("motif", T.t(bar, 0), voice_line(motif_notes(hz("F#5")), T.beat_s, tinny=False), pan=-0.15)

    def crush(out):
        for bar, beats in ((7, 1), (15, 2)):
            glitch(out, T.t(bar, 16 - 4 * beats), int(beats * T.spb), rng)

    return dict(spec={
        "kick": dict(lvl=-8), "clap": dict(lvl=-18, verb=0.12), "hat": dict(lvl=-25),
        "bass": dict(lvl=-14, duck=0.35), "stab": dict(lvl=-18, duck=0.6, verb=0.1, dly=0.15),
        "chirp": dict(lvl=-24, dly=0.3), "modem": dict(lvl=-25), "motif": dict(lvl=-20, verb=0.15, dly=0.2),
        "fx": dict(lvl=-24, verb=0.3),
    }, t60=0.9, verb_lp=5000, dly_beats=0.75, dly_fb=0.3, pre_fx=crush)


def upper(T):
    """112 BPM in E lydian: the first step out of the office; a softer kick, the lift's chime,
    the hum of the lift shaft, wide pads, a slow bell arpeggio; the motif with a gentle vibrato."""
    rng = T.rng
    four_floor(T, kick(rng, f0=118, f1=48, atau=0.2, click=0.08, drive=1.0),
               skip={(3, 3), (7, 2), (7, 3), (11, 3), (15, 2), (15, 3)})
    hats = [hat(rng, decay=0.03, base=400, lp=9500) for _ in range(3)]
    rim = woodblock(rng, f=900, decay=0.02)
    for bar in range(BARS):
        sec = bar // 4
        for b in range(4):
            if sec >= 1:
                T.add("hat", T.t(bar, 4 * b + 2), hats[rng.integers(3)], pan=0.2, gain=0.75)
        if sec >= 2 and bar % 2:
            T.add("rim", T.t(bar, 10), rim, pan=-0.35)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 400, 6000))

    chords = [["E3", "G#3", "B3", "D#4", "F#4"], ["E3", "F#3", "A#3", "C#4"], ["C#3", "E3", "G#3", "B3", "D#4"],
              ["B2", "F#3", "A#3", "D#4"]]
    roots = ["E2", "E2", "C#2", "B1"]
    for ci in range(4):
        T.add("pad", T.t(4 * ci), pad(rng, [hz(n) for n in chords[ci]], 16 * T.beat_s, rel=2.5, att=1.5,
                                       detune=(-12, -4, 4, 12), cut=(800, 2600)))
    order = (0, 2, 4, 1, 3, 2, 4, 1)
    for bar in range(4, BARS):
        tones = [semi(hz(n), 12) for n in chords[bar // 4]]
        for i, st in enumerate(range(0, 16, 2)):
            if bar == 15 and st >= 8:
                break
            T.add("bell", T.t(bar, st), fm_bell(rng, tones[order[(bar * 8 + i) % 8] % len(tones)], 0.9, ratio=2.0,
                                                 index=1.4, decay=0.5),
                  pan=0.35 if i % 2 else -0.35, gain=0.6 + 0.4 * (st % 8 == 0))
    bev = []
    for bar in range(2, BARS):
        r = hz(roots[bar // 4])
        for st in (0, 8):
            if bar == 15 and st == 8:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r], gate=6 * T.step_s, vel=1.0))
    for e, y in zip(bev, synth(bev, 1.0, wave="saw", sub=0.9, amp=(0.01, 0.4, 0.6, 0.1),
                               fenv=(0.001, 0.2, 0.0, 0.1), cutoff=180, env_oct=1.0, q=0.8, rng=rng)):
        T.add("bass", e["t"], y)

    for bar in (0, 8):
        T.add("chime", T.t(bar, 0), fm_bell(rng, hz("G#5"), 2.0, ratio=3.0, index=0.8, decay=1.2), pan=0.2)
        T.add("chime", T.t(bar, 3), fm_bell(rng, hz("E5"), 2.5, ratio=3.0, index=0.8, decay=1.4), pan=0.2)
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 2 * np.arange(T.N) / T.N)) ** 1.5
    cable = circ_tone(T.N, 55.0, (1.0, 0.5, 0.3, 0.2, 0.1))
    shaft = moving_noise(rng, T.N, 500 * 2 ** (0.6 * lfo(T.N, 4)), 200, 1200, bands=6)
    T.add_loop("shaft", (cable[:, None] + 0.4 * shaft) * swell[:, None])

    for bar in (4, 12):
        T.add("motif", T.t(bar, 8), voice_line(motif_notes(hz("B4"), 1.5), T.beat_s, tinny=False, detune=8, wow=10,
                                                glide=0.04), pan=-0.25)

    return dict(spec={
        "kick": dict(lvl=-11), "hat": dict(lvl=-26), "rim": dict(lvl=-25, verb=0.3),
        "pad": dict(lvl=-17, duck=0.15, verb=0.25, hp=45), "bell": dict(lvl=-20, dly=0.35, verb=0.3),
        "bass": dict(lvl=-16, duck=0.3), "chime": dict(lvl=-22, verb=0.4), "shaft": dict(lvl=-27, hp=45),
        "motif": dict(lvl=-21, verb=0.35, dly=0.3), "fx": dict(lvl=-25, verb=0.4),
    }, t60=2.4, verb_lp=6000, dly_beats=0.75, dly_fb=0.45)


def strato(T):
    """108 BPM in B lydian: thin air; glassy bells high up, a shimmering pad with a slow tremolo,
    a half-time kick and a soft sub pulse, radio crackle; the motif on glass, far away."""
    rng = T.rng
    k = kick(rng, f0=105, f1=45, ptau=0.035, atau=0.25, click=0.05, drive=1.0)
    for bar in range(BARS):
        T.kick_at(T.t(bar, 0), k)
        if bar not in (7, 15):
            T.kick_at(T.t(bar, 8), k, gain=0.8)
            if bar % 2:
                T.kick_at(T.t(bar, 14), k, gain=0.45, duck=False)
    ticks = [hat(rng, decay=0.012, base=520, metal=0.3, hp=8500, lp=12000) for _ in range(3)]
    snap = clap(rng, tail=0.2, lo=1200, hi=3500)
    vel = (0.4, 0.15, 0.25, 0.15)
    for bar in range(BARS):
        sec = bar // 4
        if sec >= 1:
            for st in range(16):
                T.add("tick", T.t(bar, st), ticks[rng.integers(3)], pan=0.4 * np.sin(st), gain=vel[st % 4])
        if sec >= 2 and bar % 2 == 0:
            T.add("snap", T.t(bar, 12), snap, pan=-0.2)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 800, 8000))

    chords = [["B3", "D#4", "F#4", "A#4"], ["B3", "C#4", "E#4", "G#4"], ["G#3", "B3", "D#4", "F#4"], ["D#3", "F#3", "A#3", "C#4"]]
    roots = ["B1", "C#2", "G#1", "D#2"]
    shimmer = np.zeros((T.N, 2))
    for ci in range(4):
        fs = [hz(n) for n in chords[ci]]
        _cadd(shimmer, T.t(4 * ci), pad(rng, fs + [2 * f for f in fs], 16 * T.beat_s, rel=3.0, att=2.5,
                                         detune=(-8, -3, 3, 8), cut=(1800, 5000)))
    T.add_loop("pad", shimmer * (0.72 + 0.28 * lfo(T.N, BARS * 2))[:, None])
    for bar in range(2, BARS):
        pool = [semi(hz(n), 24) for n in chords[bar // 4]]
        for st in sorted(rng.choice(16, int(rng.integers(2, 5)), replace=False)):
            T.add("glass", T.t(bar, int(st)), fm_bell(rng, pool[rng.integers(len(pool))], 2.5, ratio=3.53, index=2.2, decay=1.4),
                  pan=rng.uniform(-0.7, 0.7), gain=0.5 + 0.5 * rng.random())
    for bar in range(4, BARS):
        r = hz(roots[bar // 4])
        for st in (0, 8):
            if bar in (7, 15) and st == 8:
                continue
            T.add("sub", T.t(bar, st), subnote(r, 1.2 * T.beat_s, att=0.03, rel=0.3))
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 4 * np.arange(T.N) / T.N + 1.0)) ** 2
    T.add_loop("radio", crackle(rng, T.N) * swell)

    for bar in (6, 14):
        for f, s, d in motif_notes(hz("F#5"), 1.5):
            T.add("motif", T.t(bar, 0) + int(s * T.spb), fm_bell(rng, f, 2.0 + d * T.beat_s, ratio=3.53, index=1.5, decay=1.0),
                  pan=-0.3)

    return dict(spec={
        "kick": dict(lvl=-12), "tick": dict(lvl=-28), "snap": dict(lvl=-25, verb=0.6),
        "pad": dict(lvl=-16, verb=0.3, hp=45, duck=0.1), "glass": dict(lvl=-21, dly=0.45, verb=0.4),
        "sub": dict(lvl=-16), "radio": dict(lvl=-29), "motif": dict(lvl=-20, verb=0.5, dly=0.35),
        "fx": dict(lvl=-26, verb=0.5),
    }, t60=3.4, verb_lp=7000, dly_beats=0.75, dly_fb=0.5)


def orbit(T):
    """100 BPM in an F# whole-tone haze: weightless; no four-on-the-floor but a broken kick and a
    pulsing sub, an arpeggio in threes against the fours, the beacon's ping, satellites passing."""
    rng = T.rng
    k = kick(rng, f0=100, f1=42, ptau=0.04, atau=0.3, hold=0.03, length=0.7, click=0.06, drive=1.1)
    for bar in range(BARS):
        T.kick_at(T.t(bar, 0), k)
        if bar % 2 and bar != 15:
            T.kick_at(T.t(bar, 10), k, gain=0.75)
        if bar % 4 == 3 and bar != 15:
            T.kick_at(T.t(bar, 14), k, gain=0.5, duck=False)
    knock = woodblock(rng, f=700, decay=0.03)
    for bar in range(4, BARS, 2):
        T.add("knock", T.t(bar, 6), knock, pan=-0.4)
    for bar in range(2, BARS):
        for st in rng.choice(16, int(rng.integers(1, 4)), replace=False):
            T.add("tick", T.t(bar, int(st)), bleep(hz("A#6") * (1 + 0.5 * (rng.random() < 0.3)), 0.012),
                  pan=rng.uniform(-0.8, 0.8), gain=0.5 + 0.5 * rng.random())
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 250, 4000))

    chords = [["F#3", "A#3", "C4", "E4"], ["E3", "G#3", "C4", "D4"], ["D3", "F#3", "A#3", "C4"], ["G#3", "C4", "D4", "F#4"]]
    roots = ["F#1", "E1", "D1", "G#1"]
    for ci in range(4):
        T.add("pad", T.t(4 * ci), pad(rng, [hz(n) for n in chords[ci]], 16 * T.beat_s, rel=3.5, att=3.0,
                                       detune=(-18, -6, 6, 18), cut=(600, 1800)))
    bev = []
    for bar in range(2, BARS):
        r = hz(roots[bar // 4])
        for st, beats in ((0, 1.5), (10, 1.0)):
            if bar == 15 and st == 10:
                continue
            bev.append(dict(t=T.t(bar, st), f=[r], gate=beats * T.beat_s, vel=1.0 if st == 0 else 0.8))
    for e, y in zip(bev, synth(bev, 0.9, wave="saw", sub=1.0, amp=(0.006, 0.3, 0.7, 0.08),
                               fenv=(0.001, 0.15, 0.0, 0.08), cutoff=110, env_oct=0.8, q=0.8, rng=rng)):
        T.add("sub", e["t"], y)
    wt = [hz(n) for n in ("F#4", "G#4", "A#4", "C5", "D5", "E5", "F#5")]
    seq = (0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1)
    ev = []
    for i, step in enumerate(range(2 * 16, 15 * 16 + 8, 3)):
        ev.append(dict(t=T.t(step // 16, step % 16), f=[wt[seq[i % 12]]], gate=T.step_s * 1.2,
                       vel=0.7 + 0.3 * (i % 4 == 0), pan=0.6 * np.sin(2 * np.pi * i / 24)))
    for e, y in zip(ev, synth(ev, 0.45, wave="square", detune=(0, 5), amp=(0.002, 0.1, 0.15, 0.1),
                              fenv=(0.001, 0.1, 0.0, 0.08), cutoff=600, env_oct=2.0, q=2.0, rng=rng)):
        T.add("arp", e["t"], y, pan=e["pan"])
    for bar in range(0, BARS, 2):
        T.add("beacon", T.t(bar, 0), bleep(hz("A#5"), 0.07), pan=0.2, gain=0.8)
    T.add("doppler", T.t(3, 0), doppler(rng, 700.0, 5 * T.beat_s))
    T.add("doppler", T.t(11, 0), doppler(rng, 520.0, 5 * T.beat_s, drop=7.0))

    for bar in (4, 12):
        T.add("motif", T.t(bar, 0), voice_line(motif_notes(hz("F#4"), 2.0), T.beat_s, tinny=False, detune=20, wow=20,
                                                bend=0.7, glide=0.07, tail=0.6), pan=0.25)

    return dict(spec={
        "kick": dict(lvl=-10), "knock": dict(lvl=-25, dly=0.4, verb=0.3), "tick": dict(lvl=-28, dly=0.3),
        "pad": dict(lvl=-16, verb=0.3, hp=45, duck=0.25), "sub": dict(lvl=-15, duck=0.3),
        "arp": dict(lvl=-20, dly=0.45, verb=0.3), "beacon": dict(lvl=-24, dly=0.6, verb=0.3),
        "doppler": dict(lvl=-24, verb=0.3), "motif": dict(lvl=-21, verb=0.5, dly=0.3), "fx": dict(lvl=-26, verb=0.5),
    }, t60=3.6, verb_lp=5000, dly_beats=0.75, dly_fb=0.55)


def conclave(T):
    """84 BPM in D phrygian: the congregation of the elder Greats; a slow ritual drum, a wordless
    choir morphing between vowels, a low drone that beats against itself, a gong, the motif as a
    slow chant bent downwards."""
    rng = T.rng
    b1 = boom(rng, f0=90, f1=40, decay=0.6, skin=0.3, length=1.6)
    b2 = boom(rng, f0=120, f1=60, decay=0.35, skin=0.5, length=1.0)
    for bar in range(BARS):
        sec = bar // 4
        T.kick_at(T.t(bar, 0), b1)
        if sec >= 1:
            T.kick_at(T.t(bar, 6), b2, gain=0.7, duck=False)
            if bar % 2:
                T.kick_at(T.t(bar, 10), b2, gain=0.55, duck=False)
        if sec >= 2 and bar != 15:
            T.kick_at(T.t(bar, 8), b1, gain=0.6)
    frame = woodblock(rng, f=520, decay=0.015)
    for bar in range(8, BARS):
        for st in range(0, 16, 2):
            T.add("frame", T.t(bar, st), frame, pan=0.3 * np.sin(st), gain=0.3 + 0.4 * rng.random())
    for bar in (0, 8):
        T.add("gong", T.t(bar, 0), gong(rng, hz("A2"), 9.0), pan=-0.1)
    T.add("fx", T.t(15, 0), riser(rng, 4 * T.beat_s, 200, 2000))

    chords = [(["D3", "A3", "D4", "F4"], "o", "a"), (["Eb3", "G3", "Bb3", "Eb4"], "a", "e"),
              (["C3", "G3", "C4", "Eb4"], "u", "o"), (["D3", "A3", "C#4", "F4"], "o", "u")]
    for ci, (notes, va, vb) in enumerate(chords):
        T.add("choir", T.t(4 * ci), choir(rng, [hz(n) for n in notes], 16 * T.beat_s, va, vb, rel=3.0, att=2.0))
    d2 = hz("D2")
    drone = circ_tone(T.N, d2, (1.0, 0.5, 0.35, 0.2, 0.12)) + circ_tone(T.N, d2 + 0.35, (1.0, 0.5, 0.35, 0.2, 0.12)) \
        + circ_tone(T.N, hz("A2"), (0.4, 0.2))
    T.add_loop("drone", filt(drone, lp=900, circular=True) * (0.8 + 0.2 * lfo(T.N, 2)))

    for bar in (4, 12):
        chant = voice_line(motif_notes(hz("D4"), 2.0), T.beat_s, tinny=False, detune=18, wow=25, bend=1.5, glide=0.12, tail=1.2)
        T.add("chant", T.t(bar, 0), vowel(chant, "o"), pan=0.15)
        T.add("chant", T.t(bar, 0), vowel(voice_line(motif_notes(hz("D3"), 2.0), T.beat_s, tinny=False, detune=18, wow=25,
                                                     bend=1.5, glide=0.12, tail=1.2), "u"), pan=-0.15, gain=0.6)
    for bar, note in ((2, "Eb5"), (6, "A5"), (10, "D5"), (14, "Bb5")):
        T.add("bell", T.t(bar, 8), fm_bell(rng, hz(note), 4.0, ratio=1.41, index=2.5, decay=1.6), pan=rng.uniform(-0.5, 0.5))

    return dict(spec={
        "kick": dict(lvl=-10), "frame": dict(lvl=-26, verb=0.3), "gong": dict(lvl=-19, verb=0.4),
        "choir": dict(lvl=-15, verb=0.35, hp=45, duck=0.15), "drone": dict(lvl=-21, hp=45, duck=0.3),
        "chant": dict(lvl=-19, verb=0.5, dly=0.25), "bell": dict(lvl=-23, verb=0.5, dly=0.4), "fx": dict(lvl=-26, verb=0.4),
    }, t60=4.0, verb_lp=3500, dly_beats=0.75, dly_fb=0.45)


def supply(T):
    """80 BPM in F major, calm and without drums: the supply room where the items wait; a music
    box over a warm pad, soft low notes, the fluorescent tube far away; the motif slowly on the
    music box."""
    rng = T.rng
    chords = [["F3", "A3", "C4", "E4", "G4"], ["D3", "F3", "A3", "C4", "E4"], ["Bb2", "D3", "F3", "A3", "C4"],
              ["C3", "E3", "G3", "A3", "D4"]]
    roots = ["F2", "D2", "Bb1", "C2"]
    for ci in range(4):
        T.add("pad", T.t(4 * ci), pad(rng, [hz(n) for n in chords[ci]], 16 * T.beat_s, rel=3.0, att=2.5,
                                       detune=(-7, -2, 2, 7), cut=(450, 1300)))
    for bar in range(BARS):
        r = hz(roots[bar // 4])
        T.add("low", T.t(bar, 0), fm_bell(rng, r, 3.0, ratio=1.0, index=0.5, decay=1.5))
        if bar % 2 == 0:
            T.add("low", T.t(bar, 8), fm_bell(rng, r * 1.5, 2.0, ratio=1.0, index=0.4, decay=1.0), gain=0.6)

    phrase_a = ((0, "C6"), (2, "A5"), (4, "F5"), (6, "G5"), (8, "A5"), (12, "C6"), (16, "D6"), (18, "C6"), (20, "A5"),
                (24, "G5"), (28, "F5"))
    phrase_b = ((0, "A5"), (2, "C6"), (4, "D6"), (8, "F6"), (10, "E6"), (12, "D6"), (16, "C6"), (20, "A5"), (22, "G5"),
                (24, "A5"), (28, "C6"))
    for bar, phrase in ((2, phrase_a), (6, phrase_b), (8, phrase_a), (10, phrase_b), (14, phrase_a)):
        for st, note in phrase:
            if bar == 14 and st >= 16:
                continue
            T.add("box", T.t(bar, st), fm_bell(rng, hz(note), 1.6, ratio=4.0, index=0.9, decay=0.9, idecay=0.08),
                  pan=0.25 if st % 4 else -0.15, gain=0.7 + 0.3 * (st % 8 == 0))
    for bar in (4, 12):
        for f, s, d in motif_notes(hz("F5"), 1.5):
            T.add("motif", T.t(bar, 0) + int(s * T.spb), fm_bell(rng, f, 1.6 + d * T.beat_s, ratio=4.0, index=0.9, decay=1.1,
                                                                 idecay=0.08), pan=0.1)
    swell = (0.5 - 0.5 * np.cos(2 * np.pi * 2 * np.arange(T.N) / T.N)) ** 2
    T.add_loop("hum", circ_tone(T.N, 100.0, (1.0, 0.5, 0.3, 0.2)) * swell)

    return dict(spec={
        "pad": dict(lvl=-16, verb=0.35, hp=45), "low": dict(lvl=-19, verb=0.2),
        "box": dict(lvl=-18, verb=0.35, dly=0.25), "motif": dict(lvl=-18, verb=0.35, dly=0.25), "hum": dict(lvl=-32, hp=45),
    }, t60=2.6, verb_lp=5000, dly_beats=0.75, dly_fb=0.35, lp=9000, lp_order=2)


# name, bpm, seed, builder, loudness target (LUFS), style, purpose. Style: "office" (techno, floors
# 1-8), "sphere" (alien and spacey, floors 9-14), "boss", "calm" (no techno: canteen, item rooms).
# tests/unit/test_music_floors.gd reads the style from provenance.json.
TRACKS = [
    ("helpdesk", 122, 1201, helpdesk, -16.0, "office", "floor 1: the helpdesk"),
    ("openplan", 120, 1210, openplan, -16.0, "office", "floor 2: the open-plan office"),
    ("corporate", 124, 1202, corporate, -16.0, "office", "floor 3: HR"),
    ("marketing", 126, 1211, marketing, -16.0, "office", "floor 4: marketing"),
    ("service", 123, 1212, service, -16.0, "office", "floor 5: customer service"),
    ("server", 126, 1203, server, -16.0, "office", "floor 6: the server room"),
    ("board", 118, 1213, board, -16.0, "office", "floor 7: the boardroom"),
    ("cloud", 128, 1214, cloud, -16.0, "office", "floor 8: the cloud"),
    ("upper", 112, 1215, upper, -16.5, "sphere", "floor 9: the top floor"),
    ("ascent", 124, 1204, ascent, -16.0, "sphere", "floor 10: the roof"),
    ("strato", 108, 1216, strato, -17.0, "sphere", "floor 11: the stratosphere office"),
    ("orbit", 100, 1217, orbit, -17.0, "sphere", "floor 12: the orbit"),
    ("deep", 118, 1205, deep, -17.0, "sphere", "floor 13: deep space"),
    ("conclave", 84, 1218, conclave, -17.0, "sphere", "floor 14: the congregation of the elder Greats"),
    ("boss", 134, 1206, boss, -16.0, "boss", "boss rooms"),
    ("final", 140, 1207, final, -16.0, "boss", "final bosses"),
    ("canteen", 96, 1208, canteen, -17.5, "calm", "the canteen"),
    ("supply", 80, 1219, supply, -18.0, "calm", "item rooms (the treasure room): calm, no drums"),
]
STINGER = ("stinger", 1209, "between rooms whose tempos differ")


def render_stinger(seed):
    """~1.2 s: a short riser, then the motif through the intercom, with a small room."""
    rng = np.random.default_rng(seed)
    n = int(1.32 * SR)
    x = np.zeros((n, 2))
    r = riser(rng, 0.3, 900, 4500)
    x[:len(r)] += 0.35 * r[:, None]
    m = voice_line(motif_notes(hz("A4")), 0.22, tail=0.3)
    p = int(0.28 * SR)
    m = m[:n - p]
    x[p:p + len(m)] += m[:, None]
    ir = reverb_ir(rng, t60=0.35, lp=4000, predelay=0.005)
    wet = np.zeros_like(x)
    for ch in range(2):
        wet[:, ch] = np.convolve(x[:, ch], ir[:, ch])[:n]
    x = fade(x + 0.25 * wet, fout=0.12)
    y, gr = master(np.concatenate([x, np.zeros((int(0.2 * SR), 2))]), -16.0, lp=9000)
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
        rms_db=db(rms), lufs=lufs(x), head_tail_db=db(head) - db(tail), bar9_db=ref,
        seam_ratio=seam / (np.percentile(d, 99.9) + 1e-12),
        hf_pct=100 * float(X[f > 8000].sum() / X.sum()),
        len_err_ms=(abs(len(x) - expected_frames) / SR * 1000) if expected_frames else 0.0,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", help="render only these tracks (names, or 'stinger')")
    ap.add_argument("--check", action="store_true", help="only verify the files that are already there")
    ap.add_argument("-v", "--verbose", action="store_true", help="print per-bus levels")
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prov_path = OUT_DIR / "provenance.json"
    prov = json.loads(prov_path.read_text()) if prov_path.exists() else {}
    files = prov.setdefault("files", {})
    wanted = set(args.only) if args.only else None

    if not args.check:
        for name, bpm, seed, fn, target, style, purpose in TRACKS:
            if wanted and name not in wanted:
                continue
            t0 = time.time()
            T = Track(name, bpm, seed)
            cfg = fn(T)
            mx = T.mix(cfg["spec"], cfg["t60"], cfg["verb_lp"], cfg["dly_beats"], cfg["dly_fb"], cfg.get("pre_fx"), args.verbose)
            del T.buses
            y, gr = master(mx, target, lp=cfg.get("lp", 13000), lp_order=cfg.get("lp_order", 1))
            raw, lvl = encode(y, min(MAX_FILE_KB, KB_PER_SECOND * T.N / SR))
            (OUT_DIR / f"{name}.ogg").write_bytes(raw)
            files[f"{name}.ogg"] = dict(
                purpose=purpose, style=style, bpm=bpm, bars=BARS, beats_per_bar=4, frames=T.N, seconds=round(T.N / SR, 4),
                loop=True, generator=GENERATOR, seed=seed, date=RENDER_DATE, samples="none",
                licence="original; same licence as the repository", loudness_target_lufs=target,
                vorbis_compression_level=lvl)
            print(f"  rendered {name:10s} {time.time() - t0:5.1f} s  limiter GR max {gr:4.1f} dB  vorbis level {lvl}")
        if not wanted or "stinger" in wanted:
            name, seed, purpose = STINGER
            y, gr = render_stinger(seed)
            raw, lvl = encode(y, 40)
            (OUT_DIR / f"{name}.ogg").write_bytes(raw)
            files[f"{name}.ogg"] = dict(
                purpose=purpose, style="stinger", bpm=None, bars=None, frames=len(y), seconds=round(len(y) / SR, 4), loop=False,
                generator=GENERATOR, seed=seed, date=RENDER_DATE, samples="none",
                licence="original; same licence as the repository", loudness_target_lufs=-16.0,
                vorbis_compression_level=lvl)
            print(f"  rendered stinger")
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
          f"{'hd-tl':>6s} {'bar9':>5s} {'seam':>5s} {'>8k%':>5s}")
    ok, total, seen = True, 0, {}
    for fname, meta in sorted(files.items()):
        p = OUT_DIR / fname
        if not p.exists():
            print(f"{fname}: MISSING")
            ok = False
            continue
        r = check_file(p, meta.get("frames"), meta.get("bpm"))
        total += p.stat().st_size
        flags = []
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        if digest in seen:  # v0.9: every floor has its own loop, so no two files may be the same
            flags.append(f"same as {seen[digest]}")
        seen[digest] = fname
        if meta.get("style") not in ("office", "sphere", "boss", "calm", "stinger"):
            flags.append("style")
        if r["nan"]:
            flags.append("NaN")
        if r["true_peak_db"] > TRUE_PEAK_DB + 0.05:
            flags.append("true peak")
        if meta.get("loop"):
            if r["len_err_ms"] > 1.0 or abs(r["seconds"] - BARS * 4 * 60 / meta["bpm"]) > 0.001:
                flags.append("length")
            if r["seam_ratio"] > 1.0:
                flags.append("seam")
        ok &= not flags
        print(f"{fname:15s} {r['seconds']:7.3f} {r['kb']:6.1f} {r['peak_db']:6.2f} {r['true_peak_db']:6.2f} "
              f"{r['rms_db']:6.1f} {r['lufs']:6.1f} {r['head_tail_db']:6.1f} {r['bar9_db']:5.1f} {r['seam_ratio']:5.2f} {r['hf_pct']:5.2f} "
              f"{' '.join(flags)}")
    print("peak/TP in dBFS (TP = 4x oversampled), LUFS = integrated estimate; hd-tl = RMS of the first 50 ms\n"
          "minus the last 50 ms (dB), bar9 = the same across the internal bar 8 -> 9 line for comparison;\n"
          "seam = jump at the loop point / 99.9th percentile of sample steps (< 1: no click); >8k% = energy share")
    print(f"total {total / 1024:.1f} KB ({total} bytes)")
    if total >= TOTAL_LIMIT:
        print("total size over budget")
        ok = False
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
