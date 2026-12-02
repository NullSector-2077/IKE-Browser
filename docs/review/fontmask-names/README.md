# Font masks at Kontrol and Maximum: fewer names (experiment, not a release)

The owner's question after the 1.1.38 benchmark: can the font masks of
Kontrol and Maximum (`fingerprint.js` maskFonts, one blank face per findable
font name in every document and frame) be made lighter with the same
protection? 1.1.34 tried one common name for every fallback family (588 -> 96
masks) and broke I.K.E.'s own interface (docs/review/npl-review.md, 2.5).
Here: a name per script instead, and no second name for a weight.

`FONTX_VARIANT` (experiment only, read by `ike/fontallow.py` when it writes
I.K.E.'s fontconfig file; nothing changes without it):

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
