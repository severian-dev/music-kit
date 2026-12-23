"""Electronic kicks, snares and claps: drum hits a writer swaps in for existing `drums` rows (same bar, beat and velocity, another
hit name). Registered into electro4's tables (end of electro4.py), so they play in any kit; the writer's sheet is docs/SPEC-DRUMS5.md.
Everything is synthesized here in numpy (no recordings). Each hit is a parameter set over two engines (kick, snare/clap), so a new
variant is one dict line: see KICKS and SNARES. Velocity: brighter when harder (more click, crack and noise), 4 round robins
(other noise, pitch within 0.4 %). Kicks and snares are monophonic per name (a new hit cuts its own last tail, as electro4's kick).
usage (tools venv):  drums5.py audition <out dir>     one wav per hit (vel 0.4, 0.6, 0.8, 1.0, a second apart), electro4's levels,
                                                      and lineup-kicks.wav, lineup-snares.wav (electro4's kick or snare2 first)
                     drums5.py curve <hit>            the kick's pitch curve and level, every 10 ms"""
import os, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 1  # bump after a change to any sound, and delete their "hit:electro:<name>" entries from cal4*.json


# ---------- building blocks (own copies, so electro4's edits don't move these sounds) ----------
def _t(sec): return np.arange(int(round(sec * SR))) / SR
def _f(kind, f, order=2): return butter(order, f, kind, fs=SR, output="sos")
def bp(x, lo, hi, order=2): return sosfilt(_f("bandpass", [lo, min(hi, SR * 0.45)], order), x, axis=0)
def hp(x, f, order=2): return sosfilt(_f("highpass", f, order), x, axis=0)
def lp(x, f, order=2): return sosfilt(_f("lowpass", min(f, SR * 0.45), order), x, axis=0)
def norm(x): return x / (np.abs(x).max() + 1e-12)
def ex(t, tau, t0=0.0): return np.where(t >= t0, np.exp(-np.maximum(t - t0, 0) / max(tau, 1e-6)), 0.0)
def db(v): return 10 ** (np.asarray(v) / 20)


def st(l, r=None):
    r = l if r is None else r; n = max(len(l), len(r)); y = np.zeros((n, 2)); y[:len(l), 0] = l; y[:len(r), 1] = r; return y


def sat(x, drive_db):
    """soft saturation: drive_db of gain into tanh, level kept; 0 bypasses it (clean), and any positive value is already a soft clip
    (0.8 dB: gentle grit, 6 dB: clipped, 12 dB: hard)"""
    if drive_db <= 0: return x
    d = db(drive_db); return np.tanh(d * x) / np.tanh(d)


def pitch_curve(t, f0, f1, sweep, curve=2.0, hold=0.0, ptau=0.0):
    """Hz per sample: f0 held for `hold` s, then a fall to f1 over `sweep` s, straight in log pitch at curve 1, faster early at curve
    > 1 (the remaining octaves go as (1 - u)^curve, u the share of the sweep gone), f1 after. With ptau > 0 instead: a fall toward f1
    that never quite ends, the remaining octaves shrinking as exp(-t / ptau)"""
    if ptau > 0: return f1 * (f0 / f1) ** np.exp(-np.maximum(t - hold, 0) / ptau)
    u = np.clip((t - hold) / max(sweep, 1e-6), 0, 1)
    return f1 * (f0 / f1) ** ((1 - u) ** curve)


def level_env(t, hold, tau, attack=0.0005, rel=0.0):
    """1 after `attack` s until `hold` s, then exp decay (tau s); with rel > 0 also a smooth (half-cosine) fade to zero over rel s
    from `hold` (a decay that speeds up toward its end)"""
    e = np.clip(t / max(attack, 1e-6), 0, 1) * np.where(t < hold, 1.0, np.exp(-(t - hold) / max(tau, 1e-6)))
    if rel > 0: e = e * (0.5 + 0.5 * np.cos(np.pi * np.clip((t - hold) / rel, 0, 1)))
    return e


def tail_cut(t, L, ms=4.0):
    """smooth to zero over the last ms"""
    return np.clip((L - t) / (ms / 1000), 0, 1)


def room(x, rng, length, tau, predelay=0.008, lo=400, hi=9000, corr=0.6):
    """a small synthetic room on a mono signal: decaying noise impulse responses (one per side, sharing `corr` of their noise, so the
    tail stays near the centre), band-limited; returns stereo, the wet signal only"""
    t = _t(length); env = np.exp(-t / tau) * np.clip(t / 0.004, 0, 1)
    common = rng.standard_normal(len(t)); out = []
    for k in range(2):
        n = corr * common + np.sqrt(1 - corr ** 2) * rng.standard_normal(len(t))
        ir = bp(n, lo, hi) * env; ir = np.concatenate([np.zeros(int(predelay * SR)), ir]); ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12
        out.append(fftconvolve(x, ir)[:len(x) + len(ir) - 1])
    return st(*out)


# ---------- the kick engine ----------
# Parameters (seconds, Hz, dB):
#   f0, f1, sweep, curve, hold, ptau: the pitch curve (pitch_curve above)
#   attack, body, tau, rel: the body's level: rising over `attack`, full until `body`, then exp decay with time constant tau, and with
#         rel > 0 a smooth fade to zero over rel s from `body` (level_env above)
#   sub, sub_tau: a sub tail after the body at f1, `sub` (0..1) of full level, decaying with sub_tau (0 = none)
#   click: level of a short noise click (0..1, at vel 0.8), click_band (lo, hi Hz), click_tau
#   knock: level of a fixed-pitch knock at knock_hz lasting knock_ms (a "thock" under the click; 0 = none)
#   drive: dB into a soft clipper on the body (0 = clean sine, see sat), lp: low-pass after the drive (keeps its overtones down; 0 = none)
#   len: the sound's length (s)
K_DEFAULT = dict(f0=255, f1=46, sweep=0.20, curve=2.0, hold=0.0, ptau=0.070, attack=0.012, body=0.135, tau=0.10, rel=0.15, sub=0.0, sub_tau=0.2,
                 click=4.0, click_band=(400, 2200), click_tau=0.003, knock=0.0, knock_hz=170, knock_ms=12, drive=0.0, lp=0, len=0.40)


def kick_voice(p, v, rng):
    p = {**K_DEFAULT, **p}; L = p["len"]; t = _t(L); j = 1 + 0.004 * (rng.random() - 0.5) * 2; b = (v / 0.8)
    f = pitch_curve(t, p["f0"] * j * (1 + 0.02 * (b - 1)), p["f1"] * j, p["sweep"], p["curve"], p["hold"], p["ptau"])
    ph = np.cumsum(f) / SR; body = np.sin(2 * np.pi * ph)
    env = level_env(t, p["body"], p["tau"], p["attack"], p["rel"])
    if p["sub"] > 0: env = np.maximum(env, p["sub"] * level_env(t, p["body"], p["sub_tau"]))
    body = sat(body, p["drive"] * (0.85 + 0.15 * b)) * env
    if p["lp"]: body = lp(body, p["lp"], 2)
    n = rng.standard_normal(len(t)); top = np.zeros(len(t))
    if p["click"] > 0:
        lo, hi = p["click_band"]; top += p["click"] * b ** 0.9 * norm(bp(n, lo, hi)) * ex(t, p["click_tau"])
    if p["knock"] > 0:
        km = p["knock_ms"] / 1000; top += p["knock"] * b ** 0.7 * np.sin(2 * np.pi * p["knock_hz"] * j * t) * np.where(t < km, 1.0, ex(t, km * 0.5, km))
    y = (body + top) * tail_cut(t, L)
    return st(y)


# ---------- the snare and clap engine ----------
# Parameters (seconds, Hz, dB; levels are 0..1 at vel 0.8):
#   body: level of the pitched centre; f0, f1, sweep, curve, hold: its pitch curve; b_att, b_hold, b_tau: its level (rising over
#         b_att, full until b_hold, then exp decay); mode2: level of a second shell mode at mode_ratio times the pitch (a hollow, drum-like body)
#   crack: level of the noise crack (crack_band, decay crack_tau); snap: level of a very short bright click (2 to 8 kHz, 1.5 ms);
#         mid: level of a low-mid noise thwack (mid_band, decay mid_tau)
#   tail: level of the noise tail ("wires", tail_band), starting tail_at s in, held to tail_hold s, then decaying with tail_tau
#   claps: number of clap bursts (0 = none), clap_gap (s between them), clap: their level, clap_band; clap_tail: the last burst's
#         ring (decay s)
#   room: wet level of a small room (room_len s, decay room_tau s): the space a snare leaves behind it
#   drive: dB into a soft clipper on the dry hit; width: the noise's left/right difference (0 = mono, 1 = fully apart); len: length
S_DEFAULT = dict(body=0.3, f0=300, f1=205, sweep=0.035, curve=1.0, hold=0.012, b_att=0.008, b_hold=0.072, b_tau=0.014, mode2=0.25,
                 mode_ratio=1.62, crack=2.0, crack_band=(1000, 10000), crack_tau=0.006, snap=0.6, mid=0.9, mid_band=(400, 1600), mid_tau=0.015,
                 tail=0.75, tail_band=(600, 14000), tail_tau=0.17, tail_at=0.004, tail_hold=0.11,
                 claps=0, clap_gap=0.009, clap=1.4, clap_band=(900, 2600), clap_tail=0.06,
                 room=0.3, room_len=0.6, room_tau=0.16, drive=1.5, width=0.6, len=0.70)


def snare_voice(p, v, rng):
    p = {**S_DEFAULT, **p}; L = p["len"]; t = _t(L); j = 1 + 0.004 * (rng.random() - 0.5) * 2; b = v / 0.8; nb = b ** 0.6
    f = pitch_curve(t, p["f0"] * j * (1 + 0.02 * (b - 1)), p["f1"] * j, p["sweep"], p["curve"], p["hold"])
    ph = np.cumsum(f) / SR; benv = level_env(t, p["b_hold"], p["b_tau"], p["b_att"])
    body = p["body"] * (np.sin(2 * np.pi * ph) + p["mode2"] * np.sin(2 * np.pi * p["mode_ratio"] * ph + 0.7)) * benv
    # the right side's noise shares sqrt(1 - width^2) of the left's (width 0: mono noise)
    n0 = rng.standard_normal(len(t)); n1 = rng.standard_normal(len(t)); nside = p["width"] * n1 + np.sqrt(max(0.0, 1 - p["width"] ** 2)) * n0
    out = []
    for k, nn in enumerate((n0, nside)):
        lo, hi = p["crack_band"]; crack = p["crack"] * nb * norm(bp(nn, lo, hi)) * ex(t, p["crack_tau"]) * np.clip(t / 0.0007, 0, 1)
        snap = p["snap"] * b * norm(bp(nn, 2000, 8000)) * ex(t, 0.0015)
        mlo, mhi = p["mid_band"]; mid = p["mid"] * nb * norm(bp(nn, mlo, mhi)) * ex(t, p["mid_tau"]) * np.clip(t / 0.001, 0, 1)
        tlo, thi = p["tail_band"]; th = max(p["tail_hold"], p["tail_at"])
        tail = p["tail"] * nb * norm(bp(nn, tlo, thi)) * np.where(t < th, 1.0, ex(t, p["tail_tau"], th)) * np.clip((t - p["tail_at"]) / 0.003, 0, 1)
        clap = np.zeros(len(t))
        if p["claps"]:
            clo, chi = p["clap_band"]; cn = norm(bp(nn, clo, chi))
            ons = np.cumsum([0.0] + [p["clap_gap"] * (0.85 + 0.3 * rng.random()) for _ in range(p["claps"] - 1)])
            e = sum((0.8 + 0.2 * rng.random()) * ex(t, 0.0035, o) for o in ons) + 0.5 * ex(t, p["clap_tail"], ons[-1] + 0.003)
            clap = p["clap"] * nb * cn * e
        out.append(sat(body + crack + snap + mid + clap, p["drive"]) + tail)
    dry = st(*out)
    if p["room"] > 0:
        wet = room(dry.mean(1), rng, p["room_len"], p["room_tau"])[:len(t)]
        dry = dry + p["room"] * wet * (np.abs(dry).max() / (np.abs(wet).max() + 1e-12)) * 0.5
    return dry * tail_cut(t, L)[:, None]


# ---------- the hits ----------
def _k(**kw):
    """a kick on a plain sweep (pitch_curve's curve, no ptau), an instant attack, no fade, a little drive unless
    given"""
    return {"ptau": 0.0, "attack": 0.0005, "rel": 0.0, "drive": 0.8, **kw}


# kicks: (parameters, words for the writer, the hits it replaces)
KICKS = {
    "kfall": (dict(), "a dance drop kick: a clean low sine falling through 167 Hz at 20 ms, 121 at 40, 95 at 60, 69 at 100, 56 at 150 and 51 at 200 ms; full level to 135 ms, then fading faster and faster (gone by 250 ms); a short 0.4 to 2.2 kHz click", "kick"),
    "kfallknock": (dict(knock=0.45, knock_hz=165, knock_ms=10, click=5.5), "kfall with a harder thock on the attack (a 165 Hz knock for 10 ms) and more click: more knock in a dense mix", "kick"),
    "kfallshort": (dict(body=0.09, tau=0.030, rel=0.07, len=0.25), "kfall cut short: the same fall, full to 90 ms and gone by 140 ms, for 16th-note kick rolls and fast bursts", "kick"),
    "kfalllong": (dict(body=0.18, tau=0.10, rel=0.0, sub=0.35, sub_tau=0.18, len=0.80), "kfall with a longer body (full to 180 ms) and a sub tail near 46 Hz, gone by about 420 ms: a longer boom for half-time and sparse drops", "kick"),
    "kfalldrive": (dict(drive=9.0, lp=900, click=5.0), "kfall driven (9 dB into a soft clipper, low-passed at 900 Hz): the same fall with buzzing overtones that cut through distorted bass", "kick"),
    "kfallhi": (dict(f0=300, f1=55, ptau=0.055, body=0.11, rel=0.13, click=5.0), "a quicker, higher kfall: from 300 Hz through 179 Hz at 20 ms, 97 at 60, 72 at 100, settling near 57 Hz; gone by 200 ms; more punch, less sub", "kick"),
    "kfalldeep": (dict(f0=220, f1=40, ptau=0.090, body=0.16, rel=0.17, len=0.45), "a deeper, slower kfall: from 220 Hz through 157 Hz at 20 ms, 96 at 60, 70 at 100, 48 at 200 ms; full to 160 ms, gone by 270 ms", "kick"),
    # the rest of the family, tight to long
    "khouse": (_k(f0=170, f1=52, sweep=0.06, curve=1.5, body=0.10, tau=0.040, click=2.5, click_band=(1500, 6000), click_tau=0.0015, len=0.35), "a tight house kick: 170 to 52 Hz in 60 ms, then a steady 52 Hz body, full to 100 ms and gone by about 200 ms; a bright tick on top", "kick"),
    "ktight": (_k(f0=150, f1=55, sweep=0.035, curve=1.5, body=0.06, tau=0.025, click=3.0, click_band=(1500, 7000), click_tau=0.0012, len=0.20), "the shortest: 150 to 55 Hz in 35 ms, gone by 120 ms; a dry, tight thump for busy patterns", "kick"),
    "kpunch": (_k(f0=320, f1=60, sweep=0.045, curve=2.0, body=0.08, tau=0.035, knock=0.5, knock_hz=190, knock_ms=8, click=4.0, click_band=(800, 4000), drive=4.0, lp=2500, len=0.30), "a punchy techno kick: a fast fall from 320 Hz to 60 Hz in 45 ms, a hard knock and click, lightly driven", "kick"),
    "k808": (_k(f0=120, f1=48, sweep=0.05, curve=1.5, body=0.05, tau=0.06, sub=0.85, sub_tau=0.35, click=1.5, len=1.20), "an 808-style kick: a short drop from 120 Hz to a long 48 Hz sub tail ringing about a second", "kick"),
    "kboom": (_k(f0=180, f1=36, sweep=0.55, curve=1.6, body=0.35, tau=0.18, sub=0.0, click=2.0, knock=0.3, knock_hz=150, drive=3.0, lp=600, len=1.20), "a long falling boom: 180 Hz sliding down to 36 Hz over 550 ms, about a second long; for big landings and half-time hits", "kick, impact"),
    "kboomdrive": (_k(f0=200, f1=38, sweep=0.45, curve=1.6, body=0.30, tau=0.14, click=3.0, knock=0.4, knock_hz=160, drive=12.0, lp=1200, len=1.00), "kboom driven hard: the long fall with a distorted growl in its overtones", "kick, impact"),
}
SNARES = {
    "snap": (dict(), "a broken-beat snare: a solid pitched centre falling from 300 Hz to 205 Hz over its first 45 ms, held to about 80 ms then gone; a noise crack and low-mid thwack that drop 8 dB in 20 ms; a bright noise tail held about 9 dB down to 110 ms, then fading (20 dB down by about 0.3 s); a small, nearly central room behind it", "snare, snare2"),
    "snapshort": (dict(tail=0.6, tail_hold=0.03, tail_tau=0.04, room=0.10, room_len=0.20, room_tau=0.05, len=0.30), "snap with the tail cut short: the same centre and crack, gone by about 0.15 s; for rolls and busy broken beats", "snare, snare2"),
    "snaplong": (dict(tail=0.8, tail_hold=0.15, tail_tau=0.30, room=0.45, room_len=1.0, room_tau=0.30, len=1.10), "snap with a long tail: the bright noise and room trailing for about 0.8 s; the big, spacious crack for half-time drops and the first hit of a section", "snare, snare2"),
    "snapdry": (dict(room=0.0, tail=0.6, tail_hold=0.05, tail_tau=0.07, len=0.40), "snap with no room at all: centre, crack and a short noise tail (about 0.2 s); dry and close", "snare, snare2"),
    "snaphard": (dict(crack=2.8, snap=0.9, drive=6.0, body=0.4, tail=0.8), "snap hit harder: more crack, the centre and crack pushed into the clipper (6 dB); cuts through a distorted wall", "snare, snare2"),
    "snaplow": (dict(f0=290, f1=155, sweep=0.02, hold=0.004, b_hold=0.045, b_tau=0.012, body=0.45, crack=1.6, tail=0.6, tail_hold=0.05, tail_tau=0.10, room=0.15, width=0.3, len=0.50), "a second, in-between snare: a lower, shorter centre falling from 290 Hz to 155 Hz in 25 ms, gone by about 70 ms, a shorter tail; for the in-between hits", "snare2, lowtok"),
    "snapnoise": (dict(body=0.12, mode2=0.0, mid=0.4, crack=2.4, crack_tau=0.010, tail=0.9, tail_band=(1800, 14000), room=0.15, len=0.60), "mostly noise: a drum-machine noise snare with only a little 205 Hz centre; bright and hissy", "snare"),
    "snaptight": (dict(f0=320, f1=230, sweep=0.02, b_hold=0.035, b_tau=0.008, crack_tau=0.004, tail=0.4, tail_hold=0.02, tail_tau=0.03, room=0.0, snap=0.9, len=0.20), "a very short, high electronic snap: centre 320 to 230 Hz, everything gone by about 100 ms", "snare, rim"),
    # claps and clap-snares
    "snapclap": (dict(claps=3, clap_tail=0.05), "snap layered with a three-burst clap over its first 20 ms: the explosive clap and snare in one hit", "snare"),
    "snapclaplong": (dict(claps=3, clap_tail=0.08, tail=0.8, tail_hold=0.15, tail_tau=0.30, room=0.45, room_len=1.0, room_tau=0.30, len=1.10), "snapclap with the long tail and room (about 0.8 s)", "snare"),
    "eclap": (dict(body=0.0, mode2=0.0, mid=0.2, crack=0.4, snap=0.3, claps=4, clap=1.0, clap_tail=0.09, tail=0.15, tail_hold=0.0, tail_tau=0.06, room=0.20, room_len=0.4, room_tau=0.10, drive=2.0, width=0.4, len=0.45), "an electronic hand clap: four bursts about 9 ms apart, a 90 ms ring and a little room; no pitched centre", "clap"),
    "eclapshort": (dict(body=0.0, mode2=0.0, mid=0.2, crack=0.4, snap=0.3, claps=3, clap=1.0, clap_tail=0.035, tail=0.08, tail_hold=0.0, tail_tau=0.03, room=0.0, drive=2.0, width=0.3, len=0.20), "a short, dry clap: three bursts and a 35 ms ring", "clap"),
}


def _make(engine, p):
    def f(v, rng, bpm):
        r = np.random.default_rng([int(rng.integers(1 << 31)), VERSION])
        return engine(p, v, r)
    return f


HITS = {**{h: _make(kick_voice, p) for h, (p, _, _) in KICKS.items()}, **{h: _make(snare_voice, p) for h, (p, _, _) in SNARES.items()}}
WORDS = {h: w for h, (_, w, _) in {**KICKS, **SNARES}.items()}
REPLACES = {h: r for h, (_, _, r) in {**KICKS, **SNARES}.items()}
LEVEL_DB = {h: 4.0 for h in KICKS} | {h: -1.0 for h in SNARES} | {"eclap": -2.0, "eclapshort": -2.0}
MONO = set(HITS)
# play_theme3's soundfont stand-in keys (render_theme3 HITS)
KEYS = {h: 36 for h in KICKS} | {h: 38 for h in SNARES} | {"eclap": 39, "eclapshort": 39}
assert set(LEVEL_DB) == set(HITS) == set(WORDS) == set(KEYS)


def audition(out, bpm=129.0):
    """one wav per hit through electro4's hit path at unit calibration: vel 0.4, 0.6, 0.8, 1.0, one second apart; plus index.json"""
    import json, soundfile as sf
    sys.path.insert(0, HERE); import electro4 as E
    os.makedirs(out, exist_ok=True); spb = 60 / bpm; res = {}
    for h in HITS:
        g = dict(E.cal_entries(h))[f"hit:electro:{h}"]
        y = E.hit_audio(h, [(i * 1.0 / spb, v) for i, v in enumerate((0.4, 0.6, 0.8, 1.0))], bpm) * g
        y = np.concatenate([np.zeros((SR // 10, 2)), y, np.zeros((SR // 4, 2))])
        sf.write(f"{out}/{h}.wav", y.astype(np.float32), SR, subtype="FLOAT")
        res[h] = {"seconds": round(len(y) / SR, 2), "peak_dbfs": round(float(20 * np.log10(np.abs(y).max() + 1e-12)), 1), "replaces": REPLACES[h]}
    # lineups: electro4's hit first, then the family, each once at vel 0.8, a second apart (kicks), 1.2 s (snares and claps)
    for name, first, fam, gap in (("lineup-kicks", "kick", list(KICKS), 1.0), ("lineup-snares", "snare2", list(SNARES), 1.2)):
        hs = [first] + fam; y = np.zeros((int((len(hs) * gap + 1.0) * SR), 2))
        for i, h in enumerate(hs):
            g = dict(E.cal_entries(h))[f"hit:electro:{h}"]; x = E.hit_audio(h, [(0.0, 0.8)], bpm) * g; a = int((0.1 + i * gap) * SR)
            n = min(len(x), int(gap * SR), len(y) - a); y[a:a + n] += x[:n]
        sf.write(f"{out}/{name}.wav", y.astype(np.float32), SR, subtype="FLOAT"); res[name] = {"order": hs, "gap_s": gap}
    json.dump(res, open(f"{out}/index.json", "w"), indent=1); return res


def curve(h):
    """the kick's pitch and level every 10 ms (from its parameters)"""
    p = {**K_DEFAULT, **KICKS[h][0]}; t = np.arange(0, p["len"], 0.01)
    f = pitch_curve(t, p["f0"], p["f1"], p["sweep"], p["curve"], p["hold"], p["ptau"]); e = level_env(t, p["body"], p["tau"], p["attack"], p["rel"])
    if p["sub"] > 0: e = np.maximum(e, p["sub"] * level_env(t, p["body"], p["sub_tau"]))
    return [(int(round(a * 1000)), round(float(b)), round(float(20 * np.log10(c + 1e-9)), 1)) for a, b, c in zip(t, f, e)]


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "audition":
        print(len(audition(sys.argv[2])), "hits")
    elif len(sys.argv) > 2 and sys.argv[1] == "curve":
        for r in curve(sys.argv[2]): print(*r)
    else: print(__doc__)
