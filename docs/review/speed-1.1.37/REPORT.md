# Speed study of 1.1.37

The owner's brief (2026-12-01): 1.1.37 feels slow when pages load; measure
its speed with every benchmark available, at every protection level from Off
to Maximum, with the Dark Engine off and on; find the problems, fix them, no
I.K.E. that freezes.

Marks: **[M]** measured in this study (the raw data in `raw/`, the scripts in
`scripts/`); **[P]** found with a profiler (V8's CPU profiler through the
DevTools protocol, Python's cProfile inside the browser).

## 1. Summary

- **1.1.37 loads real sites as fast as 1.1.36** [M]: 594 pairs of the same
  page in the same configuration on the same machine, 26 real sites and 7 local
  pages, every level, Dark Engine off and on: 1.1.37 / 1.1.36 = 0.998.
- **The Dark Engine was the slowness** [M][P], in 1.1.37 as in 1.1.36: with it
  on, pages took 25-57 % longer to load (first paint 16-33 % later), and on
  sites that define their whole palette as CSS variables in many rules, seconds
  longer (The Guardian: first paint 0.7 s without it, 4.0-4.8 s with it; 10 s of
  the engine's work). The cause was a cost that grew with the square of the
  number of variables in a rule (section 4.1). **Fixed**: the engine's work
  on The Guardian 3.7 -> 0.9 s, on GitHub 4.1 -> 1.2 s, The Guardian's first
  paint 4.0 -> 1.3 s, the colours of every element identical.
- **Speedometer 3.1 without the Dark Engine: 1.1.36, 1.1.37 and the fix alike**
  [M] (3 interleaved rounds on one machine at Balanced: 7.84, 7.79, 7.92). A
  first batch on another machine had 1.1.37 about 9 % behind 1.1.36; not
  found again on the same machine, it was the spread between machines. The
  cookie-banner handler's watch (1.1.37, C-4) is made lighter all the same
  (section 4.2). **With the Dark Engine**: 7.03 (1.1.37) -> 7.42 (the fix), a
  run 10 % shorter.
- **A logo the lists invert** came out black where a site draws it white on
  its own dark bar (a shop's logo): fixed in general, for any site (section 4.5).
- **JavaScript itself is not slower** at any level [M] (JetStream 2.2: every
  configuration within 138-154, the run-to-run spread).
- **The interface does not freeze** [M][P]: over 10 heavy sites loaded one
  after the other with the Dark Engine on, the interface thread worked 3.7 s in
  70 s; its longest pauses while a page loads are 60-240 ms here, mostly the two
  pictures of the page taken at each navigation (the change of page's fade and
  the tab's preview), 46 ms each on this machine without a graphics card (8 ms
  with one, measured in 1.1.23). The bare engine (no I.K.E.) pauses at most
  44 ms.

## 2. Environment and method

- Cloud containers (Ubuntu, 4 vCPU Intel Xeon 2.1 GHz,
  16 GB, **no graphics card**: pages and the interface are drawn by the
  processor), an Arch Linux chroot with Arch's packages: qt6-webengine
  6.140.0, PyQt6 6.12.1, Python 3.14, KWin 6.8.3 headless (Wayland,
  2560x1440). `scripts/setup.sh` builds all of it in about 15 minutes.
- Versions: **1.1.36** (`2acc6a5`), **1.1.37** as released (`0ac8c19`),
  **main** (1.1.37 and the changes merged since: separate HTTP and code
  caches per site, HSTS, referrer cap, the white-flash probe of `b4ed4f5`),
  the **fix** (main and this study's two fixes), and the **bare engine**
  (`scripts/minimal_load.py`: PyQt6 and Qt WebEngine with no I.K.E. at all).
- Every run starts from a fresh copy of the same profile (the 12 filter lists
  downloaded by I.K.E. itself, `docs/review/evolution-1.1.37/scripts/bench/mkbase.sh`).
- Seven machines worked in parallel, each on its own part; a comparison is
  only ever made between runs of the same machine (1.1.36 and 1.1.37 back to
  back, the Dark Engine off and on of the same level on the same machine, a
  shared reference configuration where two machines split a benchmark).
- **Page loads** (`scripts/pageload.py`, inside the browser): 33 addresses
  (26 real sites: Wikipedia, Arch Linux, GitHub, MDN, Hacker News, Google,
  DuckDuckGo, Bing, ANSA, BBC, Corriere, Repubblica, The Guardian, CNN, Il
  Fatto Quotidiano, NYTimes, Amazon, eBay, IKEA, Reddit, YouTube home and
  watch, Twitch, Stack Overflow, react.dev; 7 local pages: light, 18,500
  elements, 120 pictures, 30 frames, 20,000 CSS rules, 400 requests, 150 ad
  requests), each from about:blank, twice (a cold cache, then warm). Read per
  load: the time to loadFinished, the page's own timings (first contentful
  paint, largest contentful paint, load event; read in an isolated world, so
  the fingerprint protection's coarsening of time does not touch them), the
  interface thread's longest stall (a 10 ms timer's late ticks), the main
  process's CPU time.
- **Benchmarks**: Speedometer 3.1 (`release/3.1`), JetStream 2.2 (branch
  `JetStream2.2`), MotionMark 1.3 (`main`), served locally, started and read
  by `scripts/bench-reporter.js` / the 1.1.37 evolution's `reporter.js`.

## 3. Results

### 3.1 Page loads: 1.1.37 against 1.1.36 [M]

Geometric mean over the pages of 1.1.37 / 1.1.36, both rounds (a value above 1:
1.1.37 slower). "All": 33 pages; "local": the 7 local pages, which no network
varies.

| Level / Dark Engine | load, all | first paint, all | load, local | first paint, local |
|---|---|---|---|---|
| Off / on | 1.097 | 1.070 | 1.043 | 1.014 |
| Compatibility / off | 1.117 | 1.104 | 1.185 | 1.193 |
| Compatibility / on | 0.890 | 0.982 | 1.016 | 1.027 |
| Balanced / off | 1.027 | 1.125 | 1.051 | 1.210 |
| Balanced / on | 1.066 | 1.037 | 1.097 | 1.089 |
| Kontrol / off | 0.941 | 0.956 | 0.982 | 1.042 |
| Kontrol / on | 0.997 | 1.031 | 1.104 | 1.145 |
| Maximum / off | 0.964 | 1.023 | 1.032 | 1.076 |
| Maximum / on | 0.908 | 1.012 | 1.061 | 1.049 |
| **all 594 pairs** | **0.998** | | **1.062** (126 pairs) | |

(Off / off of the first machine was lost to a permission error of the study's
own; Off / off of the Kontrol machine: 1.051 / 1.046 on 66 pairs.)

The local pages, measured again 9 times each in one interleaved batch (section
4.3): load 2224 ms (1.1.37) against 2264 (1.1.36), first paint 1028 against 956.

### 3.2 Page loads: the cost of the Dark Engine [M]

Geometric mean of Dark Engine on / off, same version, same machine, 33 pages:

| Level | 1.1.37 load | 1.1.37 first paint | 1.1.36 load | 1.1.36 first paint |
|---|---|---|---|---|
| Off | - | - | x1.47 | x1.28 |
| Compatibility | x1.25 | x1.19 | x1.57 | x1.33 |
| Balanced | x1.35 | x1.16 | x1.30 | x1.22 |
| Kontrol | x1.36 | x1.33 | x1.29 | x1.21 |
| Maximum | x1.36 | x1.29 | x1.44 | x1.31 |

The pages that cost it most: The Guardian (load 1.6 -> 10-11 s, first paint
0.7 -> 4.0 s), CNN (3.2 -> 9-12 s), the page of 20,000 CSS rules (0.3 -> 2.0 s),
the page of 18,500 elements (0.37 -> 1.0 s), NYTimes (first paint about 2 s).

### 3.3 Speedometer 3.1 [M]

Two rounds each; machine A and B differ in speed (compare within a machine).

| Machine A | round 1 | round 2 | | Machine B | round 1 | round 2 |
|---|---|---|---|---|---|---|
| bare engine | 8.06 | 8.41 | | 1.1.37 Kontrol | 9.27 | 9.27 |
| 1.1.36 Balanced | 8.41 | 8.59 | | 1.1.37 Kontrol + DE | 8.76 | 8.78 |
| 1.1.37 Off | 7.98 | 7.53 | | 1.1.37 Maximum | 9.70 | 9.38 |
| 1.1.37 Off + DE | 7.73 | 6.60 | | 1.1.37 Maximum + DE | 8.93 | 9.08 |
| 1.1.37 Compatibility | 8.22 | 7.00 | | 1.1.36 Maximum + DE | 8.87 | 8.33 |
| 1.1.37 Compatibility + DE | 7.54 | 7.12 | | 1.1.37 Balanced (shared) | 9.67 | 9.68 |
| 1.1.37 Balanced | 7.71 | 7.70 | | | | |
| 1.1.37 Balanced + DE | 7.25 | 7.40 | | | | |

The Dark Engine costs 5-10 % here (its own measure in 1.1.37: 10.9 %).

### 3.4 JetStream 2.2 [M]

| 1.1.37 Off | Balanced | Maximum | Balanced + DE | Maximum + DE | 1.1.36 Balanced | 1.1.36 Maximum + DE | bare engine |
|---|---|---|---|---|---|---|---|
| 144.3 | 146.2 | 140.9 | 153.7 | 144.0 | 152.8 | 138.4 | 143.0 |

All within the run-to-run spread (about +-5 %): neither the level, nor the
Dark Engine, nor the version changes the speed of JavaScript itself.

### 3.5 MotionMark 1.3

One run per configuration (raw/motionmark/): 39 to 161 points, configurations
alike giving results far apart (Compatibility + DE 38.7, Balanced + DE 137.8).
Without a graphics card the pages are drawn by the processor and MotionMark's
complexity search does not settle: these numbers say nothing either way.

## 4. Findings and fixes

### 4.1 The Dark Engine and a palette of colour variables (fixed) [M][P]

The CPU profile of The Guardian with the Dark Engine: 10.1 s of 11.3 s of the
engine in `writeProp` (`darkengine.js`), 114,644 calls. The site defines its
palette, about 560 colours, as CSS variables in each of about 60 of its
components' rules (`.dcr-*`). For each variable the engine writes three
(`--x`, `--ike-fg-x`, `--ike-bd-x`: its background, text and border mappings),
each with its own `setProperty`, and reads each back. Blink looks a custom
property up through the whole declaration block, which grows with each write:
the cost of a rule grows with the square of its variables (1,700 declarations:
45 ms a rule). A single `cssText` is no better (40.6 ms: the block is filled
one property at a time); a rule parsed anew from text is built in one pass
(1.3 ms; 5,000 declarations: 5.8 ms against 357-411 ms) (`scripts/cssexp3.py`).

The fix (`darkengine.js`, `together()`): a rule that gets at least 8 colour
variables and has at least 300 declarations once mapped (only a plain style
rule, with no rule nested in it) is made again once, at its place in its sheet
(`insertRule` of its own text with the variables appended, then `deleteRule`
of the old one): the last declaration of a name wins, as in the page's own
text; the undo records are the same as the single writes'. The other rules are
written as before.

| Saved copy of the site (Dark Engine on, Balanced) | engine's work, 1.1.37 -> fix | first paint, 1.1.37 -> fix |
|---|---|---|
| The Guardian | 3,660 -> 888 ms | 4,000 -> 1,284 ms |
| GitHub | 4,098 -> 1,236 ms | 704 -> 708 ms |
| CNN | 2,271 -> 2,095 ms | 1,108 -> 676 ms |
| NYTimes | 745 -> 640 ms | 1,396 -> 1,932 ms (no rule large enough: the spread) |
| 20,000 small rules | 2,455 -> 2,356 ms | unchanged |

The computed colours (12 properties) of all 18,000 elements of the five
pages are identical with 1.1.37 and with the fix. A rule replaced this way is a
new object: a page that keeps a reference to that very rule and changes it
later changes a rule no longer in use; it is only done to rules this large
(a palette), which pages do not change that way in practice.

`tests/test_dark_engine_palette.py`: the colours mapped as before, a later rule
of the page still wins, a variable that is not a colour untouched, everything
given back for printing; 40 rules of 400 colours under 1.5 s of the engine's
work (measured here: 1.1.37 3.2 s, the fix 0.4 s).

### 4.2 The cookie-banner handler's observer (fixed) [M]

1.1.37 (performance audit, C-4) made the handler's looks through the whole
page wait for a change of the page; the change is learned from a
`MutationObserver` on the whole document (nodes and attributes), which stayed
connected for up to 24 tries (about 19 s) in every page and frame. Every change
the page made in that time created a record for it; the handler only needs to
know that something changed. It now disconnects at the first change and
connects again at its next try: one record per try instead of every change,
the same looks at the same moments (`tests/test_speed.py`: the known platform's
banner, the generic one, the late one, all refused as before).

Speedometer 3.1, 3 interleaved rounds on one machine, Balanced
(raw/speedo-fix/): without the Dark Engine 1.1.36 7.81 / 7.85 / 7.85, 1.1.37
7.77 / 8.08 / 7.53, the fix 7.78 / 8.65 / 7.32 (alike); with the Dark Engine
1.1.37 7.09 / 7.31 / 6.70 (96-102 s a run), the fix 7.63 / 7.67 / 6.97 (86-94 s).

### 4.2b The engine's own downloads (fixed) [M]

Speedometer 3.1 from browserbench.org with an empty cache, Maximum: the Dark
Engine made 228 requests of its own (the pictures its rules name, judged at
once) and the run took 121 s against 81 s without it. Its downloads now go
4 at a time at a low priority (`netFetch`); measured here the run is as long
(111 against 112 s: the engine's work at each page's start is what remains,
about 150 ms a page on this machine), but a slow connection no longer sees
hundreds of them compete with the page's own at once.

### 4.3 The white-flash guard (the script is back) [M]

1.1.37 as released adds a script to every main frame (`ike-backdrop`) that
looks at the page's first frame; main replaced it (`b4ed4f5`) with a question
asked at each step of Chromium's loading progress. Measured on the local pages,
9 loads each, one interleaved batch: 1.1.37 2,224 / 1,028 ms (load / first
paint), the same without the script 2,222 / 1,028; main with this study's fixes
2,431 / 1,052, the same without the progress question 2,336 / 1,024. The
released script costs nothing measurable; main's question about 4 % of the
load time of these pages, at the edge of the spread. The released 1.1.37 has
main's question (`b4ed4f5` was in its last merge). The owner's choice: no
slowdown, the script is back (`tests/test_load_flash.py`, `test_dark_blank.py`
pass; `test_effects.py`, which had failed once with the script before 1.1.37,
passed 5 runs out of 5).

### 4.4 Measured, nothing to fix

- **The interface thread** [P] (cProfile over 10 heavy sites, Dark Engine on):
  3.7 s of work in 70 s. The two pictures of the page at each navigation
  (`pagefade._started`, `tabpreview.capture`) 0.93 s for 20 (46 ms each, a
  read-back of the page drawn by the processor; 8 ms with a graphics card,
  measured in 1.1.23); the request checks 0.58 s for 1,817 requests (0.3 ms
  each); the Dark Engine's list lookups at each navigation 19 ms for the first
  (the index built once), then about 7 ms.
- **The separate caches per site** (main, after 1.1.37): main / 1.1.37 at
  Maximum 0.98-1.04 on real sites, within the spread.
- **The 20,000-rule page** (2.4 s with the Dark Engine): a synthetic worst
  case, 80,000 different colours, beyond the colour cache (8,000); real sites
  repeat their colours.
- **CNN**: what remains is the engine's look at its 425 background pictures
  (decoded to judge their lightness), by design.

### 4.5 Invert rules of the lists and a light logo (fixed) [M]

Dark Reader's fix for a large shop inverts its logo (`span.nav-logo-base`),
written for a dark logo on a light bar; the shop now draws it white on a navy
bar (a sprite: 76 % light pixels, 64 % transparent), so the inversion made it
black. An element an invert rule reaches is looked at once (`invertedMarks`:
a picture, or the part of a sprite its box shows): a light drawing on
transparency keeps its colours. 25 large sites with invert rules (11 to 169
selectors): one element spared, that logo; every other inversion unchanged
(`tests/test_dark_engine_invert_marks.py`).

### 4.6 The K's turn on the new tab page (fixed) [M]

The turning copy of the K was cut from 32.4 % to 40.2 % of the name; the "o"
starts at 40.17 %: a sliver of it turned with the K as a thin light line. The
cut and the hole now end at 40.0 % (`k-turn/`, frames before and after).

## 5. Reproduce

1. From a fresh cloud container, at the repository's root, as root:
   `bash docs/review/speed-1.1.37/scripts/setup.sh`.
2. Page loads: `archrun bash -c "/opt/audit/bin/campaign-part.sh '137:balanced:off 137:balanced:on 136:balanced:off'"`
   (app `137`, `136`, `main` = this checkout, `minimal` = the bare engine),
   then `python3 /opt/arch/root.x86_64/opt/audit/bin/sumload.py /opt/arch/root.x86_64/opt/audit/results/load`.
3. Benchmarks: `archrun bash -c "/opt/audit/bin/runbench.sh speedometer|jetstream|motionmark OUTDIR '137-balanced-off 136-balanced-off' '1 2'"`.
4. Profiles: `scripts/prof.sh` (V8 CPU profile of page loads), `scripts/destats.py`
   (the Dark Engine's own counters), `scripts/cmpstyle.py` (the computed
   colours of every element, to compare two versions), `scripts/cprof_load.py`
   (the interface thread's Python profile).
