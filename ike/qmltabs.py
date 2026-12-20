"""Cyber QML's tabs: the window's tabs drawn by Qt Quick (the experimental interface, Settings,
Appearance, "Interface"; docs/cyber-qml/ARCHITECTURE.md).

A view, never a second tab logic. windowtabs.py keeps the window's tab list in its two classic bars;
in Cyber QML they stay hidden and keep that list (the tab bar its order, the vertical list its rows),
and the strip shows the list's model (win.vtabs) across the window or down its side. Every action
goes back to the window's own methods: choosing, closing, muting, the tab menu, moving, tearing off,
taking a tab from another window, the preview. The QML side gets only the narrow bridge below
(StripBridge): no page, no profile and no network reach it, and nothing of it is reachable from web
content (it lives in the browser's own process, in widgets of the window's bars).

This module needs no Qt Quick: what does (the engine, the pictures, the widget) is quickstrip.py,
imported only when Cyber QML runs, so a system without a working Qt Quick still starts, with the
classic tabs (available(), install()).
"""

import html
import sys
from pathlib import Path

from PyQt6.QtCore import QIdentityProxyModel, QObject, QPoint, Qt, QTimer, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QFontInfo, QIcon, QPalette
from PyQt6.QtWidgets import QToolTip

QML_DIR = Path(__file__).resolve().parent / "qml"
# QQuickWidget.setInitialProperties (6.9); Qt Quick Shapes' curve renderer needs 6.6
QT_LEAST = (6, 9)


def available():
    """Qt Quick can draw the strip here: a Qt new enough, its modules (quickstrip.py imports them)
    and the strip's QML files. Any failure to import them is an answer, never an error at start."""
    from PyQt6.QtCore import QLibraryInfo
    if tuple(QLibraryInfo.version().segments()[:2]) < QT_LEAST:
        return False
    try:
        from . import quickstrip  # noqa: F401
    except Exception:  # noqa: BLE001  (a partial Qt or PyQt6 upgrade: any error means "not here")
        return False
    return (QML_DIR / "TabStrip.qml").is_file()


class TabRows(QIdentityProxyModel):
    """The window's tab list (win.vtabs's model) with what the strip shows of each row."""

    ROLES = ("title", "tip", "audio", "picture", "sleeping", "current", "folded")
    changed = pyqtSignal()                 # the current row or the folded rows changed

    def __init__(self, win, parent):
        super().__init__(parent)
        from .tabs import AUDIO_ROLE
        self.win = win
        self.audio_role = AUDIO_ROLE
        base = Qt.ItemDataRole.UserRole + 100
        self.role_of = {name: base + i for i, name in enumerate(self.ROLES)}
        self.setSourceModel(win.vtabs.model())
        # bound methods: Qt drops the connections with this model when it goes
        self.sourceModel().dataChanged.connect(self._source_changed)
        # the current row is set with the list's own signals blocked; its selection model still says it
        win.vtabs.selectionModel().currentChanged.connect(self.refresh)
        for signal in (self.rowsInserted, self.rowsRemoved, self.rowsMoved, self.modelReset):
            signal.connect(lambda *_a: self.changed.emit())

    def _source_changed(self, first, last, _roles):
        # a row's text or icon changed: every role of the strip follows (they are worked out of them)
        self.dataChanged.emit(self.mapFromSource(first), self.mapFromSource(last), [])

    def roleNames(self):
        names = dict(super().roleNames())
        names.update({v: k.encode() for k, v in self.role_of.items()})
        return names

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        name = next((k for k, v in self.role_of.items() if v == role), None)
        if name is None or not index.isValid():
            return super().data(index, role)
        row = index.row()
        text = super().data(index, Qt.ItemDataRole.DisplayRole) or ""
        view = self.win.views[row] if row < len(self.win.views) else None
        # asleep, or not loaded yet: the tab's own state (windowtabs._tab_changed marks its text so)
        asleep = bool(view is not None and (view.sleeping or view.pending_url))
        if name == "title":
            return text[2:] if asleep and text.startswith("💤 ") else text
        if name == "sleeping":
            return asleep
        if name == "tip":
            return super().data(index, Qt.ItemDataRole.ToolTipRole) or text
        if name == "audio":
            return super().data(index, self.audio_role) or ""
        if name == "picture":
            # the tab's own view names it, not its row: a row number changes when a tab before it goes
            ic = super().data(index, Qt.ItemDataRole.DecorationRole)
            key = ic.cacheKey() if isinstance(ic, QIcon) else 0
            return "image://ike-tab/%d/%d/%d" % (id(self.win), id(view), key)
        if name == "current":
            return row == self.win.vtabs.currentRow()
        return self.folded(row)

    @pyqtSlot(int, result=bool)
    def folded(self, row):
        """A collapsed group's tab after its first: hidden in the list, narrowed to nothing in the strip."""
        return self.win.vtabs.isRowHidden(row)

    @pyqtProperty(int, notify=changed)
    def currentRow(self):
        return self.win.vtabs.currentRow()

    @pyqtProperty(int, notify=changed)
    def shown(self):
        """How many tabs are drawn (the folded ones are not)."""
        return sum(not self.folded(r) for r in range(self.rowCount()))

    def refresh(self, *_args):
        """The current tab or the folded groups changed (nothing in the rows' own data says it)."""
        n = self.rowCount()
        if n:
            self.dataChanged.emit(self.index(0, 0), self.index(n - 1, 0),
                                  [self.role_of["current"], self.role_of["folded"]])
        self.changed.emit()


def _value(name, kind, signal):
    """A property of Look the QML side reads (and is told of when it changes)."""
    return pyqtProperty(kind, fget=lambda self: self._values[name], notify=signal)


class Look(QObject):
    """The colours and choices the strip is drawn with: the window's own palette (its theme or the
    desktop's) and font, the chosen shape, and whether things may move (effects.on, reduced motion)."""

    changed = pyqtSignal()
    ground = _value("ground", QColor, changed)
    text = _value("text", QColor, changed)
    accent = _value("accent", QColor, changed)
    dim = _value("dim", QColor, changed)
    line = _value("line", QColor, changed)
    raised = _value("raised", QColor, changed)
    hover = _value("hover", QColor, changed)
    danger = _value("danger", QColor, changed)
    dark = _value("dark", bool, changed)
    iconsOnly = _value("iconsOnly", bool, changed)
    motion = _value("motion", bool, changed)
    foldMs = _value("foldMs", int, changed)
    fontPx = _value("fontPx", int, changed)
    shape = _value("shape", str, changed)
    serial = _value("serial", int, changed)

    def __init__(self, strip):
        super().__init__(strip)
        self.strip = strip
        self._values = {}
        self.update()

    def update(self):
        from . import effects, icons, polish
        from .themes import mix
        cfg = self.strip.win.app.config
        pal = self.strip.palette()        # its row's or its side panel's (themes.style_window)
        bg, text = pal.color(QPalette.ColorRole.Window), pal.color(QPalette.ColorRole.WindowText)
        dark = bg.lightnessF() < 0.5
        lines = icons.lines_colour()
        self._values = {
            "ground": bg, "text": text, "accent": pal.color(QPalette.ColorRole.Highlight),
            "dim": mix(text, bg, 0.42),
            # the dividers: the theme's colour of lines when it gives one (Cyber graphite's azure)
            "line": mix(lines, bg, 0.55) if lines else mix(text, bg, 0.82 if dark else 0.78),
            "raised": mix(bg, text, 0.10 if dark else 0.06), "hover": mix(bg, text, 0.06 if dark else 0.04),
            "danger": QColor("#ff4d5e" if dark else "#d92d3f"), "dark": dark,
            "shape": cfg["qml_tab_shape"], "iconsOnly": bool(cfg["vtabs_icons_only"]),
            "motion": polish.moving(cfg, "tab_hover"),
            # a group folds as the classic bars' does (polish.FoldStrip): same switch, same time
            "foldMs": effects.duration(polish.FOLD_MS) if polish.moving(cfg, "group_fold") else 0,
            "fontPx": QFontInfo(self.strip.font()).pixelSize(),      # the user's font size (themes.font)
            "serial": self._values.get("serial", 0) + 1,
        }
        self.changed.emit()

    def strip_height(self):
        """The strip's height across: its tabs' row at the interface's font size."""
        return max(36, self._values["fontPx"] + 23)


class StripBridge(QObject):
    """What the QML strip may ask of the window, and nothing else: each slot checks its row and calls
    the window's existing method for it."""

    WORDS = ("Tabs", "New tab", "Close tab", "Mute tab", "Unmute tab", "Back", "Forward")

    def __init__(self, win, widget):
        super().__init__(widget)
        from .i18n import T
        self.win = win
        self.widget = widget
        self._words = {w: T(w) for w in self.WORDS}

    @pyqtProperty("QVariantMap", constant=True)
    def words(self):
        """The strip's few texts in the interface's language (I.K.E.'s own packs, not Qt's)."""
        return self._words

    def _view(self, row):
        views = self.win.views
        return views[row] if isinstance(row, int) and 0 <= row < len(views) else None

    def _global(self, x, y):
        return self.widget.mapToGlobal(QPoint(round(x), round(y)))

    @pyqtSlot(int)
    def choose(self, row):
        view = self._view(row)
        if view is not None:
            self.win.set_current(view)

    @pyqtSlot(int)
    def close(self, row):
        view = self._view(row)
        if view is not None:
            self.win.close_tab(view)

    @pyqtSlot(int)
    def mute(self, row):
        view = self._view(row)
        if view is not None:
            self.win.toggle_mute(view)

    @pyqtSlot()
    def newTab(self):
        self.win.add_tab()

    @pyqtSlot(int)
    def step(self, direction):
        """The next tab shown that way (the wheel, the arrow keys), stopping at the ends as the
        classic bar does."""
        rows = self.win.vtabs
        row = rows.currentRow() + (1 if direction > 0 else -1)
        while 0 <= row < rows.count() and rows.isRowHidden(row):
            row += 1 if direction > 0 else -1
        self.choose(row)

    @pyqtSlot(int, float, float)
    def menu(self, row, x, y):
        # after the QML handler has returned: the menu's own loop may close the very tab it was asked on
        if self._view(row) is not None:
            at = self._global(x, y)
            QTimer.singleShot(0, lambda: self.win._tab_menu(row, at))

    @pyqtSlot(int, int)
    def move(self, row, to):
        if self._view(row) is not None and self._view(to) is not None and row != to:
            self.win.tabbar.moveTab(row, to)        # windowtabs._tabbar_moved: the one reorder

    @pyqtSlot(int)
    def tearOff(self, row):
        from . import polish
        # after the mouse's press has been let go in QML: the drag runs its own loop
        if self._view(row) is not None and polish.part("tab_tear_off"):
            QTimer.singleShot(0, lambda: self.win._tear_off(row))

    @pyqtSlot(str)
    def take(self, key):
        if len(key) < 64:
            self.win._take_tab(key)

    @pyqtSlot()
    def moveWindow(self):
        """A press on the strip's empty room, in a window without its desktop's frame: the window
        follows the mouse, as from the classic bars' empty room (features._drag_filter)."""
        handle = self.win.windowHandle()
        if getattr(self.win, "_frameless", False) and handle is not None:
            handle.startSystemMove()

    @pyqtSlot(int, float, float)
    def hover(self, row, x, y):
        """The mouse rests on a tab: its preview card, or its tooltip when it has no picture."""
        at = self._global(x, y)
        if self.win._preview_at(row, at, again=False) or self._view(row) is None:
            return
        card = getattr(self.win, "_preview", None)
        if card is None or not card.isVisible():
            # a page's title, as written: never read as markup (QToolTip would guess)
            tip = html.escape(self.win.tabbar.tabToolTip(row)).replace("\n", "<br>")
            QToolTip.showText(at, "<p style='white-space:pre-wrap'>%s</p>" % tip, self.widget)

    @pyqtSlot()
    def leave(self):
        self.win._preview_at(-1, None)
        QToolTip.hideText()

    @pyqtSlot()
    def entered(self):
        if len(self.win.views) > 1:
            self.win._picture_soon()


def install(win):
    """The window's tabs drawn by the strip; the classic bars stay hidden, keeping the list. None (and
    the classic bars as before) when Qt Quick cannot draw it here: said once on the standard error,
    and nothing of the strip left in the window."""
    strip = None
    try:
        from .quickstrip import TabStrip
        strip = TabStrip(win)
        strip.load()
        why = strip.failed()
    except Exception as e:  # noqa: BLE001  (any failure of Qt Quick leaves the classic tabs)
        why = "%s: %s" % (type(e).__name__, e)
    if why:
        sys.stderr.write("I.K.E.: Cyber QML's tabs could not be made here, the classic ones are used: %s\n" % why)
        if strip is not None:
            strip.hide()
            strip.deleteLater()
        return None
    for part in (win.tabbar, win.vtabs, win.vplus, win.htab_plus):
        part.hide()
    return strip
