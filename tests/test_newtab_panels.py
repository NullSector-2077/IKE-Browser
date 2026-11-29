"""The new tab page is customised from the new tab page itself (the owner): a gear inside the corner
(clock and weather) and one inside the counter each open the widget's menu, a real menu of I.K.E.'s
drawn by Qt as the toolbar's (newtabmenu.py; the page's own HTML panels of 1.1.31 never looked like
them); a choice in it changes only that setting and the page comes back in place. Only the page
itself can ask for a menu or change a setting (the session's key); a web page cannot. The names of
the favourite sites are in the text colour, readable in the light and the dark theme."""

import sys

from conftest import APP
from test_security import JS

sys.path.insert(0, str(APP))


class Cfg:
    def __init__(self, **data):
        self.data = data


def test_a_panel_changes_only_its_own_settings():
    from ike import newtab

    cfg = Cfg(newtab_clock=True, weather_unit="celsius", newtab_tiles_hidden=["https://a.example/"],
              default_engine="Startpage")
    assert newtab.set_from_panel(cfg, "newtab_clock", "0") and cfg.data["newtab_clock"] is False
    assert not newtab.set_from_panel(cfg, "newtab_clock", "0")                    # already so
    assert newtab.set_from_panel(cfg, "weather_unit", "fahrenheit") and cfg.data["weather_unit"] == "fahrenheit"
    assert newtab.set_from_panel(cfg, "newtab_tiles_hidden", "clear") and cfg.data["newtab_tiles_hidden"] == []
    for name, value in (("weather_unit", "kelvin"), ("newtab_clock", "true"), ("default_engine", "Google"),
                        ("shield_level", "0"), ("blocked_counter", ""), ("newtab_tiles", "evil"), ("", "")):
        before = dict(cfg.data)
        assert not newtab.set_from_panel(cfg, name, value), (name, value)
        assert cfg.data == before, (name, value)


def test_the_gears_ask_for_a_menu_and_hold_nothing_else():
    from ike import newtab
    cfg = Cfg(newtab_clock=True, newtab_weather=True, weather_city='Roma"<b>', weather_unit="celsius")
    for which in ("corner", "stats"):
        text = newtab.panel_html(cfg, which, "<svg></svg>")
        assert 'data-menu="ike:menu?w=%s"' % which in text, text
        assert "href=" not in text and "Roma" not in text and "<b>" not in text, text


STEPS = JS + r'''
def menu_of(ike, view, which):
    win = ike.windows[0]
    yield from js(view, "document.querySelector('.np-%s .np-gear').click()" % which)
    for _ in range(60):
        yield 50
        m = getattr(win, "_newtab_menu", None)
        if m is not None and m.isVisible():
            return m
    return None

def texts(m):
    out = []
    for a in m.actions():
        out.append(a.text())
        if a.menu() is not None:
            out.append([b.text() for b in a.menu().actions()])
    return out

def steps(ike, qapp, out):
    import time
    from PyQt6.QtCore import QUrl
    asked = []
    ike.shields.menu_requested.connect(lambda w, x, y, t: asked.append(w))
    ike.config["weather_city"], ike.config["weather_lat"], ike.config["weather_lon"] = "Roma", 41.89, 12.51
    ike.weather.data = {"key": [41.89, 12.51, "celsius"], "time": time.time(), "temp": 12, "code": 2,
                        "wind": 14.4}
    ike.storage.add_bookmark("https://example.org/", "Example")
    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "ike:newtab")
    yield 600
    out["first"] = yield from js(view, """(function () {
      var g = document.querySelectorAll('.np-gear'), name = document.querySelector('.tile .name');
      return {gears: g.length, panels: document.querySelectorAll('.np').length,
              name: getComputedStyle(name).color, body: getComputedStyle(document.body).color,
              weight: getComputedStyle(name).fontWeight,
              menus: [].map.call(g, function (b) { return b.getAttribute('data-menu').replace(/k=\\w+/, 'k'); })};
    })()""")
    steps_before = view.history().count()
    m = yield from menu_of(ike, view, "corner")
    out["corner"] = texts(m) if m else None
    unit = [a for a in m.actions() if a.menu() is not None][0].menu()
    [a for a in unit.actions() if a.text() == "°F"][0].trigger()
    m.close()
    for _ in range(100):
        yield 50
        if ike.config["weather_unit"] == "fahrenheit" and not view.loading:
            break
    yield 900
    out["unit"] = ike.config["weather_unit"]
    out["saved"] = __import__("json").load(open(ike.config.path))["weather_unit"]
    out["url"] = view.url().toString()
    out["steps"] = [steps_before, view.history().count()]
    out["still"] = yield from js(view, "document.body.classList.contains('still')")
    m = yield from menu_of(ike, view, "stats")
    out["stats"] = texts(m) if m else None
    [a for a in m.actions() if a.text() == "Since I.K.E. was installed"][0].trigger()
    m.close()
    for _ in range(100):
        yield 50
        if ike.config["blocked_counter"] == "total" and not view.loading:
            break
    out["counter"] = ike.config["blocked_counter"]
    # the Background photo button: its own menu (not the Settings window)
    yield from js(view, "document.querySelector('.nt-photo').click()")
    m = None
    for _ in range(60):
        yield 50
        m = getattr(win, "_newtab_menu", None)
        if m is not None and m.isVisible() and m.objectName().endswith("photo"):
            break
    out["photo"] = texts(m) if m is not None else None
    out["photo_url"] = view.url().toString()
    [a for a in m.actions() if a.text() == "No photo"][0].trigger()
    m.close()
    for _ in range(60):
        yield 50
        if ike.config["newtab_bg"] == "":
            break
    out["bg"] = ike.config["newtab_bg"]
    out["asked"] = list(asked)
    # without the session's key (a web page's link opened by hand): nothing changes, no menu
    yield from load(view, "ike:ntset?s=weather_unit&v=celsius")
    yield from load(view, "ike:ntset?s=newtab_clock&v=0&k=wrong")
    yield from load(view, "ike:menu?w=corner&x=1&y=1&k=wrong")
    out["no key"] = [ike.config["weather_unit"], ike.config["newtab_clock"], view.url().toString()]
    # with the key, a setting the menus do not have: nothing changes
    yield from load(view, "ike:ntset?s=default_engine&v=Google&k=" + ike.shields.action_key)
    out["other"] = ike.config["default_engine"]
    # a web page cannot use either, in any way
    page = """<body><img src="ike:ntset?s=newtab_clock&v=0"><img src="ike:menu?w=corner&x=1&y=1">
        <iframe src="ike:ntset?s=newtab_clock&v=0"></iframe>
        <script>fetch('ike:ntset?s=newtab_clock&v=0').catch(function () {});</script>"""
    view.setHtml(page, QUrl("http://site.example/"))
    yield 1500
    view.setHtml("<script>location.href = 'ike:ntset?s=newtab_clock&v=0';</script>", QUrl("http://site.example/2"))
    yield 1500
    out["web"] = ike.config["newtab_clock"]
    out["asked_after"] = list(asked)
'''


def test_the_widgets_menus_on_the_page(run_ike):
    out = run_ike(STEPS, settings={"newtab_clock": True, "newtab_weather": True, "welcome_done": True},
                  env={"IKE_TEST_WEATHER": "http://127.0.0.1:9"}, timeout=150)
    f = out["first"]
    assert f["gears"] == 2 and f["panels"] == 0, f
    assert f["menus"] == ["ike:menu?w=corner&k", "ike:menu?w=stats&k"], f
    assert f["name"] == f["body"] and int(f["weight"]) >= 500, f       # the names in the text colour
    c = out["corner"]
    assert c[:3] == ["New tab page", "Show the clock and the date", "Show the weather"], c
    assert "City for the weather: Roma" in c and ["°C", "°F"] in c, c
    assert out["unit"] == "fahrenheit" and out["saved"] == "fahrenheit"
    assert out["url"] == "ike:newtab", out["url"]
    assert out["steps"][1] == out["steps"][0], out["steps"]             # no new step in the history
    assert out["still"] is True                                         # drawn again in place, nothing fades in
    st = out["stats"]
    assert "Blocked counter" in st and "Site tiles" in st and "I.K.E. Kontrol" in st and "Settings" in st, st
    assert out["counter"] == "total"
    p = out["photo"]
    assert p[0] == "Background photo" and "Choose a photo…" in p and "I.K.E.'s own photo" in p, p
    assert "Photo placement" in p and "Fill the page" in p, p
    assert out["photo_url"] == "ike:newtab" and out["bg"] == "", out     # no Settings window, the photo gone
    assert out["asked"] == ["corner", "stats", "photo"], out["asked"]
    assert out["no key"] == ["fahrenheit", True, "ike:newtab"], out["no key"]
    assert out["other"] == "Startpage"
    assert out["web"] is True and out["asked_after"] == ["corner", "stats", "photo"], out


def test_only_a_light_drawing_on_nothing_gets_the_dark_plate():
    """The owner: black corners behind icons. An icon on its own white square is not a light drawing."""
    from PyQt6.QtCore import QBuffer, QIODevice
    from PyQt6.QtGui import QColor, QImage, QPainter

    from ike import newtab

    def png(draw):
        img = QImage(64, 64, QImage.Format.Format_ARGB32)
        img.fill(QColor(0, 0, 0, 0))
        p = QPainter(img)
        draw(p)
        p.end()
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf, "PNG")
        return bytes(buf.data())
    square = png(lambda p: (p.fillRect(0, 0, 64, 64, QColor("#ffffff")), p.fillRect(24, 16, 16, 32, QColor("#000"))))
    light = png(lambda p: (p.fillRect(24, 8, 16, 48, QColor("#ffffff")), p.fillRect(8, 24, 48, 16, QColor("#fff"))))
    dark = png(lambda p: p.fillRect(16, 16, 32, 32, QColor("#202020")))
    assert newtab.light_logo(square) is False                    # dark letter on its white square: light plate
    assert newtab.light_logo(light) is True                      # white cross on nothing: dark plate
    assert newtab.light_logo(dark) is False
