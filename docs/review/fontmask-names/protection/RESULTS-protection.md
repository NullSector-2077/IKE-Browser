# Font protection of variants A and C against the base (verification only)

Arch Linux chroot (Arch's Qt WebEngine, noto-fonts, noto-fonts-cjk, noto-fonts-emoji,
cantarell-fonts, ttf-liberation, ttf-dejavu). No browser code changed. Script:
`test_fontx_protection.py` (copy it to `tests/` to run it with `run_ike`). Raw data: `raw/`.

## Summary

| | base | A | C |
|---|---|---|---|
| existing tests (9 files, 132 tests) | 131 passed, 1 failed (container, see 1) | 132 passed | 132 passed |
| `test_fallback_scripts_keep_regular_and_bold_only` | passed | passed | passed |
| masks `len(findable())` (Kontrol = Maximum) | 322 | 255 | 214 |
| names in the page at Kontrol, DETECT: list of 714 (a) | 0 | 0 | 0 |
| ... every family of the system's `fc-list` (586) (b) | **4** | 0 | 0 |
| ... the 56 names variant C renames (c) | 0 | 0 | 0 |
| same at Maximum | same as Kontrol | same | same |
| dedicated worker, 1277 names | 0 | 0 | 0 |
| `@font-face src: local()`, 333 names: loaded | 61 | 61 (same names) | 61 (same names) |
| `document.fonts` forEach / for-of / entries / size | 333 = the page's own faces only | same | same |

Nothing findable in A or C that is not findable in the base; in this setup the base is the weaker one.

## 1. Existing tests

Run: `tests/test_npl_134.py test_review_fixes.py test_fingerprint.py test_fingerprint_125.py
test_fingerprint_125_workers.py test_fp_coverage.py test_engine_privacy_129.py test_privacy_124.py
test_kontrol.py`, each as `FONTX_VARIANT=<v> archtest ...`.

- No test fails in every variant.
- Failure only in the base run (and so in no variant on its own):
  `test_fingerprint_125_workers.py::test_missing_fonts_measure_the_same`,
  `PermissionError: [Errno 13] ... /work/ike/tests/data/fingerprint-125/measure.html`: the test writes
  into a folder owned by root, the chroot user cannot. After `chmod 777` of that folder (permission only)
  the test passed in the base (re-run) and in A and C.
- `test_fallback_scripts_keep_regular_and_bold_only` passes in A and C and needs no update. It only
  looks at the Noto families of single scripts (it excludes Noto Sans, Noto Serif, Noto Sans Mono) and
  asks that none of them has a weight name (Light, Medium...), plus that ten scripts still have a font.
  A and C only remove names, so it cannot fail. What it does not see: the names `fc-list` shows under
  I.K.E.'s config (strict) are 321 (base), 250 (A), 209 (C); A and C drop the legacy weight names of the
  core families too (e.g. "Noto Sans CJK JP Light", "Noto Sans Black", "DejaVu Sans Condensed"; list in
  `raw/fcnames-*.txt`). If A or C is adopted, the test could also assert that.

## 2. Protection in a real I.K.E. page

`run_ike`, `shield_level` strict (Kontrol) and maximum, wait until `fontcheck.findable()` is not None,
load a page from 127.0.0.1, run `fontcheck.DETECT` on:
(a) `masked_names()` (714), (b) the families of `fc-list` without I.K.E.'s config (586, with
"Noto Sans CJK JP Light", "Noto Serif Thai"...), (c) the keys of `mapC.json` (56).

- Base: four names are found by a page at both levels: `Noto Sans EgyptHiero`, `Noto Sans ImpAramaic`,
  `Noto Sans InsPahlavi`, `Noto Sans PsaPahlavi`. They are second family names of fonts that are
  allowed (fc-list lists them), but they are not in the masks (322 masks: the list of 714 plus the
  families Qt lists). A and C do not have them: nothing is findable.
- A and C: nothing findable at either level, in any of (a), (b), (c).
- `@font-face { src: local("...") }` for 333 names (the renamed ones of mapC, every system family with a
  weight word, and a few others): 61 names load a font, **the same 61 in base, A and C**. They are
  matched by the font's full or PostScript name (e.g. "Noto Sans CJK JP Light", "Noto Sans Black"),
  which A and C do not change; not a difference between the variants. A name outside the allowed
  families loads nothing.
- `document.fonts`: forEach, for-of, entries and size show only the page's own 333 faces; no mask is
  visible, in every variant.

## 3. Workers

A dedicated worker served from the site (so it gets the protection), measuring with OffscreenCanvas
`measureText` the 1277 names of (a)+(b)+(c): nothing findable in base, A and C. (The same 1277 names in
the page: base 4, A 0, C 0.) No service worker was tested (no helper exists in the tests).
`test_fingerprint_125_workers.py` (11 tests) passes in A and C.

## Limits

One machine, one font set (Arch packages above), the chroot's Qt WebEngine, offscreen platform. The
names tested are those of this font set; another font package would need the same check.
