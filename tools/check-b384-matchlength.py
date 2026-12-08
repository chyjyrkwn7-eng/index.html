#!/usr/bin/env python3
"""384.163: A Tug of War or Battle match ends THE MOMENT it is decided, and no match runs past ten minutes.

384 r5 asked for the opposite ("those matches can't end really quick ... at least 5 minutes") and this gate held a decided match open for
five minutes. 384.163, Madison after a real match: "the match didn't end the side got pulled ... It's over when it pulls" / "When you are
eliminated/team is eliminated, the match is over, you shouldn't be waiting on others" / "Games matches should only last 5-10 minutes. No
matter the game." Drives the host's own end-of-match test (tugCheckOver / battleCheckOver), with NO test hook:
 (1) a rope pulled clear / a side at 0 HP, ONE MINUTE in: called over, the side ahead the winner;
 (2) a rope short of the line / both sides with health left: not over at 9 minutes; over at 10.5 minutes, the side ahead the winner;
 (3) a side with nobody left still ends it at once;
 (4) the live numbers in a normal run: the ten-minute end, banks of at least 50 (Battle 90).
  python3 tools/check-b384-matchlength.py [--against OLD/index.html]   (FAILS (1) on 384.162: the five-minute floor)"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util
spec = importlib.util.spec_from_file_location("cb", os.path.join(HERE, "check-behaviour.py")); cb = importlib.util.module_from_spec(spec); spec.loader.exec_module(cb)
if "--against" in sys.argv:
    OLD = open(sys.argv[sys.argv.index("--against") + 1], encoding="utf-8").read(); IR = cb.INSET_RE
    cb.patched = lambda ins: IR.sub(lambda m: {"top": "%dpx" % ins[0], "right": "%dpx" % ins[1], "bottom": "%dpx" % ins[2], "left": "%dpx" % ins[3]}[m.group(1)], OLD)
from playwright.sync_api import sync_playwright
ok = True
def chk(name, cond, info=""):
    global ok; ok = ok and bool(cond); print(("PASS " if cond else "FAIL ") + name, "" if cond else "  -> " + str(info)[:300], flush=True)
JS = """([kind, ageMs, gone, decided])=>{
  window.__upd = [];
  window.vroomDb = () => ({collection:()=>({doc:()=>({update:(u)=>{ window.__upd.push(u); return Promise.resolve(); }})})});
  vroomIsHost = true; vroomCode = 'TEST-0001';
  const now = Date.now();
  const here = gone ? {a1:true, a2:true} : {a1:true, a2:true, b1:true, b2:true};
  window.vroomMatchHere = () => here;
  const teams = {a1:'a', a2:'a', b1:'b', b2:'b'};
  let d;
  if(kind === 'tug'){
    d = {startAt: now - ageMs, count: 50, tug:{teams, progress:{}}};
    window.tugRopePos = () => decided ? 12 : 2;   /* pulled clear past any win gap, or a little ahead short of it */
    tugCheckOver(d);
  } else {
    d = {startAt: now - ageMs, participants:{a1:{},a2:{},b1:{},b2:{}}, battle:{count: 50, teams, progress:{}}};
    window.vroomLateFor = () => false;
    window.battleReplay = () => decided ? ({downed:'b', hp:{a:50, b:0}}) : ({downed:null, hp:{a:100, b:80}});
    battleCheckOver(d);
  }
  const u = window.__upd[0] || null;
  return { n: window.__upd.length, winner: u ? (u['tug.winner'] !== undefined ? u['tug.winner'] : u['battle.winner']) : null };
}"""
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=cb.CHROME)
    M = 60_000
    for kind in ("tug", "battle"):
        for age, decided, label, want in ((1 * M, True, "(1) decided, one minute in", 1),
                                          (9 * M, False, "(2) undecided, nine minutes in", 0),
                                          (10.5 * M, False, "(2) undecided, ten and a half minutes in", 1)):
            ctx, pg = cb.booted(br, 440, 956, seed=cb.USED_ACCOUNT, dpr=1)
            r = pg.evaluate(JS, [kind, age, False, decided])
            chk("%s: %s is %s%s" % (kind, label, "not called over" if want == 0 else "called over", ", the side ahead (a) the winner" if want else ""),
                r["n"] == want and (not want or r["winner"] == "a"), r)
            ctx.close()
        ctx, pg = cb.booted(br, 440, 956, seed=cb.USED_ACCOUNT, dpr=1)
        r = pg.evaluate(JS, [kind, M, True, False])
        chk("%s: (3) a side with nobody left still ends it at once" % kind, r["n"] == 1, r)
        ctx.close()
    ctx, pg = cb.booted(br, 440, 956, seed=cb.USED_ACCOUNT, dpr=1)
    r = pg.evaluate("()=>({fast: !!window.__vroomFast, maxMs: typeof vroomMaxMs==='function' ? vroomMaxMs() : 0, minQ: typeof tugMinQ==='function' ? tugMinQ() : 0, bq: typeof BATTLE_MIN_Q==='number' ? BATTLE_MIN_Q : 0})")
    chk("(4) the live numbers in a normal run: a ten-minute end, Tug's bank 50+, Battle's 90+", r["maxMs"] == 10 * M and r["minQ"] >= 50 and r["bq"] >= 90, r)
    ctx.close()
    br.close()
print("ALL PASS" if ok else "FAILURES"); sys.exit(0 if ok else 1)
