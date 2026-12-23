"""The kit's own Surge XT patches: bass sounds the factory set lacks (wobble, growl, reese) and a chop lead, built as patch state
from the Init Saw template by setting parameters and adding modulation routings in its XML. Catalogue entries name them with
"patch": "wf:<name>"; synths4 renders them through its own Surge engine.
Tempo: Surge gets no tempo from the renderer, so a patch with an LFO in time has its rate set in Hz from the piece's bpm when the state
is built. A theme names the rate with the id: "synbass-wf-wobble-a@1/8" (RATES: cycles per beat); without one the patch's own rate.
Voice LFOs are set to Keytrigger, so each note's wobble starts in phase.
Parameter layout (read from the plugin's own parameter list and the factory patches): cutoff in semitones from 440 Hz; LFO rate
log2 Hz; envelope times log2 seconds; filter type, waveshaper type and filter configuration as index numbers into the lists below.
Modulation sources (patch XML modrouting source=): 15 amp EG, 16 filter EG, 17 to 22 voice LFO 1 to 6."""
import math, re, struct

TEMPLATE = "Templates/Init Saw.fxp"
RATES = {"1/4": 1.0, "1/8": 2.0, "1/8T": 3.0, "1/16": 4.0}  # LFO cycles per beat
FILTER = {"off": 0, "lp12": 1, "lp24": 2, "bp12": 6, "notch12": 7, "comb+": 8, "lpvintage": 10, "lpobxd24": 12, "lpdiode": 15,
          "bpobxd12": 22, "bp24": 23, "comb-": 25, "lpreswarp": 28, "bpreswarp": 31}
WS = {"off": 0, "soft": 1, "hard": 2, "asym": 3, "digital": 5, "fuzz": 24, "heavyfuzz": 26, "medium": 40, "ojd": 41}
CONFIG = {"serial1": 0, "serial2": 1, "serial3": 2, "dual1": 3, "dual2": 4, "stereo": 5, "ring": 6, "wide": 7}
LFO_SHAPE = {"sine": 0, "tri": 1, "square": 2, "saw": 3}
SRC = {"ampeg": 15, "filtereg": 16, "lfo1": 17, "lfo2": 18}


def st(f):
    """cutoff value for a frequency in Hz"""
    return 12 * math.log2(f / 440.0)


SUB = {"growl-a": (0, 0.6), "growl-b": (0, 0.6)}


def _sine_osc():
    """Init Sine's oscillator 1 tags (a sine has other parameter types than the classic oscillator)"""
    import packs4 as K
    raw = open(f"{K.SURGE_PATCHES}/Templates/Init Sine.fxp", "rb").read(); x = raw[raw.find(b"<?xml"):raw.find(b"</patch>")].decode("utf8")
    return re.findall(r'<a_osc1_\w+ [^>]*?/>', x)


def add_sub(xml, octave, vol):
    for t in _sine_osc():
        name = re.match(r"<(a_osc1_\w+)", t).group(1); bn = "b" + name[1:]
        xml, n = re.subn(rf'<{bn} [^>]*?/>', lambda m: "<" + bn + t[len(name) + 1:], xml)
        if n != 1: raise KeyError(f"wfpatch4: no {bn}")
    xml = setp(xml, "scenemode", 2); xml = setp(xml, "b_osc1_octave", int(octave)); xml = setp(xml, "b_volume", vol)
    return setp(xml, "b_env1_release", -4.5)


def _base():
    """(chunk head, xml, chunk tail) of the template: room effects absent, poly"""
    import packs4 as K
    raw = open(f"{K.SURGE_PATCHES}/{TEMPLATE}", "rb").read(); chunk = raw[60:]
    i = chunk.find(b"<?xml"); j = chunk.find(b"</patch>") + len(b"</patch>")
    return chunk[:i], chunk[i:j].decode("utf8"), chunk[j:]


def setp(xml, name, value):
    v = str(int(value)) if isinstance(value, int) and not isinstance(value, bool) else f"{float(value):.8f}"
    xml, n = re.subn(rf'(<{name} type="\d" value=")[^"]*"', lambda m: m.group(1) + v + '"', xml)
    if n != 1: raise KeyError(f"wfpatch4: no parameter {name}")
    return xml


def addmod(xml, target, source, depth):
    r = f'<modrouting source="{SRC[source]}" depth="{float(depth):.6f}" muted="0" source_index="0" />'
    m = re.search(rf'<{target} type="\d" value="[^"]*"[^>]*?(/?)>', xml)
    if not m: raise KeyError(f"wfpatch4: no parameter {target}")
    if m.group(1) == "/":  # self-closing: open it
        tag = m.group(0)[:-2].rstrip() + ">"; return xml[:m.start()] + tag + r + f"</{target}>" + xml[m.end():]
    return xml[:m.end()] + r + xml[m.end():]


def osc(n, shape=0.0, level=1.0, pitch=0.0, octave=0, voices=1, detune=0.1, sub=0.0, on=True):
    o = f"a_osc{n}"
    return {f"{o}_param0": shape, f"{o}_param3": sub, f"{o}_param5": detune, f"{o}_param6": int(voices), f"{o}_pitch": pitch,
            f"{o}_octave": int(octave), f"a_level_o{n}": level, f"a_mute_o{n}": 0 if on else 1}


def lfo(n, shape="sine", hz=1.0, unipolar=False, phase=0.0, deform=0.0):
    l = f"a_lfo{n - 1}"
    return {f"{l}_shape": LFO_SHAPE[shape], f"{l}_rate": math.log2(hz), f"{l}_trigmode": 1, f"{l}_unipolar": int(unipolar),
            f"{l}_phase": phase, f"{l}_deform": deform}


def env(n, a=-8.0, d=-2.0, s=1.0, r=-5.0):
    e = f"a_env{n}"
    return {f"{e}_attack": a, f"{e}_decay": d, f"{e}_sustain": s, f"{e}_release": r}


def hz_for(rate, bpm):
    return bpm / 60.0 * RATES[rate]


# ---------- the patches: name -> (params, modroutings, timed: default rate or None) ----------
def spec(name, bpm, rate):
    hz = hz_for(rate, bpm) if rate else None
    P = {"a_fb_config": CONFIG["serial1"]}; M = []
    if name == "wobble-a":  # saw stack and sub into a 24 dB low-pass, a sine LFO opening it from 90 Hz to 4 kHz in time
        P.update(osc(1, 0.0, voices=3, detune=0.12, sub=0.25)); P.update(osc(2, 0.0, 0.8, pitch=0.07, octave=0))
        P.update(osc(3, -1.0, 0.35, octave=-1)); P.update(env(1, -8, -2, 1.0, -4.5)); P.update(lfo(1, "sine", hz, unipolar=True, phase=0.75))
        P.update({"a_filter1_type": FILTER["lp24"], "a_filter1_cutoff": st(90), "a_filter1_resonance": 0.45, "a_ws_type": WS["soft"], "a_ws_drive": 6.0, "a_volume": 0.85})
        M.append(("a_filter1_cutoff", "lfo1", st(4000) - st(90)))
    elif name == "wobble-b":  # square stack into a resonant warp low-pass, a triangle LFO, fuzz after: harder, more vocal
        P.update(osc(1, -1.0, voices=2, detune=0.15, sub=0.4)); P.update(osc(2, 0.0, 0.7, pitch=-0.09))
        P.update(env(1, -8, -2, 1.0, -4.5)); P.update(lfo(1, "tri", hz, unipolar=True, phase=0.5))
        P.update({"a_filter1_type": FILTER["lpreswarp"], "a_filter1_cutoff": st(110), "a_filter1_resonance": 0.6, "a_filter1_keytrack": 0.5,
                  "a_ws_type": WS["heavyfuzz"], "a_ws_drive": 4.0, "a_filter2_type": FILTER["lp12"], "a_filter2_cutoff": st(6000),
                  "a_volume": 0.7})
        M.append(("a_filter1_cutoff", "lfo1", st(3200) - st(110)))
    elif name == "growl-a":  # saw FM-ed by a second saw into two parallel band-passes (a two-formant vowel) swept in opposite
        P.update(osc(1, 0.0)); P.update(osc(2, 0.0, 0.0, octave=1)); P.update(osc(3, -1.0, 0.5, octave=-1))
        P.update({"a_fm_switch": 1, "a_fm_depth": -8.0}); P.update(env(1, -8, -2, 1.0, -4.5))
        P.update(lfo(1, "sine", hz, unipolar=False, phase=0.25))
        P.update({"a_fb_config": CONFIG["dual1"], "a_filter1_type": FILTER["bp12"],
                  "a_filter1_cutoff": st(500), "a_filter1_resonance": 0.85, "a_filter2_type": FILTER["bp12"], "a_filter2_cutoff": st(1400),
                  "a_filter2_resonance": 0.85, "a_ws_type": WS["medium"], "a_ws_drive": 4.0, "a_volume": 0.8})
        M += [("a_filter1_cutoff", "lfo1", -12.0), ("a_filter2_cutoff", "lfo1", 18.0)]
    elif name == "growl-b":  # per note "yow": a comb filter swept down by the filter envelope, then a low-pass, OJD drive
        P.update(osc(1, 0.0, sub=0.6)); P.update(osc(2, -1.0, 0.6, octave=1))
        P.update({"a_fm_switch": 1, "a_fm_depth": -10.0}); P.update(env(1, -8, -2, 1.0, -4.5)); P.update(env(2, -6.0, -1.2, 0.25, -3.0))
        P.update({"a_filter1_type": FILTER["comb+"], "a_filter1_cutoff": st(300), "a_filter1_resonance": 0.7, "a_filter1_envmod": 30.0,
                  "a_filter1_keytrack": 0.5, "a_ws_type": WS["ojd"], "a_ws_drive": 10.0, "a_filter2_type": FILTER["lp24"],
                  "a_filter2_cutoff": st(1000), "a_filter2_envmod": 36.0, "a_filter2_resonance": 0.35, "a_volume": 0.7})
        if hz:  # in time, a second sweep: the LFO moves the comb, so held notes keep talking
            P.update(lfo(1, "sine", hz, unipolar=False, phase=0.25)); M.append(("a_filter1_cutoff", "lfo1", 10.0))
    elif name == "reese":  # two detuned saw stacks phasing slowly, low-passed, driven; a slow LFO breathes the cutoff
        P.update(osc(1, 0.0, voices=3, detune=0.22)); P.update(osc(2, 0.0, 1.0, pitch=0.16, voices=3, detune=0.18))
        P.update(osc(3, -1.0, 0.5, octave=-1)); P.update(env(1, -7, -2, 1.0, -4.0)); P.update(lfo(1, "sine", 0.3))
        P.update({"a_filter1_type": FILTER["lpvintage"], "a_filter1_cutoff": st(1200), "a_filter1_resonance": 0.25,
                  "a_ws_type": WS["medium"], "a_ws_drive": 7.0, "a_volume": 0.8})
        M.append(("a_filter1_cutoff", "lfo1", 7.0))
    elif name == "chop":  # bright square and saw with a fast filter envelope and a pitch zap at each note's start
        P.update(osc(1, -1.0, voices=2, detune=0.08)); P.update(osc(2, 0.0, 0.8, pitch=0.1, octave=1))
        P.update(env(1, -8, -2.5, 0.7, -5)); P.update(env(2, -8, -3.6, 0.15, -4))
        P.update({"a_filter1_type": FILTER["lp12"], "a_filter1_cutoff": st(900), "a_filter1_resonance": 0.35, "a_filter1_envmod": 48.0,
                  "a_filter1_keytrack": 0.6, "a_ws_type": WS["asym"], "a_ws_drive": 3.0, "a_volume": 0.85})
        M.append(("a_pitch", "filtereg", 12.0))
    else:
        raise KeyError(f"wfpatch4: no patch {name}")
    return P, M


TIMED = {"wobble-a": "1/8", "wobble-b": "1/8", "growl-a": "1/4", "growl-b": None}  # rate-capable patches and their default rate


def resolve(name, rate):
    """the rate a patch renders at: the id's rate, else the patch's default (None for untimed patches)"""
    if name in FAMILY:  # the per-note family: no LFO, so no rate
        if rate: raise KeyError(f"wfpatch4: {name} takes no rate")
        return None
    if name not in TIMED and name not in ("reese", "chop"): raise KeyError(f"wfpatch4: no patch {name}")
    if rate and name not in TIMED: raise KeyError(f"wfpatch4: {name} takes no rate")
    if rate and rate not in RATES: raise KeyError(f"wfpatch4: rate {rate!r} (one of {', '.join(RATES)})")
    return rate or TIMED.get(name)


_states = {}


def xml_for(name, bpm, rate=None):
    rate = resolve(name, rate)
    if name in FAMILY: return family_xml(name)
    P, M = spec(name, bpm, rate)
    head, xml, tail = _base()
    for k, v in P.items(): xml = setp(xml, k, v)
    for t, s, dpt in M: xml = addmod(xml, t, s, dpt)
    if name in SUB: xml = add_sub(xml, *SUB[name])
    return head, xml, tail


def state(name, bpm, rate=None):
    """VST3 state for our patch at a tempo"""
    import packs4 as K
    rate = resolve(name, rate); key = (name, rate, round(float(bpm), 3) if rate else None)
    if key in _states: return _states[key]
    head, xml, tail = xml_for(name, bpm, rate)
    xb = xml.encode("utf8"); head = bytearray(head); struct.pack_into("<I", head, 4, len(xb)); body = bytes(head) + xb + tail
    xs = f'<?xml version="1.0" encoding="UTF-8"?>\n<VST3PluginState><IComponent>{K.juce_b64(body)}</IComponent></VST3PluginState>'.encode("utf8") + b"\x00"
    s = b"VC2!" + struct.pack("<I", len(xs)) + xs; _states[key] = s; return s


def state_key(name, bpm, rate=None):
    rate = resolve(name, rate); return f"wf:{name}" + (f"@{rate}@{float(bpm):.3f}" if rate else "")


SRC.update(lfo3=19, lfo4=20, lfo5=21, lfo6=22, velocity=1)
ENV_SHAPE = 6  # a voice LFO's Envelope shape: its DAHDSR alone (Surge's lfo_type order: sine, tri, square, saw, noise, S&H, envelope)
SH_SHAPE = 5  # sample and hold


def sec(t):
    """an envelope time in Surge's units (log2 seconds)"""
    return math.log2(t)


def envlfo(n, a=0.0, h=0.0, d=0.1, s=0.0, r=0.0, delay=0.0, scene="a"):
    """voice LFO n (1 to 6) as a per-note envelope; times in seconds (0: instant)"""
    l = f"{scene}_lfo{n - 1}"; t = lambda x: sec(x) if x > 0 else -8.0
    return {f"{l}_shape": ENV_SHAPE, f"{l}_trigmode": 1, f"{l}_unipolar": 1, f"{l}_magnitude": 1.0, f"{l}_delay": t(delay),
            f"{l}_attack": t(a), f"{l}_hold": t(h), f"{l}_decay": t(d), f"{l}_sustain": s, f"{l}_release": t(r) if r != "hold" else 5.0}


def shlfo(n, hz, scene="a"):
    """voice LFO n as sample and hold at hz, restarted by each note (bipolar)"""
    l = f"{scene}_lfo{n - 1}"
    return {f"{l}_shape": SH_SHAPE, f"{l}_trigmode": 1, f"{l}_unipolar": 0, f"{l}_magnitude": 1.0, f"{l}_rate": math.log2(hz)}


def envs(n, a=0.0, d=0.1, s=1.0, r=0.05):
    """amp (1) or filter (2) EG of scene A, times in seconds"""
    t = lambda x: sec(x) if x > 0 else -8.0
    return env(n, t(a), t(d), s, t(r))


# the release drop: two envelopes on pitch that cancel while the note is held (one holds through the release, one falls), so the
# pitch falls by `st` semitones over `t` seconds after note off and stays put before it
def release_drop(st, t):
    return {**envlfo(3, d=0.01, s=1.0, r=t), **envlfo(4, d=0.01, s=1.0, r="hold")}, [("a_pitch", "lfo3", -float(st)), ("a_pitch", "lfo4", float(st))]


# scene B, the body (the same in every bass); the sine comes from add_sub
BODY = {"b_fb_config": CONFIG["serial1"], "b_level_o1": 0.747, "b_osc1_retrigger": 1,
        "b_osc2_type": 0, "b_osc2_param0": 0.0, "b_osc2_octave": 1, "b_level_o2": 1.0, "b_mute_o2": 0, "b_osc2_retrigger": 1,
        "b_filter1_type": FILTER["lp24"], "b_filter1_cutoff": st(360), "b_filter1_resonance": 0.2, "b_filter1_keytrack": 0.5,
        "b_ws_type": WS["soft"], "b_ws_drive": 4.0, "b_filter2_type": 0}
BODY_VOL = 0.593
VOWEL = {False: "a_filter1_cutoff", True: "a_filter2_cutoff"}  # the vowel's cutoff, plain and rough mouth
SRC.update(random=31)  # a random value per note (bipolar), drawn at note on


def engine(vowel=550.0, res=0.57, drive=13.4, top=2000.0, noise=0.3, detune=0.25, voices=3, att=0.045, rel=0.025, avol=0.604,
           f1type="lp24", ws="fuzz", body_att=None, body_rel=None, rough=False):
    """(P, M, sub) of the bass engine with its mouth (scene A) set: vowel = filter 1's cutoff (Hz at C2-ish; tracks the note a
    little), res its resonance, drive the grit, top filter 2's cutoff; att/rel scene A's amp EG (the body's follow unless given).
    rough: the rough mouth. Two detuned sources ring-modulated together and driven first, then the vowel: a broad band-pass
    (filter 2) after the drive, so the grit churns inside the vowel instead of a resonant peak sweeping over a plain tone. Filter 1 is then a gentle low-pass at top before the
    drive, and the vowel's cutoff is VOWEL[True] (a_filter2_cutoff)"""
    if rough:
        P, M, sub = engine(vowel=top, res=0.0, drive=drive, top=vowel, noise=noise, detune=detune, voices=voices, att=att, rel=rel,
                           avol=avol, f1type="lp12", ws=ws, body_att=body_att, body_rel=body_rel)
        P.update(osc(2, 0.0, 0.6, pitch=0.15, octave=1)); P.update(osc(3, -1.0, 0.4, pitch=-0.1))
        P.update({"a_level_ring12": 0.4, "a_mute_ring12": 0, "a_filter1_keytrack": 0.0, "a_filter2_type": FILTER["bp12"],
                  "a_filter2_resonance": res, "a_filter2_keytrack": 0.3})
        return P, M, sub
    P = {"a_fb_config": CONFIG["serial1"], "a_osc1_retrigger": 1, "a_osc2_retrigger": 1, "a_osc3_retrigger": 1}
    P.update(osc(1, 0.0, 1.0, voices=voices, detune=detune)); P.update(osc(2, 0.0, 0.6, pitch=0.07, octave=1)); P.update(osc(3, -1.0, 0.3))
    P.update({"a_level_noise": noise, "a_mute_noise": 0, "a_drift": 0.6, "a_lowcut": st(155),
              "a_filter1_type": FILTER[f1type], "a_filter1_cutoff": st(vowel), "a_filter1_resonance": res, "a_filter1_keytrack": 0.3,
              "a_filter1_envmod": 0.0, "a_ws_type": WS[ws], "a_ws_drive": drive,
              "a_filter2_type": FILTER["lp12"], "a_filter2_cutoff": st(top), "a_filter2_resonance": 0.3, "a_filter2_keytrack": 0.0,
              "a_volume": avol})
    P.update(envs(1, att, 1.0, 1.0, rel)); P.update(envs(2, 0.0, 0.05, 0.0, 0.05))
    ba = att if body_att is None else body_att; br = rel if body_rel is None else body_rel
    sub = {"vol": BODY_VOL, "a": ba, "d": 0.5, "s": 1.0, "r": br, "pitch": False, "B": dict(BODY)}
    return P, [], sub


def _fam(name):
    """(params, mod routings, sub) for a family patch; sub: scene B (the body, or for the old rubber a sine sub) settings with
    "B" extra scene B parameters, or None (the synth blips)"""
    M = []
    if name in BASS:
        if name in ("grunt", "grunt-ghost"):  # the engine with the rough mouth nearly closed: a broad vowel at 450 Hz, hard drive,
            P, M, sub = engine(vowel=450.0, res=0.16, drive=20.0, top=3770.0, noise=0.55, detune=0.4, voices=4, avol=0.68, rough=True,
                               **({"att": 0.02, "body_att": 0.045} if name == "grunt" else {}))
            P.update({"a_level_ring12": 0.445, "a_osc3_pitch": -0.15, "a_fm_switch": 1, "a_fm_depth": 0.28, "a_lowcut": st(143), "a_noisecol": -0.11})
            v = VOWEL[True]; P.update(shlfo(6, 2.5)); M += [(v, "lfo1", 4.0), (v, "lfo6", 3.0), ("a_ws_drive", "lfo6", 4.0), (v, "random", 2.0)]
            if name == "grunt-ghost": P.update(envlfo(1, a=0.06, d=0.25, s=0.7, r=0.03))
            else:
                P.update({"a_osc1_retrigger": 0, "a_osc2_retrigger": 0, "a_osc3_retrigger": 0})
                P.update(envlfo(1, a=0.03, h=0.05, d=0.15, s=0.8, r=0.03)); P.update(envlfo(2, a=0.02, h=0.1, d=0.2, s=0.5, r=0.03)); P.update(shlfo(5, 45.0))
                M += [("a_ws_drive", "lfo2", 5.0), ("a_ws_drive", "lfo5", 6.0), (v, "lfo5", 3.0), ("a_vca_level", "lfo5", -3.0)]
        elif name == "snarl":
            P, M, sub = engine(vowel=480.0, res=0.13, drive=15.5, top=2420.0, noise=0.1, detune=0.25, voices=5, avol=0.68, rough=True,
                               att=0.012, body_att=0.045)
            P.update({"a_level_ring12": 0.273, "a_osc3_pitch": 0.335, "a_lowcut": st(200), "a_noisecol": -0.185})
            P.update({"a_osc1_retrigger": 0, "a_osc2_retrigger": 0, "a_osc3_retrigger": 0}); P.update(envs(2, 0.0, 0.1, 0.0, 0.05))
            v = VOWEL[True]; P.update(envlfo(1, a=0.15, d=0.3, s=0.55, r=0.03)); P.update(envlfo(2, a=0.03, s=1.0, r=0.03)); P.update(shlfo(6, 7.0))
            P.update(envlfo(3, delay=0.05, a=0.004, d=0.03, s=0.0))
            P.update(envlfo(5, delay=0.35, a=0.08, d=0.15, s=0.0)); P.update(envlfo(4, delay=0.55, a=0.005, d=0.05, s=0.0))
            M += [(v, "lfo1", 5.0), (v, "lfo2", 10.0), ("a_filter1_cutoff", "filtereg", 8.0), ("a_level_noise", "lfo1", 0.3), ("a_level_ring12", "lfo1", 0.3), ("a_filter2_resonance", "filtereg", 0.35),
                  ("a_ws_drive", "lfo3", 12.0), ("a_vca_level", "lfo3", -6.0), ("a_level_noise", "lfo3", 0.3),
                  (v, "lfo6", 6.0), ("a_ws_drive", "lfo6", 10.0), ("a_level_noise", "lfo6", 0.25), ("a_level_ring12", "lfo6", 0.3), ("a_vca_level", "lfo6", 3.0),
                  (v, "lfo5", 5.0), ("a_ws_drive", "lfo5", 6.0), ("a_ws_drive", "lfo4", 12.0), (v, "velocity", 4.0), (v, "random", 1.5)]
        elif name == "honk":  # nasal "nyak": a band-pass vowel at 550 Hz over the body's lower, broader one; one closed-to-open move
            # (100 ms open, 200 ms back) raises the vowel 9 semitones and the grit with it; coarse source; short tail; each note starts
            # its vowel up to 4 semitones higher or lower and opens further or less (random per note)
            P, M, sub = engine(vowel=550.0, res=0.55, f1type="bp12", noise=0.45, drive=12.0, top=2600.0, avol=0.6)
            P.update(envlfo(1, a=0.1, h=0.05, d=0.2, s=0.25, r=0.02)); M += [("a_filter1_cutoff", "lfo1", 9.0), ("a_ws_drive", "lfo1", 8.0)]
            M += [("a_filter1_cutoff", "random", 4.0), ("a_lfo0_magnitude", "random", 0.35)]  # r3: each note starts more closed or open
        elif name == "scoop":  # the whole instrument glides up a fourth into the note in 110 ms (both scenes); the vowel opens only
            # once the glide has landed (from 140 ms, over 100 ms); a driven catch as it arrives (drive +14 for about 50 ms), then the plain body
            P, M, sub = engine()
            P.update(envlfo(2, d=0.11, s=0.0)); P.update(envlfo(1, delay=0.14, a=0.1, d=0.15, s=0.3, r=0.03))
            P.update(envlfo(5, delay=0.1, a=0.005, d=0.05, s=0.0))
            M += [("a_pitch", "lfo2", -5.0), ("a_filter1_cutoff", "lfo1", 10.0), ("a_ws_drive", "lfo5", 14.0)]; sub["pitch"] = True
        elif name == "buzz":  # long grinding sustain: five beating saws and a ring modulator before the grit; the grit and the vowel
            # step irregularly about 3 times a second (a sample and hold restarted by the note); a gated finish
            P, M, sub = engine(vowel=800.0, res=0.4, detune=0.3, voices=5, drive=12.0, top=2600.0, rel=0.015, avol=0.68)
            P.update({"a_level_ring12": 0.45, "a_mute_ring12": 0}); P.update(shlfo(6, 3.2))
            M += [("a_ws_drive", "lfo6", 5.0), ("a_filter1_cutoff", "lfo6", 4.0)]
        elif name in ("wah", "wah-short"):  # ka-wah, tamed (r3): a soft consonant, then a broad vowel (resonance 0.45) sweeping up 20
            # semitones from 400 Hz in 70 ms and closing in 150 ms; low-pass, so the low mids stay through the sweep. wah-short: a shallow
            # one (10 semitones, 40 ms up, 80 ms down)
            up, a_, d_ = (20.0, 0.07, 0.15) if name == "wah" else (10.0, 0.04, 0.08)
            P, M, sub = engine(vowel=400.0, res=0.45, drive=14.0, top=3000.0, att=0.008, avol=0.54)
            sub["a"] = 0.045; P.update({"a_filter1_envmod": 10.0}); P.update(envs(2, 0.0, 0.015, 0.0, 0.02))
            P.update(envlfo(1, delay=0.015, a=a_, d=d_, s=0.15, r=0.03)); M.append(("a_filter1_cutoff", "lfo1", up))
        elif name == "wah-fx":  # the loud wah, an effect: a bright consonant, the vowel from 300 Hz up three octaves in 60 ms
            # and closed in 140 ms, heavy grit; loud and laser-like on purpose
            P, M, sub = engine(vowel=300.0, res=0.75, drive=16.0, top=3500.0, att=0.002, avol=0.58)
            sub["a"] = 0.045; P.update({"a_filter1_envmod": 30.0}); P.update(envs(2, 0.0, 0.015, 0.0, 0.02))
            P.update(envlfo(1, delay=0.02, a=0.06, d=0.14, s=0.08, r=0.03)); M.append(("a_filter1_cutoff", "lfo1", 36.0))
        elif name == "tear":  # scratchy, tearing (r3): the rough mouth runs on under the interruptions; the fast changes go to its
            # driven, noisy top (drive, noise and the top filter stepping at random about 14 times a second, restarted by each note; the
            # vowel only a little); three unequal catches, the first two almost together (70 and 85 ms: dips of 16 and 9 dB), the third
            # at 190 ms; scratches above the vowel (the top filter and noise thrown open for 25 to 40 ms) at 70 and 190 ms
            P, M, sub = engine(vowel=650.0, res=0.15, drive=16.0, top=3500.0, noise=0.45, detune=0.32, voices=4, avol=0.68, rough=True)
            v = VOWEL[True]; P.update(shlfo(6, 14.0))
            P.update(envlfo(5, delay=0.07, d=0.035, s=0.0)); P.update(envlfo(4, delay=0.085, d=0.025, s=0.0)); P.update(envlfo(3, delay=0.19, d=0.04, s=0.0))
            M += [("a_ws_drive", "lfo6", 8.0), ("a_level_noise", "lfo6", 0.3), ("a_filter1_cutoff", "lfo6", 10.0), (v, "lfo6", 3.0),
                  ("a_vca_level", "lfo5", -16.0), ("a_vca_level", "lfo4", -9.0), ("a_vca_level", "lfo3", -12.0),
                  ("a_filter1_cutoff", "lfo5", 24.0), ("a_level_noise", "lfo5", 0.4), ("a_filter1_cutoff", "lfo3", 20.0), ("a_level_noise", "lfo3", 0.35)]
        elif name in ("drop", "drop-short", "drop-deep"):  # after the note ends the pitch falls (an octave in 280 ms; a fourth in 150 ms;
            # two octaves in 450 ms), both scenes; the gritty upper edge closes on its own, before the low pitch ends
            dst, dt = {"drop": (12.0, 0.28), "drop-short": (5.0, 0.15), "drop-deep": (24.0, 0.45)}[name]
            P, M, sub = engine(rel=dt * 0.6, body_rel=dt)
            dp, dm = release_drop(-dst, dt); P.update(dp); M += dm; sub["pitch"] = True
        elif name == "drop-hold":  # holds 120 ms, then falls an octave over 300 ms while the note sounds (write it on a beat or more); the
            # grit holds through the fall
            P, M, sub = engine(rel=0.08, body_rel=0.12)
            P.update(envlfo(2, delay=0.12, a=0.3, d=0.01, s=1.0, r="hold")); P.update(envlfo(5, delay=0.12, a=0.3, d=0.01, s=1.0, r=0.05))
            M += [("a_pitch", "lfo2", -12.0), ("a_ws_drive", "lfo5", 6.0)]; sub["pitch"] = True
        elif name == "rubber":  # round, hollow, rubbery: the same body under a soft, gently saturated hollow layer (a square, low-passed
            # at 420 Hz, gentle OJD drive); each note leans up from 2 semitones below in 120 ms and sags 2 after it ends; r3: on long
            # notes the hollow layer's colour drifts a little (random steps about twice a second, 2 semitones)
            P, M, sub = engine(vowel=420.0, res=0.25, drive=10.0, ws="ojd", noise=0.0, detune=0.12, top=2500.0, att=0.02, rel=0.1, avol=0.7)
            P.update(osc(1, -1.0, 1.0, voices=1)); P.update(osc(2, on=False, level=0.0)); P.update(osc(3, on=False, level=0.0))
            P.update(envlfo(1, d=0.12, s=0.0)); dp, dm = release_drop(-2.0, 0.15); P.update(dp); P.update(shlfo(6, 2.0))
            M += [("a_pitch", "lfo1", -2.0), ("a_filter1_cutoff", "lfo6", 2.0)] + dm; sub["pitch"] = True
        elif name == "bend":  # the explosive rubber bend: the rubber note deformed, not replaced (its hollow layer and body stay). r4
            P, M, sub = engine(vowel=420.0, res=0.3, drive=10.0, ws="ojd", noise=0.05, detune=0.12, top=2500.0, att=0.02, rel=0.1, avol=0.68)
            P.update(osc(1, -1.0, 1.0, voices=1)); P.update(osc(2, 0.0, 0.3, octave=1)); P.update(osc(3, on=False, level=0.0))
            P.update(envlfo(1, a=0.06, h=0.015, d=0.07, s=0.0, r=0.1)); P.update(envlfo(2, delay=0.05, a=0.03, h=0.05, d=0.15, s=0.0, r=0.1))
            P.update(envlfo(3, a=0.05, d=0.35, s=0.0, r=0.1)); P.update(envlfo(4, delay=0.04, a=0.008, d=0.05, s=0.0))
            P.update(envlfo(5, delay=0.13, a=0.004, d=0.035, s=0.0)); P.update(envlfo(6, delay=0.24, a=0.003, d=0.02, s=0.0))
            M += [("a_pitch", "lfo1", 7.0), ("a_pitch", "lfo2", 5.0), ("a_filter1_cutoff", "lfo3", 14.0),
                  ("a_ws_drive", "lfo4", 16.0), ("a_level_noise", "lfo4", 0.4),
                  ("a_ws_drive", "lfo5", 10.0), ("a_level_noise", "lfo5", 0.25), ("a_vca_level", "lfo5", -7.0),
                  ("a_ws_drive", "lfo6", 13.0), ("a_level_noise", "lfo6", 0.3)]; sub["pitch"] = True
        return P, M, sub
    P = {"a_fb_config": CONFIG["serial1"], "a_osc1_retrigger": 1, "a_osc2_retrigger": 1, "a_osc3_retrigger": 1}
    P.update(osc(2, on=False, level=0.0)); P.update(osc(3, on=False, level=0.0)); P.update({"a_filter1_type": 0, "a_filter2_type": 0, "a_ws_type": 0, "a_volume": 0.8})
    if name == "beep":  # a pure sine, 2 ms in, 30 ms out: the clean interruption tone
        P.update(envs(1, 0.002, 1.0, 1.0, 0.03))
    elif name == "beep-ring":  # the beep with a slightly ringing release (250 ms)
        P.update(envs(1, 0.002, 1.0, 1.0, 0.25))
    elif name == "beep-ring-short":
        # attack and a 100 ms ring
        P.update(envs(1, 0.005, 1.0, 1.0, 0.1))
    elif name == "beep-pulse":  # the beep with a quiet narrow pulse an octave up under it (definition in a dense mix); dry cutoff
        P.update(osc(2, -1.0, 0.35, octave=1)); P.update({"a_osc2_param1": 0.15, "a_filter2_type": FILTER["lp12"], "a_filter2_cutoff": st(6000)})
        P.update(envs(1, 0.002, 1.0, 1.0, 0.02))
    elif name == "blip":  # a sine that falls an octave into the note in 25 ms and dies in 70 ms: a tiny digital blip
        P.update(envs(1, 0.0, 0.07, 0.0, 0.02)); P.update(envlfo(1, d=0.025, s=0.0)); M.append(("a_pitch", "lfo1", 12.0))
    elif name == "blip-hard":  # harder, more brittle: a hollow square click for the first 8 ms over the sine, 3 semitones of pitch
        # travel in 12 ms, gone in 40 ms (close retriggers)
        P.update(osc(2, -1.0, 0.0)); P.update({"a_filter2_type": FILTER["lp12"], "a_filter2_cutoff": st(7000)})
        P.update(envs(1, 0.0, 0.04, 0.0, 0.01)); P.update(envlfo(1, d=0.012, s=0.0)); P.update(envlfo(2, d=0.008, s=0.0))
        M += [("a_pitch", "lfo1", 3.0), ("a_level_o2", "lfo2", 0.7)]
    elif name == "squeak":  # a sine that rises 5 semitones into the note in 60 ms and fades to a third in 120 ms: a squeak
        P.update(envs(1, 0.0, 0.12, 0.3, 0.03)); P.update(envlfo(1, d=0.06, s=0.0)); M.append(("a_pitch", "lfo1", -5.0))
    elif name == "squeak-reed":  # pinched: up 4 semitones in 25 ms, overshoots a third of a semitone and settles, cut off in 5 ms;
        # a faint reedy edge (a narrow pulse, low-passed at 3 kHz, 18 dB down)
        P.update(osc(2, -1.0, 0.3)); P.update({"a_osc2_param1": 0.1, "a_filter2_type": FILTER["lp12"], "a_filter2_cutoff": st(3000)})
        P.update(envs(1, 0.0, 0.15, 0.6, 0.005)); P.update(envlfo(1, d=0.025, s=0.0)); P.update(envlfo(2, a=0.02, d=0.05, s=0.0))
        M += [("a_pitch", "lfo1", -4.0), ("a_pitch", "lfo2", 0.35)]
    elif name == "arcade":  # brighter, edged: a narrow pulse with the sine, and a tiny whistle (a sine two octaves up, quiet); it
        # flicks up 2 semitones in 15 ms; short
        P.update(osc(2, -1.0, 0.55)); P.update(osc(3, 0.0, 0.35, octave=2)); P.update({"a_osc2_param1": 0.12, "a_filter2_type": FILTER["lp12"], "a_filter2_cutoff": st(8000)})
        P.update(envs(1, 0.0, 0.09, 0.45, 0.02)); P.update(envlfo(1, d=0.015, s=0.0)); M.append(("a_pitch", "lfo1", -2.0))
    else:
        raise KeyError(f"wfpatch4: no patch {name}")
    return P, M, None


BASS = ("grunt", "snarl", "scoop", "buzz", "honk", "rubber", "drop", "wah", "tear", "bend", "drop-short", "drop-deep", "drop-hold",
        "wah-short", "wah-fx", "grunt-ghost")
HIGH = ("beep", "blip", "squeak", "beep-pulse", "beep-ring", "blip-hard", "squeak-reed", "arcade", "beep-ring-short")
FAMILY = BASS + HIGH
SINE_A = HIGH  # scene A's oscillator 1 is a sine
SINE_OSC3 = ("arcade",)  # and oscillator 3 (the whistle)


def family_xml(name):
    P, M, sub = _fam(name); head, xml, tail = _base()
    if name in SINE_A:
        for t in _sine_osc():  # Init Sine's oscillator 1 into scene A (and into oscillator 3 for the whistle)
            for o in ("1",) + (("3",) if name in SINE_OSC3 else ()):
                nm = re.match(r"<a_osc1_(\w+)", t).group(1); tg = f"a_osc{o}_{nm}"
                xml, n = re.subn(rf'<{tg} [^>]*?/>', lambda m: f"<{tg}" + t[len(f"<a_osc1_{nm}"):], xml)
                if n != 1: raise KeyError(f"wfpatch4: no {tg}")
        P = {k: v for k, v in P.items() if not (k.startswith("a_osc1_") or (name in SINE_OSC3 and k.startswith("a_osc3_") and k != "a_osc3_octave"))}
    for k, v in P.items(): xml = setp(xml, k, v)
    for t, s, dpt in M: xml = addmod(xml, t, s, dpt)
    if sub:
        xml = add_sub(xml, 0, sub["vol"])
        for k, v in envs(1, sub["a"], sub["d"], sub["s"], sub["r"]).items(): xml = setp(xml, "b" + k[1:], v)
        for k, v in (sub.get("B") or {}).items(): xml = setp(xml, k, v)
        if sub["pitch"]:  # the same pitch envelopes on scene B's LFOs, routed to scene B's pitch
            for k, v in P.items():
                if k.startswith("a_lfo"): xml = setp(xml, "b" + k[1:], v)
            for t, s, dpt in M:
                if t == "a_pitch": xml = addmod(xml, "b_pitch", s, dpt)
    return head, xml, tail
