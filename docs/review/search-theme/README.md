# Experimental I.K.E. Search Theme

Base: main c7600dcc (1.1.40 candidate). No change to production navigation or
settings, no merge, no automatic workflow dispatch. This is a staged prototype
for Claude to integrate after visual and security validation.

## Scope

All ten DEFAULT_ENGINES from ike/config.py have a static adapter: Startpage,
DuckDuckGo, Brave Search, Qwant, Ecosia, Mojeek, Google, Bing, Wikipedia and YouTube.
The last two only theme search surfaces, not articles or watch pages. Exact
HTTPS host and path allowlists are intentional. The initial result selectors
for Startpage, Google, Brave, DuckDuckGo and Ecosia are informed by publicly
documented result selectors; the other selectors are provisional. All need
verification against live pages, including images/video/news, responsive
layouts, filters, settings, consent screens and anonymous view. Do not extend
the scope to sign-in, payment, proxy/anonymous-view target sites or arbitrary
custom engines. Additional regional search hosts require explicit validation.

The CSS changes colours, backgrounds, borders, hover and focus states; no
results are hidden, reordered or replaced. No external fonts/images, URL
requests, timers, observers, new process, dependencies or persistent website
storage. Only one style element is inserted in the top-level document.
Styles are observable by the site; this is not an anonymity feature.

## Integration checklist (Claude)

- Inspect ike/webview.py WebPage.acceptNavigationRequest, _reset_scripts,
  _set_dark, urlChanged/loadFinished and existing app/theme refresh paths.
  Use page-owned ApplicationWorld/DocumentReady script from searchtheme.install;
  only on eligible URLs and only when a new opt-in config setting is enabled.
  Remove existing script/style immediately on disable, navigation out of scope
  and supported same-document/SPA transitions using existing Qt signals; never
  add page observers or polling. Guard redirects in the actual document.
- Expose one translated Breeze-styled switch in Settings; default OFF until
  validated. Follow the active UI palette using validated #RRGGBB values.
  Decide explicitly how the user's existing per-site dark preference takes
  precedence. Do not disable shields, force Javascript on, touch fingerprinting,
  or change profile-wide Dark Engine state for other tabs. Verify both native
  ForceDarkMode and I.K.E. Dark Engine, including no double inversion. A theme
  that is not supported or is blocked by CSP must fall back to the original page.
  Do not weaken CSP. Avoid affecting Google sign-in or YouTube playback.
- Inspect actual DOM and computed styles on each search engine in light/dark,
  refine selectors for homepage, results, search bar, menus, filters, settings,
  image/video/news results where offered. Preserve result labels, links, order,
  scrolling, layout, logos, icons, accessibility, keyboard focus and
  Startpage anonymous-view behaviour. Do not invent unavailable features.
  Verify SPA navigation (especially YouTube) and reload/back/forward, redirects,
  multiple tabs/profiles, private windows, and all shield levels.
- Run tests/test_searchtheme.py and add Qt integration tests with local fixtures,
  including disabled setting, unrelated pages/frames, SPA exit, CSP, script
  removal, theme switching and coexistence with dark engines. Compare screenshots
  on actual Arch Qt WebEngine; selector guesses are not a visual test.
- Benchmark identical pages with theme OFF vs ON; measure page load, CPU/PSS,
  idle and unrelated-site overhead. No claimed numerical speedup until measured.
  No additional timers, MutationObservers, bridges or dependencies.
- Keep this separate from AUTOMAT and translation-engine. Rebase/cherry-pick
  onto current main only after tests. If 1.1.40 has already been published or is
  awaiting signature, do not invalidate or replace its signed artifact; use the
  next normal release and report the decision. No autonomous release/signature.

## Status

Python module and pure test cases supplied. No Qt/live-site tests, screenshots
or performance measurements executed in ChatGPT's repository connector.
No claim of production readiness. No UI switch or navigation hook yet: these
are intentionally reserved for the integration stage to avoid interference
with a release currently being verified.
