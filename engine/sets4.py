"""Instrument sets for play_theme4: which pack plays each role. A set is applied around a render (`with use("main"): ...`), and nothing in packs4.INST or KIT4 changes for other readers.
  p4b    the p4b baseline: Big Rusty, Virtuosity and VSCO drums, the EQ-curve guitar cabinets, Surge Fast Poly on the synth part,
         SSO trumpets and first violins (play_theme4 as it was before sets).
  main   the default: MuldjordKit with the punch treatment on (P4_DRUMS mjk+b); lead guitar through the Guitarix 2x12 cabinet
         impulse, rhythm through the 4x12; the synth part on Surge Banter; VSCO 2 CE trumpet layered 4 dB over SSO's; first violins'
         fast legato notes (half a beat or less; short, pizz and trem notes keep their own samples) on VSCO spiccato layered with SSO.
Level matching: each swapped part is set to its p4b level in the same render, by energy over the
section. Guitars: each cabinet pass is scaled to the energy the EQ cabinet gives the same amp output. Synth: the p4b patch is rendered
too (Surge, main thread) and the new one scaled to it. Trumpets and violins: scaled to the SSO render inside the layer. The kit
is not matched.
usage:  import sets4; with sets4.use("main"): cal = P4.calibration(...); P4.section_audio(...)"""
import contextlib, os
import numpy as np
import play_theme4 as P4, packs4 as K

SR = K.SR; VS = f"{K.CORE}/vsco2ce"; FAST = 0.5
SETS = {
    "p4b": {},
    "main": {"drums": "mjk+b", "cabs": {"2x12": "2x12", "4x12": "4x12"}, "synth": "Leads/Banter.fxp", "tpt_over_db": 4.0, "vln1_layer": True},
}
DEFAULT = "main"
LABELS = {"p4b": "p4b baseline (Big Rusty kit, EQ cabinets, Fast Poly synth, SSO trumpets and violins)",
          "main": "(MuldjordKit + punch, Guitarix 2x12 / 4x12 cabinets, Banter synth, VSCO trumpet over SSO, VSCO spiccato + SSO runs)"}
import guitar4 as G
SETS["main-oldgtr"] = dict(SETS["main"]); SETS["main"]["guitar"] = G.CHAIN_ID
LABELS["main-oldgtr"] = LABELS["main"] + ", old guitar chain"
LABELS["main"] = LABELS["main"].replace("Guitarix 2x12 / 4x12 cabinets", "Guitarix gx_amp guitars with vibrato on the lead")
VSCO_TPT = {"legato": [K.L("sfz", f"{VS}/TrumpetSus.sfz", lo=52, hi=84)], "long": [K.L("sfz", f"{VS}/TrumpetSus.sfz", lo=52, hi=84)],
            "accent": [K.L("sfz", f"{VS}/TrumpetSus.sfz", lo=52, hi=84)], "short": [K.L("sfz", f"{VS}/TrumpetStac.sfz", lo=52, hi=84)]}
VSCO_SPIC = {"*": [K.L("sfz", f"{VS}/ViolinEnsSpic.sfz", lo=55, hi=86)]}
_irs = None


def energy(x):
    return float(np.sum(np.asarray(x, dtype=np.float64) ** 2)) + 1e-30


def match(x, ref):
    """x scaled to ref's energy"""
    return x * np.sqrt(energy(ref) / energy(x))


def stem(table, notes, bpm, tag):
    """a part's notes through an SFZ layer table, raw (no calibration gains, shelf or velocity table)"""
    groups = {}
    for _, m, b, nbt, vel, shape, art in notes: groups.setdefault(P4.art_key(table, art, nbt, shape), []).append((m, b, nbt, vel, shape, art))
    out = None
    for k, ns in sorted(groups.items()):
        for j, lay in enumerate(table[k]): out = K.addto(out, K.sfz_engine(lay, ns, bpm, f"{tag}-{k}{j}") * 10 ** (lay["db"] / 20))
    return out


def add(*xs):
    n = max(len(x) for x in xs); y = np.zeros((n, 2))
    for x in xs: y[:len(x)] += x
    return y


def wrapper(s, orig):
    def part_audio(part, notes, bpm, tag, kg=None):
        kg = kg or {}
        if part == "synth" and s.get("synth"):
            ref = orig(part, notes, bpm, tag, kg); saved = K.INST["synth"]
            K.INST["synth"] = {"*": [K.L("surge", s["synth"], velk=8)]}  # p4b's synth chain (velk 8, its shelf and width) stays
            try: y = orig(part, notes, bpm, tag + "-set", kg)
            finally: K.INST["synth"] = saved
            return match(y, ref)
        if part == "tpt" and s.get("tpt_over_db") is not None:
            a = orig(part, notes, bpm, tag, kg); b = stem(VSCO_TPT, notes, bpm, tag + "-vsco")
            b = b * np.sqrt(energy(a) / energy(b) * 10 ** (s["tpt_over_db"] / 10)); return match(add(a, b), a)
        if part == "vln1" and s.get("vln1_layer"):
            fast = [n for n in notes if n[3] <= FAST and n[6] == "legato"]; rest = [n for n in notes if not (n[3] <= FAST and n[6] == "legato")]
            if not fast: return orig(part, notes, bpm, tag, kg)
            f = orig(part, fast, bpm, tag + "-f", kg); r = [orig(part, rest, bpm, tag + "-r", kg)] if rest else []
            v = match(stem(VSCO_SPIC, fast, bpm, tag + "-vsco"), f); return match(add(v, f, *r), add(f, *r))
        return orig(part, notes, bpm, tag, kg)
    return part_audio


def cab_wrapper(sel, cab_eq):
    from scipy.signal import fftconvolve
    global _irs
    if _irs is None: _irs = dict(np.load(f"{K.PK}/core/guitarix-cabs/irs.npz"))
    def cab(x, kind):
        ref = cab_eq(x, kind)
        if kind not in sel: return ref  # the clean chain keeps the EQ cabinet
        return match(fftconvolve(x, _irs[sel[kind]])[:len(x)], ref)
    return cab


@contextlib.contextmanager
def use(name):
    """applies an instrument set for the duration (drum variant, cabinet, part swaps), then puts everything back"""
    if name not in SETS: raise ValueError(f"unknown instrument set {name!r} (known: {', '.join(SETS)})")
    s = SETS[name]; saved = (P4.part_audio4, K.cab, P4.DRUMS)
    P4.set_drums(s.get("drums", ""))
    if s.get("cabs"): K.cab = cab_wrapper(s["cabs"], saved[1])
    if any(s.get(k) for k in ("synth", "tpt_over_db", "vln1_layer")): P4.part_audio4 = wrapper(s, saved[0])
    amp0 = K.amp_engine
    if s.get("guitar"): K.amp_engine = G.amp_engine_wrapper(amp0)  # guitar fix: see the guitar4 block under LABELS
    try: yield s
    finally:
        P4.part_audio4, K.cab = saved[0], saved[1]; P4.set_drums(saved[2]); K.amp_engine = amp0


def fingerprint(name):
    """what a stem cache key needs to know about a set"""
    return f"{name}:{sorted(SETS[name].items())}"
