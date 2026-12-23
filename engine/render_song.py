"""Renders a song folder with mix5. The folder holds piece.json (header and opening), section-1.json, section-2.json, ... and mix.json.
Joins the files (join_sections.py), checks them (render_theme3's checks per section, check_song, check_mix5), cuts the stems
(remix4.build; cached under P4_MIXCACHE), mixes each section, and masters the whole.

A piece played once (--linear): the opening is the piece's first 1 to 8 bars, the section files follow in number order. Each section is
its own stem group and its own mix, so a change to one section's notes re-cuts and re-mixes that section only; a change under its
"sections" entry in mix.json re-mixes it only (top-level fields but "master" re-mix all). Each section rings on over the next, and one
master runs over the whole piece. The scale before the mix is one fixed gain (LIN_G0_DB), so sections keep the levels they were written
at. A section's master gain_db is its level; its master edits move to the piece's timeline; other master fields in a section are ignored
(a warning). The master's gain is found on the piece's loudest 16 bars alone, so that stretch sits at target_lufs and the rest keeps its
level against it.
  Writes <out>: theme.json, piece.wav (24-bit), piece.mp3, sections/<nn>-<name>.mp3, render.json (loudness, true peak, each section's
  start, length and part levels, the level step at each join, what was cut, mixed or cached, timings); --solos <name>:
  solos-<name>/<part>.mp3, each part or group of that section alone at its level.

Loops for a game (without --linear): the opening plays once, each section but the last is a seamless loop, the last is an ending. Every
effect and bus runs round the loop's seam. One gain masters everything: the loudest loop sits at target_lufs.
  Writes <out>: intro.wav, loop-<name>.wav (one exact loop each), ending.wav, preview.mp3 (intro, the first loop twice, the ending),
  exit.mp3 (four bars of the loop, then the ending), seam.mp3, <name>.mp3 for each further loop, moves/<a>-to-<b>.mp3, render.json;
  --solos [loop name].

--deadline S (seconds): before an uncached job that would likely end past S, stop with exit 3; what finished stays cached, so the next run
continues.
--check: stop after the checks; plays nothing.
usage:  render_song.py <song folder> <out folder> [--linear] [--check] [--set main|p4b] [--solos [name]] [--deadline S]
env: P4_MIXCACHE (stem cache root; default .cache/ in the kit's folder), P4_TMP (scratch), P4_CAL_FROZEN=1 (never write the calibration)."""
import hashlib, json, os, resource, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
T = os.path.dirname(HERE)
import remix4, mix4, mix5, sets4, play_theme4 as P4, render_theme3 as R3, check_song as CT
SR = remix4.SR
XF = int(0.030 * SR)                                         # the loop's fade at the bar line where the ending comes in


def trim_tail(y, floor_db=-80.0, keep_s=0.2):
    e = np.abs(y).max(1); thr = 10 ** (floor_db / 20); nz = np.nonzero(e > thr)[0]
    return y[:min(len(y), (nz[-1] if len(nz) else 0) + int(keep_s * SR))]


def edge_db(y, a, w):
    """RMS dB of y[a - w:a] and y[a:a + w] (y wrapped)"""
    L = len(y); i = (a + np.arange(-w, w)) % L; z = y[i]
    r = lambda v: 10 * np.log10(np.mean(v ** 2) + 1e-20)
    return r(z[:w]), r(z[w:])




# ---------------------------------------------------------------- stem groups and caches
HEAD_SKIP = ("opening", "loops", "title")      # header fields the stems don't use
CODE_FILES = ("mix4.py", "mix5.py", "fx5.py", "fx5dsp.so", "play_theme4.py", "sets4.py")   # bump PRE_VERSION when this file changes how a section is mixed
PRE_VERSION = 1
MOVE_FADE_BEATS = 1.0                                   # a move between sizes: the old loop fades over one beat at the bar line
RATE = {"cut": 40.0, "mix": 40.0, "master": 4.0}        # seconds a bar (the master: a bar a pass) until measured; under load 60 a mix took 51


def wname(loops, i):
    """the joined theme's section name for loop i (render_theme3.load's naming)"""
    return f"loop {i + 1} ({loops[i].get('name', '?')})"


def groups(d):
    """[(slug, stem theme dict, {joined section name: the stem theme's section name})]: the opening, the first loop and the ending as
    one; each further loop alone between empty stubs (a one-bar opening, a four-bar loop: check_theme3's least)"""
    head = {k: v for k, v in d.items() if k not in HEAD_SKIP}; loops = d["loops"]; n = len(loops)
    out = [("main", {**head, "opening": d["opening"], "loops": [loops[0], loops[-1]]},
            {"opening": "opening", wname(loops, 0): f"loop 1 ({loops[0].get('name', '?')})", wname(loops, n - 1): f"loop 2 ({loops[-1].get('name', '?')})"})]
    stub = lambda nm: {"name": nm, "use": "an empty stub so the size can be cut alone (not played)", "bars": 4, "chords": ["N"] * 4, "notes": [], "drums": []}
    for i in range(1, n - 1):
        nm = loops[i].get("name", "?")
        out.append((remix4.slug(nm), {**head, "opening": {"bars": 1, "chords": ["N"], "notes": [], "drums": []}, "loops": [loops[i], stub("stub-end")]},
                    {wname(loops, i): f"loop 1 ({nm})"}))
    return out


def write_group(folder, sl, t):
    """the stem theme's file (rewritten only when its bytes change, so its cache key holds)"""
    os.makedirs(folder, exist_ok=True); p = f"{folder}/part-{sl}.json"; raw = json.dumps(t, indent=1, sort_keys=True).encode()
    if not (os.path.exists(p) and open(p, "rb").read() == raw): open(p, "wb").write(raw)
    return p


def code_hash():
    h = hashlib.sha256(str(PRE_VERSION).encode())
    for f in CODE_FILES:
        p = os.path.join(HERE, f)
        if os.path.exists(p): h.update(remix4.file_hash(p).encode())
    return h.hexdigest()


def pre_key(mix, wn, stem_key, sub, L, bar, bpm, g0, setname, code):
    """the cache key of one section's premaster"""
    sk = mix4.section_key(mix, wn); own = (mix.get("sections") or {}).get(sk) if sk else None
    top = {k: v for k, v in mix.items() if k != "sections"}
    blob = json.dumps([top, sk, own, bool(mix5.uses5(mix)), wn, stem_key, sub, L, bar, bpm, repr(float(g0)), setname, code], sort_keys=True, default=repr)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


class Partial(Exception):
    pass


def arr_hash(x):
    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()[:20]


def master_cached(pre, loop_names, mix, bar, bpm, root, code, clk, bars_of, log=None):
    """mix5.master with the same result, cached: the gain search runs on the loudest loop alone (by premaster LUFS; another loop
    joins the search only if, at the found gain, it comes out more than 0.05 dB over the target), and each section's mastered audio is
    cached by its premaster's bytes, the gain and its master settings. Mixes without a true-peak limiter or lufs_after_limiter (or
    without mix5 master fields) take mix5.master whole. Returns (final, info, how)."""
    m0 = mix.get("master") or {}; lim0 = m0.get("limiter") or {}
    if not mix5.uses5_master(mix) or not m0.get("lufs_after_limiter", bool(lim0.get("true_peak"))):
        clk.ok("master", 3 * sum(bars_of.values()), "the master")
        final, info = mix5.master({s: (pre[s], s in loop_names) for s in pre}, mix, bar=bar, bpm=bpm); return final, info, "whole"
    target = m0.get("target_lufs", -14.0); mres, sets, edits = {}, {}, {}
    for k in pre:
        r = mix5.resolve(mix, k); mres[k] = r["master"]; sets[k] = r["fx_set"]; edits[k] = [e for e in r["edits"] if e.get("target") == "master"]
    F = mix5.fx5

    def chain(k, G):   # mix5.master's chain and limiter, at a fixed gain
        x = pre[k]; lp = k in loop_names; mm = mres[k]; y = mix5.apply_eq(x * G, mm.get("eq"), lp); y = mix5.compress(y, mm.get("comp"), lp)
        ctx = F.Ctx(len(y), bar or 1.0, bpm or 120.0, lp)
        if mm.get("fx"): y = F.run_chain(y, mix5.with_set(mm["fx"], sets[k]), ctx)
        if edits[k]: y = F.apply_edits(y, edits[k], ctx)
        return mix5.limit(y * mix5.db(float(mm.get("gain_db", 0.0))), mm, lp, 0.95)
    os.makedirs(f"{root}/fin", exist_ok=True); h = {k: arr_hash(pre[k]) for k in pre}
    sig = lambda k: json.dumps([h[k], k in loop_names, mres[k], sets[k], edits[k], bar, bpm, code], sort_keys=True, default=repr)
    fkey = lambda k, gdb: hashlib.sha256((sig(k) + repr(float(gdb))).encode()).hexdigest()[:20]
    used, how = set(), {"searched_on": [], "mastered": [], "from_cache": []}
    cand = [max(loop_names, key=lambda k: mix4.lufs(pre[k]))]; final = {}
    for _ in range(len(loop_names)):
        skey = hashlib.sha256(json.dumps([sig(k) for k in cand] + [target], sort_keys=True).encode()).hexdigest()[:20]; sp = f"{root}/fin/search-{skey}.json"
        if os.path.exists(sp): G = json.load(open(sp))["gain_db"]
        else:
            clk.ok("master", 4 * sum(bars_of[k] for k in cand), "the master's gain search"); tc = time.time()
            out_c, info_c = mix5.master({k: (pre[k], True) for k in cand}, mix, bar=bar, bpm=bpm, log=log)
            G = 20 * np.log10(info_c["g1"]); clk.took("master", info_c.get("iterations", 4) * sum(bars_of[k] for k in cand), time.time() - tc)
            json.dump({"gain_db": G, "iterations": info_c.get("iterations"), "cand": cand}, open(sp, "w")); how["searched_on"] = list(cand)
            for k in cand:
                fp = f"{root}/fin/{fkey(k, G)}.npy"; np.save(fp + ".tmp.npy", out_c[k]); os.replace(fp + ".tmp.npy", fp)
        used.add(f"search-{skey}.json"); Gl = mix5.db(G)
        for k in pre:
            fp = f"{root}/fin/{fkey(k, G)}.npy"; used.add(os.path.basename(fp))
            if k in final and final[k][1] == G: continue
            if os.path.exists(fp): final[k] = (np.load(fp), G); how["from_cache"].append(k); continue
            clk.ok("master", bars_of[k], f"mastering {k}"); tc = time.time()
            y = chain(k, Gl); np.save(fp + ".tmp.npy", y); os.replace(fp + ".tmp.npy", fp); final[k] = (y, G); how["mastered"].append(k)
            clk.took("master", bars_of[k], time.time() - tc)
        L = {k: mix4.lufs(final[k][0]) for k in loop_names}; worst = max(L, key=L.get)
        if worst in cand or L[worst] - target < 0.05: break
        cand.append(worst)
    for n in os.listdir(f"{root}/fin"):
        if n not in used: os.remove(f"{root}/fin/{n}")
    err = max(L.values()) - target
    info = {"master": mres, "lufs_after_limiter": True, "gain_db": round(G, 2), "pre_gain_db": round(G, 2), "post_gain_db": 0.0, "g1": Gl, "g2": 1.0,
            "lufs_error_db": round(err, 3)}
    how["from_cache"] = sorted(set(how["from_cache"]) - set(how["mastered"])); how["gain_set_by"] = cand
    return {k: v[0] for k, v in final.items()}, info, how


class Clock:
    """the deadline: rates measured in this run, a stop before a job that would likely end past it"""

    def __init__(self, t0, deadline, path=None):
        self.t0, self.deadline, self.done, self.path, self.seen = t0, deadline, 0, path, set()
        try: self.rate = {k: float(v) for k, v in json.load(open(path)).items() if k in RATE}   # the last runs' rates
        except Exception: self.rate = {}

    def ok(self, kind, bars, what):
        if self.deadline is None or self.done == 0: return
        est = bars * self.rate.get(kind, RATE[kind]) * 1.15; el = time.time() - self.t0
        if el + est > self.deadline:
            raise Partial(f"stopped before {what}: {el:.0f} s gone, about {est:.0f} s more needed, deadline {self.deadline:.0f} s")

    def took(self, kind, bars, s):
        r = s / max(1, bars); self.rate[kind] = r if self.done == 0 or kind not in self.seen else max(r, self.rate[kind]); self.seen.add(kind); self.done += 1
        if self.path:
            try: json.dump(self.rate, open(self.path, "w"))
            except OSError: pass


# ---------------------------------------------------------------- a piece played once (--linear)
LIN_G0_DB = 3.68                # the scale before the mix: one fixed gain, so one section's
                                # notes never move another section's level or cache key
LIN_PRE_VERSION = 1             # bump when main_linear changes how a section's premaster is made
LIN_SPAN_BARS = 4
LIN_TARGET_BARS = 16            # the master's target is the loudest 16 bars (on a 4-bar grid): not a section, so
                                # how the piece is split into files never moves the master
LIN_TOP_SKIP = ("sections", "master", "notes")   # top-level mix fields the section mixes don't read (the master runs later)
STUB_OPEN = {"bars": 1, "chords": ["N"], "notes": [], "drums": []}


def lin_groups(d):
    """[(slug, stem theme, section name, the stem theme's section name)]: the opening as the opening of a stem theme with two empty
    four-bar stubs; each section as the first loop of a stem theme between a one-bar empty opening and an empty four-bar stub"""
    head = {k: v for k, v in d.items() if k not in HEAD_SKIP}
    stub = lambda nm: {"name": nm, "use": "an empty stub so the section can be cut alone (not played)", "bars": 4, "chords": ["N"] * 4, "notes": [], "drums": []}
    out = [("opening", {**head, "opening": d["opening"], "loops": [stub("stub-a"), stub("stub-end")]}, "opening", "opening")]
    for l in d["loops"]:
        nm = l.get("name", "?")
        out.append((remix4.slug(nm), {**head, "opening": dict(STUB_OPEN), "loops": [l, stub("stub-end")]}, nm, f"loop 1 ({nm})"))
    return out


def lin_pre_key(mix, name, sn, stem_key, bar, bpm, setname, code):
    sk = mix4.section_key(mix, name); own = (mix.get("sections") or {}).get(sk) if sk else None
    own = {k: v for k, v in (own or {}).items() if k != "master"} if own is not None else None   # the section's master: applied later
    top = {k: v for k, v in mix.items() if k not in LIN_TOP_SKIP}
    blob = json.dumps(["linear", LIN_PRE_VERSION, top, sk, own, bool(mix5.uses5(mix)), sn, stem_key, bar, bpm, LIN_G0_DB, setname, code],
                      sort_keys=True, default=repr)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def section_master(mix, name):
    sk = mix4.section_key(mix, name)
    return ((mix.get("sections") or {}).get(sk) or {}).get("master") or {} if sk else {}


def lin_master(tl, spans, mix, bar, bpm, medits, root, code, clk, total_bars, log=None):
    """the master over the whole piece: (final, info, how). The gain is found on the loudest 16 bars alone (cached by those
    bars' audio), then the piece runs through the chain once at that gain (cached by the whole timeline's audio)."""
    whole = {k: v for k, v in mix.items() if k != "sections"}
    m0 = whole.get("master") or {}; lim0 = m0.get("limiter") or {}
    os.makedirs(f"{root}/fin", exist_ok=True); used = set(); how = {}
    if not mix5.uses5_master(whole, {"piece": medits}) or not m0.get("lufs_after_limiter", bool(lim0.get("true_peak"))):
        # no mix5 master or no limiter-aware target: linear5's master, the whole piece at target_lufs (not cached)
        clk.ok("master", 3 * total_bars, "the master"); tc = time.time()
        out, info = mix5.master({"piece": (tl, False)}, whole, bar=bar, bpm=bpm, edits={"piece": medits}, log=log)
        clk.took("master", 3 * total_bars, time.time() - tc)
        return out["piece"], info, {"how": "whole piece at target (no limiter-aware mix5 master)", "set_by": "piece"}
    target = m0.get("target_lufs", -14.0); mres = mix5.resolve(whole, "piece")["master"]; fxset = mix5.resolve(whole, "piece")["fx_set"]
    W = min(LIN_TARGET_BARS, total_bars); wins = {}
    for s0 in range(0, total_bars - W + 1, LIN_SPAN_BARS):     # 16-bar windows on the 4-bar grid (and one ending at the last bar)
        wins[f"bars {s0 + 1}-{s0 + W}"] = (s0 * bar, (s0 + W) * bar)
    wins[f"bars {total_bars - W + 1}-{total_bars}"] = ((total_bars - W) * bar, total_bars * bar)
    pl = {nm: mix4.lufs(tl[a:b]) for nm, (a, b) in wins.items()}; loud = max(pl, key=pl.get); a, b = wins[loud]; sl = tl[a:b]
    sig = json.dumps([mres, fxset, target, bar, bpm, code], sort_keys=True, default=repr)
    skey = hashlib.sha256((arr_hash(sl) + sig).encode()).hexdigest()[:20]; sp = f"{root}/fin/lin-search-{skey}.json"; used.add(os.path.basename(sp))
    nb = (b - a) / bar
    if os.path.exists(sp): G = json.load(open(sp))["gain_db"]; how["search"] = "cached"
    else:
        clk.ok("master", 4 * nb, f"the master's gain search on {loud}"); tc = time.time()
        _, inf = mix5.master({"s": (sl, False)}, whole, bar=bar, bpm=bpm, log=log)
        G = 20 * np.log10(inf["g1"]); clk.took("master", inf.get("iterations", 4) * nb, time.time() - tc)
        json.dump({"gain_db": G, "iterations": inf.get("iterations"), "section": loud}, open(sp, "w")); how["search"] = f"ran ({inf.get('iterations')} passes)"
    fkey = hashlib.sha256((arr_hash(tl) + sig + json.dumps(medits, sort_keys=True, default=repr) + repr(float(G))).encode()).hexdigest()[:20]
    fp = f"{root}/fin/lin-{fkey}.npy"; used.add(os.path.basename(fp))
    if os.path.exists(fp): y = np.load(fp); how["pass"] = "cached"
    else:
        clk.ok("master", total_bars, "the master's pass over the piece"); tc = time.time()
        F = mix5.fx5; x = mix5.apply_eq(tl * mix5.db(G), mres.get("eq"), False); x = mix5.compress(x, mres.get("comp"), False)
        ctx = F.Ctx(len(x), bar, bpm, False)
        if mres.get("fx"): x = F.run_chain(x, mix5.with_set(mres["fx"], fxset), ctx)
        if medits: x = F.apply_edits(x, medits, ctx)
        y = mix5.limit(x * mix5.db(float(mres.get("gain_db", 0.0))), mres, False, 0.95)
        np.save(fp + ".tmp.npy", y); os.replace(fp + ".tmp.npy", fp); clk.took("master", total_bars, time.time() - tc); how["pass"] = "ran"
    for n in os.listdir(f"{root}/fin"):
        if n.startswith("lin-") and n not in used: os.remove(f"{root}/fin/{n}")
    err = mix4.lufs(y[a:b]) - target
    info = {"master": {"piece": mres}, "lufs_after_limiter": True, "gain_db": round(G, 2), "pre_gain_db": round(G, 2), "post_gain_db": 0.0,
            "g1": mix5.db(G), "g2": 1.0, "lufs_error_db": round(err, 3), "target_lufs": target}
    how["set_by"] = loud
    return y, info, how


def main_linear(a):
    import soundfile as sf
    opt = lambda k, dflt=None: a[a.index(k) + 1] if k in a else dflt
    run, out = os.path.abspath(a[0]), os.path.abspath(a[1]); setname = opt("--set", sets4.DEFAULT)
    solo_name = opt("--solos") if "--solos" in a else None
    if "--solos" in a and (solo_name is None or solo_name.startswith("-")): sys.exit("render_song --linear: --solos <section name>")
    dl = [a[i + 1] for i, x in enumerate(a[:-1]) if x == "--deadline"]; dl = dl[-1] if dl else None
    t0 = time.time(); clk = Clock(t0, float(dl) if dl else None, f"{remix4.CACHE}/rates.json")
    os.makedirs(out, exist_ok=True); tm = {}; theme = f"{out}/theme.json"
    r = subprocess.run([sys.executable, f"{HERE}/join_sections.py", run, theme], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr, file=sys.stderr); sys.exit("render_song: join failed")
    d = json.load(open(theme))
    errs, warns, tres = CT.check_linear(d)
    for w in warns: print("warning:", w, file=sys.stderr)
    if errs: print("\n".join(errs), file=sys.stderr); sys.exit("render_song: the layout has errors (above)")
    order = ["opening"] + [l.get("name") for l in d["loops"]]
    if solo_name is not None and solo_name not in order: sys.exit(f"render_song: --solos {solo_name}: no section of that name ({', '.join(order)})")
    root = remix4.CACHE; chk = f"{root}/check-themes"; allerr = []
    for sl, t, name, sn in lin_groups(d):              # the note checks, section by section
        p = write_group(chk, f"lin-{sl}", t); _, _, res, _ = R3.load(p)
        allerr += [e.replace(sn, name, 1) if e.startswith(sn) else f"{name}: {e}" for e in res["errors"]]
    if allerr: print(json.dumps(allerr, indent=1), file=sys.stderr); sys.exit("render_song: the notes have errors (above)")
    mixp = f"{run}/mix.json"; mix = json.load(open(mixp)) if os.path.exists(mixp) else {}
    try:
        for w in mix5.validate(mix, theme, linear=True): print("warning:", w, file=sys.stderr)
    except mix5.MixError as e: print(e, file=sys.stderr); sys.exit(1)
    for nm in order:
        extra = sorted(k for k in section_master(mix, nm) if k not in ("gain_db",))
        if extra: warns.append(f"mix.json sections.{nm}.master: {', '.join(extra)} ignored in a piece played once (only gain_db and master edits count)")
    if "--check" in a: print(json.dumps(tres, indent=1)); print("ok"); return
    status = {"cut": [], "mixed": [], "stems_from_cache": [], "mix_from_cache": []}
    try:
        ts = time.time(); st = json.load(open(mix5.stem_theme_file(theme, mix, f"{root}/stem-themes")))
        G = {}
        for sl, t, name, sn in lin_groups(st):
            p = write_group(f"{root}/stem-themes", f"lin-{sl}", t); key = remix4.cache_key(p, setname); dc = f"{root}/{key}"
            if not os.path.exists(f"{dc}/meta.json"):
                nb = t["opening"]["bars"] if name == "opening" else t["loops"][0]["bars"]
                clk.ok("cut", nb, f"cutting the stems of {name}"); tc = time.time()
                remix4.build(p, setname, root, lambda m: print(m, file=sys.stderr)); clk.took("cut", nb, time.time() - tc)
                status["cut"].append(name)
            else: status["stems_from_cache"].append(name)
            G[name] = (key, dc, json.load(open(f"{dc}/meta.json")), sn)
        tm["stems_s"] = round(time.time() - ts, 1)
        m0 = G["opening"][2]; bar, bpm, bpb = m0["bar"], m0["bpm"], m0["beats_per_bar"]; g0 = 10 ** (LIN_G0_DB / 20); code = code_hash()
        ts = time.time(); pre, parts_db, pkeys, medit_of, sms = {}, {}, {}, {}, {}
        os.makedirs(f"{root}/pre", exist_ok=True)
        for name in order:
            key, dc, meta, sn = G[name]; m = meta["sections"][sn]
            pk = lin_pre_key(mix, name, sn, key, bar, bpm, setname, code); pkeys[name] = pk; pf = f"{root}/pre/{pk}.npy"
            detail = name == solo_name
            if os.path.exists(pf) and os.path.exists(f"{root}/pre/{pk}.json") and not detail:
                pre[name] = np.load(pf); j = json.load(open(f"{root}/pre/{pk}.json")); parts_db[name] = j["parts_db"]; medit_of[name] = j["master_edits"]
                status["mix_from_cache"].append(name); continue
            clk.ok("mix", m["bars"], f"mixing {name}"); tc = time.time()
            with sets4.use(setname):
                parts, hits = remix4.load_stems(dc, meta, only=[sn])[sn]
                sm = mix5.SectionMix(mix, sn, None, bar, bpm, scale=g0, detail=detail)
                y = sm(parts, hits, P4.kit_bus, m.get("kit_send", 0.0))
            del parts, hits
            tot = 10 * np.log10(np.mean(y[:m["bars"] * bar] ** 2) + 1e-20)
            parts_db[name] = {k: round(10 * np.log10(np.mean(v[:m["bars"] * bar] ** 2) + 1e-20) - tot, 1)
                              for k, v in sorted(getattr(sm, "contrib", {}).items()) if np.any(v)}
            medit_of[name] = list(getattr(sm, "master_edits", []))
            np.save(f"{pf}.tmp.npy", y); os.replace(f"{pf}.tmp.npy", pf)
            json.dump({"parts_db": parts_db[name], "master_edits": medit_of[name]}, open(f"{root}/pre/{pk}.json", "w"), default=repr)
            pre[name] = y; status["mixed"].append(name); clk.took("mix", m["bars"], time.time() - tc)
            if detail: sms[name] = sm
            del sm
        tm["mix_s"] = round(time.time() - ts, 1)
        bars_of = {nm: G[nm][2]["sections"][G[nm][3]]["bars"] for nm in order}
        start = {}; o = 0
        for nm in order: start[nm] = o; o += bars_of[nm] * bar
        music_n = o; spans = {nm: (start[nm], start[nm] + bars_of[nm] * bar) for nm in order}
        sgain = {nm: mix5.db(float(section_master(mix, nm).get("gain_db", 0.0))) for nm in order}
        for nm in order:
            if sgain[nm] != 1.0: pre[nm] = pre[nm] * sgain[nm]
        n = max(start[nm] + len(pre[nm]) for nm in order); tl = np.zeros((n, 2))
        for nm in order: tl[start[nm]:start[nm] + len(pre[nm])] += pre[nm]
        medits, b0 = [], 1
        for nm in order:
            medits += [{**e, "bar": b0 + float(e["bar"]) - 1} for e in medit_of[nm]]; b0 += bars_of[nm]
        del pre
        ts = time.time()
        final, info, mhow = lin_master(tl, spans, mix, bar, bpm, medits, root, code, clk, sum(bars_of.values()), log=lambda m: print(m, file=sys.stderr))
        status["master"] = mhow; tm["master_s"] = round(time.time() - ts, 1)
    except Partial as e:
        msg = (f"partial render: {e}. Cut this run: {status['cut'] or 'none'}; mixed: {status['mixed'] or 'none'}. Everything finished "
               f"is cached: run it again to continue.")
        print(msg, file=sys.stderr); print(msg); sys.exit(3)
    # ---- the ring-out: to 0.5 s past the last sound over -70 dBFS, faded over its last 0.5 s
    y = final; nz = np.nonzero(np.abs(y).max(1) > 10 ** (-70 / 20))[0]
    end = max(music_n, min(len(y), (nz[-1] + 1 if len(nz) else len(y)) + SR // 2)); y = y[:end].copy()
    if end > music_n:
        fd = min(end - music_n, SR // 2); y[-fd:] *= np.linspace(1, 0, fd)[:, None]
    sf.write(f"{out}/piece.wav", y, SR, subtype="PCM_24"); remix4.mp3(y, f"{out}/piece.mp3")
    os.makedirs(f"{out}/sections", exist_ok=True); slug_of = {nm: remix4.slug(nm) for nm in order}
    rows = []; tp = lambda x: remix4.true_peak_db(x) if len(x) else -120.0
    for i, nm in enumerate(order):
        a0, b1 = spans[nm]; seg = y[a0:(b1 if i < len(order) - 1 else len(y))]; fn = f"sections/{i:02d}-{slug_of[nm]}.mp3"
        remix4.mp3(seg, f"{out}/{fn}")
        rows.append({"name": nm, "file": fn, "start_bar": a0 // bar + 1, "bars": bars_of[nm], "start_s": round(a0 / SR, 3), "seconds": round((b1 - a0) / SR, 3),
                     "lufs": round(mix4.lufs(y[a0:b1]), 2), "true_peak_dbtp": tp(y[a0:b1]),
                     "level_db": round(20 * np.log10(sgain[nm]), 2), "parts_db": parts_db[nm]})
    w = int(0.05 * SR); nb_all = music_n // bar; join_bars = {spans[nm][0] // bar for nm in order[1:]}
    steps = {bb: edge_db(y, bb * bar, w) for bb in range(1, nb_all)}; jumps = {bb: abs(q - p) for bb, (p, q) in steps.items()}
    inner = sorted(v for bb, v in jumps.items() if bb not in join_bars) or [0.0]
    joins = [{"into": nm, "at_bar": spans[nm][0] // bar + 1, "level_step_db": round(steps[spans[nm][0] // bar][1] - steps[spans[nm][0] // bar][0], 2),
              "bigger_than_share_of_bar_lines": round(sum(j < jumps[spans[nm][0] // bar] for j in inner) / len(inner), 2)} for nm in order[1:]]
    span_n = LIN_SPAN_BARS * bar
    by_span = [round(mix4.lufs(y[i:i + span_n]), 1) for i in range(0, music_n, span_n) if music_n - i >= 2 * bar]
    piece = {"file": "piece.wav", "bars": int(nb_all), "music_s": round(music_n / SR, 2), "seconds": round(len(y) / SR, 2),
             "lufs": round(mix4.lufs(y), 2), "true_peak_dbtp": tp(y), "lufs_by_4_bars": by_span,
             "loudest_span": int(np.argmax(by_span)) + 1 if by_span else None}
    rep = {"run": os.path.basename(run), "layout": "linear (played once)", "set": setname, "bpm": bpm, "beats_per_bar": bpb, "bar_samples": bar,
           "stem_caches": [G[nm][0] for nm in order], "piece": piece, "sections": rows, "joins": joins,
           "inner_bar_lines_median_step_db": round(float(np.median(inner)), 2),
           "master": {k: v for k, v in info.items() if k.endswith("_db") or k == "target_lufs"}, "layout_check": tres}
    if solo_name:
        sm = sms[solo_name]; sd = f"solos-{slug_of[solo_name]}"; os.makedirs(f"{out}/{sd}", exist_ok=True)
        for k, v in sorted(getattr(sm, "contrib", {}).items()):
            if np.any(v): remix4.mp3(mix5.master_one(v * sgain[solo_name], info, "piece", False, chain=False), f"{out}/{sd}/{k.replace(':', '-')}.mp3")
    keep = set(rep["stem_caches"]) | {"stem-themes", "check-themes", "pre", "fin", "seed"}
    for nn in os.listdir(root):
        p = f"{root}/{nn}"
        if os.path.isdir(p) and nn not in keep and (os.path.exists(f"{p}/meta.json") or nn.endswith(".part")): shutil.rmtree(p, ignore_errors=True)
    used = set(pkeys.values())
    for nn in os.listdir(f"{root}/pre"):
        if nn.split(".")[0] not in used: os.remove(f"{root}/pre/{nn}")
    tm["total_s"] = round(time.time() - t0, 1)
    tm["peak_rss_gb"] = round(max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) / 2 ** 20, 2)
    rep["cache"] = status; rep["timings"] = tm; rep["warnings"] = warns
    json.dump(rep, open(f"{out}/render.json", "w"), indent=1); print(json.dumps(rep, indent=1))


# ---------------------------------------------------------------- the render
def main():
    import soundfile as sf
    a = sys.argv[1:]; opt = lambda k, dflt=None: a[a.index(k) + 1] if k in a else dflt
    if len(a) < 2 or a[0].startswith("-"): print(__doc__); sys.exit(2)
    if "--linear" in a: return main_linear(a)
    run, out = os.path.abspath(a[0]), os.path.abspath(a[1]); setname = opt("--set", sets4.DEFAULT)
    solos = "--solos" in a; solo_name = None
    if solos and a.index("--solos") + 1 < len(a) and not a[a.index("--solos") + 1].startswith("-"): solo_name = a[a.index("--solos") + 1]
    dl = [a[i + 1] for i, x in enumerate(a[:-1]) if x == "--deadline"]; dl = dl[-1] if dl else None   # the last one given wins
    t0 = time.time(); clk = Clock(t0, float(dl) if dl else None, f"{remix4.CACHE}/rates.json")
    os.makedirs(out, exist_ok=True); tm = {}
    theme = f"{out}/theme.json"
    r = subprocess.run([sys.executable, f"{HERE}/join_sections.py", run, theme], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr, file=sys.stderr); sys.exit("render_song: join failed")
    d = json.load(open(theme))
    errs, warns, tres = CT.check(d)
    for w in warns: print("warning:", w, file=sys.stderr)
    if errs: print("\n".join(errs), file=sys.stderr); sys.exit("render_song: the layout has errors (above)")
    loops = d["loops"]; nl = len(loops); W = [wname(loops, i) for i in range(nl)]
    ending = W[-1]; loop_names = W[:-1]; slug_of = {"opening": "opening", **{W[i]: remix4.slug(loops[i].get("name", "?")) for i in range(nl)}}
    if solo_name is not None and solo_name not in [l.get("name") for l in loops[:-1]]: sys.exit(f"render_song: --solos {solo_name}: no loop of that name")
    solo_sec = W[[l.get("name") for l in loops].index(solo_name)] if solo_name else W[0]
    root = remix4.CACHE; chk = f"{root}/check-themes"
    allerr = []
    for sl, t, names in groups(d):                       # the note checks, group by group (each within its two to four loops)
        p = write_group(chk, sl, t); _, _, res, _ = R3.load(p)
        for e in res["errors"]:
            for wn, sn in names.items(): e = e.replace(sn, wn)
            allerr.append(e)
    if allerr: print(json.dumps(allerr, indent=1), file=sys.stderr); sys.exit("render_song: the notes have errors (above)")
    mixp = f"{run}/mix.json"
    mix = json.load(open(mixp)) if os.path.exists(mixp) else {}
    try:
        for w in mix5.validate(mix, theme):
            print("warning:", w, file=sys.stderr)
    except mix5.MixError as e: print(e, file=sys.stderr); sys.exit(1)
    if "--check" in a: print(json.dumps(tres, indent=1)); print("ok"); return
    status = {"cut": [], "mixed": [], "stems_from_cache": [], "mix_from_cache": []}
    try:
        # ---- stems, group by group
        ts = time.time(); st = json.load(open(mix5.stem_theme_file(theme, mix, f"{root}/stem-themes")))
        G = []
        for sl, t, names in groups(st):
            p = write_group(f"{root}/stem-themes", sl, t); key = remix4.cache_key(p, setname); dc = f"{root}/{key}"
            if not os.path.exists(f"{dc}/meta.json"):
                nb = (t["opening"]["bars"] if sl == "main" else 0) + sum(l["bars"] for l in t["loops"] if l.get("name") != "stub-end")
                clk.ok("cut", nb, f"cutting the stems of {', '.join(n for n in names)}"); tc = time.time()
                remix4.build(p, setname, root, lambda m: print(m, file=sys.stderr)); clk.took("cut", nb, time.time() - tc)
                status["cut"] += list(names)
            else: status["stems_from_cache"] += list(names)
            G.append((key, dc, json.load(open(f"{dc}/meta.json")), names))
        tm["stems_s"] = round(time.time() - ts, 1)
        where = {wn: (key, dc, meta, sn) for key, dc, meta, names in G for wn, sn in names.items()}
        bar = G[0][2]["bar"]; bpm = G[0][2]["bpm"]; bpb = G[0][2]["beats_per_bar"]
        g0_db = min(m["neutral_gain_db"] for _, _, m, _ in G); g0 = 10 ** (g0_db / 20); code = code_hash()
        # ---- mix each section (loops folded round, the opening and the ending straight through), cached by section
        ts = time.time(); pre, parts_db, pkeys, sms = {}, {}, {}, {}
        os.makedirs(f"{root}/pre", exist_ok=True)
        for wn in ["opening"] + W:
            key, dc, meta, sn = where[wn]; m = meta["sections"][sn]; L = m["L"] if wn in loop_names else None
            pk = pre_key(mix, wn, key, sn, L, bar, bpm, g0, setname, code); pkeys[wn] = pk; pf = f"{root}/pre/{pk}.npy"
            detail = solos and wn == solo_sec
            if os.path.exists(pf) and os.path.exists(f"{root}/pre/{pk}.json") and not detail:
                pre[wn] = np.load(pf); parts_db[wn] = json.load(open(f"{root}/pre/{pk}.json")); status["mix_from_cache"].append(wn); continue
            clk.ok("mix", m["bars"], f"mixing {wn}"); tc = time.time()
            with sets4.use(setname):
                parts, hits = remix4.load_stems(dc, meta, only=[sn])[sn]
                sm = mix5.SectionMix(mix, wn, L, bar, bpm, scale=g0, detail=detail)
                y = sm(parts, hits, P4.kit_bus, m.get("kit_send", 0.0))
            del parts, hits
            tot = 10 * np.log10(np.mean(y ** 2) + 1e-20)
            parts_db[wn] = {k: round(10 * np.log10(np.mean(v ** 2) + 1e-20) - tot, 1) for k, v in sorted(getattr(sm, "contrib", {}).items()) if np.any(v)}
            np.save(f"{pf}.tmp.npy", y); os.replace(f"{pf}.tmp.npy", pf); json.dump(parts_db[wn], open(f"{root}/pre/{pk}.json", "w"))
            pre[wn] = y; status["mixed"].append(wn); clk.took("mix", m["bars"], time.time() - tc)
            if detail: sms[wn] = sm
            del sm
        tm["mix_s"] = round(time.time() - ts, 1)
        bars_of = {wn: where[wn][2]["sections"][where[wn][3]]["bars"] for wn in ["opening"] + W}; ts = time.time()
        final, info, mhow = master_cached(pre, loop_names, mix, bar, bpm, root, code, clk, bars_of, log=lambda m: print(m, file=sys.stderr))
        status["master"] = mhow; tm["master_s"] = round(time.time() - ts, 1)
    except Partial as e:
        msg = (f"partial render: {e}. Cut this run: {status['cut'] or 'none'}; mixed: {status['mixed'] or 'none'}. Everything finished "
               f"is cached: run it again to continue.")
        print(msg, file=sys.stderr); print(msg); sys.exit(3)
    del pre
    # ---- files
    secs = lambda wn: where[wn][2]["sections"][where[wn][3]]
    nb_open = secs("opening")["bars"]; intro = final["opening"][:nb_open * bar]
    sf.write(f"{out}/intro.wav", intro, SR, subtype="PCM_24")
    lps = {}
    for s in loop_names:
        y = final[s]; assert len(y) == secs(s)["L"], (s, len(y))
        sf.write(f"{out}/loop-{slug_of[s]}.wav", y, SR, subtype="PCM_24"); lps[s] = y
    end = trim_tail(final[ending]); sf.write(f"{out}/ending.wav", end, SR, subtype="PCM_24")
    lp = lps[loop_names[0]]; fade = np.linspace(1, 0, XF)[:, None]

    def into_ending(head):
        y = np.concatenate([head, np.zeros((len(end), 2))]); n = len(head)
        y[n:n + XF] += lp[:XF] * fade; y[n:n + len(end)] += end; return y
    remix4.mp3(into_ending(np.concatenate([intro, lp, lp])), f"{out}/preview.mp3")
    nbl = secs(loop_names[0])["bars"]; mid = max(1, nbl // 2) * bar
    lp2 = np.concatenate([lp, lp]); s0 = len(lp) + mid - 4 * bar
    remix4.mp3(into_ending(lp2[s0:len(lp) + mid]), f"{out}/exit.mp3")
    remix4.mp3(np.concatenate([lp[-2 * bar:], lp[:2 * bar]]), f"{out}/seam.mp3")
    for s in loop_names[1:]: remix4.mp3(lps[s], f"{out}/{slug_of[s]}.mp3", passes=2)
    moves = []
    if len(loop_names) > 1:
        os.makedirs(f"{out}/moves", exist_ok=True); nf = int(round(MOVE_FADE_BEATS * 60 / bpm * SR)); fo = np.linspace(1, 0, nf)[:, None] ** 2
        for x, y in zip(loop_names, loop_names[1:]):
            A, B = lps[x], lps[y]; ma = max(1, secs(x)["bars"] // 2) * bar; A2 = np.concatenate([A, A, A])
            head = A2[len(A) + ma - 4 * bar:len(A) + ma]; tail = A2[len(A) + ma:len(A) + ma + nf] * fo
            b = np.concatenate([B, B])[:4 * bar].copy(); b[:nf] += tail
            fn = f"moves/{slug_of[x]}-to-{slug_of[y]}.mp3"; remix4.mp3(np.concatenate([head, b]), f"{out}/{fn}")
            moves.append({"file": fn, "from": x, "at_bar_line": secs(x)["bars"] // 2 + 1, "into": y, "move_at_s": round(4 * bar / SR, 3)})
    # ---- numbers
    rep = {"run": os.path.basename(run), "set": setname, "stem_cache": G[0][0], "stem_caches": [g[0] for g in G], "bpm": bpm, "beats_per_bar": bpb,
           "bar_samples": bar, "loops": {s: slug_of[s] for s in loop_names},
           "master": {k: v for k, v in info.items() if k.endswith("_db")}, "layout_check": tres, "files": {}}
    rep["files"]["intro.wav"] = {"samples": len(intro), "seconds": round(len(intro) / SR, 3), "lufs": round(mix4.lufs(intro), 2),
                                 "true_peak_dbtp": remix4.true_peak_db(intro)}
    w = int(0.05 * SR)
    for s, y in lps.items():
        nbs = secs(s)["bars"]; L = len(y)
        steps = [edge_db(y, b * bar, w) for b in range(nbs)]; jumps = [abs(q - p) for p, q in steps]
        wrap = jumps[0]; inner = sorted(jumps[1:]) or [0.0]
        rep["files"][f"loop-{slug_of[s]}.wav"] = {
            "samples": L, "seconds": round(L / SR, 4), "bars": nbs,
            "lufs": round(mix4.lufs(y), 2), "true_peak_dbtp": remix4.true_peak_db(np.concatenate([y, y])),
            "wrap": {"level_step_db": round(wrap, 2), "inner_bar_lines_median_db": round(float(np.median(inner)), 2),
                     "bigger_than_share_of_bar_lines": round(sum(j < wrap for j in inner) / len(inner), 2),
                     "sample_jump": round(float(np.abs(y[0] - y[-1]).max()), 4)},
            "lufs_by_4_bars": [round(mix4.lufs(y[i:i + 4 * bar]), 1) for i in range(0, L - 4 * bar + 1, 4 * bar)]}
    rep["files"]["ending.wav"] = {"samples": len(end), "seconds": round(len(end) / SR, 3), "lufs": round(mix4.lufs(end), 2),
                                  "true_peak_dbtp": remix4.true_peak_db(end)}
    if moves: rep["moves"] = moves
    j = edge_db(np.concatenate([intro, lp]), len(intro), w); rep["intro_to_loop_step_db"] = round(j[1] - j[0], 2)
    rep["parts_db_under_loop"] = parts_db[loop_names[0]]
    if len(loop_names) > 1: rep["parts_db_by_loop"] = {slug_of[s]: parts_db[s] for s in loop_names}
    if solos:
        sm = sms[solo_sec]; sd = "solos" if solo_sec == loop_names[0] else f"solos-{slug_of[solo_sec]}"; os.makedirs(f"{out}/{sd}", exist_ok=True)
        for k, v in sorted(getattr(sm, "contrib", {}).items()):
            if np.any(v): remix4.mp3(mix5.master_one(v, info, solo_sec, True, chain=False), f"{out}/{sd}/{k.replace(':', '-')}.mp3")
    # ---- keep only this render's caches
    keep = set(rep["stem_caches"]) | {"stem-themes", "check-themes", "pre", "fin", "seed"}
    for n in os.listdir(root):
        p = f"{root}/{n}"
        if os.path.isdir(p) and n not in keep and (os.path.exists(f"{p}/meta.json") or n.endswith(".part")): shutil.rmtree(p, ignore_errors=True)
    used = set(pkeys.values())
    for n in os.listdir(f"{root}/pre"):
        if n.split(".")[0] not in used: os.remove(f"{root}/pre/{n}")
    tm["total_s"] = round(time.time() - t0, 1)
    tm["peak_rss_gb"] = round(max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) / 2 ** 20, 2)
    rep["cache"] = status; rep["timings"] = tm; rep["warnings"] = warns
    json.dump(rep, open(f"{out}/render.json", "w"), indent=1); print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
