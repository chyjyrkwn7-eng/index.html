#!/usr/bin/env python3
"""384.156 (lbpeek): ON THE LEADERBOARD, THE NEXT BOARD IS SEEN WHILE YOU SWIPE TO IT.

Madison: "if I'm swiping between tabs, the screen I'm swiping too should be seen as I'm attempting the swipe". Profile's tabs got it in
384.154; the Leaderboard's boards share one list redrawn per board, so it had nothing beside it to show.

Installed iPhone 17 Pro Max (440x956), real touches (CDP), the academy's board (three boards) seeded with 30 classmates; read off the page:
 (1) NOT ON THE PAGE AT REST: with the board open and settled, there is no second list on the page;
 (2) PEEK: a finger dragged 150px left shows the next board's list beside this one - visible, its left edge one screen width past the
     current list's (+-4px), both moved by the finger - with at least 4 rows, its first row's character showing (a picture or a loop);
 (3) THE RIGHT BOARD: the order of names in it is the order the next board shows once it is selected (the first 4);
 (4) BACK: dragged back and let go, the board is the same one, and the second list is off the page;
 (5) COMMIT: a long drag selects the next board, the second list is off the page, the first names are (3)'s;
 (6) NO STALL: no task of 50ms or more while the finger is down (the next board is drawn ahead, in the quiet);
 (7) no page errors;
 (8) the page is as wide as the screen while the next board is out (a wider page is what an iPhone zooms out to fit);
 (9) the switcher's thumb moves with the finger, by the same share of the way to the next segment (+-6px) - Madison: "the leaderboard
     moves, make that better"; (10) let go short, it is back on its segment; (11) committed, it is on the new one, nothing left on it.
Run:  TMPDIR=/dev/shm python3 tools/check-b384-lbpeek.py [--against OLD/index.html]      Must FAIL (2) on 384.155.
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright

ok = True; fails = 0
def chk(name, cond, info=""):
    global ok, fails
    ok = ok and bool(cond); fails += 0 if cond else 1
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:300] if info else ""), flush=True)

R = """()=>{ const lists = [...document.querySelectorAll('#stage .rank-rows')];
  const vis = lists.filter(l => !l.hidden && l.getBoundingClientRect().width > 0);
  const main = lists.find(l => !l.classList.contains('rank-rows-peek'));
  const peek = lists.find(l => l.classList.contains('rank-rows-peek'));
  const names = l => l ? [...l.querySelectorAll(':scope > .rank-row .rank-name')].map(n => n.textContent.trim()).slice(0, 4) : [];
  const box = l => { if(!l) return null; const q = l.getBoundingClientRect(); return [q.left, q.right]; };
  const pic = l => { const a = l && l.querySelector(':scope > .rank-row .rank-avatar'); if(!a) return false;
    const s = [...a.querySelectorAll('svg, canvas')].filter(x => getComputedStyle(x).visibility !== 'hidden' && x.getBoundingClientRect().width > 4); return s.length > 0; };
  const rowsIn = l => l ? [...l.querySelectorAll(':scope > .rank-row')].filter(r => { const q = r.getBoundingClientRect(); return q.bottom > 0 && q.top < innerHeight; }).length : 0;
  const sl = document.querySelector('#stage .screen-rankings .navsegment > .seg-slider'), act = document.querySelector('#stage .screen-rankings .navsegment > .iconbtn.active');
  const btns = [...document.querySelectorAll('#stage .screen-rankings .navsegment > .iconbtn')].map(b => { const q = b.getBoundingClientRect(); return (q.left + q.right) / 2; });
  const cx = e => { if(!e) return null; const q = e.getBoundingClientRect(); return (q.left + q.right) / 2; };
  return { thumb: cx(sl), active: cx(act), btns, tr: sl ? sl.style.translate : null, n: lists.length, nVis: vis.length, main: box(main), peek: box(peek), peekShown: !!(peek && !peek.hidden && peek.getBoundingClientRect().width > 0),
    mainNames: names(main), peekNames: names(peek), peekPic: pic(peek), peekRows: rowsIn(peek), key: rankingsBoardKey }; }"""

def touch(cdp, kind, x, y):
    pts = [] if kind == "touchEnd" else [{"x": x, "y": y, "id": 1}]
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": pts})

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=1)
    chars = pg.evaluate("()=>AVATAR_CHARACTERS.filter(c => !c.retired && c.id !== 'nova').map(c => c.id)")
    pg.ctx.close()
    import json, time
    mates = []
    for i in range(30):
        mates.append({"pub": "p%011d" % i, "firstName": "Mate%d" % i, "avatarChar": chars[(i * 7) % len(chars)], "accent": "ink", "banner": "",
                      "badges": (i * 5) % 9, "hundos": (i * 11) % 13, "correct": 400 - i * 9, "level": 30 - i // 2, "rankFloor": 0,
                      "xp": 12000 - i * 350, "weekPoints": (i * 37) % 500, "tests": 20, "lastModified": 1795000000000})
    # the academy's board, from the copy the board keeps on the device (the sandbox's stand-in cloud serves no collections)
    seed = "try{localStorage.setItem('class26e.lbcache.academy', JSON.stringify({ t: Date.now(), rows: %s }));}catch(e){}" % json.dumps(mates)
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy"), "try{localStorage.setItem('class26e.intro.seen','99');}catch(e){}", seed], dsf=1)
    errs = pg.errs
    pg.evaluate("()=>{ try{ theme.muteBanners = true; homeUnlocksOwed = () => false; }catch(e){} }"); G.clear_popups(pg)
    cdp = pg.context.new_cdp_session(pg)
    pg.evaluate("()=>showRankings()")
    pg.wait_for_timeout(4000)
    pg.evaluate("()=>{ window.scrollTo(0, 0); }"); pg.wait_for_timeout(400)
    g0 = pg.evaluate(R)
    vw0 = pg.evaluate("()=>innerWidth")
    if "--debug" in sys.argv:
        print("DEBUG", pg.evaluate("()=>{ const e = document.elementFromPoint(330, 640); return e ? (e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className) + ' / ' + e.closest('.wrap') + ' / ' + document.body.className : null; }"))
        pg.screenshot(path="/dev/shm/lbpeek0.png")
    chk("(1) NOT ON THE PAGE AT REST: %d list(s) on the board" % g0["n"], g0["n"] == 1, g0)
    pg.evaluate("""()=>{ window.__ltk = []; try{ new PerformanceObserver(l => l.getEntries().forEach(e => window.__ltk.push([e.startTime, e.duration]))).observe({ entryTypes: ['longtask'] }); }catch(e){} }""")
    y = 640
    t_down = pg.evaluate("()=>performance.now()")
    touch(cdp, "touchStart", 330, y); pg.wait_for_timeout(30)
    for i in range(1, 13): touch(cdp, "touchMove", 330 - 150 * i / 12, y); pg.wait_for_timeout(16)
    pg.wait_for_timeout(120); g1 = pg.evaluate(R)
    vw = pg.evaluate("()=>innerWidth")
    if "--debug" in sys.argv:
        print("DEBUG2", pg.evaluate("""()=>{ const out = []; document.querySelectorAll('body *').forEach(e => { const r = e.getBoundingClientRect(); if(r.right > 445 && r.width > 0 && !e.closest('.rank-rows-peek') && !e.closest('.rank-rows')) out.push((e.id || e.className.baseVal || e.className || e.tagName).toString().slice(0,50) + ':' + Math.round(r.left) + '..' + Math.round(r.right) + ':' + getComputedStyle(e).position); });
          return [innerWidth, document.documentElement.scrollWidth, document.documentElement.className.slice(0, 200), out.slice(0, 12)]; }"""))
    beside = g1["peekShown"] and g1["main"] and g1["peek"] and abs((g1["peek"][0] - g1["main"][0]) - vw) <= 4 and abs(g1["main"][0] - g0["main"][0] + 150) <= 8
    chk("(2) PEEK: 150px left, the board at %s, the next board shown %s at %s (one screen along: %d), %d rows, a character in its first row %s" %
        (g1["main"], g1["peekShown"], g1["peek"], vw, g1["peekRows"], g1["peekPic"]), beside and g1["peekRows"] >= 4 and g1["peekPic"], g1)
    seg_share = (g1["btns"][1] - g1["btns"][0]) * 150 / vw if g1.get("btns") and len(g1["btns"]) > 1 else 0
    chk("(9) THE SWITCHER'S THUMB GOES WITH THE FINGER: 150px of %d along, it moved %.1f toward the next segment (%.1f wanted)" % (vw, (g1["thumb"] or 0) - (g0["thumb"] or 0), seg_share),
        g0["thumb"] is not None and g1["thumb"] is not None and abs(((g1["thumb"] - g0["thumb"]) - seg_share)) <= 6 and seg_share > 10, [g0["thumb"], g1["thumb"], g1["btns"]])
    chk("(8) THE PAGE STAYS THE SCREEN'S WIDTH while the next board is out (%d, was %d; wider is what an iPhone zooms out to)" % (vw, vw0), vw == vw0)
    peek_names = g1["peekNames"]
    for i in range(1, 9): touch(cdp, "touchMove", 180 + 150 * i / 8, y); pg.wait_for_timeout(16)
    for _ in range(8): touch(cdp, "touchMove", 330, y); pg.wait_for_timeout(16)
    touch(cdp, "touchEnd", 330, y); pg.wait_for_timeout(800); g2 = pg.evaluate(R)
    t_up = pg.evaluate("()=>performance.now()")
    chk("(10) BACK: the thumb is back on its segment (%.1f, the segment's middle %.1f), nothing left on it (%r)" % (g2["thumb"] or 0, g2["active"] or 0, g2["tr"]),
        g2["thumb"] is not None and abs(g2["thumb"] - g2["active"]) <= 2 and not g2["tr"], g2)
    chk("(4) BACK: let go where it started, still board %r, %d list(s) on the page" % (g2["key"], g2["n"]), g2["key"] == g0["key"] and g2["n"] == 1, g2)
    lt = [d for d in pg.evaluate("()=>window.__ltk") if t_down <= d[0] <= t_up and d[1] >= 50]
    chk("(6) NO STALL: tasks >= 50ms while the finger was down %s" % [round(d[1]) for d in lt], not lt, lt)
    touch(cdp, "touchStart", 380, y); pg.wait_for_timeout(30)
    for i in range(1, 15): touch(cdp, "touchMove", 380 - 300 * i / 14, y); pg.wait_for_timeout(16)
    touch(cdp, "touchEnd", 80, y); pg.wait_for_timeout(1000); g3 = pg.evaluate(R)
    chk("(5) COMMIT: a long drag selected %r (was %r), %d list(s) on the page" % (g3["key"], g0["key"], g3["n"]), g3["key"] != g0["key"] and g3["n"] == 1, g3)
    chk("(11) COMMIT: the thumb is on the new board's segment (%.1f, its middle %.1f), nothing left on it (%r)" % (g3["thumb"] or 0, g3["active"] or 0, g3["tr"]),
        g3["thumb"] is not None and abs(g3["thumb"] - g3["active"]) <= 2 and not g3["tr"], g3)
    chk("(3) THE RIGHT BOARD: the peek showed %s, the board selected shows %s" % (peek_names, g3["mainNames"]), bool(peek_names) and peek_names == g3["mainNames"], [peek_names, g3["mainNames"]])
    chk("(7) no page errors", not pg.errs, pg.errs[:2])
    pg.ctx.close(); br.close()
print("\nALL PASS" if ok else "\n%d FAILED" % fails)
sys.exit(0 if ok else 1)
