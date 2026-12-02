"""Build 382: Report a bug is just the report, and the bottom of Settings is rows.
Madison: "Ensure to remove the stuff from report a bug so it's not there anymore." and "I really dislike this part
of settings, please get all these buttons and things looking better".
(1) Report a bug carries no diagnostics controls (tab speed / tab timings / Leaderboard speed / drag test): the
    form's only button is the send.
(2) Share this app, Add to Home Screen guide, Check for update, Report a bug, Version history and Advanced settings are
    each a full-width row of its card, 44px+, with a label; on the menu, all but Support's two word rows (Report a bug,
    Version history) with an icon tile; on a page the menu opens (Share & Install) NO tile (384 r8: pages are plain lists). Since Settings became a menu (382), Share this app and Add to Home Screen guide are on the Share &
    Install page; the rest are on the menu.
(3) Every one still does what it did (spied): share, the install walkthrough, the version check, the report screen,
    the release history, Advanced opening (its own page since the colour redesign).
(4) No horizontal overflow, and no row past the screen edge, on iPhone 440x956, Pro Max at 85% 518x1125, SE 375x667,
    iPad 834x1194 and a laptop, in the academy and in Fire Code; (384.105) and on a 320x568 phone, and every Share & Install row's words on
    one line ("Add to Home Screen guide" is the longest; a guard: it passes on 384.95 too, whose words were shorter).
(384.105) The install guide row is found by its key (data-row="install"), not its words.
Run:  python3 tools/check-b382-settings.py   (--against: copy the old index.html over first)"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "shoot-flow.py")).read().rsplit("\nmain()", 1)[0]
g = {"__file__": os.path.join(HERE, "shoot-flow.py"), "__name__": "sf"}; exec(src, g)
from playwright.sync_api import sync_playwright
srv, url = g["serve"]()
OWNER = "xph5b57jbp5a"
import re
BUILD = re.search(r'APP_BUILD\s*=\s*"([^"]+)"', open(os.path.join(HERE, "..", "index.html"), encoding="utf-8").read()).group(1)
INIT = """(()=>{ if(localStorage.getItem('class26e.drill.v1')) return;
 localStorage.setItem('class26e.drill.v1', %s); localStorage.setItem('class26e.synccode','TEST-0382');
 ['class26e.freshstart','class26e.intro.seen','class26e.unithold.tip','class26e.daily.seen','class26e.savecode.asked','class26e.savecode.card','class26e.getstarted'].forEach(k=>localStorage.setItem(k,'1'));
 localStorage.setItem('class26e.frame.ok','go-live-1'); localStorage.setItem('class26e.penal256578.seen','1'); %s })()"""
ok = True
def chk(name, cond, info=""):
    global ok; ok = ok and bool(cond); print(("PASS " if cond else "FAIL ") + name, "" if cond else info)

def seed(cls):
    d = json.loads(g["SEED"].replace("__WEEK__", g["week_key_now"]()))
    d.update(publicId=OWNER if cls == "ifc" else "pubtest0382s", novaMet=99, firstName="Casey")
    extra = ""
    if cls == "ifc":
        extra = ("localStorage.setItem('class26e.activeclass','ifc'); localStorage.setItem('class26e.enrolled', JSON.stringify(['ifc']));"
                 " localStorage.setItem('class26e.ifc.drill.v1', %s);"
                 " ['freshstart','intro.seen','unithold.tip','daily.seen','savecode.asked','getstarted'].forEach(k=>localStorage.setItem('class26e.ifc.'+k,'1'));"
                 " localStorage.setItem('class26e.ifc.frame.ok','go-live-1');" % json.dumps(json.dumps(dict(d, publicId="ifcpub0382s"))))
    return INIT % (json.dumps(json.dumps(d)), extra)

def page(br, w, h, ins, installed, cls="academy"):
    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
    if installed: ctx.add_init_script(g["STANDALONE"])
    ctx.add_init_script(g["FAKE_FIREBASE"].replace("__ROWS__", g["rows_json"]()))
    pg = ctx.new_page(); body = g["patched"](ins)
    pg.route("**/index.html", lambda route, request, b=body: route.fulfill(status=200, headers={"content-type": "text/html; charset=utf-8"}, body=b))
    pg.route("**/version.json*", lambda route, request: route.fulfill(status=200, headers={"content-type": "application/json"},
             body=json.dumps({"build": BUILD, "force": True})))
    pg.add_init_script(seed(cls))
    pg.goto(url); pg.wait_for_timeout(3200); pg.evaluate("document.getElementById('splashscreen')?.remove()")
    pg.evaluate("()=>{ try{ homeUnlocksOwed=()=>false; }catch(e){} }")
    return ctx, pg

# (384.106) "Check for update" is "Software Update" now, a row that opens its own page (check-b384-swupdate)
LABELS = ["Share this app", "Add to Home Screen guide", "Software Update", "Report a bug", "Version history", "Advanced settings"]
# (384.105) rows found by their key (data-row) rather than their words; the rest by the words they start with
KEYS = {"Add to Home Screen guide": "install"}
WHERE = {"Share this app": "share", "Add to Home Screen guide": "share", "Software Update": "", "Report a bug": "",
         "Version history": "", "Advanced settings": ""}
WORDS = ("Report a bug", "Version history")   # Support's word rows: no icon by design
def open_for(pg, label):
    pg.evaluate("(k)=>{ k ? showAppearance({ page: k }) : showAppearance(); }", WHERE[label]); pg.wait_for_timeout(900)
def rows_ok(sh, t):
    v = sh.get(t)
    # and on the screen it belongs to: its category page, or the menu (382)
    # MOVED IN 384 r8 (docs/notes-archive.md, "Settings pages lose their tiles"; "when you click a section and open it, there are icons
    # within them? But there shouldn't be"): only the top-level menu has icon tiles. A page it opens (Share & Install here) is a plain
    # list - words, no tile - so its rows are held to have NO icon, and the menu's rows to have one (bar Support's word rows).
    if not v: return False
    icon_ok = (not v["icon"]) if WHERE[t] else (v["icon"] or t in WORDS)
    return v["h"] >= 44 and v["full"] and v["label"] and bool(icon_ok) and v["onPage"] == bool(WHERE[t])
SHAPE = """(labels)=>{ const out={}, KEYS=%s;
  const all=[...document.querySelectorAll('#stage .screen-settings button, #stage .screen-settings-sub button')].filter(b=>b.offsetParent);
  for(const t of labels){
    const b=all.find(x=>KEYS[t] ? x.dataset.row===KEYS[t] : (x.textContent||'').trim().startsWith(t));
    if(!b){ out[t]=null; continue; }
    const r=b.getBoundingClientRect(), p=b.parentElement.getBoundingClientRect();
    const icon=b.querySelector('svg'); const ir=icon?icon.getBoundingClientRect():null;
    const col=b.closest('.screen-settings, .screen-settings-sub').getBoundingClientRect();
    out[t]={ h:Math.round(r.height), full: r.width >= p.width - 2 && p.width >= col.width*0.85,
      icon: !!ir && ir.width>=12 && ir.right <= r.left + r.width*0.25, label: (b.textContent||'').trim().length>0,
      onPage: !!b.closest('.screen-settings-page') };
  }
  return out; }""" % json.dumps(KEYS)
GEOM = """()=>{ const de=document.documentElement;
  const rows=[...document.querySelectorAll('#stage .screen-settings button, #stage .screen-settings-sub button')].filter(b=>b.offsetParent).map(b=>b.getBoundingClientRect());
  return { hscroll: de.scrollWidth - innerWidth, past: rows.filter(r=>r.right > innerWidth + 1 || r.left < -1).length }; }"""
# (384.105) how many lines each Share & Install row's words take (the line boxes of its label's text)
LINES = """()=>[...document.querySelectorAll('#stage .settings-page-share .settings-row')].filter(b=>b.offsetParent).map(b=>{
  const l=b.querySelector('.settings-row-label, .settings-row-words') || b; const r=document.createRange(); r.selectNodeContents(l);
  return [b.dataset.row || (l.textContent||'').trim().slice(0, 30), new Set([...r.getClientRects()].filter(x=>x.width>0).map(x=>Math.round(x.top))).size]; })"""

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=g["CHROME"])
    # (1) Report a bug is just the report
    ctx, pg = page(br, 440, 956, (62, 0, 34, 0), True)
    pg.evaluate("()=>showBugReport()"); pg.wait_for_timeout(700)
    rb = pg.evaluate("""()=>{ const f=document.querySelector('.screen-bugreport'); if(!f) return null;
      const b=[...f.querySelectorAll('button')].filter(x=>!x.closest('.back-link') && !x.classList.contains('back-link')).map(x=>x.textContent.trim());
      return { buttons:b, box: !!f.querySelector('textarea') }; }""")
    diag = [b for b in (rb or {}).get("buttons", []) if any(w in b.lower() for w in ("speed", "timing", "drag", "test"))]
    chk("Report a bug has no diagnostics controls (%s)" % (rb,), rb and not diag, rb)
    chk("its form is the text field and one send button", rb and rb["box"] and len(rb["buttons"]) == 1, rb)

    # (2) rows
    for t in LABELS:
        open_for(pg, t)
        sh = pg.evaluate(SHAPE, [t])
        chk("%s is a full-width row, 44px+, with a label%s (%s)" % (t, " and no tile (a page is a plain list, 384 r8)" if WHERE[t] else ("" if t in WORDS else " and an icon"), sh.get(t)), rows_ok(sh, t), sh.get(t))

    # (3) every action still does what it did
    def fresh(spies, label=""):
        pg.evaluate("(a)=>{ window.__hit=[]; (new Function(a[0]))(); a[1] ? showAppearance({ page: a[1] }) : showAppearance(); }", [spies, WHERE.get(label, "")]); pg.wait_for_timeout(900)
    def tap(label):
        pg.evaluate("(a)=>{ const [t, k]=a; const b=[...document.querySelectorAll('#stage .screen-settings button, #stage .screen-settings-sub button')].find(x=>x.offsetParent&&(k ? x.dataset.row===k : (x.textContent||'').trim().startsWith(t))); b && b.click(); }", [label, KEYS.get(label)])
    fresh("""window.__realShare = window.__realShare || navigator.share;
      Object.defineProperty(navigator, 'share', { configurable:true, value: d => { __hit.push('share:' + (d && d.url ? 'url' : '')); return Promise.resolve(); } });""", "Share this app")
    tap("Share this app"); pg.wait_for_timeout(1200)
    chk("Share this app opens the share sheet with the link", "share:url" in pg.evaluate("__hit"), pg.evaluate("__hit"))
    fresh("window.__realInstall = window.__realInstall || handleInstallTap; window.handleInstallTap = () => __hit.push('install');", "Add to Home Screen guide")
    tap("Add to Home Screen guide"); pg.wait_for_timeout(400)
    chk("Add to Home Screen guide runs the install walkthrough", "install" in pg.evaluate("__hit"), pg.evaluate("__hit"))
    pg.evaluate("()=>{ window.handleInstallTap = window.__realInstall; }")
    fresh("""window.__realFetch = window.__realFetch || window.fetch; window.fetch = function(u){ __hit.push('fetch:' + String(u)); return window.__realFetch.apply(this, arguments); };""")
    # (384.106, changed on purpose) the row opens Software Update; the page asks for version.json and says the result there
    tap("Software Update"); pg.wait_for_timeout(1500)
    up = pg.evaluate("()=>({ hit: __hit, page: !!document.querySelector('#stage .screen-settings-sub [role=status]'), status: (document.querySelector('#stage .screen-settings-sub [role=status]') || {}).innerText || '', buttons: document.querySelectorAll('#stage .screen-settings-sub [role=status] button').length })")
    chk("Software Update opens its page, which asks for version.json and says the result (the build running, no button) (%s)" % (up,),
        up["page"] and any(h.startswith("fetch:version.json") for h in up["hit"]) and BUILD in up["status"] and up["buttons"] == 0, up)
    pg.evaluate("()=>{ window.fetch = window.__realFetch; }")
    fresh("window.__realBug = window.__realBug || showBugReport; window.showBugReport = () => __hit.push('bug');")
    tap("Report a bug"); pg.wait_for_timeout(400)
    chk("Report a bug opens the report screen", "bug" in pg.evaluate("__hit"), pg.evaluate("__hit"))
    pg.evaluate("()=>{ window.showBugReport = window.__realBug; }")
    fresh("window.__realRel = window.__realRel || showReleaseHistory; window.showReleaseHistory = f => __hit.push('rel:' + f);")
    tap("Version history"); pg.wait_for_timeout(400)
    chk("Version history opens the release history from Settings", "rel:settings" in pg.evaluate("__hit"), pg.evaluate("__hit"))
    pg.evaluate("()=>{ window.showReleaseHistory = window.__realRel; }")
    fresh("")
    tap("Advanced settings"); pg.wait_for_timeout(1200)
    # since the colour redesign (382) Advanced is a page of its own (check-b382-credits covers it in full)
    adv = pg.evaluate("""()=>{ const p=document.querySelector('#stage .screen-advsettings');
      return { page: !!p, reset: !!p && !!document.getElementById('resetbtn') && document.getElementById('resetbtn').getBoundingClientRect().height > 0 }; }""")
    chk("Advanced settings opens its page, Reset on it (%s)" % (adv,), adv["page"] and adv["reset"], adv)
    ctx.close()

    # (4) no overflow anywhere
    for label, (w, h, ins, inst), cls in (("iPhone 440", (440, 956, (62, 0, 34, 0), True), "academy"),
                                          ("iPhone 440, Fire Code", (440, 956, (62, 0, 34, 0), True), "ifc"),
                                          ("Pro Max at 85%", (518, 1125, (73, 0, 40, 0), True), "academy"),
                                          ("SE 375", (375, 667, (20, 0, 0, 0), False), "academy"),
                                          ("SE 375, Fire Code", (375, 667, (20, 0, 0, 0), False), "ifc"),
                                          ("SE 1st gen 320", (320, 568, (20, 0, 0, 0), False), "academy"),   # (384.105)
                                          ("iPad 834", (834, 1194, (24, 0, 20, 0), True), "academy"),
                                          ("laptop", (1512, 852, (0, 0, 0, 0), False), "academy")):
        ctx, pg = page(br, w, h, ins, inst, cls)
        geos, shs, lines = {}, {}, None
        for key in ("", "share"):
            pg.evaluate("(k)=>{ k ? showAppearance({ page: k }) : showAppearance(); }", key); pg.wait_for_timeout(1100)
            geos[key or "menu"] = pg.evaluate(GEOM)
            shs.update({k: v for k, v in pg.evaluate(SHAPE, LABELS).items() if v})
            if key == "share": lines = pg.evaluate(LINES)
        cl = pg.evaluate("window.NOVA_CLASS")
        all_rows = all(rows_ok(shs, t) for t in LABELS)
        chk("%s (%s): no sideways scroll, nothing past the edge, every action a row, tiles on the menu only (%s)" % (label, cl, geos),
            all(g_["hscroll"] <= 0 and g_["past"] == 0 for g_ in geos.values()) and all_rows and cl == cls, {"geo": geos, "rows": shs})
        # (384.105) a guard for the longer words of the install guide row: every Share & Install row on one line
        chk("%s (%s): every Share & Install row's words on one line (%s)" % (label, cl, lines),
            bool(lines) and len(lines) >= 2 and all(n == 1 for _, n in lines), lines)
        ctx.close()
    br.close()
print("ALL PASS" if ok else "FAILURES")
sys.exit(0 if ok else 1)
