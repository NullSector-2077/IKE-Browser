"""The search theme follows the dark mode when it changes on an open page (the owner, 2026-12-02:
"a volte si inceppa, specialmente con la modalità scura"): turned on for every site, for one site, off
again, the open engine's page takes the right palette without another navigation."""

from test_search_theme_browser import (  # noqa: F401  (the site fixture is shared below)
    JS,
    run,
    site,  # noqa: F401
)

STEPS = JS + r'''
PROBE = """JSON.stringify([getComputedStyle(document.querySelector('.result-title h2')).color,
  getComputedStyle(document.documentElement).colorScheme])"""

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    ike.config["search_theme"] = True
    ike.search_theme_changed()
    yield from load(view, "https://www.startpage.com/do/search?q=kde")
    yield 500
    out["light"] = json.loads((yield from js(view, PROBE)) or "[]")
    seen = []
    for step, act in (("dark", lambda: ike.set_dark_mode("on")),
                      ("site_light", lambda: ike.set_site_dark("www.startpage.com", False)),
                      ("site_dark", lambda: ike.set_site_dark("www.startpage.com", True)),
                      ("off", lambda: ike.set_dark_mode("off"))):
        act()
        for _ in range(60):                # the page is loaded again by the dark mode's change
            yield 100
            got = json.loads((yield from js(view, PROBE)) or "[]")
            if got and got != (seen[-1] if seen else None):
                pass
        out[step] = json.loads((yield from js(view, PROBE)) or "[]")
        seen.append(out[step])
'''

LIGHT_LINK, DARK_LINK = "rgb(23, 96, 143)", "rgb(61, 174, 233)"


def test_the_palette_follows_the_dark_mode(run_ike, site):  # noqa: F811
    out = run(run_ike, site, {}, steps=STEPS)
    assert out["light"] == [LIGHT_LINK, "light"], out
    assert out["dark"] == [DARK_LINK, "dark"], out
    assert out["site_light"] == [LIGHT_LINK, "light"], out
    assert out["site_dark"] == [DARK_LINK, "dark"], out
    assert out["off"] == [LIGHT_LINK, "light"], out
