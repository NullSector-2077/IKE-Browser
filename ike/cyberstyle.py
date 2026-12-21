"""Cyber QML's look for what Qt Widgets draw (the experimental interface, docs/cyber-qml/ARCHITECTURE.md):
menus, the panels that open as menus, the address bar's suggestions, drop-down lists and their boxes, push
buttons, text fields and the chosen page of Settings take the geometry of the QML tabs, corners cut at 45 degrees and thin lines in the accent colour (Cyber
graphite's cyber azure), instead of the classic interface's rounded panels.

Only the drawing changes: no menu, list or option is moved, added or removed. A Cyber QML run turns it on once,
before its first window (turn_on), and only a Cyber theme shows it (I.K.E. Cyber, Cyber graphite: the owner,
2026-12-21, "solo con tema Cyber"; follow_theme, at each change of theme); uistyle.IkeStyle and polish's
popups ask on() and draw as before when it is off, so the classic interface and the other themes are
untouched. Only edges and fills, no glow, as the tabs (ike/qml/TabShape.qml).
"""

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject, QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPolygonF, QRegion
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QFrame,
    QStyle,
    QStyleOptionButton,
    QStyleOptionViewItem,
)

PANEL_CUT = 8.0          # px: a panel's corner, between the facet tab's (9) and the chip's (5)
CONTROL_CUT = 5.0        # a button's or a drop-down box's corner, as the chip tab's
ROW_CUT = 4.0            # the row under the pointer in a menu or a list
EDGE = 0.6               # the accent's strength on a panel's edge (the facet tab's outline is 0.55)
LIST_ROOM = 3            # px between a drop-down list's edge and its rows
LIST_ROWS = 20           # rows a drop-down list shows before it scrolls
LIST = "ike_cyber_list"  # the property of a drop-down list's view drawn here
ROWS = "ike_cyber_rows"  # the property of a list whose chosen row is drawn by paint_row (LIST's, Settings' pages)

_run = False             # a Cyber QML run (chosen once, at its start)
_theme = False           # a Cyber theme in use (changes with the theme)
_lists = {}              # each drop-down list's window dressed here (its address) -> its _ListPanel


def turn_on():
    """From now on the widgets are drawn in Cyber QML's look while a Cyber theme is in use (the run's
    interface is chosen once)."""
    global _run
    _run = True


def follow_theme(cyber):
    """A Cyber theme is in use (cyber) or not, from now on; True when on() changed with it."""
    global _theme
    before = on()
    _theme = bool(cyber)
    return on() != before


def on():
    return _run and _theme


def marked(widget, mark):
    """Is widget one of those dressed with mark (LIST, ROWS), while the look is on?"""
    return on() and widget is not None and bool(widget.property(mark))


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
    """A drop-down list's window: the panel painted behind its rows, its corners cut away; what it was before
    is kept, for a change of theme that turns the look off (undress)."""

    def __init__(self, box, view):
        super().__init__(box)
        self.box, self.view = box, view
        self.was = (box.contentsMargins(), view.frameShape(), view.viewport().autoFillBackground(),
                    view.autoFillBackground())
        box.installEventFilter(self)

    def dress(self):
        self.box.setContentsMargins(LIST_ROOM, LIST_ROOM, LIST_ROOM, LIST_ROOM)   # QComboBox counts them in
        self.view.setFrameShape(QFrame.Shape.NoFrame)
        self.view.viewport().setAutoFillBackground(False)
        self.view.setAutoFillBackground(False)

    def undress(self):
        margins, shape, port_fill, view_fill = self.was
        self.box.setContentsMargins(margins)
        self.view.setFrameShape(shape)
        self.view.viewport().setAutoFillBackground(port_fill)
        self.view.setAutoFillBackground(view_fill)
        self.box.clearMask()

    def eventFilter(self, obj, event):
        if obj is self.box and on():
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
    window its panel, Settings' list of pages its chosen row as a menu's."""
    if isinstance(widget, QComboBox) and widget.maxVisibleItems() < LIST_ROWS:
        widget.setMaxVisibleItems(LIST_ROWS)
    elif widget.objectName() == "settingsNav":
        widget.setProperty(ROWS, True)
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
    _lists[key] = _ListPanel(box, view)
    box.destroyed.connect(lambda _box=None, k=key: _lists.pop(k, None))
    _lists[key].dress()
    view.setProperty(LIST, True)
    view.setProperty(ROWS, True)


def restyle_lists():
    """After a change of theme turned the look on or off: the drop-down lists already dressed take it or give
    it back, and read their frame from the style again."""
    for panel in list(_lists.values()):
        panel.dress() if on() else panel.undress()
        # the box itself too: it chooses its rows' delegate (a menu's or a list's) by the style's popup
        for w in (panel.box.parentWidget(), panel.box):
            if w is not None:
                QApplication.sendEvent(w, QEvent(QEvent.Type.StyleChange))


def row_option(opt):
    """A copy of a row's option of a ROWS list whose chosen text and icon are drawn as the others: on paint_row's
    light fill, not on the accent."""
    row = QStyleOptionViewItem(opt)
    row.palette.setColor(row.palette.ColorRole.HighlightedText, row.palette.color(row.palette.ColorRole.Text))
    if opt.state & QStyle.StateFlag.State_Selected and not opt.icon.isNull():
        normal = opt.icon.pixmap(opt.decorationSize, QIcon.Mode.Normal)
        row.icon = QIcon()
        for mode in (QIcon.Mode.Normal, QIcon.Mode.Selected):     # never one tinted for the accent
            row.icon.addPixmap(normal, mode)
    return row


def paint_field(p, opt):
    """A text field's frame (not the address bar's, which has none): a plate in the field's colour with cut
    corners, its edge in the accent while the keyboard is on it."""
    S = QStyle.StateFlag
    pal = opt.palette
    focus = bool(opt.state & S.State_HasFocus)
    edge = accent(pal, 0.9) if focus else QColor(pal.color(pal.ColorRole.Text))
    if not focus:
        edge.setAlphaF(0.3 if opt.state & S.State_Enabled else 0.15)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(edge, 1))
    p.setBrush(pal.color(pal.ColorRole.Base))
    p.drawPolygon(cut_polygon(QRectF(opt.rect).adjusted(0.5, 0.5, -0.5, -0.5), CONTROL_CUT))
    p.restore()
