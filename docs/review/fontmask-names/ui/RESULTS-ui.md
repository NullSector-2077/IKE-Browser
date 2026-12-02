# Font names at Kontrol: does the interface and do pages still draw every script? (variants A and C)

Measurement only, no browser code changed. Machine 2: Arch Linux chroot with Arch's Qt WebEngine, fonts
noto-fonts, noto-fonts-cjk, noto-fonts-emoji, cantarell-fonts, ttf-liberation, ttf-dejavu. I.K.E. at
`shield_level: strict` (Kontrol), `QT_QPA_PLATFORM=offscreen`, base = `FONTX_VARIANT` unset.
Raw results: `raw/`. Scripts: `scripts/test_ui_measure.py` (copied to `tests/` for the run only, not committed there).

## Results in short

| Check | base | A | C |
|---|---|---|---|
| `test_npl_134.py -k interface` (Thai, Ethiopic, Tamil, Hindi: 0 .notdef, family set) | pass | pass | pass |
| `test_panel_texts_fit.py` at Kontrol, whole file (`raw/panel-*.txt`) | pass | pass | pass |
| Qt layout, 50 samples: .notdef glyphs | 0 | 0 | 0 |
| Pages, 50 samples: missing glyphs (canvas pixels equal to U+10FFFD) | 0 | 0 | 0 |
| Pages, 50 samples: rendered width differs from base | - | none | none |
| Qt layout: family or width differs from base | - | none | 10 scripts |

- **A: identical to base** in every measurement (Qt family, Qt width, page width, .notdef, missing).
- **C: pages identical to base** (the engine's fallback chooses by characters). **Qt differs for 10 scripts**
  (marked ** below): the glyphs are all drawn (0 .notdef) but widths change, because the UI/Looped/style variants
  of a script now come from a different file: Thai 42.69 -> 46.83 (+10 %), Tamil 33.59 -> 35.17 (+5 %),
  Khmer 41.16 -> 44.97 (+9 %), Myanmar 69.14 -> 63.11 (-9 %), Bengali 27.53 -> 24.0 (-13 %),
  Sinhala 38.23 -> 36.41 (-5 %), Kannada 25.86 -> 24.8 (-4 %), Devanagari 23.59 -> 23.47, Gurmukhi 28.64 -> 28.75,
  Tibetan: "Noto Serif Tibetan" -> "Noto Sans Tibetan" (same width). None is the 1.7-2.5x widening seen in 1.1.34's attempt.
  Whether these widths break texts in the panels is not shown by `test_panel_texts_fit.py` (it passed), which
  runs in English-length texts plus the shipped languages with the desktop's font.
- The test machine's UI font is "Sans Serif" (no desktop). A screenshot per variant is in `raw/*-ui.png`; the
  toolbar and tab area (y < 153) is pixel-identical in base, A and C; the rest of the new-tab page differs only by the
  clock and the random greeting. The UI shown is English, so the screenshots do not show script differences:
  `raw/*-qt.json` does.

## Per script (Qt family and width in px at the interface font; page missing glyphs base / A / C)

Page widths (32 px sans-serif) are in `raw/*-pages.json`; they are equal in the three variants for every sample.
A page width check also compares each sample with a string of U+10FFFD of the same length (`tofuWidth`).
The missing-glyph test draws each character and U+10FFFD on a canvas and compares the pixels; checked first that
the canvas is deterministic at Kontrol and that an unassigned code point (U+1E7FF) is detected as equal to U+10FFFD
while Thaana U+0780 is not.

| Script | Qt family base | width | Qt family A | width | Qt family C | width | page missing b/A/C |
|---|---|---|---|---|---|---|---|
| arabic | DejaVu Sans | 33.73 | DejaVu Sans | 33.73 | DejaVu Sans | 33.73 | 0 / 0 / 0 |
| armenian | DejaVu Sans | 53.89 | DejaVu Sans | 53.89 | DejaVu Sans | 53.89 | 0 / 0 / 0 |
| balinese | N Sans Balinese | 29.02 | N Sans Balinese | 29.02 | N Sans Balinese | 29.02 | 0 / 0 / 0 |
| bengali | N Sans Bengali | 27.53 | N Sans Bengali | 27.53 | N Sans Bengali | 24.0 | 0 / 0 / 0 | **
| brahmi | N Sans Brahmi | 21.27 | N Sans Brahmi | 21.27 | N Sans Brahmi | 21.27 | 0 / 0 / 0 |
| cherokee | N Sans Cherokee | 30.78 | N Sans Cherokee | 30.78 | N Sans Cherokee | 30.78 | 0 / 0 / 0 |
| chinese | N Sans CJK KR | 48.0 | N Sans CJK KR | 48.0 | N Sans CJK KR | 48.0 | 0 / 0 / 0 |
| coptic | N Sans Coptic | 22.67 | N Sans Coptic | 22.67 | N Sans Coptic | 22.67 | 0 / 0 / 0 |
| cuneiform | N Sans Cuneiform | 35.0 | N Sans Cuneiform | 35.0 | N Sans Cuneiform | 35.0 | 0 / 0 / 0 |
| cyrillic | N Sans | 45.91 | N Sans | 45.91 | N Sans | 45.91 | 0 / 0 / 0 |
| devanagari | N Sans Devanagari | 23.59 | N Sans Devanagari | 23.59 | N Sans Devanagari | 23.47 | 0 / 0 / 0 | **
| emoji | N Color Emoji | 38.25 | N Color Emoji | 38.25 | N Color Emoji | 38.25 | 0 / 0 / 0 |
| ethiopic | N Sans Ethiopic | 25.08 | N Sans Ethiopic | 25.08 | N Sans Ethiopic | 25.08 | 0 / 0 / 0 |
| georgian | DejaVu Sans | 56.62 | DejaVu Sans | 56.62 | DejaVu Sans | 56.62 | 0 / 0 / 0 |
| glagolitic | N Sans Glagolitic | 32.7 | N Sans Glagolitic | 32.7 | N Sans Glagolitic | 32.7 | 0 / 0 / 0 |
| gothic | N Sans Gothic | 21.14 | N Sans Gothic | 21.14 | N Sans Gothic | 21.14 | 0 / 0 / 0 |
| greek | N Sans | 51.36 | N Sans | 51.36 | N Sans | 51.36 | 0 / 0 / 0 |
| gujarati | N Sans Gujarati | 36.23 | N Sans Gujarati | 36.23 | N Sans Gujarati | 36.23 | 0 / 0 / 0 |
| gurmukhi | N Sans Gurmukhi | 28.64 | N Sans Gurmukhi | 28.64 | N Sans Gurmukhi | 28.75 | 0 / 0 / 0 | **
| hebrew | DejaVu Sans | 31.75 | DejaVu Sans | 31.75 | DejaVu Sans | 31.75 | 0 / 0 / 0 |
| hieroglyphs | N Sans Egyptian Hieroglyphs | 33.84 | N Sans Egyptian Hieroglyphs | 33.84 | N Sans Egyptian Hieroglyphs | 33.84 | 0 / 0 / 0 |
| japanese | N Sans CJK KR | 84.0 | N Sans CJK KR | 84.0 | N Sans CJK KR | 84.0 | 0 / 0 / 0 |
| javanese | N Sans Javanese | 23.48 | N Sans Javanese | 23.48 | N Sans Javanese | 23.48 | 0 / 0 / 0 |
| kannada | N Sans Kannada | 25.86 | N Sans Kannada | 25.86 | N Sans Kannada | 24.8 | 0 / 0 / 0 | **
| khmer | N Sans Khmer | 41.16 | N Sans Khmer | 41.16 | N Sans Khmer | 44.97 | 0 / 0 / 0 | **
| korean | N Sans CJK KR | 33.09 | N Sans CJK KR | 33.09 | N Sans CJK KR | 33.09 | 0 / 0 / 0 |
| lao | DejaVu Sans | 51.44 | DejaVu Sans | 51.44 | DejaVu Sans | 51.44 | 0 / 0 / 0 |
| latin | N Sans | 65.8 | N Sans | 65.8 | N Sans | 65.8 | 0 / 0 / 0 |
| linearb | N Sans Linear B | 24.38 | N Sans Linear B | 24.38 | N Sans Linear B | 24.38 | 0 / 0 / 0 |
| malayalam | N Sans Malayalam | 51.53 | N Sans Malayalam | 51.53 | N Sans Malayalam | 51.53 | 0 / 0 / 0 |
| math | DejaVu Sans+N Sans | 39.55 | DejaVu Sans+N Sans | 39.55 | DejaVu Sans+N Sans | 39.55 | 0 / 0 / 0 |
| mongolian | N Sans Mongolian | 37.94 | N Sans Mongolian | 37.94 | N Sans Mongolian | 37.94 | 0 / 0 / 0 |
| myanmar | N Sans Myanmar | 69.14 | N Sans Myanmar | 69.14 | N Sans Myanmar | 63.11 | 0 / 0 / 0 | **
| nko | DejaVu Sans | 24.12 | DejaVu Sans | 24.12 | DejaVu Sans | 24.12 | 0 / 0 / 0 |
| ogham | DejaVu Sans | 26.61 | DejaVu Sans | 26.61 | DejaVu Sans | 26.61 | 0 / 0 / 0 |
| olchiki | N Sans Ol Chiki | 14.78 | N Sans Ol Chiki | 14.78 | N Sans Ol Chiki | 14.78 | 0 / 0 / 0 |
| oriya | N Sans Oriya | 27.91 | N Sans Oriya | 27.91 | N Sans Oriya | 27.91 | 0 / 0 / 0 |
| phoenician | N Sans Phoenician | 24.23 | N Sans Phoenician | 24.23 | N Sans Phoenician | 24.23 | 0 / 0 / 0 |
| runic | N Sans Runic | 37.42 | N Sans Runic | 37.42 | N Sans Runic | 37.42 | 0 / 0 / 0 |
| sinhala | N Sans Sinhala | 38.23 | N Sans Sinhala | 38.23 | N Sans Sinhala | 36.41 | 0 / 0 / 0 | **
| symbols | DejaVu Sans | 31.55 | DejaVu Sans | 31.55 | DejaVu Sans | 31.55 | 0 / 0 / 0 |
| syriac | N Sans Syriac Eastern | 35.0 | N Sans Syriac Eastern | 35.0 | N Sans Syriac Eastern | 35.0 | 0 / 0 / 0 |
| tamil | N Sans Tamil | 33.59 | N Sans Tamil | 33.59 | N Sans Tamil | 35.17 | 0 / 0 / 0 | **
| telugu | N Sans Telugu | 34.09 | N Sans Telugu | 34.09 | N Sans Telugu | 34.09 | 0 / 0 / 0 |
| thaana | (none) | 36.0 | (none) | 36.0 | (none) | 36.0 | 0 / 0 / 0 |
| thai | N Sans Thai | 42.69 | N Sans Thai | 42.69 | N Sans Thai | 46.83 | 0 / 0 / 0 | **
| tibetan | N Serif Tibetan | 32.17 | N Serif Tibetan | 32.17 | N Sans Tibetan | 32.17 | 0 / 0 / 0 | **
| tifinagh | DejaVu Sans | 67.39 | DejaVu Sans | 67.39 | DejaVu Sans | 67.39 | 0 / 0 / 0 |
| ucas | DejaVu Sans | 46.03 | DejaVu Sans | 46.03 | DejaVu Sans | 46.03 | 0 / 0 / 0 |
| vai | N Sans Vai | 19.0 | N Sans Vai | 19.0 | N Sans Vai | 19.0 | 0 / 0 / 0 |

## Notes and limits

- Thaana: Qt returns no glyph run (empty family, 0 .notdef) in all three variants including base: nothing is drawn by
  Qt for it on this machine, so it is not a difference between variants. In pages it draws (not tofu).
- Scripts without a Noto Sans file here (Arabic, Armenian, Georgian, Hebrew, Lao, N'Ko, Ogham, Tifinagh, UCAS,
  Symbols) use DejaVu Sans in Qt in every variant.
- The page test uses the default `sans-serif`; it does not test a page that asks a Noto family by its full name
  (which is where A and C remove names by design).
- One run per variant (the layouts and canvas hashes are deterministic); no timing was measured.
- 1.1.34's failure (Thai/Ethiopic empty, Tamil/Hindi/Telugu wide) did not appear with A or C: Thai and Ethiopic have
  0 .notdef, Hindi and Telugu keep their base width or within 1 %.
