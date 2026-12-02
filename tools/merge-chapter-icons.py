#!/usr/bin/env python3
"""Copy the chapter icons AND the chapter objects into index.html (icons: build 384.61; objects: 384.65).

ICONS. Every file tools/chapter-icons/part-*.js holds plain statements of one shape, and only that shape:
    CHAPTER_ICON["Chapter 10: Means of Egress"] = (c) => { ... return `<path .../>...`; };
OBJECTS (384.65, the badge IS the thing). Every file tools/chapter-objects/part-*.js holds plain statements of one shape, and only that:
    CHAPTER_OBJ["Chapter 10: Means of Egress"] = { d: "...", plates: [ ["body", "..."], ... ] };
(helper functions and constants are allowed above them: the files are run after index.html's own OBJ_circle / OBJ_rrect / OBJ_poly).
This script concatenates the icon files (file name order) between
    /* @@CHAPTER_ICON_BEGIN */   and   /* @@CHAPTER_ICON_END */
and the object files between
    /* @@CHAPTER_OBJ_BEGIN */    and   /* @@CHAPTER_OBJ_END */
in index.html, so helpers can draw into separate files without ever editing index.html, and the merge is repeatable.
(384.67) THE OBJECTS ARE BAKED: the object files are RUN here (by tools/chapter-objects/measure.js, under node) and what is written into
index.html is each entry as plain data - CHAPTER_OBJ["..."] = {"d":"...","plates":[...]}; - not the files' code. A part file may compute
its outlines (trace an arc into points, ring a disc with teeth, offset a curve) as freely as it likes: that runs once, at merge time, and
the page reads finished strings (a part file that traced its curves at load cost ~860ms of boot). The part files stay the source.
(384.90) THE SNAPS: tools/chapter-objects/snaps.json (written by tools/chapter-objects/snap.py) holds, per chapter and part, the slivers
that part should own - where it stops a fraction short of the outline or of its neighbour - traced to a polygon in its own units. The
bake appends each to its part's path, but only when the part's path is the very one the snap was traced for (a hash): a part file edited
since bakes unsnapped until snap.py is run again. NOVA_NO_SNAP=1 bakes without them (snap.py itself reads the parts that way). After the object
files it writes a generated table of every silhouette's box (measured by tools/chapter-objects/measure.js under node: the paths are
produced by JavaScript, so only running the files can know them), so the page never has to lay out an SVG to measure a badge.
  python3 tools/merge-chapter-icons.py            write index.html
  python3 tools/merge-chapter-icons.py --check    exit 1 if index.html differs from what the part files would give
  python3 tools/merge-chapter-icons.py --out FILE write the merged page to FILE and leave index.html alone (a helper's scratch copy:
                                                  then  python3 tools/render-chapter-badges.py sheet.png --index FILE --only 3,4)
It refuses (exit 2) a part file that assigns a key twice or that assigns something that is not CHAPTER_ICON["<exact unit name>"] /
CHAPTER_OBJ["<exact unit name>"], a key that is not one of Fire Code's 58 units (read from tools/chapter-icons/units.json) or, for an object, one of the academy's 24 (tools/chapter-objects/academy-units.json, 384.121), an object
with a path the measurer cannot walk, and an object part file that has top-level code the page cannot run."""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import glob, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B, E = "/* @@CHAPTER_ICON_BEGIN */", "/* @@CHAPTER_ICON_END */"
OB, OE = "/* @@CHAPTER_OBJ_BEGIN */", "/* @@CHAPTER_OBJ_END */"
def parts(kind="chapter-icons"):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "tools", kind, "part-*.js"))):
        out.append((os.path.basename(f), open(f, encoding="utf-8").read().rstrip() + "\n"))
    return out
def collect(names, kind, var):
    seen = {}
    for fn, text in parts(kind):
        for m in re.finditer(r'^[ \t]*%s\[("(?:[^"\\]|\\.)*")\]\s*=' % var, text, re.M):
            k = json.loads(m.group(1))
            if k not in names: print("%s: %r is not a Fire Code or academy unit" % (fn, k)); sys.exit(2)
            if k in seen: print("%s: %r is already drawn in %s" % (fn, k, seen[k])); sys.exit(2)
            seen[k] = fn
        stray = [l for l in text.split("\n") if l.lstrip().startswith(var) and not re.match(r'^[ \t]*%s\["' % var, l)]
        if stray: print("%s: a %s line that is not %s[\"...\"] =: %r" % (fn, var, var, stray[0][:80])); sys.exit(2)
    return seen
def fnv(s):
    h = 2166136261
    for ch in s:
        h ^= ord(ch); h = (h * 16777619) & 0xffffffff
    d = "0123456789abcdefghijklmnopqrstuvwxyz"; o = ""
    while True:
        o = d[h % 36] + o; h //= 36
        if not h: return o
def apply_snaps(baked):
    """(384.90) each part's slivers appended to its path, where its path is the one they were traced for"""
    f = os.path.join(ROOT, "tools", "chapter-objects", "snaps.json")
    if os.environ.get("NOVA_NO_SNAP") or not os.path.exists(f): return 0
    snaps = json.load(open(f, encoding="utf-8")); n = 0
    for fn, entries in baked:
        for k, e in entries:
            sn = snaps.get(k)
            if not sn or sn.get("sil") != fnv(e.get("d", "")): continue
            for idx, v in sn.get("plates", {}).items():
                i = int(idx); pl = e.get("plates") or []
                if i < len(pl) and isinstance(pl[i], list) and len(pl[i]) > 1 and isinstance(pl[i][1], str) and fnv(pl[i][1]) == v["h"]:
                    pl[i][1] = pl[i][1] + " " + v["add"]; n += 1
    return n
def main():
    units = json.load(open(os.path.join(ROOT, "tools", "chapter-icons", "units.json"), encoding="utf-8"))
    names = [u[0] for u in units]
    # (384.121) the police academy's 24 units are pins too (tools/chapter-objects/part-6-academy.js); objects only, never icons
    acad = json.load(open(os.path.join(ROOT, "tools", "chapter-objects", "academy-units.json"), encoding="utf-8"))
    seen = collect(names, "chapter-icons", "CHAPTER_ICON")
    objs = collect(names + acad, "chapter-objects", "CHAPTER_OBJ")
    body = "".join("/* ---- %s ---- */\n%s" % (fn, t) for fn, t in parts())
    p = os.path.join(ROOT, "index.html"); s = open(p, encoding="utf-8").read()
    i, j = s.index(B) + len(B), s.index(E)
    new = s[:i] + "\n" + body + s[j:]
    obody = ""
    if objs:
        # measure against the page as it will be (the helpers come from it), with its object block still empty
        tmp = os.path.join(ROOT, ".merge-measure.html")
        try:
            open(tmp, "w", encoding="utf-8").write(new)
            r = subprocess.run(["node", os.path.join(ROOT, "tools", "chapter-objects", "measure.js"), "--index", tmp], capture_output=True, text=True)
        finally:
            if os.path.exists(tmp): os.remove(tmp)
        try: m = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception: print("the measurer printed nothing usable:", r.stdout[-300:], r.stderr[-300:]); sys.exit(2)
        if m["errors"]: print("object part files: " + "; ".join(m["errors"][:5])); sys.exit(2)
        missing = [k for k in objs if k not in m["bbox"]]
        if missing: print("not measured: %r" % missing[:3]); sys.exit(2)
        # the entries as the part files leave them, file by file, as plain data (baked: nothing a part file computes runs at boot)
        apply_snaps(m.get("baked", []))
        for fn, entries in m.get("baked", []):
            obody += "/* ---- %s (baked by tools/merge-chapter-icons.py: edit the part file, then merge) ---- */\n" % fn
            for k, e in entries:
                obody += "CHAPTER_OBJ[%s] = %s;\n" % (json.dumps(k, ensure_ascii=False), json.dumps(e, ensure_ascii=False, separators=(",", ":")))
        if sum(len(e) for _, e in m.get("baked", [])) != len(objs): print("the measurer baked %d entries for %d keys" % (sum(len(e) for _, e in m.get("baked", [])), len(objs))); sys.exit(2)
        obody += "/* ---- generated by tools/merge-chapter-icons.py: every silhouette's box [x, y, w, h] ---- */\nObject.assign(CHAPTER_OBJ_BBOX, %s);\n" % json.dumps({k: m["bbox"][k] for k in sorted(m["bbox"])}, ensure_ascii=False, separators=(",", ":"))
    oi, oj = new.index(OB) + len(OB), new.index(OE)
    new = new[:oi] + "\n" + obody + new[oj:]
    if "--check" in sys.argv:
        print("in step" if new == s else "index.html differs from the part files (run tools/merge-chapter-icons.py)")
        sys.exit(0 if new == s else 1)
    if "--out" in sys.argv:
        o = sys.argv[sys.argv.index("--out") + 1]; os.makedirs(os.path.dirname(os.path.abspath(o)), exist_ok=True)
        open(o, "w", encoding="utf-8").write(new); print("wrote %s (%d icon(s), %d object(s))" % (o, len(seen), len(objs))); return
    open(p, "w", encoding="utf-8").write(new)
    print("merged %d icon(s) from %d file(s), %d object(s) from %d file(s)" % (len(seen), len(parts()), len(objs), len(parts("chapter-objects"))))
if __name__ == "__main__":
    main()
