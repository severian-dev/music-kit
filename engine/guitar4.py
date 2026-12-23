"""Electric guitars: a DI renderer with pitch-bend expression (vibrato on held notes, bends into a note a tone or a
semitone above), and the amp chains. sets4 picks the chain.

DI expression goes to sfizz as MIDI pitch bend (FSBS answers it: default range +-200 cents, measured 220.2 Hz -> 247.4 Hz at full
bend). Notes: (midi, start_beat, beats, vel, shape, art) as packs4."""
import os, threading
import numpy as np
import packs4 as K

SR = K.SR; TPB = K.TPB; BPM = 134
SPAN_FIX = True  # gx-2: notes past the samples' span via sfz_span (nearest key, pitch-shifted), not packs4's octave resample

# ---------- DI with expression ----------
VIB = dict(min_beats=1.0, delay=0.28, ramp=0.45, rate=5.6, cents=28.0)  # vibrato on held notes: wide and slow, as a rock lead
BEND = dict(min_beats=1.5, time=0.11)  # a held note a tone or semitone above a back-to-back note is bent into, not picked


def expression(notes, bpm, vib=VIB, bend=BEND):
    """monophonic lead -> (notes to play, pitch-bend points [(tick, cents)]). Bend into: the note before is held on and bent up over
    bend['time'] s at the held note's start (no new pick). Vibrato: after vib['delay'] s, rising over vib['ramp'] s to +-cents."""
    tps = bpm / 60 * TPB; ns = sorted(notes, key=lambda n: n[1]); out = []; pts = [(0, 0.0)]
    i = 0
    while i < len(ns):
        m, b, d, v, s, art = ns[i]; base = 0.0; seg_start = b
        nxt = ns[i + 1] if i + 1 < len(ns) else None
        if bend and nxt and 1 <= nxt[0] - m <= 2 and abs(nxt[1] - (b + d)) < 1e-6 and nxt[2] >= bend["min_beats"] and art == "legato":
            up = (nxt[0] - m) * 100.0; t0 = round(nxt[1] * TPB)
            out.append((m, b, d + nxt[2], v, s, art))  # one pick, held through the bent note
            k = 6
            for j in range(k + 1): pts.append((t0 + round(bend["time"] * tps * j / k), up * (1 - (1 - j / k) ** 2)))
            base = up; seg_start = nxt[1]; d = nxt[2]; i += 1
        else:
            out.append(ns[i])
            if pts[-1][1] != 0.0: pts.append((round(b * TPB), 0.0))
        if vib and d >= vib["min_beats"]:
            t_a = seg_start * 60 / bpm + (bend["time"] if base else 0) + vib["delay"]; t_e = (seg_start + d) * 60 / bpm
            t = t_a
            while t < t_e:
                depth = vib["cents"] * min(1.0, (t - t_a) / vib["ramp"])
                pts.append((round(t * tps), base + depth * np.sin(2 * np.pi * vib["rate"] * (t - t_a))))
                t += 0.01
            pts.append((round(t_e * tps), base))
        if base: pts.append((round((seg_start + d) * TPB), 0.0))  # at the next pick's tick: MIDI order puts it after the note-off, before the note-on
        i += 1
    return out, sorted(pts, key=lambda p: p[0])  # stable: of points on one tick, the last written wins


def bend_events(pts, rng=200.0):
    ev = []
    for t, c in pts:
        v = int(max(0, min(16383, round(8192 + c / rng * 8192)))); ev.append((t, 1, bytes([0xE0, v & 127, v >> 7])))
    return ev


def di_expr(layer, notes, bpm, tag, pts):
    """one SFZ layer's DI as packs4._sfz_engine, all in one lane, with pitch-bend points; mono"""
    items = K.note_items(layer, notes, bpm); spt = 60 / bpm / TPB; os.makedirs(K.TMP, exist_ok=True)
    ev = [(0, 0, bytes([0xB0, c, v])) for c, v in layer["cc"].items()] + bend_events(pts)
    for it in items: ev += [(it["a"], 2, bytes([0x90, it["m"], it["v"]])), (it["e"], 0, bytes([0x80, it["m"], 0]))]
    base = f"{K.TMP}/{tag}-{os.getpid()}-{threading.get_ident()}-x"; ev, cut = K.leadin(ev, spt); K.smf(ev, bpm, base + ".mid")
    x = K.run_sfizz(layer["path"], base + ".mid", base + ".wav", cut); return x.mean(1)


def sfz_span(layer, notes, bpm, tag):
    """packs4.sfz_engine (it plays out-of-span notes from the nearest key, pitch-shifted)"""
    return K.sfz_engine(layer, notes, bpm, tag)


def di_span(layer, notes, bpm, tag, bend_cents=0.0):
    """packs4.di_engine on sfz_span, mono"""
    x = sfz_span(layer, notes, bpm, tag)
    if bend_cents: x = K.resample(x, 2 ** (bend_cents / 1200))
    if layer.get("palm"): x = K.palm_shape(x, K.note_items(layer, notes, bpm), 60 / bpm / TPB)
    return x.mean(1)


def di(layers_notes, bpm, tag, expr=False, bend_cents=0.0):
    """the summed DI of one guitar take (picked + palm), mono; expr: vibrato and bends on the picked (non-palm) notes"""
    out = None
    for li, (layer, ns) in enumerate(layers_notes):
        if expr and not layer.get("palm") and ns:
            lo, hi = layer.get("lo", 0), layer.get("hi", 128); inside = [x for x in ns if lo <= x[0] <= hi]; outside = [x for x in ns if not lo <= x[0] <= hi]
            ns2, pts = expression(inside, bpm) if inside else ([], [(0, 0.0)])
            d = di_expr(layer, ns2, bpm, f"{tag}-e{li}", pts) if ns2 else np.zeros(SR)
            if outside:  # past the samples' span: the nearest key, pitch-shifted (sfz_span); no expression there
                o = (di_span if SPAN_FIX else K.di_engine)(layer, outside, bpm, f"{tag}-o{li}"); d = np.pad(d, (0, max(0, len(o) - len(d)))); d[:len(o)] += o
            if bend_cents:
                r = 2 ** (bend_cents / 1200); idx = np.arange(0, len(d) - 1, r); d = np.interp(idx, np.arange(len(d)), d)
        else:
            d = (di_span if SPAN_FIX else K.di_engine)(layer, ns, bpm, f"{tag}-d{li}", bend_cents)
        out = d if out is None else (np.pad(out, (0, max(0, len(d) - len(out)))) + np.pad(d, (0, max(0, len(out) - len(d)))))
    return out


# ---------- chains (mono DI -> mono) ----------
_irs = None


def vel_follow(y, ln, bpm, vel_k=30, palm_db=9):
    """packs4.amp_engine's gain after the amp: follows the latest pick's velocity and lifts palm-muted picks"""
    spb = 60 / bpm; on = {}
    for layer, ns in ln:
        for m, b, nbt, vel, shape, art in ns:
            t = round(b * spb * SR); g = vel_k * np.log10(max(vel, 0.05) / 0.8) + (palm_db if art == "palm" else 0); on[t] = max(on.get(t, -99), g)
    ts = sorted(on); xs, ys = [], []
    for t in ts: xs += [max(0, t - 144), t]; ys += [ys[-1] if ys else on[t], on[t]]
    return y * 10 ** (np.interp(np.arange(len(y)), xs, ys) / 20) if xs else y


def eq(x, rows):
    from scipy.signal import sosfilt
    return sosfilt(np.array([K.biquad(k[0], k[1], k[2], k[3] if len(k) > 3 else 0) for k in rows]), x) if rows else x


TS9 = GX_TS9 = K.GX + "gxts9#ts9sim"


# ---------- Guitarix gx_amp (tube amp, tonestack, cabinet) through gxhost, a small host with the worker and URID map ----------
GXHOST = f"{K.PK}/tools/bin/gxhost"; GXAMP = ("/usr/lib/lv2/gx_amp.lv2/gx_amp.so", K.GX + "gx_amp#GUITARIX", "/usr/lib/lv2/gx_amp.lv2/gx_amp.ttl")


def ttl_ports(ttl):
    import re
    s = open(ttl).read(); out = {}
    for m in re.finditer(r"lv2:index\s+(\d+)\s*;\s*lv2:symbol\s+\"(\w+)\"", s): out[m.group(2)] = int(m.group(1))
    return out


def ttl_defaults(ttl):
    """{port index: default} for the plugin's control inputs (every one must be connected, or the plugin reads a null pointer)"""
    import re
    s = open(ttl).read(); out = {}
    for b in re.split(r"\]\s*,\s*\[|\]\s*\.", s):
        i = re.search(r"lv2:index\s+(\d+)", b); d = re.search(r"lv2:default\s+([-\d.eE]+)", b)
        if i and d and "lv2:InputPort" in b and "lv2:ControlPort" in b: out[int(i.group(1))] = float(d.group(1))
    return out


def gxhost(x, plugin, params, tag):
    """mono float -> mono float through gxhost (2 s of silence pre-rolled inside, so the convolvers are loaded)"""
    import subprocess
    if not os.path.exists(GXHOST):
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gxhost.c"); subprocess.run(["gcc", "-O2", src, "-o", GXHOST, "-ldl"], check=True)
    so, uri, ttl = plugin; p = ttl_ports(ttl); a = f"{K.TMP}/{tag}-{os.getpid()}-{threading.get_ident()}-gxin.f32"; b = a[:-8] + "gxout.f32"
    os.makedirs(K.TMP, exist_ok=True); np.asarray(x, np.float32).tofile(a)
    args = [GXHOST, so, uri, a, b, str(p["in"]), str(p["out"]), f"a{p['control']}", f"n{p['notify']}", f"d{p['SCHEDULE']}", f"{p['BYPASS']}=1"]
    args += [f"{p[k]}={v}" for k, v in params.items()]
    given = {p[k] for k in params} | {p["BYPASS"]}; args += [f"{i}={v}" for i, v in ttl_defaults(ttl).items() if i not in given]  # newer Guitarix has more controls
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    y = np.fromfile(b, np.float32).astype(np.float64); os.remove(a); os.remove(b); return y


GXAMP_DEF = dict(MasterGain=0, PreGain=0, Distortion=20, Drive=0.25, Middle=0.5, Bass=0.5, Treble=0.5, Cabinet=10, Presence=5, model=0, t_model=1, c_model=0)


def gxamp_chain(boost=None, pre_eq=None, di_db=0.0, vel_k=30, palm_db=9, **amp):
    """DI > [pre-EQ] > [TS9 boost] > gx_amp (its tubes, tonestack and cabinet) > velocity gain"""
    prm = {**GXAMP_DEF, **amp}
    def f(d, ln, bpm=BPM):
        y = np.concatenate([d * 10 ** (di_db / 20), np.zeros(SR // 2)]); y = eq(y, pre_eq)
        if boost: y = K.lv2(y, TS9, {"fslider2_": boost[0], "fslider0_": boost[1], "fslider1_": boost[2]}, "gts9")
        y = gxhost(y, GXAMP, prm, "gxamp"); return vel_follow(y - np.mean(y), ln, bpm, vel_k, palm_db)
    return f


CHAIN_ID = "gx-2"  # in sets4.SETS, so remix4's stem cache key changes when this chain does: bump it after any change below
PICK = {
    "lead": dict(expr=True, boost=(0.3, 0, 700), pre_eq=None, trim_db=-0.85, amp=dict(PreGain=12, Distortion=80, Drive=0.55, model=0, t_model=4, c_model=0, Presence=6, Middle=0.65)),
    "rhythm": dict(expr=False, boost=(0.0, 2, 700), pre_eq=[("hp", 100, 0.7)], trim_db=-1.5,
                   amp=dict(PreGain=12, Distortion=80, Drive=0.5, model=14, t_model=7, c_model=5, Middle=0.35, Bass=0.6, Treble=0.65)),
}


def loudness(x):
    import pyloudnorm as pyln
    m = x if x.ndim > 1 else np.stack([x, x], 1)
    if len(m) >= int(0.5 * SR):
        l = pyln.Meter(SR).integrated_loudness(m)
        if np.isfinite(l): return l
    return 10 * np.log10(np.mean(m ** 2) + 1e-30)  # too short or too quiet to gate: plain energy


def _monophonic(notes):
    ns = sorted(notes, key=lambda n: n[1]); return all(b[1] >= a[1] + a[2] - 1e-6 for a, b in zip(ns, ns[1:]))


def amp_engine_wrapper(orig):
    """packs4.amp_engine for the main set: lgtr and rgtr through PICK (gx_amp), the clean chain as before. The DI is rendered once;
    the old chain (orig's lv2 stages and the set's cabinet) runs on it too, and the new output is set to its loudness (BS.1770), so
    play_theme4's calibration and the mix keep their levels. Vibrato and bends on the lead when its picked notes are monophonic
    (notes past the samples' span are played as packs4 plays them, without expression)."""
    def amp_engine(layers_notes, bpm, tag, chain, bend_cents=0.0):
        if chain not in PICK: return orig(layers_notes, bpm, tag, chain, bend_cents)
        pk = PICK[chain]; c = K.CHAINS[chain]
        expr = pk["expr"] and all(layer.get("palm") or _monophonic(ns) for layer, ns in layers_notes)
        d = di(layers_notes, bpm, tag, expr=expr, bend_cents=bend_cents)
        ref = np.concatenate([d * 10 ** (c["di_db"] / 20), np.zeros(SR // 2)])
        for uri, prm in c["pre"]: ref = K.lv2(ref, uri, prm, tag)
        ref = vel_follow(K.cab(ref, c["cab"]), layers_notes, bpm, c["vel_k"], c["palm_db"])
        y = gxamp_chain(boost=pk["boost"], pre_eq=pk["pre_eq"], vel_k=c["vel_k"], palm_db=c["palm_db"], **pk["amp"])(d, layers_notes, bpm)
        n = min(len(y), len(ref)); y = y[:n] * 10 ** ((loudness(ref[:n]) - loudness(y[:n]) + pk.get("trim_db", 0.0)) / 20)
        return np.stack([y, y], 1)
    return amp_engine
