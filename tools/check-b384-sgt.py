#!/usr/bin/env python3
"""384.164 (sgt): THE SGT INTERVIEW SET - ON THE OWNER'S FIRE CODE ACCOUNT ONLY, AT THE TOP OF THE UNITS SCREEN.

Asked for: "a test called Sgt interview ONLY for me THE USER MADDOG", "combine all the chapters stuff into this one unit",
"No badge or anything or hundo stuff", "Put a disclaimer on there", "put it at the top". On the Fire Code page (iPhone 17 Pro Max):
 (1) the owner's account (by publicId) sees the card on the Drill units screen, above the level tabs and the unit list, with a
     disclaimer and a question count read off the page that matches the set;
 (2) the set is 150-450 questions (one day of study), every Chapter 1 operational permit question is in (2c), with no Chapter 2 definitions (2b) and no fines (2b); drawn from at least eight chapters, includes Finder questions and none from the
     material-specific hazmat chapters (51-67), and has no occupant-load calculation;
 (3) Start begins a labelled run of every question in the set (shuffled), which is not trackable (no XP / hundo / badge);
 (4) any other account sees no card, in Drill or Exam; the Academy page never shows it;  (5) no page errors.
Run:  TMPDIR=/tmp python3 tools/check-b384-sgt.py [--against REV]     (--against bd4b6bd FAILS (1): no card)
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright
OWNER = "xph5b57jbp5a"
ok = True
def chk(name, cond, info=""):
    global ok
    ok = ok and bool(cond)
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info and not cond else ""), flush=True)
OPEN = """(a)=>{ store.publicId = a.id; cfg.mode = a.mode; cfg.units = []; showSetupBuild(); return new Promise(r => setTimeout(r, 400)); }"""
READ = """()=>{ const c = document.querySelector('.sgt-card'); if(!c) return null;
  const lv = document.querySelector('.setup-levels'), pk = document.querySelector('.picks');
  const before = el => !!el && !!(c.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING);
  const btn = c.querySelector('button'); const br = btn.getBoundingClientRect();
  return { text: c.innerText, above: before(lv) && before(pk), btnH: br.height, btnW: br.width,
           set: (typeof sgtInterviewIndexes === 'function') ? sgtInterviewIndexes().map(i => ({ t: QUESTIONS[i].topic, q: QUESTIONS[i].q })) : [] }; }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    pg = G.open_dev(br, "promax", inits=[G.seed_init("ifc")]); G.clear_popups(pg)
    cls = pg.evaluate("()=>window.NOVA_CLASS || ''")
    pg.evaluate(OPEN, {"id": OWNER, "mode": "drill"})
    r = pg.evaluate(READ)
    chk("(1) owner sees the card above the level tabs and the units, with a disclaimer and the set's count (class %s)" % cls,
        r and r["above"] and re.search(r"disclaimer", r["text"], re.I) and str(len(r["set"])) in r["text"] and r["btnH"] >= 44, r)
    s = (r or {}).get("set", [])
    chaps = {re.match(r"(Chapter \d+|Appendix \w|Chapter and Section Finder)", x["t"] or "").group(1) for x in s if re.match(r"(Chapter \d+|Appendix \w|Chapter and Section Finder)", x["t"] or "")}
    niche = [x["t"] for x in s if re.match(r"Chapter (5[1-5]|5[89]|6[02-9]):", x["t"] or "")]
    calc = [x["q"] for x in s if re.search(r"per occupant|how many occupants|occupant load factor", x["q"], re.I)]
    defs = [x["q"] for x in s if (x["t"] or "").startswith("Chapter 2:")]
    fines = [x["q"] for x in s if re.search(r"\bfine (of|range|plus|for)\b|punishable by a fine", x["q"], re.I)]
    allop = pg.evaluate("()=>QUESTIONS.map((q,i)=>i).filter(i => /^Chapter 1:/.test(QUESTIONS[i].topic || '') && /operational permit/i.test(QUESTIONS[i].q)).length")
    inop = [x for x in s if (x["t"] or "").startswith("Chapter 1:") and re.search(r"operational permit", x["q"], re.I)]
    chk("(2c) every Chapter 1 operational permit question is in (%d of %d)" % (len(inop), allop), allop > 0 and len(inop) == allop)
    chk("(2b) no definitions (%d) and no fines (%d)" % (len(defs), len(fines)), not defs and not fines, (defs[:2], fines[:2]))
    chk("(2) %d questions from %d chapters, Finder in, no hazmat-material chapters, no occupant-load maths" % (len(s), len(chaps)),
        150 <= len(s) <= 450 and len(chaps) >= 8 and "Chapter and Section Finder" in chaps and not niche and not calc, (niche[:3], calc[:3]))
    if r:
        pg.evaluate("()=>document.querySelector('.sgt-card button').click()"); pg.wait_for_timeout(900)
    run = pg.evaluate("()=>({ label: typeof runLabel !== 'undefined' ? runLabel : null, n: (typeof order !== 'undefined' && order) ? order.length : 0, track: typeof runTrackable !== 'undefined' ? runTrackable : null, first: (order||[]).slice(0,20).join(',') })")
    srt = sorted(pg.evaluate("()=>(typeof sgtInterviewIndexes === 'function') ? sgtInterviewIndexes() : []"))
    chk("(3) Start begins an untracked, labelled run of the whole set, shuffled", run["label"] and run["n"] == len(s) > 0 and run["track"] is False
        and run["first"] != ",".join(map(str, srt[:20])), run)
    pg.evaluate("()=>{ try{ quitRun && quitRun(); }catch(e){} }")
    seen = []
    for mode in ("drill", "exam"):
        pg.evaluate(OPEN, {"id": "someoneelse01", "mode": mode}); seen.append(pg.evaluate("()=>!!document.querySelector('.sgt-card')"))
    pa = G.open_dev(br, "promax", inits=[G.seed_init("academy")]); G.clear_popups(pa)
    pa.evaluate(OPEN, {"id": OWNER, "mode": "drill"}); seen.append(pa.evaluate("()=>!!document.querySelector('.sgt-card')"))
    chk("(4) no card for another account (drill, exam) or on the Academy page", not any(seen), seen)
    chk("(5) no page errors", not pg.errs and not pa.errs, (pg.errs + pa.errs)[:2])
    br.close()
print("\nALL PASS" if ok else "\nFAILED")
sys.exit(0 if ok else 1)
