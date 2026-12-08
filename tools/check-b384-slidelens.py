#!/usr/bin/env python3
"""384.161 (slidelens): A SLIDER'S GLASS STAYS ON THE LINE, ITS GOLD ENDS IN THE GLASS'S MIDDLE, AND A LOST TOUCH NEVER FREEZES IT.

Madison, a recording of Test settings' How many on his iPhone: "The sliding bar is still messed up? It go behind the end and the
beginning, and the end of the point (the orange part here) while swiping changes." And: "I took a screenshot while using it and then
it froze and I couldn't change it unless I backed out to the main menu and came back."
On an installed iPhone 17 Pro Max (440x956, 2x), Fire Code, Test settings open, the How many slider, read off the page:
 (1) THE GLASS ON THE LINE: pressed (the glass up, grown), at 11 values from 0 to 1, the glass's left edge is never left of the line's
     start nor its right edge right of the line's end (0.5px);
 (2) THE GOLD IN ITS MIDDLE: at each of those, the gold under the glass and the gold in the lens both end at the glass's middle (1px);
 (3) AT REST AS IT WAS: let go, 0 is empty and 100% full (the gold's end within 1px of the line's start / end);
 (4) A TOUCH THAT NEVER ENDED: a press whose pointerup / pointercancel never comes (what iOS's screenshot does to it), then a new
     press and drag: the value follows the new finger;
 (5) THE APP PUT AWAY: a press, then the page hidden (visibilitychange): the slider is let go (no glass, not pressed);
 (6) no page errors.
Run:  TMPDIR=/tmp python3 tools/check-b384-slidelens.py [--against REV]     (--against 0fbc56f FAILS (1), (2), (4), (5))
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright

ok = True
def chk(name, cond, info=""):
    global ok
    ok = ok and bool(cond)
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:500] if info and not cond else ""), flush=True)

OPEN = """async ()=>{ cfg.mode='drill'; showSetup(); await new Promise(r=>setTimeout(r,1500));
  const sel=document.querySelector('.picks > label.pick'); sel && sel.click(); await new Promise(r=>setTimeout(r,500));
  const go=[...document.querySelectorAll('button')].find(b=>/Start|Choose|Continue/.test(b.textContent.trim()) && b.offsetParent && !b.closest('.unitoptions-modal'));
  go && go.click(); await new Promise(r=>setTimeout(r,1500)); return !!document.querySelector('.unitoptions-modal-sheet .nsl'); }"""
LENS = """async ()=>{ const host=document.querySelector('.unitoptions-modal-sheet .nsl'), inp=host.querySelector('input'), mn=+inp.min, mx=+inp.max;
  const tr=host.querySelector('.nsl-track').getBoundingClientRect(), out=[];
  for(const f of [0,.02,.05,.1,.25,.5,.75,.9,.95,.98,1]){
    inp.value=String(mn+(mx-mn)*f); paintSliderFill(inp); host.classList.add('is-pressed'); await new Promise(r=>setTimeout(r,700));
    const g=host.querySelector('.nsl-glass').getBoundingClientRect(), fl=host.querySelector('.nsl-fill').getBoundingClientRect();
    const lf=host.querySelector('.nsl-lens-fill').getBoundingClientRect(), le=host.querySelector('.nsl-lens').getBoundingClientRect(), gc=(g.left+g.right)/2;
    out.push({ f, over: +Math.max(tr.left-g.left, g.right-tr.right).toFixed(2), fill: +(Math.min(fl.right,tr.right)-gc).toFixed(2),
               lens: +(Math.max(le.left, Math.min(lf.right, le.right))-gc).toFixed(2) });
    host.classList.remove('is-pressed'); await new Promise(r=>setTimeout(r,650)); }
  const rest=[];
  for(const f of [0,1]){ inp.value=String(mn+(mx-mn)*f); paintSliderFill(inp); await new Promise(r=>setTimeout(r,650));
    const fl=host.querySelector('.nsl-fill').getBoundingClientRect(); rest.push(+(Math.max(tr.left, Math.min(fl.right, tr.right)) - (f ? tr.right : tr.left)).toFixed(2)); }
  return { out, rest }; }"""
# real pointer events from the page's side: a press that is never let go, then a new finger
STUCK = """async ()=>{ const host=document.querySelector('.unitoptions-modal-sheet .nsl'), inp=host.querySelector('input');
  const r=host.getBoundingClientRect(), y=r.top+r.height/2, P=(t,id,x)=>host.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,pointerId:id,pointerType:'touch',isPrimary:true,clientX:x,clientY:y}));
  const w=ms=>new Promise(res=>setTimeout(res,ms)), raf=()=>new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(res)));
  inp.value=inp.min; paintSliderFill(inp); await w(600);
  P('pointerdown',31,r.left+20); P('pointermove',31,r.left+40); await raf(); P('pointermove',31,r.left+70); await raf();
  /* ... and nothing more from that finger: no pointerup, no pointercancel (the screenshot took it) */
  await w(400); const before=+inp.value;
  P('pointerdown',32,r.left+60); await raf(); P('pointermove',32,r.left+120); await raf(); P('pointermove',32,r.left+r.width*.8); await raf(); P('pointerup',32,r.left+r.width*.8); await w(600);
  const after=+inp.value;
  /* (5) a press, then the app put away */
  P('pointerdown',33,r.left+r.width*.5); await raf(); P('pointermove',33,r.left+r.width*.55); await raf(); P('pointermove',33,r.left+r.width*.6); await raf();
  const pressed=host.classList.contains('is-pressed');
  Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'));
  await w(100); const still=host.classList.contains('is-pressed'); delete document.hidden;
  return { before, after, max:+inp.max, pressed, still }; }"""

errs = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    pg = G.open_dev(br, "promax", inits=[G.seed_init("ifc")], dsf=2); G.clear_popups(pg)
    if not pg.evaluate(OPEN):
        chk("Test settings opens with its How many slider", False)
    else:
        r = pg.evaluate(LENS)
        o = r["out"]
        chk("(1) THE GLASS ON THE LINE: pressed, at 11 values from 0 to 1, it never runs past the line's start or end (worst %.2fpx)" % max(x["over"] for x in o),
            all(x["over"] <= .5 for x in o), o)
        chk("(2) THE GOLD IN ITS MIDDLE: under the glass and in the lens, the gold ends at the glass's middle at every value (worst %.2f / %.2fpx)"
            % (max(abs(x["fill"]) for x in o), max(abs(x["lens"]) for x in o)), all(abs(x["fill"]) <= 1 and abs(x["lens"]) <= 1 for x in o), o)
        chk("(3) AT REST: 0 is empty and 100%% full (gold's end %.2f from the start, %.2f from the end)" % tuple(r["rest"]), all(abs(v) <= 1 for v in r["rest"]), r["rest"])
        s = pg.evaluate(STUCK)
        chk("(4) A TOUCH THAT NEVER ENDED: a new finger still moves it (%g -> %g of %g)" % (s["before"], s["after"], s["max"]), s["after"] > s["before"] + s["max"] * .3, s)
        chk("(5) THE APP PUT AWAY mid-drag: the slider is let go (pressed %s -> %s)" % (s["pressed"], s["still"]), s["pressed"] and not s["still"], s)
    errs += pg.errs; pg.ctx.close()
    br.close()
chk("(6) no page errors", not errs, errs[:3])
print("\nALL PASS" if ok else "\nFAILED")
sys.exit(0 if ok else 1)
