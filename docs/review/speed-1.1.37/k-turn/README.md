# K turn: the thin vertical lines

Cause: the "o" of "Kontrol" starts at 40.17% of the wordmark's width; the turning copy of the K (`.wm-k`,
`clip-path` 32.4%..40.2%) also took its first 0.03% (about 0.1 px), brightened it and turned it with the K: a thin
lit line right of the K at the start and end of the turn, left of it at half turn. The hole in the name
(`.wm-base`, 32.3%..40.25%) also cut 0.08% off the "o" meanwhile.

Measured glyph ranges (% of the image width, wordmark.svg rendered at 4000 px): "t" 28.23..30.65,
K 32.70..39.70, "o" 40.17..43.62 (the K's height: 10.0%..77.5%). The images fill the h1's content box
(width = height * 1834/160), so these percentages are also the CSS box's.

Fix: clip and hole both 32.4%..40.0% (clip-path `inset(8% 60% 20.5% 32.4%)`, gradient stops 44.13% / 46.67%).

Files: `before-*` and `after-*` are crops around the K (26%..48% of the width) at 1440, 1650, 1770, 1950 and
2040 ms after the animations start, device scale factor 1 and 2; `*-sheet.png` is a contact sheet (2x frames,
enlarged). `capture.js <newtab.html> <prefix>` makes the frames, `measure.js` the glyph ranges, `probe.js` the
layer-by-layer check.
