# The I.K.E. Dark Engine

I.K.E.'s own dark mode for web pages. The other choice is Chromium's own dark
mode, built into the engine. Choose between them in Settings → Extensions →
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
  `0 0% 100%` (shadcn/ui) and `0, 0%, 100%` (another design system).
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

## A site's whole palette in one rule

The web engine finds a custom property by going through its declaration
block, so every reading and writing of one variable of a block of thousands
costs with the block's length.

- The first writing (1.1.37): a rule that would get many variables is made
  again once, at its place, from its own text with the variables appended
  (`together()`; only a plain rule of 300 declarations or more).
- The reading (1.1.44): from 200 declarations on (`LARGE`) the variables are
  read in one pass from the block's text (`customsOf()`). The text is the web
  engine's own serialisation; the reading is still checked against the block
  (the same names in the same order, the block's answer for the first and the
  last), and anything unexpected is read one by one.
- The later readings (1.1.44): a rule is read again when one of its pictures
  comes back. A value the engine wrote, still in the block with the same
  priority and asked for again with the same text, is not written again
  (`standing()`); whatever the page changed meanwhile is.

`test_dark_engine_palette.py` and `test_dark_engine_large_rule.py` hold both;
the second compares the engine with itself made to read and write one by one.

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

## Marks drawn on shapes of their own (the study of 1.1.37)

The second part of the catalogue, `tests/dark_engine/techniques_layers.py`
(80 pages): how pages draw icons, badges, counters, pills, levels, ticks,
rings, stars and flags, from the icon libraries' documentation, from how
other dark modes treat them and from the problems their users reported. Each
badge is judged in its middle: its mark must stand out from its own shape at
least as well as without dark mode, or 3:1. With the Dark Engine of 1.1.36, 24
of the 80 were wrong; with these rules 4 are (the limits below). The whole
catalogue (187 pages): 26 wrong with 1.1.36, 6 now. Speedometer 3.1, 8 rounds
in rotated order: the engine costs 10.9% (1.1.36: 9.2%, Dark Reader: 26.2%);
the difference from 1.1.36 is within the rounds' spread (median -1.4%, from
-4.6% to +6.8%).

- **A drawing that is one badge** (an SVG: a gold hexagon with a white
  number, a disc with a glyph, a circle with a tick, a calendar's day, a bar
  with its value): its shape and its mark were both mapped as foregrounds, the
  shape kept bright and the number softened, or a light disc kept light under
  a glyph made light. A mark lying on an opaque shape drawn before it, in the
  same drawing of at most 320 px with at most 40 parts, that reads worse
  against it than the page drew it gets the page's own colours back, the
  shape too: the badge is shown as drawn, as a picture is. The colours it was
  drawn in are read from its attributes and inline styles, else from the
  engine's own mappings (a colour two colours were mapped to is not used). A
  badge drawn once in a `<symbol>` and shown by `<use href="#...">` is
  looked at in its symbol. Drawings a page adds later are looked at half a
  second after, together.
- **A mark drawn as a small or thin box of colour** with nothing in it (a
  menu's three bars, a close cross's two bars, a slider's dots, a status dot,
  a stepper's line, a switch's knob, a radio's dot drawn by a gradient): its
  colour is mapped as text is, not as a background (dark on the dark page
  before). A box of at most 24 x 24 px, or at most 4 px thick and 400 px long,
  with no text, picture, padding or type of its own; the other rules of the
  same class (the active dot) follow. An element of such a rule that holds a
  number after all (a counter) keeps the background mapping.
- **An SVG drawn as a background with no size of its own** (a select's arrow,
  a close button's cross, as data URIs) reads 300 x 150: it is judged as the
  small drawing it is, and a dark one is made light.
- **A mask whose colour another rule gives** (`.icon` the mask, `.bg-dark`
  the colour): its elements are looked at as drawn.
- **SVG filters and patterns**: a filter's `flood-color` (an icon tinted by
  its filter) is mapped as text; a pattern's tile (a chart's hatched area) as
  a background, its lines as lines.

## Buttons (the study of 1.1.37)

The third part of the catalogue, `tests/dark_engine/techniques_buttons.py`
(56 pages): fills (solid, subtle, translucent, white on grey, gradients,
gloss), outlines (brand, grey, light, `currentColor`, translucent, ghost,
underlined tabs), shadows (rings, elevation, soft, inset, rings by
variables), layers (Material's state layer, a fill in `::before`, glass over
a photo, outlines over a photo), filters, `color-mix()`, a picture in the
button, disabled, native buttons and inputs, Bootstrap's and shadcn/ui's
tokens, links made buttons, chips, segmented controls, pagination, icon
buttons, floating buttons, cookie and sign-in buttons, a search field's
button, "load more", neumorphism, translucent labels, hover overlays. Each
button is judged by its label on its own fill (4.5:1, or as without dark
mode) and by its edge against the page (1.5:1, or 0.8 of it without dark
mode). With 1.1.37's first Dark Engine 4 were wrong, now 1:

- a dark button on the light page (black, navy) gets a faint light outline
  inside it (`.ike-de-edge`, never while focused), its colours the page's;
- a thin ring drawn as a box's shadow (`0 0 0 1px`, up to 4 px) is mapped as
  a border.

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
- A video is never changed (a light one stays light).
- A link made a dark button whose class does not say "btn" or "button"
  (nor `role="button"`) keeps no edge of its own on the dark page.
- A badge of a `<symbol>` whose colours are variables set on each `<use>`
  cannot be read (its parts are drawn in the browser's own copy): it keeps the
  usual mapping.
- Pixel art drawn with `box-shadow` and flags drawn as hard-stop gradients
  are mapped as other shadows and gradients are; a radio's dot drawn by a
  gradient on a blue disc is made light with its disc (2.5:1 between them).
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
- 22 page copies and big public sites.
- A set of 26 ways a light site puts dark text on screen, used to find the
  logo cases above.

## Tests and tools

- Automatic tests: `test_dark_engine_review.py`, `test_dark_engine_experiment.py`, `test_dark_engine_hard.py`,
  `test_dark_engine_palette.py`, `test_dark_engine_large_rule.py`,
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
