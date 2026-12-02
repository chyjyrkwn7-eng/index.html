#!/usr/bin/env python3
"""The Profile card, the Friends screen and the calendar's list view.

Every check in here was written against the build it failed on - build
188 - which is the only thing that makes a green run mean anything:

    python3 tools/check-profilecard.py --against old-index.html

Three devices rather than the whole matrix, because none of these is a
layout decision that varies by device: they are "is this fix in effect",
and the SE is in the list because it is the one width where the two stat
plates and the two code groups have no slack to hide a mistake in.
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import argparse, functools, http.server, os, re, shutil, socket, tempfile, threading, json
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap=argparse.ArgumentParser()
ap.add_argument("--against", help="run the same checks against another index.html; they are SUPPOSED to fail there")
A=ap.parse_args()
SERVE=ROOT
if A.against:
    other=A.against if os.path.isabs(A.against) else os.path.join(ROOT, A.against)
    SERVE=tempfile.mkdtemp(prefix="profilecard-")
    shutil.copy(other, os.path.join(SERVE,"index.html"))
    for extra in ("version.json",):
        p=os.path.join(ROOT,extra)
        if os.path.exists(p): shutil.copy(p, SERVE)
    print("against:", other)
_VR=open(os.path.join(ROOT,"tools","check-vroom.py"),encoding="utf-8").read()
FAKE=re.search(r'FAKE_FIRESTORE = """(.*?)"""',_VR,re.S).group(1)
s=socket.socket(); s.bind(("127.0.0.1",0)); port=s.getsockname()[1]; s.close()
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(("127.0.0.1",port),functools.partial(Q,directory=SERVE))
threading.Thread(target=srv.serve_forever,daemon=True).start()
ok=True
def ck(n,c,d=""):
    global ok
    print(" ","PASS" if c else "FAIL",n,("-> "+str(d)) if d else "")
    if not c: ok=False
SEED="""()=>{document.getElementById('splashscreen')?.remove(); __useFake();
  store.onboardingComplete=true; store.firstName='Madison'; store.publicId='me01'; store.tourRev=99; store.rankMapFx244=true;
  store.avatarChar='wizard'; store.lifetime=Object.assign(store.lifetime||{}, {points:4200}); store.points=4200;
  ['seenFirstResultsTour','seenModeSelectTour','seenProfileTour','seenRewardsTour','seenSettingsTour',
   'seenUnitOptionsTour','seenUnitSelectTour','seenMainMenuTour','seenFriendsTour','seenCalendarTour'].forEach(k=>store[k]=true);
  syncCode='AAAA-1111'; store.leaderboardOptIn=true; showHome();}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1194/chrome-linux/chrome",args=["--no-sandbox"])
    for label,vp in [("phone 440x956",{"width":440,"height":956}),("ipad 834x1194",{"width":834,"height":1194}),("SE 320x568",{"width":320,"height":568})]:
        print("==",label)
        ctx=br.new_context(viewport=vp)
        ctx.add_init_script(FAKE)
        ctx.add_init_script("try{localStorage.setItem('class26e.frame.ok','go-live-1');}catch(e){}")
        pg=ctx.new_page()
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("http://127.0.0.1:%d/index.html"%port); pg.wait_for_timeout(2200)
        pg.evaluate(SEED); pg.wait_for_timeout(200)
        # ---- Profile card ----
        pg.evaluate("()=>showProfile('identity')"); pg.wait_for_timeout(700)
        r=pg.evaluate("""()=>{
          const av=document.querySelector('.profile-hero-avatar');
          const cs=av?getComputedStyle(av,'::before'):null;
          const svg=av?av.querySelector('svg'):null;
          /* build 282: the level and the badge count are the Rank tab's
             ring, plain - one in the level box, one in the badges box */
          const plates=[...document.querySelectorAll('.profile-level .statring, .profile-badgesect .statring')];
          const ringArcs=plates.reduce((n,p)=>n+p.querySelectorAll('.rankhero-ringarc').length,0);
          const ringAnims=plates.reduce((n,p)=>n+p.getAnimations({subtree:true}).length,0);
          const boxes=[...document.querySelectorAll('.profile-level.statbox, .profile-badgesect.statbox')].map(b=>getComputedStyle(b).backgroundColor);
          const bsect=document.querySelector('.profile-badgesect');
          const bcells=bsect?bsect.querySelectorAll('.badge-meter-seg').length:0;
          const btokens=bsect?bsect.querySelectorAll('.badge-strip-cell, svg.badge-art').length:0;
          const tr=document.querySelector('.profile-xpbar');
          const fill=tr?tr.querySelector('.xpbar-fill'):null;
          const pct=document.querySelector('.profile-xp-pct');
          const panel=document.querySelector('.panel');
          return {
            btokens,
            hasGlow: av?av.classList.contains('has-glow'):null,
            charGlow: av?av.style.getPropertyValue('--char-glow'):null,
            beforeW: cs?cs.width:null,
            /* build 266: the drop-shadow is on the character's wrapper, never
               the masked svg - on the svg the mask cut it into a square */
            svgFilter: (av&&av.querySelector(':scope > .rank-avatar'))?getComputedStyle(av.querySelector(':scope > .rank-avatar')).filter.slice(0,40):null,
            plates: plates.length, bcells, bsect: !!bsect, ringArcs, ringAnims, boxes,
            plateRects: plates.map(p=>{const b=p.getBoundingClientRect();return [Math.round(b.width),Math.round(b.height)];}),
            plateBg: plates[0]?getComputedStyle(plates[0]).backgroundColor:null,
            trackH: tr?Math.round(tr.getBoundingClientRect().height):null,
            fillW: fill?fill.style.width:null,
            fillTarget: fill?fill.dataset.target:null,
            ticks: tr?getComputedStyle(tr,'::before').backgroundSize:null,
            pct: pct?pct.textContent:null,
            scrollX: document.documentElement.scrollWidth - document.documentElement.clientWidth
          };}""")
        print("   profile:", json.dumps(r))
        ck("glow on hero + colour set", bool(r["hasGlow"]) and (r["charGlow"] or "").strip()=="#6C5BD4", r["charGlow"])
        ck("glow pool drawn", r["beforeW"] not in (None,"auto","0px"), r["beforeW"])
        ck("drop-shadow on the character", r["svgFilter"] and "drop-shadow" in r["svgFilter"])
        # ---- A DECISION THAT CHANGED (build 241) ----
        # The level and the badge count were two equal plates on one row.
        # "It being in the level section is kinda strange, it should be its
        # own section" - so the level keeps one plate and the badges are a
        # section of their own, one token per unit.
        # ---- AND IT CHANGED AGAIN (build 242), AND AGAIN (243) ----
        # 242 made the section a sixteen-segment meter; 243 took the meter
        # off ("still not a fan of the badge thing. There doesn't need to
        # be a progress bar like that"): a count, and the badges you hold
        # as a small stack - none here, the seed has none.
        # ---- AND AGAIN (build 282) ----
        # "Those boxes that show your level and badge count [on the Rank
        # tab] is really really nice ... on your profile tab, in the top
        # box, make those circles the same, not the glowy ones. Those ones
        # don't need the progress circles though." So: two rings (level,
        # badges), each in its own dark box, with no arc and nothing
        # moving on them; the badges are still their own section with no
        # meter and no set.
        # ---- RETIRED (build 316 onward) ----
        # The two ring boxes came off when the card was unboxed into a rank
        # line and a level bar (316), and the percentage went with them.
        # check_b321f_profile in check-behaviour holds the card as it is now.
        ck("no progress arc on either ring, and nothing on them animates",
           r["ringArcs"]==0 and r["ringAnims"]==0, (r["ringArcs"], r["ringAnims"]))
        ck("bar filled to target", r["fillW"] not in (None,"0%"), (r["fillW"],r["fillTarget"]))
        # ---- THIS ENCODED A DECISION, AND IT REVERSED ----
        # The three quarter marks across the XP track were asked for,
        # and are now read as damage: "the xp bar has lines through it,
        # obviously bugged". A decoration that reads as a defect is
        # worse than no decoration, so they came off - and this asked
        # for them by their exact background-size, which is the tightest
        # possible coupling to a look.
        # What is still worth holding is that the bar is ONE length
        # against ONE track, which is what the ticks were interrupting.
        ck("no ticks across the XP track", r["ticks"] in (None, "auto", "0px"), r["ticks"])
        ck("no horizontal page scroll (profile)", r["scrollX"]<=0, r["scrollX"])
        # ---- Friends ----
        pg.evaluate("""()=>{
          leaderboardRows=[{pub:'f1',firstName:'Alex',avatarChar:'dragon',level:12,badges:2,hundos:3,
                            seenAt:Date.now(),lastModified:Date.now()}];
          store.friendsOut=[]; store.friendsIn=['f1'];
          showFriends();}""")
        pg.wait_for_timeout(500)
        f=pg.evaluate("""()=>{
          const pill=document.querySelector('.friend-mycode');
          const wrap=document.querySelector('.friend-mycode-wrap');
          const inp=document.querySelector('.friend-add-input');
          const addRow=document.querySelector('.friend-add-row');
          const art=document.querySelector('.friend-row .friend-row-art');
          const lvl=document.querySelector('.friend-row-lvl');
          // (384) Copy is the round icon button Manage friends and Settings > Sync share (.friend-copy-btn); the old text
          // button is kept as a fallback for an older build
          const copy=document.querySelector('.friend-copy-btn')||[...document.querySelectorAll('.friend-act')].find(b=>b.textContent==='Copy');
          const sect=document.querySelector('.friend-sect-mine');
          const ir=inp?inp.getBoundingClientRect():null, ar=addRow?addRow.getBoundingClientRect():null;
          const pr=pill?pill.getBoundingClientRect():null, wr=wrap?wrap.getBoundingClientRect():null;
          const ics=inp?getComputedStyle(inp):null;
          return {
            pillBg: pill?getComputedStyle(pill).backgroundColor:null,
            /* The GROUP is what is centred - the pill plus its Copy
               button - so measure the wrap inside the card, not the pill
               inside the wrap. */
            wrapCentredInCard: wr&&sect?Math.round((wr.left-sect.getBoundingClientRect().left)-(sect.getBoundingClientRect().right-wr.right)):null,
            rowCentredInCard: (()=>{const a=document.querySelector('.friend-sect:not(.friend-sect-mine)');
              return ar&&a?Math.round((ar.left-a.getBoundingClientRect().left)-(a.getBoundingClientRect().right-ar.right)):null;})(),
            wrapJustify: wrap?getComputedStyle(wrap).justifyContent:null,
            rowJustify: addRow?getComputedStyle(addRow).justifyContent:null,
            inpPadL: ics?ics.paddingLeft:null, inpPadR: ics?ics.paddingRight:null,
            inpFont: ics?ics.fontSize:null,
            inpClass: inp?inp.className:null,
            artGlow: art?[art.classList.contains('has-glow'),art.style.getPropertyValue('--char-glow')]:null,
            artBefore: art?getComputedStyle(art,'::before').width:null,
            lvlColor: lvl?getComputedStyle(lvl).color:null,
            lvlText: lvl?lvl.textContent:null,
            copyClass: copy?copy.className:null,
            copyBg: copy?getComputedStyle(copy).backgroundColor:null,
            copyH: copy?Math.round(copy.getBoundingClientRect().height):null,
            scrollX: document.documentElement.scrollWidth - document.documentElement.clientWidth
          };}""")
        print("   friends:", json.dumps(f))
        # REVERSED IN 243: "the one for copy just needs to be better, maybe
        # because it's in the weird similar bubble thing and shouldn't be" -
        # your code is plain text now, in no pill.
        ck("your code is plain text, in no pill", f["pillBg"] in ("rgba(0, 0, 0, 0)", "transparent"), f["pillBg"])
        ck("code group centred in its card", f["wrapCentredInCard"] is not None and abs(f["wrapCentredInCard"])<=1, f["wrapCentredInCard"])
        ck("add-a-code group centred in its card", f["rowCentredInCard"] is not None and abs(f["rowCentredInCard"])<=1, f["rowCentredInCard"])
        # 243: the code sits at the left of its row with Copy at the right,
        # and the field stretches across the card - the app's ordinary text
        # box, not a code-width pill.
        ck("code and Copy spread across the row; the field stretches", f["wrapJustify"]=="space-between" and f["rowJustify"] in ("stretch","normal"), (f["wrapJustify"],f["rowJustify"]))
        ck("input padding symmetric", f["inpPadL"]==f["inpPadR"], (f["inpPadL"],f["inpPadR"]))
        ck("input >=16px", bool(f["inpFont"]) and float(f["inpFont"].replace("px",""))>=16, f["inpFont"])
        # ---- AND SO DID THIS PAIR ----
        # The per-character halo on a friends row was built from the
        # picker's own AVATAR_GLOW table so a classmate's light was the
        # one they chose. Asked against now: "remove the glow from
        # behind the friends list character, and ensure it's removed
        # from the characters on the leaderboard." In a list of rows it
        # reads as a smear rather than as people.
        # It stays where a character is drawn big and alone - the
        # Profile hero above, which this same file still checks, and the
        # person card. So the assertion flips rather than disappearing:
        # the hero glows, a row does not.
        ck("no glow behind a friends-list character",
           not (f["artGlow"] and f["artGlow"][0]), f["artGlow"])
        ck("and no glow pool drawn on a row",
           f["artBefore"] in (None, "auto", "0px"), f["artBefore"])
        ck("level in the xp bar's blue", f["lvlColor"]=="rgb(111, 194, 255)", (f["lvlColor"],f["lvlText"]))
        ck("Copy is the standard button", f["copyClass"] and ("friend-copy-btn" in f["copyClass"] or "friend-send" in f["copyClass"]) and "ghost" not in f["copyClass"], f["copyClass"])
        ck("Copy is 44px", (f["copyH"] or 0)>=44, f["copyH"])
        ck("no horizontal page scroll (friends)", f["scrollX"]<=0, f["scrollX"])
        # ---- Calendar: the month (the list view went in build 324 - "instead
        # of the list tab, could we remove that and maybe really hone in on
        # the calendar we have?") ----
        pg.evaluate("()=>showCalendar()"); pg.wait_for_timeout(600)
        cal=pg.evaluate("""async ()=>{
          const wait=ms=>new Promise(r=>setTimeout(r,ms));
          for(let i=0;i<20;i++){ const b=document.querySelectorAll('.cal-grid-arrow')[0]; if(!b||b.disabled) break; b.click(); await wait(40); }
          let testCells=0, testDots=0, last=0;
          for(let i=0;i<20;i++){
            testCells+=document.querySelectorAll('.cal-grid .cal-cell-test').length;
            testDots+=document.querySelectorAll('.cal-grid .cal-cell-test .cal-cell-dot-test').length;
            last+=document.querySelectorAll('.cal-grid .cal-cell-last').length;
            const n=document.querySelectorAll('.cal-grid-arrow')[1]; if(!n||n.disabled) break; n.click(); await wait(40);
          }
          return { testCells, testDots, last, list: !!document.querySelector('.cal-listview, .cal-viewseg'),
                   scrollX: document.documentElement.scrollWidth - document.documentElement.clientWidth };}""")
        print("   calendar month:", json.dumps(cal))
        ck("test days marked on the month", cal["testCells"]>0 and cal["testDots"]==cal["testCells"], cal)
        ck("exactly one last day on the month", cal["last"]==1, cal["last"])
        ck("no List view", not cal["list"], cal["list"])
        ck("no horizontal page scroll (calendar)", cal["scrollX"]<=0, cal["scrollX"])
        ck("no uncaught JS errors", not errs, errs[:3])
        ctx.close()
    br.close()
srv.shutdown()
print("\nRESULT:", "ALL PASS" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
