# I.K.E. Search Theme (1.1.41)

The ten default search engines in KDE Breeze's colours, light or dark like the
page. ChatGPT's prototype (branch `experimental/search-theme-engine`: the
module, its address rules, the palettes and the pure tests) integrated and
finished by Claude; this file replaces the prototype's notes.

## What the user sees

Settings > Search, "Search engines in KDE Breeze colours", a switch like the
others there, **off** until turned on (a site can read the colours it
computes, as with dark mode, so it is the user's choice, never a default).

On (redone on the owner's mock-up of 2026-12-02): the engines as sober KDE
pages. KDE's shapes everywhere (square flat bars, fields 6 px with a 1 px
frame, buttons, tabs, chips and menus 5 px, nothing round but real switches
and radio buttons); each result in a KDE card (8 px, a thin frame); the
results' titles and the chosen tab in KDE's blue; the engine's logo replaced by
its name; the engines' pop-ups, self-promotion, feeds and feedback buttons
hidden. The results, their pictures and videos, the search field and the
settings stay, in the same order. Light: Breeze's colours (page #eff0f1, cards
white, titles #1d6fa5). Dark: the dark mode's own colours (the Dark Engine or
the engine's own) with KDE's cards (#232629), titles (#3daee9) and shapes.

## How (ike/searchtheme.py, webview.py, app.py)

- One style sheet per engine and palette, 2-6 KB: background, text, border and
  fill colours, `color-scheme`, Breeze's shapes (the owner, after the first
  previews: search fields 6 px corners, buttons and menus 5 px, cards 8 px, a
  1 px frame drawn inside with an inset shadow, the accent frame on the focused
  field; the bars square and flat) and the keyboard's focus ring. No size,
  space, position, display, visibility or order; no font, picture, `url()` or
  `@import` (tests/test_searchtheme.py reads every property and value). Each engine lists its selectors per role (page, bar, field, menu,
  card, button, line, text, muted, url, tab, selected tab, link) and, for
  DuckDuckGo, its own colour variables; a selector that finds nothing does
  nothing.
- It reaches the page as a constructed style sheet adopted from I.K.E.'s
  isolated world (as the Dark Engine's), at the document's creation: no flash,
  no element in the page, nothing the page's scripts can reach or change.
  One profile script per engine and palette, which Qt WebEngine runs only on
  that engine's exact hosts (`// @match https://host/*`): on any other site
  nothing is read or run. In the page the address is checked again (https,
  exact host and path, the main frame only; Wikipedia's search, YouTube's
  results). A page that changes its address in place (YouTube) is followed by
  the existing `urlChanged` signal; the switch takes effect at once on the open
  pages, both ways.
- No timer, observer, bridge, process, dependency, request or storage.
- With the switch off nothing is computed or installed (one dictionary
  lookup per navigation).
- The Dark Engine skips I.K.E.'s own sheets: one line in `darkengine.js`
  (`__ikeKeep`), so on a dark page the theme's colours are kept and the engine
  darkens the rest as before. Nothing else of the Dark Engine, the shields or
  the fingerprint protection changes (the profile's other scripts are the same
  with the theme on, Maximum included).

## Visual check (live pages, Qt WebEngine 6.14, December 2026)

A measuring script ran on every page in both palettes: every visible element's
corner radius (nothing above 8 px left but switches, radio buttons and pictures),
text overflowing a button (the ones found are the sites' own, the same with the
theme off), the name's box against the search field (no overlap), the search
field there and visible.


Seen live, theme off and on, light (a plain Qt WebEngine profile) and dark
(I.K.E. itself, the Dark Engine and the engine's own dark mode):

| Engine | Home | Web | Images | Videos | News | Settings |
|---|---|---|---|---|---|---|
| Startpage | yes | yes | yes | yes | yes | yes |
| DuckDuckGo | yes | yes | yes | yes | yes | yes |
| Brave Search | yes | yes | yes | yes | yes | yes |
| Qwant | yes | blocked | blocked | yes | yes | no page of its own |
| Bing | yes | yes | yes | yes | yes | yes |
| YouTube | (not themed) | yes | | | | |
| Mojeek | yes | blocked | blocked | | blocked | yes |
| Google | yes | blocked | blocked | blocked | blocked | yes |
| Wikipedia | yes | blocked | | | | |
| Ecosia | blocked | blocked | blocked | blocked | blocked | blocked |

"Blocked": the engine answered the cloud machine the checks run on with a "not
a robot" page (Google's `/sorry/` and Ecosia's Cloudflare check are not themed;
Wikipedia's error page under its search address is, harmlessly). Those pages'
selectors come from the engines' known structure and stable names (ids,
`data-testid`, roles); they were not seen live and may need a correction once
seen on a normal connection. Found and corrected while looking: the result
titles of Startpage's and DuckDuckGo's videos and news, DuckDuckGo's sitelinks
(their descriptions had taken the link colour), Qwant's page wrappers, the
focus ring drawn inside rounded search fields.

Seen and left as they are: the engines' own coloured buttons and promotions,
pictures, logos and icons; YouTube's masthead (shared with every YouTube page);
with the engine's own dark mode (not the Dark Engine) Chromium still adjusts
some of the theme's colours by itself (links a little darker), readable.

## Measured

`python3 tests/measure_search_theme.py --runs 15 --rounds 3` (local pages: a
results page of 100 results, a sidebar and 60 image tiles under Startpage's
name, the same page under another site's name; medians; the cloud machine, so
absolute numbers are only for comparing the rows):

| Mode | Load of the engine's page | Load of another site's page | Processor per load | Memory (PSS, all processes) |
|---|---|---|---|---|
| light, theme off | 90.9 ms | 88.0 ms | 260 ms | 365.5 MB |
| light, theme on | 105.4 ms | 89.4 ms | 280 ms | 369.1 MB |
| dark (Dark Engine), theme off | 115.0 ms | 114.3 ms | 300 ms | 373.5 MB |
| dark (Dark Engine), theme on | 125.8 ms | 111.9 ms | 310 ms | 374.6 MB |

With Breeze's shapes (the second measure; the first, colours only: +6 to +9 ms,
+10 ms of processor, +1.5 MB). On the engine's page: about 8-15 ms more per
load (the runs of one mode differ by up to 7 ms: the sheet given to a page of
1,400 elements, its styles worked out once more, the frames drawn), 10-20 ms of
processor (one or two steps of the system's clock), 1-4 MB more memory. On
another site: no cost (its differences are noise in both directions: nothing
runs there). At rest: the same in every mode (no timer or observer; the
machine's own rest level, about 12 % of one core in this offscreen container,
does not change). A dark page costs more with or without the theme: that is the Dark Engine.

## Tests

- tests/test_searchtheme.py: addresses, properties and values, size, palettes,
  the script's reach, the profile scripts' hosts, nothing done while off.
- tests/test_search_theme_browser.py (the real browser, engines' names mapped
  to a local https server): off by default; light and dark (both dark
  renderers); the page the same but its colours; frames, other sites and paths
  untouched; the page cannot reach the theme; strict CSP; YouTube in place;
  off at once; Maximum's scripts unchanged; a site kept light.
- The existing tests of Settings, languages and menus pass with the new switch
  (tests/settings-keys.json lists `search_theme`; the two new texts are in all
  59 languages).

## Not done, on purpose

Sign-in, payment, consent and anti-robot pages, Startpage's anonymous view,
other regional hosts than those listed, custom engines: never themed. No
change to what an engine shows or how it works.
