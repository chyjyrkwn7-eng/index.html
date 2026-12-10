#!/usr/bin/env python3
"""384.165 (radio): THE RADIO COMMUNICATION TEST - ITS OWN 25 QUESTIONS, NEVER A UNIT.

Asked for: "we are making a test named radio communication", "This needs to be its own separate thing. It should be 25
questions." On the academy page (iPhone 17 Pro Max), for an ordinary account:
 (1) the Drill and Exam units screens show the card above the level tabs and the units, with its count read off the page (50: the two days of the review, 384.166);
 (2) it is not a unit: no unit card of that name, the class's unit list (classTopics) does not hold it, and no unit's
     question count includes its questions;
 (3) Start begins an untracked, labelled run of all 25 IN THE ORDER READ IN CLASS (384.166: "Don't shuffle the order of the
     questions"), and a retake of its misses keeps that order;
 (7) 384.166, "Make it available in the review section as well": in Review the card offers its answers and its flashcards,
     the answers list holds all 25 in class order, the deck is all 25 in class order, and no ordinary review takes them in;
 (4) the Fire Code page never shows it;  (5) no page errors;
 (6) the Sgt interview set (384.164) is gone - "remove the Sgt test completely from my account": no card for the owner's
     account on the Fire Code page, and none of its code is left.
Run:  TMPDIR=/tmp python3 tools/check-b384-radio.py [--against REV]     (--against 101437b FAILS (1): no card; --against e9baa38 FAILS (3): shuffled, and (7): no card in Review)
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright
ok = True
def chk(name, cond, info=""):
    global ok
    ok = ok and bool(cond)
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info and not cond else ""), flush=True)
OPEN = "(m)=>{ cfg.mode = m; cfg.units = []; showSetupBuild(); return new Promise(r => setTimeout(r, 400)); }"
READ = """()=>{ const c = document.querySelector('.radio-card'); if(!c) return null;
  const lv = document.querySelector('.setup-levels'), pk = document.querySelector('.picks');
  const before = el => !!el && !!(c.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING);
  const m = c.innerText.match(/(\\d+) questions/);
  return { n: m ? +m[1] : 0, above: before(lv) && before(pk), btnH: c.querySelector('button').getBoundingClientRect().height }; }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")]); G.clear_popups(pg)
    seen = []
    for mode in ("drill", "exam"):
        pg.evaluate(OPEN, mode); seen.append(pg.evaluate(READ))
    chk("(1) the card is on the Drill and Exam units screens, above the units, with 50 questions", all(r and r["above"] and r["n"] == 50 and r["btnH"] >= 44 for r in seen), seen)
    st = pg.evaluate("""()=>{ const names = [...document.querySelectorAll('.picks .pick .pname')].map(e => e.textContent.trim());
      const own = QUESTIONS.filter(q => q && q.standalone);
      const sizes = {}; QUESTIONS.forEach(q => { if(q.topic && inWholeUnit(q)) sizes[q.topic] = 1; });
      return { cards: names.filter(n => /^Radio Communication$/i.test(n)).length, inTopics: classTopics().indexOf('Radio Communication') >= 0,
               counted: !!sizes['Radio Communication'], own: own.length, ownTopic: [...new Set(own.map(q => q.topic))] }; }""")
    chk("(2) not a unit: no card, not in classTopics, in no unit count (%s)" % st, st["own"] == 50 and st["ownTopic"] == ["Radio Communication"]
        and not st["cards"] and not st["inTopics"] and not st["counted"], st)
    pg.evaluate(OPEN, "drill")
    if seen[0]:
        pg.evaluate("()=>document.querySelector('.radio-card button').click()"); pg.wait_for_timeout(900)
    run = pg.evaluate("()=>({ label: runLabel, n: (order||[]).length, track: runTrackable, srcs: (order||[]).map(i => QUESTIONS[i].testNo), all: (order||[]).every(i => QUESTIONS[i] && QUESTIONS[i].standalone), retake: (typeof testOrderOf === 'function') ? testOrderOf((order||[]).slice(0, 8).reverse()).map(i => QUESTIONS[i].testNo) : null })")
    inorder = run["srcs"] == list(range(1, 51))
    chk("(3) Start begins an untracked, labelled run of all 50 in the test's order; a retake keeps it (srcs %s, retake %s)" % (run["srcs"][:6], run["retake"]),
        run["label"] and run["n"] == 50 and run["all"] and run["track"] is False and inorder and run["retake"] == list(range(1, 9)), run)
    pg.evaluate(OPEN, "review")
    rv = pg.evaluate("()=>({ btns: [...document.querySelectorAll('.radio-card button')].map(b => Math.round(b.getBoundingClientRect().height)) })")
    if rv["btns"]:
        pg.evaluate("()=>document.querySelector('.radio-card button').click()"); pg.wait_for_timeout(3000)
    lst = pg.evaluate("""()=>{ const t = (document.querySelector('.screen-answerreview .cal-list') || {}).innerText || '';
        const qs = QUESTIONS.filter(q => q.standalone).sort((a, b) => a.testNo - b.testNo).map(q => q.q.slice(0, 40));
        const pos = qs.map(q => t.indexOf(q)); return { found: pos.filter(p => p >= 0).length, ordered: pos.every((p, i) => i === 0 || p > pos[i-1]) }; }""")
    deck = pg.evaluate("()=>(typeof flashcardDeck === 'function') ? flashcardDeck(['Radio Communication'], 'all', {}).map(i => QUESTIONS[i].testNo) : []")
    leak = pg.evaluate("()=>{ const u = classTopics(); let n = 0; QUESTIONS.forEach((q, i) => { if(q.standalone && (typeof inReviewSet === 'function' ? inReviewSet(i, {}, u) : inChosenVersion(i, {}))) n++; }); return n; }")
    chk("(7) Review: the card has its two buttons (%s), the answers list has all 50 in the test's order (%s), the deck too, and no leak (%d)" % (rv["btns"], lst, leak),
        len(rv["btns"]) == 2 and min(rv["btns"]) >= 44 and lst["found"] == 50 and lst["ordered"] and deck == list(range(1, 51)) and leak == 0, (rv, lst, deck[:6]))
    pf = G.open_dev(br, "promax", inits=[G.seed_init("ifc")]); G.clear_popups(pf)
    pf.evaluate(OPEN, "drill")
    chk("(4) the Fire Code page has no Radio Communication card", not pf.evaluate("()=>!!document.querySelector('.radio-card')"))
    pf.evaluate("()=>{ store.publicId = 'xph5b57jbp5a'; }"); pf.evaluate(OPEN, "drill")
    gone = pf.evaluate("()=>({ card: !!document.querySelector('.sgt-card'), code: typeof buildSgtInterviewCard !== 'undefined' || typeof SGT_SET_HASHES !== 'undefined' })")
    chk("(6) the Sgt interview set is gone (owner's account, Fire Code page)", not gone["card"] and not gone["code"], gone)
    chk("(5) no page errors", not pg.errs and not pf.errs, (pg.errs + pf.errs)[:2])
    br.close()
print("\nALL PASS" if ok else "\nFAILED")
sys.exit(0 if ok else 1)
