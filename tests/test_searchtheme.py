"""The search theme's rules, without a browser (1.1.40, searchtheme.py): which
pages it is for, and that it is colours only, local and light."""
import re

import pytest

from ike import searchtheme
from ike.searchtheme import ENGINES, css_for, engine_for, script_for


@pytest.mark.parametrize(("url", "engine"), [
    ("https://www.startpage.com/do/search?q=kde", "Startpage"),
    ("https://www.startpage.com/sp/search?query=kde&cat=images", "Startpage"),
    ("https://www.startpage.com/do/settings", "Startpage"),
    ("https://duckduckgo.com/?q=kde&ia=images", "DuckDuckGo"),
    ("https://duckduckgo.com/settings", "DuckDuckGo"),
    ("https://search.brave.com/videos?q=kde", "Brave Search"),
    ("https://www.qwant.com/?q=kde&t=web", "Qwant"),
    ("https://www.ecosia.org/search?q=kde", "Ecosia"),
    ("https://www.mojeek.com/search?q=kde", "Mojeek"),
    ("https://www.google.com/search?q=kde", "Google"),
    ("https://www.google.it/search?q=kde&udm=2", "Google"),
    ("https://www.bing.com/images/search?q=kde", "Bing"),
    ("https://it.wikipedia.org/w/index.php?search=kde", "Wikipedia"),
    ("https://www.wikipedia.org/", "Wikipedia"),
    ("https://www.youtube.com/results?search_query=kde", "YouTube"),
])
def test_supported_searches(url, engine):
    assert engine_for(url) == engine


@pytest.mark.parametrize("url", [
    "http://www.startpage.com/do/search?q=kde",
    "https://startpage.com.example.org/",
    "https://www.startpage.com@evil.example/",
    "https://someone@www.startpage.com/",
    "https://www.startpage.com:444/",
    "https://www.startpage.com:bad/",
    "https://www.startpage.com/av/proxy?ep=x",           # the anonymous view: the visited site's page
    "https://accounts.google.com/",
    "https://www.google.com/maps",
    "https://www.google.com/recaptcha",
    "https://www.google.com/sorry/index",
    "https://consent.google.com/ml",
    "https://login.live.com/",
    "https://it.wikipedia.org/wiki/KDE",
    "https://it.wikipedia.org/w/index.php?title=KDE&action=edit&search=KDE",
    "https://it.wikipedia.org/w/index.php?title=KDE",
    "https://www.youtube.com/watch?v=123",
    "https://www.youtube.com/results",
    "https://www.youtube.com/",
    "https://example.org/search?q=kde",
    "file:///tmp/search.html",
    "ike://newtab",
    "",
    None,
])
def test_no_theme_outside_allowlist(url):
    assert engine_for(url) is None
    assert script_for(url) == searchtheme.removal_script()


# colours, Breeze's corners and 1 px frames (drawn inside) and the focus ring:
# nothing that moves, hides, sizes or orders
ALLOWED = {"color-scheme", "background-color", "color", "border-color", "fill", "outline",
           "outline-offset", "border-radius", "box-shadow", "padding", "margin",
           "display", "content", "font", "white-space",       # the logo given way to the name, the promotions
           "width", "max-width", "overflow", "background-image", "background-size"}                  # the name's box: as wide as the name


@pytest.mark.parametrize("name", sorted(ENGINES))
@pytest.mark.parametrize("dark", [False, True])
def test_local_css(name, dark):
    css = css_for(name, dark)
    assert "url(" not in css and "@import" not in css and "@font-face" not in css
    blocks = re.findall(r"\{([^{}]*)\}", css)
    props = {p for b in blocks for p in re.findall(r"(?:^|;)\s*([-a-z]+)\s*:", b)}
    extra = {p for p in props if not p.startswith("--")} - ALLOWED
    assert not extra, extra
    for var in (p for p in props if p.startswith("--")):
        assert var in ENGINES[name].get("vars", {}), var       # only the site's own colour variables
    for value in (v for b in blocks for v in re.findall(r":\s*([^;]+?)\s*(?:!important)?\s*;", b)):
        assert re.fullmatch(r"#[0-9a-f]{6}|light|dark|transparent|none|0|[1-8]px|2px solid #[0-9a-f]{6}"
                            r"|inset 0 0 0 1px #[0-9a-f]{6}|14px 18px|0 0 12px 0|inherit|nowrap"
                            r"|\"[A-Za-z ]+\"|700 (13|22|30)px/1.25 'Noto Sans', sans-serif|max-content|visible|0 0", value), value
    # hidden: only the engine's logo (its name is written in its place) and its own promotions
    roles = ENGINES[name]["roles"]
    for rule in re.findall(r"[^{}]*\{[^{}]*\}", css):
        if re.search(r"[{;]\s*display\s*:", rule):
            assert "display: none" in rule and (") > :is(svg, img, picture, span, div, i, h1) {" in rule
                                                or roles.get("promo", "@").split(",")[0] in rule), rule
        if re.search(r"[{;]\s*(width|max-width|overflow)\s*:", rule):
            logos = ",".join(roles.get(k, "") for k in ("logo", "logo_home", "logo_small")).replace("\n", " ")
            assert any(sel.strip() and " ".join(sel.split()) in rule for sel in logos.split(",")), rule
        if re.search(r"[{;]\s*content\s*:", rule):
            assert "::after" in rule and '"%s"' % name in rule, rule
    # space only inside and between the results' cards (the owner's mock-up of 2026-12-02)
    for rule in re.findall(r"[^{}]*\{[^{}]*\}", css):
        if "padding" in rule or "margin" in rule:
            assert ENGINES[name]["roles"]["result"].split(",")[0].strip() in rule, rule
    assert len(css.encode("utf-8")) < 16384     # a few KB (both palettes on a light page), parsed once per page
    if name != "YouTube":
        assert "color-scheme: " + ("dark" if dark else "light") in css
    if dark:
        # dark: the page and its text in the dark mode's colours (the Dark Engine's or the engine's own);
        # the theme gives KDE's shapes, the results' cards, their titles and the chosen tab (the owner,
        # 2026-12-02): no page background, no fill, no site variable
        assert searchtheme.PALETTES[True]["bg"] not in css and "fill" not in props
        assert not any(p.startswith("--") for p in props), props
    else:
        assert searchtheme.PALETTES[dark]["bg"] in css


def test_youtube_styles_are_search_scoped():
    css = css_for("YouTube", True)
    assert "html" not in css and "body" not in css
    assert all(line.startswith(":is(ytd-search, ytd-masthead)") for line in css.splitlines() if line.strip())


def test_palette_validation():
    assert "#123456" in css_for("Startpage", overrides={"accent": "#123456"})
    with pytest.raises(ValueError):
        css_for("Startpage", overrides={"accent": "red; background:url(https://example.org)"})
    with pytest.raises(ValueError):
        css_for("Startpage", overrides={"unknown": "#123456"})
    with pytest.raises(ValueError):
        css_for("Startpage", overrides={"scheme": "#123456"})
    with pytest.raises(KeyError):
        css_for("Example")


def test_one_script_no_reach():
    js = script_for("https://www.startpage.com/do/search?q=secret", True)
    assert "secret" not in js
    assert "window.top !== window" in js
    assert "cfg.hosts.indexOf(loc.hostname)" in js and "cfg.paths.indexOf(loc.pathname)" in js
    for forbidden in ("MutationObserver", "setInterval", "setTimeout", "requestAnimationFrame",
                      "fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "localStorage",
                      "sessionStorage", "indexedDB", "document.cookie", "innerHTML",
                      "createElement", "appendChild", "postMessage", "addEventListener"):
        assert forbidden not in js, forbidden


def test_profile_scripts_run_on_the_engines_hosts_only():
    want = searchtheme.wanted_scripts(lambda host: host == "www.google.it")
    assert set(want) == {"ike-search-theme:%s:light" % n for n in ENGINES} | {"ike-search-theme:Google:dark"}
    for key, source in want.items():
        name = key.split(":")[1]
        head = source.split("// ==/UserScript==")[0]
        matches = re.findall(r"^// @match https://([^/]+)/\*$", head, re.M)
        assert matches and set(matches) <= set(ENGINES[name]["hosts"]), (key, matches)
        assert "@include" not in head and "@run-at" not in head and "*." not in head
    assert re.findall(r"@match https://([^/]+)/", want["ike-search-theme:Google:dark"]) == ["www.google.it"]
    assert searchtheme.wanted_scripts(lambda host: host == "www.google.it") is want     # kept, not built again


def test_sync_does_nothing_while_off():
    class Profile:
        def scripts(self):
            raise AssertionError("touched while off")
    assert searchtheme.sync(Profile(), lambda host: False, False) is False


def test_no_rule_that_restyles_a_whole_page():
    """The jerks of 1.1.40 (the owner: "si inceppa, specialmente con la modalità scura"): a selector
    whose ancestor is matched by part of a class name ([class*=...] before a combinator), or a
    whole-subtree condition (:has( with a descendant, or before a combinator), makes the engine restyle
    the page at every change of a class: 70 ms a change on DuckDuckGo's images, with the Dark Engine
    changing classes all the time. Only selectors about the element itself, and :has(> ...) at the end."""
    for name, eng in ENGINES.items():
        for role, sel in eng["roles"].items():
            if role == "self":
                continue
            for part in (p.strip() for p in sel.split(",")):
                assert not re.search(r"\*=[^\]]*\]\S*\s*[>+~ ]\s*\S", part), (name, role, part)
                for has in re.findall(r":has\(([^()]*(?:\([^()]*\))?[^()]*)\)(.*)$", part):
                    inner, after = has
                    assert inner.strip().startswith(">") and not after.strip(), (name, role, part)
    for dark in (False, True):
        for name in ENGINES:
            assert ":has(" not in "\n".join(l for l in css_for(name, dark).splitlines() if "where(*" in l)
