"""Plays theme3 files (render_theme3.py checks them) on sampled instruments: FluidSynth with MuseScore General (its expressive banks for
strings, winds and brass, its drum kits). Each part is rendered alone (one MIDI file, a channel per sounding note so every note's swell is
its own), set to a calibrated level (the same reference note sounds equally loud on every part) plus the default mix and the writer's
`levels`, then summed. Free: no credits.
render_all(d, out, tempo, prefix) writes, per loop k:  <prefix>-loop<k>.wav  (the page clip: loop 1 has the opening before it; each loop
plays once and runs on two bars into its own start, so the seam is heard)  and  <prefix>-loop<k>-exact.wav (exactly one loop, tails wrapped)."""
import json, os, struct, subprocess, tempfile
import render_theme3 as R3
SR = 48000; TPB = 480; FONT = "/usr/share/sounds/sf3/MuseScore_General.sf3"; HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(tempfile.gettempdir(), f"music-kit-{os.getuid()}", "p3")  # packs4 moves it under P4_TMP
# part: art -> [(bank, program, gain dB)]; "long" = legato of 1.5 beats or more
STR_SEC = {"long": [(17, 49, 0)], "legato": [(17, 48, 0)], "short": [(0, 48, 0)], "pizz": [(0, 45, 0)], "trem": [(17, 44, 0)]}
P = {"vln1": {**STR_SEC, "long": [(17, 49, 0), (17, 40, -8)]}, "vln2": STR_SEC, "vla": STR_SEC,
     "vc": {**STR_SEC, "long": [(17, 49, 0), (17, 42, -5)], "legato": [(17, 48, 0), (17, 42, -5)]},
     "cb": {**STR_SEC, "long": [(17, 43, 0), (17, 49, -6)], "legato": [(17, 43, 0)]},
     "fl": {"*": [(17, 73, 0)]}, "ob": {"*": [(17, 68, 0)]}, "cl": {"*": [(17, 71, 0)]}, "bsn": {"*": [(17, 70, 0)]},
     "hn": {"*": [(17, 60, 0)]}, "tpt": {"*": [(17, 56, 0)]}, "tbn": {"*": [(17, 57, 0)]}, "tuba": {"*": [(17, 58, 0)]},
     "timp": {"*": [(0, 47, 0)]}, "glock": {"*": [(0, 9, 0)]}, "celesta": {"*": [(0, 8, 0)]}, "harp": {"*": [(0, 46, 0)]},
     "piano": {"*": [(0, 0, 0)]}, "organ": {"*": [(0, 18, 0)]}, "pad": {"*": [(0, 89, 0)]}, "agtr": {"*": [(0, 25, 0)]},
     "lgtr": {"*": [(0, 29, 0)], "palm": [(0, 30, 0)]}, "rgtr": {"*": [(0, 30, 0)]}, "cgtr": {"*": [(0, 27, 0)], "palm": [(0, 28, 0)]},
     "bass": {"*": [(0, 34, 0)]}, "synth": {"*": [(0, 81, 0)]}, "synbass": {"*": [(0, 38, 0)]}}
MIX = {"vln1": -4, "vln2": -6, "vla": -7, "vc": -5, "cb": -6, "fl": -8, "ob": -9, "cl": -9, "bsn": -9, "hn": -5, "tpt": -5, "tbn": -6,
       "tuba": -8, "timp": -6, "glock": -12, "celesta": -12, "harp": -10, "piano": -8, "organ": -10, "lgtr": -4, "rgtr": -6, "cgtr": -9,
       "agtr": -9, "bass": -5, "pad": -12, "synth": -8, "synbass": -6, "drums": -4}
PAN = {"vln1": -0.5, "vln2": -0.3, "vla": 0.15, "vc": 0.35, "cb": 0.5, "fl": -0.15, "ob": 0.0, "cl": -0.1, "bsn": 0.1, "hn": 0.3, "tpt": -0.1,
       "tbn": 0.2, "tuba": 0.35, "timp": 0.2, "glock": -0.3, "celesta": -0.3, "harp": -0.6, "piano": 0.0, "organ": 0.1, "lgtr": 0.0,
       "rgtr": 0.0, "cgtr": -0.2, "agtr": 0.2, "bass": 0.0, "pad": 0.0, "synth": 0.0, "synbass": 0.0}
WET = {"lgtr": 25, "rgtr": 20, "cgtr": 35, "bass": 10, "organ": 35, "synth": 40, "synbass": 10}  # reverb send (CC91); others 60
HIT_GAIN = {}  # per hit, dB, beyond the writer's levels


def vlq(n):
    out = [n & 0x7F]; n >>= 7
    while n: out.append(0x80 | (n & 0x7F)); n >>= 7
    return bytes(reversed(out))


def track(ev):
    data = b""; t0 = 0
    for t, _, e in sorted(ev, key=lambda x: (x[0], x[1])): data += vlq(t - t0) + e; t0 = t
    data += vlq(0) + b"\xff\x2f\x00"; return b"MTrk" + struct.pack(">I", len(data)) + data


def env(shape, a, d):
    """(tick, CC11 value) points for a note starting at tick a lasting d ticks"""
    if shape == "swell": pts = [(0, 55), (0.5, 112), (1.0, 60)]
    elif shape == "cresc": pts = [(0, 48), (1.0, 118)]
    elif shape == "dim": pts = [(0, 118), (1.0, 45)]
    elif shape == "accent": pts = [(0, 124), (min(0.3, 120 / max(d, 1)), 86), (1.0, 86)]
    else: pts = [(0, 100)]
    out = []
    for (f0, v0), (f1, v1) in zip(pts, pts[1:] + [pts[-1]]):
        steps = 6 if f1 > f0 else 1
        for j in range(steps): f = f0 + (f1 - f0) * j / steps; out.append((a + int(d * f), round(v0 + (v1 - v0) * j / steps)))
    return out


def midi_file(notes, path, bpm, pan, wet, drum_kit=None):
    """notes: [(bank, prog, gain_db, midi, start_beat, beats, vel, shape, short)] or, with drum_kit, [(note, start_beat, vel)]"""
    tempo = round(60e6 / bpm); tracks = [track([(0, 0, b"\xff\x51\x03" + tempo.to_bytes(3, "big"))])]
    cc = lambda ch, c, v: bytes([0xB0 | ch, c, max(0, min(127, int(v)))])
    if drum_kit is not None:
        ev = [(0, 0, bytes([0xC9, drum_kit])), (0, 0, cc(9, 7, 110)), (0, 0, cc(9, 91, 30)), (0, 0, cc(9, 10, 64))]
        for k, b, v in notes:
            a = round(b * TPB); ev += [(a, 2, bytes([0x99, k, max(1, min(127, round(v * 127)))])), (a + TPB // 2, 0, bytes([0x89, k, 0]))]
        tracks.append(track(ev))
    else:
        busy = {}; ev = {}; chans = [c for c in range(16) if c != 9]; setup = {}
        for bank, prog, g, m, b, nbt, vel, shape, short in sorted(notes, key=lambda n: n[4]):
            a = round(b * TPB); d = max(30, round(nbt * TPB * (0.55 if short else 1.0)))
            free = [c for c in chans if busy.get(c, -1) <= a and setup.get(c, (bank, prog)) == (bank, prog)]
            ch = free[0] if free else min((c for c in chans if setup.get(c) == (bank, prog)), key=lambda c: busy[c], default=chans[len(setup) % 15])
            if ch not in setup:
                setup[ch] = (bank, prog)
                ev.setdefault(ch, []).extend([(0, 0, cc(ch, 0, bank)), (0, 0, cc(ch, 32, 0)), (0, 0, bytes([0xC0 | ch, prog])), (0, 0, cc(ch, 7, round(100 * 10 ** (g / 40)))),
                                              (0, 0, cc(ch, 10, 64 + 63 * pan)), (0, 0, cc(ch, 91, wet)), (0, 0, cc(ch, 11 if bank == 17 else 2, 110))])
            busy[ch] = a + d + 60; e = ev.setdefault(ch, [])
            ctl = 2 if bank == 17 else 11  # MuseScore's expressive presets (bank 17) swell on CC2 (they also follow CC11: sending both doubles the swell)
            for t, v in env(shape, a, d): e.append((t, 1, cc(ch, ctl, v)))
            k = max(1, min(127, round(vel * 127))); e += [(a, 2, bytes([0x90 | ch, m, k])), (a + d, 0, bytes([0x80 | ch, m, 0]))]
        tracks += [track(x) for x in ev.values()]
    open(path, "wb").write(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), TPB) + b"".join(tracks))


def synth(mid, wav):
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.4", "-r", str(SR), "-O", "float", "-T", "wav", "-F", wav, FONT, mid], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    import soundfile as sf
    x = sf.read(wav, always_2d=True)[0]; os.remove(wav); os.remove(mid); return x


def variants(part, art, beats):
    t = P[part]; key = "long" if art == "legato" and beats >= 1.5 and "long" in t else art
    return t.get(key) or t.get("legato") if part in R3.STRINGS else (t.get(art) or t["*"])


def part_audio(part, notes, bpm, pan, tag):
    rows = []
    for _, m, b, nbt, vel, shape, art in notes:
        for bank, prog, g in variants(part, art, nbt): rows.append((bank, prog, g, m, b, nbt, vel, shape, art in ("short", "pizz")))
    os.makedirs(TMP, exist_ok=True); mid = f"{TMP}/{tag}-{part}-{os.getpid()}.mid"
    if part == "rgtr":  # double-tracked: two takes, hard left and right, the right one 14 ms late and a touch softer
        import numpy as np
        midi_file(rows, mid, bpm, -0.75, WET[part]); L = synth(mid, mid + ".wav")
        rows2 = [r[:4] + (r[4] + 0.014 * bpm / 60,) + r[5:6] + (r[6] * 0.93,) + r[7:] for r in rows]
        midi_file(rows2, mid, bpm, 0.75, WET[part]); Rr = synth(mid, mid + ".wav"); n = max(len(L), len(Rr))
        out = np.zeros((n, 2)); out[:len(L)] += L; out[:len(Rr)] += Rr; return out
    midi_file(rows, mid, bpm, pan, WET.get(part, 60)); return synth(mid, mid + ".wav")


def calibration():
    """gain (linear) per part so a held mid-range note at vel 0.8 has the same RMS on every part; cached in cal3.json"""
    path = os.path.join(HERE, "cal3.json")
    import numpy as np
    cal = json.load(open(path)) if os.path.exists(path) else {}
    if all(p in cal for p in R3.RANGE) and all("hit:" + h in cal for h in R3.HITS): return cal
    for part, (lo, hi) in R3.RANGE.items():
        if part in cal: continue
        m = (R3.midi(lo) + R3.midi(hi)) // 2; x = part_audio(part, [(part, m, 0, 2.0, 0.8, "flat", "legato")], 120, 0.0, "cal")
        r = float(np.sqrt(np.mean(x[: int(SR * 1.0)] ** 2))) + 1e-9; cal[part] = 0.05 / r
    for h, k in R3.HITS.items():
        if "hit:" + h in cal: continue
        os.makedirs(TMP, exist_ok=True); mid = f"{TMP}/cal-{h}-{os.getpid()}.mid"; midi_file([(k, 0, 0.8)], mid, 120, 0, 30, drum_kit=0)
        x = synth(mid, mid + ".wav"); cal["hit:" + h] = 0.1 / (float(np.abs(x).max()) + 1e-9)
    json.dump(cal, open(path, "w"), indent=0); return cal


def section_audio(notes, drums, kit, bpm, levels, pans, cal, tag):
    """one pass of a section, tails included"""
    import numpy as np
    from concurrent.futures import ThreadPoolExecutor
    db = lambda v: 10 ** (v / 20); jobs = []
    for part in sorted({n[0] for n in notes}):
        pn = max(-1.0, min(1.0, float(pans.get(part, PAN[part])))); g = cal[part] * db(MIX[part] + max(-24, min(6, levels.get(part, 0))))
        jobs.append((g, lambda part=part, pn=pn: part_audio(part, [n for n in notes if n[0] == part], bpm, pn, tag)))
    for h in sorted({x[0] for x in drums}):
        def one(h=h):
            os.makedirs(TMP, exist_ok=True); mid = f"{TMP}/{tag}-hit-{h}-{os.getpid()}.mid"
            midi_file([(R3.HITS[h], b, v) for hh, b, v in drums if hh == h], mid, bpm, 0, 30, drum_kit=R3.KITS[kit]); return synth(mid, mid + ".wav")
        jobs.append((cal["hit:" + h] * db(MIX["drums"] + max(-24, min(6, levels.get(h, 0)))), one))
    with ThreadPoolExecutor(4) as ex: outs = list(ex.map(lambda j: j[1]() * j[0], jobs))
    st = np.zeros((max([len(x) for x in outs] + [SR]), 2))
    for x in outs: st[:len(x)] += x
    return st


def render_all(d, out, tempo, prefix):
    import numpy as np, pyloudnorm as pyln, soundfile as sf, loopmaster as R2
    bpm, bpb = tempo; bar = int(round(bpb * 60 / bpm * SR)); cal = calibration(); lv = d.get("levels", {}); pn = d.get("pan", {}); m = pyln.Meter(SR)
    tag = os.path.basename(prefix); A = {}
    for name, (notes, drums, nb, s) in out.items(): A[name] = (section_audio(notes, drums, s.get("kit", "standard"), bpm, lv, pn, cal, tag), nb)
    loops = [k for k in out if k != "opening"]; op, ob = A["opening"]
    loud = {k: m.integrated_loudness(A[k][0][:A[k][1] * bar]) for k in loops}; gain = 10 ** ((-14 - max(loud.values())) / 20); files = {}
    for i, k in enumerate(loops, 1):
        a, nb = A[k]; L = nb * bar
        if len(a) < L + bar: a = np.concatenate([a, np.zeros((L + bar - len(a), 2))])
        # exact loop: one pass with the tails of the pass before wrapped in
        ex = np.zeros((L, 2)); ex += a[:L]; tail = a[L:2 * L]; ex[:len(tail)] += tail
        sf.write(f"{prefix}-loop{i}-exact.wav", np.clip(ex * gain, -0.99, 0.99), SR, subtype="PCM_24")
        o = ob * bar if i == 1 else 0; n = o + L + 2 * bar; st = np.zeros((n + 2 * SR, 2))
        if i == 1: st[:min(len(op), len(st))] += op[:len(st)]
        for off in (o, o + L):
            e = min(len(st), off + len(a)); st[off:e] += a[:e - off]
        st = st[:n]; st[-bar:] *= np.linspace(1, 0, bar)[:, None]
        secs, lufs, _ = R2.master(st, f"{prefix}-loop{i}.wav", gain); files[k] = {"clip": f"{prefix}-loop{i}.wav", "seconds": secs, "lufs": lufs, "pass_lufs": round(loud[k] + 20 * np.log10(gain), 1)}
    return files
