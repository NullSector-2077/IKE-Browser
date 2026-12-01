# Font masks at Kontrol/Maximum: memory (study for 1.1.38, 2026-11-30 / 12-01)

The owner's request: the same protection (installed fonts hidden), less memory.

**Result: nothing changed in the browser.** The memory is the engine's own cost
of one `FontFace` object per findable font name in every document, about
6–7 KiB each whatever the blank font holds. Every way to make fewer of them
changes the protection; the ways that keep it identical save nothing that can
be measured. Details below.

## First measure (before this study's work)

20 tabs of the audit's six local pages, with the 1.1.37 code, in the audit's
Arch chroot (llvmpipe, KWin 2560×1440). Two runs each; PSS of the whole tree, MB
(`scripts/masks20.sh`, `scripts/tabs_scale.py`):

| | total | main | renderers (n) |
|---|---|---|---|
| Balanced | 1,451 / 1,488 | 533 / 531 | 885 / 924 (21) |
| Maximum | 1,946 / 1,703 | 538 / 529 | 1,375 / 1,142 (22 / 21) |
| Maximum, masks off (`maskFonts` returns at once; a measuring copy only, never shipped) | 1,509 / 1,504 | 533 / 529 | 944 / 943 (21) |

So the masks are nearly all of Maximum's extra memory, 200–440 MB at 20 tabs.
The evolution session found +380 MB at 20 tabs with its own harness
(docs/review/evolution-1.1.37, REPORT 5.2).

## Environment of this study

The audit's chroot was not on this machine: rebuilt from nothing with
`scripts/setup-arch.sh` (Arch bootstrap of 2026-11-30, the same package
versions as the audit's `raw/environment.txt`: Python 3.14.10, PyQt6 6.12.1,
PyQt6-WebEngine 6.140.1, qt6-webengine 6.140.0 = Chromium 140, KWin 6.8.3
virtual 2560×1440, Mesa 26.3.1 llvmpipe; 4 vCPU Xeon 2.1 GHz, 16 GB, no GPU).
I.K.E. 1.1.37 built from `main` after #288 (`makepkg`) and installed;
`scripts/mkvar.sh` makes the two measuring copies (`v137` as installed,
`v137nomask` with `maskFonts` returning at once).

One difference from the audit's chroot: **587** names are findable here
(`fonts-findable.json`; 569 of them Noto families: Arch's `noto-fonts` of
2026-11-01 lists each script and weight as a family), against 321 there. The
cost per mask is the same; the cost per document scales with the number.

The base profile needs `welcome_done: true` in its settings (`setup-arch.sh`
sets it): without it every run stops at the welcome dialog and opens no page.

## Where the memory sits (step 1)

`make_facemem.py` writes a page that builds faces the way `maskFonts` does
(`new FontFace(name, blankBuffer, {unicodeRange: 'U+D800'})`, added to
`document.fonts`), and variants. 5,870 faces (10 × 587) in one document, in the
audit's minimal PyQt6 browser (no I.K.E. script); PSS of the page's renderer
25 s after loading, MiB, two runs each (`scripts/fm1.sh`–`fm4.sh`; each row
against "none" of its own batch):

| faces | renderer | over none | per face |
|---|---|---|---|
| none | 65.7 / 67.9 (`fm1`), 68.0 / 68.2 (`fm2`) | — | — |
| as the masks (0.6 kB blank font, added) | 111.2 / 111.3 | +43.2 | 7.5 KiB |
| the same, 16.6 kB font (a long name record) | 195.9 / 195.7 | +127.7 | 22.3 KiB |
| the same, 524-byte font (post format 3, one name) | 110.9 / 110.9 | +42.8 | 7.5 KiB |
| bytes that are not a font (the face fails to decode) | 107.1 / 107.2 | +39.1 | 6.8 KiB |
| `url(data:…)` faces, never loaded (nothing decoded) | 104.0 / 104.1 | +35.9 | 6.3 KiB |
| kept but not added to `document.fonts` | 105.5 / 105.6 | +38.8 | 6.8 KiB |
| all with one family name | 103.8 / 103.7 | +37.0 | 6.4 KiB |
| 10 same-origin frames × 587, each its own document | 111.7 / 112.1 | +35.2 over 10 empty frames (77.0 / 76.4) | 6.1 KiB |

With `gc()` called twice (V8's `--expose-gc`, `fm3.sh`, `fm4.sh`): the same
within 0.5 MiB (masks 110.7 / 111.0, not added 106.1 / 106.1, `url` 104.4 /
104.4, no descriptors 106.1 / 106.2, none 69.5 / 69.4): the memory is live,
not garbage waiting for a collection. Faces built and dropped (`drop`) leave
13.9 MiB (2.4 KiB per face) the renderer keeps after `gc()`; faces kept: 6.4
KiB per face.

So:

- **The font's bytes are about 1 KiB of the 7.5**: the decoded copy grows with
  the font (0.95 byte per byte, the 16.6 kB font), but a smaller font saves
  nothing measurable (524 against 608 bytes: 0.05 KiB per face), and not
  decoding at all saves 0.7 KiB.
- **Most of it is the face itself**: a `FontFace` that never loads anything
  costs 6.3 KiB, with or without descriptors, with one name or many; adding it
  to the document's set adds about 1 KiB.
- It is per face and per document: a frame's own document pays the same.

In I.K.E. 1.1.37 at Maximum, one tab, renderer PSS MiB, 40 s after loading
(`fm5.sh`; Balanced is not comparable here, it had a spare renderer):

| page | masks | masks off | difference |
|---|---|---|---|
| light.html (1 document) | 88.0 / 88.6 | 83.8 / 84.2 | +4.3 MB = 587 × 7.4 KiB |
| iframes.html (31 documents) | 228.0 / 227.6 | 117.5 / 117.5 | +110.3 MB = 31 × 3.6 MB (6.1 KiB per face) |

This explains the first measure: 20 tabs of the six pages hold about 110–140
documents (each iframes.html tab 31), at 321 masks × 6–7 KiB ≈ 2.1 MB each.

**Documents that are gone release their masks** (step 2, third idea, already
true): one tab navigated 20 times, then 15 s (`fm6.sh`, `hooks/navretain.py`):

| 20 navigations of | masks | masks off | difference | one document's masks |
|---|---|---|---|---|
| light.html | 111.9 / 112.3 | 98.8 / 107.7 | +4.6 … +13.1 | 4.3 |
| iframes.html | 277.8 / 285.7 | 151.4 / 150.9 | +126 … +135 | 110 |

Kept masks of 20 pages would be 86 MB and 2.2 GB; the difference is about one
page's worth (the last one, plus what the engine has not collected yet).

## The ideas (step 2)

| idea | protection | memory | decision |
|---|---|---|---|
| a smaller blank font | the same | nothing measurable (0.05 KiB per face) | no |
| one face per family across weights | each name a page can ask for needs its own face (a face has one family name; "Noto Serif Hebrew Black" is a name of its own) | — | not possible |
| releasing the masks of documents that are gone | — | already released (above) | nothing to do |
| a font that fails to decode | not tried in I.K.E.: the faces' state changes (error instead of loaded) and the engine writes an "OTS parsing error" for every face of every document | 0.7 KiB per face (9 %) | no |
| `url()` masks (lazy, one decoded font shared) | differs (rejected before: `fonts.check(…, "\uD800")` tells masked names apart, `load()` fetches under the site's policy) | 1.2 KiB per face at most | no |
| masking only some documents | differs (rejected before: same-origin parents measure a frame's text) | — | no |
| a frame's own instance taking its parent instance's faces | needs a channel between two instances; in a frame's first document the parent page could have changed anything in the frame's realm before the frame's instance starts (the reason `ownInstance` reads instead of calls), and faces a page can reach can be changed (`family`, `unicodeRange` are writable) | up to 3.6 MB per same-origin frame | no: a new way in, against "never weakened" |

No idea keeps the protection identical and saves memory, so nothing was
changed: `tests/test_fingerprint_125_workers.py::test_every_context_finds_the_same_fonts`
was not needed, since `fingerprint.js` is the same as in 1.1.37.

## What could still help (not done; for the owner to decide)

- The number of names is what scales: 321 or 587 depending on the fonts
  installed. Fewer installed font families (for example without the hundreds
  of Noto families) means fewer masks; that is the user's system, not I.K.E.
- A real change needs the engine: a `FontFace` costs about 6 KiB in Qt
  WebEngine 6.140 (Chromium 140) whatever it holds.

## Files

- `scripts/setup-arch.sh`: the chroot rebuilt as for this study.
- `scripts/mkbase.sh`: the base profile; `scripts/mkvar.sh`: the measuring copies.
- `scripts/make_facemem.py`: the study's pages and font variants.
- `scripts/fm1.sh`–`fm6.sh`, `scripts/hooks/navretain.py`: the batches above, in order.
- `scripts/masks20.sh`, `scripts/tabs_scale.py`: the first measure.
- `raw/results.tar.gz`: every result of `fm1`–`fm6` (JSON and text, no logs).
