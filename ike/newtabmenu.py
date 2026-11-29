"""The menus of the new tab page's widgets: real menus of I.K.E., drawn by Qt as the
toolbar's are (the owner: the page's own HTML panels of 1.1.31-1.1.33 never looked
like them). The gear inside a widget asks for its menu with ike:menu (the session's
key, IkeSchemeHandler); the menu opens under the gear, and a choice is saved and the
new tab pages are shown again (newtab.set_from_panel: only these settings and values).

- "corner": the clock and the date, the weather, its city, its units;
- "stats": the blocked counter, the site tiles, I.K.E. Kontrol;
- "photo" (the Background photo button): the photo, its placement and its veil.
"""

from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import QMenu

from . import polish
from .i18n import T

MENUS = ("corner", "stats", "photo")

TEMPERATURE = (("celsius", "°C"), ("fahrenheit", "°F"))
WIND = (("auto", "Automatic"), ("kmh", "km/h"), ("mph", "mph"), ("ms", "m/s"), ("kn", "kn"))
PRESSURE = (("auto", "Automatic"), ("hpa", "hPa"), ("mbar", "mbar"), ("inhg", "inHg"), ("mmhg", "mmHg"))
COUNTER = (("month", "This month (starts again on the first of each month)"),
           ("total", "Since I.K.E. was installed"))
TILES = (("bookmarks", "My bookmarks"), ("visited", "The sites I visit most"), ("none", "None"))


def _set(win, name, value):
    """Saved, and the new tab pages shown again (still: drawn as they were, nothing fades in)."""
    app = win.app
    app.shields.panel_setting(name, value, getattr(win, "_newtab_menu_which", ""))
    app.reload_newtabs()


def _switch(win, menu, name, text):
    a = QAction(T(text), menu)
    a.setCheckable(True)
    a.setChecked(bool(win.app.config.data.get(name)))
    a.toggled.connect(lambda on, n=name: _set(win, n, "1" if on else "0"))
    menu.addAction(a)
    return a


def _choices(win, menu, name, items, translate=True):
    """One choice of several, marked as the toolbar's menus mark the protection level."""
    now = win.app.config.data.get(name)
    group = QActionGroup(menu)
    group.setExclusive(True)
    for key, text in items:
        a = QAction(T(text) if translate else text, menu)
        a.setCheckable(True)
        a.setChecked(key == now)
        group.addAction(a)
        a.triggered.connect(lambda _c=False, n=name, k=key: _set(win, n, k))
        menu.addAction(a)
    return group


def _units(win, menu, name, title, items):
    """A unit's choices in a submenu whose title says the one in use."""
    now = dict(items).get(win.app.config.data.get(name), "")
    sub = polish.round_menu(QMenu("%s: %s" % (T(title), T(now) if now == "Automatic" else now), menu))
    _choices(win, sub, name, items, translate=False)
    for a in sub.actions():
        if a.text() == "Automatic":
            a.setText(T("Automatic"))
    menu.addMenu(sub)
    return sub


PLACEMENT = (("fill", "Fill the page"), ("fit", "Show the whole photo"), ("centre", "Centre at its own size"))
VEILS = (0, 20, 35, 50, 70)


def _photo(win, how):
    """A photo chosen from the menu: a file, I.K.E.'s own, or none; saved, the pages shown again."""
    from PyQt6.QtWidgets import QFileDialog

    from . import newtabbg
    cfg = win.app.config
    if how == "choose":
        from pathlib import Path
        path, _f = QFileDialog.getOpenFileName(win, T("Choose a photo"), str(Path.home()),
                                               "%s (%s)" % (T("Pictures"), newtabbg.filters()))
        if not path:
            return
        problem = newtabbg.set_photo(cfg, path)
        if problem:
            win.toast(T(problem), 5000)
            return
    elif how == "default":
        newtabbg.use_default(cfg)
    else:
        newtabbg.remove_photo(cfg)
    cfg.save()
    win.app.reload_newtabs()


def _look(win, name, value):
    cfg = win.app.config
    if cfg.data.get(name) != value:
        cfg[name] = value
        cfg.save()
        win.app.reload_newtabs()


def _photo_menu(win, m):
    from . import newtabbg
    cfg = win.app.config
    default = newtabbg.is_default(cfg)
    has = default or newtabbg.current(cfg) is not None
    m.addSection(T("Background photo"))
    a = m.addAction(T("Choose a photo") + "…")
    a.triggered.connect(lambda _c=False: _photo(win, "choose"))
    group = QActionGroup(m)
    for how, text, on in (("default", "I.K.E.'s own photo", default), ("none", "No photo", not has)):
        b = QAction(T(text), m)
        b.setCheckable(True)
        b.setChecked(on)
        group.addAction(b)
        b.triggered.connect(lambda _c=False, h=how: _photo(win, h))
        m.addAction(b)
    m.addSection(T("Photo placement"))
    now = cfg.data.get("newtab_bg_fit")
    group = QActionGroup(m)
    for key, text in PLACEMENT:
        b = QAction(T(text), m)
        b.setCheckable(True)
        b.setChecked(key == now)
        b.setEnabled(has)
        group.addAction(b)
        b.triggered.connect(lambda _c=False, k=key: _look(win, "newtab_bg_fit", k))
        m.addAction(b)
    try:
        veil = int(cfg.data.get("newtab_bg_veil", 35))
    except (TypeError, ValueError):
        veil = 35
    sub = polish.round_menu(QMenu("%s: %d%%" % (T("Veil over the photo"), veil), m))
    sub.setEnabled(has)
    group = QActionGroup(sub)
    for v in sorted(set(VEILS) | {max(0, min(newtabbg.VEIL_MAX, veil))}):
        b = QAction("%d%%" % v, sub)
        b.setCheckable(True)
        b.setChecked(v == veil)
        group.addAction(b)
        b.triggered.connect(lambda _c=False, n=v: _look(win, "newtab_bg_veil", n))
        sub.addAction(b)
    m.addMenu(sub)


def build(win, which):
    """The menu of the widget `which` ("corner" or "stats"), or None."""
    if which not in MENUS:
        return None
    cfg = win.app.config
    win._newtab_menu_which = which
    m = polish.round_menu(QMenu(win))
    m.setObjectName("ike_newtab_menu_" + which)
    if which == "photo":
        _photo_menu(win, m)
    else:
        m.addSection(T("New tab page"))
    if which == "photo":
        pass
    elif which == "corner":
        _switch(win, m, "newtab_clock", "Show the clock and the date")
        _switch(win, m, "newtab_weather", "Show the weather")
        if cfg.data.get("newtab_weather"):
            m.addSeparator()
            city = cfg.data.get("weather_city") if isinstance(cfg.data.get("weather_city"), str) else ""
            a = m.addAction(T("City for the weather") + (": " + city[:40] if city else "…"))
            a.triggered.connect(lambda _c=False: win.open_settings("newtab"))
            _units(win, m, "weather_unit", "Temperature", TEMPERATURE)
            _units(win, m, "weather_wind_unit", "Wind", WIND)
            _units(win, m, "weather_pressure_unit", "Pressure", PRESSURE)
    else:
        m.addSection(T("Blocked counter"))
        _choices(win, m, "blocked_counter", COUNTER)
        m.addSection(T("Site tiles"))
        _choices(win, m, "newtab_tiles", TILES)
        hidden = cfg.data.get("newtab_tiles_hidden")
        if isinstance(hidden, list) and hidden:
            a = m.addAction(T("Show the hidden tiles again"))
            a.triggered.connect(lambda _c=False: _set(win, "newtab_tiles_hidden", "clear"))
        m.addSeparator()
        a = m.addAction("I.K.E. Kontrol")
        a.triggered.connect(lambda _c=False: win.navigate("ike:kontrol"))
    m.addSeparator()
    a = m.addAction(T("Settings"))
    a.triggered.connect(lambda _c=False: win.open_settings("newtab"))
    return m
