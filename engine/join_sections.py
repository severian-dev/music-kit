"""Joins a song's piece.json and section-1.json, section-2.json, ... into one theme file:
piece.json's fields, with "loops" = the section files in number order. Reads only JSON (never runs anything from the folder).
Synth patches (SPEC-PATCHES.md) carry through: piece.json's "patches" (the whole piece) and its opening's, each section's own, and a
section file's top-level "patches" when the file holds a "loops" list (applied to each of its sections, under their own).
usage:  python3 join_sections.py <run dir> <out theme.json>"""
import glob, json, os, re, sys

d, out = sys.argv[1], sys.argv[2]
piece = json.load(open(os.path.join(d, "piece.json")))
files = sorted(glob.glob(os.path.join(d, "section-*.json")), key=lambda p: int(re.search(r"section-(\d+)\.json$", p).group(1)))
secs = []
for p in files:
    s = json.load(open(p))
    if not s: continue  # an emptied section file ({}) is dropped
    if isinstance(s, dict) and "loops" in s and isinstance(s["loops"], list):
        # a file-level "patches" applies to each of its sections, under the section's own (SPEC-PATCHES.md)
        fp = s.get("patches") if isinstance(s.get("patches"), dict) else None
        secs += [{**l, "patches": {**fp, **(l.get("patches") or {})}} if fp and isinstance(l, dict) else l for l in s["loops"]]
    elif isinstance(s, list): secs += s
    else: secs.append(s)
piece["loops"] = secs
json.dump(piece, open(out, "w"), indent=1)
pt = {k: v for k, v in [("piece", piece.get("patches")), ("opening", (piece.get("opening") or {}).get("patches"))] +
      [(s.get("name"), s.get("patches")) for s in secs if isinstance(s, dict)] if v}
print(json.dumps({"sections": [os.path.basename(p) for p in files], "loops": [(s.get("name"), s.get("bars")) for s in secs], "patches": pt,
                  "notes": sum(len(s.get("notes", [])) for s in secs) + len((piece.get("opening") or {}).get("notes", []))}))
