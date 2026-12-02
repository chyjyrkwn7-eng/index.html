#!/usr/bin/env python3
"""Two clips on the Get Started page (384.159), with record-landing.py's capture (780x1690, the page in slow motion on a true 30 fps
clock, the clip's poster its first frame, its last half second dissolving into the first):

  landing/hundofc - FIRE CODE'S HUNDOS: the last answer of a Fire Code drill and its 100% with the Sprinklers, then another drill's
                    last answer and its 100% with the Extinguisher. Madison: "The start up screen. Show the sprinkler and fire
                    extinguisher hundo effect".
  landing/rewards - "and something else showing the rewards too": Home with new things owed - a character and a banner come up on
                    their unlock cards and fly to Profile - then Unlocks, its tracks scrolled through, every tier a tile that says what
                    kind of thing it is.

  python3 tools/record-landing-fx.py [hundofc|rewards ...]

The account is a fixture ("Alex"). Fire Code's run uses the class owner's publicId, as record-landing-ifc.py does, because only that
account is let into the Fire Code class here (it is not shown anywhere on screen). No book is needed: these runs never open the code."""
import importlib.util, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("record_landing", os.path.join(HERE, "record-landing.py"))
rl = importlib.util.module_from_spec(spec); spec.loader.exec_module(rl)
from playwright.sync_api import sync_playwright

OWNER = "xph5b57jbp5a"
RATE = .1
IFC_SEED = dict(rl.SEED, publicId=OWNER, unitPerfects={}, hundoFx="underwater",
                lifetime=dict(rl.SEED["lifetime"], perfectTests=60))
IN_IFC = ("localStorage.setItem('class26e.activeclass','ifc'); localStorage.setItem('class26e.enrolled', JSON.stringify(['ifc']));"
          "localStorage.setItem('class26e.greet.ifc','done');"
          "['freshstart','intro.seen','daily.seen','savecode.asked','savecode.card','getstarted','unithold.tip'].forEach(k=>localStorage.setItem('class26e.ifc.'+k,'1'));"
          "localStorage.setItem('class26e.ifc.drill.v1', %s);" % json.dumps(json.dumps(IFC_SEED)))
SEED_IFC_OUTER = dict(rl.SEED, publicId=OWNER)
# two short questions of one chapter each run (their text and choices fit the screen without a scroll)
PICK = """(n)=>{ const by = {}; QUESTIONS.forEach((q, i) => { const t = (q.topic || '').trim(); (by[t] = by[t] || []).push(i); });
  const len = i => (QUESTIONS[i].q || '').length + (QUESTIONS[i].choices || []).join('').length;
  const units = Object.keys(by).filter(t => by[t].length >= 6);
  const u = units[n % units.length];
  return [u, by[u].slice().sort((a, b) => len(a) - len(b)).slice(2 * n, 2 * n + 2)]; }"""


def hundo_segment(pg, rec, fx, n, ms):
    """a two-question drill: the first answered off the clip, then the clip: the last answer, Next, the 100% and its effect"""
    pg.evaluate("(fx)=>{ store.hundoFx = fx; saveStore(); try{ hfxWarm(fx); }catch(e){} try{ ifxWarmList && ifxWarmList(fx); }catch(e){} }", fx)
    pg.evaluate("()=>showHome()"); pg.wait_for_timeout(700)
    unit, idx = pg.evaluate(PICK, n)
    rl.start_unit_run(pg, unit, idx)
    pg.evaluate("()=>{ const r = correctSlot(order[pos]); document.querySelector('.qpanel .choice[data-index=\"' + r + '\"]').click(); }")
    pg.wait_for_timeout(700)
    pg.evaluate("()=>document.getElementById('nextbtn').click()"); pg.wait_for_timeout(1400)
    rec.start(rate=RATE); rl.wait(pg, 700)
    rl.answer(pg, True, 1100)
    t_next = time.time()
    pg.evaluate("()=>document.getElementById('nextbtn').click()")
    rl.wait(pg, ms)
    frames = rec.stop()
    # when Next was tapped, in the clip's time (the capture's frames are wall time put on the page's clock: x RATE from the first)
    return frames, (t_next - rec.frames[0][0]) * RATE   # rec.frames keeps the raw (wall, epoch s) times


def scene_hundofc(br, port):
    ctx, pg = rl.new_page(br, port, SEED_IFC_OUTER, IN_IFC)
    cls = pg.evaluate("()=>[window.NOVA_CLASS, hundoFxEarned('underwater'), hundoFxEarned('fireworks')]")
    print("  hundofc: class %s, Sprinklers held %s, Extinguisher held %s" % tuple(cls), flush=True)
    if cls[0] != "ifc" or not cls[1] or not cls[2]: raise SystemExit("hundofc: not in Fire Code with both effects held")
    rec = rl.Recorder(pg)
    a, na = hundo_segment(pg, rec, "underwater", 0, int(os.environ.get("SPR_MS", "10400")))
    b, nb = hundo_segment(pg, rec, "fireworks", 1, int(os.environ.get("EXT_MS", "12400")))
    ctx.close()
    # one clip: the second run straight after the first (a cut, as a trailer cuts), each on its own page clock
    t_end = a[-1][0] + 1 / rl.FPS
    b0 = b[0][0]
    off_b = t_end - a[0][0]
    # THE COUNT, QUICKER: the results' reveal and the grade counting up to 100% take ~5 s in the app before the effect begins; in
    # the clip that stretch plays COUNT_X times faster (uniformly - nothing is skipped), so the clip is about the effects
    k, s0, s1 = float(os.environ.get("COUNT_X", "3")), float(os.environ.get("COUNT_FROM", ".5")), float(os.environ.get("COUNT_TO", "5.6"))
    speed = [(na + s0, na + s1, k), (off_b + nb + s0, off_b + nb + s1, k)]
    print("  hundofc: Next at %.1fs and %.1fs; the count plays %gx from +%.1f to +%.1f" % (na, off_b + nb, k, s0, s1), flush=True)
    return a + [(t_end + (t - b0), f) for t, f in b], {"speed": speed}


# the cards Home plays when something new is yours (playUnlockSpotlight, the queue playHomeUnlocks runs): a challenge's character
# and a challenge's banner - each held up, then tapped away, as a person does
REWARD_ITEMS = os.environ.get("REWARD_ITEMS", "char:valkyrie,banner:exam100").split(",")
PLAY_CARD = """([kind, id])=>new Promise(res => { const it = kind === 'char' ? characterUnlockItem(id) : kind === 'banner' ? bannerUnlockItem(id) : hundoFxUnlockItem(id);
  if(!it) return res(false); it.flyToProfile = true; window.__cardDone = false;
  playUnlockSpotlight(it, 1, 1, () => { window.__cardDone = true; }); res(true); })"""


def scene_rewards(br, port):
    ctx, pg = rl.new_page(br, port)
    rec = rl.Recorder(pg)
    pg.evaluate("()=>showHome()"); pg.wait_for_timeout(1200); rl.settle(pg)
    rec.start(rate=.12); rl.wait(pg, 600)
    for spec in REWARD_ITEMS:
        kind, rid = spec.split(":")
        if not pg.evaluate(PLAY_CARD, [kind, rid]): print("  rewards: no card for", spec, flush=True); continue
        rl.wait(pg, int(os.environ.get("CARD_MS", "3600")))
        pg.evaluate("()=>document.querySelector('.rs-spot')?.click()")
        for _ in range(80):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>window.__cardDone && !document.querySelector('.rs-spot')"): break
        rl.wait(pg, 500)
    pg.evaluate("()=>showUnlockTracks()"); rl.wait(pg, 1400)
    # down the tracks in three easy glides, a beat on each stop (page time, eased, as glide_to)
    for k in (.3, .62, 1.0):
        pg.evaluate(GLIDE_Y, [k, 1700]); rl.wait(pg, 1500)
    frames = rec.stop(); ctx.close()
    return frames, {}


GLIDE_Y = """([k, ms])=>new Promise(res => { const se = document.scrollingElement, y0 = se.scrollTop;
  const y1 = Math.round((se.scrollHeight - innerHeight) * k), t0 = performance.now();
  const step = () => { const u = Math.min(1, (performance.now() - t0) / ms), q = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
    se.scrollTop = y0 + (y1 - y0) * q; if(u < 1) requestAnimationFrame(step); else res(true); };
  requestAnimationFrame(step); })"""


SCENES = {"hundofc": scene_hundofc, "rewards": scene_rewards}


def main(argv):
    want = [a for a in argv if not a.startswith("-")] or list(SCENES)
    srv, port = rl.serve()
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=rl.CHROME)
        for name in want:
            frames, opts = SCENES[name](br, port)
            rl.encode(frames, name, **opts)
        br.close()
    srv.shutdown()


if __name__ == "__main__":
    main(sys.argv[1:])
