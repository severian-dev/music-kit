"""Synth patch choice for theme files (docs/SPEC-PATCHES.md): a theme's optional "patches" (top level, and per section for that
section only) names catalogue entries (catalogue/catalogue.json) for the Surge parts synth, synbass, pad and synth2. play_theme4 renders
a patched part on the chosen patch with the part's own chain (velocity gain, shelf, width; synth and synth2 skip the shelf and width
forcing, RAW_PARTS), set to the level of the part's default
patch (MATCH_MODE): by default the default patch is rendered on the same notes and the two matched by energy, section by section;
P4_PATCH_MATCH=phrase uses one gain per part and patch from a fixed phrase instead, cached in patch-match.json beside this file
(env P4_CAL_FROZEN=1: measured in memory, never written, as play_theme4's calibration).
synth2 is a second synth part for layering (a supersaw under a lead, a riser or FX voice): its own default patch, range C1 to C8, pan
and level defaults; it keeps the patch's own stereo width (no WIDTH entry).
A theme without "patches", per-note patches, "duck" and synth2 renders exactly as before: nothing here is installed, and remix4's
cache key is unchanged. "duck" (opt-in) ducks parts under every kick (duck_plan, below).
usage:  plan = synths4.plan(theme_dict)   (None when the theme has no patches; raises PatchError on an unknown id or wrong part)
        with synths4.section(plan, sname): P4.section_audio(...)"""
import contextlib, hashlib, json, os, re, struct, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(HERE)
CATALOGUE = os.environ.get("P4_CATALOGUE") or f"{T}/catalogue/catalogue.json"
MATCH = os.path.join(HERE, "patch-match.json"); _lock = threading.Lock()
SURGE_PARTS = ("synth", "synbass", "pad", "synth2")
# a part takes ids of these catalogue parts (synth2 layers: synth leads, stacks and FX, or pads)
TAKES = {"synth": ("synth",), "synth2": ("synth", "pad"), "synbass": ("synbass",), "pad": ("pad",)}
# synth2's defaults (registered by play_theme4 at import): patch, written range, mix level (dB, as play_theme3's MIX), pan, reverb send
SYNTH2 = {"patch": "Polysynths/Hugeness.fxp", "range": ("C1", "C8"), "mix_db": -12, "pan": 0.0, "wet": 40, "velk": 8,
          "which": "Surge XT Hugeness (detuned saw stack, wide)"}


class PatchError(ValueError):
    pass


def catalogue_ids(path=CATALOGUE):
    """{id: {"part", "patch", "modwheel", "default"}} for every Surge entry (the shortlist, the palette and the parts' defaults)"""
    c = json.load(open(path)); out = {}
    for e in c["entries"]:
        ls = e.get("layers") or []
        surge = e.get("kind") == "surge" or (ls and all(l.get("engine") == "surge" for l in ls))
        if not surge or e.get("part") not in TAKES: continue
        p = e.get("patch") or ls[0]["patch"]; p = p.split("patches_factory/")[-1]
        out[e["id"]] = {"part": e["part"], "patch": p, "modwheel": e.get("modwheel"), "default": bool(e.get("default")) and e.get("kind") == "part"}
        if e.get("rates"): out[e["id"]].update(rated=True, rate=e.get("rate"))  # a timed patch (wfpatch4): takes @rate; its default rate
        if e.get("articulation"): out[e["id"]]["articulation"] = e["articulation"]  # a per-note name (the bass family, the blips)
        if e.get("anchor"): out[e["id"]]["anchor"] = e["anchor"]
        if e.get("duck"): out[e["id"]]["duck"] = e["duck"]  # "gentle": the kick duck's gentle envelope on this patch's notes
    for k, v in out.items():  # one instrument (the r2 bass family): every member plays at the gain its anchor gets on the same notes
        if v.get("anchor"): v["anchor"] = dict(out[v["anchor"]], id=v["anchor"])
    return out


def check(d, ids):
    """errors for a theme dict's "patches" (render_theme3.patch_errors, the writer's checker)"""
    import render_theme3 as R3
    errs = R3.patch_errors(d, {k: v["part"] for k, v in ids.items()}, {k for k, v in ids.items() if v.get("rated")})
    np_ = note_patches(d)
    if np_:  # per-note patches (the checker's own rule, against the same ids)
        part_of = {k: v["part"] for k, v in ids.items()}; rated = {k for k, v in ids.items() if v.get("rated")}; arts = articulations(ids)
        for name, parts in np_.items():
            for part, raws in parts.items():
                for raw in sorted(raws):
                    e = R3.note_patch_error(part, raw, part_of, rated, arts) if part in R3.PATCH_TAKES else f"a patch on {part}"
                    if e: errs.append(f"{name}: {part} notes: {e}")
    return errs


def split_id(pid):
    """("synbass-wf-wobble-a", "1/8") for "synbass-wf-wobble-a@1/8"; (pid, None) without a rate"""
    return tuple(pid.split("@", 1)) if "@" in pid else (pid, None)


def section_names(d):
    """theme3 section names as render_theme3.load gives them, with each section's dict"""
    out = [("opening", d.get("opening") or {})]
    out += [(f"loop {i + 1} ({l.get('name', '?')})", l) for i, l in enumerate(d.get("loops") or []) if isinstance(l, dict)]
    return out


def plan(d, ids=None):
    """{section name: {part: catalogue entry}} for the sections where a part plays a patch other than its default; None when the
    theme names no patches. Raises PatchError on a bad id."""
    np_ = note_patches(d); ducks = duck_plan(d)
    if not d.get("patches") and not any((s or {}).get("patches") for _, s in section_names(d)) and not np_: return ducks or None
    ids = ids if ids is not None else catalogue_ids(); errs = check(d, ids)
    if errs: raise PatchError("\n".join(errs))
    top = d.get("patches") or {}; out = {}
    for name, s in section_names(d):
        pm = {**top, **(s.get("patches") or {})}; sel = {}
        for part, pid in pm.items():
            if pid == "default": continue
            base, rate = split_id(pid)
            if ids[base]["default"] and ids[base]["part"] == part: continue
            sel[part] = dict(ids[base], id=pid)
            if ids[base].get("rated"): sel[part]["rate"] = rate or ids[base].get("rate")
        for part, raws in (np_.get(name) or {}).items():  # per-note patches: the section's choice for the rest, plus each named one
            e = dict(sel.get(part) or {"id": "default"}); e["per_note"] = {r: note_entry(part, r, ids) for r in sorted(raws)}; sel[part] = e
        out[name] = sel
        if name in ducks: sel.update(ducks[name])
    return out


def duck_plan(d):
    """{section name: {"_duck": spec with "kicks"}} for the sections with a duck in force; raises PatchError on a bad duck"""
    import render_theme3 as R3
    if d.get("duck") is None and not any((s or {}).get("duck") is not None for _, s in section_names(d)): return {}
    secs = section_names(d); errs = R3.duck_errors(d, secs)
    if errs: raise PatchError("\n".join(errs))
    bpb = d.get("beats_per_bar", 4); out = {}
    for name, s in secs:
        sp = R3.duck_spec(d, s)
        if not sp: continue
        _, dr, nb = R3.section(s, name, bpb, [], name == "opening")
        k = sorted(b for h, b, v in dr if h == "kick")
        if name != "opening": k += [b + nb * bpb for b in k]
        out[name] = {"_duck": dict(sp, id="duck", kicks=k)}
    return out


def duck_curve(n, kicks, bpm, depth, a, h, r):
    """gain in dB (n samples at 48 kHz, sample 0 = the section's first beat): down depth over a s from each kick, held to h s, back
    over r s (ramps in dB; overlapping kicks take the deeper)"""
    import numpy as np
    SR = 48000; g = np.zeros(n); h = max(h, a)
    for b in kicks:
        t0 = b * 60 / bpm; i0 = int(round(t0 * SR)); i1 = min(n, int((t0 + h + r) * SR) + 1)
        if i0 >= n or i1 <= i0: continue
        tt = np.arange(i0, i1) / SR - t0
        db = np.where(tt < a, -depth * tt / a, np.where(tt < h, -depth, -depth * (1 - np.clip((tt - h) / r, 0, 1))))
        g[i0:i1] = np.minimum(g[i0:i1], db)
    return g


def duck_gain(n, bpm, sp):
    """the plain curve (depth_db on everything): kept for a quick look; parts are ducked by duck_apply"""
    s = lambda k: max(1e-3, sp[k] / 1000)
    return 10 ** (duck_curve(n, sp["kicks"], bpm, float(sp["depth_db"]), s("attack_ms"), s("hold_ms"), s("release_ms")) / 20)


def duck_apply(x, notes, bpm, sp, gentle=False):
    """x (a part's dry stereo, sample 0 = the section's first beat) ducked under the section's kicks: below 150 Hz by depth_db, above
    by upper_db; a kick inside a note that started half a beat or more before it, or every kick when gentle (the patch's catalogue
    "duck": "gentle"), gets the gentle duck (gentle_db below 150 Hz, half that above, half the hold, 1.5 times the release)"""
    import numpy as np
    from scipy.signal import butter, sosfiltfilt
    n = len(x); s = lambda k: max(1e-3, sp[k] / 1000); a, h, r = s("attack_ms"), s("hold_ms"), s("release_ms")
    ks = sp["kicks"]; spans = [(nt[2], nt[2] + nt[3]) for nt in notes]
    soft = [k for k in ks if gentle or any(st <= k - 0.5 and k < en for st, en in spans)]; hard = [k for k in ks if k not in soft]
    D, U, G = float(sp["depth_db"]), float(sp["upper_db"]), float(sp["gentle_db"])
    lo_db = np.minimum(duck_curve(n, hard, bpm, D, a, h, r), duck_curve(n, soft, bpm, G, a, h / 2, r * 1.5))
    hi_db = np.minimum(duck_curve(n, hard, bpm, U, a, h, r), duck_curve(n, soft, bpm, G / 2, a, h / 2, r * 1.5))
    low = sosfiltfilt(butter(4, 150, fs=48000, output="sos"), x, axis=0)  # zero phase: low + (x - low) is x exactly
    return low * (10 ** (lo_db / 20))[:, None] + (x - low) * (10 ** (hi_db / 20))[:, None]


def note_patches(d):
    """{section name: {part: {ninth items}}} for the notes that name their own patch (the theme dict as written; repeats copy the
    same items)"""
    out = {}
    for name, s in section_names(d):
        for n in s.get("notes") or []:
            # only names (strings) on parts that take patches: anything else is the checker's error (render_theme3.section)
            if isinstance(n, list) and len(n) >= 9 and isinstance(n[8], str) and n[0] in TAKES: out.setdefault(name, {}).setdefault(n[0], set()).add(n[8])
    return out


def articulations(ids):
    """{catalogue part: {articulation name: id}}"""
    out = {}
    for k, v in ids.items():
        if v.get("articulation"): out.setdefault(v["part"], {})[v["articulation"]] = k
    return out


def note_entry(part, raw, ids):
    """the catalogue entry a note's ninth item plays (with "id" and, for a timed patch, "rate"), None for the part's usual sound"""
    if raw == "default": return None
    arts = articulations(ids); pid = next((arts[cp][raw] for cp in TAKES[part] if raw in arts.get(cp, {})), raw)
    base, rate = split_id(pid)
    if ids[base]["default"] and ids[base]["part"] == part and not rate: return None
    e = dict(ids[base], id=pid)
    if ids[base].get("rated"): e["rate"] = rate or ids[base].get("rate")
    return e


def per_note_audio(part, notes, bpm, tag, kg, e, orig, post=None):
    """a part whose notes name patches: one group per patch (the section's choice for notes naming none), each rendered on its
    patch and level-matched as a patched part, summed"""
    import packs4 as K, numpy as np
    sec = {k: v for k, v in e.items() if k != "per_note"}; sec = None if sec.get("id") == "default" else sec
    groups = {}
    for n in notes:
        raw = getattr(n, "patch", None); groups.setdefault("" if raw is None else raw, []).append(n)
    out = None
    for i, (raw, ns) in enumerate(sorted(groups.items())):
        pe = sec if raw == "" else e["per_note"][raw]; tg = f"{tag}-pn{i}"
        x = orig(part, ns, bpm, tg, kg) if pe is None else patched(part, ns, bpm, tg, kg, pe, loud=raw != "")
        if post is not None: x = post(x, ns, pe)  # the kick duck, per patch (its gentle envelope where the patch asks for it)
        out = K.addto(out, x)
    return out if out is not None else np.zeros((K.SR, 2))


def fingerprint(p):
    """what remix4's cache key needs to know: the plan and this module's code"""
    h = hashlib.sha256(open(os.path.abspath(__file__), "rb").read() + open(os.path.join(HERE, "wfpatch4.py"), "rb").read()).hexdigest()[:16]
    return f"synths4:{h}:{MATCH_MODE}:{json.dumps(p, sort_keys=True) if p else ''}"


def uses_synth2(d):
    return any(isinstance(n, list) and n and n[0] == "synth2" for _, s in section_names(d) for n in (s.get("notes") or [])) or \
        "synth2" in (d.get("levels") or {}) or "synth2" in (d.get("pan") or {})


# ---------- Surge state with a mod wheel position ----------
_states = {}


def surge_state(patch, modwheel=None):
    """packs4.surge_state (room effects off, poly), with the patch's saved mod wheel position set to modwheel (0 to 1) if given"""
    import packs4 as K
    if modwheel is None: return K.surge_state(patch)
    key = (patch, round(float(modwheel), 4))
    if key in _states: return _states[key]
    raw = open(f"{K.SURGE_PATCHES}/{patch}", "rb").read(); chunk = raw[60:]
    i = chunk.find(b"<?xml"); j = chunk.find(b"</patch>") + len(b"</patch>"); xml = chunk[i:j].decode("utf8", "replace")
    xml = re.sub(r'(<fx\d+_type type="0" value=")(\d+)"', lambda m: m.group(1) + ("0" if int(m.group(2)) in K.DROP_FX else m.group(2)) + '"', xml)
    xml = re.sub(r'(<[ab]_polymode type="\d+" value=")\d+"', r'\g<1>0"', xml)
    mw = f"{float(modwheel):.6f}"
    if "<modwheel " in xml: xml = re.sub(r'<modwheel s0="[^"]*" s1="[^"]*" />', f'<modwheel s0="{mw}" s1="{mw}" />', xml)
    else: xml = xml.replace("</patch>", f'<modwheel s0="{mw}" s1="{mw}" /></patch>')
    xb = xml.encode("utf8"); head = bytearray(chunk[:i]); struct.pack_into("<I", head, 4, len(xb)); body = bytes(head) + xb + chunk[j:]
    xs = f'<?xml version="1.0" encoding="UTF-8"?>\n<VST3PluginState><IComponent>{K.juce_b64(body)}</IComponent></VST3PluginState>'.encode("utf8") + b"\x00"
    st = b"VC2!" + struct.pack("<I", len(xs)) + xs; _states[key] = st; return st


def state_key(patch, modwheel=None, rate=None):
    return (patch if modwheel is None else f"{patch}|mw={float(modwheel):.4f}") + (f"@{rate}" if rate else "")


def surge_engine(layer, notes, bpm, tag):
    """packs4.surge_engine for a layer with a "modwheel" (the patch's saved mod wheel position replaced)"""
    import numpy as np, packs4 as K
    from mido import Message
    p = K.surge_plugin()
    if layer["path"].startswith("wf:"):  # our own patch (wfpatch4), its LFO rate set from this piece's bpm
        import wfpatch4 as W
        name = layer["path"][3:]; key = W.state_key(name, bpm, layer.get("rate")); st = lambda: W.state(name, bpm, layer.get("rate"))
    else:
        key = state_key(layer["path"], layer.get("modwheel")); st = lambda: surge_state(layer["path"], layer.get("modwheel"))
    if K._tl.patch != key:
        p.raw_state = st(); K._tl.patch = key
        p([], duration=0.5, sample_rate=K.SR, num_channels=2, reset=False)  # let the patch load settle
    items = K.note_items(layer, notes, bpm); spt = 60 / bpm / K.TPB; out = None
    for ln in K.lanes(items, round(1.0 / spt)):
        msgs = []
        for it in ln:
            msgs += [Message("note_on", note=it["m"], velocity=it["v"], time=it["a"] * spt), Message("note_off", note=it["m"], velocity=0, time=it["e"] * spt)]
        dur = max(it["e"] for it in ln) * spt + 4.0
        x = np.asarray(p(sorted(msgs, key=lambda m: m.time), duration=dur, sample_rate=K.SR, num_channels=2, buffer_size=256, reset=False), dtype=np.float64).T
        g = K.gain_curve(ln, len(x), spt)
        if g is not None: x = x * g[:, None]
        out = K.addto(out, x)
    return K.trim(out) if out is not None else np.zeros((K.SR, 2))


# ---------- rendering a patched part ----------
DEFAULT = {}  # part -> its default layer table (play_theme4 fills it at import, after registering synth2)
PHRASE_V = "v2"
MATCH_MODE = os.environ.get("P4_PATCH_MATCH", "section")


def phrase(part):
    """the level-match phrase at 120 bpm, written the way the part is mostly used. synbass: sixteen eighths (accented legato on the
    beat, short off it) over four pitches, then a note held 2 beats. synth: eight eighths, two notes held 4 beats, four short stabs.
    synth2 and pad: eight offbeat stabs of a four-note chord, the chord held 4 beats, eight legato eighths. Middle of the range, vel 0.8."""
    import render_theme3 as R3
    lo, hi = (R3.midi(x) for x in R3.RANGE[part]); m = (lo + hi) // 2 if part != "synth2" else 60
    ps = [max(lo, min(hi, m + d)) for d in (-7, -3, 0, 4)]
    if part == "synbass":
        ns = [(part, ps[(i // 2) % 4], 0.5 * i, 0.5, 0.8, "accent" if i % 2 == 0 else "flat", "legato" if i % 2 == 0 else "short") for i in range(16)]
        return ns + [(part, m, 8.0, 2.0, 0.8, "flat", "legato")]
    if part == "synth":
        ns = [(part, ps[i % 4], 0.5 * i, 0.5, 0.8, "flat", "legato") for i in range(8)]
        ns += [(part, m, 4.0, 4.0, 0.8, "flat", "legato"), (part, max(lo, m - 5), 8.0, 4.0, 0.8, "flat", "legato")]
        return ns + [(part, ps[i % 4], 12.0 + i, 0.5, 0.8, "flat", "short") for i in range(4)]
    ch = [x for x in (m - 7, m - 3, m, m + 5) if lo <= x <= hi]
    ns = [(part, x, 0.5 + i, 0.5, 0.8, "flat", "short") for i in range(8) for x in ch]
    ns += [(part, x, 8.0, 4.0, 0.8, "flat", "legato") for x in ch]
    return ns + [(part, ps[i % 4], 12.0 + 0.5 * i, 0.5, 0.8, "flat", "legato") for i in range(8)]


def layer(part, e):
    import packs4 as K
    d = DEFAULT[part]["*"][0]; kw = {"velk": d.get("velk", 30)}
    if e.get("modwheel") is not None: kw.update(modwheel=e["modwheel"], engine=surge_engine)
    if e["patch"].startswith("wf:"): kw.update(engine=surge_engine, rate=e.get("rate"))
    return K.L("surge", e["patch"], **kw)


RAW_PARTS = ("synth", "synth2")
WF_BASS_SIDE_DB = -9.0


def wf_bass(part, e):
    """the patch is one of the bass family's (wfpatch4.BASS), not the older wf growls and wobbles"""
    import wfpatch4 as W
    p = str((e or {}).get("patch", ""))
    return part == "synbass" and p.startswith("wf:") and p[3:] in W.BASS


def wf_width(x, side_db=WF_BASS_SIDE_DB, lo=150.0, hi=4000.0):
    """x (stereo) with its side set to side_db of its mid, measured from lo to hi; the side is the mid above 250 Hz through a fixed
    18 ms decaying noise burst (diffuse, no comb), so it cancels when summed to mono only partly: it is quiet enough not to matter"""
    import numpy as np
    from scipy.signal import butter, sosfiltfilt, fftconvolve
    if x is None or x.ndim < 2 or len(x) < 4800: return x
    SR = 48000; m = (x[:, 0] + x[:, 1]) / 2
    r = np.random.default_rng(7); n = int(0.018 * SR); ir = r.standard_normal(n) * np.exp(-np.arange(n) / (0.005 * SR)); ir /= np.sqrt((ir ** 2).sum())
    s = fftconvolve(sosfiltfilt(butter(4, 250, "highpass", fs=SR, output="sos"), m), ir)[:len(m)]
    bp = butter(4, [lo, hi], "bandpass", fs=SR, output="sos"); em = float((sosfiltfilt(bp, m) ** 2).sum()) + 1e-30
    es = float((sosfiltfilt(bp, s) ** 2).sum()) + 1e-30; s = s * np.sqrt(10 ** (side_db / 10) * em / es)
    return np.stack([m + s, m - s], 1)


def render_on(table, part, notes, bpm, tag, kg, raw=False):
    """the part's notes through play_theme4's own chain (velocity gain, shelf, width) with K.INST[part] set to table; raw: without
    the shelf and the width forcing (Surge parts render on the main thread only, so swapping WIDTH here races with nothing)"""
    import packs4 as K, play_theme4 as P4
    saved = K.INST[part]; K.INST[part] = table; w = P4.WIDTH.get(part)
    if raw:
        kg = {k: v for k, v in kg.items() if k != "_shelf"}; P4.WIDTH.pop(part, None)
    try: return P4.BASE_PART_AUDIO4(part, notes, bpm, tag, kg)
    finally:
        K.INST[part] = saved
        if raw and w is not None: P4.WIDTH[part] = w


def _read_match():
    return json.load(open(MATCH)) if os.path.exists(MATCH) else {}


def match_db(part, e, kg):
    """the gain (dB) that sets the patch to the part's default patch: energy over PHRASE, both through the part's chain"""
    import play_theme4 as P4
    key = _mkey(part, e)
    with _lock: m = _read_match()
    if key in m: _mem[key] = m[key]["db"]; return m[key]["db"]
    en = lambda x: float((x.astype("float64") ** 2).sum()) + 1e-30
    ns = phrase(part); ref = render_on(DEFAULT[part], part, ns, 120, f"pm-ref-{part}", kg)
    x = render_on({"*": [layer(part, e)]}, part, ns, 120, f"pm-{part}", kg, raw=part in RAW_PARTS or wf_bass(part, e))
    import math
    g = round(10 * math.log10(en(ref) / en(x)), 2)
    with _lock:
        m = _read_match(); m[key] = {"db": g, "default": DEFAULT[part]["*"][0]["path"], "phrase": PHRASE_V}
        if P4.CAL_FROZEN: print(f"synths4: match frozen; {key} measured in memory, not saved", file=sys.stderr)
        else: json.dump(m, open(MATCH + ".tmp", "w"), indent=0, sort_keys=True); os.replace(MATCH + ".tmp", MATCH)
    _mem[key] = g
    return g


_mem = {}


def _mkey(part, e):
    return f"{part}|{state_key(e['patch'], e.get('modwheel'), e.get('rate'))}|{PHRASE_V}" + ("|raw" if part in RAW_PARTS else "")


def kweighted(x):
    """x through the BS.1770 K-weighting (pyloudnorm's two stages): what loudness counts"""
    import pyloudnorm as pyln
    for f in pyln.Meter(48000)._filters.values(): x = f.apply_filter(x.T).T if x.ndim > 1 else f.apply_filter(x)
    return x


def patched(part, notes, bpm, tag, kg, e, loud=False):
    """loud (per-note groups, and the per-note family, entries with "articulation", wherever they play): matched by K-weighted energy
    (loudness) instead of plain energy, since a sub-heavy default and a bright articulation at equal energy differ by up to 4 dB in
    loudness.
    An entry with an "anchor" (the r2 bass family, one instrument) takes the gain its anchor (grunt) gets on the same notes, not its
    own: every member shares the anchor's body (scene B), so its weight stays put when the mouth changes, and an open, bright mouth
    adds on top instead of pulling the body down"""
    loud = loud or bool(e.get("articulation"))
    def on(pe, tg):  # the patch's own render: raw for RAW_PARTS and the wf bass family, which gets its own width
        y = render_on({"*": [layer(part, pe)]}, part, notes, bpm, tg, kg, raw=part in RAW_PARTS or wf_bass(part, pe))
        return wf_width(y) if wf_bass(part, pe) else y
    x = on(e, f"{tag}-pt")
    a = e.get("anchor")
    if MATCH_MODE == "section":
        ref = render_on(DEFAULT[part], part, notes, bpm, f"{tag}-ptref", kg)
        y = x if not a else on(a, f"{tag}-ptanc")
        if loud: return x * (float((kweighted(ref) ** 2).sum()) / (float((kweighted(y) ** 2).sum()) + 1e-30)) ** 0.5
        return x * (float((ref ** 2).sum()) / (float((y ** 2).sum()) + 1e-30)) ** 0.5
    g = _mem.get(_mkey(part, a or e))
    if g is None: g = match_db(part, a or e, kg)
    return x * 10 ** (g / 20)


@contextlib.contextmanager
def section(p, sname):
    """inside: play_theme4 plays the section's patched parts on their patches (no-op where the section has none)"""
    sel = (p or {}).get(sname) or {}
    if not sel:
        yield
        return
    import play_theme4 as P4
    orig = P4.part_audio4
    duck = sel.get("_duck")
    def part_audio(part, notes, bpm, tag, kg=None):
        dk = duck if duck and part in duck["parts"] else None
        if part in sel and "per_note" in sel[part]:
            post = None if dk is None else (lambda x, ns, pe: duck_apply(x, ns, bpm, dk, (pe or {}).get("duck") == "gentle"))
            return per_note_audio(part, notes, bpm, tag, kg or {}, sel[part], orig, post)
        x = patched(part, notes, bpm, tag, kg or {}, sel[part]) if part in sel else orig(part, notes, bpm, tag, kg)
        if dk is not None: x = duck_apply(x, notes, bpm, dk, (sel.get(part) or {}).get("duck") == "gentle")
        return x
    P4.part_audio4 = part_audio
    try: yield
    finally: P4.part_audio4 = orig
