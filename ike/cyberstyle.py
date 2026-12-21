"""Cyber QML's look for what Qt Widgets draw (the experimental interface, docs/cyber-qml/ARCHITECTURE.md):
menus, the panels that open as menus, the address bar's suggestions, drop-down lists and their boxes, and push
buttons take the geometry of the QML tabs, corners cut at 45 degrees and thin lines in the accent colour (Cyber
graphite's cyber azure), instead of the classic interface's rounded panels.

Only the drawing changes: no menu, list or option is moved, added or removed. A Cyber QML run turns it on once,
before its first window (turn_on); uistyle.IkeStyle and polish's popups ask on() and draw as before when it is
off, so the classic interface is untouched. Only edges and fills, no glow, as the tabs (ike/qml/TabShape.qml).
"""

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject, QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF, QRegion
from PyQt6.QtWidgets import QAbstractItemView, QComboBox, QFrame, QStyle, QStyleOptionButton

PANEL_CUT = 8.0          # px: a panel's corner, between the facet tab's (9) and the chip's (5)
CONTROL_CUT = 5.0        # a button's or a drop-down box's corner, as the chip tab's
ROW_CUT = 4.0            # the row under the pointer in a menu or a list
EDGE = 0.6               # the accent's strength on a panel's edge (the facet tab's outline is 0.55)
LIST_ROOM = 3            # px between a drop-down list's edge and its rows
LIST_ROWS = 20           # rows a drop-down list shows before it scrolls
LIST = "ike_cyber_list"  # the property of a drop-down list's view drawn here

_on = False
_lists = {}              # each drop-down list's window dressed here (its address) -> its _ListPanel


def turn_on():
    """From now on the widgets are drawn in Cyber QML's look (the run's interface is chosen once)."""
    global _on
    _on = True


def on():
    return _on


def cut_polygon(rect, cut):
    """rect with its four corners cut at 45 degrees by cut (at most half of its shorter side)."""
    r = QRectF(rect)
    c = max(0.0, min(cut, r.width() / 2, r.height() / 2))
    left, top, right, bottom = r.left(), r.top(), r.right(), r.bottom()
    return QPolygonF([QPointF(left + c, top), QPointF(right - c, top), QPointF(right, top + c),
                      QPointF(right, bottom - c), QPointF(right - c, bottom), QPointF(left + c, bottom),
                      QPointF(left, bottom - c), QPointF(left, top + c)])


def accent(palette, alpha=1.0):
    c = QColor(palette.color(palette.ColorRole.Highlight))
    c.setAlphaF(alpha)
    return c


def paint_panel(p, rect, palette, shadow):
    """A popup's panel inside rect: its corners cut, the accent's thin edge, a light shadow of shadow px."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    inner = QRectF(rect).adjusted(shadow + 0.5, shadow + 0.5, -shadow - 0.5, -shadow - 0.5)
    if shadow:
        p.setPen(Qt.PenStyle.NoPen)
        dark = palette.color(palette.ColorRole.Window).lightnessF() < 0.5
        for i in range(shadow, 0, -1):
            p.setBrush(QColor(0, 0, 0, round((40 if dark else 26) * (1 - (i - 1) / shadow) ** 2)))
            p.drawPolygon(cut_polygon(inner.adjusted(-i, -i + 1, i, i + 1), PANEL_CUT + i * 0.4))
    p.setPen(QPen(accent(palette, EDGE), 1.0))
    p.setBrush(palette.color(palette.ColorRole.Window))
    p.drawPolygon(cut_polygon(inner, PANEL_CUT))
    p.restore()


def mask(widget, shadow):
    """Only the panel of widget is seen: its corners cut (where no compositor can show them see-through)."""
    r = QRectF(widget.rect()).adjusted(shadow, shadow, -shadow, -shadow)
    widget.setMask(QRegion(cut_polygon(r, PANEL_CUT).toPolygon()))


def paint_row(p, rect, palette):
    """The row under the pointer: the accent's outline with cut corners, lightly filled."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(accent(palette), 1))
    p.setBrush(accent(palette, 0.2))
    p.drawPolygon(cut_polygon(QRectF(rect).adjusted(1.5, 0.5, -1.5, -0.5), ROW_CUT))
    p.restore()


def paint_separator(p, rect, palette):
    """A drop-down list's separator (QComboBox asks for a toolbar's): a menu's line across rect's middle."""
    # polish imports this module at its own start
    from . import polish
    y = rect.top() + rect.height() / 2
    p.save()
    p.setPen(QPen(polish.separator(palette), 1))
    p.drawLine(QPointF(rect.left(), y), QPointF(rect.right() + 1, y))
    p.restore()


def paint_control(p, opt):
    """A push button's or a drop-down box's plate: corners cut, a quiet edge that takes the accent under the
    pointer, with the keyboard on it or for the dialog's default button; a little lighter under the pointer,
    darker while pressed."""
    S = QStyle.StateFlag
    pal, state = opt.palette, opt.state
    enabled = bool(state & S.State_Enabled)
    hover = enabled and bool(state & S.State_MouseOver)
    pressed = enabled and bool(state & (S.State_Sunken | S.State_On))
    default = isinstance(opt, QStyleOptionButton) and bool(opt.features & QStyleOptionButton.ButtonFeature.DefaultButton)
    lit = enabled and (hover or default or bool(state & S.State_HasFocus))
    fill = QColor(pal.color(pal.ColorRole.Button))
    if pressed:
        fill = fill.darker(115)
    elif hover:
        fill = fill.lighter(112)
    if lit:
        edge = accent(pal, 0.9)
    else:
        edge = QColor(pal.color(pal.ColorRole.ButtonText))
        edge.setAlphaF(0.3 if enabled else 0.15)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(edge, 1))
    p.setBrush(fill)
    p.drawPolygon(cut_polygon(QRectF(opt.rect).adjusted(0.5, 0.5, -0.5, -0.5), CONTROL_CUT))
    p.restore()


def paint_arrow(p, rect, palette, enabled):
    """A drop-down box's arrow: a thin chevron in the middle of rect."""
    c = QColor(palette.color(palette.ColorRole.ButtonText))
    c.setAlphaF(0.85 if enabled else 0.4)
    pen = QPen(c, 1.4)
    pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(pen)
    m = QRectF(rect).center()
    p.drawPolyline(QPolygonF([QPointF(m.x() - 4, m.y() - 2), QPointF(m.x(), m.y() + 2),
                              QPointF(m.x() + 4, m.y() - 2)]))
    p.restore()


class _ListPanel(QObject):
    """A drop-down list's window: the panel painted behind its rows, its corners cut away."""

    def __init__(self, box):
        super().__init__(box)
        self.box = box
        box.installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.box:
            if event.type() == QEvent.Type.Paint:
                p = QPainter(self.box)
                paint_panel(p, self.box.rect(), self.box.palette(), 0)
                p.end()
            elif event.type() == QEvent.Type.Resize:
                mask(self.box, 0)
        return False


def dress(widget):
    """What a widget needs besides the style's drawing (uistyle.IkeStyle.polish): a drop-down box shows up to
    LIST_ROWS rows before it scrolls (the classic styles' menu-like lists showed them all), a drop-down list's
    window its panel."""
    if isinstance(widget, QComboBox) and widget.maxVisibleItems() < LIST_ROWS:
        widget.setMaxVisibleItems(LIST_ROWS)
    elif widget.inherits("QComboBoxPrivateContainer"):
        dress_list(widget)


def dress_list(box):
    """A drop-down list's window (QComboBoxPrivateContainer) as a panel of Cyber QML: its rows on the panel
    painted by _ListPanel, a little room from its edge, rows as tall as a menu's and the one under the pointer
    drawn by paint_row (its view carries LIST: uistyle.IkeStyle asks for it). Once for each list."""
    view = box.findChild(QAbstractItemView)
    key = sip.unwrapinstance(box)
    if view is None or key in _lists:
        return
    # held here, not on the box's wrapper: Qt made the box, and its wrapper (with what it holds) may go
    _lists[key] = _ListPanel(box)
    box.destroyed.connect(lambda _box=None, k=key: _lists.pop(k, None))
    box.setContentsMargins(LIST_ROOM, LIST_ROOM, LIST_ROOM, LIST_ROOM)     # QComboBox counts these in its height
    view.setFrameShape(QFrame.Shape.NoFrame)
    view.viewport().setAutoFillBackground(False)
    view.setAutoFillBackground(False)
    view.setProperty(LIST, True)
    pal = view.palette()
    pal.setColor(pal.ColorRole.HighlightedText, pal.color(pal.ColorRole.Text))   # on the light fill, not on the accent
    view.setPalette(pal)
