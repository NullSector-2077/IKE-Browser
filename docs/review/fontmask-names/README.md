# Font masks at Kontrol and Maximum: fewer names (experiment, not a release)

The owner's question after the 1.1.38 benchmark: can the font masks of
Kontrol and Maximum (`fingerprint.js` maskFonts, one blank face per findable
font name in every document and frame) be made lighter with the same
protection? 1.1.34 tried one common name for every fallback family (588 -> 96
masks) and broke I.K.E.'s own interface (docs/review/npl-review.md, 2.5).
Here: a name per script instead, and no second name for a weight.

`FONTX_VARIANT` (experiment only, read by the branch
`claude/font-names-experiment`'s `ike/fontallow.py` when it writes I.K.E.'s
fontconfig file; nothing changes without it):

- `A`: every font keeps only its first family name (fontconfig lists a
  weight's legacy name too: "Noto Sans CJK JP" and "Noto Sans CJK JP Light");
  a weight stays reachable with font-weight. Needs I.K.E.'s own fontconfig
  cache (a scan rule): `<cachedir>` in ~/.cache/ike-browser/fontconfig and the
  system font folders declared again with a salt.
- `B`: A, and the UI, Looped and Unjoined variants under their script's family
  (`mapB.json`).
- `C`: B, and the other styles of a script (Serif, Kufi, Naskh...) under
  "Noto Sans <script>" (`mapC.json`).

The maps were made from the families of Arch's noto-fonts, noto-fonts-cjk,
noto-fonts-emoji, ttf-dejavu, ttf-liberation and cantarell-fonts.
`frames.py` / `series.sh`: I.K.E. started at Kontrol, the 30-frame page of
tests/measure_perf.py, base / A / C interleaved.

## Results (2026-12-02)

Three machines of the same kind (4 vCPU, no graphics card, Arch chroot with
Arch's Qt WebEngine 6.140, the fonts above); the measures on one machine only,
the variants interleaved.

**Speed and memory** (`frames.py`, `series.sh`: I.K.E. started at Kontrol, the
30-frame page, 4 rounds x 2 starts x 7 loads, medians; `raw/`):

| | base | A | C |
|---|---|---|---|
| masks per document (`fontcheck.findable()`) | 322 | 255 | 214 |
| 30-frame page load | 1446 ms | 1296 ms (-10 %) | 1240 ms (-14 %) |
| CPU of every process for it | 2.42 s | 2.21 s (-9 %) | 2.19 s (-10 %) |
| memory (PSS, all processes) added by it | +629 MB | +598 MB (-5 %) | +540 MB (-14 %) |
| start, fresh profile (the font cache made) | 1.1-1.3 s | 1.35-1.7 s | 1.4-1.75 s |
| start, the next ones | 0.9-1.1 s | 1.0-1.1 s | 1.1-1.2 s |

**I.K.E.'s interface and pages** (`ui/RESULTS-ui.md`): test_npl_134's interface
test and test_panel_texts_fit pass in base, A and C. Qt's layout of 50 scripts:
no empty box in any variant; A draws every script with the same family and
width as base; C changes the width in 10 scripts (Thai +10 %, Khmer +9 %,
Bengali -13 %...: a script's UI and other styles under one name). Pages: 50
scripts, no missing glyph and the same widths in all three (the default
sans-serif; with C a page naming a script's Serif family gets its Sans).

**Protection** (`protection/RESULTS-protection.md`): 132 tests of 9 files pass
in A and C (base: the same, once a folder of the container was made writable).
The fingerprinting width test in a real page at Kontrol and Maximum: nothing
findable among the 714 names of fingerprint.js, the renamed names, and every
family of the system in A and C; in base 4 names were findable: the second
family names of four scripts of noto-fonts (Noto Sans EgyptHiero, ImpAramaic,
InsPahlavi, PsaPahlavi), which Qt does not list, so fontcheck gave them no
mask. A style sheet's local(): the same 61 of 333 names load in all three
(full and PostScript names, unchanged). A dedicated worker: nothing findable in
any variant.

**Decision (the owner): A, in 1.1.40** (ike/fontallow.py, without
`FONTX_VARIANT`; tests/test_font_names_140.py). C saves more but changes how
some scripts look in the interface and in pages, and needs a table of names
kept up to date; B was not measured on its own (15 names fewer than A).
