"""Room around texts, menus that scroll, and switches (1.1.21).

The desktop's own style (Breeze on Plasma, Fusion elsewhere) draws every
widget; this thin layer over it only asks for a little more room where a
text would otherwise come close to the frame of its button, lets any menu
taller than the screen scroll instead of running past its edge, and draws a
small switch, like those of the "I.K.E. extensions" page, for a menu entry
that is turned on and off (a choice among several keeps its dot, or a radio
where I.K.E. draws the menus). tests/test_text_fit.py checks the result in
every language. Since 1.1.25, where the style is not Breeze, Oxygen or
Kvantum, it draws the menus too, in one look (rounded, a light shadow,
icons, texts and shortcuts each on one line: tests/test_menus_125.py);
those three keep drawing their own.

Every on / off option of the interface is a Switch (a check box drawn as a
sliding switch by SwitchStyle); the entries of a list that are turned on and
off are drawn the same way by SwitchDelegate (tests/test_switches.py).
"""

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPalette, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFocusFrame,
    QMenu,
    QProxyStyle,
    QStyle,
    QStyledItemDelegate,
    QStyleFactory,
    QStyleOption,
    QStyleOptionButton,
    QStyleOptionComboBox,
    QStyleOptionMenuItem,
    QStyleOptionViewItem,
    QWidget,
)

from . import cyberstyle, effects

# the least room between a text and the frame of its button, on each side
TEXT_ROOM = 8

_style = None            # the style in use (kept here: Qt owns it, Python must not free it)
_switch_style = None     # the style of the switches (one for all of them, kept here)


# ----------------------------------------------------------------------
# readable colours
# ----------------------------------------------------------------------
def contrast(a, b):
    """WCAG's contrast ratio of two opaque colours: 1 (none) to 21."""
    def lum(c):
        def ch(v):
            return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * ch(c.redF()) + 0.7152 * ch(c.greenF()) + 0.0722 * ch(c.blueF())
    la, lb = lum(QColor(a)), lum(QColor(b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def readable(colour, background, text, least=4.5):
    """colour as drawn on background, or the nearest mix of it with text that
    reads at least least:1 against it (4.5: WCAG's level AA for normal text);
    with black or white instead of text when text itself reads less (GNOME's
    text in an inactive window). 1.1.22: a desktop's dimmed text, as KDE's
    Breeze light or LXQt give it, can be 3.7:1 and less."""
    colour, background, text = QColor(colour), QColor(background), QColor(text)
    a = colour.alphaF()
    colour = QColor(round(colour.red() * a + background.red() * (1 - a)),
                    round(colour.green() * a + background.green() * (1 - a)),
                    round(colour.blue() * a + background.blue() * (1 - a)))
    if contrast(colour, background) >= least:
        return colour
    if contrast(text, background) < least:
        text = QColor("#000000") if contrast("#000000", background) > contrast("#ffffff", background) \
            else QColor("#ffffff")
    for step in range(1, 21):
        t = step / 20
        mixed = QColor(round(colour.red() + (text.red() - colour.red()) * t),
                       round(colour.green() + (text.green() - colour.green()) * t),
                       round(colour.blue() + (text.blue() - colour.blue()) * t))
        if contrast(mixed, background) >= least:
            return mixed
    return text


# ----------------------------------------------------------------------
# switches
# ----------------------------------------------------------------------
def switch_size(fm, small=False):
    """(width, height) of a switch beside a text of the font fm: about as
    tall as a line (small: in a list entry; menus: menu_switch_size). 1.1.24,
    the owner's choice: both a little smaller than before (they were a line
    and four pixels, and a line and two)."""
    h = max(14, fm.height()) if small else max(16, fm.height() + 2)
    return round(h * 1.9), h


def switch_radius(h):
    """The corners of a switch of height h (1.1.24, the owner's choice: a
    squared switch with rounded corners, closer to Plasma, not a pill)."""
    return max(1.5, h * 0.18)


def menu_switch_size(fm):
    """(width, height) of the small switch of a menu entry."""
    h = max(10, round(fm.height() * 0.62))
    return round(h * 1.8), h


def octagon_path(rect, cut, round_by):
    """An octagon in rect: its corners cut at 45 degrees by `cut`, each of its eight corners then
    rounded a little (round_by, along each side) - the shape of I.K.E.'s switches (1.1.34, the
    owner: octagons as I.K.E.'s shield, the corners slightly softened)."""
    from PyQt6.QtGui import QPainterPath
    l, t, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
    cut = max(0.0, min(cut, rect.width() / 2, rect.height() / 2))
    pts = [QPointF(l + cut, t), QPointF(r - cut, t), QPointF(r, t + cut), QPointF(r, b - cut),
           QPointF(r - cut, b), QPointF(l + cut, b), QPointF(l, b - cut), QPointF(l, t + cut)]
    # two corners on the same point (a side of no length) are one corner
    pts = [q for i, q in enumerate(pts) if (q - pts[i - 1]).manhattanLength() > 1e-6]
    n = len(pts)

    def towards(a, b, d):
        v = b - a
        length = (v.x() ** 2 + v.y() ** 2) ** 0.5
        if length <= 1e-6:
            return QPointF(a)
        d = min(d, length / 2)
        return QPointF(a.x() + v.x() * d / length, a.y() + v.y() * d / length)

    path = QPainterPath()
    for i in range(n):
        prev, here, nxt = pts[i - 1], pts[i], pts[(i + 1) % n]
        start, end = towards(here, prev, round_by), towards(here, nxt, round_by)
        if i == 0:
            path.moveTo(start)
        else:
            path.lineTo(start)
        path.quadTo(here, end)
    path.closeSubpath()
    return path


SWITCH_CUT = 0.34          # of the switch's height: the 45-degree cut of its corners
SWITCH_ROUND = 0.035       # of the height: how much each corner is softened (just softened, not round)


def paint_switch(p, rect, on, palette, enabled=True, focus=False, rtl=False, selected=False, at=None):
    """A sliding switch in rect: the knob at the end (the right, or the left
    from right to left) when on. focus: a ring around it (the keyboard is on
    it); selected: on a highlighted menu entry (its colours turned round).
    1.1.34 (the owner): an octagon, as I.K.E.'s shield, and an octagonal knob, their corners
    softened a little; the colours as before.
    at (the owner's choice A of the effects study): where the knob is on its way, 0 (off)
    to 1 (on), while the switch slides; the track's grey turns into the accent on the way and the
    outline of the off state fades. At its two ends the switch is drawn exactly as when still."""
    moving = at is not None and 0.0 < at < 1.0 and not selected
    R = QPalette.ColorRole
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if not enabled:
        p.setOpacity(p.opacity() * 0.45)
    outer = QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5)
    r = outer.adjusted(1.5, 1.5, -1.5, -1.5) if rect.height() >= 14 else outer
    h = r.height()
    if selected:
        track = palette.color(R.HighlightedText) if on else palette.color(R.Mid)
        knob = palette.color(R.Highlight) if on else palette.color(R.Base)
        line = palette.color(R.HighlightedText)
    else:
        track = palette.color(R.Highlight) if on else palette.color(R.Mid)
        # 1.1.30 (the owner): the knob keeps its colour, on and off; only the
        # track turns to the theme's blue (it turned white when on)
        knob = palette.color(R.Base)
        line = palette.color(R.Mid)
        if not on:
            # 1.1.24, the owner's report: a switch turned off hardly showed (its border was the colour
            # of its own track); a thin outline in the text colour, half seen, draws its shape
            line = QColor(palette.color(R.WindowText))
            line.setAlphaF(0.45)
        if moving:
            off_line = QColor(palette.color(R.WindowText))
            off_line.setAlphaF(0.45)
            track = effects.blend(palette.color(R.Mid), palette.color(R.Highlight), at)
            line = effects.blend(off_line, palette.color(R.Mid), at)
    soft = max(0.4, h * SWITCH_ROUND)
    if focus:
        p.setPen(QPen(palette.color(R.Highlight), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(octagon_path(outer, outer.height() * SWITCH_CUT, soft))
    p.setPen(QPen(line, 1))
    p.setBrush(track)
    p.drawPath(octagon_path(r, h * SWITCH_CUT, soft))
    end = on != rtl
    # a little room all round the knob, so the track's blue (or grey) frames it on every side (1.1.34)
    side = max(2.0, h - (4 if h >= 12 else 3))
    k = QRectF(0, 0, side, side)
    # the knob in the middle of the track's height, as far from its end as from its top and bottom
    if moving:
        a, b = (r.right() - h / 2, r.left() + h / 2) if rtl else (r.left() + h / 2, r.right() - h / 2)
        k.moveCenter(QPointF(a + (b - a) * at, r.center().y()))
    else:
        k.moveCenter(QPointF(r.right() - h / 2 if end else r.left() + h / 2, r.center().y()))
    # the knob follows the track's own shape (the owner: the same room on every side, the slanted
    # ones too): the track's end moved in by `room`, so each cut of the knob runs parallel to the
    # track's at the same distance (an octagon's cut moved in by m loses m * (2 - sqrt 2))
    room = (h - side) / 2
    cut = max(side * 0.18, h * SWITCH_CUT - room * (2 - 2 ** 0.5))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(knob)
    p.drawPath(octagon_path(k, cut, max(0.3, soft - room * 0.3)))
    p.restore()


class SwitchStyle(QProxyStyle):
    """The desktop's style for the switches: the box of a check box (or of a
    list entry, SwitchDelegate) drawn and measured as a sliding switch. Its
    text, its focus frame, right to left and the disabled look stay the
    style's own, so a Switch lays out its text as a check box does."""

    def pixelMetric(self, metric, opt=None, widget=None):
        PM = QStyle.PixelMetric
        if metric in (PM.PM_IndicatorWidth, PM.PM_IndicatorHeight):
            fm = widget.fontMetrics() if widget is not None else opt.fontMetrics if opt is not None else None
            if fm is not None:
                w, h = switch_size(fm, small=not isinstance(widget, QCheckBox))
                return w if metric == PM.PM_IndicatorWidth else h
        return super().pixelMetric(metric, opt, widget)

    # The box and the text of a Switch are measured and placed here, never by
    # the desktop's style (1.1.22): Breeze keeps a check box's box at its own
    # fixed size whatever PM_IndicatorWidth says, so the switch was cut to its
    # first part (and in the shield its text was drawn over it). Fusion asked
    # this style anyway, which is why the tests of 1.1.21 did not see it.
    def _box_size(self, widget, opt):
        fm = widget.fontMetrics() if widget is not None else opt.fontMetrics
        return switch_size(fm)

    def _spacing(self, opt, widget):
        return max(4, super().pixelMetric(QStyle.PixelMetric.PM_CheckBoxLabelSpacing, opt, widget))

    def _layout(self, opt, widget):
        """(box rect, text rect) inside opt.rect, right to left too."""
        w, h = self._box_size(widget, opt)
        r = opt.rect
        box = QRect(r.x(), r.y() + max(0, (r.height() - h) // 2), w, h)
        text = QRect(r)
        text.setLeft(box.right() + 1 + self._spacing(opt, widget))
        box = QStyle.visualRect(opt.direction, r, box)
        text = QStyle.visualRect(opt.direction, r, text)
        return box, text

    def sizeFromContents(self, ct, opt, size, widget=None):
        from PyQt6.QtWidgets import QStyleOptionButton
        if ct == QStyle.ContentsType.CT_CheckBox and isinstance(opt, QStyleOptionButton):
            w, h = self._box_size(widget, opt)
            if size.width() > 0:
                return QSize(w + self._spacing(opt, widget) + size.width(), max(h, size.height()))
            return QSize(w, h)
        return super().sizeFromContents(ct, opt, size, widget)

    def subElementRect(self, element, opt, widget=None):
        SE = QStyle.SubElement
        from PyQt6.QtWidgets import QStyleOptionButton
        if element in (SE.SE_CheckBoxIndicator, SE.SE_CheckBoxContents, SE.SE_CheckBoxFocusRect,
                       SE.SE_CheckBoxClickRect) and isinstance(opt, QStyleOptionButton):
            box, text = self._layout(opt, widget)
            if element == SE.SE_CheckBoxIndicator:
                return box
            if element == SE.SE_CheckBoxContents:
                return text
            if element == SE.SE_CheckBoxClickRect:
                return QRect(opt.rect)
            has_text = widget is not None and isinstance(widget, QCheckBox) and widget.text()
            if not has_text:
                return box
            fm = widget.fontMetrics()
            tw = min(text.width(), fm.horizontalAdvance(widget.text().replace("&", "")) + 4)
            th = min(text.height(), fm.height() + 2)
            x = text.right() + 1 - tw if opt.direction == Qt.LayoutDirection.RightToLeft else text.x()
            return QRect(x, text.y() + (text.height() - th) // 2, tw, th)
        return super().subElementRect(element, opt, widget)

    def drawControl(self, element, opt, p, widget=None):
        CE, PE, S = QStyle.ControlElement, QStyle.PrimitiveElement, QStyle.StateFlag
        from PyQt6.QtWidgets import QStyleOptionButton
        if element == CE.CE_CheckBox and isinstance(opt, QStyleOptionButton):
            box, text = self._layout(opt, widget)
            ind = QStyleOptionButton(opt)
            ind.rect = box
            self.drawPrimitive(PE.PE_IndicatorCheckBox, ind, p, widget)
            if opt.text:
                # the text only: the style's label at the place measured here
                align = Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if
                        opt.direction == Qt.LayoutDirection.RightToLeft else Qt.AlignmentFlag.AlignLeft)
                self.drawItemText(p, text, int(align | Qt.TextFlag.TextShowMnemonic), opt.palette,
                                  bool(opt.state & S.State_Enabled), opt.text, QPalette.ColorRole.WindowText)
                if opt.state & S.State_HasFocus:
                    from PyQt6.QtWidgets import QStyleOptionFocusRect
                    f = QStyleOptionFocusRect()
                    if widget is not None:
                        f.initFrom(widget)
                    f.rect = self.subElementRect(QStyle.SubElement.SE_CheckBoxFocusRect, opt, widget)
                    super().drawPrimitive(PE.PE_FrameFocusRect, f, p, widget)
            return
        super().drawControl(element, opt, p, widget)

    def drawPrimitive(self, element, opt, p, widget=None):
        PE, S = QStyle.PrimitiveElement, QStyle.StateFlag
        if element in (PE.PE_IndicatorCheckBox, PE.PE_IndicatorItemViewItemCheck):
            paint_switch(p, opt.rect, bool(opt.state & S.State_On), opt.palette,
                         enabled=bool(opt.state & S.State_Enabled),
                         focus=element == PE.PE_IndicatorCheckBox and bool(opt.state & S.State_HasFocus),
                         rtl=opt.direction == Qt.LayoutDirection.RightToLeft,
                         at=_slide_at(widget) if element == PE.PE_IndicatorCheckBox else None)
            return
        if element == PE.PE_FrameFocusRect and isinstance(widget, QCheckBox) and not widget.text():
            return               # a switch without its own text: the ring around it shows the focus
        super().drawPrimitive(element, opt, p, widget)


def switch_style():
    """The one SwitchStyle of the application (made the first time)."""
    global _switch_style
    if _switch_style is None:
        _switch_style = SwitchStyle()
    return _switch_style


def _slide_at(widget):
    """Where the knob of a Switch is while it slides (0..1); None when still. PyQt can hand a
    style method the wrapper of a deleted widget (see _real_widget): never raises."""
    try:
        return widget.slide_at() if isinstance(widget, Switch) else None
    except (AttributeError, RuntimeError, TypeError):
        return None


class Switch(QCheckBox):
    """An on / off switch: a check box drawn as a sliding switch, like those
    of the "I.K.E. extensions" page (1.1.20), with its text after it (1.1.21:
    every check box of the interface). Same signals and states as a check box.

    The owner's choice A of the effects study: turned by a click, Space or the program
    while it is shown, its knob slides in SLIDE_MS and the track takes the accent on the way; only
    the switch is painted again, never its text. One glide per switch, made the first time it
    moves and kept; with the effects off (polish.moving: the setting, reduced motion, the battery
    saver) or while hidden it changes at once, as before. The switches of menus never move: the
    menu closes as soon as an entry is chosen."""

    SLIDE_MS = 120

    def __init__(self, text="", parent=None):
        if isinstance(text, QWidget):
            text, parent = "", text
        super().__init__(text, parent)
        self.setStyle(switch_style())
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._slide = None
        self.slides = 0                  # slides started (for the tests)
        self._by_hand = False
        self.toggled.connect(self._slid)

    def nextCheckState(self):
        # a click or Space (never the program, "Select all" or a page being filled): CE-J may play
        self._by_hand = True
        super().nextCheckState()

    def _slid(self, on):
        by_hand, self._by_hand = self._by_hand, False
        from . import effects, polish
        config = effects.app_config()
        if not self.isVisible() or not polish.moving(config, "switch_slide"):
            if self._slide is not None:
                self._slide.jump(on)
            return
        if self._slide is None:
            self._slide = effects.Glide(self, config, self._moved, ms=self.SLIDE_MS)
            self._slide.jump(not on)
        self.slides += 1
        self._slide.to(on)
        if on and by_hand:
            from PyQt6.QtWidgets import QStyleOptionButton

            from .cybereffects import play
            option = QStyleOptionButton()
            self.initStyleOption(option)
            area = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, self)
            play(self, config, "J", area=area)

    def slide_at(self):
        g = self._slide
        return g.value if g is not None and g.moving else None

    def _moved(self):
        from PyQt6.QtWidgets import QStyleOptionButton
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        box = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, opt, self)
        self.update(box.adjusted(-2, -2, 2, 2))      # the switch alone, not its text


class SwitchDelegate(QStyledItemDelegate):
    """The entries of a list that are turned on and off: a switch in place
    of the tick. A click on the switch or Space turns it, as on the tick."""

    def _option(self, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        return opt

    def paint(self, painter, option, index):
        opt = self._option(option, index)
        switch_style().drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)

    def sizeHint(self, option, index):
        opt = self._option(option, index)
        return switch_style().sizeFromContents(QStyle.ContentsType.CT_ItemViewItem, opt, QSize(), opt.widget)

    def switch_rect(self, view, index):
        """Where the switch of the entry at index is drawn, in view's viewport."""
        opt = QStyleOptionViewItem()
        view.initViewItemOption(opt)
        opt.rect = view.visualRect(index)
        opt = self._option(opt, index)
        return switch_style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, opt, view)

    def editorEvent(self, event, model, option, index):
        mouse = (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease, QEvent.Type.MouseButtonDblClick)
        flags = model.flags(index)
        if (event.type() not in mouse or index.data(Qt.ItemDataRole.CheckStateRole) is None
                or not flags & Qt.ItemFlag.ItemIsUserCheckable or not flags & Qt.ItemFlag.ItemIsEnabled):
            return super().editorEvent(event, model, option, index)     # Space and Select: the tick's own way
        opt = self._option(option, index)
        box = switch_style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, opt, opt.widget)
        if event.button() != Qt.MouseButton.LeftButton or not box.contains(event.position().toPoint()):
            return False
        if event.type() != QEvent.Type.MouseButtonRelease:
            return True          # the press and a double click: the release turns it
        state = Qt.CheckState(index.data(Qt.ItemDataRole.CheckStateRole))
        turned = Qt.CheckState.Unchecked if state == Qt.CheckState.Checked else Qt.CheckState.Checked
        return model.setData(index, turned, Qt.ItemDataRole.CheckStateRole)


# ----------------------------------------------------------------------
# menus: a small switch for an entry turned on and off
# ----------------------------------------------------------------------
def _toggle(action):
    """An entry turned on and off (not one choice of an exclusive group)."""
    g = action.actionGroup()
    return action.isCheckable() and not (g is not None and g.isExclusive())


def _draws_own_focus(frame):
    """Is frame the focus frame a style puts round a widget that draws its own focus ring (the address
    field, polish.paint_field)? Breeze puts its rounded rectangle round a text field reached with the
    keyboard (Ctrl+L, F6, Tab): round the address field's cut corners it was an old rectangle that came
    back now and then (the owner, 2026-12-06)."""
    try:
        if frame is None or not frame.inherits("QFocusFrame"):
            return False
        target = sip.cast(frame, QFocusFrame).widget()
    except (AttributeError, RuntimeError, TypeError):
        return False
    return target is not None and bool(target.property("ike_own_focus"))


def _real_widget(widget):
    """The widget a style method is asked about, as a menu when it is one.
    PyQt 6.12 can hand a style method the wrapper of a deleted object of
    another kind found at the same address (see IkeStyle._button_text); a
    menu taken for something else was measured by the desktop's style when it
    opened and by I.K.E.'s afterwards, 20 to 40 px apart, and its entries
    stuck out of it (1.1.30's test round, once in a while after windows had
    been closed). A fresh wrapper of the menu is made for it."""
    if widget is None or isinstance(widget, QMenu):
        return widget
    try:
        menu = widget.inherits("QMenu")
    except (AttributeError, RuntimeError, TypeError):
        menu = None                      # not even the wrapper of an object
    if menu is False:
        return widget
    try:
        address = sip.unwrapinstance(widget)
        if menu is None and not sip.wrapinstance(address, QObject).inherits("QMenu"):
            return widget
        real = sip.wrapinstance(address, QMenu)
        return real if isinstance(real, QMenu) else widget
    except Exception:  # noqa: BLE001 sip on a stale wrapper fails in unlisted ways; a style method must never raise
        return widget


def _menu_option(opt):
    """The option of a menu entry as one (QStyleOptionMenuItem). PyQt 6.12
    can hand a style method the wrapper of an option of another kind left at
    the same address (Qt makes them on the stack): a menu entry's option then
    did not look like one, the entry was measured by the desktop's style when
    its menu opened and by I.K.E.'s afterwards (20 to 40 px apart: entries
    stuck out of their menu, 1.1.30's test round), and reading it as the wrong
    kind gave garbage. Only for what Qt asks with a menu entry's option."""
    if opt is None or isinstance(opt, QStyleOptionMenuItem):
        return opt
    try:
        return sip.cast(sip.cast(opt, QStyleOption), QStyleOptionMenuItem)
    except Exception:  # noqa: BLE001 sip on a stale wrapper fails in unlisted ways; a style method must never raise
        return opt


def _is_menu(widget):
    """Is widget a menu? Asked of the object itself, not of the type of its
    Python wrapper: PyQt can hand a style method a wrapper left by a deleted
    widget of another kind at the same address (see IkeStyle._button_text).
    A menu then taken for something else was measured by the desktop's style
    when it opened and by I.K.E.'s afterwards: its entries were 20 to 40 px
    wider or narrower than it (1.1.30's test round, once in a while, after
    windows had been closed)."""
    try:
        return widget is not None and widget.inherits("QMenu")
    except (AttributeError, RuntimeError, TypeError):
        return False


def _menu_has_switches(menu):
    return any(_toggle(a) and a.isVisible() for a in menu.actions())


def _menu_checkable(opt, menu):
    """Can an entry of menu be ticked? Asked of the menu itself: QMenu sets
    opt.menuHasCheckableItems while it measures its entries one by one (False
    for those before the first that can be ticked), so a menu measured twice
    came out about 30 px wider or narrower than its entries (1.1.30)."""
    if _is_menu(menu):
        return any(a.isCheckable() and a.isVisible() and not a.isSeparator() for a in menu.actions())
    return bool(opt.menuHasCheckableItems)


def _menu_has_icons(opt, menu):
    """Has an entry of menu an icon (asked of the menu, as _menu_checkable)?"""
    if _is_menu(menu):
        return any(a.isVisible() and not a.isSeparator() and not a.icon().isNull() for a in menu.actions())
    return opt.maxIconWidth > 0


def _menu_has_shortcuts(menu):
    """Has an entry of menu a shortcut (its own, or after a tab in its text)?"""
    if not _is_menu(menu):
        return False
    return any(a.isVisible() and not a.isSeparator() and ("\t" in a.text() or not a.shortcut().isEmpty())
               for a in menu.actions())


# ----------------------------------------------------------------------
# menus drawn by I.K.E. (1.1.25, the owner's choice): where the widget
# style is not Breeze, Oxygen or Kvantum (polish.native_popups), every menu
# has one look: a rounded panel with a light shadow, rows of one height, one
# icon column (kept also where an entry has none: the texts start on one
# line), a check column only where an entry is turned on and off (a switch)
# or chosen among several (a radio), shortcuts dimmed on one right edge, a
# column for the arrows of submenus, 1 px separators, sections as small
# dimmed titles that start where the texts start
# ----------------------------------------------------------------------
MENU_PAD = 8             # inside a row, before its first column and after its last
MENU_GAP = 8             # between the check column, the icon and the text
MENU_ICON = 16
MENU_ARROW = 16          # the arrows' column, in every row: the shortcuts end on one edge
MENU_SHORT_GAP = 28      # px at least between a text and its shortcut (or a page's site)
MENU_SHORT_END = MENU_PAD + MENU_ARROW + 6     # from a row's end to its shortcuts' end
MENU_DIM = 0.6           # a shortcut's colour: the text's, 60 % seen
MENU_HEADER_DIM = 0.62   # a section's name
MENU_HEADER_SCALE = 0.86


def menu_row_height(fm):
    """The one height of an entry of a menu drawn by I.K.E. (30 px with
    KDE's usual 10 pt font, as Breeze's)."""
    return max(30, fm.height() + 10)


def menu_header_font(font):
    """The font of a section's name: 0.86 of the menu's, semi-bold."""
    from PyQt6.QtGui import QFont
    f = QFont(font)
    if f.pointSizeF() > 0:
        f.setPointSizeF(f.pointSizeF() * MENU_HEADER_SCALE)
    elif f.pixelSize() > 0:
        f.setPixelSize(max(1, round(f.pixelSize() * MENU_HEADER_SCALE)))
    f.setWeight(QFont.Weight.DemiBold)
    return f


def menu_check_width(opt, menu):
    """The check column of a menu drawn by I.K.E.: none without an entry that
    can be ticked, a switch's width with one turned on and off, else a radio's."""
    if not _menu_checkable(opt, menu):
        return 0
    if _is_menu(menu) and _menu_has_switches(menu):
        return menu_switch_size(opt.fontMetrics)[0]
    return MENU_ICON


def menu_text_offset(opt, menu):
    """From a row's start to where its text starts (a section's name too)."""
    cw = menu_check_width(opt, menu)
    return MENU_PAD + (cw + MENU_GAP if cw else 0) + MENU_ICON + MENU_GAP


class _MenuRow:
    """A menu's row as IkeStyle._own_menu_item draws it: its option, rectangle, palette, direction,
    whether it is enabled, its text's colour and where its text starts."""

    def __init__(self, opt, menu):
        self.opt, self.menu = opt, menu
        self.r, self.pal = opt.rect, opt.palette
        self.rtl = opt.direction == Qt.LayoutDirection.RightToLeft
        A = Qt.AlignmentFlag
        self.start = A.AlignAbsolute | (A.AlignRight if self.rtl else A.AlignLeft)
        self.enabled = bool(opt.state & QStyle.StateFlag.State_Enabled)
        group = QPalette.ColorGroup.Normal if self.enabled else QPalette.ColorGroup.Disabled
        self.text_col = QColor(self.pal.color(group, QPalette.ColorRole.WindowText))
        self.tx = self.r.left() + menu_text_offset(opt, menu)
        self.cy = self.r.top() + self.r.height() / 2

    def vis(self, rect):
        """rect as it is drawn: mirrored in a right-to-left menu."""
        return QStyle.visualRect(self.opt.direction, self.r, rect)

    def separator(self, p):
        """A section's name (small, dimmed, where the texts start), or a line."""
        from . import polish
        opt, r, pal = self.opt, self.r, self.pal
        if opt.text:
            hf = menu_header_font(opt.font)
            hm = QFontMetrics(hf)
            c = QColor(pal.color(QPalette.ColorRole.WindowText))
            c.setAlphaF(MENU_HEADER_DIM)
            p.setFont(hf)
            p.setPen(c)
            room = max(0, r.right() - MENU_PAD - self.tx + 1)
            base = round(r.top() + 3 + (r.height() + 3) / 2 + hm.capHeight() / 2)
            box = QRect(self.tx, base - hm.ascent(), room, hm.height())
            p.drawText(self.vis(box), int(self.start | Qt.AlignmentFlag.AlignTop),
                       hm.elidedText(opt.text, Qt.TextElideMode.ElideRight, room))
        else:
            p.setPen(QPen(polish.separator(pal), 1))
            y = r.top() + r.height() // 2 + 0.5
            p.drawLine(QPointF(r.left() + MENU_PAD, y), QPointF(r.right() - MENU_PAD + 1, y))

    def highlight(self, p):
        """The row under the pointer, enabled: the accent's outline, lightly filled."""
        from . import polish
        if self.opt.state & QStyle.StateFlag.State_Selected and self.enabled:
            if cyberstyle.on():
                cyberstyle.paint_row(p, self.r, self.pal)
                return
            hl = QColor(self.pal.color(QPalette.ColorRole.Highlight))
            fill = QColor(hl)
            fill.setAlphaF(0.22)
            p.setPen(QPen(hl, 1))
            p.setBrush(fill)
            p.drawRoundedRect(QRectF(self.r).adjusted(1.5, 0.5, -1.5, -0.5), polish.RADIUS - 1, polish.RADIUS - 1)

    def check(self, p, x):
        """A switch (several may be on) or a round mark (one of a group) in the check column, if the
        menu has one; where the icon starts."""
        opt, r, pal, enabled = self.opt, self.r, self.pal, self.enabled
        cw = menu_check_width(opt, self.menu)
        if not cw:
            return x
        if opt.checkType == QStyleOptionMenuItem.CheckType.NonExclusive:
            sw, sh = menu_switch_size(opt.fontMetrics)
            box = QRect(x, r.top() + (r.height() - sh) // 2, sw, sh)
            paint_switch(p, self.vis(box), bool(opt.checked), pal, enabled=enabled, rtl=self.rtl)
        elif opt.checkType == QStyleOptionMenuItem.CheckType.Exclusive:
            box = self.vis(QRect(x + (cw - 14) // 2, r.top() + (r.height() - 14) // 2, 14, 14))
            c = QRectF(box).adjusted(0.5, 0.5, -0.5, -0.5)
            accent = QColor(pal.color(QPalette.ColorRole.Highlight))
            ring = QColor(accent) if opt.checked else QColor(self.text_col)
            if not opt.checked:
                ring.setAlphaF(0.5)
            if not enabled:
                p.setOpacity(0.45)
            p.setPen(QPen(ring, 1))
            p.setBrush(pal.color(QPalette.ColorRole.Base))
            p.drawEllipse(c)
            if opt.checked:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(accent)
                p.drawEllipse(c.center(), 3.5, 3.5)
            p.setOpacity(1.0)
        return x + cw + MENU_GAP

    def icon(self, p, x):
        """The row's icon at x, dimmed when the row is off."""
        if not self.opt.icon.isNull():
            r = self.r
            box = self.vis(QRect(x, r.top() + (r.height() - MENU_ICON) // 2, MENU_ICON, MENU_ICON))
            mode = QIcon.Mode.Normal if self.enabled else QIcon.Mode.Disabled
            state = QIcon.State.On if self.opt.checked else QIcon.State.Off
            self.opt.icon.paint(p, box, Qt.AlignmentFlag.AlignCenter, mode, state)

    def texts(self, p, underline):
        """The text, shortened to its room, and its shortcut, dimmed, its ink ending on one edge."""
        opt, r = self.opt, self.r
        A = Qt.AlignmentFlag
        text, _tab, short = opt.text.partition("\t")
        fm = QFontMetrics(opt.font)
        right = r.right() - MENU_SHORT_END            # the shortcuts' one edge
        base = round(self.cy + fm.capHeight() / 2)    # the capitals' middle on the row's
        top = base - fm.ascent()
        room = right - self.tx + 1
        if short:
            sw = fm.horizontalAdvance(short)
            room -= sw + MENU_SHORT_GAP // 2
            c = QColor(self.text_col)
            c.setAlphaF(c.alphaF() * MENU_DIM)
            p.setFont(opt.font)
            p.setPen(c)
            # the ink of every shortcut ends on one edge (not its advance: "1" and "T" differ)
            ink = fm.tightBoundingRect(short)
            left = A.AlignAbsolute | A.AlignLeft | A.AlignTop
            x = (r.left() + r.right() - right - ink.left()) if self.rtl else (right - ink.right())
            p.drawText(QRect(x, top, sw + 4, fm.height()), int(left), short)
        p.setFont(opt.font)
        p.setPen(self.text_col)
        mnemonic = Qt.TextFlag.TextShowMnemonic if underline else Qt.TextFlag.TextHideMnemonic
        flags = int(self.start | A.AlignTop | mnemonic)
        plain = text.replace("&&", "\0").replace("&", "").replace("\0", "&")
        if room > 0 and fm.horizontalAdvance(plain) > room:
            text = fm.elidedText(plain, Qt.TextElideMode.ElideRight, room)
            flags = int(self.start | A.AlignTop)
        p.drawText(self.vis(QRect(self.tx, top, max(0, room), fm.height())), flags, text)

    def arrow(self, p):
        """A submenu's arrow, in the column of the arrows."""
        r, cy = self.r, self.cy
        c = QColor(self.text_col)
        c.setAlphaF(c.alphaF() * 0.75)
        pen = QPen(c, 1.3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        mid = r.right() - MENU_PAD - MENU_ARROW / 2 + 0.5
        if self.rtl:
            mid = r.left() + r.right() - mid + 1
        d = -2.0 if self.rtl else 2.0
        p.drawPolyline(QPolygonF([QPointF(mid - d, cy - 4), QPointF(mid + d, cy), QPointF(mid - d, cy + 4)]))


class IkeStyle(QProxyStyle):
    """The desktop's style, with room around button texts, scrolling menus
    and a small switch in the menu entries turned on and off; where the style
    is not Breeze, Oxygen or Kvantum, I.K.E.'s own menus (1.1.25)."""

    _own = None

    def own_menus(self):
        """True where I.K.E. draws the menus itself (not Breeze, Oxygen, Kvantum; every style in Cyber QML)."""
        if cyberstyle.on():
            return True
        if self._own is None:
            from . import polish
            base = self.baseStyle()
            self._own = not polish.native_popup_style(base.name() if base is not None else "")
        return self._own

    @staticmethod
    def menu_shadow():
        from . import polish
        return polish.POPUP_SHADOW if polish.translucent_popups() else 0

    def _own_menu(self, widget):
        return _is_menu(widget) and self.own_menus()

    def polish(self, target):
        if cyberstyle.on() and isinstance(target, QWidget):
            cyberstyle.dress(target)
        if self._own_menu(target) and getattr(target, "_ike_round", None) is None:
            if self.menu_shadow():
                target.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            else:
                target.installEventFilter(self)          # X11: the corners cut (no compositor to count on)
            target.setProperty("_KDE_NET_WM_SKIP_SHADOW", True)     # its shadow is painted
        return super().polish(target)

    def unpolish(self, target):
        if _is_menu(target) and getattr(target, "_ike_round", None) is None:
            target.removeEventFilter(self)
            target.clearMask()
            target.setProperty("_KDE_NET_WM_SKIP_SHADOW", None)
        return super().unpolish(target)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Resize and _is_menu(obj) and not self.menu_shadow():
            from . import polish
            polish._rounded_mask(obj, 0)
        return False

    # --- the drawing of a menu by I.K.E.
    def _own_menu_item(self, opt, p, menu):
        """One row of a menu drawn by I.K.E.: a separator or a section's name, or the highlight, the
        check or switch, the icon, the text with its shortcut and a submenu's arrow."""
        row = _MenuRow(opt, menu)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if opt.menuItemType == QStyleOptionMenuItem.MenuItemType.Separator:
            row.separator(p)
            p.restore()
            return
        row.highlight(p)
        x = row.check(p, opt.rect.left() + MENU_PAD)
        row.icon(p, x)
        row.texts(p, self.styleHint(QStyle.StyleHint.SH_UnderlineShortcut, opt, menu))
        if opt.menuItemType == QStyleOptionMenuItem.MenuItemType.SubMenu:
            row.arrow(p)
        p.restore()

    def _own_menu_size(self, opt, size, menu):
        MT = QStyleOptionMenuItem.MenuItemType
        if opt.menuItemType == MT.Separator:
            if opt.text:
                hm = QFontMetrics(menu_header_font(opt.font))
                return QSize(menu_text_offset(opt, menu) + hm.horizontalAdvance(opt.text) + MENU_SHORT_END,
                             hm.height() + 12)
            return QSize(10, 9)
        fm = QFontMetrics(opt.font)
        width = menu_text_offset(opt, menu) + size.width()
        # QMenu adds the column of the shortcuts itself (its widest): here the room before it.
        # Asked of the menu, not of opt.reservedShortcutWidth: QMenu fills that in while it
        # measures its entries one by one (0 for those before the first shortcut, and what
        # its last measure left otherwise), so a menu measured twice came out wider or
        # narrower than its entries and they stuck out of it (1.1.30's test round)
        if "\t" in opt.text or _menu_has_shortcuts(menu):
            width += MENU_SHORT_GAP
        return QSize(width + MENU_SHORT_END, menu_row_height(fm))

    def _switch_room(self, opt, menu):
        """The room added before the entries of menu for their switches (0:
        the switch goes in the column of the tick: Fusion, and no icons)."""
        if not _is_menu(menu) or not _menu_checkable(opt, menu) or not _menu_has_switches(menu):
            return 0
        if not _menu_has_icons(opt, menu) and self.baseStyle().name().lower() == "fusion":
            return 0
        return menu_switch_size(opt.fontMetrics)[0] + 6

    def drawControl(self, element, opt, p, widget=None):
        if element == QStyle.ControlElement.CE_FocusFrame and _draws_own_focus(widget):
            return
        if element == QStyle.ControlElement.CE_PushButtonBevel and cyberstyle.on() \
                and isinstance(opt, QStyleOptionButton):     # PyQt 6.12 may hand another kind (_button_text)
            self._cyber_button(opt, p, widget)
            return
        widget = _real_widget(widget)
        if element == QStyle.ControlElement.CE_ItemViewItem and cyberstyle.marked(widget, cyberstyle.ROWS) \
                and isinstance(opt, QStyleOptionViewItem):
            opt = cyberstyle.row_option(opt)
        if element == QStyle.ControlElement.CE_MenuItem:
            opt = _menu_option(opt)
        if self._own_menu(widget):
            if element == QStyle.ControlElement.CE_MenuItem and isinstance(opt, QStyleOptionMenuItem) \
                    and opt.menuItemType in (QStyleOptionMenuItem.MenuItemType.Normal,
                                             QStyleOptionMenuItem.MenuItemType.DefaultItem,
                                             QStyleOptionMenuItem.MenuItemType.SubMenu,
                                             QStyleOptionMenuItem.MenuItemType.Separator):
                self._own_menu_item(opt, p, widget)
                return
            if element == QStyle.ControlElement.CE_MenuEmptyArea:
                return                   # the panel is painted (PE_PanelMenu)
        if element == QStyle.ControlElement.CE_MenuItem and _is_menu(widget) \
                and isinstance(opt, QStyleOptionMenuItem) and _menu_checkable(opt, widget):
            T = QStyleOptionMenuItem.MenuItemType
            if opt.menuItemType in (T.Normal, T.DefaultItem, T.SubMenu):
                room = self._switch_room(opt, widget)
                if room or opt.checkType == QStyleOptionMenuItem.CheckType.NonExclusive:
                    self._menu_item(opt, p, widget, room)
                    return
        super().drawControl(element, opt, p, widget)

    def _menu_item(self, opt, p, menu, room):
        CE, S = QStyle.ControlElement.CE_MenuItem, QStyle.StateFlag
        item = QStyleOptionMenuItem(opt)
        toggle = item.checkType == QStyleOptionMenuItem.CheckType.NonExclusive
        on = bool(item.checked)
        if toggle:                         # no tick: the switch below
            item.checkType = QStyleOptionMenuItem.CheckType.NotCheckable
            item.checked = False
        rtl = opt.direction == Qt.LayoutDirection.RightToLeft
        r = opt.rect
        sw, sh = menu_switch_size(opt.fontMetrics)
        selected = bool(opt.state & S.State_Selected) and bool(opt.state & S.State_Enabled)
        if room:
            if opt.state & S.State_Selected:
                # the highlight across the whole entry, then the entry beside the switch on it
                bg = QStyleOptionMenuItem(item)
                bg.text = ""
                bg.icon = QIcon()
                bg.menuItemType = QStyleOptionMenuItem.MenuItemType.Normal
                super().drawControl(CE, bg, p, menu)
                pal = QPalette(item.palette)
                pal.setBrush(QPalette.ColorRole.Highlight, QColor(0, 0, 0, 0))
                item.palette = pal
            item.rect = r.adjusted(0, 0, -room, 0) if rtl else r.adjusted(room, 0, 0, 0)
            super().drawControl(CE, item, p, menu)
            box = QRect(r.left() + 5, 0, sw, sh)
        else:
            super().drawControl(CE, item, p, menu)
            # Fusion's column of the tick: 4 px in, as wide as the widest icon, 21 px at least
            col = max(round(r.height() * 0.79), opt.maxIconWidth,
                      round(21 * (menu.logicalDpiX() / 96.0)))
            box = QRect(r.left() + 4 + max(0, (col - sw) // 2), 0, sw, sh)
        box.moveTop(r.top() + (r.height() - sh) // 2)
        if toggle:
            box = QStyle.visualRect(opt.direction, r, box)
            paint_switch(p, box, on, opt.palette, enabled=bool(opt.state & S.State_Enabled),
                         rtl=rtl, selected=selected)

    def _cyber_button(self, opt, p, widget):
        """A push button in Cyber QML: cyberstyle's plate (a flat one only under the pointer or pressed) and
        its menu's arrow, if it has one."""
        S = QStyle.StateFlag
        F = QStyleOptionButton.ButtonFeature
        flat = bool(opt.features & F.Flat)
        if not flat or opt.state & (S.State_MouseOver | S.State_Sunken | S.State_On):
            cyberstyle.paint_control(p, opt)
        if opt.features & F.HasMenu:
            mbi = self.pixelMetric(QStyle.PixelMetric.PM_MenuButtonIndicator, opt, widget)
            r = opt.rect
            box = QStyle.visualRect(opt.direction, r, QRect(r.right() - mbi - 2, r.top(), mbi, r.height()))
            cyberstyle.paint_arrow(p, box, opt.palette, bool(opt.state & S.State_Enabled))

    def drawComplexControl(self, control, opt, p, widget=None):
        if control == QStyle.ComplexControl.CC_ComboBox and cyberstyle.on() \
                and isinstance(opt, QStyleOptionComboBox) and not opt.editable:
            cyberstyle.paint_control(p, opt)
            arrow = self.subControlRect(control, opt, QStyle.SubControl.SC_ComboBoxArrow, widget)
            cyberstyle.paint_arrow(p, arrow, opt.palette, bool(opt.state & QStyle.StateFlag.State_Enabled))
            return
        super().drawComplexControl(control, opt, p, widget)

    def subElementRect(self, element, opt, widget=None):
        r = super().subElementRect(element, opt, widget)
        SE = QStyle.SubElement
        if element in (SE.SE_ItemViewItemText, SE.SE_ItemViewItemDecoration) \
                and cyberstyle.marked(widget, cyberstyle.LIST):
            # a drop-down list's rows start where a menu's do, not against its edge
            return QStyle.visualRect(opt.direction, opt.rect,
                                     QStyle.visualRect(opt.direction, opt.rect, r).translated(MENU_PAD, 0))
        return r

    def drawPrimitive(self, element, opt, p, widget=None):
        widget = _real_widget(widget)
        if element == QStyle.PrimitiveElement.PE_IndicatorToolBarSeparator and cyberstyle.on() \
                and isinstance(widget, QComboBox):
            cyberstyle.paint_separator(p, opt.rect.adjusted(MENU_PAD, 0, -MENU_PAD, 0), opt.palette)
            return
        if element == QStyle.PrimitiveElement.PE_PanelLineEdit and cyberstyle.on() \
                and getattr(opt, "lineWidth", 0) > 0:
            cyberstyle.paint_field(p, opt)
            return
        if element == QStyle.PrimitiveElement.PE_FrameFocusRect and cyberstyle.marked(widget, cyberstyle.ROWS):
            return                   # the chosen row's outline is its mark (Fusion filled the text's part again)
        if element == QStyle.PrimitiveElement.PE_PanelItemViewItem and cyberstyle.marked(widget, cyberstyle.ROWS):
            if opt.state & QStyle.StateFlag.State_Selected:
                cyberstyle.paint_row(p, opt.rect, opt.palette)
            return
        if self._own_menu(widget):
            PE = QStyle.PrimitiveElement
            if element == PE.PE_PanelMenu:
                from . import polish
                polish.paint_popup_panel(p, widget.rect(), widget.palette(), self.menu_shadow())
                return
            if element == PE.PE_FrameMenu:
                return
        super().drawPrimitive(element, opt, p, widget)

    def pixelMetric(self, metric, opt=None, widget=None):
        widget = _real_widget(widget)
        if metric == QStyle.PixelMetric.PM_LineEditIconSize and widget is not None and widget.property("ike_icon_size"):
            return int(widget.property("ike_icon_size"))        # the address field's own (urlbar.UrlBar.ICON)
        if self._own_menu(widget):
            PM = QStyle.PixelMetric
            if metric == PM.PM_MenuPanelWidth:
                return 1 + self.menu_shadow()
            if metric == PM.PM_MenuHMargin:
                return 3
            if metric == PM.PM_MenuVMargin:
                return 4
            if metric == PM.PM_SmallIconSize:
                return MENU_ICON
            if metric == PM.PM_SubMenuOverlap:
                # a submenu's panel 2 to 3 px from its menu's, on either side and from right
                # to left too (measured), their shadows over each other
                return 0
        v = super().pixelMetric(metric, opt, widget)
        # Qt's "Windows" style draws a menu's entries against its sides (1.1.22:
        # every widget style of an Arch desktop is measured): a little room
        if metric == QStyle.PixelMetric.PM_MenuHMargin and self.baseStyle().name().lower() == "windows":
            return max(v, 4)
        return v

    def _tall_enough(self, s, opt, widget):
        """A button at least a line of its text tall plus 2 px above and below,
        inside the larger of the style's frames (1.1.22: Kvantum and Qt's
        Windows style left a single pixel around some languages' text)."""
        PM = QStyle.PixelMetric.PM_DefaultFrameWidth
        frame = max(self.pixelMetric(PM, opt, widget), self.pixelMetric(PM, None, widget))
        fm = widget.fontMetrics() if widget is not None else opt.fontMetrics
        tall = fm.height() + 2 * frame + 4
        return QSize(s.width(), tall) if s.height() < tall else s

    def styleHint(self, hint, opt=None, widget=None, ret=None):
        if hint == QStyle.StyleHint.SH_Menu_Scrollable:
            return 1             # a menu taller than the screen scrolls (arrows at both ends)
        if cyberstyle.on() and hint == QStyle.StyleHint.SH_ComboBox_Popup:
            return 0             # a drop-down list opens under its box, its rows on cyberstyle's panel
        if cyberstyle.on() and hint == QStyle.StyleHint.SH_ComboBox_PopupFrameStyle:
            from PyQt6.QtWidgets import QFrame
            return QFrame.Shape.NoFrame.value      # the panel's edge is painted (cyberstyle.dress_list)
        if hint == QStyle.StyleHint.SH_Menu_SupportsSections and self.own_menus():
            return 1             # a section's name is drawn (Qt's Windows style drew a plain line)
        if hint == QStyle.StyleHint.SH_FormLayoutWrapPolicy:
            # a form's option goes under its name when the two do not fit side
            # by side, instead of making the page wider than its window (1.1.22:
            # GNOME's font, Adwaita Sans 11, in Tamil, Armenian, Macedonian)
            from PyQt6.QtWidgets import QFormLayout
            return QFormLayout.RowWrapPolicy.WrapLongRows.value
        return super().styleHint(hint, opt, widget, ret)

    @staticmethod
    def _button_text(opt, widget):
        """A button's text and its tool-button style, asked of the button
        itself when there is one (1.1.23). PyQt 6.12 can hand a Python method
        of a style the wrapper of an option that no longer exists, of another
        kind, found at the same address (a button's text then read as
        garbage, or a crash: seen in the tests on Arch); the widget is always
        the real one."""
        from PyQt6.QtWidgets import QAbstractButton, QToolButton
        if isinstance(widget, QAbstractButton):
            style = widget.toolButtonStyle() if isinstance(widget, QToolButton) else None
            return widget.text(), style
        if opt is None:
            return "", None
        return getattr(opt, "text", ""), getattr(opt, "toolButtonStyle", None)

    def sizeFromContents(self, kind, opt, size, widget=None):
        widget = _real_widget(widget)
        if kind == QStyle.ContentsType.CT_MenuItem:
            opt = _menu_option(opt)
        if kind == QStyle.ContentsType.CT_MenuItem and self._own_menu(widget) \
                and isinstance(opt, QStyleOptionMenuItem) and opt.menuItemType in (
                    QStyleOptionMenuItem.MenuItemType.Normal, QStyleOptionMenuItem.MenuItemType.DefaultItem,
                    QStyleOptionMenuItem.MenuItemType.SubMenu, QStyleOptionMenuItem.MenuItemType.Separator):
            return self._own_menu_size(opt, size, widget)
        s = super().sizeFromContents(kind, opt, size, widget)
        CT = QStyle.ContentsType
        if kind == CT.CT_ItemViewItem and cyberstyle.marked(widget, cyberstyle.LIST):
            return QSize(s.width(), max(s.height(), menu_row_height(opt.fontMetrics)))
        if kind not in (CT.CT_PushButton, CT.CT_ToolButton, CT.CT_MenuItem):
            return s
        text, tool_style = self._button_text(opt, widget) if kind != CT.CT_MenuItem else ("", None)
        if kind == CT.CT_PushButton and opt is not None and text:
            frame = self.pixelMetric(QStyle.PixelMetric.PM_DefaultFrameWidth, opt, widget)
            least = size.width() + 2 * (frame + TEXT_ROOM)
            if s.width() < least:
                s = QSize(least, s.height())
            # and above and below the text (1.1.22: Kvantum's default theme left
            # one pixel for a line of Persian)
            s = self._tall_enough(s, opt, widget)
        elif kind == CT.CT_MenuItem and _is_menu(widget) and isinstance(opt, QStyleOptionMenuItem) \
                and opt.menuItemType != QStyleOptionMenuItem.MenuItemType.Separator:
            room = self._switch_room(opt, widget)
            if opt.menuItemType == QStyleOptionMenuItem.MenuItemType.SubMenu:
                # 1.1.24: room between the text and the arrow of a submenu. KDE's
                # Breeze leaves 3 px or less, so the longest name of a menu without
                # shortcuts touched its arrow (1.1.24's ☰ → More → View, Tools); half a line
                # more, in every style: a menu is only wider when such a name is its longest
                room += max(4, opt.fontMetrics.height() // 2)
            if room:
                s = QSize(s.width() + room, s.height())
        elif kind == CT.CT_ToolButton and opt is not None and text and tool_style is not None:
            from PyQt6.QtCore import Qt
            if tool_style != Qt.ToolButtonStyle.ToolButtonIconOnly:
                least = size.width() + 2 * (TEXT_ROOM // 2 + 2)
                if s.width() < least:
                    s = QSize(least, s.height())
                s = self._tall_enough(s, opt, widget)
        return s


def install(qapp):
    """Put the layer over the application's style (once, before the windows open)."""
    global _style
    if isinstance(qapp.style(), IkeStyle):
        return qapp.style()
    base = QStyleFactory.create(qapp.style().name())
    if base is None:
        return None
    _style = IkeStyle(base)
    qapp.setStyle(_style)
    return _style


def cyber_theme(cyber):
    """A Cyber theme in use (cyber) or not: Cyber QML's look shows only with one (cyberstyle.follow_theme).
    When that turns the look on or off, what is already made takes it or gives it back: the menus are
    polished again (their frame, the desktop's shadow), the widgets dressed, the lists restyled."""
    from PyQt6.QtWidgets import QApplication
    if not cyberstyle.follow_theme(cyber) or not isinstance(QApplication.style(), IkeStyle):
        return
    style = QApplication.style()
    for w in QApplication.allWidgets():
        if _is_menu(w) and not w.isVisible() and w.style() is style:
            style.unpolish(w)
            style.polish(w)
        elif cyberstyle.on():
            cyberstyle.dress(w)
    cyberstyle.restyle_lists()


def screen_area(widget=None):
    """The free area of the screen a window is (or will be) on."""
    from PyQt6.QtGui import QGuiApplication
    screen = None
    while widget is not None and screen is None:
        screen = widget.screen() if widget.isWindow() or widget.parentWidget() is None else None
        widget = widget.parentWidget()
    screen = screen or QGuiApplication.primaryScreen()
    return screen.availableGeometry()


def fit_window(window, width=0, height=0, margin=40):
    """Give a window the size it asks for (at least width x height, and tall
    enough for its wrapped texts at that width), never more than the free
    area of its screen: what does not fit scrolls (1.1.21)."""
    area = screen_area(window.parentWidget() or window)
    room_w, room_h = max(240, area.width() - margin), max(180, area.height() - margin)
    lay = window.layout()
    want = lay.totalSizeHint() if lay is not None else window.sizeHint()
    w = min(max(width, want.width(), window.minimumSizeHint().width()), room_w)
    h = want.height()
    if lay is not None and lay.hasHeightForWidth():
        h = max(h, lay.totalHeightForWidth(w))
    h = min(max(height, h), room_h)
    window.resize(w, h)
    return w, h
