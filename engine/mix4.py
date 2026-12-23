"""The mix layer for play_theme4: applies a mix.json (SPEC-MIX.md) to a section's dry stems, then masters the theme.
Order (packs/EARS-RESEARCH.md, setup A): per part EQ, compressor, gain plus ride, pan and width, sends; hits the same, summed into the
kit bus (its punch treatment, if the drum variant has one), then the kit's own chain; buses (reverb, delay) on the summed sends;
master EQ, compressor, section gain, the loudness rule (loudest loop at target_lufs, every section the same gain), limiter.
Loops are seamless: every stem is folded into one exact loop first (the tail of the pass wrapped into its start), and every filter,
compressor and bus runs over two passes of it, keeping the second, so its state at the seam is what the loop itself leaves there.
The opening plays once: it is processed straight through, with its tail.
An empty mix ({}) is today's mix: default pans and reverb sends, no EQ or dynamics, the loudness rule and loop_limit's 0.95 ceiling.
Plain numpy and scipy except the compressor and the buses (pedalboard), imported when used."""
import json, math
import numpy as np

SR = 48000
KNOWN_TOP = {"version", "master", "buses", "parts", "sections", "notes"}
DEFAULT_REVERB = {"type": "reverb", "room": 0.2, "damping": 0.0, "width": 0.5, "return_db": 0.0}  # play_theme4's room
db = lambda v: 10 ** (v / 20)


# ---------- reading a mix ----------
def load(path_or_dict):
    if path_or_dict is None or path_or_dict == "-": return {}
    if isinstance(path_or_dict, dict): return path_or_dict
    return json.load(open(path_or_dict))


def section_key(mix, sname):
    """the mix's key for a theme section: "opening", the loop's name ("chorus"), "loop 4" or the whole "loop 4 (chorus)" """
    secs = mix.get("sections", {}) or {}
    short = sname.split("(")[-1].rstrip(")") if "(" in sname else sname
    for k in (sname, short, sname.split(" (")[0]):
        if k in secs: return k
    return None


def merge(base, over):
    """field by field: a field set in over replaces base's; sends merge bus by bus"""
    out = dict(base or {})
    for k, v in (over or {}).items():
        if k == "sends": out["sends"] = {**out.get("sends", {}), **v}
        else: out[k] = v
    return out


def resolve(mix, sname):
    """everything that applies to one section: per-name part settings (before "*"), rides, buses, master"""
    sk = section_key(mix, sname); sec = (mix.get("sections", {}) or {}).get(sk, {}) if sk else {}
    tp, sp = mix.get("parts", {}) or {}, sec.get("parts", {}) or {}
    buses = {"reverb": dict(DEFAULT_REVERB)}
    for name, b in (mix.get("buses", {}) or {}).items():
        t = b.get("type") or ("delay" if name.startswith("delay") else "reverb")
        buses[name] = {**(DEFAULT_REVERB if t == "reverb" else {}), **b, "type": t}
    master = merge(mix.get("master", {}) or {}, sec.get("master", {}) or {})
    return {"key": sk, "theme_parts": tp, "section_parts": sp, "rides": sec.get("rides", {}) or {}, "buses": buses, "master": master,
            "target_lufs": (mix.get("master", {}) or {}).get("target_lufs", -14.0)}


def part_settings(res, name):
    """a part's settings in a section: "*" (instrument parts only), its theme entry, the section's "*", the section's entry"""
    star = not (name == "kit" or name.startswith("hit:"))
    s = {}
    if star: s = merge(s, res["theme_parts"].get("*"))
    s = merge(s, res["theme_parts"].get(name))
    if star: s = merge(s, res["section_parts"].get("*"))
    return merge(s, res["section_parts"].get(name))


# ---------- DSP pieces ----------
def biquad(kind, f, q=0.707, gain=0.0):
    """RBJ cookbook biquad as a scipy sos row; kind highpass, lowpass, peak, lowshelf, highshelf"""
    f = min(max(f, 10.0), SR * 0.49); w = 2 * np.pi * f / SR; c, sn = np.cos(w), np.sin(w); al = sn / (2 * q); A = 10 ** (gain / 40)
    if kind == "lowpass": b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "highpass": b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "peak": b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind in ("lowshelf", "highshelf"):
        sa = 2 * np.sqrt(A) * al; s = 1 if kind == "lowshelf" else -1
        b = [A * ((A + 1) - s * (A - 1) * c + sa), s * 2 * A * ((A - 1) - s * (A + 1) * c), A * ((A + 1) - s * (A - 1) * c - sa)]
        a = [(A + 1) + s * (A - 1) * c + sa, -s * 2 * ((A - 1) + s * (A + 1) * c), (A + 1) + s * (A - 1) * c - sa]
    else: raise ValueError(kind)
    return np.array(b + a) / a[0]


def eq_sos(bands):
    rows = []
    for e in bands or []:
        t = e["type"]
        if t in ("highpass", "lowpass"):
            qs = [0.5412, 1.3066] if int(e.get("slope", 12)) == 24 else [e.get("q", 0.707)]
            rows += [biquad(t, e["hz"], q) for q in qs]
        else: rows.append(biquad(t, e["hz"], e.get("q", 1.0 if t == "peak" else 0.707), e["db"]))
    return np.array(rows) if rows else None


def two_pass(fn, x, loop):
    """fn over a loop played twice, keeping the second pass (state wraps at the seam); straight through for a one-shot section"""
    if not loop: return fn(x)
    L = len(x); return fn(np.concatenate([x, x]))[L:]


def apply_eq(x, bands, loop):
    from scipy.signal import sosfilt
    sos = eq_sos(bands)
    return x if sos is None else two_pass(lambda y: sosfilt(sos, y, axis=0), x, loop)


def compress(x, c, loop):
    """stereo-linked compressor: pedalboard's (JUCE) gain computer and ballistics run on the louder channel, and that gain is applied
    to both, so a compressed part doesn't wander in the stereo field"""
    if not c: return x
    import pedalboard as pb
    def fn(y):
        d = np.abs(y).max(1).astype(np.float32); d = np.maximum(d, 1e-9)
        comp = pb.Compressor(threshold_db=float(c.get("threshold_db", -20)), ratio=float(c.get("ratio", 2)),
                             attack_ms=float(c.get("attack_ms", 10)), release_ms=float(c.get("release_ms", 120)))
        g = comp(d[None, :], SR)[0].astype(np.float64) / d; g = np.clip(g, 0.0, 1.0); return y * g[:, None]
    return two_pass(fn, x, loop)


def ride_curve(points, n, bar):
    """[[bar, dB], ...] -> per-sample gain over n samples; bar 1 starts at sample 0; flat before the first and after the last point"""
    if not points: return None
    pts = sorted((float(b), float(v)) for b, v in points)
    xs = np.array([(b - 1) * bar for b, _ in pts]); ys = np.array([v for _, v in pts])
    return 10 ** (np.interp(np.arange(n), xs, ys) / 20)


def pan(x, p):
    """balance pan, unity at the centre (play_theme4.pan)"""
    th = (max(-1.0, min(1.0, p)) + 1) * np.pi / 4; return x * np.array([np.sqrt(2) * np.cos(th), np.sqrt(2) * np.sin(th)])


def width(x, w):
    if w is None or abs(w - 1.0) < 1e-9: return x
    m = (x[:, 0] + x[:, 1]) / 2; s = (x[:, 0] - x[:, 1]) / 2 * w; return np.stack([m + s, m - s], 1)


def run_bus(b, send, loop, bpm):
    import pedalboard as pb
    if not np.any(send): return np.zeros_like(send)
    if b["type"] == "reverb":
        fx = lambda: pb.Reverb(room_size=float(b.get("room", 0.2)), damping=float(b.get("damping", 0.0)), wet_level=1.0, dry_level=0.0,
                               width=float(b.get("width", 0.5)))
    else:
        fx = lambda: pb.Delay(delay_seconds=float(b.get("beats", 0.75)) * 60 / bpm, feedback=float(b.get("feedback", 0.25)), mix=1.0)
    def fn(y):
        r = fx()(np.ascontiguousarray(y.T.astype(np.float32)), SR).T.astype(np.float64)
        if b["type"] == "delay":
            bands = [{"type": "highpass", "hz": b.get("hp_hz", 300)}, {"type": "lowpass", "hz": b.get("lp_hz", 6000)}]
            from scipy.signal import sosfilt
            r = sosfilt(eq_sos(bands), r, axis=0)
        return r
    r = two_pass(fn, send, loop)
    if b.get("eq"): r = apply_eq(r, b["eq"], loop)
    return r * db(float(b.get("return_db", 0.0)))


def fold(x, L):
    """one exact loop: every pass's share of a stem (its tail) added back into the loop"""
    ex = np.zeros((L, 2))
    for i in range(0, len(x), L): c = x[i:i + L]; ex[:len(c)] += c
    return ex


def lufs(x):
    import pyloudnorm as pyln
    if not np.any(x): return -120.0
    v = pyln.Meter(SR).integrated_loudness(x); return float(v) if np.isfinite(v) else -120.0


def fast_limit(ex, ceiling, loop=True, look=0.005, release=0.08, block=8):
    """play_theme4.loop_limit's look-ahead limiter (gain held over a 5 ms window, instant attack, one-pole release), computed around
    the loop when loop=True; the release runs per block of 8 samples instead of per sample (4 times faster; -68 dB from loop_limit
    on a loud loop pushed 2.3 dB into it)"""
    from scipy.ndimage import minimum_filter1d
    pk = np.abs(ex).max(1)
    if pk.max() <= ceiling: return ex
    mode = "wrap" if loop else "nearest"; n = len(ex)
    g = np.minimum(1.0, ceiling / np.maximum(pk, 1e-12)); g = minimum_filter1d(g, int(look * SR) * 2 + 1, mode=mode)
    reps = 3 if loop else 1; gg = np.concatenate([g] * reps); m = -(-len(gg) // block)
    gb = np.pad(gg, (0, m * block - len(gg)), constant_values=1.0).reshape(m, block).min(1)
    a = np.exp(-block / (release * SR)); out = np.empty(m); cur = 1.0
    for i in range(m):
        v = gb[i]; cur = v if v < cur else a * cur + (1 - a) * v; out[i] = cur
    full = np.repeat(out, block)[:len(gg)]; full = full[n:2 * n] if loop else full
    full = minimum_filter1d(np.minimum(full, g), int(0.001 * SR) + 1, mode=mode)
    return np.clip(ex * full[:, None], -ceiling, ceiling)


# ---------- one section ----------
class SectionMix:
    """the mix of one section, a callable for play_theme4.section_audio(mix=...) and for remix4 (cached stems).
    mix: the whole mix.json (dict); sname: the theme's section name ("loop 4 (chorus)", "opening"); L: the loop's length in samples
    (None for the opening); bar: samples per bar; scale: a gain on every stem first (remix4: the theme's neutral master gain, so
    thresholds read in the final mix's dBFS); detail: keep each part's contribution and sends (for mixpack)."""

    def __init__(self, mix, sname, L, bar, bpm, scale=1.0, detail=False):
        self.mix, self.sname, self.L, self.bar, self.bpm, self.scale, self.detail = mix, sname, L, bar, bpm, scale, detail
        self.res = resolve(mix, sname); self.loop = L is not None

    def prep(self, x, n):
        x = np.asarray(x, dtype=np.float64) * self.scale
        if self.loop: return fold(x, self.L)
        y = np.zeros((n, 2)); y[:min(n, len(x))] = x[:n]; return y

    def chain(self, name, x, default_pan):
        """EQ, compressor, gain and ride, pan and width; returns (contribution, settings)"""
        s = part_settings(self.res, name)
        if s.get("mute"): return np.zeros_like(x), s
        x = apply_eq(x, s.get("eq"), self.loop); x = compress(x, s.get("comp"), self.loop)
        g = db(float(s.get("gain_db", 0.0))); r = ride_curve(self.res["rides"].get(name), len(x), self.bar)
        x = x * g if r is None else x * (g * r)[:, None]
        p = s.get("pan", default_pan)
        if p is not None: x = pan(x, float(p))
        return width(x, s.get("width")), s

    def __call__(self, parts, hits, kit_bus, kit_send):
        """parts {name: (stereo after level, default pan or None, default reverb send factor)}, hits {hit: stereo}; returns the
        section's mix before the master (one exact loop, or the one-shot pass)"""
        lens = [len(v[0]) for v in parts.values()] + [len(v) for v in hits.values()] + [SR]
        n = self.L if self.loop else max(lens) + 3 * SR
        buses = self.res["buses"]; sends = {b: np.zeros((n, 2)) for b in buses}; out = np.zeros((n, 2)); self.contrib, self.sends = {}, {}
        def send(name, y, s, default):
            mine = {}
            for b in buses:
                v = (s.get("sends") or {}).get(b)
                f = db(float(v)) if v is not None else (default if b == "reverb" else 0.0)
                if f > 0: sends[b] += y * f; mine[b] = f
            if self.detail: self.sends[name] = mine
        for name in sorted(parts):
            x, p0, f0 = parts[name]; y, s = self.chain(name, self.prep(x, n), p0); out += y; send(name, y, s, f0)
            if self.detail: self.contrib[name] = y
        if hits:
            bus = np.zeros((n, 2)); self.hit_contrib = {}
            for h in sorted(hits):
                y, _ = self.chain("hit:" + h, self.prep(hits[h], n), None); bus += y
                if self.detail: self.hit_contrib[h] = y
            bus = two_pass(kit_bus, bus, self.loop) if np.any(bus) else bus
            y, s = self.chain("kit", bus, None); out += y; send("kit", y, s, kit_send)
            if self.detail: self.contrib["kit"] = y
        self.returns = {}
        for b, spec in buses.items():
            r = run_bus(spec, sends[b], self.loop, self.bpm); out += r; self.returns[b] = r
        self.bus_specs = buses
        return out

    def part_return(self, name):
        """a part's own share of the bus returns (the buses are linear, so the shares sum to the returns)"""
        r = 0.0
        for b, f in self.sends.get(name, {}).items(): r = r + run_bus(self.bus_specs[b], self.contrib[name] * f, self.loop, self.bpm)
        return r


# ---------- the master ----------
def master_chain(x, m, loop):
    x = apply_eq(x, m.get("eq"), loop); x = compress(x, m.get("comp"), loop)
    return x * db(float(m.get("gain_db", 0.0)))


def master(sections, mix, ceiling=0.95):
    """sections {sname: (premaster, loop?)}; returns ({sname: final}, info). Loudness rule as play_theme4.render_all: the loudest loop
    at target_lufs, every section the same gain (measured on the exact loops; the opening isn't measured). The rule runs once before
    the master chain (so its compressor sees the mix near its final level) and once after (the chain's own change in level)."""
    target = (mix.get("master", {}) or {}).get("target_lufs", -14.0); loops = [k for k, (_, lp) in sections.items() if lp] or list(sections)
    g1 = db(target - max(lufs(sections[k][0]) for k in loops)); mid = {}; mres = {}
    for k, (x, lp) in sections.items():
        mres[k] = resolve(mix, k)["master"]; mid[k] = master_chain(x * g1, mres[k], lp)
    g2 = db(target - max(lufs(mid[k]) for k in loops)); out = {}
    for k, (x, lp) in sections.items():
        y = mid[k] * g2; lim = mres[k].get("limiter")
        if lim: y = fast_limit(y, db(float(lim.get("ceiling_db", -1.0))), lp, release=float(lim.get("release_ms", 80)) / 1000)
        out[k] = np.clip(fast_limit(y, ceiling, lp), -0.99, 0.99)
    return out, {"gain_db": round(20 * math.log10(g1 * g2), 2), "pre_gain_db": round(20 * math.log10(g1), 2), "post_gain_db": round(20 * math.log10(g2), 2),
                 "master": mres, "g1": g1, "g2": g2}


def master_one(x, info, sname, loop, ceiling=0.95, chain=True):
    """the same master on another signal of a section (mix-minus): the theme's gains, the section's chain, limiter and ceiling;
    chain=False: gains and the linear EQ only (solos)"""
    m = info["master"][sname]
    if chain: y = master_chain(x * info["g1"], m, loop) * info["g2"]
    else: y = apply_eq(x * info["g1"], m.get("eq"), loop) * db(float(m.get("gain_db", 0.0))) * info["g2"]
    if not chain: return y
    lim = m.get("limiter")
    if lim: y = fast_limit(y, db(float(lim.get("ceiling_db", -1.0))), loop, release=float(lim.get("release_ms", 80)) / 1000)
    return np.clip(fast_limit(y, ceiling, loop), -0.99, 0.99)
