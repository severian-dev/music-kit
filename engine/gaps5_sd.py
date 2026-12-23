"""Part `growl`: a talking, tearing bass voice, synthesized note by note in numpy
(fxsounds5's filters and oscillators, read only). Its arts:
  grind   (default, also legato)  a low beating buzz (three detuned saws and a sub square) driven harder through the note into a tearing
                                  sustain: the vowel opens from "o" to "a", the drive climbs, a period-doubling rasp and torn noise come in
                                  over the second half; a dead stop at the note's end
  hold    the same with a torn tail: the sound frays out over 0.12 s after the note's end instead of stopping dead
  knock   one hollow object struck: a hard front, a sharp pitch drop into a short noisy hollow tail (its resonance different
          each time), the ring killed before the next front
  shout   the two-stage talking sweep: a low bark ("wo") for the first 40%, then the resonances sweep far up ("a" to "ai") as the pitch
          leaps a minor third, heavily driven, its upper edge widened; a short stop
  bark    a short low bark whose vowel starts to open and is choked shut before it gets there
  yell    a coarse sucked-in scrape (irregular pulses, no buzz), the buzz coming up through it, an open "a"
          turning into a narrower "i" (re-filtered after the drive) as the upper resonance sweeps on up and breaks in and out; the voice
          tears over its last third and is cut on the torn edge
  sub     the simple centred bass: a sine with a little second harmonic, gated with the note
Low end centred (under 300 Hz mono); only the band over 1.2 kHz is widened."""
import numpy as np
from scipy.signal import butter, sosfilt
import fxsounds5 as F5
SR = F5.SR
ARTS = ("grind", "hold", "knock", "shout", "bark", "yell", "sub")


def _env_gate(n, a, r):
    e = np.ones(n); a = max(1, int(a * SR)); r = max(1, int(r * SR)); e[:a] = np.linspace(0, 1, a)
    e[-r:] *= np.linspace(1, 0, r); return e


def _bp(x, f, q): return F5.sweep(x, "bp", f, q)


def _split(x, f=300.0):
    lo = sosfilt(butter(4, f, "lowpass", fs=SR, output="sos"), x); return lo, x - lo


def _widen(mono, f=1200.0, ms=9.0, rng=None):
    """stereo: under f centred, over f a Haas pair (left early, right ms later) at the same level"""
    hb = sosfilt(butter(2, f, "highpass", fs=SR, output="sos"), mono); lo = mono - hb; d = int(ms / 1000 * SR)
    r = np.concatenate([np.zeros(d), hb[:-d]]) if d else hb
    return np.stack([lo + hb, lo + r], 1)


def _rough(n, rng, rate=40.0):
    """a slow random wobble (about rate Hz), -1..1"""
    k = max(4, int(n / SR * rate) + 4); pts = rng.uniform(-1, 1, k); return np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)


def _dirt(x, rng, n, base, depth, rate):
    """a harder-driven copy of the beating low mids (150 to 700 Hz), its drive wandering (base +- depth, at about rate Hz)"""
    lm = sosfilt(butter(2, [150, 700], "bandpass", fs=SR, output="sos"), x)
    d = np.maximum(1.0, base + depth * _rough(n, rng, rate)); lm = lm / (np.abs(lm).max() + 1e-9)
    y = np.tanh(d * lm) / np.tanh(d); return sosfilt(butter(2, 2500, "lowpass", fs=SR, output="sos"), y)


def _breakup(n, rng, rate, depth):
    """random short dropouts: a level that falls toward 1 - depth in brief pits, about rate pits a second"""
    g = np.ones(n); k = int(n / SR * rate) + 1
    for c in rng.uniform(0, n, k).astype(int):
        w = int(rng.uniform(0.008, 0.025) * SR); a, b = max(0, c - w), min(n, c + w)
        dp = depth[a:b] if np.ndim(depth) else depth
        g[a:b] = np.minimum(g[a:b], 1 - dp * np.hanning(b - a))
    return g


def grind(f0, dur, vel, rng, tail=0.006):
    n = int((dur + tail) * SR); t = np.arange(n) / SR; u = np.clip(t / max(dur, 1e-3), 0, 1)
    f = f0 * (1 + 0.003 * _rough(n, rng, 6))
    src = F5.saw(f * 2 ** (12 / 1200)) + F5.saw(f * 2 ** (-12 / 1200)) + 0.35 * F5.saw(2 * f * 2 ** (5 / 1200)) + 0.6 * F5.square(f / 2)
    body, mids = _split(src, 280)
    drive = (2.5 + 9 * u ** 1.3) * (0.6 + 0.6 * vel)
    f1 = 420 + 330 * u ** 1.2; f2 = 850 + 500 * u ** 1.2
    v = 1.0 * _bp(mids, f1, 2.5) + 0.8 * _bp(mids, f2, 3.0) + 0.25 * mids
    tear = np.clip((u - 0.4) / 0.6, 0, 1)
    v = v * (1 + 0.45 * tear * _rough(n, rng, 55)) * (1 + 0.35 * tear * F5.square(f / 2))
    v = np.tanh(drive * v / (np.abs(v).max() + 1e-9)) / np.tanh(drive)
    nz = _bp(rng.standard_normal(n), 1800 + 900 * u, 1.2) * tear * 0.25
    lo = np.tanh(1.6 * body / (np.abs(body).max() + 1e-9))
    dirt = _dirt(src, rng, n, 6 + 6 * vel, 4.0, 9)  # rough low mids, drive wandering through the hold
    y = 0.75 * lo + (0.65 * v + 0.45 * dirt) * _breakup(n, rng, 7, 0.45 * (0.3 + 0.7 * u)) + nz
    return y * _env_gate(n, 0.003, tail)


def knock(f0, dur, vel, rng):
    """one hollow object struck: a hard front, the pitch dropping sharply (about a fifth over 12 ms) into a short, noisy hollow
    tail whose resonance differs knock to knock, and the ring killed (a 4 ms fade) before the next front: at most the written length
    plus 10%, never over 0.11 s"""
    L = min(dur * 1.1, 0.11); n = int(L * SR); t = np.arange(n) / SR
    f = f0 * 2 ** ((7.0 * np.exp(-t / 0.012)) / 12) * rng.uniform(0.97, 1.03)
    sq = F5.square(f); body = np.sin(2 * np.pi * np.cumsum(f) / SR)
    hz = rng.uniform(420, 1300); q = rng.uniform(3.0, 6.0)  # each knock its own hollow
    hol = _bp(sq, hz, q) + 0.5 * _bp(rng.standard_normal(n), hz * rng.uniform(1.4, 2.0), q)
    hol = hol / (np.abs(hol).max() + 1e-9)
    tau = rng.uniform(0.009, 0.018)  # a short hollow: down 15 to 20 dB by the next front even before the kill
    wood = _bp(rng.standard_normal(n), rng.uniform(1500, 2800), 2.5) * np.exp(-t / 0.003) * 3.5
    nz = _bp(rng.standard_normal(n), hz, 1.5) * np.exp(-t / (tau * 1.5)) * 0.5  # the noisy tail
    y = 0.4 * body * np.exp(-t / 0.01) + hol * np.exp(-t / tau) + nz  # the pitched body brief: no shared ring across a flurry
    d = 2.0 + 2 * rng.random(); y = 0.35 * np.tanh(d * y) / np.tanh(d) + wood / (np.abs(wood).max() + 1e-9)  # the front over the driven tail
    y = sosfilt(butter(2, rng.uniform(2200, 4200), "lowpass", fs=SR, output="sos"), y)
    k = int(0.004 * SR); y[-k:] *= np.linspace(1, 0, k) ** 2  # killed before the next front
    return 4.0 * y * np.minimum(1, t / 0.0008)  # mids a knock's level, less low end (the short hollow)


def shout(f0, dur, vel, rng):
    n = int((dur + 0.012) * SR); t = np.arange(n) / SR; u = np.clip(t / max(dur, 1e-3), 0, 1)
    s2 = np.clip((u - 0.4) / 0.25, 0, 1); s2 = s2 * s2 * (3 - 2 * s2)  # stage two arrives over a quarter of the note
    semis = -2.0 * np.exp(-t / 0.03) + 3.0 * s2
    f = f0 * 2 ** (semis / 12) * (1 + 0.006 * _rough(n, rng, 7))
    src = F5.saw(f * 2 ** (10 / 1200)) + F5.saw(f * 2 ** (-10 / 1200)) + 0.5 * F5.square(f)
    body, mids = _split(src, 300)
    f1 = 380 + 170 * np.clip(u / 0.4, 0, 1) + 300 * s2; f2 = 720 + 200 * np.clip(u / 0.4, 0, 1) + 1050 * s2; f3 = 2300 + 700 * s2
    v = _bp(mids, f1, 3.0) + (0.9 + 0.4 * s2) * _bp(mids, f2, 4.0) + (0.3 + 0.9 * s2) * _bp(mids, f3, 4.0)
    v = v * (1 + 0.3 * _rough(n, rng, 45))
    drive = (6 + 8 * s2) * (0.6 + 0.6 * vel); v = np.tanh(drive * v / (np.abs(v).max() + 1e-9)) / np.tanh(drive)
    lo = np.tanh(1.4 * body / (np.abs(body).max() + 1e-9))
    y = 0.55 * lo + 0.9 * v + 0.12 * s2 * _bp(rng.standard_normal(n), 2600, 1.5)
    return y * _env_gate(n, 0.004, 0.012)


def bark(f0, dur, vel, rng):
    """a short low bark, choked before it opens: about 0.3 s whatever the written length"""
    L = min(dur, 0.32); n = int((L + 0.01) * SR); t = np.arange(n) / SR; u = t / L
    op = np.sin(np.pi * np.clip(u / 0.9, 0, 1)) ** 0.8 * 0.55  # opens only about half way, then shuts
    f = f0 * 2 ** ((-1.5 * np.exp(-t / 0.02) + 0.8 * op) / 12) * (1 + 0.01 * _rough(n, rng, 30))
    src = F5.saw(f * 2 ** (8 / 1200)) + F5.saw(f * 2 ** (-8 / 1200)) + 0.6 * F5.square(f)
    body, mids = _split(src, 300)
    v = _bp(mids, 330 + 350 * op, 3.0) + 0.9 * _bp(mids, 650 + 700 * op, 4.0) + 0.3 * _bp(mids, 2200, 4.0) * op
    v = v * (1 + 0.5 * _rough(n, rng, 60)); d = 9 * (0.6 + 0.6 * vel); v = np.tanh(d * v / (np.abs(v).max() + 1e-9)) / np.tanh(d)
    y = 0.7 * np.tanh(1.6 * body / (np.abs(body).max() + 1e-9)) + 0.9 * v + 0.4 * _dirt(src, rng, n, 10, 4, 25)
    e = np.minimum(1, t / 0.006) * np.where(u > 0.75, np.clip((1 - u) / 0.25, 0, 1) ** 2, 1)  # choked shut
    return y * e


def _fry(n, rng, rate=55.0, jit=0.35):
    """a coarse, irregular pulse train (the "grr"): pulses about rate a second, periods jittered by +-jit, each a short noise burst
    of random strength; returns (signal, envelope 0..1 smoothed over 4 ms)"""
    x = np.zeros(n); e = np.zeros(n); c = 0.0; k = int(0.006 * SR); dk = np.exp(-np.arange(k) / (0.0018 * SR))
    while c < n:
        i = int(c); a = rng.uniform(0.4, 1.0); m = min(k, n - i)
        x[i:i + m] += a * dk[:m] * rng.standard_normal(m); e[i:i + m] = np.maximum(e[i:i + m], a * dk[:m])
        c += SR / rate * (1 + jit * rng.uniform(-1, 1))
    w = int(0.004 * SR); e = np.convolve(e, np.ones(w) / w, "same"); return x, e / (e.max() + 1e-9)


def yell(f0, dur, vel, rng):
    """"grr-YAI". A coarse, sucked-in scrape starts it with no pitched buzz (an irregular pulse train under grainy noise,
    swelling in fast, its band rising); the buzz comes up through the scrape, chopped by the same pulses at first, as the pitch scoops in;
    an open "a" (F1 750, F2 1250 Hz); then a second, narrower "i" replaces the steady end (F1 320, F2 2300, F3 3200 Hz, sharper peaks,
    a step up in pitch) while the upper resonance sweeps on up to about 3.9 kHz and breaks in and out. The vowel is filtered again after
    the drive so the "i" stays narrow. The whole voice tears over the last third and is cut on that torn edge (3 ms into a breakup
    pit, not faded)"""
    n = int(dur * SR); t = np.arange(n) / SR; u = np.clip(t / max(dur, 1e-3), 0, 1)
    ts = min(0.11, 0.2 * dur)  # the scrape alone, then the buzz comes up through it
    def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
    buzz = ss((t - 0.55 * ts) / max(0.1, 0.18 * dur))
    ai = ss((u - 0.52) / 0.15)  # "a" to "i", quickly: a second vowel, not a drift
    torn = np.clip((u - 0.62) / 0.3, 0, 1); up_t = np.clip((u - 0.55) / 0.3, 0, 1)
    semis = -5.0 * np.clip(1 - t / (ts + 0.08), 0, 1) ** 1.6 + 3.0 * buzz + 1.5 * ai
    f = f0 * 2 ** (semis / 12) * (1 + (0.005 + 0.012 * ai) * _rough(n, rng, 13))
    src = F5.saw(f * 2 ** (12 / 1200)) + F5.saw(f * 2 ** (-12 / 1200)) + 0.5 * F5.square(f) + 0.35 * ai * F5.square(f / 2)
    body, mids = _split(src, 300)
    F1 = 750 - 430 * ai; F2 = 1250 + 1050 * ai; F3 = 2600 + 600 * ai + 700 * np.clip((u - 0.72) / 0.28, 0, 1)
    Q1 = 3.0 + 2.0 * ai; Q2 = 4.0 + 4.0 * ai; Q3 = 4.0 + 5.0 * ai
    v = (1 - 0.55 * ai) * _bp(mids, F1, Q1) + (0.9 + 0.9 * ai) * _bp(mids, F2, Q2) + (0.3 + 2.2 * ai) * _bp(mids, F3, Q3)
    v = v * (1 + 0.45 * _rough(n, rng, 70))
    d = (7 + 9 * buzz) * (0.6 + 0.6 * vel); v = np.tanh(d * v / (np.abs(v).max() + 1e-9)) / np.tanh(d)
    # the vowel again after the drive (the drive alone flattens it into a horn buzz); the upper resonance on its own, breaking in and out
    lowv = (1 - 0.6 * ai) * _bp(v, F1, Q1) + (0.8 + 0.5 * ai) * _bp(v, F2, Q2) + (0.35 - 0.2 * ai) * v
    upv = (0.25 + 1.6 * ai) * _bp(v, F3, Q3) * _breakup(n, rng, 26, 0.95 * up_t)
    vox = lowv + upv; vox = vox / (np.abs(vox).max() + 1e-9)
    fry, fe = _fry(n, rng)
    chop = 1 - 0.65 * np.clip(1 - (t - ts) / 0.08, 0, 1) * (1 - fe)  # the buzz chopped by the scrape's pulses as it comes up
    gr = np.zeros(n); k = int(n / SR * 160)  # grainy noise over the pulses
    for c in rng.uniform(0, n, k).astype(int): gr[c] += rng.uniform(-1, 1)
    scr = sosfilt(butter(2, 250, "highpass", fs=SR, output="sos"), F5.sweep(fry + 0.5 * gr + 0.25 * rng.standard_normal(n), "bp", 700 + 1500 * np.clip(t / (ts + 0.1), 0, 1), 1.2))
    scr = scr / (np.abs(scr).max() + 1e-9) * np.clip(t / (0.6 * ts), 0, 1) ** 1.5 * np.clip(1 - (t - ts) / 0.12, 0, 1)  # sucked in fast
    voiced = ((0.5 - 0.25 * ai) * np.tanh(1.4 * body / (np.abs(body).max() + 1e-9)) + 0.95 * vox + 0.3 * _dirt(src, rng, n, 12, 5, 20)) * buzz * chop
    brk = _breakup(n, rng, 18, 0.85 * torn)  # the tear: the same gate shapes the sound and picks the cut
    y = (2.4 * voiced + 3.4 * scr) * brk  # level: a yell's (about 1 dB over the bark); the scrape about 6 dB under the vowel
    pits = np.nonzero((brk[1:] < 0.6) & (brk[:-1] >= 0.6))[0]; pits = pits[pits > int(0.86 * n)]
    end = int(pits[0]) + int(0.003 * SR) if len(pits) else n
    if end >= n:  # no pit late enough: tear it now, a pit at about 0.93 of the note
        c = int(rng.uniform(0.9, 0.95) * n); w = int(0.012 * SR); y[c:c + w] *= np.linspace(1, 0.15, len(y[c:c + w])); end = c + int(0.003 * SR)
    y = y[:end]; e = int(0.003 * SR); y[-e:] *= np.linspace(1, 0, e)
    return y * np.minimum(1, t[:len(y)] / 0.004)


def sub(f0, dur, vel, rng):
    n = int((dur + 0.008) * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * f0 * t) + 0.15 * np.sin(4 * np.pi * f0 * t)
    return np.tanh(1.3 * y) / np.tanh(1.3) * _env_gate(n, 0.002, 0.008)


def note(m, dur, vel, art, seed):
    rng = np.random.default_rng(seed); f0 = 440 * 2 ** ((m - 69) / 12); a = art if art in ARTS else "grind"
    if a == "hold": y = grind(f0, dur, vel, rng, tail=0.12)
    elif a == "grind": y = grind(f0, dur, vel, rng)
    elif a == "knock": y = knock(f0, dur, vel, rng)
    elif a == "shout": y = shout(f0, dur, vel, rng)
    elif a == "bark": y = bark(f0, dur, vel, rng)
    elif a == "yell": y = yell(f0, dur, vel, rng)
    else: y = 0.45 * sub(f0, dur, vel, rng)
    g = (0.35 + 0.65 * vel) ** 1.4
    if a == "sub": return np.stack([y, y], 1) * g
    return _widen(y * g, 1200.0, 9.0)


def render(notes, bpm):
    """notes [(midi, beat, beats, vel, shape, art)] -> stereo at SR"""
    spb = 60 / bpm; end = max((b + d) * spb for _, b, d, *_ in notes) + 0.5; out = np.zeros((int(end * SR), 2))
    for i, (m, b, d, vel, shape, art) in enumerate(notes):
        y = note(m, d * spb, vel, art, 7919 * i + m); a = int(b * spb * SR); out[a:a + len(y)] += y[:len(out) - a]
    return out
