#!/usr/bin/env python3
"""384.161: FIRE CODE'S SIGN-UP, SHORT; THE SWIPE TO THE NEXT QUESTION ON A LAPTOP.

Madison: "Yes, 20 screens long is too much. We need to make that shorter" / "I used Google Chrome." / "I meant swiping to the next
question".

 (1) FIRE CODE'S SIGN-UP IS NO LONGER THAN THE ACADEMY'S, PLUS ITS CLASS: read off the page (novaIntroLines, the script Nova plays), a
     sign-up for Fire Code alone - its first half (part 1, where the account is made) and its second (part 2, in Fire Code) together -
     is at most the academy's sign-up introduction (part 0, 384.23's short one: 8 boxes) plus Fire Code's three boxes about the class
     and the one box that hands over between the halves ("Now let's open Fire Code"). 384.160: 9 + 20 = 29 against 8 + 4.
 (1b) ...and nothing a person has to DO or be told is gone: the first half asks the name and the partner and shows the sync code, and
     ends on opening Fire Code; the second welcomes them to Fire Code, says the amendment rule (384 ui3) and ends handing over.
 (2) THE LIGHTER LOOK'S SWIPE: with html.fx-lite (class26e.fxlite set), a finger pulling the question left at 1536x864 shows the next
     question's stand-in with NO filter on it (nothing re-blurred every frame), and its words not drawn sharp (no fill: their glow only).
     Without fx-lite the stand-in is blurred as before.
 (3) SLOW SWIPES PUT IT ON: a computer whose browser names a real graphics card (the WebGL renderer stubbed to one, so the renderer
     test does not decide) and navigator.webdriver hidden (a person's browser). A slow machine's swipe is stood in for by 30ms of work
     in every frame while a question slides (html.q-sliding) - slowing this CPU does not do it: the cost of a swipe is drawing, off the
     main thread. Three such swipes turn html.fx-lite on and record "on|slides ..."; the same three without the work, in a fresh page,
     do not.
 (4) THE DOTS CLEAR CHAT AND PAUSE. Madison: "I feel like these two buttons are a smidge too close to the progress blocks ... SLIGHTLY move
     the progress down ... Ensure that's everywhere". A drill on a phone (SE 375x667, Pro Max 440x956): the dots' top is more than 10px
     under the lower of the two buttons (it was 8.4-8.8), the same paused; on an iPad (834x1194, 1194x834) the bar - which sits beside
     the two, fixed in the corner - ends short of the chat button instead of running under it (it ran 165px / 16px under).
Run:  TMPDIR=/tmp python3 tools/check-b384-b161.py      (--against REV: fails (1), (2) and (3) on 384.160, (4) on d43b123)
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, io, json, os, subprocess, sys, tarfile, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
args = sys.argv[1:]
AGAINST = args[args.index("--against") + 1] if "--against" in args else None
ok = True; fails = 0
def chk(name, cond, info=""):
    global ok, fails
    ok = ok and bool(cond); fails += 0 if cond else 1
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info and not cond else ""), flush=True)

def tree(rev):
    d = tempfile.mkdtemp(prefix="b161-", dir=os.environ.get("TMPDIR"))
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(d, filter="data", members=[m for m in t.getmembers() if m.name.split("/")[0] in ("index.html", "app.js", "landing", "launch", "ifc", "share", "version.json")])
    return d
TEST = tree(AGAINST) if AGAINST else ROOT

spec = importlib.util.spec_from_file_location("rl", os.path.join(HERE, "record-landing.py"))
rl = importlib.util.module_from_spec(spec); spec.loader.exec_module(rl)
rl.ROOT = TEST
spec = importlib.util.spec_from_file_location("rlfx", os.path.join(HERE, "record-landing-fx.py"))
fx = importlib.util.module_from_spec(spec); spec.loader.exec_module(fx)
from playwright.sync_api import sync_playwright

# the script Nova plays for each sign-up, as the page builds it: each box's words (a function is called, as the box would)
SCRIPT = """(o)=>{ try{ return novaIntroLines(o).map(l => ({ text: String(typeof l.text === 'function' ? l.text() : l.text),
  ask: l.ask === novaAskName ? 'name' : l.ask === novaAskCharacter ? 'char' : l.ask ? 'other' : '', final: !!l.final })); }catch(e){ return String(e); } }"""
STUB_GPU = """(()=>{ const hook = P => { const g = P.getParameter; P.getParameter = function(p){ if(p === 37446) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)'; return g.call(this, p); }; };
  try{ hook(WebGLRenderingContext.prototype); }catch(e){} try{ hook(WebGL2RenderingContext.prototype); }catch(e){} })();"""
SLOW_SLIDE = """(()=>{ const burn = () => { if(document.documentElement.classList.contains('q-sliding')){ const t = performance.now(); while(performance.now() - t < 30){} }
  requestAnimationFrame(burn); }; requestAnimationFrame(burn); })();"""
DRAG = """([x0, y, dist, ms, lift])=>new Promise(res => { const tg = document.elementFromPoint(x0, y);
  const mk = (type, x) => { const t = new Touch({ identifier: 1, target: tg, clientX: x, clientY: y, pageX: x, pageY: y + scrollY });
    tg.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true, touches: type === 'touchend' ? [] : [t], targetTouches: type === 'touchend' ? [] : [t], changedTouches: [t] })); };
  mk('touchstart', x0); const t0 = performance.now(); let last = x0;
  const step = now => { const u = Math.min(1, (now - t0) / ms); last = x0 - dist * u; mk('touchmove', last);
    if(u < 1) requestAnimationFrame(step); else { if(lift) mk('touchend', last); res(true); } };
  requestAnimationFrame(step); })"""
STANDIN = """()=>{ const w = document.querySelector('.q-blurpair'); if(!w) return null; const soft = w.children[0];
  const t = soft.querySelector('.qtext') || soft; const cs = getComputedStyle(t);
  return { filter: getComputedStyle(soft).filter, fill: cs.webkitTextFillColor, color: cs.color, glow: cs.textShadow !== 'none' }; }"""

def laptop(br, port, init=(), cpu=1):
    ctx = br.new_context(viewport={"width": 1536, "height": 864}, device_scale_factor=1.25, has_touch=True)
    ctx.add_init_script(rl.init_script(rl.SEED, ""))
    ctx.add_init_script("try{ localStorage.setItem('class26e.season','normal'); }catch(e){}")
    for s in init: ctx.add_init_script(s)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("http://127.0.0.1:%d/index.html" % port); pg.wait_for_timeout(3500); rl.settle(pg)
    pg.evaluate("()=>showHome()"); pg.wait_for_timeout(600)
    rl.start_unit_run(pg, "Identity Crimes")
    cdp = ctx.new_cdp_session(pg)
    if cpu > 1: cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
    return ctx, pg, errs

def answer_and_box(pg):
    pg.evaluate("()=>{ const r = correctSlot(order[pos]); document.querySelector('.qpanel .choice[data-index=\"' + r + '\"]').click(); }")
    pg.wait_for_timeout(1500)
    b = pg.evaluate("()=>{ const r = document.querySelector('.qpanel').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
    return b[0] + b[2] * .8, b[1] + min(b[3] * .3, 260), b[2]

srv, port = rl.serve()
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=rl.CHROME)

    # ---- (1) the sign-up's script, read in Fire Code's page (part 1 and 2 are said there and in the page before it alike)
    ctx = br.new_context(viewport={"width": 440, "height": 956}, device_scale_factor=1)
    ctx.add_init_script(rl.init_script(fx.SEED_IFC_OUTER, "")); ctx.add_init_script(fx.IN_IFC)
    pg = ctx.new_page(); pg.goto("http://127.0.0.1:%d/index.html" % port); pg.wait_for_timeout(3500)
    cls = pg.evaluate("()=>window.NOVA_CLASS")
    acad = pg.evaluate(SCRIPT, {"signup": True, "part": 0})
    p1 = pg.evaluate(SCRIPT, {"signup": True, "part": 1})
    p2 = pg.evaluate(SCRIPT, {"signup": True, "part": 2})
    ctx.close()
    good = all(isinstance(x, list) for x in (acad, p1, p2))
    if not good:
        chk("(1) the scripts could be read (%s)" % cls, False, [acad, p1, p2][:3])
    else:
        n1, n2, na = len(p1), len(p2), len(acad)
        chk("(1) FIRE CODE'S SIGN-UP IS NO LONGER THAN THE ACADEMY'S PLUS ITS CLASS: %d + %d = %d boxes, against the academy's %d + Fire Code's 3 + the hand-off = %d"
            % (n1, n2, n1 + n2, na, na + 4), n1 + n2 <= na + 4, [l["text"][:40] for l in p1 + p2])
        asks = {l["ask"] for l in p1}
        code = any("sync code" in l["text"].lower() for l in p1)
        chk("(1b) ...the first half asks the name and the partner (%s), shows the sync code (%s), ends opening Fire Code (%r)"
            % (sorted(asks - {""}), code, p1[-1]["text"]), {"name", "char"} <= asks and code and p1[-1]["final"] and "Fire Code" in p1[-1]["text"], p1)
        amend = any("amendment applies" in l["text"] for l in p2)
        chk("(1b) ...the second welcomes them to Fire Code (%r), says the amendment rule (%s), asks nothing, ends handing over (%r)"
            % (p2[0]["text"][:40], amend, p2[-1]["text"]), "Welcome to Fire Code" in p2[0]["text"] and amend and not any(l["ask"] for l in p2) and p2[-1]["final"], p2)

    # ---- (2) the stand-in, mid-drag, with and without fx-lite
    seen = {}
    for lite in (False, True):
        ctx, pg, errs = laptop(br, port, init=(["try{ localStorage.setItem('class26e.fxlite','on|gate|x'); }catch(e){}"] if lite else []))
        x0, y, w = answer_and_box(pg)
        pg.evaluate(DRAG, [x0, y, w * .45, 300, False]); pg.wait_for_timeout(300)
        seen[lite] = dict(on=pg.evaluate("()=>document.documentElement.classList.contains('fx-lite')"), s=pg.evaluate(STANDIN), errs=errs)
        ctx.close()
    F, L = seen[False], seen[True]
    lite_ok = L["on"] and L["s"] and L["s"]["filter"] == "none" and L["s"]["fill"] in ("rgba(0, 0, 0, 0)", "transparent") and L["s"]["glow"]
    full_ok = F["s"] and "blur" in F["s"]["filter"]
    chk("(2) THE LIGHTER LOOK'S SWIPE: the stand-in of the next question, mid-drag at 1536x864 - light: filter %r, words %r, glow %s; full: filter %r"
        % (L["s"] and L["s"]["filter"], L["s"] and L["s"]["fill"], L["s"] and L["s"]["glow"], F["s"] and F["s"]["filter"]), lite_ok and full_ok, seen)

    # ---- (3) slow swipes on a computer with a graphics card put it on; quick ones do not
    res = {}
    for cpu in (6, 1):   # 6: a slow machine's swipes (SLOW_SLIDE), 1: this one's
        ctx, pg, errs = laptop(br, port, init=[STUB_GPU, "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false });"] + ([SLOW_SLIDE] if cpu > 1 else []))
        for k in range(3):
            x0, y, w = answer_and_box(pg)
            pg.evaluate(DRAG, [x0, y, w * .6, 450, True]); pg.wait_for_timeout(1800)
        res[cpu] = dict(last=pg.evaluate("()=>[fxLiteWatch.last.join(','), fxLiteWatch.done, fxLiteWatch.slideStrikes, navigator.webdriver]"), on=pg.evaluate("()=>document.documentElement.classList.contains('fx-lite')"), key=pg.evaluate("()=>localStorage.getItem('class26e.fxlite') || ''"),
                        pos=pg.evaluate("()=>pos"), errs=errs)
        ctx.close()
    S, Q = res[6], res[1]
    chk("(3) SLOW SWIPES PUT IT ON (a graphics card named, 30ms a frame while sliding, three swipes to question %d): on %s, %r; at full speed (to %d): on %s, %r"
        % (S["pos"] + 1, S["on"], S["key"][:60], Q["pos"] + 1, Q["on"], Q["key"][:60]),
        S["on"] and S["key"].startswith("on|slides ") and not Q["on"] and not Q["key"] and S["pos"] >= 3 and Q["pos"] >= 3, res)
    # ---- (4) the dots under / beside chat and Pause, a drill and paused
    GAP = """()=>{ const R = s => { const e = document.querySelector(s); if(!e || e.hidden) return null; const r = e.getBoundingClientRect(); return r.height ? r : null; };
      const m = R('.wrap > .meter:not([hidden])'), p = R('#pausebtn'), c = R('#chatdock-btn');
      const bot = Math.max(p ? p.bottom : -1, c ? c.bottom : -1);
      return { v: m && bot > 0 ? +(m.top - bot).toFixed(1) : null, h: m && c ? +(c.left - m.right).toFixed(1) : null, under: !!(m && c && m.top < c.bottom && m.bottom > c.top && m.right > c.left && m.left < c.right) }; }"""
    meas = {}
    for name, w, h in (("SE", 375, 667), ("Pro Max", 440, 956), ("iPad", 834, 1194), ("iPad landscape", 1194, 834)):
        ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=True, has_touch=True)
        ctx.add_init_script(rl.init_script(rl.SEED, "")); ctx.add_init_script("try{ localStorage.setItem('class26e.season','normal'); }catch(e){}")
        pg = ctx.new_page(); pg.goto("http://127.0.0.1:%d/index.html" % port); pg.wait_for_timeout(3500); rl.settle(pg)
        pg.evaluate("()=>showHome()"); pg.wait_for_timeout(500)
        pg.evaluate("""()=>{ const top = classTopics()[0]; const ids = QUESTIONS.map((q,i)=>i).filter(i=>QUESTIONS[i].topic===top).slice(0,60);
          cfg.source='all'; cfg.mode='drill'; cfg.units=[top]; beginRun(ids); }"""); pg.wait_for_selector('.qpanel .choice', timeout=30000); pg.wait_for_timeout(1200)
        a1 = pg.evaluate(GAP)
        pg.evaluate("()=>document.getElementById('pausebtn').click()"); pg.wait_for_timeout(1000)
        meas[name] = (a1, pg.evaluate(GAP)); ctx.close()
    phones = [meas["SE"], meas["Pro Max"]]
    chk("(4) THE DOTS CLEAR CHAT AND PAUSE on a phone: their top is more than 10px under the buttons (SE %s / paused %s, Pro Max %s / paused %s px)"
        % (meas["SE"][0]["v"], meas["SE"][1]["v"], meas["Pro Max"][0]["v"], meas["Pro Max"][1]["v"]),
        all(x and x["v"] is not None and x["v"] > 10 for pair in phones for x in pair), meas)
    chk("(4) ...and on an iPad the bar ends short of the chat button, not under it (portrait %s px, landscape %s px; under: %s)"
        % (meas["iPad"][0]["h"], meas["iPad landscape"][0]["h"], [meas[k][0]["under"] for k in ("iPad", "iPad landscape")]),
        all(meas[k][0]["h"] is not None and meas[k][0]["h"] >= 10 and not meas[k][0]["under"] for k in ("iPad", "iPad landscape")), meas)
    chk("(2)(3) ...and no page errors", not any(x["errs"] for x in list(seen.values()) + list(res.values())), [x["errs"] for x in list(seen.values()) + list(res.values())])
    br.close()
srv.shutdown()
print("\nALL PASS" if ok else "\n%d FAILED" % fails)
sys.exit(0 if ok else 1)
