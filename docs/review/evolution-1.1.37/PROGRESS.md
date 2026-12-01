# Evolution programme after 1.1.36 — progress log

The owner's brief of 2026-11-30 ("Programma di evoluzione, ottimizzazione e
colmatura delle lacune rispetto agli altri browser"): study the other
browsers, confirm I.K.E.'s real gaps, and close what is feasible, safe and
measurable, without weakening any protection or undoing 1.1.36's work.
This file is the persistent log: where the work stands, so that a new session
can resume exactly here. The technical report is `REPORT.md` (same folder).

## How to resume

1. Read CLAUDE.md, ROADMAP.md, this file, then `REPORT.md`.
2. The measuring environment (rebuilt in each new container, ≈ 10 min):
   `scripts/env/mkarch.sh` makes the Arch Linux chroot of the 1.1.35 audit
   (`/opt/arch/root.x86_64`, qt6-webengine 6.140.0, PyQt6 6.12.1, Python
   3.14, KWin, Chromium, Firefox, Falkon); `scripts/env/archtest` runs a
   command as the user `tester` in the repository mounted at `/work/ike`. The
   AdBlock engine is built there with cargo (`scripts/env/README.md`).
3. Each experiment has its own branch and pull request (base `main`).

## Owner's instructions during the work

- 2026-11-30: "sto già lavorando a consent js, per ora scartalo" — the
  cookie-banner handler (`ike/resources/consent.js`, audit point C-4) is the
  owner's; it is left out of this programme until the owner says otherwise.
  A first draft was discarded unseen (nothing of it remains).

## Status

| # | Work | State | Branch / PR |
|---|---|---|---|
| 0 | Measuring environment (Arch chroot, as in the 1.1.35 audit) | done | — |
| 1 | Inventory and comparison matrix | done (first round) | `REPORT.md` |
| 2 | Memory Engine: safe suspension (engine's advice made usable, typed text) and memory pressure (PSI) | built, reviewed by Fable 5.2, findings fixed, tests pass | PR (see REPORT 6) |
| 3 | Storage Protection: HTTP and code cache partitioned per site | built, tests pass | PR (see REPORT 6) |
| 4 | Comparative benchmarks: Speedometer 3.1 (9 configurations × 3 rounds), memory with 5 and 20 tabs (6 browsers × 2 runs) | done (first round) | REPORT 5 |
| 5 | Downloads: Arch packages and other installers asked like programs | built, tests pass | PR (see REPORT 6) |
| — | consent.js (C-4) | left to the owner | — |

## Log

### 2026-11-30

- Environment rebuilt (Arch bootstrap + pacman; the mirror timed out once,
  three mirrors and `--disable-download-timeout` fixed it).
- Memory Engine, finding 1 (verified in Qt's source, `web_contents_adapter.cpp`
  of qt6-webengine 6.140.0, identical on `dev`): `recommendedState` carries
  Chromium's discard rules, but `setLifecycleState(Discarded)` does not
  enforce them, and I.K.E. 1.1.36 discarded hidden tabs with only two checks
  (sound, loading).
- Finding 2 (measured, `tests/test_tab_memory.py` run on 1.1.36): a
  background tab with text typed in a form, a web-mail-like editor
  (`contenteditable`) and the opener of an open pop-up were all unloaded after
  their idle time. After the reload the form's text came back (the engine's
  form restoration), the editor's text and a field made by a script did not.
- Finding 3 (measured): Qt's own "form interaction" rule never fires in Qt
  WebEngine 6.140 (typed, trusted input; the tab is still advised
  "Discarded"); the opener rule does fire.
- Built: `ike/tabmemory.py`; suspension asks the engine (freeze, read the
  advice, unload only when it says Discarded, else back to running as it
  was); I.K.E.'s own typed-text check when the user leaves a tab (one
  read-only question per frame, in a world the page cannot see); memory
  pressure also from the kernel's PSI; under pressure a tab that frees a whole
  process before one that shares it. `tests/test_tab_memory.py` fails on
  1.1.36 (three tabs lost) and passes now; `tests/test_resources.py` and
  `tests/test_fluidity.py` pass unchanged.
- AUTOMAT: the drill's breaks B2 and B5 named `ike/features.py` for
  suspension code that moved to `ike/tabmemory.py`: their file lists and
  expected solutions updated (`tests/test_automat_drill.py` passes).
- Storage Protection study (`scripts/storage/`): Qt WebEngine 6.140 already
  partitions CHIPS, localStorage, IndexedDB, Cache API, service and shared
  workers, BroadcastChannel and (since 1.1.30) connections; **the HTTP cache
  was shared between sites at every level**. Cause in Qt's Chromium source
  (`SplitCacheByNetworkIsolationKey`, `SplitCodeCacheByNetworkIsolationKey`
  disabled by default; Chrome enables them by field trial). Both turned on;
  `tests/test_storage_partitioning.py` fails on 1.1.36, passes now.
- Typed-text check, real sites: a first rule (every kind of field) kept 10 of
  57 sites alive with nobody typing; the shipped rule (text fields, text
  areas, editors, visible) 0 of 57.
- Independent review of the Memory Engine (Fable 5.2, code only). Its main
  finding measured and confirmed: Qt starts a middle-button tab in its
  opener's site instance, so the engine advised both "Active" for ever (a
  memory regression against 1.1.36 if followed blindly). Fixed: only a
  relation the pages can use counts (`window.opener`), I.K.E. records which
  tab opened which; capture (permission granted, screen shared) and PDF still
  keep the tab. Also fixed: editors not in focus and shadow roots (a listener
  in I.K.E.'s own world notes what the user typed in), PDF freeze-and-wake,
  exception safety, no question to a frozen page, "Suspend now" second pass.
- Benchmarks: the audit's harness reused (`/opt/audit`, KWin virtual
  2560×1440). Chromium and Firefox need XWayland here (on the virtual
  Wayland output their pages never got frames: Speedometer stayed at
  "running"); Qt browsers run on Wayland as in the audit. Results are
  reported to a local server by a small script added to the local copy of
  Speedometer 3.1 (`scripts/bench/reporter.js`), the same for every browser.
- Speedometer 3.1, 9 configurations × 3 interleaved rounds (REPORT 5.1); the
  typed-text listener measured on its own: on `input` it cost 1.6 µs per
  script-dispatched event, moved to keys / paste / drop / input method: no
  cost left above the noise.
- Memory with 5 and 20 tabs (REPORT 5.2): the new code costs nothing; Maximum
  is the largest memory gap (≈ 380 MB over Balanced at 20 tabs: font masks).
- Full suite in the chroot: everything passes except what the environment
  causes (git refused in a root-owned checkout for user tester, a test data
  folder not writable): both pass once that is fixed. The CHANGELOG lines are
  kept in `CHANGELOG-1.1.37.md`: CHANGELOG.md's first section must be the
  version in `ike/__init__.py` (tests/test_versions.py, tools/automerge.py),
  so they go in when 1.1.37 is prepared.
- Downloads (REPORT 4.3): Arch packages, Flatpak, Snap, KDE add-ons, other
  scripts added to the programs that ask first.

## Where to resume

Section 9 of REPORT.md, in its order. Pull requests of this round:
`claude/evo-http-cache`, `claude/evo-memory-engine`,
`claude/evo-safer-downloads`, and the report itself `claude/evo-report`.

### 2026-11-30, second round (study only, the owner's instruction)

- Split agreed with the performance session: memory and CPU are theirs; this
  study sends them its findings (sent: REPORT 5.2, 10.8).
- Done: I.K.E.'s own connections (10.1), trackers against 7 browsers (10.2),
  preconnect (10.3, Qt limit), HSTS identifier (10.4, native fix tested),
  Chromium 140 → 158 feature lag (10.5), Brave and LibreWolf (10.6, 10.8),
  referrer (10.7, native fix tested). Proposals P-1 to P-9 in REPORT 11.
- Not done, and why: Mullvad and Tor Browser benchmarks (HTTPS-only mode and
  fingerprinting resistance make the local benchmarks meaningless here);
  privacy test sites (the container's proxy re-terminates TLS); real GPU.
- Next: the owner's choice among P-1 to P-9; then each as its own PR with a
  test that fails without it.

### 2026-12-01, speed study (the owner's question: start-up, page loads, responsiveness)

- `SPEED.md`: I.K.E. against Falkon (same engine), Brave and Chromium, then
  each gap traced to its cause with one change at a time in memory (no code
  changed). Found: the page fade's picture holds every navigation by about 40
  ms without a graphics card; `fingerprint.js` runs 6 ms per document at
  Balanced, 37 to 41 at Kontrol and Maximum; at start-up the window is built
  while the first page waits; the back/forward cache is off. Proposals V-1 to
  V-4 for the owner.
