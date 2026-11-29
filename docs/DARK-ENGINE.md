# The I.K.E. Dark Engine

I.K.E.'s own dark mode for web pages. The other choice is Chromium's own dark
mode, built into the engine. Choose between them in Settings → Web pages →
Dark mode method. The Dark Engine has its own panel under the toolbar's Dark
mode button.

## How it works

- `ike/darkengine.js` runs in the isolated world of I.K.E.'s scripts, so a
  page cannot stop it. It makes one pass over the page's style sheets and
  inline styles and writes one override sheet for each source sheet. After
  that it looks again only at the nodes and sheets that change, once per
  frame, before the frame is drawn.
- Colours are mapped one by one: text and backgrounds, gradients, shadows,
  SVG colours, and colours held in CSS variables (Tailwind's channels,
  shadcn/ui's `H S% L%`). Bright backgrounds are made dark enough for light
  text.
- Pictures:
  - photos are kept as they are, never inverted;
  - a flat dark drawing on a transparent background (a logo, an icon) is
    made light, so it stays visible on the dark page;
  - a site's logo made of dark grey letters beside a small coloured mark is
    made light too, but only when the page itself says it is its logo:
    "logo" in the file name or in the name of its link or holder, a link
    back to the site's home page, or the site's name as its text. The same
    kind of picture anywhere else (a dark product, a portrait) stays as it
    is;
  - this also covers a logo drawn large for fine screens, a logo from
    another site that allows it (CORS: it is asked once more without
    credentials, as backgrounds are) and a logo given as a background whose
    file name contains "logo";
  - a large light backdrop behind text is made dark and keeps its details
    (a drawing inverted, a photo dimmed); one that moves (an animated GIF,
    APNG, WebP or AVIF, told by its first bytes) is kept moving, and the
    captions over it get a dark halo. A small light texture is made dark
    from its first frame;
  - a light screenshot is made dark with the page; a light photo saved as
    PNG is told from it by its grain and kept;
  - pictures are read from the browser's cache and decoded away from the
    page's thread (`fetch` and `createImageBitmap`; an `<img>` for SVG and
    for a page whose policy forbids it).
- An icon drawn with a CSS mask (`mask-image`, at most 64 px, also a size
  written as `calc()` of lengths and variables' fallbacks, no text) gets its
  colour mapped as text, with its `:hover`, `:focus-visible` and `:disabled`
  rules. An icon of such a rule (or of a mask whose size another rule gives)
  that cannot be told from what is behind it once drawn is given the colour of
  the text around it (`currentColor`), looked at on the page's few checks.
- Colours held in variables as channels: `59 130 246`, `59, 130, 246`,
  `0 0% 100%` (shadcn/ui) and `0, 0%, 100%` (Vercel's Geist).
- What the window shows is looked at in 25 points when the page is still:
  captions over a background photo get a dark halo, a dark chart on a
  transparent canvas is made light, a shadow root attached late is made
  dark.
- A page is left as it is only when Dark Reader's lists know it (the sites
  dark already, the hints of a site's own dark theme), when it asks for it
  with Dark Reader's lock (`<meta name="darkreader-lock">`) or when its
  colour scheme is `dark` (`<meta name="color-scheme">`). Any other page is
  made dark, also a site's own dark theme with white parts left in it (the
  owner's decision of 2026-11-29): a site dark by its own design is shown in
  its colours by turning the Dark Engine off for it.
- What the user writes in editors and mails keeps its colours. Printing uses
  the page's own colours.
- Dark Reader's lists (`ike/resources/darkreader-data.json`, MIT): its fixes
  for single sites, the sites that are dark already and the hints of a
  site's own dark theme. Only the lists are used, not Dark Reader's code.
  The browser fetches them itself once a day (`ike/darklists.py`).
  `ike/darkfixes.py` keeps only the rules the engine can use
  (`darkfixes.engine_css`). The panel and Settings: `ike/darkenginepanel.py`,
  `ike/darkengine.py`.

## The techniques of light pages (the review of 1.1.34)

How pages put colour on the screen, one small page each in
`tests/dark_engine/techniques.py` (107 of them, judged from screenshots by
`review_techniques.py`: the box dark, its text at least 4.5:1, a picture or an
icon standing out). With the Dark Engine of the review 105 are right (1.1.34:
91).

- Colours however written: hex, names, `rgb`/`hsl`/`hwb`, `lab`/`lch`,
  `oklab`/`oklch`, `color()`, `color-mix()`, relative colours, system colours,
  `light-dark()` (the page's own dark value, as its scheme is made dark),
  `currentColor` (also as a box's background), `!important`, inline styles,
  `bgcolor` and `<font color>`, `inherit`, translucent colours.
- Variables: direct, channels by spaces or commas (rgb and hsl), nested, with
  fallbacks, with a variable alpha, set or changed by script, `@property`,
  inside shorthands.
- Gradients of every kind, layers of pictures and gradients, light textures,
  `image-set()`, SVG backgrounds, large light backdrops (dimmed), animated
  ones (kept moving), `border-image`.
- Pictures that must stay visible: dark logos and icons as `<img>`, as CSS
  backgrounds, as masks, as `content: url()`, as list bullets, inline SVG
  (attributes, `<style>`, `currentColor`, sprites of the page or of a file),
  icon fonts, a logo made black with `filter: brightness(0)`, light
  illustrations and charts (as screenshots are). Photos and videos are kept.
- Effects: `mix-blend-mode: multiply` (a product photographed on white is
  shown as photographed), `background-blend-mode`, opacity, `backdrop-filter`,
  text drawn by its shadow (`color: transparent` and `text-shadow: 0 0 0`),
  white glows.
- The browser's parts: fields, menus, buttons, check boxes, `<mark>`,
  `<code>`, placeholders, scrollbars (`scrollbar-color`), dialogs.
- What scripts build: `insertRule`, adopted sheets, open shadow roots, inline
  styles set later, Web Animations (`element.animate`), frames (`srcdoc`, of
  another site), canvases.
- CSS structure: `@layer`, nesting, `:has()`, `@container`, `@scope`,
  `@media`, `@import`, sheets of another site, keyframes, transitions.
- Common parts: zebra tables, fieldsets, the "inset shadow" fill of fields,
  skeleton loaders, fade-out overlays, sticky headers, list markers.

## Known limits

- A closed shadow root (`attachShadow({mode: 'closed'})`) cannot be reached
  from I.K.E.'s scripts: what it holds keeps its own colours.
- A part a page inverts itself (`filter: invert(1)` on a box with its own
  dark colours) is shown inverted, light.

- A logo from another site that does not allow it (no CORS) cannot be read,
  so it stays as it is.
- Text drawn in a canvas is changed only on a chart drawn dark on a
  transparent canvas (the whole canvas is made light).
- An icon drawn with a mask larger than 64 px keeps the background mapping;
  a `:hover` rule written before the icon's own rule is not recognised.
- A video is never changed (GitHub's home page shows a light one).
- A small animated light texture is shown still (its first frame, made
  dark).
- A shadow root attached after the first seconds, on an element that is not
  a custom element, is found only where the window shows it or where the
  reader presses.

## Measurements (version 1.1.34, the review)

Qt WebEngine 6.140.0, Chromium 140.0.7339.264, software rendering, a new
profile for each start; Dark Reader from I.K.E. 1.1.28 (`drcompare.py`).

- Speedometer 3.1 (local copy, 4 and 6 alternating rounds): the Dark Engine
  4 to 11 % slower than the page without dark mode, Dark Reader 28 to 29 %.
  One round varies by 5 to 10 %.
- Load of the review's pages (`tests/dark_engine/review_fixtures.py`, 10
  alternating loads, median; time added to the page without dark mode):
  21 light backgrounds +13 ms (Dark Reader +48), captions on photos +25 ms
  (+45), icons +28 ms (+48), a page of 1,300 elements +68 ms (+115).
- The study's own figures (contrast from screenshots, pictures, frames,
  CSP, sandbox): `tests/dark_engine/review_study.py` and
  `review_analyse.py`; a live site: `review_live.py`.

## Measurements (version 1.1.28)

- Speedometer 3.1 (local copy, software rendering, 3 alternating runs):
  about 15 % slower than the page without dark mode; the Dark Reader engine
  that I.K.E. used before measured 32 % slower.
- Dark Reader's own dynamic-theme test scenarios
  (`tests/dark_engine/scenarios/`, MIT, attributed): 122 of 125 give the
  same result. The 3 left differ on purpose: a system colour keyword
  resolved as the browser does, an SVG stroke from a variable that keeps its
  colour, a bright red background made darker for light text.
- 22 page copies and big public sites (Wikipedia, MDN, Hacker News, Python
  docs).
- A set of 26 ways a light site puts dark text on screen, used to find the
  logo cases above.

## Tests and tools

- Automatic tests: `test_dark_engine_review.py`, `test_dark_engine_experiment.py`, `test_dark_engine_hard.py`,
  `test_dark_engine_detect.py`, `test_dark_engine_lists.py`,
  `test_dark_engine_panel.py`, `test_dark_csp.py`, `test_dark_blank.py`,
  `test_darklists.py`, `test_darkreader_lists.py` (docs/TESTING.md).
- `tests/dark_engine/` (not part of the automatic tests): `render.py` and
  `metrics.py` (pictures and verdicts of a page in each mode), `conformance.py`
  (Dark Reader's scenarios), `pages.py` and `localsites.py` (the page copies),
  `variants.py` (an engine variant per mode, for A/B comparisons),
  `drcompare.py` (against Dark Reader's engine, from a checkout of I.K.E.
  1.1.28 or earlier given in `DE_DR_ROOT`).
- The live check of real sites, on a computer that can reach them
  (read-only: a private profile that keeps nothing, plain page loads, no
  login): `tests/dark_engine/owner-check.sh` (one command that keeps a copy of
  `main` in `~/.cache/ike-dark-check`), `busy-check.sh` for one page that never
  stops loading, `live-diag.py` for the page shown in a running I.K.E.
  Their results stay on that computer.
