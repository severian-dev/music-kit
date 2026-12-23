"""The electronic dance kit ("electro") and the effect hits, synthesized in numpy with a few CC0 recordings: play_theme4 plays
them as drum hits. Composer's sheet: docs/SPEC-DRUMS.md.
Kit `electro` (a section's "kit"): kick, snare, snare2, clap, rim, tok, lowtok, toklight, tokdbl, hat, pedalhat, openhat, halfhat,
shaker, crash, crash2, splash, tom1, tom2, tom3, floortom, lowfloortom. Its other hits (ride, ridebell, china, woodblock, cowbell, ...)
play the standard kit's. The new hits (snare2, the tok family, halfhat and every effect) play these sounds in any kit, so an orchestra
section can take an impact.
Effects: impact, clunk, crackle, scrape, riser1, riser2, riser4 (1, 2 and 4 bars of 4 beats, fitted to the tempo: written on the
first beat of the rise, they end exactly on the downbeat after), downlaser (one beat), noisetail (two bars), stutter (one beat of
32nd-note gated bursts), spindown (one bar); the metal family clank, rattle, slam, pull (a reverse pull, one beat, fitted like the
risers), rasp, plink.
How they play: each hit is a sound made per velocity (brighter when harder) in 4 round robins (other noise, a touch of pitch and level),
cycled hit by hit. Drum-machine voices are monophonic: a new kick cuts the last kick's tail (2 ms), so fast rolls stay tight; cymbals
and effects ring over each other. The open hat is choked by the closed and pedal hats. Level: 40 log10(vel / 0.8) dB, as play_theme3's
kit answers velocity. Processing is built into each sound (tight envelopes, a click on the kick, soft saturation per hit); no acoustic
punch treatment. The kit bus stage of the set (the main set's parallel compression and saturation) still runs over the whole kit.
Levels: each hit's RMS at vel 0.8, over 0.5 s for drums or its whole length for cymbals and effects, sits LEVEL_DB[hit] dB against
play_theme3's standard kick at vel 0.8 (its own calibration), the anchor the other kits' kicks are matched to. The calibration
("hit:electro:<hit>" in play_theme4's cal file) holds the gain to that anchor; LEVEL_DB is applied here, so retuning needs no new
calibration.
usage:  electro4.py audition <out dir>     one wav per hit (velocity ladder or the effect alone) and a 2-bar groove, at 129 bpm"""
import functools, os, sys, zlib
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly

SR = 48000; RR = 4
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------- building blocks ----------
def _rng(*key):
    return np.random.default_rng(zlib.crc32(repr(key).encode()))


def _t(sec):
    return np.arange(int(round(sec * SR))) / SR


def _f(kind, f, order=2):
    return butter(order, f, kind, fs=SR, output="sos")


def bp(x, lo, hi, order=2): return sosfilt(_f("bandpass", [lo, hi], order), x, axis=0)
def hp(x, f, order=2): return sosfilt(_f("highpass", f, order), x, axis=0)
def lp(x, f, order=2): return sosfilt(_f("lowpass", f, order), x, axis=0)


def norm(x):
    return x / (np.abs(x).max() + 1e-12)


def sat(x, d):
    """soft saturation of a signal normalised to peak 1"""
    return np.tanh(d * norm(x)) / np.tanh(d)


def osc(f, t=None):
    """phase (cycles) of a sweep f (Hz per sample)"""
    return np.cumsum(f) / SR


def sine(f): return np.sin(2 * np.pi * osc(f))


def ex(t, tau, t0=0.0):
    """exponential decay from t0 (zero before it)"""
    return np.where(t >= t0, np.exp(-np.maximum(t - t0, 0) / tau), 0.0)


def fade_out(t, a, b):
    """1 until a, smooth to 0 at b"""
    u = np.clip((t - a) / max(b - a, 1e-6), 0, 1); return 0.5 + 0.5 * np.cos(np.pi * u)


def metal(t, rng, mult=1.0):
    """six square waves at a TR-808's hat ratios, random phases (the metallic hat and cymbal core)"""
    fs = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0]) * mult
    return sum(np.sign(np.sin(2 * np.pi * (f * t + rng.random()))) for f in fs) / len(fs)


def rbj(kind, f, q):
    w = 2 * np.pi * min(f, SR * 0.45) / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    if kind == "lp": b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    elif kind == "hp": b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    else: b = [al, 0, -al]  # band-pass, peak gain 1
    a = [1 + al, -2 * c, 1 - al]; return np.array(b) / a[0], np.array(a) / a[0]


def sweep(x, kind, fc, q, block=64):
    """a resonant filter (1-D) whose cutoff follows fc (Hz per sample), coefficients updated every `block` samples, state carried"""
    from scipy.signal import lfilter
    y = np.zeros(len(x)); z = np.zeros(2)
    for i in range(0, len(x), block):
        b, a = rbj(kind, float(fc[min(i + block // 2, len(fc) - 1)]), q); y[i:i + block], z = lfilter(b, a, x[i:i + block], zi=z)
    return y


def saw2x(f):
    """a sawtooth following f, made at twice the rate and decimated (less aliasing)"""
    f2 = np.repeat(f, 2); ph = np.cumsum(f2) / (2 * SR); s = 2 * (ph % 1.0) - 1
    return resample_poly(s, 1, 2)[:len(f)]


def square2x(f):
    f2 = np.repeat(f, 2); ph = np.cumsum(f2) / (2 * SR); s = np.sign(np.sin(2 * np.pi * ph))
    return resample_poly(s, 1, 2)[:len(f)]


def st(l, r=None):
    """stereo from one or two channels"""
    r = l if r is None else r; n = max(len(l), len(r)); y = np.zeros((n, 2)); y[:len(l), 0] = l; y[:len(r), 1] = r; return y


# ---------- recorded surfaces ----------
# Short CC0 recordings already in packs/core (PACKS.md): Big Rusty Drums 1.100 (snare rimshot and side stick, stacked cymbals, hi-hat
# percussion) and VSCO 2 CE percussion (brake drum, ratchet, cymbal scrape). They give the second snare, the tok and the metal family
# real contact sounds; the synthesized resonators sit under them.
PACKS = os.path.join(os.environ.get("KIT_PACKS") or os.path.join(os.path.dirname(HERE), "packs"), "core")
BRD = "big-rusty-drums/Samples/"; VSCO = "vsco2ce/Percussion/"
SRC = {"rimtop": BRD + "snare_14/rimshot/top/*.flac", "rimbtm": BRD + "snare_14/rimshot/btm/*.flac",
       "stick": BRD + "snare_14/sidestick/top/*.flac", "rimclick": BRD + "snare_14/rc/top/*.flac",
       "hhperc": BRD + "hihat_14/perc/cl/*.flac", "stack": BRD + "stack_3_layer/mid/cl/*.flac", "stacked": BRD + "stack_3_layer/ed/cl/*.flac",
       "brake": VSCO + "BrakeDrum1_Hammer_v*_Sum.wav", "ratchet": VSCO + "Ratchet1-Crank_v*_Sum.wav", "scrape": VSCO + "susCymb1-scrape*_v1.wav",
       "tamb": VSCO + "Tamb1-Hit_v*_Sum.wav"}


@functools.lru_cache(maxsize=None)
def _files(name):
    """the source's files grouped by velocity layer (vlN or _vN in the name), softest first"""
    import glob, re
    groups = {}
    for f in sorted(glob.glob(os.path.join(PACKS, SRC[name]))):
        m = re.search(r"(?:vl|_v)(\d+)", os.path.basename(f)); groups.setdefault(int(m.group(1)) if m else 0, []).append(f)
    if not groups: raise FileNotFoundError(f"electro4: no samples for {name} under {PACKS}")
    return tuple(tuple(groups[k]) for k in sorted(groups))


@functools.lru_cache(maxsize=256)
def _load(f):
    """one recording at 48 kHz, stereo, peak 1, starting 1 ms before its onset"""
    import soundfile as sf
    x, sr = sf.read(f, always_2d=True); x = x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, 1)
    if sr != SR: x = resample_poly(x, 160, 147, axis=0) if sr == 44100 else resample_poly(x, SR, sr, axis=0)
    a = np.abs(x).max(1); i = max(0, int(np.argmax(a > 0.05 * a.max())) - SR // 1000)
    x = x[i:] / (a.max() + 1e-12); x.setflags(write=False); return x


def smp(name, rng, v, ratio=1.0, dur=None, tau=None, hold=0.0):
    """a recording of source `name`: the velocity layer nearest v (0..1), a random take, played at `ratio` speed (pitch), cut to `dur`
    s; with tau, decaying from `hold` s on (exp, tau s)"""
    g = _files(name); layer = g[min(len(g) - 1, int(round(max(0.0, min(1.0, v)) * (len(g) - 1))))]; x = _load(layer[int(rng.integers(len(layer)))])
    if ratio != 1.0:
        n = int(len(x) / ratio); idx = np.arange(n) * ratio; x = np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(2)], 1)
    if dur: x = x[:int(dur * SR)]
    x = np.array(x)
    if tau:
        tt = np.arange(len(x)) / SR; x *= np.where(tt < hold, 1.0, np.exp(-(tt - hold) / tau))[:, None]
    if len(x) > 96: x[-96:] *= np.linspace(1, 0, 96)[:, None]
    return x


def place(out, x, at, gain=1.0, pan=0.0):
    """add stereo x into out at `at` s, panned (-1 left .. 1 right, equal power around the centre)"""
    a = int(at * SR)
    if a >= len(out): return out
    n = min(len(x), len(out) - a); g = np.array([np.sqrt(1 - pan), np.sqrt(1 + pan)])
    out[a:a + n] += gain * x[:n] * g; return out


def scatter(dur, rng, n, t0, t1, sources, v=0.6, width=0.9, decay=0.4, ratio=(0.8, 1.3), tau=0.04):
    """small impacts thrown about: n hits between t0 and t1 s (bunched early), each from a random source, velocity, pitch and pan,
    softer as they go"""
    out = np.zeros((int(dur * SR), 2))
    for i in range(n):
        at = t0 + (t1 - t0) * rng.beta(1.0, 2.2); vv = v * (0.35 + 0.65 * rng.random()) * np.exp(-(at - t0) / max(decay, 1e-3))
        x = smp(sources[int(rng.integers(len(sources)))], rng, vv, rng.uniform(*ratio), dur=0.25, tau=tau, hold=0.004)
        place(out, x, at, vv, width * (2 * rng.random() - 1))
    return out


# ---------- the kit ----------
def kick(v, rng, bpm):
    """a compact low punch:
    the body falls from about 140 Hz to 80 Hz in 20 ms and settles at 55 Hz by 60 ms, held full to 160 ms, gone by 250 ms, saturated
    for weight and low-passed so its overtones don't sing the glide; on the attack a hard low-mid knock that doesn't glide (a 165 Hz
    thock held 12 ms and gone by about 40 ms, and a 150 Hz to 1.2 kHz noise knock) and a short click. The knock is kept low and
    shorter, the body driven harder and low-passed lower (more settled low punch)"""
    t = _t(0.27); j = 1 + 0.004 * rng.standard_normal()
    f = (54 + 16 * np.exp(-t / 0.045) + 100 * np.exp(-t / 0.012) + 120 * np.exp(-t / 0.0015)) * j
    body = sine(f) * fade_out(t, 0.16, 0.25)
    body = lp(np.tanh(2.3 * body) / np.tanh(2.3), 110, 2)
    n = rng.standard_normal(len(t)); b = (v / 0.8) ** 0.7
    thock = np.sin(2 * np.pi * 165 * j * t) * np.where(t < 0.012, 1.0, ex(t, 0.012, 0.012))
    knock = 0.6 * np.tanh(1.5 * thock) + 1.0 * norm(bp(n, 150, 1200)) * ex(t, 0.004)
    tick = norm(bp(n, 2000, 9000)) * ex(t, 0.003); click = norm(bp(n, 500, 2200)) * ex(t, 0.004)
    return st(norm(body) + b * (knock + 1.2 * tick + 2.0 * click))


def snare(v, rng, bpm):
    """the main snare, a layered "KSHACK": the centre hit (a 190 and 330 Hz body and a noise crack), three clap attacks of
    different grain staggered over 20 ms and spread left, right and centre, a clap tail at 1 to 4 kHz, then a bright, wide splash
    (each side its own noise, 4.5 to 16 kHz) swelling in 4 ms behind the hit and decaying over about 0.4 s"""
    t = _t(0.62); j = 1 + 0.006 * rng.standard_normal(); n1, n2, n3, n4 = (rng.standard_normal(len(t)) for _ in range(4))
    b = (v / 0.8) ** 0.8
    tone = 0.5 * sine(190 * j * (1 + 0.3 * np.exp(-t / 0.008))) * ex(t, 0.06) + 0.25 * sine(330 * j * (1 + 0.2 * np.exp(-t / 0.006))) * ex(t, 0.035)
    crack = norm(hp(n1, 3000)) * (0.5 * ex(t, 0.06) + 0.5 * ex(t, 0.010)) + 0.7 * norm(bp(n1, 400, 1200)) * ex(t, 0.015)
    core = sat(0.6 * tone + 1.0 * crack, 1.6)
    # clap attacks: (onset, band, decay, pan); the second and third land 6 to 9 ms after the one before
    tb = np.cumsum([0.0, 0.006 + 0.003 * rng.random(), 0.007 + 0.003 * rng.random()]) + 0.001
    claps = [(tb[0], (900, 2600), 0.0040, 0.0), (tb[1], (1500, 5200), 0.0030, -0.55), (tb[2], (700, 2200), 0.0050, 0.55)]
    L = np.zeros(len(t)); R = np.zeros(len(t))
    for (t0, (lo, hi), d, pan), nn in zip(claps, (n2, n3, n4)):
        c = sat(norm(bp(nn, lo, hi)) * ex(t, d, t0), 1.3 + 0.8 * rng.random()) * (0.8 + 0.2 * rng.random())
        L += 1.5 * c * np.sqrt(1 - pan); R += 1.5 * c * np.sqrt(1 + pan)
    tail = norm(bp(n2 + n3, 1000, 4200)) * ex(t, 0.075, tb[2] + 0.004) * 0.8
    sp = []
    for k in range(2):
        nn = rng.standard_normal(len(t))
        sp.append((norm(hp(nn, 4500, 4)) * 1.0 + 0.3 * norm(bp(nn, 9000, 15000))) * (0.65 * ex(t, 0.12) + 0.35 * ex(t, 0.30)) * np.clip((t - 0.003) / 0.004, 0, 1))
    end = fade_out(t, 0.45, 0.62); cl = []
    for k in range(2):  # a broad, short clap texture opening behind the transient (12 to 45 ms), each side its own
        nn = rng.standard_normal(len(t)); g = sum((0.6 + 0.4 * rng.random()) * ex(t, 0.004, t0) for t0 in 0.012 + 0.02 * np.sort(rng.random(4)))
        cl.append(norm(bp(nn, 600, 5000)) * (g + 0.5 * ex(t, 0.022, 0.014)) * 0.7)
    return st((core + L + tail + cl[0] + 1.2 * b * sp[0]) * end, (core + R + tail + cl[1] + 1.2 * b * sp[1]) * end)


def snare2(v, rng, bpm):
    """the second snare, one violent, papery "PTSSHH": a rough, broad snare crack through the middle (a recorded rimshot,
    snare-wire and top heads together, driven, cut to about 70 ms), a low, damped shell (180 Hz, 15 ms) inside it, and a bright noise
    burst that rises with the crack (2 ms), irregular and wide in its first 40 ms, decaying over about 0.35 s"""
    t = _t(0.50); j = 1 + 0.006 * rng.standard_normal(); b = (v / 0.8) ** 0.6; vv = 0.55 + 0.45 * min(1.0, v)
    top = smp("rimtop", rng, vv, 0.94 + 0.06 * rng.random(), dur=0.5, tau=0.030, hold=0.012)
    btm = smp("rimbtm", rng, vv, 0.94 + 0.06 * rng.random(), dur=0.5, tau=0.045, hold=0.010)
    crack = np.zeros((len(t), 2)); place(crack, 0.75 * top / (np.abs(top).max() + 1e-9), 0); place(crack, 1.0 * btm / (np.abs(btm).max() + 1e-9), 0)
    crack = hp(np.tanh(2.2 * crack / (np.abs(crack).max() + 1e-9)) / np.tanh(2.2), 420, 4)
    shell = 0.07 * sine(180 * j * (1 + 0.3 * np.exp(-t / 0.004))) * ex(t, 0.015)
    rise = np.clip(t / 0.002, 0, 1); rough = 1 + 0.6 * np.clip(1 - t / 0.04, 0, 1) * lp(rng.standard_normal(len(t)), 300, 2) / 0.05; out = []
    for k in range(2):
        nn = rng.standard_normal(len(t))
        burst = (norm(bp(nn, 1800, 12000)) + 0.45 * norm(bp(nn, 700, 1800))) * rise * np.clip(rough, 0, 2.5) * (0.55 * ex(t, 0.06) + 0.45 * ex(t, 0.17))
        out.append((crack[:, k] + shell + 1.3 * b * burst) * fade_out(t, 0.38, 0.50))
    return st(*out)


def clap(v, rng, bpm):
    """four hand-clap bursts 8 to 10 ms apart, a 130 ms tail, band 850 Hz to 3.5 kHz with a little air"""
    t = _t(0.40); n = rng.standard_normal(len(t)); n2 = rng.standard_normal(len(t))
    tb = np.cumsum([0.0] + list(0.008 + 0.003 * rng.random(3)))
    e = sum(ex(t, 0.003, x) * (0.8 + 0.2 * rng.random()) for x in tb) + 0.55 * ex(t, 0.13, tb[-1] + 0.006)
    x = norm(bp(n, 850, 3500)) * e + 0.25 * (v / 0.8) * norm(hp(n2, 5000)) * e
    return st(sat(x * fade_out(t, 0.30, 0.40), 1.4))


def rim(v, rng, bpm):
    """a drum-machine rimshot: 480 Hz and 1.69 kHz rings, 10 and 6 ms, over a click"""
    t = _t(0.08); n = rng.standard_normal(len(t)); j = 1 + 0.004 * rng.standard_normal()
    x = 0.6 * sine(np.full(len(t), 480 * j)) * ex(t, 0.010) + sine(np.full(len(t), 1690 * j)) * ex(t, 0.006) + 0.6 * norm(bp(n, 2000, 8000)) * ex(t, 0.0015)
    return st(sat(x, 2.0))


def _strike(t, rng, f0, v, light=False):
    """one tok strike (an object struck, not a note): a short, irregular stick and rim attack (a recorded side stick, or a
    rim click for the light one, pitched with f0, cut to about 25 ms), a little metallic chatter behind it (two or three hi-hat and
    tambourine ticks 4 to 30 ms later), a short hollow cavity and a damped, quiet pitched resonator (modes 1, 1.55, 2.42) under them"""
    j = 1 + 0.008 * rng.standard_normal(); b = (v / 0.8) ** 0.6; r = f0 / 640 * j; out = np.zeros((len(t), 2))
    stick = smp("rimclick" if light else "stick", rng, min(1.0, 0.35 + 0.6 * v) * (0.7 if light else 1.0), r, dur=0.12, tau=0.010, hold=0.006)
    place(out, stick / (np.abs(stick).max() + 1e-9), 0, (0.6 if light else 1.0) * b)
    for _ in range(int(rng.integers(2, 4)) - (1 if light else 0)):
        tick = smp(["hhperc", "tamb"][int(rng.integers(2))], rng, 0.3 + 0.4 * rng.random(), 0.9 + 0.5 * rng.random(), dur=0.06, tau=0.008, hold=0.001)
        place(out, hp(tick, 2500) / (np.abs(tick).max() + 1e-9), 0.004 + 0.026 * rng.random(), (0.12 + 0.12 * rng.random()) * b, 0.6 * (2 * rng.random() - 1))
    fd = 1 + 0.06 * np.exp(-t / 0.008)
    res = sum(a * sine(f0 * j * rr * fd) * ex(t, d) for rr, a, d in [(1.0, 0.55, 0.012), (1.55, 0.30, 0.008), (2.42, 0.20, 0.005)])
    cav = norm(sweep(rng.standard_normal(len(t)), "bp", np.full(len(t), 0.78 * f0 * j), 2.5)) * ex(t, 0.014)
    under = 0.22 * norm(res) + 0.6 * cav
    return out + under[:, None]


def _tok(f0, v, rng, kind=""):
    """hollow, dirty "ka-tok" percussion: see _strike; kind "light" is a lighter strike, "dbl" two strikes on the same object 18 to 26
    ms apart, each its own take, the second softer and a touch off in pitch"""
    t = _t(0.16); x = _strike(t, rng, f0, v, kind == "light")
    if kind == "dbl":
        d = int(SR * (0.018 + 0.008 * rng.random())); x2 = _strike(t, rng, f0 * (1 + 0.015 * rng.standard_normal()), v * 0.8)
        x[d:] += (0.6 + 0.15 * rng.random()) * x2[:len(t) - d]
    x = x * fade_out(t, 0.11, 0.16)[:, None]
    return np.tanh((1.4 if kind == "light" else 1.8) * x / (np.abs(x).max() + 1e-12)) / np.tanh(1.8)


def tok(v, rng, bpm): return _tok(640, v, rng)
def lowtok(v, rng, bpm): return _tok(430, v, rng)
def toklight(v, rng, bpm): return _tok(640, v, rng, "light")
def tokdbl(v, rng, bpm): return _tok(640, v, rng, "dbl")


HAT_MODES = [3420, 4870, 6310, 7930, 9580, 11840, 13150]  # inharmonic ring of a small cymbal (Hz)


def _ring(t, rng, scale=1.0, tau=0.012):
    """the metallic edge: seven inharmonic modes, detuned per hit, the higher ones shorter"""
    return sum((0.6 + 0.4 * rng.random()) * np.sin(2 * np.pi * (f * scale * (1 + 0.015 * rng.standard_normal()) * t + rng.random()))
               * ex(t, tau * (5000 / f) ** 0.5) for f in HAT_MODES) / 3


def _shiver(n, rng, rate=110):
    """a shivering amplitude: smoothed random flutter around 1"""
    w = lp(rng.standard_normal(n), rate, 2); return 1 + 0.45 * w / (np.abs(w).max() + 1e-12)


def _hat(v, rng, dur, tau, lo=7000, hi=13000, noise=0.5, ring=0.6):
    """a hat: the 808-style metal core and noise, a short inharmonic metallic tick on the attack, a shivering noise layer;
    its decay varies hit to hit (75% to 130%) so repeats don't sound stamped"""
    t = _t(dur); n = rng.standard_normal(len(t)); b = (v / 0.8) ** 0.5; tau = tau * (0.75 + 0.55 * rng.random())
    x = norm(bp(metal(t, rng, 1.0 + 0.02 * rng.random()), lo, hi)) + noise * b * norm(hp(n, 9000)) * _shiver(len(t), rng)
    tick = ring * b * norm(_ring(t, rng, 1.0 + 0.03 * rng.random())) * np.clip(t / 0.0003, 0, 1)
    return (x * ex(t, tau) * np.clip(t / 0.0004, 0, 1) + tick) * fade_out(t, dur * 0.7, dur)


def hat(v, rng, bpm): return st(_hat(v, rng, 0.07, 0.016))
def pedalhat(v, rng, bpm): return st(0.7 * _hat(v, rng, 0.05, 0.010, 6000, 10000, 0.3, 0.4))


def _close(t, rng, at):
    """how an open hat ends: rings out, or the hat closes at `at` s (a 12 ms close and a soft chick)"""
    if at is None: return np.ones(len(t)), 0
    g = np.clip(1 - (t - at) / 0.012, 0, 1); chick = norm(bp(rng.standard_normal(len(t)), 5000, 11000)) * ex(t, 0.004, at) * 0.35
    return g, chick


def openhat(v, rng, bpm):
    """short open hat (about 0.3 s), a little wider than the closed one, with a shivering sizzle; it ends one of three ways, hit to
    hit: rings out, or closes (a soft chick) at about 0.18 or 0.26 s"""
    a = _hat(v, rng, 0.34, 0.10, ring=0.5); b = _hat(v, _rng("openhat-r", rng.random()), 0.34, 0.10, ring=0.3)
    t = _t(0.34); g, chick = _close(t, rng, [None, 0.18, 0.26][int(rng.integers(3))])
    return st((0.85 * a + 0.3 * b) * g + chick, (0.85 * a - 0.3 * b) * g + chick)


def halfhat(v, rng, bpm):
    """a half-open hat: a sizzle about 0.15 s long, closing with a chick"""
    t = _t(0.17); a = _hat(v, rng, 0.17, 0.05, 6500, 12500, 0.7, 0.5); b = _hat(v, _rng("halfhat-r", rng.random()), 0.17, 0.05, ring=0.3)
    g, chick = _close(t, rng, 0.10 + 0.04 * rng.random())
    return st((0.85 * a + 0.25 * b) * g + chick, (0.85 * a - 0.25 * b) * g + chick)


def shaker(v, rng, bpm):
    """a shaker stroke: 20 to 35 tiny particles (each a 0.2 to 1 ms click through its own band between 3 and 13 kHz, loud and
    soft unevenly), bunched at the start of the stroke and thinning out over 70 ms, each particle placed at random across a wide
    stereo field so the layer sits apart from the centred hats"""
    t = _t(0.10); out = np.zeros((len(t), 2)); k = int(rng.integers(20, 36)); b = (v / 0.8) ** 0.5
    for i in range(k):
        t0 = 0.07 * rng.beta(1.2, 3.0); w = int(SR * (0.0002 + 0.0008 * rng.random())); a0 = int(t0 * SR)
        if a0 + w * 4 >= len(t): continue
        lo = 3000 + 7000 * rng.random(); g = min(1.0, 0.25 * (rng.pareto(2.5) + 1)) * (1 - 0.5 * t0 / 0.07)
        grain = bp(rng.standard_normal(w * 4), lo, min(lo * 1.6, 15000)) * np.exp(-np.arange(w * 4) / w)
        pan = (0.4 + 0.5 * rng.random()) * rng.choice([-1, 1]); out[a0:a0 + w * 4, 0] += g * grain * np.sqrt(1 - pan); out[a0:a0 + w * 4, 1] += g * grain * np.sqrt(1 + pan)
    out = out / (np.abs(out).max() + 1e-12) * (0.6 + 0.4 * b)
    return out * fade_out(t, 0.08, 0.10)[:, None]


def partials(t, rng, lo, hi, k=40, tau=1.0, ch=2):
    """an inharmonic metal shimmer: k sine partials spread (log) between lo and hi Hz, the higher ones softer and shorter, each side
    detuned a little (beating, width); returns one array per side"""
    fs = np.exp(rng.uniform(np.log(lo), np.log(hi), k)); amps = (lo / fs) ** 0.35 * (0.5 + 0.5 * rng.random(k)); ph = rng.random((k, ch))
    taus = tau * (lo / fs) ** 0.4 * (0.6 + 0.6 * rng.random(k)); out = []
    for c in range(ch):
        y = np.zeros(len(t))
        for f, a, d, p0 in zip(fs, amps, taus, ph[:, c]): y += a * np.sin(2 * np.pi * (f * (1 + 0.0015 * (c - 0.5)) * t + p0)) * np.exp(-t / d)
        out.append(norm(y))
    return out


def _cym(v, rng, dur, tau, cut, mult, att=0.001):
    """noise and a metallic core over `cut` Hz, two channels partly independent (width), and an inharmonic shimmer of 40
    partials over it, so it shatters rather than hisses"""
    t = _t(dur); b = (v / 0.8) ** 0.5; core = metal(t, rng, mult)
    ch = []
    for k in range(2):
        n = rng.standard_normal(len(t))
        x = norm(hp(n, cut, 4)) * (0.7 + 0.3 * b) + 0.6 * norm(hp(core + 0.3 * metal(t, rng, mult * 1.41), cut + 1000, 4))
        ch.append(x)
    sh = partials(t, rng, cut * 0.9, 14000, 40, tau * 1.1)
    com = (ch[0] + ch[1]) / 2; e = (0.8 * ex(t, tau) + 0.2 * ex(t, 0.08)) * np.clip(t / att, 0, 1) * fade_out(t, dur * 0.75, dur)
    ef = np.clip(t / att, 0, 1) * fade_out(t, dur * 0.75, dur)
    return st((0.7 * com + 0.3 * ch[0]) * e + 0.45 * sh[0] * ef, (0.7 * com + 0.3 * ch[1]) * e + 0.45 * sh[1] * ef)


def crash(v, rng, bpm): return _cym(v, rng, 2.6, 0.75, 3000, 1.7)
def splash(v, rng, bpm): return _cym(v, rng, 1.2, 0.28, 4500, 2.1)
def crash2(v, rng, bpm): return _cym(v, rng, 3.6, 1.25, 2200, 1.45, att=0.025)  # a wash: softer attack, longer


def _tom(f0, v, rng):
    """an electronic tom: sine with a 60% pitch drop over 20 ms, a click"""
    t = _t(0.55); j = 1 + 0.006 * rng.standard_normal(); dec = 0.18 * (150 / f0) ** 0.5
    x = sine(f0 * j * (1 + 0.6 * np.exp(-t / 0.02))) * ex(t, dec) + 0.3 * (v / 0.8) ** 0.6 * norm(bp(rng.standard_normal(len(t)), 1000, 5000)) * ex(t, 0.003)
    return st(sat(x * fade_out(t, 0.40, 0.55), 1.5))


TOMS = {"tom1": 220, "tom2": 170, "tom3": 135, "floortom": 105, "lowfloortom": 85}


# ---------- effects ----------
def impact(v, rng, bpm):
    """the landing hit for a downbeat (separate materials, not one wash; metal debris and a recorded trashy crash in the wash): a short, hard low impact (68 Hz falling to 36 Hz,
    about 0.3 s, driven), a mechanical attack (a 25 ms metal clank of inharmonic modes, a crack and a 0.3 to 1.5 kHz slam), an
    inharmonic cymbal layer (60 partials, 1.8 to 14 kHz, ringing about 1.5 s) and the noise tail under them"""
    t = _t(2.8); out = []
    sub = sat(sine(36 + 32 * np.exp(-t / 0.05) + 90 * np.exp(-t / 0.004)) * ex(t, 0.16) * fade_out(t, 0.25, 0.40), 2.5)
    sh = partials(t, rng, 1800, 14000, 60, 0.9)
    for k in range(2):
        n = rng.standard_normal(len(t))
        body = norm(lp(hp(n, 60), 5000)) * ex(t, 0.18)
        clank = sum(np.sin(2 * np.pi * f * (1 + 0.003 * k) * t + rng.random() * 6.28) * ex(t, d)
                    for f, d in [(1270, 0.030), (1912, 0.022), (2655, 0.018), (3310, 0.014), (4480, 0.010)])
        crack = norm(hp(rng.standard_normal(len(t)), 2000)) * ex(t, 0.006)
        slam = norm(bp(rng.standard_normal(len(t)), 300, 1500)) * ex(t, 0.012)
        mech = sat(0.8 * norm(clank) + 0.7 * crack + 0.8 * slam, 2.0)
        cym = sh[k] * (0.75 * ex(t, 0.9) + 0.25 * ex(t, 0.12)) * np.clip(t / 0.002, 0, 1)
        out.append((1.1 * sub + mech + 0.30 * body + 0.35 * cym) * fade_out(t, 2.2, 2.8))
    # irregular metal debris and a recorded stacked-cymbal crash blended into the wash
    deb = scatter(2.8, rng, 14, 0.02, 0.7, ["brake", "hhperc", "stacked", "tamb"], v=0.7, decay=0.35, tau=0.05)
    trash = smp("stack", rng, 0.9, 0.92, dur=1.2, tau=0.35, hold=0.05)
    y = st(*out); place(y, 0.45 * deb / (np.abs(deb).max() + 1e-9), 0); place(y, 0.40 * trash, 0.002)
    return y


def clunk(v, rng, bpm):
    """a short metal clunk: four modes (310 Hz to 2 kHz), a low thump, a dull noise knock"""
    t = _t(0.35); n = rng.standard_normal(len(t))
    x = sum(a * sine(np.full(len(t), f)) * ex(t, d) for f, a, d in [(310, 1.0, 0.08), (745, 0.7, 0.06), (1180, 0.5, 0.04), (1960, 0.3, 0.03)])
    x = norm(x) + 0.8 * sine(np.full(len(t), 90.0)) * ex(t, 0.05) + 0.6 * norm(lp(n, 3000)) * ex(t, 0.010)
    return st(sat(x * fade_out(t, 0.25, 0.35), 2.5))


def crackle(v, rng, bpm):
    """1.6 s of static: electrical crackles (sparse clicks, many then fewer, loud and soft) and a few fat arcing pops over a flickering
    hiss, each side its own"""
    t = _t(1.6); out = []
    for k in range(2):
        x = np.zeros(len(t)); rate = 90 * np.exp(-t / 0.6) + 10
        ev = np.nonzero(rng.random(len(t)) < rate / SR)[0]
        for i in ev:
            w = int(SR * (0.0002 + 0.0006 * rng.random())); a = min(1.0, 0.15 * (rng.pareto(2.0) + 1))
            x[i:i + w] += a * rng.standard_normal(len(x[i:i + w])) * np.exp(-np.arange(len(x[i:i + w])) / max(1, w / 3))
        flick = np.repeat(rng.random(len(t) // 2400 + 1), 2400)[:len(t)]
        hiss = 0.05 * norm(bp(rng.standard_normal(len(t)), 1500, 9000)) * flick * ex(t, 0.8)
        pops = np.zeros(len(t))
        for _ in range(int(rng.integers(3, 7))):  # a few fat arcing pops among the clicks
            a0 = int(SR * 1.2 * rng.beta(1.0, 2.0)); w = int(SR * (0.003 + 0.006 * rng.random())); seg = pops[a0:a0 + w]
            pops[a0:a0 + w] += (0.5 + 0.5 * rng.random()) * rng.standard_normal(len(seg)) * np.exp(-np.arange(len(seg)) / (w / 4))
        out.append((hp(x, 1000) + 0.8 * bp(pops, 300, 6000) + hiss) * fade_out(t, 1.3, 1.6))
    return st(*out)


def scrape(v, rng, bpm):
    """0.8 s of metal scraped: noise with friction jitter through five resonances (1.1 to 5.2 kHz) gliding up 12%"""
    t = _t(0.8); u = t / t[-1]; out = []
    fr = np.abs(lp(rng.standard_normal(len(t)), 60, 2)); fr = fr / (fr.max() + 1e-12)
    for k in range(2):
        e = rng.standard_normal(len(t)) * (0.3 + fr); y = np.zeros(len(t))
        for f, a in [(1130, 1.0), (1787, 0.8), (2590, 0.7), (3710, 0.5), (5200, 0.35)]:
            y += a * norm(sweep(e, "bp", f * (1 + 0.12 * u) * (1 + 0.004 * k), 25.0))
        env = np.clip(t / 0.04, 0, 1) * fade_out(t, 0.6, 0.8)
        out.append((norm(y) + 0.15 * norm(hp(e, 6000))) * env)
    return st(*out)


def _len(beats, bpm):
    return beats * 60 / bpm


def riser(bars):
    def f(v, rng, bpm):
        """a pitched riser: two detuned saws from 110 Hz up 4.5 octaves, the climb speeding up hard in the last tenth, with
        a pulse speeding from 3 to 48 Hz; a noise sweep (resonant low-pass 300 Hz to 11 kHz) rising under it; over the last beat a
        reverse suction (air drawn in: bright noise swelling steeply, its band closing down from 9 to 2.5 kHz); level from -30 dB to
        full; everything stops dead at the end of its bars (1 ms), so the downbeat after it lands clean"""
        L = _len(4 * bars, bpm); t = _t(L); u = t / L; out = []
        fpitch = 110 * 2 ** (3.3 * u ** 2.0 + 1.2 * u ** 12); rate = 3 + 29 * u ** 2 + 16 * u ** 12
        trem = 0.65 + 0.35 * np.sin(2 * np.pi * np.cumsum(rate) / SR)
        lvl = 10 ** ((-30 + 30 * u ** 1.6) / 20); end = np.clip((L - t) / 0.001, 0, 1)
        sb = _len(1, bpm); w = np.clip((t - (L - sb)) / sb, 0, 1)
        for k, det in enumerate((-7, 7)):
            s = saw2x(fpitch * 2 ** (det / 1200)); s = lp(s, 9000)
            nz = sweep(rng.standard_normal(len(t)), "lp", 300 * (11000 / 300) ** (u ** 1.3), 2.0)
            suck = sweep(rng.standard_normal(len(t)), "bp", 9000 * (2500 / 9000) ** w, 1.5) * w ** 4
            out.append((0.55 * norm(s) * trem + 0.7 * norm(hp(nz, 200))) * lvl * end + 0.6 * norm(suck) * end)
        return st(*out)
    return f


def downlaser(v, rng, bpm):
    """a descending resonant laser over one beat: square and saw from 2.6 kHz falling to 70 Hz (fast, then slower) through a
    resonant low-pass tracking at 2.5 times the pitch"""
    L = _len(1, bpm); t = _t(L); u = t / L; out = []
    fp = 2600 * (70 / 2600) ** (u ** 0.6)
    for det in (-10, 10):
        f = fp * 2 ** (det / 1200); x = 0.6 * square2x(f) + 0.4 * saw2x(f)
        y = sweep(x, "lp", np.minimum(2.5 * f, 16000), 8.0)
        out.append(norm(y) * np.clip(t / 0.002, 0, 1) * (1 - u) ** 0.5)
    return st(*out)


def noisetail(v, rng, bpm):
    """two bars of rising noise: a resonant band sweeping 400 Hz to 13 kHz, the level climbing, faded over the last eighth"""
    L = _len(8, bpm); t = _t(L); u = t / L; out = []
    for k in range(2):
        y = sweep(rng.standard_normal(len(t)), "bp", 400 * (13000 / 400) ** u, 3.0)
        out.append(norm(hp(y, 150)) * 10 ** ((-20 + 20 * u ** 1.2) / 20) * np.clip((1 - u) / 0.125, 0, 1) ** 1.5)
    return st(*out)


def stutter(v, rng, bpm):
    """one beat cut into eight 32nd-note slices, each a bit-crushed square chord or noise on a new pitch, gated open about half
    the slice: a digital playback stutter"""
    L = _len(1, bpm); n = int(round(L * SR)); sl = n // 8; y = np.zeros((n, 2))
    for i in range(8):
        tt = np.arange(sl) / SR; f = rng.choice([440, 587, 660, 880, 1175, 1320])
        s = 0.6 * np.sign(np.sin(2 * np.pi * f * tt)) + 0.6 * np.sign(np.sin(2 * np.pi * f * 1.5 * tt)) + 0.4 * rng.standard_normal(sl)
        s = np.repeat(s[::6], 6)[:sl]; s = np.round(s * 7) / 7  # sample and hold (8 kHz) and 4-bit steps
        g = np.zeros(sl); op = int(sl * (0.45 + 0.2 * rng.random())); a = min(48, op // 2)
        g[:op] = 1; g[:a] = np.linspace(0, 1, a); g[op - a:op] = np.linspace(1, 0, a)
        pnl = 0.5 + 0.3 * (rng.random() - 0.5); seg = s * g * (0.7 + 0.3 * rng.random())
        y[i * sl:(i + 1) * sl, 0] = seg * np.sqrt(2 * (1 - pnl)); y[i * sl:(i + 1) * sl, 1] = seg * np.sqrt(2 * pnl)
    return y / (np.abs(y).max() + 1e-12)


# ---------- the metal and mechanical family ----------
def _modes(t, rng, fs, taus, k=0):
    """a struck metal object: sine modes (Hz, decay s), each detuned a little per hit and side"""
    return norm(sum((0.5 + 0.5 * rng.random()) * np.sin(2 * np.pi * (f * (1 + 0.01 * rng.standard_normal() + 0.002 * k) * t + rng.random()))
                    * ex(t, d) for f, d in zip(fs, taus)))


def plink(v, rng, bpm):
    """an electronic percussion sound: a pitched metal "tchk" (modes 0.9 to 4 kHz), a 120 Hz thunk, and a
    smaller click 30 to 50 ms later; 0.3 s"""
    t = _t(0.30); out = []; d = 0.030 + 0.020 * rng.random()
    for k in range(2):
        m = _modes(t, rng, [930, 1470, 2240, 3050, 3980], [0.040, 0.030, 0.022, 0.016, 0.012], k)
        thunk = sine(np.full(len(t), 120.0)) * ex(t, 0.020); cr = norm(bp(rng.standard_normal(len(t)), 1500, 7000)) * ex(t, 0.003)
        x = 0.8 * m + 0.7 * thunk + 0.8 * cr
        x2 = np.zeros(len(t)); a = int(d * SR); x2[a:] = (0.4 * m[:len(t) - a] * ex(t[:len(t) - a], 0.012) + 0.4 * cr[:len(t) - a])
        out.append(sat((x + x2) * fade_out(t, 0.22, 0.30), 2.2))
    return st(*out)


def clank(v, rng, bpm):
    """a mechanical clank, parts colliding: a first metal-on-metal collision (a recorded brake drum struck with a hammer,
    damped, with a hi-hat edge for the contact), two or three smaller impacts settling over the next 100 ms, a low thunk, and the
    plink's resonators faint underneath; 0.35 s"""
    t = _t(0.35); out = np.zeros((len(t), 2)); vv = min(1.0, 0.4 + 0.6 * v)
    hit = smp("brake", rng, vv, 0.85 + 0.3 * rng.random(), dur=0.35, tau=0.05, hold=0.008); place(out, hit, 0, 1.0)
    edge = smp("hhperc", rng, vv, 0.8 + 0.3 * rng.random(), dur=0.1, tau=0.010); place(out, edge, 0.0005, 0.5)
    place(out, scatter(0.35, rng, int(rng.integers(2, 4)), 0.015, 0.11, ["brake", "hhperc", "tamb"], v=0.5, decay=0.08, ratio=(1.0, 1.6), tau=0.02), 0, 0.6)
    thunk = sine(np.full(len(t), 110.0)) * ex(t, 0.022); out += 0.5 * thunk[:, None]
    pl = plink(v, rng, bpm); out[:len(pl)] += 0.15 * pl[:len(t)]
    return np.tanh(1.6 * out / (np.abs(out).max() + 1e-12)) * fade_out(t, 0.27, 0.35)[:, None]


def rattle(v, rng, bpm):
    """a rattling cluster: six to ten small collisions (recorded brake drum, hi-hat, stacked cymbal and ratchet) with
    uneven spacing (8 to 60 ms), velocity, pitch and place, the first two hardest, settling out; 0.5 s"""
    t = _t(0.50); out = np.zeros((len(t), 2)); at = 0.0; n = int(rng.integers(6, 11))
    for i in range(n):
        g = (1.0 if i < 2 else 0.75 ** (i - 1)) * (0.6 + 0.4 * rng.random())
        src = ["brake", "hhperc", "stacked", "ratchet"][int(rng.integers(4))]
        x = smp(src, rng, min(1.0, 0.3 + 0.7 * g), 0.75 + 0.6 * rng.random(), dur=0.2, tau=0.018 + 0.03 * rng.random(), hold=0.003)
        place(out, x / (np.abs(x).max() + 1e-9), at, g, 0.8 * (2 * rng.random() - 1))
        at += 0.008 + 0.052 * rng.random() ** 1.5
        if at > 0.42: break
    return np.tanh(1.4 * out / (np.abs(out).max() + 1e-12)) * fade_out(t, 0.40, 0.50)[:, None]


def slam(v, rng, bpm):
    """a small metal impact, a hatch slammed: a short, trashy first crash (a recorded stacked cymbal choked in about 60 ms,
    a brake drum hit, a 90 to 55 Hz thump), then debris scattering wide over 0.7 s, the plate modes faint underneath; 0.9 s"""
    t = _t(0.90); out = np.zeros((len(t), 2)); vv = min(1.0, 0.5 + 0.5 * v)
    crash = smp("stack", rng, vv, 0.85 + 0.2 * rng.random(), dur=0.3, tau=0.035, hold=0.02); place(out, crash, 0, 1.0)
    place(out, smp("brake", rng, vv, 0.8 + 0.25 * rng.random(), dur=0.3, tau=0.04, hold=0.01), 0.001, 0.7)
    thump = sine(55 + 35 * np.exp(-t / 0.02)) * ex(t, 0.07); out += 0.8 * thump[:, None]
    deb = scatter(0.9, rng, 18, 0.03, 0.75, ["hhperc", "brake", "tamb", "ratchet", "stacked"], v=0.6, width=1.0, decay=0.25, ratio=(0.9, 1.7), tau=0.025)
    out += 0.55 * deb / (np.abs(deb).max() + 1e-9)
    m = np.stack([_modes(t, rng, [252, 418, 633, 917, 1340, 1610, 2210], [0.30, 0.25, 0.2, 0.16, 0.12, 0.1, 0.08], k) for k in range(2)], 1)
    out += 0.10 * m
    return np.tanh(1.5 * out / (np.abs(out).max() + 1e-12)) * fade_out(t, 0.7, 0.9)[:, None]


def pull(v, rng, bpm):
    """a reverse pull over one beat: a metal hit with its ring and noise, played backwards, so it swells into the beat after and stops
    dead there (written on the beat before the landing)"""
    L = _len(1, bpm); t = _t(L); out = []
    for k in range(2):
        m = _modes(t, rng, [480, 777, 1190, 1660, 2420, 3310], [0.30, 0.24, 0.20, 0.15, 0.11, 0.08], k)
        nz = norm(bp(rng.standard_normal(len(t)), 1500, 10000)) * ex(t, 0.18)
        x = (0.8 * m + 0.6 * nz + 0.5 * sine(np.full(len(t), 70.0)) * ex(t, 0.10))[::-1]
        out.append(sat(x, 1.8) * np.clip(t / 0.003, 0, 1) * np.clip((L - t) / 0.001, 0, 1))
    return st(*out)


def rasp(v, rng, bpm):
    """metal friction: a recorded cymbal scrape, 0.4 s of it from a random point, under an uneven pressure (slow random
    swells and catches) with grit, the friction resonances faint underneath"""
    t = _t(0.40); u = t / t[-1]; out = np.zeros((len(t), 2))
    g = _files("scrape")[0]; x = _load(g[int(rng.integers(len(g)))]); a0 = int(rng.uniform(0.3, max(0.31, len(x) / SR - 1.0)) * SR)
    seg = np.array(x[a0:a0 + len(t)]); seg = seg / (np.abs(seg).max() + 1e-9)
    pr = np.abs(lp(rng.standard_normal(len(t)), 18, 2)); pr = 0.3 + pr / (pr.max() + 1e-12)
    catch = 1 + 0.8 * (np.abs(lp(rng.standard_normal(len(t)), 90, 2)) > 0.02)  # uneven grabs
    grit = norm(hp(rng.standard_normal(len(t)), 3000)) * (np.abs(lp(rng.standard_normal(len(t)), 300, 2)) * 8)
    out[:len(seg)] += seg * (pr * catch)[:len(seg), None]; out += 0.25 * (grit * pr)[:, None]
    e = rng.standard_normal(len(t)) * pr; y = np.zeros(len(t))
    for f, a in [(1630, 1.0), (2710, 0.8), (4380, 0.6)]: y += a * norm(sweep(e, "bp", f * (1 + 0.15 * u), 18.0))
    out += 0.15 * norm(y)[:, None]
    return np.tanh(1.3 * out / (np.abs(out).max() + 1e-12)) * (np.clip(t / 0.015, 0, 1) * fade_out(t, 0.30, 0.40))[:, None]


def spindown(v, rng, bpm):
    """a resonant spin-down over one bar (4 beats): a buzzing saw and square falling from 900 Hz to 35 Hz, pulsing faster than it
    falls (22 pulses a second slowing to 3), each pulse starting a little high, through a resonant low-pass that falls with it"""
    L = _len(4, bpm); t = _t(L); u = t / L; out = []
    rate = 22 * (3 / 22) ** (u ** 0.8); ph = np.cumsum(rate) / SR; frac = ph % 1.0
    gate = np.clip(np.sin(np.pi * frac) * 3, 0, 1) ** 1.5
    f = 900 * (35 / 900) ** (u ** 0.75) * (1 + 0.06 * np.exp(-frac / 0.15))
    for det in (-9, 9):
        ff = f * 2 ** (det / 1200); x = 0.6 * saw2x(ff) + 0.5 * square2x(ff * 0.5)
        y = sweep(x, "lp", np.minimum(4.5 * ff + 120, 15000), 7.0)
        out.append(np.tanh(1.8 * norm(y)) * gate * (1 - u) ** 0.35 * np.clip(t / 0.003, 0, 1))
    return st(*out)


# ---------- tables ----------
KIT = {"kick": kick, "snare": snare, "snare2": snare2, "clap": clap, "rim": rim, "tok": tok, "lowtok": lowtok, "hat": hat,
       "pedalhat": pedalhat, "openhat": openhat, "halfhat": halfhat, "shaker": shaker, "toklight": toklight, "tokdbl": tokdbl, "crash": crash, "crash2": crash2, "splash": splash,
       **{h: (lambda f0: lambda v, rng, bpm: _tom(f0, v, rng))(f0) for h, f0 in TOMS.items()}}
FX = {"impact": impact, "clunk": clunk, "crackle": crackle, "scrape": scrape, "riser1": riser(1), "riser2": riser(2), "riser4": riser(4),
      "downlaser": downlaser, "noisetail": noisetail, "stutter": stutter, "clank": clank, "rattle": rattle, "slam": slam, "pull": pull,
      "rasp": rasp, "plink": plink, "spindown": spindown}
SOUNDS = {**KIT, **FX}
NEW = {"snare2", "tok", "lowtok", "toklight", "tokdbl", "halfhat", *FX}  # hits that exist only here: they play these sounds in every kit
TEMPO_FIT = {"riser1", "riser2", "riser4", "downlaser", "noisetail", "stutter", "pull", "spindown"}
# monophonic voices (a new hit cuts the last one's tail)
MONO = {"kick", "snare", "snare2", "clap", "rim", "tok", "lowtok", "toklight", "tokdbl", "hat", "pedalhat", "openhat", "halfhat", "shaker", *TOMS}
RECORDED = {"snare2", "tok", "lowtok", "toklight", "tokdbl", "clank", "rattle", "slam", "rasp", "impact"}  # hits that play recordings
WIDE = {"crash", "crash2", "splash", *FX}  # level measured over the whole sound, not the first 0.5 s
# level (dB) at vel 0.8 against play_theme3's standard kick (see the module notes)
LEVEL_DB = {"kick": 4.0, "snare": -1.0, "snare2": -6.0, "clap": -2.0, "rim": -5.0, "tok": -3.0, "lowtok": -3.0, "toklight": -5.0, "tokdbl": -3.0,
            "hat": -7.5, "pedalhat": -10.5, "openhat": -6.5, "halfhat": -7.5, "shaker": -9.0, "crash": -10.0, "crash2": -11.0, "splash": -10.0, "tom1": 2.0, "tom2": 2.0, "tom3": 2.0,
            "floortom": 2.0, "lowfloortom": 2.0, "impact": -2.0, "clunk": -4.0, "crackle": -14.0, "scrape": -12.0, "riser1": -10.0,
            "riser2": -10.0, "riser4": -10.0, "downlaser": 0.0, "noisetail": -12.0, "stutter": -3.0,
            "clank": -4.0, "rattle": -4.0, "slam": -4.0, "pull": -4.0, "rasp": -4.0,
            "plink": -4.0, "spindown": -1.0}
VERSION = 4  # bump after a change to any sound, and delete the "hit:electro:*" entries from cal4*.json (their gains are per sound)


def resolve(kit, h):
    """the kit a hit plays from: new hits are always electro's; electro's missing hits are the standard kit's"""
    if h in NEW: return "electro"
    if kit == "electro" and h not in KIT: return "standard"
    return kit


def theme_uses(d):
    """does a theme (its JSON) use the electro kit or any new hit? (remix4 then hashes this file into the stem cache key)"""
    secs = [d.get("opening") or {}] + [l for l in d.get("loops") or [] if isinstance(l, dict)]
    return any(s.get("kit") == "electro" or any(isinstance(x, list) and x and x[0] in NEW for x in s.get("drums") or []) for s in secs)


@functools.lru_cache(maxsize=512)
def sound(h, vq, rr, bpm):
    """one hit's sound at quantised velocity vq (0.05 steps), round robin rr; tempo matters only for the fitted effects"""
    rng = _rng(h, rr, vq if h not in FX else 0, VERSION)
    x = SOUNDS[h](vq, rng, bpm if h in TEMPO_FIT else 120)
    if rr and h not in FX:  # round robins: a touch of level
        x = x * 10 ** (0.4 * (rng.random() - 0.5) / 20)
    x = x / (np.abs(x).max() + 1e-12); x.setflags(write=False); return x


def hit_audio(h, hits, bpm, chokes=()):
    """one hit's stem: hits [(start_beat, vel)], stereo float from t=0 at unit scale (calibration sets the level); chokes: beats of the
    closed and pedal hats, which cut an open hat"""
    spb = 60 / bpm; hs = sorted(hits); out = np.zeros((SR, 2)); ons = []
    for i, (b, v) in enumerate(hs):
        vq = round(max(0.05, min(1.0, round(v * 20) / 20)), 2); x = sound(h, vq, i % RR, round(bpm, 3)) * (v / 0.8) ** 2
        a = int(round(b * spb * SR)); ons.append(a)
        if len(out) < a + len(x): out = np.concatenate([out, np.zeros((a + len(x) - len(out), 2))])
        if h in MONO and i:  # cut the last hit's tail where this one starts (2 ms)
            n = 96; g = np.ones(len(out) - a); g[:n] = np.linspace(1, 0, n); g[n:] = 0
            out[a:] = out[a:] * g[:, None] + 0  # earlier hits only: this one is added after
        out[a:a + len(x)] += x
    if h == "openhat" and chokes:
        import packs4 as K
        out = K.choke(out, hs, chokes, bpm)
    return out * 10 ** (LEVEL_DB[h] / 20)


def cal_entries(h):
    """[("hit:electro:<h>", gain)]: the gain that puts the hit (before LEVEL_DB) level with play_theme3's standard kick (vel 0.8, RMS
    over 0.5 s, play_theme3's calibration applied)"""
    import json
    import play_theme3 as P3, render_theme3 as R3, packs4 as K
    rms = lambda x, w: float(np.sqrt(np.mean(x[:int(w * SR)] ** 2))) + 1e-12
    ref = _ref_kick()
    x = hit_audio(h, [(0.0, 0.8)], 120) * 10 ** (-LEVEL_DB[h] / 20); w = 0.5
    if h in WIDE: x = x[:int(np.nonzero(np.abs(x).max(1) > 1e-4)[0][-1]) + 1]; w = len(x) / SR
    return [(f"hit:electro:{h}", ref / rms(x, w))]  # LEVEL_DB is applied in hit_audio, so retuning it needs no new calibration


_ref = {}


def _ref_kick():
    """play_theme3's standard kick at vel 0.8 with its calibration: RMS over its first 0.5 s"""
    if "k" in _ref: return _ref["k"]
    import json, threading
    import play_theme3 as P3, render_theme3 as R3, packs4 as K
    cal3 = json.load(open(os.path.join(HERE, "cal3.json"))); os.makedirs(K.TMP, exist_ok=True)
    mid = f"{K.TMP}/electro-ref-{os.getpid()}-{threading.get_ident()}.mid"
    P3.midi_file([(R3.HITS["kick"], 0, 0.8)], mid, 120, 0, 30, drum_kit=R3.KITS["standard"])
    x = P3.synth(mid, mid + ".wav") * cal3["hit:kick"]; _ref["k"] = float(np.sqrt(np.mean(x[:SR // 2] ** 2))) + 1e-12
    return _ref["k"]


# the fitted effects' lengths in beats (audition puts a kick where each ends); fxsounds5 adds its own below
FIT_BEATS = {"riser1": 4, "riser2": 8, "riser4": 16, "downlaser": 1, "noisetail": 8, "stutter": 1, "pull": 1, "spindown": 4}

def audition(out):
    """wav per hit (drums: a velocity ladder 0.4, 0.6, 0.8, 1.0, half a second apart (cymbals 2.5 s); effects: once, then a kick on
    the downbeat after the fitted ones) and a 2-bar groove, all at 129 bpm, unit gain into calibration levels (no cal file read)"""
    import soundfile as sf
    os.makedirs(out, exist_ok=True); bpm = 129.0; spb = 60 / bpm; ref = _ref_kick(); res = {}
    g = {h: dict(cal_entries(h))[f"hit:electro:{h}"] for h in SOUNDS}
    for h in SOUNDS:
        if h in FX:
            hits = [(0.0, 0.8)]; L = sound(h, 0.8, 0, bpm).shape[0] / SR
            y = hit_audio(h, hits, bpm) * g[h]
            if h in TEMPO_FIT:
                beats = FIT_BEATS[h]
                k = hit_audio("kick", [(beats, 0.9)], bpm) * g["kick"]; n = max(len(y), len(k)); z = np.zeros((n, 2)); z[:len(y)] += y; z[:len(k)] += k; y = z
        else:
            gap = 2.5 if h in WIDE else 0.5
            y = hit_audio(h, [(i * gap / spb, v) for i, v in enumerate((0.4, 0.6, 0.8, 1.0))], bpm) * g[h]
        y = np.concatenate([y, np.zeros((SR // 4, 2))]); sf.write(f"{out}/{h}.wav", y.astype(np.float32), SR, subtype="FLOAT"); res[h] = round(len(y) / SR, 2)
    # groove: pattern A with tok in the gaps, then a busier bar with the clap, shaker and the second snare
    G = {"kick": [(b, 0.9) for b in range(8)], "snare": [(1, 0.85), (3, 0.85), (5, 0.85)], "snare2": [(7, 0.9)],
         "openhat": [(b + 0.5, 0.7) for b in range(8)], "hat": [(b + 0.75, 0.55) for b in range(4, 8)] + [(b, 0.5) for b in range(4, 8)],
         "tok": [(0.75, 0.7), (2.25, 0.6), (4.75, 0.7), (6.5, 0.6)], "lowtok": [(2.5, 0.6), (6.75, 0.65)], "shaker": [(b + 0.25, 0.5) for b in range(4, 8)],
         "clap": [(5, 0.6)], "crash": [(0, 0.8)]}
    y = None
    for h, hs in G.items():
        x = hit_audio(h, hs, bpm, chokes=[b for b, _ in G["hat"]] if h == "openhat" else ()) * g[h]
        if y is None or len(y) < len(x): z = np.zeros((len(x), 2)); z[:0 if y is None else len(y)] += (0 if y is None else y); y = z
        y[:len(x)] += x
    sf.write(f"{out}/groove.wav", y.astype(np.float32), SR, subtype="FLOAT"); res["groove"] = round(len(y) / SR, 2)
    return res


WORDS = {"kick": "compact low punch: a hard, short thock, then a dense low body that settles at once; about 250 ms", "snare": "explosive KSHACK: centre hit, three staggered clap attacks, bright wide splash",
         "snare2": "one violent, papery PTSSHH: a rough, broad snare crack with the noise exploding with it", "clap": "four quick clap bursts and a short tail", "rim": "short drum-machine rimshot",
         "tok": "an object struck: a side-stick and rim attack, a little metal chatter, a short hollow knock under it", "toklight": "a lighter tok strike", "tokdbl": "a tok struck twice, about 20 ms apart (a flam)", "lowtok": "the tok a fourth lower (lowtok then tok: ka-tok)",
         "hat": "bright, tight closed tick with a fine metallic edge", "pedalhat": "softer, darker closed tick", "openhat": "short open hat with a shivering sizzle, about 0.3 s; rings out or closes, hit to hit; hat and pedalhat cut it", "halfhat": "half-open hat: a 0.15 s sizzle closing with a chick",
         "shaker": "tiny uneven particles spread wide, for a sixteenth-note bustle under the hats", "crash": "metallic, shattering splash and wash, about 2.5 s", "crash2": "darker, longer wash, soft attack",
         "splash": "short bright splash, about 1 s", "tom1": "short pitched electronic tom (high)", "tom2": "short pitched electronic tom", "tom3": "short pitched electronic tom",
         "floortom": "short pitched electronic tom (low)", "lowfloortom": "short pitched electronic tom (lowest)",
         "impact": "the landing: short hard low impact, mechanical metal clank, shattering cymbal layer and metal debris, noise tail", "clunk": "short metal clunk", "crackle": "static: crackles over a flickering hiss, 1.5 s",
         "scrape": "metal scraped, sliding up, 0.8 s", "riser1": "pitched riser speeding up over a noise sweep, air sucked in over its last beat, 1 bar, ends dead on the downbeat (clip: a kick lands there)",
         "riser2": "the riser over 2 bars", "riser4": "the riser over 4 bars", "downlaser": "resonant laser falling high to low, 1 beat",
         "noisetail": "rising noise on its own, fading at the end, 2 bars", "stutter": "digital stutter: 32nd-note gated bursts on jumping pitches, 1 beat",
         "clank": "mechanical clank: a brake drum hit with a hammer, smaller impacts settling, a low thunk", "rattle": "rattling cluster: six to ten small metal collisions, uneven",
         "slam": "small metal impact: a short trashy crash, a thump, debris scattering wide", "pull": "reverse pull: a metal hit backwards, swelling into the next beat (clip: a kick lands there)", "rasp": "metal friction: a cymbal scraped under uneven pressure, 0.4 s",
         "plink": "a pitched electronic metal tchk", "spindown": "resonant spin-down: buzzing pitch falling and pulsing slower, 1 bar"}


import fxsounds5 as _F5
FX.update(_F5.FX); SOUNDS.update(_F5.FX); NEW |= set(_F5.FX); TEMPO_FIT |= _F5.TEMPO_FIT; WIDE |= set(_F5.FX)
RECORDED |= _F5.RECORDED; LEVEL_DB.update(_F5.LEVEL_DB); WORDS.update(_F5.WORDS); FIT_BEATS.update(_F5.BEATS)

import drums5 as _D5
SOUNDS.update(_D5.HITS); NEW |= set(_D5.HITS); MONO |= _D5.MONO; LEVEL_DB.update(_D5.LEVEL_DB); WORDS.update(_D5.WORDS)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "audition":
        sys.path.insert(0, HERE); print(audition(sys.argv[2]))
    else: print(__doc__)
