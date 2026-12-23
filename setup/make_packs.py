"""Packs the sample libraries for a release (the maintainer's tool; users run `./kit fetch`).
Reads a packs folder (core/, quick/, tools/, audition/), writes one .tar.zst per library into <out> and setup/packs.json, the list the
fetch step reads: file, sha256, size, what it unpacks. Needs the zstd program. Each archive must stay under GitHub's 2 GiB per file.
The archives carry no user names or private paths: owners are blanked, and absolute sample paths in .sfz files are made relative.
usage:  python3 setup/make_packs.py <packs folder> <audition folder> <out folder> [name ...]"""
import hashlib, io, json, os, re, subprocess, sys, tarfile

HERE = os.path.dirname(os.path.abspath(__file__)); LIMIT = 2 * 1024 ** 3
# name: (what it is, licence, [folders or files under packs/], [prefixes left out])
PACKS = {
    "tools": ("the sampler (sfizz_render) and the amp host (gxhost)", "BSD 2-Clause; the kit's own", ["tools/bin"], []),
    "sso": ("Sonatina Symphonic Orchestra 4.0: strings, winds, brass, mallets, harp, choir", "CC Sampling Plus 1.0", ["core/sso"], []),
    "vsco2ce": ("VSCO 2 Community Edition: orchestra attacks and percussion", "CC0 1.0", ["core/vsco2ce"], []),
    "big-rusty-drums": ("Big Rusty Drums", "CC0 1.0", ["core/big-rusty-drums"], []),
    "virtuosity-drums": ("Virtuosity Drums", "CC0 1.0", ["core/virtuosity-drums"], []),
    "muldjordkit": ("DrumGizmo MuldjordKit, the default rock kit", "CC BY 4.0", ["core/muldjordkit"], []),
    "drskit": ("DrumGizmo DRSKit", "CC BY 4.0", ["core/drskit"], []),
    "avl-drumkits": ("AVL Drumkits: Red Zeppelin", "CC BY-SA", ["quick/avl-drumkits/Red_Zeppelin_4_LV2.sf2", "quick/avl-drumkits/AVL-Drumkits CC-BY-SA License.pdf"], []),
    "guitars": ("FreePats FSBS electric, FSS steel-string and Spanish classical guitars, and the Guitarix cabinets", "CC0 1.0; GPL 3+; GPL 2+", ["core/fsbs-direct", "core/freepats-steel", "core/freepats-nylon", "core/guitarix-cabs"], []),
    "black-and-blue-basses": ("Black and Blue Basses", "CC0 1.0", ["core/black-and-blue-basses"], []),
    "surge-xt": ("Surge XT 1.3.4: the synth and its factory patches", "GPL 3", ["core/surge-xt/lib/vst3", "core/surge-xt/share"], ["core/surge-xt/lib/vst3/Surge XT Effects.vst3"]),
    "voices": ("the voices pack: choir breaths, syllables and shouts", "CC0 1.0", ["core/voices"], []),
    "gaps5": ("nylon guitar, solo strings, hand and ensemble percussion", "CC0 1.0; free for any use", ["core/gaps5"], []),
    "audition": ("a short clip of every sound (packs/audition)", "as the sounds", ["audition"], []),
}


def files(root, tops, skip):
    for t in tops:
        p = os.path.join(root, t)
        if os.path.isfile(p): yield p, t; continue
        for r, d, f in os.walk(p):
            d.sort()
            for x in sorted(f):
                rel = os.path.relpath(os.path.join(r, x), root)
                if not any(rel.startswith(s) for s in skip): yield os.path.join(r, x), rel


def relative_samples(data, rel, root):
    """an .sfz with absolute sample paths under the packs folder: the same paths, relative to the .sfz"""
    if root.encode() not in data: return data
    here = os.path.dirname(rel); esc = re.escape(root.encode() + b"/")
    return re.sub(esc + rb"([^\r\n]+)", lambda m: os.path.relpath(m.group(1).decode(), here).encode(), data)


def blank_paths(data, root):
    """a program's debug strings name the folder it was built in: the same length of neutral path, so nothing in the file moves"""
    old = f"{root}/tools".encode(); new = b"/build"; new += b"/." * ((len(old) - len(new)) // 2); new = new.replace(b"/build", b"/build/", 1) if len(new) < len(old) else new
    assert len(new) == len(old); return data.replace(old, new)


def pack(name, root, audition, out):
    what, lic, tops, skip = PACKS[name]; dst = f"{out}/music-kit-{name}.tar.zst"; n = total = 0
    base = os.path.dirname(audition) if name == "audition" else root
    z = subprocess.Popen(["zstd", "-q", "-f", "-12", "-T0", "-o", dst], stdin=subprocess.PIPE)
    with tarfile.open(fileobj=z.stdin, mode="w|", format=tarfile.PAX_FORMAT) as tar:
        for p, rel in files(base, tops, skip):
            if os.path.islink(p): raise SystemExit(f"{p}: a link; pack the file itself")
            data = open(p, "rb").read()
            if rel.endswith(".sfz"): data = relative_samples(data, rel, root)
            if name == "tools": data = blank_paths(data, root)
            if os.path.expanduser("~").encode() in data: raise SystemExit(f"{rel}: still holds a private path")
            i = tarfile.TarInfo(f"packs/{rel}"); i.size = len(data); i.mode = 0o755 if os.access(p, os.X_OK) and name in ("tools", "surge-xt") else 0o644
            i.mtime = 1766448000; i.uid = i.gid = 0; tar.addfile(i, io.BytesIO(data)); n += 1; total += len(data)
    z.stdin.close()
    if z.wait(): raise SystemExit("zstd failed")
    size = os.path.getsize(dst); h = hashlib.sha256()
    if size >= LIMIT: raise SystemExit(f"{dst}: {size} bytes, over GitHub's 2 GiB per file")
    with open(dst, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    return dict(name=name, file=os.path.basename(dst), sha256=h.hexdigest(), bytes=size, unpacked_bytes=total, files=n, what=what, licence=lic)


def main():
    root, audition, out = (os.path.abspath(p) for p in sys.argv[1:4]); names = sys.argv[4:] or list(PACKS); os.makedirs(out, exist_ok=True)
    mf = f"{HERE}/packs.json"; old = {p["name"]: p for p in json.load(open(mf))["packs"]} if os.path.exists(mf) else {}
    for n in names:
        old[n] = pack(n, root, audition, out); print(n, f"{old[n]['bytes'] / 1e6:.0f} MB from {old[n]['unpacked_bytes'] / 1e6:.0f}", flush=True)
        head = {k: v for k, v in json.load(open(mf)).items() if k != "packs"} if os.path.exists(mf) else {"release": "packs-1", "repo": "severian-dev/music-kit"}
        json.dump({**head, "packs": [old[k] for k in PACKS if k in old]}, open(mf + ".tmp", "w"), indent=1); os.replace(mf + ".tmp", mf)


if __name__ == "__main__":
    if len(sys.argv) < 4: print(__doc__); sys.exit(2)
    main()
