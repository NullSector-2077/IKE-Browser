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
    (a drawing inverted, a photo dimmed).
- Pages that are dark by their own design are recognised, also when they do
  not declare it, and left as they are. Dark Reader's lock
  (`<meta name="darkreader-lock">`) is honoured.
- What the user writes in editors and mails keeps its colours. Printing uses
  the page's own colours.
- Dark Reader's lists (`ike/resources/darkreader-data.json`, MIT): its fixes
  for single sites, the sites that are dark already and the hints of a
  site's own dark theme. Only the lists are used, not Dark Reader's code.
  The browser fetches them itself once a day (`ike/darklists.py`).
  `ike/darkfixes.py` keeps only the rules the engine can use
  (`darkfixes.engine_css`). The panel and Settings: `ike/darkenginepanel.py`,
  `ike/darkengine.py`.

## Known limits

- A logo from another site that does not allow it (no CORS) cannot be read,
  so it stays as it is.
- Text drawn in a canvas (charts) is not changed.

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

- Automatic tests: `test_dark_engine_experiment.py`, `test_dark_engine_hard.py`,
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
