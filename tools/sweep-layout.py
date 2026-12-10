#!/usr/bin/env python3
"""Audit every screen, on every device, in every orientation, both ways in.

Nova is opened two quite different ways - added to the Home Screen, and from
a browser tab - and they do not lay out the same. A Home Screen app gets the
whole display and real safe-area insets (notch, status bar, home indicator);
a browser tab gets a shorter viewport with the browser's own chrome eating
the top and bottom and essentially no insets. A change can be correct in one
and broken in the other, and most of the bugs found in this app were exactly
that: invisible at 390x844 in a desktop browser, obvious on a real device.

So every combination is checked: each device, portrait and landscape, as an
installed app and as a browser tab - and, for an iPhone or iPad (build 384),
a third way: Safari's bars drawn OVER the page ("bars over"; see
ios_bars_over). Each context carries its device's own browser (user agent,
touch, screen size): Safari on an iPhone or iPad, Chrome or Samsung Internet
on Android, Chrome or Safari on a laptop. The iPhone's browser-tab chrome is
MEASURED off a frame of the reference phone in Safari 26 (ios_tab_chrome).

Chromium reports every env(safe-area-inset-*) as 0 and has no display-mode
emulation, so both are simulated - the insets by substituting real values
into a served copy (the same trick as tools/sim-safe-area.py), standalone by
patching navigator.standalone and the display-mode media query. The inset
figures and the browser-chrome heights below are modelled, not measured from
hardware; they are documented per device so they can be corrected rather than
guessed at again.

What it reports (only defects that would actually be visible):

  * horizontal page scroll
  * an element painting outside the viewport sideways
  * the primary button overlapping, or hidden behind, the bottom tab bar
  * the tab bar off-screen or below the fold
  * interactive controls colliding with the notch or the home indicator
  * uncaught JS errors (the blocked Firebase CDN is expected and ignored)

Elements in a hidden branch, or clipped by an ancestor's overflow, are
skipped - an oversized decorative glow inside overflow:hidden is not a bug,
and counting it buries the ones that are.

    python3 tools/sweep-layout.py              # the whole matrix
    python3 tools/sweep-layout.py --quick      # one representative per family
    python3 tools/sweep-layout.py --only iPad  # substring match on the label

Exits non-zero if anything fails.
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import argparse
import functools
import http.server
import io
import os
import re
import socket
import sys
import threading

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("playwright is not installed; this check needs it")

CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSET_RE = re.compile(r"env\(safe-area-inset-(top|bottom|left|right)(?:\s*,[^()]*)?\)")

# Browser chrome, in CSS px, taken off the viewport for a browser-tab run.
# iOS Safari's bars in portrait, less in landscape where it compacts; desktop
# browsers keep a tab strip plus an address bar.
# BUILD 384 - MEASURED, NOT GUESSED, for an iPhone in Safari 26: one frame of
# Madison's own Safari tab (Welcome, iPhone 17 Pro Max, 85% page zoom) puts the
# page between the status bar (62pt) and the floating toolbar, whose
# reservation is 97pt from the bottom edge - four elements on that screen land
# within 2px of a 518x938 CSS viewport starting 62pt down. So an iPhone's
# Safari tab takes its status bar plus 97pt (72 with a Home button, which has
# no indicator under the bar) in portrait; on its side, no status bar and the
# compact bar, 60pt. An iPad's tab loses the status bar and Safari's top bar,
# 74pt. These replace (110, 60) and (90, 90). ios_tab_chrome() below.
CHROME_H = {"ios-phone": (110, 60), "ios-tablet": (74, 74),
            "android": (56, 56), "desktop": (130, 130)}
# Samsung Internet keeps its address bar at the top AND a toolbar at the bottom
SAMSUNG_CHROME = (112, 100)


def ios_tab_chrome(platform, ins_p, orientation, zoom=1.0):
    """CSS px of an iPhone/iPad screen Safari 26 keeps for its own bars in a tab (the measured model above)."""
    if platform == "ios-tablet":
        return round(74 / zoom)
    if orientation == "landscape":
        return round(60 / zoom)
    top_pt = ins_p[0] * zoom          # the status bar, in points (the zoomed device's insets are in CSS px)
    bottom_pt = 97 if ins_p[2] else 72
    return round((top_pt + bottom_pt) / zoom)


# BUILD 384 - SAFARI'S BARS OVER THE PAGE. The other way Safari can lay a tab
# out (a minimised toolbar, other Tabs layouts, the iPad's bar, and what the
# brief for 384 described): the page is the whole screen, the safe-area insets
# are real, and Safari's floating toolbar is drawn OVER the page with no inset
# for it. The app detects this (safariBarsReading in index.html) and keeps its
# bars clear; this mode checks it, with the bars' modelled depth used as the
# audit's insets: an iPhone's status bar and 83pt of toolbar (60 with a Home
# button; 60 on its side), an iPad's 74pt top bar.
def ios_bars_over(platform, ins, orientation, w, h, zoom=1.0):
    """The bars Safari draws over the page, as audit insets in CSS px (ins: the device's own safe-area insets, CSS px)."""
    phone = platform == "ios-phone"
    face_id = max(w, h) * zoom >= 812 or ins[2] > 0
    z = lambda pt: round(pt / zoom)
    if not phone:
        return (max(ins[0], z(74)), ins[1], ins[2], ins[3])
    if orientation == "landscape":
        return (ins[0], ins[1], max(ins[2], z(60 if face_id else 48)), ins[3])
    return (max(ins[0], z(20)), ins[1], max(ins[2], z(83 if face_id else 60)), ins[3])


def zoom_of(name):
    """The page zoom a device entry is laid out at (the reference phone runs Safari's aA at 85%)."""
    return 0.85 if "@85%" in name else 1.0


UA = {
    "ios-phone": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1",
    # iPadOS Safari asks for desktop pages: a Mac user agent, told apart by its touch points
    "ios-tablet": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15",
    "android": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Mobile Safari/537.36",
    "samsung": "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0.0.0 Mobile Safari/537.36",
    "android-tablet": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    "desktop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    "mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15",
}
TOUCH_POINTS = "Object.defineProperty(navigator,'maxTouchPoints',{get:()=>5,configurable:true});"

# name, css w, css h (portrait), platform,
# portrait insets (top,right,bottom,left), landscape insets
# (384: the browser a device is swept in is the one its owner uses - a Galaxy's label names Samsung Internet or Chrome, a
# Mac's Safari - and the rumoured iPhone Fold is a foldable: a short wide cover screen and a near-square inner one, both
# MODELLED from the leaked panels (2088x1422 and 2713x1920 at 3x), not from a device.)
DEVICES = [
    ("iPhone SE (1st gen)",     320,  568, "ios-phone",  (20, 0, 0, 0),  (0, 0, 0, 0)),
    ("iPhone SE (2nd/3rd gen)", 375,  667, "ios-phone",  (20, 0, 0, 0),  (0, 0, 0, 0)),
    ("iPhone 13 mini",          375,  812, "ios-phone",  (50, 0, 34, 0), (0, 50, 21, 50)),
    ("iPhone 14 / 15 / 16",     393,  852, "ios-phone",  (59, 0, 34, 0), (0, 59, 21, 59)),
    ("iPhone 16 Pro / 17",      402,  874, "ios-phone",  (62, 0, 34, 0), (0, 62, 21, 62)),
    ("iPhone Air",              420,  912, "ios-phone",  (62, 0, 34, 0), (0, 62, 21, 62)),
    ("iPhone 16 Pro Max",       440,  956, "ios-phone",  (62, 0, 34, 0), (0, 62, 21, 62)),
    ("iPhone Fold cover (rumoured)", 474, 696, "ios-phone", (44, 0, 34, 0), (0, 44, 21, 44)),   # an iPhone's home indicator, 34/21
    ("iPhone Fold inner (rumoured)", 640, 904, "ios-tablet", (32, 0, 20, 0), (32, 0, 20, 0)),
    # THE REFERENCE PHONE AS IT IS ACTUALLY SET UP. Page zoom at ~85% lays
    # a 440pt screen out 518 CSS px wide, which was past every 512px phone
    # gate in the app - so eleven rounds of phone fixes never reached the
    # one phone they were for, and this matrix, which only knew 440, could
    # not see it. Insets scale with the zoom like everything else.
    ("iPhone 17 Pro Max @85% zoom", 518, 1125, "ios-phone", (73, 0, 40, 0), (0, 73, 25, 73)),
    ("iPad mini (6th gen)",     744, 1133, "ios-tablet", (24, 0, 20, 0), (24, 0, 20, 0)),
    ("iPad mini (home button)", 768, 1024, "ios-tablet", (20, 0, 0, 0),  (20, 0, 0, 0)),
    ("iPad 10.2\"",             810, 1080, "ios-tablet", (24, 0, 20, 0), (24, 0, 20, 0)),
    ("iPad Air / iPad 10th",    820, 1180, "ios-tablet", (24, 0, 20, 0), (24, 0, 20, 0)),
    ("iPad Pro 11\"",           834, 1194, "ios-tablet", (24, 0, 20, 0), (24, 0, 20, 0)),
    ("iPad Pro 12.9\"",        1024, 1366, "ios-tablet", (24, 0, 20, 0), (24, 0, 20, 0)),
    ("iPad Pro 13\" (M4)",     1032, 1376, "ios-tablet", (24, 0, 20, 0), (24, 0, 20, 0)),
    ("Android phone",           360,  800, "android",    (24, 0, 24, 0), (0, 24, 24, 24)),
    ("Galaxy S24 / S25 (Samsung Internet)", 384, 832, "android", (24, 0, 24, 0), (0, 24, 24, 24)),
    ("Galaxy S24+ / S25 Ultra (Chrome)",    412, 915, "android", (24, 0, 24, 0), (0, 24, 24, 24)),
    ("Galaxy Z Fold cover (Chrome)",        344, 882, "android", (24, 0, 24, 0), (0, 24, 24, 24)),
    ("Galaxy Z Fold inner (Samsung Internet)", 673, 841, "android", (24, 0, 24, 0), (24, 0, 24, 0)),
    ("Galaxy Z Fold7 inner (Chrome)",       884, 1104, "android", (24, 0, 24, 0), (24, 0, 24, 0)),
    ("Android tablet",          800, 1280, "android",    (24, 0, 24, 0), (24, 0, 24, 0)),
    ("Dell Latitude",          1366,  768, "desktop",    (0, 0, 0, 0),   (0, 0, 0, 0)),
    ("Windows laptop 1536x864", 1536, 864, "desktop",    (0, 0, 0, 0),   (0, 0, 0, 0)),
    ("MacBook Pro 14-inch (Safari)", 1512, 982, "desktop", (0, 0, 0, 0),   (0, 0, 0, 0)),
    ("MacBook Pro 16-inch",    1728, 1117, "desktop",    (0, 0, 0, 0),   (0, 0, 0, 0)),
    ("Dell Latitude FHD",      1920, 1080, "desktop",    (0, 0, 0, 0),   (0, 0, 0, 0)),
    ("MacBook Air (Safari)",   1440,  900, "desktop",    (0, 0, 0, 0),   (0, 0, 0, 0)),
    ("small laptop",           1280,  800, "desktop",    (0, 0, 0, 0),   (0, 0, 0, 0)),
    ("external display",       2560, 1440, "desktop",    (0, 0, 0, 0),   (0, 0, 0, 0)),
]


def ua_for(name, platform, w, h):
    if platform == "android":
        if "Samsung" in name:
            return UA["samsung"]
        return UA["android"] if min(w, h) < 600 else UA["android-tablet"]
    if platform == "desktop":
        return UA["mac"] if "Safari" in name else UA["desktop"]
    return UA[platform]

QUICK = {"iPhone 14 / 15 / 16", "iPad Pro 11\"", "iPad mini (6th gen)", "Dell Latitude"}

# Every screen that can be mounted cold, which is 26 of the app's 44 - not
# the 6 this started with. That gap is why a regression that left EVERY
# onboarding screen bunched at the top with dead space below it sailed
# through a sweep reporting 62/62 clean: none of those screens was in it.
# A screen that needs run state to mount (showBankProblems, showAnswerReview)
# or renders nothing on its own (showGeneratingProfile) is left out; anything
# else that can be called with no arguments belongs here.
SCREENS = [
    # onboarding, in the order someone actually meets it
    # (384) the first-visit page a shared link lands on, before Welcome
    "showGetStarted",
    # (384.23) the page a phone in a tab with no account is held on (add Nova to the Home Screen), and the one an in-app browser sees
    "showInstallFirst({device:'apple',inapp:false})", "showInstallFirst({device:'apple',inapp:true})", "showInstallFirst({device:'android',inapp:false})",
    # (384.36) what its button opens (the video, the final state, the help page)
    "showInstallFirst({device:'apple',view:'video'})", "showInstallFirst({device:'apple',view:'done'})", "showInstallFirst({device:'apple',view:'help'})",
    "showInstallFirst({device:'android',view:'video'})", "showInstallFirst({device:'android',view:'help'})",
    "showWelcome", "showSignUpCheck", "showWelcomeIntro", "showWelcomeNamePrompt",
    "showWelcomeCharacterPrompt", "showWelcomeCodeEntry", "showWelcomeCodeReveal",
    # the everyday screens
    "showHome", "showAppearance", "showProfile", "showRankings",
    # Profile is two tabs and Ranks is two more (its own bottom tab from
    # build 219), and only the tab a screen opens on is laid out by a
    # bare call. The Badges case in particular is a sixteen tile grid the
    # sweep would otherwise never look at.
    "showProfile('stats')",
    "showRanksScreen", "showRanksScreen('badges')",
    "showLeaderboard", "showSetup", "showModeSelect", "showClassSelection",
    # Customize is a summary and a page per thing you wear (build 315);
    # a bare call lays out only the summary.
    "showCustomize", "showCustomize('character')", "showCustomize('banner')",
    "showCustomize('theme')", "showCustomize('fx')",
    "showCalendar", "showFriends", "showTestReviewList",
    # build 323: the Calendar is a bar tab of its own (showCalendar lands
    # on it too), and Settings is Profile's third tab (showAppearance)
    "showCalendarTab", "showProfile('settings')",
    # the rest
    "showInstallGuide", "showInstallPlatformPicker", "showResetWarning",
    "showReleaseHistory",   # (showWhatsNew left sign-up and the app in build 327)
    # (384.106) Settings > Software Update (the check starts as it opens; audited in its first state, the gate has the rest)
    "showSoftwareUpdate",
    # build 384: the end of sign-up's Add to Home Screen sheet, each of its three choices (over the screen before;
    # each call replaces the last, and the next screen takes it away)
    "showHomeScreenSheet({from:'settings',device:'apple'})", "showHomeScreenSheet({from:'settings',device:'android'})",
    "showHomeScreenSheet({from:'settings',device:'computer'})",
    # (showSoundTest, the hidden sound test page, came out in build 325)
    "showVirtualRoomChoice", "showVirtualRoomSetup",
    # The end of a run (build 315). It needs a run behind it, which is why
    # it was never here - so RESULTS_STAGE puts a real one through
    # summarize(): three whole units with two missed (every card, the unit
    # rows, Continue to review), and a retake (the long "Re-run the full
    # test" beside Main menu). Last, because a run changes the account.
    # (384) and a drill's question itself, with its top bar and Next, before them
    "__sweepQuestion()",
    "__sweepResults('drill')", "__sweepResults('retake')",
    # (384.103) the whole test's review (Review test), opened from a 100%'s results by its own button
    "__sweepResults('testreview')",
]

# Reached only from Welcome, and only before the account exists.
ONBOARDING_SCREENS = {
    "showGetStarted", "showInstallFirst({device:'apple',inapp:false})", "showInstallFirst({device:'apple',inapp:true})", "showInstallFirst({device:'android',inapp:false})",
    "showInstallFirst({device:'apple',view:'video'})", "showInstallFirst({device:'apple',view:'done'})", "showInstallFirst({device:'apple',view:'help'})",
    "showInstallFirst({device:'android',view:'video'})", "showInstallFirst({device:'android',view:'help'})",
    "showWelcome", "showSignUpCheck", "showWelcomeIntro", "showClassSelection",
    "showWelcomeNamePrompt", "showWelcomeCharacterPrompt",
    "showWelcomeCodeEntry", "showWelcomeCodeReveal",
}

# Deliberately a USED account, not a blank one. With empty stats every
# populated screen - Profile, Rewards, the Leaderboard, the calendar, the
# review list, test history - renders its empty state, so the sweep was
# checking the layout of "nothing here yet" on half the app. Real points,
# a streak, test history and study log make those screens render the
# content people actually see.
SEED = """try{
 localStorage.setItem('class26e.synccode','ABCD-2345');
 var today = new Date(); var day = function(d){
   var t = new Date(today); t.setDate(t.getDate() - d);
   return t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0');
 };
 var log = {}; for(var i=0;i<24;i++){ log[day(i)] = (600 + i*37) * 1000; }
 // The shape recordTestPlay() actually writes, with the longest real unit
 // names in it. The old fixture used date/seconds/score and no label, so
 // the review row rendered "undefined" with a one-bit meta line - and the
 // sweep passed that screen on a 320px phone while a real account's meta
 // line ran 52px past the panel. A width-sensitive screen needs a seed
 // whose strings are the length real ones are.
 var histUnits = [['Identity Crimes'],
   ['Penal Code','Code of Criminal Procedure and Bill of Rights'],
   ['Fitness, Wellness, and Stress Management','Multiculturalism and Human Relations',
    'Arrest, Search, and Seizure','Victims of Crime','Racial Profiling']];
 var hist = []; for(var j=0;j<9;j++){ var hu = histUnits[j%3];
   hist.push({ label: hu.length === 1 ? hu[0] : hu.length + ' units \u2014 Drill',
   units: hu.slice(), mode: ['drill','exam','game'][j%3],
   pct: 60 + j*4, elapsedMs: (900 + j*137) * 1000, playedAt: Date.now() - j*2*86400000,
   date: day(j*2), score: 12 + j, total: 20, seconds: 300 + j*20 }); }
 localStorage.setItem('class26e.freshstart','1');localStorage.setItem('class26e.frame.ok','go-live-1');localStorage.setItem('class26e.intro.seen','9');localStorage.setItem('class26e.unithold.tip','1');localStorage.setItem('class26e.penal55124.seen','1');localStorage.setItem('class26e.penal124256.seen','1');localStorage.setItem('class26e.penal256578.seen','1');
 localStorage.setItem('class26e.drill.v1', JSON.stringify({name:'T',firstName:'Madison',avatarChar:'a',
   stats:{},testStats:{},studyLog:log,testHistory:hist,onboardingComplete:true,
   lifetime:{answered:840,correct:712,drillPlays:22,examPlays:9,gamePlays:6,perfectTests:3,
             currentStreak:11,longestStreak:17,points:6400},
   leaderboardOptIn:true,
   tourRev:99,rankMapFx244:true,seenProfileTour:true,seenSettingsTour:true,
   seenRewardsTour:true,seenHomeTour:true,seenLadderTour:true,
   theme:{mode:'dark',accent:'ink',layout:'modern'}}));}catch(e){}"""

STANDALONE = """
Object.defineProperty(navigator,'standalone',{get:()=>true,configurable:true});
(function(){ const mm = window.matchMedia.bind(window);
  window.matchMedia = q => /display-mode:\\s*standalone/.test(q)
    ? {matches:true, media:q, addListener(){}, removeListener(){},
       addEventListener(){}, removeEventListener(){}, onchange:null, dispatchEvent(){return false;}}
    : mm(q); })();"""

# A real run through summarize(), at once (reduce motion), for the results
# entries in SCREENS. Defined before the page's own scripts; it reads their
# globals only when it is called.
RESULTS_STAGE = """
window.__sweepResults = function(kind){
  theme.reduceMotion = true; theme.muteBanners = true;
  const units = ['Identity Crimes', 'Racial Profiling', 'Victims of Crime'], retake = kind === 'retake', review = kind === 'testreview';
  cfg.mode = 'drill'; cfg.source = 'all'; cfg.units = units.slice(); cfg.size = 0;
  order = QUESTIONS.map((q, i) => i).filter(i => units.indexOf((QUESTIONS[i].topic || '').trim()) >= 0 && inWholeUnit(QUESTIONS[i]));
  if(retake) order = order.slice(0, 3);
  runTrackable = !retake; timedOut = false; runMode = 'drill'; runLabel = retake ? 'Missed questions' : null; isMissedRetake = retake;
  practiceTestMinutes = null; inVirtualRoom = false; attempts = {}; picked = {}; timedOutSet = {};
  try{ firstPick = {}; }catch(e){}
  order.forEach((qi, k) => { const oo = optionOrder(qi), r = oo.indexOf(QUESTIONS[qi].answer), miss = !review && (k === 1 || k === 4);
    attempts[qi] = miss ? 2 : 1; picked[qi] = miss ? (r + 1) % oo.length : r; try{ if(miss) firstPick[qi] = (r + 1) % oo.length; }catch(e){} });
  runStartTime = Date.now() - order.length * 7000; testInProgress = true; pos = order.length - 1;
  summarize();
  /* (384.103) a 100%: its review button, pressed once its row is armed (a press before then is refused, as a finger's is) */
  if(review){ const go = () => { const b = document.querySelector('#stage .rs-final .rs-testreview-go'), row = b && b.closest('.rs-final');
    if(b && !row.classList.contains('rs-unarmed') && Date.now() > rsTapGuardUntil){ b.click(); return; } setTimeout(go, 100); }; go(); }
};
window.__sweepQuestion = function(){
  theme.reduceMotion = true; theme.muteBanners = true;
  const unit = 'Identity Crimes';
  cfg.mode = 'drill'; cfg.source = 'all'; cfg.units = [unit]; cfg.size = 0;
  beginRun(QUESTIONS.map((q, i) => i).filter(i => (QUESTIONS[i].topic || '').trim() === unit && inWholeUnit(QUESTIONS[i])));
};"""

EXPECTED_ERRORS = ("firebase", "firestore", "gstatic", "Failed to fetch", "net::")

AUDIT = """(inset) => {
  const vw = innerWidth, vh = innerHeight, problems = [];
  if (document.documentElement.scrollWidth > vw + 1)
    problems.push(`horizontal page scroll (${document.documentElement.scrollWidth} > ${vw})`);
  const buried = el => { let p = el;
    while (p && p !== document.body) { const s = getComputedStyle(p);
      if (s.display==='none'||s.visibility==='hidden'||s.opacity==='0') return true;
      p = p.parentElement; } return false; };
  const clipped = el => { let p = el.parentElement;
    while (p && p !== document.documentElement) { const s = getComputedStyle(p);
      if (s.overflow!=='visible'||s.overflowX!=='visible') return true;
      p = p.parentElement; } return false; };
  const name = el => (el.className||el.tagName).toString().split(' ')[0] || el.tagName;

  document.querySelectorAll('.wrap *, .bottomtabs, .bottomtabs *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return;
    if (r.right <= vw + 1.5 && r.left >= -1.5) return;
    if (buried(el) || clipped(el)) return;
    problems.push(`${name(el)} painted outside the viewport (${Math.round(r.left)}..${Math.round(r.right)} of ${vw})`);
  });

  const btn = document.querySelector('#nextbtn,.next.playbtn:not(.radio-go)');   /* (384.165) a study-set card's Start scrolls with the units; it is not the screen's primary */
  const tabs = document.querySelector('.bottomtabs');
  if (btn && tabs && !buried(tabs)) {
    const a = btn.getBoundingClientRect(), b = tabs.getBoundingClientRect();
    if (a.bottom > b.top + 1 && a.right > b.left && a.left < b.right)
      problems.push(`primary button is behind the tab bar by ${Math.round(a.bottom-b.top)}px`);
  }
  /* Outside the tab-bar branch, which is where this check used to live -
     and that was a real hole: every onboarding screen hides the tab bar,
     so none of them was ever checked for its button being off the bottom
     of the screen at all. Unreachable is the defect, not below the fold:
     a long screen that scrolls to its button is working as intended, so
     this only fires when the page CANNOT scroll far enough to bring it
     into view. */
  if (btn && !buried(btn)) {
    const a = btn.getBoundingClientRect();
    const canScroll = document.documentElement.scrollHeight > vh + 1;
    const reachable = canScroll
      && a.bottom + window.scrollY <= document.documentElement.scrollHeight + 1;
    if (a.bottom > vh + 1 && !reachable)
      problems.push(`primary button is below the fold by ${Math.round(a.bottom-vh)}px and the page cannot scroll to it`);
  }
  if (tabs && !buried(tabs)) {
    const b = tabs.getBoundingClientRect();
    if (b.bottom > vh + 1) problems.push(`tab bar below the fold by ${Math.round(b.bottom-vh)}px` +
      ` [tf ${getComputedStyle(tabs).transform.slice(0, 40)}; body ${String(document.body.className).slice(0, 80)}; scene ${[...document.querySelectorAll('.rs-spot, .unlock-spotlight, [id$="-cutscene"], .scene-bridge, .ul-spot')].map(e => e.id || e.className).join(',').slice(0, 60)}]`);
    if (b.right > vw + 1 || b.left < -1)
      problems.push(`tab bar off-screen sideways (${Math.round(b.left)}..${Math.round(b.right)} of ${vw})`);
  }

  /* Anything you have to read or tap must clear the notch, the status bar
     and the home indicator. Backgrounds are SUPPOSED to run underneath all
     three, so only controls and text count here.
     Two distinctions that matter, and got this wrong the first time:
     only what is actually ON SCREEN counts - an element 400px down a
     scrollable page is below the fold, not under the home indicator - and
     for the BOTTOM inset only pinned UI counts, because in-flow content
     scrolling past the home indicator is how scrolling works. The top and
     side insets apply to everything visible: the audit resets the scroll
     first, so at rest nothing should sit under the status bar, and
     horizontal insets do not move with scrolling at all. */
  if (inset.top || inset.bottom || inset.left || inset.right) {
    const pinned = el => { let p = el;
      while (p && p !== document.body) { const s = getComputedStyle(p);
        if (s.position === 'fixed' || s.position === 'sticky') return true;
        p = p.parentElement; } return false; };
    const live = '.wrap button, .wrap a, .wrap input, .wrap select, .wrap textarea,'
               + '.wrap h1, .wrap h2, .wrap p, .bottomtab';
    document.querySelectorAll(live).forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) return;
      if (r.bottom <= 0 || r.top >= vh) return;
      if (buried(el) || clipped(el)) return;
      if (!el.textContent.trim() && !el.matches('input,select,textarea')) return;
      /* Against the CONTENT box, not the border box. A full-bleed bar
         pinned to the bottom edge is supposed to reach the edge - that is
         what makes it full-bleed - and it clears the home indicator with
         padding, not by stopping short. Measuring the border box called
         every such bar a bug and would have trained us to ignore this
         check. What actually matters is where the text and controls land. */
      const cs = getComputedStyle(el);
      const padT = parseFloat(cs.paddingTop) || 0;
      const padB = parseFloat(cs.paddingBottom) || 0;
      const padL = parseFloat(cs.paddingLeft) || 0;
      const padR = parseFloat(cs.paddingRight) || 0;
      if (inset.top && r.top + padT < inset.top - 0.5)
        problems.push(`${name(el)} under the status bar / notch (content top ${Math.round(r.top + padT)} < ${inset.top})`);
      /* MOVED IN 327z15 round 50: the floating tab bar sits 22px off the
         bottom over the indicator's zone, as iOS 26's own tab bars do (asked
         for, with screenshots). Its tabs may enter the inset but must clear
         the indicator itself: a ~5px pill 8px off the bottom, so 21px with
         its margin. Everything else still keeps out of the whole inset. */
      /* (384) except under Safari's toolbar ("bars over" mode, inset.bars): nothing pinned may enter it, the bar's tabs included */
      const floor = (el.matches('.bottomtab') && !inset.bars) ? vh - Math.min(inset.bottom, 21) : vh - inset.bottom;
      if (inset.bottom && pinned(el) && r.bottom - padB > floor + 0.5)
        problems.push(`pinned ${name(el)} under ${inset.bars ? "Safari's toolbar" : 'the home indicator'} (content bottom ${Math.round(r.bottom - padB)} > ${floor})`);
      if (inset.left && r.left + padL < inset.left - 0.5)
        problems.push(`${name(el)} under the left inset (content ${Math.round(r.left + padL)} < ${inset.left})`);
      if (inset.right && r.right - padR > vw - inset.right + 0.5)
        problems.push(`${name(el)} under the right inset (content ${Math.round(r.right - padR)} > ${vw - inset.right})`);
    });
  }
  return [...new Set(problems)];
}"""


def patched_html(insets):
    src = io.open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    top, right, bottom, left = insets
    values = {"top": f"{top}px", "right": f"{right}px", "bottom": f"{bottom}px", "left": f"{left}px"}
    return INSET_RE.sub(lambda m: values[m.group(1)], src)


def serve():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}/index.html"


def combinations(devices):
    """(name, orientation, mode, vw, vh, page insets, audit insets, platform, screen w x h)"""
    for name, w, h, platform, ins_p, ins_l in devices:
        ios = platform.startswith("ios")
        modes = ("browser",) if platform == "desktop" else (("home screen", "browser", "bars over") if ios else ("home screen", "browser"))
        zoom = zoom_of(name)
        scr = (round(w * zoom), round(h * zoom))
        for orientation in ("portrait", "landscape"):
            vw, vh = (w, h) if orientation == "portrait" else (h, w)
            insets = ins_p if orientation == "portrait" else ins_l
            for mode in modes:
                if mode == "browser":
                    if ios:
                        chrome = ios_tab_chrome(platform, ins_p, orientation, zoom)
                    elif "Samsung Internet" in name:
                        chrome = SAMSUNG_CHROME[0 if orientation == "portrait" else 1]
                    else:
                        chrome = CHROME_H[platform][0 if orientation == "portrait" else 1]
                    yield name, orientation, mode, vw, max(320, vh - chrome), (0, 0, 0, 0), (0, 0, 0, 0), platform, scr
                elif mode == "bars over":
                    # A Home-button iPhone on its side has no inset at all: a page cannot tell it runs under a bar there
                    # (and Safari hides its bars on such a phone turned sideways), so that one is not modelled.
                    if not any(insets):
                        continue
                    yield name, orientation, mode, vw, vh, insets, ios_bars_over(platform, insets, orientation, w, h, zoom), platform, scr
                else:
                    yield name, orientation, mode, vw, vh, insets, insets, platform, scr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="substring of the device label")
    ap.add_argument("--quick", action="store_true", help="one representative per family")
    ap.add_argument("--verbose", action="store_true", help="print every passing combination")
    # A Supernova account's Home (orange rings) is only drawn once the account has reached Supernova,
    # which the seed has not - so a sweep of it has to ask for it.
    ap.add_argument("--supernova", action="store_true", help="seed the account as having reached Supernova (Home's orange rings)")
    args = ap.parse_args()
    seed = SEED.replace("leaderboardOptIn:true,", "leaderboardOptIn:true,supernovaAchieved:true,") if args.supernova else SEED
    if args.supernova:
        assert seed != SEED, "the seed no longer has the line --supernova edits"

    devices = DEVICES
    if args.quick:
        devices = [d for d in devices if d[0] in QUICK]
    if args.only:
        devices = [d for d in devices if args.only.lower() in d[0].lower()]
    if not devices:
        sys.exit(f"no device matches {args.only!r}")

    combos = list(combinations(devices))
    srv, url = serve()
    failures = 0
    cache = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROME)
            for label, orientation, mode, vw, vh, insets, audit_insets, platform, scr in combos:
                # (384) the device's own browser: its user agent, touch on a phone or tablet, and its screen
                # (the app reads screen against the viewport to see the page zoom and Safari's bars)
                touch = platform != "desktop"
                ctx = browser.new_context(viewport={"width": vw, "height": vh}, screen={"width": scr[0], "height": scr[1]},
                                          user_agent=ua_for(label, platform, vw, vh), has_touch=touch, is_mobile=touch)
                ctx.add_init_script(seed)
                ctx.add_init_script(RESULTS_STAGE)
                if platform == "ios-tablet":
                    ctx.add_init_script(TOUCH_POINTS)
                if mode == "home screen":
                    ctx.add_init_script(STANDALONE)
                page = ctx.new_page()
                if any(insets):
                    if insets not in cache:
                        cache[insets] = patched_html(insets)
                    body = cache[insets]
                    # the handler is called with (route, request); binding the
                    # body as a third default keeps request out of the way
                    page.route("**/index.html", lambda route, request, b=body: route.fulfill(
                        status=200, headers={"content-type": "text/html; charset=utf-8"}, body=b))
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)[:160]))
                page.goto(url)
                page.wait_for_timeout(2600)
                page.evaluate("document.getElementById('splashscreen')?.remove()")
                # 329: the fixture owes a character, and its unlock spotlight is a scene - the tab bar
                # slides out for it (by design), so it came up over a screen now and then and read as
                # "tab bar below the fold". Owed unlocks are marked shown first, as check-fixes does.
                page.evaluate("()=>{ try{ const u=pendingHomeUnlocks(); markUnlocksShown(u.chars,u.banners,u.fx); }catch(e){} try{ homeUnlocksOwed=()=>false; }catch(e){} document.querySelectorAll('.rs-spot').forEach(n=>n.remove()); document.body.classList.remove('cutscene-focus'); }")
                # what the page must keep clear of: its own insets, or Safari's bars over it ("bars over")
                ins = {"top": audit_insets[0], "right": audit_insets[1], "bottom": audit_insets[2], "left": audit_insets[3],
                       "bars": mode == "bars over"}
                found = {}
                if mode == "bars over" and not page.evaluate("document.documentElement.classList.contains('safari-bars-over')"):
                    found["(bars)"] = ["the app did not see Safari's bars over the page (html.safari-bars-over is off)"]
                for fn in SCREENS:
                    try:
                        # An entry may carry arguments ("showProfile('badges')"),
                        # so the existence check has to look at the name alone.
                        fname = fn.split("(")[0]
                        if not page.evaluate(f"typeof {fname}==='function'"):
                            found[fn] = [f"{fn} is not defined"]
                            continue
                        # An onboarding screen is only ever reached with the
                        # tab bar already hidden - showWelcome() is what hides
                        # it, by hiding the nav buttons the bar derives its
                        # visibility from. Mounting one cold against the seeded
                        # (finished) account left the bar up, which both put a
                        # bar on screens that never have one and swapped
                        # --panel-reserve from 5.5rem to 9rem, shortening every
                        # onboarding panel. Walking in through Welcome first is
                        # what the app itself does.
                        if fn in ONBOARDING_SCREENS:
                            page.evaluate("showWelcome();")
                            page.wait_for_timeout(120)
                        call = fn if fn.endswith(")") else fn + "()"
                        page.evaluate(f"{call}; scrollTo(0,0);")
                        page.wait_for_timeout(300)
                        if fn == "__sweepQuestion()":
                            # a run puts up its loading screen first; the question is what is audited
                            page.wait_for_function("!!document.querySelector('.qpanel .choice')", timeout=8000)
                            page.evaluate("scrollTo(0,0)")
                            page.wait_for_timeout(400)
                        if fn == "__sweepResults('testreview')":
                            # (384.103) the results come first; the review their button opens is what is audited
                            page.wait_for_function("!!document.querySelector('#stage .rs-testreview')", timeout=8000)
                            page.evaluate("scrollTo(0,0)")
                            page.wait_for_timeout(400)
                        hits = page.evaluate(AUDIT, ins)
                        if hits:
                            found[fn] = hits
                    except Exception as exc:
                        found[fn] = [f"threw: {str(exc)[:80]}"]
                real = [e for e in errors if not any(k in e for k in EXPECTED_ERRORS)]
                if real:
                    found["(console)"] = real[:3]
                tag = f"{label}, {orientation}, {mode} ({vw}x{vh})"
                if found:
                    failures += 1
                    print(f"FAIL  {tag}")
                    for fn, hits in found.items():
                        for hit in hits[:4]:
                            print(f"        {fn}: {hit}")
                elif args.verbose:
                    print(f"ok    {tag}")
                ctx.close()
            browser.close()
    finally:
        srv.shutdown()

    print()
    print(f"{len(combos)-failures}/{len(combos)} combinations clean "
          f"({len(devices)} devices x orientation x launch mode)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
