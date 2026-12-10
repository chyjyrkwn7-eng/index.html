# Retired features

Features taken out of the app on purpose, kept here so each one can be
put back **exactly as it was**. Nothing in this folder is loaded by the
app; GitHub Pages serves it, but nothing links to it.

| Feature | Retired in | Removed by commit | Notes |
|---|---|---|---|
| Game mode | build 283 | `148456e`, then its banners `5006899` (284) | [game-mode.md](game-mode.md) |
| Practice Test | build 283 | `ca1e133` | [practice-test.md](practice-test.md) |
| The cracked planet (crack stages, Supernova scar, fracture and wreck scenes, the story lines) | build 337 | the commit "Remove the cracked planet completely" | [cracked-planet.md](cracked-planet.md) |
| The Virtual Room's points results screen ("Ranked by total score", pts) | build 384 r8 | `ca4c46d` | [vr-points-results.md](vr-points-results.md) |
| The display test (`?diag`, Settings > Advanced > Troubleshooting) and its switches; a diagnostic, not a feature | build 384.105 | `b6c0b68` | [display-test.md](display-test.md) |
| The police academy's unit badges as raised pins, first set (never shipped; 384.136 drew a new set, this folder keeps the reverted drawings only) | build 384.121 follow-up (claude/b384-badges2) | the commit "384.121 follow-up: the police academy's badges back to main's" | [academy-pins/academy-pins.md](academy-pins/academy-pins.md) |
| Fire Code's prestige (three prestiges: characters, banners, emblems beside names, the Prestige screen and ceremony, Virtual Room emblems; never shipped) | build 384.135 (claude/b384-prog) | `1070cec` "Remove Fire Code prestige completely" | [prestige/prestige.md](prestige/prestige.md) |
| The Sgt interview study set (one account's Fire Code card, 408 hand-picked questions) | build 384.165 | the 384.165 commit; last present in `101437b` (gate `tools/check-b384-sgt.py` there) | removed on the owner's request, nothing to restore beyond that commit |

Both were taken out on 2026-10-02 because almost nobody used them.
Counted from the live data on the day: Drill had 282 runs from 35
people, Exam 38 runs from 10 people, Game **1** run. The Practice Test
was thought to be something people would not want until the very end of
the course.

## Bringing one back

Each feature was removed in **its own commit that touches only
`index.html`**, so the first route is one command:

```
git revert 5006899      # Game mode's banners (build 284) - first
git revert 148456e      # Game mode
git revert ca1e133      # Practice Test
```

Revert them in that order and the features come back as they were.
Reverting `148456e` and `ca1e133` alone was checked to give back build
282's `index.html` byte for byte (an empty `git diff 77a1cef --
index.html`); `5006899`, the banners, has to go first because it sits on
top of `148456e`. Later builds' own changes stay, of course.

If later work has touched the same lines and the revert conflicts, the
same changes are saved here as patches. Apply one in reverse:

```
git apply -R --3way retired/game-mode.patch
git apply -R --3way retired/practice-test.patch
```

`--3way` lets git merge round later edits. Where it still cannot, the
patch is the record of exactly what was there. Each feature's own note
lists what has to be put back by hand.

**After restoring either one:**

- Bump `APP_BUILD` and `version.json` together, as on every deploy.
- Undo the parts of the build 283 gate changes that belong to it. Each
  note lists them.
- `check_b283` in `tools/check-behaviour.py` asserts the feature is
  **gone**, so restoring it turns `check_b283` red. Delete the assertions
  that belong to the restored feature; do not leave the gate red.
- Decide what happens to the rewards that were moved onto Exam. Each note
  says what they were before, and what moving them back would cost
  anybody.

## What was deliberately left behind

These were left in place on purpose, so a restore does not have to
rebuild them:

- **Every `store` field both features wrote**, still defaulted in
  `applyLoadedData()`: `unitGameBeat`, `gameFarthest`, `gameHardcoreMs`,
  `lifetime.gamePlays`, `practiceTestPassed`, `practiceExamPerfect`.
  Dropping a field from `applyLoadedData()` is how a cloud document starts
  losing keys, and old devices may still write them.
- **History entries** with `mode: "game"`. They still read "Game" in test
  history and friend activity.
- **The CSS for the Game screens** (`.speedgrid`, `.lives`,
  `.rs-difflight*`, `.pick-gamedots`, and similar). It is inert, and
  leaving it keeps the restore a pure revert.
- **`practiceTestMinutes`** and the run-clock plumbing behind it. The
  timer and the Virtual Room still read it as `null`.
