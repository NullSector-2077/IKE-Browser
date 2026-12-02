"""Experimental local Breeze search themes; no I/O, network or page observers.

The caller supplies the current UI palette and decides when to install/remove
the theme. This module deliberately does not change shields or the dark engine.
"""
import json
import re
from urllib.parse import parse_qs, urlsplit

# Exact public hosts, not suffix matching. Never include sign-in, API, proxy,
# account, payment or unrelated content hosts. Paths are intentionally narrow.
ENGINES = {
    "Startpage": (
        ("startpage.com", "www.startpage.com"),
        ("/", "/do/search", "/sp/search", "/do/dsearch", "/sp/dsearch",
         "/do/settings", "/sp/settings", "/settings"),
        ".w-gl .result, .w-gl__result, .w-gl__result__main",
        ".search-form, .search-form__input, .search-form__button",
        ".search-header, .search-filters, .pagination",
    ),
    "DuckDuckGo": (
        ("duckduckgo.com", "www.duckduckgo.com", "html.duckduckgo.com",
         "lite.duckduckgo.com"),
        ("/", "/html", "/html/", "/lite", "/lite/", "/settings", "/settings/"),
        ".react-results--main > li, .result, article[data-testid='result']",
        "form[role='search'], .searchbox",
        ".header-wrap, .zcm-wrap, .nav-menu",
    ),
    "Brave Search": (
        ("search.brave.com",),
        ("/", "/search", "/images", "/videos", "/news", "/settings"),
        "#results .snippet, .snippet, .result",
        "form[role='search'], #searchform",
        "#header, .search-header, .tabs",
    ),
    "Qwant": (
        ("qwant.com", "www.qwant.com"),
        ("/", "/search", "/images", "/videos", "/news", "/settings"),
        "article[data-testid='web-result'], [data-testid='web-result'], .web-result",
        "form[role='search'], [data-testid='search-bar']",
        "header, nav[aria-label], [data-testid='filters']",
    ),
    "Ecosia": (
        ("ecosia.org", "www.ecosia.org"),
        ("/", "/search", "/images", "/videos", "/news", "/settings"),
        "#main .result, .result, .web-result",
        "form[role='search'], .search-form, .search-input",
        ".main-header, .search-header, .search-navigation",
    ),
    "Mojeek": (
        ("mojeek.com", "www.mojeek.com"),
        ("/", "/search", "/images", "/news", "/preferences"),
        ".results > li, .results-standard > li, .result",
        "form[name='sf1'], form[role='search']",
        ".search-header, .search-navigation, .pagination",
    ),
    "Google": (
        ("google.com", "www.google.com", "google.it", "www.google.it",
         "google.de", "www.google.de", "google.fr", "www.google.fr",
         "google.co.uk", "www.google.co.uk", "google.es", "www.google.es"),
        ("/", "/search", "/webhp", "/preferences", "/imghp"),
        "#rso .MjjYud, #rso .g, [data-attrid='wa:/description']",
        "form[role='search'], .RNNXgb",
        "#searchform, #top_nav, #hdtb",
    ),
    "Bing": (
        ("bing.com", "www.bing.com"),
        ("/", "/search", "/images/search", "/videos/search", "/news/search",
         "/account/general"),
        "#b_results .b_algo, #b_results .b_ans",
        "#sb_form, .b_searchboxForm",
        "#b_header, #b_scopeBar, .b_pag",
    ),
    "Wikipedia": (
        ("it.wikipedia.org", "en.wikipedia.org", "de.wikipedia.org",
         "fr.wikipedia.org", "es.wikipedia.org", "www.wikipedia.org"),
        ("/", "/w/index.php", "/wiki/Special:Search", "/wiki/Speciale:Ricerca",
         "/wiki/Spezial:Suche", "/wiki/Sp%C3%A9cial:Recherche"),
        ".mw-search-result",
        ".cdx-search-input, #searchform, #searchForm",
        ".mw-search-formheader, .mw-search-pager",
    ),
    "YouTube": (
        ("youtube.com", "www.youtube.com"),
        ("/results",),
        "ytd-video-renderer, ytd-channel-renderer, ytd-playlist-renderer",
        "yt-searchbox, #search-form",
        "ytd-search-sub-menu-renderer, yt-chip-cloud-renderer",
    ),
}

# No external assets, custom fonts, filters, transitions or layout reconstruction.
PALETTES = {
    False: {
        "background": "#eff0f1", "surface": "#ffffff", "text": "#232629",
        "muted": "#53616c", "border": "#c5cbd0", "accent": "#005d92",
        "hover": "#dceef8", "visited": "#68449a",
    },
    True: {
        "background": "#1b1e20", "surface": "#232629", "text": "#eff0f1",
        "muted": "#aebbc4", "border": "#434b52", "accent": "#3daee9",
        "hover": "#304452", "visited": "#c4a7e7",
    },
}

STYLE_ID = "ike-search-theme"


def _parts(url):
    try:
        parts = urlsplit(url)
        if (parts.scheme != "https" or not parts.hostname
                or parts.username is not None or parts.password is not None
                or parts.port not in (None, 443)):
            return None
        return parts
    except (TypeError, ValueError):
        return None


def engine_for(url):
    """Return a shipped adapter name, or None for any other page."""
    parts = _parts(url)
    if parts is None:
        return None
    for name, (hosts, paths, *_selectors) in ENGINES.items():
        if parts.hostname not in hosts or (parts.path or "/") not in paths:
            continue
        if name == "Wikipedia" and parts.path == "/w/index.php":
            params = parse_qs(parts.query, keep_blank_values=True)
            if "search" not in params or any(k in params for k in ("action", "diff", "oldid")):
                return None
        if name == "YouTube" and "search_query" not in parse_qs(parts.query):
            return None
        return name
    return None


def _palette(dark, overrides):
    colours = dict(PALETTES[bool(dark)])
    for key, value in (overrides or {}).items():
        if key not in colours or not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("Invalid search theme colour")
        colours[key] = value
    return colours


def css_for(name, dark=False, overrides=None):
    """Static stylesheet for one engine; unknown names are not accepted."""
    _hosts, _paths, results, search, nav = ENGINES[name]
    c = _palette(dark, overrides)
    # YouTube is a single-page app: never recolour watch pages. A results-only
    # prototype deliberately leaves its shared masthead outside the theme.
    scope = "ytd-search" if name == "YouTube" else "html"
    root = scope if name == "YouTube" else "html, body"
    def scoped(selectors):
        return f"{scope} :is({selectors})"

    scheme = "dark" if dark else "light"
    return f"""
{root} {{
  color-scheme: {scheme};
  background-color: {c['background']} !important;
  color: {c['text']} !important;
}}
{scoped(results)} {{
  background-color: {c['surface']} !important;
  color: {c['text']} !important;
  border-radius: 6px;
  border-color: {c['border']};
}}
{scoped(results)} :is(p, h2, h3, [role='heading']) {{
  color: {c['text']} !important;
}}
{scoped(results)} :is(a, a h2, a h3, h2 a, h3 a) {{
  color: {c['accent']} !important;
}}
{scoped(results)} a:visited {{ color: {c['visited']} !important; }}
{scoped(results)} :is(cite, small) {{ color: {c['muted']} !important; }}
{scoped(search)}, {scoped(nav)} {{
  background-color: {c['surface']} !important;
  color: {c['text']} !important;
  border-color: {c['border']} !important;
  border-radius: 6px;
}}
{scope} :is(input[type='search'], input[name='q'], input[name='query'],
  textarea[name='q'], input[name='search'], input[name='search_query'], select) {{
  background-color: {c['surface']} !important;
  color: {c['text']} !important;
  border-color: {c['border']} !important;
  border-radius: 6px;
}}
{scope} :is(input, textarea)::placeholder {{ color: {c['muted']} !important; }}
{scoped(nav)} :is(a, [role='tab']) {{ color: {c['text']} !important; }}
{scoped(nav)} :is([aria-selected='true'], [aria-current='page']) {{
  color: {c['accent']} !important;
  border-color: {c['accent']} !important;
}}
{scoped(nav)} :is(a, button, [role='tab']):hover {{
  background-color: {c['hover']} !important;
}}
{scope} :is(a, button, input, textarea, select, [role='button']):focus-visible {{
  outline: 2px solid {c['accent']} !important;
  outline-offset: 2px;
}}
""".strip()


def script_for(url, dark=False, overrides=None):
    """One idempotent DOM style insertion, guarded again in the actual page.

    Run in ApplicationWorld, main frame only, at DocumentReady. A browser-side
    navigation/settings handler can call this again on SPA navigation or theme
    changes. Unsupported URLs return the removal script, not a stylesheet.
    """
    name = engine_for(url)
    if name is None:
        return removal_script()
    hosts, paths, *_ = ENGINES[name]
    payload = json.dumps({
        "name": name, "hosts": hosts, "paths": paths,
        "css": css_for(name, dark, overrides), "id": STYLE_ID,
    }, ensure_ascii=True)
    return """(function (cfg) {
  if (window.top !== window) return false;
  const old = document.getElementById(cfg.id);
  if (old && (old.tagName !== 'STYLE' || !old.hasAttribute('data-ike-local-theme'))) return false;
  const loc = window.location;
  const q = new URLSearchParams(loc.search);
  const allowed = loc.protocol === 'https:' && !loc.username && !loc.password
    && (!loc.port || loc.port === '443')
    && cfg.hosts.includes(loc.hostname) && cfg.paths.includes(loc.pathname)
    && (cfg.name !== 'Wikipedia' || loc.pathname !== '/w/index.php'
      || (q.has('search') && !['action', 'diff', 'oldid'].some(k => q.has(k))))
    && (cfg.name !== 'YouTube' || !!q.get('search_query'));
  if (!allowed) { if (old) old.remove(); return false; }
  if (old && old.textContent === cfg.css) return true;
  if (old) { old.textContent = cfg.css; return true; }
  if (!document.head) return false;
  const style = document.createElement('style');
  style.id = cfg.id;
  style.setAttribute('data-ike-local-theme', '');
  style.textContent = cfg.css;
  document.head.appendChild(style);
  return true;
})(%s);""" % payload


def removal_script():
    return """(function () {
  if (window.top !== window) return false;
  const old = document.getElementById('ike-search-theme');
  if (old && old.tagName === 'STYLE' && old.hasAttribute('data-ike-local-theme')) old.remove();
  return true;
})();"""


def install(page, url, dark=False, overrides=None):
    """Prepare a page-owned DocumentReady script; never install in profiles."""
    from PyQt6.QtWebEngineCore import QWebEngineScript
    scripts = page.scripts()
    for old in scripts.find(STYLE_ID):
        scripts.remove(old)
    if engine_for(url) is None:
        return False
    script = QWebEngineScript()
    script.setName(STYLE_ID)
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
    script.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
    script.setRunsOnSubFrames(False)
    script.setSourceCode(script_for(url, dark, overrides))
    scripts.insert(script)
    return True


def uninstall(page):
    """Remove future injections and any current document style."""
    from PyQt6.QtWebEngineCore import QWebEngineScript
    scripts = page.scripts()
    for old in scripts.find(STYLE_ID):
        scripts.remove(old)
    page.runJavaScript(removal_script(), QWebEngineScript.ScriptWorldId.ApplicationWorld)
