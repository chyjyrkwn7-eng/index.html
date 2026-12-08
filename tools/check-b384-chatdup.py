#!/usr/bin/env python3
"""384.163 (chatdup): ONE MESSAGE, ONE BANNER.

Madison: "The chat feature, I was getting duplicate chats, like literally the notification would be two boxes stacked on top each
other for some reason." With the chat dock shut, the chat last open keeps its listener (chatRoomCode, until closeChatRoom), and its
panel announces a new message (announceChatMessage) - and the sender's inbox ping for the same message was previewed too
(previewNewPings -> showChatPreview, .is-ping), parked under the first: two boxes. Two tabs against check-vroom's fake Firestore
(the harness lifted from check-chatroom): Alex joins the group chat and shuts the dock, Madison sends one message:
 (1) Alex gets exactly ONE banner for it; (2) with the dock open on that chat, none; (3) a message in a DIFFERENT chat still gets
 exactly one (its ping). Run: TMPDIR=/tmp python3 tools/check-b384-chatdup.py [--against DIR]   (--against 384.162 FAILS (1))
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import argparse, functools, http.server, json, os, re, socket, sys, threading
from playwright.sync_api import sync_playwright

CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The fake Firestore lives in check-vroom and is lifted rather than
# copied: two of them would drift, and the one that drifts is always
# the copy nobody is looking at.
_VR = open(os.path.join(ROOT, "tools", "check-vroom.py"), encoding="utf-8").read()
FAKE = re.search(r'FAKE_FIRESTORE = """(.*?)"""', _VR, re.S).group(1)

FAILS = []
def check(name, ok, detail=""):
    print("  %-4s %s%s" % ("PASS" if ok else "FAIL", name,
                           ("  -> " + str(detail)) if detail else ""))
    if not ok: FAILS.append(name)

def serve(path):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=path))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/index.html" % port

SEED = json.dumps({"onboardingComplete": True, "tourRev": 99, "rankMapFx244": True, "seenSettingsTour": True,
                   "avatarChar": "ninja", "points": 9000, "leaderboardOptIn": True})

def main(src):
    srv, url = serve(src)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            # ONE CONTEXT, so both tabs share the localStorage the fake
            # Firestore is built on - that sharing IS the network here.
            ctx = br.new_context(viewport={"width": 440, "height": 956})
            ctx.add_init_script(FAKE)
            ctx.add_init_script(
                "try{localStorage.setItem('class26e.frame.ok','go-live-1');"
                "localStorage.setItem('class26e.intro.seen','9');localStorage.setItem('class26e.unithold.tip','1');localStorage.setItem('class26e.penal55124.seen','1');localStorage.setItem('class26e.penal124256.seen','1');localStorage.setItem('class26e.penal256578.seen','1');}catch(e){}")
            errs = []

            def tab(name, pub, late=False):
                pg = ctx.new_page()
                pg.on("pageerror", lambda e: errs.append(name + ": " + str(e)[:140]))
                pg.goto(url); pg.wait_for_timeout(2600)
                pg.evaluate("""(a)=>{
                  document.getElementById('splashscreen')?.remove();
                  __useFake();
                  /* Each tab is its OWN person. publicIdOf() mints one and
                     saves it into the shared localStorage, so without this
                     the second tab boots as the SAME account - the exact
                     trap check-vroom already carries a note about. */
                  store.onboardingComplete = true;
                  store.firstName = a.name;
                  store.publicId = a.pub;
                  store.tourRev = 99;
                  /* A GATE'S FIXTURE CARRIES ITS TOUR FLAGS. Without
                     them the Leaderboard's own tour starts inside the
                     check and its dim refuses every banner - which
                     fails a check that has nothing to do with tours. */
                  ['seenFirstResultsTour','seenModeSelectTour','seenProfileTour',
                   'seenRewardsTour','seenSettingsTour','seenUnitOptionsTour',
                   'seenUnitSelectTour','seenMainMenuTour','seenClassTip'].forEach(k=>store[k]=true);
                  syncCode = 'SYNC-' + a.pub; cloudConfirmedFor = syncCode;  /* read done, as on a real launch (build 296 guard) */
                  try{ localStorage.removeItem('class26e.chatroom'); }catch(e){}
                  chatRoomCode = null; chatMyKey = null;
                  showHome();}""", {"name": name, "pub": pub})
                pg.wait_for_timeout(500)
                return pg

            a = tab("Madison", "aaa0000000001")
            b = tab("Alex", "bbb0000000002")

            print("\n0. the board listener attaches even though the SDK was late")
            # BOTH FIREBASE TAGS CARRY `defer`, so fbDb is guaranteed to
            # be null when the boot code runs - the file says so itself.
            # attachInviteWatcher used to be `if(!fbDb) return;` with
            # nothing trying again, so at launch it hit that return every
            # single time and the watcher only ever appeared if Home was
            # mounted a second time by hand. That is "the invites don't
            # show immediately at all, they randomly show up".
            #
            # This boots a third tab the way a real device boots - no
            # fbDb - and then lets the SDK arrive, with nothing calling
            # showHome() again afterwards.
            c = ctx.new_page()
            c.goto(url); c.wait_for_timeout(2600)
            cold = c.evaluate("""(a)=>{
              document.getElementById('splashscreen')?.remove();
              /* Deliberately NOT __useFake() yet: this is the state
                 every real launch is in. */
              store.onboardingComplete = true;
              store.firstName = a.name; store.publicId = a.pub;
              store.tourRev = 99;
              ['seenFirstResultsTour','seenModeSelectTour','seenProfileTour',
               'seenRewardsTour','seenSettingsTour','seenUnitOptionsTour',
               'seenUnitSelectTour','seenMainMenuTour','seenClassTip'].forEach(k=>store[k]=true);
              syncCode = 'SYNC-' + a.pub; cloudConfirmedFor = syncCode;  /* read done, as on a real launch (build 296 guard) */
              showHome();
              return new Promise(r=>setTimeout(()=>r({
                db: !!fbDb, watching: !!inviteWatchUnsub}), 400));}""",
              {"name": "Cold", "pub": "ccc0000000003"})
            check("it boots with no SDK, like a real launch",
                  cold.get("db") is False, cold)
            check("and the board has not been read yet", cold.get("watching") is False, cold)
            late = c.evaluate("""()=>{
              /* The SDK arriving, the way the real loader announces it. */
              __useFake();
              const pending = fbReadyCallbacks.splice(0);
              pending.forEach(cb => { try{ cb(); }catch(e){} });
              return new Promise(r=>setTimeout(()=>r({
                watching: (leaderboardRows||[]).length > 0,
                rows: (leaderboardRows||[]).length}), 900));}""")
            check("the board is fetched once the SDK arrives",
                  late.get("watching") is True, late)
            c.close()

            # They are friends, both ways, the way the board delivers it.
            for pg, me, them, thename in ((a, "aaa0000000001", "bbb0000000002", "Alex"),
                                          (b, "bbb0000000002", "aaa0000000001", "Madison")):
                pg.evaluate("""(x)=>{
                  store.friendsIn = [x.them]; store.friendsOut = []; store.friendsDeclined = [];
                  leaderboardRows = [
                    { pub:x.me, firstName:'me', facc:[x.them], freq:[], level:1, badges:0, hundos:0 },
                    { pub:x.them, firstName:x.thename, facc:[x.me], freq:[], level:1, badges:0, hundos:0 }
                  ];}""", {"me": me, "them": them, "thename": thename})

            print("\n1. Madison starts a chat from the dock")
            started = a.evaluate("""()=>{
              document.getElementById('chatdock-btn').click();
              /* Build 240: group chats have their own tab. */
              const gt=document.querySelector('.chatdock-tab[data-tab="groups"]');
              if(gt) gt.click();
              const s=[...document.querySelectorAll('.chatdock-act')]
                .find(x=>/^Start a group chat$/.test(x.textContent));
              if(!s) return {no:'no Start a group chat button'};
              s.click();
              return new Promise(r=>setTimeout(()=>r({code:chatRoomCode,
                input:!!document.querySelector('.chatdock-chathost .vroom-chat-input')}),400));}""")
            check("the chat room is created", bool(started.get("code")), started)
            check("and she can type in it", started.get("input") is True, started)

            print("\n2. she invites Alex, and Alex is told")
            # A BACKGROUND TAB DOES NOT RUN CSS TRANSITIONS, so computed
            # opacity stays at the start value however correct the class
            # is - the sheet's visibility can only be measured on a page
            # that is actually being painted.
            a.bring_to_front()
            a.evaluate("""()=>{
              [...document.querySelectorAll('.chatdock-mini')]
                .find(x=>x.textContent==='Invite').click();}""")
            a.wait_for_timeout(400)
            # A CHECK THAT ASKS "IS IT IN THE DOM" CANNOT FAIL ON "YOU
            # CANNOT SEE IT". The sheet is built at opacity:0 and faded
            # in by a class added on the next frame; two of the three
            # sheets never added it, so this one mounted invisible at
            # z-index 340 - present, interactive, and reported as "the
            # invite button doesn't work". Opacity is the only thing
            # that differs between the two builds: hit testing does not
            # care about it, so elementFromPoint passes either way.
            vis = a.evaluate("""()=>{
              const o=document.querySelector('.invite-overlay');
              if(!o) return {no:'no sheet at all'};
              return {op:Number(getComputedStyle(o).opacity),
                      shown:o.classList.contains('invite-overlay-show')};}""")
            check("the invite sheet is actually VISIBLE",
                  not vis.get("no") and (vis.get("op") or 0) > 0.5, vis)
            inv = a.evaluate("""()=>{
              const b=[...document.querySelectorAll('.invite-sheet .friend-act')][0];
              if(!b) return {no:'nobody to invite'};
              b.click();
              return {label:b.textContent, out:JSON.parse(JSON.stringify(store.chatInvitesOut||{}))};}""")
            check("the invite sheet lists a friend", not inv.get("no"), inv)
            # A COOLDOWN, NOT A ONE-SHOT. The button used to stay
            # disabled for the whole life of the chat, so somebody who
            # missed an invite could never be asked again. Thirty
            # seconds, and it re-enables itself.
            cool = a.evaluate("""()=>{
              const b=[...document.querySelectorAll('.invite-sheet .friend-act')][0];
              const held = {label:b.textContent, off:b.disabled};
              /* Rewind the invite past the window rather than waiting
                 30 real seconds, then let the button's own tick run. */
              store.chatInvitesOut[Object.keys(store.chatInvitesOut)[0]].at =
                Date.now() - 31000;
              return new Promise(r=>setTimeout(()=>r(Object.assign(held,
                {after:b.textContent, stillOff:b.disabled})), 1400));}""")
            check("inviting starts a visible countdown",
                  cool["off"] and "s" in cool["label"] and cool["label"] != "Invited",
                  cool)
            check("and after 30s they can be invited again",
                  cool["stillOff"] is False and cool["after"] == "Invite", cool)
            # And it must not survive a screen change: it is on <body>,
            # so nothing else would ever take it off.
            gone = a.evaluate("""()=>{ showProfile(); return new Promise(r=>
              setTimeout(()=>r({left:document.querySelectorAll('.invite-overlay').length}),300));}""")
            check("and it clears itself on navigation", gone.get("left") == 0, gone)
            a.evaluate("()=>{ showHome(); }")
            a.wait_for_timeout(300)
            check("and inviting records it against them",
                  "bbb0000000002" in (inv.get("out") or {}), inv.get("out"))

            # The invite rides Madison's own board row. Hand Alex the row
            # the way a snapshot would.
            code = started["code"]
            b.evaluate("""(x)=>{
              leaderboardRows = [
                { pub:x.me, firstName:'Alex', facc:[x.them], freq:[], level:1, badges:0, hundos:0 },
                { pub:x.them, firstName:'Madison', facc:[x.me], freq:[], level:1, badges:0, hundos:0,
                  cinv: { [x.me]: { code:x.code, at:Date.now() } } }
              ];}""", {"me": "bbb0000000002", "them": "aaa0000000001", "code": code})

            b.bring_to_front()
            print("\n2b. and it reaches him while he is NOT on the main menu")
            # THE BUTTON IS ON EVERY SCREEN, SO WHAT IT COUNTS HAS TO BE
            # TOO. The board snapshot used to announce only while the
            # current screen was "home", and did not look at chat
            # invites at all - so one arriving on the Leaderboard, in
            # Settings or mid-test produced nothing until the next Home
            # mount. Reported exactly that way.
            #
            # Nothing here calls checkChatInvites(). The invite is
            # written into the shared fake the way a real client writes
            # it, and Alex's own board listener is what has to notice -
            # which is the whole point, because that listener is where
            # the bug was.
            away = b.evaluate("""()=>{
              closeChatDock();
              document.getElementById('chat-invite')?.remove();
              chatInviteSeen = 0;
              showRankings();
              return new Promise(r=>setTimeout(()=>r({
                screen: (stage.firstElementChild && stage.firstElementChild.dataset)
                        ? (stage.firstElementChild.dataset.screen || '') : '',
                watching: (leaderboardRows||[]).length > 0}), 700));}""")
            check("he is off the main menu", away.get("screen") != "home", away)
            check("and he has board data to fall back on", away.get("watching") is True, away)

            # A FRESH INVITE, SENT THROUGH THE APP'S OWN BUTTON, while
            # Alex is sitting on the Leaderboard. Nothing here touches
            # his board or calls a check by hand: his MAILBOX listener
            # is the only thing that can produce this banner.
            a.evaluate("""(x)=>{
              store.chatInvitesOut[x.them].at = Date.now() - 60000;
              inviteFriendToChat(x.them);}""", {"them": "bbb0000000002"})
            b.wait_for_timeout(1500)
            fired = b.evaluate("""()=>({
              banner: !!document.getElementById('chat-invite'),
              box: Object.keys(inboxMsgs || {}).length,
              rows: (leaderboardRows||[]).length,
              dot: (document.getElementById('chatdock-dot')||{}).hidden === false,
              count: (document.getElementById('chatdock-dot')||{}).textContent || ''})""")
            check("it lands in his mailbox", fired.get("box", 0) >= 1, fired)
            check("the invite banner fires off the main menu too",
                  fired.get("banner") is True, fired)
            check("and the button carries the count there", fired.get("dot") is True, fired)
            b.evaluate("()=>{ document.getElementById('chat-invite')?.remove(); showHome(); }")
            b.wait_for_timeout(700)

            print("\n2c. and it arrives through his own mailbox, not the board")
            # THE POINT OF THE MAILBOX. An invite addressed to Alex now
            # goes into vrooms/inbox-<his id>, which only his device
            # listens to - instead of into Madison's leaderboard row,
            # which every phone in the class had to watch. This proves
            # delivery with the class-wide board listener DETACHED and
            # leaderboardRows emptied: if anything still depends on the
            # board, nothing arrives.
            mail = b.evaluate("""(x)=>{
              leaderboardRows = [];
              document.getElementById('chat-invite')?.remove();
              chatInviteSeen = 0;
              /* He still knows who his friends are from his own store. */
              store.friendsIn = [x.them];
              return new Promise(r=>setTimeout(()=>r({
                box: Object.keys(inboxMsgs || {}).length,
                invites: incomingChatInvites().length,
                rows: (leaderboardRows||[]).length,
                watching: typeof inviteWatchUnsub !== "undefined" && !!inviteWatchUnsub}), 700));}""",
                {"them": "aaa0000000001"})
            check("no class-wide board listener is held at all",
                  mail.get("watching") is False, mail)
            check("and the board itself is empty", mail.get("rows") == 0, mail)
            check("his mailbox still has the invite in it", mail.get("box", 0) >= 1, mail)
            check("and the app still sees it as an invite",
                  mail.get("invites", 0) >= 1, mail)

            print("\n3. Alex sees it in Notifications and JOINS by tapping it")
            seen = b.evaluate("""()=>{
              document.getElementById('chatdock-btn').click();
              chatDockTab='notifs'; syncChatDock();
              const rows=[...document.querySelectorAll('.chatdock-notif')];
              const join=[...document.querySelectorAll('.chatdock-notif .chatdock-mini')]
                .find(x=>x.textContent==='Join');
              return {rows:rows.length, hasJoin:!!join,
                      joinH: join?Math.round(join.getBoundingClientRect().height):0,
                      text:(rows[0]||{}).textContent||''};}""")
            check("the invite is in his notifications", seen["rows"] >= 1, seen)
            check("with a Join he can actually hit", seen["hasJoin"] and seen["joinH"] >= 44, seen)

            joined = b.evaluate("""()=>{
              [...document.querySelectorAll('.chatdock-notif .chatdock-mini')]
                .find(x=>x.textContent==='Join').click();
              return new Promise(r=>setTimeout(()=>r({
                code: chatRoomCode,
                input: !!document.querySelector('.chatdock-chathost .vroom-chat-input')}), 700));}""")
            check("tapping Join puts him in the room", joined.get("code") == code, joined)
            check("and he can type in it", joined.get("input") is True, joined)


            print("\nDUP. Alex has the chat open but the dock shut; Madison sends one message")
            a.wait_for_timeout(900)
            b.bring_to_front()
            b.evaluate("""()=>{
              closeChatDock();
              window.__alerts = []; window.__maxUp = 0;
              const mo = new MutationObserver(()=>{
                const up = [...document.querySelectorAll('.vroom-chat-alert')];
                up.forEach(el=>{ if(!el.__seen){ el.__seen=1; window.__alerts.push({cls:el.className, who:(el.querySelector('.vroom-chat-alert-who')||{}).textContent, text:(el.querySelector('.vroom-chat-alert-text')||{}).textContent}); }});
                window.__maxUp = Math.max(window.__maxUp, up.length);
              });
              mo.observe(document.body, {childList:true, subtree:false});
            }""")
            a.evaluate("""()=>{
              const i=document.querySelector('.chatdock-chathost .vroom-chat-input');
              i.value='one message only';
              document.querySelector('.chatdock-chathost .vroom-chat-send').click();}""")
            b.wait_for_timeout(1500)
            res = b.evaluate("""()=>({chatRoomCode, open: chatDockOpen, alerts: window.__alerts, maxUp: window.__maxUp,
              rects:[...document.querySelectorAll('.vroom-chat-alert')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom)];})})""")
            print("     ", json.dumps(res))
            check("one message, one banner", len(res["alerts"]) == 1 and res["maxUp"] == 1, res)
            print("\nDUP2. a message in the chat while the dock is open on it: no banner")
            b.evaluate("""()=>{ window.__alerts=[]; window.__maxUp=0; chatDockTab = chatTabFor(chatRoomCode); openChatDock(); }""")
            b.wait_for_timeout(5000)
            b.evaluate("()=>{ window.__alerts=[]; window.__maxUp=0; }")
            a.evaluate("""()=>{
              const i=document.querySelector('.chatdock-chathost .vroom-chat-input');
              i.value='second, dock open';
              document.querySelector('.chatdock-chathost .vroom-chat-send').click();}""")
            b.wait_for_timeout(1500)
            res2 = b.evaluate("""()=>({alerts: window.__alerts, maxUp: window.__maxUp})""")
            print("     ", json.dumps(res2))
            check("no banner for the chat in front of you", len(res2["alerts"]) == 0, res2)
            print("\nDUP3. a different chat's message still pops its ping banner")
            b.evaluate("""()=>{ closeChatDock(); window.__alerts=[]; window.__maxUp=0; }""")
            b.evaluate("""async ()=>{
              const now = Date.now();
              const msgs = Object.assign({}, inboxMsgs || {});
              msgs['ccc0000000003~m'] = { pub:'ccc0000000003', firstName:'Kim', type:'msgping', code:'OTHR-1234', text:'other chat', at: now };
              await inboxDocFor(publicIdOf()).set({ kind:'inbox', msgs });
            }""")
            b.wait_for_timeout(1200)
            res3 = b.evaluate("""()=>({alerts: window.__alerts, maxUp: window.__maxUp})""")
            print("     ", json.dumps(res3))
            check("another chat's ping still shows one banner", len(res3["alerts"]) == 1, res3)

            real = [e for e in errs if not any(k in e.lower() for k in
                    ("firebase", "firestore", "gstatic", "failed to fetch", "net::"))]
            check("no JS errors on either device", not real, real[:2])
            br.close()
    finally:
        srv.shutdown()

ap = argparse.ArgumentParser(); ap.add_argument("--against")
args = ap.parse_args()
main(args.against or ROOT)
print("\n%s  (%d failure(s))" %
      ("ALL PASS" if not FAILS else "FAILED: " + ", ".join(FAILS), len(FAILS)))
sys.exit(1 if FAILS else 0)
