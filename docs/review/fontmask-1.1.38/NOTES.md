# Font masks at Kontrol/Maximum: memory (study for 1.1.38, started 2026-11-30)

The owner's request: the same protection (installed fonts hidden), less memory.
Not started in code. Only the first measure is done.

## Measured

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

## Known so far (R-K1, docs/review/performance-audit-1.1.35/open-points-1.1.36.md)

- Each document and frame gets one `FontFace` per name the engine can find
  (321 here), built from a 0.6 kB blank font.
- 1.1.37 shares one set between a page and its empty frames. A face of
  another realm masks the same way, and that was measured. But separate
  script instances (each top-level document and each frame's own document)
  cannot share their faces.
- Rejected, because the protection would differ:
  - `url()` masks (lazy): `fonts.check(…, "\uD800")` would tell masked names
    apart, and `fonts.load()` would fetch the `data:` font under the site's
    policy.
  - Masking only some documents: same-origin parents can measure a frame's
    text.

## Next

1. Find where the memory sits: the `FontFace` objects, each face's decoded
   font data, or the renderer's font caches. Compare a page with 321 faces
   against none, with PSS per renderer and `performance.memory` where
   available.
2. Try ideas that keep the protection byte-identical, each one checked by
   `tests/test_fingerprint_125_workers.py::test_every_context_finds_the_same_fonts`
   (Kontrol, Maximum):
   - a smaller blank font;
   - fewer faces by sharing one face per family across weights, if the engine
     matches it;
   - releasing the masks of documents that are gone.
3. Change nothing if no idea keeps the protection identical.
