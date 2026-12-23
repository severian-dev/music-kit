"""The riff part (docs/SPEC-RIFF-ORCH.md): a distorted midrange riff, lead and chord instrument, a raspy, pitched midrange voice between a distorted guitar and a synth brass or reed, which barks a lead,
chops chords (ka-wah) and grinds long chords. One instrument, so every articulation shares one source and one amp:
  source  a Surge XT patch per articulation (built here from wfpatch4's Init Saw template and its helpers; wfpatch4 is not changed),
          a saw and a narrow pulse (brass and reed), plus the FreePats FSBS guitar DI on the same notes (GTR_DB under the synth), so
          the amp gets a real pick's scrape and string noise; a short band-passed noise scratch before each bark and chop
  amp     guitar4's gx_amp chain through gxhost (the main set's lead amp settings, guitar4.PICK["lead"]), one pass per take
  after   per-note shaping in numpy: the bark's choke (a dip in level and tone 60 to 150 ms in, then it opens), the chop's hard
          gate at the note's end, a mid lift (the amp scoops the mids)
Articulations (the theme's `art` and `shape`, as play_theme4.art_key reads them):
  legato        bark: scratch, a scoop up a semitone into the note, the choke, then the open note with a delayed vibrato. Mono, centre.
  accent shape  the hard bark: a longer scratch, a scoop of two semitones, a deeper choke and a brighter opening.
  short         chop: "ka-wah", a closed attack that opens like a wah and is gated hard at the note's end. Double-tracked, wide.
  ka            a dead chop: starts closed and barely opens, short; partly pitched, more pick than note.
  snarl         an open chop: starts half open and opens nearly to a snarl, more resonance and drive, closes late.
  scratch       a muted scrape, barely pitched: friction noise and the palm-muted guitar DI, no synth tone, choked at the note's
                end (at most SCRATCH_MAX). The written pitch moves the noise band: low notes scrape, high notes are choked-off
                upper noise. Double-tracked, wide.
  The vowel of short, ka and snarl (a wah after the amp) has three controls per note: the art sets where it starts (ka closed,
  short low, snarl half open), velocity how far it opens (0.8 as written; 0.5 barely moves, 1.0 opens further) and the shape how
  soon it closes (flat as written, dim twice as fast, swell and cresc twice as slow, accent opens faster and harder).
  long          grind (legato notes of 1.5 beats or more): a detuned saw pair, the filter breathing slowly. Double-tracked, wide.
Write power chords (root, fifth, octave) for chops and grinds: a triad through this much gain turns to mud. Range E2 to E6;
the bark is at its best from A3 to A5.
Level: set in memory (as voices4 sets vox): a held A4 at vel 0.8 has RMS 0.05 over its first second, as every part's held note
has; MIX, PAN and WET as the lead guitar's. Nothing is written to a calibration file.
A theme that doesn't use riff renders exactly as before: install() only adds table entries for the new name, and remix4's cache
key leaves them out (uses()).
usage: play_theme4 calls install() at import; nothing to call by hand."""
import hashlib, os, sys, threading, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import packs4 as K

PARTS = ("riff",)
SR = K.SR
MIX = {"riff": -4}; PAN = {"riff": 0.0}; WET = {"riff": 25}  # as play_theme3's lgtr
WHICH = {"riff": "riff4: Surge saw and pulse (brass, reed) with the FSBS guitar DI, through Guitarix gx_amp (guitar4)"}
GTR_DB = -2.0  # the guitar DI under the synth source, by energy, before the amp
SCRATCH = {"bark": (0.018, -8.0), "hard": (0.032, -4.0), "chop": (0.012, -10.0), "ka": (0.02, -4.0), "snarl": (0.01, -10.0), "snarlx": (0.01, -10.0)}  # (seconds, dB against the source's level)
CHOKE = {"bark": (-5.0, 0.065, 0.16), "hard": (-8.0, 0.075, 0.19)}  # (dip dB, dip time, back-open time), seconds from the onset
PRESENCE = [("peak", 700, 0.8, 6.0), ("peak", 1400, 1.0, 3.0), ("hs", 6500, 0.8, -3.0)]  # after the amp: its mids pushed back up
DOUBLE = {"short", "long", "ka", "snarl", "snarlx", "scratch"}  # double-tracked takes: two passes, the second 14 ms late and 4 cents sharp, hard left and right
TAKE_PAN = 0.65
TEX = {"voices": 3, "detune": 0.15, "ws": "heavyfuzz", "in": 0.3}  # source texture: unison voices and spread on the bark and chop, the
REF = (69, 2.0, 0.8, 0.05)  # held reference note: midi, beats, vel, RMS


# ---------- the Surge patches (wfpatch4's template and helpers, read only) ----------
def spec(name):
    import wfpatch4 as W
    P = {"a_fb_config": W.CONFIG["serial1"], "a_osc1_retrigger": 1, "a_osc2_retrigger": 1, "a_osc3_retrigger": 1}; M = []
    P.update(W.osc(3, on=False, level=0.0))
    if name in ("bark", "hard"):
        hard = name == "hard"
        P.update(W.osc(1, 0.0, voices=TEX["voices"], detune=TEX["detune"])); P.update(W.osc(2, -1.0, 0.75, pitch=0.08)); P.update({"a_osc2_param1": 0.22})  # saw + narrow pulse
        P.update({"a_filter1_type": W.FILTER["lpvintage"], "a_filter1_cutoff": W.st(900 if hard else 700), "a_filter1_resonance": 0.35,
                  "a_filter1_keytrack": 0.6, "a_filter1_envmod": 30.0 if hard else 24.0, "a_ws_type": W.WS[TEX["ws"]], "a_ws_drive": 6.0,
                  "a_filter2_type": W.FILTER["lp12"], "a_filter2_cutoff": W.st(6000), "a_volume": 0.85})
        P.update(W.envs(1, 0.002, 1.0, 1.0, 0.05)); P.update(W.envs(2, 0.004, 0.09, 0.35, 0.06))
        P.update(W.envlfo(1, d=0.05 if not hard else 0.07, s=0.0))  # the scoop: up into the note
        P.update(W.envlfo(2, delay=0.09, a=0.12, d=0.01, s=1.0, r=0.05))  # the opening after the choke
        P.update(W.lfo(3, "sine", 5.6)); P.update({"a_lfo2_delay": W.sec(0.28), "a_lfo2_attack": W.sec(0.4)})  # vibrato, delayed
        M += [("a_pitch", "lfo1", -2.0 if hard else -1.0), ("a_filter1_cutoff", "lfo2", 14.0 if hard else 10.0), ("a_pitch", "lfo3", 0.22)]
    elif name == "chop":
        P.update(W.osc(1, 0.0, voices=TEX["voices"], detune=TEX["detune"])); P.update(W.osc(2, -1.0, 0.7, pitch=0.06)); P.update({"a_osc2_param1": 0.3})
        P.update({"a_filter1_type": W.FILTER["lpreswarp"], "a_filter1_cutoff": W.st(380), "a_filter1_resonance": 0.7,
                  "a_filter1_keytrack": 0.4, "a_ws_type": W.WS[TEX["ws"]], "a_ws_drive": 5.0, "a_filter2_type": W.FILTER["lp12"],
                  "a_filter2_cutoff": W.st(6500), "a_volume": 0.85})
        P.update(W.envs(1, 0.001, 1.0, 1.0, 0.02)); P.update(W.envlfo(1, delay=0.012, a=0.06, d=0.14, s=0.35, r=0.03))  # the wah
        M.append(("a_filter1_cutoff", "lfo1", 34.0))
    elif name in ("ka", "snarl", "snarlx"):  # the chop's patch, closed (ka) or opened toward a snarl (snarlx: the extreme snarl, its
        ka = name == "ka"; xs = name == "snarlx"  # resonance lower and its sweep shorter so it opens without the laser)
        P.update(W.osc(1, 0.0, voices=TEX["voices"], detune=TEX["detune"])); P.update(W.osc(2, -1.0, 0.7, pitch=0.06)); P.update({"a_osc2_param1": 0.3})
        P.update({"a_filter1_type": W.FILTER["lpreswarp"], "a_filter1_cutoff": W.st(320 if ka else 520), "a_filter1_resonance": 0.55 if ka else (0.68 if xs else 0.85),
                  "a_filter1_keytrack": 0.4, "a_ws_type": W.WS[TEX["ws"]], "a_ws_drive": 4.0 if ka else 7.0, "a_filter2_type": W.FILTER["lp12"],
                  "a_filter2_cutoff": W.st(4500 if ka else 7000), "a_volume": 0.85})
        P.update(W.envs(1, 0.001, 1.0, 1.0, 0.015))
        P.update(W.envlfo(1, delay=0.004, a=0.02, d=0.05, s=0.1, r=0.02) if ka else W.envlfo(1, delay=0.006, a=0.04, d=0.3, s=0.7, r=0.04))
        M.append(("a_filter1_cutoff", "lfo1", 10.0 if ka else (36.0 if xs else 44.0)))
    elif name == "grind":
        P.update(W.osc(1, 0.0, voices=2, detune=0.14)); P.update(W.osc(2, 0.0, 0.8, pitch=-0.11)); P.update(W.osc(3, -1.0, 0.4, octave=-1))
        P.update({"a_filter1_type": W.FILTER["lpvintage"], "a_filter1_cutoff": W.st(1500), "a_filter1_resonance": 0.3,
                  "a_filter1_keytrack": 0.5, "a_ws_type": W.WS["asym"], "a_ws_drive": 5.0, "a_filter2_type": W.FILTER["lp12"],
                  "a_filter2_cutoff": W.st(6500), "a_volume": 0.8})
        P.update(W.envs(1, 0.004, 1.0, 1.0, 0.08)); P.update(W.lfo(1, "sine", 0.45)); P.update(W.envlfo(2, a=0.5, d=0.01, s=1.0, r=0.1))
        M += [("a_filter1_cutoff", "lfo1", 6.0), ("a_filter1_cutoff", "lfo2", 7.0)]  # slow breathing; opens over half a second
    else:
        raise KeyError(f"riff4: no patch {name}")
    return P, M


_states = {}


def state(name):
    import struct, wfpatch4 as W
    key = (name, tuple(sorted(TEX.items())))
    if key in _states: return _states[key]
    P, M = spec(name); head, xml, tail = W._base()
    for k, v in P.items(): xml = W.setp(xml, k, v)
    for t, s, d in M: xml = W.addmod(xml, t, s, d)
    xb = xml.encode("utf8"); head = bytearray(head); struct.pack_into("<I", head, 4, len(xb)); body = bytes(head) + xb + tail
    xs = f'<?xml version="1.0" encoding="UTF-8"?>\n<VST3PluginState><IComponent>{K.juce_b64(body)}</IComponent></VST3PluginState>'.encode("utf8") + b"\x00"
    st = b"VC2!" + struct.pack("<I", len(xs)) + xs; _states[key] = st; return st


def surge(name, notes, bpm):
    """notes (midi, start_beat, beats, vel, shape, art) on our patch; mono. Velocity sets the Surge velocity only (the amp flattens
    level; vel_follow after it sets the level)"""
    from mido import Message
    p = K.surge_plugin(); key = f"rf:{name}:{sorted(TEX.items())}"
    if K._tl.patch != key:
        p.raw_state = state(name); K._tl.patch = key; p([], duration=0.5, sample_rate=SR, num_channels=2, reset=False)
    spt = 60 / bpm; msgs = []
    for m, b, nbt, vel, shape, art in notes:
        d = nbt * (0.85 if name in ("chop", "ka", "snarl", "snarlx") else 1.0)
        msgs += [Message("note_on", note=int(m), velocity=max(1, min(127, round(vel * 127))), time=b * spt),
                 Message("note_off", note=int(m), velocity=0, time=(b + d) * spt)]
    dur = max((b + n) for _, b, n, *_ in notes) * spt + 1.5
    x = np.asarray(p(sorted(msgs, key=lambda q: q.time), duration=dur, sample_rate=SR, num_channels=2, buffer_size=256, reset=False), dtype=np.float64).T
    return x.mean(1)


# ---------- the take: source, scratch, amp, shaping ----------
def kind(art_key):
    return {"legato": "bark", "*": "bark", "accent": "hard", "short": "chop", "long": "grind", "ka": "ka", "snarl": "snarl", "snarlx": "snarlx", "scratch": "scratch"}[art_key]


CHOPS = {"chop", "ka", "snarl", "snarlx", "scratch"}  # gated hard at the note's end


def _pad(a, n):
    return np.pad(a, (0, max(0, n - len(a))))[:n] if len(a) != n else a


def rms_on(x):
    a = np.abs(x); return float(np.sqrt(np.mean(x[a > a.max() * 0.03] ** 2))) + 1e-12 if a.max() > 0 else 1e-12


def scratch(n, notes, bpm, k, ref_rms, seed):
    """band-passed noise bursts at the onsets of bark and chop notes (one per onset), a few ms before the pitch speaks"""
    from scipy.signal import butter, sosfilt
    out = np.zeros(n); rng = np.random.default_rng(seed); sos = butter(2, [1400, 5200], "bandpass", fs=SR, output="sos")
    for t in sorted({round(b * 60 / bpm * SR) for _, b, *_ in notes}):
        ln, db = SCRATCH[k]; L = int(ln * SR)
        if t >= n: continue
        z = sosfilt(sos, rng.standard_normal(L + 256))[256:]; env = np.exp(-np.linspace(0, 5, L)) * np.minimum(1, np.linspace(0, 8, L))
        z = z / (np.sqrt(np.mean(z ** 2)) + 1e-12) * ref_rms * 10 ** (db / 20) * env; e = min(n, t + L); out[t:e] += z[:e - t]
    return out


BODY = {"bark": (0.16, 0.32, -2.5), "hard": (0.2, 0.36, -2.5), "grind": (0.08, 0.3, -2.5)}
_BODY = {"on": True}


def shaping(n, notes, bpm, k, starts):
    """the per-note gain after the amp for one articulation's notes: the bark's choke, the chop's gate; each note's shaping runs to
    the take's next onset (starts: every onset in the take, samples). Notes struck together share it."""
    g = np.ones(n); spb = 60 / bpm; ons = {}
    for _, b, nb, *_ in notes: a = round(b * spb * SR); ons[a] = max(ons.get(a, 0), round((b + nb) * spb * SR))
    for a, e in sorted(ons.items()):
        nxt = next((s for s in starts if s > a), n)
        if k in CHOKE:
            dip, td, to = CHOKE[k]; t = np.arange(max(0, min(nxt, n) - a)) / SR
            c = np.interp(t, [0, 0.012, td, to], [0, 0, dip, 0]); g[a:a + len(t)] *= 10 ** (c / 20)
        if k in BODY and _BODY["on"]:
            t0, t1, bd = BODY[k]; L = max(0, min(nxt, n) - a); t = np.arange(L) / SR; g[a:a + L] *= 10 ** (np.interp(t, [0, t0, t1], [0, 0, bd]) / 20)
        if k == "scratch":
            L = max(0, min(nxt, n) - a); t = np.arange(L) / SR; g[a:a + L] *= 10 ** (np.interp(t, [0, 0.01, SCRATCH_MAX], [0, 0, SCRATCH_FALL]) / 20)
        if k in CHOPS:  # hard gate at the note's end (8 ms fade; the scratch at most SCRATCH_MAX), closed until the take's next onset
            ge = min(n, e, a + int(SCRATCH_MAX * SR)) if k == "scratch" else min(n, e); f = int((0.012 if k == "scratch" else 0.008) * SR); s0 = max(a, ge - f); g[s0:ge] *= np.linspace(1, 0, ge - s0)
            if nxt > ge: g[ge:min(nxt, n)] = 0.0
    return g


# the vowel after the amp, per note (a wah pedal after the distortion, so the sweep survives the gain): a peaking filter whose
# frequency moves from a start (Hz) up to an open point and back down to a close point, its boost in dB and Q, and a trim (dB) for
# the note's region. Times (seconds from the onset): the start held, the open reached, the close reached. The chop goes "ka-wah":
# closed, open, closing by its end. The bark's choke closes its vowel ("ow") as the level dips, then reopens it.
#        start  open  close   t_hold t_open t_close  dB    Q    trim
VOWEL = {"chop": (480, 1900, 650, 0.012, 0.07, 0.17, 12.0, 2.0, -5.0),
         "ka": (380, 820, 420, 0.006, 0.03, 0.08, 8.0, 2.4, -3.5),
         "snarl": (900, 2700, 1500, 0.004, 0.045, 0.28, 15.0, 2.8, -7.5),
         "snarlx": (900, 2700, 1500, 0.004, 0.045, 0.28, 15.0, 2.8, -7.5),
         "scratch": (2330, 2330, 2330, 0.0, 0.01, 0.02, -12.0, 3.0, -1.5),  # not a vowel: a notch on the amp's fixed whistle (gx_amp at
         # the lead settings rings near 2.33 kHz, 15 dB over its neighbours, on any input), which gave the scratch a pitch
         "bark": (1500, 650, 1150, 0.02, 0.075, 0.17, 6.0, 1.4, -1.5),
         "hard": (1800, 600, 1300, 0.02, 0.085, 0.2, 8.0, 1.4, -2.5)}
VEL_DEPTH = 1.6  # the chops' depth follows (vel / 0.8) ** VEL_DEPTH (clipped 0.15 to 1.5): how far the open point is from the start
CLOSE = {"flat": (1.0, 1.0, 0.0), "dim": (1.0, 0.5, 0.0), "swell": (1.0, 2.0, 0.0), "cresc": (1.0, 2.0, 0.0), "accent": (0.6, 1.0, 3.0)}
# per shape on the chops: (open time x, close time x, dB more boost)


TAME = {"open_max": 2900.0, "db": -6.0, "q": 0.55, "comp_db": 0.5}  # cap on the open point (Hz); at x = 1: boost dB, Q factor, gain back


def extreme(k, vel, shape):
    if k not in ("chop", "snarl", "snarlx", "ka"): return 0.0
    d = float(np.clip((vel / 0.8) ** VEL_DEPTH, 0.15, 1.5))
    return float(np.clip((d - 1.0) / 0.45 + (0.5 if shape == "accent" else 0.0), 0.0, 1.0))


def vowel_curve(k, vel, shape):
    """(times, Hz, dB, Q, trim) for one chop or bark onset"""
    f0, fo, fc, th, to, tc, db, q, trim = VOWEL[k]
    if k in ("bark", "hard"): return [0.0, th, to, tc], [f0, f0, fo, fc], db, q, trim
    d = float(np.clip((vel / 0.8) ** VEL_DEPTH, 0.15, 1.5)); om, cm, xdb = CLOSE.get(shape, CLOSE["flat"])
    fo2 = f0 * (fo / f0) ** d; fc2 = f0 * (fc / f0) ** min(d, 1.0); to2 = th + (to - th) * om; tc2 = to2 + (tc - to) * cm
    x = extreme(k, vel, shape); fo2 = min(fo2, fo2 + (TAME["open_max"] - fo2) * x) if fo2 > TAME["open_max"] else fo2
    boost = (db + xdb) * min(1.0, 0.4 + 0.6 * d) + TAME["db"] * x; q2 = q * (1 + (TAME["q"] - 1) * x)
    return [0.0, th, to2, tc2], [f0, f0, fo2, max(fc2, f0)], boost, q2, trim + TAME["comp_db"] * x


def vowel(y, notes, bpm, k, starts, blk=64):
    """y through the kind's moving peak filter over each of its onsets' regions (onset to the take's next onset), each onset's
    curve from its loudest note's velocity and its shape; elsewhere as is"""
    from scipy.signal import sosfilt
    if k not in VOWEL: return y
    n = len(y); f = np.full(n, 1000.0); gdb = np.zeros(n); tr = np.zeros(n); qq = np.full(n, 1.0); spb = 60 / bpm; ons = {}
    for _, b, nb, v, sh, *_ in notes:
        a = round(b * spb * SR)
        if a not in ons or v > ons[a][0]: ons[a] = (v, sh)
    for a, (v, sh) in sorted(ons.items()):
        nxt = min(n, next((s for s in starts if s > a), n)); t = np.arange(max(0, nxt - a)) / SR
        ts, fs, db, q, trim = vowel_curve(k, v, sh)
        f[a:nxt] = np.interp(t, ts, fs); gdb[a:nxt] = db; tr[a:nxt] = trim; qq[a:nxt] = q
    out = np.empty(n); zi = np.zeros((1, 2))
    for i in range(0, n, blk):
        j = min(n, i + blk); c = i + (j - i) // 2
        sos = K.biquad("peak", float(f[c]), float(qq[c]), float(gdb[c]))[None, :]; out[i:j], zi = sosfilt(sos, y[i:j], zi=zi)
    return out * 10 ** (tr / 20)


# the scratch: friction noise (band-passed, grained like a pick dragged over wound strings) plus the palm-muted DI, no synth tone
SCRATCH_MAX = 0.16  # seconds: the longest a scratch sounds, however long it is written
SCRATCH_FALL = -12.0  # dB the scratch falls by SCRATCH_MAX after the amp (it chokes rather than holds)
SCRATCH_MIX = {"noise": 0.0, "di": -9.0}  # dB of each against TEX["in"] (RMS over its sounding part)


def friction(n, notes, bpm, seed):
    """the scratch notes' noise, mono, each onset's band set by its pitch (C3 scrapes near 1.2 kHz, C5 near 4 kHz) and its grains
    (3 to 7 short bursts over the first 30 to 90 ms, then a tail that dies by the gate) drawn from the seed"""
    from scipy.signal import butter, sosfilt
    out = np.zeros(n); rng = np.random.default_rng(seed); spb = 60 / bpm; ons = {}
    for m, b, nb, v, *_ in notes: ons.setdefault(round(b * spb * SR), (m, nb))
    for a, (m, nb) in sorted(ons.items()):
        if a >= n: continue
        L = int(min(nb * spb, SCRATCH_MAX) * SR) + int(0.02 * SR); fc = float(np.clip(1200 * 2 ** ((m - 48) / 14), 700, 6000))
        z = sosfilt(butter(2, [fc / 1.8, fc * 1.8], "bandpass", fs=SR, output="sos"), rng.standard_normal(L + 512))[512:]
        z = z / (np.sqrt(np.mean(z ** 2)) + 1e-12); env = np.zeros(L); span = rng.uniform(0.03, 0.09)
        for _ in range(int(rng.integers(3, 8))):  # the grains
            t0 = int(rng.uniform(0, span) * SR); gl = int(rng.uniform(0.004, 0.014) * SR); g = rng.uniform(0.5, 1.0)
            w = np.hanning(2 * gl + 1)[:max(0, min(2 * gl + 1, L - t0))]; env[t0:t0 + len(w)] = np.maximum(env[t0:t0 + len(w)], g * w)
        env = np.maximum(env, 0.35 * np.exp(-np.arange(L) / (0.05 * SR)) * np.minimum(1, np.arange(L) / (0.002 * SR)))
        e = min(n, a + L); out[a:e] += (z * env)[:e - a]
    return out


def amp(d, layers_notes, bpm):
    import guitar4 as G
    pk = G.PICK["lead"]; c = K.CHAINS["lead"]
    y = G.gxamp_chain(boost=pk["boost"], pre_eq=[("hp", 90, 0.7)], vel_k=c["vel_k"], palm_db=0, **pk["amp"])(d, layers_notes, bpm)
    return G.eq(y, PRESENCE)


def take(groups, bpm, tag, gtr=True, detune=0.0, delay=0.0):
    """one take of some articulation groups {art key: notes}: mono"""
    import guitar4 as G
    srcs = []; n = 0; shapes = []; allnotes = []
    for ak, ns in sorted(groups.items()):
        k = kind(ak); ns = [(m, b + delay * bpm / 60, nb, v, s, a) for m, b, nb, v, s, a in ns]
        if k == "scratch":  # no synth tone: friction noise and the palm-muted DI (below)
            x = friction(int((max(b + nb for _, b, nb, *_ in ns) * 60 / bpm + 1.0) * SR), ns, bpm, zlib.crc32(f"{tag}-fr".encode()))
            srcs.append((k, ns, x)); n = max(n, len(x)); allnotes += ns; continue
        x = surge(k, ns, bpm)
        if detune: x = K.resample(x[:, None].repeat(2, 1), 2 ** (detune / 1200)).mean(1)
        srcs.append((k, ns, x)); n = max(n, len(x)); allnotes += ns
    lay = K.INST["lgtr"]["*"][0]; palm = K.INST["lgtr"]["palm"][0]; gt = None; pm = None
    scr = [x for k, ns, _ in srcs if k == "scratch" for x in ns]; ton = [x for k, ns, _ in srcs if k != "scratch" for x in ns]
    if gtr and ton:
        gt = G.di([(lay, [(m, b, nb, v, s, "legato") for m, b, nb, v, s, a in ton])], bpm, f"{tag}-di", bend_cents=detune); n = max(n, len(gt))
    if scr:  # the scratch's dead, barely pitched part: the palm-muted DI, a 16th long at most
        pm = G.di([(palm, [(m, b, min(nb, 0.25), v, s, "palm") for m, b, nb, v, s, a in scr])], bpm, f"{tag}-pm", bend_cents=detune); n = max(n, len(pm))
    src = np.zeros(n)
    for k, ns, x in srcs:
        x = _pad(x, n); x = x / rms_on(x) * TEX["in"] * (10 ** (SCRATCH_MIX["noise"] / 20) if k == "scratch" else 1.0)  # the source's level into the amp
        if k in SCRATCH: x = x + scratch(n, ns, bpm, k, TEX["in"], zlib.crc32(f"{tag}-{k}".encode()))
        src += x
    if gt is not None: src += _pad(gt, n) / rms_on(gt) * TEX["in"] * 10 ** (GTR_DB / 20)
    if pm is not None: src += _pad(pm, n) / rms_on(pm) * TEX["in"] * 10 ** (SCRATCH_MIX["di"] / 20)
    y = amp(src, [(lay, allnotes)], bpm); y = _pad(y, n + SR // 2)
    g = np.ones(len(y)); starts = sorted({round(b * 60 / bpm * SR) for _, b, *_ in allnotes})
    for k, ns, _ in srcs: g = g * shaping(len(y), ns, bpm, k, starts); y = vowel(y, ns, bpm, k, starts)
    return K.trim(np.stack([y * g, y * g], 1)).mean(1)


def pan(x, p):
    th = (max(-1.0, min(1.0, p)) + 1) * np.pi / 4; return x[:, None] * np.array([np.sqrt(2) * np.cos(th), np.sqrt(2) * np.sin(th)])


GTR = True  # the guitar DI under the synth source (False: the synth source alone into the amp; probes only)


def riff_audio(notes, bpm, tag, gtr=None):
    """the riff part's notes (play_theme4's 7-tuples) -> dry stereo, before level and pan: single takes centre, doubled takes wide"""
    import play_theme4 as P4
    gtr = GTR if gtr is None else gtr
    T = {"legato": 1, "accent": 1, "short": 1, "long": 1, "ka": 1, "snarl": 1, "scratch": 1}; single, double = {}, {}
    for _, m, b, nb, v, s, a in notes:
        ak = P4.art_key(T, a, nb, s)
        if ak == "snarl" and (v >= 0.93 or s == "accent"): ak = "snarlx"  # the extreme snarl (TAME)
        (double if ak in DOUBLE else single).setdefault(ak, []).append((m, b, nb, v, s, a))
    out = None
    if single: out = K.addto(out, pan(take(single, bpm, f"{tag}-riff-s", gtr), 0.0))
    if double:
        a = take(double, bpm, f"{tag}-riff-a", gtr); b = take(double, bpm, f"{tag}-riff-b", gtr, detune=4.0, delay=0.014) * 0.93
        out = K.addto(out, pan(a, -TAKE_PAN)); out = K.addto(out, pan(b, TAKE_PAN))
    return out if out is not None else np.zeros((SR, 2))


# ---------- the voice duck (opt-in) ----------
# A theme's "riff_duck" (an object, or true for the defaults) dips the riff's body in the band where it covers the talking
# instrument, while talk notes sound: the riff's output minus (1 - g) times its own zero-phase band-pass, g falling to -depth_db
# over attack_ms from each talk note's start and back over release_ms after its end. A theme without the field renders as before
# (its bytes are the cache key's; nothing else reads the field).
RIFF_DUCK = {"by": "talk", "depth_db": 3.0, "lo": 250.0, "hi": 1600.0, "attack_ms": 30.0, "release_ms": 150.0}
RIFF_DUCK_LIMITS = {"depth_db": (0.5, 12), "lo": (60, 4000), "hi": (200, 8000), "attack_ms": (1, 500), "release_ms": (10, 2000)}
_ctx = {"duck": None, "notes": []}  # the current theme's spec (recorded by synths4.plan) and the section's notes (section_audio)


def riff_duck_spec(d):
    """the theme's voice duck (RIFF_DUCK with its fields) or None; raises ValueError on a bad field"""
    v = (d or {}).get("riff_duck")
    if v in (None, False): return None
    out = dict(RIFF_DUCK)
    if isinstance(v, dict):
        for k, x in v.items():
            if k == "by":
                if not isinstance(x, str): raise ValueError("riff_duck: by wants a part name")
            elif k in RIFF_DUCK_LIMITS:
                lo, hi = RIFF_DUCK_LIMITS[k]
                if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi: raise ValueError(f"riff_duck: {k} {x!r} ({lo} to {hi})")
            else: raise ValueError(f"riff_duck: unknown field {k!r}")
            out[k] = x
    elif v is not True: raise ValueError("riff_duck wants an object, true or false")
    return out


def voice_duck(y, bpm, sp, notes):
    """y (stereo) with its sp band dipped under the trigger part's notes"""
    from scipy.signal import butter, sosfiltfilt
    trig = [n for n in notes if n[0] == sp["by"]]
    if not trig or y is None: return y
    n = len(y); env = np.zeros(n); spb = 60 / bpm; a, r = sp["attack_ms"] / 1000, sp["release_ms"] / 1000
    for _, m, b, nb, *_ in trig:
        t0 = b * spb; t1 = (b + nb) * spb; i0 = int(t0 * SR); i1 = min(n, int((t1 + r) * SR))
        if i0 >= n: continue
        t = np.arange(i0, i1) / SR; e = np.clip((t - t0) / a, 0, 1) * np.clip(1 - (t - t1) / r, 0, 1); env[i0:i1] = np.maximum(env[i0:i1], e)
    g = 10 ** (-sp["depth_db"] * env / 20)
    band = sosfiltfilt(butter(2, [sp["lo"], sp["hi"]], "bandpass", fs=SR, output="sos"), y, axis=0)
    return y - band * (1 - g)[:, None]


# ---------- level and registration ----------
_gain = {}


def gain(bpm=120):
    """the part's gain: the held reference note through the part's own chain has RMS REF[3] over its first second"""
    if "g" not in _gain:
        m, nb, v, r = REF; _BODY["on"] = False
        try: x = riff_audio([("riff", m, 0.0, nb, v, "flat", "legato")], bpm, "riffcal")
        finally: _BODY["on"] = True
        _gain["g"] = r / (float(np.sqrt(np.mean(x[:SR] ** 2))) + 1e-12)
    return _gain["g"]


def uses(d):
    secs = [d.get("opening") or {}] + [s for s in (d.get("loops") or []) if isinstance(s, dict)]
    return any(isinstance(n, list) and n and n[0] in PARTS for s in secs for n in (s.get("notes") or [])) or \
        any(p in (d.get("levels") or {}) or p in (d.get("pan") or {}) for p in PARTS)


def fingerprint():
    h = hashlib.sha256()
    for f in (os.path.abspath(__file__), os.path.join(HERE, "guitar4.py"), os.path.join(HERE, "wfpatch4.py")): h.update(open(f, "rb").read())
    return f"riff4:{h.hexdigest()[:16]}"


def install(P4):
    """registers riff in play_theme4's shared tables and wraps its part renderer and calibration; returns the wrapped calibration"""
    K.INST.setdefault("riff", {"*": [K.L("surge", "rf:bark", velk=8)]}); K.WHICH.setdefault("riff", WHICH["riff"])  # surge: main thread
    for p in PARTS: P4.MIX.setdefault(p, MIX[p]); P4.PAN.setdefault(p, PAN[p]); P4.WET.setdefault(p, WET[p])
    orig_pa = P4.part_audio4

    def part_audio4(part, notes, bpm, tag, kg=None):
        if part == "riff":
            y = riff_audio(notes, bpm, tag)
            return voice_duck(y, bpm, _ctx["duck"], _ctx["notes"]) if _ctx["duck"] else y
        return orig_pa(part, notes, bpm, tag, kg)
    P4.part_audio4 = part_audio4
    import synths4 as S4
    orig_plan, orig_sa = S4.plan, P4.section_audio

    def plan(d, *a, **k):  # records the theme's voice duck (the plan itself is unchanged)
        _ctx["duck"] = riff_duck_spec(d); return orig_plan(d, *a, **k)
    S4.plan = plan

    def section_audio(notes, *a, **k):  # the section's notes, for the voice duck's trigger
        _ctx["notes"] = list(notes)
        return orig_sa(notes, *a, **k)
    P4.section_audio = section_audio
    orig = P4.calibration

    def calibration(parts, kithits):
        cal = orig([p for p in parts if p not in PARTS], kithits)
        if "riff" in parts: cal = {**cal, "riff": gain()}
        return cal
    calibration.__doc__ = (orig.__doc__ or "") + "\n    (riff4: riff's gain is added in memory, see riff4.gain)"
    return calibration
