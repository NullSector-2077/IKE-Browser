# The open points of the performance audit of 1.1.35 (done in 1.1.36)

The owner's request after the audit: study, try and measure before and after
the four points the audit left open (R-K1, R-EPL1, R-PV1, R-UI1), without
weakening any protection, breaking compatibility or changing a feature, a
picture or an animation, and change only what measures a real gain. The Dark
Engine was left to its own session.

Same machine and method as the audit (`studio-ike-performance-audit.md`, 2):
4 vCPU, no graphics card (llvmpipe), KWin on Wayland at 2560×1440, Arch Linux
chroot, qt6-webengine 6.140.0. "Before" is the code of 1.1.36 before these
changes; each comparison ran the two copies in turn, same pages, same hour.
Times inside pages come from `performance.now()` in an instrumented copy of
`fingerprint.js` (never shipped); process CPU and memory from
`/proc/PID/stat` and `smaps_rollup` (`scripts/procmem.py`).

| Point | Result | Changed |
|---|---|---|
| R-K1 font masks per frame | page of 30 frames at Kontrol: load 2.50 → 1.69 s, CPU 37.8 → 28.5 s, renderers 584 → 444 MB | yes |
| R-EPL1 setup of fingerprint.js | its work in a frame at Balanced 2.4 → 0.9 ms, in the page 7.8 → 6.0 ms | yes |
| R-UI1 Settings | pages built in 245 → 146 ms per opening (after the first) | yes |
| R-PV1 previews and fades | 40 ms per picture here, 2 per page loaded in front; no safe saving found | no |

## R-K1 — the font masks at Kontrol and Maximum

**Where the time went** (`scripts/hooks/fpprof.py`, page `iframes.html` with
30 same-site frames, Kontrol, 321 names masked):

- The page's script masked its own document **and the empty first document
  of every frame** (31 calls, 530–820 ms in all), then each frame's own script
  masked the frame's real document again (34–50 ms each).
- Of each masking, building the 321 `FontFace` objects took almost all
  (`cons`); adding them to the font set 2–3 ms.
- In a frame, `FontFace` is the checked constructor the page's script put
  there. It asks first whether the font data is an `ArrayBuffer`, and the
  masks passed a `Uint8Array`: the check threw and caught an exception 321
  times per frame.
- Building faces in a plain page (`pages/masktime.html`, level Off): 11–18 ms
  for 321, whatever the source (bytes, buffer, `url()`); adding them < 1 ms.

**What was tried**

| Idea | Result |
|---|---|
| Pass the blank font as an `ArrayBuffer` | frame's masking 45 → 30 ms; the same font, byte for byte |
| One set of masks for the page's document and its empty frames | the page's masking 530–820 → 75–120 ms for 31 documents |
| Masks from a `url()` source (built lazily by the engine) | **rejected**: not loaded, `fonts.check(…, "\uD800")` answers `false` for a masked name only, which tells which fonts are installed; a page calling `fonts.load()` would fetch the `data:` font under the site's policy (a report could name it) |
| Mask an empty frame only when the page reaches it | **rejected**: `window[0]`, `frames[0]` and text set through `textContent`, `style` or style sheets reach a frame without any hook |
| Mask only frames that run scripts | **rejected**: a same-origin parent measures a frame's text |

**A mask of another document masks the same** (`pages/xrealm.html`): a face
made in the page and added to a frame's font set gives the frame's text the
same width as the frame's own mask (561.6 px against 761.4 unmasked, in two
frames and the page at once); `has()` true; `fonts.check()` the same answers.

**Before and after** (`scripts/rk1.sh`, 8 loads per run, 3 runs each,
medians):

| | before | after |
|---|---|---|
| load of the page of 30 frames | 2,502 ms | 1,687 ms (−33 %) |
| CPU of the whole browser during the 8 loads | 37.8 s | 28.5 s (−25 %) |
| CPU of the renderers | 25.5 s | 17.8 s (−30 %) |
| renderers' memory at the end | 584 MB | 444 MB (−140 MB) |
| total memory | 1,115 MB | 967 MB |

The protection is checked by the existing test of the fonts every context
finds (`tests/test_fingerprint_125_workers.py`, Kontrol and Maximum), which
now also measures two empty frames by canvas and by their own text, and one
whose font set was cleared (its masks put back).

## R-EPL1 — the setup of fingerprint.js

**Where the time went** (`scripts/hooks/fpprof.py` with checkpoints between
the parts of the script, Balanced and Kontrol): the script's own setup in a
frame was 1.6–2.6 ms at Balanced. Its two largest parts served only a worker
of the site: counting the lines of the workers' prelude character by
character (0.5–0.7 ms in every document) and writing the workers' settings in
ASCII (0.2 ms at Balanced, 1.0 at Kontrol with the fonts' names). Everything
else was 0.1–0.3 ms per part; `install()` in a frame 0.1 ms (its realm is
protected by the page's script already), in the page 3.7 ms.

**Changed**: both are worked out at the first worker, from the same strings
with the functions taken at the script's start (a string's characters and
length cannot be changed by a page). The settings' JSON is still made before
any page script (a page's `toJSON` must not reach it); only its ASCII form
and the line count wait. The prelude reads `lines` by name: the same object.

**Before and after** (`scripts/epl.sh`, 30 frames, 4 loads per level, 2 runs
each, medians of 240 frames):

| | before | after |
|---|---|---|
| Balanced, the script's work in a frame | 2.40 ms | 0.90 ms (−63 %) |
| Balanced, in the page | 7.75 ms | 6.00 ms |
| Kontrol, its setup in a frame (before `install`) | 2.60 ms | 1.10 ms |
| Kontrol, its work in a frame (the masks included) | 27.3 ms | 28.0 ms (the masks: R-K1, run apart) |

Over the 30 frames at Balanced: 72 → 27 ms of the page's loading. Speedometer
3.1's ≈ 300 documents: ≈ 0.45 s less work over a run of ≈ 55 s (estimated
from the per-document figure, not run again).

**Not done**: installing the WebGL, audio and canvas protections lazily (the
study's first idea). In a frame at Balanced they cost 0.1 ms in all (the
realm is protected once, by the page); in the page 3.7 ms. A lazy wrapper must
still be there before any page script reads the real value: no saving left
worth that risk to the protection.

## R-UI1 — the Settings

**Where the time went** (`scripts/hooks/settings_cprof.py`, cProfile of three
openings): each opening read the 59 language packs whole to learn their names
(`i18n.installed_packs`, ≈ 100 ms) and decoded and scaled the new tab photo
again for its small picture (`newtabbg.load_scaled`, ≈ 50 ms). The rest: the
1,000 controls' styles and layouts (≈ 0.1 s each for polish and the forms'
alignment) and the window's first drawing.

**Changed**: a pack's name and the small picture are kept while their file
keeps its size and time, and read again when it changed.

**Before and after** (`scripts/ui1.sh`, 8 openings per run, 2 runs each, the
first opening of each run left out):

| | before | after |
|---|---|---|
| pages built | 245 ms | 146 ms |
| Language page | 86 ms | 7 ms |
| New tab page | 72 ms | 26 ms |
| opening, built and shown (median) | 645 ms | 576 ms |

**Not done**: building the pages only when shown. The search field, Apply
and the narrowing of wide lists read every page; the gain left (≈ 150 ms) is
less than the risk of a page whose options are read before they exist.

## R-PV1 — the pictures for the tab previews and the page fade

**Measured** (`scripts/hooks/grab_prof.py`, 2560×1331 view): `grab()` 34–58 ms
(median 40) here without a graphics card; the preview's copy and scaling 1 ms.
Six page loads in the tab in front took 12 pictures: the fade's, when the
new page is asked for, and the preview's 0.6 s after the load.

**Not changed**:

- Previews are shown only for tabs not in front; the picture is taken after
  the load so that changing tabs never waits for one (1.1.23). Skipping it
  (with one tab, or until the mouse comes to the tabs) moves the picture into
  the change of tab or the opening of the next tab.
- The fade's picture is taken before the new page commits; taking it later
  (when the new page is known to be slow) risks a picture of the new page's
  first, blank, drawing in the fade.
- A part of the view only: Qt 6.12 damaged memory with partial grabs of the
  view (`tabpreview.py`).
- The memory of each picture (13.6 MB at this size) is given back since 1.1.36
  (R-M1).

## Also measured on the owner's questions

- **The light on the two lines beside the octagon** (`scripts/hooks/trail.py`,
  `pages/trackers.html` with the number shown): 0.61–0.70 % of a core and
  24 wake-ups/s while it runs, 0.0–0.03 % with it off. Left as it is.
- **The owner's WebP light for the new tab page** (#283): 49 % of a core
  while it runs, against 58–60 % for the drawn light (−17 %), but +75 MB in
  the page (the frames of a 384 px picture, decoded); 0.13 % at rest for both
  since 1.1.36. Half-size pictures for screens not scaled and the plain
  drawing at rest were prepared; the graphics session finishes and measures
  that work.
