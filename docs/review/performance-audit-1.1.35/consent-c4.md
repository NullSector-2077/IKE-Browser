# C-4: the cookie-banner handler (consent.js), studied and measured

The owner's request: isolate and measure the cost of `consent.js`, check its
repeated looks and its run in frames, and find a lighter way that refuses
cookie banners as well as before. Not part of 1.1.36 (branch
`claude/consent-c4`).

Same machine as the audit (4 vCPU, llvmpipe, KWin 2560×1440, Arch chroot,
qt6-webengine 6.140.0), Balanced (the default). The handler was timed from
inside, in its own world (`scripts/instr_consent.py` adds `performance.now()`
around each try: the known platforms' look, then the generic look); the copies
measured are never shipped. `scripts/hooks/consent_prof.py` loads each page and
reads the times 21 s later (the handler's 24 tries end at ≈ 19 s).

## What it costs (1.1.36)

| | known look | generic look | tries | refused at |
|---|---|---|---|---|
| 400 rows of buttons, no banner (`c_heavy`) | 31–33 ms | 14–16 ms | 24 | — |
| the same, the page changing every 250 ms (`c_ticker`) | 29–30 ms | 12–13 ms | 24 | — |
| 30 frames (`iframes.html`) | 1.6–2.0 ms (the page) | 0.2 ms | 24 | — |
| 56 real sites (the audit's list), median per page | 32 ms | 7.8 ms | | 3 sites refused |
| the most costly real page (it.wikipedia.org) | 449 ms | 86 ms | 24 | — |

All over ≈ 19 s, in the page's idle time. In frames the handler stops at its
first line unless the frame's host names a consent platform (`consent`,
`cmp`, `privacy`, `cookie`): the audit's "even in frames that can hold no
banner" is a compiled script and one test, not a scan. **Four fifths of the
cost was the look for the known platforms** (one `querySelectorAll` of about
50 selectors, many of them attribute selectors, through the whole page, 24
times), not the generic look the audit pointed at.

## What was changed

Both looks through the whole page are done again only when the page changed
since the last one: a node added or removed, an attribute changed (a
`MutationObserver` on the document), a style sheet or picture loaded, a
transition or animation started or ended, the window resized. And anyway at
every fourth try and at the last, for a banner shown by what tells nothing.
The known platforms' shadow roots (Usercentrics), whose changes the
document's observer cannot see, are looked into at every try as before. The
tries, their times and their order are unchanged; the observer and the
listeners go away with the last try or the first refusal.

## Before and after

| | before | after |
|---|---|---|
| 56 real sites: the handler's time per page (median) | **41.0 ms** | **17.5 ms** (−57 %) |
| the same, summed over the 56 pages | 3.51 s | 1.86 s |
| the most costly page | 534 ms | 187 ms |
| 400 rows of buttons, no banner | 45–49 ms | 15–19 ms |
| a page changing every 250 ms | 42–43 ms | 40–42 ms (every try is a change: no saving, no loss) |
| a banner known at once (`c_known`) | try 1 | try 1 |
| a banner added after 5 s (`c_insert`), shown by a class (`c_class`), by `style` (`c_style`), by a style sheet that comes after 5 s (`c_sheet`) | try 11 | try 11, each |
| a banner shown by an animation (`c_anim`) | try 1 | try 1 |
| real sites refused | 3 (repubblica.it, tgcom24.mediaset.it, mediaworld.it) | the same sites; mediaworld.it at try 3–5 before, 4–5 after (3 loads each) |

In the run over the 56 sites, mediaworld.it showed no banner to the new copy;
three loads of each copy right after refused it every time. The refusals of
the other two came at the same try, one sooner, one later (the sites' own
timing).

Tests: `tests/test_speed.py`, the existing browser run of the cookie banners,
also refuses a banner shown by a class and one shown by a style sheet that
comes 2 s late.

## Also measured: 1.1.35 against the whole of 1.1.36 on the 57 sites

At Maximum with the Dark Engine, two runs each, in turn
(`scripts/tour136.sh`, `raw/tour-1.1.35-vs-1.1.36-maximum-dark.txt`):

| | 1.1.35 | 1.1.36 |
|---|---|---|
| memory after each site (median) | 1,224 MB | **902 MB** (−24 %; lower on 56 of 57 sites) |
| memory at the end of the tour | 1,467–1,614 MB | **1,126–1,155 MB** |
| the main process at the end | 919–1,115 MB | 627–661 MB |
| load (median) | 2,736 ms | 2,866 ms (+1.7 % paired: 26 sites faster, 29 slower) |
| scrolling | 59.5 fps, p95 16.8 ms | 59.5 fps, p95 16.8 ms |
| blocked (median) | 4 | 4 |
| processor, whole tour | 605–614 s | **646–664 s (+7 %)** |

The +7 % of processor is mostly the main process: the price of giving freed
memory back (R-M1), as the audit measured it (main CPU 92–96 s against
71–90 s with the allocator as shipped). A threshold above 256 KiB, or giving
memory back on a timer, may keep most of the saving for less work: to be
measured before any change.
