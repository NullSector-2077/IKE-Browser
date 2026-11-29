"""The Reader mode button's own menu (the owner): reader mode on or off for the page in front,
and its look, every choice a switch as in the new tab page's menus (newtabmenu._switches):
the colours (automatic, light, sepia, dark), the column (narrow, medium, wide), the type
(serif, sans-serif) and the text's size. The choices are the reader's own settings
(reader_theme, reader_width, reader_font, reader_size, the same reader.js keeps); on a page
being read they change at once (reader.js, window.__ikeReaderSet in I.K.E.'s own world)."""

import json

from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMenu

from . import polish
from .i18n import T
from .newtabmenu import _switches

THEMES = (("auto", "Automatic"), ("light", "Light"), ("sepia", "Sepia"), ("dark", "Dark"))
WIDTHS = (("narrow", "Narrow column"), ("medium", "Medium column"), ("wide", "Wide column"))
FONTS = (("serif", "Serif font"), ("sans", "Sans-serif font"))
SIZE_MIN, SIZE_MAX, SIZE_STEP = 14, 28, 1


def _readable(view):
    return view is not None and view.url().scheme() in ("http", "https", "file")


def _set(win, key, value):
    """A reader setting chosen in the menu: saved, and the page being read follows at once."""
    cfg = win.app.config
    if cfg[key] == value:
        return
    cfg[key] = value
    cfg.save()
    v = win.current_view()
    if v is not None and getattr(v, "reader", False):
        name = key.split("_", 1)[1]
        try:
            v.page().runJavaScript("window.__ikeReaderSet && window.__ikeReaderSet(%s)" % json.dumps({name: value}), 1)
        except RuntimeError:
            pass


def build(win):
    cfg = win.app.config
    v = win.current_view()
    m = polish.round_menu(QMenu(win))
    m.setObjectName("ike_reader_menu")
    m.addSection(T("Reader mode"))
    on = QAction(T("Show only the text of the article"), m)
    on.setCheckable(True)
    on.setChecked(bool(v is not None and getattr(v, "reader", False)))
    on.setEnabled(_readable(v))
    on.triggered.connect(lambda _c=False: win.toggle_reader())
    m.addAction(on)
    m.addSeparator()
    _switches(m, [(k, T(t)) for k, t in THEMES], cfg["reader_theme"], lambda k: _set(win, "reader_theme", k))
    m.addSeparator()
    _switches(m, [(k, T(t)) for k, t in WIDTHS], cfg["reader_width"], lambda k: _set(win, "reader_width", k))
    m.addSeparator()
    _switches(m, [(k, T(t)) for k, t in FONTS], cfg["reader_font"], lambda k: _set(win, "reader_font", k))
    m.addSection("%s: %d px" % (T("Text"), int(cfg["reader_size"])))
    size = int(cfg["reader_size"])
    smaller = m.addAction(T("Zoom out"))
    smaller.setEnabled(size > SIZE_MIN)
    smaller.triggered.connect(lambda _c=False: _set(win, "reader_size", max(SIZE_MIN, size - SIZE_STEP)))
    larger = m.addAction(T("Zoom in"))
    larger.setEnabled(size < SIZE_MAX)
    larger.triggered.connect(lambda _c=False: _set(win, "reader_size", min(SIZE_MAX, size + SIZE_STEP)))
    return m


def show(win):
    """The menu under the Reader mode button (or under the button that holds it when it did not fit)."""
    m = build(win)
    old = getattr(win, "_reader_menu", None)
    if old is not None:
        try:
            old.close()
            old.deleteLater()
        except RuntimeError:
            pass
    win._reader_menu = m
    b = win.nav.widgetForAction(win.act_tb_reader)
    if b is None or not b.isVisible():
        b = win.more_btn if win.more_btn.isVisible() else win.menu_btn
    m.popup(b.mapToGlobal(QPoint(0, b.height())))
    return m
