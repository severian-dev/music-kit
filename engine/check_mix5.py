"""Checks a mix5 file (SPEC-MIX.md plus SPEC-FX.md): everything check_mix.py checks, and insert fx chains, automation (rides and
LFOs on fx parameters), groups, sidechains, edits, throws, fx_set, the new bus kinds and the new master fields. Plain Python (3.8 or
later, standard library only, with check_mix.py beside it); it reads files and plays or renders nothing, so it runs in a writer's
sandbox. It is also the schema mix5.py renders from: every limit and default below is the one the renderer uses.
usage:  python3 check_mix5.py <mix.json> [<theme.json>] [--json] [--linear]
        python3 check_mix5.py --schema        (the fx parameter tables, as markdown)
  --linear: a piece played once (no loops): rides needn't end where they start; only a section's master gain_db and edits apply
exit 0: ok (warnings may be printed); exit 1: errors, one per line."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import check_mix as C4

num = C4.num
NOTE_RE = re.compile(r"^(\d{1,2})/(1|2|4|8|16|32|64)(d|t)?$")
MAX_BUSES = 8; MAX_FX = 12; MAX_GROUPS = 12; MAX_EQ_FX = 8; TARGET = (-20.0, -7.0)


def N(lo, hi, d, auto=False, log=False, unit=""):
    return {"k": "num", "lo": lo, "hi": hi, "d": d, "auto": auto, "log": log, "unit": unit}


def E(vals, d): return {"k": "enum", "vals": vals, "d": d}
def B(d): return {"k": "bool", "d": d}
def S(d, pat=None, what=""): return {"k": "str", "d": d, "pat": pat, "what": what}
def L(kind, d, what=""): return {"k": kind, "d": d, "what": what}


MIXP = lambda d: N(0, 1, d, auto=True)
CHARS = ["soft", "hard", "tape", "tube", "transistor", "fold"]
REVERB_KINDS = ["freeverb", "plate", "hall", "room", "chamber", "spring", "convolution"]
REVERB = {"kind": E(REVERB_KINDS, "plate"), "decay_s": N(0.1, 12, None, unit="s"), "predelay_ms": N(0, 250, None, unit="ms"),
          "size": N(0, 1, 0.5), "damping": N(0, 1, None), "width": N(0, 1, 1.0), "hp_hz": N(20, 2000, 150, log=True, unit="Hz"),
          "lp_hz": N(1000, 20000, 12000, log=True, unit="Hz"), "early_db": N(-40, 0, None, unit="dB"), "room": N(0, 1, 0.2),
          "ir": S(None, r"^[A-Za-z0-9_.-]+\.(wav|flac)$", "an IR file name in irs/")}
DELAY = {"mode": E(["simple", "pingpong", "filtered"], "simple"), "beats": N(0.0625, 4, 0.75, unit="beats"),
         "feedback": N(0, 0.95, 0.25), "hp_hz": N(20, 20000, 300, log=True, unit="Hz"), "lp_hz": N(20, 20000, 6000, log=True, unit="Hz"),
         "spread": N(0, 1, 1.0)}
# kind defaults for the generated reverbs (decay_s, predelay_ms, damping, early_db)
REVERB_DEFAULTS = {"plate": (1.8, 10, 0.3, -40), "hall": (2.8, 30, 0.45, -14), "room": (0.6, 4, 0.5, -8), "chamber": (1.3, 14, 0.4, -12),
                   "spring": (2.2, 0, 0.35, -40), "convolution": (None, 0, None, None), "freeverb": (None, 0, 0.0, None)}

FX = {
    "saturate": ({"character": E(CHARS, "soft"), "drive_db": N(-12, 36, 6, True, unit="dB"), "asym": N(0, 1, 0, True),
                  "clean_below_hz": N(0, 500, 0, unit="Hz"), "tone_hz": N(1000, 20000, 20000, log=True, unit="Hz"),
                  "output_db": N(-24, 12, 0, True, unit="dB"), "auto_gain": B(True), "oversample": E([1, 2, 4], 2), "mix": MIXP(1.0)},
                 "drive into a curve: tape (warm, soft top), tube (soft, even harmonics), transistor (harder knee), soft (tanh), hard "
                 "(flat clip), fold (folds back over itself: buzzy, synthetic). drive_db 0 puts the part's loudest peaks at the curve's knee"),
    "bitcrush": ({"bits": N(1, 24, 8, True), "downsample": N(1, 64, 1, True), "mix": MIXP(1.0)},
                 "fewer bits (grain, hiss) and sample-and-hold down-sampling (aliased, metallic edge)"),
    "filter": ({"mode": E(["lowpass", "highpass", "bandpass", "notch"], "lowpass"), "hz": N(20, 20000, 1000, True, True, "Hz"),
                "resonance": N(0, 1, 0.2, True), "slope": E([12, 24], 12), "drive_db": N(0, 24, 0, True, unit="dB"),
                "character": E(["clean", "ladder"], "clean"), "mix": MIXP(1.0)},
               "resonant filter for sweeps, wah and growl; automate hz. ladder: a Moog-style ladder (thicker, loses bass as resonance rises)"),
    "chorus": ({"rate_hz": N(0.02, 10, 0.8, unit="Hz"), "sync": S(None, "note", "a note value such as 1/1 (overrides rate_hz)"),
                "depth_ms": N(0, 20, 3, unit="ms"), "delay_ms": N(1, 40, 12, unit="ms"), "voices": E([1, 2, 3, 4], 2),
                "feedback": N(-0.9, 0.9, 0), "mix": MIXP(0.5)}, "modulated copies: thickness and stereo motion"),
    "ensemble": ({"voices": E([2, 3, 4, 5, 6, 7, 8], 4), "rate_hz": N(0.05, 3, 0.6, unit="Hz"), "vibrato_hz": N(0, 10, 6, unit="Hz"),
                  "depth_ms": N(0, 15, 4, unit="ms"), "spread": N(0, 1, 1.0), "mix": MIXP(0.6)},
                 "many slowly drifting copies spread across the stereo field: one line becomes a section"),
    "flanger": ({"rate_hz": N(0.02, 10, 0.25, unit="Hz"), "sync": S(None, "note", "a note value such as 2/1 (overrides rate_hz)"),
                 "delay_ms": N(0.1, 10, 1.5, unit="ms"), "depth_ms": N(0, 8, 1.2, unit="ms"), "feedback": N(-0.95, 0.95, 0.6),
                 "mix": MIXP(0.5)}, "short swept comb: jet, scratch, metallic sweep"),
    "phaser": ({"rate_hz": N(0.02, 10, 0.5, unit="Hz"), "depth": N(0, 1, 0.5), "centre_hz": N(100, 8000, 1300, log=True, unit="Hz"),
                "feedback": N(-0.95, 0.95, 0.3), "mix": MIXP(0.5)}, "swept notches: swirl"),
    "transient": ({"attack_db": N(-24, 24, 0, True, unit="dB"), "sustain_db": N(-24, 24, 0, True, unit="dB"),
                   "attack_ms": N(1, 50, 10, unit="ms"), "release_ms": N(20, 1000, 150, unit="ms"), "mix": MIXP(1.0)},
                  "level-independent attack and sustain shaping: more snap, or less ring"),
    "compress": ({"threshold_db": N(-60, 0, -18, True, unit="dB"), "ratio": N(1, 30, 4), "attack_ms": N(0.05, 300, 10, unit="ms"),
                  "release_ms": N(5, 3000, 120, unit="ms"), "knee_db": N(0, 24, 6, unit="dB"), "detect": E(["peak", "rms"], "peak"),
                  "lookahead_ms": N(0, 10, 0, unit="ms"), "sc_hp_hz": N(0, 1000, 0, unit="Hz"), "makeup_db": N(-12, 24, 0, True, unit="dB"),
                  "mix": MIXP(1.0)}, "compressor with knee, RMS or peak, look-ahead and sidechain highpass; mix below 1 is parallel compression"),
    "multiband": ({"xover": L("xover", [150, 2500], "1 or 2 crossover frequencies, rising, 40 to 12000 Hz"),
                   "bands": L("mbands", None, "one object per band (low to high), fields below"), "mix": MIXP(1.0)},
                  "a compressor per band, each with its own threshold, ratio, timing, gain and optional upward compression"),
    "ott": ({"xover": L("xover", [88, 2500], "1 or 2 crossover frequencies"), "time": N(0.1, 10, 1), "upward": N(0, 1, 1),
             "downward": N(0, 1, 1), "low_db": N(-12, 12, 0, unit="dB"), "mid_db": N(-12, 12, 0, unit="dB"),
             "high_db": N(-12, 12, 0, unit="dB"), "output_db": N(-24, 12, 0, unit="dB"), "mix": MIXP(0.5)},
            "upward plus downward compression in 3 bands toward each band's own level: dense, loud, gritty detail; mix is the depth"),
    "exciter": ({"hz": N(800, 16000, 3000, log=True, unit="Hz"), "drive_db": N(0, 36, 12, unit="dB"),
                 "amount_db": N(-40, 6, -12, True, unit="dB"), "character": E(CHARS, "tube"), "mix": MIXP(1.0)},
                "adds harmonics made from the part's top only: brightness and edge without EQ boost"),
    "width": ({"xover": L("xover0", [150], "0 to 2 crossover frequencies"), "widths": L("widths", [0.0, 1.0], "one width per band, 0 to 3"),
               "mix": MIXP(1.0)}, "mid/side width per band: mono lows, wide tops"),
    "stereoize": ({"amount": N(0, 1, 0.5, True), "ms": N(1, 40, 12, unit="ms"), "below_hz": N(0, 1000, 150, unit="Hz"), "mix": MIXP(1.0)},
                  "makes a mono part wide (complementary comb on the sides; the mono sum is unchanged)"),
    "pan": ({"pan": N(-1, 1, 0, True)}, "balance pan; automate it for auto-pan"),
    "gain": ({"db": N(-60, 24, 0, True, unit="dB")}, "level; automate it for swells, drive builds into a later fx, or volume gates"),
    "gate": ({"threshold_db": N(-90, 0, -40, unit="dB"), "range_db": N(-90, 0, -60, unit="dB"), "attack_ms": N(0.05, 50, 0.5, unit="ms"),
              "hold_ms": N(0, 1000, 20, unit="ms"), "release_ms": N(1, 2000, 80, unit="ms"), "sc_hp_hz": N(0, 2000, 0, unit="Hz"),
              "mix": MIXP(1.0)}, "noise gate: cuts tails and bleed below a level"),
    "trancegate": ({"pattern": S("x.x.x.x.x.x.x.x.", "pattern", "x on, . off, 1 to 9 a level (9 = full), up to 64 steps"),
                    "step": E(["1/4", "1/8", "1/16", "1/32", "1/8t", "1/16t"], "1/16"), "depth_db": N(-80, 0, -30, True, unit="dB"),
                    "length": N(0.05, 1, 0.6), "attack_ms": N(0.1, 50, 2, unit="ms"), "release_ms": N(1, 500, 25, unit="ms"),
                    "mix": MIXP(1.0)}, "rhythmic volume pattern locked to the bar: chops, pulses, offbeat breaths"),
    "ringmod": ({"hz": N(1, 5000, 80, True, True, "Hz"), "mix": MIXP(0.3)}, "multiplies by a sine: metallic, clangy, robotic"),
    "eq": ({"bands": L("eqbands", None, "EQ bands as in SPEC-MIX.md, at most 8")}, "the SPEC-MIX.md EQ at any point of a chain"),
    "clip": ({"ceiling_db": N(-24, 0, -1, unit="dB"), "softness": N(0, 1, 0.3), "drive_db": N(-12, 24, 0, True, unit="dB"),
              "oversample": E([1, 2, 4], 4), "mix": MIXP(1.0)}, "clipper at an absolute level (mix dBFS): shaves peaks so more level fits"),
    "reverb": ({**REVERB, "mix": MIXP(0.2)}, "a reverb inside the chain (the same reverbs as the buses); mix is wet against dry"),
    "delay": ({**DELAY, "mix": MIXP(0.2)}, "a tempo delay inside the chain (the same delays as the buses)"),
    "formant": ({"vowel": N(0, 4, 0, True), "shift_semis": N(-12, 12, 0, True, unit="semitones"), "resonance": N(0, 1, 0.5, True),
                 "drive_db": N(0, 36, 0, True, unit="dB"), "mix": MIXP(1.0)},
                "a vowel filter: three resonances on a voice's formants. vowel 0 a, 1 e, 2 i, 3 o, 4 u, blends between (2.5 is between i "
                "and o); automate it or put an LFO on it and a bass talks. shift_semis moves the formants (higher: smaller mouth)"),
    "comb": ({"hz": N(20, 5000, 220, True, True, "Hz"), "feedback": N(-0.98, 0.98, 0.7), "tone_hz": N(1000, 20000, 20000, log=True, unit="Hz"),
              "mix": MIXP(0.5)}, "a tuned comb: rings at hz and its harmonics (metallic, pitched, robotic); feedback sets the ring, negative "
              "for a hollower, odd-harmonic ring; automate hz for a sweep"),
    "pitch": ({"semis": N(-24, 24, 0, unit="semitones"), "mix": MIXP(1.0)},
              "pitch shift with the timing kept (Rubber Band): mix 0.5 at -12 adds an octave under; a resampled, re-pitched copy"),
}
COMMON = {"bypass", "id", "notes", "type"}
MBAND = {"threshold_db": N(-60, 0, -18, unit="dB"), "ratio": N(1, 30, 2), "attack_ms": N(0.05, 300, 10, unit="ms"),
         "release_ms": N(5, 3000, 150, unit="ms"), "knee_db": N(0, 24, 6, unit="dB"), "gain_db": N(-24, 24, 0, unit="dB"),
         "up_threshold_db": N(-80, 0, None, unit="dB"), "up_ratio": N(1, 10, 1), "max_up_db": N(0, 30, 12, unit="dB")}
LFO_SHAPES = ["sine", "triangle", "saw", "ramp", "square", "random"]
SIDECHAIN = {"from": None, "to": None, "depth_db": N(0, 40, 6, unit="dB"), "attack_ms": N(0.1, 100, 1, unit="ms"),
             "hold_ms": N(0, 1000, 30, unit="ms"), "release_ms": N(5, 3000, 150, unit="ms"),
             "curve": E(["linear", "fast", "late", "smooth"], "smooth"), "threshold_db": N(-80, 0, None, unit="dB"),
             "band": None, "key_band": None, "notes": None}
SLICES = ["1/4", "1/8", "1/16", "1/32", "1/64", "1/8t", "1/16t"]
# scrub motions: one cycle's speed curve, [position in the cycle 0..1, speed] (1 = normal, negative = backwards, 0 = held still)
SCRUB_MOTIONS = {"baby": [[0, 1.6], [0.45, 1.6], [0.55, -1.6], [1, -1.6]],
                 "chirp": [[0, 2.4], [0.4, 2.4], [0.5, 0], [1, 0]],
                 "snarl": [[0, 1.5], [0.25, -1.5], [0.5, 1.5], [0.75, -1.5], [1, 1.5]],
                 "forward": [[0, 0], [0.3, 1], [1, 1]],
                 "back": [[0, -1], [1, -1]],
                 "rewind": [[0, -3], [1, -3]],
                 "stop": [[0, 1], [1, 0]],
                 "drag": [[0, 0.5], [1, 0.5]]}
EDITS = {
    "stutter": {"slice": E(SLICES, "1/16"), "source_bar": N(1, 10000, None), "decay_db": N(-24, 0, 0, unit="dB"),
                "pitch_semis": N(-12, 12, 0), "gate": N(0.1, 1, 1)},
    "tapestop": {"curve": E(["linear", "exp"], "exp")},
    "tapestart": {"curve": E(["linear", "exp"], "exp")},
    "reverse": {"gain_db": N(-24, 12, 0, unit="dB"), "reverb": B(True), "decay_s": N(0.3, 8, 2.5, unit="s")},
    "chop": {"pattern": S("x.x.x.x.x.x.x.x.", "pattern", ""), "step": E(SLICES, "1/16"), "depth_db": N(-90, 0, -90, unit="dB"),
             "smooth_ms": N(0.5, 30, 3, unit="ms")},
    "cut": {"depth_db": N(-90, 0, -90, unit="dB"), "fade_ms": N(0.5, 200, 3, unit="ms")},
    "scrub": {"motion": E(list(SCRUB_MOTIONS), "baby"), "speed": L("speedpts", None, "your own cycle: [[0..1, speed], ...], speed -4 to 4"),
              "repeats": N(1, 64, 1), "mode": E(["follow", "hold"], "follow"), "source_beats": N(-16, 16, 0, unit="beats"),
              "grain_ms": N(10, 120, 40, unit="ms"), "fader": S(None, "pattern", "x on, . off: a fader cut pattern"),
              "step": E(["1/4", "1/8", "1/16", "1/32", "1/64", "1/8t", "1/16t"], "1/32"), "gain_db": N(-24, 12, 0, unit="dB")},
}
SPLIT_BAND = {"fx", "gain_db", "width", "mute", "duck", "notes"}
BAND_DUCK = {"from", "depth_db", "attack_ms", "hold_ms", "release_ms", "curve", "threshold_db", "key_band", "notes"}
# the kick duck baked into the stems (render_theme3.DUCK_LIMITS; SPEC-PATCHES.md "Kick duck"), which stem_duck replaces
DUCK_FIELDS = {"depth_db": (3, 60), "upper_db": (0, 60), "attack_ms": (1, 100), "hold_ms": (0, 500), "release_ms": (10, 1000), "gentle_db": (0, 60)}
EDIT_COMMON = {"type", "target", "bar", "beats", "notes"}
GROUP_FIELDS = {"members", "eq", "comp", "fx", "split", "gain_db", "pan", "width", "sends", "mute", "notes"}
PART_FIELDS = C4.PART_FIELDS | {"fx", "split"}
MASTER_FIELDS = C4.MASTER_FIELDS | {"fx", "lufs_after_limiter"}
LIMITER_FIELDS = {"ceiling_db", "release_ms", "true_peak", "lookahead_ms", "oversample", "notes"}
SECTION_FIELDS = {"parts", "rides", "master", "notes", "groups", "sidechains", "edits", "throws", "fx_set", "stem_duck"}
TOP_FIELDS = {"version", "master", "buses", "parts", "sections", "notes", "groups", "sidechains", "stem_duck"}
BUS_FIELDS = {"reverb": {"type", "return_db", "eq", "fx", "notes"} | set(REVERB),
              "delay": {"type", "return_db", "eq", "fx", "notes"} | set(DELAY)}


def note_beats(s):
    """a note value as beats (quarter notes): 1/4 -> 1, 1/16 -> 0.25, 1/8d -> 0.75, 1/8t -> 1/3, 2/1 -> 8; None if malformed"""
    m = NOTE_RE.match(s) if isinstance(s, str) else None
    if not m: return None
    b = 4.0 * int(m.group(1)) / int(m.group(2))
    return b * 1.5 if m.group(3) == "d" else b * 2 / 3 if m.group(3) == "t" else b


def pattern_ok(s):
    return isinstance(s, str) and 1 <= len(s) <= 64 and all(c in "xX.0123456789" for c in s)


class Checker5(C4.Checker):
    def __init__(self, theme=None):
        super().__init__(theme); self.groups = set(); self.buses = {"reverb"}; self.ids = set(); self.band_ducks = []

    # ---------- values ----------
    def ride_pts(self, where, pts, lim, nb):
        if not isinstance(pts, list) or len(pts) < 2 or not all(isinstance(p, list) and len(p) == 2 and num(p[0]) and num(p[1]) for p in pts):
            self.err(where, "a ride wants at least two [bar, value] points"); return
        bars = [p[0] for p in pts]
        if bars != sorted(bars): self.err(where, "bars must not go backwards")
        if bars[0] < 1: self.err(where, f"bar {bars[0]} (bar 1 is the first)")
        if nb is not None and bars[-1] > nb + 1: self.err(where, f"bar {bars[-1]} past the section's end ({nb} bars)")
        for b, v in pts:
            if not lim[0] <= v <= lim[1]: self.err(f"{where}[bar {b}]", f"{v} outside {lim[0]} to {lim[1]}")

    def value(self, where, spec, v, nb):
        k = spec["k"]
        if k == "num":
            lim = (spec["lo"], spec["hi"])
            if num(v): self.rng(where, v, lim); return
            if isinstance(v, dict) and spec.get("auto"):
                if set(v) == {"ride"}: self.ride_pts(where + ".ride", v["ride"], lim, nb); return
                if set(v) == {"lfo"}:
                    lf = v["lfo"]
                    if not self.fields(where + ".lfo", lf, {"rate", "shape", "min", "max", "phase", "notes"}): return
                    r = lf.get("rate", "1/4")
                    if not ((num(r) and 0.0625 <= r <= 64) or note_beats(r)): self.err(where + ".lfo.rate", f"{r!r}: a note value (1/4, 1/8d, 2/1) or beats 0.0625 to 64")
                    if lf.get("shape", "sine") not in LFO_SHAPES: self.err(where + ".lfo.shape", f"one of {', '.join(LFO_SHAPES)}")
                    for e in ("min", "max"):
                        if e not in lf: self.err(where + ".lfo", f"{e} missing"); continue
                        x = lf[e]
                        if num(x): self.rng(f"{where}.lfo.{e}", x, lim)
                        elif isinstance(x, dict) and set(x) == {"ride"}: self.ride_pts(f"{where}.lfo.{e}.ride", x["ride"], lim, nb)
                        else: self.err(f"{where}.lfo.{e}", "a number or {\"ride\": [...]}")
                    if "phase" in lf: self.rng(where + ".lfo.phase", lf["phase"], (0.0, 1.0))
                    return
                self.err(where, "a number, {\"ride\": [[bar, value], ...]} or {\"lfo\": {...}}"); return
            if isinstance(v, dict): self.err(where, "can't be automated (a plain number)"); return
            self.err(where, f"{v!r} is not a number")
        elif k == "enum":
            if v not in spec["vals"]: self.err(where, f"{v!r} (one of {', '.join(str(x) for x in spec['vals'])})")
        elif k == "bool":
            if not isinstance(v, bool): self.err(where, "true or false")
        elif k == "str":
            if spec["pat"] == "note":
                if not note_beats(v): self.err(where, f"{v!r}: a note value such as 1/4, 1/8d, 1/16t, 2/1")
            elif spec["pat"] == "pattern":
                if not pattern_ok(v): self.err(where, "a pattern of x . and 1 to 9, 1 to 64 steps")
            elif not isinstance(v, str) or (spec["pat"] and not re.match(spec["pat"], v)): self.err(where, f"{v!r}: {spec['what']}")
        elif k in ("xover", "xover0"):
            n0 = 0 if k == "xover0" else 1
            if not isinstance(v, list) or not n0 <= len(v) <= 2 or not all(num(f) and 40 <= f <= 12000 for f in v) or v != sorted(v) or len(set(v)) != len(v):
                self.err(where, f"{n0} to 2 rising frequencies, 40 to 12000 Hz")
        elif k == "widths":
            if not isinstance(v, list) or not all(num(w) and 0 <= w <= 3 for w in v): self.err(where, "a list of widths, 0 to 3")
        elif k == "eqbands":
            if not isinstance(v, list): self.err(where, "a list of EQ bands")
            elif len(v) > MAX_EQ_FX: self.err(where, f"{len(v)} bands (at most {MAX_EQ_FX})")
            else:
                saved = C4.MAX_BANDS
                try: C4.MAX_BANDS = MAX_EQ_FX; self.eq(where, v)
                finally: C4.MAX_BANDS = saved
        elif k == "speedpts":
            if not isinstance(v, list) or len(v) < 2 or not all(isinstance(q, list) and len(q) == 2 and num(q[0]) and num(q[1]) for q in v):
                self.err(where, "at least two [position 0..1, speed] points"); return
            us = [q[0] for q in v]
            if us != sorted(us) or us[0] != 0 or us[-1] != 1: self.err(where, "positions rising from 0 to 1")
            if not all(-4 <= q[1] <= 4 for q in v): self.err(where, "speeds -4 to 4")
        elif k == "mbands":
            if not isinstance(v, list): self.err(where, "a list of band objects"); return
            for i, b in enumerate(v):
                w = f"{where}[{i}]"
                if not self.fields(w, b, set(MBAND) | {"notes"}): continue
                for p, sp in MBAND.items():
                    if p in b: self.value(f"{w}.{p}", sp, b[p], nb)

    # ---------- fx ----------
    def fx_chain(self, where, chain, nb):
        if not isinstance(chain, list): self.err(where, "fx wants a list of fx objects"); return
        if len(chain) > MAX_FX: self.err(where, f"{len(chain)} fx (at most {MAX_FX})")
        for i, f in enumerate(chain): self.fx_one(f"{where}[{i}]", f, nb)

    def fx_one(self, where, f, nb):
        if not isinstance(f, dict): self.err(where, "wants an object"); return
        t = f.get("type")
        if t not in FX: self.err(where, f"type {t!r} (one of {', '.join(sorted(FX))})"); return
        params = FX[t][0]
        if not self.fields(where, f, set(params) | COMMON): return
        if "bypass" in f and not isinstance(f["bypass"], bool): self.err(where + ".bypass", "true or false")
        if "id" in f:
            if not isinstance(f["id"], str) or not re.match(r"^[A-Za-z0-9_-]{1,32}$", f["id"]): self.err(where + ".id", "letters, digits, - and _ (1 to 32)")
            else: self.ids.add(f["id"])
        for p, sp in params.items():
            if p in f: self.value(f"{where}.{p}", sp, f[p], nb)
        if t == "multiband":
            xo = f.get("xover", params["xover"]["d"]); bands = f.get("bands")
            if bands is None: self.err(where, "bands missing (one object per band)")
            elif isinstance(xo, list) and isinstance(bands, list) and len(bands) != len(xo) + 1: self.err(where + ".bands", f"{len(bands)} bands for {len(xo)} crossovers (want {len(xo) + 1})")
        if t == "width":
            xo = f.get("xover", params["xover"]["d"]); ws = f.get("widths", params["widths"]["d"])
            if isinstance(xo, list) and isinstance(ws, list) and len(ws) != len(xo) + 1: self.err(where + ".widths", f"{len(ws)} widths for {len(xo)} crossovers (want {len(xo) + 1})")
        if t == "eq" and "bands" not in f: self.err(where, "bands missing")
        if t == "filter" and f.get("character") == "ladder" and f.get("mode") == "notch": self.err(where + ".mode", "the ladder has lowpass, highpass and bandpass (notch is clean only)")
        if t == "reverb":
            self.reverb_kind(where, f)
        if t == "delay" and f.get("mode", "simple") == "simple" and isinstance(f.get("feedback"), (int, float)) and f["feedback"] > 0.9:
            self.err(where + ".feedback", "simple mode: at most 0.9")

    def reverb_kind(self, where, f):
        """an insert reverb: kind plate by default; room is the freeverb's, decay_s and the rest the generated kinds'"""
        kind = f.get("kind", "plate")
        if kind == "convolution":
            if "ir" not in f: self.err(where, "convolution needs ir (a file in irs/)")
            elif not os.path.exists(os.path.join(os.path.dirname(HERE), "irs", str(f["ir"]))):
                self.warn(where + ".ir", f"{f['ir']} not found in irs/ (fine in a sandbox; the render refuses it)")
        elif "ir" in f: self.err(where + ".ir", "only for kind convolution")
        if kind == "freeverb":
            for k in ("decay_s", "predelay_ms", "size", "early_db", "hp_hz", "lp_hz"):
                if k in f: self.err(where + "." + k, "not for kind freeverb (room, damping, width)")
        elif "room" in f: self.err(where + ".room", "room is for kind freeverb only (use decay_s and size)")

    # ---------- parts and groups ----------
    def part(self, where, name, p, buses):
        """check_mix's part check with the mix5 fields (fx)"""
        if not self.fields(where, p, PART_FIELDS): return
        q = {k: v for k, v in p.items() if k not in ("fx", "split")}
        saved = C4.PART_FIELDS
        try: C4.PART_FIELDS = PART_FIELDS; C4.Checker.part(self, where, name, q, buses)
        finally: C4.PART_FIELDS = saved
        if "fx" in p: self.fx_chain(where + ".fx", p["fx"], self.cur_nb)
        if "split" in p: self.split(where + ".split", name, p["split"], self.cur_nb)

    def split(self, where, node, sp, nb):
        """a band split: xover (1 or 2), one band object per band, each with fx, gain_db, width, mute and duck (sidechain envelopes)"""
        if not isinstance(sp, dict): self.err(where, "an object: {\"xover\": [...], \"bands\": [...]}"); return
        if not self.fields(where, sp, {"xover", "bands", "notes"}): return
        xo = sp.get("xover")
        if not isinstance(xo, list) or not 1 <= len(xo) <= 2 or not all(num(f) and 40 <= f <= 12000 for f in xo) or xo != sorted(xo) or len(set(xo)) != len(xo):
            self.err(where + ".xover", "1 or 2 rising frequencies, 40 to 12000 Hz"); return
        bands = sp.get("bands")
        if not isinstance(bands, list) or len(bands) != len(xo) + 1: self.err(where + ".bands", f"one object per band: {len(xo) + 1} for {len(xo)} crossovers"); return
        for i, b in enumerate(bands):
            w = f"{where}.bands[{i}]"
            if not isinstance(b, dict): self.err(w, "wants an object"); continue
            if not self.fields(w, b, SPLIT_BAND): continue
            if "fx" in b: self.fx_chain(w + ".fx", b["fx"], nb)
            self.rng(w + ".gain_db", b.get("gain_db"), (-60.0, 12.0)); self.rng(w + ".width", b.get("width"), (0.0, 3.0))
            if "mute" in b and not isinstance(b["mute"], bool): self.err(w + ".mute", "true or false")
            ds = b.get("duck", [])
            if not isinstance(ds, list): self.err(w + ".duck", "a list of duck objects (a sidechain without to)"); continue
            for j, d in enumerate(ds):
                wd = f"{w}.duck[{j}]"
                if not isinstance(d, dict) or not self.fields(wd, d, BAND_DUCK): continue
                if "from" not in d: self.err(wd, "from missing")
                elif self.node_ok(wd + ".from", d["from"], allow_bus=False):
                    if d["from"] == node: self.err(wd, "a part can't duck itself")
                    self.band_ducks.append({"from": d["from"], "to": node, "where": wd})
                for p_, sp_ in SIDECHAIN.items():
                    if sp_ and p_ in d: self.value(f"{wd}.{p_}", sp_, d[p_], nb)
                if "key_band" in d:
                    v = d["key_band"]
                    if not (isinstance(v, list) and len(v) == 2 and all(num(f) for f in v) and 20 <= v[0] < v[1] <= 20000): self.err(wd + ".key_band", "[low Hz, high Hz], 20 to 20000, low below high")

    def stem_duck(self, where, v):
        """the kick duck rendered into the stems: false (off) or fields replacing the theme's"""
        if v is False: return
        if not isinstance(v, dict): self.err(where, "false (no duck in the stems) or an object of duck fields"); return
        if not self.fields(where, v, set(DUCK_FIELDS) | {"parts", "notes"}): return
        for k, lim in DUCK_FIELDS.items(): self.rng(f"{where}.{k}", v.get(k), (float(lim[0]), float(lim[1])))
        if "parts" in v:
            ps = v["parts"]
            if not isinstance(ps, list) or not ps or not all(isinstance(x, str) for x in ps): self.err(where + ".parts", "a list of part names")
            elif self.parts is not None:
                for x in ps:
                    if x not in self.parts: self.err(where + ".parts", f"no part {x!r} in this theme")

    def fields(self, where, d, allowed):
        return C4.Checker.fields(self, where, d, allowed)

    def group(self, where, name, g, theme_wide):
        allowed = GROUP_FIELDS if theme_wide else GROUP_FIELDS - {"members"}
        if not self.fields(where, g, allowed): return
        if theme_wide:
            m = g.get("members")
            if not isinstance(m, list) or not m or not all(isinstance(x, str) for x in m): self.err(where + ".members", "a list of part names, \"kit\" or \"group:<name>\"")
        sub = {k: v for k, v in g.items() if k not in ("members", "fx", "split")}
        C4.Checker.part(self, where, "kit", sub, self.buses)
        if "fx" in g: self.fx_chain(where + ".fx", g["fx"], self.cur_nb)
        if "split" in g: self.split(where + ".split", f"group:{name}", g["split"], self.cur_nb)

    def node_ok(self, where, n, allow_master=False, allow_bus=True):
        if not isinstance(n, str): self.err(where, f"{n!r}: a part, hit:<name>, kit, group:<name>{', bus:<name>' if allow_bus else ''}"); return False
        if n == "master":
            if not allow_master: self.err(where, "master can't be used here")
            return allow_master
        if n == "kit": return True
        if n.startswith("group:"):
            if n[6:] not in self.groups: self.err(where, f"no group {n[6:]!r} (groups: {', '.join(sorted(self.groups)) or 'none'})"); return False
            return True
        if n.startswith("bus:"):
            if not allow_bus: self.err(where, "a bus can't be used here"); return False
            if n[4:] not in self.buses: self.err(where, f"no bus {n[4:]!r} (buses: {', '.join(sorted(self.buses))})"); return False
            return True
        if n.startswith("hit:"):
            if self.hits is not None and n[4:] not in self.hits: self.err(where, f"no hit {n[4:]!r} in this theme")
            return True
        if self.parts is not None and n not in self.parts: self.err(where, f"no part {n!r} in this theme"); return False
        return True

    def sidechains(self, where, lst, nb):
        if not isinstance(lst, list): self.err(where, "a list of sidechain objects"); return
        for i, s in enumerate(lst):
            w = f"{where}[{i}]"
            if not self.fields(w, s, set(SIDECHAIN)): continue
            if "from" not in s: self.err(w, "from missing")
            else: self.node_ok(w + ".from", s["from"], allow_bus=False)
            to = s.get("to")
            if to is None: self.err(w, "to missing")
            else:
                for t in (to if isinstance(to, list) else [to]):
                    if self.node_ok(w + ".to", t, allow_master=False) and t == s.get("from"): self.err(w, "a part can't duck itself")
            for p, sp in SIDECHAIN.items():
                if sp and p in s: self.value(f"{w}.{p}", sp, s[p], nb)
            for b in ("band", "key_band"):
                if b in s:
                    v = s[b]
                    if not (isinstance(v, list) and len(v) == 2 and all(num(f) for f in v) and 20 <= v[0] < v[1] <= 20000): self.err(f"{w}.{b}", "[low Hz, high Hz], 20 to 20000, low below high")

    def edits(self, where, lst, nb):
        if not isinstance(lst, list): self.err(where, "a list of edit objects"); return
        for i, e in enumerate(lst):
            w = f"{where}[{i}]"
            if not isinstance(e, dict): self.err(w, "wants an object"); continue
            t = e.get("type")
            if t not in EDITS: self.err(w, f"type {t!r} (one of {', '.join(sorted(EDITS))})"); continue
            if not self.fields(w, e, EDIT_COMMON | set(EDITS[t])): continue
            if "target" not in e: self.err(w, "target missing (a part, hit:<name>, kit, group:<name>, bus:<name> or master)")
            else: self.node_ok(w + ".target", e["target"], allow_master=True)
            self.rng(w + ".bar", e.get("bar"), (1.0, 10000.0), True); self.rng(w + ".beats", e.get("beats"), (0.0625, 64.0), True)
            if nb is not None and num(e.get("bar")) and num(e.get("beats")):
                start = e["bar"] - (e["beats"] / 4.0 if t == "reverse" else 0); end = e["bar"] + (0 if t == "reverse" else e["beats"] / 4.0)
                if start < 1: self.err(w, f"starts before bar 1 (a reverse swell plays the {e['beats']} beats before its bar)")
                if end > nb + 1 + 1e-9: self.err(w, f"runs past the section's end ({nb} bars)")
            for p, sp in EDITS[t].items():
                if p in e: self.value(f"{w}.{p}", sp, e[p], nb)
            if t == "scrub":
                if "repeats" in e and num(e["repeats"]) and e["repeats"] != int(e["repeats"]): self.err(w + ".repeats", "a whole number")
                if "speed" in e and "motion" in e: self.warn(w, "speed and motion both set: speed is used")
                if e.get("mode", "follow") != "hold" and "grain_ms" in e: self.err(w + ".grain_ms", "only for mode hold")
            if t == "stutter" and "source_bar" in e and num(e.get("source_bar")) and nb is not None and e["source_bar"] > nb + 1: self.err(w + ".source_bar", "past the section's end")

    def throws(self, where, d, nb):
        if not isinstance(d, dict): self.err(where, "an object: part -> {bus: [[bar, dB], ...]}"); return
        for name, bs in d.items():
            w = f"{where}.{name}"; self.node_ok(w, name, allow_bus=False)
            if name.startswith("hit:"): self.err(w, "hits send through the kit (use \"kit\")")
            if not isinstance(bs, dict): self.err(w, "an object: bus -> [[bar, dB], ...]"); continue
            for b, pts in bs.items():
                if b not in self.buses: self.err(f"{w}.{b}", f"no bus {b!r}")
                self.ride_pts(f"{w}.{b}", pts, (-60.0, 0.0), nb)

    def fx_set(self, where, d, nb):
        if not isinstance(d, dict): self.err(where, "an object: fx id -> {parameter: value}"); return
        for fid, ps in d.items():
            w = f"{where}.{fid}"
            if fid not in self.ids: self.err(w, f"no fx with id {fid!r} in the theme-wide mix (ids: {', '.join(sorted(self.ids)) or 'none'})"); continue
            if not isinstance(ps, dict): self.err(w, "an object of parameters"); continue
            t = self.id_types.get(fid)
            for p, v in ps.items():
                if p == "notes": continue
                if p in ("type", "id"): self.err(f"{w}.{p}", "can't be changed by fx_set"); continue
                sp = FX[t][0].get(p) if t else None
                if p == "bypass":
                    if not isinstance(v, bool): self.err(f"{w}.bypass", "true or false")
                elif sp is None: self.err(f"{w}.{p}", f"not a parameter of {t}")
                else: self.value(f"{w}.{p}", sp, v, nb)

    def collect_ids(self, mix):
        self.id_types = {}
        def walk(chain):
            if isinstance(chain, list):
                for f in chain:
                    if isinstance(f, dict) and isinstance(f.get("id"), str) and f.get("type") in FX:
                        if f["id"] in self.id_types: self.err("fx id", f"{f['id']!r} used twice")
                        self.id_types[f["id"]] = f["type"]
        for blk in ("parts", "groups", "buses"):
            for v in (mix.get(blk) or {}).values() if isinstance(mix.get(blk), dict) else []:
                if isinstance(v, dict):
                    walk(v.get("fx"))
                    sp = v.get("split")
                    if isinstance(sp, dict) and isinstance(sp.get("bands"), list):
                        for b in sp["bands"]:
                            if isinstance(b, dict): walk(b.get("fx"))
        if isinstance(mix.get("master"), dict): walk(mix["master"].get("fx"))

    # ---------- master and buses ----------
    def master(self, where, m, section=False):
        if not self.fields(where, m, MASTER_FIELDS): return
        base = {k: v for k, v in m.items() if k not in ("fx", "lufs_after_limiter", "limiter", "target_lufs")}
        C4.Checker.master(self, where, base, section)
        if "target_lufs" in m:
            if section: self.err(where, "target_lufs is theme-wide (master.target_lufs); use gain_db for a section")
            self.rng(where + ".target_lufs", m["target_lufs"], TARGET)
        if "limiter" in m and self.fields(where + ".limiter", m["limiter"], LIMITER_FIELDS):
            lim = m["limiter"]
            self.rng(where + ".limiter.ceiling_db", lim.get("ceiling_db"), C4.CEILING, True)
            self.rng(where + ".limiter.release_ms", lim.get("release_ms"), C4.LIM_RELEASE)
            if "true_peak" in lim and not isinstance(lim["true_peak"], bool): self.err(where + ".limiter.true_peak", "true or false")
            self.rng(where + ".limiter.lookahead_ms", lim.get("lookahead_ms"), (0.5, 10.0))
            if "oversample" in lim and lim["oversample"] not in (2, 4, 8): self.err(where + ".limiter.oversample", "2, 4 or 8")
        if "lufs_after_limiter" in m and not isinstance(m["lufs_after_limiter"], bool): self.err(where + ".lufs_after_limiter", "true or false")
        if "fx" in m: self.fx_chain(where + ".fx", m["fx"], None)

    def bus(self, name, spec):
        w = f"buses.{name}"
        if not isinstance(spec, dict): self.err(w, "wants an object"); return
        t = spec.get("type") or ("delay" if name.startswith("delay") else "reverb")
        if t not in BUS_FIELDS: self.err(w, f"type {t!r} (reverb or delay)"); return
        if not self.fields(w, spec, BUS_FIELDS[t]): return
        self.buses.add(name); self.rng(w + ".return_db", spec.get("return_db"), C4.RETURN)
        params = REVERB if t == "reverb" else DELAY
        for p, sp in params.items():
            if p in spec: self.value(f"{w}.{p}", sp, spec[p], None)
        if t == "reverb":
            kind = spec.get("kind", "freeverb")
            if kind == "freeverb":
                for k in ("decay_s", "predelay_ms", "size", "early_db", "ir"):
                    if k in spec: self.err(f"{w}.{k}", "not for the freeverb room (kind freeverb, the default): set kind plate, hall, room, chamber, spring or convolution")
            else:
                if "room" in spec: self.err(f"{w}.room", "room is for kind freeverb only (use decay_s and size)")
                if kind == "convolution" and "ir" not in spec: self.err(w, "convolution needs ir")
                if kind != "convolution" and "ir" in spec: self.err(f"{w}.ir", "only for kind convolution")
                if kind == "convolution" and "ir" in spec and not os.path.exists(os.path.join(os.path.dirname(HERE), "irs", str(spec["ir"]))):
                    self.warn(f"{w}.ir", f"{spec['ir']} not found in irs/")
        else:
            mode = spec.get("mode", "simple")
            if mode == "simple" and num(spec.get("feedback")) and spec["feedback"] > 0.9: self.err(w + ".feedback", "simple mode: at most 0.9")
            if mode != "pingpong" and "spread" in spec: self.err(w + ".spread", "only for mode pingpong")
        if "eq" in spec: self.eq(w, spec["eq"])
        if "fx" in spec: self.fx_chain(w + ".fx", spec["fx"], None)

    # ---------- the file ----------
    def check(self, mix):
        self.cur_nb = None
        if not self.fields("mix", mix, TOP_FIELDS): return
        if mix.get("version", 1) not in (1, 5): self.err("version", "1 or 5")
        if "buses" in mix:
            b = mix["buses"]
            if not isinstance(b, dict): self.err("buses", "wants an object")
            else:
                if len(set(b) | {"reverb"}) > MAX_BUSES: self.err("buses", f"{len(set(b) | {'reverb'})} buses (at most {MAX_BUSES}, reverb included)")
                for name, spec in b.items(): self.bus(name, spec)
        self.collect_ids(mix)
        gs = mix.get("groups", {})
        if not isinstance(gs, dict): self.err("groups", "wants an object"); gs = {}
        if len(gs) > MAX_GROUPS: self.err("groups", f"{len(gs)} groups (at most {MAX_GROUPS})")
        for g in gs:
            if not re.match(r"^[A-Za-z0-9_-]{1,32}$", g): self.err("groups", f"bad group name {g!r}")
        self.groups = set(gs)
        member_of = {}
        for g, spec in gs.items():
            self.group(f"groups.{g}", g, spec, True)
            for m in (spec.get("members") or []) if isinstance(spec, dict) else []:
                if not isinstance(m, str): continue
                if m.startswith("hit:"): self.err(f"groups.{g}.members", f"{m}: hits play through the kit; put \"kit\" in a group"); continue
                if m.startswith("bus:") or m == "master": self.err(f"groups.{g}.members", f"{m} can't be a member"); continue
                if m in member_of: self.err(f"groups.{g}.members", f"{m} is already in group {member_of[m]}"); continue
                if m == f"group:{g}": self.err(f"groups.{g}.members", "a group can't contain itself"); continue
                if m != "*": self.node_ok(f"groups.{g}.members", m, allow_bus=False)
                member_of[m] = g
        # nested groups must not loop
        for g in gs:
            seen, cur = set(), f"group:{g}"
            while cur in member_of:
                cur = f"group:{member_of[cur]}"
                if cur in seen or cur == f"group:{g}": self.err(f"groups.{g}", "groups contain each other in a loop"); break
                seen.add(cur)
        if "master" in mix: self.master("master", mix["master"])
        if "parts" in mix: self.parts_block("parts", mix["parts"], self.buses)
        if "sidechains" in mix: self.sidechains("sidechains", mix["sidechains"], None)
        if "stem_duck" in mix: self.stem_duck("stem_duck", mix["stem_duck"])
        self.duck_cycles(mix.get("sidechains") or [], member_of, "sidechains")
        self.member_of = member_of
        secs = mix.get("sections", {})
        if not isinstance(secs, dict): self.err("sections", "wants an object"); return
        seen = {}
        for sname, s in secs.items():
            w = f"sections.{sname}"; nb = None; opening = sname == "opening"
            if self.sections is not None:
                if sname not in self.sections: self.err(w, f"no section {sname!r} (use: opening, or a loop's name: {', '.join(sorted(k for k in self.sections if '(' not in k and not k.startswith('loop ')))})"); continue
                full, nb = self.sections[sname]; opening = full == "opening"
                if full in seen: self.err(w, f"same section as sections.{seen[full]}")
                seen[full] = sname
            if not self.fields(w, s, SECTION_FIELDS): continue
            self.cur_nb = nb
            if "parts" in s: self.parts_block(w + ".parts", s["parts"], self.buses)
            if "groups" in s:
                if not isinstance(s["groups"], dict): self.err(w + ".groups", "wants an object")
                else:
                    for g, spec in s["groups"].items():
                        if g not in self.groups: self.err(f"{w}.groups.{g}", f"no group {g!r} (define it in the theme-wide groups)"); continue
                        self.group(f"{w}.groups.{g}", g, spec, False)
            if "rides" in s:
                rd = s["rides"]
                plain = {k: v for k, v in rd.items() if not (k.startswith("group:") or k.startswith("bus:"))} if isinstance(rd, dict) else rd
                self.rides(w + ".rides", sname, plain, nb, opening)
                if isinstance(rd, dict):
                    for k, pts in rd.items():
                        if k.startswith("group:") or k.startswith("bus:"):
                            if self.node_ok(f"{w}.rides.{k}", k):
                                self.ride_pts(f"{w}.rides.{k}", pts, C4.GAIN, nb)
                                if not opening and not self.linear and isinstance(pts, list) and pts and isinstance(pts[0], list) and pts[0][1:] != pts[-1][1:]:
                                    self.err(f"{w}.rides.{k}", "ends differ: the loop would jump at its seam")
            if "master" in s:
                self.master(w + ".master", s["master"], section=True)
                if self.linear and isinstance(s["master"], dict) and set(s["master"]) - {"gain_db", "notes"}:
                    self.warn(w + ".master", "a piece played once has one master: only a section's gain_db applies (as that section's level); its eq, comp, fx and limiter are ignored (master edits go in the section's edits)")
            if "sidechains" in s:
                self.sidechains(w + ".sidechains", s["sidechains"], nb)
                self.duck_cycles((mix.get("sidechains") or []) + (s["sidechains"] if isinstance(s["sidechains"], list) else []), member_of, w + ".sidechains")
            if "stem_duck" in s: self.stem_duck(w + ".stem_duck", s["stem_duck"])
            if "edits" in s: self.edits(w + ".edits", s["edits"], nb)
            if "throws" in s: self.throws(w + ".throws", s["throws"], nb)
            if "fx_set" in s: self.fx_set(w + ".fx_set", s["fx_set"], nb)
            self.cur_nb = None
        for bd in self.band_ducks:
            n0 = len(self.errs); self.duck_cycles([{"from": bd["from"], "to": bd["to"]}], member_of, bd["where"])
            self.errs[n0:] = [e.replace(f"{bd['where']}[0]", bd["where"]) for e in self.errs[n0:]]

    def duck_cycles(self, scs, member_of, where):
        """a node can't be ducked by something that its own sound feeds (itself, a group it's in, a bus it sends to is allowed)"""
        if not isinstance(scs, list): return
        def ancestors(n):
            out, cur = set(), n
            while cur in member_of: cur = f"group:{member_of[cur]}"; out.add(cur)
            return out
        def contains(g, n):  # does group g contain node n (any depth)
            return g in ancestors(n)
        for i, s in enumerate(scs):
            if not isinstance(s, dict): continue
            src = s.get("from"); tos = s.get("to"); tos = tos if isinstance(tos, list) else [tos]
            for t in tos:
                if not isinstance(t, str) or not isinstance(src, str): continue
                if t.startswith("group:") and contains(t, src) or (src.startswith("hit:") and t == "kit") or \
                        (src.startswith("hit:") and "kit" in member_of and contains(t, "kit")):
                    self.err(f"{where}[{i}]", f"{src} plays inside {t}: a sound can't duck the bus it feeds (key it from a part outside {t})")
                if src.startswith("group:") and (t in ancestors(src) or contains(src, t) or (t.startswith("hit:") and contains(src, "kit"))):
                    self.err(f"{where}[{i}]", f"{t} and {src} feed each other")


def check(mix, theme=None, linear=False):
    c = Checker5(theme); c.linear = linear; c.check(mix); return c.errs, c.warns


def schema_md():
    """the fx parameter tables as markdown (pasted into SPEC-FX.md)"""
    out = []
    def row(p, sp):
        k = sp["k"]
        if k == "num":
            d = "kind's" if sp["d"] is None else sp["d"]
            return f"| `{p}` | {sp['lo']} to {sp['hi']}{(' ' + sp['unit']) if sp['unit'] else ''} | {d} | {'yes' if sp['auto'] else ''} |"
        if k == "enum": return f"| `{p}` | {', '.join(str(v) for v in sp['vals'])} | {sp['d']} | |"
        if k == "bool": return f"| `{p}` | true, false | {str(sp['d']).lower()} | |"
        if k == "str": return f"| `{p}` | {sp['what'] or 'text'} | {sp['d'] if sp['d'] is not None else 'none'} | |"
        return f"| `{p}` | {sp['what']} | {sp['d'] if sp['d'] is not None else 'required'} | |"
    for t, (params, what) in FX.items():
        out.append(f"#### `{t}`\n\n{what[0].upper() + what[1:]}.\n\n| field | values | default | automate |\n|---|---|---|---|")
        out += [row(p, sp) for p, sp in params.items()]; out.append("")
    return "\n".join(out)


def main():
    if "--schema" in sys.argv: print(schema_md()); return
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a: print(__doc__); sys.exit(2)
    try: mix = json.load(open(a[0]))
    except (OSError, ValueError) as e: print(f"{a[0]}: {e}"); sys.exit(1)
    errs, warns = check(mix, a[1] if len(a) > 1 else None, linear="--linear" in sys.argv)
    if "--json" in sys.argv: print(json.dumps({"ok": not errs, "errors": errs, "warnings": warns}, indent=1))
    else:
        for w in warns: print("warning:", w)
        print("\n".join(errs) if errs else "ok")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
