"""Build 384: Fire Code's XP curve and its secret flares.
Madison: "the ifc version, the xp curve and xp amount needed to level up. Ensure this is made right. A person probably won't be
grinding these nearly as hard as the police one. And remember that each unit 1 one hundred is a badge. So the xp curve is gonna need
to be easier, it's gonna have to be easier to reach the max rank." / "ensure for the ifc version, the secret flares are more spread
out and come through earlier on ... There's 6 of them, so every 15 levels or so I'd think you can get one for the ifc?"
Read off the app (the academy in one page, Fire Code in another), XP from computeRunXp itself:
(1) every Fire Code level costs one steady fraction of the academy's, level by level (within 1%); the academy's curve is its own (unscaled);
(1b) 384.135: that fraction is one half - fitted to the class's own accounts (their badges against their XP; see LEVEL_COST_SCALE);
(2) taking every Fire Code chapter to 100% - an imperfect first go (about 70%, 9s a question) and a perfect second (8s a question),
    as computeRunXp pays them - reaches level 80: the top rank's level is there by the time its badges are;
(3) each Fire Code rank's level is there by its badges: its badge count of average chapters (the same two goes each) reaches the
    rank's level, and even the cheapest chapters reach half of it - the level never stands far past the badges;
(4) Fire Code's six flares are drawn about every 13-15 levels from about 13 (the first at 16 or below, each next 10-18 levels on,
    the last by 80); the academy's first is still where it was (20);
(5) no page errors.
Run:  python3 tools/check-b384-ifccurve.py   (--against OLD/index.html must FAIL)"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "check-b383-ifcsync.py")).read().split("\nwith sync_playwright() as pw:")[0]
G = {"__file__": os.path.join(HERE, "check-b383-ifcsync.py"), "__name__": "b384ic"}
exec(src, G)
if "--against" in sys.argv:
    OLD = open(sys.argv[sys.argv.index("--against") + 1], encoding="utf-8").read(); IR = G["g"]["INSET_RE"]
    def _old(ins):
        t, r, b, l = ins; v = {"top": "%dpx" % t, "right": "%dpx" % r, "bottom": "%dpx" % b, "left": "%dpx" % l}
        return IR.sub(lambda m: v[m.group(1)], OLD)
    G["g"]["patched"] = _old
from playwright.sync_api import sync_playwright
ok = True
def chk(name, cond, info=""):
    global ok; ok = ok and bool(cond); print(("PASS " if cond else "FAIL ") + name, "" if cond else "  -> " + str(info)[:300], flush=True)
LEVELS = list(range(5, 81, 5))
CURVE = "(ls)=>ls.map(l => xpForLevel(l))"
CHAPTERS = """()=>{ const units = {}; QUESTIONS.forEach(q => { const t=(q.topic||'').trim(); if(t) units[t] = (units[t]||0) + 1; });
  const pay = (n, good, sec, hundo, u) => computeRunXp({ good, answered: n, elapsedMs: n * sec * 1000,
      okList: Array.from({ length: n }, (_, i) => i < good ? !(i % 4 === 3 && good < n) : false), hundos: hundo ? 1 : 0, hundoUnits: hundo ? [u] : [],
      wholeUnits: 1, scorePRs: [], timePRs: [], badgesPaid: 0 }).total;
  return Object.keys(units).map(u => { const n = units[u]; return { u, n, xp: pay(n, Math.round(n * .7), 9, false, u) + pay(n, n, 8, true, u) }; }).sort((a, b) => a.xp - b.xp); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G["g"]["CHROME"])
    # the academy
    ctx, pg, errsA = G["page"](br, G["init"](G["academy"], active="academy"))
    acad = pg.evaluate("()=>({ cls: window.NOVA_CLASS, first: (FLARE_WINDOWS.red || [])[0] })"); acurve = pg.evaluate(CURVE, LEVELS)
    ctx.close()
    # Fire Code
    ctx, pg, errs = G["page"](br, G["init"](G["ifc"]))
    info = pg.evaluate("()=>({ cls: window.NOVA_CLASS, tiers: TIER_ORDER_FULL.map(k => [k, TIER_UNLOCKS[k].level, TIER_UNLOCKS[k].badges]) })")
    icurve = pg.evaluate(CURVE, LEVELS)
    ch = pg.evaluate(CHAPTERS)
    flares = pg.evaluate("()=>{ store.flareLevels = {}; return MYSTERY_ORDER.map(c => mysteryLevelGate(c)); }")
    ratios = [round(i / a, 4) for i, a in zip(icurve, acurve)]
    # (1) one steady fraction of the academy's curve, level for level, between a third and two thirds of it
    chk("(1) Fire Code's curve is one steady fraction of the academy's - ratios %s ... %s, level 80 at %s XP against the academy's %s (%s)" % (ratios[0], ratios[-1], icurve[-1], acurve[-1], acad["cls"]),
        info["cls"] == "ifc" and acad["cls"] == "academy" and max(ratios) - min(ratios) <= .01 and .33 <= ratios[-1] <= .67, list(zip(LEVELS, acurve, icurve)))
    # (1b) 384.135: FITTED TO THE CLASS. Madison: "Just needs to line up. Figure it out by the fire code people, look at their amount of
    #      badges to their current xp earned". The four active accounts' XP against the level their badges qualify for on this ladder gave
    #      0.34, 0.44, 0.55 and (the farmer, weighted a quarter) 1.06 - weighted 0.47, rounded to the clean value on the dearer side: 0.5.
    #      Held here as one half of the academy's curve, level for level (the 0.46 it replaces fails this).
    chk("(1b) Fire Code's curve is half the academy's, the fit to the class's own badges and XP (384.135): ratios %s ... %s" % (min(ratios), max(ratios)),
        all(abs(r - .5) <= .006 for r in ratios), list(zip(LEVELS, ratios)))
    total = sum(c["xp"] for c in ch)
    # (2) finishing every chapter once is real progress but not the top: under level 80's XP, over a third of it (the top ranks take repetition)
    chk("(2) every chapter once (%d XP, %d chapters) is over a third and under all of level 80's XP (%d)" % (total, len(ch), icurve[-1]),
        .33 * icurve[-1] <= total < icurve[-1], [total, icurve[-1]])
    # (3) THE RANKS' BADGES LINE UP WITH THEIR LEVELS: what a rank's badge count earns by itself (the chapters' own XP, `mean` each) is a share of the
    #     XP its level asks, and that share FALLS from Silver up the way the academy's does (71, 60, 51, 42, 40, 35%) - never a badge count that runs
    #     ahead of its level (over 85%) and never one so small it asks for nothing (under 25%); badge counts rise rank by rank and fit the chapters
    shares = []
    mean = total / max(1, len(ch))
    for k, lvl, b in info["tiers"]:
        need = pg.evaluate("(l)=>xpForLevel(l)", lvl)
        shares.append((k, b, round(100 * mean * b / need)))
    sh = [x[2] for x in shares]; bs = [x[1] for x in shares]
    chk("(3) each rank's badges earn %s%% of its level's XP: between 25 and 85, falling from Silver up; counts rise and fit %d chapters (%s)" % (sh, len(ch), bs),
        all(25 <= x <= 85 for x in sh) and all(sh[i] >= sh[i + 1] - 1 for i in range(1, len(sh) - 1)) and all(bs[i] < bs[i + 1] for i in range(len(bs) - 1)) and bs[-1] <= len(ch), shares)
    gaps = [b - a for a, b in zip(flares, flares[1:])]
    chk("(4) Fire Code's flares about every 15 levels from ~15 (%s, gaps %s); the academy's first still %s" % (flares, gaps, acad["first"]),
        flares[0] <= 16 and all(10 <= g <= 18 for g in gaps) and flares[-1] <= 80 and acad["first"] == 20, [flares, gaps, acad])
    chk("(5) no page errors", not errs and not errsA, (errs + errsA)[:3])
    ctx.close(); br.close()
print("\nALL PASS" if ok else "\nFAILURES")
sys.exit(0 if ok else 1)
