#!/usr/bin/env python3
"""384.159: THE START-UP SCREEN (Get Started).

Madison: "The sign in button in the top right during the start up screen, remove that. I just saw someone click it and then they
didn't get to scroll through the thing to see the stuff." / "The start up screen. Show the sprinkler and fire extinguisher hundo
effect and something else showing the rewards too, would be cool"

 (1) NO SIGN IN ON IT: a first visit opens on Get Started and no control on it says Sign in - at its first frame, and at its end;
     its one way on is Let's get started, which leads to Welcome, whose first button is Sign in (44px+, on screen);
 (2) THE HUNDO SCENE IS FIRE CODE'S: its clip is landing/hundofc.mp4 (two 100%s, the Sprinklers and the Extinguisher, recorded by
     tools/record-landing-fx.py, which names both effects), between the PDF scene and the badges scene;
 (3) A REWARDS SCENE: landing/rewards.mp4, after the rank scene and before Customize;
 (4) THE CLIPS ARE GOOD: each h264 yuv420p 780x1690 at 30 fps, no audio, 10-30 s, under 3.2 MB, every frame decodes, its poster is its
     first frame - and it moves (its frames are not one still picture);
 (5) one clip a scene, two more beside the title; the page loads no clip it does not show (every src is a file in landing/).
Run:  TMPDIR=/dev/shm python3 tools/check-b384-b159.py      (--against REV: fails (1)-(3) on 384.158)
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import functools, http.server, io, json, os, re, socket, subprocess, sys, tempfile, threading, tarfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
args = sys.argv[1:]
AGAINST = args[args.index("--against") + 1] if "--against" in args else None
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
ok = True; fails = 0
def chk(name, cond, info=""):
    global ok, fails
    ok = ok and bool(cond); fails += 0 if cond else 1
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:300] if info and not cond else ""), flush=True)

def tree(rev):
    d = tempfile.mkdtemp(prefix="b159-", dir=os.environ.get("TMPDIR"))
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(d, filter="data", members=[m for m in t.getmembers() if m.name.split("/")[0] in ("index.html", "app.js", "landing", "launch", "ifc", "share", "version.json", "tools")])
    return d
TEST = tree(AGAINST) if AGAINST else ROOT

def serve(root):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.handle_error = lambda *a: None
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=root)).serve_forever, daemon=True).start()
    return "http://127.0.0.1:%d/index.html" % port
URL = serve(TEST)

from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=CHROME)
    ctx = br.new_context(viewport={"width": 440, "height": 956}, device_scale_factor=1, is_mobile=True, has_touch=True)
    ctx.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(URL); pg.wait_for_timeout(4200)
    pg.evaluate("()=>document.getElementById('splashscreen')?.remove()")
    SIGNIN = """()=>{ const p = document.querySelector('.gs-page'); if(!p) return { gs: false };
      const hit = [...p.querySelectorAll('button, a, [role=button]')].filter(b => /sign\\s*in/i.test(b.textContent + ' ' + (b.getAttribute('aria-label') || '')));
      return { gs: true, signin: hit.map(b => b.className), go: !!p.querySelector('.gs-go') }; }"""
    a = pg.evaluate(SIGNIN)
    pg.evaluate("()=>{ const s = document.querySelector('.gs-scroll'); s.scrollTop = s.scrollHeight; }"); pg.wait_for_timeout(1600)
    b = pg.evaluate(SIGNIN)
    chk("(1) NO SIGN IN ON IT: a first visit opens on Get Started (%s) and nothing on it says Sign in, first frame %s, at the end %s" % (a.get("gs"), a.get("signin"), b.get("signin")),
        a.get("gs") and not a.get("signin") and not b.get("signin"), [a, b])
    ready = pg.evaluate("()=>{ const g = document.querySelector('.gs-bar.is-ready .gs-go'); return !!g; }")
    pg.evaluate("()=>document.querySelector('.gs-go').click()"); pg.wait_for_timeout(2600)
    w = pg.evaluate("""()=>{ const s = document.querySelector('[data-screen="welcome"] .welcome-signin'); const r = s ? s.getBoundingClientRect() : null;
      return { welcome: !!document.querySelector('[data-screen="welcome"]'), h: r ? Math.round(r.height) : 0, on: !!r && r.top >= 0 && r.bottom <= innerHeight,
               first: !!s && s === document.querySelector('[data-screen="welcome"] button:not([hidden])') }; }""")
    chk("(1) ...its way on is Let's get started (up at the end: %s), which leads to Welcome, whose first button is Sign in: %s" % (ready, w),
        ready and w["welcome"] and w["h"] >= 44 and w["on"] and w["first"], w)
    pg.evaluate("()=>showGetStarted()"); pg.wait_for_timeout(1200)
    r = pg.evaluate("""()=>({ keys: [...document.querySelectorAll('.gs-scene video')].map(v => v.dataset.gs),
      srcs: [...document.querySelectorAll('.gs-page video')].map(v => v.getAttribute('src')), scenes: document.querySelectorAll('.gs-scene').length })""")
    k = r["keys"]
    pos = lambda x: k.index(x) if x in k else -1
    chk("(2) THE HUNDO SCENE IS FIRE CODE'S: hundofc, between the PDF scene and the badges (%s)" % k,
        "hundofc" in k and pos("ifc") < pos("hundofc") < pos("badges"), k)
    chk("(3) A REWARDS SCENE: rewards, after the rank scene and before Customize (%s)" % k,
        "rewards" in k and pos("rank") < pos("rewards") < pos("customize"), k)
    chk("(5) one clip a scene, two beside the title (%d scenes, %d clips), every one a file in landing/" % (r["scenes"], len(r["srcs"])),
        len(r["srcs"]) == r["scenes"] + 2 and len(k) == r["scenes"] and all(os.path.isfile(os.path.join(TEST, s)) for s in r["srcs"]),
        [s for s in r["srcs"] if not os.path.isfile(os.path.join(TEST, s))])
    chk("no page errors (%s)" % errs[:1], not errs, errs)
    ctx.close(); br.close()

# ---- (4) the clips
rec = os.path.join(TEST, "tools", "record-landing-fx.py")
rsrc = open(rec, encoding="utf-8").read() if os.path.isfile(rec) else ""
chk("(2) the recorder plays both effects in Fire Code (Sprinklers 'underwater', Extinguisher 'fireworks')",
    bool(re.search(r'hundo_segment\([^)]*"underwater"', rsrc)) and bool(re.search(r'hundo_segment\([^)]*"fireworks"', rsrc)))
from PIL import Image, ImageChops, ImageStat
for name in ("hundofc", "rewards"):
    mp4, jpg = os.path.join(TEST, "landing", name + ".mp4"), os.path.join(TEST, "landing", name + ".jpg")
    if not (os.path.isfile(mp4) and os.path.isfile(jpg)):
        chk("(4) landing/%s.mp4 and its poster are there" % name, False, [mp4, jpg]); continue
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", mp4], capture_output=True, text=True).stdout or "{}")
    vs = [s for s in pr.get("streams", []) if s.get("codec_type") == "video"]; au = [s for s in pr.get("streams", []) if s.get("codec_type") == "audio"]
    v = vs[0] if vs else {}
    dur, size = float(pr.get("format", {}).get("duration", 0)), os.path.getsize(mp4)
    dec = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-f", "null", "-"], capture_output=True, text=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", "fps=1,scale=195:422", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = 195 * 422 * 3
    ims = [Image.frombytes("RGB", (195, 422), raw[i * n:(i + 1) * n]) for i in range(len(raw) // n)]
    moves = max((sum(ImageStat.Stat(ImageChops.difference(ims[0], x)).mean) / 3 for x in ims[1:]), default=0)
    first = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    fa = Image.open(io.BytesIO(first)).convert("RGB"); fb = Image.open(jpg).convert("RGB").resize(fa.size)
    pdiff = sum(ImageStat.Stat(ImageChops.difference(fa, fb)).mean) / 3
    chk("(4) %s: h264 %s %sx%s at %s, audio %d, %.1fs, %d KB, decodes clean %s, poster = first frame (%.1f), moves (%.0f)" % (
        name, v.get("pix_fmt"), v.get("width"), v.get("height"), v.get("r_frame_rate"), len(au), dur, size // 1024, dec.returncode == 0 and not dec.stderr.strip(), pdiff, moves),
        v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p" and v.get("width") == 780 and v.get("height") == 1690 and v.get("r_frame_rate") == "30/1"
        and not au and 10 <= dur <= 30 and size < 3.2 * 1024 * 1024 and dec.returncode == 0 and not dec.stderr.strip() and pdiff < 6 and moves > 8)
print("\nALL PASS" if ok else "\n%d FAILED" % fails)
sys.exit(0 if ok else 1)
