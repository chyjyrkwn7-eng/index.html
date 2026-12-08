#!/usr/bin/env python3
"""384.157: board circles, the card's flare, the pinned badge, Next question, unit-card glow.

Madison (Nov 30): "the avatars in the circle are touching the outer circle or they are coming out some" / "When clicking a profile, their
small flare icon shakes a tiny bit" / "When opening profile, the pinned badge does a transition as it loads up, feels like it shouldn't" /
"When scrolling up with the button there, it doesn't move with it" (Next question, a pull past the top) / "When looking at all the units,
the ones with a badge don't have any glow?"

Installed iPhone 17 Pro Max (440x956), read off the page:
 (1) CIRCLES: on the Leaderboard, with the token's own disc and ring hidden, no drawing has a lit pixel in the band between .86 and .97
     of its circle's radius (every character, at 3x) - there is always the token's colour between the character and the ring;
 (2) THE CARD'S FLARE: a classmate's card plays its flare as a box that never moves (one cell copied into a canvas, as a board row's),
     not a sheet slid under a window;
 (3) PINNED BADGE: Profile opens with the pinned badge already there (opacity 1 in the first frame, no animation running on it); a
     badge pinned now still springs in;
 (4) NEXT QUESTION: after a short question it is in the page, 2.85-3.65rem under the answers, it moves with the page when the page moves,
     and the page is no taller than the screen for it (on a phone where it fits); on an SE (no room) it is in the page too;
 (5) UNIT CARDS: a found badge has a light behind it in its own colour that ends inside the card, and a halo; one still to find has none;
 (6) no page errors; (7) the slider's gold ends at the knob's middle; (8) a sheet up hides the chat button, its slider never pans the page;
 (9) the red Home Screen warning, once; (10) the installed iPad's top line; (11) Unlocks as tiles with their kind, Feats in sets.
Run:  TMPDIR=/dev/shm python3 tools/check-b384-b157.py [--against OLD]      Must FAIL (1)-(5) on 384.156.
"""
import importlib.util, io, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright
import PIL.Image as I

ok = True; fails = 0
def chk(name, cond, info=""):
    global ok, fails
    ok = ok and bool(cond); fails += 0 if cond else 1
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info else ""), flush=True)

errs = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=1)
    chars = pg.evaluate("()=>AVATAR_CHARACTERS.filter(c => !c.retired).map(c => c.id)"); pg.ctx.close()
    mates = [{"pub": "p%011d" % i, "firstName": "Mate%d" % i, "avatarChar": chars[i % len(chars)], "accent": "ink", "banner": "",
              "badges": 20 - i % 10, "hundos": 2, "correct": 9000 - i, "level": 60 - i // 2, "rankFloor": 0, "xp": 190000 - i * 900, "weekPoints": 500 - i,
              "tests": 20, "lastModified": 1795000000000} for i in range(len(chars))]
    seed = "try{localStorage.setItem('class26e.lbcache.academy', JSON.stringify({ t: Date.now(), rows: %s }));}catch(e){}" % json.dumps(mates)

    # ---- (1) circles
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy"), "try{localStorage.setItem('class26e.intro.seen','99');}catch(e){}", seed], dsf=3)
    pg.evaluate("()=>{ try{ theme.muteBanners = true; }catch(e){} }"); G.clear_popups(pg)
    pg.evaluate("()=>showRankings()"); pg.wait_for_timeout(5000)
    pg.add_style_tag(content=".rank-row .rank-avatar{ background:#000 !important; box-shadow:none !important; } .rank-row .rank-avatar-wrap > :not(.rank-avatar){ visibility:hidden !important; }"
                            " .rank-row{ background:#000 !important; } .tabbar, .bottomtabs, .chat-dock, .chatdock, #tabbar{ visibility:hidden !important; }")
    wraps = pg.query_selector_all("#stage .rank-rows > .rank-row .rank-avatar")
    bad = []; n = 0
    for k, w in enumerate(wraps):
        w.scroll_into_view_if_needed(); pg.wait_for_timeout(60)
        b = w.bounding_box()
        if not b or b["width"] < 10: continue
        im = I.open(io.BytesIO(pg.screenshot(clip=b))).convert("L")
        W, H = im.size; cx, cy, R = W / 2, H / 2, min(W, H) / 2; px = im.load(); lit = 0; tot = 0
        for y in range(H):
            for x in range(W):
                d = math.hypot(x + .5 - cx, y + .5 - cy) / R
                if .86 <= d <= .97:
                    tot += 1
                    if px[x, y] > 40: lit += 1
        n += 1
        if tot and lit / tot > .01: bad.append((k, round(lit / tot, 3)))
    chk("(1) CIRCLES: %d characters on the board, %d with art in the band just inside the ring %s" % (n, len(bad), bad[:8]), n >= 20 and not bad)
    errs += pg.errs; pg.ctx.close()

    # ---- (2) the card's flare
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy"), "try{localStorage.setItem('class26e.intro.seen','99');}catch(e){}", seed], dsf=2)
    G.clear_popups(pg); pg.evaluate("()=>showRankings()"); pg.wait_for_timeout(3000)
    pg.evaluate("()=>{ const r = [...document.querySelectorAll('#stage .rank-rows > .rank-row')].find(r => (r.querySelector('.rank-name') || {}).textContent === 'Mate2'); r && r.click(); }")
    r = None
    for _ in range(60):
        pg.wait_for_timeout(500)
        r = pg.evaluate("()=>{ const a = document.querySelector('.person-card .person-card-rank .cosmic-rank-anim'); if(!a) return null; const f = a.querySelector('.rk-frame');"
                        " return { canvas: !!(f && f.classList.contains('is-cv') && f.querySelector('canvas')), img: !!a.querySelector('img') }; }")
        if r: break
    chk("(2) THE CARD'S FLARE plays as a box that never moves (a canvas, no sliding sheet): %s" % (r,), r and r["canvas"] and not r["img"], r)
    errs += pg.errs; pg.ctx.close()

    # ---- (3) pinned badge
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=1)
    G.clear_popups(pg)
    r = pg.evaluate("""async ()=>{ const us = unitsInTeachingOrder().slice(0, 3); store.unitPerfects = store.unitPerfects || {}; us.forEach(u => { store.unitPerfects[u] = badgeThresholdFor(u) + 1; });
      const u = us.find(x => unitBadgeEarned(x)); if(!u) return { err: 'no badge' }; setPinnedBadge(u);
      showHome(); await new Promise(r => setTimeout(r, 800));
      showProfile('profile');
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      const m = document.querySelector('#stage .pin-host > .pin-mark-hero'); if(!m) return { err: 'no pin' };
      const first = { op: +getComputedStyle(m).opacity, anims: m.getAnimations().filter(a => a.playState === 'running').length };
      /* pinned now: it springs in */
      const other = us.find(x => x !== u && unitBadgeEarned(x)); let fresh = null;
      if(other){ setPinnedBadge(other); try{ pinPaintMine(document.querySelector('#stage .pin-host.is-mine'), true); }catch(e){}
        const m2 = document.querySelector('#stage .pin-host > .pin-mark-hero'); fresh = m2 ? m2.getAnimations().length : null; }
      return { first, fresh }; }""")
    chk("(3) PINNED BADGE: there as Profile opens (%s), and a badge pinned now still springs in (%s animation)" % (r.get("first"), r.get("fresh")),
        r.get("first") and r["first"]["op"] > .99 and r["first"]["anims"] == 0 and (r.get("fresh") or 0) >= 1, r)
    errs += pg.errs; pg.ctx.close()

    # ---- (4) Next question
    RUNQ = """async()=>{ const wait=ms=>new Promise(r=>setTimeout(r,ms)); const unit=QUESTIONS[0].topic.trim();
      const idx=QUESTIONS.map((q,i)=>i).filter(i=>(QUESTIONS[i].topic||'').trim()===unit && inWholeUnit(QUESTIONS[i]));
      cfg.source='all'; cfg.mode='drill'; cfg.units=[unit]; beginRun(idx); for(let t=0;t<80&&!document.querySelector('.qpanel .choice');t++) await wait(100); await wait(600);
      const qi=order[pos]; const k=optionOrder(qi).indexOf(QUESTIONS[qi].answer); [...document.querySelectorAll('.qpanel .choice')][k].click(); await wait(2600);
      const b=document.querySelector('.foot > .floatbtn.qnext'); const ch=[...document.querySelectorAll('.qpanel .choice')].pop();
      const rem=parseFloat(getComputedStyle(document.documentElement).fontSize);
      const gap=(b.getBoundingClientRect().top - ch.getBoundingClientRect().bottom)/rem;
      /* the page moved under it (a pull past the top on iOS, here a shift of the page's content): does it go along? */
      const wrap=document.querySelector('.wrap'); const t0=b.getBoundingClientRect().top, c0=ch.getBoundingClientRect().top;
      wrap.style.translate='0 60px'; await wait(50); const moved=[b.getBoundingClientRect().top-t0, ch.getBoundingClientRect().top-c0]; wrap.style.translate='';
      return { pos:getComputedStyle(b).position, gap:Math.round(gap*100)/100, moved, over: document.documentElement.scrollHeight - innerHeight }; }"""
    for dev in ("promax", "se"):
        pg = G.open_dev(br, dev, inits=[G.seed_init("academy")], dsf=1)
        G.clear_popups(pg)
        r = pg.evaluate(RUNQ)
        good = r["pos"] != "fixed" and 2.85 <= r["gap"] <= 3.65 and abs(r["moved"][0] - r["moved"][1]) < 1 and abs(r["moved"][0]) > 50
        if dev == "promax": good = good and r["over"] <= 0
        chk("(4) NEXT QUESTION [%s]: in the page (%s), %.2frem under the answers, moves with the page %s, page past the screen by %dpx" % (dev, r["pos"], r["gap"], r["moved"], r["over"]), good, r)
        errs += pg.errs; pg.ctx.close()

    # ---- (5) unit cards
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=1)
    G.clear_popups(pg)
    r = pg.evaluate("""async ()=>{ const us = unitsInTeachingOrder().slice(0, 4); store.unitPerfects = store.unitPerfects || {}; us.forEach(u => { store.unitPerfects[u] = badgeThresholdFor(u) + 1; });
      cfg.mode = 'drill'; showSetup(); await new Promise(r => setTimeout(r, 2500));
      const read = b => { const be = getComputedStyle(b, '::before'); const art = b.querySelector('svg, .pick-badge-img'); const card = b.closest('label.pick').getBoundingClientRect();
        const r = b.getBoundingClientRect(); const ins = parseFloat(be.left) || 0;
        return { pool: be.display !== 'none' && be.content !== 'none' && /gradient/.test(be.backgroundImage) && !/transparent 0%/.test(be.backgroundImage),
                 halo: !!art && /drop-shadow/.test(getComputedStyle(art).filter), inside: r.left + ins >= card.left && r.right - ins <= card.right && r.bottom - ins <= card.bottom,
                 colour: b.style.getPropertyValue('--badge-glow') }; };
      const earned = [...document.querySelectorAll('.picks > label.pick .pick-badge.earned')].map(read);
      const not = [...document.querySelectorAll('.picks > label.pick .pick-badge:not(.earned)')].slice(0, 4).map(read);
      return { earned, not }; }""")
    e = r["earned"]; nn = r["not"]
    chk("(5) UNIT CARDS: %d found badges, each with a light in its own colour behind it inside the card (no filter: check-b382-units (4)); %d still to find, unlit" % (len(e), len(nn)),
        len(e) >= 3 and all(x["pool"] and x["inside"] and x["colour"] for x in e) and nn and not any(x["pool"] or x["halo"] for x in nn), r)
    errs += pg.errs; pg.ctx.close()

    # ---- (7) the slider's gold ends where the knob is; (8) a sheet up takes the chat button off; a slider in a sheet never pans the page
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=1); G.clear_popups(pg)
    r = pg.evaluate("""async ()=>{ cfg.mode='drill'; showSetup(); await new Promise(r=>setTimeout(r,1500));
      const sel=document.querySelector('.picks > label.pick'); sel && sel.click(); await new Promise(r=>setTimeout(r,400));
      const go=[...document.querySelectorAll('button')].find(b=>/Start/.test(b.textContent.trim()) && b.offsetParent); go && go.click(); await new Promise(r=>setTimeout(r,1200));
      const chat=document.querySelector('.chatdock-btn'); const host=document.querySelector('.unitoptions-modal-sheet .nsl');
      const out={ sheet: !!document.querySelector('.unitoptions-modal:not([hidden])'), chat: chat ? +getComputedStyle(chat).opacity : null, touch: host ? getComputedStyle(host).touchAction : null, pts: [] };
      if(!host) return out; const inp=host.querySelector('input'); const mn=+inp.min, mx=+inp.max;
      for(const f of [0,.25,.5,.75,1]){ inp.value=String(Math.round(mn+(mx-mn)*f)); inp.dispatchEvent(new Event('input',{bubbles:true})); await new Promise(r=>setTimeout(r,450));
        const fl=host.querySelector('.nsl-fill').getBoundingClientRect(), th=host.querySelector('.nsl-thumb').getBoundingClientRect(), tr=host.querySelector('.nsl-track').getBoundingClientRect();
        out.pts.push([+(+getComputedStyle(host).getPropertyValue('--f')).toFixed(3), Math.round(Math.max(tr.left, Math.min(fl.right, tr.right)) - tr.left), Math.round((th.left+th.right)/2 - tr.left), Math.round(tr.width)]); }
      return out; }""")
    pts = r.get("pts") or []
    mid_ok = [p for p in pts if 0 < p[0] < 1]
    chk("(7) THE SLIDER'S GOLD ENDS AT THE KNOB'S MIDDLE (within 3px between the ends), empty at 0, full at 100%%: %s" % pts,
        len(pts) == 5 and all(abs(p[1] - p[2]) <= 3 for p in mid_ok) and pts[0][1] <= 1 and abs(pts[-1][1] - pts[-1][3]) <= 1, r)
    chk("(8) A SHEET UP: the chat button is off the screen (opacity %s); its slider never pans the page (touch-action %s)" % (r.get("chat"), r.get("touch")),
        r.get("sheet") and r.get("chat") == 0 and r.get("touch") == "none", r)
    errs += pg.errs; pg.ctx.close()

    # ---- (9) the Home Screen warning, once more, red, for a browser tab that closed the old reminder
    seedX = "try{ if(!sessionStorage.getItem('__a2')){ sessionStorage.setItem('__a2','1'); localStorage.setItem('class26e.a2hs', String(Date.now() - 864e5)); localStorage.setItem('class26e.a2hs.bar', 'x' + (Date.now() - 4e8)); } }catch(e){}"
    pg = G.open_dev(br, "promax-tab", inits=[G.seed_init("academy"), seedX], dsf=1, wait=4000)
    pg.evaluate("()=>{ try{ showHome(); }catch(e){} }")
    got = None
    for _ in range(30):
        pg.wait_for_timeout(700)
        got = pg.evaluate("()=>({ bar: !!document.getElementById('a2hsbar'), warn: !!document.querySelector('#a2hsbar.is-warn'), sheet: document.querySelector('#a2hs-sheet') ? document.querySelector('#a2hs-sheet').dataset.from : null })")
        if got["sheet"]: break
    chk("(9) A BROWSER TAB THAT CLOSED THE REMINDER: the bar is back and red (%s), and the walkthrough opens once as a warning (%s)" % (got.get("warn"), got.get("sheet")),
        got["bar"] and got["warn"] and got["sheet"] == "remind", got)
    pg.evaluate("()=>{ document.getElementById('a2hs-sheet')?.remove(); location.reload(); }"); pg.wait_for_timeout(9000)
    again = pg.evaluate("()=>({ bar: !!document.getElementById('a2hsbar'), sheet: !!document.getElementById('a2hs-sheet') })")
    chk("(9) and the next launch: the red bar, no second walkthrough (%s)" % again, again["bar"] and not again["sheet"], again)
    errs += pg.errs; pg.ctx.close()

    # ---- (10) the installed iPad: its top row under the system's top blur, Nova's Skip with it
    pg = G.open_dev(br, "ipad", inits=[G.seed_init("academy")], dsf=1); G.clear_popups(pg)
    r = pg.evaluate("""async ()=>{ const on = document.documentElement.classList.contains('top-edge-on');
      const pr = document.createElement('div'); pr.style.cssText='position:fixed;top:var(--top-e);left:0;width:1px;height:1px'; document.body.appendChild(pr); const line = pr.getBoundingClientRect().top; pr.remove();
      novaTalk({ id:'nova-intro', label:'x', lines:[{text:'a'},{text:'b'}], finalLabel:'OK', onClose(){} }); await new Promise(r=>setTimeout(r,900));
      const sk = document.querySelector('.nt-skip').getBoundingClientRect(); document.getElementById('nova-intro')?.remove();
      return { on, line: Math.round(line), skipTop: Math.round(sk.top) }; }""")
    chk("(10) THE INSTALLED iPAD: the top line is on (%s) %dpx down (status bar 24 + the band), Skip at %d - on or under it" % (r["on"], r["line"], r["skipTop"]),
        r["on"] and r["line"] >= 50 and r["skipTop"] >= r["line"] - 1, r)
    errs += pg.errs; pg.ctx.close()

    # ---- (11) Unlocks: each track one card; (384.161) a LADDER again - a rung a tier, every rung saying what kind of thing it is; the Feats in sets
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=1); G.clear_popups(pg)
    r = pg.evaluate("""async ()=>{ showUnlockTracks(); await new Promise(r=>setTimeout(r,1200)); const v = unlockTrackView();
      const cards = [...document.querySelectorAll('.trk-card[data-track]')];
      const per = cards.map(c => ({ rows: c.querySelectorAll('.trk-tier').length, kinds: [...c.querySelectorAll('.trk-tier .trk-kind')].filter(k => k.textContent.trim()).length, tiles: c.querySelectorAll('.trk-tile').length }));
      const feats = [...document.querySelectorAll('.trk-feat-set')].map(x => x.querySelectorAll('.trk-tile').length);
      return { per, want: v.tracks.map(t => t.tiers.length), feats, nFeats: v.feats.length, h: document.documentElement.scrollHeight }; }""")
    per = r["per"]
    chk("(11) UNLOCKS: a card a track, a ladder - a rung a tier, each rung naming its kind, no tiles (384.161: \"I liked how it was before ... like a ladder\") - %s; Feats in %d sets (%s of %d)" % (
        [(p["rows"], p["kinds"]) for p in per], len(r["feats"]), r["feats"], r["nFeats"]),
        len(per) == len(r["want"]) and all(p["rows"] == w and p["kinds"] == w and p["tiles"] == 0 for p, w in zip(per, r["want"])) and len(r["feats"]) >= 3 and sum(r["feats"]) == r["nFeats"], r)
    errs += pg.errs; pg.ctx.close()
    br.close()
chk("(6) no page errors", not errs, errs[:2])
print("\nALL PASS" if ok else "\n%d FAILED" % fails)
sys.exit(0 if ok else 1)
