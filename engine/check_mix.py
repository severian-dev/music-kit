"""Checks a mix.json against SPEC-MIX.md: known fields, the limits, rides whose ends meet. Plain Python (3.8 or later, standard
library only); it reads files and plays or renders nothing, so it runs in a writer's sandbox.
With a theme JSON it also checks part, hit and section names against the theme and ride bars against each section's length.
usage:  python3 check_mix.py <mix.json> [<theme.json>] [--json] [--linear]
  --linear: a piece played once (no loops): rides needn't end where they start; only a section's master gain_db applies
exit 0: ok (warnings may be printed); exit 1: errors, one per line."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAIN = (-30.0, 12.0); EQ_DB = (-12.0, 12.0); Q = (0.3, 8.0); HZ = (20.0, 20000.0); MAX_BANDS = 6; RATIO = (1.0, 10.0); MAX_BUSES = 4
THRESH = (-60.0, 0.0); ATTACK = (0.1, 200.0); RELEASE = (5.0, 2000.0); SEND = (-60.0, 0.0); PAN = (-1.0, 1.0); WIDTH = (0.0, 2.0)
RETURN = (-30.0, 6.0); TARGET = (-20.0, -10.0); CEILING = (-6.0, -0.3); LIM_RELEASE = (10.0, 1000.0); MASTER_GAIN = (-12.0, 12.0)
EQ_TYPES = {"highpass", "lowpass", "peak", "lowshelf", "highshelf"}
PART_FIELDS = {"gain_db", "pan", "width", "eq", "comp", "sends", "mute", "notes"}
COMP_FIELDS = {"threshold_db", "ratio", "attack_ms", "release_ms"}
BUS_FIELDS = {"reverb": {"type", "room", "damping", "width", "return_db", "eq", "notes"},
              "delay": {"type", "beats", "feedback", "hp_hz", "lp_hz", "return_db", "eq", "notes"}}
MASTER_FIELDS = {"eq", "comp", "limiter", "target_lufs", "gain_db", "notes"}


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


class Checker:
    linear = False

    def __init__(self, theme=None):
        self.errs, self.warns = [], []; self.parts = self.hits = self.sections = None
        if theme: self.read_theme(theme)

    def read_theme(self, path):
        sys.path.insert(0, HERE)
        try:
            import render_theme3 as R3
            d, out, res, _ = R3.load(path); self.sections = {}
            self.parts, self.hits = set(), set()
            for name, (notes, drums, nb, s) in out.items():
                self.parts |= {n[0] for n in notes}; self.hits |= {x[0] for x in drums}
                keys = {name, name.split(" (")[0]} | ({name.split("(")[-1].rstrip(")")} if "(" in name else set())
                for k in keys: self.sections[k] = (name, nb)
        except Exception as e:  # a theme we can't read: names are not checked
            self.warns.append(f"theme {path}: not read ({e}); names not checked")

    def err(self, where, msg): self.errs.append(f"{where}: {msg}")
    def warn(self, where, msg): self.warns.append(f"{where}: {msg}")

    def rng(self, where, v, lim, need=False):
        if v is None:
            if need: self.err(where, "missing")
            return
        if not num(v): self.err(where, f"{v!r} is not a number"); return
        if not lim[0] <= v <= lim[1]: self.err(where, f"{v} outside {lim[0]} to {lim[1]}")

    def fields(self, where, d, allowed):
        if not isinstance(d, dict): self.err(where, f"wants an object, got {type(d).__name__}"); return False
        for k in d:
            if k not in allowed: self.err(where, f"unknown field {k!r} (known: {', '.join(sorted(allowed))})")
        return True

    def eq(self, where, bands):
        if not isinstance(bands, list): self.err(where, "eq wants a list of bands"); return
        if len(bands) > MAX_BANDS: self.err(where, f"{len(bands)} EQ bands (at most {MAX_BANDS})")
        for i, b in enumerate(bands):
            w = f"{where}.eq[{i}]"
            if not self.fields(w, b, {"type", "hz", "db", "q", "slope", "notes"}): continue
            t = b.get("type")
            if t not in EQ_TYPES: self.err(w, f"type {t!r} (one of {', '.join(sorted(EQ_TYPES))})"); continue
            self.rng(w + ".hz", b.get("hz"), HZ, True)
            if t in ("highpass", "lowpass"):
                if "db" in b: self.err(w, f"{t} takes no db")
                if b.get("slope", 12) not in (12, 24): self.err(w + ".slope", "12 or 24 (dB per octave)")
            else:
                self.rng(w + ".db", b.get("db"), EQ_DB, True)
                if "slope" in b: self.err(w, "slope is for highpass and lowpass only")
            self.rng(w + ".q", b.get("q"), Q)

    def comp(self, where, c):
        if not self.fields(where, c, COMP_FIELDS): return
        self.rng(where + ".threshold_db", c.get("threshold_db"), THRESH, True); self.rng(where + ".ratio", c.get("ratio"), RATIO, True)
        self.rng(where + ".attack_ms", c.get("attack_ms"), ATTACK); self.rng(where + ".release_ms", c.get("release_ms"), RELEASE)

    def part(self, where, name, p, buses):
        if not self.fields(where, p, PART_FIELDS): return
        if self.parts is not None and name not in ("*", "kit"):
            if name.startswith("hit:"):
                if name[4:] not in self.hits: self.err(where, f"no hit {name[4:]!r} in this theme (hits: {', '.join(sorted(self.hits))})")
            elif name not in self.parts: self.err(where, f"no part {name!r} in this theme (parts: {', '.join(sorted(self.parts))})")
        self.rng(where + ".gain_db", p.get("gain_db"), GAIN); self.rng(where + ".pan", p.get("pan"), PAN); self.rng(where + ".width", p.get("width"), WIDTH)
        if "mute" in p and not isinstance(p["mute"], bool): self.err(where + ".mute", "true or false")
        if "eq" in p: self.eq(where, p["eq"])
        if "comp" in p: self.comp(where + ".comp", p["comp"])
        if "sends" in p:
            if name.startswith("hit:"): self.err(where, "a hit has no sends of its own: the kit's sends carry it (use \"kit\")")
            elif self.fields(where + ".sends", p["sends"], set(buses)):
                for b, v in p["sends"].items(): self.rng(f"{where}.sends.{b}", v, SEND, True)

    def parts_block(self, where, d, buses):
        if not isinstance(d, dict): self.err(where, "wants an object of parts"); return
        for name, p in d.items():
            if not (name in ("*", "kit") or name.startswith("hit:") or name.replace("_", "").isalnum()): self.err(where, f"bad part name {name!r}")
            self.part(f"{where}.{name}", name, p, buses)

    def master(self, where, m, section=False):
        if not self.fields(where, m, MASTER_FIELDS): return
        if "eq" in m: self.eq(where, m["eq"])
        if "comp" in m: self.comp(where + ".comp", m["comp"])
        if "limiter" in m and self.fields(where + ".limiter", m["limiter"], {"ceiling_db", "release_ms"}):
            self.rng(where + ".limiter.ceiling_db", m["limiter"].get("ceiling_db"), CEILING, True)
            self.rng(where + ".limiter.release_ms", m["limiter"].get("release_ms"), LIM_RELEASE)
        if section and "target_lufs" in m: self.err(where, "target_lufs is theme-wide (master.target_lufs); use gain_db for a section")
        self.rng(where + ".target_lufs", m.get("target_lufs"), TARGET); self.rng(where + ".gain_db", m.get("gain_db"), MASTER_GAIN)

    def rides(self, where, sname, rides, nb, opening):
        if not isinstance(rides, dict): self.err(where, "rides wants an object: part -> [[bar, dB], ...]"); return
        for name, pts in rides.items():
            w = f"{where}.{name}"
            if self.parts is not None and name != "kit":
                ok = name[4:] in self.hits if name.startswith("hit:") else name in self.parts
                if not ok: self.err(w, f"no part {name!r} in this theme")
            if not isinstance(pts, list) or len(pts) < 2 or not all(isinstance(p, list) and len(p) == 2 and num(p[0]) and num(p[1]) for p in pts):
                self.err(w, "wants at least two [bar, dB] points"); continue
            bars = [p[0] for p in pts]
            if bars != sorted(bars): self.err(w, "bars must not go backwards")
            if bars[0] < 1: self.err(w, f"bar {bars[0]} (bar 1 is the first)")
            if nb is not None and bars[-1] > nb + 1: self.err(w, f"bar {bars[-1]} past the section's end ({nb} bars; {nb + 1} is the loop point)")
            for b, v in pts: self.rng(f"{w}[bar {b}]", v, GAIN)
            if not opening and not self.linear and pts[0][1] != pts[-1][1]:
                self.err(w, f"ends differ ({pts[0][1]} dB at bar {pts[0][0]}, {pts[-1][1]} dB at bar {pts[-1][0]}): the loop would jump at its seam")

    def check(self, mix):
        if not self.fields("mix", mix, {"version", "master", "buses", "parts", "sections", "notes"}): return
        if mix.get("version", 1) != 1: self.err("version", "only 1")
        buses = {"reverb"}
        if "buses" in mix:
            b = mix["buses"]
            if not isinstance(b, dict): self.err("buses", "wants an object")
            else:
                if len(set(b) | {"reverb"}) > MAX_BUSES: self.err("buses", f"{len(set(b) | {'reverb'})} buses (at most {MAX_BUSES}, reverb included)")
                for name, spec in b.items():
                    w = f"buses.{name}"
                    if not isinstance(spec, dict): self.err(w, "wants an object"); continue
                    t = spec.get("type") or ("delay" if name.startswith("delay") else "reverb")
                    if t not in BUS_FIELDS: self.err(w, f"type {t!r} (reverb or delay)"); continue
                    if not self.fields(w, spec, BUS_FIELDS[t]): continue
                    buses.add(name); self.rng(w + ".return_db", spec.get("return_db"), RETURN)
                    if t == "reverb":
                        for k in ("room", "damping", "width"): self.rng(f"{w}.{k}", spec.get(k), (0.0, 1.0))
                    else:
                        self.rng(w + ".beats", spec.get("beats"), (0.0625, 4.0)); self.rng(w + ".feedback", spec.get("feedback"), (0.0, 0.9))
                        self.rng(w + ".hp_hz", spec.get("hp_hz"), HZ); self.rng(w + ".lp_hz", spec.get("lp_hz"), HZ)
                    if "eq" in spec: self.eq(w, spec["eq"])
        if "master" in mix: self.master("master", mix["master"])
        if "parts" in mix: self.parts_block("parts", mix["parts"], buses)
        secs = mix.get("sections", {})
        if not isinstance(secs, dict): self.err("sections", "wants an object"); return
        seen = {}
        for sname, s in secs.items():
            w = f"sections.{sname}"; nb = None; opening = sname == "opening"
            if self.sections is not None:
                if sname not in self.sections: self.err(w, f"no section {sname!r} (use: opening, or a loop's name: {', '.join(sorted(k for k in self.sections if '(' not in k and not k.startswith('loop ')))})"); continue
                full, nb = self.sections[sname]; opening = full == "opening"
                if full in seen: self.err(w, f"same section as sections.{seen[full]}")
                seen[full] = sname
            if not self.fields(w, s, {"parts", "rides", "master", "notes"}): continue
            if "parts" in s: self.parts_block(w + ".parts", s["parts"], buses)
            if "rides" in s: self.rides(w + ".rides", sname, s["rides"], nb, opening)
            if "master" in s:
                self.master(w + ".master", s["master"], section=True)
                if self.linear and isinstance(s["master"], dict) and set(s["master"]) - {"gain_db", "notes"}:
                    self.warn(w + ".master", "a piece played once has one master: only a section's gain_db applies (as that section's level); its eq, comp and limiter are ignored")


def check(mix, theme=None, linear=False):
    """linear: a piece played once, start to end (no loops): rides needn't end where they start, one master for the whole piece"""
    c = Checker(theme); c.linear = linear; c.check(mix); return c.errs, c.warns


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a: print(__doc__); sys.exit(2)
    try: mix = json.load(open(a[0]))
    except (OSError, ValueError) as e: print(f"{a[0]}: {e}"); sys.exit(1)
    errs, warns = check(mix, a[1] if len(a) > 1 else None, linear="--linear" in sys.argv)
    if "--json" in sys.argv: print(json.dumps({"ok": not errs, "errors": errs, "warnings": warns}, indent=1))
    else:
        for w in warns: print("warning:", w)
        print("\n".join(errs) if errs else "ok")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
