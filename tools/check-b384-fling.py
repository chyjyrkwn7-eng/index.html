#!/usr/bin/env python3
"""384.161 (fling): EVERY DRAG, LET GO, GOES ON AT THE FINGER'S SPEED - NO LURCH, NO STALL.

Madison, a screen recording of Fire Code's Profile/Stats tabs: "When swiping tabs here it lags, ensure every single page swiping, test
swiping, swiping feature anywhere works perfectly and is smooth as can be, flawless". Frame by frame the strip followed the finger
(~12px a frame) and on the lift jumped 90px, then 79px: every release handed the move to one fixed curve whatever the finger was doing.

For each drag a person makes, on an installed iPhone 17 Pro Max (440x956), a finger moved at a steady, known speed and let go (or held
still, then let go), the move that follows is read off the page: every running animation that moves something at least 200px wide is
paused and stepped from its start to 16ms in, and its speed over that first frame is compared with the finger's.
 (1) TABS      Fire Code's Profile -> Stats, 200px in 400ms (0.5px/ms) and let go: the first frame goes at 0.4-1.6x the finger's speed.
 (1b) TABS FLICK  90px in 70ms (~1.3px/ms, a throw): the same, the finish shortened rather than starting faster than the finger.
 (2) TABS BACK 70px, held still 250ms, let go: it comes home from rest (first frame under 0.25px/ms).
 (3) QUESTION  a drill question, answered, pulled 260px left in 600ms and let go: the next question comes on at 0.4-1.6x the finger.
 (4) QUESTION BACK  110px, held, let go: from rest.
 (5) BACK      Settings > Sound, pulled 200px right in 400ms and let go: the screen goes off at 0.4-1.6x the finger.
 (6) BACK BOUNCE  90px, held, let go: from rest.
 (7) FLASHCARD  a card pulled 220px left in 400ms and let go: thrown at 0.4-1.6x the finger (it was an ease-in: it hung, then went).
 (8) no page errors.
Run:  TMPDIR=/tmp python3 tools/check-b384-fling.py [--only tabs,question,back,flashcard]   (--against d43b123: fails (1)-(7))
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, io, os, subprocess, sys, tarfile, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
args = sys.argv[1:]
AGAINST = args[args.index("--against") + 1] if "--against" in args else None
ONLY = args[args.index("--only") + 1].split(",") if "--only" in args else None
ok = True
def chk(name, cond, info=""):
    global ok
    ok = ok and bool(cond)
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info and not cond else ""), flush=True)

def tree(rev):
    d = tempfile.mkdtemp(prefix="fling-", dir=os.environ.get("TMPDIR"))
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

# A finger: down at x0, moved dist px (signed) over ms at a steady speed, then held still for hold ms (moves to the same place every
# frame, as a resting finger reads), then lifted. kind 'touch' sends TouchEvents, 'pointer' PointerEvents (the flashcards listen to those).
# Straight after the lift, every animation moving something >= 200px wide is stepped from 0 to 16ms: its speed over that first frame.
FLING = """async ([kind, x0, y, dist, ms, hold])=>{
  const raf = () => new Promise(r => requestAnimationFrame(r));
  const tg = document.elementFromPoint(x0, y);
  const send = (type, x) => {
    if(kind === 'pointer'){
      const pt = { pointerup: 'pointerup', start: 'pointerdown', move: 'pointermove' }[type] || type;
      tg.dispatchEvent(new PointerEvent(pt, { bubbles: true, cancelable: true, pointerId: 9, pointerType: 'touch', isPrimary: true, button: 0, buttons: pt === 'pointerup' ? 0 : 1, clientX: x, clientY: y }));
      return;
    }
    const tt = { start: 'touchstart', move: 'touchmove', pointerup: 'touchend' }[type];
    const t = new Touch({ identifier: 9, target: tg, clientX: x, clientY: y, pageX: x, pageY: y + scrollY });
    tg.dispatchEvent(new TouchEvent(tt, { bubbles: true, cancelable: true, touches: tt === 'touchend' ? [] : [t], targetTouches: tt === 'touchend' ? [] : [t], changedTouches: [t] }));
  };
  send('start', x0); await raf();
  let x = x0; const t0 = performance.now();
  for(;;){ await raf(); const u = Math.min(1, (performance.now() - t0) / ms); x = x0 + dist * u; send('move', x); if(u >= 1) break; }
  if(hold){ const h0 = performance.now(); while(performance.now() - h0 < hold){ await raf(); send('move', x); } }
  send('pointerup', x);
  await raf(); await raf();
  const pos = el => { const m = new DOMMatrix(getComputedStyle(el).transform); const r = el.getBoundingClientRect(); return [m.m41, m.m42]; };
  const out = [];
  for(const a of document.getAnimations()){
    const el = a.effect && a.effect.target;
    if(!el || !(el instanceof Element)) continue;
    let moves = false;
    try{ moves = a.transitionProperty ? a.transitionProperty === 'transform' : a.effect.getKeyframes().some(k => k.transform && k.transform !== 'none'); }catch(e){}
    if(!moves || el.offsetWidth < 200) continue;
    const was = a.currentTime, run = a.playState === 'running';
    try{
      a.pause(); a.currentTime = 0; const p0 = pos(el); a.currentTime = 16; const p1 = pos(el);
      out.push({ el: ((typeof el.className === 'string' && el.className) || el.tagName).slice(0, 40), dur: Math.round(a.effect.getComputedTiming().duration),
        v: Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 16 });
      a.currentTime = was; if(run) a.play();
    }catch(e){}
  }
  return { finger: Math.abs(dist) / ms, anims: out };
}"""

def phone(br, port, ifc=False):
    ctx = br.new_context(viewport={"width": 440, "height": 956}, device_scale_factor=1, is_mobile=True, has_touch=True)
    ctx.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});")
    if ifc:
        ctx.add_init_script(rl.init_script(fx.SEED_IFC_OUTER, "")); ctx.add_init_script(fx.IN_IFC)
    else:
        ctx.add_init_script(rl.init_script(rl.SEED, ""))
    ctx.add_init_script("try{ localStorage.setItem('class26e.season','normal'); }catch(e){}")
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("http://127.0.0.1:%d/index.html" % port); pg.wait_for_timeout(3500); rl.settle(pg)
    return ctx, pg, errs

def big(r):
    return sorted([a for a in r["anims"] if a["v"] > .02], key=lambda a: -a["v"])[:6]
def first(r):
    return max([a["v"] for a in r["anims"]] or [None], key=lambda v: -1 if v is None else v)

def goes_on(name, r):
    v = first(r)
    good = v is not None and 0.4 * r["finger"] <= v <= 1.6 * r["finger"]
    chk("%s: the first frame after the lift goes at %s px/ms, the finger at %.2f (0.4-1.6x)" % (name, "none" if v is None else "%.2f" % v, r["finger"]),
        good, big(r))

def from_rest(name, r):
    v = first(r)
    chk("%s: let go from a finger at rest, it starts from rest (first frame %s px/ms, under 0.25)" % (name, "none" if v is None else "%.2f" % v),
        v is not None and v < 0.25, big(r))

errs_all = []
srv, port = rl.serve()
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=rl.CHROME)
    want = lambda k: not ONLY or k in ONLY

    if want("tabs"):
        ctx, pg, errs = phone(br, port, ifc=True)
        pg.evaluate("()=>showProfile()"); pg.wait_for_timeout(2500)
        goes_on("(1) TABS", pg.evaluate(FLING, ["touch", 380, 500, -200, 400, 0]))
        pg.wait_for_timeout(1200); pg.evaluate("()=>showProfile()"); pg.wait_for_timeout(2000)
        from_rest("(2) TABS BACK", pg.evaluate(FLING, ["touch", 380, 500, -70, 250, 250]))
        pg.wait_for_timeout(800); pg.evaluate("()=>showProfile()"); pg.wait_for_timeout(2000)
        goes_on("(1b) TABS FLICK", pg.evaluate(FLING, ["touch", 380, 500, -90, 70, 0]))
        pg.wait_for_timeout(800); errs_all += errs; ctx.close()

    if want("question"):
        ctx, pg, errs = phone(br, port)
        pg.evaluate("()=>showHome()"); pg.wait_for_timeout(600)
        rl.start_unit_run(pg, "Identity Crimes")
        def ready():
            pg.evaluate("()=>{ const r = correctSlot(order[pos]); document.querySelector('.qpanel .choice[data-index=\"' + r + '\"]').click(); }")
            pg.wait_for_timeout(1500)
            b = pg.evaluate("()=>{ const r = document.querySelector('.qpanel').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
            return b[0] + b[2] * .85, b[1] + min(b[3] * .3, 260)
        x, y = ready()
        goes_on("(3) QUESTION", pg.evaluate(FLING, ["touch", x, y, -260, 600, 0]))
        pg.wait_for_timeout(1500)
        x, y = ready()
        from_rest("(4) QUESTION BACK", pg.evaluate(FLING, ["touch", x, y, -110, 400, 250]))
        pg.wait_for_timeout(800); errs_all += errs; ctx.close()

    if want("back"):
        ctx, pg, errs = phone(br, port)
        pg.evaluate("()=>{ theme.soundOn = true; showAppearance({ page: 'sound' }); }"); pg.wait_for_timeout(1500)
        from_rest("(6) BACK BOUNCE", pg.evaluate(FLING, ["touch", 60, 700, 90, 300, 250]))
        pg.wait_for_timeout(1200)
        goes_on("(5) BACK", pg.evaluate(FLING, ["touch", 60, 700, 200, 400, 0]))
        pg.wait_for_timeout(800); errs_all += errs; ctx.close()

    if want("flashcard"):
        ctx, pg, errs = phone(br, port)
        pg.evaluate("()=>{ const q = QUESTIONS.find(q => q.topic && q.choices); showFlashcards([q.topic.trim()], 'all'); }"); pg.wait_for_timeout(1800)
        b = pg.evaluate("()=>{ const m = document.querySelector('.fc-mover'); if(!m) return null; const r = m.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
        if not b:
            chk("(7) FLASHCARD: a card is on screen", False)
        else:
            goes_on("(7) FLASHCARD", pg.evaluate(FLING, ["pointer", b[0] + b[2] * .7, b[1] + b[3] * .5, -220, 400, 0]))
        pg.wait_for_timeout(800); errs_all += errs; ctx.close()
    br.close()
srv.shutdown()
chk("(8) no page errors", not errs_all, errs_all[:3])
print("\nALL PASS" if ok else "\nFAILED")
sys.exit(0 if ok else 1)
