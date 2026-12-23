"""More parts and drum hits (docs/SPEC-GAPS.md), registered in
play_theme4's shared tables by install() (called at the end of play_theme4.py, like voices4, riff4, orch4, orch5). A theme without them
renders exactly as before: only notes and hits that name them are routed here.
  ngtr     nylon guitar: University of Iowa MIS classical guitar (cut into packs/core/gaps5/ngtr):
           three dynamics, each note on up to three strings taken in turn. Arts: legato (rings for the written length), short (damped),
           palm (choked), strum / strumup (notes starting together are spread 14 ms apart, low to high / high to low), fp, fp-short
           (FreePats Spanish Classical Guitar instead, CC0, one dynamic). Calibrated like any part (against play_theme3's GM nylon guitar).
  vlnsolo  solo violin, vcsolo solo cello: SSO's solo violin and cello samples (looped sustains, recorded vibrato) played as one bowed
           line with real connections. Arts: legato (a note touching the one before crossfades into it, no new bow), slide (glides from
           the previous note's pitch over 0.3 s or 40% of the note, then arrives), slide-long (0.7 s or 70%), short (SSO staccato).
           Pitch glides by sfizz pitch bend (wrapper SFZs with a one-octave range, packs/core/gaps5/solo). Gain in memory (held note at
           vel 0.8 = RMS 0.05, play_theme3's rule).
  hits     taiko, taikomid, taikoens, taikoflam (ensemble drums built from Big Rusty toms, Gogodze bobobo drums and VCSL concert bass
           drum), cajon, cajonslap (Gogodze Phu cajon), framedrum, framedrumhi, framemute (VCSL), darbuka, darbukatak, castanet, castroll
           (FreePats world percussion), jingle (VSCO 2 CE sleigh bells), fingercym (VCSL). Play in any kit from packs/core/gaps5/perc.sfz;
           gain in memory against play_theme3's standard kick (LEVEL_DB under it)."""
import hashlib, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import packs4 as K, play_theme3 as P3
SR = K.SR; G5 = f"{K.CORE}/gaps5"
NGTR_SFZ = f"{G5}/ngtr.sfz"; PERC_SFZ = f"{G5}/perc.sfz"
FP_NYLON = f"{K.CORE}/freepats-nylon/SpanishClassicalGuitar-SFZ+FLAC-20190618/SpanishClassicalGuitar-20190618.sfz"
FP_DB = -15.0  # the FreePats guitar against the Iowa one, measured on the same figure (gaps5_proof ngtr-arp vs ngtr-fp)
PARTS = ("ngtr", "vlnsolo", "vcsolo", "growl")
SYNTH = ("vlnsolo", "vcsolo", "growl")  # parts rendered by gaps5 itself, gains in memory (part_gain)
RANGE = {"ngtr": ("E2", "B5"), "vlnsolo": ("G3", "C7"), "vcsolo": ("C2", "A5"), "growl": ("E1", "C4")}
ARTS = {"ngtr": {"strum", "strumup", "fp", "fp-short"}, "vlnsolo": {"slide", "slide-long"}, "vcsolo": {"slide", "slide-long"},
        "growl": {"grind", "hold", "knock", "shout", "bark", "yell", "sub"}, "rgtr": {"heavy", "heavy-palm", "chug"}, "tpt": {"marc-ease"}}
MIX = {"ngtr": -9, "vlnsolo": -6, "vcsolo": -6, "growl": -6}  # play_theme3's agtr and section-string levels
PAN = {"ngtr": 0.15, "vlnsolo": -0.2, "vcsolo": 0.2, "growl": 0.0}
WET = {"ngtr": 40, "vlnsolo": 75, "vcsolo": 90, "growl": 10}
WHICH = {"ngtr": "University of Iowa MIS classical guitar (three dynamics, notes on up to three strings); art fp: FreePats Spanish classical guitar",
         "vlnsolo": "SSO Violin Solo 1, connected line with slides (pitch bend)", "vcsolo": "SSO Cello Solo, connected line with slides (pitch bend)",
         "growl": "gaps5_sd synthesis: the drop's voice (grind, hold, knock, shout) and a centred sub"}
HITS = {"taiko": 36, "taikomid": 37, "taikoens": 38, "taikoflam": 39, "cajon": 40, "cajonslap": 41, "framedrum": 42, "framedrumhi": 43,
        "framemute": 44, "darbuka": 45, "darbukatak": 46, "castanet": 47, "castroll": 48, "jingle": 49, "fingercym": 50,
        "ratchet": 51, "ratchetroll": 52,
        "bkick": 53, "bkickland": 54, "bsnare": 55, "taikohard": 56, "sdroll": 57, "sdroll2": 58, "tamb": 59, "shimmer": 60,
        "crankwide": 61, "ratchetrun": 62, "intake": 63, "airwide": 64, "intakelong": 65, "crashwash": 66}  # 53 on: gaps5_pack2.py
PEAKWIN = {"bkick", "bkickland", "bsnare", "taikohard", "sdroll", "sdroll2", "shimmer", "crankwide", "ratchetrun", "intake", "airwide", "tamb", "intakelong", "crashwash"}  # gain over the loudest 0.5 s
STANDIN = {"taiko": 41, "taikomid": 45, "taikoens": 41, "taikoflam": 41, "cajon": 36, "cajonslap": 37, "framedrum": 64, "framedrumhi": 63,
           "framemute": 62, "darbuka": 64, "darbukatak": 63, "castanet": 85, "castroll": 85, "jingle": 83, "fingercym": 81,
           "ratchet": 73, "ratchetroll": 73, "bkick": 36, "bkickland": 36, "bsnare": 39, "taikohard": 41, "sdroll": 38, "sdroll2": 38,
           "tamb": 54, "shimmer": 54, "crankwide": 73, "ratchetrun": 73, "intake": 73, "airwide": 49, "intakelong": 73, "crashwash": 49}  # GM keys (check only)
LEVEL_DB = {"taiko": 4.0, "taikomid": 2.0, "taikoens": 5.0, "taikoflam": 4.0, "cajon": -6.0, "cajonslap": -7.0, "framedrum": -6.0,
            "framedrumhi": -7.0, "framemute": -8.0, "darbuka": -7.0, "darbukatak": -9.0, "castanet": -9.0, "castroll": -9.0, "jingle": -6.0,
            "fingercym": -9.0, "ratchet": -4.0, "ratchetroll": -5.0,
            "bkick": 2.5, "bkickland": 12.0, "bsnare": 2.0, "taikohard": 4.0, "sdroll": 2.0, "sdroll2": 2.0, "tamb": -12.0, "shimmer": -8.0,
            "crankwide": -3.0, "ratchetrun": -3.0, "intake": 4.0, "airwide": -3.0, "intakelong": 3.0, "crashwash": 2.0}
WORDS = {"taiko": "big low ensemble drum: stick attack, hand-drum body and concert bass drum boom, three players about 15 ms apart",
         "taikomid": "higher ensemble drum (toms and bobobo tenor), three players", "taikoens": "the low and mid drums together, six players spread over about 26 ms: the biggest hit",
         "taikoflam": "the low ensemble with a grace stroke 45 to 60 ms before the hit (the main stroke is on time)",
         "cajon": "cajon, centre (bass)", "cajonslap": "cajon, edge (slap)", "framedrum": "large frame drum, open", "framedrumhi": "small frame drum, open",
         "framemute": "large frame drum, muted", "darbuka": "darbuka doum (low)", "darbukatak": "darbuka tek (high, dry)",
         "castanet": "castanets, one stroke (16 takes)", "castroll": "castanet roll: four light strokes then an accent about 0.13 s after the hit's time",
         "jingle": "sleigh bells, one shake", "fingercym": "finger cymbal, a ringing tink",
         "ratchet": "ratchet, one crank (about 1.5 s of clicks)", "ratchetroll": "fast ratchet roll, about 1 s",
         "bkick": "electronic kick with a hard short thud and chest on its front, tail gone by about 150 ms (three in 125 ms stay separate)",
         "bkickland": "the landing kick: bkick over a longer low boom and the low half of an impact, about 0.6 s",
         "bsnare": "electronic clap over a dry lower snare, a wide tearing noise burst opening just after contact, gone by about 0.25 s",
         "taikohard": "the taiko with a short kick front, its room trimmed to 0.7 s (for fast volleys)",
         "sdroll": "side-drum roll crescendo over one bar at 160 bpm (1.5 s), soft to loud", "sdroll2": "side-drum roll crescendo over two bars at 160 bpm (3 s)",
         "tamb": "tambourine hit", "shimmer": "fine metal shimmer: soft sleigh-bell and tambourine strokes overlapped into a thin swish, about 0.5 s",
         "crankwide": "ratchet crank with a lower mechanical click under it and a wide air wash after",
         "ratchetrun": "one ratchet run pitched down (catches heard lower), 0.45 s, closed by a hard latch",
         "intake": "rough suction for 160 bpm: rises over 0.75 s (two beats) and stops dead; place it two beats before the impact",
         "airwide": "wide reverse air for 160 bpm: rises over 3 s (two bars), dark at first, stops dead; place it two bars before the impact",
         "intakelong": "rough suction for 160 bpm over a whole bar (1.5 s), the breath audible from early on; stops dead; place it a bar before the impact",
         "crashwash": "the crash as a spreading wash: faded in over 0.25 s, darker and wider than the crash; play it just after a big arrival"}


# ---------- string harmonics (art harm on vln1, vln2, vla, vc): SSO's section harmonics, glassy and high ----------
HARM = {"vln1": f"{K.SP}/1st Violins Harmonics.sfz", "vln2": f"{K.SP}/2nd Violins Harmonics.sfz", "vla": f"{K.SP}/Violas Harmonics.sfz",
        "vc": f"{K.SP}/Celli Harmonics.sfz"}
HARM_RANGE = {"vln1": ("G3", "C7"), "vln2": ("G3", "C7"), "vla": ("C3", "C6"), "vc": ("C2", "C#5")}
HARM_DB = -3.0  # under the section's legato on the same held note: a thinner, glassier sound
_harm = {}; _ORIG_PA = [None]  # play_theme4's part renderer as gaps5 found it (set by install)


def harm_gain(P4, p):
    """the harmonics raw against the part's own raw legato, on one held note at vel 0.8 (in memory, once per part)"""
    if p not in _harm:
        lo, hi = (P3_midi(x) for x in HARM_RANGE[p]); m = (lo + hi) // 2; n = [(p, m, 0, 3.0, 0.8, "flat", "legato")]
        a = _ORIG_PA[0](p, n, 120, "harmcal")
        b = K.sfz_engine(K.L("sfz", HARM[p], "cc1"), [x[1:] for x in n], 120, "harmcal-h")
        r = lambda x: float(np.sqrt(np.mean(x[int(0.5 * SR):int(2.5 * SR)] ** 2))) + 1e-12
        _harm[p] = r(a) / r(b) * 10 ** (HARM_DB / 20)
    return _harm[p]


def P3_midi(x):
    import render_theme3 as R3
    return R3.midi(x)


# ---------- nylon guitar: registered as an ordinary sfz part ----------
def ngtr_table():
    s = lambda path, **kw: K.L("sfz", path, **kw)
    return {"*": [s(NGTR_SFZ)], "short": [s(NGTR_SFZ)], "palm": [s(NGTR_SFZ, palm=True)], "fp": [s(FP_NYLON, db=FP_DB)], "fp-short": [s(FP_NYLON, db=FP_DB)]}


STRUM_S = 0.014  # seconds between strings in a strum


def strum(notes, bpm):
    """notes starting together with art strum (or strumup) spread low to high (high to low), STRUM_S apart; they play as legato"""
    out, groups = [], {}
    for n in notes:
        if n[6] in ("strum", "strumup"): groups.setdefault((round(n[2], 4), n[6]), []).append(n)
        else: out.append(n)
    for (b, art), ns in groups.items():
        ns = sorted(ns, key=lambda n: n[1], reverse=art == "strumup")
        for i, n in enumerate(ns): d = i * STRUM_S * bpm / 60; out.append((n[0], n[1], n[2] + d, max(0.05, n[3] - d), n[4], n[5], "legato"))
    return sorted(out, key=lambda n: n[2])


# ---------- solo strings: one bowed line with connections and slides ----------
SOLO = {p: {k: f"{G5}/solo/{p}-{k}.sfz" for k in ("first", "arrive", "short")} for p in ("vlnsolo", "vcsolo")}
REF_NOTE = {"vlnsolo": 76, "vcsolo": 57, "ngtr": 59, "growl": 36}
XFADE = 0.06  # seconds: a connected note's crossfade
SLIDE_XF = 0.18  # seconds: a slide's crossfade into the arriving note (verdict 1: no second front on arrival)
SLIDE_WAIT = 0.3  # share of a slide's time spent before the pitch starts to move (delayed, then accelerating travel)
JOIN = 0.1  # beats: a note starting within this of the last one's end is connected to it


def _bend(cents):
    v = int(round(8192 + max(-1200, min(1200, cents)) / 1200 * 8191)); v = max(0, min(16383, v)); return bytes([0xE0, v & 0x7F, v >> 7])


def solo_plan(notes, bpm):
    """the line as voices: [dict(prog, m, a, e (seconds), cc (CC1 points [(s, value)]), bend [(s, cents)], fade_in, fade_out (s or None))]"""
    spb = 60 / bpm; ns = sorted(notes, key=lambda n: (n[2], n[1])); voices = []; prev = None
    lay = K.L("sfz", SOLO["vcsolo"]["first"], "cc1")
    for n in ns:
        _, m, b, nbt, vel, shape, art = n
        s, e = b * spb, (b + nbt) * spb
        it = K.note_items(dict(lay, path=SOLO[n[0]]["first"]), [(m, b, nbt, vel, shape, "legato")], bpm)[0]
        cc = [(t / K.TPB * spb, v) for t, v in it["pts"]]
        connected = prev is not None and prev["eb"] >= b - JOIN and prev["b"] < b
        v = dict(prog="first", m=m, a=s, e=e, cc=cc, bend=[], fade_in=None, fade_out=None, b=b, eb=b + nbt, art=art)
        if connected:
            pv = prev["voice"]
            if art in ("slide", "slide-long"):
                T = min(0.3, 0.4 * nbt * spb) if art == "slide" else min(0.7, 0.7 * nbt * spb)
                steps = max(4, int(T / 0.01)); d = (m - pv["m"]) * 100
                def travel(u):  # wait, then accelerate, easing onto the pitch at the end
                    x = min(1.0, max(0.0, (u - SLIDE_WAIT) / (1 - SLIDE_WAIT))); return x * x * (3 - 2 * x)
                pv["bend"] += [(s + T * k / steps, d * travel(k / steps)) for k in range(steps + 1)]
                # the bow eases off through the shift (CC1 to 75% at the middle) and the arriving note blooms in over SLIDE_XF
                c0 = pv["cc"][-1][1] if pv["cc"] else 90
                pv["cc"] = [(t, c) for t, c in pv["cc"] if t < s] + [(s, c0), (s + 0.5 * T, int(c0 * 0.75)), (s + T, int(c0 * 0.85))]
                arr = s + T - SLIDE_XF; v["xf"] = SLIDE_XF; pv["xf_out"] = SLIDE_XF
            else: arr = s - XFADE / 2
            xf = pv.get("xf_out", XFADE); pv["e"] = max(pv["e"], arr + xf); pv["fade_out"] = arr; pv["cut"] = arr + xf
            v.update(prog="arrive", a=max(arr, pv["a"] + 0.02), fade_in=arr)
            v["cc"] = [(max(t, v["a"]), c) for t, c in cc]
        voices.append(v); prev = dict(voice=v, b=b, eb=b + nbt)
    return voices


def solo_raw(part, notes, bpm, tag):
    """the line rendered: short notes on SSO staccato (as play_theme4 renders a part), the rest as voices on lanes (a lane holds one
    voice at a time, release included), each lane one sfizz run with its CC1, note and bend events; crossfades as gain in numpy"""
    spb = 60 / bpm; out = None
    sh = [n[1:] for n in notes if n[6] == "short"]; rest = [n for n in notes if n[6] != "short"]
    if sh: out = K.addto(out, K.sfz_engine(K.L("sfz", SOLO[part]["short"]), sh, bpm, f"{tag}-sh"))
    if not rest: return out if out is not None else np.zeros((SR, 2))
    voices = solo_plan(rest, bpm); lanes = []  # [(prog, [voices])]
    for v in voices:
        for prog, vs in lanes:
            if prog == v["prog"] and vs[-1]["e"] + 1.2 <= v["a"]: vs.append(v); break
        else: lanes.append((v["prog"], [v]))
    tick = lambda t: max(0, int(round(t / spb * K.TPB)))
    for j, (prog, vs) in enumerate(lanes):
        ev = []
        for v in vs:
            a, e = tick(v["a"]), tick(v["e"]); ev.append((max(0, a - 1), 1, _bend(0)))
            ev += [(tick(t), 1, bytes([0xB0, 1, int(c)])) for t, c in v["cc"]] + [(max(0, a - 1), 1, bytes([0xB0, 1, int(v["cc"][0][1])]))]
            ev += [(a, 2, bytes([0x90, v["m"], 100])), (max(a + 1, e), 0, bytes([0x80, v["m"], 0]))]
            ev += [(tick(t), 1, _bend(c)) for t, c in v["bend"]]
        base = f"{K.TMP}/{tag}-{part}-l{j}-{os.getpid()}-{__import__('threading').get_ident()}"
        os.makedirs(K.TMP, exist_ok=True); ev, cut = K.leadin(ev, spb / K.TPB); K.smf(ev, bpm, base + ".mid")
        x = K.run_sfizz(SOLO[part][prog], base + ".mid", base + ".wav", cut)
        g = np.ones(len(x)); nf = int(XFADE * SR)
        for v in vs:
            if v["fade_in"] is not None:
                nfi = int(v.get("xf", XFADE) * SR); a = int(v["fade_in"] * SR); r = (np.linspace(0, 1, nfi) ** 1.5)[:max(0, min(nfi, len(g) - a))]
                if a < len(g): g[a:a + len(r)] *= r
            if v["fade_out"] is not None:
                a = int(v["fade_out"] * SR); z = int(v["cut"] * SR) + int(0.02 * SR)
                if a < len(g):
                    r = np.linspace(1, 0, max(1, z - a))[:len(g) - a]; g[a:a + len(r)] *= r
                    nxt = [w["a"] for w in vs if w["a"] > v["a"]]; stop = int(nxt[0] * SR) if nxt else len(g)
                    g[min(len(g), a + len(r)):max(a + len(r), min(len(g), stop))] = 0
        out = K.addto(out, x * g[:, None])
    return out


_gain = {}


def synth_raw(part, notes, bpm, tag):
    if part == "growl":
        import gaps5_sd as SD
        return SD.render([n[1:] for n in notes], bpm)
    return solo_raw(part, notes, bpm, tag)


# ---------- rgtr heavy: the metal rhythm tone (verdict 1: a lower, harder-picked double into a thicker sound, the nasal ring tamed) ----------
def heavy(orig_pa, notes, bpm, tag, kg):
    """notes with art heavy / heavy-palm on rgtr: the part's own chain (legato / palm) plus a second take picked harder and filtered
    darker, summed; then a notch on the amp's fixed ring near 2.33 kHz, a cut in the nasal band and a low-mid lift. Palm notes ring 30%
    longer (the crunch hangs past the pick)."""
    from scipy.signal import sosfilt
    import fxsounds5 as F5
    base = [n[:6] + ("palm" if n[6] == "heavy-palm" else "legato",) for n in notes]
    base = [n if n[6] != "palm" else n[:3] + (n[3] * 1.3,) + n[4:] for n in base]
    a = orig_pa("rgtr", base, bpm, tag + "-hv", kg); b = orig_pa("rgtr", [n[:4] + (min(1.0, n[4] + 0.12),) + n[5:] for n in base], bpm, tag + "-hv2", kg)
    L = min(len(a), len(b)); b = sosfilt(F5._f("lowpass", 3200, 2), b[:L], axis=0)
    y = a[:L] + 0.7 * b
    y = peq(y, 2330, -9.0, 4.0); y = peq(y, 1500, -3.5, 1.2); y = peq(y, 220, 3.0, 0.9)
    return y * (np.sqrt(np.mean(a[:L] ** 2)) / (np.sqrt(np.mean(y ** 2)) + 1e-12))


# ---------- rgtr chug: a different low mute, not a filtered copy of the same take ----------
def chug(orig_pa, notes, bpm, tag, kg):
    """notes with art chug on rgtr: the picked DI held to the next pick and half-muted (each pick decays to a floor about 10 dB down
    instead of choking, its top only gently rolled off at 2.4 kHz), so a coarse string buzz sustains between close attacks; driven
    harder (TS9 pushed, more preamp gain) through the rhythm amp, then choked after the drive with a slower floor, so the cab rasp
    outlasts the pick. Double-tracked like rgtr; set to the loudness of the part's own palm render of the same notes, and only the
    first 30 ms of that palm render (its pick) blended back, 8 dB down."""
    import guitar4 as G4
    from scipy.signal import sosfilt
    spb = 60 / bpm; lay = K.INST["rgtr"]["*"][0]
    ons = sorted({round(n[2] * spb * SR) for n in notes})
    def held(ns, sh=0.0, vk=1.0):
        out = []
        for n in ns:
            nxt = [b for b in sorted({m[2] for m in ns}) if b > n[2] + 1e-6]; d = (nxt[0] - n[2]) if nxt else max(n[3], 1.0)
            out.append((n[1], n[2] + sh, max(n[3], d), n[4] * vk, n[5], "legato"))
        return out
    def env(n, starts, tau, floor):
        g = np.ones(n) * floor; st = sorted(starts) + [n]
        for a, b in zip(st, st[1:]):
            t = np.arange(max(0, b - a)) / SR; g[a:b] = floor + (1 - floor) * np.exp(-t / tau)
        return g
    amp = G4.gxamp_chain(boost=(0.5, 8, 700), pre_eq=[("hp", 90, 0.7)], PreGain=16, Distortion=90, Drive=0.6, model=14, t_model=7, c_model=5,
                         Middle=0.45, Bass=0.7, Treble=0.65)
    takes = []
    for k, (sh, vk, bc) in enumerate(((0.0, 1.0, 0.0), (0.014 * bpm / 60, 0.93, 4.0))):
        ns = held(notes, sh, vk); d = K.di_engine(lay, ns, bpm, f"{tag}-chug{k}", bc)
        st = [round(b * spb * SR) for _, b, *_ in ns]
        d = sosfilt(np.array([K.biquad("lp", 2400, 0.7)]), d * env(len(d), st, 0.07, 0.32))
        y = amp(d, [(lay, ns)], bpm); y = y * env(len(y), st, 0.15, 0.4); takes.append(y)
    n = max(len(t) for t in takes); y = np.zeros((n, 2))
    y[:len(takes[0])] += _pan(takes[0], -0.75); y[:len(takes[1])] += _pan(takes[1], 0.75)
    pm = orig_pa("rgtr", [x[:6] + ("palm",) for x in notes], bpm, tag + "-chugref", kg); L = min(len(y), len(pm)); y = y[:L]; pm = pm[:L]
    y = y * 10 ** ((G4.loudness(pm) - G4.loudness(y)) / 20)
    pick = np.zeros(L); w = int(0.03 * SR)
    for a in ons:
        if a < L: seg = np.hanning(2 * w)[w:]; pick[a:a + w] = np.maximum(pick[a:a + w], seg[:len(pick[a:a + w])])
    return y + pm * pick[:, None] * 10 ** (-8 / 20)


_P4M = [None]  # play_theme4 (set by install)


def _pan(x, p):
    th = (p + 1) * np.pi / 4; m = x if x.ndim == 1 else x.mean(1); return np.stack([m * np.cos(th), m * np.sin(th)], 1) * np.sqrt(2)


# ---------- tpt marc-ease: the trumpet's accent with its first instant eased ----------
def ease(orig_pa, notes, bpm, tag, kg):
    """notes with art marc-ease on tpt: rendered as marc-long, the level at each onset starting 7 dB down and recovering over about
    60 ms, so the ringing tone carries the accent instead of a hard bark"""
    top = _P4M[0].part_audio4 if _P4M[0] is not None else orig_pa
    spb = 60 / bpm; y = top("tpt", [n[:6] + ("marc-long",) for n in notes], bpm, tag + "-ease", kg)
    g = np.ones(len(y)); t = np.arange(int(0.2 * SR)) / SR; dip = 1 - (1 - 10 ** (-7 / 20)) * np.exp(-t / 0.025)
    for n in notes:
        a = int(n[2] * spb * SR)
        if a < len(g): seg = dip[:len(g) - a]; g[a:a + len(seg)] = np.minimum(g[a:a + len(seg)], seg)
    return y * g[:, None]


def peq(x, f, gdb, q):
    """an RBJ peaking EQ on each channel"""
    from scipy.signal import lfilter
    A = 10 ** (gdb / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A])
    return lfilter(b / a[0], a / a[0], x, axis=0)


def part_gain(P4, p):
    """vlnsolo and vcsolo: a held note at vel 0.8 (2 beats at 120) has RMS 0.05 over its first second"""
    if p not in _gain:
        x = synth_raw(p, [(p, REF_NOTE[p], 0.0, 2.0, 0.8, "flat", "legato")], 120, f"{p}cal")
        _gain[p] = 0.05 / (float(np.sqrt(np.mean(x[:SR] ** 2))) + 1e-12)
    return _gain[p]


# ---------- hits ----------
_hgain = {}


def hit_gain(P4, h):
    """the gain that puts a hit at vel 0.8 LEVEL_DB under play_theme3's standard kick (RMS over 0.5 s, electro4's reference)"""
    if h not in _hgain:
        x = K.hit_engine([(PERC_SFZ, HITS[h], 0, {}, 0)], [(0.0, 0.8)], 120, f"g5cal-{h}", "standard", h)
        if h in PEAKWIN: r = max(float(np.sqrt(np.mean(x[i:i + SR // 2] ** 2))) for i in range(0, max(1, len(x) - SR // 2 + 1), SR // 20)) + 1e-12
        else: r = float(np.sqrt(np.mean(x[:SR // 2] ** 2))) + 1e-12
        _hgain[h] = P4.E._ref_kick() * 10 ** (LEVEL_DB[h] / 20) / r
    return _hgain[h]


def install(P4):
    """registers ngtr (an ordinary sfz part, calibrated by play_theme4 against play_theme3's GM nylon guitar), vlnsolo and vcsolo (their
    own renderer, gains in memory) and the hits (every kit's map, gains in memory); returns the wrapped calibration"""
    K.INST.setdefault("ngtr", ngtr_table()); K.WHICH.setdefault("ngtr", WHICH["ngtr"])
    for p in ("vlnsolo", "vcsolo"): K.INST.setdefault(p, {"*": [K.L("sfz", SOLO[p]["first"], "cc1")]}); K.WHICH.setdefault(p, WHICH[p])
    K.INST.setdefault("growl", {"*": [K.L("sfz", SOLO["vcsolo"]["first"], "cc1")]}); K.WHICH.setdefault("growl", WHICH["growl"])  # INST row: a placeholder (gaps5_sd renders it)
    P3.P.setdefault("ngtr", {"*": [(0, 24, 0)]})  # play_theme3's reference for ngtr's calibration: GM Nylon Guitar
    for p in PARTS: P4.MIX.setdefault(p, MIX[p]); P4.PAN.setdefault(p, PAN[p]); P4.WET.setdefault(p, WET[p])
    spec = {h: [(PERC_SFZ, k, 0, {}, 0)] for h, k in HITS.items()}
    for kits in (K.KIT4, K.KIT4_A):
        for d in kits.values():
            for h, s in spec.items(): d.setdefault(h, s)
    for d in K.WHOLE_KITS.values():
        for h, s in spec.items(): d.setdefault(h, s)
    orig_pa = P4.part_audio4
    if not getattr(orig_pa, "gaps5", False):
        _ORIG_PA[0] = orig_pa; _P4M[0] = P4
        def part_audio4(part, notes, bpm, tag, kg=None):
            if part in SYNTH:
                return synth_raw(part, notes, bpm, f"{tag}-{part}")  # its gain is the calibration's (part_gain)
            if part == "rgtr" and any(n[6] == "chug" for n in notes):
                c = [n for n in notes if n[6] == "chug"]; rest = [n for n in notes if n[6] != "chug"]
                y = chug(orig_pa, c, bpm, tag, kg)
                return K.addto(part_audio4(part, rest, bpm, tag + "-r", kg), y) if rest else y
            if part == "tpt" and any(n[6] == "marc-ease" for n in notes):
                c = [n for n in notes if n[6] == "marc-ease"]; rest = [n for n in notes if n[6] != "marc-ease"]
                y = ease(orig_pa, c, bpm, tag, kg)
                return K.addto(orig_pa(part, rest, bpm, tag, kg), y) if rest else y
            if part == "rgtr" and any(n[6] in ("heavy", "heavy-palm") for n in notes):
                h = [n for n in notes if n[6] in ("heavy", "heavy-palm")]; rest = [n for n in notes if n[6] not in ("heavy", "heavy-palm")]
                y = heavy(orig_pa, h, bpm, tag, kg)
                return K.addto(orig_pa(part, rest, bpm, tag, kg), y) if rest else y
            if part in HARM and any(n[6] == "harm" for n in notes):
                h = [n for n in notes if n[6] == "harm"]; rest = [n for n in notes if n[6] != "harm"]
                y = K.sfz_engine(K.L("sfz", HARM[part], "cc1"), [n[1:6] + ("legato",) for n in h], bpm, f"{tag}-harm") * harm_gain(P4, part)
                return K.addto(orig_pa(part, rest, bpm, tag, kg), y) if rest else y
            if part == "ngtr":
                # fp-short: note_items shortens only arts named short or pizz, so the FreePats short note is shortened here (as short is)
                ns = [n if n[6] != "fp-short" else n[:3] + (max(0.05, n[3] * 0.55),) + n[4:] for n in strum(notes, bpm)]
                return orig_pa(part, ns, bpm, tag, kg)
            return orig_pa(part, notes, bpm, tag, kg)
        part_audio4.gaps5 = True; part_audio4.__doc__ = orig_pa.__doc__; P4.part_audio4 = part_audio4
    orig = P4.calibration

    def calibration(parts, kithits):
        mine = [kh for kh in kithits if kh[1] in HITS]
        cal = orig([p for p in parts if p not in SYNTH], [kh for kh in kithits if kh[1] not in HITS])
        cal = {**cal, **{p: part_gain(P4, p) for p in parts if p in SYNTH}}
        return {**cal, **{f"hit:{P4.E.resolve(k, h)}:{h}": hit_gain(P4, h) for k, h in mine}}
    calibration.__doc__ = (orig.__doc__ or "") + "\n    (gaps5: vlnsolo, vcsolo and the gaps5 hits get their gains in memory, see gaps5.part_gain, hit_gain)"
    return calibration


def uses(d):
    """does a theme use any gaps5 part, art or hit? (remix4 then hashes this file into the stem cache key)"""
    secs = [d.get("opening") or {}] + [s for s in (d.get("loops") or []) if isinstance(s, dict)]
    ns = [n for s in secs for n in (s.get("notes") or []) if isinstance(n, list) and n]
    hs = [h for s in secs for h in (s.get("drums") or []) if isinstance(h, list) and h]
    return any(n[0] in PARTS for n in ns) or any(h[0] in HITS for h in hs) or any(n[0] in HARM and len(n) > 7 and n[7] == "harm" for n in ns) or \
        any(n[0] == "rgtr" and len(n) > 7 and n[7] in ("heavy", "heavy-palm", "chug") for n in ns) or \
        any(n[0] == "tpt" and len(n) > 7 and n[7] == "marc-ease" for n in ns) or \
        any(p in (d.get("levels") or {}) or p in (d.get("pan") or {}) for p in (*PARTS, *HITS))


def fingerprint():
    h = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()); h.update(open(os.path.join(HERE, "gaps5_sd.py"), "rb").read())
    for f in (NGTR_SFZ, PERC_SFZ, *[p for d in SOLO.values() for p in d.values()]):
        if os.path.exists(f): h.update(open(f, "rb").read())
    return "gaps5:" + h.hexdigest()[:16]
