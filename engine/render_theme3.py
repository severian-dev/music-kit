"""theme3: a game's main theme written as notes (format: SPEC.md beside this file). An opening that plays once, then two to four loops
the game moves between, each looping clean on its own. Played on sampled instruments (FluidSynth with the MuseScore General soundfont)
and its drum kits, the same set for every writer.
usage: check_theme3.py <theme.json>          (checks the file and prints what it found; exit 1 on an error; plain Python, plays nothing)"""
import json, os, re, sys

PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
RANGE = {"vln1": ("G3", "E7"), "vln2": ("G3", "C7"), "vla": ("C3", "E6"), "vc": ("C2", "A5"), "cb": ("E1", "G3"),
         "fl": ("C4", "C7"), "ob": ("Bb3", "A6"), "cl": ("D3", "Bb6"), "bsn": ("Bb1", "E5"),
         "hn": ("B1", "F5"), "tpt": ("F#3", "C6"), "tbn": ("E2", "F5"), "tuba": ("D1", "F4"),
         "timp": ("D2", "A3"), "glock": ("G5", "C8"), "celesta": ("C4", "C8"), "harp": ("C1", "C7"), "piano": ("A0", "C8"), "organ": ("C2", "C7"),
         "lgtr": ("E2", "E6"), "rgtr": ("E2", "E5"), "cgtr": ("E2", "E6"), "agtr": ("E2", "C6"), "bass": ("E1", "G3"), "pad": ("C2", "C7"),
         "synth": ("C2", "C7"), "synbass": ("E1", "G3"), "synth2": ("C1", "C8")}
ARTS = {"legato", "short", "pizz", "trem", "palm"}; SHAPES = {"flat", "swell", "cresc", "dim", "accent"}
STRINGS = {"vln1", "vln2", "vla", "vc", "cb"}; GUITARS = {"lgtr", "rgtr", "cgtr", "agtr", "bass"}
# voices (SPEC-VOICES.md): choir takes legato, short and the arts in VOICE_ARTS; a vox note's art names a sound, its pitch within an
# octave of the sound's home note (the home note plays it as recorded); talk takes legato, short and its own arts. Vox notes don't
# count toward the chord fit.
RANGE.update(choir=("E2", "C6"), vox=("C2", "C7"), talk=("A2", "A5"))
VOICE_ARTS = {"choir": {"oo", "hiss", "short-hard", "short-open", "short-bright"},
              "talk": {"ho", "hu", "ha", "huh", "hoha", "hohu", "breath", "chuckle", "tear"} | {f"{a}-bright" for a in ("ho", "hu", "ha", "huh", "hoha", "hohu")}}
RANGE.update(riff=("E2", "E6"))  # riff (riff4, SPEC-RIFF-ORCH.md): legato (bark; accent shape: hard bark; 1.5 beats or more: grind), short (chop)
RANGE.update(picc=("C5", "C8"), xylo=("G4", "C8"), marimba=("C2", "C7"))  # orch4 (SPEC-RIFF-ORCH.md): piccolo, xylophone, marimba
for _p in ("vln1", "vln2", "vla", "vc", "cb", "hn", "tbn", "tuba", "bsn"): VOICE_ARTS.setdefault(_p, set()).add("stab")  # orch4: the stab art
VOICE_ARTS.setdefault("riff", set()).update({"ka", "snarl", "scratch"})  # riff4: the chop variants and the scratch (SPEC-RIFF-ORCH.md)
for _p in ("xylo", "marimba", "glock"): VOICE_ARTS.setdefault(_p, set()).add("damp")  # orch4: the shorter-ringing mallets
for _p in ("vla", "vc"): VOICE_ARTS.setdefault(_p, set()).add("bow")  # orch4: the stab with a close bow layer
for _p in ("vln1", "vln2", "vla", "vc", "cb"): VOICE_ARTS.setdefault(_p, set()).update({"spic", "stacc", "marc", "marc-long", "bloom"})
for _p in ("hn", "tpt", "tbn", "tuba"): VOICE_ARTS.setdefault(_p, set()).update({"stacc", "marc", "marc-long", "bloom", "fall"})
VOICE_ARTS.setdefault("choir", set()).update({"mass-short", "mass-long", "mass-bloom"})
LEVEL_KNOBS = {"talk-throat"}  # voices4: the talking instrument's throat (dB from its default; SPEC-VOICES.md), not a part
VOX = {"ho": "A4", "ha": "A4", "hu": "A4", "huh": "A4", "ho-dry": "A4", "ha-dry": "A4", "hu-dry": "A4", "huh-dry": "A4",
       "ho-air": "A4", "ha-air": "A4", "hu-air": "A4", "huh-air": "A4",
       "breath": "C4", "pant": "C4", "out": "C4", "grunt": "C4", "chuckle": "A3", "hiss": "C4",
       "yell": "F#4", "yell-ho": "F#4", "shout": "F#5", "squeal": "D6", "laugh": "E4", "hey": "C4", "argh": "C4", "growl": "C4"}


def vox_error(m, art, shape):
    if art not in VOX: return f"vox wants a chop name as its art ({', '.join(VOX)}), got {art!r}"
    if abs(m - midi(VOX[art])) > 12: return f"vox {art}: pitch more than an octave from its home note {VOX[art]}"
    if shape not in SHAPES: return f"shape {shape}"
HITS = {"kick": 36, "snare": 38, "rim": 37, "clap": 39, "hat": 42, "pedalhat": 44, "openhat": 46, "crash": 49, "crash2": 57, "ride": 51,
        "ridebell": 53, "china": 52, "splash": 55, "tom1": 50, "tom2": 48, "tom3": 45, "floortom": 43, "lowfloortom": 41,
        "woodblock": 76, "lowwoodblock": 77, "claves": 75, "tambourine": 54, "cowbell": 56, "shaker": 82, "triangle": 81}
KITS = {"standard": 0, "room": 8, "power": 16, "orchestra": 48}
KITS["electro"] = 24
HITS.update({"snare2": 40, "tok": 60, "lowtok": 61, "impact": 49, "clunk": 56, "crackle": 39, "scrape": 82, "riser1": 49, "riser2": 49,
             "riser4": 49, "downlaser": 52, "noisetail": 55, "stutter": 39,
             "toklight": 60, "tokdbl": 60, "halfhat": 46, "clank": 56, "rattle": 54, "slam": 49, "pull": 55, "rasp": 82,
             "plink": 56, "spindown": 52})  #
HITS.update({h: 49 for h in (*(f"{k}{b}" for k in ("noiserise", "synthrise") for b in (1, 2, 4, 8)), "rollrise1", "rollrise2", "rollrise4",
             "downlift2b", "downlift1", "downlift2", "boom", "boomdeep", "subdrop1", "subdrop2", "hitwide", "revcym1b", "revcym2b",
             "revcym1", "revcym2", "revswell2b", "revswell1", "revswell2", "revsnare1b", "revsnare2b", "suck1b", "suck2b", "suck1",
             "suckup1", "suckup2", *(f"sweep{d}{n}" for d in ("up", "down") for n in ("1b", "2b", "1", "2")), "whoosh2b", "whoosh1",
             "scratch", "scratch2", "scratchchirp", "scratchlong", "scratchwash", "vinyl", "air", "airhi", "washpump", "airbar",
             "washbar", "glitch", "glitchroll", "burst", "tearburst", "darkzap", "darkzap2", "breathzap", "darklaser", "pewdark",
             "wobble2b", "wobble1", "wobble2", "wobblefast1", "wobbledown1", "wobbledown2")})
HITS.update({**{h: 36 for h in ("kfall", "kfallknock", "kfallshort", "kfalllong", "kfalldrive", "kfallhi", "kfalldeep", "khouse", "ktight",
                                 "kpunch", "k808", "kboom", "kboomdrive")},
             **{h: 38 for h in ("snap", "snapshort", "snaplong", "snapdry", "snaphard", "snaplow", "snapnoise", "snaptight", "snapclap",
                                 "snapclaplong")}, "eclap": 39, "eclapshort": 39})
RANGE.update(ngtr=("E2", "B5"), vlnsolo=("G3", "C7"), vcsolo=("C2", "A5"), growl=("E1", "C4")); GUITARS.add("ngtr")
VOICE_ARTS.setdefault("growl", set()).update({"grind", "hold", "knock", "shout", "bark", "yell", "sub"}); VOICE_ARTS.setdefault("rgtr", set()).update({"heavy", "heavy-palm", "chug"}); VOICE_ARTS.setdefault("tpt", set()).add("marc-ease")
VOICE_ARTS.setdefault("ngtr", set()).update({"strum", "strumup", "fp", "fp-short"})
for _p in ("vlnsolo", "vcsolo"): VOICE_ARTS.setdefault(_p, set()).update({"slide", "slide-long"})
for _p in ("vln1", "vln2", "vla", "vc"): VOICE_ARTS.setdefault(_p, set()).add("harm")  # SSO section harmonics (gaps5 HARM)
HITS.update({"taiko": 41, "taikomid": 45, "taikoens": 41, "taikoflam": 41, "cajon": 36, "cajonslap": 37, "framedrum": 64, "framedrumhi": 63,
             "framemute": 62, "darbuka": 64, "darbukatak": 63, "castanet": 85, "castroll": 85, "jingle": 83, "fingercym": 81,
             "ratchet": 73, "ratchetroll": 73, "bkick": 36, "bkickland": 36, "bsnare": 39, "taikohard": 41, "sdroll": 38, "sdroll2": 38, "tamb": 54, "shimmer": 54, "crankwide": 73, "ratchetrun": 73, "intake": 73, "airwide": 49, "intakelong": 73, "crashwash": 49})
Q = {"": {0, 4, 7}, "m": {0, 3, 7}, "dim": {0, 3, 6}, "aug": {0, 4, 8}, "sus2": {0, 2, 7}, "sus4": {0, 5, 7}, "5": {0, 7}}
EXT = {"": set(), "7": {10}, "maj7": {11}, "6": {9}, "add9": {2}, "9": {10, 2}, "11": {10, 2, 5}, "m7b5": set()}


def pcname(s): return (PC[s[0]] + (1 if "#" in s else -1 if s.endswith("b") else 0)) % 12


def midi(s):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", str(s))
    if not m: raise ValueError(f"bad pitch {s!r}")
    return PC[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


def chord(s):
    m = re.fullmatch(r"([A-G][#b]?)(m(?!aj)|dim|aug|sus2|sus4|5)?(7|maj7|6|add9|9|11)?(?:/([A-G][#b]?))?", str(s))
    if not m: raise ValueError(f"bad chord {s!r}")
    r = pcname(m[1]); tones = {(r + i) % 12 for i in Q[m[2] or ""] | EXT[m[3] or ""]}
    if m[2] == "dim" and m[3] == "7": tones = {(r + i) % 12 for i in (0, 3, 6, 9)}
    if m[4]: tones.add(pcname(m[4]))
    return r, tones


class Note(tuple):
    """a note (part, midi, start_beat, beats, vel, shape, art) with a per-note patch (SPEC-PATCHES.md): the note's ninth item, an
    articulation name or a patch id, in .patch. Notes without one stay plain tuples, so a theme that names none loads as before."""
    patch = None

    def __new__(cls, t, patch=None):
        o = super().__new__(cls, t); o.patch = patch; return o


def section(s, name, bpb, errs, opening=False):
    """returns notes [(part, midi, start_beat, beats, vel, shape, art)] (a Note where the note names its own patch), drums
    [(hit, start_beat, vel)], bars"""
    nb = s.get("bars")
    lo, hi = (1, 8) if opening else (4, 32)
    if not (isinstance(nb, int) and lo <= nb <= hi): errs.append(f"{name}: bars {nb!r} (whole number, {lo} to {hi})"); nb = max(lo, min(hi, nb if isinstance(nb, int) else lo))
    notes = [list(n) + [None] * (9 - len(n)) for n in s.get("notes", [])]; drums = [list(x) + [None] * (4 - len(x)) for x in s.get("drums", [])]
    for i, rp in enumerate(s.get("repeat", [])):
        try:
            a, b, at, parts = int(rp["from"]), int(rp["to"]), int(rp["at"]), rp.get("parts", "all"); sh = at - a
            want = lambda p: parts == "all" or p in parts
            notes += [[n[0], n[1], n[2] + sh] + n[3:] for n in notes if isinstance(n[2], int) and a <= n[2] <= b and want(n[0]) and 1 <= n[2] + sh <= nb]
            if parts == "all" or "drums" in parts: drums += [[x[0], x[1] + sh] + x[2:] for x in drums if isinstance(x[1], int) and a <= x[1] <= b and 1 <= x[1] + sh <= nb]
        except (KeyError, TypeError, ValueError) as e: errs.append(f"{name}: repeat {i}: {e}")
    out, dr = [], []
    for i, (part, p, bar, beat, beats, vel, shape, art, *pt) in enumerate(notes):
        try:
            if part not in RANGE: raise ValueError(f"unknown part {part!r}")
            m = midi(p); lo_, hi_ = map(midi, RANGE[part])
            if not lo_ <= m <= hi_: raise ValueError(f"{p} outside {part}'s range {RANGE[part][0]} to {RANGE[part][1]}")
            if not (isinstance(bar, int) and 1 <= bar <= nb): raise ValueError(f"bar {bar} (the section has {nb})")
            if not 1 <= float(beat) < bpb + 1: raise ValueError(f"beat {beat} (from 1 to under {bpb + 1})")
            if not 0 < float(beats) <= 32: raise ValueError(f"beats {beats} (more than 0, up to 32)")
            vel = 0.8 if vel is None else float(vel); shape = shape or "flat"; art = art or "legato"
            if not 0.05 <= vel <= 1: raise ValueError(f"vel {vel} (0.05 to 1)")
            if part == "vox":
                if vox_error(m, art, shape): raise ValueError(vox_error(m, art, shape))
            elif shape not in SHAPES or art not in ARTS | VOICE_ARTS.get(part, set()): raise ValueError(f"shape/art {shape}/{art}")
            if art == "pizz" and part not in STRINGS | {"harp"}: raise ValueError(f"pizz on {part}")
            if art == "trem" and part not in STRINGS: raise ValueError(f"trem on {part}")
            if art == "palm" and part not in GUITARS: raise ValueError(f"palm on {part}")
            pt = pt[0] if len(pt) == 1 else pt  # the per-note patch (SPEC-PATCHES.md), checked against the ids in load
            if pt is not None:
                if not isinstance(pt, str) or not pt: raise ValueError(f"patch {pt!r} (the ninth item: an articulation name or a patch id)")
                if part not in PATCH_TAKES: raise ValueError(f"a patch on {part} (only {', '.join(PATCH_TAKES)} take one per note)")
            t = (part, m, (bar - 1) * bpb + float(beat) - 1, float(beats), vel, shape, art)
            out.append(Note(t, pt) if pt is not None else t)
        except (ValueError, TypeError) as e: errs.append(f"{name}: note {i + 1} ({part}, bar {bar}, beat {beat}): {e}")
    for i, (h, bar, beat, vel) in enumerate(drums):
        try:
            if h not in HITS: raise ValueError(f"unknown hit {h!r}")
            if not (isinstance(bar, int) and 1 <= bar <= nb) or not 1 <= float(beat) < bpb + 1: raise ValueError(f"bar/beat {bar}/{beat}")
            v = 0.8 if vel is None else float(vel)
            if not 0.05 <= v <= 1: raise ValueError(f"vel {v}")
            dr.append((h, (bar - 1) * bpb + float(beat) - 1, v))
        except (ValueError, TypeError) as e: errs.append(f"{name}: drum {i + 1} ({h}, bar {bar}, beat {beat}): {e}")
    if s.get("kit", "standard") not in KITS: errs.append(f"{name}: kit {s.get('kit')!r} (one of {', '.join(KITS)})")
    return out, dr, nb


def fit(notes, chords, bpb, nb):
    """share of each bar's note length inside its chord (low parts count double); None where the bar has no chord ('N')"""
    out = []
    for b in range(nb):
        c = chords[b] if b < len(chords) else "N"
        if c == "N": out.append(None); continue
        syms = c.split(); w = [[0.0] * 12 for _ in syms]; span = bpb / len(syms)
        for n in notes:
            for k in range(len(syms)):
                a = b * bpb + k * span; ov = min(n[2] + n[3], a + span) - max(n[2], a)
                if ov > 0: w[k][n[1] % 12] += ov * (2.0 if n[1] < 52 else 1.0)
        tot = sum(sum(x) for x in w); good = sum(sum(w[k][i] for i in chord(s)[1]) for k, s in enumerate(syms))
        out.append(round(good / tot, 2) if tot else None)
    return out


# synth patch choice (SPEC-PATCHES.md): a part takes catalogue ids of these parts; ids come from patch-ids.json beside this file
# (a writer's copy) or the catalogue (catalogue/catalogue.json)
PATCH_TAKES = {"synth": ("synth",), "synth2": ("synth", "pad"), "synbass": ("synbass",), "pad": ("pad",)}
HERE = os.path.dirname(os.path.abspath(__file__))


def patch_ids():
    """{id: part} for the Surge entries a theme's "patches" may name, or None when no list is found"""
    cat = os.environ.get("P4_CATALOGUE") or os.path.join(os.path.dirname(HERE), "catalogue", "catalogue.json")
    if os.path.exists(cat):
        out = {}
        for e in json.load(open(cat))["entries"]:
            ls = e.get("layers") or []
            if e.get("part") in PATCH_TAKES and (e.get("kind") == "surge" or (ls and all(l.get("engine") == "surge" for l in ls))): out[e["id"]] = e["part"]
        return out
    f = os.path.join(HERE, "patch-ids.json")
    return json.load(open(f))["ids"] if os.path.exists(f) else None


PATCH_RATES = ("1/4", "1/8", "1/8T", "1/16")


def patch_rated():
    """ids that take a rate suffix (catalogue entries with "rates"; else patch-ids.json "rated")"""
    cat = os.environ.get("P4_CATALOGUE") or os.path.join(os.path.dirname(HERE), "catalogue", "catalogue.json")
    if os.path.exists(cat): return {e["id"] for e in json.load(open(cat))["entries"] if e.get("rates")}
    f = os.path.join(HERE, "patch-ids.json")
    return set(json.load(open(f)).get("rated", [])) if os.path.exists(f) else set()


def patch_errors(d, ids, rated=()):
    """errors for the theme's "patches" (top level, opening, each loop): unknown parts, unknown ids, ids of another part, a rate
    on an id that takes none or a rate not in PATCH_RATES"""
    errs = []
    def one(where, pm):
        if pm is None: return
        if not isinstance(pm, dict): errs.append(f"{where}: patches wants an object (part: id)"); return
        for part, pid in pm.items():
            if part not in PATCH_TAKES: errs.append(f"{where}: patches: {part!r} has no patch choice (only {', '.join(PATCH_TAKES)})"); continue
            if pid == "default": continue
            if isinstance(pid, str) and "@" in pid:
                pid, rate = pid.split("@", 1)
                if pid in ids and pid not in rated: errs.append(f"{where}: patches: {pid!r} takes no rate (only the timed wobble and growl ids do)"); continue
                if pid in ids and rate not in PATCH_RATES: errs.append(f"{where}: patches: rate {rate!r} for {pid!r} (one of {', '.join(PATCH_RATES)})"); continue
            if not isinstance(pid, str) or pid not in ids: errs.append(f"{where}: patches: unknown id {pid!r} for {part} (ids: SYNTH-PALETTE.md, CATALOGUE.md)")
            elif ids[pid] not in PATCH_TAKES[part]: errs.append(f"{where}: patches: {pid!r} is a {ids[pid]} patch; {part} takes {' or '.join(PATCH_TAKES[part])} ids")
    one("theme", d.get("patches")); one("opening", (d.get("opening") or {}).get("patches"))
    for i, l in enumerate(d.get("loops") or []):
        if isinstance(l, dict): one(f"loop {i + 1} ({l.get('name', '?')})", l.get("patches"))
    return errs


def patch_articulations():
    """{catalogue part: {articulation name: id}} for the per-note names (catalogue entries with "articulation"; else
    patch-ids.json "articulations"), or {} when no list is found"""
    cat = os.environ.get("P4_CATALOGUE") or os.path.join(os.path.dirname(HERE), "catalogue", "catalogue.json")
    if os.path.exists(cat):
        out = {}
        for e in json.load(open(cat))["entries"]:
            if e.get("articulation") and e.get("part") in PATCH_TAKES: out.setdefault(e["part"], {})[e["articulation"]] = e["id"]
        return out
    f = os.path.join(HERE, "patch-ids.json")
    return json.load(open(f)).get("articulations", {}) if os.path.exists(f) else {}


def note_patch_error(part, pid, ids, rated=(), arts=None):
    """None if a note's ninth item is good for its part: "default", an articulation name of the part (arts), or an id the part
    takes (with @rate where the id takes one); else what's wrong"""
    if pid == "default": return None
    names = {k: v for cp in PATCH_TAKES[part] for k, v in (arts or {}).get(cp, {}).items()}
    if pid in names: return None
    base, rate = pid.split("@", 1) if "@" in pid else (pid, None)
    if base not in ids:
        return f"unknown patch {pid!r} for {part} (articulations: {', '.join(sorted(names)) or 'none'}; ids: SYNTH-PALETTE.md)"
    if ids[base] not in PATCH_TAKES[part]: return f"{base!r} is a {ids[base]} patch; {part} takes {' or '.join(PATCH_TAKES[part])} ids"
    if rate is not None and base not in rated: return f"{base!r} takes no rate"
    if rate is not None and rate not in PATCH_RATES: return f"rate {rate!r} for {base!r} (one of {', '.join(PATCH_RATES)})"
    return None


DUCK_DEFAULTS = {"parts": ["synbass"], "depth_db": 35.0, "upper_db": 16.0, "attack_ms": 10.0, "hold_ms": 100.0, "release_ms": 80.0, "gentle_db": 12.0}
DUCK_LIMITS = {"depth_db": (3, 60), "upper_db": (0, 60), "attack_ms": (1, 100), "hold_ms": (0, 500), "release_ms": (10, 1000), "gentle_db": (0, 60)}


def duck_spec(d, s):
    """the duck in force in section s of theme d (DUCK_DEFAULTS with the theme's, then the section's fields), or None"""
    t, x = d.get("duck"), (s or {}).get("duck")
    if x is False or (x is None and t in (None, False)): return None
    out = dict(DUCK_DEFAULTS)
    for v in (t, x):
        if isinstance(v, dict): out.update(v)
    return out


def duck_errors(d, where_secs):
    """errors for the theme's and each section's "duck" (where_secs: [(name, section dict)])"""
    errs = []
    def one(where, v):
        if v is None or isinstance(v, bool): return
        if not isinstance(v, dict): errs.append(f"{where}: duck wants an object, true or false"); return
        for k, x in v.items():
            if k == "parts":
                if not (isinstance(x, list) and x and all(isinstance(p, str) for p in x)): errs.append(f"{where}: duck: parts wants a list of part names"); continue
                for p in x:
                    if p not in RANGE: errs.append(f"{where}: duck: {p!r} is not a part (drums can't be ducked)")
            elif k in DUCK_LIMITS:
                lo, hi = DUCK_LIMITS[k]
                if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi: errs.append(f"{where}: duck: {k} {x!r} ({lo} to {hi})")
            else: errs.append(f"{where}: duck: unknown field {k!r} (parts, {', '.join(DUCK_LIMITS)})")
    one("theme", d.get("duck"))
    for name, s in where_secs: one(name, (s or {}).get("duck"))
    return errs


def load(path):
    d = json.load(open(path)); errs = []; res = {}
    bpm = d.get("bpm"); bpb = d.get("beats_per_bar", 4)
    if not (isinstance(bpm, (int, float)) and 50 <= bpm <= 200): errs.append(f"bpm {bpm!r} (50 to 200)"); bpm = 100
    if bpb not in (2, 3, 4, 5, 6, 7): errs.append(f"beats_per_bar {bpb!r} (2 to 7)"); bpb = 4
    loops = d.get("loops", [])
    if not (isinstance(loops, list) and 2 <= len(loops) <= 4): errs.append(f"loops: {len(loops) if isinstance(loops, list) else loops!r} (two to four)"); loops = loops if isinstance(loops, list) else []
    secs = [("opening", d.get("opening") or {}, True)] + [(f"loop {i + 1} ({l.get('name', '?')})", l, False) for i, l in enumerate(loops)]
    if not d.get("opening"): errs.append("opening: missing")
    out = {}; total = 0; bar_s = bpb * 60 / bpm; res["tempo"] = f"{bpm} bpm, {bpb} beats a bar ({bar_s:.2f} s a bar)"; res["key"] = d.get("key", "")
    for name, s, op in secs:
        notes, drums, nb = section(s, name, bpb, errs, op); total += len(notes); chords = s.get("chords", [])
        if not isinstance(chords, list) or len(chords) != nb: errs.append(f"{name}: chords has {len(chords) if isinstance(chords, list) else chords!r} entries, wants one per bar ({nb})"); chords = []
        try: f = fit([n for n in notes if n[0] != "vox"], chords, bpb, nb) if chords else []
        except ValueError as e: errs.append(f"{name}: chords: {e}"); f = []
        if not op and not s.get("use"): errs.append(f"{name}: say in 'use' what the game plays it for")
        ring = sum(1 for n in notes if n[2] + n[3] > nb * bpb + 0.01)
        weak = [i + 1 for i, x in enumerate(f) if x is not None and x < 0.5]
        out[name] = (notes, drums, nb, s)
        res[name] = {"bars": nb, "seconds": round(nb * bar_s, 1), "parts": sorted({n[0] for n in notes}), "notes": len(notes), "drum_hits": len(drums),
                     "kit": s.get("kit", "standard"), "bars_under_half_in_chord (a warning, not an error)": weak,
                     "notes_ringing_past_the_end": ring if not op else "n/a"}
        if not op: res[name]["seam"] = "loops on itself: its last bar runs into its bar 1; notes past the end ring into bar 1"
    if total > 8000: errs.append(f"{total} notes in all (keep it under about 8,000)")
    for k in d.get("levels", {}):
        if k not in RANGE and k not in HITS and k not in LEVEL_KNOBS: errs.append(f"levels: unknown {k!r}")
    if d.get("patches") is not None or any(isinstance(s, dict) and s.get("patches") is not None for s in [d.get("opening")] + list(loops)):
        ids = patch_ids()
        if ids is None: res["patches"] = "not checked: no patch-ids.json beside this file"
        else: errs += patch_errors(d, ids, patch_rated()); res["patches"] = {"theme": d.get("patches"), **{n: s.get("patches") for n, (_, _, _, s) in out.items() if s.get("patches")}}
    per_note = [(name, n) for name, v in out.items() for n in v[0] if getattr(n, "patch", None) is not None]
    if per_note:  # per-note patches (SPEC-PATCHES.md): each checked against the part's articulations and ids
        ids = patch_ids()
        if ids is None: res["note_patches"] = "not checked: no patch-ids.json beside this file"
        else:
            rated, arts, seen = patch_rated(), patch_articulations(), {}
            for name, n in per_note:
                e = note_patch_error(n[0], n.patch, ids, rated, arts)
                if e: errs.append(f"{name}: {n[0]} note at bar {int(n[2] // bpb) + 1} beat {n[2] % bpb + 1:g}: {e}")
                c = seen.setdefault(name, {}).setdefault(n[0], {}); c[n.patch] = c.get(n.patch, 0) + 1
            res["note_patches"] = seen
    if d.get("duck") is not None or any((s or {}).get("duck") is not None for _, s, _ in secs):  # the kick duck (opt-in)
        errs += duck_errors(d, [(n, s) for n, s, _ in secs])
        res["duck"] = {n: duck_spec(d, s) for n, s, _ in secs}
    res["notes_in_all"] = total; res["errors"] = errs[:30]; res["error_count"] = len(errs)
    return d, out, res, (bpm, bpb)


if __name__ == "__main__":
    d, out, res, _ = load(sys.argv[-1]); print(json.dumps(res, indent=1))
    sys.exit(1 if res["error_count"] else 0)
