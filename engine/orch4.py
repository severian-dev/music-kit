"""Orchestra additions (docs/SPEC-RIFF-ORCH.md): a punchier short articulation and three small high voices.
  stab   a new `art` for vln1, vln2, vla, vc, cb, hn, tbn, tuba and bsn: the part's Sonatina staccato with VSCO 2 CE's closer, brighter
         spiccato or staccato on top (where VSCO has the instrument), a lift at 2.2 kHz for the bow's or the lips' bite, the first
         40 ms of each note pushed up, and the room tail cut 50 ms after the note ends. For clipped, pointed low
         strings and brass. Set 1 dB over the part's own `short` (measured in memory per part, energy over a
         run of eight notes, then the part's short gain, velocity table and shelf as play_theme4 gives them), so swapping short
         for stab changes the bite, not the balance.
  bow    a new `art` for vla and vc: the stab with a close bow layer riding the first part of each note:
         Sonatina's solo viola or cello marcato, filtered to its nasal band and scrape, its pitch pushed up into the note (it starts 15 to 45 cents flat), and
         developing per note in one of three ways (BOW_DEV): bite (hits and falls away), dig (grows into the note), lean (holds
         through most of it). Accent-shaped notes dig, harder; flat notes take one by turns (seeded by the note, so renders repeat).
         The bow adds on top of the stab's level (BOW_DB in the attack), so the violas and cellos come forward against the brass.
  damp   a new `art` for xylo, marimba and glock: the same note with its ring cut short (DAMP: the ring lasts the written length,
         at most 0.15 s, then a 40 ms fade; the room still rings), for a dense mix.
  picc   Sonatina's solo piccolo (C5 to C8): legato (sustain), short (staccato). The whistle that makes the very fast little turns.
  xylo   Sonatina's xylophone (G4 to C8, one-shot, any art): the hard, hollow mallet answer.
  marimba  Sonatina's marimba hits (C2 to C7, one-shot, any art): the rounder, softer mallet.
Levels of the new parts: set in memory (as voices4 sets vox): a note in the middle of the range at vel 0.8 has RMS 0.05 over its
first 0.5 s. MIX: set so a single short answer reads over the electro kit's kick; PAN and WET near the flute's and glockenspiel's. Nothing is written to a calibration file.
A theme that uses none of this renders exactly as before: install() only adds table entries for the new names and wraps the part
renderer for `stab` notes and the new parts; remix4's cache key leaves them out (uses()).
usage: play_theme4 calls install() at import; nothing to call by hand."""
import hashlib, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import packs4 as K

SR = K.SR; SSO = K.SSO; SP = K.SP; BP = K.BP; WP = K.WP; VS = f"{K.CORE}/vsco2ce"
PARTS = ("picc", "xylo", "marimba")
MIX = {"picc": -7, "xylo": -10, "marimba": -6}; PAN = {"picc": -0.15, "xylo": -0.3, "marimba": 0.3}; WET = {"picc": 60, "xylo": 55, "marimba": 55}
WHICH = {"picc": "SSO Piccolo Solo (sustain, staccato)", "xylo": "SSO Xylophone", "marimba": "SSO Marimba Hits"}
RANGES = {"picc": ("C5", "C8"), "xylo": ("G4", "C8"), "marimba": ("C2", "C7")}  # render_theme3 holds the same
REF_NOTE = {"picc": 84, "xylo": 84, "marimba": 72}


def table():
    picc = f"{WP}/Piccolo Solo"
    return {"picc": {"legato": [K.L("sfz", f"{picc} Sustain (looped, decay).sfz", "cc1", lo=72, hi=103)],
                     "long": [K.L("sfz", f"{picc} Sustain (looped, decay).sfz", "cc1", slow=True, lo=72, hi=103)],
                     "short": [K.L("sfz", f"{picc} Staccato.sfz", lo=72, hi=103)]},
            "xylo": {"*": [K.L("sfz", f"{SSO}/Percussion/Xylophone.sfz", shift=-24, lo=67, hi=106)]},  # SSO maps it two octaves under its sound
            "marimba": {"*": [K.L("sfz", f"{SSO}/Percussion/Marimba Hits.sfz", lo=36, hi=96)]}}


# ---------- stab ----------
STAB_PARTS = ("vln1", "vln2", "vla", "vc", "cb", "hn", "tbn", "tuba", "bsn")
STAB_SRC = {"vln1": (f"{SP}/1st Violins Staccato.sfz", f"{VS}/ViolinEnsSpic.sfz", 2.0), "vln2": (f"{SP}/2nd Violins Staccato.sfz", f"{VS}/ViolinEnsSpic.sfz", 2.0),
            "vla": (f"{SP}/Violas Staccato.sfz", f"{VS}/ViolaEnsSpic.sfz", 1.6), "vc": (f"{SP}/Celli Staccato.sfz", f"{VS}/CelloEnsSpic.sfz", 5.4),
            "cb": (f"{SP}/Basses Staccato.sfz", f"{VS}/ContrabassSpic.sfz", 3.9), "hn": (f"{BP}/Horns Staccato.sfz", f"{VS}/FHornStac.sfz", -2.5),
            "tbn": (f"{BP}/Trombones Staccato.sfz", f"{VS}/TromboneStac.sfz", 7.8), "tuba": (f"{BP}/Tuba Staccato.sfz", f"{VS}/TubaStac.sfz", 8.0),
            "bsn": (f"{WP}/Bassoons Staccato.sfz", None, 0.0)}
STAB_EQ = [("peak", 2200, 0.9, 3.0)]
STAB_PUSH = (3.0, 0.04)  # dB over the first seconds of each note, falling to 0
STAB_TAIL = 0.05  # seconds the room rings after the note's end before it is cut (a 30 ms fade)
STAB_OVER_SHORT = 1.0  # dB
BOW_SRC = {"vla": f"{SP}/Viola Solo Marcato.sfz", "vc": f"{SP}/Cello Solo Marcato.sfz"}
BOW_DB = 6.0  # the bow layer's energy over each note's first 150 ms against the section stab's there (before its shaping); it
# adds on top of the stab's level (stab_gain is matched without it), so the violas' and cellos' attacks come forward
BOW_EQ = [("hp", 250, 0.7), ("peak", 1150, 1.0, 6.0), ("peak", 3400, 1.0, 6.0)]  # the nasal band and the scrape
# how the bow develops: (envelope times from the onset, s; envelope dB; push cents at the onset; push time, s). lean's last two
# times are fractions of the note's length (negative numbers below).
BOW_DEV = {"bite": ([0.0, 0.006, 0.05, 0.13], [-30.0, 0.0, -5.0, -40.0], -25.0, 0.04),
           "dig": ([0.0, 0.012, 0.075, 0.2], [-16.0, -5.0, 2.0, -40.0], -45.0, 0.08),
           "lean": ([0.0, 0.008, -0.6, -1.0], [-30.0, -2.0, -3.0, -40.0], -15.0, 0.03)}
BOW_TURN = ("bite", "lean", "dig", "bite", "lean")  # flat notes, by the note's seed
DAMP = (0.15, 0.04)  # the damped mallets' longest ring (s) and its fade (s)


_keys = {}


def sfz_span(path):
    """(lowest, highest) key an SFZ maps (its lokey, hikey and key opcodes, numbers or note names, through its #includes)"""
    if path in _keys: return _keys[path]
    names = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
    def num(v):
        if v.lstrip("-").isdigit(): return int(v)
        m = re.fullmatch(r"([a-g])(#|b)?(-?\d)", v.lower())
        return 12 * (int(m[3]) + 1) + names[m[1]] + (1 if m[2] == "#" else -1 if m[2] == "b" else 0) if m else None
    def text(p, depth=0):
        s = open(p, errors="replace").read()
        if depth < 3:
            for inc in re.findall(r'#include\s+"([^"]+)"', s):
                q = os.path.join(os.path.dirname(p), inc)
                if os.path.exists(q): s += text(q, depth + 1)
        return s
    ks = [num(v) for v in re.findall(r"\b(?:lokey|hikey|key)=([\w#-]+)", text(path))]; ks = [k for k in ks if k is not None]
    _keys[path] = (min(ks), max(ks)) if ks else (0, 127); return _keys[path]


def stab_layers(part):
    sso, vs, db = STAB_SRC[part]; out = [K.L("sfz", sso, lo=sfz_span(sso)[0], hi=sfz_span(sso)[1])]
    if vs: out.append(K.L("sfz", vs, db=db, lo=sfz_span(vs)[0], hi=sfz_span(vs)[1]))
    return out


def bow_dev(part, m, b, shape):
    import zlib
    if shape == "accent": return "dig", 2.0
    return BOW_TURN[zlib.crc32(f"{part}-{m}-{b:.3f}".encode()) % len(BOW_TURN)], 0.0


def bow_raw(part, ns, bpm, tag):
    """the bow layer for the stab notes ns (m, b, nb, v, s, art): the solo marcato, filtered, pitch-pushed and enveloped per note"""
    from scipy.signal import sosfilt
    lay = K.L("sfz", BOW_SRC[part], lo=sfz_span(BOW_SRC[part])[0], hi=sfz_span(BOW_SRC[part])[1])
    x = K.sfz_engine(lay, [(m, b, max(nb, 0.5), v, "flat", "short") for m, b, nb, v, s, a in ns], bpm, f"{tag}-bow")
    x = sosfilt(np.array([K.biquad(*r) for r in BOW_EQ]), x, axis=0); n = len(x); spb = 60 / bpm
    idx = np.arange(n, dtype=np.float64); env = np.zeros(n); ons = sorted({round(b * spb * SR) for _, b, *_ in ns})
    for m, b, nb, v, s, a in sorted(ns, key=lambda q: q[1]):
        a0 = round(b * spb * SR)
        if a0 >= n: continue
        nxt = min(n, next((o for o in ons if o > a0), n)); dev, xdb = bow_dev(part, m, b, s); ts, dbs, cents, pt = BOW_DEV[dev]
        ln = nb * spb; ts = [t if t >= 0 else -t * ln for t in ts]; ts = list(np.maximum.accumulate(ts))
        t = np.arange(nxt - a0) / SR; env[a0:nxt] = np.maximum(env[a0:nxt], 10 ** ((np.interp(t, ts, dbs) + xdb) / 20))
        L = min(int(pt * SR), nxt - a0); c = np.linspace(cents, 0, L); D = np.cumsum(2 ** (c / 1200) - 1)
        if L: idx[a0:a0 + L] += D; idx[a0 + L:nxt] += D[-1]
    idx = np.clip(idx, 0, n - 1); y = np.stack([np.interp(idx, np.arange(n), x[:, c]) for c in range(x.shape[1])], 1)
    return y * env[:, None]


_bow_gain = {}


def bow_gain(part, bpm=120):
    """BOW_DB: the bow layer against the section stab over the first 150 ms of each note of a run of eight (the stab calibration's)"""
    if part not in _bow_gain:
        import render_theme3 as R3
        lo, hi = (R3.midi(x) for x in R3.RANGE[part]); m = (lo + hi) // 2; ps = [max(lo, min(hi, m + d)) for d in (-7, -3, 0, 4)]
        ns = [(ps[i % 4], i * 0.5, 0.5, 0.8, "flat", "short") for i in range(8)]; spb = 60 / bpm
        st = None
        for j, lay in enumerate(stab_layers(part)): st = K.addto(st, K.sfz_engine(lay, ns, bpm, f"bowcal-st{j}") * 10 ** (lay["db"] / 20))
        bw = bow_raw(part, [(m_, b, nb, v, "accent", a) for m_, b, nb, v, s, a in ns], bpm, "bowcal")
        w = lambda x: float(sum(np.sum(x[round(b * spb * SR):round(b * spb * SR) + int(0.15 * SR)] ** 2) for _, b, *_ in ns)) + 1e-30
        _bow_gain[part] = np.sqrt(w(st) / w(bw)) * 10 ** (BOW_DB / 20)
    return _bow_gain[part]


def stab_raw(part, notes, bpm, tag, bow=True):
    """the stab notes through the layers, pushed, gated and lifted; dry stereo, before the part's level"""
    from scipy.signal import sosfilt
    ns = [(m, b, nb, v, s, "short") for _, m, b, nb, v, s, a in notes]; out = None
    for j, lay in enumerate(stab_layers(part)): out = K.addto(out, K.sfz_engine(lay, ns, bpm, f"{tag}-stab{j}") * 10 ** (lay["db"] / 20))
    bw = [x for x, (*_, a) in zip(ns, notes) if a == "bow"]
    if bow and part in BOW_SRC and bw: out = K.addto(out, bow_raw(part, bw, bpm, tag) * bow_gain(part, bpm))
    n = len(out) + SR // 4; out = np.concatenate([out, np.zeros((SR // 4, 2))]); spb = 60 / bpm
    push = np.zeros(n); gate = np.zeros(n); fd = int(0.03 * SR); tl = int(STAB_TAIL * SR)
    for m, b, nb, v, s, a in ns:
        a0 = round(b * spb * SR); e = round((b + nb) * spb * SR); L = int(STAB_PUSH[1] * SR)
        seg = np.linspace(STAB_PUSH[0], 0, L); push[a0:a0 + L] = np.maximum(push[a0:a0 + L], seg[:max(0, min(L, n - a0))])
        gate[a0:min(n, e + tl)] = 1.0; f = gate[e + tl:e + tl + fd]; gate[e + tl:e + tl + fd] = np.maximum(f, np.linspace(1, 0, len(f)))
    y = out * (10 ** (push / 20) * gate)[:, None]
    return sosfilt(np.array([K.biquad(*r) for r in STAB_EQ]), y, axis=0)


_stab_gain = {}


def stab_gain(part, orig, bpm=120):
    """dB-matched gain: a run of eight short notes on the part, rendered as `short` (orig, no calibration) and as stab, energy
    STAB_OVER_SHORT apart; in a render the part's own short gain, velocity table and shelf then apply to both alike"""
    if part not in _stab_gain:
        import render_theme3 as R3
        lo, hi = (R3.midi(x) for x in R3.RANGE[part]); m = (lo + hi) // 2; ps = [max(lo, min(hi, m + d)) for d in (-7, -3, 0, 4)]
        run = [(part, ps[i % 4], i * 0.5, 0.5, 0.8, "flat", "short") for i in range(8)]
        en = lambda x: float(np.sum(x ** 2)) + 1e-30
        a = orig(part, run, bpm, "stabcal", {}); b = stab_raw(part, [(p, m_, b_, nb, v, s, "stab") for p, m_, b_, nb, v, s, _ in run], bpm, "stabcal", bow=False)
        _stab_gain[part] = np.sqrt(en(a) / en(b)) * 10 ** (STAB_OVER_SHORT / 20)
    return _stab_gain[part]


def damp(y, notes, bpm):
    """y with each note's ring cut DAMP[0] (or its written length, if shorter) after its onset, a DAMP[1] fade"""
    n = len(y); g = np.zeros(n); spb = 60 / bpm; fd = int(DAMP[1] * SR)
    for _, m, b, nb, *_ in notes:
        a0 = round(b * spb * SR); e = min(n, a0 + int(min(nb * spb, DAMP[0]) * SR)); g[a0:e] = 1.0
        f = g[e:e + fd]; g[e:e + len(f)] = np.maximum(f, np.linspace(1, 0, fd)[:len(f)])
    return y * g[:, None]


# ---------- levels and registration ----------
_gain = {}


def part_gain(P4, p):
    if p not in _gain:
        x = P4.BASE_PART_AUDIO4(p, [(p, REF_NOTE[p], 0.0, 1.0, 0.8, "flat", "legato")], 120, f"{p}cal", {})
        _gain[p] = 0.05 / (float(np.sqrt(np.mean(x[:SR // 2] ** 2))) + 1e-12)
    return _gain[p]


def uses(d):
    secs = [d.get("opening") or {}] + [s for s in (d.get("loops") or []) if isinstance(s, dict)]
    ns = [n for s in secs for n in (s.get("notes") or []) if isinstance(n, list) and n]
    return any(n[0] in PARTS or (len(n) > 7 and n[7] in ("stab", "bow", "damp")) for n in ns) or \
        any(p in (d.get("levels") or {}) or p in (d.get("pan") or {}) for p in PARTS)


def fingerprint():
    return "orch4:" + hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:16]


def install(P4):
    """registers picc, xylo and marimba in play_theme4's shared tables, wraps its part renderer (stab notes, the new parts) and its
    calibration (the new parts' gains, in memory); returns the wrapped calibration"""
    for p, t in table().items(): K.INST.setdefault(p, t); K.WHICH.setdefault(p, WHICH[p])
    for p in PARTS: P4.MIX.setdefault(p, MIX[p]); P4.PAN.setdefault(p, PAN[p]); P4.WET.setdefault(p, WET[p])
    orig_pa = P4.part_audio4

    def part_audio4(part, notes, bpm, tag, kg=None):
        if part in STAB_PARTS and any(n[6] in ("stab", "bow") for n in notes):
            st = [n for n in notes if n[6] in ("stab", "bow")]; rest = [n for n in notes if n[6] not in ("stab", "bow")]
            kg = kg or {}; y = stab_raw(part, st, bpm, f"{tag}-{part}") * stab_gain(part, orig_pa) * kg.get("short", 1.0)
            y = K.shelf(K.vel_gain(y, [n[1:] for n in st], bpm, kg.get("_vel")), kg.get("_shelf", 0))  # as play_theme4 finishes a part
            return K.addto(y, orig_pa(part, rest, bpm, tag, kg)) if rest else y
        if part in ("xylo", "marimba", "glock") and any(n[6] == "damp" for n in notes):
            dm = [n for n in notes if n[6] == "damp"]; rest = [n for n in notes if n[6] != "damp"]
            y = damp(orig_pa(part, [tuple(n[:6]) + ("legato",) for n in dm], bpm, f"{tag}-damp", kg), dm, bpm)
            return K.addto(y, orig_pa(part, rest, bpm, tag, kg)) if rest else y
        return orig_pa(part, notes, bpm, tag, kg)
    P4.part_audio4 = part_audio4
    orig = P4.calibration

    def calibration(parts, kithits):
        cal = orig([p for p in parts if p not in PARTS], kithits)
        return {**cal, **{p: part_gain(P4, p) for p in parts if p in PARTS}}
    calibration.__doc__ = (orig.__doc__ or "") + "\n    (orch4: picc, xylo and marimba gains are added in memory, see orch4.part_gain)"
    return calibration
