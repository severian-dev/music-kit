"""mix5: mix4 (SPEC-MIX.md) plus the processing layer of SPEC-FX.md: insert fx chains on any part, hit, kit, group, bus or the master;
groups; sidechain ducking from any part, hit, kit or group to any part, hit, kit, group or bus; automation (rides and tempo-synced
LFOs) on any numeric fx parameter; throws (send rides); edits at given bars (stutter, tape stop and start, reverse swell, chop, cut);
reverbs of several kinds and ping-pong and filtered delays on the buses; a master fx chain and an oversampled true-peak limiter with
the loudness target measured after it.
Every valid mix4 file is a valid mix5 file and renders as mix4 renders it: a file with no mix5 field goes through mix4's own code
(SectionMix, master), so it is the same to the sample; force5=True runs the mix5 path on it instead (the parity check).
Order at a node (part, hit, kit, group): EQ, compressor, fx chain, gain and ride, pan, width, sidechain ducks, edits; its sends and
its share of the sum are taken after that. Hits sum into the kit bus (the punch treatment), then the kit's own chain. Members of a
group sum into it; nodes in no group, and the bus returns, sum into the master. Bus: wet, EQ, fx, return level and ride, ducks, edits.
Master: (loudness gain) EQ, compressor, fx, edits, section gain, limiter; with lufs_after_limiter the gain is found so the output (after
the limiter) sits at target_lufs.
API as mix4: SectionMix(mix, sname, L, bar, bpm, scale, detail)(parts, hits, kit_bus, kit_send) and master(sections, mix, ceiling,
bar=, bpm=, edits=). linear5.py and remix5.py drive them."""
import json, math, os
import numpy as np
import mix4, fx5, check_mix5 as CK
from mix4 import SR, db, load, section_key, merge, apply_eq, compress, ride_curve, pan, width, two_pass, fold, lufs, fast_limit

MIX5_TOP = {"groups", "sidechains", "stem_duck"}
MIX5_SECTION = {"groups", "sidechains", "edits", "throws", "fx_set", "stem_duck"}


class MixError(ValueError):
    pass


def validate(mix, theme=None, linear=False):
    """refuses a bad mix with every error, one per line (check_mix5)"""
    errs, warns = CK.check(mix, theme, linear)
    if errs: raise MixError("mix5: the mix has errors:\n" + "\n".join(errs))
    return warns


def bus_is_mix4(spec):
    t = spec.get("type", "reverb")
    if spec.get("fx"): return False
    if t == "reverb": return spec.get("kind", "freeverb") == "freeverb"
    return spec.get("mode", "simple") == "simple"


def uses5(mix):
    """does the file use anything mix4 doesn't have"""
    if MIX5_TOP & set(mix): return True
    for p in (mix.get("parts") or {}).values():
        if isinstance(p, dict) and (p.get("fx") or p.get("split")): return True
    for b in (mix.get("buses") or {}).values():
        if not bus_is_mix4(b): return True
    if uses5_master(mix): return True
    for s in (mix.get("sections") or {}).values():
        if MIX5_SECTION & set(s): return True
        if any(k.startswith(("group:", "bus:")) for k in (s.get("rides") or {})): return True
        if any(isinstance(p, dict) and (p.get("fx") or p.get("split")) for p in (s.get("parts") or {}).values()): return True
        if uses5_master({"master": s.get("master") or {}}): return True
    return False


def uses5_master(mix, edits=None):
    m = mix.get("master") or {}
    if m.get("fx") or "lufs_after_limiter" in m or (m.get("limiter") or {}).get("true_peak") or set(m.get("limiter") or {}) - {"ceiling_db", "release_ms"}: return True
    if edits and any(edits.values()): return True
    for s in (mix.get("sections") or {}).values():
        sm = s.get("master") or {}
        if sm.get("fx") or (sm.get("limiter") or {}).get("true_peak"): return True
        if any(e.get("target") == "master" for e in s.get("edits") or []): return True
    return False


def with_set(chain, fxset):
    """an fx chain with a section's fx_set applied (fields of the fx with that id replaced)"""
    if not chain or not fxset: return chain
    return [{**f, **fxset[f["id"]]} if f.get("id") in fxset else f for f in chain]


def stem_theme(theme, mix):
    """the theme with the mix's stem_duck in place of its kick duck (the duck rendered into the stems), or None when the mix sets
    none. Theme-wide: false turns every duck off (the theme's and its sections'); an object replaces those fields of the theme's
    duck. sections.<name>.stem_duck does the same for one section (false, or fields over that section's duck)."""
    import copy
    top = mix.get("stem_duck", None); secs = {k: v["stem_duck"] for k, v in (mix.get("sections") or {}).items() if isinstance(v, dict) and "stem_duck" in v}
    if top is None and not secs: return None
    t = copy.deepcopy(theme); sec_dicts = {"opening": t.get("opening") or {}}
    for lp in t.get("loops") or []: sec_dicts[lp.get("name")] = lp
    dk = lambda v: v if isinstance(v, dict) else {}
    orig_t = dk(t.get("duck")); orig_s = {k: dk(d.get("duck")) for k, d in sec_dicts.items()}
    if top is False:
        t["duck"] = False
        for d in sec_dicts.values(): d.pop("duck", None)
    elif isinstance(top, dict):
        t["duck"] = {**orig_t, **{k: v for k, v in top.items() if k != "notes"}}
    for name, v in secs.items():
        d = sec_dicts.get(name)
        if d is None: raise MixError(f"mix5: stem_duck for section {name!r}, which the theme doesn't have")
        if v is False: d["duck"] = False
        else:  # over the section's own duck (and, when the theme-wide stem_duck is false, over the theme's original duck)
            d["duck"] = {**(orig_t if top is False else {}), **orig_s[name], **{k: x for k, x in v.items() if k != "notes"}}
    return t


def stem_theme_file(theme_path, mix, folder):
    """the theme file to cut stems from: theme_path itself, or a copy with the mix's stem_duck written into folder (its own cache
    key, since the key hashes the theme's bytes)"""
    m = mix if isinstance(mix, dict) else json.load(open(mix))
    t = stem_theme(json.load(open(theme_path)), m)
    if t is None: return theme_path
    import hashlib
    raw = json.dumps(t, indent=1, sort_keys=True).encode(); os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, f"theme-stemduck-{hashlib.sha256(raw).hexdigest()[:12]}.json")
    if not os.path.exists(p): open(p, "wb").write(raw)
    return p


def resolve(mix, sname):
    """mix4's resolve plus groups, sidechains, edits, throws and fx_set for one section"""
    res = mix4.resolve(mix, sname)
    for name, b in (mix.get("buses") or {}).items():  # mix4 fills freeverb defaults (damping 0, width 0.5) into every reverb bus:
        t = b.get("type") or ("delay" if name.startswith("delay") else "reverb")  # not into the generated kinds, which have their own
        if t == "reverb" and b.get("kind", "freeverb") != "freeverb": res["buses"][name] = {**b, "type": "reverb"}
    sk = res["key"]; sec = (mix.get("sections", {}) or {}).get(sk, {}) if sk else {}
    sgr = sec.get("groups") or {}
    res["groups"] = {g: {"members": list(spec.get("members") or []),
                         "settings": merge({k: v for k, v in spec.items() if k != "members"}, sgr.get(g))}
                     for g, spec in (mix.get("groups") or {}).items()}
    scs = list(mix.get("sidechains") or [])
    for s in sec.get("sidechains") or []:
        key = (s.get("from"), repr(s.get("to")))
        scs = [x for x in scs if (x.get("from"), repr(x.get("to"))) != key] + [s]
    res["sidechains"] = [s for s in scs if float(s.get("depth_db", 6)) > 0]
    res["edits"] = list(sec.get("edits") or []); res["throws"] = sec.get("throws") or {}; res["fx_set"] = sec.get("fx_set") or {}
    return res


class SectionMix:
    """one section's mix (mix4.SectionMix's signature). force5: run the mix5 path even on a mix4 file."""

    def __new__(cls, mix, sname, L, bar, bpm, scale=1.0, detail=False, force5=False):
        if not force5 and not uses5(mix): return mix4.SectionMix(mix, sname, L, bar, bpm, scale, detail)
        return super().__new__(cls)

    def __init__(self, mix, sname, L, bar, bpm, scale=1.0, detail=False, force5=False):
        self.mix, self.sname, self.L, self.bar, self.bpm, self.scale, self.detail = mix, sname, L, bar, bpm, scale, detail
        self.res = resolve(mix, sname); self.loop = L is not None
        self.master_edits = [e for e in self.res["edits"] if e.get("target") == "master"]

    def prep(self, x, n):
        x = np.asarray(x, dtype=np.float64) * self.scale
        if self.loop: return fold(x, self.L)
        y = np.zeros((n, 2)); y[:min(n, len(x))] = x[:n]; return y

    def settings(self, node):
        if node.startswith("group:"): s = dict(self.res["groups"][node[6:]]["settings"])
        else: s = mix4.part_settings(self.res, node)
        if s.get("fx"): s["fx"] = with_set(s["fx"], self.res["fx_set"])
        return s

    def chain(self, node, x, default_pan, s):
        """EQ, compressor, fx, gain and ride, pan and width"""
        x = apply_eq(x, s.get("eq"), self.loop); x = compress(x, s.get("comp"), self.loop)
        if s.get("fx"): x = fx5.run_chain(x, s["fx"], self.ctx)
        if s.get("split"): x = self.band_split(x, s["split"])
        g = db(float(s.get("gain_db", 0.0))); r = ride_curve(self.res["rides"].get(node), len(x), self.bar)
        x = x * g if r is None else x * (g * r)[:, None]
        p = s.get("pan", default_pan)
        if p is not None: x = pan(x, float(p))
        return width(x, s.get("width"))

    def band_split(self, x, sp):
        """split at the crossovers; each band its own fx, gain, width and ducks (keyed like sidechains), then summed"""
        L = len(x); bands = fx5.split(np.concatenate([x, x, x]) if self.loop else x, sp["xover"])
        if self.loop: bands = [b[L:2 * L] for b in bands]
        acc = np.zeros_like(x)
        for b, bs in zip(bands, sp["bands"]):
            if bs.get("mute"): continue
            if bs.get("fx"): b = fx5.run_chain(b, with_set(bs["fx"], self.res["fx_set"]), self.ctx)
            if bs.get("gain_db"): b = b * db(float(bs["gain_db"]))
            if bs.get("width") is not None: b = fx5.ms_width(b, float(bs["width"]))
            for sc in bs.get("duck") or []:
                if sc["from"] in self._exists: b = fx5.duck_loop(b, self._out(sc["from"]), sc, self.ctx)
            acc += b
        return acc

    def __call__(self, parts, hits, kit_bus, kit_send):
        lens = [len(v[0]) for v in parts.values()] + [len(v) for v in hits.values()] + [SR]
        n = self.L if self.loop else max(lens) + 3 * SR
        self.ctx = fx5.Ctx(n, self.bar, self.bpm, self.loop)
        res = self.res; buses = res["buses"]; groups = res["groups"]
        member_of = {}
        for g in sorted(groups):
            for m in groups[g]["members"]:
                if m != "*": member_of.setdefault(m, g)
        for g in sorted(groups):
            if "*" in groups[g]["members"]:
                for p in parts:
                    member_of.setdefault(p, g)
        exists = set(parts) | {"hit:" + h for h in hits} | ({"kit"} if hits else set()) | {"group:" + g for g in groups}
        memo, busy, settings = {}, set(), {}
        edits = {}
        for e in res["edits"]: edits.setdefault(e["target"], []).append(e)
        ducks = {}
        for sc in res["sidechains"]:
            for t in (sc["to"] if isinstance(sc["to"], list) else [sc["to"]]): ducks.setdefault(t, []).append(sc)

        def st(node):
            if node not in settings: settings[node] = self.settings(node)
            return settings[node]

        def finish(node, y):
            for sc in ducks.get(node, []):
                if sc["from"] in exists: y = fx5.duck_loop(y, out(sc["from"]), sc, self.ctx)
            if node in edits: y = fx5.apply_edits(y, edits[node], self.ctx)
            return y

        def out(node):
            """a node's output before its mute (a muted node still keys its sidechains)"""
            if node in memo: return memo[node]
            if node in busy: raise MixError(f"mix5: {node} feeds itself through groups and sidechains")
            busy.add(node); s = st(node)
            if node.startswith("hit:"): y = self.chain(node, self.prep(hits[node[4:]], n), None, s)
            elif node == "kit":
                bus = np.zeros((n, 2))
                for h in sorted(hits): bus += contrib("hit:" + h)
                bus = two_pass(kit_bus, bus, self.loop) if np.any(bus) else bus
                y = self.chain("kit", bus, None, s)
            elif node.startswith("group:"):
                acc = np.zeros((n, 2)); g = node[6:]
                for m in sorted(x for x in exists if member_of.get(x) == g and not x.startswith("hit:")): acc += contrib(m)
                y = self.chain(node, acc, None, s)
            else:
                x, p0, _ = parts[node]; y = self.chain(node, self.prep(x, n), p0, s)
            y = finish(node, y); busy.discard(node); memo[node] = y; return y

        def contrib(node):
            return np.zeros((n, 2)) if st(node).get("mute") else out(node)
        self._out, self._exists = out, exists

        sends = {b: np.zeros((n, 2)) for b in buses}; total = np.zeros((n, 2)); self.contrib, self.sends, self.nodes = {}, {}, {}

        def send(node, y, default):
            s = st(node); mine = {}; th = res["throws"].get(node, {})
            for b in buses:
                if b in th:
                    lv = ride_curve(th[b], n, self.bar); f = np.where(lv <= -60, 0.0, db(lv))
                else:
                    v = (s.get("sends") or {}).get(b)
                    f = db(float(v)) if v is not None else (default if b == "reverb" else 0.0)
                if isinstance(f, np.ndarray):
                    if f.any(): sends[b] += y * f[:, None]; mine[b] = "throw"
                elif f > 0: sends[b] += y * f; mine[b] = f
            if self.detail: self.sends[node] = mine

        tops = [p for p in sorted(parts) if p not in member_of] + (["kit"] if hits and "kit" not in member_of else []) + \
               ["group:" + g for g in sorted(groups) if "group:" + g not in member_of]
        for p in sorted(parts):
            y = contrib(p); send(p, y, parts[p][2]); self.contrib[p] = y
        if hits:
            y = contrib("kit"); send("kit", y, kit_send); self.contrib["kit"] = y
        for g in sorted(groups):
            y = contrib("group:" + g); send("group:" + g, y, 0.0); self.contrib["group:" + g] = y
        for t in tops: total += self.contrib[t]
        self.returns = {}
        for b, spec in buses.items():
            r = self.bus_return(b, spec, sends[b]); node = "bus:" + b
            rr = ride_curve(res["rides"].get(node), n, self.bar)
            if rr is not None: r = r * rr[:, None]
            r = finish(node, r); total += r; self.returns[b] = r
        self.bus_specs = buses
        if self.detail: self.nodes = {k: v for k, v in memo.items()}
        self.hit_contrib = {h: memo.get("hit:" + h) for h in hits} if self.detail else {}
        return total

    def bus_return(self, name, spec, send):
        if not np.any(send): return np.zeros_like(send)
        if bus_is_mix4(spec): return mix4.run_bus(spec, send, self.loop, self.bpm)
        t = spec.get("type", "reverb")
        if t == "reverb" and spec.get("kind", "freeverb") == "freeverb" or t == "delay" and spec.get("mode", "simple") == "simple":
            r = mix4.run_bus({**spec, "return_db": 0.0, "eq": None}, send, self.loop, self.bpm)
        else:
            p = {**{k: s["d"] for k, s in (CK.REVERB if t == "reverb" else CK.DELAY).items()}, **spec}
            wet = fx5.reverb_wet if t == "reverb" else fx5.delay_wet
            if self.loop:
                L = len(send); r = wet(np.concatenate([send, send, send]), p, fx5.Ctx(3 * L, self.bar, self.bpm))[L:2 * L]
            else: r = wet(send, p, self.ctx)
        if spec.get("eq"): r = apply_eq(r, spec["eq"], self.loop)
        if spec.get("fx"): r = fx5.run_chain(r, with_set(spec["fx"], self.res["fx_set"]), self.ctx)
        return r * db(float(spec.get("return_db", 0.0)))


# ---------- the master ----------
def limit(y, m, lp, ceiling):
    lim = m.get("limiter")
    if lim:
        if lim.get("true_peak"):
            y = fx5.tp_limit(y, float(lim.get("ceiling_db", -1.0)), float(lim.get("release_ms", 80)), float(lim.get("lookahead_ms", 1.5)),
                             int(lim.get("oversample", 4)), lp)
        else: y = fast_limit(y, db(float(lim.get("ceiling_db", -1.0))), lp, release=float(lim.get("release_ms", 80)) / 1000)
    return np.clip(fast_limit(y, ceiling, lp), -0.99, 0.99)


def master(sections, mix, ceiling=0.95, bar=None, bpm=None, edits=None, force5=False, log=None):
    """sections {sname: (premaster, loop?)}; returns ({sname: final}, info). Without mix5 master fields: mix4.master exactly.
    bar, bpm: for master fx automation and edits; edits {sname: [edit, ...]} (bars from that signal's start)."""
    if not force5 and not uses5_master(mix, edits): return mix4.master(sections, mix, ceiling)
    edits = {k: list(v) for k, v in (edits or {}).items()}
    target = (mix.get("master", {}) or {}).get("target_lufs", -14.0); loops = [k for k, (_, lp) in sections.items() if lp] or list(sections)
    mres, sets = {}, {}
    for k in sections:
        r = resolve(mix, k); mres[k] = r["master"]; sets[k] = r["fx_set"]
        edits.setdefault(k, []); edits[k] = edits[k] + [e for e in r["edits"] if e.get("target") == "master" and e not in edits[k]]
    lim0 = (mix.get("master") or {}).get("limiter") or {}
    after = (mix.get("master") or {}).get("lufs_after_limiter", bool(lim0.get("true_peak")))
    needs_ctx = any(edits.values()) or any(isinstance(v, dict) for m in mres.values() for f in m.get("fx") or [] for v in f.values())
    if needs_ctx and (bar is None or bpm is None): raise MixError("mix5.master: master automation or edits need bar and bpm")

    def chain(k, G):
        x, lp = sections[k]; m = mres[k]; y = apply_eq(x * G, m.get("eq"), lp); y = compress(y, m.get("comp"), lp)
        ctx = fx5.Ctx(len(y), bar or 1.0, bpm or 120.0, lp)
        if m.get("fx"): y = fx5.run_chain(y, with_set(m["fx"], sets[k]), ctx)
        if edits.get(k): y = fx5.apply_edits(y, edits[k], ctx)
        return y * db(float(m.get("gain_db", 0.0)))

    g1 = db(target - max(lufs(sections[k][0]) for k in loops)); info = {"master": mres, "lufs_after_limiter": after}
    if not after:
        mid = {k: chain(k, g1) for k in sections}; g2 = db(target - max(lufs(mid[k]) for k in loops))
        out = {k: limit(mid[k] * g2, mres[k], sections[k][1], ceiling) for k in sections}
        info.update({"gain_db": round(20 * math.log10(g1 * g2), 2), "pre_gain_db": round(20 * math.log10(g1), 2),
                     "post_gain_db": round(20 * math.log10(g2), 2), "g1": g1, "g2": g2, "iterations": 1})
        return out, info
    # the gain into the chain that puts the limited output at target (secant on dB; the limiter makes it sublinear)
    xs, fs = [], []; G = 20 * math.log10(g1); out = None
    for it in range(7):
        out = {k: limit(chain(k, db(G)), mres[k], sections[k][1], ceiling) for k in sections}
        L = max(lufs(out[k]) for k in loops); xs.append(G); fs.append(L - target)
        if log: log(f"mix5 master: gain {G:+.2f} dB -> {L:.2f} LUFS after the limiter (target {target})")
        if abs(L - target) < 0.05: break
        if len(xs) >= 2 and abs(fs[-1] - fs[-2]) > 1e-3:
            sl = (fs[-1] - fs[-2]) / (xs[-1] - xs[-2]); sl = min(max(sl, 0.15), 1.5); G = xs[-1] - fs[-1] / sl
        else: G = G - fs[-1]
        G = min(G, xs[0] + 30)
    info.update({"gain_db": round(xs[-1], 2), "pre_gain_db": round(xs[-1], 2), "post_gain_db": 0.0, "g1": db(xs[-1]), "g2": 1.0,
                 "iterations": len(xs), "lufs_error_db": round(fs[-1], 3)})
    return out, info


def master_one(x, info, sname, loop, ceiling=0.95, chain=True, bar=None, bpm=None):
    """the same master on another signal of a section (mix-minus): the found gains, the section's chain and limiter; chain=False:
    gains and the linear EQ only (solos). mix4 infos (no mix5 master) go to mix4.master_one."""
    if "lufs_after_limiter" not in info: return mix4.master_one(x, info, sname, loop, ceiling, chain)
    m = info["master"][sname]
    if not chain: return apply_eq(x * info["g1"], m.get("eq"), loop) * db(float(m.get("gain_db", 0.0))) * info["g2"]
    y = compress(apply_eq(x * info["g1"], m.get("eq"), loop), m.get("comp"), loop)
    if m.get("fx"): y = fx5.run_chain(y, m["fx"], fx5.Ctx(len(y), bar or 1.0, bpm or 120.0, loop))
    return limit(y * db(float(m.get("gain_db", 0.0))) * info["g2"], m, loop, ceiling)
