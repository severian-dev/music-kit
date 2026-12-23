"""Orchestra and choir attacks (docs/SPEC-ORCH5.md): new `art` names (a note's eighth item) that put real
attacks and more players on notes already written. Swap the art word; pitch, timing, length, velocity and shape stay.
  strings (vln1 vln2 vla vc cb):
    spic       ensemble spiccato: VSCO 2 CE's section spiccato with Sonatina's staccato under it and a touch of col legno (the wood),
               cut 0.16 s after the onset at most. Bouncing, very short.
    stacc      staccato with mass: Sonatina's section staccato and VSCO's spiccato about equal, a pizzicato under them for the pluck;
               cut at the written length (0.32 s at most).
    marc       short marcato: Sonatina's section marcato played hard, its front doubled by the staccato and spiccato, col legno for the
               bite; falls 5 dB over the note; cut at the written length (0.6 s at most).
    marc-long  accented long: marc's front (the first 0.18 s) into both libraries' sustains, held for the written length.
    bloom      a swell into a cut: both sustains, from 20 dB down up to 3 dB over, brightening as it grows, cut at the written end.
  brass (hn tpt tbn tuba):
    stacc      a stab: Sonatina's section staccato, VSCO's staccato and the marcato's first 0.18 s, driven into a soft clip (the blare)
               and lifted at 1.6 kHz; cut at the written length (0.3 s at most).
    marc       short marcato with blare: falls 6 dB over the note; 0.7 s at most.
    marc-long  marcato front into the sustains, blared, held.
    bloom      a swell into a cut that brightens as it gets louder (the drive grows with the level).
    fall       hit, a small dip, back up, then the pitch falls off at the end (up to 9 semitones over the last 0.45 s, fading out).
  choir:
    mass-short a massed wordless choir hit: three recordings per note (the note's own and its neighbours', other singers), each
               onto the full "ah" at once (no slow swell), detuned and a few ms apart; a cloud of very short unvoiced bursts (the
               choir's consonants, high-passed so no vowel or syllable is heard in them) spread over 30 ms around the onset.
    mass-long  the same onset into a held vowel; the note's shape works as on legato; a 0.25 s release.
    mass-bloom the held vowel swelling from 22 dB down into a cut at the written end, no consonants.
Mass: strings and brass longs get a second, delayed and gently moving copy (17 and 23 ms, left and right) under them, so a long note
fills more of the stereo field. Attacks: every patch runs a transient emphasis and a bite push on the first tens of ms.
Levels: each patch is matched in energy to the art it replaces on the same part (REF: a run of short notes for the shorts, two held
notes for the longs), plus OVER dB, measured in memory per part at first use. In a render the part's own gain for that art, its
velocity table and its top-end shelf then apply as play_theme4 gives them (as orch4's stab). Nothing is written to a calibration file.
Sources (CREDITS.md): Sonatina Symphonic Orchestra 4.0 (CC Sampling Plus 1.0, credit owed), VSCO 2 CE (CC0),
272 Merry Orks consonants (CC0; packs/core/voices/src/orks). No new download.
A theme that uses none of these arts renders exactly as before: install() wraps play_theme4's part renderer (and sets4's wrapper, so
the main set's own trumpet and violin layers stay off these notes) only for notes carrying them; remix4's key hashes this file only
for a theme that uses them (uses()).
usage: play_theme4 calls install() at import.  audition (tools venv, P4_TMP set):  orch5.py alone [out dir]"""
import hashlib, os, sys, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import packs4 as K, orch4 as OR4

SR = K.SR; SP = K.SP; BP = K.BP; SSO = K.SSO; VS = f"{K.CORE}/vsco2ce"
STR_PARTS = ("vln1", "vln2", "vla", "vc", "cb"); BR_PARTS = ("hn", "tpt", "tbn", "tuba")
STR_ARTS = ("spic", "stacc", "marc", "marc-long", "bloom"); BR_ARTS = ("stacc", "marc", "marc-long", "bloom", "fall")
CH_ARTS = ("mass-short", "mass-long", "mass-bloom")
ARTS = {**{p: STR_ARTS for p in STR_PARTS}, **{p: BR_ARTS for p in BR_PARTS}, "choir": CH_ARTS}

# ---------- sources ----------
SEC = {"vln1": "1st Violins", "vln2": "2nd Violins", "vla": "Violas", "vc": "Celli", "cb": "Basses"}
VSE = {"vln1": "ViolinEns", "vln2": "ViolinEns", "vla": "ViolaEns", "vc": "CelloEns", "cb": "Contrabass"}
VS_SUS = {"vln1": "ViolinEnsSusVib", "vln2": "ViolinEnsSusVib", "vla": "ViolaEnsSusVib", "vc": "CelloEnsSusVib", "cb": "ContrabassSusVB"}
BSEC = {"hn": "Horns", "tpt": "Trumpets", "tbn": "Trombones", "tuba": "Tuba"}
BSUS = {"hn": "Sustain", "tpt": "Sustain (looped)", "tbn": "Sustain (looped)", "tuba": "Sustain (looped)"}
VS_B = {"hn": "FHorn", "tpt": "Trumpet", "tbn": "Trombone", "tuba": "Tuba"}
VIB = {21: 64}


def src(part, key):
    """(sfz path, mode, cc, marc) for a source key"""
    if part in STR_PARTS:
        s = f"{SP}/{SEC[part]}"
        return {"sso_stacc": (f"{s} Staccato.sfz", "vel", None, False), "sso_marc": (f"{s} Marcato.sfz", "vel", VIB, True),
                "sso_sus": (f"{s} Sustain.sfz", "cc1", VIB if part != "cb" else {21: 40}, False), "sso_pizz": (f"{s} Pizzicato.sfz", "vel", None, False),
                "sso_legno": (f"{s} Col Legno.sfz", "vel", None, False), "vs_spic": (f"{VS}/{VSE[part]}Spic.sfz", "vel", None, False),
                "vs_sus": (f"{VS}/{VS_SUS[part]}.sfz", "vel", None, False)}[key]
    b = f"{BP}/{BSEC[part]}"
    return {"sso_stacc": (f"{b} Staccato.sfz", "vel", None, False), "sso_marc": (f"{b} Marcato.sfz", "vel", None, True),
            "sso_sus": (f"{b} {BSUS[part]}.sfz", "cc1", None, False), "vs_stac": (f"{VS}/{VS_B[part]}Stac.sfz", "vel", None, False),
            "vs_sus": (f"{VS}/{VS_B[part]}Sus.sfz", "vel", None, False)}[key]


def layer(part, key):
    path, mode, cc, marc = src(part, key); lo, hi = OR4.sfz_span(path)
    return K.L("sfz", path, mode, cc=cc, lo=lo, hi=hi, **({"marc": True} if marc else {}))


# ---------- recipes ----------
# a recipe: stacks (layers [(source, dB)] and the envelope they get, "front" (the attack only, FRONT seconds) or "note"), the note
# envelope (env), post stages: exc (attack exciter: high-pass Hz, dB, seconds), trans (transient emphasis, dB), blare (soft-clip drive
# against the part's reference note; 0 off), eq [(kind, Hz, q, dB)], double (the mass copy, dB; None off); ref (the art it is
# level-matched to: "short" or "long") and over (dB above it)
# env: gate (longest ring s, tail s after the written end or the longest, fade s), push (dB, s), decay (dB over the note), cresc
# (from dB, to dB), dip (dB, at s, back by s), fall (semitones, seconds)
STR_EQ = [("peak", 2200, 0.9, 2.5)]  # the bow's bite on the string shorts (as orch4's stab)
REC = {
    ("str", "spic"): dict(stacks=[([("vs_spic", 0.0), ("sso_stacc", -5.0), ("sso_legno", -14.0)], "note")],
                          env=dict(gate=(0.16, 0.035, 0.03), push=(4.0, 0.05)), exc=(2500, 6.0, 0.035), trans=6.0, eq=STR_EQ, ref="short", over=0.0),
    ("str", "stacc"): dict(stacks=[([("sso_stacc", 0.0), ("vs_spic", -1.0), ("sso_pizz", -10.0)], "note")],
                           env=dict(gate=(0.32, 0.06, 0.03), push=(3.0, 0.06)), exc=(2500, 4.0, 0.04), trans=5.0, eq=STR_EQ, ref="short", over=0.5),
    ("str", "marc"): dict(stacks=[([("sso_marc", 0.0), ("sso_legno", -16.0)], "note"), ([("sso_stacc", -3.0), ("vs_spic", -3.0)], "front")],
                          env=dict(gate=(0.6, 0.08, 0.04), push=(4.0, 0.08), decay=-5.0), exc=(2200, 6.0, 0.05), trans=6.0, eq=STR_EQ, ref="short", over=1.5),
    ("str", "marc-long"): dict(stacks=[([("sso_sus", 0.0), ("vs_sus", -1.0)], "note"), ([("sso_marc", 0.0), ("sso_stacc", -2.0), ("vs_spic", -3.0), ("sso_legno", -16.0)], "front")],
                               env=dict(push=(3.0, 0.08), dip=(-4.0, 0.12, 0.5)), exc=(2200, 5.0, 0.05), trans=4.0, double=-6.0, ref="accent", over=0.5),
    ("str", "bloom"): dict(stacks=[([("sso_sus", 0.0), ("vs_sus", -1.0)], "note")], env=dict(cresc=(-20.0, 3.0), gate=(None, 0.0, 0.03)),
                           bright=(2500, 5.0), double=-6.0, ref="long", over=-1.0),
    ("br", "stacc"): dict(stacks=[([("sso_stacc", 0.0), ("vs_stac", -1.0)], "note"), ([("sso_marc", -4.0)], "front")],
                          env=dict(gate=(0.3, 0.05, 0.03), push=(3.0, 0.05)), exc=(1800, 3.0, 0.04), trans=4.0, blare=1.7,
                          eq=[("peak", 1600, 0.9, 3.0)], ref="short", over=0.5),
    ("br", "marc"): dict(stacks=[([("sso_marc", 0.0)], "note"), ([("vs_stac", -2.0)], "front")],
                         env=dict(gate=(0.7, 0.08, 0.04), push=(4.0, 0.08), decay=-6.0), exc=(1800, 4.0, 0.05), trans=4.0, blare=1.9,
                         eq=[("peak", 1600, 0.9, 3.0)], ref="short", over=1.0),
    ("br", "marc-long"): dict(stacks=[([("sso_sus", 0.0), ("vs_sus", -2.0)], "note"), ([("sso_marc", 0.0), ("vs_stac", -3.0)], "front")],
                              env=dict(push=(3.0, 0.08), dip=(-3.0, 0.15, 0.6)), exc=(1800, 3.0, 0.05), trans=3.0, blare=1.6,
                              eq=[("peak", 1600, 0.9, 2.0)], double=-7.0, ref="accent", over=0.5),
    ("br", "bloom"): dict(stacks=[([("sso_sus", 0.0), ("vs_sus", -2.0)], "note")], env=dict(cresc=(-20.0, 3.0), gate=(None, 0.0, 0.03)),
                          blare=2.2, eq=[("peak", 1600, 0.9, 2.0)], double=-7.0, ref="long", over=-1.0),
    ("br", "fall"): dict(stacks=[([("sso_sus", 0.0), ("vs_sus", -2.0)], "note"), ([("sso_marc", 0.0), ("vs_stac", -3.0)], "front")],
                         env=dict(push=(3.0, 0.08), dip=(-5.0, 0.15, 0.35), fall=(9.0, 0.45)), exc=(1800, 3.0, 0.05), trans=3.0, blare=1.8,
                         eq=[("peak", 1600, 0.9, 2.0)], ref="accent-mid", over=0.5),
}
SHARP = {"short": (0.006, 14.0, 0.15), "long": (0.01, 10.0, 0.15)}  # attack restorer per kind of patch: (rise time constant s, most dB, window s)
LAYER_PAN = (-0.25, 0.25, 0.1, -0.1)  # each layer of a stack in its own seat (before the part's pan): more stereo field, as sections sit apart
LAT_MAX = 0.04  # a source whose sound starts later than its note (Sonatina's marcato: up to 36 ms) is played that much earlier, up to this
FRONT = 0.18  # seconds the front stack plays from each onset (then a 40 ms fade)
DOUBLE = ((0.017, 0.023), 0.003, 0.35)  # the mass copy: delays left, right (s), their sway (s) and its rate (Hz)
REF_RUN = {"short": ("short", 0.5, 8, "flat"), "accent": ("legato", 4.0, 2, "accent"), "long": ("legato", 4.0, 2, "cresc"),
           "accent-mid": ("legato", 1.5, 4, "accent")}
OVER_KEY = {"short": "short", "accent": "accent", "long": "long", "accent-mid": "accent"}


def fam(part):
    return "str" if part in STR_PARTS else "br" if part in BR_PARTS else "ch"


# ---------- envelopes ----------
def note_env(e, ln, n, front=False):
    """one note's gain (linear, n samples from its onset) for a note of ln seconds: the recipe's envelope e"""
    t = np.arange(n) / SR; db = np.zeros(n)
    if front: db += np.where(t < FRONT, 0.0, np.interp(t, [FRONT, FRONT + 0.04], [0.0, -80.0]))
    if "push" in e: d, pt = e["push"]; db += np.interp(t, [0, pt], [d, 0.0])
    if "decay" in e: db += np.interp(t, [0.06, max(0.07, ln)], [0.0, e["decay"]])
    if "dip" in e: d, at, back = e["dip"]; db += np.interp(t, [0, 0.02, at, back], [0.0, 0.0, d, 0.0])
    if "cresc" in e:
        a, b = e["cresc"]; f = np.clip(t / max(ln, 0.05), 0, 1) ** 1.6; db += a + (b - a) * f
    end = ln
    if "gate" in e:
        mx, tail, fd = e["gate"]; end = (min(ln, mx) if mx else ln) + tail
        db += np.interp(t, [end, end + fd], [0.0, -80.0])
    if "fall" in e:
        st, fl = e["fall"]; f0 = max(0.12, ln - min(fl, 0.6 * ln)); db += np.interp(t, [f0, ln, ln + 0.03], [1.0, -36.0, -80.0]) * (t >= f0)
    return 10 ** (db / 20)


def env_curve(ns, bpm, n, e, front=False):
    """the envelope over a whole render: each note's (note_env) from its onset; where notes overlap, the louder"""
    g = np.zeros(n); spb = 60 / bpm; done = set()
    for m, b, nb, *_ in ns:
        a0 = round(b * spb * SR); ln = nb * spb
        if (a0, round(ln, 4)) in done or a0 >= n: continue
        done.add((a0, round(ln, 4))); L = min(n - a0, int((ln + 1.5) * SR)); g[a0:a0 + L] = np.maximum(g[a0:a0 + L], note_env(e, ln, L, front))
    return g


def sos(rows):
    return np.array([K.biquad(*r) for r in rows])


def exciter(x, ns, bpm, hz, db, t):
    """the attack's top end lifted: x's band above hz, db louder over the first t seconds of each onset (a raised-cosine fade)"""
    from scipy.signal import sosfilt
    hp = sosfilt(sos([("hp", hz, 0.7), ("hp", hz, 0.7)]), x, axis=0); w = np.zeros(len(x)); L = int(t * SR); spb = 60 / bpm
    win = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, L))
    for _, b, *_ in ns:
        a0 = round(b * spb * SR); k = min(L, len(x) - a0)
        if k > 0: w[a0:a0 + k] = np.maximum(w[a0:a0 + k], win[:k])
    return x + hp * ((10 ** (db / 20) - 1) * w)[:, None]


def doubled(x, db):
    """x with its mass copy: each side delayed (DOUBLE) with a slow sway, db under (pitch moves a few cents with the sway)"""
    (dl, dr), sw, hz = DOUBLE; n = len(x); t = np.arange(n) / SR; out = x.copy(); g = 10 ** (db / 20)
    for c, (d, ph) in enumerate(((dl, 0.0), (dr, 1.7))):
        idx = np.arange(n) - (d + sw * np.sin(2 * np.pi * hz * t + ph)) * SR
        out[:, c] += g * np.interp(idx, np.arange(n), x[:, c], left=0.0)
    return out


_ref_pk = {}


def ref_peak(part):
    """the part's reference note (middle of its range, vel 0.8, its marcato source), peak level: the blare's drive is set against it"""
    if part not in _ref_pk:
        import render_theme3 as R3
        lo, hi = (R3.midi(x) for x in R3.RANGE[part]); x = K.sfz_engine(layer(part, "sso_marc"), [((lo + hi) // 2, 0.0, 2.0, 0.8, "flat", "legato")], 120, f"o5pk-{part}")
        _ref_pk[part] = float(np.percentile(np.abs(x[:SR]), 99.9)) + 1e-9
    return _ref_pk[part]


def blare(x, part, drive):
    """soft clip (tanh) with the part's reference note driven to `drive`: loud notes gain upper harmonics, quiet ones pass"""
    d = drive / ref_peak(part); return np.tanh(x * d) / d


def fall_bend(y, ns, bpm, st, fl):
    """pitch falls off at the end of each note: from f0 (FALL: the last fl seconds, at most 60% of the note) down st semitones,
    accelerating; reads the audio slower there (y is one onset group's render, notes ns starting together)"""
    spb = 60 / bpm; b = ns[0][1]; ln = max(n[2] for n in ns) * spb; a0 = round(b * spb * SR); f0 = max(0.12, ln - min(fl, 0.6 * ln))
    n = len(y); rate = np.ones(n); i0 = a0 + int(f0 * SR); i1 = min(n, a0 + int(ln * SR))
    if i1 > i0: f = np.linspace(0, 1, i1 - i0) ** 2; rate[i0:i1] = 2 ** (-st * f / 12); rate[i1:] = 2 ** (-st / 12)
    idx = np.concatenate([[0.0], np.cumsum(rate)[:-1]])
    return np.stack([np.interp(idx, np.arange(n), y[:, c]) for c in range(y.shape[1])], 1)


def sharpen(x, ns, bpm, tau, max_db, win):
    """attack restorer: over each onset's first `win` seconds, until the sound first reaches 90% of its peak there, a gain that lifts
    the envelope (1.5 ms RMS) up to a fast rise to that peak (pk (1 - exp(-t / tau))), at most max_db, then a 10 ms return to unity"""
    n = len(x); w = int(0.0015 * SR); e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(w) / w, "same")) + 1e-9; g = np.ones(n)
    W = int(win * SR); spb = 60 / bpm; mg = 10 ** (max_db / 20); tp = int(0.01 * SR)
    for a0 in sorted({round(b * spb * SR) for _, b, *_ in ns}):
        seg = e[a0:a0 + W]
        if len(seg) < 64: continue
        pk = seg.max(); ip = int(np.argmax(seg >= 0.9 * pk)); t = np.arange(ip) / SR
        need = np.clip(pk * (1 - np.exp(-t / tau)) / seg[:ip], 1.0, mg); need = np.concatenate([need, np.linspace(need[-1] if ip else 1.0, 1.0, tp)])
        k = min(len(need), n - a0); g[a0:a0 + k] = np.maximum(g[a0:a0 + k], need[:k])
    g = np.convolve(g, np.ones(48) / 48, "same"); return x * g[:, None]


_lat = {}


def latency(part, key):
    """seconds from a source's note-on to its sound reaching 10% of its peak (the middle note, vel 0.8), at most LAT_MAX"""
    if (part, key) not in _lat:
        import render_theme3 as R3
        lo, hi = (R3.midi(x) for x in R3.RANGE[part]); x = K.sfz_engine(layer(part, key), [((lo + hi) // 2, 0.0, 1.0, 0.8, "flat", "legato")], 120, f"o5lat-{part}")
        w = int(0.0015 * SR); e = np.sqrt(np.convolve((x[:SR] ** 2).mean(1), np.ones(w) / w, "same"))
        _lat[(part, key)] = min(LAT_MAX, float(np.argmax(e >= 0.1 * e.max())) / SR)
    return _lat[(part, key)]


# ---------- strings and brass ----------
def render_sb(part, art, ns, bpm, tag):
    """the notes ns [(m, b, nb, v, shape, art)] on a strings or brass part in one of its orch5 arts: dry stereo, before level"""
    from scipy.signal import sosfilt
    r = REC[(fam(part), art)]; e = r["env"]; out = None
    if "fall" in e and len({round(n[1], 4) for n in ns}) > 1:  # falls bend per onset group
        for j, b in enumerate(sorted({round(n[1], 4) for n in ns})):
            out = K.addto(out, render_sb(part, art, [n for n in ns if round(n[1], 4) == b], bpm, f"{tag}-g{j}"))
        return out
    for si, (lays, kind) in enumerate(r["stacks"]):
        xs = None
        for li, (key, db) in enumerate(lays):
            q = [(m, b, max(nb, 0.5) if kind == "front" or "gate" in e else nb, v, "flat", "legato") for m, b, nb, v, s, a in ns]
            x = K.sfz_engine(layer(part, key), q, bpm, f"{tag}-{si}{key}"); lt = int(latency(part, key) * SR)
            if lt: x = np.concatenate([x[lt:], np.zeros((lt, 2))])
            xs = K.addto(xs, pan2(x, LAYER_PAN[li % len(LAYER_PAN)]) * 10 ** (db / 20))
        xs = xs * env_curve(ns, bpm, len(xs), e if kind == "note" else {"push": e.get("push", (0, 0.05))}, front=kind == "front")[:, None]
        out = K.addto(out, xs)
    out = np.concatenate([out, np.zeros((SR // 4, 2))])
    if "fall" in e: out = fall_bend(out, ns, bpm, *e["fall"])
    if "cresc" not in e: out = sharpen(out, ns, bpm, *SHARP["short" if r["ref"] == "short" else "long"])
    if r.get("exc"): out = exciter(out, ns, bpm, *r["exc"])
    if r.get("bright"):  # bloom: the top end grows with the swell
        hz, db = r["bright"]; hp = sosfilt(sos([("hp", hz, 0.7)]), out, axis=0)
        g = env_curve(ns, bpm, len(out), {"cresc": (0.0, 1.0)}); out = out + hp * ((10 ** (db / 20) - 1) * np.clip(g, 0, 1))[:, None]
    if r.get("trans"): out = K.transient(out, r["trans"])
    if r.get("blare"): out = blare(out, part, r["blare"])
    if r.get("eq"): out = sosfilt(sos(r["eq"]), out, axis=0)
    if r.get("double") is not None: out = doubled(out, r["double"])
    return out


# ---------- choir ----------
CH = f"{SSO}/Chorus - Performance/includes/large-chorus.sfz"
CONS = f"{K.CORE}/voices/src/orks/samples/consonants"
CH_OFF = 0.55  # seconds into each recording where the body starts (the recordings swell for 0.4 to 0.6 s; we skip the swell)
# takes per note: (recording: 0 the note's own, +1/-1 the next one up or down; cents; delay s; pan; dB)
TAKES = ((0, -5.0, 0.0, 0.0, 0.0), (1, 7.0, 0.011, 0.45, -1.5), (-1, -2.0, 0.019, -0.45, -1.5))
CH_REC = {"mass-short": dict(att=0.006, push=(4.0, 0.07), hold_min=0.15, rel=0.09, rel_len=0.35, cons=-9.0, shape=False),
          "mass-long": dict(att=0.012, push=(2.5, 0.12), hold_min=0.2, rel=0.25, rel_len=0.8, cons=-13.0, shape=True),
          "mass-bloom": dict(att=0.03, cresc=(-22.0, 2.0), hold_min=0.2, rel=0.012, rel_len=0.035, cons=None, shape=False)}
CH_EQ = [("peak", 3000, 0.8, 2.0)]  # the vowel's brightness ("big, bright")
CH_REF = {"mass-short": "short", "mass-long": "accent", "mass-bloom": "long"}
CONS_SRC = [(c, i) for c in ("d_from_door", "g_from_get", "b_from_bit") for i in (1, 2)]
CONS_HP = 1800  # the bursts high-passed: their voiced part (the pitch, the vowel) goes, a click and a hiss stay
_regions = None; _wav = {}


def regions():
    """[(keycenter, file, loop_start, loop_end, tune cents, volume dB, pan)] of SSO's large chorus (looped recordings)"""
    global _regions
    if _regions is None:
        import re
        s = open(CH).read(); out = []
        for blk in s.split("<region>")[1:]:
            kv = dict(re.findall(r"(\w+)=(\S+)", blk))
            out.append((note_num(kv.get("pitch_keycenter") or os.path.basename(kv["sample"])[:-4].split("-")[-1]), os.path.normpath(os.path.join(os.path.dirname(os.path.dirname(CH)), kv["sample"])), int(kv["loop_start"]),
                        int(kv["loop_end"]), float(kv.get("tune", 0)), float(kv.get("volume", 0)), float(kv.get("pan", 0))))
        _regions = sorted(out)
    return _regions


def note_num(v):
    names = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}; v = v.lower()
    return 12 * (int(v[-1]) + 1) + names[v[0]] + (1 if "#" in v else 0)


def wav(path):
    if path not in _wav:
        import soundfile as sf
        _wav[path] = sf.read(path, dtype="float64", always_2d=True)
    return _wav[path]


def body(reg, m, cents, dur):
    """dur seconds of one recording's held vowel from CH_OFF at pitch m (crossfade-looped past its loop end), 48 kHz stereo"""
    kc, f, ls, le, tune, vol, pn = reg; x, sr = wav(f); r = 2 ** ((m - kc) / 12 + (tune + cents) / 1200) * sr / SR
    need = int(dur * SR * r) + 4; o = int(CH_OFF * sr); seg = x[o:le]; xf = int(0.05 * sr); lp = x[ls:le]
    while len(seg) < need:
        w = np.linspace(0, 1, xf)[:, None]; seg = np.concatenate([seg[:-xf], seg[-xf:] * (1 - w) + lp[:xf] * w, lp[xf:]])
    idx = np.arange(int(dur * SR)) * r
    y = np.stack([np.interp(idx, np.arange(len(seg)), seg[:, c]) for c in range(2)], 1)
    return y * 10 ** ((vol + 30) / 20)  # SSO's region volumes sit near -30 dB


def ch_env(rc, ln, n, shape):
    t = np.arange(n) / SR; hold = max(ln, rc["hold_min"]); db = np.interp(t, [0, rc["att"]], [-60.0, 0.0])
    if "push" in rc: d, pt = rc["push"]; db += np.interp(t, [0, pt], [d, 0.0])
    if "cresc" in rc: a, b = rc["cresc"]; db += a + (b - a) * np.clip(t / hold, 0, 1) ** 1.6
    if rc["shape"] and shape not in (None, "flat"): db += np.array([K.env_db(shape, min(1.0, x / hold)) for x in t[::240]]).repeat(240)[:n]
    rel = t > hold; db[rel] += np.minimum(-8.686 * (t[rel] - hold) / rc["rel"], 0.0)
    return 10 ** (db / 20)


def pan2(x, p):
    th = (p + 1) * np.pi / 4; return x * np.array([np.sqrt(2) * np.cos(th), np.sqrt(2) * np.sin(th)])


_cons = None


def cons_bank():
    """the consonant bursts: each source's first 40 ms from its attack, high-passed (CONS_HP), with a 12 ms decay"""
    global _cons
    if _cons is None:
        from scipy.signal import sosfilt, resample_poly
        out = []
        for c, i in CONS_SRC:
            x, sr = wav(f"{CONS}/{c}_rr{i}.wav"); x = resample_poly(x.mean(1), 160, 147) if sr == 44100 else x.mean(1)
            a = int(np.argmax(np.abs(x) > 0.1 * np.abs(x).max())); y = x[max(0, a - 48):a + int(0.04 * SR)]
            y = sosfilt(sos([("hp", CONS_HP, 0.7), ("hp", CONS_HP, 0.7)]), y); y = y * np.exp(-np.arange(len(y)) / (0.012 * SR))
            out.append(y / (np.sqrt(np.mean(y ** 2)) + 1e-12))
        _cons = out
    return _cons


def cons_cloud(nv, seed):
    """nv bursts over about 30 ms (most before the onset, as a choir's consonants land), each at its own pitch (a vocal tract a
    bit bigger or smaller), level and place; returns (stereo, samples before the onset)"""
    rng = np.random.default_rng(seed); bank = cons_bank(); pre = int(0.03 * SR); y = np.zeros((pre + int(0.08 * SR), 2))
    for _ in range(nv):
        b = bank[rng.integers(len(bank))]; r = rng.uniform(0.85, 1.2); idx = np.arange(0, len(b) - 1, r)
        s = np.interp(idx, np.arange(len(b)), b) * 10 ** (rng.uniform(-3, 3) / 20); o = pre + int(rng.uniform(-0.028, 0.004) * SR)
        y[o:o + len(s)] += pan2(np.stack([s, s], 1), rng.uniform(-0.8, 0.8))
    return y, pre


def render_choir(art, ns, bpm, tag):
    """choir notes in an orch5 art: the takes per note (recordings read directly, not through sfizz) and per onset the consonant
    cloud; dry stereo, before level"""
    from scipy.signal import sosfilt
    rc = CH_REC[art]; spb = 60 / bpm; regs = regions(); kcs = [r[0] for r in regs]
    end = max(round((b + nb) * spb * SR) for _, b, nb, *_ in ns) + int((rc["rel_len"] + 0.5) * SR) + int(0.1 * SR)
    pre = int(0.05 * SR); out = np.zeros((end + pre, 2)); groups = {}
    for m, b, nb, v, s, a in ns:
        groups.setdefault(round(b * spb * SR), []).append((m, nb, v, s))
        ln = nb * spb; dur = max(ln, rc["hold_min"]) + rc["rel_len"]; near = int(np.argmin([abs(k - m) for k in kcs]))
        seed = zlib.crc32(f"{m}-{b:.4f}-{art}".encode()); rng = np.random.default_rng(seed); vdb = 10 * np.log10(max(v, 0.05) / 0.8)
        for k, cents, dl, pn, db in TAKES:
            j = min(len(regs) - 1, max(0, near + k)); n0 = round((b * spb + dl + rng.uniform(-0.004, 0.004)) * SR) + pre
            y = body(regs[j], m, cents + rng.uniform(-3, 3), dur) * ch_env(rc, ln, int(dur * SR), s)[:, None]
            out[n0:n0 + len(y)] += pan2(y, max(-1, min(1, pn + regs[j][6] / 100 * 0.3))) * 10 ** ((db + vdb) / 20)
    out = sosfilt(sos(CH_EQ), out, axis=0)
    if rc["cons"] is not None:
        for a0, g in sorted(groups.items()):
            w = out[a0 + pre:a0 + pre + int(0.1 * SR)]; ev = float(np.mean(w ** 2)) + 1e-12
            cl, cp = cons_cloud(min(16, 6 + 2 * len(g)), zlib.crc32(f"c{a0}-{art}".encode()))
            cl = cl * np.sqrt(ev / (float(np.mean(cl[cp:cp + int(0.06 * SR)] ** 2)) + 1e-12)) * 10 ** (rc["cons"] / 20)
            s0 = a0 + pre - cp; out[max(0, s0):s0 + len(cl)] += cl[max(0, -s0):]
    out = K.transient(out, 3.0)
    return out[pre:]


# ---------- levels and registration ----------
def raw(part, art, ns, bpm, tag):
    return render_choir(art, ns, bpm, tag) if part == "choir" else render_sb(part, art, ns, bpm, tag)


def ref_key(part, art):
    return CH_REF[art] if part == "choir" else REC[(fam(part), art)]["ref"]


_gain = {}


def gain(part, art, orig):
    """energy match: a reference run on the part (REF_RUN for the art's ref) rendered by the original renderer in the art it
    replaces (no calibration) and in this art, set equal, then OVER dB; in a render the part's calibration key for the ref applies
    to both alike"""
    if (part, art) not in _gain:
        import render_theme3 as R3
        rk = ref_key(part, art); ra, beats, nn, rs = REF_RUN[rk]
        lo, hi = (R3.midi(x) for x in R3.RANGE[part]); m = (lo + hi) // 2
        if part == "choir": lo, hi = max(lo, 50), min(hi, 74); m = 62
        ps = [max(lo, min(hi, m + d)) for d in (-7, -3, 0, 4)]
        run = [(part, ps[i % 4], i * beats, beats, 0.8, rs, ra) for i in range(nn)]
        en = lambda x: float(np.sum(x ** 2)) + 1e-30
        a = orig(part, run, 120, f"o5cal-{part}", {}); b = raw(part, art, [n[1:6] + (art,) for n in run], 120, f"o5cal-{part}-{art}")
        over = 0.0 if part == "choir" else REC[(fam(part), art)]["over"]
        _gain[(part, art)] = np.sqrt(en(a) / en(b)) * 10 ** (over / 20)
    return _gain[(part, art)]


def mine(part, n):
    return part in ARTS and n[6] in ARTS[part]


def render_part(part, notes, bpm, tag, kg, orig):
    """the part's orch5 notes (any arts mixed), each art at its matched level with the part's calibration for its ref key, then the
    part's velocity table and shelf (as play_theme4 finishes a part)"""
    kg = kg or {}; out = None
    for art in sorted({n[6] for n in notes}):
        ns = [tuple(n[1:6]) + (art,) for n in notes if n[6] == art]
        y = raw(part, art, ns, bpm, f"{tag}-{part}-o5{art}") * gain(part, art, orig) * kg.get(OVER_KEY[ref_key(part, art)], 1.0)
        out = K.addto(out, y)
    return K.shelf(K.vel_gain(out, [n[1:] for n in notes], bpm, kg.get("_vel")), kg.get("_shelf", 0))


def uses(d):
    """does a theme (raw JSON) use an orch5 art"""
    secs = [d.get("opening") or {}] + [s for s in (d.get("loops") or []) if isinstance(s, dict)]
    return any(isinstance(n, list) and len(n) > 7 and n[0] in ARTS and n[7] in ARTS[n[0]] for s in secs for n in (s.get("notes") or []))


def fingerprint():
    return "orch5:" + hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:16]


def split_wrap(inner, orig_for_gain):
    def part_audio4(part, notes, bpm, tag, kg=None):
        if part not in ARTS or not any(mine(part, n) for n in notes): return inner(part, notes, bpm, tag, kg)
        mn = [n for n in notes if mine(part, n)]; rest = [n for n in notes if not mine(part, n)]
        y = render_part(part, mn, bpm, tag, kg, orig_for_gain)
        return K.addto(y, inner(part, rest, bpm, tag, kg)) if rest else y
    part_audio4.orch5 = True
    return part_audio4


def install(P4):
    """wraps play_theme4's part renderer for orch5 notes, and sets4's set wrapper so a set's own layers (the main set's VSCO trumpet,
    its violin spiccato) stay off them; returns play_theme4's calibration unchanged (orch5 adds no part)"""
    orig_pa = P4.part_audio4
    if not getattr(orig_pa, "orch5", False): P4.part_audio4 = split_wrap(orig_pa, orig_pa)
    import sets4
    if not getattr(sets4.wrapper, "orch5", False):
        w0 = sets4.wrapper

        def wrapper(s, orig):
            return split_wrap(w0(s, orig), orig_pa)
        wrapper.orch5 = True; sets4.wrapper = wrapper
    return P4.calibration


# ---------- audition ----------
def clip_notes(part, art):
    """an 8 s phrase at 129 bpm for one patch, written for what the patch is for"""
    import render_theme3 as R3
    lo, hi = (R3.midi(x) for x in R3.RANGE[part]); m = (lo + hi) // 2 if part != "choir" else 57
    if part == "choir":
        ch = lambda b, nb, v=0.85, s="flat", ms=(50, 57, 62, 65, 69): [("choir", x, b, nb, v, s, art) for x in ms]
        if art == "mass-short": return ch(0, 0.5) + ch(1.5, 0.5) + ch(3, 0.75) + ch(4, 0.5, 0.95, ms=(48, 55, 60, 64, 67)) + ch(6, 0.5) + ch(8, 1.0, 0.95, ms=(52, 59, 64, 67, 71)) + ch(11, 0.5) + ch(12, 0.5)
        if art == "mass-long": return ch(0, 3.5, 0.85, "accent") + ch(4, 3.5, 0.9, "flat", (48, 55, 60, 64, 67)) + ch(8, 3.0, 0.95, "dim", (52, 59, 64, 67, 71)) + ch(12, 3.5)
        return ch(0, 4.0) + ch(4, 3.0, 0.9, ms=(48, 55, 60, 64, 67)) + ch(8, 4.0, 0.95, ms=(52, 59, 64, 67, 71))
    if art in ("spic", "stacc"):
        return [(part, m + d, 0.5 * i + (0.25 if i % 4 == 3 else 0), 0.25 if art == "spic" else 0.4, 0.85 if i % 2 == 0 else 0.7, "flat", art)
                for i, d in enumerate([0, 0, 7, 5, 3, 3, 0, -2, 0, 0, 7, 5, 3, 5, 7, 12] * 2)]
    if art == "marc":
        return [(part, m + d, b, nb, 0.9, "accent" if i % 2 == 0 else "flat", art)
                for i, (b, d, nb) in enumerate([(0, 0, 0.5), (0.75, 0, 0.5), (1.5, 3, 0.5), (3, 5, 1.0), (4, 7, 0.5), (4.75, 7, 0.5), (5.5, 5, 0.5), (7, 3, 1.0),
                                                (8, 0, 0.5), (8.75, 0, 0.5), (9.5, 3, 0.5), (11, 7, 1.0), (12, 12, 0.5), (12.75, 10, 0.5), (13.5, 7, 0.5), (15, 0, 0.75)])]
    if art == "fall":
        return [(part, m + d, b, nb, 0.9, "flat", art) for b, d, nb in [(0, 0, 1.5), (2, 3, 1.0), (4, 7, 2.0), (8, 5, 1.0), (10, 0, 1.5), (12, 7, 3.0)]]
    return [(part, m + d, 4.0 * i, 3.5, 0.85, "flat", art) for i, d in enumerate([0, 3, 7, 5])]  # marc-long, bloom: four held notes


def audition(out):
    """each patch alone: one 8 s clip per part and art at 129 bpm (dry, the part's calibration and level, -16 LUFS), <part>-<art>.mp3,
    plus the art it replaces on the same notes for comparison, <part>-<art>-was-<old art>.mp3, into out/alone/; returns {clip:
    measurements} (also out/alone/measure.json; lufs_at_part_level is before the -16 LUFS match)"""
    import json, play_theme4 as P4, pyloudnorm as pyln, remix4
    os.makedirs(f"{out}/alone", exist_ok=True); rep = {}; meter = pyln.Meter(SR)
    jobs = [(p, a) for p in STR_PARTS for a in STR_ARTS] + [(p, a) for p in BR_PARTS for a in BR_ARTS] + [("choir", a) for a in CH_ARTS]
    only = os.environ.get("ORCH5_ONLY"); jobs = [j for j in jobs if not only or f"{j[0]}-{j[1]}" in only.split(",") or j[0] in only.split(",")]
    cal = P4.calibration(sorted({p for p, _ in jobs}), [])
    old = {"spic": "short", "stacc": "short", "marc": "stab", "marc-long": "legato", "bloom": "legato", "fall": "legato",
           "mass-short": "short-hard", "mass-long": "legato", "mass-bloom": "legato"}
    for p, a in jobs:
        ns = clip_notes(p, a); kg = P4.keygains(p, cal); g = P4.part_gain(p, cal) * 10 ** (P4.MIX[p] / 20)
        oa = old[a] if not (a == "marc" and p in ("tpt",)) else "short"
        if oa == "stab" and p not in OR4.STAB_PARTS: oa = "short"
        olds = [n[:6] + (oa,) for n in ns]
        if a in ("marc-long", "fall", "mass-long") : olds = [n[:5] + ("accent",) + (oa,) for n in ns]
        if a in ("bloom", "mass-bloom"): olds = [n[:5] + ("cresc",) + (oa,) for n in ns]
        for nm, notes in ((a, ns), (f"{a}-was-{oa}", olds)):
            y = P4.part_audio4(p, notes, 129, f"aud-{p}-{nm}", kg) * g; y = y[:int(8.6 * SR)]
            lu = meter.integrated_loudness(y) if np.abs(y).max() > 0 else -70; yy = y * 10 ** ((-16 - lu) / 20)
            remix4.mp3(np.clip(yy, -1, 1), f"{out}/alone/{p}-{nm}.mp3", 1, "192k")
            rep[f"{p}-{nm}"] = {"lufs_at_part_level": round(lu, 1), **measure(y, notes, 129)}
        print(p, a, rep[f"{p}-{a}"], "| was", rep[f"{p}-{a}-was-{oa}"], flush=True)
    json.dump(rep, open(f"{out}/alone/measure.json", "w"), indent=1); return rep


def measure(y, notes, bpm):
    """attack (10% to 90% of each onset's peak within 0.25 s, median ms), onset sharpness (the largest 5 ms rise in dB within 30 ms
    of the onset, median), energy above 2 kHz in the first 60 ms against the whole note (median dB), width (side/mid dB)"""
    spb = 60 / bpm; m = y.mean(1); w = 96; e = np.sqrt(np.convolve(m ** 2, np.ones(w) / w, "same")) + 1e-9; at, sh, hf = [], [], []
    for b in sorted({n[2] for n in notes}):
        a0 = max(0, round(b * spb * SR) - int(0.03 * SR)); seg = e[a0:a0 + int(0.28 * SR)]
        if len(seg) < 1000: continue
        pk = seg.max(); i10 = int(np.argmax(seg > 0.1 * pk)); i90 = int(np.argmax(seg > 0.9 * pk)); at.append((i90 - i10) / SR * 1000)
        edb = 20 * np.log10(np.maximum(seg, pk * 1e-3)); d = int(0.005 * SR); sh.append(float((edb[d:int(0.06 * SR)] - edb[:int(0.06 * SR) - d]).max()))
        x = m[a0:a0 + int(0.09 * SR)]; f = np.abs(np.fft.rfft(x)) ** 2; fr = np.fft.rfftfreq(len(x), 1 / SR); hf.append(10 * np.log10(f[fr > 2000].sum() / (f.sum() + 1e-20) + 1e-12))
    mid = (y[:, 0] + y[:, 1]) / 2; side = (y[:, 0] - y[:, 1]) / 2
    return {"attack_ms": round(float(np.median(at)), 1), "rise5ms_db": round(float(np.median(sh)), 1), "hf2k_first60ms_db": round(float(np.median(hf)), 1),
            "width_db": round(10 * np.log10((np.sum(side ** 2) + 1e-20) / (np.sum(mid ** 2) + 1e-20)), 1)}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "alone":
        audition(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "orch5"))
    else: print(__doc__)
