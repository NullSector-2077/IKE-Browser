"""Settings, history, bookmarks, downloads and clear-data dialogs."""

import sqlite3
import time
from pathlib import Path

from PyQt6.QtCore import QEvent, QRect, QRectF, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QFont, QFontMetrics, QIcon, QPainter, QPalette
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest
from PyQt6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QBoxLayout,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .config import (
    DEFAULT_ENGINES,
    DEFAULT_LISTS,
    DEFAULTS,
    DOH_PROVIDERS,
    LEVEL_NAMES,
    LEVELS,
    PERMISSION_KINDS,
    TOOLBAR_ITEMS,
)
from .i18n import T
from .uistyle import Switch, SwitchDelegate

# A language file (a pack or the list of packs) chosen or downloaded, on its
# way in (i18n.install_pack): not read or not kept (OSError), not UTF-8 JSON or
# not a pack (ValueError), JSON that is not an object (AttributeError), no
# answer from the download (TypeError, AttributeError), nested too deep to read
# (RecursionError).
_LANG_FILE_ERRORS = (OSError, ValueError, AttributeError, TypeError, RecursionError)


def _fmt_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%.0f %s" if unit == "B" else "%.1f %s") % (n, unit)
        n /= 1024.0


class _WrapLabel(QLabel):
    """The text of a check box (or a line of Settings) that wraps when the room is short, and asks
    for the width of its text on one line when there is room for it (a
    wrapped QLabel would ask for about 80 characters, whatever its text)."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)

    def sizeHint(self):
        s = super().sizeHint()
        m = self.contentsMargins()
        # measured as QLabel lays it out (scripts drawn with another font included)
        flags = Qt.TextFlag.TextWordWrap | Qt.TextFlag.TextShowMnemonic
        line = self.fontMetrics().boundingRect(QRect(0, 0, 100000, 1000), int(flags), self.text())
        one = line.width() + m.left() + m.right() + 2
        if one < s.width():
            return s
        return QSize(one, line.height() + m.top() + m.bottom())


def _wrapping(box):
    """A check box whose long text wraps instead of widening the page."""
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(4)                 # between the box and its text, on either side (right to left too)
    label = _WrapLabel(box.text())
    label.setWordWrap(True)
    label.setToolTip(box.toolTip())
    label.setBuddy(box)
    label.mousePressEvent = lambda _e: box.toggle()
    box.setText("")
    box.setAccessibleName(label.text().replace("&", ""))
    w.setProperty("ikeCheck", True)
    # the box in the middle of the first line of the text (1.1.21)
    box_h, line_h = box.sizeHint().height(), label.fontMetrics().height()
    label.setContentsMargins(0, max(0, (box_h - line_h) // 2), 0, 0)
    w.setProperty("ike_top", max(0, (box_h - line_h) // 2))
    col = QVBoxLayout()
    col.setContentsMargins(0, max(0, (line_h - box_h + 1) // 2), 0, 0)
    col.addWidget(box, 0, Qt.AlignmentFlag.AlignTop)       # no stretch: the row would grow taller
    lay.addLayout(col)
    lay.addWidget(label, 0)
    lay.addStretch(1)                 # the ⓘ of the option goes before it (_with_hint)
    return w


def _tip(text, widget):
    """A tooltip that wraps its lines at a readable width (1.1.21)."""
    from html import escape
    fm = widget.fontMetrics()
    width = max(260, min(460, fm.averageCharWidth() * 50))
    body = escape(text).replace("\n", "<br>")
    if fm.horizontalAdvance(text) <= width:
        return "<p>%s</p>" % body
    return "<table width=\"%d\"><tr><td>%s</td></tr></table>" % (width, body)


class InfoButton(QToolButton):
    """The small round ⓘ after an option (1.1.21; in 1.1.20 a grey line under
    it, which a narrow window could cut). The mouse over it shows the
    explanation as a tooltip; a click, Space or Enter shows it in a small
    window that closes with a click elsewhere or Esc. Screen readers read the
    explanation as the button's name."""

    def __init__(self, text, parent=None):
        super().__init__(parent)
        from .icons import coloured, themed
        self.setObjectName("ike_info")
        with coloured():          # Breeze's blue ⓘ, as before (1.1.38, the owner)
            self.setIcon(themed(("help-about", "dialog-information"),
                                QStyle.StandardPixmap.SP_MessageBoxInformation))
        # as tall as a line of text, so that it sits on the line of the option it explains
        side = max(16, self.fontMetrics().height())
        self.setIconSize(QSize(side - 2, side - 2))
        self.setFixedSize(side + 4, side + 2)
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.set_text(text)
        self.clicked.connect(self.show_text)

    def set_text(self, text):
        self.setProperty("ike_text", text)
        self.setToolTip(_tip(text, self))
        self.setWhatsThis(text)
        self.setAccessibleName(text)

    def text_shown(self):
        return self.property("ike_text") or ""

    def show_text(self):
        from PyQt6.QtCore import QPoint
        x = 0 if self.isRightToLeft() else self.width()
        InfoPopup(self.text_shown(), self).open_at(self.mapToGlobal(QPoint(x, self.height())))

    def keyPressEvent(self, event):
        # Enter shows the explanation; it must not reach the dialog (its default button)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            event.accept()
            self.show_text()
            return
        super().keyPressEvent(event)


class InfoPopup(QWidget):
    """The explanation an info button opens (1.1.38, the owner: in KDE's style). Before,
    Qt's own "What's this" window: pale yellow, square corners and a dark frame on every
    desktop. Now drawn as I.K.E.'s other small bubbles (the link's address, polish.LinkBubble):
    the window's colours, slightly rounded corners (Breeze's tooltips) and Breeze's thin
    separator line round it. It closes as before: a click anywhere (inside it too) or Esc.
    Screen readers read the explanation (its accessible name and the label's text)."""

    def __init__(self, text, anchor):
        super().__init__(anchor, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.NoDropShadowWindowHint)
        from html import escape
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("ike_info_popup")
        self.setAccessibleName(text)
        self.setLayoutDirection(anchor.layoutDirection())
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 7, 10, 8)
        label = QLabel(self)
        # as rich text: laid out as a paragraph, in the direction of its language
        label.setText("<p>%s</p>" % escape(text).replace("\n", "<br>"))
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setWordWrap(True)
        label.setForegroundRole(QPalette.ColorRole.WindowText)
        fm = label.fontMetrics()
        label.setMaximumWidth(max(260, min(460, fm.averageCharWidth() * 50)))
        lay.addWidget(label)
        self.label = label

    def open_at(self, pos):
        from PyQt6.QtCore import QPoint
        self.adjustSize()
        screen = QApplication.screenAt(pos) or (self.parentWidget().screen() if self.parentWidget() else None)
        if screen is not None:              # whole on the screen, as Qt's window was
            g = screen.availableGeometry()
            x = min(max(pos.x(), g.left()), g.right() - self.width())
            y = pos.y() if pos.y() + self.height() <= g.bottom() else pos.y() - self.height() - 24
            pos = QPoint(x, max(g.top(), y))
        self.move(pos)
        self.show()

    def mousePressEvent(self, event):
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)

    def paintEvent(self, _event):
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QPen

        from .polish import LINK_RADIUS, separator
        pal = self.palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(separator(pal), 1.0))
        p.setBrush(pal.color(QPalette.ColorRole.Window))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), LINK_RADIUS, LINK_RADIUS)
        p.end()


class Note(QLabel):
    """A short note or a state (the last check...) in the palette's
    placeholder colour, wrapped and shown whole (1.1.21). Where that colour
    is too pale to read on the window (KDE's Breeze light, LXQt, Qt's own:
    3.7:1 and less) it is taken a little towards the text's (1.1.22)."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self._fitting = False
        self.setObjectName("ike_note")
        self.setWordWrap(True)
        self.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self._fit_colour()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.ParentChange):
            self._fit_colour()

    def _fit_colour(self):
        if self._fitting:
            return
        from .uistyle import readable
        parent = self.parentWidget()
        src = parent.palette() if parent is not None else QApplication.palette(self)
        R, G = QPalette.ColorRole, QPalette.ColorGroup
        pal = QPalette()                # only this colour: the others come from the window
        for group in (G.Active, G.Inactive):
            # 5:1 on the window leaves 4.5:1 on a group's frame, which Fusion draws a little darker
            pal.setColor(group, R.PlaceholderText, readable(src.color(group, R.PlaceholderText),
                                                            src.color(group, R.Window),
                                                            src.color(group, R.WindowText), 5.0))
        self._fitting = True
        try:
            self.setPalette(pal)
        finally:
            self._fitting = False


def _info_row(widget, text, stretch=False):
    """widget, then the ⓘ of its explanation (and room after them unless stretch)."""
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(4)
    if isinstance(widget, QLayout):
        row.addLayout(widget, 1 if stretch else 0)
    else:
        row.addWidget(widget, 1 if stretch else 0)
    row.addWidget(InfoButton(text), 0, Qt.AlignmentFlag.AlignTop if isinstance(widget, QLabel)
                  else Qt.AlignmentFlag.AlignVCenter)
    if not stretch:
        row.addStretch(1)
    return row


def _with_hint(field, text, grow=None):
    """An option and the ⓘ of its explanation right after it (1.1.21).
    grow: the form's field growth policy (the field fills the row as the
    form would let it, the ⓘ after it)."""
    if not text:
        return field
    if isinstance(field, QCheckBox):
        field = _wrapping(field)
    if isinstance(field, QWidget) and field.property("ikeCheck"):
        lay = field.layout()
        col = QVBoxLayout()               # on the first line of the text
        col.setContentsMargins(0, max(0, (field.property("ike_top") or 0) - 1), 0, 0)
        col.addWidget(InfoButton(text), 0, Qt.AlignmentFlag.AlignTop)
        lay.insertLayout(lay.count() - 1, col)
        return field
    if isinstance(field, QBoxLayout) and field.count() and field.itemAt(field.count() - 1).spacerItem():
        # a row of buttons with room after them: the ⓘ right after the last button
        field.insertWidget(field.count() - 1, InfoButton(text), 0, Qt.AlignmentFlag.AlignVCenter)
        return field
    stretch = isinstance(field, QLayout)
    if isinstance(field, QWidget):
        policy = field.sizePolicy().horizontalPolicy()
        G = QFormLayout.FieldGrowthPolicy
        if grow == G.AllNonFixedFieldsGrow:
            stretch = policy != QSizePolicy.Policy.Fixed
        else:
            stretch = bool(policy.value & QSizePolicy.PolicyFlag.ExpandFlag.value)
    box = QWidget()
    box.setLayout(_info_row(field, text, stretch))
    return box


def _who(card, why):
    """Settings' line of who draws a thing (1.1.46): the graphics card, or the processor and why."""
    return T("Graphics card") if card else T("Processor: %s") % why


def _row(form, label, field, hint=None):
    """A row of a form: label, the option, and the ⓘ of its explanation.
    (An empty label is an empty QLabel: with "" Qt's form gives a wrapped
    text the height of its widest wrap, leaving a gap under it.)"""
    form.addRow(QLabel() if label == "" else label, _with_hint(field, hint, form.fieldGrowthPolicy()))


def fold(text):
    """A text as the Settings' search compares it (1.1.24): no "&" of a
    keyboard accelerator, no tags, small letters, accents of the Latin, Greek
    and Cyrillic letters taken off (è = e), spaces made one; other scripts
    are compared as they are written."""
    import re
    import unicodedata
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s*\(&[^&)]\)", "", text)
    text = re.sub(r"&(.)", r"\1", text)
    out = []
    for ch in unicodedata.normalize("NFKD", text.casefold()):
        if unicodedata.category(ch) == "Mn" and out and ord(out[-1]) < 0x0530:
            continue
        out.append(ch)
    return " ".join("".join(out).split())


def _texts_of(w):
    """The words a widget shows or explains (its ⓘ's explanation, a combo box's choices)."""
    if isinstance(w, InfoButton):
        return [w.text_shown()]
    if isinstance(w, QLabel):
        return [w.text()]
    if isinstance(w, QAbstractButton):
        return [w.text(), w.accessibleName()]
    if isinstance(w, QGroupBox):
        return [w.title()]
    if isinstance(w, QComboBox):
        return [w.itemText(i) for i in range(w.count())]
    if isinstance(w, QLineEdit):
        return [w.placeholderText()]
    return []


def _layout_widgets(item):
    """The widgets of a layout item, those inside its layouts too."""
    if item is None:
        return []
    if item.widget() is not None:
        return [item.widget()]
    lay = item.layout()
    if lay is None:
        return []
    out = []
    for i in range(lay.count()):
        out.extend(_layout_widgets(lay.itemAt(i)))
    return out


def _layout_holding(lay, w):
    """The layout under lay that holds w itself (None: none)."""
    if lay is None:
        return None
    if lay.indexOf(w) >= 0:
        return lay
    for i in range(lay.count()):
        found = _layout_holding(lay.itemAt(i).layout(), w)
        if found is not None:
            return found
    return None


def _search_targets(page, query):
    """What the search marks on a page: [[widgets, or a layout]], one entry per
    option found. A row of a form is one option (its name, its field and its
    ⓘ); an extension's card is one; any other text is one by itself."""
    from PyQt6 import sip
    R = QFormLayout.ItemRole
    targets, covered = [], set()

    def key(x):
        # the widget itself (1.1.30): Python's id() of a wrapper made for the
        # moment can be given again to another widget's, which then counted
        # as already seen and an option could not be found
        return sip.unwrapinstance(x)

    def words(widgets):
        found = []
        for w in widgets:
            for x in [w] + w.findChildren(QWidget):
                if key(x) in covered or not x.isVisibleTo(page):
                    continue
                covered.add(key(x))
                found.extend(_texts_of(x))
        return fold(" ".join(t for t in found if t))

    for form in page.findChildren(QFormLayout):
        for row in range(form.rowCount()):
            parts = []
            for role in (R.LabelRole, R.FieldRole, R.SpanningRole):
                parts.extend(_layout_widgets(form.itemAt(row, role)))
            parts = [w for w in parts if w.isVisibleTo(page)]
            names = [x for w in parts for x in [w] + w.findChildren(QLabel) if isinstance(x, QLabel) and x.text()]
            if len(names) > 4:
                continue        # a row of many options (the toolbar's buttons): each is marked by itself
            if parts and query in words(parts):
                targets.append(parts)
    for card in page.findChildren(QFrame, "ike_ext_card"):
        if card.isVisibleTo(page) and query in words([card]):
            targets.append([card])
    for w in page.findChildren(QWidget):
        if key(w) in covered or not w.isVisibleTo(page):
            continue
        covered.add(key(w))
        texts = [t for t in _texts_of(w) if t]
        if not texts or query not in fold(" ".join(texts)):
            continue
        if isinstance(w, InfoButton) and w.parentWidget() is not None:
            # its option: the row of widgets it stands in
            lay = _layout_holding(w.parentWidget().layout(), w)
            targets.append([lay] if lay is not None else [w])
        else:
            targets.append([w])
    return targets


class _Marks(QWidget):
    """The marks of the options found, drawn over a Settings page (1.1.24):
    the palette's highlight, light, around each one; clicks go through."""

    def __init__(self, page):
        super().__init__(page)
        self.page = page
        self.targets = []
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        page.installEventFilter(self)
        self.hide()

    def show_targets(self, targets):
        self.targets = targets
        self.setGeometry(self.page.rect())
        self.setVisible(bool(targets))
        if targets:
            self.raise_()
        self.update()

    def eventFilter(self, obj, event):
        if obj is self.page and event.type() == QEvent.Type.Resize:
            self.setGeometry(self.page.rect())
        return False

    def rects(self):
        """Where each option found is, in the page."""
        from PyQt6.QtCore import QPoint
        out = []
        for target in self.targets:
            r = QRect()
            for part in target:
                if isinstance(part, QLayout):
                    owner = part.parentWidget()
                    g = part.geometry()
                    if owner is None or g.isEmpty():
                        continue
                    g = QRect(owner.mapTo(self.page, g.topLeft()), g.size())
                elif isinstance(part, QGroupBox):
                    from PyQt6.QtWidgets import QStyleOptionGroupBox
                    opt = QStyleOptionGroupBox()
                    part.initStyleOption(opt)
                    g = part.style().subControlRect(QStyle.ComplexControl.CC_GroupBox, opt,
                                                    QStyle.SubControl.SC_GroupBoxLabel, part)
                    g = QRect(part.mapTo(self.page, g.topLeft()), g.size())
                else:
                    if not part.isVisible():
                        continue
                    g = QRect(part.mapTo(self.page, QPoint(0, 0)), part.size())
                r = g if r.isNull() else r.united(g)
            if not r.isNull():
                out.append(r.adjusted(-4, -2, 4, 2))
        return out

    def paintEvent(self, event):
        from PyQt6.QtGui import QColor, QPen
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hl = self.palette().color(QPalette.ColorRole.Highlight)
        fill, line = QColor(hl), QColor(hl)
        fill.setAlpha(40)
        line.setAlpha(170)
        p.setPen(QPen(line, 1.0))
        p.setBrush(fill)
        for r in self.rects():
            p.drawRoundedRect(r.toRectF().adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)
        p.end()


def _align_forms(page):
    """The options of every form of a page start on one line (1.1.24): the
    names of a form whose options would start sooner (inside a group box they
    start a little farther than outside, and the longest name decides) are
    given the room that brings its options to the line of the others."""
    from PyQt6.QtCore import QPoint
    forms = [f for f in page.findChildren(QFormLayout) if f.rowCount()]
    # each name in the middle of its option's height, on the side the style puts it
    align = page.style().styleHint(QStyle.StyleHint.SH_FormLayoutLabelAlignment, None, page)
    horizontal = Qt.AlignmentFlag(align) & Qt.AlignmentFlag.AlignHorizontal_Mask
    for f in forms:
        f.setLabelAlignment(horizontal | Qt.AlignmentFlag.AlignVCenter)
    if len(forms) < 2:
        return
    R = QFormLayout.ItemRole
    for w in [page] + page.findChildren(QWidget):
        w.ensurePolished()
    size = page.size()
    page.resize(2400, 1600)                 # wide enough that no row puts its option under its name
    for w in [page] + page.findChildren(QWidget):
        if w.layout() is not None:
            w.layout().activate()
    rtl = page.isRightToLeft()
    columns = []
    for f in forms:
        labels = []
        for r in range(f.rowCount()):
            item = f.itemAt(r, R.LabelRole)
            if item is not None and item.widget() is not None:
                labels.append(item.widget())
        if not labels:
            continue
        # where the names end, from the page's edge (their options start right after)
        if rtl:
            end = max(page.width() - lab.mapTo(page, QPoint(0, 0)).x() for lab in labels)
        else:
            end = max(lab.mapTo(page, QPoint(lab.width(), 0)).x() for lab in labels)
        columns.append((end, max(lab.sizeHint().width() for lab in labels), labels, f))
    page.resize(size)
    if len(columns) < 2:
        return
    line = max(end for end, _w, _labels, _f in columns)
    for end, width, labels, _f in columns:
        if 0 < line - end <= 400:           # (more: something else went wrong, left as it was)
            for lab in labels:
                lab.setMinimumWidth(width + line - end)


class _NavDelegate(QStyledItemDelegate):
    """The pages' list of Settings (1.1.30): the name of an area (Basics,
    Appearance and browsing...) drawn small, bold and dimmed above the first
    page of the area shown, in the same row, so a row is still a page."""

    AREA = Qt.ItemDataRole.UserRole + 7          # the area's name, on the first page of it shown
    ROW = 34                                     # px: a page (its 28 px icon, 3 px above and below)

    def head_height(self, font):
        return QFontMetrics(self.head_font(font)).height() + 7

    @staticmethod
    def head_font(font):
        f = QFont(font)
        f.setBold(True)
        if f.pointSizeF() > 0:
            f.setPointSizeF(f.pointSizeF() * 0.86)
        else:
            f.setPixelSize(max(9, round(f.pixelSize() * 0.86)))
        return f

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        h = max(self.ROW, s.height())
        if index.data(self.AREA):
            h += self.head_height(option.font)
        return QSize(s.width(), h)

    def paint(self, painter, option, index):
        area = index.data(self.AREA)
        if not area:
            super().paint(painter, option, index)
            return
        head = self.head_height(option.font)
        r = QRect(option.rect.left() + 6, option.rect.top(), option.rect.width() - 12, head - 2)
        painter.save()
        painter.setFont(self.head_font(option.font))
        colour = option.palette.color(QPalette.ColorRole.WindowText)
        colour.setAlphaF(0.62)
        painter.setPen(colour)
        flags = Qt.AlignmentFlag.AlignBottom | (Qt.AlignmentFlag.AlignRight if option.direction
                                                 == Qt.LayoutDirection.RightToLeft else Qt.AlignmentFlag.AlignLeft)
        painter.drawText(r, flags, painter.fontMetrics().elidedText(area, Qt.TextElideMode.ElideRight, r.width()))
        painter.restore()
        opt = QStyleOptionViewItem(option)
        opt.rect = option.rect.adjusted(0, head, 0, 0)
        super().paint(painter, opt, index)


class _SettingsNav(QListWidget):
    """The pages' list of Settings with a thin accent bar beside the page in view, gliding to the
    next one (the owner's choice B of the effects study): the vertical tabs' own mark
    (polish.MarkGlide), on the side the rows start from, beside the page's row and never beside
    the name of its area drawn above it (_NavDelegate)."""

    def __init__(self, parent, config):
        super().__init__(parent)
        from . import polish
        self.mark = polish.MarkGlide(self.viewport(), config, self._mark_target, name="settings_mark")
        self.currentRowChanged.connect(self.mark.current_changed)

    def _mark_target(self):
        item = self.currentItem()
        if item is None or item.isHidden():
            return None
        r = self.visualItemRect(item)
        if r.isEmpty():
            return None
        delegate = self.itemDelegate()
        if item.data(_NavDelegate.AREA) and isinstance(delegate, _NavDelegate):
            r.setTop(r.top() + delegate.head_height(self.font()))
        inset = min(8, r.height() // 4)
        x = r.right() - 4 if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else r.left() + 2
        return QRectF(x, r.top() + inset, 3, r.height() - 2 * inset)

    def paintEvent(self, event):
        super().paintEvent(event)
        self.mark.paint_on(self.viewport())


class SettingsDialog(QDialog):
    """I.K.E.'s Settings: a list of entries in areas on one side, the page of the entry chosen on the
    other; an entry made of several pages shows them as tabs (1.1.48: Protection)."""
    WIDE_COMBO = 300      # px: a combo box with an entry wider than this is narrowed (_narrow)
    # 1.1.48 (the owner's scheme, after a study of how the most widespread browsers order theirs):
    # twelve entries in four areas, each area with its name in the list (area_names). The names of
    # the entries and pages are what open_settings(page) takes. (key, its entries)
    AREAS = (("basics", ("general", "language")),
             ("browsing", ("appearance", "newtab", "search", "sites", "tabs")),
             ("privacy", ("protection",)),
             ("system", ("downloads", "updates", "system", "extensions")))
    ENTRIES = [e for _k, entries in AREAS for e in entries]
    # an entry made of several pages, shown as tabs of its page: {entry: its pages, in order}
    SECTIONS = {"protection": ("level", "blocker", "privacy", "passwords", "permissions")}
    # every page, in the order of the list (an entry's own page, or its tabs); SECTIONS.get as
    # map's function: a class's names cannot be read inside a comprehension of its body
    PAGES = [p for pages in map(SECTIONS.get, ENTRIES, [(e,) for e in ENTRIES]) for p in pages]
    # the names of earlier versions, and other words for a page, still open it; an extension's name
    # opens the page that holds its switch
    ALIASES = {"components": "extensions", "userscripts": "extensions", "translation": "language",
               "toolbar": "appearance", "dark": "extensions", "media": "sites", "adblock": "blocker",
               "filters": "blocker", "cookies": "privacy", "desktop": "system", "performance": "system",
               "consent": "extensions", "videoads": "blocker", "containers": "privacy", "weather": "newtab",
               "translate": "language", "plasma": "system", "split": "tabs", "pip": "sites",
               "watcher": "sites", "resources": "sites", "commandbar": "general", "autoscroll": "general",
               "middleclick": "general"}
    # the extensions with a card of their own on the page Extensions; every other extension's switch
    # is on the page where its feature is used (_ext_row)
    EXTENSION_CARDS = ("dark", "consent", "userscripts")

    @staticmethod
    def page_names():
        """{entry or page: its name in the list or on its tab} (also used by the command bar)."""
        return {"general": T("General"), "language": T("Language and translation"),
                "appearance": T("Appearance"), "newtab": T("New tab page"), "search": T("Search"),
                "sites": T("Web pages"), "tabs": T("Tabs and windows"),
                "protection": T("Protection"), "level": T("Level"), "blocker": T("Ads and trackers"),
                "privacy": T("Privacy and data"), "passwords": T("Passwords"),
                "permissions": T("Site permissions"),
                "downloads": T("Downloads"), "updates": T("Updates"), "system": T("System"),
                "extensions": T("Extensions")}

    @classmethod
    def area_names(cls):
        """{area: its name} (1.1.30)."""
        names = {"basics": T("Basics"), "browsing": T("Appearance and browsing"),
                 "privacy": T("Privacy and security"), "system": T("System and extensions")}
        return {key: names[key] for key, _p in cls.AREAS}

    @classmethod
    def area_of(cls, entry):
        return next(key for key, entries in cls.AREAS if entry in entries)

    @classmethod
    def pages_of(cls, entry):
        """The pages of an entry of the list: its tabs, or its own page."""
        return cls.SECTIONS.get(entry, (entry,))

    @classmethod
    def entry_of(cls, page):
        """The entry of the list that shows a page."""
        return next(e for e in cls.ENTRIES if page in cls.pages_of(e))

    def __init__(self, app, parent=None, page=None):
        super().__init__(parent)
        self.app = app
        self.cfg = app.config
        self.setWindowTitle(T("Settings") + " — I.K.E.")
        from .uistyle import fit_window
        fit_window(self, 1100, 720)  # room for a scroll bar beside the widest page; never past the screen
        from PyQt6.QtWidgets import QStackedWidget

        from .icons import themed
        lay = QVBoxLayout(self)
        body = QHBoxLayout()
        lay.addLayout(body, 1)
        self.nav = _SettingsNav(self, self.cfg)
        self.nav.setObjectName("settingsNav")
        # 1.1.30, the owner: the pages' icons larger, 28 px (sharp on any
        # scale: drawn by the icon theme at the screen's own size)
        self.nav.setIconSize(QSize(28, 28))
        self.nav.setSpacing(0)
        self._nav_delegate = _NavDelegate(self.nav)
        self.nav.setItemDelegate(self._nav_delegate)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.stack = QStackedWidget(self)
        # 1.1.24: a search field on top of the pages' list: it keeps the pages
        # that have the words typed and marks the options that have them
        side = QVBoxLayout()
        side.setContentsMargins(0, 0, 0, 0)
        self.search = QLineEdit(self)
        self.search.setObjectName("ike_settings_search")
        self.search.setPlaceholderText(T("Find a setting"))
        self.search.setClearButtonEnabled(True)
        self.search.addAction(themed(("edit-find", "system-search"), QStyle.StandardPixmap.SP_FileDialogContentsView),
                              QLineEdit.ActionPosition.LeadingPosition)
        self.search.installEventFilter(self)
        self.search_none = Note(T("No setting found"))
        self.search_none.setObjectName("ike_settings_none")
        self.search_none.hide()
        side.addWidget(self.search)
        side.addWidget(self.nav, 1)
        side.addWidget(self.search_none)
        body.addLayout(side)
        pages = QVBoxLayout()
        pages.setSpacing(0)
        body.addLayout(pages, 1)
        self._marks = {}
        self.ext_switch = {}             # extension: its switch, where its feature is used (_ext_row)
        self._build_pages(pages)
        self.search.setFixedWidth(self.nav.width())
        self.search_none.setFixedWidth(self.nav.width())
        self.search.textChanged.connect(self.find_options)
        from PyQt6.QtGui import QKeySequence, QShortcut
        QShortcut(QKeySequence(QKeySequence.StandardKey.Find), self, self.search.setFocus)
        for combo in self.findChildren(QComboBox):
            # any combo box whose longest entry would widen its page is narrowed
            # (1.1.22: in Tamil with KDE's Breeze the dark-mode one needed
            # sideways scrolling); its open list still shows every entry whole
            if not combo.property("ike_elides") and not combo.isEditable() and combo.count():
                fm = combo.fontMetrics()           # the entries themselves: the box's own size
                longest = max(fm.horizontalAdvance(combo.itemText(i)) for i in range(combo.count()))
                if longest > self.WIDE_COMBO:      # depends on the style, known only once shown
                    self._narrow(combo)
            if combo.property("ike_elides"):
                self._whole_list(combo)
        self.nav.currentRowChanged.connect(self._entry_chosen)
        self.show_page(page)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                              | QDialogButtonBox.StandardButton.Apply
                              | QDialogButtonBox.StandardButton.Cancel, self)
        bb.accepted.connect(lambda: (self.apply(), self.accept()))
        bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        lay.addWidget(bb)

    def _build_pages(self, column):
        """The list's entries, the tabs of an entry made of several pages, and every page, each in
        its own scrolling area of the stack (in the order of PAGES), in column."""
        from PyQt6.QtWidgets import QScrollArea

        from .icons import coloured, themed
        names = self.page_names()
        sections = self._sections()
        areas = self.area_names()
        widest = 0
        for key in self.ENTRIES:
            _build, icons, about = sections[key]
            with coloured():              # the one list that keeps Breeze's coloured icons (1.1.38)
                item = QListWidgetItem(themed(icons), names[key])
            item.setToolTip(about)
            item.setData(Qt.ItemDataRole.AccessibleDescriptionRole, areas[self.area_of(key)] + ": " + about)
            self.nav.addItem(item)
            widest = max(widest, self.nav.fontMetrics().horizontalAdvance(names[key]))
        self._bars = {entry: self._section_bar(pages, names, sections) for entry, pages in self.SECTIONS.items()}
        for bar in self._bars.values():
            column.addWidget(bar)
        column.addWidget(self.stack, 1)
        for key in self.PAGES:
            build, _icons, about = sections[key]
            area = QScrollArea(self)          # a long page scrolls instead of stretching the window
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.Shape.NoFrame)
            page_widget = self._page(names[key], about, build())
            _align_forms(page_widget)
            area.setWidget(page_widget)
            self.stack.addWidget(area)
        head = QFontMetrics(_NavDelegate.head_font(self.nav.font()))
        widest_area = max(head.horizontalAdvance(n) for n in areas.values())
        self.nav.setFixedWidth(max(widest + 28 + 46, widest_area + 30))
        self._mark_areas()

    def _section_bar(self, pages, names, sections):
        """The tabs of an entry made of several pages (1.1.48, Protection's five), above its pages;
        shown while the entry is."""
        from PyQt6.QtWidgets import QTabBar

        from .icons import coloured, themed
        bar = QTabBar(self)
        bar.setObjectName("ike_settings_sections")
        bar.setDocumentMode(True)
        bar.setExpanding(False)
        for key in pages:
            with coloured():
                i = bar.addTab(themed(sections[key][1]), names[key])
            bar.setTabData(i, key)
            bar.setTabToolTip(i, sections[key][2])
        bar.currentChanged.connect(lambda i, b=bar: self._section_chosen(b, i))
        bar.hide()
        return bar

    def _sections(self):
        """{entry or page: (its builder, icon names, what it holds in one sentence)}."""
        from .ikeextensions import BY_ID
        return {
            "general": (self._general, ("configure", "preferences-system"),
                        T("What I.K.E. opens when it starts, your home page, how links of other programs "
                          "open, mouse gestures, the command bar and automatic scrolling.")),
            "language": (self._language, ("preferences-desktop-locale", "globe"),
                         T("The language of I.K.E., the languages websites are asked for, and the "
                           "translation of pages.")),
            "appearance": (self._appearance, ("preferences-desktop-theme", "preferences-desktop"),
                           T("Colours and icons of I.K.E., the window's bars and the toolbar's buttons.")),
            "newtab": (self._newtab_page, ("tab-new", "document-new"),
                       T("What the page of a new tab shows: tiles, clock, weather and a photo.")),
            "search": (self._search, ("edit-find", "system-search"),
                       T("The search engines of the address bar and of the new tab page.")),
            "sites": (self._sites, ("internet-web-browser", "applications-internet", "text-html", "view-readermode"),
                      T("How pages are shown: their size, sound and videos, the pages you watch for "
                        "changes and what each site uses.")),
            "tabs": (self._tabs, ("tab-duplicate", "window-duplicate", "tab-new"),
                     T("Where the tabs are, split view, and how windows open.")),
            "protection": (None, ("security-high", "preferences-security"),
                           T("How much I.K.E. protects you: the level, what it blocks, your data, your "
                             "passwords and what sites may use.")),
            "level": (self._level, ("security-high", "preferences-security"),
                      T("How much I.K.E. protects you: the level, the connections and the warnings.")),
            "blocker": (self._blocker, ("preferences-web-browser-adblock", "edit-delete-shred", "process-stop",
                                     "security-medium"),
                        T("The ad and tracker blocker, its filter lists, your own rules and the ads "
                          "inside videos.")),
            "privacy": (self._privacy, ("preferences-web-browser-cookies", "view-private", "preferences-system-privacy"),
                        T("Encrypted DNS, containers and the data kept on this computer.")),
            # the icon theme's own picture of a password (the owner: "non uscire dal tema")
            "passwords": (self._passwords, ("dialog-password", "password-copy", "object-locked"),
                          T(BY_ID["passwords"].description)),
            # a camera, the first thing a site asks for (1.1.45, the owner: not the padlock of Passwords)
            "permissions": (self._permissions, ("camera-web", "camera-photo"),
                            T("What sites may use: camera, microphone, location, notifications and more.")),
            "downloads": (self._downloads, ("download", "folder-download"),
                          T("Where downloaded files are saved.")),
            "updates": (self._updates, ("system-software-update", "view-refresh"),
                        T("Checked once a day. Every update is verified with a digital signature before "
                          "it is installed.")),
            "system": (self._system, ("computer", "preferences-system", "window-new"),
                       T("How I.K.E. works with your computer: the desktop, speed and memory.")),
            "extensions": (self._extensions, ("preferences-plugin", "application-x-addon"),
                           T("Dark mode for pages, cookie banners, your user scripts and extensions in "
                             "Chrome format.")),
        }

    def show_page(self, page):
        """Go to an entry or a page by its name (an earlier version's name too, another word for it,
        an extension's name); an entry made of several pages opens on the first; unknown: the first."""
        page = self.pages_of(self.ALIASES.get(page, page))[0]
        page = page if page in self.PAGES else self.PAGES[0]
        entry = self.entry_of(page)
        bar = self._bars.get(entry)
        if bar is not None:
            bar.setCurrentIndex(self.pages_of(entry).index(page))
        row = self.ENTRIES.index(entry)
        if self.nav.currentRow() != row:
            self.nav.setCurrentRow(row)
        else:
            self._entry_chosen(row)

    def _entry_chosen(self, row):
        """An entry of the list chosen: its page, or the page of the tab chosen in it."""
        entry = self.ENTRIES[row]
        for key, bar in self._bars.items():
            bar.setVisible(key == entry)
        bar = self._bars.get(entry)
        self._show_page(self.PAGES.index(bar.tabData(bar.currentIndex()) if bar is not None else entry))

    def _section_chosen(self, bar, index):
        """A tab of an entry made of several pages chosen (a click, or the search hiding the tab in
        view): its page, while that entry is the one in view."""
        if index >= 0 and self._bars.get(self.ENTRIES[self.nav.currentRow()]) is bar:
            self._show_page(self.PAGES.index(bar.tabData(index)))

    @staticmethod
    def _page(title, about, content):
        """A page: its name, one sentence saying what it holds, then its options."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 6, 12, 6)
        head = QLabel(title)
        head.setObjectName("ike_page_title")
        f = head.font()
        f.setBold(True)
        if f.pointSizeF() > 0:
            f.setPointSizeF(f.pointSizeF() * 1.3)
        head.setFont(f)
        lay.addWidget(head)
        if content.layout() is not None:
            content.layout().setContentsMargins(0, 4, 0, 0)
        sub = Note(about)
        sub.setObjectName("ike_page_about")
        lay.addWidget(sub)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        lay.addWidget(line)
        lay.addWidget(content, 1)
        return w

    @staticmethod
    def _group(title):
        """A titled box of options inside a page, and its form."""
        box = QGroupBox(title)
        form = QFormLayout(box)
        return box, form

    def _show_page(self, row):
        """Another page of the Settings: it comes in with a short fade (polish.py)."""
        from . import effects, polish
        if (row != self.stack.currentIndex() and self.isVisible()
                and polish.part("settings_fade")):
            effects.cross_fade([self.stack], self.cfg, ms=150)
        self.stack.setCurrentIndex(row)
        marks = self._marks.get(row)
        if marks is not None and marks.targets:
            QTimer.singleShot(0, lambda m=marks, r=row: self._reveal(r, m))

    def done(self, result):
        """Closed: the window and its pages are freed (1.1.48: about 17 MiB that stayed until Settings
        was opened again)."""
        super().done(result)
        self.deleteLater()

    # --- the search field (1.1.24) ------------------------------------
    def eventFilter(self, obj, event):
        # Esc in the search field empties it first; once empty, Esc closes the window as usual
        if obj is self.search and event.type() == QEvent.Type.KeyPress \
                and event.key() == Qt.Key.Key_Escape and self.search.text():
            self.search.clear()
            return True
        return super().eventFilter(obj, event)

    def find_options(self, text=None):
        """Keep the entries and tabs whose pages have the words typed (in their names, options,
        explanations or choices) and mark those options; nothing typed: all.
        Returns {page: number of options found}."""
        query = fold(self.search.text() if text is None else text)
        names, areas = self.page_names(), self.area_names()
        found = {}
        for row, key in enumerate(self.PAGES):
            page = self.stack.widget(row).widget()
            targets = _search_targets(page, query) if query else []
            entry = self.entry_of(key)
            in_name = bool(query) and any(query in fold(n) for n in (names[key], names[entry],
                                                                     areas[self.area_of(entry)]))
            marks = self._marks.get(row)
            if marks is None and targets:
                marks = self._marks[row] = _Marks(page)
            if marks is not None:
                marks.show_targets(targets)
            if targets or in_name:
                found[key] = len(targets)
        nothing = bool(query) and not found
        shown = set(found) if query and not nothing else set(self.PAGES)
        for row, entry in enumerate(self.ENTRIES):
            self.nav.item(row).setHidden(not shown.intersection(self.pages_of(entry)))
        for bar in self._bars.values():
            for i in range(bar.count()):
                bar.setTabVisible(i, bar.tabData(i) in shown)
        self._mark_areas()
        self.search_none.setVisible(nothing)
        if found and self.PAGES[self.stack.currentIndex()] not in found:
            self.show_page(next(p for p in self.PAGES if p in found))
        elif found:
            self._show_page(self.stack.currentIndex())
        return found

    def _mark_areas(self):
        """Each area's name over the first of its entries the list shows."""
        names = self.area_names()
        seen = set()
        for row, key in enumerate(self.ENTRIES):
            item = self.nav.item(row)
            area = self.area_of(key)
            first = not item.isHidden() and area not in seen
            if first:
                seen.add(area)
            want = names[area] if first else None
            if item.data(_NavDelegate.AREA) != want:
                item.setData(_NavDelegate.AREA, want)
        self.nav.doItemsLayout()

    def _reveal(self, row, marks):
        """Scroll the page to its first option found."""
        if not marks.targets or self.stack.currentIndex() != row:
            return
        area = self.stack.widget(row)
        r = marks.rects()
        if r:
            top = min(x.top() for x in r)
            bar = area.verticalScrollBar()
            if top < bar.value() or top > bar.value() + area.viewport().height() - 40:
                bar.setValue(max(0, top - 20))

    # --- pages -------------------------------------------------------
    def _general(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        f = QFormLayout()
        lay.addLayout(f)
        self.startup = QComboBox()
        for key, label in (("restore", T("Restore the previous session")),
                           ("home", T("Open the home page")),
                           ("newtab", T("Open a new tab"))):
            self.startup.addItem(label, key)
        self.startup.setCurrentIndex(max(0, self.startup.findData(self.cfg["startup"])))
        self.lazy = Switch(T("Load restored tabs only when they are opened (faster start)"))
        self.lazy.setChecked(bool(self.cfg["lazy_restore"]))
        self.homepage = QLineEdit(self.cfg["homepage"])
        self.homepage.setPlaceholderText("ike:newtab")
        default_btn = QPushButton(T("Make I.K.E. the default browser"))
        default_btn.clicked.connect(self._make_default)
        from .mailto import SERVICES
        self.mail = QComboBox()
        self.mail.addItem(T("Ask each time"), "ask")
        for key, name in SERVICES:
            self.mail.addItem(name, key)
        self.mail.addItem(T("The computer's mail program"), "system")
        self.mail.setCurrentIndex(max(0, self.mail.findData(self.cfg["mail_handler"])))
        _row(f, T("At startup"), self.startup, T("What I.K.E. shows when it starts."))
        _row(f, "", _wrapping(self.lazy),
             T("Tabs of the last session wait until you open them: I.K.E. starts sooner and uses "
               "less memory."))
        _row(f, T("Home page"), self.homepage,
             T("The page of the Home button. ike:newtab is the new tab page."))
        _row(f, "", default_btn, T("Links opened in other programs will open in I.K.E."))
        _row(f, T("Email links"), self.mail, T("What happens when you click an email address on a page."))
        box, g = self._group(T("Browsing"))
        self.gestures = Switch(T("Mouse gestures: hold the right button and draw ← back, → forward, "
                                    "↑ reload, ↓→ close the tab"))
        self.gestures.setChecked(bool(self.cfg["mouse_gestures"]))
        _row(g, "", _wrapping(self.gestures), T("A right click without moving the mouse still opens the menu."))
        for ext_id in ("autoscroll", "middleclick", "commandbar"):       # (1.1.48: from I.K.E. extensions)
            self._ext_row(g, ext_id)
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _language(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(0, 0, 0, 0)
        self.language = QComboBox()
        self._fill_languages()
        lang_row = QHBoxLayout()
        lang_file = QPushButton(T("Install language from file…"))
        lang_net = QPushButton(T("Download languages…"))
        lang_file.clicked.connect(self._lang_from_file)
        lang_net.clicked.connect(self._lang_download)
        lang_row.addWidget(lang_file)
        lang_row.addWidget(lang_net)
        lang_row.addStretch(1)
        self.language.setCurrentIndex(max(0, self.language.findData(self.cfg["language"])))
        self.accept_lang = QLineEdit(self.cfg["accept_language"])
        from .config import system_accept_language
        self.accept_lang.setPlaceholderText(system_accept_language())      # empty: the system's (1.1.18)
        self.accept_lang.setToolTip(T("Languages requested from websites, in order of preference"))
        _row(f, T("Interface language"), self.language,
             T("Changing the interface language takes effect after a restart."))
        _row(f, "", lang_row, T("More languages: a language pack from a file, or from I.K.E.'s list."))
        _row(f, T("Languages for websites"), self.accept_lang,
             T("Sites use it to choose the language of their pages. Empty: the languages of your system."))
        # spell checking while typing (spelling.py)
        from . import spelling
        box, g = self._group(T("Spelling"))
        self.spellcheck = Switch(T("Check spelling while typing"))
        self.spellcheck.setChecked(bool(self.cfg.get("spellcheck", True)))
        found = spelling.installed()
        in_use = spelling.choose(found, spelling.wanted_languages(),
                                 [str(x) for x in (self.cfg.get("spellcheck_langs") or [])])
        if in_use:
            note = T("Dictionaries in use: %s. Checked on this computer: nothing you type is sent "
                     "anywhere.") % ", ".join(in_use)
        else:
            note = T("No dictionary is installed. Install the one of your language with pacman, "
                     "for example hunspell-it or hunspell-en_us, then restart I.K.E.")
        self.spell_note = note
        _row(g, "", _wrapping(self.spellcheck), note)
        f.addRow(box)
        # (1.1.30: the translation of pages, here from System)
        box, g = self._group(T("Translation"))
        self._ext_row(g, "translate")
        self._translation_models(g)
        self._translation_exclusions(g)
        f.addRow(box)
        return w

    def _translation_models(self, form):
        from .translatehw import chosen_tier
        from .translatemodels import ModelStore

        # 1.1.42 (the owner's choice): fast or quality models, for the languages that have both
        self.translation_tier = QComboBox()
        self.translation_tier.setObjectName("ike_translation_tier")
        self.translation_tier.addItem(T("Fast"), "fast")
        self.translation_tier.addItem(T("Quality"), "quality")
        self.translation_tier.setCurrentIndex(max(0, self.translation_tier.findData(chosen_tier(self.cfg))))
        _row(form, T("Translation models"), self.translation_tier,
             T("Quality: larger models that translate better but more slowly, where a language has one; "
               "the others use the fast model."))
        self._translation_model_store = ModelStore()
        self.translation_models = QTreeWidget()
        self.translation_models.setObjectName("ike_translation_models")
        self.translation_models.setAccessibleName(T("Installed translation models"))
        self.translation_models.setHeaderLabels([T("Model"), T("Size"), T("Licence"), T("Tier")])
        self.translation_models.setRootIsDecorated(False)
        self.translation_models.setUniformRowHeights(True)
        self.translation_models.setMinimumHeight(100)
        header = self.translation_models.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        # made with their text, like every Note: one made empty and filled later kept the height of
        # one line in the form where its text wraps (Arch Linux's Qt), and the text was cut; and the
        # whole width of the field (the credits too), so a short text does not wrap at all
        self.translation_models_status = Note(T("No translation models installed."))
        self.translation_disk_usage = Note(T("Disk used: %s") % _fmt_size(0))
        credits = (Note(T("I.K.E. Translation Engine · powered by CTranslate2") + " (MIT)"),
                   Note("SentencePiece · oneDNN (Apache-2.0)"))
        for note in (self.translation_models_status, self.translation_disk_usage, *credits):
            note.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.remove_translation_model = QPushButton(T("Remove selected"))
        self.translation_models.itemSelectionChanged.connect(self._translation_model_selected)
        self.remove_translation_model.clicked.connect(self._remove_translation_model)
        _row(form, T("Installed translation models"), self.translation_models)
        _row(form, "", self.translation_models_status)
        _row(form, "", self.remove_translation_model)
        _row(form, "", self.translation_disk_usage)
        for note in credits:
            _row(form, "", note)
        self._refresh_translation_models()

    def _refresh_translation_models(self):
        from .translatehw import MODEL_FILES, load_catalog
        from .translatepanel import language_name

        self.translation_models.clear()
        try:
            models = self._translation_model_store.installed_models()
            usage = self._translation_model_store.disk_usage()
        except (OSError, ValueError):
            self.translation_models_status.setText(T("Could not read the local translation models."))
            self.translation_models_status.show()
            return
        self.translation_disk_usage.setText(T("Disk used: %s") % _fmt_size(usage))
        tiers = {"fast": T("Fast"), "quality": T("Quality")}
        try:
            catalog = {model["id"]: model for model in load_catalog()["models"]}
        except (OSError, ValueError):
            catalog = {}
        self.translation_models_status.setText(T("No translation models installed."))
        self.translation_models_status.setVisible(not models)
        for model_id, path in models.items():
            model = catalog.get(model_id)
            if model is not None:
                src, dst = (language_name(model[key]) or model[key] for key in ("source", "target"))
                name = "%s → %s (%s)" % (src, dst, model_id.split("/", 1)[1])
                licence = model["licence"]
            else:
                name, licence = model_id, T("Licence not listed in this catalog")
            try:
                size = sum(file.stat().st_size for file in path.iterdir() if file.name in MODEL_FILES)
            except OSError:
                continue                     # another window removed the model
            tier = tiers.get(model["tier"], "") if model is not None else ""
            item = QTreeWidgetItem([name, _fmt_size(size), licence, tier])
            item.setData(0, Qt.ItemDataRole.UserRole, model_id)
            if model is not None:
                item.setToolTip(2, _tip(model["attribution"], self.translation_models))
            self.translation_models.addTopLevelItem(item)
        self._translation_model_selected()

    def _translation_model_selected(self):
        self.remove_translation_model.setEnabled(bool(self.translation_models.selectedItems())
                                                 and not getattr(self.parent(), "private", False))

    def _remove_translation_model(self):
        chosen = self.translation_models.selectedItems()
        if not chosen or getattr(self.parent(), "private", False):
            return
        try:
            self._translation_model_store.remove_model(chosen[0].data(0, Qt.ItemDataRole.UserRole))
        except (OSError, ValueError):
            self.translation_models_status.setText(T("Could not remove the translation model."))
            self.translation_models_status.show()
            return
        self._refresh_translation_models()

    def _translation_exclusions(self, form):
        from .translatepanel import languages

        self.translation_exclusions = QListWidget()
        self.translation_exclusions.setAccessibleName(T("Excluded sites and languages"))
        self.translation_exclusions.setMaximumHeight(120)
        self.remove_translation_exclusion = QPushButton(T("Remove selected"))
        self.translation_exclusions.itemSelectionChanged.connect(self._translation_exclusion_selected)
        self.remove_translation_exclusion.clicked.connect(self._remove_translation_exclusion)
        self.translation_exclude_language = QComboBox()
        self.translation_exclude_language.setAccessibleName(T("Language"))
        for code, name in languages():
            self.translation_exclude_language.addItem(name, code)
        exclude = QPushButton(T("Never offer this language"))
        exclude.clicked.connect(self._add_translation_exclusion)
        choices = QWidget()
        row = QHBoxLayout(choices)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.translation_exclude_language, 1)
        row.addWidget(exclude)
        choices.setEnabled(not getattr(self.parent(), "private", False))
        _row(form, T("Excluded sites and languages"), self.translation_exclusions)
        _row(form, "", self.remove_translation_exclusion)
        _row(form, "", choices)
        self._refresh_translation_exclusions()

    def _refresh_translation_exclusions(self):
        from .translate import preferences
        from .translatepanel import language_name

        self.translation_exclusions.clear()
        for key in ("translate_never_sites", "translate_never_languages"):
            for value in sorted(preferences(self.cfg, key)):
                name = (language_name(value) or value) if key == "translate_never_languages" else value
                item = QListWidgetItem(name)
                item.setData(Qt.ItemDataRole.UserRole, (key, value))
                self.translation_exclusions.addItem(item)
        self._translation_exclusion_selected()

    def _translation_exclusion_selected(self):
        self.remove_translation_exclusion.setEnabled(self.translation_exclusions.currentItem() is not None
                                                     and not getattr(self.parent(), "private", False))

    def _remove_translation_exclusion(self):
        selected = self.translation_exclusions.currentItem()
        if selected is not None:
            key, value = selected.data(Qt.ItemDataRole.UserRole)
            self._set_translation_exclusion(key, value, False)

    def _add_translation_exclusion(self):
        from .translate import language_code

        language = language_code(self.translation_exclude_language.currentData())
        self._set_translation_exclusion("translate_never_languages", language, True)

    def _set_translation_exclusion(self, key, value, on):
        if getattr(self.parent(), "private", False):
            return
        from .translate import set_preference

        set_preference(self.cfg, key, value, on)
        self.cfg.save()
        self.parent().refresh_translation_offers()
        self._refresh_translation_exclusions()

    def _system(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        box, f = self._group(T("Desktop integration"))
        self._ext_row(f, "plasma")
        self.di = {}
        desktop = (
            ("di_media", T("Media controls: the media widget, the lock screen and the media keys "
                           "control the tab playing sound")),
            ("di_downloads", T("Show downloads in Plasma’s notifications")),
            ("di_krunner", T("Find open tabs and bookmarks with KRunner")),
            ("di_kdeconnect", T("“Send to device” with KDE Connect")))
        for key, label in desktop:
            c = Switch(label)
            c.setChecked(bool(self.cfg[key]))
            self.di[key] = c
            _row(f, "", _wrapping(c))
        # the note of the whole box, across its width (1.1.24: in the options'
        # column, set on one line with the other boxes', it could need three
        # lines, GNOME's font in Filipino, and Qt's form gave it two)
        f.addRow(Note(T("For KDE Plasma. All of it is off while the “Plasma integration” extension is off.")))
        lay.addWidget(box)
        box, f = self._group(T("Speed and memory"))
        self.smooth = Switch(T("Smooth scrolling of pages (after a restart)"))
        self.smooth.setChecked(bool(self.cfg["smooth_scrolling"]))
        _row(f, "", self.smooth, T("Pages glide when you scroll with the wheel or the keys."))
        self.sleep = QSpinBox()
        self.sleep.setRange(0, 600)
        self.sleep.setSuffix(" min")
        self.sleep.setSpecialValueText(T("Never"))
        self.sleep.setValue(int(self.cfg["tab_sleep_minutes"]))
        _row(f, T("Suspend inactive tabs after"), self.sleep,
             T("Background tabs unused for this long are suspended to free memory"))
        # battery saver (1.1.24, battery.py): off by default
        self.battery_saver = Switch(T("Battery saver"))
        self.battery_saver.setChecked(bool(self.cfg["battery_saver"]))
        _row(f, "", self.battery_saver, T("On battery, background tabs pause after a minute and the "
                                          "interface's animations and tab pictures stop."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _updates(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        box, f = self._group(T("I.K.E. updates"))
        self.upd = QComboBox()
        for key, label in (("auto", T("Install automatically")), ("ask", T("Ask before installing")),
                           ("off", T("Do not check"))):
            self.upd.addItem(label, key)
        self.upd.setCurrentIndex(max(0, self.upd.findData(self.cfg["app_updates"])))
        self.channel = QComboBox()
        self.channel.addItem(T("Stable"), "stable")
        self.channel.addItem(T("Experimental (beta)"), "beta")
        self.channel.setCurrentIndex(max(0, self.channel.findData(self.cfg["update_channel"])))
        f.addRow(T("New versions"), self.upd)
        _row(f, T("Update channel"), self.channel,
             T("Experimental: new versions sooner, with a higher chance of problems."))
        check = QPushButton(T("Check now"))
        check.setIcon(QIcon.fromTheme("system-software-update"))
        check.clicked.connect(self._check_app_now)
        last = self.cfg["last_app_check"]
        self.app_last = Note(T("Last check: %s") % (
            time.strftime("%d/%m/%Y %H:%M", time.localtime(last)) if last else T("never")))
        row = QHBoxLayout()
        row.addWidget(check)
        row.addWidget(self.app_last, 1)
        _row(f, "", row)
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _check_app_now(self):
        """Updates → Check now: the settings shown are applied, then the same
        check as Help → Check for I.K.E. updates."""
        self.apply()
        self.app.check_app_update(manual=True)

    def _fill_languages(self):
        from . import i18n
        cur = self.language.currentData() or self.cfg["language"]
        self.language.clear()
        packs = [(k, v) for k, v in i18n.installed_packs() if k != "it"]
        for key, label in [("auto", T("System language")), ("it", "Italiano"),
                           ("en", "English")] + packs:
            self.language.addItem(label, key)
        self.language.setCurrentIndex(max(0, self.language.findData(cur)))

    def _lang_from_file(self):
        from . import i18n
        path, _f = QFileDialog.getOpenFileName(self, T("Language pack"), "", "JSON (*.json)")
        if not path:
            return
        try:
            code = i18n.install_pack(Path(path).read_bytes())
        except _LANG_FILE_ERRORS as exc:
            QMessageBox.warning(self, "I.K.E.", T("This is not a valid language pack: %s") % exc)
            return
        self._fill_languages()
        self.language.setCurrentIndex(max(0, self.language.findData(code)))

    def _lang_download(self):
        dlg = LanguageDownloadDialog(self.app, self)
        dlg.exec()
        self._fill_languages()
        if dlg.installed:
            self.language.setCurrentIndex(max(0, self.language.findData(dlg.installed)))

    def _make_default(self):
        # 1.1.24: written in ~/.config/mimeapps.list as the XDG specification
        # says (handoff.py); xdg-settings (xdg-utils) is no longer used
        from .handoff import set_default_browser
        try:
            set_default_browser()
            QMessageBox.information(self, "I.K.E.", T("I.K.E. is now the default browser."))
        except (OSError, ValueError):       # a list not written, or one not UTF-8 left as it was
            QMessageBox.warning(self, "I.K.E.", T(
                "Could not change the default browser. Set it in System Settings → Default Applications."))

    def _graphics_card(self, f):
        """1.1.46 (the owner): "Use the graphics card for everything possible", and under it a line for
        each thing it concerns saying who draws it now and why: the bars' lights as I.K.E. found them
        (cardlight.py), the rest as the web engine reports it on chrome://gpu (gpustatus.py)."""
        from . import cardlight, gpustatus
        self.gpu_all = Switch(T("Use the graphics card for everything possible (after a restart)"))
        self.gpu_all.setChecked(bool(self.cfg["gpu_all"]))
        _row(f, "", _wrapping(self.gpu_all), T(
            "Off: the web engine chooses by itself when to use the graphics card. On: I.K.E. asks it to use "
            "the card where it would not by itself (a driver it does not trust, the drawing of pages, "
            "videos, the new tab page's lights) and puts the bars' lights on it in every window; on a computer "
            "without a graphics card nothing changes. If I.K.E. then does not close normally, this turns itself off. The lines below say who draws now and "
            "why; the address chrome://gpu shows the web engine's own report."))
        self._nvidia_video(f)
        card, why, name = cardlight.who_draws(self.app.active_window())
        lines = {"bars": _WrapLabel(_who(card, T(why) % name if name else T(why)))}
        lines.update((key, _WrapLabel(T("Asking the web engine…"))) for key in gpustatus.ITEMS)
        for key, label in (("bars", T("Bars' lights")), ("newtab", T("New tab page: logo, name and planet")),
                           ("video", T("Videos")), ("pages", T("Web pages"))):
            lines[key].setWordWrap(True)
            row = QHBoxLayout()           # in a row of its own: Breeze's form, whose fields grow only
            row.addWidget(lines[key], 1)  # when they ask to, gave a lone wrapped text one line's height
            _row(f, label, row)
        gpustatus.ask(self, lambda report: self._engine_said(lines, report))

    def _nvidia_video(self, f):
        """1.1.48 (the owner): an NVIDIA card's video decoding as a choice of its own under the switch,
        shown only with such a card: it goes through a translator the web engine does not support
        (app.NVIDIA_TRIAL), so it turns itself off after a bad end while the card decoded."""
        from .app import nvidia_card
        self.nvidia_video = Switch(T("Videos decoded by the NVIDIA card (experimental, after a restart)"))
        self.nvidia_video.setChecked(bool(self.cfg["gpu_nvidia_video"]))
        self.nvidia_video.setEnabled(self.gpu_all.isChecked())
        self.gpu_all.toggled.connect(self.nvidia_video.setEnabled)
        if not nvidia_card():
            return
        _row(f, "", _wrapping(self.nvidia_video), T(
            "The NVIDIA card decodes videos through a translator the web engine does not officially support: "
            "with many videos open for a long time I.K.E. may close by itself. Then this turns itself off and "
            "the processor decodes the videos; the rest of the switch above stays."))

    def _engine_said(self, lines, report):
        """The web engine's report (gpustatus.ask) in the lines left to it."""
        from . import cardlight, gpustatus
        WHY = {"soft": T("the web engine has no graphics card it can use"),
               "no_driver": T("no video driver (VA-API) for this graphics card"),
               "turned_off": T("the web engine turned it off for this card; the switch above asks for it"),
               "refused": T("the web engine turned it off for this card even when asked"),
               "other": T("the web engine says: %s")}
        parsed = gpustatus.parse(report)
        for key in gpustatus.ITEMS:
            card, why, words = gpustatus.verdict(parsed, key, cardlight.everything)
            if why == "unread":
                text = T("Not known: the web engine's report could not be read")
            elif card:
                text = T("Graphics card: %s") % words if words else T("Graphics card")
            else:
                text = _who(False, WHY[why] % words if why == "other" else WHY[why])
            try:
                lines[key].setText(text)
            except RuntimeError:            # the window closed meanwhile
                return

    def _appearance(self):
        """1.1.24: grouped as one looks for it: the interface's colours, the
        bars, the toolbar's buttons (1.1.48: the tabs and the window on a page of their own)."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        f = QFormLayout()
        lay.addLayout(f)
        self.menubar = Switch(T("Show the menu bar"))
        self.menubar.setChecked(self.cfg["show_menubar"])
        self.bookbar = QComboBox()
        for key, label in (("newtab", T("Only on a new tab")), ("always", T("Always")),
                           ("never", T("Never"))):
            self.bookbar.addItem(label, key)
        self.bookbar.setCurrentIndex(max(0, self.bookbar.findData(self.cfg["bookmarks_bar"])))
        self.effects = Switch(T("Interface effects: short fades and the mark on tabs that are loading"))
        self.effects.setChecked(bool(self.cfg["ui_effects"]))
        self.site_tint = Switch(T("Colour the edge of the address bar with the colour of the site"))
        self.site_tint.setChecked(bool(self.cfg["site_tint"]))
        # 1.1.40: the default search engines in KDE's style (searchtheme.py); in Appearance (the owner)
        self.search_theme = Switch(T("Search engines in KDE Breeze colours"))
        self.search_theme.setChecked(bool(self.cfg["search_theme"]))
        self.tb_btns = {}
        from PyQt6.QtWidgets import QGridLayout
        tb_row = QGridLayout()
        labels = {"back": T("Back"), "forward": T("Forward"), "downloads": T("Downloads"),
                  "bookmark": T("Bookmark"), "reader": T("Reader mode"),
                  "screenshot": T("Screenshot"), "pip": T("Video in floating window"),
                  "split": T("Split view"), "dark": T("Dark mode for pages"),
                  "private": T("New private window"), "cleansite": T("Clear this site's data"),
                  "zoom": T("Zoom"), "bookmarks": T("Manage bookmarks"),
                  "print": T("Print or save as PDF"), "send": T("Send to device"),
                  "resources": T("Site resources")}
        for i, (key, _hide) in enumerate(TOOLBAR_ITEMS):
            c = Switch(labels.get(key, key))
            c.setChecked(key not in self.cfg["toolbar_hidden"])
            self.tb_btns[key] = c
            tb_row.addWidget(_wrapping(c), i // 3, i % 3)      # a long name wraps (1.1.21)
        from . import icons
        self.icon_theme = QComboBox()
        self._narrow(self.icon_theme)          # long set names in some languages must not widen the page
        self.icon_theme.addItem(T("Follow the system"), "system")
        for key, label in icons.SETS:
            self.icon_theme.addItem(T("%s (included with I.K.E.)") % label, "set:" + key)
        for folder, label in icons.installed_themes():
            self.icon_theme.addItem(label, "theme:" + folder)
        self.icon_theme.setCurrentIndex(max(0, self.icon_theme.findData(self.cfg["icon_theme"])))
        self.ui_scheme = QComboBox()
        self._narrow(self.ui_scheme)
        self._fill_schemes(self.cfg["ui_scheme"])
        custom = QPushButton(T("Customize…"))
        custom.setToolTip(T("Colours and font of the interface"))
        custom.clicked.connect(self._edit_theme)
        picture = QPushButton(T("From a picture…"))       # 1.1.48: a theme made from a picture (picturetheme.py)
        picture.setToolTip(T("A theme of your own made from a picture"))
        picture.clicked.connect(lambda: self._edit_picture_theme(""))
        scheme_row = QHBoxLayout()
        scheme_row.addWidget(self.ui_scheme, 1)
        scheme_row.addWidget(custom)
        scheme_row.addWidget(picture)
        _row(f, T("Interface colours"), scheme_row,
             T("With “Follow the system” colours, icons and fonts are those of your desktop. "
               "A different icon choice is fully applied when I.K.E. is restarted."))
        _row(f, T("Icons"), self.icon_theme, T("The icons of the toolbar and of the menus."))
        _row(f, "", _wrapping(self.effects), T("They are also off when the desktop is set to show no animations"))
        self._graphics_card(f)
        trial = QPushButton("I.K.E. Cyber Effects…")
        trial.clicked.connect(self._cyber_effects)
        _row(f, "", trial)
        _row(f, "", _wrapping(self.site_tint), T("A light tint of the site's own colour around the address bar."))
        _row(f, "", _wrapping(self.search_theme), T(
            "The ten default search engines as clean KDE pages, light or dark like the page: KDE's shapes, "
            "results in cards, the engine's name instead of its logo, no pop-ups or self-promotion. "
            "The results stay as they are."))
        box, g = self._group(T("Toolbars"))
        _row(g, T("Bookmarks bar"), self.bookbar, T("The bar of your bookmarks under the address bar."))
        _row(g, "", self.menubar, T("The classic menus above the toolbar. Everything is also in the ☰ menu."))
        lay.addWidget(box)
        box, g = self._group(T("Toolbar buttons"))
        g.addRow(_with_hint(tb_row, T("Which buttons the toolbar shows. To move them, right-click the toolbar."),
                            g.fieldGrowthPolicy()))         # the whole width of the box
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _tabs(self):
        """Tabs and windows (1.1.48, from Appearance and I.K.E. extensions): where the tabs are,
        split view, and how windows open."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        self.tabs_pos = QComboBox()
        self.tabs_pos.addItem(T("Horizontal (top bar)"), "horizontal")
        self.tabs_pos.addItem(T("Vertical (side panel)"), "vertical")
        self.tabs_pos.setCurrentIndex(max(0, self.tabs_pos.findData(self.cfg["tabs_position"])))
        self.vauto = Switch(T("Hide vertical tabs; show them when the mouse touches the left edge"))
        self.vauto.setChecked(bool(self.cfg["vtabs_autohide"]))
        box, g = self._group(T("Tabs"))
        _row(g, T("Tabs"), self.tabs_pos, T("Tabs in a bar at the top, or in a list at the side."))
        _row(g, "", _wrapping(self.vauto), T("Only with vertical tabs: more room for pages."))
        self._ext_row(g, "split")
        lay.addWidget(box)
        self.titlebar = Switch(T("Use the system title bar (untick for more room: the window "
                                    "buttons move next to the address bar)"))
        self.titlebar.setChecked(bool(self.cfg["system_titlebar"]))
        self.maximized = Switch(T("Open windows maximized"))
        self.maximized.setChecked(bool(self.cfg["start_maximized"]))
        box, g = self._group(T("Window"))
        _row(g, "", _wrapping(self.titlebar), T("The bar with the window's name, drawn by the desktop."))
        _row(g, "", self.maximized, T("New windows fill the screen."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _sites(self):
        """Web pages (1.1.30, from Appearance and System): how pages are shown and played (1.1.48:
        with the floating video, the pages watched and the sites' resources; dark mode with the
        extensions)."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        self.zoom = QDoubleSpinBox()
        self.zoom.setRange(0.5, 3.0)
        self.zoom.setSingleStep(0.1)
        self.zoom.setValue(self.cfg["default_zoom"])
        box, g = self._group(T("Web pages"))
        _row(g, T("Default zoom"), self.zoom,
             T("The size of the pages you have not zoomed yourself. 1.0 is the normal size."))
        self._ext_row(g, "watcher")
        self._ext_row(g, "resources")
        lay.addWidget(box)
        box, g = self._group(T("Sound and video"))
        self.autoplay = Switch(T("Do not let videos and sounds start by themselves (single sites: the lock "
                                    "in the address bar)"))
        self.autoplay.setChecked(bool(self.cfg["autoplay_block"]))
        _row(g, "", _wrapping(self.autoplay), T("Pages stay quiet until you press play."))
        self._ext_row(g, "pip")
        lay.addWidget(box)
        lay.addWidget(self._drm_box())
        lay.addStretch(1)
        return w

    def _dark_boxes(self, lay):
        """Dark mode for pages and the I.K.E. Dark Engine's look (1.1.28), two boxes added to lay
        (1.1.48: on the page Extensions, from Web pages)."""
        self.dark = QComboBox()
        for key, label in (("on", T("On")), ("off", T("Off"))):
            self.dark.addItem(label, key)
        self.dark.setCurrentIndex(max(0, self.dark.findData(self.cfg["dark_mode"])))
        self.dark_engine = QComboBox()
        self.dark_engine.addItem(T("I.K.E. Dark Engine"), "ike")
        self.dark_engine.addItem(T("Chromium Auto Dark Mode (can be set per site, immediate)"), "engine")
        self.dark_engine.setCurrentIndex(max(0, self.dark_engine.findData(self.cfg["dark_engine"])))
        # the I.K.E. Dark Engine's look (1.1.28): the same as in its panel
        from PyQt6.QtWidgets import QSlider

        from . import darkengine
        look = darkengine.clean_look(self.cfg["dark_engine_look"])
        self.de_style = QComboBox()
        for key, label in (("graphite", T("Graphite")), ("midnight", T("Midnight")), ("warm", T("Warm")),
                           ("nordic", T("Nordic"))):
            self.de_style.addItem(label, key)
        self.de_style.setCurrentIndex(max(0, self.de_style.findData(look["style"])))
        self.de_sliders = {}
        for key in ("depth", "text", "pictures"):
            lo, hi = darkengine.RANGES[key]
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(lo, hi)
            sl.setPageStep(10)
            sl.setValue(look[key])
            value = QLabel("%d%%" % look[key])
            value.setMinimumWidth(value.fontMetrics().horizontalAdvance("100%") + 4)
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            sl.valueChanged.connect(lambda n, v=value: v.setText("%d%%" % n))
            row = QHBoxLayout()
            row.addWidget(sl, 1)
            row.addWidget(value)
            self.de_sliders[key] = (sl, row)
        self.de_detect = Switch(T("Leave sites that are dark already as they are"))
        self.de_detect.setChecked(look["detect"])
        self.dark_pdf = Switch(T("Show PDFs with dark colours"))
        self.dark_pdf.setChecked(bool(self.cfg["dark_pdf"]))
        box, g = self._group(T("Dark mode for pages"))
        _row(g, T("Default for all sites"), self.dark,
             T("Makes bright pages dark. Single sites: ☰ → Web page → Dark mode for pages. Part of the "
               "“Dark mode for pages” extension."))
        _row(g, T("Dark mode method"), self.dark_engine,
             T("The I.K.E. Dark Engine is I.K.E.'s own, with its styles and options; "
               "Chromium's own is built into the engine and the lightest."))
        _row(g, "", _wrapping(self.dark_pdf),
             T("In I.K.E.'s own PDF viewer the pages are shown with their colours turned around: "
               "light text on a dark page. Off by default."))
        lay.addWidget(box)
        box, g = self._group(T("I.K.E. Dark Engine"))
        _row(g, T("Style"), self.de_style,
             T("The colours of the dark pages. Also in the panel of the toolbar's Dark mode button."))
        _row(g, T("Background depth"), self.de_sliders["depth"][1], T("How dark the backgrounds are."))
        _row(g, T("Text brightness"), self.de_sliders["text"][1], T("How bright the text is."))
        _row(g, T("Dim pictures"), self.de_sliders["pictures"][1],
             T("Photos and videos a little darker. 0%: as they are."))
        _row(g, "", _wrapping(self.de_detect),
             T("Sites with a dark theme of their own keep it, also when they do not declare it."))
        lay.addWidget(box)

    def _greeting_rows(self, f):
        """New tab page: the greeting and its tone, in a box of their own (greeting.py)."""
        box, g = self._group(T("Greeting"))
        self.nt_greeting = Switch(T("Greeting on the new tab page"))
        self.nt_greeting.setChecked(bool(self.cfg["newtab_greeting"]))
        _row(g, "", self.nt_greeting, T("A short hello at the top left, from the time of day; nothing leaves your computer."))
        self.nt_tone = QComboBox()
        self.nt_tone.addItem(T("Greetings only"), "greetings")
        self.nt_tone.addItem(T("Also friendly messages"), "friendly")
        self.nt_tone.setCurrentIndex(max(0, self.nt_tone.findData(self.cfg["newtab_greeting_tone"])))
        _row(g, T("Tone"), self.nt_tone,
             T("Friendly messages are short lines under the greeting: weather, small tips and curiosities."))
        f.addRow(box)

    def _weather_rows(self, f):
        """New tab page: the weather's switch, city and units, in a box of their own (weather.py)."""
        box, g = self._group(T("Weather on the new tab page"))
        self.city = QLineEdit(self.cfg["weather_city"])
        self.city.setPlaceholderText(T("City name"))
        self.city.setClearButtonEnabled(True)
        find = QPushButton(T("Find"))
        self.city_found = QWidget()               # results of "Find", shown when there are some
        found = QVBoxLayout(self.city_found)
        found.setContentsMargins(0, 0, 0, 0)
        self.city_results = QComboBox()
        self.city_status = QLabel("")
        found.addWidget(self.city_results)
        found.addWidget(self.city_status)
        self._city_pick = None
        self.city.returnPressed.connect(self._find_city)
        find.clicked.connect(self._find_city)
        self.city_results.activated.connect(self._city_chosen)
        self.app.weather.found.connect(self._cities_found)
        row = QHBoxLayout()
        row.addWidget(self.city, 1)
        row.addWidget(find)
        self.nt_weather = self._ext_row(g, "weather", T("Show the weather"))
        _row(g, T("City for the weather"), row,
             T("The weather comes from Open-Meteo (free, no account). Finding the city sends "
               "its name; after that only the coordinates of the city are sent, at most every "
               "30 minutes and only when a new tab is open. Your location is never asked."))
        g.addRow("", self.city_found)
        self._city_form = g
        self._show_found(False)
        self.unit = QComboBox()
        self.unit.addItem("°C", "celsius")
        self.unit.addItem("°F", "fahrenheit")
        self.unit.setCurrentIndex(max(0, self.unit.findData(self.cfg["weather_unit"])))
        _row(g, T("Temperature"), self.unit, T("Degrees Celsius or Fahrenheit."))
        self.wind_unit = QComboBox()
        self.wind_unit.addItem(T("Automatic"), "auto")
        for key, label in (("kmh", "km/h"), ("mph", "mph"), ("ms", "m/s"), ("kn", "kn")):
            self.wind_unit.addItem(label, key)
        self.wind_unit.setCurrentIndex(max(0, self.wind_unit.findData(self.cfg["weather_wind_unit"])))
        _row(g, T("Wind"), self.wind_unit, T("Automatic goes with the temperature unit."))
        self.pressure_unit = QComboBox()
        self.pressure_unit.addItem(T("Automatic"), "auto")
        for key, label in (("hpa", "hPa"), ("mbar", "mbar"), ("inhg", "inHg"), ("mmhg", "mmHg")):
            self.pressure_unit.addItem(label, key)
        self.pressure_unit.setCurrentIndex(max(0, self.pressure_unit.findData(self.cfg["weather_pressure_unit"])))
        _row(g, T("Pressure"), self.pressure_unit, T("Automatic goes with the temperature unit."))
        f.addRow(box)

    def _earth_rows(self, f):
        """New tab page: the arcs and the planet's grid of I.K.E.'s own photo, as in its menu
        (newtabmenu.ARCS, newtabbg.earth; 1.1.44, the owner: their level chosen in the menus)."""
        from . import newtabbg
        from .newtabmenu import ARCS
        self.bg_arcs = QComboBox()
        for key, label in ARCS:
            self.bg_arcs.addItem(T(label), key)
        arcs = self.cfg.get("newtab_arcs")
        self.bg_arcs.setCurrentIndex(max(0, self.bg_arcs.findData(arcs if arcs in newtabbg.ARCS else "light")))
        # as wide as its longest entry and a letter more: some styles draw the field a little narrower
        # than the size they ask for (Arch's, Chinese's full-width brackets: 2 px short)
        self.bg_arcs.setMinimumWidth(self.bg_arcs.sizeHint().width() + self.bg_arcs.fontMetrics().horizontalAdvance("M"))
        self.bg_grid = Switch(T("Grid on the planet"))
        self.bg_grid.setChecked(bool(self.cfg.get("newtab_earth_grid", True)))
        hint = T("Only on I.K.E.'s own photo filling the page, with the logo's light.")
        _row(f, T("Arcs that light up"), self.bg_arcs, hint)
        _row(f, "", self.bg_grid, hint)

    def _holiday_rows(self, f):
        """New tab page: the holidays to remember, one switch per tradition, all off at first (greeting.py)."""
        from . import greeting
        box, form = self._group(T("Holidays to remember"))
        note = QLabel(T("Choose the holidays you want remembered on the new tab page. "
                        "I.K.E. never guesses them by itself."))
        note.setWordWrap(True)
        form.addRow(note)
        chosen = self.cfg["greeting_holidays"]
        self.nt_holidays = {}
        for ident, name, hint in greeting.TRADITIONS:
            sw = Switch(T(name))
            sw.setChecked(ident in chosen)
            self.nt_holidays[ident] = sw
            _row(form, "", sw, T(hint) if hint else None)
        f.addRow(box)

    def _background_rows(self, f):
        """New tab page: a photo of the user's as its background (see newtabbg.py)."""
        from PyQt6.QtWidgets import QSlider

        from . import newtabbg
        self._bg_choice = None            # None: as it is; "": remove it; DEFAULT: I.K.E.'s own; a path: that file
        self.bg_preview = QLabel()
        self.bg_preview.setFixedSize(96, 54)
        self.bg_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bg_preview.setFrameShape(QFrame.Shape.StyledPanel)
        self.bg_info = QLabel("")
        self.bg_info.setWordWrap(True)
        choose = QPushButton(T("Choose…"))
        choose.setToolTip(T("A copy is kept in I.K.E.'s own folder. It is never sent anywhere."))
        choose.clicked.connect(self._choose_background)
        self.bg_remove = QPushButton(T("Remove"))
        self.bg_remove.clicked.connect(lambda: self._set_background(""))
        self.bg_default = QPushButton(T("Default"))
        self.bg_default.setToolTip(T("I.K.E.'s own photo"))
        self.bg_default.clicked.connect(lambda: self._set_background(newtabbg.DEFAULT))
        row = QHBoxLayout()
        row.addWidget(self.bg_preview)
        row.addWidget(self.bg_info, 1)
        row.addWidget(choose)
        row.addWidget(self.bg_default)
        row.addWidget(self.bg_remove)
        self.bg_fit = QComboBox()
        for key, label in (("fill", T("Fill the page")), ("fit", T("Show the whole photo")),
                           ("centre", T("Centre at its own size"))):
            self.bg_fit.addItem(label, key)
        self.bg_fit.setCurrentIndex(max(0, self.bg_fit.findData(self.cfg["newtab_bg_fit"])))
        self.bg_veil = QSlider(Qt.Orientation.Horizontal)
        self.bg_veil.setRange(0, newtabbg.VEIL_MAX)
        self.bg_veil.setPageStep(10)
        try:
            self.bg_veil.setValue(int(self.cfg["newtab_bg_veil"]))
        except (TypeError, ValueError):
            self.bg_veil.setValue(35)
        self.bg_veil.setToolTip(T("A veil in the page's own colour over the photo, to keep the text readable"))
        veil_value = QLabel("")
        veil_value.setMinimumWidth(veil_value.fontMetrics().horizontalAdvance("100%"))
        self.bg_veil.valueChanged.connect(lambda v: veil_value.setText("%d%%" % v))
        veil_value.setText("%d%%" % self.bg_veil.value())
        veil = QHBoxLayout()
        veil.addWidget(self.bg_veil, 1)
        veil.addWidget(veil_value)
        _row(f, T("Background photo"), row, T("A copy is kept in I.K.E.'s own folder. It is never sent anywhere."))
        _row(f, T("Photo placement"), self.bg_fit, T("How the photo covers the page."))
        _row(f, T("Veil over the photo"), veil,
             T("A veil in the page's own colour over the photo, to keep the text readable"))
        self._show_background(self._bg_shown(self.cfg))

    @staticmethod
    def _bg_shown(cfg):
        from . import newtabbg
        if newtabbg.is_default(cfg):
            return newtabbg.DEFAULT
        current = newtabbg.current(cfg)
        return str(current) if current else ""

    def _show_background(self, path):
        """Preview and controls for the photo at path ("" = none, DEFAULT = I.K.E.'s own)."""
        from PyQt6.QtGui import QPixmap

        from . import newtabbg
        default = path == newtabbg.DEFAULT
        if default:
            path = str(newtabbg.DEFAULT_FILE)
        image = None
        if path:
            image, _problem = newtabbg.load_small(path, 192)
        if image is None:
            self.bg_preview.setPixmap(QPixmap())
            self.bg_preview.setText("—")
            self.bg_info.setText(T("No photo"))
        else:
            size, _problem = newtabbg.probe(path)
            ratio = self.devicePixelRatioF()
            pm = QPixmap.fromImage(image).scaled(
                round(96 * ratio), round(54 * ratio), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            pm.setDevicePixelRatio(ratio)
            self.bg_preview.setText("")
            self.bg_preview.setPixmap(pm)
            self.bg_info.setText(T("I.K.E.'s own photo") if default else ("%d × %d" % size if size else ""))
        on = image is not None
        self.bg_default.setEnabled(not default)
        self.bg_remove.setEnabled(on)
        self.bg_fit.setEnabled(on)
        self.bg_veil.setEnabled(on)

    def _choose_background(self):
        from . import newtabbg
        path, _f = QFileDialog.getOpenFileName(self, T("Choose a photo"), str(Path.home()),
                                               "%s (%s)" % (T("Pictures"), newtabbg.filters()))
        if path:
            self._set_background(path)

    def _set_background(self, path):
        """Take a file as the photo to use when the settings are applied ("" = none)."""
        from . import newtabbg
        if path and path != newtabbg.DEFAULT:
            _size, problem = newtabbg.probe(path)
            if not problem:
                _image, problem = newtabbg.load_small(path, 192)
            if problem:
                self.bg_info.setText(T(problem))          # said in place; the choice made before stays
                return False
        self._bg_choice = path
        self._show_background(path)
        return True

    def _show_found(self, on):
        try:
            self._city_form.setRowVisible(self.city_found, on)     # Qt 6.4: no empty gap
        except AttributeError:
            self.city_found.setVisible(on)

    def _cyber_effects(self):
        from .cybereffects import TrialOptions
        dialog = TrialOptions(self, self.cfg, getattr(self, "_cyber_choices", {}))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._cyber_choices = dialog.choices()

    def _find_city(self):
        from . import i18n
        name = self.city.text().strip()
        if len(name) < 2:
            return
        self.city_status.setText(T("Searching…"))
        self.city_status.setVisible(True)
        self.city_results.setVisible(False)
        self._show_found(True)
        self.app.weather.find(name, i18n.current())

    def _cities_found(self, results):
        self.city_results.clear()
        for r in results:
            self.city_results.addItem(r["label"], r)
        self.city_results.setVisible(bool(results))
        self._show_found(True)
        self.city_status.setText("" if results else T("No city found with this name."))
        self.city_status.setVisible(not results)
        if results:
            self._city_chosen(0)

    def _city_chosen(self, i):
        self._city_pick = self.city_results.itemData(i)

    @staticmethod
    def _whole_list(combo):
        """The open list of a narrowed combo box as wide as its longest entry
        (some styles open it only as wide as the box)."""
        view = combo.view()
        bar = view.verticalScrollBar().sizeHint().width()
        view.setMinimumWidth(min(view.sizeHintForColumn(0) + bar + 8, 900))

    @staticmethod
    def _narrow(combo):
        """A combo box with long entries must not make the page wider than the window."""
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(16)
        # Qt keeps a minimum size it worked out before (from the longest
        # entry) after the policy changes: the narrow one is set as the minimum
        combo.setMinimumWidth(combo.sizeHint().width())
        combo.setProperty("ike_elides", True)      # its entry may be cut short; its list shows it whole

    def _newtab_page(self):
        """Everything about the new tab page in one place: tiles, counter and clock, then the
        greeting, the holidays, the weather and the background, each in its box."""
        w = QWidget()
        f = QFormLayout(w)
        self.nt_tiles = QComboBox()
        for key, label in (("bookmarks", T("My bookmarks")), ("visited", T("The sites I visit most")),
                           ("none", T("None"))):
            self.nt_tiles.addItem(label, key)
        self.nt_tiles.setCurrentIndex(max(0, self.nt_tiles.findData(self.cfg["newtab_tiles"])))
        self.nt_tiles.setToolTip(T("The most visited sites are worked out from the history kept on this computer"))
        self.nt_unhide = QPushButton(T("Show the hidden tiles again"))
        self.nt_unhide.setEnabled(bool(self.cfg["newtab_tiles_hidden"]))
        self.nt_unhide.clicked.connect(lambda: (self.nt_unhide.setProperty("clear", True),
                                                self.nt_unhide.setEnabled(False)))
        tiles = QHBoxLayout()
        tiles.addWidget(self.nt_tiles, 1)
        tiles.addWidget(self.nt_unhide)
        self.nt_counter = QComboBox()
        self.nt_counter.addItem(T("This month (starts again on the first of each month)"), "month")
        self.nt_counter.addItem(T("Since I.K.E. was installed"), "total")
        self.nt_counter.setCurrentIndex(max(0, self.nt_counter.findData(self.cfg["blocked_counter"])))
        self._narrow(self.nt_counter)
        self._narrow(self.nt_tiles)
        _row(f, T("Site tiles"), tiles,
             T("The most visited sites are worked out from the history kept on this computer"))
        _row(f, T("Blocked counter"), self.nt_counter,
             T("How many ads and trackers I.K.E. blocked, shown on the new tab page."))
        self.nt_clock = Switch(T("Show the clock and the date"))
        self.nt_clock.setChecked(bool(self.cfg["newtab_clock"]))
        _row(f, "", self.nt_clock, T("The time and the date at the bottom of the page."))
        # 1.1.45 (the owner: everything in a logical order): each thing of the page in a box with its name
        self._greeting_rows(f)
        self._holiday_rows(f)
        self._weather_rows(f)
        box, g = self._group(T("Background"))
        self._background_rows(g)
        self._earth_rows(g)
        f.addRow(box)
        return w

    def _fill_schemes(self, selected):
        """System / light / dark, the ready-made themes and the user's own."""
        from . import themes
        combo = self.ui_scheme
        combo.clear()
        for key, label in (("system", T("Follow the system")), ("light", T("Light")), ("dark", T("Dark"))):
            combo.addItem(label, key)
        combo.insertSeparator(combo.count())
        for key, label in themes.names():
            combo.addItem(label, "theme:" + key)
        mine = sorted((self.cfg["ui_themes"] or {}), key=str.lower)
        if mine:
            combo.insertSeparator(combo.count())
            for name in mine:
                combo.addItem(name, "user:" + name)
        combo.setCurrentIndex(max(0, combo.findData(selected)))
        self._whole_list(combo)

    def _edit_theme(self):
        choice = self.ui_scheme.currentData() or ""
        mine = (self.cfg["ui_themes"] or {}).get(choice[5:]) if choice.startswith("user:") else None
        if isinstance(mine, dict) and mine.get("image"):
            self._edit_picture_theme(choice[5:])          # a theme made from a picture: its own editor
            return
        ThemeEditor(self.app, choice, self).exec()
        self._fill_schemes(self.cfg["ui_scheme"])

    def _edit_picture_theme(self, name):
        from .picturetheme import PictureThemeEditor
        PictureThemeEditor(self.app, name, self).exec()
        self._fill_schemes(self.cfg["ui_scheme"])

    def _search(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Default search engine")))
        self.default_engine = QComboBox()
        row.addWidget(self.default_engine, 1)
        row.addWidget(InfoButton(T("Used for searches from the address bar and from the new tab page.")))
        lay.addLayout(row)
        self.suggest = Switch(T("Show search suggestions while typing"))
        self.suggest.setChecked(self.cfg["search_suggestions"])
        lay.addWidget(_with_hint(self.suggest,
                                 T("What you type is sent to the search engine, to get its suggestions.")))
        self.engines = QTableWidget(0, 4)
        self.engines.setHorizontalHeaderLabels(
            [T("Name"), T("Keyword"), T("Search URL ({q} = query)"), T("Suggestions URL")])
        hh = self.engines.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        for e in self.cfg["search_engines"]:
            self._add_engine_row(e)
        self.engines.itemChanged.connect(lambda _i: self._refresh_default())
        lay.addWidget(self.engines, 1)
        btns = QHBoxLayout()
        add = QPushButton(T("Add engine"))
        rem = QPushButton(T("Remove selected"))
        reset = QPushButton(T("Restore defaults"))
        add.clicked.connect(lambda: (self._add_engine_row(
            {"name": T("New engine"), "keyword": "", "url": "https://example.com/?q={q}", "suggest": ""}),
            self._refresh_default()))
        rem.clicked.connect(lambda: (self.engines.removeRow(self.engines.currentRow()),
                                     self._refresh_default()))
        reset.clicked.connect(self._reset_engines)
        for b in (add, rem, reset):
            btns.addWidget(b)
        btns.addWidget(InfoButton(T("Type the keyword followed by a space in the address bar to "
                                    "search with that engine, e.g. “w Roma”.")))
        btns.addStretch(1)
        lay.addLayout(btns)
        self._refresh_default(self.cfg["default_engine"])
        return w

    def _add_engine_row(self, e):
        r = self.engines.rowCount()
        self.engines.insertRow(r)
        for c, key in enumerate(("name", "keyword", "url", "suggest")):
            self.engines.setItem(r, c, QTableWidgetItem(e.get(key, "")))

    def _reset_engines(self):
        self.engines.setRowCount(0)
        for e in DEFAULT_ENGINES:
            self._add_engine_row(e)
        self._refresh_default(DEFAULTS["default_engine"])

    def _engine_rows(self):
        out = []
        for r in range(self.engines.rowCount()):
            vals = [(self.engines.item(r, c).text().strip() if self.engines.item(r, c) else "")
                    for c in range(4)]
            if vals[0] and "{q}" in vals[2]:
                out.append(dict(zip(("name", "keyword", "url", "suggest"), vals)))
        return out

    def _refresh_default(self, want=None):
        want = want or self.default_engine.currentText()
        self.default_engine.blockSignals(True)
        self.default_engine.clear()
        names = [e["name"] for e in self._engine_rows()]
        self.default_engine.addItems(names)
        if want in names:
            self.default_engine.setCurrentText(want)
        self.default_engine.blockSignals(False)

    def _level(self):
        """Protection → Level: the protection level, the connections and the warnings."""
        w = QWidget()
        lay = QVBoxLayout(w)
        f = QFormLayout()
        self.level = QComboBox()
        for lv in LEVELS:
            self.level.addItem(T(LEVEL_NAMES[lv]), lv)
        self.level.setCurrentIndex(LEVELS.index(self.cfg["shield_level"]))
        _row(f, T("Default protection level"), self.level, T(
            "Off: nothing is blocked. Compatibility: ads, trackers and tracking links only. "
            "Balanced: also cross-site cookies and per-site noise on canvas, WebGL and audio. "
            "Kontrol: also generic hardware, screen, font and Client Hints values, no WebGPU. "
            "Maximum: also English as the only language. The shield in the "
            "toolbar changes the level for a single site."))
        lay.addLayout(f)
        self.checks = {}
        box, g = self._group(T("Connections and tracking"))
        for key, label, hint in (
            ("https_only", T("Upgrade connections to HTTPS when possible"),
             T("Pages open with a secure connection whenever the site offers one.")),
            ("block_third_party_cookies", T("Block cross-site (third-party) cookies"),
             T("Other sites inside a page cannot follow you from site to site with cookies.")),
            ("strip_tracking_params", T("Remove tracking parameters from links (utm_, fbclid, gclid…)"),
             T("Links lose the parts that only serve to follow you.")),
            ("trim_referrer", T("Send only the site origin as referrer to other sites"),
             T("Other sites learn which site you came from, not which page.")),
            ("send_gpc", T("Send the “Global Privacy Control” signal"),
             T("Asks sites not to sell or share your data. In some countries they must obey it.")),
            ("webrtc_hide_ip", T("Hide local IP addresses from WebRTC"),
             T("Video calls still work; sites do not see your address in the home network.")),
            ("bounce_protect", T("Clear the data of sites that only redirect you (bounce tracking)"),
             T("A site you only pass through, without using it, loses its cookies and stored data "
               "a moment later. Sites you used, have open or bookmarked are never touched.")),
        ):
            c = Switch(label)
            c.setChecked(bool(self.cfg[key]))
            self.checks[key] = c
            _row(g, "", _wrapping(c), hint)
        lay.addWidget(box)
        box, g = self._group(T("Warnings and repairs"))
        for key, label, hint in (
            ("lookalike_warn", T("Warn about sites that imitate well-known ones"),
             T("A warning when an address imitates a known site, for example paypa1.com.")),
            ("repair_button", T("Show “Repair this site” in the shield"),
             T("It finds the protection that breaks a page and turns off only that one, only there.")),
        ):
            c = Switch(label)
            c.setChecked(bool(self.cfg[key]))
            self.checks[key] = c
            _row(g, "", _wrapping(c), hint)
        self.login_compat = Switch(T(
            "Make sign-in with Google, Microsoft and Apple accounts work (lighter protection on "
            "their sign-in pages only)"))
        self.login_compat.setChecked(bool(self.cfg["login_compat"]))
        _row(g, "", _wrapping(self.login_compat), T("Everywhere else the protection stays as it is."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _blocker(self):
        """Ads and trackers (1.1.30, from Protection): the blocker, its lists
        and the user's own rules."""
        w = QWidget()
        lay = QVBoxLayout(w)
        fbox = QGroupBox(T("Ad and tracker blocker"))
        fl = QVBoxLayout(fbox)
        self.comp = {}
        c = Switch(T("Ad and tracker blocker — uses the uBlock Origin and EasyList filter lists"))
        c.setChecked(bool(self.cfg["comp_adblock"]))
        self.comp["comp_adblock"] = c
        fl.addWidget(_with_hint(_wrapping(c), T("Turn it off only to see whether it is what breaks a page.")))
        videos = QFormLayout()                    # (1.1.48: from I.K.E. extensions)
        self._ext_row(videos, "videoads")
        fl.addLayout(videos)
        if not self.app.blocker.native:
            warn = QLabel(T("The I.K.E. AdBlock engine could not be loaded: only basic domain blocking is active."))
            warn.setStyleSheet("color:#c0392b")
            warn.setWordWrap(True)
            fl.addWidget(warn)
        fl.addWidget(QLabel(T("Filter lists")))
        self.lists = QListWidget()
        self.lists.setItemDelegate(SwitchDelegate(self.lists))       # a switch in place of the tick (1.1.21)
        self.lists.setMinimumHeight(120)
        for entry in self.cfg["filter_lists"]:
            self._add_list_item(entry)
        fl.addWidget(self.lists)
        row = QHBoxLayout()
        add = QPushButton(T("Add list from URL…"))
        rem = QPushButton(T("Remove selected"))
        reset = QPushButton(T("Restore defaults"))
        add.clicked.connect(self._add_list)
        rem.clicked.connect(lambda: self.lists.takeItem(self.lists.currentRow()))
        reset.clicked.connect(self._reset_lists)
        for b in (add, rem):
            row.addWidget(b)
        row.addStretch(1)
        fl.addLayout(row)
        again = QHBoxLayout()                 # its own line: the three side by side are too wide in Armenian
        again.addWidget(reset)                # within Protection's tab (1.1.48)
        again.addStretch(1)
        fl.addLayout(again)
        fl.addLayout(self._lists_update())
        fl.addLayout(_info_row(QLabel(T("Your own filters (uBlock Origin / Adblock Plus syntax)")),
                               T("One rule per line. Your own rules are added to those of the lists.")))
        self.custom = QPlainTextEdit(self.cfg["custom_filters"])
        self.custom.setMaximumHeight(70)
        fl.addWidget(self.custom)
        lay.addWidget(fbox)
        lay.addStretch(1)
        return w

    def _lists_update(self):
        """When the filter lists are updated, under the lists themselves (1.1.45, the owner: each
        thing in one place; it was a box of the Updates page)."""
        col = QVBoxLayout()
        self.auto_update = Switch(T("Update the lists automatically every day"))
        self.auto_update.setChecked(self.cfg["auto_update"])
        col.addWidget(_with_hint(self.auto_update, T(
            "The rules of the blocker change every day. Your user scripts are checked for new "
            "versions at the same time.")))
        upd = QPushButton(T("Update now"))
        upd.setIcon(QIcon.fromTheme("view-refresh"))
        upd.clicked.connect(lambda: (self.apply(), self.app.update_now()))
        last = self.cfg["last_lists_update"]
        row = QHBoxLayout()
        row.addWidget(upd)
        row.addWidget(Note(T("Last update: %s") % (
            time.strftime("%d/%m/%Y %H:%M", time.localtime(last)) if last else T("never"))), 1)
        col.addLayout(row)
        return col

    def _privacy(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        f2 = QFormLayout()
        self.doh = QComboBox()
        self.doh.setEditable(True)
        self.doh.addItem(T("Off (system DNS)"), "off")
        for name in DOH_PROVIDERS:
            self.doh.addItem(name, name)
        cur = self.cfg["doh"]
        idx = self.doh.findData(cur)
        if idx >= 0:
            self.doh.setCurrentIndex(idx)
        else:
            self.doh.setEditText(cur)
        _row(f2, T("Encrypted DNS"), self.doh,
             T("Encrypted DNS (DNS over HTTPS). Pick a provider or type a custom URL."))
        lay.addLayout(f2)
        box, g = self._group(T("Containers"))
        self._ext_row(g, "containers")
        self.containers = QLineEdit(", ".join(c["name"] for c in self.cfg["containers"]))
        _row(g, T("Containers (comma separated)"), self.containers,
             T("Each container keeps its own cookies and logins"))
        lay.addWidget(box)
        box, g = self._group(T("Browsing data"))
        c = Switch(T("Clear cookies, cache and history when I.K.E. is closed"))
        c.setChecked(bool(self.cfg["clear_on_exit"]))
        self.checks["clear_on_exit"] = c
        _row(g, "", _wrapping(c), T("Bookmarks, passwords and settings are kept."))
        self.history_keep = QComboBox()
        names = {0: T("Always"), 30: T("1 month"), 91: T("3 months"), 182: T("6 months"),
                 365: T("1 year"), 730: T("2 years")}
        for days in self.app.HISTORY_KEEP:
            self.history_keep.addItem(names[days], days)
        self.history_keep.setCurrentIndex(max(0, self.history_keep.findData(self.app.history_keep_days())))
        _row(g, T("Keep the history"), self.history_keep,
             T("The pages visited and the downloads list older than this are deleted by "
               "themselves. Bookmarks, passwords, cookies and settings are kept."))
        clear = QPushButton(T("Clear browsing data…"))
        clear.clicked.connect(self.app.show_clear_data)
        crow = QHBoxLayout()
        crow.addWidget(clear)
        crow.addStretch(1)
        _row(g, "", crow, T("Choose what to delete now: history, cookies, cache, permissions."))
        lay.addWidget(box)
        lay.addWidget(self._sync_box())
        lay.addStretch(1)
        return w

    def _sync_box(self):
        """Synchronization through an encrypted file (sync.py, 1.2.0): the folder and the state; the
        buttons act at once, as "Clear browsing data…" does."""
        box, g = self._group(T("Synchronization"))
        sync = self.app.sync
        state = QLabel()
        state.setWordWrap(True)
        choose, stop = QPushButton(T("Choose a folder…")), QPushButton(T("Stop synchronizing"))

        def show():
            state.setText(sync.describe())
            stop.setVisible(sync.active())
        choose.clicked.connect(lambda: (sync.choose(self), show()))
        stop.clicked.connect(lambda: (sync.leave(), show()))
        row = QHBoxLayout()
        row.addWidget(choose)
        row.addWidget(stop)
        row.addStretch(1)
        show()
        _row(g, "", state, T("Keeps bookmarks, passwords, settings and history the same on your computers, "
                             "through one encrypted file in a folder they share (Nextcloud, Syncthing, a "
                             "USB stick…)."))
        _row(g, "", row)
        return box

    def _permissions(self):
        """Site permissions (1.1.30, from Privacy): what sites may use."""
        w = QWidget()
        lay = QVBoxLayout(w)
        box, g = self._group(T("Permissions"))
        prow = QHBoxLayout()
        self.perm_block = {}
        labels = {"camera": T("Camera"), "microphone": T("Microphone"), "location": T("Location"),
                  "notifications": T("Notifications"), "clipboard": T("Clipboard"),
                  "screen": T("Screen"), "fonts": T("Local fonts")}
        from PyQt6.QtWidgets import QGridLayout
        grid = QGridLayout()
        for i, kind in enumerate(PERMISSION_KINDS):
            c = Switch(labels[kind])
            c.setChecked(kind in self.cfg["perm_block"])
            self.perm_block[kind] = c
            grid.addWidget(_wrapping(c), i // 4, i % 4)
        prow.addLayout(grid)
        prow.addStretch(1)
        # 1.1.24: the name over the switches, which take the whole width of the box
        # (beside the names of the page's other options, set on one line, the
        # four columns were too narrow for "Microphone" in Tamil)
        g.addRow(QLabel(T("Always refuse:")))
        g.addRow(_with_hint(prow, T("Sites never get these, and you are not asked."), g.fieldGrowthPolicy()))
        c = Switch(T("Ask quietly in the address bar"))
        c.setChecked(bool(self.cfg["quiet_permissions"]))
        self.checks["quiet_permissions"] = c
        _row(g, "", _wrapping(c), T("Notifications, location, camera and microphone: a small sign in "
                                    "the address bar instead of a window. Notifications asked for "
                                    "without a click on the page are refused."))
        sites = QPushButton(T("Reset per-site exceptions (%d)") % (
            len(self.cfg["site_levels"]) + len(self.cfg["site_noscript"])))
        sites.clicked.connect(lambda: (self.cfg["site_levels"].clear(),
                                       self.cfg["site_noscript"].clear(),
                                       sites.setText(T("Reset per-site exceptions (%d)") % 0)))
        perms = QPushButton(T("Site permissions…"))
        perms.clicked.connect(self.app.show_permissions)
        row = QHBoxLayout()
        row.addWidget(sites)
        row.addWidget(perms)
        row.addStretch(1)
        _row(g, "", row, T("Forget the protection levels and blocked scripts chosen for single sites, "
                           "or see what each site may use."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _passwords(self):
        """Passwords (1.1.45, the owner: "tutte le voci relative alla password ... nella sua parte di
        impostazioni"): the password manager's switch (it was a card of I.K.E. extensions), the way
        to its window and to the generator, and every option of it (they were in that window)."""
        from .passwords import GeneratorDialog
        from .vaultlock import CHOICES, minutes_of
        w = QWidget()
        lay = QVBoxLayout(w)
        f = QFormLayout()
        self._ext_row(f, "passwords")
        row = QHBoxLayout()
        for label, slot in ((T("Passwords…"), self.app.show_passwords),
                            (T("Generator…"), lambda: GeneratorDialog(self).exec())):
            button = QPushButton(label)
            button.clicked.connect(slot)
            row.addWidget(button)
        row.addStretch(1)
        _row(f, "", row, T("Saved logins, password generator, import and export"))
        self._check(f, "passwords_offer_save", T("Offer to save passwords when I sign in"))
        lay.addLayout(f)
        box, g = self._group(T("Protection"))
        self._check(g, "pw_breach_check", T("Check passwords against known data breaches (Have I Been Pwned)"),
                    T("When a password is saved or filled in, only the first 5 characters of its "
                      "SHA-1 fingerprint are sent to api.pwnedpasswords.com; the password never "
                      "leaves this computer. Off by default."))
        self.lock_after = QComboBox()
        for m in CHOICES:
            self.lock_after.addItem(T("Never") if not m else T("%d minutes") % m, m)
        self.lock_after.setCurrentIndex(CHOICES.index(minutes_of(self.cfg)))
        # its long name beside it (as a form's label it narrowed every row), wrapping where a language
        # makes it longer than the page (Tamil, on GitHub's Arch run)
        name = _WrapLabel(T("Lock the vault when I.K.E. is not used for"))
        name.setWordWrap(True)
        name.setBuddy(self.lock_after)
        row = QWidget()                  # a widget: the form gives a layout no taller row for a wrapped text
        after = QHBoxLayout(row)
        after.setContentsMargins(0, 0, 0, 0)
        after.addWidget(name)
        after.addWidget(self.lock_after, 0, Qt.AlignmentFlag.AlignTop)
        after.addStretch(1)
        _row(g, "", row)
        self._check(g, "pw_lock_screen", T("Lock the vault when the screen is locked or the computer sleeps"),
                    T("The vault is encrypted with AES-256; the key comes from your "
                      "master password (scrypt). Without it the data cannot be read."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _ext_row(self, form, ext_id, text=""):
        """The switch of an I.K.E. extension in a row of form, on the page where its feature is used
        (1.1.45, the owner: each feature on its own page, no option twice; 1.1.48: every one but
        EXTENSION_CARDS), with the button of its own window's options; text: its name there."""
        from . import ikeextensions
        e = ikeextensions.BY_ID[ext_id]
        sw = Switch(text or T(e.name))
        sw.setChecked(ikeextensions.on(self.cfg, ext_id))
        self.ext_switch[ext_id] = sw
        field = _wrapping(sw)
        _row(form, "", field, T(e.description))
        if e.options:                             # after the ⓘ, before the room at the end
            field.layout().insertWidget(field.layout().count() - 1, self._options_button(e))
        return sw

    def _options_button(self, e):
        """"Options…" of an extension with a window of its own options (ikeextensions.Ext.options)."""
        b = QPushButton(T("Options…"))
        b.setToolTip(T("The options of “%s”") % T(e.name))
        b.clicked.connect(lambda _c=False, o=e.options: getattr(self.app, o)())
        return b

    def _check(self, form, key, text, hint=None):
        """A switch of a setting that is on or off, in a row of form; saved with the others (apply)."""
        c = Switch(text)
        c.setChecked(bool(self.cfg[key]))
        self.checks[key] = c
        _row(form, "", _wrapping(c), hint)

    def _extensions(self):
        """Extensions (1.1.48, the owner: only the real ones): a card for each of EXTENSION_CARDS,
        the options of dark mode for pages, then the experimental Chrome ones."""
        from . import ikeextensions
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(6)
        for ext_id in self.EXTENSION_CARDS:
            lay.addWidget(self._ext_card(ikeextensions.BY_ID[ext_id]))
        lay.addSpacing(8)
        self._dark_boxes(lay)
        lay.addWidget(self._chrome_box())
        lay.addStretch(1)
        return w

    def _ext_card(self, e):
        from . import ikeextensions
        card = QFrame()
        card.setObjectName("ike_ext_card")
        card.setProperty("ext", e.id)
        card.setFrameShape(QFrame.Shape.StyledPanel)
        row = QHBoxLayout(card)
        row.setContentsMargins(10, 6, 10, 6)
        pic = QLabel()
        pic.setPixmap(ikeextensions.icon(e).pixmap(QSize(28, 28), self.devicePixelRatioF()))
        pic.setFixedSize(34, 34)
        pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # 1.1.30 (the owner): the icon and the name on one line, in the middle of
        # the card's height (the name was at its top, above the icon's middle)
        row.addWidget(pic, 0, Qt.AlignmentFlag.AlignVCenter)
        text = QVBoxLayout()
        text.setSpacing(1)
        name = _WrapLabel(T(e.name))
        f = name.font()
        f.setBold(True)
        name.setFont(f)
        name.setWordWrap(True)
        text.addStretch(1)
        text.addLayout(_info_row(name, T(e.description)))
        text.addStretch(1)
        row.addLayout(text, 1)
        if e.options:
            row.addWidget(self._options_button(e), 0, Qt.AlignmentFlag.AlignVCenter)
        sw = Switch()
        sw.setChecked(ikeextensions.on(self.cfg, e.id))
        sw.setAccessibleName(T(e.name))
        sw.setToolTip(T("On or off"))
        row.addWidget(sw, 0, Qt.AlignmentFlag.AlignVCenter)
        name.setBuddy(sw)
        self.ext_switch[e.id] = sw
        return card

    def _chrome_box(self):
        ebox = QGroupBox(T("Extensions (experimental, Chrome format)"))
        el = QVBoxLayout(ebox)
        self.ext_on = Switch(T("Enable experimental support for Chrome extensions (Manifest V3)"))
        self.ext_on.setChecked(bool(self.cfg["experimental_extensions"]))
        el.addWidget(_with_hint(self.ext_on, T(
            "With the Qt WebEngine version tested (6.11) enabling an extension "
            "crashes the engine, so this is off by default. If you turn it on and "
            "the browser crashes, I.K.E. switches it off again at the next start. "
            "Only Manifest V3 extensions can be loaded.")))
        self._ext_mgr = self.app.extension_manager() if self.cfg["experimental_extensions"] else None
        if self._ext_mgr is None:
            return ebox
        self.ext_list = QListWidget()
        self.ext_list.setMaximumHeight(90)
        el.addWidget(self.ext_list)
        erow = QHBoxLayout()
        self.ext_add = QPushButton(T("Install from folder…"))
        self.ext_zip = QPushButton(T("Install from ZIP…"))
        self.ext_rem = QPushButton(T("Remove selected"))
        self.ext_toggle = QPushButton(T("Turn on / off"))
        self.ext_panel = QPushButton(T("Open its panel"))
        self.ext_store = QPushButton(T("Chrome Web Store"))
        self.ext_toggle.clicked.connect(self._toggle_ext)
        self.ext_panel.clicked.connect(self._panel_ext)
        self.ext_store.clicked.connect(lambda: (self.app.active_window().open_web_store(),
                                                self.reject()))
        for b in (self.ext_store, self.ext_add, self.ext_zip, self.ext_toggle, self.ext_panel,
                  self.ext_rem):
            erow.addWidget(b)
        erow.addStretch(1)
        el.addLayout(erow)
        self.ext_add.clicked.connect(lambda: self._install_ext(True))
        self.ext_zip.clicked.connect(lambda: self._install_ext(False))
        self.ext_rem.clicked.connect(self._remove_ext)
        self._ext_mgr.installFinished.connect(self._ext_done)
        self._ext_mgr.uninstallFinished.connect(self._ext_done)
        self._fill_ext()
        return ebox

    def _drm_box(self):
        dbox = QGroupBox(T("DRM video (Widevine)"))
        dl = QVBoxLayout(dbox)
        self.drm_label = QLabel()
        self.drm_label.setWordWrap(True)
        dl.addWidget(self.drm_label)
        drow = QHBoxLayout()
        self.drm_install = QPushButton(T("Install with the package manager…"))
        self.drm_install.clicked.connect(self._drm_install)
        self.drm_remove = QPushButton(T("Remove the old copy"))
        self.drm_remove.clicked.connect(self._drm_remove)
        for b_ in (self.drm_install, self.drm_remove):
            drow.addWidget(b_)
        drow.addStretch(1)
        dl.addLayout(drow)
        self._drm_refresh()
        return dbox

    def _add_list_item(self, entry):
        it = QListWidgetItem("%s  —  %s" % (entry["name"], entry["url"]))
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked if entry.get("enabled", True)
                         else Qt.CheckState.Unchecked)
        it.setData(Qt.ItemDataRole.UserRole, dict(entry))
        self.lists.addItem(it)

    def _add_list(self):
        url, ok = QInputDialog.getText(self, T("Add list"), T("URL of the filter list:"))
        url = url.strip()
        if ok and url.startswith(("http://", "https://")):
            name = url.rsplit("/", 1)[-1] or url
            self._add_list_item({"name": name, "url": url, "group": "ads", "enabled": True})

    def _reset_lists(self):
        self.lists.clear()
        for entry in DEFAULT_LISTS:
            self._add_list_item(entry)

    def _fill_ext(self):
        self.ext_list.clear()
        for info in self._ext_mgr.extensions():
            if not info.isInstalled():
                continue  # engine-internal helpers (PDF viewer etc.)
            it = QListWidgetItem("%s %s%s" % ("●" if info.isEnabled() else "○", info.name(),
                                              ("  —  " + info.description())
                                              if info.description() else ""))
            it.setData(Qt.ItemDataRole.UserRole, info.id())
            self.ext_list.addItem(it)

    def _install_ext(self, folder):
        if folder:
            path = QFileDialog.getExistingDirectory(self, T("Extension folder (contains manifest.json)"))
        else:
            path, _f = QFileDialog.getOpenFileName(self, T("Extension archive"), "", "ZIP (*.zip)")
        if path:
            self._ext_mgr.installExtension(path)

    def _remove_ext(self):
        it = self.ext_list.currentItem()
        if not it:
            return
        for info in self._ext_mgr.extensions():
            if info.id() == it.data(Qt.ItemDataRole.UserRole):
                self._ext_mgr.uninstallExtension(info)

    def _selected_ext(self):
        it = self.ext_list.currentItem()
        if it:
            for info in self._ext_mgr.extensions():
                if info.id() == it.data(Qt.ItemDataRole.UserRole):
                    return info
        return None

    def _toggle_ext(self):
        info = self._selected_ext()
        if info is not None:
            self.app.enable_extension(self._ext_mgr, info, not info.isEnabled())
            self._fill_ext()

    def _panel_ext(self):
        info = self._selected_ext()
        if info is not None and not info.actionPopupUrl().isEmpty():
            win = self.app.new_window(urls=[info.actionPopupUrl()], popup=True)
            win.resize(420, 620)

    def _ext_done(self, info):
        if info.error():
            QMessageBox.warning(self, T("Extensions"), info.error())
        elif info.isInstalled() and not info.isEnabled():
            self.app.enable_extension(self._ext_mgr, info)
        self._fill_ext()

    # --- DRM (1.1.49: installed and updated by the system's package manager, see drm.py) ---------
    def _drm_refresh(self):
        import os

        from . import drm
        st = drm.status()
        if st["source"] == "system":
            text = T("Widevine %s from a system package is in use; the package manager keeps it up to date.") \
                % (st["version"] or "?")
            if st["old"]:
                text += " " + T("The copy an earlier I.K.E. downloaded is no longer used: you can remove it.")
        elif st["source"] == "ike":
            text = T("Widevine %s, downloaded by an earlier I.K.E. into its own folder, is in use. I.K.E. no "
                     "longer downloads or updates it: install the system package, which the package manager "
                     "keeps up to date.") % (st["version"] or "?")
        else:
            text = T("Widevine is not installed: Netflix, Prime Video and similar services will not play. "
                     "It can be installed as a system package, separate from I.K.E.")
        if st["path"] and os.environ.get("IKE_WIDEVINE") != st["path"]:
            text += " " + T("Restart I.K.E. to use it.")
        self.drm_label.setText(text)
        self.drm_install.setEnabled(st["source"] != "system")
        self.drm_remove.setEnabled(st["old"])
        return st

    def _drm_consent(self, helper):
        """The notice before anything is installed: only an explicit yes goes on."""
        box = self._drm_notice(helper)
        box.exec()
        return box.clickedButton() is box.yes

    def _drm_notice(self, helper):
        """What Widevine is and how it is installed (helper: an AUR helper does it, else by hand); Cancel is
        the default."""
        from . import drm
        box = QMessageBox(QMessageBox.Icon.Information, T("DRM video (Widevine)"),
                          T("Widevine is a proprietary component of Google, separate from I.K.E. and subject "
                            "to its own licence terms. I.K.E. does not ship it and does not download it: the "
                            "system package %s fetches it from Google, and your package manager installs it "
                            "and keeps it up to date.") % drm.PACKAGE, parent=self)
        notes = [T("The licence text Google ships with the module says that it may not be used, modified, "
                   "sold or distributed without a separate licence agreement with Google. I.K.E. cannot tell "
                   "you whether your use is allowed: install it only if you accept Google's terms.")]
        if helper:
            notes.append(T("%s comes from the AUR, which Arch Linux does not check: read its build file "
                           "(PKGBUILD) when the AUR helper shows it.") % drm.PACKAGE)
            notes.append(T("A terminal opens and asks for your password there; I.K.E. itself never runs "
                           "as administrator."))
        box.setInformativeText("\n\n".join(notes))
        box.yes = box.addButton(T("I accept, continue"), QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(box.addButton(QMessageBox.StandardButton.Cancel))
        return box

    def _drm_install(self):
        from . import drm
        argv = drm.install_command()
        if not self._drm_consent(bool(argv)):
            return
        if not (argv and drm.run_in_terminal(argv, T("Press Enter to close this window."))):
            self._drm_manual()
            return
        self.drm_label.setText(T("Installing Widevine in the terminal… I.K.E. finds it by itself when it is done."))
        self._drm_wait = QTimer(self)
        self._drm_wait.timeout.connect(self._drm_check)
        self._drm_wait.start(2000)

    def _drm_check(self):
        """While the terminal installs it: the package found, I.K.E. offers to restart to use it."""
        from . import drm
        if drm.status()["source"] != "system":
            return
        self._drm_wait.stop()
        st = self._drm_refresh()
        if QMessageBox.question(
                self, T("DRM video (Widevine)"),
                T("Widevine %s is installed. I.K.E. has to restart to use it; your tabs will be "
                  "reopened. Restart now?") % (st["version"] or "?")) == QMessageBox.StandardButton.Yes:
            self.app.restart()

    def _drm_manual(self):
        from . import drm
        box = QMessageBox(QMessageBox.Icon.Information, T("DRM video (Widevine)"),
                          T("I.K.E. cannot install Widevine on this system by itself. To build the AUR "
                            "package %s by hand, run in a terminal:") % drm.PACKAGE, parent=self)
        box.setInformativeText(drm.manual_steps() + "\n\n" + T(
            "On another distribution, install its own Widevine package. I.K.E. finds it by itself "
            "the next time it starts."))
        box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.exec()

    def _drm_remove(self):
        from . import drm
        st = drm.status()
        text = T("Delete the copy of Widevine that an earlier I.K.E. downloaded into %s?") % drm.OWN_DIR
        if st["source"] == "ike":
            text += " " + T("Netflix and similar services will not play until the system package is installed.")
        if QMessageBox.question(self, T("DRM video (Widevine)"), text,
                                defaultButton=QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            drm.remove_old_copy()
        self._drm_refresh()

    def _downloads(self):
        w = QWidget()
        f = QFormLayout(w)
        self.dl_dir = QLineEdit(self.cfg["download_dir"])
        self.dl_dir.setPlaceholderText(str(self.app.download_dir()))
        browse = QPushButton(T("Choose…"))
        browse.clicked.connect(lambda: self.dl_dir.setText(
            QFileDialog.getExistingDirectory(self, T("Download folder")) or self.dl_dir.text()))
        row = QHBoxLayout()
        row.addWidget(self.dl_dir, 1)
        row.addWidget(browse)
        self.dl_ask = Switch(T("Always ask where to save files"))
        self.dl_ask.setChecked(self.cfg["ask_download_location"])
        _row(f, T("Download folder"), row, T("Where files are saved. Empty: your Downloads folder."))
        _row(f, "", self.dl_ask, T("A window asks where to save each file, and under which name."))
        return w

    # --- apply -------------------------------------------------------
    def apply(self):
        """OK and Apply: every page's choices into the settings, in the order of the pages; the
        settings saved; then what changed is shown (themes, the new tab pages, the extensions)."""
        cfg = self.cfg
        self._apply_general()
        look, page_look = self._looks(), self._newtab_look()
        self._apply_appearance(look)
        switched = self._apply_extensions()
        self._apply_window()
        self._apply_dark()
        theme_was = self._apply_search()
        self._apply_protection()
        self._apply_tabs_and_system()
        self._apply_newtab()
        cfg["download_dir"] = self.dl_dir.text().strip()
        cfg["ask_download_location"] = self.dl_ask.isChecked()
        bg_look = self._apply_background()
        from . import ikeextensions, newtabbg
        cfg.save()
        self.app.settings_changed()
        if theme_was != cfg["search_theme"]:
            self.app.search_theme_changed()
        if switched:
            ikeextensions.changed(self.app, switched, settings_applied=True)
        if bg_look != newtabbg.style(cfg) or page_look != self._newtab_look():
            self.app.reload_newtabs()

    def _looks(self):
        """What the icons and the colours follow: changed, they are drawn again."""
        return [self.cfg[k] for k in ("icon_theme", "ui_scheme")]

    def _newtab_look(self):
        """What the new tab pages show: changed, the open ones are drawn again."""
        cfg = self.cfg
        return [cfg[k] for k in ("newtab_tiles", "blocked_counter", "ui_scheme", "newtab_arcs", "newtab_earth_grid")] \
            + [list(cfg["newtab_tiles_hidden"])]

    def _apply_general(self):
        """General and Language: the language, the start, mail, the graphics card, home, tabs."""
        cfg = self.cfg
        cfg["language"] = self.language.currentData()
        cfg["accept_language"] = self.accept_lang.text().strip()          # empty: the system's languages
        cfg["startup"] = self.startup.currentData()
        cfg["mail_handler"] = self.mail.currentData()
        cfg["gpu_all"] = self.gpu_all.isChecked()
        cfg["gpu_nvidia_video"] = self.nvidia_video.isChecked()
        cfg["homepage"] = self.homepage.text().strip() or "ike:newtab"
        cfg["tabs_position"] = self.tabs_pos.currentData()

    def _apply_appearance(self, look):
        """The icons, the colours and the new tab page's tiles; icons and colours drawn again if changed."""
        cfg = self.cfg
        cfg["icon_theme"] = self.icon_theme.currentData()
        cfg["ui_scheme"] = self.ui_scheme.currentData()
        cfg["newtab_tiles"] = self.nt_tiles.currentData()
        cfg["blocked_counter"] = self.nt_counter.currentData()
        if self.nt_unhide.property("clear"):
            cfg["newtab_tiles_hidden"] = []
            self.nt_unhide.setProperty("clear", False)
        if look != self._looks():
            from . import icons, themes
            icons.apply_scheme(cfg)
            themes.apply(cfg)
            icons.setup(cfg)

    def _apply_extensions(self):
        """I.K.E. extensions: each switch is its own setting (ikeextensions.py); the ones switched."""
        cfg = self.cfg
        from . import ikeextensions
        switched = []
        for e in ikeextensions.EXTENSIONS:
            on = self.ext_switch[e.id].isChecked()
            if ikeextensions.on(cfg, e.id) != on:
                switched.append(e.id)
            cfg[e.key] = on
        return switched

    def _apply_window(self):
        """The window: menu bar, bookmarks bar, title bar, effects, toolbar, zoom, dark PDFs."""
        cfg = self.cfg
        cfg["show_menubar"] = self.menubar.isChecked()
        cfg["bookmarks_bar"] = self.bookbar.currentData()
        cfg["system_titlebar"] = self.titlebar.isChecked()
        cfg["vtabs_autohide"] = self.vauto.isChecked()
        cfg["start_maximized"] = self.maximized.isChecked()
        previous_effects = cfg["ui_effects"]
        cfg["ui_effects"] = self.effects.isChecked()
        from . import cybereffects
        if cybereffects.store(cfg, getattr(self, "_cyber_choices", {})) or previous_effects != cfg["ui_effects"]:
            for win in self.app.windows:
                cybereffects.cancel(win)
        cfg["site_tint"] = self.site_tint.isChecked()
        cfg["toolbar_hidden"] = [k for k, c in self.tb_btns.items() if not c.isChecked()]
        cfg["default_zoom"] = round(self.zoom.value(), 2)
        if cfg["dark_pdf"] != self.dark_pdf.isChecked():
            cfg["dark_pdf"] = self.dark_pdf.isChecked()
            from .webview import dark_pdf
            for win in self.app.windows:              # the PDFs already open change at once
                for view in win.all_views():
                    dark_pdf(view, cfg["dark_pdf"])

    def _apply_dark(self):
        """Dark mode: its choice and engine (after OK, by the application) and the engine's look."""
        cfg = self.cfg
        dark_choice, dark_engine = self.dark.currentData(), self.dark_engine.currentData()
        if dark_choice != cfg["dark_mode"] or dark_engine != cfg["dark_engine"]:
            app, win = self.app, self.parent()          # after OK the window is gone (done)
            QTimer.singleShot(0, lambda: app.set_dark_mode(dark_choice, win, dark_engine))
        from . import darkengine
        look = darkengine.clean_look({"style": self.de_style.currentData(), "detect": self.de_detect.isChecked(),
                                      **{k: sl.value() for k, (sl, _r) in self.de_sliders.items()}})
        if look != darkengine.clean_look(cfg["dark_engine_look"]):
            cfg["dark_engine_look"] = look
            self.app.engine_look_changed()

    def _apply_search(self):
        """Search: the engines, the suggestions and the theme's colours; the theme's choice before."""
        cfg = self.cfg
        engines = self._engine_rows()
        if engines:
            cfg["search_engines"] = engines
            cfg["default_engine"] = self.default_engine.currentText() or engines[0]["name"]
        cfg["search_suggestions"] = self.suggest.isChecked()
        theme_was = cfg["search_theme"]
        cfg["search_theme"] = self.search_theme.isChecked()
        return theme_was

    def _apply_protection(self):
        """Protection: the level, its switches, passwords, DNS, the filter lists."""
        cfg = self.cfg
        cfg["shield_level"] = self.level.currentData()
        for key, c in {**self.checks, **self.comp}.items():
            cfg[key] = c.isChecked()
        cfg["pw_lock_minutes"] = int(self.lock_after.currentData())
        idx = self.doh.findText(self.doh.currentText())
        cfg["doh"] = self.doh.itemData(idx) if idx >= 0 else self.doh.currentText().strip()
        lists = []
        for i in range(self.lists.count()):
            it = self.lists.item(i)
            entry = it.data(Qt.ItemDataRole.UserRole)
            entry["enabled"] = it.checkState() == Qt.CheckState.Checked
            lists.append(entry)
        cfg["filter_lists"] = lists
        cfg["custom_filters"] = self.custom.toPlainText()
        cfg["auto_update"] = self.auto_update.isChecked()
        cfg["login_compat"] = self.login_compat.isChecked()

    def _apply_tabs_and_system(self):
        """Tabs, updates, spelling, translation, history, pages, permissions (blocked at once), containers."""
        cfg = self.cfg
        cfg["lazy_restore"] = self.lazy.isChecked()
        for key, c in self.di.items():
            cfg[key] = c.isChecked()
        cfg["tab_sleep_minutes"] = self.sleep.value()
        cfg["app_updates"] = self.upd.currentData()
        cfg["update_channel"] = self.channel.currentData()
        cfg["spellcheck"] = self.spellcheck.isChecked()
        cfg["translate_tier"] = self.translation_tier.currentData()
        cfg["history_keep_days"] = int(self.history_keep.currentData())
        cfg["autoplay_block"] = self.autoplay.isChecked()
        cfg["mouse_gestures"] = self.gestures.isChecked()
        cfg["smooth_scrolling"] = self.smooth.isChecked()
        cfg["battery_saver"] = self.battery_saver.isChecked()
        cfg["perm_block"] = [k for k, c in self.perm_block.items() if c.isChecked()]
        from .webview import enforce_blocks
        for prof in self.app.all_profiles():
            enforce_blocks(prof, cfg)         # the sites allowed before are blocked too (1.1.34)
        cfg["experimental_extensions"] = self.ext_on.isChecked()
        old = {c["name"]: c["color"] for c in cfg["containers"]}
        palette = ["#3daee9", "#f67400", "#27ae60", "#9b59b6", "#da4453", "#fdbc4b", "#1abc9c"]
        names = [n.strip() for n in self.containers.text().split(",") if n.strip()]
        cfg["containers"] = [{"name": n, "color": old.get(n, palette[i % len(palette)])}
                             for i, n in enumerate(dict.fromkeys(names))]

    def _apply_newtab(self):
        """The new tab page's clock, greeting and weather (forgotten when its place or unit changed)."""
        cfg = self.cfg
        cfg["newtab_clock"] = self.nt_clock.isChecked()
        cfg["newtab_greeting"] = self.nt_greeting.isChecked()
        cfg["newtab_greeting_tone"] = self.nt_tone.currentData()
        cfg["greeting_holidays"] = [i for i, sw in self.nt_holidays.items() if sw.isChecked()]
        before = (cfg["weather_city"], cfg["weather_lat"], cfg["weather_lon"], cfg["weather_unit"])
        cfg["weather_unit"] = self.unit.currentData()
        cfg["weather_wind_unit"] = self.wind_unit.currentData()          # 1.1.25: the new tab reads them as it is drawn
        cfg["weather_pressure_unit"] = self.pressure_unit.currentData()
        if self._city_pick is not None:
            cfg["weather_city"] = self._city_pick["name"]
            cfg["weather_lat"] = round(self._city_pick["lat"], 2)
            cfg["weather_lon"] = round(self._city_pick["lon"], 2)
            self.city.setText(cfg["weather_city"])
            self._city_pick = None
            self._show_found(False)
        elif not self.city.text().strip():
            cfg["weather_city"], cfg["weather_lat"], cfg["weather_lon"] = "", None, None
        if before != (cfg["weather_city"], cfg["weather_lat"], cfg["weather_lon"], cfg["weather_unit"]):
            self.app.weather.forget()

    def _apply_background(self):
        """The new tab page's photo and its look; the look before."""
        cfg = self.cfg
        from . import newtabbg
        look = newtabbg.style(cfg)
        problem = ""
        if self._bg_choice == "":
            newtabbg.remove_photo(cfg)
        elif self._bg_choice == newtabbg.DEFAULT:
            newtabbg.use_default(cfg)
        elif self._bg_choice:
            problem = newtabbg.set_photo(cfg, self._bg_choice)
        self._bg_choice = None
        self._show_background(self._bg_shown(cfg))
        if problem:
            self.bg_info.setText(T(problem))
        cfg["newtab_bg_fit"] = self.bg_fit.currentData()
        cfg["newtab_bg_veil"] = self.bg_veil.value()
        cfg["newtab_arcs"] = self.bg_arcs.currentData()
        cfg["newtab_earth_grid"] = self.bg_grid.isChecked()
        return look


class UserScriptsDialog(QDialog):
    """The installed user scripts (Settings → Extensions → User scripts → Options…).
    Whether they run at all is the extension's switch (userscripts_enabled)."""

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.cfg = app.config
        self.setWindowTitle(T("User scripts") + " — I.K.E.")
        self.resize(780, 460)
        lay = QVBoxLayout(self)
        lay.addWidget(self._userscripts(), 1)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _userscripts(self):
        us = self.app.userscripts
        w = QWidget()
        lay = QVBoxLayout(w)
        info = QLabel(T(
            "A user script changes the pages it is written for. Install one from a file or from its "
            "address (for example from Greasy Fork), or simply open a link ending in “.user.js”. "
            "Installed scripts are checked for new versions once a day."))
        info.setWordWrap(True)
        lay.addLayout(_info_row(info, T("Whether they run at all: the “User scripts” switch in "
                                        "Settings → Extensions."), stretch=True))
        self.us_list = QTreeWidget()
        self.us_list.setItemDelegate(SwitchDelegate(self.us_list))   # a switch in place of the tick (1.1.21)
        self.us_list.setRootIsDecorated(False)
        self.us_list.setHeaderLabels([T("Script"), T("Version"), T("Runs on")])
        self.us_list.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.us_list.itemChanged.connect(self._us_toggled)
        lay.addWidget(self.us_list, 1)
        row = QHBoxLayout()
        for label, slot in ((T("Install from file…"), self._us_file),
                            (T("Install from address…"), self._us_url),
                            (T("Remove"), self._us_remove),
                            (T("Check for updates now"), lambda: us.check_updates(force=True)),
                            (T("Open the scripts folder"), self._us_folder)):
            b = QPushButton(label)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        us.changed.connect(self._us_fill)
        self.destroyed.connect(lambda *_: self._us_disconnect(us))
        self._us_fill()
        return w

    def _us_disconnect(self, us):
        try:
            us.changed.disconnect(self._us_fill)
        except (TypeError, RuntimeError):
            pass

    def _us_fill(self):
        us = self.app.userscripts
        self.us_list.blockSignals(True)
        self.us_list.clear()
        for sid, s in us.listing():
            where = s.get("match", []) + s.get("include", [])
            it = QTreeWidgetItem([s["name"], s.get("version", ""),
                                  ", ".join(where[:3]) + (" …" if len(where) > 3 else "")
                                  if where else T("every site")])
            it.setData(0, Qt.ItemDataRole.UserRole, sid)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(0, Qt.CheckState.Checked if s.get("enabled", True) else Qt.CheckState.Unchecked)
            it.setToolTip(0, s.get("description", ""))
            self.us_list.addTopLevelItem(it)
        self.us_list.blockSignals(False)

    def _us_toggled(self, item, column):
        if column == 0:
            self.app.userscripts.set_enabled(item.data(0, Qt.ItemDataRole.UserRole),
                                             item.checkState(0) == Qt.CheckState.Checked)

    def _us_file(self):
        path, _f = QFileDialog.getOpenFileName(self, T("Install a user script"), "",
                                               T("User scripts (*.user.js *.js)"))
        if not path:
            return
        try:
            text = Path(path).read_text("utf-8", "replace")
        except OSError as exc:
            QMessageBox.warning(self, "I.K.E.", str(exc))
            return
        self.app.userscripts.offer(self, text=text)

    def _us_url(self):
        url, ok = QInputDialog.getText(self, "I.K.E.", T("Address of the user script:"))
        if ok and url.strip():
            self.app.userscripts.offer(self, url=url.strip())

    def _us_remove(self):
        it = self.us_list.currentItem()
        if it is None:
            return
        if QMessageBox.question(self, "I.K.E.", T("Remove the user script “%s”?") % it.text(0)) \
                == QMessageBox.StandardButton.Yes:
            self.app.userscripts.remove(it.data(0, Qt.ItemDataRole.UserRole))

    def _us_folder(self):
        from .userscripts import DIR
        DIR.mkdir(parents=True, exist_ok=True)
        self.app.handoff.open_file(DIR, self)


class ThemeEditor(QDialog):
    """Colours and font of the interface, shown live; saved as a user theme."""

    LABELS = (("background", "Background"), ("text", "Text"), ("accent", "Accent"),
              ("toolbar", "Toolbars"), ("tabs", "Tabs"))

    def __init__(self, app, start, parent=None):
        from PyQt6.QtWidgets import QFontComboBox

        from . import themes
        super().__init__(parent)
        self.app = app
        self.cfg = app.config
        self.setWindowTitle(T("Customize the interface"))
        self.user_name = start[5:] if (start or "").startswith("user:") else ""
        theme = None
        if start.startswith("theme:"):
            theme = themes.BUILTIN.get(start[6:])
        elif self.user_name:
            theme = (self.cfg["ui_themes"] or {}).get(self.user_name)
        if not themes.valid(theme):
            theme = self._from_palette()
        self.theme = {k: theme[k] for k in themes.COLOURS}
        self.theme["font_family"] = theme.get("font_family", "")
        self.theme["font_size"] = int(theme.get("font_size") or 0)

        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.swatches = {}
        for key, label in self.LABELS:
            b = QPushButton()
            b.setMinimumWidth(140)
            b.clicked.connect(lambda _c=False, k=key: self._pick(k))
            self.swatches[key] = b
            form.addRow(T(label), b)
        self.sys_font = Switch(T("Use the system font"))
        self.sys_font.setChecked(not self.theme["font_family"])
        self.family = QFontComboBox()
        from . import fontallow
        for i in range(self.family.count()):       # a family hidden from pages, by its plain name
            self.family.setItemText(i, fontallow.plain(self.family.itemText(i)))
        if self.theme["font_family"]:
            from PyQt6.QtGui import QFont
            self.family.setCurrentFont(QFont(self.theme["font_family"]))
        self.size = QSpinBox()
        self.size.setRange(0, 32)
        self.size.setSpecialValueText(T("System size"))
        self.size.setValue(self.theme["font_size"])
        form.addRow(T("Font"), self.sys_font)
        form.addRow("", self.family)
        form.addRow(T("Font size"), self.size)
        lay.addLayout(form)
        note = QLabel(T("Changes are shown at once. Save them as a theme to keep them."))
        note.setWordWrap(True)
        lay.addWidget(note)
        box = QDialogButtonBox()
        self.save_btn = box.addButton(T("Save as…"), QDialogButtonBox.ButtonRole.AcceptRole)
        self.del_btn = box.addButton(T("Delete"), QDialogButtonBox.ButtonRole.DestructiveRole)
        self.del_btn.setEnabled(bool(self.user_name))
        box.addButton(QDialogButtonBox.StandardButton.Cancel)
        self.save_btn.clicked.connect(self._save)
        self.del_btn.clicked.connect(self._delete)
        box.rejected.connect(self.reject)
        lay.addWidget(box)

        self.sys_font.toggled.connect(self._changed)
        self.family.currentFontChanged.connect(self._changed)
        self.size.valueChanged.connect(self._changed)
        self._changed()

    @staticmethod
    def _from_palette():
        """Start from the colours on screen now."""
        from PyQt6.QtGui import QGuiApplication, QPalette
        pal = QGuiApplication.palette()
        R = QPalette.ColorRole
        bg = pal.color(R.Window).name()
        return {"background": bg, "text": pal.color(R.WindowText).name(),
                "accent": pal.color(R.Highlight).name(), "toolbar": bg, "tabs": bg}

    def _paint_swatches(self):
        from PyQt6.QtGui import QColor
        for key, b in self.swatches.items():
            from .themes import _on
            c = QColor(self.theme[key])
            fg = _on(c).name()
            b.setText(c.name())
            b.setStyleSheet("QPushButton { background:%s; color:%s; border:1px solid %s;"
                            " border-radius:5px; padding:4px 10px; }" % (c.name(), fg, fg))

    def _pick(self, key):
        from PyQt6.QtGui import QColor
        from PyQt6.QtWidgets import QColorDialog
        c = QColorDialog.getColor(QColor(self.theme[key]), self, T(dict(self.LABELS)[key]))
        if c.isValid():
            self.theme[key] = c.name()
            self._changed()

    def _changed(self, *_):
        from . import themes
        self.family.setEnabled(not self.sys_font.isChecked())
        self.theme["font_family"] = "" if self.sys_font.isChecked() else self.family.currentFont().family()
        self.theme["font_size"] = self.size.value()
        self._paint_swatches()
        themes.apply(self.cfg, preview=dict(self.theme))      # live preview

    def _save(self):
        name, ok = QInputDialog.getText(self, T("Save as…"), T("Theme name:"), text=self.user_name)
        if ok and store_user_theme(self, self.cfg, name, self.user_name, dict(self.theme)):
            self.accept()

    def _delete(self):
        if delete_user_theme(self, self.cfg, self.user_name):
            self.accept()

    def reject(self):
        from . import themes
        themes.apply(self.cfg)          # undo the preview
        super().reject()


def store_user_theme(parent, cfg, name, old, theme):
    """Save theme as the user's theme name (old: the name it is edited under) and use it, once the
    name is checked: not a ready-made theme's, another of the user's only if they agree.
    True when saved. Shared by the two theme editors (ThemeEditor, picturetheme.py)."""
    from . import themeart, themes
    name = (name or "").strip()[:60]
    if not name:
        return False
    mine = dict(cfg["ui_themes"] or {})
    if name.lower() in {label.lower() for _k, label in themes.names()}:
        QMessageBox.warning(parent, T("Customize the interface"),
                            T("This name belongs to a ready-made theme. Choose another one."))
        return False
    if name in mine and name != old and QMessageBox.question(
            parent, T("Customize the interface"),
            T("A theme called “%s” already exists. Replace it?") % name) != QMessageBox.StandardButton.Yes:
        return False
    mine[name] = theme
    cfg["ui_themes"] = mine
    cfg["ui_scheme"] = "user:" + name
    cfg.save()
    themeart.forget_unused(cfg)          # a picture the theme used before and no theme uses now
    themes.apply(cfg)
    return True


def delete_user_theme(parent, cfg, name):
    """Delete the user's theme name, once they agree, with I.K.E.'s copy of its picture. True when deleted."""
    from . import themeart, themes
    if QMessageBox.question(parent, T("Customize the interface"),
                            T("Delete the theme “%s”?") % name) != QMessageBox.StandardButton.Yes:
        return False
    mine = dict(cfg["ui_themes"] or {})
    mine.pop(name, None)
    cfg["ui_themes"] = mine
    if cfg["ui_scheme"] == "user:" + name:
        cfg["ui_scheme"] = "system"
    cfg.save()
    themeart.forget_unused(cfg)
    themes.apply(cfg)
    return True


class LanguageDownloadDialog(QDialog):
    """Lists the language packs published next to the program updates."""

    def __init__(self, app, parent=None):
        super().__init__(parent)
        from .updater import source
        self.app = app
        self.installed = None
        self.setWindowTitle(T("Download languages"))
        self.resize(420, 420)
        lay = QVBoxLayout(self)
        self.info = QLabel(T("Loading the list…"))
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        self.list = QListWidget()
        lay.addWidget(self.list, 1)
        self.go = QPushButton(T("Install selected language"))
        self.go.clicked.connect(self._install)
        self.go.setEnabled(False)
        lay.addWidget(self.go)
        base = app.config["lang_url"] or (source().get("url", "").rstrip("/") + "/lang"
                                          if source().get("url") else "")
        self.base = base.rstrip("/")
        if not self.base:
            self.info.setText(T("No download address for language packs is configured yet "
                                "(it is published together with the program updates). You can "
                                "install a pack from a file instead."))
            return
        self._get(self.base + "/index.json", self._index)

    def _get(self, url, done):
        from PyQt6.QtNetwork import QNetworkReply, QNetworkRequest
        req = QNetworkRequest(QUrl(url))
        req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                         QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        reply = self.app.network.get(req)
        # the download belongs to the window: closed before the answer, the
        # request goes with it, and a late answer touches nothing of it (1.1.21:
        # a window closed while the list was coming wrote to a deleted label)
        reply.setParent(self)

        def finished():
            from PyQt6 import sip
            if sip.isdeleted(self) or sip.isdeleted(reply):
                return
            ok = reply.error() == QNetworkReply.NetworkError.NoError
            data = bytes(reply.readAll()) if ok else None
            reply.deleteLater()
            done(data)
        reply.finished.connect(finished)

    def _index(self, data):
        import json
        try:
            entries = json.loads(data.decode("utf-8"))
        except _LANG_FILE_ERRORS:
            self.info.setText(T("Could not load the list of languages."))
            return
        self.info.setText(T("Languages available for download:"))
        for e in entries:
            if isinstance(e, dict) and e.get("code") and e.get("file"):
                it = QListWidgetItem("%s (%s)" % (e.get("name") or e["code"], e["code"]))
                it.setData(Qt.ItemDataRole.UserRole, e["file"])
                self.list.addItem(it)
        self.go.setEnabled(self.list.count() > 0)

    def _install(self):
        it = self.list.currentItem()
        if it:
            self.go.setEnabled(False)
            self._get(self.base + "/" + it.data(Qt.ItemDataRole.UserRole), self._pack)

    def _pack(self, data):
        from . import i18n
        self.go.setEnabled(True)
        try:
            self.installed = i18n.install_pack(data)
        except _LANG_FILE_ERRORS as exc:
            QMessageBox.warning(self, "I.K.E.", T("This is not a valid language pack: %s") % exc)
            return
        self.accept()


class HistoryDialog(QDialog):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(T("History") + " — I.K.E.")
        self.resize(820, 560)
        lay = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(T("Search history"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.fill)
        lay.addWidget(self.search)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([T("Title"), T("Address"), T("Last visit")])
        # 1.1.24: grouped by day (Today, Yesterday, then the dates as the language writes them)
        self.tree.setRootIsDecorated(True)
        self.tree.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        self.tree.setColumnWidth(0, 300)
        self.tree.setColumnWidth(1, 340)
        self.tree.itemActivated.connect(lambda it, _c: self._open(it))
        lay.addWidget(self.tree, 1)
        row = QHBoxLayout()
        dele = QPushButton(T("Delete selected"))
        clear = QPushButton(T("Clear all history"))
        dele.clicked.connect(self._delete)
        # (the downloads list is history too, 1.1.25)
        clear.clicked.connect(lambda: (self.app.storage.clear_history(), self.app.forget_downloads(), self.fill()))
        row.addWidget(dele)
        row.addWidget(clear)
        row.addStretch(1)
        lay.addLayout(row)
        self.fill()

    @staticmethod
    def day_name(day, today, locale):
        """"Today", "Yesterday", or the date written as the interface's language does."""
        if day == today:
            return T("Today")
        if day == today.addDays(-1):
            return T("Yesterday")
        from PyQt6.QtCore import QLocale
        return locale.toString(day, QLocale.FormatType.LongFormat)

    def fill(self, *_):
        from PyQt6.QtCore import QDate, QDateTime, QLocale

        from . import i18n
        self.tree.clear()
        locale = QLocale(i18n.current())
        today = QDate.currentDate()
        bold = self.tree.font()
        bold.setBold(True)
        # 1.1.25 (the owner): every page with its site's icon, as in the History menu (the stored
        # icon, nothing fetched for it), the generic globe otherwise; each day with a calendar
        from PyQt6.QtWidgets import QStyle

        from .icons import themed as icon
        globe = icon(("globe", "web-browser-symbolic"), QStyle.StandardPixmap.SP_FileIcon)
        calendar = icon(("view-calendar-day", "x-office-calendar", "view-calendar"), QStyle.StandardPixmap.SP_DirIcon)
        group, group_day = None, None
        for url, title, last in self.app.storage.history(self.search.text()):
            when = QDateTime.fromSecsSinceEpoch(int(last))
            day = when.date()
            if day != group_day:
                group_day = day
                group = QTreeWidgetItem(self.tree, [self.day_name(day, today, locale)])
                group.setFlags(Qt.ItemFlag.ItemIsEnabled)          # a heading: never opened nor deleted
                group.setFont(0, bold)
                group.setFirstColumnSpanned(True)
                group.setExpanded(True)
                group.setIcon(0, calendar)
            page = QTreeWidgetItem(group, [title or url, url,
                                           locale.toString(when.time(), QLocale.FormatType.ShortFormat)])
            fav = self.app.favicons.icon(url)
            page.setIcon(0, globe if fav.isNull() else fav)

    def _open(self, item):
        win = self.app.active_window()
        if win and item.text(1):
            win.add_tab(item.text(1))
            win.activateWindow()

    def _delete(self):
        for it in self.tree.selectedItems():
            if it.text(1):
                self.app.storage.delete_history(it.text(1))
        self.fill()


class BookmarksDialog(QDialog):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(T("Bookmarks") + " — I.K.E.")
        self.resize(760, 520)
        lay = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([T("Title"), T("Address")])
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnWidth(0, 320)
        self.tree.itemActivated.connect(lambda it, _c: self._open(it))
        lay.addWidget(self.tree, 1)
        row = QHBoxLayout()
        for label, slot in ((T("Add…"), self._add), (T("Rename…"), self._rename),
                            (T("Remove selected"), self._remove),
                            (T("Import HTML…"), self._import), (T("Export HTML…"), self._export)):
            b = QPushButton(label)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self.fill()

    def fill(self):
        self.tree.clear()
        for url, title, _folder in self.app.storage.bookmarks():
            it = QTreeWidgetItem(self.tree, [title or url, url])
            ic = self.app.favicons.icon(url)
            if not ic.isNull():
                it.setIcon(0, ic)
        self.app.refresh_windows()

    def _open(self, item):
        win = self.app.active_window()
        if win:
            win.add_tab(item.text(1))
            win.activateWindow()

    def _add(self):
        url, ok = QInputDialog.getText(self, T("Add bookmark"), T("Address:"))
        if ok and url.strip():
            u = QUrl.fromUserInput(url.strip()).toString()
            self.app.storage.add_bookmark(u, u)
            self.fill()

    def _rename(self):
        it = self.tree.currentItem()
        if not it:
            return
        title, ok = QInputDialog.getText(self, T("Rename bookmark"), T("Title:"), text=it.text(0))
        if ok and title.strip():
            self.app.storage.add_bookmark(it.text(1), title.strip())
            self.fill()

    def _remove(self):
        it = self.tree.currentItem()
        if it:
            self.app.storage.remove_bookmark(it.text(1))
            self.fill()

    def _import(self):
        path, _f = QFileDialog.getOpenFileName(self, T("Import bookmarks"), "", "HTML (*.html *.htm)")
        if path:
            n = self.app.storage.import_bookmarks_html(
                Path(path).read_text("utf-8", "replace"))
            self.fill()
            QMessageBox.information(self, "I.K.E.", T("%d bookmarks imported.") % n)

    def _export(self):
        path, _f = QFileDialog.getSaveFileName(self, T("Export bookmarks"), "bookmarks.html",
                                               "HTML (*.html)")
        if path:
            Path(path).write_text(self.app.storage.export_bookmarks_html(), "utf-8")
            from .cybereffects import play
            button = self.sender()
            play(button if isinstance(button, QPushButton) else self, self.app.config, "M")


class DownloadsDialog(QDialog):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(T("Downloads") + " — I.K.E.")
        self.resize(720, 420)
        lay = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([T("File"), T("Progress"), T("Status")])
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnWidth(0, 360)
        self.tree.setColumnWidth(1, 190)
        from .polish import ProgressDelegate
        self.tree.setItemDelegateForColumn(1, ProgressDelegate(self.tree))    # a bar under the size
        self.tree.setIconSize(QSize(24, 24))
        self._icons = {}
        self.tree.itemActivated.connect(lambda _i, _c: self._open(False))
        self.tree.currentItemChanged.connect(lambda *_a: self._handoff_buttons())
        lay.addWidget(self.tree, 1)
        row = QHBoxLayout()
        buttons = {}
        for key, label, slot in (("open", T("Open file"), lambda: self._open(False)),
                                 ("folder", T("Show in folder"), lambda: self._open(True)),
                                 ("app", "", self._open_with_app),
                                 ("cancel", T("Cancel download"), self._cancel),
                                 ("clear", T("Clear finished"), self._clear)):
            b = buttons[key] = QPushButton(label)
            b.clicked.connect(slot)
            row.addWidget(b)
        # 1.1.24: "Show in folder" only with a file manager; an archive or a
        # calendar file also gets its app's button (Ark, the calendar)
        self.folder_button, self.app_button = buttons["folder"], buttons["app"]
        self.app_button.hide()
        row.addStretch(1)
        lay.addLayout(row)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.fill)
        self.timer.start(700)
        self.fill()

    def _state(self, d):
        S = QWebEngineDownloadRequest.DownloadState
        return {S.DownloadInProgress: T("In progress"), S.DownloadCompleted: T("Completed"),
                S.DownloadCancelled: T("Cancelled"), S.DownloadInterrupted: T("Failed"),
                S.DownloadRequested: T("Waiting")}.get(d.state(), "")

    def fill(self):
        cur = self.tree.indexOfTopLevelItem(self.tree.currentItem())
        self.tree.clear()
        from .polish import FRACTION_ROLE, part
        S = QWebEngineDownloadRequest.DownloadState
        for d in self.app.downloads:
            total = d.totalBytes()
            got = d.receivedBytes()
            prog = ("%s / %s" % (_fmt_size(got), _fmt_size(total))) if total > 0 else _fmt_size(got)
            name = self.app.download_path(d).name
            item = QTreeWidgetItem(self.tree, [name, prog, self._state(d)])
            if part("download_rows"):
                item.setIcon(0, self._file_icon(name))
                if d.state() == S.DownloadCompleted:
                    item.setData(1, FRACTION_ROLE, 1.0)
                elif d.state() == S.DownloadInProgress and total > 0:
                    item.setData(1, FRACTION_ROLE, got / total)
        if cur >= 0:
            self.tree.setCurrentItem(self.tree.topLevelItem(cur))
        self._handoff_buttons()

    def _handoff_buttons(self):
        """Show the handoffs the desktop has an app for (handoff.py): the file
        manager, and for a finished archive or calendar file its app."""
        from . import handoff
        S = QWebEngineDownloadRequest.DownloadState
        self.folder_button.setVisible(handoff.app_for("inode/directory") is not None)
        d = self._current()
        text = ""
        if d is not None and d.state() == S.DownloadCompleted:
            path = self.app.download_path(d)
            kind = handoff.kind_of(handoff.file_type(path)) if path.is_file() else ""
            if kind in ("archive", "calendar"):
                found = handoff.app_for(handoff.file_type(path).name())
                if found is not None:
                    text = T("Add to calendar") if kind == "calendar" else T("Open with %s") % found.name
        if self.app_button.text() != text:
            self.app_button.setText(text)
        self.app_button.setVisible(bool(text))

    def _open_with_app(self):
        d = self._current()
        if d is not None and self.app.download_path(d).is_file():
            self.app.handoff.open_file(self.app.download_path(d), self)

    def _file_icon(self, name):
        """The icon of the file's kind, from the icon theme (kept: the list is filled often)."""
        from PyQt6.QtCore import QMimeDatabase
        mime = QMimeDatabase().mimeTypeForFile(name, QMimeDatabase.MatchMode.MatchExtension)
        key = mime.name()
        if key not in self._icons:
            ic = QIcon.fromTheme(mime.iconName())
            if ic.isNull():
                ic = QIcon.fromTheme(mime.genericIconName())
            if ic.isNull():
                ic = self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon)
            self._icons[key] = ic
        return self._icons[key]

    def _current(self):
        """The selected download, or the most recent one when nothing is selected."""
        i = self.tree.indexOfTopLevelItem(self.tree.currentItem())
        if 0 <= i < len(self.app.downloads):
            return self.app.downloads[i]
        return self.app.downloads[0] if self.app.downloads else None

    def _open(self, folder):
        """Open the file, or show it in its folder, through the desktop (handoff.py)."""
        d = self._current()
        handoff = self.app.handoff
        if d is None:
            if folder:        # nothing downloaded yet: show the download folder itself
                handoff.open_file(self.app.download_dir(), self)
            return
        path = self.app.download_path(d)
        if folder and path.is_file():
            handoff.show_in_folder(path, self)
            return
        target = path.parent if folder else path
        if not target.exists():
            target = path.parent if path.parent.exists() else self.app.download_dir()
        handoff.open_file(target, self)

    def _cancel(self):
        d = self._current()
        if d:
            d.cancel()

    def _clear(self):
        S = QWebEngineDownloadRequest.DownloadState
        self.app.downloads[:] = [d for d in self.app.downloads
                                 if d.state() == S.DownloadInProgress]
        self.fill()


class ClearDataDialog(QDialog):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(T("Clear browsing data"))
        lay = QVBoxLayout(self)
        self.history = Switch(T("Browsing history"))
        self.cookies = Switch(T("Cookies and site data (you will be signed out of websites)"))
        self.cache = Switch(T("Cached images and files"))
        self.perms = Switch(T("Site permissions (camera, location, notifications…)"))
        for c in (self.history, self.cookies, self.cache):
            c.setChecked(True)
        for c in (self.history, self.cookies, self.cache, self.perms):
            lay.addWidget(c)
        note = QLabel(T("Cookies are deleted at once. The other data stored by sites (local storage, "
                        "databases) is removed when I.K.E. is started again."))
        note.setWordWrap(True)
        note.setEnabled(False)
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                              | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText(T("Clear"))
        bb.accepted.connect(self._clear)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _clear(self):
        from .cybereffects import page_view, play
        history, cookies, cache, permissions = (box.isChecked() for box in
                                                (self.history, self.cookies, self.cache, self.perms))
        parent = self.parentWidget()
        try:
            self.app.clear_data(history, cookies, cache, permissions)
        except (OSError, RuntimeError, sqlite3.Error):
            box = QMessageBox(QMessageBox.Icon.Warning, T("Clear browsing data"),
                              T("Failed"), parent=self)
            box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            box.open()
            return
        self.accept()
        if history or cookies or cache or permissions:
            play(page_view(parent), self.app.config, "A")


class ClearHistoryDialog(QDialog):
    """History → Clear recent history… (1.1.25): the pages visited in the
    last hour, today or all of them; nothing else."""

    SPANS = ("hour", "today", "all")

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(T("Clear recent history"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.span = QComboBox(self)
        for key, text in zip(self.SPANS, (T("Last hour"), T("Today"), T("Everything"))):
            self.span.addItem(text, key)
        form.addRow(T("Time range to clear:"), self.span)
        lay.addLayout(form)
        note = QLabel(T("Only the pages you visited are deleted: cookies, passwords and cached files stay."))
        note.setWordWrap(True)
        note.setEnabled(False)
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                              | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText(T("Clear"))
        bb.accepted.connect(self._clear)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _clear(self):
        from .cybereffects import page_view, play
        parent = self.parentWidget()
        self.app.clear_recent_history(self.span.currentData())
        self.accept()
        play(page_view(parent), self.app.config, "A")


class AboutDialog(QDialog):
    """Main menu → About I.K.E. (1.1.21: in a scroll area, at most the size of the
    screen; the message box of earlier versions could run past its bottom)."""

    WIDTH = 600

    def __init__(self, icon, text, parent=None):
        from PyQt6.QtWidgets import QScrollArea
        super().__init__(parent)
        self.setWindowTitle(T("About I.K.E."))
        lay = QVBoxLayout(self)
        body = QHBoxLayout()
        pic = QLabel(self)
        pic.setPixmap(icon.pixmap(QSize(64, 64), self.devicePixelRatioF()))
        pic.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        pic.setFixedWidth(80)
        body.addWidget(pic, 0, Qt.AlignmentFlag.AlignTop)
        self.label = QLabel(self)
        self.label.setObjectName("ike_about_text")
        self.label.setTextFormat(Qt.TextFormat.RichText)
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse
                                           | Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeading)
        self.area = QScrollArea(self)
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.Shape.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.setWidget(self.label)
        body.addWidget(self.area, 1)
        lay.addLayout(body, 1)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, self)
        bb.accepted.connect(self.accept)
        lay.addWidget(bb)
        self.setText(text)

    def text(self):
        return self.label.text()

    def setText(self, text):
        """The text (the formats the engine plays come a moment later): the
        window grows with it, up to the free area of the screen."""
        from .uistyle import screen_area
        self.label.setText(text)
        area = screen_area(self.parentWidget() or self)
        width = min(self.WIDTH, area.width() - 140)
        bar = self.area.verticalScrollBar().sizeHint().width()
        need = self.label.heightForWidth(width - bar)
        chrome = 80 + self.fontMetrics().height() * 2
        height = min(need + chrome, area.height() - 60)
        self.resize(width + 110, max(220, height))
