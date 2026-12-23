"""A small voice synthesizer for the voices parts (docs/SPEC-VOICES.md): a glottal source (additive harmonics with jitter
and shimmer) and breath noise, both shaped by vowel formants, then a processing chain (saturation, a resonant peak, a very short
room). It plays two things:
  vox units   short gated syllables for rhythmic figures: ho, ha, hu, huh (vox part, `unit()`): breath into voice, a little pitch
              scoop and fall, lowered formants on the rounded ones, an abrupt cutoff.
  talk notes  the talking instrument (talk part, `talk_note()`): a note of any length that starts as breath and turns voiced,
              holds a vowel or moves between two (ho-ha, ho-hu), or does a gesture: a mechanical chuckle, a rising tearing noise,
              a whisper.
Pitch is the written note, held almost flat (the source's own wobble is tiny): an instrument with a mouth, between a sampled voice
and a formant synth. Formants stay put when the pitch moves, so a figure transposes without turning into a chipmunk.
No words: only single vowels and breath; nothing here strings sounds into speech.
Deterministic: each note's random parts are seeded from the note (pitch, time, art), so a render repeats exactly.
Pure numpy and scipy (the tools venv)."""
import zlib
import numpy as np
from scipy.signal import lfilter, stft, istft

SR = 48000
CR = 400  # control rate (Hz) for the time-varying parameters

# vowel formants (Hz, bandwidth Hz), a man's voice; "o" sits between "oh" and "aw", "uh" is the closed vowel of "huh"
VOWELS = {
    "a":  [(730, 90), (1090, 110), (2440, 170), (3400, 250), (4300, 320)],
    "o":  [(560, 80), (880, 100), (2400, 160), (3300, 250), (4300, 320)],
    "u":  [(330, 70), (800, 100), (2250, 160), (3300, 250), (4300, 320)],
    "uh": [(620, 90), (1170, 110), (2400, 160), (3400, 250), (4300, 320)],
}


def formant_mag(f, fb):
    """magnitude of a cascade of two-pole resonators (each unity at 0 Hz) at frequencies f; fb: [(F, B)], arrays allowed"""
    m = np.ones_like(f, dtype=float)
    for F, B in fb:
        F = np.asarray(F, float); B = np.asarray(B, float)
        m = m * (F ** 2 + (B / 2) ** 2) / np.sqrt(((f - F) ** 2 + (B / 2) ** 2) * ((f + F) ** 2 + (B / 2) ** 2))
    return m


def vowel_path(c, va, vb=None, at=0.5, span=0.06):
    """per control frame formants [(F[c], B[c])]: vowel va, or va moving to vb centred at fraction `at` over `span` s"""
    A = np.array(VOWELS[va], float)
    if vb is None: return [(np.full(c, F), np.full(c, B)) for F, B in A]
    Bv = np.array(VOWELS[vb], float); t = np.arange(c) / CR; mid = at * c / CR
    w = np.clip((t - mid) / span + 0.5, 0, 1); w = w * w * (3 - 2 * w)
    return [(A[i, 0] + (Bv[i, 0] - A[i, 0]) * w, A[i, 1] + (Bv[i, 1] - A[i, 1]) * w) for i in range(len(A))]


def smooth_noise(rng, c, rate, amt):
    """a slow random wobble (control frames), about `rate` Hz, std `amt`"""
    k = max(1, int(CR / rate)); n = rng.standard_normal(c + 2 * k)
    y = np.convolve(n, np.hanning(2 * k + 1) / np.hanning(2 * k + 1).sum(), "same")[k:k + c]
    return y / (y.std() + 1e-9) * amt


def up(v, n):
    """control frames to n samples"""
    return np.interp(np.arange(n) / SR * CR, np.arange(len(v)), v)


def synth(n, f0, fmts, warp, voiced, noise, tilt, rng, sub=None):
    """n samples; per control frame: f0 (Hz), fmts [(F, B)], warp (formant scale), voiced and noise (linear gains), tilt (source
    slope exponent: amplitude 1/k**tilt); sub: optional subharmonic amount (roughness). Returns mono."""
    c = len(f0); fmin = max(40.0, f0.min()); K = int(min(11000, SR / 2 - 2000) // fmin)
    f0s = up(f0, n); ph = 2 * np.pi * np.cumsum(f0s) / SR; out = np.zeros(n)
    t_c = np.arange(c)
    for k in range(1, K + 1):
        fk = k * f0
        if fk.min() > SR / 2 - 1500: break
        a = formant_mag(fk / warp, fmts) * voiced / k ** tilt * (fk < SR / 2 - 1500)
        if a.max() < 1e-5: continue
        out += up(a, n) * np.sin(k * ph + rng.uniform(0, 2 * np.pi))
    if sub is not None and np.max(sub) > 0:  # a period-doubling growl: odd half-harmonics through the same formants
        for k in range(1, K // 2 + 1):
            fk = (k - 0.5) * f0; a = formant_mag(fk / warp, fmts) * voiced * sub / (k - 0.5) ** tilt * (fk < SR / 2 - 1500)
            if a.max() < 1e-5: continue
            out += up(a, n) * np.sin((k - 0.5) * ph + rng.uniform(0, 2 * np.pi))
    if np.max(noise) > 0:  # breath: white noise through the formants (a whispered vowel), frame by frame
        z = rng.standard_normal(n + 2048); nf = 1024; hop = 256
        f, tt, Z = stft(z, SR, nperseg=nf, noverlap=nf - hop)
        ci = np.clip((tt * CR).astype(int), 0, c - 1)
        F = [(Fi[ci][None, :], Bi[ci][None, :]) for Fi, Bi in fmts]
        g = formant_mag(f[:, None] / warp[ci][None, :], F) * noise[ci][None, :] * 0.06
        g *= np.where(f[:, None] > 400, 1.0, (f[:, None] / 400) ** 2)  # breath has little low end
        _, y = istft(Z * g, SR, nperseg=nf, noverlap=nf - hop); out += y[:n] if len(y) >= n else np.pad(y, (0, n - len(y)))
    return out


def biquad_peak(x, fc, q, db):
    A = 10 ** (db / 40); w = 2 * np.pi * fc / SR; al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x)


def highpass(x, fc):
    w = 2 * np.pi * fc / SR; q = 0.707; al = np.sin(w) / (2 * q); cw = np.cos(w)
    b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]; a = [1 + al, -2 * cw, 1 - al]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x)


def room(x, amt, seed=7):
    """a very short space: early reflections (5 to 31 ms, different on each side) and a 60 ms diffuse tail; mono in, stereo out"""
    rng = np.random.default_rng(seed); out = np.zeros((len(x) + int(0.08 * SR), 2)); out[:len(x)] += x[:, None]
    taps = [(5, 0.42, 0), (8, 0.38, 1), (11, 0.30, 0), (14, 0.28, 1), (19, 0.22, 0), (23, 0.2, 1), (27, 0.15, 0), (31, 0.13, 1)]
    for ms, g, ch in taps:
        d = int(ms / 1000 * SR); out[d:d + len(x), ch] += x * g * amt; out[d + 7:d + 7 + len(x), 1 - ch] += x * g * amt * 0.35
    ln = int(0.06 * SR); ir = rng.standard_normal((ln, 2)) * np.exp(-np.arange(ln) / (0.015 * SR))[:, None] * 0.05 * amt
    for ch in range(2):
        y = np.convolve(x, ir[:, ch])[:len(out)]; out[:len(y), ch] += y
    return out


def process(x, drive=2.2, peak=(1300, 3.0, 7.0), space=0.8, hp=110):
    """the processed voice: saturation (level kept), a resonant peak, a gentle high-pass, a very short room; mono in, stereo out"""
    r0 = np.sqrt(np.mean(x ** 2)) + 1e-12
    if drive > 1: x = np.tanh(drive * x / (np.abs(x).max() + 1e-12)) ; x = x * r0 / (np.sqrt(np.mean(x ** 2)) + 1e-12)
    if peak: x = biquad_peak(x, *peak)
    if hp: x = highpass(x, hp)
    return room(x, space) if space else np.stack([x, x], 1)


def seed_of(*a):
    return zlib.crc32(repr(a).encode())


def gate(x, fin=0.004, fout=0.006):
    fi, fo = int(fin * SR), int(fout * SR)
    if len(x) > fi + fo: x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo)
    return x


# ---------- vox units ----------
# unit: vowel, length (s), formant scale, source tilt, breath onset (s), scoop (cents at the start), fall (cents over the last 40 ms)
UNITS = {"ho": ("o", 0.20, 0.88, 0.85, 0.035, -60, -40), "ha": ("a", 0.18, 1.0, 0.7, 0.03, -50, -35),
         "hu": ("u", 0.16, 0.88, 1.0, 0.035, -50, -30), "huh": ("uh", 0.12, 0.85, 0.8, 0.012, -30, -60)}


def unit(name, hz, vel=0.8, seed=0, processed=True):
    """one vox syllable at pitch hz: stereo, unity-ish level (its loudest 50 ms near RMS 0.1 before velocity)"""
    v, L, warp, tilt, br, scoop, fall = UNITS[name]; rng = np.random.default_rng(seed)
    L = L * rng.uniform(0.93, 1.07); n = int(L * SR); c = int(L * CR) + 2; t = np.arange(c) / CR
    cents = scoop * np.exp(-t / 0.025) + fall * np.clip((t - (L - 0.04)) / 0.04, 0, 1) + smooth_noise(rng, c, 12, 6)
    f0 = hz * 2 ** (cents / 1200)
    vo = np.clip((t - br * 0.4) / max(br, 0.008), 0, 1) ** 1.5  # voice comes in after the breath
    no = np.clip(1 - (t - br * 0.6) / 0.02, 0.06, 1.0) * np.clip(t / 0.004, 0, 1)  # breath first, a little stays under the voice
    sh = 1 + smooth_noise(rng, c, 25, 0.05)
    wp = warp * (1 + 0.1 * (np.clip(t / 0.05, 0, 1) - 1)) * rng.uniform(0.97, 1.03)  # the mouth opens over the first 50 ms
    fm = vowel_path(c, v)
    x = synth(n, f0, fm, wp, vo * sh, no * 1.2, tilt, rng)
    x = gate(x / (np.abs(x).max() + 1e-9) * 0.3)
    y = process(x, drive=2.4, peak=(1250, 2.5, 6.0), space=0.9) if processed else np.stack([x, x], 1)
    return y * 10 ** (30 * np.log10(max(vel, 0.05) / 0.8) / 20)


# ---------- the talking instrument ----------
TALK_ARTS = ("ho", "hu", "ha", "huh", "hoha", "hohu", "breath", "chuckle", "tear")


def talk_note(art, hz, dur, vel=0.8, seed=0):
    """one talk note, `dur` seconds (gated hard at the end): stereo"""
    rng = np.random.default_rng(seed); dur = max(0.06, dur); n = int(dur * SR); c = int(dur * CR) + 2; t = np.arange(c) / CR
    art = {"legato": "ho"}.get(art, art)
    jit = smooth_noise(rng, c, 8, 4); sh = 1 + smooth_noise(rng, c, 20, 0.04)
    br = 0.05 if art != "huh" else 0.015
    vo = np.clip((t - br * 0.3) / br, 0, 1) ** 1.5; no = np.clip(1 - (t - br * 0.7) / 0.03, 0.08, 1.0) * np.clip(t / 0.005, 0, 1)
    scoop = -40 * np.exp(-t / 0.03); f0 = hz * 2 ** ((scoop + jit) / 1200); warp = np.full(c, 0.9) * (1 + 0.08 * (np.clip(t / 0.06, 0, 1) - 1))
    tilt, sub, drive, space = 0.8, None, 2.6, 0.8
    if art in ("ho", "hu", "ha", "huh"): fm = vowel_path(c, {"ho": "o", "hu": "u", "ha": "a", "huh": "uh"}[art])
    elif art == "hoha": fm = vowel_path(c, "o", "a", at=0.5, span=min(0.08, dur / 3))
    elif art == "hohu": fm = vowel_path(c, "o", "u", at=0.5, span=min(0.08, dur / 3))
    elif art == "breath":  # a whispered "ho": breath through the vowel, no voice
        fm = vowel_path(c, "o"); vo = np.zeros(c); no = np.clip(t / 0.03, 0, 1) * np.clip((dur - t) / 0.05, 0, 1) * 1.4; drive = 1.0
    elif art == "chuckle":  # a low mechanical chuckle: pulses (9 rising to 13 a second), each its own mouth shape
        rate = 9 + 4 * t / max(dur, 0.1); phs = np.cumsum(rate / CR); pulse = (phs % 1.0)
        env = np.clip(pulse / 0.08, 0, 1) * np.clip((0.55 - pulse) / 0.2, 0, 1)
        idx = phs.astype(int); w = (rng.uniform(0.8, 1.12, idx.max() + 2))[idx]; warp = 0.85 * w
        fm = [(F * (1 + 0.15 * np.sin(2 * np.pi * 1.3 * t)), B) for F, B in vowel_path(c, "uh")]
        vo = vo * env; no = no * 0.3 + env * 0.15; sub = 0.5 * np.ones(c); tilt = 0.9; drive = 3.2
    elif art == "tear":  # rising, tearing: the pitch climbs an octave, the voice roughens and breaks into noise
        p = np.clip(t / dur, 0, 1); f0 = hz * 2 ** ((12 * p ** 1.6 * 100 + jit * (1 + 6 * p)) / 1200)
        rough = 1 + (0.25 + 0.6 * p) * np.sin(2 * np.pi * (35 + 40 * p) * t + rng.uniform(0, 6))
        fm = vowel_path(c, "uh", "a", at=0.6, span=dur * 0.5); warp = 0.9 + 0.35 * p; vo = vo * rough * (1 - 0.4 * p)
        no = no * 0.3 + 0.08 + 1.4 * p ** 2; sub = 0.4 * p; tilt = 0.75 - 0.25 * p; drive = 4.5
    else: raise ValueError(f"talk art {art}")
    x = synth(n, f0, fm, warp, vo * sh, no, tilt, rng, sub)
    x = gate(x / (np.abs(x).max() + 1e-9) * 0.3, 0.004, 0.005)
    y = process(x, drive=drive, peak=(1150, 2.2, 6.0), space=space)
    return y * 10 ** (30 * np.log10(max(vel, 0.05) / 0.8) / 20)


# ---------- recorded voices: pitch tracking, flattening and formant shifting (TD-PSOLA) ----------
def track_f0(x, lo, hi, hop=0.005, win=0.03):
    """f0 per hop (Hz, NaN where unvoiced) by normalised autocorrelation, searched only between lo and hi Hz"""
    w = int(win * SR); h = int(hop * SR); out = []
    for i in range(0, max(1, len(x) - w), h):
        s = x[i:i + w] * np.hanning(w); r = np.correlate(s, s, "full")[w - 1:]
        if r[0] <= 1e-9: out.append(np.nan); continue
        r = r / r[0]; a, b = int(SR / hi), min(int(SR / lo) + 1, w - 2); L = a + int(np.argmax(r[a:b]))
        if r[L] < 0.45: out.append(np.nan); continue
        y0, y1, y2 = r[L - 1], r[L], r[L + 1]; d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
        out.append(SR / (L + d))
    return np.array(out)


def fill(f, default):
    f = f.copy(); ok = ~np.isnan(f)
    if not ok.any(): return np.full_like(f, default)
    return np.interp(np.arange(len(f)), np.nonzero(ok)[0], f[ok])


def varispeed(x, ratio):
    """reads x with a time-varying speed ratio (per sample array, >1 faster and higher)"""
    pos = np.concatenate([[0], np.cumsum(ratio[:-1])]); pos = pos[pos < len(x) - 1]
    return np.interp(pos, np.arange(len(x)), x)


def flatten(x, target, keep=0.25, lo=150, hi=900):
    """retunes a voiced take to `target` Hz and squeezes its pitch movement to `keep` of what it was (varispeed: formants move by
    the same small amounts)"""
    f = track_f0(x, lo, hi); med = np.nanmedian(f) if np.isfinite(f).any() else target; f = fill(f, med)
    want = target * (f / med) ** keep; r = np.repeat(want / f, int(0.005 * SR)); r = np.concatenate([r, np.full(max(0, len(x) - len(r)), r[-1])])[:len(x)]
    return varispeed(x, r)


def psola(x, hz, pitch=1.0, formant=1.0):
    """TD-PSOLA on a take whose pitch is near-constant at hz: pitch scaled by `pitch`, formants by `formant` (an array per output
    period allowed, for a mouth that moves), duration kept"""
    P = SR / hz
    out = np.zeros(len(x) + int(4 * P)); Pout = P / pitch; t = 0.0; j = 0
    nper = int(len(x) / Pout) + 2
    fw = np.full(nper, float(formant)) if np.isscalar(formant) else np.interp(np.arange(nper), np.arange(len(formant)), np.asarray(formant, float))
    while t < len(x) - 2 * P and j < nper:
        c = int(round(t / P) * P)  # nearest input period mark
        w = fw[j]; g0 = int(2 * P / w) // 2 * 2 + 2  # a grain long enough that, resampled by w, it spans two periods
        a = c - g0 // 2
        if a < 0 or a + g0 > len(x): t += Pout; j += 1; continue
        g = x[a:a + g0]
        if w != 1.0: g = np.interp(np.arange(0, g0 - 1, w), np.arange(g0), g)
        g = g * np.hanning(len(g)); o = int(round(t)) - len(g) // 2
        if o >= 0 and o + len(g) <= len(out): out[o:o + len(g)] += g
        t += Pout; j += 1
    return out[:len(x)]


def roughen(x, hz, rate=11.0, depth=0.16, seed=3):
    """a rougher, quickly changing mouth: formants wobble by +-depth at about `rate` Hz, grain by grain (pitch kept)"""
    rng = np.random.default_rng(seed); n = int(len(x) / (SR / hz)) + 4; t = np.arange(n) / hz
    w = 1 + depth * (0.7 * np.sin(2 * np.pi * rate * t + rng.uniform(0, 6)) + 0.3 * rng.uniform(-1, 1, n))
    return psola(x, hz, 1.0, w)


def stretch(seg, hz_seg, hz, n, formant=1.0, segb=None, wb=None, rate=0.35, seed=0, jit=0.0, shim=0.0, dip=0.0):
    """a sustained vowel `n` samples long at `hz` from a short steady segment (flattened to hz_seg): TD-PSOLA grains taken from
    the segment, walking back and forth through it at `rate` of real time (so it keeps a little life), re-spaced at the new
    pitch; formants scaled by `formant`. segb, wb: a second vowel and its weight per output period (0..1), for a mouth that moves
    from one vowel to the other (grains crossfaded).
    A rougher throat (all 0 by default, which renders the plain throat): hz may be an array (Hz per output sample) for a
    moving pitch; jit: random period-to-period jitter (fraction of the period); shim: random grain-to-grain level change (fraction);
    dip: period doubling, every other grain this much quieter (a subharmonic an octave down, as in a strained or fried voice)."""
    rng = np.random.default_rng(seed); P = SR / hz_seg; hza = None if np.isscalar(hz) else np.asarray(hz, float)
    Pout = SR / (hz if hza is None else float(hza.min())); out = np.zeros(n + int(4 * Pout))
    g0 = int(2 * P / formant) // 2 * 2 + 2; marks = lambda s: np.arange(g0 // 2 + 1, len(s) - g0 // 2 - 1, P)
    ma = marks(seg); mb = marks(segb) if segb is not None else None; t = 0.0; j = 0; pos = rng.uniform(0, 1); d = 1
    def grain(s, m, frac):
        c = int(round(m[min(len(m) - 1, int(frac * (len(m) - 1)))])); g = s[c - g0 // 2:c - g0 // 2 + g0]
        if formant != 1.0: g = np.interp(np.arange(0, g0 - 1, formant), np.arange(g0), g)
        return g * np.hanning(len(g))
    while t < n:
        g = grain(seg, ma, pos)
        if segb is not None:
            w = wb[min(j, len(wb) - 1)]
            if w > 0: gb = grain(segb, mb, pos); m = min(len(g), len(gb)); g = g[:m] * (1 - w) + gb[:m] * w
        if shim or dip: g = g * (1 + shim * rng.uniform(-1, 1)) * (1 - dip * (j % 2))
        o = int(round(t)) - len(g) // 2
        if o >= 0: out[o:o + len(g)] += g[:max(0, len(out) - o)]
        if hza is not None: Pout = SR / hza[min(len(hza) - 1, int(t))]
        t += Pout * (1 + jit * rng.uniform(-1, 1)) if jit else Pout; j += 1; pos += d * rate * Pout / (len(seg) - g0)
        if pos >= 1: pos, d = 2 - pos, -1
        elif pos <= 0: pos, d = -pos, 1
    return out[:n]


# ---------- a throat (growled source, pulsed breath, a second voice) ----------
def granular(x, n, seed=0, glen=0.06, lo=0.1, hi=0.9):
    """a texture n samples long from the steady middle (lo..hi of its length) of a recording: Hann grains of about glen s at
    random places, half overlapping (keeps the source's grain and roughness, no pitch of its own imposed)"""
    rng = np.random.default_rng(seed); g = int(glen * SR) // 2 * 2; h = g // 2; out = np.zeros(n + g); w = np.hanning(g)
    a, b = int(lo * len(x)), max(int(lo * len(x)) + g + 1, int(hi * len(x)) - g)
    for o in range(0, n, h):
        st = int(rng.integers(a, b)); out[o:o + g] += x[st:st + g] * w
    return out[:n]


def pulses(n, hz, depth=0.6, jit=0.04, seed=0, width=0.35):
    """a glottal pulse envelope at hz (scalar or per-sample array), each pulse a raised cosine `width` of its period, the period
    jittered: 1 - depth between pulses, 1 at their peaks. Multiplying noise by it gives breath pulsed by the voice (aspiration)."""
    rng = np.random.default_rng(seed); hza = np.full(n, float(hz)) if np.isscalar(hz) else np.asarray(hz, float)[:n]
    env = np.zeros(n); t = 0.0
    while t < n:
        P = SR / hza[min(n - 1, int(t))] * (1 + jit * rng.uniform(-1, 1)); L = max(4, int(width * P)); o = int(t)
        seg = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(L) / L); m = min(L, n - o); env[o:o + m] = np.maximum(env[o:o + m], seg[:m]); t += P
    return 1 - depth + depth * env


def lowpass(x, fc, q=0.707):
    w = 2 * np.pi * fc / SR; al = np.sin(w) / (2 * q); cw = np.cos(w)
    b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]; a = [1 + al, -2 * cw, 1 - al]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x)


def throat(x, drive, peak=(800, 1.2, 3.0), lp=5500, space=0.7, hp=90):
    """the throat's chain: saturation (drive: scalar or per-sample array, level kept), a broad low-mid peak, a gentle top roll-off,
    a very short room; mono in, stereo out"""
    r0 = np.sqrt(np.mean(x ** 2)) + 1e-12; d = np.asarray(drive, float); x = x / (np.abs(x).max() + 1e-12)
    x = np.tanh(d * x) / np.tanh(np.maximum(d, 1e-3)); x = x * r0 / (np.sqrt(np.mean(x ** 2)) + 1e-12)
    if peak: x = biquad_peak(x, *peak)
    if lp: x = lowpass(x, lp)
    if hp: x = highpass(x, hp)
    return room(x, space) if space else np.stack([x, x], 1)


def mouth(x, fc):
    """a time-varying low-pass (fc: Hz per sample) as an STFT mask: a mouth opening and closing"""
    nf, hop = 512, 64; f, t, Z = stft(x, SR, nperseg=nf, noverlap=nf - hop)
    c = np.interp(t * SR, np.arange(len(fc)), fc); m = 1 / np.sqrt(1 + (f[:, None] / c[None, :]) ** 4)
    _, y = istft(Z * m, SR, nperseg=nf, noverlap=nf - hop); return y[:len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))


def nrm(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)
