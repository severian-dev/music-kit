"""Instrument engines for play_theme4.py: SFZ packs through sfizz_render, Surge XT through pedalboard, DI guitars through Guitarix
(lv2file) and a cabinet filter, FluidSynth (play_theme3's soundfont) where a part has nothing better. Every engine returns dry stereo
float audio at SR from t=0; play_theme4 pans, sets levels, adds the reverb and masters.

Packs: packs/core/<pack>/ (CREDITS.md lists them; env KIT_PACKS points elsewhere). Tools: packs/tools/ (sfizz_render, gxhost).
Expression (the theme's `shape`): SSO's performance patches follow CC1 (dynamics: level and brightness), so shapes go to CC1; every other
engine gets the same curve as a gain on its audio. A CC or gain curve is shared by every note sounding in one render, so notes with
different curves that overlap go to separate renders ("lanes"); notes with the same curve (chords, flat notes) share one."""
import json, os, re, struct, subprocess, tempfile, threading
import numpy as np
import play_theme3 as P3

SR = 48000; TPB = 480
HERE = os.path.dirname(os.path.abspath(__file__))
PK = os.environ.get("KIT_PACKS") or os.path.join(os.path.dirname(HERE), "packs"); CORE = f"{PK}/core"; TOOLS = f"{PK}/tools"
SFIZZ = f"{TOOLS}/bin/sfizz_render"; SURGE = f"{CORE}/surge-xt/lib/vst3/Surge XT.vst3"; SURGE_PATCHES = f"{CORE}/surge-xt/share/surge-xt/patches_factory"
# scratch for MIDI and wav files (env P4_TMP: a writable folder, as in a peer sandbox; play_theme3's scratch goes under it too)
TMP = os.environ.get("P4_TMP") or os.path.join(tempfile.gettempdir(), f"music-kit-{os.getuid()}", "p4")
P3.TMP = os.path.join(TMP, "p3")
SSO = f"{CORE}/sso/sso-4.0/Sonatina Symphonic Orchestra"; SP = f"{SSO}/Strings - Performance"; BP = f"{SSO}/Brass - Performance"; WP = f"{SSO}/Woodwinds - Performance"
BRD = f"{CORE}/big-rusty-drums/Programs/01-full.sfz"; VIRT = f"{CORE}/virtuosity-drums/Programs/02-full-kit.sfz"; VSCO_PERC = f"{CORE}/vsco2ce/GM-StylePerc.sfz"
FSBS = f"{CORE}/fsbs-direct/EGuitarFSBS-direct SFZ+FLAC-20220911/EGuitarFSBS-direct bridge 20220911.sfz"
STEEL = f"{CORE}/freepats-steel/FSS-SteelStringGuitar-SFZ-20200521/FSS-SteelStringGuitar-20200521.sfz"
BNB = f"{CORE}/black-and-blue-basses/Programs"
AVL = f"{PK}/quick/avl-drumkits/Red_Zeppelin_4_LV2.sf2"  # AVL Drumkits (CC BY-SA, music made with it free): kick and toms in drum variants a, c


def L(eng, path=None, mode="vel", db=0.0, cc=None, **kw):
    """one layer: eng sfz | surge | amp | fluid; mode cc1 (shape on CC1) or vel (shape as gain); db: layer gain; velk: extra
    velocity gain, velk * log10(vel / 0.8) dB, for patches that barely follow velocity"""
    if eng == "surge": kw.setdefault("velk", 30)
    return dict(eng=eng, path=path, mode=mode, db=db, cc=cc or {}, **kw)


VIB = {21: 64}
def strings(name, vib=VIB, solo=None):
    t = {"long": [L("sfz", f"{SP}/{name} Sustain.sfz", "cc1", cc=vib, slow=True)], "legato": [L("sfz", f"{SP}/{name} Sustain.sfz", "cc1", cc=vib)],
         "accent": [L("sfz", f"{SP}/{name} Marcato.sfz", "cc1", cc=vib, marc=True)], "short": [L("sfz", f"{SP}/{name} Staccato.sfz")],
         "pizz": [L("sfz", f"{SP}/{name} Pizzicato.sfz")], "trem": [L("sfz", f"{SP}/{name} Tremolo.sfz", "cc1")]}
    if solo: t["long"] = t["long"] + [L("sfz", solo[0], "cc1", db=solo[1], slow=True)]
    return t


def wind(solo):
    s = f"{WP}/{solo}"
    return {"legato": [L("sfz", f"{s} Sustain (looped, decay).sfz", "cc1")], "long": [L("sfz", f"{s} Sustain (looped, decay).sfz", "cc1", slow=True)],
            "short": [L("sfz", f"{s} Staccato.sfz")]}


def brass(sec, sus=None):
    b = f"{BP}/{sec}"
    return {"legato": [L("sfz", f"{b} {sus or 'Sustain'}.sfz", "cc1")], "long": [L("sfz", f"{b} {sus or 'Sustain'}.sfz", "cc1", slow=True)],
            "accent": [L("sfz", f"{b} Marcato.sfz", "cc1", marc=True)], "short": [L("sfz", f"{b} Staccato.sfz")]}


# part -> art key -> layers. Art keys: long (legato of 1.5 beats or more), legato, accent (legato with the accent shape), short, pizz,
# trem, palm, * (anything). A missing key falls back to legato, then *.
INST = {
    "vln1": strings("1st Violins", solo=(f"{SP}/Violin Solo 1 Sustain (looped).sfz", -8)), "vln2": strings("2nd Violins"), "vla": strings("Violas"),
    "vc": strings("Celli", solo=(f"{SP}/Cello Solo Sustain.sfz", -5)), "cb": strings("Basses", vib={21: 40}),
    "fl": wind("Flute Solo 1"), "ob": wind("Oboe Solo"), "cl": wind("Clarinet Solo"), "bsn": wind("Bassoon Solo"),
    "hn": brass("Horns"), "tpt": brass("Trumpets", "Sustain (looped)"), "tbn": brass("Trombones", "Sustain (looped)"), "tuba": brass("Tuba", "Sustain (looped)"),
    "timp": {"*": [L("sfz", f"{SSO}/Percussion/Timpani.sfz")]}, "glock": {"*": [L("sfz", f"{SSO}/Percussion/Glockenspiel.sfz", shift=-24)]},  # SSO maps the glockenspiel at written pitch
    "celesta": {"*": [L("sfz", f"{SSO}/Percussion/Celeste.sfz")]}, "harp": {"*": [L("sfz", f"{SSO}/Concert Harp.sfz")]},
    "piano": {"*": [L("sfz", f"{SSO}/Grand Piano/Grand Piano.sfz")]},
    "organ": {"*": [L("fluid", prog=(0, 18))]},  # SSO's organ is a church organ; no rock organ in the core set
    "agtr": {"*": [L("sfz", STEEL)]},
    # Black and Blue is mapped at written pitch (sounds an octave under the key)
    "bass": {"*": [L("sfz", f"{BNB}/05-darkblack_pluck.sfz", chain="bass", shift=12, velk=45)], "short": [L("sfz", f"{BNB}/09-darkblack_stac.sfz", chain="bass", shift=12, velk=45)],
             "palm": [L("sfz", f"{BNB}/09-darkblack_stac.sfz", chain="bass", palm=True, shift=12, velk=45)]},
    "lgtr": {"*": [L("amp", FSBS, chain="lead")], "palm": [L("amp", FSBS, chain="lead", palm=True)]},
    "rgtr": {"*": [L("amp", FSBS, chain="rhythm")], "palm": [L("amp", FSBS, chain="rhythm", palm=True)]},
    "cgtr": {"*": [L("amp", FSBS, chain="clean")], "palm": [L("amp", FSBS, chain="clean", palm=True)]},
    "pad": {"*": [L("surge", "Pads/Sunday.fxp")]},
    "synth": {"*": [L("surge", "Polysynths/Fast Poly.fxp", velk=8)]},  # velk measured in context (play_theme4 NO_VEL_TABLE)
    "synbass": {"*": [L("surge", "Basses/Rumble.fxp")]},
}
SPAN = {"vln1": (0, 96), "vla": (0, 84), "vc": (0, 73), "ob": (0, 87), "cl": (0, 86), "bsn": (0, 74), "hn": (40, 128), "tuba": (28, 62),
        "timp": (0, 48), "harp": (36, 128), "lgtr": (0, 86), "rgtr": (0, 86), "cgtr": (0, 86)}
for _p, (_lo, _hi) in SPAN.items():
    for _ls in INST[_p].values():
        for _l in _ls: _l.setdefault("lo", _lo); _l.setdefault("hi", _hi)
WHICH = {"vln1": "SSO 1st Violins (+ Violin Solo 1 on long notes, -8 dB)", "vln2": "SSO 2nd Violins", "vla": "SSO Violas",
         "vc": "SSO Celli (+ Cello Solo on long notes, -5 dB)", "cb": "SSO Basses", "fl": "SSO Flute Solo 1", "ob": "SSO Oboe Solo", "cl": "SSO Clarinet Solo",
         "bsn": "SSO Bassoon Solo", "hn": "SSO Horns", "tpt": "SSO Trumpets", "tbn": "SSO Trombones", "tuba": "SSO Tuba", "timp": "SSO Timpani",
         "glock": "SSO Glockenspiel", "celesta": "SSO Celeste", "harp": "SSO Concert Harp", "piano": "SSO Grand Piano", "organ": "FluidSynth GM 18 (fallback)",
         "agtr": "FreePats steel-string", "bass": "Black and Blue (dark black: pluck, staccato)", "lgtr": "FSBS DI > TS9 > JCM800 pre > cab",
         "rgtr": "FSBS DI x2 > TS9 > Metal Amp > cab", "cgtr": "FSBS DI > Studio Pre > cab", "pad": "Surge XT Sunday (saw pad, chorus)",
         "synth": "Surge XT Fast Poly (unison saw)", "synbass": "Surge XT Rumble"}

# drum hits per kit: [(sfz, key, semitones, {cc: value}, dB)], layers summed; None = FluidSynth (play_theme3's kit)
AUX = {"woodblock": [(VIRT, 76, 0, {}, 0)], "lowwoodblock": [(VIRT, 77, 0, {}, 0)], "claves": [(VIRT, 75, 0, {}, 0)], "tambourine": [(VIRT, 54, 0, {}, 0)],
       "cowbell": [(VIRT, 56, 0, {}, 0)], "shaker": [(VIRT, 82, 0, {}, 0)], "triangle": [(VIRT, 81, 0, {}, 0)], "clap": None}
ROCK = {"kick": [(BRD, 36, 0, {}, 0)], "snare": [(BRD, 38, 0, {}, 0)], "rim": [(BRD, 37, 0, {}, 0)], "hat": [(BRD, 42, 0, {}, 0)],
        "pedalhat": [(BRD, 44, 0, {}, 0)], "openhat": [(BRD, 46, 0, {4: 95}, 0)], "crash": [(BRD, 49, 0, {}, 0)], "crash2": [(BRD, 65, 0, {}, 0)],
        "ride": [(BRD, 51, 0, {}, 0)], "ridebell": [(BRD, 53, 0, {}, 0)], "china": [(BRD, 57, 0, {}, 0)], "splash": [(BRD, 71, 0, {}, 0)],
        "tom1": [(BRD, 47, 0, {}, 0)], "tom2": [(BRD, 45, 0, {}, 0)], "tom3": [(BRD, 43, 0, {}, 0)], "floortom": [(BRD, 41, 0, {}, 0)],
        "lowfloortom": [(BRD, 41, -3, {}, 0)], **AUX}
ROOM = {**ROCK, "kick": [(VIRT, 36, 0, {}, 0)], "snare": [(VIRT, 38, 0, {}, 0)], "rim": [(VIRT, 88, 0, {}, 0)], "hat": [(VIRT, 42, 0, {}, 0)],
        "pedalhat": [(VIRT, 44, 0, {}, 0)], "openhat": [(VIRT, 46, 0, {}, 0)], "crash": [(VIRT, 49, 0, {}, 0)], "crash2": [(VIRT, 57, 0, {}, 0)],
        "ride": [(VIRT, 51, 0, {}, 0)], "ridebell": [(VIRT, 53, 0, {}, 0)], "splash": [(VIRT, 55, 0, {}, 0)],
        "tom1": [(VIRT, 48, 0, {}, 0)], "tom2": [(VIRT, 48, -2, {}, 0)], "tom3": [(VIRT, 41, 3, {}, 0)], "floortom": [(VIRT, 41, 0, {}, 0)],
        "lowfloortom": [(VIRT, 41, -3, {}, 0)]}  # china: Virtuosity has none, Big Rusty's stays
ORCH = {**ROCK, "kick": [(VSCO_PERC, 36, 0, {}, 0)], "snare": [(VSCO_PERC, 38, 0, {}, 0)], "rim": [(VSCO_PERC, 37, 0, {}, 0)],
        "crash": [(VSCO_PERC, 49, 0, {}, 0)], "crash2": [(VSCO_PERC, 51, 0, {}, 0)], "ride": [(VSCO_PERC, 59, 0, {}, 0)], "ridebell": [(VSCO_PERC, 59, 0, {}, 0)],
        "china": [(VSCO_PERC, 46, 0, {}, 0)], "splash": [(VSCO_PERC, 59, 0, {}, 0)], "triangle": [(VSCO_PERC, 81, 0, {}, 0)],
        # timpani-like toms: big toms with the concert bass drum under the low ones (a taiko stand-in)
        "tom1": [(BRD, 45, 0, {}, 0)], "tom2": [(BRD, 43, 0, {}, 0)], "tom3": [(BRD, 43, -3, {}, 0)],
        "floortom": [(BRD, 41, 0, {}, 0), (VSCO_PERC, 36, 3, {}, -4)], "lowfloortom": [(BRD, 41, -4, {}, 0), (VSCO_PERC, 36, 0, {}, -3)]}
KIT4 = {"standard": ROCK, "power": ROCK, "room": ROOM, "orchestra": ORCH}
# drum variant a (and c): AVL Red Zeppelin's kick and toms in place of Big Rusty's (Virtuosity's room kit and the concert bass drum
# layers stay). Red Zeppelin measured closer to play_theme3's kick and toms in top end than Black Pearl.
ROCK_A = {**ROCK, "kick": [(AVL, 36, 0, {}, 0)], "tom1": [(AVL, 47, 0, {}, 0)], "tom2": [(AVL, 45, 0, {}, 0)], "tom3": [(AVL, 43, 0, {}, 0)],
          "floortom": [(AVL, 41, 0, {}, 0)], "lowfloortom": [(AVL, 41, -3, {}, 0)]}
ORCH_A = {**ORCH, "tom1": [(AVL, 45, 0, {}, 0)], "tom2": [(AVL, 43, 0, {}, 0)], "tom3": [(AVL, 43, -3, {}, 0)],
          "floortom": [(AVL, 41, 0, {}, 0), (VSCO_PERC, 36, 3, {}, -4)], "lowfloortom": [(AVL, 41, -4, {}, 0), (VSCO_PERC, 36, 0, {}, -3)]}
KIT4_A = {"standard": ROCK_A, "power": ROCK_A, "room": ROOM, "orchestra": ORCH_A}


# whole alternate kits (p5 drum candidates "drs", "mjk", and "<kit>+b" with the punch treatment): the DrumGizmo kits' SFZ ports, full
# stereo mix. Hits they lack (DRSKit: china, splash, pedal hat kept; MuldjordKit: pedal hat, splash) stay Big Rusty's; clap stays play_theme3's.
DRSK = f"{CORE}/drskit/DrumGizmo/DRSKit/Stereo/DrumGizmo DRSKit.sfz"; MJK = f"{CORE}/muldjordkit/DrumGizmo/MuldjordKit/Stereo/DrumGizmo MuldjordKit.sfz"
DRS = {**ROCK, "kick": [(DRSK, 36, 0, {}, 0)], "snare": [(DRSK, 38, 0, {}, 0)], "rim": [(DRSK, 37, 0, {}, 0)], "hat": [(DRSK, 42, 0, {}, 0)],
       "openhat": [(DRSK, 58, 0, {}, 0)], "crash": [(DRSK, 49, 0, {}, 0)], "crash2": [(DRSK, 57, 0, {}, 0)], "ride": [(DRSK, 51, 0, {}, 0)],
       "ridebell": [(DRSK, 53, 0, {}, 0)], "tom1": [(DRSK, 47, 0, {}, 0)], "tom2": [(DRSK, 43, 0, {}, 0)], "tom3": [(DRSK, 43, -2, {}, 0)],
       "floortom": [(DRSK, 41, 0, {}, 0)], "lowfloortom": [(DRSK, 41, -3, {}, 0)]}
MJKIT = {**ROCK, "kick": [(MJK, 36, 0, {}, 0)], "snare": [(MJK, 38, 0, {}, 0)], "rim": [(MJK, 37, 0, {}, 0)], "hat": [(MJK, 42, 0, {}, 0)],
         "openhat": [(MJK, 46, 0, {}, 0)], "crash": [(MJK, 49, 0, {}, 0)], "crash2": [(MJK, 57, 0, {}, 0)], "china": [(MJK, 52, 0, {}, 0)],
         "ride": [(MJK, 51, 0, {}, 0)], "ridebell": [(MJK, 53, 0, {}, 0)], "tom1": [(MJK, 48, 0, {}, 0)], "tom2": [(MJK, 47, 0, {}, 0)],
         "tom3": [(MJK, 45, 0, {}, 0)], "floortom": [(MJK, 41, 0, {}, 0)], "lowfloortom": [(MJK, 41, -3, {}, 0)]}
WHOLE_KITS = {"drs": DRS, "mjk": MJKIT}


def kit_map(variant):
    base = (variant or "").split("+")[0]
    if base in WHOLE_KITS: return {"standard": WHOLE_KITS[base], "power": WHOLE_KITS[base], "room": ROOM, "orchestra": ORCH}
    return KIT4_A if variant in ("a", "c") else KIT4


def treated(variant):
    return variant in ("b", "c") or (variant or "").endswith("+b")


def choke(x, hits, chokes, bpm, fade=0.04):
    """an open hat cut by the closed and pedal hats in numpy (the whole kits' ports choke only through note polyphony): at each choke
    the stem fades out over 40 ms and stays silent until the next open hat"""
    if x is None or not chokes: return x
    spb = 60 / bpm; ons = sorted(b * spb for b, _ in hits); g = np.ones(len(x)); n = int(fade * SR)
    for c in sorted(b * spb for b in chokes):
        nxt = [t for t in ons if t > c + 1e-6]; a = int(c * SR); e = int(nxt[0] * SR) if nxt else len(x)
        if a >= len(x) or a >= e: continue
        f = np.linspace(1, 0, n)[:max(0, min(n, e - a))]; g[a:a + len(f)] = np.minimum(g[a:a + len(f)], f); g[a + len(f):e] = 0
    return x * (g[:, None] if x.ndim > 1 else g)


# drum variant b (and c): a treatment for punch. Per hit: an EQ (kick click, snare crack, tom attack) and transient emphasis; on the
# kit bus: parallel compression and light saturation, its energy then set back to the bus's own (so the kit's level is unchanged).
HIT_EQ = {"kick": [("peak", 60, 0.9, 2), ("peak", 3800, 0.9, 6)], "snare": [("peak", 200, 1.0, 2), ("peak", 4500, 1.0, 5)],
          "rim": [("peak", 4000, 1.0, 3)], **{t: [("peak", 3000, 1.0, 3)] for t in ("tom1", "tom2", "tom3", "floortom", "lowfloortom")}}
HIT_PUNCH = {"kick": 6.0, "snare": 6.0, "rim": 4.0, **{t: 4.0 for t in ("tom1", "tom2", "tom3", "floortom", "lowfloortom")}}


def transient(x, max_db):
    """transient emphasis: gain = how far a fast envelope (1.5 ms) runs over a slow one (40 ms), up to max_db, smoothed (1 ms)"""
    from scipy.signal import lfilter
    m = np.abs(x).max(1) if x.ndim > 1 else np.abs(x)
    lp = lambda y, tau: lfilter([1 - np.exp(-1 / (tau * SR))], [1, -np.exp(-1 / (tau * SR))], y)
    f, sl = lp(m, 0.0015), lp(m, 0.040) + 1e-9
    g = lp(np.clip(20 * np.log10(np.maximum(f, 1e-9) / sl), 0, max_db), 0.001); g = 10 ** (g / 20)
    return x * (g[:, None] if x.ndim > 1 else g)


def treat_hit(h, x):
    from scipy.signal import sosfilt
    if x is None: return x
    if h in HIT_EQ: x = sosfilt(np.array([biquad(k[0], k[1], k[2], k[3]) for k in HIT_EQ[h]]), x, axis=0)
    return transient(x, HIT_PUNCH[h]) if h in HIT_PUNCH else x


def drum_bus(x):
    """kit bus: parallel compression (threshold 2 dB under the bus's RMS, 8:1, 3 ms attack, 120 ms release, mixed in 6 dB under the
    dry kit), light saturation (tanh, about 1.5 dB off the loudest peaks), then the bus's energy set back to what it was"""
    import pedalboard as pb
    e0 = float(np.sum(x ** 2)) + 1e-30; rdb = 10 * np.log10(e0 / x.size)
    c = pb.Compressor(threshold_db=rdb - 2, ratio=8, attack_ms=3, release_ms=120)(np.ascontiguousarray(x.T.astype(np.float32)), SR).T.astype(np.float64)
    y = x + c * 10 ** (-6 / 20); pk = np.abs(y).max() + 1e-12; d = 1.2 / pk  # drive so the loudest peak sits at tanh(1.2)
    y = np.tanh(y * d) / d; return y * np.sqrt(e0 / (float(np.sum(y ** 2)) + 1e-30))
CHOKE = {46: [42, 44]}  # an open hat is cut by the closed and pedal hats (played at velocity 1 in the open hat's own render)


# ---------- MIDI and lanes ----------
TAIL = 6.0  # seconds rendered after the last event (sfizz_render runs with --use-eot: some kit pieces never fall fully silent)


def smf(events, bpm, path):
    """events: [(tick, prio, bytes)] on one track (prio 0 offs/setup, 1 CC, 2 ons); the track ends TAIL seconds after the last event"""
    last = max([t for t, _, _ in events] + [0]) + round(TAIL * bpm / 60 * TPB)
    ev = [(0, 0, b"\xff\x51\x03" + round(60e6 / bpm).to_bytes(3, "big"))] + events + [(last, 3, b"\xff\x01\x00")]
    open(path, "wb").write(b"MThd" + struct.pack(">IHHH", 6, 1, 1, TPB) + P3.track(ev))


def env_db(shape, frac):
    """the shape's level at frac (0..1) of the note, in dB against flat, the same curve play_theme3 sends on CC11 (FluidSynth's CC11 is
    a concave (squared) gain, so 40 log10(cc/100))"""
    pts = {"swell": [(0, 55), (0.5, 112), (1.0, 60)], "cresc": [(0, 48), (1.0, 118)], "dim": [(0, 118), (1.0, 45)]}.get(shape)
    if shape == "accent": return 40 * np.log10((124 if frac <= 0 else 86) / 100)
    if not pts: return 0.0
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if frac <= f1: v = v0 + (v1 - v0) * (frac - f0) / (f1 - f0); return 40 * np.log10(v / 100)
    return 40 * np.log10(pts[-1][1] / 100)


def curve_points(shape, a, d, n=8):
    """[(tick, dB)] for a note at tick a lasting d ticks"""
    if shape in (None, "flat"): return [(a, 0.0)]
    if shape == "accent": return [(a, env_db("accent", 0)), (a + min(int(0.3 * d), 120), env_db("accent", 1))]
    return [(a + int(d * j / n), env_db(shape, j / n)) for j in range(n + 1)]


def lanes(items, tail):
    """items: [dict(a, e, cid)] (start and end ticks, curve id); greedy: an item joins the first lane where everything it overlaps
    (with `tail` ticks of release) has the same curve id"""
    out = []
    for it in sorted(items, key=lambda x: x["a"]):
        for ln in out:
            if all(o["cid"] == it["cid"] or o["e"] + tail <= it["a"] or it["e"] + tail <= o["a"] for o in ln): ln.append(it); break
        else: out.append([it])
    return out


def sfz_range_db(path):
    """dB that CC1 spans in an SSO performance patch (its gain_cc1)"""
    try: m = re.search(r"gain_cc1=(\d+)", open(path, errors="replace").read()); return float(m.group(1)) if m else 20.0
    except OSError: return 20.0


LEAD = 0.25  # seconds of lead-in before beat 0 (Virtuosity's hats pre-roll; a hit at 0 would be lost), cut off after rendering


def leadin(ev, spt):
    """shifts note and CC events (not the tick-0 setup) by the lead-in; returns events and the samples to cut"""
    lt = round(LEAD / spt); return [(t + lt if (p > 0 or t > 0) else t, p, e) for t, p, e in ev], round(lt * spt * SR)


def run_sfizz(sfz, mid, wav, cut=0):
    subprocess.run([SFIZZ, "--sfz", sfz, "--midi", mid, "--wav", wav, "-s", str(SR), "-p", "256", "--use-eot"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import soundfile as sf
    x = sf.read(wav, always_2d=True, dtype="float64")[0]; os.remove(wav); os.remove(mid); return x[cut:]


def run_fluid(sf2, mid, wav, cut=0):
    """an SF2 through FluidSynth, to a file: gain 0.4 as play_theme3, its reverb and chorus off (the mix adds the room)"""
    subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.4", "-r", str(SR), "-O", "float", "-T", "wav", "-F", wav, sf2, mid], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import soundfile as sf
    x = sf.read(wav, always_2d=True, dtype="float64")[0]; os.remove(wav); os.remove(mid); return x[cut:]


def addto(acc, x, off=0):
    if acc is None or len(acc) < off + len(x):
        n = off + len(x); z = np.zeros((n, 2))
        if acc is not None: z[:len(acc)] += acc
        acc = z
    acc[off:off + len(x)] += x; return acc


def gain_curve(lane, n, spt):
    """per-sample gain (linear) for a lane rendered in vel mode: each item's curve (ticks, dB) from its start, held until the next item"""
    pts = sorted((round(t * spt * SR), db) for it in lane for t, db in it["pts"])
    if not pts or all(db == 0 for _, db in pts): return None
    xs = np.array([p[0] for p in pts] + [n]); ys = np.array([p[1] for p in pts] + [pts[-1][1]])
    g = 10 ** (np.interp(np.arange(n), xs, ys) / 20); g[:max(0, xs[0])] = 10 ** (ys[0] / 20); return g


# ---------- engines ----------
def note_items(layer, notes, bpm):
    """notes: [(midi, start_beat, beats, vel, shape, art)] -> items with ticks, MIDI velocity and curve"""
    items = []; rng = sfz_range_db(layer["path"]) if layer["mode"] == "cc1" else None
    for m, b, nbt, vel, shape, art in notes:
        a = round(b * TPB); d = max(30, round(nbt * TPB * (0.55 if art in ("short", "pizz") else 1.0)))
        if layer.get("palm"): d = max(30, min(d, round(0.2 * bpm / 60 * TPB)))  # a palm-muted note is choked after about 0.2 s
        v = vel * 127
        if layer.get("marc"): v = min(127, v + 30)  # marcato: velocity sets the attack strength
        elif layer["mode"] == "cc1" and not layer.get("slow"): v = max(v, 105)  # short legato notes speak fast (velocity sets attack time)
        pts = curve_points(shape if layer["mode"] == "cc1" or art not in ("short", "pizz") else "flat", a, d)
        if layer["mode"] == "cc1":  # dynamics on CC1: the note's velocity and its shape, scaled to the patch's CC1 range
            # play_theme3's expressive presets (bank 17) barely follow velocity (vel 0.5 is under 1 dB below 0.8, measured), so its
            # balance holds only if velocity moves CC1 gently here too: a quarter of the usual 40 log10 curve
            vdb = 10 * np.log10(max(vel, 0.05) / 0.8)
            pts = [(t, int(max(1, min(127, round(100 + (db + vdb) * 127 / rng))))) for t, db in pts]
            if shape == "accent" and layer.get("marc"): pts = [(a, pts[-1][1])]  # the marcato sample carries the accent
        elif layer.get("velk"):  # patches that barely follow velocity (Surge, Black and Blue): play_theme3's drop 8 dB from vel 0.8 to 0.5
            pts = [(t, db + layer["velk"] * np.log10(max(vel, 0.05) / 0.8)) for t, db in pts]
        cid = ("c", pts[0][1]) if len(pts) == 1 else ("s", a, d, shape, tuple(p[1] for p in pts))
        items.append(dict(m=m + layer.get("shift", 0), a=a, e=a + d, v=max(1, min(127, round(v))), pts=pts, cid=cid))
    return items


def resample(x, r):
    """plays x back r times faster (pitch up by 12 log2 r semitones)"""
    idx = np.arange(0, len(x) - 1, r); return np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1)


def sfz_engine(layer, notes, bpm, tag, extra_cc=None):
    """renders the notes through one SFZ; a note below the patch's lowest sample (layer lo) or above its highest (hi) plays the
    nearest key in range and is pitch-shifted the rest of the way, as a sampler stretches its edge sample (rendered r times slower,
    then resampled r times faster). Notes needing the same shift share one render. (They used to be played an octave inside
    at double or half speed, which shifted the timbre an octave: an 88 on the lead guitar had its centroid at 2924 Hz, 1904 now.)"""
    lo, hi = layer.get("lo", 0), layer.get("hi", 128); out = None; groups = {}
    for n in notes: groups.setdefault(0 if lo <= n[0] <= hi else (n[0] - hi if n[0] > hi else n[0] - lo), []).append(n)
    for k, ns in sorted(groups.items(), key=lambda kv: kv[0] != 0):  # in-range notes first, as before
        if k == 0: out = addto(out, _sfz_engine(layer, ns, bpm, tag, extra_cc)); continue
        r = 2 ** (k / 12)
        out = addto(out, resample(_sfz_engine(layer, [(n[0] - k,) + tuple(n[1:]) for n in ns], bpm / r, f"{tag}-s{k}", extra_cc), r))
    return out if out is not None else np.zeros((SR, 2))


def _sfz_engine(layer, notes, bpm, tag, extra_cc=None):
    """renders the notes through one SFZ, one sfizz run per lane; vel-mode curves are applied as gain"""
    items = note_items(layer, notes, bpm); out = None; spt = 60 / bpm / TPB
    os.makedirs(TMP, exist_ok=True)
    for j, ln in enumerate(lanes(items, round(1.0 / spt))):
        ev = [(0, 0, bytes([0xB0, c, v])) for c, v in {**layer["cc"], **(extra_cc or {})}.items()]
        if layer["mode"] == "cc1": ev.append((0, 0, bytes([0xB0, 1, ln[0]["pts"][0][1]])))
        for it in ln:
            ev += [(it["a"], 2, bytes([0x90, it["m"], it["v"]])), (it["e"], 0, bytes([0x80, it["m"], 0]))]
            if layer["mode"] == "cc1": ev += [(t, 1, bytes([0xB0, 1, v])) for t, v in it["pts"]]
        base = f"{TMP}/{tag}-{os.getpid()}-{threading.get_ident()}-{j}"; ev, cut = leadin(ev, spt); smf(ev, bpm, base + ".mid")
        x = run_sfizz(layer["path"], base + ".mid", base + ".wav", cut)
        if layer["mode"] != "cc1":
            g = gain_curve(ln, len(x), spt)
            if g is not None: x = x * g[:, None]
        out = addto(out, x)
    return out if out is not None else np.zeros((SR, 2))


# Surge XT: one plugin instance per thread (loading takes seconds), patch state swapped per render
_tl = threading.local(); _states = {}
JT = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"
DROP_FX = {1, 2, 11, 22, 27, 30}  # delay, reverb, reverb 2, nimbus, spring reverb, floaty delay: the mix adds its own room


def juce_b64(b):
    v = int.from_bytes(b, "little"); return f"{len(b)}." + "".join(JT[(v >> (6 * i)) & 63] for i in range(((len(b) * 8) + 5) // 6))


def surge_state(patch):
    """VST3 state for a factory .fxp: its patch chunk with the room effects switched off and play mode set to poly"""
    if patch in _states: return _states[patch]
    raw = open(f"{SURGE_PATCHES}/{patch}", "rb").read(); chunk = raw[60:]
    i = chunk.find(b"<?xml"); j = chunk.find(b"</patch>") + len(b"</patch>"); xml = chunk[i:j].decode("utf8", "replace")
    xml = re.sub(r'(<fx\d+_type type="0" value=")(\d+)"', lambda m: m.group(1) + ("0" if int(m.group(2)) in DROP_FX else m.group(2)) + '"', xml)
    xml = re.sub(r'(<[ab]_polymode type="\d+" value=")\d+"', r'\g<1>0"', xml)
    xb = xml.encode("utf8"); head = bytearray(chunk[:i])
    struct.pack_into("<I", head, 4, len(xb))  # sub3 header: xml size, little endian
    body = bytes(head) + xb + chunk[j:]
    xmlstate = f'<?xml version="1.0" encoding="UTF-8"?>\n<VST3PluginState><IComponent>{juce_b64(body)}</IComponent></VST3PluginState>'.encode("utf8") + b"\x00"
    st = b"VC2!" + struct.pack("<I", len(xmlstate)) + xmlstate; _states[patch] = st; return st


def surge_plugin():
    """one instance, used from the main thread only (pedalboard refuses to load or reset Surge XT elsewhere)"""
    if threading.current_thread() is not threading.main_thread(): raise RuntimeError("Surge XT renders run on the main thread")
    if not hasattr(_tl, "surge"):
        import pedalboard; _tl.surge = pedalboard.load_plugin(SURGE); _tl.patch = None
    return _tl.surge


def uses_surge(part):
    return any(l["eng"] == "surge" for ls in INST[part].values() for l in ls)


def surge_engine(layer, notes, bpm, tag):
    from mido import Message
    p = surge_plugin()
    if _tl.patch != layer["path"]:
        p.raw_state = surge_state(layer["path"]); _tl.patch = layer["path"]
        p([], duration=0.5, sample_rate=SR, num_channels=2, reset=False)  # let the patch load settle
    items = note_items(layer, notes, bpm); spt = 60 / bpm / TPB; out = None
    for ln in lanes(items, round(1.0 / spt)):
        msgs = []
        for it in ln:
            msgs += [Message("note_on", note=it["m"], velocity=it["v"], time=it["a"] * spt), Message("note_off", note=it["m"], velocity=0, time=it["e"] * spt)]
        dur = max(it["e"] for it in ln) * spt + 4.0
        x = np.asarray(p(sorted(msgs, key=lambda m: m.time), duration=dur, sample_rate=SR, num_channels=2, buffer_size=256, reset=False), dtype=np.float64).T
        g = gain_curve(ln, len(x), spt)
        if g is not None: x = x * g[:, None]
        out = addto(out, x)
    return trim(out) if out is not None else np.zeros((SR, 2))


def trim(x, floor=1e-5):
    nz = np.nonzero(np.abs(x).max(1) > floor)[0]; return x[:nz[-1] + 1] if len(nz) else x[:SR]


# guitar amps: Guitarix LV2 (run by lv2file; its cabinet convolvers need a host feature lv2file lacks, so the cabinet is a filter here)
GX = "http://guitarix.sourceforge.net/plugins/"
CHAINS = {
    "rhythm": dict(di_db=6, vel_k=30, palm_db=9, pre=[(GX + "gxts9#ts9sim", {"fslider0_": 0, "fslider1_": 500, "fslider2_": 0.25}),
                                (GX + "gxmetal_amp#metal_amp", {"DRIVE": 12, "TONE": 0.45, "PREGAIN": 0, "GAIN1": 0})], cab="4x12"),
    "lead": dict(di_db=6, vel_k=30, palm_db=9, pre=[(GX + "gxts9#ts9sim", {"fslider0_": 0, "fslider1_": 600, "fslider2_": 0.55}),
                              (GX + "gx_jcm800pre_#_jcm800pre_", {"P6v": 0.75, "Middle": 0.6, "Bass": 0.45, "Treble": 0.55, "WET_DRY": 50, "GAIN": 0})], cab="2x12"),
    "clean": dict(di_db=0, vel_k=-8, palm_db=2, pre=[(GX + "gx_studiopre#studiopre", {"bright": 1, "volume": 0.35, "bass": 0.5, "middle": 0.5, "treble": 0.6, "master": 0.5})], cab="open"),
}


def biquad(kind, f, q=0.707, db=0.0):
    """RBJ biquad as a scipy sos row"""
    w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); A = 10 ** (db / 40); c = np.cos(w)
    if kind == "lp": b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "hp": b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "hs":  # high shelf (q is the shelf slope S)
        al = np.sin(w) / 2 * np.sqrt((A + 1 / A) * (1 / q - 1) + 2); sa = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + sa), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sa)]
        a = [(A + 1) - (A - 1) * c + sa, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sa]
    else: b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]  # peak
    return np.array(b + a) / a[0]


CABS = {  # speaker and mic: low cut, cabinet thump, a mid scoop, the cone's presence peak and a gentle top roll-off (a steeper one
    # cut the guitars' top 20 dB under play_theme3's; calibration's shelf then sets the last of the top end against it)
    "4x12": [("hp", 75, 0.7), ("peak", 110, 1.0, 3), ("peak", 450, 1.0, -3), ("peak", 2400, 1.2, 4), ("peak", 4200, 1.6, 2), ("lp", 7000, 0.7), ("lp", 12000, 0.7)],
    "2x12": [("hp", 85, 0.7), ("peak", 130, 1.0, 2), ("peak", 800, 0.9, 1.5), ("peak", 2200, 1.2, 3), ("peak", 4500, 1.6, 2), ("lp", 7500, 0.7), ("lp", 12000, 0.7)],
    "open": [("hp", 70, 0.7), ("peak", 200, 0.8, 1), ("peak", 2800, 1.0, 2), ("lp", 8000, 0.7), ("lp", 12000, 0.7)],
}


def cab(x, kind):
    from scipy.signal import sosfilt
    sos = np.array([biquad(k[0], k[1], k[2], k[3] if len(k) > 3 else 0) for k in CABS[kind]]); return sosfilt(sos, x)


# ---------- top end matched to play_theme3 ----------
SHELF_HZ = 4500; SHELF_RANGE = (-12.0, 15.0)


def top_db(x):
    """energy above 6 kHz against the whole, dB"""
    m = x.mean(1) if x.ndim > 1 else x; s = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR)
    return 10 * np.log10(s[f >= 6000].sum() / (s.sum() + 1e-30) + 1e-30)


def shelf(x, g):
    from scipy.signal import sosfilt
    return x if abs(g) < 0.05 else sosfilt(np.array([biquad("hs", SHELF_HZ, 1.0, g)]), x, axis=0)


def match_shelf(x, target_db, rng=SHELF_RANGE):
    """the high-shelf gain (dB, within rng) that gives x the target top_db: bisection"""
    lo, hi = rng
    if top_db(shelf(x, hi)) <= target_db: return hi
    if top_db(shelf(x, lo)) >= target_db: return lo
    for _ in range(18):
        mid = (lo + hi) / 2
        if top_db(shelf(x, mid)) < target_db: lo = mid
        else: hi = mid
    return round((lo + hi) / 2, 2)


def vel_gain(x, notes, bpm, table):
    """a gain that follows each note's velocity: table [(vel, dB)], stepped at each onset (3 ms ramp; the loudest of notes struck
    together wins), so a part answers velocity as play_theme3's does"""
    if not table or x is None: return x
    spb = 60 / bpm; on = {}; tv = [a for a, _ in table]; td = [d for _, d in table]
    for n in notes:
        t = round(n[1] * spb * SR); on[t] = max(on.get(t, -99), float(np.interp(n[3], tv, td)))
    xs, ys = [], []
    for t in sorted(on): xs += [max(0, t - 144), t]; ys += [ys[-1] if ys else on[t], on[t]]
    g = 10 ** (np.interp(np.arange(len(x)), xs, ys) / 20); return x * (g[:, None] if x.ndim > 1 else g)


def widen(x, side_db, max_gain_db=12.0):
    """sets a stem's side-to-mid energy ratio to side_db: scales its side, and where the stem has too little side to scale (a mono
    synth), adds a decorrelated side (the mid above 200 Hz, 9 ms late), which cancels when summed to mono"""
    from scipy.signal import sosfilt
    if x is None or x.ndim < 2 or len(x) < 2: return x
    m = (x[:, 0] + x[:, 1]) / 2; s = (x[:, 0] - x[:, 1]) / 2; em = float(np.sum(m ** 2)) + 1e-30; es = float(np.sum(s ** 2)); t = 10 ** (side_db / 10)
    if es > 1e-8 * em: s = s * min(10 ** (max_gain_db / 20), np.sqrt(t * em / es)); es = float(np.sum(s ** 2))
    if es < t * em * 0.9:
        dl = int(0.009 * SR); d = sosfilt(np.array([biquad("hp", 200, 0.7)]), np.concatenate([np.zeros(dl), m[:-dl]])); ed = float(np.sum(d ** 2)) + 1e-30
        s = s + d * np.sqrt(max(0.0, t * em - es) / ed)
    return np.stack([m + s, m - s], 1)


def lead_preamp(x):
    """Guitarix's JCM800 preamp as the lead chain sets it (gain 0, half dry): there it is a fixed filter, kept here as its impulse
    response (measured on Guitarix 0.42.1, equal to -145 dB). Later versions play the same setting 24 dB louder, which would throw off
    the lead guitar's level match."""
    from scipy.signal import fftconvolve
    return fftconvolve(np.asarray(x, float), np.load(os.path.join(HERE, "lead-preamp-ir.npy")))[:len(x)]


def lv2(x, uri, params, tag):
    if uri.endswith("#_jcm800pre_"): return lead_preamp(x)
    import soundfile as sf
    a = f"{TMP}/{tag}-{os.getpid()}-{threading.get_ident()}-in.wav"; b = a[:-6] + "out.wav"; sf.write(a, x, SR, subtype="FLOAT")
    cmd = ["lv2file", "-i", a, "-o", b, "--ignore-clipping"] + sum((["-p", f"{k}:{v}"] for k, v in params.items()), []) + [uri]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    y = sf.read(b, dtype="float64")[0]; os.remove(a); os.remove(b); return y[:, 0] if y.ndim > 1 else y


def palm_shape(x, items, spt, tau=0.09):
    """palm mutes: each pick's DI decays fast (choked by the hand) and loses its top"""
    from scipy.signal import sosfilt
    g = np.zeros(len(x)); starts = sorted({round(it["a"] * spt * SR) for it in items}) + [len(x)]
    for s0, s1 in zip(starts, starts[1:]):
        t = np.arange(max(0, s1 - s0)) / SR; g[s0:s1] = np.exp(-t / tau)
    return sosfilt(np.array([biquad("lp", 1400, 0.7), biquad("lp", 1800, 0.6)]), x * g[:, None] if x.ndim > 1 else x * g, axis=0)


def di_engine(layer, notes, bpm, tag, bend_cents=0.0):
    """the DI (dry pickup) of a guitar or bass, mono"""
    extra = {}
    x = sfz_engine(layer, notes, bpm, tag, extra)
    if bend_cents:  # a second take a touch off pitch: resample
        r = 2 ** (bend_cents / 1200); idx = np.arange(0, len(x) - 1, r); x = np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(2)], 1)
    if layer.get("palm"):
        items = note_items(layer, notes, bpm); x = palm_shape(x, items, 60 / bpm / TPB)
    return x.mean(1)


def amp_engine(layers_notes, bpm, tag, chain, bend_cents=0.0):
    """layers_notes: [(layer, notes)] of one guitar (picked and palm-muted DI summed before the amp, as on a real guitar)"""
    di = None
    for layer, ns in layers_notes:
        d = di_engine(layer, ns, bpm, tag, bend_cents); di = addto(di, np.stack([d, d], 1))
    c = CHAINS[chain]; y = np.concatenate([di[:, 0] * 10 ** (c["di_db"] / 20), np.zeros(SR // 2)])
    for uri, prm in c["pre"]: y = lv2(y, uri, prm, tag)
    y = cab(y, c["cab"])
    # after a distorting amp the pick's strength barely changes the level, but play_theme3's guitars follow velocity, and its palm
    # mutes are full notes: a gain that follows the latest pick (and lifts palm-muted picks) keeps that balance
    if c["vel_k"] or c["palm_db"]:
        spb = 60 / bpm; on = {}
        for layer, ns in layers_notes:
            for m, b, nbt, vel, shape, art in ns:
                t = round(b * spb * SR); g = c["vel_k"] * np.log10(max(vel, 0.05) / 0.8) + (c["palm_db"] if art == "palm" else 0)
                on[t] = max(on.get(t, -99), g)
        ts = sorted(on); xs, ys = [], []
        for t in ts: xs += [max(0, t - 144), t]; ys += [ys[-1] if ys else on[t], on[t]]
        if xs: y = y * 10 ** (np.interp(np.arange(len(y)), xs, ys) / 20)
    return np.stack([y, y], 1)


def bass_chain(x):
    """picked bass DI: a little low-mid weight and soft saturation, mono"""
    from scipy.signal import sosfilt
    m = x.mean(1); m = sosfilt(np.array([biquad("hp", 35, 0.7), biquad("peak", 100, 0.9, 2), biquad("peak", 800, 1.0, 1.5), biquad("lp", 6000, 0.7)]), m)
    m = np.tanh(m * 2.5) / 2.5; return np.stack([m, m], 1)  # fixed drive, so velocity still sets the level


def fluid_engine(prog, notes, bpm, tag):
    """play_theme3's FluidSynth soundfont, dry and centred (play_theme4 pans and adds the room)"""
    rows = [(prog[0], prog[1], 0, m, b, nbt, vel, shape, art in ("short", "pizz")) for m, b, nbt, vel, shape, art in notes]
    os.makedirs(TMP, exist_ok=True); mid = f"{TMP}/{tag}-fl-{os.getpid()}-{threading.get_ident()}.mid"
    P3.midi_file(rows, mid, bpm, 0.0, 0); return P3.synth(mid, mid + ".wav")


def hit_engine(spec, hits, bpm, tag, kit_name, hit, chokes=(), vmap=None):
    """one drum hit's stem: hits [(start_beat, vel)]; spec: layers [(sfz, key, semitones, ccs, dB)] or None (FluidSynth kit);
    chokes: beats of the hits that cut this one (an open hat's closed and pedal hats), played at velocity 1 in the same render;
    vmap: [(vel, MIDI vel)], the velocity each written velocity is played at (calibrated so the hit follows velocity as play_theme3's)"""
    if vmap: hits = [(b, min(vmap, key=lambda e: abs(e[0] - v))[1]) for b, v in hits]  # nearest entry: velocity layers are steps
    if spec is None:
        import render_theme3 as R3
        os.makedirs(TMP, exist_ok=True); mid = f"{TMP}/{tag}-hit-{hit}-{os.getpid()}-{threading.get_ident()}.mid"
        P3.midi_file([(R3.HITS[hit], b, v) for b, v in hits], mid, bpm, 0, 0, drum_kit=R3.KITS[kit_name]); return P3.synth(mid, mid + ".wav")
    out = None; os.makedirs(TMP, exist_ok=True)
    for li, (sfz, key, semi, ccs, db) in enumerate(spec):
        r = 2 ** (semi / 12)  # pitch by resampling: hits placed r times later, the render then played back r times faster
        b2t = lambda b: round(b * TPB * r)
        ev = [(0, 0, bytes([0xB0, c, v])) for c, v in ccs.items()]
        for b, v in hits: a = b2t(b); ev += [(a, 2, bytes([0x90, key, max(1, min(127, round(v * 127)))])), (a + TPB // 2, 0, bytes([0x80, key, 0]))]
        for b in chokes:
            for ck in CHOKE.get(key, []): a = b2t(b); ev += [(a, 2, bytes([0x90, ck, 1])), (a + 60, 0, bytes([0x80, ck, 0]))]
        base = f"{TMP}/{tag}-hit-{hit}-{li}-{os.getpid()}-{threading.get_ident()}"
        if sfz.endswith(".sf2"): ev = [(0, 0, bytes([0xC0, 0]))] + ev  # an AVL kit: bank 0, program 0 on a normal channel
        ev, cut = leadin(ev, 60 / bpm / TPB); smf(ev, bpm, base + ".mid")
        x = run_fluid(sfz, base + ".mid", base + ".wav", cut) if sfz.endswith(".sf2") else run_sfizz(sfz, base + ".mid", base + ".wav", cut)
        if semi: x = resample(x, r)
        out = addto(out, x * 10 ** (db / 20))
    return out
