"""Transition and texture sounds: the production glue and impact a producer drags in from an FX folder, as effect hits a writer
places by bar in `drums` ([hit, bar, beat, vel]). Registered into electro4's tables (end of electro4.py), so they play like its effect
hits in any kit; the writer's sheet is docs/SPEC-FXSOUNDS.md.
Everything is synthesized here in numpy, except the scratches, which scratch a CC0 recording (272 Merry Orks growled vowels, already
in packs/core/voices/material, see CREDITS.md).
Fitted sounds: the number in a name is bars, a "b" after it beats (noiserise4 = 4 bars, suck2b = 2 beats). A sound that leads into
a beat (risers, reverse sounds, sucks, sweep-ups) is written on its first beat and ends exactly on the beat its length reaches,
stopping dead in the last millisecond. A sound that lands (booms, downlifters, sweep-downs, tails) peaks at its start.
Each sound has 4 round robins (electro4 cycles them hit by hit): other noise, other scratch positions, other glitch slices.
usage (tools venv):  fxsounds5.py audition <out dir>    one wav per sound (fitted ones with a kick where they lead to), 129 bpm"""
import functools, os, sys, zlib
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly, lfilter

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.join(os.environ.get("KIT_PACKS") or os.path.join(os.path.dirname(HERE), "packs"), "core")
VERSION = 1  # bump after a change to any sound, and delete their "hit:electro:<name>" entries from cal4*.json


# ---------- building blocks (own copies, so electro4's edits don't move these sounds) ----------
def _t(sec): return np.arange(int(round(sec * SR))) / SR
def _f(kind, f, order=2): return butter(order, f, kind, fs=SR, output="sos")
def bp(x, lo, hi, order=2): return sosfilt(_f("bandpass", [lo, min(hi, SR * 0.45)], order), x, axis=0)
def hp(x, f, order=2): return sosfilt(_f("highpass", f, order), x, axis=0)
def lp(x, f, order=2): return sosfilt(_f("lowpass", min(f, SR * 0.45), order), x, axis=0)
def norm(x): return x / (np.abs(x).max() + 1e-12)
def ex(t, tau, t0=0.0): return np.where(t >= t0, np.exp(-np.maximum(t - t0, 0) / tau), 0.0)
def db(v): return 10 ** (np.asarray(v) / 20)


def fade_out(t, a, b):
    u = np.clip((t - a) / max(b - a, 1e-6), 0, 1); return 0.5 + 0.5 * np.cos(np.pi * u)


def sat(x, d): return np.tanh(d * norm(x)) / np.tanh(d)


def st(l, r=None):
    r = l if r is None else r; n = max(len(l), len(r)); y = np.zeros((n, 2)); y[:len(l), 0] = l; y[:len(r), 1] = r; return y


def ms(mid, side):
    """stereo from mid and side signals"""
    return st(mid + side, mid - side)


def rbj(kind, f, q):
    w = 2 * np.pi * min(max(f, 10.0), SR * 0.45) / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    if kind == "lp": b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    elif kind == "hp": b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    else: b = [al, 0, -al]  # band-pass, peak gain 1
    a = [1 + al, -2 * c, 1 - al]; return np.array(b) / a[0], np.array(a) / a[0]


def sweep(x, kind, fc, q, block=64):
    """a resonant filter (1-D) whose cutoff follows fc (Hz per sample, or a number), q a number or per sample; state carried"""
    fc = np.broadcast_to(np.asarray(fc, float), (len(x),)); qq = np.broadcast_to(np.asarray(q, float), (len(x),))
    y = np.zeros(len(x)); z = np.zeros(2)
    for i in range(0, len(x), block):
        j = min(i + block // 2, len(x) - 1); b, a = rbj(kind, float(fc[j]), float(qq[j])); y[i:i + block], z = lfilter(b, a, x[i:i + block], zi=z)
    return y


def phase_of(f):
    return np.cumsum(f) / SR


def saw(f):
    """a sawtooth following f (Hz per sample), made at twice the rate and decimated"""
    f2 = np.repeat(f, 2); ph = np.cumsum(f2) / (2 * SR); s = 2 * (ph % 1.0) - 1
    return resample_poly(s, 1, 2)[:len(f)]


def square(f):
    f2 = np.repeat(f, 2); ph = np.cumsum(f2) / (2 * SR); s = np.sign(np.sin(2 * np.pi * ph))
    return resample_poly(s, 1, 2)[:len(f)]


def end_dead(t, L, ms_=1.0):
    """1 until 1 ms before L, then 0 at L: a sound that stops dead on the beat"""
    return np.clip((L - t) / (ms_ / 1000), 0, 1)


def fade_in(t, sec): return np.clip(t / max(sec, 1e-6), 0, 1)


def partials(t, rng, lo, hi, k, tau, chans=2):
    """an inharmonic metal shimmer: k sine partials (log-spread lo..hi Hz), the higher softer and shorter; one array per side"""
    fs = np.exp(rng.uniform(np.log(lo), np.log(hi), k)); amps = (lo / fs) ** 0.35 * (0.5 + 0.5 * rng.random(k))
    taus = tau * (lo / fs) ** 0.4 * (0.6 + 0.6 * rng.random(k)); ph = rng.random((k, chans)); out = []
    for c in range(chans):
        y = np.zeros(len(t))
        for f, a, d, p0 in zip(fs, amps, taus, ph[:, c]): y += a * np.sin(2 * np.pi * (f * (1 + 0.0015 * (c - 0.5)) * t + p0)) * np.exp(-t / d)
        out.append(norm(y))
    return out


def tail(n, rng, taus, bands=((60, 400), (400, 2000), (2000, 7000), (7000, 15000))):
    """a reverb-like tail of n samples, one channel: decorrelated noise in four bands, each decaying with its own tau (s)"""
    t = np.arange(n) / SR; y = np.zeros(n)
    for (lo, hi), tau in zip(bands, taus): y += norm(bp(rng.standard_normal(n), lo, hi)) * np.exp(-t / tau) * (lo / 400) ** -0.15
    return y


def L_(beats, bpm): return beats * 60 / bpm


def grid_rate(u, steps):
    """a rate (per beat) that steps up at fractions of the sound: steps [(from_u, per_beat), ...]"""
    r = np.full(len(u), float(steps[0][1]))
    for u0, pb in steps: r[u >= u0] = pb
    return r


def gate_phase(rate_pb, bpm):
    """phase (cycles) of a gate running at rate_pb per beat (per sample), starting on the beat"""
    return np.cumsum(rate_pb * bpm / 60) / SR


# ---------- risers (lead into a downbeat: write on the first beat of the rise) ----------
def noiserise(beats):
    def f(v, rng, bpm):
        """white-noise riser: a low-pass opening from 400 Hz to 14 kHz with resonance building, a resonant whistle band riding under
        the cutoff, a gate that speeds up (8ths, then 16ths, then 32nds over the last quarter) and digs in deeper as it rises,
        widening from near mono to wide; -16 dB to full, its last 16th ungated; stops dead on the downbeat"""
        L = L_(beats, bpm); t = _t(L); u = t / L
        fc = 400 * (14000 / 400) ** (u ** 1.5); out = []
        rate = grid_rate(u, [(0, 2), (0.5, 4), (0.78, 8)]); ph = gate_phase(rate, bpm) % 1.0
        gate = 1 - (0.15 + 0.45 * u ** 2) * (ph > 0.55) * (t < L - L_(0.25, bpm))  # the last 16th open: it arrives full
        gate = lp(gate, 400)
        for k in range(2):
            n = rng.standard_normal(len(t))
            body = sweep(n, "lp", fc, 0.9 + 2.2 * u)
            whistle = sweep(rng.standard_normal(len(t)), "bp", fc * 0.7, 6.0)
            out.append(norm(hp(body, 120)) + 0.45 * norm(whistle))
        mid = (out[0] + out[1]) / 2; side = (out[0] - out[1]) / 2 * (0.25 + 0.75 * u)
        lvl = db(-16 + 16 * u ** 1.3) * gate * end_dead(t, L)
        return ms(mid * lvl, side * lvl)
    return f


def synthrise(beats):
    def f(v, rng, bpm):
        """synth riser: a seven-saw supersaw and a fifth above it climbing two octaves (110 to 440 Hz, faster at the end), the detune
        spreading as it climbs, through a low-pass opening 300 Hz to 12 kHz; gated in 8ths, then 16ths, then 32nds, the gate deepening;
        a noise rise a little under it; -26 dB to full, its last 16th ungated; stops dead on the downbeat"""
        L = L_(beats, bpm); t = _t(L); u = t / L; fp = 110 * 2 ** (2.0 * u ** 1.7)
        rate = grid_rate(u, [(0, 2), (0.5, 4), (0.75, 8)]); ph = gate_phase(rate, bpm) % 1.0
        gate = lp(1 - (0.25 + 0.6 * u) * (ph > 0.6) * (t < L - L_(0.25, bpm)), 300); spread = 12 + 28 * u; out = []
        for k in range(2):
            s = np.zeros(len(t))
            for i in range(7):
                c = (i - 3) / 3 * spread + 3 * rng.standard_normal(); s += saw(fp * 2 ** (c / 1200)) * (1.0 if i == 3 else 0.7)
                s += 0.45 * saw(fp * 1.5 * 2 ** ((c + 4) / 1200)) / 7
            y = sweep(s, "lp", 300 * (12000 / 300) ** (u ** 1.4), 1.2 + 2.5 * u)
            nz = sweep(rng.standard_normal(len(t)), "lp", 500 * (15000 / 500) ** (u ** 1.5), 1.0)
            out.append(np.tanh(1.5 * norm(y)) + 0.35 * norm(hp(nz, 200)))
        lvl = db(-26 + 26 * u ** 1.3) * gate * end_dead(t, L)
        return st(out[0] * lvl, out[1] * lvl)
    return f


def rollrise(beats):
    def f(v, rng, bpm):
        """a snare-roll rush: snare hits on the grid, quarters for the first quarter of its length, then 8ths, 16ths and 32nds, each
        a body that rises an octave over the roll and a noise crack opening up as it goes, hits louder and brighter as they come,
        over a faint noise rise; stops dead on the downbeat"""
        L = L_(beats, bpm); t = _t(L); u = t / L; spb = 60 / bpm; out = np.zeros((len(t), 2))
        steps = [(0, 1), (0.25, 2), (0.5, 4), (0.75, 8)]; ons = []
        for i, (u0, pb) in enumerate(steps):
            u1 = steps[i + 1][0] if i + 1 < len(steps) else 1.0; b = u0 * beats
            while b < u1 * beats - 1e-9: ons.append(b); b += 1 / pb
        for j, b in enumerate(ons):
            a = b * spb; uu = a / L
            tt = _t(0.15); f0 = 190 * 2 ** uu * (1 + 0.5 * np.exp(-tt / 0.006))
            body = np.sin(2 * np.pi * phase_of(f0)) * ex(tt, 0.03)
            nz = rng.standard_normal(len(tt)); crack = norm(bp(nz, 1500, 2500 + 9000 * uu)) * ex(tt, 0.045 * (1 - 0.6 * uu))
            x = (0.5 * body + crack) * db(-18 + 18 * uu ** 1.2) * (0.85 + 0.15 * rng.random())
            pan = 0.25 * (2 * rng.random() - 1); g = np.array([np.sqrt(1 - pan), np.sqrt(1 + pan)])
            ai = int(a * SR); n = min(len(x), len(t) - ai)
            if n > 0: out[ai:ai + n] += x[:n, None] * g
        nzr = np.stack([sweep(rng.standard_normal(len(t)), "lp", 400 * (12000 / 400) ** u, 1.0) for _ in range(2)], 1)
        out += 0.25 * nzr / (np.abs(nzr).max() + 1e-9) * db(-24 + 24 * u)[:, None]
        return out * end_dead(t, L)[:, None]
    return f


# ---------- landings (peak at their start) ----------
def downlift(beats):
    def f(v, rng, bpm):
        """downlifter: noise through a low-pass falling from 12 kHz to 150 Hz and a dark tone falling 1.2 kHz to 50 Hz, both
        fading from full to -30 dB, wide at the start and closing to the middle; peaks at its start"""
        L = L_(beats, bpm); t = _t(L); u = t / L; fc = 12000 * (150 / 12000) ** (u ** 0.6)
        tone_f = 1200 * (50 / 1200) ** (u ** 0.55); tone = sweep(saw(tone_f), "lp", tone_f * 2.5, 1.5)
        lvl = db(-30 * u ** 0.8) * fade_in(t, 0.004) * fade_out(t, L * 0.9, L); out = []
        for k in range(2): out.append(norm(sweep(rng.standard_normal(len(t)), "lp", fc, 1.4)))
        mid = (out[0] + out[1]) / 2 + 0.35 * norm(tone); side = (out[0] - out[1]) / 2 * (1 - 0.8 * u)
        return ms(mid * lvl, side * lvl)
    return f


def _boom(t, rng, f_lo, f_hi, glide, hold, tau, click=1.0):
    """a sub boom: a sine falling from f_hi + f_lo to f_lo (glide s), held full `hold` s then decaying tau s, driven, low-passed"""
    f = f_lo + f_hi * np.exp(-t / glide) + 90 * np.exp(-t / 0.008)
    env = np.where(t < hold, 1.0, np.exp(-(t - hold) / tau)) * fade_in(t, 0.002)
    sub = lp(np.tanh(2.2 * np.sin(2 * np.pi * phase_of(f)) * env), 220, 2)
    n = rng.standard_normal(len(t)); thump = norm(lp(n, 180, 2)) * ex(t, 0.035)
    clk = click * norm(bp(n, 900, 5000)) * ex(t, 0.0025)
    return norm(sub) + 0.6 * thump + 0.5 * clk


def boom(v, rng, bpm):
    """a boom for a drop: a hard low thump and click, then a sub falling from about 60 to 32 Hz in a quarter of a second, held a
    moment and decaying over about 1.5 s, with a short dark noise tail; peaks at its start"""
    t = _t(1.8); x = _boom(t, rng, 32, 28, 0.25, 0.12, 0.45)
    tl = [norm(lp(rng.standard_normal(len(t)), 2500)) * ex(t, 0.25) * 0.12 for _ in range(2)]
    return st((x + tl[0]) * fade_out(t, 1.5, 1.8), (x + tl[1]) * fade_out(t, 1.5, 1.8))


def boomdeep(v, rng, bpm):
    """a deeper, longer boom: the sub falls from about 55 to 26 Hz over half a second and rings about 3 s, a softer attack, a low
    rumble under it; peaks at its start"""
    t = _t(3.2); x = _boom(t, rng, 26, 30, 0.5, 0.3, 0.9, click=0.5)
    rum = [norm(lp(rng.standard_normal(len(t)), 90, 2)) * ex(t, 1.1) * 0.35 for _ in range(2)]
    return st((x + rum[0]) * fade_out(t, 2.7, 3.2), (x + rum[1]) * fade_out(t, 2.7, 3.2))


def subdrop(beats):
    def f(v, rng, bpm):
        """a sub drop under a landing: a pure sub (a touch of second harmonic so small speakers hear it) falling from 70 to 28 Hz over
        its length and fading out with it; no click; peaks at its start"""
        L = L_(beats, bpm); t = _t(L); u = t / L; fr = 70 * (28 / 70) ** (u ** 0.7)
        x = np.tanh(1.6 * np.sin(2 * np.pi * phase_of(fr))) * fade_in(t, 0.008) * (1 - u) ** 1.2
        return st(lp(x, 200, 2))
    return f


def hitwide(v, rng, bpm):
    """a huge wide hit: the boom, a broadband noise blast in its first 80 ms, a metal shimmer, a low-mid body and a long, wide,
    darkening tail (about 3 s) behind it; peaks at its start"""
    t = _t(3.4); b = _boom(t, rng, 30, 30, 0.3, 0.15, 0.6)
    sh = partials(t, rng, 1200, 12000, 40, 1.0); out = []
    for k in range(2):
        n = rng.standard_normal(len(t)); blast = norm(hp(n, 300)) * ex(t, 0.03) * fade_out(t, 0.06, 0.09)
        body = norm(bp(rng.standard_normal(len(t)), 80, 400)) * ex(t, 0.5)
        tl = tail(len(t), rng, (0.9, 0.8, 0.45, 0.25)) * fade_in(t - 0.01, 0.04)
        out.append(1.0 * b + 0.9 * blast + 0.4 * body + 0.25 * sh[k] * ex(t, 0.8) + 0.45 * norm(tl))
    return st(out[0] * fade_out(t, 2.8, 3.4), out[1] * fade_out(t, 2.8, 3.4))


# ---------- reverse sounds (end on their beat) ----------
def revcym(beats):
    def f(v, rng, bpm):
        """a reverse cymbal: a crash (noise over 3 kHz and a metal shimmer) played backwards, so it swells into the beat and stops
        dead on it; its decay is fitted to the length, so the swell steepens over the last quarter"""
        L = L_(beats, bpm); t = _t(L); sh = partials(t, rng, 2500, 14000, 40, max(0.3, 0.45 * L)); out = []
        for k in range(2):
            n = rng.standard_normal(len(t)); x = (norm(hp(n, 3000, 4)) * ex(t, 0.35 * L) + 0.6 * sh[k]) * fade_in(t, 0.001)
            out.append(x[::-1])
        return st(*out) * end_dead(t, L)[:, None]
    return f


def revswell(beats):
    def f(v, rng, bpm):
        """a reverse swell: a broadband hit's reverb played backwards: low and dark at first, the top end arriving late (bright
        bands decay faster, so reversed they come last), ending on a reversed noise burst exactly on the beat; fuller and lower than
        the reverse cymbal"""
        L = L_(beats, bpm); t = _t(L); out = []
        for k in range(2):
            tl = tail(len(t), rng, (0.45 * L, 0.35 * L, 0.22 * L, 0.14 * L))
            burst = norm(bp(rng.standard_normal(len(t)), 150, 9000)) * ex(t, 0.012)
            low = norm(lp(rng.standard_normal(len(t)), 300)) * ex(t, 0.4 * L)
            out.append((norm(tl) + 0.8 * burst + 0.4 * low)[::-1])
        return st(*out) * end_dead(t, L)[:, None]
    return f


def revsnare(beats):
    def f(v, rng, bpm):
        """a reverse snare: a snare and its room played backwards, a pickup that sucks into the beat and stops dead on it"""
        L = L_(beats, bpm); t = _t(L); out = []
        for k in range(2):
            body = np.sin(2 * np.pi * phase_of(200 * (1 + 0.4 * np.exp(-t / 0.006)))) * ex(t, 0.05)
            crack = norm(bp(rng.standard_normal(len(t)), 1200, 9000)) * ex(t, 0.08)
            room = tail(len(t), rng, (0.2 * L, 0.3 * L, 0.25 * L, 0.18 * L))
            out.append((0.5 * body + crack + 0.6 * norm(room))[::-1])
        return st(*out) * end_dead(t, L)[:, None]
    return f


def suck(beats):
    def f(v, rng, bpm):
        """suction: a reverse-reverb inhale into a hit. Air drawn in, the level climbing steeply over the last third, the band
        brightening toward the end with a vowel-like hollow (a resonance rising 900 Hz to 2.6 kHz), a reversed crack in the
        last 20 ms; stops dead on the beat"""
        L = L_(beats, bpm); t = _t(L); u = t / L; out = []
        for k in range(2):
            tl = tail(len(t), rng, (0.18 * L, 0.16 * L, 0.12 * L, 0.08 * L))[::-1]
            hol = sweep(rng.standard_normal(len(t)), "bp", 900 * (2600 / 900) ** u, 4.0) * u ** 3
            crack = (norm(hp(rng.standard_normal(len(t)), 2000)) * ex(t, 0.006))[::-1]
            out.append(norm(tl) + 0.5 * norm(hol) + 0.7 * crack)
        return st(*out) * end_dead(t, L)[:, None]
    return f


def suckup(beats):
    def f(v, rng, bpm):
        """the tail's suction: airy noise left behind after a cut, rising. A low-pass opening slowly from 1.8 to 5 kHz, the level
        climbing about 10 dB, most of it in the last third, a hollow resonance sliding up from 500 Hz to 1.6 kHz and a low rumble
        swelling with it; fades in over 20 ms, stops dead
        at the end of its length"""
        L = L_(beats, bpm); t = _t(L); u = t / L; out = []
        for k in range(2):
            air = sweep(rng.standard_normal(len(t)), "lp", 1800 * (5000 / 1800) ** (u ** 1.2), 1.1)
            hol = sweep(rng.standard_normal(len(t)), "bp", 500 * (1600 / 500) ** u, 3.0)
            rum = lp(hp(rng.standard_normal(len(t)), 80), 400)
            out.append(norm(hp(air, 200)) + 0.6 * norm(hol) * (0.5 + 0.5 * u ** 2) + 0.35 * norm(rum) * (0.6 + 0.8 * u ** 2.5))
        lvl = db(-10 + 10 * u ** 2.2) * fade_in(t, 0.02) * end_dead(t, L, 3.0)
        return st(out[0] * lvl, out[1] * lvl)
    return f


# ---------- noise sweeps ----------
def _sweep(beats, up):
    def f(v, rng, bpm):
        """a white-noise sweep: a resonant band (Q 5) with a broad band under it, sweeping 150 Hz to 12 kHz (up: ending dead on its
        beat at full level) or 12 kHz to 150 Hz (down: full at its start, falling to -24 dB)"""
        L = L_(beats, bpm); t = _t(L); u = t / L; uu = u if up else 1 - u
        fc = 150 * (12000 / 150) ** (uu ** 1.2); out = []
        for k in range(2):
            n = rng.standard_normal(len(t)); y = norm(sweep(n, "bp", fc * (1 + 0.02 * k), 5.0)) + 0.5 * norm(sweep(n, "bp", fc, 0.8))
            out.append(norm(y))
        lvl = db(-18 + 18 * u ** 1.3) * end_dead(t, L) if up else db(-24 * u ** 0.9) * fade_in(t, 0.004) * fade_out(t, 0.9 * L, L)
        return st(out[0] * lvl, out[1] * lvl)
    return f


def whoosh(beats):
    def f(v, rng, bpm):
        """a whoosh passing by: a noise band rising 250 Hz to 7 kHz and falling back, loudest in the middle of its length, moving
        left to right"""
        L = L_(beats, bpm); t = _t(L); u = t / L; fc = 250 * (7000 / 250) ** np.sin(np.pi * u) ** 1.5
        n = rng.standard_normal(len(t)); y = norm(sweep(n, "bp", fc, 2.5)) + 0.4 * norm(sweep(n, "bp", fc * 1.8, 6.0))
        e = np.sin(np.pi * u) ** 2; pan = -0.7 + 1.4 * u
        return st(y * e * np.sqrt((1 - pan) / 2), y * e * np.sqrt((1 + pan) / 2))
    return f


# ---------- scratches and vinyl friction ----------
@functools.lru_cache(maxsize=4)
def _scratch_src(i):
    """a scratch's record: a growled vowel (272 Merry Orks, CC0) with a little noise, 48 kHz mono, peak 1"""
    import soundfile as sf
    f = os.path.join(PACKS, "voices", "material", f"growl-a-{1 + i % 3}.wav"); x, sr = sf.read(f, always_2d=True); x = x.mean(1)
    if sr != SR: x = resample_poly(x, SR, sr)
    a = np.abs(x); on = int(np.argmax(a > 0.05 * a.max())); x = x[on:]; x = norm(x)
    rng = np.random.default_rng(7 + i); x = x + 0.08 * norm(bp(rng.standard_normal(len(x)), 800, 5000))
    x.setflags(write=False); return x


def _scrub(src, pos):
    """play src at positions pos (seconds, per sample); level follows the record's speed (a cartridge answers velocity)"""
    i = np.clip(pos * SR, 0, len(src) - 2); y = np.interp(i, np.arange(len(src)), src)
    sp = np.abs(np.gradient(pos) * SR); return y * np.clip(sp / 1.5, 0, 1.4) ** 0.7


def _scratch(beats, strokes, kind=""):
    def f(v, rng, bpm):
        """a turntable scratch on a growled vowel: forward-and-back strokes (peak speed about 2.5 times normal), the level following
        the speed; chirp: the fader cuts the back stroke; long: a slow forward drag then a fast rip back, fader-gated in 16ths"""
        L = L_(beats, bpm); t = _t(L); u = t / L; src = _scratch_src(int(rng.integers(3))); p0 = rng.uniform(0.05, 0.25)
        if kind == "long":
            drag = 0.55 * L * (u / 0.7) ** 1.3 * 0.9; back = 0.55 * L * 0.9 * (1 - np.clip((u - 0.7) / 0.3, 0, 1) ** 0.8)
            pos = p0 + np.where(u < 0.7, drag, back)
            g = lp(((gate_phase(np.full(len(t), 4.0), bpm) % 1.0) < 0.7).astype(float), 600)
        else:
            D = 2.5 * (L / strokes) / np.pi; ph0 = 0.06  # the stroke starts already moving (about a third of its top speed): its sound starts on the note
            pos = p0 + D * (1 - np.cos(2 * np.pi * (strokes * u * (1 - 2 * ph0 / strokes) + ph0))) / 2
            g = np.ones(len(t))
            if kind == "chirp": g = lp(((strokes * u) % 1.0 < 0.55).astype(float), 800)
        y = _scrub(src, pos) * g; y = hp(y, 150)
        y = y * fade_in(t, 0.002) * end_dead(t, L, 2.0); pan = 0.3 * (2 * rng.random() - 1)
        return st(y * np.sqrt(1 - pan), y * np.sqrt(1 + pan))
    return f


def scratchwash(v, rng, bpm):
    """a scratch wash for behind a riff: three quiet streams of fast, random scratching (the record jerked back and forth 12 to 25
    times a second) through 1 to 6 kHz, with noise friction, wide; one beat with a soft swell and release"""
    L = L_(1, bpm); t = _t(L); u = t / L; out = np.zeros((len(t), 2))
    for k in range(3):
        src = _scratch_src(k); w = lp(rng.standard_normal(len(t)), 12 + 13 * rng.random(), 2); w = w / (np.abs(w).max() + 1e-9)
        pos = rng.uniform(0.1, 0.4) + 0.06 * w + 0.15 * u
        y = bp(_scrub(src, pos), 1000, 6000); pan = [-0.7, 0.0, 0.7][k]
        out[:, 0] += y * np.sqrt(1 - pan); out[:, 1] += y * np.sqrt(1 + pan)
    fr = np.stack([norm(bp(rng.standard_normal(len(t)), 2000, 9000)) * np.abs(lp(rng.standard_normal(len(t)), 30)) * 6 for _ in range(2)], 1)
    out = out / (np.abs(out).max() + 1e-9) + 0.3 * fr
    return out * (np.sin(np.pi * u) ** 0.6)[:, None]


def vinyl(v, rng, bpm):
    """vinyl friction: a hand dragging on a record, half a beat. A rough rub (300 Hz to 3 kHz noise under an uneven pressure), the
    vowel smeared slow underneath, a few crackles"""
    L = L_(0.5, bpm); t = _t(L); u = t / L
    pr = np.abs(lp(rng.standard_normal(len(t)), 25, 2)); pr = 0.3 + pr / (pr.max() + 1e-9)
    rub = norm(bp(rng.standard_normal(len(t)), 300, 3000)) * pr
    src = _scratch_src(int(rng.integers(3))); pos = rng.uniform(0.1, 0.3) + np.cumsum(0.25 + 0.3 * pr) / SR
    sm = hp(_scrub(src, pos), 120) * 0.6
    cr = np.zeros(len(t)); ev = np.nonzero(rng.random(len(t)) < 40 / SR)[0]
    for i in ev: cr[i:i + 30] += rng.standard_normal(len(cr[i:i + 30])) * (0.3 + 0.7 * rng.random())
    x = (rub + norm(sm) * 0.7 + 0.5 * hp(cr, 2000)) * fade_in(t, 0.01) * fade_out(t, 0.8 * L, L)
    return st(x, np.roll(x, 24))


# ---------- pumping air and wash (behind the beat) ----------
def pump_env(u):
    """a sidechain pump's curve over a beat:
    about 13 dB down on the beat, back up by 0.6 of the beat, held, easing 6 dB before the next beat"""
    d = np.interp(u, [0.0, 0.08, 0.35, 0.6, 0.88, 1.0], [-13.0, -11.5, -4.0, 0.0, -0.5, -6.0])
    return db(d)


def _air(v, rng, bpm, beats, hi=False, wash=False):
    L = L_(beats, bpm); t = _t(L); out = []
    u = (t / L * beats) % 1.0
    if wash: sh = partials(t, rng, 3000, 14000, 30, 0.6 * L)
    for k in range(2):
        n = rng.standard_normal(len(t))
        if wash:
            x = norm(hp(n, 5000, 4)) * 0.7 + 0.5 * sh[k] * (0.6 + 0.4 * np.abs(lp(rng.standard_normal(len(t)), 30, 2)) / 0.05)
        elif hi:
            x = norm(bp(n, 6000, 14000)) + 0.3 * norm(sweep(rng.standard_normal(len(t)), "bp", 9000 + 1500 * np.sin(2 * np.pi * 3 * t), 3.0))
        else:  # breath: a "hhh" with a few soft formants over a broad hiss
            x = 0.6 * norm(bp(n, 1800, 7000))
            for fo, q, a in ((1300, 3.0, 0.5), (2500, 3.5, 0.6), (3700, 4.0, 0.45), (5200, 4.0, 0.35)):
                x = x + a * norm(sweep(rng.standard_normal(len(t)), "bp", fo * (1 + 0.04 * k), q))
            x = x * (1 + 0.25 * lp(rng.standard_normal(len(t)), 20, 2) / 0.05)
        out.append(norm(x))
    e = pump_env(u) * fade_in(t, 0.003) * end_dead(t, L, 3.0)
    return st(out[0] * e, out[1] * e)


def air(v, rng, bpm): """breathy air, one pump: a soft "hhh" (1.3 to 5 kHz formants over broad hiss), 13 dB down on the beat, swelling back by 0.6 of the beat, easing off before the next one; wide"""; return _air(v, rng, bpm, 1)
def airhi(v, rng, bpm): """the pump on bright hiss (6 to 14 kHz) with a slowly moving shimmer"""; return _air(v, rng, bpm, 1, hi=True)
def washpump(v, rng, bpm): """the pump on a cymbal wash (noise over 5 kHz and a metal shimmer)"""; return _air(v, rng, bpm, 1, wash=True)
def airbar(v, rng, bpm): """air over a whole bar: four pumps, one a beat"""; return _air(v, rng, bpm, 4)
def washbar(v, rng, bpm): """the cymbal wash over a whole bar: four pumps"""; return _air(v, rng, bpm, 4, wash=True)


# ---------- glitches and bursts (interruptions) ----------
def _crush(x, hold, bits):
    y = np.repeat(x[::hold], hold)[:len(x)]; q = 2 ** (bits - 1); return np.round(y * q) / q


def glitch(v, rng, bpm):
    """a digital glitch, a quarter beat: four to seven slices of 8 to 30 ms, each crushed noise, a square tone or a buzz, at a
    reduced sample rate and bit depth, hard-gated, jumping in pitch and place"""
    L = L_(0.25, bpm); n = int(L * SR); y = np.zeros((n, 2)); a = 0
    while a < n - 200:
        w = int(SR * rng.uniform(0.008, 0.03)); tt = np.arange(w) / SR; kind = int(rng.integers(3))
        if kind == 0: s = rng.standard_normal(w)
        elif kind == 1: s = np.sign(np.sin(2 * np.pi * rng.uniform(300, 3000) * tt))
        else: s = np.sign(np.sin(2 * np.pi * rng.uniform(60, 200) * tt)) * (0.5 + 0.5 * rng.standard_normal(w))
        s = _crush(np.clip(s, -1, 1), int(rng.integers(3, 16)), int(rng.integers(3, 7))); s[:12] *= np.linspace(0, 1, 12); s[-12:] *= np.linspace(1, 0, 12)
        pan = 0.8 * (2 * rng.random() - 1); m = min(w, n - a)
        y[a:a + m, 0] += s[:m] * np.sqrt(1 - pan) * (0.6 + 0.4 * rng.random()); y[a:a + m, 1] += s[:m] * np.sqrt(1 + pan) * (0.6 + 0.4 * rng.random())
        a += w + int(SR * rng.uniform(0.001, 0.004))
    return y


def glitchroll(v, rng, bpm):
    """a glitch roll, one beat: a crushed grain (noise and a tone) repeated in 8ths, then 16ths, then 32nds, rising in pitch as it
    speeds up, gated; ends dead on the next beat"""
    L = L_(1, bpm); t = _t(L); spb = 60 / bpm; y = np.zeros((len(t), 2))
    g0 = int(spb / 8 * SR); tt = np.arange(g0 * 2) / SR
    grain = _crush(0.6 * rng.standard_normal(len(tt)) + np.sign(np.sin(2 * np.pi * rng.uniform(400, 900) * tt)), 6, 5)
    b = 0.0
    while b < 1 - 1e-9:
        step = 0.5 if b < 0.5 else (0.25 if b < 0.75 else 0.125); r = 1 + b; w = int(step * spb * SR * 0.7)
        idx = np.arange(w) * r; s = np.interp(idx, np.arange(len(grain)), grain)[:w]; s[:12] *= np.linspace(0, 1, 12); s[-12:] *= np.linspace(1, 0, 12)
        a = int(b * spb * SR); m = min(w, len(t) - a); pan = 0.4 * (2 * rng.random() - 1)
        y[a:a + m, 0] += s[:m] * np.sqrt(1 - pan); y[a:a + m, 1] += s[:m] * np.sqrt(1 + pan); b += step
    return y * end_dead(t, L)[:, None]


def burst(v, rng, bpm):
    """a noise burst: full-band white noise, hard on, held about 45 ms, off in 5 ms; wide"""
    t = _t(0.06); e = fade_in(t, 0.0005) * fade_out(t, 0.045, 0.05)
    return st(np.tanh(1.5 * rng.standard_normal(len(t))) * e, np.tanh(1.5 * rng.standard_normal(len(t))) * e)


def tearburst(v, rng, bpm):
    """a tearing burst, a quarter beat: noise ripped through a flanging comb whose delay sweeps, a gritty 60 to 120 Hz rasp
    in it, crackles, a fast attack and a decay to a gated stop; the friction at an interruption"""
    L = L_(0.25, bpm); t = _t(L); u = t / L; out = []
    for k in range(2):
        n = rng.standard_normal(len(t)); d = (0.0008 + 0.004 * u ** 0.7) * SR; i = np.arange(len(t)) - d
        dl = np.interp(i, np.arange(len(t)), n, left=0); x = n + 0.9 * dl
        rasp = 1 + 0.8 * np.sign(np.sin(2 * np.pi * phase_of(np.full(len(t), rng.uniform(60, 120)))))
        cr = (rng.random(len(t)) < 300 / SR) * rng.standard_normal(len(t)) * 6
        y = bp(x * rasp, 300, 8000) + hp(cr, 2000)
        out.append(np.tanh(1.8 * norm(y)) * ex(t, 0.4 * L) * fade_in(t, 0.001) * end_dead(t, L, 2.0))
    return st(*out)


# ---------- darker, breathier zaps (sit behind a mix) ----------
def _zap(t, rng, f_hi, f_lo, tau, dark=1.2, breath=0.5, k=0):
    f = f_lo + (f_hi - f_lo) * np.exp(-t / tau)
    osc = 0.6 * saw(f * (1 + 0.003 * k)) + 0.4 * np.sin(2 * np.pi * phase_of(f))
    y = sweep(osc, "lp", dark * f + 300, 1.6)
    br = sweep(rng.standard_normal(len(t)), "bp", 2 * f + 400, 2.0)
    return norm(y) + breath * norm(br)


def darkzap(v, rng, bpm):
    """a dark zap: a falling tone (1.8 kHz to 180 Hz, fast) low-passed close to its pitch, breath noise riding a band above it,
    a 2 ms attack, about 0.14 s"""
    t = _t(0.16); e = fade_in(t, 0.002) * ex(t, 0.06) * fade_out(t, 0.12, 0.16)
    return st(_zap(t, rng, 1800, 180, 0.025) * e, _zap(t, rng, 1800, 180, 0.025, k=1) * e)


def darkzap2(v, rng, bpm):
    """the dark zap lower and longer: 900 Hz to 90 Hz, about 0.2 s"""
    t = _t(0.22); e = fade_in(t, 0.003) * ex(t, 0.09) * fade_out(t, 0.17, 0.22)
    return st(_zap(t, rng, 900, 90, 0.04) * e, _zap(t, rng, 900, 90, 0.04, k=1) * e)


def breathzap(v, rng, bpm):
    """a whispered laser: only breath, a noise band (resonant, Q 6, over a broader one) falling 3.5 kHz to 350 Hz, about 0.22 s"""
    t = _t(0.24); f = 350 + 3150 * np.exp(-t / 0.05); out = []
    for k in range(2):
        n = rng.standard_normal(len(t)); out.append(norm(sweep(n, "bp", f, 6.0)) + 0.5 * norm(sweep(n, "bp", f, 1.5)))
    e = fade_in(t, 0.003) * ex(t, 0.08) * fade_out(t, 0.19, 0.24)
    return st(out[0] * e, out[1] * e)


def darklaser(v, rng, bpm):
    """a dark laser over one beat: saw and square falling 1.6 kHz to 60 Hz through a low-pass just over the pitch (not the
    bright resonant one), breath on top, detuned wide, fading with the fall"""
    L = L_(1, bpm); t = _t(L); u = t / L; fp = 1600 * (60 / 1600) ** (u ** 0.6); out = []
    for det in (-12, 12):
        ff = fp * 2 ** (det / 1200); x = 0.6 * square(ff) + 0.4 * saw(ff)
        y = sweep(x, "lp", 1.3 * ff + 200, 2.5); br = sweep(rng.standard_normal(len(t)), "bp", 3 * ff + 500, 3.0)
        out.append((norm(y) + 0.55 * norm(br)) * fade_in(t, 0.003) * (1 - u) ** 0.7)
    return st(*out)


def pewdark(v, rng, bpm):
    """a dark pew with its echo, half a beat: the dark zap, then two echoes an 8th note apart, each 8 dB down and darker"""
    L = L_(0.5, bpm); t = _t(L); spb = 60 / bpm; z = darkzap(v, rng, bpm); y = np.zeros((len(t), 2))
    for i, (g, c) in enumerate(((1.0, None), (db(-8), 2500), (db(-16), 1500))):
        a = int(i * spb / 4 * SR); x = z if c is None else lp(z, c); m = min(len(x), len(t) - a)
        if m > 0: y[a:a + m] += g * x[:m]
    return y * fade_out(t, 0.9 * L, L)[:, None]


# ---------- the connected resonant wobble ----------
def _wobble(beats, rate=2.0, down=False):
    def f(v, rng, bpm):
        """a connected resonant wobble: a dense buzz (a 24 Hz pulse train, so no key of its own, with noise) through a resonant
        low-pass (Q 8) swept up and back down every 8th note (16th for fast) between 300 Hz and 1.8 kHz, driven, kept over 150 Hz so
        a held bass note under it gives the pitch; down: the sweep's top falls from 2.5 kHz to 500 Hz over the length. Starts and
        ends at the bottom of a sweep, so chained wobbles join without a seam; ends dead"""
        L = L_(beats, bpm); t = _t(L); u = t / L
        ph = gate_phase(np.full(len(t), rate), bpm) % 1.0; tri = 1 - np.abs(2 * ph - 1)  # 0 at the beat, 1 halfway
        lo = 300 if not down else 300 * (180 / 300) ** u; hi = 1800 if not down else 2500 * (500 / 2500) ** u
        fc = lo * (hi / lo) ** tri; out = []
        for k in range(2):
            pulse = square(np.full(len(t), 24.0 * (1 + 0.01 * k))) * 0.5 + 0.5 * saw(np.full(len(t), 24.0 * 1.003))
            src = pulse + 0.35 * rng.standard_normal(len(t))
            y = sweep(src, "lp", fc, 8.0); y = np.tanh(2.0 * norm(y)); y = hp(y, 150, 4)
            out.append(norm(y) * fade_in(t, 0.004) * end_dead(t, L, 3.0))
        return st(*out)
    return f


# ---------- tables ----------
FX = {
    **{f"noiserise{b}": noiserise(4 * b) for b in (1, 2, 4, 8)},
    **{f"synthrise{b}": synthrise(4 * b) for b in (1, 2, 4, 8)},
    **{f"rollrise{b}": rollrise(4 * b) for b in (1, 2, 4)},
    "downlift2b": downlift(2), "downlift1": downlift(4), "downlift2": downlift(8),
    "boom": boom, "boomdeep": boomdeep, "subdrop1": subdrop(4), "subdrop2": subdrop(8), "hitwide": hitwide,
    "revcym1b": revcym(1), "revcym2b": revcym(2), "revcym1": revcym(4), "revcym2": revcym(8),
    "revswell2b": revswell(2), "revswell1": revswell(4), "revswell2": revswell(8),
    "revsnare1b": revsnare(1), "revsnare2b": revsnare(2),
    "suck1b": suck(1), "suck2b": suck(2), "suck1": suck(4), "suckup1": suckup(4), "suckup2": suckup(8),
    **{f"sweepup{n}": _sweep(b, True) for n, b in (("1b", 1), ("2b", 2), ("1", 4), ("2", 8))},
    **{f"sweepdown{n}": _sweep(b, False) for n, b in (("1b", 1), ("2b", 2), ("1", 4), ("2", 8))},
    "whoosh2b": whoosh(2), "whoosh1": whoosh(4),
    "scratch": _scratch(0.5, 1), "scratch2": _scratch(0.5, 2), "scratchchirp": _scratch(0.25, 1, "chirp"), "scratchlong": _scratch(1, 1, "long"),
    "scratchwash": scratchwash, "vinyl": vinyl,
    "air": air, "airhi": airhi, "washpump": washpump, "airbar": airbar, "washbar": washbar,
    "glitch": glitch, "glitchroll": glitchroll, "burst": burst, "tearburst": tearburst,
    "darkzap": darkzap, "darkzap2": darkzap2, "breathzap": breathzap, "darklaser": darklaser, "pewdark": pewdark,
    "wobble2b": _wobble(2), "wobble1": _wobble(4), "wobble2": _wobble(8), "wobblefast1": _wobble(4, rate=4.0),
    "wobbledown1": _wobble(4, down=True), "wobbledown2": _wobble(8, down=True),
}
# length in beats of every sound fitted to the tempo (all but the fixed-length booms, hit, bursts, zaps)
BEATS = {**{f"noiserise{b}": 4 * b for b in (1, 2, 4, 8)}, **{f"synthrise{b}": 4 * b for b in (1, 2, 4, 8)}, **{f"rollrise{b}": 4 * b for b in (1, 2, 4)},
         "downlift2b": 2, "downlift1": 4, "downlift2": 8, "subdrop1": 4, "subdrop2": 8, "revcym1b": 1, "revcym2b": 2, "revcym1": 4, "revcym2": 8,
         "revswell2b": 2, "revswell1": 4, "revswell2": 8, "revsnare1b": 1, "revsnare2b": 2, "suck1b": 1, "suck2b": 2, "suck1": 4, "suckup1": 4, "suckup2": 8,
         **{f"sweep{d}{n}": b for d in ("up", "down") for n, b in (("1b", 1), ("2b", 2), ("1", 4), ("2", 8))}, "whoosh2b": 2, "whoosh1": 4,
         "scratch": 0.5, "scratch2": 0.5, "scratchchirp": 0.25, "scratchlong": 1, "scratchwash": 1, "vinyl": 0.5,
         "air": 1, "airhi": 1, "washpump": 1, "airbar": 4, "washbar": 4, "glitch": 0.25, "glitchroll": 1, "tearburst": 0.25,
         "darklaser": 1, "pewdark": 0.5, "wobble2b": 2, "wobble1": 4, "wobble2": 8, "wobblefast1": 4, "wobbledown1": 4, "wobbledown2": 8}
TEMPO_FIT = set(BEATS)
# where the peak sits: "end" (leads into the beat its length reaches), "start" (lands), "middle", "pump" (0.6 of each beat)
PEAK = {**{h: "end" for h in FX if h.startswith(("noiserise", "synthrise", "rollrise", "revcym", "revswell", "revsnare", "suck1", "suck2", "sweepup"))},
        "suck1b": "end", "suckup1": "end", "suckup2": "end",
        **{h: "start" for h in FX if h.startswith(("downlift", "boom", "subdrop", "hitwide", "sweepdown", "scratch", "vinyl", "glitch", "burst", "tearburst", "darkzap", "breathzap", "darklaser", "pewdark"))},
        "whoosh2b": "middle", "whoosh1": "middle", "scratchwash": "middle", "scratch": "start",
        **{h: "pump" for h in ("air", "airhi", "washpump", "airbar", "washbar")}, **{h: "steady" for h in FX if h.startswith("wobble")}}
RECORDED = {h for h in FX if h.startswith("scratch")} | {"vinyl"}
LEVEL_DB = {**{f"noiserise{b}": 0.0 for b in (1, 2, 4, 8)}, **{f"synthrise{b}": -2.0 for b in (1, 2, 4, 8)}, **{f"rollrise{b}": 0.0 for b in (1, 2, 4)},
            "downlift2b": -4.0, "downlift1": -4.0, "downlift2": -4.0, "boom": -2.0, "boomdeep": -3.0, "subdrop1": -4.0, "subdrop2": -4.0, "hitwide": -3.0,
            "revcym1b": -3.0, "revcym2b": -3.0, "revcym1": -3.0, "revcym2": -3.0, "revswell2b": -2.0, "revswell1": -2.0, "revswell2": -2.0,
            "revsnare1b": -2.0, "revsnare2b": -2.0, "suck1b": 0.0, "suck2b": -1.0, "suck1": -2.0, "suckup1": -2.0, "suckup2": -2.0,
            **{f"sweep{d}{n}": -2.0 for d in ("up", "down") for n in ("1b", "2b", "1", "2")}, "whoosh2b": -4.0, "whoosh1": -4.0,
            "scratch": -3.0, "scratch2": -3.0, "scratchchirp": -3.0, "scratchlong": -4.0, "scratchwash": -8.0, "vinyl": -6.0,
            "air": -4.0, "airhi": -5.0, "washpump": -4.0, "airbar": -4.0, "washbar": -4.0,
            "glitch": -4.0, "glitchroll": -5.0, "burst": -4.0, "tearburst": -4.0,
            "darkzap": -5.0, "darkzap2": -5.0, "breathzap": -6.0, "darklaser": -4.0, "pewdark": -6.0,
            "wobble2b": 2.0, "wobble1": 2.0, "wobble2": 2.0, "wobblefast1": 2.0, "wobbledown1": 2.0, "wobbledown2": 2.0}
WORDS = {h: " ".join((FX[h].__doc__ or "").split()) for h in FX}  # each sound's docstring (the fitted ones' inner function)
assert set(LEVEL_DB) == set(FX) and set(PEAK) == set(FX), (set(FX) - set(LEVEL_DB), set(FX) - set(PEAK))


def audition(out, bpm=129.0):
    """one wav per sound through electro4's hit path at unit calibration (its kick anchor): fitted sounds that lead into a beat get
    a kick there; plus an index (json) of names, seconds, peak position"""
    import json, soundfile as sf
    sys.path.insert(0, HERE); import electro4 as E
    os.makedirs(out, exist_ok=True); spb = 60 / bpm; res = {}
    gk = dict(E.cal_entries("kick"))["hit:electro:kick"]
    for h in FX:
        g = dict(E.cal_entries(h))[f"hit:electro:{h}"]; y = E.hit_audio(h, [(0.0, 0.8)], bpm) * g
        if PEAK[h] == "end":
            k = E.hit_audio("kick", [(BEATS[h], 0.9)], bpm) * gk; n = max(len(y), len(k)); z = np.zeros((n, 2)); z[:len(y)] += y; z[:len(k)] += k; y = z
        y = np.concatenate([np.zeros((SR // 10, 2)), y, np.zeros((SR // 4, 2))])
        sf.write(f"{out}/{h}.wav", y.astype(np.float32), SR, subtype="FLOAT")
        a = np.abs(y).max(1); res[h] = {"seconds": round(len(y) / SR, 2), "peak_dbfs": round(float(20 * np.log10(a.max() + 1e-12)), 1),
                                        "peak_at_s": round(float(np.argmax(a)) / SR - 0.1, 3), "beats": BEATS.get(h), "peak": PEAK[h]}
    json.dump(res, open(f"{out}/index.json", "w"), indent=1); return res


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "audition":
        print(len(audition(sys.argv[2])), "sounds")
    else: print(__doc__)
