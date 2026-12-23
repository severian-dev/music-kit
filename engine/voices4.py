"""Voices for theme files (docs/SPEC-VOICES.md): three parts played from the voices pack (packs/core/voices, whose
sources and licences CREDITS.md lists) and the voice engine (voicesynth4.py).
  choir  Sonatina Symphonic Orchestra's mixed chorus (men below G4, women from G4 up). Each section and two neighbouring
         recordings (other singers) arrive, scoop up to pitch, open their mouths and let go at their own times.
         `art`: legato (held "ah", CC1 follows the shape, an ensemble breath before it); short (an exclamation that
         open-throated shouters start and the choir comes in through, breath first), short-hard (a dark consonant first),
         short-open (straight onto the vowel), short-bright (a brighter exclamation); oo (darker held vowel); hiss (the
         held vowel let go section by section into breath and soft consonants that start inside its decay). An accent-shaped
         legato note gets the short exclamation on top.
  vox    one-shot vocal sounds; `art` names one (render_theme3.VOX). The rhythmic core (ho, ha, hu, huh) is rendered at the
         written pitch from short recorded syllables with their pitch movement squeezed out, formants kept, a growled vowel
         pulsed at the pitch under them, the mouth opening and closing; then saturation, a low-mid body and a very short room.
         `-air` versions start with a breath (the voice still on the beat); `-dry` versions skip the chain. The rest (breath,
         pant, out, grunt, chuckle, yells, shout, squeal, laugh...) are sampled one-shots, transposed from a home note.
  talk   the talking instrument: notes of any length that start as breath and turn into a throat: two recorded voices
         (the second detuned and differently formanted; both jittered and period-doubled) over a growled vowel pulsed at the
         note's pitch; ho-ha and ho-hu turn vowel halfway; chuckle (uneven growled pulses and half-voiced breaths) and tear (a
         straining octave climb) are gestures; breath is a synthesized whisper. `<vowel>-bright` arts are the clean,
         bright instrument as a high answer.
No words: the sources' phrases and numbers were not taken, and nothing here can make a word.
Levels: choir is calibrated as every other part (play_theme4.calibration against play_theme3's GM Choir Aahs), cached in cal4*.json;
short and accent keep our own balance against the held note (DB, KEEP_BALANCE). vox and talk are set in memory (VOX_REF, TALK_REF),
never written to a calibration file.
A theme that uses none of the three renders exactly as before: install() only adds table entries for the new names, and remix4's
cache key leaves them out (uses()).
Engines: a layer here may carry its own render function (`engine`), which play_theme4 calls for layers marked "surge" (the hook
synths4 added); ours render sfizz with an earlier start (a breath before the beat) or the voice engine. They never load Surge.
usage: play_theme4 calls install() at import; nothing to call by hand. audition: voices4.py audition (clips, catalogue entries)."""
import hashlib, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import packs4 as K, play_theme3 as P3, render_theme3 as R3, voicesynth4 as VS

PARTS = ("choir", "vox", "talk")
V = f"{K.CORE}/voices"; SSO_CHOIR = f"{K.SSO}/Chorus - Performance/Mixed Chorus.sfz"
# default mix (dB, as play_theme3's MIX), pan, reverb send (CC91): the choir sits with the strings; the chops and the talking
# instrument drier, to each side of the centre, under the drums and the choir
MIX = {"choir": -10, "vox": -10, "talk": -12}; PAN = {"choir": 0.0, "vox": 0.15, "talk": -0.15}; WET = {"choir": 72, "vox": 32, "talk": 30}
SPAN = (43, 84)  # SSO chorus samples: G2 to C6; notes outside play the nearest key, pitch-shifted the rest of the way
WHICH = {"choir": "SSO Mixed Chorus, rebuilt (voices pack): sections and neighbours articulated apart, consonant-led exclamations, staggered hiss; oo with GM Voice Oohs under it",
         "vox": "voices pack: recorded syllables rendered at pitch (ho, ha, hu, huh) and sampled one-shots (272 Merry Orks, OpenGameArt; CC0)",
         "talk": "voice engine (voicesynth4): recorded vowels held by PSOLA, breath into voice; synthesized gestures"}
EX_TV, BREATH_TV = 0.075, 0.09  # voices_pack4: when the exclamation's vowel and the breath's peak arrive in their samples


DB = {"short": 2.5, "short-bright": 2.5, "accent": -0.5, "breath": -8.0, "oo": 24.0, "oo_gm": -6.0}
SAMPLED_DB = 4.0  # the sampled vox one-shots (body at -14 dBFS in the pack) against the rendered core syllables (the
# core came up 3 dB in the mix, MIX, and the one-shots stayed where they were)


def preroll(path, pre, db=0.0, lo=SPAN[0], hi=SPAN[1], one_per_onset=False):
    """a vel-mode SFZ layer that starts `pre` seconds before each note (its sample's breath lands before the beat, its vowel on
    it); one_per_onset: one note per onset and section (a chord breathes once per section, not once per note)"""
    inner = K.L("sfz", path, "vel", lo=lo, hi=hi)

    def eng(lay, ns, bpm, tg):
        if one_per_onset:
            best = {}
            for n in ns:
                k = (round(n[1], 4), n[0] <= 66); best[k] = max(best.get(k, n), n, key=lambda z: z[3])
            ns = sorted(best.values(), key=lambda z: z[1])
        pb = pre * bpm / 60
        return K.sfz_engine(inner, [(m, b - pb, nbt + pb, vel, shape, art) for m, b, nbt, vel, shape, art in ns], bpm, tg)
    return K.L("surge", None, "vel", db=db, engine=eng, velk=0, voice="preroll", lo=lo, hi=hi)


# ---------- the voice engine: vox core units and the talking instrument ----------
_mat = {}


def material():
    if not _mat:
        import soundfile as sf
        md = f"{V}/material"; meta = json.load(open(f"{md}/material.json"))
        _mat["units"] = {u: [(sf.read(f"{md}/{t['file']}")[0], t["hz"], t["seconds"]) for t in ts] for u, ts in meta["units"].items()}
        _mat["vowels"] = {v: (sf.read(f"{md}/{d['file']}")[0], d["hz"]) for v, d in meta["vowels"].items()}
        _mat["h"] = [sf.read(f"{md}/h_{i}.wav")[0] for i in (1, 2, 3, 4)]
        _mat["growl"] = {v: [sf.read(f"{md}/{t['file']}")[0] for t in ts] for v, ts in meta.get("growl", {}).items()}
    return _mat


UNIT_FORMANT = {"ha": 1.0, "ho": 0.93, "hu": 0.86, "huh": 0.9}  # formants against the recording's: a little lower on the rounder ones
UNIT_LEN = {"ha": 0.21, "ho": 0.23, "hu": 0.19, "huh": 0.15}  # seconds (long enough to hold the middle of the syllable)
UNIT_GROWL = {"ha": "a", "ho": "o", "hu": "oo", "huh": "u"}  # the growled vowel under each, for a throat
UNIT_GROWL_GAIN = 0.8  # the growl under a syllable, against the recorded voice (RMS)
UNIT_AIR = 0.045  # an "-air" syllable's breath runs this long before its voice; the voice lands on the beat
UNIT_CHAIN = dict(drive=2.2, peak=(950, 0.7, 2.5), lp=7000, space=0.85)  # saturation, low-mid body, top rolled off, short room
CHAIN = dict(drive=2.4, peak=(1250, 2.5, 6.0), space=0.9)  # the bright talking instrument's reference chain
TALK_CHAIN = dict(drive=2.6, peak=(1150, 2.2, 6.0), space=0.8)  # the bright talking instrument 
THROAT = dict(f1=0.8, f2=0.7, det=14, g2=0.6, jit=0.03, shim=0.2, dip=0.3, dip2=0.45, pd=0.7, gg=2.0, drive=3.0, peak=(800, 1.2, 1.5), lp=8000, space=0.7, glen=0.05)
THROAT_VOWEL = {"ho": ("o", "o2", "o"), "hu": ("o2", "o", "oo"), "ha": ("a", "o", "a"), "huh": ("a", "o2", "u")}  # voice 1, voice 2, growl


def hz_of(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def vel_db(vel):
    return 30 * np.log10(max(vel, 0.05) / 0.8)


def render_unit(u, m, vel, seed, processed=True, air=False):
    """one vox core syllable at note m: the recorded syllable at pitch (PSOLA, formants kept), a growled vowel pulsed at the pitch
    under it, the mouth opening and closing; air: a breath first (UNIT_AIR s). Returns (stereo, seconds before the beat)."""
    rng = np.random.default_rng(seed); mat = material(); x, hz0, _ = mat["units"][u][int(rng.integers(0, len(mat["units"][u])))]; hz = hz_of(m)
    n = int(UNIT_LEN[u] * rng.uniform(0.92, 1.08) * K.SR); y = VS.psola(x, hz0, hz / hz0, UNIT_FORMANT[u])[:n]; y = np.pad(y, (0, n - len(y)))
    G = mat["growl"][UNIT_GROWL[u]][int(rng.integers(0, 3))]; g = VS.granular(G, n, seed, 0.04) * VS.pulses(n, hz, 0.6, 0.05, seed)
    v = VS.nrm(y) + UNIT_GROWL_GAIN * VS.nrm(g); t = np.arange(n) / K.SR; T = n / K.SR
    fc = 700 + 4300 * np.clip(t / 0.025, 0, 1) ** 1.5; fc = fc * np.where(t > T - 0.045, np.clip(1 - (t - (T - 0.045)) / 0.045 * 0.8, 0.2, 1), 1)
    v = VS.mouth(v, fc) * np.clip(t / 0.003, 0, 1) * np.clip((T - t) / 0.03, 0, 1) ** 1.5
    pre = 0.0
    if air:
        pre = UNIT_AIR; h = mat["h"][seed % 4]; a = int(pre * K.SR); v = np.concatenate([np.zeros(a), v * np.clip((t - 0.0) / 0.02, 0, 1) ** 1.2])
        hb = np.zeros(len(v)); k = min(len(h), len(v)); hb[:k] = VS.nrm(h)[:k] * np.linspace(0.3, 1, k) ** 0.5 * np.clip((a + int(0.03 * K.SR) - np.arange(k)) / (0.03 * K.SR), 0, 1)
        v = v + 0.55 * hb
    v = v / (np.sqrt(np.mean(v ** 2)) + 1e-12) * 0.1
    out = VS.throat(v, **UNIT_CHAIN) if processed else np.stack([v, v], 1)
    return out * 10 ** (vel_db(vel) / 20), pre


TALK_VOWEL = {"ho": ("o", None, 0.88), "hu": ("o2", None, 0.78), "ha": ("a", None, 1.0), "huh": ("a", None, 0.8), "hoha": ("o", "a", 0.92), "hohu": ("o", "o2", 0.85)}


# the throat, a control for dense mixes. The dry, voiced lower middle of a talk note (its two recorded voices, band-limited
# to about 180 Hz to 1.4 kHz, lightly saturated, no room) is added after the chain at THROAT_DB against the note, and the note is
# then brought back to its level, so the breath, the upper attack and the room give up a little room to it. A theme moves it with
# "levels": {"talk-throat": dB} (an offset from the default; -24 or lower turns the layer off, for an airier sound).
THROAT_DB = -6.0
CORE_GROWL = 1.0  # the growl in the core against the two voices (the voices alone made it read as a cleaner, more whistled tone)
TEAR_CORE_DB = -6.0  # the tear takes less of it (its nastiness is the point), on top of THROAT_DB
_throat = {"offset": 0.0}


def throat_core(v, n, extra=0.0):
    """the dry, voiced lower middle of a talk note (stereo, centred), or None when the theme turned it off"""
    off = _throat["offset"]
    if off <= -24: return None
    c = VS.lowpass(VS.highpass(v[:n], 180), 1400); c = VS.nrm(np.tanh(0.75 * VS.nrm(c)))
    return np.stack([c, c], 1) * 10 ** ((THROAT_DB + off + extra) / 20)  # unit RMS times its gain against the note


def with_core(y, v, n, extra=0.0):
    """adds the throat core to a chained note y at its level against y, then brings the sum back to y's level"""
    c = throat_core(v, n, extra)
    if c is None: return y
    r = np.sqrt(np.mean(y ** 2)) + 1e-12; c = c * r
    out = y.copy(); out[:len(c)] += c[:len(out)]
    return out * r / (np.sqrt(np.mean(out ** 2)) + 1e-12)


def throat_vowel(art, hz, n, seed):
    """the talking instrument's vowel, n samples at hz (mono, before the chain), and its two recorded voices alone"""
    P = THROAT; mat = material(); a, b, g = THROAT_VOWEL[art]; sa, ha = mat["vowels"][a]; sb, hb = mat["vowels"][b]
    v1 = VS.stretch(sa, ha, hz, n, P["f1"], seed=seed, jit=P["jit"], shim=P["shim"], dip=P["dip"])
    v2 = VS.stretch(sb, hb, hz * 2 ** (P["det"] / 1200), n, P["f2"], seed=seed + 1, jit=P["jit"], shim=P["shim"], dip=P["dip2"])
    v = VS.nrm(VS.nrm(v1) + P["g2"] * VS.nrm(v2)); G = mat["growl"][g][seed % 3]
    z = VS.granular(G, n, seed, P["glen"]) * VS.pulses(n, hz, P["pd"], 0.05, seed)
    return v + P["gg"] * VS.nrm(z), v + CORE_GROWL * VS.nrm(z)  # the note; its voiced throat (voices and some growl) for the core


def chuckle(hz, dur, seed):
    """a low laugh that sounds made by a machine: uneven pulses (about 8.5 a second rising to 13, each interval 0.65 to 1.4 of that),
    each its own attack, length and level; about a third are breaths with a little voice in them, the rest growled syllables
    with a recorded voice at the note under them"""
    rng = np.random.default_rng(seed); mat = material(); n = int(dur * K.SR); out = np.zeros(n + K.SR); t = rng.uniform(0, 0.02); k = 0
    sa, ha = mat["vowels"]["a"]; so, ho = mat["vowels"]["o"]
    while t < dur - 0.03:
        rate = 8.5 + 4.5 * t / dur; L = rng.uniform(0.05, 0.11); m = int(L * K.SR); o = int(t * K.SR); kind = rng.uniform()
        att = rng.choice([0.002, 0.006, 0.015, 0.03]); dec = rng.uniform(0.025, 0.07); tt = np.arange(m) / K.SR
        env = np.clip(tt / att, 0, 1) * np.exp(-np.clip(tt - att, 0, None) / dec) * rng.uniform(0.45, 1.0)
        G = mat["growl"][str(rng.choice(["ugh", "oh", "u"]))][int(rng.integers(0, 3))]; st = int(rng.integers(0, max(1, len(G) - m - 1)))
        g = VS.nrm(G[st:st + m] if len(G) > m else np.pad(G, (0, m - len(G)))); h = mat["h"][int(rng.integers(0, 4))]; hb = VS.nrm(np.pad(h, (0, max(0, m - len(h))))[:m])
        if kind < 0.3: y = hb * 0.9 + 0.35 * g
        else:
            f = hz * 2 ** (rng.uniform(-60, 60) / 1200); seg, h0 = (sa, ha) if rng.uniform() < 0.5 else (so, ho)
            v = VS.nrm(VS.stretch(seg, h0, f, m, 0.75, seed=seed + k, jit=0.06, shim=0.3, dip=0.5))
            y = 1.3 * g * VS.pulses(m, f, 0.6, 0.08, seed + k) + rng.uniform(0.3, 0.8) * v + 0.25 * hb
        out[o:o + m] += y * env; t += (1 / rate) * rng.uniform(0.65, 1.4); k += 1
    x = VS.gate(out[:n], 0.002, 0.01)
    return VS.throat(x / (np.sqrt(np.mean(x ** 2)) + 1e-12) * 0.1, 4.0, (1200, 1.0, 3.0), 9000, 0.7, hp=220)


def tear(hz, dur, seed):
    """a rising tear: the voice climbs an octave and strains (more jitter, shimmer and period doubling as it goes), a second rough
    pitch drifts in under it off the octave, a growled vowel and air rise, the saturation deepens and roughness speeds up; loudest
    at the top, where it is least stable"""
    rng = np.random.default_rng(seed); mat = material(); n = int(dur * K.SR); t = np.arange(n) / K.SR; p = t / dur
    f = hz * 2 ** (p ** 1.6); sa, ha = mat["vowels"]["a"]; so, ho = mat["vowels"]["o"]
    v1 = VS.nrm(VS.stretch(sa, ha, f, n, 0.8, seed=seed, jit=0.02, shim=0.15, dip=0.25))
    v1b = VS.nrm(VS.stretch(sa, ha, f, n, 0.8, seed=seed + 7, jit=0.09, shim=0.5, dip=0.6)); v1 = v1 * (1 - p) + v1b * p
    v2 = VS.nrm(VS.stretch(so, ho, f * 0.5 * 2 ** (-(0.5 + 0.9 * p) / 12), n, 0.7, seed=seed + 1, jit=0.08, shim=0.4, dip=0.5))
    z = VS.nrm(VS.granular(mat["growl"]["a"][seed % 3], n, seed, 0.05)) * VS.pulses(n, f, 0.6, 0.1, seed)
    air = VS.nrm(VS.highpass(VS.lowpass(rng.standard_normal(n), 7000), 1200))
    # the laugh's throat carried into the start (the chuckle's growl pulsed at the pitch, fading by the midpoint), the
    # motor-like roughness and the air coming in later
    u = VS.nrm(VS.granular(mat["growl"]["u"][(seed + 1) % 3], n, seed + 2, 0.04)) * VS.pulses(n, f, 0.6, 0.08, seed + 2) * np.clip(1 - p / 0.5, 0, 1) ** 1.5
    am = 1 + (0.05 + 0.6 * p ** 1.3) * np.sin(2 * np.pi * np.cumsum(30 + 55 * p + 15 * VS.up(VS.smooth_noise(rng, int(dur * VS.CR) + 2, 6, 1), n)) / K.SR)
    x = (v1 * (0.9 - 0.3 * p) + v2 * (0.05 + 0.45 * p) + z * (0.6 + 1.2 * p) + 1.1 * u + air * (0.03 + 1.17 * p ** 1.4)) * am * (0.3 + 0.7 * p ** 0.8)
    fi = int(0.03 * K.SR); x[:fi] *= np.linspace(0, 1, fi); x = VS.gate(x, 0.003, 0.03)
    y = VS.throat(x / (np.sqrt(np.mean(x ** 2)) + 1e-12) * 0.1, 1.5 + 6 * p ** 1.5, (2000, 1.0, 3.0), 10000, 0.7, hp=200)
    return y, v1 * (0.3 + 0.7 * p ** 0.8) * (1 - 0.5 * p)  # the voiced part for the throat core (thinning as it strains)


def render_talk(art, m, dur, vel, shape, bpm, seed):
    """one talking-instrument note: breath into a throat (two recorded voices over a growl pulsed at the pitch), held for
    the note and gated at its end; hoha and hohu turn vowel halfway; chuckle and tear are their own gestures; breath is a whisper"""
    art = {"legato": "ho", "short": "ho"}.get(art, art); hz = hz_of(m); n = max(int(0.05 * K.SR), int(dur * K.SR)); mat = material()
    if art in THROAT_VOWEL or art in ("hoha", "hohu"):
        if art in THROAT_VOWEL: x, v = throat_vowel(art, hz, n, seed)
        else:
            (a, va), (b, vb) = throat_vowel("ho", hz, n, seed), throat_vowel({"hoha": "ha", "hohu": "hu"}[art], hz, n, seed + 3)
            w = np.clip((np.arange(n) / K.SR - dur / 2) / min(0.07, dur / 3) + 0.5, 0, 1); x = a * (1 - w) + b * w; v = va * (1 - w) + vb * w
        v = VS.gate(v.copy() * np.clip(np.arange(n) / (0.04 * K.SR), 0, 1) ** 1.5, 0.003, 0.006)  # the core follows the note's breath-in and gate
        fi = min(n, int(0.04 * K.SR)); x[:fi] *= np.linspace(0, 1, fi) ** 1.5  # breath into voice
        h = mat["h"][seed % 4]; k = min(len(h), n); x[:k] += 0.8 * VS.nrm(h)[:k] * np.sqrt(np.mean(x[fi:] ** 2) if n > fi + 10 else 1.0) * np.linspace(1, 0.2, k)
        x = VS.gate(x / (np.sqrt(np.mean(x ** 2)) + 1e-12) * 0.1, 0.003, 0.006)
        y = with_core(VS.throat(x, THROAT["drive"], THROAT["peak"], THROAT["lp"], THROAT["space"]), v, n)
    elif art == "chuckle": y = chuckle(hz, dur, seed)
    elif art == "tear": y, v = tear(hz, dur, seed); y = with_core(y, v, len(v), TEAR_CORE_DB)
    else:  # breath: the synthesized whisper
        y = VS.talk_note(art, hz, dur, 0.8, seed)
    y = y / (np.sqrt(np.mean(y ** 2)) + 1e-12) * 0.1
    if shape not in (None, "flat"):
        d = max(30, round(dur * bpm / 60 * K.TPB)); pts = K.curve_points(shape, 0, d)
        ts = np.array([p[0] for p in pts]) * 60 / bpm / K.TPB * K.SR; ds = np.array([p[1] for p in pts])
        y = y * 10 ** (np.interp(np.arange(len(y)), ts, ds) / 20)[:, None]
    return y * 10 ** (vel_db(vel) / 20)


def render_talk_bright(art, m, dur, vel, shape, bpm, seed):
    """the bright talking instrument, a bright, clean high answer (talk arts named <art>-bright)"""
    art = {"legato": "ho", "short": "ho"}.get(art, art); hz = hz_of(m); n = max(int(0.05 * K.SR), int(dur * K.SR))
    if art in TALK_VOWEL:
        a, b, fw = TALK_VOWEL[art]; mat = material(); sa, ha = mat["vowels"][a]; per = int(dur * hz) + 4
        if b is None: x = VS.stretch(sa, ha, hz, n, fw, seed=seed)
        else:
            sb, hb = mat["vowels"][b]; sb = VS.psola(sb, hb, ha / hb) if abs(ha / hb - 1) > 0.01 else sb  # the second vowel at the first's pitch
            wb = np.clip((np.arange(per) / hz - dur / 2) / min(0.07, dur / 3) + 0.5, 0, 1); x = VS.stretch(sa, ha, hz, n, fw, sb, wb, seed=seed)
        fi = min(n, int(0.05 * K.SR)); x[:fi] *= np.linspace(0, 1, fi) ** 1.5  # breath into voice: the voice fades in behind a breath "h"
        h = mat["h"][seed % 4]; k = min(len(h), n); x[:k] += 0.6 * h[:k] / (np.sqrt(np.mean(h ** 2)) + 1e-12) * np.sqrt(np.mean(x ** 2) + 1e-20) * np.linspace(1, 0.2, k)
        x = VS.gate(x / (np.sqrt(np.mean(x[fi:] ** 2) if n > fi + 10 else np.mean(x ** 2)) + 1e-12) * 0.1, 0.003, 0.005)
        y = VS.process(x, **TALK_CHAIN)
    else:  # breath, chuckle, tear: the synthesized gestures (their own chain)
        y = VS.talk_note(art, hz, dur, 0.8, seed); y = y / (np.sqrt(np.mean(y ** 2)) + 1e-12) * 0.1
    if shape not in (None, "flat"):  # the note's shape as gain, as play_theme4 does for vel-mode layers
        d = max(30, round(dur * bpm / 60 * K.TPB)); pts = K.curve_points(shape, 0, d)
        ts = np.array([p[0] for p in pts]) * 60 / bpm / K.TPB * K.SR; ds = np.array([p[1] for p in pts])
        y = y * 10 ** (np.interp(np.arange(len(y)), ts, ds) / 20)[:, None]
    return y * 10 ** (vel_db(vel) / 20)


def voice_layer(kind, u=None, processed=True, air=False):
    """an engine layer: kind "unit" (vox core syllable u), "talk" or "bright" (the bright talking instrument); each note rendered
    on its own and placed at its start (an "-air" syllable's breath before it)"""
    def eng(lay, ns, bpm, tg):
        out = None
        for m, b, nbt, vel, shape, art in ns:
            sd = VS.seed_of(kind, u, m, round(b, 4), art); pre = 0.0
            if kind == "unit": x, pre = render_unit(u, m, vel, sd, processed, air)
            else:
                a = art[:-len("-bright")] if art.endswith("-bright") else art; dur = nbt * 60 / bpm * (0.55 if a == "short" else 1.0)
                x = (render_talk_bright if kind == "bright" else render_talk)(a, m, dur, vel, shape, bpm, sd)
            off = round((b * 60 / bpm - pre) * K.SR)
            if off < 0: x, off = x[-off:], 0
            out = K.addto(out, x, off)
        return out if out is not None else np.zeros((K.SR, 2))
    return K.L("surge", None, "vel", engine=eng, velk=0, voice=kind)


UNITS = ("ho", "ha", "hu", "huh")
BRIGHT_ARTS = ("ho", "hu", "ha", "huh", "hoha", "hohu")  # the bright talking instrument, talk <art>-bright


def table():
    """choir, vox and talk layer tables (packs4.INST form)"""
    ch = lambda **kw: K.L("sfz", f"{V}/choir/legato.sfz", "cc1", lo=SPAN[0], hi=SPAN[1], **kw)
    br = lambda: preroll(f"{V}/choir/breath.sfz", BREATH_TV, DB["breath"], 0, 127, one_per_onset=True)
    ex = lambda db, v="": preroll(f"{V}/choir/exclaim{v}.sfz", EX_TV, db)
    choir = {"long": [ch(slow=True), br()], "legato": [ch(), br()], "accent": [ch(), ex(DB["accent"], "-air")], "short": [ex(DB["short"], "-air")],
             "short-hard": [ex(DB["short"], "-hard")], "short-open": [ex(DB["short"], "-open")], "short-bright": [ex(DB["short-bright"])],
             "oo": [K.L("sfz", f"{V}/choir/oo.sfz", "vel", db=DB["oo"], lo=SPAN[0], hi=SPAN[1]), K.L("fluid", prog=(0, 53), db=DB["oo_gm"])],
             "hiss": [K.L("sfz", f"{V}/choir/hiss3.sfz", "cc1", lo=SPAN[0], hi=SPAN[1]), br()]}
    vox = {c: [K.L("sfz", f"{V}/vox/{c}.sfz", "vel", db=SAMPLED_DB)] for c in R3.VOX if c.split("-")[0] not in UNITS}
    for u in UNITS:
        vox[u] = [voice_layer("unit", u)]; vox[f"{u}-dry"] = [voice_layer("unit", u, processed=False)]; vox[f"{u}-air"] = [voice_layer("unit", u, air=True)]
    talk = {a: [voice_layer("talk")] for a in VS.TALK_ARTS + ("legato", "short")}
    talk.update({f"{a}-bright": [voice_layer("bright")] for a in BRIGHT_ARTS})
    return {"choir": choir, "vox": vox, "talk": talk}


def uses(d):
    """does a theme dict (raw JSON) use a voices part: notes in any section, or a level or pan for one"""
    secs = [d.get("opening") or {}] + [s for s in (d.get("loops") or []) if isinstance(s, dict)]
    return any(isinstance(n, list) and n and n[0] in PARTS for s in secs for n in (s.get("notes") or [])) or \
        any(p in (d.get("levels") or {}) or p in (d.get("pan") or {}) for p in PARTS)


def fingerprint():
    """what remix4's cache key needs when a theme uses the voices: this module, the engine, the pack builder and the pack's report"""
    h = hashlib.sha256()
    for f in (os.path.abspath(__file__), os.path.join(HERE, "voicesynth4.py"), os.path.join(HERE, "voices_pack4.py"), f"{V}/voices.json"):
        h.update(open(f, "rb").read() if os.path.exists(f) else b"-")
    return f"voices4:{h.hexdigest()[:16]}"


# ---------- vox and talk levels (in memory) ----------
VOX_REF = ("ha", "A4", 0.15, 0.05)  # unit, note, window (s), RMS: the core syllable, as loud over its length as a held note
TALK_REF = ("ho", "A4", 1.0, 0.4, 0.05)  # art, note, beats at 120 bpm, window from 0.05 s, RMS
_gain = {}


def vox_gain(P4):
    if "vox" not in _gain:
        u, note, w, target = VOX_REF
        x = P4.BASE_PART_AUDIO4("vox", [("vox", R3.midi(note), 0.0, 1.0, 0.8, "flat", u)], 120, "voxcal", {})
        _gain["vox"] = target / (float(np.sqrt(np.mean(x[:int(w * K.SR)] ** 2))) + 1e-12)
    return _gain["vox"]


def talk_gain(P4):
    if "talk" not in _gain:
        a, note, bt, w, target = TALK_REF; keep = _throat["offset"]; _throat["offset"] = 0.0  # calibrated at the default throat
        try: x = P4.BASE_PART_AUDIO4("talk", [("talk", R3.midi(note), 0.0, bt, 0.8, "flat", a)], 120, "talkcal", {})
        finally: _throat["offset"] = keep
        _gain["talk"] = target / (float(np.sqrt(np.mean(x[int(0.05 * K.SR):int((0.05 + w) * K.SR)] ** 2))) + 1e-12)
    return _gain["talk"]


# choir articulations whose level against the held note is ours (DB above), not play_theme3's: its GM Choir Aahs has no exclamation,
# and matching our short to a short GM "aah" took it 5.6 dB down and the accent 4 dB (their cal4 entries stay, unused)
KEEP_BALANCE = ("short", "short-hard", "short-open", "short-bright", "accent")


def install(P4):
    """registers choir, vox and talk in play_theme4's shared tables (packs4.INST, WHICH, play_theme3's P, MIX, PAN, WET) and wraps
    its calibration so vox and talk get their in-memory gains; returns the wrapped calibration"""
    for p, t in table().items(): K.INST.setdefault(p, t); K.WHICH.setdefault(p, WHICH[p])
    P3.P.setdefault("choir", {"*": [(0, 52, 0)]})  # play_theme3's reference for choir's calibration: GM Choir Aahs
    for p in PARTS: P4.MIX.setdefault(p, MIX[p]); P4.PAN.setdefault(p, PAN[p]); P4.WET.setdefault(p, WET[p])
    orig = P4.calibration

    def calibration(parts, kithits):
        cal = orig([p for p in parts if p not in ("vox", "talk")], kithits)
        if "choir" in parts: cal = {**cal, **{f"choir|{k}": 1.0 for k in KEEP_BALANCE}}
        if "vox" in parts: cal = {**cal, "vox": vox_gain(P4)}
        if "talk" in parts: cal = {**cal, "talk": talk_gain(P4)}
        return cal
    calibration.__doc__ = (orig.__doc__ or "") + "\n    (voices4: vox's and talk's gains are added in memory, see voices4.vox_gain, talk_gain)"
    # a theme's "levels" reach the talk engine through section_audio (the throat control, THROAT_DB); other themes pass
    # through untouched (the offset stays 0 and only talk notes read it)
    sa = P4.section_audio
    if not getattr(sa, "voices4", False):
        def section_audio(notes, drums, kit, bpm, levels, *a, **kw):
            _throat["offset"] = float(max(-24.0, min(12.0, (levels or {}).get("talk-throat", 0.0))))
            return sa(notes, drums, kit, bpm, levels, *a, **kw)
        section_audio.voices4 = True; section_audio.__doc__ = sa.__doc__; P4.section_audio = section_audio
    return calibration


# ---------- audition clips and catalogue entries ----------
CLIP_BPM = 129; CLIP = 8.0


CHOIR_ARTS = {"legato": "held \"ah\": sections and neighbouring singers arriving, scooping and letting go apart, a breath before it; follows the note's shape",
              "short": "exclamation, \"hah!\", breath first: open-throated shouters give the note its body and the choir comes in through them, staggered (also an accent's attack)",
              "short-hard": "the same exclamation led by a dark consonant (\"g\", \"d\" or \"b\")", "short-open": "the same exclamation, straight onto the vowel",
              "short-bright": "a brighter exclamation: a bright breath and crowd shout in front of the choir (\"CHOW!\")",
              "oo": "held vowel darkened toward \"oo\", GM Voice Oohs under it",
              "hiss": "held \"ah\" let go section by section, breath and soft \"s\"/\"sh\" starting inside the vowel's decay (men breathier)"}
UNIT_WHAT = {"ho": "rounded \"ho\" syllable, about 0.23 s, a growl under it", "ha": "open \"ha\" syllable, about 0.21 s, a growl under it",
             "hu": "closed rounded \"hu\", about 0.19 s, formants a little lower", "huh": "closed \"huh\", about 0.15 s"}
TALK_WHAT = {"ho": "held \"ho\"", "hu": "held \"hu\"", "ha": "held \"ha\"", "huh": "held closed \"huh\"", "hoha": "\"ho\" opening to \"ha\" at mid-note",
             "hohu": "\"ho\" closing to \"hu\" at mid-note", "breath": "a whispered vowel, breath only (synthesized)",
             "chuckle": "low laugh made by a machine: uneven growled pulses and half-voiced breaths, speeding up",
             "tear": "rising tear: the voice climbs an octave and strains, a second rough pitch and air rise, loudest where least stable"}
TALK_WHAT.update({f"{a}-bright": f"{TALK_WHAT[a]}, bright and clean (a high answer)" for a in ("ho", "hu", "ha", "huh", "hoha", "hohu")})
CREDIT_SSO = "Sonatina Symphonic Orchestra, created by Mattias Westlund, continued at github.com/peastman/sso; CC Sampling Plus 1.0, https://creativecommons.org/licenses/sampling+/1.0/"
SRC = {"orks": ("272 Merry Orks v1.001 (Karoryfer Samples)", "CC0 1.0"), "yell": ("OpenGameArt: male gruntyelling sounds (HaelDB)", "CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken)"),
       "monster": ("OpenGameArt: Monster Sound Effects Pack (Ogrebane)", "CC0 1.0")}
