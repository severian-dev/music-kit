"""Fast remix from cached stems: renders each section's dry part stems once (play_theme4 on an instrument set, sets4), caches them,
then applies a mix.json (mix4, SPEC-MIX.md) and writes the mix. A notes or instrument change re-renders (1 to 2 min a section); a mix
change only remixes.
Cache: <cache>/<key>/ with meta.json and <section>/<part>.flac (24-bit; mono where both channels are equal; silent stems skipped).
The key is the theme file's hash, the set, play_theme4's tuning tables (MIX, PAN, WET, TRIM, WIDTH, ...), STEM_VERSION and the
hashes of packs4.py and sets4.py. Delete the folder after a calibration change (engine/cal4*.json) or bump STEM_VERSION after a
change to how play_theme4 renders a part. Cache root: env P4_MIXCACHE, default .cache/ in the kit's folder.
Stems are stored before pan, after level (calibration, MIX, the theme's `levels`), at the pre-master scale; the theme's neutral
master gain (empty mix, loudest loop at -14 LUFS) is stored with them and applied first, so levels and thresholds in mix.json read
in the final mix's dBFS.
Writes <out>/<section>-exact.wav (one exact loop, 24-bit; the opening: its one pass), <out>/<section>.mp3 (two passes, so the
seam is heard; the opening once) and <out>/remix.json (timings, gains, per-section LUFS and peaks).
usage (tools venv):  remix4.py <theme.json> <mix.json | -> <out dir> [--set main|p4b] [--sections verse,chorus] [--no-mp3]
                     remix4.py <theme.json> --build [--set ...]      (stems only)"""
import hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
T = os.path.dirname(HERE)
import render_theme3 as R3, play_theme4 as P4, sets4, mix4, synths4, voices4, riff4, orch4
SR = P4.SR; STEM_VERSION = 1
CACHE = os.environ.get("P4_MIXCACHE") or f"{T}/.cache"


def slug(sname):
    if sname == "opening": return "opening"
    s = sname.split("(")[-1].rstrip(")").strip() if "(" in sname else sname
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in s.lower()) or sname.replace(" ", "")


def file_hash(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def cache_key(theme, setname):
    """theme bytes, the set, STEM_VERSION (bump it after a change to how play_theme4 renders a part), play_theme4's tuning tables,
    and packs4.py and sets4.py as files"""
    h = hashlib.sha256(); h.update(open(theme, "rb").read()); h.update(sets4.fingerprint(setname).encode()); h.update(str(STEM_VERSION).encode())
    # synths4 (patch choice, synth2): a theme that uses neither hashes exactly as before synth2 was registered in the tables
    d = json.load(open(theme)); plan = synths4.plan(d); s2 = synths4.uses_synth2(d)
    vo = voices4.uses(d)  # voices (voices4): a theme without choir or vox hashes exactly as before they were registered
    ri = riff4.uses(d)  # riff (riff4): a theme without it hashes exactly as before it was registered
    oc = orch4.uses(d)  # orch4 (stab, picc, xylo, marimba): likewise
    gp = P4.GP5.uses(d)  # gaps5 (ngtr, vlnsolo, vcsolo, its hits): a theme without them hashes exactly as before they were registered
    keep = lambda k: (s2 or k != "synth2") and (vo or k.split("|")[0] not in voices4.PARTS) and (ri or k.split("|")[0] not in riff4.PARTS) and \
        (oc or k.split("|")[0] not in orch4.PARTS) and (gp or k.split("|")[0] not in P4.GP5.PARTS)
    h.update(repr([sorted((k, v) for k, v in t.items() if keep(k)) for t in (P4.MIX, P4.PAN, P4.WET, P4.TRIM, P4.WIDTH, P4.DRUM_BUS_DB)] +
                  [sorted(x for x in P4.NO_VEL_TABLE if keep(x)), P4.REV_K, P4.DRUM_WET]).encode())
    for f in ("packs4.py", "sets4.py"): h.update(file_hash(os.path.join(HERE, f)).encode())
    if plan or s2: h.update(synths4.fingerprint(plan).encode())
    if vo: h.update(voices4.fingerprint().encode())
    if ri: h.update(riff4.fingerprint().encode())
    if oc: h.update(orch4.fingerprint().encode())
    if P4.E.theme_uses(d): h.update(file_hash(os.path.join(HERE, "electro4.py")).encode())  # electro kit or new hits (electro4)
    if P4.E.theme_uses(d) and any(r[0] in P4.E._F5.FX for k, v in d.items() if k in ("opening", "loops") for sec in (v if k == "loops" else [v]) for r in sec.get("drums", [])):
        h.update(file_hash(os.path.join(HERE, "fxsounds5.py")).encode())
    if P4.OR5.uses(d): h.update(P4.OR5.fingerprint().encode())
    if gp: h.update(P4.GP5.fingerprint().encode())
    if P4.E.theme_uses(d) and any(r[0] in P4.E._D5.HITS for k, v in d.items() if k in ("opening", "loops") for sec in (v if k == "loops" else [v]) for r in sec.get("drums", [])):
        h.update(file_hash(os.path.join(HERE, "drums5.py")).encode())
    base = os.path.splitext(os.path.basename(theme))[0]; parent = os.path.basename(os.path.dirname(os.path.abspath(theme)))
    return f"{parent}-{base}-{setname}-{h.hexdigest()[:12]}"


class Capture:
    """a section_audio mix that saves the stems instead of mixing (returns None)"""

    def __init__(self, d, ex):
        self.d, self.ex, self.meta, self.futs = d, ex, {"parts": {}, "hits": {}}, []
        os.makedirs(d, exist_ok=True)

    def save(self, kind, name, x, extra):
        import soundfile as sf
        x = np.asarray(x, dtype=np.float64)
        nz = np.nonzero(np.abs(x).max(1) > 1e-7)[0]
        if not len(nz): return
        x = x[:nz[-1] + 1]; mono = bool(np.array_equal(x[:, 0], x[:, 1])); pk = float(np.abs(x).max()); sc = max(1.0, pk / 0.98)
        fn = name.replace(":", "_") + ".flac"; y = (x[:, :1] if mono else x) / sc
        self.meta[kind][name] = {"file": fn, "scale": sc, "mono": mono, "samples": len(x), **extra}
        self.futs.append(self.ex.submit(sf.write, f"{self.d}/{fn}", y, SR, subtype="PCM_24"))

    def __call__(self, parts, hits, kit_bus, kit_send):
        for name, (x, pn, send) in parts.items(): self.save("parts", name, x, {"pan": pn, "send": send})
        for h, x in hits.items(): self.save("hits", h, x, {})
        self.meta["kit_send"] = kit_send
        return None


def build(theme, setname, root=CACHE, log=print):
    """renders and caches every section's stems; returns the cache folder"""
    key = cache_key(theme, setname); d = f"{root}/{key}"
    if os.path.exists(f"{d}/meta.json"): return d
    t0 = time.time(); d0, out, res, (bpm, bpb) = R3.load(theme)
    if res["error_count"]: raise SystemExit(json.dumps(res, indent=1))
    plan = synths4.plan(d0)  # synth patch choice per section (None: the theme names none)
    bar = int(round(bpb * 60 / bpm * SR)); lv, pn = d0.get("levels", {}), d0.get("pan", {}); meta = {"theme": os.path.abspath(theme), "set": setname,
        "set_label": sets4.LABELS.get(setname, setname), "bpm": bpm, "beats_per_bar": bpb, "bar": bar, "sections": {}, "stem_version": STEM_VERSION}
    if plan: meta["patches"] = {k: {p: e["id"] for p, e in v.items()} for k, v in plan.items()}
    os.makedirs(d + ".part", exist_ok=True)
    with sets4.use(setname), ThreadPoolExecutor(4) as ex:
        meta["drums"] = P4.DRUMS
        cal = P4.calibration(sorted({n[0] for v in out.values() for n in v[0]}), sorted({(v[3].get("kit", "standard"), x[0]) for v in out.values() for x in v[1]}))
        for sname, (notes, drums, nb, s) in out.items():
            ts = time.time(); sl = slug(sname); cap = Capture(f"{d}.part/{sl}", ex); c = {}
            with synths4.section(plan, sname):
                P4.section_audio(notes, drums, s.get("kit", "standard"), bpm, lv, pn, cal, f"mix-{key[:20]}-{sl}", c, nb * bar, mix=cap)
            for f in cap.futs: f.result()
            meta["sections"][sname] = {"slug": sl, "bars": nb, "L": nb * bar, "loop": sname != "opening", "kit": s.get("kit", "standard"),
                                       **cap.meta, "check": c, "render_s": round(time.time() - ts, 1)}
            log(f"remix4: rendered {sname} in {time.time() - ts:.0f} s")
    os.replace(d + ".part", d) if not os.path.exists(d) else None
    meta["render_s"] = round(time.time() - t0, 1); json.dump(meta, open(f"{d}/meta.json.tmp", "w"), indent=1)
    stems = load_stems(d, meta)
    with sets4.use(setname):
        pre = {s: (mix4.SectionMix({}, s, m["L"] if m["loop"] else None, bar, bpm)(*stems[s], P4.kit_bus, meta["sections"][s].get("kit_send", 0.0)), m["loop"])
               for s, m in meta["sections"].items()}
    _, info = mix4.master(pre, {}); meta["neutral_gain_db"] = info["gain_db"]
    json.dump(meta, open(f"{d}/meta.json.tmp", "w"), indent=1); os.replace(f"{d}/meta.json.tmp", f"{d}/meta.json")
    return d


def load_stems(d, meta, only=None):
    """{sname: (parts, hits)} from the cache, as section_audio hands them to a mix"""
    import soundfile as sf
    def rd(sl, e):
        x = sf.read(f"{d}/{sl}/{e['file']}", dtype="float64", always_2d=True)[0] * e["scale"]
        return np.repeat(x, 2, 1) if e["mono"] else x
    jobs = {}
    with ThreadPoolExecutor(6) as ex:
        for s, m in meta["sections"].items():
            if only and s not in only: continue
            for name, e in m["parts"].items(): jobs[(s, "p", name)] = ex.submit(rd, m["slug"], e)
            for name, e in m["hits"].items(): jobs[(s, "h", name)] = ex.submit(rd, m["slug"], e)
        got = {k: f.result() for k, f in jobs.items()}
    out = {}
    for s, m in meta["sections"].items():
        if only and s not in only: continue
        parts = {n: (got[(s, "p", n)], e["pan"], e["send"]) for n, e in m["parts"].items()}
        hits = {n: got[(s, "h", n)] for n in m["hits"]}; out[s] = (parts, hits)
    return out


def remix(theme, mix, setname=sets4.DEFAULT, only=None, detail=False, root=CACHE, log=print):
    """returns (meta, {sname: SectionMix}, {sname: premaster}, {sname: final}, master info, timings)"""
    mix = mix4.load(mix); d = build(theme, setname, root, log); meta = json.load(open(f"{d}/meta.json"))
    t0 = time.time(); stems = load_stems(d, meta, only); t_load = time.time() - t0
    g0 = 10 ** (meta["neutral_gain_db"] / 20); sm, pre, tm = {}, {}, {}
    with sets4.use(setname):
        for s, (parts, hits) in stems.items():
            m = meta["sections"][s]; ts = time.time()
            sm[s] = mix4.SectionMix(mix, s, m["L"] if m["loop"] else None, meta["bar"], meta["bpm"], scale=g0, detail=detail)
            pre[s] = sm[s](parts, hits, P4.kit_bus, m.get("kit_send", 0.0)); tm[s] = time.time() - ts
    ts = time.time(); final, info = mix4.master({s: (pre[s], meta["sections"][s]["loop"]) for s in pre}, mix); t_master = time.time() - ts
    return meta, sm, pre, final, info, {"load_s": round(t_load, 2), "sections_s": {s: round(v, 2) for s, v in tm.items()}, "master_s": round(t_master, 2)}


def mp3(x, path, passes=1, bitrate="192k", mono=False):
    """an mp3 from float audio through ffmpeg (stdin, no temp file); passes=2 plays the loop twice"""
    y = np.concatenate([x] * passes) if passes > 1 else x
    if mono: y = y.mean(1, keepdims=True)
    raw = np.ascontiguousarray(np.clip(y, -1, 1).astype("<f4")).tobytes()
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(y.shape[1]), "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", bitrate, path], input=raw, check=True)


def true_peak_db(x):
    from scipy.signal import resample_poly
    return round(20 * np.log10(float(np.abs(resample_poly(x, 4, 1, axis=0)).max()) + 1e-12), 2)


def main():
    import soundfile as sf
    a = sys.argv[1:]; opt = lambda k, dflt=None: a[a.index(k) + 1] if k in a else dflt
    setname = opt("--set", sets4.DEFAULT); theme = a[0]
    if "--build" in a: print(build(theme, setname)); return
    mixp, out = a[1], a[2]; only = None
    if opt("--sections"):
        want = opt("--sections").split(","); _, o, _, _ = R3.load(theme); only = [s for s in o if slug(s) in want or s in want]
    if mixp != "-":
        import check_mix
        errs, warns = check_mix.check(json.load(open(mixp)), theme)
        for w in warns: print("warning:", w, file=sys.stderr)
        if errs: print("\n".join(errs), file=sys.stderr); sys.exit(1)
    t0 = time.time(); meta, sm, pre, final, info, tm = remix(theme, mixp, setname, only)
    t_mix = time.time() - t0; os.makedirs(out, exist_ok=True); rep = {"theme": theme, "mix": mixp, "set": setname, "master": {k: v for k, v in info.items() if k.endswith("_db")},
                                                                   "timings": tm, "sections": {}}
    for s, y in final.items():
        sl = meta["sections"][s]["slug"]; ts = time.time(); sf.write(f"{out}/{sl}-exact.wav", y, SR, subtype="PCM_24")
        if "--no-mp3" not in a: mp3(y, f"{out}/{sl}.mp3", 2 if meta["sections"][s]["loop"] else 1)
        rep["sections"][s] = {"file": f"{sl}-exact.wav", "lufs": round(mix4.lufs(y), 1), "peak": round(float(np.abs(y).max()), 3), "write_s": round(time.time() - ts, 2)}
    rep["timings"]["total_s"] = round(time.time() - t0, 2); rep["timings"]["mix_s"] = round(t_mix, 2)
    json.dump(rep, open(f"{out}/remix.json", "w"), indent=1); print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
