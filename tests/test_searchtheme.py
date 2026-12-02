"""Pure tests for the experimental local search theme."""
import pytest

from ike.searchtheme import ENGINES, css_for, engine_for, script_for


@pytest.mark.parametrize(("url", "engine"), [
    ("https://www.startpage.com/do/search?q=kde", "Startpage"),
    ("https://www.startpage.com/sp/settings", "Startpage"),
    ("https://duckduckgo.com/?q=kde&ia=images", "DuckDuckGo"),
    ("https://search.brave.com/videos?q=kde", "Brave Search"),
    ("https://www.qwant.com/?q=kde&t=web", "Qwant"),
    ("https://www.ecosia.org/search?q=kde", "Ecosia"),
    ("https://www.mojeek.com/search?q=kde", "Mojeek"),
    ("https://www.google.com/search?q=kde", "Google"),
    ("https://www.google.it/search?q=kde&tbm=isch", "Google"),
    ("https://www.bing.com/images/search?q=kde", "Bing"),
    ("https://it.wikipedia.org/w/index.php?search=kde", "Wikipedia"),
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
    "https://accounts.google.com/",
    "https://www.google.com/maps",
    "https://www.google.com/recaptcha",
    "https://it.wikipedia.org/wiki/KDE",
    "https://it.wikipedia.org/w/index.php?title=KDE&action=edit&search=KDE",
    "https://www.youtube.com/watch?v=123",
    "https://www.youtube.com/results",
    "https://example.org/search?q=kde",
    "file:///tmp/search.html",
    "ike://newtab",
])
def test_no_theme_outside_allowlist(url):
    assert engine_for(url) is None
    assert "appendChild" not in script_for(url)


@pytest.mark.parametrize("name", sorted(ENGINES))
@pytest.mark.parametrize("dark", [False, True])
def test_local_css(name, dark):
    css = css_for(name, dark)
    assert "color-scheme: " + ("dark" if dark else "light") in css
    assert "url(" not in css and "@import" not in css
    for forbidden in ("backdrop-filter", "box-shadow", "animation:", "transition:",
                      "display: none", "visibility: hidden", "position: fixed"):
        assert forbidden not in css
    assert len(css.encode("utf-8")) < 8192


def test_youtube_styles_are_search_scoped():
    css = css_for("YouTube", True)
    assert "html, body" not in css
    assert "ytd-search" in css


def test_palette_validation():
    assert "#123456" in css_for("Startpage", overrides={"accent": "#123456"})
    with pytest.raises(ValueError):
        css_for("Startpage", overrides={"accent": "red; background:url(https://example.org)"})
    with pytest.raises(ValueError):
        css_for("Startpage", overrides={"unknown": "#123456"})


def test_one_shot_script():
    js = script_for("https://www.startpage.com/do/search?q=secret", True)
    assert "secret" not in js
    assert "window.top !== window" in js
    assert "cfg.hosts.includes(loc.hostname)" in js
    assert "cfg.paths.includes(loc.pathname)" in js
    for forbidden in ("MutationObserver", "setInterval", "setTimeout", "fetch(", "XMLHttpRequest",
                      "localStorage", "document.cookie", "innerHTML"):
        assert forbidden not in js
