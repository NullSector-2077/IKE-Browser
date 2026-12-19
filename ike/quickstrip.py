"""The part of Cyber QML's tabs that needs Qt Quick (qmltabs.py has the rest): the application's one QML
engine, the pictures it shows, and the strip widget in the window.

Imported only when Cyber QML runs and qmltabs.available() said yes; any failure here leaves the classic
tabs. The engine reaches nothing but local files and its own pictures (_LocalOnly): a text shown as rich
text by mistake, or anything else, cannot make it fetch from the network, outside the protections.
"""

from PyQt6.QtCore import Q_ARG, Q_RETURN_ARG, QEvent, QMetaObject, QRect, QSize, Qt, QUrl
from PyQt6.QtGui import QGuiApplication, QIcon, QPixmap
from PyQt6.QtQml import QQmlAbstractUrlInterceptor, QQmlEngine, QQmlImageProviderBase
from PyQt6.QtQuick import QQuickImageProvider
from PyQt6.QtQuickWidgets import QQuickWidget

from .qmltabs import QML_DIR, Look, StripBridge, TabRows

_engine = None
_windows = {}                            # the windows a strip shows, by the key in its pictures' addresses


def engine():
    """The application's one QML engine, local only, with the providers of the tabs' and the icons'
    pictures."""
    global _engine
    if _engine is None:
        _engine = QQmlEngine(QGuiApplication.instance())
        _engine.local_only = _LocalOnly()        # kept: the engine does not own its interceptors
        _engine.addUrlInterceptor(_engine.local_only)
        _engine.addImportPath(str(QML_DIR))
        _engine.addImageProvider("ike-tab", _TabPictures())
        _engine.addImageProvider("ike-icon", _IconPictures())
    return _engine


class _LocalOnly(QQmlAbstractUrlInterceptor):
    """Every address the engine is asked for: files (I.K.E.'s and Qt's own QML) and its own pictures
    pass, anything else becomes an empty address, which loads nothing."""

    LOCAL = ("file", "qrc", "image")

    def intercept(self, url, _kind):
        return url if url.scheme() in self.LOCAL else QUrl()


def _blank(size):
    pm = QPixmap(size)
    pm.fill(Qt.GlobalColor.transparent)
    return pm


class _TabPictures(QQuickImageProvider):
    """image://ike-tab/<window>/<view>/<icon key>: the icon a tab's row holds (its site's, the loading
    mark, the group's and container's colours: windowtabs.py makes it, as for the classic bars)."""

    def __init__(self):
        super().__init__(QQmlImageProviderBase.ImageType.Pixmap)

    def requestPixmap(self, ident, requested):
        size = requested if requested.isValid() and requested.width() > 0 else QSize(32, 32)
        try:
            win_key, view_key = (int(x) for x in ident.split("/")[:2])
            win = _windows[win_key]
            row = next(i for i, v in enumerate(win.views) if id(v) == view_key)
            ic = win.vtabs.item(row).icon()
        except (KeyError, ValueError, AttributeError, StopIteration):
            ic = QIcon()
        pm = ic.pixmap(size) if not ic.isNull() else _blank(size)
        return pm, pm.size()


class _IconPictures(QQuickImageProvider):
    """image://ike-icon/<serial>/<name>: an icon of the chosen set or theme (icons.themed), in the
    interface's colours; the serial changes with them."""

    def __init__(self):
        super().__init__(QQmlImageProviderBase.ImageType.Pixmap)

    def requestPixmap(self, ident, requested):
        from .windowparts import plain_icon
        parts = ident.split("/")
        size = requested if requested.isValid() and requested.width() > 0 else QSize(32, 32)
        pm = plain_icon(parts[1] if len(parts) > 1 else "").pixmap(size)
        return (pm if not pm.isNull() else _blank(size)), size


class TabStrip(QQuickWidget):
    """The strip in the window: across it in the tabs' row, or down its side panel."""

    def __init__(self, win):
        super().__init__(engine(), win)
        self.hide()                         # shown once placed (place())
        self.win = win
        self.vertical = self.placed = False

    def load(self):
        """Its model, look and bridge, and its QML; failed() says whether it worked."""
        win = self.win
        _windows[id(win)] = win
        self.destroyed.connect(lambda *_a, k=id(win): _windows.pop(k, None))
        self.rows = TabRows(win, self)
        self.look = Look(self)
        self.bridge = StripBridge(win, self)
        # the page keeps the keyboard when a tab is clicked, as with the classic bar (Tab reaches the strip)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setResizeMode(self.ResizeMode.SizeRootObjectToView)
        # the row's ground and pictures (themeart.py) show through the strip
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysStackOnTop, True)
        self.setClearColor(Qt.GlobalColor.transparent)
        self.setInitialProperties({"rows": self.rows, "look": self.look, "strip": self.bridge, "vertical": False})
        self.setSource(QUrl.fromLocalFile(str(QML_DIR / "TabStrip.qml")))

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
        self.rootObject().setProperty("vertical", vertical)
        self.restyle()
        self.show()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.FontChange):
            self.restyle()

    def refresh(self):
        self.rows.refresh()

    def restyle(self):
        self.look.update()
        if self.placed and not self.vertical:
            self.setFixedHeight(self.look.strip_height())

    def tab_rect(self, row):
        """Where tab row is drawn, in the strip's pixels (an empty QRect when it is not shown)."""
        area = QMetaObject.invokeMethod(self.rootObject(), "tabRect", Qt.ConnectionType.DirectConnection,
                                        Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", row))
        return area.toAlignedRect() if area is not None else QRect()
