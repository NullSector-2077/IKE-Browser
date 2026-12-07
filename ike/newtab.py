"""The new tab page beyond its frame: the counter per month and the site tiles.

Everything shown here that comes from outside (titles of pages, addresses) is
untrusted text: it is escaped, and only web addresses become links.
"""

import html
import time
from urllib.parse import quote, urlsplit

from .i18n import T

TILES = 32                    # how many tiles at most: two rows of 16 on a wide window
HIDDEN_MAX = 200              # hidden tiles remembered


# --- the counter per month -------------------------------------------------
def month_key(now=None):
    return time.strftime("%Y-%m", time.localtime(now))


def _before(key):
    """The month before "YYYY-MM"."""
    try:
        y, m = int(key[:4]), int(key[5:7])
    except (ValueError, TypeError):
        return ""
    return "%04d-%02d" % ((y, m - 1) if m > 1 else (y - 1, 12))


def _month(config):
    m = config.data.get("blocked_month")
    if not isinstance(m, dict):
        m = {}
    count, prev = m.get("count", 0), m.get("prev", 0)
    return {"key": m.get("key") if isinstance(m.get("key"), str) else "",
            "count": count if isinstance(count, int) and not isinstance(count, bool) and count >= 0 else 0,
            "prev_key": m.get("prev_key") if isinstance(m.get("prev_key"), str) else "",
            "prev": prev if isinstance(prev, int) and not isinstance(prev, bool) and prev >= 0 else 0}


def roll(config, now=None):
    """Start a new month when the calendar did. Returns the month's record."""
    m = _month(config)
    key = month_key(now)
    if m["key"] != key:
        # the month that just ended is kept for the "last month" figure, but only
        # if it really was the month before (the browser may have been unused for long)
        ended = m["key"] == _before(key)
        m = {"key": key, "count": 0,
             "prev_key": m["key"] if ended else "", "prev": m["count"] if ended else 0}
    config.data["blocked_month"] = m
    return m


_known = [0.0, ""]            # until when (epoch) the current month's key is known, and that key


def count_blocked(config, now=None):
    """One more tracker or ad blocked. Called for every blocked request, so the
    calendar is looked at once a month, not each time."""
    config.data["blocked_total"] += 1
    if now is None:
        m = config.data.get("blocked_month")
        if time.time() < _known[0] and type(m) is dict and m.get("key") == _known[1] and type(m.get("count")) is int:
            m["count"] += 1
            return
    roll(config, now)["count"] += 1
    if now is None:
        t = time.localtime()
        _known[0] = time.mktime((t.tm_year, t.tm_mon + 1, 1, 0, 0, 0, 0, 0, -1))      # the first of next month
        _known[1] = month_key()


def month_name(key):
    """ "November" for "2026-11", in the language of the interface."""
    names = ("January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December")
    try:
        return T(names[int(key[5:7]) - 1])
    except (ValueError, IndexError, TypeError):
        return ""


def _number(n):
    return "{:,}".format(int(n)).replace(",", ".")


def stats_html(config, level_label, level, now=None):
    """The figures under the search field."""
    cells = []
    if config.data.get("blocked_counter") == "total":
        cells.append((_number(config["blocked_total"]), T("trackers and ads blocked"), True))
    else:
        # this month only (the owner, 2026-12-02); the month before is on ike:kontrol
        m = roll(config, now)
        cells.append((_number(m["count"]), T("blocked in %s") % month_name(m["key"]), True))
    out = []
    for value, label, main in cells:
        out.append('<div%s><b class="num" data-n="%s">%s</b><span>%s</span></div>' % (
            ' class="main"' if main else "", value.replace(".", ""), value, html.escape(label)))
    out.append('<div><b>%s</b><span>%s</span></div>' % (html.escape(level), html.escape(level_label)))
    return "".join(out)


# --- site tiles -------------------------------------------------------------
def web_address(text):
    """A clean http(s) address from what the user typed, or ""."""
    text = (text or "").strip()
    if not text or any(c in text for c in " \t\r\n\"'<>`\\"):
        return ""
    if "://" not in text:
        # "example.org" or "example.org:8080/x"; anything else with a colon before
        # the path is another kind of address ("javascript:…", "data:…")
        head = text.split("/", 1)[0]
        if ":" in head and not head.rsplit(":", 1)[1].isdigit():
            return ""
        text = "https://" + text
    try:
        parts = urlsplit(text)
        host, _port = parts.hostname or "", parts.port     # a port that is not a number raises
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or len(text) > 2000:
        return ""
    if not host or not all(c.isalnum() or c in "-." for c in host) or parts.username or parts.password:
        return ""
    return text


def _host(url):
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def _name(host):
    return host[4:] if host.startswith("www.") else host


def tiles(config, storage):
    """[(address, title)] for the tiles: bookmarks, most visited sites, or none."""
    mode = config.data.get("newtab_tiles")
    if mode not in ("bookmarks", "visited") or storage is None:
        return []
    hidden = config.data.get("newtab_tiles_hidden")
    hidden = {h for h in hidden if isinstance(h, str)} if isinstance(hidden, list) else set()
    found, seen = [], set()
    if mode == "bookmarks":
        rows = list(storage.bookmarks())
        first = config.data.get("newtab_tiles_first")
        first = [u for u in first if isinstance(u, str)] if isinstance(first, list) else []
        if first:
            # the sites added from the page itself come first, the newest before the others:
            # with many bookmarks a new tile would otherwise never be among those shown
            rank = {u: i for i, u in enumerate(first)}
            rows.sort(key=lambda row: rank.get(row[0], len(rank)))
        for url, title, _folder in rows:
            url = web_address(url)
            if url and url not in hidden and url not in seen:
                seen.add(url)
                title = (title or "").strip()
                found.append((url, _name(_host(url)) if not title or "://" in title else title))
            if len(found) >= TILES:
                break
    else:
        for url, _title in storage.most_visited(400):
            host = _host(web_address(url))
            if not host:
                continue
            site = "%s://%s/" % (urlsplit(url).scheme, host)
            if _name(host) in seen or site in hidden:
                continue
            seen.add(_name(host))
            found.append((site, _name(host)))
            if len(found) >= TILES:
                break
    return found


_MENU_ROW = {}                      # (font, style) -> the height of a menu's row


def menu_style():
    """The variables of the page's panels (newtab.html, --m-* and --sw-*): the toolbar's menus' own
    measures and colours, from the same functions and constants that draw them in Qt (uistyle.py,
    polish.py), so the two look the same (the owner's choice of the next version)."""
    from PyQt6.QtGui import QAction, QFontMetrics, QGuiApplication, QPalette
    from PyQt6.QtWidgets import QApplication, QMenu

    from . import polish, uistyle
    font = QApplication.font()
    fm = QFontMetrics(font)
    pal = QGuiApplication.palette()
    R = QPalette.ColorRole
    sw, sh = uistyle.menu_switch_size(fm)
    inset = 1.5 if sh >= 14 else 0.0                    # as paint_switch: the track inside its box
    h = sh - 1 - 2 * inset
    knob = max(2.0, h - (4 if h >= 12 else 3))
    radius = uistyle.switch_radius(h)
    key = (font.key(), QApplication.style().name() if QApplication.style() else "")
    row = _MENU_ROW.get(key)
    if row is None:
        m = QMenu()                                     # a menu of I.K.E.'s, measured: the style's row
        a = QAction("x", m)
        a.setCheckable(True)
        m.addAction(a)
        m.ensurePolished()
        m.adjustSize()
        row = max(m.actionGeometry(a).height(), fm.height() + 8)
        m.deleteLater()
        _MENU_ROW[key] = row                            # once per font and style (the review: not per tab)

    def c(role, alpha=None):
        col = pal.color(role)
        if alpha is not None:
            col.setAlphaF(alpha)
        return "rgba(%d,%d,%d,%.3f)" % (col.red(), col.green(), col.blue(), col.alphaF())
    sep = polish.separator(pal)
    px = font.pixelSize() if font.pixelSize() > 0 else round(font.pointSizeF() * 96 / 72)
    family = font.family().replace("\\", "").replace('"', "").replace("<", "")
    v = {"--m-font": '"%s"' % family, "--m-size": "%dpx" % px, "--m-row": "%dpx" % row,
         "--m-pad": "%dpx" % uistyle.MENU_PAD, "--m-gap": "%dpx" % uistyle.MENU_GAP,
         "--m-radius": "%.1fpx" % polish.RADIUS, "--m-sel-radius": "%.1fpx" % (polish.RADIUS - 1),
         "--m-sel-fill": c(R.Highlight, 0.22), "--m-sel-line": c(R.Highlight),
         "--m-sep": "rgba(%d,%d,%d,%.3f)" % (sep.red(), sep.green(), sep.blue(), sep.alphaF()),
         "--m-head-scale": str(uistyle.MENU_HEADER_SCALE), "--m-head-dim": str(uistyle.MENU_HEADER_DIM),
         "--m-bg": c(R.Window), "--m-fg": c(R.WindowText), "--m-mid": c(R.Mid),
         "--sw-w": "%dpx" % sw, "--sw-h": "%dpx" % sh, "--sw-r": "%.2fpx" % radius,
         "--sw-knob": "%.2fpx" % knob, "--sw-knob-r": "%.2fpx" % (radius * 0.7),
         "--sw-on": c(R.Highlight), "--sw-off": c(R.Mid), "--sw-knob-c": c(R.Base),
         "--sw-line-on": c(R.Mid), "--sw-line-off": c(R.WindowText, 0.45)}
    return ":root{%s}" % ";".join("%s:%s" % kv for kv in v.items())


_LIGHT = {}                         # PNG's hash -> a light drawing on nothing? (computed once)


def light_logo(png):
    """Is this site icon a light drawing on nothing, which would vanish on the tile's light plate (the
    owner's choice C: a dark plate for it)? The opaque pixels' mean lightness above 0.82."""
    if not png:
        return False
    import hashlib
    key = hashlib.sha1(png).digest()
    if key in _LIGHT:
        return _LIGHT[key]
    from PyQt6.QtGui import QImage
    img = QImage.fromData(png)
    found = False
    if not img.isNull():
        img = img.scaled(24, 24)
        n = lum = 0.0
        for y in range(img.height()):
            for x in range(img.width()):
                col = img.pixelColor(x, y)
                if col.alphaF() > 0.4:
                    n += 1
                    lum += col.lightnessF()
        # a light drawing on nothing: light, and with nothing around it (at least a third of the
        # icon empty). An icon on its own white square (a dark letter on white, the most common
        # kind) is light too, but full: on a dark plate it showed black corners (the owner)
        found = n > 0 and lum / n > 0.82 and n <= (img.width() * img.height()) * 2 / 3
    if len(_LIGHT) > 500:
        _LIGHT.clear()
    _LIGHT[key] = found
    return found


# a site with no icon of its own: its letter on a colour of its own (the same every time), Breeze's
LETTER_COLOURS = ("#3daee9", "#1abc9c", "#9b59b6", "#e67e22", "#da4453", "#27ae60", "#f67400", "#16a085", "#2980b9")


def letter_colour(host):
    import zlib
    return LETTER_COLOURS[zlib.crc32((host or "").encode("utf-8")) % len(LETTER_COLOURS)]


# 1.1.48 (the owner): a tile's close button as I.K.E.'s others (closebutton.CloseButtonStyle): its disc
# fills 18 units, the cross runs from 5 to 13 of them with round ends; the page colours it (--x...)
CLOSE_MARK = ('<svg viewBox="0 0 18 18" aria-hidden="true" focusable="false"><circle cx="9" cy="9" r="9"/>'
              '<path d="M5 5l8 8M13 5l-8 8"/></svg>')


def tiles_html(config, storage, icon_png=None, tile_icon=None):
    """The site tiles (1.1.34, the owner's choice A on a preview: each site's own large icon filling a
    square, as an app on a phone or in KDE's launcher). tile_icon(host) -> (png, kind) of the
    tile's icon kept for the site (favicons.Favicons.tile) or None; it is put in the page itself, so the
    tile is drawn whole at once and does not change while the page shows. A drawing on nothing sits on
    the page's glass; no icon: the site's letter on its own colour. icon_png(host): the small icon the
    tabs know, for a site whose tile icon is not there yet."""
    import base64
    mode = config.data.get("newtab_tiles")
    if mode not in ("bookmarks", "visited"):
        return ""
    out = ['<div class="tiles" data-el="tiles">']
    for url, title in tiles(config, storage):
        host = _host(url)
        letter = (_name(host)[:1] or "?").upper()
        got = tile_icon(host) if tile_icon else None
        small = b"" if got or not icon_png else icon_png(host)
        if got or small:
            png, kind = got if got else (small, 3)
            face = '<span class="ico sq%s"><img src="data:image/png;base64,%s" alt=""></span>' % (
                {1: "", 2: " tr dk", 3: " tr sm"}.get(kind, " tr"), base64.b64encode(png).decode("ascii"))
        else:
            face = '<span class="ico sq lt" style="--c:%s"><i>%s</i></span>' % (letter_colour(host), html.escape(letter))
        out.append(
            '<div class="tile"><a href="%s" title="%s">%s<span class="name">%s</span></a>'
            '<a class="hide" href="ike:tile?hide=%s" title="%s" aria-label="%s">%s</a></div>' % (
                html.escape(url, quote=True), html.escape(url, quote=True), face, html.escape(title[:60]),
                quote(url, safe=""), html.escape(T("Hide this tile"), quote=True),
                html.escape(T("Hide this tile"), quote=True), CLOSE_MARK))
    if mode == "bookmarks":
        out.append(
            # a real button opens the field (see the page's script): a hidden field cannot be
            # reached by clicking its label, which is why the first version did nothing
            '<form class="tile add" action="ike:tile" method="get"><button type="button" class="open" '
            'aria-expanded="false"><span class="ico">+</span><span class="name">%s</span></button>'
            '<input name="add" autocomplete="off" spellcheck="false" placeholder="%s" aria-label="%s"></form>' % (
                html.escape(T("Add")), html.escape(T("address of the site"), quote=True),
                html.escape(T("Address of the site to add"), quote=True)))
    out.append("</div>")
    return "".join(out)


def engines_html(config):
    """The engine picker of the search box (1.1.10): the default engine's own
    icon; a click lists the installed engines with theirs, and the one chosen
    (ike:engine) becomes the default. Until an engine's icon is known a
    magnifier shows."""
    from .config import RES_DIR
    try:
        lens = (RES_DIR / "icons" / "sets" / "lucide" / "edit-find.svg").read_text("utf-8").strip()
    except OSError:
        lens = ""

    def ico(e):
        return ('<span class="eng-ico">%s<img src="ike:favicon?h=%s" alt="" '
                'onerror="ikeIconLater(this)" onload="this.style.visibility=\'visible\'"></span>' % (
                    lens, quote(_host(e.get("url", "")), safe="")))
    engines = [e for e in config["search_engines"] if isinstance(e, dict) and e.get("name")]
    current = config.engine()
    label = html.escape(T("Default search engine"), quote=True)
    rows = []
    for e in engines:
        on = e["name"] == current.get("name")
        rows.append('<a role="menuitemradio" aria-checked="%s" href="ike:engine?name=%s">%s'
                    '<span class="eng-name">%s</span><span class="eng-tick">%s</span></a>' % (
                        "true" if on else "false", quote(e["name"], safe=""), ico(e),
                        html.escape(e["name"]), "\u2713" if on else ""))
    return ('<div class="eng"><button type="button" class="eng-btn" aria-haspopup="menu" aria-expanded="false" '
            'title="%s: %s" aria-label="%s">%s<span class="eng-arrow">\u25be</span></button>'
            '<div class="eng-menu" role="menu" aria-label="%s">%s</div></div>' % (
                label, html.escape(current.get("name", ""), quote=True), label, ico(current), label, "".join(rows)))


def hide_tile(config, url):
    hidden = config.data.get("newtab_tiles_hidden")
    hidden = [h for h in hidden if isinstance(h, str)] if isinstance(hidden, list) else []
    if url and url not in hidden:
        hidden.append(url[:2000])
    config.data["newtab_tiles_hidden"] = hidden[-HIDDEN_MAX:]


def put_first(config, url):
    """A site added with the "Add" tile: its tile is the first one, and is shown again if it was hidden."""
    first = config.data.get("newtab_tiles_first")
    first = [u for u in first if isinstance(u, str) and u != url] if isinstance(first, list) else []
    config.data["newtab_tiles_first"] = ([url] + first)[:TILES * 4]
    hidden = config.data.get("newtab_tiles_hidden")
    if isinstance(hidden, list) and url in hidden:
        config.data["newtab_tiles_hidden"] = [h for h in hidden if h != url]


# --- the page's own small panels (1.1.31) -------------------------------------
# The owner: "a small panel in I.K.E./KDE style, with its own settings, so that the new tab
# page is customised from the new tab page itself". A gear beside the corner (clock and
# weather) and one beside the counter open a small panel; each choice in it is a link of the
# page itself (ike:ntset, with the session's key, see shields.py) that changes one of the
# settings below to one of its values, nothing else, and shows the page again. The texts are
# the Settings window's own, so every language already has them.
def _panel_settings():
    from .config import WEATHER_CHOICES
    out = {"newtab_clock": ("1", "0"), "newtab_weather": ("1", "0"),
           "blocked_counter": ("month", "total"), "newtab_tiles": ("bookmarks", "visited", "none"),
           "newtab_tiles_hidden": ("clear",)}
    out.update(WEATHER_CHOICES)
    return out


PANEL_SETTINGS = _panel_settings()
PANELS = ("clock", "stats", "tiles")  # 1.1.34: the elements whose menus change these


def set_from_panel(config, name, value):
    """A choice made in one of the page's panels. Only the settings and values of
    PANEL_SETTINGS; returns True when a setting changed."""
    choices = PANEL_SETTINGS.get(name)
    if not choices or value not in choices:
        return False
    if name == "newtab_tiles_hidden":
        new = []
    elif choices == ("1", "0"):
        new = value == "1"
    else:
        new = value
    if config.data.get(name) == new:
        return False
    config.data[name] = new
    return True


# --- the page's own layout (1.1.34) ------------------------------------------------
# "Edit page", made after KDE Plasma's own edit mode (the owner: as when one edits KDE's desktop):
# each element of the page can be moved on a grid of 24 x 12 (it is kept inside the page), resized,
# shown without its own background or removed. An element moved sits with its left, middle or
# right side (top, middle or bottom) on a point of the grid, as the part of the page it is in, so a
# window of another size keeps it where it was; one never moved stays where the page always had it
# (the column in the middle, the corners), resized there too. Nothing set: the page exactly as before.
# 1.2.0 (the owner: "I cannot put them where I want"): GRID_STEPS points between two of the grid's, a
# point kept as a quarter of a step (the places kept by earlier versions, whole steps, mean the same).
ELEMENTS = ("robot", "greet", "logo", "name", "search", "tiles", "stats", "clock", "settings", "photo")
GRID = (24, 12)
GRID_STEPS = 4
SIZES = (0.6, 1.8)
HAS_BACKGROUND = ("greet", "clock", "stats")
LAYOUT_KEYS = {"at": "newtab_layout", "hidden": "newtab_hidden", "size": "newtab_size", "plain": "newtab_plain"}


# what "Edit page" shows, in the user's language (shields._newtab_layout_data); KDE Plasma's own words
EDIT_WORDS = {"enter": "Enter Edit Mode", "exit": "Exit Edit Mode", "add": "Add Elements…", "grid": "Grid",
              "photo": "Background photo", "reset": "Reset to default layout", "configure": "Configure…",
              "showbg": "Show Background", "hidebg": "Hide Background", "remove": "Remove", "home": "Back to its place",
              "elements": "Elements",
              "search": "Search…", "all": "All Elements"}
NAME_TEXT = "Internet Kontrol Experience"
EDIT_ELEMENTS = (("robot", "Robot", "I.K.E.'s robot, who says the greeting"),
                 ("greet", "Greeting", "A greeting and a message of the day"),
                 ("logo", "Logo", "I.K.E.'s logo and its light"),
                 ("name", "Name", NAME_TEXT),
                 ("search", "Search bar", "Search or enter an address"),
                 ("tiles", "Site tiles", "Your bookmarks or the sites you visit most"),
                 ("stats", "Blocked counter", "Blocked ads and the protection level"),
                 ("clock", "Clock and weather", "The time, the date and the weather"),
                 ("photo", "Background photo", "The button of the background photo"),
                 ("settings", "Settings", "The button of the settings"))
# the desktop theme's icons "Edit page" asks for (ike:icon), each with the names to look for in turn
EDIT_ICONS = {"group": ("view-group", "view-list-icons"), "grid": ("view-grid",),
              "wall": ("preferences-desktop-wallpaper", "games-config-background", "image-x-generic"),
              "undo": ("edit-undo",), "ok": ("dialog-ok", "dialog-ok-apply"), "configure": ("configure",),
              "showbg": ("show-background", "games-config-background"), "remove": ("edit-delete-remove", "edit-delete"),
              "close": ("window-close",), "filter": ("view-filter",), "find": ("edit-find", "system-search"),
              "robot": ("face-smile-big", "user-identity"),
              "greet": ("preferences-desktop-notification-bell", "preferences-desktop-notification", "user-identity"),
              "name": ("preferences-desktop-font", "preferences-desktop-font-installer", "font"),
              "search": ("preferences-desktop-search", "system-search", "edit-find"),
              "tiles": ("internet-web-browser", "applications-internet", "bookmarks"),
              "stats": ("preferences-security", "security-high", "security-medium"),
              "clock": ("preferences-system-time", "clock", "chronometer"),
              "photo": ("preferences-desktop-wallpaper", "image-x-generic"),
              "settings": ("preferences-system-windows-actions", "preferences-system", "configure")}
# 1.1.48: how long the logo's light and the robot move with the page in front before they rest (measured in
# 1.1.47: a new tab page left in front cost 40 % of a core while they ran, with no graphics card)
CALM_MS = 20000


def calm_ms(on):
    """The page's calm time as its data-calm reads it, in ms: "0" with calm off (they never rest); the
    tests may shorten it (IKE_TEST_CALM_MS)."""
    if not on:
        return "0"
    from .osinfo import test_switch
    ms = test_switch("IKE_TEST_CALM_MS")
    return ms if ms.isdigit() else str(CALM_MS)


def _isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def _on_grid(v, most):
    """A point's coordinate on the grid's nearest point (GRID_STEPS of them in a step), inside the page."""
    v = min(most, max(0, round(v * GRID_STEPS) / GRID_STEPS))
    return int(v) if v == int(v) else v


def layout_clean(data):
    """{"at": {el: [x, y]}, "hidden": [el], "size": {el: f}, "plain": [el]} with only the page's own
    elements and sane values (a point of the grid, a size within SIZES); anything else is dropped."""
    data = data if isinstance(data, dict) else {}
    at, size = {}, {}
    raw = data.get("at")
    for el, p in (raw.items() if isinstance(raw, dict) else ()):
        if el in ELEMENTS and isinstance(p, (list, tuple)) and len(p) == 2 and all(_isnum(n) for n in p):
            at[el] = [_on_grid(p[0], GRID[0]), _on_grid(p[1], GRID[1])]
    raw = data.get("size")
    for el, f in (raw.items() if isinstance(raw, dict) else ()):
        if el in ELEMENTS and _isnum(f):
            f = round(min(SIZES[1], max(SIZES[0], float(f))), 2)
            if f != 1:
                size[el] = f

    def names(v, only=ELEMENTS):
        return [el for el in only if isinstance(v, list) and el in v]
    return {"at": at, "hidden": names(data.get("hidden")), "size": size,
            "plain": names(data.get("plain"), HAS_BACKGROUND)}


def layout(config):
    """The layout kept in the settings, cleaned (layout_clean)."""
    return layout_clean({k: config.data.get(v) for k, v in LAYOUT_KEYS.items()})


def set_layout(config, text):
    """A layout sent by the page in "Edit page" (JSON text, at most 4 KB): cleaned and kept.
    -> True when the settings changed."""
    import json
    if not isinstance(text, str) or len(text) > 4096:
        return False
    try:
        data = json.loads(text)
    except ValueError:
        return False
    new = layout_clean(data)
    changed = False
    for k, key in LAYOUT_KEYS.items():
        if config.data.get(key) != new[k]:
            config.data[key] = new[k]
            changed = True
    return changed


def hide_element(config, el):
    """An element removed from its own menu ("Remove"). -> True when it was shown."""
    now = layout(config)
    if el not in ELEMENTS or el in now["hidden"]:
        return False
    config.data["newtab_hidden"] = [e for e in ELEMENTS if e in now["hidden"] or e == el]
    return True


# --- ike:kontrol (1.1.31) -------------------------------------------------------
# What I.K.E. blocked, counted on this computer only: the month, the month before and the total (kept in
# the settings), and this session's counts by kind and by site (kept in memory, Shields.stats). The sites
# of private windows are never listed (Shields.private_hosts): they only add to the totals.
KONTROL_SITES = 10


def _trace(n, top):
    width = max(1.5, n * 100.0 / top) if top and n else 0
    return '<span class="trace">%s</span>' % ('<i style="width:%.1f%%"></i>' % width if width else "")


def kontrol_parts(config, stats, private_hosts, now=None):
    """{"readouts", "kinds", "sites"}: the HTML of the page's three parts."""
    m = roll(config, now)
    cells = [(_number(m["count"]), T("blocked in %s") % month_name(m["key"]))]
    if m["prev_key"]:
        cells.append((_number(m["prev"]), month_name(m["prev_key"])))
    cells.append((_number(config["blocked_total"]), T("Since I.K.E. was installed")))
    readouts = "".join('<div class="ro cut"><b>%s</b><span>%s</span></div>' % (v, html.escape(label))
                       for v, label in cells)
    sums = dict.fromkeys(("ads", "scripts", "cookies", "https", "params"), 0)
    sites = []
    for host, st in stats.items():
        if not isinstance(st, dict):
            continue
        for k in sums:
            sums[k] += int(st.get(k, 0) or 0)
        n = int(st.get("ads", 0) or 0) + int(st.get("scripts", 0) or 0)
        if n and host and host not in private_hosts:
            sites.append((n, host))
    kinds = ((T("Ads and trackers"), sums["ads"]), (T("Scripts blocked"), sums["scripts"]),
             (T("Cross-site cookies refused"), sums["cookies"]), (T("Upgrades to HTTPS"), sums["https"]),
             (T("Tracking parameters removed"), sums["params"]))
    top = max(n for _l, n in kinds)
    empty = '<div class="empty">%s</div>' % html.escape(T("Nothing blocked yet in this session."))
    kinds_html = "".join('<div class="row"><span>%s</span>%s<b>%s</b></div>' % (
        html.escape(label), _trace(n, top), _number(n)) for label, n in kinds) if top else empty
    sites.sort(key=lambda x: (-x[0], x[1]))
    sites = sites[:KONTROL_SITES]
    top = sites[0][0] if sites else 0
    sites_html = "".join('<div class="row"><span class="site" title="%s">%s</span>%s<b>%s</b></div>' % (
        html.escape(_name(h), quote=True), html.escape(_name(h)), _trace(n, top), _number(n))
        for n, h in sites) if sites else empty
    return {"readouts": readouts, "kinds": kinds_html, "sites": sites_html}
