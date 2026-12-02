"""Build 383: the clean look beyond Home - a plain background and one solid card; the unit cards' green dot; the daily question
asking to be tapped.
Madison (round 1): "We need a cohesive look ... The main menu background is perfect, it's the rest though." / "What if we did like
a green glowing dot/circle signifying it's been selected?" / "The daily question button, when it's ready ... doesn't look very
cool or like 'click me' feel." Then (round 2, with Orbit's and Delta's screens): "I feel like the app may have too much Liquid
Glass ... the Netflix YouTube spots, they aren't Liquid Glass just a nice look. Same for both settings backgrounds, they are
clean ... profile and stuff within profile, the stats, the settings, the customize, the calendar, the unit selection screen,
review mode. HOWEVER, I love the way the flashcards look ... The result screen, same kinda thing ... the badge screen, that top
box, the rank up screen top box and the boxes that contain the rank information ... The sign up screen and everything and start
would have to be updated to reflect this all."
Phone 440x956, dark theme:
(1) Home keeps its sky (the stars at full); beyond Home - mode selection, the units, Profile, Stats, Settings, Customize, the
    Calendar, Review's list, the Rank and Badges screens, a results screen and a sign-up step - no stars and no wash layer;
(2) one card: every card on those screens is solid (an opaque fill), with no rim, no shadow, no blur and no gradient of its own -
    the same colour everywhere;
(3) the switches are a flat track with a flat lighter pill; the search field is the card's colour; (384) the chat button is Home's
    glass on every screen and the round back button wears the same glass;
(4) no serif display face on Profile, Stats, the Rank tab or Badges (the names and titles);
(5) a picked unit card: a step lighter, the green dot (scale 1, no tick), no green edge; unpicked: nothing in the corner;
(6) the daily question, ready: (384) lit and still - no light running round it - with a glow inside; answered: no running light;
(7) the flash cards keep their own look (their face's gradient and rim);
(8) round 3 - "more dull and less distracting so it's like leaving the main menu isn't such a major screen change ... darker but
    still little bit of the color from the theme": beyond Home the sky is Home's own turned down - at the screen's edge the
    glow's lift over the paper is a fraction of Home's (more than a quarter, less than four fifths) in the same hue; it EASES
    down (a moment after leaving Home it is between the two) and back up; a question is lower still; the status-bar colour
    follows it; html's fallback is turned down with it; in a browser tab the sky keeps its fades (as many layers as Home's).
Run:  python3 tools/check-b383-look.py   (--against OLD/index.html must FAIL)"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import os, sys, re, io
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "check-b382-savecode.py")).read().split("\nwith sync_playwright() as pw:")[0]
g = {"__file__": os.path.join(HERE, "check-b382-savecode.py"), "__name__": "b383l"}
exec(src, g)
from playwright.sync_api import sync_playwright
fails = g["fails"] = []
ck = g["ck"]
SKY = """()=>({ stars: +getComputedStyle(document.body,'::after').opacity, wash: !!document.getElementById('nova-wash') })"""
CARDS = """(sels)=>{ const out=[]; for(const sel of sels){ for(const e of [...document.querySelectorAll('#stage ' + sel)].slice(0, 3)){ const c=getComputedStyle(e); if(!e.getClientRects().length) continue;
    const a = (c.backgroundColor.match(/[\\d.]+/g) || []).map(Number); const alpha = /^rgba|\\/ /.test(c.backgroundColor) ? a[3] : 1;
    /* a gradient that paints anything: any of its colours not fully transparent */
    const grads = (c.backgroundImage.match(/gradient\\([^)]*(\\([^)]*\\)[^)]*)*\\)/g) || []).filter(gr => (gr.match(/(rgba?|color)\\([^)]*\\)/g) || []).some(col => { const n = col.match(/[\\d.]+/g) || []; return /rgba|\\//.test(col) ? +n[n.length - 1] > 0 : true; }));
    const bw = parseFloat(c.borderTopWidth) || 0; const rim = bw > 0 && !/rgba\\([^)]*, 0\\)$/.test(c.borderTopColor) && !/ \\/ 0\\)$/.test(c.borderTopColor);
    out.push({ sel, color: c.backgroundColor, alpha, grads: grads.length, rim, rimC: c.borderTopColor, shadow: c.boxShadow !== 'none', blur: (c.backdropFilter || c.webkitBackdropFilter || 'none') !== 'none' }); } }
  return out; }"""
# titles only (17px and up): the answer choices' reading face and the Settings wordmark are not this round's
SERIF = """()=>[...document.querySelectorAll('#stage *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && e.getClientRects().length)
  .map(e => [e.className, getComputedStyle(e).fontFamily, parseFloat(getComputedStyle(e).fontSize)]).filter(([k, f, z]) => z >= 17 && /^\\s*(georgia|"?iowan|times)/i.test(f)).map(([k]) => String(k).slice(0, 30))"""
def settle(pg, js, ms=1400):
    pg.evaluate("()=>{ document.querySelectorAll('.intro-popup,.daily-alert,#intro-pop,.nova-talk').forEach(e=>e.remove()); %s }" % js); pg.wait_for_timeout(ms)
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=g["CHROME"])
    errs = []
    ctx, pg = g["open_page"](br, g["init_account"]("", g["store"]()), errs=errs)
    pg.evaluate("()=>{ try{ theme.accent='elite'; applyTheme(); }catch(e){} }"); pg.wait_for_timeout(400)
    settle(pg, "store.dailyQuestionDate=null; showHome();", 2200)
    h = pg.evaluate(SKY)
    ck("(1) Home keeps its sky: the stars at full (%s)" % h, h["stars"] >= .95, h)
    d = pg.evaluate("""()=>{ const b=document.querySelector('.daily-question-fab'); const r=b && b.querySelector('.dq-ring');
      if(!b || !r) return null; const be=getComputedStyle(r,'::before'), af=getComputedStyle(r,'::after');
      return { ready: b.classList.contains('is-ready'), ring: +getComputedStyle(r).opacity, comet: be.animationName, glow: af.animationName,
               cometOn: be.content !== 'none' && parseFloat(be.width) > 0 }; }""")
    # REVISED IN 384: "The ready version is it just spinning and that's distracting" - ready is still and lit: no comet, the ring
    # drawn (its ::before a glow, not a turning light), the colour inside breathing
    ck("(6) the daily question, ready: lit and still - no turning light, a glow inside (%s)" % d,
       d and d["ready"] and d["ring"] > .9 and d["comet"] in ("none", "") and d["glow"] not in ("none", ""), d)
    # (8) the sky beyond Home: Home's, turned down, eased
    SK = """()=>{ const b=getComputedStyle(document.body,'::before'), h=getComputedStyle(document.documentElement);
      return { k: parseFloat(b.getPropertyValue('--sky-k')), hk: parseFloat(h.getPropertyValue('--sky-k')), layers: (b.backgroundImage.match(/gradient\\(/g) || []).length,
               meta: document.getElementById('themecolor').content, paper: getComputedStyle(document.body).getPropertyValue('--paper').trim() }; }"""
    def edge(pg):   # the left margin beside the cards, under the top glow
        im = Image.open(io.BytesIO(pg.screenshot(clip={"x": 2, "y": 130, "width": 12, "height": 260}))).convert("RGB")
        return im.resize((1, 1), Image.BILINEAR).getpixel((0, 0))
    def lift(px, paper): return sum(abs(a - b) for a, b in zip(px, paper))
    PAPER = pg.evaluate("()=>{ const d=document.createElement('div'); d.style.cssText='position:fixed;width:1px;height:1px;background:var(--paper)'; document.body.appendChild(d); const c=getComputedStyle(d).backgroundColor.match(/[\\d.]+/g).map(Number); d.remove(); return c.slice(0,3).map(v=>v<=1&&c.length>3&&/color\\(/.test(getComputedStyle(document.body).backgroundColor)?Math.round(v*255):Math.round(v)); }")
    hs = pg.evaluate(SK); hpx = edge(pg)
    pg.evaluate("()=>{ showAppearance(); }"); pg.wait_for_timeout(160)
    mid = pg.evaluate(SK)
    pg.wait_for_timeout(1400)
    bs = pg.evaluate(SK); bpx = edge(pg)
    hl, bl = lift(hpx, PAPER), lift(bpx, PAPER)
    hue = lambda px: (px[0] - px[2])
    ck("(8) beyond Home the sky is Home's turned down: the glow's lift over the paper %d of Home's %d (%s vs %s, paper %s)" % (bl, hl, bpx, hpx, PAPER),
       hl > 6 and .25 * hl < bl < .8 * hl and (hue(bpx) - hue(PAPER)) * (hue(hpx) - hue(PAPER)) >= 0, [hpx, bpx, PAPER])
    ck("(8) it eases: a moment after leaving Home the sky is between the two (%s -> %s -> %s)" % (hs.get("k"), mid.get("k"), bs.get("k")),
       hs["k"] == hs["k"] and bs["k"] == bs["k"] and bs["k"] < mid["k"] < hs["k"], [hs, mid, bs])
    ck("(8) the status-bar colour follows it (%s on Home, %s here)" % (hs["meta"], bs["meta"]), hs["meta"] != bs["meta"], [hs, bs])
    ck("(8) html's fallback is turned down with it (%s / %s)" % (bs["hk"], bs["k"]), bs["hk"] == bs["k"] and hs["hk"] == hs["k"], [hs, bs])
    ck("(8) in a browser tab the sky keeps its layers and fades beyond Home (%d, Home %d)" % (bs["layers"], hs["layers"]), bs["layers"] == hs["layers"] and hs["layers"] >= 3, [hs, bs])
    pg.evaluate("""()=>{ const t=topicsIn(QUESTIONS)[6]; cfg.mode='drill'; cfg.units=[t]; cfg.source='all';
      beginRun(QUESTIONS.map((q,i)=>[q,i]).filter(([q])=>(q.topic||'').trim()===t).map(([,i])=>i).slice(0,3), null, null); }""")
    for _ in range(30):
        pg.wait_for_timeout(250)
        if pg.evaluate("()=>document.body.classList.contains('has-active-question')"): break
    pg.wait_for_timeout(1200)
    qs = pg.evaluate(SK)
    ck("(8) a question turns it lower still (%s, beyond Home %s)" % (qs["k"], bs["k"]), qs["k"] == qs["k"] and qs["k"] < bs["k"], qs)
    pg.evaluate("()=>{ showHome(); }"); pg.wait_for_timeout(160)
    up = pg.evaluate(SK); pg.wait_for_timeout(1400); back = pg.evaluate(SK)
    ck("(8) and eases back up on the way Home (%s -> %s)" % (up["k"], back["k"]), qs["k"] < up["k"] < back["k"] and back["k"] == hs["k"], [up, back])
    pg.evaluate("()=>{ store.dailyQuestionDate = dailyPeriodKey(); showHome(); }"); pg.wait_for_timeout(1500)
    d2 = pg.evaluate("""()=>{ const b=document.querySelector('.daily-question-fab'); const r=b && b.querySelector('.dq-ring'); if(!b||!r) return null;
      const be=getComputedStyle(r,'::before'); return { done: b.classList.contains('is-done'), comet: be.content === 'none' ? 'none' : be.animationName }; }""")
    ck("(6) answered: no running light (%s)" % d2, d2 and d2["done"] and d2["comet"] in ("none", ""), d2)
    screens = [("mode selection", "showModeSelect();", [".modecard"]),
               ("the units", "cfg.mode='drill'; cfg.units=[]; showSetup();", [".picks > label.pick"]),
               ("Profile", "showProfile('profile');", [".profile-identity-tab > .profile-hero", ".profile-identity-tab > .pf-goal", ".pf-case .pf-ccase"]),
               ("Stats", "showProfile('stats');", [".profile-stats-tab > .points-progress-sect"]),
               ("Settings", "showAppearance();", [".settings-card"]),
               ("Customize", "showCustomize();", [".cz-row"]),
               ("the Calendar", "showCalendarTab();", [".screen-calendar-tab .cal-card", ".cal-monthview"]),
               ("Review's list", "showAnswerReview([topicsIn(QUESTIONS)[6]], 'all');", [".ar-head"]),
               ("the Rank tab", "showRanksScreen('ranks');", [".rankhero", ".rankmap-card"]),
               ("Badges", "showRanksScreen('badges');", [".badges-head"])]
    allcards, colors, serifs, settings_colors = [], set(), {}, set()
    for name, js, sels in screens:
        settle(pg, js)
        s = pg.evaluate(SKY)
        ck("(1) %s: no stars, no wash (%s)" % (name, s), s["stars"] <= .01 and not s["wash"], s)
        cs = pg.evaluate(CARDS, sels)
        if not cs: ck("(2) %s: its cards are on screen" % name, False, sels)
        for c in cs:
            c["screen"] = name; allcards.append(c)
            # (384.133) Settings' own cards are iOS's #2C2C2E (settingslook, 384.110: "Delta's cards are iOS's own #2C2C2E on #1C1C1E"), the one place that
            # is not the --surface-1 token: read apart, and still one colour among themselves
            # (384.133 follow) ...and so are the six screens that follow it (Customize, Friends, Rank, Badges, Stats, Profile: "the other six screens must follow
            # Settings' new look"): ONE colour for Settings and those six together (the Delta group), and one of its own for every other card (units, modes, Calendar, Review)
            (settings_colors if name in ("Settings", "Profile", "Stats", "Customize", "the Rank tab", "Badges") else colors).add(re.sub(r"\s+", "", c["color"]))
        sf = pg.evaluate(SERIF) if name in ("Profile", "Stats", "the Rank tab", "Badges") else []
        if sf: serifs[name] = sf
        if name == "Profile":
            seg = pg.evaluate("""()=>{ const t=document.querySelector('#stage .navsegment.profiletabs'), sl=t && (t.querySelector('.seg-slider') || t.querySelector('.iconbtn.active'));
              const ct=getComputedStyle(t), cs=getComputedStyle(sl); return { track: ct.backgroundColor, trackImg: ct.backgroundImage, trackRim: ct.borderTopColor, trackBlur: ct.backdropFilter,
                pill: cs.backgroundColor, pillImg: cs.backgroundImage, pillShadow: cs.boxShadow }; }""")
            # REVISED IN 384 r18: "It should be designed like the Delta one, look like it" - Delta's control is a LIGHTER track with a
            # DARKER thumb (the thumb has a soft inner edge, so it is no longer shadowless); no blur on either. check-b384-segdelta holds the rest.
            def _lum(c):
                m = re.match(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)", c or ""); return .2126 * float(m.group(1)) + .7152 * float(m.group(2)) + .0722 * float(m.group(3)) if m else None
            lt, lp = _lum(seg["track"]), _lum(seg["pill"])
            # (384.133) REVISED BY 384.116 (segglass, "raised liquid glass"): the track is the glass and carries the blur (iOS: the blur is on the track, the thumb a solid
            # child of it); still a lighter track with a darker, flat thumb. check-b384-segglass holds the rest.
            ck("(3) the switch is Delta's lighter track and darker thumb, its track the glass (blurred), the thumb flat (%s)" % seg,
               seg["pillImg"] == "none" and "blur" in (seg["trackBlur"] or "") and lt is not None and lp is not None and lt - lp >= 8, seg)
            btn = pg.evaluate("""()=>{ const c=getComputedStyle(document.getElementById('chatdock-btn')); return { img: c.backgroundImage, blur: c.backdropFilter || c.webkitBackdropFilter, bg: c.backgroundColor }; }""")
            # REVISED IN 384: "the chat button on home looks amazing, revert the chat button it looks like that everywhere" - beyond
            # Home it is Home's glass again (build 380's tab-bar recipe), not 383's flat disc
            # (384.133) REVISED IN 384.78 ("all it did was change the colour of the chat button, and now the chat button doesn't match"): the top band's buttons are Home's
            # glass WITHOUT the backdrop blur on every screen (a blurred top band was the soft titles of 384 r17; check-b384-topband holds that nothing up there blurs)
            ck("(3) the chat button beyond Home is Home's glass - its gradient, unblurred (%s)" % btn, "gradient" in btn["img"] and "blur" not in (btn["blur"] or ""), btn)
        if name == "the units":
            f = pg.evaluate("()=>{ const i=document.querySelector('#stage .searchwrap input'); const c=getComputedStyle(i); return { bg: c.backgroundColor, img: c.backgroundImage, rim: c.borderTopColor, bw: parseFloat(c.borderTopWidth) || 0 }; }")
            # (384.133) REVISED IN 384.111 (searchbar, "every search field is one Apple capsule"): iOS's search fill - a translucent neutral grey over the card (rgba(118,118,128,.24)
            # in Apple's own), no gradient, no rim. Read as a shape: neutral (channels within 16), translucent (alpha .1 to .4), flat, no border width.
            _m = re.match(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?", f["bg"] or "")
            _ok = bool(_m) and max(float(_m.group(i)) for i in (1, 2, 3)) - min(float(_m.group(i)) for i in (1, 2, 3)) <= 16 and .1 <= float(_m.group(4) or 1) <= .4
            ck("(3) the units' search field is Apple's capsule fill - a flat translucent neutral grey, no rim (%s)" % f, f["img"] == "none" and f["bw"] == 0 and _ok, f)
        if name == "mode selection":
            b = pg.evaluate("()=>{ const c=getComputedStyle(document.querySelector('#stage .ios-nav-back')); return { img: c.backgroundImage, shadow: c.boxShadow, blur: c.backdropFilter }; }")
            # REVISED IN 384: "I think the new back button needs to match it as well" - the chat button's glass
            ck("(3) the round back button wears the chat button's glass - gradient, shadow, unblurred like it (%s)" % b, "gradient" in b["img"] and b["shadow"] != "none" and "blur" not in (b["blur"] or ""), b)
    bad = [c for c in allcards if c["alpha"] < .99 or c["grads"] or c["rim"] or c["shadow"] or c["blur"]]
    ck("(2) every card beyond Home is solid - opaque, no gradient, rim, shadow or blur (%d of %d)" % (len(allcards) - len(bad), len(allcards)), allcards and not bad, bad[:4])
    ck("(2) and one colour (%s; Settings' and the six screens' cards, %s, are one colour of their own)" % (sorted(colors), sorted(settings_colors)), len(colors) == 1 and len(settings_colors) == 1 and settings_colors != colors, [sorted(colors), sorted(settings_colors)])
    ck("(4) no serif display face on Profile, Stats, Ranks or Badges", not serifs, serifs)
    # results
    pg.evaluate("""()=>{ const t=topicsIn(QUESTIONS)[6]; cfg.mode='drill'; cfg.units=[t]; cfg.source='all';
      beginRun(QUESTIONS.map((q,i)=>[q,i]).filter(([q])=>(q.topic||'').trim()===t).map(([,i])=>i).slice(0,3), null, null); }""")
    pg.wait_for_timeout(4500)
    pg.evaluate("()=>{ try{ order.forEach(qi=>{ attempts[qi]=1; }); pos=order.length; summarize(); }catch(e){} }"); pg.wait_for_timeout(4500)
    r = pg.evaluate(SKY)
    ck("(1) a results screen: no stars, no wash (%s)" % r, r["stars"] <= .01 and not r["wash"], r)
    rc = pg.evaluate(CARDS, [".rs-screen .rs-card:not(.hfx-tinted)"])
    tone = pg.evaluate("()=>[...document.querySelectorAll('#stage .rs-grade-tone')].map(t=>getComputedStyle(t).display)")
    rbad = [c for c in rc if c["alpha"] < .99 or c["grads"] or c["rim"] or c["shadow"]]
    ck("(2) the results' cards are the solid card, the grade's coloured frame gone (%d cards, tone %s)" % (len(rc), tone), rc and not rbad and all(t == "none" for t in tone), rbad[:3] or tone)
    # (5) the picked dot - (384) in the theme's colour: "what if the color of that was matched to your theme?" (it was iOS green, 383)
    settle(pg, "showHome(); cfg.mode='drill'; cfg.units=[]; showSetup();", 1500)
    pg.evaluate("()=>{ const c=document.querySelectorAll('.picks > label.pick')[1]; c.querySelector('input').click(); }"); pg.wait_for_timeout(900)
    DOT = """()=>{ const cs=[...document.querySelectorAll('.picks > label.pick')]; const on=cs[1], off=cs[0];
      const b=on.querySelector(':scope > .box'), s=getComputedStyle(b), o=getComputedStyle(off.querySelector(':scope > .box'));
      const t=b.querySelector('.pick-tick'); const m=new DOMMatrixReadOnly(s.transform);
      const probe=document.createElement('span'); probe.style.color='var(--theme-c2)'; on.appendChild(probe); const theme=getComputedStyle(probe).color; probe.remove();
      const num=c=>{ const n=(c.match(/[\d.]+/g)||[]).map(Number); return /^color\(/.test(c) ? n.slice(0,3).map(x=>x*255) : n.slice(0,3); };
      const stops=(s.backgroundImage.match(/(rgba?\([^)]*\)|color\(srgb[^)]*\))/g)||[]).map(num), th=num(theme);
      const near=stops.some(c=>c.length===3 && c.every((v,i)=>Math.abs(v-th[i])<=6));
      const co=getComputedStyle(on), cf=getComputedStyle(off);
      return { picked: on.classList.contains('pick-checked'), op: +s.opacity, scale: Math.round(Math.hypot(m.a, m.b) * 100) / 100, theme, near,
               tickShown: !!t && getComputedStyle(t).display !== 'none', offOp: +o.opacity, w: Math.round(b.getBoundingClientRect().width),
               onBg: co.backgroundColor, offBg: cf.backgroundColor, onRim: co.borderTopColor, onShadow: co.boxShadow }; }"""
    dot = pg.evaluate(DOT)
    ck("(5) a picked unit: a step lighter, the dot at full in the theme's colour (%s), no tick, no edge (%s)" % (dot["theme"], dot),
       dot["picked"] and dot["op"] > .95 and abs(dot["scale"] - 1) < .02 and dot["near"] and not dot["tickShown"] and dot["w"] <= 16
       and dot["onBg"] != dot["offBg"] and dot["onShadow"] == "none" and (re.search(r",\s*0\)$", dot["onRim"]) or "/ 0)" in dot["onRim"] or dot["onRim"] == "rgba(0, 0, 0, 0)"), dot)
    th0 = dot["theme"]
    pg.evaluate("()=>{ document.documentElement.setAttribute('data-accent', document.documentElement.getAttribute('data-accent') === 'vanguard' ? 'veteran' : 'vanguard'); }"); pg.wait_for_timeout(300)
    dot2 = pg.evaluate(DOT)
    ck("(5) ...and another theme's dot is that theme's colour (%s -> %s)" % (th0, dot2["theme"]), dot2["near"] and dot2["theme"] != th0, dot2)
    ck("(5) an unpicked card: nothing in the corner", dot["offOp"] < .05, dot)
    # (7) the flash cards keep theirs
    settle(pg, "showFlashcards([topicsIn(QUESTIONS)[6]], 'all');", 1500)
    fcf = pg.evaluate("()=>{ const f=document.querySelector('#stage .fc-face'); const c=getComputedStyle(f); return { img: c.backgroundImage.slice(0, 40), rim: c.borderTopColor, bw: c.borderTopWidth }; }")
    ck("(7) the flash cards keep their own face - a gradient and a rim (%s)" % fcf, "gradient" in fcf["img"] and float(fcf["bw"].replace("px","") or 0) > 0, fcf)
    ck("no page errors", not errs, errs[:2])
    ctx.close()
    # a sign-up step: the clean look too
    errs2 = []
    ctx, pg = g["open_page"](br, g["SEEN"], errs=errs2)
    pg.evaluate("()=>{ showSignUpCheck(); }"); pg.wait_for_timeout(1300)
    su = pg.evaluate(SKY)
    ck("(1) a sign-up step (New to Nova?): no stars, no wash (%s)" % su, su["stars"] <= .01 and not su["wash"], su)
    pg.evaluate("()=>{ showWelcome(); }"); pg.wait_for_timeout(1300)
    wl = pg.evaluate(SKY)
    ck("(1) Welcome (its planet) keeps Home's sky (%s)" % wl, wl["stars"] >= .95, wl)
    ctx.close()
    br.close()
print("\nALL PASS" if not fails else "\nFAILED: %d" % len(fails))
sys.exit(1 if fails else 0)
