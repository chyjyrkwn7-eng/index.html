#!/usr/bin/env python3
"""Any build of the app, as files a tool can serve (384.158).

From 384.158 the app's code is app.js beside index.html (loaded as app.js?v=<APP_BUILD>). A tool that compares against another
build and fetches only `git show REV:index.html` gets, for 384.158 and later, a page with no code. This writes or returns that build
whole.

  python3 tools/oldbuild.py REV DIR      writes DIR/index.html (the code inlined: the page stands on its own wherever it is served),
                                         DIR/app.js when the build has one, version.json, and links ifc/, launch/ and share/
                                         from that build; prints DIR/index.html - pass it as --against to any tool that takes a file
  from oldbuild import html               html(REV) -> that build's index.html as text, its code inlined (for a tool that reads
                                         `git show REV:index.html` and writes it somewhere itself)
Builds before 384.158 come back exactly as `git show` gives them.
"""
import os, re, subprocess, sys, tarfile, io
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_RE = re.compile(r'<script src="app\.js\?v=[^"]*"></script>')

def _show(rev, path):
    r = subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (rev, path)], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None

def html(rev):
    page = _show(rev, "index.html")
    if page is None:
        raise SystemExit("no index.html at " + rev)
    if SRC_RE.search(page):
        code = _show(rev, "app.js") or ""
        page = SRC_RE.sub(lambda m: "<script>" + code.replace("</script", "<\\/script") + "</script>", page, count=1)
    return page

def write(rev, dest):
    os.makedirs(dest, exist_ok=True)
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        want = [m for m in t.getmembers() if m.name.split("/")[0] in ("ifc", "launch", "share", "version.json", "app.js")]
        t.extractall(dest, members=want)
    with open(os.path.join(dest, "index.html"), "w", encoding="utf-8") as f:
        f.write(html(rev))
    return os.path.join(dest, "index.html")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(2)
    print(write(sys.argv[1], sys.argv[2]))
