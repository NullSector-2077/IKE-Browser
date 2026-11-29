# I.K.E. Native Protection Layer (NPL): independent review and first steps (2026-11-29, 1.1.34)

The owner's brief: an independent review of three NPL proposals, deciding
which are worth implementing, whether they can live with the Engine Privacy
Layer (EPL, `ike/resources/fingerprint.js` and the request check in
`ike/shields.py`) without doing the same work twice, and whether they make
I.K.E. lighter. Then (the owner's decision of the same day): the font change
and the corrections found go into 1.1.34, as the first, experimental steps of
the **I.K.E. Native Protection Layer**: the engine itself does what it can do
for everyone, the EPL keeps what only it can do.

**Outcome for 1.1.34**: the font filter from the system's folders (1a), the
two corrections, and "Repair this site" one protection at a time are in.
The common name for the fallback families (1c), the change that cut the
masks and gave the speed gain, was built, measured and then **taken out**:
the final tests found that it breaks I.K.E.'s own interface (section 2.5).

Follows [npl-study.md](npl-study.md) (2026-11-28, the feasibility study).

Base: 1.1.33 at `49b5947`, built with `makepkg` and installed with pacman, on
the official `qt6-webengine 6.140.0-2` (Chromium 140.0.7339.264),
`qt6-base 6.12.1`, `python-pyqt6-webengine 6.140.1`, `fontconfig 2.18.4`; an
Arch Linux container, 4 vCPU, 15 GB, no graphics card (llvmpipe), offscreen.
**The engine's sandbox on in every measurement** (seccomp, NoNewPrivs, PID
namespace; `tests/test_sandbox.py` passes) and Site Isolation on. Fonts:
`ttf-dejavu`, `ttf-liberation`, `noto-fonts`, `noto-fonts-cjk`,
`noto-fonts-emoji` (254 families), plus five private test fonts (renamed
copies of DejaVu Sans) in the user's folders and in the system's.

The proposal's own archive and its font prototype (a local branch of the
owner's) were not available to the review: the three changes were rebuilt
from their description and tried as variants of the installed 1.1.33, one
change each. Measurements were repeated in alternated or shuffled order, a
fresh profile at each start (6 rounds at Kontrol for the main variants, 5
for the second set, 3 at Maximum); CPU and PSS are the sum over every I.K.E.
process, read by a sampler outside the browser.

## 1. Decisions

| Proposal | Decision | Why |
|---|---|---|
| 1a fontconfig: the allowed families only from the system's font folders | **In 1.1.34** | Closes a leak of 1.1.33 (section 2.1); loses no script, site font, interface font or PDF font; cost within noise |
| 1b fontconfig: a smaller catalogue by dropping families | Rejected | 9 scripts lose every font (Devanagari, Bengali, Tamil, Thai, Ethiopic, Khmer, Sinhala, Myanmar, Tibetan) |
| 1c fontconfig: the other families kept for their characters under one common name | Built and measured, **not in 1.1.34** | The largest gain found (588 → 96 font masks per document and frame, section 2.4) and every script still drawn in pages, but I.K.E.'s own interface loses scripts (section 2.5) |
| 2 Client hints: Qt's switch off in the profile | Experimental, not in 1.1.34 | Works (section 3), small gain; the switch is per profile, so it would also reach sites at Off and the services I.K.E. leaves untouched: the owner's decision |
| 3 Permissions kept for the session only (`StoreInMemory`) | Rejected; the defect it touched is fixed instead | No gain (one write of about 80 bytes per decision); asks again at every start; the old file stays on disk, hidden from "Clear data" (section 4) |

Corrections found and made in 1.1.34: the font leak (1a); a kind of
permission blocked for every site did not block the sites allowed it before
(section 4.2); at Kontrol and Maximum the device memory a site asked for in
a client hint was the computer's while JavaScript said 8 (section 3.3).

## 2. Fonts

### 2.1 The leak of 1.1.33

`fontallow.py` accepted `<glob>/*/Noto*</glob>` and the like. fontconfig's
`*` also crosses `/`, so any path holding `/Noto`, `/DejaVu`, `/Liberation`,
`/Cantarell`, `/SourceHan` or `/wqy-` was accepted, the user's folders
included.

| Configuration | Families | Private fonts visible |
|---|---|---|
| no filter | 254 | all 5 |
| 1.1.33 | 253 | 4 of 5: `~/.local/share/fonts/NotoCorp/…`, `~/.fonts/LiberationCorp-Regular.ttf`, a Nerd Font in the user's folder, a Nerd Font installed in the system |
| 1a | 250 | the system's Nerd Font only |
| 1a + 1c | 26 names (92 with the weights' own names) | none (the system's Nerd Font draws its characters under the common name) |

In the engine, a style sheet's `local()` (out of the EPL's reach) loaded
the private fonts at Kontrol in 1.1.33; with 1a it finds none of them.

### 2.2 What is kept (the engine with the same configuration)

Scripts without a font (15 tried): none with 1a and 1c, nine with 1b. A
site's own font (`@font-face url()`, also under the name of a masked family)
loads in every variant. The interface's family is unchanged. Qt's PDF
module (print preview) renders identically (it does not use fontconfig);
the engine's PDF viewer changes only the line set in the private font
(Helvetica, Times and Courier identical). The font chosen per language
(`lang=ar, hi, th, ja, zh-cn`) is the same file before and after.

Remaining case: Noto or DejaVu copied only into the user's own folder,
without the system package, are not used by the browser at Kontrol and
Maximum any more.

### 2.3 fontconfig's own cost

`fc-match sans-serif`, 20 alternated runs each (median [IQR]): warm cache
10.2 [9.9–12.5] ms without a filter, 10.8 [10.3–12.0] with 1.1.33's,
11.3 [10.1–14.2] with 1a; cold cache about 258 ms for every variant (reading
the font files dominates; the filter acts after). 1c needs its own cache
(a rule that renames fonts acts only when fontconfig reads the files): about
0.27 s once (first start at Kontrol or Maximum, and after the installed fonts
change), about 1.5 MB in `~/.cache/ike-browser/fontconfig`, then about 10 ms.

### 2.4 The masks: where the cost and the gain are

`fontcheck.Checker` measures in a profile of the same process, so through
the same filter; `findable()` is the names found plus every family of
`QFontDatabase.families()`; fingerprint.js `maskFonts` makes one `FontFace`
per name in every document and frame of a site at Kontrol or Maximum. The
catalogue therefore sets the number of masks.

Kontrol, a page with 30 frames (15 of the same site, 15 of another, so
separate processes), 5 loads after a warm-up per start:

| Variant | Masks | Page load ms, median [IQR] | CPU s per load | PSS after load, MB |
|---|---|---|---|---|
| 1.1.33 | 588 | 1514 [1455–1647] | 2.58 ± 0.67 | 1045 ± 14 |
| 1a | 585 | 1521 [1459–1679] | 2.52 ± 0.69 | 1032 ± 21 |
| 1a + 1c | 96 | **588 [556–616]** | **1.14 ± 0.12** | **765 ± 3** |
| 1.1.33 with no mask at all (reference only) | 0 | 400 [388–424] | 1.30 ± 0.73 | 668 ± 2 |
| Maximum: 1.1.33 / 1a + 1c | 588 / 96 | 1440 / 605 | 2.81 / 1.76 | 1049 / 766 |

588 masks cost about 36 ms and 12 MB per document on this machine, 96 about
6 ms and 3 MB. A variant with 1.1.33's fontconfig and 95 masks measured the
same as 1c: the cost is the number of masks, not fontconfig. Masks made
lazily (a `data:` source instead of bytes) do not help (44 against 50 ms for
1279 names). Start time and idle memory are the same in every variant.

**What the EPL keeps doing**: one mask per findable name (with 1c about 96,
the common name included: `installed()` lists it), the measurement and
`local()` handling in JavaScript, `fontcheck`, `KEPT`. Balanced and below
are unchanged (no filter, no masks). The filter stays global and read at
start.

### 2.5 Why 1c is not in 1.1.34

The interface of I.K.E. is drawn by Qt in the same process as the engine,
with the same fontconfig file. Qt chooses its fallback fonts by family name:
with every fallback family under one name it finds one font for that name
and cannot reach the others. Measured with Qt's own text layout at Kontrol
(the interface's font): Thai 12 and Ethiopic 6 empty boxes (`.notdef`
glyphs) in the samples, Tamil, Hindi and Telugu drawn in another font and
1.7 to 2.5 times wider (`tests/test_panel_texts_fit.py` found texts cut in
Tamil, Hindi, Nepali and Telugu). Pages were fine (the engine's fallback
chooses by characters). Pages and interface cannot get two fontconfig
files in one process, so 1c waits for another approach (for example a name
per script that is the same on every computer, which keeps Qt working but
gives back fewer masks). `tests/test_npl_134.py` now checks that the
interface draws these scripts at Kontrol.

## 3. Client hints (experimental, not in 1.1.34)

| Test (bare engine and I.K.E.) | Result |
|---|---|
| Qt's switch off before any page | navigations, subresources, another site's frame with `Permissions-Policy` delegation, `location.replace()`, a 302, `sendBeacon`, `fetch` keepalive: only `Sec-CH-UA`, `-Mobile`, `-Platform` (as Chrome before any negotiation) |
| Critical-CH | with the hints on the navigation restarts (one request more); off, it does not |
| Off while running, after a negotiation | the first navigation to the negotiated site still carries the 14 detailed hints; the next does not |
| Restart | Qt does not keep the negotiation on disk |
| `resetAll()` (called by `_identity` at every `apply_settings`) | does not turn the switch back on |
| JavaScript `getHighEntropyValues` | unchanged (the EPL reduces it) |

Bytes and CPU (Kontrol, a site asking 15 hints, 60 images): hint bytes per
request 517 → 104, request headers 968 → 553; the request check's time on
those requests 155 [139–181] → 92 [80–118] µs (fewer headers converted by
`httpHeaders()`, no `setHttpHeader`); pages without hints unchanged; page
times unchanged. The current reducer does not do the least work when the
hints are absent: `_common_network`, `_reduce_full_version` and `_referer`
each convert the whole header map; reading it once per request measured
168 → 153 µs, within noise.

What the EPL would keep with the switch: the reducer (sites at Kontrol or
Maximum while the global level is lower), JavaScript's values. Open for the
owner: the switch is per profile, so sites at Off or Compatibility and the
untouched Google, PayPal and Stripe requests would lose the detailed hints
too; the existing tests that expect the reduced hints would be rewritten.

### 3.3 The device memory (corrected in 1.1.34)

At Kontrol and Maximum fingerprint.js gives `deviceMemory` 8; the
`Sec-CH-Device-Memory` a site asked for carried the engine's value, the
computer's memory rounded (Chromium 140 caps it at 8): 4 on a 4 GB computer,
so the page saw two values and the real one. The request check now writes 8
there too, only where the engine already sends the hint. (This machine has
15 GB, so the header already said 8 here: the difference itself comes from
the code, not from a measurement on a smaller computer.)

## 4. Permissions

### 4.1 `StoreInMemory` (rejected)

| | `StoreOnDisk` (1.1.33) | `StoreInMemory` |
|---|---|---|
| Decisions already on disk | used without asking | ignored: the site asks again |
| The existing `permissions.json` | updated | neither read nor changed (same checksum); back to `StoreOnDisk`, the old decisions return |
| "Clear data → permissions" | empties the file | lists nothing and leaves the old file on disk |
| After a restart | the answers kept | everything forgotten; with quiet permissions a site's notifications are refused silently until the user clicks the sign |
| Site data (local storage, cookies) | kept | kept |
| Writes | one atomic write (temporary file + rename), about 80 bytes, per batch of decisions | none |
| Pages (30 frames) | 1514 ms | 1480 ms (noise) |

### 4.2 The defect it touched (corrected in 1.1.34)

The engine answers a site from a decision it keeps, without asking I.K.E.:
`WebPage._permission` never ran for it. A site allowed notifications kept
them after Settings → "always block notifications", restarts included
(measured in I.K.E.: still "granted", no question). Now (`webview.py`
`enforce_blocks`) a kept "allowed" of a blocked kind goes back to "ask" once
per profile and set of blocked kinds (new pages, Settings), and the next
question is refused as for any other site. Local fonts allowed at Balanced
were already refused at Kontrol by the EPL itself (measured).

## 5. Non-regression (existing tests, sandbox on)

`test_review_fixes`, `test_client_hints`, `test_fingerprint_125`,
`test_google_firefox`, `test_page_traces`, `test_privacy_124`,
`test_engine_privacy_129`, `test_sandbox`, `test_site_isolation`,
`test_site_workers`, `test_fp_coverage` on each variant: 1.1.33 132 passed,
7 failed because of the container (Google's sign-in pages, the release
signing tool, `test_n12`); 1a and 1c: the same, plus the test that checked
1.1.33's filter text (updated); the client-hints switch: plus 4 tests that
expect the reduced hints to be sent; `StoreInMemory`: the same as 1.1.33.
1.1.34's own tests: `tests/test_npl_134.py` (9 passed). The 1.1.34 build itself, sandbox on, from the source tree: 19 test files (fingerprinting in pages, frames and workers, coverage, Kontrol, Site Isolation, sandbox, site workers, languages, settings, Cover Your Tracks...), 231 tests, no failure besides two of `test_npl_134.py`'s first draft, corrected and passed since. The combined 1.1.34
head (the interface branch merged): `test_panel_texts_fit` failed with 1c in
(section 2.5), passed without it.

## 6. Real sites (the package with 1a and 1c, Kontrol)

These measurements were made with 1c in the package, before it was taken
out (section 2.5): the performance and the BrowserLeaks figures of the first
seconds belong to 1c; the private font result belongs to 1a and holds for
1.1.34.

**Performance**: 15 real sites that answer a data-centre address (several
news sites refuse it with 403: Repubblica, Corriere, the Guardian, the BBC,
Reddit...): Wikipedia, ANSA, CNN, ilMeteo, il Post, Il Sole 24 Ore, Sky TG24,
TGCom24, Libero, Aranzulla, MSN, YouTube, GitHub, IKEA, archlinux.org. Each
site loaded in a fresh start of 1.1.33 and of 1.1.34, alternated, three
rounds, the real filter lists, CPU counted per process (45 pairs):

| | 1.1.33 → with 1c |
|---|---|
| Masks per document | 585 → 96 |
| PSS after the page, per site | median −8.8 MB [IQR −28.2, −1.7], lower in 35 of 45 |
| CPU per page | median −1.2 % [IQR −12.9 %, +1.9 %], lower in 29 of 45; sum over the 15 sites 94.6 → 91.3 s (−3.6 %) |
| Load time | median −106 ms [IQR −487, +140]: within the network's noise |

The gain on real sites is smaller than on the 30-frame page because at
Kontrol I.K.E. already blocks most advertising frames (0 to 7 frames per site
here): it grows with the frames a page keeps and with the fonts installed.

**Privacy** (CreepJS and BrowserLeaks' font page; private fonts in
`~/.local/share/fonts/NotoCorp/` and `~/.fonts/LiberationCorp-Regular.ttf`):

| | 1.1.33 | with 1a and 1c |
|---|---|---|
| A style sheet's `local()` finds the private font (both sites, Kontrol and Maximum) | yes | no |
| BrowserLeaks with the masks ready | 12 fonts, 5 unique metrics, 586 masks | 12 fonts, 5 unique metrics, 96 masks |
| BrowserLeaks in the first seconds of a session whose font check has not run yet (first start, fonts changed, cache cleared: the 714 built-in names only) | 251 fonts, 109 unique metrics | 65 fonts, 18 unique metrics |
| CreepJS's font section | the same hash | the same hash |

**Compatibility** (tests/compat, the 44 sites of the campaign, real filter lists, dark mode on, 1.1.33 and 1.1.34 the same day): Kontrol identical on all 44 sites; Maximum identical except Amazon (FAIL with 1.1.33, ok with 1.1.34: the site's own variation, not attributed to the change). The failures common to both are the environment's, as in the campaign of 2026-11-28 (data centre, no GPU, software video).

## 7. Still to check on a real Arch or CachyOS computer

- The number of masks and the per-frame cost on an old computer without
  AVX2 and with a real graphics card (`fonts-findable.json`); the gain grows
  with the fonts installed (`noto-fonts-extra` adds many).
- Hindi, Thai and Arabic pages as people read them (the same files draw
  them; the review checked coverage and the font chosen, not the look).
- A Nerd Font installed as a package: it draws under the common name (no
  longer findable by its own name).
- Noto or DejaVu only in the user's own folder (not used at Kontrol and
  Maximum any more).
- The device memory on a computer with less than 8 GB.
- The first start at Kontrol after updating (one font read, about 0.3 s here).

## 8. 1.1.35: the fallback fonts in Regular and Bold only (the owner's go)

Measured on main 777f223 (1.1.34), Arch container as above, Kontrol. Three
ways to have fewer names for fingerprint.js to mask, compared with fontconfig
and Qt's own text layout (the interface):

| | Names | Pages: scripts with a font (21 tried) | Interface, 59 languages | Interface, scripts with no I.K.E. language (titles of tabs) |
|---|---|---|---|---|
| 1.1.34 | 584 | all | reference | reference |
| C4: one common name, the scripts of I.K.E.'s languages keep theirs | 183 | all | identical | Myanmar, Tibetan, Cherokee, Ethiopic: empty boxes; Sinhala, Khmer: another font |
| **C5: the other Noto families only in Regular and Bold** | **321** | all | identical | identical |

C5 is in 1.1.35 (`fontallow.CORE_FILES`). Speed against 1.1.34:

| | 1.1.34 | C5 |
|---|---|---|
| Masks per document | 585 | 322 |
| 30-frame page, 4 alternated rounds | 1264 ms [1190–1394] | **911 ms [853–960] (−28 %)** |
| CPU per load | 2.11 ± 0.31 s | **1.53 ± 0.12 s (−27 %)** |
| PSS after the load | 1005 MB | 941 MB |
| 15 real sites, 2 rounds, 30 pairs | | load time unchanged (−0.3 %, noise); CPU −1.1 %; memory median −4.8 MB a site |

The gain shows on pages that keep many frames and on computers with many
fonts; on ordinary sites at Kontrol most frames are already blocked.
Non-conflict, sandbox on: `test_npl_134` (private fonts hidden, the interface's
scripts, the new Regular/Bold test), `test_fp_coverage`, `test_fingerprint_125`,
`test_panel_texts_fit`, `test_languages`, the font allowlist's own test: all
passed. Lost: a page that asks a Light or Medium weight of a script's fallback
font gets Regular or Bold. A further cut (the serif and "UI" twins of 27 and
11 scripts, 38 names more) was not taken: little more speed, the serif look
of those scripts lost.

