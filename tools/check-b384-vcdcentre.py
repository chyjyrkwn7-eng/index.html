#!/usr/bin/env python3
"""384.163 (vcdcentre): EVERY COUNTDOWN NUMBER IS CENTRED IN ITS RING, BY ITS INK.

Madison: "The countdown is cool but ensure each number is centered and looks good." A digit's ink is not the middle of its box (side
bearings, ascent / descent); the number is now drawn into a canvas centred by its own pixels (vcdPaint). On an iPhone 17 Pro Max at its
own 3x (a Chromium launched at that scale), the count's still form (the numbers in place, the roll aside) is shown for each of 10 .. 1
with nothing else on the page; the number's ink (the ring's opening shot with the number, and with it hidden) is centred in the opening:
 (1) within 0.5 CSS px across and down for every number;  (2) no page errors.
Run:  TMPDIR=/tmp python3 tools/check-b384-vcdcentre.py [--against REV]     (--against 19b29c1 FAILS (1): 10 sat 2.7px right)
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
ok = True
def chk(name, cond, info=""):
    global ok
    ok = ok and bool(cond)
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info and not cond else ""), flush=True)
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME, args=["--force-device-scale-factor=3"])
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=3); G.clear_popups(pg)
    pg.evaluate("()=>{ window.vroomCountMoves = () => false; window.__cd = buildVroomCountdown(Date.now() + 11000); }")
    pg.add_style_tag(content="body > *:not(.vcd-overlay){ visibility:hidden !important; } .vcd-glow{ display:none !important; }")
    pg.wait_for_timeout(500)
    HIDE = "(on)=>{ const n = document.querySelector('#vroom-reveal-num .vcd-n'); n.style.color = on ? 'transparent' : ''; n.querySelectorAll('canvas').forEach(c => c.style.visibility = on ? 'hidden' : ''); }"
    res = []
    for n in range(10, 0, -1):
        b = pg.evaluate("(n)=>{ __cd.show(n); const r = document.getElementById('vroom-reveal-num').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }", n)
        pg.wait_for_timeout(120)
        clip = {"x": b["x"], "y": b["y"], "width": b["w"], "height": b["h"]}
        A = Image.open(io.BytesIO(pg.screenshot(clip=clip))).convert("RGB")
        pg.evaluate(HIDE, True); pg.wait_for_timeout(60)
        B = Image.open(io.BytesIO(pg.screenshot(clip=clip))).convert("RGB")
        pg.evaluate(HIDE, False)
        bb = ImageChops.difference(A, B).convert("L").point(lambda v: 255 if v > 20 else 0).getbbox()
        if not bb: res.append((n, None, None)); continue
        k = A.size[0] / b["w"]
        res.append((n, round(((bb[0] + bb[2]) / 2 - A.size[0] / 2) / k, 2), round(((bb[1] + bb[3]) / 2 - A.size[1] / 2) / k, 2)))
    worst = max((max(abs(x), abs(y)) for _, x, y in res if x is not None), default=99)
    chk("(1) every number 10..1 has its ink centred in the ring within 0.5 CSS px (worst %.2f; n, x, y: %s)" % (worst, res),
        all(x is not None for _, x, _y in res) and worst <= .5, res)
    chk("(2) no page errors", not pg.errs, pg.errs[:2])
    br.close()
print("\nALL PASS" if ok else "\nFAILED")
sys.exit(0 if ok else 1)
