#!/usr/bin/env python3
"""384.161 (sheetfoot): THE TEST SETTINGS SHEET REACHES THE BOTTOM OF THE SCREEN, EVEN WHERE THE PHONE PUTS ITS FIXED BOTTOM HIGHER.

Madison, a screenshot of Test settings on his iPhone (installed, Fire Code): "Look at the very bottom of the screen, looks like the box
that pulls up comes up a smidge too high". On his phone the page's chapter cards showed in a strip ~10pt tall under the sheet's foot;
Chromium puts a fixed box's bottom on the screen's last pixel, so that strip is made here by lifting the sheet's modal 12px off the
bottom (what his phone does to it). On an installed iPhone 17 Pro Max (440x956, 2x), in both classes, with the sheet opened from the
units screen (a chapter / unit picked, Start), read off the screenshot:
 (1) NO PAGE UNDER IT: every row of the strip between the sheet's bottom edge and the screen's bottom is one flat colour across the
     sheet's width (the sheet's fill carried on: the page's cards and words would vary it), within 3 levels;
 (2) NO SEAM: that colour is the sheet's own last row's, within 3 levels a channel;
 (3) AT REST NOTHING CHANGES: with the modal where it belongs (bottom 0) the sheet still ends on the screen's last pixel.
Run:  TMPDIR=/tmp python3 tools/check-b384-sheetfoot.py [--against REV]      (--against aa1f015 FAILS (1))
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright
from PIL import Image

ok = True
def chk(name, cond, info=""):
    global ok
    ok = ok and bool(cond)
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info and not cond else ""), flush=True)

OPEN = """async (lift)=>{ cfg.mode='drill'; showSetup(); await new Promise(r=>setTimeout(r,1500));
  const sel=document.querySelector('.picks > label.pick'); sel && sel.click(); await new Promise(r=>setTimeout(r,500));
  const go=[...document.querySelectorAll('button')].find(b=>/Start|Choose|Continue/.test(b.textContent.trim()) && b.offsetParent && !b.closest('.unitoptions-modal'));
  go && go.click(); await new Promise(r=>setTimeout(r,1500));
  const m=document.querySelector('.unitoptions-modal:not([hidden])'), sh=document.querySelector('.unitoptions-modal-sheet.is-setup');
  if(!m || !sh) return null;
  m.style.bottom = lift + 'px'; await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
  const q = sh.getBoundingClientRect(); return { top: q.top, bottom: q.bottom, left: q.left, right: q.right, ih: innerHeight }; }"""

errs = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    for cls in ("ifc", "academy"):
        for lift in (12, 0):
            pg = G.open_dev(br, "promax", inits=[G.seed_init(cls)], dsf=2); G.clear_popups(pg)
            r = pg.evaluate(OPEN, lift)
            if not r:
                chk("%s: the Test settings sheet opens" % cls, False); errs += pg.errs; pg.ctx.close(); continue
            im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB"); px = im.load(); W, H = im.size; k = W / 440
            x0, x1 = int(r["left"] * k) + 12, int(r["right"] * k) - 12
            edge = int(round(r["bottom"] * k))
            if lift:
                last = px[(x0 + x1) // 2, edge - 1]
                rows = range(edge + 1, H)
                spread = 0; seam = 0
                for y in rows:
                    vals = [px[x, y] for x in range(x0, x1, 3)]
                    for c in range(3):
                        spread = max(spread, max(v[c] for v in vals) - min(v[c] for v in vals))
                        seam = max(seam, max(abs(v[c] - last[c]) for v in vals))
                chk("(1) %s: the %dpx strip under the sheet (its modal lifted %dpx, as on his phone) is one flat fill, not the page (spread %d levels)"
                    % (cls, H - edge - 1, lift, spread), spread <= 3, {"sheet": r})
                chk("(2) %s: and it is the sheet's own last row's colour %s (off by %d levels at most)" % (cls, last, seam), seam <= 3)
            else:
                chk("(3) %s: at rest the sheet ends on the screen's last pixel (%.1f of %d)" % (cls, r["bottom"], r["ih"]), abs(r["bottom"] - r["ih"]) <= .5, r)
            errs += pg.errs; pg.ctx.close()
    br.close()
chk("no page errors", not errs, errs[:3])
print("\nALL PASS" if ok else "\nFAILED")
sys.exit(0 if ok else 1)
