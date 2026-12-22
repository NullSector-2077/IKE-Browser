"""The new tab page is customised from the new tab page itself (the owner): as KDE's widgets, a right
click on an element (the clock and the weather, the counter, the site tiles...) opens its menu, a real
menu of I.K.E.'s drawn by Qt as the toolbar's (newtabmenu.py), with "Remove" and "Enter Edit Mode" at
its end (1.1.34: no gear inside the widgets any more); a choice in it changes only that setting and the
page comes back in place. "Edit page" (made after KDE Plasma's edit mode) moves an element on the
page's grid and keeps it there. Only the page itself can ask for a menu, change a setting or the
layout (the session's key); a web page cannot. The names of the favourite sites are in the text
colour, readable in the light and the dark theme."""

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


def test_the_layout_keeps_only_the_pages_elements_and_sane_values():
    from ike import newtab
    # a point on the grid's nearest quarter of a step (1.2.0), whole steps kept as they were
    clean = newtab.layout_clean({"at": {"clock": [12.4, -3], "logo": [99, 5.1], "greet": [3, 2], "evil": [1, 1], "name": ["1", 2],
                                        "search": [True, 2], "stats": [1, 2, 3], "tiles": [float("nan"), 1]},
                                 "hidden": ["greet", "nope", "greet"], "size": {"logo": 9, "name": 0.1, "x": 1.2,
                                                                                "search": 1},
                                 "plain": ["clock", "logo"], "other": 1})
    assert clean == {"at": {"greet": [3, 2], "logo": [24, 5], "clock": [12.5, 0]}, "hidden": ["greet"],
                     "size": {"logo": 1.8, "name": 0.6}, "plain": ["clock"]}, clean
    assert newtab.layout_clean("x") == {"at": {}, "hidden": [], "size": {}, "plain": []}
    cfg = Cfg()
    assert newtab.set_layout(cfg, '{"at": {"clock": [12, 0]}, "hidden": ["stats"]}')
    assert cfg.data["newtab_layout"] == {"clock": [12, 0]} and cfg.data["newtab_hidden"] == ["stats"], cfg.data
    assert not newtab.set_layout(cfg, '{"at": {"clock": [12, 0]}, "hidden": ["stats"]}')        # nothing new
    for bad in ("not json", "[" * 5000, None):
        assert not newtab.set_layout(cfg, bad)
    assert newtab.hide_element(cfg, "logo") and cfg.data["newtab_hidden"] == ["logo", "stats"]
    assert not newtab.hide_element(cfg, "logo") and not newtab.hide_element(cfg, "evil")


# an element's own menu opened with a right click on it, and its texts (shared with test_newtab_places.py)
MENU = r'''
def menu_of(ike, view, which):
    win = ike.windows[0]
    yield from js(view, "var n = document.querySelector('[data-el=%s]'), r = n.getBoundingClientRect();"
                        "n.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true,"
                        " clientX: r.left + 4, clientY: r.top + 4})); 1" % which)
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
'''
STEPS = JS + MENU + r'''
def steps(ike, qapp, out):
    import time
    from PyQt6.QtCore import QUrl
    asked = []
    ike.shields.menu_requested.connect(lambda w, x, y, t, e: asked.append(w))
    ike.config["weather_city"], ike.config["weather_lat"], ike.config["weather_lon"] = "Roma", 41.89, 12.51
    ike.weather.data = {"key": [41.89, 12.51, "celsius"], "time": time.time(), "temp": 12, "code": 2,
                        "wind": 14.4}
    ike.storage.add_bookmark("https://example.org/", "Example")
    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "ike:newtab")
    yield 600
    out["first"] = yield from js(view, """(function () {
      var name = document.querySelector('.tile .name');
      return {gears: document.querySelectorAll('.np-gear, .np-wrap').length, panels: document.querySelectorAll('.np').length,
              name: getComputedStyle(name).color, body: getComputedStyle(document.body).color,
              weight: getComputedStyle(name).fontWeight,
              elements: [].map.call(document.querySelectorAll('[data-el]'), function (e) { return e.getAttribute('data-el'); }),
              menus: [].map.call(document.querySelectorAll('[data-menu]'), function (b) {
                return b.getAttribute('data-menu').replace(/k=\\w+/, 'k'); })};
    })()""")
    # 1.2.5: a right click on the weather's credit, a link, keeps the page's menu, as one on a site's tile (below)
    kept = yield from js(view, "(function () { var a = document.querySelector('.wx-by'), r = a.getBoundingClientRect();"
                               " return a.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true,"
                               " clientX: r.left + 4, clientY: r.top + 4})); })()")
    yield 300
    out["credit_link"] = [kept, len(asked)]
    steps_before = view.history().count()
    m = yield from menu_of(ike, view, "clock")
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
    m = yield from menu_of(ike, view, "tiles")
    out["tiles"] = texts(m) if m else None
    m.close()
    # a right click on a site's own tile keeps the page's menu (open in a new tab...): no element's menu
    n = len(asked)
    yield from js(view, "var a = document.querySelector('.tile a'), r = a.getBoundingClientRect();"
                        "a.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true,"
                        " clientX: r.left + 4, clientY: r.top + 4})); 1")
    yield 600
    out["tile_link"] = len(asked) - n
    # "Remove" in the counter's menu: the counter goes, the page drawn again without it
    m = yield from menu_of(ike, view, "stats")
    [a for a in m.actions() if a.text() == "Remove"][0].trigger()
    m.close()
    for _ in range(100):
        yield 50
        if ike.config["newtab_hidden"] == ["stats"] and not view.loading:
            break
    yield 600
    out["removed"] = [ike.config["newtab_hidden"],
                      (yield from js(view, "getComputedStyle(document.querySelector('[data-el=stats]')).display"))]
    # "Edit page": the clock dragged to the top of the page, on the grid, kept
    yield from js(view, "window.ikeEdit(true); 1")
    yield 700
    out["edit"] = yield from js(view, "[document.documentElement.classList.contains('editing'),"
                                      " document.querySelectorAll('.kd-card .kd-btn').length]")
    yield from js(view, """(function () {
      var n = document.querySelector('[data-el=clock]'), r = n.getBoundingClientRect(), x = (r.left + r.right) / 2,
          y = (r.top + r.bottom) / 2;
      function ev(t, a, b) { n.dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, clientX: a, clientY: b,
                                                                   button: 0, pointerId: 1})); }
      ev('pointerdown', x, y); ev('pointermove', x - 50, y - 50); ev('pointermove', x - 400, y - 900);
      ev('pointerup', x - 400, y - 900); return 1; })()""")
    for _ in range(60):
        yield 50
        if ike.config["newtab_layout"].get("clock"):
            break
    out["moved"] = ike.config["newtab_layout"]
    yield from js(view, "window.ikeEdit(false); 1")
    for _ in range(60):
        yield 50
        if not view.loading:
            break
    yield 900
    out["after"] = yield from js(view, """(function () { var n = document.querySelector('[data-el=clock]'),
      r = n.getBoundingClientRect(); return [getComputedStyle(n).position, r.top >= 0, r.top < innerHeight / 3,
      document.documentElement.classList.contains('editing')]; })()""")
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
    yield from load(view, "ike:menu?w=clock&x=1&y=1&k=wrong")
    yield from load(view, "ike:layout?set=%7B%22hidden%22%3A%5B%22search%22%5D%7D&k=wrong")
    out["no key"] = [ike.config["weather_unit"], ike.config["newtab_clock"], view.url().toString(),
                     ike.config["newtab_hidden"]]
    # with the key, a setting the menus do not have: nothing changes
    yield from load(view, "ike:ntset?s=default_engine&v=Google&k=" + ike.shields.action_key)
    out["other"] = ike.config["default_engine"]
    # a web page cannot use either, in any way
    page = """<body><img src="ike:ntset?s=newtab_clock&v=0"><img src="ike:menu?w=clock&x=1&y=1">
        <img src="ike:layout?set=%7B%22hidden%22%3A%5B%22search%22%5D%7D"><img src="ike:icon?n=configure&s=22">
        <iframe src="ike:ntset?s=newtab_clock&v=0"></iframe>
        <script>fetch('ike:ntset?s=newtab_clock&v=0').catch(function () {});</script>"""
    view.setHtml(page, QUrl("http://site.example/"))
    yield 1500
    view.setHtml("<script>location.href = 'ike:ntset?s=newtab_clock&v=0';</script>", QUrl("http://site.example/2"))
    yield 1500
    out["web"] = ike.config["newtab_clock"]
    out["web_layout"] = ike.config["newtab_hidden"]
    out["asked_after"] = list(asked)
'''


def test_the_widgets_menus_on_the_page(run_ike):
    out = run_ike(STEPS, settings={"newtab_clock": True, "newtab_weather": True, "welcome_done": True},
                  env={"IKE_TEST_WEATHER": "http://127.0.0.1:9"}, timeout=150)
    f = out["first"]
    assert f["gears"] == 0 and f["panels"] == 0, f                     # no gear inside the widgets
    assert f["menus"] == ["ike:menu?w=photo&k"], f                      # only the photo's button, on a click
    assert sorted(f["elements"]) == sorted(["clock", "settings", "photo", "robot", "greet", "logo", "name", "search",
                                            "tiles", "stats"]), f
    assert f["name"] == f["body"] and int(f["weight"]) >= 500, f       # the names in the text colour
    c = out["corner"]
    assert c[:3] == ["New tab page", "Show the clock and the date", "Show the weather"], c
    assert "City for the weather: Roma" in c and ["°C", "°F"] in c, c
    assert out["unit"] == "fahrenheit" and out["saved"] == "fahrenheit"
    assert out["url"] == "ike:newtab", out["url"]
    assert out["steps"][1] == out["steps"][0], out["steps"]             # no new step in the history
    assert out["still"] is True                                         # drawn again in place, nothing fades in
    assert c[-4:] == ["Remove", "Enter Edit Mode", "", "Settings"], c   # as a widget of KDE's
    st = out["stats"]
    assert "Blocked counter" in st and "I.K.E. Kontrol" in st and "Settings" in st and "Site tiles" not in st, st
    assert out["counter"] == "total"
    assert "Site tiles" in out["tiles"] and "My bookmarks" in out["tiles"], out["tiles"]
    assert out["tile_link"] == 0 and out["credit_link"] == [True, 0], out["credit_link"]
    assert out["removed"] == [["stats"], "none"], out["removed"]
    assert out["edit"] == [True, 5], out["edit"]
    assert list(out["moved"]) == ["clock"] and out["moved"]["clock"][1] <= 1, out["moved"]
    assert out["after"] == ["fixed", True, True, False], out["after"]
    p = out["photo"]
    assert p[0] == "Background photo" and "Choose a photo…" in p and "I.K.E.'s own photo" in p, p
    assert "Photo placement" in p and "Fill the page" in p, p
    assert out["photo_url"] == "ike:newtab" and out["bg"] == "", out     # no Settings window, the photo gone
    assert out["asked"] == ["clock", "stats", "tiles", "stats", "photo"], out["asked"]
    assert out["no key"] == ["fahrenheit", True, "ike:newtab", ["stats"]], out["no key"]
    assert out["other"] == "Startpage"
    assert out["web"] is True and out["asked_after"] == out["asked"], out
    assert out["web_layout"] == ["stats"], out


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
