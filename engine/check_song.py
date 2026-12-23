"""Checks a joined song's layout (join_sections.py writes theme.json): what render_theme3's note checks don't know.
Plain Python, standard library only; it reads one file and plays nothing.
--linear, a piece played once: an opening of 1 to 8 bars and 1 to 24 sections of 4 to 32 bars each, in the order they play.
Without it, loops for a game: an opening of 1 to 8 bars (plays once), 1 to 5 loops of 4 to 32 bars, and an ending of 4 to 16 bars
(the last section file, plays once).
Section names are unique and don't clash with the files the renderer writes.
usage:  python3 check_song.py theme.json [--linear] [--json]      exit 0: ok (warnings may be printed); exit 1: errors, one per line"""
import json, sys

MAX_OPENING, MIN_SECTION, MAX_SECTION, MAX_ENDING, MAX_LOOPS, MAX_SECTIONS, LONG_S = 8, 4, 32, 16, 5, 24, 600.0
RESERVED = {"opening", "main", "preview", "seam", "exit", "intro", "theme", "render", "moves", "solos", "piece", "sections", "stub-a", "stub-end"}


def slug(name):
    """the file name the renderer makes of a section name (remix4.slug)"""
    s = name.split("(")[-1].rstrip(")").strip() if "(" in name else name
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in s.lower()) or name.replace(" ", "")


def _common(d):
    errs, warns, res = [], [], {}
    bpm, bpb = d.get("bpm"), d.get("beats_per_bar", 4)
    if not isinstance(bpm, (int, float)) or not isinstance(bpb, int) or bpm <= 0 or bpb <= 0: return ["bpm or beats_per_bar missing or wrong"], warns, res, 0, [], 0
    bar_s = bpb * 60.0 / bpm; res["bar_seconds"] = round(bar_s, 5)
    ob = (d.get("opening") or {}).get("bars"); secs = d.get("loops") or []
    if not (isinstance(ob, int) and 1 <= ob <= MAX_OPENING): errs.append(f"opening (in piece.json): {ob!r} bars (1 to {MAX_OPENING})"); ob = 0
    slugs, names = {}, {"opening"}
    for i, s in enumerate(secs):
        if not isinstance(s, dict): errs.append(f"section {i + 1}: not an object"); continue
        nm = s.get("name", f"section {i + 1}"); sl = slug(str(nm))
        if nm in names: errs.append(f"section name {nm!r} used twice")
        elif sl in RESERVED: errs.append(f"section name {nm!r}: pick another (not {', '.join(sorted(RESERVED))})")
        elif sl in slugs: errs.append(f"section names {slugs[sl]!r} and {nm!r} make the same file name {sl!r}")
        names.add(nm); slugs[sl] = nm
        if not isinstance(s.get("bars"), int): errs.append(f"{nm}: bars {s.get('bars')!r} (a whole number)")
    return errs, warns, res, bar_s, [s for s in secs if isinstance(s, dict) and isinstance(s.get("bars"), int)], ob


def check_linear(d):
    """(errors, warnings, summary) for a piece played once"""
    errs, warns, res, bar_s, secs, ob = _common(d)
    if not bar_s: return errs, warns, res
    if not d.get("loops"): errs.append("no section files: section-1.json, section-2.json, ... hold the piece after its opening")
    if len(d.get("loops") or []) > MAX_SECTIONS: errs.append(f"{len(d['loops'])} section files (at most {MAX_SECTIONS})")
    bar, rows = 1 + ob, [{"name": "opening", "start_bar": 1, "bars": ob, "start_s": 0.0}]
    for s in secs:
        nm, nb = s.get("name", "?"), s["bars"]
        if not MIN_SECTION <= nb <= MAX_SECTION: errs.append(f"{nm}: {nb} bars ({MIN_SECTION} to {MAX_SECTION}; split a longer stretch into two files, the join is seamless)")
        rows.append({"name": nm, "start_bar": bar, "bars": nb, "start_s": round((bar - 1) * bar_s, 3)}); bar += nb
    total = bar - 1; t = total * bar_s
    res.update(sections=rows, bars=total, seconds=round(t, 2), length=f"{int(t // 60)}:{t % 60:04.1f}")
    if t > LONG_S: warns.append(f"the piece is {res['length']} long: the master holds all of it in memory")
    return errs, warns, res


def check(d):
    """(errors, warnings, summary) for loops: an opening, one to five loops, an ending"""
    errs, warns, res, bar_s, secs, ob = _common(d)
    if not bar_s: return errs, warns, res
    n = len(d.get("loops") or [])
    if n < 2: errs.append(f"{n} section file(s): loops need at least one loop and the ending (the last section file)")
    if n - 1 > MAX_LOOPS: errs.append(f"{n - 1} loops besides the ending (at most {MAX_LOOPS})")
    res["opening"] = {"bars": ob, "seconds": round(ob * bar_s, 3)}
    for i, s in enumerate(secs):
        nm, nb, last = s.get("name", "?"), s["bars"], i == len(secs) - 1
        if not MIN_SECTION <= nb <= (MAX_ENDING if last else MAX_SECTION): errs.append(f"{nm}{' (the ending)' if last else ''}: {nb} bars ({MIN_SECTION} to {MAX_ENDING if last else MAX_SECTION})")
        res[nm] = {"role": "ending (plays once)" if last else "loop", "bars": nb, "seconds": round(nb * bar_s, 3)}
    return errs, warns, res


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"): print(__doc__); sys.exit(2)
    errs, warns, res = (check_linear if "--linear" in a else check)(json.load(open(a[0])))
    if "--json" in a: print(json.dumps({"errors": errs, "warnings": warns, "summary": res}, indent=1))
    else:
        print(json.dumps(res, indent=1))
        for w in warns: print("warning:", w)
        for e in errs: print("error:", e)
        if not errs: print("ok")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
