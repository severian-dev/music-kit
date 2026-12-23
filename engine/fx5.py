"""fx5: the processing behind mix5 (SPEC-FX.md). Insert fx, parameter automation (rides and tempo-synced LFOs), the reverbs and
delays for buses and inserts, sidechain ducking, edits (stutter, tape stop and start, reverse swell, chop, cut) and the oversampled
true-peak limiter. Every limit and default comes from check_mix5.FX (the writer's schema).
Signals are float64 (n, 2) at 48 kHz, levels in the final mix's dBFS (mix4's convention). Everything is offline: look-ahead and
zero-phase band splits cost no latency. Loop sections (looping themes) run every fx over the loop three times and keep the middle,
so state and tails wrap at the seam. The per-sample loops are C (fx5dsp.c, built here on first use).
Reverbs are generated from code (deterministic seeded noise shaped per kind; spring from dispersive all-pass chirps): no third-party
impulse responses. kind "convolution" reads a file from the kit's irs/ folder only (add the source and licence of anything you put there to irs/README.md)."""
import ctypes, hashlib, math, os, subprocess
import numpy as np
from scipy.signal import sosfilt, sosfiltfilt, butter, resample_poly, lfilter, oaconvolve, stft, istft
from scipy.ndimage import minimum_filter1d, maximum_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
import check_mix5 as CK

SR = 48000
db = lambda v: 10 ** (np.asarray(v, dtype=np.float64) / 20) if isinstance(v, np.ndarray) else 10 ** (v / 20)
EPS = 1e-12


# ---------- C kernels ----------
_lib = None


def lib():
    global _lib
    if _lib is None:
        src, so = os.path.join(HERE, "fx5dsp.c"), os.path.join(HERE, "fx5dsp.so")
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            tmp = f"{so}.{os.getpid()}.tmp"
            subprocess.run(["gcc", "-O2", "-shared", "-fPIC", src, "-o", tmp, "-lm"], check=True)
            os.replace(tmp, so)
        L = ctypes.CDLL(so); D = ctypes.POINTER(ctypes.c_double)
        L.follow.argtypes = [D, D, ctypes.c_long, ctypes.c_double, ctypes.c_double, ctypes.c_double]
        L.ramp.argtypes = [D, D, ctypes.c_long, ctypes.c_double, ctypes.c_double, ctypes.c_double]
        L.svf.argtypes = [D, D, ctypes.c_long, D, D, ctypes.c_int, D]
        L.moddelay.argtypes = [D, D, ctypes.c_long, D, ctypes.c_double, ctypes.c_long]
        _lib = L
    return _lib


def _p(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
def _c(a): return np.ascontiguousarray(a, dtype=np.float64)
def coef(ms): return 1.0 if ms <= 0 else 1.0 - math.exp(-1000.0 / (ms * SR))


def follow(x, att_ms, rel_ms, y0=0.0):
    """asymmetric one-pole follower (rises with att_ms, falls with rel_ms)"""
    x = _c(x); y = np.empty_like(x); lib().follow(_p(x), _p(y), len(x), coef(att_ms), coef(rel_ms), float(y0)); return y


def ramp(x, att_ms, rel_ms, y0=0.0):
    """rises with a one-pole (att_ms), falls on a straight line from 1 to 0 in rel_ms, never below x"""
    x = _c(x); y = np.empty_like(x); step = 1.0 / max(1.0, rel_ms * SR / 1000)
    lib().ramp(_p(x), _p(y), len(x), coef(att_ms), step, float(y0)); return y


def svf(x, g, k, mode):
    x = _c(x); y = np.empty_like(x); st = np.zeros(2)
    lib().svf(_p(x), _p(y), len(x), _p(_c(np.broadcast_to(g, x.shape))), _p(_c(np.broadcast_to(k, x.shape))), int(mode), _p(st)); return y


def moddelay(x, d, fb):
    x = _c(x); d = _c(np.broadcast_to(d, x.shape)); y = np.empty_like(x); maxd = int(np.ceil(d.max())) + 2
    lib().moddelay(_p(x), _p(y), len(x), _p(d), float(fb), maxd); return y


# ---------- context and automation ----------
class Ctx:
    """where a signal sits: n samples, samples per bar and beat, the tempo, loop or one pass. Bar 1 starts at sample 0."""

    def __init__(self, n, bar, bpm, loop=False):
        self.n, self.bar, self.bpm, self.loop = int(n), float(bar), float(bpm), bool(loop)
        self.beat = 60.0 / self.bpm * SR

    def at(self, bar): return int(round((float(bar) - 1) * self.bar))


def ride_curve(pts, n, bar, log=False):
    xs = np.array([(float(b) - 1) * bar for b, _ in pts]); ys = np.array([float(v) for _, v in pts])
    if log: return np.exp(np.interp(np.arange(n), xs, np.log(np.maximum(ys, 1e-6))))
    return np.interp(np.arange(n), xs, ys)


def note_samples(rate, ctx):
    b = rate if isinstance(rate, (int, float)) else CK.note_beats(rate)
    return float(b) * ctx.beat


def lfo_unit(shape, n, period, phase):
    t = np.arange(n) / period + phase; f = t - np.floor(t)
    if shape == "sine": return 0.5 - 0.5 * np.cos(2 * np.pi * f)
    if shape == "triangle": return 1 - np.abs(2 * f - 1)
    if shape == "saw": return f
    if shape == "ramp": return 1 - f
    if shape == "square": return (f < 0.5).astype(np.float64)
    if shape == "random":
        cyc = np.floor(t).astype(np.int64); u = np.unique(cyc)
        vals = {c: int(hashlib.sha256(str(c).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF for c in u}
        return np.vectorize(vals.get, otypes=[np.float64])(cyc)
    raise ValueError(shape)


def param(v, spec, ctx):
    """a parameter's value: a number (float) or, automated, one value per sample (array of ctx.n)"""
    if spec is None or spec.get("k") != "num" or not isinstance(v, dict): return v
    log = spec.get("log", False)
    if "ride" in v: return ride_curve(v["ride"], ctx.n, ctx.bar, log)
    lf = v["lfo"]; per = note_samples(lf.get("rate", "1/4"), ctx)
    u = lfo_unit(lf.get("shape", "sine"), ctx.n, per, float(lf.get("phase", 0.0)))
    end = lambda e: ride_curve(lf[e]["ride"], ctx.n, ctx.bar, log) if isinstance(lf[e], dict) else float(lf[e])
    lo, hi = end("min"), end("max")
    if log: return np.exp(np.log(np.maximum(lo, 1e-6)) + u * (np.log(np.maximum(hi, 1e-6)) - np.log(np.maximum(lo, 1e-6))))
    return lo + u * (hi - lo)


def col(v):
    """a per-sample parameter as a column for (n, 2) signals; numbers pass through"""
    return v[:, None] if isinstance(v, np.ndarray) else v


# ---------- small helpers ----------
def level_ref(x):
    """a signal's working peak: the 99.5th percentile of |x| over its non-silent samples (static, so drive reads the same on any level)"""
    a = np.abs(x).max(1) if x.ndim == 2 else np.abs(x)
    nz = a[a > 1e-6]
    return float(np.percentile(nz, 99.5)) if len(nz) else 0.0


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0


def split(x, xovers):
    """zero-phase complementary bands (they sum back to x exactly): low, [mid], high"""
    bands, rest = [], x
    for f in xovers:
        lo = sosfiltfilt(butter(2, float(f), "low", fs=SR, output="sos"), rest, axis=0); bands.append(lo); rest = rest - lo
    bands.append(rest); return bands


def band_of(x, lo_hz, hi_hz):
    """the [lo, hi] band of x (zero-phase), so that x - band + band = x"""
    low = sosfiltfilt(butter(2, float(lo_hz), "low", fs=SR, output="sos"), x, axis=0) if lo_hz > 20 else 0.0
    rest = x - low
    return sosfiltfilt(butter(2, float(hi_hz), "low", fs=SR, output="sos"), rest, axis=0) if hi_hz < 20000 else rest


def shape_fn(char):
    if char == "soft": return np.tanh
    if char == "hard": return lambda u: np.clip(u, -1.0, 1.0)
    if char == "tape": return lambda u: u / np.sqrt(1 + u * u) * 1.0
    if char == "tube": return lambda u: np.tanh(u + 0.3) - np.tanh(0.3)
    if char == "transistor": return lambda u: u / (1 + np.abs(u) ** 4) ** 0.25
    if char == "fold": return lambda u: (2 / np.pi) * np.arcsin(np.sin(np.pi / 2 * u))
    raise ValueError(char)


def waveshape(u, char, asym=0.0):
    """the curve with unity gain for small signals, plus asym (a bias: even harmonics), DC removed afterwards by the caller"""
    f = shape_fn(char); b = 0.5 * np.asarray(asym) if not np.isscalar(asym) else 0.5 * asym
    e = 1e-4; slope = (f(b + e) - f(b - e)) / (2 * e)
    return (f(u + b) - f(b)) / slope


def oversampled(fn, x, os):
    if os <= 1: return fn(x)
    up = resample_poly(x, os, 1, axis=0); return resample_poly(fn(up), 1, os, axis=0)[:len(x)]


def up_param(v, os):
    return np.repeat(v, os)[:, None] if isinstance(v, np.ndarray) else v


def dc_block(y):
    return sosfilt(butter(1, 8.0, "high", fs=SR, output="sos"), y, axis=0)


def biquad_sos(kind, hz, q=0.707, gain=0.0):
    import mix4
    return mix4.biquad(kind, hz, q, gain)[None, :]


def pb_run(make, x, auto=None, block=256):
    """a pedalboard plugin over x; auto {attribute: per-sample array} sets attributes block by block (state kept between blocks)"""
    plug = make(); x32 = np.ascontiguousarray(x.T.astype(np.float32))
    if not auto: return plug(x32, SR).T.astype(np.float64)
    out = np.empty_like(x32)
    for i in range(0, x32.shape[1], block):
        for k, arr in auto.items(): setattr(plug, k, float(arr[i]))
        out[:, i:i + block] = plug(x32[:, i:i + block], SR, reset=False)
    return out.T.astype(np.float64)


# ---------- the insert fx ----------
def fx_saturate(x, p, ctx):
    ref = level_ref(x)
    if ref <= 0: return x
    low = None
    if p["clean_below_hz"] > 0:
        low = sosfiltfilt(butter(2, float(p["clean_below_hz"]), "low", fs=SR, output="sos"), x, axis=0); xh = x - low
    else: xh = x
    g = db(p["drive_db"]) / ref; char = p["character"]; os_ = int(p["oversample"])
    u = xh * col(g)
    if char == "tape": u = sosfilt(biquad_sos("highshelf", 2500, 0.707, 5.0), u, axis=0)
    asym = p["asym"]; ua = up_param(asym, os_) if isinstance(asym, np.ndarray) else asym
    y = oversampled(lambda v: waveshape(v, char, ua), u, os_)
    if char == "tape": y = sosfilt(biquad_sos("highshelf", 2500, 0.707, -5.0), y, axis=0)
    if char == "tube" or (isinstance(asym, np.ndarray) or asym > 0): y = dc_block(y)
    y = y / col(g)
    if p["tone_hz"] < 19999: y = sosfilt(butter(2, float(p["tone_hz"]), "low", fs=SR, output="sos"), y, axis=0)
    if p["auto_gain"]:
        r = rms(y); y = y * (rms(xh) / r if r > 0 else 1.0)
    y = y * col(db(p["output_db"]))
    return y + low if low is not None else y


def hold_index(n, factor):
    if not isinstance(factor, np.ndarray):
        k = max(1, int(round(factor))); return (np.arange(n) // k) * k
    ph = np.floor(np.cumsum(1.0 / np.maximum(factor, 1.0))); ch = np.r_[True, np.diff(ph) > 0]
    return np.maximum.accumulate(np.where(ch, np.arange(n), 0))


def fx_bitcrush(x, p, ctx):
    ref = float(np.abs(x).max())
    if ref <= 0: return x
    y = x[hold_index(len(x), p["downsample"])]
    q = col(2.0 ** (np.asarray(p["bits"]) - 1)) if isinstance(p["bits"], np.ndarray) else 2.0 ** (p["bits"] - 1)
    return np.round(y / ref * q) / q * ref


SVF_MODES = {"lowpass": 0, "highpass": 1, "bandpass": 2, "notch": 3}
LADDER = {("lowpass", 12): "LPF12", ("lowpass", 24): "LPF24", ("highpass", 12): "HPF12", ("highpass", 24): "HPF24",
          ("bandpass", 12): "BPF12", ("bandpass", 24): "BPF24"}


def fx_filter(x, p, ctx):
    n = len(x); hz = np.clip(p["hz"], 20.0, 0.45 * SR); res = p["resonance"]; drive = p["drive_db"]
    ref = level_ref(x)
    pre = 1.0
    if (isinstance(drive, np.ndarray) or drive > 0) and ref > 0:
        pre = db(drive) / ref; x = np.tanh(x * col(pre)) / col(pre)
    if p["character"] == "ladder":
        import pedalboard as pb
        mode = getattr(pb.LadderFilter.Mode, LADDER.get((p["mode"], int(p["slope"])), "LPF12"))
        auto = {k: v for k, v in (("cutoff_hz", hz), ("resonance", res)) if isinstance(v, np.ndarray)}
        return pb_run(lambda: pb.LadderFilter(mode=mode, cutoff_hz=float(np.mean(hz)), resonance=float(np.mean(res)) * 0.95, drive=1.0), x,
                      {k: (v * 0.95 if k == "resonance" else v) for k, v in auto.items()} or None)
    g = np.tan(np.pi * hz / SR); mode = SVF_MODES[p["mode"]]
    if int(p["slope"]) == 24:
        k2 = 1.0 / (1.3066 * 2.0 ** (np.asarray(res) * 4.1))
        st = [(np.full(n, 1 / 0.5412), mode), (np.broadcast_to(k2, (n,)), mode)]
    else:
        st = [(np.broadcast_to(1.0 / (0.7071 * 2.0 ** (np.asarray(res) * 5.0)), (n,)), mode)]
    gg = np.broadcast_to(g, (n,))
    out = np.empty_like(x)
    for c in range(x.shape[1]):
        y = x[:, c]
        for k, m in st: y = svf(y, gg, k, m)
        out[:, c] = y
    return out


def lfo_delay(n, rate_hz, phase, base_ms, depth_ms):
    t = np.arange(n) / SR
    return (base_ms + depth_ms * 0.5 * (1 + np.sin(2 * np.pi * (rate_hz * t + phase)))) * SR / 1000


def mod_rate(p, ctx):
    return ctx.bpm / 60.0 / CK.note_beats(p["sync"]) if p.get("sync") else float(p["rate_hz"])


def fx_chorus(x, p, ctx):
    n = len(x); V = int(p["voices"]); r = mod_rate(p, ctx); out = np.zeros_like(x)
    for v in range(V):
        for c in range(2):
            ph = (v / V) + (0.25 if c else 0.0)
            d = lfo_delay(n, r * (1 + 0.07 * v), ph, p["delay_ms"] + 1.7 * v, p["depth_ms"])
            out[:, c] += moddelay(x[:, c], d, p["feedback"])
    return out / math.sqrt(V)


def fx_ensemble(x, p, ctx):
    n = len(x); V = int(p["voices"]); m = x.mean(1); out = np.zeros_like(x); t = np.arange(n) / SR
    for v in range(V):
        ph = v / V; slow = 0.5 * (1 + np.sin(2 * np.pi * (p["rate_hz"] * (1 + 0.11 * v) * t + ph)))
        fast = 0.5 * (1 + np.sin(2 * np.pi * (p["vibrato_hz"] * (1 + 0.05 * v) * t + 0.37 * v)))
        d = (7.0 + 1.3 * v + p["depth_ms"] * slow + 0.12 * p["depth_ms"] * fast) * SR / 1000
        y = moddelay(m, d, 0.0); pos = p["spread"] * (2 * v / (V - 1) - 1) if V > 1 else 0.0
        th = (pos + 1) * np.pi / 4; out[:, 0] += y * math.cos(th) * math.sqrt(2); out[:, 1] += y * math.sin(th) * math.sqrt(2)
    return out / math.sqrt(V)


def fx_flanger(x, p, ctx):
    n = len(x); r = mod_rate(p, ctx); out = np.empty_like(x)
    for c in range(2):
        d = lfo_delay(n, r, 0.25 * c, p["delay_ms"], p["depth_ms"]); out[:, c] = moddelay(x[:, c], d, p["feedback"])
    return out


def fx_phaser(x, p, ctx):
    import pedalboard as pb
    return pb_run(lambda: pb.Phaser(rate_hz=float(p["rate_hz"]), depth=float(p["depth"]), centre_frequency_hz=float(p["centre_hz"]),
                                    feedback=float(p["feedback"]), mix=1.0), x)


def env_db(d):
    return 20 * np.log10(np.maximum(d, EPS))


def fx_transient(x, p, ctx):
    d = np.abs(x).max(1)
    if not d.any(): return x
    fa, sa = follow(d, 0.1, 60.0), follow(d, float(p["attack_ms"]), 60.0)
    fr, sr_ = follow(d, 0.1, 20.0), follow(d, 0.1, float(p["release_ms"]))
    a = np.clip((env_db(fa) - env_db(sa)) / 9.0, 0, 1); s = np.clip((env_db(sr_) - env_db(fr)) / 9.0, 0, 1)
    floor = env_db(np.full(1, d.max()))[0] - 70; live = np.clip((env_db(fa) - floor) / 10, 0, 1)
    gdb = (p["attack_db"] * a + p["sustain_db"] * s) * live
    gdb = lfilter([coef(0.3)], [1, coef(0.3) - 1], gdb)
    return x * db(gdb)[:, None]


def gain_computer(lev, thr, ratio, knee):
    over = lev - thr; k = np.maximum(np.asarray(knee, dtype=np.float64), 1e-6); sl = 1.0 / ratio - 1.0
    return np.where(2 * over < -k, 0.0, np.where(2 * np.abs(over) <= k, sl * (over + k / 2) ** 2 / (2 * k), sl * over))


def comp_gain_db(det, thr, ratio, att, rel, knee=6.0, lookahead_ms=0.0, up=None):
    """gain in dB (<= 0, or > 0 with upward compression) for a detector (linear, mono); up: (up_thr, up_ratio, max_up)"""
    lev = env_db(det); red = follow(-gain_computer(lev, thr, ratio, knee), att, rel)
    g = -red
    if up is not None and up[1] > 1:
        ut, ur, mx = up; boost = np.clip((ut - lev) * (1 - 1.0 / ur), 0, mx) * np.clip((lev - (ut - 48)) / 12.0, 0, 1)
        g = g - follow(-boost, att, rel)
    la = int(lookahead_ms * SR / 1000)
    if la > 0: g = np.r_[g[la:], np.full(la, g[-1])]
    return g


def detector(x, sc_hp=0.0, mode="peak"):
    y = sosfilt(butter(2, float(sc_hp), "high", fs=SR, output="sos"), x, axis=0) if sc_hp and sc_hp > 0 else x
    if mode == "rms":
        e = np.mean(np.square(y), 1); c = coef(5.0); return np.sqrt(np.maximum(lfilter([c], [1, c - 1], e), 0))
    return np.abs(y).max(1)


def fx_compress(x, p, ctx):
    det = detector(x, p["sc_hp_hz"], p["detect"])
    g = comp_gain_db(det, p["threshold_db"], p["ratio"], p["attack_ms"], p["release_ms"], p["knee_db"], p["lookahead_ms"])
    return x * db(g + p["makeup_db"])[:, None]


def fx_multiband(x, p, ctx):
    xo = p["xover"]; bands = split(x, xo); out = np.zeros_like(x)
    for b, spec in zip(bands, p["bands"]):
        s = {k: spec.get(k, sp["d"]) for k, sp in CK.MBAND.items()}
        up = (s["up_threshold_db"], s["up_ratio"], s["max_up_db"]) if s["up_threshold_db"] is not None else None
        g = comp_gain_db(np.abs(b).max(1), s["threshold_db"], s["ratio"], s["attack_ms"], s["release_ms"], s["knee_db"], 0.0, up)
        out += b * db(g + s["gain_db"])[:, None]
    return out


def active_level(d):
    e = env_db(follow(d, 5.0, 60.0)); top = e.max()
    v = e[e > top - 50]
    return float(np.median(v)) if len(v) else top


def fx_ott(x, p, ctx):
    xo = p["xover"]; bands = split(x, xo); out = np.zeros_like(x); tm = float(p["time"])
    gains = [p["low_db"], p["mid_db"], p["high_db"]] if len(bands) == 3 else [p["low_db"], p["high_db"]]
    for b, gb in zip(bands, gains):
        d = np.abs(b).max(1)
        if not d.any(): continue
        A = active_level(d)
        g = comp_gain_db(d, A + 2.0, 1 + 7 * p["downward"], 2.0 * tm, 120.0 * tm, 6.0, 0.0,
                         (A - 4.0, 1 + 4 * p["upward"], 20.0 * p["upward"]))
        out += b * db(g + gb)[:, None]
    return out * db(p["output_db"])


def fx_exciter(x, p, ctx):
    hp = sosfiltfilt(butter(2, float(p["hz"]), "high", fs=SR, output="sos"), x, axis=0); ref = level_ref(hp)
    if ref <= 0: return x
    g = db(p["drive_db"]) / ref; y = oversampled(lambda v: waveshape(v, p["character"]), hp * g, 2) / g
    h = sosfiltfilt(butter(2, float(p["hz"]), "high", fs=SR, output="sos"), y - hp, axis=0)
    r = rms(h); k = rms(hp) / r if r > 0 else 0.0
    return x + h * k * col(db(p["amount_db"]))


def ms_width(x, w):
    m = (x[:, 0] + x[:, 1]) / 2; s = (x[:, 0] - x[:, 1]) / 2 * w; return np.stack([m + s, m - s], 1)


def fx_width(x, p, ctx):
    bands = split(x, p["xover"]) if p["xover"] else [x]
    return sum(ms_width(b, float(w)) for b, w in zip(bands, p["widths"]))


def fx_stereoize(x, p, ctx):
    m = x.mean(1); dly = int(p["ms"] * SR / 1000); d = np.r_[np.zeros(dly), m[:-dly]] if dly else m
    if p["below_hz"] > 0: d = sosfiltfilt(butter(2, float(p["below_hz"]), "high", fs=SR, output="sos"), d)
    a = p["amount"] * 0.7; d = d * a
    return np.stack([x[:, 0] + d, x[:, 1] - d], 1)


def fx_pan(x, p, ctx):
    th = (np.clip(p["pan"], -1, 1) + 1) * np.pi / 4
    return np.stack([x[:, 0] * np.sqrt(2) * np.cos(th), x[:, 1] * np.sqrt(2) * np.sin(th)], 1)


def fx_gain(x, p, ctx): return x * col(db(p["db"]))


def fx_gate(x, p, ctx):
    det = detector(x, p["sc_hp_hz"]); lev = env_db(follow(det, 0.05, 5.0))
    op = (lev > p["threshold_db"]).astype(np.float64); h = int(p["hold_ms"] * SR / 1000) // 2 * 2
    if h > 0: op = maximum_filter1d(op, size=h + 1, origin=h // 2)
    env = follow(op, float(p["attack_ms"]), float(p["release_ms"])); la = int(0.001 * SR)
    env = np.r_[env[la:], np.full(la, env[-1])]
    return x * db(p["range_db"] * (1 - env))[:, None]


def pattern_env(n, pattern, step_samples, length, att_ms, rel_ms, start=0):
    levels = np.array([1.0 if c in "xX" else 0.0 if c == "." else int(c) / 9.0 for c in pattern])
    t = (np.arange(n) - start) / step_samples; k = np.floor(t).astype(np.int64) % len(levels); pos = t - np.floor(t)
    tgt = np.where(pos < length, levels[k], 0.0); tgt[np.arange(n) < start] = 1.0
    return follow(tgt, att_ms, rel_ms, tgt[0])


def fx_trancegate(x, p, ctx):
    env = pattern_env(len(x), p["pattern"], note_samples(p["step"], ctx), float(p["length"]), float(p["attack_ms"]), float(p["release_ms"]))
    fl = db(p["depth_db"]); return x * col(fl + (1 - fl) * env)


def fx_ringmod(x, p, ctx):
    hz = p["hz"]; ph = np.cumsum(np.broadcast_to(hz, (len(x),))) / SR
    return x * np.sin(2 * np.pi * ph)[:, None]


def fx_eq(x, p, ctx):
    import mix4
    sos = mix4.eq_sos(p["bands"]); return x if sos is None else sosfilt(sos, x, axis=0)


def soft_clip(u, c, softness):
    k = c * 10 ** (-6.0 * softness / 20); a = np.abs(u); s = np.sign(u)
    if softness <= 0: return np.clip(u, -c, c)
    return np.where(a <= k, u, s * (k + (c - k) * np.tanh((a - k) / max(c - k, 1e-9))))


def fx_clip(x, p, ctx):
    c = db(p["ceiling_db"]); u = x * col(db(p["drive_db"]))
    return oversampled(lambda v: soft_clip(v, c, float(p["softness"])), u, int(p["oversample"]))


def fx_reverb(x, p, ctx): return reverb_wet(x, p, ctx)
def fx_delay(x, p, ctx): return delay_wet(x, p, ctx)


# formant table (Hz; an adult low voice): a e i o u, three formants each, with their levels (dB) against the first
VOWELS = np.array([[730, 1090, 2440], [530, 1840, 2480], [270, 2290, 3010], [570, 840, 2410], [300, 870, 2240]], dtype=np.float64)
VOWEL_DB = np.array([[0, -5, -12], [0, -9, -14], [0, -14, -16], [0, -4, -18], [0, -10, -22]], dtype=np.float64)


def vowel_at(v):
    """formant frequencies (n, 3) and linear amplitudes (n, 3) at vowel position v (0 a, 1 e, 2 i, 3 o, 4 u; blends between)"""
    v = np.clip(np.atleast_1d(np.asarray(v, dtype=np.float64)), 0, 4); i0 = np.minimum(np.floor(v).astype(int), 3); t = (v - i0)[:, None]
    f = np.exp(np.log(VOWELS[i0]) * (1 - t) + np.log(VOWELS[i0 + 1]) * t)
    a = 10 ** ((VOWEL_DB[i0] * (1 - t) + VOWEL_DB[i0 + 1] * t) / 20)
    return f, a


def fx_formant(x, p, ctx):
    """three resonant band-passes on the vowel's formants, summed; drive before them; level matched to the input"""
    n = len(x); ref = level_ref(x)
    if ref <= 0: return x
    u = x
    if isinstance(p["drive_db"], np.ndarray) or p["drive_db"] > 0:
        g = db(p["drive_db"]) / ref; u = np.tanh(x * col(g)) / col(g)
    v = p["vowel"]; f, a = vowel_at(v if isinstance(v, np.ndarray) else np.full(1, v))
    f = f * (2.0 ** (np.asarray(p["shift_semis"]) / 12.0))[..., None] if isinstance(p["shift_semis"], np.ndarray) else f * 2.0 ** (p["shift_semis"] / 12.0)
    if len(f) == 1: f = np.repeat(f, n, 0); a = np.repeat(a, n, 0)
    q = 3.0 + 17.0 * np.asarray(p["resonance"]); k = np.broadcast_to(1.0 / q, (n,))
    out = np.zeros_like(x)
    for j in range(3):
        gj = np.tan(np.pi * np.clip(f[:, j], 40, 0.45 * SR) / SR)
        for c in range(x.shape[1]): out[:, c] += svf(u[:, c], gj, k, 2) * a[:, j]
    r = rms(out); return out * (rms(x) / r if r > 0 else 1.0)


def fx_comb(x, p, ctx):
    """a tuned feedback comb: rings at hz and its harmonics (metallic, pitched, robotic)"""
    hz = np.clip(np.asarray(p["hz"], dtype=np.float64), 20, 5000); d = SR / hz
    out = np.empty_like(x)
    for c in range(x.shape[1]): out[:, c] = x[:, c] + moddelay(x[:, c], d, float(np.mean(p["feedback"])) if isinstance(p["feedback"], np.ndarray) else float(p["feedback"]))
    if p["tone_hz"] < 19999: out = sosfilt(butter(2, float(p["tone_hz"]), "low", fs=SR, output="sos"), out, axis=0)
    r = rms(out); return out * (rms(x) / r if r > 0 else 1.0)


def fx_pitch(x, p, ctx):
    """pitch shift by semis (Rubber Band through pedalboard): an octave layer under a bass, or a resampled-sounding copy"""
    if not p["semis"]: return x
    import pedalboard as pb
    return pb_run(lambda: pb.PitchShift(semitones=float(p["semis"])), x)


FXF = {"saturate": fx_saturate, "bitcrush": fx_bitcrush, "filter": fx_filter, "chorus": fx_chorus, "ensemble": fx_ensemble,
       "flanger": fx_flanger, "phaser": fx_phaser, "transient": fx_transient, "compress": fx_compress, "multiband": fx_multiband,
       "ott": fx_ott, "exciter": fx_exciter, "width": fx_width, "stereoize": fx_stereoize, "pan": fx_pan, "gain": fx_gain,
       "gate": fx_gate, "trancegate": fx_trancegate, "ringmod": fx_ringmod, "eq": fx_eq, "clip": fx_clip, "reverb": fx_reverb,
       "delay": fx_delay, "formant": fx_formant, "comb": fx_comb, "pitch": fx_pitch}
assert set(FXF) == set(CK.FX)


def tile3(v):
    return np.concatenate([v, v, v]) if isinstance(v, np.ndarray) else v


def run_fx(x, f, ctx):
    """one fx, with its mix (wet against dry)"""
    if f.get("bypass") or not np.any(x): return x
    t = f["type"]; spec = CK.FX[t][0]
    m = param(f.get("mix", spec["mix"]["d"]), spec["mix"], ctx) if "mix" in spec else 1.0
    if not isinstance(m, np.ndarray) and m <= 0: return x
    if isinstance(m, np.ndarray) and not m.any(): return x
    p = {k: param(f.get(k, sp["d"]), sp, ctx) for k, sp in spec.items() if k != "mix"}
    if ctx.loop:
        L = len(x); c3 = Ctx(3 * L, ctx.bar, ctx.bpm, False)
        y = FXF[t](np.concatenate([x, x, x]), {k: tile3(v) for k, v in p.items()}, c3)[L:2 * L]
    else: y = FXF[t](x, p, ctx)
    if isinstance(m, np.ndarray): return x + (y - x) * m[:, None]
    return y if m >= 1.0 else x + (y - x) * m


def run_chain(x, chain, ctx):
    for f in chain or []: x = run_fx(x, f, ctx)
    return x


# ---------- reverbs ----------
_IR = {}


def rv_spec(p):
    kind = p.get("kind") or "plate"; d = CK.REVERB_DEFAULTS[kind]; g = lambda k, i: p.get(k) if p.get(k) is not None else d[i]
    return {"kind": kind, "decay_s": g("decay_s", 0), "predelay_ms": g("predelay_ms", 1), "damping": g("damping", 2), "early_db": g("early_db", 3),
            "size": p.get("size", 0.5) if p.get("size") is not None else 0.5, "width": p.get("width", 1.0) if p.get("width") is not None else 1.0,
            "hp_hz": p.get("hp_hz") or 150, "lp_hz": p.get("lp_hz") or 12000, "ir": p.get("ir")}


def make_ir(s):
    key = repr(sorted(s.items()))
    if key in _IR: return _IR[key]
    kind = s["kind"]; seed = int(hashlib.sha256(kind.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    if kind == "convolution":
        import soundfile as sf
        path = os.path.join(os.path.dirname(HERE), "irs", s["ir"])
        if not os.path.exists(path): raise SystemExit(f"reverb ir {s['ir']}: not in irs/")
        ir, sr = sf.read(path, dtype="float64", always_2d=True)
        if sr != SR: ir = resample_poly(ir, SR, sr, axis=0)
        if ir.shape[1] == 1: ir = np.repeat(ir, 2, 1)
        ir = ir[:, :2]
    elif kind == "spring":
        T = s["decay_s"]; n = int(min(T * 1.3, 10) * SR) + 1; ir = np.zeros((n, 2))
        for c in range(2):
            per = int((0.030 + 0.025 * s["size"]) * SR * (1.0 + 0.071 * c)); fb = 10 ** (-3.0 * per / SR / T)
            a = -0.62; chirp = np.zeros(4096); chirp[0] = 1.0
            for _ in range(60): chirp = lfilter([a, 1.0], [1.0, a], chirp)
            rep = chirp.copy(); pos, amp = 0, 1.0
            while pos < n and amp > 1e-4:
                e = min(n, pos + len(rep)); ir[pos:e, c] += amp * rep[:e - pos]
                rep = lfilter([a, 1.0], [1.0, a], np.r_[rep, np.zeros(256)])[:6144]
                rep = sosfilt(butter(1, 4500, "low", fs=SR, output="sos"), rep)
                pos += per; amp *= fb
        ir = ir + 0.25 * rng.standard_normal(ir.shape) * np.exp(-6.91 * np.arange(n) / SR / T)[:, None] * 0.05
        s = {**s, "lp_hz": min(s["lp_hz"], 6500)}
    else:
        T = s["decay_s"]; n = int(min(T * 1.4, 14) * SR) + 1
        nf, hop = 1024, 256
        noise = rng.standard_normal((2, n + nf))
        f, t, Z = stft(noise, SR, nperseg=nf, noverlap=nf - hop)
        rel = np.clip(np.log2(np.maximum(f, 1) / 500.0) / 5.0, 0, 1)
        Tf = T * (1 - 0.85 * s["damping"] * rel) * np.where(f < 200, 1.0 + 0.2 * (1 - s["damping"]), 1.0)
        Z = Z * np.exp(-6.91 * t[None, None, :] / np.maximum(Tf, 0.05)[None, :, None])
        _, y = istft(Z, SR, nperseg=nf, noverlap=nf - hop); diff = y[:, :n].T
        build = {"plate": 0.004, "hall": 0.012 + 0.05 * s["size"], "room": 0.002 + 0.006 * s["size"], "chamber": 0.006 + 0.02 * s["size"]}[kind]
        tt = np.arange(n) / SR; diff = diff * (1 - np.exp(-tt / build))[:, None]
        diff /= math.sqrt(np.mean(np.sum(diff ** 2, 0))) + EPS
        ir = diff
        if s["early_db"] > -39:
            span = {"hall": 0.02 + 0.08 * s["size"], "room": 0.006 + 0.025 * s["size"], "chamber": 0.01 + 0.045 * s["size"], "plate": 0.01}[kind]
            taps = {"hall": 18, "room": 12, "chamber": 14, "plate": 6}[kind]; er = np.zeros_like(ir)
            times = np.sort(rng.uniform(0.001, span, taps)); amps = rng.uniform(0.5, 1.0, taps) * np.exp(-times / (span * 1.2))
            for i, (tm, am) in enumerate(zip(times, amps)):
                j = int(tm * SR)
                if j < n: er[j, i % 2] += am * (1 if rng.random() > 0.3 else -1); er[j, 1 - i % 2] += 0.4 * am
            er = sosfilt(butter(1, 7000, "low", fs=SR, output="sos"), er, axis=0)
            er *= db(s["early_db"]) * math.sqrt(np.sum(ir[:int(0.08 * SR)] ** 2)) / (math.sqrt(np.sum(er ** 2)) + EPS) * 3
            ir = ir + er
    pre = int(s["predelay_ms"] * SR / 1000)
    if pre: ir = np.vstack([np.zeros((pre, 2)), ir])
    ir = sosfilt(butter(2, float(s["hp_hz"]), "high", fs=SR, output="sos"), ir, axis=0)
    ir = sosfilt(butter(2, float(min(s["lp_hz"], 0.45 * SR)), "low", fs=SR, output="sos"), ir, axis=0)
    m = ir.mean(1, keepdims=True); sd = (ir[:, :1] - ir[:, 1:]) / 2 * s["width"]; ir = np.hstack([m + sd, m - sd])
    ir = ir / (math.sqrt(np.mean(np.sum(ir ** 2, 0))) + EPS) * RV_LEVEL
    _IR[key] = ir; return ir


RV_LEVEL = 1.17  # wet level: freeverb's room (mix4's default reverb) at the same send, within 0.2 dB on noise


def convolve(x, ir):
    out = np.zeros((len(x) + len(ir) - 1, 2))
    for c in range(2): out[:, c] = oaconvolve(x[:, c], ir[:, c])
    return out


def reverb_wet(x, p, ctx):
    """the wet signal of a reverb over x (same length; tails beyond the end are dropped, loops get them via the 3-pass wrap)"""
    s = rv_spec(p)
    if s["kind"] == "freeverb":
        import pedalboard as pb
        return pb_run(lambda: pb.Reverb(room_size=float(p.get("room", 0.2) or 0.2), damping=float(p.get("damping") or 0.0), wet_level=1.0,
                                        dry_level=0.0, width=float(s["width"])), x)
    return convolve(x, make_ir(s))[:len(x)]


def delay_ir(p, ctx):
    D = int(round(float(p["beats"]) * ctx.beat)); fb = float(p["feedback"]); mode = p.get("mode", "simple")
    sos = np.vstack([butter(2, float(p["hp_hz"]), "high", fs=SR, output="sos"), butter(2, float(min(p["lp_hz"], 0.45 * SR)), "low", fs=SR, output="sos")])
    imp = np.zeros(2048); imp[0] = 1; h1 = sosfilt(sos, imp)
    K = 1; amp = 1.0
    while amp * fb > 1e-4 and K < 64 and (K + 1) * D < 20 * SR: amp *= fb; K += 1
    n = K * D + 8192; ir = np.zeros((n, 2)); rep = h1.copy(); amp = 1.0; spread = float(p.get("spread", 1.0))
    for k in range(1, K + 1):
        pos = k * D; e = min(n, pos + len(rep))
        if mode == "pingpong":
            side = 0 if k % 2 else 1; ir[pos:e, side] += amp * rep[:e - pos] * (0.5 + 0.5 * spread); ir[pos:e, 1 - side] += amp * rep[:e - pos] * (0.5 - 0.5 * spread)
        else: ir[pos:e, :] += amp * rep[:e - pos, None]
        rep = np.convolve(rep, h1)[:8192]; amp *= fb
    return ir


def delay_wet(x, p, ctx):
    if p.get("mode", "simple") == "simple":
        import pedalboard as pb
        import mix4
        y = pb_run(lambda: pb.Delay(delay_seconds=float(p["beats"]) * 60 / ctx.bpm, feedback=float(min(p["feedback"], 0.9)), mix=1.0), x)
        return sosfilt(mix4.eq_sos([{"type": "highpass", "hz": p["hp_hz"]}, {"type": "lowpass", "hz": p["lp_hz"]}]), y, axis=0)
    ir = delay_ir(p, ctx)
    if p.get("mode") == "pingpong":
        m = x.mean(1, keepdims=True); src = np.hstack([m, m])
    else: src = x
    return convolve(src, ir)[:len(x)]


# ---------- sidechain ducking ----------
CURVES = {"linear": lambda r: r, "fast": lambda r: r * r, "late": np.sqrt, "smooth": lambda r: r * r * (3 - 2 * r)}


def duck_gain_db(key, sc, ctx):
    """per-sample gain (dB, <= 0) that a key signal applies to its target"""
    k = key
    if sc.get("key_band"): k = band_of(k, *sc["key_band"])
    d = np.abs(k).max(1) if k.ndim == 2 else np.abs(k)
    if not d.any(): return np.zeros(len(d))
    lev = env_db(follow(d, 0.1, 10.0))
    thr = sc.get("threshold_db")
    if thr is None: thr = float(lev.max()) - 18.0
    kr = np.clip((lev - thr) / 6.0, 0, 1)
    h = int(float(sc.get("hold_ms", 30)) * SR / 1000) // 2 * 2
    if h > 0: kr = maximum_filter1d(kr, size=h + 1, origin=h // 2)
    r = ramp(kr, float(sc.get("attack_ms", 1)), float(sc.get("release_ms", 150)))
    return -float(sc.get("depth_db", 6)) * CURVES[sc.get("curve", "smooth")](np.clip(r, 0, 1))


def duck(y, gdb, band=None):
    if band:
        b = band_of(y, *band); return y - b + b * db(gdb)[:, None]
    return y * db(gdb)[:, None]


def duck_loop(y, key, sc, ctx):
    if ctx.loop:
        L = len(y); g = duck_gain_db(np.concatenate([key, key, key]), sc, Ctx(3 * L, ctx.bar, ctx.bpm))[L:2 * L]
        if sc.get("band"):
            b3 = band_of(np.concatenate([y, y, y]), *sc["band"])[L:2 * L]; return y - b3 + b3 * db(g)[:, None]
        return y * db(g)[:, None]
    return duck(y, duck_gain_db(key, sc, ctx), sc.get("band"))


# ---------- edits ----------
def edit_spec(e):
    sp = CK.EDITS[e["type"]]; return {**{k: s["d"] for k, s in sp.items()}, **e}


def fade(n, f, up=True):
    f = max(1, min(f, n)); g = np.ones(n); r = np.linspace(0, 1, f)
    if up: g[:f] = r
    else: g[-f:] = r[::-1]
    return g


def apply_edit(y, e, ctx, off=0):
    """one edit on y (n, 2), in place on a copy; off: samples added to every position (a loop's three-pass wrap)"""
    e = edit_spec(e); n = len(y); s = off + ctx.at(e["bar"]); Ls = int(round(float(e["beats"]) * ctx.beat)); t = e["type"]
    if t == "reverse":
        a = max(0, s - Ls); seg = y[s:min(n, s + Ls)].copy()
        if not len(seg) or a >= s: return y
        if e["reverb"]:
            src = np.vstack([seg, np.zeros((Ls, 2))])
            seg = reverb_wet(src, {"kind": "plate", "decay_s": float(e["decay_s"]), "predelay_ms": 0}, ctx)[:Ls]
        rev = seg[::-1][: s - a]; m = len(rev); env = (np.arange(1, m + 1) / m) ** 2
        pk = float(np.abs(rev).max()); ref = float(np.abs(y[s:min(n, s + Ls)]).max())
        if pk <= 0: return y
        y = y.copy(); y[s - m:s] += rev * env[:, None] * (ref / pk) * db(float(e["gain_db"])) * 0.7
        return y
    e0 = min(n, s + Ls)
    if s >= n or e0 <= s: return y
    y = y.copy(); L = e0 - s
    if t == "cut":
        f = max(1, min(int(float(e["fade_ms"]) * SR / 1000), L // 2)); lo = db(float(e["depth_db"])); g = np.full(L, lo)
        g[:f] = np.linspace(1, lo, f); g[-f:] = np.linspace(lo, 1, f)
        y[s:e0] *= g[:, None]
    elif t == "chop":
        env = pattern_env(L, e["pattern"], note_samples(e["step"], ctx), 1.0, float(e["smooth_ms"]), float(e["smooth_ms"]))
        fl = db(float(e["depth_db"])); y[s:e0] *= (fl + (1 - fl) * env)[:, None]
    elif t == "stutter":
        S = int(round(note_samples(e["slice"], ctx))); src = off + ctx.at(e["source_bar"]) if e.get("source_bar") else s
        seg = y[src:src + S].copy() if src + S <= n else None
        if seg is None or not len(seg): return y
        f = int(0.002 * SR); keep = max(f * 2, int(S * float(e["gate"])))
        out = np.zeros((L, 2))
        for j in range(int(math.ceil(L / S))):
            piece = seg
            if e["pitch_semis"]:
                r = 2 ** (float(e["pitch_semis"]) * j / 12); idx = np.arange(0, len(seg) - 1, r)
                piece = np.stack([np.interp(idx, np.arange(len(seg)), seg[:, c]) for c in range(2)], 1)
            piece = piece[:keep] * (fade(min(keep, len(piece)), f) * fade(min(keep, len(piece)), f, False))[:, None] * db(float(e["decay_db"]) * j)
            a = j * S; b = min(L, a + len(piece)); out[a:b] += piece[:b - a]
        y[s:e0] = out
    elif t == "scrub":
        y[s:e0] = scrub(y, s, L, e, ctx)
    elif t in ("tapestop", "tapestart"):
        u = np.arange(L) / L
        r = (1 - u) if e["curve"] == "linear" else (1 - u) ** 2 if t == "tapestop" else None
        if t == "tapestart": r = u if e["curve"] == "linear" else u ** 2
        if t == "tapestop": pos = s + np.r_[0, np.cumsum(r)[:-1]]
        else: pos = (s + L) - (np.cumsum(r[::-1])[::-1])
        pos = np.clip(pos, 0, n - 1); src = y.copy()
        seg = np.stack([np.interp(pos, np.arange(n), src[:, c]) for c in range(2)], 1)
        f = int(0.005 * SR)
        seg *= (fade(L, f, False) if t == "tapestop" else fade(L, f, True))[:, None]
        y[s:e0] = seg
    return y


def scrub(y, s, L, e, ctx):
    """a record scrubbed under a hand: the edit's span replaced by the target's own audio read at a moving position. One cycle's speed
    curve ([[0..1 of the cycle, speed], ...], 1 = normal, negative = backwards) repeats `repeats` times over the span; each cycle
    starts again at the record start (the edit's bar plus source_beats). follow: the pitch follows the speed (vinyl); hold: the
    position moves but the pitch and formants stay (short grains read at normal speed). fader: an optional cut pattern on step."""
    n = len(y); reps = int(e["repeats"]); C = max(1, int(round(L / reps)))
    pts = e.get("speed") or CK.SCRUB_MOTIONS[e["motion"]]
    u = np.arange(C) / C; sp = np.interp(u, [q[0] for q in pts], [q[1] for q in pts])
    rel = np.r_[0.0, np.cumsum(sp)[:-1]]; start = s + float(e["source_beats"]) * ctx.beat
    src = y.copy(); out = np.zeros((L, 2)); f = max(1, int(0.002 * SR)); xs = np.arange(n)
    for j in range(reps):
        a = j * C; b = min(L, a + C)
        if b <= a: break
        pos = np.clip(start + rel[:b - a], 0, n - 1)
        if e["mode"] == "follow":  # a record held still is silent, not a stuck sample: the level follows the speed near zero
            seg = np.stack([np.interp(pos, xs, src[:, c]) for c in range(2)], 1) * np.clip(np.abs(sp[:b - a]) / 0.3, 0, 1)[:, None]
        else:
            G = max(64, int(float(e["grain_ms"]) * SR / 1000)) // 2 * 2; H = G // 2; w = np.hanning(G); m = b - a
            seg = np.zeros((m + G, 2))
            for t0 in range(0, m, H):
                p0 = int(pos[min(t0, m - 1)]) - H; idx = np.clip(np.arange(p0, p0 + G), 0, n - 1)
                seg[t0:t0 + G] += src[idx] * w[:, None]
            seg = seg[:m]
        seg = seg * (fade(len(seg), f) * fade(len(seg), f, False))[:, None]
        out[a:b] = seg
    if e.get("fader"):
        env = pattern_env(L, e["fader"], note_samples(e["step"], ctx), 1.0, 1.0, 1.0); out *= env[:, None]
    return out * db(float(e["gain_db"]))


def apply_edits(y, edits, ctx):
    if not edits: return y
    if ctx.loop:
        L = len(y); y3 = np.concatenate([y, y, y])
        for e in edits: y3 = apply_edit(y3, e, ctx, off=L)
        return y3[L:2 * L]
    for e in edits: y = apply_edit(y, e, ctx)
    return y


# ---------- true-peak limiter ----------
def true_peak(x, os=4):
    return float(np.abs(resample_poly(x, os, 1, axis=0)).max()) if len(x) else 0.0


def tp_limit(x, ceiling_db=-1.0, release_ms=80.0, lookahead_ms=1.5, os=4, loop=False):
    """oversampled true-peak limiter: the gain needed at os times the rate, held over the look-ahead and ramped into it, instant
    attack, one-pole release; repeated until the os-times true peak is under the ceiling (at most 6 passes, then a static trim)"""
    if loop:
        L = len(x); return tp_limit(np.concatenate([x, x, x]), ceiling_db, release_ms, lookahead_ms, os, False)[L:2 * L]
    c = 10 ** (ceiling_db / 20); y = x; target = c * 0.98; W = max(1, int(lookahead_ms * SR / 1000)); ok = False
    for _ in range(6):
        up = np.abs(resample_poly(y, os, 1, axis=0)).max(1)[:len(y) * os]
        pk = np.maximum(up.reshape(-1, os).max(1), np.abs(y).max(1)) if len(up) == len(y) * os else np.abs(y).max(1)
        if pk.max() <= c: ok = True; break
        g = np.minimum(1.0, target / np.maximum(pk, EPS))
        g = minimum_filter1d(g, 2 * W + 1, mode="nearest")
        g = np.convolve(np.pad(g, (W // 2, W - W // 2), mode="edge"), np.ones(W + 1) / (W + 1), "valid")[:len(y)]
        g = follow(g, release_ms, 0.0, 1.0)  # rises (recovers) over release_ms, falls at once
        y = y * g[:, None]; target *= 0.99
    if not ok:
        t = true_peak(y, os)
        if t > c: y = y * (c / t)
    return y
