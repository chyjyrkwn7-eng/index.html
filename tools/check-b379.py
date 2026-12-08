"""Build 379: (1) the board counts the rows it shows at its top on this device, and the next visit brings only those (and one more) up
with their loops in the mounting task - not 16; (2) the rows past them get their loops from the queue just after (loops alone, no drawing
under them), with none of the first 16 left bare; (3) html.lb-paint.lb-win: painted loops, each window a small layer - the board looks the
same frame for frame and the loops move; (4) the Leaderboard speed test's looks are base, nostill, paintwin, noloops, norows;
(5) a board opened from the tab comes up with every loop still (painted, paused - none moving on a layer) while the glass is up, and once it
has landed the rows take their moving loops back - build 382: all in the same frame (it was a row a frame) - until every loop moves and the
board is no longer still;
(6) Arrest, Search, and Seizure #31 and #55 (the same question twice in the 8-28-26 guide, with different answers) each count the guide's
own answer - #31 "Revoked by the person granting consent", #55 "Is a mere acquiescence to authority claimed by the officer" - and each
keeps its red "being verified" note, naming the answer that question counts;
(7) an answer under its native switch (iPhone-only; put in by hand) is picked once by a real tap, is still picked when the touch ends
with no click at all (what iOS does when it takes the press as a drag of the switch: the tick, and nothing), and is not picked by a touch
that slides off it.
Run:  python3 tools/check-b379.py   (--against: copy the old index.html and version.json over first)"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import os, sys, time, io, re
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(HERE + "/check-b330.py").read().split("want = sys.argv")[0]
g = {"__file__": HERE + "/check-b330.py", "__name__": "b330"}; exec(src, g)
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
chk = g["chk"]
CLEAR = "()=>{ [...document.querySelectorAll('button')].filter(b=>/^Got it$/.test(b.textContent.trim())).forEach(b=>b.click()); document.querySelectorAll('.rs-spot,.unlock-card').forEach(n=>n.remove()); }"
FILL = """()=>{ const ids=['ninja','wizard','ghost']; const rows=[]; for(let i=0;i<30;i++){ rows.push(Object.assign({pub:'zz'+i, firstName:'Cadet'+i, avatarChar:ids[i%3]}, boardNumbersOf(store), {weekPoints:1000-i*17, hundos:60-i, correct:5000-i*70, level:40-(i>>1), badges:20-(i>>2)})); } leaderboardRows = rows; }"""
LOOPS = "'.screen-rankings .rank-rows .char-flip-play img, .screen-rankings .rank-rows .rk-frame img'"
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=g["g"]["CHROME"])
    ctx, pg = g["page_for"](br, "promax")
    for _ in range(3): pg.evaluate(CLEAR); pg.wait_for_timeout(300)
    # build 380 made every loop a window-sized layer by default (html.loops-paint); the still-first board and paintwin are measured against the old layers
    pg.evaluate("()=>document.documentElement.classList.remove('loops-paint')")
    pg.evaluate(FILL); pg.evaluate("()=>showRankings()")
    t0 = time.time()
    while time.time() - t0 < 120:
        pg.wait_for_timeout(1500)
        k = pg.evaluate("()=>{ const vis=[...document.querySelectorAll('.screen-rankings .rank-rows > .rank-row')].filter(r=>{const b=r.getBoundingClientRect(); return b.top<innerHeight-90 && b.bottom>60;}); return [vis.length, vis.filter(r=>r.querySelector('.char-flip-play')).length]; }")
        if k[1] >= k[0] - 1: break
    pg.evaluate("()=>showProfile()"); pg.wait_for_timeout(1500)
    r = pg.evaluate("""async()=>{ showRankings(); const rows=[...document.querySelectorAll('.screen-rankings .rank-rows > .rank-row[data-pub]')];
       const at0=rows.map(r=>r.querySelector('.char-flip-play')?1:0);
       const shown=rows.filter(r=>r.getBoundingClientRect().top<innerHeight).length;
       await new Promise(r=>setTimeout(r,2600));
       const all=[...document.querySelectorAll('.screen-rankings .rank-rows > .rank-row[data-pub]')], rows2=all.slice(0,16);
       const withArt=all.filter(r=>r.querySelector('.char-flip-play') || r.querySelector('.rank-avatar svg.avatarchar-svg'));
       return { at0, shown, looping16: rows2.filter(r=>r.querySelector('.char-flip-play')).length, art: withArt.length, drawn: withArt.filter(r=>r.querySelector('.rank-avatar svg.avatarchar-svg')).length,
         bare16: rows2.filter(r=>!r.querySelector('.char-flip-play') && !r.querySelector('.rank-avatar svg')).length }; }""")
    first = sum(r["at0"]); lead = r["at0"][:first]
    chk("the next visit brings up only the rows it shows (%s) and one more with their loops in the mounting task (%s)" % (r["shown"], first),
        r["shown"] >= 6 and first == r["shown"] + 1 and all(lead), r)
    chk("the rows past them get their loops just after, alone (first 16: %s looping, %s bare; of the %s rows with art by then, %s carry a drawing)" % (r["looping16"], r["bare16"], r["art"], r["drawn"]),
        r["looping16"] >= 16 and r["bare16"] == 0 and r["art"] >= 17 and r["drawn"] == 0, r)
    # (3) painted, each window a layer
    pg.wait_for_timeout(1500)
    def shot(t):
        pg.evaluate("(t)=>{ document.getAnimations().forEach(a=>{ try{ const el=a.effect&&a.effect.target; if(el&&el.closest&&el.closest('.rank-rows')){ a.pause(); a.currentTime=t; } }catch(e){} }); }", t)
        pg.wait_for_timeout(300)
        return Image.open(io.BytesIO(pg.screenshot(clip={"x": 0, "y": 150, "width": 440, "height": 650}))).convert("RGB")
    def play(): pg.evaluate("()=>document.getAnimations().forEach(a=>{ try{ a.play(); }catch(e){} })")
    def differs(a, b):
        h = ImageChops.difference(a, b).convert("L").histogram(); return sum(h[25:])
    A = [shot(t) for t in (1010, 2345)]; play()
    pg.evaluate("()=>{ const c=document.documentElement.classList; c.add('lb-paint'); c.add('lb-win'); if(typeof lbPaintAll==='function') lbPaintAll(document.querySelector('.screen-rankings .rank-rows')); }")
    pg.wait_for_timeout(500)
    W = [shot(t) for t in (1010, 2345)]; play()
    wc = pg.evaluate("()=>[...new Set([...document.querySelectorAll('.screen-rankings .rank-rows .char-flip-play, .screen-rankings .rank-rows .rk-frame')].map(e=>getComputedStyle(e).willChange))]")
    d = [differs(a, b) for a, b in zip(A, W)]
    chk("painted loops on their own small layers: the board looks the same (%s px off), the loops move (%s), every window is a layer (%s)" % (d, differs(W[0], W[1]) > 50, wc),
        max(d) < 400 and differs(W[0], W[1]) > 50 and wc == ["transform"], [d, wc])
    pg.evaluate("()=>{ const c=document.documentElement.classList; c.remove('lb-paint'); c.remove('lb-win'); }")
    # (4)
    looks = pg.evaluate("()=>typeof BOARD_TEST_LOOKS!=='undefined' ? BOARD_TEST_LOOKS.map(l=>l[0]+':'+l[2]) : null")
    chk("the speed test's looks are base, nostill, paintwin, noloops, norows (%s)" % (looks,),
        looks in (["base:", "nostill:lb-nostill", "paintwin:lb-paint lb-win", "noloops:", "norows:"], ["base:", "layers:-loops-paint", "noloops:", "norows:"]), looks)
    # (5) still first, then (build 382) every row in the same frame
    pg.evaluate("()=>showProfile()"); pg.wait_for_timeout(1500)
    L = pg.evaluate("""async()=>{ const el=document.getElementById('bottomtab-rewards'); const b=el.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2;
      const mk=t=>new PointerEvent(t,{bubbles:true,cancelable:true,pointerType:'touch',pointerId:41,isPrimary:true,clientX:x,clientY:y});
      const L=[]; const T0=performance.now(); let done=false;
      const tick=()=>{ const rows=document.querySelector('.screen-rankings .rank-rows'); if(rows){ const imgs=[...rows.querySelectorAll('.char-flip-play img, .rk-frame img')];
          L.push({ t: Math.round(performance.now()-T0), still: rows.classList.contains('lb-still'), moving: imgs.filter(i=>getComputedStyle(i).animationName.startsWith('rk-sheet')).length, movingVis: imgs.filter(i=>!i.closest('.is-offscreen') && getComputedStyle(i).animationName.startsWith('rk-sheet')).length,
            layered: imgs.filter(i=>getComputedStyle(i).willChange==='transform').length, n: imgs.length, up: !!document.querySelector('#bottomtabs-lens.is-up') }); }
        if(performance.now()-T0<3200) requestAnimationFrame(tick); else done=true; };
      el.dispatchEvent(mk('pointerdown')); await new Promise(r=>setTimeout(r,60)); el.dispatchEvent(mk('pointerup')); el.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:x,clientY:y}));
      requestAnimationFrame(tick); while(!done) await new Promise(r=>setTimeout(r,100)); return L; }""")
    upf = [f for f in L if f["up"]]
    still_up = bool(upf) and all(f["still"] and f["moving"] == 0 and f["layered"] == 0 and f["n"] >= 10 for f in upf)
    steps = [L[i]["movingVis"] - L[i - 1]["movingVis"] for i in range(1, len(L))]   # rows skipped by the browser (off screen) cost nothing
    end = L[-1] if L else {}
    first_move = next((f["t"] for f in L if f["moving"] > 0), None)
    landed = next((f["t"] for f in L if not f["up"]), None)
    chk("a board opened from the tab is still while the glass is up (%s frames up, all still: %s), moves once it has landed, every row in one frame (build 382; was a row a frame) (landed %sms, first loop moving %sms, loops on screen started per frame, most %s, frames with a start %s) until all %s move (%s, board still: %s)"
        % (len(upf), still_up, landed, first_move, max(steps) if steps else None, len([x for x in steps if x > 0]), end.get("n"), end.get("moving"), end.get("still")),
        still_up and first_move is not None and landed is not None and first_move >= landed and len([x for x in steps if x > 0]) <= 1 and end.get("moving") == end.get("n") and end.get("still") is False,
        [L[:3], L[-3:]])
    # (6) the twins keep the guide's answers
    tw = pg.evaluate("""()=>{ const f=s=>QUESTIONS.find(q=>q.topic==='Arrest, Search, and Seizure' && q.src===s); const nt=q=>{ const n=buildBankNote(q); return n ? n.textContent : ''; };
      return { a31: f(31).choices[f(31).answer], a55: f(55).choices[f(55).answer], n31: nt(f(31)), n55: nt(f(55)) }; }""")
    # (384) Madison: "the answer is revoked, remove the warning ... make the answer for both ... 'revoked by the person granting
    # consent'" - both twins count Revoked now, with no being-verified note (check-b384-consent holds it in every mode)
    chk("#31 counts '%s' and #55 '%s' - both Revoked, and no being-verified note on either (384)" % (tw["a31"], tw["a55"]),
        tw["a31"] == "Revoked by the person granting consent" and tw["a55"] == "Revoked by the person granting consent"
        and "Being verified" not in tw["n31"] and "Being verified" not in tw["n55"], tw)
    # (7) a tap that ticked is a tap
    pg.evaluate("""async()=>{ const wait=ms=>new Promise(r=>setTimeout(r,ms)); showHome(); await wait(600); const unit='Arrest, Search, and Seizure';
      cfg.source='all'; cfg.mode='drill'; cfg.units=[unit]; const idx=QUESTIONS.map((q,i)=>i).filter(i=>(QUESTIONS[i].topic||'').trim()===unit).slice(0,6); beginRun(idx);
      for(let t=0;t<80 && !document.querySelector('.qpanel .choice');t++) await wait(100); }""")
    pg.wait_for_timeout(800)
    pg.evaluate("()=>{ window.__picks=[]; const real=window.choose; window.choose=(s)=>{ __picks.push(s); }; window.__realChoose=real; }")
    ADDC = "()=>{ document.querySelectorAll('.qpanel .choice').forEach(c=>{ if(!c.querySelector(':scope > .nova-hsw')){ const i=document.createElement('input'); i.type='checkbox'; i.setAttribute('switch',''); i.className='nova-hsw'; c.setAttribute('data-hsw',''); c.appendChild(i); } }); }"
    pg.evaluate(ADDC)
    cdp = ctx.new_cdp_session(pg); cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
    c = pg.evaluate("()=>{ const b=document.querySelectorAll('.qpanel .choice')[2].getBoundingClientRect(); return [b.left+b.width/2, b.top+b.height/2]; }")
    on_sw = pg.evaluate("(p)=>{ const e=document.elementFromPoint(p[0],p[1]); return !!(e && e.classList.contains('nova-hsw')); }", c)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": c[0], "y": c[1]}]}); pg.wait_for_timeout(70)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); pg.wait_for_timeout(900)
    real_tap = pg.evaluate("()=>__picks.slice()")
    # a touch that ends with no click (dispatched as touch events only, the way the phone's lost tap arrives)
    nc = pg.evaluate("""async()=>{ __picks.length=0; const sw=document.querySelectorAll('.qpanel .choice')[1].querySelector('.nova-hsw'); const b=sw.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2;
      const t=new Touch({identifier:7, target:sw, clientX:x, clientY:y}); sw.dispatchEvent(new TouchEvent('touchstart',{bubbles:true,cancelable:true,touches:[t],targetTouches:[t],changedTouches:[t]}));
      await new Promise(r=>setTimeout(r,80)); sw.dispatchEvent(new TouchEvent('touchend',{bubbles:true,cancelable:true,touches:[],targetTouches:[],changedTouches:[t]}));
      await new Promise(r=>setTimeout(r,600)); return __picks.slice(); }""")
    # a touch that slides off (a scroll): nothing
    sl = pg.evaluate("""async()=>{ __picks.length=0; const sw=document.querySelectorAll('.qpanel .choice')[0].querySelector('.nova-hsw'); const b=sw.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2;
      const t=new Touch({identifier:8, target:sw, clientX:x, clientY:y}), t2=new Touch({identifier:8, target:sw, clientX:x, clientY:y-40});
      sw.dispatchEvent(new TouchEvent('touchstart',{bubbles:true,cancelable:true,touches:[t],targetTouches:[t],changedTouches:[t]}));
      await new Promise(r=>setTimeout(r,40)); sw.dispatchEvent(new TouchEvent('touchmove',{bubbles:true,cancelable:true,touches:[t2],targetTouches:[t2],changedTouches:[t2]}));
      await new Promise(r=>setTimeout(r,40)); sw.dispatchEvent(new TouchEvent('touchend',{bubbles:true,cancelable:true,touches:[],targetTouches:[],changedTouches:[t2]}));
      await new Promise(r=>setTimeout(r,600)); return __picks.slice(); }""")
    cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": False}); cdp.detach()
    pg.evaluate("()=>{ window.choose=window.__realChoose; }")
    chk("an answer under its switch: a real tap picks it once (%s, on the switch: %s), a touch that ends with no click still picks it (%s), a slide off it picks nothing (%s)" % (real_tap, on_sw, nc, sl),
        on_sw and real_tap == [2] and nc == [1] and sl == [], [real_tap, nc, sl])
    br.close()
sys.exit(0 if g["ok"] else 1)
