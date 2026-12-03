#!/usr/bin/env python3
"""384.160: SMOOTH ON A LAPTOP.

Madison: "When finishing a test and the score box comes up, it glitches as the bar progresses, it like skips or something, fix
that." / "This app needs to run extremely smooth on a windows computer."

 (1) NOTHING THAT COUNTS EVER SKIPS: a unit run finished at a laptop's size (1366x768) with the CPU slowed 4x (Chromium's own
     throttle - a slow Windows laptop). While the grade's number, the XP number or the XP bar is moving (from each one's first move
     to its last, read off the page every frame) no gap between two frames is longer than GAP_MS (200ms at 4x: ~50ms, three frames,
     on a fast machine). Measured on 384.159: gaps of ~1000ms in them - the badge coins' idle warm-ups (warmBadgeCoinFaces:
     renderBadgeStrike, renderObjPin, the back face) ran in the half-seconds between the counts and ran on into them.
 (2) ...AND THE REVEAL AS A WHOLE NEVER HANGS: from the grade's first move to .rs-done (the reveal finished - the badge case scene
     the fixture's handed-out badge plays included) no gap is longer than WHOLE_MS. Held off for the reveal, the warm-ups left the
     case scene to draw its coin and the held badges cold (~1.5s at 4x): the badge a run is about to earn, and the case's held ones,
     are drawn while its last question is up. What is left there is the case's own first layout (~300ms at 4x with this probe's
     per-frame reads), under WHOLE_MS.
 Each with a 75% run (3 wrong) and a 100% (its effect plays). The last question is read for 2.5s before See results, as a person does.
 (3) THE LIGHTER LOOK ON A COMPUTER WITHOUT ITS GRAPHICS CARD: this sandbox's Chromium draws in software (SwiftShader), as Chrome on
     Windows does with hardware acceleration off. At 1536x864 @1.25 (a 15" Windows laptop at 125%):
     (a) it comes on by itself: with navigator.webdriver hidden (a person's browser), html gets .fx-lite and class26e.fxlite records
         why ("on|gpu <the renderer>|<build>"); with it showing (an automated browser) nothing changes - the other gates see the full look;
     (b) a device it is recorded for starts with it (html.fx-lite at the first Home), and there Home's big moving layers stand still
         (no infinite animation left on the orbit layers, the glow, the plasma; the tiny flares to find keep their shimmer) and Profile's SVG loops are held;
     (c) it is worth it: Home and Profile's frames, counted over 2.5s each, full and light - the light look's share of frames over 25ms
         is at most half the full look's on Home, and Profile's light look has none of its SVG loops running.
Run:  TMPDIR=/dev/shm python3 tools/check-b384-b160.py      (--against REV: fails (1), (2) and (3) on 384.159)
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, io, os, subprocess, sys, tarfile, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
args = sys.argv[1:]
AGAINST = args[args.index("--against") + 1] if "--against" in args else None
GAP_MS, WHOLE_MS = 200, 800
ok = True; fails = 0
def chk(name, cond, info=""):
    global ok, fails
    ok = ok and bool(cond); fails += 0 if cond else 1
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info and not cond else ""), flush=True)

def tree(rev):
    d = tempfile.mkdtemp(prefix="b160-", dir=os.environ.get("TMPDIR"))
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(d, filter="data", members=[m for m in t.getmembers() if m.name.split("/")[0] in ("index.html", "app.js", "landing", "launch", "ifc", "share", "version.json")])
    return d
TEST = tree(AGAINST) if AGAINST else ROOT

spec = importlib.util.spec_from_file_location("rl", os.path.join(HERE, "record-landing.py"))
rl = importlib.util.module_from_spec(spec); spec.loader.exec_module(rl)
rl.ROOT = TEST   # serve the build under test
from playwright.sync_api import sync_playwright

# per frame: ms, the grade's number, whether the reveal is done, the XP number, the XP bar's fill (its drawn width: a card moving is not the bar filling)
PROBE = """()=>{ const out = window.__rs = []; const t0 = performance.now();
  const step = now => { const g = document.querySelector('.rs-grade'); if(g){ const pc = g.querySelector('.rs-pct');
      const xn = document.querySelector('.rs-xptotal-num'), xf = document.querySelector('.results-level-track .xpbar-fill');
      out.push([Math.round(now - t0), pc ? pc.textContent : '', !!document.querySelector('.rs-done'), xn ? xn.textContent : '',
                xf ? Math.round(xf.getBoundingClientRect().width * 10) / 10 : null]); }
    if(out.length < 2400) requestAnimationFrame(step); };
  requestAnimationFrame(step); }"""

def run(br, port, wrong, unit="Identity Crimes"):
    ctx = br.new_context(viewport={"width": 1366, "height": 768}, device_scale_factor=1)
    ctx.add_init_script(rl.init_script(rl.SEED, ""))
    ctx.add_init_script("try{ localStorage.setItem('class26e.season','normal'); }catch(e){}")
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("http://127.0.0.1:%d/index.html" % port); pg.wait_for_timeout(3500)
    rl.settle(pg)
    pg.evaluate("()=>showHome()"); pg.wait_for_timeout(500)
    rl.start_unit_run(pg, unit)
    n = pg.evaluate("()=>order.length")
    for k in range(n):
        p = pg.evaluate("()=>pos")
        right = k >= wrong
        pg.evaluate("""(right)=>{ const r = correctSlot(order[pos]); const all = [...document.querySelectorAll('.qpanel .choice')];
          const c = right ? all.find(x => x.dataset.index === String(r)) : all.find(x => x.dataset.index !== String(r)); c && c.click(); }""", right)
        pg.wait_for_timeout(300)
        if not right:
            pg.evaluate("()=>{ const r = correctSlot(order[pos]); const c = document.querySelector('.qpanel .choice[data-index=\"' + r + '\"]'); c && !c.disabled && c.click(); }")
            pg.wait_for_timeout(300)
        if k < n - 1:
            for _ in range(100):
                pg.evaluate("()=>document.getElementById('nextbtn')?.click()"); pg.wait_for_timeout(120)
                if pg.evaluate("()=>pos") != p: break
            pg.wait_for_timeout(500)
    pg.wait_for_timeout(2500)   # the last answer read, as a person does, before See results
    cdp = ctx.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    pg.evaluate(PROBE)
    pg.evaluate("()=>document.getElementById('nextbtn')?.click()")
    for _ in range(150):
        pg.wait_for_timeout(500)
        if pg.evaluate("()=>!!document.querySelector('.rs-done')"): break
    pg.wait_for_timeout(400)
    rows = pg.evaluate("()=>window.__rs")
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    ctx.close()
    return rows, errs

FPS = """(ms)=>new Promise(res => { const f = []; let last = performance.now(); const t0 = last;
  const step = now => { f.push(now - last); last = now; if(now - t0 < ms) requestAnimationFrame(step); else res(f.slice(1)); }; requestAnimationFrame(step); })"""
# what is still moving for ever on a screen (a flare to find on an orbit is a tiny thing, and a game piece: it keeps its shimmer)
LOOPS = """(sel)=>document.getAnimations().filter(a => { const t = a.effect && a.effect.target; const tm = a.effect && a.effect.getTiming ? a.effect.getTiming() : {};
  return tm.iterations === Infinity && a.playState === 'running' && t && t.closest && t.closest(sel) && !t.closest('.cosmic-flare-dot'); }).map(a => a.animationName || '?')"""
HOME_BIG = ".cosmic-hero-orbitlayer, .cosmic-hero-glowbox, .cosmic-plasma"
PROFILE_SVG = ".screen-profile .rank-emblem-svg, .screen-profile .avatarchar-svg"

def fx_page(br, port, hide_webdriver=False, lite=False):
    ctx = br.new_context(viewport={"width": 1536, "height": 864}, device_scale_factor=1.25)
    ctx.add_init_script(rl.init_script(rl.SEED, ""))
    if hide_webdriver: ctx.add_init_script("Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false });")
    if lite: ctx.add_init_script("try{ localStorage.setItem('class26e.fxlite', 'on|gate|x'); }catch(e){}")
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("http://127.0.0.1:%d/index.html" % port); pg.wait_for_timeout(3500); rl.settle(pg)
    return ctx, pg, errs

def fx_section(br, port):
    st = lambda pg: pg.evaluate("()=>[document.documentElement.classList.contains('fx-lite'), localStorage.getItem('class26e.fxlite') || '']")
    ctx, pg, errs = fx_page(br, port, hide_webdriver=True)
    pg.evaluate("()=>showHome()"); pg.wait_for_timeout(7000)
    a = st(pg); rend = pg.evaluate("""()=>{ try{ const gl = document.createElement('canvas').getContext('webgl'); const x = gl.getExtension('WEBGL_debug_renderer_info');
      return String(gl.getParameter(x.UNMASKED_RENDERER_WEBGL)); }catch(e){ return 'no webgl'; } }""")
    ctx.close()
    ctx, pg, errs2 = fx_page(br, port)
    pg.evaluate("()=>showHome()"); pg.wait_for_timeout(7000)
    b = st(pg); ctx.close()
    chk("(3a) IT COMES ON BY ITSELF where the page is drawn in software (%s): on %s, recorded %r; in an automated browser it stays off (%s)" % (rend[:60], a[0], a[1][:90], b),
        a[0] and a[1].startswith("on|gpu ") and a[1].endswith("|" + BUILD) and not b[0] and not b[1], [a, b])
    rows = {}
    for lite in (False, True):
        ctx, pg, e = fx_page(br, port, lite=lite)
        pg.evaluate("()=>showHome()"); pg.wait_for_timeout(4500)
        on = pg.evaluate("()=>document.documentElement.classList.contains('fx-lite')")
        hl = pg.evaluate(LOOPS, HOME_BIG); hf = pg.evaluate(FPS, 2500)
        pg.evaluate("()=>showProfile()"); pg.wait_for_timeout(4500)
        pl = pg.evaluate(LOOPS, PROFILE_SVG); pf = pg.evaluate(FPS, 2500)
        rows[lite] = dict(on=on, hl=hl, pl=pl, h=(round(1000 * len(hf) / sum(hf), 1), sum(x > 25 for x in hf), len(hf)),
                          p=(round(1000 * len(pf) / sum(pf), 1), sum(x > 25 for x in pf), len(pf)), errs=e)
        ctx.close()
    F, L = rows[False], rows[True]
    chk("(3b) A DEVICE IT IS RECORDED FOR STARTS WITH IT (%s) and Home's big layers stand still (%d loops running there; %d in the full look), Profile's SVG loops held (%d; %d full)"
        % (L["on"], len(L["hl"]), len(F["hl"]), len(L["pl"]), len(F["pl"])),
        L["on"] and not F["on"] and not L["hl"] and F["hl"] and not L["pl"] and F["pl"], [L["hl"][:5], L["pl"][:5]])
    share = lambda r: r[1] / max(1, r[2])
    chk("(3c) IT IS WORTH IT (in software, 1536x864 @1.25): Home %.1f fps, %d/%d frames over 25ms full -> %.1f fps, %d/%d light; Profile %.1f fps (%d/%d) -> %.1f fps (%d/%d)"
        % (F["h"][0], F["h"][1], F["h"][2], L["h"][0], L["h"][1], L["h"][2], F["p"][0], F["p"][1], F["p"][2], L["p"][0], L["p"][1], L["p"][2]),
        share(F["h"]) > 0 and share(L["h"]) <= share(F["h"]) / 2 and share(L["p"]) <= share(F["p"]) / 2 + .02, rows)
    chk("(3) ...and no page errors", not (errs or errs2 or F["errs"] or L["errs"]), [errs, errs2, F["errs"], L["errs"]])

import re as _re
BUILD = _re.search(r'const APP_BUILD = "([^"]+)"', appsrc.raw_open(os.path.join(TEST, "index.html"), encoding="utf-8").read()).group(1)
srv, port = rl.serve()
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=rl.CHROME)
    if "--only-fx" in args: fx_section(br, port); br.close(); srv.shutdown(); print("\nALL PASS" if ok else "\n%d FAILED" % fails); sys.exit(0 if ok else 1)
    for wrong, label in ((3, "75%"), (0, "100%")):
        rows, errs = run(br, port, wrong)
        moved = next((i for i, r in enumerate(rows) if r[1] and r[1] != rows[0][1]), None)
        done = next((i for i, r in enumerate(rows) if r[2]), None)
        if moved is None or done is None or done <= moved:
            chk("(1) %s run: the grade counted (%s) and the reveal finished (%s)" % (label, moved, done), False, rows[:3]); continue
        # each moving thing's stretch: its first change to its last
        spans = {}
        for col, nm in ((1, "grade"), (3, "XP number"), (4, "XP bar")):
            ch = [i for i in range(1, len(rows)) if rows[i][col] != rows[i - 1][col] and rows[i][col] not in ("", None) and rows[i - 1][col] not in ("", None)]
            if ch: spans[nm] = (ch[0] - 1, ch[-1])
        out = []
        for nm, (i0, i1) in spans.items():
            seg = rows[i0:i1 + 1]
            g = max(((b[0] - a[0], a[0]) for a, b in zip(seg, seg[1:])), default=(0, 0))
            out.append((nm, len(seg), round((seg[-1][0] - seg[0][0]) / 1000, 1), g[0], g[1]))
        chk("(1) NOTHING THAT COUNTS EVER SKIPS (%s run, 1366x768, CPU 4x): %s - every gap under %dms" % (label,
            "; ".join("%s %d frames over %.1fs, longest gap %dms at %dms" % o for o in out), GAP_MS),
            len(spans) == 3 and all(o[3] < GAP_MS for o in out), spans)
        win = rows[moved:done + 1]
        gaps = [(b[0] - a[0], a[0]) for a, b in zip(win, win[1:])]
        worst = max(gaps)
        chk("(2) ...AND THE REVEAL NEVER HANGS (%s run): %d frames over %.1fs from the count's start to .rs-done, longest gap %dms at %dms - under %dms"
            % (label, len(win), (win[-1][0] - win[0][0]) / 1000, worst[0], worst[1], WHOLE_MS),
            worst[0] < WHOLE_MS, sorted(gaps, reverse=True)[:5])
        chk("(1) ...and no page errors (%s)" % errs[:1], not errs, errs)
    fx_section(br, port)
    br.close()
srv.shutdown()
print("\nALL PASS" if ok else "\n%d FAILED" % fails)
sys.exit(0 if ok else 1)
