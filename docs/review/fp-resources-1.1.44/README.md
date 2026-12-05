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
  about 9 ms and 1.3 MB each time. This part can be saved: I.K.E.'s font
  file now makes the name of every installed family useless to a page, so
  the masks are not needed (section 3). 255 masks become 2. On a page of 30
  frames at Kontrol: the load from 782 to 453 ms, the processor from 1.52 to
  1.04 s, 29 MB less in the page and 79 MB less in all of I.K.E.'s processes;
  the same at Maximum. Kontrol now costs about what Balanced does.
- **The protection is better, not only as good**: a page that measures text
  finds no installed font, as before; and the three ways round the masks are
  closed. A style sheet's `local()` loaded 929 font names and loads none, a
  shared worker found 100 families and finds none (the limits 1.1.33 left
  open), and a page asking in bold or italic found 91 of the 255 masked names
  and finds none (a gap older than this change, found by the check of the
  languages, section 5).
- **A gap in the protection was found on the way, at every level, and is
  closed** (section 4): an empty frame written in the HTML of a frame's own
  document answered with the engine's real values.
- **Every language is drawn as before** (section 5, the owner's second
  question, 2026-12-05): every character of Unicode 16 in pages and in the
  interface, the real text of 348 Wikipedia languages and 62 live sites in
  about 50 languages, and I.K.E.'s own interface in each of its 60
  languages, before against after. One kind of text is drawn with another
  font, and it is the gap in bold and italic being closed: bold or italic
  text for which a page names an installed family, in a script the page's
  other fonts do not have (one button on one of the live sites).

No setting and no menu changes, and I.K.E.'s interface is drawn with the same
fonts.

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

## 3. The saving: no installed family answers to its name

A mask exists for one reason: the family is installed, and a page that asks
for it **by its name** would learn so. Nothing else needs to ask for an
installed family by its name: the engine's generic families are set to
Chrome's names (Arial, Times New Roman, Courier New, Monospace;
`shields.CHROME_FONTS`), and for a text no listed font has, the engine and Qt
choose a font by the characters to draw.

So I.K.E.'s fontconfig file (`ike/fontallow.py`, already written at the global
levels Kontrol and Maximum since 1.1.33) now makes the name of every installed
family useless to a page, with two rules.

1. **Hidden names.** A **key** (128 random bits, made once for a profile and
   kept in that file) is added to the family name of the 212 Noto families of
   a single script ("Noto Sans Thai" becomes "Noto Sans Thai 3f9c..."), and to
   the full and PostScript names of every font, the names a style sheet's
   `local()` asks by. A page cannot ask for the real name, because it cannot
   guess 128 bits. Thai text is still drawn with that font, chosen by its
   characters.
2. **Refused requests.** The other 43 families must keep their names, because
   the system's own fontconfig rules ask for them by name: Noto Sans, Noto
   Serif, Noto Sans Mono, the CJK, "UI" and emoji families, and everything
   that is not Noto (DejaVu, Liberation, Cantarell...). For these the page's
   **request** is changed instead. A rule read before the system's own turns
   a request that names one of them into a request for a name no font has,
   followed by hidden families. The engine takes a font for a name only when
   the font carries that name; what fontconfig now answers never does, so the
   engine treats the family as not installed and goes on to the next font of
   the page's list, as on a computer without it. Arimo, Cousine and Tinos,
   names the engine takes Liberation for by its own table, are refused too.

The first rule alone was this change's first step (43 masks left, and the
limits below it still open); the second closes the rest.

The refusal recognises the engine's request for a page's text by what only
that request carries ("scalable" and a width). Everything else is left alone,
and was measured so:

- **The generic families and the engine's last resort** (Arial, Times New
  Roman, Courier New, Monospace, Sans): they are not the names of installed
  families, and answer as before (`hooks/aliases.py`: 32 names that are not a
  font's own, in three styles before three generic families, 288 sizes, the
  same before and after at Kontrol and at Maximum).
- **The choice of a font by the characters of a text**: the request names no
  family (section 5: every character of Unicode).
- **Qt's requests**, for I.K.E.'s interface and its fallback fonts: they say
  neither "scalable" nor a width (section 5).
- **The PDF viewer's requests** for a font a document names without carrying
  it. The viewer takes whatever font answers, so a first version of the rule,
  which caught its requests too, drew such a document in another font (found
  before anything was pushed, with a PDF made for it: `mkpdf.py`,
  `hooks/shot.py`). The viewer's request carries no width, and is now left
  alone: the same picture as before, pixel for pixel, at Kontrol and Maximum.
- **A desktop that names its interface font** (KDE with "Noto Sans" or
  "DejaVu Sans", simulated with Qt's own KDE theme, `named-desktop.sh`): every
  character in pages and in the interface as before.

What follows from the two rules:

- **A name nobody can ask for needs no mask**: 255 masks become 2 (the alias
  names "Serif" and "Sans Serif", which Qt lists among the families).
- **The measure decides, not the rule.** `fontcheck.py` still asks the engine,
  in its hidden page, for every name of its list and every installed family
  without a key. A hidden family is left out (its name with the key must not
  reach a page); a refused family gets no mask only while the measure does
  not find it. Should the refusal not act (an engine that changes its
  request; a system without the Noto script fonts a refused request goes on
  to, where fontconfig can answer with the very family asked for), the
  family is found and masked as before. Seen at work during the study: a
  version of the rule that did not act left the 43 masks in place by itself.
- **The key never reaches a page**: it is in no mask and in no script given
  to a page; the one interface that lists font names, Local Font Access, was
  already refused at these levels and is now refused also to a site set to a
  lower level while names are hidden (`webview.blocked_kinds`).
- **I.K.E.'s own interface keeps the plain names**: Qt is told that "Noto Sans
  Thai" is the hidden family (`QFont.insertSubstitution`, a table the engine
  never reads), and the font chooser of "Customize the interface" shows plain
  names.
- Each font keeps a name of its own, so Qt's choice of a fallback font, which
  broke in 1.1.34's experiment, is unchanged.

### Measured

The same commit without and with the change, one run after the other with
nothing else running (`series.sh`; three starts of each, five loads each, the
first left out, the median of the three; `raw/res-*.json`, `raw/prof2-*.json`):

| the 30-frame page | Kontrol before | after | Maximum before | after |
|---|---|---|---|---|
| masks in every document | 255 | 2 | 255 | 2 |
| load | 782 ms | 453 ms | 882 ms | 413 ms |
| processor, all processes | 1.52 s | 1.04 s | 1.62 s | 1.00 s |
| processor, the pages' processes | 1.04 s | 0.63 s | 1.13 s | 0.59 s |
| memory of the page, over the light page | +57.4 MB | +28.4 MB | +57.3 MB | +31.0 MB |
| memory of all of I.K.E.'s processes | 561 MB | 481 MB | 561 MB | 484 MB |
| `fingerprint.js` in the page's own document (light page) | 15.1 ms | 4.9 ms | 12.8 ms | 7.3 ms |
| `fingerprint.js` in a frame's own document | 10.0 ms | 1.3 ms | 9.4 ms | 1.2 ms |

Kontrol is now close to Balanced, which has no masks and is as before (load
370 ms before and 378 after, processor 0.95 and 0.94 s, +25.3 and +25.9 MB,
457 MB in all both times). The first step alone (43 masks) had given 695 ->
441 ms, 1.45 -> 1.04 s and 74 MB less in all at Kontrol, in a series of its
own (`raw/step1/`); the milliseconds of two series are not to be compared,
the before and after of one are.

**Start** (`hooks/start.py`, three profiles of each, `raw/start.json`): to
the first window at Kontrol 1.35 s before and 1.34 s after on a profile's
first start (fontconfig's cache is made, as before), 1.12 s before and 1.13 s
after on the later ones; the font check of the first start, in the
background, 16.75 s before and 16.72 s after. No difference.

### Protection, before and after

`hooks/protect.py` and `hooks/boldfind.py`, at Kontrol and at Maximum
(`raw/prot-*.json`, `raw/bold-*.json`); "before" is the same commit without
the change, "first step" the hidden names alone.

| what can find installed fonts | before | first step | after |
|---|---|---|---|
| a page, 714 names of I.K.E.'s list | 0 | 0 | 0 |
| a page, the 586 family names of the system | 0 | 0 | 0 |
| a page asking in bold, a text of many scripts (section 5) | 91 names | 33 | 0 (the alias "Serif" answers) |
| the same in italic | 85 names | 27 | 0 (the alias "Serif" answers) |
| a dedicated worker | 0 | 0 | 0 |
| a shared worker without I.K.E.'s script, Kontrol (not started at Maximum) | 100 names | 58 | 0 |
| a style sheet's `local()`, 1525 full and PostScript names | 929 load | 343 | 0 |
| a page, the hidden names with a wrong key or none | - | 0 | 0 |
| a page, the hidden names with the key (which no page has) | - | 208 of 212 | 1 |

The two lines of the worker and of `local()` are what 1.1.33 left as known
limits, and the two in bold and italic the gap of section 5: all four are
closed. The last line: with the key, the first step's hidden families
answered to their names, which showed that the fonts are there and that only
the key hid them; now a request with the key holds a refused word too, and
only the family a refused request goes on to answers.

### What is drawn, before and after

`hooks/look.py`, `cmplook.py` (`raw/look-*.json`): five letters of each of 78
scripts. In pages, 465 samples (four generic families and a list starting
with "Noto Sans Thai", with three languages for the CJK scripts): the same
widths and heights, every one. In I.K.E.'s interface, 936 samples (the
interface font, bold, six named fonts and five script families asked for by
name): the same fonts, glyphs and widths, every one (14 samples differ only in
the order Qt lists two runs of the same line, and in the letter case of a
family's name as Qt reports a substituted family). The complete check, with
every character, is section 5.

### Limits

- The global levels Kontrol and Maximum only, as the font file itself. A site
  set to Kontrol on its own has the masks only, and what a mask does not
  hide (a family asked for in bold or italic, `local()`, a shared worker).
- **The system's alias names answer, as on every Linux.** "Sans", "Serif" and
  "Monospace" are fontconfig's own names for its default fonts, not the names
  of a font. A page that asks for one gets the default font of the common
  packs, before and after alike ("Serif" has a mask, and is seen through it in
  bold or italic like every masked name was). They say which of the common
  packs comes first on the computer, which the generic `monospace` (left as it
  is since 1.1.25, for the workers) and the characters a page sees drawn say
  too. Changing what they answer would change what pages look like.
- Without the Noto script fonts (no `noto-fonts` package) a refused request
  has no hidden family to go on to, and fontconfig can answer it with its
  default font; when that is the very family asked for, the page finds it.
  The measure sees this and the family keeps its mask, as before the change.
- A bold or italic text for which a page names an installed family, in a
  script the page's other fonts do not have, was drawn with that family
  through the gap of section 5. It is now drawn with the script's default
  font, as the same text in the regular style always was at these levels.
- A style sheet that offers an installed font with `local()` before a file to
  download now downloads the file, as on a computer without the font.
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

## 5. The complete check of the languages

The owner's second question (2026-12-05): are all languages still drawn
well after the change, on real sites too? The earlier attempts had hurt
scripts: one common name for every fallback family made I.K.E.'s own
interface lose scripts ([npl-review.md](../npl-review.md) 2.5), and a name
for each script changed the width of ten scripts
([fontmask-names](../fontmask-names/README.md), variant C). Here every
family keeps a name of its own (its own plus the key), so fontconfig still
tells them apart; the check below is the proof. "Before" is the same commit without the
two changes, in the same system, one run after the other. The whole check was
run for the first step, and run again from the start for the final rules:
the numbers are the final ones.

| what | how much | drawn differently |
|---|---|---|
| every character of Unicode 16.0 in a page, four generic families, Kontrol and Maximum (`hooks/chars.py`, `cmpchars.py`) | 154 998 characters x 4, in 1270 ranges | 0 |
| the same in I.K.E.'s interface: the font and glyph Qt takes for each character, eight fonts (the interface's, its bold, serif, monospace, and Noto Sans, DejaVu Sans, Cantarell and Liberation Sans asked for by name; `hooks/qtchars.py`), Kontrol and Maximum | 154 998 x 8 | 0 |
| each installed family asked for by its plain name in the interface | 253 families | 0 (Qt's own three aliases answer as before) |
| names that are not a font's own, in a page: the system's aliases, the names every system answers to, common names of other systems, regular, bold and italic (`hooks/aliases.py`), Kontrol and Maximum | 32 names, 288 sizes | 0 |
| a window with tab titles of many scripts, a label and a page of 50 scripts, as pictures (`hooks/uilook.py`) | 3 pictures, Kontrol | 0 pixels |
| a PDF that names its fonts without carrying them, in the viewer (`mkpdf.py`, `hooks/shot.py`), Kontrol and Maximum | 1 picture | 0 pixels |
| a page of special cases (`pages/special.html`): emoji sequences, a formula, form controls, system fonts, lines that name installed families | 1 picture, Kontrol and Maximum | two italic pieces (below) |
| the interface font set by its name in a theme of the user's ("Noto Sans", "DejaVu Sans"): every character in pages and in the interface | 154 998 x 4 and x 8, twice | 0 |
| a desktop that names its interface font (KDE's settings, simulated; `named-desktop.sh`): every character in pages and in the interface, Kontrol | 154 998 x 4 and x 8, twice | 0 (and 255 masks -> 2, 91 names in bold -> 0, there too) |
| the real text of every Wikipedia language, saved copies of the main pages (`fetchwikis.py`, `hooks/sites.py`, `cmpsites.py`) | 348 languages, 134 787 pieces of text, 133 625 single characters, Kontrol and Maximum | 0 |
| live sites in about 50 languages, news services mostly, Kontrol (`sites-live.txt`) | 62 sites, 8145 pieces, 8940 characters | 1 piece (below) |
| the same at Maximum | 62 sites | not finished when this was written: the run for the final rules was still going (the first step's run: the same single piece) |
| the same at Balanced (the frame guard's change only; the first step's runs, three) | 62 sites; 8168, 8163 and 8231 pieces; 8948, 8981 and 8969 characters | 0 |

- The one piece is the bold button of an Odia news site that names "Noto
  Serif Oriya" (below): the kind of text the closed gap changes.
- `hooks/sites.py` builds a piece's font from its parts, because on 11 of the
  live sites the computed `font` of some elements is empty (a stretch given
  in per cent).
- The characters no installed font has are the same before and after (73 632
  of 154 998 in the test system, 74 058 for serif), and Kontrol and Maximum
  draw every range alike.
- The characters counted as boxes on the sites are invisible ones (no-break,
  zero-width and ideographic spaces, direction marks) and a few that no
  installed font has (rare Han, a script newer than the fonts, a private-use
  character): 310 on the Wikipedia pages, before and after; 20 on the live
  sites, before and after.
- The pictures of the live sites of the first step's run were looked at one by one for the scripts
  most at risk: Odia, Kannada, Malayalam, Sinhala, Tamil, Telugu, Thai,
  Tibetan, Khmer, Lao, Thaana, Georgian, Armenian, Urdu, Pashto, Tigrinya,
  Amharic, Bengali, Burmese, Gujarati, Hindi. All are drawn as text.
- Console errors on the live sites change from one visit to the next (ads,
  counters and embedded players of third parties: 51 before, 54 after, on
  different sites each way); none names I.K.E.'s scripts.
- A printed PDF does not hold the key (the names in it are the font files'
  own); it has the same size as before.
- **Found, and older than the change**: I.K.E.'s interface shows Thaana (the
  script of Dhivehi) as boxes in a tab's title, at every level and before
  the change alike, while pages draw it. Qt's own choice of fonts; not
  touched here.

### I.K.E.'s own 60 languages

The owner's third question (2026-12-05): does it work with every language
I.K.E. itself comes in? The interface has 60: English and the 59 packs of
`ike/resources/lang`, each complete (the 1785 texts of the reference, the
same placeholders, none empty). The 54 languages of the page translator are
all among them. Before against after, at Kontrol and at Maximum:

| what | how much | drawn differently |
|---|---|---|
| every text of every language as Qt lays it out, in the interface's font and its bold (`hooks/uitexts.py`) | 60 languages, 106 284 different texts | 0 |
| the same texts as the web engine draws them (I.K.E.'s own pages), with the language set, two fonts | 106 284 | 0 |
| texts with a character no font has, interface and pages | | 0 before, 0 after |
| I.K.E. started in each language, as pictures: the 14 pages of the Settings (but Downloads), the 11 menus of the menu bar, the ☰ menu and the window on I.K.E.'s error page (`hooks/uilang.py`, `cmplangs.py`) | 60 languages x 26 pictures = 1560, at each level | the error page of the four languages written from right to left, by its own fix (below); 0 pixels in the other 1556 |

- Every run did start in its language (the result says which).
- Two pictures are left out of the count because they change between two
  runs of the same code: the new tab page (its greeting and clock) and the
  Downloads page (it shows the folder of the run's fresh profile).
- Looked at one by one at Kontrol: Arabic, Persian, Hebrew and Urdu (the
  interface turned from right to left), Hindi, Marathi, Nepali, Bengali,
  Tamil, Telugu, Thai, Georgian, Armenian, Japanese, Korean, Chinese. All are
  drawn as text.
- A first run of `uitexts.py` reported differences in the interface for the
  languages that mix two scripts in one text: Qt lists the runs of a line in
  an order that changes from one start to the next. `drawn()` now puts them
  in the order of their place; the families and glyphs were the same.
- **Seen in these pictures and fixed in a commit of its own**: I.K.E.'s error
  page was not turned for the languages written from right to left (its text
  stayed on the left, the full stop on the wrong side), before the change
  alike. `ike/errorpage.py` now follows the interface's direction
  (`tests/test_error_page_direction.py`), so that one picture differs for
  Arabic, Persian, Hebrew and Urdu, and only there.

### The gap in bold and italic, and what closing it changes

The first run of this check found one piece of text drawn differently: a
button of an Odia news site asks for `600 18px "Noto Serif Oriya"`, 101.95
pixels wide before and 113.27 with the hidden names. With them it is drawn
exactly as a font that is not installed is (the script's default font, as the
same family in the regular style was drawn before too). Before, it was drawn
with the **real** Noto Serif Oriya, although that name was masked.

The cause is the engine's: for a bold or italic text whose character no
listed font has, Blink first asks the system for the first family of the
list in its regular style and makes it bold or slanted itself
(`FallbackOnStandardFontStyle`), past any font face declared with that name.
A mask is a font face, so a mask never hid a family from this question:
with a text of many scripts in bold, a page found **91 of the 255 masked
names** (85 in italic), none in the regular style, which is the style the
font check and the earlier tests asked with (`hooks/boldfind.py`,
`raw/bold-*.json`, in the page's own script world, by the size of a span).

The hidden names closed it for the 212 families they hide; 33 names were
left (27 in italic), the families that keep their names. The refused
requests close those too: **0 names in bold and 0 in italic**, at Kontrol and
at Maximum; `tests/test_font_hidden_names.py` asks it for every family.

What closing it changes on a page is that one kind of text: **bold or italic,
in a script the page's other fonts do not have, for which the page names a
family that is installed**. It is now drawn with the script's default font,
as the same text in the regular style always was at these levels, and as on
a computer without that family. `pages/special.html` shows it on purpose
(`hooks/shot.py`): of its lines in Latin, Japanese, Chinese, Hindi, Thai and
Arabic, each naming an installed family in regular, bold and italic, two
italic pieces differ. The Japanese line names "Noto Serif CJK JP": its italic
was the only piece of the line in the serif face, and is now sans like its
regular and bold. The Arabic line names "Noto Naskh Arabic": its italic is
now the script's default font, slanted, like the rest of the line. The rest
of that page is the same picture before and after: emoji sequences (flags,
skin tones, families), a MathML formula, form controls, the system fonts
(`caption`, `menu`, `system-ui`...).

### Resources on the real pages

The same runs, all of I.K.E.'s processes, before and after one after the
other. A mask cost about 10 ms and 1.3 MB for each document: a page with one
document saves that once, a page with many frames (advertisements, embedded
players, comments) saves it for each. So the saved Wikipedia pages, one
document each, gain little, and the 30-frame page of section 3 gains much;
real sites are in between. Live sites change between two visits (other
advertisements, other news), so their line shows the direction only.

| | Kontrol before | after | Maximum before | after |
|---|---|---|---|---|
| 348 saved Wikipedia pages, time of the loads | 65 s | 61 s | 67 s | 61 s |
| processor | 296 s | 295 s | 307 s | 288 s |
| memory at the end | 758 MB | 754 MB | 758 MB | 749 MB |
| 62 live sites, time of the loads | 182 s | 157 s | not finished | |
| processor | 131 s | 128 s | not finished | |

The first step's runs of the same pages, made in other sessions of the test
system, are not comparable with these and are not shown.

Balanced, where only the frame guard changed (the first step's runs, three
each way in turn): the loads 159, 158, 153 s before and 159, 152, 154 s
after; the processor 115.7, 119.9, 118.6 s before and 121.2, 119.1, 126.4 s
after. The loads are the same; the processor's means are 3 % apart (118 and
122 s) with runs of the two that cross, so the cost of the frame guard on
real sites is somewhere between nothing and a few per cent of processor,
and no time one can see.

## 6. What was not changed

YouTube's ad blocking, menus, settings, the levels' meaning, what Balanced
does. No new dependency, no build step, no option.

## The files

- `scripts/`: `mkarch.sh` (the Arch system), `run.sh` and `prep.py` (one run of
  I.K.E. with a hook and a fresh profile), `series.sh` (the final series),
  `hooks/` (one measure each; `common.py` is shared), `summem.py`,
  `sumprof.py`, `cmplook.py` (the tables above), `mklocal.py` (the page of
  `local()` names), `pages/` (the pages made for
  this study; the others come from the performance audit's `make_pages.py`).
  For section 3: `hooks/protect.py`, `boldfind.py`, `aliases.py`, `shot.py`
  (a page as a picture), `mkpdf.py` (a PDF that names its fonts),
  `named-desktop.sh` (a desktop that names its interface font).
  For section 5: `hooks/chars.py`, `qtchars.py`, `uilook.py`, `sites.py`,
  `uitexts.py`, `uilang.py`; `cmpchars.py`, `cmpsites.py`,
  `cmplangs.py`; `fetchwikis.py` and
  `sites-wiki.txt` (the Wikipedia languages), `sites-live.txt`; `run.sh`
  takes `NET` and `NET_CA` to reach real sites through a proxy.
- `raw/`: what each run wrote, for the final rules; `languages.txt` and
  `interface-languages.txt` are what the comparison scripts printed.
  `raw/step1/`: the same for the first step (the hidden names alone, 43
  masks), kept because the Balanced runs and the table of section 3 refer
  to it.
