# Speed study (2026-12-01): start-up, page loads, responsiveness

The owner's question: memory and processor are already worked on (the
performance session); is there really nothing more to gain in start-up, page
loads and responsiveness? Falkon and Brave feel quicker. This study measured
where I.K.E. loses time against the same engine (Falkon uses the same Qt
WebEngine) and against Brave and Chromium, and looked for the cause of each gap
before proposing anything. Nothing in I.K.E. was changed.

## Method

- The measuring environment of the 1.1.35 audit and of REPORT.md: an Arch
  Linux chroot (qt6-webengine 6.140, PyQt6 6.12.1), KWin Wayland virtual
  output 2560×1440, 4 vCPU, **no graphics card** (software drawing). Brave and
  Chromium under XWayland, as in REPORT 5. I.K.E.'s bytecode precompiled, as in
  the package (1.1.37): without it every start compiles I.K.E.'s modules again
  (the first round below without it is not used for start-up).
- Each browser starts with a fresh profile (I.K.E.: the audit's base profile,
  the real filter lists and their cached engine) on a local page that records
  its own timings and goes through a fixed sequence: a light page, 120
  pictures, 400 small requests, a heavy DOM, a 3 MB style sheet, 30 frames,
  then the same six again. Each page reports the engine's own Navigation
  Timing (`scripts/speed/reporter.html`); the launcher records the moment the
  program was started (`scripts/speed/startlab.py`). Rounds interleaved,
  medians; raw data in `raw/speed/`.
- To find causes, I.K.E. was run with a test hook that changes one thing at a
  time in memory (`scripts/speed/fx_*.py`), never in the code.

## 1. Results

Start-up (6 starts each, seconds from the program's start):

| | first page asked for | first page loaded |
|---|---|---|
| Brave | 0.39 | 0.50 |
| Chromium | 0.40 | 0.52 |
| Falkon | 0.59 | 0.91 |
| I.K.E. (Balanced) | 0.60 | 1.19 |

I.K.E. asks for its first page as soon as Falkon; the page then takes 0.28 s
longer to arrive: its answer reached the page 553 ms after the request began,
Falkon's 285 ms.

Page loads (ms to the page's load event, median, first pass; `raw/speed/run1.jsonl`):

| page | Brave | Chromium | Falkon | I.K.E. Off | I.K.E. Balanced | I.K.E. Maximum |
|---|---|---|---|---|---|---|
| light | 27 | 19 | 33 | 71 | 72 | 117 |
| 120 pictures | 174 | 162 | 454 | 315 | 352 | 382 |
| 400 requests | 519 | 496 | 1179 | 903 | 921 | 963 |
| heavy DOM | 330 | 306 | 356 | 397 | 485 | 492 |
| 3 MB style sheet | 286 | 257 | 278 | 327 | 375 | 407 |
| 30 frames | 271 | 183 | 335 | 403 | 495 | 1568 |

Against Falkon, I.K.E. is quicker where there are many requests (the cause was
not studied) and slower on everything else, at
every level, Off included. The page's own answer arrived after about 50 ms in
I.K.E. at every level, 7 to 11 ms in Falkon, Brave and Chromium.

## 2. Causes found

### 2.1 The page fade (1.1.31) holds every navigation

The old page's picture for the fade (`pagefade.py`, `view.grab()`) is a read
of the whole drawn page back from the graphics memory, made in the interface
thread at the moment the new page is asked for. That thread is also the one
that lets the request go (the interceptor) and that hands the answer to the
page, so the page waits:

| (ms, median of 6) | answer arrived | light page loaded | 120 pictures | 400 requests |
|---|---|---|---|---|
| as now | 50 | 95 | 323 | 727 |
| fade off (only it) | 10 | 47 | 278 | 691 |
| picture not read (`fx_nograb.py`, run6, 80 ms network delay) | 94 (as now: 130; fade off: 95) | | | |
| picture taken one turn later (`fx_defer.py`) | 54 | 156 | 357 | 839 |

With a network delay of 80 ms on each page (`run5`, `run6`) the cost is the
same: 40 ms on every navigation, also when the picture is taken during the
network wait (the answer then waits for it). The picture alone takes 11 to 21
ms when nothing else happens (`grabtime.py`); taken during a navigation, 40 ms.
Without a graphics card this is the case on every page; with one the read is
much quicker (estimate: a few milliseconds, not measured here), and it grows
with the size of the window.

### 2.2 The fingerprinting protection's script in every document

`fingerprint.js` and its settings (315 to 341 KB) run in every page and frame
before the page's own scripts. Measured inside the page (`fx_fptime.py`, run9,
24 documents per level):

| level | per document |
|---|---|
| Off | 1.1 ms |
| Balanced | 6.2 ms |
| Kontrol | 40.9 ms |
| Maximum | 36.7 ms |

Only about 1 ms of it is reading the source (`fx_dup.py`: a second, never run
copy cost about 1 ms per frame), so making the file smaller would save little.
The rest is the protection's own set-up: at Kontrol and Maximum the font masks
(known, REPORT 5.2, PR #304). A page with 30 frames: 338 ms to
DOMContentLoaded at Balanced with it, 71 without (measurement only); at Maximum
730 against 69.

### 2.3 Start-up: the window is built while the first page waits

A stack sampler in I.K.E.'s own process (`sampler_boot.py`): the first page is
asked for at 0.60 s (the early view of 1.1.23), then the interface thread builds
the rest of the window (the shield panel, the toolbar's buttons, the menus)
until about 0.85 s. The first page's request and answer pass through that same
thread, so they wait for it.

### 2.4 Back and forward reload the page

Qt WebEngine 6.10 added the back/forward cache
(`QWebEngineSettings.BackForwardCacheEnabled`), off by default; Chrome, Brave
and Firefox use it. I.K.E. leaves it off, so Back loads the page again.
Measured with it on (`study_bfcache.py`): Back took 8 to 11 ms instead of 65 to
92 ms on a local page (on a real site it saves the whole load, network
included), the page came back exactly as it was left (its scripts' state, a
half-filled form) and the server was not asked again. Its cost is memory: the
pages left stay in memory in their processes; after 8 pages of 8 sites in one
tab +140 MB (Chromium's default, 6 pages kept), +70 MB with the engine's own
limit set to 2 (`--enable-features=BackForwardCacheSize:cache_size/2/foreground_cache_size/2`,
verified to work in this engine).

### 2.5 Outside I.K.E.

- **The engine build**: Brave scores 16.9 on Speedometer, I.K.E. and Falkon
  about 9 (REPORT 5.1): Chromium 158 against 140 and a build with clang, LTO
  and profile-guided optimisation against Arch's GCC build (1.1.23: the same
  source built that way scored about 1.5×). A page seen a second time: 23 ms in
  Chromium, 190 to 306 ms in the Qt browsers. The engine is Arch's package (a
  standing decision).
- **The filter check on the interface thread**: Qt calls the request
  interceptor on the interface thread (Qt 5.13 on), Brave matches on a thread of
  its own. I.K.E.'s check is about 33 µs per request (1.1.18) and it already
  beats Falkon on pages with many requests: not the gap today.

## 3. Proposals (none applied: the owner, 2026-12-01, left speed as it is)

| # | What | Gain measured here | Cost / risk |
|---|---|---|---|
| V-1 | The page fade only where the picture is free: time it, and with no graphics card or a slow read (above a few milliseconds) no fade | 40 ms on every page at every level; light pages as quick as Falkon | an interface effect the owner asked for (1.1.31): it stays where it costs nothing |
| V-2 | Back/forward cache on, at most 2 pages per tab | Back and Forward instant, the page as it was | up to tens of MB per tab with history; must not show a page with an old protection level after a change of level (to test); the Memory Engine's suspension frees it |
| V-3 | At start-up, the parts of the window the first page does not need (menus, shield panel) built just after the first page has answered | up to about 0.25 s to the first page here (more on old processors) | shortcuts must work from the first instant; no menu changes, only the order of work |
| V-4 | A study of `fingerprint.js`'s 6 ms per document at Balanced: what can be done once per process instead of per document | unknown, at most 5 ms per page and frame | tier-A protected code; protection must stay identical |

Already pending elsewhere: R-M1's +7 % processor (the performance session),
Maximum's font masks (#304), the new tab's photo (the graphics session).
