# What the fingerprinting protection costs, and where it can be made lighter (1.1.44)

The owner's question (2026-12-04): how does 1.1.44 behave with the
fingerprinting protection on, and can some memory or processor be saved
without giving up any of I.K.E.'s functions or any of its protection? The
earlier studies said no for most ideas (docs/SPEED.md V-4;
[performance-audit-1.1.35](../performance-audit-1.1.35/REPORT.md) R-K1 and
R-EPL1; [npl-review.md](../npl-review.md) 2.5; [fontmask-names](../fontmask-names/README.md)).

## The short answer

- **Balanced costs little and nothing in it can be saved safely**: about 3.4 ms
  for a page and under 1 ms for a frame's own document, 0.3 MB for each
  document. Its largest single part is the engine's own (the first use of
  the WebGL interfaces in a new document) and cannot be put off without a
  page being able to see it (section 2).
- **Kontrol and Maximum cost four times as much, and three quarters of it was
  the font masks**: 255 blank fonts made again in every document and frame,
  about 9 ms and 1.3 MB each time. This part can be saved: most of the masked
  names are given a name no page can ask for, so they need no mask (section
  3). 255 masks become 43. On a page of 30 frames at Kontrol: the load from
  695 to 441 ms, the processor from 1.45 to 1.04 s, 19 MB less in the page and
  74 MB less in all of I.K.E.'s processes; the same at Maximum. A page finds
  exactly what it found before (nothing); a style sheet's `local()` and a
  shared worker find less than before.
- **A gap in the protection was found on the way, at every level, and is
  closed** (section 4): an empty frame written in the HTML of a frame's own
  document answered with the engine's real values.

Nothing here changes what a user sees: no setting, no menu, the same fonts
on pages and in the interface.

## 1. What the protection costs today

Measured on one machine (4 virtual cores, no graphics card, an Arch chroot with
Arch's own qt6-webengine 6.140.0-2, PyQt6 6.12.1, fontconfig 2.18.4 and the
fonts of noto-fonts, noto-fonts-cjk, noto-fonts-emoji, ttf-dejavu,
ttf-liberation and cantarell-fonts), I.K.E. started from the source with a
fresh profile for every run, the pages of the performance audit
(`performance-audit-1.1.35/scripts/make_pages.py`: `light.html`, and
`iframes.html` with 30 frames of the site) from a local server. Not measured on an old PC
without AVX2: a page's script is slower there, so the milliseconds below
are larger; what was measured here is which part costs what, and before
against after.

**Time of `fingerprint.js` in each document** (`hooks/prof.py`: a copy with time
marks, in memory only; `raw/prof-base-*.json`):

| | Balanced | Kontrol | Maximum |
|---|---|---|---|
| the page's own document | 3.3 ms | 14.7 ms | 12.0 ms |
| of which the font masks | - | 8.9 ms | 6.8 ms |
| of which WebGL | 1.2 ms | 2.4 ms | 1.8 ms |
| of which the frame guard | 0.6 ms | 0.5 ms | 0.9 ms |
| a frame's own document (its window already protected by the page) | 0.8 ms | 8.0 ms | 8.4 ms |
| of which the font masks | - | 7.5 ms | 8.2 ms |
| each empty frame, on the page's side | about 2.8 ms | | |

**The 30-frame page against the light page** (`hooks/mem.py`, medians;
`raw/mem-*.json`):

| | load | processor | memory of the page |
|---|---|---|---|
| protection off | 313 ms | 0.79 s | +16.5 MB |
| Balanced | 301 ms | 0.83 s | +25.2 MB |
| Kontrol, 255 masks | 687 ms | 1.31 s | +64.1 MB |
| Kontrol, 30 masks kept (measuring only) | 395 ms | 0.92 s | +29.4 MB |
| Kontrol, no mask (measuring only) | 331 ms | 0.81 s | +30.7 MB |

So Balanced adds about 0.3 MB for each document and no time one can measure
on a load; the masks add 9 to 12 ms and 1.3 MB for each document, and are
nearly all of the difference between Balanced and Kontrol.

## 2. What cannot be saved, and why

- **The WebGL part, later.** A third of Balanced's time is the first use of
  `WebGLRenderingContext` and `WebGL2RenderingContext` in a new document: the
  engine builds each interface when it is first touched (0.4 and 0.7 ms,
  `hooks/micro.py`, protection off), and the protection must touch both to
  put its answers there. Most pages never use WebGL, so doing it only when a
  page asks would save about 1.1 ms in every document and frame. No way was
  found that a page cannot see: an accessor on the window in place of the
  interface is told apart from the engine's own property with
  `Object.getOwnPropertyDescriptor`, and a page that keeps a function of the
  prototype before the protection reaches it would read the real card.
  Rejected: "pages must not be able to see I.K.E." and the protection come
  first.
- **The script's own text.** 246 KB, 28 % of it comments, given to every
  document. Measured by adding 2 MB of comment (`PAD` of `hooks/mem.py`,
  `raw/mem-balanced-pad.json`): the 30-frame page loads 180 ms later and all
  the processes together hold 9 MB more, so the text is kept a few times, not
  once for each document, and reading the 246 KB costs about 0.7 ms a document.
  Taking the comments out would save about 0.2 ms a document and needs a build
  step: not worth a new step.
- **Masks made later, or one mask for many names** (the earlier studies):
  a mask made only when a page uses a name answers later than the engine
  does, which a page can time; `url()` masks load after the first paint
  (performance-audit R-K1); one common name for all fallback families broke
  I.K.E.'s interface, because Qt chooses a fallback font by its family name
  (npl-review 2.5). 1.1.40 took the names from 322 to 255 by keeping only each
  font's first name (fontmask-names, variant A).

## 3. The saving: names no page can ask for

A mask exists for one reason: the family is installed, and a page that asks
for it **by its name** would learn so. Of the 255 names, 212 are the Noto
families of a single script ("Noto Sans Thai", "Noto Serif Ethiopic"...).
Nothing asks for those by name except pages that try: the engine and Qt
choose them by the characters to draw.

So I.K.E.'s fontconfig file (`ike/fontallow.py`, already written at the global
levels Kontrol and Maximum since 1.1.33) now adds a **key** to their family,
full and PostScript names: 128 random bits, made once for a profile and kept in
that file. "Noto Sans Thai" becomes "Noto Sans Thai 3f9c...". A page that asks
for "Noto Sans Thai" gets what a system without that font gives; it cannot
ask for the real name, because it cannot guess 128 bits. Thai text is still
drawn with that font, chosen by its characters. A name nobody can ask for
needs no mask.

- The families that the system's own fontconfig rules, or a desktop's
  interface font, ask for by name keep their names and their masks: Noto
  Sans, Noto Serif, Noto Sans Mono, the CJK, "UI" and emoji families, and
  everything that is not Noto (DejaVu, Liberation, Cantarell...): 43 names.
- **The key never reaches a page**: it is in no mask and in no script given
  to a page (`fontcheck.installed` leaves hidden names out); the one
  interface that lists font names, Local Font Access, was already refused at
  these levels and is now refused also to a site set to a lower level while
  names are hidden (`webview.blocked_kinds`).
- **I.K.E.'s own interface keeps the plain names**: Qt is told that "Noto Sans
  Thai" is the hidden family (`QFont.insertSubstitution`, a table the engine
  never reads), and the font chooser of "Customize the interface" shows plain
  names.
- Each font keeps a name of its own, so Qt's choice of a fallback font, which
  broke in 1.1.34's experiment, is unchanged.

### Measured

The same commit without and with the change, interleaved (`series.sh`; two
starts of each, five loads each, the first left out; `raw/fin-*.json`,
`raw/prof-new-*.json`):

| the 30-frame page | Kontrol before | after | Maximum before | after |
|---|---|---|---|---|
| masks in every document | 255 | 43 | 255 | 43 |
| load | 695 ms | 441 ms | 739 ms | 434 ms |
| processor, all processes | 1.45 s | 1.04 s | 1.50 s | 1.08 s |
| processor, the pages' processes | 0.98 s | 0.63 s | 1.02 s | 0.64 s |
| memory of the page, over the light page | +56.6 MB | +37.5 MB | +57.4 MB | +35.8 MB |
| memory of all of I.K.E.'s processes | 585 MB | 511 MB | 585 MB | 522 MB |
| `fingerprint.js` in the page's own document (light page) | 14.7 ms | 6.2 ms | 12.0 ms | 9.3 ms |
| `fingerprint.js` in a frame's own document | 8.0 ms | 2.5 ms | 8.4 ms | 2.9 ms |

Balanced, which has no masks, is as before (load 326 and 414 ms before, 364
and 363 after; +25.3 MB before, +25.8 after: the spread of the runs).

**Start** (`hooks/start.py`, three profiles of each, `raw/start.json`): to
the first window at Kontrol 1.49 s before and 1.61 s after on a profile's
first start (fontconfig's cache is made, as before), 1.29 s before and 1.24 s
after on the later ones; the font check of the first start, in the
background, 17.4 s before and 16.7 s after. No difference beyond the spread
of the runs.

### Protection, before and after

`hooks/protect.py`, at Kontrol and at Maximum (`raw/prot-*.json`); "before" is
the same commit without the change.

| what can find installed fonts | before | after |
|---|---|---|
| a page, 714 names of I.K.E.'s list | 0 | 0 |
| a page, the 586 family names of the system | 0 | 0 |
| a page, the hidden names with the key (which no page has) | - | 208 of 212 |
| a page, the hidden names with a wrong key or none | - | 0 |
| a dedicated worker | 0 | 0 |
| a shared worker without I.K.E.'s script, Kontrol (refused at Maximum) | 100 names | 58 names |
| a style sheet's `local()`, 1525 full and PostScript names | 929 load | 343 load |

The line "with the key" shows that the fonts are there and that only the key
hides them. The two last lines are what 1.1.33 left as known limits; they get
smaller because a hidden family has no name to ask for there either.

### What is drawn, before and after

`hooks/look.py`, `cmplook.py` (`raw/look-*.json`): five letters of each of 78
scripts. In pages, 465 samples (four generic families and a list starting
with "Noto Sans Thai", with three languages for the CJK scripts): the same
widths and heights, every one. In I.K.E.'s interface, 936 samples (the
interface font, bold, six named fonts and five script families asked for by
name): the same fonts, glyphs and widths, every one (16 samples differ only in
the order Qt lists two runs of the same line, and in the letter case of a
family's name as Qt reports a substituted family).

### Limits

- The global levels Kontrol and Maximum only, as the font file itself (a
  site set to Kontrol on its own has the masks only).
- The key is as secret as the profile: who reads the profile's files reads
  it, and then knows only which name to ask for on that profile.
- A rule of the user's own fontconfig file that asks for a hidden family by
  name ("use Noto Sans Devanagari for Hindi") no longer acts inside I.K.E. at
  these levels; fontconfig then chooses the script's font by its characters.
- A site that had been allowed the list of the local fonts at a lower level
  loses that permission when the global level becomes Kontrol or Maximum.
- The first start after the change makes fontconfig's cache of the system's
  fonts once more (as the first start at these levels always did), once for
  each profile.
- Fonts that are not Noto and have many families installed keep one mask
  each, as before.

## 4. A gap found on the way: an empty frame written in a frame's own HTML

While measuring frames: a document of a frame of the site, or of a `srcdoc`
frame, keeps the window of the empty document it replaces, which the page
around it had already protected. Its own copy of the protection saw that and
stopped (rightly: the work is done), but it also left the **new document
without a guard**, and the guard of the page around watches the empty
document that is gone. An empty `<iframe>` written in that document's HTML was
therefore never protected: canvas without noise, the real number of cores,
the real graphics card, at Balanced, Kontrol and Maximum, for that
document's own script and for the page around it. Three lines of script on
any page are enough (a `srcdoc` whose HTML holds an `<iframe>` and a
`<script>`): `scripts/pages/nest-srcdoc.html`, `nest-outer.html`.

The fix (`ike/resources/fingerprint.js`, `install` and `guard`): such a
document's own protection now sets the guard of the new document: the watch of
the parser while the document is built, `document.open` and `write`, the load
of a frame. The DOM hooks of the window are already there (the page's), so
they are not put a second time.

- `tests/test_frame_guard.py` plays both cases, read from inside the frame and
  from the page; it fails without the fix.
- **Cost**: 0.15 ms more for each document of a frame (`raw/prof-new-balanced.json`
  against `prof-base-balanced.json`: 0.8 -> 1.0 ms), nothing one can measure on
  the 30-frame page at Balanced (the table above). One lasting cost, the
  engine's own: a document that was ever watched by a `MutationObserver` pays
  a little for every node put in later, also after the watch has stopped
  (`hooks/mo.py`, protection off: 44 -> 50 ms for 40 000 insertions). Every
  page always paid it, since its own guard watches it while it is built; the
  frames of the site did not, only because they had no guard. A script in such
  a frame that inserts 40 000 nodes: 69 -> 92 ms, against 98 -> 103 ms for the
  same script in a page (`hooks/dom.py`, `raw/dom-*.json`); that is about half
  a microsecond for each insertion. No way to watch the parser without it was
  found: a frame written in the HTML can be reached through `window[0]` by
  the very next script, and nothing but the observer runs in between.

## 5. What was not changed

YouTube's ad blocking, menus, settings, the levels' meaning, what Balanced
does. No new dependency, no build step, no option.

## The files

- `scripts/`: `mkarch.sh` (the Arch system), `run.sh` and `prep.py` (one run of
  I.K.E. with a hook and a fresh profile), `series.sh` (the final series),
  `hooks/` (one measure each; `common.py` is shared), `summem.py`,
  `sumprof.py`, `cmplook.py` (the tables above), `mklocal.py` (the page of
  `local()` names), `pages/` (the pages made for
  this study; the others come from the performance audit's `make_pages.py`).
- `raw/`: what each run wrote.
