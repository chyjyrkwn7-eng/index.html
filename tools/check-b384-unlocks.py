"""Build 384.120: "Unlocks people notice" - the unlock tracks, the new rims, rarity, and the Leaderboard row's banner and rim.

Asserted by SHAPE and by numbers read off the page (never label strings), in both classes:
 (A) the model: five tracks per class, tiers in order, each existing tier is an item that already exists and is held exactly
     when the app's own check says so (isLockedCharacter / bannerEarned / hundoFxEarned); the new rims need their own count
     AND every earlier tier; a gold rim every tier; Mastery every gold rim; nothing is stored (a second read is the same);
     the published code round-trips (unlockTrackCode / parseUnlockTrackCode);
 (B) PROGRESS SAFETY: for real-shaped accounts (fixtures built from the shape of the live accounts - counters only, made-up
     everything else), every character, banner, theme and hundo effect held on the build this replaces (--baseline, default
     origin/main) is still held on this one, in both classes; Astral's count never needs more than before;
 (C) the Tracks screen: five track cards, each tier a row (>= 44px tall) in order, the held count and the next step match the
     model; Customize opens with a Next up card of at most three, each with a bar whose fill matches have / need;
 (D) rarity: counted from the board rows already held (active in 30 days, publishing `ut`), the share and its band read off the
     card match a count done here; a row older than 30 days or without `ut` is not counted; Fire Code under 20 rows: counts only;
 (E) the row: `ut` and `rim` ride in the row write that already happens (no extra write over a 20-question drill compared with
     the baseline, none per answer), no sync code in any row; the Leaderboard row shows the worn banner along the edge as one
     still picture (no live banner scene in a row), and a rim on the character's plate only when the row's code holds it;
 (F) wearing a rim: only a held rim can be worn; store.rim survives a reload (applyLoadedData default "" for an old copy).
 FOLLOW-UP (Madison's answers to the 384.120 report):
 (G) Fire Code's top hundo effect (id ufo) is no longer called Hazmat anywhere a person reads it - its name, its Tracks row, its
     Customize tile, its unlock card, What's New, the sound descriptions, and every non-comment string in the source - while the
     Marksman character is still the Hazmat (its row says so, and that is the only Hazmat on the Tracks screen);
 (H) the Virtual Room's top tier is a banner (vrtop10): held at 10 first places and not at 9, the tier with it, its row opens its
     banner card; the ultimate (Astral / Zenith) counts it - that banner alone moves the ultimate's count by one - and the
     ultimate's card shows the numbers; the banner is layered, moves only by transform / opacity and has no svg filter; it has
     its tile in Customize. (B) also asserts the ultimate's count grew by exactly that one banner and nobody who held the
     ultimate on the baseline loses it.
 384.132 (unlocks3):
 384.133 (J): Supernova's rewards (its character, banner and theme) count towards the ultimate in both classes (the academy's Astral
     waits for units); the need does not depend on the rank's badge rule; 25 badges stays.
 (I) the worn rim is drawn on every plate through one helper: Profile's hero (yours, only while held), the person card (yours from
     this device; a classmate's only when their row's own `ut` holds it, the same as their Leaderboard row), centred round the
     plate, Mastery's ring turning by transform only and still (and shown) under Reduce motion, Mastery's gold name on the card;
     YOUR OWN Leaderboard row follows a wear / take-off at once with no write in between (the published copy still says the old
     rim); the wear schedules the account push and that one push writes the row with the new rim (`rim` is not lazy; `ut` is);
     every rim card's sentences in four states: no empty or backwards tier range, the tiers named are the ones before the rim,
     the ones still to go are named, and a locked rim never shows a full bar or a count that reads done.

 384.156 (changed on purpose: Madison, "You shouldn't be able to have unlocked number 4 in the tier if you still need 3" /
     "if that means we need to change what the challenges are then do that"): TEN tracks, each ONE counter with rising goals, so a
     tier is held only with every tier before it. (A) now also asserts IN ORDER on every fixture and on 400 random accounts (each
     lead read through its own check: never a later tier held with an earlier one not), and that each track's goals rise; the
     code is "2-" (a pair a track, then "-" and four for the Feats); (B) the ultimate grows by exactly the five new banners.

  python3 tools/check-b384-unlocks.py [--against OLD/index.html] [--baseline OLD/index.html] [--only A,B] [--real DUMP.json]
--against must FAIL (none of this exists there). --real points at a local, uncommitted read of the live accounts (never in the
repo) to run (B) on every real account as well; without it (B) runs on the real-shaped fixtures here."""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
src = open(os.path.join(HERE, "shoot-flow.py")).read().rsplit("\nmain()", 1)[0]
g = {"__file__": os.path.join(HERE, "shoot-flow.py"), "__name__": "sf"}; exec(src, g)

ARGS = sys.argv[1:]
def arg(name):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else None
AGAINST = arg("--against")
ONLY = set((arg("--only") or "").split(",")) - {""}
def wanted(n): return not ONLY or str(n) in ONLY

_f = open(os.path.join(HERE, "check-b384-friends.py"), encoding="utf-8").read()
_i = _f.index('FAKE = r"""') + len('FAKE = r"""'); _j = _f.index('"""', _i)
FAKE = _f[_i:_j]
_wset = "set(c, id, v, o){ C[c] = C[c] || {};"
assert FAKE.count(_wset) == 1
FAKE = FAKE.replace(_wset, "set(c, id, v, o){ (window.__payloads = window.__payloads || []).push(c + '/' + id + ' ' + JSON.stringify(v)); C[c] = C[c] || {};")

def make_patched(text):
    def _p(ins, _o=text):
        v = {"top": f"{ins[0]}px", "right": f"{ins[1]}px", "bottom": f"{ins[2]}px", "left": f"{ins[3]}px"}
        return g["INSET_RE"].sub(lambda m: v[m.group(1)], _o)
    return _p

OWNER = "unowner00001"; CODE = "UNTE-0001"; MYCODE = "UNO-384"
now_ms = int(time.time() * 1000)
WEEK = g["week_key_now"]()
DAY = 86400000
SEEN = ("['class26e.freshstart','class26e.intro.seen','class26e.unithold.tip','class26e.daily.seen','class26e.savecode.asked','class26e.savecode.card',"
        "'class26e.getstarted','class26e.frame.ok'].forEach(k=>localStorage.setItem(k, k==='class26e.frame.ok'?'go-live-1':'1'));")
IFC_SEEN = ("['class26e.ifc.freshstart','class26e.ifc.intro.seen','class26e.ifc.daily.seen','class26e.ifc.savecode.asked','class26e.ifc.savecode.card',"
            "'class26e.ifc.getstarted'].forEach(k=>localStorage.setItem(k,'1'));")

def study_log(days, ms_per_day, end_days_ago=1):
    import datetime
    out = {}
    d0 = datetime.date.today() - datetime.timedelta(days=end_days_ago)
    for i in range(days):
        out[(d0 - datetime.timedelta(days=i)).isoformat()] = int(ms_per_day)
    return out

def account(extra=None, ifc=False):
    a = json.loads(g["SEED"].replace("__WEEK__", WEEK))
    a.update({"publicId": OWNER, "firstName": "Maddox", "novaMet": 99, "friendCode": MYCODE, "friendsIn": [], "friendsOut": [],
              "friendsDeclined": [], "chats": [], "leaderboardOptIn": True, "lastModified": now_ms - 3600000})
    a.setdefault("novaHeard", {})["@recap"] = 99991231
    if ifc:
        a = {k: a[k] for k in ["firstName", "avatarChar", "publicId", "onboardingComplete", "tourRev", "novaMet", "novaHeard", "weekKey",
                               "leaderboardOptIn", "lastModified"] if k in a}
        a.update({k: v for k, v in json.loads(g["SEED"].replace("__WEEK__", WEEK)).items() if k.startswith("seen")})
        a.update({"lifetime": {"points": 0, "answered": 0, "correct": 0}, "unitPerfects": {}, "testHistory": [], "leaderboardOptInChanged": False})
    if extra: a.update(extra)
    return a

def init_js(acad, ifc_store=None):
    s = "(()=>{ if(sessionStorage.getItem('__seeded')) return; sessionStorage.setItem('__seeded','1'); " + SEEN
    s += "localStorage.setItem('class26e.drill.v1', %s); localStorage.setItem('class26e.synccode', '%s');" % (json.dumps(json.dumps(acad)), CODE)
    if ifc_store is not None:
        s += "localStorage.setItem('class26e.enrolled', JSON.stringify(['ifc'])); localStorage.setItem('class26e.greet.ifc','done'); localStorage.setItem('class26e.activeclass','ifc');"
        s += IFC_SEEN
        s += "localStorage.setItem('class26e.ifc.drill.v1', %s);" % json.dumps(json.dumps(ifc_store))
    return s + " })()"

def page(br, text, seed, init, w=440, h=956, scale=1):
    ctx = br.new_context(viewport={"width": w, "height": h}, has_touch=True, device_scale_factor=scale)
    ctx.add_init_script("window.__cloudSeed = %s;" % json.dumps(seed))
    ctx.add_init_script(FAKE)
    ctx.add_init_script(g["STANDALONE"])
    ctx.add_init_script(init)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    body = make_patched(text)((59, 0, 34, 0))
    build = re.search(r'const APP_BUILD = "([^"]+)"', text).group(1)
    pg.route("**/version.json*", lambda route, request: route.fulfill(status=200, headers={"content-type": "application/json"}, body=json.dumps({"build": build, "force": False, "frameId": ""})))
    pg.route("**/index.html", lambda route, request, b=body: route.fulfill(status=200, headers={"content-type": "text/html; charset=utf-8"}, body=b))
    pg.set_default_timeout(180000)
    pg.goto(SERVE_URL, timeout=180000); pg.wait_for_timeout(3800)
    pg.evaluate("document.getElementById('splashscreen')?.remove()")
    return ctx, pg, errs

SRV, SERVE_URL = g["serve"]()

def until(pg, js, arg=None, tries=40, step=300):
    v = None
    for _ in range(tries):
        v = pg.evaluate(js, arg) if arg is not None else pg.evaluate(js)
        if v: return v
        pg.wait_for_timeout(step)
    return v

# made-up classmates on the board: name, character, level, badges, ut (which tiers), rim, banner, days since they were last active
MATES = [
    ("Alexis", "grizzly", 52, 9, "2-073f070707030303" + "0f7f-1fff", "mastery", "exam100", 0),
    ("Kimber", "alien", 47, 8, "2-030f030303010101" + "0f1f-0003", "acc", "hundos100", 1),
    ("Leeland", "ghost", 41, 6, "2-030f010301010100" + "0707-0001", "ans", "study50", 2),
    ("Rosa", "grizzly", 38, 5, "2-0107010101000003" + "0103-0000", "", "vrtop10", 3),   # (follow-up) the Virtual Room's top banner, on a row
    ("Dmitri", "alien", 35, 4, "2-0103000100010001" + "0001-0000", "ans", "", 1),
    ("Priya", "ghost", 30, 3, "2-01030301", "", "", 4),            # a malformed code: counted as not publishing
    ("Tomas", "grizzly", 27, 2, "1-000101010000", "acc", "", 6),   # an older build's code (five tracks): counted as not publishing
    ("Wren", "alien", 24, 2, "2-0101000000000000" + "0000-0000", "", "correct5000", 9),
    ("Yusuf", "ghost", 22, 1, "2-0000000000000000" + "0000-0000", "", "", 12),
    ("Zara", "grizzly", 21, 1, "2-073f070707030303" + "0f7f-1fff", "mastery", "", 45), # inactive for 45 days: not counted
    ("Omar", "alien", 33, 4, None, "", "tests100", 2),               # a row from before this build: no `ut`
]

def mate_rows(prefix="unmate"):
    rows = {}
    for i, (nm, ch, lv, bd, ut, rim, bn, ago) in enumerate(MATES):
        pub = "%s%05d" % (prefix, i)
        r = {"firstName": nm, "avatarChar": ch, "level": lv, "badges": bd, "mystery": 0, "hundos": 10 + lv, "correct": 120 * lv,
             "xp": 2400 * lv, "tests": lv, "week": WEEK, "weekPoints": 40 * lv, "fcode": "M%02d-384" % i, "freq": [], "facc": [],
             "lastModified": now_ms - ago * DAY - 60000, "seenAt": now_ms - ago * DAY - 60000, "banner": bn}
        if ut is not None: r["ut"] = ut
        if rim: r["rim"] = rim
        rows[pub] = r
    return rows

def rich_store(ifc=False):
    a = account(ifc=ifc)
    a.update({"lifetime": {"points": 60000 if not ifc else 30000, "answered": 7400, "correct": 6200 if not ifc else 1400, "drillPlays": 64,
                           "examPlays": 22, "perfectTests": 141 if not ifc else 104, "currentStreak": 23, "longestStreak": 130 if not ifc else 64,
                           "fullTests": 120 if not ifc else 30},
              "studyLog": study_log(32, 1.25 * 3600000), "dailyCorrectTotal": 12, "hundoDayBest": 3, "vrWins": 3, "vrMatches": 6,
              "friendsBest": 5, "rim": "ans", "banner": "correct5000" if not ifc else "", "leaderboardOptIn": True})
    return a

def fixtures():
    out = {}
    acad = rich_store()
    out["rich_academy"] = ({"progress": {CODE: acad}, "leaderboard": mate_rows()}, init_js(acad))
    a2 = dict(account(), classes=["academy", "ifc"])
    fc = rich_store(ifc=True)
    seed = {"progress": {CODE: a2, CODE + "__ifc": fc}, "leaderboard": {},
            "vrooms": {"lb-ifc-v1": {"kind": "board", "cls": "ifc", "rows": {k: v for k, v in list(mate_rows("unifcm").items())[:8]}}}}
    out["rich_ifc"] = (seed, init_js(a2, fc))
    return out

LOAD_BOARD = """async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms));
  try{ showRankings(); }catch(e){}
  for(let i = 0; i < 60; i++){ const n = window.NOVA_CLASS === 'ifc' ? (classBoardRows || []).length : (leaderboardRows || []).length; if(n >= 3) break; await W(250); }
  await W(600);
  return window.NOVA_CLASS === 'ifc' ? (classBoardRows || []).length : (leaderboardRows || []).length; }"""
def load_board(pg):
    return pg.evaluate(LOAD_BOARD)

# nothing owed on Home: a fixture holds things it was never told about, and their cards would sit over what is measured
QUIET = """()=>{ try{ const u = pendingHomeUnlocks(); markUnlocksShown(u.chars, u.banners, u.fx); (u.hints || []).forEach(markFlareHintShown); }catch(e){}
  try{ homeUnlockPlaying = false; }catch(e){} try{ store.pendingBadgeUnlocks = []; saveStore(); }catch(e){}
  document.querySelectorAll('.rs-spot, .daily-alert, .scene-bridge, #intro-pop, .invite-overlay').forEach(n => n.remove()); }"""
def quiet(pg):
    pg.evaluate(QUIET); pg.wait_for_timeout(400); pg.evaluate(QUIET)

# (I) 384.132: the worn rim on Profile and the person card, your own Leaderboard row from this device, the publish, the rim cards
I_PLATES = r"""async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms));
  const CLOSE = () => document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
  const out = {};
  try{
    const board = () => window.NOVA_CLASS === 'ifc' ? (classBoardRows || []) : (leaderboardRows || []);
    const ringInfo = host => { if(!host) return { rim: null };
      const rings = host.querySelectorAll(':scope > .lb-rim'), ring = rings[0];
      const av = host.querySelector('.rank-avatar') || host;
      const o = { rim: host.dataset.rim || '', rings: rings.length };
      if(ring){ const a = ring.getBoundingClientRect(), b = av.getBoundingClientRect(), cs = getComputedStyle(ring);
        o.color = cs.borderTopColor; o.centre = [Math.round((a.left + a.width / 2) - (b.left + b.width / 2)), Math.round((a.top + a.height / 2) - (b.top + b.height / 2))];
        o.round = Math.abs(o.centre[0]) <= 1 && Math.abs(o.centre[1]) <= 1 && a.width > b.width && a.height > b.height && cs.borderRadius.indexOf('50%') >= 0 && cs.opacity === '1'; }
      return o; };
    const rgb = hex => { const n = parseInt(hex.slice(1), 16); return 'rgb(' + (n >> 16) + ', ' + ((n >> 8) & 255) + ', ' + (n & 255) + ')'; };
    /* Profile */
    CLOSE(); showProfile('profile'); await W(1200);
    out.profile = ringInfo(document.querySelector('.profile-hero-avatar')); out.profile.want = rgb(UNLOCK_RIM_COLOR.ans);
    const keep = store.rim;
    wearRim(''); showProfile('profile'); await W(700);
    const off1 = document.querySelectorAll('.profile-hero-avatar > .lb-rim').length;
    store.rim = 'mastery'; unlockTrackMemo = null; showProfile('profile'); await W(700);
    const off2 = document.querySelectorAll('.profile-hero-avatar > .lb-rim').length;
    store.rim = keep; unlockTrackMemo = null; saveStore();
    out.profileOff = [off1, off2];
    /* the person card, opened from each row of the board (and your own) */
    CLOSE(); showRankings(); await W(2500);
    const rowsEl = [...document.querySelectorAll('.screen-rankings .rank-row')];
    out.cards = {}; out.rowAgree = true;
    for(const r of rowsEl){
      const nm = (r.querySelector('.rank-name') || {}).textContent || '';
      const me = r.classList.contains('lb-row-me') || r.dataset.me === '1';   /* (384.133) searchbar marks your row with data-me, not lb-row-me */
      const key = me ? 'me' : nm;
      if(!me && ['Kimber', 'Alexis', 'Tomas', 'Priya', 'Rosa', 'Zara', 'Leeland'].indexOf(nm) < 0) continue;
      const rowRim = (r.querySelector('.rank-avatar-wrap') || { dataset: {} }).dataset.rim || '';
      r.classList.remove('is-offscreen'); r.click(); await W(700);
      const card = document.querySelector('.person-card');
      const o = ringInfo(card && card.querySelector('.person-card-art'));
      const nmEl = card && card.querySelector('.person-sheet-name');
      o.gold = !!(nmEl && nmEl.classList.contains('is-mastery') && getComputedStyle(nmEl).color === rgb('#F5C84A'));
      out.cards[key] = o;
      if(o.rim !== rowRim) out.rowAgree = false;
      CLOSE(); await W(150);
    }
    /* Mastery's ring: transform only; with the app's Reduce motion it is still and shown */
    { const r = rowsEl.find(x => (x.querySelector('.rank-name') || {}).textContent === 'Alexis');
      if(r){ r.click(); await W(700);
        const ring = document.querySelector('.person-card .person-card-art > .lb-rim');
        const R = {};
        if(ring){ const an = ring.getAnimations(); R.anim = an.length ? an[0].animationName : getComputedStyle(ring).animationName;
          const props = new Set(); an.forEach(a => { try{ a.effect.getKeyframes().forEach(f => Object.keys(f).forEach(p => props.add(p))); }catch(e){} });
          R.props = [...props].filter(p => ['offset', 'easing', 'composite', 'computedOffset'].indexOf(p) < 0);
          document.documentElement.setAttribute('data-reduce-motion', 'true'); await W(100);
          R.rmAnim = getComputedStyle(ring).animationName; R.rmOpacity = getComputedStyle(ring).opacity;
          document.documentElement.removeAttribute('data-reduce-motion'); }
        out.reduce = R; CLOSE(); } }
    /* YOUR OWN ROW AT ONCE: the account push held (so nothing is written), the rim taken off and the board drawn again */
    const pub = store.publicId;
    const ownRim = () => { const r = document.querySelector('.screen-rankings .rank-row:is(.lb-row-me, [data-me="1"]) .rank-avatar-wrap'); return r ? (r.dataset.rim || '') : null; };
    const pubRim = () => { const e = board().find(x => x.pub === pub); return e ? (e.rim || '') : null; };
    const payN = () => (window.__payloads || []).length;
    const keepSched = window.scheduleCloudPush;
    window.scheduleCloudPush = () => {};
    const p0 = payN();
    showRankings(); await W(1500);
    const before = ownRim();
    wearRim(''); showRankings(); await W(1500);
    const offR = ownRim(), published = pubRim();
    wearRim('ans'); showRankings(); await W(1500);
    const back = ownRim();
    out.own = { before, off: offR, back, published, writes: payN() - p0 };
    window.scheduleCloudPush = keepSched;
    /* THE PUBLISH: wearing schedules the account push; that one push writes the row with the new rim (not held for minutes) */
    try{ clearTimeout(cloudPushTimer); cloudPushTimer = null; }catch(e){}
    await W(300);
    /* every row that goes to the store passes the class's one row door (writeLeaderboardRow / writeClassBoardRow): count them */
    const rowW = [], doors = window.NOVA_CLASS === 'ifc' ? ['writeClassBoardRow'] : ['writeLeaderboardRow'];
    const kept = doors.map(n => window[n]);
    doors.forEach((n, i) => { window[n] = function(row){ rowW.push(row && typeof row.rim === 'string' ? row.rim : null); return kept[i].apply(this, arguments); }; });
    wearRim('');
    let scheduled = false; try{ scheduled = !!cloudPushTimer; clearTimeout(cloudPushTimer); cloudPushTimer = null; }catch(e){}
    pushToCloud(); await W(2500);
    doors.forEach((n, i) => { window[n] = kept[i]; });
    out.publish = { scheduled, rowWrites: rowW.length, rim: rowW.length ? rowW[rowW.length - 1] : null };
    wearRim('ans'); try{ clearTimeout(cloudPushTimer); cloudPushTimer = null; }catch(e){}
    out.lazy = [ROW_LAZY_FIELDS.indexOf('ut') >= 0, ROW_LAZY_FIELDS.indexOf('rim') >= 0];
    /* EVERY RIM CARD, in several states */
    const snap = JSON.stringify(store);
    out.strings = [];
    const read = async state => { const v = unlockTrackView();
      for(const r of unlockRimList(v)){
        const defs = unlockRimDefs(), d = defs[r.id] || {};
        const t = v.tracks.find(x => x.key === d.track);
        const x = t && !d.gold && !d.mastery ? t.tiers.find(y => y.lead.k === 'rim' && y.lead.id === r.id) : null;
        const before = x ? t.tiers.slice(0, x.n - 1).map(y => y.n) : [];
        const missing = x ? t.tiers.slice(0, x.n - 1).filter(y => !y.held).map(y => y.n) : [];
        CLOSE(); showUnlockDetail(rimDetail(r.id)); await W(260);
        const c = document.querySelector('.unlock-card');
        const q = s => { const e = c && c.querySelector(s); return e ? e.textContent : ''; };
        const f = c && c.querySelector('.unlock-card-fill');
        out.strings.push({ id: r.id, state, kind: d.gold ? 'gold' : d.mastery ? 'mastery' : 'new', held: !!r.held, goalMet: !!(x && x.lead.goalMet),
          before, missing, name: q('.unlock-card-name'), desc: q('.unlock-card-desc'), count: q('.unlock-card-count'), note: q('.unlock-card-note'),
          bar: f ? f.__target : null });
        CLOSE(); } };
    await read('as loaded');
    store.legacyChars = []; store.retakenKeys = []; store.retakenQuestions = 0; store.bestTestStreak = 999; store.stats = {}; unlockTrackMemo = null;
    await read('own count met, tier 1 not held');
    store.hundoDayBest = 3; store.legacyChars = ['masked']; store.retakenQuestions = 100; unlockTrackMemo = null;
    await read('the tiers before held');
    store.lifetime = { points: 0, answered: 0, correct: 0, perfectTests: 0, longestStreak: 0, currentStreak: 0 }; store.bestTestStreak = 0; store.studyLog = {};
    store.legacyChars = []; store.retakenKeys = []; store.retakenQuestions = 0; store.vrWins = 0; store.hundoDayBest = 0; store.unitPerfects = {}; store.testHistory = [];
    unlockTrackMemo = null;
    await read('a new account');
    applyLoadedData(JSON.parse(snap)); unlockTrackMemo = null;
  }catch(e){ out.err = String(e && e.stack || e); }
  return out; }"""

# ---- the gate ----
# REAL-SHAPED ACCOUNTS: the counters the live accounts carry (read 2026-11-14, counts only: the top, the middle and the bottom of
# each, in both classes), with everything that identifies anybody made up. Each is a whole store as the app keeps one.
def shaped(i, correct, hundos, hours, days, run, vrW, vrM, u7, hday, daily, friends, extra=None, ifc=False):
    a = account(ifc=ifc)
    a.update({"lifetime": {"points": correct * 9, "answered": int(correct * 1.2), "correct": correct, "perfectTests": hundos,
                           "longestStreak": run, "currentStreak": run // 3, "fullTests": hundos // 2, "drillPlays": hundos, "examPlays": hundos // 3},
              "studyLog": study_log(days, hours * 3600000 / max(days, 1)), "vrWins": vrW, "vrMatches": vrM, "unitHundoStreakBest": u7,
              "hundoDayBest": hday, "dailyCorrectTotal": daily, "friendsBest": friends, "bestTestStreak": run // 2, "firstName": "Shape%d" % i})
    if extra: a.update(extra)
    return a

def shaped_set(ifc=False):
    if ifc:
        rows = [(1072, 98, 6.6, 9, 149, 1, 2, 10, 3, 4, 2), (602, 13, 4.7, 6, 51, 0, 0, 2, 1, 1, 0), (386, 12, 2.7, 4, 33, 0, 0, 1, 1, 0, 1),
                (40, 0, 0.3, 1, 23, 0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)]
        extra = [{"bigTest500Passed": True}, {}, {"novaBeaten": True}, {}, {}]
    else:
        rows = [(41758, 169, 134.9, 80, 817, 3, 6, 6, 4, 40, 6), (17721, 147, 116.2, 70, 755, 1, 5, 6, 3, 25, 5), (13125, 130, 86.6, 60, 428, 1, 3, 6, 3, 12, 3),
                (6793, 102, 63.9, 45, 300, 1, 2, 5, 3, 10, 2), (3607, 10, 18.7, 20, 112, 0, 0, 2, 1, 3, 1), (1000, 4, 4.0, 7, 40, 0, 1, 1, 1, 0, 0),
                (40, 0, 0.2, 1, 3, 0, 0, 0, 0, 0, 0)]
        extra = [{"legacyChars": ["clown", "astronaut"], "practiceExamPerfect": True, "rankFloor": 3, "mysteryColorsFound": {"amber": True, "rose": True, "teal": True}},
                 {"bigTest450Passed": True, "weeklyWins": 1, "novaBeaten": True, "lateHundos": 3}, {"rankFloor": 2, "vrHosted": 3},
                 {"retakenQuestions": 140}, {}, {}, {}]
    return [shaped(i, *r, extra=extra[i], ifc=ifc) for i, r in enumerate(rows)]

def real_set(path, ifc):
    try: d = json.load(open(path))
    except Exception: return []
    out = []
    for p in d.get("progress", []):
        if p.get("__floor") or bool(p.get("__ifc")) != ifc: continue
        q = {k: v for k, v in p.items() if not k.startswith("__")}
        if not (q.get("lifetime") or {}).get("points"): continue
        out.append(q)
    return out

HELD = """(fixtures)=>{ const out = [];
  for(const f of fixtures){
    try{ applyLoadedData(JSON.parse(JSON.stringify(f))); }catch(e){ out.push({ err: String(e) }); continue; }
    try{ const u = unlockedIdsNow(); const up = ultimateProgress();
      out.push({ chars: u.chars.slice().sort(), banners: u.banners.slice().sort(), themes: u.themes.slice().sort(), fx: (u.fx || []).slice().sort(),
                 aNeed: up.need, aHave: up.have, ut: typeof unlockTrackCode === 'function' ? unlockTrackCode() : null,
                 vrWins: Number(store.vrWins) || 0, ult: typeof ULTIMATE_TOP === 'string' ? !isLockedCharacter(ULTIMATE_TOP) : null,
                 allB: BANNERS.map(b => b.id), nBanners: BANNERS.filter(b => b.id !== (typeof ULTIMATE_TOP === 'string' ? ULTIMATE_TOP : '') && !b.completionist && !b.prestige).length /* (384.126) the banners the ultimate counts: not Completionist, not the prestige banners */ }); }
    catch(e){ out.push({ err: String(e) }); }
  }
  return out; }"""

MODEL = """()=>{ try{
  const v = unlockTrackView();
  const u = unlockedIdsNow();
  const held = { char: new Set(u.chars), banner: new Set(u.banners), fx: new Set(u.fx || []), theme: new Set(u.themes || []) };
  let agree = 0, disagree = [];
  v.tracks.forEach(t => t.tiers.forEach(x => x.rewards.forEach(r => {
    if(held[r.k]){ if(held[r.k].has(r.id) === !!r.held) agree++; else disagree.push(r.k + ':' + r.id); }
  })));
  const p = parseUnlockTrackCode(unlockTrackCode(v));
  const bitsOk = v.tracks.every((t, i) => t.tiers.every((x, j) => !!(p.tracks[i] & (1 << j)) === x.held));
  const ids = v.tracks.map(t => t.tiers.map(x => x.rewards.map(r => r.k + ':' + r.id).join('+')));
  const before = JSON.stringify(store); unlockTrackView(); unlockNextUp(); const after = JSON.stringify(store);
  return { tiers: v.tracks.map(t => t.tiers.length), keys: v.tracks.map(t => t.key), agree, disagree, bitsOk, ids, stored: before !== after,
           next: v.tracks.map(t => t.next ? t.next.n : 0), firstUnheld: v.tracks.map(t => { const x = t.tiers.find(y => !y.held); return x ? x.n : 0; }),
           exists: v.tracks.every(t => t.tiers.every(x => x.rewards.every(r => r.k === 'rim' || r.k === 'goal' ? true :
              r.k === 'char' ? AVATAR_CHARACTERS.some(c => c.id === r.id) : r.k === 'banner' ? !!bannerDef(r.id) : r.k === 'theme' ? ACCENTS.indexOf(r.id) >= 0 : !!hundoFxDef(r.id)))),
           /* (384.156) IN ORDER, read through each lead's OWN check (unlockItemState, not the view's guard): held tiers are a prefix */
           ordered: unlockTrackSpec().map(t => t.tiers.map(l => unlockItemState(l[0]).held ? 1 : 0).join('')),
           /* each track's goals rise: a counted lead's need is above the one before it (a flare / a rank is 1 / its rank's own) */
           needs: unlockTrackSpec().map(t => t.tiers.map(l => { const it = unlockItemState(l[0]); return it.countText ? -1 : it.need; })) };
  }catch(e){ return { err: String(e) }; } }"""

def main():
    from playwright.sync_api import sync_playwright
    text = open(AGAINST or os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    base_path = arg("--baseline")
    btext = open(base_path, encoding="utf-8").read() if base_path else \
        subprocess.run(["git", "show", "origin/main:index.html"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    ok = True
    def chk(name, cond, detail=None):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name + ("" if cond or detail is None else "  -> " + str(detail)[:600]), flush=True)
        ok = ok and bool(cond)
    fx = fixtures()
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=g["CHROME"], args=["--no-sandbox"])
        for cls in ("academy", "ifc"):
            seed, init = fx["rich_" + cls]
            ctx, pg, errs = page(br, text, seed, init)
            pg.wait_for_timeout(1200); quiet(pg)
            got_cls = pg.evaluate("()=>window.NOVA_CLASS === 'ifc' ? 'ifc' : 'academy'")
            chk("[%s] the page is that class" % cls, got_cls == cls, got_cls)
            # ---- (A) the model
            if wanted("A"):
                m = pg.evaluate(MODEL)
                # (384.156, changed on purpose: Madison, tiers in order) ten tracks, each one counter: Right Answers, Hundos, After Dark,
                # Study Time, Full Tests, Retakes, Daily Questions, Virtual Room, Secret Flares, Ranks
                want_tiers = [3, 6, 3, 3, 2, 2, 2, 2, 4, 7] if cls == "academy" else [3, 5, 3, 3, 2, 2, 2, 2, 4, 7]
                chk("[%s] (A) ten tracks, tier counts %s" % (cls, m.get("tiers")), m.get("tiers") == want_tiers and len(set(m.get("keys") or [])) == 10, m)
                chk("[%s] (A) IN ORDER: each track's held tiers (own checks) are a prefix %s" % (cls, m.get("ordered")),
                    bool(m.get("ordered")) and all(re.fullmatch(r"1*0*", o) for o in m["ordered"]), m.get("ordered"))
                rising = [n for n in (m.get("needs") or []) if all(x > 1 for x in n)]
                chk("[%s] (A) a counted track's goals rise tier by tier (%d tracks)" % (cls, len(rising)),
                    len(rising) >= 7 and all(all(b > a for a, b in zip(n, n[1:])) for n in rising), m.get("needs"))
                # 400 random accounts (every counter a track reads, independent and anywhere from none to well past the top goal): the
                # leads' own checks never hold a later tier without an earlier one
                rnd = pg.evaluate("""()=>{ const keep = JSON.stringify(store); const bad = []; let n = 0, seen = 0; let seed = 7;
                  const R = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
                  const KEYS_ = (typeof KEYS !== 'undefined' ? KEYS : []).slice(0, 400);
                  const ORDER = ['red', 'orange', 'yellow', 'violet', 'white', 'core'];
                  for(let i = 0; i < 400; i++){
                    const d = JSON.parse(keep);
                    d.lifetime = Object.assign({}, d.lifetime || {}, { correct: Math.floor(Math.pow(R(), 2) * 40000) });
                    d.lateHundos = Math.floor(R() * 40); d.lateHundosSeed312 = true;
                    d.vrWins = Math.floor(R() * 14); d.dailyCorrectTotal = Math.floor(R() * 40);
                    const nk = Math.floor(R() * 300); d.retakenKeys = KEYS_.slice(0, nk);
                    d.stats = Object.assign({}, d.stats || {}); KEYS_.slice(0, nk).forEach(k => { d.stats[k] = Object.assign({ n: 2, c: 1 }, d.stats[k] || {}, { m: 1 }); });
                    const nf = Math.floor(R() * 7); d.mysteryColorsFound = {}; ORDER.slice(0, nf).forEach(c => { d.mysteryColorsFound[c] = true; });
                    d.rankFloor = Math.floor(R() * 8);
                    try{ applyLoadedData(d); }catch(e){ bad.push('load ' + e); continue; }
                    n++;
                    unlockTrackSpec().forEach(t => { const o = t.tiers.map(l => unlockItemState(l[0]).held ? 1 : 0).join('');
                      if(/01/.test(o)) bad.push(t.key + ' ' + o); if(/1/.test(o)) seen++; });
                  }
                  applyLoadedData(JSON.parse(keep));
                  return { n, bad: bad.slice(0, 6), nbad: bad.length, seen }; }""")
                chk("[%s] (A) IN ORDER on %s random accounts: no later tier held without an earlier one (%s held tracks seen)" % (cls, rnd.get("n"), rnd.get("seen")),
                    rnd.get("n") == 400 and rnd.get("nbad") == 0 and (rnd.get("seen") or 0) > 400, rnd)
                chk("[%s] (A) every existing tier is an item that exists" % cls, m.get("exists") is True, m)
                chk("[%s] (A) each item held exactly when the app's own check holds it (%s agree)" % (cls, m.get("agree")),
                    (m.get("agree") or 0) >= 20 and not m.get("disagree"), m.get("disagree"))
                chk("[%s] (A) the published code says the same tiers" % cls, m.get("bitsOk") is True, m)
                chk("[%s] (A) reading changes nothing stored" % cls, m.get("stored") is False, m)
                chk("[%s] (A) a track's next step is its first tier not held, in order %s" % (cls, m.get("next")),
                    m.get("next") is not None and m.get("next") == m.get("firstUnheld"), m)
                # (384.136, changed on purpose: Madison, "Remove the rims") no tier is a rim, there is no rim list and no plate gets one
                nr = pg.evaluate("""()=>{ try{ return { rimTiers: unlockTrackSpec().reduce((n, t) => n + t.tiers.filter(l => l.some(it => it.k === 'rim')).length, 0),
                    list: unlockRimList().length, me: plateRimFor({ me: true }), worn: wornRim() }; }catch(e){ return String(e); } }""")
                chk("[%s] (A) no rims: no tier gives one, none listed, none worn or on a plate (%s)" % (cls, nr),
                    isinstance(nr, dict) and nr["rimTiers"] == 0 and nr["list"] == 0 and nr["me"] == {"rim": "", "mastery": False} and nr["worn"] == "", nr)
            # ---- (C) the Tracks screen and Next up
            if wanted("C"):
                load_board(pg); quiet(pg)
                s = pg.evaluate("""async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms)); try{
                    showCustomize(); await W(900);
                    const nu = document.querySelector('.trk-nextup'); const rows = nu ? [...nu.querySelectorAll('.trk-tier')] : [];
                    const near = unlockNextUp(unlockTrackView(), 3);
                    const fills = rows.map(r => { const b = r.querySelector('.trk-bar'), f = b && b.querySelector('i'); return b && f ? f.getBoundingClientRect().width / b.getBoundingClientRect().width : -1; });
                    const want = near.map(e => e.need ? Math.min(1, e.have / e.need) : 0);
                    const all = nu && nu.querySelector('.trk-all'); const allH = all ? all.getBoundingClientRect().height : 0;
                    showUnlockTracks(); await W(900);
                    const v = unlockTrackView();
                    const cards = [...document.querySelectorAll('.trk-card[data-track]')];
                    /* (384.161) a track is a ladder again (buildTrackCard): a rung a tier */
                    const perCard = cards.map(c => { const rs = [...c.querySelectorAll('.trk-tier')];
                      return { n: rs.map(r => +r.dataset.tier), held: rs.filter(r => r.classList.contains('is-held')).length,
                               next: rs.findIndex(r => r.classList.contains('is-next')) + 1, minH: Math.min(...rs.map(r => r.getBoundingClientRect().height)) }; });
                    const rims = [...document.querySelectorAll('.trk-rim')].map(r => r.getBoundingClientRect());
                    return { nRows: rows.length, near: near.length, fills, want, allH, cards: cards.length, perCard,
                             model: v.tracks.map(t => ({ n: t.tiers.length, held: t.held, next: t.next ? t.next.n : 0 })),
                             rimMin: rims.length ? Math.min(...rims.map(r => Math.min(r.width, r.height))) : 0, rimN: rims.length,
                             rimWant: unlockRimList(v).length + 1 }; }catch(e){ return { err: String(e) }; } }""")
                chk("[%s] (C) Customize: Next up holds at most three, the closest by the model (%s of %s)" % (cls, s.get("nRows"), s.get("near")),
                    0 < (s.get("nRows") or 0) <= 3 and s.get("nRows") == s.get("near"), s)
                chk("[%s] (C) Next up's bars fill to have / need %s ~ %s" % (cls, [round(x, 2) for x in s.get("fills") or []], [round(x, 2) for x in s.get("want") or []]),
                    bool(s.get("fills")) and all(abs(a - b) < .03 for a, b in zip(s.get("fills"), s.get("want"))), s)
                chk("[%s] (C) the way into Tracks is a 44px target (%.1f)" % (cls, s.get("allH") or 0), (s.get("allH") or 0) >= 44, s)
                pc, md = s.get("perCard") or [], s.get("model") or []
                chk("[%s] (C) a card per track (%s)" % (cls, s.get("cards")), s.get("cards") == len(md) == 10 and len(pc) == 10, s)
                chk("[%s] (C) each card's tiers in order, held count and next step as the model says" % cls,
                    len(pc) == 10 and all(c["n"] == list(range(1, m_["n"] + 1)) and c["held"] == m_["held"] and c["next"] == m_["next"] for c, m_ in zip(pc, md)), [pc, md])
                chk("[%s] (C) every tier rung >= 44px (%s)" % (cls, [round(c["minH"]) for c in pc]), pc and all(c["minH"] >= 44 for c in pc), pc)
                chk("[%s] (C) no Rims card on the Tracks screen (%s)" % (cls, s.get("rimN")), s.get("rimN") == 0, s)   # (384.136, changed on purpose: Madison, "Remove the rims") 
            # ---- (D) rarity
            if wanted("D"):
                load_board(pg)
                spec = pg.evaluate("()=>{ try{ return unlockTrackSpec().map(t => t.tiers.length); }catch(e){ return null; } }") or [99] * 10
                mine = pg.evaluate("()=>{ try{ return unlockTrackCode(); }catch(e){ return null; } }")
                rows = list(mate_rows("unifcm").values())[:8] if cls == "ifc" else list(mate_rows().values())
                def count(track, tier):
                    n = k = 0
                    for r in rows + [{"ut": mine, "seenAt": now_ms}]:
                        ut = r.get("ut")
                        if not isinstance(ut, str) or not re.fullmatch(r"2-[0-9a-f]{20}-[0-9a-f]{4}", ut): continue
                        if now_ms - r.get("seenAt", 0) > 30 * DAY: continue
                        n += 1
                        if int(ut[2 + track * 2: 4 + track * 2], 16) & (1 << tier): k += 1
                    return k, n
                k, n = count(0, 2)
                card = pg.evaluate("""async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms)); try{
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    showUnlockDetail(bannerDetail('correct25000')); await W(500);   /* (384.156) Right Answers' third tier is Galaxy */
                    const el = document.querySelector('.unlock-card .unlock-card-rarity'); return el ? el.textContent : ''; }catch(e){ return 'ERR ' + e; } }""")
                nums = [int(x) for x in re.findall(r"\d+", card or "")]
                if cls == "ifc":
                    chk("[%s] (D) Right Answers tier 3's rarity: %s of %s, counts only under 20 on the board (%r)" % (cls, k, n, card), nums == [k, n], nums)
                else:
                    chk("[%s] (D) Right Answers tier 3's rarity: %s of %s (%s%%) counted here; the card %r" % (cls, k, n, int(k / n * 100 + .5) if n else 0, card),
                        nums == [k, n, int(k / n * 100 + .5)], nums)   # half up, as the app's Math.round (Python's round is half to even)
                    share = k / n if n else 0
                    band = pg.evaluate("()=>{ try{ return unlockRarity({ track: 0, tier: 2 }); }catch(e){ return null; } }") or {}
                    want_band = "Legendary" if share < .05 else "Rare" if share < .2 else "Uncommon" if share < .5 else "Common"
                    chk("[%s] (D) its band is the share's (%s)" % (cls, band.get("label")), band.get("label") == want_band and band.get("pct") == int(share * 100 + .5), band)
                    km, nm = sum(1 for r in rows + [{"ut": mine, "seenAt": now_ms}] if isinstance(r.get("ut"), str) and re.fullmatch(r"2-[0-9a-f]{20}-[0-9a-f]{4}", r["ut"])
                                 and now_ms - r.get("seenAt", 0) <= 30 * DAY and all(int(r["ut"][2 + i * 2:4 + i * 2], 16) == (1 << spec[i]) - 1 for i in range(10))), n
            # ---- (E) the row and the Leaderboard
            if wanted("E"):
                row = pg.evaluate("""()=>{ try{ const r = window.NOVA_CLASS === 'ifc' ? buildClassBoardRow() : buildLeaderboardRow();
                    return { ut: r.ut, rim: r.rim, code: unlockTrackCode(), worn: wornRim(), lazy: ROW_LAZY_FIELDS.indexOf('ut') >= 0,
                             json: JSON.stringify(r) }; }catch(e){ return { err: String(e) }; } }""")
                chk("[%s] (E) the row carries ut (this device's code) and rim (the worn one: %r)" % (cls, row.get("rim")),
                    row.get("ut") and row.get("ut") == row.get("code") and not row.get("rim") and row.get("worn") == "", row)   # (384.136, changed on purpose: Madison, "Remove the rims") no rim in the row
                # (384.132) `ut` is lazy (rides with a push, never causes one); `rim` is not any more - (I) checks it is written by the wear's own push
                chk("[%s] (E) `ut` is a lazy field: it rides with a push, never causes one" % cls, row.get("lazy") is True, row)
                chk("[%s] (E) no sync code in the row" % cls, CODE not in (row.get("json") or CODE) and CODE.split("-")[0] + "-" not in (row.get("json") or ""), row)
                lb = pg.evaluate("""async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms)); try{
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    showRankings(); await W(2500);
                    const rows = [...document.querySelectorAll('.screen-rankings .rank-row')];
                    return rows.map(r => { const b = r.querySelector('.lb-row-bnr'); const av = r.querySelector('.rank-avatar-wrap');
                      return { name: (r.querySelector('.rank-name') || {}).textContent, bnr: !!b, still: !!(b && b.classList.contains('is-still-img') && /url\\(/.test(b.style.backgroundImage)),
                               live: b ? b.querySelectorAll('svg').length : 0, rim: av ? (av.dataset.rim || '') : '', ring: av ? av.querySelectorAll(':scope > .lb-rim').length : 0,
                               gold: !!(r.querySelector('.rank-name.is-mastery')) }; }); }catch(e){ return { err: String(e) }; } }""")
                if not isinstance(lb, list): lb = []
                by = {x["name"]: x for x in lb}
                src_rows = list(mate_rows("unifcm").values())[:8] if cls == "ifc" else list(mate_rows().values())
                exp_bnr = {r["firstName"] for r in src_rows if r.get("banner")}
                chk("[%s] (E) every row with a banner shows it along the edge as one still picture, no live scene (%d rows)" % (cls, len(exp_bnr)),
                    bool(lb) and all(by.get(nm_, {}).get("still") and by[nm_]["live"] == 0 for nm_ in exp_bnr) and
                    all(not x["bnr"] for x in lb if x["name"] not in exp_bnr and x["name"] != "Maddox"), [x for x in lb if x["bnr"] or x["name"] in exp_bnr])
                # (384.136, changed on purpose: Madison, "Remove the rims") no plate on the Leaderboard has a rim, and no name is gold, whatever a classmate's row says
                chk("[%s] (E) no rim and no gold name on the Leaderboard" % cls, bool(lb) and not any(x["ring"] or x["rim"] or x["gold"] for x in lb), lb)
            # ---- (F) no rim is ever worn
            if wanted("F"):
                w = pg.evaluate("""()=>{ try{ const a = []; try{ wearRim('acc_gold'); }catch(e){} a.push(wornRim()); store.rim = 'mastery'; a.push(wornRim()); store.rim = ''; return a; }catch(e){ return String(e); } }""")
                chk("[%s] (F) no rim is worn, whatever is stored (%s)" % (cls, w), w == ["", ""], w)   # (384.136, changed on purpose: Madison, "Remove the rims") 
            # ---- (G) follow-up: Fire Code's top hundo effect is not "Hazmat" anywhere a person reads it; the character still is
            if wanted("G") and cls == "ifc":
                gq = pg.evaluate("""async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms)); try{
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    const out = { fx: (hundoFxDef('ufo') || {}).name || '', ch: AVATAR_DISPLAY_NAME.marksman || '',
                                  notes: JSON.stringify(RELEASE_NOTES), sound: '' };
                    try{ out.sound = Object.values(typeof SND_IFX !== 'undefined' ? SND_IFX : {}).map(x => x && x.desc || '').join(' '); }catch(e){}
                    showUnlockTracks(); await W(900);
                    const rows = [...document.querySelectorAll('.trk-tier')];
                    const v = unlockTrackView();
                    const where = (k, id) => { for(let i = 0; i < v.tracks.length; i++){ const j = v.tracks[i].tiers.findIndex(x => x.rewards.some(r => r.k === k && r.id === id));
                      if(j >= 0) return [v.tracks[i].key, j + 1]; } return null; };
                    const fxAt = where('fx', 'ufo'), chAt = where('char', 'marksman');
                    const rowText = at => { const r = at && document.querySelector('.trk-card[data-track="' + at[0] + '"] .trk-tier[data-tier="' + at[1] + '"]'); return r ? r.textContent : null; };
                    out.fxRow = rowText(fxAt); out.chRow = rowText(chAt);
                    /* (384.156) the Marksman / Hazmat is a Feat now (a run is a one-off rule): its row is the one named for it */
                    /* (384.161) the tracks are ladders again (.trk-tier) but the Feats are still tiles in their sets (.trk-tile): it is found in either */
                    if(!chAt){ const r = [...document.querySelectorAll('.trk-tier, .trk-tile')].find(r => { const n = r.querySelector('.trk-name, .trk-tile-name'); return n && n.textContent.indexOf(AVATAR_DISPLAY_NAME.marksman) === 0; }); out.chRow = r ? r.textContent : null; }
                    out.tracksText = document.querySelector('#stage') ? document.querySelector('#stage').textContent : '';
                    showCustomize('fx'); await W(900);
                    const tiles = [...document.querySelectorAll('.hfx-opt')];
                    out.fxTiles = tiles.map(t => t.textContent.replace(/\\s+/g, ' ').trim());
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    showUnlockDetail(hundoFxDetail('ufo')); await W(500);
                    const card = document.querySelector('.unlock-card'); out.card = card ? card.textContent : null;
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    return out; }catch(e){ return { err: String(e) }; } }""")
                hz = lambda s: "hazmat" in (s or "").lower()
                chk("[ifc] (G) the top hundo effect has a name, and it is not Hazmat (%r); the character is still the Hazmat (%r)" % (gq.get("fx"), gq.get("ch")),
                    bool(gq.get("fx")) and not hz(gq.get("fx")) and gq.get("ch") == "Hazmat", gq)
                chk("[ifc] (G) its Tracks row names it, not Hazmat; the character's row says Hazmat",
                    gq.get("fxRow") is not None and gq.get("fx", "?") in gq["fxRow"] and not hz(gq["fxRow"]) and hz(gq.get("chRow")), [gq.get("fxRow"), gq.get("chRow")])
                chk("[ifc] (G) Hazmat appears on the Tracks screen exactly where the character is (%d times)" % (gq.get("tracksText") or "").count("Hazmat"),
                    (gq.get("tracksText") or "").count("Hazmat") == (gq.get("chRow") or "").count("Hazmat") >= 1, gq.get("tracksText", "")[:300])
                fxt = [t for t in gq.get("fxTiles") or [] if gq.get("fx", "?") in t]
                chk("[ifc] (G) Customize's hundo effect page shows it by its name, no Hazmat on the page (%s)" % gq.get("fxTiles"),
                    len(fxt) == 1 and not any(hz(t) for t in gq.get("fxTiles") or []), gq.get("fxTiles"))
                chk("[ifc] (G) its unlock card, What's New and the sound descriptions never call it Hazmat",
                    gq.get("card") and gq.get("fx", "?") in gq["card"] and not hz(gq["card"]) and not hz(gq.get("notes")) and gq.get("fx", "?") in (gq.get("notes") or "")
                    and not re.search(r"hazmat \(fire code\)", (gq.get("sound") or "").lower()), [gq.get("card"), [m.start() for m in re.finditer("Hazmat", gq.get("notes") or "")]])
                # the source: no string the app shows names the effect Hazmat (the only quoted "Hazmat" left is the character's name)
                vis = re.findall(r'"[^"\n]{0,200}?\bHazmat\b[^"\n]{0,200}?"', re.sub(r"/\*.*?\*/", "", text, flags=re.S))
                chk("[ifc] (G) in the source (comments aside), the only string saying Hazmat is the character's name (%s)" % vis,
                    vis == ['"Hazmat"'], vis)
            # ---- (H) follow-up: the Virtual Room's top tier is a banner that counts towards the ultimate
            if wanted("H"):
                hq = pg.evaluate("""async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms)); try{
                    const d = bannerDef('vrtop10'); if(!d) return { none: true };
                    const s = JSON.stringify(store), out = {}; { const u = ultimateProgress(); out.up0 = [u.have, u.need]; }
                    const v = unlockTrackView(); const t = v.tracks.find(x => x.key === 'vr'); const top = t.tiers[t.tiers.length - 1];
                    out.lead = top.lead.k + ':' + top.lead.id; out.goldWith = top.rewards.map(r => r.k + ':' + r.id);
                    store.vrWins = 9; out.at9 = bannerEarned('vrtop10'); out.tier9 = unlockTrackView().tracks.find(x => x.key === 'vr').tiers.slice(-1)[0].held;
                    store.vrWins = 10; out.at10 = bannerEarned('vrtop10'); out.tier10 = unlockTrackView().tracks.find(x => x.key === 'vr').tiers.slice(-1)[0].held;
                    applyLoadedData(JSON.parse(s));
                    /* the ultimate counts it: the same account with only this banner held or not, one apart */
                    const have0 = d.have; d.have = () => 0; const u0 = ultimateProgress(); d.have = () => d.need; const u1 = ultimateProgress(); d.have = have0;
                    out.ultDelta = [u1.have - u0.have, u1.need - u0.need];
                    const up = ultimateProgress(); out.up = [up.have, up.need];
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    showUnlockDetail(bannerDetail(ULTIMATE_TOP)); await W(500);
                    const c = document.querySelector('.unlock-card .unlock-card-count'), n = document.querySelector('.unlock-card .unlock-card-note');
                    out.count = c ? c.textContent : ''; out.note = n ? n.textContent : '';
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    showUnlockDetail(unlockItemDetail(top.lead)); await W(500);
                    const k = document.querySelector('.unlock-card'); out.cardKind = k ? [...k.classList].join(' ') : '';
                    out.cardArt = !!(k && k.querySelector('.bnr-vrtop10'));
                    document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    /* the art: layered, moving only by transform / opacity, no svg filter */
                    const el = buildBannerArt('vrtop10'); el.style.cssText = 'position:fixed;left:0;top:0;width:480px;height:180px'; document.body.appendChild(el); await W(300);
                    out.layered = el.classList.contains('bnr-layered'); out.still = el.classList.contains('is-still');
                    out.filter = /<filter|filter=|feGaussian/i.test(el.innerHTML);
                    const props = new Set(); let nAnim = 0;
                    el.getAnimations({ subtree: true }).forEach(a => { nAnim++; try{ a.effect.getKeyframes().forEach(f => Object.keys(f).forEach(p => props.add(p))); }catch(e){} });
                    out.props = [...props].filter(p => ['offset', 'easing', 'composite', 'computedOffset'].indexOf(p) < 0); out.nAnim = nAnim;
                    el.remove();
                    out.inCustomize = 0; showCustomize('banner'); await W(1200);
                    out.inCustomize = document.querySelectorAll('.banner-opt .bnr-vrtop10').length;
                    return out; }catch(e){ return { err: String(e) }; } }""")
                chk("[%s] (H) the Virtual Room's top tier is the new banner, alone (%s %s)" % (cls, hq.get("lead"), hq.get("goldWith")),
                    hq.get("lead") == "banner:vrtop10" and hq.get("goldWith") == ["banner:vrtop10"], hq)   # (384.136, changed on purpose: Madison, "Remove the rims") no gold rim beside it
                chk("[%s] (H) held at 10 first places, not at 9, and the tier with it (%s)" % (cls, [hq.get(k) for k in ("at9", "tier9", "at10", "tier10")]),
                    [hq.get(k) for k in ("at9", "tier9", "at10", "tier10")] == [False, False, True, True], hq)
                chk("[%s] (H) the ultimate counts it: that banner alone moves its count by one (%s)" % (cls, hq.get("ultDelta")), hq.get("ultDelta") == [1, 0], hq)
                nums = [int(x) for x in re.findall(r"\d+", (hq.get("count") or "").replace(",", ""))]
                left = (hq.get("up") or [0, 0])[1] - (hq.get("up") or [0, 0])[0]
                chk("[%s] (H) the ultimate's card says its numbers %s (%r; %r)" % (cls, hq.get("up"), hq.get("count"), hq.get("note")),
                    bool(hq.get("up")) and nums[-2:] == hq["up"] and
                    (left == 0 or sum(int(x) for x in re.findall(r"(\d+) (?:character|banner|theme|hundo effect)", hq.get("note") or "")) == left), hq)
                chk("[%s] (H) its tier row opens its banner card, the banner drawn on it" % cls, "unlock-card-banner" in (hq.get("cardKind") or "") and hq.get("cardArt"), hq)
                chk("[%s] (H) the banner is layered and moves (%d animations), only transform / opacity %s, no svg filter" % (cls, hq.get("nAnim") or 0, hq.get("props")),
                    hq.get("layered") and not hq.get("still") and (hq.get("nAnim") or 0) >= 4 and set(hq.get("props") or ["x"]) <= {"transform", "opacity"} and hq.get("filter") is False, hq)
                chk("[%s] (H) Customize's banner page has its tile (%s)" % (cls, hq.get("inCustomize")), hq.get("inCustomize") == 1, hq)
            # ---- (J) 384.133: Supernova's rewards COUNT towards the ultimate in both classes (the owner reversed the "left out while the
            # rank is out of reach" default: the academy's Supernova stays at 25 badges with 24 units, so its Astral waits for new units)
            if wanted("J"):
                jq = pg.evaluate("""()=>{ try{
                    const d = bannerDef('titan_rank'); if(!d) return { none: true };
                    const out = { rule: TIER_UNLOCKS.titan.badges, units: badgeCaseUnits(BADGE_CASES[0]).length };
                    const s = JSON.stringify(store);
                    const have0 = d.have; d.have = () => 0; const u0 = ultimateProgress(); d.have = () => d.need; const u1 = ultimateProgress(); d.have = have0;
                    out.bannerDelta = [u1.have - u0.have, u1.need - u0.need];
                    out.note = ultimateProgress().note;
                    out.need25 = ultimateProgress().need;
                    const keep = TIER_UNLOCKS.titan.badges; TIER_UNLOCKS.titan.badges = 1; out.needLow = ultimateProgress().need; TIER_UNLOCKS.titan.badges = keep;
                    out.titanItems = [AVATAR_CHARACTERS.filter(c => c.unlock === 'titan' && !c.retired).length, BANNERS.filter(b => b.rank === 'titan').length, ACCENTS.filter(a => a === 'titan' && !!TIER_UNLOCKS[a]).length];
                    out.ruleAfter = TIER_UNLOCKS.titan.badges;
                    out.noFn = typeof supernovaOutOfReach;
                    applyLoadedData(JSON.parse(s));
                    return out; }catch(e){ return { err: String(e) }; } }""")
                chk("[%s] (J) Supernova's banner is in the ultimate's count: holding it moves the count by one, the need is unchanged (%s)" % (cls, jq.get("bannerDelta")),
                    jq.get("bannerDelta") == [1, 0], jq)
                chk("[%s] (J) the need is the same whatever the rank's badge rule is (%s at %s badges / %s units, %s at 1) and its note does not say Supernova is left out (%r)" % (cls, jq.get("need25"), jq.get("rule"), jq.get("units"), jq.get("needLow"), jq.get("note")),
                    jq.get("need25") == jq.get("needLow") and "not counted" not in (jq.get("note") or "") and jq.get("noFn") == "undefined", jq)
                chk("[%s] (J) Supernova's character, banner and theme are all counted (%s) and its badge rule is untouched (%s)" % (cls, jq.get("titanItems"), jq.get("ruleAfter")),
                    all(x >= 1 for x in (jq.get("titanItems") or [0])) and jq.get("ruleAfter") == jq.get("rule") and (cls == "ifc" or jq.get("rule") == 25), jq)
            # (J4) derived from what Supernova hands over, read through the app's own functions (nothing mocked but the rank the account
            # is asked as): at Supernova the ultimate's count goes up by Supernova's character, banner and theme, the need does not move,
            # and Fire Code's Completionist (it counts the rank) rises with it; Mastery's five gold rims are the five tracks and never held Supernova. A 25th academy unit joins by itself:
            # the badge rule stays 25, the academy has 24 units today so Supernova is out of reach, and one more unit with its badge makes it
            # reachable with no change to the rule or to the count.
            if wanted("J"):
                j4 = pg.evaluate("""()=>{ try{
                    const s = JSON.stringify(store), out = {};
                    const saveStand = [rankOfStandIn, rankUpView]; rankOfStandIn = undefined; rankUpView = null;   /* the real rank rule, not a scene's view */
                    const was = JSON.stringify(TIER_UNLOCKS.titan), comp = () => { try{ return completionistProgress(true).have; }catch(e){ return null; } };
                    /* the account is asked as under the rank's rule (the same rule the app reads: level and badges), once out of reach and once met */
                    TIER_UNLOCKS.titan.level = 9999; TIER_UNLOCKS.titan.badges = 9999; delete TIER_UNLOCKS.titan.mysteryStars; const u0 = ultimateProgress(); const c0 = comp();
                    TIER_UNLOCKS.titan.level = 0; TIER_UNLOCKS.titan.badges = 0; const u1 = ultimateProgress(); const c1 = comp();
                    Object.keys(TIER_UNLOCKS.titan).forEach(k => delete TIER_UNLOCKS.titan[k]); Object.assign(TIER_UNLOCKS.titan, JSON.parse(was));
                    rankOfStandIn = saveStand[0]; rankUpView = saveStand[1];
                    out.have = [u0.have, u1.have]; out.need = [u0.need, u1.need];
                    out.titanItems = AVATAR_CHARACTERS.filter(c => c.unlock === 'titan' && !c.retired).length + BANNERS.filter(b => b.rank === 'titan').length + ACCENTS.filter(a => a === 'titan' && !!TIER_UNLOCKS[a]).length;
                    out.comp = [c0, c1];
                    const units = classTopics().slice(), rule = TIER_UNLOCKS.titan.badges;
                    out.units = units.length; out.rule = rule;
                    out.reachNow = rankOfStats(80, badgeCountOf({ unitPerfects: Object.fromEntries(units.map(u => [u, 1e6])) }), 99) === 'titan';
                    const real = window.classTopics; window.classTopics = () => real().concat(['A 25th unit (test)']);
                    out.reach25th = rankOfStats(80, badgeCountOf({ unitPerfects: Object.fromEntries(real().concat(['A 25th unit (test)']).map(u => [u, 1e6])) }), 99) === 'titan';
                    out.units25 = classTopics().length; window.classTopics = real;
                    out.ruleAfter = TIER_UNLOCKS.titan.badges;
                    applyLoadedData(JSON.parse(s));
                    return out; }catch(e){ return { err: String(e) }; } }""")
                d = (j4.get("have") or [0, 0]); n = (j4.get("need") or [0, 1])
                chk("[%s] (J) at Supernova the ultimate's count rises by exactly what Supernova hands over (%s -> %s, %s items), the need is unchanged (%s)" % (cls, d[0], d[1], j4.get("titanItems"), n),
                    d[1] - d[0] == j4.get("titanItems") and j4.get("titanItems", 0) >= 3 and n[0] == n[1], j4)
                cp = j4.get("comp") or [0, 0]
                chk("[%s] (J) Completionist (Fire Code only) counts Supernova too: its count rises by Supernova's items and the rank itself at Supernova (%s)" % (cls, cp),
                    (cls != "ifc") or (cp[0] is not None and cp[1] - cp[0] >= (j4.get("titanItems") or 99) + 1), j4)
                chk("[%s] (J) the badge rule stays %s: reachable with today's %s units = %s; with a 25th unit and its badge = %s, rule and count untouched" % (cls, j4.get("rule"), j4.get("units"), j4.get("reachNow"), j4.get("reach25th")),
                    j4.get("reach25th") is True and j4.get("reachNow") == (cls == "ifc") and j4.get("units25") == (j4.get("units") or 0) + 1 and j4.get("ruleAfter") == j4.get("rule"), j4)
            # ---- (I) 384.132: the worn rim on every plate, your own row at once, the rim cards' sentences
            if wanted("I"):
                # (384.136, changed on purpose: Madison, "Remove the rims") Profile, the person card and the Leaderboard draw no rim (store.rim set to a rim the old build held)
                iq = pg.evaluate("""async ()=>{ const W = ms => new Promise(r => setTimeout(r, ms)); try{
                    store.rim = 'ans'; document.querySelectorAll('.invite-overlay').forEach(o => o.remove());
                    showProfile(); await W(1500); const a = document.querySelectorAll('.lb-rim, .rim-ring').length;
                    showUnlockTracks(); await W(900); const b = document.querySelectorAll('.trk-rim, .rim-plate, .ulk-chip[data-filter="rim"]').length;
                    store.rim = ''; return [a, b]; }catch(e){ return String(e); } }""")
                chk("[%s] (I) no rim drawn on Profile, and no rim on the unlocks screen (%s)" % (cls, iq), iq == [0, 0], iq)

        if wanted("B"):
            real = arg("--real")
            for cls in ("academy", "ifc"):
                sets = shaped_set(ifc=(cls == "ifc"))
                if real: sets = sets + real_set(real, cls == "ifc")
                res = {}
                for tag, t_ in (("base", btext), ("this", text)):
                    a = account()
                    if cls == "ifc":
                        a2 = dict(a, classes=["academy", "ifc"]); fcs = account(ifc=True)
                        seed = {"progress": {CODE: a2, CODE + "__ifc": fcs}}; init = init_js(a2, fcs)
                    else:
                        seed = {"progress": {CODE: a}}; init = init_js(a)
                    ctx, pg, errs = page(br, t_, seed, init)
                    pg.wait_for_timeout(800)
                    res[tag] = pg.evaluate(HELD, sets)
                    ctx.close()
                lost, worse, n = [], [], 0
                ult_base = ult_here = 0
                # (follow-up) the one banner this build adds (Pennants, vrtop10; was Winner's Circle) joins the ultimate's "every banner": its count may
                # ask for exactly that many more items (the banners added since the baseline), and only an account short of 10 wins is
                # one further away. Nothing else may grow.
                added = None
                for i, (b_, t2) in enumerate(zip(res["base"], res["this"])):
                    if "err" in b_ or "err" in t2: lost.append((i, b_.get("err"), t2.get("err"))); continue
                    n += 1
                    for k_ in ("chars", "banners", "themes", "fx"):
                        miss = set(b_[k_]) - set(t2[k_])
                        if miss: lost.append((i, k_, sorted(miss)))
                    if b_.get("ult"): ult_base += 1
                    if t2.get("ult"): ult_here += 1
                    if b_.get("ult") and not t2.get("ult"): lost.append((i, "ULTIMATE", "held on the baseline, not here"))
                    added = t2.get("nBanners", 0) - b_.get("nBanners", 0)
                    newb = [x for x in t2["banners"] if x not in b_.get("allB", [])]   # held banners the baseline does not have
                    if t2["aNeed"] - b_["aNeed"] > added or (t2["aNeed"] - t2["aHave"]) - (b_["aNeed"] - b_["aHave"]) > added - len(newb):
                        worse.append((i, b_["aHave"], b_["aNeed"], t2["aHave"], t2["aNeed"], "wins %s" % t2.get("vrWins")))
                held_any = sum(len(x.get("chars", [])) + len(x.get("banners", [])) for x in res["this"] if "err" not in x)
                chk("[%s] (B) %d accounts (%s): nothing held on the baseline is lost here (%d characters and banners held)" % (cls, n, "real-shaped" + (" + real" if real else ""), held_any),
                    n == len(sets) and not lost and held_any > 0, lost[:5])
                chk("[%s] (B) Astral / the ultimate asks for nothing more than the banner added (%s more banner(s))" % (cls, added), not worse, worse[:5])
                grew = sorted({t2["aNeed"] - b_["aNeed"] for b_, t2 in zip(res["base"], res["this"]) if "err" not in b_ and "err" not in t2})
                # the same change for every account (nothing account-specific), exactly the one banner added, in BOTH classes
                # (384.133: the owner reversed decision 5 - Supernova's rewards count in the academy too, though its 25 badges are
                # out of reach with 24 units; the academy's Astral waits for the next units). (H) shows the banner moves the count by one.
                # (384.136, changed on purpose: Madison asked for the academy's "Full Case" banner) the academy adds two banners on this
                # baseline (Pennants and Full Case), Fire Code one (its Full Case banner was already there); the ultimate's "every
                # banner" asks for exactly those, the same for every account
                # (384.156, changed on purpose) on a 384.155 baseline: the five new rungs (Galaxy / Five Alarm, Night Owl / Night Watch,
                # Midnight Express / Night Run, Lighthouse / Lookout, Daybreak / Shift Change), in both classes
                # (384.157) read off the two builds, not typed: on the 384.156 baseline nothing is added (0), on 384.155 the five above
                want = added
                chk("[%s] (B) the ultimate's count changes the same for every account, by the new banners at most (%s; %s banner(s) added, %d expected)" % (cls, grew, added, want),
                    len(grew) == 1 and added == want and grew == [want], grew)
                chk("[%s] (B) nobody who holds the ultimate on the baseline loses it (%d hold it there, %d here)" % (cls, ult_base, ult_here),
                    ult_here >= ult_base and not any(x[1] == "ULTIMATE" for x in lost), [x for x in lost if x[1] == "ULTIMATE"])
                codes = [x.get("ut") for x in res["this"]]
                chk("[%s] (B) every account publishes a well-formed code" % cls, all(isinstance(c, str) and re.fullmatch(r"2-[0-9a-f]{20}-[0-9a-f]{4}", c) for c in codes), codes[:4])
        br.close()
    print("ALL PASS" if ok else "FAILED", flush=True)
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
