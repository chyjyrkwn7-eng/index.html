#!/usr/bin/env python3
"""The Virtual Room chat: colours, the unread count, and the announcement.

Every check here is written against the build that did not have them, and
--against <dir> runs it there: it has to FAIL on that build or it is
measuring nothing.

The room document is driven directly rather than through Firestore - the
SDK is blocked in the sandbox - so what is exercised is the app's own
snapshot handler, the same path a real message arrives on.
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import argparse, functools, http.server, io, json, os, re, socket, sys, threading
from playwright.sync_api import sync_playwright

CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def serve(path):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=path))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}/index.html"

ROOM = """
window.__room = {
  participants: { me:{name:'Madison'}, ann:{name:'Ann'}, bo:{name:'Bo'}, cy:{name:'Cy'} },
  chatMessages: []
};
/* EVERY listener, not the last one. The lobby, the race and the chat all
   subscribe to the same room document, so a stub that kept one callback
   was driving whichever happened to subscribe last - which is how the
   first run of this check reported the chat rendering nothing at all. */
window.__snaps = [];
window.__updates = [];
window.firebase = { apps: [], initializeApp(){ window.firebase.apps.push({}); return {}; },
  firestore(){ return { collection(){ return { doc(__id){ return {
    get(){ return Promise.resolve({exists:true, data:()=>window.__room, metadata:{fromCache:false}}); },
    /* A WRITE LANDS (build 308). This used to drop every set(), which was
       harmless until build 307 started checking that you are still in a
       group chat you have open: the room this stub served never had the
       person who had just created it, so the app (rightly) said "You're
       no longer in that group chat" and every step after it failed. A
       real set() puts the creator in the room; so does this one. */
    set(d){ if(d && d.participants) Object.assign(window.__room.participants, d.participants); return Promise.resolve(); },
    update(d){ window.__updates.push({id: __id, d: d}); return Promise.resolve(); },
    delete(){ return Promise.resolve(); },
    onSnapshot(cb){ window.__snaps.push(cb);
      cb({exists:true, data:()=>window.__room, metadata:{fromCache:false}});
      return function(){}; }
  };}, where(){return this;}, orderBy(){return this;}, limit(){return this;},
     get(){return Promise.resolve({docs:[],forEach(){}});}, onSnapshot(){return function(){};} };}};}
};
window.firebase.firestore.FieldValue = { serverTimestamp(){return Date.now();}, delete(){return null;},
  arrayUnion(v){ return v; } };
window.__push = function(key, name, text){
  window.__room.chatMessages = window.__room.chatMessages.concat([
    {id:key+'-'+Date.now()+'-'+Math.random(), key:key, name:name, text:text, ts:Date.now()}]);
  window.__snaps.forEach(function(cb){
    try{ cb({exists:true, data:()=>window.__room, metadata:{fromCache:false}}); }catch(e){}
  });
};
"""

def run(src_dir, label):
    srv, url = serve(src_dir); fails = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            # 800 TALL, NOT 956 (build 324). The count is asked about a chat
            # that is OFF screen. Build 323's lobby is ~200px shorter, and at
            # 956 the chat list's top 61px sit inside the viewport - enough,
            # while the list is short, for the first messages to be read for
            # real (the host's rule: 80px or half the list), so it counted 1.
            # At 800 the list starts 95px below the fold, which is the
            # situation this check is about.
            ctx = br.new_context(viewport={"width": 440, "height": 800}, is_mobile=True, has_touch=True)
            ctx.add_init_script(ROOM)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(url); pg.wait_for_timeout(2400)
            pg.evaluate("document.getElementById('splashscreen')?.remove()")
            # a lobby, with this device as 'me'
            ok = pg.evaluate("""()=>{
              if(typeof showVirtualRoomLobby !== 'function') return false;
              vroomCode = 'TESTROOM'; vroomMyKey = 'me'; vroomIsHost = true;
              showVirtualRoomLobby(); return true; }""")
            if not ok:
                fails.append("showVirtualRoomLobby is not available")
                return fails
            pg.wait_for_timeout(700)
            # three people speak while the sheet is closed
            for k, n, t in [("ann","Ann","are we starting"),("bo","Bo","one sec"),("cy","Cy","ready")]:
                pg.evaluate("([k,n,t])=>window.__push(k,n,t)", [k,n,t]); pg.wait_for_timeout(260)
            out = pg.evaluate("""()=>{
              const dot=document.querySelector('.vroom-chat-dot');
              /* ---- A COUNT NOBODY CAN SEE IS NOT A COUNT ----
                 This asked `dot.hidden` and nothing else, so it went on
                 passing through the build that deleted the control the
                 dot was drawn inside: the attribute was dutifully off
                 and the box measured 0x0 in a display:none parent. That
                 is the shape of check this file warns about - it read as
                 coverage while covering nothing.
                 What it CANNOT ask is whether the count is in the
                 viewport, and that is not a shortcut: the count only
                 exists while the chat has not been looked at, and on a
                 phone the chat is the last 200px of a 1,400px lobby, so
                 "unread" and "on screen" are mutually exclusive by
                 construction. The banner is what carries it up there,
                 and that is asserted separately. So: a real box, in the
                 chat's own title row, where the panel it belongs to
                 puts it. */
              const dr = dot ? dot.getBoundingClientRect() : null;
              const dotSeen = !!(dr && dr.width > 0 && dr.height > 0
                              && getComputedStyle(dot).visibility !== 'hidden'
                              && dot.closest('.vroom-chat-titlerow'));
              const alert=document.querySelector('.vroom-chat-alert');
              const names=[...document.querySelectorAll('.vroom-chat-msg-name')]
                .map(n=>({t:n.textContent.trim(), c:getComputedStyle(n).color,
                          me:n.classList.contains('is-me')}));
              return {dotHidden:dot?dot.hidden:null, dotText:dot?dot.textContent:null,
                      dotSeen:dotSeen, dotW:dr?Math.round(dr.width):0,
                      alert: alert?alert.textContent:null,
                      alertShown: alert?alert.classList.contains('show'):false,
                      names};}""")
            print(f"  [{label}] {json.dumps(out)[:300]}")
            if out["dotHidden"] is not False: fails.append("the unread badge is not showing")
            if not out["dotSeen"]:
                fails.append("the unread count has no box of its own in the chat's "
                             f"title row (box {out['dotW']}px wide)")
            if out["dotText"] != "3": fails.append(f"the unread badge reads {out['dotText']!r}, not a count of 3")
            if not out["alert"]: fails.append("nothing announced who sent the message")
            # MOVED IN 327z15 round 48: a message reads as the sender over what they said ("Why does one say
            # Alex sent a message and why does one say Alex?") - the sender and the words are what is asked
            elif not ("Cy" in out["alert"] and "ready" in out["alert"]): fails.append(f"the announcement reads {out['alert']!r}")
            if not out["alertShown"]: fails.append("the announcement never animated in")
            others = [n for n in out["names"] if not n["me"]]
            cols = set(n["c"] for n in others)
            if len(others) < 3: fails.append(f"only {len(others)} messages rendered from other people")
            elif len(cols) != len(others):
                fails.append(f"names are not each their own colour: {sorted(cols)}")
            # ---- SCROLLING TO THE CHAT IS READING IT ----
            # The count is computed on a snapshot, so before the
            # observer existed it sat over the messages you were
            # reading until somebody else spoke. Written against that
            # build, where it stays at 3.
            scrolled = pg.evaluate("""()=>{
              const w = document.querySelector('.vroom-chat');
              if(!w) return null;
              /* MOVED IN 326: instant. The app scrolls smoothly, so this
                 was a 900px glide measured 600ms after it began - and 326's
                 lobby is 64px taller, so on a loaded machine the glide had
                 not arrived when the count was read (3 of 3 runs, while the
                 same scroll reads the chat at 600ms unloaded on 325 and
                 326 alike). What is under test is that arriving reads it,
                 not how long the glide takes - the same reason the answer
                 review's scroll check is instant. */
              w.scrollIntoView({block:'center', behavior:'instant'});
              return true; }""")
            pg.wait_for_timeout(600)
            after = pg.evaluate("""()=>{
              const d = document.querySelector('.vroom-chat-dot');
              return {hidden: d ? d.hidden : null, text: d ? d.textContent : null};}""")
            if not scrolled:
                fails.append("there is no chat section in the lobby to scroll to")
            elif after["hidden"] is not True:
                fails.append("the unread count survived scrolling to the chat: %r" % after)

            real = [e for e in errs if not any(k in e.lower() for k in
                    ("firebase","firestore","gstatic","failed to fetch","net::"))]
            if real: fails.append(f"JS error {real[0]}")
            br.close()
    finally:
        srv.shutdown()
    return fails


def run_class(src_dir, label):
    """The chat dock: the button on every screen, the chat lobby behind
    it, and the one place the chat is deliberately absent.

    Written against a build that had none of it, so --against fails on
    every one of these."""
    srv, url = serve(src_dir); fails = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            ctx = br.new_context(viewport={"width": 440, "height": 956}, is_mobile=True, has_touch=True)
            # FIREBASE AVAILABLE SYNCHRONOUSLY, AND A SYNC CODE ALREADY ON
            # THE DEVICE. That pairing is what reaches the recovery path
            # from inside the top-level script, and it is how a `let`
            # declared below its caller takes the whole app down before it
            # can paint - see the note on mirroredCode. In production only
            # `defer` on the Firebase tags prevents it, which is a
            # guarantee held somewhere else entirely.
            ctx.add_init_script(ROOM)
            ctx.add_init_script(
                "try{localStorage.setItem('class26e.freshstart','1');"
                "localStorage.setItem('class26e.synccode','SECR-ETXX');"
                # The introduction card opens two seconds after Home and
                # would land on top of everything below. It has its own
                # section.
                "localStorage.setItem('class26e.intro.seen','9');localStorage.setItem('class26e.unithold.tip','1');localStorage.setItem('class26e.penal55124.seen','1');localStorage.setItem('class26e.penal124256.seen','1');localStorage.setItem('class26e.penal256578.seen','1');}catch(e){}")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(url); pg.wait_for_timeout(2400)
            pg.evaluate("document.getElementById('splashscreen')?.remove()")

            booted = pg.evaluate("""()=>{
              try{ return typeof inVirtualRoom === 'boolean'; }
              catch(e){ return 'THREW: ' + e.message; }}""")
            if booted is not True:
                fails.append("the app did not finish booting with Firebase synchronous: %s" % booted)
                return fails

            seeded = pg.evaluate("""()=>{
              if(typeof showHome !== 'function') return false;
              store.onboardingComplete = true; store.firstName = 'Madison';
              store.tourRev = 99; store.publicId = 'me0000000001';
              vroomCode = null; inVirtualRoom = false;
              /* MOVED IN 326: an existing account meets Nova once, quietly,
                 on the first calm moment on Home - his hello lands as an
                 unread friend chat. That is right, and it raced the dot
                 count in section 4 (read '2' when it beat it). This
                 fixture is an account that has already met him and read
                 his hello, like tourRev for the tours. */
              try{ if(typeof novaBefriend === 'function'){ novaBefriend({ quiet: true });
                const m = chatSeenMap(); m['DM-NOVA'] = Date.now() + 60000; localStorage.setItem(CHAT_SEEN_KEY, JSON.stringify(m)); } }catch(e){}
              showHome(); return true;}""")
            if not seeded:
                fails.append("showHome is not available")
                return fails
            pg.wait_for_timeout(500)

            # 1. a real control, a circle, in the corner it was asked for
            box = pg.evaluate("""()=>{
              const b = document.getElementById('chatdock-btn');
              if(!b) return null;
              const r = b.getBoundingClientRect();
              const cs = getComputedStyle(b);
              return {x:r.x, y:r.y, w:r.width, h:r.height, radius: cs.borderRadius,
                      vw: innerWidth, vh: innerHeight};}""")
            if not box:
                fails.append("there is no chat dock button on Home")
            else:
                if box["w"] < 44 or box["h"] < 44:
                    fails.append("the chat button is %dx%d, under the 44px floor"
                                 % (round(box["w"]), round(box["h"])))
                # A CIRCLE, asked for by name - and round means square as
                # well as radiused, which is the half that quietly breaks.
                if abs(box["w"] - box["h"]) > 1 or "50%" not in (box["radius"] or ""):
                    fails.append("the chat button is not a circle: %s" % box)
                # TOP RIGHT. A quadrant rather than coordinates, which
                # would go stale the first time the inset or gap moved.
                if not (box["x"] > box["vw"] * 0.5 and box["y"] < box["vh"] * 0.2):
                    fails.append("the chat button is not in the top-right corner: %s" % box)

            # 1b. IT HAS TO SURVIVE THE KEYBOARD. iOS pans the visual
            # viewport and leaves the layout one behind, so a fixed
            # control paints above the screen while a field is focused -
            # reported as the chat button not being on the main menu once
            # you start typing. Chromium has no soft keyboard, so the pan
            # itself cannot be reproduced here and a check that focused a
            # field would pass on both builds. What IS checkable is the
            # wiring: the token is 0 when nothing is focused, and driving
            # it moves the button by exactly that much. Drop either half
            # and this goes red.
            pan = pg.evaluate("""()=>{
              const b = document.getElementById('chatdock-btn');
              const root = document.documentElement;
              const rest = Number(getComputedStyle(root).getPropertyValue('--vv-shift').replace('px','')) || 0;
              const before = b.getBoundingClientRect().top;
              root.style.setProperty('--vv-shift', '120px');
              const after = b.getBoundingClientRect().top;
              root.style.setProperty('--vv-shift', '0px');
              return {rest:rest, moved: Math.round(after - before)};}""")
            if pan["rest"] != 0:
                fails.append("--vv-shift is %s with nothing focused, it must be 0"
                             % pan["rest"])
            if abs(pan["moved"] - 120) > 1:
                fails.append("the chat button does not follow the keyboard pan: "
                             "120px of shift moved it %dpx" % pan["moved"])

            # 2. A BANNER STAYS AT THE TOP AND STILL MISSES THE BUTTON.
            #    This used to assert the banner sat BELOW the button, by
            #    listing it in NOTICE_OBSTRUCTIONS - which pushed every
            #    banner ~66px down the screen and was reported as them
            #    sitting too low. The decision changed: a banner belongs
            #    at the top and avoids the corner by being narrower and
            #    shifted, so what is asserted is the property that
            #    matters - they do not overlap - not the mechanism.
            #
            #    BUILT THE WAY THE APP BUILDS ONE. The first version of
            #    this made a bare <div class="daily-alert"> and measured
            #    that, which has none of the centring transform a real
            #    banner carries - so it measured a box that does not
            #    exist anywhere, reported an overlap, and sent me
            #    looking for a bug in the app. buildAppBanner +
            #    placeTopBanner is the real path.
            pg.wait_for_timeout(400)
            off = pg.evaluate('''()=>{
              const b = document.getElementById("chatdock-btn");
              const dock = document.getElementById("chatdock");
              if(!b || !dock || dock.hidden) return {noDock: true};
              const el = buildAppBanner("probe-banner", "friend",
                "Alex wants to be friends", "View", ()=>{}, ()=>{});
              document.body.appendChild(el);
              placeTopBanner(el);
              el.classList.add("show");
              /* at rest: mid-slide it is still 8px up (MOVED IN 327z15) */
              el.style.transition = "none"; el.getBoundingClientRect();
              const r = el.getBoundingClientRect();
              const br = b.getBoundingClientRect();
              const overlap = !(r.right <= br.left || r.left >= br.right ||
                                r.bottom <= br.top || r.top >= br.bottom);
              el.remove();
              return {overlap: overlap, bannerTop: Math.round(r.top),
                      btnBottom: Math.round(br.bottom)};}''')
            if off.get("noDock"):
                fails.append("the chat dock is not on screen on Home")
            else:
                if off["overlap"]:
                    fails.append("a top banner runs under the chat button: %s" % off)
                # AND IT IS STILL AT THE TOP. Clearing the button by being
                # shoved down the screen passes the test above and fails
                # the person trying to read it.
                # MOVED IN 327z15: since 327z5 a banner spans the screen less
                # 1rem each side and clears the button by going UNDER it
                # (settleTopBanner, 8px gap) - "still at the top" is now
                # "directly under the button", not beside it.
                if off["bannerTop"] - off["btnBottom"] > 16:
                    fails.append("a top banner is pushed down the screen, not directly under the chat button: %s" % off)

            # 3. starting a chat makes a room, and the panel binds to it
            started = pg.evaluate("""()=>{
              window.__updates.length = 0;
              document.getElementById('chatdock-btn').click();
              /* Build 240: group chats live on their own tab; the dock
                 opens on Friends. */
              const gt = document.querySelector('.chatdock-tab[data-tab="groups"]');
              if(gt) gt.click();
              const start = [...document.querySelectorAll('.chatdock-act')]
                .find(b => /^Start a group chat$/.test(b.textContent));
              if(!start) return {no: 'no Start a group chat button'};
              start.click();
              /* WAIT FOR THE ROOM, not a fixed 200ms (build 308): the
                 write resolves on the next free task, and on a page still
                 recording its character flip-books in the background that
                 can be later than 200ms. Polled, up to 3s. */
              return new Promise(r => { const t0 = Date.now(); const poll = () => {
                if(!chatRoomCode && Date.now() - t0 < 3000){ setTimeout(poll, 60); return; }
                setTimeout(() => r({
                code: chatRoomCode,
                input: !!document.querySelector('.chatdock-chathost .vroom-chat-input'),
                invite: !!([...document.querySelectorAll('.chatdock-mini')]
                  .find(b => b.textContent === 'Invite')),
                /* NO CODE ANYWHERE ON THE SCREEN. Codes were removed from
                   lobbies and chats alike - "it's all through invites
                   now" - so a room id rendered anywhere is the old flow
                   growing back. Searched as the actual string, which is
                   the only thing that catches it wherever it is put. */
                codeOnScreen: document.body.innerText.indexOf(chatRoomCode) >= 0,
                joinField: !!document.querySelector('.chatdock-joininput')}), 200); }; poll(); });}""")
            if started.get("no"):
                fails.append(started["no"])
            else:
                if not started.get("code"):
                    fails.append("starting a chat did not put this device in a room")
                if started.get("codeOnScreen"):
                    fails.append("the chat is still showing its code on screen")
                if started.get("joinField"):
                    fails.append("there is still a join-by-code field in the chat")
                if not started.get("input"):
                    fails.append("the chat has no message field")
                # ASKED FOR BY NAME - "make sure there's an invite to chat
                # thing in there".
                if not started.get("invite"):
                    fails.append("there is no way to invite anybody to the chat")

            # 4. somebody else speaks: the dot counts it, the preview
            #    fires, and every person is a different colour
            spoke = pg.evaluate("""()=>{
              const code = chatRoomCode;
              const P = {me0000000001:{name:'Madison',joinedAt:1},
                         a2:{name:'Alex',joinedAt:2}, b3:{name:'Bo',joinedAt:3},
                         c4:{name:'Cy',joinedAt:4}};
              const cb = window.__snaps[window.__snaps.length - 1];
              const snap = (msgs) => window.__snaps.forEach(f => {
                try{ f({exists:true, metadata:{fromCache:false},
                        data:()=>({kind:'chat', participants:P, chatMessages:msgs})}); }catch(e){}});
              const t = Date.now();
              snap([]);
              closeChatDock();
              snap([{id:'m1',key:'a2',name:'Alex',text:'hey',ts:t-2},
                    {id:'m2',key:'b3',name:'Bo',text:'you coming',ts:t-1},
                    {id:'m3',key:'c4',name:'Cy',text:'ready',ts:t}]);
              const dot = document.getElementById('chatdock-dot');
              const names = [...document.querySelectorAll('.chatdock-chathost .vroom-chat-msg-name')]
                .map(n => getComputedStyle(n).color);
              const alert = document.querySelector('.vroom-chat-alert');
              return {dotHidden: dot.hidden, dotDisplay: getComputedStyle(dot).display,
                      dotText: dot.textContent, colors: names,
                      preview: alert ? alert.textContent : null};}""")
            if spoke["dotHidden"] is not False or spoke["dotDisplay"] == "none":
                fails.append("the unread dot is not showing: %s" % spoke)
            # ---- THE COUNT IS CHATS, NOT MESSAGES (build 240) ----
            # "Ensure the chat button shows correct amount of
            # chats/notifications." Three messages in one chat is one chat
            # waiting; it read "3" until this build. Re-read rather than
            # deleted, as every decision-encoding check here has been.
            if spoke["dotText"] != "1":
                fails.append("the dot reads %r, not one unread chat" % spoke["dotText"])
            # ASKED FOR BY NAME - "make sure everyone's chat color is
            # different". A hash into eight colours collides; this is the
            # property, not the mechanism.
            if len(set(spoke["colors"])) != len(spoke["colors"]):
                fails.append("two people in the chat share a colour: %s" % spoke["colors"])
            # ASKED FOR BY NAME - "you will get message previews when
            # someone sends a chat even if you don't have the chat open".
            # MOVED IN round 48: the sender over the message, not "<name> sent a message"
            if not spoke["preview"] or not ("Cy" in spoke["preview"] and "ready" in spoke["preview"]):
                fails.append("no message preview when the chat is closed: %r" % spoke["preview"])

            # 5. a Virtual Room does NOT take your DMs away any more
            vr = pg.evaluate("""()=>{
              /* THE RUN FLAG, NOT vroomCode. This used to set vroomCode
                 and call that "in a Virtual Room" - but that variable
                 outlives the room on any exit that is not
                 leaveVirtualRoom(), so the app took it to mean a room
                 was open and sat on Home saying so. inVroomNow() reads
                 inVirtualRoom (a match is running) or the lobby's own
                 markup; this drives the first. The behaviour asserted
                 below has not changed - only the way the state is
                 reached, which is the half that was wrong. */
              inVirtualRoom = true;
              syncChatDock(); chatDockTab = 'groups'; syncChatDock();
              const note = (document.querySelector('.chatdock-note')||{}).textContent || '';
              const r = {note: note, left: chatRoomCode,
                         dockUp: !document.getElementById('chatdock').hidden,
                         chatControls: !!document.querySelector('.chatdock-chathost')};
              inVirtualRoom = false; syncChatDock();
              return r;}""")
            # ---- THIS GATE ENCODED A DECISION, AND THE DECISION CHANGED ----
            # It asserted the opposite of all three: that entering a
            # Virtual Room force-left your chat lobby and removed the
            # chat controls, because the two chats competed for one
            # button and the room's was the one that mattered in a race.
            # They do not compete any anymore - the room's chat is a named
            # section at the foot of its lobby and the dock is DMs - so
            # the old assertions were failing the app for being right.
            # Re-read rather than deleted, because the thing worth
            # holding is still here: the dock survives a room, your DMs
            # survive with it, and something on screen says where the
            # room's own chat went.
            if vr["left"] is None:
                fails.append("a Virtual Room still ends your DM chat")
            if not vr["chatControls"]:
                fails.append("your DMs are not usable inside a Virtual Room")
            if not vr["dockUp"]:
                fails.append("the whole dock went away inside a Virtual Room - notifications go with it")
            if "Virtual Room" not in (vr["note"] or ""):
                fails.append("nothing says where the room's own chat is: %r" % vr["note"])

            # 6. nothing published anywhere carries the sync code
            leak = pg.evaluate("()=>JSON.stringify(window.__updates).indexOf('SECR') >= 0")
            if leak:
                fails.append("THE SYNC CODE WAS PUBLISHED FROM THE CHAT")

            real = [e for e in errs if not any(k in e.lower() for k in
                    ("firebase","firestore","gstatic","failed to fetch","net::"))]
            if real: fails.append("JS error %s" % real[0])
            br.close()
    finally:
        srv.shutdown()
    return fails


def run_intro(src_dir, label):
    """The one-time introduction card: it opens, it says the three things
    it was asked to say, and it never opens twice."""
    srv, url = serve(src_dir); fails = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            ctx = br.new_context(viewport={"width": 440, "height": 956}, is_mobile=True, has_touch=True)
            # NO intro.seen here - this is the one check that wants it.
            ctx.add_init_script(
                "try{localStorage.setItem('class26e.freshstart','1');"
                "localStorage.setItem('class26e.frame.ok','go-live-1');}catch(e){}")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(url); pg.wait_for_timeout(2400)
            pg.evaluate("""()=>{document.getElementById('splashscreen')?.remove();
              fbDb = {collection:()=>({doc:()=>({set:()=>Promise.resolve(),
                       update:()=>Promise.resolve()})})};
              store.onboardingComplete = true; store.firstName = 'Madison';
              store.tourRev = 99; store.publicId = 'me0000000001';
              try{ localStorage.removeItem('class26e.intro.seen'); }catch(e){}
              showHome();}""")
            # IT IS NOT UP YET, and that is half the requirement: "give it
            # a 2 or so second delay after the Home Screen hits".
            pg.wait_for_timeout(900)
            early = pg.evaluate("()=>!!document.getElementById('intro-pop') || !!document.getElementById('nova-intro')")
            if early:
                fails.append("the introduction opened immediately, not after a pause")
            pg.wait_for_timeout(1900)
            # REVISED IN 321: an account from before Nova MEETS him first -
            # his introduction (greeted by username), and What's New after
            # it ("AFTER the nova intro that's when the what's new screen
            # will show up"). Skip on the introduction goes to the recap of
            # what you have; Skip again ends it and What's New follows.
            met = pg.evaluate("""async ()=>{ const wait = ms => new Promise(r => setTimeout(r, ms));
              const el = document.getElementById('nova-intro'); if(!el) return { intro: false };
              /* build 325: an existing account's meeting opens on a signal
                 (.is-signal), and he speaks - by name - once it clears */
              let name = false;
              for(let i = 0; i < 120 && !(name = el.innerText.indexOf('Madison') >= 0); i++) await wait(100);
              /* build 325: no Skip on his introduction ("I need them to see
                 it"); the tools' fast-forward is el.__nova.skip() */
              el.__nova.skip(); await wait(200); el.__nova.skip();
              for(let i = 0; i < 30 && !document.getElementById('intro-pop'); i++) await wait(100);
              return { intro: true, name, news: !!document.getElementById('intro-pop') }; }""")
            if not (met.get("intro") and met.get("name") and met.get("news")):
                fails.append("an account from before Nova did not meet him (greeted by name) before What's New: %s" % met)
            # REVISED IN 320: What's New is narrated by Nova ("still a
            # similar what's new screen but a different look and feel"). He
            # builds the card row by row as he talks; Skip puts every row on
            # it at once, which is what is measured here. The list it must
            # cover is 319's and 320's, in version 7.8, and Nova says it.
            # (build 321: the release is Version 9 - "This is gonna be
            # version 9" - and 319-320's "7.8" is Version 8, not launched)
            pg.evaluate("()=>{ const el = document.getElementById('intro-pop'); if(el && el.__nova) setTimeout(() => el.__nova.skip(), 900); }")
            pg.wait_for_timeout(1500)
            out = pg.evaluate("""()=>{
              const el = document.getElementById('intro-pop');
              if(!el) return null;
              /* MOVED IN 327 (b327m): "The what's new stuff, make it just
                 show on the main menu like how we have done it before" -
                 the card again (#intro-pop > .intro-card), every row at
                 once, the overlay scrolling to its Got it */
              const list = el.querySelector('.intro-card'), go = el.querySelector('.intro-go');
              if(!list || !go || el.__nova) return { rows: 0, wide: false, topReachable: false, bottomReachable: false, says78: false, go: false };
              el.scrollTop = 0;
              const lr = list.getBoundingClientRect();
              const top = lr.top >= -1;
              el.scrollTop = el.scrollHeight;
              const gr = go.getBoundingClientRect();
              el.scrollTop = 0;
              const txt = el.innerText.toLowerCase();
              return {rows: el.querySelectorAll('.intro-row').length,
                      topReachable: top,
                      bottomReachable: gr.bottom <= innerHeight + 1 && gr.top >= 0,
                      wide: lr.width > Math.min(innerWidth * 0.7, 380),
                      /* build 325: "Results grade first, characters celebrate, the
                         ranking up on the road map, a planet that cracks, supernovas
                         mark, the daily question ring. Remove all of those" - and
                         Version 9's own additions in their place.
                         MOVED IN 326 (b326d): "I kinda prefer briefing to be called
                         review" and "Remove the weekly recap and badge case from
                         what's new" - neither word is asked for, and both must be gone
                         MOVED IN 327 (b327k): "The name 'exam' is not it. I prefer quiz" */
                      /* MOVED IN 327z15: Mock (a quiz for one build) is no row of its
                         own - "that's not a thing, all we did was change the name" -
                         and the Nova row no longer lists the room games */
                      /* (384) the card's own words are check-b384-whatsnew10's to hold now (Version 10); here it names a version */
                      says78: /version [0-9]+/.test(txt),
                      go: !!el.querySelector('.intro-go')};}""")
            if not out:
                fails.append("the introduction never opened")
            else:
                if out["rows"] < 3:
                    fails.append("the introduction has %d sections, not three" % out["rows"])
                if not out["wide"]:
                    fails.append("the introduction is tooltip-sized, not a popup")
                if not (out["topReachable"] and out["bottomReachable"]):
                    fails.append("part of the introduction cannot be scrolled to: %s" % out)
                if not out["says78"]:
                    fails.append("the what's new card names no version")
                if not out["go"]:
                    fails.append("there is no way to dismiss the introduction")

            # ONCE, AND ONLY ONCE. A "what's new" card that comes back every
            # launch is the single most irritating thing an update can do.
            # then his tooltips and his goodbye (build 321), clicked through
            again = pg.evaluate("""async ()=>{ const wait = ms => new Promise(r => setTimeout(r, ms));
              document.querySelector('.intro-go').click();
              for(let i = 0; i < 30 && !document.getElementById('tour-tooltip'); i++) await wait(100);
              for(let i = 0; i < 20 && document.getElementById('tour-tooltip'); i++){ document.getElementById('tour-next').click(); await wait(400); }
              for(let i = 0; i < 30 && !document.getElementById('nova-intro'); i++) await wait(100);
              /* MOVED IN 327 (b327m): no goodbye after the tips - it is the end of his talk */
              const bye = document.getElementById('nova-intro'); if(bye){ await wait(700); bye.__nova.skip(); }
              await wait(600);
              return new Promise(r => setTimeout(() => {
                showHome();
                setTimeout(() => r({
                  seen: localStorage.getItem('class26e.intro.seen'),
                  back: !!document.getElementById('intro-pop') || !!document.getElementById('nova-intro')}), 2600);
              }, 400));}""")
            if not again["seen"]:
                fails.append("dismissing the introduction did not record it")
            if again["back"]:
                fails.append("the introduction came back on the next visit to Home")

            real = [e for e in errs if not any(k in e.lower() for k in
                    ("firebase","firestore","gstatic","failed to fetch","net::"))]
            if real: fails.append("JS error %s" % real[0])
            br.close()
    finally:
        srv.shutdown()
    return fails


ap = argparse.ArgumentParser(); ap.add_argument("--against")
a = ap.parse_args()
where = a.against or ROOT
label = os.path.basename(where.rstrip("/")) if a.against else "current"
def run_peek(src_dir, label):
    """THE CHAT PEEKING IN, AND THEN READ (build 324). On a 956px phone -
    Madison's own - build 323's lobby leaves the chat list's top ~60px in
    view. The scroll observer fired once at that sliver (12%) and, the
    list being "intersecting" from then on, never again, while the
    snapshot (which asks the host's 80px-or-half rule) counted the
    newest message unread. Scrolling the chat into view left the badge
    up. Written against ab75270, where it stays at '1'."""
    srv, url = serve(src_dir); fails = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            ctx = br.new_context(viewport={"width": 440, "height": 956}, is_mobile=True, has_touch=True)
            ctx.add_init_script(ROOM)
            pg = ctx.new_page(); pg.goto(url); pg.wait_for_timeout(2400)
            pg.evaluate("document.getElementById('splashscreen')?.remove()")
            pg.evaluate("()=>{ vroomCode='TESTROOM'; vroomMyKey='me'; vroomIsHost=true; showVirtualRoomLobby(); }")
            pg.wait_for_timeout(700)
            # (384 full check) the lobby's layout has moved on since 323 and now fits the chat on a 956px phone, so the peek
            # this was written for is made here: the page scrolled (or the window made shorter) until only the chat's top ~60px
            # is in view - the state build 323 left it in
            peek = pg.evaluate("""()=>{ const w=document.querySelector('.vroom-chat'); if(!w) return null;
              const top = w.getBoundingClientRect().top + scrollY; return { top, h: innerHeight }; }""")
            if peek and peek["top"] + 60 < peek["h"]:
                if peek["top"] + 60 > 480:
                    pg.set_viewport_size({"width": 440, "height": int(peek["top"] + 60)})
                else:
                    pg.set_viewport_size({"width": 440, "height": 480})
                    pg.evaluate("(t)=>window.scrollTo({top: Math.max(0, t + 60 - innerHeight), behavior:'instant'})", peek["top"])
                pg.wait_for_timeout(400)
            for k, n, t in [("ann","Ann","are we starting"),("bo","Bo","one sec"),("cy","Cy","ready"),("di","Di","go")]:
                pg.evaluate("([k,n,t])=>window.__push(k,n,t)", [k,n,t]); pg.wait_for_timeout(260)
            before = pg.evaluate("()=>{ const d=document.querySelector('.vroom-chat-dot'); return d ? {hidden:d.hidden, text:d.textContent} : null; }")
            pg.evaluate("()=>{ const w=document.querySelector('.vroom-chat'); if(w) w.scrollIntoView({block:'center', behavior:'instant'}); }")
            pg.wait_for_timeout(600)
            after = pg.evaluate("()=>{ const d=document.querySelector('.vroom-chat-dot'); return d ? {hidden:d.hidden, text:d.textContent} : null; }")
            print(f"  [{label}] peek: before {before} after {after}")
            if not before or before["hidden"]:
                fails.append("the peek scenario never had an unread count to clear: %r" % before)
            elif not after or after["hidden"] is not True:
                fails.append("with the chat peeking in, scrolling to it left the unread count up: %r" % after)
            br.close()
    finally:
        srv.shutdown()
    return fails


fails = run(where, label) + run_peek(where, label) + run_class(where, label) + run_intro(where, label)
if fails:
    print(f"\n{len(fails)} FAILURE(S) [{label}]")
    for f in fails: print("  *", f)
    sys.exit(1)
print(f"\nALL PASS [{label}] - the lobby chat, the chat dock and the introduction")
