"""Cyber QML's tabs: the window's tabs drawn by Qt Quick (the experimental interface, Settings,
Appearance, "Interface"; docs/cyber-qml/ARCHITECTURE.md).

A view, never a second tab logic. windowtabs.py keeps the window's tab list in its two classic bars;
in Cyber QML they stay hidden and keep that list (the tab bar its order, the vertical list its rows),
and this strip shows the list's model (win.vtabs) across the window or down its side. Every action
goes back to the window's own methods: choosing, closing, muting, the tab menu, moving, tearing off,
taking a tab from another window, the preview. The QML side gets only the narrow bridge below
(StripBridge): no page, no profile and no network reach it, and nothing of it is reachable from web
content (it lives in the browser's own process, in widgets of the window's bars).

One QML engine for the whole application (engine()), made at the first window that asks: the types
are read once. Nothing moves at rest: the strip draws only when its model or the mouse changes it.
"""

from pathlib import Path

from PyQt6.QtCore import (
    Q_ARG,
    Q_RETURN_ARG,
    QEvent,
    QIdentityProxyModel,
    QMetaObject,
    QObject,
    QPoint,
    QRect,
    QSize,
    Qt,
    QTimer,
    QUrl,
    pyqtProperty,
    pyqtSignal,
    pyqtSlot,
)
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QPalette, QPixmap
from PyQt6.QtWidgets import QToolTip

QML_DIR = Path(__file__).resolve().parent / "qml"
SHAPES = ("facet", "line", "chip")      # the tabs' geometries (config "cyber_tab_shape")

_engine = None
_windows = {}                            # the windows a strip shows, by the key in its pictures' addresses


def available():
    """Qt Quick can be loaded here: its Python modules and the QML files of the strip."""
    try:
        from PyQt6 import QtQml, QtQuick, QtQuickWidgets  # noqa: F401
    except ImportError:
        return False
    return (QML_DIR / "TabStrip.qml").is_file()


def engine():
    """The application's one QML engine, with the providers of the tabs' and the icons' pictures."""
    global _engine
    if _engine is None:
        from PyQt6.QtQml import QQmlEngine
        _engine = QQmlEngine(QGuiApplication.instance())
        _engine.addImportPath(str(QML_DIR))
        _engine.addImageProvider("ike-tab", _TabPictures())
        _engine.addImageProvider("ike-icon", _IconPictures())
    return _engine


def _provider_base():
    from PyQt6.QtQuick import QQuickImageProvider
    return QQuickImageProvider


class _TabPictures(_provider_base()):
    """image://ike-tab/<window>/<row>/<icon key>: the icon a tab's row holds (its site's, the loading
    mark, the group's and container's colours: windowtabs.py makes it, as for the classic bars)."""

    def __init__(self):
        from PyQt6.QtQml import QQmlImageProviderBase
        super().__init__(QQmlImageProviderBase.ImageType.Pixmap)

    def requestPixmap(self, ident, requested):
        size = requested if requested.isValid() and requested.width() > 0 else QSize(32, 32)
        try:
            win_key, row = (int(x) for x in ident.split("/")[:2])
            item = _windows[win_key].vtabs.item(row)
            ic = item.icon() if item is not None else QIcon()
        except (KeyError, ValueError, AttributeError):
            ic = QIcon()
        pm = ic.pixmap(size) if not ic.isNull() else QPixmap(size)
        if ic.isNull():
            pm.fill(Qt.GlobalColor.transparent)
        return pm, pm.size()


class _IconPictures(_provider_base()):
    """image://ike-icon/<serial>/<name>[/disabled]: an icon of the chosen set or theme
    (icons.themed), in the interface's colours; the serial changes with them."""

    def __init__(self):
        from PyQt6.QtQml import QQmlImageProviderBase
        super().__init__(QQmlImageProviderBase.ImageType.Pixmap)

    def requestPixmap(self, ident, requested):
        from .windowparts import plain_icon
        parts = ident.split("/")
        name = parts[1] if len(parts) > 1 else ""
        size = requested if requested.isValid() and requested.width() > 0 else QSize(32, 32)
        mode = QIcon.Mode.Disabled if parts[-1] == "disabled" else QIcon.Mode.Normal
        pm = plain_icon(name).pixmap(size, mode)
        if pm.isNull():
            pm = QPixmap(size)
            pm.fill(Qt.GlobalColor.transparent)
        return pm, pm.size()


class TabRows(QIdentityProxyModel):
    """The window's tab list (win.vtabs's model) with what the strip shows of each row."""

    ROLES = ("title", "tip", "audio", "picture", "sleeping", "current", "folded")

    def __init__(self, win):
        super().__init__(win)
        from .tabs import AUDIO_ROLE
        self.win = win
        self.audio_role = AUDIO_ROLE
        base = Qt.ItemDataRole.UserRole + 100
        self.role_of = {name: base + i for i, name in enumerate(self.ROLES)}
        self.setSourceModel(win.vtabs.model())
        # a row's text or icon changed: every role of the strip follows (they are worked out of them)
        self.sourceModel().dataChanged.connect(lambda a, b, _r: self.dataChanged.emit(
            self.mapFromSource(a), self.mapFromSource(b), []))
        # the current row is set with the list's own signals blocked; its selection model still says it
        win.vtabs.selectionModel().currentChanged.connect(lambda *_a: self.refresh())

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
        if name == "title":
            return text[2:] if text.startswith("💤 ") else text
        if name == "sleeping":
            return text.startswith("💤 ")
        if name == "tip":
            return super().data(index, Qt.ItemDataRole.ToolTipRole) or text
        if name == "audio":
            return super().data(index, self.audio_role) or ""
        if name == "picture":
            ic = super().data(index, Qt.ItemDataRole.DecorationRole)
            key = ic.cacheKey() if isinstance(ic, QIcon) else 0
            return "image://ike-tab/%d/%d/%d" % (id(self.win), row, key)
        if name == "current":
            return row == self.win.vtabs.currentRow()
        return self.win.vtabs.isRowHidden(row)      # folded: a collapsed group's tab after its first

    def refresh(self):
        """The current tab or the folded groups changed (nothing in the rows' own data says it)."""
        n = self.rowCount()
        if n:
            self.dataChanged.emit(self.index(0, 0), self.index(n - 1, 0),
                                  [self.role_of["current"], self.role_of["folded"]])


def _value(name, kind, signal):
    """A property of Look the QML side reads (and is told of when it changes)."""
    return pyqtProperty(kind, fget=lambda self: self._values[name], notify=signal)


class Look(QObject):
    """The colours and choices the strip is drawn with: the window's own palette (its theme or the
    desktop's), the chosen shape, and whether things may move (effects.on, reduced motion)."""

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
    shape = _value("shape", str, changed)
    serial = _value("serial", int, changed)

    def __init__(self, strip):
        super().__init__(strip)
        self.strip = strip
        self._values = {}
        self.update()

    def update(self):
        from . import effects, icons, polish
        from .themes import _mix
        cfg = self.strip.win.app.config
        pal = self.strip.palette()        # its row's or its side panel's (themes.style_window)
        bg, text = pal.color(QPalette.ColorRole.Window), pal.color(QPalette.ColorRole.WindowText)
        accent = pal.color(QPalette.ColorRole.Highlight)
        dark = bg.lightnessF() < 0.5
        shape = cfg["cyber_tab_shape"] if cfg["cyber_tab_shape"] in SHAPES else SHAPES[0]
        self._values = {
            "ground": bg, "text": text, "accent": accent,
            # the dividers: the theme's colour of lines when it gives one (Cyber graphite's azure)
            "dim": _mix(text, bg, 0.42),
            "line": _mix(icons.lines_colour() or text, bg, 0.55 if icons.lines_colour() else 0.82 if dark else 0.78),
            "raised": _mix(bg, text, 0.10 if dark else 0.06), "hover": _mix(bg, text, 0.06 if dark else 0.04),
            "danger": QColor("#ff4d5e" if dark else "#d92d3f"), "dark": dark,
            "shape": shape, "iconsOnly": bool(cfg["vtabs_icons_only"]),
            "motion": polish.moving(cfg, "tab_hover"),
            # a group folds as the classic bars' does (polish.FoldStrip): same switch, same time
            "foldMs": effects.duration(polish.FOLD_MS) if polish.moving(cfg, "group_fold") else 0, "serial": self._values.get("serial", 0) + 1,
        }
        self.changed.emit()


class StripBridge(QObject):
    """What the QML strip may ask of the window, and nothing else: each slot checks its row and calls
    the window's existing method for it."""

    WORDS = ("Tabs", "New tab", "Close tab", "Mute tab", "Unmute tab")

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
    def cycle(self, step):
        self.win._cycle(1 if step > 0 else -1)

    @pyqtSlot(int, float, float)
    def menu(self, row, x, y):
        if self._view(row) is not None:
            self.win._tab_menu(row, self._global(x, y))

    @pyqtSlot(int, int)
    def move(self, row, to):
        if self._view(row) is not None and self._view(to) is not None and row != to:
            self.win.tabbar.moveTab(row, to)        # windowtabs._tabbar_moved: the one reorder

    @pyqtSlot(int)
    def tearOff(self, row):
        # after the mouse's press has been let go in QML: the drag runs its own loop
        if self._view(row) is not None:
            QTimer.singleShot(0, lambda: self.win._tear_off(row))

    @pyqtSlot(str)
    def take(self, key):
        if len(key) < 64:
            self.win._take_tab(key)

    @pyqtSlot(int, float, float)
    def hover(self, row, x, y):
        """The mouse rests on a tab: its preview card, or its tooltip when it has no picture."""
        at = self._global(x, y)
        if self.win._preview_at(row, at, again=False) or self._view(row) is None:
            return
        card = getattr(self.win, "_preview", None)
        if card is None or not card.isVisible():
            QToolTip.showText(at, self.win.tabbar.tabToolTip(row), self.widget)

    @pyqtSlot()
    def leave(self):
        self.win._preview_at(-1, None)
        QToolTip.hideText()

    @pyqtSlot()
    def entered(self):
        if len(self.win.views) > 1:
            self.win._picture_soon()


def _quick_widget_class():
    from PyQt6.QtQuickWidgets import QQuickWidget
    return QQuickWidget


class TabStrip(_quick_widget_class()):
    """The strip in the window: across it in the tabs' row, or down its side panel."""

    def __init__(self, win):
        super().__init__(engine(), win)
        self.win = win
        _windows[id(win)] = win
        self.rows = TabRows(win)
        self.look = Look(self)
        self.bridge = StripBridge(win, self)
        self.vertical = self.placed = False
        self.setResizeMode(self.ResizeMode.SizeRootObjectToView)
        # the row's ground and pictures (themeart.py) show through the strip
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysStackOnTop, True)
        self.setClearColor(Qt.GlobalColor.transparent)
        self.setInitialProperties({"rows": self.rows, "look": self.look, "strip": self.bridge, "vertical": False})
        self.setSource(QUrl.fromLocalFile(str(QML_DIR / "TabStrip.qml")))
        self.destroyed.connect(lambda *_a, k=id(win): _windows.pop(k, None))

    def failed(self):
        """Why the strip could not be made ("" when it works)."""
        if self.status() == self.Status.Error or self.rootObject() is None:
            return "; ".join(e.toString() for e in self.errors()) or "no root object"
        return ""

    def place(self, vertical):
        """Across the window (its tabs' row) or down its side panel, where the classic bar was."""
        if vertical == self.vertical and self.placed:
            return
        self.vertical, self.placed = vertical, True
        win = self.win
        if vertical:
            win.vtab_panel.layout().addWidget(self, 1)
            self.setMinimumHeight(0)
            self.setMaximumHeight(16777215)
        else:
            win.htab_row.layout().insertWidget(win.htab_row.layout().indexOf(win.tabbar), self, 1)
            self.setFixedHeight(STRIP_HEIGHT)
        self.rootObject().setProperty("vertical", vertical)
        self.restyle()
        self.show()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self.restyle()

    def refresh(self):
        self.rows.refresh()

    def restyle(self):
        self.look.update()

    def tab_rect(self, row):
        """Where tab row is drawn, in the strip's pixels (an empty QRect when it is not shown)."""
        area = QMetaObject.invokeMethod(self.rootObject(), "tabRect", Qt.ConnectionType.DirectConnection,
                                        Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", row))
        return area.toAlignedRect() if area is not None else QRect()


STRIP_HEIGHT = 36


def install(win):
    """The window's tabs drawn by the strip; the classic bars stay hidden, keeping the list. None (and
    the classic bars as before) when Qt Quick cannot draw it here: said once on the standard error."""
    import sys
    try:
        strip = TabStrip(win)
        why = strip.failed()
    except Exception as e:  # noqa: BLE001  (any failure of Qt Quick leaves the classic tabs)
        strip, why = None, "%s: %s" % (type(e).__name__, e)
    if why:
        sys.stderr.write("I.K.E.: Cyber QML's tabs could not be made here, the classic ones are used: %s\n" % why)
        if strip is not None:
            strip.deleteLater()
        return None
    for part in (win.tabbar, win.vtabs, win.vplus, win.htab_plus):
        part.hide()
    return strip
