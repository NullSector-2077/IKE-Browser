# Tests and performance

> Measurement records from 1.0.1 to 1.1.44, newest first; each section names
> the version it measured. The level called Strict here is Kontrol since
> 1.1.30 (its saved value is still `strict`). Dark Reader's engine, measured
> in the "Dark Reader" sections, left I.K.E. in 1.1.30: the I.K.E. Dark Engine
> with Dark Reader's site lists replaces it (docs/DARK-ENGINE.md); those
> sections are kept for what they teach about the cost of a page dark mode.
> The current list of tests is in [docs/TESTING.md](../TESTING.md).

## How these measurements were made

- Linux containers without a display or a graphics card: Qt's `offscreen`
  platform (software drawing), 2 to 4 shared cores, Chromium 140 (PyQt6 and
  PyQt6-WebEngine 6.12 / 6.140 from PyPI, or Arch's `qt6-webengine 6.140`),
  the engine's sandbox off (it cannot start in a container).
- Two copies of I.K.E. (before = a commit of `main`, after = the branch) run
  one after the other with the same commands, alternating start by start;
  local pages only; the same filter lists read from one folder (`--lists`).
  Medians; spreads (min-max or interquartile range) in brackets.
- Other jobs often shared the container, so spreads of 5 to 20 % between runs
  are usual: only differences larger than the spread are read as changes.
- The figures say what differs between two copies on that machine, not how
  fast I.K.E. is on a real computer. Speedometer scores there are about a
  third of a desktop's: only comparisons count.
- Tools: `tests/measure_perf.py` (heavy page, frames, start, tabs, memory),
  `measure_startup.py`, `measure_idle.py`, `measure_dom.py`,
  `measure_smooth.py`, `measure_fp125.py`; Speedometer 3.0 / 3.1
  (WebKit/Speedometer, served locally).

## 1.1.48, the AdBlock engine built for AVX2: not worth a second copy

The question: where the processor has AVX2, I.K.E. must use it, and old
processors without it must keep working. The web engine, Qt's own drawing and
the local translation runtime choose SSE, AVX or AVX2 at run time already. The
one piece I.K.E. compiles itself for a fixed processor level is the AdBlock
engine (`PKGBUILD`: `-C target-cpu=x86-64`). It was built twice, as shipped and
with `-C target-cpu=x86-64-v3` (AVX2, BMI2, FMA), and measured on a 4-core
virtual machine with AVX2, with the 12 default lists as `Blocker` gives them to
the engine (24.3 MB of rules) and 4,025 made-up requests; 31 fresh processes
per build, builds alternated, medians:

| Measure | x86-64 (shipped) | x86-64-v3 | Difference |
|---|---|---|---|
| Engine built from the lists | 341.1 ms | 338.2 ms | -0.8 % |
| Engine loaded from its cache at start | 45.1 ms | 45.7 ms | +1.3 % |
| One request matched | 8.58 µs | 8.37 µs | -2.4 % |
| Cosmetic rules of one page | 162.1 µs | 161.2 µs | -0.5 % |
| Library size (gzip) | 1.46 MB | 1.47 MB | +6 KB |

Both builds block the same requests, return the same selectors and write the
same cache. There is no gain because the engine's text searches (the
`memchr` and `aho-corasick` crates) already check the processor at run time
and take their AVX2 code where it exists: every AVX2 instruction of the
shipped library is theirs. The rest of the engine is hashing and table
lookups, which wider registers do not speed up. The best case, 0.2 µs a
request, is about 0.06 ms on a page of 300 requests, against a second copy of
the library in every package and update, a start-time choice that must never
pick it wrongly (an "illegal instruction" is a crash, not an error to catch)
and tests on two processor levels. So the shipped build stays as it is.

## 1.1.44, real sites

The owner asked for faster page loads only if the Dark Engine and the
protection keep working as they do, checked on real sites. Fourteen
well-known sites were loaded live in the same container at Balanced (an
encyclopedia article, developer documentation, a distribution's wiki, four
news sites, three technology sites, two video sites, a forum, a search page);
each page loaded once, then loaded again under the engine's own profiler
(DevTools protocol, 100 µs samples), the time given to each of I.K.E.'s page
scripts by its name. Live pages differ from load to load (advertising,
consent banners, the order of late scripts): only large differences count,
and what must be equal is checked on saved copies (below).

### Where the time goes

Script time of the page (ms), and I.K.E.'s own scripts' share of it:

| page | dark mode off | I.K.E. | dark mode on | I.K.E. |
|---|---|---|---|---|
| encyclopedia article | 250 | 47 | 456 | 264 |
| developer documentation | 68 | 20 | 187 | 112 |
| a distribution's wiki | 87 | 19 | 199 | 125 |
| news A | 964 | 34 | 1236 | 208 |
| news B | 903 | 59 | 2280 | 1275 |
| news C | 569 | 125 | 1067 | 600 |
| news D | 985 | 15 | 989 | 204 |
| technology A | 134 | 23 | 344 | 208 |
| technology B | 1243 | 66 | 3424 | 2177 |
| technology C | 1343 | 23 | 1823 | 368 |
| video | 1453 | 30 | 2124 | 598 |
| live video | 2057 | 18 | 2366 | 318 |
| forum | 1435 | 45 | 1975 | 523 |
| search page | 299 | 15 | 681 | 334 |

With dark mode off I.K.E.'s scripts are 1 to 20 % of a page's script time
(the most on news C, where the cookie-banner handler looks at 8,000
elements): nothing was changed there. With it on, the Dark Engine is the cost.
On technology B three rules of the page hold about 1,870 colour variables
each (3,050 declarations once the engine's own are added). The web engine
finds a custom property by going through the block: reading each with
`getPropertyValue` and `getPropertyPriority` took 105 to 145 ms a rule, and
each rule was read again for each of its pictures that came back (six times):
325 ms for the first readings, 773 ms for the later ones, and 589 ms to write
again, one by one, the values of the variables that point at other variables
(already there, unchanged). About 1.7 s of the engine's 1.9 s. Nine of the
fourteen sites have a block of 300 variables or more.

### The change, live

The engine's own time (ms, its `stats.ms`), two loads with each engine:

| page | before | after |
|---|---|---|
| technology B | 1962, 2010 | 258, 298 |
| live video | 224, 303 | 146, 153 |
| news B | 686, 663 | 594, 566 |
| video | 563, 645 | 510, 432 |
| forum | 456, 500 | 441, 510 |
| search page | 281, 291 | 249, 275 |
| news C | 442, 514 | 397, 589 |
| encyclopedia article | 161, 390 | 223, 241 |
| technology C | 299, 249 | 380, 438 |

Technology C's page had more rules in the loads of the second column (its
content changes from load to load); on its saved copy the two engines take
the same time (291 and 302 ms; the same engine twice: 291 and 285).

### The same result

- **The reading.** On the fourteen live pages, every style rule's variables
  read in one pass and one by one: 67,601 rules, 2,081 blocks with variables,
  56,723 variables, no value or priority that differs, no block refused
  (1,810 ms one by one, 144 ms in one pass).
- **Saved copies** of the fourteen pages (`tests/dark_engine/snapshot.py`,
  `render.py` with an engine per mode), the page's whole state taken after
  11 s: the text of every rule of every sheet, eighteen computed colour
  properties of every element and of its `::before` and `::after`, every
  `style` and `class` attribute, and the picture. Nine pages: all the same
  with both engines. Five pages differ between two runs of the same engine as
  they do between the two engines, in a few elements or pixels (looked into:
  a carousel's `transform`, the order in which the page's own late scripts
  add three elements). The engine's time on technology B's copy: 1,727 ms
  before, 253 ms after.
- **The copies changed after their load**, the same way under each engine
  (scrolled to the bottom and back; a third of the palette's colours changed
  by script, a seventh removed, five added; a sheet of 400 variables with a
  picture added, removed and added again; the site's theme class set and
  taken away; four style elements written again; six rules given their own
  text back without the engine's variables; a part of the page copied in; a
  large inline palette): the same on all fourteen but for three of those pages'
  own differences. Technology B: 2,086 ms before, 347 ms after.
- **Late pictures while the page changes the rule** (the new test's page): the
  same rules and colours; 758 ms before, 189 ms after. Two engines broken on
  purpose are found out (one that skips every value it wrote once, one that
  reads `!important` as part of the value).
- **The sites used live as a reader does** (scrolled to the bottom in ten
  steps, back up, an article opened, scrolled, back), two rounds with each
  engine, at each of eight stages: the share of the screen painted light, the
  elements of the whole page painted light, the texts whose colour is too
  close to what is under them, the errors raised in the engine.
  The four runs give the same figures: of 960 points of the screen looked at
  at each stage, none is light on twelve sites and the same few are on the
  other two with both engines (299 of 94,080 in every run); one light element
  on one site in every run; no text that cannot be read; no error of the
  engine.
- **The protection**, whose code is not touched: every request of those live
  sessions noted at the interceptor with what it decided (blocked, redirected,
  headers set), two complete copies of I.K.E. that differ only in
  `ike/darkengine.js`: 2,688 requests made in both sessions, 53 of them
  blocked, none decided differently.
- The Dark Engine's 44 automatic tests pass with the new engine.

## 1.1.44, while it is used

The owner asked for a general and deep pass: faster and more responsive
while I.K.E. is used (page loads, memory, the processor), at every protection
level, with the Dark Engine off and on, with nothing broken or taken away;
the protection and the Dark Engine may be improved only where they keep
working exactly as they do. Same container and method as above; scratch
tools: each level and dark mode in its own profile whose font check had
answered (a new profile at Kontrol and Maximum masks all 714 font names until
it has, and measures twice as slow), local pages, medians of 6 loads; the
page from inside with the engine's own profiler (DevTools protocol, 50 µs
samples); the interface's thread with cProfile and its processor time.

### Every level, dark mode off and on

Page load in ms (the page's own clock). The article: 60 requests, 12 to ad
servers. The busy page: a script makes 3,000 elements, measures 300 of them,
draws on a canvas and reads it. 30 frames from the server. The heavy page:
400 requests. The last column is the page's own script making 30 empty
frames.

| Level | Dark | Article | Busy page | 30 frames | Heavy | Making 30 empty frames |
|---|---|---|---|---|---|---|
| Off | off | 547 | 90 | 277 | 1842 | 80 |
| Off | on | 490 | 105 | 348 | 1811 | 81 |
| Compatibility | off | 116 | 90 | 280 | 326 | 119 |
| Compatibility | on | 114 | 110 | 331 | 334 | 118 |
| Balanced | off | 122 | 100 | 350 | 340 | 205 |
| Balanced | on | 126 | 131 | 458 | 304 | 214 |
| Kontrol | off | 122 | 107 | 398 | 296 | 231 |
| Kontrol | on | 132 | 124 | 525 | 312 | 227 |
| Maximum | off | 136 | 124 | 436 | 309 | 264 |
| Maximum | on | 153 | 120 | 529 | 347 | 247 |

Read with the container's spread (10–20 %): at Off the article and the heavy
page wait for the ad servers that nothing blocks; from Compatibility up an
ordinary page loads in the same time at every level, dark or not. What
grows with the level and with dark mode is the cost of each frame.

The interface's thread uses 110–137 ms of processor for the article at every
level and 218–283 ms for the 30 frames (each frame is asked of the main
process); the main process holds 281–310 MB at every level. One
page open at Balanced: 418 MB in all, 441 MB with the Dark Engine (16 MB more
in the page's process, 6 in the main one). After 35 loads in one tab the
total moves between 735 and 1322 MB with when the engine gives memory back,
not with the level.

### A frame of a page, from inside

Each script I.K.E. puts into pages was taken out in turn (30 empty frames
made by the page, Balanced, dark mode on, ms for the 30):

| Scripts | Page's work | Load |
|---|---|---|
| all | 236 | 394 |
| without `fingerprint.js` | 126 | 256 |
| without the video scripts' main part | 211 | 379 |
| without the Dark Engine | 215 | 311 |
| none | 79 | 120 |

So a frame costs about 2.6 ms to the engine alone, 3 to 4 ms more for the
fingerprinting protection at Balanced and above (1.2 ms at Compatibility,
nothing at Off: the script leaves at once and the engine keeps its compiled
copy), and about 3 ms more for the Dark Engine.

**`fingerprint.js`** (the question left open as V-4 in
evolution-1.1.37/SPEED.md: what could be done once per process). The engine's
profiler, line by line: one `install()` for each realm, never two (a frame
its page protected is recognised by the frame's own copy, which then only
masks the fonts); of its own time 72 % is one line, the first look at
`WebGLRenderingContext` and `WebGL2RenderingContext` in the new realm: the
engine makes the two interfaces, hundreds of constants and methods each, at
that moment, and the protection must wrap their methods before the page can
take them. Putting it off until WebGL is used would leave a moment in which
a page takes the unwrapped methods, or would change what a page sees of
`window` (a getter where the engine has a value). The rest is spread over
1,300 lines with no line above 4 %. **Not changed**: nothing is done twice,
and what remains is the protection itself.

**The Dark Engine** on the busy page (3,000 elements, 300 with styles of
their own): 20 ms of script for the whole load (its first pass 10 ms, inline
styles 3 ms, the check of what the window shows 4 ms), the rest of the 30 ms
it adds is the engine drawing the page again with the new colours. **Not
changed** (the owner: it has been made lighter several
times, and stays as it is where nothing safe is left to gain).

`consent.js` takes 7 ms on the busy page (its known selectors looked for in
3,000 elements); the page's own measuring 49 ms.

### The interface on common actions

Processor time of the interface's thread, or the time of the call alone
where said, 8 tabs open, 30,000 pages in the history (ms; the processor
times include about 10 ms of the measuring loop itself):

| Action | before | after |
|---|---|---|
| Switching tab | 24 | 19 |
| A letter typed in the address bar, with its suggestions | 26 | 20 |
| The suggestions for a text most pages hold (the call alone) | 21 | 10 |
| The shield's panel | 25 | 21 |
| The downloads' panel | 10 | 11 |
| The broom's panel (the call alone) | 43 | 13 |
| The menu | 17 | 11 |
| Closing a tab | 43 | 39 |
| Settings, the first time / later (the call alone) | 408 / 145 | 362 / 149 |

Only the suggestions and the broom's panel are changes of this round (the
other rows are the same code, within the spread). Found with the profiler:

| Found | before | after |
|---|---|---|
| The address bar's suggestions (`Storage.suggest`) grouped and sorted every page that matched before six were shown | 15 ms with 30,000 pages, 58 ms with 100,000, for a text most addresses hold | 4 ms and 14 ms at most: the history gives its first six by visits (the last seen first among equals), read in the table's own order; the index of the visits was tried and is four times slower when little matches |
| The broom's panel read the whole history once for each other site of the page (`visited_before`) | 3 ms a site with 30,000 pages, 10 ms with 100,000 | one reading for all of them (`Storage.visited_among`, at most 40 names a reading): 2 ms for reading the table and under 1 ms a site |
| A toolbar button's panel refreshed twice at each opening (once to size it, once more as its menu showed) | the broom's panel counted cookies and stored data twice | once |

Reading each address of 30,000 costs 2.2 ms by itself, so one site's lookup
cannot be made shorter; an index of the sites or a list kept in memory would
be new data to keep right when the history is cleared, for a panel opened
now and then: not done. Settings builds its fourteen pages when it opens;
building each when it is shown would touch how every setting is saved: not
done.

**At rest** (10 s, nothing touched): a page open, 78 ms of the interface's
thread (0.8 % of a processor: the shield's light, 6.6 drawings a second, the
owner's limit of 2 %); the new tab page 1.9 ms once the logo's light rests
(half a minute), about 20 % of a processor while it runs without a graphics
card (known since the audit of 1.1.36).

### What could still be had without changing the engine

The owner's question. None of it is applied or measured here; the gains are
estimates from the figures above.

| What | Gain | Cost |
|---|---|---|
| The interface's Python compiled (Cython, mypyc or Nuitka for the modules the page load and the tab bar run) | part of the 50 ms of I.K.E.'s own Python in a page load and of every drawing of the bars | a compiled copy for each Python version, the self-update must carry it, a second build to test |
| A newer Python when Arch ships it | a few per cent of the same | none: it comes with the system |
| The engine's back/forward cache (V-2) and a new tab page made in advance (N-1) | Back, Forward and new tabs at once | memory; protections of a page brought back to be tested |
| Another memory allocator loaded with I.K.E. | little: the engine has its own, and the main process was tuned in 1.1.35 (R-M1) | one more component to keep safe |
| A graphics path forced by switches | depends on the card | against the rule that the engine chooses; breaks old cards |
| Qt WebEngine built for newer processors | some per cent of scripts and drawing | needs AVX2: not for the old computers I.K.E. must run on |

## 1.1.44, start and new tabs

Aim: a faster start and faster new tabs with every protection, setting and
page as it was. Container as above (4 shared cores, PyQt6 and Qt WebEngine
from PyPI, Chromium 140, an offscreen screen of 800 x 800); before = `main`
(0d20717), after = the branch; the twelve real default lists. The start
measured is the usual one: a profile started again ("warm") whose session is
restored (one tab, the new tab page) with I.K.E.'s own photo behind it. Three
series of 8 starts of each copy, alternating; medians, interquartile range in
brackets.

| Start (warm, session restored) | series 1: before → after | series 2 | series 3 | change |
|---|---|---|---|---|
| to the first window | 318 [303–324] → 317 [296–340] ms | 298 [296–318] → 307 [298–324] ms | 313 [304–319] → 309 [304–318] ms | within the spread |
| to the first page | 661 [570–708] → 459 [428–475] ms | 615 [585–647] → 447 [435–464] ms | 600 [591–672] → 448 [446–458] ms | **-150 to -200 ms (-25 to -30 %)** |
| CPU of the main process to the page | 620 [600–642] → 466 [456–514] ms | 629 [577–643] → 452 [442–473] ms | 621 [614–641] → 455 [451–478] ms | **-155 to -175 ms** |

| New tab (new tab page, 13 tabs one after the other, twice) | before | after |
|---|---|---|
| `add_tab` itself (the interface's thread) | 8.2 / 8.7 ms | 7.9 / 8.1 ms |
| to the loaded page | 187 [117–193] / 196 [175–199] ms | **108 [101–113] / 103 [100–105] ms** |
| switching to another tab | 4.8 / 5.2 ms | 5.0 / 5.0 ms |
| closing the tab | 1.9 / 1.8 ms | 2.1 / 1.8 ms |

**Where the time went (before):** Python, `ike_boot.py` and the imports about
54 ms (PyQt6 and Qt WebEngine's libraries 35); the application object about
88 ms (the web profile, Qt WebEngine starting Chromium, 36–45); the window
about 64 ms, with no part of it above 3 ms; asking for the page 20–28 ms;
then about 280 ms to the loaded page, 121 ms of them in `newtab_html` for the
photo's grid (the 3840 x 2160 WebP decoded in the interface's thread to read
64 x 36 cells of it) and most of the rest the renderer decoding the same
photo.

**The photo, per new tab** (to the loaded page): the photo as shipped (3840 x
2160, WebP) 185–196 ms; the same pixels as JPEG 116 ms; a JPEG of 1920 x 1080
106–112 ms; no photo about 100 ms. For comparison a `data:` page of one line
took about 50 ms and `about:blank` 27 ms: the rest of a new tab is the engine
making a page.

| Change | before | after |
|---|---|---|
| The photo's grid kept in the cache folder beside the photo's copy, by the photo's file, size and time | 121 ms at every start | under 1 ms (read back); as before at the first start with a photo |
| The page given a copy of the photo no larger than the largest screen needs to be filled (JPEG at quality 92, PNG with transparency), made once | each new tab decodes 8.3 million pixels | 1423 x 800 here (473 kB), 1920 x 1080 on a Full HD screen; the photo itself from 80 % of its side, for "centre" and where Qt cannot read it |
| A restored session's shown tab asked for while the window is built (as a start without a session since 1.1.23) | asked for after the window | about 25 ms sooner |
| Qt not asked again to follow the system's colours at the start | 9 ms (the desktop's theme read and every widget styled again) | 0 |
| Python's search for garbage off until the application object is made, then `gc.freeze()` | about 10 ms up to the window (25 searches over a start) | 0 up to there; later searches skip what the start made |
| The Resources window's widgets loaded when it opens | about 7 ms of imports | 0 |

The first window comes no sooner in the table above although the last three
lines take about 25 ms out of the way to it: the restored page is now asked
for before the window (20–28 ms), where a start without a session already
asked. The gain shows in the page.

Making the copy costs once what a new tab cost before (the photo decoded and
written, about 0.2 s, at the first new tab page after a new photo or a new
largest screen). The copy's address in the page carries its width, so a page
never shows a copy made for a smaller screen.

`tests/measure_perf.py --runs 3` (its start is one without a session and
without waiting for the page), each copy twice, alternating (other work ran
beside the first pair):

| | before (two runs) | after (two runs) |
|---|---|---|
| start to the first window, warm | 0.60 / 0.60 s | 0.59 / 0.60 s |
| engine rebuilt after a list update, longest stall | 504 / 465 ms, 34 / 25 ms | 501 / 527 ms, 38 / 32 ms |
| page of 400 requests: load | 321 / 381 ms | 371 / 320 ms |
| its request checks, the interface thread's CPU | 14.4 / 17.2 ms, 255 / 246 ms | 13.6 / 13.8 ms, 254 / 222 ms |
| page of 30 frames: Off / Balanced / Kontrol / Maximum | 264 / 358 / 504 / 529 and 277 / 360 / 495 / 516 ms | 327 / 390 / 479 / 489 and 287 / 377 / 498 / 507 ms |
| change of tab, new tab (`add_tab`), refresh | 3.6 / 1.7, 12.0 / 10.3, 0.5 ms | 1.2 / 1.4, 11.1 / 15.1, 0.5 ms |
| at rest, 1 tab / 10 tabs: memory of all processes | 590 / 745 and 559 / 743 MB | 589 / 747 and 560 / 744 MB |
| main process over 400 pages opened and closed | 311–313, 309–313 MB | 311–312, 308–312 MB |

Nothing here is read as a change: each figure of one copy lies inside the two
runs of the other. Memory is the same.

**Checked the same:** the copy is the same picture (the test compares pixels;
I.K.E.'s own looked at by eye), the grid is the same grid, the stored photo
is never written; the interceptor, the engine and the page scripts are in
place when the restored page is asked for (`tests/test_speed_144.py`).

Looked at and left: the desktop integration's start (about 6 ms, and tied to
the order the desktop's services are asked in); the window's bars (in many
small parts, none above 3 ms). What needs the owner's word is in the table at
the end of the next part.

### The rest looked at: page loads, memory, the processor

The owner asked for the whole of it once more: everything that can be made
faster, page loads included, and the memory and the processor, with every
function kept. The audits of 1.1.35 to 1.1.37 (docs/review/) had been through
the request check, the injected scripts, the memory allocator and the timers;
this round looked for what they could not see: work of I.K.E.'s own Python in
the interface's thread while a page loads (cProfile of that thread only, a
local article page of 60 requests and one of 400; then each finding timed
alone, without the profiler).

| Found | before | after |
|---|---|---|
| After every page load the translation catalogue (122 models) was read and checked whole, to learn which languages it translates from | 8.2 ms of the interface's thread per page | read once (again when the file changes) |
| The first page of a session that does not say its language (`<html lang>`): 34 language packs (10 MB) read and their trigrams counted, in the interface's thread | 223 ms, the window standing still | 2.9 ms: the trigrams kept in the cache folder (108 kB), by each pack's file, size and time; 183 ms once after an update of I.K.E. |

End to end the first one is inside this container's spread (the article
page: 113 / 123 / 125 ms of the interface's thread per load before, 122 / 106
/ 118 after, three series of 10 loads): it is given as timed alone.

**Where the interface thread's time goes while a page loads** (the article
page, the 1.2 s after the load included): about 100–120 ms in I.K.E., 56 ms
in a bare Qt WebEngine view of the same page (which blocks nothing and so
waits for the ad servers). Of I.K.E.'s Python: the request checks 4 ms (57
requests), the shield's count and its trail 15 drawings, the tab bar 5, the
loading line, two pictures of the page (the fade's and the preview's, 3 ms
here, 40 ms each without a graphics card on a real screen: R-PV1, V-1). No
other part above 2 ms.

**Memory** (main process after a start, one tab): 313 MB resident, 263 MB
proportional (123 anonymous, 138 of files, mostly Qt WebEngine's library);
Python's own objects 21.7 MB, 14 of them the code of the modules. Nothing of
I.K.E.'s own left to give back there; the engine's share was the audits'
(R-M1, R-M2). The photo's copy holds 0.5–1 MB in place of the 1.7 MB of the
whole photo.

**The new tab page from inside** (Navigation Timing and marks in a scratch
copy): answer after 3–5 ms, its first script at 40–50 ms (a bare page of one
line: 25 ms), the page complete at about 88 ms. Its main script takes 18–28
ms: the clock's and the date's first `toLocaleString` 10–11 ms (the engine
making its date formats for the language), the panes behind the text 4–11 ms,
the logo's light 2–4 ms. A page of I.K.E.'s scheme arrives as fast at 400 kB
as at 1 kB: making the page smaller gains nothing.

**The window while the first page waits**: after the page is asked for, the
toolbar takes 29 ms, the menus 14 ms, the layout 4 ms here (56 ms before the
interface's thread can answer the page).

Left for the owner to decide (each changes something that is seen, or costs
memory; none applied):

| # | What | Gain | Cost |
|---|---|---|---|
| V-1 (SPEED.md) | The page fade's picture only where taking it is quick | 40 ms on every navigation without a graphics card, a few with one | no fade on those computers |
| V-2 (SPEED.md) | The engine's back/forward cache, 2 pages a tab | Back and Forward at once, the page as it was left | about 70 MB with history in the tabs; the protections of a page brought back must be tested |
| N-1 | A new tab page made in advance, shown at once | a new tab in about 10 ms instead of 105 | one more page process at all times (tens of MB) |
| N-2 | The new tab page's clock written just after the page is drawn | about 10 ms of each new tab | the clock appears a moment after the rest |
| V-3 (SPEED.md) | Menus built after the first page has answered | 14 ms of a start here, more on slow processors | every part that touches a menu at the start must wait for it |

## 1.1.25 fingerprinting

Question: do the fingerprinting changes of 1.1.25 cost anything?
`tests/measure_fp125.py`, Arch container; before = `main` at 5c26c2f, after =
the branch; 5 starts of each copy at each level, each item timed 5 times
inside the page: the median of the 5 medians, and their spread, in ms.

| ms | Balanced before | Balanced after | Strict before | Strict after | Maximum before | Maximum after |
|---|---|---|---|---|---|---|
| 30 frames put in and loaded | 390.9 (326.2-402.6) | 352.3 (336.4-389.8) | 978.0 (910.5-1089.9) | 1056.2 (941.0-1129.6) | 1005.8 (983.6-1106.7) | 1035.4 (961.4-1054.2) |
| an inline (blob) worker, to its first message | 34.5 (30.1-41.0) | 33.2 (28.9-41.0) | 58.7 (52.0-68.1) | 44.3 (31.3-51.2) | 60.7 (55.4-73.0) | 40.6 (29.0-54.6) |
| a worker from a file (classic) | 7.9 (7.1-10.0) | 7.7 (7.5-16.0) | 9.7 (7.9-12.6) | 19.6 (17.2-26.4) | 11.5 (10.7-13.8) | 17.8 (16.8-23.4) |
| a worker from a file (module) | 7.6 (6.3-9.6) | 7.4 (6.9-8.5) | 8.5 (7.4-13.3) | 20.9 (18.8-22.1) | 9.1 (7.9-22.3) | 18.2 (16.8-21.7) |
| 20 workers from a file at once | 72.7 (60.7-87.7) | 68.4 (62.9-88.5) | 77.8 (70.4-96.2) | 226.8 (195.3-235.4) | 93.0 (81.1-95.8) | 203.7 (195.0-261.6) |
| getImageData, 1000 x 1000 canvas with text | 7.7 (6.9-9.1) | 7.5 (6.8-12.8) | 7.4 (7.3-8.2) | 8.4 (7.1-10.6) | 7.9 (7.5-11.5) | 8.7 (7.2-10.4) |
| toDataURL, the same | 17.0 (14.4-17.4) | 16.7 (15.5-18.6) | 17.8 (15.2-23.4) | 17.0 (15.9-21.2) | 17.6 (16.9-18.7) | 18.9 (16.2-19.2) |
| getImageData, 1000 x 1000 canvas of rectangles | 5.2 (4.8-5.6) | 5.1 (4.8-5.3) | 5.1 (4.8-5.8) | 3.2 (3.0-3.4) | 5.2 (4.7-5.7) | 3.3 (3.0-3.4) |
| toDataURL, the same | 14.4 (12.6-15.3) | 13.7 (12.7-14.6) | 14.1 (11.8-18.1) | 6.3 (5.8-6.4) | 14.4 (13.1-14.6) | 6.3 (6.0-6.5) |
| 10,000 WebGL getParameter | 1.6 (1.1-1.8) | 1.1 (0.9-1.2) | 1.1 (0.9-1.1) | 1.3 (1.1-2.5) | 1.2 (0.9-3.7) | 1.3 (1.3-2.1) |
| 20 readPixels of 256 x 256 | 19.7 (15.5-25.1) | 17.8 (16.7-25.3) | 16.6 (16.2-29.3) | 24.0 (22.7-31.1) | 19.2 (18.5-21.2) | 25.4 (23.2-34.1) |
| 10,000 measureText + width | 8.2 (5.7-11.8) | 6.5 (6.1-8.3) | 19.6 (18.1-28.8) | 8.6 (7.1-10.9) | 22.0 (18.9-32.8) | 8.0 (6.7-10.4) |

Reading. Balanced: no difference larger than the spread. Strict and Maximum:

- **Workers from a file** cost about 10 ms more to start, 20 at once about
  130 ms more: before 1.1.25 such a worker started with no protection at
  all; now it starts as an inline worker does (the protection's code first).
  Inline workers start faster than before (59-61 -> 41-44 ms).
- **Canvas**: a canvas of solid rectangles is read about twice as fast (no
  noise on plain colours); one with text costs the same within the spread.
- **measureText** is 2.5 times faster: no longer wrapped, the width's noise
  is computed from the width alone.
- **WebGL readPixels**: about 0.3 ms more per 256 x 256 read: each pixel is
  compared with its neighbours so that a plain colour reads back exactly.
- **Frames**: 3-8 % slower, inside the spread of both copies.

Made cheaper after the first measurement: the font masks of a worker are made
when the worker first reaches its fonts, not when it starts (they were about
half of a worker's start, and most workers draw no text); the edge noise of a
2D read takes the one-pixel rows and columns around the part read instead of
reading it twice, and a whole-canvas export needs no second read. First
version against final, Strict: a worker from a file 36.3 -> 19.6 ms, 20 at
once 473.4 -> 226.8 ms, getImageData with text 19.9 -> 8.4 ms.

Third round: a classic worker script is no longer read by the page first; the
worker fetches it itself with `importScripts`, and a module's first messages
are held until it has run.

| ms | Strict before (main) | Strict, round 2 | Strict, round 3 | Maximum before (main) | Maximum, round 2 | Maximum, round 3 |
|---|---|---|---|---|---|---|
| a worker from a file (classic) | 8.8 (6.8-11.1) | 19.6 (17.2-26.4) | 18.5 (14.4-24.2) | 8.9 (7.8-10.6) | 17.8 (16.8-23.4) | 19.2 (15.1-23.7) |
| a worker from a file (module) | 8.0 (5.9-8.5) | 20.9 (18.8-22.1) | 17.6 (15.1-22.8) | 8.6 (7.1-8.9) | 18.2 (16.8-21.7) | 17.4 (15.6-22.1) |
| 20 workers from a file at once | 69.5 (53.5-75.0) | 226.8 (195.3-235.4) | 120.8 (115.6-157.1) | 66.6 (62.5-78.5) | 203.7 (195.0-261.6) | 133.5 (125.3-152.4) |
| an inline (blob) worker, to its first message | 51.4 (43.6-58.1) | 44.3 (31.3-51.2) | 32.7 (30.2-46.5) | 57.6 (47.7-67.4) | 40.6 (29.0-54.6) | 39.0 (31.0-42.1) |

Result: one worker costs about 10 ms more than with no protection; 20 at once
about 50-65 ms more (round 2: 110-150 ms), because the workers' scripts are
now fetched side by side.

## 1.1.24, the frame guard

Aim: a cheaper frame guard in fingerprint.js, with no frame of a page's own
site ever handed out unprotected. Arch container; before = `main` at d036bb1;
a page doing what Speedometer's pages do, 9 rounds a load, 3 loads a start, 16
starts of each copy:

| ms | Off | before | after |
|---|---|---|---|
| 3,000 list items appended one by one (TodoMVC vanilla) | 9.2 | 13.75 | 13.1 |
| 10 trees of 300 items built outside the page, then put in (React, Lit) | 5.8 | 8.4 | 7.4 |
| HTML written with innerHTML (jQuery, Backbone) | 10.25 | 11.75 | 11.45 |
| 6,000 text nodes put into the page | 2.1 | 2.65 | 2.6 |
| insertBefore / after / replaceWith in the page | 2.55 | 3.9 | 3.7 |
| the page of tests/measure_dom.py | 10.05 | 13.1 | 12.55 |

Speedometer (14 DOM suites, 7 runs of each copy): 12.9 before, 13.2 after,
spread 11.4-14.3 for both: no claim.

**Where the cost is.** In a plain Qt WebEngine page: a MutationObserver that
watched the document once and was disconnected leaves every later insertion
22 % slower (8.8 -> 10.7 ms), because the engine keeps the document marked as
watched for good. In I.K.E.: without the watch of the loading page, items
appended 12.9 -> 11.7 ms; without the hooks of the DOM methods, 12.9 -> 10.0.
Each look through one of the engine's getters costs about 50 ns in a real
page.

**What changed** (`guard()`): cheap checks first (text and childless
non-frame elements done at once; a target outside any document gives no
window and ends the check); a swap no longer reads the count before the call;
with no frame at the guard's last look the count before is taken as 0. With
frames present both counts are read as before, so the "frame removed, another
added" attack is met the same way.

**What could not be made cheaper.** The watch while the page loads protects
a frame written in the page's HTML before the page's next script reads it
through `window[i]` or by name, which no getter can catch: the engine runs
nothing in a frame the parser just wrote before the parent's next script, the
frame's load event comes at once only for an empty frame, and any
MutationObserver leaves the same lasting mark. So the watch stays, and with it
about a fifth of the insertion time of pages that insert a lot.

**Tests.** `tests/test_frame_guard_paths.py` plays each quick path as an
attack at Balanced and Strict (22 ways to put a frame in, each read at once in
six ways, 132 frames; frames in frames, swaps, lying `isConnected` and
friends, shadow roots, an object frame); three copies of the new code with a
mistake each fail it. Known and left (the same on `main`): page code that runs
inside the very call that puts a frame in (a script in a fragment from
`createContextualFragment`, a custom element's `connectedCallback`) reads it
before the guard looks.

## 1.1.23, speed and fluidity

Changes made from two read-only studies of where the interface thread and the
page loads spend their time. Before = `main` at b0f6eb2, after = the branch.
"Offscreen" is the tests' software screen; "OpenGL" is Xvfb 1920x1080 with
Mesa's llvmpipe, where the page is an OpenGL surface as on a real graphics
card. Interface scenarios ran five times each (medians).

| What | Before | After |
|---|---|---|
| Rest, new tab page in front, OpenGL: CPU of all processes / interface wake-ups a second | 5.6 % / 12.2 | **2.5 % / 3.0** (clock F1) |
| Rest, new tab page in front, offscreen: CPU / wake-ups a second | 1.1 % / 4.2 | **0.4 % / 2.2** |
| Rest, one tab: CPU / wake-ups a second | 1.5 % / 3.0 | **1.1 % / 0.8** |
| Rest, ten tabs: CPU / wake-ups a second | 2.4 % / 2.9 | 2.0 % / 2.9 |
| Change of tab, offscreen (57 changes) | 3.9 ms (CPU 3.3; the picture 1.6) | **2.1 ms (CPU 1.9; the picture 0)** |
| Change of tab, OpenGL (two runs) | 11.3 / 10.4 ms | **4.3 / 6.1 ms** (preview picture F2) |
| New tab, offscreen: `add_tab` / page loaded | 11.1 ms / 96 ms | **7.5 ms** / 101 ms (within the spread) |
| New tab, OpenGL (two runs): `add_tab` | 22.7 / 20.2 ms | **13.4 / 16.1 ms** |
| Heavy page (402 requests, 100 blocked), interface CPU | 447 ms [375–538] | **406 ms [389–427]** |
| Slow page with 10 tabs, interface CPU for 3.3 s | 2.6 % (140 ms of Python) | **1.4 % (61 ms)** (F3/F7) |
| Four slow pages in the background | 2.3 % (122 ms of Python) | **1.7 % (65 ms)** |
| Animated page, 60 frames/s: interface CPU / I.K.E.'s Python each 5 s | 10.1 % / 23 ms | **5.3 % / 0 ms** (F4) |
| Scrolling by script, 60 frames/s: Python each 5 s | 20 ms | **0 ms** |
| Hovering ten toolbar buttons: window repaints | 115 | **0** |
| Whole window repainted | 7.1 ms | **4.7 ms** |
| Start, warm (two series): navigation of the first page | 239 / 266 ms | **227 / 234 ms** |
| Start, warm: the new tab page loaded | 340 / 392 ms | **318 / 328 ms** |
| Start, cold: navigation of the first page | 277 / 263 ms | **234 / 230 ms** |
| New site, real lists: article | 82.6 ms (DOMContentLoaded 72.7) | **60.9 ms (50.7)** |
| Same: page with 20 frames blocked by the lists | 580 ms | **383 ms** |
| Same: page with 10 frames of another site | 233 ms | **210 ms** |

What was changed:

- **F1** the new tab page's clock is written only when it changes and wakes
  at the next minute, not every second.
- **F2** a tab's preview picture is taken when the mouse comes to the tabs and
  0.6 s after a load, not at every change of tab; only the part the card shows
  is scaled.
- **F3/F7** the loading mark's pictures are drawn once, and only its own tab
  is repainted.
- **F4** the line between the bars and the page is no longer under the page;
  the loading line is a flat bar, shown only for loads longer than 0.15 s and
  never for `ike:` pages.
- **F5/F8/F13** the toolbar paints its own flat background where the style's
  window is one flat colour, so a hover no longer repaints the window.
- **F6** the first view and its page are made right after the tab bar and the
  page area; the filter engine, the request interceptor and every page script
  are in place before that moment (`tests/test_start_speed.py`).
- **Scripts kept out of error pages**: `@exclude chrome-error://*` at the end
  of the page scripts, so the engine no longer runs them in the error page of
  a frame the shield blocked; `@include` limits a site's list scriptlets and
  the video sites' scripts to their hosts (`tests/test_script_limits.py`).
  History and icons databases: WAL with `synchronous=NORMAL`.
- Looked at and left: computing fingerprint.js's per-site values once per
  window instead of once per document would hand them over through something
  a page can reach; precomputing SHA-256's tables gave no measurable gain.

None of these changes touches a protection decision.

## 1.1.23, Speedometer: the engine and the protection

Question: how much of I.K.E.'s Speedometer score is decided by I.K.E. and how
much by the engine? Speedometer 3.1, whole default set, 5 iterations a run,
medians of 3 runs; PyQt 6.12.1, Qt WebEngine 6.12.0 (Chromium 140, Qt's own
binary build); nine of the eleven default lists.

| | Speedometer 3.1 score |
|---|---|
| B. a bare Qt WebEngine window (plain engine) | 11.6 |
| C. B with I.K.E.'s switches, profile and settings, no scripts | 11.9 at Balanced, 11.9 at Maximum |
| D. I.K.E., shield Off | 11.8 |
| E. I.K.E., Balanced | 11.7 (11.5 in a series of 5) |
| F. I.K.E., Strict | 11.8 |
| G. I.K.E., Maximum | 11.2 (11.6 in a series of 5; without fingerprint.js 11.9) |

- **The engine's build** decides most of the score: the same Chromium 140
  source built with clang, ThinLTO and profile-guided optimisation scored
  about 1.5 times more in the same container; Qt's binary build and Arch's
  `qt6-webengine` are built with GCC without them. The loss is in the
  synchronous part of the steps (JavaScript, DOM, style, layout). Nothing in
  I.K.E. can change it.
- **I.K.E.'s settings (B -> C): no cost.**
- **I.K.E.'s work (C -> D to G): a few percent.** Renderer time per iteration
  at Maximum 3,780 ms, 3,484 ms without fingerprint.js; it shows on DOM-heavy
  pages (TodoMVC-jQuery 269 ms, 243 without fingerprint.js). Each piece
  switched off alone moved the score by less than the spread.

No wrapper sits on the measuring APIs (offsetWidth, getBoundingClientRect,
getComputedStyle, performance.now are the engine's own). Costs found:

1. The frame guard's watch while a page is built (see 1.1.24): jQuery 239 ms
   without it against 267. It stays.
2. The guard searched every innerHTML string for a frame tag (9 ms per jQuery
   iteration). Fixed: with no frame in the window nothing is searched; jQuery
   at Balanced 284 -> 261 ms.
3. At Maximum, calls that ask for no language were rewritten to en-US, which
   sends the engine down its slow path. Fixed: when the engine's default
   already equals en-US the call is passed on as it is (localeCompare 600 ->
   75 ns, Number toLocaleString 850 -> 330 ns, toLocaleUpperCase 540 -> 50
   ns).
4. Left: an appendChild through the guard costs about 0.5 µs more;
   measureText at Strict and above about 1.4 µs more.

`tests/test_runtime_paths.py` plays the quick paths at Balanced and Strict and
checks every Intl answer at Maximum against the one 'en-US' gives.

## 1.1.22, start and speed

Aim: a faster start with every protection as it was (the shields, the filter
rules and the fingerprint script in place before the first page). Arch
container; before = `fix/1.1.22` (3af6015), after = `perf/1.1.22`; nine real
default lists. "Cold" = a new profile; "warm" = the same profile started
again (the usual start). Two series of 11 starts of each kind; medians,
interquartile range in brackets.

| Start | series 1: before → after | series 2: before → after | change |
|---|---|---|---|
| warm, to the first window | 480 [446–505] → 431 [399–453] ms | 466 [431–506] → 417 [390–434] ms | **-49 / -49 ms (-10 %)** |
| warm, to the first page | 592 [563–633] → 546 [507–567] ms | 573 [545–625] → 535 [495–557] ms | **-46 / -38 ms (-7 %)** |
| warm, CPU of the interface thread to the window | 350 [337–376] → 316 [292–349] ms | 341 [332–395] → 310 [296–320] ms | -34 / -31 ms |
| warm, CPU of the interface thread to the page | 403 [390–431] → 368 [341–402] ms | 390 [377–446] → 358 [338–375] ms | -35 / -32 ms |
| cold, to the first window | 640 [601–669] → 586 [553–651] ms | 652 [608–693] → 563 [534–590] ms | **-54 / -89 ms (-8 / -14 %)** |
| cold, to the first page | 757 [707–796] → 707 [663–774] ms | 760 [706–826] → 684 [639–709] ms | **-50 / -76 ms (-7 / -10 %)** |
| memory (PSS) of the main process, warm | 157.6 → 154.2 MB | 169.8 → 155.1 MB | within the spread |
| Python modules loaded up to the first page | 248 → 224 | | -24 |

**Where the time went (warm, before):** Python and `ike_boot.py` 22 ms;
PyQt6 and Qt WebEngine's libraries 65–75 ms; the command line 22 ms
(argparse); the first web profile 105–135 ms (Qt WebEngine starting
Chromium); the profile's scripts 22 ms, 19 of them the Public Suffix List's
codes for fingerprint.js; the window 70–85 ms; the new tab page 100–115 ms
after the window. What is left is mostly Qt and Chromium.

| Change | before | after |
|---|---|---|
| PSL codes for fingerprint.js kept in the cache next to the parsed list | 20.5 ms | 2.1 ms |
| The usual start reads the command line without argparse | 17.4 ms | 0.0 ms |
| The engine's build thread is I.K.E.'s own, not concurrent.futures (which loads logging) | `prepare()` 4.2 ms | 1.5 ms |
| An engine build reads each list once and chooses `!#if` branches once | rebuild 234.5 ms, longest interface stall 17.2 ms | 174.5 ms, stall 7.7 ms |

Every change gives the same result as before: the old code (kept in
`tests/test_start_speed.py`) against the new on thousands of random texts;
on the nine real lists the same generichide fix, scriptlet index and engine
file, byte for byte.

**The injected scripts on a page** (unchanged; measured to know their cost),
small local page, 7 starts of each copy:

| Page | first script of the page | renderer CPU |
|---|---|---|
| shields off for the site | 13.5 ms | 20.5 ms |
| Balanced (default) | 16.4 ms | 24.8 ms |
| Strict, before the font check has answered (all 714 names masked) | 37.2 ms | 45.5 ms |

So Balanced costs about 3 ms before a page's own code and about 4 ms of
renderer CPU per page. Strict, until the font check has answered (15 s after
the first start, then remembered), costs about 21 ms more, mostly the font
masks. Left as it is: each saving there would change what a page can observe
or how soon a protection applies.

Looked at and left: the start's timers were already late (update check at
1.5 s and then once every 24 hours, the font check at 15 s); tabs of the
session are restored lazily; the font database (about 9 ms) is needed by the
interface anyway.

## Dark Reader's engine, 1.1.18 to 1.1.23 (removed in 1.1.30)

These sections measured Dark Reader's engine inside I.K.E. The engine is gone
(only its site lists stay); what the measurements teach about any page dark
mode:

- A dark mode that rewrites style sheets costs far more than Chromium's own
  dark mode, which costs almost nothing (Speedometer 3.0 in 1.1.18: no dark
  mode 10.9, Chromium's dark mode 10.5, Dark Reader 6.1). In 1.1.23 Dark
  Reader cost the same share of the score, about 43 %, whether it ran as
  I.K.E.'s user script or as an extension's content script.
- The cost is mostly whole-page restyles: a new variable on `:root` restyles
  every element; a `::selection` rule that reads a variable is worked out
  again for every element whose variables differ from its parent's; a copy of
  every style element doubles the sheets each element is matched against.
- Reading an SVG shape's size right after changing the previous one lays the
  page out again for each shape.
- A frame with no size should wait for its first size before the dark mode
  starts: hidden frames 43.3 -> 13.8 ms of renderer CPU each.

### 1.1.23, Dark Reader in frames

Per frame (30-40 same-origin frames created one after the other, as
Speedometer does): renderer CPU 24.8 ms without dark mode, 51.9 ms with Dark
Reader (+27 ms); the same engine run as an extension's content script added
+26 to +30 ms. Of that, 10 ms is the dark copy of the frame's style sheet and
3 ms its start; compiling the script and its isolated world about 1 ms.
Change: a frame with no size waits for its first size (hidden frames 43.3 ->
13.8 ms, one-pixel frames 56.0 -> 28.2 ms; `tests/test_darkreader_frames.py`
at the time).

### 1.1.23, the colours of selected text

`::selection` written with Dark Reader's fallback colours instead of
variables (the owner's decision of 2026-11-22): the same pixels on six pages,
one restyle of the Lit page 45.5 -> 34.7 ms, Speedometer Lit-Complex-DOM
128.6 -> 105.1 ms.

### 1.1.21, Dark Reader: only the measured changes

Rule (the owner, 2026-11-21): a change to Dark Reader stays only with a
measurable gain. Two builds alternated in one browser process (ABBA, 8
measured rounds), renderer CPU from the navigation to 1 s after the page
settled; measurable = a gain larger than the spread in two independent runs;
each family measured on its own worst-case page.

| family | changes | verdict |
|---|---|---|
| color-variables | 3 | kept (-68 % on its page; ordinary page -15 / -20 %) |
| style-groups | 12 | kept (-85 %) |
| shadow-texts | 1 | kept (-24 / -29 %) |
| shadow-host-walk | 1 | kept (-12 / -11 %) |
| dark-copy with shadow-styles-once | 5 + 1 | kept (-24 / -18 % together, once the bigger changes were gone) |
| declarations-modifiable | 6 | kept (-6 / -9 %, measurable alone in the second step) |
| variables-none | 1 | kept (-7 / -7 %) |
| style-moves | 2 | kept (-12 / -13 %, third step) |
| svg-sizes, adopted-once, adopted-vars-first, one-text, var-rule-same-text, image-selectors, inline-style-key | 21 | dropped (no gain beyond the spread) |

Result: 32 changes in 9 families kept, 21 in 7 dropped; the shipped build was
no slower than the full one on any page in either run, and every one of the
1,746 loads gave the same colours.

### 1.1.19, page dark mode with Dark Reader

`tests/measure_smooth.py` (six local pages: pictures, big photos, lazy
pictures, a growing feed, a slow page): no difference between no dark mode,
Dark Reader and Chromium's dark mode. Pages with much CSS, shadow roots or SVG
showed one long task at load (125-140 ms). Six patches removed repeated work
with byte-identical results (200 shadow roots with one identical style each
277.8 -> 99.5 ms). No white frame was seen from a dark page to any page; an
empty page in dark mode is dark (`test_dark_blank.py`). Scrolling smoothness
cannot be measured with software drawing.

### 1.1.18, page dark mode with Dark Reader

Traced through the DevTools protocol: most of Dark Reader's extra time was
whole-page restyles (style elements counted as moved, new colours as `:root`
variables, variables whose kind is learned late), SVG shapes measured one at
a time (40 % of Charts-observable-plot's steps), a slow walk looking for
shadow roots, and a copy of every style element. Patches `style-moves`,
`color-variables`, `svg-sizes`, `shadow-host-walk`, then `style-groups`,
`shadow-texts`, `adopted-once`, `image-selectors`: Speedometer 3.0 with Dark
Reader 5.75 / 5.69 -> 7.01 / 6.73 (Svelte-Complex-DOM 197 / 305 -> 46 / 59
ms), identical computed colours.

## 1.1.18, before and after

Before = `main` at 41aca0c (1.1.17), after = the 1.1.18 branch; 9 of the 11
default lists. `tests/measure_perf.py`, two runs of each version:

| Measure | 1.1.17 | 1.1.18 | Note |
|---|---|---|---|
| Page with 400 requests (150 to ad servers) | 437 ms | 377 ms | |
| Time spent checking its requests | 17.0 ms | 13.2 ms | |
| Interface thread's processor time for that page | 234 ms | 190 ms | 3 alternated pairs |
| 30 frames, Off / Balanced / Strict / Maximum | 269 / 388 / 454 / 436 ms | 222 / 380 / 410 / 413 ms | the Off figures moved too: noise |
| Start-up cold / warm | 0.89 / 0.60 s | 0.84 / 0.59 s | unchanged |
| Switching tab, new tab | 3.0, 9.0 ms | 3.1, 10.1 ms | unchanged |
| Memory, all processes, 1 tab / 10 tabs | 592 / 697 MB | 530 / 700 MB | the 1-tab figure moved between runs of the same version too |
| Processor at rest, 1 tab | 3.0 % | 1.1 % | **not claimed**: a direct test gives 2.4 against 2.6 % |

DOM work (12,000 elements added and removed, innerHTML set 300 times): shield
Off 11.5 ms; 1.1.17 Balanced 23.7; 1.1.18 Balanced 17.6; without the frame
guard's hooks at all (reference, not shipped) 13.7.

Speedometer (5 iterations a run):

| | 3.0 score | 3.1 score | ES6-Webpack-Complex-DOM (3.1) |
|---|---|---|---|
| Plain Qt WebEngine (no I.K.E.) | 12.0 | | |
| 1.1.17, Off | 12.3 | | |
| 1.1.17, Balanced | 10.57 (3 runs) | 10.75 (2 runs) | 128 ms |
| 1.1.18, Balanced | 10.90 (3 runs) | 10.85 (2 runs) | 110 ms |

What the comparison showed:

- I.K.E.'s own protections cost 2-4 % of the Speedometer score (plain Qt
  WebEngine 12.0, I.K.E. Off 12.3, Balanced 11.8, Strict 11.8, Maximum 11.7
  in one series).
- The main cost of the fingerprinting protection on DOM-heavy pages was its
  MutationObserver on the whole document for the page's whole life; the hooks
  on appendChild and the like cost about 0.3 µs a call.
- The protection's script takes about 2.5 ms per new frame (measured again
  for 1.1.20; 1.6 ms of it the
  engine building the WebGL interfaces the first time they are touched;
  wrapping WebGL later would let a page keep an unwrapped function). At
  Strict and Maximum the font masks cost much more until I.K.E. knows which
  fonts the computer has (the first 15 seconds of a new profile).
- The request checks run in the interface thread; of about 33 µs a request
  the Rust engine is a quarter. Moving more checks into Rust would save a few
  milliseconds per heavy page and duplicate security rules in two languages:
  not done.
- Tabs at rest (a busy page with timers and 30 MB of data, all processes):

  | Tabs | Active | Frozen | Suspended |
  |---|---|---|---|
  | 10 | 882 MB, 6.4 % | 851 MB, 1.1 % | 384 MB, 0.9 % |
  | 20 | 1394 MB, 2.3 % | 1339 MB, 0.7 % | 401 MB, 1.0 % |
  | 30 | 1912 MB, 2.2 % | 1828 MB, 1.6 % | 422 MB, 1.1 % |

  The engine already slows hidden tabs down, so freezing saves little;
  suspending gives back about 50 MB a tab. So I.K.E. suspends earlier only
  when the computer runs short of memory.

Second pass (`main` at 9a49196 against the branch at 19f4684, two rounds):
the heavy page's interface time 317 / 337 -> 281 / 273 ms, its request checks
19.0 / 16.1 -> 12.6 / 14.6 ms; start, engine rebuild, frames and memory the
same within the noise. During an engine rebuild in the background the slowest
single request check went from 6-18 ms to 1.8-2.5 ms (the Rust module no
longer lets go of Python's lock for one check). Many "live" tabs:

| Tabs | Active | Frozen | Suspended | A suspended tab shown again |
|---|---|---|---|---|
| 10 | 598 MB, 20 % | 604 MB, 14 % | 437 MB, 2.6 % | 0.40 s |
| 20 | 812 MB, 18 % | 808 MB, 11 % | 451 MB, 2.6 % | 0.40 s |
| 30 | 1021 MB, 18.5 % | 1007 MB, 8 % | 461 MB, 2.8 % | 0.35 s |

Ten live tabs in the background with an empty tab in view: 1.7 % in the first
minute, then 0.0-0.1 %.

## 1.1.18, the security work (before = `main` at 09569d1, after = PR #69)

| Measure | before | after |
|---|---|---|
| Start-up to first window (`measure_startup.py 5`, two runs each) | 0.237 / 0.222 s | 0.199 / 0.237 s |
| CPU at rest, new tab page (`measure_idle.py 20`, two runs each) | 2.4 / 2.0 % of a core | 2.1 / 2.0 % |
| CPU while using the interface | 6.6 / 8.1 % | 7.8 / 6.3 % |
| Memory after the interface run, back to back | 417-421 MiB | 410-426 MiB |
| `measure_perf.py --runs 3`: frames, Balanced | 263.7 ms | 265.7 ms |
| `measure_perf.py`: one tab / ten tabs (PSS) | 526 / 700 MB | 531 / 705 MB |
| Speedometer 3.0, Balanced, 5 iterations, one run each | 13.0 | 14.1 |
| Site isolation alone: 4 tabs with 4 frames of other sites each | 435-436 MB, 8 processes | 494-495 MB, 13 processes |

Site isolation costs memory only when pages have frames of other sites (+13 %
in that test, one more process per other site); pages without them are
unchanged.

## 1.1.17, before and after

`tests/measure_perf.py` on `main` before the work (dc94b62) and on the
finished branch, the same filter lists, local pages; medians of three runs.

| Measure | Before | After | Note |
|---|---|---|---|
| Start-up to first window, cold / warm | 0.79 / 0.57 s | 0.84 / 0.62 s | within the noise: warm start-ups alternated gave 0.570 against 0.573 s |
| Rebuilding the filter engine | 195 ms | 204 ms | now on its own thread |
| Window frozen while the engine is rebuilt | 191 ms | 13 ms | |
| Page with 400 requests (150 to ad servers) | 612 ms | 554 ms | |
| Time spent checking its requests | 61 ms | 19 ms | |
| Shield redrawn for it | 152 times | 4 times | |
| 30 frames, Off / Balanced | 283 / 349 ms | 267 / 348 ms | |
| 30 frames, Strict / Maximum | 1108 / 899 ms | 430 / 387 ms | fonts: only the ones a page can find are masked |
| Switching tab / opening a new tab | 3.8 / 11.1 ms | 3.0 / 10.9 ms | |
| Processor at rest, 1 tab / 10 tabs | 3.8 / 0.55 % | 3.3 / 0.50 % | share of one core |
| Memory, all processes, 1 tab / 10 tabs (PSS) | 711 / 875 MB | 573 / 730 MB | |
| Memory of the main process, 5 engine rebuilds | 308 → 318 MB | 336 → 349 MB | stops growing after the second rebuild (`malloc_trim` after each swap); no leak |

The protections were on for these numbers: the heavy page has the same
requests blocked; of the 714 fonts of the list, 50 exist on that computer and
with only those masked a page finds 0 of them, as with all 714.

### Final security checks (1.1.17)

| Check | Result | Test |
|---|---|---|
| Home network: a public site's page or frame cannot open a private IPv4 address, localhost, `[::1]`, a `fd00::/8` address, a `.local` or `.localhost` name, nor go there through a redirect | stopped, and the window says so | `test_home_network_protection_in_every_case`, `test_a_redirect_from_a_public_address_to_home_is_stopped` |
| Home network: addresses the user types or picks, and home pages that use home addresses, are never stopped | not stopped | same |
| "Allow for this site": that site only, until I.K.E. closes; nothing written to the settings | as described | same |
| User scripts: install, daily check and "Check for updates" gather files with the same checks | one function for all three | `test_script_updates_go_through_the_same_checks` |
| User scripts: redirects and DNS rebinding | each redirect is checked; a file's name is looked up once and the connection goes to that checked address | `test_script_libraries_go_to_the_address_that_was_checked` |
| User scripts: a new update cannot bring code from new places or widen its permissions in silence | it asks | `test_a_user_script_update_loading_code_from_new_places_asks` |
| Errors: a name that cannot be looked up, a timeout, a failed redirect | refused for user-script files; a fault inside the request checks keeps local files and a public site's way into the home network refused | `test_errors_while_checking_keep_protected_things_protected`, `test_a_name_that_does_not_resolve_is_not_let_through` |
| Two profiles at once | settings, data and cache separate per profile; program updates installed one at a time (lock) | `test_two_profiles_never_write_the_update_state_over_each_other`, `test_one_installation_at_a_time` |

Limits found then: a home-network name not written as an address (for example
`fritz.box`) was not recognised by the request checks, which run without a DNS
lookup (since 1.1.18 such names are recognised by their form; current state
in docs/SECURITY.md); behind a proxy set in the environment, user-script
downloads cannot pin the checked address (the redirect and address checks
still apply).

## 1.0.1 to 1.0.3

Container: Python 3.13, PyQt6 6.12.0 and PyQt6-WebEngine 6.140.0 from PyPI,
Rust 1.97.0, two cores, `offscreen`, sandbox off.

| Check | 1.0.1 | 1.0.2 | 1.0.3 |
|---|---|---|---|
| `ruff check .` | clean | clean | clean |
| `python3 -m pytest`, repository and built package (`IKE_TEST_APP`) | 129 passed, 1 skipped | 146 passed, 1 skipped | 171 passed, 1 skipped |
| Package built with `makepkg`; no key or certificate file inside | yes | yes | yes |
| `cargo test` / `cargo audit` / `pip-audit` | — | — | 1 passed / 0 vulnerabilities (89 crates) / none |
| `tools/check-lang.py` | 0 missing | 0 missing | 780 of 780 |

Not run then (no display, no pacman): installing with `pacman -U`, a start on
KDE Plasma 6 / Wayland, a real mouse or touchpad, fractional scaling, the real
Klipper / `notify-send` / `xdg-open` / KRunner / KDE Connect (stand-ins on a
private D-Bus), real websites (by rule), GPU, video and DRM.

1.0.2 against 1.0.3, installed packages, three alternated rounds:

| Measure | 1.0.2 | 1.0.3 | Tool |
|---|---|---|---|
| Start-up to first window (median of 9 starts) | 0.27 – 0.30 s | 0.28 – 0.29 s | `tests/measure_startup.py` |
| Processor at rest (share of one core, 20 s) | 0.70 – 0.80 % | 0.70 – 0.75 % | `tests/measure_idle.py` |
| Processor while the toolbar is used | 5.8 – 6.2 % | 5.8 – 6.0 % | same |
| Memory, all processes (PSS) | 359 – 362 MiB | 362 – 366 MiB | same |
| Opening a new tab (median of 30) | 78 – 85 ms | 82 – 85 ms | `add_tab` to `loadFinished` |
| Loading a local test page (median of 30) | 96 – 103 ms | 93 – 100 ms | local server |
| Applying settings with unchanged lists | 0.29 s | 0.00 s | the engine is no longer rebuilt when no list changed |
| Filter engine, one request | 1.40 – 1.51 µs | 1.47 – 1.63 µs | pyo3 0.23 → 0.30 and the panic guard: about 0.1 µs more, under 0.01 ms per page |

No measurable change in start-up, tab opening, page loading, processor time
or memory; one real gain (settings) and one very small cost (the guard around
the engine). Start-up is dominated by Qt WebEngine itself, and the
interceptor spends its time in the engine call.
