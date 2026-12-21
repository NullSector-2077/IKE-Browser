"""Settings, history, bookmarks, downloads and clear-data dialogs."""

import sqlite3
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
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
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
            # a hidden row (QFormLayout.setRowVisible) has no place on the line: its name is not laid out
            if item is not None and item.widget() is not None and not item.widget().isHidden():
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
              ("toolbar", "Toolbars"), ("tabs", "Tabs"), ("lines", "Icon lines"))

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
        if themes.lines(theme):                 # absent until chosen: the icons then follow the text
            self.theme[themes.LINES] = themes.lines(theme)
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
            c = QColor(self._colour(key))
            fg = _on(c).name()
            b.setText(c.name())
            b.setStyleSheet("QPushButton { background:%s; color:%s; border:1px solid %s;"
                            " border-radius:5px; padding:4px 10px; }" % (c.name(), fg, fg))

    def _colour(self, key):
        """The colour key shows: the icons' lines are the text's until one is chosen."""
        return self.theme.get(key) or self.theme["text"]

    def _pick(self, key):
        from PyQt6.QtGui import QColor
        from PyQt6.QtWidgets import QColorDialog

        from . import themes
        c = QColorDialog.getColor(QColor(self._colour(key)), self, T(dict(self.LABELS)[key]))
        if c.isValid():
            self.theme[key] = c.name()
            if not themes.lines(self.theme):    # the text's own colour again: nothing of its own to keep
                self.theme.pop(themes.LINES, None)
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
        self.private = bool(getattr(parent, "private", False))
        self._items = []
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
        self.open_button, self.cancel_button = buttons["open"], buttons["cancel"]
        self.folder_button, self.app_button = buttons["folder"], buttons["app"]
        self.app_button.hide()
        row.addStretch(1)
        lay.addLayout(row)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.fill)
        self.timer.start(700)
        self.app.download_log.changed.connect(self.fill)
        self.fill()

    def _state(self, d):
        from .downloadlist import status
        transfer = getattr(d, "_ike_transfer", None)
        if transfer is not None and transfer.entry is not None:
            entry = transfer.entry
            if entry.state == "done":
                return status(entry) if entry.integrity else T("Completed")
            if entry.state not in ("running", "paused"):
                return status(entry)
        S = QWebEngineDownloadRequest.DownloadState
        return {S.DownloadInProgress: T("In progress"), S.DownloadCompleted: T("Completed"),
                S.DownloadCancelled: T("Cancelled"), S.DownloadInterrupted: T("Failed"),
                S.DownloadRequested: T("Waiting")}.get(d.state(), "")

    def fill(self):
        from .downloadverify import display_name
        from .polish import FRACTION_ROLE, part
        current = self._current()
        self.tree.clear()
        self._items = []
        for d in self.app.downloads:
            if bool(getattr(d, "_ike_private", False)) != self.private:
                continue
            try:
                total, got = d.totalBytes(), d.receivedBytes()
                label = self._state(d)
            except RuntimeError:     # the private profile or originating page might be gone
                continue
            prog = ("%s / %s" % (_fmt_size(got), _fmt_size(total))) if total > 0 else _fmt_size(got)
            name = self.app.download_path(d).name
            row = QTreeWidgetItem(self.tree, [display_name(name), prog, label])
            self._items.append(d)
            if part("download_rows"):
                row.setIcon(0, self._file_icon(name))
                if total > 0:
                    row.setData(1, FRACTION_ROLE, min(1.0, got / total))
            if d is current:
                self.tree.setCurrentItem(row)
        self._handoff_buttons()

    def _handoff_buttons(self):
        from . import handoff
        from .downloadlist import LIVE
        d = self._current()
        path = self.app.download_ready(d) if d is not None else None
        transfer = getattr(d, "_ike_transfer", None)
        review = transfer is not None and transfer.state == "review"
        self.open_button.setText(T("Keep anyway") + "…" if review else T("Open file"))
        self.open_button.setEnabled(review or path is not None)
        self.cancel_button.setEnabled(d is not None and (
            transfer.state in ("", *LIVE) if transfer is not None else not d.isFinished()))
        self.folder_button.setVisible(handoff.app_for("inode/directory") is not None)
        self.folder_button.setEnabled(d is None or path is not None)
        text = ""
        if path is not None and path.is_file():
            mime = handoff.file_type(path)
            kind = handoff.kind_of(mime)
            if kind in ("archive", "calendar") and (found := handoff.app_for(mime.name())) is not None:
                text = T("Add to calendar") if kind == "calendar" else T("Open with %s") % found.name
        self.app_button.setText(text)
        self.app_button.setVisible(bool(text))

    def _open_with_app(self):
        self._open(False, allow_review=False)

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
        """The selected download, or the most recent one in this window."""
        index = self.tree.indexOfTopLevelItem(self.tree.currentItem())
        if self._items:
            item = self._items[max(0, index)]
            if item in self.app.downloads:
                return item
        return None

    def _open(self, folder, allow_review=True):
        """Hand only verified downloads to the desktop."""
        d = self._current()
        handoff = self.app.handoff
        if d is None:
            if folder:
                handoff.open_file(self.app.download_dir(), self)
            return
        path = self.app.download_ready(d)
        if path is None:
            if not folder and allow_review:
                self.app.download_flow.review(d)
            return
        if folder and path.is_file():
            handoff.show_in_folder(path, self)
        elif not folder and path.is_file():
            handoff.open_file(path, self)
        elif folder:
            handoff.open_file(path.parent if path.parent.exists() else self.app.download_dir(), self)

    def _cancel(self):
        d = self._current()
        if d is not None:
            self.app.cancel_download(d)

    def _clear(self):
        from .downloadlist import LIVE
        removable = {d for d in self._items if d.isFinished()
                     and getattr(getattr(d, "_ike_transfer", None), "state", None) not in LIVE}
        self.app.downloads[:] = [d for d in self.app.downloads if d not in removable]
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
