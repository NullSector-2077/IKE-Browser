"""The menus of the new tab page's elements: real menus of I.K.E., drawn by Qt as the
toolbar's are (the owner: the page's own HTML panels of 1.1.31-1.1.33 never looked
like them). 1.1.34: as KDE's widgets, an element's menu opens with a right click on it,
or with "Configure" beside it in "Edit page" (the owner: no gear inside the widgets);
the page asks with ike:menu (the session's key, IkeSchemeHandler) and the menu opens
at the pointer; a choice is saved and the new tab pages are shown again.

- "clock": the clock and the date, the weather, its city, its units;
- "stats": the blocked counter, I.K.E. Kontrol; "tiles": the site tiles;
- "photo" (the Background photo button): the photo, its placement, its veil and, on I.K.E.'s own
  photo, its effects (the arcs and the planet's grid);
- "logo": its light on or off, the whole show or the circuit's only, calm after a while;
- "greet": on or off, its tone, how often its line changes, the holidays;
- "robot" (1.1.48): on or off, its dance, calm after a while, its moods;
- "search", "name", "settings": nothing of their own.
One moved or resized in "Edit page" has "Back to its place" (1.1.48; 1.2.0: its size too). Out of "Edit
page" each ends with "Remove" and "Enter Edit Mode", as a widget of KDE's.
"""

from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMenu

from . import polish
from .i18n import T

MENUS = ("clock", "stats", "tiles", "photo", "logo", "greet", "robot", "search", "name", "settings")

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


def _switches(menu, items, now, choose):
    """One choice of several, each with I.K.E.'s switch (the owner: every choice of these menus a
    switch, as the toolbar's, no round marks); the one in use is on. A choice closes the menu and is
    saved; the menu is made again each time it opens, so the switches always say what is in use.
    items: (key, text); choose(key)."""
    out = []
    for key, text in items:
        a = QAction(text, menu)
        a.setCheckable(True)
        a.setChecked(key == now)
        # a switch already on stays on (choosing what is in use changes nothing)
        a.triggered.connect(lambda _c=False, k=key, a=a, on=(key == now): (a.setChecked(True), None if on else choose(k)))
        menu.addAction(a)
        out.append(a)
    return out


def _choices(win, menu, name, items, translate=True):
    """One setting's choices as switches."""
    return _switches(menu, [(k, T(t) if translate else t) for k, t in items], win.app.config.data.get(name),
                     lambda k, n=name: _set(win, n, k))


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
    _switches(m, [("default", T("I.K.E.'s own photo")), ("none", T("No photo"))],
              "default" if default else ("none" if not has else ""), lambda h: _photo(win, h))
    m.addSection(T("Photo placement"))
    for a in _switches(m, [(k, T(t)) for k, t in PLACEMENT], cfg.data.get("newtab_bg_fit"),
                       lambda k: _look(win, "newtab_bg_fit", k)):
        a.setEnabled(has)
    try:
        veil = int(cfg.data.get("newtab_bg_veil", 35))
    except (TypeError, ValueError):
        veil = 35
    sub = polish.round_menu(QMenu("%s: %d%%" % (T("Veil over the photo"), veil), m))
    sub.setEnabled(has)
    _switches(sub, [(v, "%d%%" % v) for v in sorted(set(VEILS) | {max(0, min(newtabbg.VEIL_MAX, veil))})], veil,
              lambda n: _look(win, "newtab_bg_veil", n))
    m.addMenu(sub)
    _earth_menu(win, m, default and cfg.data.get("newtab_bg_fit") == "fill")


ARCS = (("off", "No arcs"), ("light", "Light arcs"), ("smooth", "Smooth arcs"))


def _toggle(win, menu, name, text):
    """A switch of one on/off setting of the page (text already translated): saved, the pages shown again."""
    a = QAction(text, menu)
    a.setCheckable(True)
    a.setChecked(bool(win.app.config.data.get(name, True)))
    a.triggered.connect(lambda on, n=name: _look(win, n, bool(on)))
    menu.addAction(a)
    return a


def _list_switches(win, menu, name, items, on_when_listed=True):
    """A switch for each item (key, text) of a list setting: each puts its key in the list or takes it out;
    the list keeps the items' order. on_when_listed=False: the list names those switched off."""
    now = list(win.app.config.data.get(name) or [])
    for key, text in items:
        a = QAction(text, menu)
        a.setCheckable(True)
        a.setChecked((key in now) == on_when_listed)
        a.triggered.connect(lambda v, k=key: _look(win, name, [i for i, _t in items if i != k and i in now
                                                               or i == k and bool(v) == on_when_listed]))
        menu.addAction(a)


def _earth_menu(win, m, shown):
    """I.K.E.'s own photo: its arcs and the grid on its planet, lit with the logo's light (1.1.44, the
    owner: a submenu to choose them; newtabbg.earth). Only with that photo filling the page."""
    cfg = win.app.config
    sub = polish.round_menu(QMenu(T("Photo effects"), m))
    sub.setEnabled(shown)
    sub.addSection(T("Arcs that light up"))
    _switches(sub, [(k, T(t)) for k, t in ARCS], cfg.data.get("newtab_arcs", "light"),
              lambda k: _look(win, "newtab_arcs", k))
    sub.addSeparator()
    _toggle(win, sub, "newtab_earth_grid", T("Grid on the planet"))
    m.addMenu(sub)


LOGO_FX = (("full", "Outline, grid and letters too"), ("circuits", "Only the circuit"))
EVERY = ((0, "At every new tab"), (60, "Every hour"), (120, "Every two hours"), (1440, "Once a day"))
TONES = (("greetings", "Greetings only"), ("friendly", "Also friendly messages"))
# "Calm after a while" of the logo and of the robot (1.1.48: newtab.calm_ms)
CALM_TIP = "Rests after about 20 seconds, until the page is used again: lighter on the computer"


def _logo_menu(win, m):
    cfg = win.app.config
    fx = cfg.data.get("newtab_logo_fx", "full")
    m.addSection(T("The logo's light"))
    a = QAction(T("Animate the logo"), m)
    a.setCheckable(True)
    a.setChecked(fx != "off")
    a.triggered.connect(lambda on: _look(win, "newtab_logo_fx", "full" if on else "off"))
    m.addAction(a)
    for b in _switches(m, [(k, T(t)) for k, t in LOGO_FX], fx, lambda k: _look(win, "newtab_logo_fx", k)):
        b.setEnabled(fx != "off")
    c = _toggle(win, m, "newtab_logo_calm", T("Calm after a while"))
    c.setEnabled(fx != "off")
    c.setToolTip(T(CALM_TIP))


def _greet_menu(win, m):
    from . import greeting
    cfg = win.app.config
    on = bool(cfg.data.get("newtab_greeting", True))
    m.addSection(T("Greeting on the new tab page"))
    _toggle(win, m, "newtab_greeting", T("Greeting on the new tab page"))
    m.addSection(T("Tone"))
    tone = cfg.data.get("newtab_greeting_tone", "friendly")
    for b in _switches(m, [(k, T(t)) for k, t in TONES], tone, lambda k: _look(win, "newtab_greeting_tone", k)):
        b.setEnabled(on)
    m.addSection(T("A new message"))
    every = cfg.data.get("newtab_greeting_every", 120)
    for b in _switches(m, [(k, T(t)) for k, t in EVERY], every, lambda k: _look(win, "newtab_greeting_every", k)):
        b.setEnabled(on and tone == "friendly")
    sub = polish.round_menu(QMenu(T("Holidays to remember"), m))
    sub.setEnabled(on)
    _list_switches(win, sub, "greeting_holidays", [(ident, T(name)) for ident, name, _hint in greeting.TRADITIONS])
    m.addMenu(sub)


# the robot's moods (config.ROBOT_MOODS), each with the lines it answers (greeting.js, IkeGreeting.mood)
MOOD_NAMES = {"wave": "Waving, for greetings", "alert": "On guard, for warnings",
              "serious": "Serious, for important notices", "party": "Party, for celebrations",
              "laugh": "Laughing, for fun facts", "explain": "Explaining, for tips and thoughts",
              "friendly": "Friendly, for kind words", "rest": "Sleepy, at night"}


def _robot_menu(win, m):
    """I.K.E.'s robot (1.1.48): on or off, its dance now and then, calm after a while, and each mood: one
    switched off, the robot only stands for its lines."""
    from .config import ROBOT_MOODS
    on = bool(win.app.config.data.get("newtab_robot", True))
    m.addSection(T("Robot"))
    _toggle(win, m, "newtab_robot", T("Show the robot"))
    _toggle(win, m, "newtab_robot_dance", T("Dance now and then")).setEnabled(on)
    c = _toggle(win, m, "newtab_robot_calm", T("Calm after a while"))
    c.setEnabled(on)
    c.setToolTip(T(CALM_TIP))
    sub = polish.round_menu(QMenu(T("Moods"), m))
    sub.setEnabled(on)
    _list_switches(win, sub, "newtab_robot_off", [(k, T(MOOD_NAMES[k])) for k in ROBOT_MOODS], on_when_listed=False)
    m.addMenu(sub)


def _remove(win, el):
    """An element removed from its own menu: hidden on the page (newtab.hide_element)."""
    from . import newtab
    cfg = win.app.config
    if newtab.hide_element(cfg, el):
        cfg.save()
        win.app.reload_newtabs()


def _in_page(win, code):
    """code run in the new tab page in front (its own functions, newtab.html)."""
    from .webview import is_newtab
    view = win.current_view()
    if view is not None and is_newtab(view.url()):
        view.page().runJavaScript(code, 0)


def enter_edit(win):
    """"Edit page" on the new tab page in front (the page's own ikeEdit)."""
    _in_page(win, "window.ikeEdit && window.ikeEdit(true)")


def _back(win, el):
    """"Back to its place" (1.1.48, the owner: an element moved never went back): the page's own ikeHome
    puts it where the page has it, at its own size (1.2.0), and saves the layout as "Edit page" does."""
    _in_page(win, "window.ikeHome && window.ikeHome('%s')" % el)


def build(win, which, editing=False):
    """The menu of the element `which` (MENUS), or None; in "Edit page" (editing) without
    "Remove" and "Enter Edit Mode", which are beside the element there."""
    if which not in MENUS:
        return None
    cfg = win.app.config
    win._newtab_menu_which = which
    m = polish.round_menu(QMenu(win))
    m.setObjectName("ike_newtab_menu_" + which)
    if which == "photo":
        _photo_menu(win, m)
    elif which == "logo":
        _logo_menu(win, m)
    elif which == "greet":
        _greet_menu(win, m)
    elif which == "robot":
        _robot_menu(win, m)
    elif which == "clock":
        m.addSection(T("New tab page"))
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
    elif which == "stats":
        m.addSection(T("Blocked counter"))
        _choices(win, m, "blocked_counter", COUNTER)
        m.addSeparator()
        a = m.addAction("I.K.E. Kontrol")
        a.triggered.connect(lambda _c=False: win.navigate("ike:kontrol"))
    elif which == "tiles":
        m.addSection(T("Site tiles"))
        _choices(win, m, "newtab_tiles", TILES)
        hidden = cfg.data.get("newtab_tiles_hidden")
        if isinstance(hidden, list) and hidden:
            a = m.addAction(T("Show the hidden tiles again"))
            a.triggered.connect(lambda _c=False: _set(win, "newtab_tiles_hidden", "clear"))
    from . import newtab
    now = newtab.layout(cfg)
    moved = which in now["at"] or which in now["size"]
    if m.actions() and (moved or not editing):
        m.addSeparator()
    if moved:
        a = m.addAction(_icon(("edit-undo",)), T("Back to its place"))
        a.triggered.connect(lambda _c=False, el=which: _back(win, el))
    if not editing:
        if which in newtab.ELEMENTS:
            a = m.addAction(_icon(("edit-delete-remove", "edit-delete")), T("Remove"))
            a.triggered.connect(lambda _c=False, el=which: _remove(win, el))
        a = m.addAction(_icon(("document-edit", "document-edit-symbolic", "preferences-desktop-theme")), T("Enter Edit Mode"))
        a.triggered.connect(lambda _c=False: enter_edit(win))
    m.addSeparator()
    a = m.addAction(_icon(("configure", "emblem-system-symbolic")), T("Settings"))
    a.triggered.connect(lambda _c=False: win.open_settings("newtab"))
    return m


def _icon(names):
    from . import icons
    return icons.themed(names)
