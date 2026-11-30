#!/usr/bin/env python3
"""384.156 (mergefollow): A SECOND DEVICE ON A MERGED ACCOUNT'S OLD CODE FOLLOWS THE MERGE TOO.

Found Nov 30: two duplicates folded in and deleted on Nov 8 were back. dessmarie's first device followed the merge note on Nov 9 and
marked it `done`; a second device still on the old code skipped a `done` note, re-created the old account (Nov 10) and played on it
(to Nov 16). Napoleon's old account was re-created by a device (Nov 23) that never followed. Madison: "Dessmarie and dess Marie are the
same person. Fix that. Nap and Napoleon are the same person. Fix that."

On the page, with an in-memory Firestore (every write logged), a device signed in to an old code whose merge note is already done:
 (1) FOLLOWS: a done merge note that carries a base is followed - the device ends on the account it was merged into;
 (2) ONLY THE DIFFERENCE: it adds only what it holds beyond the base (points, right answers, hundos, a question's counts, a day);
 (3) THE BASE IS RAISED: the note it marks done carries a base that is at least what this device brought (no lower anywhere);
 (4) A THIRD DEVICE: following the raised note with the same store as (1)'s adds nothing more;
 (5) STILL STOPS: a done merge note with NO base is not followed (it would add the whole store a second time);
 (6) OFFLINE AT LAUNCH: when the note cannot be read, it is read again a few seconds later and followed;
 (7) no page errors.
Run:  TMPDIR=/dev/shm python3 tools/check-b384-mergefollow.py [--against OLD]      Must FAIL (1) on 384.155.
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glitches", os.path.join(HERE, "check-b384-glitches.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
from playwright.sync_api import sync_playwright

ok = True; fails = 0
def chk(name, cond, info=""):
    global ok, fails
    ok = ok and bool(cond); fails += 0 if cond else 1
    print(("PASS " if cond else "FAIL ") + name + ("  " + str(info)[:400] if info else ""), flush=True)

RUN = r"""async (opt)=>{
  const wait = ms => new Promise(res => setTimeout(res, ms));
  const clone = o => JSON.parse(JSON.stringify(o));
  const OLD = 'QQQQ-2222', TGT = 'RRRR-3333';
  const U = topicsIn(QUESTIONS)[0], K = KEYS[0];
  const base = { lifetime: { points: 1000, correct: 80, answered: 100, perfectTests: 2 }, unitPerfects: { [U]: 2 },
                 studyLog: { '2026-11-01': 60000 }, stats: { [K]: { n: 4, m: 1, r: [111] } }, testHistory: [{ playedAt: 5000 }] };
  const dev = clone(store);
  dev.lifetime = Object.assign({}, dev.lifetime, { points: 1500, correct: 120, answered: 150, perfectTests: 3 });
  dev.unitPerfects = { [U]: 3 }; dev.studyLog = { '2026-11-01': 60000, '2026-11-16': 600000 };
  dev.stats = { [K]: { n: 6, m: 2, r: [111, 222] } };
  dev.testHistory = [{ playedAt: 9000, pct: 100 }, { playedAt: 5000, pct: 100 }];
  const target = clone(store);
  target.firstName = 'Target'; target.publicId = 'tgt000000000';
  target.lifetime = Object.assign({}, target.lifetime, { points: 4000, correct: 300, answered: 400, perfectTests: 7 });
  target.unitPerfects = { [U]: 5 }; target.studyLog = { '2026-11-01': 90000 };
  target.stats = { [K]: { n: 9, m: 3, r: [111, 333] } };
  target.testHistory = [{ playedAt: 7000, pct: 90 }, { playedAt: 5000, pct: 100 }];
  const docs = {};
  docs[TGT] = clone(target);
  docs[OLD + '__merge'] = opt.noBase ? { to: TGT, done: 123 } : { to: TGT, done: 123, base: clone(opt.base || base) };
  const writes = []; let failsLeft = opt.offline ? 2 : 0;
  const ref = (coll, id) => ({ id,
    get: () => { if(failsLeft > 0 && /__merge|__moved/.test(id)){ failsLeft--; return Promise.reject(new Error('unavailable')); }
      return Promise.resolve(docs[id] ? { exists: true, ref: ref(coll, id), metadata: { fromCache: false }, data: () => clone(docs[id]) }
                                       : { exists: false, metadata: { fromCache: false } }); },
    set: (d, o) => { writes.push({ id, d: clone(d) }); docs[id] = (o && o.merge) ? Object.assign(docs[id] || {}, clone(d)) : clone(d); return Promise.resolve(); },
    update: d => Promise.resolve(), delete: () => Promise.resolve(), onSnapshot: () => () => {} });
  fbDb = { collection: name => ({ doc: id => ref(name, id), where: () => ({ get: () => Promise.resolve({ docs: [], forEach(){} }) }), onSnapshot: () => () => {} }) };
  Object.keys(dev).forEach(k => { store[k] = clone(dev[k]); });
  syncCode = OLD; accountMoveChecked = ''; try{ checkAccountMove.retried = false; }catch(e){}
  checkAccountMove(OLD);
  await wait(opt.offline ? 7500 : 800);
  const note = docs[OLD + '__merge'];
  return { code: syncCode === OLD ? 'old' : (syncCode === TGT ? 'target' : 'other'),
           points: store.lifetime.points, correct: store.lifetime.correct, hundos: store.lifetime.perfectTests, unit: store.unitPerfects[U],
           n: store.stats[K] && store.stats[K].n, m: store.stats[K] && store.stats[K].m, study: store.studyLog,
           noteBase: note.base || null, noteDone: note.done, U, K, dev: { points: 1500, correct: 120, hundos: 3, unit: 3, n: 6, m: 2 } }; }"""

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=G.CHROME)
    def run(opt):
        pg = G.open_dev(br, "promax", inits=[G.seed_init("academy")], dsf=1)
        r = pg.evaluate(RUN, opt); errs = list(pg.errs); pg.ctx.close()
        return r, errs
    r1, e1 = run({})
    chk("(1) FOLLOWS: a done merge note with a base takes the device to the account it was merged into (on %s)" % r1["code"], r1["code"] == "target", r1["code"])
    chk("(2) ONLY THE DIFFERENCE: points %s (want 4500), right %s (340), hundos %s (8), unit %s (6), question n/m %s/%s (11/4), days %s" %
        (r1["points"], r1["correct"], r1["hundos"], r1["unit"], r1["n"], r1["m"], r1["study"]),
        r1["points"] == 4500 and r1["correct"] == 340 and r1["hundos"] == 8 and r1["unit"] == 6 and r1["n"] == 11 and r1["m"] == 4
        and r1["study"] == {"2026-11-01": 90000, "2026-11-16": 600000})
    b = r1["noteBase"] or {}
    L = b.get("lifetime") or {}; S = (b.get("stats") or {}).get(r1["K"]) or {}
    raised = (L.get("points", 0) >= 1500 and L.get("correct", 0) >= 120 and L.get("perfectTests", 0) >= 3 and (b.get("unitPerfects") or {}).get(r1["U"], 0) >= 3
              and S.get("n", 0) >= 6 and S.get("m", 0) >= 2 and set([111, 222]) <= set(S.get("r") or [])
              and (b.get("studyLog") or {}).get("2026-11-16", 0) >= 600000
              and set([5000, 9000]) <= set(t.get("playedAt") for t in (b.get("testHistory") or [])))
    chk("(3) THE BASE IS RAISED to what this device brought (points %s, right %s, hundos %s, question %s)" % (L.get("points"), L.get("correct"), L.get("perfectTests"), S),
        raised and bool(r1["noteDone"]), b)
    r4, e4 = run({"base": r1["noteBase"]} if r1["noteBase"] else {"noBase": True})
    chk("(4) A THIRD DEVICE with the same store adds nothing more: points %s (target's 4000), right %s (300), on %s" % (r4["points"], r4["correct"], r4["code"]),
        r4["code"] == "target" and r4["points"] == 4000 and r4["correct"] == 300 and r4["hundos"] == 7, r4)
    r5, e5 = run({"noBase": True})
    chk("(5) STILL STOPS: a done note without a base is not followed (on %s, points %s)" % (r5["code"], r5["points"]), r5["code"] == "old" and r5["points"] == 1500, r5)
    r6, e6 = run({"offline": True})
    chk("(6) OFFLINE AT LAUNCH: the note is read again and followed (on %s, points %s)" % (r6["code"], r6["points"]), r6["code"] == "target" and r6["points"] == 4500, r6)
    errs = e1 + e4 + e5 + e6
    chk("(7) no page errors", not errs, errs[:2])
    br.close()
print("\nALL PASS" if ok else "\n%d FAILED" % fails)
sys.exit(0 if ok else 1)
