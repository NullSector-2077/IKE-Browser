"""Close buttons drawn like the Plasma window close button
(vertical tabs and the browser's own window close button)."""

import os

from PyQt6.QtCore import QPointF, QSize, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QToolButton


def _kde_config(name):
    """Minimal reader for a KDE config file: {group: {key: value}}."""
    out, group = {}, ""
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    try:
        with open(os.path.join(base, name), encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line.startswith("[") and line.endswith("]"):
                    group = line[1:-1]
                elif "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    out.setdefault(group, {})[k.strip()] = v.strip()
    except OSError:
        pass
    return out


BREEZE_PEN = 1.01          # Breeze's PenWidth::Symbol (kdecoration/breeze.h)


class CloseButtonStyle:
    """Draws a close button like the one on the windows of the Plasma theme.

    Breeze (the default decoration): 1.1.34 (the owner), as Breeze's own source
    draws it (colours()): a red disc plain to see at rest with the cross in the
    title bar's colour, a lighter red under the mouse, a darker one pressed.
    Aurorae themes: the theme's own close button image.
    """

    SIZE = 18

    def __init__(self):
        deco = _kde_config("kwinrc").get("org.kde.kdecoration2", {})
        self.outline = (_kde_config("breezerc").get("Common", {})
                        .get("OutlineCloseButton", "true").lower() != "false")
        neg = _kde_config("kdeglobals").get("Colors:Window", {}).get("ForegroundNegative", "")
        try:
            r, g, b = (int(x) for x in neg.split(",")[:3])
            self.negative = QColor(r, g, b)
        except ValueError:
            self.negative = QColor(218, 68, 83)
        self.svg = None
        theme = deco.get("theme", "")
        if theme.startswith("__aurorae__svg__"):
            self._load_aurorae(theme[len("__aurorae__svg__"):])

    def _load_aurorae(self, name):
        try:
            from PyQt6.QtSvg import QSvgRenderer
        except ImportError:
            return
        data = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        for root in (data, "/usr/share", "/usr/local/share"):
            for ext in ("svg", "svgz"):
                path = os.path.join(root, "aurorae", "themes", name, "close." + ext)
                if os.path.exists(path):
                    renderer = QSvgRenderer(path)
                    if renderer.isValid():
                        self.svg = renderer
                        return

    def colours(self, palette, hovered, pressed, level=None, active=True):
        """(disc, cross) as Breeze's window decoration paints its close button
        (kdecoration/breezebutton.cpp, backgroundColor() and foregroundColor()):
        with "outline close button" on, a red disc at rest (the inactive window's
        text colour on an inactive window), its red.lighter() under the mouse,
        red.darker() pressed, the cross always in the title bar's colour; with
        it off, nothing at rest and the cross in the text's colour, the light red
        disc coming in under the mouse. disc None = no disc."""
        from PyQt6.QtGui import QPalette

        from .effects import blend
        title = QColor(palette.color(QPalette.ColorRole.Window))
        font = QColor(palette.color(QPalette.ColorRole.WindowText))
        red = QColor(self.negative)
        if level is None:
            level = 1.0 if hovered else 0.0
        level = max(0.0, min(1.0, level))
        if pressed:
            return red.darker(), title
        if self.outline:
            disc = blend(red, red.lighter(), level) if active else blend(font, red, level)
            return disc, title
        if level <= 0:
            return None, font
        disc = red.lighter() if active else QColor(red)
        disc.setAlphaF(disc.alphaF() * level)
        return disc, blend(font, title, level)

    def css(self, palette):
        """The same colours for a page I.K.E. draws (1.1.48, the new tab page's tiles): CSS variables
        --x / --xc (disc and cross at rest), --x-h / --xc-h (under the mouse), --x-p / --xc-p (pressed),
        no disc: transparent; --xw: the cross's pen in the disc's 18 units."""
        def rgba(c):
            return "rgba(%d,%d,%d,%.3f)" % (c.red(), c.green(), c.blue(), c.alphaF()) if c is not None else "transparent"
        out = ["--xw:%s" % BREEZE_PEN]
        for end, hovered, pressed in (("", False, False), ("-h", True, False), ("-p", True, True)):
            disc, cross = self.colours(palette, hovered, pressed)
            out.append("--x%s:%s;--xc%s:%s" % (end, rgba(disc), end, rgba(cross)))
        return ";".join(out)

    def paint(self, painter, zone, palette, hovered, pressed, level=None, active=True):
        """level: how far the hover has come in, 0-1, while it glides in or
        out (effects.Glide); None = fully on or off, as hovered says.
        active: the window is the active one (Breeze greys an inactive one's)."""
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QPen
        s = float(self.SIZE)
        box = QRectF(zone.center().x() - s / 2 + 0.5, zone.center().y() - s / 2 + 0.5, s, s)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.svg is not None:
            for element in (("pressed-center",) if pressed else ()) + \
                    (("hover-center",) if hovered else ()) + ("active-center",):
                if self.svg.elementExists(element):
                    self.svg.render(painter, element, box)
                    painter.restore()
                    return
        # 1.1.34 (the owner): exactly KDE's own close button (Breeze's decoration):
        # the disc fills the button's 18 units, the cross runs from 5 to 13 of
        # them, with a 1.01 pen and round caps
        disc, cross = self.colours(palette, hovered, pressed, level, active)
        if disc is not None:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(disc)
            painter.drawEllipse(box)
        u = s / 18.0
        pen = QPen(cross, max(BREEZE_PEN, BREEZE_PEN * u))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
        painter.setPen(pen)
        x, y = box.left(), box.top()
        painter.drawLine(QPointF(x + 5 * u, y + 5 * u), QPointF(x + 13 * u, y + 13 * u))
        painter.drawLine(QPointF(x + 13 * u, y + 5 * u), QPointF(x + 5 * u, y + 13 * u))
        painter.restore()


class WindowCloseButton(QToolButton):
    """The browser's own close button (window without the system title bar),
    drawn like the close button of the vertical tabs (Breeze's: red disc)."""

    def __init__(self, parent=None, size=None):
        super().__init__(parent)
        self.setProperty("ike_own_hover", True)      # its own red circle (polish.HoverGlides leaves it)
        self.style_ = CloseButtonStyle()
        if size:
            self.style_.SIZE = size          # the disc's diameter
        self.setAutoRaise(True)
        self.setMouseTracking(True)
        self._hovered = False
        from .effects import Glide
        app = getattr(parent, "app", None)
        self._glide = Glide(self, getattr(app, "config", None), self.update)

    def sizeHint(self):
        h = max(super().sizeHint().height(), self.style_.SIZE + 8)
        return QSize(h, h)

    def enterEvent(self, event):
        self._hovered = True
        self._glide.to(1)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._glide.to(0)
        super().leaveEvent(event)

    def changeEvent(self, event):
        from PyQt6.QtCore import QEvent
        if event.type() == QEvent.Type.ActivationChange:
            self.update()                 # Breeze greys an inactive window's close button
        super().changeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        self.style_.paint(painter, self.rect(), self.palette(),
                          self._hovered and self.isEnabled(), self.isDown(),
                          self._glide.value if self._glide.moving and self.isEnabled() else None,
                          self.isActiveWindow())
        from . import polish
        if polish.keyboard_focus(self):          # reached with Tab: Breeze's ring (1.1.23)
            from PyQt6.QtCore import QRectF
            s = self.style_.SIZE + 4.0
            c = QRectF(self.rect()).center()
            polish.focus_ring(painter, QRectF(c.x() - s / 2, c.y() - s / 2, s, s), self.palette())
        painter.end()
