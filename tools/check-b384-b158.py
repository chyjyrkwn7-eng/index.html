#!/usr/bin/env python3
"""384.158: THE APP'S CODE IN ITS OWN FILE (app.js), SO THE PHONE KEEPS IT COMPILED.

Madison: "Yeah, go ahead and do that. Sounds like that needs to be happen. Do it great." (class switching is a reload of a 12.8MB page; its
9.4MB of code was inline, parsed and compiled again on every launch and every switch; a script file is compiled once and kept.)

 (1) THE FILES: index.html holds no app code (under 4MB, APP_BUILD declared inline), loads exactly one app.js?v=<APP_BUILD>, app.js is there,
     and version.json's build is the same;
 (2) IT RUNS: installed iPhone, each class (a class switch is a reload into the other class) - the page comes up with Home on it,
     every screen-building function defined, no page errors;
 (3) THE INSETS: the code's own safe-area probes (var(--sai-*), set from env() in index.html) read the insets the device has
     (installed Pro Max: 62 top, 34 bottom);
 (4) FASTER AGAIN: a repeat launch (the browser's cache kept, 4x CPU) reaches DOMContentLoaded at least 25% sooner than the same launch of
     the build before it with its code inline (--base REV, default 5322147, 384.157).
Run:  TMPDIR=/dev/shm python3 tools/check-b384-b158.py      (--against REV: (1) and (4) fail on 384.157)
"""
import functools, http.server, importlib.util, io, json, os, re, socket, subprocess, sys, tempfile, threading
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
args = sys.argv[1:]
def arg(n, d=None): return args[args.index(n) + 1] if n in args else d
AGAINST = arg("--against"); BASE = arg("--base", "5322147")
sys.path.insert(0, HERE)
import oldbuild
ok = True; fails = 0
def chk(name, cond, info=""):
    global ok, fails
    ok = ok and bool(cond); fails += 0 if cond else 1
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:300] if info and not cond else ""), flush=True)

def build_dir(rev):
    d = tempfile.mkdtemp(prefix="b158-", dir=os.environ.get("TMPDIR"))
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", rev], capture_output=True, check=True).stdout
    import tarfile
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(d, filter="data", members=[m for m in t.getmembers() if m.name.split("/")[0] in ("index.html", "app.js", "ifc", "launch", "share", "version.json")])
    return d
TEST = build_dir(AGAINST) if AGAINST else ROOT

# ---- (1) the files
html = io.open(os.path.join(TEST, "index.html"), encoding="utf-8").read()
srcs = re.findall(r'<script src="app\.js\?v=([^"]+)"></script>', html)
m = re.search(r'const APP_BUILD = "([^"]+)"', html)
ver = json.load(io.open(os.path.join(TEST, "version.json"))).get("build")
chk("(1) THE FILES: index.html %.2fMB with no app code, APP_BUILD %s inline, one app.js?v= (%s), app.js there (%s), version.json %s" % (
    len(html.encode()) / 1e6, m and m.group(1), srcs, os.path.exists(os.path.join(TEST, "app.js")), ver),
    len(html.encode()) < 4e6 and m and srcs == [m.group(1)] and os.path.exists(os.path.join(TEST, "app.js")) and ver == m.group(1))

def serve(root):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def end_headers(self):
            if self.path.split("?")[0].endswith(".js"): self.send_header("Cache-Control", "max-age=600")
            super().end_headers()
    http.server.ThreadingHTTPServer.handle_error = lambda *a: None
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=root)).serve_forever, daemon=True).start()
    return "http://127.0.0.1:%d/index.html" % port

# ---- (2) and (3): the harness the other gates use, on this build
sys.argv = [sys.argv[0]] + (["--against", AGAINST] if AGAINST else [])
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    for cls in ("academy", "ifc"):
        pg = G.open_dev(br, "promax", inits=[G.seed_init(cls)], dsf=1); G.clear_popups(pg)
        r = pg.evaluate("""()=>({ fns: ['showHome','showSetup','showProfile','showRankings','showUnlockTracks','showCalendar'].filter(n => typeof window[n] !== 'function'),
          home: !!document.querySelector('#stage [data-screen="home"]'), cls: window.NOVA_CLASS || 'academy', build: typeof APP_BUILD === 'string' ? APP_BUILD : null })""")
        chk("(2) IT RUNS [%s]: Home up (%s), every screen builder there (missing %s), build %s, no page errors (%s)" % (cls, r["home"], r["fns"], r["build"], pg.errs[:1]),
            r["home"] and not r["fns"] and r["build"] and not pg.errs, r)
        if cls == "academy":
            sai = pg.evaluate("""()=>{ const p = document.createElement('div'); p.style.cssText = 'position:fixed;left:0;top:0;width:0;height:0;visibility:hidden;padding:var(--sai-top) var(--sai-right) var(--sai-bottom) var(--sai-left)';
              document.body.appendChild(p); const c = getComputedStyle(p); const o = [c.paddingTop, c.paddingBottom].map(parseFloat); p.remove(); return o; }""")
            chk("(3) THE INSETS: the code's probes read top %s, bottom %s (installed Pro Max: 62, 34)" % tuple(sai), sai == [62, 34], sai)
        pg.ctx.close()
    br.close()

# ---- (4) faster again: this build against the one before, each served from its own files, the browser's cache kept between launches
def launches(root):
    url = serve(root)
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(tempfile.mkdtemp(dir=os.environ.get("TMPDIR")), executable_path=G.CHROME, viewport={"width": 440, "height": 956})
        pg = ctx.new_page(); cdp = ctx.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        out = []
        for i in range(5):
            pg.goto(url, wait_until="domcontentloaded")
            out.append(pg.evaluate("()=>Math.round(performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd)"))
            pg.wait_for_timeout(2500)
        ctx.close()
    return out
base_dir = build_dir(BASE)
this, before = launches(TEST), launches(base_dir)
med = lambda xs: sorted(xs)[len(xs) // 2]
t1, t0 = med(this[2:]), med(before[2:])
chk("(4) FASTER AGAIN: a repeat launch at 4x %dms (median of the last three: %s) against %dms with the code inline (%s, %s) - %d%% sooner" % (
    t1, this, t0, BASE, before, round(100 * (1 - t1 / max(1, t0)))), t1 <= .75 * t0)
print("\nALL PASS" if ok else "\n%d FAILED" % fails)
sys.exit(0 if ok else 1)
