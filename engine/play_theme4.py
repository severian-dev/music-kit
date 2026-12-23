"""Plays theme3 files (render_theme3.py checks them) on the core sample packs (audio-r2/packs/PACKS.md): Sonatina Symphonic Orchestra for
strings, winds, brass and orchestral keys; Big Rusty, Virtuosity and VSCO 2 CE drums; Black and Blue bass; FreePats DI guitars through
Guitarix amps; Surge XT for pad, synth and synth bass; FluidSynth (play_theme3's soundfont) only where a part has nothing better
(organ, clap). The same theme JSON and the same outputs as play_theme3: each part rendered alone, set to a calibrated level (the same
reference note sounds equally loud on every part; cached in cal4.json) plus play_theme3's default mix (MIX), the writer's `levels`, pan
(PAN, `pan`) and reverb sends (WET), summed; loudness, page clips and exact loops exactly as play_theme3.render_all.
render_all(d, out, tempo, prefix) writes, per loop k:  <prefix>-loop<k>.wav  (the page clip: loop 1 has the opening before it; each loop
plays once and runs on two bars into its own start, so the seam is heard)  and  <prefix>-loop<k>-exact.wav (exactly one loop, tails wrapped),
plus <prefix>-check.json (per part: level in the mix, notes that did not sound; the mix's peak before mastering).
usage (tools venv):  audio-r2/packs/tools/.venv/bin/python play_theme4.py <theme.json> <out prefix>"""
import json, os, sys, threading
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import render_theme3 as R3, play_theme3 as P3, packs4 as K
import electro4 as E  # the electronic kit and effect hits (SPEC-DRUMS.md); a theme without them renders as before
SR = 48000; MIX, PAN, WET = P3.MIX, P3.PAN, P3.WET
DRUM_WET = 30  # play_theme3 sends the kit to its reverb on CC91 30
REV_K = 0.166  # FluidSynth's reverb at CC91 127, measured against pedalboard's Reverb with the same room (0.2), damping (0) and width (0.5)
# drum variant (env P4_DRUMS): "" as p4b (Big Rusty, Virtuosity, VSCO), "a" AVL kick and toms, "b" the punch treatment, "c" both.
# Each variant keeps its own calibration file, seeded with cal4.json's part entries (the band is the same in every variant).
DRUMS = ""; CAL = os.path.join(HERE, "cal4.json"); _cal_lock = threading.Lock()
HIT_KEYS = ("hit:", "shelf:", "vmap:", "vgain:")


# frozen calibration (env P4_CAL_FROZEN=1, as in a peer sandbox where engine/ is read-only): no cal file is ever written; entries
# missing from the file are measured in memory for this run only (slow: say so on stderr)
CAL_FROZEN = os.environ.get("P4_CAL_FROZEN", "") not in ("", "0")


def _read_cal():
    """the calibration in use: CAL, or for a drum variant without its own file yet, cal4.json's part entries (its seed)"""
    if os.path.exists(CAL): return json.load(open(CAL))
    base = os.path.join(HERE, "cal4.json")
    if DRUMS and os.path.exists(base): return {k: w for k, w in json.load(open(base)).items() if not k.startswith(HIT_KEYS)}
    return {}


def set_drums(v):
    global DRUMS, CAL
    DRUMS = v or ""; CAL = os.path.join(HERE, f"cal4-{DRUMS}.json" if DRUMS else "cal4.json")
    if DRUMS and not os.path.exists(CAL) and not CAL_FROZEN:
        json.dump(_read_cal(), open(CAL, "w"), indent=0, sort_keys=True)


set_drums(os.environ.get("P4_DRUMS", ""))


def art_key(t, art, beats, shape):
    if art == "legato":
        if shape == "accent" and "accent" in t: return "accent"
        if beats >= 1.5 and "long" in t: return "long"
        return "legato" if "legato" in t else "*"
    return art if art in t else ("legato" if "legato" in t else "*")


def pan(x, p):
    """balance pan, unity at the centre (as the calibration was measured there)"""
    th = (max(-1.0, min(1.0, p)) + 1) * np.pi / 4; return x * np.array([np.sqrt(2) * np.cos(th), np.sqrt(2) * np.sin(th)])


def part_audio4(part, notes, bpm, tag, kg=None):
    """one part, dry stereo, before pan and level; kg (keygains): gain per articulation key, "_vel" the velocity table and "_shelf"
    the top-end shelf (calibration). rgtr comes back already double-tracked hard left and right."""
    kg = kg or {}
    fin = lambda x: (lambda y: K.widen(y, WIDTH[part]) if part in WIDTH else y)(K.shelf(K.vel_gain(x, [n[1:] for n in notes], bpm, kg.get("_vel")), kg.get("_shelf", 0)))
    t = K.INST[part]; groups = {}
    for _, m, b, nbt, vel, shape, art in notes: groups.setdefault(art_key(t, art, nbt, shape), []).append((m, b, nbt, vel, shape, art))
    tag = f"{tag}-{part}"
    if part in ("lgtr", "rgtr", "cgtr"):
        ln = [(t[k][0], ns) for k, ns in sorted(groups.items())]; chain = t["*"][0]["chain"]
        if part != "rgtr": return fin(K.amp_engine(ln, bpm, tag, chain))
        # double-tracked as in play_theme3: two takes, the right one 14 ms late, a touch softer (and 4 cents sharp, so they don't comb)
        a = K.amp_engine(ln, bpm, tag + "-a", chain)
        sh = 0.014 * bpm / 60; ln2 = [(lay, [(m, b + sh, nbt, vel * 0.93, s, ar) for m, b, nbt, vel, s, ar in ns]) for lay, ns in ln]
        b = K.amp_engine(ln2, bpm, tag + "-b", chain, bend_cents=4.0); n = max(len(a), len(b)); out = np.zeros((n, 2))
        out[:len(a)] += pan(a, -0.75); out[:len(b)] += pan(b, 0.75); return fin(out)
    out = None
    for k, ns in sorted(groups.items()):
        for j, lay in enumerate(t[k]):
            tg = f"{tag}-{k}{j}"
            if lay["eng"] == "sfz": x = K.sfz_engine(lay, ns, bpm, tg)
            elif lay["eng"] == "surge": x = (lay.get("engine") or K.surge_engine)(lay, ns, bpm, tg)  # synths4: a patch with its mod wheel set
            elif lay["eng"] == "fluid": x = K.fluid_engine(lay["prog"], ns, bpm, tg)
            else: raise ValueError(lay)
            if lay.get("palm"): x = K.palm_shape(x, K.note_items(lay, ns, bpm), 60 / bpm / K.TPB)
            if lay.get("chain") == "bass": x = K.bass_chain(x)
            out = K.addto(out, x * 10 ** (lay["db"] / 20) * kg.get(k, 1.0))
    return fin(out) if out is not None else np.zeros((SR, 2))


BASE_PART_AUDIO4 = part_audio4  # sets4 and synths4 wrap part_audio4; synths4 renders a patched part on this one


def hit_audio4(kit, h, hits, bpm, tag, chokes=(), cal=None):
    """one drum hit's stem; cal: its velocity map ("vmap:<kit>:<hit>") and top-end shelf ("shelf:<kit>:<hit>") are applied"""
    if kit == "electro": return E.hit_audio(h, hits, bpm, chokes)  # electro4: synthesized, its own processing (kit from E.resolve)
    cal = cal or {}; x = K.hit_engine(K.kit_map(DRUMS)[kit][h], hits, bpm, f"{tag}-{kit}", kit, h, chokes, cal.get(f"vmap:{kit}:{h}"))
    if h == "openhat" and chokes and DRUMS.split("+")[0] in K.WHOLE_KITS: x = K.choke(x, hits, chokes, bpm)
    if K.treated(DRUMS): x = K.treat_hit(h, x)
    vg = [(v, min(g, VGAIN_MAX)) for v, g in cal.get(f"vgain:{kit}:{h}") or []]
    x = K.vel_gain(x, [(0, b, 0, v) for b, v in hits], bpm, vg)  # what the velocity map can't reach
    return K.shelf(x, cal.get(f"shelf:{kit}:{h}", 0))


REF = {"long": ("legato", 4.0, "swell", 2), "legato": ("legato", 0.5, "flat", 8), "accent": ("legato", 0.5, "accent", 8),
       "short": ("short", 0.5, "flat", 8), "pizz": ("pizz", 0.5, "flat", 8), "trem": ("trem", 4.0, "swell", 2),
       "palm": ("palm", 0.5, "flat", 8), "*": ("legato", 0.5, "flat", 8)}
VELS = [0.3, 0.45, 0.6, 0.8, 1.0]; HVELS = [round(0.1 + 0.05 * i, 2) for i in range(19)];
PART_SHELF = (-12.0, 8.0)  # a held note's top end understates some parts' (a synth's filter closes as it holds): boost at most 8 dB
CYMBALS = {"crash", "crash2", "china", "splash"}
NO_VEL_TABLE = {"synth"}
WIDTH = {"pad": 1.0, "synth": -0.5, "synbass": -6.0}
VGAIN_MAX = 3.0  # make-up gain above a hit's hardest velocity: at most 3 dB (play_theme3's crashes jump 7 dB from 0.95 to 1.0)
TRIM = {"synth": -2.0, "tbn": -0.5, "vln1|trem": 5.0, "vc|long": 2.5, "vc|trem": 3.0, "pad": 2.5, "timp": 5.5, "hit:room:openhat": -3.0, "cgtr": 5.0, "fl": 2.5, "vln2|legato": -3.0}
# synth2 (synths4.SYNTH2): a second synth part for layering, registered in the shared part tables here (play_theme3's MIX, PAN and
# WET are these dicts); the synth's chain without its width and trim, so a stacked patch keeps its own stereo width
import synths4 as S4
K.INST.setdefault("synth2", {"*": [K.L("surge", S4.SYNTH2["patch"], velk=S4.SYNTH2["velk"])]}); K.WHICH.setdefault("synth2", S4.SYNTH2["which"])
P3.P.setdefault("synth2", P3.P["synth"]); MIX.setdefault("synth2", S4.SYNTH2["mix_db"]); PAN.setdefault("synth2", S4.SYNTH2["pan"])
WET.setdefault("synth2", S4.SYNTH2["wet"]); NO_VEL_TABLE.add("synth2")
S4.DEFAULT.update({p: dict(K.INST[p]) for p in S4.SURGE_PARTS})
STAR_RUN = {"bass"}  # single-layer parts whose default layer is set by the run, not only the held note: bass lines are repeated
# eighths, and Black and Blue's sustain between them put it 7 to 8 dB over play_theme3's in both proof themes


def keygains(part, cal):
    """a part's articulation gains (with TRIM's per-articulation trims), its velocity table as "_vel" and top-end shelf as "_shelf" (dB)"""
    kg = {k.split("|")[1]: v for k, v in cal.items() if k.startswith(part + "|")}
    for k, t in TRIM.items():
        if k.startswith(part + "|"): a = k.split("|")[1]; kg[a] = kg.get(a, 1.0) * 10 ** (t / 20)
    return kg


def hit_gain(kit, h, cal):
    """a kit hit's calibrated gain with its TRIM ("hit:<kit>:<hit>")"""
    return cal[f"hit:{kit}:{h}"] * 10 ** (TRIM.get(f"hit:{kit}:{h}", 0.0) / 20)


def part_gain(part, cal):
    """a part's calibrated gain with its TRIM"""
    return cal[part] * 10 ** (TRIM.get(part, 0.0) / 20)


def calibration(parts, kithits):
    """everything measured against play_theme3's render of the same notes, computed for what is asked and cached in cal4.json:
    per part, a gain so a held mid-range note at vel 0.8 has RMS 0.05 (play_theme3's rule), a gain per articulation ("<part>|<key>")
    that keeps its level against the held note where play_theme3 has it, a velocity table ("<part>|_vel") and a top-end shelf
    ("<part>|_shelf"); per kit and hit, a gain, a shelf, a velocity map and make-up gain (see oneh)."""
    from concurrent.futures import ThreadPoolExecutor
    with _cal_lock: cal = _read_cal()
    cal3 = json.load(open(os.path.join(HERE, "cal3.json")))
    kithits = sorted({(E.resolve(k, h), h) for k, h in kithits})  # electro4: the kit each hit really plays from
    need = [p for p in parts if p not in cal]; needh = [kh for kh in kithits if f"hit:{kh[0]}:{kh[1]}" not in cal]
    rms = lambda x, w: float(np.sqrt(np.mean(x[:int(w * SR)] ** 2))) + 1e-12
    def one(p):
        # the held reference note at each of VELS, 4 s apart, softest first: one render each way
        lo, hi = R3.RANGE[p]; m = (R3.midi(lo) + R3.midi(hi)) // 2; vn = [(p, m, 8 * i, 2.0, v, "flat", "legato") for i, v in enumerate(VELS)]
        at = lambda x, i: x[i * 4 * SR:(i + 1) * 4 * SR]; i8 = VELS.index(0.8)
        s4 = part_audio4(p, vn, 120, "cal"); s3 = P3.part_audio(p, vn, 120, 0.0, "cal4"); base, b3 = at(s4, i8), at(s3, i8)
        sh = K.match_shelf(base[:2 * SR], K.top_db(b3[:2 * SR]), PART_SHELF); base = K.shelf(base, sh)
        # velocity: the difference in level (relative to vel 0.8) becomes a gain per note
        o3 = [20 * np.log10(rms(at(s3, i), 1.0)) for i in range(len(VELS))]; o4 = [20 * np.log10(rms(at(s4, i), 1.0)) for i in range(len(VELS))]
        vt = [(v, round((a - o3[i8]) - (b - o4[i8]), 2) if p not in NO_VEL_TABLE else 0.0) for v, a, b in zip(VELS, o3, o4)]; kg0 = {"_shelf": sh, "_vel": vt}
        out = [(p, 0.05 / rms(base, 1.0)), (f"{p}|_shelf", sh), (f"{p}|_vel", vt)]
        if p in ("lgtr", "rgtr", "cgtr"): return out  # amp parts: a gain before the amp barely moves its output
        lo_, hi_ = R3.midi(lo), R3.midi(hi); pitches = [max(lo_, min(hi_, m + d)) for d in (-7, -3, 0, 4)]
        for k in K.INST[p]:
            if k not in REF or (k == "*" and p not in STAR_RUN): continue
            art, beats, shape, n_ = REF[k]
            if (art == "pizz" or art == "trem") and p not in R3.STRINGS: continue
            n = [(p, pitches[i % 4], i * beats, beats, 0.8, shape, art) for i in range(n_)]; w = n_ * beats * 0.5
            x4 = part_audio4(p, n, 120, "cal", kg0); x3 = P3.part_audio(p, n, 120, 0.0, "cal4")
            out.append((f"{p}|{k}", (rms(x3, w) / rms(b3, 1.0)) / (rms(x4, w) / rms(base, 1.0))))  # base: shelved, as x4
        return out
    def oneh(kh):
        """a hit matches play_theme3's same hit (its kit, its calibration) in RMS over its first 0.5 s at vel 0.8: these samples have
        sharper transients than the soundfont's, so play_theme3's equal-peak rule alone would leave them 5 to 20 dB quieter. Its top
        end gets play_theme3's share above 6 kHz (a shelf), and a velocity map makes it follow velocity as play_theme3's does. One
        render each way: the hit at each of HVELS, 6 s apart, softest first."""
        if kh[0] == "electro": return E.cal_entries(kh[1])  # electro4: a gain only (its own level rule and velocity curve)
        mid = f"{K.TMP}/cal3-{kh[0]}-{kh[1]}-{os.getpid()}-{threading.get_ident()}.mid"; os.makedirs(K.TMP, exist_ok=True)
        P3.midi_file([(R3.HITS[kh[1]], 12 * i, v) for i, v in enumerate(HVELS)], mid, 120, 0, 30, drum_kit=R3.KITS[kh[0]])
        s3 = P3.synth(mid, mid + ".wav") * cal3["hit:" + kh[1]]; s4 = hit_audio4(kh[0], kh[1], [(12 * i, v) for i, v in enumerate(HVELS)], 120, "cal")
        at = lambda y, i: y[i * 6 * SR:(i + 1) * 6 * SR]; i8 = HVELS.index(0.8); x3, x = at(s3, i8), at(s4, i8)
        w = 6.0 if kh[1] in CYMBALS else 0.5  # a cymbal's level is mostly its ring: its whole slot
        sh = K.match_shelf(x[:SR], K.top_db(x3[:SR])); x = K.shelf(x, sh)
        o3 = [20 * np.log10(rms(at(s3, i), w)) for i in range(len(HVELS))]; o4 = [20 * np.log10(rms(at(s4, i), w)) for i in range(len(HVELS))]
        r3 = [a - o3[i8] for a in o3]
        # velocity layers are steps: each written velocity plays at the MIDI velocity whose level is nearest play_theme3's for it,
        # and a gain makes up the rest (all of it where even the softest or hardest velocity can't get there)
        r4 = [b - o4[i8] for b in o4]; pick = [min(range(len(HVELS)), key=lambda j: abs(r4[j] - t)) for t in r3]
        vm = [(v, HVELS[j]) for v, j in zip(HVELS, pick)]; vg = [(v, round(float(t - r4[j]), 2)) for v, t, j in zip(HVELS, r3, pick)]
        return [(f"hit:{kh[0]}:{kh[1]}", rms(x3, w) / rms(x, w)), (f"shelf:{kh[0]}:{kh[1]}", sh), (f"vmap:{kh[0]}:{kh[1]}", vm)] + \
            [(f"vgain:{kh[0]}:{kh[1]}", vg)]
    if need or needh:
        with ThreadPoolExecutor(4) as ex:
            fut = [ex.submit(one, p) for p in need if not K.uses_surge(p)] + [ex.submit(oneh, kh) for kh in needh]
            got = [g for p in need if K.uses_surge(p) for g in one(p)] + [g for f in fut for g in f.result()]
        with _cal_lock:
            cal = _read_cal(); cal.update(dict(got))
            if CAL_FROZEN: print(f"play_theme4: calibration frozen; measured in memory, not saved: {sorted(dict(got))}", file=sys.stderr)
            else: json.dump(cal, open(CAL, "w"), indent=0, sort_keys=True)
    return cal


def level_db(x, span=None):
    """a stem's level: its energy over span samples (the section's length, so a short stem and one with a long ring compare fairly),
    or its RMS when no span is given"""
    return round(10 * np.log10(float(np.sum(x ** 2)) / ((span or len(x)) * (x.shape[1] if x.ndim > 1 else 1)) + 1e-18), 1)


def note_check(x, notes, bpm, name, span=None):
    """per part: its level (level_db over span), and notes whose first 0.25 s (or less) carries almost nothing: more than 40 dB under the part's loudest onset
    and no rise over the 50 ms before"""
    spb = 60 / bpm; rms = lambda s: float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0; on = []
    for n in notes:
        a = int(n[2] * spb * SR); w = int(min(n[3] * spb, 0.25) * SR); on.append((n, rms(x[a:a + max(w, 240)]), rms(x[max(0, a - 2400):a])))
    top = max([o[1] for o in on] + [1e-9]); quiet = [o for o in on if o[1] < top * 0.01 and o[1] < 1.4 * o[2] + 1e-7]
    return {"level_db": level_db(x, span), "notes": len(notes), "silent": len(quiet),
            "silent_examples": [{"pitch": int(o[0][1]), "beat": round(o[0][2], 2), "art": o[0][6]} for o in quiet[:5]]}


# kit bus gain per drum variant (dB): sets each variant's kit at p4b's level against the band (measured with drums4.py)
DRUM_BUS_DB = {"": 0.0, "a": 0.0, "b": 0.0, "c": 0.0}


def kit_bus(bus):
    """the summed kit: the punch treatment's bus stage in variants b and c, and the variant's level"""
    if K.treated(DRUMS) and np.abs(bus).max() > 0: bus = K.drum_bus(bus)
    return bus * 10 ** (DRUM_BUS_DB.get(DRUMS, 0.0) / 20)


def section_audio(notes, drums, kit, bpm, levels, pans, cal, tag, check=None, span=None, stems=None, mix=None):
    """one pass of a section, tails included; check (a dict) gets per-part levels (over span samples) and silent notes; stems (a
    dict, for stems_p5.py) gets each part's and hit's dry stem after level and pan with its reverb send factor, name -> (y, send),
    and the kit bus before and after kit_bus, "_bus" -> (in, out). The mix returned is the same with or without it.
    mix (mix4.SectionMix, or any callable with its signature): the mix layer. It gets the dry stems after level, before pan: parts
    {name: (stereo, default pan or None, default reverb send factor)} and hits {hit: stereo}, plus kit_bus and the kit's send factor,
    and what it returns is returned (mix4: a loop section comes back as one exact loop, tails wrapped). mix=None: today's mix,
    unchanged."""
    import pedalboard as pb
    from concurrent.futures import ThreadPoolExecutor
    db = lambda v: 10 ** (v / 20); jobs = []
    for part in sorted({n[0] for n in notes}):
        pn = max(-1.0, min(1.0, float(pans.get(part, PAN[part])))); g = part_gain(part, cal) * db(MIX[part] + max(-24, min(6, levels.get(part, 0))))
        pns = [n for n in notes if n[0] == part]
        jobs.append((part, g, None if part == "rgtr" else pn, WET.get(part, 60), pns, lambda part=part, pns=pns: part_audio4(part, pns, bpm, tag, keygains(part, cal))))
    hh = {x[0] for x in drums}
    for h in sorted(hh):
        hits = [(b, v) for hx, b, v in drums if hx == h]; ch = [b for hx, b, v in drums if hx in ("hat", "pedalhat")] if h == "openhat" else []
        kh = E.resolve(kit, h)  # electro4: electro's own hits, the standard kit's for the rest; new hits are electro's in any kit
        g = hit_gain(kh, h, cal) * db(MIX["drums"] + max(-24, min(6, levels.get(h, 0))))
        jobs.append(("hit:" + h, g, 0.0, DRUM_WET, None, lambda h=h, hits=hits, ch=ch, kh=kh: hit_audio4(kh, h, hits, bpm, tag, ch, cal)))
    main = lambda j: not j[0].startswith("hit:") and K.uses_surge(j[0])  # Surge XT renders on the main thread, the rest in the pool meanwhile
    with ThreadPoolExecutor(4) as ex:
        fut = {i: ex.submit(j[5]) for i, j in enumerate(jobs) if not main(j)}; mine = {i: j[5]() for i, j in enumerate(jobs) if main(j)}
        outs = [mine[i] if i in mine else fut[i].result() for i in range(len(jobs))]
    if mix is not None:
        parts, hits = {}, {}
        for (name, g, pn, wet, pns, _), x in zip(jobs, outs):
            if check is not None:
                y = (x if pn is None else pan(x, pn)) * g
                check[name] = note_check(y, pns, bpm, name, span) if pns is not None else {"level_db": level_db(y, span)}
            if name.startswith("hit:"): hits[name[4:]] = x * g
            else: parts[name] = (x * g, pn, wet / 127 * REV_K)
        if check is not None and hits:
            bn = max(len(x) for x in hits.values()); b = np.zeros((bn, 2))
            for x in hits.values(): b[:len(x)] += x
            check["_kit"] = {"level_db": level_db(kit_bus(b), span)}
        return mix(parts, hits, kit_bus, DRUM_WET / 127 * REV_K)
    n = max([len(x) for x in outs] + [SR]) + 3 * SR; dry = np.zeros((n, 2)); send = np.zeros((n, 2)); bus = np.zeros((n, 2))
    for (name, g, pn, wet, pns, _), x in zip(jobs, outs):
        y = (x if pn is None else pan(x, pn)) * g
        if name.startswith("hit:"): bus[:len(y)] += y
        else: dry[:len(y)] += y; send[:len(y)] += y * (wet / 127 * REV_K)
        if stems is not None: stems[name] = (y, wet / 127 * REV_K)  # hits: DRUM_WET, sent from the bus
        if check is not None and pns is not None: check[name] = note_check(y, pns, bpm, name, span)
        elif check is not None: check[name] = {"level_db": level_db(y, span)}
    bus_in = bus.copy() if stems is not None else None
    bus = kit_bus(bus); dry += bus; send += bus * (DRUM_WET / 127 * REV_K)
    if stems is not None: stems["_bus"] = (bus_in, bus)
    if check is not None and hh: check["_kit"] = {"level_db": level_db(bus, span)}
    rv = pb.Reverb(room_size=0.2, damping=0.0, wet_level=1.0, dry_level=0.0, width=0.5)
    st = dry + rv(np.ascontiguousarray(send.T.astype(np.float32)), SR).T.astype(np.float64)
    nz = np.nonzero(np.abs(st).max(1) > 1e-6)[0]; return st[:max(SR, (nz[-1] + 1) if len(nz) else SR)]


def loop_limit(ex, ceiling=0.95, look=0.005, release=0.08):
    """an exact loop that would pass the ceiling is limited (play_theme3 would clip it at 0.99): the gain each peak needs, held over a
    5 ms look-ahead window and recovering over 80 ms, all computed around the loop (wrapped), so it still loops seamlessly"""
    from scipy.ndimage import minimum_filter1d
    from scipy.signal import lfilter
    pk = np.abs(ex).max(1)
    if pk.max() <= ceiling: return ex
    g = np.minimum(1.0, ceiling / np.maximum(pk, 1e-12)); w = int(look * SR) * 2 + 1
    g = minimum_filter1d(g, w, mode="wrap", origin=0)
    a = np.exp(-1 / (release * SR)); g3 = np.concatenate([g, g, g])
    # release: the gain rises back slowly but falls at once (a running minimum against a one-pole recovery), over three copies
    out = np.empty_like(g3); cur = 1.0
    for i in range(len(g3)):
        cur = g3[i] if g3[i] < cur else a * cur + (1 - a) * g3[i]; out[i] = cur
    g = out[len(ex):2 * len(ex)]; g = minimum_filter1d(g, int(0.001 * SR) + 1, mode="wrap")
    return np.clip(ex * g[:, None], -ceiling, ceiling)


def render_all_mixed(d, out, tempo, prefix, mix):
    """render_all with a mix.json (mix4, SPEC-MIX.md): the same files. Every section's stems are rendered, the theme's neutral master
    gain found (empty mix), then the mix applied at that scale and mastered (mix4.master). remix4.py does the same from a stem cache."""
    import soundfile as sf, mix4
    bpm, bpb = tempo; bar = int(round(bpb * 60 / bpm * SR)); lv = d.get("levels", {}); pn = d.get("pan", {}); mix = mix4.load(mix)
    cal = calibration(sorted({n[0] for v in out.values() for n in v[0]}), sorted({(v[3].get("kit", "standard"), x[0]) for v in out.values() for x in v[1]}))
    tag = os.path.basename(prefix); check = {"engines": {p: K.WHICH[p] for p in sorted({n[0] for v in out.values() for n in v[0]})}, "sections": {}, "mix": mix}
    stems, info = {}, {}
    plan = S4.plan(d)  # synth patch choice (None: the theme names none)
    for name, (notes, drums, nb, s) in out.items():
        c = {}
        with S4.section(plan, name):
            stems[name] = section_audio(notes, drums, s.get("kit", "standard"), bpm, lv, pn, cal, tag, c, nb * bar, mix=lambda p, h, kb, ks: (p, h, ks))
        info[name] = (nb * bar if name != "opening" else None); check["sections"][name] = c
    sm = lambda m, name, sc: mix4.SectionMix(m, name, info[name], bar, bpm, scale=sc)(stems[name][0], stems[name][1], kit_bus, stems[name][2])
    _, i0 = mix4.master({k: (sm({}, k, 1.0), info[k] is not None) for k in out}, {}); g0 = 10 ** (i0["gain_db"] / 20)
    A, mi = mix4.master({k: (sm(mix, k, g0), info[k] is not None) for k in out}, mix)
    loops = [k for k in out if k != "opening"]; op = A["opening"]; files = {}
    for i, k in enumerate(loops, 1):
        ex = A[k]; L = len(ex); sf.write(f"{prefix}-loop{i}-exact.wav", ex, SR, subtype="PCM_24")
        o = out["opening"][2] * bar if i == 1 else 0; n = o + L + 2 * bar; st = np.zeros((max(n, len(op)), 2))
        if i == 1: st[:len(op)] += op
        st[o:o + L] += ex; st[o + L:n] += ex[:2 * bar]; st = st[:n]; st[-bar:] *= np.linspace(1, 0, bar)[:, None]
        sf.write(f"{prefix}-loop{i}.wav", np.clip(st, -0.99, 0.99), SR, subtype="PCM_24")
        files[k] = {"clip": f"{prefix}-loop{i}.wav", "seconds": round(n / SR, 1), "lufs": round(mix4.lufs(st), 1), "pass_lufs": round(mix4.lufs(ex), 1)}
        check["sections"][k]["_exact_peak"] = round(float(np.abs(ex).max()), 3)
    check["master_gain_db"] = round(i0["gain_db"] + mi["gain_db"], 2); check["neutral_gain_db"] = i0["gain_db"]
    json.dump(check, open(f"{prefix}-check.json", "w"), indent=1); return files


def render_all(d, out, tempo, prefix, mix=None):
    if mix is not None: return render_all_mixed(d, out, tempo, prefix, mix)
    import pyloudnorm as pyln, soundfile as sf, loopmaster as R2
    bpm, bpb = tempo; bar = int(round(bpb * 60 / bpm * SR)); lv = d.get("levels", {}); pn = d.get("pan", {}); m = pyln.Meter(SR)
    cal = calibration(sorted({n[0] for v in out.values() for n in v[0]}), sorted({(v[3].get("kit", "standard"), x[0]) for v in out.values() for x in v[1]}))
    tag = os.path.basename(prefix); A = {}; check = {"engines": {p: K.WHICH[p] for p in sorted({n[0] for v in out.values() for n in v[0]})}, "sections": {}}
    plan = S4.plan(d)  # synth patch choice (None: the theme names none)
    for name, (notes, drums, nb, s) in out.items():
        c = {}
        with S4.section(plan, name): A[name] = (section_audio(notes, drums, s.get("kit", "standard"), bpm, lv, pn, cal, tag, c, nb * bar), nb)
        c["_mix_peak_before_master"] = round(float(np.abs(A[name][0]).max()), 3); check["sections"][name] = c
    loops = [k for k in out if k != "opening"]; op, ob = A["opening"]
    loud = {k: m.integrated_loudness(A[k][0][:A[k][1] * bar]) for k in loops}; gain = 10 ** ((-14 - max(loud.values())) / 20); files = {}
    for i, k in enumerate(loops, 1):
        a, nb = A[k]; L = nb * bar
        if len(a) < L + bar: a = np.concatenate([a, np.zeros((L + bar - len(a), 2))])
        # exact loop: one pass with the tails of the pass before wrapped in
        ex = np.zeros((L, 2)); ex += a[:L]; tail = a[L:2 * L]; ex[:len(tail)] += tail
        sf.write(f"{prefix}-loop{i}-exact.wav", np.clip(loop_limit(ex * gain), -0.99, 0.99), SR, subtype="PCM_24")
        o = ob * bar if i == 1 else 0; n = o + L + 2 * bar; st = np.zeros((n + 2 * SR, 2))
        if i == 1: st[:min(len(op), len(st))] += op[:len(st)]
        for off in (o, o + L):
            e = min(len(st), off + len(a)); st[off:e] += a[:e - off]
        st = st[:n]; st[-bar:] *= np.linspace(1, 0, bar)[:, None]
        secs, lufs, _ = R2.master(st, f"{prefix}-loop{i}.wav", gain); files[k] = {"clip": f"{prefix}-loop{i}.wav", "seconds": secs, "lufs": lufs, "pass_lufs": round(loud[k] + 20 * np.log10(gain), 1)}
        check["sections"][k]["_exact_peak"] = round(float(np.abs(ex * gain).max()), 3)
    check["master_gain_db"] = round(20 * np.log10(gain), 2); json.dump(check, open(f"{prefix}-check.json", "w"), indent=1)
    return files



# voices (voices4, SPEC-VOICES.md): the choir and vox parts, registered in the shared part tables; calibration gets vox's gain in
# memory. A theme without them renders as before.
import voices4 as V4
calibration = V4.install(sys.modules[__name__])


# riff (riff4, SPEC-RIFF-ORCH.md): the distorted midrange riff, lead and chord part, registered in the shared part tables; its gain is
# set in memory. A theme without it renders as before.
import riff4 as RF4
calibration = RF4.install(sys.modules[__name__])


# orchestra additions (orch4, SPEC-RIFF-ORCH.md): the `stab` art on strings, horns, trombones, tuba and bassoons, and the picc, xylo and
# marimba parts; their gains in memory. A theme without them renders as before.
import orch4 as OR4
calibration = OR4.install(sys.modules[__name__])


import orch5 as OR5
calibration = OR5.install(sys.modules[__name__])


import gaps5 as GP5
calibration = GP5.install(sys.modules[__name__])


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda k: a[a.index(k) + 1] if k in a else None
    d, out, res, tempo = R3.load(a[0])
    if res["error_count"]: print(json.dumps(res, indent=1)); sys.exit(1)
    import contextlib
    if opt("--mix"):
        import check_mix
        errs, _ = check_mix.check(json.load(open(opt("--mix"))), a[0])
        if errs: print("\n".join(errs)); sys.exit(1)
    with (__import__("sets4").use(opt("--set")) if opt("--set") else contextlib.nullcontext()):
        f = render_all(d, out, tempo, a[1], opt("--mix")); print(json.dumps(f, indent=1))
